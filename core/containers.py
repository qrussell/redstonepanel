"""Servers that run in a Docker or Podman container (1.40). Plan: docs/design/docker.md.

A container server is still a `minecraft-<name>.service` unit: systemd starts, stops, restarts
and schedules it exactly as any other server, and the server's folder stays where it is. What
differs is the unit's command, which runs the server's Java in an official Java image instead of
the machine's Java, with only the server's own folder mounted (file isolation).

    Docker   the unit stops any old container, creates a fresh one and attaches to it
             (`docker start -a`). The container sits in a per-server slice so the panel's memory,
             CPU and limits read and set that slice.
    Podman   the unit runs `podman run --rm --replace` itself (no daemon); the game stays in the
             unit's own cgroup, so limits work as for a service.

The panel keeps a record per server, DATA_DIR/containers/<name>.json, written only by the panel
(root): {"runtime", "edition", "user", "java" (the image's Java major), "xms", "xmx"}.

Bedrock (1.42): the folder's own bedrock_server runs in the same Ubuntu-based image (its Java is
simply not used; the image brings glibc and the CA certificates Bedrock signs in to Xbox Live
with). Bedrock has no RCON, so as for a service its console is a `screen` session, here around
the container's stdin (`docker start -ai`, `podman run -i`), logged to server.log. The session
belongs to root (the unit has no User=), and the unit's own ExecStop types Bedrock's `stop` and
waits for the container to end before `docker stop`, so the world is saved even without the
panel's drop-in.

Windows (1.43): Docker Desktop's Linux containers. The server stays its own Windows service, and
its unit runs `docker run --rm -i` under the runner, which publishes the game's ports at every
start, types `stop` into the container's stdin and cleans up a container left behind
(core/platform/windows/containers.py has what Docker Desktop needs). Docker only; Bedrock runs Linux's bedrock_server (manager.bedrock_program).

Nothing here ever takes an image, a mount or an option from a request: images come from
core/images/Dockerfile (pinned by digest), the only mount is the server's folder, and the
options are fixed below. A request can only name a server and pick a runtime from RUNTIMES.

Safety rule: a container unit has no User=, and an empty User= means root. A record that exists
but can't be read must therefore never let the panel fall back to the unit's answer: it is read
as a container server running as the `minecraft` account.
"""
import json
import os
import re
import threading
import time

from core.platform import containers as rt, paths, packages
from core.platform.linux import console as screen_console    # the unit's own command line, Linux only
from core.platform import CommandError

DIR = os.path.join(paths.DATA_DIR, "containers")
IMAGES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "Dockerfile")
RUNTIMES = ("docker", "podman")
LABELS = {"docker": "Docker", "podman": "Podman"}
EDITIONS = ("java", "bedrock")
DEFAULT_USER = "minecraft"
STOP_WAIT = 90                       # seconds docker/podman stop waits for the save
PIDS_LIMIT = 4096
LOG_MAX = ("10m", "2")              # Docker's own copy of the output (the journal has the real one)
BEDROCK_ARGV = ["./bedrock_server"]
BEDROCK_SAVE_WAIT = 75               # seconds the unit waits for Bedrock's own `stop` to save and quit

_NAME_RE = re.compile(r"^minecraft[A-Za-z0-9_.@-]*$")
_USER_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
_HEAP_RE = re.compile(r"^[0-9]{1,6}[KkMmGg]$")
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
_FROM_RE = re.compile(r"^FROM\s+(docker\.io/library/eclipse-temurin):([0-9]+)-jre@(sha256:[0-9a-f]{64})\s+AS\s+java([0-9]+)\s*$")
_FLAG_RE = re.compile(r"^-[A-Za-z0-9:+=._/%,-]+$")          # what deployopts lets into a unit
_LAUNCH_RE = re.compile(r"^(?:@libraries/[A-Za-z0-9._+/-]+/unix_args\.txt|-jar [A-Za-z0-9._+-]+\.jar)$")


class ContainerError(ValueError):
    """Something about containers that can't be done (message is safe to show)."""


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------
def record_path(server):
    return os.path.join(DIR, f"{server}.json")


def record(server):
    """The server's container record, cleaned: {"runtime", "container", "edition", "user",
    "java" and "xms"/"xmx" when set}; None when the server isn't a container server. A record
    that is there but unreadable or malformed comes back with "broken": True and the minecraft
    account, never as None (see the safety rule above)."""
    if not _NAME_RE.fullmatch(server or ""):
        return None
    path = record_path(server)
    if not os.path.lexists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            raise ValueError("not an object")
    except (OSError, ValueError):
        return {"runtime": None, "container": None, "edition": None, "user": DEFAULT_USER, "broken": True}
    out = {"runtime": raw.get("runtime") if raw.get("runtime") in RUNTIMES else None,
           "container": raw.get("container") if isinstance(raw.get("container"), str)
           and _ID_RE.fullmatch(raw["container"]) else None,
           "edition": raw.get("edition") if raw.get("edition") in EDITIONS else None,
           "user": raw.get("user") if isinstance(raw.get("user"), str) and _USER_RE.fullmatch(raw["user"])
           and raw["user"] != "root" else DEFAULT_USER}
    if isinstance(raw.get("java"), int) and 8 <= raw["java"] <= 99:
        out["java"] = raw["java"]
    for key in ("xms", "xmx"):
        v = raw.get(key)
        if isinstance(v, str) and _HEAP_RE.fullmatch(v):
            out[key] = v
    if out["runtime"] is None:
        out["broken"] = True
    return out


def write_record(server, runtime, edition="java", java=None, xms=None, xmx=None):
    if not _NAME_RE.fullmatch(server or "") or runtime not in RUNTIMES or edition not in EDITIONS:
        raise ContainerError("That isn't a server and runtime the panel can record.")
    data = {"runtime": runtime, "container": server, "edition": edition, "user": DEFAULT_USER}
    if java:
        data["java"] = int(java)
    for key, v in (("xms", xms), ("xmx", xmx)):
        if v and _HEAP_RE.fullmatch(str(v)):
            data[key] = str(v)
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    tmp = record_path(server) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, record_path(server))
    return record(server)


def delete_record(server):
    if not _NAME_RE.fullmatch(server or ""):
        return
    try:
        os.remove(record_path(server))
    except FileNotFoundError:
        pass


def runtime_of(server):
    """"docker", "podman" or None (a service, or a record too broken to say)."""
    rec = record(server)
    return rec.get("runtime") if rec else None


def servers():
    """{server: runtime} for every container server on this machine."""
    out = {}
    try:
        names = os.listdir(DIR)
    except OSError:
        return out
    for n in names:
        if n.endswith(".json"):
            server = n[:-5]
            rec = record(server)
            if rec and rec.get("runtime"):
                out[server] = rec["runtime"]
    return out


# ---------------------------------------------------------------------------
# Images (core/images/Dockerfile)
# ---------------------------------------------------------------------------
_images_cache = {}


def images():
    """{java major: "docker.io/library/eclipse-temurin:21-jre@sha256:..."} from the pins file."""
    try:
        mtime = os.path.getmtime(IMAGES_FILE)
    except OSError:
        return {}
    if _images_cache.get("mtime") == mtime:
        return dict(_images_cache["images"])
    out = {}
    with open(IMAGES_FILE, encoding="utf-8") as f:
        for line in f:
            m = _FROM_RE.match(line.strip())
            if m and m.group(2) == m.group(4):
                out[int(m.group(2))] = f"{m.group(1)}:{m.group(2)}-jre@{m.group(3)}"
    _images_cache.update(mtime=mtime, images=out)
    return dict(out)


def image_major(required, maximum=None):
    """The image's Java major for a server needing Java `required` (at most `maximum`): that
    major, or the closest newer one there is an image for."""
    required = int(required or 8)
    fit = sorted(m for m in images() if m >= required and (not maximum or m <= int(maximum)))
    if not fit:
        raise ContainerError(f"There's no Java image for Java {required}"
                             + (f" to {maximum}" if maximum else "") + " yet; run this server as a service.")
    return fit[0]


def bedrock_major():
    """The image a Bedrock server runs in: the newest one (Bedrock needs only its Ubuntu base)."""
    if not images():
        raise ContainerError("There's no container image to run Bedrock in yet; run this server as a service.")
    return max(images())


def image_for(major):
    img = images().get(int(major))
    if not img:
        raise ContainerError(f"There's no Java {major} image.")
    return img


# ---------------------------------------------------------------------------
# What's on this machine
# ---------------------------------------------------------------------------
_info_cache = {"at": 0, "value": None}
INFO_TTL = 30


def supported_machine():
    """Container servers need Linux with systemd, the panel in Docker (1.41) or Docker Desktop on
    Windows (1.43), on amd64 or arm64."""
    import platform as _pf
    from core import platform as _platform
    return _platform.name() in ("linux", "container", "windows", "fake") \
        and _pf.machine().lower() in ("x86_64", "amd64", "aarch64", "arm64")


def on_windows():
    """1.43: the panel runs on Windows, where container servers are Docker Desktop's."""
    from core import platform as _platform
    return _platform.name() == "windows"


WINDOWS_PODMAN_WHY = "Podman isn't supported on Windows panels; choose Docker (Docker Desktop) or Service."


def image_only():
    """1.41: the panel runs in Docker, so every server is a container of the engine behind its
    socket ("docker"): no services, no Podman next to it, no Bedrock yet."""
    from core import platform as _platform
    return _platform.name() == "container"


def published_ports():
    """1.43: servers publish their ports instead of using the host's network: on Windows panels,
    and in the panel image when the panel's own container isn't on the host network."""
    if on_windows():
        return True
    if not image_only():
        return False
    from core.platform.container import _docker
    try:
        return bool(_docker.panel_network())
    except (OSError, CommandError):
        return False


def publishes(server):
    """1.43: this server's ports are published rather than on the host's network."""
    if on_windows():
        return runtime_of(server) == "docker"
    return published_ports()


IMAGE_ONLY_WHY = "When the panel runs in Docker, every server runs in a container of the Docker engine it uses."


def run_as_here(requested, edition="java"):
    """What a new or arriving server runs as on this panel: `requested` ("service", "docker",
    "podman" or None), except in the panel image, where a Java server is always "docker" and a
    Bedrock server can't be made yet (its console needs the machine's screen). Raises
    ContainerError."""
    if on_windows() and requested == "podman":
        raise ContainerError(WINDOWS_PODMAN_WHY)
    if not image_only():
        return requested
    if edition != "java":
        raise ContainerError("Bedrock servers aren't available when the panel runs in Docker yet; "
                             "make a Java server, or run the panel from the .deb or the Windows installer.")
    return "docker"


def available(refresh=False):
    """{"docker": {"installed", "running", "version", "snap", "usable", "why"}, "podman": {...},
    "supported": bool}. usable: New server and Run as may offer it."""
    now = time.monotonic()
    if not refresh and _info_cache["value"] is not None and now - _info_cache["at"] < INFO_TTL:
        return json.loads(json.dumps(_info_cache["value"]))
    supported = supported_machine()
    try:
        found = rt.info(timeout=10) if supported else {r: {"installed": False, "running": False, "version": None,
                                                          "snap": False} for r in RUNTIMES}
    except CommandError:
        found = {r: {"installed": False, "running": False, "version": None, "snap": False} for r in RUNTIMES}
    out = {"supported": supported, "image_only": image_only(), "windows": on_windows(),
           "windows_bedrock": on_windows(), "published_ports": published_ports()}
    for r in RUNTIMES:
        row = dict(found.get(r) or {})
        why = None
        if not supported:
            why = "Container servers need a Linux panel on a 64-bit PC or ARM machine."
        elif on_windows() and r == "podman":
            why = "Podman isn't supported on Windows panels; use Docker Desktop."
        elif on_windows() and not row.get("installed"):
            why = "Docker Desktop isn't installed on this PC. Install it from docker.com, then sign in to Windows."
        elif on_windows() and not row.get("running"):
            why = ("Docker Desktop is installed but not running. It runs only while someone is signed in to "
                   "Windows: start Docker Desktop, and turn on \"Start Docker Desktop when you sign in\".")
        elif image_only() and r == "podman":
            why = IMAGE_ONLY_WHY + " Podman works through its Docker-compatible socket (podman.socket)."
        elif image_only() and not row.get("running"):
            why = ("The panel can't reach Docker. Start the panel's container with the Docker socket: "
                   "-v /var/run/docker.sock:/var/run/docker.sock")
        elif row.get("snap") and not row.get("installed"):
            why = "Docker from the snap store isn't supported; install the distribution's docker.io package."
        elif not row.get("installed"):
            why = f"{LABELS[r]} isn't installed on this machine."
        elif not row.get("running"):
            why = f"{LABELS[r]} is installed but not running." + (" Start it with: sudo systemctl start docker"
                                                                   if r == "docker" else "")
        row.update(usable=why is None, why=why)
        out[r] = row
    _info_cache.update(at=now, value=out)
    return json.loads(json.dumps(out))


def require(runtime):
    if runtime not in RUNTIMES:
        raise ContainerError("Run as must be Service, Docker or Podman.")
    row = available()[runtime]
    if not row["usable"]:
        raise ContainerError(row["why"])


def pull(runtime, major):
    """Makes sure the Java image is on this machine (pulls it by digest). Raises ContainerError."""
    img = image_for(major)
    if rt.has_image(runtime, img):
        return img
    _log(f"[CONTAINERS] Downloading the Java {major} image for {LABELS[runtime]} ...")
    try:
        r = rt.pull(runtime, img)
    except (CommandError, OSError) as e:
        raise ContainerError(f"Couldn't download the Java {major} image: {e}")
    if r.returncode != 0:
        msg = (r.stderr or r.stdout or "").strip().splitlines()
        text = msg[-1][:300] if msg else f"exit code {r.returncode}"
        if "toomanyrequests" in text.lower() or "rate limit" in text.lower():
            text += " (Docker Hub limits downloads; try again in a few hours)"
        raise ContainerError(f"Couldn't download the Java {major} image: {text}")
    return img


# ---------------------------------------------------------------------------
# Units
# ---------------------------------------------------------------------------
def slice_name(server):
    """The per-server slice a Docker container sits in. A dash in a slice name means nesting,
    so the name has none: "-" and "_" are written as _2d and _5f (unambiguous)."""
    return "rp_" + server.replace("_", "_5f").replace("-", "_2d") + ".slice"


def limit_unit(server):
    """Where a server's memory and CPU are read and limited: its slice for Docker, else its service
    (on Windows always the service: the runner reads the container's numbers)."""
    if on_windows():
        return f"{server}.service"
    from core import takeover
    scope = takeover.scope_unit(server)               # 1.43: a container taken over: its scope
    if scope:
        return scope
    return slice_name(server) if runtime_of(server) == "docker" else f"{server}.service"


def _java_argv(xms, xmx, flags, launch):
    if not (_HEAP_RE.fullmatch(xms or "") and _HEAP_RE.fullmatch(xmx or "")):
        raise ContainerError("The memory setting isn't valid.")
    if not _LAUNCH_RE.fullmatch(launch or ""):
        raise ContainerError("The server's start command isn't one the panel knows.")
    for f in flags:
        if not _FLAG_RE.fullmatch(f):
            raise ContainerError(f"The startup flag {f!r} can't be used in a container.")
    return ["java", f"-Xms{xms}", f"-Xmx{xmx}", *flags, *launch.split(" "), "nogui"]


def container_args(runtime, server, folder, major, uid, gid, edition="java"):
    """The fixed options every container server gets (the walls around it). A Bedrock server's
    stdin stays open (its console) and it finds its libraries in its own folder."""
    bedrock = edition == "bedrock"
    if on_windows():
        return windows_args(server, folder, major, uid, gid, edition)
    args = ["--name", server, "--init", "--network", "host", "--user", f"{int(uid)}:{int(gid)}",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--read-only",
            "--tmpfs", "/tmp:rw,exec,nosuid,nodev,mode=1777", "-e", "HOME=/tmp",
            "--pids-limit", str(PIDS_LIMIT), "--stop-timeout", str(STOP_WAIT),
            "-v", f"{folder}:{paths.CONTAINER_DATA}", "-w", paths.CONTAINER_DATA,
            "--label", f"redstonepanel.server={server}"]
    if bedrock:
        args += ["-i", "-e", "LD_LIBRARY_PATH=."]
    if runtime == "docker":
        args += ["--restart", "no", "--cgroup-parent", slice_name(server),
                 "--log-driver", "json-file", "--log-opt", f"max-size={LOG_MAX[0]}", "--log-opt", f"max-file={LOG_MAX[1]}"]
    else:
        # Under screen (Bedrock) the unit is Type=simple (conmon's ready message isn't waited for),
        # and the output reaches screen through the attached run: passthrough refuses a terminal
        args += ["--cgroups", "split"] + (["--log-driver", "none"] if bedrock else
                                          ["--sdnotify", "conmon", "--log-driver", "passthrough"])
    return args + [image_for(major)]


def windows_args(server, folder, major, uid, gid, edition="java"):
    """1.43, Docker Desktop: the same walls, without host networking (the runner adds the -p
    options at each start) or a slice; stdin open, since the console and `stop` are typed there.
    Bedrock (Linux's program in the folder) finds its libraries there too."""
    return ["--name", server, "--init", "-i", "--user", f"{int(uid)}:{int(gid)}",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--read-only",
            "--tmpfs", "/tmp:rw,exec,nosuid,nodev,mode=1777", "-e", "HOME=/tmp",
            "--pids-limit", str(PIDS_LIMIT), "--stop-timeout", str(STOP_WAIT),
            "-v", f"{folder}:{paths.CONTAINER_DATA}", "-w", paths.CONTAINER_DATA,
            "--label", f"redstonepanel.server={server}",
            *(["-e", "LD_LIBRARY_PATH=."] if edition == "bedrock" else []),
            "--log-driver", "json-file", "--log-opt", f"max-size={LOG_MAX[0]}", "--log-opt", f"max-file={LOG_MAX[1]}",
            image_for(major)]


def windows_launch(launch):
    """Forge and NeoForge start from win_args.txt on Windows; inside the Linux container it's
    unix_args.txt (the installer writes both)."""
    if launch and launch.endswith("/win_args.txt"):
        return launch[:-len("win_args.txt")] + "unix_args.txt"
    return launch


def _quote(arg):
    """One argument as systemd reads it from ExecStart (no shell; quotes and % escaped)."""
    a = str(arg).replace("%", "%%")
    if re.fullmatch(r"[A-Za-z0-9_@%+=:,./-]+", a):
        return a
    return '"' + a.replace("\\", "\\\\").replace('"', '\\"') + '"'


def unit_text(runtime, server, folder, major, xms, xmx, flags, launch, uid, gid, edition="java"):
    """The minecraft-<name>.service unit of a container server. A Bedrock server (1.42) ignores
    the heap, flags and launch: it runs the folder's bedrock_server under screen (see above)."""
    if runtime not in RUNTIMES:
        raise ContainerError("Unknown runtime.")
    if edition not in EDITIONS:
        raise ContainerError("Unknown edition.")
    bedrock = edition == "bedrock"
    if on_windows():
        if runtime != "docker":
            raise ContainerError(WINDOWS_PODMAN_WHY)
        return windows_unit_text(server, folder, major, xms, xmx, flags, launch, uid, gid, edition)
    prog = paths.DOCKER if runtime == "docker" else paths.PODMAN
    argv = list(BEDROCK_ARGV) if bedrock else _java_argv(xms, xmx, flags, launch)
    opts = container_args(runtime, server, folder, major, uid, gid, edition)
    line = lambda parts: " ".join(_quote(p) for p in parts)
    screen = lambda parts: screen_console.start_command(server, folder, line(parts), paths.SCREEN)
    head = f"""[Unit]
Description=Minecraft Server ({server}, {LABELS[runtime]} container)
After=network.target{' ' + paths.DOCKER_SERVICE if runtime == 'docker' else ''}
"""
    # Bedrock quits without saving on a signal: type its own `stop` (the screen session is root's,
    # since the unit has none) and give it time to save, before the runtime's stop
    save = (f"ExecStop=-{paths.SCREEN} -S {server} -p 0 -X stuff \"stop\\r\"\n"
            f"ExecStop=-{paths.TIMEOUT} {BEDROCK_SAVE_WAIT} {prog} wait {server}\n") if bedrock else \
        f"ExecStop=-+{paths.PANEL_CMD} stop-unit {server} $MAINPID\n"
    # 1.43, Java: `stop` over RCON first, so the console shows the save (the drop-in's own
    # ExecStop comes after the unit's, i.e. after `docker stop`, too late for that)
    if runtime == "docker":
        head += f"Requires={paths.DOCKER_SERVICE}\nPartOf={paths.DOCKER_SERVICE}\n"
        start = screen([prog, "start", "-ai", server]) if bedrock else f"{prog} start -a {server}"
        body = f"""
[Service]
WorkingDirectory={folder}
ExecStartPre=-{prog} stop -t {STOP_WAIT} {server}
ExecStartPre=-{prog} rm {server}
ExecStartPre={line([prog, 'create', *opts, *argv])}
ExecStart={start}
{save}ExecStop={prog} stop -t {STOP_WAIT} {server}
ExecStopPost=-{prog} stop -t {STOP_WAIT} {server}
"""
    else:
        run = [prog, "run", "--rm", "--replace", *opts, *argv]
        body = f"""
[Service]
{'Type=simple' if bedrock else 'Type=notify'}
{'' if bedrock else 'NotifyAccess=all' + chr(10)}Delegate=yes
WorkingDirectory={folder}
ExecStart={screen(run) if bedrock else line(run)}
{save}ExecStop={prog} stop {'--ignore ' if bedrock else ''}-t {STOP_WAIT} {server}
"""
    budget = STOP_WAIT * 2 + BEDROCK_SAVE_WAIT
    body += f"""SuccessExitStatus=143
TimeoutStartSec=600
TimeoutStopSec={budget}
Restart=on-failure
RestartSec=20

[Install]
WantedBy=multi-user.target
"""
    return head + body


def windows_unit_text(server, folder, major, xms, xmx, flags, launch, uid, gid, edition="java"):
    """1.43: the unit of a Docker server on a Windows panel, as the runner reads it. ExecStart
    starts with the word "docker" (the runner finds Docker Desktop's docker.exe and adds the -p
    options); X-RedstonePanel-Container tells it to clean up a container left behind. Bedrock
    runs Linux's program in its folder; the runner types `stop` and waits for it to save."""
    bedrock = edition == "bedrock"
    argv = list(BEDROCK_ARGV) if bedrock else _java_argv(xms, xmx, flags, windows_launch(launch))
    opts = windows_args(server, folder, major, uid, gid, edition)
    line = " ".join(f'"{a}"' if " " in str(a) else str(a) for a in ["docker", "run", "--rm", *opts, *argv])
    return f"""[Unit]
Description=Minecraft Server ({server}, Docker container)
After=network.target

[Service]
WorkingDirectory={folder}
ExecStart={line}
X-RedstonePanel-Container=docker
SuccessExitStatus=143
TimeoutStopSec={BEDROCK_SAVE_WAIT if bedrock else STOP_WAIT}
Restart=on-failure
RestartSec=20

[Install]
WantedBy=multi-user.target
"""


def game_ids():
    ids = rt.game_ids()
    if not ids:
        raise ContainerError("The minecraft account doesn't exist yet.")
    return ids


def forget_server(server):
    """The server left the panel or became a plain service: its container (Docker keeps a
    stopped one between starts), its slice's limits and its record go. Never raises."""
    runtime = runtime_of(server)
    if runtime == "docker":
        try:
            rt.remove(runtime, server)
        except (CommandError, OSError):
            pass
    import shutil
    if not on_windows():
        shutil.rmtree(os.path.join(paths.UNIT_DIR, slice_name(server) + ".d"), ignore_errors=True)
    delete_record(server)


# ---------------------------------------------------------------------------
# Java tools beside a container server (installers, map tools)
# ---------------------------------------------------------------------------
def tool_args(server, folder, major, argv, workdir=None, memory=None, mount_at=None, read_only=(),
              low_priority=False):
    """`run --rm` options for a Java tool on a container server's folder, as the game account.
    The folder is mounted at /data, or at mount_at (its own path, for tools whose config files
    hold host paths); read_only: more folders mounted read-only at their own paths."""
    uid, gid = game_ids()
    at = mount_at or paths.CONTAINER_DATA
    args = ["--network", "host", "--user", f"{uid}:{gid}", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--tmpfs", "/tmp:rw,exec,nosuid,nodev,mode=1777",
            "-e", f"HOME={at}", "-v", f"{folder}:{at}"]
    for extra in read_only:
        args += ["-v", f"{extra}:{extra}:ro"]
    args += ["-w", workdir or at, "--label", f"redstonepanel.tool={server}"]
    if memory:
        args += ["--memory", str(memory)]
    if low_priority:
        args += ["--cpu-shares", "2"]          # like nice 19: the game never waits for it
    return args + [image_for(major), *argv]


def inside(path, folder):
    """A path in the server's folder as the container sees it."""
    rel = os.path.relpath(path, folder)
    if rel.startswith(".."):
        raise ContainerError("That file isn't in the server's folder.")
    return paths.CONTAINER_DATA if rel == "." else f"{paths.CONTAINER_DATA}/{rel.replace(os.sep, '/')}"


def _windows_share(folder):
    """1.43: Docker Desktop opens a mounted folder as the signed-in user: let docker-users in
    first (a new server's folder isn't registered yet when its loader's installer runs)."""
    if on_windows():
        from core.platform.windows import containers as win
        ok, why = win._share_folder(folder)
        if not ok:
            raise ContainerError(f"Docker Desktop can't be given the server's folder: {why}")


def run_tool(runtime, server, folder, major, argv, log_path=None, timeout=None, workdir=None):
    pull(runtime, major)
    _windows_share(folder)
    return rt.run_tool(runtime, tool_args(server, folder, major, argv, workdir), log_path=log_path, timeout=timeout)


def run_map_tool(server, folder, argv, cwd, log_path, need, read_only=(), timeout=None):
    """1.40: the map renderer or converter for a container server, in the newest Java image that
    is at least `need`, with the server's folder at its own path (BlueMap's config files hold
    paths) and the tools folder read-only. argv[0] (a host java) becomes the image's java.
    Returns the CompletedProcess; raises ContainerError."""
    runtime = runtime_of(server)
    if not runtime:
        raise ContainerError(f"{server} isn't a container server.")
    fit = sorted(m for m in images() if m >= int(need))
    if not fit:
        raise ContainerError(f"There's no Java {need} image for drawing the map.")
    major = fit[-1]
    pull(runtime, major)
    args = tool_args(server, folder, major, ["java", *argv[1:]], workdir=cwd, mount_at=folder,
                     read_only=tuple(read_only), low_priority=True)
    return rt.run_tool(runtime, args, log_path=log_path, timeout=timeout)


# ---------------------------------------------------------------------------
# After a stop: was it out of memory?
# ---------------------------------------------------------------------------
def oom_killed(server):
    """True when the server's Docker or Podman container was stopped for using too much memory."""
    from core import takeover
    adopted = takeover.record(server)                 # 1.43: a container taken over, by its ID
    if adopted:
        try:
            data = rt.inspect(adopted["runtime"], adopted["id"])
        except (CommandError, OSError):
            return False
        return bool(((data or {}).get("State") or {}).get("OOMKilled"))
    runtime = runtime_of(server)
    if not runtime:
        return False
    try:
        data = rt.inspect(runtime, server)
    except (CommandError, OSError):
        return False
    return bool(((data or {}).get("State") or {}).get("OOMKilled"))


def running_detached(server):
    """A Docker container that runs while its unit doesn't (the daemon crashed with
    live-restore on, or someone restarted the container by hand)."""
    if runtime_of(server) != "docker":
        return False
    try:
        data = rt.inspect("docker", server)
    except (CommandError, OSError):
        return False
    return bool(((data or {}).get("State") or {}).get("Running"))


def watch(busy=()):
    """1.40, from the panel's two-minute check: a Docker server whose container runs while its
    unit doesn't is taken back under its unit (the start stops that container cleanly first, with
    the same 90 seconds to save the world). Returns the servers taken back."""
    from core.platform import services
    done = []
    for server, runtime in sorted(servers().items()):
        if runtime != "docker" or server in busy:
            continue
        try:
            if services.state(server, timeout=10) in ("active", "activating", "deactivating", "reloading"):
                continue
            if not running_detached(server):
                continue
            _log(f"[CONTAINERS] {server}'s Docker container was running without its service "
                 "(Docker restarted it, or it was started by hand): starting the service so the panel "
                 "manages it again.")
            services.start(server, quiet=True)
            done.append(server)
        except (CommandError, OSError) as e:
            _log(f"[CONTAINERS] Checking {server}'s container failed: {e}")
    return done


# ---------------------------------------------------------------------------
# Install Docker / Install Podman (an apt job, like the Java runtimes page)
# ---------------------------------------------------------------------------
PACKAGES = {"docker": "docker.io", "podman": "podman"}
APT_OPTS = ["-o", "Dpkg::Options::=--force-confdef", "-o", "Dpkg::Options::=--force-confold"]
APT_ENV = dict(os.environ, DEBIAN_FRONTEND="noninteractive", LC_ALL="C")
_job = {}
_lock = threading.Lock()


def job():
    with _lock:
        return dict(_job, lines=list(_job.get("lines", []))[-40:]) if _job else None


def _line(text):
    with _lock:
        _job.setdefault("lines", []).append(text[:400])
        del _job["lines"][:-400]


def install(runtime, actor="admin"):
    """Starts installing Docker (docker.io) or Podman from the distribution's packages."""
    from core import platform as _platform
    if runtime not in PACKAGES:
        raise ContainerError("Choose Docker or Podman.")
    if not supported_machine() or _platform.name() in ("windows", "container"):
        raise ContainerError("Docker and Podman can be installed from the panel on Linux panels only.")
    info = available(refresh=True)[runtime]
    if info.get("installed"):
        raise ContainerError(f"{LABELS[runtime]} is already installed.")
    if runtime == "docker" and info.get("snap"):
        raise ContainerError("Docker from the snap store is installed. Remove it (sudo snap remove docker) "
                             "before installing the docker.io package.")
    with _lock:
        if _job.get("state") == "running":
            raise ContainerError(f"Already installing {LABELS[_job['runtime']]}; wait for it to finish.")
        _job.clear()
        _job.update(runtime=runtime, package=PACKAGES[runtime], actor=actor, state="running",
                    started=int(time.time()), finished=None, error=None, lines=[])
        snapshot = dict(_job)
    threading.Thread(target=_run_install, args=(runtime,), daemon=True, name=f"install-{runtime}").start()
    _log(f"[CONTAINERS] {actor} is installing {LABELS[runtime]} ({PACKAGES[runtime]}).")
    return snapshot


def _apt(args):
    cmd = packages.manager_command(APT_OPTS, args)
    _line("$ " + " ".join(cmd))
    p = packages.start(cmd, env=APT_ENV)
    for raw in p.stdout:
        if raw.strip():
            _line(raw.rstrip())
    return p.wait()


def _run_install(runtime):
    error = None
    try:
        code = _apt(["update"])
        if code != 0:
            raise ContainerError("Couldn't update the package lists.")
        code = _apt(["install", "-y", PACKAGES[runtime]])
        if code != 0:
            raise ContainerError(f"apt-get couldn't install {PACKAGES[runtime]} (exit code {code}).")
        if runtime == "docker":
            from core.platform import services
            try:
                services.other_control(paths.DOCKER_SERVICE, "start")
            except Exception:
                pass
    except Exception as e:
        error = str(e) or type(e).__name__
    with _lock:
        _job.update(state="failed" if error else "done", error=error, finished=int(time.time()))
    available(refresh=True)
    _log(f"[CONTAINERS] Installing {LABELS[runtime]} " + (f"failed: {error}" if error else "finished."))


def _log(text):
    from core import manager
    manager.write_log(text)
