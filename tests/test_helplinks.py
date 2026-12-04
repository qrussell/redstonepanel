"""Help links: every key used by a section heading has a manual page in the HELP table."""
import re
import unittest
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


class HelpLinkTests(unittest.TestCase):
    def setUp(self):
        self.js = (STATIC / "js" / "app.js").read_text(encoding="utf-8")
        self.html = (STATIC / "index.html").read_text(encoding="utf-8")
        table = re.search(r"const HELP = \{(.*?)\n\};", self.js, re.S).group(1)
        self.help = dict(re.findall(r"'?([\w-]+)'?: '([^']+)'", table))

    def test_every_key_in_the_page_has_a_target(self):
        used = set(re.findall(r'data-help="([\w-]+)"', self.html))
        used |= set(re.findall(r"helpLink\('([\w-]+)'", self.js))
        self.assertTrue(used)
        self.assertEqual(sorted(used - set(self.help)), [])

    def test_every_settings_card_has_help(self):
        cards = set(re.findall(r"\$\{card\('([\w-]+)'", self.js))
        self.assertEqual(sorted(cards - set(self.help)), [])

    def test_targets_are_manual_pages(self):
        for key, page in self.help.items():
            self.assertRegex(page, r"^(guides/)?[\w-]+\.md(#[\w-]+)?$", key)


if __name__ == "__main__":
    unittest.main()
