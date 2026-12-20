"""The AI assistant skill (packaging/build-ai-skill.py): what the release zip holds."""
import importlib.util
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from posixpath import dirname, normpath

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_ai_skill", ROOT / "packaging" / "build-ai-skill.py")
build_ai_skill = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_ai_skill)

OWN = ("redstonepanel/SKILL.md", "redstonepanel/references/setup-playbook.md",
       "redstonepanel/references/diagnostics.md", "redstonepanel/references/reporting-issues.md")


class AISkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = build_ai_skill.build(cls.tmp.name)
        with zipfile.ZipFile(cls.path) as z:
            cls.files = {n: z.read(n).decode("utf-8") for n in z.namelist()}
        cls.version = build_ai_skill.version()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_name_and_one_folder(self):
        self.assertEqual(Path(self.path).name, "redstonepanel-ai-skill.zip")
        self.assertTrue(all(n.startswith("redstonepanel/") for n in self.files))
        for name in OWN:
            self.assertIn(name, self.files)

    def test_frontmatter_follows_agent_skills(self):
        m = re.match(r"---\n(.*?)\n---\n", self.files["redstonepanel/SKILL.md"], re.S)
        self.assertTrue(m)
        meta = dict(line.split(": ", 1) for line in m.group(1).splitlines())
        self.assertEqual(meta["name"], "redstonepanel")  # same as the folder
        self.assertRegex(meta["name"], r"^[a-z0-9-]{1,64}$")
        self.assertLessEqual(len(meta["description"]), 1024)
        self.assertNotRegex(meta["description"], r"[<>]")

    def test_version_stamped(self):
        for name in OWN:
            self.assertNotIn("{{VERSION}}", self.files[name], name)
        self.assertIn(f"RedstonePanel {self.version}", self.files["redstonepanel/SKILL.md"])

    def test_guide_and_wiki_included_without_pictures(self):
        for page in ("README.md", "01-install.md", "19-command-line.md", "20-troubleshooting.md",
                     "guides/network-setup.md", "guides/quick-start.md"):
            self.assertIn("redstonepanel/references/guide/" + page, self.files)
        self.assertIn("redstonepanel/references/wiki/Roadmap.md", self.files)
        self.assertFalse([n for n in self.files if not n.endswith(".md")])
        self.assertLess(Path(self.path).stat().st_size, 2 << 20)

    def test_own_links_resolve(self):
        for name in OWN:
            text = self.files[name]
            links = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r"`((?:guide|wiki)/[\w/.-]+\.md)`", text)
            for link in links:
                if link.startswith(("http://", "https://", "#")):
                    continue
                target = link.split("#")[0]
                # `guide/...` and `wiki/...` in backticks are paths under references/
                base = "redstonepanel/references" if link.startswith(("guide/", "wiki/")) else dirname(name)
                full = normpath(f"{base}/{target}")
                if target.endswith("/"):
                    self.assertTrue(any(n.startswith(full + "/") for n in self.files), (name, link))
                else:
                    self.assertIn(full, self.files, (name, link))

    def test_reproducible(self):
        with tempfile.TemporaryDirectory() as other:
            again = build_ai_skill.build(other)
            self.assertEqual(Path(again).read_bytes(), Path(self.path).read_bytes())

    def test_prefill_links_match_the_issue_forms(self):
        text = self.files["redstonepanel/references/reporting-issues.md"]
        for form in ("bug_report", "feature_request"):
            yml = (ROOT / ".github" / "ISSUE_TEMPLATE" / f"{form}.yml").read_text(encoding="utf-8")
            ids = set(re.findall(r"^\s+id: ([\w-]+)$", yml, re.M))
            url = re.search(rf"issues/new\?template={form}\.yml&(\S+)", text).group(1)
            keys = {kv.split("=")[0] for kv in url.split("&")} - {"title"}
            self.assertTrue(keys)
            self.assertEqual(sorted(keys - ids), [], form)


if __name__ == "__main__":
    unittest.main()
