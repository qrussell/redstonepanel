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


class Names(Base):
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
