"""World maps on the join site (1.30): the part of core/joinsite.py's port that shows maps.

    GET /map/<member>/<server>/?t=<ticket>   the panel's Map tab: a one-minute ticket from the
                                             panel becomes this map's own cookie, then a redirect
    GET /map/<member>/<server>/<path>        the map, for whoever has that cookie
    GET /join/<link>/map/<path>              the map on a join page that shows it
    GET /map/<member>/<server>/_rp/frame     the panel's frame around the map: it reads what the
                                             map shows and asks for that land (1.30, core/mapgen.py)
    POST /map/<member>/<server>/_rp/land     that request: Settings permission, this address only

member is "local" for this panel's own servers, or a cluster node's id: on a master, a node's map
comes from the node through the cluster connection (GET /api/cluster/maps/{name}/..., which
only the master's node token reaches), so nodes stay private.

The cookie `rp_map` is signed with a purpose of its own (never a panel session), HttpOnly, and
limited to the map's own path, so each map has its own and a map page can't read it. Map pages
get a Content-Security-Policy of their own: scripts, styles, images and data only from this
address. Only GET and HEAD are answered, and POST for _rp/land.
"""
import re
import time
from urllib.parse import urlsplit, parse_qs, quote, unquote

from core import joinpage, worldmap

MAP_COOKIE = "rp_map"
PANEL_RE = re.compile(r"^/map/(local|n-[0-9a-f]{4,32})/(minecraft[A-Za-z0-9_.@-]{0,100})(/.*)?$")
JOIN_RE = re.compile(r"^/join/([A-Za-z0-9_-]{1,64})/map(/.*)?$")
RATE_MAX = 3000                # requests per address a minute: a map loads hundreds of tiles
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; "
       "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; "
       "connect-src 'self'; worker-src 'self' blob:; media-src 'self'; object-src 'none'; base-uri 'self'; "
       "form-action 'none'")
HEADERS = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
           "Cross-Origin-Resource-Policy": "same-origin", "Permissions-Policy": "geolocation=(), camera=(), microphone=()"}

_rate = {}
LAND_BODY_MAX = 2048

FRAME_HTML = b"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>World map</title><style>html,body{margin:0;height:100%;background:#111827;overflow:hidden}
#m{border:0;width:100%;height:100%}#n{position:fixed;left:8px;bottom:8px;max-width:70%;padding:6px 10px;
border-radius:6px;background:rgba(17,24,39,.85);color:#e5e7eb;font:13px system-ui,sans-serif;display:none}
#l{position:fixed;right:56px;bottom:8px;padding:4px 8px;border-radius:6px;background:rgba(17,24,39,.85);
color:#e5e7eb;font:13px system-ui,sans-serif;display:none}#l select{font:inherit;margin-left:4px}</style>
<iframe id=m title="World map" allow="fullscreen"></iframe><div id=n role=status></div>
<label id=l title="How much new land one view of the map may make">New land <select id=lim>
<option value=0>Off</option><option value=500>500 blocks</option><option value=1000>1,000 blocks</option>
<option value=2000>2,000 blocks</option></select></label>
<script src="frame.js"></script>
"""

# Opens the map zoomed in on the land made (mapgen.start_view), reads BlueMap's view from its
# address (#map:x:y:z:distance:...) while it moves, about once a second, and asks for that land;
# shows what the server is doing, and reloads a drawn map when its new drawing is done. Other map
# tools have no such address, so nothing is asked for them.
FRAME_JS = b"""(function () {
  var f = document.getElementById('m'), n = document.getElementById('n');
  var l = document.getElementById('l'), lim = document.getElementById('lim');
  var last = '', moved = 0, sent = 0, sentHash = '', stop = false, busy = false, timer = 0, drawnAt;
  var started = false, reloadDue = false, flatDone = false, look = false, lookAt = 0;
  var re = /^#?([A-Za-z0-9_.-]{1,64}):(-?[0-9.]+):(-?[0-9.]+):(-?[0-9.]+):([0-9.]+)/;
  var capped = 'Zoomed out further than the land made at once; zoom in or move to make more.';
  function show(t) { n.textContent = t || ''; n.style.display = t ? 'block' : 'none'; }
  function hash() { try { return f.contentWindow.location.hash || ''; } catch (e) { return ''; } }
  // The map opens zoomed in on the land made, so it fills the view (or where it was, on a reload)
  function begin(h) {
    if (started) return;
    started = true;
    var to = location.hash || (h && re.test(h) ? h : '');
    flatDone = !!to;
    f.src = '../' + to;
  }
  // No made land to open on yet: still open the flat (top-down) map, where BlueMap opened
  function flat(h) {
    flatDone = true;
    var p = h.split(':');
    if (p.length < 10 || p[9] === 'flat') return false;
    p[5] = p[6] = p[7] = '0'; p[8] = '1'; p[9] = 'flat';
    f.src = '../?f=1' + p.join(':');
    return true;
  }
  setTimeout(begin, 3000);
  function post(body) {
    return fetch('land', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body), credentials: 'same-origin', cache: 'no-store' })
      .then(function (r) {
        if (r.status === 403 || r.status === 404) { stop = true; show(''); begin(); return null; }
        return r.status === 200 ? r.json() : null;
      }).then(function (s) {
        if (!s) return;
        begin(s.start);
        // Looking only (a join page without the visitor switch, an account without the Settings
        // permission): no land asked for, but new drawings still show (polled every 30 s)
        if (s.land === false) {
          look = true; if (!lookAt) lookAt = Date.now();
          if (drawnAt === undefined) drawnAt = s.drawn_at;
          else if (s.drawn_at && s.drawn_at !== drawnAt) { drawnAt = s.drawn_at; reloadDue = true; }
          return;
        }
        if (s.limit !== undefined && document.activeElement !== lim) { lim.value = String(s.limit); l.style.display = 'block'; }
        busy = !!(s.working || s.drawing);
        // A map the panel draws was drawn again with the new land: reload it where it is, once
        // the view holds still (a reload while dragging would drop the drag)
        if (drawnAt === undefined) drawnAt = s.drawn_at;
        else if (s.drawn_at && s.drawn_at !== drawnAt) { drawnAt = s.drawn_at; reloadDue = true; }
        if (s.error) show(s.error);
        else if (s.working) show('Making new land for the map' + (s.queued ? ' (' + s.queued + ' squares to go)' : '') +
          (s.capped ? '. ' + capped : '...'));
        else if (s.drawing) show('Drawing the new land...');
        else if (s.capped) show(capped);
        else if (s.note) show(s.note);
        else show('');
      }).catch(function () { begin(); });
  }
  function tick() {
    if (!started) return;
    var h = hash(), now = Date.now();
    if (!flatDone && re.test(h) && flat(h)) return;
    if (h !== last) { last = h; moved = now; }
    if (reloadDue) {
      var bm = null;
      // BlueMap fetches the new tiles itself, where the map is, without a reload; a
      // BlueMap without that is reloaded once the view has held still for a while
      try {
        bm = f.contentWindow.bluemap;
        if (bm && typeof bm.updateMap === 'function' && now - moved > 1500) {
          // BlueMap's own "Update map": checks every tile again, the view stays where it is
          bm.updateMap();
          reloadDue = false;
        }
      } catch (e) {}
      if (reloadDue && !(bm && bm.updateMap) && now - moved > 4000) {
        reloadDue = false;
        f.src = '../?r=' + now + h;
        return;
      }
    }
    if (look) {
      if (now - lookAt > 30000) { lookAt = now; post({}); }
      return;
    }
    if (stop) return;
    // While the view moves, ask for the land it shows about once a second, so it fills in as you pan
    if (h && h !== sentHash && now - sent > 1000) {
      var m = re.exec(h);
      if (m) { sent = now; sentHash = h; post({ map: m[1], x: +m[2], z: +m[4], r: +m[5] * 0.8 }); }
    } else if (busy && now - timer > 3000) { timer = now; post({}); }
  }
  lim.addEventListener('change', function () {
    post({ explore: +lim.value }).then(function () { sentHash = ''; });
  });
  post({});
  setInterval(tick, 250);
})();
"""


PING_PATH = "/map/_rp/ping"     # the Map card checks it can reach (and trusts) this address


def is_map_path(path):
    return path == PING_PATH or bool(PANEL_RE.match(path) or JOIN_RE.match(path))


def _allowed(ip, now=None):
    now = time.monotonic() if now is None else now
    q = _rate.get(ip)
    if q is None:
        if len(_rate) > 5000:
            _rate.clear()
        q = _rate[ip] = []
    while q and now - q[0] > 60:
        q.pop(0)
    if len(q) >= RATE_MAX:
        return False
    q.append(now)
    return True


def _finish(reply, frame_ok=True):
    h = dict(HEADERS)
    h["Content-Security-Policy"] = CSP + ("; frame-ancestors *" if frame_ok else "; frame-ancestors 'none'")
    h.update(reply.headers)
    reply.headers = h
    return reply


def _text(status, text):
    return worldmap.Reply(status, {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"},
                          (text + "\n").encode())


def _sub(rest):
    """The path inside the map ('' for its first page), decoded and checked."""
    sub = unquote((rest or "/")[1:])
    if "\x00" in sub or "\\" in sub or len(sub) > 400 or any(p in (".", "..") for p in sub.split("/")):
        return None
    return sub


def _cookie(value, path, secure, max_age):
    parts = [f"{MAP_COOKIE}={value}", f"Path={path}", "HttpOnly", "SameSite=Lax", f"Max-Age={int(max_age)}"]
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def _node_ticket(member, server, ticket):
    """A ticket a node made for its own panel opened from outside (1.30): the node checks it and
    says who it is and whether they may make land. Becomes a map cookie for this map only."""
    from core import cluster, cluster_client
    node = cluster.find_node(member) if cluster.role() == "master" else None
    if not node or len(ticket) > 2000:
        return None
    try:
        got = cluster_client.call_node(node, "POST", f"/api/cluster/maps/{quote(server, safe='')}/_rp/ticket",
                                       {"t": ticket}, actor="map", role="user")
    except Exception:
        return None
    if not isinstance(got, dict) or not got.get("u"):
        return None
    name = "".join(c for c in str(got["u"])[:64] if c.isprintable())
    return {"m": member, "s": server, "u": f"{name}@{node.get('name') or member}"[:100], "src": "node",
            "role": "admin" if got.get("role") == "admin" else "user", "land": bool(got.get("land"))}


def _remote(member, server, sub, method, headers, query, players):
    """A node's map, through the cluster connection (on a master)."""
    from core import cluster, cluster_client
    node = cluster.find_node(member) if cluster.role() == "master" else None
    if not node:
        return _text(404, "Not found")
    path = f"/api/cluster/maps/{quote(server, safe='')}/{quote(sub, safe='/')}"
    q = [query] if query else []
    if not players:
        q.append("players=0")
    if q:
        path += "?" + "&".join(q)
    try:
        res = cluster_client.open_proxy(node, method, path, actor="map", role="admin")
    except Exception:
        return worldmap.Reply(503, {"Content-Type": "text/html; charset=utf-8"},
                              worldmap.page("Map not available", "The machine this server runs on can't be reached right now."))
    status = res.status
    keep = ("content-type", "content-encoding", "content-length", "last-modified", "etag", "cache-control")
    h = {k.title(): v for k, v in res.res.getheaders() if k.lower() in keep}
    if method == "HEAD":
        res.close()
        return worldmap.Reply(status, h)
    return worldmap.Reply(status, h, chunks=res.chunks(), close=res.close)


def _serve(member, server, sub, method, headers, query, players):
    if member == "local":
        return worldmap.serve_local(server, sub, method, headers, query, players)
    return _remote(member, server, sub, method, headers, query, players)


def _json(status, data):
    import json
    return worldmap.Reply(status, {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"},
                          json.dumps(data).encode())


def _same_site(origin, host):
    """The request came from a page at this address. By name and port only: behind Cloudflare
    Tunnel or a proxy the browser's https:// can reach this listener as http."""
    if not host or not origin:
        return False
    try:
        o = urlsplit(origin)
    except ValueError:
        return False
    return o.scheme in ("http", "https") and bool(o.netloc) and o.netloc.lower() == host.strip().lower()


def _land(member, server, method, headers, secure, viewer, body):
    """The map frame asks for the land it shows (core/mapgen.py). POST from this address only,
    by an account that may change the server."""
    import json
    if method != "POST":
        return _text(405, "Use POST.")
    host = headers.get("host") or ""
    origin = headers.get("origin") or ""
    if not _same_site(origin, host):
        return _text(403, "Not from this map.")
    may = worldmap.may_change(viewer, member, server)
    try:
        req = json.loads((body or b"{}")[:LAND_BODY_MAX].decode("utf-8") or "{}")
        if not isinstance(req, dict):
            raise ValueError
    except (ValueError, UnicodeDecodeError):
        return _text(400, "Bad request")
    view = {k: req.get(k) for k in ("map", "x", "z", "r")} if "x" in req else {}
    if "explore" in req:
        view = {"explore": req.get("explore")}
    if not may:
        # Looking only: where the map opens, and no land
        if view:
            return _text(403, "Making land needs the server's Settings permission.")
        got = _ask(member, server, {}, viewer["username"], "admin", False)
        return _json(200, {"start": got.get("start"), "drawn_at": got.get("drawn_at"), "land": False})
    return _json(200, _ask(member, server, view, viewer["username"], "admin", False))


def _ask(member, server, view, actor, role, visitor):
    """land_local here, or on the node the server runs on."""
    if member == "local":
        return land_local(server, view, actor, visitor=visitor)
    from core import cluster, cluster_client
    node = cluster.find_node(member) if cluster.role() == "master" else None
    if not node:
        return {"error": "Not found"}
    try:
        return cluster_client.call_node(node, "POST", f"/api/cluster/maps/{quote(server, safe='')}/_rp/land",
                                        dict(view, visitor=1) if visitor else view, actor=actor, role=role) or {}
    except Exception as e:
        return {"error": f"The machine this server runs on didn't answer: {e}"}


VISITOR_LAND_RATE = 90          # a visitor's land requests a minute (the frame sends at most one a second)
_land_rate = {}


def _visitor_land(member, server, method, headers, secure, ip, body, may_land=True):
    """A join page visitor's view: land up to mapgen.VISITOR_LAND around it. Never changes the
    setting, and the answer leaves out the panel's own limit."""
    import json
    if method != "POST":
        return _text(405, "Use POST.")
    host = headers.get("host") or ""
    if not _same_site(headers.get("origin") or "", host):
        return _text(403, "Not from this map.")
    now = time.monotonic()
    q = _land_rate.setdefault(ip or "?", [])
    if len(_land_rate) > 5000:
        _land_rate.clear()
        q = _land_rate.setdefault(ip or "?", [])
    while q and now - q[0] > 60:
        q.pop(0)
    if len(q) >= VISITOR_LAND_RATE:
        return _text(429, "Too many requests. Try again in a minute.")
    q.append(now)
    try:
        req = json.loads((body or b"{}")[:LAND_BODY_MAX].decode("utf-8") or "{}")
        if not isinstance(req, dict):
            raise ValueError
    except (ValueError, UnicodeDecodeError):
        return _text(400, "Bad request")
    view = {k: req.get(k) for k in ("map", "x", "z", "r")} if ("x" in req and may_land) else {}
    got = _ask(member, server, view, "join page", "user", True)
    if not may_land:
        return _json(200, {"start": got.get("start"), "drawn_at": got.get("drawn_at"), "land": False})
    return _json(200, {k: got.get(k) for k in ("working", "queued", "drawing", "drawn_at", "capped", "note", "start")})


def land_local(server, view, actor, visitor=False):
    """mapgen for this panel's server: a view to make, or ({}) what it is doing."""
    from core import mapgen, worldmap as W
    try:
        if "explore" in view and not visitor:
            return mapgen.set_limit(server, view["explore"], actor=actor)
        if view:
            return mapgen.request(server, view.get("map"), view.get("x"), view.get("z"), view.get("r"), actor=actor,
                                  visitor=visitor)
        return mapgen.status(server)
    except (mapgen.GenError, W.MapError) as e:
        return dict(mapgen.status(server), error=str(e))
    except Exception:
        return {"error": "No such server."}


def handle(method, path, query, ip, cookie_header, headers, secure, s=None, body=b""):
    """One map request on the join site -> worldmap.Reply (status, headers, body or chunks)."""
    from core import joinsite
    land = method == "POST" and path.endswith("/_rp/land")
    if method not in ("GET", "HEAD") and not land:
        return _finish(_text(405, "Maps can only be looked at."))
    if not _allowed(ip or "?"):
        return _finish(_text(429, "Too many requests. Try again in a minute."))
    if path == PING_PATH:
        # Fetched from the panel's own address, so it may be read from another origin (the rest
        # of the site is same-origin only); it says nothing but "here".
        r = _finish(worldmap.Reply(204, {"Cache-Control": "no-store"}))
        r.headers["Cross-Origin-Resource-Policy"] = "cross-origin"
        return r
    cookies = joinsite._cookies(cookie_header)
    m = PANEL_RE.match(path)
    if m:
        member, server, rest = m.group(1), m.group(2), m.group(3)
        base = f"/map/{member}/{server}/"
        if rest is None:
            return _finish(worldmap.Reply(303, {"Location": base}, b""))
        sub = _sub(rest)
        if sub is None:
            return _finish(_text(404, "Not found"))
        qs = parse_qs(query or "", max_num_fields=5)
        ticket = (qs.get("t") or [None])[0]
        if ticket:
            got = worldmap.read_ticket(ticket, member, server)
            if not got and member != "local":
                got = _node_ticket(member, server, ticket)
            if not got:
                return _finish(worldmap.Reply(403, {"Content-Type": "text/html; charset=utf-8"}, worldmap.page(
                    "Link expired", "Open the map again from the panel's Map tab.")))
            r = worldmap.Reply(303, {"Location": base + sub, "Cache-Control": "no-store"}, b"")
            r.headers["Set-Cookie"] = _cookie(worldmap.make_viewer(got), base, secure, worldmap.VIEWER_SECONDS)
            return _finish(r)
        viewer = worldmap.read_viewer(cookies.get(MAP_COOKIE), member, server)
        if not viewer:
            return _finish(worldmap.Reply(403, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"},
                                          worldmap.page("Sign in to the panel", "Open this map from the panel's Map tab.")))
        if sub == "_rp/frame":
            return _finish(worldmap.Reply(200, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"},
                                          FRAME_HTML))
        if sub == "_rp/frame.js":
            return _finish(worldmap.Reply(200, {"Content-Type": "text/javascript; charset=utf-8",
                                                "Cache-Control": "no-store"}, FRAME_JS))
        if sub == "_rp/land":
            return _finish(_land(member, server, method, headers, secure, viewer, body))
        if land:
            return _finish(_text(405, "Maps can only be looked at."))
        return _finish(_serve(member, server, sub, method, headers, query, True))
    m = JOIN_RE.match(path)
    if not m:
        return _finish(_text(404, "Not found"))
    s = s or joinsite.panel_settings.load()
    if not s["join_enabled"]:
        return _finish(_text(404, "Not found"))
    hit = joinpage.find(m.group(1))
    if not hit:
        return _finish(_text(404, "Not found"))
    key, cfg = hit
    if m.group(2) is None:
        return _finish(worldmap.Reply(303, {"Location": f"/join/{m.group(1)}/map/"}, b""))
    sub = _sub(m.group(2))
    if sub is None:
        return _finish(_text(404, "Not found"))
    if land and sub != "_rp/land":
        return _finish(_text(405, "Maps can only be looked at."))
    gated = cfg.get("access", "anyone") != "anyone"
    visitor = joinsite.read_visitor(cookies.get(joinsite.VISITOR_COOKIE))[0] if gated else None
    if not joinpage.abilities(cfg, key, visitor)["map"]:
        return _finish(_text(404, "Not found"))
    member, server = joinpage.split_key(key)
    if sub.startswith("_rp/"):
        # 1.30: the frame around the map: it opens zoomed in on the made land, and makes the land
        # a visitor looks at when the page lets them
        if sub == "_rp/frame":
            return _finish(worldmap.Reply(200, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"},
                                          FRAME_HTML))
        if sub == "_rp/frame.js":
            return _finish(worldmap.Reply(200, {"Content-Type": "text/javascript; charset=utf-8",
                                                "Cache-Control": "no-store"}, FRAME_JS))
        if sub == "_rp/land":
            return _finish(_visitor_land(member, server, method, headers, secure, ip, body,
                                         bool(cfg.get("map_land"))))
        return _finish(_text(404, "Not found"))
    return _finish(_serve(member, server, sub, method, headers, query, bool(cfg.get("map_players"))))
