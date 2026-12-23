"""Docker from inside the panel image (1.41): the same calls as the Linux side, through the
mounted socket, with every folder turned into what the daemon outside can mount (_docker.py).

The panel image drives one engine, the one behind its socket (Docker, or Podman's
Docker-compatible podman.socket), so every server it makes is recorded as "docker".
"""
import json
import subprocess

from core.platform.container import _docker

RUNTIMES = ("docker", "podman")
PULL_TIMEOUT = 1800


def program(runtime):
    """The docker program for "docker"; None for "podman" (the image talks to one engine)."""
    return _docker.program() if runtime == "docker" else None


def snap_docker():
    return False


def _run(runtime, args, timeout=60):
    if runtime != "docker":
        raise FileNotFoundError("The panel image runs servers with the engine behind its socket only.")
    return _docker.run(args, timeout=timeout)


def info(timeout=10):
    out = {"docker": {"installed": bool(_docker.program()), "running": False, "version": None, "snap": False},
           "podman": {"installed": False, "running": False, "version": None, "snap": False}}
    if out["docker"]["installed"]:
        try:
            r = _docker.run(["version", "--format", "{{.Server.Version}}"], timeout=timeout)
            if r.returncode == 0 and r.stdout.strip():
                out["docker"].update(running=True, version=r.stdout.strip().splitlines()[0][:40])
        except (OSError, subprocess.SubprocessError):
            pass
    return out


def pull(runtime, image, timeout=PULL_TIMEOUT):
    return _run(runtime, ["pull", "--quiet", image], timeout=timeout)


def has_image(runtime, image, timeout=30):
    try:
        return _run(runtime, ["image", "inspect", "--format", "{{.Id}}", image], timeout=timeout).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def create(runtime, args, timeout=120):
    """`docker create ARGS`, with the server's folder given as the daemon sees it."""
    try:
        args = _docker.host_args(args)
    except _docker.NotMounted as e:
        return subprocess.CompletedProcess(["docker", "create"], 1, "", str(e))
    return _run(runtime, ["create", *args], timeout=timeout)


def remove(runtime, name, timeout=120):
    _run(runtime, ["stop", "-t", "90", name], timeout=timeout)
    return _run(runtime, ["rm", "-f", name], timeout=timeout)


def inspect(runtime, name, timeout=30):
    if runtime != "docker":
        return None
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
    """`docker run --rm ARGS` for a Java tool next to a container server, folders translated."""
    try:
        args = _docker.host_args(args)
    except _docker.NotMounted as e:
        return subprocess.CompletedProcess(["docker", "run"], 1, "", str(e))
    prog = _docker.program()
    if not prog or runtime != "docker":
        raise FileNotFoundError("docker isn't in the panel's image.")
    cmd = [prog, "run", "--rm", *args]
    if log_path:
        with open(log_path, "ab") as out:
            return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                  timeout=timeout, env=_docker.env())
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=_docker.env())


def game_ids(account="minecraft"):
    """(uid, gid) of the game account the image makes (a fixed uid: files on the volume keep it)."""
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
    """`inspect` of every container of the engine behind the socket, running or stopped."""
    if runtime != "docker" or not _docker.program():
        return []
    try:
        r = _docker.run(["ps", "-a", "-q", "--no-trunc"], timeout=timeout)
        ids = [i for i in r.stdout.split() if i] if r.returncode == 0 else []
        if not ids:
            return []
        r = _docker.run(["inspect", "--type", "container", *ids[:200]], timeout=timeout)
        data = json.loads(r.stdout) if r.stdout.strip().startswith("[") else []
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    return [d for d in data if isinstance(d, dict)] if isinstance(data, list) else []


def stop(runtime, name, timeout=150):
    return _run(runtime, ["stop", "-t", "90", name], timeout=timeout)


def start(runtime, name, timeout=120):
    return _run(runtime, ["start", name], timeout=timeout)


def update_restart(runtime, name, policy, timeout=60):
    return _run(runtime, ["update", "--restart", policy, name], timeout=timeout)


def _helper(mount, dest_args, command, timeout):
    """A throwaway container of the panel's own image with the found container's mount at /from
    (read-only) and dest_args (the panel's folder, translated). The daemon is outside, so this is
    the only way the panel reads a folder of the machine. No network, no extra rights."""
    if mount.get("Type") == "volume" and mount.get("Name"):
        src = f"type=volume,source={mount['Name']},target=/from,readonly"
    elif mount.get("Type") == "bind" and str(mount.get("Source") or "").startswith("/"):
        src = f"type=bind,source={mount['Source']},target=/from,readonly"
    else:
        raise FileNotFoundError("The container's data isn't a volume or a folder, so it can't be read.")
    me = _docker.inspect(_docker.self_id()) or {}
    image = me.get("Image")
    if not image:
        raise FileNotFoundError("The panel can't find its own image to read the container's data with.")
    try:
        opts = _docker.host_args(["--network", "none", "--user", "0:0", "--label", "redstonepanel.tool=import",
                                  "--mount", src, *dest_args])
    except _docker.NotMounted as e:
        raise FileNotFoundError(str(e))
    return _docker.run(["run", "--rm", *opts, "--entrypoint", "sh", image, "-c", command], timeout=timeout)


def copy_mount(runtime, mount, dest, timeout=None):
    """Copies a container's mount into the panel's folder dest (on its data volume), through a
    helper container; links are copied as links."""
    return _helper(mount, ["-v", f"{dest}:/to"], "cp -a /from/. /to/", timeout)


def mount_size(runtime, mount, timeout=300):
    try:
        r = _helper(mount, [], "du -s -B1 /from", timeout)
        return int(r.stdout.split()[0]) if r.returncode == 0 and r.stdout.split() else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def read_mount_file(runtime, mount, rel, limit=65536):
    """None: reading a file of the machine needs a helper container, too slow for a list. The
    import checks the copy instead."""
    return None


def update_limits(runtime, name, memory_max=None, cpu=None, timeout=60):
    args = ["update"]
    if memory_max:
        args += ["--memory", str(int(memory_max)), "--memory-swap", str(int(memory_max))]
    args += ["--cpus", f"{cpu:g}" if cpu else "0"]
    return _run(runtime, args + [name], timeout=timeout)


def security_options(runtime, timeout=20):
    try:
        r = _run(runtime, ["info", "--format", "{{json .SecurityOptions}}"], timeout=timeout)
        data = json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    return [str(x) for x in data] if isinstance(data, list) else []


def cgroup_usage(runtime, cid):
    return None                    # the panel image reads `docker stats` for its servers (services.py)
