"""Nodes on other internet connections (1.29.2, core/publicip.py): a machine finds its own public
address (its network card on a VPS, its router, then Cloudflare only when Server names are in use),
the master keeps each node's in Server names' state and uses it only when it differs from its own,
the admin's choice per node from Port forwarding, and what follows: join pages and Port
forwarding's clashes and checks, with or without Cloudflare."""
import os
import unittest
from unittest import mock

try:                                     # sets up the data folder first
    from test_cftunnel import Base                        # noqa: F401
except ImportError:                      # run as tests.test_publicip
    from tests.test_cftunnel import Base                  # noqa: F401

from core import cfnames as N            # noqa: E402
from core import cluster                 # noqa: E402
from core import cluster_client          # noqa: E402
from core import portforward             # noqa: E402
from core import publicip as I           # noqa: E402

HOME = "81.2.69.7"
AWAY = "81.2.70.20"
NODES = [{"id": "n-barn", "name": "Barn", "url": "https://10.0.0.9:8443"},
         {"id": "n-den", "name": "Den", "url": "https://10.0.0.10:8443"}]


def router(addr):
    return lambda: {"address": addr, "method": "NAT-PMP", "gateway": "192.168.1.1", "kind": portforward.classify(addr)}


def no_router():
    raise portforward.ForwardError("The router at 192.168.1.1 didn't answer NAT-PMP or UPnP.")


class Isolated(Base):
    def setUp(self):
        super().setUp()
        self.nodes = [dict(n) for n in NODES]
        self.public = ""
        self.lan = "192.168.1.5"
        self.answers = {}
        self.asked = []
        self.log = []
        for p in (mock.patch.object(N, "STATE_FILE", os.path.join(self.dir, "cloudflare-names.json")),
                  mock.patch.object(portforward, "load", lambda: {"public_address": self.public}),
                  mock.patch.object(portforward, "default_gateway", lambda: "192.168.1.1"),
                  mock.patch.object(portforward, "primary_ip", lambda gw=None: self.lan),
                  mock.patch.object(cluster, "role", lambda: "master"),
                  mock.patch.object(cluster, "load_nodes", lambda: [dict(n) for n in self.nodes]),
                  mock.patch.object(cluster_client, "call_node", self.call_node),
                  mock.patch.object(I, "_log", self.log.append),
                  mock.patch.object(I, "_names_follow", lambda: None)):
            p.start()
            self.addCleanup(p.stop)
        I.forget_own()
        self.addCleanup(I.forget_own)

    def call_node(self, node, method, path, **kw):
        self.asked.append((node["id"], path))
        a = self.answers.get(node["id"], {"ip": "", "error": "nothing"})
        if isinstance(a, Exception):
            raise a
        return dict(a)

    def refresh(self, local=None, **kw):
        here = {"ip": HOME, "how": "router", "gateway": "192.168.1.1", "lan_ip": "192.168.1.5"}
        return I.refresh(own_fn=lambda cloudflare=False: dict(local if local is not None else here), **kw)

    def eff(self, member):
        return I.effective(N.load(), member)


class Own(Isolated):
    def test_a_vps_has_it_on_its_network_card(self):
        self.lan = "81.2.69.50"
        out = I.own(router=lambda: self.fail("router asked"), trace=lambda: self.fail("Cloudflare asked"))
        self.assertEqual((out["ip"], out["how"]), ("81.2.69.50", "interface"))

    def test_asks_the_router_first(self):
        out = I.own(cloudflare=True, router=router(AWAY), trace=lambda: self.fail("Cloudflare asked"))
        self.assertEqual((out["ip"], out["how"], out["gateway"], out["lan_ip"]), (AWAY, "router", "192.168.1.1", "192.168.1.5"))

    def test_cloudflare_only_when_the_master_uses_server_names(self):
        out = I.own(router=no_router, trace=lambda: self.fail("Cloudflare asked"))
        self.assertEqual(out["ip"], "")
        self.assertIn("didn't answer", out["error"])
        out = I.own(cloudflare=True, router=no_router, trace=lambda: AWAY)
        self.assertEqual((out["ip"], out["how"]), (AWAY, "cloudflare"))

    def test_a_router_behind_another_router_isnt_the_address(self):
        out = I.own(cloudflare=True, router=router("192.168.0.2"), trace=lambda: AWAY)
        self.assertEqual((out["ip"], out["how"]), (AWAY, "cloudflare"))
        out = I.own(router=router("100.72.1.9"), trace=lambda: AWAY)
        self.assertEqual(out["ip"], "")
        self.assertIn("carrier-grade", out["error"])

    def test_kept_a_few_minutes(self):
        I.own(router=router(AWAY))
        with mock.patch.object(portforward, "lookup_public_address", lambda: self.fail("asked again")):
            self.assertEqual(I.own()["ip"], AWAY)
        I.forget_own()
        with mock.patch.object(portforward, "lookup_public_address", router(HOME)):
            self.assertEqual(I.own()["ip"], HOME)

    def test_the_route_is_the_masters_only(self):
        self.assertTrue(any(m == "GET" and r == r"/api/cluster/public-ip" for m, r in cluster.NODE_ROUTES))
        main = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
        with open(main) as f:                # read, not imported: the system Python may lack FastAPI
            line = next(x for x in f if x.startswith("NODE_ONLY_API"))
        self.assertIn('"/api/cluster/public-ip"', line)


class Master(Isolated):
    def test_a_node_at_home_keeps_this_panels_address(self):
        self.answers = {"n-barn": {"ip": HOME, "how": "router", "gateway": "192.168.1.1", "lan_ip": "192.168.1.9"}}
        self.refresh()
        self.assertEqual(self.eff("n-barn"), "")
        self.assertEqual(self.asked[0], ("n-barn", "/api/cluster/public-ip?cloudflare=0"))   # no Cloudflare without names
        self.assertEqual(self.eff("n-den"), "")             # couldn't tell: this panel's address

    def test_a_node_elsewhere_gets_its_own(self):
        self.answers = {"n-barn": {"ip": AWAY, "how": "router", "gateway": "192.168.7.1", "lan_ip": "192.168.7.4"}}
        self.refresh()
        self.assertEqual(self.eff("n-barn"), AWAY)
        self.assertTrue(any("Barn's servers are now reached on " + AWAY in m for m in self.log))
        v = I.view("n-barn")
        self.assertEqual((v["mode"], v["found"], v["how"], v["master_ip"]), ("auto", AWAY, "router", HOME))
        # a missed answer keeps the last address
        self.answers["n-barn"] = cluster_client.NodeError("unreachable", "timed out")
        self.refresh()
        self.assertEqual(self.eff("n-barn"), AWAY)
        self.assertIn("Couldn't ask Barn", I.view("n-barn")["error"])
        self.answers["n-barn"] = cluster_client.NodeError("error", "Not Found", 404)
        self.refresh()
        self.assertIn("updated to 1.29.1", I.view("n-barn")["error"])

    def test_this_panels_address_unknown_same_router_means_home(self):
        self.answers = {"n-barn": {"ip": AWAY, "gateway": "192.168.1.1", "lan_ip": "192.168.1.9"},
                        "n-den": {"ip": "81.2.70.30", "gateway": "10.9.0.1", "lan_ip": "10.9.0.4"}}
        self.refresh(local={"ip": "", "error": "no router", "gateway": "192.168.1.1", "lan_ip": "192.168.1.5"})
        self.assertEqual(self.eff("n-barn"), "")            # behind this panel's router
        self.assertEqual(self.eff("n-den"), "81.2.70.30")
        self.public = HOME                                  # Port forwarding's address counts as this panel's
        self.assertEqual(self.eff("n-barn"), AWAY)

    def test_the_admins_choice(self):
        self.answers = {"n-barn": {"ip": AWAY}}
        self.refresh()
        with self.assertRaisesRegex(I.PublicIpError, "private"):
            I.set_mode("n-barn", "own", "192.168.9.9", "alex")
        with self.assertRaisesRegex(I.PublicIpError, "Type Barn's public address"):
            I.set_mode("n-barn", "own", "", "alex")
        with self.assertRaisesRegex(I.PublicIpError, "isn't in the cluster"):
            I.set_mode("n-gone", "same", "", "alex")
        self.assertEqual(I.set_mode("n-barn", "same", "", "alex")["effective"], "")
        self.asked.clear()
        self.refresh()
        self.assertNotIn("n-barn", [a[0] for a in self.asked])     # not asked while set by hand
        self.assertEqual(I.set_mode("n-barn", "own", "81.2.71.50", "alex")["effective"], "81.2.71.50")
        self.assertTrue(any("alex set Barn's public address to 81.2.71.50" in m for m in self.log))
        self.assertEqual(N.load()["hosts"]["n-barn"]["mode"], "own")   # one store: Server names shows it too
        self.assertEqual(I.set_mode("n-barn", "auto", "", "alex")["effective"], AWAY)

    def test_the_host_name_is_kept(self):
        cfg = N.load()
        cfg["hosts"]["n-barn"] = {"name": "barn.example.org", "mode": "auto", "ip": "", "take_over": False}
        N._save(cfg)
        I.set_mode("n-barn", "own", "81.2.71.50", "alex")
        self.assertEqual(N.load()["hosts"]["n-barn"]["name"], "barn.example.org")

    def test_join_pages_without_cloudflare_show_the_nodes_address(self):
        from core import joinpage
        self.public = HOME
        self.answers = {"n-barn": {"ip": AWAY}}
        self.refresh()
        page = {"address": ""}
        a = joinpage.addresses(page, {"edition": "Java", "port": "25570"}, key="n-barn/lobby")
        self.assertEqual(a["java"], f"{AWAY}:25570")
        a = joinpage.addresses(page, {"edition": "Bedrock", "port": "19132"}, key="n-den/pe")
        self.assertEqual(a["bedrock"], {"host": HOME, "port": "19132"})


class PortForwarding(Isolated):
    def members(self):
        rows = lambda port: [{"kind": "forward", "port": port, "proto": "tcp", "check": "java"}]
        return [{"id": "local", "name": "Home", "local": True, "servers": [{"name": "survival", "rows": rows("25565")}]},
                {"id": "n-barn", "name": "Barn", "servers": [{"name": "farm", "rows": rows("25565")}],
                 "public_ip": I.view("n-barn")}]

    def test_clashes_only_on_the_same_address(self):
        self.refresh()
        self.assertEqual(len(portforward.conflicts(self.members())), 1)
        self.answers = {"n-barn": {"ip": AWAY}}
        self.refresh()
        self.assertEqual(portforward.conflicts(self.members()), [])

    def test_check_tries_the_nodes_own_address(self):
        self.answers = {"n-barn": {"ip": AWAY}}
        self.refresh()
        tried = []
        with mock.patch.dict(portforward.CHECKS, {"java": lambda host, port: tried.append(host) or {}}), \
                mock.patch.object(portforward.socket, "getaddrinfo", lambda a, p: [(0, 0, 0, "", (HOME, 0))]):
            out = portforward.check({"public_address": HOME, "members": self.members()})
        self.assertEqual(sorted(tried), sorted([HOME, AWAY]))
        self.assertEqual({r["member"]: r["address"] for r in out["results"]}, {"local": HOME, "n-barn": AWAY})


class Loop(Isolated):
    def test_asks_only_when_server_names_doesnt(self):
        with mock.patch.object(I, "refresh", lambda **kw: self.asked.append("refresh")):
            self.assertTrue(I.tick())
            cfg = N.load()
            cfg["names"] = {"n-barn/farm": "farm.example.org"}
            N._save(cfg)
            self.assertFalse(I.tick())                    # Server names asks on each of its checks
        self.assertEqual(self.asked, ["refresh"])


if __name__ == "__main__":
    unittest.main()
