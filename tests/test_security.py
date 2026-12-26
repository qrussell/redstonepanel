"""Security checks (1.33, core/security.py): what is flagged, how serious it is by who can reach
the server, Whitelist by Discord, accepting a risk and it coming back, the fixes and the webhook.
Run: python -m unittest discover -s tests"""
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-security-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import manager  # noqa: E402
from core import security as S  # noqa: E402
from tests.oscheck import assert_mode  # noqa: E402

FW_OFF = {"installed": False, "active": False, "rules": ""}
FW_RCON = {"installed": True, "active": True,
           "rules": "Status: active\n\nTo Action From\n-- ------ ----\n25565/tcp ALLOW Anywhere\n25575/tcp ALLOW Anywhere\n"}
FW_GAME = {"installed": True, "active": True,
           "rules": "Status: active\n\nTo Action From\n-- ------ ----\n25565/tcp ALLOW Anywhere\n"}
SAFE_JAVA = {"server-port": "25565", "white-list": "true", "online-mode": "true", "enable-rcon": "true",
             "rcon.port": "25575", "rcon.password": "Zq8sT3vR9wLx2mNa"}


def state():
    return {"accepted": {}, "reached": {}, "notified": {}}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(dir=TMP)
        self.server = {"name": "minecraft-survival", "directory": self.dir, "edition": "Java", "port": "25565",
                       "version": "1.21.10", "minecraft": "1.21.10", "loader": "paper", "update": None}
        S.STATE = os.path.join(self.dir, "security.json")
        S.forget_cache()
        self.discord = mock.patch.object(S, "_discord_mode", return_value="off")
        self.discord.start()
        self.addCleanup(self.discord.stop)
        p1 = mock.patch("core.cfnames.load", return_value={"names": {}})
        p2 = mock.patch("core.joinpage.page", return_value={"enabled": False})
        for p in (p1, p2):
            p.start()
            self.addCleanup(p.stop)

    def write(self, rel, data):
        path = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))

    def run_checks(self, props, public=False, fw=FW_OFF, st=None, **srv):
        s = dict(self.server, **srv)
        return {i["id"]: i for i in S.checks(s, props=props, st=st or state(), fw=fw, public=public)}


class Exposure(Base):
    def test_public_machine(self):
        self.assertEqual(S.exposure("minecraft-survival", state(), public=True)[0], "public")

    def test_reached_by_check_from_here_counts_for_30_days(self):
        st = state()
        st["reached"]["minecraft-survival"] = time.time() - 86400
        self.assertEqual(S.exposure("minecraft-survival", st, public=False)[0], "public")
        st["reached"]["minecraft-survival"] = time.time() - 31 * 86400
        self.assertEqual(S.exposure("minecraft-survival", st, public=False)[0], "home")

    def test_join_page_shares_the_address(self):
        with mock.patch("core.joinpage.page", return_value={"enabled": True}):
            self.assertEqual(S.exposure("minecraft-survival", state(), public=False)[0], "shared")

    def test_cloudflare_name_is_public(self):
        with mock.patch("core.cfnames.load", return_value={"names": {"minecraft-survival": "mc.example.org"}}), \
                mock.patch("core.cfnames._name_live", return_value=True):
            kind, why = S.exposure("minecraft-survival", state(), public=False)
        self.assertEqual(kind, "public")
        self.assertIn("mc.example.org", why)

    def test_note_check_remembers_reached_local_ports_only(self):
        S.note_check({"results": [
            {"member": "local", "server": "minecraft-survival", "result": "reached"},
            {"member": "local", "server": "minecraft-other", "result": "no_answer"},
            {"member": "n-abcd", "server": "minecraft-node", "result": "reached"},
            {"member": "local", "server": "../etc", "result": "reached"}]})
        self.assertEqual(set(S._load()["reached"]), {"minecraft-survival"})


class Whitelist(Base):
    def test_off_is_an_error_when_public_and_a_note_at_home(self):
        props = dict(SAFE_JAVA, **{"white-list": "false"})
        self.assertEqual(self.run_checks(props, public=True)["whitelist"]["level"], "error")
        self.assertEqual(self.run_checks(props, public=False)["whitelist"]["level"], "info")
        with mock.patch("core.joinpage.page", return_value={"enabled": True}):
            self.assertEqual(self.run_checks(props, public=False)["whitelist"]["level"], "warn")
        self.assertEqual(self.run_checks(props)["whitelist"]["fix"], "whitelist_on")

    def test_on_is_ok(self):
        self.assertEqual(self.run_checks(SAFE_JAVA, public=True)["whitelist"]["level"], "ok")

    def test_on_but_empty_warns_and_offers_to_fill_it(self):
        self.write("whitelist.json", [])
        it = self.run_checks(SAFE_JAVA, public=True)["whitelist"]
        self.assertEqual((it["level"], it["fix"], it["open"]), ("warn", "whitelist_fill", "players"))
        self.assertIn("nobody can join", it["title"])
        self.write("whitelist.json", [{"uuid": "x", "name": "Steve"}])
        self.assertEqual(self.run_checks(SAFE_JAVA, public=True)["whitelist"]["level"], "ok")

    def test_bedrock_on_but_empty_allowlist_mentions_the_spyglass(self):
        self.write("allowlist.json", [])
        props = {"server-port": "19132", "allow-list": "true", "online-mode": "true"}
        it = self.run_checks(props, public=False, edition="Bedrock")["whitelist"]
        self.assertEqual(it["level"], "warn")
        self.assertIn("spyglass", it["text"])

    def test_empty_with_whitelist_by_discord_is_only_a_note(self):
        S._discord_mode.return_value = "roles"
        self.write("whitelist.json", [])
        self.assertEqual(self.run_checks(SAFE_JAVA, public=True)["whitelist"]["level"], "info")

    def test_fill_adds_the_ops_and_recent_players(self):
        from core import whitelist
        with mock.patch.object(whitelist, "_add_known", return_value=(["Alex"], [])), \
                mock.patch.object(whitelist.manager, "_is_java", return_value=True), \
                mock.patch.object(whitelist.backups, "_is_active", return_value=False), \
                mock.patch.object(whitelist.manager, "write_log"):
            r = whitelist.fill("minecraft-survival", why="quentin")
        self.assertEqual(r["added"], ["Alex"])
        self.assertIn("Added Alex", r["message"])
        with mock.patch.object(whitelist, "_add_known", return_value=([], [])), \
                mock.patch.object(whitelist.manager, "_is_java", return_value=False), \
                mock.patch.object(whitelist.backups, "_is_active", return_value=False), \
                mock.patch.object(whitelist.manager, "write_log"):
            self.assertIn("Whitelist & Access", whitelist.fill("minecraft-b")["message"])

    def test_bedrock_allow_list(self):
        props = {"server-port": "19132", "allow-list": "false", "online-mode": "true"}
        it = self.run_checks(props, public=True, edition="Bedrock")["whitelist"]
        self.assertEqual(it["level"], "error")
        self.assertIn("allowlist", it["title"])
        props["allow-list"] = "true"
        self.assertEqual(self.run_checks(props, public=True, edition="Bedrock")["whitelist"]["level"], "ok")

    def test_discord_rule_with_the_list_off_is_an_error_even_at_home(self):
        S._discord_mode.return_value = "roles"
        it = self.run_checks(dict(SAFE_JAVA, **{"white-list": "false"}), public=False)["whitelist"]
        self.assertEqual(it["level"], "error")
        self.assertIn("Discord", it["title"])

    def test_discord_rule_with_the_list_on_is_gated(self):
        S._discord_mode.return_value = "approval"
        it = self.run_checks(SAFE_JAVA, public=True)["whitelist"]
        self.assertEqual((it["level"], it["title"]), ("ok", "Gated by Discord"))


class OnlineMode(Base):
    def test_off_names_the_ops(self):
        self.write("ops.json", [{"uuid": "x", "name": "Quentin", "level": 4}])
        it = self.run_checks(dict(SAFE_JAVA, **{"online-mode": "false"}), public=True)["online_mode"]
        self.assertEqual(it["level"], "error")
        self.assertIn("Quentin", it["text"])
        self.assertEqual(self.run_checks(dict(SAFE_JAVA, **{"online-mode": "false"}))["online_mode"]["level"], "warn")

    def test_behind_velocity_is_only_a_note(self):
        self.write("config/paper-global.yml", "proxies:\n  velocity:\n    enabled: true\n    online-mode: true\n")
        it = self.run_checks(dict(SAFE_JAVA, **{"online-mode": "false"}), public=True)["online_mode"]
        self.assertEqual(it["level"], "info")
        self.assertIn("Velocity", it["title"])

    def test_velocity_off_is_not_a_proxy(self):
        self.write("config/paper-global.yml", "proxies:\n  velocity:\n    enabled: false\n")
        self.assertIsNone(S.behind_proxy(self.dir))

    def test_bungeecord(self):
        self.write("spigot.yml", "settings:\n  bungeecord: true\n")
        self.assertEqual(S.behind_proxy(self.dir), "BungeeCord")

    def test_on_is_not_listed(self):
        self.assertNotIn("online_mode", self.run_checks(SAFE_JAVA, public=True))


class Rcon(Base):
    def test_weak_password_closed_port_is_a_warning(self):
        it = self.run_checks(dict(SAFE_JAVA, **{"rcon.password": "minecraft"}), fw=FW_GAME)["rcon_password"]
        self.assertEqual((it["level"], it["fix"]), ("warn", "rcon_password"))

    def test_weak_password_open_port_is_an_error(self):
        items = self.run_checks(dict(SAFE_JAVA, **{"rcon.password": "short"}), fw=FW_RCON)
        self.assertEqual(items["rcon_password"]["level"], "error")
        self.assertEqual(items["rcon_open"]["fix"], "rcon_close")

    def test_public_machine_without_a_firewall(self):
        items = self.run_checks(SAFE_JAVA, public=True, fw=FW_OFF)
        self.assertEqual(items["rcon_password"]["level"], "ok")
        self.assertEqual(items["rcon_open"]["level"], "error")

    def test_strong_and_closed_is_ok(self):
        items = self.run_checks(SAFE_JAVA, public=True, fw=FW_GAME)
        self.assertEqual(items["rcon_password"]["level"], "ok")
        self.assertNotIn("rcon_open", items)

    def test_rcon_off_is_not_checked(self):
        items = self.run_checks(dict(SAFE_JAVA, **{"enable-rcon": "false", "rcon.password": ""}), fw=FW_RCON)
        self.assertNotIn("rcon_password", items)
        self.assertNotIn("rcon_open", items)


class Management(Base):
    def test_local_is_fine(self):
        props = dict(SAFE_JAVA, **{"management-server-enabled": "true", "management-server-host": "localhost"})
        self.assertNotIn("management", self.run_checks(props))

    def test_open_without_tls_is_an_error(self):
        props = dict(SAFE_JAVA, **{"management-server-enabled": "true", "management-server-host": "0.0.0.0",
                                   "management-server-tls-enabled": "false"})
        self.assertEqual(self.run_checks(props)["management"]["level"], "error")
        props["management-server-tls-enabled"] = "true"
        self.assertEqual(self.run_checks(props)["management"]["level"], "warn")


class Log4Shell(Base):
    def test_versions(self):
        self.assertIsNone(S.log4shell_fix((1, 18, 1)))
        self.assertIsNone(S.log4shell_fix((1, 6, 4)))
        self.assertIn("formatMsgNoLookups", S.log4shell_fix((1, 17, 1)))
        self.assertIn("112-116", S.log4shell_fix((1, 16, 5)))
        self.assertIn("17-111", S.log4shell_fix((1, 8, 9)))
        self.assertEqual(S._version_tuple("Paper 1.16.5"), (1, 16, 5))
        self.assertEqual(S._version_tuple("1.18"), (1, 18, 0))

    def test_old_vanilla_without_the_flag(self):
        with mock.patch("core.platform.services.exec_start", return_value="java -Xmx2G -jar server.jar nogui"):
            it = self.run_checks(SAFE_JAVA, public=True, minecraft="1.16.5", loader="vanilla")["log4shell"]
        self.assertEqual(it["level"], "error")

    def test_old_vanilla_with_the_flag(self):
        with mock.patch("core.platform.services.exec_start",
                        return_value="java -Dlog4j.configurationFile=log4j2_112-116.xml -jar server.jar"):
            self.assertNotIn("log4shell", self.run_checks(SAFE_JAVA, public=True, minecraft="1.16.5", loader="vanilla"))

    def test_other_server_types_are_a_note(self):
        with mock.patch("core.platform.services.exec_start", return_value="java -jar server.jar"):
            it = self.run_checks(SAFE_JAVA, public=True, minecraft="1.16.5", loader="paper")["log4shell"]
        self.assertEqual(it["level"], "info")

    def test_new_versions_are_fine(self):
        self.assertNotIn("log4shell", self.run_checks(SAFE_JAVA, public=True))


class Accepting(Base):
    def setUp(self):
        super().setUp()
        self.props = dict(SAFE_JAVA, **{"white-list": "false"})
        self.public = False
        patches = [
            mock.patch.object(manager, "_check_server"),
            mock.patch.object(manager, "list_servers", side_effect=lambda: [dict(self.server)]),
            mock.patch.object(manager, "read_properties", side_effect=lambda d: dict(self.props)),
            mock.patch.object(S, "machine_public", side_effect=lambda: self.public),
            mock.patch.object(S, "_firewall", return_value=FW_GAME),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_accept_hides_it_from_needs_attention_until_exposure_changes(self):
        with mock.patch("core.joinpage.page", return_value={"enabled": True}):
            self.assertEqual([a[0] for a in S.attention()], ["warn"])
            rep = S.accept("minecraft-survival", "whitelist", "  friends   only  ", actor="quentin")
            it = next(i for i in rep["items"] if i["id"] == "whitelist")
            self.assertEqual(it["accepted"]["by"], "quentin")
            self.assertEqual(it["accepted"]["note"], "friends only")
            self.assertEqual(rep["level"], "ok")
            self.assertEqual(S.attention(), [])
            self.public = True                     # now the internet can reach it: it shows again
            S.forget_cache()
            self.assertEqual([a[0] for a in S.attention()], ["error"])
            self.assertIsNone(next(i for i in S.report("minecraft-survival")["items"]
                                   if i["id"] == "whitelist")["accepted"])

    def test_unaccept(self):
        S.accept("minecraft-survival", "whitelist", actor="quentin")
        rep = S.unaccept("minecraft-survival", "whitelist", actor="quentin")
        self.assertIsNone(next(i for i in rep["items"] if i["id"] == "whitelist")["accepted"])
        with self.assertRaises(S.SecurityError):
            S.unaccept("minecraft-survival", "whitelist")

    def test_nothing_to_accept(self):
        self.props["white-list"] = "true"
        with self.assertRaises(S.SecurityError):
            S.accept("minecraft-survival", "whitelist")
        with self.assertRaises(S.SecurityError):
            S.accept("minecraft-survival", "nonsense")

    def test_state_file_is_private(self):
        S.accept("minecraft-survival", "whitelist", actor="quentin")
        if os.name == "posix":
            assert_mode(self, S.STATE, 0o600)

    def test_forget(self):
        S.accept("minecraft-survival", "whitelist", actor="quentin")
        S.forget("minecraft-survival")
        self.assertEqual(S._load()["accepted"], {})

    def test_webhook_once_per_new_error(self):
        self.public = True
        sent = []
        with mock.patch("core.notify.send", side_effect=lambda *a, **k: sent.append(a)):
            S.sweep()
            S.forget_cache()
            S.sweep()
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0][0], "security_risk")
        self.assertEqual(sent[0][1], "minecraft-survival")


class Fixes(Base):
    def setUp(self):
        super().setUp()
        self.props = dict(SAFE_JAVA, **{"white-list": "false", "rcon.password": "x"})
        self.written = {}
        patches = [
            mock.patch.object(manager, "_check_server"),
            mock.patch.object(manager, "get_server_dir", return_value=self.dir),
            mock.patch.object(manager, "_is_java", return_value=True),
            mock.patch.object(manager, "list_servers", side_effect=lambda: [dict(self.server)]),
            mock.patch.object(manager, "read_properties", side_effect=lambda d: dict(self.props)),
            mock.patch.object(manager, "write_properties", side_effect=lambda d, p: self.props.update(p)),
            mock.patch.object(S, "machine_public", return_value=False),
            mock.patch.object(S, "_firewall", return_value=FW_GAME),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_whitelist_on_adds_ops_and_recent_players_first(self):
        self.write("ops.json", [{"uuid": "a", "name": "Quentin", "level": 4}])
        now = time.time()
        seen = {"alex": {"name": "Alex", "last_join": now - 3600}, "old": {"name": "Old", "last_join": now - 30 * 86400},
                "never": {"name": "Never", "last_join": None}}
        added = []
        with mock.patch("core.playerlog.summary", return_value=seen), \
                mock.patch("core.whitelist.add", side_effect=lambda s, n: added.append(n) or {"message": f"Added {n}.", "restart": False}), \
                mock.patch("core.whitelist._console", return_value=None), \
                mock.patch("core.backups._is_active", return_value=False):
            rep = S.fix("minecraft-survival", "whitelist_on", actor="quentin")
        self.assertEqual(added, ["Alex", "Quentin"])
        self.assertEqual(self.props["white-list"], "true")
        self.assertIn("Alex", rep["message"])
        self.assertEqual(next(i for i in rep["items"] if i["id"] == "whitelist")["level"], "ok")

    def test_whitelist_on_running_uses_the_console(self):
        sent = []
        with mock.patch("core.playerlog.summary", return_value={}), \
                mock.patch("core.whitelist._console", return_value=lambda c: sent.append(c) or ""), \
                mock.patch("core.backups._is_active", return_value=True):
            rep = S.fix("minecraft-survival", "whitelist_on")
        self.assertEqual(sent, ["whitelist on"])
        self.assertNotIn("Restart", rep["message"])

    def test_new_rcon_password_restarts_a_running_server(self):
        with mock.patch("core.backups._is_active", return_value=True), \
                mock.patch.object(manager, "control_server") as ctl:
            rep = S.fix("minecraft-survival", "rcon_password")
        ctl.assert_called_once_with("minecraft-survival", "restart")
        self.assertGreaterEqual(len(self.props["rcon.password"]), 24)
        self.assertIn("restarting", rep["message"])

    def test_close_rcon(self):
        with mock.patch("core.platform.firewall.remove") as rm, mock.patch.object(S, "_firewall", return_value=FW_GAME):
            S.fix("minecraft-survival", "rcon_close")
        rm.assert_called_once_with("25575", "tcp")

    def test_close_rcon_refuses_a_game_port(self):
        self.server["firewall_rules"] = [["25575", "tcp"]]
        with mock.patch("core.platform.firewall.remove") as rm:
            with self.assertRaises(S.SecurityError):
                S.fix("minecraft-survival", "rcon_close")
        rm.assert_not_called()

    def test_unknown_fix(self):
        with self.assertRaises(S.SecurityError):
            S.fix("minecraft-survival", "rm -rf")


class BedrockOps(Base):
    def test_names_from_the_allowlist_and_the_log(self):
        self.write("permissions.json", [{"permission": "operator", "xuid": "111"},
                                        {"permission": "operator", "xuid": "222"},
                                        {"permission": "operator", "xuid": "333"},
                                        {"permission": "member", "xuid": "444"}])
        self.write("allowlist.json", [{"name": "Steve Rock", "xuid": "111", "ignoresPlayerLimit": False}])
        with mock.patch("core.playerlog.summary", return_value={}), \
                mock.patch.object(manager, "_players_from_logs", return_value={"alex": ("Alex", "222")}):
            names = S.ops(self.dir, False, "minecraft-bedrock")
        self.assertEqual(names, ["Alex", "an op not seen joining yet (xuid 333)", "Steve Rock"])


class WindowsPageFile(unittest.TestCase):
    def test_parse(self):
        import struct
        from core.platform.windows import system as W
        one = struct.pack("<IIII", 64, 1000, 250, 300) + b"\0" * 48       # next entry 64 bytes on
        two = struct.pack("<IIII", 0, 500, 0, 10) + b"\0" * 48
        total, free = W.parse_pagefile_info(one + two, 128)
        self.assertEqual(total, 1500 * 4096)
        self.assertEqual(free, 1250 * 4096)
        self.assertEqual(W.parse_pagefile_info(b"", 0), (0, 0))


class Routes(unittest.TestCase):
    def test_rules(self):
        from core import grants as G
        self.assertEqual(G.rule_for("GET", "/api/servers/{server_name}/security"), "view")
        for m, p in (("POST", "/accept"), ("DELETE", "/accept/{check}"), ("POST", "/fix")):
            self.assertEqual(G.rule_for(m, "/api/servers/{server_name}/security" + p), "admin")

    def test_node_can_serve_them(self):
        from core import cluster
        self.assertTrue(cluster.path_allowed("GET", "/api/servers/minecraft-x/security"))
        self.assertTrue(cluster.path_allowed("POST", "/api/servers/minecraft-x/security/fix"))

    def test_webhook_event(self):
        from core import notify
        self.assertIn("security_risk", notify.EVENTS)
        self.assertIn("security_risk", notify.DEFAULT_EVENTS)


if __name__ == "__main__":
    unittest.main()


class RouterKind(unittest.TestCase):
    """1.34.3: a FreeBSD miniupnpd (pfSense, OPNsense) is told from the UPnP answer."""

    def test_kinds(self):
        from core import portforward as P
        self.assertEqual(P.router_kind({"server": "FreeBSD/14.0-RELEASE UPnP/1.1 MiniUPnPd/2.3.3"}), "freebsd")
        self.assertEqual(P.router_kind({"name": "OPNsense router"}), "opnsense")
        self.assertEqual(P.router_kind({"maker": "pfSense"}), "pfsense")
        self.assertEqual(P.router_kind({"server": "Linux/5.15 UPnP/1.1 MiniUPnPd/2.1", "name": "OpenWrt"}), "other")
        self.assertEqual(P.router_kind(None), "other")

    def test_the_answer_is_remembered_per_gateway(self):
        from core import portforward as P
        P._remember_device("10.0.0.1", "FreeBSD/14 UPnP/1.1 MiniUPnPd/2.3",
                           "<friendlyName>FreeBSD router</friendlyName><modelName>FreeBSD router</modelName>")
        d = P.router_device("10.0.0.1", lookup=False)
        self.assertEqual((d["kind"], d["name"]), ("freebsd", "FreeBSD router"))
        self.assertIsNone(P.router_device("10.0.0.2", lookup=False))


class Container(Base):
    """A container managed in place that can control the machine (docs/design/docker.md, Security)."""

    def test_privileged_or_socket_is_flagged(self):
        with mock.patch.object(S, "_container_risks", return_value=["privileged", "socket"]):
            got = self.run_checks(SAFE_JAVA)["container"]
            self.assertEqual(got["level"], "warn")
            self.assertIn("--privileged", got["text"])
            self.assertIn("socket", got["text"])
            self.assertEqual(self.run_checks(SAFE_JAVA, public=True)["container"]["level"], "error")
        with mock.patch.object(S, "_container_risks", return_value=["socket"]):
            only = self.run_checks(SAFE_JAVA)["container"]
            self.assertNotIn("--privileged", only["text"])
            self.assertNotEqual(only["fp"], got["fp"])          # a change shows an accepted risk again

    def test_other_servers_have_no_container_item(self):
        self.assertNotIn("container", self.run_checks(SAFE_JAVA))
        with mock.patch("core.takeover.risks", side_effect=OSError("no docker")):
            self.assertEqual(S._container_risks("minecraft-survival"), [])

    def test_can_be_accepted(self):
        self.assertIn("container", S.CHECK_IDS)
