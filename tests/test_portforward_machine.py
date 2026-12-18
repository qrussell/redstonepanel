"""1.41.2: this machine's and the router's addresses typed in (a panel in Docker on a Mac or a NAS)."""
import os
import tempfile
import unittest
from unittest import mock

from core import manager, portforward as P


class MachineAddress(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        for p in (mock.patch.object(manager, "DATA_DIR", self.d), mock.patch.object(manager, "write_log")):
            p.start()
            self.addCleanup(p.stop)

    def test_typed_addresses_win(self):
        with mock.patch.object(P.system, "default_gateway", return_value=None):
            self.assertIsNone(P.default_gateway())
            P.save_machine("10.0.0.214", "10.0.0.1", "admin")
            self.assertEqual(P.default_gateway(), "10.0.0.1")
            self.assertEqual(P.primary_ip(), "10.0.0.214")
            self.assertEqual(P.primary_ip("10.0.0.1"), "10.0.0.214")
            with mock.patch("core.tls.identity", return_value={"ips": ["192.168.65.3", "127.0.0.1"]}):
                self.assertEqual(P.lan_ips(), ["10.0.0.214", "192.168.65.3"])

    def test_public_address_and_machine_kept_apart(self):
        P.save_machine("10.0.0.214", "", "admin")
        P.save("play.example.com", "admin")
        cfg = P.load()
        self.assertEqual((cfg["public_address"], cfg["machine_ip"], cfg["router_ip"]), ("play.example.com", "10.0.0.214", ""))
        P.save_machine("", "", "admin")
        self.assertEqual(P.load()["public_address"], "play.example.com")
        self.assertEqual(P.load()["machine_ip"], "")

    def test_only_home_network_addresses(self):
        for bad in ("8.8.8.8", "127.0.0.1", "example.com", "10.0.0.300"):
            with self.assertRaises(P.ForwardError):
                P.save_machine(bad, "", "admin")
        self.assertFalse(os.path.exists(os.path.join(self.d, P.DATA_FILE)))


if __name__ == "__main__":
    unittest.main()
