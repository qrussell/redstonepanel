"""Services, schedules and their logs in the panel image (1.41), where there is no systemd.

The panel writes the same unit files as on Linux (paths.UNIT_DIR, on its data volume) and this
module does what they say:

    game servers   `minecraft-<name>.service` units are Docker units (core/containers.py): their
                   `docker create` line is run with the server's folder as the daemon sees it,
                   then the container is started. Docker supervises it from there: its restart
                   policy is `unless-stopped` when the server starts with the machine (Start at
                   boot) and `on-failure` otherwise, so a crash restarts it and a stop sticks.
                   State, uptime, memory and CPU come from `docker inspect` and the engine's
                   stats; what it printed from `docker logs`.
    the panel's    other .service units (a schedule's `redstonepanel-backup@NAME.service`, the
    own units      SFTP service, one-off work) are programs the panel runs itself, their output
                   kept in paths.JOURNAL_DIR/<unit>/output.log, as on Windows.
    schedules      .timer units are run by a thread in the panel: while the panel's container
                   is stopped, scheduled backups and restarts don't run (the dashboard says so).

The answers are the Linux side's ("active", "inactive", "failed"; `systemctl show`'s KEY=VALUE
blocks), so the rest of the panel is the same code.
"""
import datetime
import json
import os
import signal
import subprocess
import sys
import threading
import time

from core.platform import paths
from core.platform.container import _docker
from core.platform.windows import units as unitfile  # pure Python: reads unit files on any system

SUFFIX = ".service"
STOP_WAIT = 90
TICK = 15                                        # seconds between the monitor's looks
_lock = threading.RLock()
_procs = {}                                      # unit -> {"proc", "invocation", "started", "mono", "kind"}
_busy = {}                                       # unit -> "start" / "stop" while the panel is doing it
_stats = {"at": 0, "rows": {}}
_last_state = {}                                 # game unit -> last ActiveState the monitor saw
_last_started = {}                               # game unit -> its container's StartedAt then
_threads = {"monitor": None}


def unit(server):
    return f"{server}{SUFFIX}"


def _full(unit_name):
    unit_name = str(unit_name)
    return unit_name if unit_name.endswith((SUFFIX, ".timer", ".slice")) else unit_name + SUFFIX


def _name(unit_name):
    return unit_name[:-len(SUFFIX)] if unit_name.endswith(SUFFIX) else unit_name


def _done(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


def _log(text):
    try:
        from core import manager
        manager.write_log(text)
    except Exception:
        pass


def available():
    """True when the engine behind the mounted socket answers."""
    return _docker.reachable()


# ---------------------------------------------------------------------------
# What the panel keeps about its units (on the data volume)
# ---------------------------------------------------------------------------
def _state_file():
    return os.path.join(paths.JOURNAL_DIR, "unitfile.json")


def _load():
    try:
        with open(_state_file(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data):
    os.makedirs(paths.JOURNAL_DIR, exist_ok=True)
    tmp = _state_file() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
    os.replace(tmp, _state_file())


def _get(section, key, default=None):
    with _lock:
        return (_load().get(section) or {}).get(key, default)


def _put(section, key, value):
    with _lock:
        data = _load()
        sec = data.setdefault(section, {})
        if value is None:
            sec.pop(key, None)
        else:
            sec[key] = value
        _save(data)


def _status(unit_name):
    return dict(_get("status", unit_name) or {})


def _set_status(unit_name, **values):
    with _lock:
        st = _status(unit_name)
        st.update(values)
        _put("status", unit_name, st)


# ---------------------------------------------------------------------------
# Unit kinds
# ---------------------------------------------------------------------------
def _spec(unit_name):
    return unitfile.load(_full(unit_name))


def _create_line(spec):
    """The `docker create ...` argv of a Docker unit, or None when the unit isn't one."""
    for line in (spec or {}).get("Service", {}).get("ExecStartPre") or []:
        argv = unitfile.split_command(line)
        if len(argv) > 2 and os.path.basename(argv[0]) == "docker" and argv[1] == "create":
            return argv
    return None


def _is_game(unit_name, spec=None):
    unit_name = _full(unit_name)
    if not unit_name.endswith(SUFFIX) or "@" in unit_name:
        return False
    spec = _spec(unit_name) if spec is None else spec
    return _create_line(spec) is not None


def _container(unit_name):
    return _name(_full(unit_name))


# ---------------------------------------------------------------------------
# States
# ---------------------------------------------------------------------------
def _game_state(unit_name, data):
    """(ActiveState, SubState) of a game server from its container's inspect answer."""
    busy = _busy.get(unit_name)
    if busy == "start":
        return "activating", "start"
    if busy == "stop":
        return "deactivating", "stop"
    st = (data or {}).get("State") or {}
    status = st.get("Status")
    if status == "running":
        return ("active", "running") if not st.get("Restarting") else ("activating", "auto-restart")
    if status == "restarting":
        return "activating", "auto-restart"
    if status == "paused":
        return "active", "running"
    if status == "removing":
        return "deactivating", "stop"
    if status in ("exited", "dead"):
        code = st.get("ExitCode", 0)
        if _status(unit_name).get("requested_stop") or code in (0, 130, 143):
            return "inactive", "dead"
        return "failed", "failed"
    return "inactive", "dead"


def _proc_state(unit_name):
    with _lock:
        row = _procs.get(unit_name)
    if row and row["proc"].poll() is None:
        if unitfile.get(_spec(unit_name), "Service", "Type", "simple") == "oneshot":
            return "activating", "start"
        return "active", "running"
    st = _status(unit_name)
    if st.get("state") in ("active", "activating"):
        return "inactive", "dead"                  # the panel restarted since: its child is gone
    return st.get("state", "inactive"), st.get("sub", "dead")


def _timer_state(timer):
    return ("active", "waiting") if _get("timers", timer) else ("inactive", "dead")


def _states(names):
    """{unit: (ActiveState, SubState, inspect or None)} for several units at once."""
    names = [_full(n) for n in names]
    games = [n for n in names if _is_game(n)]
    data = _docker.inspect_many([_container(n) for n in games]) if games else {}
    out = {}
    for n in names:
        if n in games:
            d = data.get(_container(n))
            out[n] = _game_state(n, d) + (d,)
        elif n.endswith(".timer"):
            out[n] = _timer_state(n) + (None,)
        else:
            out[n] = _proc_state(n) + (None,)
    return out


def _enabled(unit_name):
    unit_name = _full(unit_name)
    if unit_name.endswith(".timer"):
        return bool(_get("timers", unit_name))
    if unitfile.load(unit_name) is None:
        return None
    return bool(_get("enabled", unit_name))


def unit_state(unit_name, verb="is-active", timeout=None):
    """systemd's one-word answer about a unit: "active", "inactive", "failed", "enabled", ..."""
    unit_name = _full(unit_name)
    if verb == "is-enabled":
        on = _enabled(unit_name)
        return "not-found" if on is None else "enabled" if on else "disabled"
    if verb == "is-failed":
        return "failed" if _states([unit_name])[unit_name][0] == "failed" else "active"
    return _states([unit_name])[unit_name][0]


def state(server, timeout=None):
    return unit_state(unit(server), timeout=timeout)


def is_active(server):
    return state(server) == "active"


def _utc(epoch):
    if not epoch:
        return ""
    t = datetime.datetime.fromtimestamp(float(epoch), datetime.timezone.utc)
    return f"{unitfile.DAYS[t.weekday()]} {t:%Y-%m-%d %H:%M:%S} UTC"


def _epoch(text):
    """Docker's RFC 3339 time (nanoseconds, Z) -> Unix time, or None."""
    if not text or text.startswith("0001-"):
        return None
    try:
        base, _, frac = text.rstrip("Z").partition(".")
        t = datetime.datetime.strptime(base, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
        return t.timestamp() + (float("0." + frac[:6]) if frac[:6].isdigit() else 0)
    except ValueError:
        return None


def _limits(server):
    """(memory bytes or None, cores or None) from the limits drop-in core/perf.py writes."""
    from core import containers
    folder = os.path.join(paths.UNIT_DIR, containers.slice_name(server) + ".d")
    memory = cores = None
    try:
        names = sorted(n for n in os.listdir(folder) if n.endswith(".conf"))
    except OSError:
        names = []
    for n in names:
        try:
            with open(os.path.join(folder, n), encoding="utf-8") as f:
                spec = unitfile.parse(f.read())
        except OSError:
            continue
        for section in spec.values():
            mem = (section.get("MemoryMax") or [None])[-1]
            cpu = (section.get("CPUQuota") or [None])[-1]
            if mem:
                memory = int(mem) if mem.isdigit() else None
            if cpu and cpu.endswith("%") and cpu[:-1].isdigit():
                cores = int(cpu[:-1]) / 100
            elif "CPUQuota" in section and not cpu:
                cores = None
    return memory, cores


def _usage(names):
    """{container: (memory bytes, cpu nanoseconds)} from the engine's one-shot stats, kept for
    a few seconds (the dashboard and the minute sampler both ask)."""
    now = time.monotonic()
    if now - _stats["at"] < 5 and all(n in _stats["rows"] for n in names):
        return _stats["rows"]
    rows = {}
    try:
        for n in names:
            r = _docker.run(["container", "stats", "--no-stream", "--no-trunc", "--format", "{{json .}}", n],
                            timeout=20)
            raw = (r.stdout or "").strip().splitlines()
            if r.returncode == 0 and raw:
                rows[n] = _parse_stats(json.loads(raw[-1]), _stats["rows"].get(n), now)
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    _stats.update(at=now, rows={**_stats["rows"], **rows})
    return _stats["rows"]


_UNITS = {"b": 1, "kb": 1000, "kib": 1024, "mb": 1000 ** 2, "mib": 1024 ** 2, "gb": 1000 ** 3, "gib": 1024 ** 3,
          "tb": 1000 ** 4, "tib": 1024 ** 4}


def _bytes(text):
    import re
    m = re.match(r"\s*([0-9.]+)\s*([A-Za-z]*)", text or "")
    if not m:
        return None
    return int(float(m.group(1)) * _UNITS.get(m.group(2).lower() or "b", 1))


def _parse_stats(row, before, now):
    """`docker stats` gives memory used and a CPU percent: the percent is turned back into a
    running nanosecond counter (what systemd's CPUUsageNSec is), so perf.py's sums still work."""
    memory = _bytes(str(row.get("MemUsage", "")).split("/")[0])
    try:
        pct = float(str(row.get("CPUPerc", "0")).rstrip("%") or 0)
    except ValueError:
        pct = 0.0
    cpu = (before or (0, 0, now))[1]
    if before:
        cpu += int(pct / 100 * (now - before[2]) * 1e9)
    return memory or 0, cpu, now


def _properties(unit_name, st=None):
    unit_name = _full(unit_name)
    spec = _spec(unit_name)
    active, sub, data = st if st is not None else _states([unit_name])[unit_name]
    status = _status(unit_name)
    props = {"Id": unit_name, "LoadState": "loaded" if spec is not None else "not-found",
             "ActiveState": active, "SubState": sub, "Result": status.get("result", "success") or "success",
             "NRestarts": str(status.get("restarts", 0) or 0), "MainPID": "0", "ExecMainPID": "0",
             "InvocationID": status.get("invocation", ""), "ExecMainStatus": str(status.get("exit_status", 0) or 0),
             "ExecStart": unitfile.get(spec, "Service", "ExecStart", ""),
             "WorkingDirectory": unitfile.get(spec, "Service", "WorkingDirectory", ""),
             "Description": unitfile.get(spec, "Unit", "Description", ""), "User": unitfile.get(spec, "Service", "User", ""),
             "MemoryCurrent": "[not set]", "CPUUsageNSec": "[not set]", "MemoryMax": "infinity",
             "CPUQuotaPerSecUSec": "infinity", "ActiveEnterTimestampMonotonic": "0", "ActiveEnterTimestamp": "",
             "NextElapseUSecRealtime": "", "LastTriggerUSec": "", "UnitFileState": "",
             "ActiveEnterTimestampUnix": ""}
    on = _enabled(unit_name)
    props["UnitFileState"] = "" if on is None else "enabled" if on else "disabled"
    if data is not None:
        stt = data.get("State") or {}
        started = _epoch(stt.get("StartedAt"))
        props["NRestarts"] = str(data.get("RestartCount", 0) or 0)
        props["InvocationID"] = str(data.get("Id", ""))[:32]
        props["ExecMainStatus"] = str(stt.get("ExitCode", 0) or 0)
        props["MainPID"] = props["ExecMainPID"] = str(stt.get("Pid", 0) or 0)
        if active == "active" and started:
            props["ActiveEnterTimestamp"] = _utc(started)
            props["ActiveEnterTimestampUnix"] = str(int(started))
            props["ActiveEnterTimestampMonotonic"] = str(int(max(0.0, time.monotonic() - (time.time() - started)) * 1e6))
        if active == "failed":
            props["Result"] = "oom-kill" if stt.get("OOMKilled") else "exit-code"
        hc = data.get("HostConfig") or {}
        if hc.get("Memory"):
            props["MemoryMax"] = str(hc["Memory"])
        if hc.get("NanoCpus"):
            props["CPUQuotaPerSecUSec"] = f"{int(hc['NanoCpus']) // 1000}us"
    else:
        with _lock:
            row = _procs.get(unit_name)
        if row and active in ("active", "activating"):
            props["MainPID"] = props["ExecMainPID"] = str(row["proc"].pid)
            props["ActiveEnterTimestamp"] = _utc(row["started"])
            props["ActiveEnterTimestampUnix"] = str(int(row["started"]))
            props["ActiveEnterTimestampMonotonic"] = str(int(row["mono"] * 1e6))
    if unit_name.endswith(".timer"):
        nxt = _next(unit_name)
        props["NextElapseUSecRealtime"] = _utc(nxt) if nxt else ""
        props["LastTriggerUSec"] = _utc((_get("timers", unit_name) or {}).get("last") if _get("timers", unit_name) else None)
    return props


def show(unit_name, prop, *options, timeout=None):
    """One property of a unit, as `systemctl show -p PROP --value` prints it."""
    props = _properties(unit_name)
    if prop == "ActiveEnterTimestamp" and "--timestamp=unix" in options:
        v = props.get("ActiveEnterTimestampUnix")
        return f"@{v}" if v else ""
    if prop in ("MemoryCurrent", "CPUUsageNSec") and props["ActiveState"] == "active" and _is_game(unit_name):
        props.update(_usage_props(_container(_full(unit_name))))
    return props.get(prop, "")


def _usage_props(container):
    row = _usage([container]).get(container)
    return {"MemoryCurrent": str(row[0]), "CPUUsageNSec": str(row[1])} if row else {}


def exec_start(server):
    return unitfile.get(unitfile.load(unit(server)), "Service", "ExecStart", "")


def working_dir(server):
    return unitfile.get(unitfile.load(unit(server)), "Service", "WorkingDirectory", "")


def run_as(server):
    """User= of the server's unit ("" when none: a container server, whose account is in its
    record), or None when there is no such unit."""
    loaded = unitfile.load(unit(server))
    if not loaded:
        return None
    return unitfile.get(loaded, "Service", "User", "").strip()


def show_many(units, props, timeout=10):
    """Several units and properties at once, in `systemctl show`'s form."""
    names = [_full(u) for u in units]
    states = _states([n for n in names if not n.endswith(".slice")])
    wants_usage = any(p in ("MemoryCurrent", "CPUUsageNSec") for p in props)
    running = [_container(n) for n in names if n in states and states[n][0] == "active" and states[n][2] is not None]
    usage = _usage(running) if wants_usage and running else {}
    blocks = []
    for n in names:
        if n.endswith(".slice"):
            continue                              # no slices here: the service answers for the game
        p = _properties(n, states[n])
        row = usage.get(_container(n)) if states[n][2] is not None and states[n][0] == "active" else None
        if row:
            p["MemoryCurrent"], p["CPUUsageNSec"] = str(row[0]), str(row[1])
        blocks.append("\n".join(f"{k}={p.get(k, '')}" for k in props))
    return "\n\n".join(blocks) + "\n"


def started_at(server, timeout=10):
    v = _properties(unit(server)).get("ActiveEnterTimestampUnix")
    return int(v) if v else None


def unit_files(prefix="minecraft", suffix=SUFFIX):
    try:
        with os.scandir(paths.UNIT_DIR) as it:
            return [e.name for e in it if e.name.startswith(prefix) and e.name.endswith(suffix)]
    except OSError:
        return []


def failed(*patterns, timeout=10):
    import fnmatch
    names = [n for n in unit_files("", SUFFIX) if "@" not in n
             and (not patterns or any(fnmatch.fnmatch(n, p) or fnmatch.fnmatch(n, p + SUFFIX) for p in patterns))]
    states = _states(names)
    return [(n, "loaded") for n in sorted(names) if states[n][0] == "failed"]


def reset_failed(*units, timeout=None):
    for u in map(_full, units):
        _set_status(u, result="success", requested_stop=True)
        if _status(u).get("state") == "failed":
            _set_status(u, state="inactive", sub="dead")
    return _done()


def queued_jobs(server, timeout=5):
    """["stop"] while the panel is stopping the server, ["start"] while starting it, else []."""
    busy = _busy.get(unit(server))
    return [busy] if busy else []


def name_free(server):
    """False when Docker already has a container of this name that the panel didn't make."""
    data = _docker.inspect(server)
    if data is None:
        return True
    labels = ((data.get("Config") or {}).get("Labels") or {})
    return labels.get("redstonepanel.server") == server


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
    if verb == "daemon-reload":
        return reload(quiet=True)
    if verb in ("is-active", "is-enabled", "is-failed") and rest:
        out = unit_state(rest[0], verb)
        return _done(0 if out in ("active", "enabled", "failed") else 3, out + "\n")
    if verb in ("start", "stop", "restart", "enable", "disable") and rest:
        for u in rest:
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
    if verb == "cat" and rest:
        path = paths.unit_file(_full(rest[0]))
        try:
            with open(path, encoding="utf-8") as f:
                return _done(0, f.read())
        except OSError:
            return _done(1, stderr=f"No files found for {rest[0]}.")
    if verb == "reset-failed":
        return reset_failed(*rest)
    return _done(1, stderr=f"systemctl {verb} isn't something the panel does in Docker.")


# ---------------------------------------------------------------------------
# Game servers: their containers
# ---------------------------------------------------------------------------
def _policy(unit_name):
    return "unless-stopped" if _get("enabled", unit_name) else "on-failure"


def _create_args(unit_name, spec):
    """The unit's `docker create` options for this panel: the restart policy follows Start at
    boot, and the limits drop-in becomes --memory / --cpus."""
    argv = _create_line(spec)[2:]
    network = _docker.panel_network()             # 1.43: None = host networking
    out, i = [], 0
    while i < len(argv):
        a = argv[i]
        if "@sha256:" in a:
            break
        if a == "--restart" and i + 1 < len(argv):
            out += ["--restart", _policy(unit_name)]
            i += 2
            continue
        if a == "--network" and i + 1 < len(argv) and network:
            # Without host networking the server joins the panel's network and publishes its
            # ports, read from its folder now (a port changed in the panel is used from this start)
            from core.modconfigs import publish_args
            folder = unitfile.get(spec, "Service", "WorkingDirectory", "")
            out += ["--network", network] + publish_args(folder, local=False)
            i += 2
            continue
        out.append(a)
        i += 1
    memory, cores = _limits(_name(unit_name))
    if memory:
        out += ["--memory", str(memory), "--memory-swap", str(memory)]
    if cores:
        out += ["--cpus", f"{cores:g}"]
    return out + argv[i:]


def _start_game(unit_name, spec):
    from core.platform.container import containers
    name = _container(unit_name)
    _docker.run(["stop", "-t", str(STOP_WAIT), name], timeout=STOP_WAIT + 30)
    _docker.run(["rm", name], timeout=60)
    r = containers.create("docker", _create_args(unit_name, spec))
    if r.returncode != 0:
        _set_status(unit_name, result="exit-code", state="failed")
        raise OSError((r.stderr or r.stdout or "docker create failed").strip()[-400:])
    r = _docker.run(["start", name], timeout=120)
    if r.returncode != 0:
        _set_status(unit_name, result="exit-code", state="failed")
        raise OSError((r.stderr or r.stdout or "docker start failed").strip()[-400:])
    _set_status(unit_name, requested_stop=False, result="success", started=time.time())
    _last_started[unit_name] = ((_docker.inspect(name) or {}).get("State") or {}).get("StartedAt")


def _stop_game(unit_name):
    _set_status(unit_name, requested_stop=True)
    name = _container(unit_name)
    try:                                         # 1.43: `stop` over RCON first, so the console shows the save
        from core import notify
        notify.stop_java(_name(unit_name), lambda: bool(((_docker.inspect(name) or {}).get("State") or {}).get("Running")))
    except Exception as e:
        _log(f"[SYSTEM] Couldn't ask {_name(unit_name)} to stop over RCON: {e}")
    r = _docker.run(["stop", "-t", str(STOP_WAIT), _container(unit_name)], timeout=STOP_WAIT + 60)
    if r.returncode != 0 and "No such container" not in (r.stderr or ""):
        raise OSError((r.stderr or r.stdout).strip()[-400:])


# ---------------------------------------------------------------------------
# The panel's own units: programs it runs itself
# ---------------------------------------------------------------------------
def _output(unit_name):
    d = paths.journal_dir(unit_name)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "output.log")


def _rotate(path, limit=5 * 1024 * 1024):
    try:
        if os.path.getsize(path) > limit:
            os.replace(path, path + ".1")
    except OSError:
        pass


def _pump(unit_name, proc, invocation):
    path = _output(unit_name)
    _rotate(path)
    with open(path, "a", encoding="utf-8", errors="replace") as out:
        for raw in proc.stdout:
            out.write(f"{time.time():.3f} {invocation} {raw.rstrip()}\n")
            out.flush()
    code = proc.wait()
    ok = code in (0, 143) or (unit_name in _stopping)
    _stopping.discard(unit_name)
    _set_status(unit_name, state="inactive" if ok else "failed", sub="dead" if ok else "failed",
                result="success" if ok else "exit-code", exit_status=code, ended=time.time())


_stopping = set()


def _start_proc(unit_name, spec=None, argv=None):
    spec = _spec(unit_name) if spec is None else spec
    with _lock:
        row = _procs.get(unit_name)
        if row and row["proc"].poll() is None:
            return
    if argv is None:
        if spec is None:
            raise OSError(f"There is no unit {unit_name}.")
        argv = unitfile.split_command(unitfile.get(spec, "Service", "ExecStart", ""))
    if not argv:
        raise OSError(f"{unit_name} has no command.")
    env = dict(os.environ)
    env.update(unitfile.environment(spec) if spec else {})
    cwd = unitfile.get(spec, "Service", "WorkingDirectory", "") if spec else ""
    invocation = os.urandom(16).hex()
    proc = subprocess.Popen(argv, cwd=cwd.lstrip("-") or None, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    with _lock:
        _procs[unit_name] = {"proc": proc, "invocation": invocation, "started": time.time(), "mono": time.monotonic()}
    _set_status(unit_name, state="active", sub="running", invocation=invocation, result="success",
                started=time.time(), want=True)
    threading.Thread(target=_pump, args=(unit_name, proc, invocation), daemon=True, name=f"unit-{unit_name}").start()


def _stop_proc(unit_name):
    _set_status(unit_name, want=False)
    with _lock:
        row = _procs.get(unit_name)
    if not row or row["proc"].poll() is not None:
        return
    _stopping.add(unit_name)
    try:
        os.killpg(row["proc"].pid, signal.SIGTERM)
    except OSError:
        pass
    try:
        row["proc"].wait(timeout=unitfile.seconds(unitfile.get(_spec(unit_name), "Service", "TimeoutStopSec"), 90))
    except subprocess.TimeoutExpired:
        try:
            os.killpg(row["proc"].pid, signal.SIGKILL)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Changing things
# ---------------------------------------------------------------------------
def control(unit_name, action, elevate=False, quiet=False):
    """start, stop, restart, enable or disable any unit by its full name."""
    unit_name = _full(unit_name)
    if action in ("start", "restart"):
        from core import platform as _platform      # sleep mode (1.26) lets go of the port first
        _platform.before_start(unit_name)
    if unit_name.endswith(".timer"):
        if action in ("start", "restart", "enable"):
            return enable_schedule_now(unit_name)
        if action in ("stop", "disable"):
            return disable_schedule(unit_name)
        return _done(1, stderr=f"Unknown action '{action}'.")
    if not quiet:
        _log(f"[SERVICE] {action} {_name(unit_name)}")
    spec = _spec(unit_name)
    try:
        if action in ("enable", "disable"):
            if spec is None:
                raise OSError(f"There is no unit {unit_name}.")
            _put("enabled", unit_name, True if action == "enable" else None)
            if _is_game(unit_name, spec) and _docker.inspect(_container(unit_name)) is not None:
                _docker.run(["update", "--restart", _policy(unit_name), _container(unit_name)], timeout=60)
            return _done()
        if action not in ("start", "stop", "restart"):
            raise OSError(f"Unknown action '{action}'.")
        game = _is_game(unit_name, spec)
        if action == "start" and spec is None:
            raise OSError(f"There is no unit {unit_name}.")
        _busy[unit_name] = "stop" if action == "stop" else "start"
        try:
            if game:
                if action == "start" and _states([unit_name])[unit_name][0] == "active":
                    return _done()
                if action in ("stop", "restart"):
                    _stop_game(unit_name)
                if action in ("start", "restart"):
                    _start_game(unit_name, spec)
            else:
                if action in ("stop", "restart"):
                    _stop_proc(unit_name)
                if action in ("start", "restart"):
                    _start_proc(unit_name, spec)
        finally:
            _busy.pop(unit_name, None)
        if game:
            _event(unit_name, "start" if action in ("start", "restart") else "stop", requested=True)
    except (OSError, subprocess.SubprocessError) as e:
        if not quiet:
            _log(f"[WARNING] {action} {_name(unit_name)}: {e}")
        return _done(1, stderr=str(e))
    return _done()


def other_enabled(service):
    return False


def other_control(service, action):
    raise OSError("There are no other services to hand over when the panel runs in Docker.")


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
    """Nothing to reload: every look reads the unit files. A Start at boot choice whose unit is
    gone is forgotten."""
    with _lock:
        data = _load()
        for sec in ("enabled", "status"):
            for u in list((data.get(sec) or {})):
                if u.endswith(SUFFIX) and "@" not in u and unitfile.load(u) is None and not u.startswith("rp-"):
                    data[sec].pop(u, None)
        _save(data)
    return _done()


def restart_panel():
    """Starts the panel's program again in place (the container keeps running). Returns 0."""
    def again():
        time.sleep(1)
        try:
            os.execv(sys.executable, [sys.executable, *sys.argv])
        except OSError:
            os._exit(1)                            # Docker's restart policy starts it again
    threading.Thread(target=again, daemon=True, name="panel-restart").start()
    return 0


def panel_state():
    return "active"


# ---------------------------------------------------------------------------
# Schedules: a thread in the panel
# ---------------------------------------------------------------------------
def _calendars(timer):
    return list((unitfile.load(timer) or {}).get("Timer", {}).get("OnCalendar") or [])


def _next(timer, after=None):
    """When the timer fires next (Unix time), or None."""
    if not _get("timers", timer):
        return None
    try:
        nxt = unitfile.next_run_any(_calendars(timer), after)
    except unitfile.CalendarError:
        return None
    return nxt.timestamp() if nxt else None


def enable_schedule_now(timer):
    if not _calendars(timer):
        return _done(1, stderr=f"{timer} has no schedule.")
    _put("timers", timer, {"on": True, "since": time.time(), "last": (_get("timers", timer) or {}).get("last")})
    return _done()


def enable_schedule(timer):
    r = enable_schedule_now(timer)
    _log(f"[SERVICE] schedule {os.path.splitext(timer)[0]} "
         + ("on" if r.returncode == 0 else f"could not be set: {r.stderr}"))
    return r


def disable_schedule(timer):
    _put("timers", timer, None)
    return _done()


def schedule_enabled(timer):
    return bool(_get("timers", timer))


def next_run(timer):
    nxt = _next(timer)
    return unitfile.systemd_time(datetime.datetime.fromtimestamp(nxt)) if nxt else None


def next_run_epoch(timer):
    nxt = _next(timer)
    return int(nxt) if nxt else None


def _due(now=None):
    """The timers whose next run has come since the monitor last looked."""
    now = now or time.time()
    out = []
    for timer, row in sorted((_load().get("timers") or {}).items()):
        if not isinstance(row, dict):
            continue
        since = max(float(row.get("last") or 0), float(row.get("since") or 0), now - 3 * TICK)
        nxt = _next(timer, datetime.datetime.fromtimestamp(since))
        if nxt and nxt <= now:
            out.append(timer)
    return out


def _fire(timer):
    service = os.path.splitext(timer)[0] + SUFFIX
    row = _get("timers", timer) or {}
    row["last"] = time.time()
    _put("timers", timer, row)
    try:
        _start_proc(service)
    except (OSError, subprocess.SubprocessError) as e:
        _log(f"[WARNING] Schedule {os.path.splitext(timer)[0]} couldn't run: {e}")


# ---------------------------------------------------------------------------
# The monitor: schedules, restarts of the panel's own units, and game server events
# ---------------------------------------------------------------------------
def _event(unit_name, phase, requested=False, code=0):
    """The notifications the systemd drop-in sends on Linux (started, stopped, crashed)."""
    _last_state[unit_name] = "active" if phase == "start" else "inactive"
    def send():
        try:
            from core import notify
            env = {"SERVICE_RESULT": "success"} if requested or code in (0, 143) else \
                {"SERVICE_RESULT": "exit-code", "EXIT_CODE": "exited", "EXIT_STATUS": str(code)}
            notify.unit_event(phase, _name(unit_name), env=env)
        except Exception as e:
            _log(f"[WARNING] {_name(unit_name)}: couldn't send the {phase} notification: {e}")
    threading.Thread(target=send, daemon=True, name=f"event-{unit_name}").start()


def _watch_games():
    names = [n for n in unit_files("minecraft", SUFFIX) if _is_game(n)]
    states = _states(names)
    for n in names:
        if n in _busy:
            continue
        now, data = states[n][0], states[n][2] or {}
        stt = data.get("State") or {}
        before, started_before = _last_state.get(n), _last_started.get(n)
        _last_state[n], _last_started[n] = now, stt.get("StartedAt")
        if before == "active" and now == "active" and started_before and stt.get("StartedAt") != started_before:
            # Crashed and restarted by Docker between two looks
            _event(n, "stop", requested=False, code=int(stt.get("ExitCode") or 0) or 1)
            _event(n, "start")
            continue
        if before is None or before == now:
            continue
        if now == "active" and before != "active":
            _event(n, "start")
        elif before == "active" and now in ("inactive", "failed", "activating"):
            code = ((data.get("State") or {}).get("ExitCode") or 0)
            _event(n, "stop", requested=bool(_status(n).get("requested_stop")), code=code)


def _watch_procs():
    data = _load().get("status") or {}
    for u, st in data.items():
        if not st.get("want") or "@" in u or u in _busy:
            continue
        spec = _spec(u)
        if spec is None or unitfile.get(spec, "Service", "Type", "simple") == "oneshot":
            continue
        with _lock:
            row = _procs.get(u)
        if row and row["proc"].poll() is None:
            continue
        policy = unitfile.get(spec, "Service", "Restart", "no")
        failed_ = st.get("state") == "failed"
        if policy == "always" or (policy == "on-failure" and failed_):
            if time.time() - float(st.get("ended") or 0) >= unitfile.seconds(unitfile.get(spec, "Service", "RestartSec"), 5):
                try:
                    _start_proc(u, spec)
                    _set_status(u, restarts=int(st.get("restarts", 0) or 0) + 1)
                except (OSError, subprocess.SubprocessError) as e:
                    _log(f"[WARNING] {u} couldn't be started again: {e}")


def tick(now=None):
    """One look: due schedules run, the panel's own units that should run are running, game
    servers that started, stopped or crashed are reported. Never raises."""
    for timer in _due(now):
        _fire(timer)
    for fn in (_watch_procs, _watch_games):
        try:
            fn()
        except Exception as e:
            _log(f"[WARNING] Checking services: {e}")


def _monitor():
    while True:
        try:
            tick()
        except Exception:
            pass
        time.sleep(TICK)


def prepare():
    """Called when the panel starts: its folders, the panel's own units that were running
    before (the SFTP service), and the monitor thread."""
    for d in (paths.UNIT_DIR, paths.JOURNAL_DIR, paths.SERVERS_ROOT, paths.BACKUP_ROOT, paths.RUN_DIR):
        os.makedirs(d, exist_ok=True)
    data = _load()
    for u, st in (data.get("status") or {}).items():
        if st.get("want") and "@" not in u and _spec(u) is not None and not _is_game(u):
            try:
                _start_proc(u)
            except (OSError, subprocess.SubprocessError) as e:
                _log(f"[WARNING] {u} couldn't be started: {e}")
    if _threads["monitor"] is None:
        _threads["monitor"] = threading.Thread(target=_monitor, daemon=True, name="services-monitor")
        _threads["monitor"].start()
    return None


# ---------------------------------------------------------------------------
# One-off work
# ---------------------------------------------------------------------------
def start_later(server, seconds=20, timeout=10):
    t = threading.Timer(seconds, lambda: start(server, quiet=True))
    t.daemon = True
    t.start()
    return _done()


def can_detach():
    return True


def run_detached(name, command, description=None, low_priority=False, no_block=False, timeout=30,
                 program="systemd-run"):
    """Runs command as the panel's own one-off unit `name`, its output kept like a unit's. It is
    a child of the panel: a panel restart in place (restart_panel) keeps it running."""
    unit_name = _full(name)
    argv = list(command)
    if low_priority:
        argv = ["nice", "-n", "10", *argv]
    try:
        _start_proc(unit_name, spec={}, argv=argv)
    except (OSError, subprocess.SubprocessError) as e:
        return _done(1, stderr=str(e))
    return _done()


# ---------------------------------------------------------------------------
# Limits
# ---------------------------------------------------------------------------
def set_runtime_limits(server, memory_max=None, cpu=None, unit_name=None, swap_off=False):
    """Applies a memory cap (bytes) and CPU share (cores) to the server's running container now
    (`docker update`). Docker can't lift a memory cap from a running container: without one the
    next start has none (the drop-in core/perf.py writes is what a start reads)."""
    args = ["update"]
    if memory_max:
        args += ["--memory", str(int(memory_max)), "--memory-swap", str(int(memory_max))]
    args += ["--cpus", f"{cpu:g}" if cpu else "0"]
    try:
        return _docker.run(args + [server], timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return _done(1, stderr=str(e))


def limit_counters(server, unit_name=None):
    """What the engine says about the limits: an out-of-memory stop counts as one kill. Time held
    back by the CPU cap isn't reported through the socket."""
    data = _docker.inspect(server) or {}
    oom = 1 if (data.get("State") or {}).get("OOMKilled") else 0
    return {"throttled_usec": None, "memory_max_events": None, "oom_kills": oom if data else None}


# ---------------------------------------------------------------------------
# Logs
# ---------------------------------------------------------------------------
def _records(unit_name, since=None, invocation=None):
    path = os.path.join(paths.journal_dir(unit_name), "output.log")
    out = []
    for p in (path + ".1", path):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                for line in f:
                    parts = line.rstrip("\n").split(" ", 2)
                    if len(parts) < 3:
                        continue
                    try:
                        t = float(parts[0])
                    except ValueError:
                        continue
                    if (since and t < since) or (invocation and parts[1] != invocation):
                        continue
                    out.append((t, parts[2]))
        except OSError:
            continue
    return out


def _docker_records(container, lines=None, since=None):
    args = ["logs", "--timestamps"]
    if lines is not None:
        args += ["--tail", str(int(lines))]
    if since:
        args += ["--since", str(int(since))]
    r = _docker.run(args + [container], timeout=60)
    if r.returncode != 0:
        return None
    out = []
    for line in ((r.stdout or "") + (r.stderr or "")).splitlines():
        stamp, _, text = line.partition(" ")
        t = _epoch(stamp[:26].rstrip("Z") + "Z" if "T" in stamp else "")
        if t is None:
            continue
        out.append((t, text))
    out.sort(key=lambda row: row[0])
    return out


def log(unit_name=None, lines=None, output="cat", since=None, invocation=None, quiet=False, timeout=None):
    return log_result(unit_name, lines, output, since, invocation, quiet, timeout).stdout


def log_result(unit_name=None, lines=None, output="cat", since=None, invocation=None, quiet=False, timeout=None):
    """What a unit printed, as journalctl would print it ("cat": the text; "short-unix": a Unix
    time, the machine and the program in front of each line)."""
    unit_name = _full(unit_name) if unit_name else unit_name
    try:
        if unit_name and _is_game(unit_name):
            rows = _docker_records(_container(unit_name), lines, since)
            if rows is None:
                return _done(1, stderr=f"No logs for {unit_name}.")
        else:
            rows = _records(unit_name, since, invocation)
    except (OSError, subprocess.SubprocessError) as e:
        return _done(1, stderr=str(e))
    if lines is not None:
        rows = rows[-int(lines):] if int(lines) else []
    if output == "short-unix":
        prog = "java" if unit_name and unit_name.startswith("minecraft") else "redstonepanel"
        text = "".join(f"{t:.6f} redstonepanel {prog}[1]: {line}\n" for t, line in rows)
    else:
        text = "".join(f"{line}\n" for _t, line in rows)
    return _done(0, text)


def run_log(server, invocation=None, lines=300, timeout=10):
    """What the server printed in its last run (its container is made again on each start)."""
    r = log_result(unit(server), lines=lines)
    return r.stdout if r.returncode == 0 else ""
