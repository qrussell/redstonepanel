"""1.38.8: one-click sign-in from the Windows Start menu (core/oneclick.py, the /api/auth/oneclick
route, the Start menu helper packaging/windows/open_panel.py and the pipe's pure parts).
Run: python -m unittest discover -s tests
"""
import os
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-oneclick-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "packaging", "windows"))

from core import oneclick, twofactor  # noqa: E402
from core import settings as panel_settings  # noqa: E402
import open_panel  # noqa: E402
from tests.oscheck import linux_only  # noqa: E402

try:
    import fastapi  # noqa: F401
    from fastapi.testclient import TestClient
    HAVE_FASTAPI = True
except (ImportError, RuntimeError):
    HAVE_FASTAPI = False

LOCAL = {"host": "localhost:8080"}
ALLOWED = {"quent", "rptester"}


def fake_system():
    return types.SimpleNamespace(
        LOCAL_SIGNIN=True,
        canonical_account=lambda name: (name.split("\\")[-1].lower() if name else None),
        serve_local_signin=lambda ask, log=print: True)


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(dir=TMP)
        self.settings = dict(panel_settings.DEFAULTS)
        oneclick.reset()
        for p in (mock.patch.object(oneclick, "system", fake_system()),
                  mock.patch.object(oneclick.panel_settings, "load", lambda: self.settings),
                  mock.patch.object(oneclick.auth, "linux_user_allowed", lambda n: n in ALLOWED),
                  mock.patch.dict(oneclick.auth._fails, clear=True),
                  mock.patch.object(twofactor, "TOTP_FILE", os.path.join(d, "totp.json")),
                  mock.patch.dict(twofactor._cache, {"mtime": None, "data": None})):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(oneclick.reset)


class Tickets(Base):
    def test_a_ticket_signs_in_once(self):
        kind, ticket = oneclick.ask("SUPERMAN\\Quent")
        self.assertEqual(kind, "ok")
        self.assertRegex(ticket, r"^[A-Za-z0-9_-]{40,}$")
        self.assertEqual(oneclick.redeem(ticket, "127.0.0.1", LOCAL), {"u": "quent", "src": "linux", "v": 0})
        with self.assertRaises(oneclick.OneClickError):
            oneclick.redeem(ticket, "127.0.0.1", LOCAL)

    def test_only_the_hash_is_kept(self):
        _k, ticket = oneclick.ask("quent")
        self.assertNotIn(ticket, repr(oneclick._tickets))

    def test_an_account_that_may_not_use_the_panel_gets_no_ticket(self):
        kind, text = oneclick.ask("SUPERMAN\\guest")
        self.assertEqual(kind, "no")
        self.assertIn("guest", text)
        self.assertIn("RedstonePanel group", text)
        self.assertEqual(oneclick._tickets, {})

    def test_turned_off(self):
        self.settings["start_menu_sign_in"] = False
        self.assertEqual(oneclick.ask("quent"), ("off", ""))
        self.settings["start_menu_sign_in"] = True
        _k, ticket = oneclick.ask("quent")
        self.settings["start_menu_sign_in"] = False
        with self.assertRaisesRegex(oneclick.OneClickError, "turned off"):
            oneclick.redeem(ticket, "127.0.0.1", LOCAL)

    @linux_only("imports core.platform.linux")

    def test_not_on_linux_or_in_the_fake_platform(self):
        with mock.patch.object(oneclick, "system", types.SimpleNamespace()):
            self.assertFalse(oneclick.supported())
            self.assertFalse(oneclick.start())
            self.assertEqual(oneclick.ask("quent"), ("off", ""))
        from core.platform.linux import system as linux
        from core.platform.fake import system as fake
        from core.platform.windows import system as windows
        self.assertFalse(linux.LOCAL_SIGNIN)
        self.assertFalse(fake.LOCAL_SIGNIN)
        self.assertTrue(windows.LOCAL_SIGNIN)
        self.assertFalse(linux.serve_local_signin(oneclick.ask))

    def test_expired(self):
        _k, ticket = oneclick.ask("quent")
        later = time.time() + oneclick.TICKET_SECONDS + 1
        with mock.patch.object(oneclick.time, "time", lambda: later):
            with self.assertRaisesRegex(oneclick.OneClickError, "expired"):
                oneclick.redeem(ticket, "127.0.0.1", LOCAL)

    def test_three_per_account(self):
        tickets = [oneclick.ask("quent")[1] for _ in range(5)]
        self.assertEqual(len(oneclick._tickets), oneclick.PER_ACCOUNT)
        with self.assertRaises(oneclick.OneClickError):
            oneclick.redeem(tickets[0], "127.0.0.1", LOCAL)
        self.assertEqual(oneclick.redeem(tickets[-1], "127.0.0.1", LOCAL)["u"], "quent")
        oneclick.ask("rptester")
        self.assertEqual(len(oneclick._tickets), oneclick.PER_ACCOUNT)       # 2 left for quent + 1

    def test_leaving_the_group_in_between(self):
        _k, ticket = oneclick.ask("rptester")
        with mock.patch.object(oneclick.auth, "linux_user_allowed", lambda n: False):
            with self.assertRaisesRegex(oneclick.OneClickError, "any more"):
                oneclick.redeem(ticket, "127.0.0.1", LOCAL)

    def test_only_a_browser_on_this_computer(self):
        cases = [
            ("10.0.0.39", LOCAL),                                             # another machine
            ("203.0.113.9", LOCAL),
            ("127.0.0.1", {"host": "localhost:8080", "x-forwarded-for": "203.0.113.9"}),   # a local proxy
            ("127.0.0.1", {"host": "localhost:8080", "forwarded": "for=203.0.113.9"}),
            ("127.0.0.1", {"host": "localhost:8080", "x-real-ip": "203.0.113.9"}),
            ("127.0.0.1", {"host": "localhost:8080", "x-forwarded-host": "panel.example.com"}),
            ("127.0.0.1", {"host": "panel.example.com", "cf-connecting-ip": "203.0.113.9"}),  # Cloudflare Tunnel
            ("127.0.0.1", {"host": "panel.example.com"}),                     # a public name
            ("127.0.0.1", {"host": "localhost.example.com"}),
            ("127.0.0.1", {}),
            (None, LOCAL),
            ("testclient", LOCAL),
        ]
        for peer, headers in cases:
            self.assertFalse(oneclick.local_request(peer, headers), (peer, headers))
            _k, ticket = oneclick.ask("quent")
            with self.assertRaises(oneclick.OneClickError):
                oneclick.redeem(ticket, peer, headers)
        for peer, host in (("127.0.0.1", "localhost"), ("127.0.0.1", "127.0.0.1:8443"), ("::1", "[::1]:8443"),
                           ("::1", "localhost:8443"), ("127.0.0.5", "LOCALHOST:8080")):
            self.assertTrue(oneclick.local_request(peer, {"host": host}), (peer, host))

    def test_wrong_tickets_count_toward_the_sign_in_limit(self):
        for _ in range(5):
            with self.assertRaises(oneclick.OneClickError):
                oneclick.redeem("x" * 43, "127.0.0.1", LOCAL)
        _k, ticket = oneclick.ask("quent")
        with self.assertRaisesRegex(oneclick.OneClickError, "Too many"):
            oneclick.redeem(ticket, "127.0.0.1", LOCAL)

    def test_two_factor_is_still_asked(self):
        key = twofactor.account_key("linux", "quent")
        secret = twofactor.begin_setup(key)
        twofactor.confirm_setup(key, twofactor.code_at(secret if isinstance(secret, str) else secret["secret"],
                                                       int(time.time() // 30)))
        self.assertTrue(twofactor.is_enabled(key))
        _k, ticket = oneclick.ask("quent")
        self.assertEqual(oneclick.redeem(ticket, "127.0.0.1", LOCAL),
                         {"u": "quent", "src": "linux", "v": 0, "pending": True})

    def test_the_setting_is_a_switch_and_on_by_default(self):
        self.assertIs(panel_settings.DEFAULTS["start_menu_sign_in"], True)
        s = dict(panel_settings.DEFAULTS, start_menu_sign_in=False)
        self.assertIs(panel_settings.validate(s)["start_menu_sign_in"], False)
        with self.assertRaises(panel_settings.SettingsError):
            panel_settings.validate(dict(panel_settings.DEFAULTS, start_menu_sign_in="yes"))


class Helper(unittest.TestCase):
    """packaging/windows/open_panel.py: what the Start menu opens."""

    def test_reply_lines(self):
        t = "A" * 43
        self.assertEqual(open_panel.parse_reply(f"ok {t}\n".encode()), ("ok", t))
        self.assertEqual(open_panel.parse_reply(b"off\n"), ("off", ""))
        self.assertEqual(open_panel.parse_reply(b"no Not you.\n"), ("no", "Not you."))
        for bad in (b"ok short\n", b"ok " + b"A" * 43 + b"#x\n", b"ok <script>\n", b"", b"\xff\xfe", b"hello\n", None):
            self.assertIsNone(open_panel.parse_reply(bad), bad)

    def test_what_it_opens(self):
        url = "https://localhost:8443/"
        t = "A" * 43
        self.assertEqual(open_panel.target(url, ("ok", t)), f"{url}static/login.html#oneclick={t}")
        self.assertEqual(open_panel.target(url, ("off", "")), url)
        self.assertEqual(open_panel.target(url, None), url)
        self.assertEqual(open_panel.target(url, ("no", "Isn't in the group.")),
                         f"{url}static/login.html#oneclick-refused=Isn%27t%20in%20the%20group.")

    def test_the_address_comes_from_the_panels_link_and_is_only_ever_local(self):
        with tempfile.TemporaryDirectory() as top:
            self.assertEqual(open_panel.panel_url(top), open_panel.DEFAULT_URL)
            link = os.path.join(top, "RedstonePanel.url")
            for written, expected in (("https://localhost:8443/", "https://localhost:8443/"),
                                      ("http://localhost:8080", "http://localhost:8080/"),
                                      ("https://evil.example.com/", open_panel.DEFAULT_URL),
                                      ("file:///C:/x", open_panel.DEFAULT_URL),
                                      ("https://localhost:8443/static/x", open_panel.DEFAULT_URL)):
                with open(link, "w", encoding="utf-8", newline="") as f:
                    f.write(f"[InternetShortcut]\r\nURL={written}\r\nIconFile=x.ico\r\n")
                self.assertEqual(open_panel.panel_url(top), expected, written)

    def test_it_matches_the_panel(self):
        from core.platform.windows import localsignin
        self.assertEqual(open_panel.PIPE, localsignin.PIPE_NAME)
        line = localsignin.answer_line("ok", "B" * 43)
        self.assertEqual(open_panel.parse_reply(line), ("ok", "B" * 43))
        line = localsignin.answer_line("no", "Two\nlines and\r\n spaces")
        self.assertEqual(line, b"no Two lines and spaces\n")

    def test_the_pipe_is_local_and_users_cannot_serve_it(self):
        from core.platform.windows import localsignin
        sddl = localsignin.PIPE_SDDL
        self.assertTrue(sddl.startswith("D:P(D;;GA;;;NU)"))            # Network denied, first
        self.assertIn("(A;;0x12008b;;;IU)", sddl)                      # read + write data only, no create instance
        self.assertEqual(open_panel.PIPE_ACCESS, 0x12008B)             # and the helper asks for no more
        self.assertNotIn(";;;WD)", sddl)
        self.assertNotIn(";;;BU)", sddl)
        self.assertTrue(localsignin.PIPE_REJECT_REMOTE_CLIENTS)
        for sid, ok in (("S-1-5-21-1-2-3-1001", True), ("S-1-12-1-1-2-3-4", True), ("S-1-5-18", False),
                        ("S-1-5-19", False), ("S-1-5-20", False), ("S-1-5-7", False),
                        ("S-1-5-80-123", False), (None, False)):
            self.assertEqual(localsignin.is_user_sid(sid), ok, sid)


@unittest.skipUnless(HAVE_FASTAPI, "needs FastAPI")
class Route(Base):
    def setUp(self):
        super().setUp()
        import main
        self.main = main
        d = tempfile.mkdtemp(dir=TMP)
        self.log = []
        real = oneclick.local_request
        # TestClient's peer is "testclient": stand in for a browser on this computer
        for p in (mock.patch.object(oneclick, "local_request",
                                    lambda peer, h: real("127.0.0.1" if peer == "testclient" else peer, h)),
                  mock.patch.object(main.auth, "SECRET_FILE", os.path.join(d, "secret.key")),
                  mock.patch.object(main.auth, "_secret", None),
                  mock.patch.object(main.auth, "USERS_FILE", os.path.join(d, "users.json")),
                  mock.patch.object(main.manager, "write_log", self.log.append)):
            p.start()
            self.addCleanup(p.stop)
        self.c = TestClient(main.app, base_url="http://localhost:8080")

    def test_public_and_not_for_nodes(self):
        self.assertIn("/api/auth/oneclick", self.main.PUBLIC_API)
        self.assertFalse(any("/api/auth/oneclick".startswith(p) for p in self.main.NODE_ONLY_API))

    def test_sign_in(self):
        _k, ticket = oneclick.ask("SUPERMAN\\quent")
        r = self.c.post("/api/auth/oneclick", json={"ticket": ticket})
        self.assertEqual(r.status_code, 200, r.text)
        me = self.c.get("/api/auth/me").json()
        self.assertEqual((me["username"], me["source"], me["role"]), ("quent", "linux", "admin"))
        self.assertTrue(any("signed in from the Start menu" in line for line in self.log), self.log)
        r = TestClient(self.main.app, base_url="http://localhost:8080").post("/api/auth/oneclick", json={"ticket": ticket})
        self.assertEqual(r.status_code, 401)

    def test_refused_at_a_public_name(self):
        _k, ticket = oneclick.ask("quent")
        c = TestClient(self.main.app, base_url="http://panel.example.com")
        r = c.post("/api/auth/oneclick", json={"ticket": ticket})
        self.assertEqual(r.status_code, 401)
        self.assertIn("own computer", r.json()["detail"])
        self.assertEqual(c.get("/api/auth/me").status_code, 401)

    def test_two_factor_code_comes_next(self):
        key = twofactor.account_key("linux", "quent")
        setup = twofactor.begin_setup(key)
        secret = setup if isinstance(setup, str) else setup["secret"]
        twofactor.confirm_setup(key, twofactor.code_at(secret, int(time.time() // 30)))
        _k, ticket = oneclick.ask("quent")
        r = self.c.post("/api/auth/oneclick", json={"ticket": ticket})
        self.assertEqual(r.json(), {"code_needed": True})
        self.assertEqual(self.c.get("/api/auth/me").status_code, 401)            # not signed in yet
        code = twofactor.code_at(secret, int(time.time() // 30) + 1)
        r = self.c.post("/api/auth/login/code", json={"code": code})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.c.get("/api/auth/me").json()["username"], "quent")


class Page(unittest.TestCase):
    def test_the_sign_in_page_drops_the_ticket_from_the_address_first(self):
        with open(os.path.join(ROOT, "static", "login.html"), encoding="utf-8") as f:
            html = f.read()
        i = html.index("#oneclick=")
        self.assertLess(html.index("history.replaceState(null, '', location.pathname)", i), html.index("/api/auth/oneclick"))
        self.assertIn("err.innerText = decodeURIComponent(oneclickHash.slice(18))", html)     # text, never HTML


if __name__ == "__main__":
    unittest.main()
