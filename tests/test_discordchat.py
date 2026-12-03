"""1.34: Minecraft chat in Discord (core/discordchat.py).
Run: python -m unittest discover -s tests

Discord is a stand-in (FakeDiscord) that keeps channels and messages; game servers are log files
in a temporary folder, and what is sent to them is recorded instead of reaching RCON or a console.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-discordchat-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import discordaccess as A, discordbot as D, discordchat as C, discordlist as L, discordwl as W  # noqa: E402
from core import manager  # noqa: E402

GUILD = "111111111111111111"
APP = "999999999999999999"
MEMBER, MOD = "300000000000000001", "300000000000000006"
ALICE, BOB = "1100000000000000000", "1200000000000000000"
JAVA = {"key": "minecraft-java", "member": "local", "name": "minecraft-java", "edition": "Java", "where": ""}
BEDROCK = {"key": "minecraft-bedrock", "member": "local", "name": "minecraft-bedrock", "edition": "Bedrock", "where": ""}
NODE = {"key": "n-1a2b/minecraft-anarchy", "member": "n-1a2b", "name": "minecraft-anarchy", "edition": "Java",
        "where": "vps"}


class FakeDiscord:
    def __init__(self):
        self.channels, self.posts, self.calls, self.reactions = {}, [], [], []
        self.n, self.fail = 7000000000000000000, {}

    def __call__(self, method, path, body=None, token=None, **kw):
        self.calls.append((method, path))
        for prefix, status in self.fail.items():
            if path.startswith(prefix):
                raise D.ApiError(status, "nope")
        parts = path.strip("/").split("/")
        if parts[0] == "guilds" and parts[2] == "channels" and method == "POST":
            self.n += 1
            cid = str(self.n)
            self.channels[cid] = dict(body, id=cid)
            return {"id": cid}
        if parts[0] == "channels" and len(parts) == 2 and method == "PATCH":
            if parts[1] not in self.channels:
                raise D.ApiError(404, "Unknown Channel")
            self.channels[parts[1]].update(body)
            return {}
        if parts[0] == "channels" and len(parts) == 2 and method == "DELETE":
            if self.channels.pop(parts[1], None) is None:
                raise D.ApiError(404, "Unknown Channel")
            return {}
        if parts[0] == "channels" and parts[2] == "messages" and method == "POST":
            self.posts.append((parts[1], body))
            return {"id": "1"}
        if "reactions" in parts:
            self.reactions.append((parts[1], parts[3], parts[5]))
            return None
        return {}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="rp-chat-", dir=TMP)
        d = os.path.join(self.dir, "data")
        os.makedirs(d)
        self.discord = FakeDiscord()
        C._explained_at.clear()
        self.log, self.sent = [], []
        self.servers = [JAVA, BEDROCK, NODE]
        self.status = {s["key"]: "online" for s in self.servers}
        self.folders = {}
        for s in (JAVA, BEDROCK):
            f = os.path.join(self.dir, s["name"])
            os.makedirs(os.path.join(f, "logs"))
            self.folders[s["name"]] = f
        self.roles = {}
        patches = [
            mock.patch.object(C, "CHAT_FILE", os.path.join(d, "discord-chat.json")),
            mock.patch.object(A, "ACCESS_FILE", os.path.join(d, "discord-access.json")),
            mock.patch.object(L, "LIST_FILE", os.path.join(d, "discord-serverlist.json")),
            mock.patch.object(W, "WL_FILE", os.path.join(d, "discord-whitelist.json")),
            mock.patch.object(D, "DISCORD_FILE", os.path.join(d, "discord.json")),
            mock.patch.object(C, "_log", self.log.append),
            mock.patch.object(C, "_servers", lambda: list(self.servers)),
            mock.patch.object(D, "_all_servers", lambda fresh=False: list(self.servers)),
            mock.patch.object(D, "api", self.discord),
            mock.patch.object(A, "guild", lambda: GUILD),
            mock.patch.object(A, "roles_for", lambda key, cfg=None: list(self.roles.get(key, []))),
            mock.patch.object(A, "category_of", lambda key, cfg=None: "Minecraft servers"),
            mock.patch.object(C, "_local", lambda name: (self.folders[name], name != "minecraft-bedrock")),
            mock.patch.object(manager, "CHAT_DIR", d),
            mock.patch.object(C, "_relay", lambda s, cmd: self.sent.append((s["key"], cmd))),
            mock.patch.object(C, "_status", lambda key: self.status[key]),
            mock.patch.dict(D._status, {"app_id": APP, "state": "online"}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)
        C._tails.clear()
        C._queues.clear()
        C._said.clear()
        C._channel_times.clear()
        C._warned.clear()

    def write(self, server, *lines, name=None):
        f = self.folders[server]
        path = os.path.join(f, "logs", "latest.log") if server != "minecraft-bedrock" else os.path.join(f, "server.log")
        with open(name or path, "a", encoding="utf-8") as fh:
            for ln in lines:
                fh.write(ln + "\n")
        return path

    def turn_on(self, key="*", **row):
        C.save_settings({"servers": {key: {"mode": "out", **row}}}, actor="admin")


class ParseTest(unittest.TestCase):
    def test_java_lines(self):
        cases = {
            "[10:00:00] [Server thread/INFO]: <Steve> hello there": {"ev": "chat", "name": "Steve", "text": "hello there"},
            "[10:00:00] [Server thread/INFO]: [Not Secure] <Alex> hi": {"ev": "chat", "name": "Alex", "text": "hi"},
            "[10:00:00 INFO]: <Steve> paper chat": {"ev": "chat", "name": "Steve", "text": "paper chat"},
            "[10:00:00] [Server thread/INFO] (Minecraft) <Steve> fabric": {"ev": "chat", "name": "Steve", "text": "fabric"},
            "[10:00:00] [Server thread/INFO]: Steve joined the game": {"ev": "join", "name": "Steve"},
            "[10:00:00] [Server thread/INFO]: Steve[/203.0.113.7:5] joined the game": {"ev": "join", "name": "Steve"},
            "[10:00:00] [Server thread/INFO]: Steve left the game": {"ev": "leave", "name": "Steve"},
            '[10:00:00] [Server thread/INFO]: Done (3.512s)! For help, type "help"': {"ev": "started"},
            "[10:00:00] [Server thread/INFO]: Stopping server": {"ev": "stopped"},
        }
        for line, want in cases.items():
            self.assertEqual(C.parse(line, True), want, line)
        for line in ("[10:00:00] [Server thread/INFO]: [Server] hello", "[10:00:00] [Server thread/INFO]: Stopping the server",
                     "[10:00:00] [Server thread/WARN]: Can't keep up!", "random text"):
            self.assertIsNone(C.parse(line, True), line)

    def test_bedrock_lines(self):
        cases = {
            "[2026-12-01 10:00:00:123 INFO] [Scripting] RSCHAT|Steve Two|hello": {"ev": "chat", "name": "Steve Two", "text": "hello"},
            "[2026-12-01 10:00:00:123 INFO] Player connected: Steve Two, xuid: 2535": {"ev": "join", "name": "Steve Two"},
            "[2026-12-01 10:00:00:123 INFO] Player disconnected: Steve Two, xuid: 2535, pfid: x": {"ev": "leave", "name": "Steve Two"},
            "[2026-12-01 10:00:00:123 INFO] Server started.": {"ev": "started"},
            "[2026-12-01 10:00:00:123 INFO] Server stop requested.": {"ev": "stopped"},
        }
        for line, want in cases.items():
            self.assertEqual(C.parse(line, False), want, line)
        self.assertIsNone(C.parse("[2026-12-01 10:00:00:123 INFO] Stopping server...", False))


class ReadSinceTest(Base):
    def test_starts_at_the_end_then_reads_new_lines(self):
        path = self.write("minecraft-java", "old line 1", "old line 2")
        lines, cur = C.read_since(path, "")
        self.assertEqual(lines, [])
        self.write("minecraft-java", "new 1", "new 2")
        lines, cur = C.read_since(path, cur)
        self.assertEqual(lines, ["new 1", "new 2"])
        self.assertEqual(C.read_since(path, cur)[0], [])

    def test_half_a_line_waits(self):
        path = self.write("minecraft-java", "x")
        _, cur = C.read_since(path, "")
        with open(path, "a") as f:
            f.write("half")
        lines, cur = C.read_since(path, cur)
        self.assertEqual(lines, [])
        with open(path, "a") as f:
            f.write(" done\n")
        self.assertEqual(C.read_since(path, cur)[0], ["half done"])

    def test_a_new_or_shorter_file_starts_from_the_beginning(self):
        path = self.write("minecraft-java", "a long first line of the old log")
        _, cur = C.read_since(path, "")
        os.replace(path, path + ".old")                  # Java renames latest.log at each start
        self.write("minecraft-java", "fresh")
        self.assertEqual(C.read_since(path, cur)[0], ["fresh"])
        ino = os.stat(path).st_ino
        self.assertEqual(C.read_since(path, f"{ino}:999999")[0], ["fresh"], "truncated: from the start")

    def test_a_flood_reads_only_the_newest_part(self):
        path = self.write("minecraft-java", "x")
        _, cur = C.read_since(path, "")
        self.write("minecraft-java", *[f"line {i:06d} " + "y" * 90 for i in range(5000)])
        lines, _ = C.read_since(path, cur)
        self.assertLess(len(lines), 5000)
        self.assertEqual(lines[-1][:11], "line 004999")

    def test_bad_cursor_and_missing_file(self):
        path = self.write("minecraft-java", "x")
        self.assertEqual(C.read_since(path, "../etc")[0], [])
        self.assertEqual(C.read_since(os.path.join(self.dir, "nope.log"), "1:2"), ([], "1:2"))
        new = os.path.join(self.dir, "later.log")
        lines, cur = C.read_since(new, "")
        self.assertEqual(cur, "0:0", "a log that isn't there yet is read from its start")
        with open(new, "w") as f:
            f.write("first\n")
        self.assertEqual(C.read_since(new, cur)[0], ["first"])


class FormatTest(unittest.TestCase):
    def test_markdown_and_mentions_are_plain(self):
        out = C.md("@everyone **bold** <@123> [x](https://e.vil) `code` §ccolour\nnext")
        self.assertNotIn("@everyone", out.replace("\\@", ""))
        self.assertIn("\\*\\*bold\\*\\*", out)
        self.assertIn("\\<\\@123\\>", out)
        self.assertIn("\\[x\\]\\(https\\:", out)
        self.assertNotIn("§", out)
        self.assertNotIn("\n", out)

    def test_lines_follow_the_row(self):
        r = {"mode": "out", "channel": "", "joins": True, "power": False, "linked": False}
        self.assertEqual(C.line_for({"ev": "chat", "name": "Steve_1", "text": "hi"}, r), "**Steve\\_1**: hi")
        self.assertEqual(C.line_for({"ev": "join", "name": "Steve"}, r), "➡️ Steve joined")
        self.assertIsNone(C.line_for({"ev": "started"}, r))
        r.update(joins=False, power=True)
        self.assertIsNone(C.line_for({"ev": "leave", "name": "Steve"}, r))
        self.assertEqual(C.line_for({"ev": "stopped"}, r, "`java` "), "`java` 🔴 Server stopped")
        self.assertIsNone(C.line_for({"ev": "chat", "name": "Steve", "text": "   "}, r))


class QueueTest(Base):
    def test_lines_wait_and_go_together_without_pings(self):
        C.enqueue("5", "one")
        C.enqueue("5", "two")
        self.assertEqual(C.flush("t", self.discord, now=100), 1)
        cid, body = self.discord.posts[0]
        self.assertEqual((cid, body["content"]), ("5", "one\ntwo"))
        self.assertEqual(body["allowed_mentions"], {"parse": []})
        self.assertEqual(body["flags"], C.SUPPRESS_EMBEDS)
        C.enqueue("5", "three")
        self.assertEqual(C.flush("t", self.discord, now=100.5), 0, "one message per channel every 1.5 s")
        self.assertEqual(C.flush("t", self.discord, now=102), 1)

    def test_a_flood_is_counted_not_sent(self):
        for i in range(C.MAX_WAITING + 7):
            C.enqueue("5", f"line {i}")
        C.flush("t", self.discord, now=100)
        text = self.discord.posts[0][1]["content"]
        self.assertIn("line 0", text)
        self.assertIn("…and 7 more lines", text)
        self.assertLessEqual(len(text), C.MAX_CONTENT)

    def test_long_lines_split_over_messages(self):
        for i in range(5):
            C.enqueue("5", str(i) * 600)
        C.flush("t", self.discord, now=100)
        C.flush("t", self.discord, now=102)
        self.assertEqual(len(self.discord.posts), 2)
        self.assertTrue(all(len(b["content"]) <= C.MAX_CONTENT for _, b in self.discord.posts))

    def test_a_deleted_channel_is_forgotten_and_made_again(self):
        self.turn_on(JAVA["key"])
        C.sync(token="t", api=self.discord)
        cid = C.load()["made"][JAVA["key"]]["id"]
        self.discord.fail = {f"/channels/{cid}/messages": 404}
        C.enqueue(cid, "hi")
        C.flush("t", self.discord, now=100)
        self.assertNotIn(JAVA["key"], C.load()["made"])
        self.assertTrue(C.load()["warning"])
        self.discord.fail = {}
        C.sync(token="t", api=self.discord)
        self.assertNotEqual(C.load()["made"][JAVA["key"]]["id"], cid)


class SettingsTest(Base):
    def test_off_until_turned_on_and_rows_follow_every_server(self):
        self.assertEqual(C.bridged(), {})
        self.turn_on()
        self.assertEqual(set(C.bridged()), {JAVA["key"], BEDROCK["key"], NODE["key"]})
        C.save_settings({"servers": {BEDROCK["key"]: {"mode": "off"}}})
        self.assertEqual(set(C.bridged()), {JAVA["key"], NODE["key"]})
        C.save_settings({"servers": {BEDROCK["key"]: None}})
        self.assertIn(BEDROCK["key"], C.bridged())
        self.assertIn("every server Minecraft to Discord", self.log[-1])

    def test_bad_values_are_refused(self):
        for bad in ({"servers": {"*": {"mode": "loud"}}}, {"servers": {"../x": {"mode": "out"}}},
                    {"servers": {"*": {"channel": "#general"}}}, {"servers": []}):
            with self.assertRaises(C.ChatBridgeError):
                C.save_settings(bad)

    def test_forget_and_rename(self):
        self.turn_on(JAVA["key"], mode="both")
        C.rename_server(JAVA["key"], "n-1a2b/minecraft-java")
        self.assertIn("n-1a2b/minecraft-java", C.load()["servers"])
        C.forget_server("n-1a2b/minecraft-java")
        self.assertNotIn("n-1a2b/minecraft-java", C.load()["servers"])

    def test_intents_follow_both_ways(self):
        with mock.patch.object(W, "load", lambda: {"enabled": False}):
            self.assertEqual(D.intents(), D.INTENTS)
            self.turn_on(JAVA["key"])
            self.assertEqual(D.intents(), D.INTENTS, "one way needs no messages")
            self.turn_on(JAVA["key"], mode="both")
            self.assertEqual(D.intents(), D.INTENTS | D.INTENT_MESSAGES | D.INTENT_CONTENT)
            D._content_refused.set()
            try:
                self.assertEqual(D.intents(), D.INTENTS | D.INTENT_MESSAGES)
                self.assertEqual(D.content_intent_state(), "off")
            finally:
                D._content_refused.clear()

    def test_app_flags_say_whether_content_is_on(self):
        self.turn_on(JAVA["key"], mode="both")
        with mock.patch.object(D, "api", lambda *a, **k: {"flags": 0}), mock.patch.object(D, "_log", lambda m: None):
            D.check_app_flags("t")
        self.assertTrue(D._content_refused.is_set())
        with mock.patch.object(D, "api", lambda *a, **k: {"flags": 1 << 19}):
            D.check_app_flags("t")
        self.assertFalse(D._content_refused.is_set())


class ChannelTest(Base):
    def overwrite(self, cid, who):
        return next(o for o in self.discord.channels[cid]["permission_overwrites"] if o["id"] == who)

    def test_a_channel_per_server_for_its_roles(self):
        self.roles[JAVA["key"]] = [MEMBER]
        self.turn_on(JAVA["key"])
        self.assertEqual(C.sync(token="t", api=self.discord), 1)
        self.assertEqual([m for m, p in self.discord.calls], ["POST", "POST"], "a category and the channel")
        cid = C.load()["made"][JAVA["key"]]["id"]
        ch = self.discord.channels[cid]
        self.assertEqual(ch["name"], "minecraft-java")
        self.assertTrue(int(self.overwrite(cid, GUILD)["deny"]) & C.VIEW, "@everyone can't see it")
        member = self.overwrite(cid, MEMBER)
        self.assertTrue(int(member["allow"]) & C.VIEW)
        self.assertTrue(int(member["deny"]) & C.SEND, "one way: read only")
        self.assertTrue(int(self.overwrite(cid, APP)["allow"]) & C.SEND)
        self.assertEqual(C.sync(token="t", api=self.discord), 0, "nothing changed, no calls")

    def test_both_ways_lets_readers_post_and_off_stops_them(self):
        self.turn_on(BEDROCK["key"], mode="both")
        C.sync(token="t", api=self.discord)
        cid = C.load()["made"][BEDROCK["key"]]["id"]
        self.assertEqual(self.discord.channels[cid]["name"], "minecraft-bedrock")
        everyone = self.overwrite(cid, GUILD)
        self.assertTrue(int(everyone["allow"]) & C.SEND and int(everyone["allow"]) & C.VIEW)
        C.save_settings({"servers": {BEDROCK["key"]: {"mode": "off"}}})
        self.assertEqual(C.sync(token="t", api=self.discord), 1)
        self.assertTrue(int(self.overwrite(cid, GUILD)["deny"]) & C.SEND, "kept, but nobody posts in it")

    def test_an_existing_channel_is_left_alone(self):
        self.turn_on(JAVA["key"], channel="555555555555555555")
        self.assertEqual(C.sync(token="t", api=self.discord), 0)
        self.assertEqual(C.channels_of(), {JAVA["key"]: "555555555555555555"})

    def test_uses_the_server_lists_category(self):
        with mock.patch.object(L, "load", lambda: {"categories": {"Minecraft servers": "444444444444444444"}}):
            self.turn_on(JAVA["key"])
            self.assertEqual(C.sync(token="t", api=self.discord), 1)
        cid = C.load()["made"][JAVA["key"]]["id"]
        self.assertEqual(self.discord.channels[cid]["parent_id"], "444444444444444444")

    def list_channel(self, key, cid="666666666666666666"):
        cfg = L.load()
        cfg.update(enabled=True, where="make")
        cfg["channels"]["server:" + key] = {"id": cid, "made": True, "perm": "x", "name": "minecraft-java",
                                            "servers": [key]}
        L._save(cfg)
        return cid

    def test_one_channel_when_the_server_list_has_one(self):
        cid = self.list_channel(JAVA["key"])
        self.turn_on(JAVA["key"], mode="both")
        self.assertEqual(C.sync(token="t", api=self.discord), 0, "no second channel")
        self.assertEqual(C.load()["made"], {})
        self.assertEqual(C.channels_of(), {JAVA["key"]: cid})
        self.assertEqual(C.mode_in(JAVA["key"]), "both")

    def test_an_old_chat_channel_goes_when_the_list_has_one(self):
        self.turn_on(JAVA["key"], mode="both")
        C.sync(token="t", api=self.discord)
        old = C.load()["made"][JAVA["key"]]["id"]
        cid = self.list_channel(JAVA["key"])
        self.assertEqual(C.sync(token="t", api=self.discord), 1)
        self.assertNotIn(old, self.discord.channels)
        self.assertEqual(C.load()["made"], {})
        self.assertEqual(C.channels_of(), {JAVA["key"]: cid})

    def test_separate_puts_chat_in_a_channel_of_its_own(self):
        cid = self.list_channel(JAVA["key"])
        self.turn_on(JAVA["key"], mode="both", separate=True)
        self.assertEqual(C.mode_in(JAVA["key"]), "off", "the list channel stays read only")
        self.assertEqual(C.sync(token="t", api=self.discord), 1, "the chat channel")
        made = C.load()["made"][JAVA["key"]]
        self.assertEqual(made["name"], "minecraft-java-chat")
        self.assertEqual(C.channels_of(), {JAVA["key"]: made["id"]})
        self.assertNotEqual(made["id"], cid)
        C.save_settings({"servers": {JAVA["key"]: {"mode": "both", "separate": False}}})
        self.assertEqual(C.sync(token="t", api=self.discord), 1, "back in the list channel")
        self.assertNotIn(made["id"], self.discord.channels)
        self.assertEqual(C.channels_of(), {JAVA["key"]: cid})
        self.assertTrue(C.public()["servers"][0]["in_list"])

    def test_separate_without_a_list_channel_renames_by_remaking(self):
        self.turn_on(JAVA["key"])
        C.sync(token="t", api=self.discord)
        first = C.load()["made"][JAVA["key"]]
        self.assertEqual(first["name"], "minecraft-java")
        C.save_settings({"servers": {JAVA["key"]: {"mode": "out", "separate": True}}})
        C.sync(token="t", api=self.discord)
        second = C.load()["made"][JAVA["key"]]
        self.assertEqual(second["name"], "minecraft-java-chat")
        self.assertNotIn(first["id"], self.discord.channels)

    def test_a_cluster_member_s_name_is_in_the_channel_name(self):
        self.assertEqual(C._channel_name("minecraft-bedrock", where="vader"), "vader-minecraft-bedrock")
        self.assertEqual(C._channel_name("Survival", True, "Captain 2"), "captain-2-minecraft-survival-chat")
        self.assertEqual(C._channel_name("minecraft-java"), "minecraft-java")

    def test_a_shared_list_channel_isnt_used_for_chat(self):
        cfg = L.load()
        cfg.update(enabled=True, where="make")
        cfg["channels"]["everyone"] = {"id": "666666666666666666", "made": True, "name": "servers",
                                       "servers": [JAVA["key"], BEDROCK["key"]]}
        L._save(cfg)
        self.turn_on(JAVA["key"])
        self.assertEqual(C.sync(token="t", api=self.discord), 1, "its own channel")
        self.assertNotEqual(C.channels_of()[JAVA["key"]], "666666666666666666")

    def test_list_channel_lets_readers_post_when_chat_goes_both_ways(self):
        perms = {o["id"]: o for o in L._overwrites(GUILD, [MEMBER], APP, "both")}
        self.assertTrue(int(perms[MEMBER]["allow"]) & C.SEND)
        self.assertTrue(int(perms[APP]["allow"]) & C.REACT)
        perms = {o["id"]: o for o in L._overwrites(GUILD, [MEMBER], APP, "out")}
        self.assertTrue(int(perms[MEMBER]["deny"]) & C.SEND, "one way: read only")
        perms = {o["id"]: o for o in L._overwrites(GUILD, None, APP)}
        self.assertTrue(int(perms[GUILD]["deny"]) & C.SEND)

    def test_missing_manage_channels_is_said(self):
        self.discord.fail = {f"/guilds/{GUILD}/channels": 403}
        self.turn_on(JAVA["key"])
        C.sync(token="t", api=self.discord)
        self.assertIn("Manage Channels", C.load()["warning"])
        self.assertTrue(C.attention())


class PollTest(Base):
    def test_new_chat_goes_to_the_channel(self):
        self.turn_on(JAVA["key"], joins=False)
        C.sync(token="t", api=self.discord)
        cid = C.load()["made"][JAVA["key"]]["id"]
        self.write("minecraft-java", "[09:00:00] [Server thread/INFO]: <Steve> from before")
        C.poll_once("t", self.discord)
        self.write("minecraft-java", "[10:00:00] [Server thread/INFO]: <Steve> @everyone come",
                   "[10:00:01] [Server thread/INFO]: Alex joined the game",
                   '[10:00:02] [Server thread/INFO]: Done (1.0s)! For help, type "help"')
        self.assertEqual(C.poll_once("t", self.discord), 2)
        C.flush("t", self.discord, now=100)
        self.assertEqual(self.discord.posts, [(cid, {"content": "**Steve**: \\@everyone come\n🟢 Server started",
                                                     "allowed_mentions": {"parse": []}, "flags": 4})])

    def test_what_live_chat_sends_goes_to_discord_too(self):
        self.turn_on(BEDROCK["key"])
        C.sync(token="t", api=self.discord)
        cid = C.load()["made"][BEDROCK["key"]]["id"]
        with mock.patch.object(manager, "write_log", lambda m: None):
            manager._record_sent("minecraft-bedrock", "before")
            C.poll_once("t", self.discord)
            manager._record_sent("minecraft-bedrock", "hello *all*")
        self.assertEqual(C.poll_once("t", self.discord), 1)
        C.flush("t", self.discord, now=100)
        self.assertEqual(self.discord.posts[0], (cid, {"content": "**minecraft\\-bedrock**: hello \\*all\\*",
                                                       "allowed_mentions": {"parse": []}, "flags": 4}))

    def test_a_bedrock_server_without_the_pack_is_flagged(self):
        self.turn_on(BEDROCK["key"])
        BEDROCK.setdefault("member", "local")
        with mock.patch.object(manager, "chat_pack_state", lambda name: "missing"):
            self.assertIn("no chat relay pack", " ".join(C.attention()))
            row = next(r for r in C.public()["servers"] if r["key"] == BEDROCK["key"])
            self.assertEqual(row["pack"], "missing")
        with mock.patch.object(manager, "chat_pack_state", lambda name: "ready"):
            self.assertEqual(C.attention(), [])

    def test_a_message_that_goes_nowhere_says_why_in_the_log(self):
        self.turn_on(BEDROCK["key"])                 # one way
        C.sync(token="t", api=self.discord)
        cid = C.channels_of()[BEDROCK["key"]]
        d = {"guild_id": GUILD, "channel_id": cid, "type": 0, "content": "hello", "id": "1",
             "author": {"id": "123456789012345678", "username": "kai"}}
        C._ignored_at.clear()
        self.assertEqual(C.on_message(d, token="t", api=self.discord, now=1000), [])
        self.assertTrue(any("only goes from Minecraft to Discord" in m for m in self.log), self.log)

    def test_discord_messages_show_in_live_chat_and_never_loop_back(self):
        self.turn_on(BEDROCK["key"], mode="both")
        C.sync(token="t", api=self.discord)
        C.poll_once("t", self.discord)
        with mock.patch.object(C, "_send_local", lambda server, command: None):
            C.relay_local("minecraft-bedrock", C.tellraw(False, "Alex", "hi *there*"))
            C.relay_local("minecraft-java", C.tellraw(True, "Sam", "yo"))
        self.assertEqual(manager._load_sent("minecraft-bedrock")[-1][1], "[Discord] Alex: hi *there*")
        self.assertEqual(manager._load_sent("minecraft-java")[-1][1], "[Discord] Sam: yo")
        self.assertEqual(C.poll_once("t", self.discord), 0, "not sent back to Discord")
        self.assertEqual(self.discord.posts, [])

    def test_an_old_cursor_still_works(self):
        self.turn_on(JAVA["key"])
        C.sync(token="t", api=self.discord)
        C._tails[JAVA["key"]] = C.read_since(self.write("minecraft-java", "[09:00:00] [Server thread/INFO]: x"), "")[1]
        self.write("minecraft-java", "[10:00:00] [Server thread/INFO]: <Steve> hi")
        self.assertEqual(C.poll_once("t", self.discord), 1)
        self.assertIn(";", C._tails[JAVA["key"]])

    def test_a_log_with_carriage_returns_only_is_read(self):
        self.turn_on(BEDROCK["key"])
        C.sync(token="t", api=self.discord)
        path = self.write("minecraft-bedrock", "[2026-12-03 00:00:00:1 INFO] Server started.")
        C.poll_once("t", self.discord)
        with open(path, "ab") as fh:
            fh.write(b"[2026-12-03 00:05:00:123 WARN] [Scripting] RSCHAT|Kai|yo\r")
        self.assertEqual(C.poll_once("t", self.discord), 1)

    def test_a_shared_channel_names_the_server(self):
        self.turn_on(channel="555555555555555555")
        C.save_settings({"servers": {NODE["key"]: {"mode": "off"}}})
        C.poll_once("t", self.discord)
        self.write("minecraft-java", "[10:00:00] [Server thread/INFO]: <Steve> hi")
        self.write("minecraft-bedrock", "[2026-12-01 10:00:00:1 INFO] [Scripting] RSCHAT|Kai|yo")
        C.poll_once("t", self.discord)
        C.flush("t", self.discord, now=100)
        self.assertEqual(self.discord.posts[0][1]["content"], "`minecraft-java` **Steve**: hi\n`minecraft-bedrock` **Kai**: yo")

    def test_a_node_is_read_through_its_feed(self):
        self.turn_on(NODE["key"], channel="555555555555555555")
        calls = []

        def call_node(node, method, path, body=None, **kw):
            calls.append(path)
            return {"cursor": "5:10", "events": [{"ev": "chat", "name": "Steve", "text": "from the node"},
                                                 {"ev": "rm -rf", "name": "x"}]}
        from core import cluster, cluster_client
        with mock.patch.object(cluster, "find_node", lambda m: {"id": m}), \
                mock.patch.object(cluster_client, "call_node", call_node):
            C.poll_once("t", self.discord)
            C.poll_once("t", self.discord)
        self.assertEqual(calls, ["/api/cluster/chat-feed/minecraft-anarchy?cursor=",
                                 "/api/cluster/chat-feed/minecraft-anarchy?cursor=5%3A10"])
        C.flush("t", self.discord, now=100)
        self.assertEqual(self.discord.posts[0][1]["content"], "**Steve**: from the node\n**Steve**: from the node")

    def test_an_unreachable_node_is_logged_once(self):
        self.turn_on(NODE["key"], channel="555555555555555555")
        from core import cluster, cluster_client
        with mock.patch.object(cluster, "find_node", lambda m: {"id": m}), \
                mock.patch.object(cluster_client, "call_node", mock.Mock(side_effect=OSError("down"))):
            C.poll_once("t", self.discord)
            C.poll_once("t", self.discord)
        self.assertEqual(len([m for m in self.log if "can't read" in m]), 1)


def message(text="hello", channel="555555555555555555", author=ALICE, **kw):
    d = {"id": "8000000000000000001", "type": 0, "guild_id": GUILD, "channel_id": channel, "content": text,
         "author": {"id": author, "username": "alice", "global_name": "Alice"}, "member": {"nick": None}}
    d.update(kw)
    return d


class IncomingTest(Base):
    def setUp(self):
        super().setUp()
        self.turn_on(JAVA["key"], mode="both", channel="555555555555555555")

    def receive(self, d, now=1000):
        return C.on_message(d, token="t", api=self.discord, now=now)

    def test_a_message_reaches_the_game_as_data(self):
        self.assertEqual(self.receive(message('hi "]} run op Steve \\ §4red')), [JAVA["key"]])
        key, cmd = self.sent[0]
        self.assertTrue(cmd.startswith("tellraw @a "))
        parts = json.loads(cmd[len("tellraw @a "):])
        self.assertEqual(parts[2]["text"], "Alice")
        self.assertEqual(parts[3]["text"], ': hi "]} run op Steve \\ red')
        self.assertTrue(C.is_relay_command(cmd))

    def test_only_both_ways_channels_of_this_guild_from_people(self):
        self.assertEqual(self.receive(message(author=BOB, guild_id="222222222222222222")), [])
        self.assertEqual(self.receive(message(channel="666666666666666666")), [])
        bot = message()
        bot["author"]["bot"] = True
        self.assertEqual(self.receive(bot), [])
        self.assertEqual(self.receive(message(webhook_id="1")), [])
        self.assertEqual(self.receive(message(type=7)), [], "a join message")
        C.save_settings({"servers": {JAVA["key"]: {"mode": "out"}}})
        self.assertEqual(self.receive(message()), [])
        self.assertEqual(self.sent, [])

    def test_limits(self):
        self.assertTrue(self.receive(message(), now=1000))
        self.assertEqual(self.receive(message(), now=1001), [])
        self.assertEqual(self.discord.reactions[-1][2], "%E2%8F%B3")
        self.assertTrue(self.receive(message(), now=1003))
        for i in range(C.CHANNEL_MAX):
            self.receive(message(author=str(1300000000000000000 + i)), now=2000)
        self.assertEqual(self.receive(message(author=BOB), now=2001), [], "the channel had 20 in 10 s")

    def test_a_stopped_server_gets_a_sleep_reaction(self):
        self.status[JAVA["key"]] = "offline"
        self.assertEqual(self.receive(message()), [])
        self.assertEqual(self.discord.reactions[-1][2], "%F0%9F%92%A4")

    def test_linked_names_only(self):
        C.save_settings({"servers": {JAVA["key"]: {"linked": True}}})
        with mock.patch.object(C, "_linked", lambda did, key, ed: did == BOB):
            self.assertEqual(self.receive(message(author=ALICE)), [])
            self.assertEqual(self.discord.reactions[-1][2], "%F0%9F%94%97")
            self.assertEqual(self.receive(message(author=BOB, id="2")), [JAVA["key"]])

    def test_the_reason_is_said_in_a_reply_once_in_a_while(self):
        C.save_settings({"servers": {JAVA["key"]: {"linked": True}}})
        with mock.patch.object(C, "_linked", lambda did, key, ed: False):
            self.receive(message(author=ALICE, id="10"), now=1000)
            self.receive(message(author=ALICE, id="11"), now=1100)
            self.receive(message(author=ALICE, id="12"), now=1000 + C.EXPLAIN_EVERY + 1)
        replies = [b for _, b in self.discord.posts if b.get("message_reference")]
        self.assertEqual([r["message_reference"]["message_id"] for r in replies], ["10", "12"])
        self.assertIn("linked their Minecraft name", replies[0]["content"])
        self.assertEqual(replies[0]["allowed_mentions"], {"parse": [], "replied_user": True})

    def test_a_stopped_server_is_explained_too(self):
        self.status[JAVA["key"]] = "offline"
        self.receive(message(id="20"), now=3000)
        self.assertIn("isn't running", [b for _, b in self.discord.posts][-1]["content"])

    def test_a_failed_send_is_said(self):
        with mock.patch.object(C, "_relay", mock.Mock(side_effect=C.ChatBridgeError("RCON isn't set up yet"))):
            self.assertEqual(self.receive(message()), [])
        self.assertEqual(self.discord.reactions[-1][2], "%E2%9D%8C")
        self.assertIn("RCON isn't set up yet", C.load()["warning"])

    def test_bedrock_gets_rawtext(self):
        self.turn_on(BEDROCK["key"], mode="both", channel="777777777777777777")
        self.receive(message("yo", channel="777777777777777777", member={"nick": "§kKai\nthe great"}))
        cmd = self.sent[-1][1]
        self.assertEqual(json.loads(cmd[len("tellraw @a "):]), {"rawtext": [{"text": "§9[Discord] §bKai the great§r: yo"}]})
        self.assertTrue(C.is_relay_command(cmd))


class TextTest(unittest.TestCase):
    def test_game_text(self):
        d = {"content": "hey <@42> see <#7> <:pog:123>\nline two §cred " + "x" * 400,
             "mentions": [{"id": "42", "username": "bob", "global_name": "Bob"}], "attachments": [{}]}
        out = C.game_text(d)
        self.assertTrue(out.startswith("hey @Bob see #channel :pog: line two red x"))
        self.assertEqual(len(out), C.GAME_TEXT_MAX)
        self.assertEqual(C.game_text({"content": "", "attachments": [{}]}), "[image]")

    def test_only_built_commands_are_relayed(self):
        ok = C.tellraw(True, "Alice", "hi")
        self.assertTrue(C.is_relay_command(ok))
        self.assertTrue(C.is_relay_command(C.tellraw(False, "Kai", "yo")))
        for bad in ("op Steve", "tellraw @a {}", ok + "\nop Steve", ok.replace("@a", "@p"),
                    'tellraw @a ["", {"text": "[Discord] ", "color": "blue"}, {"text": "x", "clickEvent": 1}] extra',
                    "tellraw @a " + json.dumps({"rawtext": [{"text": "hello"}]})):
            self.assertFalse(C.is_relay_command(bad), bad)


class PackageTest(unittest.TestCase):
    def test_the_deb_ships_every_core_module(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "debian", "redstonepanel.install")) as f:
            text = f.read()
        self.assertNotIn("<<<<<<<", text)
        shipped = set(text.split())
        for name in sorted(os.listdir(os.path.join(root, "core"))):
            if name.endswith(".py"):
                self.assertIn(f"core/{name}", shipped, f"core/{name} isn't in debian/redstonepanel.install")


if __name__ == "__main__":
    unittest.main()
