"""Windows: servers an update left unable to open their own server.jar get their files back,
once after upgrading and with `redstonepanel repair-files` (core/manager.py).
Run: python -m unittest discover -s tests"""
import os
import sys
import tempfile
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-rights-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import manager as M  # noqa: E402


class RepairServerRights(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(dir=TMP)
        self.folders = {n: os.path.join(self.root, n) for n in ("minecraft-java", "minecraft-bedrock")}
        for d in self.folders.values():
            os.makedirs(d)
        self.adopted, self.result = [], {}
        for target, name, value in (
                (M.paths, "WINDOWS", True),
                (M.services, "unit_files", lambda prefix="minecraft": [f"{n}.service" for n in self.folders]),
                (M, "_check_server", lambda n: None),
                (M, "get_server_dir", lambda n: self.folders.get(n, os.path.join(self.root, n))),
                (M.system, "adopt_folder", lambda d: self.adopted.append(d) or self.result.get(d, 0)),
                (M, "RIGHTS_REPAIRED_FILE", os.path.join(self.root, "server-rights-repaired"))):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def test_every_server_gets_its_folder_back(self):
        fixed, failed = M.repair_server_rights()
        self.assertEqual(sorted(fixed), ["minecraft-bedrock", "minecraft-java"])
        self.assertEqual(failed, [])
        self.assertEqual(sorted(self.adopted), sorted(self.folders.values()))

    def test_one_server(self):
        self.assertEqual(M.repair_server_rights(["minecraft-java"]), (["minecraft-java"], []))
        self.assertEqual(self.adopted, [self.folders["minecraft-java"]])

    def test_nothing_to_do_on_linux(self):
        with mock.patch.object(M.paths, "WINDOWS", False):
            self.assertEqual(M.repair_server_rights(), ([], []))
            self.assertIsNone(M.repair_server_rights_once())
        self.assertEqual(self.adopted, [])

    def test_once_after_upgrading(self):
        M.repair_server_rights_once().join(5)
        self.assertEqual(len(self.adopted), 2)
        self.assertTrue(os.path.exists(M.RIGHTS_REPAIRED_FILE))
        self.assertIsNone(M.repair_server_rights_once())           # not again at the next start

    def test_tried_again_when_a_server_failed(self):
        self.result[self.folders["minecraft-java"]] = 5
        M.repair_server_rights_once().join(5)
        self.assertFalse(os.path.exists(M.RIGHTS_REPAIRED_FILE))


if __name__ == "__main__":
    unittest.main()
