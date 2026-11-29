"""Cluster members on other internet connections (1.30): each node's own public address.

A node can sit at another place (a friend's house, a second line) behind a router of its own.
Its servers are then reached on that router's address, not the master's, so:

  * its servers' names on Cloudflare (core/cfnames.py) point at the node's address,
  * its join pages (served by the master, as always) show the node's address,
  * Port forwarding says to forward its ports on that router.

The node finds its own address: it asks its own router (NAT-PMP, then UPnP, as Port forwarding's
"Ask the router" does), and only when the master uses Server names on Cloudflare also asks
Cloudflare's trace page, as the master already does for its own address. The master asks each
node every few minutes (GET /api/cluster/public-ip, which only the master's token reaches) and
keeps the answers here; pages never wait on a node.

Per node the admin chooses: find it by itself (the default), the same as this panel's address,
or a typed address. "Find it by itself" uses a node's address only when it differs from the
master's: a node at home gets the master's address as before. A node that can't tell (an older
panel, a router that answers neither, no Server names) keeps the master's address too.
"""
import ipaddress
import json
import os
import threading
import time

from core.platform import paths

STATE_FILE = os.path.join(paths.DATA_DIR, "node-public-ips.json")
CHECK_EVERY = 300
OWN_FOR = 240                      # how long a node keeps the address it found
MODES = ("auto", "same", "typed")

_lock = threading.RLock()
_own = {"at": 0, "cloudflare": False, "out": None}
_loop = {"started": False}


class PublicIpError(ValueError):
    """Something to show the admin, as it is."""


def _log(msg):
    from core import manager
    manager.write_log(msg)


# ---------------------------------------------------------------------------
# Node side (and the master's own): this machine's public address
# ---------------------------------------------------------------------------
def _usable(ip):
    """'' when ip is a public IPv4 address, else why it can't be used."""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return f"{ip} isn't an IP address."
    if a.version != 4:
        return f"{ip} is an IPv6 address; players reach Minecraft servers over IPv4."
    from core import cfnames
    return cfnames._not_public(str(a))


def own(cloudflare=False, router=None, trace=None, now=None):
    """{ip, how, gateway, lan_ip, error, at}: this machine's public address. how is "router"
    or "cloudflare"; ip is "" with the reason in error when neither could tell. Kept a few
    minutes, so the master asking often costs the router nothing."""
    from core import portforward
    now = now or time.time()
    with _lock:
        hit = _own["out"]
        if hit and now - _own["at"] < OWN_FOR and (_own["cloudflare"] or not cloudflare):
            return dict(hit)
        gw = portforward.default_gateway()
        out = {"ip": "", "how": "", "gateway": gw or "", "lan_ip": portforward.primary_ip(gw) or "",
               "error": "", "at": int(now)}
        problems = []
        try:
            got = (router or portforward.lookup_public_address)()
            why = _usable(got["address"])
            if why:
                problems.append(f"The router says {why}")
            else:
                out["ip"], out["how"] = got["address"], "router"
        except Exception as e:
            problems.append(str(e))
        if not out["ip"] and cloudflare:
            from core import cfnames
            try:
                ip = str(ipaddress.ip_address((trace or cfnames._trace)()))
                why = _usable(ip)
                if why:
                    problems.append(f"Cloudflare saw this machine come from {ip}: {why}")
                else:
                    out["ip"], out["how"] = ip, "cloudflare"
            except Exception as e:
                problems.append(f"Couldn't ask Cloudflare ({e}).")
        if not out["ip"]:
            out["error"] = " ".join(problems)[:400] or "Nothing answered."
        _own.update(at=now, cloudflare=cloudflare, out=out)
        return dict(out)


def forget_own():
    with _lock:
        _own.update(at=0, cloudflare=False, out=None)


# ---------------------------------------------------------------------------
# Master side: what it knows of each node
# ---------------------------------------------------------------------------
def _entry(e=None):
    e = e if isinstance(e, dict) else {}
    out = {"mode": e.get("mode") if e.get("mode") in MODES else "auto"}
    for k in ("ip", "found", "how", "gateway", "lan_ip", "error", "updated_by"):
        out[k] = e.get(k) if isinstance(e.get(k), str) else ""
    for k in ("at", "updated"):
        out[k] = e.get(k) if isinstance(e.get(k), int) else None
    return out


def load():
    """{member id: entry}. "local" is the master's own answer."""
    try:
        with open(STATE_FILE) as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    return {str(k): _entry(v) for k, v in data.items()} if isinstance(data, dict) else {}


def _save(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, STATE_FILE)


def clean_ip(value):
    text = str(value or "").strip()
    if not text:
        raise PublicIpError("Type the node's public address, like 203.0.113.7 (on its router's status page).")
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        raise PublicIpError("Enter the node's public address as an IPv4 address, like 203.0.113.7.")
    why = _usable(str(ip))
    if why:
        raise PublicIpError(why)
    return str(ip)


def set_mode(node_id, mode, ip="", actor="?"):
    """The admin's choice for one node (Port forwarding). Returns that node's view()."""
    from core import cluster
    if cluster.role() != "master":
        raise PublicIpError("Only a cluster's master keeps its nodes' addresses.")
    node = next((n for n in cluster.load_nodes() if n["id"] == node_id), None)
    if not node:
        raise PublicIpError("That node isn't in the cluster.")
    if mode not in MODES:
        raise PublicIpError("Choose how the panel finds the node's address.")
    typed = clean_ip(ip) if mode == "typed" else ""
    with _lock:
        state = load()
        e = state.get(node_id) or _entry()
        e.update(mode=mode, ip=typed, updated=int(time.time()), updated_by=actor)
        state[node_id] = e
        _save(state)
    what = {"auto": "found by itself", "same": "the same as the master's", "typed": typed}[mode]
    _log(f"[PORTS] {actor} set {node['name']}'s public address to {what}.")
    _changed()
    return view(node_id)


def _names_in_use():
    try:
        from core import cfnames
        return bool(cfnames.load()["names"])
    except Exception:
        return False


def _ask(node, cloudflare, fresh=False):
    from core import cluster_client
    path = f"/api/cluster/public-ip?cloudflare={int(cloudflare)}" + ("&fresh=1" if fresh else "")
    try:
        got = cluster_client.call_node(node, "GET", path, timeout=15)
    except cluster_client.NodeError as e:
        if e.status == 404 or e.state == "too_old":
            return {"old": True, "error": "This node runs an older RedstonePanel, which can't say its public address. "
                             "Update it, or type its address."}
        return {"error": f"Couldn't reach it ({e})."}
    if not isinstance(got, dict):
        return {"error": "The answer was incomplete."}
    out = {k: got.get(k) if isinstance(got.get(k), str) else "" for k in ("ip", "how", "gateway", "lan_ip", "error")}
    if out["ip"] and _usable(out["ip"]):
        out = dict(out, ip="", error=_usable(out["ip"]))
    return out


def refresh(nodes=None, ask=None, own_fn=None, fresh=False):
    """Asks every node (and this panel) for its public address, keeping each answer. Never
    raises. fresh: the admin pressed Ask the nodes now, so nobody answers from what it kept.
    Returns load()."""
    from concurrent.futures import ThreadPoolExecutor
    from core import cluster
    if cluster.role() != "master":
        return load()
    nodes = cluster.load_nodes() if nodes is None else nodes
    cf = _names_in_use()
    ask = ask or _ask
    with ThreadPoolExecutor(max_workers=8) as pool:
        answers = dict(zip([n["id"] for n in nodes], pool.map(lambda n: ask(n, cf, fresh), nodes))) if nodes else {}
    if fresh:
        forget_own()
    try:
        local = (own_fn or own)(cloudflare=cf)
    except Exception as e:
        local = {"error": str(e)}
    now = int(time.time())
    changed = False
    with _lock:
        state = load()
        keep = {n["id"] for n in nodes} | {"local"}
        if any(k not in keep for k in state):
            changed = True
        state = {k: v for k, v in state.items() if k in keep}
        for mid, got in list(answers.items()) + [("local", local)]:
            e = state.get(mid) or _entry()
            before = effective(mid, state)
            # an answer without an address keeps the last one found: a router that missed one
            # NAT-PMP request mustn't move a node's names
            if got.get("ip"):
                e["found"], e["how"] = got["ip"], got.get("how") or ""
            elif got.get("old"):
                e["found"], e["how"] = "", ""
            for k in ("gateway", "lan_ip"):
                e[k] = got.get(k) or e[k]
            e["error"], e["at"] = got.get("error") or "", now
            state[mid] = e
            after = effective(mid, state)
            if mid != "local" and before != after:
                changed = True
                name = next((n["name"] for n in nodes if n["id"] == mid), mid)
                _log(f"[PORTS] {name}'s public address is now {after or 'the same as the master'}"
                     + (f" (was {before})." if before else "."))
        _save(state)
    if changed:
        _changed()
    return state


def master_ip(state=None):
    """The master's own public IPv4: what its server names point at, else what it found,
    else Port forwarding's address when that's an IP."""
    try:
        from core import cfnames
        c = cfnames.load()
        if c["names"] and c["current_ip"]:
            return c["current_ip"]
    except Exception:
        pass
    state = load() if state is None else state
    found = (state.get("local") or {}).get("found")
    if found:
        return found
    from core import portforward
    addr = portforward.load()["public_address"]
    try:
        return str(ipaddress.ip_address(addr)) if ipaddress.ip_address(addr).version == 4 else ""
    except ValueError:
        return ""


def effective(node_id, state=None, mine=None):
    """The node's own address when its servers are reached there, or "" when they're reached on
    the master's address (the same connection, or not known). mine: the master's address when
    the caller has just found it."""
    if not node_id or node_id == "local":
        return ""
    state = load() if state is None else state
    e = state.get(node_id)
    if not e:
        return ""
    if e["mode"] == "typed":
        return e["ip"]
    if e["mode"] == "same" or not e["found"]:
        return ""
    mine = mine or master_ip(state)
    if mine:
        return "" if e["found"] == mine else e["found"]
    # The master's address isn't known: a node behind the same router is at home
    local = state.get("local") or {}
    same_lan = e["gateway"] and e["gateway"] == local.get("gateway") and _same_net(e["lan_ip"], local.get("lan_ip"))
    return "" if same_lan else e["found"]


def _same_net(a, b):
    try:
        return ipaddress.ip_network(f"{a}/24", strict=False) == ipaddress.ip_network(f"{b}/24", strict=False)
    except ValueError:
        return False


def view(node_id, state=None):
    state = load() if state is None else state
    e = state.get(node_id) or _entry()
    return dict(e, effective=effective(node_id, state), master_ip=master_ip(state))


def _changed():
    """A node's address changed: its server names follow now rather than in five minutes."""
    def run():
        try:
            from core import cfnames
            cfnames.tick()
        except Exception:
            pass
    threading.Thread(target=run, daemon=True, name="node-public-ip-names").start()


def tick():
    try:
        from core import cluster
        if cluster.role() == "master" and cluster.load_nodes():
            refresh()
            return True
    except Exception as e:
        _log(f"[PORTS] Couldn't ask the nodes for their public addresses: {e}")
    return False


def start_loop():
    if _loop["started"]:
        return
    _loop["started"] = True

    def run():
        time.sleep(10)
        while True:
            tick()
            time.sleep(CHECK_EVERY)
    threading.Thread(target=run, daemon=True, name="node-public-ip").start()
