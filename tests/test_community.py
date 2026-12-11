"""Community page (1.38): what the settings accept, that the public page escapes everything and
shows only what the admin turned on, and that announcements never ping anyone."""
import json
import os
import unittest
from unittest import mock

from tests.test_joinpage import Base, S, J, manager  # noqa: F401  (sets up the temp data folder)
from core import community as C
from core import communitypage as CP
from tests.oscheck import assert_mode  # noqa: E402


class Settings(Base):
    def test_defaults_and_bounds(self):
        c = C.clean({})
        self.assertFalse(c["enabled"])
        self.assertEqual(c["template"], "redstone")
        with self.assertRaises(C.CommunityError):
            C.clean({"template": "nope"})
        with self.assertRaises(C.CommunityError):
            C.clean({"accent": "pink"})
        with self.assertRaises(C.CommunityError):
            C.clean({"discord_url": "https://evil.example/invite/abc"})
        with self.assertRaises(C.CommunityError):
            C.clean({"announce_channel": "general"})
        with self.assertRaises(C.CommunityError):
            C.clean({"show_announcements": True})
        self.assertEqual(C.clean({"announce_count": 99})["announce_count"], 10)
        self.assertEqual(C.clean({"discord_url": "https://discord.gg/abc123"})["discord_url"], "https://discord.gg/abc123")

    def test_server_layouts(self):
        self.assertEqual(C.clean({})["servers_layout"], "auto")
        for ok in ("grid-1", "grid-4", "list"):
            self.assertEqual(C.clean({"servers_layout": ok})["servers_layout"], ok)
        for bad in ("grid-5", "grid-0", "table", "list; x"):
            with self.assertRaises(C.CommunityError, msg=bad):
                C.clean({"servers_layout": bad})

    def test_rules_and_faq(self):
        c = C.clean({"rules": "one\n\n two \n" + "\n".join(str(i) for i in range(40)),
                     "faq": [{"q": "Q?", "a": "A."}, {"q": "", "a": "x"}, "junk"]})
        self.assertEqual(c["rules"][:2], ["one", "two"])
        self.assertEqual(len(c["rules"]), C.RULES_MAX)
        self.assertEqual(c["faq"], [{"q": "Q?", "a": "A."}])
        with self.assertRaises(C.CommunityError):
            C.clean({"welcome": "x" * 2000})

    def test_save_and_load(self):
        C.save({"enabled": True, "name": "Our world"}, "admin")
        self.assertTrue(C.load()["enabled"])
        C.save({"tagline": "Hi"}, "admin")           # fields left out keep their value
        self.assertEqual(C.load()["name"], "Our world")


class Announcements(unittest.TestCase):
    def test_mentions_never_ping(self):
        got = C.from_messages([{"type": 0, "content": "Hi <@123> and <@&456> @everyone in <#789> <:x:1>",
                                "author": {"username": "bob"}, "timestamp": "2026-12-04T10:00:00Z"},
                               {"type": 7, "content": "joined"},
                               {"type": 0, "content": "", "embeds": [{"title": "Release", "description": "1.38"}]}], 5)
        self.assertEqual(len(got), 2)
        self.assertNotIn("<@", got[0]["text"])
        self.assertNotIn("@everyone", got[0]["text"])
        self.assertIn("@member", got[0]["text"])
        self.assertEqual(got[0]["at"], "2026-12-04")
        self.assertEqual(got[1]["text"], "Release — 1.38")

    def test_count_and_cache(self):
        cfg = C.clean({"show_announcements": True, "announce_channel": "12345678", "announce_count": 2})
        msgs = [{"type": 0, "content": f"m{i}", "author": {"username": "a"}} for i in range(5)]
        C._announce.update(at=0.0, key=None, items=[], busy=False, error="")
        with mock.patch("core.discordbot.load", lambda: {"token": "t"}), \
                mock.patch("core.discordbot.api", return_value=msgs) as api:
            self.assertEqual(len(C.announcements(cfg)), 2)
            C.announcements(cfg)
            self.assertEqual(api.call_count, 1)          # the second read is from the cache
        self.assertEqual(C.announcements(dict(cfg, show_announcements=False)), [])

    def test_failure_keeps_the_page_working(self):
        cfg = C.clean({"show_announcements": True, "announce_channel": "12345678"})
        C._announce.update(at=0.0, key=None, items=[], busy=False, error="")
        with mock.patch("core.discordbot.load", lambda: {"token": ""}):
            self.assertEqual(C.announcements(cfg), [])
        self.assertIn("bot", C.announce_error())


class Public(Base):
    def turn_on(self, **kw):
        C.save(dict({"enabled": True, "name": "Our <b>world</b>"}, **kw), "admin")

    def test_off_is_not_found(self):
        self.assertEqual(self.get("/join/_community").status, 404)

    def test_page_escapes_and_lists_open_servers(self):
        self.on()
        self.turn_on(welcome="Hello <script>alert(1)</script>", rules="No <i>x</i>",
                     faq=[{"q": "Why <u>?", "a": "Because"}], discord_url="https://discord.gg/abc123")
        r = self.get("/join/_community")
        self.assertEqual(r.status, 200)
        page = r.body.decode()
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("<b>world", page)
        self.assertIn("Our &lt;b&gt;world", page)
        self.assertIn("https://discord.gg/abc123", page)
        self.assertIn("/join/survival", page)
        self.assertIn("redstonepanel.cielocloud.org", page)
        self.assertNotIn("style=", page)                  # the page's CSP allows no inline style

    def test_layout_reaches_the_page_and_the_summary(self):
        self.on()
        self.turn_on(servers_layout="grid-3")
        self.assertIn('class="servers l-grid-3"', self.get("/join/_community").body.decode())
        self.assertEqual(json.loads(self.get("/join/_community.json").body)["servers_layout"], "grid-3")

    def test_sections_follow_their_switches(self):
        self.on()
        self.turn_on(show_servers=False, show_referral=False, show_discord=False, rules="A rule", show_rules=False)
        page = self.get("/join/_community").body.decode()
        self.assertNotIn('data-path="survival"', page)
        self.assertNotIn("cielocloud.org", page)
        self.assertNotIn("A rule", page)
        self.assertNotIn("Join our Discord", page)

    def test_a_gated_server_is_not_shown(self):
        self.on(access="signed", signin_panel=True)
        self.turn_on()
        self.assertNotIn('data-path="survival"', self.get("/join/_community").body.decode())

    def test_server_choice(self):
        self.summaries["minecraft-two"] = dict(self.summaries["minecraft-survival"], name="minecraft-two")
        self.on(); self.on("minecraft-two")
        self.turn_on(servers=["minecraft-two"])
        page = self.get("/join/_community").body.decode()
        self.assertIn("/join/two", page)
        self.assertNotIn('data-path="survival"', page)

    def test_home_page(self):
        self.assertEqual(self.get("/").extra.get("Location"), "/join")
        self.turn_on(home=True)
        r = self.get("/")
        self.assertEqual((r.status, r.extra.get("Location")), (302, "/join/_community"))
        C.save({"enabled": False}, "admin")                # off again: back to the list
        self.assertEqual(self.get("/").extra.get("Location"), "/join")

    def test_its_own_name_opens_the_page(self):
        from core import cftunnel
        self.turn_on()
        with mock.patch.object(cftunnel, "load", lambda: {"community_host": "community.example.org"}):
            r = S.handle("GET", "/", "203.0.113.9", host="community.example.org:443")
            self.assertEqual((r.status, r.extra.get("Location")), (302, "/join/_community"))
            r = S.handle("GET", "/", "203.0.113.9", host="other.example.org")
            self.assertEqual(r.extra.get("Location"), "/join")

    def test_menu_follows_the_panel(self):
        self.turn_on()
        page = self.get("/join/_community").body.decode()
        self.assertNotIn("Server join pages", page)       # no page is on: no dropdown
        self.assertNotIn('href="/join"', page)             # the list is off: no link to it
        self.on()
        self.settings["join_index"] = True
        page = self.get("/join/_community").body.decode()
        self.assertIn('<summary>Server join pages</summary>', page)
        self.assertIn('href="/join/survival"', page)
        self.assertIn('href="/join">All join pages', page)
        self.summaries["minecraft-two"] = dict(self.summaries["minecraft-survival"], name="minecraft-two")
        self.on("minecraft-two", unlisted=True)            # unlisted stays out of the menu
        self.assertNotIn('href="/join/two"', self.get("/join/_community").body.decode())
        J.save_page("local", "minecraft-survival", {"enabled": False}, "admin")
        self.assertNotIn('href="/join/survival"', self.get("/join/_community").body.decode())
        data = json.loads(self.get("/join/_community.json").body)
        self.assertEqual((data["join_index"], data["pages"]), (True, []))

    def test_only_get(self):
        self.turn_on()
        self.assertEqual(self.get("/join/_community", method="POST").status, 404)
        self.assertEqual(self.get("/join/_community/x").status, 404)
        self.assertEqual(self.get("/join/assets/community.css").status, 200)


if __name__ == "__main__":
    unittest.main()


class Summary(Base):
    def test_json_is_public_data_with_cors_only_for_listed_sites(self):
        import json
        self.on()
        C.save({"enabled": True, "name": "N", "site_origins": "https://site.example.org\nhttps://b.example.org/",
                "discord_url": "https://discord.gg/abc123"}, "admin")
        r = self.get("/join/_community.json")
        self.assertEqual(r.status, 200)
        data = json.loads(r.body)
        self.assertTrue(data["live"])
        self.assertEqual(data["servers"][0]["status"], "online")
        self.assertEqual(data["discord_url"], "https://discord.gg/abc123")
        self.assertNotIn("token", r.body.decode().lower())
        self.assertNotIn("Access-Control-Allow-Origin", r.extra)
        r = S.handle("GET", "/join/_community.json", "203.0.113.9", origin="https://site.example.org")
        self.assertEqual(r.extra["Access-Control-Allow-Origin"], "https://site.example.org")
        r = S.handle("GET", "/join/_community.json", "203.0.113.9", origin="https://evil.example.org")
        self.assertNotIn("Access-Control-Allow-Origin", r.extra)

    def test_json_off_when_page_off(self):
        self.assertEqual(self.get("/join/_community.json").status, 404)

    def test_origin_and_repository_checks(self):
        for bad in ({"site_origins": "http://x.example.org"}, {"site_origins": "https://x.example.org/path"},
                    {"snapshot_url": "git@host:me/x.git"}, {"snapshot_url": "https://u:p@host/x.git"},
                    {"snapshot_url": "https://host/../x.git"}, {"snapshot_branch": "-x"}, {"snapshot_path": "../x.json"},
                    {"snapshot_on": True}):
            with self.assertRaises(C.CommunityError, msg=bad):
                C.clean(bad)
        ok = C.clean({"snapshot_url": "https://gitlab.example.org/me/site.git", "snapshot_on": True})
        self.assertEqual((ok["snapshot_branch"], ok["snapshot_path"]), ("main", "community.json"))


class Snapshot(Base):
    def setUp(self):
        super().setUp()
        import shutil as sh, subprocess as sp
        if not sh.which("git"):
            self.skipTest("git isn't installed")
        from core import communitysync as CS
        self.CS = CS
        self.bare = os.path.join(self.dir, "bare.git")
        work = os.path.join(self.dir, "seed")
        run = lambda *a, cwd=None: sp.run(["git", *a], cwd=cwd, check=True, capture_output=True)
        run("init", "-q", "--bare", "-b", "main", self.bare)
        run("init", "-q", "-b", "main", work)
        run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "seed", cwd=work)
        run("push", "-q", self.bare, "main", cwd=work)

    def test_push_once_then_unchanged(self):
        self.on()
        C.save({"enabled": True, "name": "N"}, "admin")
        cfg = dict(C.load(), snapshot_url=self.bare)
        text, digest = self.CS.snapshot_text(cfg)
        self.assertNotIn("status", text)                 # a snapshot has no live state
        self.assertTrue(self.CS.push(cfg, text, "tok"))
        self.assertEqual(self.CS.push(cfg, text, "tok"), "")
        import subprocess
        shown = subprocess.run(["git", "--git-dir", self.bare, "show", "main:community.json"],
                               capture_output=True, text=True).stdout
        self.assertEqual(shown, text)

    def test_errors_never_show_the_token(self):
        cfg = dict(C.load(), snapshot_url=os.path.join(self.dir, "missing.git"))
        with self.assertRaises(C.CommunityError) as c:
            self.CS.push(cfg, "{}", "supersecrettoken")
        self.assertNotIn("supersecrettoken", str(c.exception))

    def test_git_errors_in_plain_words(self):
        e = self.CS._clean_error
        self.assertIn("refused the user name and token",
                      e("fatal: could not read Username for 'https://x': terminal prompts disabled", "tok-123456"))
        self.assertIn("may not write", e("remote: GitLab: You are not allowed to push code to protected branches", "tok-123456"))
        self.assertIn("wasn't found", e("fatal: repository 'https://x/y.git/' not found", "tok-123456"))
        self.assertNotIn("sekrit", e("something sekrit failed", "sekrit"))

    def test_token_is_private(self):
        self.CS.set_token("abcd1234")
        self.assertEqual(self.CS.status()["token_hint"], "1234")
        self.assertNotIn("abcd1234", json.dumps(self.CS.status()))
        assert_mode(self, os.path.join(self.dir, "community-token"), 0o600)
        C.save({"forget_snapshot_token": True}, "admin")
        self.assertFalse(self.CS.status()["has_token"])


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40


class Logo(Base):
    def test_validation(self):
        for bad in (b"", b"<svg onload=x>", b"GIF" + b"x", PNG + b"x" * (C.LOGO_MAX + 1)):
            with self.assertRaises(C.CommunityError, msg=bad[:10]):
                C.save_logo(bad, "admin")
        with self.assertRaises(C.CommunityError):
            C.clean({"logo_mode": "image"})
        with self.assertRaises(C.CommunityError):
            C.clean({"logo_mode": "huge"})

    def test_served_and_in_summary_and_removed(self):
        import json
        self.on()
        C.save_logo(PNG, "admin")
        C.save({"enabled": True, "logo_mode": "image"}, "admin")
        page = self.get("/join/_community").body.decode()
        self.assertIn("/join/_community/logo?v=", page)
        r = self.get("/join/_community/logo")
        self.assertEqual((r.status, r.body), (200, PNG))
        self.assertEqual(r.extra.get("Cross-Origin-Resource-Policy"), "cross-origin")
        data = json.loads(self.get("/join/_community.json").body)
        self.assertEqual(data["logo_mode"], "image")
        self.assertIn("logo", data["logo_url"])
        C.remove_logo("admin")
        self.assertEqual(C.load()["logo_mode"], "default")
        self.assertEqual(self.get("/join/_community/logo").status, 404)

    def test_text_only(self):
        self.on()
        C.save({"enabled": True, "name": "Home", "logo_mode": "text"}, "admin")
        page = self.get("/join/_community").body.decode()
        self.assertIn("brand-text", page)
        self.assertNotIn("<svg", page.split("</header>")[0] if "</header>" in page else page[:1500])


class LiveAddress(Base):
    def test_snapshot_carries_the_live_address(self):
        import json
        from core import cftunnel
        self.on()
        C.save({"enabled": True}, "admin")
        from core import communitysync as CS
        with mock.patch.object(cftunnel, "community_url", return_value="https://community.example.org/join/_community"), \
                mock.patch.object(cftunnel, "load", return_value=dict(cftunnel.load(), community_host="community.example.org")):
            text = CS.snapshot_text()[0]
        self.assertEqual(json.loads(text)["live_json"], "https://community.example.org/join/_community.json")
        # the name was removed since it was applied: the saved copy must not keep the old address
        with mock.patch.object(cftunnel, "community_url", return_value="https://community.example.org/join/_community"), \
                mock.patch.object(cftunnel, "load", return_value=dict(cftunnel.load(), community_host="")):
            text = CS.snapshot_text()[0]
        self.assertNotIn("community.example.org", json.loads(text)["live_json"])


class Address(Base):
    def test_address_is_cleaned_and_checked(self):
        C.save({"address": " HTTPS://Play.Example.org/join/_community "}, "admin")
        self.assertEqual(C.load()["address"], "play.example.org")
        for bad in ("not a name", "a.b:8443", "localhost"):
            with self.assertRaises(C.CommunityError):
                C.save({"address": bad}, "admin")
        C.save({"address": ""}, "admin")
        self.assertEqual(C.load()["address"], "")

    def test_the_typed_address_is_the_one_in_the_summary(self):
        import json
        from core import communitysync as CS
        self.on()
        C.save({"enabled": True, "address": "rp.example.org"}, "admin")
        self.assertEqual(json.loads(CS.snapshot_text()[0])["live_json"], "https://rp.example.org/join/_community.json")


class Polish(Base):
    def test_meta_and_skip_link(self):
        self.on()
        C.save({"enabled": True, "name": "My <b>Home", "tagline": "Hi \"there\""}, "admin")
        page = self.get("/join/_community").body.decode()
        self.assertIn('property="og:title"', page)
        self.assertIn('name="description" content="Hi &quot;there&quot;"', page)
        self.assertIn('href="#main"', page)
        self.assertNotIn("<b>Home", page)


class JoinHeader(Base):
    """1.38.4: the Community page's header over the join pages."""
    def test_page_and_list_have_the_header_with_community_settings(self):
        self.on()
        self.settings["join_index"] = True
        C.save({"enabled": True, "name": "Our <b>home", "accent": "blue", "logo_mode": "text",
                "discord_url": "https://discord.gg/abc123"}, "admin")
        for path in ("/join",):
            page = self.get(path).body.decode()
            self.assertIn('class="topbar"', page, path)
            self.assertIn("Our &lt;b&gt;home", page)
            self.assertNotIn("<b>home", page)
            self.assertIn("brand-text", page)                       # logo mode follows the Community page
            self.assertIn("a-blue", page)
            self.assertIn('href="/join/_community">Community', page)
            self.assertIn('href="/join">All join pages', page)
            self.assertIn('<summary>Server join pages</summary>', page)
            self.assertIn("https://discord.gg/abc123", page)
            self.assertIn("community.js", page)
            self.assertNotIn("style=", page)                       # the CSP allows no inline style

    def test_community_off_gives_a_plain_header(self):
        self.on()
        self.settings["join_index"] = True
        page = self.get("/join").body.decode()
        self.assertIn('class="topbar"', page)
        self.assertIn("Minecraft servers", page)
        self.assertNotIn('href="/join/_community"', page)           # nothing to link to
        self.assertIn('href="/join">All join pages', page)
        self.assertNotIn("discord.gg", page)

    def test_list_off_and_community_off_names_no_server(self):
        self.on()
        self.settings["join_index"] = False
        C.save({"enabled": False}, "admin")
        self.assertNotIn("Server join pages", self.get("/join").body.decode())   # the owner didn't list them anywhere

    def test_a_server_page_stays_standalone(self):
        self.on()
        self.settings["join_index"] = True
        C.save({"enabled": True}, "admin")
        page = self.get("/join/survival")
        self.assertEqual(page.status, 200)
        self.assertNotIn('class="topbar"', page.body.decode())

    def test_header_on_server_pages_is_a_setting(self):
        self.on()
        self.settings["join_index"] = True
        self.settings["join_header"] = True
        C.save({"enabled": True}, "admin")
        self.assertIn('class="topbar"', self.get("/join/survival").body.decode())

    def test_new_tab_is_a_setting(self):
        self.on()
        self.settings["join_index"] = True
        self.settings["join_newtab"] = False
        C.save({"enabled": True}, "admin")
        for path in ("/join", "/join/_community"):
            body = self.get(path).body.decode()
            self.assertIn('href="/join/survival"', body, path)
            self.assertNotIn("_blank", body, path)

    def test_links_to_join_pages_open_in_a_new_tab(self):
        self.on()
        self.settings["join_index"] = True
        C.save({"enabled": True}, "admin")
        for path in ("/join", "/join/_community"):
            body = self.get(path).body.decode()
            self.assertIn('href="/join/survival" target="_blank" rel="noopener"', body, path)


class LightDark(Base):
    """1.38.5: light and dark on the Community page and the list."""
    def test_pages_load_theme_script_and_have_the_button(self):
        self.on()
        self.settings["join_index"] = True
        C.save({"enabled": True}, "admin")
        for path in ("/join/_community", "/join"):
            body = self.get(path).body.decode()
            self.assertIn('/join/assets/theme.js', body, path)
            self.assertIn('class="theme-btn"', body, path)
        self.assertIn('/join/assets/theme.js', self.get("/join/survival").body.decode())
        r = self.get("/join/assets/theme.js")
        self.assertEqual(r.status, 200)
        self.assertIn(b"rp-join-theme", r.body)

    def test_css_has_both_looks_for_every_style(self):
        css = open(os.path.join(S.ASSET_DIR, "community.css")).read() + open(os.path.join(S.ASSET_DIR, "join.css")).read()
        self.assertIn('html[data-theme="light"]', css)
        self.assertIn('html[data-theme="dark"]', css)
        self.assertIn("prefers-color-scheme: dark", css)


class ConnectNote(Base):
    def test_note_shown_escaped_and_in_json(self):
        import json
        self.on()
        C.save({"enabled": True, "connect_note": "Java 25565 <b>x</b>\n\nBedrock 19132"}, "admin")
        page = self.get("/join/_community").body.decode()
        self.assertIn("Ports and how to connect", page)
        self.assertNotIn("<b>x</b>", page)
        self.assertIn("<p>Bedrock 19132</p>", page)
        self.assertIn("19132", json.loads(self.get("/join/_community.json").body)["connect_note"])
        C.save({"connect_note": ""}, "admin")
        self.assertNotIn("Ports and how to connect", self.get("/join/_community").body.decode())


class PreviewImage(Base):
    def test_og_image_is_the_logo_on_an_https_address(self):
        self.on()
        C.save_logo(b"\x89PNG\r\n\x1a\n" + b"\x00" * 40, "admin")
        C.save({"enabled": True, "logo_mode": "image"}, "admin")
        with mock.patch.object(S, "public_base", return_value="https://join.example.org"):
            page = self.get("/join/_community").body.decode()
        self.assertIn('property="og:image" content="https://join.example.org/join/_community/logo?v=', page)
        with mock.patch.object(S, "public_base", return_value="http://10.0.0.5:8444"):
            self.assertNotIn("og:image", self.get("/join/_community").body.decode())


class DiscordPicker(Base):
    """1.38.8: the Join our Discord invite is picked from the invite links, like a join page's."""
    def test_link_choices_and_old_typed_links(self):
        self.assertEqual(C.clean({})["discord_link"], "")
        old = C.clean({"discord_url": "https://discord.gg/abc123"})          # typed before 1.38.8
        self.assertEqual((old["discord_link"], old["discord_url"]), ("custom", "https://discord.gg/abc123"))
        picked = C.clean({"discord_link": "l-1a2b3c4d"}, old)
        self.assertEqual((picked["discord_link"], picked["discord_url"]), ("l-1a2b3c4d", ""))
        auto = C.clean({"discord_link": "", "discord_url": ""}, old)
        self.assertEqual((auto["discord_link"], auto["discord_url"]), ("", ""))
        self.assertEqual(C.clean({"discord_link": "custom", "discord_url": ""})["discord_link"], "")
        with self.assertRaises(C.CommunityError):
            C.clean({"discord_link": "<x>"})

    def test_page_uses_the_picked_invite_and_falls_back_when_it_is_gone(self):
        links = {"l-1a2b3c4d": {"code": "Member42", "type": "auto"}, "l-gone0000": {"code": "Old99", "gone": True}}
        with mock.patch("core.discordinvites.load", lambda: {"links": links}):
            self.assertEqual(CP.discord_url(C.clean({"discord_link": "l-1a2b3c4d"})), "https://discord.gg/Member42")
            self.assertEqual(CP.discord_url(C.clean({"discord_link": "l-gone0000"})), "")
            self.assertEqual(CP.discord_url(C.clean({"discord_link": "custom", "discord_url": "https://discord.gg/abc123"})),
                             "https://discord.gg/abc123")

    def test_choices_for_the_admin(self):
        with mock.patch("core.discordinvites.load", lambda: {"links": {}}):
            self.assertEqual(C.invite_choices(), [])
        rows = [{"id": "l-1a2b3c4d", "name": "Members", "group": "member", "text": "gives Member", "gone": False}]
        with mock.patch("core.discordinvites.load", lambda: {"links": {"l-1a2b3c4d": {}}}), \
                mock.patch("core.discordinvites.choices_for", return_value=rows) as got:
            self.assertEqual(C.invite_choices(), rows)
            got.assert_called_with(None)


try:
    import fastapi  # noqa: F401
    HAVE_FASTAPI = True
except ImportError:
    HAVE_FASTAPI = False


class StyleNames(unittest.TestCase):
    def test_style_names_do_not_say_dark_only(self):
        # every style has a light and a dark look since 1.38.4
        for text in C.TEMPLATES.values():
            self.assertNotIn("dark", text.lower())
            self.assertNotIn("light", text.lower())


@unittest.skipUnless(HAVE_FASTAPI, "needs fastapi")
class TabAddresses(Base):
    """1.39.2: the Community tab's Summary address follows the typed address, like the saved copy's
    live_json (it showed the join site's address, or "Set the join pages' address first")."""

    def view(self, base):
        import main
        from core import joinsite
        req = mock.Mock()
        req.url.hostname = "panel.local"
        with mock.patch.object(joinsite, "public_base", return_value=base):
            return main._community_view(req)

    def test_typed_address_wins(self):
        C.save({"address": "rp.example.org"}, "admin")
        v = self.view("http://10.0.0.5:8444")
        self.assertEqual(v["json_url"], "https://rp.example.org/join/_community.json")
        self.assertEqual(v["url"], "https://rp.example.org/join/_community")
        # the logo preview stays on the join site, which this machine can reach
        self.assertEqual(v["home_url"], "http://10.0.0.5:8444/")

    def test_join_site_address_without_one(self):
        C.save({"address": ""}, "admin")
        v = self.view("http://10.0.0.5:8444")
        self.assertEqual(v["json_url"], "http://10.0.0.5:8444/join/_community.json")
        self.assertIsNone(self.view(None)["json_url"])
