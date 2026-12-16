"""manager.launch(): the one place that says how a server is started (groundwork for container
servers, docs/design/docker.md).

A container server's unit starts `docker start -a NAME`, so no code may read a server's Java,
heap or edition from ExecStart by itself: it asks launch(), which will answer from the
container record for those servers.
"""
import os
import re
import unittest
from unittest import mock

from core import manager as M

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class LaunchTest(unittest.TestCase):
    def run_of(self, exec_start):
        with mock.patch.object(M, "_unit_exec_start", lambda s: exec_start):
            return M.launch("minecraft-test")

    def test_java_service(self):
        r = self.run_of("/usr/lib/jvm/java-21-openjdk-amd64/bin/java -Xms1G -Xmx4G -jar server.jar nogui")
        self.assertEqual(r["edition"], "java")
        self.assertEqual(r["java"], "/usr/lib/jvm/java-21-openjdk-amd64/bin/java")
        self.assertEqual((r["xms"], r["xmx"]), ("1G", "4G"))
        self.assertEqual(r["runtime"], "service")
        self.assertEqual(M.launch_heap(r), {"xms": "1G", "xmx": "4G"})

    def test_systemctl_show_form(self):
        r = self.run_of("{ path=/usr/bin/java ; argv[]=/usr/bin/java -Xms2G -Xmx2G -jar server.jar nogui ; ignore_errors=no }")
        self.assertEqual((r["edition"], r["java"], r["xmx"]), ("java", "/usr/bin/java", "2G"))

    def test_bedrock(self):
        r = self.run_of("/usr/bin/screen -c /opt/minecraft-bedrock/screenrc -L -Logfile x -DmS minecraft-bedrock ./bedrock_server")
        self.assertEqual(r["edition"], "bedrock")
        self.assertIsNone(r["java"])
        self.assertEqual(M.launch_heap(r), {})

    def test_unknown_and_missing(self):
        self.assertIsNone(self.run_of("/usr/bin/something")["edition"])
        r = self.run_of(None)
        self.assertEqual((r["edition"], r["exec"]), (None, ""))

    def test_heap_values_are_checked(self):
        r = self.run_of("java -Xms1G -Xmx$(rm) -jar server.jar")
        self.assertEqual(M.launch_heap(r), {"xms": "1G"})

    def test_given_command_line_is_used(self):
        with mock.patch.object(M, "_unit_exec_start", side_effect=AssertionError("not asked")):
            self.assertEqual(M.launch("x", "java -Xmx3G -jar server.jar")["xmx"], "3G")


class NobodyElseReadsExecStart(unittest.TestCase):
    """Outside core/manager.py and the platform layer, code asks launch()."""
    PATTERN = re.compile(r"\bunit_java\(|\bunit_heap\(|_unit_exec_start\(|services\.exec_start\(")
    ALLOWED = {os.path.join("core", "manager.py")}

    def test_no_direct_readers(self):
        found = []
        files = ["main.py", "run.py"] + [os.path.join("core", f) for f in os.listdir(os.path.join(ROOT, "core"))
                                         if f.endswith(".py")]
        for rel in files:
            if rel in self.ALLOWED:
                continue
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                for n, line in enumerate(f, 1):
                    if self.PATTERN.search(line):
                        found.append(f"{rel}:{n}: {line.strip()}")
        self.assertEqual(found, [], "ask manager.launch() instead:\n" + "\n".join(found))


if __name__ == "__main__":
    unittest.main()


class ContainerRecordTest(unittest.TestCase):
    """A container server is answered from its record, and never runs as root."""

    def setUp(self):
        import tempfile
        from core import containers
        self.C = containers
        self.dir = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, self.dir)
        p = mock.patch.object(containers, "DIR", self.dir)
        p.start()
        self.addCleanup(p.stop)
        M._RUN_AS.clear()
        self.addCleanup(M._RUN_AS.clear)

    def write(self, server, text):
        with open(os.path.join(self.dir, f"{server}.json"), "w") as f:
            f.write(text)

    def test_no_record_means_service(self):
        self.assertIsNone(self.C.record("minecraft-a"))
        with mock.patch.object(M.services, "run_as", lambda s: "minecraft"):
            self.assertEqual(M.server_run_as("minecraft-a"), "minecraft")

    def test_record_answers_launch(self):
        self.write("minecraft-a", '{"runtime": "docker", "container": "abc123", "edition": "java", '
                                  '"user": "minecraft", "xms": "1G", "xmx": "3G"}')
        with mock.patch.object(M, "_unit_exec_start", side_effect=AssertionError("unit not read")):
            r = M.launch("minecraft-a")
        self.assertEqual((r["edition"], r["runtime"], r["java"]), ("java", "docker", None))
        self.assertEqual(M.launch_heap(r), {"xms": "1G", "xmx": "3G"})
        self.assertTrue(M._is_java("minecraft-a"))

    def test_run_as_never_root_for_a_container_server(self):
        # The container unit has no User= (systemd answers "", which means root)
        with mock.patch.object(M.services, "run_as", lambda s: ""):
            for text in ('{"runtime": "podman", "edition": "java", "user": "minecraft"}',
                         '{"runtime": "docker", "user": "root"}',
                         '{"runtime": "docker", "user": ""}',
                         '{"runtime": "docker", "user": "../x"}',
                         '{"runtime": "docker"}',
                         'not json', '[]'):
                M._RUN_AS.clear()
                self.write("minecraft-b", text)
                self.assertEqual(M.server_run_as("minecraft-b"), "minecraft", text)

    def test_broken_record_is_still_a_container(self):
        self.write("minecraft-c", "{")
        rec = self.C.record("minecraft-c")
        self.assertTrue(rec["broken"])
        self.assertEqual(rec["user"], "minecraft")

    def test_bad_names_have_no_record(self):
        self.assertIsNone(self.C.record("../etc/passwd"))
        self.assertIsNone(self.C.record(""))

    def test_record_values_are_checked(self):
        self.write("minecraft-d", '{"runtime": "lxc", "container": "a b", "edition": "nether", "xmx": "9T"}')
        rec = self.C.record("minecraft-d")
        self.assertEqual((rec["runtime"], rec["container"], rec["edition"]), (None, None, None))
        self.assertNotIn("xmx", rec)
        self.assertTrue(rec["broken"])
