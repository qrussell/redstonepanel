"""This machine, from inside the panel image: the Linux side's code (addresses, files, accounts
of the image), with no sign-in by the machine's accounts (the image has none worth signing in
with: panel accounts, passkeys, two-factor and Discord sign-in work as everywhere) and no other
Minecraft services to find (systemd isn't here)."""
import os
import subprocess

from core.platform.linux.system import *         # noqa: F401,F403
from core.platform.linux.system import _cgroup_unit  # noqa: F401

SYSTEM_ACCOUNTS = False


def check_system_password(username, password):
    return False


def canonical_account(username):
    return None


def system_account_exists(username):
    return False


def system_account_allowed(username, groups=("sudo",)):
    return False


def other_game_services():
    return []



def _server_ports(folder):
    """The ports a Java server's server.properties gives it (server, RCON, Query)."""
    out = set()
    try:
        with open(os.path.join(folder, "server.properties"), encoding="utf-8", errors="replace") as f:
            for line in f:
                key, _, value = line.strip().partition("=")
                if key in ("server-port", "rcon.port", "query.port") and value.strip().isdigit():
                    out.add(int(value.strip()))
    except OSError:
        pass
    return out


def listeners():
    """The Linux answer, with the sockets of the panel's own servers given to them. The panel's
    container can't see the processes of its sibling containers (another process namespace), so
    a socket nobody here owns, on a port a running server of this panel is set to use, is that
    server's (with host networking every container's sockets are on the machine's network)."""
    from core.platform.linux import system as _linux
    from core.platform.container import _docker
    rows = _linux.listeners()
    if not any(r.get("pid") is None for r in rows):
        return rows
    owners = {}
    try:
        r = _docker.run(["ps", "--filter", "label=redstonepanel.server", "--format",
                         '{{.Label "redstonepanel.server"}}'], timeout=20)
        running = [n.strip() for n in (r.stdout or "").splitlines() if n.strip()] if r.returncode == 0 else []
    except (OSError, subprocess.SubprocessError):
        running = []
    from core.platform import services
    for server in running:
        try:
            folder = services.working_dir(server)
        except OSError:
            folder = ""
        for port in _server_ports(folder) if folder else ():
            owners.setdefault(port, server)
    out = []
    for row in rows:
        server = owners.get(row.get("port")) if row.get("pid") is None else None
        if server:
            row = dict(row, program="java", service=f"{server}.service", user="minecraft",
                       command=f"java (the {server} container)")
        out.append(row)
    return out
