"""1.38.2: Activity, the weekly restore check and `redstonepanel doctor`.
Run: python -m unittest discover -s tests"""
import gzip
import io
import os
import sys
import tarfile
import tempfile
import time
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-trust-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import activity, backups, doctor, restoretest  # noqa: E402


def make_archive(path, files):
    with tarfile.open(path, "w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))


class ActivityTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(dir=TMP)
        self.patch = mock.patch.object(activity, "FILE", os.path.join(self.dir, "activity.jsonl"))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def test_records_who_what_and_filters(self):
        alice, bob = {"username": "alice", "source": "panel"}, {"username": "bob", "source": "token"}
        activity.record(alice, "POST", "/api/servers/{server_name}/backups", "minecraft", 200, "10.0.0.2", now=100)
        activity.record(bob, "DELETE", "/api/servers/{server_name}", "minecraft2", 403, "10.0.0.3", now=200)
        activity.record(alice, "POST", "/api/auth/me", None, 200, now=300)           # skipped
        got = activity.entries()
        self.assertEqual([e["user"] for e in got], ["bob", "alice"], "newest first")
        self.assertEqual(got[0]["what"], "delete servers")
        self.assertEqual([e["user"] for e in activity.entries(user="alice")], ["alice"])
        self.assertEqual([e["server"] for e in activity.entries(server="minecraft2")], ["minecraft2"])
        self.assertEqual([e["user"] for e in activity.entries(failed=True)], ["bob"])
        self.assertEqual([e["user"] for e in activity.entries(text="BACKUPS")], ["alice"])
        self.assertEqual([e["user"] for e in activity.entries(before=200)], ["alice"])
        self.assertEqual(activity.names(), {"users": ["alice", "bob"], "servers": ["minecraft", "minecraft2"]})

    def test_rotates_and_never_raises(self):
        with mock.patch.object(activity, "MAX_BYTES", 10):
            for i in range(3):
                activity.record({"username": "a"}, "POST", "/api/x", None, 200, now=i + 1)
        self.assertTrue(os.path.exists(activity.FILE + ".1"))
        with mock.patch.object(activity, "FILE", "/proc/nope/activity.jsonl"):
            activity.record({"username": "a"}, "POST", "/api/x", None, 200)      # no exception


class RestoreCheckTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(dir=TMP)

    def archive(self, files):
        p = os.path.join(self.dir, "b.tar.gz")
        make_archive(p, files)
        return p

    def test_java_backup_that_restores(self):
        p = self.archive({"server.properties": b"level-name=world\n", "world/level.dat": gzip.compress(b"nbt"),
                          "world/region/r.0.0.mca": b"x" * 5000})
        self.assertEqual(restoretest.check_archive(p, "java"), ["world"])

    def test_missing_world_level_dat_and_cut_short_files_fail(self):
        p = self.archive({"server.properties": b"level-name=world\n", "other/x": b"1"})
        with self.assertRaisesRegex(backups.BackupError, "no world folder"):
            restoretest.check_archive(p, "java")
        p = self.archive({"server.properties": b"level-name=world\n", "world/region/r": b"1"})
        with self.assertRaisesRegex(backups.BackupError, "no level.dat"):
            restoretest.check_archive(p, "java")
        p = self.archive({"server.properties": b"level-name=world\n", "world/level.dat": b"not gzip"})
        with self.assertRaisesRegex(backups.BackupError, "can't be read"):
            restoretest.check_archive(p, "java")
        good = self.archive({"server.properties": b"level-name=world\n", "world/level.dat": gzip.compress(b"n"),
                             "world/big": os.urandom(200000)})
        with open(good, "rb") as f:
            data = f.read()
        with open(good, "wb") as f:
            f.write(data[:len(data) // 2])
        with self.assertRaisesRegex(backups.BackupError, "damaged"):
            restoretest.check_archive(good, "java")

    def test_bedrock_backup(self):
        p = self.archive({"server.properties": b"level-name=Bedrock level\n", "worlds/Bedrock level/level.dat": b"\x01" * 20,
                          "worlds/Bedrock level/db/000001.ldb": b"x"})
        self.assertEqual(restoretest.check_archive(p, "bedrock"), ["worlds/Bedrock level"])

    def test_failure_is_a_needs_attention_item_and_sweep_is_weekly(self):
        with mock.patch.object(restoretest, "FILE", os.path.join(self.dir, "rt.json")):
            restoretest._save({"minecraft": {"t": 1, "file": "a.tar.gz", "ok": False, "error": "It is damaged.", "worlds": []},
                               "minecraft2": {"t": 1, "file": "b.tar.gz", "ok": True, "error": "", "worlds": ["world"]}})
            items = restoretest.attention()
            self.assertEqual([(i["server"], i["level"]) for i in items], [("minecraft", "error")])
            self.assertIn("would not restore", items[0]["text"])
            calls = []
            listing = [{"name": "minecraft2"}, {"name": "minecraft"}]
            with mock.patch.object(restoretest.manager, "list_servers", lambda: listing), \
                    mock.patch.object(restoretest.backups, "list_backups",
                                      lambda s: [{"file": "b.tar.gz" if s == "minecraft2" else "a.tar.gz"}]), \
                    mock.patch.object(restoretest, "test_server", lambda s, now=None: calls.append(s)):
                restoretest.sweep(now=43200)                # tested hours ago: nothing to do
                self.assertEqual(calls, [])
                restoretest.sweep(now=10 * 86400)           # over a week: both
                self.assertEqual(sorted(calls), ["minecraft", "minecraft2"])


class DoctorTests(unittest.TestCase):
    def test_report_has_the_facts_and_no_secrets(self):
        rep = {"host": {"version": "1.38.2", "os": "Ubuntu", "hostname": "box", "uptime": "172800", "update": None},
               "cpu": {"cores": 4, "load": 0.5}, "memory": {"percent": 40, "total": 8 * 1024 ** 3},
               "disks": [{"mount": "/", "free": 10 * 1024 ** 3, "total": 50 * 1024 ** 3, "percent": 80, "holds": ["Game servers"]}],
               "services": {"panel": {"state": "active"}, "https": {"mode": "self_signed"}, "cluster": {"role": "standalone"}},
               "servers": [{"name": "minecraft", "status": "online", "edition": "Java", "version": "1.21", "port": 25565}],
               "attention": [{"level": "warn", "text": "Disk is 80% full", "server": None, "where": "disk"}]}
        with mock.patch.object(doctor.restoretest, "last", lambda s: {"t": time.time(), "ok": False, "error": "damaged"}):
            text = "\n".join(doctor.render(rep))
        for want in ("1.38.2", "minecraft: online", "WOULD NOT RESTORE: damaged", "[warn] Disk is 80% full", "Game servers"):
            self.assertIn(want, text)


if __name__ == "__main__":
    unittest.main()
