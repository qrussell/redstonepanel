"""1.43: a Java server is asked to `stop` over RCON before it is stopped with a signal, so its
console and log show it saving and stopping (on SIGTERM Minecraft saves but prints nothing)."""
import socket
import struct
import threading
import unittest
from unittest import mock

from core import containers as C
from core import notify, platform, rcon
from core.platform import fake

IMAGE_MAJOR = 21


def _packet(req_id, kind, body):
    data = struct.pack("<ii", req_id, kind) + body.encode() + b"\x00\x00"
    return struct.pack("<i", len(data)) + data


class FakeRcon:
    """Answers one login, records one command, then closes (as a stopping server does)."""

    def __init__(self, password="pw"):
        self.password, self.commands = password, []
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(1)
        self.port = self.sock.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def read(self, conn):
        n = struct.unpack("<i", conn.recv(4))[0]
        data = b""
        while len(data) < n:
            data += conn.recv(n - len(data))
        req_id, kind = struct.unpack("<ii", data[:8])
        return req_id, kind, data[8:-2].decode()

    def serve(self):
        conn, _ = self.sock.accept()
        try:
            with conn:
                req_id, _, body = self.read(conn)
                conn.sendall(_packet(req_id if body == self.password else -1, 2, ""))
                if body == self.password:
                    self.commands.append(self.read(conn)[2])
        finally:
            self.sock.close()


class SendStop(unittest.TestCase):
    def test_sends_stop_and_doesnt_wait_for_an_answer(self):
        srv = FakeRcon()
        self.assertTrue(rcon.send_stop("127.0.0.1", srv.port, "pw", timeout=5))
        for _ in range(50):
            if srv.commands:
                break
            threading.Event().wait(0.02)
        self.assertEqual(srv.commands, ["stop"])

    def test_wrong_password(self):
        srv = FakeRcon()
        with self.assertRaises(rcon.RconAuthError):
            rcon.send_stop("127.0.0.1", srv.port, "nope", timeout=5)


class StopJava(unittest.TestCase):
    def run_it(self, props, alive, sent=True):
        with mock.patch.object(notify, "_is_panel_server", return_value=True), \
                mock.patch.object(notify, "bedrock_dir", return_value=None), \
                mock.patch("core.manager.get_server_dir", return_value="/opt/minecraft-java"), \
                mock.patch("core.manager.read_properties", return_value=props), \
                mock.patch("core.takeover.rcon_host", return_value="127.0.0.1"), \
                mock.patch.object(notify, "_log"), \
                mock.patch.object(rcon, "send_stop", side_effect=None if sent else ConnectionRefusedError()) as send:
            out = notify.stop_java("minecraft-java", alive, timeout=3, sleep=lambda s: None)
        return out, send

    PROPS = {"enable-rcon": "true", "rcon.port": "25575", "rcon.password": "pw"}

    def test_saved(self):
        states = iter([True, True, False])
        out, send = self.run_it(self.PROPS, lambda: next(states))
        self.assertEqual(out, "saved")
        send.assert_called_once_with("127.0.0.1", 25575, "pw", timeout=5)

    def test_timeout(self):
        self.assertEqual(self.run_it(self.PROPS, lambda: True)[0], "timeout")

    def test_without_rcon_nothing_is_waited_for(self):
        out, send = self.run_it({"enable-rcon": "false"}, lambda: True)
        self.assertEqual(out, "no-rcon")
        send.assert_not_called()
        self.assertEqual(self.run_it({"enable-rcon": "true", "rcon.password": ""}, lambda: True)[0], "no-rcon")

    def test_rcon_not_answering(self):
        self.assertEqual(self.run_it(self.PROPS, lambda: True, sent=False)[0], "not-running")

    def test_bedrock_and_others_untouched(self):
        with mock.patch.object(notify, "_is_panel_server", return_value=True), \
                mock.patch.object(notify, "bedrock_dir", return_value="/opt/minecraft-bedrock"):
            self.assertIsNone(notify.stop_java("minecraft-bedrock", lambda: True))
        with mock.patch.object(notify, "_is_panel_server", return_value=False):
            self.assertIsNone(notify.stop_java("other", lambda: True))


class StopUnitCommand(unittest.TestCase):
    def test_java_after_bedrock_says_not_mine(self):
        import run
        with mock.patch.object(notify, "stop_bedrock", return_value=None), \
                mock.patch.object(notify, "stop_java") as java:
            run.stop_unit_cmd("minecraft-java", "4242")
        java.assert_called_once()
        with mock.patch.object(notify, "stop_bedrock", return_value="saved"), \
                mock.patch.object(notify, "stop_java") as java:
            run.stop_unit_cmd("minecraft-bedrock", "4242")
        java.assert_not_called()


class Units(unittest.TestCase):
    def setUp(self):
        platform.use("fake")
        self.addCleanup(platform.use)
        fake.reset()

    def test_docker_and_podman_java_units_ask_first(self):
        for runtime in ("docker", "podman"):
            text = C.unit_text(runtime, "minecraft-java", "/opt/minecraft-java", IMAGE_MAJOR, "1G", "2G", [],
                               "-jar server.jar", 999, 999)
            stops = [l for l in text.splitlines() if l.startswith("ExecStop=")]
            self.assertTrue(stops[0].startswith("ExecStop=-+") and "stop-unit minecraft-java $MAINPID" in stops[0], stops)
            self.assertIn(" stop ", stops[1])
            self.assertIn("TimeoutStopSec=255", text)


class ImageStop(unittest.TestCase):
    def test_the_image_asks_before_docker_stop(self):
        from core.platform.container import _docker, services
        order = []
        with mock.patch.object(services, "_set_status"), \
                mock.patch.object(notify, "stop_java", side_effect=lambda s, alive: order.append(("rcon", s))), \
                mock.patch.object(_docker, "run", side_effect=lambda a, timeout=60: order.append(("docker", a[0]))
                                  or mock.Mock(returncode=0, stderr="")):
            services._stop_game("minecraft-java.service")
        self.assertEqual(order, [("rcon", "minecraft-java"), ("docker", "stop")])


if __name__ == "__main__":
    unittest.main()
