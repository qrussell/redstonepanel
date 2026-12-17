"""The Docker socket filter for the panel image on a Mac (1.41, docs/design/docker.md, Security).

Mounting Docker's socket gives a program root over Docker. On Linux that is root on the machine,
as the native panel already is. On a Mac it is more: Docker Desktop shares /Users, /Volumes,
/private and /tmp with containers, so a flaw in the panel could start a container that mounts
the Mac user's home folder. The Mac Compose file (packaging/docker/compose.mac.yaml) therefore
runs this filter in a container of its own, between the panel and Docker: it holds the real
socket, and gives the panel one of its own (on a volume only the two share) that passes what the
panel does with containers and images and refuses the rest:

  * a container create that mounts a folder of the host (a bind mount), is privileged, adds
    capabilities or devices, or asks for the host's process, IPC, UTS or user namespaces
    (the host's network is allowed: servers use it, inside Docker Desktop's VM);
  * every endpoint not listed below (exec, build, swarm, plugins, system-wide changes ...).

Ready-made socket proxies filter by endpoint only, so this is a small piece of our own, tested in
tests/test_sockfilter.py. Run with `redstonepanel socket-filter` (the image's command).
"""
import json
import os
import re
import socket
import threading

from core.platform import paths

UPSTREAM = os.environ.get("RP_FILTER_UPSTREAM", paths.DOCKER_SOCKET_FILE)
LISTEN = os.environ.get("RP_FILTER_SOCKET", paths.FILTER_SOCKET_FILE)
MAX_HEAD = 64 * 1024
MAX_BODY = 4 * 1024 * 1024

_V = r"(?:/v[0-9.]+)?"
_ID = r"[A-Za-z0-9][A-Za-z0-9_.-]*"
ALLOWED = [
    ("GET", rf"{_V}/(_ping|version|info)"),
    ("HEAD", rf"{_V}/_ping"),
    ("GET", rf"{_V}/containers/json"),
    ("GET", rf"{_V}/containers/{_ID}/(json|logs|stats|top)"),
    ("POST", rf"{_V}/containers/create"),
    ("POST", rf"{_V}/containers/{_ID}/(start|stop|restart|kill|wait|update|rename|resize|attach)"),
    ("DELETE", rf"{_V}/containers/{_ID}"),
    ("GET", rf"{_V}/images/json"),
    ("GET", rf"{_V}/images/[^?]+/json"),
    ("POST", rf"{_V}/images/create"),
    ("GET", rf"{_V}/volumes(/{_ID})?"),
]
NAMESPACES = ("PidMode", "IpcMode", "UTSMode", "UsernsMode", "CgroupnsMode")


class Refused(ValueError):
    pass


def check_request(method, target):
    """Raises Refused unless the endpoint is one the panel uses."""
    path = target.split("?", 1)[0]
    for m, pattern in ALLOWED:
        if method == m and re.fullmatch(pattern, path):
            return
    raise Refused(f"{method} {path} isn't something RedstonePanel does with Docker.")


def check_create(body):
    """Raises Refused for a container create that reaches outside Docker's own volumes."""
    try:
        spec = json.loads(body or b"{}")
    except ValueError:
        raise Refused("The container's settings aren't JSON.")
    host = spec.get("HostConfig") or {}
    for bind in host.get("Binds") or []:
        source = str(bind).split(":", 1)[0]
        if source.startswith("/") or source.startswith("."):
            raise Refused(f"Mounting a folder of the computer ({source}) isn't allowed; use a Docker volume.")
    for m in host.get("Mounts") or []:
        if (m or {}).get("Type") not in ("volume", "tmpfs"):
            raise Refused(f"A {m.get('Type')} mount isn't allowed; use a Docker volume.")
    if host.get("Privileged"):
        raise Refused("Privileged containers aren't allowed.")
    if host.get("CapAdd"):
        raise Refused("Adding capabilities isn't allowed.")
    if host.get("Devices") or host.get("DeviceRequests") or host.get("DeviceCgroupRules"):
        raise Refused("Devices aren't allowed.")
    for key in NAMESPACES:
        if str(host.get(key) or "").startswith(("host", "container:")):
            raise Refused(f"{key} {host.get(key)} isn't allowed.")
    for opt in host.get("SecurityOpt") or []:
        if "unconfined" in str(opt) or str(opt).startswith(("seccomp", "apparmor", "label")):
            raise Refused(f"Security option {opt} isn't allowed.")
    if host.get("VolumeDriver") or host.get("VolumesFrom"):
        raise Refused("Volumes from other containers or drivers aren't allowed.")


def _read_head(conn):
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(4096)
        if not chunk:
            return None, b""
        data += chunk
        if len(data) > MAX_HEAD:
            raise Refused("The request is too large.")
    head, _, rest = data.partition(b"\r\n\r\n")
    return head.decode("latin-1"), rest


def _read_body(conn, headers, rest):
    if headers.get("transfer-encoding", "").lower() == "chunked":
        data, body = rest, b""
        while True:
            while b"\r\n" not in data:
                more = conn.recv(65536)
                if not more:
                    raise Refused("The request ended early.")
                data += more
            size_line, _, data = data.partition(b"\r\n")
            size = int(size_line.split(b";")[0] or b"0", 16)
            if size == 0:
                return body
            while len(data) < size + 2:
                more = conn.recv(65536)
                if not more:
                    raise Refused("The request ended early.")
                data += more
            body += data[:size]
            data = data[size + 2:]
            if len(body) > MAX_BODY:
                raise Refused("The request is too large.")
    length = int(headers.get("content-length") or 0)
    if length > MAX_BODY:
        raise Refused("The request is too large.")
    body = rest
    while len(body) < length:
        more = conn.recv(min(65536, length - len(body)))
        if not more:
            raise Refused("The request ended early.")
        body += more
    return body[:length]


def _refuse(conn, message):
    body = json.dumps({"message": f"RedstonePanel's socket filter: {message}"}).encode()
    conn.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Type: application/json\r\nConnection: close\r\n"
                 + f"Content-Length: {len(body)}\r\n\r\n".encode() + body)


def _pipe(src, dst):
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def handle(conn, upstream=UPSTREAM):
    """One connection: one checked request, forwarded with Connection: close, then the answer
    (or the attached stream) piped back."""
    try:
        head, rest = _read_head(conn)
        if head is None:
            return
        lines = head.split("\r\n")
        method, target, _version = (lines[0].split(" ") + ["", ""])[:3]
        headers = {}
        for line in lines[1:]:
            k, _, v = line.partition(":")
            headers[k.strip().lower()] = v.strip()
        check_request(method, target)
        body = _read_body(conn, headers, rest)
        if method == "POST" and re.fullmatch(rf"{_V}/containers/create", target.split("?", 1)[0]):
            check_create(body)
        keep = [l for l in lines[1:] if l.split(":", 1)[0].strip().lower()
                not in ("connection", "content-length", "transfer-encoding")]
        out = "\r\n".join([lines[0], *keep, "Connection: close", f"Content-Length: {len(body)}"]) + "\r\n\r\n"
        up = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        up.connect(upstream)
        up.sendall(out.encode("latin-1") + body)
        back = threading.Thread(target=_pipe, args=(conn, up), daemon=True)
        back.start()
        _pipe(up, conn)
        up.close()
    except Refused as e:
        try:
            _refuse(conn, str(e))
        except OSError:
            pass
    except (OSError, ValueError):
        pass
    finally:
        try:
            conn.close()
        except OSError:
            pass


def serve(listen=LISTEN, upstream=UPSTREAM):
    os.makedirs(os.path.dirname(listen), exist_ok=True)
    try:
        os.remove(listen)
    except FileNotFoundError:
        pass
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(listen)
    os.chmod(listen, 0o660)
    srv.listen(64)
    print(f"[socket-filter] {listen} -> {upstream}", flush=True)
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=handle, args=(conn, upstream), daemon=True).start()
