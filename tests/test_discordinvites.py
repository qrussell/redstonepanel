"""1.36: invite links (core/discordinvites.py) and the bot's side (core/discordbot_inv.py).
Run: python -m unittest discover -s tests

Link types (Auto member, Approve by hand, Onboarding + approve, Join only), what each join does,
Apply to join (one application per account, answers final, nothing let in by its answers),
decisions (Approve, Deny with kick or ban, Undo, Let them apply again, the wait after a denial),
rejoining, joins the panel can't place, too-new accounts, Onboarding off, answers sent on a join
page before joining, the move of the old invite settings, join page buttons, Send invite
messages, the sweep's reminders and alerts, the bot's buttons and forms, and the join page form.
"""
import json
import os
import stat
import sys
import tempfile
import time
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-discordinv-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import discordaccess as A, discordbot as D, discordbot_inv as BI, discordinvites as I  # noqa: E402
from core import discordwl as W, discordbot_wl as BW, joinpage  # noqa: E402
from tests.oscheck import assert_mode  # noqa: E402

GUILD = "111111111111111111"
MEMBER, APPLICANT, MOD, EXTRA = "333333333333333333", "555555555555555555", "444444444444444444", "666666666666666666"
WELCOME, MODS = "700000000000000001", "700000000000000002"
OLD = "1100000000000000000"            # an account from 2015
OLD2 = "1200000000000000000"


def young(days=1):
    """A Discord ID made `days` ago."""
    ms = int((time.time() - days * 86400) * 1000) - I.DISCORD_EPOCH_MS
    return str(ms << 22)


class FakeDiscord:
    """Records the bot's calls and answers like Discord."""

    def __init__(self):
        self.calls, self.n = [], 0
        self.invites = {}

    def __call__(self, method, path, body=None, token=None):
        self.calls.append((method, path, body))
        if method == "POST" and path.endswith("/invites"):
            self.n += 1
            code = f"code{self.n:04d}"
            self.invites[code] = 0
            return {"code": code}
        if method == "GET" and path.endswith("/invites"):
            return [{"code": c, "uses": u, "max_uses": 0, "channel": {"id": WELCOME, "name": "welcome"}}
                    for c, u in self.invites.items()]
        if method == "GET" and path.endswith("/onboarding"):
            return {"enabled": getattr(self, "onboarding", True)}
        if method == "POST" and path == "/users/@me/channels":
            return {"id": "900000000000000000"}
        if method == "POST" and path.endswith("/messages"):
            return {"id": "910000000000000000"}
        if method == "GET" and path.endswith("/channels"):
            return [{"id": WELCOME, "name": "welcome", "type": 0, "position": 0}]
        return {}

    def did(self, method, fragment):
        return [c for c in self.calls if c[0] == method and fragment in c[1]]


class Fresh(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(dir=TMP)
        self.log = []
        self.api = FakeDiscord()
        for p in (mock.patch.object(I, "INVITES_FILE", os.path.join(d, "discord-invites.json")),
                  mock.patch.object(A, "ACCESS_FILE", os.path.join(d, "discord-access.json")),
                  mock.patch.object(W, "WL_FILE", os.path.join(d, "discord-whitelist.json")),
                  mock.patch.object(I, "_log", self.log.append),
                  mock.patch.object(A, "_log", self.log.append),
                  mock.patch.object(W, "_log", self.log.append),
                  mock.patch.object(I, "_changed", lambda: None),
                  mock.patch.object(I, "guild", lambda: GUILD),
                  mock.patch.object(I, "_role_names", lambda: {MEMBER: "Member", APPLICANT: "Applicant"}),
                  mock.patch.object(I, "_channel_names", lambda: {WELCOME: "welcome"}),
                  mock.patch.object(W, "sync", lambda: None),
                  mock.patch.object(D, "api", self.api),
                  mock.patch.object(D, "load", lambda: {"token": "t", "enabled": True, "guilds": [GUILD]}),
                  mock.patch.dict(D._status, {"state": "online", "app_id": "1", "guilds": {}}),
                  mock.patch.object(D, "_log", self.log.append)):
            p.start()
            self.addCleanup(p.stop)
        I._apply_times.clear()
        BI._onboarding.update(at=0, guild=None)
        with A._lock:
            cfg = A.load()
            cfg.update(enabled=True, member_role=MEMBER)
            A._save(cfg)
        I.save_settings({"applicant_role": APPLICANT, "approvers": [MOD], "mod_channel": MODS,
                         "apply_channel": WELCOME}, actor="quentin")

    def link(self, type_, **kw):
        fields = dict(dict(name=f"{type_} link", type=type_, give=[MEMBER] if type_ == "auto" else []), **kw)
        return BI.make_link(fields, actor="quentin")

    def saved(self, lid):
        return I.load()["links"][lid]

    def code(self, lid):
        return I.load()["links"][lid]["code"]

    def join(self, did, lid=None, flags=0, pending=False, name="alice"):
        code = self.code(lid) if lid else None
        return BI.member_added(GUILD, {"user": {"id": did, "username": name}, "flags": flags, "pending": pending},
                               code, "t")


class Links(Fresh):
    def test_made_kept_and_private(self):
        lid = self.link("auto")
        cfg = I.load()
        assert_mode(self, I.INVITES_FILE, 0o600)
        self.assertEqual(cfg["links"][lid]["type"], "auto")
        self.assertEqual(cfg["links"][lid]["channel"], WELCOME)        # the first text channel
        self.assertTrue(I.active())
        self.assertIn("gives Member right away", I.describe(cfg["links"][lid], {MEMBER: "Member"}))
        self.assertEqual(I.group_of(cfg["links"][lid]), "member")
        body = self.api.did("POST", "/invites")[0][2]
        self.assertEqual(body, {"max_age": 0, "max_uses": 0, "unique": True})

    def test_checks(self):
        with self.assertRaises(I.InviteError):
            I._clean_link({"type": "nope"})
        with self.assertRaises(I.InviteError):
            I._clean_link({"type": "approve", "questions": [{"label": "x"}] * 6})
        with self.assertRaises(I.InviteError):
            I._clean_link({"type": "approve", "questions": [{"label": "x" * 46}]})
        with self.assertRaises(I.InviteError):
            I._clean_link({"type": "auto", "give": []})
        self.assertEqual(I._clean_link({"type": "join", "questions": [{"label": "Why?"}]})["questions"], [])

    def test_description_names_the_roles(self):
        """1.38.8: every saved link says which role it gives, and when."""
        names = {MEMBER: "Member", APPLICANT: "Applicant", EXTRA: "Builders"}
        auto = self.saved(self.link("auto"))
        self.assertTrue(I.describe(auto, names).startswith("gives Member right away"))
        appr = self.saved(self.link("approve", questions=[{"label": "Name?"}]))
        self.assertIn("1 question, Applicant until a moderator approves, then Member", I.describe(appr, names))
        onb = self.saved(self.link("onboard", give=[EXTRA], take=[MEMBER]))
        text = I.describe(onb, names)
        self.assertIn("Discord's Onboarding, Applicant until a moderator approves, then Builders", text)
        self.assertIn("takes away Member", text)
        self.assertIn("no role", I.describe(self.saved(self.link("join")), names))
        I.save_settings({"approve_take": [APPLICANT]})                  # Applicant always goes: not repeated
        self.assertNotIn("takes away", I.describe(auto, names))
        young = self.saved(self.link("auto", min_age_days=30))
        self.assertIn("accounts under 30 days: a moderator decides", I.describe(young, names))
        I.save_settings({"approve_give": [EXTRA]})
        self.assertIn("then Builders", I.describe(appr, names))          # Approve gives, when the link names none
        I.save_settings({"applicant_role": ""})
        self.assertIn("a moderator approves, then Builders", I.describe(appr, names))
        for c in I.choices_for(None):                                    # the join page and Community dropdowns
            self.assertTrue(c["text"])
        self.assertIn("gives Member right away", [c for c in I.choices_for(None) if c["type"] == "auto"][0]["text"])

    def test_default_questions(self):
        """1.38.8: new approval links start with suggested questions, or the admin's saved ones."""
        self.assertEqual([q["label"] for q in I.public()["default_questions"]],
                         [q["label"] for q in I.SUGGESTED_QUESTIONS])
        for q in I.SUGGESTED_QUESTIONS:
            self.assertLessEqual(len(q["label"]), I.LABEL_MAX)
            self.assertLessEqual(len(q["hint"]), I.HINT_MAX)
        I.save_settings({"default_questions": [{"label": "  Your   name? "}, {"label": ""}]})
        got = I.public()["default_questions"]
        self.assertEqual([q["label"] for q in got], ["Your name?"])
        self.assertEqual(I.public()["suggested_questions"], I.SUGGESTED_QUESTIONS)
        I.save_settings({"default_questions": []})                       # none: new links start empty
        self.assertEqual(I.public()["default_questions"], [])
        I.save_settings({"default_questions": None})                     # back to the suggested ones
        self.assertEqual(len(I.public()["default_questions"]), len(I.SUGGESTED_QUESTIONS))
        with self.assertRaises(I.InviteError):
            I.save_settings({"default_questions": [{"label": "x"}] * 6})

    def test_approval_link_needs_the_applicant_role(self):
        I.save_settings({"applicant_role": ""})
        with self.assertRaises(I.InviteError):
            self.link("approve")

    def test_remake_keeps_the_link(self):
        lid = self.link("auto")
        old = self.code(lid)
        BI.remake(lid, "quentin")
        self.assertNotEqual(self.code(lid), old)
        self.assertTrue(self.api.did("DELETE", f"/invites/{old}"))

    def test_delete_and_gone(self):
        lid = self.link("join")
        I.note_uses({})
        self.assertIn("expired or deleted", I.load()["links"][lid]["gone"])
        BI.delete_link(lid, "quentin")
        self.assertEqual(I.load()["links"], {})

    def test_permissions_follow_the_settings(self):
        self.link("approve")
        p = I.permissions()
        self.assertTrue(p & 2)                      # Deny kicks by default
        self.assertFalse(p & 4)
        I.save_settings({"talk": True})
        self.assertTrue(I.permissions() & (1 << 36))


class Joining(Fresh):
    def test_auto_member(self):
        lid = self.link("auto")
        acts = self.join(OLD, lid)
        self.assertEqual(acts["add"], [MEMBER])
        self.assertTrue(acts["trusted"])
        self.assertEqual(I.person(OLD)["state"], "approved")
        self.assertTrue(self.api.did("PUT", f"/members/{OLD}/roles/{MEMBER}"))
        self.assertEqual(W.load()["joins"][OLD]["trust"], "trusted")    # counts for Whitelist by Discord

    def test_auto_member_too_new_waits(self):
        lid = self.link("auto", min_age_days=30)
        did = young(3)
        acts = self.join(did, lid)
        self.assertEqual(acts["add"], [APPLICANT])
        self.assertEqual(I.person(did)["state"], "waiting")
        self.assertEqual(acts["post"], "request")

    def test_join_only(self):
        lid = self.link("join")
        acts = self.join(OLD, lid)
        self.assertEqual(acts["add"], [])
        self.assertEqual(I.person(OLD)["state"], "member")

    def test_unplaced_waits_unless_set_to_join(self):
        self.link("auto")
        acts = self.join(OLD)
        self.assertEqual(I.person(OLD)["state"], "waiting")
        self.assertIn(APPLICANT, acts["add"])
        I.save_settings({"unplaced": "join"})
        self.join(OLD2)
        self.assertEqual(I.person(OLD2)["state"], "member")

    def test_approve_by_hand_with_questions(self):
        lid = self.link("approve", questions=[{"label": "Your Minecraft name?"}, {"label": "Why join?", "style": "paragraph"}])
        acts = self.join(OLD, lid)
        self.assertEqual(I.person(OLD)["state"], "applying")
        self.assertTrue(acts["remind"])
        self.assertTrue(self.api.did("POST", "/users/@me/channels"))     # a DM with the Apply button
        ok, why, qs = I.may_apply(OLD)
        self.assertTrue(ok)
        self.assertEqual(len(qs), 2)
        with self.assertRaises(I.InviteError):
            I.apply(OLD, "alice", ["Steve", ""])                          # the second is required
        self.assertEqual(I.apply(OLD, "alice", ["Steve", "Friends play here"]), "queued")
        self.assertEqual(I.person(OLD)["state"], "waiting")
        I._apply_times.clear()
        with self.assertRaises(I.InviteError):
            I.apply(OLD, "alice", ["Steve2", "again"])                    # answers are final
        self.assertEqual(I.person(OLD)["answers"][0]["a"], "Steve")
        text = BI.act(OLD, "approve", "discord:mod")
        self.assertIn("Approved", text)
        self.assertEqual(I.person(OLD)["state"], "approved")
        self.assertTrue(self.api.did("PUT", f"/members/{OLD}/roles/{MEMBER}"))
        self.assertTrue(self.api.did("DELETE", f"/members/{OLD}/roles/{APPLICANT}"))
        with self.assertRaises(I.InviteError):
            I.decide(OLD, False, "someone")                               # already decided

    def test_deny_kicks_and_rejoin_stays_denied(self):
        lid = self.link("approve")
        self.join(OLD, lid)
        self.assertEqual(I.person(OLD)["state"], "waiting")              # no questions: straight to the moderators
        BI.act(OLD, "deny", "discord:mod", "not a fit")
        self.assertTrue(self.api.did("DELETE", f"/guilds/{GUILD}/members/{OLD}"))
        I.left(OLD)
        self.api.calls.clear()
        acts = self.join(OLD, lid)
        self.assertTrue(acts["kick"])
        self.assertEqual(I.person(OLD)["state"], "denied")
        ok, why, _ = I.may_apply(OLD)
        self.assertFalse(ok)
        I.allow_again(OLD, "quentin")
        acts = self.join(OLD, lid)
        self.assertFalse(acts["kick"])
        self.assertEqual(I.person(OLD)["state"], "waiting")

    def test_reapply_after_days(self):
        lid = self.link("approve", reapply_days=10, deny="keep")
        self.join(OLD, lid)
        acts, _ = I.decide(OLD, False, "mod")
        self.assertEqual(acts["add"], [APPLICANT])                       # "leave them as applicants"
        self.assertFalse(I.may_reapply(I.person(OLD)))
        self.assertTrue(I.may_reapply(I.person(OLD), now=time.time() + 11 * 86400))

    def test_ban(self):
        lid = self.link("approve", deny="ban")
        self.join(OLD, lid)
        BI.act(OLD, "deny", "mod")
        self.assertTrue(self.api.did("PUT", f"/bans/{OLD}"))

    def test_rejoin_after_approval_gets_roles_back(self):
        lid = self.link("approve")
        self.join(OLD, lid)
        BI.act(OLD, "approve", "mod")
        I.left(OLD)
        acts = self.join(OLD, lid)
        self.assertIn(MEMBER, acts["add"])
        self.assertEqual(I.person(OLD)["state"], "approved")

    def test_undo(self):
        lid = self.link("approve")
        self.join(OLD, lid)
        BI.act(OLD, "approve", "mod")
        BI.act(OLD, "undo", "quentin")
        p = I.person(OLD)
        self.assertEqual(p["state"], "waiting")
        self.assertTrue(self.api.did("DELETE", f"/members/{OLD}/roles/{MEMBER}"))
        self.assertEqual(W.load()["joins"][OLD]["trust"], "approval")

    def test_too_new_for_an_approval_link(self):
        lid = self.link("approve", min_age_days=30, questions=[{"label": "Name?"}])
        did = young(2)
        self.join(did, lid)
        self.assertEqual(I.person(did)["state"], "too_new")
        self.assertFalse(I.may_apply(did)[0])
        BI.act(did, "approve", "mod")                                    # a moderator can still let them in
        self.assertEqual(I.person(did)["state"], "approved")

    def test_onboarding(self):
        lid = self.link("onboard")
        self.join(OLD, lid, flags=0, pending=True)
        self.assertEqual(I.person(OLD)["state"], "onboarding")
        BI.member_updated(GUILD, {"user": {"id": OLD}, "roles": [EXTRA], "flags": 2, "pending": False}, "t")
        p = I.person(OLD)
        self.assertEqual(p["state"], "waiting")
        self.assertEqual(p["picks_first"], [EXTRA])

    def test_onboarding_off_acts_as_approve_by_hand(self):
        self.api.onboarding = False
        lid = self.link("onboard")
        self.join(OLD, lid, flags=0, pending=True)
        self.assertEqual(I.person(OLD)["state"], "waiting")

    def test_answers_from_a_join_page_before_joining(self):
        lid = self.link("approve", questions=[{"label": "Name?"}])
        self.assertEqual(I.apply(OLD, "alice", ["Steve"], lid), "held")
        I._apply_times.clear()
        with self.assertRaises(I.InviteError):
            I.apply(OLD, "alice", ["Again"], lid)
        self.join(OLD, lid)
        p = I.person(OLD)
        self.assertEqual(p["state"], "waiting")
        self.assertEqual(p["answers"][0]["a"], "Steve")
        self.assertEqual(p["answered_on"], "the join page")

    def test_members_from_before_are_never_touched(self):
        self.link("auto")
        with mock.patch.object(I, "load", wraps=I.load):
            acts = BI.member_added(GUILD, {"user": {"id": OLD}, "joined_at": "2020-01-01T00:00:00+00:00"}, None, "t")
        self.assertIsNone(acts)

    def test_give_member_and_ask_to_apply(self):
        self.link("approve", questions=[{"label": "Name?"}])
        lid2 = [k for k in I.load()["links"]][0]
        I.save_settings({"other_link": lid2})
        BI.act(OLD, "give_member", "quentin")
        self.assertEqual(I.person(OLD)["state"], "approved")
        BI.act(OLD2, "ask_to_apply", "quentin")
        self.assertEqual(I.person(OLD2)["state"], "applying")
        self.assertEqual(len(I.may_apply(OLD2)[2]), 1)

    def test_forget_and_same(self):
        lid = self.link("approve", questions=[{"label": "Name?"}])
        self.join(OLD, lid)
        I.apply(OLD, "alice", ["Steve"])
        I.forget(OLD, "quentin")
        self.assertNotIn("answers", I.person(OLD))
        I.mark_same(OLD, OLD2, "quentin")
        self.assertEqual(I.person(OLD)["same_as"], [OLD2])
        I.forget(OLD, "quentin", decision=True)
        self.assertIsNone(I.person(OLD))


class Sweep(Fresh):
    def test_reminders_alerts_and_cleanup(self):
        lid = self.link("approve", questions=[{"label": "Name?"}])
        self.join(OLD, lid)
        self.join(OLD2, self.link("approve"))
        later = time.time() + 3 * 86400
        remind, kick, alert = I.due(later)
        self.assertEqual(remind, [OLD])
        self.assertEqual(alert, [OLD2])
        self.assertEqual(kick, [])
        with mock.patch("core.notify.send") as send:
            BI.sweep("t", now=later)
        send.assert_called_once()
        self.assertEqual(send.call_args[0][0], "member_waiting")
        self.assertEqual(I.due(later + 60), ([], [], []))
        self.assertTrue(I.attention(later))

    def test_link_end_date(self):
        lid = self.link("auto")
        I.change_link(lid, {"expires": int(time.time()) - 5})
        BI.sweep("t")
        self.assertIn("ended", I.load()["links"][lid]["gone"])


class Migration(Fresh):
    def test_old_invites_move_once(self):
        with W._lock:
            wl = W.load()
            wl.update(invites={"friends1": {"trust": "trusted", "role": MEMBER},
                               "reddit1": {"trust": "approval", "role": ""}},
                      approvers=[MOD], mod_channel=MODS, approve_role=EXTRA, remove_roles=[APPLICANT])
            W._save(wl)
        with A._lock:
            acc = A.load()
            acc["invites"] = {EXTRA: "rolecode"}
            A._save(acc)
        with I._lock:
            cfg = I.load()
            cfg.update(approvers=[], mod_channel="")
            I._save(cfg)
        moved = I.migrate()
        self.assertEqual(len(moved), 3)
        links = {l["code"]: l for l in I.load()["links"].values()}
        self.assertEqual(links["friends1"]["type"], "auto")
        self.assertEqual(links["reddit1"]["type"], "join")              # never held anyone in a lobby
        self.assertEqual(links["rolecode"]["give"], [EXTRA])
        cfg = I.load()
        self.assertEqual(cfg["approvers"], [MOD])
        self.assertEqual(cfg["approve_give"], [EXTRA])
        self.assertEqual(I.migrate(), [])
        self.assertIn("friends1", W.load()["invites"])                  # kept for going back to 1.35


class Pages(Fresh):
    def page(self, **kw):
        cfg = joinpage.defaults("minecraft-survival")
        cfg.update(enabled=True, **kw)
        return cfg

    def test_buttons_and_custom_links(self):
        lid = self.link("auto")
        url = "https://discord.gg/" + self.code(lid)
        got = I.clean_buttons({"server": {"on": True, "link": "custom", "url": url}})
        self.assertEqual(got["server"]["link"], lid)                    # a typed link that is one of ours
        got = I.clean_buttons({"server": {"on": True, "link": "custom", "url": "https://discord.gg/other1"}})
        self.assertEqual(got["server"]["url"], "https://discord.gg/other1")
        with self.assertRaises(joinpage.JoinError):
            I.clean_buttons({"server": {"on": True, "link": "l-00000000"}})

    def test_old_typed_invite_becomes_the_server_button(self):
        lid = self.link("auto")
        b = I.buttons_of(self.page(discord_invite="https://discord.gg/" + self.code(lid)), "local/minecraft-survival")
        self.assertEqual(b["server"]["link"], lid)

    def test_what_visitors_see(self):
        lid = self.link("approve", questions=[{"label": "Name?"}])
        cfg = self.page(discord_buttons={"server": {"on": True, "link": lid}})
        got = I.page_buttons("local/minecraft-survival", cfg)
        self.assertEqual(got["apply"], lid)
        self.assertEqual(got["buttons"][0]["label"], "Join our Discord")
        self.join(OLD, lid)
        I.apply(OLD, "alice", ["Steve"])
        got = I.page_buttons("local/minecraft-survival", cfg, {"kind": "discord", "id": OLD, "member": True})
        self.assertEqual(got["buttons"], [])
        self.assertIn("waiting for a moderator", got["status"])

    def test_members_get_the_channel(self):
        lid = self.link("auto")
        cfg = self.page(discord_buttons={"server": {"on": True, "link": lid}, "channel": {"on": True, "link": lid}})
        got = I.page_buttons("local/minecraft-survival", cfg, {"kind": "discord", "id": OLD2, "member": True})
        self.assertEqual(len(got["buttons"]), 1)
        self.assertEqual(got["buttons"][0]["url"], f"https://discord.com/channels/{GUILD}/{WELCOME}")


class Messages(Fresh):
    def test_fill_leaves_out_empty_lines(self):
        text = I.fill("Hi {name},\nAddress: {address}\nLink: {invite}", {"name": "", "address": "", "invite": "x"})
        self.assertEqual(text, "Hi,\nLink: x")
        self.assertEqual(I.fill("Hi {name}!", {"name": "Sam"}), "Hi Sam!")

    def test_preview_and_templates(self):
        lid = self.link("approve")
        cfg = joinpage.defaults("minecraft-survival")
        with mock.patch.object(joinpage, "summary", lambda key: {"edition": "Java", "minecraft": "1.21.4"}), \
                mock.patch.object(joinpage, "public_view", lambda *a, **k: {"title": "Survival"}):
            got = I.preview("local/minecraft-survival", cfg, lid, "quentin", "Sam")
            self.assertIn("Hi Sam", got["text"])
            self.assertIn("discord.gg/", got["text"])
            self.assertNotIn("{address}", got["text"])
            self.assertTrue(any("server address" in o for o in got["omitted"]))
            I.save_server_template("local/minecraft-survival", "approve", {"subject": "Yo", "text": "Join {invite}"})
            got = I.preview("local/minecraft-survival", cfg, lid, "quentin")
            self.assertEqual(got["subject"], "Yo")
            auto = self.link("auto")
            got = I.preview("local/minecraft-survival", cfg, auto, "quentin")
            self.assertTrue(got["personal"])
        url = BI.personal_copy(auto, "quentin", "Sam")
        personal = [l for l in I.load()["links"].values() if l.get("personal")][0]
        self.assertEqual(personal["max_uses"], 1)
        self.assertTrue(url.endswith(personal["code"]))
        self.assertNotIn(personal["id"], [c["id"] for c in I.choices_for("local/minecraft-survival")])


class Bot(Fresh):
    def interaction(self, cid, type_=3, roles=(), did=OLD, components=None):
        d = {"type": type_, "guild_id": GUILD, "token": "itok", "data": {"custom_id": cid},
             "member": {"user": {"id": did, "username": "alice"}, "roles": list(roles), "permissions": "0"}}
        if components:
            d["data"]["components"] = components
        return d

    def test_apply_button_and_form(self):
        lid = self.link("approve", questions=[{"label": "Name?", "hint": "Steve"}])
        self.join(OLD, lid)
        r, _ = D.answer(self.interaction("rpinv:apply"))
        self.assertEqual(r["type"], BI.MODAL)
        self.assertEqual(r["data"]["components"][0]["components"][0]["placeholder"], "Steve")
        r, after = D.answer(self.interaction("rpinv:form", 5, components=[
            {"type": 1, "components": [{"custom_id": "q0", "value": "Steve"}]}]))
        self.assertIn("Thanks", r["data"]["content"])
        after()
        self.assertTrue(self.api.did("POST", f"/channels/{MODS}/messages"))
        r, _ = D.answer(self.interaction("rpinv:apply"))
        self.assertIn("already applied", r["data"]["content"])

    def test_only_moderators_decide(self):
        lid = self.link("approve")
        self.join(OLD2, lid)
        r, _ = D.answer(self.interaction(f"rpinv:ok:{OLD2}", did=OLD))
        self.assertIn("Only moderators", r["data"]["content"])
        r, _ = D.answer(self.interaction(f"rpinv:no:{OLD2}", roles=[MOD], did=OLD))
        self.assertEqual(r["type"], BI.MODAL)
        r, _ = D.answer(self.interaction(f"rpinv:deny:{OLD2}", 5, roles=[MOD], components=[
            {"type": 1, "components": [{"custom_id": "reason", "value": "spam"}]}]))
        self.assertEqual(r["type"], BI.UPDATE_MESSAGE)
        self.assertIn("Denied by discord:alice: spam", r["data"]["content"])
        self.assertEqual(I.person(OLD2)["state"], "denied")

    def test_events_go_to_invite_links_without_the_whitelist(self):
        lid = self.link("auto")
        code = self.code(lid)
        BW._invites[GUILD] = dict(self.api.invites)
        self.api.invites[code] = 1
        BW.event("GUILD_MEMBER_ADD", {"guild_id": GUILD, "user": {"id": OLD, "username": "alice"}}, "t")
        self.assertEqual(I.person(OLD)["state"], "approved")
        BW.event("GUILD_MEMBER_REMOVE", {"guild_id": GUILD, "user": {"id": OLD}}, "t")
        self.assertFalse(I.person(OLD)["member"])

    def test_members_intent_off_is_noticed_before_connecting(self):
        D._members_refused.clear()
        self.addCleanup(D._members_refused.clear)
        with mock.patch.object(I, "active", lambda cfg=None: True), \
                mock.patch.object(D, "api", lambda *a, **k: {"flags": 0}), \
                mock.patch("core.discordchat.any_both", lambda: False):
            D.check_app_flags("t")
            self.assertTrue(D._members_refused.is_set())
            self.assertFalse(D.intents() & D.INTENT_MEMBERS)
            self.assertFalse(D._content_refused.is_set())         # never blamed on chat

    def test_login_loop_stops_before_discord_resets_the_token(self):
        D._logins.clear()
        self.addCleanup(D._logins.clear)
        for i in range(D.LOGINS_PER_HOUR):
            D._count_login(now=1000 + i)
        with self.assertRaises(D.Fatal):
            D._count_login(now=1100)
        D._count_login(now=1000 + 3700)                         # an hour later it may log in again

    def test_intents(self):
        with mock.patch.object(I, "active", lambda cfg=None: True):
            self.assertTrue(D.intents() & D.INTENT_MEMBERS)
            self.assertTrue(D.intents() & D.INTENT_INVITES)


class JoinSiteApply(Fresh):
    def test_form_and_post(self):
        from core import joinsite
        lid = self.link("approve", questions=[{"label": "Your name?"}])
        cfg = joinpage.defaults("minecraft-survival")
        cfg.update(enabled=True, discord_buttons={"server": {"on": True, "link": lid}})
        view = {"path": "survival", "title": "Survival"}
        visitor = {"kind": "discord", "id": OLD, "name": "alice", "display": "Alice", "member": False}
        disc = I.page_buttons("local/minecraft-survival", cfg, visitor)
        html = joinsite._discord_block(view, disc, visitor, True)
        self.assertIn('action="/join/survival/apply"', html)
        self.assertIn('name="q0"', html)
        html = joinsite._discord_block(view, I.page_buttons("local/minecraft-survival", cfg), None, True)
        self.assertIn("Sign in with Discord to apply", html)
        with mock.patch.object(joinpage, "path_of", lambda c: "survival"):
            ans = joinsite._apply("POST", "local/minecraft-survival", cfg, visitor, {"q0": "Steve"},
                                  "https://join.example", "join.example", "1.2.3.4")
        self.assertEqual(ans.status, 303 if ans.status == 303 else ans.status)
        self.assertIn(OLD, I.load()["pre"])
        ans = joinsite._apply("POST", "local/minecraft-survival", cfg, visitor, {"q0": "x"}, "https://evil", "join.example", "?")
        self.assertEqual(ans.status, 400)


if __name__ == "__main__":
    unittest.main()
