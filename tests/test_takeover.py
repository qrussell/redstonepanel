"""1.43: a Minecraft container managed in place, and handed back (core/takeover.py).

Runs on the fake platform: no Docker is needed. Superman and packaging/test/ check the real thing.
"""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from core import bootstart, containers as C, dockerimport as D, manager, perf, platform, takeover as T
from core.platform import fake, paths
from tests.test_dockerimport import CID, itzg

TMP = tempfile.gettempdir()


@unittest.skipIf(os.name == "nt", "managing a container in place is for Linux panels")
class Base(unittest.TestCase):
    def setUp(self):
        platform.use("fake")
        self.addCleanup(platform.use)
        fake.reset()
        self.dir = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.servers = os.path.join(self.dir, "opt")
        self.units = os.path.join(self.dir, "units")
        self.source = os.path.join(self.dir, "volumes", "mc-data", "_data")
        for d in (self.servers, self.units, self.source):
            os.makedirs(d)
        with open(os.path.join(self.source, "server.properties"), "w") as f:
            f.write("server-port=25565\nrcon.port=25575\n")
        fake.state.runtimes["docker"] = {"installed": True, "running": True, "version": "29.1.3"}
        C._info_cache.update(at=0, value=None)
        self.logs, self.removed = [], []
        for p in (mock.patch.object(T, "RECORD_DIR", os.path.join(self.dir, "adopted")),
                  mock.patch.object(D, "RECORDS", os.path.join(self.dir, "imported.json")),
                  mock.patch.object(T, "_wait_active", lambda n: True),
                  mock.patch.object(paths, "SYSTEM", "linux"),
                  mock.patch.object(paths, "UNIT_DIR", self.units),
                  mock.patch.object(C, "supported_machine", lambda: True),
                  mock.patch.object(manager, "write_log", self.logs.append),
                  mock.patch.object(manager, "servers_root", lambda: self.servers),
                  mock.patch.object(manager, "_made_servers_root", lambda: self.servers),
                  mock.patch.object(manager, "_unit_path", lambda n: os.path.join(self.units, n + ".service")),
                  mock.patch.object(manager, "remove_server", lambda n, keep_world, note=None: self.removed.append((n, keep_world))),
                  mock.patch.object(T, "_owner", lambda src: ("qrussell", 1000)),
                  mock.patch.object(bootstart, "remember", lambda *a: None),
                  mock.patch.object(bootstart, "apply", lambda *a: None)):
            p.start()
            self.addCleanup(p.stop)

    def add(self, **kw):
        c = itzg(mounts=[{"Type": "volume", "Name": "mc-data", "Source": self.source, "Destination": "/data"}], **kw)
        fake.state.found[("docker", c["Name"].lstrip("/"))] = c
        fake.state.found_files["mc-data"] = {"server.properties": "server-port=25565\n"}
        return c


class Checks(Base):
    def test_listed_with_can_manage(self):
        self.add()
        row = T.scan_rows()["containers"][0]
        self.assertTrue(row["can_manage"], row["why_manage"])

    def test_refusals(self):
        c = self.add()
        _, info = D._find("docker", CID)
        with mock.patch.object(paths, "SYSTEM", "container"):
            self.assertIn("Linux panels", T.why_not("docker", c, info))
        with mock.patch.object(T, "_owner", lambda s: ("root", 0)):
            self.assertIn("root", T.why_not("docker", c, info))
        with mock.patch.object(T, "_owner", lambda s: (None, 1000)):
            self.assertIn("user ID 1000", T.why_not("docker", c, info))
        fake.state.security_options = ["name=seccomp", "name=userns"]
        self.assertIn("userns", T.why_not("docker", c, info))

    def test_bedrock_refused(self):
        c = self.add()
        c["Config"]["Image"] = "itzg/minecraft-bedrock-server"
        _, info = D._find("docker", CID)
        self.assertIn("Bedrock", T.why_not("docker", c, info))


class Manage(Base):
    def test_takes_over_in_place_and_undo_hands_back(self):
        self.add()
        out = T.manage("docker", CID, actor="admin")
        name = out["name"]
        self.assertEqual(name, "minecraft-survival")
        folder = os.path.join(self.servers, name)
        self.assertEqual(out["folder"], folder)
        rec = T.record(name)
        self.assertEqual((rec["source"], rec["policy_before"], rec["user"], rec["published"]),
                         (os.path.realpath(self.source), "unless-stopped", "qrussell", [25570]))
        with open(os.path.join(self.units, name + ".service")) as f:
            unit = f.read()
        self.assertIn(f"ExecStart={paths.DOCKER} start -a {CID}", unit)
        self.assertIn(f"ExecStop={paths.DOCKER} stop -t 90 {CID}", unit)
        self.assertIn(f"WorkingDirectory={folder}", unit)
        self.assertNotIn("create", unit)
        mount = T.mount_unit(folder)
        with open(os.path.join(self.units, mount)) as f:
            text = f.read()
        self.assertIn(f"What={os.path.realpath(self.source)}", text)
        self.assertIn(f"Where={folder}", text)
        self.assertIn(("containers.stop", "docker", CID), fake.calls)
        self.assertIn(("containers.update_restart", "docker", CID, "no"), fake.calls)
        self.assertIn(("services.start", name), fake.calls)
        # What the rest of the panel sees
        self.assertEqual(manager.launch(name)["runtime"], "adopted")
        self.assertIn(25570, T.published_ports())
        self.assertEqual(manager.server_run_as(name), "qrussell")
        self.assertEqual(C.limit_unit(name), f"docker-{CID}.scope")
        with self.assertRaises(manager.ServerError) as e:
            manager._write_unit(name, folder, "java")
        self.assertIn("TYPE or VERSION", str(e.exception))
        # Undo
        fake.calls.clear()
        T.undo(name, actor="admin")
        self.assertEqual(self.removed, [(name, True)])
        self.assertIn(("containers.update_restart", "docker", CID, "unless-stopped"), fake.calls)
        self.assertIsNone(T.record(name))
        self.assertFalse(os.path.exists(os.path.join(self.units, mount)))
        self.assertTrue(os.path.isfile(os.path.join(self.source, "server.properties")), "the data is never touched")

    def test_failed_start_hands_it_back(self):
        self.add()
        with mock.patch.object(T, "_wait_active", lambda n: False):
            with self.assertRaises(T.TakeoverError):
                T.manage("docker", CID)
        self.assertEqual(T.servers(), {})
        self.assertIn(("containers.start", "docker", CID), fake.calls)          # it was running
        self.assertIn(("containers.update_restart", "docker", CID, "unless-stopped"), fake.calls)

    def test_limits_go_on_the_container(self):
        self.add()
        name = T.manage("docker", CID)["name"]
        perf._apply_limits(name, {"memory": 4 * 1024 ** 3, "cpu": 2.0}, None, True)
        self.assertIn(("containers.update_limits", "docker", CID, 4 * 1024 ** 3, 2.0), fake.calls)

    def test_rcon_host_is_the_containers_address(self):
        c = self.add()
        name = T.manage("docker", CID)["name"]
        c["NetworkSettings"]["Networks"] = {"mc_default": {"IPAddress": "172.18.0.5"}}
        with mock.patch.object(T.rt, "inspect", lambda r, i: c):
            self.assertEqual(T.rcon_host(os.path.join(self.servers, name)), "172.18.0.5")
        self.assertEqual(T.rcon_host("/opt/minecraft-other"), "127.0.0.1")

    def test_compose_replacement_is_attached_again(self):
        c = self.add(labels={"com.docker.compose.project": "mc", "com.docker.compose.service": "survival"})
        name = T.manage("docker", CID)["name"]
        new_id = "b" * 64
        fake.state.found.pop(("docker", "survival"))
        fresh = itzg(cid=new_id, mounts=c["Mounts"], labels=c["Config"]["Labels"], restart="unless-stopped")
        fake.state.found[("docker", "survival")] = fresh
        with mock.patch.object(T.rt, "inspect", lambda r, i: None if i == CID else fresh):
            self.assertEqual(T.watch(), [name])
        self.assertEqual(T.record(name)["id"], new_id)
        with open(os.path.join(self.units, name + ".service")) as f:
            self.assertIn(f"start -a {new_id}", f.read())
        self.assertIn(("containers.update_restart", "docker", new_id, "no"), fake.calls)

    def test_gone_without_replacement_needs_attention(self):
        self.add()
        name = T.manage("docker", CID)["name"]
        fake.state.found.clear()
        with mock.patch.object(T.rt, "inspect", lambda r, i: None):
            self.assertEqual(T.watch(), [])
        self.assertTrue(any("Needs attention" in line and name in line for line in self.logs))

    def test_escape(self):
        self.assertEqual(T._escape_path("/opt/minecraft-survival"), "opt-minecraft\\x2dsurvival")
        self.assertEqual(T.mount_unit("/srv/mc_1/a.b"), "srv-mc_1-a.b.mount")


if __name__ == "__main__":
    unittest.main()


class Risks(Base):
    """docs/design/docker.md, Security: a privileged container, or one with the runtime's socket
    mounted in, can be managed in place, and its Security card says so (core/security.py)."""

    def test_risks_of(self):
        sock = {"Type": "bind", "Source": "/var/run/docker.sock", "Destination": "/var/run/docker.sock"}
        data = {"Type": "volume", "Source": "/var/lib/docker/volumes/mc/_data", "Destination": "/data"}
        self.assertEqual(T.risks_of(itzg(mounts=[data])), [])
        c = itzg(mounts=[data])
        c["HostConfig"]["Privileged"] = True
        self.assertEqual(T.risks_of(c), ["privileged"])
        self.assertEqual(T.risks_of(itzg(mounts=[data, sock])), ["socket"])
        for source in ("/run/podman/podman.sock", "/run", "/var/run", "/"):
            self.assertEqual(T.risks_of(itzg(mounts=[data, {"Type": "bind", "Source": source, "Destination": "/host"}])),
                             ["socket"], source)
        # a named volume isn't the host's socket, whatever it is called inside
        self.assertEqual(T.risks_of(itzg(mounts=[{"Type": "volume", "Source": "/var/lib/docker/volumes/x/_data",
                                                   "Destination": "/var/run"}])), [])
        c = itzg(mounts=[data])
        c["HostConfig"].update(Privileged=True, Binds=["/var/run/docker.sock:/var/run/docker.sock:ro"])
        self.assertEqual(T.risks_of(c), ["privileged", "socket"])

    def test_recorded_at_takeover_and_read_again_live(self):
        c = self.add()
        c["HostConfig"]["Privileged"] = True
        name = T.manage("docker", CID)["name"]
        self.assertEqual(T.record(name)["risks"], ["privileged"])
        # the runtime answers: its answer wins (the container was recreated without it)
        live = itzg()
        with mock.patch.object(T.rt, "inspect", lambda runtime, cid, timeout=30: live):
            self.assertEqual(T.risks(name), [])
        # the runtime doesn't answer: what was seen at takeover
        with mock.patch.object(T.rt, "inspect", lambda runtime, cid, timeout=30: None):
            self.assertEqual(T.risks(name), ["privileged"])
        self.assertIsNone(T.risks("minecraft-other"))
