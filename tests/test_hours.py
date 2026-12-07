"""Tests for core/hours.py (1.39 opening hours). Linux only (fcntl); units and server folders live in
temp folders and commands are recorded instead of run.
Run: python -m unittest discover -s tests"""
import json
import os
import socket
import sys
import tempfile
import time
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-hours-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import fcntl  # noqa: F401
    from core import backups as B, bootstart as BS, hours as H, manager as M, notify as N, sleep as S  # noqa: E402
    from core import joinpage as J  # noqa: E402
    import subprocess
except ImportError:          # Windows
    H = None

SRV = "minecraft-kids"


def at(day, hh, mm, ss=0):
    """Unix time of a weekday (0 = Monday) in the week of Monday 7 Dec 2026, local time."""
    return time.mktime((2026, 12, 7 + day, hh, mm, ss, 0, 0, -1))


WEEKDAYS = {"days": [0, 1, 2, 3, 4], "start": "15:00", "stop": "20:30"}
WEEKEND = {"days": [5, 6], "start": "09:00", "stop": "22:00"}


def sched(rows=None, warn=5, **kw):
    return {"enabled": True, "rows": [WEEKDAYS, WEEKEND] if rows is None else rows, "warn": warn, **kw}


@unittest.skipIf(H is None, "needs Linux (fcntl)")
class Week(unittest.TestCase):
    def test_open_and_closed(self):
        week = H.open_minutes([WEEKDAYS, WEEKEND])
        self.assertTrue(week[0 * 1440 + 15 * 60])          # Mon 15:00
        self.assertTrue(week[0 * 1440 + 20 * 60 + 29])     # Mon 20:29
        self.assertFalse(week[0 * 1440 + 20 * 60 + 30])    # Mon 20:30 closed
        self.assertFalse(week[0 * 1440 + 14 * 60 + 59])
        self.assertTrue(week[6 * 1440 + 21 * 60])          # Sun 21:00

    def test_past_midnight_and_week_end(self):
        week = H.open_minutes([{"days": [6], "start": "20:00", "stop": "01:00"}])
        self.assertTrue(week[6 * 1440 + 23 * 60])          # Sun 23:00
        self.assertTrue(week[0 * 1440 + 30])               # Mon 00:30 (wraps the week)
        self.assertFalse(week[0 * 1440 + 60])
        self.assertEqual(H.intervals(week), [(6 * 1440 + 20 * 60, 60)])
        ev = H.events({"rows": [{"days": [6], "start": "20:00", "stop": "01:00"}], "warn": 5})
        self.assertEqual(ev, {"start": [6 * 1440 + 20 * 60], "stop": [60]})

    def test_rows_that_touch_join_and_overlaps_are_refused(self):
        ev = H.events({"rows": [{"days": [0], "start": "10:00", "stop": "12:00"},
                                {"days": [0], "start": "12:00", "stop": "14:00"}], "warn": 0})
        self.assertEqual(ev, {"start": [600], "stop": [840]})
        with self.assertRaises(H.HoursError):
            H.open_minutes([{"days": [0], "start": "10:00", "stop": "12:00"},
                            {"days": [0], "start": "11:00", "stop": "13:00"}])

    def test_calendar_lines(self):
        lines = H.calendar(sched())
        self.assertIn("Mon,Tue,Wed,Thu,Fri *-*-* 15:00:00", lines)
        self.assertIn("Mon,Tue,Wed,Thu,Fri *-*-* 20:25:00", lines)
        self.assertIn("Sat,Sun *-*-* 09:00:00", lines)
        self.assertIn("Sat,Sun *-*-* 21:55:00", lines)
        self.assertEqual(len(lines), 4)
        # a warning that crosses midnight moves the day back
        lines = H.calendar(sched([{"days": [0], "start": "20:00", "stop": "00:02"}], warn=5))
        self.assertIn("Mon *-*-* 23:57:00", lines)
        # and one that crosses the week
        lines = H.calendar(sched([{"days": [6], "start": "22:00", "stop": "00:00"}], warn=10))
        self.assertIn("Sun *-*-* 23:50:00", lines)

    def test_windows_reads_every_line(self):
        from core.platform.windows import units
        for line in H.calendar(sched()):
            units.parse_calendar(line)
        xml = units.task_xml("rp.exe", "run x", H.calendar(sched()), "test")
        self.assertEqual(xml.count("<CalendarTrigger>"), 4)
        nxt = units.next_run_any(H.calendar(sched()), now=__import__("datetime").datetime(2026, 12, 7, 16, 0))
        self.assertEqual((nxt.hour, nxt.minute), (20, 25))

    def test_clean(self):
        good = H.clean(sched())
        self.assertEqual(good["rows"][0]["days"], [0, 1, 2, 3, 4])
        bad = [sched([]), sched([{"days": [], "start": "10:00", "stop": "11:00"}]),
               sched([{"days": [7], "start": "10:00", "stop": "11:00"}]),
               sched([{"days": [0], "start": "10:00", "stop": "10:00"}]),
               sched([{"days": [0], "start": "25:00", "stop": "10:00"}]),
               sched([{"days": [0], "start": "10:00\nExecStart=/bin/sh", "stop": "11:00"}]),
               sched([WEEKDAYS] * 5), sched(warn=7),
               sched([{"days": [0], "start": "10:00", "stop": "10:03"}], warn=5),
               sched([{"days": list(range(7)), "start": "00:00", "stop": "23:59"},
                      {"days": list(range(7)), "start": "23:59", "stop": "00:00"}])]
        for b in bad:
            with self.assertRaises(H.HoursError, msg=b):
                H.clean(b)

    def test_days_text(self):
        self.assertEqual(H.summary_text(sched()), "Mon–Fri 15:00–20:30, Sat–Sun 09:00–22:00")
        self.assertEqual(H.days_text([0, 2, 3, 4, 6]), "Mon, Wed–Fri, Sun")
        self.assertEqual(H.days_text([0, 1]), "Mon, Tue")
        self.assertEqual(H.days_text(range(7)), "Every day")

    def test_which_event(self):
        s = H.clean(sched())
        self.assertEqual(H.which_event(s, at(0, 15, 0)), "start")
        self.assertEqual(H.which_event(s, at(0, 15, 9)), "start")          # a late timer
        self.assertEqual(H.which_event(s, at(0, 20, 25)), "stop")
        self.assertEqual(H.which_event(s, at(5, 21, 55)), "stop")
        self.assertIsNone(H.which_event(s, at(0, 17, 0)))
        self.assertIsNone(H.which_event(s, at(0, 14, 59)))


@unittest.skipIf(H is None, "needs Linux (fcntl)")
class Hours(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(dir=TMP)
        self.units = os.path.join(self.root, "units")
        os.makedirs(self.units)
        self.commands, self.said, self.slept, self.sent, self.started = [], [], [], [], []
        self.running = False

        def run(cmd, **kw):
            cmd = [c for c in cmd if c != "sudo"] if isinstance(cmd, list) else cmd
            self.commands.append(cmd)
            if cmd[:2] == ["systemctl", "stop"]:
                self.running = False
            return mock.Mock(returncode=0, stdout="", stderr="")

        def control(server, action):
            self.started.append((server, action))
            self.running = action != "stop"
        for p in (mock.patch.object(H, "UNIT_DIR", self.units),
                  mock.patch.object(B, "UNIT_DIR", self.units),
                  mock.patch.object(H, "HOURS_FILE", os.path.join(self.root, "hours.json")),
                  mock.patch.object(S, "SLEEP_FILE", os.path.join(self.root, "sleep.json")),
                  mock.patch.object(BS, "BOOT_FILE", os.path.join(self.root, "boot.json")),
                  mock.patch.object(B, "BACKUP_ROOT", os.path.join(self.root, "backups")),
                  mock.patch.object(B, "_is_active", lambda s: self.running),
                  mock.patch.object(S, "_active", lambda s: self.running),
                  mock.patch.object(B, "_edition", lambda s, d: "bedrock"),
                  mock.patch.object(B, "_screen", lambda s, cmd: self.said.append(cmd) or True),
                  mock.patch.object(M, "get_server_dir", lambda s: os.path.join(self.root, "opt", s)),
                  mock.patch.object(M, "control_server", control),
                  mock.patch.object(M, "_check_server", lambda s: None),
                  mock.patch.object(subprocess, "run", run),
                  mock.patch.object(M, "run_and_log", lambda cmd, shell=False: run(cmd)),
                  mock.patch.object(N, "send", lambda e, s, m, test=False: self.sent.append((e, m)))):
            p.start()
            self.addCleanup(p.stop)
        with open(os.path.join(self.units, f"{SRV}.service"), "w") as f:
            f.write("")

    def test_save_writes_the_timer_and_disables_the_unit(self):
        H.set_hours(SRV, sched(), actor="alex")
        with open(os.path.join(self.units, f"redstonepanel-hours@{SRV}.timer")) as f:
            text = f.read()
        self.assertIn("OnCalendar=Mon,Tue,Wed,Thu,Fri *-*-* 15:00:00", text)
        self.assertIn("OnCalendar=Sat,Sun *-*-* 21:55:00", text)
        with open(os.path.join(self.units, H.SERVICE_TEMPLATE)) as f:
            self.assertIn("ExecStart=/usr/sbin/redstonepanel hours-run %i", f.read())
        self.assertIn(["systemctl", "enable", f"redstonepanel-hours@{SRV}.timer"], self.commands)
        self.assertTrue(any(c[:2] == ["systemctl", "disable"] and f"{SRV}.service" in c for c in self.commands))
        self.assertTrue(H.enabled(SRV))
        self.commands.clear()
        H.set_hours(SRV, {**sched(), "enabled": False})
        self.assertFalse(os.path.exists(os.path.join(self.units, f"redstonepanel-hours@{SRV}.timer")))
        self.assertTrue(any(c[:2] == ["systemctl", "enable"] and f"{SRV}.service" in c for c in self.commands))

    def test_closed_text_and_list_fields(self):
        H.set_hours(SRV, sched())
        self.assertIsNone(H.closed_text(SRV, at(0, 16, 0)))
        self.assertEqual(H.closed_text(SRV, at(0, 21, 0)), "Closed, opens tomorrow 15:00")
        self.assertEqual(H.closed_text(SRV, at(0, 10, 0)), "Closed, opens today 15:00")
        self.assertEqual(H.closed_text(SRV, at(6, 23, 0)), "Closed, opens tomorrow 15:00")
        self.assertEqual(H.closed_text(SRV, at(4, 21, 0)), "Closed, opens tomorrow 09:00")
        self.assertEqual(H.closed_text(SRV, at(2, 21, 0)), "Closed, opens tomorrow 15:00")
        with mock.patch.object(H.time, "time", lambda: at(0, 21, 0)):
            f = H.list_fields(SRV)["hours"]
        self.assertEqual(f["closed"], "Closed, opens tomorrow 15:00")
        self.assertEqual(f["text"], "Mon–Fri 15:00–20:30, Sat–Sun 09:00–22:00")
        H.set_hours(SRV, {**sched(), "enabled": False})
        self.assertEqual(H.list_fields(SRV), {"hours": None})
        self.assertIsNone(H.closed_text(SRV, at(0, 21, 0)))

    def test_start_time_starts_it(self):
        H.set_hours(SRV, sched())
        self.assertEqual(H.run(SRV, self.slept.append, at(0, 15, 0)), "started")
        self.assertEqual(self.started, [(SRV, "start")])
        self.assertEqual(H.run(SRV, self.slept.append, at(0, 15, 1)), "skipped")       # running: nothing more

    def test_stop_time_warns_then_stops(self):
        H.set_hours(SRV, sched())
        self.running = True
        self.assertEqual(H.run(SRV, self.slept.append, at(0, 20, 25)), "stopped")
        self.assertEqual(self.said, ["say Server closes in 5 minutes.", "say Server closes in 1 minute.",
                                     "say Server closes in 10 seconds."])
        self.assertEqual(sum(self.slept), 300)
        self.assertIn(["systemctl", "stop", f"{SRV}.service"], self.commands)
        self.assertFalse(self.running)

    def test_late_stop_shortens_the_warning(self):
        H.set_hours(SRV, sched())
        self.running = True
        self.assertEqual(H.run(SRV, self.slept.append, at(0, 20, 28)), "stopped")
        self.assertEqual(self.said, ["say Server closes in 1 minute.", "say Server closes in 10 seconds."])
        self.assertEqual(sum(self.slept), 120)

    def test_stop_with_sleep_mode_leaves_it_asleep_and_backs_up(self):
        S._save({"servers": {SRV: {"minutes": 15}}, "state": {SRV: {"state": "awake"}}})
        H.set_hours(SRV, sched(warn=0, backup=True))
        self.running = True
        with mock.patch.object(B, "run_backup", lambda s, k: {"file": "b.tar.gz"}) as _:
            self.assertEqual(H.run(SRV, self.slept.append, at(0, 20, 30)), "stopped")
        self.assertTrue(S.is_asleep(SRV))
        with open(os.environ["RP_LOG_FILE"]) as f:
            self.assertIn("Backed up", f.read())

    def test_start_with_sleep_mode_puts_it_to_sleep(self):
        S._save({"servers": {SRV: {"minutes": 15}}, "state": {SRV: {"state": "off"}}})
        H.set_hours(SRV, sched())
        self.assertEqual(H.run(SRV, self.slept.append, at(0, 15, 0)), "asleep")
        self.assertTrue(S.is_asleep(SRV))
        self.assertEqual(self.started, [])

    def test_start_with_sleep_mode_leaves_a_server_a_player_just_woke(self):
        S._save({"servers": {SRV: {"minutes": 15}}, "state": {SRV: {"state": "awake"}}})    # starting up
        H.set_hours(SRV, sched())
        self.assertEqual(H.run(SRV, self.slept.append, at(0, 15, 0)), "skipped")
        self.assertEqual(S.state(SRV), "awake")

    def test_other_times_do_nothing(self):
        H.set_hours(SRV, sched())
        self.running = True
        self.assertEqual(H.run(SRV, self.slept.append, at(0, 18, 0)), "nothing")
        self.assertEqual(self.commands[-1:], self.commands[-1:])
        self.assertFalse(any(c[:2] == ["systemctl", "stop"] for c in self.commands))

    def test_after_boot(self):
        H.set_hours(SRV, sched())
        self.assertEqual(H.after_boot(boot=1000.0, t=at(0, 16, 0)), [])           # first start: just remembers
        self.assertEqual(H.after_boot(boot=1000.2, t=at(0, 16, 0)), [])           # same boot
        self.assertEqual(H.after_boot(boot=5000.0, t=at(0, 21, 0)), [])           # rebooted, closed
        self.assertEqual(H.after_boot(boot=9000.0, t=at(0, 16, 0)), [SRV])        # rebooted, open
        BS.remember(SRV, False)                                                   # Start at boot off
        self.running = False
        self.assertEqual(H.after_boot(boot=12000.0, t=at(0, 16, 0)), [])

    def test_removed_restored_and_moves(self):
        H.set_hours(SRV, sched())
        timer = os.path.join(self.units, f"redstonepanel-hours@{SRV}.timer")
        H.on_server_removed(SRV, purged=False)
        self.assertFalse(os.path.exists(timer))
        H.on_server_restored(SRV)
        self.assertTrue(os.path.exists(timer))
        H.on_server_removed(SRV, purged=True)
        self.assertFalse(H.enabled(SRV))
        H.remember(SRV, sched())                                                  # a move brings them
        self.assertTrue(os.path.exists(timer))
        self.assertEqual(H.get(SRV)["rows"][1]["start"], "09:00")


@unittest.skipIf(H is None, "needs Linux (fcntl)")
class Closed(unittest.TestCase):
    """Outside the hours: sleep mode's listener, join pages and Discord say when it opens."""

    def test_java_status_and_join_say_closed(self):
        self.assertIn("Closed, opens Mon 15:00", S.status_json({"motd": "Hi"}, 767, "Closed, opens Mon 15:00"))
        self.assertIn("Sleeping", S.status_json({"motd": "Hi"}, 767))

        def handshake(next_state):
            def varint(n):
                out = b""
                while True:
                    b = n & 0x7F
                    n >>= 7
                    out += bytes([b | (0x80 if n else 0)])
                    if not n:
                        return out
            host = b"localhost"
            body = varint(0) + varint(767) + varint(len(host)) + host + (25565).to_bytes(2, "big") + varint(next_state)
            return varint(len(body)) + body
        a, b = socket.socketpair()
        login = b"\x00" + bytes([5]) + b"Steve" + b"\x00" * 16
        a.sendall(handshake(2) + bytes([len(login)]) + login)
        woke = []
        got = S.handle_java(b, SRV, {"whitelist": None, "banned": set()}, wake_fn=lambda *x: woke.append(x),
                            closed_fn=lambda s: "Closed, opens Mon 15:00")
        self.assertEqual(got, "closed")
        self.assertEqual(woke, [])
        self.assertIn(b"Opens Mon 15:00", a.recv(4096))
        a.close()
        b.close()

    def test_bedrock_pong_and_join(self):
        pong = S.bedrock_pong({"motd": "Kids"}, None, 19132, "Closed, opens Mon 15:00").decode()
        self.assertIn("Kids (closed, opens Mon 15:00)", pong)
        woke = []
        sock = mock.Mock()
        data = b"\x05" + S.RAKNET_MAGIC + b"\x0b" + b"\x00" * 20
        got = S.handle_raknet(sock, data, ("1.2.3.4", 5), SRV, {}, wake_fn=lambda *x: woke.append(x),
                              closed_fn=lambda s: "Closed, opens Mon 15:00")
        self.assertEqual((got, woke), ("closed", []))

    def test_join_page_state_and_start(self):
        s = {"status": "offline", "sleeping": True, "hours": {"text": "Mon–Fri", "closed": "Closed, opens Mon 15:00",
                                                              "show": True}}
        self.assertEqual(J._public_state(None, s), "closed")
        self.assertEqual(J._public_state(None, {**s, "hours": None}), "sleeping")
        self.assertEqual(J._public_state(None, {**s, "status": "online"}), "online")
        with mock.patch.object(J, "page", lambda k: {"enabled": True}), \
             mock.patch.object(J, "abilities", lambda c, k, v: {"start": True}), \
             mock.patch.object(J, "summary", lambda k, fresh=False: s):
            with self.assertRaises(J.JoinError) as e:
                J.start_from_page("local/minecraft-kids", "1.2.3.4")
        self.assertIn("opening hours", str(e.exception))

    def test_discord_start_refused(self):
        from core import discordbot as D
        s = {"status": "offline", "hours": {"text": "", "closed": "Closed, opens Mon 15:00", "show": True}}
        target = {"key": "local/" + SRV, "name": SRV, "member": "local", "where": ""}
        with mock.patch.object(J, "summary", lambda k, fresh=False: s), \
             mock.patch.object(D, "_who", lambda d: ("1", "alex")), \
             mock.patch.object(D, "_label", lambda t: "Kids"):
            reply, after = D._start({}, {}, target, time.time())
        self.assertIsNone(after)
        self.assertIn("opens Mon 15:00", json.dumps(reply))

    def test_discord_list_shows_closed(self):
        from core import discordlist as DL
        s = {"name": SRV, "status": "offline", "edition": "Java",
             "hours": {"text": "Mon–Fri 15:00–20:30", "closed": "Closed, opens Mon 15:00", "show": True}}
        item = {"server": {"key": "local/" + SRV, "name": SRV}, "page": None,
                "aud": {"see": False, "start": True, "stop": False}}
        with mock.patch.object(DL, "_register_shown", lambda k: False):
            body = DL.render(item, {"show_players": False, "show_address": False, "show_start": True}, s)
        text = body["embeds"][0]["description"]
        self.assertIn("🔒 Closed, opens Mon 15:00", text)
        self.assertIn("**Open:** Mon–Fri 15:00–20:30", text)
        self.assertEqual(body["components"], [])                 # no Start button while closed


if __name__ == "__main__":
    unittest.main()
