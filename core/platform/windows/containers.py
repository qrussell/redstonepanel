"""Docker on Windows panels: Docker Desktop, with its Linux containers (WSL 2).

A Docker server on Windows is still its own Windows service (`minecraft-<name>`, hosted by the
runner). Its unit's ExecStart is `docker run --rm -i ...`, which the runner starts and attaches
to like java.exe: its output is the game's, the console is the container's stdin, and Stop types
`stop` into it, so the world is saved as for any other server. What differs from Linux, found on
Superman (Docker Desktop 4.66, Dec 2026):

  - Docker Desktop runs only once someone has signed in to Windows (it's an app, not a service).
    Until then a Docker server can't start; its service keeps trying (Restart=on-failure).
  - Its pipe lets in SYSTEM, Administrators and the docker-users group. A server's own account
    (NT SERVICE\\minecraft-<name>) is put in docker-users (_allow_account below).
  - Docker Desktop opens a mounted folder as the signed-in user, not as the caller, so the
    server's folder must let docker-users in (_share_folder); SYSTEM alone isn't enough.
  - There is no host networking: the game's ports are published (-p), worked out from
    server.properties and the mods' own config files at every start (_published()), so a port
    changed in the panel is used from the next start, as for a service.
  - When the docker client is killed, the container goes on running: the runner stops and
    removes it by name (_clear()) before every start and after a stop that ran out of time.

Podman isn't offered on Windows. Only the panel's own code calls the functions starting with an
underscore; the rest have the same names as on Linux (tests/test_windows.py).
"""
import json
import os
import re
import shutil
import subprocess

from core.platform.windows import _win

RUNTIMES = ("docker", "podman")
PULL_TIMEOUT = 1800
DOCKER_USERS = "docker-users"
GAME_IDS = (25565, 25565)          # the game's uid/gid inside its container, as in the panel image
_NO_PODMAN = "Podman isn't supported on Windows panels; use Docker Desktop."


def program(runtime):
    """docker.exe from Docker Desktop, or None. Podman: always None."""
    if runtime != "docker":
        return None
    for base in (os.environ.get("ProgramW6432"), os.environ.get("ProgramFiles"), r"C:\Program Files"):
        if base:
            path = os.path.join(base, "Docker", "Docker", "resources", "bin", "docker.exe")
            if os.path.isfile(path):
                return path
    return shutil.which("docker.exe") or shutil.which("docker")


def snap_docker():
    return False


def _run(runtime, args, timeout=60):
    prog = program(runtime)
    if not prog:
        raise FileNotFoundError(_NO_PODMAN if runtime == "podman" else "Docker Desktop isn't installed.")
    return _win.quiet([prog, *args], timeout=timeout)


def info(timeout=10):
    """{"docker": {"installed", "running", "version", "snap"}, "podman": {...}}. Docker runs when
    Docker Desktop's engine answers (only while someone is signed in)."""
    out = {"podman": {"installed": False, "running": False, "version": None, "snap": False}}
    row = {"installed": bool(program("docker")), "running": False, "version": None, "snap": False}
    if row["installed"]:
        try:
            r = _run("docker", ["version", "--format", "{{.Server.Version}}"], timeout=timeout)
            if r.returncode == 0 and r.stdout.strip():
                row["running"], row["version"] = True, r.stdout.strip().splitlines()[0][:40]
        except (OSError, subprocess.SubprocessError):
            pass
    out["docker"] = row
    return out


def pull(runtime, image, timeout=PULL_TIMEOUT):
    return _run(runtime, ["pull", "--quiet", image], timeout=timeout)


def has_image(runtime, image, timeout=30):
    try:
        return _run(runtime, ["image", "inspect", "--format", "{{.Id}}", image], timeout=timeout).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def create(runtime, args, timeout=120):
    return _run(runtime, ["create", *args], timeout=timeout)


def remove(runtime, name, timeout=120):
    """Stops (saving) and removes a container the panel made."""
    _run(runtime, ["stop", "-t", "90", name], timeout=timeout)
    return _run(runtime, ["rm", "-f", name], timeout=timeout)


def inspect(runtime, name, timeout=30):
    try:
        r = _run(runtime, ["inspect", "--type", "container", name], timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    try:
        data = json.loads(r.stdout)
    except ValueError:
        return None
    return data[0] if isinstance(data, list) and data and isinstance(data[0], dict) else None


def run_tool(runtime, args, log_path=None, timeout=None):
    prog = program(runtime)
    if not prog:
        raise FileNotFoundError("Docker Desktop isn't installed.")
    cmd = [prog, "run", "--rm", *args]
    if log_path:
        with open(log_path, "ab") as out:
            return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                  timeout=timeout, creationflags=_win.CREATE_NO_WINDOW)
    return _win.quiet(cmd, timeout=timeout)


def game_ids(account="minecraft"):
    """(uid, gid) the game runs as inside its container. Windows has no such account: Docker
    Desktop shows every file of a mounted folder as writable, and what the game writes belongs
    to the signed-in user on NTFS."""
    return GAME_IDS


def listing(runtime, timeout=60):
    return []                      # finding and importing containers (1.41) is Linux and the panel image only


def stop(runtime, name, timeout=150):
    return _run(runtime, ["stop", "-t", "90", name], timeout=timeout)


def start(runtime, name, timeout=120):
    return _run(runtime, ["start", name], timeout=timeout)


def update_restart(runtime, name, policy, timeout=60):
    raise FileNotFoundError("Managing a container in place is Linux only.")


def copy_mount(runtime, mount, dest, timeout=None):
    raise FileNotFoundError("Importing containers is Linux only.")


def mount_size(runtime, mount, timeout=300):
    return None


def read_mount_file(runtime, mount, rel, limit=65536):
    return None


def update_limits(runtime, name, memory_max=None, cpu=None, timeout=60):
    raise FileNotFoundError("Managing a container in place is Linux only.")


def security_options(runtime, timeout=20):
    return []


# ---------------------------------------------------------------------------
# Windows only (the runner and the services module)
# ---------------------------------------------------------------------------
def _properties(folder):
    out = {}
    try:
        with open(os.path.join(folder, "server.properties"), encoding="utf-8", errors="replace") as f:
            for line in f:
                k, sep, v = line.partition("=")
                if sep and not line.lstrip().startswith(("#", "!")):
                    out[k.strip()] = v.strip()
    except OSError:
        pass
    return out


def _port(text, default=None):
    return int(text) if re.fullmatch(r"[0-9]{1,5}", text or "") and 0 < int(text) < 65536 else default


def _published(folder):
    """[(host address or "", port, "tcp"|"udp")] a Java server's container publishes, from its
    folder as it is now: the game port, the query port when query is on, RCON on 127.0.0.1 only
    (the panel's console and commands), and the ports of the mods the panel knows. Web maps are
    published on 127.0.0.1 (the panel shows them through the join site)."""
    from core.modconfigs import KNOWN, _find, _skip
    props = _properties(folder)
    game = _port(props.get("server-port"), 25565)
    out = [("", game, "tcp")]
    if props.get("enable-query", "").lower() == "true":
        out.append(("", _port(props.get("query.port"), game), "udp"))
    if props.get("enable-rcon", "").lower() == "true":
        out.append(("127.0.0.1", _port(props.get("rcon.port"), 25575), "tcp"))
    for mod, (_name, files, fmt, key, proto, default, kind, _note) in KNOWN.items():
        for rel in files:
            path = os.path.join(folder, *rel.split("/"))
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    text = f.read(262144)
            except OSError:
                break
            _, val = _find(text, fmt, key)
            if not _skip(mod, text, val):
                port = _port(val, default)
                out.append(("" if kind == "forward" else "127.0.0.1", port, proto))
            break
    seen, ports = set(), []
    for host, port, proto in out:
        if (port, proto) not in seen:
            seen.add((port, proto))
            ports.append((host, port, proto))
    return ports


def _publish_args(folder):
    """The -p options for _published()."""
    args = []
    for host, port, proto in _published(folder):
        args += ["-p", f"{host + ':' if host else ''}{port}:{port}/{proto}"]
    return args


def _clear(name, wait=90, timeout=150):
    """Stops (with `wait` seconds to save) and removes the server's container if one is left:
    the docker client was killed, or the panel's check found it running without its service.
    Never raises; True when there was one."""
    prog = program("docker")
    if not prog:
        return False
    try:
        r = _win.quiet([prog, "inspect", "--type", "container", "--format", "{{.State.Running}}", name], timeout=30)
        if r.returncode != 0:
            return False
        if r.stdout.strip() == "true":
            _win.quiet([prog, "stop", "-t", str(int(wait)), name], timeout=timeout)
        _win.quiet([prog, "rm", "-f", name], timeout=60)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


_SIZE = re.compile(r"^\s*([0-9.]+)\s*([KMGT]?i?B)\s*$", re.I)
_UNITS = {"b": 1, "kb": 1000, "kib": 1024, "mb": 1000 ** 2, "mib": 1024 ** 2, "gb": 1000 ** 3, "gib": 1024 ** 3,
          "tb": 1000 ** 4, "tib": 1024 ** 4}


def _bytes(text):
    m = _SIZE.match(text or "")
    if not m:
        return None
    return int(float(m.group(1)) * _UNITS.get(m.group(2).lower(), 1))


def _stats(name, timeout=20):
    """(cpu percent of one core, memory in bytes, processes) of a running container, or None.
    The runner's Job Object only holds the docker client, so this is the game's real use."""
    prog = program("docker")
    if not prog:
        return None
    try:
        r = _win.quiet([prog, "stats", "--no-stream", "--format", "{{json .}}", name], timeout=timeout)
        row = json.loads(r.stdout.strip().splitlines()[0]) if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None
    if not isinstance(row, dict):
        return None
    try:
        cpu = float(str(row.get("CPUPerc", "")).rstrip("%"))
    except ValueError:
        cpu = 0.0
    memory = _bytes(str(row.get("MemUsage", "")).split("/")[0])
    try:
        pids = int(row.get("PIDs") or 0)
    except ValueError:
        pids = 0
    return cpu, memory, pids


def _group_members(timeout=30):
    r = _win.quiet(["net", "localgroup", DOCKER_USERS], timeout=timeout)
    if r.returncode != 0:
        return None
    lines = r.stdout.splitlines()
    try:
        start = next(i for i, l in enumerate(lines) if l.startswith("----")) + 1
    except StopIteration:
        return []
    return [l.strip().lower() for l in lines[start:] if l.strip() and not l.lower().startswith("the command")]


def _allow_account(account, allow=True):
    """Puts a server's service account in (or takes it out of) docker-users, the group Docker
    Desktop lets use its engine. Returns (ok, message)."""
    members = _group_members()
    if members is None:
        return False, "Docker Desktop's docker-users group doesn't exist; install Docker Desktop first."
    short = account.lower().split("\\")[-1]
    there = any(m == account.lower() or m.split("\\")[-1] == short for m in members)
    if there == allow:
        return True, ""
    r = _win.quiet(["net", "localgroup", DOCKER_USERS, account, "/add" if allow else "/delete"], timeout=30)
    return r.returncode == 0, (r.stderr or r.stdout).strip()[:300]


def _share_folder(folder, share=True):
    """Lets docker-users into a server's folder (Docker Desktop mounts it as the signed-in user,
    who is in that group), or takes that back. Returns (ok, message)."""
    if share:
        args = ["icacls", folder, "/grant", f"{DOCKER_USERS}:(OI)(CI)M", "/C", "/Q"]
    else:
        args = ["icacls", folder, "/remove:g", DOCKER_USERS, "/C", "/Q"]
    r = _win.quiet(args, timeout=300)
    return r.returncode == 0, (r.stderr or r.stdout).strip()[:300]
