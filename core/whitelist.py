"""Whitelist (Java whitelist.json) and allowlist (Bedrock allowlist.json) of a game server.

A running server is changed through its console, so the change applies at once and the server
writes the file itself: Java over RCON ("whitelist add NAME"), Bedrock through screen
("allowlist add NAME"). Otherwise the panel edits the file, which the server reads when it next
starts. Java entries need the player's UUID; it comes from the player log, usercache.json, the
offline-mode formula, or Mojang's API, in that order.
"""
import hashlib
import json
import os
import re
import uuid

from core import backups, manager, playerlog, rcon
from core.platform import system

os = system.fs()          # Python's os; on Windows, the same calls made safe without dir_fd (core/platform)

JAVA_NAME = re.compile(r"^[A-Za-z0-9_]{3,16}$")
GAMERTAG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ]{0,14}[A-Za-z0-9]?(#\d{1,4})?$")


class WhitelistError(ValueError):
    """A change that can't be made; the message is safe to show."""


def _paths(server):
    d = manager.get_server_dir(server)
    java = manager._is_java(server)
    return d, java, os.path.join(d, "whitelist.json" if java else "allowlist.json")


def _prop_key(props, java):
    if java:
        return "white-list"
    return "white-list" if "white-list" in props and "allow-list" not in props else "allow-list"


def info(server):
    d, java, path = _paths(server)
    props = manager.read_properties(d)
    key = _prop_key(props, java)
    entries = [e for e in manager._load_json_list(path) if isinstance(e, dict) and e.get("name")]
    seen = playerlog.summary(server)
    players = []
    for e in entries:
        s = seen.get(str(e["name"]).lower(), {})
        players.append({"name": e["name"], "id": e.get("uuid") or e.get("xuid") or None,
                        "last_join": s.get("last_join")})
    players.sort(key=lambda p: p["name"].lower())
    return {
        "enabled": str(props.get(key, "false")).strip().lower() == "true",
        "setting": key,
        "file": os.path.basename(path),
        "edition": "java" if java else "bedrock",
        "running": backups._is_active(server),
        "live": _console(server, d, java) is not None,
        "players": players,
    }


def _console(server, d, java):
    """A function that runs one console command, or None if this server can't take one now."""
    if not backups._is_active(server):
        return None
    if java:
        send = backups._java_rcon(d)
        return (lambda cmd: send(cmd)) if send else None
    return (lambda cmd: "" if backups._screen(server, cmd) else None)


def _check_name(name, java):
    name = str(name or "").strip()
    if not (JAVA_NAME if java else GAMERTAG).match(name):
        raise WhitelistError(f"'{name}' isn't a valid {'Java player name' if java else 'gamertag'}.")
    return name


def offline_uuid(name):
    """The UUID an offline-mode Java server gives a player."""
    h = bytearray(hashlib.md5(f"OfflinePlayer:{name}".encode()).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))


def _java_uuid(server, d, name):
    n = name.lower()
    seen = playerlog.summary(server).get(n, {})
    if seen.get("id"):
        return seen["id"]
    for e in manager._load_json_list(os.path.join(d, "usercache.json")):
        if isinstance(e, dict) and str(e.get("name", "")).lower() == n and e.get("uuid"):
            return e["uuid"]
    if str(manager.read_properties(d).get("online-mode", "true")).strip().lower() == "false":
        return offline_uuid(name)
    return manager.get_java_uuid(name)


def _write(path, entries, d):
    # As the game account: the file is the game's (a link there can't reach anything else)
    with system.game_files(), open(path, "w") as f:
        json.dump(entries, f, indent=2)


def add(server, name):
    d, java, path = _paths(server)
    name = _check_name(name, java)
    entries = manager._load_json_list(path)
    if any(isinstance(e, dict) and str(e.get("name", "")).lower() == name.lower() for e in entries):
        return {"message": f"{name} is already on the {'whitelist' if java else 'allowlist'}.", "restart": False}
    console = _console(server, d, java)
    if console:
        try:
            out = console(f"whitelist add {name}" if java else f'allowlist add "{name}"')
        except rcon.RconError as e:
            out = None
            manager.write_log(f"[PLAYERS] RCON whitelist add failed on {server}: {e}")
        if out is not None:
            if java and out and "does not exist" in out.lower():
                raise WhitelistError(f"Minecraft doesn't know a player called {name}.")
            manager.write_log(f"[PLAYERS] Added {name} to {server}'s {'whitelist' if java else 'allowlist'}.")
            return {"message": f"Added {name}. It applies now.", "restart": False}
    if java:
        pid = _java_uuid(server, d, name)
        if not pid:
            raise WhitelistError(f"Couldn't find the UUID for {name}. Check the spelling, or start the "
                                 f"server and try again.")
        entries.append({"uuid": pid, "name": name})
    else:
        e = {"ignoresPlayerLimit": False, "name": name}
        xuid = playerlog.summary(server).get(name.lower(), {}).get("id")
        if xuid:
            e["xuid"] = xuid
        entries.append(e)
    _write(path, entries, d)
    manager.write_log(f"[PLAYERS] Added {name} to {server}'s {os.path.basename(path)}.")
    running = backups._is_active(server)
    return {"message": f"Added {name}." + (" Restart the server for it to apply." if running else ""),
            "restart": running}


def remove(server, name):
    d, java, path = _paths(server)
    name = str(name or "").strip()
    entries = manager._load_json_list(path)
    keep = [e for e in entries if not (isinstance(e, dict) and str(e.get("name", "")).lower() == name.lower())]
    if len(keep) == len(entries):
        raise WhitelistError(f"{name} isn't on the {'whitelist' if java else 'allowlist'}.")
    name = next(str(e["name"]) for e in entries if e not in keep)
    console = _console(server, d, java)
    if console:
        try:
            out = console(f"whitelist remove {name}" if java else f'allowlist remove "{name}"')
        except rcon.RconError as e:
            out = None
            manager.write_log(f"[PLAYERS] RCON whitelist remove failed on {server}: {e}")
        if out is not None:
            manager.write_log(f"[PLAYERS] Removed {name} from {server}'s {'whitelist' if java else 'allowlist'}.")
            return {"message": f"Removed {name}. It applies now; a player already online stays until they leave.",
                    "restart": False}
    _write(path, keep, d)
    manager.write_log(f"[PLAYERS] Removed {name} from {server}'s {os.path.basename(path)}.")
    running = backups._is_active(server)
    return {"message": f"Removed {name}." + (" Restart the server for it to apply." if running else ""),
            "restart": running}


def ops(server):
    """Names with operator rights: ops.json (Java), or operators in permissions.json (Bedrock),
    named from the player log (an operator never seen there can't be named)."""
    d, java, _ = _paths(server)
    if java:
        rows = manager._load_json_list(os.path.join(d, "ops.json"))
        return sorted({str(e["name"]) for e in rows if isinstance(e, dict) and e.get("name")}, key=str.lower)
    names = {str(v.get("id")): v.get("name") for v in playerlog.summary(server).values() if v.get("id")}
    rows = manager._load_json_list(os.path.join(d, "permissions.json"))
    return sorted({names[str(e.get("xuid"))] for e in rows if isinstance(e, dict) and e.get("permission") == "operator"
                   and names.get(str(e.get("xuid")))}, key=str.lower)


def _add_known(server, days, now=None):
    """Puts the ops and everyone who joined in the last `days` days on the list. (added, failed)."""
    import time
    now = now or time.time()
    names = {n.lower(): n for n in ops(server)}
    for p in playerlog.summary(server).values():
        if p.get("name") and p.get("last_join") and now - p["last_join"] < days * 86400:
            names.setdefault(p["name"].lower(), p["name"])
    added, failed = [], []
    for n in sorted(names.values(), key=str.lower):
        try:
            if "already" not in add(server, n)["message"]:
                added.append(n)
        except WhitelistError as e:
            failed.append(f"{n} ({e})")
    return added, failed


def fill(server, days=7, now=None, why="the panel"):
    """1.34.3: for a list that is on but empty (nobody can join): adds the ops and everyone who played
    in the last `days` days. Returns {added, failed, restart, message}."""
    added, failed = _add_known(server, days, now)
    noun = "whitelist" if manager._is_java(server) else "allowlist"
    restart = bool(added) and backups._is_active(server) and _console(server, *_paths(server)[:2]) is None
    manager.write_log(f"[PLAYERS] {why} filled the {noun} of {server}"
                      + (f" with {', '.join(added)}" if added else ", but found nobody to add") + ".")
    if added:
        msg = f"Added {', '.join(added)} to the {noun}."
    else:
        msg = (f"Nobody has joined in the last {days} days and no one is an operator, so there was no one to add. "
               f"Type your player name under Whitelist & Access.")
    if failed:
        msg += f" Not added: {'; '.join(failed)}."
    if restart:
        msg += " Restart the server for it to apply."
    return {"added": added, "failed": failed, "restart": restart, "message": msg}


def turn_on(server, days=7, now=None, why="the panel"):
    """1.32.1: turns the whitelist (Bedrock: allowlist) on without locking out people you know: the
    ops and everyone who played in the last `days` days go on it first. A running server is told
    at once when its console can be reached. Returns {on, already, added, failed, restart, message}."""
    import time
    d, java, _ = _paths(server)
    props = manager.read_properties(d)
    key = _prop_key(props, java)
    noun = "whitelist" if java else "allowlist"
    if str(props.get(key, "false")).strip().lower() == "true":
        return {"on": True, "already": True, "added": [], "failed": [], "restart": False,
                "message": f"The {noun} is already on."}
    added, failed = _add_known(server, days, now)
    applied = False
    live = _console(server, d, java)
    if live:
        try:
            applied = live("whitelist on" if java else "allowlist on") is not None
        except Exception:           # noqa: BLE001  (RCON or screen trouble: the file still changes)
            applied = False
    manager.write_properties(d, {key: "true"})
    restart = backups._is_active(server) and not applied
    manager.write_log(f"[PLAYERS] {why} turned the {noun} on for {server}"
                      + (f", adding {', '.join(added)}" if added else "") + ".")
    msg = f"The {noun} is on" + (f", with {', '.join(added)} added" if added else "") + "."
    if failed:
        msg += f" Not added: {'; '.join(failed)}."
    if restart:
        msg += " Restart the server for it to apply."
    return {"on": True, "already": False, "added": added, "failed": failed, "restart": restart, "message": msg}
