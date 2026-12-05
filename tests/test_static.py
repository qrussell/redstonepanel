"""The panel's pages and files are revalidated on every load and link app.js and the stylesheet
with the panel version, so a browser never keeps running an old app.js after an update.
Run: python -m unittest discover -s tests"""
import asyncio
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-static-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import fastapi  # noqa: F401
    HAVE_FASTAPI = True
except ImportError:
    HAVE_FASTAPI = False


@unittest.skipUnless(HAVE_FASTAPI, "needs fastapi")
class Pages(unittest.TestCase):
    def setUp(self):
        import main
        self.main = main
        main._page_cache.clear()

    def test_index_links_versioned_assets(self):
        with mock.patch.object(self.main, "panel_version", lambda: "1.13.1"):
            r = self.main.index_page()
        body = r.body.decode()
        self.assertEqual(r.headers["cache-control"], "no-cache")
        self.assertRegex(body, r'"/static/js/app\.js\?v=1\.13\.1-[0-9a-f]{10}"')
        self.assertRegex(body, r'"/static/css/tailwind\.css\?v=1\.13\.1-[0-9a-f]{10}"')
        self.assertNotIn('"/static/js/app.js"', body)

    def test_login_page(self):
        with mock.patch.object(self.main, "panel_version", lambda: "2.0.0~rc1"):
            r = self.main.login_page()
        self.assertRegex(r.body.decode(), r'"/static/css/tailwind\.css\?v=2\.0\.0\~rc1-[0-9a-f]{10}"')
        self.assertEqual(r.headers["cache-control"], "no-cache")

    def test_other_static_files_get_no_cache(self):
        async def call_next(request):
            return SimpleNamespace(headers={})
        immutable = "public, max-age=31536000, immutable"
        for path, query, expected in (("/static/js/app.js", {}, "no-cache"),
                                      ("/static/js/app.js", {"v": "1.38.1-abc"}, immutable),
                                      ("/api/servers", {}, None)):
            req = SimpleNamespace(url=SimpleNamespace(path=path), query_params=query)
            r = asyncio.run(self.main.no_stale_static(req, call_next))
            self.assertEqual(r.headers.get("Cache-Control"), expected, path)

    def test_middleware_takes_the_app_by_name(self):
        # some Starlette versions build middleware with cls(app=app, **options)
        async def inner(scope, receive, send):
            pass
        self.main._GzipStatic(app=inner)
        self.main._GzipStatic(inner)

    def test_static_files_are_compressed_but_the_api_is_not(self):
        from fastapi.testclient import TestClient
        c = TestClient(self.main.app)
        r = c.get("/static/js/app.js", headers={"Accept-Encoding": "gzip"})
        self.assertEqual(r.headers.get("content-encoding"), "gzip")
        r = c.get("/api/health", headers={"Accept-Encoding": "gzip"})
        self.assertIsNone(r.headers.get("content-encoding"))


class Packaging(unittest.TestCase):
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def test_every_static_file_is_installed(self):
        # debian/redstonepanel.install names each file, so a new icon or page left out of it
        # would be missing from the .deb (a broken image or 404 only on real installs)
        with open(os.path.join(self.ROOT, "debian", "redstonepanel.install")) as f:
            listed = {p for line in f for p in line.split()[:-1]}
        for dirpath, _, files in os.walk(os.path.join(self.ROOT, "static")):
            for name in files:
                rel = os.path.relpath(os.path.join(dirpath, name), self.ROOT).replace(os.sep, "/")
                self.assertIn(rel, listed, f"{rel} is not in debian/redstonepanel.install")

    def test_every_core_module_is_installed(self):
        # A module left out of the list makes a real install fail to start (ModuleNotFoundError)
        with open(os.path.join(self.ROOT, "debian", "redstonepanel.install")) as f:
            listed = {p for line in f for p in line.split()[:-1]}
        for name in os.listdir(os.path.join(self.ROOT, "core")):
            if name.endswith(".py"):
                self.assertIn(f"core/{name}", listed, f"core/{name} is not in debian/redstonepanel.install")

    def test_pages_link_the_icons(self):
        for page in ("index.html", "login.html"):
            with open(os.path.join(self.ROOT, "static", page), encoding="utf-8") as f:
                html = f.read()
            for href in ("/static/img/redstonepanel-icon.svg", "/static/img/favicon.ico",
                         "/static/img/apple-touch-icon.png", "/static/manifest.json"):
                self.assertIn(f'href="{href}"', html, page)
                self.assertTrue(os.path.isfile(os.path.join(self.ROOT, href.lstrip("/"))), href)


class CommunityTabs(unittest.TestCase):
    """The Community tab is drawn by hooks that community.js puts on Public pages' renderJoin and
    loadJoin. A save-button change once deleted them and the tab vanished, so keep them checked."""
    def test_tabs_are_hooked_onto_public_pages(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "static", "js", "community.js"), encoding="utf-8") as f:
            js = f.read()
        for part in ("ServerApp.renderJoin = function", "ServerApp.loadJoin = function",
                     "this.renderJoinTabs();", "ServerApp.renderJoinTabs()"):
            self.assertIn(part, js)


if __name__ == "__main__":
    unittest.main()


class Dialogs(unittest.TestCase):
    """1.38.2: the panel's own dialogs replace the browser's confirm() and prompt()."""
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def read(self, name):
        with open(os.path.join(self.ROOT, "static", "js", name), encoding="utf-8") as f:
            return f.read()

    def test_no_browser_confirm_or_prompt(self):
        import re
        for name in ("app.js", "invites.js", "community.js"):
            hits = re.findall(r"(?<![\w.$])(?:confirm|prompt)\(", self.read(name))
            self.assertEqual(hits, [], f"{name} still calls the browser's confirm or prompt")

    def test_dialogs_script_is_loaded_before_the_app_and_installed(self):
        with open(os.path.join(self.ROOT, "static", "index.html"), encoding="utf-8") as f:
            page = f.read()
        self.assertLess(page.index("/static/js/dialogs.js"), page.index("/static/js/app.js"))
        with open(os.path.join(self.ROOT, "debian", "redstonepanel.install"), encoding="utf-8") as f:
            self.assertIn("static/js/dialogs.js", f.read())


class Accessibility(Dialogs):
    """1.38.4: spoken status messages, named fields, Retry on failed loads, readable colours."""

    def test_status_region_and_field_names(self):
        js = self.read("dialogs.js")
        self.assertIn("aria-live", js)
        self.assertIn("rp-live", js)
        self.assertIn("aria-label", js)

    def test_failed_loads_offer_retry(self):
        js = self.read("app.js")
        self.assertIn("loadFailed(what, e, retry", js)
        for method in ("loadChat", "loadPlayers", "loadAccess", "loadPerf", "loadDashboard", "loadWorlds", "loadJoin", "loadPorts"):
            self.assertRegex(js, r"loadFailed\([^\n]*'%s'" % method)
            self.assertRegex(js, r"\n\s+async %s\(" % method)
        self.assertNotIn('console.error("Log fetch failed")', js)

    def test_table_action_columns_have_a_name(self):
        js = self.read("app.js")
        self.assertNotIn("<th></th>", js)

    def test_contrast_overrides_are_built_into_the_stylesheet(self):
        with open(os.path.join(self.ROOT, "static", "css", "tailwind.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn("#15803d", css)
        self.assertIn("#a39e99", css)


class LoginPage(unittest.TestCase):
    """1.38.3: the sign-in page uses the panel's dialog, not the browser's alert."""
    def test_no_browser_alert(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "static", "login.html"), encoding="utf-8") as f:
            page = f.read()
        import re
        self.assertEqual(re.findall(r"(?<![\w.$])alert\(", page), [])
        self.assertIn("/static/js/dialogs.js", page)
