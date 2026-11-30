"""The world library (1.31): worlds kept apart from any server, never pruned.

Until 1.31 a world belonged to one server: its backups are pruned by that server's schedule,
World & Maps could download or rename only the active world, and templates hold settings, not
worlds. The library is one list of saved worlds per panel:

    <backups>/library/<id>.tar.gz   the world (below)
    <backups>/library/<id>.json     what it is: name, note, edition, Minecraft version, loader,
                                    seed, size, SHA-256, where it came from, when

<backups> is /var/backups/redstonepanel on Linux and the panel's backups folder on Windows
(core.platform.paths.BACKUP_ROOT), so the library sits next to the backups and outside every
server folder: removing or purging a server never touches it.

An archive holds the world under fixed names, whatever the server called it:

    .redstonepanel-world.json       the same description (first member; never unpacked)
    world/...                       the level folder (Java), or worlds/<level>/ (Bedrock)
    world_nether/... world_the_end/...
                                    Java worlds from Paper or Purpur, which keep the Nether and
                                    the End in folders of their own

Ways in: Save to library (World & Maps, taken safely while the server runs, the way backups
are), Upload a world (.zip, .tar.gz or Bedrock .mcworld, unpacked with Import's path checks),
Keep the world in the library when a server is removed, a copy from another cluster member, and
a copy brought back from backup storage (1.16.11).

Ways out: Load into server or Switch world (a backup of the server first; the world it had goes
into the library), New server from world (New server > Advanced options > World), Download
(.tar.gz, .zip for Java, .mcworld for Bedrock), copy to another cluster member, copy to backup
storage.

A world from a newer Minecraft than the server is refused, since an older version damages it;
Java and Bedrock worlds never mix. Everything here is for admins only: a library world can go
into any server.
"""
import gzip
import hashlib
import io
import json
import os
import re
import secrets
import shutil
import struct
import tarfile
import tempfile
import threading
import time
import zipfile

from core import backups, manager, rcon, winnames
from core import settings as panel_settings
from core.platform import paths, services, system

LIB_DIR = None                  # tests point this at a temp folder; else <backups>/library
ID_RE = re.compile(r"^w-[0-9a-f]{16}$")
FILE_RE = re.compile(r"^(w-[0-9a-f]{16})\.tar\.gz$")
MANIFEST = ".redstonepanel-world.json"
PARTS = ("world", "world_nether", "world_the_end")
JAVA_SUFFIX = {"world": "", "world_nether": "_nether", "world_the_end": "_the_end"}
ORIGINS = ("server", "upload", "removed", "switch", "copy", "storage")
MAX_NAME = 80
MAX_NOTE = 500
MAX_LEVEL_DAT = 16 << 20
STORAGE_FOLDER = "world-library"   # <panel id>/world-library/<id>.tar.gz on backup storage
CHUNK = 1 << 16

_lock = threading.Lock()


class LibraryError(ValueError):
    """Something a user can act on (message is safe to show)."""
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


# ---------------------------------------------------------------------------
# Where and what
# ---------------------------------------------------------------------------
def root():
    return LIB_DIR or os.path.join(backups.BACKUP_ROOT, "library")


def _ensure_root():
    r = root()
    os.makedirs(r, mode=0o700, exist_ok=True)
    try:
        os.chmod(backups.BACKUP_ROOT, 0o700)
        os.chmod(r, 0o700)
    except OSError:
        pass
    return r


def _check_id(wid):
    if not ID_RE.fullmatch(wid or ""):
        raise LibraryError("No such world in the library.", 404)
    return wid


def archive_path(wid):
    return os.path.join(root(), f"{_check_id(wid)}.tar.gz")


def _meta_path(wid):
    return os.path.join(root(), f"{_check_id(wid)}.json")


def new_id():
    return "w-" + secrets.token_hex(8)


def clean_name(name, default=None):
    name = " ".join(str(name or "").split())[:MAX_NAME]
    name = "".join(c for c in name if c.isprintable())
    if not name:
        if default:
            return clean_name(default)
        raise LibraryError("Give the world a name.")
    return name


def clean_note(note):
    note = str(note or "").replace("\r\n", "\n")[:MAX_NOTE]
    return "".join(c for c in note if c.isprintable() or c == "\n").strip()


def _clean_meta(data, wid=None):
    """A world's description, with only the fields the panel writes and sane values."""
    if not isinstance(data, dict):
        return None
    out = {}
    for k in ("name", "note", "edition", "minecraft", "loader", "build", "level_name", "source_server",
              "source_panel", "origin", "by", "seed"):
        v = data.get(k)
        if v is None or v == "":
            continue
        out[k] = str(v)[:MAX_NOTE if k == "note" else MAX_NAME]
    for k in ("created", "size", "unpacked", "copied_to_storage"):
        if isinstance(data.get(k), int) and not isinstance(data.get(k), bool) and data[k] >= 0:
            out[k] = data[k]
    if isinstance(data.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", data["sha256"]):
        out["sha256"] = data["sha256"]
    if isinstance(data.get("parts"), list):
        out["parts"] = [p for p in data["parts"] if p in PARTS]
    if isinstance(data.get("consistent"), bool):
        out["consistent"] = data["consistent"]
    if isinstance(data.get("storage"), dict):
        out["storage"] = {k: v for k, v in data["storage"].items()
                          if re.fullmatch(r"t-[0-9a-f]{8}", str(k)) and isinstance(v, int)}
    if out.get("edition") not in ("java", "bedrock"):
        return None
    if out.get("origin") not in ORIGINS:
        out["origin"] = "upload"
    if wid:
        out["id"] = wid
    out.setdefault("name", wid or "World")
    return out


def _write_meta(meta):
    wid = _check_id(meta["id"])
    tmp = os.path.join(root(), f".{wid}.json.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(meta, f, sort_keys=True)
    os.replace(tmp, _meta_path(wid))


def _read_meta(wid):
    try:
        with open(_meta_path(wid)) as f:
            return _clean_meta(json.load(f), wid)
    except (OSError, ValueError):
        return None


def list_worlds():
    """Every world in the library, newest first."""
    r = root()
    out = []
    if not os.path.isdir(r):
        return out
    for f in os.listdir(r):
        m = FILE_RE.fullmatch(f)
        if not m:
            continue
        meta = _read_meta(m.group(1))
        if not meta:
            continue
        try:
            meta["size"] = os.path.getsize(os.path.join(r, f))
        except OSError:
            continue
        out.append(meta)
    out.sort(key=lambda w: (w.get("created", 0), w["id"]), reverse=True)
    return out


def get(wid):
    path = archive_path(wid)
    meta = _read_meta(wid)
    if not meta or not os.path.isfile(path):
        raise LibraryError("No such world in the library.", 404)
    meta["size"] = os.path.getsize(path)
    return meta


def summary():
    """For the dashboard's disk card: how many worlds and how many bytes."""
    worlds = list_worlds()
    return {"count": len(worlds), "size": sum(w.get("size", 0) for w in worlds)}


def view():
    """The Worlds page: the library, where it lives and how much room is left."""
    worlds = list_worlds()
    r = root()
    try:
        free = shutil.disk_usage(r if os.path.isdir(r) else backups.BACKUP_ROOT
                                 if os.path.isdir(backups.BACKUP_ROOT) else os.path.dirname(r)).free
    except OSError:
        free = None
    return {"worlds": worlds, "folder": r, "free": free, "size": sum(w.get("size", 0) for w in worlds),
            "panel": panel_settings.display_name(), "windows": paths.WINDOWS}


# ---------------------------------------------------------------------------
# Reading level.dat: version, seed and name, for worlds the panel didn't save itself
# ---------------------------------------------------------------------------
# From Minecraft 26.1 the seed is no longer in level.dat but in world_gen_settings.dat: in the
# world's data folder on vanilla and modded servers, in the overworld's folder on Paper
GEN_SETTINGS = (("data", "minecraft", "world_gen_settings.dat"),
                ("dimensions", "minecraft", "overworld", "data", "minecraft", "world_gen_settings.dat"))


def _gen_settings_seed(world):
    """The seed from a 26.x Java world's world_gen_settings.dat, or None."""
    from core.convert import _nbt_payload
    for parts in GEN_SETTINGS:
        try:
            with open(os.path.join(world, *parts), "rb") as f:
                data = f.read(MAX_LEVEL_DAT + 1)
            if len(data) > MAX_LEVEL_DAT:
                continue
            buf = gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
            if not buf or buf[0] != 10:
                continue
            n = struct.unpack_from(">H", buf, 1)[0]
            top, _ = _nbt_payload(buf, 3 + n, 10)
            d = top.get("data") if isinstance(top.get("data"), dict) else top
            seed = d.get("seed")
            if isinstance(seed, int):
                return seed
        except (OSError, ValueError, IndexError, struct.error, EOFError, AttributeError, TypeError):
            continue
    return None


def level_info(path, edition):
    """{minecraft, seed, level_name} from a level.dat, as far as it says. Never raises."""
    from core.convert import _nbt_payload
    out = {}
    try:
        with open(path, "rb") as f:
            data = f.read(MAX_LEVEL_DAT + 1)
        if len(data) > MAX_LEVEL_DAT:
            return out
        if edition == "java":
            buf = gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
            if not buf or buf[0] != 10:
                return out
            n = struct.unpack_from(">H", buf, 1)[0]
            top, _ = _nbt_payload(buf, 3 + n, 10)
            d = top.get("Data") if isinstance(top.get("Data"), dict) else {}
            version = d.get("Version") if isinstance(d.get("Version"), dict) else {}
            if isinstance(version.get("Name"), str):
                out["minecraft"] = version["Name"]
            gen = d.get("WorldGenSettings") if isinstance(d.get("WorldGenSettings"), dict) else {}
            seed = gen.get("seed", d.get("RandomSeed"))
            if not isinstance(seed, int):
                seed = _gen_settings_seed(os.path.dirname(path))
            if isinstance(seed, int):
                out["seed"] = str(seed)
            if isinstance(d.get("LevelName"), str):
                out["level_name"] = d["LevelName"]
        else:
            buf = data[8:]                 # Bedrock: version and length, then little-endian NBT
            if not buf or buf[0] != 10:
                return out
            n = struct.unpack_from("<H", buf, 1)[0]
            top, _ = _nbt_payload(buf, 3 + n, 10, e="<")
            v = top.get("lastOpenedWithVersion")
            if isinstance(v, list) and v and all(isinstance(x, int) for x in v):
                parts = list(v[:4])
                while len(parts) > 3 and parts[-1] == 0:
                    parts.pop()
                out["minecraft"] = ".".join(str(x) for x in parts)
            if isinstance(top.get("RandomSeed"), int):
                out["seed"] = str(top["RandomSeed"])
            if isinstance(top.get("LevelName"), str):
                out["level_name"] = top["LevelName"]
    except (OSError, ValueError, IndexError, struct.error, EOFError, AttributeError, TypeError):
        return {}
    return {k: v[:MAX_NAME] for k, v in out.items()}


def _numbers(version):
    return tuple(int(x) for x in re.findall(r"\d+", str(version or "")))


def newer_than(world_version, server_version, edition):
    """True when a world last opened by world_version is too new for a server on server_version.
    Unknown versions never refuse."""
    if not world_version or not server_version:
        return False
    if edition == "bedrock":
        w, s = _numbers(world_version)[:3], _numbers(server_version)[:3]
        return bool(w and s) and w > s
    from core import javaservers
    try:
        return bool(javaservers._older(server_version, world_version))
    except Exception:
        return False


def server_version(server, d, edition):
    if edition == "java":
        from core import javaservers
        return (javaservers.read_info(d) or {}).get("minecraft")
    try:
        from core import updates
        return updates.bedrock_installed(d)
    except Exception:
        return None


def _check_version(meta, version, target):
    if newer_than(meta.get("minecraft"), version, meta["edition"]):
        raise LibraryError(f"'{meta['name']}' was last opened by Minecraft {meta['minecraft']}, and {target} runs "
                           f"{version}. An older version can't open a newer world without damaging it. Update "
                           f"{target} to {meta['minecraft']} or newer first.", 409)


# ---------------------------------------------------------------------------
# Writing an archive
# ---------------------------------------------------------------------------
_is_junction = getattr(os.path, "isjunction", lambda path: False)


def _add_dir(tar, src, arc, as_game=True):
    """Adds the folder src to tar as arc/... Links are left out, never followed. as_game: read as
    the game account (a server folder); False for the panel's own staging folders."""
    count = 0
    for top, dirs, files in os.walk(src):
        rel = os.path.relpath(top, src).replace(os.sep, "/")
        here = arc if rel == "." else f"{arc}/{rel}"
        dirs[:] = sorted(n for n in dirs if not os.path.islink(os.path.join(top, n))
                         and not _is_junction(os.path.join(top, n)))
        info = tarfile.TarInfo(here)
        info.type, info.mode, info.mtime = tarfile.DIRTYPE, 0o755, int(time.time())
        tar.addfile(info)
        for name in sorted(files):
            path = os.path.join(top, name)
            if name == "session.lock" or os.path.islink(path):
                continue
            try:
                if as_game:
                    with system.game_files():
                        backups._add_file(tar, path, f"{here}/{name}")
                else:
                    backups._add_file(tar, path, f"{here}/{name}")
                count += 1
            except FileNotFoundError:
                pass                       # deleted by the running server while we walked
    return count


def _add_manifest(tar, meta):
    data = json.dumps({k: v for k, v in meta.items() if k not in ("sha256", "size", "storage")},
                      sort_keys=True).encode()
    ti = tarfile.TarInfo(MANIFEST)
    ti.size, ti.mode, ti.mtime = len(data), 0o600, int(time.time())
    tar.addfile(ti, io.BytesIO(data))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _folder_bytes(path):
    total = 0
    for top, dirs, files in os.walk(path):
        dirs[:] = [n for n in dirs if not os.path.islink(os.path.join(top, n))]
        for n in files:
            try:
                total += os.lstat(os.path.join(top, n)).st_size
            except OSError:
                pass
    return total


def _room_for(nbytes, where=None):
    where = where or _ensure_root()
    free = shutil.disk_usage(where).free
    if nbytes * 1.05 > free:
        raise LibraryError(f"Not enough disk space for the library: this world needs about "
                           f"{nbytes / 1e9:.1f} GB, {free / 1e9:.1f} GB is free.", 507)


def _write_world(meta, fill):
    """Writes <id>.tar.gz: the manifest, then fill(tar). Records size and SHA-256, writes the
    description and returns it. A half-written archive never takes the final name."""
    _ensure_root()
    wid = meta["id"]
    final = archive_path(wid)
    partial = final + ".partial"
    try:
        fd = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as raw, tarfile.open(fileobj=raw, mode="w:gz", compresslevel=6) as tar:
            _add_manifest(tar, meta)
            extra = fill(tar) or {}
        os.replace(partial, final)
    finally:
        if os.path.exists(partial):
            os.remove(partial)
    meta.update(extra)
    meta["size"] = os.path.getsize(final)
    meta["sha256"] = sha256_file(final)
    _write_meta(meta)
    return meta


# ---------------------------------------------------------------------------
# Save to library: a server's active world
# ---------------------------------------------------------------------------
def _plain(name):
    return bool(name) and name not in (".", "..") and "/" not in name and "\\" not in name and "\x00" not in name


def server_world(server, d, edition):
    """(level, {part: folder}) of the server's active world. Java: the level folder and, when
    Paper or Purpur split them off, <level>_nether and <level>_the_end. Bedrock: worlds/<level>."""
    props = manager.read_properties(d)
    level = props.get("level-name") or ("world" if edition == "java" else "Bedrock level")
    if not _plain(level):
        raise LibraryError(f"level-name ('{level}') isn't a folder name in the server folder; fix it in "
                           f"server.properties first.")
    if edition == "java":
        found = {}
        for part, suffix in JAVA_SUFFIX.items():
            p = os.path.join(d, level + suffix)
            if os.path.isdir(p) and not os.path.islink(p) and not _is_junction(p):
                found[part] = p
        if "world" not in found:
            raise LibraryError(f"{server} has no world folder '{level}' yet. Start it once to make one.", 404)
        return level, found
    base = os.path.join(d, "worlds")
    p = os.path.join(base, level)
    if not os.path.isdir(p) and os.path.isdir(base):
        # Without a level-name line, Bedrock 1.26 calls the folder "level": use the only one there
        only = [n for n in os.listdir(base) if os.path.isdir(os.path.join(base, n))
                and not os.path.islink(os.path.join(base, n))]
        if len(only) == 1:
            level, p = only[0], os.path.join(base, only[0])
    if not os.path.isdir(p) or os.path.islink(p) or _is_junction(p):
        raise LibraryError(f"{server} has no world folder 'worlds/{level}' yet. Start it once to make one.", 404)
    return level, {"world": p}


def _describe_server(server, d, edition, level, found):
    m = backups._manifest(server, d, edition, "library")
    meta = {"edition": edition, "level_name": level, "source_server": server,
            "source_panel": panel_settings.display_name()}
    meta.update({k: m[k] for k in ("minecraft", "loader", "build") if m.get(k)})
    info = level_info(os.path.join(found["world"], "level.dat"), edition)
    if info.get("seed"):
        meta["seed"] = info["seed"]
    if not meta.get("minecraft") and info.get("minecraft"):
        meta["minecraft"] = info["minecraft"]
    return meta


def save_from_server(server, name=None, note="", actor="panel", origin="server"):
    """Copies the server's active world into the library, safely while it runs (Java: save-off
    and save-all flush over RCON; Bedrock: save hold). Returns the new world's description."""
    manager._check_server(server)
    d = manager.get_server_dir(server)
    if not os.path.isdir(d):
        raise LibraryError(f"{server}'s folder is missing.", 404)
    edition = backups._edition(server, d)
    level, found = server_world(server, d, edition)
    _room_for(sum(_folder_bytes(p) for p in found.values()) // 2)
    meta = {"id": new_id(), "name": clean_name(name, default=f"{server} {level}"), "note": clean_note(note),
            "origin": origin if origin in ORIGINS else "server", "by": str(actor)[:MAX_NAME],
            "created": int(time.time())}
    meta.update(_describe_server(server, d, edition, level, found))
    fd = backups._lock(server)               # never at the same time as a backup of it
    try:
        running = backups._is_active(server)

        def fill(tar):
            consistent = True
            if not running:
                for part, p in found.items():
                    _add_dir(tar, p, part)
            elif edition == "java":
                consistent = _save_running_java(server, d, tar, found)
            else:
                consistent = _save_running_bedrock(server, d, tar, found)
            return {"parts": sorted(found), "consistent": consistent,
                    "unpacked": sum(_folder_bytes(p) for p in found.values())}
        manager.write_log(f"[WORLDS] {actor}: saving {server}'s world '{level}' to the world library as "
                          f"'{meta['name']}'{' (server running)' if running else ''}.")
        meta = _write_world(meta, fill)
    finally:
        os.close(fd)
    manager.write_log(f"[WORLDS] Saved '{meta['name']}' ({meta['size'] / 1048576:.1f} MB) to the world library"
                      + ("" if meta.get("consistent", True) else "; copied while the server was writing (no RCON)")
                      + ".")
    return meta


def _save_running_java(server, d, tar, found):
    send = backups._java_rcon(d)
    if not send:
        manager.write_log(f"[WARNING] {server} is running without RCON, so its world is copied while the server may "
                          f"be writing it. Open its Live Chat tab once to set RCON up for consistent copies.")
        for part, p in found.items():
            _add_dir(tar, p, part)
        return False
    try:
        send("save-off")
        send("save-all flush", timeout=backups.JAVA_SAVE_TIMEOUT)
        ok = True
    except rcon.RconError as e:
        manager.write_log(f"[WARNING] RCON to {server} failed ({e}); copying its world live.")
        ok = False
    try:
        for part, p in found.items():
            _add_dir(tar, p, part)
    finally:
        try:
            send("save-on")
        except rcon.RconError as e:
            manager.write_log(f"[ERROR] Couldn't turn saving back on for {server} ({e}). "
                              f"Run 'save-on' in its console, or restart it.")
    return ok


def _save_running_bedrock(server, d, tar, found):
    files = backups._bedrock_hold(server, d)
    try:
        if files is None:
            manager.write_log(f"[WARNING] {server} didn't answer 'save query' through screen; copying its world live.")
            _add_dir(tar, found["world"], "world")
            return False
        folder = os.path.basename(found["world"])
        held = [(rel, size) for rel, size in files if rel.split("/", 1)[0] == folder and "/" in rel]
        if not held:
            _add_dir(tar, found["world"], "world")
            return False
        dirs = set()
        for rel, size in held:
            inner = rel.split("/", 1)[1]
            parts = inner.split("/")[:-1]
            for i in range(len(parts)):
                dirs.add("/".join(parts[:i + 1]))
        for x in ["world"] + [f"world/{p}" for p in sorted(dirs)]:
            info = tarfile.TarInfo(x)
            info.type, info.mode, info.mtime = tarfile.DIRTYPE, 0o755, int(time.time())
            tar.addfile(info)
        for rel, size in held:
            info = tarfile.TarInfo("world/" + rel.split("/", 1)[1])
            info.size, info.mtime, info.mode = size, int(time.time()), 0o644
            with system.game_files(), open(os.path.join(d, "worlds", rel), "rb") as f:
                tar.addfile(info, f)        # exactly `size` bytes: what Bedrock said is ready
        return True
    finally:
        backups._screen(server, "save resume")


# ---------------------------------------------------------------------------
# Upload a world
# ---------------------------------------------------------------------------
def find_world(top, max_depth=4):
    """(edition, {part: folder}, level) of the world in an unpacked upload, or raise. The world
    is the shallowest folder with a level.dat: Bedrock when a db/ folder sits next to it."""
    best = None
    for here, dirs, files in os.walk(top):
        depth = 0 if here == top else os.path.relpath(here, top).count(os.sep) + 1
        dirs[:] = sorted(n for n in dirs if not os.path.islink(os.path.join(here, n)))
        if depth >= max_depth:
            dirs[:] = []
        if "level.dat" in files and not os.path.islink(os.path.join(here, "level.dat")):
            if best is None or depth < best[0]:
                best = (depth, here)
    if not best:
        raise LibraryError("No world found: the upload has no level.dat. Upload a world folder (zipped), a "
                           "server backup, or a Bedrock .mcworld.")
    main = best[1]
    if os.path.isdir(os.path.join(main, "db")):
        return "bedrock", {"world": main}, os.path.basename(main) if main != top else None
    found = {"world": main}
    level = os.path.basename(main) if main != top else None
    if level:
        for part, suffix in JAVA_SUFFIX.items():
            p = os.path.join(os.path.dirname(main), level + suffix)
            if suffix and os.path.isdir(p) and not os.path.islink(p):
                found[part] = p
    return "java", found, level


def add_upload(path, name=None, note="", actor="panel", filename=None):
    """A world uploaded as .zip, .tar.gz or .mcworld, into the library."""
    from core import archive
    _ensure_root()
    try:
        staging, top = archive.unpack(path, root())
    except archive.ArchiveError as e:
        raise LibraryError(str(e))
    try:
        edition, found, level = find_world(top)
        info = level_info(os.path.join(found["world"], "level.dat"), edition)
        guess = (os.path.splitext(os.path.basename(filename or ""))[0].replace(".tar", "")
                 or info.get("level_name") or level or "Uploaded world")
        meta = {"id": new_id(), "name": clean_name(name, default=guess), "note": clean_note(note),
                "edition": edition, "origin": "upload", "by": str(actor)[:MAX_NAME], "created": int(time.time()),
                "level_name": level or info.get("level_name") or ("world" if edition == "java" else "Bedrock level"),
                "source_panel": panel_settings.display_name()}
        meta.update({k: info[k] for k in ("minecraft", "seed") if info.get(k)})

        def fill(tar):
            for part, p in found.items():
                _add_dir(tar, p, part, as_game=False)
            return {"parts": sorted(found), "consistent": True,
                    "unpacked": sum(_folder_bytes(p) for p in found.values())}
        meta = _write_world(meta, fill)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    manager.write_log(f"[WORLDS] {actor}: uploaded '{meta['name']}' ({meta['edition'].capitalize()}"
                      + (f" {meta['minecraft']}" if meta.get("minecraft") else "")
                      + f", {meta['size'] / 1048576:.1f} MB) into the world library.")
    return meta


# ---------------------------------------------------------------------------
# Rename, note, delete, download
# ---------------------------------------------------------------------------
def update(wid, name=None, note=None, actor="panel"):
    with _lock:
        meta = get(wid)
        old = meta["name"]
        if name is not None:
            meta["name"] = clean_name(name)
        if note is not None:
            meta["note"] = clean_note(note)
        _write_meta(meta)
    if meta["name"] != old:
        manager.write_log(f"[WORLDS] {actor}: renamed the library world '{old}' to '{meta['name']}'.")
    return meta


def delete(wid, actor="panel"):
    meta = get(wid)
    for p in (archive_path(wid), _meta_path(wid)):
        try:
            os.remove(p)
        except FileNotFoundError:
            pass
    manager.write_log(f"[WORLDS] {actor}: deleted '{meta['name']}' from the world library.")
    return {"status": "success"}


def read_chunks(path):
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                return
            yield chunk


def safe_filename(name, ext):
    base = re.sub(r"[^A-Za-z0-9._ -]+", "", name).strip(" .") or "world"
    return base[:60] + ext


def _members(tar):
    """The archive's world members, only plain relative paths under the fixed part names."""
    out = []
    for m in tar:
        top = m.name.split("/", 1)[0]
        if top in PARTS and backups._plain_relative(m.name) and (m.isfile() or m.isdir()):
            out.append(m)
    return out


def export_zip(wid):
    """(path of a temp .zip or .mcworld, download name). Java: the world's folders; Bedrock: an
    .mcworld (the world folder's contents), which Minecraft opens with a double-click."""
    meta = get(wid)
    bedrock = meta["edition"] == "bedrock"
    fd, tmp = tempfile.mkstemp(prefix="redstonepanel-world-", suffix=".zip")
    os.close(fd)
    try:
        with tarfile.open(archive_path(wid), "r:gz") as tar, \
                zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
            for m in _members(tar):
                name = m.name
                if bedrock:
                    if not name.startswith("world/"):
                        continue
                    name = name[len("world/"):]
                if not m.isfile():
                    continue
                when = time.localtime(max(m.mtime, 315532800))[:6]
                info = zipfile.ZipInfo(name, when)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                with tar.extractfile(m) as src, z.open(info, "w", force_zip64=True) as out:
                    shutil.copyfileobj(src, out, 1 << 20)
    except Exception:
        os.remove(tmp)
        raise
    return tmp, safe_filename(meta["name"], ".mcworld" if bedrock else ".zip")


# ---------------------------------------------------------------------------
# Use a world: load into a server (Switch world), or a new server from it
# ---------------------------------------------------------------------------
def _windows_check(wid, target):
    if not paths.WINDOWS:
        return
    with tarfile.open(archive_path(wid), "r:gz") as tar:
        found = winnames.problems(m.name for m in _members(tar))
    if found:
        raise LibraryError(f"This world can't go into {target} here. " + winnames.describe(found, "Windows"))


def _has_chat_pack(world_dir):
    try:
        with system.game_files(), open(os.path.join(world_dir, "world_behavior_packs.json")) as f:
            return any(isinstance(p, dict) and p.get("pack_id") == manager.CHAT_PACK_UUID for p in json.load(f))
    except (OSError, ValueError, TypeError):
        return False


def place(wid, d, edition, level, loader=None):
    """Unpacks the library world into server folder d as its world `level`. The folders it
    replaces are removed (the caller backed them up). Java worlds from Paper or Purpur keep the
    Nether and End in folders of their own; going into a vanilla or modded server they're
    moved back inside the level folder, where those servers look for them."""
    from core import javaservers
    staging = manager.game_temp_dir(d, ".redstonepanel-world-")
    try:
        new = os.path.join(staging, "new")
        with tarfile.open(archive_path(wid), "r:gz") as tar:
            members = _members(tar)
            with system.game_files():
                tar.extractall(new, members=members, filter="data")
        with system.game_files():
            if not os.path.isdir(os.path.join(new, "world")):
                raise LibraryError("This library world has no world folder in it.")
            old = os.path.join(staging, "old")
            os.makedirs(old)
            if edition == "java":
                if loader not in javaservers.PLUGIN_LOADERS:
                    for part, dim in (("world_nether", "DIM-1"), ("world_the_end", "DIM1")):
                        src = os.path.join(new, part, dim)
                        dst = os.path.join(new, "world", dim)
                        if os.path.isdir(src) and not os.path.exists(dst):
                            os.rename(src, dst)
                        if os.path.isdir(os.path.join(new, part)):
                            shutil.rmtree(os.path.join(new, part), ignore_errors=True)
                    # Paper 26.x keeps the world's own data files in the overworld's folder;
                    # vanilla and modded servers read them from the level's data folder
                    from core.convert import PAPER_LEVEL_FILES
                    paper_data = os.path.join(new, "world", "dimensions", "minecraft", "overworld",
                                              "data", "minecraft")
                    for name in PAPER_LEVEL_FILES:
                        src = os.path.join(paper_data, name)
                        dst = os.path.join(new, "world", "data", "minecraft", name)
                        if os.path.isfile(src) and not os.path.lexists(dst):
                            os.makedirs(os.path.dirname(dst), exist_ok=True)
                            os.rename(src, dst)
                targets = {part: os.path.join(d, level + suffix) for part, suffix in JAVA_SUFFIX.items()}
            else:
                os.makedirs(os.path.join(d, "worlds"), exist_ok=True)
                targets = {"world": os.path.join(d, "worlds", level)}
            # every folder of the old world goes, also ones the new world doesn't have: Paper would
            # otherwise pair the new overworld with the old Nether
            for part, target in targets.items():
                if os.path.lexists(target):
                    os.rename(target, os.path.join(old, part))
            for part, target in targets.items():
                if os.path.isdir(os.path.join(new, part)):
                    os.rename(os.path.join(new, part), target)
    finally:
        manager.remove_game_tree(staging)


def _target_level(d, edition):
    props = manager.read_properties(d)
    level = props.get("level-name") or ("world" if edition == "java" else "Bedrock level")
    if not _plain(level):
        raise LibraryError(f"level-name ('{level}') isn't a folder name in the server folder; fix it in "
                           f"server.properties first.")
    return level, props


def load_into(wid, server, actor="panel", save_current=True, current_name=None):
    """Puts the library world into the server in place of its world: a backup of the server
    first, then (save_current) its world into the library, then the swap. A running server is
    stopped for the swap and started again. Returns {pre_backup, saved, world}."""
    meta = get(wid)
    manager._check_server(server)
    d = manager.get_server_dir(server)
    edition = backups._edition(server, d)
    if meta["edition"] != edition:
        raise LibraryError(f"'{meta['name']}' is a {meta['edition'].capitalize()} world and {server} is a "
                           f"{edition.capitalize()} server. Java and Bedrock worlds can't be swapped.", 409)
    _check_version(meta, server_version(server, d, edition), server)
    _windows_check(wid, server)
    level, props = _target_level(d, edition)
    _room_for(meta.get("unpacked") or meta.get("size", 0) * 3, d)
    loader = None
    if edition == "java":
        from core import javaservers
        loader = (javaservers.read_info(d) or {}).get("loader")
    chat_pack = edition == "bedrock" and _has_chat_pack(os.path.join(d, "worlds", level))

    was_running = backups._is_active(server)
    manager.write_log(f"[WORLDS] {actor}: putting the library world '{meta['name']}' into {server}"
                      f"{' (stopping it for the swap)' if was_running else ''}.")
    if was_running:
        services.stop(server)
    try:
        pre = backups.run_backup(server, "pre-restore")
        saved = None
        if save_current:
            try:
                server_world(server, d, edition)
                has_world = True
            except LibraryError:
                has_world = False                 # never started: nothing to keep
            if has_world:
                saved = save_from_server(server, name=current_name or f"{server} before {meta['name']}",
                                         note=f"The world {server} had before '{meta['name']}' went in.",
                                         actor=actor, origin="switch")
        place(wid, d, edition, level, loader)
        if props.get("level-name") != level:
            manager.write_properties(d, {"level-name": level})
        if chat_pack:
            try:
                manager.install_bedrock_chat_pack(server)
            except OSError as e:
                manager.write_log(f"[WARNING] {server}: the chat relay pack wasn't added to the new world: {e}")
        system.give_to_game_account(d)
        manager.write_log(f"[WORLDS] {server} now has the world '{meta['name']}'. The world it replaced is in the "
                          f"backup {pre['file']}" + (f" and in the library as '{saved['name']}'." if saved else "."))
        return {"pre_backup": pre["file"], "saved": saved, "world": level, "name": meta["name"]}
    finally:
        if was_running:
            services.start(server)


def deploy_prepare(wid, edition, level=None):
    """For New server > Advanced options > World: a prepare(mc_dir) for manager.deploy_server
    that puts the world in before the first start. Checks what it can before anything is
    downloaded. level: the world folder name the template or Advanced options will set (they
    are applied after prepare), so the world is put where the server will look for it."""
    if level is not None and not _plain(str(level)):
        raise LibraryError("Bad world folder name.")
    meta = get(wid)
    if meta["edition"] != edition:
        raise LibraryError(f"'{meta['name']}' is a {meta['edition'].capitalize()} world; pick a "
                           f"{meta['edition'].capitalize()} server for it.", 409)

    def prepare(mc_dir):
        from core import javaservers
        loader, version = None, None
        if edition == "java":
            info = javaservers.read_info(mc_dir) or {}
            loader, version = info.get("loader"), info.get("minecraft")
        else:
            try:
                from core import updates
                version = updates.bedrock_installed(mc_dir)
            except Exception:
                version = None
        _check_version(meta, version, "the new server")
        where, props = _target_level(mc_dir, edition)
        where = level or where
        place(wid, mc_dir, edition, where, loader)
        if props.get("level-name") != where:
            manager.write_properties(mc_dir, {"level-name": where})
        manager.write_log(f"[WORLDS] The new server starts with the library world '{meta['name']}'.")
    return prepare


# ---------------------------------------------------------------------------
# Taking a world in from elsewhere: another cluster member, or backup storage
# ---------------------------------------------------------------------------
def read_archive_meta(path):
    """The description an archive carries in its first member, cleaned. None if it has none."""
    try:
        with tarfile.open(path, "r:gz") as tar:
            m = tar.next()
            if m is None or m.name != MANIFEST or not m.isfile() or m.size > 65536:
                return None
            return _clean_meta(json.loads(tar.extractfile(m).read().decode("utf-8", "replace")))
    except (OSError, ValueError, tarfile.TarError, EOFError):
        return None


def _adopt(wid, path, origin, actor, name=None, note=None, where=None):
    """A received archive at its final path: its description from inside it."""
    meta = read_archive_meta(path)
    if not meta:
        os.remove(path)
        raise LibraryError("That isn't a world library archive.")
    meta.update({"id": wid, "origin": origin, "by": str(actor)[:MAX_NAME], "created": int(time.time()),
                 "size": os.path.getsize(path), "sha256": sha256_file(path)})
    if name:
        meta["name"] = clean_name(name)
    if note is not None:
        meta["note"] = clean_note(note)
    if where:
        meta["source_panel"] = str(where)[:MAX_NAME]
    meta.pop("storage", None)
    _write_meta(meta)
    return meta


def begin_receive(wid, size, sha256):
    """A library world copied here from another cluster member (the master streams it): a
    receiver that checks its length and SHA-256 before it's kept, or None when the same world
    is already here (it stays as it is)."""
    from core import backup_copies
    _check_id(wid)
    _ensure_root()
    if os.path.exists(archive_path(wid)) and _read_meta(wid):
        return None
    try:
        return backup_copies.Receiver(archive_path(wid), size, sha256)
    except backup_copies.CopyError as e:
        raise LibraryError(str(e), e.status)


def finish_receive(wid, receiver, name=None, note=None, from_panel=None, actor="cluster master"):
    from core import backup_copies
    if receiver is None:
        return dict(get(wid), existed=True)
    try:
        receiver.close()
    except backup_copies.CopyError as e:
        raise LibraryError(str(e), e.status)
    final = archive_path(wid)
    os.chmod(final, 0o600)
    meta = _adopt(wid, final, "copy", actor, name=name, note=note, where=from_panel)
    manager.write_log(f"[WORLDS] Received the library world '{meta['name']}'"
                      + (f" from {from_panel}" if from_panel else "") + f" ({meta['size'] / 1048576:.1f} MB).")
    return meta


def receive(wid, size, sha256, chunks, name=None, note=None, from_panel=None, actor="cluster master"):
    """begin_receive, every chunk, finish_receive (the master's own end)."""
    receiver = begin_receive(wid, size, sha256)
    if receiver is not None:
        try:
            for chunk in chunks:
                if chunk:
                    receiver.write(chunk)
        except BaseException:
            receiver.abort()
            raise
    else:
        for _ in chunks:
            pass
    return finish_receive(wid, receiver, name, note, from_panel, actor)


# --- backup storage (1.16.11): <panel id>/world-library/<id>.tar.gz plus its .sha256
def to_storage(wid, tid, actor="panel"):
    from core import backup_targets as bt
    meta = get(wid)
    try:
        t = bt.get_target(tid)
        bt.client(t).upload(archive_path(wid), bt.panel_id(), STORAGE_FOLDER, f"{wid}.tar.gz",
                            meta.get("sha256") or sha256_file(archive_path(wid)), meta["size"])
    except bt.TargetError as e:
        raise LibraryError(str(e), getattr(e, "status", 400))
    with _lock:
        meta = get(wid)
        meta.setdefault("storage", {})[tid] = int(time.time())
        _write_meta(meta)
    manager.write_log(f"[WORLDS] {actor}: copied the library world '{meta['name']}' to the backup storage "
                      f"'{t['name']}'.")
    return meta


def storage_list(tid):
    """Library worlds on a backup storage, from every panel that shares it."""
    from core import backup_targets as bt
    try:
        t = bt.get_target(tid)
        found = bt.client(t).list()
    except bt.TargetError as e:
        raise LibraryError(str(e), getattr(e, "status", 400))
    here = {w["id"] for w in list_worlds()}
    out = []
    for panel, folder, filename, size in found:
        m = FILE_RE.fullmatch(filename)
        if folder != STORAGE_FOLDER or not m or not bt.PANEL_ID_RE.fullmatch(panel):
            continue
        out.append({"panel": panel, "file": filename, "id": m.group(1), "size": size, "here": m.group(1) in here})
    return {"panel_id": bt.panel_id(), "worlds": out, "target": t["name"]}


def from_storage(tid, panel, filename, actor="panel"):
    """Brings a library world back from backup storage (checked against its SHA-256)."""
    from core import backup_targets as bt
    m = FILE_RE.fullmatch(filename or "")
    if not m or not bt.PANEL_ID_RE.fullmatch(panel or ""):
        raise LibraryError("No such world on the storage.", 404)
    wid = m.group(1)
    if _read_meta(wid) and os.path.isfile(archive_path(wid)):
        return dict(get(wid), existed=True)
    _ensure_root()
    final = archive_path(wid)
    partial = final + ".partial"
    try:
        t = bt.get_target(tid)
        bt._download_checked(t, panel, STORAGE_FOLDER, filename, partial)
        os.chmod(partial, 0o600)
        os.replace(partial, final)
    except bt.TargetError as e:
        raise LibraryError(str(e), getattr(e, "status", 400))
    finally:
        if os.path.exists(partial):
            os.remove(partial)
    meta = _adopt(wid, final, "storage", actor)
    manager.write_log(f"[WORLDS] {actor}: brought the library world '{meta['name']}' back from the backup storage "
                      f"'{t['name']}'.")
    return meta




# ---------------------------------------------------------------------------
# Clusters: the master lists every member's library and copies worlds between them over the
# same streamed, checked transfer backup copies use. There is no shared library (like accounts):
# each member keeps its own, and a copy keeps the world's id, so copying twice changes nothing.
# ---------------------------------------------------------------------------
OLD_NODE = "Not allowed for the cluster master."


def _q(text):
    from urllib.parse import quote
    return quote(str(text), safe="")


class Local:
    id = "local"

    def __init__(self):
        self.name = panel_settings.display_name()

    def get(self, wid):
        return get(wid)

    def chunks(self, wid):
        return read_chunks(archive_path(wid))

    def receive(self, meta, chunks, from_panel, actor):
        return receive(meta["id"], meta["size"], meta["sha256"], chunks, name=meta.get("name"),
                       note=meta.get("note"), from_panel=from_panel, actor=actor)


class Remote:
    def __init__(self, node, actor):
        self.node, self.id, self.name, self.actor = node, node["id"], node["name"], actor

    def _too_old(self, e):
        from core import cluster_client
        if isinstance(e, cluster_client.NodeError) and getattr(e, "status", None) == 403 \
                and str(e) in (OLD_NODE, "Refused: this node may need a newer RedstonePanel."):
            return LibraryError(f"{self.name} runs a RedstonePanel without the world library. Update it to 1.31 "
                                f"or later first.", 409)
        return LibraryError(f"{self.name}: {e}", 502)

    def get(self, wid):
        from core import cluster_client
        try:
            return cluster_client.call_node(self.node, "GET", f"/api/library/{_q(wid)}", actor=self.actor,
                                            role="admin", timeout=30)
        except cluster_client.NodeError as e:
            if getattr(e, "status", None) == 404:
                raise LibraryError("No such world in the library.", 404)
            raise self._too_old(e)

    def chunks(self, wid):
        from core import cluster_client
        try:
            res = cluster_client.open_proxy(self.node, "GET", f"/api/library/{_q(wid)}/file", actor=self.actor,
                                            role="admin")
        except cluster_client.NodeError as e:
            raise self._too_old(e)
        if res.status != 200:
            try:
                cluster_client._answer(res.status, res.read_all())
            except cluster_client.NodeError as e:
                raise self._too_old(e)
            raise LibraryError(f"{self.name}: HTTP {res.status}", 502)
        return res.chunks()

    def receive(self, meta, chunks, from_panel, actor):
        from core import cluster_client
        query = "&".join(f"{k}={_q(v)}" for k, v in (("size", meta["size"]), ("sha256", meta["sha256"]),
                                                       ("name", meta.get("name", "")), ("note", meta.get("note", "")),
                                                       ("from_panel", from_panel)))
        try:
            return cluster_client.upload(self.node, f"/api/cluster/world-library/in/{_q(meta['id'])}?{query}", chunks,
                                         meta["size"], actor=actor, role="admin")
        except cluster_client.NodeError as e:
            raise self._too_old(e)


def member(member_id, actor="panel"):
    """The Local or Remote end of a cluster member ('local' is this panel)."""
    if member_id in (None, "", "local"):
        return Local()
    from core import cluster
    if cluster.role() != "master":
        raise LibraryError("Only a cluster's master copies worlds between members.", 409)
    node = cluster.find_node(member_id)
    if not node:
        raise LibraryError("No such cluster member.", 404)
    return Remote(node, actor)


def members():
    """Where a world can be copied: this panel, then (on a master) every node."""
    out = [{"id": "local", "name": panel_settings.display_name()}]
    from core import cluster
    if cluster.role() == "master":
        out += [{"id": n["id"], "name": n["name"], "os": n.get("os")} for n in cluster.load_nodes()]
    return out


def copy_between(from_member, wid, to_member, actor="panel"):
    """Copies a library world from one cluster member's library to another's."""
    _check_id(wid)
    if (from_member or "local") == (to_member or "local"):
        raise LibraryError("Pick another member to copy the world to.")
    src, dst = member(from_member, actor), member(to_member, actor)
    meta = src.get(wid)
    if not meta.get("sha256") or not isinstance(meta.get("size"), int):
        raise LibraryError(f"'{meta.get('name', wid)}' has no checksum yet, so it can't be copied.", 409)
    # Names Windows can't hold are checked when the world goes into a server there, as backups are
    out =dst.receive(meta, src.chunks(wid), src.name, actor)
    manager.write_log(f"[WORLDS] {actor}: copied the library world '{meta.get('name')}' from {src.name} to "
                      f"{dst.name}" + (" (it was already there)." if out.get("existed") else "."))
    return {"id": wid, "to": dst.id, "to_name": dst.name, "existed": bool(out.get("existed"))}
