"""Cluster members on other internet connections (1.29.2): where each machine's servers are reached.

A node can sit at another place (a VPS, a friend's house, a second line) behind a router of its
own. Its servers are then reached on that address, not the master's, so:

  * its host name on Cloudflare points there (core/cfnames.py, 1.29.1),
  * its join pages (served by the master, as always) show its name or address,
  * Port forwarding says to forward its ports on the router where it is, keeps clashes apart per
    address, and Check tries its own address.

There is one store: Server names' state (core/cfnames.py). hosts[node]["mode"] is the admin's
choice ("auto" finds it by itself, the default; "same" is this panel's address; "own" is a typed
address), node_ips[node] is what an "auto" node last said, and master_found is what this panel
found for itself. Settings > Server names and Port forwarding show and change the same values.

A machine finds its own public address without telling anyone outside when it can: its own
network card (a VPS), then its router (NAT-PMP, then UPnP, as Port forwarding's "Ask the router"),
and Cloudflare's trace page only when the master uses Server names on Cloudflare. The master
asks every node every 5 minutes (GET /api/cluster/public-ip, which only its token reaches);
pages never wait on a node.
"""
import ipaddress
import threading
import time

CHECK_EVERY = 300
OWN_FOR = 240                      # how long a machine keeps the address it found
MODES = ("auto", "same", "own")

_own = {"at": 0, "cloudflare": False, "out": None}
_loop = {"started": False}


class PublicIpError(ValueError):
    """Something to show the admin, as it is."""


def _log(msg):
    from core import manager
    manager.write_log(msg)


def _usable(ip):
    """'' when ip is a public IPv4 address, else why it can't be used."""
    try:
        a = ipaddress.ip_address(str(ip))
    except ValueError:
        return f"{ip} isn't an IP address."
    if a.version != 4:
        return f"{ip} is an IPv6 address; players reach Minecraft servers over IPv4."
    from core import cfnames
    return cfnames._not_public(str(a))


def _public_v4(ip):
    try:
        return bool(ip) and ipaddress.ip_address(ip).version == 4 and not _usable(ip)
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# This machine's own public address (a node answers this for its master)
# ---------------------------------------------------------------------------
def own(cloudflare=False, router=None, trace=None, now=None):
    """{ip, how, gateway, lan_ip, error, at}: this machine's public IPv4 address. how is
    "interface" (a VPS: the network card has it), "router" or "cloudflare"; ip is "" with the
    reason in error when nothing could tell. Kept a few minutes, so a master asking often costs
    the router nothing."""
    from core import portforward
    now = now or time.time()
    hit = _own["out"]
    if hit and now - _own["at"] < OWN_FOR and (_own["cloudflare"] or not cloudflare) and not (router or trace):
        return dict(hit)
    gw = portforward.default_gateway()
    lan = portforward.primary_ip(gw) or ""
    out = {"ip": "", "how": "", "gateway": gw or "", "lan_ip": lan, "error": "", "at": int(now)}
    problems = []
    if _public_v4(lan):
        out["ip"], out["how"] = lan, "interface"
    if not out["ip"]:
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
    _own.update(at=0, cloudflare=False, out=None)


# ---------------------------------------------------------------------------
# The master: what it knows of each node (kept in Server names' state)
# ---------------------------------------------------------------------------
def in_use(cfg):
    """True when Server names on Cloudflare has anything to keep (so asking Cloudflare is fine)."""
    return bool(cfg["names"] or any(h.get("name") for h in cfg["hosts"].values()) or cfg["pending"])


def master_ip(cfg):
    """This panel's own public IPv4: what its names point at, else what it found by itself, else
    Port forwarding's address when that's an IP."""
    if cfg.get("current_ip") and in_use(cfg):
        return cfg["current_ip"]
    found = (cfg.get("master_found") or {}).get("ip")
    if found:
        return found
    try:
        from core import portforward
        addr = portforward.load()["public_address"].strip()
    except Exception:
        return ""
    return addr if _public_v4(addr) else ""


def _same_net(a, b):
    try:
        return ipaddress.ip_network(f"{a}/24", strict=False) == ipaddress.ip_network(f"{b}/24", strict=False)
    except ValueError:
        return False


def differs(cfg, member, ip):
    """True when a node found by itself at ip is on another connection than this panel."""
    mine = master_ip(cfg)
    if mine:
        return ip != mine
    # This panel's address isn't known: a node behind the same router (same gateway and LAN) is at home
    e = cfg["node_ips"].get(member) or {}
    local = cfg.get("master_found") or {}
    same_lan = bool(e.get("gateway")) and e.get("gateway") == local.get("gateway") \
        and _same_net(e.get("lan_ip"), local.get("lan_ip"))
    return not same_lan


def ask(node, cloudflare=False, fresh=False):
    """{ip, how, gateway, lan_ip, error, old}: one node's answer. Never raises."""
    from core import cfnames, cluster_client
    label = node.get("name") or node["id"]
    path = f"/api/cluster/public-ip?cloudflare={int(bool(cloudflare))}" + ("&fresh=1" if fresh else "")
    try:
        got = cluster_client.call_node(node, "GET", path, timeout=20)
    except Exception as e:
        if getattr(e, "status", None) == 404 or getattr(e, "state", None) == "too_old":
            return {"ip": "", "old": True,
                    "error": f"{label} can't find its own address until it's updated to 1.29.1 or later. "
                             "Update it, or type its address."}
        return {"ip": "", "error": f"Couldn't ask {label} for its public address ({str(e)[:120]})."}
    if not isinstance(got, dict):
        return {"ip": "", "error": f"{label} gave no public address."}
    out = {k: got.get(k) if isinstance(got.get(k), str) else "" for k in ("ip", "how", "gateway", "lan_ip", "error")}
    if not out["ip"]:
        out["error"] = (out["error"] or "It couldn't find its public address.")[:400]
        return out
    try:
        out["ip"] = cfnames.clean_public_ip(out["ip"])
    except cfnames.NamesError as e:
        out["ip"], out["error"] = "", str(e)
    return out


def refresh_into(cfg, now=None, fresh=False, nodes=None, asker=None, own_fn=None):
    """Asks every node set to find out by itself for its public address, and this panel for its
    own, writing the answers into cfg (Server names' state; the caller saves it). A node that
    can't answer keeps its last address, with the error kept to show. Returns True when a node's
    effective address changed."""
    from core import cluster
    now = int(now or time.time())
    if cluster.role() != "master":
        return False
    if nodes is None:
        nodes = [n for n in cluster.load_nodes() if n.get("id")]
    cf = in_use(cfg)
    before = {n["id"]: effective(cfg, n["id"]) for n in nodes}
    if fresh:
        forget_own()
    if own_fn or not (cf and cfg.get("current_ip")):     # Server names already knows this panel's address
        try:
            cfg["master_found"] = (own_fn or own)(cloudflare=cf)
        except Exception as e:
            cfg["master_found"] = {"ip": "", "error": str(e)[:400], "at": now}
    asker = asker or ask
    todo = [n for n in nodes if (cfg["hosts"].get(n["id"]) or {}).get("mode", "auto") == "auto"]
    if todo:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as pool:
            answers = dict(zip([n["id"] for n in todo], pool.map(lambda n: asker(n, cf, fresh), todo)))
    else:
        answers = {}
    out = {}
    for n in todo:
        m, got = n["id"], answers[n["id"]]
        old = cfg["node_ips"].get(m) or {}
        ip = got.get("ip") or ""
        h = cfg["hosts"].get(m) or {}
        if ip and old.get("ip") and ip != old["ip"]:
            _log(f"[NAMES] {n.get('name') or m}'s public address changed from {old['ip']} to {ip}"
                 + (f"; {h['name']} follows." if h.get("name") else "."))
        e = {"ip": ip or old.get("ip", ""), "at": now if ip else old.get("at"), "error": got.get("error") or "",
             "how": got.get("how") or (old.get("how", "") if not ip else ""), "asked": now}
        for k in ("gateway", "lan_ip"):
            e[k] = got.get(k) or old.get(k, "")
        out[m] = e
    cfg["node_ips"] = out
    changed = False
    for n in nodes:
        after = effective(cfg, n["id"])
        if after != before.get(n["id"]):
            changed = True
            _log(f"[PORTS] {n.get('name') or n['id']}'s servers are now reached on "
                 + (after or "this panel's public address") + ".")
    return changed


def refresh(fresh=False, **kw):
    """Asks now and keeps the answers. Server names follow at once when anything moved."""
    from core import cfnames
    with cfnames._lock:
        cfg = cfnames.load()
        changed = refresh_into(cfg, fresh=fresh, **kw)
        cfnames._save(cfg)
    if changed or fresh:
        _names_follow()
    return cfg


def effective(cfg, member):
    """The node's own public address when its servers are reached there, or "" when they're
    reached on this panel's address (the same connection, or not known)."""
    from core import cfnames
    if not member or member == "local":
        return ""
    return cfnames.node_ip(cfg, member) if cfnames.node_own(cfg, member) else ""


def view(member, cfg=None):
    """What Port forwarding shows for one node."""
    from core import cfnames
    cfg = cfnames.load() if cfg is None else cfg
    h = cfg["hosts"].get(member) or {}
    found = cfg["node_ips"].get(member) or {}
    return {"mode": h.get("mode") or "auto", "ip": h.get("ip", "") if h.get("mode") == "own" else "",
            "name": h.get("name", ""),
            "found": found.get("ip", ""), "how": found.get("how", ""), "at": found.get("at"),
            "error": found.get("error", ""), "effective": effective(cfg, member), "master_ip": master_ip(cfg)}


def set_mode(node_id, mode, ip="", actor="?"):
    """The admin's choice for one node, from Port forwarding (the same one Settings > Server names
    shows). Keeps the node's host name. Returns view()."""
    from core import cfnames, cluster
    if cluster.role() != "master":
        raise PublicIpError("Only a cluster's master keeps its nodes' addresses.")
    node = next((n for n in cluster.load_nodes() if n.get("id") == node_id), None)
    if not node:
        raise PublicIpError("That node isn't in the cluster.")
    if mode not in MODES:
        raise PublicIpError("Choose how the panel finds the node's address.")
    typed = ""
    if mode == "own":
        try:
            typed = cfnames.clean_public_ip(ip)
        except cfnames.NamesError as e:
            raise PublicIpError(str(e))
        if not typed:
            raise PublicIpError(f"Type {node.get('name') or node_id}'s public address, like 203.0.113.7 "
                                "(on its router's status page, or the VPS provider's).")
    with cfnames._lock:
        cfg = cfnames.load()
        h = dict(cfg["hosts"].get(node_id) or {"name": "", "take_over": False})
        h.update(mode=mode, ip=typed)
        cfg["hosts"][node_id] = h
        if mode == "auto":
            refresh_into(cfg, nodes=[node])
        cfg["updated"], cfg["updated_by"] = int(time.time()), actor
        cfnames._save(cfg)
        out = view(node_id, cfg)
    what = {"auto": "found by itself", "same": "the same as this panel's", "own": typed}[mode]
    _log(f"[PORTS] {actor} set {node.get('name') or node_id}'s public address to {what}.")
    _names_follow()
    return out


def _names_follow():
    """A node's address changed: its names on Cloudflare follow now rather than in 5 minutes."""
    def run():
        try:
            from core import cfnames
            cfnames.tick()
        except Exception:
            pass
    threading.Thread(target=run, daemon=True, name="node-public-ip-names").start()


def tick():
    """The few-minute check, when Server names isn't already asking (it asks on every apply)."""
    try:
        from core import cfnames, cluster
        if cluster.role() != "master" or not cluster.load_nodes():
            return False
        if in_use(cfnames.load()):
            return False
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
        time.sleep(15)
        while True:
            tick()
            time.sleep(CHECK_EVERY)
    threading.Thread(target=run, daemon=True, name="node-public-ip").start()
