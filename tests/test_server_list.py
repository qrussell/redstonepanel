"""The sidebar's server list refreshes itself (1.41.2): after a node was unreachable, its servers
come back without reloading the page. The logic is in static/js/app.js, tested with Node
(tests/js/server-list.test.js)."""
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class ServerList(unittest.TestCase):
    def test_node_tests_pass(self):
        r = subprocess.run(["node", "--test", os.path.join(ROOT, "tests", "js", "server-list.test.js")],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-1000:])


if __name__ == "__main__":
    unittest.main()
