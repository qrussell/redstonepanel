"""Bedrock servers in Docker Desktop on Windows panels (1.43).

Docker Desktop runs Linux containers, so such a server runs Linux's bedrock_server from its
folder, which the panel downloads instead of Windows' bedrock_server.exe. Runs anywhere: Windows
is pretended and nothing is downloaded or started.
"""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from core import containers as C
from core import manager, modconfigs, updates
from core.platform import paths
from core.platform.windows import runner, units


class Folder(unittest.TestCase):
    def setUp(self):
        self.d = os.path.join(tempfile.mkdtemp(prefix="rp-winbedrock-"), "minecraft-bedrock")
        os.makedirs(self.d)
        self.addCleanup(shutil.rmtree, os.path.dirname(self.d), True)

    def props(self, text):
        with open(os.path.join(self.d, "server.properties"), "w") as f:
            f.write(text)

    def touch(self, name):
        open(os.path.join(self.d, name), "w").close()


class WhichProgram(Folder):
    def windows(self, runtime):
        return mock.patch.multiple(paths, WINDOWS=True, BEDROCK_PROGRAM="bedrock_server.exe"), \
            mock.patch.object(C, "runtime_of", return_value=runtime)

    def test_a_service_runs_windows_program(self):
        a, b = self.windows(None)
        with a, b:
            self.assertFalse(manager.bedrock_linux(self.d))
            self.assertEqual(manager.bedrock_program(self.d), "bedrock_server.exe")

    def test_docker_runs_linux_program(self):
        a, b = self.windows("docker")
        with a, b:
            self.assertTrue(manager.bedrock_linux(self.d))
            self.assertEqual(manager.bedrock_program(self.d), "bedrock_server")
            self.touch("bedrock_server.exe")
            self.assertFalse(manager.has_bedrock_program(self.d), "Windows' program doesn't run in Docker")
            self.touch("bedrock_server")
            self.assertTrue(manager.has_bedrock_program(self.d))

    def test_the_unused_program_goes(self):
        self.touch("bedrock_server")
        self.touch("bedrock_server.exe")
        a, b = self.windows("docker")
        with a, b, mock.patch.object(manager, "write_log"):
            manager._remove_other_bedrock_program(self.d)
        self.assertEqual(sorted(os.listdir(self.d)), ["bedrock_server"])

    def test_linux_panel_unchanged(self):
        with mock.patch.object(paths, "WINDOWS", False):
            self.assertTrue(manager.bedrock_linux(self.d))
            self.assertEqual(manager.bedrock_program(self.d), paths.BEDROCK_PROGRAM)


class Download(Folder):
    def test_linux_server_is_fetched_for_docker(self):
        asked, installed = [], []
        with mock.patch.multiple(paths, WINDOWS=True, BEDROCK_PROGRAM="bedrock_server.exe"), \
                mock.patch.object(updates, "bedrock_latest",
                                  lambda linux=None: asked.append(linux) or {"version": "1.26.70.3", "url": "u"}), \
                mock.patch.object(updates, "download_bedrock", lambda latest, staging, *a: installed.append(a) or "z"), \
                mock.patch.object(updates, "install_files", lambda d, z, *a, **k: installed.append((a, k))), \
                mock.patch.object(manager, "game_temp_dir", lambda d, prefix: tempfile.mkdtemp()), \
                mock.patch.object(manager, "remove_game_tree", lambda p: shutil.rmtree(p, True)), \
                mock.patch.object(manager, "write_log"):
            updates.fetch_bedrock(self.d, linux=True)
        self.assertEqual(asked, [True])
        self.assertEqual(installed[0], ("bedrock_server",))
        self.assertEqual(installed[1], ((None, "bedrock_server"), {}))

    def test_links_answer_gives_the_linux_download(self):
        data = {"result": {"links": [
            {"downloadType": "serverBedrockWindows",
             "downloadUrl": "https://www.minecraft.net/bedrockdedicatedserver/bin-win/bedrock-server-1.26.70.3.zip"},
            {"downloadType": "serverBedrockLinux",
             "downloadUrl": "https://www.minecraft.net/bedrockdedicatedserver/bin-linux/bedrock-server-1.26.70.3.zip"}]}}
        with mock.patch.object(updates, "_get", return_value=__import__("json").dumps(data).encode()), \
                mock.patch.object(paths, "WINDOWS", True):
            self.assertIn("bin-linux", updates.bedrock_latest(True)["url"])
            self.assertIn("bin-win", updates.bedrock_latest(False)["url"])


class Ports(Folder):
    def setUp(self):
        super().setUp()
        self.touch("bedrock_server")

    def test_nethernet(self):
        self.props("server-port=19140\nserver-udp-ports=203.0.113.7:19140:19140\n")
        self.assertEqual(modconfigs.publish_args(self.d), ["-p", "19140:19140/tcp", "-p", "19140:19140/udp",
                                                             "-p", "7551:7551/udp"])

    def test_a_range(self):
        self.props("server-port=19140\nserver-udp-ports=21200-21300\n")
        self.assertEqual(modconfigs.publish_args(self.d), ["-p", "19140:19140/tcp", "-p", "21200-21300:21200-21300/udp",
                                                             "-p", "7551:7551/udp"])

    def test_raknet(self):
        self.props("server-port=19140\nserver-portv6=19141\ntransport=raknet\n")
        self.assertEqual(modconfigs.publish_args(self.d), ["-p", "19140:19140/udp", "-p", "19141:19141/udp"])

    def test_7551_is_published(self):
        """Superman, BDS 1.26.71: a join by address gets Terracotta unless the PC's UDP 7551 reaches
        the container's; mapping another PC port (7552) to it didn't do."""
        self.props("server-port=19132\nserver-udp-ports=19132\n")
        self.assertIn("7551:7551/udp", " ".join(modconfigs.publish_args(self.d)))


class OnePerPC(unittest.TestCase):
    def check(self, others, server, run_as):
        with mock.patch.object(paths, "WINDOWS", True), \
                mock.patch.object(manager, "_bedrock_servers_here", return_value=others):
            manager.check_windows_bedrock(server, run_as)

    def test_the_only_bedrock_server_may_use_docker(self):
        self.check({}, "minecraft-docker", "docker")
        self.check({}, None, "docker")

    def test_not_beside_another_bedrock_server(self):
        with self.assertRaises(manager.ServerError) as e:
            self.check({"minecraft-bedrock": "service"}, "minecraft-docker", "docker")
        self.assertIn("7551", str(e.exception))
        self.assertIn("minecraft-bedrock", str(e.exception))

    def test_no_new_bedrock_beside_one_in_docker(self):
        with self.assertRaises(manager.ServerError) as e:
            self.check({"minecraft-docker": "docker"}, None, None)
        self.assertIn("minecraft-docker", str(e.exception))

    def test_services_beside_services_are_unchanged(self):
        self.check({"minecraft-bedrock": "service"}, None, None)

    def test_linux_has_no_limit(self):
        with mock.patch.object(paths, "WINDOWS", False), \
                mock.patch.object(manager, "_bedrock_servers_here", return_value={"minecraft-b": "docker"}):
            manager.check_windows_bedrock(None, "docker")


class Runner(Folder):
    def test_server_log_is_kept_for_bedrock_in_docker(self):
        with mock.patch.object(C, "on_windows", return_value=True):
            text = C.unit_text("docker", "minecraft-bedrock", self.d, 21, None, None, [], None, 25565, 25565,
                               edition="bedrock")
        p = runner.Program("minecraft-bedrock.service", units.parse(text), mock.Mock())
        log = p._console_log()
        self.assertIsNotNone(log)
        log.close()
        self.assertTrue(os.path.exists(os.path.join(self.d, "server.log")))
        self.assertFalse(p.bedrock, "Linux's program reads the console as UTF-8: no escaping")


if __name__ == "__main__":
    unittest.main()
