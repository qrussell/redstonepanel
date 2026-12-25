"""1.42: Bedrock servers in Docker or Podman containers (core/containers.py, docs/design/docker.md).

Runs on the fake platform: no Docker, Podman or Bedrock is needed. packaging/test/ checks the
real thing.
"""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from core import containers as C
from core import deployopts, notify, platform, transfer
from core.platform import fake
from core.platform.linux import console as linux_console

TMP = tempfile.gettempdir()
SERVER = "minecraft-bedrock"
FOLDER = "/opt/minecraft-bedrock"


class Base(unittest.TestCase):
    def setUp(self):
        platform.use("fake")
        self.addCleanup(platform.use)
        fake.reset()
        self.dir = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.logs = []
        C._info_cache.update(at=0, value=None)
        for p in (mock.patch.object(C, "DIR", os.path.join(self.dir, "containers")),
                  mock.patch.object(C, "_log", self.logs.append),
                  mock.patch.object(C, "supported_machine", lambda: True)):
            p.start()
            self.addCleanup(p.stop)

    def docker(self):
        fake.state.runtimes["docker"] = {"installed": True, "running": True, "snap": False, "version": "29.1.3"}
        C._info_cache.update(at=0, value=None)

    def unit(self, runtime):
        return C.unit_text(runtime, SERVER, FOLDER, C.bedrock_major(), None, None, [], None, 999, 999,
                           edition="bedrock")


@unittest.skipIf(os.name == "nt", "container servers are Linux only")
class Units(Base):
    def test_docker_unit_runs_bedrock_under_screen(self):
        text = self.unit("docker")
        start = next(l for l in text.splitlines() if l.startswith("ExecStart="))
        self.assertEqual(start, f"ExecStart=/usr/bin/screen -c {FOLDER}/screenrc -L -Logfile {FOLDER}/server.log "
                                f"-DmS {SERVER} /usr/bin/docker start -ai {SERVER}")
        create = next(l for l in text.splitlines() if " create " in l)
        for want in (" -i ", "-e LD_LIBRARY_PATH=.", "--user 999:999", "--cap-drop ALL", "--read-only",
                     f"{FOLDER}:/data", "--cgroup-parent rp_minecraft_2dbedrock.slice"):
            self.assertIn(want, create)
        self.assertTrue(create.endswith(" ./bedrock_server"))
        self.assertNotIn("java", create.split("@")[-1])       # no Java command, only the image
        self.assertIn(f"WorkingDirectory={FOLDER}", text)

    def test_stop_types_stop_and_waits_before_the_runtime_stops_it(self):
        for runtime in ("docker", "podman"):
            stops = [l for l in self.unit(runtime).splitlines() if l.startswith("ExecStop=")]
            self.assertEqual(stops[0], f'ExecStop=-/usr/bin/screen -S {SERVER} -p 0 -X stuff "stop\\r"')
            self.assertEqual(stops[1], f"ExecStop=-/usr/bin/timeout 75 /usr/bin/{runtime} wait {SERVER}")
            # --rm: Podman's container is gone once Bedrock quits, which mustn't fail the stop
            ignore = "--ignore " if runtime == "podman" else ""
            self.assertEqual(stops[2], f"ExecStop=/usr/bin/{runtime} stop {ignore}-t 90 {SERVER}")
            self.assertIn("TimeoutStopSec=255", self.unit(runtime))

    def test_podman_unit_is_simple_under_screen(self):
        text = self.unit("podman")
        self.assertIn("Type=simple", text)
        self.assertNotIn("NotifyAccess", text)
        self.assertNotIn("--sdnotify", text)
        self.assertIn("Delegate=yes", text)
        self.assertIn("--log-driver none", text)              # passthrough refuses screen's terminal
        start = next(l for l in text.splitlines() if l.startswith("ExecStart="))
        self.assertIn(f"-DmS {SERVER} /usr/bin/podman run --rm --replace --name {SERVER}", start)
        self.assertTrue(start.endswith(" ./bedrock_server"))

    def test_java_units_unchanged(self):
        text = C.unit_text("podman", "minecraft-java", "/opt/minecraft-java", 21, "1G", "2G", [],
                           "-jar server.jar", 999, 999)
        self.assertIn("Type=notify", text)
        self.assertIn("--sdnotify conmon", text)
        self.assertNotIn("screen", text)
        self.assertNotIn(" -i ", text)

    def test_the_panel_still_knows_it_is_bedrock(self):
        # The stop hook, crash records and updates look for bedrock_server and the folder in the unit
        with mock.patch.object(notify, "_unit_text", lambda s: self.unit("docker")):
            self.assertEqual(notify.bedrock_dir(SERVER), FOLDER)

    def test_unknown_edition_refused(self):
        with self.assertRaises(C.ContainerError):
            C.unit_text("docker", SERVER, FOLDER, 21, None, None, [], None, 999, 999, edition="pocket")


@unittest.skipIf(os.name == "nt", "container servers are Linux only")
class Records(Base):
    def test_launch_says_bedrock_without_java(self):
        from core import manager as M
        C.write_record(SERVER, "docker", "bedrock", 25)
        run = M.launch(SERVER)
        self.assertEqual((run["edition"], run["runtime"], run["java_major"]), ("bedrock", "docker", None))

    def test_write_unit_makes_a_container_unit_and_record(self):
        from core import manager as M
        folder = os.path.join(self.dir, SERVER)
        os.makedirs(folder)
        units = os.path.join(self.dir, "units")
        os.makedirs(units)
        with mock.patch.object(M, "_unit_path", lambda s: os.path.join(units, s + ".service")), \
                mock.patch.object(C, "game_ids", lambda: (999, 999)), \
                mock.patch("core.takeover.refuse", lambda *a: None):
            M._write_unit(SERVER, folder, "bedrock", run_as="docker")
            with open(os.path.join(units, SERVER + ".service")) as f:
                text = f.read()
            self.assertIn("start -ai " + SERVER, text)
            self.assertTrue(os.path.exists(os.path.join(folder, "screenrc")))
            rec = C.record(SERVER)
            self.assertEqual((rec["runtime"], rec["edition"]), ("docker", "bedrock"))
            # back to a service: the record goes, the unit runs screen as the minecraft account
            M._write_unit(SERVER, folder, "bedrock", run_as="service")
            with open(os.path.join(units, SERVER + ".service")) as f:
                text = f.read()
            self.assertIn("User=minecraft", text)
            self.assertIsNone(C.record(SERVER))

    def test_image_is_the_newest(self):
        self.assertEqual(C.bedrock_major(), max(C.images()))


@unittest.skipIf(os.name == "nt", "screen is Linux only")
class Console(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.dir, True)
        p = mock.patch.object(linux_console, "SESSIONS", self.dir)
        p.start()
        self.addCleanup(p.stop)

    def sent(self, server):
        got = []
        linux_console.send(server, "list", run=lambda cmd, **kw: got.append(cmd), find=False)
        return got[0]

    def test_a_service_server_is_typed_into_as_minecraft(self):
        self.assertEqual(self.sent(SERVER)[:3], ["sudo", "-u", "minecraft"])

    def test_a_container_server_is_typed_into_as_root(self):
        os.makedirs(os.path.join(self.dir, "S-root"))
        open(os.path.join(self.dir, "S-root", f"4242.{SERVER}"), "w").close()
        self.assertEqual(self.sent(SERVER), ["screen", "-S", SERVER, "-p", "0", "-X", "stuff", "list\r"])
        # another server with a longer name isn't mistaken for it
        self.assertEqual(self.sent("minecraft-bedrock-2")[0], "sudo")
        self.assertEqual(self.sent("bedrock")[0], "sudo")


class RunAsSwitch(Base):
    def switch(self, to, running=True, console_ok=True):
        from core import manager as M
        written, chowned = {}, []
        fake.state.servers[SERVER] = {"state": "active" if running else "inactive", "enabled": True}
        # A Linux panel's switch (screen holds the console); Windows' is tests/test_windows_bedrock_docker.py
        patches = [mock.patch.object(M.paths, "WINDOWS", False),
                   mock.patch.object(M, "_check_server", lambda s: None),
                   mock.patch.object(M, "launch", lambda s: {"edition": "bedrock",
                                                              "runtime": C.runtime_of(s) or "service"}),
                   mock.patch.object(M, "get_server_dir", lambda s: FOLDER),
                   mock.patch.object(M, "java_for_folder", lambda d: self.fail("Bedrock needs no Java")),
                   mock.patch.object(M, "_write_unit", lambda *a, **k: written.update(args=a, kw=k)),
                   mock.patch.object(M, "write_log", self.logs.append),
                   mock.patch.object(M, "require_console",
                                     (lambda: None) if console_ok else (lambda: M.require_tools("no-such-screen"))),
                   mock.patch.object(M.system, "give_to_game_account", chowned.append),
                   mock.patch.object(M.bootstart, "apply", lambda s: None),
                   mock.patch("core.perf.on_server_removed", lambda *a, **k: None),
                   mock.patch("core.perf.on_server_restored", lambda *a, **k: None),
                   mock.patch("core.transfer.is_moving", lambda s: False)]
        for p in patches:
            p.start()
        try:
            return M.set_run_as(SERVER, to), written, chowned
        finally:
            for p in patches:
                p.stop()

    def test_to_docker_pulls_the_image_first(self):
        self.docker()
        out, written, _ = self.switch("docker")
        self.assertEqual(out, {"run_as": "docker", "java": None})
        self.assertEqual(written["args"][2], "bedrock")
        self.assertEqual(written["kw"]["run_as"], "docker")
        self.assertNotIn("java", written["kw"])
        names = [c[0] for c in fake.calls]
        self.assertLess(names.index("containers.pull"), max(i for i, n in enumerate(names) if "stop" in n))

    def test_needs_screen(self):
        from core import manager as M
        self.docker()
        with self.assertRaises(M.DependencyError):
            self.switch("docker", console_ok=False)
        self.assertFalse(any("stop" in c[0] for c in fake.calls))

    def test_back_to_service_gives_the_folder_back(self):
        self.docker()
        C.write_record(SERVER, "docker", "bedrock", 21)
        out, written, chowned = self.switch("service", running=False)
        self.assertEqual(out, {"run_as": "service", "java": None})
        self.assertEqual(chowned, [FOLDER])                  # screen's server.log was root's


class Moves(Base):
    def test_a_moved_bedrock_container_stays_one(self):
        from core import manager as M
        self.docker()
        with mock.patch.object(M.console, "available", lambda: True), \
                mock.patch.object(transfer.manager, "write_log", self.logs.append):
            got = transfer._container_here({"edition": "bedrock", "run_as": "docker", "name": SERVER}, "/x", "a")
        self.assertEqual(got, ("docker", None))
        self.assertIn("containers.pull", [c[0] for c in fake.calls])

    def test_without_screen_it_becomes_a_service(self):
        from core import manager as M
        self.docker()
        with mock.patch.object(M.console, "available", lambda: False), \
                mock.patch.object(transfer.manager, "write_log", self.logs.append):
            got = transfer._container_here({"edition": "bedrock", "run_as": "docker", "name": SERVER}, "/x", "a")
        self.assertEqual(got, (None, None))


class Options(unittest.TestCase):
    def test_bedrock_may_run_in_a_container(self):
        self.assertEqual(deployopts.validate({"run_as": "docker"}, "bedrock")["run_as"], "docker")

    def test_panel_image_still_refuses_bedrock(self):
        with mock.patch.object(C, "image_only", lambda: True):
            with self.assertRaises(C.ContainerError):
                C.run_as_here("docker", "bedrock")


if __name__ == "__main__":
    unittest.main()
