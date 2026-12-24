"""Where mods and plugins keep their own ports, and reading one config file's port line (1.21.x).

Pure text in, text out: core/modports.py uses it with the rest of the panel, and the Windows
runner reads it for a Docker server to know which ports to publish, without the panel's own
modules. Only published() reads files (a server's folder, as the panel or the runner sees it).
"""
import os
import re

# id: (name, config files (first found is used), format, key path, protocol, default port, firewall/forward kind,
#      what it's for). Formats: "properties" (key=value), "yaml" (key: value, nested by indent), "hocon"
#      (top-level key: value or key = value).
KNOWN = {
    "voicechat": ("Simple Voice Chat", ("config/voicechat/voicechat-server.properties",
                                        "plugins/voicechat/voicechat-server.properties"),
                  "properties", ("port",), "udp", 24454, "forward", "Voice chat for players outside."),
    "geyser": ("Geyser (Bedrock players)", ("plugins/Geyser-Spigot/config.yml", "plugins/Geyser-Velocity/config.yml",
                                            "config/Geyser-Fabric/config.yml", "config/Geyser-NeoForge/config.yml",
                                            "plugins/Geyser-BungeeCord/config.yml", "config/geyser/config.yml",
                                            "plugins/geyser/config.yml"),
               "yaml", ("bedrock", "port"), "udp", 19132, "forward", "Bedrock players join this Java server through Geyser."),
    "bluemap": ("BlueMap web map", ("config/bluemap/webserver.conf", "plugins/BlueMap/webserver.conf"),
                "hocon", ("port",), "tcp", 8100, "optional", "Only if players should open the web map from outside."),
    "dynmap": ("Dynmap web map", ("plugins/dynmap/configuration.txt", "dynmap/configuration.txt"),
               "yaml", ("webserver-port",), "tcp", 8123, "optional", "Only if players should open the web map from outside."),
    # 1.30: the other web maps the panel knows (core/worldmap.py binds them to 127.0.0.1 and shows them
    # through the join site, so their port never needs opening or forwarding)
    "squaremap": ("squaremap web map", ("plugins/squaremap/config.yml", "config/squaremap/config.yml"),
                  "yaml", ("settings", "internal-webserver", "port"), "tcp", 8080, "optional",
                  "Only if players should open the web map from outside."),
    "pl3xmap": ("Pl3xMap web map", ("plugins/Pl3xMap/config.yml", "config/pl3xmap/config.yml"),
                "yaml", ("settings", "internal-webserver", "port"), "tcp", 8080, "optional",
                "Only if players should open the web map from outside."),
    "plan": ("Plan web page", ("plugins/Plan/config.yml",),
             "yaml", ("Webserver", "Port"), "tcp", 8804, "optional", "Only if the statistics page should be reachable from outside."),
    "votifier": ("NuVotifier", ("plugins/nuvotifier/config.yml", "plugins/Votifier/config.yml"),
                 "yaml", ("port",), "tcp", 8192, "optional", "Only if server-list websites send votes."),
}


# ---------------------------------------------------------------------------
# Reading and changing one config file's port line (text in, text out)
# ---------------------------------------------------------------------------
def _find(text, fmt, key):
    """(line index, port text) of the key's value, or (None, None). Nested yaml keys are matched
    one indent level at a time; comments and blank lines are skipped."""
    lines = (text or "").splitlines()
    if fmt == "properties":
        for i, line in enumerate(lines):
            k, sep, v = line.partition("=")
            if sep and not line.lstrip().startswith(("#", "!")) and k.strip() == key[0]:
                return i, v.strip()
        return None, None
    stack = []                                    # (indent, key) of the blocks we're in
    for i, line in enumerate(lines):
        bare = line.strip()
        if not bare or bare.startswith(("#", "//")):
            continue
        indent = len(line) - len(line.lstrip())
        while stack and indent <= stack[-1][0]:
            stack.pop()
        m = re.match(r"(\"[^\"]+\"|[A-Za-z0-9_.-]+)\s*[:=]\s*(.*)$", bare)
        if not m:
            continue
        name, val = m.group(1).strip('"'), m.group(2)
        if [k for _, k in stack] + [name] == list(key):
            return i, re.split(r"\s+#|\s+//", val, maxsplit=1)[0].strip().strip("'\"")
        if val.strip() in ("", "{"):
            stack.append((indent, name))
    return None, None


def _replace(text, idx, new_port):
    """The text with the number on line idx changed to new_port (the rest of the line kept)."""
    lines = text.split("\n")
    line = lines[idx]
    sep = re.search(r"[=:]", line)
    head, tail = line[:sep.end()], line[sep.end():]
    lines[idx] = head + re.sub(r"-?\d+", str(new_port), tail, count=1)
    return "\n".join(lines)


def _skip(mod, text, port_text):
    """True when the mod's port isn't its own: voice chat's -1 and Geyser's clone-remote-port use
    the game port (another protocol on the same number)."""
    if mod == "voicechat" and port_text == "-1":
        return True
    if mod == "geyser":
        _, clone = _find(text, "yaml", ("bedrock", "clone-remote-port"))
        return (clone or "").lower() == "true"
    return False


# ---------------------------------------------------------------------------
# The ports a server's container publishes (1.43: Windows panels, the panel image without host
# networking)
# ---------------------------------------------------------------------------
def _properties(folder):
    out = {}
    try:
        with open(os.path.join(folder, "server.properties"), encoding="utf-8", errors="replace") as f:
            for line in f:
                k, sep, v = line.partition("=")
                if sep and not line.lstrip().startswith(("#", "!")):
                    out[k.strip()] = v.strip()
    except OSError:
        pass
    return out


def _port(text, default=None):
    return int(text) if re.fullmatch(r"[0-9]{1,5}", text or "") and 0 < int(text) < 65536 else default


def _bedrock_published(props):
    """A Bedrock server's ports (as manager.firewall_rules): NetherNet, the default, signals on
    TCP server-port and plays on UDP server-udp-ports (written IP:public:local, it listens on the
    local part), and UDP 7551 too (see below); RakNet (transport=raknet) is UDP server-port and
    server-portv6."""
    game = _port(props.get("server-port"), 19132)
    if (props.get("transport") or "").strip().lower() == "raknet":
        out = [("", game, "udp")]
        v6 = _port(props.get("server-portv6"))
        return out + ([("", v6, "udp")] if v6 else [])
    out = [("", game, "tcp")]
    value = re.sub(r"^\s*(\[[0-9A-Fa-f:.]+\]|\d{1,3}(\.\d{1,3}){3}):", "", props.get("server-udp-ports") or "")
    for part in value.split(","):
        local = part.strip().split(":")[-1]
        lo, _, hi = local.partition("-")
        lo_p, hi_p = _port(lo), _port(hi) if hi else None
        if lo_p and (not hi or (hi_p and hi_p >= lo_p)):
            out.append(("", lo_p if not hi else f"{lo_p}-{hi_p}", "udp"))
    if len(out) == 1:
        out.append(("", game, "udp"))           # no server-udp-ports: the panel writes server-port
    # Found on Superman (BDS 1.26.71, Dec 2026): a join by address never reaches the server unless
    # the PC's own UDP 7551 reaches the container's (Terracotta); another PC port doesn't do. So one
    # Bedrock server per Windows PC runs in Docker (manager.check_windows_bedrock)
    out.append(("", 7551, "udp"))
    return out


def published(folder, local=True):
    """[(host address or "", port, "tcp"|"udp")] a Java server's container publishes, from its
    folder as it is now: the game port, the query port when query is on, and the ports of the
    mods in KNOWN. With local, RCON and web maps are published on 127.0.0.1 too (the panel reaches
    them there); without it they aren't published at all (the panel reaches the container itself).
    A Bedrock folder (bedrock_server in it): its own ports, see _bedrock_published (1.43). A port
    can be a range, "21200-21300"."""
    props = _properties(folder)
    if os.path.isfile(os.path.join(folder, "bedrock_server")):
        return _bedrock_published(props)
    game = _port(props.get("server-port"), 25565)
    out = [("", game, "tcp")]
    if props.get("enable-query", "").lower() == "true":
        out.append(("", _port(props.get("query.port"), game), "udp"))
    if local and props.get("enable-rcon", "").lower() == "true":
        out.append(("127.0.0.1", _port(props.get("rcon.port"), 25575), "tcp"))
    for mod, (_name, files, fmt, key, proto, default, kind, _note) in KNOWN.items():
        for rel in files:
            path = os.path.join(folder, *rel.split("/"))
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    text = f.read(262144)
            except OSError:
                break
            _, val = _find(text, fmt, key)
            if not _skip(mod, text, val) and (kind == "forward" or local):
                out.append(("" if kind == "forward" else "127.0.0.1", _port(val, default), proto))
            break
    seen, ports = set(), []
    for host, port, proto in out:
        if (port, proto) not in seen:
            seen.add((port, proto))
            ports.append((host, port, proto))
    return ports


def publish_args(folder, local=True):
    """The -p options for published()."""
    args = []
    for host, port, proto in published(folder, local):
        args += ["-p", f"{host + ':' if host else ''}{port}:{port}/{proto}"]
    return args
