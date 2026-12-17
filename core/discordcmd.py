"""Server commands from Discord (1.35): `/mc` runs a few chosen commands on a Minecraft server.

There is no free-text console. `/mc` has fixed subcommands whose values are picked from lists or
checked, and the panel builds the command itself:

    World     gamerule <rule> <value>, difficulty, time set, weather
    Players   gamemode <mode> <player>, kick <player> [reason], whitelist add/remove <player>
    Ops       op <player>, deop <player>

Two checks, both needed (Quentin, 30 Nov 2026):

  1. The server allows the command. Settings per server, with an "Every server" row the others
     follow: Commands from Discord on or off (off by default), which subcommands (World and
     Players on, op and deop off by default), "only these" game rules, which game modes (Creative
     and Spectator off by default), and "Allow op from Discord" (off).
  2. The person may run that group on that server:
       - their Discord account is linked to a panel account (1.28) with `console` (World) or
         `players` (Players) on the server, or is a panel admin (everything; Ops still needs the
         server's Allow op);
       - Discord roles that give panel permissions under Sign in with Discord count the same way;
       - a role row here gives chosen groups on chosen servers (Ops only when ticked);
       - Discord server administrators get nothing by default: no Discord role grants panel admin.

Ops is effectively admin in game, so besides Allow op and an Ops grant: `op` asks for Confirm
within CONFIRM_SECONDS, nobody may op the Minecraft name linked to their own Discord account
unless their linked panel account is an admin, and `op` is refused on a server with online-mode
off (anyone could join as that name). Creative and Spectator also need the role row's tick (or
`players`).

Every command, run or refused, is written to the panel log (and to an audit channel when one is
chosen). Limits: PER_USER a minute per person, PER_SERVER a minute per server, OPS_PER_HOUR op
commands an hour per person. Commands go only to a running server: Java over RCON (when it's set
up; never a restart from here), Bedrock through its console (core.platform), a node's through the
node-only route /api/cluster/discord-command, which checks the command's shape again.

Settings in DATA_DIR/discord-commands.json (0600).
"""
import json
import os
import re
import secrets
import threading
import time
import urllib.parse

from core.settings import DATA_DIR

COMMANDS_FILE = os.path.join(DATA_DIR, "discord-commands.json")
ALL = "*"
PREFIX = "rpc:"
GROUPS = {"gamerule": "world", "difficulty": "world", "time": "world", "weather": "world",
          "gamemode": "players", "kick": "players", "whitelist": "players", "op": "ops", "deop": "ops"}
SUBCOMMANDS = tuple(GROUPS)
DEFAULT_COMMANDS = ("gamerule", "difficulty", "time", "weather", "gamemode", "kick", "whitelist")
GAMEMODES = ("survival", "creative", "adventure", "spectator")
DEFAULT_GAMEMODES = ("survival", "adventure")
DIFFICULTIES = ("peaceful", "easy", "normal", "hard")
TIMES = ("day", "noon", "night", "midnight")
WEATHERS = ("clear", "rain", "thunder")
CONFIRM_SECONDS = 60
PER_USER, PER_SERVER, OPS_PER_HOUR = 10, 30, 3
ID_RE = re.compile(r"^[0-9]{15,22}$")
RULE_RE = re.compile(r"^(?:minecraft:)?([A-Za-z][A-Za-z_]{1,47})$")
VALUE_RE = re.compile(r"^(?:true|false|-?\d{1,6})$")
JAVA_NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,16}$")
GAMERTAG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ]{0,14}[A-Za-z0-9]?$")
REASON_RE = re.compile(r"^[^\"\\§\x00-\x1f\x7f]{1,100}$")
EPHEMERAL = 64

# Game rules renamed in Java 1.21.11 (snake_case): an admin's "only these" matches either name
RULE_ALIASES = [("keep_inventory", "keepinventory"), ("advance_time", "dodaylightcycle"),
                ("advance_weather", "doweathercycle"), ("mob_griefing", "mobgriefing"),
                ("spawn_mobs", "domobspawning"), ("spawn_phantoms", "doinsomnia"),
                ("players_sleeping_percentage", "playerssleepingpercentage"),
                ("immediate_respawn", "doimmediaterespawn"), ("fall_damage", "falldamage"),
                ("fire_damage", "firedamage"), ("drowning_damage", "drowningdamage"),
                ("natural_health_regeneration", "naturalregeneration"),
                ("show_death_messages", "showdeathmessages"), ("show_advancement_messages", "announceadvancements"),
                ("tnt_explodes", "tntexplodes"), ("random_tick_speed", "randomtickspeed"),
                ("respawn_radius", "spawnradius"), ("locator_bar", "locatorbar")]

_lock = threading.RLock()
_pending = {}                       # confirm token -> {"did", "key", "command", "text", "until"}
# 1.38.7: player names for autocomplete. Discord waits 3 seconds for an autocomplete answer, so a
# node's list is asked with a short timeout and kept a little while (a stale list beats none).
PLAYERS_TTL = 20
PLAYERS_TIMEOUT = 2
PLAYERS_DEADLINE = 2.3
_players_cache = {}                 # server key -> (time, [names])
_user_times = {}                    # Discord user id -> [times]
_server_times = {}                  # server key -> [times]
_op_times = {}                      # Discord user id -> [times of op commands]


class CommandError(ValueError):
    """A command or setting that can't be done; the message is safe to show."""


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
def _row_defaults():
    return {"enabled": False, "commands": list(DEFAULT_COMMANDS), "gamerules": [],
            "gamemodes": list(DEFAULT_GAMEMODES), "allow_op": False}


def _defaults():
    return {"servers": {ALL: _row_defaults()},
            "roles": [],                # [{"role", "servers": [keys or "*"], "groups": [...], "creative": bool}]
            "audit_channel": "", "updated": None, "updated_by": None}


def norm_rule(name):
    name = str(name or "").lower().replace("minecraft:", "")
    for new, old in RULE_ALIASES:
        if name in (new, old):
            return old
    return name.replace("_", "")


def _clean_row(r, base):
    out = dict(base)
    if not isinstance(r, dict):
        return out
    if "enabled" in r:
        out["enabled"] = bool(r["enabled"])
    if "allow_op" in r:
        out["allow_op"] = bool(r["allow_op"])
    if "commands" in r:
        if not isinstance(r["commands"], (list, tuple)) or any(c not in GROUPS for c in r["commands"]):
            raise CommandError("Choose the commands from the list.")
        out["commands"] = [c for c in SUBCOMMANDS if c in r["commands"]]
    if "gamemodes" in r:
        if not isinstance(r["gamemodes"], (list, tuple)) or any(m not in GAMEMODES for m in r["gamemodes"]):
            raise CommandError("Choose the game modes from the list.")
        out["gamemodes"] = [m for m in GAMEMODES if m in r["gamemodes"]]
    if "gamerules" in r:
        rules = r["gamerules"]
        if isinstance(rules, str):
            rules = [x for x in re.split(r"[\s,]+", rules) if x]
        if not isinstance(rules, (list, tuple)) or len(rules) > 100:
            raise CommandError("List the game rules separated by commas.")
        clean = []
        for x in rules:
            m = RULE_RE.match(str(x).strip())
            if not m:
                raise CommandError(f"Not a game rule: {str(x)[:50]}")
            if m.group(1) not in clean:
                clean.append(m.group(1))
        out["gamerules"] = clean
    return out


def load():
    out = _defaults()
    try:
        with open(COMMANDS_FILE) as f:
            data = json.load(f)
        if isinstance(data, dict):
            out.update({k: data[k] for k in out if k in data})
    except (OSError, ValueError):
        pass
    servers = out["servers"] if isinstance(out["servers"], dict) else {}
    clean = {}
    for k, r in servers.items():
        try:
            clean[str(k)] = _clean_row(r, _row_defaults())
        except CommandError:
            pass
    clean.setdefault(ALL, _row_defaults())
    out["servers"] = clean
    out["roles"] = [r for r in out["roles"] if isinstance(r, dict) and ID_RE.match(str(r.get("role") or ""))] \
        if isinstance(out["roles"], list) else []
    out["audit_channel"] = out["audit_channel"] if ID_RE.match(str(out["audit_channel"] or "")) else ""
    return out


def _save(cfg):
    os.makedirs(os.path.dirname(COMMANDS_FILE), exist_ok=True)
    tmp = COMMANDS_FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(cfg, f, indent=1)
    os.replace(tmp, COMMANDS_FILE)


def _log(msg):
    try:
        from core import manager
        manager.write_log(msg)
    except Exception:
        pass


def row(key, cfg=None):
    cfg = cfg or load()
    return dict(cfg["servers"].get(key) or cfg["servers"][ALL])


def enabled_anywhere(cfg=None, servers=None):
    cfg = cfg or load()
    if cfg["servers"][ALL]["enabled"]:
        return True
    return any(r["enabled"] for k, r in cfg["servers"].items() if k != ALL)


def save_settings(new, actor="?"):
    """new: {"servers": {key or "*": row or None}, "roles": [...], "audit_channel"}."""
    from core.grants import KEY_RE
    with _lock:
        cfg = load()
        rows = new.get("servers")
        if rows is not None:
            if not isinstance(rows, dict) or len(rows) > 1000:
                raise CommandError("Send the servers as a table.")
            for k, r in rows.items():
                if k != ALL and not KEY_RE.match(str(k)):
                    raise CommandError(f"Not a server: {str(k)[:60]}")
                if r is None:
                    if k != ALL:
                        cfg["servers"].pop(k, None)
                    continue
                base = cfg["servers"].get(k) or (cfg["servers"][ALL] if k != ALL else _row_defaults())
                cfg["servers"][k] = _clean_row(r, base)
        if "roles" in new:
            rows = new["roles"]
            if not isinstance(rows, (list, tuple)) or len(rows) > 50:
                raise CommandError("Use at most 50 role rows.")
            out = []
            for r in rows:
                if not isinstance(r, dict) or not ID_RE.match(str(r.get("role") or "")):
                    raise CommandError("Choose a role for each row.")
                servers = r.get("servers") or [ALL]
                if not isinstance(servers, (list, tuple)) or any(s != ALL and not KEY_RE.match(str(s)) for s in servers):
                    raise CommandError("Choose the servers for each role row.")
                groups = r.get("groups") or []
                if not isinstance(groups, (list, tuple)) or any(g not in ("world", "players", "ops") for g in groups):
                    raise CommandError("Choose World, Players or Ops for each role row.")
                out.append({"role": str(r["role"]), "servers": [ALL] if ALL in servers else list(dict.fromkeys(servers)),
                            "groups": [g for g in ("world", "players", "ops") if g in groups],
                            "creative": bool(r.get("creative"))})
            cfg["roles"] = out
        if "audit_channel" in new:
            ch = str(new["audit_channel"] or "").strip()
            if ch and not ID_RE.match(ch):
                raise CommandError("Choose the audit channel from the list.")
            cfg["audit_channel"] = ch
        cfg["updated"], cfg["updated_by"] = int(time.time()), actor
        _save(cfg)
    _log(f"[DISCORD] {actor} saved Commands from Discord ({describe(cfg)}).")
    try:
        from core import discordbot
        discordbot.refresh_commands()
    except Exception:
        pass
    return public()


def describe(cfg=None):
    cfg = cfg or load()
    on = [k for k, r in cfg["servers"].items() if r["enabled"]]
    if not on:
        return "off"
    ops = [k for k, r in cfg["servers"].items() if r["enabled"] and r["allow_op"]]
    text = "on for " + ("every server" if ALL in on else ", ".join(sorted(on)[:10]))
    if ops:
        text += "; op allowed on " + ("every server" if ALL in ops else ", ".join(sorted(ops)[:10]))
    if cfg["roles"]:
        text += f"; {len(cfg['roles'])} role row" + ("" if len(cfg["roles"]) == 1 else "s")
    return text


def forget_server(key):
    with _lock:
        cfg = load()
        hit = cfg["servers"].pop(key, None) is not None
        for r in cfg["roles"]:
            if key in r["servers"]:
                r["servers"] = [s for s in r["servers"] if s != key]
                hit = True
        cfg["roles"] = [r for r in cfg["roles"] if r["servers"]]
        if hit:
            _save(cfg)


def rename_server(old_key, new_key):
    if old_key == new_key:
        return
    with _lock:
        cfg = load()
        hit = False
        if old_key in cfg["servers"]:
            cfg["servers"][new_key] = cfg["servers"].pop(old_key)
            hit = True
        for r in cfg["roles"]:
            if old_key in r["servers"]:
                r["servers"] = list(dict.fromkeys(new_key if s == old_key else s for s in r["servers"]))
                hit = True
        if hit:
            _save(cfg)


# ---------------------------------------------------------------------------
# Who may run what
# ---------------------------------------------------------------------------
def _linked_account(did):
    """(source, name, role) of the panel account this Discord account is linked to, or None."""
    from core import auth, discordauth
    key = discordauth.linked_account(did)
    if not key or discordauth.blocked(did):
        return None
    src, _, name = str(key).partition(":")
    role = auth.account_role(src, name)
    return (src, name, role) if role else None


def rights(did, roles, key, cfg=None):
    """{"world", "players", "ops", "creative", "admin"} this Discord member has on the server."""
    from core import discordauth, grants
    cfg = cfg or load()
    roles = {str(r) for r in roles or ()}
    out = {"world": False, "players": False, "ops": False, "creative": False, "admin": False}
    acct = _linked_account(did)
    perms = set()
    if acct:
        src, name, role = acct
        if role == "admin":
            out.update(world=True, players=True, ops=True, creative=True, admin=True)
            return out
        perms |= grants.perms_for({"role": role, "source": src, "username": name}, key)
    try:
        dcfg = discordauth.load()
        if dcfg["enabled"] and not discordauth.blocked(did):
            g = discordauth.grants_for(roles, cfg=dcfg)
            perms |= set(g.get(grants.ALL_SERVERS, ())) | set(g.get(key, ()))
    except Exception:                             # noqa: BLE001
        pass
    if "console" in perms:
        out["world"] = True
    if "players" in perms:
        out["players"] = out["creative"] = True
    for r in cfg["roles"]:
        if r["role"] in roles and (ALL in r["servers"] or key in r["servers"]):
            for g in r["groups"]:
                out[g] = True
            out["creative"] = out["creative"] or r["creative"]
    return out


def _gamerule_ok(srow, rule):
    if not srow["gamerules"]:
        return True
    want = norm_rule(rule)
    return any(norm_rule(x) == want for x in srow["gamerules"])


def check(sub, opts, key, did, roles, cfg=None):
    """None when this person may run this subcommand with these options on the server, else why not."""
    cfg = cfg or load()
    srow = row(key, cfg)
    if not srow["enabled"]:
        return "Commands from Discord are off for this server."
    if sub not in srow["commands"]:
        return f"/mc {sub} isn't allowed on this server."
    group = GROUPS[sub]
    if group == "ops" and not srow["allow_op"]:
        return "Op from Discord isn't allowed on this server."
    r = rights(did, roles, key, cfg)
    if not r[group]:
        return {"world": "You may not change this server's world settings from Discord.",
                "players": "You may not manage this server's players from Discord.",
                "ops": "You may not give or take op from Discord."}[group]
    if sub == "gamerule" and not _gamerule_ok(srow, opts.get("rule")):
        return f"The game rule {opts.get('rule')} isn't one this server allows from Discord."
    if sub == "gamemode":
        mode = opts.get("mode")
        if mode not in srow["gamemodes"]:
            return f"{mode.title() if mode else 'That'} mode isn't allowed on this server from Discord."
        if mode in ("creative", "spectator") and not r["creative"]:
            return f"You may not set {mode.title()} mode from Discord."
    if sub == "op" and not r["admin"]:
        mine = _own_names(did)
        if str(opts.get("player") or "").lower() in mine:
            return "You can't op your own Minecraft name from Discord."
    return None


def _own_names(did):
    """The Minecraft names linked to this Discord account (Whitelist by Discord), lower case."""
    from core import discordwl
    link = discordwl.load()["links"].get(str(did)) or {}
    out = set()
    for part in ("java", "bedrock"):
        n = (link.get(part) or {}).get("name")
        if n:
            out.add(str(n).lower())
    for own in (link.get("servers") or {}).values():
        if isinstance(own, dict) and own.get("name"):
            out.add(str(own["name"]).lower())
    return out


# ---------------------------------------------------------------------------
# Building and checking the command text
# ---------------------------------------------------------------------------
def _player(name, java):
    name = str(name or "").strip()
    if java:
        if not JAVA_NAME_RE.match(name):
            raise CommandError("That isn't a Java player name (letters, numbers and _, up to 16).")
        return name
    if not GAMERTAG_RE.match(name):
        raise CommandError("That isn't a gamertag.")
    return f'"{name}"'


def build(sub, opts, java):
    """The console command for a subcommand and its checked options."""
    if sub == "gamerule":
        m = RULE_RE.match(str(opts.get("rule") or "").strip())
        value = str(opts.get("value") or "").strip().lower()
        if not m:
            raise CommandError("Pick a game rule from the list.")
        if not VALUE_RE.match(value):
            raise CommandError("A game rule's value is true, false or a whole number.")
        return f"gamerule {m.group(1)} {value}"
    if sub == "difficulty":
        if opts.get("level") not in DIFFICULTIES:
            raise CommandError("Pick a difficulty.")
        return f"difficulty {opts['level']}"
    if sub == "time":
        if opts.get("value") not in TIMES:
            raise CommandError("Pick a time.")
        return f"time set {opts['value']}"
    if sub == "weather":
        if opts.get("kind") not in WEATHERS:
            raise CommandError("Pick the weather.")
        return f"weather {opts['kind']}"
    if sub == "gamemode":
        if opts.get("mode") not in GAMEMODES:
            raise CommandError("Pick a game mode.")
        return f"gamemode {opts['mode']} {_player(opts.get('player'), java)}"
    if sub == "kick":
        reason = " ".join(str(opts.get("reason") or "").split())
        if reason and not REASON_RE.match(reason):
            raise CommandError("Keep the reason to 100 characters, without quotes or backslashes.")
        return f"kick {_player(opts.get('player'), java)}" + (f" {reason}" if reason else "")
    if sub == "whitelist":
        if opts.get("action") not in ("add", "remove"):
            raise CommandError("Pick add or remove.")
        return f"{'whitelist' if java else 'allowlist'} {opts['action']} {_player(opts.get('player'), java)}"
    if sub in ("op", "deop"):
        return f"{sub} {_player(opts.get('player'), java)}"
    raise CommandError("Unknown command.")


_NAME = r'(?:[A-Za-z0-9_]{1,16}|"[A-Za-z0-9][A-Za-z0-9 ]{0,14}[A-Za-z0-9]?")'
SHAPES = [re.compile(p) for p in (
    r"^gamerule [A-Za-z][A-Za-z_]{1,47} (?:true|false|-?\d{1,6})$",
    r"^difficulty (?:peaceful|easy|normal|hard)$",
    r"^time set (?:day|noon|night|midnight)$",
    r"^weather (?:clear|rain|thunder)$",
    rf"^gamemode (?:survival|creative|adventure|spectator) {_NAME}$",
    rf'^kick {_NAME}(?: [^"\\§\x00-\x1f\x7f]{{1,100}})?$',
    rf"^(?:whitelist|allowlist) (?:add|remove) {_NAME}$",
    rf"^(?:op|deop) {_NAME}$",
)]


def is_allowed_shape(command):
    """True for a command build() could have made, and nothing else (a node checks its master's)."""
    return isinstance(command, str) and len(command) <= 200 and any(p.match(command) for p in SHAPES)


def run_local(server, command):
    """Runs a checked command on a server of this panel -> its answer (Java) or "" (Bedrock).
    Refuses op on a server with online-mode off."""
    from core import discordchat, manager, rcon
    from core.platform import console
    if not is_allowed_shape(command):
        raise CommandError("That command isn't one Discord may run.")
    d, java = discordchat._local(server)
    props = manager.read_properties(d)
    if command.startswith("op ") and str(props.get("online-mode", "true")).lower() == "false":
        raise CommandError("This server has online-mode off, so anyone could join as that name: op from Discord "
                           "is refused here.")
    if not java:
        result = console.send(server, command)
        if result is None or result.returncode != 0:
            raise CommandError("The server's console can't be reached. Is it running?")
        return ""
    port = str(props.get("rcon.port") or "")
    if str(props.get("enable-rcon", "false")).lower() != "true" or not props.get("rcon.password") or not port.isdigit():
        raise CommandError("RCON isn't set up on this server yet: send one message from Live Chat in the panel first.")
    try:
        from core import takeover
        out = rcon.command(takeover.rcon_host(d), int(port), props["rcon.password"], command)
    except rcon.RconError as e:
        raise CommandError(f"RCON didn't answer ({e}). Is the server running?")
    return discordchat.ANSI_RE.sub("", out or "").strip()


def _run(s, command):
    if s["member"] == "local":
        return run_local(s["name"], command)
    from core import cluster, cluster_client
    node = cluster.find_node(s["member"])
    if not node:
        raise CommandError("Its cluster member is gone.")
    try:
        got = cluster_client.call_node(node, "POST",
                                       f"/api/cluster/discord-command/{urllib.parse.quote(s['name'], safe='')}",
                                       {"command": command}, timeout=15) or {}
    except Exception as e:                        # noqa: BLE001
        raise CommandError(str(e)[:200])
    return str(got.get("output") or "")


# ---------------------------------------------------------------------------
# The Discord side
# ---------------------------------------------------------------------------
def _opt_server():
    """Optional (1.35.1): in a server's own channel it is that server. Discord wants optional options last."""
    return {"type": 3, "name": "server", "description": "Which server (not needed in a server's own channel)",
            "required": False, "autocomplete": True}


def _opt_player(desc="The player's name"):
    return {"type": 3, "name": "player", "description": desc, "required": True, "autocomplete": True,
            "max_length": 16}


def _choices(name, desc, values):
    return {"type": 3, "name": name, "description": desc, "required": True,
            "choices": [{"name": v.title(), "value": v} for v in values]}


MC_COMMAND = {
    "name": "mc", "type": 1, "description": "Change a Minecraft server's settings or players",
    "contexts": [0], "integration_types": [0],
    "options": [
        {"type": 1, "name": "gamerule", "description": "Set a game rule", "options": [
            {"type": 3, "name": "rule", "description": "Which game rule", "required": True, "autocomplete": True,
             "max_length": 48},
            {"type": 3, "name": "value", "description": "true, false or a number", "required": True, "max_length": 7},
            _opt_server()]},
        {"type": 1, "name": "difficulty", "description": "Set the difficulty", "options": [
            _choices("level", "The difficulty", DIFFICULTIES), _opt_server()]},
        {"type": 1, "name": "time", "description": "Set the time of day", "options": [
            _choices("value", "The time", TIMES), _opt_server()]},
        {"type": 1, "name": "weather", "description": "Set the weather", "options": [
            _choices("kind", "The weather", WEATHERS), _opt_server()]},
        {"type": 1, "name": "gamemode", "description": "Set a player's game mode", "options": [
            _choices("mode", "The game mode", GAMEMODES), _opt_player(), _opt_server()]},
        {"type": 1, "name": "kick", "description": "Kick a player", "options": [
            _opt_player(),
            {"type": 3, "name": "reason", "description": "Why (they see it)", "required": False, "max_length": 100},
            _opt_server()]},
        {"type": 1, "name": "whitelist", "description": "Add or remove a player on the whitelist", "options": [
            _choices("action", "Add or remove", ("add", "remove")), _opt_player(), _opt_server()]},
        {"type": 1, "name": "op", "description": "Make a player an operator (full rights in game)", "options": [
            _opt_player(), _opt_server()]},
        {"type": 1, "name": "deop", "description": "Take operator rights away", "options": [
            _opt_player(), _opt_server()]},
    ],
}


def _reply(content, components=None, kind=4):
    data = {"content": content[:1900], "allowed_mentions": {"parse": []}, "flags": EPHEMERAL}
    if components is not None:
        data["components"] = components
    return {"type": kind, "data": data}


def _servers():
    from core import discordbot
    return discordbot._all_servers()


def _member(d):
    from core import discordbot
    did, name = discordbot._who(d)
    return did, name, [str(r) for r in (d.get("member") or {}).get("roles") or ()]


def _parse(d):
    """(subcommand, {option: value}, focused option name or None) of a /mc interaction."""
    data = d.get("data") or {}
    subs = [o for o in data.get("options") or [] if isinstance(o, dict) and o.get("type") == 1]
    if not subs:
        return None, {}, None
    sub = subs[0]
    opts, focused = {}, None
    for o in sub.get("options") or []:
        if isinstance(o, dict) and o.get("name"):
            opts[o["name"]] = str(o.get("value") or "")
            if o.get("focused"):
                focused = o["name"]
    return sub.get("name"), opts, focused


def _target(value, servers):
    from core import discordbot
    return discordbot._find(value, servers)


def channel_server(channel_id, servers):
    """The one server a Discord channel belongs to (its chat channel or its server list channel), or None
    for general, admin and shared channels. In that channel /mc needs no server (1.35.1)."""
    from core import discordchat, discordlist
    cid = str(channel_id or "")
    if not cid:
        return None
    try:
        chans = discordchat.channels_of(servers=servers)
        listed = discordlist.load()
    except Exception:                             # noqa: BLE001
        return None
    keys = {k for k, c in chans.items() if c == cid}
    keys |= {s["key"] for s in servers if discordlist.own_channel(s["key"], listed) == cid}
    if len(keys) != 1:
        return None
    return next((s for s in servers if s["key"] == next(iter(keys))), None)


def _resolve(d, opts, servers):
    """(server, error text) for a /mc interaction: the server's own channel decides; elsewhere pick one."""
    here = channel_server(d.get("channel_id"), servers)
    given = _target(opts.get("server"), servers) if opts.get("server") else None
    if here:
        if given and given["key"] != here["key"]:
            return None, (f"This channel is for {here['name']}. To run it on another server, use /mc in the "
                          "general or admin channel.")
        return here, None
    if opts.get("server") and not given:
        return None, "There's no such server here. Pick one from the list."
    if not given:
        return None, "Pick a server, or use /mc in a server's own channel."
    return given, None


def _limited(did, key, op, now):
    with _lock:
        u = [t for t in _user_times.get(did, []) if now - t < 60]
        s = [t for t in _server_times.get(key, []) if now - t < 60]
        o = [t for t in _op_times.get(did, []) if now - t < 3600]
        if len(u) >= PER_USER or len(s) >= PER_SERVER:
            return "Too many commands just now. Try again in a minute."
        if op and len(o) >= OPS_PER_HOUR:
            return "You've changed op a few times this hour. Try again later."
        for store in (_user_times, _server_times, _op_times):
            if len(store) > 5000:
                store.clear()
        _user_times[did] = u + [now]
        _server_times[key] = s + [now]
        if op:
            _op_times[did] = o + [now]
    return None


def _guild_name(d):
    from core import discordbot
    return (discordbot._status["guilds"].get(str(d.get("guild_id"))) or {}).get("name") or str(d.get("guild_id"))


def audit(text, token=None, api=None, cfg=None):
    """One line in the panel log, and in the audit channel when one is chosen. The text is made of
    checked parts only (a cleaned Discord name, a command of an allowed shape, server names)."""
    from core import discordbot
    _log("[DISCORD] " + text)
    cfg = cfg or load()
    if not cfg["audit_channel"]:
        return
    try:
        (api or discordbot.api)("POST", f"/channels/{cfg['audit_channel']}/messages",
                                {"content": text[:1900], "allowed_mentions": {"parse": []}, "flags": 4},
                                token=token or discordbot.load()["token"])
    except Exception:                             # noqa: BLE001
        pass


def answer(d, now=None, api=None):
    """An INTERACTION_CREATE for /mc (or its Confirm button) -> (response, function afterwards or None)."""
    from core import discordaccess, discordbot
    now = time.time() if now is None else now
    data = d.get("data") or {}
    if str(d.get("guild_id") or "") != discordaccess.guild():
        return _reply("Use /mc in the community's Discord server."), None
    did, who, roles = _member(d)
    if d.get("type") == 3:
        return _confirmed(d, did, who, now, api)
    sub, opts, focused = _parse(d)
    cfg = load()
    servers = _servers()
    if d.get("type") == 4:
        return {"type": 8, "data": {"choices": _autocomplete(sub, opts, focused, did, roles, servers, cfg,
                                                             channel_server(d.get("channel_id"), servers))}}, None
    if sub not in GROUPS:
        return _reply("Pick one of /mc's commands."), None
    target, why_not = _resolve(d, opts, servers)
    if why_not:
        return _reply(why_not), None
    key = target["key"]
    java = target.get("edition") != "Bedrock"
    try:
        command = build(sub, opts, java)
    except CommandError as e:
        return _reply(str(e)), None
    where = target["name"] + (f" on {target['where']}" if target.get("where") else "")
    why = check(sub, opts, key, did, roles, cfg)
    if why:
        audit(f"discord:{who} ({did}) was refused `{command}` on {where} ({_guild_name(d)}): {why}", api=api, cfg=cfg)
        return _reply(why), None
    if sub == "op":
        tok = secrets.token_urlsafe(12)
        with _lock:
            for t in [t for t, p in _pending.items() if p["until"] < now]:
                _pending.pop(t, None)
            _pending[tok] = {"did": did, "key": key, "command": command, "until": now + CONFIRM_SECONDS,
                             "where": where}
        return _reply(f"**Op {opts['player']} on {where}?** An operator can run every command in game, give "
                      f"themselves anything and op others. Press Confirm within {CONFIRM_SECONDS} seconds.",
                      [{"type": 1, "components": [
                          {"type": 2, "style": 4, "label": "Confirm op", "custom_id": f"{PREFIX}confirm:{tok}"},
                          {"type": 2, "style": 2, "label": "Cancel", "custom_id": f"{PREFIX}cancel:{tok}"}]}]), None
    return _execute(d, did, who, target, command, now, api)


def _execute(d, did, who, target, command, now, api, update=False):
    from core import discordbot, joinpage
    where = target["name"] + (f" on {target['where']}" if target.get("where") else "")
    limited = _limited(did, target["key"], command.startswith(("op ", "deop ")), now)
    if limited:
        return _reply(limited, [] if update else None, 7 if update else 4), None
    try:
        status = joinpage.summary(target["key"]).get("status")
    except Exception:                             # noqa: BLE001
        status = None
    if status != "online":
        return _reply(f"**{where}** isn't running, so there's nothing to change right now.",
                      [] if update else None, 7 if update else 4), None
    itoken = d.get("token")
    guild = _guild_name(d)

    def after():
        try:
            out = _run(target, command)
        except CommandError as e:
            audit(f"discord:{who} ({did}) ran `{command}` on {where} ({guild}), which failed: {e}", api=api)
            _edit(itoken, f"`{command}` didn't run on **{where}**: {e}", api)
            return
        audit(f"discord:{who} ({did}) ran `{command}` on {where} ({guild}).", api=api)
        _edit(itoken, f"Ran `{command}` on **{where}**." + (f"\n> {out[:500]}" if out else ""), api)

    # Deferred (RCON can take longer than the 3 seconds Discord waits); the answer is edited in after()
    if update:
        return {"type": 7, "data": {"content": f"Running `{command}` on **{where}**…", "components": [],
                                    "allowed_mentions": {"parse": []}}}, after
    return {"type": 5, "data": {"flags": EPHEMERAL}}, after


def _edit(itoken, content, api=None):
    from core import discordbot
    app_id = discordbot._status.get("app_id")
    if not itoken or not app_id:
        return
    try:
        (api or discordbot.api)("PATCH", f"/webhooks/{app_id}/{itoken}/messages/@original",
                                {"content": content[:1900], "allowed_mentions": {"parse": []}, "components": []})
    except Exception as e:                        # noqa: BLE001
        _log(f"[DISCORD] Couldn't update the /mc answer: {e}")


def _confirmed(d, did, who, now, api):
    cid = str((d.get("data") or {}).get("custom_id") or "")
    verb, _, tok = cid[len(PREFIX):].partition(":")
    with _lock:
        p = _pending.get(tok)
        if not p or p["did"] != did:
            return _reply("That button isn't yours, or it's gone.", None), None
        _pending.pop(tok, None)
    if verb == "cancel":
        return {"type": 7, "data": {"content": "Cancelled. Nothing changed.", "components": []}}, None
    if p["until"] < now:
        return {"type": 7, "data": {"content": "That took too long, so nothing changed. Run /mc op again.",
                                    "components": []}}, None
    target = next((s for s in _servers() if s["key"] == p["key"]), None)
    if not target:
        return {"type": 7, "data": {"content": "That server isn't on this panel any more.", "components": []}}, None
    # The rules may have changed in the last minute: check again with the presser's roles now
    sub, _, player = p["command"].partition(" ")
    why = check(sub, {"player": player.strip('"')}, p["key"], did,
                [str(r) for r in (d.get("member") or {}).get("roles") or ()])
    if why:
        return {"type": 7, "data": {"content": why, "components": []}}, None
    return _execute(d, did, who, target, p["command"], now, api, update=True)


def _autocomplete(sub, opts, focused, did, roles, servers, cfg, here=None):
    from core import discordbot
    typed = str(opts.get(focused) or "").lower()
    if focused == "server":
        group = GROUPS.get(sub)
        out = []
        for s in servers:
            if here and s["key"] != here["key"]:
                continue
            r = row(s["key"], cfg)
            if not r["enabled"] or sub not in r["commands"]:
                continue
            if group and not rights(did, roles, s["key"], cfg)[group]:
                continue
            if typed in s["name"].lower() or typed in (s.get("where") or "").lower():
                out.append({"name": discordbot._label(s), "value": s["key"]})
        return out[:25]
    target = here or _target(opts.get("server"), servers)
    if focused == "rule":
        java = not target or target.get("edition") != "Bedrock"
        names = _gamerule_names(java)
        if target:
            srow = row(target["key"], cfg)
            names = [n for n in names if _gamerule_ok(srow, n)] or list(srow["gamerules"])
        return [{"name": n, "value": n} for n in names if typed in n.lower()][:25]
    if focused == "player":
        if target:
            names = _players(target)
        else:
            # A general channel: the player is asked before the (optional, last) server, so offer the
            # players of every server this member may run this command on (1.38.7)
            group = GROUPS.get(sub)
            mine = []
            for s in servers:
                r = row(s["key"], cfg)
                if r["enabled"] and sub in r["commands"] and (not group or rights(did, roles, s["key"], cfg)[group]):
                    mine.append(s)
            names = _players_of(mine)
        return [{"name": n, "value": n} for n in names if typed in n.lower()][:25]
    return []


def _gamerule_names(java):
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static",
                               "commands.json")) as f:
            lists = json.load(f)["lists"]
    except (OSError, ValueError, KeyError):
        return []
    if not java:
        return list(lists.get("gamerules_bedrock") or [])
    return list(dict.fromkeys((lists.get("gamerules_java") or []) + (lists.get("gamerules_java_old") or [])))


def _players(target, now=None):
    """Online players first, then players seen before."""
    online, known = _player_lists(target, now)
    return online + known


def _player_lists(target, now=None):
    """(online, seen before) of one server. A node's server is asked through the cluster (its Live
    Chat suggestions route): 1.35 returned nothing for them, so /mc offered no names (1.38.7)."""
    try:
        if target["member"] == "local":
            from core import chatassist, moderation
            online, _ = moderation.online(target["name"])
            return list(online), chatassist.known_players(target["name"], online)
        return _node_players(target, now)
    except Exception:                             # noqa: BLE001
        return [], []


def _clean_names(values, skip):
    out = []
    for n in values or ():
        n = str(n or "").strip()
        if (JAVA_NAME_RE.match(n) or GAMERTAG_RE.match(n)) and n.lower() not in skip:
            skip.add(n.lower())
            out.append(n)
    return out


def _node_players(target, now=None):
    now = time.time() if now is None else now
    key = target["key"]
    with _lock:
        hit = _players_cache.get(key)
    if hit and now - hit[0] < PLAYERS_TTL:
        return list(hit[1]), list(hit[2])
    from core import cluster, cluster_client
    node = cluster.find_node(target["member"])
    if not node:
        return [], []
    try:
        got = cluster_client.call_node(node, "GET",
                                       f"/api/servers/{urllib.parse.quote(target['name'], safe='')}/chat/assist",
                                       timeout=PLAYERS_TIMEOUT, role="admin") or {}
    except Exception:                             # noqa: BLE001
        return (list(hit[1]), list(hit[2])) if hit else ([], [])
    if not isinstance(got, dict):
        got = {}
    seen = set()
    online = _clean_names(got.get("online"), seen)
    known = _clean_names(got.get("known"), seen)
    with _lock:
        if len(_players_cache) > 500:
            _players_cache.clear()
        _players_cache[key] = (now, online, known)
    return list(online), list(known)


def _players_of(targets):
    """Names from several servers at once (online on any of them first), within the time Discord
    gives an autocomplete answer; a server that is too slow is left out."""
    if not targets:
        return []
    from concurrent.futures import ThreadPoolExecutor, wait
    pool = ThreadPoolExecutor(max_workers=min(8, len(targets)))
    try:
        futures = [pool.submit(_player_lists, t) for t in targets]
        wait(futures, timeout=PLAYERS_DEADLINE)
    finally:
        pool.shutdown(wait=False)
    lists = [f.result() if f.done() else ([], []) for f in futures]
    seen = set()
    online = _clean_names([n for o, _ in lists for n in o], seen)
    return online + _clean_names([n for _, k in lists for n in k], seen)


# ---------------------------------------------------------------------------
# What the settings card shows
# ---------------------------------------------------------------------------
def public(cfg=None):
    cfg = cfg or load()
    try:
        servers = _servers()
    except Exception:                             # noqa: BLE001
        servers = []
    rows = [{"key": s["key"], "name": s["name"], "where": s["where"], "edition": s["edition"],
             "own": s["key"] in cfg["servers"], "row": row(s["key"], cfg)} for s in servers]
    return {"every": cfg["servers"][ALL], "servers": rows, "roles": cfg["roles"],
            "audit_channel": cfg["audit_channel"], "commands": list(SUBCOMMANDS), "groups": GROUPS,
            "gamemodes": list(GAMEMODES), "updated": cfg["updated"], "updated_by": cfg["updated_by"]}
