"""The bot's side of invite links (1.36): placing new members, the moderators' requests (Approve,
Deny, Talk to them), Apply to join (the button and its form), making and deleting invites, and the
sweep (reminders, alerts, links that ended, joins while the panel was off).

Rules and state live in core/discordinvites.py; this module only talks to Discord.
"""
import threading
import time

from core import discordbot as bot
from core import discordinvites as inv

DEFERRED = 5
UPDATE_MESSAGE = 7
MODAL = 9
ADMINISTRATOR = 8
APPLY_ID, FORM_ID = "rpinv:apply", "rpinv:form"
APPLY_TEXT = ("**Apply to join**\nNew here? Press the button and answer a few questions. A moderator "
              "reads every application and lets people in.")
SWEEP_EVERY = 60
USES_EVERY = 300
ONBOARDING_CACHE = 600
CATCHUP_PAGES = 10

_onboarding = {"at": 0, "guild": None, "on": True}
_sweep = {"uses": 0, "tidy": 0, "onboard": 0}


class InviteBotError(inv.InviteError):
    pass


def _token():
    return bot.load()["token"]


def _api(method, path, body=None, token=None):
    return bot.api(method, path, body, token=token or _token())


def _reply(text, components=None):
    r = bot._reply(text, True)
    if components:
        r["data"]["components"] = components
    return r


def _buttons(items):
    rows = []
    for i in range(0, min(len(items), 25), 5):
        rows.append({"type": 1, "components": [{"type": 2, "style": st, "label": label[:80], "custom_id": cid[:100]}
                                               for cid, label, st in items[i:i + 5]]})
    return rows


def _who(d):
    did, name = bot._who(d)
    return did, name


def _roles(d):
    return [str(r) for r in (d.get("member") or {}).get("roles") or []]


def _is_admin(d):
    try:
        return bool(int((d.get("member") or {}).get("permissions") or 0) & ADMINISTRATOR)
    except (TypeError, ValueError):
        return False


def _online():
    token = _token()
    if not token or bot._status.get("state") != "online":
        raise InviteBotError("The Discord bot isn't connected. Set it up under Discord bot first.")
    return token


# ---------------------------------------------------------------------------
# Making and deleting invites
# ---------------------------------------------------------------------------
def default_channel(link_type, give=(), token=None, g=None):
    """Where a new invite lands: approval links the Apply channel (else the first text channel),
    role links that role's channel on the server list (else the first text channel)."""
    cfg = inv.load()
    if link_type in inv.APPROVAL and cfg["apply_channel"]:
        return cfg["apply_channel"]
    if link_type == "auto":
        try:
            from core import discordlist
            for r in give or ():
                ch = discordlist.channel_for_role(r)
                if ch:
                    return ch
        except Exception:
            pass
    g = g or inv.guild()
    try:
        chans = _api("GET", f"/guilds/{g}/channels", token=token) or []
    except bot.ApiError as e:
        raise InviteBotError(f"Discord didn't list the channels: {e}")
    text = [c for c in chans if isinstance(c, dict) and c.get("type") == 0]
    if not text:
        raise InviteBotError("The Discord server has no text channel for an invite.")
    return str(sorted(text, key=lambda c: int(c.get("position") or 0))[0]["id"])


def create_invite(channel, max_age=0, max_uses=0, token=None):
    """-> (code, expires_at or None)."""
    try:
        got = _api("POST", f"/channels/{channel}/invites", {"max_age": int(max_age), "max_uses": int(max_uses),
                                                           "unique": True}, token=token) or {}
    except bot.ApiError as e:
        raise InviteBotError(f"Discord didn't make the invite: {e}. The bot needs Create Invite in that channel.")
    code = str(got.get("code") or "")
    if not inv.CODE_RE.match(code):
        raise InviteBotError("Discord didn't say which invite it made.")
    return code, (int(time.time()) + int(max_age)) if max_age else None


def _limits(days, uses):
    try:
        days = max(0, min(7, int(days or 0)))
        uses = max(0, min(inv.DISCORD_MAX_USES, int(uses or 0)))
    except (TypeError, ValueError):
        raise InviteBotError("Use numbers for the days and uses.")
    return days * 86400, uses


def make_link(fields, actor="?", channel=None, days=0, uses=0):
    """Makes a Discord invite and keeps it as a link with these settings. -> link id."""
    token = _online()
    g = inv.guild()
    if not g:
        raise InviteBotError("Choose your community's Discord server first.")
    check = inv._clean_link(fields)
    if check["type"] in inv.APPROVAL and not inv.load()["applicant_role"]:
        raise InviteBotError("Choose or make the Applicant role first (Discord access, Applicants).")
    channel = inv._id(channel, "channel") or default_channel(check["type"], check.get("give"), token, g)
    max_age, max_uses = _limits(days, uses)
    code, expires = create_invite(channel, max_age, max_uses, token)
    _track(g, code, 0)
    return inv.add_link(code, fields, actor, True, channel, max_uses, expires)


def adopt(code, fields, actor="?"):
    """An invite made in Discord itself becomes one of the panel's links."""
    _online()
    code = inv.code_of(code)
    if not code:
        raise InviteBotError("Paste a Discord invite link or code.")
    got = {i["code"]: i for i in invites_now()}
    if code not in got:
        raise InviteBotError("That invite isn't one of your Discord server's invites (or it ended).")
    i = got[code]
    return inv.add_link(code, fields, actor, False, i.get("channel") or "", i.get("max_uses") or 0,
                        _parse_time(i.get("expires")))


def _parse_time(text):
    if not text:
        return None
    try:
        from datetime import datetime
        return int(datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def remake(lid, actor="?", days=None, uses=None):
    """Make a new one like it: a fresh invite for the same link (join pages keep it)."""
    token = _online()
    cfg = inv.load()
    link = cfg["links"].get(lid)
    if not link:
        raise InviteBotError("That invite link is gone.")
    channel = link.get("channel") or default_channel(link["type"], link.get("give"), token)
    max_age, max_uses = _limits(7 if days is None and link.get("discord_expires_at") else days or 0,
                                link.get("max_uses") if uses is None else uses)
    code, expires = create_invite(channel, max_age, max_uses, token)
    _delete_invite(link.get("code"), token)
    _track(inv.guild(), code, 0)
    return inv.swap_code(lid, code, channel, max_uses, expires, actor)


def delete_link(lid, actor="?", keep_in_discord=False):
    cfg = inv.load()
    link = cfg["links"].get(lid)
    if not link:
        raise InviteBotError("That invite link is gone.")
    if not keep_in_discord and link.get("code") and not link.get("gone"):
        _delete_invite(link["code"], _online())
    return inv.drop_link(lid, actor)


def _delete_invite(code, token=None):
    if not code:
        return
    try:
        _api("DELETE", f"/invites/{code}", token=token)
    except bot.ApiError as e:
        if e.status != 404:
            bot._log(f"[DISCORD] Couldn't delete the invite {code}: {e}")


def personal_copy(lid, actor="?", name=""):
    """Send invite with an Auto member link: a one-use, 7-day copy with the same settings, so a
    forwarded message can't let a crowd in. -> its URL."""
    token = _online()
    cfg = inv.load()
    link = cfg["links"].get(lid)
    if not link:
        raise InviteBotError("That invite link is gone.")
    channel = link.get("channel") or default_channel(link["type"], link.get("give"), token)
    code, expires = create_invite(channel, inv.PERSONAL_DAYS * 86400, 1, token)
    _track(inv.guild(), code, 0)
    fields = {k: link.get(k) for k in ("type", "give", "take", "deny", "min_age_days", "reapply_days", "questions",
                                       "note")}
    fields["name"] = f"{link.get('name')} for {name or 'someone'}"[:inv.NAME_MAX]
    inv.add_link(code, fields, actor, True, channel, 1, expires, personal=lid)
    return f"https://discord.gg/{code}"


def invites_now(g=None, token=None):
    """[{code, uses, max_uses, inviter, expires, channel}] of the Discord server's invites."""
    g = g or inv.guild()
    token = token or _token()
    if not g or not token:
        return []
    try:
        got = _api("GET", f"/guilds/{g}/invites", token=token) or []
    except bot.ApiError:
        return []
    return [{"code": str(i.get("code")), "uses": int(i.get("uses") or 0), "max_uses": int(i.get("max_uses") or 0),
             "inviter": str((i.get("inviter") or {}).get("username") or ""), "expires": i.get("expires_at"),
             "channel": str((i.get("channel") or {}).get("id") or ""),
             "channel_name": str((i.get("channel") or {}).get("name") or "")}
            for i in got if isinstance(i, dict) and i.get("code")]


def _track(g, code, uses):
    """A new invite the panel made: counted from now, so its first use is told apart."""
    try:
        from core import discordbot_wl
        with discordbot_wl._invite_lock:
            discordbot_wl._invites.setdefault(g, {})[code] = uses
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Placing a new member and acting on the answer
# ---------------------------------------------------------------------------
def onboarding_on(g, token):
    """Is Discord's Onboarding turned on in the server? (Cached; an Onboarding + approve link acts
    as Approve by hand when it's off: gap 3.)"""
    if _onboarding["guild"] == g and time.time() - _onboarding["at"] < ONBOARDING_CACHE:
        return _onboarding["on"]
    try:
        got = _api("GET", f"/guilds/{g}/onboarding", token=token) or {}
        on = bool(got.get("enabled"))
    except bot.ApiError:
        on = True                       # can't tell: wait for Discord's "completed" flag as planned
    _onboarding.update(at=time.time(), guild=g, on=on)
    return on


def member_added(g, d, code, token):
    """GUILD_MEMBER_ADD while invite links are on. -> the actions taken (for Whitelist by Discord)."""
    user = d.get("user") or {}
    did = str(user.get("id") or "")
    name = str(user.get("global_name") or user.get("username") or did)[:40]
    cfg = inv.load()
    if cfg["since"] and _joined_at(d) and _joined_at(d) < cfg["since"]:
        return None
    acts = inv.joined(did, name, code, flags=int(d.get("flags") or 0), pending=bool(d.get("pending")),
                      onboarding_on=onboarding_on(g, token))
    run(g, did, acts, token, name)
    return acts


def _joined_at(d):
    return _parse_time(d.get("joined_at"))


def member_updated(g, d, token):
    """GUILD_MEMBER_UPDATE: someone finished Onboarding (and the rules screen)."""
    user = d.get("user") or {}
    did = str(user.get("id") or "")
    p = inv.person(did)
    if not p:
        return
    roles = [str(r) for r in d.get("roles") or []]
    flags = int(d.get("flags") or 0)
    if p.get("state") == "onboarding":
        acts = inv.onboarded(did, roles, flags, bool(d.get("pending")))
        if acts:
            run(g, did, acts, token, p.get("name"))


def run(g, did, acts, token, name=None):
    """Carries out what discordinvites decided: roles, kick or ban, the moderators' card, a DM, the
    whitelist's trust."""
    if not acts:
        return
    name = name or (inv.person(did) or {}).get("name") or did
    for r in acts["remove"]:
        try:
            _api("DELETE", f"/guilds/{g}/members/{did}/roles/{r}", token=token)
        except bot.ApiError as e:
            if e.status != 404:
                bot._log(f"[DISCORD] Couldn't take a role from {name}: {e}")
    for r in acts["add"]:
        try:
            _api("PUT", f"/guilds/{g}/members/{did}/roles/{r}", token=token)
        except bot.ApiError as e:
            bot._log(f"[DISCORD] Couldn't give {name} a role ({r}): {e}. The bot's role must sit above it, "
                     "with Manage Roles.")
    if acts["trusted"] is not None:
        _whitelist_trust(did, acts["trusted"])
    if acts["remind"]:
        tell_to_apply(did, token)
    if acts["post"]:
        post_card(did, token)
    if acts["kick"] or acts["ban"]:
        _dm(did, "Your request to join our Discord was turned down.", token=token)
        try:
            if acts["ban"]:
                _api("PUT", f"/guilds/{g}/bans/{did}", {}, token=token)
            else:
                _api("DELETE", f"/guilds/{g}/members/{did}", token=token)
        except bot.ApiError as e:
            bot._log(f"[DISCORD] Couldn't {'ban' if acts['ban'] else 'kick'} {name}: {e}. The bot needs "
                     f"{'Ban' if acts['ban'] else 'Kick'} Members.")
    if acts["add"] or acts["remove"]:
        try:
            from core import discordbot_wl
            discordbot_wl.read_member(did, token, g)
        except Exception:
            pass


def _whitelist_trust(did, trusted):
    """One approval counts for Whitelist by Discord too (Approve by hand, Auto member)."""
    try:
        from core import discordwl
        discordwl.trust(did, trusted, (inv.person(did) or {}).get("decided", {}) or {})
    except Exception as e:                       # noqa: BLE001
        bot._log(f"[DISCORD] Couldn't tell Whitelist by Discord about {did}: {e}")


def _dm(did, text, components=None, token=None):
    try:
        ch = _api("POST", "/users/@me/channels", {"recipient_id": did}, token=token) or {}
        body = {"content": text[:1900], "allowed_mentions": {"parse": []}}
        if components:
            body["components"] = components
        _api("POST", f"/channels/{ch.get('id')}/messages", body, token=token)
        return True
    except bot.ApiError:
        return False                     # their DMs are closed: the Apply button in the channel still works


def tell_to_apply(did, token=None, again=False):
    cfg = inv.load()
    p = cfg["people"].get(did) or {}
    n = len(inv.questions_for(cfg, p))
    where = f" (or press Apply to join in <#{cfg['apply_channel']}>)" if cfg["apply_channel"] else ""
    text = ("A reminder: " if again else "Welcome! ") + f"to be let in, answer {n} short question{'s' if n != 1 else ''}" \
        + f"{where}. A moderator reads every application."
    return _dm(did, text, _buttons([(APPLY_ID, "Apply to join", 1)]), token)


def dm_member(did, text, token=None):
    """Send invite by Discord DM: only people who share a server with the bot can get one."""
    if not _dm(did, text, token=token or _online()):
        raise InviteBotError("Discord didn't deliver the message: they need to share a Discord server with the bot "
                             "and allow direct messages. Copy the message instead.")


def find_member(name, token=None):
    """A Discord username -> (id, display name) of a member of the community's server, or None."""
    token = token or _online()
    g = inv.guild()
    q = str(name or "").strip().lstrip("@")
    if not q or not g:
        return None
    if inv.ID_RE.match(q):
        try:
            m = _api("GET", f"/guilds/{g}/members/{q}", token=token) or {}
            u = m.get("user") or {}
            return str(u.get("id")), str(u.get("global_name") or u.get("username") or q)
        except bot.ApiError:
            return None
    try:
        got = _api("GET", f"/guilds/{g}/members/search?query={_quote(q)}&limit=5", token=token) or []
    except bot.ApiError:
        return None
    for m in got:
        u = m.get("user") or {}
        if str(u.get("username") or "").lower() == q.lower() or str(u.get("global_name") or "").lower() == q.lower():
            return str(u.get("id")), str(u.get("global_name") or u.get("username"))
    return None


def members_without_member(token=None, pages=5):
    """Gap 1: members without the Member role (and not waiting or decided) -> [{id, name, joined,
    roles}]. Listing members needs the Server Members Intent."""
    token = token or _online()
    g = inv.guild()
    m_role = inv.member_role()
    if not m_role:
        raise InviteBotError("Choose the Member role under Discord access first.")
    cfg = inv.load()
    names = inv._role_names()
    after, out = "0", []
    for _ in range(pages):
        try:
            got = _api("GET", f"/guilds/{g}/members?limit=1000&after={after}", token=token) or []
        except bot.ApiError as e:
            raise InviteBotError(f"Discord didn't list the members: {e}. Turn on the Server Members Intent in the "
                                 "Developer Portal (Bot, Privileged Gateway Intents).")
        for m in got:
            u = m.get("user") or {}
            did = str(u.get("id") or "")
            after = max(after, did, key=int)
            roles = [str(r) for r in m.get("roles") or []]
            p = cfg["people"].get(did) or {}
            if u.get("bot") or m_role in roles or p.get("state") in ("waiting", "applying", "onboarding", "approved",
                                                                       "denied", "too_new"):
                continue
            out.append({"id": did, "name": str(m.get("nick") or u.get("global_name") or u.get("username") or did)[:40],
                        "joined": _joined_at(m), "roles": [names.get(r, r) for r in roles][:10]})
        if len(got) < 1000:
            break
    return sorted(out, key=lambda x: x["joined"] or 0)[:500]


def _quote(s):
    import urllib.parse
    return urllib.parse.quote(s[:32])


# ---------------------------------------------------------------------------
# The moderators' card
# ---------------------------------------------------------------------------
def card_text(did, cfg=None):
    cfg = cfg or inv.load()
    p = cfg["people"].get(did) or {}
    names = inv._role_names()
    v = inv._person_view(did, p, cfg, names)
    lines = [f"<@{did}> ({v['name']}) wants to join"
             + (f" through **{v['link']}**" if v["link"] else "") + f". Discord account {v['age_days']} days old."]
    flags = []
    if v["unplaced"]:
        flags.append("the panel couldn't tell which invite they used")
    if v["young"]:
        flags.append("came through an Auto member link but the account is too new for it")
    if p.get("state") == "too_new":
        flags.append("account too new to apply")
    if v["joins"] > 1:
        flags.append(f"joined {v['joins']} times")
    if v["denied_before"]:
        flags.append("denied before: " + v["denied_before"][-1])
    if v["mc_flag"]:
        flags.append(f"their Minecraft name belongs to {v['mc_flag']}, who was denied")
    if v["same_as"]:
        flags.append("marked as the same person as " + ", ".join(f"<@{x}>" for x in v["same_as"][:3]))
    if flags:
        lines.append("⚠️ " + "; ".join(flags) + ".")
    if v["picks_first"] is not None:
        lines.append("Onboarding picks: " + (", ".join(v["picks_first"]) or "none"))
    for qa in v["answers"]:
        a = qa["a"] if len(qa["a"]) <= 300 else qa["a"][:300] + "… (the rest in the panel)"
        lines.append(f"**{qa['q']}**\n> " + a.replace("\n", "\n> "))
    if p.get("state") == "applying":
        lines.append("_Hasn't answered the questions yet._")
    return "\n".join(lines)[:1900]


def card_buttons(did, cfg=None):
    cfg = cfg or inv.load()
    items = [(f"rpinv:ok:{did}", "Approve", 3), (f"rpinv:no:{did}", "Deny", 4)]
    if cfg["talk"] and cfg["apply_channel"]:
        items.append((f"rpinv:talk:{did}", "Talk to them", 2))
    return _buttons(items)


def post_card(did, token=None):
    cfg = inv.load()
    p = cfg["people"].get(did) or {}
    ch = cfg["mod_channel"]
    if not ch:
        return
    body = {"content": card_text(did, cfg), "allowed_mentions": {"parse": []}}
    open_ = p.get("state") in ("waiting", "too_new")
    body["components"] = card_buttons(did, cfg) if open_ else []
    if not open_ and p.get("decided"):
        dec = p["decided"]
        body["content"] = (body["content"] + "\n**" + ("Approved" if dec.get("approve") else "Denied")
                           + f" by {dec.get('by')}" + (f": {dec['reason']}" if dec.get("reason") else "") + ".**")[:1900]
    card = p.get("card") or {}
    try:
        if card.get("id") and card.get("channel") == ch:
            try:
                _api("PATCH", f"/channels/{ch}/messages/{card['id']}", body, token=token)
                if not open_ or p.get("state") == "too_new":
                    return
                # A new request from the same person goes to the bottom, where moderators look
                _api("DELETE", f"/channels/{ch}/messages/{card['id']}", token=token)
            except bot.ApiError as e:
                if e.status != 404:
                    raise
        if not open_:
            return
        got = _api("POST", f"/channels/{ch}/messages", body, token=token) or {}
        inv.set_card(did, ch, str(got.get("id") or ""))
    except bot.ApiError as e:
        bot._log(f"[DISCORD] Couldn't post the request in the moderators' channel: {e}")


def post_apply_button(channel, text=None):
    token = _online()
    channel = inv._id(channel, "channel")
    if not channel:
        raise InviteBotError("Choose the channel for the Apply to join button.")
    body = {"content": (text or APPLY_TEXT)[:1900], "allowed_mentions": {"parse": []},
            "components": _buttons([(APPLY_ID, "Apply to join", 1)])}
    try:
        got = _api("POST", f"/channels/{channel}/messages", body, token=token) or {}
    except bot.ApiError as e:
        raise InviteBotError(f"Discord didn't take the message: {e}. The bot needs to see and send messages in "
                             "that channel.")
    with inv._lock:
        cfg = inv.load()
        cfg["apply_channel"] = channel
        cfg["apply_message"] = str(got.get("id") or "")
        inv._save(cfg)
    return cfg["apply_message"]


def act(did, what, by, reason="", token=None):
    """A moderator's action from the panel or Discord -> short text."""
    g = inv.guild()
    token = token or _token()
    p = inv.person(did) or {}
    name = p.get("name") or did
    text = ""
    if what in ("approve", "deny"):
        acts, text = inv.decide(did, what == "approve", by, reason)
        if what == "approve":
            _dm(did, "You're in! A moderator approved you: welcome to the community.", token=token)
    elif what == "undo":
        acts = inv.undo(did, by)
        text = f"Approval undone by {by}: waiting again."
    elif what == "allow_again":
        acts = inv.allow_again(did, by)
        text = f"{by} let them apply again."
        if (inv.person(did) or {}).get("state") == "applying":
            acts["remind"] = True
    elif what == "give_member":
        acts = inv.give_member(did, name, by)
        text = f"{by} gave them Member."
    elif what == "ask_to_apply":
        acts = inv.ask_to_apply(did, name, by)
        text = f"{by} asked them to apply."
    else:
        raise InviteBotError("Unknown action.")
    if token and g:
        run(g, did, acts, token, name)
    return text


# ---------------------------------------------------------------------------
# Interactions (custom ids rpinv:...)
# ---------------------------------------------------------------------------
def answer(d, now=None):
    data = d.get("data") or {}
    cid = str(data.get("custom_id") or "")
    t = d.get("type")
    if t == 3 and cid == APPLY_ID:
        return _apply_form(d)
    if t == 5 and cid == FORM_ID:
        return _apply_sent(d, data)
    if t == 3 and cid.startswith(("rpinv:ok:", "rpinv:no:", "rpinv:talk:")):
        _, verb, did = cid.split(":", 2)
        if str(d.get("guild_id") or "") != inv.guild():
            return _reply("Use this in the community's Discord server."), None
        if not inv.may_decide(_roles(d), _is_admin(d)):
            return _reply("Only moderators can do that."), None
        if verb == "no":
            return {"type": MODAL, "data": {"custom_id": f"rpinv:deny:{did}", "title": "Deny this request",
                                            "components": [{"type": 1, "components": [
                                                {"type": 4, "custom_id": "reason", "label": "Why (only moderators see it)",
                                                 "style": 2, "required": False, "max_length": 300}]}]}}, None
        if verb == "talk":
            return _talk(d, did)
        return _decide(d, did, True, "")
    if t == 5 and cid.startswith("rpinv:deny:"):
        did = cid[len("rpinv:deny:"):]
        if not inv.may_decide(_roles(d), _is_admin(d)):
            return _reply("Only moderators can do that."), None
        reason = ""
        for row in data.get("components") or []:
            for c in row.get("components") or []:
                if c.get("custom_id") == "reason":
                    reason = str(c.get("value") or "")
        return _decide(d, did, False, reason)
    return _reply("That button is from an older version of this panel."), None


def _decide(d, did, approve, reason):
    _, by = _who(d)
    token = _token()
    try:
        text = act(did, "approve" if approve else "deny", f"discord:{by}", reason, token)
    except inv.InviteError as e:
        return _reply(str(e)), None
    body = {"content": (card_text(did) + f"\n**{text}**")[:1900], "components": [], "allowed_mentions": {"parse": []}}
    return {"type": UPDATE_MESSAGE, "data": body}, None


def _apply_form(d):
    did, _ = _who(d)
    ok, why, qs = inv.may_apply(did)
    if not ok:
        return _reply(why), None
    rows = []
    for i, q in enumerate(qs[:inv.QUESTIONS_MAX]):
        c = {"type": 4, "custom_id": f"q{i}", "label": q["label"][:inv.LABEL_MAX],
             "style": 2 if q.get("style") == "paragraph" else 1, "required": bool(q.get("required", True)),
             "max_length": int(q.get("max") or inv.ANSWER_MAX)}
        if q.get("hint"):
            c["placeholder"] = q["hint"][:inv.HINT_MAX]
        rows.append({"type": 1, "components": [c]})
    return {"type": MODAL, "data": {"custom_id": FORM_ID, "title": "Apply to join", "components": rows}}, None


def _apply_sent(d, data):
    did, name = _who(d)
    values = {}
    for row in data.get("components") or []:
        for c in row.get("components") or []:
            values[str(c.get("custom_id"))] = str(c.get("value") or "")
    answers = [values.get(f"q{i}", "") for i in range(inv.QUESTIONS_MAX)]
    try:
        inv.apply(did, name, answers, "Discord")
    except inv.InviteError as e:
        return _reply(str(e)), None

    def after():
        post_card(did, _token())
    return _reply("Thanks! Your answers are with the moderators. You'll get a message here when you're let in."), after


def _talk(d, did):
    """A private thread in the Apply channel with the applicant and the moderator who pressed it."""
    cfg = inv.load()
    mod, by = _who(d)
    if not cfg["apply_channel"]:
        return _reply("Choose the Apply channel under Discord access first."), None
    p = cfg["people"].get(did) or {}
    token = _token()
    thread = p.get("thread")
    try:
        if not thread:
            got = _api("POST", f"/channels/{cfg['apply_channel']}/threads",
                       {"name": f"Welcome {p.get('name') or 'new member'}"[:90], "type": 12, "invitable": False,
                        "auto_archive_duration": 10080}, token=token) or {}
            thread = str(got.get("id") or "")
            inv.set_thread(did, thread)
            _api("POST", f"/channels/{thread}/messages",
                 {"content": f"<@{did}>, a moderator would like a word before letting you in.",
                  "allowed_mentions": {"users": [did]}}, token=token)
        for who in (did, mod):
            _api("PUT", f"/channels/{thread}/thread-members/{who}", token=token)
    except bot.ApiError as e:
        return _reply(f"Discord didn't open the thread: {e}. The bot needs Create Private Threads in the Apply "
                      "channel."), None
    return _reply(f"Talk to them here: <#{thread}>"), None


# ---------------------------------------------------------------------------
# The sweep (every minute while the bot runs)
# ---------------------------------------------------------------------------
def catch_up(token, g):
    """After a start: members who joined while the panel was off (they can't be placed: the
    invite counts moved on), handled as `unplaced` says. Needs the members intent."""
    cfg = inv.load()
    since = max(cfg["seen_at"] or 0, cfg["since"] or 0)
    if not since or not inv.active(cfg):
        return 0
    after, found = "0", 0
    for _ in range(CATCHUP_PAGES):
        try:
            got = _api("GET", f"/guilds/{g}/members?limit=1000&after={after}", token=token) or []
        except bot.ApiError:
            return found
        if not got:
            break
        for m in got:
            u = m.get("user") or {}
            did = str(u.get("id") or "")
            after = max(after, did, key=lambda x: int(x))
            if u.get("bot") or not did or did in cfg["people"]:
                continue
            at = _joined_at(m)
            if at and at > since:
                found += 1
                member_added(g, m, None, token)
        if len(got) < 1000:
            break
    if found:
        bot._log(f"[DISCORD] {found} member{'s' if found != 1 else ''} joined the Discord while the panel was off; "
                 "the panel couldn't tell their invites.")
    return found


def sweep(token, now=None):
    now = time.time() if now is None else now
    cfg = inv.load()
    g = inv.guild()
    if not inv.active(cfg) or not g:
        return
    # Links an admin set to end, and personal copies that ended a day ago
    for lid, link in list(cfg["links"].items()):
        if link.get("expires") and link["expires"] < now and not link.get("gone"):
            _delete_invite(link.get("code"), token)
            inv.mark_gone(lid, "ended (its end date passed)")
        if link.get("personal") and link.get("gone") and now - int(link.get("at") or 0) > (inv.PERSONAL_DAYS + 1) * 86400:
            inv.drop_link(lid, "panel")
    if now - _sweep["uses"] > USES_EVERY:
        _sweep["uses"] = now
        got = invites_now(g, token)
        if got or not cfg["links"]:
            inv.note_uses({i["code"]: i["uses"] for i in got})
    # Onboarding without the members intent: re-read who's still in it
    if now - _sweep["onboard"] > USES_EVERY:
        _sweep["onboard"] = now
        for did, p in list(cfg["people"].items()):
            if p.get("state") == "onboarding" and p.get("member") is not False:
                try:
                    m = _api("GET", f"/guilds/{g}/members/{did}", token=token) or {}
                except bot.ApiError as e:
                    if e.status == 404:
                        inv.left(did)
                    continue
                member_updated(g, m, token)
    remind, kick, alert = inv.due(now)
    for did in remind:
        tell_to_apply(did, token, again=True)
        inv.mark(did, reminded=int(now))
    for did in kick:
        p = inv.person(did) or {}
        _dm(did, "You didn't apply within the time we give, so you were removed from our Discord. You can join "
                 "again with an invite.", token=token)
        try:
            _api("DELETE", f"/guilds/{g}/members/{did}", token=token)
        except bot.ApiError as e:
            bot._log(f"[DISCORD] Couldn't remove {p.get('name') or did}, who never applied: {e}")
        inv.mark(did, member=False, applying_since=now)
    if alert:
        try:
            from core import notify
            names = ", ".join((inv.person(d) or {}).get("name") or d for d in alert[:5])
            notify.send("member_waiting", None, f"{len(alert)} new Discord member{'s' if len(alert) != 1 else ''} "
                        f"waiting for a moderator for over {inv.WAIT_ALERT // 3600} hours: {names}.")
        except Exception:
            pass
        for did in alert:
            inv.mark(did, alerted=int(now))
    if now - _sweep["tidy"] > 3600:
        _sweep["tidy"] = now
        inv.tidy(now)
    if now - (cfg["seen_at"] or 0) > 240:
        inv.seen(now)


def loop(token, stop):
    """Runs beside the gateway: the catch-up after a start, then the sweep every minute."""
    if stop.wait(20):
        return
    try:
        g = inv.guild()
        if g and inv.active():
            catch_up(token, g)
    except Exception as e:                       # noqa: BLE001
        bot._log(f"[DISCORD] Couldn't check for joins while the panel was off: {e}")
    while True:
        try:
            sweep(token)
        except Exception as e:                   # noqa: BLE001
            bot._log(f"[DISCORD] The invite links sweep failed: {e}")
        if stop.wait(SWEEP_EVERY):
            return


def start(token, stop):
    threading.Thread(target=loop, args=(token, stop), name="discord-invites-sweep", daemon=True).start()
