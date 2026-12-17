"""1.42: Minecraft containers the panel didn't make, found and imported (core/dockerimport.py).

Runs on the fake platform: no Docker or Podman is needed. packaging/test/test-import.sh checks the
real thing with Docker.
"""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from core import containers as C
from core import dockerimport as D
from core import manager, platform
from core.platform import fake

TMP = tempfile.gettempdir()
CID = "a" * 64


def itzg(cid=CID, name="survival", volume="mc-data", running=True, env=None, labels=None, ports=None,
         network="bridge", mounts=None, restart="unless-stopped"):
    return {"Id": cid, "Name": "/" + name,
            "Config": {"Image": "itzg/minecraft-server:latest", "Labels": labels or {},
                       "Env": env if env is not None else ["EULA=TRUE", "TYPE=PAPER", "VERSION=1.21.4", "PAPER_BUILD=130"]},
            "State": {"Running": running, "Status": "running" if running else "exited"},
            "HostConfig": {"NetworkMode": network, "RestartPolicy": {"Name": restart}},
            "NetworkSettings": {"Ports": ports if ports is not None else {"25565/tcp": [{"HostIp": "0.0.0.0", "HostPort": "25570"}]}},
            "Mounts": mounts if mounts is not None else
            [{"Type": "volume", "Name": volume, "Source": f"/var/lib/docker/volumes/{volume}/_data", "Destination": "/data"}]}


class Base(unittest.TestCase):
    def setUp(self):
        platform.use("fake")
        self.addCleanup(platform.use)
        fake.reset()
        self.dir = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.servers = os.path.join(self.dir, "servers")
        os.makedirs(self.servers)
        fake.state.runtimes["docker"] = {"installed": True, "running": True, "version": "29.1.3"}
        C._info_cache.update(at=0, value=None)
        self.logs = []
        for p in (mock.patch.object(D, "RECORDS", os.path.join(self.dir, "containers", "imported.json")),
                  mock.patch.object(C, "supported_machine", lambda: True),
                  mock.patch.object(C, "_log", self.logs.append),
                  mock.patch.object(manager, "write_log", self.logs.append),
                  mock.patch.object(manager, "servers_root", lambda: self.servers),
                  mock.patch.object(manager, "_made_servers_root", lambda: self.servers),
                  mock.patch.object(manager, "ensure_minecraft_user", lambda d: None),
                  mock.patch.object(D.system, "give_to_game_account", lambda d: None),
                  mock.patch.object(D, "START_WAIT", 2)):
            p.start()
            self.addCleanup(p.stop)

    def add(self, c, files=None, runtime="docker"):
        fake.state.found[(runtime, c["Name"].lstrip("/"))] = c
        for m in c["Mounts"]:
            fake.state.found_files[m.get("Name") or m.get("Source")] = files if files is not None else {
                "server.properties": "server-port=25565\nlevel-name=world\n", "world/level.dat": "x" * 100}
        return c


class Scan(Base):
    def test_lists_minecraft_containers_with_their_port_and_compose(self):
        self.add(itzg(labels={"com.docker.compose.project": "mc", "com.docker.compose.service": "survival"}))
        out = D.scan()
        self.assertEqual(len(out["containers"]), 1)
        c = out["containers"][0]
        self.assertEqual((c["name"], c["edition"], c["type"], c["version"], c["port"], c["world"]),
                         ("survival", "Java", "Paper", "1.21.4", 25570, "world"))
        self.assertEqual(c["compose"]["project"], "mc")
        self.assertEqual(c["data"], {"type": "volume", "volume": "mc-data", "folder": None, "at": "/data"})
        self.assertTrue(c["can_import"])

    def test_skips_the_panels_own_and_other_images(self):
        self.add(itzg(cid="b" * 64, name="minecraft-x", labels={"redstonepanel.server": "minecraft-x"}))
        other = itzg(cid="c" * 64, name="nginx", env=[], mounts=[])
        other["Config"]["Image"] = "nginx:latest"
        self.add(other)
        self.assertEqual(D.scan()["containers"], [])

    def test_refusals_say_why(self):
        self.add(itzg(cid="d" * 64, name="nodata", mounts=[]))
        self.add(itzg(cid="e" * 64, name="swarm", volume="v2", labels={"com.docker.swarm.service.id": "x"}))
        rows = {c["name"]: c for c in D.scan()["containers"]}
        self.assertFalse(rows["nodata"]["can_import"])
        self.assertIn("mounted folder or volume", rows["nodata"]["why"])
        self.assertIn("Swarm", rows["swarm"]["why"])

    def test_host_network_uses_the_servers_own_port(self):
        self.add(itzg(network="host", ports={}), files={"server.properties": "server-port=25599\n"})
        self.assertEqual(D.scan()["containers"][0]["port"], 25599)

    def test_imported_ones_move_to_their_own_list(self):
        self.add(itzg())
        D._save_record(CID, {"name": "survival", "runtime": "docker", "server": "minecraft-survival", "at": 5})
        out = D.scan()
        self.assertEqual(out["containers"], [])
        self.assertEqual(out["imported"][0]["server"], "minecraft-survival")

    def test_podman_note(self):
        fake.state.runtimes["podman"] = {"installed": True, "running": True, "version": "4.9.3"}
        C._info_cache.update(at=0, value=None)
        self.assertTrue(any("rootless" in n for n in D.scan()["notes"]))

    def test_preview_size_and_space(self):
        self.add(itzg())
        p = D.preview("docker", CID[:12])
        self.assertEqual(p["size"], len("server-port=25565\nlevel-name=world\n") + 100)
        self.assertTrue(p["enough"])

    def test_only_listed_ids(self):
        self.add(itzg())
        for bad in ("survival", "../x", "", "f" * 64):
            with self.assertRaises(D.ContainerImportError):
                D.preview("docker", bad)
        with self.assertRaises(D.ContainerImportError):
            D.preview("lxc", CID)


@unittest.skipIf(os.name == "nt", "imports run on Linux panels and the panel image")
class Import(Base):
    def setUp(self):
        super().setUp()
        self.placed = []

        def transferred(root, edition, prefer_name=None, java=None, start=True, on_placed=None, run_as=None, **kw):
            dest = os.path.join(self.servers, prefer_name)
            os.rename(root, dest)
            on_placed(prefer_name)
            self.placed.append({"root": dest, "edition": edition, "java": java, "run_as": run_as,
                                "props": manager.read_properties(dest)})
            return {"name": prefer_name, "port": 25570, "old_port": None, "renamed": False}

        def install(d, loader, version=None, build=None, container=None, **kw):
            self.installs.append((loader, version, build, container))
            with open(os.path.join(d, "server.jar"), "w") as f:
                f.write("jar")
            return {"loader": loader, "minecraft": version}, "image:21" if container else "/usr/bin/java"

        self.installs = []
        self.up = True
        for p in (mock.patch.object(manager, "import_transferred", transferred),
                  mock.patch.object(manager, "_install_java", install),
                  mock.patch.object(manager, "game_temp_dir", lambda d, prefix: tempfile.mkdtemp(prefix=prefix, dir=d)),
                  mock.patch.object(manager, "discard_server", lambda n: self.discarded.append(n)),
                  mock.patch.object(D, "_wait_up", lambda n: self.up)):
            p.start()
            self.addCleanup(p.stop)
        self.discarded = []

    def run_import(self, c, run_as=None):
        found, info = D._find("docker", c["Id"])
        return D.do_import("docker", found, info, run_as, "admin")

    def test_copies_installs_starts_and_sets_restart_policy(self):
        c = self.add(itzg(), files={"server.properties": "server-port=25565\n", "world/level.dat": "w",
                                    "escape": ("link", "/etc/shadow"), "inside": ("link", "world/level.dat")})
        out = self.run_import(c, run_as="docker")
        self.assertEqual(out["server"], "minecraft-survival")
        placed = self.placed[0]
        self.assertEqual(placed["props"]["server-port"], "25570")          # the published port
        self.assertEqual((placed["java"], placed["run_as"]), ("image:21", "docker"))
        self.assertEqual(self.installs, [("paper", "1.21.4", "130", "docker")])
        self.assertFalse(os.path.lexists(os.path.join(placed["root"], "escape")))
        self.assertTrue(os.path.islink(os.path.join(placed["root"], "inside")))
        self.assertTrue(os.path.isfile(os.path.join(placed["root"], "server.jar")))
        self.assertIn(("containers.stop", "docker", CID), fake.calls)
        self.assertIn(("containers.update_restart", "docker", CID, "no"), fake.calls)
        rec = D._records()[CID]
        self.assertEqual((rec["server"], rec["policy_before"], rec["policy_set"]),
                         ("minecraft-survival", "unless-stopped", True))
        self.assertTrue(any("link" in n for n in out["notes"]))
        self.assertTrue(any("kept" in n for n in out["notes"]))

    def test_install_failure_restarts_the_container_and_leaves_nothing(self):
        c = self.add(itzg())
        with mock.patch.object(manager, "_install_java", side_effect=manager.ServerError("no download")):
            with self.assertRaises(manager.ServerError):
                self.run_import(c)
        self.assertIn(("containers.start", "docker", CID), fake.calls)
        self.assertEqual([n for n in os.listdir(self.servers)], [])
        self.assertEqual(D._records(), {})
        self.assertNotIn("containers.update_restart", [x[0] for x in fake.calls])

    def test_not_up_discards_the_new_server(self):
        c = self.add(itzg())
        self.up = False
        with self.assertRaises(D.ContainerImportError):
            self.run_import(c)
        self.assertEqual(self.discarded, ["minecraft-survival"])
        self.assertIn(("containers.start", "docker", CID), fake.calls)

    def test_stopped_container_isnt_started_after_a_failure(self):
        c = self.add(itzg(running=False), files={"world/level.dat": "w"})       # no server.properties
        with self.assertRaises(D.ContainerImportError):
            self.run_import(c)
        self.assertNotIn("containers.start", [x[0] for x in fake.calls])

    def test_policy_refused_is_a_note(self):
        c = self.add(itzg())
        fake.state.found_policy_error = "unknown flag: --restart"
        out = self.run_import(c)
        self.assertFalse(D._records()[CID]["policy_set"])
        self.assertTrue(any("restart policy" in n for n in out["notes"]))

    def test_version_from_the_jar_when_latest(self):
        c = self.add(itzg(env=["EULA=TRUE", "TYPE=VANILLA", "VERSION=LATEST"]),
                     files={"server.properties": "", "minecraft_server.1.21.11.jar": "j"})
        with mock.patch.object(D.javaservers, "sniff_jar", return_value={"loader": "vanilla", "minecraft": "1.21.11"}):
            self.run_import(c)
        self.assertEqual(self.installs, [("vanilla", "1.21.11", None, None)])

    def test_unknown_type_refused(self):
        c = self.add(itzg(env=["EULA=TRUE", "TYPE=MOHIST", "VERSION=1.20.1"]))
        with self.assertRaises(D.ContainerImportError) as e:
            self.run_import(c)
        self.assertIn("MOHIST", str(e.exception))

    def test_name(self):
        self.assertEqual(D._prefer_name("survival"), "minecraft-survival")
        self.assertEqual(D._prefer_name("minecraft"), "minecraft-imported")
        self.assertEqual(D._prefer_name("Minecraft_Creative 2"), "minecraft-creative-2")


class StartImport(Base):
    def test_checks_before_starting(self):
        self.add(itzg())
        with self.assertRaises(D.ContainerImportError):
            D.start_import("docker", CID, run_as="lxc")
        with self.assertRaises(D.ContainerImportError):
            D.start_import("docker", CID, run_as="podman")              # not installed

    def test_panel_image_runs_it_in_docker(self):
        self.add(itzg())
        with mock.patch.object(C, "image_only", lambda: True), \
                mock.patch.object(D, "_run") as run:
            job = D.start_import("docker", CID, run_as="service")
        self.assertEqual(job["state"], "running")
        self.assertEqual(run.call_args[0][3], "docker")
        D._job.clear()

    def test_bedrock_refused_in_panel_image(self):
        c = itzg(name="bedrock", volume="bv", env=["EULA=TRUE"])
        c["Config"]["Image"] = "itzg/minecraft-bedrock-server"
        self.add(c)
        with mock.patch.object(C, "image_only", lambda: True):
            row = D.scan()["containers"][0]
        self.assertEqual(row["edition"], "Bedrock")
        self.assertFalse(row["can_import"])


class ImageHelper(unittest.TestCase):
    """The panel in Docker reads a found container's data through a helper container."""
    def test_helper_mounts_volume_read_only_and_translates_the_copy(self):
        from core.platform.container import _docker, containers as cc
        rows = [{"Type": "volume", "Name": "redstonepanel-data", "Source": "/x", "Destination": "/var/lib/redstonepanel"}]
        with mock.patch.object(_docker, "inspect", return_value={"Image": "sha256:" + "1" * 64}), \
                mock.patch.object(_docker, "mounts", return_value=rows), \
                mock.patch.object(_docker, "run") as run:
            run.return_value = mock.Mock(returncode=0, stdout="", stderr="")
            cc.copy_mount("docker", {"Type": "volume", "Name": "mc-data", "Destination": "/data"},
                          "/var/lib/redstonepanel/servers/.rp-import-1")
        args = run.call_args[0][0]
        self.assertIn("type=volume,source=mc-data,target=/from,readonly", args)
        self.assertIn("type=volume,source=redstonepanel-data,target=/to,volume-subpath=servers/.rp-import-1", args)
        self.assertEqual(args[args.index("--network") + 1], "none")
        self.assertEqual(args[-5:], ["--entrypoint", "sh", "sha256:" + "1" * 64, "-c", "cp -a /from/. /to/"])


class Routes(unittest.TestCase):
    def test_cluster_api(self):
        from core import cluster
        self.assertGreaterEqual(cluster.CLUSTER_API, cluster.IMPORT_API)
        self.assertTrue(cluster.path_allowed("POST", "/api/containers/found/import"))
        self.assertTrue(cluster.path_allowed("GET", "/api/containers/found/job"))
        self.assertFalse(cluster.path_allowed("DELETE", "/api/containers/found"))


if __name__ == "__main__":
    unittest.main()
