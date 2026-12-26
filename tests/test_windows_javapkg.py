"""The Windows Java installer's lookup (core/platform/windows/javapkg.py): when Adoptium's API is
down it says so, instead of claiming there is no such Java (seen 25 Dec 2026, HTTP 403 while
Adoptium had the API offline)."""
import io
import unittest
import urllib.error
from unittest import mock

from core.platform.windows import javapkg as J


def http(code):
    return urllib.error.HTTPError("https://api.adoptium.net/v3/x", code, "x", {}, io.BytesIO(b""))


class Latest(unittest.TestCase):
    def test_api_down(self):
        with mock.patch.object(J, "_json", side_effect=http(403)):
            with self.assertRaisesRegex(J.Problem, r"Couldn't reach Adoptium.*HTTP 403"):
                J.latest(25)

    def test_no_network(self):
        with mock.patch.object(J, "_json", side_effect=urllib.error.URLError("timed out")):
            with self.assertRaisesRegex(J.Problem, r"Couldn't reach Adoptium.*timed out"):
                J.latest(25)

    def test_really_no_such_java(self):
        with mock.patch.object(J, "_json", side_effect=http(404)):
            with self.assertRaisesRegex(J.Problem, r"Adoptium has no Java 25"):
                J.latest(25)
        with mock.patch.object(J, "_json", return_value=[]):
            with self.assertRaisesRegex(J.Problem, r"Adoptium has no Java 25"):
                J.latest(25)

    def test_jdk_when_no_jre(self):
        jdk = [{"binary": {"package": {"link": "https://github.com/x/j.zip", "checksum": "AB", "size": 5}},
                "release_name": "jdk-25+36"}]
        with mock.patch.object(J, "_json", side_effect=[http(404), jdk]):
            got = J.latest(25)
        self.assertEqual((got["kind"], got["sha256"]), ("jdk", "ab"))


if __name__ == "__main__":
    unittest.main()
