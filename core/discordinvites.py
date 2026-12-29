"""Invite links (1.36): every way into the community's Discord, kept in Discord access.

Each link the panel manages is one Discord invite with a type, and the panel's bot tells which
invite each new member used (core/discordbot_inv.py does the talking to Discord):

    auto      Auto member: the link's roles (for example Member) at once; counts as approved
    approve   Approve by hand: the Applicant role (only the welcome channel) until a moderator
              presses Approve, which gives the link's roles and takes Applicant away
    onboard   Onboarding + approve: Discord's own Onboarding and rules screen first, then as
              approve, with the Onboarding picks shown next to the request
    join      Join only: nothing extra (old invites the panel adopted, a plain community link)

Approval links can ask up to five written questions (Apply to join), answered with a button in
Discord or on a join page signed in with Discord. One application per Discord account: answers
are final, nothing is ever let in by its answers, and leaving and joining again doesn't reset
anything (a denied person stays denied until a moderator lets them apply again, or the link's
waiting time passes). A join nobody can place (two invites used at once, the vanity URL, a join
while the panel was off) follows `unplaced`: approval (default) or join only, never Auto member.

Join pages pick their Discord buttons (the Discord server, and the server's own channel) from
these links; Send invite fills a message template with a link and the server's details.

Before 1.36 invites lived in three places: Whitelist by Discord's invite table, Discord access's
invite per role, and each join page's typed link. migrate() moves them here once, keeping what
each did (a "Needs approval" invite becomes Join only: it never held anyone in a lobby).

Settings and state in DATA_DIR/discord-invites.json (0600).
"""
import json
import os
import re
import secrets
import threading
import time

from core.settings import DATA_DIR

INVITES_FILE = os.path.join(DATA_DIR, "discord-invites.json")
TYPES = ("auto", "approve", "onboard", "join")
TYPE_LABELS = {"auto": "Auto member", "approve": "Approve by hand", "onboard": "Onboarding + approve",
               "join": "Join only"}
APPROVAL = ("approve", "onboard")
DENY = ("keep", "kick", "ban")
DENY_LABELS = {"keep": "leave them as applicants", "kick": "kick them", "ban": "ban them"}
UNPLACED = ("approve", "join")
ID_RE = re.compile(r"^[0-9]{15,22}$")
CODE_RE = re.compile(r"^[A-Za-z0-9-]{2,40}$")
LINK_ID_RE = re.compile(r"^l-[a-z0-9]{8}$")
URL_RE = re.compile(r"^https://(?:discord\.gg|(?:www\.)?discord(?:app)?\.com/invite)/([A-Za-z0-9-]{2,40})/?$")
NAME_MAX = 60
NOTE_MAX = 200
QUESTIONS_MAX = 5                   # Discord: five text boxes in one form
LABEL_MAX = 45                      # Discord: a text box's label
HINT_MAX = 100                      # Discord: its placeholder
ANSWER_MAX = 4000                   # Discord: a text box's longest answer
DISCORD_MAX_AGE = 7 * 86400         # Discord: an invite expires within 7 days, or never
DISCORD_MAX_USES = 100
LINKS_MAX = 200
PEOPLE_MAX = 20000
PERSONAL_DAYS = 7                   # a Send invite copy of an Auto member link: one use, 7 days
PAGE_HOLD = 14 * 86400              # answers sent on a join page wait this long for the person to join
REMIND_AFTER = 2 * 86400            # an applicant who hasn't answered is reminded once after this
WAIT_ALERT = 4 * 3600               # a request waiting this long is a Needs attention item and a webhook
APPLY_PER_HOUR = 1
TEMPLATE_MAX = 1500                 # keeps a mailto: link inside every mail app's limit
SUBJECT_MAX = 120
DEFAULT_MIN_AGE_PUBLIC = 30         # days, on approval links the panel makes for public posts
DISCORD_EPOCH_MS = 1420070400000
KINDS = ("page", "auto", "approve", "onboard", "join")
# 1.38.8: the questions a new approval link starts with, until an admin saves their own
SUGGESTED_QUESTIONS = [
    {"label": "Your Minecraft name (Java or Bedrock)?", "style": "short", "required": True, "hint": "Steve"},
    {"label": "How did you hear about us?", "style": "short", "required": True, "hint": "A friend, a server list"},
    {"label": "Why do you want to join?", "style": "paragraph", "required": True, "hint": ""},
    {"label": "Have you read the rules?", "style": "short", "required": True, "hint": "Yes"},
]
PLACEHOLDERS = ("name", "sender", "server", "edition", "version", "address", "join_page", "invite",
                "next_steps", "community")
STATES = ("applying", "onboarding", "waiting", "approved", "denied", "member", "too_new")

DEFAULT_TEMPLATES = {
    "page": {"subject": "You're invited to play on {server}",
             "text": "Hi {name},\n\n{sender} invited you to play Minecraft ({edition} {version}) on {server}.\n\n"
                     "Server address: {address}\nEverything you need to join: {join_page}\n\n"
                     "Join our Discord too: {invite}\n{next_steps}"},
    "auto": {"subject": "You're invited to {community}",
             "text": "Hi {name},\n\n{sender} invited you to our Discord, {community}.\n\n{invite}\n{next_steps}\n\n"
                     "We play on {server} ({edition} {version}).\nServer address: {address}\n"
                     "How to join: {join_page}"},
    "approve": {"subject": "Join {community}",
                "text": "Hi {name},\n\n{sender} invited you to our Discord, {community}.\n\n{invite}\n{next_steps}\n\n"
                        "How to join the game: {join_page}"},
    "onboard": {"subject": "Join {community}",
                "text": "Hi {name},\n\n{sender} invited you to our Discord, {community}.\n\n{invite}\n{next_steps}\n\n"
                        "How to join the game: {join_page}"},
    "join": {"subject": "Join {community}",
             "text": "Hi {name},\n\n{sender} invited you to our Discord, {community}.\n\n{invite}\n{next_steps}"},
}
NEXT_STEPS = {
    "auto": "Press the link to join our Discord: you're let in straight away.",
    "approve": "Press the link to join our Discord. A moderator lets new people in, usually within a day.",
    "approve_q": "Press the link to join our Discord and answer a few questions. A moderator lets new people in, "
                 "usually within a day.",
    "onboard": "Press the link to join our Discord and answer its questions. A moderator lets new people in, "
               "usually within a day.",
    "join": "Press the link to join our Discord.",
}

_lock = threading.RLock()
_apply_times = {}                   # discord id -> [times]: answers sent


class InviteError(ValueError):
    """A change that can't be made; the message is safe to show (in the panel and in Discord)."""


# ---------------------------------------------------------------------------
# Settings and state
# ---------------------------------------------------------------------------
def _defaults():
    return {"links": {},                 # link id -> link (see _clean_link)
            "applicant_role": "",        # the role that only opens the welcome channel
            "approve_give": [],          # what Approve gives when a link names nothing (default: Member)
            "approve_take": [],          # and takes away (besides Applicant)
            "default_questions": None,   # 1.38.8: what new approval links start with (None: SUGGESTED_QUESTIONS)
            "approvers": [],             # roles that may Approve and Deny (Discord admins and panel admins always may)
            "mod_channel": "",           # where requests appear, with Approve, Deny and Talk to them
            "apply_channel": "", "apply_message": "",    # the Apply to join button
            "talk": False,               # Talk to them: a private thread with the applicant
            "unplaced": "approve",       # joins the panel can't place
            "other_link": "",            # whose questions people who came in another way answer
            "answers_days": 90,          # answers are kept this long after a decision
            "kick_after_days": 0,        # applicants who never answer are kicked after this (0: never)
            "templates": {},             # kind -> {"subject", "text"}: the panel-wide invite messages
            "server_templates": {},      # server key -> {"subject", "text"}
            "people": {},                # discord id -> the person's record (see _person)
            "pre": {},                   # discord id -> {"link", "answers", "at"}: answered on a join page first
            "sent": [],                  # Send invite: [{"at", "by", "server", "what", "for", "via"}]
            "since": None,               # when invite links started: members from before are never touched
            "seen_at": None,             # the bot was last online then (joins after it are read at start)
            "migrated": False,
            "updated": None, "updated_by": None}


def load():
    out = _defaults()
    try:
        with open(INVITES_FILE) as f:
            data = json.load(f)
        if isinstance(data, dict):
            out.update({k: data[k] for k in out if k in data and (out[k] is None or isinstance(data[k], type(out[k])))})
    except (OSError, ValueError):
        pass
    out["links"] = {k: v for k, v in out["links"].items() if LINK_ID_RE.match(k) and isinstance(v, dict)}
    out["people"] = {k: v for k, v in out["people"].items() if ID_RE.match(k) and isinstance(v, dict)}
    if out["unplaced"] not in UNPLACED:
        out["unplaced"] = "approve"
    out["talk"] = bool(out["talk"])
    return out


def _save(cfg):
    os.makedirs(os.path.dirname(INVITES_FILE), exist_ok=True)
    tmp = INVITES_FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(cfg, f, indent=1)
    os.replace(tmp, INVITES_FILE)


def _log(msg):
    try:
        from core import manager
        manager.write_log(msg)
    except Exception:
        pass


def _id(value, what):
    value = str(value or "").strip()
    if value and not ID_RE.match(value):
        raise InviteError(f"Not a Discord {what} ID: {value[:40]}")
    return value


def _ids(values, what):
    if values is None:
        return []
    if not isinstance(values, (list, tuple)):
        raise InviteError(f"Send the {what} as a list.")
    out = []
    for v in values:
        v = _id(v, what[:-1])
        if v and v not in out:
            out.append(v)
    return out[:25]


def guild():
    from core import discordaccess
    return discordaccess.guild()


def active(cfg=None):
    """True when the bot should place joins: Discord access is on and some link exists."""
    cfg = cfg or load()
    try:
        from core import discordaccess
        on = discordaccess.load()["enabled"]
    except Exception:
        on = False
    return bool(on and cfg["links"])


def permissions(cfg=None):
    """The Discord permissions invite links need: see and send, Create Invite, Manage Server (to
    read invites' use counts), Manage Roles; Kick or Ban Members only when Deny (or the kick of
    people who never apply) uses them; private threads only with Talk to them."""
    cfg = cfg or load()
    perms = 1024 + 2048 + 1 + 32 + 268435456
    denies = {link.get("deny") for link in cfg["links"].values() if link.get("type") in APPROVAL}
    if "kick" in denies or cfg["kick_after_days"]:
        perms |= 2
    if "ban" in denies:
        perms |= 4
    if cfg["talk"]:
        perms |= (1 << 36) | (1 << 38) | (1 << 34)
    return perms


def account_age_days(did, now=None):
    try:
        created = ((int(did) >> 22) + DISCORD_EPOCH_MS) / 1000.0
    except (TypeError, ValueError):
        return 0
    return ((time.time() if now is None else now) - created) / 86400


def moderators(cfg=None):
    """(approver role ids, moderators' channel): set under Discord access, Applicants. Before 1.36
    they were Whitelist by Discord's; migrate() copies them across once."""
    cfg = cfg or load()
    return cfg["approvers"], cfg["mod_channel"]


def may_decide(roles, is_admin=False, cfg=None):
    cfg = cfg or load()
    return bool(is_admin) or bool(set(map(str, roles or ())) & set(cfg["approvers"]))


def member_role():
    try:
        from core import discordaccess
        return discordaccess.load()["member_role"]
    except Exception:
        return ""


def opening_roles():
    """Every role that opens something under Discord access: Member, groups', servers' own."""
    try:
        from core import discordaccess
        acc = discordaccess.load()
    except Exception:
        return set()
    out = {acc["member_role"]} | {g.get("role") for g in acc["groups"]} | {s.get("role") for s in acc["servers"].values()}
    out.discard("")
    out.discard(None)
    return out


# ---------------------------------------------------------------------------
# Links
# ---------------------------------------------------------------------------
def url(link):
    return f"https://discord.gg/{link['code']}" if link and link.get("code") else ""


def code_of(text):
    """A Discord invite link or code -> the code, or ''."""
    text = str(text or "").strip()
    m = URL_RE.match(text)
    if m:
        return m.group(1)
    return text if CODE_RE.match(text) else ""


def find_code(code, cfg=None):
    """(link id, link) of a code the panel manages, or (None, None)."""
    cfg = cfg or load()
    for lid, link in cfg["links"].items():
        if link.get("code") == code:
            return lid, link
    return None, None


def _clean_questions(rows):
    if rows is None:
        return []
    if not isinstance(rows, (list, tuple)) or len(rows) > QUESTIONS_MAX:
        raise InviteError(f"Ask at most {QUESTIONS_MAX} questions (Discord's limit for one form).")
    out = []
    for q in rows:
        if not isinstance(q, dict):
            raise InviteError("Each question needs its words.")
        label = " ".join(str(q.get("label") or "").split())
        if not label:
            continue
        if len(label) > LABEL_MAX:
            raise InviteError(f"Keep each question to {LABEL_MAX} characters (Discord's limit): {label[:50]}")
        try:
            most = int(q.get("max") or (1000 if q.get("style") == "paragraph" else 200))
        except (TypeError, ValueError):
            raise InviteError("A question's longest answer is a number of characters.")
        out.append({"label": label, "style": "paragraph" if q.get("style") == "paragraph" else "short",
                     "required": q.get("required", True) is not False,
                     "hint": " ".join(str(q.get("hint") or "").split())[:HINT_MAX],
                     "max": max(10, min(ANSWER_MAX, most))})
    return out


def default_questions(cfg=None):
    """The questions a new approval link starts with: the admin's saved ones, else the suggested ones."""
    cfg = cfg or load()
    got = cfg.get("default_questions")
    return [dict(q) for q in (SUGGESTED_QUESTIONS if got is None else got)]


def _clean_link(new, old=None):
    """The settings an admin may change on a link. The code, channel and use limit are Discord's
    and can't change after it's made (Make a new one like it makes a fresh code)."""
    link = dict(old or {})
    if "name" in new or not old:
        name = " ".join(str(new.get("name") or "").split())[:NAME_MAX]
        link["name"] = name or link.get("name") or "Invite"
    if "type" in new or not old:
        t = new.get("type") or link.get("type") or "auto"
        if t not in TYPES:
            raise InviteError("Choose what the link does: Auto member, Approve by hand, Onboarding + approve or "
                              "Join only.")
        link["type"] = t
    for k in ("give", "take"):
        if k in new or not old:
            link[k] = _ids(new.get(k), "roles")
    if "deny" in new or not old:
        d = new.get("deny") or link.get("deny") or "kick"
        if d not in DENY:
            raise InviteError("Choose what Deny does: leave them, kick or ban.")
        link["deny"] = d
    if "min_age_days" in new or not old:
        try:
            link["min_age_days"] = max(0, min(365, int(new.get("min_age_days") or 0)))
        except (TypeError, ValueError):
            raise InviteError("The account age is a number of days.")
    if "reapply_days" in new or not old:
        r = new.get("reapply_days")
        try:
            link["reapply_days"] = None if r in (None, "", "never") else max(1, min(3650, int(r)))
        except (TypeError, ValueError):
            raise InviteError("Waiting after a denial is a number of days, or never.")
    if "questions" in new or not old:
        link["questions"] = _clean_questions(new.get("questions"))
    if "note" in new or not old:
        link["note"] = " ".join(str(new.get("note") or "").split())[:NOTE_MAX]
    if "expires" in new or not old:
        e = new.get("expires")
        try:
            link["expires"] = int(e) if e not in (None, "", 0) else None
        except (TypeError, ValueError):
            raise InviteError("The end date can't be read.")
    if link["type"] == "auto" and not link["give"] and "give" in new:
        raise InviteError("Choose the role an Auto member link gives (for example Member).")
    if link["type"] not in APPROVAL:
        link["questions"] = []
    return link


def describe(link, names=None, cfg=None):
    """What a link does, in plain words, for dropdowns and lists: always which role it gives and when."""
    names = names or {}
    cfg = cfg or load()
    role = lambda r: names.get(r) or "a role"                                # noqa: E731
    roles = lambda ids: " and ".join(role(r) for r in ids)                   # noqa: E731
    gives = roles(_give_roles(cfg, link)) or "no role (no Member role is set)"
    takes = [r for r in dict.fromkeys((link.get("take") or []) + list(cfg.get("approve_take") or []))
             if r and r != cfg.get("applicant_role")]                   # Applicant always goes: not news
    t = link.get("type")
    qs = len(link.get("questions") or [])
    lobby = (f"{role(cfg['applicant_role'])} until a moderator approves, then " if cfg.get("applicant_role")
             else "a moderator approves, then ")
    if t == "auto":
        text = f"gives {gives} right away"
    elif t == "approve":
        text = (f"{qs} question{'s' if qs != 1 else ''}, " if qs else "") + lobby + gives
    elif t == "onboard":
        text = "Discord's Onboarding" + (f" and {qs} question{'s' if qs != 1 else ''}" if qs else "") \
               + ", " + lobby + gives
    else:
        text = "no role: just joins the Discord"
    if takes and t != "join":
        text += f", takes away {roles(takes)}"
    if link.get("channel_name"):
        text += f", opens #{link['channel_name']}"
    if t == "auto" and link.get("min_age_days"):
        text += f" (accounts under {link['min_age_days']} days: a moderator decides)"
    elif t in APPROVAL and link.get("min_age_days"):
        text += f", accounts {link['min_age_days']}+ days old"
    left = []
    if link.get("max_uses"):
        left.append(f"{max(0, link['max_uses'] - int(link.get('uses') or 0))} of {link['max_uses']} uses left")
    end = link.get("expires") or link.get("discord_expires_at")
    if end:
        left.append("until " + time.strftime("%d %b", time.localtime(end)).lstrip("0"))
    if left:
        text += " · " + ", ".join(left)
    if link.get("gone"):
        text = "no longer works (" + link["gone"] + ")"
    return text


def group_of(link, key=None):
    """Which group a link is listed in: member, server (opens this server), applicant or other."""
    t = link.get("type")
    if t in APPROVAL:
        return "applicant"
    if t != "auto":
        return "other"
    give = set(link.get("give") or [])
    m = member_role()
    if key:
        try:
            from core import discordaccess
            own = {discordaccess._server(discordaccess.load(), key).get("role")} \
                | {g.get("role") for g in discordaccess.groups_of(key)}
        except Exception:
            own = set()
        own.discard(None)
        own.discard("")
        if give & own:
            return "server"
    if m and m in give:
        return "member"
    if give & opening_roles():
        return "role"
    return "other"


def _new_id(cfg):
    while True:
        lid = "l-" + secrets.token_hex(4)
        if lid not in cfg["links"]:
            return lid


def add_link(code, fields, actor="?", made=True, channel="", max_uses=0, discord_expires_at=None, personal=None):
    """Keeps a link the bot just made (or an invite adopted from Discord). Returns its id."""
    if not CODE_RE.match(str(code or "")):
        raise InviteError("Discord didn't say which invite it made.")
    with _lock:
        cfg = load()
        lid, _ = find_code(code, cfg)
        if lid:
            raise InviteError("That invite is already one of the panel's links.")
        if len([1 for x in cfg["links"].values() if not x.get("personal")]) >= LINKS_MAX and not personal:
            raise InviteError(f"Keep at most {LINKS_MAX} invite links.")
        link = _clean_link(fields)
        lid = _new_id(cfg)
        link.update(id=lid, code=code, channel=str(channel or ""), max_uses=int(max_uses or 0),
                    discord_expires_at=discord_expires_at, made=bool(made), by=actor, at=int(time.time()),
                    uses=0, gone=None, personal=personal)
        cfg["links"][lid] = link
        if not cfg["since"]:
            cfg["since"] = int(time.time())
        _save(cfg)
    if not personal:
        _log(f"[DISCORD] {actor} {'made' if made else 'adopted'} the invite link {link['name']} ({code}): "
             f"{TYPE_LABELS[link['type']]}.")
    _changed()
    return lid


def change_link(lid, fields, actor="?"):
    with _lock:
        cfg = load()
        old = cfg["links"].get(lid)
        if not old:
            raise InviteError("That invite link is gone.")
        link = _clean_link(fields, old)
        cfg["links"][lid] = link
        _save(cfg)
    _log(f"[DISCORD] {actor} changed the invite link {link['name']} ({link['code']}): {TYPE_LABELS[link['type']]}.")
    _changed()
    return link


def drop_link(lid, actor="?"):
    """Forgets a link (the bot deletes the invite in Discord first). Join pages that showed it show
    no invite on that button."""
    with _lock:
        cfg = load()
        link = cfg["links"].pop(lid, None)
        if not link:
            raise InviteError("That invite link is gone.")
        _save(cfg)
    if not link.get("personal"):
        _log(f"[DISCORD] {actor} deleted the invite link {link['name']} ({link['code']}).")
    _changed()
    return link


def swap_code(lid, code, channel=None, max_uses=None, discord_expires_at=None, actor="?"):
    """Make a new one like it: same link (join pages keep pointing at it), fresh code."""
    with _lock:
        cfg = load()
        link = cfg["links"].get(lid)
        if not link:
            raise InviteError("That invite link is gone.")
        old = link.get("code")
        link.update(code=code, gone=None, uses=0, discord_expires_at=discord_expires_at)
        if channel:
            link["channel"] = channel
        if max_uses is not None:
            link["max_uses"] = int(max_uses)
        if link.get("expires") and link["expires"] < time.time():
            link["expires"] = None
        _save(cfg)
    _log(f"[DISCORD] {actor} made a new invite for {link['name']}: {code} (was {old}).")
    _changed()
    return link


def mark_gone(lid, why):
    with _lock:
        cfg = load()
        link = cfg["links"].get(lid)
        if not link or link.get("gone") == why:
            return False
        link["gone"] = why
        _save(cfg)
    if not link.get("personal"):
        _log(f"[DISCORD] The invite link {link['name']} ({link['code']}) {why}.")
    return True


def note_uses(uses):
    """{code: uses} from Discord: keeps each link's count, and notices links Discord no longer has."""
    with _lock:
        cfg = load()
        changed = False
        for link in cfg["links"].values():
            code = link.get("code")
            if code in uses:
                if link.get("uses") != uses[code]:
                    link["uses"] = uses[code]
                    changed = True
            elif not link.get("gone"):
                used_up = link.get("max_uses") and int(link.get("uses") or 0) >= link["max_uses"] - 1
                link["gone"] = "used up" if used_up else "expired or deleted in Discord"
                changed = True
                if not link.get("personal"):
                    _log(f"[DISCORD] The invite link {link['name']} ({code}) {link['gone']}.")
        if changed:
            _save(cfg)
    return changed


def _changed():
    try:
        from core import discordlist
        discordlist.changed()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Settings an admin saves (Applicants and Other invites)
# ---------------------------------------------------------------------------
def save_settings(new, actor="?"):
    with _lock:
        cfg = load()
        if "applicant_role" in new:
            cfg["applicant_role"] = _id(new["applicant_role"], "role")
        for k in ("approvers", "approve_give", "approve_take"):
            if k in new:
                cfg[k] = _ids(new[k], "roles")
        for k in ("mod_channel", "apply_channel"):
            if k in new:
                cfg[k] = _id(new[k], "channel")
        if "talk" in new:
            cfg["talk"] = bool(new["talk"])
        if "unplaced" in new:
            if new["unplaced"] not in UNPLACED:
                raise InviteError("Joins the panel can't place need approval or just join.")
            cfg["unplaced"] = new["unplaced"]
        if "other_link" in new:
            lid = str(new["other_link"] or "")
            if lid and lid not in cfg["links"]:
                raise InviteError("That invite link is gone.")
            cfg["other_link"] = lid
        for k, top in (("answers_days", 3650), ("kick_after_days", 365)):
            if k in new:
                try:
                    cfg[k] = max(0 if k == "kick_after_days" else 1, min(top, int(new[k] or 0)))
                except (TypeError, ValueError):
                    raise InviteError("Use a number of days.")
        if "templates" in new:
            cfg["templates"] = _clean_templates(new["templates"])
        if "default_questions" in new:
            got = new["default_questions"]
            cfg["default_questions"] = None if got is None else _clean_questions(got)
        cfg.update(updated=int(time.time()), updated_by=actor)
        _save(cfg)
    _log(f"[DISCORD] {actor} saved the applicant settings under Discord access.")
    try:
        from core import discordbot
        discordbot.intents_changed()
    except Exception:
        pass
    return cfg


def _clean_template(t):
    if not isinstance(t, dict):
        raise InviteError("Each invite message needs a subject and text.")
    subject = " ".join(str(t.get("subject") or "").split())[:SUBJECT_MAX]
    text = str(t.get("text") or "").replace("\r\n", "\n").strip()
    if len(text) > TEMPLATE_MAX:
        raise InviteError(f"Keep the invite message to {TEMPLATE_MAX} characters, so it fits any email app.")
    if not text:
        raise InviteError("Write the invite message.")
    return {"subject": subject, "text": text}


def _clean_templates(rows):
    if not isinstance(rows, dict):
        raise InviteError("Send the invite messages as a table.")
    out = {}
    for kind, t in rows.items():
        if kind not in KINDS:
            raise InviteError("Unknown kind of invite message.")
        if t:
            out[kind] = _clean_template(t)
    return out


def template(kind, server_key=None, cfg=None):
    cfg = cfg or load()
    if server_key and (cfg["server_templates"].get(server_key) or {}).get(kind):
        return cfg["server_templates"][server_key][kind]
    return cfg["templates"].get(kind) or DEFAULT_TEMPLATES[kind]


def save_server_template(server_key, kind, t, actor="?"):
    if kind not in KINDS:
        raise InviteError("Unknown kind of invite message.")
    with _lock:
        cfg = load()
        rows = cfg["server_templates"].setdefault(server_key, {})
        if t:
            rows[kind] = _clean_template(t)
        else:
            rows.pop(kind, None)
            if not rows:
                cfg["server_templates"].pop(server_key, None)
        _save(cfg)
    _log(f"[DISCORD] {actor} {'saved' if t else 'removed'} {server_key.split('/')[-1]}'s own invite message.")


# ---------------------------------------------------------------------------
# People: who joined how, applications and decisions
# ---------------------------------------------------------------------------
def _person(cfg, did, name=None, now=None):
    now = int(time.time() if now is None else now)
    p = cfg["people"].get(did)
    if p is None:
        if len(cfg["people"]) >= PEOPLE_MAX:
            # The oldest finished records go first; denials stay (they stop retries)
            done = sorted((k for k, v in cfg["people"].items() if v.get("state") in ("member", "approved")),
                          key=lambda k: cfg["people"][k].get("at") or 0)
            for k in done[:max(1, len(cfg["people"]) - PEOPLE_MAX + 1)]:
                cfg["people"].pop(k, None)
        p = cfg["people"][did] = {"at": now, "name": "", "state": "member", "history": []}
    if name:
        p["name"] = str(name)[:40]
    return p


def _note(p, what, now=None):
    p.setdefault("history", []).append({"at": int(time.time() if now is None else now), "what": str(what)[:300]})
    del p["history"][:-60]


def _actions():
    return {"add": [], "remove": [], "kick": False, "ban": False, "post": None, "trusted": None, "say": None,
            "remind": False}


def _give_roles(cfg, link):
    roles = list((link or {}).get("give") or []) or list(cfg.get("approve_give") or [])
    if not roles and member_role():
        roles = [member_role()]
    return roles


def _approved_actions(cfg, p, link, acts):
    for r in p.get("gave") or _give_roles(cfg, link):
        if r not in acts["add"]:
            acts["add"].append(r)
    for r in ([cfg["applicant_role"]] if cfg["applicant_role"] else []) + list((link or {}).get("take") or []) \
            + list(cfg.get("approve_take") or []):
        if r and r not in acts["remove"] and r not in acts["add"]:
            acts["remove"].append(r)
    acts["trusted"] = True


def _lobby(cfg, p, acts):
    if cfg["applicant_role"]:
        acts["add"].append(cfg["applicant_role"])


def _deny_actions(cfg, p, link, acts):
    how = p.get("deny") or (link or {}).get("deny") or "kick"
    if how == "ban":
        acts["ban"] = True
    elif how == "kick":
        acts["kick"] = True
    else:
        _lobby(cfg, p, acts)


def may_reapply(p, now=None):
    """A denied person may apply again: a moderator allowed it, or the link's wait passed."""
    if p.get("state") != "denied":
        return True
    if p.get("allowed_again"):
        return True
    after = p.get("reapply_at")
    return bool(after) and (time.time() if now is None else now) >= after


def questions_for(cfg, p):
    link = cfg["links"].get(p.get("link") or "") or {}
    if link.get("type") in APPROVAL and link.get("questions"):
        return link["questions"]
    other = cfg["links"].get(cfg["other_link"] or "") or {}
    return other.get("questions") or []


def joined(did, name, code, flags=0, pending=False, now=None, onboarding_on=True):
    """A new member joined the Discord server through invite `code` (None: couldn't tell).
    -> actions for the bot: roles to add and remove, kick or ban, a request to post, whether
    Whitelist by Discord should trust them."""
    now = int(time.time() if now is None else now)
    acts = _actions()
    with _lock:
        cfg = load()
        lid, link = find_code(code, cfg) if code else (None, None)
        known = did in cfg["people"]
        p = _person(cfg, did, name, now)
        p.setdefault("joins", []).append({"at": now, "via": lid or (f"code {code}" if code else None),
                                           "rejoin": bool(int(flags or 0) & 1) or known})
        del p["joins"][:-30]
        via = (link or {}).get("name") or (f"invite {code}" if code else "an invite the panel couldn't tell")
        p["member"] = True
        state = p.get("state")
        if known and state == "approved":
            _approved_actions(cfg, p, cfg["links"].get(p.get("link") or ""), acts)
            _note(p, f"joined again through {via}: approved before, roles given back", now)
            acts["say"] = "back, approved before"
        elif known and state == "denied" and not may_reapply(p, now):
            _deny_actions(cfg, p, cfg["links"].get(p.get("link") or ""), acts)
            _note(p, f"joined again through {via}: denied before ({p.get('decided', {}).get('by', '?')}), "
                     "so denied again", now)
            acts["post"] = "rejoin-denied"
        elif known and state in ("waiting", "applying", "onboarding", "too_new"):
            _lobby(cfg, p, acts)
            _note(p, f"joined again through {via}: their application carries on", now)
            acts["post"] = "rejoin" if state == "waiting" else None
        else:
            if known and state == "denied":
                _note(p, "may apply again (" + ("a moderator allowed it" if p.get("allowed_again")
                                                else "the wait after the denial passed") + ")", now)
                p.pop("answers", None)
                p.pop("answered_at", None)
                p["allowed_again"] = False
            t = (link or {}).get("type")
            if not link:
                t = "approve" if cfg["unplaced"] == "approve" else "join"
                p["unplaced"] = True
            else:
                p["unplaced"] = False
            p["link"] = lid
            p["young"] = False
            age = account_age_days(did, now)
            min_age = int((link or {}).get("min_age_days") or 0)
            if t == "auto" and min_age and age < min_age:
                t = "approve"
                _note(p, f"joined through {via} (Auto member), but the Discord account is {int(age)} days old "
                         f"(the link wants {min_age}+): a moderator decides", now)
                p["young"] = True
            if t == "auto":
                p.update(state="approved", gave=_give_roles(cfg, link),
                         decided={"by": f"invite {link['name']}", "at": now, "approve": True})
                _approved_actions(cfg, p, link, acts)
                _note(p, f"joined through {via}: Auto member", now)
            elif t == "join":
                p["state"] = "member"
                _note(p, f"joined through {via}: Join only", now)
            elif t in APPROVAL and min_age and age < min_age and not p.get("young"):
                p["state"] = "too_new"
                _lobby(cfg, p, acts)
                _note(p, f"joined through {via}: the Discord account is {int(age)} days old, too new to apply "
                         f"(the link wants {min_age}+)", now)
                acts["post"] = "request"
            elif t == "onboard" and onboarding_on and (pending or not int(flags or 0) & 2):
                p["state"] = "onboarding"
                _note(p, f"joined through {via}: going through Discord's Onboarding", now)
            else:
                p["gave"] = _give_roles(cfg, link)
                _lobby(cfg, p, acts)
                _enter_queue(cfg, did, p, acts, now, via)
        acts["trusted"] = p["state"] == "approved"
        _save(cfg)
    _log(f"[DISCORD] discord:{p['name'] or did} ({did}) joined the Discord server through {via}: "
         + _state_words(p) + ".")
    return acts


def _enter_queue(cfg, did, p, acts, now, via=None):
    """After joining (or Onboarding): answer the questions first, or straight to the moderators."""
    qs = questions_for(cfg, p)
    pre = cfg["pre"].pop(did, None)
    if qs and pre and now - int(pre.get("at") or 0) < PAGE_HOLD and not p.get("answers"):
        p.update(answers=pre["answers"], answered_at=pre["at"], answered_on="the join page")
        _note(p, "their answers from the join page were matched", now)
    if qs and not p.get("answers"):
        p["state"] = "applying"
        p.setdefault("applying_since", now)
        _note(p, f"joined{' through ' + via if via else ''}: answering the questions", now)
        acts["remind"] = True
        return
    p["state"] = "waiting"
    p["waiting_since"] = now
    _note(p, (f"joined through {via}: " if via else "") + "waiting for a moderator", now)
    acts["post"] = "request"


def _state_words(p):
    return {"applying": "the Applicant role, waiting for their answers", "onboarding": "going through Onboarding",
            "waiting": "waiting for a moderator", "approved": "approved", "denied": "denied",
            "member": "joined", "too_new": "the Applicant role (account too new)"}.get(p.get("state"), "joined")


def onboarded(did, roles, flags=0, pending=False, now=None):
    """GUILD_MEMBER_UPDATE: someone going through Onboarding finished it (and the rules screen).
    Keeps their Onboarding picks (the first time's, and any later ones) and queues them."""
    now = int(time.time() if now is None else now)
    acts = _actions()
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if not p or p.get("state") != "onboarding" or pending or not int(flags or 0) & 2:
            return None
        picks = [str(r) for r in roles or []]
        if p.get("picks_first") is None:
            p["picks_first"] = picks
        else:
            p.setdefault("picks_later", []).append({"at": now, "roles": picks})
            del p["picks_later"][:-5]
        p["gave"] = _give_roles(cfg, cfg["links"].get(p.get("link") or ""))
        _lobby(cfg, p, acts)
        _note(p, "finished Discord's Onboarding", now)
        _enter_queue(cfg, did, p, acts, now)
        _save(cfg)
    return acts


def note_picks(did, roles, now=None):
    """Onboarding picks of someone who already had a record (a rejoin went through it again)."""
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if not p:
            return
        picks = [str(r) for r in roles or []]
        if p.get("picks_first") is None:
            p["picks_first"] = picks
        elif picks != p["picks_first"] and (not p.get("picks_later") or p["picks_later"][-1]["roles"] != picks):
            p.setdefault("picks_later", []).append({"at": int(time.time() if now is None else now), "roles": picks})
            del p["picks_later"][:-5]
        _save(cfg)


def left(did, now=None):
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if not p:
            return
        p["member"] = False
        p.setdefault("leaves", []).append(int(time.time() if now is None else now))
        del p["leaves"][:-30]
        _note(p, "left the Discord server", now)
        _save(cfg)


def may_apply(did, now=None):
    """(ok, what to tell them, questions) for the Apply to join button or form."""
    cfg = load()
    p = cfg["people"].get(did)
    if not p:
        other = cfg["links"].get(cfg["other_link"] or "") or {}
        if other.get("questions"):
            return True, "", other["questions"]
        return False, "There's nothing to apply for: you're already in, or a moderator will let you in.", []
    state = p.get("state")
    if state == "approved":
        return False, "You're already in.", []
    if state == "denied" and not may_reapply(p, now):
        return False, "Your application was turned down. A moderator can let you apply again.", []
    if state == "too_new":
        return False, "Your Discord account is too new to apply here. A moderator can still let you in.", []
    if p.get("answers"):
        return False, "You've already applied. Your answers are with the moderators.", []
    if state == "onboarding":
        return False, "Finish Discord's Onboarding first.", []
    qs = questions_for(cfg, p)
    if not qs:
        return False, "There's nothing to answer: a moderator will let you in.", []
    return True, "", qs


def apply(did, name, answers, source="Discord", now=None):
    """Answers sent (the Discord form or a join page). Final: a second set is refused. Returns
    "queued" (now waiting for a moderator) or "held" (answered on a join page before joining)."""
    now = int(time.time() if now is None else now)
    with _lock:
        cfg = load()
        times = [t for t in _apply_times.get(did, []) if now - t < 3600]
        if len(times) >= APPLY_PER_HOUR:
            raise InviteError("You've already applied. Your answers are with the moderators.")
        p = cfg["people"].get(did)
        if p is None:
            # Not in the Discord yet (or no record): answered on a join page first
            pre_link = str(source if source.startswith("l-") else "")
            if did in cfg["pre"]:
                raise InviteError("You've already applied. Join our Discord, and a moderator will look at it.")
            link = cfg["links"].get(pre_link) or {}
            qs = link.get("questions") or []
            got = _check_answers(qs, answers)
            cfg["pre"][did] = {"link": pre_link, "answers": got, "at": now, "name": str(name or "")[:40]}
            for k in sorted(cfg["pre"], key=lambda k: cfg["pre"][k].get("at") or 0)[:max(0, len(cfg["pre"]) - 2000)]:
                cfg["pre"].pop(k)
            _apply_times[did] = times + [now]
            _save(cfg)
            _log(f"[DISCORD] discord:{name} ({did}) answered the questions of {link.get('name') or 'an invite link'} "
                 "on a join page, before joining the Discord.")
            return "held"
        ok, why, qs = may_apply(did, now)
        if not ok:
            raise InviteError(why)
        got = _check_answers(qs, answers)
        p.update(answers=got, answered_at=now, answered_on="the join page" if source.startswith("l-") or
                 source == "page" else "Discord", state="waiting", waiting_since=now)
        if name:
            p["name"] = str(name)[:40]
        _note(p, f"sent their answers ({p['answered_on']}): waiting for a moderator", now)
        _apply_times[did] = times + [now]
        _save(cfg)
    _log(f"[DISCORD] discord:{p.get('name') or did} ({did}) applied to join (answers from {p['answered_on']}).")
    return "queued"


def _check_answers(qs, answers):
    if not isinstance(answers, (list, tuple)):
        raise InviteError("Answer the questions.")
    out = []
    for i, q in enumerate(qs):
        a = str(answers[i] if i < len(answers) else "").replace("\r\n", "\n").strip()
        if q.get("required", True) and not a:
            raise InviteError(f"Answer: {q['label']}")
        if len(a) > int(q.get("max") or ANSWER_MAX):
            raise InviteError(f"Keep the answer to \"{q['label']}\" to {q['max']} characters.")
        out.append({"q": q["label"], "a": a})
    return out


def decide(did, approve, by, reason="", now=None):
    """A moderator's Approve or Deny (Discord buttons or the panel). -> (actions, short text)."""
    now = int(time.time() if now is None else now)
    acts = _actions()
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if not p:
            raise InviteError("That person isn't waiting (they may have been forgotten).")
        if p.get("state") not in ("waiting", "applying", "onboarding", "too_new", "member"):
            what = "approved" if p.get("state") == "approved" else "turned down"
            raise InviteError(f"Already {what} by {(p.get('decided') or {}).get('by') or 'someone'}.")
        link = cfg["links"].get(p.get("link") or "") or {}
        reason = " ".join(str(reason or "").split())[:300]
        if approve:
            p["gave"] = p.get("gave") or _give_roles(cfg, link)
            p.update(state="approved", decided={"by": by, "at": now, "approve": True})
            _approved_actions(cfg, p, link, acts)
            _note(p, f"approved by {by}", now)
        else:
            p.update(state="denied", decided={"by": by, "at": now, "approve": False, "reason": reason},
                     allowed_again=False, deny=link.get("deny") or "kick")
            days = link.get("reapply_days")
            p["reapply_at"] = now + days * 86400 if days else None
            if p.get("member", True):
                _deny_actions(cfg, p, link, acts)
            _note(p, f"denied by {by}" + (f": {reason}" if reason else ""), now)
        p["decided_at"] = now
        acts["post"] = "decided"
        _save(cfg)
    _log(f"[DISCORD] {by} {'approved' if approve else 'denied'} discord:{p.get('name') or did} ({did})"
         + (f": {reason}" if reason and not approve else "") + ".")
    text = f"Approved by {by}." if approve else f"Denied by {by}" + (f": {reason}" if reason else "") + "."
    return acts, text


def undo(did, by, now=None):
    """Approved by mistake: roles taken back, the Applicant role again, waiting again."""
    now = int(time.time() if now is None else now)
    acts = _actions()
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if not p or p.get("state") != "approved":
            raise InviteError("Only an approval can be undone.")
        for r in p.get("gave") or []:
            acts["remove"].append(r)
        _lobby(cfg, p, acts)
        p.update(state="waiting", waiting_since=now, decided=None)
        acts["trusted"] = False
        acts["post"] = "request"
        _note(p, f"approval undone by {by}", now)
        _save(cfg)
    _log(f"[DISCORD] {by} undid the approval of discord:{p.get('name') or did} ({did}).")
    return acts


def allow_again(did, by, now=None):
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if not p or p.get("state") != "denied":
            raise InviteError("Only someone who was denied can be let apply again.")
        p["allowed_again"] = True
        _note(p, f"{by} let them apply again", now)
        acts = _actions()
        if p.get("member"):
            # Still in the Discord: they apply again from the button
            p.update(state="applying" if questions_for(cfg, p) else "waiting", applying_since=int(time.time()))
            p.pop("answers", None)
            p.pop("answered_at", None)
            _lobby(cfg, p, acts)
            if p["state"] == "waiting":
                p["waiting_since"] = int(time.time())
                acts["post"] = "request"
        _save(cfg)
    _log(f"[DISCORD] {by} let discord:{p.get('name') or did} ({did}) apply again.")
    return acts


def forget(did, by, decision=False):
    """Deletes a person's answers; with decision=True the whole record (they may apply again)."""
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if not p:
            raise InviteError("Nothing is kept about that person.")
        if decision:
            cfg["people"].pop(did)
        else:
            p.pop("answers", None)
            _note(p, f"{by} deleted their answers")
        cfg["pre"].pop(did, None)
        _save(cfg)
    _log(f"[DISCORD] {by} forgot " + ("everything about" if decision else "the answers of")
         + f" discord:{p.get('name') or did} ({did}).")


def mark_same(did, other, by):
    """A moderator says two Discord accounts are the same person: each shows the other's history."""
    if did == other or not ID_RE.match(str(other or "")):
        raise InviteError("Choose another Discord account.")
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if not p:
            raise InviteError("Nothing is kept about that person.")
        p.setdefault("same_as", [])
        if other not in p["same_as"]:
            p["same_as"].append(other)
        o = cfg["people"].get(other)
        if o is not None:
            o.setdefault("same_as", [])
            if did not in o["same_as"]:
                o["same_as"].append(did)
        _save(cfg)
    _log(f"[DISCORD] {by} marked discord {did} and {other} as the same person.")


def give_member(did, name, by, now=None):
    """Members from before invite links (gap 1): Give Member, approved by a moderator."""
    now = int(time.time() if now is None else now)
    acts = _actions()
    with _lock:
        cfg = load()
        p = _person(cfg, did, name, now)
        p.update(state="approved", gave=_give_roles(cfg, None), decided={"by": by, "at": now, "approve": True},
                 member=True)
        _approved_actions(cfg, p, None, acts)
        _note(p, f"{by} gave them Member (in the Discord before invite links)", now)
        _save(cfg)
    _log(f"[DISCORD] {by} gave discord:{name or did} ({did}) the Member role.")
    return acts


def ask_to_apply(did, name, by, now=None):
    """Members from before (gap 1) or who came through a Join only link: the Applicant role and
    the questions for people who joined another way."""
    now = int(time.time() if now is None else now)
    acts = _actions()
    with _lock:
        cfg = load()
        p = _person(cfg, did, name, now)
        if p.get("state") in ("approved", "waiting"):
            raise InviteError("They're already approved or waiting." if p["state"] == "approved"
                              else "They're already waiting for a moderator.")
        p["member"] = True
        p["link"] = p.get("link") or ""
        p["gave"] = _give_roles(cfg, None)
        _lobby(cfg, p, acts)
        _enter_queue(cfg, did, p, acts, now)
        _note(p, f"{by} asked them to apply", now)
        _save(cfg)
    _log(f"[DISCORD] {by} asked discord:{name or did} ({did}) to apply to join.")
    return acts


def set_card(did, channel, message):
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if p is not None:
            p["card"] = {"channel": channel, "id": message}
            _save(cfg)


def set_thread(did, thread):
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if p is not None:
            p["thread"] = thread
            _save(cfg)


def person(did, cfg=None):
    cfg = cfg or load()
    return cfg["people"].get(did)


def flag_minecraft(did, uuid=None, name=None):
    """A Minecraft name (or Java UUID) that belongs to a denied applicant: their Discord id, or None."""
    from core import discordwl
    wl = discordwl.load()
    cfg = load()
    for other, l in wl["links"].items():
        if other == did:
            continue
        p = cfg["people"].get(other) or {}
        if p.get("state") != "denied":
            continue
        if uuid and (l.get("java") or {}).get("uuid") == uuid:
            return other
        names = [(l.get("java") or {}).get("name"), (l.get("bedrock") or {}).get("name")]
        if name and any(n and n.lower() == name.lower() for n in names):
            return other
    return None


def tidy(now=None):
    """Answers kept past `answers_days` after a decision are deleted; held join page answers past
    PAGE_HOLD too."""
    now = time.time() if now is None else now
    with _lock:
        cfg = load()
        changed = False
        keep = cfg["answers_days"] * 86400
        for p in cfg["people"].values():
            if p.get("answers") and p.get("decided_at") and now - p["decided_at"] > keep:
                p.pop("answers")
                _note(p, "answers deleted (kept for the set time after the decision)", now)
                changed = True
        for did in [k for k, v in cfg["pre"].items() if now - int(v.get("at") or 0) > PAGE_HOLD]:
            cfg["pre"].pop(did)
            changed = True
        cfg["sent"] = [x for x in cfg["sent"] if now - int(x.get("at") or 0) < 30 * 86400][-500:]
        if changed:
            _save(cfg)


def due(now=None):
    """What the bot's sweep should do now: (reminders [did], kicks [did], alerts [did])."""
    now = time.time() if now is None else now
    cfg = load()
    remind, kick, alert = [], [], []
    for did, p in cfg["people"].items():
        if p.get("member") is False:
            continue
        if p.get("state") == "applying":
            since = p.get("applying_since") or p.get("at") or now
            if now - since > REMIND_AFTER and not p.get("reminded"):
                remind.append(did)
            if cfg["kick_after_days"] and now - since > cfg["kick_after_days"] * 86400:
                kick.append(did)
        if p.get("state") in ("waiting", "too_new") and now - (p.get("waiting_since") or p.get("at") or now) > WAIT_ALERT \
                and not p.get("alerted"):
            alert.append(did)
    return remind, kick, alert


def mark(did, **kw):
    with _lock:
        cfg = load()
        p = cfg["people"].get(did)
        if p is not None:
            p.update(kw)
            _save(cfg)


def seen(now=None):
    with _lock:
        cfg = load()
        cfg["seen_at"] = int(time.time() if now is None else now)
        _save(cfg)


def waiting(cfg=None):
    cfg = cfg or load()
    return sorted(((did, p) for did, p in cfg["people"].items()
                   if p.get("state") in ("waiting", "too_new") and p.get("member") is not False),
                  key=lambda x: x[1].get("waiting_since") or x[1].get("at") or 0)


def attention(now=None):
    now = time.time() if now is None else now
    cfg = load()
    if not active(cfg):
        return []
    out = []
    late = [p for _, p in waiting(cfg) if now - (p.get("waiting_since") or p.get("at") or now) > WAIT_ALERT]
    if late:
        out.append(f"New members waiting for a moderator for more than {WAIT_ALERT // 3600} hours: {len(late)}. "
                   f"See Panel Settings, Discord, Discord access.")
    gone = [link["name"] for link in cfg["links"].values() if link.get("gone") and not link.get("personal")
            and pages_using(link["id"])]
    if gone:
        out.append("A join page's Discord invite no longer works (" + ", ".join(gone[:3])
                   + "): Discord access, Make a new one like it.")
    return out


# ---------------------------------------------------------------------------
# Join pages: the Discord buttons
# ---------------------------------------------------------------------------
BUTTONS = ("server", "channel")
BUTTON_LABELS = {"server": "Join our Discord", "channel": "Join #{channel} on Discord"}


def clean_buttons(new, old=None):
    """A join page's Discord buttons: {"server": {...}, "channel": {...}}, each {on, label, link
    (link id, "custom" or ""), url (custom only)}."""
    from core import joinpage
    out = {}
    new = new if isinstance(new, dict) else {}
    old = old if isinstance(old, dict) else {}
    cfg = load()
    for b in BUTTONS:
        row = new.get(b) if isinstance(new.get(b), dict) else (old.get(b) or {})
        link = str(row.get("link") or "")
        url_ = ""
        if link == "custom":
            url_ = joinpage.clean_invite(row.get("url"))
            if not url_:
                link = ""
            else:
                lid, _ = find_code(code_of(url_), cfg)
                if lid:
                    link, url_ = lid, ""
        elif link and link not in cfg["links"]:
            raise joinpage.JoinError("That invite link is gone. Pick another.")
        out[b] = {"on": bool(row.get("on")) and bool(link), "label": " ".join(str(row.get("label") or "").split())[:40],
                  "link": link, "url": url_}
    return out


def buttons_of(page_cfg, key=None):
    """The page's saved buttons, or (pages from before 1.36) its typed invite on the server button,
    and for a page that follows Discord access its server's invite on the channel button."""
    b = page_cfg.get("discord_buttons")
    if isinstance(b, dict) and b:
        return {k: dict(b.get(k) or {}) for k in BUTTONS}
    out = {k: {"on": False, "label": "", "link": "", "url": ""} for k in BUTTONS}
    typed = page_cfg.get("discord_invite") or ""
    if typed:
        lid, _ = find_code(code_of(typed))
        out["server"] = {"on": True, "label": "", "link": lid or "custom", "url": "" if lid else typed}
    if page_cfg.get("access") == "discord" and key:
        try:
            from core import discordaccess
            code = discordaccess.invite_for(key)
        except Exception:
            code = ""
        lid, _ = find_code(code) if code else (None, None)
        if lid:
            out["channel"] = {"on": True, "label": "", "link": lid, "url": ""}
    return out


def pages_using(lid):
    try:
        from core import joinpage
        pages = joinpage.load()
    except Exception:
        return []
    out = []
    for key in pages:
        try:
            cfg = joinpage.page(key, pages)
        except Exception:
            continue
        if any((b or {}).get("on") and b.get("link") == lid for b in buttons_of(cfg, key).values()) \
                or cfg.get("link_invite") == lid:
            out.append(key)
    return out


def _server_channel(key):
    """The Discord channel of this Minecraft server (the server list's), or ''."""
    try:
        from core import discordlist
        cfg = discordlist.load()
        for ak, c in (cfg.get("channels") or {}).items():
            if ak == "server:" + key or key in (c.get("servers") or []):
                return c.get("id") or ""
    except Exception:
        pass
    return ""


def _channel_name(key):
    try:
        from core import discordlist
        cfg = discordlist.load()
        for ak, c in (cfg.get("channels") or {}).items():
            if ak == "server:" + key or key in (c.get("servers") or []):
                return c.get("name") or ""
    except Exception:
        pass
    return ""


def visitor_state(did, cfg=None):
    p = (cfg or load())["people"].get(str(did or ""))
    return (p or {}).get("state")


def page_buttons(key, page_cfg, visitor=None):
    """What a join page shows for Discord: {"buttons": [{label, url, note}], "status": text or None,
    "apply": link id or None}. A visitor signed in with Discord who is already in the community
    gets the channel straight away (no invite) and no Discord server button."""
    cfg = load()
    g = guild()
    rows = buttons_of(page_cfg, key)
    did = (visitor or {}).get("id") if (visitor or {}).get("kind") == "discord" else None
    state = visitor_state(did, cfg) if did else None
    in_discord = bool(visitor and visitor.get("kind") == "discord" and visitor.get("member"))
    out, seen_links, apply_link = [], set(), None
    for b in BUTTONS:
        row = rows.get(b) or {}
        if not row.get("on"):
            continue
        link = cfg["links"].get(row.get("link") or "")
        if row.get("link") == "custom":
            target, note = row.get("url") or "", ""
        elif link and not link.get("gone"):
            target, note = url(link), link.get("note") or ""
            if link.get("type") in APPROVAL and (link.get("questions") or link.get("type") == "onboard"):
                apply_link = apply_link or link["id"]
        else:
            continue
        label = row.get("label") or BUTTON_LABELS[b].replace("{channel}", _channel_name(key) or "our channel")
        if in_discord:
            if b == "server":
                continue
            ch = _server_channel(key) or (link or {}).get("channel") or ""
            if g and ch:
                target, note = f"https://discord.com/channels/{g}/{ch}", ""
        if not target or (link and link["id"] in seen_links):
            continue
        if link:
            seen_links.add(link["id"])
        out.append({"label": label, "url": target, "note": note})
    status = None
    if state in ("waiting", "too_new"):
        status = "Your application is waiting for a moderator."
        out = []
    elif state == "applying":
        status = "Answer the questions below (or with Apply to join in our Discord) and a moderator will look at it."
    elif state == "onboarding":
        status = "Finish Discord's Onboarding in our Discord, then a moderator will look at it."
    elif state == "denied":
        status = "Your application to our Discord was turned down."
        out = []
    elif did and did in cfg["pre"]:
        status = "Thanks: your answers are kept. Now join our Discord, and a moderator will let you in."
    questions = (cfg["links"].get(apply_link) or {}).get("questions") or []
    can_apply = bool(apply_link and questions and (not did or (state in (None, "applying") and did not in cfg["pre"])))
    return {"buttons": out, "status": status, "apply": apply_link if can_apply else None,
            "questions": questions if can_apply else []}


def choices_for(key):
    """The join page dropdowns for one server: [{id, name, group, text, gone}] in the order the
    channel button lists them (server channel links first); the server button lists Member first."""
    cfg = load()
    names = _role_names()
    chans = _channel_names()
    out = []
    for lid, link in cfg["links"].items():
        if link.get("personal"):
            continue
        l2 = dict(link, channel_name=chans.get(link.get("channel")) or "")
        out.append({"id": lid, "name": link.get("name") or link.get("code"), "group": group_of(link, key),
                    "text": describe(l2, names, cfg), "type": link.get("type"), "gone": bool(link.get("gone"))})
    order = {"server": 0, "member": 1, "role": 2, "applicant": 3, "other": 4}
    return sorted(out, key=lambda x: (order.get(x["group"], 9), x["name"].lower()))


def _role_names():
    try:
        from core import discordbot
        g = guild()
        st = discordbot._status.get("guilds") or {}
        return {r["id"]: r["name"] for r in (st.get(g) or {}).get("roles") or []}
    except Exception:
        return {}


_chan_cache = {"at": 0, "names": {}}


def _channel_names():
    if time.time() - _chan_cache["at"] < 60:
        return _chan_cache["names"]
    try:
        from core import discordbot_wl
        names = {c["id"]: c["name"] for c in discordbot_wl.channels(guild())}
    except Exception:
        names = {}
    _chan_cache.update(at=time.time(), names=names)
    return names


# ---------------------------------------------------------------------------
# Send invite: the message
# ---------------------------------------------------------------------------
def _kind_of(link):
    return "page" if not link else ("approve" if link.get("type") == "approve" else link.get("type") or "join")


def next_steps(link):
    if not link:
        return ""
    if link.get("type") == "approve" and link.get("questions"):
        return NEXT_STEPS["approve_q"]
    return NEXT_STEPS.get(link.get("type") or "join", "")


def fill(tmpl, values):
    """Fills {placeholders}. A line whose placeholder came out empty is left out ({name} only drops
    itself, with the space before it)."""
    out = []
    for line in str(tmpl or "").split("\n"):
        line = re.sub(r" ?\{name\}", (" " + values["name"]) if values.get("name") else "", line)
        missing = False

        def sub(m):
            nonlocal missing
            k = m.group(1)
            v = values.get(k)
            if not v:
                missing = True
                return ""
            return str(v)
        line = re.sub(r"\{(" + "|".join(PLACEHOLDERS) + r")\}", sub, line)
        if missing:
            continue
        out.append(line)
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def message_values(key, page_cfg, link, sender, name=""):
    """{placeholder: value} for a server and a link, and the lines left out and why."""
    from core import joinpage
    omitted = []
    try:
        s = joinpage.summary(key)
    except Exception:
        s = {}
    values = {"name": " ".join(str(name or "").split())[:40], "sender": sender,
              "server": "", "edition": s.get("edition") or "", "version": s.get("minecraft") or "",
              "community": _community_name(), "next_steps": next_steps(link) if link else ""}
    try:
        view_title = joinpage.public_view(page_cfg, s, key=key)["title"] if s else ""
    except Exception:
        view_title = ""
    values["server"] = view_title or key.split("/")[-1]
    if page_cfg.get("enabled"):
        try:
            from core import joinsite
            base = joinsite.public_base()
        except Exception:
            base = None
        values["join_page"] = f"{base}/join/{joinpage.path_of(page_cfg)}" if base else ""
        if not base:
            omitted.append("the join page link (no join pages address is set)")
    else:
        values["join_page"] = ""
        omitted.append("the join page link (this server has no join page)")
    page_link = None
    pb = buttons_of(page_cfg, key).get("server") or {}
    if pb.get("on") and pb.get("link") not in ("", "custom"):
        page_link = load()["links"].get(pb["link"])
    approval = (link or page_link or {}).get("type") in APPROVAL
    hidden = page_cfg.get("access", "anyone") != "anyone" or not page_cfg.get("enabled")
    if hidden or approval:
        omitted.append("the server address (" + ("the join page shows it only after signing in" if hidden and
                                                 page_cfg.get("enabled") else "a moderator lets new people in first"
                                                 if approval else "the server has no public join page") + ")")
        values["address"] = ""
    else:
        try:
            a = joinpage.addresses(page_cfg, s, key=key)
            values["address"] = a.get("java") or (f"{a['bedrock']['host']} port {a['bedrock']['port']}"
                                                  if a.get("bedrock") else "")
        except Exception:
            values["address"] = ""
    return values, omitted, page_link


def _community_name():
    try:
        from core import discordbot
        return (discordbot._status.get("guilds", {}).get(guild()) or {}).get("name") or "our Discord"
    except Exception:
        return "our Discord"


def preview(key, page_cfg, what, sender, name="", subject=None, text=None):
    """The message for Send invite, with placeholders filled. `what`: "page" or a link id. The
    invite of an Auto member link shows as a placeholder: the personal copy is made on send."""
    cfg = load()
    link = cfg["links"].get(what) if what != "page" else None
    if what != "page" and not link:
        raise InviteError("That invite link is gone.")
    if link and link.get("gone"):
        raise InviteError("That invite link no longer works. Make a new one like it first.")
    values, omitted, page_link = message_values(key, page_cfg, link, sender, name)
    kind = _kind_of(link)
    t = template(kind, key, cfg)
    subject = t["subject"] if subject is None else subject
    text = t["text"] if text is None else text
    inv = link or page_link
    if inv and inv.get("type") == "auto":
        values["invite"] = "(a personal link, made when you send: one use, 7 days)"
    else:
        values["invite"] = url(inv) if inv else ""
    if kind == "page" and page_link:
        values["next_steps"] = next_steps(page_link)
    if not values["invite"]:
        omitted.append("the Discord invite (pick one on the join page or send a link)")
    return {"subject": fill(subject, values)[:SUBJECT_MAX], "text": fill(text, values)[:TEMPLATE_MAX + 500],
            "template": {"subject": subject, "text": text}, "kind": kind, "omitted": omitted,
            "personal": bool(inv and inv.get("type") == "auto")}


SEND_LIMIT = 20                     # invites one account may send in an hour (the design's limit)


def sends_last_hour(by, now=None):
    """How many invites `by` sent in the last hour (from the record of sends)."""
    since = (now or time.time()) - 3600
    return sum(1 for s in load()["sent"] if s.get("by") == by and (s.get("at") or 0) >= since)


def record_send(key, what, by, name, via):
    with _lock:
        cfg = load()
        cfg["sent"].append({"at": int(time.time()), "by": by, "server": key, "what": what, "for": str(name or "")[:40],
                            "via": via})
        cfg["sent"] = cfg["sent"][-500:]
        _save(cfg)
    _log(f"[DISCORD] {by} sent an invite to {name or 'someone'} for {key.split('/')[-1]} ({via}).")


# ---------------------------------------------------------------------------
# Moving the old invite settings across (first start on 1.36)
# ---------------------------------------------------------------------------
def migrate():
    """Once: Whitelist by Discord's invite table, Discord access's invite per role and the
    moderators' settings become invite links and Applicant settings. The old fields stay in their
    files, so going back to 1.35 still works."""
    with _lock:
        cfg = load()
        if cfg["migrated"]:
            return []
        moved = []
        try:
            from core import discordaccess, discordwl
            wl = discordwl.load()
            acc = discordaccess.load()
        except Exception:
            return []
        by_code = {}
        for code, row in (wl.get("invites") or {}).items():
            if not CODE_RE.match(str(code)) or not isinstance(row, dict):
                continue
            trusted = row.get("trust") == "trusted"
            link = _clean_link({"name": row.get("label") or f"Invite {code}", "type": "auto" if trusted and row.get("role")
                                else "join", "give": [row["role"]] if row.get("role") else [],
                                "min_age_days": wl.get("min_age_days") if trusted else 0})
            if trusted and not row.get("role"):
                link["trusted_only"] = True        # trusted for the whitelist, gave no role: kept as it was
            by_code[code] = link
        for role, code in (acc.get("invites") or {}).items():
            if not CODE_RE.match(str(code)):
                continue
            link = by_code.get(code) or _clean_link({"type": "auto", "give": [role]})
            link["name"] = "Discord access invite" if link.get("name", "").startswith(("Invite ", "made by")) \
                or link.get("name") in ("", "Invite", "made by Discord access") else link["name"]
            link["type"], link["give"] = "auto", [role]
            by_code[code] = link
        for code, link in by_code.items():
            if find_code(code, cfg)[0]:
                continue
            lid = _new_id(cfg)
            link.update(id=lid, code=code, channel="", max_uses=0, discord_expires_at=None, made=False, by="1.36",
                        at=int(time.time()), uses=0, gone=None, personal=None)
            cfg["links"][lid] = link
            moved.append(f"{link['name']} ({code}): {TYPE_LABELS[link['type']]}")
        if not cfg["approvers"] and wl.get("approvers"):
            cfg["approvers"] = list(wl["approvers"])
        if not cfg["mod_channel"] and wl.get("mod_channel"):
            cfg["mod_channel"] = wl["mod_channel"]
        if wl.get("approve_role") and not cfg["approve_give"]:
            cfg["approve_give"] = [wl["approve_role"]]
        if wl.get("remove_roles") and not cfg["approve_take"]:
            cfg["approve_take"] = list(wl["remove_roles"])
            if not cfg["applicant_role"] and len(wl["remove_roles"]) == 1:
                cfg["applicant_role"] = wl["remove_roles"][0]
        if cfg["links"] and not cfg["since"]:
            cfg["since"] = int(time.time())
        cfg["migrated"] = True
        _save(cfg)
    for m in moved:
        _log(f"[DISCORD] 1.36: the invite {m} is now an invite link under Discord access.")
    return moved


# ---------------------------------------------------------------------------
# What the settings page shows
# ---------------------------------------------------------------------------
def _person_view(did, p, cfg, names, prompts=None):
    link = cfg["links"].get(p.get("link") or "") or {}
    picks = lambda roles: [names.get(r, r) for r in roles or [] if r != cfg["applicant_role"]]  # noqa: E731
    out = {"id": did, "name": p.get("name") or did, "state": p.get("state"), "member": p.get("member", True),
           "link": link.get("name") or ("an invite the panel couldn't tell" if p.get("unplaced") else ""),
           "unplaced": bool(p.get("unplaced")), "young": bool(p.get("young")),
           "age_days": int(account_age_days(did)), "answers": p.get("answers") or [],
           "answered_on": p.get("answered_on"), "decided": p.get("decided"),
           "waiting_since": p.get("waiting_since"), "joins": len(p.get("joins") or []),
           "leaves": len(p.get("leaves") or []), "history": list(p.get("history") or [])[-12:],
           "picks_first": picks(p.get("picks_first")) if p.get("picks_first") is not None else None,
           "picks_later": [picks(x.get("roles")) for x in p.get("picks_later") or []],
           "same_as": p.get("same_as") or [], "allowed_again": bool(p.get("allowed_again")),
           "reapply_at": p.get("reapply_at")}
    out["denied_before"] = [h["what"] for h in p.get("history") or [] if h["what"].startswith("denied")]
    flagged = flag_minecraft(did, *_mc_of(did))
    out["mc_flag"] = (cfg["people"].get(flagged) or {}).get("name") or flagged if flagged else None
    return out


def _mc_of(did):
    try:
        from core import discordwl
        l = discordwl.load()["links"].get(did) or {}
        return (l.get("java") or {}).get("uuid"), (l.get("java") or {}).get("name") or (l.get("bedrock") or {}).get("name")
    except Exception:
        return None, None


def public(cfg=None):
    cfg = cfg or load()
    names = _role_names()
    chans = _channel_names()
    links = []
    for lid, link in cfg["links"].items():
        if link.get("personal"):
            continue
        l2 = dict(link, channel_name=chans.get(link.get("channel")) or "")
        links.append(dict({k: v for k, v in link.items()}, url=url(link), text=describe(l2, names, cfg),
                          group=group_of(link), pages=pages_using(lid), channel_name=l2["channel_name"],
                          type_label=TYPE_LABELS.get(link.get("type"), "")))
    links.sort(key=lambda x: (x.get("at") or 0))
    people = [_person_view(did, p, cfg, names) for did, p in sorted(cfg["people"].items(),
              key=lambda x: -(x[1].get("at") or 0))[:300]]
    return {k: cfg[k] for k in ("applicant_role", "approvers", "approve_give", "approve_take", "apply_message",
                                "mod_channel", "apply_channel", "talk", "unplaced", "other_link", "answers_days",
                                "kick_after_days", "since", "updated", "updated_by")} | {
        "links": links, "people": people,
        "waiting": [_person_view(did, p, cfg, names) for did, p in waiting(cfg)],
        "applying": sum(1 for p in cfg["people"].values()
                        if p.get("state") == "applying" and p.get("member") is not False),
        "personal_open": sum(1 for link in cfg["links"].values() if link.get("personal") and not link.get("gone")),
        "templates": {k: template(k, None, cfg) for k in KINDS}, "default_templates": DEFAULT_TEMPLATES,
        "custom_templates": sorted(cfg["templates"]), "type_labels": TYPE_LABELS,
        "default_questions": default_questions(cfg), "suggested_questions": SUGGESTED_QUESTIONS, "placeholders": list(PLACEHOLDERS),
        "active": active(cfg)}
