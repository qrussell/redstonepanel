"""Docker servers on Windows panels (1.43): Docker Desktop's Linux containers under the runner.

Runs anywhere: Windows is pretended (containers.on_windows), and the programs Windows would run
(docker.exe, net, icacls, PowerShell) are replaced. Superman checked the real thing (Docker
Desktop 4.66, Dec 2026): see core/platform/windows/containers.py.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from core import containers as C
from core import platform
from core.platform import fake
from core.platform.windows import containers as WC, firewall as WF, runner, services as WS, units

IMAGE = C.image_for(21)
FOLDER = r"C:\ProgramData\RedstonePanel\servers\minecraft-java"


def done(stdout="", returncode=0, stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


class WindowsBase(unittest.TestCase):
    def setUp(self):
        platform.use("fake")
        self.addCleanup(platform.use)
        fake.reset()
        p = mock.patch.object(C, "on_windows", return_value=True)
        p.start()
        self.addCleanup(p.stop)


class Units(WindowsBase):
    def text(self, launch="-jar server.jar"):
        return C.unit_text("docker", "minecraft-java", FOLDER, 21, "1G", "2G", ["-XX:+UseG1GC"], launch, 25565, 25565)

    def argv(self, text):
        spec = units.parse(text)
        return units.split_command(units.get(spec, "Service", "ExecStart"))

    def test_the_runner_reads_a_docker_run_it_can_attach_to(self):
        text = self.text()
        argv = self.argv(text)
        self.assertEqual(argv[:3], ["docker", "run", "--rm"])
        self.assertIn("-i", argv)                                 # the console and `stop` are typed into stdin
        self.assertEqual(argv[argv.index("--name") + 1], "minecraft-java")
        self.assertEqual(argv[argv.index("-v") + 1], FOLDER + ":/data")
        self.assertEqual(argv[argv.index(IMAGE) + 1:], ["java", "-Xms1G", "-Xmx2G", "-XX:+UseG1GC", "-jar", "server.jar", "nogui"])
        self.assertIn("X-RedstonePanel-Container=docker", text)
        self.assertIn(f"WorkingDirectory={FOLDER}", text)

    def test_no_linux_only_options(self):
        argv = self.argv(self.text())
        for linux in ("--network", "--cgroup-parent", "--cgroups", "--sdnotify"):
            self.assertNotIn(linux, argv)
        text = self.text()
        for linux in ("ExecStartPre", "ExecStop", "Requires=docker.service", "screen"):
            self.assertNotIn(linux, text)

    def test_the_walls_stay(self):
        argv = self.argv(self.text())
        for wall in ("--read-only", "--init", "no-new-privileges"):
            self.assertIn(wall, argv)
        self.assertEqual(argv[argv.index("--cap-drop") + 1], "ALL")
        self.assertEqual(argv[argv.index("--user") + 1], "25565:25565")

    def test_forge_starts_from_unix_args_inside_the_container(self):
        argv = self.argv(self.text("@libraries/net/minecraftforge/forge/1.21.1-52.0.1/win_args.txt"))
        self.assertIn("@libraries/net/minecraftforge/forge/1.21.1-52.0.1/unix_args.txt", argv)

    def test_podman_is_refused(self):
        with self.assertRaises(C.ContainerError):
            C.unit_text("podman", "minecraft-java", FOLDER, 21, "1G", "2G", [], "-jar server.jar", 1, 1)
        with self.assertRaises(C.ContainerError):
            C.run_as_here("podman", "java")

    def test_bedrock_runs_linux_program_and_saves_on_stop(self):
        """1.43: Bedrock in Docker Desktop: Linux's bedrock_server from its folder, its libraries
        beside it, the console on stdin, and time to save after the runner types `stop`."""
        text = C.unit_text("docker", "minecraft-bedrock", FOLDER, 21, None, None, [], None, 25565, 25565,
                           edition="bedrock")
        line = [l for l in text.splitlines() if l.startswith("ExecStart=")][0]
        self.assertTrue(line.startswith("ExecStart=docker run --rm --name minecraft-bedrock --init -i "), line)
        self.assertIn("-e LD_LIBRARY_PATH=. ", line)
        self.assertTrue(line.endswith(f"{IMAGE} ./bedrock_server"), line)
        self.assertNotIn("screen", line)
        self.assertNotIn("--network", line)
        self.assertIn(f"TimeoutStopSec={C.BEDROCK_SAVE_WAIT}", text)
        self.assertIn("X-RedstonePanel-Container=docker", text)

    def test_run_as_here(self):
        self.assertEqual(C.run_as_here("docker", "java"), "docker")
        self.assertEqual(C.run_as_here("service", "bedrock"), "service")
        self.assertEqual(C.run_as_here("docker", "bedrock"), "docker")

    def test_tools_get_the_folder_shared_first(self):
        with mock.patch.object(C, "pull"), mock.patch.object(WC, "_share_folder", return_value=(True, "")) as share, \
                mock.patch.object(C.rt, "run_tool", return_value=done()) as run:
            C.run_tool("docker", "minecraft-java", FOLDER, 21, ["java", "-version"])
        share.assert_called_once_with(FOLDER)
        run.assert_called_once()
        with mock.patch.object(C, "pull"), mock.patch.object(WC, "_share_folder", return_value=(False, "denied")):
            with self.assertRaises(C.ContainerError):
                C.run_tool("docker", "minecraft-java", FOLDER, 21, ["java", "-version"])

    def test_maps_use_the_machines_java(self):
        from core import mapdraw
        with mock.patch.object(C, "runtime_of", return_value="docker"):
            self.assertIsNone(mapdraw._container_runner("minecraft-java", FOLDER))

    def test_limits_are_the_service(self):
        self.assertEqual(C.limit_unit("minecraft-java"), "minecraft-java.service")


class Available(WindowsBase):
    def answer(self, docker):
        with mock.patch.object(C, "supported_machine", return_value=True), \
                mock.patch.object(C.rt, "info", return_value={
                    "docker": docker, "podman": {"installed": False, "running": False, "version": None, "snap": False}}):
            return C.available(refresh=True)

    def test_running_docker_desktop_is_usable_and_podman_is_not_offered(self):
        out = self.answer({"installed": True, "running": True, "version": "29.3.1", "snap": False})
        self.assertTrue(out["windows"])
        self.assertTrue(out["docker"]["usable"])
        self.assertFalse(out["podman"]["usable"])
        self.assertIn("Windows", out["podman"]["why"])

    def test_not_running_says_it_needs_a_signed_in_user(self):
        out = self.answer({"installed": True, "running": False, "version": None, "snap": False})
        self.assertFalse(out["docker"]["usable"])
        self.assertIn("signed in", out["docker"]["why"])

    def test_not_installed_names_docker_desktop(self):
        out = self.answer({"installed": False, "running": False, "version": None, "snap": False})
        self.assertIn("Docker Desktop", out["docker"]["why"])


class Ports(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="rp-windocker-")
        self.addCleanup(shutil.rmtree, self.d, True)

    def write(self, rel, text):
        path = os.path.join(self.d, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_game_port_only_by_default(self):
        self.assertEqual(WC._published(self.d), [("", 25565, "tcp")])

    def test_query_rcon_and_mods(self):
        self.write("server.properties", "server-port=25570\nenable-query=true\nquery.port=25571\n"
                                        "enable-rcon=true\nrcon.port=25580\n")
        self.write("config/voicechat/voicechat-server.properties", "port=24460\n")
        self.write("config/bluemap/webserver.conf", "port: 8101\n")
        self.assertEqual(WC._published(self.d), [("", 25570, "tcp"), ("", 25571, "udp"), ("127.0.0.1", 25580, "tcp"),
                                                 ("", 24460, "udp"), ("127.0.0.1", 8101, "tcp")])
        self.assertEqual(WC._publish_args(self.d)[:6], ["-p", "25570:25570/tcp", "-p", "25571:25571/udp",
                                                        "-p", "127.0.0.1:25580:25580/tcp"])

    def test_query_on_the_game_port_and_voice_chat_on_it_are_not_doubled(self):
        self.write("server.properties", "server-port=25566\nenable-query=true\n")
        self.write("config/voicechat/voicechat-server.properties", "port=-1\n")     # the game port
        self.assertEqual(WC._published(self.d), [("", 25566, "tcp"), ("", 25566, "udp")])

    def test_nonsense_falls_back_to_defaults(self):
        self.write("server.properties", "server-port=99999\nenable-rcon=true\nrcon.port=abc\n")
        self.assertEqual(WC._published(self.d), [("", 25565, "tcp"), ("127.0.0.1", 25575, "tcp")])


class DockerDesktop(unittest.TestCase):
    def test_stats(self):
        row = '{"CPUPerc":"12.50%","MemUsage":"1.5GiB / 15.5GiB","PIDs":"41"}\n'
        with mock.patch.object(WC, "program", return_value="docker.exe"), \
                mock.patch.object(WC._win, "quiet", return_value=done(row)):
            cpu, memory, pids = WC._stats("minecraft-java")
        self.assertEqual((cpu, memory, pids), (12.5, int(1.5 * 1024 ** 3), 41))
        self.assertIsNone(WC._bytes("lots"))

    def test_clear_stops_a_running_container_before_removing_it(self):
        calls = []

        def quiet(cmd, **kw):
            calls.append(cmd[1:])
            return done("true\n") if cmd[1] == "inspect" else done()
        with mock.patch.object(WC, "program", return_value="docker.exe"), mock.patch.object(WC._win, "quiet", quiet):
            self.assertTrue(WC._clear("minecraft-java"))
        self.assertEqual([c[0] for c in calls], ["inspect", "stop", "rm"])
        self.assertEqual(calls[1], ["stop", "-t", "90", "minecraft-java"])

    def test_clear_without_a_container(self):
        with mock.patch.object(WC, "program", return_value="docker.exe"), \
                mock.patch.object(WC._win, "quiet", return_value=done("", 1, "No such container")) as q:
            self.assertFalse(WC._clear("minecraft-java"))
        self.assertEqual(q.call_count, 1)

    GROUP = ("Alias name     docker-users\nComment        Users of Docker Desktop\n\nMembers\n\n"
             "-------------------------------------------------------------------------------\n"
             "{}The command completed successfully.\n\n")

    def test_account_added_once(self):
        calls = []

        def quiet(cmd, **kw):
            calls.append(cmd)
            return done(self.GROUP.format("quent\n"))
        with mock.patch.object(WC._win, "quiet", quiet):
            self.assertTrue(WC._allow_account(r"NT SERVICE\minecraft-java")[0])
        self.assertEqual(calls[-1], ["net", "localgroup", "docker-users", r"NT SERVICE\minecraft-java", "/add"])
        with mock.patch.object(WC._win, "quiet", return_value=done(self.GROUP.format("NT SERVICE\\minecraft-java\nquent\n"))) as q:
            self.assertEqual(WC._allow_account(r"NT SERVICE\minecraft-java"), (True, ""))
        self.assertEqual(q.call_count, 1)                     # already there: only listed

    def test_no_docker_users_group(self):
        with mock.patch.object(WC._win, "quiet", return_value=done("", 2, "The specified local group does not exist.")):
            ok, why = WC._allow_account(r"NT SERVICE\minecraft-java")
        self.assertFalse(ok)
        self.assertIn("Docker Desktop", why)

    def test_folder_shared_and_unshared(self):
        with mock.patch.object(WC._win, "quiet", return_value=done()) as q:
            WC._share_folder(FOLDER)
            WC._share_folder(FOLDER, share=False)
        self.assertEqual(q.call_args_list[0].args[0][:4], ["icacls", FOLDER, "/grant", "docker-users:(OI)(CI)M"])
        self.assertEqual(q.call_args_list[1].args[0][:4], ["icacls", FOLDER, "/remove:g", "docker-users"])

    def test_podman_never(self):
        self.assertIsNone(WC.program("podman"))
        self.assertFalse(WC.info()["podman"]["installed"])


class Runner(unittest.TestCase):
    def program(self, text):
        return runner.Program("minecraft-java.service", units.parse(text), mock.Mock())

    def test_the_runner_finds_docker_publishes_and_clears(self):
        with mock.patch.object(C, "on_windows", return_value=True):
            text = C.unit_text("docker", "minecraft-java", FOLDER, 21, "1G", "2G", [], "-jar server.jar", 1, 1)
        p = self.program(text)
        argv = units.split_command(units.get(p.spec, "Service", "ExecStart"))
        with mock.patch.object(runner.docker, "program", return_value=r"C:\Docker\docker.exe"), \
                mock.patch.object(runner.docker, "_clear", return_value=True) as clear, \
                mock.patch.object(runner.docker, "_publish_args", return_value=["-p", "25565:25565/tcp"]):
            real = p._docker_argv(argv, FOLDER)
        self.assertEqual(real[:4], [r"C:\Docker\docker.exe", "run", "-p", "25565:25565/tcp"])
        self.assertEqual(real[4:], argv[2:])
        clear.assert_called_once_with("minecraft-java")
        self.assertEqual(p.container, "minecraft-java")
        p.journal.write.assert_called()                       # "Removed the container ... left from an earlier run"

    def test_without_docker_desktop_the_start_fails(self):
        p = self.program("[Service]\nExecStart=docker run --rm --name x img\n")
        with mock.patch.object(runner.docker, "program", return_value=None):
            with self.assertRaises(OSError):
                p._docker_argv(["docker", "run", "--rm", "--name", "x", "img"], FOLDER)

    def test_only_the_panels_own_command(self):
        p = self.program("[Service]\nExecStart=docker exec x sh\n")
        with mock.patch.object(runner.docker, "program", return_value="docker.exe"):
            with self.assertRaises(OSError):
                p._docker_argv(["docker", "exec", "x", "sh"], FOLDER)

    def test_a_stop_that_ran_out_of_time_removes_the_container(self):
        p = self.program("[Service]\nExecStart=docker run x\nTimeoutStopSec=0\n")
        p.container, p.job = "minecraft-java", mock.Mock()
        p.process = mock.Mock()
        p.process.poll.return_value = None
        with mock.patch.object(runner.docker, "_clear") as clear:
            self.assertEqual(p.stop(), "killed")
        clear.assert_called_once_with("minecraft-java", wait=15)


class ServiceAccess(unittest.TestCase):
    def setUp(self):
        self.j = tempfile.mkdtemp(prefix="rp-windocker-j-")
        self.addCleanup(shutil.rmtree, self.j, True)
        self.folder = tempfile.mkdtemp(prefix="rp-windocker-f-")
        self.addCleanup(shutil.rmtree, self.folder, True)

    def test_docker_server_gets_the_group_and_its_folder_once(self):
        with mock.patch.object(WC, "_allow_account", return_value=(True, "")) as acct, \
                mock.patch.object(WC, "_share_folder", return_value=(True, "")) as share:
            WS._docker_access("minecraft-java", self.folder, True, self.j)
            WS._docker_access("minecraft-java", self.folder, True, self.j)
        acct.assert_called_once_with(r"NT SERVICE\minecraft-java", allow=True)
        share.assert_called_once_with(self.folder)

    def test_back_to_a_service_takes_both_away(self):
        with mock.patch.object(WC, "_allow_account", return_value=(True, "")), \
                mock.patch.object(WC, "_share_folder", return_value=(True, "")):
            WS._docker_access("minecraft-java", self.folder, True, self.j)
        with mock.patch.object(WC, "_allow_account", return_value=(True, "")) as acct, \
                mock.patch.object(WC, "_share_folder", return_value=(True, "")) as share:
            WS._docker_access("minecraft-java", self.folder, False, self.j)
            WS._docker_access("minecraft-java", self.folder, False, self.j)
        acct.assert_called_once_with(r"NT SERVICE\minecraft-java", allow=False)
        share.assert_called_once_with(self.folder, share=False)
        self.assertFalse(os.path.exists(os.path.join(self.j, "docker.json")))

    def test_a_plain_service_is_never_touched(self):
        with mock.patch.object(WC, "_allow_account") as acct, mock.patch.object(WC, "_share_folder") as share:
            WS._docker_access("minecraft-java", self.folder, False, self.j)
        acct.assert_not_called()
        share.assert_not_called()

    def test_a_removed_docker_server_leaves_the_group(self):
        """Found on Superman: deleting a Docker server left NT SERVICE\\<name> in docker-users."""
        with mock.patch.object(WC, "_allow_account", return_value=(True, "")), \
                mock.patch.object(WC, "_share_folder", return_value=(True, "")):
            WS._docker_access("minecraft-java", self.folder, True, self.j)
        with mock.patch.object(WS.paths, "journal_dir", return_value=self.j), \
                mock.patch.object(WC, "_allow_account", return_value=(True, "")) as acct:
            WS._forget_docker("minecraft-java")
            WS._forget_docker("minecraft-java")
        acct.assert_called_once_with(r"NT SERVICE\minecraft-java", allow=False)
        self.assertFalse(os.path.exists(os.path.join(self.j, "docker.json")))

    def test_a_failure_is_tried_again(self):
        with mock.patch.object(WC, "_allow_account", return_value=(False, "denied")), \
                mock.patch.object(WC, "_share_folder", return_value=(True, "")), mock.patch.object(WS, "_log"):
            WS._docker_access("minecraft-java", self.folder, True, self.j)
        self.assertFalse(os.path.exists(os.path.join(self.j, "docker.json")))


class HyperVFirewall(unittest.TestCase):
    def test_docker_servers_get_a_wsl_rule_too(self):
        with mock.patch.object(WF, "_docker_servers", return_value=True), \
                mock.patch.object(WF._win, "powershell", return_value=done()) as ps, mock.patch.object(WF, "_log"):
            WF.allow("25565", "tcp")
        scripts = [c.args[0] for c in ps.call_args_list]
        self.assertTrue(any("New-NetFirewallHyperVRule" in s and WF.WSL_VM in s and "-LocalPorts '25565'" in s
                            for s in scripts), scripts)
        self.assertTrue(any("New-NetFirewallRule" in s for s in scripts))

    def test_no_docker_servers_no_wsl_rule(self):
        with mock.patch.object(WF, "_docker_servers", return_value=False), \
                mock.patch.object(WF._win, "powershell", return_value=done()) as ps, mock.patch.object(WF, "_log"):
            WF.allow("25565", "tcp")
        self.assertFalse(any("HyperV" in c.args[0] for c in ps.call_args_list))

    def test_the_wsl_rule_goes_after_the_last_docker_server(self):
        """Found on Superman: by the time a deleted server's ports are closed it is no longer a
        Docker server, so its Hyper-V rule stayed. remove() always takes it away now."""
        with mock.patch.object(WF, "_docker_servers", return_value=False), \
                mock.patch.object(WF._win, "powershell", return_value=done()) as ps, mock.patch.object(WF, "_log"):
            WF.remove("25566", "tcp")
        self.assertTrue(any("Remove-NetFirewallHyperVRule" in c.args[0] and "RedstonePanel-25566-tcp" in c.args[0]
                            for c in ps.call_args_list))


if __name__ == "__main__":
    unittest.main()
