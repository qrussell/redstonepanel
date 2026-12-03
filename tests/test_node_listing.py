"""1.34.2: a node's server list survives one miss, is given time, and misses are logged;
listing a server's mod ports looks its folder up once."""
import os
import sys
import tempfile
import unittest
from unittest import mock

_TMP = tempfile.mkdtemp(prefix="rp-test-nodelist-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(_TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(_TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import cluster_client as CC  # noqa: E402
from core import manager, modports  # noqa: E402

NODE = {"id": "n1", "name": "batman", "url": "https://10.0.0.193:8443"}


class NodeListing(unittest.TestCase):
    def setUp(self):
        CC.forget_cached()
        self.logs = []
        p = mock.patch.object(CC, "_log", self.logs.append)
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch.object(CC.cluster, "node_verify", lambda n: "ok")
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch.object(CC.cluster, "update_node", lambda *a, **k: {})
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch.object(CC, "_hello_fields", lambda n: {})
        p.start()
        self.addCleanup(p.stop)

    def test_list_call_gets_the_long_timeout(self):
        with mock.patch.object(CC, "call_node", return_value=[]) as c:
            CC._node_servers(NODE, fresh=True)
        self.assertEqual(c.call_args.kwargs["timeout"], CC.LIST_TIMEOUT)
        self.assertGreaterEqual(CC.LIST_TIMEOUT, 15)

    def test_one_miss_keeps_the_last_answer_two_misses_do_not(self):
        miss = CC.NodeError("unreachable", "timed out")
        with mock.patch.object(CC, "call_node", return_value=[{"name": "a"}]):
            self.assertEqual(CC._node_servers(NODE, fresh=True)["state"], "ok")
        with mock.patch.object(CC, "call_node", side_effect=miss):
            r = CC._node_servers(NODE, fresh=True)
            self.assertEqual((r["state"], r["servers"], r.get("stale")), ("ok", [{"name": "a"}], True))
            r = CC._node_servers(NODE, fresh=True)
            self.assertEqual(r["state"], "unreachable")
            self.assertIn("timed out", r["error"])
        self.assertTrue(any("marked unreachable" in m and "timed out" in m for m in self.logs))
        self.assertTrue(any("last answer" in m for m in self.logs))

    def test_recovery_resets_and_is_logged(self):
        miss = CC.NodeError("unreachable", "timed out")
        with mock.patch.object(CC, "call_node", return_value=[]):
            CC._node_servers(NODE, fresh=True)
        with mock.patch.object(CC, "call_node", side_effect=miss):
            CC._node_servers(NODE, fresh=True)
        with mock.patch.object(CC, "call_node", return_value=[]):
            self.assertEqual(CC._node_servers(NODE, fresh=True)["state"], "ok")
        self.assertTrue(any("again" in m for m in self.logs))
        with mock.patch.object(CC, "call_node", side_effect=miss):
            self.assertTrue(CC._node_servers(NODE, fresh=True).get("stale"))

    def test_never_seen_node_is_unreachable_at_once_and_logged(self):
        with mock.patch.object(CC, "call_node", side_effect=CC.NodeError("unreachable", "refused")):
            self.assertEqual(CC._node_servers(NODE, fresh=True)["state"], "unreachable")
        self.assertTrue(any("refused" in m for m in self.logs))

    def test_other_errors_are_not_held(self):
        with mock.patch.object(CC, "call_node", return_value=[]):
            CC._node_servers(NODE, fresh=True)
        with mock.patch.object(CC, "call_node", side_effect=CC.NodeError("cert_error", "bad")):
            self.assertEqual(CC._node_servers(NODE, fresh=True)["state"], "cert_error")


class FolderLookup(unittest.TestCase):
    def test_server_ports_asks_for_the_folder_once(self):
        calls = []

        def wd(name):
            calls.append(name)
            return _TMP
        with mock.patch.object(manager.services, "working_dir", wd), \
                mock.patch.object(manager, "_check_server", lambda s: None), \
                mock.patch.object(modports, "_read", wraps=modports._read) as rd:
            modports.server_ports("s1")
        self.assertGreater(rd.call_count, 5)
        self.assertEqual(len(calls), 1)

    def test_pinning_ends_with_the_block(self):
        n = []
        with mock.patch.object(manager.services, "working_dir", lambda s: n.append(s) or "/x"):
            with manager.pinned_dirs():
                manager.get_server_dir("a"); manager.get_server_dir("a")
            manager.get_server_dir("a")
        self.assertEqual(len(n), 2)



class AdaptiveWait(unittest.TestCase):
    def setUp(self):
        CC.forget_cached()

    def test_default_is_fifteen_seconds(self):
        self.assertEqual(CC.list_timeout("n9"), 15)

    def test_slow_answers_lengthen_the_wait_up_to_a_cap(self):
        CC._durations["n9"] = [2.0, 9.0, 3.0]
        self.assertEqual(CC.list_timeout("n9"), 27.0)
        CC._durations["n9"] = [40.0]
        self.assertEqual(CC.list_timeout("n9"), CC.LIST_TIMEOUT_MAX)

    def test_listing_records_how_long_it_took(self):
        node = dict(NODE, id="n9")
        with mock.patch.object(CC, "call_node", return_value=[]), \
                mock.patch.object(CC.cluster, "node_verify", lambda n: "ok"), \
                mock.patch.object(CC.cluster, "update_node", lambda *a, **k: {}), \
                mock.patch.object(CC, "_hello_fields", lambda n: {}):
            CC._node_servers(node, fresh=True)
        self.assertEqual(len(CC._durations["n9"]), 1)


class OneCallForManyServers(unittest.TestCase):
    def test_listing_30_servers_asks_systemd_once(self):
        names = [f"s{i}" for i in range(30)]
        shows, singles = [], []

        def show_many(units, props, timeout=10):
            shows.append(len(units))
            return "\n\n".join(f"Id={u}\nActiveState=active\nWorkingDirectory={_TMP}\n"
                               f"ExecStart={{ path=/usr/bin/java ; argv[]=/usr/bin/java -Xmx1G -jar server.jar }}"
                               for u in units) + "\n"
        with mock.patch.object(manager.services, "show_many", show_many), \
                mock.patch.object(manager.services, "unit_files", lambda p: [manager.services.unit(n) for n in names]), \
                mock.patch.object(manager.services, "unit_state", lambda *a, **k: singles.append(a) or "active"), \
                mock.patch.object(manager.services, "exec_start", lambda *a: singles.append(a) or ""), \
                mock.patch.object(manager.services, "working_dir", lambda *a: singles.append(a) or ""), \
                mock.patch.object(manager, "server_version", lambda *a, **k: {"version": "1", "java_required": None}), \
                mock.patch.object(manager, "unit_java_major", lambda e: None), \
                mock.patch.object(manager, "unit_java", lambda e: None), \
                mock.patch.object(manager, "mod_firewall_rules", lambda s: set()), \
                mock.patch.object(manager, "_sleep_fields", lambda s: {}):
            out = manager.list_servers()
        self.assertEqual(len(out), 30)
        self.assertEqual(shows, [30])
        self.assertEqual(singles, [])
        self.assertTrue(all(s["status"] == "online" and s["edition"] == "Java" for s in out))


if __name__ == "__main__":
    unittest.main()
