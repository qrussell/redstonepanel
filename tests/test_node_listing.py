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


if __name__ == "__main__":
    unittest.main()
