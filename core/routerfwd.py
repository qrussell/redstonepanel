"""Open on router (1.33.4): this machine's port forwards, made on the router over UPnP IGD.

Quentin, 2 Dec 2026: "Does upnp support port forwarding from the router to different servers and
ports? So that the random port configured on the router forwards to the standard port on the
server? ... Making it once per server rather than having the master do all of the
reconciliation." Each server keeps the port it was given when it was made; this machine asks the
router to forward an outside port to it: the same port when it's free on the router, else the next
free one. The router refuses an outside port another machine holds, so machines behind one router
never clash, and the master doesn't have to sort anything out.

What follows the outside port:
  * the join page, Discord and Server names (their SRV record), through joinpage.local_summary(),
    which reports the outside port (outside_port());
  * Port forwarding's rows, through portforward.local_report();
  * Bedrock 1.26.50+ (NetherNet) tells players which address and UDP port to play on, so its
    server-udp-ports is written as `public address:outside:inside` (the form BDS documents for a
    server behind a router) with the router's internet address, or `outside:inside` when the router
    doesn't say it. Without the address, players outside got as far as the trust prompt and then
    timed out (Quentin's pfSense, BDS 1.26.66, 2 Dec 2026). It's rewritten when the address changes;
    a running server needs one restart for a new value. Turning this off puts the old value back.

A router running miniupnpd (pfSense, OPNsense, OpenWrt and most home routers) only lets a device
map ports to itself, so every machine asks for its own; on a cluster the master turns it on for a
node through the node's own route (/api/port-forwarding/router, via the master's proxy). Only
mappings this machine made are renewed or removed (router-forwards.json); a mapping that points at
another machine is never replaced. No OS commands: sockets and HTTP only, the same on Windows.
"""
import ipaddress
import json
import os
import re
import threading
import time
import urllib.error

from core import manager, portforward
from core.platform import paths

DATA_FILE = "router-forwards.json"
LEASE = 7200                    # seconds asked for; renewed at half of it
RETRY = 600                     # after a failed try
SEARCH = 200                    # outside ports tried after the server's own
DESCRIPTION = "RedstonePanel {server}"
NETHERNET_PLAY = "Game: play (NetherNet)"

_lock = threading.RLock()
_kick = threading.Event()


def _path():
    return os.path.join(manager.DATA_DIR, DATA_FILE)


def load():
    try:
        with open(_path()) as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    if not isinstance(d, dict):
        d = {}
    made = d.get("made") if isinstance(d.get("made"), dict) else {}
    udp = d.get("udp_props") if isinstance(d.get("udp_props"), dict) else {}
    return {"enabled": d.get("enabled") is True,
            "java": d.get("java") is not False,
            "made": {k: v for k, v in made.items() if isinstance(v, dict) and str(v.get("outside", "")).isdigit()},
            "udp_props": {k: str(v) for k, v in udp.items()},
            "restart": sorted(x for x in d.get("restart") or [] if isinstance(x, str)),
            "last": d.get("last") if isinstance(d.get("last"), dict) else {}}


def _save(d):
    p = _path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f, indent=1, sort_keys=True)
    os.replace(tmp, p)


def key(proto, port):
    return f"{proto}/{int(port)}"


# ---------------------------------------------------------------------------
# What this machine wants forwarded
# ---------------------------------------------------------------------------
def wanted(cfg=None, list_servers=None):
    """{"tcp/25565": {"proto", "inside", "outside", "server", "edition", "play", "fixed"}}: one entry
    per inside port of every row Port forwarding says to forward. "outside" is the port the row asks
    for now (server-udp-ports may already name one); "play" marks NetherNet's gameplay ports, whose
    outside port lives in server-udp-ports; a range is "fixed" (kept port for port). Java game ports
    are left out when cfg["java"] is off (a proxy such as HAProxy takes 25565)."""
    cfg = cfg or load()
    out = {}
    for s in (list_servers or manager.list_servers)():
        try:
            rows, _issues = portforward.server_rows(s)
        except Exception:
            continue
        for r in rows:
            if r["kind"] != "forward" or r["proto"] not in ("tcp", "udp"):
                continue
            if not cfg["java"] and s.get("edition") == "Java" and r.get("check") == "java":
                continue
            try:
                a, b = portforward.spec_range(r["inside"])
                o, ob = portforward.spec_range(r["port"])
            except (ValueError, TypeError):
                continue
            single = a == b and o == ob
            for i, p in enumerate(range(a, b + 1)):
                out.setdefault(key(r["proto"], p), {
                    "proto": r["proto"], "inside": p, "outside": o + i, "server": s["name"],
                    "edition": s.get("edition"), "play": r.get("what") == NETHERNET_PLAY, "fixed": not single})
    return out


def outside_ports(cfg=None):
    """{server: {"tcp/25565": 25566, ...}} for the forwards this machine has on the router."""
    cfg = cfg or load()
    out = {}
    if not cfg["enabled"]:
        return out
    for k, m in cfg["made"].items():
        out.setdefault(m.get("server") or "", {})[k] = int(m["outside"])
    return out


def outside_port(server, proto, inside, cfg=None):
    """The outside port the router sends to this server's inside port, else the inside port."""
    try:
        return outside_ports(cfg).get(server, {}).get(key(proto, inside), int(inside))
    except (TypeError, ValueError):
        return inside


# ---------------------------------------------------------------------------
# UPnP IGD calls
# ---------------------------------------------------------------------------
ACCESS_LIST = ("the router refuses forwards to this machine, even to free outside ports. On pfSense, add an "
               "allow entry for this machine's address in the UPnP access list (Services > UPnP IGD & PCP)")
FAULTS = {
    "606": "the router refused it (Action not authorized). On pfSense, allow this machine's address and ports "
           "in the UPnP access list (Services > UPnP IGD & PCP)",
    "718": "another device already has this outside port on the router",
    "724": "the router only forwards an outside port to the same inside port",
    "725": "the router only accepts permanent forwards",
    "728": "the router's table of forwards is full",
    "729": "the router refused this port",
}


def _call(control, service, action, args="", timeout=4.0):
    """(True, body) or (False, fault code or error text)."""
    try:
        return True, portforward._soap(control, service, action, args, timeout=timeout)
    except urllib.error.HTTPError as e:
        try:
            body = e.read(20000).decode("utf-8", "replace")
        except Exception:
            body = ""
        return False, portforward._tag(body, "errorCode") or f"HTTP {e.code}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def _fault_text(code):
    return FAULTS.get(str(code), f"the router said {code}")


def _xml(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")[:100]


def _add(found, proto, outside, inside, ip, server, lease):
    args = ("<NewRemoteHost></NewRemoteHost>"
            f"<NewExternalPort>{int(outside)}</NewExternalPort><NewProtocol>{proto.upper()}</NewProtocol>"
            f"<NewInternalPort>{int(inside)}</NewInternalPort><NewInternalClient>{ip}</NewInternalClient>"
            f"<NewEnabled>1</NewEnabled><NewPortMappingDescription>{_xml(DESCRIPTION.format(server=server))}"
            f"</NewPortMappingDescription><NewLeaseDuration>{int(lease)}</NewLeaseDuration>")
    return _call(found[1], found[0], "AddPortMapping", args)


def _external_address(found):
    """The router's internet address (GetExternalIPAddress), or None when it doesn't say or it isn't a
    public address (a second router or carrier-grade NAT in front: no use telling players that)."""
    ok, ans = _call(found[1], found[0], "GetExternalIPAddress")
    if not ok:
        return None
    m = re.search(r"<NewExternalIPAddress>\s*([0-9.]+)\s*</NewExternalIPAddress>", str(ans))
    try:
        a = ipaddress.ip_address(m.group(1)) if m else None
    except ValueError:
        return None
    return str(a) if a and a.version == 4 and a.is_global else None


def udp_value(public, outside, inside):
    """server-udp-ports for a NetherNet server: 'public:outside:inside' when the router's address is
    known, else 'outside:inside', or just the port when both sides are the same."""
    ports = str(inside) if int(outside) == int(inside) else f"{outside}:{inside}"
    return f"{public}:{outside}:{inside}" if public else ports


def _delete(found, proto, outside):
    args = (f"<NewRemoteHost></NewRemoteHost><NewExternalPort>{int(outside)}</NewExternalPort>"
            f"<NewProtocol>{proto.upper()}</NewProtocol>")
    return _call(found[1], found[0], "DeletePortMapping", args)


def _map_one(found, w, ip, theirs, taken, prefer):
    """Asks the router for one forward: the preferred outside port, the inside port, then the next
    free ones. Returns (outside, lease, None) or (None, None, error text)."""
    proto, inside = w["proto"], w["inside"]
    if w.get("fixed"):
        tries = [w["outside"]]
    else:
        tries = []
        for p in [prefer, inside] + list(range(inside + 1, inside + 1 + SEARCH)):
            if 1024 <= p <= 65535 and p not in tries:
                tries.append(p)
    last = "no free outside port was found"
    asked = refused = 0                                # 718 on ports the router lists as free
    for p in tries:
        if (proto, p) in taken:
            continue
        other = theirs.get(key(proto, p))
        if other and (other.get("inside_ip") != ip or int(other.get("inside") or 0) != inside):
            continue                                   # another machine's (or another server's) forward
        ok, ans = _add(found, proto, p, inside, ip, w["server"], LEASE)
        lease = LEASE
        if not ok and str(ans) == "725":
            ok, ans = _add(found, proto, p, inside, ip, w["server"], 0)
            lease = 0
        if ok:
            return p, lease, None
        asked += 1
        if str(ans) == "718" and not other:
            refused += 1
        last = _fault_text(ans)
        if str(ans) == "718" or (str(ans) == "724" and p != inside):
            continue                                   # taken, or only the same port: try the next
        return None, None, last
    if asked and refused == asked:
        # miniupnpd answers 718 too when its access list doesn't allow this machine: every port
        # was free in the router's own list, so it isn't another device's forward
        return None, None, ACCESS_LIST
    return None, None, last


# ---------------------------------------------------------------------------
# NetherNet: server-udp-ports tells players the outside gameplay port
# ---------------------------------------------------------------------------
def _write_udp(cfg, server, value):
    try:
        d = manager.get_server_dir(server)
        before = manager.server_firewall_rules(server)
        manager.write_properties(d, {"server-udp-ports": value})
        manager.properties_changed(server, before)
        if manager.services.is_active(server) and server not in cfg["restart"]:
            cfg["restart"].append(server)
        return True
    except Exception as e:
        manager.write_log(f"[ROUTER] Couldn't set {server}'s server-udp-ports to {value}: {e}")
        return False


def _set_udp(cfg, server, value):
    """server-udp-ports for a Bedrock server, keeping its first value to put back later."""
    try:
        cur = str(manager.read_properties(manager.get_server_dir(server)).get("server-udp-ports", "")).strip()
    except Exception:
        return
    if cur == value:
        return
    cfg["udp_props"].setdefault(server, cur)
    _write_udp(cfg, server, value)


def _restore_udp(cfg, server):
    old = cfg["udp_props"].pop(server, None)
    if old is not None:
        _write_udp(cfg, server, old)


def _fill_empty_udp(servers):
    """A NetherNet server with an empty server-udp-ports plays on random UDP ports no forward can
    match: give it its own server-port, as a new server gets, so it can be forwarded."""
    for s in servers:
        if s.get("edition") != "Bedrock" or s.get("transport", "nethernet") != "nethernet":
            continue
        try:
            d = s.get("directory") or manager.get_server_dir(s["name"])
            props = manager.read_properties(d)
            if str(props.get("server-udp-ports", "")).strip() or not manager.is_nethernet(props):
                continue
            if manager.fixed_udp_ports(d):
                manager.write_log(f"[ROUTER] {s['name']} had no server-udp-ports; gave it its server port "
                                  f"so Open on router can forward it.")
        except Exception:
            continue


def started(server):
    """control_server() is starting it: it reads its new server-udp-ports now."""
    with _lock:
        cfg = load()
        if server in cfg["restart"]:
            cfg["restart"].remove(server)
            _save(cfg)


# ---------------------------------------------------------------------------
# Apply: add what's wanted, renew what's ours, remove ours that aren't wanted
# ---------------------------------------------------------------------------
def apply(actor="system", list_servers=None, control=None, mappings=None):
    """Makes the router match this machine's servers. Returns public(). control and mappings stand
    in for the router in tests."""
    with _lock:
        cfg = load()
        now = int(time.time())
        servers = (list_servers or manager.list_servers)()
        names = {s["name"] for s in servers}
        cfg["restart"] = [x for x in cfg["restart"] if x in names]
        if cfg["enabled"]:
            _fill_empty_udp(servers)
        want = wanted(cfg, lambda: servers) if cfg["enabled"] else {}
        gw = portforward.default_gateway()
        ip = portforward.primary_ip(gw) if gw else None
        if not want and not cfg["made"]:
            for server in list(cfg["udp_props"]):
                if server in names:
                    _restore_udp(cfg, server)
                else:
                    cfg["udp_props"].pop(server)
            cfg["last"] = {"at": now, "ok": True, "rows": {}, "router": gw, "ip": ip}
            _save(cfg)
            return public(cfg)
        found = control if control is not None else (portforward._upnp_control(gw, timeout=3.0) if gw else None)
        if not gw or not ip or not found:
            cfg["last"] = {"at": now, "ok": False, "router": gw, "ip": ip, "rows": {},
                           "error": (("The panel runs in Docker and can't see your router: set This machine on your network "
                                      "on Port forwarding." if paths.CONTAINER else
                                      "This machine has no default gateway, so there's no router to ask.") if not gw else
                                     f"The router at {gw} didn't answer UPnP. Turn on UPnP on the router (pfSense: "
                                     "Services > UPnP IGD & PCP) and allow this machine in its access list.")}
            _save(cfg)
            return public(cfg)
        listed = mappings if mappings is not None else (portforward.upnp_mappings_from(found) or [])
        theirs = {key(m["proto"], m["outside"]): m for m in listed}
        made, rows, errors = dict(cfg["made"]), {}, 0
        # ours that aren't wanted any more
        for k in sorted(set(made) - set(want)):
            m = made[k]
            other = theirs.get(key(m["proto"], m["outside"]))
            if other and other.get("inside_ip") != m.get("ip"):
                made.pop(k)                            # not ours any more: leave it alone
                continue
            ok, ans = _delete(found, m["proto"], m["outside"])
            if ok or str(ans) == "714":                # 714: no such entry (already gone)
                made.pop(k)
                theirs.pop(key(m["proto"], m["outside"]), None)
            else:
                errors += 1
                rows[k] = {"state": "failed", "detail": "couldn't remove it: " + _fault_text(ans)}
        # each wanted one: renew ours, or find an outside port
        taken = {(m["proto"], int(m["outside"])) for k, m in made.items() if k not in want}
        for k, w in sorted(want.items()):
            had = made.get(k)
            # a gameplay port's outside port lives in server-udp-ports, so the file wins (someone
            # may have typed another one); anything else keeps the one it has on the router
            prefer = w["outside"] if w["play"] or not had else int(had["outside"])
            outside, lease, err = _map_one(found, w, ip, theirs, taken, prefer)
            if outside is None:
                errors += 1
                rows[k] = {"state": "failed", "detail": err}
                made.pop(k, None)
                continue
            if had and int(had["outside"]) != outside:
                _delete(found, w["proto"], had["outside"])
            taken.add((w["proto"], outside))
            made[k] = {"proto": w["proto"], "inside": w["inside"], "outside": outside, "server": w["server"],
                       "ip": ip, "at": now, "lease": lease}
            rows[k] = {"state": "open", "outside": outside}
        # NetherNet gameplay: players are told the outside UDP port by server-udp-ports
        playing = set()
        public_ip = None
        if any(w["play"] for w in want.values()):
            # a router that doesn't answer this once keeps the last address, so a hiccup doesn't
            # rewrite server-udp-ports (and ask for a restart) twice
            public_ip = _external_address(found) or (cfg.get("last") or {}).get("public")
        for k, w in want.items():
            if w["play"] and k in made and not w["fixed"]:
                o = int(made[k]["outside"])
                playing.add(w["server"])
                _set_udp(cfg, w["server"], udp_value(public_ip, o, w["inside"]))
        own = {w["server"] for w in want.values() if w["play"] and w["fixed"]}
        for server in list(cfg["udp_props"]):
            if server not in playing:
                if server in names and server not in own:
                    _restore_udp(cfg, server)
                else:
                    cfg["udp_props"].pop(server)       # gone, or a range someone typed: theirs now
        changed = sorted(f"{m['outside']}/{m['proto']}->{m['inside']}" for k, m in made.items()
                         if (cfg["made"].get(k) or {}).get("outside") != m["outside"])
        removed = sorted(set(cfg["made"]) - set(made))
        cfg["made"] = made
        cfg["last"] = {"at": now, "ok": errors == 0, "router": gw, "ip": ip, "rows": rows, "public": public_ip}
        _save(cfg)
        if changed or removed:
            manager.write_log(f"[ROUTER] {actor}: " + "; ".join(x for x in (
                changed and "forwarded " + ", ".join(changed), removed and "removed " + ", ".join(removed)) if x)
                + f" on the router at {gw} (UPnP).")
        return public(cfg)


def set_enabled(enabled, java=None, actor="?"):
    """Turns Open on router on or off for this machine, then applies it (off removes ours)."""
    with _lock:
        cfg = load()
        cfg["enabled"] = bool(enabled)
        if java is not None:
            cfg["java"] = bool(java)
        _save(cfg)
        manager.write_log(f"[ROUTER] {actor} turned Open on router {'on' if enabled else 'off'}"
                          + ("" if java is None else f" ({'with' if java else 'without'} Java game ports)") + ".")
    return apply(actor)


def due(cfg=None, now=None, list_servers=None):
    """Whether tick() should talk to the router now."""
    cfg = cfg or load()
    now = now or time.time()
    if not cfg["enabled"] and not cfg["made"] and not cfg["udp_props"]:
        return False
    last = cfg.get("last") or {}
    recent = now - (last.get("at") or 0) < RETRY
    if not last.get("ok") and not recent:
        return True
    wants = wanted(cfg, list_servers) if cfg["enabled"] else {}
    want = set(wants)
    made = set(cfg["made"])
    # a Bedrock server whose public address hasn't been asked yet (just upgraded to 1.33.4)
    if last.get("ok") and "public" not in last and any(w["play"] for w in wants.values()):
        return True
    refused = {k for k, r in (last.get("rows") or {}).items() if r.get("state") != "open"}
    if made - want or (not cfg["enabled"] and cfg["udp_props"]):
        return True
    if want - made - (refused if recent else set()):
        return True
    # someone typed another outside gameplay port into server-udp-ports
    if any(w["play"] and not w["fixed"] and k in cfg["made"] and int(cfg["made"][k]["outside"]) != w["outside"]
           for k, w in wants.items()):
        return True
    leased = [m for m in cfg["made"].values() if m.get("lease")]
    return bool(leased) and now - min(m.get("at", 0) for m in leased) >= LEASE / 2


def tick():
    """From the firewall watcher every 2 minutes: renew, add and remove when needed."""
    if _kick.is_set() or due():
        _kick.clear()
        apply("system")


def kick():
    """Ask for an apply at the next tick (a port changed)."""
    _kick.set()


def udp_managed():
    """Bedrock servers whose server-udp-ports Open on router keeps (it rewrote them and is on)."""
    try:
        cfg = load()
    except Exception:
        return set()
    return set(cfg["udp_props"]) if cfg["enabled"] else set()


def public(cfg=None):
    cfg = cfg or load()
    last = cfg.get("last") or {}
    return {"enabled": cfg["enabled"], "java": cfg["java"], "made": len(cfg["made"]),
            "router": last.get("router"), "ip": last.get("ip"), "at": last.get("at"), "ok": last.get("ok"),
            "error": last.get("error"), "rows": last.get("rows") or {}, "public": last.get("public"),
            "outside": outside_ports(cfg), "restart": list(cfg["restart"])}
