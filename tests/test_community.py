"""Community page (1.38): what the settings accept, that the public page escapes everything and
shows only what the admin turned on, and that announcements never ping anyone."""
import unittest
from unittest import mock

from tests.test_joinpage import Base, S, J, manager  # noqa: F401  (sets up the temp data folder)
from core import community as C
from core import communitypage as CP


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

    def test_sections_follow_their_switches(self):
        self.on()
        self.turn_on(show_servers=False, show_referral=False, show_discord=False, rules="A rule", show_rules=False)
        page = self.get("/join/_community").body.decode()
        self.assertNotIn("/join/survival", page)
        self.assertNotIn("cielocloud.org", page)
        self.assertNotIn("A rule", page)
        self.assertNotIn("Join our Discord", page)

    def test_a_gated_server_is_not_shown(self):
        self.on(access="signed", signin_panel=True)
        self.turn_on()
        self.assertNotIn("/join/survival", self.get("/join/_community").body.decode())

    def test_server_choice(self):
        self.summaries["minecraft-two"] = dict(self.summaries["minecraft-survival"], name="minecraft-two")
        self.on(); self.on("minecraft-two")
        self.turn_on(servers=["minecraft-two"])
        page = self.get("/join/_community").body.decode()
        self.assertIn("/join/two", page)
        self.assertNotIn("/join/survival", page)

    def test_home_page(self):
        self.assertEqual(self.get("/").extra.get("Location"), "/join")
        self.turn_on(home=True)
        r = self.get("/")
        self.assertEqual((r.status, r.extra.get("Location")), (302, "/join/_community"))
        C.save({"enabled": False}, "admin")                # off again: back to the list
        self.assertEqual(self.get("/").extra.get("Location"), "/join")

    def test_only_get(self):
        self.turn_on()
        self.assertEqual(self.get("/join/_community", method="POST").status, 404)
        self.assertEqual(self.get("/join/_community/x").status, 404)
        self.assertEqual(self.get("/join/assets/community.css").status, 200)


if __name__ == "__main__":
    unittest.main()
