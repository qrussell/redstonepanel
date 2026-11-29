"""Nodes on other internet connections (1.30, core/publicip.py): a node finds its own public
address (its router, then Cloudflare only when Server names are in use), the master keeps each
node's and uses it only when it differs from its own, the admin's choice per node, and what
follows: server names on Cloudflare, join pages, Port forwarding's clashes and checks."""
import os
import unittest
from unittest import mock

try:                                     # sets up the data folder first
    from test_cftunnel import Base                        # noqa: F401
    from test_cfnames import Names                        # noqa: F401
except ImportError:                      # run as tests.test_publicip
    from tests.test_cftunnel import Base                  # noqa: F401
    from tests.test_cfnames import Names                  # noqa: F401

from core import cfnames as N            # noqa: E402
from core import cluster                 # noqa: E402
from core import cluster_client          # noqa: E402
from core import joinpage                # noqa: E402
from core import portforward             # noqa: E402
from core import publicip as I           # noqa: E402

HOME = "81.2.69.7"
AWAY = "81.2.70.20"
NODES = [{"id": "n-abcd", "name": "Barn", "url": "https://10.0.0.9:8443"},
         {"id": "n-ef01", "name": "Den", "url": "https://10.0.0.10:8443"}]


def router(addr):
    return lambda: {"address": addr, "method": "NAT-PMP", "gateway": "192.168.1.1", "kind": portforward.classify(addr)}


def no_router():
    raise portforward.ForwardError("The router at 192.168.1.1 didn't answer NAT-PMP or UPnP.")


class Isolated(Base):
    def setUp(self):
        super().setUp()
        self.role = "master"
        self.nodes = [dict(n) for n in NODES]
        for p in (mock.patch.object(I, "STATE_FILE", os.path.join(self.dir, "node-public-ips.json")),
                  mock.patch.object(N, "STATE_FILE", os.path.join(self.dir, "cloudflare-names.json")),
                  mock.patch.object(portforward, "_path", lambda: os.path.join(self.dir, "port-forwarding.json")),
                  mock.patch.object(portforward, "default_gateway", lambda: "192.168.1.1"),
                  mock.patch.object(portforward, "primary_ip", lambda gw=None: "192.168.1.5"),
                  mock.patch.object(cluster, "load_nodes", lambda: [dict(n) for n in self.nodes]),
                  mock.patch.object(I, "_changed", lambda: None)):
            p.start()
            self.addCleanup(p.stop)
        I.forget_own()
        self.addCleanup(I.forget_own)
        self.answers = {}

    def ask(self, node, cloudflare, fresh=False):
        self.asked = getattr(self, "asked", []) + [(node["id"], cloudflare)]
        return dict(self.answers.get(node["id"]) or {"error": "nothing"})

    def refresh(self, local=None):
        return I.refresh(ask=self.ask, own_fn=lambda cloudflare=False: dict(
            local or {"ip": HOME, "how": "router", "gateway": "192.168.1.1", "lan_ip": "192.168.1.5"}))


class Own(Isolated):
    def test_asks_the_router_first(self):
        out = I.own(router=router(AWAY), trace=lambda: self.fail("Cloudflare asked"))
        self.assertEqual((out["ip"], out["how"], out["gateway"], out["lan_ip"]), (AWAY, "router", "192.168.1.1", "192.168.1.5"))

    def test_cloudflare_only_when_the_master_uses_server_names(self):
        out = I.own(router=no_router, trace=lambda: self.fail("Cloudflare asked"))
        self.assertEqual(out["ip"], "")
        self.assertIn("didn't answer", out["error"])
        I.forget_own()
        out = I.own(cloudflare=True, router=no_router, trace=lambda: AWAY)
        self.assertEqual((out["ip"], out["how"]), (AWAY, "cloudflare"))

    def test_a_router_behind_another_router_isnt_the_address(self):
        out = I.own(cloudflare=True, router=router("192.168.0.2"), trace=lambda: AWAY)
        self.assertEqual((out["ip"], out["how"]), (AWAY, "cloudflare"))
        I.forget_own()
        out = I.own(router=router("100.64.3.4"))
        self.assertEqual(out["ip"], "")
        self.assertIn("carrier-grade NAT", out["error"])

    def test_kept_a_few_minutes(self):
        calls = []

        def r():
            calls.append(1)
            return router(AWAY)()
        I.own(router=r, now=1000)
        I.own(router=r, now=1100)
        self.assertEqual(len(calls), 1)
        I.own(router=r, cloudflare=True, trace=lambda: AWAY, now=1150)      # asked for more: asks again
        I.own(router=r, now=1200)                                          # what it has covers it
        I.own(router=r, now=1150 + I.OWN_FOR + 1)
        self.assertEqual(len(calls), 3)

    def test_only_the_masters_token_reaches_it(self):
        self.assertTrue(cluster.path_allowed("GET", "/api/cluster/public-ip"))
        self.assertFalse(cluster.path_allowed("PUT", "/api/cluster/public-ip"))
        self.assertFalse(cluster.proxy_allowed("GET", "/api/cluster/public-ip"))   # never passed on for a user
        import ast
        tree = ast.parse(open(os.path.join(os.path.dirname(__file__), "..", "main.py"), encoding="utf-8").read())
        only = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "NODE_ONLY_API")
        self.assertIn("/api/cluster/public-ip", ast.literal_eval(only))


class Effective(Isolated):
    def test_a_node_at_home_keeps_the_masters_address(self):
        self.answers = {"n-abcd": {"ip": HOME, "how": "router", "gateway": "192.168.1.1", "lan_ip": "192.168.1.9"}}
        self.refresh()
        self.assertEqual(I.effective("n-abcd"), "")
        self.assertEqual(I.view("n-abcd")["master_ip"], HOME)

    def test_a_node_elsewhere_gets_its_own(self):
        self.answers = {"n-abcd": {"ip": AWAY, "how": "router", "gateway": "192.168.1.1", "lan_ip": "192.168.1.9"}}
        self.refresh()
        self.assertEqual(I.effective("n-abcd"), AWAY)
        self.assertEqual(I.effective("n-ef01"), "")                 # couldn't tell: the master's
        self.assertEqual(I.effective("local"), "")
        self.assertTrue(any("Barn's public address is now 81.2.70.20" in m for m in self.log))

    def test_master_address_unknown_goes_by_the_router(self):
        self.answers = {"n-abcd": {"ip": AWAY, "gateway": "192.168.1.1", "lan_ip": "192.168.1.9"},
                        "n-ef01": {"ip": AWAY, "gateway": "10.1.1.1", "lan_ip": "10.1.1.4"}}
        self.refresh(local={"error": "no router", "gateway": "192.168.1.1", "lan_ip": "192.168.1.5"})
        self.assertEqual(I.master_ip(), "")
        self.assertEqual(I.effective("n-abcd"), "")                 # same router and LAN: at home
        self.assertEqual(I.effective("n-ef01"), AWAY)

    def test_masters_address_from_server_names_or_port_forwarding(self):
        portforward.save("81.2.69.99")
        self.assertEqual(I.master_ip({}), "81.2.69.99")
        portforward.save("play.example.org")                        # a name isn't compared
        self.assertEqual(I.master_ip({}), "")
        N._save(dict(N._defaults(), names={"survival": "survival.example.org"}, current_ip=HOME))
        self.assertEqual(I.master_ip({}), HOME)

    def test_a_missed_answer_keeps_the_last_address(self):
        self.answers = {"n-abcd": {"ip": AWAY, "gateway": "192.168.1.1"}}
        self.refresh()
        self.answers = {"n-abcd": {"error": "The router didn't answer."}}
        self.refresh()
        self.assertEqual(I.effective("n-abcd"), AWAY)
        self.assertEqual(I.load()["n-abcd"]["error"], "The router didn't answer.")

    def test_an_older_node(self):
        def call(node, method, path, **kw):
            raise cluster_client.NodeError("error", "Not Found", status=404)
        with mock.patch.object(cluster_client, "call_node", call):
            got = I._ask(NODES[0], False)
        self.assertTrue(got["old"])
        self.assertIn("older RedstonePanel", got["error"])

    def test_asks_cloudflare_only_with_server_names(self):
        self.refresh()
        self.assertEqual({c for _, c in self.asked}, {False})
        N._save(dict(N._defaults(), names={"survival": "survival.example.org"}))
        self.asked = []
        self.refresh()
        self.assertEqual({c for _, c in self.asked}, {True})

    def test_a_node_that_left_is_forgotten(self):
        self.answers = {"n-abcd": {"ip": AWAY}}
        self.refresh()
        self.nodes = self.nodes[1:]
        self.refresh()
        self.assertNotIn("n-abcd", I.load())

    def test_only_a_master_asks(self):
        self.role = "standalone"
        self.assertEqual(self.refresh(), {})
        with self.assertRaisesRegex(I.PublicIpError, "master"):
            I.set_mode("n-abcd", "same")


class Choice(Isolated):
    def test_same_and_typed(self):
        self.answers = {"n-abcd": {"ip": AWAY}}
        self.refresh()
        I.set_mode("n-abcd", "same", actor="alex")
        self.assertEqual(I.effective("n-abcd"), "")
        out = I.set_mode("n-abcd", "typed", " 81.2.71.50 ", actor="alex")
        self.assertEqual(out["effective"], "81.2.71.50")
        self.assertEqual(I.effective("n-ef01"), "")
        self.assertTrue(any("alex set Barn's public address to 81.2.71.50" in m for m in self.log))
        self.refresh()                                              # asking again keeps the choice
        self.assertEqual(I.effective("n-abcd"), "81.2.71.50")
        I.set_mode("n-abcd", "auto")
        self.assertEqual(I.effective("n-abcd"), AWAY)

    def test_refuses_what_cant_work(self):
        for ip, why in (("", "Type"), ("nope", "IPv4"), ("192.168.1.20", "private"), ("100.64.0.9", "carrier-grade"),
                        ("2001:db8::1", "IPv6")):
            with self.assertRaisesRegex(I.PublicIpError, why):
                I.set_mode("n-abcd", "typed", ip)
        with self.assertRaisesRegex(I.PublicIpError, "isn't in the cluster"):
            I.set_mode("n-9999", "same")
        with self.assertRaisesRegex(I.PublicIpError, "Choose"):
            I.set_mode("n-abcd", "sometimes")


class Follows(Isolated):
    """Join pages and Port forwarding."""
    def setUp(self):
        super().setUp()
        self.answers = {"n-abcd": {"ip": AWAY}}
        self.refresh()
        portforward.save("play.example.org")

    def test_join_page_of_a_node_elsewhere(self):
        cfg = dict(joinpage.page("x"), address="")
        java = {"edition": "Java", "port": "25566"}
        self.assertEqual(joinpage.addresses(cfg, java, key="n-abcd/survival")["java"], f"{AWAY}:25566")
        self.assertEqual(joinpage.addresses(cfg, java, key="n-ef01/survival")["java"], "play.example.org:25566")
        self.assertEqual(joinpage.addresses(cfg, java, key="survival")["java"], "play.example.org:25566")
        typed = dict(cfg, address="mc.friend.example")           # the page's own address still wins
        self.assertEqual(joinpage.addresses(typed, java, key="n-abcd/survival")["java"], "mc.friend.example:25566")
        bedrock = joinpage.addresses(cfg, {"edition": "Bedrock", "port": "19132"}, key="n-abcd/bedrock")["bedrock"]
        self.assertEqual(bedrock, {"host": AWAY, "port": "19132"})

    def test_ports_on_different_addresses_dont_clash(self):
        rows = [{"kind": "forward", "port": "25565", "proto": "tcp"}]
        members = [{"name": "Home", "servers": [{"name": "survival", "rows": rows}]},
                   {"name": "Barn", "public_ip": {"effective": AWAY}, "servers": [{"name": "survival", "rows": rows}]},
                   {"name": "Den", "public_ip": {"effective": ""}, "servers": [{"name": "creative", "rows": rows}]}]
        clashes = portforward.conflicts(members)
        self.assertEqual([[u["member"] for u in c["users"]] for c in clashes], [["Home", "Den"]])

    def test_overview_says_where_each_node_is(self):
        with mock.patch.object(portforward, "local_report", lambda ls=None: {"name": "Home", "servers": [], "machine": []}), \
                mock.patch.object(portforward, "_node_report", lambda n, actor=None: {"id": n["id"], "name": n["name"],
                                                                                       "state": "ok", "servers": []}):
            out = portforward.overview()
        by = {m["id"]: m for m in out["members"]}
        self.assertNotIn("public_ip", by["local"])
        self.assertEqual(by["n-abcd"]["public_ip"]["effective"], AWAY)
        self.assertEqual(by["n-ef01"]["public_ip"]["effective"], "")

    def test_check_goes_to_the_nodes_own_address(self):
        seen = []
        report = {"public_address": HOME, "members": [
            {"id": "local", "servers": [{"name": "survival", "motd": "", "rows": [{"kind": "forward", "port": "25565", "proto": "tcp", "check": "tcp"}]}]},
            {"id": "n-abcd", "public_ip": {"effective": AWAY},
             "servers": [{"name": "farm", "motd": "", "rows": [{"kind": "forward", "port": "25570", "proto": "tcp", "check": "tcp"}]}]}]}
        with mock.patch.dict(portforward.CHECKS, {"tcp": lambda host, port, timeout=3: seen.append((host, port)) or {}}), \
                mock.patch("socket.getaddrinfo", lambda a, p: [(0, 0, 0, "", (a, 0))]):
            portforward.check(report)
        self.assertEqual(sorted(seen), [(HOME, 25565), (AWAY, 25570)])


class NodeNames(Names):
    """Server names on Cloudflare for a node elsewhere. Names' own tests run in test_cfnames."""
    def setUp(self):
        super().setUp()
        self.role = "master"
        self.servers += [{"key": "n-abcd/farm", "member": "n-abcd", "member_name": "Barn", "name": "farm",
                          "edition": "Java", "port": "25565"},
                         {"key": "n-abcd/pe", "member": "n-abcd", "member_name": "Barn", "name": "pe",
                          "edition": "Bedrock", "port": "19132"}]
        p = mock.patch.object(I, "STATE_FILE", os.path.join(self.dir, "node-public-ips.json"))
        p.start()
        self.addCleanup(p.stop)
        I._save({"n-abcd": dict(I._entry(), found=AWAY, how="router")})

    def test_a_node_elsewhere_gets_its_own_a_record(self):
        out = N.save({"names": {"survival": "survival", "n-abcd/farm": "farm"}}, "alex")
        a = {h: r["content"] for h, r in self.records("A").items()}
        self.assertEqual(a, {"survival.example.org": HOME, "farm.example.org": AWAY})
        rows = {s["key"]: s for s in out["servers"]}
        self.assertEqual((rows["n-abcd/farm"]["ip"], rows["n-abcd/farm"]["own_ip"]), (AWAY, True))
        self.assertEqual((rows["survival"]["ip"], rows["survival"]["own_ip"]), (HOME, False))
        # the node comes home (or the admin says it's the master's): the record follows
        I._save({"n-abcd": dict(I._entry(), found=HOME)})
        N.apply()
        self.assertEqual(self.records("A")["farm.example.org"]["content"], HOME)

    def test_a_shared_name_at_two_addresses_cant_work(self):
        N.save({"names": {"bedrock": "mix", "n-abcd/farm": "mix"}}, "alex")   # Bedrock at home, Java elsewhere
        self.assertNotIn("mix.example.org", self.records("A"))
        err = N.load()["errors"]["mix.example.org"]
        self.assertIn("different internet addresses", err)
        N.save({"names": {"n-abcd/pe": "mix", "n-abcd/farm": "mix"}}, "alex")  # both elsewhere: fine
        self.assertEqual(self.records("A")["mix.example.org"]["content"], AWAY)
        self.assertEqual(N.load()["errors"], {})

    def test_desired_alone(self):
        cfg = {"names": {"a": "x.example.org", "b": "x.example.org", "c": "y.example.org"}}
        det = {"a": {"edition": "Java", "port": "25566"}, "b": {"edition": "Bedrock", "port": "19132"},
               "c": {"edition": "Java", "port": "25566"}}
        clashes = {}
        want = N.desired(cfg, HOME, det, {"b": AWAY}, clashes)
        self.assertEqual([(w["type"], w["name"]) for w in want], [("A", "y.example.org"), ("SRV", "_minecraft._tcp.y.example.org")])
        self.assertEqual(list(clashes), ["x.example.org"])
        self.assertEqual(len(N.desired(cfg, HOME, det)), 4)                 # without ips, as in 1.29


# Names' own tests run in test_cfnames; only NodeNames' run here
for _n in [n for n in dir(Names) if n.startswith("test_")]:
    if _n not in NodeNames.__dict__:
        setattr(NodeNames, _n, None)
del Names

if __name__ == "__main__":
    unittest.main()
