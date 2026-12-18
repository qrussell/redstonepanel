"""Tests for Open on router (1.33.4): core/routerfwd.py asks the router over UPnP for this machine's
forwards, takes the next free outside port when another machine has the server's own, renews and
removes only its own, and tells Bedrock (NetherNet) players the outside gameplay port.
Run: python -m unittest discover -s tests"""
import io
import os
import re
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-routerfwd-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import joinpage, manager, portforward as P, routerfwd as R  # noqa: E402

CONTROL = ("urn:schemas-upnp-org:service:WANIPConnection:1", "http://192.168.1.1:2189/ctl/IPConn")
ME, OTHER = "192.168.1.20", "192.168.1.21"


class FakeRouter:
    """A miniupnpd-like router: a device may only map to itself; a taken outside port is 718."""
    def __init__(self, same_port_only=False, permanent_only=False, deny=()):
        self.refuse_all = False    # miniupnpd whose access list leaves this machine out: 718 everywhere
        self.table = {}            # (proto, outside) -> (ip, inside, description)
        self.same_port_only, self.permanent_only, self.deny = same_port_only, permanent_only, set(deny)
        self.calls = []
        self.external = None       # GetExternalIPAddress answer; None = the router doesn't say

    def fault(self, code):
        body = f"<s:Envelope><s:Body><s:Fault><detail><UPnPError><errorCode>{code}</errorCode></UPnPError></detail></s:Fault></s:Body></s:Envelope>"
        return urllib.error.HTTPError("http://r", 500, "fault", {}, io.BytesIO(body.encode()))

    def soap(self, control, service, action, args="", timeout=2.0):
        get = lambda t: (re.search(rf"<{t}>(.*?)</{t}>", args) or [None, ""])[1]
        self.calls.append((action, get("NewExternalPort"), get("NewProtocol")))
        k = (get("NewProtocol").lower(), int(get("NewExternalPort") or 0))
        if action == "AddPortMapping":
            ip, inside = get("NewInternalClient"), int(get("NewInternalPort"))
            if k[1] in self.deny:
                raise self.fault(606)
            if self.refuse_all:
                raise self.fault(718)
            if self.same_port_only and inside != k[1]:
                raise self.fault(724)
            if self.permanent_only and get("NewLeaseDuration") != "0":
                raise self.fault(725)
            if k in self.table and self.table[k][0] != ip:
                raise self.fault(718)
            self.table[k] = (ip, inside, get("NewPortMappingDescription"))
            return "<ok/>"
        if action == "GetExternalIPAddress":
            if self.external is None:
                raise self.fault(501)
            return f"<NewExternalIPAddress>{self.external}</NewExternalIPAddress>"
        if action == "DeletePortMapping":
            if k not in self.table:
                raise self.fault(714)
            del self.table[k]
            return "<ok/>"
        raise AssertionError(action)

    def listing(self):
        return [{"outside": o, "proto": p, "inside_ip": ip, "inside": i, "enabled": True, "description": d}
                for (p, o), (ip, i, d) in self.table.items()]


def java(name, port):
    return {"name": name, "edition": "Java", "status": "online", "port": port}


def bedrock(name, port):
    return {"name": name, "edition": "Bedrock", "status": "online", "port": port, "transport": "nethernet"}


class Base(unittest.TestCase):
    def setUp(self):
        self.router = FakeRouter()
        self.servers = [java("minecraft-java", "25565")]
        self.props = {}                # server -> server-udp-ports
        rows = {"Java": lambda s: [P._row(s["port"], "tcp", "forward", "Game (Java)", check="java"),
                                   P._row("24454", "udp", "forward", "Simple Voice Chat")],
                "Bedrock": lambda s: [P._row(s["port"], "tcp", "forward", "Game: connection setup (NetherNet)", check="tcp")]
                + [P._row(pub, "udp", "forward", R.NETHERNET_PLAY, inside=loc)
                   for pub, loc in P.udp_port_pairs(self.props.get(s["name"], s["port"]))]}
        patches = [
            mock.patch.object(P, "_soap", side_effect=lambda *a, **kw: self.router.soap(*a, **kw)),
            mock.patch.object(P, "server_rows", lambda s: (rows[s["edition"]](s), [])),
            mock.patch.object(P, "default_gateway", lambda: "192.168.1.1"),
            mock.patch.object(P, "primary_ip", lambda gw=None: ME),
            mock.patch.object(manager, "list_servers", lambda: self.servers),
            mock.patch.object(manager, "write_log", lambda *a: None),
            mock.patch.object(manager, "get_server_dir", lambda name: name),
            mock.patch.object(manager, "read_properties", lambda d: {"server-udp-ports": self.props.get(d, "")}),
            mock.patch.object(manager, "write_properties", lambda d, ch: self.props.__setitem__(d, ch["server-udp-ports"])),
            mock.patch.object(manager, "server_firewall_rules", lambda name: set()),
            mock.patch.object(manager, "properties_changed", lambda name, before: None),
            mock.patch.object(manager.services, "is_active", lambda name: True),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        try:
            os.remove(R._path())
        except OSError:
            pass

    def apply(self):
        return R.apply("alex", control=CONTROL, mappings=self.router.listing())

    def on(self, **kw):
        cfg = R.load()
        cfg.update(enabled=True, **kw)
        R._save(cfg)
        return self.apply()


class OpenOnRouter(Base):
    def test_off_by_default_does_nothing(self):
        self.assertFalse(R.load()["enabled"])
        self.assertFalse(R.due())
        self.apply()
        self.assertEqual(self.router.table, {})

    def test_forwards_each_port_to_this_machine(self):
        out = self.on()
        self.assertEqual(self.router.table[("tcp", 25565)][:2], (ME, 25565))
        self.assertEqual(self.router.table[("udp", 24454)][:2], (ME, 24454))
        self.assertIn("RedstonePanel minecraft-java", self.router.table[("tcp", 25565)][2])
        self.assertTrue(out["ok"])
        self.assertEqual(out["outside"], {"minecraft-java": {"tcp/25565": 25565, "udp/24454": 24454}})

    def test_another_machine_has_the_port_so_the_next_outside_port_is_used(self):
        self.router.table[("tcp", 25565)] = (OTHER, 25565, "RedstonePanel minecraft-java")
        out = self.on()
        self.assertEqual(self.router.table[("tcp", 25566)][:2], (ME, 25565))     # outside 25566 -> our 25565
        self.assertEqual(self.router.table[("tcp", 25565)][0], OTHER)          # theirs untouched
        self.assertEqual(R.outside_port("minecraft-java", "tcp", 25565), 25566)
        # it keeps the same outside port at the next renewal, even once 25565 is free
        del self.router.table[("tcp", 25565)]
        self.apply()
        self.assertEqual(R.outside_port("minecraft-java", "tcp", 25565), 25566)
        self.assertEqual(out["rows"]["tcp/25565"], {"state": "open", "outside": 25566})

    def test_a_router_that_only_forwards_the_same_port(self):
        self.router.same_port_only = True
        self.router.table[("tcp", 25565)] = (OTHER, 25565, "x")
        out = self.on()
        self.assertEqual(out["rows"]["tcp/25565"]["state"], "failed")
        self.assertIn("same inside port", out["rows"]["tcp/25565"]["detail"])
        self.assertFalse(out["ok"])

    def test_permanent_forwards_and_refusals(self):
        self.router.permanent_only = True
        self.router.deny = {24454}
        out = self.on()
        self.assertIn(("tcp", 25565), self.router.table)
        self.assertEqual(R.load()["made"]["tcp/25565"]["lease"], 0)
        self.assertIn("access list", out["rows"]["udp/24454"]["detail"])

    def test_718_on_every_free_port_points_to_the_access_list(self):
        self.router.refuse_all = True
        out = self.on()
        detail = out["rows"]["tcp/25565"]["detail"]
        self.assertIn("access list", detail)
        self.assertNotIn("another device", detail)

    def test_java_game_ports_can_be_left_to_a_proxy(self):
        self.on(java=False)
        self.assertNotIn(("tcp", 25565), self.router.table)
        self.assertIn(("udp", 24454), self.router.table)

    def test_off_removes_only_ours(self):
        self.on()
        self.router.table[("tcp", 30000)] = (OTHER, 30000, "someone else")
        with mock.patch.object(P, "_upnp_control", lambda gw, timeout=3.0: CONTROL), \
                mock.patch.object(P, "upnp_mappings_from", lambda found: self.router.listing()):
            out = R.set_enabled(False, actor="alex")
        self.assertEqual(list(self.router.table), [("tcp", 30000)])
        self.assertEqual(out["made"], 0)
        self.assertFalse(R.due())

    def test_a_removed_server_loses_its_forwards(self):
        self.on()
        self.servers = []
        self.assertTrue(R.due())
        self.apply()
        self.assertEqual(self.router.table, {})

    def test_no_router(self):
        cfg = R.load()
        cfg["enabled"] = True
        R._save(cfg)
        with mock.patch.object(P, "_upnp_control", lambda gw, timeout=3.0: None):
            out = R.apply("alex")
        self.assertFalse(out["ok"])
        self.assertIn("didn't answer UPnP", out["error"])

    def test_renewal_is_due_at_half_the_lease(self):
        self.on()
        now = R.load()["made"]["tcp/25565"]["at"]
        self.assertFalse(R.due(now=now + 60))
        self.assertTrue(R.due(now=now + R.LEASE / 2 + 1))


class Bedrock(Base):
    def test_nethernet_gets_the_outside_gameplay_port_in_server_udp_ports(self):
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.router.table[("tcp", 19132)] = (OTHER, 19132, "x")
        self.router.table[("udp", 19132)] = (OTHER, 19132, "x")
        out = self.on()
        self.assertEqual(self.router.table[("udp", 19133)][:2], (ME, 19132))
        self.assertEqual(self.props["minecraft-bedrock"], "19133:19132")       # public:local, as BDS documents
        self.assertEqual(out["restart"], ["minecraft-bedrock"])
        R.started("minecraft-bedrock")
        self.assertEqual(R.public()["restart"], [])
        # the next renewal keeps it as it is
        self.apply()
        self.assertEqual(self.props["minecraft-bedrock"], "19133:19132")
        self.assertEqual(R.outside_port("minecraft-bedrock", "udp", 19132), 19133)
        # off: the old value comes back
        with mock.patch.object(P, "_upnp_control", lambda gw, timeout=3.0: CONTROL), \
                mock.patch.object(P, "upnp_mappings_from", lambda found: self.router.listing()):
            R.set_enabled(False, actor="alex")
        self.assertEqual(self.props["minecraft-bedrock"], "")

    def test_the_routers_public_address_goes_in_front(self):
        # Quentin's pfSense, BDS 1.26.66: without the address players outside timed out after the
        # trust prompt; with 173.41.136.110:19141:19141 they joined
        self.router.external = "8.8.4.4"
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.props["minecraft-bedrock"] = "19132"
        out = self.on()
        self.assertEqual(self.props["minecraft-bedrock"], "8.8.4.4:19132:19132")
        self.assertEqual(out["public"], "8.8.4.4")
        self.assertEqual(out["restart"], ["minecraft-bedrock"])
        # the rows still read the ports through the address
        self.assertEqual(P.udp_port_pairs(self.props["minecraft-bedrock"]), [("19132", "19132")])
        R.started("minecraft-bedrock")
        # a router that doesn't answer once keeps the last address: nothing rewritten
        self.router.external = None
        self.assertEqual(self.apply()["restart"], [])
        self.assertEqual(self.props["minecraft-bedrock"], "8.8.4.4:19132:19132")
        # a new address is written, and the server needs a restart again
        self.router.external = "8.8.8.8"
        self.assertEqual(self.apply()["restart"], ["minecraft-bedrock"])
        self.assertEqual(self.props["minecraft-bedrock"], "8.8.8.8:19132:19132")

    def test_a_typed_outside_port_is_kept(self):
        self.router.external = "8.8.4.4"
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.props["minecraft-bedrock"] = "19132"
        self.on()
        self.assertEqual(self.props["minecraft-bedrock"], "8.8.4.4:19132:19132")
        self.props["minecraft-bedrock"] = "8.8.4.4:19150:19132"         # typed in Configuration
        R.apply("alex", control=CONTROL, mappings=self.router.listing())
        self.assertEqual(self.props["minecraft-bedrock"], "8.8.4.4:19150:19132")
        self.assertEqual(self.router.table[("udp", 19150)][:2], (ME, 19132))
        self.assertNotIn(("udp", 19132), self.router.table)

    def test_the_editor_is_told_which_servers_it_keeps(self):
        self.router.external = "8.8.4.4"
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.props["minecraft-bedrock"] = "19132"
        self.assertEqual(R.udp_managed(), set())
        self.on()
        self.assertEqual(R.udp_managed(), {"minecraft-bedrock"})
        cfg = R.load()
        cfg["enabled"] = False
        R._save(cfg)
        self.assertEqual(R.udp_managed(), set())

    def test_an_emptied_value_gets_its_server_port_back(self):
        self.router.external = "8.8.4.4"
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.props["minecraft-bedrock"] = "19140"
        self.on()
        self.props["minecraft-bedrock"] = ""                             # deleted in the editor
        fill = lambda d: self.props.__setitem__(d, "19132") or True        # manager.fixed_udp_ports
        with mock.patch.object(manager, "fixed_udp_ports", fill), \
                mock.patch.object(manager, "is_nethernet", lambda props: True):
            self.apply()
        self.assertEqual(self.props["minecraft-bedrock"], "8.8.4.4:19132:19132")
        self.assertEqual(self.router.table[("udp", 19132)][:2], (ME, 19132))

    def test_a_typed_outside_port_is_noticed_without_waiting_for_renewal(self):
        self.router.external = "8.8.4.4"
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.props["minecraft-bedrock"] = "19132"
        self.on()
        self.assertFalse(R.due())
        self.props["minecraft-bedrock"] = "8.8.4.4:19150:19132"
        self.assertTrue(R.due())

    def test_a_typed_range_is_left_alone(self):
        self.router.external = "8.8.4.4"
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.props["minecraft-bedrock"] = "19132"
        self.on()
        self.props["minecraft-bedrock"] = "8.8.4.4:19400-19401:19400-19401"
        R.apply("alex", control=CONTROL, mappings=self.router.listing())
        self.assertEqual(self.props["minecraft-bedrock"], "8.8.4.4:19400-19401:19400-19401")
        self.assertEqual(R.load()["udp_props"], {})
        self.assertEqual(self.router.table[("udp", 19400)][:2], (ME, 19400))

    def test_an_upgraded_panel_asks_for_the_address_at_once(self):
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.props["minecraft-bedrock"] = "19132"
        self.on()
        self.assertFalse(R.due())                       # asked (the router didn't say): wait for renewal
        cfg = R.load()
        cfg["last"].pop("public")                       # what 1.33.4~rc3 left behind
        R._save(cfg)
        self.assertTrue(R.due())

    def test_another_outside_port_with_the_address(self):
        self.router.external = "8.8.4.4"
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.router.table[("udp", 19132)] = (OTHER, 19132, "x")
        self.on()
        self.assertEqual(self.props["minecraft-bedrock"], "8.8.4.4:19133:19132")

    def test_a_private_router_address_is_left_out(self):
        self.router.external = "100.64.3.4"            # carrier-grade NAT in front: no use to players
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.props["minecraft-bedrock"] = "19132"
        self.on()
        self.assertEqual(self.props["minecraft-bedrock"], "19132")
        self.assertEqual(R.udp_value(None, 19142, 19141), "19142:19141")

    def test_its_own_port_free_needs_no_change(self):
        self.servers = [bedrock("minecraft-bedrock", "19132")]
        self.props["minecraft-bedrock"] = "19132"
        out = self.on()
        self.assertEqual(self.props["minecraft-bedrock"], "19132")
        self.assertEqual(out["restart"], [])


class WhatPlayersSee(Base):
    def test_join_info_and_port_forwarding_show_the_outside_port(self):
        self.router.table[("tcp", 25565)] = (OTHER, 25565, "x")
        self.on()
        out = joinpage._router_ports({"name": "minecraft-java", "edition": "Java", "port": "25565", "geyser_port": ""})
        self.assertEqual(out["port"], "25566")
        rows = P._outside([P._row("25565", "tcp", "forward", "Game (Java)")], "minecraft-java", R.public())
        self.assertEqual((rows[0]["port"], rows[0]["inside"]), ("25566", "25565"))

    def test_two_machines_on_their_routers_ports_are_no_clash(self):
        members = [{"name": "captain", "id": "local", "servers": [{"name": "minecraft-java", "edition": "Java",
                    "rows": [P._row("25565", "tcp", "forward", "Game (Java)")]}]},
                   {"name": "Batman", "id": "n-bat", "servers": [{"name": "minecraft-java", "edition": "Java",
                    "rows": [P._row("25566", "tcp", "forward", "Game (Java)", inside="25565")]}]}]
        self.assertEqual(P.conflicts(members), [])


class Proxy(unittest.TestCase):
    def test_java_servers_behind_a_proxy_are_no_clash(self):
        m = lambda name, mid, ed, port, proto: {"name": name, "id": mid, "state": "ok", "servers": [
            {"name": "s", "edition": ed, "rows": [P._row(port, proto, "forward", "Game")]}]}
        members = [m("captain", "local", "Java", "25565", "tcp"), m("Batman", "n-bat", "Java", "25565", "tcp"),
                   m("Yoda", "n-yoda", "Bedrock", "19132", "udp"), m("Vader", "n-v", "Bedrock", "19132", "udp")]
        with mock.patch.object(P, "local_report", lambda ls=None: {k: v for k, v in members[0].items() if k != "id"}), \
                mock.patch("core.cluster.role", lambda: "master"), \
                mock.patch("core.cluster.load_nodes", lambda: [{"id": x["id"]} for x in members[1:]]), \
                mock.patch.object(P, "_node_report", lambda n, actor=None: next(x for x in members if x["id"] == n["id"])), \
                mock.patch("core.publicip.view", lambda mid, cfg: {}), \
                mock.patch("core.cfnames.load", lambda: {"java_proxy": True}):
            ov = P.overview()
        self.assertEqual([(c["proto"], c["port"]) for c in ov["conflicts"]], [("udp", "19132")])
        self.assertTrue(ov["java_proxy"])


if __name__ == "__main__":
    unittest.main()
