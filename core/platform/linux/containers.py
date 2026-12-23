"""Docker and Podman on Linux (1.40): the programs, images and containers of container servers.

A container server is still a `minecraft-<name>.service` unit; this area only runs the `docker`
and `podman` programs for the panel (core/containers.py decides what to run). Every argument
comes from core/containers.py, which builds them from fixed, checked values: never an image,
mount or option from a request (docs/design/docker.md, Security).
"""
import json
import os
import subprocess

from core.platform import paths
from core.platform.linux._run import quiet

RUNTIMES = ("docker", "podman")
PULL_TIMEOUT = 1800


def program(runtime):
    """The runtime's program, or None when the distribution's package isn't installed."""
    path = {"docker": paths.DOCKER, "podman": paths.PODMAN}.get(runtime)
    return path if path and os.path.isfile(path) and os.access(path, os.X_OK) else None


def snap_docker():
    """Docker from the snap store is installed (not supported: its service and program differ)."""
    return os.path.isfile(paths.SNAP_DOCKER)


def _run(runtime, args, timeout=60):
    prog = program(runtime)
    if not prog:
        raise FileNotFoundError(f"{runtime} isn't installed.")
    return quiet([prog, *args], timeout=timeout)


def info(timeout=10):
    """{"docker": {"installed", "running", "version", "snap"}, "podman": {...}}. Docker runs
    when its daemon answers; Podman has no daemon, so it runs when it is installed."""
    out = {}
    for rt in RUNTIMES:
        row = {"installed": bool(program(rt)), "running": False, "version": None,
               "snap": rt == "docker" and snap_docker()}
        if row["installed"]:
            try:
                r = _run(rt, ["version", "--format", "{{.Server.Version}}" if rt == "docker" else "{{.Client.Version}}"],
                         timeout=timeout)
                if r.returncode == 0 and r.stdout.strip():
                    row["running"], row["version"] = True, r.stdout.strip().splitlines()[0][:40]
            except (OSError, subprocess.SubprocessError):
                pass
        out[rt] = row
    return out


def pull(runtime, image, timeout=PULL_TIMEOUT):
    """Downloads an image (by digest). Returns the CompletedProcess."""
    return _run(runtime, ["pull", "--quiet", image], timeout=timeout)


def has_image(runtime, image, timeout=30):
    try:
        return _run(runtime, ["image", "inspect", "--format", "{{.Id}}", image], timeout=timeout).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def create(runtime, args, timeout=120):
    """`docker create ARGS` (the container a Docker unit attaches to). Returns the CompletedProcess."""
    return _run(runtime, ["create", *args], timeout=timeout)


def remove(runtime, name, timeout=120):
    """Stops (saving) and removes a container the panel made. Returns the CompletedProcess."""
    _run(runtime, ["stop", "-t", "90", name], timeout=timeout)
    return _run(runtime, ["rm", "-f", name], timeout=timeout)


def inspect(runtime, name, timeout=30):
    """The container's `inspect` answer (a dict), or None when there is no such container."""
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
    """`docker run --rm ARGS` for a Java tool (map renderer, installer) next to a container
    server. Output goes to log_path when given. Returns the CompletedProcess."""
    prog = program(runtime)
    if not prog:
        raise FileNotFoundError(f"{runtime} isn't installed.")
    cmd = [prog, "run", "--rm", *args]
    if log_path:
        with open(log_path, "ab") as out:
            return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                  timeout=timeout)
    return quiet(cmd, timeout=timeout)


def game_ids(account="minecraft"):
    """(uid, gid) of the game account, or None."""
    import pwd
    try:
        pw = pwd.getpwnam(account)
    except KeyError:
        return None
    return pw.pw_uid, pw.pw_gid


# ---------------------------------------------------------------------------
# 1.42: Minecraft containers the panel didn't make (found, then imported)
# ---------------------------------------------------------------------------
def listing(runtime, timeout=60):
    """`inspect` of every container of this runtime, running or stopped (root's only: users'
    rootless Podman containers aren't visible to root). [] when the runtime isn't usable."""
    if not program(runtime):
        return []
    try:
        r = _run(runtime, ["ps", "-a", "-q", "--no-trunc"], timeout=timeout)
        ids = [i for i in r.stdout.split() if i] if r.returncode == 0 else []
        if not ids:
            return []
        r = _run(runtime, ["inspect", "--type", "container", *ids[:200]], timeout=timeout)
        data = json.loads(r.stdout) if r.returncode == 0 or r.stdout.strip().startswith("[") else []
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    return [d for d in data if isinstance(d, dict)] if isinstance(data, list) else []


def stop(runtime, name, timeout=150):
    """`stop -t 90`: the server inside gets 90 seconds to save the world."""
    return _run(runtime, ["stop", "-t", "90", name], timeout=timeout)


def start(runtime, name, timeout=120):
    return _run(runtime, ["start", name], timeout=timeout)


def update_restart(runtime, name, policy, timeout=60):
    """Sets the container's restart policy (Podman needs 5.1 or newer for this)."""
    return _run(runtime, ["update", "--restart", policy, name], timeout=timeout)


def copy_mount(runtime, mount, dest, timeout=None):
    """Copies the contents of a container's mount (a row of inspect's Mounts) into the folder dest,
    links copied as links (never followed). On Linux the mount's Source is a folder of this
    machine (a bind mount, or the volume's _data folder)."""
    src = mount.get("Source") or ""
    if not src.startswith("/") or not os.path.isdir(src):
        raise FileNotFoundError(f"The container's data folder {src or '(none)'} isn't on this machine.")
    return quiet(["cp", "-a", "--no-dereference", "--", src.rstrip("/") + "/.", dest], timeout=timeout)


def mount_size(runtime, mount, timeout=300):
    """Bytes in a container's mount, or None when they can't be counted."""
    src = mount.get("Source") or ""
    if not src.startswith("/") or not os.path.isdir(src):
        return None
    try:
        r = quiet(["du", "-s", "-B1", "--", src], timeout=timeout)
        return int(r.stdout.split()[0]) if r.returncode == 0 and r.stdout.split() else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def read_mount_file(runtime, mount, rel, limit=65536):
    """A small text file from a container's mount (server.properties), or None."""
    src = mount.get("Source") or ""
    if not src.startswith("/") or ".." in rel.split("/"):
        return None
    path = os.path.join(src, rel)
    try:
        if os.path.islink(path) or not os.path.isfile(path):
            return None
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return None


# ---------------------------------------------------------------------------
# 1.43: containers taken over in place
# ---------------------------------------------------------------------------
def update_limits(runtime, name, memory_max=None, cpu=None, timeout=60):
    """A memory cap (bytes, None for none) and CPU share (cores, None for none) on a container
    the panel took over: they live on the container (`update`), since the game isn't in the
    unit's cgroup. Docker can't lift a memory cap without a value, so "none" is the machine's."""
    args = ["update"]
    if memory_max:
        args += ["--memory", str(int(memory_max)), "--memory-swap", str(int(memory_max))]
    args += ["--cpus", f"{cpu:g}" if cpu else "0"]
    return _run(runtime, args + [name], timeout=timeout)


def security_options(runtime, timeout=20):
    """The engine's security options ("name=userns" when user namespaces are remapped, "name=rootless")."""
    try:
        r = _run(runtime, ["info", "--format", "{{json .SecurityOptions}}" if runtime == "docker"
                           else "{{json .Host.Security}}"], timeout=timeout)
        data = json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    if isinstance(data, list):
        return [str(x) for x in data]
    if isinstance(data, dict):                    # Podman: {"rootless": false, ...}
        return [f"name={k}" for k, v in data.items() if v is True]
    return []


CGROUP_FS = "/sys/fs/cgroup"


def cgroup_usage(runtime, cid):
    """(memory bytes, CPU nanoseconds) of a container from its cgroup (v2, else v1), whichever cgroup driver
    made it: a systemd scope or Docker's and Podman's own folders (cgroupfs). None when not found."""
    cid = str(cid)
    if not cid.isalnum():
        return None
    prefix = "docker" if runtime == "docker" else "libpod"
    for rel in (f"system.slice/{prefix}-{cid}.scope", f"machine.slice/libpod-{cid}.scope",
                f"docker/{cid}", f"libpod_parent/libpod-{cid}", f"machine.slice/libpod-{cid}.scope/container"):
        folder = os.path.join(CGROUP_FS, rel)
        try:
            with open(os.path.join(folder, "memory.current"), encoding="ascii") as f:
                memory = int(f.read().strip())
            cpu = None
            with open(os.path.join(folder, "cpu.stat"), encoding="ascii") as f:
                for line in f:
                    k, _, v = line.partition(" ")
                    if k == "usage_usec" and v.strip().isdigit():
                        cpu = int(v) * 1000
            return memory, cpu
        except (OSError, ValueError):
            continue
    # cgroup v1 (older systems): memory and cpuacct controllers, each in its own tree
    for rel in (f"system.slice/{prefix}-{cid}.scope", f"docker/{cid}", f"libpod_parent/libpod-{cid}",
                f"machine.slice/libpod-{cid}.scope"):
        try:
            with open(os.path.join(CGROUP_FS, "memory", rel, "memory.usage_in_bytes"), encoding="ascii") as f:
                memory = int(f.read().strip())
        except (OSError, ValueError):
            continue
        try:
            with open(os.path.join(CGROUP_FS, "cpuacct", rel, "cpuacct.usage"), encoding="ascii") as f:
                cpu = int(f.read().strip())
        except (OSError, ValueError):
            cpu = None
        return memory, cpu
    return None
