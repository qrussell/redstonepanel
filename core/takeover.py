"""Minecraft containers the panel manages in place (1.43): "Manage with RedstonePanel" on a found
container. Plan: docs/design/docker.md, Release 1.43.

Nothing is copied and nothing about the container changes but its restart policy:

    - the container's data folder (a bind-mounted folder, or a volume's _data folder) is
      bind-mounted at SERVERS_ROOT/minecraft-<name> by a systemd mount unit, so the panel, its
      backups and its file manager reach it with the rights of the account that owns the files;
    - the restart policy is recorded and set to `no`;
    - a minecraft-<name>.service unit starts the container and attaches to it
      (`docker start -a ID`, `podman start -a ID`) and stops it (`stop -t 90`), so start, stop,
      restarts, opening hours and Start at boot work as for any server;
    - Undo (and Remove) hands it back: the unit and the mount go, the restart policy comes back,
      and the container is started again when it was running. The container and its volume are
      never deleted.

What the image decides (server type, version, Java, memory flags) stays the image's: the panel
refuses those actions and says what to change instead. RCON goes to the container's address.
Memory and CPU limits are set on the container (`update`). Published ports count as taken.

Records: DATA_DIR/containers/adopted/<server>.json, written only by the panel (root).
Linux panels only, Java servers only, root's Docker or Podman only.
"""
import json
import os
import re
import time

from core import containers, dockerimport, manager
from core.platform import CommandError, paths, services, system
from core.platform import containers as rt
from core.settings import DATA_DIR

RECORD_DIR = os.path.join(DATA_DIR, "containers", "adopted")
START_WAIT = 20
_FOLDER_RE = re.compile(r"^/[A-Za-z0-9._@+/-]+$")
_CID_RE = re.compile(r"^[0-9a-f]{64}$")
IMAGE_DECIDES = ("{server} runs in its own {label} container ({image}), which RedstonePanel manages in place: "
                 "{what} is up to the image. Change TYPE or VERSION where the container is defined "
                 "(its Compose file or docker run), recreate it, and the panel attaches to it again. "
                 "Or Undo, then Import it to make it a normal server.")


class TakeoverError(ValueError):
    """Why a container can't be managed in place, or handed back (safe to show)."""


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------
def _path(server):
    if not manager.SERVICE_NAME_RE.match(server or ""):
        raise TakeoverError("Unknown server.")
    return os.path.join(RECORD_DIR, f"{server}.json")


def record(server):
    """The server's takeover record, or None when it isn't a container taken over."""
    try:
        with open(_path(server)) as f:
            rec = json.load(f)
    except (OSError, ValueError, TakeoverError):
        return None
    if not isinstance(rec, dict) or rec.get("runtime") not in containers.RUNTIMES \
            or not _CID_RE.match(str(rec.get("id") or "")):
        return None
    return rec


def _save(server, rec):
    os.makedirs(RECORD_DIR, mode=0o700, exist_ok=True)
    tmp = _path(server) + ".tmp"
    fd = os.open(tmp, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(rec, f, indent=2)
    os.replace(tmp, _path(server))


def _delete(server):
    try:
        os.remove(_path(server))
    except OSError:
        pass


def servers():
    """{server: record} of every container taken over."""
    out = {}
    try:
        names = os.listdir(RECORD_DIR)
    except OSError:
        return out
    for n in sorted(names):
        if n.endswith(".json"):
            rec = record(n[:-5])
            if rec:
                out[n[:-5]] = rec
    return out


def image_decides(server, what):
    """The message saying `what` is the image's to decide, when `server` was taken over; else None."""
    rec = record(server)
    if not rec:
        return None
    return IMAGE_DECIDES.format(server=server, label=containers.LABELS[rec["runtime"]],
                                image=rec.get("image") or "?", what=what)


def refuse(server, what):
    """Raises manager.ServerError when `server` was taken over in place: `what` (an update, a
    type switch, the Java version) is the image's to decide."""
    rec = record(server)
    if rec:
        raise manager.ServerError(IMAGE_DECIDES.format(server=server, label=containers.LABELS[rec["runtime"]],
                                                       image=rec.get("image") or "?", what=what))


def summary(server):
    """What the server card shows for a container taken over, or None."""
    rec = record(server)
    if not rec:
        return None
    return {k: rec.get(k) for k in ("runtime", "container", "image", "type", "version", "compose", "source",
                                    "published", "at")}


# ---------------------------------------------------------------------------
# Units
# ---------------------------------------------------------------------------
def _escape_path(path):
    """systemd-escape --path: the name of the mount unit for `path`."""
    out = []
    for i, ch in enumerate(path.strip("/")):
        if ch == "/":
            out.append("-")
        elif ch.isascii() and (ch.isalnum() or ch in ":_" or (ch == "." and i > 0)):
            out.append(ch)
        else:
            out.extend(f"\\x{b:02x}" for b in ch.encode())
    return "".join(out) or "-"


def mount_unit(folder):
    return _escape_path(folder) + ".mount"


def mount_text(server, source, folder):
    return f"""[Unit]
Description=Data folder of {server} (a container RedstonePanel manages in place)
Before={server}.service

[Mount]
What={source}
Where={folder}
Type=none
Options=bind

[Install]
WantedBy=multi-user.target
"""


def unit_text(runtime, server, cid, folder, name):
    """The minecraft-<name>.service of a container taken over: it starts the existing container
    and attaches to it; nothing about the container changes."""
    if runtime not in containers.RUNTIMES or not _CID_RE.match(cid) or not _FOLDER_RE.match(folder):
        raise TakeoverError("That isn't a container the panel can write a unit for.")
    prog = paths.DOCKER if runtime == "docker" else paths.PODMAN
    mount = mount_unit(folder)
    after = f"network.target {mount}" + (f" {paths.DOCKER_SERVICE}" if runtime == "docker" else "")
    requires = mount + (f" {paths.DOCKER_SERVICE}" if runtime == "docker" else "")
    safe_name = re.sub(r"[^A-Za-z0-9_.-]", "", name)[:80]
    return f"""[Unit]
Description=Minecraft Server ({server}, its own {containers.LABELS[runtime]} container {safe_name})
After={after}
Requires={requires}

[Service]
WorkingDirectory={folder}
ExecStart={prog} start -a {cid}
ExecStop={prog} stop -t {containers.STOP_WAIT} {cid}
SuccessExitStatus=0 130 143
TimeoutStartSec=600
TimeoutStopSec={containers.STOP_WAIT * 2}
Restart=on-failure
RestartSec=20

[Install]
WantedBy=multi-user.target
"""


def _write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# Can it be managed in place?
# ---------------------------------------------------------------------------
def _owner(source):
    """(account name, uid) owning the data folder, or (None, uid). Linux only (why_not checks)."""
    import pwd
    try:
        st = os.stat(source)
    except OSError:
        return None, None
    try:
        return pwd.getpwuid(st.st_uid).pw_name, st.st_uid
    except KeyError:
        return None, st.st_uid


def why_not(runtime, c, info):
    """Why this found container can't be managed in place (None when it can). Changes nothing."""
    if paths.SYSTEM != "linux":
        return "Managing a container in place works on Linux panels; use Import instead."
    if not info["can_import"]:
        return info["why"]
    if info["edition"] != "Java":
        return "Bedrock containers can be imported, but not managed in place yet."
    mount, _ = dockerimport._data_mount(runtime, c)
    source = str((mount or {}).get("Source") or "")
    if not _FOLDER_RE.match(source) or not os.path.isdir(source):
        return f"Its data folder {source or '(none)'} isn't a folder of this machine the panel can use."
    if not os.path.isfile(os.path.join(source, "server.properties")):
        return f"Its data folder {source} has no server.properties yet: start it once, then look again."
    if any(o in ("name=userns", "name=rootless") for o in rt.security_options(runtime)):
        return (f"{containers.LABELS[runtime]} remaps user IDs (userns-remap) or runs rootless here, so the panel "
                "can't tell who owns the files. Use Import instead.")
    account, uid = _owner(source)
    if uid == 0:
        return ("Its files belong to root, and the panel never works on a server's files as root. "
                "Set UID and GID on the container to another account, or use Import.")
    if not account:
        return (f"Its files belong to user ID {uid}, which has no account on this machine. Make an account with that ID, "
                "set UID and GID on the container to an existing account, or use Import.")
    return None


def scan_rows():
    """dockerimport.scan() with "can_manage"/"why_manage" on each container and the containers
    already taken over under "adopted"."""
    out = dockerimport.scan()
    taken = {rec["id"] for rec in servers().values()}
    rows = []
    for row in out["containers"]:
        if row["id"] in taken:
            continue
        try:
            c, info = dockerimport._find(row["runtime"], row["id"])
            why = why_not(row["runtime"], c, info)
        except dockerimport.ContainerImportError as e:
            why = str(e)
        rows.append({**row, "can_manage": why is None, "why_manage": why})
    out["containers"] = rows
    out["adopted"] = [{"server": s, **summary(s)} for s in servers()]
    return out


# ---------------------------------------------------------------------------
# Taking one over, and handing it back
# ---------------------------------------------------------------------------
def _wait_active(name):
    deadline = time.time() + START_WAIT
    while time.time() < deadline:
        if services.state(name) == "active":
            time.sleep(3)
            return services.is_active(name)
        time.sleep(1)
    return False


def _published(c):
    out = set()
    for source in ((c.get("NetworkSettings") or {}).get("Ports") or {}, (c.get("HostConfig") or {}).get("PortBindings") or {}):
        for rows in (source.values() if isinstance(source, dict) else []):
            for row in rows or []:
                p = str((row or {}).get("HostPort") or "")
                if p.isdigit() and 0 < int(p) < 65536:
                    out.add(int(p))
    return sorted(out)


# Sockets that give whoever can write to them control of a container runtime, which is root on
# this machine, and folders that hold them
_SOCKETS = ("docker.sock", "podman.sock", "containerd.sock", "crio.sock")


def _socket_path(path):
    path = os.path.normpath(str(path or "")) if path else ""
    return bool(path) and (os.path.basename(path) in _SOCKETS or path in paths.RUNTIME_SOCKET_FOLDERS)


def risks_of(c):
    """What lets this container control the machine it runs on, from its inspect answer:
    "privileged" (--privileged) and "socket" (Docker's, Podman's or containerd's socket, or a
    folder holding one, mounted in). The docker.md Security rule: such a container can be
    managed in place, and its Security card says so."""
    hc = c.get("HostConfig") or {}
    out = []
    if hc.get("Privileged"):
        out.append("privileged")
    paths_in = []
    for m in c.get("Mounts") or []:
        if isinstance(m, dict) and m.get("Type", "bind") == "bind":
            paths_in += [m.get("Source"), m.get("Destination")]
    for b in hc.get("Binds") or []:
        paths_in += str(b).split(":")[:2]
    if any(_socket_path(p) for p in paths_in):
        out.append("socket")
    return out


def risks(server):
    """risks_of() the container `server` manages in place, read again each time (a Compose `up`
    can change it); the risks seen when it was taken over when the runtime doesn't answer.
    None when the server isn't a container taken over."""
    rec = record(server)
    if not rec:
        return None
    try:
        c = rt.inspect(rec["runtime"], rec["id"])
    except (CommandError, OSError):
        c = None
    return risks_of(c) if c is not None else list(rec.get("risks") or [])


def manage(runtime, cid, actor="?"):
    """Hands a found container to the panel in place. Returns {"name", "port", "folder"}."""
    c, info = dockerimport._find(runtime, cid)
    why = why_not(runtime, c, info)
    if why:
        raise TakeoverError(why)
    mount, _ = dockerimport._data_mount(runtime, c)
    source = os.path.realpath(mount["Source"])
    account, _ = _owner(source)
    full_id = str(c["Id"])
    name = manager._reserve_like(dockerimport._prefer_name(info["name"]))
    if not name:
        raise TakeoverError("There's no free server name for it here.")
    folder = os.path.join(manager._made_servers_root(), name)
    env = dockerimport._env(c)
    labels = dockerimport._labels(c)
    rec = {"id": full_id, "container": info["name"], "runtime": runtime, "image": info["image"],
           "type": info.get("type"), "version": env.get("VERSION") or info.get("version"),
           "edition": "java", "source": source, "folder": folder, "user": account,
           "policy_before": info["restart"], "was_running": info["running"],
           "network": "host" if dockerimport._host_network(c) else "bridge", "published": _published(c),
           "compose": ({"project": labels.get("com.docker.compose.project") or labels.get("io.podman.compose.project"),
                        "service": labels.get("com.docker.compose.service")} if info.get("compose") else None),
           "autopause": str(env.get("ENABLE_AUTOPAUSE", "")).lower() == "true"
           or str(env.get("ENABLE_AUTOSTOP", "")).lower() == "true",
           "risks": risks_of(c), "at": int(time.time()), "by": actor}
    if not _FOLDER_RE.match(folder):
        manager._release_name(name)
        raise TakeoverError(f"The servers folder {manager.servers_root()} has a character a unit can't use.")
    manager.write_log(f"[TAKEOVER] {actor} is handing {containers.LABELS[runtime]} container {info['name']} "
                      f"to the panel as {name} (its data stays in {source}).")
    try:
        _save(name, rec)                                  # from here on undo() can put things back
        os.makedirs(folder, exist_ok=True)
        _write(os.path.join(paths.UNIT_DIR, mount_unit(folder)), mount_text(name, source, folder))
        _write(manager._unit_path(name), unit_text(runtime, name, full_id, folder, info["name"]))
        services.reload(elevate=True)
        services.other_control(mount_unit(folder), "enable")
        services.other_control(mount_unit(folder), "start")
        if not system.is_mount_point(folder):
            raise TakeoverError(f"Couldn't mount its data folder at {folder}.")
        if info["running"]:
            r = rt.stop(runtime, full_id)
            if r.returncode != 0:
                raise TakeoverError(f"Couldn't stop {info['name']}: {(r.stderr or '').strip()[-300:]}")
        r = rt.update_restart(runtime, full_id, "no")
        rec["policy_set"] = r.returncode == 0
        _save(name, rec)
        from core import bootstart
        bootstart.remember(name, info["restart"] in ("always", "unless-stopped") or info["running"])
        bootstart.apply(name)
        services.start(name)
        if not _wait_active(name):
            raise TakeoverError(f"{info['name']} didn't start under the panel's service, so it was handed back as it was.")
    except Exception as e:
        try:
            undo(name, actor="the panel, because taking it over failed")
        except Exception as again:
            manager.write_log(f"[TAKEOVER] Couldn't hand {info['name']} back: {again}")
        raise e if isinstance(e, TakeoverError) else TakeoverError(f"Couldn't take it over: {e}. It was handed back.")
    finally:
        manager._release_name(name)
    port = info["port"]
    manager.write_log(f"[TAKEOVER] {name} now runs container {info['name']} (port {port}).")
    return {"name": name, "port": port, "folder": folder,
            "notes": [] if rec.get("policy_set") else
            [f"Couldn't set its restart policy to no; {containers.LABELS[runtime]} may start it again after a reboot."]}


def undo(name, actor="?"):
    """Hands a container back: the panel's unit and mount go, its restart policy comes back, and
    it is started again when it was running. The container and its data are never deleted."""
    rec = record(name)
    if not rec:
        raise TakeoverError(f"{name} isn't a container the panel took over.")
    runtime, cid, folder = rec["runtime"], rec["id"], rec["folder"]
    running = services.is_active(name)
    if os.path.exists(manager._unit_path(name)):
        manager.remove_server(name, keep_world=True)          # stops it: `stop -t 90` on the container
    mount = os.path.join(paths.UNIT_DIR, mount_unit(folder))
    for action in ("stop", "disable"):
        try:
            services.other_control(mount_unit(folder), action)
        except (CommandError, OSError):
            pass
    try:
        os.remove(mount)
    except OSError:
        pass
    services.reload(elevate=True)
    if os.path.isdir(folder) and not system.is_mount_point(folder):
        try:
            os.rmdir(folder)                  # the empty mount point only; never anything in it
        except OSError:
            pass
    try:
        r = rt.update_restart(runtime, cid, rec.get("policy_before") or "no")
        if r.returncode != 0:
            manager.write_log(f"[TAKEOVER] Couldn't put back {rec['container']}'s restart policy: {(r.stderr or '').strip()[-200:]}")
        if running or (rec.get("was_running") and actor.startswith("the panel")):
            rt.start(runtime, cid)
    except (CommandError, OSError) as e:
        manager.write_log(f"[TAKEOVER] Couldn't start {rec['container']} again: {e}")
    _delete(name)
    manager.write_log(f"[TAKEOVER] {actor} handed {rec['container']} back ({name} left the panel; "
                      "the container and its data were not touched).")
    return {"name": name, "container": rec["container"]}


# ---------------------------------------------------------------------------
# What the rest of the panel asks
# ---------------------------------------------------------------------------
def published_ports():
    """Ports the machine publishes for containers taken over: they count as taken."""
    out = set()
    for rec in servers().values():
        out |= {int(p) for p in rec.get("published") or [] if str(p).isdigit()}
    return out


def by_folder(folder):
    real = os.path.realpath(folder)
    for server, rec in servers().items():
        if os.path.realpath(rec["folder"]) == real:
            return server, rec
    return None, None


def rcon_host(folder):
    """Where RCON answers for the server in `folder`: the container's address when it has its
    own network (looked up on every connect: it changes on each start), else 127.0.0.1."""
    _, rec = by_folder(folder)
    if not rec:
        return _panel_made_host(folder)
    if rec.get("network") == "host":
        return "127.0.0.1"
    try:
        data = rt.inspect(rec["runtime"], rec["id"]) or {}
    except (CommandError, OSError):
        data = {}
    nets = ((data.get("NetworkSettings") or {}).get("Networks") or {})
    for net in nets.values():
        ip = (net or {}).get("IPAddress")
        if ip:
            return ip
    return (data.get("NetworkSettings") or {}).get("IPAddress") or "127.0.0.1"


def _panel_made_host(folder):
    """1.43: a server the panel image made, when the panel isn't on the host's network: the
    server's container on the panel's network (it has no RCON port on 127.0.0.1)."""
    from core import containers
    if not containers.image_only():
        return "127.0.0.1"
    from core.platform.container import _docker
    network = _docker.panel_network()
    server = os.path.basename(os.path.normpath(folder))
    if not network or containers.runtime_of(server) != "docker":
        return "127.0.0.1"
    return _docker.address_on(server, network) or "127.0.0.1"


def scope_unit(server):
    """The systemd scope the container's processes run in (systemd cgroup driver), for memory and
    CPU readings; None for servers not taken over."""
    rec = record(server)
    if not rec:
        return None
    return f"{'docker' if rec['runtime'] == 'docker' else 'libpod'}-{rec['id']}.scope"


def set_limits(server, memory_max, cpu):
    """Memory and CPU limits on the container (they stay with it); returns the CompletedProcess."""
    rec = record(server)
    if not rec:
        raise TakeoverError("Not a container taken over.")
    return rt.update_limits(rec["runtime"], rec["id"], memory_max, cpu)


def watch(busy=()):
    """From the panel's two-minute check: a Compose `up` that replaced a container taken over
    (new ID) is attached to again when it has the same data folder, its restart policy set to no
    again; otherwise it is logged as needing attention. Returns the servers re-attached."""
    done = []
    for server, rec in servers().items():
        if server in busy:
            continue
        try:
            if rt.inspect(rec["runtime"], rec["id"]) is not None:
                continue
            match = None
            for c in rt.listing(rec["runtime"]):
                labels = dockerimport._labels(c)
                project = (rec.get("compose") or {}).get("project")
                same_compose = project and (labels.get("com.docker.compose.project") or labels.get("io.podman.compose.project")) == project \
                    and labels.get("com.docker.compose.service") == (rec.get("compose") or {}).get("service")
                same_name = dockerimport._name(c) == rec["container"]
                sources = {os.path.realpath(str(m.get("Source") or "")) for m in dockerimport._mounts(c)}
                if (same_compose or same_name) and rec["source"] in sources:
                    match = c
                    break
            if not match:
                manager.write_log(f"[TAKEOVER] Needs attention: {server}'s container {rec['container']} is gone and "
                                  "no container with the same data folder replaced it. Undo it, or recreate the container.")
                continue
            new_id = str(match["Id"])
            was = services.is_active(server)
            if was:
                services.stop(server, quiet=True)
            rec.update(id=new_id, container=dockerimport._name(match), published=_published(match),
                       policy_before=str(((match.get("HostConfig") or {}).get("RestartPolicy") or {}).get("Name") or "no"))
            _save(server, rec)
            _write(manager._unit_path(server), unit_text(rec["runtime"], server, new_id, rec["folder"], rec["container"]))
            services.reload(elevate=True)
            if (match.get("State") or {}).get("Running"):
                rt.stop(rec["runtime"], new_id)
            rt.update_restart(rec["runtime"], new_id, "no")
            if was or (match.get("State") or {}).get("Running"):
                services.start(server, quiet=True)
            manager.write_log(f"[TAKEOVER] {server}'s container was replaced (Compose up?); attached to the new one "
                              f"{rec['container']} with the same data folder and set its restart policy to no again.")
            done.append(server)
        except (CommandError, OSError) as e:
            manager.write_log(f"[TAKEOVER] Checking {server}'s container failed: {e}")
    return done


# ---------------------------------------------------------------------------
# Properties the container's own settings write at every start
# ---------------------------------------------------------------------------
# The itzg/minecraft-server image writes these server.properties keys from its environment at
# every start (files/property-definitions.json in its repository, Dec 2026), unless
# SKIP_SERVER_PROPERTIES is true or OVERRIDE_SERVER_PROPERTIES is false. A change made in the
# panel to one of them would be lost at the next start, so the panel shows them as set by the
# container and refuses to change them.
IMAGE_PROPERTIES = dict(pair.split("=") for pair in """
    accepts-transfers=ACCEPTS_TRANSFERS allow-flight=ALLOW_FLIGHT allow-nether=ALLOW_NETHER
    allowed-connection-ids=ALLOWED_CONNECTION_IDS
    announce-player-achievements=ANNOUNCE_PLAYER_ACHIEVEMENTS
    broadcast-console-to-ops=BROADCAST_CONSOLE_TO_OPS broadcast-rcon-to-ops=BROADCAST_RCON_TO_OPS
    bug-report-link=BUG_REPORT_LINK difficulty=DIFFICULTY enable-command-block=ENABLE_COMMAND_BLOCK
    enable-jmx-monitoring=ENABLE_JMX enable-legacy-status=ENABLE_LEGACY_STATUS enable-query=ENABLE_QUERY
    enable-rcon=ENABLE_RCON enable-status=ENABLE_STATUS enforce-secure-profile=ENFORCE_SECURE_PROFILE
    enforce-whitelist=ENFORCE_WHITELIST
    entity-broadcast-range-percentage=ENTITY_BROADCAST_RANGE_PERCENTAGE force-gamemode=FORCE_GAMEMODE
    function-permission-level=FUNCTION_PERMISSION_LEVEL gamemode=MODE
    generate-structures=GENERATE_STRUCTURES generator-settings=GENERATOR_SETTINGS hardcore=HARDCORE
    hide-online-players=HIDE_ONLINE_PLAYERS initial-disabled-packs=INITIAL_DISABLED_PACKS
    initial-enabled-packs=INITIAL_ENABLED_PACKS key-rotation-period-seconds=KEY_ROTATION_PERIOD_SECONDS
    level-name=LEVEL level-seed=SEED level-type=LEVEL_TYPE log-ips=LOG_IPS
    management-server-allowed-origins=MANAGEMENT_SERVER_ALLOWED_ORIGINS
    management-server-enabled=MANAGEMENT_SERVER_ENABLED management-server-host=MANAGEMENT_SERVER_HOST
    management-server-port=MANAGEMENT_SERVER_PORT management-server-secret=MANAGEMENT_SERVER_SECRET
    management-server-tls-enabled=MANAGEMENT_SERVER_TLS_ENABLED
    management-server-tls-keystore=MANAGEMENT_SERVER_TLS_KEYSTORE
    management-server-tls-keystore-password=MANAGEMENT_SERVER_TLS_KEYSTORE_PASSWORD
    max-build-height=MAX_BUILD_HEIGHT max-chained-neighbor-updates=MAX_CHAINED_NEIGHBOR_UPDATES
    max-players=MAX_PLAYERS max-tick-time=MAX_TICK_TIME max-world-size=MAX_WORLD_SIZE motd=MOTD
    network-compression-threshold=NETWORK_COMPRESSION_THRESHOLD online-mode=ONLINE_MODE
    op-permission-level=OP_PERMISSION_LEVEL pause-when-empty-seconds=PAUSE_WHEN_EMPTY_SECONDS
    player-idle-timeout=PLAYER_IDLE_TIMEOUT prevent-proxy-connections=PREVENT_PROXY_CONNECTIONS
    previews-chat=PREVIEWS_CHAT pvp=PVP query.port=QUERY_PORT rate-limit=RATE_LIMIT
    rcon.password=RCON_PASSWORD rcon.port=RCON_PORT region-file-compression=REGION_FILE_COMPRESSION
    require-resource-pack=RESOURCE_PACK_ENFORCE resource-pack-id=RESOURCE_PACK_ID
    resource-pack-prompt=RESOURCE_PACK_PROMPT resource-pack-sha1=RESOURCE_PACK_SHA1
    resource-pack=RESOURCE_PACK server-ip=SERVER_IP server-name=SERVER_NAME server-port=SERVER_PORT
    simulation-distance=SIMULATION_DISTANCE snooper-enabled=SNOOPER_ENABLED spawn-animals=SPAWN_ANIMALS
    spawn-monsters=SPAWN_MONSTERS spawn-npcs=SPAWN_NPCS spawn-protection=SPAWN_PROTECTION
    status-contact-details=STATUS_CONTACT_DETAILS status-heartbeat-interval=STATUS_HEARTBEAT_INTERVAL
    sync-chunk-writes=SYNC_CHUNK_WRITES use-native-transport=USE_NATIVE_TRANSPORT
    view-distance=VIEW_DISTANCE white-list=WHITELIST_PROP
""".split())
_locked_cache = {}
LOCKED_TTL = 60


def _true(value):
    return str(value or "").strip().lower() in ("true", "1", "yes", "on")


def locked_from_env(env):
    """{property: variable} the container's environment sets at every start."""
    if _true(env.get("SKIP_SERVER_PROPERTIES")) or not _true(env.get("OVERRIDE_SERVER_PROPERTIES", "true")):
        return {}
    out = {prop: var for prop, var in IMAGE_PROPERTIES.items() if var in env}
    for var in ("ENABLE_WHITELIST", "WHITELIST"):    # the image's start script sets WHITELIST_PROP from these
        if var in env and "white-list" not in out:
            out["white-list"] = var
    for line in re.split(r"[\n,]", env.get("CUSTOM_SERVER_PROPERTIES") or ""):
        key = line.split("=", 1)[0].strip()
        if key and "=" in line:
            out[key] = "CUSTOM_SERVER_PROPERTIES"
    return out


def locked_properties(server):
    """{property: variable} for a container taken over ({} for any other server)."""
    rec = record(server)
    if not rec:
        return {}
    hit = _locked_cache.get(server)
    if hit and hit[0] == rec["id"] and time.monotonic() - hit[1] < LOCKED_TTL:
        return dict(hit[2])
    try:
        data = rt.inspect(rec["runtime"], rec["id"]) or {}
    except (CommandError, OSError):
        data = {}
    out = locked_from_env(dockerimport._env(data)) if data else {}
    _locked_cache[server] = (rec["id"], time.monotonic(), out)
    return dict(out)


def check_properties(server, new, current):
    """Raises TakeoverError when `new` changes a property the container sets itself."""
    locked = locked_properties(server)
    changed = sorted(k for k in locked if k in new and str(new[k]) != str(current.get(k, "")))
    if changed:
        names = ", ".join(f"{k} ({locked[k]})" for k in changed)
        raise TakeoverError(f"The container sets {names} at every start, so a change here would be lost. "
                            "Change it where the container is defined (its environment), then recreate it.")


def usage(server):
    """(memory bytes, CPU nanoseconds or None) of a container taken over, read from its cgroup
    when systemd has no scope for it (Docker or Podman with the cgroupfs driver). None otherwise."""
    rec = record(server)
    if not rec:
        return None
    return rt.cgroup_usage(rec["runtime"], rec["id"])
