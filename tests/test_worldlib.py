"""1.31: the world library (core/worldlib.py). Server folders, backups and the library live in
temp folders; services are stand-ins. Linux only (fcntl, like the backups it builds on).
Run: python -m unittest discover -s tests"""
import gzip
import hashlib
import io
import json
import os
import struct
import sys
import tarfile
import tempfile
import unittest
import zipfile
from unittest import mock
from tests.oscheck import assert_mode  # noqa: E402

TMP = tempfile.mkdtemp(prefix="rp-test-worldlib-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
os.environ.setdefault("RP_BACKUP_DIR", os.path.join(TMP, "backups"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import fcntl  # noqa: F401
    from core import backups as B, manager as M, worldlib as W  # noqa: E402
except ImportError:          # Windows
    W = None

try:
    from fastapi.testclient import TestClient
    HAVE_FASTAPI = True
except (ImportError, RuntimeError):
    HAVE_FASTAPI = False


def write(path, content="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb" if isinstance(content, bytes) else "w") as f:
        f.write(content)


def rb(path):
    with open(path, "rb") as f:
        return f.read()


# --- a tiny NBT writer, enough for level.dat ---
def _tag(e, t, value):
    if t == 4:
        return struct.pack(e + "q", value)
    if t == 3:
        return struct.pack(e + "i", value)
    if t == 8:
        b = value.encode()
        return struct.pack(e + "H", len(b)) + b
    if t == 9:
        inner, items = value
        return bytes([inner]) + struct.pack(e + "i", len(items)) + b"".join(_tag(e, inner, v) for v in items)
    if t == 10:
        out = b""
        for name, (tt, v) in value.items():
            n = name.encode()
            out += bytes([tt]) + struct.pack(e + "H", len(n)) + n + _tag(e, tt, v)
        return out + b"\x00"
    raise ValueError(t)


def java_level_dat(version="1.21.4", seed=12345, name="My World"):
    root = {"Data": (10, {"LevelName": (8, name), "Version": (10, {"Name": (8, version)}),
                          "WorldGenSettings": (10, {"seed": (4, seed)})})}
    return gzip.compress(b"\x0a\x00\x00" + _tag(">", 10, root))


def bedrock_level_dat(version=(1, 21, 50, 0, 0), seed=-42, name="Bedrock level"):
    root = {"LevelName": (8, name), "RandomSeed": (4, seed), "lastOpenedWithVersion": (9, (3, list(version)))}
    body = b"\x0a\x00\x00" + _tag("<", 10, root)
    return struct.pack("<ii", 10, len(body)) + body


@unittest.skipIf(W is None, "needs Linux (fcntl)")
class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(dir=TMP)
        self.units = os.path.join(self.root, "units")
        self.servers = os.path.join(self.root, "opt")
        os.makedirs(self.units)
        self.running = {}
        self.calls = []
        self.edition = {}
        self.log = []
        self.versions = {}
        p = [
            mock.patch.object(B, "BACKUP_ROOT", os.path.join(self.root, "backups")),
            mock.patch.object(B, "UNIT_DIR", self.units),
            mock.patch.object(B, "SCHEDULE_FILE", os.path.join(self.root, "data", "backups.json")),
            mock.patch.object(B, "STATUS_DIR", os.path.join(self.root, "data", "status")),
            mock.patch.object(B, "_is_active", lambda s: self.running.get(s, False)),
            mock.patch.object(B, "_edition", lambda s, d: self.edition.get(s, "java")),
            mock.patch.object(B.notify, "send", lambda *a, **k: None),
            mock.patch.object(M, "get_server_dir", lambda s: os.path.join(self.servers, s)),
            mock.patch.object(M, "_check_server", self._check_server),
            mock.patch.object(M, "write_log", self.log.append),
            mock.patch.object(W.services, "stop", lambda s, **k: self.calls.append(("stop", s))),
            mock.patch.object(W.services, "start", lambda s, **k: self.calls.append(("start", s))),
            mock.patch.object(W.system, "give_to_game_account", lambda d: None),
            mock.patch.object(W.panel_settings, "display_name", lambda *a: "Basement"),
            mock.patch.object(W, "server_version", lambda s, d, e: self.versions.get(s)),
        ]
        for x in p:
            x.start()
            self.addCleanup(x.stop)

    def _check_server(self, name):
        if not os.path.isfile(os.path.join(self.units, f"{name}.service")):
            raise M.ServerError(f"No server {name}")

    def java_server(self, name="minecraft-java", level="world", split=False, loader="vanilla", version="1.21.4",
                    marker="old"):
        d = os.path.join(self.servers, name)
        write(os.path.join(d, "server.properties"), f"level-name={level}\nserver-port=25565\n")
        write(os.path.join(d, "server.jar"), "jar")
        write(os.path.join(d, ".redstonepanel-server.json"), json.dumps({"loader": loader, "minecraft": version}))
        write(os.path.join(d, level, "level.dat"), java_level_dat(version))
        write(os.path.join(d, level, "region", "r.0.0.mca"), f"{marker}-overworld")
        if split:
            write(os.path.join(d, f"{level}_nether", "DIM-1", "region", "r.0.0.mca"), f"{marker}-nether")
            write(os.path.join(d, f"{level}_nether", "level.dat"), java_level_dat(version))
            write(os.path.join(d, f"{level}_the_end", "DIM1", "region", "r.0.0.mca"), f"{marker}-end")
        else:
            write(os.path.join(d, level, "DIM-1", "region", "r.0.0.mca"), f"{marker}-nether")
        write(os.path.join(d, level, "session.lock"), "lock")
        write(os.path.join(self.units, f"{name}.service"), "")
        self.edition[name] = "java"
        self.versions[name] = version
        return d

    def bedrock_server(self, name="minecraft-bedrock", level="Bedrock level", marker="old"):
        d = os.path.join(self.servers, name)
        write(os.path.join(d, "server.properties"), f"level-name={level}\n")
        write(os.path.join(d, "bedrock_server"), "bin")
        w = os.path.join(d, "worlds", level)
        write(os.path.join(w, "level.dat"), bedrock_level_dat())
        write(os.path.join(w, "db", "000005.ldb"), f"{marker}-" + "A" * 100)
        write(os.path.join(w, "db", "CURRENT"), "MANIFEST-1")
        write(os.path.join(self.units, f"{name}.service"), "")
        self.edition[name] = "bedrock"
        self.versions[name] = "1.21.50.07"
        return d

    def names(self, wid):
        with tarfile.open(W.archive_path(wid)) as t:
            return t.getnames()

    def read(self, path):
        with open(path) as f:
            return f.read()


class Saving(Base):
    def test_stopped_java_server_with_split_dimensions(self):
        self.java_server(split=True, loader="paper")
        meta = W.save_from_server("minecraft-java", "Survival", "Season 1", actor="alex")
        names = self.names(meta["id"])
        self.assertEqual(names[0], W.MANIFEST)
        self.assertIn("world/level.dat", names)
        self.assertIn("world/region/r.0.0.mca", names)
        self.assertIn("world_nether/DIM-1/region/r.0.0.mca", names)
        self.assertIn("world_the_end/DIM1/region/r.0.0.mca", names)
        self.assertNotIn("world/session.lock", names)
        self.assertFalse(any(n.startswith(("server.jar", "server.properties")) for n in names))
        got = W.get(meta["id"])
        self.assertEqual(got["name"], "Survival")
        self.assertEqual(got["note"], "Season 1")
        self.assertEqual(got["edition"], "java")
        self.assertEqual(got["loader"], "paper")
        self.assertEqual(got["minecraft"], "1.21.4")
        self.assertEqual(got["seed"], "12345")
        self.assertEqual(got["source_server"], "minecraft-java")
        self.assertEqual(got["parts"], ["world", "world_nether", "world_the_end"])
        self.assertEqual(got["sha256"], hashlib.sha256(rb(W.archive_path(meta["id"]))).hexdigest())
        assert_mode(self, W.archive_path(meta["id"]), 0o600)
        self.assertTrue(got["consistent"])
        self.assertEqual([w["id"] for w in W.list_worlds()], [meta["id"]])
        self.assertEqual(W.summary()["count"], 1)

    def test_custom_level_name_and_missing_world(self):
        self.java_server(level="hub")
        meta = W.save_from_server("minecraft-java")
        self.assertEqual(meta["level_name"], "hub")
        self.assertIn("world/level.dat", self.names(meta["id"]))
        d = os.path.join(self.servers, "minecraft-java")
        write(os.path.join(d, "server.properties"), "level-name=nothere\n")
        with self.assertRaises(W.LibraryError):
            W.save_from_server("minecraft-java")
        write(os.path.join(d, "server.properties"), "level-name=../etc\n")
        with self.assertRaises(W.LibraryError):
            W.save_from_server("minecraft-java")

    def test_running_java_pauses_saving(self):
        self.java_server()
        self.running["minecraft-java"] = True
        sent = []
        with mock.patch.object(B, "_java_rcon", lambda d: lambda cmd, timeout=10: sent.append(cmd)):
            meta = W.save_from_server("minecraft-java")
        self.assertEqual(sent, ["save-off", "save-all flush", "save-on"])
        self.assertTrue(meta["consistent"])

    def test_running_java_without_rcon_is_marked(self):
        self.java_server()
        self.running["minecraft-java"] = True
        meta = W.save_from_server("minecraft-java")
        self.assertFalse(meta["consistent"])

    def test_running_bedrock_copies_only_held_bytes(self):
        self.bedrock_server()
        self.running["minecraft-bedrock"] = True
        screen = []
        held = [("Bedrock level/db/000005.ldb", 20), ("Bedrock level/level.dat",
                len(bedrock_level_dat()))]
        with mock.patch.object(B, "_bedrock_hold", lambda s, d: held), \
                mock.patch.object(B, "_screen", lambda s, cmd: screen.append(cmd) or True):
            meta = W.save_from_server("minecraft-bedrock")
        self.assertEqual(screen, ["save resume"])
        with tarfile.open(W.archive_path(meta["id"])) as t:
            self.assertEqual(t.extractfile("world/db/000005.ldb").read(), (b"old-" + b"A" * 100)[:20])
            self.assertNotIn("world/db/CURRENT", t.getnames())
        self.assertEqual(meta["edition"], "bedrock")
        self.assertEqual(meta["seed"], "-42")
        self.assertTrue(meta["consistent"])

    def test_a_backup_running_refuses(self):
        self.java_server()
        fd = B._lock("minecraft-java")
        try:
            with self.assertRaises(B.BackupError):
                W.save_from_server("minecraft-java")
        finally:
            os.close(fd)


class LevelDat(Base):
    def test_reads_java_and_bedrock(self):
        p = os.path.join(self.root, "j.dat")
        write(p, java_level_dat("1.20.1", 99, "Hub"))
        self.assertEqual(W.level_info(p, "java"), {"minecraft": "1.20.1", "seed": "99", "level_name": "Hub"})
        write(p, bedrock_level_dat((1, 21, 60, 0, 0), 7))
        self.assertEqual(W.level_info(p, "bedrock"), {"minecraft": "1.21.60", "seed": "7",
                                                      "level_name": "Bedrock level"})
        write(p, b"rubbish")
        self.assertEqual(W.level_info(p, "java"), {})

    def test_seed_from_26_world_gen_settings(self):
        # 26.1 and later: no seed in level.dat, it's in world_gen_settings.dat
        root = {"Data": (10, {"LevelName": (8, "w"), "Version": (10, {"Name": (8, "26.3")})})}
        gen = gzip.compress(b"\x0a\x00\x00" + _tag(">", 10, {"data": (10, {"seed": (4, -77)})}))
        for where in (("data", "minecraft"), ("dimensions", "minecraft", "overworld", "data", "minecraft")):
            w = os.path.join(self.root, "w-" + where[0])
            write(os.path.join(w, "level.dat"), gzip.compress(b"\x0a\x00\x00" + _tag(">", 10, root)))
            write(os.path.join(w, *where, "world_gen_settings.dat"), gen)
            self.assertEqual(W.level_info(os.path.join(w, "level.dat"), "java"),
                             {"minecraft": "26.3", "seed": "-77", "level_name": "w"})

    def test_newer_than(self):
        self.assertTrue(W.newer_than("1.21.4", "1.20.1", "java"))
        self.assertFalse(W.newer_than("1.20.1", "1.21.4", "java"))
        self.assertFalse(W.newer_than("1.21.4", "1.21.4", "java"))
        self.assertTrue(W.newer_than("1.21.60", "1.21.50.07", "bedrock"))
        self.assertFalse(W.newer_than("1.21.50", "1.21.50.07", "bedrock"))
        self.assertFalse(W.newer_than(None, "1.21.4", "java"))


class Uploading(Base):
    def zip_of(self, files):
        p = os.path.join(self.root, "up.zip")
        with zipfile.ZipFile(p, "w") as z:
            for name, data in files.items():
                z.writestr(name, data)
        return p

    def test_zipped_java_world_folder(self):
        p = self.zip_of({"MyWorld/level.dat": java_level_dat("1.21.1", 5), "MyWorld/region/r.0.0.mca": "chunks",
                         "__MACOSX/._x": "junk"})
        meta = W.add_upload(p, None, "from a friend", actor="alex", filename="MyWorld.zip")
        self.assertEqual(meta["edition"], "java")
        self.assertEqual(meta["name"], "MyWorld")
        self.assertEqual(meta["minecraft"], "1.21.1")
        self.assertEqual(meta["origin"], "upload")
        self.assertIn("world/region/r.0.0.mca", self.names(meta["id"]))
        self.assertEqual([x for x in os.listdir(W.root()) if x.startswith(".")], [])   # staging gone

    def test_server_backup_with_split_dimensions(self):
        p = os.path.join(self.root, "backup.tar.gz")
        with tarfile.open(p, "w:gz") as t:
            for name, data in {"server/world/level.dat": java_level_dat(), "server/world_nether/DIM-1/r": b"n",
                               "server/world_the_end/DIM1/r": b"e", "server/server.properties": b"x"}.items():
                ti = tarfile.TarInfo(name)
                ti.size = len(data)
                t.addfile(ti, io.BytesIO(data))
        meta = W.add_upload(p, "Old server", "")
        self.assertEqual(sorted(meta["parts"]), ["world", "world_nether", "world_the_end"])
        self.assertNotIn("server.properties", " ".join(self.names(meta["id"])))

    def test_mcworld(self):
        p = self.zip_of({"level.dat": bedrock_level_dat(), "db/CURRENT": "MANIFEST-1", "levelname.txt": "Island"})
        meta = W.add_upload(p, None, "", filename="Island.mcworld")
        self.assertEqual(meta["edition"], "bedrock")
        self.assertEqual(meta["name"], "Island")
        self.assertIn("world/db/CURRENT", self.names(meta["id"]))

    def test_no_level_dat_and_bad_paths_are_refused(self):
        with self.assertRaises(W.LibraryError):
            W.add_upload(self.zip_of({"readme.txt": "hi"}), "x", "")
        with self.assertRaises(W.LibraryError):
            W.add_upload(self.zip_of({"../evil/level.dat": "x"}), "x", "")
        self.assertEqual(W.list_worlds(), [])


class Editing(Base):
    def test_rename_note_delete_and_zip(self):
        self.bedrock_server()
        meta = W.save_from_server("minecraft-bedrock", "Island")
        W.update(meta["id"], name="  Island  2 ", note="new note")
        got = W.get(meta["id"])
        self.assertEqual((got["name"], got["note"]), ("Island 2", "new note"))
        path, filename = W.export_zip(meta["id"])
        self.assertEqual(filename, "Island 2.mcworld")
        with zipfile.ZipFile(path) as z:
            self.assertIn("level.dat", z.namelist())
            self.assertIn("db/000005.ldb", z.namelist())
        os.remove(path)
        W.delete(meta["id"])
        self.assertEqual(W.list_worlds(), [])
        with self.assertRaises(W.LibraryError):
            W.get(meta["id"])
        with self.assertRaises(W.LibraryError):
            W.get("../../etc/passwd")

    def test_names_are_cleaned(self):
        with self.assertRaises(W.LibraryError):
            W.clean_name("   ")
        self.assertEqual(W.clean_name("a\nb\x00c"), "a bc")
        self.assertEqual(len(W.clean_name("x" * 500)), W.MAX_NAME)
        self.assertEqual(W.safe_filename('../a/b"c', ".zip"), "abc.zip")


class Loading(Base):
    def test_switch_world_keeps_the_old_one(self):
        self.java_server("minecraft-a", marker="a")
        self.java_server("minecraft-b", marker="b")
        meta = W.save_from_server("minecraft-a", "A world")
        self.running["minecraft-b"] = True
        out = W.load_into(meta["id"], "minecraft-b", actor="alex")
        d = os.path.join(self.servers, "minecraft-b")
        self.assertEqual(self.read(os.path.join(d, "world", "region", "r.0.0.mca")), "a-overworld")
        self.assertEqual(self.read(os.path.join(d, "world", "DIM-1", "region", "r.0.0.mca")), "a-nether")
        self.assertEqual(self.calls, [("stop", "minecraft-b"), ("start", "minecraft-b")])
        self.assertTrue(out["pre_backup"].startswith("minecraft-b-"))
        self.assertTrue(os.path.isfile(os.path.join(B.server_backup_dir("minecraft-b"), out["pre_backup"])))
        saved = W.get(out["saved"]["id"])
        self.assertEqual(saved["origin"], "switch")
        with tarfile.open(W.archive_path(saved["id"])) as t:
            self.assertEqual(t.extractfile("world/region/r.0.0.mca").read(), b"b-overworld")
        self.assertEqual([x for x in os.listdir(d) if x.startswith(".redstonepanel-world-")], [])

    def test_paper_world_into_vanilla_moves_dimensions_back(self):
        self.java_server("minecraft-a", split=True, loader="paper", marker="a")
        self.java_server("minecraft-b", loader="fabric", marker="b")
        meta = W.save_from_server("minecraft-a")
        W.load_into(meta["id"], "minecraft-b", save_current=False)
        d = os.path.join(self.servers, "minecraft-b")
        self.assertEqual(self.read(os.path.join(d, "world", "DIM-1", "region", "r.0.0.mca")), "a-nether")
        self.assertEqual(self.read(os.path.join(d, "world", "DIM1", "region", "r.0.0.mca")), "a-end")
        self.assertFalse(os.path.exists(os.path.join(d, "world_nether")))

    def test_paper_26_world_into_vanilla_moves_its_settings_back(self):
        self.java_server("minecraft-a", loader="paper", marker="a")
        src = os.path.join(self.servers, "minecraft-a", "world", "dimensions", "minecraft", "overworld",
                           "data", "minecraft")
        for name in ("world_gen_settings.dat", "game_rules.dat"):
            write(os.path.join(src, name), "paper-" + name)
        self.java_server("minecraft-b", loader="vanilla", marker="b")
        meta = W.save_from_server("minecraft-a")
        W.load_into(meta["id"], "minecraft-b", save_current=False)
        data = os.path.join(self.servers, "minecraft-b", "world", "data", "minecraft")
        self.assertEqual(self.read(os.path.join(data, "world_gen_settings.dat")), "paper-world_gen_settings.dat")
        self.assertEqual(self.read(os.path.join(data, "game_rules.dat")), "paper-game_rules.dat")
        # into another Paper server nothing moves
        self.java_server("minecraft-c", loader="paper", marker="c")
        W.load_into(meta["id"], "minecraft-c", save_current=False)
        c = os.path.join(self.servers, "minecraft-c", "world")
        self.assertFalse(os.path.exists(os.path.join(c, "data", "minecraft", "world_gen_settings.dat")))
        self.assertTrue(os.path.exists(os.path.join(c, "dimensions", "minecraft", "overworld", "data",
                                                    "minecraft", "world_gen_settings.dat")))

    def test_vanilla_world_into_paper_drops_its_old_nether(self):
        self.java_server("minecraft-a", marker="a")
        self.java_server("minecraft-b", split=True, loader="paper", marker="b")
        meta = W.save_from_server("minecraft-a")
        W.load_into(meta["id"], "minecraft-b", save_current=False)
        d = os.path.join(self.servers, "minecraft-b")
        # Paper splits the vanilla world's DIM-1 off itself on first start; the old Nether must not stay
        self.assertFalse(os.path.exists(os.path.join(d, "world_nether")))
        self.assertFalse(os.path.exists(os.path.join(d, "world_the_end")))
        self.assertEqual(self.read(os.path.join(d, "world", "DIM-1", "region", "r.0.0.mca")), "a-nether")

    def test_bedrock_world(self):
        self.bedrock_server("minecraft-x", marker="x")
        self.bedrock_server("minecraft-y", level="level", marker="y")
        meta = W.save_from_server("minecraft-x")
        W.load_into(meta["id"], "minecraft-y")
        d = os.path.join(self.servers, "minecraft-y")
        self.assertTrue(self.read(os.path.join(d, "worlds", "level", "db", "000005.ldb")).startswith("x-"))

    def test_refusals(self):
        self.java_server("minecraft-new", version="1.21.4")
        self.java_server("minecraft-old", version="1.20.1")
        self.bedrock_server("minecraft-bedrock")
        meta = W.save_from_server("minecraft-new")
        with self.assertRaises(W.LibraryError) as e:
            W.load_into(meta["id"], "minecraft-bedrock")
        self.assertIn("Java and Bedrock", str(e.exception))
        with self.assertRaises(W.LibraryError) as e:
            W.load_into(meta["id"], "minecraft-old")
        self.assertIn("1.21.4", str(e.exception))
        with self.assertRaises(M.ServerError):
            W.load_into(meta["id"], "minecraft-missing")
        self.assertEqual(self.calls, [])                       # nothing stopped
        d = os.path.join(self.servers, "minecraft-old")
        self.assertEqual(self.read(os.path.join(d, "world", "region", "r.0.0.mca")), "old-overworld")

    def test_new_server_from_world(self):
        self.java_server("minecraft-a", marker="a")
        meta = W.save_from_server("minecraft-a")
        mc = os.path.join(self.servers, "minecraft-new")
        write(os.path.join(mc, "server.properties"), "server-port=25566\n")
        write(os.path.join(mc, ".redstonepanel-server.json"), json.dumps({"loader": "paper", "minecraft": "1.21.5"}))
        W.deploy_prepare(meta["id"], "java")(mc)
        self.assertEqual(self.read(os.path.join(mc, "world", "region", "r.0.0.mca")), "a-overworld")
        with self.assertRaises(W.LibraryError):
            W.deploy_prepare(meta["id"], "bedrock")
        old = os.path.join(self.servers, "minecraft-older")
        write(os.path.join(old, "server.properties"), "")
        write(os.path.join(old, ".redstonepanel-server.json"), json.dumps({"loader": "vanilla", "minecraft": "1.20"}))
        with self.assertRaises(W.LibraryError):
            W.deploy_prepare(meta["id"], "java")(old)


class Receiving(Base):
    def test_copy_keeps_id_and_checks_the_bytes(self):
        self.java_server()
        meta = W.save_from_server("minecraft-java", "Shared")
        data = rb(W.archive_path(meta["id"]))
        sha = hashlib.sha256(data).hexdigest()
        other = os.path.join(self.root, "other-lib")
        with mock.patch.object(W, "LIB_DIR", other):
            with self.assertRaises(W.LibraryError):
                W.receive(meta["id"], len(data), "0" * 64, [data])
            self.assertEqual(W.list_worlds(), [])
            got = W.receive(meta["id"], len(data), sha, [data[:10], data[10:]], name="Shared", note="n",
                            from_panel="Master")
            self.assertEqual(got["origin"], "copy")
            self.assertEqual(got["source_panel"], "Master")
            self.assertEqual(got["edition"], "java")
            again = W.receive(meta["id"], len(data), sha, [data])
            self.assertTrue(again["existed"])
            self.assertEqual(len(W.list_worlds()), 1)

    def test_copy_between_members(self):
        self.java_server()
        meta = W.save_from_server("minecraft-java", "Shared")
        got = {}

        class Fake:
            id, name = "n-abc123", "Garage"

            def receive(self, m, chunks, from_panel, actor):
                got["bytes"] = b"".join(chunks)
                got["from"] = from_panel
                return {"id": m["id"]}
        with mock.patch.object(W, "member", lambda mid, actor="panel": W.Local() if mid == "local" else Fake()):
            out = W.copy_between("local", meta["id"], "n-abc123", "alex")
        self.assertEqual(out["to_name"], "Garage")
        self.assertEqual(got["bytes"], rb(W.archive_path(meta["id"])))
        self.assertEqual(got["from"], "Basement")
        with self.assertRaises(W.LibraryError):
            W.copy_between("local", meta["id"], "local")


@unittest.skipUnless(HAVE_FASTAPI and W is not None, "needs fastapi")
class Routes(Base):
    def setUp(self):
        super().setUp()
        import main
        self.main = main
        self.client = TestClient(main.app)

    def as_user(self, role):
        user = {"username": "alex", "role": role, "source": "local"}
        p = mock.patch.object(self.main.auth, "read_session_token", lambda t: user)
        p.start()
        self.addCleanup(p.stop)
        self.client.cookies.set(self.main.auth.SESSION_COOKIE, "x")

    def test_admins_only(self):
        self.as_user("user")
        self.assertEqual(self.client.get("/api/library").status_code, 403)
        self.assertEqual(self.client.post("/api/servers/minecraft-java/library", json={}).status_code, 403)

    def test_upload_list_and_download(self):
        self.as_user("admin")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("w/level.dat", java_level_dat())
            z.writestr("w/region/r.0.0.mca", "chunks")
        r = self.client.post("/api/library/upload", files={"file": ("w.zip", buf.getvalue())},
                             data={"name": "Uploaded", "note": ""})
        self.assertEqual(r.status_code, 200, r.text)
        wid = r.json()["id"]
        r = self.client.get("/api/library")
        self.assertEqual([w["name"] for w in r.json()["worlds"]], ["Uploaded"])
        r = self.client.get(f"/api/library/{wid}/file")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(hashlib.sha256(r.content).hexdigest(), W.get(wid)["sha256"])
        self.assertEqual(self.client.get("/api/library/w-0000000000000000").status_code, 404)

    def test_removing_with_library_stops_the_server_before_copying(self):
        self.as_user("admin")
        self.java_server("minecraft-a", marker="a")
        self.running["minecraft-a"] = True
        order = []

        def stop(name, action):
            order.append(("stop", name))
            self.running[name] = False

        saved = W.save_from_server
        with mock.patch.object(self.main.manager, "control_server", stop), \
                mock.patch.object(self.main.worldlib, "save_from_server",
                                  lambda *a, **k: (order.append(("save", self.running["minecraft-a"])), saved(*a, **k))[1]), \
                mock.patch.object(self.main.manager, "remove_server", lambda n, k: order.append(("remove", n))):
            r = self.client.delete("/api/servers/minecraft-a?keep_world=true&library=true")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(order, [("stop", "minecraft-a"), ("save", False), ("remove", "minecraft-a")])
        meta = W.list_worlds()[0]
        self.assertEqual(meta["origin"], "removed")
        self.assertTrue(meta.get("consistent", True))

    def test_browsers_cant_reach_the_receiving_end(self):
        self.as_user("admin")
        r = self.client.put("/api/cluster/world-library/in/w-0000000000000000?size=1&sha256=" + "0" * 64,
                            content=b"x")
        self.assertEqual(r.status_code, 403)


if __name__ == "__main__":
    unittest.main()
