"""Minecraft chat in Discord (1.34): the panel's bot carries a server's chat to a Discord channel,
and when the admin allows it, messages from that channel back into the game.

Per server (with an "Every server" row the others follow), off until the admin turns it on:

    mode      off | out (Minecraft to Discord) | both (both ways)
    channel   "" = the server's own channel (the server list's, else one the panel makes), or an existing id
    separate  chat in a channel of its own (#minecraft-java-chat), the server's channel stays read only
    joins     joins and leaves go to Discord too
    power     "Server started" / "Server stopped" go to Discord too
    linked    both ways only: only people who linked a Minecraft name (Whitelist by Discord) may talk

Nothing is installed on the game server; this reads what Live Chat already reads:

    Java      logs/latest.log (vanilla, Paper, Fabric, Forge): <Name> text, joins, leaves
    Bedrock   server.log with the Chat Relay pack (vanilla BDS never prints chat)

and sends with what Live Chat already sends with: RCON `tellraw` for Java, the console
(core.platform: screen on Linux, the runner's pipe on Windows) for Bedrock. The text always goes
inside JSON built by json.dumps, so nothing a Discord member types can become a command. A
server whose RCON isn't set up is never restarted to set it up from here (Live Chat does that).

A channel the panel makes sits in the server list's category (core/discordaccess.category_of) and
is visible to the roles that open the server under Discord access, else to everyone in the Discord
server; those readers may post in it only when the server's chat goes both ways.

On a cluster the master's bot does it all: it reads a node's lines through /api/cluster/chat-feed
with a cursor, and sends through /api/cluster/chat-relay (the node's token only).

Limits: one message per channel every SEND_EVERY seconds, waiting lines joined (and cut short with
"...and N more lines" past MAX_WAITING); from Discord one message per person every
USER_EVERY seconds and CHANNEL_MAX per channel in CHANNEL_WINDOW seconds. Messages from bots and
webhooks (the panel's own included) are never carried back, so two bridges can't loop.

Settings and state in DATA_DIR/discord-chat.json (0600). Chat itself is never stored or logged.
"""
import json
import os
import re
import threading
import time
import urllib.parse

from core.settings import DATA_DIR

CHAT_FILE = os.path.join(DATA_DIR, "discord-chat.json")
ALL = "*"
MODES = ("off", "out", "both")
POLL = 2                            # seconds between reads of the bridged servers' logs
SYNC_EVERY = 300                    # seconds between checks that the chat channels are still right
SEND_EVERY = 1.5                    # seconds between messages in one channel (Discord allows ~5 per 5 s)
MAX_WAITING = 40                    # lines waiting for one channel before the rest are counted, not sent
MAX_CONTENT = 1900
READ_MAX = 256 * 1024               # bytes read from a log in one go; more than that is skipped
USER_EVERY = 2                      # seconds between one person's messages into the game
CHANNEL_MAX, CHANNEL_WINDOW = 20, 10
GAME_TEXT_MAX = 256
NAME_MAX = 32
SUPPRESS_EMBEDS = 4
VIEW, SEND, EMBED, HISTORY, REACT = 1024, 2048, 16384, 65536, 64
THREADS = (1 << 35) | (1 << 36) | (1 << 38)
CHAT_PERMISSIONS = 16 + VIEW + SEND + EMBED + HISTORY + REACT        # Manage Channels and what chat needs
CHANNEL_TEXT = 0
ID_RE = re.compile(r"^[0-9]{15,22}$")
CURSOR_RE = re.compile(r"^[0-9]{1,24}:[0-9]{1,15}$")
ANSI_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
COLOUR_RE = re.compile(r"§.?")
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f  ]")
MD_RE = re.compile(r"([\\*_`~|>#\[\]()<@:-])")

_lock = threading.RLock()
_wake = threading.Event()
_tails = {}                         # server key -> cursor ("ino:offset") of its log
_queues = {}                        # channel id -> {"lines": [...], "dropped": n, "last": time}
_said = {}                          # Discord user id -> time of their last message into the game
_channel_times = {}                 # channel id -> [times] of messages into the game
_warned = {}                        # server key -> the last problem logged for it (logged once)


class ChatBridgeError(ValueError):
    """A change or a message that can't be done; the message is safe to show."""


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
def _row_defaults():
    return {"mode": "off", "channel": "", "joins": True, "power": True, "linked": False, "separate": False}


def _defaults():
    return {"servers": {ALL: _row_defaults()},   # key or "*" -> row; a key without a row follows "*"
            "made": {},                          # server key -> {"id", "perm", "name"}: channels the panel made
            "categories": {},                    # category name -> id, when no server list made one
            "warning": None, "updated": None, "updated_by": None}


def _clean_row(row, partial=False):
    out = {} if partial else _row_defaults()
    if not isinstance(row, dict):
        return out
    if row.get("mode") in MODES:
        out["mode"] = row["mode"]
    ch = str(row.get("channel") or "").strip()
    if "channel" in row:
        out["channel"] = ch if ID_RE.match(ch) else ""
    for k in ("joins", "power", "linked", "separate"):
        if k in row:
            out[k] = bool(row[k])
    return out


def load():
    out = _defaults()
    try:
        with open(CHAT_FILE) as f:
            data = json.load(f)
        if isinstance(data, dict):
            out.update({k: data[k] for k in out if k in data})
    except (OSError, ValueError):
        pass
    servers = out["servers"] if isinstance(out["servers"], dict) else {}
    out["servers"] = {k: _clean_row(v) for k, v in servers.items() if isinstance(k, str)}
    out["servers"].setdefault(ALL, _row_defaults())
    out["categories"] = out["categories"] if isinstance(out["categories"], dict) else {}
    out["made"] = {k: v for k, v in out["made"].items() if isinstance(v, dict) and ID_RE.match(str(v.get("id") or ""))} \
        if isinstance(out["made"], dict) else {}
    return out


def _save(cfg):
    os.makedirs(os.path.dirname(CHAT_FILE), exist_ok=True)
    tmp = CHAT_FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(cfg, f, indent=1)
    os.replace(tmp, CHAT_FILE)


def _log(msg):
    try:
        from core import manager
        manager.write_log(msg)
    except Exception:
        pass


def row(key, cfg=None):
    """The settings that apply to this server: its own row, else Every server's."""
    cfg = cfg or load()
    return dict(cfg["servers"].get(key) or cfg["servers"][ALL])


def bridged(cfg=None, servers=None):
    """{server key: (server, row)} for every server whose chat goes to Discord."""
    cfg = cfg or load()
    out = {}
    for s in servers if servers is not None else _servers():
        r = row(s["key"], cfg)
        if r["mode"] != "off":
            out[s["key"]] = (s, r)
    return out


def mode_in(key, cfg=None):
    """How this server's chat uses the server list's channel for it: off, out or both. "off" when
    the admin picked a channel of their own for it or asked for a separate chat channel."""
    r = row(key, cfg)
    return "off" if r["channel"] or r["separate"] else r["mode"]


def any_both(cfg=None):
    """True when some server's chat goes both ways (the bot then asks for messages)."""
    return any(r["mode"] == "both" for _, r in bridged(cfg).values())


def save_settings(new, actor="?"):
    """new: {"servers": {key or "*": row or None (None = follow Every server)}}."""
    from core.grants import KEY_RE
    with _lock:
        cfg = load()
        rows = new.get("servers")
        if rows is not None:
            if not isinstance(rows, dict) or len(rows) > 1000:
                raise ChatBridgeError("Send the servers as a table.")
            for k, r in rows.items():
                if k != ALL and not KEY_RE.match(str(k)):
                    raise ChatBridgeError(f"Not a server: {str(k)[:60]}")
                if r is None:
                    if k != ALL:
                        cfg["servers"].pop(k, None)
                    continue
                if not isinstance(r, dict) or ("mode" in r and r["mode"] not in MODES):
                    raise ChatBridgeError("Choose Off, Minecraft to Discord or Both ways.")
                if "channel" in r and str(r["channel"] or "").strip() and not ID_RE.match(str(r["channel"]).strip()):
                    raise ChatBridgeError("Choose the channel from the list.")
                base = cfg["servers"].get(k) or (cfg["servers"][ALL] if k != ALL else _row_defaults())
                cfg["servers"][k] = {**base, **_clean_row(r, partial=True)}
        cfg["warning"] = None
        cfg["updated"], cfg["updated_by"] = int(time.time()), actor
        _save(cfg)
    _log(f"[DISCORD] {actor} saved Minecraft chat in Discord ({describe(cfg)}).")
    changed()
    try:
        from core import discordbot
        discordbot.intents_changed()
    except Exception:
        pass
    return public()


def describe(cfg=None):
    cfg = cfg or load()
    every = cfg["servers"][ALL]["mode"]
    own = {k: r["mode"] for k, r in cfg["servers"].items() if k != ALL}
    parts = [f"every server {_MODE_TEXT[every]}"]
    for mode in ("out", "both", "off"):
        keys = sorted(k for k, m in own.items() if m == mode)
        if keys:
            parts.append(f"{_MODE_TEXT[mode]}: {', '.join(keys[:10])}" + (" and more" if len(keys) > 10 else ""))
    return "; ".join(parts)


_MODE_TEXT = {"off": "off", "out": "Minecraft to Discord", "both": "both ways"}


def forget_server(key):
    with _lock:
        cfg = load()
        hit = cfg["servers"].pop(key, None) is not None
        hit = cfg["made"].pop(key, None) is not None or hit
        if hit:
            _save(cfg)
    _tails.pop(key, None)


def rename_server(old_key, new_key):
    if old_key == new_key:
        return
    with _lock:
        cfg = load()
        hit = False
        for part in ("servers", "made"):
            if old_key in cfg[part]:
                cfg[part][new_key] = cfg[part].pop(old_key)
                hit = True
        if hit:
            _save(cfg)
    _tails.pop(old_key, None)


def changed():
    """Settings or Discord access changed: check the channels soon. The server list's channels
    carry chat too, so their permissions are checked as well."""
    _wake.set()
    from core import discordlist
    discordlist.changed()


# ---------------------------------------------------------------------------
# Reading a server's log: new lines since a cursor
# ---------------------------------------------------------------------------
def log_path(d, java):
    return os.path.join(d, "logs", "latest.log") if java else os.path.join(d, "server.log")


def read_since(path, cursor, as_game=True):
    """(lines, new cursor) of what was written to `path` after `cursor` ("ino:offset"). An empty
    cursor starts at the end (nothing old is sent). A new file (Java renames latest.log at each
    start) or a shorter one starts from its beginning. Read as the game account (as_game), else as
    the panel (its own files)."""
    import contextlib
    from core.platform import system
    try:
        with system.game_files() if as_game else contextlib.nullcontext():
            with open(path, "rb") as f:
                st = os.fstat(f.fileno())
                ino, size = int(st.st_ino or 0), st.st_size
                if not cursor or not CURSOR_RE.match(cursor):
                    return [], f"{ino}:{size}"
                old_ino, old_off = (int(x) for x in cursor.split(":"))
                off = old_off if old_ino == ino and old_off <= size else 0
                if size - off > READ_MAX:
                    off = size - READ_MAX                  # a flood: skip to the newest part
                f.seek(off)
                raw = f.read(size - off)
    except OSError:
        return [], cursor or "0:0"                         # no log yet: read it from its start once it's there
    end = max(raw.rfind(b"\n"), raw.rfind(b"\r"))      # screen's log may end its lines with a lone CR
    if end < 0:
        return [], f"{ino}:{off}"                          # half a line: wait for the rest
    text = raw[:end].decode("utf-8", "replace")
    return [ln for ln in text.replace("\r", "\n").split("\n") if ln.strip()], f"{ino}:{off + end + 1}"


_JAVA_PREFIX = re.compile(r"^\[(\d{2}:\d{2}:\d{2})(?:\s+\w+)?\]:?\s*(?:\[[^\]]*\]:?\s*)?(?:\([^)]*\)\s*)?(.*)$")
_BEDROCK_PREFIX = re.compile(r"^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})(?::\d+)?\s+\w+\]\s*(.*)$")
_CHAT = re.compile(r"^(?:\[Not Secure\]\s*)?<([^<>]{1,40})>\s(.*)$")
_PACK = re.compile(r"\[Scripting\]\s*RSCHAT\|([^|]{1,40})\|(.*)$")
_J_JOIN = re.compile(r"^([A-Za-z0-9_]{1,16})(?:\[[^\]]*\])? joined the game")
_J_LEAVE = re.compile(r"^([A-Za-z0-9_]{1,16}) left the game")
_B_JOIN = re.compile(r"Player connected:\s*(.+?),\s*xuid:")
_B_LEAVE = re.compile(r"Player disconnected:\s*(.+?),\s*xuid:")
_J_STARTED = re.compile(r"^Done \(\d+[.,]\d+s\)!")
_J_STOPPING = re.compile(r"^Stopping server$")
_B_STARTED = re.compile(r"^Server started\.?$")
_B_STOPPING = re.compile(r"^Server stop requested\.?$")


def parse(line, java):
    """One console line -> {"ev": "chat"|"join"|"leave"|"started"|"stopped", "name", "text"} or None."""
    line = ANSI_RE.sub("", line).strip()
    if not java:
        m = _PACK.search(line)
        if m:
            return {"ev": "chat", "name": m.group(1).strip(), "text": m.group(2)}
    m = (_JAVA_PREFIX if java else _BEDROCK_PREFIX).match(line)
    msg = m.group(2).strip() if m else line
    if java:
        m = _CHAT.match(msg)
        if m:
            return {"ev": "chat", "name": m.group(1).strip(), "text": m.group(2)}
        m = _J_JOIN.match(msg)
        if m:
            return {"ev": "join", "name": m.group(1)}
        m = _J_LEAVE.match(msg)
        if m:
            return {"ev": "leave", "name": m.group(1)}
        if _J_STARTED.match(msg):
            return {"ev": "started"}
        if _J_STOPPING.match(msg):
            return {"ev": "stopped"}
        return None
    m = _B_JOIN.search(msg)
    if m:
        return {"ev": "join", "name": m.group(1).strip()}
    m = _B_LEAVE.search(msg)
    if m:
        return {"ev": "leave", "name": m.group(1).strip()}
    if _B_STARTED.match(msg):
        return {"ev": "started"}
    if _B_STOPPING.match(msg):
        return {"ev": "stopped"}
    return None


_local_cache = {"at": 0, "servers": {}}


def _local(server):
    """(folder, java) of a server on this panel; raises when there's no such server."""
    from core import manager
    now = time.time()
    if now - _local_cache["at"] > 30 or server not in _local_cache["servers"]:
        _local_cache.update(at=now, servers={s["name"]: s.get("edition") != "Bedrock"
                                             for s in manager.list_servers() if s.get("name")})
    if server not in _local_cache["servers"]:
        raise ChatBridgeError("No such server.")
    return manager.get_server_dir(server), _local_cache["servers"][server]


def feed(server, cursor):
    """A node's answer to its master: {"cursor", "events"} of this panel's server since `cursor`."""
    events, cursor = _local_events(server, cursor)
    return {"cursor": cursor, "events": events[:500]}


def parse_sent(line):
    """A line of what the panel's Live Chat sent (manager._record_sent) -> a chat event or None."""
    try:
        rec = json.loads(line)
        if rec.get("src"):
            return None                          # a Discord message carried in: never sent back
        text = str(rec.get("text") or "")
    except (ValueError, AttributeError):
        return None
    text = re.sub(r"^\[Server\]\s*", "", text)
    return {"ev": "chat", "name": "Server", "panel": True, "text": text} if text.strip() else None


def _local_events(server, cursor):
    """(events, cursor) of a server on this panel: its log, then what Live Chat in the panel sent
    (that never reaches the log). The cursor is "log;sent"."""
    from core import manager
    d, java = _local(server)
    log_cur, _, sent_cur = str(cursor or "").partition(";")
    lines, log_cur = read_since(log_path(d, java), log_cur)
    events = [e for e in (parse(ln, java) for ln in lines) if e]
    sent, sent_cur = read_since(manager._sent_file(server), sent_cur, as_game=False)
    events += [e for e in (parse_sent(ln) for ln in sent) if e]
    return events, f"{log_cur};{sent_cur}"


def _read_server(s, cursor):
    """(events, new cursor) for a bridged server, local or on a node."""
    if s["member"] == "local":
        return _local_feed(s, cursor)
    from core import cluster, cluster_client
    node = cluster.find_node(s["member"])
    if not node:
        return [], cursor
    got = cluster_client.call_node(node, "GET", f"/api/cluster/chat-feed/{urllib.parse.quote(s['name'], safe='')}"
                                   f"?cursor={urllib.parse.quote(cursor or '', safe='')}", timeout=5) or {}
    events = [e for e in got.get("events") or [] if isinstance(e, dict) and e.get("ev") in _EVENTS]
    return events, str(got.get("cursor") or cursor or "")


def _local_feed(s, cursor):
    return _local_events(s["name"], cursor)


_EVENTS = ("chat", "join", "leave", "started", "stopped")


# ---------------------------------------------------------------------------
# Minecraft -> Discord
# ---------------------------------------------------------------------------
def md(text):
    """Discord Markdown made plain: every character that formats, quotes, links or mentions is escaped."""
    return MD_RE.sub(r"\\\1", COLOUR_RE.sub("", CONTROL_RE.sub(" ", str(text))))


def line_for(e, r, prefix=""):
    """The Discord line for one event, or None when the server's row doesn't show it."""
    ev = e.get("ev")
    name = md(str(e.get("name") or "")[:40])
    if ev == "chat":
        text = md(str(e.get("text") or "")[:1000]).strip()
        out = f"**{name}**: {text}" if text else None
    elif ev in ("join", "leave"):
        out = (f"➡️ {name} joined" if ev == "join" else f"⬅️ {name} left") if r["joins"] and name else None
    elif ev in ("started", "stopped"):
        out = ("🟢 Server started" if ev == "started" else "🔴 Server stopped") if r["power"] else None
    else:
        out = None
    return (prefix + out) if out else None


def enqueue(channel, line):
    with _lock:
        q = _queues.setdefault(channel, {"lines": [], "dropped": 0, "last": 0})
        if len(q["lines"]) >= MAX_WAITING:
            q["dropped"] += 1
        else:
            q["lines"].append(line[:MAX_CONTENT])


def _take(q):
    """The next message's text from a queue (lines up to MAX_CONTENT, then the dropped count)."""
    out, size = [], 0
    while q["lines"] and size + len(q["lines"][0]) + 1 <= MAX_CONTENT - 60:
        ln = q["lines"].pop(0)
        out.append(ln)
        size += len(ln) + 1
    if not q["lines"] and q["dropped"]:
        out.append(f"*…and {q['dropped']} more line{'s' if q['dropped'] != 1 else ''} (see Live Chat in the panel)*")
        q["dropped"] = 0
    return "\n".join(out)


def flush(token, api, now=None):
    """Sends what waits in each channel, at most one message per channel every SEND_EVERY seconds."""
    now = time.time() if now is None else now
    with _lock:
        due = []
        for cid, q in _queues.items():
            if (q["lines"] or q["dropped"]) and now - q["last"] >= SEND_EVERY:
                content = _take(q)
                if content:
                    q["last"] = now
                    due.append((cid, content))
    for cid, content in due:
        try:
            api("POST", f"/channels/{cid}/messages", {"content": content, "allowed_mentions": {"parse": []},
                                                     "flags": SUPPRESS_EMBEDS}, token=token)
        except Exception as e:                     # noqa: BLE001
            status = getattr(e, "status", None)
            if status in (403, 404):
                _problem(cid, f"The bot can't post in the chat channel {cid} ({e}). Check its permissions, or save "
                              "Minecraft chat in Discord again so the panel makes a new one.")
                with _lock:
                    _queues.pop(cid, None)
                if status == 404:
                    with _lock:
                        cfg = load()
                        gone = [k for k, m in cfg["made"].items() if m.get("id") == cid]
                        for k in gone:
                            cfg["made"].pop(k)
                        if gone:
                            _save(cfg)
                    changed()
            else:
                _problem(cid, f"A message couldn't be posted in Discord: {e}")
    return len(due)


def _problem(where, text):
    if _warned.get(where) == text:
        return
    _warned[where] = text
    _log(f"[DISCORD] Minecraft chat in Discord: {text}")
    with _lock:
        cfg = load()
        if cfg["warning"] != text:
            cfg["warning"] = text
            _save(cfg)


def channels_of(cfg=None, servers=None):
    """{server key: channel id} for every bridged server that has a channel now."""
    from core import discordlist
    cfg = cfg or load()
    listed = discordlist.load()
    out = {}
    for key, (s, r) in bridged(cfg, servers).items():
        cid = r["channel"] or (not r["separate"] and discordlist.own_channel(key, listed)) \
            or (cfg["made"].get(key) or {}).get("id")
        if cid:
            out[key] = cid
    return out


def poll_once(token, api, servers=None, cfg=None):
    """Reads each bridged server's new lines and queues them for its channel. Returns lines queued."""
    cfg = cfg or load()
    servers = servers if servers is not None else _servers()
    b = bridged(cfg, servers)
    chans = channels_of(cfg, servers)
    shared = {}
    for k, cid in chans.items():
        shared.setdefault(cid, []).append(k)
    for k in list(_tails):
        if k not in b:
            _tails.pop(k, None)                  # turned off: start from the end when it's on again
    queued = 0
    for key, (s, r) in b.items():
        cid = chans.get(key)
        if not cid:
            continue
        try:
            events, cursor = _read_server(s, _tails.get(key, ""))
        except Exception as e:                   # noqa: BLE001  (a node that's away: try again later)
            if _warned.get(key) != "unreachable":
                _warned[key] = "unreachable"
                _log(f"[DISCORD] Minecraft chat in Discord can't read {s['name']}'s chat right now: {e}")
            continue
        if _warned.get(key) == "unreachable":
            _warned.pop(key, None)
        _tails[key] = cursor
        prefix = f"`{s['name']}` " if len(shared.get(cid, ())) > 1 else ""
        for e in events:
            if e.get("panel"):
                e = dict(e, name=s["name"])          # sent from Live Chat: the server's own name
            text = line_for(e, r, prefix)
            if text:
                enqueue(cid, text)
                queued += 1
    return queued


# ---------------------------------------------------------------------------
# Channels the panel makes
# ---------------------------------------------------------------------------
def _servers():
    from core import discordbot
    return discordbot._all_servers()


def _channel_name(name, separate=False, where=""):
    base = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")[:80] or "minecraft"
    if not base.startswith("minecraft"):
        base = "minecraft-" + base
    host = re.sub(r"[^a-z0-9]+", "-", str(where).lower()).strip("-")[:30]
    if host:
        base = host + "-" + base
    return base + ("-chat" if separate else "")


def overwrites(g, roles, both, app_id):
    """Who sees a chat channel the panel made: the server's Discord access roles (else everyone),
    posting only when chat goes both ways. The bot may always post and react."""
    talk = SEND if both else 0
    deny_talk = str((0 if both else SEND) | THREADS)
    if roles:
        out = [{"id": g, "type": 0, "allow": "0", "deny": str(VIEW | SEND | THREADS)}]
        out += [{"id": r, "type": 0, "allow": str(VIEW | HISTORY | talk), "deny": deny_talk} for r in roles]
    else:
        out = [{"id": g, "type": 0, "allow": str(VIEW | HISTORY | talk), "deny": deny_talk}]
    if app_id:
        out.append({"id": app_id, "type": 1, "allow": str(VIEW | SEND | EMBED | HISTORY | REACT), "deny": "0"})
    return out


def _category(g, name, token, api):
    """The server list's category of that name when it made one, else one made here."""
    from core import discordlist
    cid = discordlist.load()["categories"].get(name) or load()["categories"].get(name)
    if cid:
        return cid
    got = api("POST", f"/guilds/{g}/channels", {"name": name[:100], "type": 4}, token=token) or {}
    cid = str(got.get("id") or "")
    if cid:
        with _lock:
            cfg = load()
            cfg["categories"][name] = cid
            _save(cfg)
    return cid


def sync(token=None, api=None, servers=None):
    """Makes (or fixes the permissions of) the channels the panel makes for bridged servers, and
    stops posting in those of servers turned off. A server the server list already gave a channel
    of its own chats there instead (the list sets who may post), so it never has two; a chat
    channel made before that is deleted. Returns calls made."""
    from core import discordaccess, discordbot, discordlist
    token = token or discordbot.load()["token"]
    api = api or discordbot.api
    g = discordaccess.guild()
    if not token or not g:
        return 0
    app_id = discordbot._status.get("app_id")
    cfg = load()
    servers = servers if servers is not None else _servers()
    b = bridged(cfg, servers)
    calls = 0
    names = {s["key"]: s["name"] for s in servers}
    wheres = {s["key"]: s.get("where") or "" for s in servers}
    listed = discordlist.load()
    for key in sorted(set(b) | set(cfg["made"])):
        r = b[key][1] if key in b else None
        made = cfg["made"].get(key)
        if r and r["channel"]:
            continue                                         # the admin's own channel: left as it is
        own = discordlist.own_channel(key, listed) if r and not r["separate"] else ""
        if own:                                              # the server list's channel carries it
            if made and made.get("id") != own:
                try:
                    api("DELETE", f"/channels/{made['id']}", token=token)
                    calls += 1
                    _log(f"[DISCORD] {names.get(key, key)}'s chat now goes in its server list channel; "
                         f"removed #{made.get('name') or 'its old chat channel'}.")
                except discordbot.ApiError as e:
                    if e.status != 404:
                        _problem("sync", f"The old chat channel for {names.get(key, key)} couldn't be removed: {e}.")
                        continue
            cfg["made"].pop(key, None)
            continue
        if not r and not made:
            continue
        roles = discordaccess.roles_for(key)
        both = bool(r and r["mode"] == "both")
        perms = overwrites(g, roles, both, app_id)
        perm_hash = json.dumps([perms, _channel_name(names.get(key, key.split("/")[-1]), bool(r and r["separate"]),
                                                     wheres.get(key, ""))], sort_keys=True)
        if made and r and bool(r["separate"]) != made.get("separate", made.get("name", "").endswith("-chat")):
            try:                                             # separate switched: the old one goes, a new one comes
                api("DELETE", f"/channels/{made['id']}", token=token)
                calls += 1
            except discordbot.ApiError as e:
                if e.status != 404:
                    _problem("sync", f"The old chat channel for {names.get(key, key)} couldn't be removed: {e}.")
                    continue
            cfg["made"].pop(key, None)
            made = None
        if made and made.get("perm") == perm_hash:
            continue
        try:
            if made:
                try:
                    new_name = _channel_name(names.get(key, key.split("/")[-1]), bool(r and r["separate"]),
                                             wheres.get(key, ""))
                    api("PATCH", f"/channels/{made['id']}", {"permission_overwrites": perms, "name": new_name},
                        token=token)
                    calls += 1
                    made["perm"] = perm_hash
                    made["name"] = new_name
                    continue
                except discordbot.ApiError as e:
                    if e.status != 404 or not r:
                        raise
                    made = None                               # deleted in Discord: make it again
            parent = _category(g, discordaccess.category_of(key) if roles else "Minecraft servers", token, api)
            name = _channel_name(names.get(key, key.split("/")[-1]), bool(r and r["separate"]), wheres.get(key, ""))
            body = {"name": name, "type": CHANNEL_TEXT, "permission_overwrites": perms,
                    "topic": f"Chat from the Minecraft server {names.get(key, key)}. Carried by RedstonePanel."}
            if parent:
                body["parent_id"] = parent
            got = api("POST", f"/guilds/{g}/channels", body, token=token) or {}
            calls += 1
            cid = str(got.get("id") or "")
            if not ID_RE.match(cid):
                raise ChatBridgeError("Discord didn't say which channel it made.")
            cfg["made"][key] = {"id": cid, "perm": perm_hash, "name": name, "separate": bool(r and r["separate"])}
            _log(f"[DISCORD] Made the channel #{name} for {names.get(key, key)}'s chat.")
        except discordbot.ApiError as e:
            _problem("sync", f"The chat channel for {names.get(key, key)} couldn't be made or changed: {e}. "
                             "The bot needs Manage Channels: use the Add the bot link under Discord bot again.")
            break
    with _lock:
        fresh = load()
        fresh["made"] = cfg["made"]
        _save(fresh)
    return calls


def loop(token, stop, every=POLL):
    """Runs with the bot: reads the bridged servers' logs and posts their lines."""
    from core import discordbot
    next_sync = 0
    while not stop.is_set():
        try:
            online = discordbot._status.get("state") == "online"
            cfg = load()
            if online and _wake.is_set() or online and time.time() >= next_sync and bridged(cfg):
                _wake.clear()
                sync(token)
                next_sync = time.time() + SYNC_EVERY
            if online:
                if bridged(cfg):
                    poll_once(token, discordbot.api, cfg=cfg)
                flush(token, discordbot.api)
        except Exception as e:                    # noqa: BLE001
            _problem("loop", f"stopped for a moment: {e}")
        stop.wait(every)


# ---------------------------------------------------------------------------
# Discord -> Minecraft
# ---------------------------------------------------------------------------
_MENTION_USER = re.compile(r"<@!?(\d+)>")
_MENTION_ROLE = re.compile(r"<@&(\d+)>")
_MENTION_CHANNEL = re.compile(r"<#(\d+)>")
_EMOJI = re.compile(r"<a?:(\w{1,32}):\d+>")
_TIMESTAMP = re.compile(r"<t:(\d+)(?::\w)?>")


def game_text(d):
    """The message as players should read it: mentions and custom emoji as names, one line,
    no colour codes, at most GAME_TEXT_MAX characters."""
    text = str(d.get("content") or "")
    users = {str(u.get("id")): (u.get("member") or {}).get("nick") or u.get("global_name") or u.get("username")
             for u in d.get("mentions") or [] if isinstance(u, dict)}
    text = _MENTION_USER.sub(lambda m: "@" + str(users.get(m.group(1)) or "someone"), text)
    text = _MENTION_ROLE.sub("@role", text)
    text = _MENTION_CHANNEL.sub("#channel", text)
    text = _EMOJI.sub(lambda m: f":{m.group(1)}:", text)
    text = _TIMESTAMP.sub(lambda m: time.strftime("%Y-%m-%d %H:%M", time.localtime(int(m.group(1)))), text)
    files = len(d.get("attachments") or []) + len(d.get("sticker_items") or [])
    if files:
        text = (text + " " if text else "") + ("[image]" if files == 1 else f"[{files} files]")
    text = " ".join(COLOUR_RE.sub("", CONTROL_RE.sub(" ", text)).split())
    return text[:GAME_TEXT_MAX - 1] + "…" if len(text) > GAME_TEXT_MAX else text


def speaker(d):
    member, user = d.get("member") or {}, d.get("author") or {}
    name = member.get("nick") or user.get("global_name") or user.get("username") or "someone"
    name = " ".join(COLOUR_RE.sub("", CONTROL_RE.sub(" ", str(name))).split())
    return name[:NAME_MAX] or "someone"


def tellraw(java, name, text):
    """The command that shows a Discord message in game. Built with json.dumps: the text is data."""
    if java:
        return "tellraw @a " + json.dumps(["", {"text": "[Discord] ", "color": "blue"},
                                           {"text": name, "color": "aqua"}, {"text": ": " + text, "color": "white"}],
                                          ensure_ascii=False)
    return "tellraw @a " + json.dumps({"rawtext": [{"text": f"§9[Discord] §b{name}§r: {text}"}]}, ensure_ascii=False)


_RELAY_JAVA = re.compile(r'^tellraw @a \["", \{"text": "\[Discord\] ", "color": "blue"\}, \{"text": .*\}\]$')
_RELAY_BEDROCK = re.compile(r'^tellraw @a \{"rawtext": \[\{"text": "§9\[Discord\] .*"\}\]\}$')


def is_relay_command(command):
    """True for a command tellraw() built, and nothing else: a node takes only those from its master."""
    if not isinstance(command, str) or len(command) > 2000 or CONTROL_RE.search(command):
        return False
    if not (_RELAY_JAVA.match(command) or _RELAY_BEDROCK.match(command)):
        return False
    try:
        json.loads(command[len("tellraw @a "):])
    except ValueError:
        return False
    return True


def shown_text(command):
    """The plain text a relay command shows in game ("[Discord] Name: text"), for Live Chat."""
    try:
        got = json.loads(command[len("tellraw @a "):])
    except ValueError:
        return ""
    parts = got if isinstance(got, list) else (got.get("rawtext") or [])
    text = "".join(str(p.get("text") or "") if isinstance(p, dict) else str(p) for p in parts)
    return CONTROL_RE.sub(" ", re.sub("§.", "", text)).strip()[:1200]


def _record(server, command):
    """Live Chat in the panel shows what came in from Discord (the game doesn't log it)."""
    from core import manager
    text = shown_text(command)
    if text:
        manager._record_sent(server, text, prefix="", src="discord")


def relay_local(server, command):
    """Sends a command this module built to a server on this panel. Java: RCON only when it's
    already set up (never a restart from here). Bedrock: its console. Then Live Chat shows it."""
    _send_local(server, command)
    _record(server, command)


def _send_local(server, command):
    from core import manager, rcon
    from core.platform import console
    d, java = _local(server)
    if not java:
        result = console.send(server, command)
        if result is None or result.returncode != 0:
            raise ChatBridgeError("the server's console can't be reached")
        return
    props = manager.read_properties(d)
    port = str(props.get("rcon.port") or "")
    if str(props.get("enable-rcon", "false")).lower() != "true" or not props.get("rcon.password") or not port.isdigit():
        raise ChatBridgeError("RCON isn't set up yet: send one message from Live Chat in the panel to set it up")
    try:
        from core import takeover
        rcon.command(takeover.rcon_host(d), int(port), props["rcon.password"], command)
    except rcon.RconError as e:
        raise ChatBridgeError(f"RCON didn't answer ({e})")


def _relay(s, command):
    if s["member"] == "local":
        return relay_local(s["name"], command)
    from core import cluster, cluster_client
    node = cluster.find_node(s["member"])
    if not node:
        raise ChatBridgeError("its cluster member is gone")
    cluster_client.call_node(node, "POST", f"/api/cluster/chat-relay/{urllib.parse.quote(s['name'], safe='')}",
                             {"command": command}, timeout=10)


def _react(token, api, d, emoji):
    try:
        api("PUT", f"/channels/{d.get('channel_id')}/messages/{d.get('id')}/reactions/"
                   f"{urllib.parse.quote(emoji)}/@me", token=token)
    except Exception:                             # noqa: BLE001
        pass


def _linked(did, key, edition):
    from core import discordwl
    link = discordwl.load()["links"].get(did)
    return bool(link and discordwl.name_for(link, key, edition))


def _limited(did, cid, now):
    """True when this person or this channel has sent too much into the game just now."""
    with _lock:
        if now - _said.get(did, 0) < USER_EVERY:
            return True
        times = [t for t in _channel_times.get(cid, []) if now - t < CHANNEL_WINDOW]
        if len(times) >= CHANNEL_MAX:
            _channel_times[cid] = times
            return True
        if len(_said) > 5000:
            _said.clear()
        _said[did] = now
        _channel_times[cid] = times + [now]
        return False


_explained_at = {}
EXPLAIN_EVERY = 600             # seconds between two explanations to the same person in one channel


def _explain(token, api, d, why, text, now):
    """1.34.3: answers a message that didn't reach the game with the reason, as a reply, so the person
    isn't left with an emoji alone. At most once every 10 minutes for each person, channel and reason, and
    it never pings anyone but the person who wrote."""
    did = str((d.get("author") or {}).get("id") or "")
    key = (did, str(d.get("channel_id") or ""), why)
    with _lock:
        if now - _explained_at.get(key, 0) < EXPLAIN_EVERY:
            return
        if len(_explained_at) > 2000:
            _explained_at.clear()
        _explained_at[key] = now
    try:
        api("POST", f"/channels/{d.get('channel_id')}/messages",
            {"content": text, "allowed_mentions": {"parse": [], "replied_user": True},
             "message_reference": {"message_id": str(d.get("id") or ""), "fail_if_not_exists": False},
             "flags": SUPPRESS_EMBEDS}, token=token)
    except Exception:                             # noqa: BLE001  (the reaction already said something)
        pass


_ignored_at = {}


def _ignored(cid, name, why):
    """One line in the panel log, at most one a minute for each reason, saying why a message in a
    chat channel didn't reach a server (nothing in it is logged)."""
    key = (cid, why)
    now = time.time()
    if now - _ignored_at.get(key, 0) < 60:
        return
    _ignored_at[key] = now
    if len(_ignored_at) > 200:
        _ignored_at.clear()
    _log(f"[DISCORD] Minecraft chat in Discord: a message in the channel for {name} wasn't sent to the game: {why}.")


def on_message(d, token=None, api=None, now=None, servers=None, status=None):
    """A MESSAGE_CREATE from the gateway. Carries it into each server whose chat goes both ways
    in that channel. Returns the server keys it went to."""
    from core import discordaccess, discordbot
    api = api or discordbot.api
    token = token or discordbot.load()["token"]
    now = time.time() if now is None else now
    author = d.get("author") or {}
    if author.get("bot") or d.get("webhook_id") or d.get("type") not in (0, 19, None):
        return []
    if str(d.get("guild_id") or "") != discordaccess.guild():
        return []
    cid = str(d.get("channel_id") or "")
    cfg = load()
    servers = servers if servers is not None else _servers()
    chans = channels_of(cfg, servers)
    b = bridged(cfg, servers)
    targets = [b[k] for k, c in chans.items() if c == cid and b[k][1]["mode"] == "both"]
    if not targets:
        for k, c in chans.items():
            if c == cid:
                _ignored(cid, b[k][0]["name"], "its chat only goes from Minecraft to Discord (set Both ways)")
        return []
    text = game_text(d)
    if not text:
        return []
    did = str(author.get("id") or "")
    every = targets
    targets = [(s, r) for s, r in targets if not r["linked"] or _linked(did, s["key"], s.get("edition"))]
    if not targets:
        _ignored(cid, ", ".join(s["name"] for s, _ in every),
                 "only people who linked a Minecraft name may talk, and this person hasn't")
        _react(token, api, d, "🔗")              # link your Minecraft name first
        _explain(token, api, d, "linked",
                 "🔗 That didn't reach the game: only people who linked their Minecraft name may talk in this "
                 "channel. Link yours with `/minecraft` (Java name or Bedrock gamertag), or ask a moderator.", now)
        return []
    if _limited(did, cid, now):
        _react(token, api, d, "⏳")
        return []
    name = speaker(d)
    sent = []
    for s, r in targets:
        state = (status or _status)(s["key"])
        if state != "online":
            _ignored(cid, s["name"], f"the server isn't running as far as the panel can tell (status: {state})")
            _react(token, api, d, "💤")
            _explain(token, api, d, "asleep:" + s["key"],
                     f"💤 {s['name']} isn't running right now, so that didn't reach the game. Start it with "
                     f"`/start` (if it's turned on), or ask an admin.", now)
            continue
        try:
            _relay(s, tellraw(s.get("edition") != "Bedrock", name, text))
            sent.append(s["key"])
        except Exception as e:                    # noqa: BLE001
            _react(token, api, d, "❌")
            _problem(s["key"], f"a message from Discord couldn't reach {s['name']}: {e}")
    return sent


def _status(key):
    from core import joinpage
    try:
        return joinpage.summary(key).get("status")
    except Exception:                             # noqa: BLE001
        return None


# ---------------------------------------------------------------------------
# What the settings card shows
# ---------------------------------------------------------------------------
def _pack_state(s):
    """For a Bedrock server on this panel: "missing" (no chat relay pack, so its players' chat can't
    reach Discord), "restart" (installed, waiting for a restart) or "ready"; None otherwise."""
    if s.get("edition") != "Bedrock" or s.get("member") != "local":
        return None
    from core import manager
    return manager.chat_pack_state(s["name"])


def attention():
    cfg = load()
    out = [f"Minecraft chat in Discord: {cfg['warning']}"] if cfg["warning"] and bridged(cfg) else []
    for key, (s, r) in bridged(cfg).items():
        state = _pack_state(s)
        if state == "missing":
            out.append(f"Minecraft chat in Discord: {s['name']} has no chat relay pack, so its players' chat can't "
                       "reach Discord. Open its Live Chat and press Set up chat.")
        elif state == "restart":
            out.append(f"Minecraft chat in Discord: {s['name']}'s chat relay pack is waiting for a restart.")
    return out


def public(cfg=None):
    from core import discordaccess, discordbot, discordlist
    cfg = cfg or load()
    listed = discordlist.load()
    list_names = {c["id"]: c.get("name") or "" for c in (listed.get("channels") or {}).values()}
    try:
        servers = _servers()
    except Exception:                             # noqa: BLE001
        servers = []
    rows = []
    for s in servers:
        r = row(s["key"], cfg)
        made = cfg["made"].get(s["key"]) or {}
        in_list = "" if r["channel"] or r["separate"] else discordlist.own_channel(s["key"], listed)
        pack = _pack_state(s) if r["mode"] != "off" else None
        if in_list:
            made = {"id": in_list, "name": list_names.get(in_list, "")}
        rows.append({"key": s["key"], "name": s["name"], "where": s["where"], "edition": s["edition"],
                     "own": s["key"] in cfg["servers"], "row": r,
                     "channel": r["channel"] or made.get("id") or "", "made_name": made.get("name") or "",
                     "in_list": bool(in_list), "pack": pack,
                     "roles": discordaccess.roles_for(s["key"]) if r["mode"] != "off" else []})
    return {"every": cfg["servers"][ALL], "servers": rows, "warning": cfg["warning"],
            "content_intent": discordbot.content_intent_state(),
            "updated": cfg["updated"], "updated_by": cfg["updated_by"]}
