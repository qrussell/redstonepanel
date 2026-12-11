"""1.32: Discord access (core/discordaccess.py), the server list in Discord (core/discordlist.py),
registering a name per server (core/discordwl.py) and join pages that follow Discord access.
Run: python -m unittest discover -s tests

Discord itself is a stand-in (FakeDiscord) that keeps channels and messages, so the tests check
what Discord ends up showing, and how many calls it took.
"""
import os
import stat
import sys
import tempfile
import time
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-discordlist-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import discordaccess as A, discordauth, discordbot as D, discordlist as L, discordwl as W  # noqa: E402
from core import joinpage as J, manager  # noqa: E402
from tests.oscheck import assert_mode  # noqa: E402

GUILD = "111111111111111111"
APP = "999999999999999999"
MEMBER, KIDS, ADULTS, JAVA_ROLE, BEDROCK_ROLE, MOD = ("300000000000000001", "300000000000000002", "300000000000000003",
                                                      "300000000000000004", "300000000000000005", "300000000000000006")
ALICE, BOB = "1100000000000000000", "1200000000000000000"
JAVA = {"key": "minecraft-java", "member": "local", "name": "minecraft-java", "edition": "Java", "where": ""}
BEDROCK = {"key": "minecraft-bedrock", "member": "local", "name": "minecraft-bedrock", "edition": "Bedrock", "where": ""}
CREATIVE = {"key": "minecraft-creative", "member": "local", "name": "minecraft-creative", "edition": "Java", "where": ""}
ANARCHY = {"key": "n-1a2b/minecraft-anarchy", "member": "n-1a2b", "name": "minecraft-anarchy", "edition": "Java", "where": "vps"}


class FakeDiscord:
    """Channels and messages, through the same api(method, path, body, token) the bot uses."""

    def __init__(self):
        self.channels, self.messages, self.calls, self.n = {}, {}, [], 7000000000000000000
        self.roles, self.invites, self.refuse = [], [], set()

    def _id(self):
        self.n += 1
        return str(self.n)

    def __call__(self, method, path, body=None, token=None, **kw):
        self.calls.append((method, path))
        parts = path.strip("/").split("/")
        for bad in self.refuse:
            if path.startswith(bad):
                raise D.ApiError(403, "Missing Permissions")
        if parts[0] == "applications":
            return []
        if parts[0] == "guilds" and parts[2] == "channels" and method == "POST":
            cid = self._id()
            self.channels[cid] = dict(body, id=cid)
            self.messages[cid] = {}
            return {"id": cid}
        if parts[0] == "guilds" and parts[2] == "roles" and method == "POST":
            rid = self._id()
            self.roles.append({"id": rid, "name": body["name"]})
            return {"id": rid, "name": body["name"]}
        if parts[0] == "guilds" and parts[2] == "channels" and method == "GET":
            return [dict(c, type=c.get("type", 0)) for c in self.channels.values()] or [{"id": "5" * 18, "type": 0}]
        if parts[0] == "channels":
            cid = parts[1]
            if len(parts) == 2:
                if cid not in self.channels:
                    raise D.ApiError(404, "Unknown Channel")
                if method == "DELETE":
                    self.channels.pop(cid)
                    self.messages.pop(cid, None)
                    return None
                self.channels[cid].update(body or {})
                return {"id": cid}
            if parts[2] == "invites":
                code = "inv" + self._id()[-6:]
                self.invites.append((cid, code))
                return {"code": code}
            if cid not in self.messages:
                raise D.ApiError(404, "Unknown Channel")
            msgs = self.messages[cid]
            if method == "POST":
                mid = self._id()
                msgs[mid] = body
                return {"id": mid}
            mid = parts[3]
            if mid not in msgs:
                raise D.ApiError(404, "Unknown Message")
            if method == "PATCH":
                msgs[mid] = body
                return {"id": mid}
            if method == "DELETE":
                msgs.pop(mid)
                return None
        raise AssertionError(f"unexpected call {method} {path}")

    def by_name(self, name):
        return next((cid for cid, c in self.channels.items() if c.get("name") == name and c.get("type") == 0), None)

    def titles(self, name):
        cid = self.by_name(name)
        return [m["embeds"][0]["title"] for m in self.messages[cid].values()] if cid else None

    def writes(self):
        return [c for c in self.calls if c[0] != "GET"]


def summary(name, edition="Java", status="offline", port="25565"):
    return {"name": name, "edition": edition, "loader": "vanilla" if edition == "Java" else "", "minecraft": "1.21.10",
            "status": status, "port": port, "motd": "", "transport": None, "geyser_port": "", "modpack": None,
            "icon": "", "players": {"online": 2, "max": 20, "names": ["Steve", "Alex"]} if status == "online" else None,
            "player_pack": None, "sleeping": False}


class Fresh(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(dir=TMP)
        self.d = d
        self.discord = FakeDiscord()
        self.servers = [JAVA, BEDROCK, CREATIVE, ANARCHY]
        self.status = {s["key"]: summary(s["name"], s["edition"]) for s in self.servers}
        self.log, self.lists = [], {}
        # Start/Stop timers are module state; a button test leaving one behind changed how a later test's
        # message rendered (an extra edit), so every test starts with none
        for timers in (L._stops, D._starts, D._starts_by_user,
                       J._starts, J._starts_by_ip, J._stops):
            timers.clear()

        def change(s, action, name):
            names = self.lists.setdefault(s["key"], [])
            if action == "add":
                names.append(name)
            else:
                names[:] = [n for n in names if n.lower() != name.lower()]
            return {"message": "ok"}

        patches = [
            mock.patch.object(A, "ACCESS_FILE", os.path.join(d, "discord-access.json")),
            mock.patch.object(L, "LIST_FILE", os.path.join(d, "discord-serverlist.json")),
            mock.patch.object(W, "WL_FILE", os.path.join(d, "discord-whitelist.json")),
            mock.patch.object(D, "DISCORD_FILE", os.path.join(d, "discord.json")),
            mock.patch.object(manager, "DATA_DIR", d),
            mock.patch.object(manager, "write_log", self.log.append),
            mock.patch.object(A, "_log", self.log.append),
            mock.patch.object(L, "_log", self.log.append),
            mock.patch.object(W, "_log", self.log.append),
            mock.patch.object(W, "_after_change", lambda: None),
            mock.patch.object(W, "_change", change),
            mock.patch.object(W, "_servers", lambda: list(self.servers)),
            mock.patch.object(D, "_all_servers", lambda fresh=False: list(self.servers)),
            mock.patch.object(D, "api", self.discord),
            mock.patch.object(D, "apply", lambda: None),
            # save_settings re-registers the slash commands on a background thread; its PUT landed in the fake
            # at a random moment and sometimes counted as an extra write (6 != 5 under load)
            mock.patch.object(D, "refresh_commands", lambda *a, **k: None),
            mock.patch.object(J, "summary", lambda key, fresh=False: self.status[key]),
            mock.patch.object(discordauth, "blocked", lambda did: False),
            mock.patch.object(discordauth, "join_base", lambda cfg=None: "https://play.example.org"),
            mock.patch.object(manager, "get_java_uuid", lambda name: "0000-" + name.lower()),
            mock.patch.dict(D._status, {"state": "online", "app_id": APP, "guilds": {GUILD: {"name": "Club", "roles": [
                {"id": MEMBER, "name": "Member"}, {"id": KIDS, "name": "Ages 10-16"}, {"id": ADULTS, "name": "Adults"},
                {"id": JAVA_ROLE, "name": "minecraft-java"}, {"id": BEDROCK_ROLE, "name": "minecraft-bedrock"},
                {"id": MOD, "name": "Moderator"}]}}}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        D._save(dict(D.load(), enabled=True, token="t" * 60, guilds=[GUILD]))
        W._save(dict(W.load(), guild=GUILD))
        W._link_times.clear()
        D._starts.clear()
        D._starts_by_user.clear()
        L._stops.clear()
        J._starts.clear()

    def access(self, **kw):
        return A.save_settings(dict(enabled=True, **kw), actor="quentin")

    def list_on(self, **kw):
        L.save_settings(dict(enabled=True, **kw), actor="quentin")
        return L.sync(token="t")

    def press(self, cid, roles=(), did=ALICE, admin=False, kind=3, components=None, name=None):
        d = {"type": kind, "guild_id": GUILD, "token": "itoken", "id": "1",
             "member": {"user": {"id": did, "username": "alice"}, "roles": list(roles),
                        "permissions": "8" if admin else "0"},
             "data": {"custom_id": cid} if kind != 2 else {"name": name}}
        if components:
            d["data"]["components"] = components
        return L.answer(d)


# ---------------------------------------------------------------------------
# Discord access: which roles open each server
# ---------------------------------------------------------------------------
class Access(Fresh):
    def test_member_opens_everything(self):
        self.access(member_role=MEMBER, member_all=True)
        for s in self.servers:
            self.assertEqual(A.roles_for(s["key"]), [MEMBER])
        assert_mode(self, A.ACCESS_FILE, 0o600)

    def test_server_roles_only(self):
        self.access(servers={"minecraft-java": {"role": JAVA_ROLE}, "minecraft-bedrock": {"role": BEDROCK_ROLE}})
        self.assertEqual(A.roles_for("minecraft-java"), [JAVA_ROLE])
        self.assertTrue(A.may("minecraft-bedrock", [BEDROCK_ROLE]))
        self.assertFalse(A.may("minecraft-java", [BEDROCK_ROLE]))
        self.assertFalse(A.managed("minecraft-creative"))

    def test_mixed_member_server_roles_and_groups(self):
        self.access(member_role=MEMBER, member_all=False,
                    groups=[{"name": "Ages 10-16", "role": KIDS, "servers": ["minecraft-java", "minecraft-creative"]},
                            {"name": "Adults", "role": ADULTS, "servers": ["n-1a2b/minecraft-anarchy"]}],
                    servers={"minecraft-java": {"role": JAVA_ROLE, "member": True},
                             "minecraft-bedrock": {"member": True}})
        self.assertEqual(A.roles_for("minecraft-java"), [JAVA_ROLE, KIDS, MEMBER])
        self.assertEqual(A.roles_for("minecraft-bedrock"), [MEMBER])
        self.assertEqual(A.roles_for("minecraft-creative"), [KIDS])
        self.assertEqual(A.roles_for("n-1a2b/minecraft-anarchy"), [ADULTS])
        self.assertFalse(A.may("n-1a2b/minecraft-anarchy", [KIDS]))
        self.assertTrue(A.may("n-1a2b/minecraft-anarchy", [], is_admin=True))
        self.assertEqual(A.category_of("minecraft-creative"), "Ages 10-16")
        self.assertEqual(A.category_of("minecraft-bedrock"), "Minecraft servers")

    def test_off_decides_nothing(self):
        self.access(member_role=MEMBER)
        A.save_settings({"enabled": False})
        self.assertEqual(A.roles_for("minecraft-java"), [])
        self.assertIsNone(A.wl_row("minecraft-java"))

    def test_refusals(self):
        with self.assertRaises(A.AccessError):
            self.access()                                  # nothing to open servers with
        with self.assertRaises(A.AccessError):
            self.access(groups=[{"name": "Kids", "role": ""}])
        with self.assertRaises(A.AccessError):
            self.access(member_role="not-a-role")
        with self.assertRaises(A.AccessError):
            self.access(member_role=MEMBER, servers={"../etc": {"role": JAVA_ROLE}})

    def test_deleted_and_moved_servers(self):
        self.access(groups=[{"name": "Kids", "role": KIDS, "servers": ["minecraft-java"]}],
                    servers={"minecraft-java": {"role": JAVA_ROLE}})
        A.rename_server("minecraft-java", "n-1a2b/minecraft-java")
        self.assertEqual(A.roles_for("n-1a2b/minecraft-java"), [JAVA_ROLE, KIDS])
        A.forget_server("n-1a2b/minecraft-java")
        self.assertEqual(A.roles_for("n-1a2b/minecraft-java"), [])

    def test_whitelist_follows(self):
        W.save_settings({"enabled": True, "servers": {"*": {"mode": "off"}}}, actor="q")
        self.access(member_role=MEMBER, servers={"minecraft-bedrock": {"approval": True}})
        cfg = W.load()
        self.assertEqual(W._row(cfg, "minecraft-java")["roles"], [MEMBER])
        self.assertEqual(W._row(cfg, "minecraft-bedrock")["mode"], "approval")

    def test_make_role_and_trusted_invite(self):
        r = A.make_role("Ages 10-16", actor="quentin")
        self.assertEqual(r["name"], "Ages 10-16")
        self.assertTrue(any(x["id"] == r["id"] for x in D._status["guilds"][GUILD]["roles"]))
        code = A.make_invite(r["id"], actor="quentin")
        self.assertEqual(W.load()["invites"][code]["trust"], "trusted")
        self.assertEqual(W.load()["invites"][code]["role"], r["id"])
        self.assertEqual(A.load()["invites"][r["id"]], code)
        with self.assertRaises(A.AccessError):
            A.make_role("@everyone")

    def test_server_invite_order(self):
        A._save(dict(A.load(), invites={JAVA_ROLE: "javainv", KIDS: "kidsinv", MEMBER: "meminv"}))
        self.access(member_role=MEMBER, groups=[{"name": "Kids", "role": KIDS, "servers": ["minecraft-java",
                                                                                         "minecraft-creative"]}],
                    servers={"minecraft-java": {"role": JAVA_ROLE}})
        self.assertEqual(A.invite_for("minecraft-java"), "javainv")
        self.assertEqual(A.invite_for("minecraft-creative"), "kidsinv")
        self.assertEqual(A.invite_for("minecraft-bedrock"), "meminv")


# ---------------------------------------------------------------------------
# Where each server is listed
# ---------------------------------------------------------------------------
class Placement(Fresh):
    def page(self, server, **kw):
        J.save_page("local", server, dict(enabled=True, **kw), actor="quentin")

    def test_access_servers_get_their_own_channel_and_category(self):
        self.access(groups=[{"name": "Ages 10-16", "role": KIDS, "servers": ["minecraft-java", "minecraft-creative"]},
                            {"name": "Adults", "role": ADULTS, "servers": ["n-1a2b/minecraft-anarchy"]}],
                    servers={"minecraft-bedrock": {"role": BEDROCK_ROLE}})
        p = L.plan()["channels"]
        names = sorted(c["name"] for c in p.values())
        self.assertEqual(names, ["minecraft-bedrock", "minecraft-creative", "minecraft-java", "vps-minecraft-anarchy"])
        self.assertEqual(p["server:minecraft-java"]["category"], "Ages 10-16")
        self.assertEqual(p["server:n-1a2b/minecraft-anarchy"]["roles"], [ADULTS])

    def test_open_pages_go_in_servers(self):
        self.page("minecraft-java")
        self.page("minecraft-bedrock", access="permission", signin_panel=True,
                  rules=[{"who": "anyone", "see": True, "start": False}])
        p = L.plan()["channels"]
        self.assertEqual(list(p), [L.EVERYONE])
        self.assertEqual(p[L.EVERYONE]["name"], "servers")
        self.assertEqual(len(p[L.EVERYONE]["items"]), 2)

    def test_role_pages_and_panel_only_pages(self):
        with mock.patch.object(discordauth, "load", lambda: {"guild": GUILD, "client_id": "1", "secret": "s",
                                                             "join_url": "https://play.example.org", "enabled": True}), \
                mock.patch.object(discordauth, "configured", lambda cfg=None: True):
            self.page("minecraft-java", access="permission", signin_discord=True,
                      rules=[{"who": "discord_role:" + MOD, "see": True, "start": True, "stop": True}])
            self.page("minecraft-creative", access="permission", signin_discord=True,
                      rules=[{"who": "discord_role:" + MEMBER, "see": False, "start": True}])
        self.page("minecraft-bedrock", access="permission", signin_panel=True,
                  rules=[{"who": "panel:alice", "see": True}])
        p = L.plan()
        mod = p["channels"]["roles:" + MOD]
        self.assertEqual(mod["name"], "minecraft-java")            # one server there: named after it
        self.assertTrue(mod["items"][0]["aud"]["stop"])
        start_only = p["channels"]["roles:" + MEMBER]["items"][0]["aud"]
        self.assertFalse(start_only["see"])                         # Start only: no address
        self.assertTrue(start_only["start"])
        self.assertIn("minecraft-bedrock", [x["key"] for x in p["skipped"]])

    def test_unlisted_pages_only_when_ticked(self):
        self.page("minecraft-java", unlisted=True)
        self.assertEqual(L.plan()["channels"], {})
        self.page("minecraft-java", unlisted=True, show_in_discord=True)
        self.assertEqual(len(L.plan()["channels"][L.EVERYONE]["items"]), 1)

    def test_one_chosen_channel_takes_only_open_servers(self):
        self.access(servers={"minecraft-bedrock": {"role": BEDROCK_ROLE}})
        self.page("minecraft-java")
        L.save_settings({"enabled": True, "where": "channel", "channel": "8" * 18}, actor="q")
        p = L.plan()
        self.assertEqual(list(p["channels"]), [L.EVERYONE])
        self.assertIn("minecraft-bedrock", [x["key"] for x in p["skipped"]])

    def test_same_as_discord_access_page(self):
        self.access(member_role=MEMBER, member_all=False, servers={"minecraft-java": {"role": JAVA_ROLE}})
        with mock.patch.object(discordauth, "load", lambda: {"guild": GUILD, "client_id": "1", "secret": "s",
                                                             "join_url": "https://play.example.org", "enabled": True}), \
                mock.patch.object(discordauth, "configured", lambda cfg=None: True):
            self.page("minecraft-java", access="discord")
        cfg = J.page("minecraft-java")
        member = {"kind": "discord", "id": ALICE, "name": "a", "member": True, "roles": [JAVA_ROLE]}
        other = dict(member, roles=[MEMBER])
        got = J.abilities(cfg, "minecraft-java", member)
        self.assertEqual({k: got[k] for k in ("see", "start", "stop")}, {"see": True, "start": True, "stop": False})
        self.assertEqual(J.abilities(cfg, "minecraft-java", other)["see"], False)
        self.assertEqual(J.abilities(cfg, "minecraft-java", None)["see"], False)
        A._save(dict(A.load(), invites={JAVA_ROLE: "javainv"}))
        self.assertEqual(J.find(J.path_of(cfg))[1]["discord_invite"], "https://discord.gg/javainv")


# ---------------------------------------------------------------------------
# Keeping Discord in step
# ---------------------------------------------------------------------------
class Sync(Fresh):
    def test_channels_made_with_the_right_permissions(self):
        self.access(member_role=MEMBER, member_all=False,
                    groups=[{"name": "Ages 10-16", "role": KIDS, "servers": ["minecraft-java"]}],
                    servers={"minecraft-java": {"member": True}})
        self.list_on()
        cid = self.discord.by_name("minecraft-java")
        ch = self.discord.channels[cid]
        cat = self.discord.channels[ch["parent_id"]]
        self.assertEqual(cat["name"], "Ages 10-16")
        self.assertEqual(cat["type"], L.CHANNEL_CATEGORY)
        ow = {o["id"]: o for o in ch["permission_overwrites"]}
        self.assertTrue(int(ow[GUILD]["deny"]) & L.VIEW)             # @everyone can't open it
        for r in (KIDS, MEMBER):
            self.assertTrue(int(ow[r]["allow"]) & L.VIEW)
            self.assertTrue(int(ow[r]["deny"]) & L.SEND)             # read, never post
        self.assertTrue(int(ow[APP]["allow"]) & L.SEND)
        self.assertEqual(self.discord.titles("minecraft-java"), ["minecraft-java"])
        msg = next(iter(self.discord.messages[cid].values()))
        self.assertEqual(msg["flags"], L.SILENT)
        self.assertEqual(msg["allowed_mentions"], {"parse": []})

    def test_order_kept_with_edits_and_quiet_when_nothing_changed(self):
        for s in ("minecraft-java", "minecraft-bedrock", "minecraft-creative"):
            J.save_page("local", s, {"enabled": True}, actor="q")
        self.list_on()
        self.assertEqual(self.discord.titles("servers"), ["minecraft-bedrock", "minecraft-creative", "minecraft-java"])
        before = len(self.discord.writes())
        self.assertEqual(L.sync(token="t"), 0)                    # nothing changed: no calls
        self.assertEqual(len(self.discord.writes()), before)
        self.status["minecraft-java"] = summary("minecraft-java", status="online")
        self.assertEqual(L.sync(token="t"), 1)                    # one edit
        self.assertEqual(self.discord.writes()[-1][0], "PATCH")
        J.forget("local", "minecraft-bedrock")                    # removed: the slots move up, the last goes
        L.sync(token="t")
        self.assertEqual(self.discord.titles("servers"), ["minecraft-creative", "minecraft-java"])
        self.assertNotIn("POST", [m for m, p in self.discord.writes()[before + 1:]])

    def test_message_shows_status_address_and_buttons(self):
        J.save_page("local", "minecraft-java", {"enabled": True, "allow_start": True}, actor="q")
        with mock.patch("core.portforward.load", lambda: {"public_address": "play.example.org"}):
            self.list_on()
            msg = next(iter(self.discord.messages[self.discord.by_name("servers")].values()))
        e = msg["embeds"][0]
        self.assertIn("Stopped", e["description"])
        self.assertIn("`play.example.org`", e["description"])
        buttons = msg["components"][0]["components"]
        self.assertEqual(buttons[0]["url"], "https://play.example.org/join/java")
        self.assertEqual(buttons[1]["custom_id"], "rpl:start:minecraft-java")
        self.status["minecraft-java"] = summary("minecraft-java", status="online")
        with mock.patch("core.portforward.load", lambda: {"public_address": "play.example.org"}):
            L.sync(token="t")
            msg = next(iter(self.discord.messages[self.discord.by_name("servers")].values()))
        self.assertIn("2 of 20 players", msg["embeds"][0]["description"])
        self.assertNotIn("Steve", msg["embeds"][0]["description"])   # the page doesn't show names
        self.assertEqual([b.get("label") for b in msg["components"][0]["components"]], ["Join page"])

    def test_address_hidden_where_a_role_may_only_start(self):
        with mock.patch.object(discordauth, "load", lambda: {"guild": GUILD, "client_id": "1", "secret": "s",
                                                             "join_url": "https://play.example.org", "enabled": True}), \
                mock.patch.object(discordauth, "configured", lambda cfg=None: True):
            J.save_page("local", "minecraft-java", {"enabled": True, "access": "permission", "signin_discord": True,
                                                    "rules": [{"who": "discord_role:" + MEMBER, "start": True}]}, actor="q")
        with mock.patch("core.portforward.load", lambda: {"public_address": "play.example.org"}):
            self.list_on()
        msg = next(iter(self.discord.messages[self.discord.by_name("minecraft-java")].values()))
        self.assertNotIn("play.example.org`", msg["embeds"][0]["description"])

    def test_deleted_message_and_channel_are_put_back(self):
        for s in ("minecraft-java", "minecraft-bedrock"):
            J.save_page("local", s, {"enabled": True}, actor="q")
        self.list_on()
        cid = self.discord.by_name("servers")
        first = next(iter(self.discord.messages[cid]))
        self.discord.messages[cid].pop(first)                     # a moderator deleted the first message
        self.status["minecraft-bedrock"] = summary("minecraft-bedrock", "Bedrock", status="online")
        L.sync(token="t")
        self.assertEqual(self.discord.titles("servers"), ["minecraft-bedrock", "minecraft-java"])
        self.discord.channels.pop(cid)                            # the whole channel
        self.discord.messages.pop(cid)
        self.status["minecraft-java"] = summary("minecraft-java", status="online")
        L.sync(token="t")
        self.assertEqual(self.discord.titles("servers"), ["minecraft-bedrock", "minecraft-java"])

    def test_a_chosen_channel_that_refuses_gives_a_warning(self):
        J.save_page("local", "minecraft-java", {"enabled": True}, actor="q")
        self.discord.refuse.add("/channels/" + "8" * 18)
        L.save_settings({"enabled": True, "where": "channel", "channel": "8" * 18}, actor="q")
        L.sync(token="t")
        self.assertIn("Discord refused", L.load()["warning"])
        self.assertTrue(L.attention())

    def test_turning_off_removes_only_its_own(self):
        self.access(servers={"minecraft-java": {"role": JAVA_ROLE}})
        J.save_page("local", "minecraft-bedrock", {"enabled": True}, actor="q")
        self.list_on(picked={L.EVERYONE: "8" * 18})
        self.discord.channels["8" * 18] = {"id": "8" * 18, "name": "our-own", "type": 0}
        self.discord.messages["8" * 18] = {"42": {"content": "a human's message"}}
        L.sync(token="t")
        self.assertEqual(len(self.discord.messages["8" * 18]), 2)
        L.remove_all(remove_channels=True, token="t")
        self.assertEqual(self.discord.messages["8" * 18], {"42": {"content": "a human's message"}})
        self.assertIsNone(self.discord.by_name("minecraft-java"))   # the channel it made is gone
        self.assertIn("8" * 18, self.discord.channels)              # the picked one stays

    def test_switching_to_a_chosen_channel_removes_the_made_one(self):
        J.save_page("local", "minecraft-java", {"enabled": True}, actor="q")
        self.list_on()
        self.assertIsNotNone(self.discord.by_name("servers"))
        self.discord.channels["8" * 18] = {"id": "8" * 18, "name": "our-own", "type": 0}
        self.discord.messages["8" * 18] = {}
        L.save_settings({"where": "channel", "channel": "8" * 18}, actor="q")
        L.sync(token="t")
        self.assertIsNone(self.discord.by_name("servers"))
        self.assertEqual(len(self.discord.messages["8" * 18]), 1)

    def test_server_that_loses_its_roles_goes(self):
        self.access(servers={"minecraft-java": {"role": JAVA_ROLE}, "minecraft-bedrock": {"role": BEDROCK_ROLE}})
        self.list_on()
        self.assertIsNotNone(self.discord.by_name("minecraft-bedrock"))
        self.access(servers={"minecraft-java": {"role": JAVA_ROLE}})
        L.sync(token="t")
        self.assertIsNone(self.discord.by_name("minecraft-bedrock"))
        self.assertIsNotNone(self.discord.by_name("minecraft-java"))

    def test_role_change_updates_the_channel_permissions(self):
        self.access(servers={"minecraft-java": {"role": JAVA_ROLE}})
        self.list_on()
        cid = self.discord.by_name("minecraft-java")
        self.access(member_role=MEMBER, servers={"minecraft-java": {"role": JAVA_ROLE}})
        L.sync(token="t")
        self.assertEqual(self.discord.by_name("minecraft-java"), cid)        # same channel
        ids = {o["id"] for o in self.discord.channels[cid]["permission_overwrites"]}
        self.assertIn(MEMBER, ids)


# ---------------------------------------------------------------------------
# Buttons, Register and /servers
# ---------------------------------------------------------------------------
class Buttons(Fresh):
    def setUp(self):
        super().setUp()
        W.save_settings({"enabled": True, "servers": {"*": {"mode": "off"}}}, actor="q")
        self.access(member_role=MEMBER, member_all=False,
                    servers={"minecraft-java": {"role": JAVA_ROLE, "member": True},
                             "minecraft-bedrock": {"role": BEDROCK_ROLE, "member": True}})
        self.list_on()

    def test_register_button_shown(self):
        msg = next(iter(self.discord.messages[self.discord.by_name("minecraft-java")].values()))
        labels = [b["label"] for b in msg["components"][0]["components"]]
        self.assertEqual(labels, ["Start", "Register"])

    def test_start_checked_per_person(self):
        response, after = self.press("rpl:start:minecraft-java", roles=[BEDROCK_ROLE])
        self.assertIn("don't have a role", response["data"]["content"])
        self.assertIsNone(after)
        with mock.patch.object(J, "start_server", lambda *a, **k: True) as _, \
                mock.patch.object(D, "_wait_ready", lambda *a, **k: True):
            response, after = self.press("rpl:start:minecraft-java", roles=[JAVA_ROLE])
            self.assertEqual(response["data"]["flags"], D.EPHEMERAL)
            self.assertIn("Starting", response["data"]["content"])
            after()
        self.assertTrue(any("from the server list" in x for x in self.log))
        response, _ = self.press("rpl:start:minecraft-java", roles=[MEMBER], did=BOB)
        self.assertIn("already starting", response["data"]["content"])       # /start's limits apply
        msg_body = L.render({"server": JAVA, "page": None, "aud": L.audience("minecraft-java", None)[0]}, L.load())
        self.assertIn("Starting", msg_body["embeds"][0]["description"])

    def test_stop_only_for_discord_admins_here(self):
        self.status["minecraft-java"] = summary("minecraft-java", status="online")
        response, _ = self.press("rpl:stop:minecraft-java", roles=[JAVA_ROLE])
        self.assertIn("may stop", response["data"]["content"])
        with mock.patch.object(J, "stop_server", lambda *a, **k: True), mock.patch.object(J, "_busy", lambda s: None):
            response, _ = self.press("rpl:stop:minecraft-java", admin=True)
        self.assertIn("Stopping", response["data"]["content"])

    def test_register_per_server_with_different_names(self):
        form, _ = self.press("rpl:reg:minecraft-java", roles=[MEMBER])
        self.assertEqual(form["type"], 9)
        self.assertEqual(form["data"]["components"][0]["components"][0]["label"], "Java Edition name")
        form, _ = self.press("rpl:reg:minecraft-bedrock", roles=[MEMBER])
        self.assertEqual(form["data"]["components"][0]["components"][0]["label"], "Bedrock (Xbox) gamertag")
        with mock.patch("core.discordbot_wl._edit") as edit:
            _, after = self.press("rpl:regform:minecraft-java", roles=[MEMBER], kind=5,
                                  components=[{"components": [{"custom_id": "name", "value": "Steve"}]}])
            after()
            self.assertIn("whitelist as **Steve**", edit.call_args[0][1])
            _, after = self.press("rpl:regform:minecraft-bedrock", roles=[MEMBER], kind=5,
                                  components=[{"components": [{"custom_id": "name", "value": "SteveXbox"}]}])
            after()
        W.sync()
        self.assertEqual(self.lists.get("minecraft-java"), ["Steve"])
        self.assertEqual(self.lists.get("minecraft-bedrock"), ["SteveXbox"])
        with mock.patch("core.discordbot_wl._edit"):              # again on Java: replaced there only
            _, after = self.press("rpl:regform:minecraft-java", roles=[MEMBER], kind=5,
                                  components=[{"components": [{"custom_id": "name", "value": "Alex"}]}])
            after()
        W.sync()
        self.assertEqual(self.lists["minecraft-java"], ["Alex"])
        self.assertEqual(self.lists["minecraft-bedrock"], ["SteveXbox"])
        self.assertTrue(any("registered Alex on minecraft-java (was Steve)" in x for x in self.log))

    def test_server_role_only_reaches_its_server(self):
        response, _ = self.press("rpl:reg:minecraft-java", roles=[BEDROCK_ROLE])
        self.assertIn("don't have a role", response["data"]["content"])
        link, ok, why = W.register(BOB, "bob", "minecraft-bedrock", "Bedrock", "BobXbox", roles=[BEDROCK_ROLE])
        self.assertTrue(ok)
        W.sync()
        self.assertEqual(self.lists.get("minecraft-bedrock"), ["BobXbox"])
        self.assertFalse(self.lists.get("minecraft-java"))

    def test_stop_in_panel_forgets_starting(self):
        import core.discordbot as B
        B._starts["minecraft-java"] = time.time()
        J._starts["minecraft-java"] = time.time()
        self.assertEqual(J._public_state("minecraft-java", {"status": "offline"}), "starting")
        J.power_changed("minecraft-java", "stop")
        self.assertEqual(J._public_state("minecraft-java", {"status": "offline"}), "offline")
        self.assertNotIn("minecraft-java", B._starts)

    def test_discord_admin_without_role_may_play(self):
        link, ok, why = W.register(BOB, "bob", "minecraft-java", "Java", "Bob", roles=[], admin=True)
        self.assertTrue(ok, why)
        link, ok, why = W.register(BOB, "bob", "minecraft-java", "Java", "Bob", roles=[], admin=False)
        self.assertFalse(ok)

    def test_name_belongs_to_one_discord_account(self):
        W.register(ALICE, "alice", "minecraft-java", "Java", "Steve", roles=[MEMBER])
        with self.assertRaises(W.WhitelistError):
            W.register(BOB, "bob", "minecraft-java", "Java", "steve", roles=[MEMBER])
        with self.assertRaises(W.WhitelistError):
            W.link(BOB, "bob", java="Steve", roles=[MEMBER])

    def test_panel_wide_name_is_the_fallback_and_leave_keeps_it_off(self):
        W.link(ALICE, "alice", java="Steve", bedrock="SteveXbox", roles=[MEMBER])
        W.sync()
        self.assertEqual(self.lists.get("minecraft-java"), ["Steve"])
        response, _ = self.press("rpl:leave:minecraft-java", roles=[MEMBER])
        self.assertIn("left", response["data"]["content"])
        W.sync()
        self.assertEqual(self.lists["minecraft-java"], [])
        self.assertEqual(self.lists["minecraft-bedrock"], ["SteveXbox"])
        W.register(ALICE, "alice", "minecraft-java", "Java", "Steve", roles=[MEMBER])
        W.sync()
        self.assertEqual(self.lists["minecraft-java"], ["Steve"])

    def test_without_the_role_no_whitelist(self):
        link, ok, why = W.register(BOB, "bob", "minecraft-java", "Java", "Bobby", roles=[KIDS])
        self.assertFalse(ok)
        W.sync()
        self.assertFalse(self.lists.get("minecraft-java"))

    def test_moved_and_removed_servers_keep_names_right(self):
        W.register(ALICE, "alice", "minecraft-java", "Java", "Steve", roles=[MEMBER])
        W.rename_server("minecraft-java", "n-1a2b/minecraft-java")
        self.assertEqual(W.load()["links"][ALICE]["servers"]["n-1a2b/minecraft-java"]["name"], "Steve")
        W.forget_server("n-1a2b/minecraft-java")
        self.assertEqual(W.load()["links"][ALICE]["servers"], {})

    def test_servers_command_answers_per_person(self):
        def ask(roles):                # answers "thinking…" at once, then fills the private answer in
            response, after = self.press(None, roles=roles, kind=2, name="servers")
            self.assertEqual(response["type"], 5)
            self.assertEqual(response["data"]["flags"], D.EPHEMERAL)
            with mock.patch("core.discordbot_wl._edit") as edit:
                after()
            return edit.call_args[0][1]
        text = ask([BEDROCK_ROLE])
        self.assertIn("minecraft-bedrock", text)
        self.assertNotIn("minecraft-java", text)
        self.assertIn("no Minecraft server", ask([]))

    def test_other_discord_server_refused(self):
        d = {"type": 3, "guild_id": "2" * 18, "member": {"user": {"id": ALICE}, "roles": [MEMBER]},
             "data": {"custom_id": "rpl:start:minecraft-java"}}
        response, _ = L.answer(d)
        self.assertIn("community's Discord", response["data"]["content"])

    def test_bot_routes_list_interactions(self):
        response, after = D.answer({"type": 2, "guild_id": GUILD, "member": {"user": {"id": ALICE}, "roles": [MEMBER]},
                                    "data": {"name": "servers"}})
        self.assertEqual(response["type"], 5)
        with mock.patch("core.discordbot_wl._edit") as edit:
            after()
        self.assertIn("minecraft-java", edit.call_args[0][1])
        self.assertIn(L.SERVERS_COMMAND, D.commands())


if __name__ == "__main__":
    unittest.main()
