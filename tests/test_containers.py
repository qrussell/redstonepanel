"""1.40: servers in Docker or Podman containers (core/containers.py, docs/design/docker.md).

Runs on the fake platform: no Docker or Podman is needed. packaging/test/ checks the real thing.
"""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from core import containers as C
from core import crashes, deployopts, doctor, mapdraw, platform, transfer
from core.platform import fake, paths

TMP = tempfile.gettempdir()
SERVER = "minecraft-java"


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

    def docker(self, installed=True, running=True, snap=False):
        fake.state.runtimes["docker"] = {"installed": installed, "running": running, "snap": snap,
                                         "version": "29.1.3"}
        C._info_cache.update(at=0, value=None)


class Images(unittest.TestCase):
    def test_pins_file_parses(self):
        found = C.images()
        for major in (8, 11, 17, 21, 25):
            self.assertIn(major, found)
            self.assertRegex(found[major], rf"^docker\.io/library/eclipse-temurin:{major}-jre@sha256:[0-9a-f]{{64}}$")

    def test_image_major_picks_closest_newer(self):
        self.assertEqual(C.image_major(21), 21)
        self.assertEqual(C.image_major(16), 17)
        self.assertEqual(C.image_major(None), 8)
        with self.assertRaises(C.ContainerError):
            C.image_major(99)
        with self.assertRaises(C.ContainerError):
            C.image_major(18, maximum=17)

    def test_packaged(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "debian", "redstonepanel.install"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("core/images/Dockerfile", text)
        with open(os.path.join(root, ".github", "dependabot.yml"), encoding="utf-8") as f:
            self.assertIn("/core/images", f.read())


class Records(Base):
    def test_round_trip_and_listing(self):
        self.assertIsNone(C.record(SERVER))
        rec = C.write_record(SERVER, "docker", java=21, xms="1G", xmx="4G")
        self.assertEqual((rec["runtime"], rec["java"], rec["xmx"], rec["user"]), ("docker", 21, "4G", "minecraft"))
        self.assertEqual(C.runtime_of(SERVER), "docker")
        self.assertEqual(C.servers(), {SERVER: "docker"})
        C.delete_record(SERVER)
        self.assertIsNone(C.runtime_of(SERVER))

    def test_broken_record_never_means_root(self):
        os.makedirs(C.DIR)
        with open(C.record_path(SERVER), "w") as f:
            f.write("{not json")
        rec = C.record(SERVER)
        self.assertTrue(rec["broken"])
        self.assertEqual(rec["user"], "minecraft")
        with open(C.record_path(SERVER), "w") as f:
            f.write('{"runtime": "docker", "user": "root"}')
        self.assertEqual(C.record(SERVER)["user"], "minecraft")

    def test_bad_names_refused(self):
        self.assertIsNone(C.record("../etc"))
        with self.assertRaises(C.ContainerError):
            C.write_record("../etc", "docker")
        with self.assertRaises(C.ContainerError):
            C.write_record(SERVER, "lxc")


class Units(Base):
    def unit(self, runtime, flags=()):
        return C.unit_text(runtime, SERVER, "/opt/minecraft-java", 21, "1G", "4G", list(flags),
                           "-jar server.jar", 999, 999)

    def test_slice_name_has_no_dash(self):
        self.assertEqual(C.slice_name("minecraft-my_srv"), "rp_minecraft_2dmy_5fsrv.slice")
        self.assertNotIn("-", C.slice_name("minecraft-a-b")[:-6])

    def test_docker_unit(self):
        text = self.unit("docker", ["-XX:+UseG1GC"])
        for want in ("Requires=docker.service", "PartOf=docker.service", "ExecStart=/usr/bin/docker start -a minecraft-java",
                     "--restart no", "--cgroup-parent rp_minecraft_2djava.slice", "--init", "--network host",
                     "--user 999:999", "--cap-drop ALL", "--read-only", "-Xmx4G", "-XX:+UseG1GC",
                     "/opt/minecraft-java:/data", "SuccessExitStatus=143", "ExecStop=/usr/bin/docker stop -t 90"):
            self.assertIn(want, text)
        self.assertNotIn("Delegate=yes", text)

    def test_podman_unit(self):
        text = self.unit("podman")
        for want in ("Type=notify", "Delegate=yes", "run --rm --replace", "--cgroups split",
                     "--sdnotify conmon", "--log-driver passthrough", "SuccessExitStatus=143"):
            self.assertIn(want, text)
        self.assertNotIn("docker.service", text)

    def test_unsafe_values_refused(self):
        with self.assertRaises(C.ContainerError):
            self.unit("docker", ["-XX:+Foo; rm -rf /"])
        with self.assertRaises(C.ContainerError):
            C.unit_text("docker", SERVER, "/opt/x", 21, "1G", "$(id)", [], "-jar server.jar", 1, 1)
        with self.assertRaises(C.ContainerError):
            C.unit_text("docker", SERVER, "/opt/x", 21, "1G", "2G", [], "-jar ../evil.jar x", 1, 1)

    def test_limit_unit(self):
        self.assertEqual(C.limit_unit(SERVER), f"{SERVER}.service")
        C.write_record(SERVER, "docker")
        self.assertEqual(C.limit_unit(SERVER), "rp_minecraft_2djava.slice")
        C.write_record(SERVER, "podman")
        self.assertEqual(C.limit_unit(SERVER), f"{SERVER}.service")


class Availability(Base):
    def test_missing_not_running_snap(self):
        self.assertFalse(C.available()["docker"]["usable"])
        self.assertIn("isn't installed", C.available()["docker"]["why"])
        self.docker(running=False)
        self.assertIn("not running", C.available()["docker"]["why"])
        self.docker(installed=False, snap=True)
        self.assertIn("snap", C.available()["docker"]["why"])
        self.docker()
        self.assertTrue(C.available()["docker"]["usable"])
        C.require("docker")
        with self.assertRaises(C.ContainerError):
            C.require("podman")

    def test_pull_once(self):
        self.docker()
        C.pull("docker", 21)
        C.pull("docker", 21)
        self.assertEqual(len([c for c in fake.calls if c[0] == "containers.pull"]), 1)

    def test_pull_error_is_shown(self):
        self.docker()
        fake.state.pull_error = "toomanyrequests: You have reached your pull rate limit"
        with self.assertRaises(C.ContainerError):
            C.pull("docker", 17)

    def test_install_refuses_snap_and_installed(self):
        self.docker()
        with self.assertRaises(C.ContainerError):
            C.install("docker")
        self.docker(installed=False, snap=True)
        with self.assertRaises(C.ContainerError):
            C.install("docker")
        with self.assertRaises(C.ContainerError):
            C.install("lxc")


class Tools(Base):
    def test_map_tool_runs_in_newest_image_with_own_paths(self):
        self.docker()
        C.write_record(SERVER, "docker")
        C.run_map_tool(SERVER, "/opt/minecraft-java", ["/usr/bin/java", "-Xmx1g", "-jar", "/var/lib/rp/tools/bluemap.jar"],
                       "/opt/minecraft-java/.map", "/tmp/x.log", 25, read_only=("/var/lib/rp/tools",))
        args = [c for c in fake.calls if c[0] == "containers.run_tool"][-1][2]
        self.assertIn("/opt/minecraft-java:/opt/minecraft-java", args)
        self.assertIn("/var/lib/rp/tools:/var/lib/rp/tools:ro", args)
        self.assertEqual(args[args.index("-w") + 1], "/opt/minecraft-java/.map")
        self.assertIn("--cpu-shares", args)
        image = C.image_for(25)
        self.assertEqual(args[args.index(image) + 1], "java")

    def test_map_tool_only_for_container_servers(self):
        with self.assertRaises(C.ContainerError):
            C.run_map_tool(SERVER, "/opt/x", ["java"], "/opt/x", None, 25)

    def test_mapdraw_uses_the_image_for_container_servers(self):
        self.assertIsNone(mapdraw._container_runner(SERVER, "/opt/x"))
        C.write_record(SERVER, "docker")
        self.assertTrue(callable(mapdraw._container_runner(SERVER, "/opt/x")))


class AfterAStop(Base):
    def test_oom_and_crash_reason(self):
        self.docker()
        C.write_record(SERVER, "docker")
        fake.state.containers[("docker", SERVER)] = {"state": "exited", "oom": True, "exit": 137}
        self.assertTrue(C.oom_killed(SERVER))
        env = crashes._container_oom(SERVER, {"SERVICE_RESULT": "exit-code", "EXIT_STATUS": "137"})
        self.assertEqual(env["SERVICE_RESULT"], "oom-kill")
        self.assertEqual(crashes._container_oom(SERVER, {"SERVICE_RESULT": "success"})["SERVICE_RESULT"], "success")

    def test_not_oom_for_services(self):
        env = {"SERVICE_RESULT": "exit-code"}
        self.assertEqual(crashes._container_oom(SERVER, env), env)

    def test_watch_takes_a_detached_container_back(self):
        self.docker()
        C.write_record(SERVER, "docker")
        fake.state.servers[SERVER] = {"state": "inactive", "enabled": True}
        fake.state.containers[("docker", SERVER)] = {"state": "running"}
        self.assertEqual(C.watch(), [SERVER])
        self.assertTrue(any("without its service" in t for t in self.logs))
        self.assertEqual(C.watch(busy={SERVER}), [])

    def test_watch_leaves_running_units_alone(self):
        self.docker()
        C.write_record(SERVER, "docker")
        fake.state.servers[SERVER] = {"state": "active", "enabled": True}
        fake.state.containers[("docker", SERVER)] = {"state": "running"}
        self.assertEqual(C.watch(), [])


class Doctor(Base):
    def test_checks_and_render(self):
        self.docker()
        C.write_record(SERVER, "docker")
        checks = doctor.container_checks()
        self.assertEqual(len(checks), 1)
        self.assertIn("no container right now", checks[0]["text"])
        lines = doctor.render({"servers": [{"name": SERVER, "status": "online", "run_as": "docker"}],
                               "containers": checks})
        self.assertTrue(any("in Docker" in x for x in lines))
        self.assertIn("Containers", lines)

    def test_runtime_gone(self):
        C.write_record(SERVER, "podman")
        self.assertIn("PROBLEM", doctor.container_checks()[0]["text"])


class Moves(Base):
    def test_moved_container_stays_when_runtime_ready(self):
        self.docker()
        with mock.patch.object(transfer.manager, "java_required_for_folder", lambda d: 21), \
                mock.patch.object(transfer.manager, "write_log", self.logs.append):
            run_as, java = transfer._container_here({"edition": "java", "run_as": "docker", "name": SERVER}, "/x", "admin")
        self.assertEqual((run_as, java), ("docker", "image:21"))

    def test_moved_container_becomes_service_without_runtime(self):
        with mock.patch.object(transfer.manager, "write_log", self.logs.append):
            self.assertEqual(transfer._container_here({"edition": "java", "run_as": "podman", "name": SERVER}, "/x", "a"),
                             (None, None))
        self.assertTrue(any("runs as a service" in t for t in self.logs))
        self.assertEqual(transfer._container_here({"edition": "java"}, "/x", "a"), (None, None))


class RunAsSwitch(Base):
    def switch(self, to, running=True):
        from core import manager as M
        written = {}
        fake.state.servers[SERVER] = {"state": "active" if running else "inactive", "enabled": True}
        patches = [mock.patch.object(M, "_check_server", lambda s: None),
                   mock.patch.object(M, "launch", lambda s: {"edition": "java", "xms": "1G", "xmx": "2G",
                                                              "runtime": C.runtime_of(s) or "service"}),
                   mock.patch.object(M, "get_server_dir", lambda s: "/opt/minecraft-java"),
                   mock.patch.object(M, "java_required_for_folder", lambda d: 21),
                   mock.patch.object(M, "java_for_folder", lambda d: "/usr/lib/jvm/java-21/bin/java"),
                   mock.patch.object(M.javaservers, "read_info", lambda d: {}),
                   mock.patch.object(M, "_write_unit", lambda *a, **k: written.update(args=a, kw=k)),
                   mock.patch.object(M, "write_log", self.logs.append),
                   mock.patch.object(M.bootstart, "apply", lambda s: None),
                   mock.patch("core.perf.on_server_removed", lambda *a, **k: None),
                   mock.patch("core.perf.on_server_restored", lambda *a, **k: None),
                   mock.patch("core.transfer.is_moving", lambda s: False)]
        for p in patches:
            p.start()
        try:
            return M.set_run_as(SERVER, to), written
        finally:
            for p in patches:
                p.stop()

    def test_to_docker_pulls_first_and_restarts(self):
        self.docker()
        out, written = self.switch("docker")
        self.assertEqual(out, {"run_as": "docker", "java": "image:21"})
        self.assertEqual(written["kw"]["run_as"], "docker")
        names = [c[0] for c in fake.calls]
        self.assertLess(names.index("containers.pull"), max(i for i, n in enumerate(names) if "stop" in n))

    def test_refused_without_runtime_changes_nothing(self):
        from core import manager as M
        with self.assertRaises(M.ServerError):
            self.switch("podman")
        self.assertFalse(any("stop" in c[0] for c in fake.calls))

    def test_back_to_service(self):
        self.docker()
        C.write_record(SERVER, "docker")
        out, written = self.switch("service", running=False)
        self.assertEqual(out["run_as"], "service")
        self.assertIsNone(C.record(SERVER))


@unittest.skipIf(os.name == "nt", "the Linux platform module needs fcntl")
class PortOwner(unittest.TestCase):
    """A container server's own Java holds its ports: the port checks must see it as that server."""
    def test_cgroup_unit(self):
        from core.platform.linux import system as L
        self.assertEqual(L._cgroup_unit("0::/system.slice/minecraft-java.service\n"), "minecraft-java.service")
        self.assertEqual(L._cgroup_unit("0::/system.slice/minecraft-p.service/libpod-payload-0123\n"),
                         "minecraft-p.service")
        self.assertEqual(L._cgroup_unit("0::/rp_minecraft_2dmy_5fsrv.slice/docker-0123.scope\n", scopes=True),
                         "minecraft-my_srv.service")
        self.assertEqual(L._cgroup_unit("0::/system.slice/docker-0123.scope\n", scopes=True), "docker-0123.scope")
        self.assertEqual(L._cgroup_unit("0::/system.slice/docker-0123.scope\n"), "")
        self.assertEqual(L._cgroup_unit("0::/rp_minecraft_2djava.slice/docker-1.scope\n"), "minecraft-java.service")

    def test_slice_round_trip(self):
        from core.platform.linux import system as L
        for name in ("minecraft-java", "minecraft-my_srv-2", "minecraft-a_2d"):
            self.assertEqual(L._cgroup_unit(f"0::/{C.slice_name(name)}/docker-x.scope"), f"{name}.service")


class DeployOptions(unittest.TestCase):
    def test_run_as_validated(self):
        self.assertEqual(deployopts.validate({"run_as": "Docker"}, "java", "paper")["run_as"], "docker")
        self.assertNotIn("run_as", deployopts.validate({"run_as": "service"}, "java", "paper"))
        with self.assertRaises(deployopts.OptionError):
            deployopts.validate({"run_as": "lxc"}, "java", "paper")
        # 1.42: Bedrock servers can run in a container too
        self.assertEqual(deployopts.validate({"run_as": "podman"}, "bedrock")["run_as"], "podman")


if __name__ == "__main__":
    unittest.main()
