"""Generating the land you look at on the world map (1.30).

Minecraft only makes the world where players have been, so a new world's map is a small patch.
While a panel user with the server's Settings permission looks at a BlueMap map in the panel,
the map page (core/mapsite.py, MAP_FRAME) tells the join site what it shows, and the server
makes that land: one square at a time, nearest first, with a pause between squares.

- Java: `forceload add` then `forceload remove` (64 x 64 blocks: the server makes forceloaded
  chunks at once, on its main thread, so small squares keep it from stalling; 256 chunks at once
  took a Paper server over 10 s), through RCON, or the console on Windows. Bedrock: `tickingarea add` then `remove`
  (160 x 160 blocks: its limit of 100 chunks), through the console. Nothing stays loaded.
- Only while the server runs: a stopped server stops it, and looking never starts a server.
- One view makes at most the land within the limit around its middle (Map settings: off, 500,
  1,000 or 2,000 blocks, default 1,000): the zoom-out limit. Panning past the made land makes
  the new land, anywhere in the world. Join page visitors never trigger it.
- Only the latest view counts: a new view replaces what was still queued.
- Squares already made are remembered (DATA_DIR/map-gen/NAME.json) and never asked for twice.
- A map the panel draws (vanilla, Bedrock) is drawn again while the land is made, one drawing
  after another, and once more when a run ends; BlueMap in the server draws new land on its own.
- The map opens zoomed in on the land made around its middle (start_view), so it fills the view.
"""
import json
import math
import os
import re
import threading
import time

from core import manager, worldmap
from core.platform import console, services

STATE_DIR = os.path.join(manager.DATA_DIR, "map-gen")
LIMITS = worldmap.EXPLORE_LIMITS
DEFAULT_LIMIT = 1000
SQUARE = {"java": 64, "bedrock": 160}
WAIT = {"java": 0.3, "bedrock": 12.0}          # seconds a square stays loaded after its add (Java's
                                               # forceload makes the chunks before it answers)
PAUSE = 0.3                                    # the shortest pause between squares; the pause
                                               # grows with how long the last square took (pace)
REDRAW_EVERY = 4                               # new squares that start a redraw of a map the panel
                                               # draws, as soon as the last drawing is done, so the
                                               # map fills in while you pan
DRAW_GAP = {"java": 20, "bedrock": 120}        # seconds at least between two of those drawings
                                               # (Bedrock's is converted whole each time first)
DRAW_WAIT = 900                                # seconds the last land waits for a drawing to finish
COMMAND_TIMEOUT = 60
MAX_QUEUE = 4000
DIMENSIONS = ("overworld", "nether", "end")
_JAVA_DIM = {"overworld": "minecraft:overworld", "nether": "minecraft:the_nether", "end": "minecraft:the_end"}
_BEDROCK_DIM = {"overworld": "overworld", "nether": "nether", "end": "the_end"}

_lock = threading.RLock()
_last_draw = {}                                # server -> when the land last started a drawing
_jobs = {}                                     # server -> {"queue": [...], "thread", "state", "error", "made"}


class GenError(ValueError):
    pass


# ---------------------------------------------------------------------------
# What a view needs
# ---------------------------------------------------------------------------
def dimension_of(map_id):
    """The dimension a BlueMap map id draws: the panel's drawings are named after it, and BlueMap
    in a server names its maps after the world folder (world, world_nether, world_the_end)."""
    m = str(map_id or "").lower()
    if "nether" in m:
        return "nether"
    if m.endswith("end") or "the_end" in m:
        return "end"
    return "overworld"


WORLD_EDGE = 29_999_984                        # where Minecraft's world ends


def squares_for(x, z, radius, limit, size):
    """The squares (sx, sz: the square's index) covering the view, at most `limit` blocks around
    its middle (the zoom-out limit), nearest to the middle first."""
    if limit <= 0:
        return []
    radius = max(0.0, min(float(radius), float(limit)))
    x0, x1 = max(x - radius, -WORLD_EDGE), min(x + radius, WORLD_EDGE)
    z0, z1 = max(z - radius, -WORLD_EDGE), min(z + radius, WORLD_EDGE)
    if x0 > x1 or z0 > z1:
        return []
    out = []
    for sx in range(math.floor(x0 / size), math.floor(x1 / size) + 1):
        for sz in range(math.floor(z0 / size), math.floor(z1 / size) + 1):
            cx, cz = (sx + 0.5) * size, (sz + 0.5) * size
            out.append(((cx - x) ** 2 + (cz - z) ** 2, sx, sz))
    out.sort()
    return [(sx, sz) for _, sx, sz in out]


def commands(edition, dim, sx, sz, size):
    """(add, remove) console commands for one square."""
    x1, z1 = sx * size, sz * size
    x2, z2 = x1 + size - 1, z1 + size - 1
    if edition == "java":
        pre = "" if dim == "overworld" else f"execute in {_JAVA_DIM[dim]} run "
        return (f"{pre}forceload add {x1} {z1} {x2} {z2}", f"{pre}forceload remove {x1} {z1} {x2} {z2}")
    pre = "" if dim == "overworld" else f"execute in {_BEDROCK_DIM[dim]} run "
    return (f"{pre}tickingarea add {x1} 0 {z1} {x2} 0 {z2} rp_map", f"{pre}tickingarea remove rp_map")


# ---------------------------------------------------------------------------
# Memory of squares made
# ---------------------------------------------------------------------------
def _state_path(server):
    return os.path.join(STATE_DIR, f"{server}.json")


def _read(server):
    try:
        with open(_state_path(server), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _load(server):
    try:
        return {k: set(v) for k, v in _read(server).get("made", {}).items() if k in DIMENSIONS}
    except (AttributeError, TypeError):
        return {}


def _save(server, made, loaded=None):
    """Squares made, and the remove command of a square still loaded (sent before its add, so a
    square never stays loaded if the panel stops between the two)."""
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = _state_path(server) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"made": {k: sorted(v) for k, v in made.items()}, "loaded": loaded,
                   "ids": _read(server).get("ids") or {}}, f)
    os.replace(tmp, _state_path(server))


def _remember_id(server, dim, map_id):
    """The BlueMap map id of a dimension, for the address the map opens at (start_view)."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", str(map_id or "")):
        return
    d = _read(server)
    ids = d.get("ids") if isinstance(d.get("ids"), dict) else {}
    if ids.get(dim) == map_id:
        return
    ids[dim] = map_id
    d["ids"] = ids
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = _state_path(server) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(tmp, _state_path(server))


def start_view(server, dim="overworld"):
    """The BlueMap address (#map:x:y:z:distance:...) the map opens at, flat: zoomed in on the largest
    block of made land around the middle of what's made (or 0,0), so the land fills the view.
    None when too little is made, or the map id isn't known yet."""
    d = _read(server)
    map_id = (d.get("ids") or {}).get(dim) if isinstance(d.get("ids"), dict) else None
    if not map_id or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", str(map_id)):
        return None
    try:
        size = SQUARE[_edition(server)]
        made = _load(server).get(dim) or set()
        pts = [tuple(int(v) for v in sq.split(",")) for sq in made]
    except (ValueError, KeyError, TypeError):
        return None
    if len(pts) < 9:
        return None
    xs, zs = sorted(p[0] for p in pts), sorted(p[1] for p in pts)
    best = None
    for cx, cz in ((xs[len(xs) // 2], zs[len(zs) // 2]), (0, 0), (-1, -1)):
        k = 0
        while k < 64 and all(f"{cx + i},{cz + j}" in made for i in range(-k - 1, k + 2)
                             for j in range(-k - 1, k + 2) if max(abs(i), abs(j)) == k + 1):
            k += 1
        if (f"{cx},{cz}" in made) and (best is None or k > best[2]):
            best = (cx, cz, k)
    if not best or best[2] < 1:
        return None
    cx, cz, k = best
    x, z = (cx + 0.5) * size, (cz + 0.5) * size
    # BlueMap shows about half the distance above and below the middle, and more across (about
    # 1.2 times the distance each side in a 16:10 view): open a bit closer than the made land, so
    # it fills the view to its sides too, even in a wide one. Flat (top-down).
    distance = round((k + 0.5) * size * 0.75)
    return f"#{map_id}:{x:g}:64:{z:g}:{distance:g}:0:0:0:1:flat"


def _unload_left(server, send, made):
    """Removes a square a stopped run left loaded. True when nothing is left."""
    left = _read(server).get("loaded")
    if not left:
        return True
    try:
        send(left)
    except Exception:
        return False
    _save(server, made, None)
    return True


def forget(server):
    with _lock:
        job = _jobs.get(server)
        if job:
            job["queue"] = []
    try:
        os.remove(_state_path(server))
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Typing into the server
# ---------------------------------------------------------------------------
def _edition(server):
    return "java" if manager._is_java(server) else "bedrock"


def _sender(server, edition):
    """A function that types one command into the server, or a GenError saying why it can't."""
    if edition == "java":
        from core import backups
        call = backups._java_rcon(manager.get_server_dir(server))
        if call:
            return lambda cmd: call(cmd, timeout=COMMAND_TIMEOUT)
        from core.platform import paths
        if paths.WINDOWS:
            return lambda cmd: _console(server, cmd)
        raise GenError("Making land needs the server's RCON, which is off. Send any command from "
                       "Live Chat once: the panel turns RCON on and restarts the server.")
    return lambda cmd: _console(server, cmd)


def _console(server, cmd):
    r = console.send(server, cmd)
    if r is None or r.returncode != 0:
        raise GenError("The server's console isn't answering.")


def _running(server):
    try:
        return services.state(server) == "active"
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Asking and working
# ---------------------------------------------------------------------------
def limit_of(server):
    v = worldmap.settings(server).get("explore", DEFAULT_LIMIT)
    return v if v in LIMITS else DEFAULT_LIMIT


VISITOR_LAND = 500                             # blocks around a join page visitor's view


def request(server, map_id, x, z, radius, actor="?", visitor=False):
    """A view of the map: makes the land it shows that isn't made yet. Returns status().
    visitor: a join page visitor's view (the page lets them), at most VISITOR_LAND around it, and
    never more than the panel's own limit (off there is off here)."""
    manager._check_server(server)
    limit = limit_of(server)
    if visitor:
        limit = min(limit, VISITOR_LAND)
    if not limit:
        return status(server)
    if not _running(server):
        return dict(status(server), note="The server is stopped, so no land is made.")
    try:
        x, z, radius = float(x), float(z), float(radius)
    except (TypeError, ValueError):
        raise GenError("That view isn't valid.")
    if not all(math.isfinite(v) for v in (x, z, radius)):
        raise GenError("That view isn't valid.")
    edition = _edition(server)
    dim = dimension_of(map_id)
    size = SQUARE[edition]
    try:
        _remember_id(server, dim, map_id)
    except OSError:
        pass
    with _lock:
        job = _jobs.setdefault(server, {"queue": [], "thread": None, "state": "idle", "error": None,
                                        "made": None, "count": 0, "actor": actor, "drawn": False})
        if job["made"] is None:
            job["made"] = _load(server)
        made = job["made"].get(dim, set())
        want = [(dim, sx, sz) for sx, sz in squares_for(x, z, radius, limit, size)
                if f"{sx},{sz}" not in made][:MAX_QUEUE]
        job["queue"] = want
        job["actor"] = actor
        if want and not (job["thread"] and job["thread"].is_alive()):
            job["error"] = None
            job["thread"] = threading.Thread(target=_work, args=(server,), daemon=True,
                                             name=f"map-land-{server}")
            job["thread"].start()
    return dict(status(server), capped=radius > limit)


def status(server):
    with _lock:
        job = _jobs.get(server) or {}
        working = bool(job.get("thread") and job["thread"].is_alive())
        out = {"limit": limit_of(server), "working": working, "queued": len(job.get("queue") or []),
               "made": job.get("count", 0), "error": job.get("error"), "drawing": False, "drawn_at": None,
               "start": start_view(server)}
    # A map the panel draws shows new land only after it's drawn again: the map frame reloads
    # the map when drawn_at changes (core/mapsite.py FRAME_JS)
    try:
        cur = worldmap.current(server)
        if cur and cur.get("drawn"):
            from core import mapdraw
            st = mapdraw.status(server)
            out["drawing"] = st.get("state") == "drawing"
            out["drawn_at"] = st.get("finished")
    except Exception:
        pass
    return out


def pace(took):
    """The pause after a square that took `took` seconds to make: as long again, so the server
    spends at most about half its time making land. A quiet server goes fast; a busy one (players
    online, a slow disk) slows the land down instead of the game."""
    return max(PAUSE, min(float(took), 30.0))


def set_limit(server, value, actor="?"):
    """The zoom-out limit, chosen on the map itself."""
    worldmap.update(server, {"explore": value}, actor=actor)
    return status(server)


def _work(server, sleep=time.sleep):
    edition = _edition(server)
    size = SQUARE[edition]
    try:
        send = _sender(server, edition)
    except GenError as e:
        with _lock:
            _jobs[server]["error"] = str(e)
            _jobs[server]["queue"] = []
        return
    made_any = False
    undrawn = count = 0
    with _lock:
        made = _jobs[server]["made"]
    if not _unload_left(server, send, made):
        with _lock:
            _jobs[server]["error"] = "The server isn't answering commands right now."
            _jobs[server]["queue"] = []
        return
    manager.write_log(f"[MAP] Making the land shown on {server}'s map.")
    while True:
        with _lock:
            job = _jobs[server]
            if not job["queue"]:
                break
            dim, sx, sz = job["queue"].pop(0)
        if not _running(server):
            with _lock:
                job["queue"] = []
            break
        add, remove = commands(edition, dim, sx, sz, size)
        error = None
        with _lock:
            _save(server, job["made"], remove)
        started = time.monotonic()
        try:
            send(add)
            took = time.monotonic() - started
            sleep(WAIT[edition])
        except Exception as e:
            error = e
        try:
            send(remove)
            with _lock:
                _save(server, job["made"], None)
        except Exception as e:
            error = error or e
        if error:
            with _lock:
                job["error"] = (str(error) if isinstance(error, GenError)
                                else f"The server didn't take the command: {error}")
                job["queue"] = []
            break
        with _lock:
            job["made"].setdefault(dim, set()).add(f"{sx},{sz}")
            job["count"] += 1
            _save(server, job["made"])
            count = job["count"]
        made_any = True
        undrawn += 1
        if undrawn >= REDRAW_EVERY and _redraw(server):
            undrawn = 0
        sleep(pace(took))
    if made_any:
        manager.write_log(f"[MAP] {server}: new land made for the map ({count} squares so far).")
        # The last land: drawn once the drawing that's running (if any) is done
        waited = 0
        while undrawn and not _redraw(server) and _drawn_map(server) and waited < DRAW_WAIT:
            sleep(5)
            waited += 5


def _drawn_map(server):
    try:
        cur = worldmap.current(server)
        return bool(cur and cur.get("drawn"))
    except Exception:
        return False


def _redraw(server):
    """The panel's own drawing doesn't see new land until it draws again. True when a drawing
    started (BlueMap only draws the parts of the world that changed)."""
    try:
        if _drawn_map(server):
            from core import mapdraw
            gap = DRAW_GAP.get(_edition(server), 20)
            if time.monotonic() - _last_draw.get(server, -gap) < gap:
                return False
            if mapdraw.status(server).get("state") != "drawing":
                mapdraw.start(server, actor="map")
                _last_draw[server] = time.monotonic()
                return True
    except Exception as e:
        manager.write_log(f"[MAP] {server}: couldn't start drawing the new land: {e}")
    return False


# ---------------------------------------------------------------------------
# The view a BlueMap page shows, from its address (#map:x:y:z:distance:...)
# ---------------------------------------------------------------------------
HASH_RE = re.compile(r"^#?([A-Za-z0-9_.-]{1,64}):(-?[0-9.]+):(-?[0-9.]+):(-?[0-9.]+):([0-9.]+)")


def parse_bluemap_hash(text):
    """(map id, x, z, distance) from a BlueMap address, or None."""
    m = HASH_RE.match(str(text or ""))
    if not m:
        return None
    try:
        return m.group(1), float(m.group(2)), float(m.group(4)), float(m.group(5))
    except ValueError:
        return None
