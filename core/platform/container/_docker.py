"""Talking to Docker from inside the panel's container: the `docker` program (Debian's docker-cli
package in the image) over the socket the admin mounted, and the paths the daemon sees.

The daemon runs outside the panel's container, so a folder the panel names (its own view,
/var/lib/redstonepanel/servers/minecraft-java) means nothing to it. host_args() turns every
-v FOLDER:TARGET in a create or run into what the daemon can mount: the matching part of the
panel's own bind mount, or the panel's volume with a sub-path (Docker Engine 26 or later).
"""
import json
import os
import posixpath
import re
import shutil
import socket
import subprocess
import threading
import time

from core.platform import paths

DOCKER = "docker"
_ID_RE = re.compile(r"/containers/([0-9a-f]{64})/")
_cache = {"mounts": None, "at": 0}
_lock = threading.Lock()
MOUNTS_TTL = 300


def program():
    """The docker program, or None."""
    p = paths.DOCKER if os.path.isfile(paths.DOCKER) else shutil.which(DOCKER)
    return p if p and os.access(p, os.X_OK) else None


def env():
    e = dict(os.environ)
    if paths.DOCKER_SOCKET:
        e["DOCKER_HOST"] = paths.DOCKER_SOCKET
    return e


def run(args, timeout=60, input=None):
    """`docker ARGS` -> CompletedProcess (text). Raises FileNotFoundError without the program."""
    prog = program()
    if not prog:
        raise FileNotFoundError("The docker program isn't in the panel's image.")
    return subprocess.run([prog, *args], capture_output=True, text=True, timeout=timeout, env=env(),
                          input=input, stdin=None if input is not None else subprocess.DEVNULL)


def inspect_many(names, timeout=30):
    """{name: inspect dict} for the containers that exist (one call for all of them)."""
    names = [n for n in names if n]
    if not names:
        return {}
    try:
        r = run(["inspect", "--type", "container", *names], timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return {}
    try:
        data = json.loads(r.stdout or "[]")
    except ValueError:
        return {}
    out = {}
    for row in data if isinstance(data, list) else []:
        if isinstance(row, dict):
            out[str(row.get("Name", "")).lstrip("/")] = row
    return out


def inspect(name, timeout=30):
    return inspect_many([name], timeout).get(name)


# ---------------------------------------------------------------------------
# The panel's own container and its mounts
# ---------------------------------------------------------------------------
def self_id(mountinfo=None, hostname=None):
    """The panel's own container: RP_SELF, else the id Docker and Podman write into the paths of
    the files they mount (/etc/hostname, /etc/resolv.conf), else the host name (with host
    networking that is the machine's, which is why the image's Compose file sets RP_SELF)."""
    if paths.SELF:
        return paths.SELF
    if mountinfo is None:
        try:
            with open(os.path.join(paths.PROC, "self", "mountinfo"), encoding="utf-8", errors="replace") as f:
                mountinfo = f.read()
        except OSError:
            mountinfo = ""
    m = _ID_RE.search(mountinfo or "")
    if m:
        return m.group(1)
    return hostname or socket.gethostname()


_network = {"value": None, "at": 0}
NETWORK_TTL = 300


def panel_network(refresh=False, data=None):
    """1.43: the network the panel's own container is on, which its servers join with their
    ports published; None with host networking (servers on the host's network, as in 1.41).
    RP_NETWORK ("host" or a network's name) decides when set; else Docker is asked once in a while.
    The default "bridge" network has no names, so the panel finds a server by its address."""
    if paths.NETWORK:
        return None if paths.NETWORK == "host" else paths.NETWORK
    with _lock:
        if not refresh and data is None and _network["at"] and time.monotonic() - _network["at"] < NETWORK_TTL:
            return _network["value"]
    if data is None:
        data = inspect(self_id()) or {}
        if not data:
            return None                                   # Docker didn't say: host networking, as before
    mode = str((data.get("HostConfig") or {}).get("NetworkMode") or "host")
    if mode == "host" or mode.startswith("container:") or mode == "none":
        value = None
    elif mode == "default":
        value = "bridge"
    else:
        value = mode
    with _lock:
        _network.update(value=value, at=time.monotonic())
    return value


def address_on(name, network, data=None):
    """A container's address on a network (it changes at every start), or None."""
    data = inspect(name) if data is None else data
    nets = ((data or {}).get("NetworkSettings") or {}).get("Networks") or {}
    ip = (nets.get(network) or {}).get("IPAddress")
    if not ip:
        ip = next((n.get("IPAddress") for n in nets.values() if isinstance(n, dict) and n.get("IPAddress")), None)
    return ip or None


_engine = {"podman": None}


def is_podman():
    """The socket is Podman's Docker-compatible one (asked once). Podman's compatible API ignores
    volume sub-paths, so host_mount() mounts the folder inside the volume instead (1.41.1)."""
    if _engine["podman"] is None:
        try:
            r = run(["version", "--format", "{{json .Server.Components}}"], timeout=15)
            _engine["podman"] = r.returncode == 0 and "Podman Engine" in (r.stdout or "")
        except (OSError, subprocess.SubprocessError):
            return False
    return _engine["podman"]


def mounts(refresh=False):
    """The panel container's mounts: [{"Type", "Source", "Destination", "Name"}], longest
    destination first. [] when Docker can't say."""
    with _lock:
        if not refresh and _cache["mounts"] is not None and time.monotonic() - _cache["at"] < MOUNTS_TTL:
            return list(_cache["mounts"])
    data = inspect(self_id()) or {}
    rows = [m for m in data.get("Mounts") or [] if isinstance(m, dict) and m.get("Destination")]
    rows.sort(key=lambda m: len(m["Destination"]), reverse=True)
    with _lock:
        _cache.update(mounts=rows, at=time.monotonic())
    return list(rows)


class NotMounted(OSError):
    """A folder the panel would hand to a server isn't on anything mounted into the panel."""


def host_mount(source, target, read_only=False, rows=None, podman=None):
    """The create/run options that mount the panel's folder `source` at `target` in a sibling."""
    rows = mounts() if rows is None else rows
    podman = is_podman() if podman is None else podman
    # The image is Linux: these are POSIX paths, also when the tests run on Windows
    source = posixpath.normpath(source)
    for m in rows:
        dest = posixpath.normpath(m["Destination"])
        if source != dest and not source.startswith(dest.rstrip("/") + "/"):
            continue
        rel = posixpath.relpath(source, dest)
        if m.get("Type") == "bind":
            host = m.get("Source") or ""
            host = host if rel == "." else host.rstrip("/") + "/" + rel
            return ["-v", f"{host}:{target}" + (":ro" if read_only else "")]
        if m.get("Type") == "volume" and m.get("Name") and podman and rel != "." and m.get("Source", "").startswith("/"):
            # Podman's Docker API drops VolumeOptions.Subpath and would mount the whole volume: a
            # local Podman volume is a folder on its machine, so mount the server's folder in it
            host = m["Source"].rstrip("/") + "/" + rel
            return ["-v", f"{host}:{target}" + (":ro" if read_only else "")]
        if m.get("Type") == "volume" and m.get("Name"):
            opt = f"type=volume,source={m['Name']},target={target}"
            if rel != ".":
                opt += f",volume-subpath={rel}"
            if read_only:
                opt += ",readonly"
            return ["--mount", opt]
    raise NotMounted(f"{source} isn't on a volume or folder mounted into the panel's container, so a "
                     "server's container can't be given it. Keep servers under the panel's data volume.")


def host_args(args, rows=None, podman=None):
    """create/run options with every -v FOLDER:TARGET[:ro] made into what the daemon can mount,
    and no --cgroup-parent (no systemd slices here: limits are `docker update`'s). Stops at the
    image (the first word naming a digest); the rest is the program and its arguments."""
    out, i, args = [], 0, list(args)
    while i < len(args):
        a = args[i]
        if "@sha256:" in a:
            return out + args[i:]
        if a == "--cgroup-parent" and i + 1 < len(args):
            i += 2
            continue
        if a == "-v" and i + 1 < len(args):
            parts = args[i + 1].split(":")
            if len(parts) >= 2 and parts[0].startswith("/"):
                out += host_mount(parts[0], parts[1], read_only=len(parts) > 2 and parts[2] == "ro", rows=rows,
                                  podman=podman)
                i += 2
                continue
        out.append(a)
        i += 1
    return out


def reachable(timeout=10):
    """The Docker (or Podman) engine on the mounted socket answers."""
    try:
        return run(["version", "--format", "{{.Server.Version}}"], timeout=timeout).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False
