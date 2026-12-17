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
