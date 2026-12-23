"""Services, schedules and their logs on Windows.

A game server is the Windows service `minecraft-<name>`, hosted by the runner (runner.py) and
described by the unit file `minecraft-<name>.service` in <home>\\services, the same file systemd
reads on Linux. A schedule is a Task Scheduler task in the RedstonePanel folder, made from a
`.timer` file. What a unit printed is in <home>\\journal\\<unit>\\output.log.

The functions and their answers are the ones the Linux side gives ("active", "inactive",
"failed"; `systemctl show`'s KEY=VALUE blocks), so the rest of the panel is the same code.
"""
import datetime
import json
import os
import shutil
import subprocess
import tempfile
import time

from core.platform import paths
from core.platform.windows import _win, units

SUFFIX = ".service"
TASK_FOLDER = "\\" + _win.GROUP + "\\"
GAME_PREFIX = "minecraft"
PHANTOM_PREFIX = "phantom-"
OWNED_PREFIXES = ("minecraft", "phantom-", "redstonepanel-")       # services the panel may create and remove


def unit(server):
    return f"{server}{SUFFIX}"


def available():
    """True on Windows: the service manager is always there."""
    return os.name == "nt"


def _done(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


def _log(text):
    try:
        from core import manager
        manager.write_log(text)
    except Exception:
        pass


DROPIN = """# Written by RedstonePanel for its game servers (minecraft-*.service) on Windows.
# The runner types `stop` into the server's console and waits for it to save and leave when the
# service is stopped or Windows shuts down, and writes an entry to the event log when a server
# starts, stops or crashes; a task sends the panel's notifications for those entries.
[Service]
X-RedstonePanel-StopCommand=stop
X-RedstonePanel-Events=yes
TimeoutStopSec=90
"""


def prepare():
    """Called when the panel starts: the folders, the drop-in every game server's unit gets,
    the notification task, and a Windows service for every unit file."""
    for d in (paths.UNIT_DIR, paths.JOURNAL_DIR, paths.SERVERS_ROOT, paths.JVM_ROOT, paths.RUN_DIR):
        os.makedirs(d, exist_ok=True)
    dropin = os.path.join(paths.UNIT_DIR, "minecraft-.service.d")
    os.makedirs(dropin, exist_ok=True)
    path = os.path.join(dropin, "redstonepanel.conf")
    try:
        with open(path, encoding="utf-8") as f:
            current = f.read()
    except OSError:
        current = None
    if current != DROPIN:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(DROPIN)
    try:
        r = _ensure_event_task()
        if r.returncode != 0:
            _log(f"[WARNING] Couldn't set up the notification task: {(r.stderr or r.stdout).strip()[:300]}")
    except (OSError, subprocess.SubprocessError) as e:
        _log(f"[WARNING] Couldn't set up the notification task: {e}")
    reload(quiet=True)


# ---------------------------------------------------------------------------
# What the runner recorded
# ---------------------------------------------------------------------------
def _full(unit_name):
    """"minecraft-java" -> "minecraft-java.service": systemctl takes either, so callers pass either."""
    unit_name = str(unit_name)
    return unit_name if unit_name.endswith((SUFFIX, ".timer")) else unit_name + SUFFIX


def _json(unit_name, name):
    try:
        with open(os.path.join(paths.journal_dir(unit_name), name), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _service_name(unit_name):
    return unit_name[:-len(SUFFIX)] if unit_name.endswith(SUFFIX) else unit_name


def _task_name(timer):
    return TASK_FOLDER + os.path.splitext(timer)[0]


def _is_service_unit(unit_name, spec=None):
    """True for a unit that is a Windows service: a .service that isn't a template instance or a
    one-off (those are started by a task)."""
    if not unit_name.endswith(SUFFIX) or "@" in unit_name:
        return False
    spec = units.load(unit_name) if spec is None else spec
    return spec is not None and units.get(spec, "Service", "Type", "simple") != "oneshot"


def _states(unit_name):
    """(ActiveState, SubState, status.json) of a unit."""
    unit_name = _full(unit_name)
    if unit_name.endswith(".timer"):
        on = _task_exists(unit_name)
        return ("active", "waiting", {}) if on else ("inactive", "dead", {})
    status = _json(unit_name, "status.json")
    if "@" in unit_name or not unit_name.endswith(SUFFIX):
        return status.get("state", "inactive"), status.get("sub", "dead"), status
    scm, _pid = _win.service_status(_service_name(unit_name))
    if scm == "running":
        if status.get("state") == "activating":
            return "activating", status.get("sub", "auto-restart"), status
        return "active", "running", status
    if scm == "starting":
        return "activating", "start", status
    if scm == "stopping":
        return "deactivating", "stop", status
    if status.get("state") == "failed" or (scm == "stopped" and status.get("state") in ("active", "activating",
                                                                                         "deactivating")):
        return "failed", "failed", status          # ended badly, or the runner itself was killed
    return "inactive", "dead", status


# ---------------------------------------------------------------------------
# The raw command: the few systemctl verbs the panel's features still spell out
# ---------------------------------------------------------------------------
def systemctl(*args, timeout=None, env=None):
    """Does what `systemctl ARGS` would, for the verbs the panel uses. Returns a CompletedProcess."""
    now = "--now" in args
    args = [a for a in args if a not in ("--now", "--quiet", "-q", "--no-block")]
    if not args:
        return _done(1, stderr="No verb.")
    verb, rest = args[0], args[1:]
    try:
        if verb == "daemon-reload":
            reload(quiet=True)
            return _done()
        if verb in ("is-active", "is-enabled") and rest:
            out = unit_state(rest[0], verb)
            return _done(0 if out in ("active", "enabled") else 3, out + "\n")
        if verb in ("start", "stop", "restart", "enable", "disable") and rest:
            for u in rest:
                if u.endswith(".timer"):
                    enable_schedule_now(u) if verb in ("start", "restart", "enable") else disable_schedule(u)
                    continue
                control(u, verb, quiet=True)
                if now and verb in ("enable", "disable"):
                    control(u, "start" if verb == "enable" else "stop", quiet=True)
            return _done()
        if verb == "show" and rest:
            props = [rest[i + 1] for i, a in enumerate(rest[:-1]) if a == "-p"]
            names = [a for i, a in enumerate(rest) if not a.startswith("-") and (i == 0 or rest[i - 1] != "-p")]
            if "--value" in rest and len(props) == 1 and len(names) == 1:
                return _done(0, show(names[0], props[0]) + "\n")
            return _done(0, show_many(names, ",".join(props).split(",")))
        if verb == "reset-failed":
            reset_failed(*rest)
            return _done()
    except OSError as e:
        return _done(1, stderr=str(e))
    return _done(1, stderr=f"systemctl {verb} isn't something the panel does on Windows.")


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------
def unit_state(unit_name, verb="is-active", timeout=None):
    """systemd's one-word answer about a unit: "active", "inactive", "failed", "enabled", ..."""
    unit_name = _full(unit_name)
    if verb == "is-enabled":
        if unit_name.endswith(".timer"):
            return "enabled" if _task_exists(unit_name) else "disabled"
        try:
            cfg = _win.service_config(_service_name(unit_name))
        except OSError:
            cfg = None
        if cfg is None:
            return "not-found"
        return "enabled" if cfg["start"] == "auto" else "disabled"
    return _states(unit_name)[0]


def state(server, timeout=None):
    """"active", "inactive", "failed", "activating", ... for a game server."""
    return unit_state(unit(server), timeout=timeout)


def is_active(server):
    return state(server) == "active"


def _utc(epoch):
    if not epoch:
        return ""
    t = datetime.datetime.fromtimestamp(float(epoch), datetime.timezone.utc)
    return f"{units.DAYS[t.weekday()]} {t:%Y-%m-%d %H:%M:%S} UTC"


def _properties(unit_name):
    unit_name = _full(unit_name)
    spec = units.load(unit_name)
    active, sub, status = _states(unit_name)
    props = {"Id": unit_name, "LoadState": "loaded" if spec is not None else "not-found",
             "ActiveState": active, "SubState": sub, "Result": status.get("result", "success") or "success",
             "NRestarts": str(status.get("restarts", 0) or 0), "MainPID": str(status.get("pid", 0) or 0),
             "ExecMainPID": str(status.get("pid", 0) or 0),
             "InvocationID": status.get("invocation", ""),
             "ExecMainStatus": str(status.get("exit_status", "") or 0),
             "ExecStart": units.get(spec, "Service", "ExecStart", ""),
             "WorkingDirectory": units.get(spec, "Service", "WorkingDirectory", ""),
             "Description": units.get(spec, "Unit", "Description", ""),
             "MemoryCurrent": "[not set]", "CPUUsageNSec": "[not set]", "MemoryMax": "infinity",
             "CPUQuotaPerSecUSec": "infinity", "ActiveEnterTimestampMonotonic": "0",
             "ActiveEnterTimestamp": "", "NextElapseUSecRealtime": "", "LastTriggerUSec": ""}
    if spec is not None:
        from core.platform.windows import jobs
        memory, cores = jobs.limits_from_spec(spec, units.get)
        props["MemoryMax"] = str(memory) if memory else "infinity"
        props["CPUQuotaPerSecUSec"] = jobs.systemd_quota(cores)
    if active == "active":
        usage = _json(unit_name, "usage.json")
        if usage and time.time() - float(usage.get("at", 0) or 0) < 30:
            props["MemoryCurrent"] = str(int(usage.get("memory") or 0))
            props["CPUUsageNSec"] = str(int(usage.get("cpu_nsec") or 0))
        if status.get("started_monotonic"):
            props["ActiveEnterTimestampMonotonic"] = str(int(float(status["started_monotonic"]) * 1e6))
        props["ActiveEnterTimestamp"] = _utc(status.get("started"))
    if unit_name.endswith(".timer"):
        nxt = _next(unit_name)
        props["NextElapseUSecRealtime"] = _utc(nxt.timestamp()) if nxt else ""
        last = _json(_timer_service(unit_name), "status.json").get("last_trigger")
        props["LastTriggerUSec"] = _utc(last)
    return props


def show(unit_name, prop, *options, timeout=None):
    """One property of a unit, as `systemctl show -p PROP --value` prints it."""
    value = _properties(unit_name).get(prop, "")
    if prop == "ActiveEnterTimestamp" and "--timestamp=unix" in options:
        started = _states(unit_name)[2].get("started")
        return f"@{int(started)}" if started and value else ""
    return value


def exec_start(server):
    """The command line the server's unit starts."""
    return units.get(units.load(unit(server)), "Service", "ExecStart", "")


def run_as(server):
    """The account the server's unit runs as: its User= ("" when none is set: the server's own
    virtual account), or None when there is no such unit."""
    loaded = units.load(unit(server))
    if not loaded:
        return None
    return units.get(loaded, "Service", "User", "").strip()


def working_dir(server):
    """The folder the server's unit runs in, or "" when there is no such unit."""
    return units.get(units.load(unit(server)), "Service", "WorkingDirectory", "")


def show_many(units, props, timeout=10):
    """Several units and properties at once, in `systemctl show`'s form: blocks of KEY=VALUE
    separated by blank lines. Times are in UTC."""
    blocks = []
    for u in units:
        p = _properties(u)
        blocks.append("\n".join(f"{k}={p.get(k, '')}" for k in props))
    return "\n\n".join(blocks) + "\n"


def started_at(server, timeout=10):
    """When the server last started (Unix time), or None."""
    active, _sub, status = _states(unit(server))
    return int(status["started"]) if active == "active" and status.get("started") else None


def _owned_units():
    try:
        return [n for n in os.listdir(paths.UNIT_DIR) if n.endswith(SUFFIX) and "@" not in n]
    except OSError:
        return []


def failed(*patterns, timeout=10):
    """[(unit, load state)] for failed units matching the patterns ("minecraft*")."""
    import fnmatch
    out = []
    for u in sorted(_owned_units()):
        if patterns and not any(fnmatch.fnmatch(u, p) or fnmatch.fnmatch(u, p + SUFFIX) for p in patterns):
            continue
        if _states(u)[0] == "failed":
            out.append((u, "loaded"))
    return out


def reset_failed(*units, timeout=None):
    """Forgets that these units failed."""
    for u in map(_full, units):
        path = os.path.join(paths.journal_dir(u), "status.json")
        data = _json(u, "status.json")
        if data.get("state") in ("failed", "active", "activating", "deactivating") \
                and _win.service_status(_service_name(u))[0] in ("stopped", None):
            data.update(state="inactive", sub="dead", result="success")
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f)
            except OSError:
                pass
    return _done()


def queued_jobs(server, timeout=5):
    """What the server has been asked to do and hasn't finished: ["stop"] while it is being
    stopped on request, else []. (In the notification hook, the runner says whether the stop
    was asked for.)"""
    if os.environ.get("RP_STOP_REQUESTED") == "1":
        return ["stop"]
    status = _json(unit(server), "status.json")
    return ["stop"] if status.get("state") == "deactivating" else []


def name_free(server):
    """False when Windows already has a service of this name, whoever made it."""
    try:
        return _win.service_config(server) is None
    except OSError:
        return False


def unit_files(prefix="minecraft", suffix=SUFFIX):
    """The unit files in the panel's unit folder whose name starts with prefix, e.g.
    ["minecraft-java.service"]. Top level only."""
    try:
        with os.scandir(paths.UNIT_DIR) as it:
            return [e.name for e in it if e.name.startswith(prefix) and e.name.endswith(suffix)]
    except OSError:
        return []


# ---------------------------------------------------------------------------
# Changing things
# ---------------------------------------------------------------------------
def _register(unit_name, spec=None):
    """Makes the Windows service for a unit file (or brings it in line with the file) and gives
    its account its folders. Returns the service name, or None when the unit isn't a service."""
    unit_name = _full(unit_name)
    spec = units.load(unit_name) if spec is None else spec
    if not _is_service_unit(unit_name, spec):
        return None
    name = _service_name(unit_name)
    game = name.startswith(GAME_PREFIX)
    # Phantom (1.23) is other people's code too: its own account, which may read its program only
    phantom = name.startswith(PHANTOM_PREFIX) and bool(units.get(spec, "Unit", "X-RedstonePanel-Server"))
    command = subprocess.list2cmdline(_win.runner_command("service", unit_name))
    description = units.get(spec, "Unit", "Description", name)
    journal = paths.journal_dir(unit_name)
    os.makedirs(journal, exist_ok=True)
    account = _win.service_account(name) if game or phantom else None
    created = _win.ensure_service(name, command, f"RedstonePanel: {description}",
                                  f"{description}. Managed by RedstonePanel; described by "
                                  f"{paths.unit_file(unit_name)}.", account)
    if phantom and created:
        sid = _win.service_sid(name)
        _win.grant(journal, sid)
        if os.path.isdir(paths.PHANTOM_DIR):
            _win.grant(paths.PHANTOM_DIR, sid, rights="RX")
    if game:
        # The server's own account: its folder and its output, nothing else
        folder = units.get(spec, "Service", "WorkingDirectory", "")
        marker = os.path.join(journal, "granted.json")
        try:
            with open(marker, encoding="utf-8") as f:
                granted = json.load(f).get("folder")
        except (OSError, ValueError, AttributeError):
            granted = None
        if created or granted != folder:
            sid = _win.service_sid(name)
            _win.grant(journal, sid)
            if folder and os.path.isdir(folder):
                _win.grant(folder, sid)
                with open(marker, "w", encoding="utf-8") as f:
                    json.dump({"folder": folder}, f)
        _docker_access(name, folder, units.get(spec, "Service", "X-RedstonePanel-Container") == "docker", journal)
    return name


def _docker_access(name, folder, docker, journal):
    """1.43: a Docker server's account may use Docker Desktop (docker-users) and Docker Desktop
    may open its folder; a server that goes back to being a service loses both. Done once per
    change (docker.json in its journal folder)."""
    from core.platform.windows import containers
    marker = os.path.join(journal, "docker.json")
    try:
        with open(marker, encoding="utf-8") as f:
            had = json.load(f)
    except (OSError, ValueError):
        had = None
    want = {"docker": True, "folder": folder} if docker else None
    if had == want or (had is None and not docker):
        return
    if had and had.get("folder") and (not docker or had.get("folder") != folder) and os.path.isdir(had["folder"]):
        containers._share_folder(had["folder"], share=False)
    ok, why = containers._allow_account(_win.service_account(name), allow=docker)
    if not ok:
        _log(f"[WARNING] Couldn't {'add' if docker else 'remove'} {name}'s account "
             f"{'to' if docker else 'from'} docker-users: {why}")
    if docker and folder and os.path.isdir(folder):
        shared, why2 = containers._share_folder(folder)
        if not shared:
            _log(f"[WARNING] Couldn't let Docker Desktop into {folder}: {why2}")
        ok = ok and shared
    if not ok:
        return                                       # tried again at the next registration
    if docker:
        with open(marker, "w", encoding="utf-8") as f:
            json.dump(want, f)
    else:
        try:
            os.remove(marker)
        except OSError:
            pass


def _is_windows_own(cfg):
    """True for a service whose program is in the Windows folder (svchost.exe and the rest of
    Windows itself). No game server's service is; the panel must never stop one of these."""
    command = ((cfg or {}).get("command") or "").strip().strip('"').lower().replace("/", "\\")
    root = os.environ.get("SystemRoot", "C:\\Windows").lower().rstrip("\\") + "\\"
    return command.startswith(root) or command.startswith("\\systemroot\\") or command.startswith("%systemroot%")


def other_enabled(service):
    """True when a Windows service the panel didn't make starts with Windows."""
    try:
        cfg = _win.service_config(service)
    except OSError:
        cfg = None
    return bool(cfg) and cfg["start"] == "auto"


def other_control(service, action):
    """start, stop, enable or disable a Windows service the panel didn't make. Only
    core/found.py uses this, and only after an admin chose to hand that server to the panel (or
    back). "disable" sets it to start by hand, so it stays as its owner made it otherwise."""
    if action not in ("start", "stop", "enable", "disable"):
        raise ValueError(action)
    cfg = _win.service_config(service)
    if cfg is None:
        raise OSError(f"There is no service {service}.")
    if _win.is_ours(cfg) or service.lower() == _win.PANEL_SERVICE:
        raise OSError(f"{service} is one of the panel's own services.")
    if _is_windows_own(cfg):
        raise OSError(f"{service} is part of Windows, not a game server's service; it was left alone.")
    _log(f"[SERVICE] {action} {service} (not one of the panel's)")
    if action == "start":
        _win.start_service(service)
    elif action == "stop":
        _win.stop_service(service)
    else:
        _win.set_start(service, "auto" if action == "enable" else "manual")
    return _done()


def _change(args, elevate=False, quiet=False, timeout=None):
    return systemctl(*args, timeout=timeout)


def control(unit_name, action, elevate=False, quiet=False):
    """start, stop, restart, enable or disable any unit by its full name."""
    unit_name = _full(unit_name)
    if action in ("start", "restart"):
        from core import platform as _platform      # sleep mode (1.26) lets go of the port first
        _platform.before_start(unit_name)
    if unit_name.endswith(".timer"):
        return systemctl(action, unit_name)
    name = _service_name(unit_name)
    if not quiet:
        _log(f"[SERVICE] {action} {name}")
    try:
        if "@" not in unit_name:
            existing = _win.service_config(name)
            if existing is not None and not _win.is_ours(existing):
                raise _win.NotOurs(f"Windows has a service named {name} that RedstonePanel didn't make; it was left alone.")
        if action in ("start", "restart", "enable") and _register(unit_name) is None:
            if "@" in unit_name or units.load(unit_name) is not None:      # a one-off unit: run it now
                if action != "enable":
                    _win.spawn_detached(_win.runner_command("run", unit_name))
                return _done()
            raise OSError(f"There is no unit {unit_name}.")
        if action == "start":
            _win.start_service(name)
        elif action == "stop":
            _win.stop_service(name)
        elif action == "restart":
            _win.stop_service(name)
            _win.start_service(name)
        elif action == "enable":
            _win.set_start(name, "auto")
        elif action == "disable":
            if _win.service_config(name) is not None:
                _win.set_start(name, "manual")
        else:
            raise OSError(f"Unknown action '{action}'.")
    except OSError as e:
        if not quiet:
            _log(f"[WARNING] {action} {name}: {e}")
        return _done(1, stderr=str(e))
    return _done()


def start(server, elevate=False, quiet=False):
    return control(unit(server), "start", elevate, quiet)


def stop(server, elevate=False, quiet=False):
    return control(unit(server), "stop", elevate, quiet)


def restart(server, elevate=False, quiet=False):
    return control(unit(server), "restart", elevate, quiet)


def enable(server, elevate=False, quiet=False):
    return control(unit(server), "enable", elevate, quiet)


def disable(server, elevate=False, quiet=False):
    return control(unit(server), "disable", elevate, quiet)


def reload(elevate=False, quiet=False):
    """Brings Windows in line with the unit files: a service for every unit that should have
    one, and none left behind for a unit whose file is gone (what daemon-reload is for)."""
    wanted = set()
    for u in _owned_units():
        try:
            name = _register(u)
        except OSError as e:
            _log(f"[WARNING] Couldn't set up the Windows service for {u}: {e}")
            continue
        if name:
            wanted.add(name.lower())
    try:
        existing = _win.list_services(OWNED_PREFIXES)
    except OSError:
        existing = []
    for name in existing:
        if name.lower() in wanted or name.lower() == _win.PANEL_SERVICE:
            continue
        try:
            cfg = _win.service_config(name)
            if not _win.is_ours(cfg):
                continue                              # not one of ours
            if f" {TASK_FLAG} " in (cfg.get("command") or ""):
                continue                              # setting a new server up (run_as_server)
            _win.stop_service(name, wait=120)
            _forget_docker(name)
            _win.delete_service(name)
        except OSError as e:
            _log(f"[WARNING] Couldn't remove the Windows service {name}: {e}")
    return _done()


def _forget_docker(name):
    """A Docker server's service is going away: its account leaves docker-users first, while
    Windows can still name the account (1.43). Found on a real PC: it stayed in the group."""
    journal = paths.journal_dir(_full(name))
    marker = os.path.join(journal, "docker.json")
    if not os.path.exists(marker):
        return
    from core.platform.windows import containers
    ok, why = containers._allow_account(_win.service_account(name), allow=False)
    if not ok:
        _log(f"[WARNING] Couldn't remove {name}'s account from docker-users: {why}")
        return
    try:
        os.remove(marker)
    except OSError:
        pass


def restart_panel():
    """Restarts the panel's own service, from outside it. Returns the exit code."""
    _win.spawn_detached(_win.runner_command("exec", "redstonepanel-restart.service", "--",
                                            "python", "-c",
                                            "import sys,time;sys.path.insert(0,r'%s');"
                                            "from core.platform.windows import _win;"
                                            "_win.stop_service('redstonepanel');time.sleep(1);"
                                            "_win.start_service('redstonepanel')" % paths.APP_DIR))
    return 0


def panel_state():
    return {"running": "active", "starting": "activating", "stopping": "deactivating",
            "stopped": "inactive"}.get(_win.service_status(_win.PANEL_SERVICE)[0], "inactive")


# ---------------------------------------------------------------------------
# Schedules (Task Scheduler)
# ---------------------------------------------------------------------------
def _timer_service(timer):
    """The unit a timer starts: its own name with .service."""
    return os.path.splitext(timer)[0] + SUFFIX


def _task_exists(timer):
    try:
        return _win.quiet(["schtasks", "/Query", "/TN", _task_name(timer)], timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _create_task(name, xml):
    fd, path = tempfile.mkstemp(suffix=".xml", prefix="rp-task-")
    try:
        with os.fdopen(fd, "w", encoding="utf-16") as f:
            f.write(xml)
        return _win.quiet(["schtasks", "/Create", "/TN", name, "/XML", path, "/F"], timeout=60)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _calendars(spec):
    """Every OnCalendar= value of a timer (opening hours write several, 1.39)."""
    return list((spec or {}).get("Timer", {}).get("OnCalendar") or [])


def _next(timer):
    calendars = _calendars(units.load(timer))
    if not calendars or not _task_exists(timer):
        return None
    try:
        return units.next_run_any(calendars)
    except units.CalendarError:
        return None


def enable_schedule_now(timer):
    """Makes (or replaces) the task for a .timer file, without the activity log."""
    spec = units.load(timer)
    calendar = _calendars(spec)
    if not calendar:
        return _done(1, stderr=f"{timer} has no schedule.")
    service = _timer_service(timer)
    run = _win.runner_command("run", service)
    try:
        xml = units.task_xml(run[0], subprocess.list2cmdline(run[1:]), calendar,
                             units.get(spec, "Unit", "Description", timer),
                             catch_up=units.get(spec, "Timer", "Persistent", "false").lower() == "true",
                             start=datetime.datetime.now(), working_dir=paths.APP_DIR)
    except units.CalendarError as e:
        return _done(1, stderr=str(e))
    return _create_task(_task_name(timer), xml)


def enable_schedule(timer):
    """Turns a schedule on with what its file says now."""
    r = enable_schedule_now(timer)
    _log(f"[SERVICE] schedule {os.path.splitext(timer)[0]} "
         + ("set in Task Scheduler" if r.returncode == 0 else f"could not be set: {(r.stderr or r.stdout).strip()}"))
    return r


def disable_schedule(timer):
    """Turns a schedule off: its task is removed."""
    return _win.quiet(["schtasks", "/Delete", "/TN", _task_name(timer), "/F"], timeout=60)


def schedule_enabled(timer):
    return _task_exists(timer)


def next_run(timer):
    """When the schedule fires next ("Mon 2026-11-23 04:00:00", this machine's time), or None."""
    nxt = _next(timer)
    return units.systemd_time(nxt) if nxt else None


def next_run_epoch(timer):
    """When the schedule fires next as Unix time, or None."""
    nxt = _next(timer)
    return int(nxt.timestamp()) if nxt else None


def _ensure_event_task():
    """The task that sends started/stopped/crashed notifications for what game servers write to
    the event log, as the system (so it works while the panel is stopped)."""
    run = _win.runner_command("event")
    xml = units.event_task_xml(run[0], subprocess.list2cmdline(run[1:]), _win.GROUP, (10, 11),
                               "RedstonePanel: notifications when a game server starts, stops or crashes")
    return _create_task(TASK_FOLDER + "notifications", xml)


# ---------------------------------------------------------------------------
# One-off work outside the panel's own service
# ---------------------------------------------------------------------------
def start_later(server, seconds=20, timeout=10):
    """Starts the server in `seconds` seconds, whatever happens to the caller meanwhile."""
    _win.spawn_detached(_win.runner_command("later", str(int(seconds)), unit(server)))
    return _done()


def can_detach():
    return True


def run_detached(name, command, description=None, low_priority=False, no_block=False, timeout=30,
                 program="systemd-run"):
    """Runs command in a process of its own, its output kept as unit `name`, so it outlives the
    panel's service. Returns a CompletedProcess."""
    unit_name = name if name.endswith(SUFFIX) else name + SUFFIX
    try:
        _win.spawn_detached(_win.runner_command("exec", unit_name, "--", *command))
    except OSError as e:
        return _done(1, stderr=str(e))
    return _done()


# ---------------------------------------------------------------------------
# A program as a server's own account (1.23: mod loader installers)
# ---------------------------------------------------------------------------
TASK_FLAG = "--task"


def task_command(unit_name, task):
    """The service command line that runs one task (argv, cwd, env, timeout) as the service's
    account instead of the server. It still reads "runner.py service UNIT", so it is the panel's."""
    import base64
    blob = base64.urlsafe_b64encode(json.dumps(task, separators=(",", ":")).encode("utf-8")).decode("ascii")
    return subprocess.list2cmdline(_win.runner_command("service", unit_name, TASK_FLAG, blob))


def run_as_server(server, argv, cwd, env=None, timeout=None):
    """Runs argv in cwd as the server's own account (NT SERVICE\\<server>) and waits for it.
    Windows only starts a program as a virtual account through that account's service, so the
    server's service is pointed at the task for one run (made for the occasion if the server is
    new), started, and put back. The server must be stopped. Returns a CompletedProcess with the
    output; raises subprocess.TimeoutExpired when it runs past timeout."""
    unit_name = unit(server)
    state, _pid = _win.service_status(server)
    if state not in (None, "stopped"):
        return _done(1, stderr=f"{server} is running; it must be stopped first.")
    if state is not None and not _win.is_ours(_win.service_config(server)):
        return _done(1, stderr=f"Windows has a service named {server} that RedstonePanel didn't make.")
    journal = paths.journal_dir(unit_name)
    os.makedirs(journal, exist_ok=True)
    out_path, result_path = os.path.join(journal, "task-output.log"), os.path.join(journal, "task-result.json")
    for f in (out_path, result_path):
        try:
            os.remove(f)
        except OSError:
            pass
    temp = os.path.join(cwd, ".redstonepanel-temp")
    os.makedirs(temp, exist_ok=True)
    env = dict(env or {}, TEMP=temp, TMP=temp)
    task = {"argv": [str(a) for a in argv], "cwd": cwd, "env": env, "timeout": timeout}
    _win.ensure_service(server, task_command(unit_name, task), f"RedstonePanel: {server} (setting up)",
                        f"Setting up {server}. Managed by RedstonePanel.", _win.service_account(server))
    sid = _win.service_sid(server)
    _win.grant(journal, sid)
    _win.grant(cwd, sid)
    try:
        _win.inherit_rights_below(cwd)
    except (OSError, AttributeError):
        pass
    timed_out = False
    try:
        _win.start_service(server, wait=60)
        deadline = time.time() + (timeout or 3600) + 30
        while _win.service_status(server)[0] not in ("stopped", None):
            if time.time() > deadline:
                timed_out = True
                _win.stop_service(server, wait=60)
                break
            time.sleep(1)
    finally:
        try:
            if units.load(unit_name) is not None:
                _register(unit_name)                     # back to running the server
            else:
                _win.delete_service(server)              # a new server: made again with its unit
        except OSError as e:
            _log(f"[WARNING] Couldn't put the service {server} back after setting it up: {e}")
        shutil.rmtree(temp, ignore_errors=True)
    try:
        with open(out_path, encoding="utf-8", errors="replace") as f:
            output = f.read()
    except OSError:
        output = ""
    if timed_out:
        raise subprocess.TimeoutExpired(argv, timeout or 0, output)
    try:
        with open(result_path, encoding="utf-8") as f:
            code = int(json.load(f).get("code"))
    except (OSError, ValueError, TypeError, AttributeError):
        return _done(1, stdout=output, stderr="The task didn't say how it ended.")
    return subprocess.CompletedProcess(argv, code, output, "")


def run_as_helper(name, argv, cwd, readable=(), writable=(), env=None, timeout=None, low_priority=True):
    """1.30: runs argv (a map renderer or converter: other people's code) as an account of its own,
    NT SERVICE\\<name>, through a service made for the one run and removed after it, and waits.
    The account gets read rights on `readable` (the world, Java, the tool) and change rights on
    `writable` (where the map goes), nothing else; unlike run_as_server() the game server can keep
    running. Returns a CompletedProcess with the output; raises subprocess.TimeoutExpired."""
    unit_name = name + SUFFIX
    state, _pid = _win.service_status(name)
    if state not in (None, "stopped"):
        return _done(1, stderr=f"{name} is already running.")
    if state is not None and not _win.is_ours(_win.service_config(name)):
        return _done(1, stderr=f"Windows has a service named {name} that RedstonePanel didn't make.")
    journal = paths.journal_dir(unit_name)
    os.makedirs(journal, exist_ok=True)
    out_path, result_path = os.path.join(journal, "task-output.log"), os.path.join(journal, "task-result.json")
    for f in (out_path, result_path):
        try:
            os.remove(f)
        except OSError:
            pass
    temp = os.path.join(writable[0] if writable else cwd, ".redstonepanel-temp")
    os.makedirs(temp, exist_ok=True)
    env = dict(env or {}, TEMP=temp, TMP=temp)
    task = {"argv": [str(a) for a in argv], "cwd": cwd, "env": env, "timeout": timeout, "low": bool(low_priority)}
    _win.ensure_service(name, task_command(unit_name, task), f"RedstonePanel: {name}",
                        "Draws a world map once. Managed by RedstonePanel.", _win.service_account(name))
    sid = _win.service_sid(name)
    _win.grant(journal, sid)
    for p in readable:
        if os.path.exists(p):
            _win.grant(p, sid, "RX")
    for p in writable:
        os.makedirs(p, exist_ok=True)
        _win.grant(p, sid, "M")
    timed_out = False
    try:
        _win.start_service(name, wait=60)
        deadline = time.time() + (timeout or 3600) + 30
        while _win.service_status(name)[0] not in ("stopped", None):
            if time.time() > deadline:
                timed_out = True
                _win.stop_service(name, wait=60)
                break
            time.sleep(1)
    finally:
        try:
            _win.delete_service(name)
        except OSError as e:
            _log(f"[WARNING] Couldn't remove the service {name} after its run: {e}")
        shutil.rmtree(temp, ignore_errors=True)
    try:
        with open(out_path, encoding="utf-8", errors="replace") as f:
            output = f.read()
    except OSError:
        output = ""
    if timed_out:
        raise subprocess.TimeoutExpired(argv, timeout or 0, output)
    try:
        with open(result_path, encoding="utf-8") as f:
            code = int(json.load(f).get("code"))
    except (OSError, ValueError, TypeError, AttributeError):
        return _done(1, stdout=output, stderr="The task didn't say how it ended.")
    return subprocess.CompletedProcess(argv, code, output, "")


# ---------------------------------------------------------------------------
# Limits
# ---------------------------------------------------------------------------
def set_runtime_limits(server, memory_max=None, cpu=None, unit_name=None, swap_off=False):
    """Applies a memory cap (bytes) and processor share (cores, e.g. 1.5) to a running server now,
    without a restart: the runner's Job Object, opened by its name (jobs.py). None lifts that
    limit. The drop-in (core/perf.py) is what the next start reads."""
    from core.platform.windows import jobs
    h = jobs.open_named(unit(server))
    if not h:
        return _done(0, stdout="not running")           # the drop-in applies when it starts
    try:
        jobs.set_limits(h, memory_max, cpu)
    except OSError as e:
        return _done(1, stderr=str(e))
    finally:
        jobs.close(h)
    _log(f"{unit(server)}: limits now memory={memory_max or 'none'} cpu={cpu or 'none'}")
    return _done()


def limit_counters(server, unit_name=None):
    """How the server's hard limits held it back while running: {"throttled_usec": None (Windows
    doesn't count time held back by its processor cap), "memory_max_events": times it reached its
    memory limit (0 or 1 per run), "oom_kills": None}."""
    usage = _json(unit(server), "usage.json") or {}
    hits = usage.get("memory_limit_hits")
    return {"throttled_usec": None, "memory_max_events": int(hits) if isinstance(hits, (int, float)) else None,
            "oom_kills": None}


# ---------------------------------------------------------------------------
# Logs
# ---------------------------------------------------------------------------
def _records(unit_name, since=None, invocation=None):
    """[(time, run id, text)] the unit printed, oldest first, from output.log and its rotations."""
    unit_name = _full(unit_name) if unit_name else unit_name
    base = os.path.join(paths.journal_dir(unit_name), "output.log")
    out = []
    for path in [f"{base}.{i}" for i in (3, 2, 1)] + [base]:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    parts = line.rstrip("\n").split(" ", 2)
                    if len(parts) < 2:
                        continue
                    try:
                        t = float(parts[0])
                    except ValueError:
                        continue
                    if since and t < since:
                        continue
                    if invocation and parts[1] != invocation:
                        continue
                    out.append((t, parts[1], parts[2] if len(parts) > 2 else ""))
        except OSError:
            continue
    return out


def log(unit_name=None, lines=None, output="cat", since=None, invocation=None, quiet=False, timeout=None):
    """What a unit printed, as one string. See log_result()."""
    return log_result(unit_name, lines, output, since, invocation, quiet, timeout).stdout


def log_result(unit_name=None, lines=None, output="cat", since=None, invocation=None, quiet=False, timeout=None):
    """What a unit printed, as a CompletedProcess (stdout, stderr, returncode).

    lines: only the last N. output: "cat" (the text alone), "short-unix" (with a Unix time in
    front) or None (a readable time in front). since: a Unix time. invocation: one run of the
    unit in place of the unit name."""
    if invocation and not unit_name:
        return _done(1, stderr="A run needs its unit on Windows.")
    records = _records(unit_name, since, invocation)
    if lines is not None:
        records = records[-int(lines):] if int(lines) > 0 else []
    name = _service_name(unit_name or "")
    if output == "cat":
        text = "".join(f"{r[2]}\n" for r in records)
    elif output == "short-unix":
        text = "".join(f"{r[0]:.6f} {os.environ.get('COMPUTERNAME', 'windows')} {name}[0]: {r[2]}\n" for r in records)
    else:
        text = "".join(f"{time.strftime('%b %d %H:%M:%S', time.localtime(r[0]))} "
                       f"{os.environ.get('COMPUTERNAME', 'windows')} {name}[0]: {r[2]}\n" for r in records)
    return _done(0, text)


def run_log(server, invocation=None, lines=300, timeout=10):
    """What the server printed in one run, or its last lines when the run isn't known."""
    records = _records(unit(server), invocation=invocation)
    return "".join(f"{r[2]}\n" for r in records[-int(lines):])
