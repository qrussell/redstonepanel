"""1.43: servers that publish their ports instead of using the host's network: the panel image on
a network of its own (Docker Desktop on Windows, a NAS, Docker Desktop on a Mac without host
networking), and Docker servers on Windows panels. Docker is replaced by recorders."""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from core import containers, modconfigs, sleep, takeover
from core.platform import paths
from core.platform.container import _docker, services as image_services
from core.platform.windows import units as unitfile

IMAGE = "docker.io/library/eclipse-temurin:21-jre@sha256:" + "a" * 64


def unit(folder):
    return f"""[Service]
WorkingDirectory={folder}
ExecStartPre=/usr/bin/docker create --name minecraft-java --init --network host --user 25565:25565 --restart no -v {folder}:/data -w /data {IMAGE} java -Xms1G -Xmx1G -jar server.jar nogui
ExecStart=/usr/bin/docker start -a minecraft-java
"""


class Folder(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="rp-published-")
        self.addCleanup(shutil.rmtree, self.d, True)

    def write(self, rel, text):
        path = os.path.join(self.d, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)


class Published(Folder):
    def test_without_local_ports_rcon_and_maps_stay_inside(self):
        self.write("server.properties", "server-port=25570\nenable-rcon=true\nrcon.port=25580\n")
        self.write("plugins/Geyser-Spigot/config.yml", "bedrock:\n  port: 19140\n")
        self.write("config/bluemap/webserver.conf", "port: 8101\n")
        self.assertEqual(modconfigs.published(self.d, local=False), [("", 25570, "tcp"), ("", 19140, "udp")])
        self.assertEqual(modconfigs.publish_args(self.d, local=False),
                         ["-p", "25570:25570/tcp", "-p", "19140:19140/udp"])

    def test_with_local_ports(self):
        self.write("server.properties", "enable-rcon=true\n")
        self.assertEqual(modconfigs.published(self.d), [("", 25565, "tcp"), ("127.0.0.1", 25575, "tcp")])


class PanelNetwork(unittest.TestCase):
    def ask(self, mode, env=""):
        with mock.patch.object(paths, "NETWORK", env):
            return _docker.panel_network(data={"HostConfig": {"NetworkMode": mode}})

    def test_modes(self):
        self.assertIsNone(self.ask("host"))
        self.assertIsNone(self.ask("container:abc"))
        self.assertEqual(self.ask("default"), "bridge")
        self.assertEqual(self.ask("bridge"), "bridge")
        self.assertEqual(self.ask("redstonepanel_default"), "redstonepanel_default")

    def test_rp_network_decides(self):
        self.assertIsNone(self.ask("redstonepanel_default", env="host"))
        self.assertEqual(self.ask("host", env="mynet"), "mynet")

    def test_docker_not_answering_means_host_as_before(self):
        with mock.patch.object(paths, "NETWORK", ""), mock.patch.object(_docker, "inspect", return_value=None), \
                mock.patch.dict(_docker._network, {"value": "stale", "at": 0}):
            self.assertIsNone(_docker.panel_network(refresh=True))

    def test_address_on_the_panels_network(self):
        data = {"NetworkSettings": {"Networks": {"other": {"IPAddress": "10.9.0.4"},
                                                 "rp": {"IPAddress": "172.20.0.5"}}}}
        self.assertEqual(_docker.address_on("minecraft-java", "rp", data), "172.20.0.5")
        self.assertEqual(_docker.address_on("minecraft-java", "gone", data), "10.9.0.4")
        self.assertIsNone(_docker.address_on("minecraft-java", "rp", {}))


class CreateOptions(Folder):
    def args(self, network):
        spec = unitfile.parse(unit(self.d))
        with mock.patch.object(_docker, "panel_network", return_value=network), \
                mock.patch.object(image_services, "_limits", return_value=(None, None)), \
                mock.patch.object(image_services, "_policy", return_value="on-failure"):
            return image_services._create_args("minecraft-java.service", spec)

    def test_host_networking_unchanged(self):
        args = self.args(None)
        self.assertEqual(args[args.index("--network") + 1], "host")
        self.assertNotIn("-p", args)

    def test_on_the_panels_network_with_ports_read_at_this_start(self):
        self.write("server.properties", "server-port=25599\nenable-rcon=true\nrcon.port=25600\n")
        args = self.args("redstonepanel_default")
        self.assertEqual(args[args.index("--network") + 1], "redstonepanel_default")
        self.assertIn("25599:25599/tcp", args)
        self.assertNotIn("25600:25600/tcp", " ".join(args))          # RCON: the panel reaches the container
        self.assertLess(args.index("25599:25599/tcp"), args.index(IMAGE))
        self.write("server.properties", "server-port=25601\n")
        self.assertIn("25601:25601/tcp", self.args("redstonepanel_default"))


class Rcon(Folder):
    def test_host_networking_is_127(self):
        with mock.patch.object(containers, "image_only", return_value=True), \
                mock.patch.object(_docker, "panel_network", return_value=None):
            self.assertEqual(takeover.rcon_host(self.d), "127.0.0.1")

    def test_on_a_network_the_containers_address(self):
        folder = os.path.join(self.d, "minecraft-java")
        os.makedirs(folder)
        with mock.patch.object(containers, "image_only", return_value=True), \
                mock.patch.object(containers, "runtime_of", return_value="docker"), \
                mock.patch.object(_docker, "panel_network", return_value="rp"), \
                mock.patch.object(_docker, "address_on", return_value="172.20.0.5") as addr:
            self.assertEqual(takeover.rcon_host(folder + os.sep), "172.20.0.5")
        addr.assert_called_once_with("minecraft-java", "rp")

    def test_native_panels_unchanged(self):
        with mock.patch.object(containers, "image_only", return_value=False):
            self.assertEqual(takeover.rcon_host(self.d), "127.0.0.1")


class Sleep(unittest.TestCase):
    def test_refused_where_ports_are_published(self):
        with mock.patch.object(containers, "publishes", return_value=True):
            self.assertIn("host's network", sleep.why_not("minecraft-java"))

    def test_windows_services_still_sleep(self):
        with mock.patch.object(containers, "on_windows", return_value=True), \
                mock.patch.object(containers, "runtime_of", return_value=None):
            self.assertFalse(containers.publishes("minecraft-java"))
        with mock.patch.object(containers, "on_windows", return_value=True), \
                mock.patch.object(containers, "runtime_of", return_value="docker"):
            self.assertTrue(containers.publishes("minecraft-java"))

    def test_linux_panels_never(self):
        with mock.patch.object(containers, "on_windows", return_value=False), \
                mock.patch.object(containers, "image_only", return_value=False):
            self.assertFalse(containers.published_ports())


if __name__ == "__main__":
    unittest.main()
