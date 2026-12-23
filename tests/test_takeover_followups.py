"""Containers managed in place, follow-ups (1.43): properties the container's environment writes
at every start, and memory and CPU from the container's cgroup when systemd has no scope for it."""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from core import host, takeover
from core.platform import fake
from core.platform.linux import containers as linux_rt

REC = {"id": "a" * 64, "runtime": "docker", "container": "mc", "folder": "/opt/minecraft-mc"}


class Locked(unittest.TestCase):
    def setUp(self):
        takeover._locked_cache.clear()

    def test_the_images_variables(self):
        env = {"MOTD": "Hi", "MODE": "creative", "DIFFICULTY": "hard", "EULA": "TRUE", "ENABLE_WHITELIST": "true",
               "CUSTOM_SERVER_PROPERTIES": "simulation-distance=6\nsome-mod-key=1"}
        self.assertEqual(takeover.locked_from_env(env),
                         {"motd": "MOTD", "gamemode": "MODE", "difficulty": "DIFFICULTY", "white-list": "ENABLE_WHITELIST",
                          "simulation-distance": "CUSTOM_SERVER_PROPERTIES", "some-mod-key": "CUSTOM_SERVER_PROPERTIES"})

    def test_switched_off_in_the_image(self):
        self.assertEqual(takeover.locked_from_env({"MOTD": "x", "SKIP_SERVER_PROPERTIES": "true"}), {})
        self.assertEqual(takeover.locked_from_env({"MOTD": "x", "OVERRIDE_SERVER_PROPERTIES": "FALSE"}), {})

    def test_the_mapping_is_the_images(self):
        self.assertEqual(takeover.IMAGE_PROPERTIES["level-name"], "LEVEL")
        self.assertEqual(takeover.IMAGE_PROPERTIES["server-port"], "SERVER_PORT")
        self.assertGreater(len(takeover.IMAGE_PROPERTIES), 70)

    def locked(self, env):
        with mock.patch.object(takeover, "record", return_value=REC), \
                mock.patch.object(takeover.rt, "inspect", return_value={"Config": {"Env": [f"{k}={v}" for k, v in env.items()]}}) as i:
            out = takeover.locked_properties("minecraft-mc")
            again = takeover.locked_properties("minecraft-mc")
        self.assertEqual(i.call_count, 1)                    # asked once a minute at most
        self.assertEqual(out, again)
        return out

    def test_read_from_the_container(self):
        self.assertEqual(self.locked({"MOTD": "Hello", "PATH": "/usr/bin"}), {"motd": "MOTD"})

    def test_other_servers_have_none(self):
        with mock.patch.object(takeover, "record", return_value=None):
            self.assertEqual(takeover.locked_properties("minecraft-java"), {})

    def test_a_change_is_refused_and_an_unchanged_value_passes(self):
        with mock.patch.object(takeover, "locked_properties", return_value={"motd": "MOTD", "gamemode": "MODE"}):
            takeover.check_properties("minecraft-mc", {"motd": "Hello", "pvp": "false"}, {"motd": "Hello", "pvp": "true"})
            with self.assertRaises(takeover.TakeoverError) as e:
                takeover.check_properties("minecraft-mc", {"motd": "Bye", "gamemode": "survival"},
                                          {"motd": "Hello", "gamemode": "creative"})
        self.assertIn("gamemode (MODE), motd (MOTD)", str(e.exception))


class CgroupUsage(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="rp-cgroup-")
        self.addCleanup(shutil.rmtree, self.root, True)
        p = mock.patch.object(linux_rt, "CGROUP_FS", self.root)
        p.start()
        self.addCleanup(p.stop)

    def make(self, rel, memory, usec):
        d = os.path.join(self.root, rel)
        os.makedirs(d)
        with open(os.path.join(d, "memory.current"), "w") as f:
            f.write(f"{memory}\n")
        with open(os.path.join(d, "cpu.stat"), "w") as f:
            f.write(f"usage_usec {usec}\nuser_usec 1\n")

    def test_systemd_scope(self):
        self.make(f"system.slice/docker-{'a' * 64}.scope", 1000, 5)
        self.assertEqual(linux_rt.cgroup_usage("docker", "a" * 64), (1000, 5000))

    def test_cgroupfs_driver(self):
        self.make(f"docker/{'b' * 64}", 2048, 7)
        self.assertEqual(linux_rt.cgroup_usage("docker", "b" * 64), (2048, 7000))
        self.make(f"libpod_parent/libpod-{'c' * 64}", 4096, 9)
        self.assertEqual(linux_rt.cgroup_usage("podman", "c" * 64), (4096, 9000))

    def test_cgroup_v1(self):
        for ctl, name, value in (("memory", "memory.usage_in_bytes", "5000"), ("cpuacct", "cpuacct.usage", "777")):
            d = os.path.join(self.root, ctl, "docker", "e" * 64)
            os.makedirs(d)
            with open(os.path.join(d, name), "w") as f:
                f.write(value + "\n")
        self.assertEqual(linux_rt.cgroup_usage("docker", "e" * 64), (5000, 777))

    def test_nothing_found_or_a_strange_id(self):
        self.assertIsNone(linux_rt.cgroup_usage("docker", "d" * 64))
        self.assertIsNone(linux_rt.cgroup_usage("docker", "../../etc"))


class Readings(unittest.TestCase):
    def show(self, scope_answer):
        text = ("Id=minecraft-mc.service\nActiveState=active\nMemoryCurrent=[not set]\nCPUUsageNSec=[not set]\n\n"
                + scope_answer)
        with mock.patch("core.containers.servers", return_value={}), \
                mock.patch.object(takeover, "scope_unit", return_value=f"docker-{'a' * 64}.scope"), \
                mock.patch.object(host.services, "show_many", return_value=text), \
                mock.patch.object(takeover, "usage", return_value=(3 * 1024 ** 3, 42_000)) as usage:
            row = host.systemctl_show(["minecraft-mc.service"], ("ActiveState", "MemoryCurrent", "CPUUsageNSec"))
        return row["minecraft-mc.service"], usage

    def test_without_a_scope_the_cgroup_answers(self):
        row, usage = self.show("")
        self.assertEqual(row["MemoryCurrent"], str(3 * 1024 ** 3))
        self.assertEqual(row["CPUUsageNSec"], "42000")
        usage.assert_called_once_with("minecraft-mc")

    def test_a_scope_with_numbers_wins(self):
        row, usage = self.show(f"Id=docker-{'a' * 64}.scope\nMemoryCurrent=123\nCPUUsageNSec=456\n")
        self.assertEqual((row["MemoryCurrent"], row["CPUUsageNSec"]), ("123", "456"))
        usage.assert_not_called()

    def test_the_fake_platform(self):
        fake.reset()
        fake.state.cgroups = {"x": (1, 2)}
        from core.platform.fake import containers as fake_rt
        self.assertEqual(fake_rt.cgroup_usage("docker", "x"), (1, 2))


if __name__ == "__main__":
    unittest.main()
