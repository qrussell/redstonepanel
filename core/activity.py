"""Activity (1.39.x): who changed what, searchable.

panel.log is a plain text log without times or accounts. This keeps a second, structured record of
every request that changes something (a POST, PUT, PATCH or DELETE to /api/ by someone signed in):
when, who, which server, what, and whether it worked. One JSON line each in activity.jsonl; the file
is rotated at 2 MB and one older file is kept. Nothing from the request body is stored, so
passwords, tokens and chat text never reach this file.
"""
import json
import os
import re
import threading
import time

from core.platform import paths

FILE = os.path.join(paths.DATA_DIR, "activity.jsonl")
MAX_BYTES = 2 * 1024 * 1024
_lock = threading.Lock()

# Requests that change nothing worth listing (typing in chat, heartbeats, signing in is listed)
SKIP = ("/api/auth/me", "/api/logs", "/api/servers/{server_name}/chat/read")

_FRIENDLY = {
    "power": "power", "backups": "backup", "backup": "backup", "restore": "restore", "properties": "settings",
    "settings": "panel settings", "users": "users", "whitelist": "whitelist", "files": "files",
    "console": "console", "chat": "chat", "mods": "mods", "login": "sign-in", "logout": "sign-out",
}


def label(template, method):
    """A short readable name for a route: '/api/servers/{server_name}/backups/run' -> 'servers › backups › run'."""
    parts = [p for p in template.split("/") if p and p != "api" and not p.startswith("{")]
    verb = {"POST": "", "PUT": "set ", "PATCH": "change ", "DELETE": "delete "}.get(method, "")
    return verb + " › ".join(parts) if parts else template


def record(user, method, template, server, status, ip=None, now=None):
    """Adds one line. Never raises: a full disk must not stop the action it describes."""
    if template in SKIP:
        return
    line = {"t": int(now or time.time()), "user": (user or {}).get("username") or "?",
            "via": (user or {}).get("source") or "", "ip": ip or "", "server": server or "",
            "what": label(template, method), "route": f"{method} {template}", "status": int(status)}
    try:
        with _lock:
            os.makedirs(os.path.dirname(FILE), exist_ok=True)
            try:
                if os.path.getsize(FILE) > MAX_BYTES:
                    os.replace(FILE, FILE + ".1")
            except OSError:
                pass
            with open(FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(line, separators=(",", ":")) + "\n")
            try:
                os.chmod(FILE, 0o600)
            except OSError:
                pass
    except Exception:
        pass


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            for raw in f:
                try:
                    yield json.loads(raw)
                except ValueError:
                    continue
    except OSError:
        return


def entries(user=None, server=None, text=None, failed=False, before=None, limit=100):
    """Newest first. user/server are exact names, text is a case-insensitive word in the line,
    before is a time (the oldest one already shown), failed keeps only refused or failed ones."""
    limit = max(1, min(int(limit or 100), 500))
    rows = list(_read(FILE + ".1")) + list(_read(FILE))
    out = []
    needle = (text or "").lower()
    for e in reversed(rows):
        if before and e.get("t", 0) >= before:
            continue
        if user and e.get("user") != user:
            continue
        if server and e.get("server") != server:
            continue
        if failed and e.get("status", 0) < 400:
            continue
        if needle and needle not in " ".join(str(e.get(k, "")) for k in ("user", "server", "what", "route", "ip")).lower():
            continue
        out.append(e)
        if len(out) >= limit:
            break
    return out


def names():
    """Who and which servers appear, for the filter lists."""
    users, servers = set(), set()
    for e in list(_read(FILE + ".1")) + list(_read(FILE)):
        users.add(e.get("user", ""))
        if e.get("server"):
            servers.add(e["server"])
    return {"users": sorted(u for u in users if u), "servers": sorted(servers)}
