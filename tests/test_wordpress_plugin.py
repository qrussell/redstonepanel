"""The WordPress plugin (packaging/wordpress): PHP checks and the zip build."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WP = os.path.join(ROOT, "packaging", "wordpress")


class WordPressPlugin(unittest.TestCase):
    @unittest.skipUnless(shutil.which("php"), "php is not installed")
    def test_php_tests_and_syntax(self):
        r = subprocess.run(["php", os.path.join(WP, "tests", "run.php")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for d, _, names in os.walk(os.path.join(WP, "redstonepanel-community")):
            for n in names:
                if n.endswith(".php"):
                    r = subprocess.run(["php", "-l", os.path.join(d, n)], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_zip_build(self):
        out = tempfile.mkdtemp()
        r = subprocess.run([sys.executable, os.path.join(ROOT, "packaging", "build-wordpress.py"), out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        path = r.stdout.strip()
        self.assertRegex(os.path.basename(path), r"^redstonepanel-community-\d+\.\d+\.\d+\.zip$")
        names = zipfile.ZipFile(path).namelist()
        self.assertIn("redstonepanel-community/redstonepanel-community.php", names)
        self.assertTrue(all(n.startswith("redstonepanel-community/") for n in names))
        self.assertFalse(any("tests" in n for n in names))
        # reproducible
        r2 = subprocess.run([sys.executable, os.path.join(ROOT, "packaging", "build-wordpress.py"), out], capture_output=True, text=True)
        self.assertEqual(r2.stdout.strip(), path)


if __name__ == "__main__":
    unittest.main()
