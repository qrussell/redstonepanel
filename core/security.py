"""Security checks for each game server (1.33): settings that let the wrong people in or take over.

Each check reads only the server's own files (server.properties, ops.json or permissions.json,
Paper's and Spigot's proxy settings) and what the panel already knows about the machine (the
firewall's rules, this machine's address, Cloudflare names, join pages, the last Check from here
on Port forwarding). Nothing here changes a server unless an admin presses a Fix button.

How serious a finding is depends on who can reach the server ("exposure"):
  public   the internet can reach it: this machine has a public address, Check from here reached
           its game port, or Cloudflare has a name pointing at it
  shared   its join page gives its address out
  home     none of those: probably only the home network
The same setting is an error on a public server and a note on one at home.

An admin can accept a risk for one server ("we're friends on a LAN"). The acceptance remembers
the check's fingerprint (its level and the values it saw); when the setting or the exposure
changes, the check shows again. State: DATA_DIR/security.json (0600).

Windows and Linux: files are read as the game account (system.game_files()), the firewall goes
through core.platform, and nothing here calls a Unix-only os function.
"""
import json
import os
import re
import secrets
import threading
import time

from core import manager
from core.settings import DATA_DIR

STATE = os.path.join(DATA_DIR, "security.json")
REACHED_FOR = 30 * 86400            # a game port reached by Check from here counts as public this long
ATTENTION_TTL = 30                  # seconds the dashboard reuses the findings
NOTE_MAX = 200
LEVELS = ("ok", "info", "warn", "error")
WEAK_RCON = {"", "minecraft", "password", "pass", "admin", "rcon", "changeme", "123456", "12345678", "1234",
             "qwerty", "letmein", "secret", "server", "test", "root", "default"}
RCON_MIN = 12
# Log4Shell (CVE-2021-44228): Minecraft Java 1.7 to 1.18.0. 1.18.1 has the fixed library.
LOG4J_FLAGS = ("formatMsgNoLookups", "log4j.configurationFile", "log4j2.configurationFile")
LOG4J_FIX = {   # what Mojang told server owners to do, by version
    "1.17": "add -Dlog4j2.formatMsgNoLookups=true under Maintenance → Startup flags, or move to 1.18.1 or newer",
    "1.12": "add -Dlog4j.configurationFile=log4j2_112-116.xml with Mojang's file, or move to 1.18.1 or newer",
    "1.7": "add -Dlog4j.configurationFile=log4j2_17-111.xml with Mojang's file, or move to 1.18.1 or newer",
}
CHECK_IDS = ("whitelist", "online_mode", "rcon_password", "rcon_open", "management", "log4shell", "container",
             "ops", "update")
FIXES = ("whitelist_on", "whitelist_fill", "rcon_password", "rcon_close")

_lock = threading.RLock()
_cache = {"at": 0.0, "items": None, "key": None}


class SecurityError(ValueError):
    """A request that can't be done (message is safe to show)."""


# ---------------------------------------------------------------------------
# State: accepted risks and game ports Check from here reached
# ---------------------------------------------------------------------------
def _load():
    try:
        with open(STATE) as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    for k in ("accepted", "reached", "notified"):
        if not isinstance(data.get(k), dict):
            data[k] = {}
    return data


def _save(st):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = STATE + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, STATE)
    forget_cache()


def forget_cache():
    """Findings change (an accepted risk, a fix): the dashboard's Needs attention is made again."""
    with _lock:
        _cache.update(at=0.0, items=None)
    try:
        from core import host
        host._cache.pop("report", None)       # a dict pop is atomic; no lock (a report may be in the making)
    except Exception:
        pass


def note_check(result, now=None):
    """Remembers this machine's game ports that Check from here reached (portforward.check())."""
    now = int(now or time.time())
    reached = {}
    for r in (result or {}).get("results") or []:
        if r.get("member") == "local" and r.get("result") == "reached" and manager.SERVICE_NAME_RE.fullmatch(
                str(r.get("server") or "")):
            reached[r["server"]] = now
    if not reached:
        return
    with _lock:
        st = _load()
        st["reached"].update(reached)
        _save(st)


# ---------------------------------------------------------------------------
# Who can reach a server
# ---------------------------------------------------------------------------
def machine_public():
    """True when this machine's own address is a public one (a VPS, or a PC with no router)."""
    from core import portforward
    try:
        ip = portforward.primary_ip()
    except Exception:
        return False
    return bool(ip) and portforward.classify(ip) == "public"


def exposure(server, st=None, public=None, now=None):
    """(kind, why): "public", "shared" or "home", and the reason in words."""
    now = now or time.time()
    st = st if st is not None else _load()
    if public if public is not None else machine_public():
        return "public", "this machine has a public internet address"
    at = st["reached"].get(server)
    if isinstance(at, (int, float)) and now - at < REACHED_FOR:
        return "public", "Check from here on Port forwarding reached it from the internet"
    try:
        from core import cfnames
        cfg = cfnames.load()
        host = cfg["names"].get(server, "")
        if host and cfnames._name_live(cfg, host):
            return "public", f"Cloudflare has the name {host} for it"
    except Exception:
        pass
    try:
        from core import joinpage
        if joinpage.page(server).get("enabled"):
            return "shared", "its join page gives its address out"
    except Exception:
        pass
    return "home", "nothing shows it can be reached from the internet"


def _scaled(exp, public="error", shared="warn", home="info"):
    return {"public": public, "shared": shared}.get(exp, home)


# ---------------------------------------------------------------------------
# Reading the server
# ---------------------------------------------------------------------------
def _flag(props, key, default="false"):
    return str(props.get(key, default)).strip().lower() == "true"


def _read(path, limit=262144):
    try:
        from core.platform import system
        with system.game_files(), open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def behind_proxy(d):
    """The proxy a Java server expects in front of it (Velocity or BungeeCord), or None."""
    paper = _read(os.path.join(d, "config", "paper-global.yml"))
    m = re.search(r"(?ms)^\s*velocity:\s*\n((?:[ \t]+.*\n?)*)", paper)
    if m and re.search(r"(?m)^\s*enabled:\s*true\b", m.group(1)):
        return "Velocity"
    if re.search(r"(?m)^\s*bungeecord:\s*true\b", _read(os.path.join(d, "spigot.yml"))):
        return "BungeeCord"
    return None


def ops(d, java, server=None):
    """Names with operator rights: ops.json (Java) or operators in permissions.json (Bedrock)."""
    if java:
        rows = manager._load_json_list(os.path.join(d, "ops.json"))
        return sorted({str(e.get("name")) for e in rows if isinstance(e, dict) and e.get("name")}, key=str.lower)
    rows = [e for e in manager._load_json_list(os.path.join(d, "permissions.json"))
            if isinstance(e, dict) and e.get("permission") == "operator"]
    xuids = [str(e.get("xuid") or "") for e in rows]
    names = _bedrock_names(d, server, set(xuids)) if xuids else {}
    out = [names.get(x) or f"an op not seen joining yet (xuid {x})" for x in xuids]
    return sorted(out, key=str.lower)


def _bedrock_names(d, server, wanted):
    """{xuid: gamertag} for the wanted xuids: the access log, allowlist.json, then the server's
    own log ("Player connected: Name, xuid: N"). Bedrock's permissions.json holds only xuids."""
    names = {}
    if server:
        try:
            from core import playerlog
            names.update({str(v["id"]): v["name"] for v in playerlog.summary(server).values()
                          if v.get("id") and v.get("name")})
        except Exception:
            pass
    for e in manager._load_json_list(os.path.join(d, "allowlist.json")):
        if isinstance(e, dict) and e.get("xuid") and e.get("name"):
            names.setdefault(str(e["xuid"]), str(e["name"]))
    if server and wanted - set(names):
        try:
            for name, xuid in manager._players_from_logs(server, d, False).values():
                if xuid:
                    names.setdefault(str(xuid), name)
        except Exception:
            pass
    return names


def _version_tuple(text):
    m = re.search(r"\b1\.(\d+)(?:\.(\d+))?\b", str(text or ""))
    return (1, int(m.group(1)), int(m.group(2) or 0)) if m else None


def log4shell_fix(ver):
    """What to do for a Java server of this version, or None when it isn't affected."""
    if not ver or ver < (1, 7, 0) or ver >= (1, 18, 1):
        return None
    if ver >= (1, 17, 0):
        return LOG4J_FIX["1.17"]
    return LOG4J_FIX["1.12"] if ver >= (1, 12, 0) else LOG4J_FIX["1.7"]


def _firewall():
    from core import host
    try:
        return host.firewall()
    except Exception:
        return {"installed": False, "active": False, "rules": ""}


def _discord_mode(server):
    """The Whitelist by Discord choice for a server on this panel: "off", "anyone", "roles" or
    "approval". Only the cluster's master (or a panel on its own) keeps these rules."""
    try:
        from core import discordwl
        cfg = discordwl.load()
        if not cfg.get("enabled"):
            return "off"
        return discordwl._row(cfg, server).get("mode") or "off"
    except Exception:
        return "off"


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------
def _item(cid, level, title, text, fp, fix=None, fix_label=None, open_tab=None):
    return {"id": cid, "level": level, "title": title, "text": text, "fp": f"{level}|{fp}",
            "fix": fix, "fix_label": fix_label, "open": open_tab}


def checks(s, props=None, st=None, fw=None, public=None, now=None):
    """Every check for one server (a manager.list_servers() row): a list of items, "ok" ones too."""
    name, d = s["name"], s["directory"]
    java = s.get("edition") == "Java"
    props = props if props is not None else manager.read_properties(d)
    exp, why = exposure(name, st, public, now)
    fw = fw if fw is not None else _firewall()
    out = []
    where = {"public": "Anyone on the internet", "shared": "Anyone who gets its address from the join page",
             "home": "Anyone who can reach it"}[exp]
    op_names = ops(d, java, name)

    # Whitelist (Java) or allowlist (Bedrock)
    key = "white-list" if java else ("white-list" if "white-list" in props and "allow-list" not in props
                                     else "allow-list")
    noun = "whitelist" if java else "allowlist"
    on = _flag(props, key)
    mode = _discord_mode(name)
    if on:
        text = (f"Only players on the {noun} can join." +
                (" Whitelist by Discord keeps the list." if mode != "off" else ""))
        try:
            path = os.path.join(d, "whitelist.json" if java else "allowlist.json")
            rows = manager._load_json_list(path)
            listed = len([e for e in rows if isinstance(e, dict) and e.get("name")]) if os.path.exists(path) else None
        except Exception:                          # noqa: BLE001  (unreadable: say nothing rather than guess)
            listed = None
        if listed == 0:
            # on, but nobody is on it: nobody can join. Not a hole, so it's a warning (Whitelist by Discord
            # fills the list as people link, so there it's only a note)
            out.append(_item("whitelist", "info" if mode != "off" else "warn",
                             f"The {noun} is on but empty: nobody can join",
                             f"Every player is turned away, and the connection fails the way a closed port does "
                             f"(on Bedrock, with the spyglass icon). Add the players who may join under Whitelist & "
                             f"Access, or press the button to add the ops and the last week's players."
                             + (" Whitelist by Discord adds people as they link their names." if mode != "off" else ""),
                             f"{key}=true|empty", fix="whitelist_fill", fix_label="Add the ops and recent players",
                             open_tab="players"))
        else:
            out.append(_item("whitelist", "ok", "Gated by Discord" if mode != "off" else f"{noun.capitalize()} is on",
                             text, f"{key}=true"))
    elif mode != "off":
        out.append(_item("whitelist", "error", f"Whitelist by Discord is set, but the {noun} is off",
                         f"Whitelist by Discord fills the {noun} for this server, but {key} is false, so the list "
                         f"isn't used and anyone can join. Turn it on to let in only the players Discord allows.",
                         f"{key}=false|discord", fix="whitelist_on", fix_label=f"Turn the {noun} on"))
    else:
        level = _scaled(exp)
        out.append(_item("whitelist", level, f"The {noun} is off",
                         f"{where} can join ({why}). Turning the {noun} on first adds the ops and everyone who "
                         f"played in the last 7 days, so nobody you know is locked out.",
                         f"{key}=false|{exp}", fix="whitelist_on", fix_label=f"Turn the {noun} on"))

    # online-mode: Microsoft/Xbox account check
    if not _flag(props, "online-mode", "true"):
        proxy = behind_proxy(d) if java else None
        if proxy:
            out.append(_item("online_mode", "info", f"online-mode is off behind {proxy}",
                             f"That's right behind a {proxy} proxy, which checks accounts itself. Make sure only "
                             f"the proxy can reach port {s.get('port')}: if players can connect to it directly, "
                             f"they can join as anyone.", f"proxy={proxy}"))
        else:
            level = _scaled(exp, home="warn")
            who = (f" Ops here: {', '.join(op_names[:5])}{' and more' if len(op_names) > 5 else ''}."
                   if op_names else "")
            out.append(_item("online_mode", level, "online-mode is off",
                             f"Accounts aren't checked with {'Microsoft' if java else 'Xbox Live'}, so a player can "
                             f"join with any name, an op's name too.{who} " + (
                                 "Turning it on gives players new IDs, so anyone who played with offline IDs starts "
                                 "over: take a backup, then change it in Properties." if java
                                 else "Turn it on in Properties."),
                             f"online-mode=false|{exp}", open_tab="properties"))

    if java:
        # RCON: full control of the server over a plain-text protocol
        if _flag(props, "enable-rcon"):
            pw = str(props.get("rcon.password", ""))
            port = str(props.get("rcon.port", "25575")).strip()
            from core import host
            opened = bool(fw.get("active") and port.isdigit() and host.ufw_allows_spec(fw.get("rules", ""), port, "tcp"))
            no_fw = not fw.get("active") and exp == "public"
            if len(pw) < RCON_MIN or pw.lower() in WEAK_RCON:
                level = "error" if opened or no_fw else "warn"
                out.append(_item("rcon_password", level, "The RCON password is weak",
                                 "RCON gives full control of the server to whoever knows the password"
                                 + (" and its port is open to other machines." if opened or no_fw else ".")
                                 + f" Use a long random one: the panel makes one and restarts the server.",
                                 f"len={min(len(pw), RCON_MIN)}|{'open' if opened or no_fw else 'closed'}",
                                 fix="rcon_password", fix_label="New password"))
            else:
                out.append(_item("rcon_password", "ok", "RCON has a strong password", "", "strong"))
            if opened:
                out.append(_item("rcon_open", _scaled(exp, shared="error", home="warn"),
                                 f"The firewall lets other machines reach RCON ({port}/tcp)",
                                 "RCON sends its password unencrypted and nobody outside this machine needs it: the "
                                 "panel uses it on this machine only. Close the port in the firewall, and don't "
                                 "forward it on the router.", f"{port}|{exp}", fix="rcon_close", fix_label="Close it"))
            elif no_fw:
                out.append(_item("rcon_open", "error", f"No firewall in front of RCON ({port}/tcp)",
                                 f"This machine has a public address and no firewall is on, so anyone can try "
                                 f"RCON passwords. Turn the firewall on ({_fw_name()}); the panel opens the game ports "
                                 f"its servers need.", f"{port}|nofw"))

        # Java 1.21.9+: the management server (JSON-RPC over a WebSocket)
        if _flag(props, "management-server-enabled"):
            mhost = str(props.get("management-server-host", "localhost")).strip().lower()
            local = mhost in ("", "localhost", "127.0.0.1", "::1", "[::1]")
            tls = _flag(props, "management-server-tls-enabled", "true")
            if not local:
                level = "error" if not tls or exp == "public" else "warn"
                out.append(_item("management", level, "The management server listens beyond this machine",
                                 f"management-server-host is {mhost}, so other machines can try to control the "
                                 f"server" + ("" if tls else " over an unencrypted connection")
                                 + ". Set it to localhost unless a tool on another machine needs it.",
                                 f"{mhost}|{tls}|{exp}", open_tab="properties"))

        # Log4Shell
        ver = _version_tuple(s.get("minecraft") or s.get("version"))
        fix = log4shell_fix(ver)
        if fix:
            try:
                cmd = manager.launch(name)["exec"]
            except Exception:
                cmd = ""
            if not any(f in cmd for f in LOG4J_FLAGS):
                loader = str(s.get("loader") or "vanilla").lower()
                vanilla = loader in ("vanilla", "")
                level = _scaled(exp, shared="error", home="warn") if vanilla else "info"
                out.append(_item("log4shell", level, f"Minecraft {'.'.join(map(str, ver))} has the Log4Shell hole",
                                 "A chat message can run code on this machine (CVE-2021-44228). To fix it, " + fix
                                 + "." + ("" if vanilla else " Builds of this server type from after 10 December "
                                                              "2021 are fixed already."),
                                 f"{ver}|{exp}|{loader}", open_tab="maintenance"))

    # A container managed in place (1.43) that can control the machine: privileged, or with the
    # Docker or Podman socket mounted in. A mod or plugin that goes wrong in it is root here.
    risky = _container_risks(name)
    if risky:
        what = " and ".join(
            {"privileged": "runs privileged (--privileged)",
             "socket": "has the Docker or Podman socket (or the folder holding it) mounted in"}[r] for r in risky)
        out.append(_item("container", _scaled(exp, home="warn"), "Its container can take over this machine",
                         f"The container this server runs in {what}, so a mod, a plugin or a player who finds a hole "
                         "in the server gets full control of this machine, not only of the server. Minecraft needs "
                         "neither: remove privileged: true and the socket from the container's settings (its Compose "
                         "file), recreate it, and the panel attaches to the new one.",
                         f"{','.join(risky)}|{exp}", open_tab="maintenance"))

    if op_names:
        out.append(_item("ops", "info", f"{len(op_names)} player{'s have' if len(op_names) != 1 else ' has'} op",
                         ", ".join(op_names[:10]) + (f" and {len(op_names) - 10} more" if len(op_names) > 10 else "")
                         + ". Ops can run every command. Change who has it under Players.",
                         ",".join(n.lower() for n in op_names), open_tab="players"))

    if s.get("update"):
        label = s["update"].get("label") if isinstance(s["update"], dict) else ""
        out.append(_item("update", "info", "An update is available",
                         f"{label or 'A newer version'} is out. Updates also fix security holes.",
                         str(label), open_tab="maintenance"))
    return out


def _container_risks(name):
    """takeover.risks() for a container managed in place, [] for every other server or when the
    runtime can't be asked."""
    try:
        from core import takeover
        return takeover.risks(name) or []
    except Exception:                              # noqa: BLE001  (a check never breaks the card)
        return []


def _fw_name():
    from core.platform import system
    return system.hint("firewall-name")


# ---------------------------------------------------------------------------
# Accepted risks
# ---------------------------------------------------------------------------
def _apply_accepted(server, items, st):
    acc = st["accepted"].get(server) or {}
    for it in items:
        a = acc.get(it["id"])
        it["accepted"] = None
        if it["level"] in ("warn", "error", "info") and isinstance(a, dict) and a.get("fp") == it["fp"]:
            it["accepted"] = {"by": a.get("by"), "at": a.get("at"), "note": a.get("note") or ""}
    return items


def report(server, now=None):
    """The Security card of one server."""
    manager._check_server(server)
    s = next((x for x in manager.list_servers() if x["name"] == server), None)
    if not s:
        raise SecurityError(f"No Minecraft server called '{server}' on this panel.")
    st = _load()
    items = _apply_accepted(server, checks(s, st=st, now=now), st)
    exp, why = exposure(server, st, now=now)
    order = {lvl: i for i, lvl in enumerate(reversed(LEVELS))}
    items.sort(key=lambda it: (it["accepted"] is not None, order[it["level"]]))
    open_items = [it for it in items if it["level"] in ("warn", "error") and not it["accepted"]]
    return {"server": server, "exposure": exp, "exposure_why": why, "items": items,
            "level": max((it["level"] for it in open_items), key=LEVELS.index, default="ok")}


def accept(server, cid, note="", actor="?"):
    """Accepts one risk for one server, as it is now."""
    if cid not in CHECK_IDS:
        raise SecurityError("Unknown check.")
    note = " ".join(str(note or "").split())[:NOTE_MAX]
    rep = report(server)
    it = next((i for i in rep["items"] if i["id"] == cid and i["level"] != "ok"), None)
    if not it:
        raise SecurityError("That check has nothing to accept now.")
    with _lock:
        st = _load()
        st["accepted"].setdefault(server, {})[cid] = {"fp": it["fp"], "by": actor, "at": int(time.time()), "note": note}
        _save(st)
    manager.write_log(f"[SECURITY] {actor} accepted the risk '{it['title']}' on {server}"
                      + (f": {note}" if note else "."))
    return report(server)


def unaccept(server, cid, actor="?"):
    manager._check_server(server)
    with _lock:
        st = _load()
        acc = st["accepted"].get(server) or {}
        if acc.pop(cid, None) is None:
            raise SecurityError("That risk wasn't accepted.")
        if not acc:
            st["accepted"].pop(server, None)
        _save(st)
    manager.write_log(f"[SECURITY] {actor} took back the accepted risk '{cid}' on {server}.")
    return report(server)


def forget(server):
    """A server was removed: its accepted risks go too."""
    with _lock:
        st = _load()
        if st["accepted"].pop(server, None) is not None or st["reached"].pop(server, None) is not None \
                or st["notified"].pop(server, None) is not None:
            _save(st)


# ---------------------------------------------------------------------------
# Fixes
# ---------------------------------------------------------------------------
def fix(server, what, actor="?"):
    if what not in FIXES:
        raise SecurityError("Unknown fix.")
    manager._check_server(server)
    if what == "whitelist_on":
        msg = whitelist_on(server, actor)
    elif what == "whitelist_fill":
        from core import whitelist
        msg = whitelist.fill(server, why=actor)["message"]
    elif what == "rcon_password":
        msg = new_rcon_password(server, actor)
    else:
        msg = close_rcon(server, actor)
    forget_cache()
    return dict(report(server), message=msg)


def whitelist_on(server, actor="?", days=7, now=None):
    """Turn the whitelist on: whitelist.turn_on() (1.32.1) adds the ops and the players who joined in
    the last `days` days first, then turns the list on."""
    from core import whitelist
    r = whitelist.turn_on(server, days=days, now=now, why=actor)
    if not r.get("already"):
        manager.write_log(f"[SECURITY] {actor} turned the whitelist on for {server} from the Security card.")
    return r["message"]


def new_rcon_password(server, actor="?"):
    """A long random RCON password; a running server restarts so it and the panel use the new one."""
    from core import backups
    if not manager._is_java(server):
        raise SecurityError("Bedrock servers don't have RCON.")
    d = manager.get_server_dir(server)
    manager.write_properties(d, {"rcon.password": secrets.token_urlsafe(24)})
    manager.write_log(f"[SECURITY] {actor} set a new RCON password for {server}.")
    if backups._is_active(server):
        manager.control_server(server, "restart")
        return "New RCON password set. The server is restarting to use it."
    return "New RCON password set. The server uses it when it next starts."


def close_rcon(server, actor="?"):
    from core import host
    from core.platform import firewall
    if not manager._is_java(server):
        raise SecurityError("Bedrock servers don't have RCON.")
    props = manager.read_properties(manager.get_server_dir(server))
    port = str(props.get("rcon.port", "25575")).strip()
    if not port.isdigit():
        raise SecurityError("rcon.port isn't a number.")
    used = {str(p) for s in manager.list_servers() for p, q in s.get("firewall_rules") or [] if q == "tcp"}
    if port in used:
        raise SecurityError(f"Another server's game port is {port}/tcp, so the firewall rule stays. "
                            f"Give this server another rcon.port in Properties.")
    firewall.remove(port, "tcp")
    host._cache.pop("ufw", None)
    manager.write_log(f"[SECURITY] {actor} closed RCON's port {port}/tcp in the firewall for {server}.")
    fw = _firewall()
    if fw.get("active") and host.ufw_allows_spec(fw.get("rules", ""), port, "tcp"):
        raise SecurityError(f"The firewall still allows {port}/tcp: another rule opens it. Close it with: "
                            + _hint_close(port))
    return f"Closed {port}/tcp in the firewall. If the router forwards it, remove that forward too."


def _hint_close(port):
    from core.platform import system
    return system.hint("close-ports", f"{port}/tcp")


# ---------------------------------------------------------------------------
# Needs attention and the webhook
# ---------------------------------------------------------------------------
def attention(servers=None, now=None):
    """[(level, text, server)] for warn and error findings nobody accepted, on this panel's servers."""
    servers = servers if servers is not None else manager.list_servers()
    key = tuple(sorted(s["name"] for s in servers))
    with _lock:
        if _cache["items"] is not None and _cache.get("key") == key and time.time() - _cache["at"] < ATTENTION_TTL:
            return list(_cache["items"])
    st = _load()
    fw = _firewall()
    public = machine_public()
    out = []
    for s in servers:
        try:
            items = _apply_accepted(s["name"], checks(s, st=st, fw=fw, public=public, now=now), st)
        except Exception:
            continue
        for it in items:
            if it["level"] in ("warn", "error") and not it["accepted"]:
                out.append((it["level"], f"{s['name']}: {it['title']}.", s["name"]))
    with _lock:
        _cache.update(at=time.time(), items=list(out), key=key)
    return out


def sweep():
    """Every 2 minutes (from manager.sync_firewall): a security_risk webhook for each error that is new."""
    try:
        found = attention()
    except Exception as e:
        manager.write_log(f"[SECURITY] Checking the servers failed: {e}")
        return []
    now = {f"{server}|{text}": (server, text) for level, text, server in found if level == "error"}
    with _lock:
        st = _load()
        sent = {k for keys in st["notified"].values() for k in (keys if isinstance(keys, list) else [])}
        new = [now[k] for k in now if k not in sent]
        by_server = {}
        for k, (server, _) in now.items():
            by_server.setdefault(server, []).append(k)
        if by_server != {k: sorted(v) for k, v in st["notified"].items()}:
            st["notified"] = {k: sorted(v) for k, v in by_server.items()}
            _save(st)
    if new:
        from core import notify
        for server, text in new:
            try:
                notify.send("security_risk", server, f"Security risk: {text}")
            except Exception:
                pass
    return new
