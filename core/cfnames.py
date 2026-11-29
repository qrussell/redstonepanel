"""Server names on Cloudflare (1.29, host names 1.29.1): a host name for each machine, like
minecraft.example.org, that players type with the server's port instead of the public IP address,
and, if the admin wants, a name per game server, like survival.example.org.

Cloudflare can't proxy Minecraft, so these are DNS-only ("grey cloud") records pointing at the
public IP address; the game ports are still forwarded on the router (Port forwarding). The panel
keeps:

  * for each host name, an A record -> the machine's public IPv4 address. If the admin made that
    record by hand, the panel leaves it alone (or keeps it up to date when they let it, and never
    deletes it),
  * for each server name, a CNAME -> its machine's host name (an A record, as in 1.29.0, when the
    machine has no host name),
  * for a Java server with a name on a port other than 25565, an SRV record _minecraft._tcp.<name>
    -> host name:port, so Java players type just the name. Bedrock doesn't read SRV records:
    Bedrock players type the name and the port.

A node behind the same router as the master uses the master's host name; a node with its own
public address (a VPS) has its own host name and typed address.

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
    return {"names": {}, "hosts": {}, "host_state": {}, "adopted": [], "node_ips": {}, "pending": {}, "ip_mode": "auto", "ip": "", "current_ip": "", "ip_at": None, "ip_error": "",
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
    hosts = {}
    for m, h in (out["hosts"] if isinstance(out["hosts"], dict) else {}).items():
        if isinstance(h, dict):
            mode = h.get("mode")
            if m == "local":
                mode = "own"
            elif mode not in ("auto", "same", "own"):
                mode = "auto"
            hosts[str(m)] = {"name": h["name"] if isinstance(h.get("name"), str) else "",
                             "mode": mode,
                             "ip": h["ip"] if isinstance(h.get("ip"), str) else "",
                             "take_over": bool(h.get("take_over"))}
    out["hosts"] = hosts
    out["host_state"] = {str(m): v for m, v in out["host_state"].items() if isinstance(v, dict)} \
        if isinstance(out["host_state"], dict) else {}
    out["pending"] = {str(j): p for j, p in out["pending"].items()
                      if isinstance(p, dict) and isinstance(p.get("name"), str) and isinstance(p.get("expires"), int)} \
        if isinstance(out["pending"], dict) else {}
    out["node_ips"] = {str(m): v for m, v in out["node_ips"].items() if isinstance(v, dict)} \
        if isinstance(out["node_ips"], dict) else {}
    out["adopted"] = [str(i) for i in out["adopted"] if isinstance(i, str)] if isinstance(out["adopted"], list) else []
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


_own = {"at": 0, "out": None}
OWN_CACHE = 60


def own_public_ip(trace=None):
    """{"ip", "error"}: this machine's public IPv4 address as Cloudflare sees it. A node answers
    this for the master (GET /api/cluster/public-ip); kept a minute."""
    now = time.time()
    if _own["out"] and now - _own["at"] < OWN_CACHE and not trace:
        return dict(_own["out"])
    try:
        out = {"ip": find_public_ip({"ip_mode": "auto", "ip": ""}, trace)[0], "error": ""}
    except NamesError as e:
        out = {"ip": "", "error": str(e)}
    _own.update(at=now, out=out)
    return dict(out)


def ask_node_ip(node):
    """(ip, error) from a node with its own public address. A node older than 1.29.1 can't say."""
    from core import cluster_client
    try:
        got = cluster_client.call_node(node, "GET", "/api/cluster/public-ip", timeout=20)
    except Exception as e:
        text = str(e)
        if getattr(e, "status", None) == 404:
            return "", (f"{node.get('name') or node['id']} can't find its own address until it's updated to "
                        "1.29.1 or later. Update it, or type its address.")
        return "", f"Couldn't ask {node.get('name') or node['id']} for its public address ({text[:120]})."
    if not isinstance(got, dict):
        return "", f"{node.get('name') or node['id']} gave no public address."
    ip = str(got.get("ip") or "")
    if not ip:
        return "", str(got.get("error") or "It couldn't find its public address.")[:400]
    try:
        return clean_public_ip(ip), ""
    except NamesError as e:
        return "", str(e)


def _refresh_node_ips(cfg, now):
    """Asks every node set to find out by itself (the default) for its public address: the same as
    this panel's means it's behind the same router, another one means it needs its own host name.
    A node that can't answer keeps its last address, with the error shown."""
    from core import cluster
    nodes = {n["id"]: n for n in cluster.load_nodes() if n.get("id")} if cluster.role() == "master" else {}
    out = {}
    for m in nodes:
        h = cfg["hosts"].get(m) or {"mode": "auto", "name": ""}
        if h.get("mode", "auto") != "auto":
            continue
        old = cfg["node_ips"].get(m) or {}
        ip, error = ask_node_ip(nodes[m])
        if ip and old.get("ip") and ip != old["ip"]:
            _log(f"[NAMES] {nodes[m].get('name') or m}'s public address changed from {old['ip']} to {ip}"
                 + (f"; {h['name']} follows." if h.get("name") else "."))
        out[m] = {"ip": ip or old.get("ip", ""), "at": now if ip else old.get("at"), "error": error}
    cfg["node_ips"] = out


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


def node_ip(cfg, member):
    """A node's own public address: typed ("own"), or found by the node itself ("auto"); '' when
    it's unknown or the node is set to Same address as this panel."""
    h = cfg["hosts"].get(member) or {"mode": "auto"}
    if h.get("mode") == "own":
        return h.get("ip") or ""
    if h.get("mode", "auto") == "auto":
        return (cfg["node_ips"].get(member) or {}).get("ip") or ""
    return ""


def node_own(cfg, member):
    """True when a node is on another public address than this panel (a VPS, another house), so
    its servers need their own host name and DNS record."""
    if member == "local":
        return False
    ip = node_ip(cfg, member)
    return bool(ip) and ((cfg["hosts"].get(member) or {}).get("mode") == "own" or ip != cfg.get("current_ip"))


def owner(cfg, member):
    """Whose host name a member's servers use: a node on its own public address its own (with no
    name yet, they show the node's address, never the master's), every other machine this
    panel's ("local")."""
    return member if node_own(cfg, member) else "local"


def host_for(cfg, member):
    """The host name a member's servers are reached at, or ''."""
    return (cfg["hosts"].get(owner(cfg, member)) or {}).get("name", "")


def host_live(cfg, member):
    """True when the host name of a member's servers is in Cloudflare and points at the right place."""
    o = owner(cfg, member)
    name = (cfg["hosts"].get(o) or {}).get("name", "")
    st = cfg["host_state"].get(o) or {}
    return bool(name) and st.get("name") == name and st.get("status") in ("made", "adopted", "yours")


def member_ips(cfg, local_ip):
    """{member: public IPv4}: this panel's found or typed address; a node with its own address the
    one it found itself (asked every few minutes) or the typed one; every other node this panel's."""
    out = {"local": local_ip}
    for m in set(cfg["hosts"]) | set(cfg["node_ips"]):
        if m != "local":
            out[m] = node_ip(cfg, m) if node_own(cfg, m) else local_ip
    return out


def desired(cfg, ip, details):
    """The records the panel wants: [{type, name, content | data, role, member}] in a fixed order.
    ip is this panel's public address, or {member: address}. Host names get an A record; a
    server's own name is a CNAME to its host name (one record follows the address), or, with no
    host name, an A record as in 1.29.0. Java servers on other ports get an SRV record."""
    ips = ip if isinstance(ip, dict) else member_ips(cfg, ip)
    want, seen = [], set()
    for m, h in sorted(cfg["hosts"].items()):
        name = h.get("name")
        if not name or owner(cfg, m) != m or not ips.get(m) or name in seen:
            continue
        seen.add(name)
        want.append({"type": "A", "name": name, "content": ips[m], "role": "host", "member": m})
    for key, host in sorted(cfg["names"].items(), key=lambda kv: kv[1]):
        d = details.get(key)
        if not d:
            continue
        member = joinpage_member(key)
        target = host_for(cfg, member)
        if host not in seen:
            seen.add(host)
            if target:
                want.append({"type": "CNAME", "name": host, "content": target, "role": "server", "member": member})
            elif ips.get(member):
                want.append({"type": "A", "name": host, "content": ips[member], "role": "server", "member": member})
            else:
                continue
        if d.get("edition") == "Java" and d.get("port") and d["port"] != "25565":
            want.append({"type": "SRV", "name": SRV_PREFIX + host, "role": "server", "member": member,
                         "data": {"priority": 0, "weight": 5, "port": int(d["port"]), "target": target or host}})
    return want


def joinpage_member(key):
    member, sep, _ = str(key).rpartition("/")
    return member if sep else "local"


def player_address(host, details):
    """What players type at a server's own name: {"java", "bedrock"}."""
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


def host_address(host, details):
    """What players type at the host name, with the server's port: {"java", "bedrock"}."""
    out = {"java": "", "bedrock": None}
    if not host or not details:
        return out
    port = str(details.get("port") or "")
    if details.get("edition") == "Java":
        out["java"] = host if port in ("", "25565") else f"{host}:{port}"
        if details.get("geyser_port"):
            out["bedrock"] = {"host": host, "port": details["geyser_port"]}
    elif details.get("edition") == "Bedrock":
        out["bedrock"] = {"host": host, "port": port or "19132"}
    return out


def _name_live(cfg, host):
    rec = cfg["records"].get(host) or {} if host else {}
    return bool(rec.get("a") or rec.get("cname"))


def join_address(key, s):
    """What players type for a server, in joinpage.addresses()'s shape, when Cloudflare has a name
    for it: its own name, else its host name with the port. None otherwise. A Java server whose SRV
    record is missing shows name:port, so it still works."""
    if not key:
        return None
    cfg = load()
    d = {"edition": s.get("edition"), "port": str(s.get("port") or ""), "geyser_port": str(s.get("geyser_port") or "")}
    host = cfg["names"].get(key, "")
    if _name_live(cfg, host):
        out = dict(player_address(host, d), host=host)
        if d["edition"] == "Java" and d["port"] not in ("", "25565") and not cfg["records"][host].get("srv"):
            out["java"] = f"{host}:{d['port']}"
        return out
    member = joinpage_member(key)
    if host_live(cfg, member):
        target = host_for(cfg, member)
        return dict(host_address(target, d), host=target)
    if node_own(cfg, member) and not host_for(cfg, member):
        ip = node_ip(cfg, member)             # a node on another address with no name yet: its own address,
        return dict(host_address(ip, d), host=ip)   # never the master's
    return None

# ---------------------------------------------------------------------------
# Saving the admin's choice
# ---------------------------------------------------------------------------
def _tunnel_cfg():
    t = cftunnel.load()
    if not t["token"] or not t["zone_id"]:
        raise NamesError("Add the API token and choose your domain in the Cloudflare Tunnel card first. "
                         "Server names use the same token (Zone · DNS · Edit); no tunnel is needed for them.")
    return t


def clean_names(names, zone, known_keys=None, editions=None, taken=(), host_names=None):
    """{key: name} from the admin's form: names inside the domain, '' to drop one."""
    if not isinstance(names, dict):
        raise NamesError("The names must be a list of servers.")
    if len(names) > NAMES_MAX:
        raise NamesError(f"At most {NAMES_MAX} server names.")
    out, java_on, bedrock_on, member_of = {}, {}, {}, {}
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
        if host in (host_names or {}):
            raise NamesError(f"{host} is the host name of {host_names[host]}: its servers already use it, with "
                             "their port. Leave the server's own name empty, or choose another one.")
        member = joinpage_member(key)
        if member_of.setdefault(host, member) != member:
            raise NamesError(f"{host} is given to servers on two different machines. Each machine's servers need "
                             "their own names.")
        edition = (editions or {}).get(key)
        seen = java_on if edition == "Java" else bedrock_on if edition == "Bedrock" else None
        if seen is not None:
            if host in seen:
                raise NamesError(f"{seen[host]} and {key} are both {edition} servers named {host}. Each {edition} "
                                 "server needs its own name (a Java and a Bedrock server may share one).")
            seen[host] = key
        out[key] = host
    return out


def _node_names():
    from core import cluster
    if cluster.role() != "master":
        return {}
    return {n["id"]: n.get("name") or n["id"] for n in cluster.load_nodes() if n.get("id")}


def clean_hosts(hosts, zone, old=None, nodes=None, taken=()):
    """{member: {name, mode, ip, take_over}} from the admin's form. 'local' is this panel; a node is
    "auto" (it says its public address: this panel's means it shares this panel's host name,
    another one means it uses its own name), "same" (always this panel's) or "own" (a typed
    address and its own name)."""
    if not isinstance(hosts, dict):
        raise NamesError("The host names must be a list of machines.")
    nodes = nodes or {}
    out = {m: dict(h) for m, h in (old or {}).items() if m == "local" or m in nodes}
    used = {}
    for m, h in hosts.items():
        m = str(m)
        if m != "local" and m not in nodes:
            continue
        if not isinstance(h, dict):
            raise NamesError("Each machine's host name must be a form.")
        label = "this panel" if m == "local" else nodes[m]
        mode = "own" if m == "local" else (h.get("mode") if h.get("mode") in ("auto", "same", "own") else "auto")
        name = cftunnel.clean_host(h.get("name"), zone, "host") if mode != "same" else ""
        if name.startswith("_"):
            raise NamesError(f"'{name}' can't start with an underscore.")
        if name in taken:
            raise NamesError(f"{name} is the panel's or the join pages' name on the tunnel. Choose another one "
                             "for the game servers.")
        ip = ""
        if m != "local" and mode == "own":
            if not name:
                raise NamesError(f"Type a host name for {label}, or choose Find out by itself.")
            ip = clean_public_ip(h.get("ip"))
            if not ip:
                raise NamesError(f"Type {label}'s public address (its VPS or router's IPv4 address), "
                                 "or choose Find out by itself.")
        out[m] = {"name": name, "mode": mode, "ip": ip, "take_over": bool(h.get("take_over"))}
    for m, h in sorted(out.items()):
        if h.get("name") and h.get("mode") != "same":
            label = "this panel" if m == "local" else nodes.get(m, m)
            if h["name"] in used:
                raise NamesError(f"{used[h['name']]} and {label} have the same host name. Each machine on its "
                                 "own public address needs its own; a node behind this panel's router needs none.")
            used[h["name"]] = label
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
        taken = {h for h in (t["panel_host"], t["join_host"]) if h}
        nodes = _node_names()
        if "hosts" in new:
            cfg["hosts"] = clean_hosts(new["hosts"], t["zone"], cfg["hosts"], nodes, taken)
        host_names = {h["name"]: ("this panel" if m == "local" else nodes.get(m, m))
                      for m, h in cfg["hosts"].items() if h.get("name") and h.get("mode") != "same"}
        if "names" in new or "hosts" in new:
            listed = servers()
            cfg["names"] = clean_names(new.get("names", cfg["names"]), t["zone"], {s["key"] for s in listed},
                                       {s["key"]: s["edition"] for s in listed}, taken=taken, host_names=host_names)
        cfg["updated"], cfg["updated_by"] = int(time.time()), actor
        _save(cfg)
    _log(f"[NAMES] {actor} changed the names on Cloudflare: hosts "
         + (", ".join(f"{m} = {h}" for h, m in sorted(host_names.items())) or "none") + "; servers "
         + (", ".join(f"{k} = {h}" for k, h in sorted(cfg["names"].items())) or "none") + ".")
    apply(actor)
    return public()


# ---------------------------------------------------------------------------
# Bringing Cloudflare in step
# ---------------------------------------------------------------------------
def _same(rec, want):
    if rec.get("type") != want["type"] or rec.get("proxied"):
        return False
    if want["type"] in ("A", "CNAME"):
        return str(rec.get("content") or "").rstrip(".").lower() == want["content"].lower()
    d = rec.get("data") or {}
    return all(str(d.get(k)) == str(v) for k, v in want["data"].items())


ADDRESS_TYPES = ("A", "AAAA", "CNAME")


def _body(want):
    body = {k: want[k] for k in ("type", "name", "content", "data") if k in want}
    body.update(ttl=60 if want["type"] in ("A", "CNAME") else 1, comment=cftunnel.DNS_COMMENT)
    if want["type"] in ("A", "CNAME"):
        body["proxied"] = False
    return body


def _ensure(token, zone_id, want, made_ids, take_over=False):
    """Creates or updates one record. Returns (id, status): status "made", "adopted" (the admin's
    own host record, which they let the panel keep up to date) or "yours" (theirs, already pointing
    at the right address, so left alone: id None). Raises NamesError when someone else's record is
    in the way."""
    found = [r for r in cftunnel.api("GET", f"/zones/{zone_id}/dns_records", token=token,
                                     query={"name": want["name"]}) or [] if isinstance(r, dict)]
    kinds = ADDRESS_TYPES if want["type"] in ADDRESS_TYPES else (want["type"],)
    found = [r for r in found if r.get("type") in kinds]
    body = _body(want)
    mine = [r for r in found if r.get("id") in made_ids]
    others = [r for r in found if r.get("id") not in made_ids]
    for r in mine:
        if r.get("type") == want["type"] and not others:
            if not _same(r, want):
                cftunnel.api("PATCH", f"/zones/{zone_id}/dns_records/{r['id']}", token=token, body=body)
            return r["id"], "made"
    if others:
        r = others[0]
        what = str(r.get("content") or (r.get("data") or {}).get("target") or "")[:60]
        if want.get("role") == "host" and r.get("type") == "A" and len(others) == 1:
            if take_over:
                cftunnel.api("PATCH", f"/zones/{zone_id}/dns_records/{r['id']}", token=token, body=body)
                for old in mine:
                    cftunnel._dns_delete(token, zone_id, old["id"])
                return r["id"], "adopted"
            if not r.get("proxied") and what == want["content"]:
                return None, "yours"
            raise NamesError(f"{want['name']} is your own record and points at {what}"
                             f"{' through Cloudflare (orange cloud), which games can’t use' if r.get('proxied') else ''}, "
                             f"not this host's public address {want['content']}. Turn on Let the panel keep it up to date, "
                             "or change it in Cloudflare.")
        if r.get("type") == "CNAME" and want["type"] != "CNAME":
            raise NamesError(f"{want['name']} is already a CNAME in Cloudflare (perhaps a tunnel name). "
                             "Choose another name.")
        raise NamesError(f"{want['name']} already has {'an' if r.get('type') in ('A', 'AAAA', 'MX') else 'a'} "
                         f"{r.get('type')} record ({what}) that the panel didn't make. Delete it in Cloudflare, "
                         "or choose another name.")
    for r in mine:                          # an A record becoming a CNAME (1.29.0 names), or back
        cftunnel._dns_delete(token, zone_id, r["id"])
    r = cftunnel.api("POST", f"/zones/{zone_id}/dns_records", token=token, body=body)
    return (r or {}).get("id"), "made"


KINDS = {"A": "a", "CNAME": "cname", "SRV": "srv"}


def _members():
    """'local', and on a master each node's id."""
    from core import cluster
    if cluster.role() != "master":
        return {"local"}
    return {"local"} | {n["id"] for n in cluster.load_nodes() if n.get("id")}


def apply(actor="the panel", trace=None):
    """Makes Cloudflare's records match the host names, the server names and the public address.
    Records for one name that can't be made don't stop the others; their errors are kept for the
    card. Returns public()."""
    with _lock:
        cfg = load()
        t = cftunnel.load()
        now = int(time.time())
        hosts = {m: h for m, h in cfg["hosts"].items() if h.get("name")}
        if not cfg["names"] and not cfg["records"] and not hosts and not cfg["host_state"] and not cfg["pending"]:
            return public()
        if not t["token"] or not t["zone_id"]:
            cfg["last"] = {"ok": False, "at": now, "error": "The Cloudflare API token or domain is gone."}
            _save(cfg)
            raise NamesError(cfg["last"]["error"])
        token, zone_id = t["token"], t["zone_id"]
        members = _members()
        cfg["hosts"] = {m: h for m, h in cfg["hosts"].items() if m in members}
        ip = None
        if cfg["names"] or cfg["hosts"]:
            try:
                ip, how = find_public_ip(cfg, trace)
                cfg["ip_error"] = ""
            except NamesError as e:
                cfg["ip_error"] = str(e)
                cfg["last"] = {"ok": False, "at": now, "error": str(e)}
                _save(cfg)
                raise
            if ip != cfg["current_ip"] and cfg["current_ip"]:
                _log(f"[NAMES] The public address changed from {cfg['current_ip']} to {ip}; the names follow.")
            cfg["current_ip"], cfg["ip_at"] = ip, now
        _refresh_node_ips(cfg, now)
        listed = {s["key"]: s for s in servers()} if cfg["names"] else {}
        details = {k: _details(k, listed.get(k)) for k in cfg["names"] if k in listed}
        want = desired(cfg, ip, details) if ip else []
        made = {i for r in cfg["records"].values() for i in (r.get("a"), r.get("cname"), r.get("srv")) if i}
        adopted = set(cfg["adopted"])
        records, errors, host_state = {}, {}, {}
        for w in want:
            name = w["name"][len(SRV_PREFIX):] if w["type"] == "SRV" else w["name"]
            if name in errors:
                continue
            take_over = w.get("role") == "host" and bool((cfg["hosts"].get(w["member"]) or {}).get("take_over"))
            mine = made if take_over or w.get("role") != "host" else made - adopted
            try:
                rid, status = _ensure(token, zone_id, w, mine, take_over)
            except cftunnel.TunnelError as e:
                errors[name] = str(e)
                if w.get("role") == "host":
                    host_state[w["member"]] = {"name": name, "status": "error", "error": str(e), "ip": w["content"]}
                continue
            if w.get("role") == "host":
                host_state[w["member"]] = {"name": name, "status": status, "error": "", "ip": w["content"]}
                if status == "adopted" and rid not in adopted:
                    adopted.add(rid)
                    _log(f"[NAMES] {actor} let the panel keep {name} up to date (the admin's own record).")
            if rid:
                rec = records.setdefault(name, {})
                rec[KINDS[w["type"]]] = rid
                if w["type"] == "SRV":
                    rec["srv_port"] = w["data"]["port"]
        cfg["pending"] = _live_pending(cfg, now)
        for p in cfg["pending"].values():          # names made for nodes about to join (join codes)
            if p["name"] not in records and cfg["records"].get(p["name"]):
                records[p["name"]] = cfg["records"][p["name"]]
        keep = {i for r in records.values() for i in (r.get("a"), r.get("cname"), r.get("srv")) if i}
        failed = []
        for name, r in cfg["records"].items():
            for kind in ("a", "cname", "srv"):
                rid = r.get(kind)
                if not rid or rid in keep:
                    continue
                if name in errors and kind != "srv":
                    records.setdefault(name, {})[kind] = rid     # keep the old record while the new one can't be made
                    keep.add(rid)
                    continue
                if rid in adopted:                               # the admin's own record: left in place, forgotten
                    adopted.discard(rid)
                    _log(f"[NAMES] The panel no longer keeps {name} up to date; the record stays in Cloudflare.")
                    continue
                try:
                    cftunnel._dns_delete(token, zone_id, rid)
                    _log(f"[NAMES] Removed the {kind.upper()} record for {name}.")
                except cftunnel.TunnelError as e:
                    failed.append(str(e))
                    records.setdefault(name, {})[kind] = rid
                    keep.add(rid)
        for m in cfg["node_ips"]:
            if node_own(cfg, m) and not (cfg["hosts"].get(m) or {}).get("name"):
                ip_m = node_ip(cfg, m)
                host_state[m] = {"name": "", "status": "needs_name", "ip": ip_m,
                                 "error": f"This node's public address is {ip_m}, not this panel's: give it a host "
                                          "name so its servers have the right address."}
                errors[m + "#name"] = host_state[m]["error"]
        for m, got in cfg["node_ips"].items():
            h = cfg["hosts"].get(m) or {}
            if got.get("error") and h.get("name"):
                if m not in host_state or not got.get("ip"):
                    host_state[m] = {"name": h["name"], "status": "error", "error": got["error"], "ip": got.get("ip", "")}
                else:
                    host_state[m]["error"] = got["error"] + " Its last address is kept."
                errors.setdefault(h["name"] + "#ip", got["error"])
        cfg["records"], cfg["errors"], cfg["host_state"] = records, errors, host_state
        cfg["adopted"] = sorted(adopted & keep)
        problems = list(errors.values()) + failed
        cfg["last"] = {"ok": not problems, "at": now, "by": actor, "error": "; ".join(problems)[:400] if problems else ""}
        _save(cfg)
    return public()

# ---------------------------------------------------------------------------
# A node on another network, named before it joins (1.29.1)
# ---------------------------------------------------------------------------
def _live_pending(cfg, now):
    """The names made for join codes that are still waiting."""
    try:
        from core import cluster
        live = {j["id"] for j in cluster.list_joins()}
    except Exception:
        live = set(cfg["pending"])
    return {j: p for j, p in cfg["pending"].items() if p.get("expires", 0) > now and j in live}


def prepare_node(join_id, value, ip, expires, actor="?"):
    """With a join code for a node on another network (a VPS): makes its host name now, pointing at
    the address the admin typed, so the node can get its own certificate for that name before it
    joins (the master reaches such a node by name). Returns {"name", "ip", "status"}."""
    cftunnel._refuse_on_node()
    t = _tunnel_cfg()
    with _lock:
        cfg = load()
        name = cftunnel.clean_host(value, t["zone"], "host")
        if not name:
            raise NamesError("Type the node's host name, like vps1.")
        if name.startswith("_"):
            raise NamesError(f"'{name}' can't start with an underscore.")
        ip = clean_public_ip(ip)
        if not ip:
            raise NamesError("Type the node's public address (its VPS's IPv4 address).")
        nodes = _node_names()
        used = {h["name"]: ("this panel" if m == "local" else nodes.get(m, m)) for m, h in cfg["hosts"].items() if h.get("name")}
        used.update({p["name"]: "a node that hasn't joined yet" for p in _live_pending(cfg, int(time.time())).values()})
        if name in used:
            raise NamesError(f"{name} is already the host name of {used[name]}.")
        if name in cfg["names"].values():
            raise NamesError(f"{name} is already a game server's name.")
        if name in {h for h in (t["panel_host"], t["join_host"]) if h} or name in (t.get("node_hosts") or {}).values():
            raise NamesError(f"{name} is a name on the Cloudflare Tunnel. Choose another one for the node.")
        made = {i for r in cfg["records"].values() for i in (r.get("a"), r.get("cname"), r.get("srv")) if i}
        rid, status = _ensure(t["token"], t["zone_id"], {"type": "A", "name": name, "content": ip, "role": "host",
                                                         "member": "pending"}, made)
        if rid:
            cfg["records"][name] = {"a": rid}
        cfg["pending"][str(join_id)] = {"name": name, "ip": ip, "expires": int(expires), "by": actor}
        _save(cfg)
    _log(f"[NAMES] {actor} named a node that hasn't joined yet: {name} -> {ip}"
         + (" (the admin's own record)." if status == "yours" else "."))
    return {"name": name, "ip": ip, "status": status}


def node_joined(join_id, node_id):
    """The node with that join code joined: the name made for it becomes its host name. Its address
    is the typed one until it answers itself."""
    with _lock:
        cfg = load()
        p = cfg["pending"].pop(str(join_id), None)
        if not p:
            return None
        cfg["hosts"][node_id] = {"name": p["name"], "mode": "auto", "ip": "", "take_over": False}
        cfg["node_ips"][node_id] = {"ip": p["ip"], "at": int(time.time()), "error": ""}
        _save(cfg)
    _log(f"[NAMES] {p['name']} is now the host name of node {node_id}.")
    return p["name"]


def drop_pending(join_id):
    """A join code cancelled: the name made for it goes."""
    with _lock:
        cfg = load()
        if cfg["pending"].pop(str(join_id), None) is None:
            return
        _save(cfg)
    try:
        apply("the panel")
    except Exception as e:
        _log(f"[NAMES] Couldn't remove the name made for a cancelled join code: {e}")


def remove_all(actor="?"):
    """Removes every record the panel made and forgets the names (Cloudflare Tunnel card's
    Forget token, or the admin's Remove all names). The admin's own host records it was keeping
    up to date stay in Cloudflare."""
    with _lock:
        cfg = load()
        cfg["names"], cfg["hosts"], cfg["pending"] = {}, {}, {}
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
        if not cfg["names"] and not cfg["records"] and not cfg["hosts"] and not cfg["pending"]:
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
def _label(host, zone):
    return host[:-len(zone) - 1] if host and zone and host.endswith("." + zone) else host


def _suggest_local(zone):
    """Port forwarding's public address, when it's a name in the Cloudflare domain."""
    try:
        from core import portforward
        addr = portforward.load()["public_address"].strip().lower().rstrip(".")
    except Exception:
        return ""
    if addr.count(":") == 1:
        addr = addr.split(":")[0]
    if not addr or not zone or portforward.classify(addr) is not None:
        return ""
    return addr if addr == zone or addr.endswith("." + zone) else ""


def _node_ip(node):
    """A node's address when it's a public IPv4 one (a VPS joined by its public address)."""
    from core import portforward
    from core import settings as panel_settings
    try:
        host = panel_settings.host_only(node["url"].split("://", 1)[1])
    except Exception:
        return ""
    try:
        ok = ipaddress.ip_address(host).version == 4 and portforward.classify(host) == "public"
    except ValueError:
        ok = False
    return host if ok else ""


def public():
    from core import cluster
    cfg = load()
    t = cftunnel.load()
    role = cluster.role()
    zone = t["zone"]
    out = {"cluster_role": role, "ready": bool(t["token"] and t["zone_id"]), "zone": zone,
           "ip_mode": cfg["ip_mode"], "ip": cfg["ip"], "current_ip": cfg["current_ip"], "ip_at": cfg["ip_at"],
           "ip_error": cfg["ip_error"], "last": cfg["last"], "updated": cfg["updated"], "updated_by": cfg["updated_by"],
           "check_every": CHECK_EVERY, "hosts": [], "servers": []}
    if role == "node":
        return out
    machines = [("local", "", None)]
    if role == "master":
        machines += [(n["id"], n.get("name") or n["id"], n) for n in cluster.load_nodes() if n.get("id")]
    for m, label, node in machines:
        h = cfg["hosts"].get(m) or {"name": "", "mode": "own" if m == "local" else "auto", "ip": "", "take_over": False}
        st = cfg["host_state"].get(m) or {}
        if st.get("name") != h["name"] and st.get("status") != "needs_name":
            st = {}
        found = cfg["node_ips"].get(m) or {}
        out["hosts"].append({"member": m, "member_name": label, "name": h["name"], "label": _label(h["name"], zone),
                             "mode": h["mode"], "ip": h["ip"], "take_over": h["take_over"],
                             "found_ip": found.get("ip", "") if m != "local" else "",
                             "found_at": found.get("at") if m != "local" else None,
                             "found_error": found.get("error", "") if m != "local" else "",
                             "own_address": node_own(cfg, m), "address": node_ip(cfg, m) if m != "local" else cfg["current_ip"],
                             "status": st.get("status", "") if owner(cfg, m) == m else "",
                             "error": st.get("error", "") if owner(cfg, m) == m else "",
                             "points_at": st.get("ip", ""),
                             "suggest": _suggest_local(zone) if m == "local" else "",
                             "suggest_ip": _node_ip(node) if node else ""})
    try:
        listed = servers()
    except Exception:
        listed = []
    for s in listed:
        host = cfg["names"].get(s["key"], "")
        rec = cfg["records"].get(host) or {}
        d = _details(s["key"], s) if host or cfg["hosts"] else {"edition": s["edition"], "port": s["port"], "geyser_port": ""}
        member = s.get("member") or joinpage_member(s["key"])
        via = host_for(cfg, member)
        live = bool(rec.get("a") or rec.get("cname"))
        if host and live:
            players = player_address(host, d)
        elif host_live(cfg, member):
            players = host_address(via, d)
        elif node_own(cfg, member) and not via:
            players = host_address(node_ip(cfg, member), d)
        else:
            players = {"java": "", "bedrock": None}
        out["servers"].append({"key": s["key"], "name": s["name"], "member_name": s["member_name"],
                               "edition": s["edition"], "port": d.get("port") or s["port"], "host": host,
                               "label": _label(host, zone), "via": via, "via_live": host_live(cfg, member),
                               "live": live, "srv": bool(rec.get("srv")),
                               "error": cfg["errors"].get(host, "") if host else "", "players": players})
    return out
