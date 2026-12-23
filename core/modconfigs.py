"""Where mods and plugins keep their own ports, and reading one config file's port line (1.21.x).

Pure text in, text out: core/modports.py uses it with the rest of the panel, and the Windows
runner reads it for a Docker server to know which ports to publish, without the panel's own
modules. Nothing here reads a file.
"""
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
