"""What differs when the unit tests run on Windows (windows.yml and the python-windows GitLab job
run the whole suite there, from 1.39.2).

The suite was written on Linux and mostly checks the Linux side: systemctl, ufw, apt, screen,
the minecraft account, file modes. Those tests are skipped on Windows with linux_only(why);
the Windows side has its own tests (test_windows.py, test_mixed_cluster.py and the install test
packaging/test/test-windows.py). Everything else runs on both.
"""
import os
import stat
import sys
import unittest

WINDOWS = sys.platform == "win32"


def linux_only(why):
    """Skips a test or a class on Windows, saying which Linux behaviour it checks."""
    return unittest.skipIf(WINDOWS, f"checks Linux behaviour: {why}")


def assert_mode(test, path, mode):
    """A file's permission bits (0o600 for the panel's secrets). Windows has no such bits: there
    the panel's data folder is private by its access list, which test-windows.py checks."""
    if not WINDOWS:
        test.assertEqual(oct(stat.S_IMODE(os.stat(path).st_mode)), oct(mode))
