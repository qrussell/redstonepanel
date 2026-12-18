"""Update now for the panel image (1.41.1): core/platform/container/imageupdate.py."""
import json
import os
import tempfile
import unittest
from unittest import mock

from core.platform.container import imageupdate as IU

IMG = "ghcr.io/qrussell/redstonepanel"
IMAGE_ENV = ["PATH=/usr/local/sbin:/usr/bin", "RP_PLATFORM=container", "RP_VERSION=1.41.0"]


def old_container(**host):
    return {
        "Id": "abc123def4567890",
        "Name": "/redstonepanel",
        "Image": "sha256:old",
        "Config": {
            "Hostname": "abc123def456", "Image": f"{IMG}:1",
            "Env": IMAGE_ENV + ["RP_SELF=redstonepanel", "TZ=Europe/London"],
            "Cmd": None, "Entrypoint": ["/usr/bin/tini", "--", "/usr/bin/python3", "/usr/share/redstonepanel/run.py"],
            "Labels": {"org.opencontainers.image.version": "1.41.0",
                       "com.docker.compose.project": "redstonepanel",
                       "com.docker.compose.service": "redstonepanel"},
            "WorkingDir": "/", "User": "",
        },
        "HostConfig": dict({"NetworkMode": "host", "RestartPolicy": {"Name": "unless-stopped"},
                            "Binds": ["redstonepanel:/var/lib/redstonepanel:rw",
                                      "/var/run/docker.sock:/var/run/docker.sock:rw"]}, **host),
        "NetworkSettings": {"Networks": {"host": {}}},
    }


OLD_IMAGE = {"Config": {"Env": IMAGE_ENV, "Entrypoint": old_container()["Config"]["Entrypoint"],
                        "Labels": {"org.opencontainers.image.version": "1.41.0"}, "WorkingDir": "/"}}


class Versions(unittest.TestCase):
    def test_release_tag(self):
        self.assertEqual(IU.parse_release({"tag_name": "v1.41.1"}), "1.41.1")
        self.assertIsNone(IU.parse_release({"tag_name": "v1.42.0", "prerelease": True}))
        self.assertIsNone(IU.parse_release({"tag_name": "nightly"}))

    def test_newer_and_cache(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(IU.paths, "DATA_DIR", d):
            calls = []

            def fetch():
                calls.append(1)
                return {"tag_name": "v1.41.1"}
            self.assertEqual(IU.newer("1.41.0", fetch=fetch), "1.41.1")
            self.assertIsNone(IU.newer("1.41.1", fetch=fetch))         # from the saved answer
            self.assertIsNone(IU.newer("1.42.0", fetch=fetch))
            self.assertIsNone(IU.newer("dev", fetch=fetch))
            self.assertEqual(len(calls), 1)
            IU.latest(refresh=True, fetch=fetch)
            self.assertEqual(len(calls), 2)

    def test_offline_check_keeps_the_saved_answer(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(IU.paths, "DATA_DIR", d):
            def broken():
                raise OSError("no network")
            self.assertIsNone(IU.newer("1.41.0", fetch=broken))
            with self.assertRaises(IU.Problem):
                IU.latest(refresh=True, fetch=broken)

    def test_target_ref(self):
        self.assertEqual(IU.target_ref(f"{IMG}:1", "1.41.1"), f"{IMG}:1")
        self.assertEqual(IU.target_ref(f"{IMG}:1.40", "1.41.1"), f"{IMG}:1.41")
        self.assertEqual(IU.target_ref(f"{IMG}:1.41.0", "1.41.1"), f"{IMG}:1.41.1")
        self.assertEqual(IU.target_ref(f"{IMG}:latest", "1.41.1"), f"{IMG}:latest")
        self.assertEqual(IU.target_ref(IMG, "1.41.1"), f"{IMG}:1.41.1")
        self.assertEqual(IU.target_ref(f"{IMG}@sha256:abc", "1.41.1"), f"{IMG}:1.41.1")
        self.assertEqual(IU.target_ref("localhost:5000/rp:1.41.0", "1.41.1"), "localhost:5000/rp:1.41.1")


class CreateBody(unittest.TestCase):
    def test_keeps_what_the_admin_set_and_drops_the_old_images(self):
        b = IU.create_body(old_container(), OLD_IMAGE, f"{IMG}:1")
        self.assertEqual(b["Image"], f"{IMG}:1")
        self.assertEqual(b["Env"], ["RP_SELF=redstonepanel", "TZ=Europe/London"])   # no old RP_VERSION
        self.assertNotIn("Entrypoint", b)
        self.assertNotIn("Cmd", b)
        self.assertEqual(b["Labels"], {"com.docker.compose.project": "redstonepanel",
                                       "com.docker.compose.service": "redstonepanel"})
        self.assertEqual(b["HostConfig"]["NetworkMode"], "host")
        self.assertEqual(b["HostConfig"]["RestartPolicy"], {"Name": "unless-stopped"})
        self.assertIn("redstonepanel:/var/lib/redstonepanel:rw", b["HostConfig"]["Binds"])
        self.assertNotIn("Hostname", b)                  # Docker refuses one with host networking
        self.assertNotIn("NetworkingConfig", b)
        self.assertNotIn("WorkingDir", b)

    def test_bridge_network_and_own_host_name(self):
        old = old_container(NetworkMode="rpnet")
        old["Config"]["Hostname"] = "panel"
        old["NetworkSettings"]["Networks"] = {"rpnet": {"Aliases": ["redstonepanel", "abc123def456"]}}
        b = IU.create_body(old, OLD_IMAGE, f"{IMG}:1")
        self.assertEqual(b["Hostname"], "panel")
        self.assertEqual(b["NetworkingConfig"], {"EndpointsConfig": {"rpnet": {"Aliases": ["redstonepanel"]}}})

    def test_passes_the_mac_socket_filter(self):
        from core import sockfilter
        old = old_container(Binds=["redstonepanel:/var/lib/redstonepanel:rw", "redstonepanel-socket:/run/rp-docker:rw"],
                            Privileged=False, CapAdd=None, Devices=[], CgroupnsMode="private", SecurityOpt=None)
        sockfilter.check_create(json.dumps(IU.create_body(old, OLD_IMAGE, f"{IMG}:1")).encode())


class Helper(unittest.TestCase):
    def run_helper(self, start_ok=True, running=True):
        calls = []

        def api(method, path, body=None, timeout=120, ok=None):
            calls.append((method, path.split("?")[0], path))
            if method == "GET" and path.startswith("/containers/abc123def4567890/json"):
                return old_container()
            if method == "GET" and path.startswith("/images/"):
                return OLD_IMAGE
            if method == "POST" and path.startswith("/containers/create"):
                return {"Id": "new999"}
            if method == "POST" and path == "/containers/new999/start" and not start_ok:
                raise IU.Problem("Docker refused POST /containers/new999/start: port in use")
            if method == "GET" and path.startswith("/containers/new999/json"):
                return {"State": {"Running": running, "ExitCode": 0 if running else 1}}
            return None
        with tempfile.TemporaryDirectory() as d, \
                mock.patch("core.selfupdate.STATE_FILE", os.path.join(d, "upgrade.json")), \
                mock.patch("core.selfupdate.LOG_FILE", os.path.join(d, "upgrade.log")), \
                mock.patch("core.selfupdate.DATA_DIR", d), \
                mock.patch.object(IU, "api", api), mock.patch.object(IU.time, "sleep"):
            from core import selfupdate
            selfupdate._write_state({"state": "running", "from": "1.41.0", "to": "1.41.1", "started": 1})
            code = IU.helper("abc123def4567890", f"{IMG}:1", "1.41.1")
            with open(selfupdate.STATE_FILE) as f:
                st = json.load(f)
        return code, st, [(m, p) for m, p, _ in calls], [full for _, _, full in calls]

    def test_swaps_the_container(self):
        code, st, calls, full = self.run_helper()
        self.assertEqual(code, 0)
        self.assertEqual(st["state"], "done")
        self.assertEqual(st["installed"], "1.41.1")
        self.assertIn("/containers/abc123def4567890/rename?name=redstonepanel-previous", full)
        self.assertIn("/containers/create?name=redstonepanel", full)
        self.assertEqual(calls[-1], ("DELETE", "/containers/abc123def4567890"))

    def test_puts_the_old_panel_back_when_the_new_one_fails(self):
        for kwargs in ({"start_ok": False}, {"running": False}):
            code, st, calls, full = self.run_helper(**kwargs)
            self.assertEqual(code, 1)
            self.assertEqual(st["state"], "failed")
            self.assertIn(("DELETE", "/containers/new999"), calls)
            self.assertIn("/containers/abc123def4567890/rename?name=redstonepanel", full)
            self.assertEqual(calls[-1], ("POST", "/containers/abc123def4567890/start"))
            self.assertNotIn(("DELETE", "/containers/abc123def4567890"), calls)


if __name__ == "__main__":
    unittest.main()
