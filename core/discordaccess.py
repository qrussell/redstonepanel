"""Discord access (1.32): which Discord roles open each server.

An admin organises players by Discord role, with or without join pages:

    Member role    one community role; with "Member opens every server" it opens all of them
    groups         a name, a role and the servers that role opens (Ages 10-16, Adults); a server
                   may be in several groups
    server roles   a role of a server's own (minecraft-java) that opens only that server

A server is open to its own role, plus the roles of its groups, plus Member when Member opens it
(the server's own Member tick, else the panel-wide switch). That one answer is used by:

  - the Discord server list (core/discordlist.py): each listed server gets its own channel that
    only those roles can open, with its message, Register and Start;
  - Whitelist by Discord (core/discordwl.py): the server's rule is "These roles" with them, or
    "Moderator approval" when the server is moderated;
  - join pages set to "Same as Discord access" (core/joinpage.py);
  - invites: a trusted invite per role (made here, kept in Whitelist by Discord's invite table) and
    the server's invite on its join page.

Nothing is copied into those settings: they ask here each time, so a change applies everywhere at
once and turning Discord access off leaves them as they were. Roles the panel made are never
deleted by it. The panel never knows anyone's age: roles are given by moderators and invites.

Settings in DATA_DIR/discord-access.json (0600).
"""
import json
import os
import re
import threading
import time

from core.settings import DATA_DIR

ACCESS_FILE = os.path.join(DATA_DIR, "discord-access.json")
ID_RE = re.compile(r"^[0-9]{15,22}$")
from core.grants import KEY_RE as _GRANT_KEY      # server keys as in 1.18 grants (never "*" here)
GROUPS_MAX = 50
SERVERS_MAX = 500
NAME_MAX = 60
ROLE_NAME_RE = re.compile(r"^[^@#:`]{1,90}$")

_lock = threading.RLock()


class AccessError(ValueError):
    """A change that can't be made; the message is safe to show."""


def _defaults():
    return {"enabled": False, "member_role": "", "member_all": True,
            "groups": [],               # [{"id", "name", "role", "servers": [keys]}]
            "servers": {},              # key -> {"role", "member": None|bool, "listed": bool, "approval": bool}
            "invites": {},              # role id -> invite code the panel made for it
            "updated": None, "updated_by": None}


def load():
    out = _defaults()
    try:
        with open(ACCESS_FILE) as f:
            data = json.load(f)
        if isinstance(data, dict):
            out.update({k: data[k] for k in out if k in data})
    except (OSError, ValueError):
        pass
    out["enabled"] = bool(out["enabled"])
    out["member_all"] = bool(out["member_all"])
    out["member_role"] = str(out["member_role"] or "") if ID_RE.match(str(out["member_role"] or "")) else ""
    out["groups"] = [g for g in out["groups"] if isinstance(g, dict)] if isinstance(out["groups"], list) else []
    out["servers"] = {k: v for k, v in out["servers"].items() if isinstance(v, dict)} \
        if isinstance(out["servers"], dict) else {}
    out["invites"] = out["invites"] if isinstance(out["invites"], dict) else {}
    return out


def _save(cfg):
    os.makedirs(os.path.dirname(ACCESS_FILE), exist_ok=True)
    tmp = ACCESS_FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(cfg, f, indent=1)
    os.replace(tmp, ACCESS_FILE)


def _log(msg):
    try:
        from core import manager
        manager.write_log(msg)
    except Exception:
        pass


def guild():
    """The community's Discord server: Whitelist by Discord's (else Sign in with Discord's), else
    the only Discord server the bot answers in."""
    from core import discordbot, discordwl
    g = discordwl.guild()
    if g:
        return g
    guilds = discordbot.load()["guilds"]
    if len(guilds) == 1:
        return guilds[0]
    if not guilds:                                 # none ticked: the only Discord server the bot is in
        joined = list(discordbot._status.get("guilds") or {})
        return joined[0] if len(joined) == 1 else ""
    return ""


# ---------------------------------------------------------------------------
# The answer: which roles open a server
# ---------------------------------------------------------------------------
def _server(cfg, key):
    return cfg["servers"].get(key) or {}


def member_opens(cfg, key):
    s = _server(cfg, key)
    return bool(cfg["member_role"]) and (s["member"] if isinstance(s.get("member"), bool) else cfg["member_all"])


def groups_of(key, cfg=None):
    cfg = cfg or load()
    return [g for g in cfg["groups"] if key in (g.get("servers") or ())]


def roles_for(key, cfg=None):
    """The role IDs that open this server, in a fixed order: its own, its groups', Member."""
    cfg = cfg or load()
    if not cfg["enabled"]:
        return []
    out = []
    own = _server(cfg, key).get("role") or ""
    if own:
        out.append(own)
    for g in groups_of(key, cfg):
        if g.get("role") and g["role"] not in out:
            out.append(g["role"])
    if member_opens(cfg, key) and cfg["member_role"] not in out:
        out.append(cfg["member_role"])
    return out


def managed(key, cfg=None):
    """True when Discord access decides who may open this server."""
    return bool(roles_for(key, cfg))


def listed(key, cfg=None):
    cfg = cfg or load()
    return managed(key, cfg) and _server(cfg, key).get("listed", True) is not False


def may(key, roles, is_admin=False, cfg=None):
    """May someone with these Discord roles open this server? Discord administrators always may."""
    if is_admin:
        return managed(key, cfg)
    return bool(set(map(str, roles or ())) & set(roles_for(key, cfg)))


def wl_row(key, cfg=None):
    """Whitelist by Discord's rule for a server Discord access decides, else None."""
    cfg = cfg or load()
    roles = roles_for(key, cfg)
    if not roles:
        return None
    if _server(cfg, key).get("approval"):
        return {"mode": "approval", "roles": [], "skip": [], "from_access": True}
    return {"mode": "roles", "roles": roles, "skip": [], "from_access": True}


def invite_for(key, cfg=None):
    """The invite that brings someone in with a role that opens this server: its own role's, else
    its first group's, else Member's. '' when the panel made none."""
    cfg = cfg or load()
    own = _server(cfg, key).get("role")
    order = ([own] if own else []) + [g.get("role") for g in groups_of(key, cfg) if g.get("role")] \
        + ([cfg["member_role"]] if member_opens(cfg, key) else [])
    for role in order:
        if cfg["invites"].get(role):
            return cfg["invites"][role]
    return ""


def category_of(key, cfg=None):
    """The Discord category a listed server's channel goes in: its group's name when it's in
    exactly one group, else "Minecraft servers"."""
    gs = groups_of(key, cfg)
    return gs[0]["name"] if len(gs) == 1 else "Minecraft servers"


# ---------------------------------------------------------------------------
# Saving
# ---------------------------------------------------------------------------
def _id(value, what):
    value = str(value or "").strip()
    if value and not ID_RE.match(value):
        raise AccessError(f"Not a Discord {what} ID: {value[:40]}")
    return value


def _key(value):
    value = str(value or "").strip()
    if value == "*" or not _GRANT_KEY.match(value):
        raise AccessError(f"Not a server: {value[:60]}")
    return value


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "group"


def save_settings(new, actor="?"):
    with _lock:
        cfg = load()
        if "enabled" in new:
            cfg["enabled"] = bool(new["enabled"])
        if "member_role" in new:
            cfg["member_role"] = _id(new["member_role"], "role")
        if "member_all" in new:
            cfg["member_all"] = bool(new["member_all"])
        if "groups" in new:
            rows = new["groups"]
            if not isinstance(rows, (list, tuple)) or len(rows) > GROUPS_MAX:
                raise AccessError(f"Use at most {GROUPS_MAX} groups.")
            groups, ids = [], set()
            for g in rows:
                if not isinstance(g, dict):
                    raise AccessError("Each group needs a name.")
                name = " ".join(str(g.get("name") or "").split())[:NAME_MAX]
                if not name:
                    raise AccessError("Each group needs a name.")
                role = _id(g.get("role"), "role")
                if not role:
                    raise AccessError(f"Choose a role for the group {name}.")
                gid = _slug(name)
                while gid in ids:
                    gid += "-2"
                ids.add(gid)
                servers = [_key(k) for k in (g.get("servers") or [])][:SERVERS_MAX]
                groups.append({"id": gid, "name": name, "role": role, "servers": list(dict.fromkeys(servers))})
            cfg["groups"] = groups
        if "servers" in new:
            rows = new["servers"]
            if not isinstance(rows, dict) or len(rows) > SERVERS_MAX:
                raise AccessError("Send the servers as a table.")
            servers = {}
            for k, s in rows.items():
                k = _key(k)
                if not isinstance(s, dict):
                    continue
                member = s.get("member")
                row = {"role": _id(s.get("role"), "role"),
                       "member": member if isinstance(member, bool) else None,
                       "listed": s.get("listed", True) is not False, "approval": bool(s.get("approval"))}
                if row["role"] or row["member"] is not None or not row["listed"] or row["approval"]:
                    servers[k] = row
            cfg["servers"] = servers
        if cfg["enabled"] and not cfg["member_role"] and not cfg["groups"] \
                and not any(s.get("role") for s in cfg["servers"].values()):
            raise AccessError("Choose a Member role, a group or a server role first.")
        cfg["updated"], cfg["updated_by"] = int(time.time()), actor
        _save(cfg)
    _log(f"[DISCORD] {actor} saved Discord access ({describe(cfg)}).")
    _changed()
    return public()


def describe(cfg):
    if not cfg["enabled"]:
        return "off"
    parts = []
    if cfg["member_role"]:
        parts.append("Member opens every server" if cfg["member_all"] else "a Member role")
    if cfg["groups"]:
        parts.append(f"{len(cfg['groups'])} group" + ("" if len(cfg["groups"]) == 1 else "s"))
    own = sum(1 for s in cfg["servers"].values() if s.get("role"))
    if own:
        parts.append(f"{own} server role" + ("" if own == 1 else "s"))
    return "on, " + ", ".join(parts) if parts else "on"


def _changed():
    """Everything that follows Discord access catches up: the server list and the whitelists."""
    try:
        from core import discordlist
        discordlist.changed()
    except Exception:
        pass
    try:
        from core import discordwl
        discordwl._after_change()
    except Exception:
        pass
    try:                                           # 1.34: chat channels follow the same roles
        from core import discordchat
        discordchat.changed()
    except Exception:
        pass


def forget_server(key):
    with _lock:
        cfg = load()
        changed = cfg["servers"].pop(key, None) is not None
        for g in cfg["groups"]:
            if key in (g.get("servers") or ()):
                g["servers"] = [k for k in g["servers"] if k != key]
                changed = True
        if changed:
            _save(cfg)


def rename_server(old_key, new_key):
    if old_key == new_key:
        return
    with _lock:
        cfg = load()
        changed = False
        if old_key in cfg["servers"]:
            cfg["servers"][new_key] = cfg["servers"].pop(old_key)
            changed = True
        for g in cfg["groups"]:
            if old_key in (g.get("servers") or ()):
                g["servers"] = list(dict.fromkeys(new_key if k == old_key else k for k in g["servers"]))
                changed = True
        if changed:
            _save(cfg)


# ---------------------------------------------------------------------------
# Talking to Discord: making roles and invites, checking the bot's place
# ---------------------------------------------------------------------------
def _bot():
    from core import discordbot
    cfg = discordbot.load()
    if not cfg["token"] or discordbot._status.get("state") != "online":
        raise AccessError("The Discord bot isn't connected. Set it up under Discord bot first.")
    return discordbot, cfg["token"]


def make_role(name, actor="?"):
    """Makes a role in the community's Discord server -> {"id", "name"}. It gives no Discord
    permissions and can't be mentioned by everyone."""
    name = " ".join(str(name or "").split())[:90]
    if not ROLE_NAME_RE.match(name):
        raise AccessError("Give the role a name (no @, #, : or `).")
    discordbot, token = _bot()
    g = guild()
    if not g:
        raise AccessError("Choose your community's Discord server under Whitelist by Discord or Sign in with Discord.")
    try:
        got = discordbot.api("POST", f"/guilds/{g}/roles", {"name": name, "permissions": "0", "mentionable": False,
                                                           "hoist": False}, token=token) or {}
    except discordbot.ApiError as e:
        raise AccessError(f"Discord didn't make the role: {e}. The bot needs Manage Roles.")
    rid = str(got.get("id") or "")
    if not ID_RE.match(rid):
        raise AccessError("Discord didn't say which role it made.")
    with discordbot._lock:
        gs = discordbot._status["guilds"].get(g)
        if gs is not None and not any(r["id"] == rid for r in gs.get("roles") or []):
            gs.setdefault("roles", []).append({"id": rid, "name": name})
    _log(f"[DISCORD] {actor} made the Discord role {name} ({rid}).")
    return {"id": rid, "name": name}


def make_invite(role, actor="?", channel=None):
    """A trusted invite (never expires) that gives `role`, kept in Whitelist by Discord's invite
    table, so people who join through it skip approval and get the role. -> its code."""
    role = _id(role, "role")
    if not role:
        raise AccessError("Choose the role the invite gives.")
    discordbot, token = _bot()
    g = guild()
    if not g:
        raise AccessError("Choose your community's Discord server first.")
    if not channel:
        try:
            from core import discordlist
            channel = discordlist.channel_for_role(role)
        except Exception:
            channel = None
    if not channel:
        try:
            chans = discordbot.api("GET", f"/guilds/{g}/channels", token=token) or []
        except discordbot.ApiError as e:
            raise AccessError(f"Discord didn't list the channels: {e}")
        text = [c for c in chans if isinstance(c, dict) and c.get("type") == 0]
        if not text:
            raise AccessError("The Discord server has no text channel for an invite.")
        channel = str(sorted(text, key=lambda c: int(c.get("position") or 0))[0]["id"])
    try:
        got = discordbot.api("POST", f"/channels/{channel}/invites", {"max_age": 0, "max_uses": 0, "unique": True},
                             token=token) or {}
    except discordbot.ApiError as e:
        raise AccessError(f"Discord didn't make the invite: {e}. The bot needs Create Invite.")
    code = str(got.get("code") or "")
    from core import discordwl
    if not discordwl.INVITE_RE.match(code):
        raise AccessError("Discord didn't say which invite it made.")
    # 1.36: an Auto member invite link (the whitelist and per-role fields below stay for 1.35)
    from core import discordinvites
    try:
        rname = next((r["name"] for r in (discordbot._status.get("guilds", {}).get(g) or {}).get("roles") or []
                      if r["id"] == role), "") or "role"
        discordinvites.add_link(code, {"name": f"{rname} invite", "type": "auto", "give": [role]}, actor, True,
                                channel)
    except discordinvites.InviteError as e:
        _log(f"[DISCORD] The invite {code} isn't an invite link: {e}")
    with discordwl._lock:
        wl = discordwl.load()
        wl["invites"][code] = {"trust": "trusted", "role": role, "label": "made by Discord access"}
        discordwl._save(wl)
    with _lock:
        cfg = load()
        cfg["invites"][role] = code
        _save(cfg)
    _log(f"[DISCORD] {actor} made a trusted invite {code} that gives the role {role}.")
    _changed()
    return code


def role_problems(token=None, g=None):
    """Roles the bot can't give because they sit at or above its own highest role: [{id, name}]."""
    from core import discordbot
    cfg = load()
    token = token or discordbot.load()["token"]
    g = g or guild()
    app_id = discordbot._status.get("app_id")
    wanted = {cfg["member_role"]} | {x["role"] for x in cfg["groups"]} | {s["role"] for s in cfg["servers"].values()}
    wanted.discard("")
    if not wanted or not token or not g or not app_id:
        return []
    try:
        roles = discordbot.api("GET", f"/guilds/{g}/roles", token=token) or []
        me = discordbot.api("GET", f"/guilds/{g}/members/{app_id}", token=token) or {}
    except discordbot.ApiError:
        return []
    pos = {str(r.get("id")): int(r.get("position") or 0) for r in roles if isinstance(r, dict)}
    names = {str(r.get("id")): str(r.get("name") or "") for r in roles if isinstance(r, dict)}
    top = max([pos.get(str(r), 0) for r in me.get("roles") or []] or [0])
    return [{"id": r, "name": names.get(r, r)} for r in sorted(wanted) if r in pos and pos[r] >= top]


def public(cfg=None):
    cfg = cfg or load()
    out = {k: cfg[k] for k in ("enabled", "member_role", "member_all", "groups", "servers", "invites",
                               "updated", "updated_by")}
    out["guild_used"] = guild()
    try:
        from core import discordbot
        out["servers_known"] = [{"key": s["key"], "name": s["name"], "where": s["where"], "edition": s["edition"],
                                 "roles": roles_for(s["key"], cfg), "invite": invite_for(s["key"], cfg),
                                 "category": category_of(s["key"], cfg)}
                                for s in discordbot._all_servers()]
    except Exception:
        out["servers_known"] = []
    return out
