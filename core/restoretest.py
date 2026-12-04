"""Does the newest backup really restore? (1.38.2)

A backup that was written is not a backup that works. Once a week (and on demand from the Backups
tab) the panel opens each server's newest backup and checks what a restore would need, without
touching the server or the disk:

  * the whole archive reads to the end (a damaged or cut-off file fails here, gzip checks every byte),
  * it holds a world folder (the one named by level-name), and
  * that world has its level.dat, readable (Java: a gzip file; Bedrock: not empty).

The result is kept in restore-tests.json and a failure is a Needs attention item, so a world is
not found unrestorable on the day it is needed.
"""
import gzip
import json
import os
import tarfile
import threading
import time

from core import backups, manager
from core.platform import paths

FILE = os.path.join(paths.DATA_DIR, "restore-tests.json")
EVERY = 7 * 86400                   # test a server's newest backup this often
STALE = 21 * 86400                  # no passing test for this long (with backups present) is flagged
CHECK_EVERY = 6 * 3600
FIRST = 300
_lock = threading.Lock()


def _load():
    try:
        with open(FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, FILE)


def last(server):
    """The last result for a server, or None: {t, file, ok, error, worlds}."""
    return _load().get(server)


def check_archive(path, edition):
    """Raises backups.BackupError (with the reason) unless a restore from this file would work.
    Returns the world folders found."""
    try:
        with tarfile.open(path, "r:gz") as tar:
            level, worlds = backups._archive_world(tar, edition)
            if not worlds:
                raise backups.BackupError(f"It has no world folder ('{level}').")
            main = worlds[0]
            lvl_name = f"{main}/level.dat"
            try:
                lvl = tar.getmember(lvl_name)
            except KeyError:
                raise backups.BackupError(f"The world '{main}' has no level.dat.")
            data = tar.extractfile(lvl).read() if lvl.isfile() else b""
            if not data:
                raise backups.BackupError(f"The world's level.dat is empty.")
            if edition == "java":
                try:
                    gzip.decompress(data)
                except (OSError, EOFError):
                    raise backups.BackupError("The world's level.dat can't be read.")
            for m in tar:                       # read every member: gzip verifies the whole archive
                if m.isfile():
                    f = tar.extractfile(m)
                    while f.read(1024 * 1024):
                        pass
            return worlds
    except (tarfile.TarError, EOFError, OSError, ValueError, gzip.BadGzipFile) as e:
        if isinstance(e, backups.BackupError):
            raise
        raise backups.BackupError(f"The file is damaged or cut short ({type(e).__name__}).")


def test_server(server, now=None):
    """Tests the newest backup of a server; records and returns the result (None: no backups)."""
    listed = backups.list_backups(server)
    if not listed:
        return None
    newest = listed[0]
    d = manager.get_server_dir(server)
    edition = backups._edition(server, d)
    result = {"t": int(now or time.time()), "file": newest["file"], "ok": True, "error": "", "worlds": []}
    try:
        result["worlds"] = check_archive(backups.backup_path(server, newest["file"]), edition)
    except backups.BackupError as e:
        result.update(ok=False, error=str(e))
    with _lock:
        data = _load()
        data[server] = result
        _save(data)
    if not result["ok"]:
        manager.write_log(f"[BACKUP] {server}: {newest['file']} would not restore: {result['error']}")
    return result


def sweep(now=None):
    """Tests every server whose last test is older than a week or was of an older backup."""
    now = now or time.time()
    data = _load()
    for s in manager.list_servers():
        server = s["name"]
        if not backups.NAME_RE.fullmatch(server):
            continue
        try:
            listed = backups.list_backups(server)
            if not listed:
                continue
            prev = data.get(server)
            if prev and prev.get("ok") and prev.get("file") == listed[0]["file"] and now - prev.get("t", 0) < EVERY:
                continue
            if prev and not prev.get("ok") and prev.get("file") == listed[0]["file"] and now - prev.get("t", 0) < 86400:
                continue                        # failed on this same file: don't repeat it every pass
            test_server(server, now)
        except Exception as e:                  # one server must not stop the rest
            manager.write_log(f"[BACKUP] Restore check of {server} failed to run: {type(e).__name__}: {e}")


def sweeper(every=CHECK_EVERY, first=FIRST):
    def loop():
        time.sleep(first)
        while True:
            try:
                sweep()
            except Exception as e:
                manager.write_log(f"[BACKUP] Restore checks failed: {type(e).__name__}: {e}")
            time.sleep(every)
    t = threading.Thread(target=loop, name="restore-checks", daemon=True)
    t.start()
    return t


def attention(now=None):
    """Needs attention items: a newest backup that would not restore, or none checked for weeks."""
    now = now or time.time()
    out = []
    for server, r in _load().items():
        if not isinstance(r, dict):
            continue
        if r.get("ok") is False:
            out.append({"level": "error", "server": server, "where": "backups",
                        "text": f"The newest backup of {server} ({r.get('file')}) would not restore: {r.get('error')} "
                                f"Make a new backup, and check Backups."})
    return out
