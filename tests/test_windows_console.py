"""What the Windows runner types into Bedrock's console."""
import io
import json
import unittest

from core import discordchat as C
try:
    from core.platform.windows import runner as R
except (ImportError, AttributeError, OSError):      # the runner only loads on Windows
    R = None


@unittest.skipIf(R is None, "Windows only")
class BedrockLine(unittest.TestCase):
    def test_discord_chat_becomes_ascii_and_says_the_same(self):
        sent = C.tellraw(False, "Zoë", "héllo 🎮 \"quoted\" \\ back")
        line = R.bedrock_line(sent)
        self.assertTrue(line.isascii())
        start = line.index("{")
        self.assertEqual(json.loads(line[start:]), json.loads(sent[start:]))
        self.assertIn(chr(92) + "u00a79[Discord]", line)

    def test_other_lines_stay_as_they_are(self):
        for line in ("say héllo", "stop", "tellraw @a not json é", 'allowlist add "Zoë"'):
            self.assertEqual(R.bedrock_line(line), line)

    def test_only_a_bedrock_program_gets_it(self):
        for bedrock in (True, False):
            program = R.Program("x.service", None, None)
            program.bedrock = bedrock
            program.process = type("P", (), {"stdin": io.BytesIO()})()
            self.assertTrue(program.send('tellraw @a {"rawtext": [{"text": "§9hi"}]}'))
            self.assertEqual(program.process.stdin.getvalue().isascii(), bedrock)


if __name__ == "__main__":
    unittest.main()
