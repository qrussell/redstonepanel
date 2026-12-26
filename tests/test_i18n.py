"""Languages (1.44): the translation files are safe to show and in step with the panel.

static/i18n/<lang>.json maps the panel's English to another language (docs/design/translations.md).
These checks run on every merge, so a translation can't break the page:
- every file reads as JSON, has a name and only text values;
- a translation keeps the {placeholders} of its English, so a value still lands in it;
- a translation adds no HTML (the panel sets text, never markup, but a stray "<b>" would show);
- static/js/i18n.js offers exactly the languages that have a file;
- the server hands a language to the page as a script, and refuses anything else.
How much of each language is translated is reported, not checked: English shows where a
translation is missing. `python3 packaging/i18n/extract.py --update` brings the files in step.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I18N = os.path.join(ROOT, "static", "i18n")
sys.path.insert(0, os.path.join(ROOT, "packaging", "i18n"))
import extract  # noqa: E402
import functools  # noqa: E402
extract.collect = functools.lru_cache(maxsize=None)(extract.collect)

PH = re.compile(r"\{[\w$]+\}")


def files():
    return sorted(f[:-5] for f in os.listdir(I18N) if f.endswith(".json"))


class Files(unittest.TestCase):
    def test_well_formed(self):
        self.assertTrue(files(), "no languages")
        for lang in files():
            with open(os.path.join(I18N, lang + ".json"), encoding="utf-8") as f:
                data = json.load(f)
            self.assertTrue(data.get("name"), lang)
            self.assertIsInstance(data.get("strings"), dict, lang)
            for k, v in data["strings"].items():
                self.assertIsInstance(v, str, f"{lang}: {k!r}")

    def test_placeholders_kept(self):
        for lang in files():
            for k, v in extract.load(lang)["strings"].items():
                if v:
                    self.assertEqual(sorted(PH.findall(k)), sorted(PH.findall(v)), f"{lang}: {k!r} -> {v!r}")

    def test_no_markup_added(self):
        for lang in files():
            for k, v in extract.load(lang)["strings"].items():
                if v and ("<" in v or ">" in v):
                    self.assertEqual(sorted(re.findall(r"</?\w+", k)), sorted(re.findall(r"</?\w+", v)), f"{lang}: {k!r} -> {v!r}")

    def test_offered_languages_have_files(self):
        with open(os.path.join(ROOT, "static", "js", "i18n.js"), encoding="utf-8") as f:
            src = f.read()
        block = src[src.index("const LANGUAGES = ["):src.index("];", src.index("const LANGUAGES = ["))]
        offered = re.findall(r"\['([\w-]+)',", block)
        self.assertEqual(offered[0], "en")
        self.assertEqual(sorted(offered[1:]), files())
        for code, name in re.findall(r"\['([\w-]+)', '([^']+)'\]", block):
            if code != "en":
                self.assertEqual(extract.load(code)["name"], name)

    def test_extract_finds_the_panels_text(self):
        found = extract.collect()
        for s in ("Sign out", "Back up now", "Remember this device for 30 days", "Language"):
            self.assertIn(s, found)
        # code isn't text
        for s in ("w-11 h-11", "rp_lang", "application/json"):
            self.assertNotIn(s, found)

    def test_extract_tells_text_from_code(self):
        text = ("Channel{1}", "Performance{0}", "use https://{1}", "below, under", "Only an http:// or https:// address.")
        code = ("join-rule-{k}-{id}-{i}", "{0}px", "node:{id}", "text-sm mb-2 {0}", "button, a, input, select, label",
                "details[open]", "sftp://{0}@{host}:{port}/", "sudo redstonepanel uninstall", "\\x1b[A", "use strict",
                "position:fixed;bottom:16px;right:16px", "{seg}L{1},{base}L{3},{base}Z")
        for s in text:
            self.assertTrue(extract.looks_like_text(s), s)
        for s in code:
            self.assertFalse(extract.looks_like_text(s), s)
        # a tag built in pieces gives its title, nothing else
        self.assertEqual(extract.pieces('disabled title="Save your address first"'), ["Save your address first"])
        self.assertEqual(extract.pieces('data-key="{0}"'), [])
        # JS escapes are undone, and search words marked i18n-off are left out
        self.assertEqual(extract.js_strings("x = `the panel\\'s page`"), ["the panel's page"])
        self.assertEqual(extract.js_strings("// i18n-off\nk = 'host name'\n// i18n-on\nt = 'Hi there'"), ["Hi there"])
        # Needs attention lines the server builds, and the state words it sends, are found too
        src = 'def attention():\n    """Needs attention items."""\n    return [f"The last backup of {name} failed: " + why, "[PORTS] log"]\n'
        self.assertEqual(extract.py_attention(src), ["The last backup of {name} failed: {why}", "[PORTS] log"])
        self.assertIn("online", extract.js_strings("// i18n-words\nconst W = ['online', 'offline'];\n// i18n-end"))
        found = extract.collect()
        for s in ("online", "offline", "The last backup of {0} failed: {1}", "{unit} has failed."):
            self.assertIn(s, found)
        self.assertNotIn("host name sidebar title rename", found)
        self.assertIn("Save your internet address first", found)

    def test_coverage_report(self):
        found = extract.collect()
        for lang in files():
            strings = extract.load(lang)["strings"]
            done = sum(1 for k in found if strings.get(k))
            print(f"\n  {lang}: {done}/{len(found)} translated", end="")


class Served(unittest.TestCase):
    def test_language_script(self):
        from fastapi.testclient import TestClient
        import main
        c = TestClient(main.app)
        lang = files()[0]
        r = c.get(f"/static/i18n/{lang}.js")
        self.assertEqual(r.status_code, 200)
        self.assertIn("javascript", r.headers["content-type"])
        self.assertTrue(r.text.startswith("RP_I18N.load({"))
        self.assertNotIn("</script", r.text.lower())
        for bad in ("xx", "../main", "es.json", "EN"):
            self.assertEqual(c.get(f"/static/i18n/{bad}.js").status_code, 404, bad)

    def test_package_ships_them(self):
        with open(os.path.join(ROOT, "debian", "redstonepanel.install"), encoding="utf-8") as f:
            shipped = f.read()
        self.assertIn("static/js/i18n.js", shipped)
        for lang in files():
            self.assertIn(f"static/i18n/{lang}.json", shipped)

    def test_pages_load_it_first(self):
        for page in ("index.html", "login.html"):
            with open(os.path.join(ROOT, "static", page), encoding="utf-8") as f:
                html = f.read()
            self.assertIn('<script src="/static/js/i18n.js"></script>', html)
            self.assertLess(html.index("/static/js/i18n.js"), html.index("</head>"), page)


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class Browser(unittest.TestCase):
    def test_node_tests_pass(self):
        r = subprocess.run(["node", "--test", os.path.join(ROOT, "tests", "js", "i18n.test.js")],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-1000:])


if __name__ == "__main__":
    unittest.main()
