"""Server names on Cloudflare (1.29): DNS-only A records to the public address, SRV records for
Java servers on other ports, following a new public address, only touching the panel's own
records, the join page's address, and refusing what can't work (CGNAT, double NAT, clashes).
Cloudflare is the stand-in from test_cftunnel."""
import os
import unittest
from unittest import mock

try:                                     # sets up the data folder first
    from test_cftunnel import API_TOKEN, ZONE, Base           # noqa: F401
except ImportError:                      # run as tests.test_cfnames
    from tests.test_cftunnel import API_TOKEN, ZONE, Base     # noqa: F401

from core import cfnames as N            # noqa: E402
from core import cftunnel as T           # noqa: E402
from core import joinpage                # noqa: E402

SERVERS = [{"key": "survival", "member": "local", "member_name": "", "name": "survival", "edition": "Java", "port": "25565"},
           {"key": "creative", "member": "local", "member_name": "", "name": "creative", "edition": "Java", "port": "25566"},
           {"key": "bedrock", "member": "local", "member_name": "", "name": "bedrock", "edition": "Bedrock", "port": "19132"}]


class NamesBase(Base):
    def setUp(self):
        super().setUp()
        self.ip = "81.2.69.7"
        self.servers = [dict(s) for s in SERVERS]
        for p in (mock.patch.object(N, "STATE_FILE", os.path.join(self.dir, "cloudflare-names.json")),
                  mock.patch.object(N, "_trace", lambda: self.ip),
                  mock.patch.object(N, "servers", lambda: [dict(s) for s in self.servers]),
                  mock.patch.object(N, "_details", lambda key, known=None: next(
                      ({"edition": s["edition"], "port": s["port"], "geyser_port": s.get("geyser_port", "")}
                       for s in self.servers if s["key"] == key), {}))):
            p.start()
            self.addCleanup(p.stop)
        self.configure()

    def records(self, type_=None):
        return {r["name"]: r for r in self.cf.dns.values() if not type_ or r["type"] == type_}



class Names(NamesBase):
    def test_needs_the_token_and_domain(self):
        T.save_settings({"forget_token": True}, "alex")
        with self.assertRaisesRegex(N.NamesError, "API token"):
            N.save({"names": {"survival": "survival"}}, "alex")

    def test_names_make_dns_only_records_and_srv_for_other_ports(self):
        out = N.save({"names": {"survival": "survival", "creative": "creative", "bedrock": "bedrock"}}, "alex")
        a = self.records("A")
        self.assertEqual({h: (r["content"], r["proxied"]) for h, r in a.items()},
                         {"survival.example.org": ("81.2.69.7", False), "creative.example.org": ("81.2.69.7", False),
                          "bedrock.example.org": ("81.2.69.7", False)})
        srv = self.records("SRV")
        self.assertEqual(list(srv), ["_minecraft._tcp.creative.example.org"])
        self.assertEqual(srv["_minecraft._tcp.creative.example.org"]["data"],
                         {"priority": 0, "weight": 5, "port": 25566, "target": "creative.example.org"})
        self.assertTrue(all(r.get("comment") == T.DNS_COMMENT for r in list(a.values()) + list(srv.values())))
        rows = {s["key"]: s for s in out["servers"]}
        self.assertEqual(rows["creative"]["players"]["java"], "creative.example.org")
        self.assertEqual(rows["bedrock"]["players"]["bedrock"], {"host": "bedrock.example.org", "port": "19132"})
        self.assertEqual(rows["survival"]["label"], "survival")
        self.assertTrue(out["last"]["ok"])

    def test_a_new_public_address_moves_the_records(self):
        N.save({"names": {"survival": "survival"}}, "alex")
        self.ip = "81.2.69.20"
        self.assertTrue(N.tick())
        self.assertEqual(self.records("A")["survival.example.org"]["content"], "81.2.69.20")
        self.assertEqual(len(self.records("A")), 1)
        self.assertTrue(any("changed from 81.2.69.7 to 81.2.69.20" in m for m in self.log))

    def test_nothing_changes_when_nothing_moved(self):
        N.save({"names": {"survival": "survival"}}, "alex")
        n = len([c for c in self.cf.calls if c[0] in ("POST", "PATCH", "DELETE")])
        N.tick()
        self.assertEqual(len([c for c in self.cf.calls if c[0] in ("POST", "PATCH", "DELETE")]), n)

    def test_a_port_change_moves_the_srv_record(self):
        N.save({"names": {"survival": "survival"}}, "alex")
        self.assertEqual(self.records("SRV"), {})
        self.servers[0]["port"] = "25570"
        N.tick()
        self.assertEqual(self.records("SRV")["_minecraft._tcp.survival.example.org"]["data"]["port"], 25570)
        self.servers[0]["port"] = "25565"
        N.tick()
        self.assertEqual(self.records("SRV"), {})

    def test_dropping_a_name_removes_only_its_records(self):
        N.save({"names": {"survival": "survival", "creative": "creative"}}, "alex")
        N.save({"names": {"survival": "survival", "creative": ""}}, "alex")
        self.assertEqual(sorted(self.records()), ["nas.example.org", "survival.example.org"])

    def test_someone_elses_record_is_never_touched(self):
        self.cf.dns["r-mine"] = {"id": "r-mine", "type": "A", "name": "survival.example.org", "content": "192.0.2.1", "proxied": False}
        out = N.save({"names": {"survival": "survival", "bedrock": "bedrock"}}, "alex")
        self.assertEqual(self.cf.dns["r-mine"]["content"], "192.0.2.1")
        row = next(s for s in out["servers"] if s["key"] == "survival")
        self.assertIn("didn't make", row["error"])
        self.assertFalse(row["live"])
        self.assertIn("bedrock.example.org", self.records("A"))          # the others still get theirs
        self.assertFalse(out["last"]["ok"])
        N.remove_all("alex")
        self.assertIn("r-mine", self.cf.dns)
        self.assertIn("r-nas", self.cf.dns)

    def test_a_tunnel_cname_on_the_name_is_explained(self):
        out = N.save({"names": {"survival": "nas"}}, "alex")
        self.assertIn("CNAME", next(s for s in out["servers"] if s["key"] == "survival")["error"])

    def test_the_tunnels_own_names_are_refused(self):
        with self.assertRaisesRegex(N.NamesError, "join pages' name"):
            N.save({"names": {"survival": "play"}}, "alex")

    def test_two_java_servers_cant_share_a_name_but_java_and_bedrock_can(self):
        with self.assertRaisesRegex(N.NamesError, "both Java servers"):
            N.save({"names": {"survival": "mc", "creative": "mc"}}, "alex")
        N.save({"names": {"survival": "mc", "bedrock": "mc"}}, "alex")
        self.assertEqual([r["name"] for r in self.cf.dns.values() if r["type"] == "A"], ["mc.example.org"])

    def test_names_outside_the_domain_are_refused(self):
        with self.assertRaisesRegex(T.TunnelError, "must be in example.org"):
            N.save({"names": {"survival": "survival.example.net"}}, "alex")
        with self.assertRaisesRegex(N.NamesError, "inside example.org"):
            N.save({"names": {"survival": "example.org"}}, "alex")

    def test_shared_and_private_addresses_are_explained(self):
        self.ip = "100.72.1.9"
        with self.assertRaisesRegex(N.NamesError, "carrier-grade NAT"):
            N.save({"names": {"survival": "survival"}}, "alex")
        self.assertIn("carrier-grade", N.public()["ip_error"])
        with self.assertRaisesRegex(N.NamesError, "double NAT"):
            N.save({"ip_mode": "typed", "ip": "192.168.1.1"}, "alex")

    def test_a_typed_address_wins(self):
        N.save({"names": {"survival": "survival"}, "ip_mode": "typed", "ip": "81.2.69.4"}, "alex")
        self.assertEqual(self.records("A")["survival.example.org"]["content"], "81.2.69.4")
        with self.assertRaisesRegex(N.NamesError, "IPv4"):
            N.save({"ip": "2001:db8::1"}, "alex")

    def test_remove_all_and_forgetting_the_token(self):
        N.save({"names": {"survival": "survival", "creative": "creative"}}, "alex")
        with self.assertRaisesRegex(T.TunnelError, "server names first"):
            T.save_settings({"forget_token": True}, "alex")
        N.remove_all("alex")
        self.assertEqual(sorted(self.records()), ["nas.example.org"])
        T.save_settings({"forget_token": True}, "alex")

    def test_a_server_thats_gone_loses_its_name(self):
        N.save({"names": {"survival": "survival", "creative": "creative"}}, "alex")
        self.servers = self.servers[:1]
        N.save({"names": {"survival": "survival", "creative": "creative"}}, "alex")
        self.assertNotIn("creative.example.org", self.records())

    def test_join_page_shows_the_name(self):
        N.save({"names": {"creative": "creative", "bedrock": "bedrock"}}, "alex")
        cfg = joinpage.defaults("creative")
        a = joinpage.addresses(cfg, {"edition": "Java", "port": "25566"}, public_address="81.2.69.7", key="creative")
        self.assertEqual(a["java"], "creative.example.org")
        b = joinpage.addresses(joinpage.defaults("bedrock"), {"edition": "Bedrock", "port": "19132"}, key="bedrock")
        self.assertEqual(b["bedrock"], {"host": "bedrock.example.org", "port": "19132"})
        typed = dict(cfg, address="mc.example.com")                 # the page's own address still wins
        self.assertEqual(joinpage.addresses(typed, {"edition": "Java", "port": "25565"}, key="creative")["java"], "mc.example.com")
        # without its SRV record a Java server on another port shows name:port
        st = N.load()
        st["records"]["creative.example.org"].pop("srv")
        N._save(st)
        self.assertEqual(joinpage.addresses(cfg, {"edition": "Java", "port": "25566"}, key="creative")["java"],
                         "creative.example.org:25566")

    def test_nodes_refuse(self):
        self.role = "node"
        with self.assertRaisesRegex(T.TunnelError, "cluster node"):
            N.save({"names": {"survival": "survival"}}, "alex")
        self.assertEqual(N.public()["servers"], [])
        self.assertFalse(N.tick())

    def test_public_never_has_the_token(self):
        N.save({"names": {"survival": "survival"}}, "alex")
        self.assertNotIn(API_TOKEN, repr(N.public()))


class HostNames(NamesBase):
    """1.29.1: one name per machine, the servers on it reached with their port."""

    def nodes(self):
        from core import cluster, cluster_client
        self.role = "master"
        self.answers = {"n-home": lambda: {"ip": self.ip, "error": ""}, "n-vps": lambda: {"ip": "81.2.69.50", "error": ""}}
        self.asked = []

        def call_node(node, method, path, **kw):
            self.asked.append((node["id"], method, path))
            a = self.answers[node["id"]]()
            if isinstance(a, Exception):
                raise a
            return a
        for p in (mock.patch.object(cluster, "load_nodes", lambda: [
                      {"id": "n-home", "name": "attic", "url": "https://10.0.0.8:8443"},
                      {"id": "n-vps", "name": "vps", "url": "https://81.2.69.50:8443"}]),
                  mock.patch.object(cluster_client, "call_node", call_node)):
            p.start()
            self.addCleanup(p.stop)
        self.servers += [{"key": "n-home/lobby", "member": "n-home", "member_name": "attic", "name": "lobby", "edition": "Java", "port": "25570"},
                         {"key": "n-vps/hub", "member": "n-vps", "member_name": "vps", "name": "hub", "edition": "Java", "port": "25565"},
                         {"key": "n-vps/pe", "member": "n-vps", "member_name": "vps", "name": "pe", "edition": "Bedrock", "port": "19133"}]

    def test_one_a_record_and_every_server_at_host_and_port(self):
        out = N.save({"hosts": {"local": {"name": "minecraft"}}}, "alex")
        self.assertEqual({h: r["content"] for h, r in self.records("A").items()}, {"minecraft.example.org": "81.2.69.7"})
        self.assertEqual(self.records("SRV"), {})
        rows = {s["key"]: s for s in out["servers"]}
        self.assertEqual(rows["creative"]["players"]["java"], "minecraft.example.org:25566")
        self.assertEqual(rows["survival"]["players"]["java"], "minecraft.example.org")
        self.assertEqual(rows["bedrock"]["players"]["bedrock"], {"host": "minecraft.example.org", "port": "19132"})
        self.assertEqual(out["hosts"][0]["status"], "made")
        a = joinpage.addresses(joinpage.defaults("creative"), {"edition": "Java", "port": "25566"}, public_address="81.2.69.7", key="creative")
        self.assertEqual(a["java"], "minecraft.example.org:25566")

    def test_server_names_are_cnames_to_the_host_name(self):
        N.save({"hosts": {"local": {"name": "minecraft"}}, "names": {"creative": "creative", "bedrock": "be"}}, "alex")
        cn = self.records("CNAME")
        self.assertEqual(cn["creative.example.org"]["content"], "minecraft.example.org")
        self.assertFalse(cn["creative.example.org"]["proxied"])
        self.assertEqual(cn["be.example.org"]["content"], "minecraft.example.org")
        self.assertEqual(self.records("SRV")["_minecraft._tcp.creative.example.org"]["data"]["target"], "minecraft.example.org")
        self.assertEqual(list(self.records("A")), ["minecraft.example.org"])
        self.ip = "81.2.69.20"                                  # only the host's record follows the address
        N.tick()
        self.assertEqual(self.records("A")["minecraft.example.org"]["content"], "81.2.69.20")
        self.assertEqual(self.records("CNAME")["creative.example.org"]["content"], "minecraft.example.org")
        a = joinpage.addresses(joinpage.defaults("creative"), {"edition": "Java", "port": "25566"}, key="creative")
        self.assertEqual(a["java"], "creative.example.org")

    def test_a_proxy_that_routes_java_by_name(self):
        # 1.33.x: HAProxy/mc-router/Velocity on 25565 reads the name players typed: no SRV records
        # (they would send players past the proxy), no port for Java, and a Java server may use its
        # machine's host name. Bedrock keeps its port.
        with self.assertRaisesRegex(N.NamesError, "host name of this panel"):
            N.save({"hosts": {"local": {"name": "minecraft"}}, "names": {"survival": "minecraft"}}, "alex")
        out = N.save({"hosts": {"local": {"name": "minecraft"}}, "java_proxy": True,
                      "names": {"survival": "minecraft", "creative": "creative", "bedrock": "be"}}, "alex")
        self.assertTrue(out["java_proxy"])
        self.assertEqual(self.records("SRV"), {})
        self.assertEqual(list(self.records("A")), ["minecraft.example.org"])     # the host's own record, once
        cn = self.records("CNAME")
        self.assertEqual((cn["be.example.org"]["content"], cn["creative.example.org"]["content"]),
                         ("minecraft.example.org", "minecraft.example.org"))
        self.assertNotIn("minecraft.example.org", cn)
        rows = {s["key"]: s for s in out["servers"]}
        self.assertEqual(rows["creative"]["players"]["java"], "creative.example.org")
        self.assertEqual(rows["survival"]["players"]["java"], "minecraft.example.org")
        self.assertEqual(rows["bedrock"]["players"]["bedrock"], {"host": "be.example.org", "port": "19132"})
        a = joinpage.addresses(joinpage.defaults("creative"), {"edition": "Java", "port": "25566"}, key="creative")
        self.assertEqual(a["java"], "creative.example.org")
        with self.assertRaisesRegex(N.NamesError, "both Java servers"):
            N.save({"names": {"survival": "creative", "creative": "creative"}}, "alex")
        out = N.save({"java_proxy": False, "names": {"creative": "creative"}}, "alex")      # off: SRV again
        self.assertFalse(out["java_proxy"])
        self.assertEqual(list(self.records("SRV")), ["_minecraft._tcp.creative.example.org"])
        with self.assertRaisesRegex(N.NamesError, "host name of this panel"):
            N.save({"names": {"survival": "minecraft"}}, "alex")

    def test_names_from_1_29_0_turn_into_cnames(self):
        N.save({"names": {"survival": "java", "bedrock": "bedrock"}}, "alex")
        self.assertEqual(sorted(self.records("A")), ["bedrock.example.org", "java.example.org"])
        N.save({"hosts": {"local": {"name": "minecraft"}}}, "alex")
        self.assertEqual(list(self.records("A")), ["minecraft.example.org"])
        self.assertEqual(sorted(self.records("CNAME")), ["bedrock.example.org", "java.example.org", "nas.example.org"])
        N.save({"names": {}}, "alex")                            # names dropped: only the host's record stays
        self.assertEqual(sorted(self.records()), ["minecraft.example.org", "nas.example.org"])

    def test_the_admins_own_host_record(self):
        self.cf.dns["r-own"] = {"id": "r-own", "type": "A", "name": "minecraft.example.org", "content": "81.2.69.7", "proxied": False}
        out = N.save({"hosts": {"local": {"name": "minecraft.example.org"}}, "names": {"creative": "creative"}}, "alex")
        self.assertEqual(out["hosts"][0]["status"], "yours")
        self.assertTrue(out["last"]["ok"])
        self.assertEqual(self.records("CNAME")["creative.example.org"]["content"], "minecraft.example.org")
        self.assertEqual(next(s for s in out["servers"] if s["key"] == "bedrock")["players"]["bedrock"]["host"], "minecraft.example.org")
        self.ip = "81.2.69.20"                                   # left alone: it says so
        out = N.check_now("alex")
        self.assertEqual(self.cf.dns["r-own"]["content"], "81.2.69.7")
        self.assertEqual(out["hosts"][0]["status"], "error")
        self.assertIn("your own record", out["hosts"][0]["error"])
        out = N.save({"hosts": {"local": {"name": "minecraft", "take_over": True}}}, "alex")
        self.assertEqual(self.cf.dns["r-own"]["content"], "81.2.69.20")
        self.assertEqual(out["hosts"][0]["status"], "adopted")
        self.ip = "81.2.69.21"
        N.tick()
        self.assertEqual(self.cf.dns["r-own"]["content"], "81.2.69.21")
        N.save({"hosts": {"local": {"name": "minecraft", "take_over": False}}}, "alex")
        self.assertEqual(self.cf.dns["r-own"]["content"], "81.2.69.21")
        self.assertEqual(N.public()["hosts"][0]["status"], "yours")
        N.save({"hosts": {"local": {"name": "minecraft", "take_over": True}}}, "alex")
        N.remove_all("alex")                                     # never deleted: it's theirs
        self.assertIn("r-own", self.cf.dns)
        self.assertEqual(sorted(self.records()), ["minecraft.example.org", "nas.example.org"])
        T.save_settings({"forget_token": True}, "alex")

    def test_host_names_are_checked(self):
        with self.assertRaisesRegex(N.NamesError, "host name of this panel"):
            N.save({"hosts": {"local": {"name": "minecraft"}}, "names": {"survival": "minecraft"}}, "alex")
        with self.assertRaisesRegex(N.NamesError, "tunnel"):
            N.save({"hosts": {"local": {"name": "play"}}}, "alex")
        out = N.save({"hosts": {"local": {"name": "example.org"}}}, "alex")    # the domain itself may be the host name
        self.assertIn("example.org", self.records("A"))
        self.assertEqual(out["hosts"][0]["label"], "example.org")

    def test_nodes_find_out_whether_they_share_the_address(self):
        from core import cluster_client
        self.nodes()
        out = N.save({"hosts": {"local": {"name": "minecraft"}}}, "alex")
        self.assertEqual({a[0] for a in self.asked}, {"n-home", "n-vps"})
        self.assertTrue(all(a[2] == "/api/cluster/public-ip?cloudflare=1" for a in self.asked))
        rows = {h["member"]: h for h in out["hosts"]}
        self.assertFalse(rows["n-home"]["own_address"])                 # same router: nothing to set
        self.assertEqual(rows["n-home"]["found_ip"], "81.2.69.7")
        self.assertTrue(rows["n-vps"]["own_address"])                   # another address: shown, needs a name
        self.assertEqual((rows["n-vps"]["status"], rows["n-vps"]["address"]), ("needs_name", "81.2.69.50"))
        self.assertIn("81.2.69.50", rows["n-vps"]["error"])
        self.assertFalse(out["last"]["ok"])
        srv = {s["key"]: s for s in out["servers"]}
        self.assertEqual(srv["n-home/lobby"]["players"]["java"], "minecraft.example.org:25570")
        self.assertEqual(srv["n-vps/hub"]["players"]["java"], "81.2.69.50")   # its own address, never the master's
        self.assertEqual(N.join_address("n-vps/pe", {"edition": "Bedrock", "port": "19133"})["bedrock"],
                         {"host": "81.2.69.50", "port": "19133"})
        out = N.save({"hosts": {"n-vps": {"mode": "auto", "name": "vps1"}}, "names": {"n-vps/hub": "hub"}}, "alex")
        self.assertEqual({h: r["content"] for h, r in self.records("A").items()},
                         {"minecraft.example.org": "81.2.69.7", "vps1.example.org": "81.2.69.50"})
        self.assertEqual(self.records("CNAME")["hub.example.org"]["content"], "vps1.example.org")
        srv = {s["key"]: s for s in out["servers"]}
        self.assertEqual(srv["n-vps/pe"]["players"]["bedrock"], {"host": "vps1.example.org", "port": "19133"})
        self.assertEqual(srv["n-vps/hub"]["players"]["java"], "hub.example.org")
        self.assertTrue(out["last"]["ok"])
        self.ip = "81.2.69.30"                                  # home address changes: the attic node still shares it
        self.answers["n-vps"] = lambda: {"ip": "81.2.69.61", "error": ""}
        N.tick()
        self.assertEqual({h: r["content"] for h, r in self.records("A").items()},
                         {"minecraft.example.org": "81.2.69.30", "vps1.example.org": "81.2.69.61"})
        self.assertTrue(any("vps's public address changed" in m for m in self.log))
        self.answers["n-vps"] = lambda: cluster_client.NodeError("unreachable", "timed out")   # last address kept
        out = N.check_now("alex")
        self.assertEqual(self.records("A")["vps1.example.org"]["content"], "81.2.69.61")
        self.assertIn("Couldn't ask vps", next(h for h in out["hosts"] if h["member"] == "n-vps")["error"])
        self.answers["n-vps"] = lambda: cluster_client.NodeError("error", "Not Found", 404)
        self.assertIn("updated to 1.29.1", N.ask_node_ip({"id": "n-vps", "name": "vps"})[1])
        self.answers["n-vps"] = lambda: {"ip": "", "error": "carrier-grade NAT"}
        self.assertEqual(N.ask_node_ip({"id": "n-vps", "name": "vps"}), ("", "carrier-grade NAT"))
        self.answers["n-vps"] = lambda: {"ip": "10.0.0.5"}
        self.assertIn("private", N.ask_node_ip({"id": "n-vps", "name": "vps"})[1])

    def test_a_node_can_be_set_by_hand(self):
        self.nodes()
        with self.assertRaisesRegex(N.NamesError, "public address"):
            N.save({"hosts": {"n-vps": {"mode": "own", "name": "vps1"}}}, "alex")
        with self.assertRaisesRegex(N.NamesError, "same host name"):
            N.save({"hosts": {"local": {"name": "minecraft"}, "n-vps": {"mode": "own", "name": "minecraft", "ip": "81.2.69.50"}}}, "alex")
        self.asked.clear()
        out = N.save({"hosts": {"local": {"name": "minecraft"}, "n-home": {"mode": "same"},
                                "n-vps": {"mode": "own", "name": "vps1", "ip": "81.2.69.55"}}}, "alex")
        self.assertEqual(self.asked, [])                        # neither is asked
        self.assertEqual(self.records("A")["vps1.example.org"]["content"], "81.2.69.55")
        rows = {s["key"]: s for s in out["servers"]}
        self.assertEqual(rows["n-home/lobby"]["players"]["java"], "minecraft.example.org:25570")
        with self.assertRaisesRegex(N.NamesError, "two different machines"):
            N.save({"names": {"n-vps/hub": "mix", "bedrock": "mix"}}, "alex")
        with self.assertRaisesRegex(N.NamesError, "host name of vps"):
            N.save({"names": {"n-home/lobby": "vps1"}}, "alex")

    def test_a_node_on_another_network_is_named_before_it_joins(self):
        from core import cluster
        self.nodes()
        joins = [{"id": "j1"}, {"id": "j2"}]
        p = mock.patch.object(cluster, "list_joins", lambda: list(joins))
        p.start()
        self.addCleanup(p.stop)
        N.save({"hosts": {"local": {"name": "minecraft"}}}, "alex")
        out = N.prepare_node("j1", "vps1", "81.2.69.50", 2**40, "alex")
        self.assertEqual(out, {"name": "vps1.example.org", "ip": "81.2.69.50", "status": "made"})
        self.assertEqual(self.records("A")["vps1.example.org"]["content"], "81.2.69.50")
        with self.assertRaisesRegex(N.NamesError, "hasn't joined yet"):
            N.prepare_node("j2", "vps1", "81.2.69.51", 2**40, "alex")
        with self.assertRaisesRegex(N.NamesError, "host name of this panel"):
            N.prepare_node("j2", "minecraft", "81.2.69.51", 2**40, "alex")
        with self.assertRaisesRegex(N.NamesError, "Tunnel"):
            N.prepare_node("j2", "play", "81.2.69.51", 2**40, "alex")
        with self.assertRaisesRegex(N.NamesError, "private"):
            N.prepare_node("j2", "vps2", "10.0.0.9", 2**40, "alex")
        N.tick()                                                   # kept while the code waits
        self.assertIn("vps1.example.org", self.records("A"))
        self.assertEqual(N.node_joined("j1", "n-vps"), "vps1.example.org")
        self.assertIsNone(N.node_joined("j1", "n-vps"))
        N.tick()                                                   # now the node's host name
        self.assertEqual(self.records("A")["vps1.example.org"]["content"], "81.2.69.50")
        row = next(h for h in N.public()["hosts"] if h["member"] == "n-vps")
        self.assertEqual((row["name"], row["status"], row["own_address"]), ("vps1.example.org", "made", True))
        N.prepare_node("j2", "vps2", "81.2.69.52", 2**40, "alex")    # cancelled: its name goes
        joins.clear()
        N.drop_pending("j2")
        self.assertNotIn("vps2.example.org", self.records("A"))
        N.prepare_node("j3", "vps3", "81.2.69.53", 1, "alex")         # expired: goes at the next check
        N.tick()
        self.assertNotIn("vps3.example.org", self.records("A"))
        self.assertIn("vps1.example.org", self.records("A"))

    def test_this_machine_answers_its_address(self):
        from core import cluster
        self.assertTrue(any(m == "GET" and r == r"/api/cluster/public-ip" for m, r in cluster.NODE_ROUTES))

    def test_port_forwarding_name_is_suggested(self):
        from core import portforward
        with mock.patch.object(portforward, "load", lambda: {"public_address": "minecraft.example.org"}):
            self.assertEqual(N.public()["hosts"][0]["suggest"], "minecraft.example.org")
        with mock.patch.object(portforward, "load", lambda: {"public_address": "mc.example.net"}):
            self.assertEqual(N.public()["hosts"][0]["suggest"], "")


class Trace(unittest.TestCase):
    def test_reads_the_ip_line(self):
        body = b"fl=1\nh=1.1.1.1\nip=203.0.113.9\nts=1\n"

        class R:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n): return body
        with mock.patch("urllib.request.urlopen", lambda req, timeout=8: R()):
            self.assertEqual(N._trace(), "203.0.113.9")


if __name__ == "__main__":
    unittest.main()
