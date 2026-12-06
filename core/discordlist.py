"""The server list in Discord (1.32), kept up to date by the panel's bot.

One message per server, each in a channel that only the people who may see that server can open:

  - servers Discord access decides (core/discordaccess.py) get a channel of their own
    (#minecraft-java), visible to the roles that open them, in their group's category;
  - other servers with a join page in the list follow the page's 1.28 access: pages everyone in the
    Discord may see go in #servers; pages for some Discord roles go in a channel for that set of
    roles (named after the server when it's the only one there); pages only panel accounts see
    aren't listed.

With "Post in a channel I choose" there's one channel, and only servers everyone may see.

Messages are slots: each channel holds a row of the panel's messages in order, and a change edits
them in place (no notification) instead of posting again; new ones are sent silently. A sweep every
SWEEP seconds edits only messages whose content changed. A deleted message or channel is put back.

Buttons: Join page (a link), Start, Stop (only where every reader may stop) and Register (Whitelist
by Discord). A press is checked against the presser's own roles. /servers answers privately with
what that person may see.

Settings and state in DATA_DIR/discord-serverlist.json (0600).
"""
import hashlib
import json
import os
import re
import threading
import time

from core.settings import DATA_DIR

LIST_FILE = os.path.join(DATA_DIR, "discord-serverlist.json")
SWEEP = 60                          # seconds between status sweeps
DEBOUNCE = 3                        # seconds a change waits, so a burst of saves is one sync
SILENT = 4096                       # message flag: no notification
CHANNEL_TEXT, CHANNEL_CATEGORY = 0, 4
VIEW, SEND, EMBED, HISTORY, REACT = 1024, 2048, 16384, 65536, 64
THREADS = (1 << 35) | (1 << 36) | (1 << 38)       # create public/private threads, send in threads
NO_POSTING = SEND | REACT | THREADS
LIST_PERMISSIONS = 16 + 1 + VIEW + SEND + EMBED + HISTORY + 268435456   # Manage Channels, Create Invite, Manage Roles
COLOURS = {"online": 0x22C55E, "sleeping": 0x3B82F6, "starting": 0xF59E0B, "stopping": 0xF59E0B,
           "offline": 0x6B7280, "closed": 0x6B7280}
STATUS_TEXT = {"online": "🟢 Online", "sleeping": "💤 Asleep: starts when you join", "starting": "🟡 Starting…",
               "stopping": "🟠 Stopping…", "offline": "⚫ Stopped", "closed": "🔒 Closed"}
FOOTER = "Kept up to date by RedstonePanel"
EVERYONE = "everyone"
PREFIX = "rpl:"
SERVERS_COMMAND = {"name": "servers", "type": 1, "description": "The Minecraft servers you can play on here",
                   "contexts": [0], "integration_types": [0]}

_lock = threading.RLock()
_sync_lock = threading.Lock()
_wake = threading.Event()
_stops = {}                         # server key -> time of the last Stop from the list


class ListError(ValueError):
    """A change that can't be made; the message is safe to show."""


# ---------------------------------------------------------------------------
# Settings and state
# ---------------------------------------------------------------------------
def _defaults():
    return {"enabled": False, "where": "make",       # make | channel
            "channel": "",                            # with "channel": the one to post in
            "picked": {},                             # audience key -> an existing channel id to use
            "show_address": True, "show_players": True, "show_start": True,
            "channels": {},                           # audience key -> {"id", "made", "perm", "name"}
            "categories": {},                         # category name -> id (made by the panel)
            "slots": {},                              # channel id -> [{"id", "hash"}]
            "warning": None, "last_sync": None, "updated": None, "updated_by": None}


def load():
    out = _defaults()
    try:
        with open(LIST_FILE) as f:
            data = json.load(f)
        if isinstance(data, dict):
            out.update({k: data[k] for k in out if k in data})
    except (OSError, ValueError):
        pass
    out["enabled"] = bool(out["enabled"])
    if out["where"] not in ("make", "channel"):
        out["where"] = "make"
    for k in ("picked", "channels", "categories", "slots"):
        if not isinstance(out[k], dict):
            out[k] = {}
    return out


def _save(cfg):
    os.makedirs(os.path.dirname(LIST_FILE), exist_ok=True)
    tmp = LIST_FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(cfg, f, indent=1)
    os.replace(tmp, LIST_FILE)


def _log(msg):
    try:
        from core import manager
        manager.write_log(msg)
    except Exception:
        pass


ID_RE = re.compile(r"^[0-9]{15,22}$")


def save_settings(new, actor="?"):
    with _lock:
        cfg = load()
        was = cfg["enabled"]
        for k in ("enabled", "show_address", "show_players", "show_start"):
            if k in new:
                cfg[k] = bool(new[k])
        if "where" in new:
            if new["where"] not in ("make", "channel"):
                raise ListError("Choose where the list goes.")
            cfg["where"] = new["where"]
        if "channel" in new:
            ch = str(new["channel"] or "").strip()
            if ch and not ID_RE.match(ch):
                raise ListError("Choose the channel for the list.")
            cfg["channel"] = ch
        if "picked" in new:
            picked = new["picked"]
            if not isinstance(picked, dict) or not all(isinstance(k, str) and len(k) < 200 and
                                                       (not v or ID_RE.match(str(v))) for k, v in picked.items()):
                raise ListError("Each picked channel must be a Discord channel.")
            cfg["picked"] = {k: str(v) for k, v in picked.items() if v}
        if cfg["enabled"] and cfg["where"] == "channel" and not cfg["channel"]:
            raise ListError("Choose the channel to post the list in.")
        if cfg["enabled"]:
            from core import discordbot
            if not discordbot.load()["token"]:
                raise ListError("Set up the Discord bot first (Discord bot, above).")
            if not guild():
                raise ListError("Choose your community's Discord server under Whitelist by Discord or Sign in "
                                "with Discord first.")
        cfg["warning"] = None
        cfg["updated"], cfg["updated_by"] = int(time.time()), actor
        _save(cfg)
    _log(f"[DISCORD] {actor} turned the Discord server list " + ("on" if cfg["enabled"] else "off")
         + (" (in a channel they chose)" if cfg["enabled"] and cfg["where"] == "channel" else "") + ".")
    if was and not cfg["enabled"] and new.get("remove", True):
        threading.Thread(target=remove_all, args=(bool(new.get("remove_channels", True)),), name="discord-list-off",
                         daemon=True).start()
    else:
        changed()
    try:
        from core import discordbot
        discordbot.refresh_commands()
    except Exception:
        pass
    return public()


def guild():
    from core import discordaccess
    return discordaccess.guild()


# ---------------------------------------------------------------------------
# What should be listed, and where
# ---------------------------------------------------------------------------
def _servers():
    from core import discordbot
    return discordbot._all_servers()


def audience(key, page_cfg):
    """Who may see this server in Discord -> {"key", "roles" (None = everyone), "see", "start", "stop",
    "kind"} or (None, why it isn't listed)."""
    from core import discordaccess
    if discordaccess.listed(key):
        roles = discordaccess.roles_for(key)
        return {"key": "server:" + key, "roles": roles, "see": True, "start": True, "stop": False,
                "kind": "access"}, None
    if not page_cfg or not page_cfg.get("enabled"):
        return None, "no join page"
    from core import joinpage
    if not joinpage.in_discord_list(page_cfg):
        return None, "its join page isn't in the Discord list"
    access = page_cfg.get("access", "anyone")
    if access == "discord":
        return None, "its join page follows Discord access, which gives it no role"
    if access in ("anyone", "signed"):
        return {"key": EVERYONE, "roles": None, "see": True, "start": bool(page_cfg.get("allow_start")),
                "stop": False, "kind": "page"}, None
    rows = page_cfg.get("rules") or []
    open_rows = [r for r in rows if r["who"] in (joinpage.ANYONE, "signed", "discord_member") and (r["see"] or r["start"])]
    if open_rows:
        return {"key": EVERYONE, "roles": None, "see": any(r["see"] for r in open_rows),
                "start": any(r["start"] for r in rows if r["who"] != "panel_perms" and not r["who"].startswith("panel:")),
                "stop": False, "kind": "page"}, None
    role_rows = [r for r in rows if r["who"].startswith("discord_role:") and (r["see"] or r["start"] or r["stop"])]
    if not role_rows:
        return None, "only panel accounts can see its join page"
    roles = sorted({r["who"][13:] for r in role_rows})
    return {"key": "roles:" + ",".join(roles), "roles": roles, "see": all(r["see"] for r in role_rows),
            "start": any(r["start"] for r in role_rows), "stop": all(r["stop"] for r in role_rows),
            "kind": "page"}, None


def _channel_name(text):
    name = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:90]
    return name or "servers"


def plan(servers=None, cfg=None):
    """{"channels": {audience key: {"name", "roles", "category", "items": [...]}}, "skipped": [...]}."""
    from core import discordaccess, joinpage
    cfg = cfg or load()
    servers = servers if servers is not None else _servers()
    pages = joinpage.load()
    role_names = _role_names()
    channels, skipped = {}, []
    for s in servers:
        key = s["key"]
        pcfg = joinpage.page(key, pages) if key in pages else None
        aud, why = audience(key, pcfg)
        if not aud:
            if pcfg and pcfg.get("enabled") or discordaccess.managed(key):
                skipped.append({"key": key, "name": s["name"], "why": why})
            continue
        if cfg["where"] == "channel" and aud["roles"] is not None:
            skipped.append({"key": key, "name": s["name"], "why": "it's only for some roles, and the list is in one "
                                                                  "channel everyone sees"})
            continue
        ak = EVERYONE if cfg["where"] == "channel" else aud["key"]
        ch = channels.setdefault(ak, {"roles": aud["roles"], "items": [], "category": "Minecraft servers",
                                      "kind": aud["kind"]})
        ch["items"].append({"server": s, "page": pcfg, "aud": aud})
    for ak, ch in channels.items():
        ch["items"].sort(key=lambda i: ((i["page"] or {}).get("slug") or i["server"]["name"]).lower())
        first = ch["items"][0]["server"]
        if ak == EVERYONE:
            ch["name"] = "servers"
        elif ak.startswith("server:") or len(ch["items"]) == 1:
            n = first["name"]
            n = n if n.lower().startswith("minecraft") else "minecraft-" + n
            ch["name"] = _channel_name((first.get("where") + "-" if first.get("where") else "") + n)
        else:
            ch["name"] = _channel_name("servers-" + "-".join(role_names.get(r, r) for r in ch["roles"]))
        if ak.startswith("server:"):
            ch["category"] = discordaccess.category_of(first["key"])
    return {"channels": channels, "skipped": skipped}


def _role_names():
    from core import discordbot
    g = guild()
    st = discordbot._status["guilds"].get(g) or {}
    return {r["id"]: r["name"] for r in st.get("roles") or []}


# ---------------------------------------------------------------------------
# Drawing a message
# ---------------------------------------------------------------------------
def _join_url(page_cfg):
    if not page_cfg or not page_cfg.get("enabled"):
        return ""
    try:
        from core import discordauth, joinpage
        base = discordauth.join_base()
    except Exception:
        return ""
    if not base.startswith("https://") and not base.startswith("http://"):
        return ""
    return base.rstrip("/") + "/join/" + joinpage.path_of(page_cfg)


def _register_shown(key):
    try:
        from core import discordwl
        cfg = discordwl.load()
        return cfg["enabled"] and discordwl._row(cfg, key)["mode"] != "off"
    except Exception:
        return False


def render(item, cfg, summary=None):
    """One server's message: {"embeds", "components"} (no timestamps, so an unchanged server hashes the same)."""
    from core import joinpage
    s, pcfg, aud = item["server"], item["page"], item["aud"]
    key = s["key"]
    try:
        info = summary if summary is not None else joinpage.summary(key)
    except Exception:
        info = {"name": s["name"], "edition": s.get("edition"), "status": "offline"}
    state = joinpage._public_state(key, info)
    if time.time() - _stops.get(key, 0) < joinpage.STOP_SHOWN and state == "online":
        state = "stopping"
    from core import discordbot
    if state in ("offline", "sleeping") and time.time() - discordbot._starts.get(key, 0) < joinpage.START_SHOWN:
        state = "starting"
    title = re.sub("§.", "", str(info.get("motd") or "")).strip()[:80] if pcfg else ""
    title = title or s["name"] + (f" on {s['where']}" if s.get("where") else "")
    loader = joinpage.javaservers.LOADERS.get(info.get("loader") or "", "") if info.get("loader") not in ("", "vanilla", None) else ""
    version = " · ".join(x for x in (info.get("edition") or s.get("edition") or "", info.get("minecraft") or "", loader) if x)
    lines = [STATUS_TEXT.get(state, STATUS_TEXT["offline"])]
    if state == "closed":                            # 1.39: "🔒 Closed, opens Mon 15:00"
        lines[0] = "🔒 " + str(joinpage.closed_text(info))
    hours = info.get("hours") if isinstance(info.get("hours"), dict) else None
    if hours and hours.get("show") and hours.get("text"):
        lines.append(f"**Open:** {hours['text']}")
    players = info.get("players") if state == "online" else None
    if players and cfg["show_players"]:
        lines[0] += f" · {players.get('online', 0)} of {players.get('max', '?')} players"
        names = players.get("names") or []
        if names and pcfg and pcfg.get("show_players"):
            lines.append("Playing: " + ", ".join(str(n) for n in names[:joinpage.NAMES_MAX]))
    if version:
        lines.append(version)
    if cfg["show_address"] and aud["see"]:
        try:
            a = joinpage.addresses(pcfg or joinpage.defaults(s["name"]), info, key=key)
        except Exception:
            a = {}
        if a.get("java"):
            lines.append(f"**Address:** `{a['java']}`")
        if a.get("bedrock"):
            lines.append(f"**Bedrock:** `{a['bedrock']['host']}` port `{a['bedrock']['port']}`")
    note = (pcfg or {}).get("note") or ""
    if note:
        lines.append(note.splitlines()[0][:300])
    embed = {"title": title[:256], "description": "\n".join(lines)[:4000], "color": COLOURS.get(state, COLOURS["offline"]),
             "footer": {"text": FOOTER}}
    buttons = []
    url = _join_url(pcfg)
    if url:
        buttons.append({"type": 2, "style": 5, "label": "Join page", "url": url})
    if cfg["show_start"] and aud["start"] and state in ("offline", "sleeping"):
        buttons.append({"type": 2, "style": 3, "label": "Start", "custom_id": f"{PREFIX}start:{key}"[:100]})
    if aud["stop"] and state == "online":
        buttons.append({"type": 2, "style": 4, "label": "Stop", "custom_id": f"{PREFIX}stop:{key}"[:100]})
    if _register_shown(key):
        buttons.append({"type": 2, "style": 1, "label": "Register", "custom_id": f"{PREFIX}reg:{key}"[:100]})
    body = {"embeds": [embed], "components": [{"type": 1, "components": buttons}] if buttons else [],
            "allowed_mentions": {"parse": []}}
    return body


def _hash(body):
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:20]


# ---------------------------------------------------------------------------
# Keeping Discord in step
# ---------------------------------------------------------------------------
def _overwrites(g, roles, app_id, chat="off"):
    """Permission overwrites: readers may view and read but not post; the bot may post. A channel
    that also carries its server's Minecraft chat (1.34) lets readers post when the chat goes both
    ways, and lets the bot react."""
    talk = chat == "both"
    see = VIEW | HISTORY | (SEND if talk else 0)
    deny = str(THREADS if talk else NO_POSTING)
    if roles is None:
        out = [{"id": g, "type": 0, "allow": str(see), "deny": deny}]
    else:
        out = [{"id": g, "type": 0, "allow": "0", "deny": str(VIEW | NO_POSTING)}]
        out += [{"id": r, "type": 0, "allow": str(see), "deny": deny} for r in roles]
    if app_id:
        bot = VIEW | SEND | EMBED | HISTORY | (REACT if chat != "off" else 0)
        out.append({"id": app_id, "type": 1, "allow": str(bot), "deny": "0"})
    return out


def own_channel(key, cfg=None):
    """The channel the list made for this server alone, or "". Minecraft chat in Discord (1.34) uses
    it instead of making a second channel for the same server."""
    cfg = cfg or load()
    if not cfg.get("enabled") or cfg.get("where") != "make":
        return ""
    for ak, c in (cfg.get("channels") or {}).items():
        if c.get("made") and not (cfg.get("picked") or {}).get(ak) and (ak == "server:" + key or c.get("servers") == [key]):
            return c["id"]
    return ""


def _category(state, g, name, token, api):
    cid = state["categories"].get(name)
    if cid:
        return cid
    got = api("POST", f"/guilds/{g}/channels", {"name": name[:100], "type": CHANNEL_CATEGORY}, token=token) or {}
    cid = str(got.get("id") or "")
    if cid:
        state["categories"][name] = cid
    return cid


def _ensure_channel(state, cfg, ak, ch, g, token, api, app_id):
    """The channel id for this audience, making (or fixing the permissions of) the panel's own."""
    if cfg["where"] == "channel":
        return cfg["channel"]
    picked = cfg["picked"].get(ak)
    if picked:
        return picked
    have = state["channels"].get(ak)
    keys = [i["server"]["key"] for i in ch["items"]]
    from core import discordchat
    perms = _overwrites(g, ch["roles"], app_id, discordchat.mode_in(keys[0]) if len(keys) == 1 else "off")
    perm_hash = _hash({"o": perms, "c": ch["category"], "n": ch["name"]})
    if have and have.get("made"):
        if have.get("perm") != perm_hash:
            parent = _category(state, g, ch["category"], token, api)
            try:
                api("PATCH", f"/channels/{have['id']}",
                    {"permission_overwrites": perms, "parent_id": parent or None, "name": ch["name"]}, token=token)
                have["perm"] = perm_hash
                have["name"] = ch["name"]
            except _api_error() as e:
                if e.status != 404:
                    raise
                have = None
        if have:
            have["servers"] = keys
            return have["id"]
    parent = _category(state, g, ch["category"], token, api)
    body = {"name": ch["name"], "type": CHANNEL_TEXT, "permission_overwrites": perms,
            "topic": "Minecraft servers. Kept up to date by RedstonePanel."}
    if parent:
        body["parent_id"] = parent
    got = api("POST", f"/guilds/{g}/channels", body, token=token) or {}
    cid = str(got.get("id") or "")
    if not cid:
        raise ListError("Discord didn't say which channel it made.")
    state["channels"][ak] = {"id": cid, "made": True, "perm": perm_hash, "name": ch["name"], "servers": keys}
    state["slots"].pop(cid, None)
    _log(f"[DISCORD] Made the channel #{ch['name']} for the server list.")
    return cid


def _api_error():
    from core import discordbot
    return discordbot.ApiError


def _sync_slots(state, cid, bodies, token, api):
    """Edits the channel's messages so they read `bodies` in order. Returns calls made."""
    ApiError = _api_error()
    slots = list(state["slots"].get(cid) or [])
    out, calls, broken = [], 0, False
    for i, body in enumerate(bodies):
        h = _hash(body)
        if not broken and i < len(slots):
            slot = slots[i]
            if slot.get("hash") == h:
                out.append(slot)
                continue
            try:
                api("PATCH", f"/channels/{cid}/messages/{slot['id']}", body, token=token)
                calls += 1
                out.append({"id": slot["id"], "hash": h})
                continue
            except ApiError as e:
                if e.status != 404:
                    raise
                broken = True               # someone deleted it: post this and the rest again, in order
                for later in slots[i + 1:]:
                    try:
                        api("DELETE", f"/channels/{cid}/messages/{later['id']}", token=token)
                        calls += 1
                    except ApiError:
                        pass
        got = api("POST", f"/channels/{cid}/messages", dict(body, flags=SILENT), token=token) or {}
        calls += 1
        out.append({"id": str(got.get("id") or ""), "hash": h})
    if not broken:
        for extra in slots[len(bodies):]:
            try:
                api("DELETE", f"/channels/{cid}/messages/{extra['id']}", token=token)
                calls += 1
            except ApiError:
                pass
    state["slots"][cid] = out
    return calls


def sync(token=None, api=None, servers=None):
    """Brings Discord in step with the plan. Returns the number of Discord calls made."""
    from core import discordbot
    api = api or discordbot.api
    if not _sync_lock.acquire(blocking=False):
        return 0
    try:
        cfg = load()
        if not cfg["enabled"]:
            return 0
        token = token or discordbot.load()["token"]
        g = guild()
        if not token or not g:
            return 0
        app_id = discordbot._status.get("app_id")
        p = plan(servers, cfg)
        state = {k: json.loads(json.dumps(cfg[k])) for k in ("channels", "categories", "slots")}
        calls, warning = 0, None
        ApiError = discordbot.ApiError
        wanted_ids = set()
        for ak, ch in p["channels"].items():
            for attempt in (1, 2):
                try:
                    cid = _ensure_channel(state, cfg, ak, ch, g, token, api, app_id)
                    wanted_ids.add(cid)
                    calls += _sync_slots(state, cid, [render(i, cfg) for i in ch["items"]], token, api)
                    break
                except ApiError as e:
                    gone = e.status in (403, 404)
                    made = (state["channels"].get(ak) or {}).get("made") and cfg["where"] == "make" \
                        and not cfg["picked"].get(ak)
                    if gone and made and attempt == 1:
                        state["channels"].pop(ak, None)     # deleted in Discord: make it again
                        continue
                    warning = (f"Discord refused the server list in #{ch.get('name')}: {e}. The bot needs to see, "
                               "send and manage messages there" + (", and Manage Channels." if cfg["where"] == "make"
                                                                   else "."))
                    break
                except ListError as e:
                    warning = str(e)
                    break
        # Channels and messages no longer wanted
        for ak, have in list(state["channels"].items()):
            if have["id"] in wanted_ids:
                continue
            calls += _drop(state, have["id"], have.get("made"), token, api)
            state["channels"].pop(ak, None)
        for cid in list(state["slots"]):
            if cid not in wanted_ids:
                calls += _drop(state, cid, False, token, api)
        before = {ak: (c["id"], c.get("servers")) for ak, c in cfg["channels"].items()}
        after = {ak: (c["id"], c.get("servers")) for ak, c in state["channels"].items()}
        with _lock:
            fresh = load()
            fresh.update(state)
            fresh["warning"] = warning
            fresh["last_sync"] = int(time.time())
            _save(fresh)
        if warning:
            _log(f"[DISCORD] {warning}")
        if before != after:
            from core import discordchat          # 1.34: a server's chat follows its list channel
            discordchat.changed()
        return calls
    finally:
        _sync_lock.release()


def _drop(state, cid, made, token, api):
    ApiError = _api_error()
    calls = 0
    if made:
        try:
            api("DELETE", f"/channels/{cid}", token=token)
            calls += 1
        except ApiError:
            pass
    else:
        for slot in state["slots"].get(cid) or []:
            try:
                api("DELETE", f"/channels/{cid}/messages/{slot['id']}", token=token)
                calls += 1
            except ApiError:
                pass
    state["slots"].pop(cid, None)
    return calls


def remove_all(remove_channels=True, token=None, api=None):
    """Turning the list off: the panel's messages go, and with remove_channels the channels and
    categories it made. Nothing it didn't post or make is touched."""
    from core import discordbot
    api = api or discordbot.api
    token = token or discordbot.load()["token"]
    with _sync_lock:
        cfg = load()
        state = {k: cfg[k] for k in ("channels", "categories", "slots")}
        if token:
            made = {c["id"] for c in state["channels"].values() if c.get("made")}
            for cid in list(state["slots"]):
                if not (remove_channels and cid in made):
                    _drop(state, cid, False, token, api)
            if remove_channels:
                for c in state["channels"].values():
                    if c.get("made"):
                        _drop(state, c["id"], True, token, api)
                for cid in state["categories"].values():
                    try:
                        api("DELETE", f"/channels/{cid}", token=token)
                    except discordbot.ApiError:
                        pass
        with _lock:
            fresh = load()
            fresh.update(channels={} if remove_channels else
                         {k: v for k, v in state["channels"].items() if v.get("made")},
                         categories={} if remove_channels else state["categories"], slots={})
            _save(fresh)
    _log("[DISCORD] Removed the Discord server list" + (" and its channels." if remove_channels else "."))
    from core import discordchat                  # 1.34: chat that used a list channel makes its own
    discordchat.changed()


def changed():
    """Something the list shows changed: sync a few seconds from now."""
    _wake.set()


def loop(token, stop, every=SWEEP):
    """Runs with the bot: a sync at start, after each change (debounced) and every `every` seconds."""
    next_sweep = 0
    while not stop.is_set():
        woke = _wake.wait(timeout=max(1.0, min(every, next_sweep - time.time())) if next_sweep else 1.0)
        if stop.is_set():
            return
        if woke:
            stop.wait(DEBOUNCE)
            _wake.clear()
        if woke or time.time() >= next_sweep:
            from core import discordbot
            if discordbot._status.get("state") == "online" and load()["enabled"]:
                try:
                    sync(token)
                except Exception as e:             # noqa: BLE001
                    _log(f"[DISCORD] The server list couldn't be brought up to date: {e}")
            next_sweep = time.time() + every


def channel_for_role(role):
    """A channel the panel made that this role can read (for an invite to land in)."""
    cfg = load()
    for ak, c in cfg["channels"].items():
        if role in ak.split(":")[-1].split(",") or ak.startswith("server:"):
            if ak.startswith("server:"):
                from core import discordaccess
                if role not in discordaccess.roles_for(ak[7:]):
                    continue
            return c["id"]
    return None


def attention():
    cfg = load()
    return [f"Discord server list: {cfg['warning']}"] if cfg["enabled"] and cfg["warning"] else []


def public(cfg=None):
    cfg = cfg or load()
    out = {k: cfg[k] for k in ("enabled", "where", "channel", "picked", "show_address", "show_players", "show_start",
                               "warning", "last_sync", "updated", "updated_by")}
    out["guild_used"] = guild()
    try:
        p = plan(cfg=cfg)
        names = _role_names()
        out["plan"] = [{"key": ak, "name": ch["name"], "category": ch["category"], "roles": ch["roles"],
                        "role_names": [names.get(r, r) for r in ch["roles"] or []],
                        "channel": (cfg["channels"].get(ak) or {}).get("id") or cfg["picked"].get(ak) or "",
                        "servers": [i["server"]["name"] + (f" on {i['server']['where']}" if i["server"].get("where") else "")
                                    for i in ch["items"]]}
                       for ak, ch in sorted(p["channels"].items(), key=lambda x: x[1]["name"])]
        out["skipped"] = p["skipped"]
    except Exception as e:                         # noqa: BLE001
        out["plan"], out["skipped"] = [], []
        out["plan_error"] = str(e)[:200]
    return out


# ---------------------------------------------------------------------------
# Buttons, the Register form, /servers
# ---------------------------------------------------------------------------
def _visitor(d):
    from core import discordbot
    did, name = discordbot._who(d)
    roles = [str(r) for r in (d.get("member") or {}).get("roles") or []]
    return {"kind": "discord", "id": did, "name": name, "member": True, "roles": roles}


def can(key, d, cfg=None):
    """{"see", "start", "stop"} for whoever sent interaction d, on the server with this key."""
    from core import discordaccess, discordbot, joinpage
    admin = discordbot._discord_admin(d)
    visitor = _visitor(d)
    if discordaccess.managed(key):
        ok = admin or discordaccess.may(key, visitor["roles"])
        return {"see": ok, "start": ok, "stop": admin}
    pages = joinpage.load()
    if key not in pages:
        return {"see": False, "start": False, "stop": False}
    pcfg = joinpage.page(key, pages)
    if not pcfg["enabled"]:
        return {"see": False, "start": False, "stop": False}
    if admin:
        return {"see": True, "start": True, "stop": True}
    return joinpage.abilities(pcfg, key, visitor)


def _target(key):
    from core import discordbot
    return next((s for s in discordbot._all_servers() if s["key"] == key), None)


def answer(d, now=None):
    """An INTERACTION_CREATE for the list -> (response, function to run afterwards or None)."""
    from core import discordbot, discordwl
    now = time.time() if now is None else now
    data = d.get("data") or {}
    if str(d.get("guild_id") or "") != guild():
        return discordbot._reply("Use this in the community's Discord server.", True), None
    if d.get("type") == 2:
        # Reading every server (nodes too) can take longer than the 3 seconds Discord waits, so
        # /servers answers "thinking…" at once and fills the private answer in afterwards
        itoken = d.get("token")

        def after():
            from core import discordbot_wl
            try:
                text = servers_answer(d)["data"]["content"]
            except Exception as e:                   # noqa: BLE001
                text = f"The server list can't be read right now ({str(e)[:150]})."
            discordbot_wl._edit(itoken, text)
        return {"type": 5, "data": {"flags": discordbot.EPHEMERAL}}, after
    cid = str(data.get("custom_id") or "")
    verb, _, key = cid[len(PREFIX):].partition(":")
    target = _target(key)
    if not target:
        return discordbot._reply("That server isn't on this panel any more.", True), None
    allowed = can(key, d)
    if verb == "start":
        if not allowed["start"]:
            return discordbot._reply("You don't have a role that may start this server.", True), None
        response, after = discordbot._start(d, discordbot.load(), target, now, ephemeral=True, where="the server list")
        changed()
        return response, after
    if verb == "stop":
        if not allowed["stop"]:
            return discordbot._reply("You don't have a role that may stop this server.", True), None
        return _stop(d, target, now), None
    if verb in ("reg", "regform", "leave"):
        if not allowed["see"]:
            return discordbot._reply("You don't have a role for this server.", True), None
        if not _register_shown(key):
            return discordbot._reply("This server doesn't take names from Discord.", True), None
        edition = target.get("edition") or "Java"
        if verb == "reg":
            bedrock = edition == "Bedrock"
            cfg = discordwl.load()
            did = discordbot._who(d)[0]
            have = discordwl.name_for(cfg["links"].get(did) or {}, key, edition) or ""
            return {"type": 9, "data": {"custom_id": f"{PREFIX}regform:{key}"[:100],
                                        "title": f"Play on {target['name']}"[:45], "components": [
                {"type": 1, "components": [{"type": 4, "custom_id": "name", "style": 1, "required": True,
                                            "label": "Bedrock (Xbox) gamertag" if bedrock else "Java Edition name",
                                            "min_length": 1 if bedrock else 3, "max_length": 16,
                                            "value": have[:16] if have else None,
                                            "placeholder": "Your gamertag" if bedrock else "Steve"}]}]}}, None
        if verb == "leave":
            try:
                discordwl.leave(discordbot._who(d)[0], key)
            except discordwl.WhitelistError as e:
                return discordbot._reply(str(e), True), None
            return discordbot._reply(f"You've left **{target['name']}**. Your name comes off its whitelist. Press "
                                     "Register on its message to play there again.", True), None
        values = {}
        for row in data.get("components") or []:
            for c in row.get("components") or []:
                values[c.get("custom_id")] = str(c.get("value") or "").strip()
        return _register(d, target, edition, values.get("name") or "")
    return discordbot._reply("That button is from an older version of this panel.", True), None


def _register(d, target, edition, name):
    from core import discordbot, discordbot_wl, discordwl
    did, who = discordbot._who(d)
    roles = [str(r) for r in (d.get("member") or {}).get("roles") or []]
    itoken, key = d.get("token"), target["key"]

    def after():
        try:
            link, ok, why = discordwl.register(did, who, key, edition, name, roles=roles,
                                               admin=discordbot._discord_admin(d))
        except discordwl.WhitelistError as e:
            discordbot_wl._edit(itoken, str(e))
            return
        shown = discordwl.name_for(link, key, edition)
        buttons = [(f"{PREFIX}reg:{key}", "Change name", 2), (f"{PREFIX}leave:{key}", "Leave this server", 2)]
        if ok:
            text = f"You're on **{target['name']}**'s whitelist as **{shown}**."
        elif why == "waiting for approval":
            cfg = discordwl.load()
            if discordwl.ask(did, key if discordwl._row(cfg, key)["mode"] == "approval" else "*"):
                discordbot_wl.notify_moderators(did, key if discordwl._row(cfg, key)["mode"] == "approval" else "*")
            text = (f"Registered **{shown}** for **{target['name']}**. A moderator will check your request soon; "
                    "you'll be let in when they approve it.")
        else:
            text = f"Registered **{shown}** for **{target['name']}**, but you can't play there yet ({why})."
        discordbot_wl._edit(itoken, text, discordbot_wl._buttons(buttons))
        changed()

    return {"type": 5, "data": {"flags": discordbot.EPHEMERAL}}, after


def _stop(d, target, now):
    from core import discordbot, joinpage
    key = target["key"]
    s = joinpage.summary(key, fresh=True)
    if s.get("status") != "online":
        return discordbot._reply(f"**{target['name']}** isn't running.", True)
    if target["member"] == "local":
        busy = joinpage._busy(target["name"])
        if busy:
            return discordbot._reply(busy, True)
    with _lock:
        if now - _stops.get(key, 0) < joinpage.STOP_COOLDOWN:
            return discordbot._reply(f"**{target['name']}** is already stopping.", True)
        _stops[key] = now
    did, who = discordbot._who(d)
    _log(f"[DISCORD] discord:{who} ({did}) stopped {target['name']}"
         + ("" if target["member"] == "local" else f" on cluster member {target['where']}") + " from the server list.")

    def run():
        joinpage.stop_server(target["member"], target["name"], f"discord:{who}")
        changed()
    threading.Thread(target=run, name=f"discord-stop-{target['name']}", daemon=True).start()
    changed()
    return discordbot._reply(f"Stopping **{target['name']}**.", True)


def servers_answer(d):
    """/servers: privately, the servers this person may see, with status and address."""
    from core import discordbot, joinpage
    cfg = load()
    p = plan(cfg=cfg)
    lines = []
    for ch in p["channels"].values():
        for item in ch["items"]:
            key = item["server"]["key"]
            got = can(key, d)
            if not got["see"] and not got["start"]:
                continue
            body = render(dict(item, aud=dict(item["aud"], see=got["see"])), cfg)
            e = body["embeds"][0]
            lines.append(f"**{e['title']}**\n{e['description']}")
    if not lines:
        return discordbot._reply("There's no Minecraft server for your roles here yet.", True)
    return discordbot._reply("\n\n".join(lines)[:1900], True)
