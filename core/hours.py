"""Opening hours (1.39): a server starts and stops by itself on a weekly schedule.

Per server, off by default (the Maintenance tab's Opening hours card, PUT /api/servers/NAME/hours,
or `redstonepanel hours NAME ...`). Up to MAX_ROWS rows, each a set of days with a start and a stop
time on this machine's clock; a stop earlier than the start runs past midnight. Rows may touch but
not overlap.

One timer per server, redstonepanel-hours@<server>.timer (a Task Scheduler task on Windows), has an
OnCalendar= line for every start time and for every stop time less the warning. It runs
`redstonepanel hours-run <server>`, which works out from the clock which of the two it fired for:

  * a start: the server is started; with sleep mode on it is put to sleep instead (the panel's
    sleep loop listens and it starts when a player joins);
  * a stop: players are warned (as for scheduled restarts), the stop waits for a running backup,
    then the server is stopped; with sleep mode on it is left asleep. Optionally a backup follows.

Outside the hours (closed_text() is not None):
  * sleep mode answers "Closed, opens ..." and doesn't wake the server (core/sleep.py);
  * the join page Start button and Discord /start are refused (core/joinpage.py, discordbot.py);
  * a Start from the panel works, and the server runs until the next scheduled stop.

Start at boot (1.25): while opening hours are on, the server's unit is disabled (as with sleep mode)
and after the machine starts the panel starts it only inside the hours, if Start at boot is on
(after_boot(), run once when the panel starts after a boot).

Settings in DATA_DIR/hours.json (root-only):

    {"servers": {"minecraft-x": {"enabled": true, "rows": [{"days": [0, 1, 2, 3, 4],
                 "start": "15:00", "stop": "20:30"}], "warn": 5, "show": true, "backup": false}},
     "boot": last boot time seen}

Days are 0 (Monday) to 6 (Sunday). Cluster nodes do this on their own; the master sets it through
the node's API.
"""
import json
import os
import threading
import time

from core import backups, manager, notify
from core.settings import DATA_DIR
from core.platform import paths, services

HOURS_FILE = os.path.join(DATA_DIR, "hours.json")
UNIT_DIR = backups.UNIT_DIR
SERVICE_TEMPLATE = "redstonepanel-hours@.service"
NAME_RE = backups.NAME_RE
TIME_RE = backups.TIME_RE
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
WEEK = 7 * 24 * 60
MAX_ROWS = 4
WARN_CHOICES = (0, 1, 5, 10, 15)
LATE = 15                       # minutes a timer may fire late and still count as that start or stop
BACKUP_WAIT = 30 * 60
DEFAULT = {"enabled": False, "rows": [{"days": [0, 1, 2, 3, 4], "start": "15:00", "stop": "20:30"},
                                      {"days": [5, 6], "start": "09:00", "stop": "22:00"}],
           "warn": 5, "show": True, "backup": False}

_lock = threading.Lock()


class HoursError(ValueError):
    """Opening hours that can't be saved or run (message is safe to show)."""


def _log(text):
    manager.write_log(text)


def _check_name(server):
    if not NAME_RE.fullmatch(server or ""):
        raise HoursError("Invalid server name.")


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
def _load():
    try:
        with open(HOURS_FILE) as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    servers = data.get("servers")
    data["servers"] = {k: v for k, v in servers.items() if isinstance(k, str) and isinstance(v, dict)} \
        if isinstance(servers, dict) else {}
    return data


def _save(data):
    os.makedirs(os.path.dirname(HOURS_FILE), exist_ok=True)
    tmp = HOURS_FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, HOURS_FILE)


def get(server, data=None):
    """The server's opening hours (the defaults when none were saved)."""
    s = json.loads(json.dumps(DEFAULT))
    stored = (data or _load())["servers"].get(server)
    if isinstance(stored, dict):
        s.update({k: stored[k] for k in DEFAULT if k in stored})
    return s


def enabled(server, data=None):
    return bool(get(server, data)["enabled"])


def _minutes(text):
    m = TIME_RE.fullmatch(str(text or ""))
    if not m:
        raise HoursError("Write times as HH:MM, for example 15:00.")
    return int(m.group(1)) * 60 + int(m.group(2))


def clean(schedule):
    """Checks and tidies a schedule from the API. Returns it, or raises HoursError."""
    if not isinstance(schedule, dict):
        raise HoursError("Opening hours must be an object.")
    rows = schedule.get("rows")
    if not isinstance(rows, list) or not rows:
        raise HoursError("Add at least one row of hours.")
    if len(rows) > MAX_ROWS:
        raise HoursError(f"At most {MAX_ROWS} rows of hours.")
    out_rows = []
    for row in rows:
        if not isinstance(row, dict):
            raise HoursError("Each row needs days, a start and a stop time.")
        days = row.get("days")
        if not isinstance(days, list) or not days or any(not isinstance(d, int) or isinstance(d, bool)
                                                         or not 0 <= d <= 6 for d in days):
            raise HoursError("Tick at least one day in each row.")
        start, stop = str(row.get("start") or ""), str(row.get("stop") or "")
        if _minutes(start) == _minutes(stop):
            raise HoursError("A row's start and stop times can't be the same.")
        out_rows.append({"days": sorted(set(days)), "start": start, "stop": stop})
    try:
        warn = int(schedule.get("warn", 5))
    except (TypeError, ValueError):
        warn = -1
    if warn not in WARN_CHOICES:
        raise HoursError("Choose a warning time from the list.")
    out = {"enabled": bool(schedule.get("enabled")), "rows": out_rows, "warn": warn,
           "show": bool(schedule.get("show", True)), "backup": bool(schedule.get("backup", False))}
    week = open_minutes(out_rows)             # raises on overlaps
    if all(week):
        raise HoursError("Those hours cover the whole week. Turn opening hours off instead.")
    for start, stop in intervals(week):
        if (stop - start) % WEEK <= warn:
            raise HoursError(f"Each opening must be longer than the {warn}-minute warning.")
    return out


# ---------------------------------------------------------------------------
# The week, minute by minute (0 = Monday 00:00)
# ---------------------------------------------------------------------------
def open_minutes(rows):
    """A list of WEEK booleans: open at that minute of the week? Raises HoursError on overlaps."""
    week = [False] * WEEK
    for row in rows:
        start, stop = _minutes(row["start"]), _minutes(row["stop"])
        length = (stop - start) % (24 * 60)
        for d in row["days"]:
            base = d * 24 * 60 + start
            for i in range(length):
                m = (base + i) % WEEK
                if week[m]:
                    raise HoursError(f"Two rows overlap on {DAY_NAMES[(m // 1440) % 7]} at "
                                     f"{(m % 1440) // 60:02d}:{m % 60:02d}.")
                week[m] = True
    return week


def intervals(week):
    """[(start minute, stop minute)] of each opening, rows that touch joined into one."""
    starts = [m for m in range(WEEK) if week[m] and not week[m - 1]]
    out = []
    for s in starts:
        e = s
        while week[e % WEEK]:
            e += 1
        out.append((s, e % WEEK))
    return out


def events(schedule):
    """{"start": [minutes of week], "stop": [minutes of week]} for a schedule."""
    week = open_minutes(schedule["rows"])
    iv = intervals(week)
    return {"start": [s for s, _ in iv], "stop": [e for _, e in iv]}


def _week_minute(t=None):
    lt = time.localtime(time.time() if t is None else t)
    return lt.tm_wday * 1440 + lt.tm_hour * 60 + lt.tm_min


def _calendar_lines(minutes):
    """OnCalendar values for minutes of the week, one per time of day with its days."""
    by_time = {}
    for m in minutes:
        m %= WEEK
        by_time.setdefault(m % 1440, set()).add(m // 1440)
    return [f"{','.join(DAYS[d] for d in sorted(days))} *-*-* {t // 60:02d}:{t % 60:02d}:00"
            for t, days in sorted(by_time.items())]


def calendar(schedule):
    """Every OnCalendar line of the server's timer: each start, and each stop less the warning."""
    ev = events(schedule)
    return _calendar_lines(ev["start"] + [m - schedule["warn"] for m in ev["stop"]])


def is_open(server, t=None, data=None):
    """True when opening hours are off, or on and it's inside them."""
    s = get(server, data)
    if not s["enabled"]:
        return True
    try:
        return open_minutes(s["rows"])[_week_minute(t)]
    except HoursError:
        return True


def _when(minute, now_minute, t):
    """Unix time of the next time the week reaches `minute` after now."""
    ahead = (minute - now_minute) % WEEK or WEEK
    base = (int(time.time() if t is None else t) // 60) * 60
    return base + ahead * 60


def next_change(server, t=None, data=None):
    """{"open": open now?, "next_open": unix time, "next_close": unix time} or None when off."""
    s = get(server, data)
    if not s["enabled"]:
        return None
    try:
        week = open_minutes(s["rows"])
        ev = events(s)
    except HoursError:
        return None
    now = _week_minute(t)
    return {"open": week[now],
            "next_open": min(_when(m, now, t) for m in ev["start"]) if ev["start"] else None,
            "next_close": min(_when(m, now, t) for m in ev["stop"]) if ev["stop"] else None}


def _say_when(epoch, t=None):
    """"today 15:00", "tomorrow 09:00" or "Mon 15:00"."""
    now = time.localtime(time.time() if t is None else t)
    then = time.localtime(epoch)
    days = (time.mktime((then.tm_year, then.tm_mon, then.tm_mday, 12, 0, 0, 0, 0, -1))
            - time.mktime((now.tm_year, now.tm_mon, now.tm_mday, 12, 0, 0, 0, 0, -1))) / 86400
    hm = f"{then.tm_hour:02d}:{then.tm_min:02d}"
    if round(days) == 0:
        return f"today {hm}"
    if round(days) == 1:
        return f"tomorrow {hm}"
    return f"{DAYS[then.tm_wday]} {hm}"


def closed_text(server, t=None, data=None):
    """"Closed, opens Mon 15:00" outside the hours, None inside them or with hours off."""
    nc = next_change(server, t, data)
    if not nc or nc["open"] or not nc["next_open"]:
        return None
    return f"Closed, opens {_say_when(nc['next_open'], t)}"


def summary_text(schedule):
    """"Mon–Fri 15:00–20:30, Sat–Sun 09:00–22:00" for join pages and the card."""
    parts = []
    for row in schedule["rows"]:
        parts.append(f"{days_text(row['days'])} {row['start']}–{row['stop']}")
    return ", ".join(parts)


def days_text(days):
    days = sorted(set(days))
    if days == list(range(7)):
        return "Every day"
    if days == [0, 1, 2, 3, 4]:
        return "Mon–Fri"
    if days == [5, 6]:
        return "Sat–Sun"
    runs, run = [], [days[0]]
    for d in days[1:]:
        if d == run[-1] + 1:
            run.append(d)
        else:
            runs.append(run)
            run = [d]
    runs.append(run)
    return ", ".join(DAYS[r[0]] if len(r) == 1 else f"{DAYS[r[0]]}–{DAYS[r[-1]]}" if len(r) > 2
                     else f"{DAYS[r[0]]}, {DAYS[r[1]]}" for r in runs)


def list_fields(server, data=None):
    """What the server list carries (and so join pages and Discord, through a node's list too):
    {"hours": None} when off, else {"text", "closed" (text or None), "show"}."""
    s = get(server, data)
    if not s["enabled"]:
        return {"hours": None}
    try:
        text = summary_text(s)
    except Exception:
        text = ""
    return {"hours": {"text": text, "closed": closed_text(server, data=data), "show": bool(s["show"])}}


# ---------------------------------------------------------------------------
# The timer
# ---------------------------------------------------------------------------
def _timer_name(server):
    return f"redstonepanel-hours@{server}.timer"


def _service_unit():
    return f"""[Unit]
Description=RedstonePanel opening hours of %i
After=network.target

[Service]
Type=oneshot
ExecStart={paths.PANEL_CMD} hours-run %i
TimeoutStartSec={max(WARN_CHOICES) * 60 + BACKUP_WAIT + 600}
"""


def _timer_unit(server, lines):
    cal = "\n".join(f"OnCalendar={line}" for line in lines)
    return f"""[Unit]
Description=RedstonePanel opening hours of {server}

[Timer]
{cal}
Persistent=false

[Install]
WantedBy=timers.target
"""


def _apply(server, schedule):
    if schedule["enabled"]:
        backups._write_if_changed(os.path.join(UNIT_DIR, SERVICE_TEMPLATE), _service_unit())
        backups._write_if_changed(os.path.join(UNIT_DIR, _timer_name(server)),
                                  _timer_unit(server, calendar(schedule)))
        services.reload()
        services.enable_schedule(_timer_name(server))
    else:
        _remove_timer(server)
    try:
        from core import bootstart
        bootstart.apply(server, quiet=True)          # disabled while hours are on
    except Exception as e:
        _log(f"[HOURS] Couldn't set {server}'s Start at boot: {e}")


def _remove_timer(server):
    path = os.path.join(UNIT_DIR, _timer_name(server))
    if os.path.exists(path):
        services.disable_schedule(_timer_name(server))
        os.remove(path)
        services.reload()


def set_hours(server, schedule, actor="?"):
    """Saves and applies a server's opening hours. Returns overview()."""
    _check_name(server)
    s = clean(schedule)
    with _lock:
        data = _load()
        was = enabled(server, data)
        data["servers"][server] = s
        _save(data)
    _apply(server, s)
    if s["enabled"]:
        _log(f"[HOURS] {actor} set opening hours for {server}: {summary_text(s)}"
             + (f", warning players {s['warn']} min before closing." if s["warn"] else ", without a warning."))
    elif was:
        _log(f"[HOURS] {actor} turned opening hours off for {server}.")
    return overview(server)


def overview(server):
    s = get(server)
    nc = next_change(server)
    return {"hours": s, "open": nc["open"] if nc else None, "next_open": nc["next_open"] if nc else None,
            "next_close": nc["next_close"] if nc else None, "closed": closed_text(server),
            "warn_choices": list(WARN_CHOICES), "max_rows": MAX_ROWS, "timezone": time.strftime("%Z"),
            "text": summary_text(s)}


def remember(server, schedule):
    """A server set up from a move or a restore: saves its hours (None = off) and sets the timer."""
    if not NAME_RE.fullmatch(server or ""):
        return
    with _lock:
        data = _load()
        if schedule is None:
            data["servers"].pop(server, None)
        else:
            try:
                data["servers"][server] = clean(schedule)
            except HoursError as e:
                _log(f"[HOURS] {server}'s opening hours couldn't be carried over: {e}")
                return
        _save(data)
    if schedule is not None:
        _apply(server, get(server))


def on_server_removed(server, purged):
    if not NAME_RE.fullmatch(server or ""):
        return
    _remove_timer(server)
    if purged:
        with _lock:
            data = _load()
            if data["servers"].pop(server, None) is not None:
                _save(data)


def on_server_restored(server):
    if NAME_RE.fullmatch(server or "") and enabled(server):
        _apply(server, get(server))


# ---------------------------------------------------------------------------
# Running a start or a stop
# ---------------------------------------------------------------------------
def which_event(schedule, t=None):
    """"start" or "stop" when the timer fired (up to LATE minutes ago) for one, else None. A stop's
    timer fires `warn` minutes early, so players can be warned."""
    ev = events(schedule)
    now = _week_minute(t)
    for m in ev["stop"]:
        if (now - (m - schedule["warn"])) % WEEK <= LATE:
            return "stop"
    for m in ev["start"]:
        if (now - m) % WEEK <= LATE:
            return "start"
    return None


def warning_steps(warn):
    """[(seconds before the stop, message)] for a warning of `warn` minutes."""
    steps = []
    if warn:
        steps.append((warn * 60, f"Server closes in {warn} minute{'s' if warn != 1 else ''}."))
        if warn > 1:
            steps.append((60, "Server closes in 1 minute."))
        steps.append((10, "Server closes in 10 seconds."))
    return steps


def _sleeps(server):
    try:
        from core import sleep
        return sleep.enabled(server)
    except Exception:
        return False


def _start(server):
    if _sleeps(server):
        from core import sleep
        if backups._is_active(server) or sleep.state(server) in ("asleep", "awake"):
            return "skipped"                    # asleep already, or a player just woke it
        sleep._set_state(server, "asleep", why="opening hours")     # the panel's loop listens within 30 s
        _log(f"[HOURS] {server} opens: asleep, it starts when a player joins.")
        return "asleep"
    if backups._is_active(server):
        return "skipped"
    _log(f"[HOURS] Starting {server} (opening hours).")
    manager.control_server(server, "start")
    return "started"


def _stop(server, schedule, sleep_fn=time.sleep, t=None):
    if not backups._is_active(server):
        _log(f"[HOURS] {server} closes; it isn't running.")
        return "skipped"
    from core import restarts
    d = manager.get_server_dir(server)
    warn = schedule["warn"]
    ev = events(schedule)
    now = _week_minute(t)
    # seconds left to the stop time itself (the timer may have fired late)
    left = min(((m - now) % WEEK for m in ev["stop"]), default=0) * 60 if warn else 0
    left = min(left, warn * 60)
    steps = [(b, msg) for b, msg in warning_steps(warn) if b <= left] if left else []
    say = restarts._announcer(server, d) if steps else None
    if steps and not say:
        _log(f"[WARNING] {server} has no RCON, so players weren't warned before it closed. "
             f"Open its Live Chat tab once to set RCON up.")
    if say:
        _log(f"[HOURS] Warning {server}'s players: closing in {max(1, left // 60)} min.")
        sleep_fn(left - steps[0][0])
        for i, (before, msg) in enumerate(steps):
            say(msg)
            sleep_fn(before - (steps[i + 1][0] if i + 1 < len(steps) else 0))
    elif left:
        sleep_fn(left)
    fd = restarts._wait_for_backup(server)
    try:
        if _sleeps(server):
            from core import sleep
            sleep._set_state(server, "asleep", why="its opening hours ended")
        _log(f"[HOURS] Stopping {server} (opening hours ended).")
        r = services.stop(server, elevate=True, quiet=True)
    finally:
        if fd is not None:
            os.close(fd)
    if r.returncode != 0:
        err = (r.stderr or r.stdout).strip() or f"exit code {r.returncode}"
        _log(f"[HOURS] Stopping {server} failed: {err}")
        notify.send("stopped", server, f"{server} couldn't be stopped at the end of its opening hours: {err}")
        raise HoursError(f"Stopping {server} failed: {err}")
    if schedule.get("backup"):
        try:
            b = backups.run_backup(server, "manual")
            _log(f"[HOURS] Backed up {server} after closing: {b['file']}.")
        except Exception as e:
            _log(f"[HOURS] Backing up {server} after closing failed: {e}")
    return "stopped"


def run(server, sleep_fn=time.sleep, t=None):
    """What the timer runs. Returns "started", "asleep", "stopped", "skipped" or "nothing"."""
    _check_name(server)
    if not os.path.isfile(os.path.join(UNIT_DIR, f"{server}.service")):
        raise HoursError(f"No Minecraft server called '{server}' on this panel.")
    s = get(server)
    if not s["enabled"]:
        return "nothing"
    try:
        from core import transfer
        if transfer.is_moving(server):
            _log(f"[HOURS] {server} is being moved; skipped its opening hours.")
            return "skipped"
    except Exception:
        pass
    what = which_event(s, t)
    if what == "start":
        return _start(server)
    if what == "stop":
        return _stop(server, s, sleep_fn, t)
    return "nothing"


# ---------------------------------------------------------------------------
# After the machine starts
# ---------------------------------------------------------------------------
def after_boot(boot=None, t=None):
    """Once when the panel starts: after a boot, start servers that are inside their hours and
    have Start at boot on (their units are disabled while hours are on). Sleep mode does its own
    (core/sleep.py), and outside the hours its listener says when the server opens."""
    from core import bootstart
    try:
        from core.platform import system
        boot = system.boot_time() if boot is None else boot
    except Exception:
        return []
    with _lock:
        data = _load()
        last = data.get("boot")
        from core import sleep
        if isinstance(last, (int, float)) and sleep._same_boot(last, boot):
            return []                           # the panel restarted, the machine didn't
        data["boot"] = boot
        _save(data)
        if not isinstance(last, (int, float)):
            return []                           # first start with opening hours: nothing to catch up
    started = []
    for server, cfg in data["servers"].items():
        if not cfg.get("enabled") or _sleeps(server):
            continue
        try:
            if not bootstart.wanted(server) or not is_open(server, t, data) or backups._is_active(server):
                continue
            _log(f"[HOURS] The machine started inside {server}'s opening hours: starting it.")
            manager.control_server(server, "start")
            started.append(server)
        except Exception as e:
            _log(f"[HOURS] Couldn't start {server} after the machine started: {e}")
    return started
