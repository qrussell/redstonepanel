"""Tests for the Bedrock chat relay pack fix (1.33.3): core/bedrocklevel.py turns on the world's
Beta APIs experiment in level.dat, and core/manager.py writes the pack for the beta Script API
module of the installed Bedrock version (world.afterEvents.chatSend is beta only).
Run: python -m unittest discover -s tests"""
import contextlib
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-bedrocklevel-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import bedrocklevel as BL  # noqa: E402
from core import manager  # noqa: E402


def _s(text):
    b = text.encode()
    return struct.pack("<H", len(b)) + b


def _tag(t, name, payload):
    return struct.pack("<b", t) + _s(name) + payload


def sample_level(experiments=None):
    """A level.dat with one of every tag type, like the game writes (little-endian)."""
    body = b"".join([
        _tag(BL.STRING, "LevelName", _s("Bedrock level")),
        _tag(BL.BYTE, "commandsEnabled", struct.pack("<b", 1)),
        _tag(BL.SHORT, "s", struct.pack("<h", -3)),
        _tag(BL.INT, "GameType", struct.pack("<i", 0)),
        _tag(BL.LONG, "RandomSeed", struct.pack("<q", -1234567890123)),
        _tag(BL.FLOAT, "lightningLevel", struct.pack("<f", 0.5)),
        _tag(BL.DOUBLE, "d", struct.pack("<d", 2.25)),
        _tag(BL.BYTE_ARRAY, "ba", struct.pack("<i", 3) + b"\x01\x02\x03"),
        _tag(BL.INT_ARRAY, "ia", struct.pack("<i", 2) + struct.pack("<ii", 7, 8)),
        _tag(BL.LONG_ARRAY, "la", struct.pack("<i", 1) + struct.pack("<q", 9)),
        _tag(BL.LIST, "lastOpenedWithVersion", struct.pack("<bi", BL.INT, 3) + struct.pack("<iii", 1, 26, 66)),
        _tag(BL.LIST, "empty", struct.pack("<bi", BL.END, 0)),
        _tag(BL.COMPOUND, "abilities", _tag(BL.BYTE, "flying", b"\x00") + b"\x00"),
    ])
    if experiments is not None:
        body += _tag(BL.COMPOUND, "experiments",
                     b"".join(_tag(BL.BYTE, k, struct.pack("<b", v)) for k, v in experiments) + b"\x00")
    root = struct.pack("<b", BL.COMPOUND) + _s("") + body + b"\x00"
    return struct.pack("<ii", 10, len(root)) + root


class LevelDat(unittest.TestCase):
    def test_round_trip_is_byte_for_byte(self):
        for exp in (None, [("data_driven_items", 1)]):
            data = sample_level(exp)
            self.assertEqual(BL.dump(*BL.parse(data)), data)

    def test_turns_on_beta_apis_and_keeps_everything_else(self):
        data = sample_level([("data_driven_items", 1), ("gametest", 0)])
        version, name, root = BL.parse(data)
        self.assertFalse(BL.beta_apis_on(root))
        self.assertTrue(BL.turn_on_beta_apis(root))
        out = BL.dump(version, name, root)
        v2, n2, root2 = BL.parse(out)
        self.assertEqual((v2, n2), (10, ""))
        self.assertTrue(BL.beta_apis_on(root2))
        exp = dict((k, v) for _, k, v in [i for i in root2 if i[1] == "experiments"][0][2])
        self.assertEqual(exp, {"data_driven_items": 1, "gametest": 1, "experiments_ever_used": 1,
                               "saved_with_toggled_experiments": 1})
        self.assertEqual([i[1] for i in root2][:13], [i[1] for i in BL.parse(data)[2]][:13])
        self.assertFalse(BL.turn_on_beta_apis(root2))          # already on: nothing to change

    def test_adds_experiments_when_the_world_has_none(self):
        version, name, root = BL.parse(sample_level())
        self.assertTrue(BL.turn_on_beta_apis(root))
        self.assertTrue(BL.beta_apis_on(BL.parse(BL.dump(version, name, root))[2]))

    def test_bad_files_are_refused(self):
        data = sample_level()
        for bad in (b"", b"\x00" * 7, data[:-1], data[:8] + b"\x05" + data[9:],
                    struct.pack("<ii", 10, 4) + b"\x0a\x00\x00\x63"):
            with self.assertRaises(BL.LevelError):
                BL.parse(bad)

    def test_ensure_writes_the_file_once_and_keeps_level_dat_old(self):
        d = tempfile.mkdtemp(dir=TMP)
        data = sample_level()
        with open(os.path.join(d, "level.dat"), "wb") as f:
            f.write(data)
        self.assertTrue(BL.ensure_beta_apis(d))
        with open(os.path.join(d, "level.dat_old"), "rb") as f:
            self.assertEqual(f.read(), data)
        with open(os.path.join(d, "level.dat"), "rb") as f:
            self.assertTrue(BL.beta_apis_on(BL.parse(f.read())[2]))
        self.assertFalse(BL.ensure_beta_apis(d))
        self.assertFalse(os.path.exists(os.path.join(d, "level.dat.rp-new")))


class ModuleVersion(unittest.TestCase):
    def test_known_versions(self):
        v = manager.chat_pack_module_version
        self.assertEqual(v("1.26.66.1"), "2.12.0-beta")
        self.assertEqual(v("1.26.60"), "2.12.0-beta")
        self.assertEqual(v("1.21.84.1"), "2.0.0-beta")
        self.assertEqual(v("1.21.131.1"), "2.5.0-beta")
        self.assertEqual(v("1.26.3.1"), "2.6.0-beta")

    def test_newer_and_odd_versions(self):
        v = manager.chat_pack_module_version
        self.assertEqual(v("1.26.70.26"), "2.13.0-beta")       # counts on past the table
        self.assertEqual(v("1.26.81"), "2.14.0-beta")
        self.assertEqual(v("1.20.80"), "1.12.0-beta")          # older than the table: its oldest
        self.assertEqual(v(None), "2.12.0-beta")
        self.assertEqual(v("not a version"), "2.12.0-beta")
        self.assertTrue(v("1.27.0").endswith("-beta"))

    def test_the_stable_api_has_no_chat_event(self):
        # The bug this fixes: "2.0.0" (stable) has no world.afterEvents.chatSend
        self.assertNotIn("CHAT_PACK_SERVER_MODULE", dir(manager))
        self.assertIn("world.afterEvents.chatSend", manager.CHAT_PACK_MAIN_JS)


class InstallPack(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(dir=TMP)
        self.world = os.path.join(self.d, "worlds", "Bedrock level")
        os.makedirs(self.world)
        with open(os.path.join(self.world, "level.dat"), "wb") as f:
            f.write(sample_level())
        open(os.path.join(self.d, manager.paths.BEDROCK_PROGRAM), "w").close()      # bedrock_server(.exe)
        with open(os.path.join(self.d, "server.properties"), "w") as f:
            f.write("level-name=Bedrock level\n")
        self.running = False
        patches = [
            mock.patch.object(manager, "get_server_dir", lambda name: self.d),
            mock.patch.object(manager.system, "game_files", contextlib.nullcontext),
            mock.patch.object(manager.system, "give_to_game_account", lambda d: None),
            mock.patch.object(manager.services, "is_active", lambda name: self.running),
            mock.patch("core.updates.bedrock_installed", lambda d: "1.26.66.1"),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.d, True)

    def manifest(self):
        with open(os.path.join(self.d, "behavior_packs", "redstonepanel_chat", "manifest.json")) as f:
            return json.load(f)

    def beta_on(self):
        with open(os.path.join(self.world, "level.dat"), "rb") as f:
            return BL.beta_apis_on(BL.parse(f.read())[2])

    def test_install_while_stopped_uses_the_beta_module_and_turns_beta_apis_on(self):
        manager.install_bedrock_chat_pack("minecraft-bedrock")
        self.assertEqual(self.manifest()["dependencies"],
                         [{"module_name": "@minecraft/server", "version": "2.12.0-beta"}])
        with open(os.path.join(self.world, "world_behavior_packs.json")) as f:
            self.assertEqual(json.load(f), [{"pack_id": manager.CHAT_PACK_UUID, "version": [1, 0, 0]}])
        self.assertTrue(self.beta_on())
        self.assertFalse(manager.chat_pack_needs_stop("minecraft-bedrock"))

    def test_install_while_running_leaves_level_dat_for_the_restart(self):
        self.running = True
        manager.install_bedrock_chat_pack("minecraft-bedrock")
        self.assertFalse(self.beta_on())
        self.assertTrue(manager.chat_pack_needs_stop("minecraft-bedrock"))
        calls = []

        def control(unit, action, elevate=False):
            calls.append(action)
            if action == "stop":
                self.running = False
        with mock.patch.object(manager.services, "control", control), \
                mock.patch.object(manager, "_unit_path", lambda name: os.path.join(self.d, manager.paths.BEDROCK_PROGRAM)), \
                mock.patch("core.transfer.is_moving", lambda name: False), \
                mock.patch("core.portaudit.start_check", lambda name: None):
            manager.control_server("minecraft-bedrock", "restart")
        self.assertEqual(calls, ["stop", "start"])
        self.assertTrue(self.beta_on())

    def test_an_old_pack_is_moved_to_the_beta_module_before_start(self):
        manager.install_bedrock_chat_pack("minecraft-bedrock")
        path = os.path.join(self.d, "behavior_packs", "redstonepanel_chat", "manifest.json")
        m = self.manifest()
        m["dependencies"][0]["version"] = "2.0.0"                # what 1.21.0-1.33.2 wrote
        with open(path, "w") as f:
            json.dump(m, f)
        manager.refresh_bedrock_chat_pack("minecraft-bedrock")
        self.assertEqual(self.manifest()["dependencies"][0]["version"], "2.12.0-beta")

    def test_live_chat_state(self):
        state = lambda: manager.chat_pack_state("minecraft-bedrock")
        self.assertEqual(state(), "missing")
        self.running = True
        manager.install_bedrock_chat_pack("minecraft-bedrock")
        self.assertEqual(state(), "restart")                     # Beta APIs wait for the restart
        self.running = False
        manager.refresh_bedrock_chat_pack("minecraft-bedrock")
        self.assertEqual(state(), "ready")
        with mock.patch("core.updates.bedrock_installed", lambda d: "1.26.75.1"):
            self.assertEqual(state(), "restart")                 # updated: the pack moves on at start
        with mock.patch.object(manager, "is_bedrock_folder", lambda d: False):
            self.assertIsNone(state())

    def test_the_pack_needs_content_logging_to_the_console(self):
        key = manager.CONTENT_LOG_KEY
        manager.install_bedrock_chat_pack("minecraft-bedrock")
        self.assertEqual(manager.read_properties(self.d).get(key), "true")
        manager.write_properties(self.d, {key: "false"})         # a server that had the pack before 1.34
        self.assertEqual(manager.chat_pack_state("minecraft-bedrock"), "restart")
        manager.refresh_bedrock_chat_pack("minecraft-bedrock")   # runs before the server starts
        self.assertEqual(manager.read_properties(self.d).get(key), "true")
        self.assertEqual(manager.chat_pack_state("minecraft-bedrock"), "ready")

    def test_no_pack_means_nothing_is_touched(self):
        manager.refresh_bedrock_chat_pack("minecraft-bedrock")
        self.assertFalse(os.path.exists(os.path.join(self.d, "behavior_packs")))
        self.assertFalse(self.beta_on())
        self.assertFalse(manager.chat_pack_needs_stop("minecraft-bedrock"))


if __name__ == "__main__":
    unittest.main()
