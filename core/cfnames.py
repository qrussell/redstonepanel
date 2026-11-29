"""Server names on Cloudflare (1.29): a name per game server, like survival.example.org, that
players type instead of the home's public IP address.

Cloudflare can't proxy Minecraft, so these are DNS-only ("grey cloud") records pointing at the
public IP address; the game ports are still forwarded on the router (Port forwarding). For each
server the panel keeps:

  * an A record, name -> the public IPv4 address,
  * for a Java server on a port other than 25565, an SRV record _minecraft._tcp.<name> -> <name>:port,
    so Java players type just the name (and several Java servers can share one address).
    Bedrock doesn't read SRV records: Bedrock players type the name and the port.

The public address is asked of Cloudflare (https://1.1.1.1/cdn-cgi/trace answers with the address a
request came from) every few minutes, or is one the admin typed. When it changes, the records
follow: a built-in dynamic DNS. It uses the Cloudflare Tunnel card's API token and domain
(Zone · DNS · Edit) and, as there, only ever changes or removes records it made itself.

Only the master (or a panel on its own) does this; a node's servers are named from the master,
which already serves every join page. Names are kept per server key, as join pages are:
"<server>" here, "<node id>/<server>" on a node.
"""
import ipaddress
import json
import os
import threading
import time
import urllib.request

from core import cftunnel
from core.platform import paths

STATE_FILE = os.path.join(paths.DATA_DIR, "cloudflare-names.json")
TRACE_URL = "https://1.1.1.1/cdn-cgi/trace"
CHECK_EVERY = 300
SRV_PREFIX = "_minecraft._tcp."
NAMES_MAX = 100

_lock = threading.RLock()
_loop = {"started": False}


class NamesError(cftunnel.TunnelError):
    """Something to show the admin, as it is."""


# ---------------------------------------------------------------------------
# What the panel remembers
# ---------------------------------------------------------------------------
def _defaults():
    return {"names": {}, "ip_mode": "auto", "ip": "", "current_ip": "", "ip_at": None, "ip_error": "",
            "records": {}, "errors": {}, "last": None, "updated": None, "updated_by": None}


def load():
    out = _defaults()
    try:
        with open(STATE_FILE) as f:
            data = json.load(f)
        if isinstance(data, dict):
            out.update({k: data[k] for k in out if k in data})
    except (OSError, ValueError):
        pass
    out["names"] = {str(k): str(v) for k, v in out["names"].items() if isinstance(v, str) and v} \
        if isinstance(out["names"], dict) else {}
    out["ip_mode"] = out["ip_mode"] if out["ip_mode"] in ("auto", "typed") else "auto"
    for k in ("ip", "current_ip", "ip_error"):
        out[k] = out[k] if isinstance(out[k], str) else ""
    out["records"] = {str(h): r for h, r in out["records"].items() if isinstance(r, dict)} \
        if isinstance(out["records"], dict) else {}
    out["errors"] = out["errors"] if isinstance(out["errors"], dict) else {}
    return out


def _save(cfg):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    tmp = STATE_FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(cfg, f, indent=1)
    os.replace(tmp, STATE_FILE)


def _log(msg):
    cftunnel._log(msg)


# ---------------------------------------------------------------------------
# The public address
# ---------------------------------------------------------------------------
def clean_public_ip(value):
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        raise NamesError("Enter the public address as an IPv4 address, like 203.0.113.7.")
    if ip.version != 4:
        raise NamesError("Enter an IPv4 address. Minecraft players at home almost always reach a server over IPv4.")
    problem = _not_public(str(ip))
    if problem:
        raise NamesError(problem)
    return str(ip)


def _not_public(ip):
    from core import portforward
    kind = portforward.classify(ip)
    if kind == "cgnat":
        return (f"{ip} is a shared address (carrier-grade NAT): your internet provider puts several homes behind "
                "one address, so forwarded ports can't reach this machine and a name pointing at it won't help. "
                "Ask the provider for a public IPv4 address, or use a game tunnel service.")
    if kind == "private":
        return (f"{ip} is a private address: there's another router in front of yours (double NAT). Players "
                "outside can only reach a public address. Put the first router in bridge mode, or forward the "
                "ports on both routers and use the outer one's address.")
    return ""


def _trace(url=TRACE_URL, timeout=8):
    """The address Cloudflare saw this request come from (its /cdn-cgi/trace page)."""
    req = urllib.request.Request(url, headers={"User-Agent": cftunnel._user_agent()})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        text = r.read(4096).decode("utf-8", "replace")
    for line in text.splitlines():
        if line.startswith("ip="):
            return line[3:].strip()
    raise ValueError("no ip= line")


def find_public_ip(cfg=None, trace=None):
    """(address, how) or raises NamesError. Typed wins; otherwise asks Cloudflare."""
    cfg = cfg or load()
    if cfg["ip_mode"] == "typed":
        if not cfg["ip"]:
            raise NamesError("Type the public address, or choose Find it by itself.")
        return cfg["ip"], "typed"
    try:
        ip = str(ipaddress.ip_address((trace or _trace)()))
    except Exception as e:
        raise NamesError(f"The panel couldn't ask Cloudflare for this home's public address ({e}). "
                         "Check this machine reaches the internet, or type the address.")
    if ipaddress.ip_address(ip).version != 4:
        raise NamesError(f"Cloudflare saw this machine come from an IPv6 address ({ip}). Type the home's public "
                         "IPv4 address instead (on the router's status page).")
    problem = _not_public(ip)
    if problem:
        raise NamesError(problem)
    return ip, "cloudflare"


# ---------------------------------------------------------------------------
# Which servers, and what they need
# ---------------------------------------------------------------------------
def servers():
    """[{key, member, name, edition, port, geyser_port}] for every server this panel can name:
    its own, and on a master each node's."""
    from core import cluster, joinpage, manager
    out = []
    for s in manager.list_servers():
        out.append({"key": s["name"], "member": "local", "member_name": "", "name": s["name"],
                    "edition": s.get("edition"), "port": str(s.get("port") or "")})
    if cluster.role() == "master":
        from core import cluster_client
        for node in cluster.load_nodes():
            try:
                got = cluster_client.call_node(node, "GET", "/api/servers", timeout=10)
            except Exception:
                got = None
            for s in got if isinstance(got, list) else []:
                if isinstance(s, dict) and s.get("name"):
                    out.append({"key": joinpage.page_key(node["id"], s["name"]), "member": node["id"],
                                "member_name": node.get("name") or node["id"], "name": s["name"],
                                "edition": s.get("edition"), "port": str(s.get("port") or "")})
    return out


def _details(key, known=None):
    """Edition, game port and Geyser port of one server, from its join-page summary (cached)."""
    from core import joinpage
    try:
        s = joinpage.summary(key)
        return {"edition": s.get("edition"), "port": str(s.get("port") or ""),
                "geyser_port": str(s.get("geyser_port") or "")}
    except Exception:
        k = known or {}
        return {"edition": k.get("edition"), "port": str(k.get("port") or ""), "geyser_port": ""}


def desired(cfg, ip, details, ips=None, clashes=None):
    """The records the panel wants: [{type, name, content | data}] in a fixed order. ips gives
    a server its own address (1.30: a node on another internet connection); a name shared by
    two servers at different addresses can't work, and goes into clashes instead."""
    want, a_hosts = [], {}
    for key, host in sorted(cfg["names"].items(), key=lambda kv: kv[1]):
        d = details.get(key)
        if not d:
            continue
        addr = (ips or {}).get(key) or ip
        if host in a_hosts and a_hosts[host][1] != addr:
            if clashes is not None:
                clashes[host] = (f"{a_hosts[host][0]} and {key} share the name {host} but are reached on different "
                                 f"internet addresses ({a_hosts[host][1]} and {addr}). Give each its own name.")
            want = [w for w in want if (w["name"][len(SRV_PREFIX):] if w["type"] == "SRV" else w["name"]) != host]
            continue
        if host in (clashes or {}):
            continue
        if host not in a_hosts:
            a_hosts[host] = (key, addr)
            want.append({"type": "A", "name": host, "content": addr})
        if d.get("edition") == "Java" and d.get("port") and d["port"] != "25565":
            want.append({"type": "SRV", "name": SRV_PREFIX + host,
                         "data": {"priority": 0, "weight": 5, "port": int(d["port"]), "target": host}})
    return want


def player_address(host, details):
    """What players type, for the join page and the Settings card: {"java", "bedrock"}."""
    out = {"java": "", "bedrock": None}
    if not host or not details:
        return out
    if details.get("edition") == "Java":
        out["java"] = host                               # 25565, or an SRV record for any other port
        if details.get("geyser_port"):
            out["bedrock"] = {"host": host, "port": details["geyser_port"]}
    elif details.get("edition") == "Bedrock":
        out["bedrock"] = {"host": host, "port": details.get("port") or "19132"}
    return out


def join_address(key, s):
    """What players type for a server with a name on Cloudflare whose A record is in place, in
    joinpage.addresses()'s shape; None otherwise. A Java server whose SRV record is missing shows
    name:port, so it still works."""
    if not key:
        return None
    cfg = load()
    host = cfg["names"].get(key, "")
    rec = cfg["records"].get(host) or {} if host else {}
    if not rec.get("a"):
        return None
    d = {"edition": s.get("edition"), "port": str(s.get("port") or ""), "geyser_port": str(s.get("geyser_port") or "")}
    out = dict(player_address(host, d), host=host)
    if d["edition"] == "Java" and d["port"] not in ("", "25565") and not rec.get("srv"):
        out["java"] = f"{host}:{d['port']}"
    return out


# ---------------------------------------------------------------------------
# Saving the admin's choice
# ---------------------------------------------------------------------------
def _tunnel_cfg():
    t = cftunnel.load()
    if not t["token"] or not t["zone_id"]:
        raise NamesError("Add the API token and choose your domain in the Cloudflare Tunnel card first. "
                         "Server names use the same token (Zone · DNS · Edit); no tunnel is needed for them.")
    return t


def clean_names(names, zone, known_keys=None, editions=None, taken=()):
    """{key: name} from the admin's form: names inside the domain, '' to drop one."""
    if not isinstance(names, dict):
        raise NamesError("The names must be a list of servers.")
    if len(names) > NAMES_MAX:
        raise NamesError(f"At most {NAMES_MAX} server names.")
    out, java_on, bedrock_on = {}, {}, {}
    for key, value in names.items():
        key = str(key)
        if known_keys is not None and key not in known_keys:
            continue                          # a server that's gone: its name is dropped
        host = cftunnel.clean_host(value, zone, "server")
        if not host:
            continue
        if host == zone:
            raise NamesError(f"Use a name inside {zone}, like survival.{zone}, so the domain itself stays free.")
        if host.startswith("_"):
            raise NamesError(f"'{host}' can't start with an underscore.")
        if host in taken:
            raise NamesError(f"{host} is the panel's or the join pages' name on the tunnel. Choose another one.")
        edition = (editions or {}).get(key)
        seen = java_on if edition == "Java" else bedrock_on if edition == "Bedrock" else None
        if seen is not None:
            if host in seen:
                raise NamesError(f"{seen[host]} and {key} are both {edition} servers named {host}. Each {edition} "
                                 "server needs its own name (a Java and a Bedrock server may share one).")
            seen[host] = key
        out[key] = host
    return out


def save(new, actor="?"):
    """Admin's change from Panel Settings -> Server names. Returns public()."""
    cftunnel._refuse_on_node()
    t = _tunnel_cfg()
    with _lock:
        cfg = load()
        if "ip_mode" in new:
            if new["ip_mode"] not in ("auto", "typed"):
                raise NamesError("Choose how the panel finds the public address.")
            cfg["ip_mode"] = new["ip_mode"]
        if "ip" in new:
            cfg["ip"] = clean_public_ip(new["ip"])
        if cfg["ip_mode"] == "typed" and not cfg["ip"]:
            raise NamesError("Type the public address, or choose Find it by itself.")
        if "names" in new:
            listed = servers()
            cfg["names"] = clean_names(new["names"], t["zone"], {s["key"] for s in listed},
                                       {s["key"]: s["edition"] for s in listed},
                                       taken={h for h in (t["panel_host"], t["join_host"]) if h})
        cfg["updated"], cfg["updated_by"] = int(time.time()), actor
        _save(cfg)
    _log(f"[NAMES] {actor} changed the server names on Cloudflare: "
         + (", ".join(f"{k} = {h}" for k, h in sorted(cfg["names"].items())) or "none") + ".")
    apply(actor)
    return public()


# ---------------------------------------------------------------------------
# Bringing Cloudflare in step
# ---------------------------------------------------------------------------
def _same(rec, want):
    if rec.get("type") != want["type"] or rec.get("proxied"):
        return False
    if want["type"] == "A":
        return str(rec.get("content") or "") == want["content"]
    d = rec.get("data") or {}
    return all(str(d.get(k)) == str(v) for k, v in want["data"].items())


def _ensure(token, zone_id, want, made_ids):
    """Creates or updates one record. Returns its id. Raises NamesError when someone else's record
    is in the way."""
    found = cftunnel.api("GET", f"/zones/{zone_id}/dns_records", token=token,
                         query={"name": want["name"], "type": want["type"]}) or []
    body = dict(want, ttl=60 if want["type"] == "A" else 1, comment=cftunnel.DNS_COMMENT)
    if want["type"] == "A":
        body["proxied"] = False
    others = []
    for r in found:
        if not isinstance(r, dict):
            continue
        if r.get("id") in made_ids:
            if not _same(r, want):
                cftunnel.api("PATCH", f"/zones/{zone_id}/dns_records/{r['id']}", token=token, body=body)
            return r["id"]
        others.append(r)
    if others:
        r = others[0]
        what = r.get("content") or (r.get("data") or {}).get("target") or ""
        raise NamesError(f"{want['name']} already has {'an' if r.get('type') in ('A', 'AAAA', 'MX') else 'a'} {r.get('type')} record ({str(what)[:60]}) that the panel "
                         "didn't make. Delete it in Cloudflare, or choose another name.")
    if want["type"] == "A":
        # A CNAME (a tunnel name, say) on the same name would refuse the A record: say so plainly
        clash = cftunnel.api("GET", f"/zones/{zone_id}/dns_records", token=token,
                             query={"name": want["name"], "type": "CNAME"}) or []
        if clash:
            raise NamesError(f"{want['name']} is already a CNAME in Cloudflare (perhaps a tunnel name). "
                             "Choose another name for the server.")
    r = cftunnel.api("POST", f"/zones/{zone_id}/dns_records", token=token, body=body)
    return (r or {}).get("id")


def apply(actor="the panel", trace=None):
    """Makes Cloudflare's records match the names and the public address. Records for one name
    that can't be made don't stop the others; their errors are kept for the card. Returns public()."""
    with _lock:
        cfg = load()
        t = cftunnel.load()
        now = int(time.time())
        if not cfg["names"] and not cfg["records"]:
            return public()
        if not t["token"] or not t["zone_id"]:
            cfg["last"] = {"ok": False, "at": now, "error": "The Cloudflare API token or domain is gone."}
            _save(cfg)
            raise NamesError(cfg["last"]["error"])
        token, zone_id = t["token"], t["zone_id"]
        ip = None
        if cfg["names"]:
            try:
                ip, how = find_public_ip(cfg, trace)
                cfg["ip_error"] = ""
            except NamesError as e:
                cfg["ip_error"] = str(e)
                cfg["last"] = {"ok": False, "at": now, "error": str(e)}
                _save(cfg)
                raise
            if ip != cfg["current_ip"] and cfg["current_ip"]:
                _log(f"[NAMES] The public address changed from {cfg['current_ip']} to {ip}; the server names follow.")
            cfg["current_ip"], cfg["ip_at"] = ip, now
        listed = {s["key"]: s for s in servers()} if cfg["names"] else {}
        details = {k: _details(k, listed.get(k)) for k in cfg["names"] if k in listed}
        clashes = {}
        want = desired(cfg, ip, details, node_ips(listed, cfg["names"], ip), clashes) if ip else []
        made = {i for r in cfg["records"].values() for i in (r.get("a"), r.get("srv")) if i}
        records, errors = {}, dict(clashes)
        for w in want:
            host = w["name"][len(SRV_PREFIX):] if w["type"] == "SRV" else w["name"]
            if host in errors:
                continue
            try:
                rid = _ensure(token, zone_id, w, made)
            except cftunnel.TunnelError as e:
                errors[host] = str(e)
                continue
            rec = records.setdefault(host, {})
            rec["a" if w["type"] == "A" else "srv"] = rid
            if w["type"] == "SRV":
                rec["srv_port"] = w["data"]["port"]
        keep = {i for r in records.values() for i in (r.get("a"), r.get("srv")) if i}
        failed = []
        for host, r in cfg["records"].items():
            for kind in ("a", "srv"):
                rid = r.get(kind)
                if rid and rid not in keep:
                    if host in errors and kind == "a":
                        continue                     # keep the old record while the new one can't be made
                    try:
                        cftunnel._dns_delete(token, zone_id, rid)
                        _log(f"[NAMES] Removed the {kind.upper()} record for {host}.")
                    except cftunnel.TunnelError as e:
                        failed.append(str(e))
                        records.setdefault(host, {})[kind] = rid
        cfg["records"], cfg["errors"] = records, errors
        problems = list(errors.values()) + failed
        cfg["last"] = {"ok": not problems, "at": now, "by": actor, "error": "; ".join(problems)[:400] if problems else ""}
        _save(cfg)
    return public()


def node_ips(listed, names=None, mine=None):
    """{key: address} for named servers on a node with its own internet address (core/publicip.py)."""
    out = {}
    try:
        from core import publicip
        state = publicip.load()
        for key, s in listed.items():
            if names is not None and key not in names:
                continue
            if s.get("member") not in (None, "", "local"):
                ip = publicip.effective(s["member"], state, mine)
                if ip:
                    out[key] = ip
    except Exception:
        pass
    return out


def remove_all(actor="?"):
    """Removes every record the panel made and forgets the names (Cloudflare Tunnel card's
    Forget token, or the admin's Remove all names)."""
    with _lock:
        cfg = load()
        cfg["names"] = {}
        _save(cfg)
    out = apply(actor)
    if load()["records"]:
        raise NamesError("Some server names couldn't be removed from Cloudflare: " + (load()["last"] or {}).get("error", ""))
    _log(f"[NAMES] {actor} removed every server name from Cloudflare.")
    return out


def check_now(actor="?"):
    cftunnel._refuse_on_node()
    return apply(actor)


def tick(trace=None):
    """The few-minute check: follows a new public address and servers whose port changed. Never raises."""
    try:
        cfg = load()
        if not cfg["names"] and not cfg["records"]:
            return False
        from core import cluster
        if cluster.role() == "node":
            return False
        apply("the panel", trace)
        return True
    except Exception as e:
        _log(f"[NAMES] Couldn't bring the server names up to date: {e}")
        return False


def start_loop():
    if _loop["started"]:
        return
    _loop["started"] = True

    def run():
        time.sleep(20)
        while True:
            tick()
            time.sleep(CHECK_EVERY)
    threading.Thread(target=run, daemon=True, name="cloudflare-names").start()


# ---------------------------------------------------------------------------
# What the card shows
# ---------------------------------------------------------------------------
def public():
    from core import cluster
    cfg = load()
    t = cftunnel.load()
    role = cluster.role()
    out = {"cluster_role": role, "ready": bool(t["token"] and t["zone_id"]), "zone": t["zone"],
           "ip_mode": cfg["ip_mode"], "ip": cfg["ip"], "current_ip": cfg["current_ip"], "ip_at": cfg["ip_at"],
           "ip_error": cfg["ip_error"], "last": cfg["last"], "updated": cfg["updated"], "updated_by": cfg["updated_by"],
           "check_every": CHECK_EVERY, "servers": []}
    if role == "node":
        return out
    try:
        listed = servers()
    except Exception:
        listed = []
    own_ips = node_ips({s["key"]: s for s in listed}, mine=cfg["current_ip"] if cfg["names"] else None)
    for s in listed:
        host = cfg["names"].get(s["key"], "")
        rec = cfg["records"].get(host) or {}
        d = {"edition": s["edition"], "port": s["port"], "geyser_port": ""}
        if host:
            d = _details(s["key"], s)
        out["servers"].append({"key": s["key"], "name": s["name"], "member_name": s["member_name"],
                               "edition": s["edition"], "port": d.get("port") or s["port"], "host": host,
                               "label": host[:-len(t["zone"]) - 1] if host and t["zone"] and host.endswith("." + t["zone"]) else host,
                               "live": bool(rec.get("a")), "srv": bool(rec.get("srv")),
                               "ip": own_ips.get(s["key"]) or cfg["current_ip"], "own_ip": s["key"] in own_ips,
                               "error": cfg["errors"].get(host, ""), "players": player_address(host, d)})
    return out
