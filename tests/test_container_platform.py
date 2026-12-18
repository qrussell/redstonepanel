"""1.41: the panel in Docker (core/platform/container), its socket filter and what the rest of the
panel does differently there. Docker itself is replaced by a recorder: packaging/test runs the
real image."""
import importlib
import inspect
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core import platform, sockfilter                       # noqa: E402
from core.platform import paths                             # noqa: E402
from core.platform.container import _docker, services       # noqa: E402

linux_only = unittest.skipIf(os.name == "nt", "the panel image is Linux")

VOLUME_ROWS = [{"Type": "volume", "Name": "redstonepanel", "Source": "/var/lib/docker/volumes/redstonepanel/_data",
                "Destination": "/var/lib/redstonepanel"},
               {"Type": "bind", "Source": "/var/run/docker.sock", "Destination": "/var/run/docker.sock"}]
BIND_ROWS = [{"Type": "bind", "Source": "/srv/rp", "Destination": "/var/lib/redstonepanel"}]
IMAGE = "docker.io/library/eclipse-temurin:21-jre@sha256:" + "a" * 64


class Done(subprocess.CompletedProcess):
    def __init__(self, stdout="", returncode=0, stderr=""):
        super().__init__([], returncode, stdout, stderr)


@linux_only
class EveryFunction(unittest.TestCase):
    def test_the_container_side_has_every_linux_function_with_the_same_arguments(self):
        for area in platform.AREAS:
            real = importlib.import_module(f"core.platform.linux.{area}")
            mine = importlib.import_module(f"core.platform.container.{area}")
            for name, fn in vars(real).items():
                if inspect.isfunction(fn) and fn.__module__ == real.__name__ and not name.startswith("_"):
                    self.assertTrue(hasattr(mine, name), f"{area}.{name}")
                    self.assertEqual(list(inspect.signature(fn).parameters),
                                     list(inspect.signature(getattr(mine, name)).parameters), f"{area}.{name}")

    def test_chosen_by_the_variable_only(self):
        self.assertIn("container", platform.SYSTEMS)
        layout = paths.container_layout({"DOCKER_HOST": "unix:///run/rp-docker/docker.sock"})
        self.assertEqual(layout["DATA_DIR"], "/var/lib/redstonepanel")
        for key in ("UNIT_DIR", "JOURNAL_DIR", "SERVERS_ROOT", "BACKUP_ROOT", "MAPTOOLS_DIR"):
            self.assertTrue(layout[key].startswith("/var/lib/redstonepanel/"), key)   # one volume holds it all
        self.assertEqual(layout["DOCKER_SOCKET"], "unix:///run/rp-docker/docker.sock")
        self.assertFalse(paths.CONTAINER, "tests don't run as the panel image")


class Mounts(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(_docker, "is_podman", return_value=False)
        p.start()
        self.addCleanup(p.stop)

    def test_podman_gets_the_folder_inside_its_volume(self):
        # Podman's Docker API ignores volume sub-paths and would mount the whole volume (1.41.1)
        rows = [dict(VOLUME_ROWS[0], Source="/var/lib/containers/storage/volumes/redstonepanel/_data")]
        self.assertEqual(_docker.host_mount("/var/lib/redstonepanel/servers/minecraft-java", "/data", rows=rows,
                                            podman=True),
                         ["-v", "/var/lib/containers/storage/volumes/redstonepanel/_data/servers/minecraft-java:/data"])
        out = _docker.host_args(["-v", "/var/lib/redstonepanel/maptools:/m:ro", IMAGE], rows=rows, podman=True)
        self.assertEqual(out[:2], ["-v", "/var/lib/containers/storage/volumes/redstonepanel/_data/maptools:/m:ro"])

    def test_a_folder_on_the_panels_volume_becomes_a_sub_path_of_it(self):
        self.assertEqual(_docker.host_mount("/var/lib/redstonepanel/servers/minecraft-java", "/data", rows=VOLUME_ROWS),
                         ["--mount", "type=volume,source=redstonepanel,target=/data,volume-subpath=servers/minecraft-java"])
        self.assertEqual(_docker.host_mount("/var/lib/redstonepanel/maptools", "/var/lib/redstonepanel/maptools",
                                            read_only=True, rows=VOLUME_ROWS)[1],
                         "type=volume,source=redstonepanel,target=/var/lib/redstonepanel/maptools,"
                         "volume-subpath=maptools,readonly")

    def test_a_bind_mounted_folder_becomes_the_machines_path(self):
        self.assertEqual(_docker.host_mount("/var/lib/redstonepanel/servers/minecraft-java", "/data", rows=BIND_ROWS),
                         ["-v", "/srv/rp/servers/minecraft-java:/data"])

    def test_a_folder_on_nothing_mounted_is_refused(self):
        with self.assertRaises(_docker.NotMounted):
            _docker.host_mount("/opt/minecraft-java", "/data", rows=VOLUME_ROWS)
        with self.assertRaises(_docker.NotMounted):     # a sibling of the mount, not inside it
            _docker.host_mount("/var/lib/redstonepanel-other/x", "/data", rows=VOLUME_ROWS)

    def test_create_options_are_translated_up_to_the_image(self):
        args = ["--name", "minecraft-java", "--restart", "no", "--cgroup-parent", "rp_minecraft_2djava.slice",
                "-v", "/var/lib/redstonepanel/servers/minecraft-java:/data", "-w", "/data", IMAGE,
                "java", "-v", "/x:/y", "-jar", "server.jar"]
        out = _docker.host_args(args, rows=VOLUME_ROWS)
        self.assertNotIn("--cgroup-parent", out)
        self.assertIn("type=volume,source=redstonepanel,target=/data,volume-subpath=servers/minecraft-java", out)
        self.assertEqual(out[out.index(IMAGE):], [IMAGE, "java", "-v", "/x:/y", "-jar", "server.jar"])

    def test_the_panel_finds_its_own_container(self):
        info = "123 1 0:1 /var/lib/docker/containers/" + "ab" * 32 + "/hostname /etc/hostname rw"
        with mock.patch.object(paths, "SELF", ""):
            self.assertEqual(_docker.self_id(mountinfo=info), "ab" * 32)
            self.assertEqual(_docker.self_id(mountinfo="", hostname="nas"), "nas")
        with mock.patch.object(paths, "SELF", "redstonepanel"):
            self.assertEqual(_docker.self_id(mountinfo=info), "redstonepanel")


UNIT = f"""[Unit]
Description=Minecraft Server (minecraft-java, Docker container)

[Service]
WorkingDirectory=/var/lib/redstonepanel/servers/minecraft-java
ExecStartPre=-/usr/bin/docker stop -t 90 minecraft-java
ExecStartPre=-/usr/bin/docker rm minecraft-java
ExecStartPre=/usr/bin/docker create --name minecraft-java --init --restart no --cgroup-parent rp_minecraft_2djava.slice -v /var/lib/redstonepanel/servers/minecraft-java:/data -w /data {IMAGE} java -Xms1G -Xmx1G -jar server.jar nogui
ExecStart=/usr/bin/docker start -a minecraft-java
"""

BACKUP_SERVICE = """[Service]
Type=oneshot
ExecStart=/bin/echo backing up %i
"""
BACKUP_TIMER = """[Timer]
OnCalendar=*-*-* *:05:00
Persistent=true
"""


@linux_only
class Services(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rp-test-image-")
        self.units = os.path.join(self.tmp, "units")
        os.makedirs(self.units)
        with open(os.path.join(self.units, "minecraft-java.service"), "w") as f:
            f.write(UNIT)
        with open(os.path.join(self.units, "redstonepanel-backup@.service"), "w") as f:
            f.write(BACKUP_SERVICE)
        with open(os.path.join(self.units, "redstonepanel-backup@minecraft-java.timer"), "w") as f:
            f.write(BACKUP_TIMER)
        self.p = [mock.patch.object(paths, "UNIT_DIR", self.units),
                  mock.patch.object(paths, "JOURNAL_DIR", os.path.join(self.tmp, "journal")),
                  mock.patch.object(_docker, "mounts", lambda refresh=False: list(VOLUME_ROWS)),
                  mock.patch.object(services, "_log", lambda text: None),
                  mock.patch.object(services, "_event", lambda *a, **kw: self.events.append(a))]
        for p in self.p:
            p.start()
        self.calls, self.events, self.containers = [], [], {}
        self.run = mock.patch.object(_docker, "run", self.docker).start()
        services._busy.clear()
        services._last_state.clear()
        services._last_started.clear()

    def tearDown(self):
        mock.patch.stopall()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def docker(self, args, timeout=60, input=None):
        self.calls.append(list(args))
        verb = args[0]
        if verb == "inspect":
            rows = [self.containers[n] for n in args[3:] if n in self.containers]
            return Done(json.dumps(rows), 0 if rows else 1)
        if verb == "create":
            name = args[args.index("--name") + 1]
            self.containers[name] = {"Name": "/" + name, "Id": "c" * 64, "State": {"Status": "created", "ExitCode": 0},
                                     "HostConfig": {}, "RestartCount": 0}
            return Done("c" * 64 + "\n")
        if verb == "start":
            st = self.containers[args[1]]["State"]
            st.update(Status="running", Running=True, StartedAt="2026-12-17T03:00:00.123456789Z", Pid=4242)
            return Done(args[1] + "\n")
        if verb == "stop":
            if args[-1] in self.containers:
                self.containers[args[-1]]["State"].update(Status="exited", Running=False, ExitCode=143)
            return Done()
        if verb == "rm":
            self.containers.pop(args[-1], None)
            return Done()
        return Done()

    def test_a_start_makes_the_container_with_the_daemons_view_of_the_folder(self):
        self.assertEqual(services.start("minecraft-java").returncode, 0)
        create = next(c for c in self.calls if c[0] == "create")
        self.assertNotIn("--cgroup-parent", create)
        self.assertEqual(create[create.index("--restart") + 1], "on-failure")      # not Start at boot
        self.assertIn("type=volume,source=redstonepanel,target=/data,volume-subpath=servers/minecraft-java", create)
        self.assertEqual([c[0] for c in self.calls if c[0] in ("stop", "rm", "create", "start")],
                         ["stop", "rm", "create", "start"])
        self.assertEqual(services.state("minecraft-java"), "active")
        self.assertEqual(services.started_at("minecraft-java"), 1797476400)
        self.assertEqual(services.show("minecraft-java.service", "MainPID"), "4242")

    def test_start_at_boot_is_dockers_restart_policy(self):
        services.start("minecraft-java")
        self.assertEqual(services.unit_state("minecraft-java.service", "is-enabled"), "disabled")
        services.enable("minecraft-java")
        self.assertIn(["update", "--restart", "unless-stopped", "minecraft-java"], self.calls)
        self.assertEqual(services.unit_state("minecraft-java.service", "is-enabled"), "enabled")
        self.calls.clear()
        services.restart("minecraft-java")
        create = next(c for c in self.calls if c[0] == "create")
        self.assertEqual(create[create.index("--restart") + 1], "unless-stopped")
        self.assertEqual(services.unit_state("minecraft-nothere.service", "is-enabled"), "not-found")

    def test_limits_from_the_drop_in_go_on_the_container(self):
        d = os.path.join(self.units, "rp_minecraft_2djava.slice.d")
        os.makedirs(d)
        with open(os.path.join(d, "50-limits.conf"), "w") as f:
            f.write("[Slice]\nMemoryMax=3221225472\nCPUQuota=150%\n")
        services.start("minecraft-java")
        create = next(c for c in self.calls if c[0] == "create")
        self.assertEqual(create[create.index("--memory") + 1], "3221225472")
        self.assertEqual(create[create.index("--memory-swap") + 1], "3221225472")      # no swap past the cap
        self.assertEqual(create[create.index("--cpus") + 1], "1.5")
        self.assertLess(create.index("--cpus"), create.index(IMAGE))
        services.set_runtime_limits("minecraft-java", 2 * 1024 ** 3, None)
        self.assertEqual(self.calls[-1], ["update", "--memory", str(2 * 1024 ** 3), "--memory-swap",
                                          str(2 * 1024 ** 3), "--cpus", "0", "minecraft-java"])

    def test_states_follow_the_container(self):
        self.assertEqual(services.state("minecraft-java"), "inactive")             # no container yet
        services.start("minecraft-java")
        services.stop("minecraft-java")
        self.assertEqual(services.state("minecraft-java"), "inactive")             # a stop the panel asked for
        services.start("minecraft-java")
        self.containers["minecraft-java"]["State"].update(Status="exited", Running=False, ExitCode=1)
        self.assertEqual(services.state("minecraft-java"), "failed")
        self.containers["minecraft-java"]["State"].update(Status="restarting")
        self.assertEqual(services.state("minecraft-java"), "activating")
        out = services.show_many(["minecraft-java.service"], ["Id", "ActiveState", "WorkingDirectory"])
        self.assertEqual(out, "Id=minecraft-java.service\nActiveState=activating\n"
                              "WorkingDirectory=/var/lib/redstonepanel/servers/minecraft-java\n")
        self.assertEqual(services.systemctl("is-active", "minecraft-java").stdout, "activating\n")

    def test_the_monitor_reports_a_crash_docker_restarted(self):
        services.start("minecraft-java")
        services.tick(now=0)
        self.events.clear()
        self.containers["minecraft-java"]["State"].update(StartedAt="2026-12-17T03:10:00Z", ExitCode=137)
        services.tick(now=0)
        self.assertEqual([e[1] for e in self.events], ["stop", "start"])

    def test_schedules_run_in_the_panel(self):
        timer = "redstonepanel-backup@minecraft-java.timer"
        self.assertFalse(services.schedule_enabled(timer))
        services.enable_schedule_now(timer)
        self.assertTrue(services.schedule_enabled(timer))
        self.assertEqual(services.unit_state(timer), "active")
        self.assertRegex(services.next_run(timer), r"^\w{3} \d{4}-\d\d-\d\d \d\d:05:00$")
        import datetime
        due = datetime.datetime.now().replace(minute=5, second=30, microsecond=0)
        if due > datetime.datetime.now():          # the last :05 that has passed, so a run now counts
            due -= datetime.timedelta(hours=1)
        with mock.patch.object(services, "_get", wraps=services._get):
            row = services._load()["timers"][timer]
            row["since"] = (due - datetime.timedelta(minutes=10)).timestamp()
            services._put("timers", timer, row)
            self.assertEqual(services._due(now=due.timestamp()), [timer])
        services._fire(timer)
        unit = "redstonepanel-backup@minecraft-java.service"
        for _ in range(100):
            if services.unit_state(unit) == "inactive" and "backing up" in services.log(unit):
                break
            time.sleep(0.05)
        self.assertEqual(services.log(unit), "backing up minecraft-java\n")
        self.assertEqual(services._due(now=due.timestamp()), [], "it ran: not due again")
        services.disable_schedule(timer)
        self.assertIsNone(services.next_run_epoch(timer))

    def test_a_one_off_unit_runs_and_keeps_its_output(self):
        services.run_detached("rp-test-oneoff", ["/bin/sh", "-c", "echo hi; exit 3"])
        for _ in range(100):
            if services.unit_state("rp-test-oneoff.service") == "failed":
                break
            time.sleep(0.05)
        self.assertEqual(services.unit_state("rp-test-oneoff.service"), "failed")
        self.assertIn("hi", services.log("rp-test-oneoff.service"))

    def test_a_name_another_container_has_is_taken(self):
        self.containers["minecraft-java"] = {"Name": "/minecraft-java", "Config": {"Labels": {}}, "State": {}}
        self.assertFalse(services.name_free("minecraft-java"))
        self.containers["minecraft-java"]["Config"]["Labels"]["redstonepanel.server"] = "minecraft-java"
        self.assertTrue(services.name_free("minecraft-java"))


class SocketFilter(unittest.TestCase):
    def test_only_what_the_panel_does(self):
        for method, target in (("GET", "/v1.47/containers/minecraft-java/json"), ("POST", "/v1.47/containers/create"),
                               ("POST", "/containers/minecraft-java/start"), ("GET", "/_ping"),
                               ("POST", "/v1.47/images/create?fromImage=eclipse-temurin"),
                               ("GET", "/v1.47/images/eclipse-temurin:21-jre@sha256:abc/json"),
                               ("DELETE", "/v1.47/containers/minecraft-java?force=1")):
            sockfilter.check_request(method, target)
        for method, target in (("POST", "/v1.47/containers/minecraft-java/exec"), ("POST", "/v1.47/build"),
                               ("POST", "/v1.47/swarm/init"), ("POST", "/v1.47/plugins/pull"),
                               ("GET", "/v1.47/../../etc/passwd"), ("POST", "/v1.47/volumes/prune")):
            with self.assertRaises(sockfilter.Refused, msg=target):
                sockfilter.check_request(method, target)

    def test_creates_that_reach_outside_docker_are_refused(self):
        ok = {"HostConfig": {"Mounts": [{"Type": "volume", "Source": "redstonepanel", "Target": "/data"}],
                             "Binds": ["redstonepanel:/x"], "NetworkMode": "host", "CapDrop": ["ALL"],
                             "SecurityOpt": ["no-new-privileges"]}}
        sockfilter.check_create(json.dumps(ok).encode())
        for host in ({"Binds": ["/Users/me:/data"]}, {"Mounts": [{"Type": "bind", "Source": "/", "Target": "/h"}]},
                     {"Privileged": True}, {"CapAdd": ["SYS_ADMIN"]}, {"PidMode": "host"}, {"IpcMode": "host"},
                     {"UsernsMode": "host"}, {"Devices": [{"PathOnHost": "/dev/sda"}]},
                     {"SecurityOpt": ["seccomp=unconfined"]}, {"VolumesFrom": ["redstonepanel"]}):
            with self.assertRaises(sockfilter.Refused, msg=str(host)):
                sockfilter.check_create(json.dumps({"HostConfig": host}).encode())

    @linux_only
    def test_end_to_end_over_a_socket(self):
        tmp = tempfile.mkdtemp(prefix="rp-test-filter-")
        upstream = os.path.join(tmp, "up.sock")
        seen = []
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(upstream)
        srv.listen(4)

        def daemon():
            while True:
                try:
                    c, _ = srv.accept()
                except OSError:
                    return
                data = c.recv(65536)
                seen.append(data)
                c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
                c.close()
        threading.Thread(target=daemon, daemon=True).start()

        def ask(raw):
            a, b = socket.socketpair()
            t = threading.Thread(target=sockfilter.handle, args=(b, upstream), daemon=True)
            t.start()
            a.sendall(raw)
            a.shutdown(socket.SHUT_WR)
            out = b""
            while True:
                chunk = a.recv(65536)
                if not chunk:
                    break
                out += chunk
            t.join(5)
            a.close()
            return out
        try:
            out = ask(b"GET /v1.47/containers/x/json HTTP/1.1\r\nHost: docker\r\n\r\n")
            self.assertTrue(out.startswith(b"HTTP/1.1 200") and out.endswith(b"ok"))
            self.assertIn(b"Connection: close", seen[-1])
            body = json.dumps({"HostConfig": {"Binds": ["/Users/me:/data"]}}).encode()
            out = ask(b"POST /v1.47/containers/create HTTP/1.1\r\nHost: docker\r\nContent-Length: "
                      + str(len(body)).encode() + b"\r\n\r\n" + body)
            self.assertTrue(out.startswith(b"HTTP/1.1 403"))
            self.assertEqual(len(seen), 1, "a refused create never reaches Docker")
            chunked = json.dumps({"HostConfig": {"NetworkMode": "host"}}).encode()
            out = ask(b"POST /v1.47/containers/create HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n"
                      + f"{len(chunked):x}\r\n".encode() + chunked + b"\r\n0\r\n\r\n")
            self.assertTrue(out.startswith(b"HTTP/1.1 200"))
            self.assertTrue(seen[-1].endswith(chunked))
        finally:
            srv.close()
            shutil.rmtree(tmp, ignore_errors=True)


class TheRestOfThePanel(unittest.TestCase):
    def test_every_server_is_docker_in_the_image(self):
        from core import containers
        with mock.patch.object(containers, "image_only", lambda: True):
            self.assertEqual(containers.run_as_here(None), "docker")
            self.assertEqual(containers.run_as_here("service"), "docker")
            self.assertEqual(containers.run_as_here("podman"), "docker")
            with self.assertRaises(containers.ContainerError):
                containers.run_as_here(None, "bedrock")
        with mock.patch.object(containers, "image_only", lambda: False):
            self.assertEqual(containers.run_as_here("service"), "service")
            self.assertIsNone(containers.run_as_here(None))

    def test_the_panel_in_docker_refuses_a_master_too_old_for_it(self):
        from core import cluster
        old = cluster.CODE_PREFIX + cluster._b64(json.dumps(
            {"u": "https://10.0.0.36:8443", "s": "rpj_abcd1234xyz", "ca": "sha256:00ff"}).encode())
        client = mock.Mock()
        client.fetch_master_ca.side_effect = AssertionError("asked the master")
        with mock.patch.object(cluster.paths, "SYSTEM", "container"), \
                mock.patch.object(cluster, "state", lambda: {"role": "standalone"}):
            with self.assertRaises(cluster.ClusterError) as e:
                cluster.join(old, "admin", client)
        self.assertIn("1.41", str(e.exception))

    def test_updating_the_image_checks_github_and_starts_the_helper(self):
        # 1.41.1: Update now works in the image (core/platform/container/imageupdate.py)
        from core import selfupdate, host
        from core.platform.container import imageupdate
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(selfupdate.paths, "CONTAINER", True), \
                mock.patch.object(selfupdate, "STATE_FILE", os.path.join(d, "upgrade.json")), \
                mock.patch.object(selfupdate, "LOG_FILE", os.path.join(d, "upgrade.log")), \
                mock.patch.object(selfupdate, "DATA_DIR", d), \
                mock.patch.object(imageupdate, "latest", return_value="9.9.9") as latest, \
                mock.patch.object(host, "panel_update", return_value="9.9.9"), \
                mock.patch.object(imageupdate, "start", return_value="redstonepanel-update") as start, \
                mock.patch.object(selfupdate.manager, "write_log"):
            st = selfupdate.check()
            latest.assert_called_once_with(refresh=True)
            self.assertTrue(st["image"])
            st = selfupdate.start("admin")
            self.assertEqual(start.call_args[0][0], "9.9.9")
            self.assertEqual(st["upgrade"]["state"], "running")
            self.assertEqual(st["upgrade"]["helper"], "redstonepanel-update")
            with self.assertRaises(selfupdate.UpdateError):          # one at a time
                selfupdate.start("admin")

if __name__ == "__main__":
    unittest.main()
