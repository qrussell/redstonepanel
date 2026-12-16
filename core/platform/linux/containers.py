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
