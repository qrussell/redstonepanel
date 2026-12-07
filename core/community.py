"""Community page (1.38): one public page for the whole community, served by the join site.

The join pages tell a player how to join one server. The Community page is the front door for
the community as a whole: a welcome, the servers with their status and addresses, a button to the
community's Discord, the rules, a few questions and answers, and (when the admin turns it on) the
latest announcements from a channel of the community's Discord.

Public: GET /join/_community on the join site (core/joinsite.py), and "/" when the admin made it
the home page. The page is built from the saved settings below plus the join pages that are on
and open to anyone; nothing else leaves the machine. Every text is escaped when drawn: there is
no HTML, script or style an admin can put on the page.

Settings: DATA_DIR/community.json. Announcements are read-only: the panel's own Discord bot reads
the newest messages of one channel the admin picked and keeps them for ANNOUNCE_TTL seconds.
"""
import json
import os
import re
import threading
import time

from core import manager

DATA_FILE = "community.json"
LOGO_MODES = {"default": "The redstone mark", "image": "My own logo (upload it below)", "text": "Text only: the name, styled"}
LOGO_MAX = 400 * 1024
LOGO_FILE = "community-logo"
LAYOUTS = {"auto": "Grid, as many columns as fit", "grid-1": "Grid, 1 column", "grid-2": "Grid, 2 columns",
           "grid-3": "Grid, 3 columns", "grid-4": "Grid, 4 columns", "list": "List, one row per server"}
TEMPLATES = {
    "redstone": "Redstone: dark, with a red glow",
    "clean": "Clean: light and plain (dark on phones set to dark)",
    "compact": "Compact: one narrow column, no big header",
}
ACCENTS = {"red": "Red", "green": "Green", "blue": "Blue", "gold": "Gold", "purple": "Purple"}
RULES_MAX, RULE_LEN = 20, 300
FAQ_MAX, FAQ_Q, FAQ_A = 12, 150, 600
NAME_LEN, TAGLINE_LEN, WELCOME_LEN = 60, 160, 1200
ANNOUNCE_TTL = 120
ANNOUNCE_MAX = 10
DISCORD_RE = re.compile(r"^https://(discord\.gg|discord\.com/invite|discordapp\.com/invite)/[A-Za-z0-9-]{2,40}$")
LINK_RE = re.compile(r"^(custom|[A-Za-z0-9_-]{1,40})$")
ID_RE = re.compile(r"^[0-9]{5,25}$")


class CommunityError(Exception):
    """A setting that can't be saved (message is safe to show)."""


DEFAULTS = {
    "enabled": False, "home": False, "template": "redstone", "accent": "red",
    "name": "", "tagline": "", "welcome": "", "connect_note": "",
    "show_servers": True, "servers": [], "show_addresses": True, "servers_layout": "auto",
    "show_discord": True, "discord_url": "",
    # 1.38.8: the Join our Discord button's invite, picked like a join page's: "" = the first join
    # page's server button, "custom" = discord_url, else an invite link id (Discord access)
    "discord_link": "",
    "show_steps": True,
    "show_rules": True, "rules": [],
    "show_faq": True, "faq": [],
    "show_announcements": False, "announce_channel": "", "announce_count": 3,
    "show_referral": True, "logo_mode": "default", "logo_show_name": True,
    # 1.38.6: the ONE address of the page (a host name, any domain); '' = the join pages' own address
    "address": "",
    # 1.38: a website of your own (GitHub Pages, any static host) that reads the page's summary
    "site_origins": [],
    "snapshot_on": False, "snapshot_url": "", "snapshot_branch": "main", "snapshot_path": "community.json",
    "snapshot_user": "oauth2",
}
ORIGIN_RE = re.compile(r"^https://[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?(:[0-9]{1,5})?$")
GIT_URL_RE = re.compile(r"^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?/[A-Za-z0-9._~/-]{1,200}$")
BRANCH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$")
FILE_RE = re.compile(r"^[A-Za-z0-9._-][A-Za-z0-9._/-]{0,119}\.json$")
USER_RE = re.compile(r"^[A-Za-z0-9._-]{1,60}$")


def _path():
    return os.path.join(manager.DATA_DIR, DATA_FILE)


def _text(value, limit, what, multiline=False):
    s = str(value if value is not None else "").replace("\r", "")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", s)
    if not multiline:
        s = " ".join(s.split())
    s = s.strip()
    if len(s) > limit:
        raise CommunityError(f"{what} is too long (up to {limit} characters).")
    return s


def clean(new, old=None):
    """The settings the admin sent -> a complete, checked settings dict. Fields left out keep
    their old value."""
    cfg = dict(DEFAULTS)
    cfg.update({k: v for k, v in (old or {}).items() if k in DEFAULTS})
    new = new if isinstance(new, dict) else {}
    for k in ("enabled", "home", "show_servers", "show_addresses", "show_discord", "show_steps",
              "show_rules", "show_faq", "show_announcements", "show_referral", "logo_show_name"):
        if k in new:
            cfg[k] = bool(new[k])
    if "template" in new:
        if new["template"] not in TEMPLATES:
            raise CommunityError("Pick one of the page styles.")
        cfg["template"] = new["template"]
    if "accent" in new:
        if new["accent"] not in ACCENTS:
            raise CommunityError("Pick one of the colours.")
        cfg["accent"] = new["accent"]
    if "logo_mode" in new:
        if new["logo_mode"] not in LOGO_MODES:
            raise CommunityError("Pick one of the logo choices.")
        cfg["logo_mode"] = new["logo_mode"]
    if cfg["logo_mode"] == "image" and not logo():
        raise CommunityError("Upload a logo first, or choose another logo style.")
    if "servers_layout" in new:
        if new["servers_layout"] not in LAYOUTS:
            raise CommunityError("Pick one of the server layouts.")
        cfg["servers_layout"] = new["servers_layout"]
    if "name" in new:
        cfg["name"] = _text(new["name"], NAME_LEN, "The name")
    if "tagline" in new:
        cfg["tagline"] = _text(new["tagline"], TAGLINE_LEN, "The tagline")
    if "welcome" in new:
        cfg["welcome"] = _text(new["welcome"], WELCOME_LEN, "The welcome text", multiline=True)
    if "connect_note" in new:
        cfg["connect_note"] = _text(new["connect_note"], 600, "The ports and how to connect text", multiline=True)
    if "discord_url" in new:
        url = _text(new["discord_url"], 100, "The Discord link")
        if url and not DISCORD_RE.match(url):
            raise CommunityError("The Discord link must be an invite such as https://discord.gg/abc123.")
        cfg["discord_url"] = url
    if "discord_link" in new:
        link = str(new["discord_link"] or "")
        if link and not LINK_RE.match(link):
            raise CommunityError("Pick one of the invite links.")
        cfg["discord_link"] = link
    if cfg["discord_url"] and not cfg["discord_link"]:    # a link typed before 1.38.8
        cfg["discord_link"] = "custom"
    if cfg["discord_link"] != "custom":
        cfg["discord_url"] = ""
    elif not cfg["discord_url"]:
        cfg["discord_link"] = ""
    if "servers" in new:
        got = new["servers"] if isinstance(new["servers"], list) else []
        cfg["servers"] = [str(x)[:120] for x in got][:200]
    if "rules" in new:
        rules = new["rules"]
        if isinstance(rules, str):
            rules = rules.split("\n")
        rules = [_text(r, RULE_LEN, "A rule") for r in (rules if isinstance(rules, list) else [])]
        cfg["rules"] = [r for r in rules if r][:RULES_MAX]
    if "faq" in new:
        rows = []
        for row in (new["faq"] if isinstance(new["faq"], list) else []):
            if not isinstance(row, dict):
                continue
            q = _text(row.get("q"), FAQ_Q, "A question")
            a = _text(row.get("a"), FAQ_A, "An answer", multiline=True)
            if q and a:
                rows.append({"q": q, "a": a})
        cfg["faq"] = rows[:FAQ_MAX]
    if "announce_channel" in new:
        ch = _text(new["announce_channel"], 25, "The channel")
        if ch and not ID_RE.match(ch):
            raise CommunityError("The announcements channel must be a Discord channel ID (digits).")
        cfg["announce_channel"] = ch
    if "announce_count" in new:
        try:
            n = int(new["announce_count"])
        except (TypeError, ValueError):
            raise CommunityError("How many announcements must be a number.")
        cfg["announce_count"] = max(1, min(ANNOUNCE_MAX, n))
    if "address" in new:
        cfg["address"] = clean_address(new["address"])
    if "site_origins" in new:
        raw = new["site_origins"]
        raw = raw.replace(",", "\n").split("\n") if isinstance(raw, str) else raw if isinstance(raw, list) else []
        out = []
        for o in raw:
            o = str(o).strip().lower().rstrip("/")
            if not o:
                continue
            if not ORIGIN_RE.match(o):
                raise CommunityError(f"'{o[:80]}' isn't a site address. Use the form https://example.org (no path).")
            if o not in out:
                out.append(o)
        cfg["site_origins"] = out[:10]
    for key, rx, what, example in (
            ("snapshot_url", GIT_URL_RE, "The repository address", "https://gitlab.example.org/me/site.git"),
            ("snapshot_branch", BRANCH_RE, "The branch", "main"),
            ("snapshot_path", FILE_RE, "The file name", "community.json"),
            ("snapshot_user", USER_RE, "The user name", "oauth2")):
        if key in new:
            v = _text(new[key], 200, what)
            if v and not rx.match(v) or (key == "snapshot_url" and v and (".." in v or "@" in v)) \
                    or (key in ("snapshot_path", "snapshot_branch") and ".." in v) or "//" in v.split("://")[-1]:
                raise CommunityError(f"{what} isn't valid. For example: {example}")
            cfg[key] = v or DEFAULTS[key]
    if "snapshot_on" in new:
        cfg["snapshot_on"] = bool(new["snapshot_on"])
    if cfg["snapshot_on"] and not cfg["snapshot_url"]:
        raise CommunityError("Enter the repository address the summary is saved to, or turn that off.")
    if cfg["show_announcements"] and not cfg["announce_channel"]:
        raise CommunityError("Pick the Discord channel the announcements come from, or turn them off.")
    return cfg


HOST_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def clean_address(value):
    """The page's host name as typed: 'https://Play.Example.org/join/_community' -> 'play.example.org'. '' clears it."""
    v = str(value or "").strip().lower()
    v = re.sub(r"^https?://", "", v).split("/")[0].split("?")[0]
    if not v:
        return ""
    if not HOST_RE.match(v):
        raise CommunityError("The address must be a host name such as community.example.org (no port, no path).")
    return v


def load():
    try:
        with open(_path()) as f:
            data = json.load(f)
        return clean(data if isinstance(data, dict) else {})
    except (OSError, ValueError, CommunityError):
        return dict(DEFAULTS)


def save(new, actor="?"):
    old = load()
    new = dict(new) if isinstance(new, dict) else {}
    token, forget = new.pop("snapshot_token", None), bool(new.pop("forget_snapshot_token", False))
    cfg = clean(new, old)
    if token or forget:
        from core import communitysync
        communitysync.set_token("" if forget else str(token))
    os.makedirs(manager.DATA_DIR, exist_ok=True)
    tmp = _path() + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cfg, f, indent=1)
    os.chmod(tmp, 0o600)
    os.replace(tmp, _path())
    if (old["enabled"], old["home"]) != (cfg["enabled"], cfg["home"]):
        state = "on" if cfg["enabled"] else "off"
        manager.write_log(f"[COMMUNITY] {actor} turned the community page {state}"
                          + (" as the home page" if cfg["enabled"] and cfg["home"] else ""))
    else:
        manager.write_log(f"[COMMUNITY] {actor} changed the community page")
    _announce["at"] = 0.0
    try:
        from core import communitysync
        communitysync.sync_soon()
    except Exception:
        pass
    return cfg


# ---------------------------------------------------------------------------
# Announcements from a Discord channel (read-only, kept for ANNOUNCE_TTL seconds)
# ---------------------------------------------------------------------------
_announce = {"at": 0.0, "key": None, "items": [], "busy": False, "error": ""}
_announce_lock = threading.Lock()
_MENTION = [(re.compile(r"<@&\d+>"), "@role"), (re.compile(r"<@!?\d+>"), "@member"),
            (re.compile(r"<#\d+>"), "#channel"), (re.compile(r"<a?:(\w{2,32}):\d+>"), r":\1:"),
            (re.compile(r"@(everyone|here)"), r"@​\1")]


def plain(text, limit=500):
    """A Discord message -> plain text: mentions turned into words, nothing that pings."""
    s = str(text or "")
    for rx, rep in _MENTION:
        s = rx.sub(rep, s)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", s).strip()
    return (s[:limit - 1] + "…") if len(s) > limit else s


def from_messages(messages, count):
    """What Discord returned for a channel -> up to `count` announcements, newest first."""
    out = []
    for m in messages if isinstance(messages, list) else []:
        if not isinstance(m, dict) or m.get("type") not in (0, 19, None):
            continue
        text = plain(m.get("content"))
        if not text:
            for emb in m.get("embeds") or []:
                if isinstance(emb, dict):
                    text = plain(" — ".join(x for x in (emb.get("title"), emb.get("description")) if x))
                    if text:
                        break
        if not text:
            continue
        who = m.get("author") if isinstance(m.get("author"), dict) else {}
        out.append({"text": text, "author": plain(who.get("global_name") or who.get("username") or "", 60),
                    "at": str(m.get("timestamp") or "")[:10]})
        if len(out) >= count:
            break
    return out


def _fetch(channel, count):
    from core import discordbot
    token = discordbot.load().get("token")
    if not token:
        raise CommunityError("The Discord bot isn't set up.")
    got = discordbot.api("GET", f"/channels/{channel}/messages?limit={min(50, count * 4)}", token=token)
    return from_messages(got, count)


def _refresh(channel, count):
    try:
        items = _fetch(channel, count)
        err = ""
    except Exception as e:                       # the page keeps the last good list
        items, err = None, str(e)[:200]
    with _announce_lock:
        if items is not None:
            _announce["items"] = items
        _announce.update(at=time.time(), key=(channel, count), error=err, busy=False)


def announcements(cfg, now=None):
    """The announcements to show on the page: [] when off or not read yet. The first read waits
    (a few seconds); later reads never make a visitor wait, a thread refreshes the list."""
    if not (cfg["show_announcements"] and cfg["announce_channel"]):
        return []
    key = (cfg["announce_channel"], cfg["announce_count"])
    now = time.time() if now is None else now
    with _announce_lock:
        fresh = _announce["key"] == key and now - _announce["at"] < ANNOUNCE_TTL
        first = _announce["key"] != key
        if fresh or _announce["busy"]:
            return list(_announce["items"]) if not first else []
        _announce["busy"] = True
        if first:
            _announce["items"] = []
    if first:
        _refresh(*key)
    else:
        threading.Thread(target=_refresh, args=key, name="community-announce", daemon=True).start()
    with _announce_lock:
        return list(_announce["items"]) if _announce["key"] == key else []


def announce_error():
    return _announce["error"]


def invite_choices():
    """1.38.8: the invite links the Join our Discord dropdown offers, as a join page's:
    [{id, name, group, text, gone}] (Discord access, invite links)."""
    try:
        from core import discordinvites
        if not discordinvites.load()["links"]:
            return []
        return discordinvites.choices_for(None)
    except Exception:
        return []


def channels():
    """Text channels of the community's Discord for the admin's picker: [{"id","name"}] ([] when
    the bot or the server isn't set up)."""
    try:
        from core import discordaccess, discordbot
        g = discordaccess.guild()
        token = discordbot.load().get("token")
        if not (g and token):
            return []
        got = discordbot.api("GET", f"/guilds/{g}/channels", token=token) or []
        rows = [c for c in got if isinstance(c, dict) and c.get("type") in (0, 5) and ID_RE.match(str(c.get("id")))]
        return [{"id": str(c["id"]), "name": plain(c.get("name"), 80)}
                for c in sorted(rows, key=lambda c: int(c.get("position") or 0))]
    except Exception:
        return []


# ---------------------------------------------------------------------------
# The logo (1.38.3): one image the admin uploads, served by the join site
# ---------------------------------------------------------------------------
def _logo_kind(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png", "png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg", "jpg"
    if data[:4] == b"GIF8":
        return "image/gif", "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", "webp"
    return None


def logo():
    """The uploaded logo: (bytes, mime type, file extension, short fingerprint) or None."""
    try:
        with open(os.path.join(manager.DATA_DIR, LOGO_FILE), "rb") as f:
            data = f.read(LOGO_MAX + 1)
    except OSError:
        return None
    kind = _logo_kind(data) if 0 < len(data) <= LOGO_MAX else None
    if not kind:
        return None
    import hashlib
    return data, kind[0], kind[1], hashlib.sha256(data).hexdigest()[:10]


def save_logo(data, actor="?"):
    """Keeps an uploaded image (PNG, JPEG, GIF or WebP, up to 400 KB) as the logo. Never SVG: an
    image can't carry a script."""
    if not isinstance(data, bytes) or not data:
        raise CommunityError("No image was sent.")
    if len(data) > LOGO_MAX:
        raise CommunityError("The logo is too big (up to 400 KB). Save it smaller, about 256 pixels high is plenty.")
    if not _logo_kind(data):
        raise CommunityError("The logo must be a PNG, JPEG, GIF or WebP picture.")
    os.makedirs(manager.DATA_DIR, exist_ok=True)
    path = os.path.join(manager.DATA_DIR, LOGO_FILE)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
    manager.write_log(f"[COMMUNITY] {actor} uploaded the community logo")
    try:
        from core import communitysync
        communitysync.sync_soon()
    except Exception:
        pass


def remove_logo(actor="?"):
    try:
        os.remove(os.path.join(manager.DATA_DIR, LOGO_FILE))
    except OSError:
        pass
    cfg = load()
    if cfg["logo_mode"] == "image":
        cfg["logo_mode"] = "default"
        tmp = _path() + ".tmp"
        with open(tmp, "w") as f:
            json.dump(cfg, f, indent=1)
        os.replace(tmp, _path())
    manager.write_log(f"[COMMUNITY] {actor} removed the community logo")
