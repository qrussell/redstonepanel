"""Release notes show the screenshots of their own version: an image link names the release's
tag, not main, or an old release would show today's UI (as 1.11-1.16.1 did after the 1.16.2
redesign). Run: python -m unittest discover -s tests"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES = os.path.join(ROOT, "release-notes")
IMAGE = re.compile(r"qrussell/redstonepanel/(?:raw/)?([^/\s\"')]+)/docs/guide/images/")


class Screenshots(unittest.TestCase):
    def test_images_are_pinned_to_the_release_tag(self):
        for name in sorted(os.listdir(NOTES)):
            if not name.endswith(".md"):
                continue
            with open(os.path.join(NOTES, name), encoding="utf-8") as f:
                refs = IMAGE.findall(f.read())
            for ref in refs:
                self.assertEqual(ref, name[:-3], f"{name}: screenshot linked at {ref}, not the release's tag")


class Manual(unittest.TestCase):
    """1.32.1: the user manual said "written for 1.23.2" nine releases later. Its version and its
    New since table follow the package (debian/changelog), so a release can't forget them."""
    def setUp(self):
        with open(os.path.join(ROOT, "debian", "changelog"), encoding="utf-8") as f:
            self.version = re.match(r"redstonepanel \(([^)]+)\)", f.readline()).group(1)
        with open(os.path.join(ROOT, "docs", "guide", "README.md"), encoding="utf-8") as f:
            self.manual = f.read()

    def test_written_for_the_packaged_version(self):
        m = re.search(r"written for\s+version \*\*([^*]+)\*\*", self.manual)
        self.assertIsNotNone(m, "the manual's opening names the version it's written for")
        self.assertEqual(m.group(1), self.version, "update \"written for version\" in docs/guide/README.md")

    def test_new_since_lists_the_packaged_version(self):
        rows = re.findall(r"(?m)^\| (\d+\.\d+(?:\.\d+)?) \|", self.manual)
        short = re.sub(r"\.0$", "", self.version)
        self.assertTrue({self.version, short} & set(rows),
                        f"add a {self.version} row to the manual's New since table")


if __name__ == "__main__":
    unittest.main()
