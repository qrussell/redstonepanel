"""Servers that run in a Docker or Podman container: their records (groundwork for 1.40).

Plan: docs/design/docker.md. A container server is still a `minecraft-<name>.service` unit, but
its unit starts `docker start -a NAME` (or `podman run ...`), so the unit can't say which account
the game runs as, which edition it is, or what heap it has. The panel keeps that in a record per
server, DATA_DIR/containers/<name>.json, written only by the panel (root):

    {"runtime": "docker" | "podman", "container": "<id>", "edition": "java" | "bedrock",
     "user": "minecraft", "xms": "1G", "xmx": "4G"}

Nothing in this release writes records; manager.launch() and manager.server_run_as() already
read them, so that the code which reads a server's Java, heap and account asks one place.

Safety rule: a container unit has no User=, and an empty User= means root. A record that exists
but can't be read must therefore never let the panel fall back to the unit's answer: it is read
as a container server running as the `minecraft` account.
"""
import json
import os
import re

from core.platform import paths

DIR = os.path.join(paths.DATA_DIR, "containers")
RUNTIMES = ("docker", "podman")
EDITIONS = ("java", "bedrock")
DEFAULT_USER = "minecraft"

_NAME_RE = re.compile(r"^minecraft[A-Za-z0-9_.@-]*$")
_USER_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
_HEAP_RE = re.compile(r"^[0-9]{1,6}[KkMmGg]$")
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


def record_path(server):
    return os.path.join(DIR, f"{server}.json")


def record(server):
    """The server's container record, cleaned: {"runtime", "container", "edition", "user", and
    "xms"/"xmx" when set}; None when the server isn't a container server. A record that is
    there but unreadable or malformed comes back as {"runtime": None, "user": "minecraft",
    "broken": True}, never as None (see the safety rule above)."""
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
    for key in ("xms", "xmx"):
        v = raw.get(key)
        if isinstance(v, str) and _HEAP_RE.fullmatch(v):
            out[key] = v
    if out["runtime"] is None:
        out["broken"] = True
    return out
