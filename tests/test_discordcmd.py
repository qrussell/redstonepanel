"""1.35: server commands from Discord (core/discordcmd.py).
Run: python -m unittest discover -s tests

Interactions are built by hand like Discord sends them; what would reach a server is recorded.
"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-discordcmd-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import auth, discordaccess as A, discordauth, discordbot as D, discordcmd as M, discordwl as W  # noqa: E402
from core import grants, joinpage  # noqa: E402

REAL_PLAYERS = M._players

GUILD = "111111111111111111"
APP = "999999999999999999"
MOD, MEMBER, BUILDER = "300000000000000006", "300000000000000001", "300000000000000007"
ALICE, BOB = "1100000000000000000", "1200000000000000000"
JAVA = {"key": "minecraft-java", "member": "local", "name": "minecraft-java", "edition": "Java", "where": ""}
BEDROCK = {"key": "minecraft-bedrock", "member": "local", "name": "minecraft-bedrock", "edition": "Bedrock", "where": ""}
NODE = {"key": "n-1a2b/minecraft-anarchy", "member": "n-1a2b", "name": "minecraft-anarchy", "edition": "Java",
        "where": "vps"}


def interaction(sub, opts, user=ALICE, roles=(MOD,), kind=2, focused=None, admin=False):
    options = [{"type": 3, "name": k, "value": v, **({"focused": True} if k == focused else {})} for k, v in opts.items()]
    return {"type": kind, "id": "1", "token": "itok", "guild_id": GUILD,
            "member": {"user": {"id": user, "username": "alice"}, "roles": list(roles),
                       "permissions": "8" if admin else "0"},
            "data": {"name": "mc", "options": [{"type": 1, "name": sub, "options": options}]}}


def press(custom_id, user=ALICE, roles=(MOD,)):
    return {"type": 3, "id": "2", "token": "btok", "guild_id": GUILD,
            "member": {"user": {"id": user, "username": "alice"}, "roles": list(roles)},
            "data": {"custom_id": custom_id}}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="rp-cmd-", dir=TMP)
        self.log, self.ran, self.edits, self.posts = [], [], [], []
        self.servers = [JAVA, BEDROCK, NODE]
        self.status = {s["key"]: "online" for s in self.servers}
        self.links = {}                       # discord id -> "panel:name"
        self.accounts = {}                    # "panel:name" -> role
        self.user_grants = {}                 # panel name -> {key: [perms]}
        self.own_names = {}

        def api(method, path, body=None, token=None, **kw):
            if path.startswith("/webhooks/"):
                self.edits.append(body["content"])
            elif path.startswith("/channels/"):
                self.posts.append((path, body["content"]))
            return {}

        def run(s, command):
            self.ran.append((s["key"], command))
            return "Done"

        patches = [
            mock.patch.object(M, "COMMANDS_FILE", os.path.join(self.dir, "discord-commands.json")),
            mock.patch.object(M, "_log", self.log.append),
            mock.patch.object(M, "_servers", lambda: list(self.servers)),
            mock.patch.object(M, "_run", run),
            mock.patch.object(M, "_own_names", lambda did: self.own_names.get(did, set())),
            mock.patch.object(M, "_players", lambda t: ["Steve", "Alex"]),
            mock.patch.object(A, "guild", lambda: GUILD),
            mock.patch.object(D, "api", api),
            mock.patch.object(D, "refresh_commands", lambda: None),
            mock.patch.dict(D._status, {"app_id": APP, "state": "online", "guilds": {GUILD: {"name": "Club"}}}),
            mock.patch.object(discordauth, "linked_account", lambda did, cfg=None: self.links.get(did)),
            mock.patch.object(discordauth, "blocked", lambda did, cfg=None: False),
            mock.patch.object(discordauth, "load", lambda: {"enabled": False, "roles": []}),
            mock.patch.object(auth, "account_role", lambda src, name: self.accounts.get(f"{src}:{name}")),
            mock.patch.object(grants, "get", lambda name: self.user_grants.get(name, {})),
            mock.patch.object(joinpage, "summary", lambda key, fresh=False: {"status": self.status[key]}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)
        for store in (M._pending, M._user_times, M._server_times, M._op_times):
            store.clear()

    def on(self, key="*", **row):
        M.save_settings({"servers": {key: {"enabled": True, **row}}}, actor="admin")

    def run_mc(self, d, now=1000):
        resp, after = M.answer(d, now=now)
        if after:
            after()
        return resp


class BuildTest(unittest.TestCase):
    def test_commands_are_built_from_checked_values(self):
        cases = [
            ("gamerule", {"rule": "keepInventory", "value": "TRUE"}, True, "gamerule keepInventory true"),
            ("gamerule", {"rule": "minecraft:keep_inventory", "value": "-3"}, True, "gamerule keep_inventory -3"),
            ("difficulty", {"level": "hard"}, True, "difficulty hard"),
            ("time", {"value": "midnight"}, False, "time set midnight"),
            ("weather", {"kind": "thunder"}, True, "weather thunder"),
            ("gamemode", {"mode": "creative", "player": "Steve_1"}, True, "gamemode creative Steve_1"),
            ("gamemode", {"mode": "survival", "player": "Kai Two"}, False, 'gamemode survival "Kai Two"'),
            ("kick", {"player": "Steve", "reason": "  spamming   chat "}, True, "kick Steve spamming chat"),
            ("whitelist", {"action": "add", "player": "Steve"}, True, "whitelist add Steve"),
            ("whitelist", {"action": "remove", "player": "Kai"}, False, 'allowlist remove "Kai"'),
            ("op", {"player": "Steve"}, True, "op Steve"),
            ("deop", {"player": "Kai"}, False, 'deop "Kai"'),
        ]
        for sub, opts, java, want in cases:
            self.assertEqual(M.build(sub, opts, java), want)
            self.assertTrue(M.is_allowed_shape(want), want)

    def test_nothing_else_gets_through(self):
        bad = [("gamerule", {"rule": "keepInventory true\nop Steve", "value": "true"}),
               ("gamerule", {"rule": "keepInventory", "value": "true; op Steve"}),
               ("gamerule", {"rule": "keepInventory", "value": "99999999"}),
               ("difficulty", {"level": "insane"}),
               ("gamemode", {"mode": "creative", "player": "@a"}),
               ("gamemode", {"mode": "creative", "player": "Steve op Alex"}),
               ("kick", {"player": "Steve", "reason": 'x" @a'}),
               ("whitelist", {"action": "reload", "player": "Steve"}),
               ("op", {"player": "@p"}),
               ("stop", {})]
        for sub, opts in bad:
            with self.assertRaises(M.CommandError, msg=(sub, opts)):
                M.build(sub, opts, True)
        with self.assertRaises(M.CommandError):
            M.build("gamemode", {"mode": "creative", "player": 'Kai" @a "'}, False)
        self.assertEqual(M.build("kick", {"player": "Steve", "reason": "a\nstop"}, True), "kick Steve a stop",
                         "a reason stays one line of text")

    def test_shapes(self):
        for cmd in ("stop", "op @a", "say hi", "gamemode creative @a", "execute as @a run op Steve",
                    "kick Steve hi\nstop", 'op "Kai" extra', "gamerule keepInventory true extra"):
            self.assertFalse(M.is_allowed_shape(cmd), cmd)


class SettingsTest(Base):
    def test_defaults_are_off_and_safe(self):
        r = M.row("minecraft-java")
        self.assertFalse(r["enabled"])
        self.assertFalse(r["allow_op"])
        self.assertNotIn("op", r["commands"])
        self.assertEqual(r["gamemodes"], ["survival", "adventure"])
        self.assertFalse(M.enabled_anywhere())
        self.on()
        self.assertTrue(M.enabled_anywhere())

    def test_a_server_row_overrides_every_server(self):
        self.on(commands=["time", "weather"])
        M.save_settings({"servers": {"minecraft-java": {"enabled": True, "commands": ["gamerule"],
                                                        "gamerules": "keepInventory, mobGriefing"}}})
        self.assertEqual(M.row("minecraft-bedrock")["commands"], ["time", "weather"])
        self.assertEqual(M.row("minecraft-java")["commands"], ["gamerule"])
        self.assertEqual(M.row("minecraft-java")["gamerules"], ["keepInventory", "mobGriefing"])
        M.save_settings({"servers": {"minecraft-java": None}})
        self.assertEqual(M.row("minecraft-java")["commands"], ["time", "weather"])

    def test_bad_settings_are_refused(self):
        for bad in ({"servers": {"*": {"commands": ["stop"]}}}, {"servers": {"*": {"gamemodes": ["god"]}}},
                    {"servers": {"*": {"gamerules": "keep inventory; op"}}}, {"servers": {"../x": {}}},
                    {"roles": [{"role": "Moderators", "groups": ["world"]}]},
                    {"roles": [{"role": MOD, "groups": ["admin"]}]}, {"audit_channel": "#log"}):
            with self.assertRaises(M.CommandError, msg=bad):
                M.save_settings(bad)

    def test_forget_and_rename(self):
        self.on("minecraft-java")
        M.save_settings({"roles": [{"role": MOD, "servers": ["minecraft-java"], "groups": ["world"]}]})
        M.rename_server("minecraft-java", "n-1a2b/minecraft-java")
        self.assertEqual(M.load()["roles"][0]["servers"], ["n-1a2b/minecraft-java"])
        M.forget_server("n-1a2b/minecraft-java")
        self.assertEqual(M.load()["roles"], [])
        self.assertNotIn("n-1a2b/minecraft-java", M.load()["servers"])

    def test_gamerule_names_match_old_and_new(self):
        self.assertEqual(M.norm_rule("keep_inventory"), M.norm_rule("keepInventory"))
        self.assertEqual(M.norm_rule("advance_time"), M.norm_rule("doDaylightCycle"))
        self.assertNotEqual(M.norm_rule("pvp"), M.norm_rule("keepInventory"))

    def test_mc_is_registered_only_when_on(self):
        with mock.patch.object(W, "load", lambda: {"enabled": False}), \
                mock.patch("core.discordlist.load", lambda: {"enabled": False}):
            self.assertNotIn("mc", [c["name"] for c in D.commands()])
            self.on()
            self.assertIn("mc", [c["name"] for c in D.commands()])


class RightsTest(Base):
    def test_nobody_by_default_not_even_discord_admins(self):
        self.on()
        r = M.rights(ALICE, [MOD], "minecraft-java")
        self.assertFalse(any(r.values()))
        resp = self.run_mc(interaction("time", {"server": "minecraft-java", "value": "day"}, admin=True))
        self.assertIn("may not change", resp["data"]["content"])
        self.assertEqual(self.ran, [])
        self.assertIn("was refused `time set day`", self.log[-1])

    def test_linked_panel_accounts_follow_their_permissions(self):
        self.on()
        self.links = {ALICE: "panel:alex", BOB: "linux:quentin"}
        self.accounts = {"panel:alex": "user", "linux:quentin": "admin"}
        self.user_grants = {"alex": {"minecraft-java": ["view", "console"]}}
        r = M.rights(ALICE, [], "minecraft-java")
        self.assertEqual((r["world"], r["players"], r["ops"]), (True, False, False))
        self.assertFalse(M.rights(ALICE, [], "minecraft-bedrock")["world"])
        self.assertTrue(all(M.rights(BOB, [], "minecraft-bedrock").values()))
        self.accounts["panel:alex"] = None                    # disabled
        self.assertFalse(M.rights(ALICE, [], "minecraft-java")["world"])

    def test_role_rows(self):
        self.on()
        M.save_settings({"roles": [{"role": MOD, "servers": ["*"], "groups": ["world", "players"]},
                                   {"role": BUILDER, "servers": ["minecraft-java"], "groups": ["players"], "creative": True}]})
        r = M.rights(ALICE, [MOD], "minecraft-bedrock")
        self.assertEqual((r["world"], r["players"], r["ops"], r["creative"]), (True, True, False, False))
        self.assertTrue(M.rights(ALICE, [BUILDER], "minecraft-java")["creative"])
        self.assertFalse(M.rights(ALICE, [BUILDER], "minecraft-bedrock")["players"])

    def test_signin_role_grants_count(self):
        self.on()
        with mock.patch.object(discordauth, "load", lambda: {"enabled": True, "roles": [
                {"role": MEMBER, "servers": ["minecraft-java"], "perms": ["view", "players"]}]}):
            r = M.rights(ALICE, [MEMBER], "minecraft-java")
        self.assertEqual((r["world"], r["players"], r["ops"]), (False, True, False))


class CommandTest(Base):
    def setUp(self):
        super().setUp()
        M.save_settings({"servers": {"*": {"enabled": True}},
                         "roles": [{"role": MOD, "servers": ["*"], "groups": ["world", "players"]}]})

    def test_a_command_runs_and_is_logged(self):
        resp = self.run_mc(interaction("gamerule", {"server": "minecraft-java", "rule": "keepInventory", "value": "true"}))
        self.assertEqual(resp["type"], 5, "deferred, private")
        self.assertEqual(resp["data"]["flags"], M.EPHEMERAL)
        self.assertEqual(self.ran, [("minecraft-java", "gamerule keepInventory true")])
        self.assertIn("Ran `gamerule keepInventory true` on **minecraft-java**", self.edits[-1])
        self.assertIn("discord:alice (1100000000000000000) ran `gamerule keepInventory true` on minecraft-java (Club).",
                      self.log[-1])

    def test_the_server_must_allow_it(self):
        M.save_settings({"servers": {"minecraft-java": {"enabled": True, "commands": ["time"], "gamerules": ["pvp"]}}})
        resp = self.run_mc(interaction("weather", {"server": "minecraft-java", "kind": "rain"}))
        self.assertIn("isn't allowed on this server", resp["data"]["content"])
        M.save_settings({"servers": {"minecraft-java": {"commands": ["gamerule"]}}})
        resp = self.run_mc(interaction("gamerule", {"server": "minecraft-java", "rule": "keepInventory", "value": "true"}))
        self.assertIn("isn't one this server allows", resp["data"]["content"])
        self.run_mc(interaction("gamerule", {"server": "minecraft-java", "rule": "pvp", "value": "false"}))
        self.assertEqual(self.ran, [("minecraft-java", "gamerule pvp false")])
        M.save_settings({"servers": {"minecraft-java": {"enabled": False}}})
        resp = self.run_mc(interaction("gamerule", {"server": "minecraft-java", "rule": "pvp", "value": "true"}))
        self.assertIn("off for this server", resp["data"]["content"])

    def test_creative_needs_its_own_tick(self):
        resp = self.run_mc(interaction("gamemode", {"server": "minecraft-java", "mode": "creative", "player": "Steve"}))
        self.assertIn("Creative mode isn't allowed", resp["data"]["content"])
        M.save_settings({"servers": {"minecraft-java": {"enabled": True, "gamemodes": list(M.GAMEMODES)}}})
        resp = self.run_mc(interaction("gamemode", {"server": "minecraft-java", "mode": "creative", "player": "Steve"}))
        self.assertIn("may not set Creative", resp["data"]["content"])
        self.run_mc(interaction("gamemode", {"server": "minecraft-java", "mode": "adventure", "player": "Steve"}))
        self.assertEqual(self.ran, [("minecraft-java", "gamemode adventure Steve")])

    def test_a_stopped_server_and_limits(self):
        self.status["minecraft-java"] = "offline"
        resp = self.run_mc(interaction("time", {"server": "minecraft-java", "value": "day"}))
        self.assertIn("isn't running", resp["data"]["content"])
        self.status["minecraft-java"] = "online"
        for i in range(M.PER_USER):
            self.run_mc(interaction("time", {"server": "minecraft-java", "value": "day"}), now=2000 + i)
        resp = self.run_mc(interaction("time", {"server": "minecraft-java", "value": "day"}), now=2030)
        self.assertIn("Too many commands", resp["data"]["content"])
        self.assertEqual(len(self.ran), M.PER_USER)

    def test_a_failure_is_said_and_logged(self):
        with mock.patch.object(M, "_run", mock.Mock(side_effect=M.CommandError("RCON isn't set up"))):
            self.run_mc(interaction("time", {"server": "minecraft-java", "value": "day"}))
        self.assertIn("didn't run", self.edits[-1])
        self.assertIn("which failed: RCON isn't set up", self.log[-1])

    def test_audit_channel(self):
        M.save_settings({"audit_channel": "555555555555555555"})
        self.run_mc(interaction("time", {"server": "minecraft-java", "value": "day"}))
        self.assertEqual(self.posts[-1][0], "/channels/555555555555555555/messages")
        self.assertIn("ran `time set day`", self.posts[-1][1])

    def test_other_guilds_and_unknown_servers(self):
        d = interaction("time", {"server": "minecraft-java", "value": "day"})
        d["guild_id"] = "222222222222222222"
        self.assertIn("community's Discord", self.run_mc(d)["data"]["content"])
        resp = self.run_mc(interaction("time", {"server": "nope", "value": "day"}))
        self.assertIn("no such server", resp["data"]["content"])


class OpTest(Base):
    def setUp(self):
        super().setUp()
        M.save_settings({"servers": {"*": {"enabled": True, "commands": list(M.SUBCOMMANDS), "allow_op": True}},
                         "roles": [{"role": MOD, "servers": ["*"], "groups": ["players", "ops"]}]})

    def confirm_id(self, resp):
        return resp["data"]["components"][0]["components"][0]["custom_id"]

    def test_op_asks_for_confirm_then_runs(self):
        resp = self.run_mc(interaction("op", {"server": "minecraft-java", "player": "Steve"}))
        self.assertIn("Confirm", resp["data"]["content"])
        self.assertEqual(self.ran, [])
        resp = self.run_mc(press(self.confirm_id(resp)), now=1010)
        self.assertEqual(resp["type"], 7)
        self.assertEqual(self.ran, [("minecraft-java", "op Steve")])
        self.assertIn("ran `op Steve`", self.log[-1])

    def test_only_the_asker_within_a_minute(self):
        resp = self.run_mc(interaction("op", {"server": "minecraft-java", "player": "Steve"}))
        cid = self.confirm_id(resp)
        self.assertIn("isn't yours", self.run_mc(press(cid, user=BOB))["data"]["content"])
        self.assertIn("too long", self.run_mc(press(cid), now=1000 + M.CONFIRM_SECONDS + 1)["data"]["content"])
        self.assertIn("gone", self.run_mc(press(cid), now=1001)["data"]["content"])
        resp = self.run_mc(interaction("op", {"server": "minecraft-java", "player": "Steve"}))
        self.assertIn("Cancelled", self.run_mc(press(self.confirm_id(resp).replace("confirm", "cancel")))["data"]["content"])
        self.assertEqual(self.ran, [])

    def test_rules_are_checked_again_on_confirm(self):
        resp = self.run_mc(interaction("op", {"server": "minecraft-java", "player": "Steve"}))
        M.save_settings({"servers": {"minecraft-java": {"enabled": True, "allow_op": False}}})
        self.assertIn("isn't allowed", self.run_mc(press(self.confirm_id(resp)))["data"]["content"])
        self.assertEqual(self.ran, [])

    def test_op_needs_allow_op_and_an_ops_grant(self):
        M.save_settings({"servers": {"minecraft-bedrock": {"enabled": True, "commands": list(M.SUBCOMMANDS),
                                                           "allow_op": False}}})
        self.assertIn("Op from Discord isn't allowed",
                      self.run_mc(interaction("op", {"server": "minecraft-bedrock", "player": "Kai"}))["data"]["content"])
        M.save_settings({"roles": [{"role": MOD, "servers": ["*"], "groups": ["players"]}]})
        self.assertIn("may not give or take op",
                      self.run_mc(interaction("op", {"server": "minecraft-java", "player": "Steve"}))["data"]["content"])

    def test_nobody_ops_themselves_except_panel_admins(self):
        self.own_names = {ALICE: {"alice_mc"}}
        resp = self.run_mc(interaction("op", {"server": "minecraft-java", "player": "Alice_MC"}))
        self.assertIn("can't op your own", resp["data"]["content"])
        self.links, self.accounts = {ALICE: "panel:alice"}, {"panel:alice": "admin"}
        resp = self.run_mc(interaction("op", {"server": "minecraft-java", "player": "Alice_MC"}))
        self.assertIn("Confirm", resp["data"]["content"])

    def test_op_limit(self):
        for i in range(M.OPS_PER_HOUR):
            r = self.run_mc(interaction("deop", {"server": "minecraft-java", "player": "Steve"}), now=1000 + 10 * i)
            self.assertEqual(r["type"], 5)
        r = self.run_mc(interaction("deop", {"server": "minecraft-java", "player": "Steve"}), now=1100)
        self.assertIn("a few times this hour", r["data"]["content"])


class RunLocalTest(Base):
    def test_online_mode_off_refuses_op_and_shapes_are_checked(self):
        from core import discordchat, manager
        with mock.patch.object(discordchat, "_local", lambda name: ("/srv/x", True)), \
                mock.patch.object(manager, "read_properties", lambda d: {"online-mode": "false", "enable-rcon": "true",
                                                                         "rcon.password": "pw", "rcon.port": "25575"}), \
                mock.patch("core.rcon.command", lambda *a: "Made Steve a server operator") as _:
            with self.assertRaises(M.CommandError) as e:
                M.run_local("minecraft-java", "op Steve")
            self.assertIn("online-mode off", str(e.exception))
            with self.assertRaises(M.CommandError):
                M.run_local("minecraft-java", "stop")
            self.assertEqual(M.run_local("minecraft-java", "deop Steve"), "Made Steve a server operator")

    def test_rcon_not_set_up_is_said_not_fixed(self):
        from core import discordchat, manager
        with mock.patch.object(discordchat, "_local", lambda name: ("/srv/x", True)), \
                mock.patch.object(manager, "read_properties", lambda d: {"enable-rcon": "false"}):
            with self.assertRaises(M.CommandError) as e:
                M.run_local("minecraft-java", "time set day")
        self.assertIn("Live Chat", str(e.exception))


class AutocompleteTest(Base):
    def setUp(self):
        super().setUp()
        M.save_settings({"servers": {"*": {"enabled": True}, "minecraft-bedrock": {"enabled": False}},
                         "roles": [{"role": MOD, "servers": ["*"], "groups": ["world", "players"]}]})

    def choices(self, d):
        return [c["value"] for c in M.answer(d, now=1000)[0]["data"]["choices"]]

    def test_servers_rules_and_players(self):
        self.assertEqual(self.choices(interaction("time", {"server": ""}, kind=4, focused="server")),
                         ["minecraft-java", "n-1a2b/minecraft-anarchy"])
        self.assertEqual(self.choices(interaction("time", {"server": ""}, kind=4, focused="server", roles=())), [])
        rules = self.choices(interaction("gamerule", {"server": "minecraft-java", "rule": "keep"}, kind=4, focused="rule"))
        self.assertEqual(rules, ["keep_inventory", "keepInventory"])
        M.save_settings({"servers": {"minecraft-java": {"enabled": True, "gamerules": ["pvp"]}}})
        self.assertEqual(self.choices(interaction("gamerule", {"server": "minecraft-java", "rule": ""}, kind=4,
                                                  focused="rule")), ["pvp"])
        self.assertEqual(self.choices(interaction("kick", {"server": "minecraft-java", "player": "st"}, kind=4,
                                                  focused="player")), ["Steve"])


class PlayerNamesTest(Base):
    """1.38.7: /mc offers the names of players on a node's server too, and in a general channel (where the
    player is asked before the server) the players of every server the member may use."""
    def setUp(self):
        super().setUp()
        M.save_settings({"servers": {"*": {"enabled": True}, "minecraft-bedrock": {"enabled": False}},
                         "roles": [{"role": MOD, "servers": ["*"], "groups": ["world", "players"]}]})
        from core import chatassist, cluster, cluster_client, moderation
        self.calls = []
        self.node_answer = {"online": ["Kai", "bad name!"], "known": ["Steve", "Zed"]}

        def call_node(node, method, path, body=None, timeout=None, role=None, **kw):
            self.calls.append((node["id"], method, path, timeout, role))
            if isinstance(self.node_answer, Exception):
                raise self.node_answer
            return self.node_answer

        lists = {"minecraft-java": (["Steve"], ["Alex"]), "minecraft-bedrock": (["Gamer Tag"], [])}
        M._players_cache.clear()
        for p in (mock.patch.object(M, "_players", REAL_PLAYERS),
                  mock.patch.object(cluster, "find_node", lambda member: {"id": member} if member == "n-1a2b" else None),
                  mock.patch.object(cluster_client, "call_node", call_node),
                  mock.patch.object(moderation, "online", lambda name: (lists[name][0], "rcon")),
                  mock.patch.object(chatassist, "known_players", lambda name, online=(): lists[name][1])):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(M._players_cache.clear)

    def choices(self, opts, focused="player", sub="kick", **kw):
        return [c["value"] for c in M.answer(interaction(sub, opts, kind=4, focused=focused, **kw),
                                             now=1000)[0]["data"]["choices"]]

    def test_a_nodes_server_is_asked_through_the_cluster(self):
        self.assertEqual(self.choices({"player": "", "server": NODE["key"]}), ["Kai", "Steve", "Zed"])
        self.assertEqual(self.calls, [("n-1a2b", "GET", "/api/servers/minecraft-anarchy/chat/assist",
                                       M.PLAYERS_TIMEOUT, "admin")])

    def test_a_nodes_list_is_kept_a_little_while_and_used_when_the_node_is_slow(self):
        t = M._players_cache
        self.assertEqual(M._players(NODE, now=100), ["Kai", "Steve", "Zed"])
        self.assertEqual(M._players(NODE, now=105), ["Kai", "Steve", "Zed"])
        self.assertEqual(len(self.calls), 1)
        self.node_answer = OSError("timed out")
        self.assertEqual(M._players(NODE, now=100 + M.PLAYERS_TTL + 1), ["Kai", "Steve", "Zed"])
        self.assertEqual(len(self.calls), 2)
        t.clear()
        self.assertEqual(M._players(NODE, now=500), [])

    def test_a_gone_node_gives_no_names(self):
        self.assertEqual(M._players({**NODE, "member": "n-ffff", "key": "n-ffff/minecraft-anarchy"}), [])
        self.assertEqual(self.calls, [])

    def test_local_servers_still_work(self):
        self.assertEqual(self.choices({"player": "", "server": "minecraft-java"}), ["Steve", "Alex"])
        self.assertEqual(self.calls, [])

    def test_without_a_server_every_allowed_servers_players_are_offered(self):
        # Bedrock is switched off for /mc, so its player isn't offered; online players come first
        self.assertEqual(self.choices({"player": ""}), ["Steve", "Kai", "Alex", "Zed"])
        self.assertEqual(self.choices({"player": "z"}), ["Zed"])

    def test_without_a_server_only_servers_the_member_may_use(self):
        self.assertEqual(self.choices({"player": ""}, roles=()), [])
        self.assertEqual(self.calls, [])

    def test_a_slow_server_is_left_out_not_waited_for(self):
        import threading
        gate = threading.Event()
        self.addCleanup(gate.set)
        real = M._player_lists

        def slow(target, now=None):
            if target["member"] != "local":
                gate.wait(5)
                return ["Late"], []
            return real(target, now)
        with mock.patch.object(M, "_player_lists", slow), mock.patch.object(M, "PLAYERS_DEADLINE", 0.2):
            self.assertEqual(self.choices({"player": ""}), ["Steve", "Alex"])


class ServerChannelTest(Base):
    """1.35.1: in a server's own channel /mc needs no server, and means that channel's server."""
    JC, BC = "400000000000000001", "400000000000000002"

    def setUp(self):
        super().setUp()
        M.save_settings({"servers": {"*": {"enabled": True}},
                         "roles": [{"role": MOD, "servers": ["*"], "groups": ["world", "players"]}]})
        from core import discordchat, discordlist
        chans = {"minecraft-java": self.JC, "minecraft-bedrock": self.BC, NODE["key"]: self.BC}   # Bedrock shares
        self.extra = [mock.patch.object(discordchat, "channels_of", lambda cfg=None, servers=None: dict(chans)),
                      mock.patch.object(discordlist, "load", lambda: {}),
                      mock.patch.object(discordlist, "own_channel", lambda key, cfg=None: "")]
        for p in self.extra:
            p.start()
            self.addCleanup(p.stop)

    def mc(self, sub, opts, channel, **kw):
        d = interaction(sub, opts, **kw)
        d["channel_id"] = channel
        return d

    def test_no_server_needed_in_its_own_channel(self):
        self.run_mc(self.mc("time", {"value": "day"}, self.JC))
        self.assertEqual(self.ran, [("minecraft-java", "time set day")])

    def test_naming_the_same_server_is_fine_another_is_refused(self):
        self.run_mc(self.mc("time", {"value": "day", "server": "minecraft-java"}, self.JC))
        self.assertEqual(len(self.ran), 1)
        resp = self.run_mc(self.mc("time", {"value": "day", "server": "minecraft-bedrock"}, self.JC))
        self.assertIn("This channel is for minecraft-java", resp["data"]["content"])
        self.assertEqual(len(self.ran), 1)

    def test_elsewhere_a_server_is_needed(self):
        resp = self.run_mc(self.mc("time", {"value": "day"}, "400000000000000099"))
        self.assertIn("Pick a server", resp["data"]["content"])
        self.assertEqual(self.ran, [])
        self.run_mc(self.mc("time", {"value": "day", "server": "minecraft-java"}, "400000000000000099"))
        self.assertEqual(self.ran, [("minecraft-java", "time set day")])

    def test_a_channel_shared_by_two_servers_is_not_one_servers(self):
        resp = self.run_mc(self.mc("time", {"value": "day"}, self.BC))
        self.assertIn("Pick a server", resp["data"]["content"])

    def test_autocomplete_lists_only_this_channels_server(self):
        d = self.mc("time", {"server": ""}, self.JC, kind=4, focused="server")
        self.assertEqual([c["value"] for c in M.answer(d, now=1000)[0]["data"]["choices"]], ["minecraft-java"])
        d = self.mc("time", {"server": ""}, "400000000000000099", kind=4, focused="server")
        self.assertEqual(len(M.answer(d, now=1000)[0]["data"]["choices"]), 3)

    def test_player_autocomplete_follows_the_channel(self):
        d = self.mc("kick", {"player": "st"}, self.JC, kind=4, focused="player")
        self.assertEqual([c["value"] for c in M.answer(d, now=1000)[0]["data"]["choices"]], ["Steve"])

    def test_the_server_option_is_last_and_optional(self):
        for sub in M.MC_COMMAND["options"]:
            opts = sub["options"]
            server = [o for o in opts if o["name"] == "server"][0]
            self.assertFalse(server["required"])
            self.assertEqual(opts[-1]["name"], "server")
            req = [o["required"] for o in opts]
            self.assertEqual(req, sorted(req, reverse=True), sub["name"])    # required ones first


if __name__ == "__main__":
    unittest.main()
