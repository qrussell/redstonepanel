"""Minecraft servers in Docker or Podman containers the panel didn't make: found, then imported
into a normal server (1.42). Plan: docs/design/docker.md, Release 1.42.

Looking changes nothing. Importing:

1. the admin sees what will be copied, its size and the free space (preview());
2. the container is stopped (`stop -t 90`: the server inside saves the world);
3. its data folder is copied next to the servers, links copied as links, and any link that
   points out of the copy is dropped; the copy is given to the game account;
4. the panel installs the same type and version with its own installer, so server.jar is the
   panel's and the right Java is picked, and writes a normal unit (Service, Docker or Podman);
5. the new server starts on the container's port. Only once it is up is the container's restart
   policy set to `no`, so it doesn't come back after a reboot and fight for the port.

If anything fails the copy is removed and the container is started again (when it was running).
The container, its volume and its Compose file are never deleted: the result says where they are.

Nothing from a request reaches the runtime but a container ID that the runtime itself listed.
"""
import json
import os
import re
import shutil
import tempfile
import threading
import time

from core import containers, javaservers, manager
from core.platform import CommandError, paths, services, system
from core.platform import containers as rt
from core.settings import DATA_DIR

RECORDS = os.path.join(DATA_DIR, "containers", "imported.json")
START_WAIT = 60
_ID_RE = re.compile(r"^[0-9a-f]{12,64}$")
_RELEASE_RE = re.compile(r"^[0-9]+\.[0-9]+(\.[0-9]+)?$")
_WORDS = ("minecraft", "bedrock", "papermc", "purpur", "spigot", "fabric", "forge", "craftbukkit")
DATA_TARGETS = ("/data", "/minecraft", "/server", "/mc")
# The itzg/minecraft-server image's TYPE, as the panel's own installers (javaservers.LOADERS)
ITZG_TYPES = {"VANILLA": "vanilla", "PAPER": "paper", "PURPUR": "purpur", "FABRIC": "fabric", "QUILT": "quilt",
              "FORGE": "forge", "NEOFORGE": "neoforge"}
ITZG_BUILDS = {"paper": "PAPER_BUILD", "purpur": "PURPUR_BUILD", "fabric": "FABRIC_LOADER_VERSION",
               "quilt": "QUILT_LOADER_VERSION", "forge": "FORGE_VERSION", "neoforge": "NEOFORGE_VERSION"}


class ContainerImportError(ValueError):
    """Why a container can't be imported (safe to show)."""


# ---------------------------------------------------------------------------
# Looking
# ---------------------------------------------------------------------------
def _env(c):
    out = {}
    for item in (c.get("Config") or {}).get("Env") or []:
        if isinstance(item, str) and "=" in item:
            k, v = item.split("=", 1)
            out[k] = v
    return out


def _labels(c):
    return (c.get("Config") or {}).get("Labels") or {}


def _image(c):
    return str((c.get("Config") or {}).get("Image") or c.get("ImageName") or c.get("Image") or "")[:200]


def _name(c):
    return str(c.get("Name") or "").lstrip("/")[:128]


def _mounts(c):
    return [m for m in c.get("Mounts") or [] if isinstance(m, dict) and m.get("Destination")
            and m.get("Type") in ("bind", "volume")]


def _properties(text):
    out = {}
    for line in (text or "").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _data_mount(runtime, c):
    """(mount, server.properties text or None): the mount that holds the server's files."""
    mounts = _mounts(c)
    for m in mounts:
        text = rt.read_mount_file(runtime, m, "server.properties")
        if text is not None:
            return m, text
    for target in DATA_TARGETS:
        for m in mounts:
            if os.path.normpath(m["Destination"]) == target:
                return m, None
    return None, None


def _is_minecraft(c, props):
    image = _image(c).lower()
    env = _env(c)
    return props is not None or any(w in image for w in _WORDS) or env.get("EULA", "").upper() == "TRUE"


def _edition(c, props):
    image = _image(c).lower()
    if "bedrock" in image or (props or {}).get("server-portv6") or (props or {}).get("server-authoritative-movement"):
        return "bedrock"
    return "java"


def _published(c, inside):
    """The machine's port published for the container's port `inside` ("25565/tcp"), or None."""
    for source in ((c.get("NetworkSettings") or {}).get("Ports") or {}, (c.get("HostConfig") or {}).get("PortBindings") or {}):
        rows = source.get(inside) if isinstance(source, dict) else None
        for row in rows or []:
            port = str((row or {}).get("HostPort") or "")
            if port.isdigit() and 0 < int(port) < 65536:
                return int(port)
    return None


def _host_network(c):
    return str((c.get("HostConfig") or {}).get("NetworkMode") or "") == "host"


def _port(c, edition, props):
    """The port players use now: the published one, else the one the server listens on."""
    default = 25565 if edition == "java" else 19132
    env = _env(c)
    inside = str((props or {}).get("server-port") or env.get("SERVER_PORT") or default)
    inside = int(inside) if inside.isdigit() else default
    if not _host_network(c):
        published = _published(c, f"{inside}/{'tcp' if edition == 'java' else 'udp'}")
        if published:
            return published
    return inside


def _version(c):
    v = str(_env(c).get("VERSION") or "").strip()
    return v if _RELEASE_RE.match(v) else None


def _loader(c):
    return ITZG_TYPES.get(str(_env(c).get("TYPE") or "").upper())


def _why_not(c, mount, edition):
    labels = _labels(c)
    if not mount:
        return ("Its world isn't in a mounted folder or volume, so it lives only inside the container. "
                "Add a volume for /data (or copy the files out with docker cp), then look again.")
    if any(k.startswith("com.docker.swarm.") for k in labels):
        return "It's part of a Docker Swarm service; Swarm would start it again. Import it from a copy of its files instead."
    if any(k.startswith("io.kubernetes.") for k in labels):
        return "It's run by Kubernetes, which would start it again. Import it from a copy of its files instead."
    if labels.get("PODMAN_SYSTEMD_UNIT"):
        return (f"It's started by the systemd unit {labels['PODMAN_SYSTEMD_UNIT'][:100]}. Stop it and turn it off "
                "first (systemctl disable --now ...), then import it from a copy of its files.")
    if edition == "bedrock":
        if containers.image_only():
            return "Bedrock servers aren't available when the panel runs in Docker yet."
        if not manager.bedrock_supported():
            return manager.bedrock_unsupported_message()
    return None


def _records():
    try:
        with open(RECORDS) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_record(cid, rec):
    data = _records()
    data[cid] = rec
    os.makedirs(os.path.dirname(RECORDS), mode=0o700, exist_ok=True)
    tmp = RECORDS + ".tmp"
    fd = os.open(tmp, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f)
    os.replace(tmp, RECORDS)


def _runtimes():
    info = containers.available()
    return [r for r in containers.RUNTIMES if (info.get(r) or {}).get("usable")
            or (info.get(r) or {}).get("running")]


def _describe(runtime, c):
    labels = _labels(c)
    if labels.get("redstonepanel.server") or labels.get("redstonepanel.tool"):
        return None
    mount, text = _data_mount(runtime, c)
    props = _properties(text) if text is not None else None
    if not _is_minecraft(c, props):
        return None
    edition = _edition(c, props)
    state = c.get("State") or {}
    why = _why_not(c, mount, edition)
    project = labels.get("com.docker.compose.project") or labels.get("io.podman.compose.project")
    return {
        "runtime": runtime, "id": str(c.get("Id") or "")[:64], "name": _name(c), "image": _image(c),
        "running": bool(state.get("Running")), "edition": "Bedrock" if edition == "bedrock" else "Java",
        "version": _version(c) or (props or {}).get("version") or None,
        "type": javaservers.LOADERS.get(_loader(c) or "", None) if edition == "java" else None,
        "world": (props or {}).get("level-name") or _env(c).get("LEVEL") or None,
        "port": _port(c, edition, props),
        "compose": {"project": project[:100], "service": str(labels.get("com.docker.compose.service") or "")[:100],
                    "file": str(labels.get("com.docker.compose.project.config_files") or "")[:300]} if project else None,
        "data": {"type": mount["Type"], "volume": mount.get("Name") or None,
                 "folder": mount.get("Source") if mount.get("Type") == "bind" else None,
                 "at": mount["Destination"]} if mount else None,
        "restart": str(((c.get("HostConfig") or {}).get("RestartPolicy") or {}).get("Name") or "no"),
        "can_import": why is None, "why": why,
    }


def scan():
    """{"containers": [...], "imported": [...], "notes": [...]}: the Minecraft containers here the
    panel didn't make, the ones already imported, and what the list can't show."""
    found, notes = [], []
    done = _records()
    runtimes = _runtimes()
    for runtime in runtimes:
        try:
            rows = rt.listing(runtime)
        except (CommandError, OSError):
            rows = []
        for c in rows:
            cid = str(c.get("Id") or "")
            if cid in done:
                continue
            info = _describe(runtime, c)
            if info:
                found.append(info)
    if "podman" in runtimes:
        notes.append("Podman containers that a user started without sudo (rootless) aren't shown: only root's are.")
    imported = [{"id": cid, **{k: r.get(k) for k in ("name", "runtime", "server", "at", "by", "policy_set", "compose",
                                                      "data")}}
                for cid, r in sorted(done.items(), key=lambda kv: -int(kv[1].get("at") or 0))]
    return {"containers": sorted(found, key=lambda f: (f["port"], f["name"])), "imported": imported[:20],
            "notes": notes, "runtimes": runtimes, "image_only": containers.image_only()}


def _find(runtime, cid):
    if runtime not in containers.RUNTIMES or runtime not in _runtimes():
        raise ContainerImportError("That container runtime isn't available here.")
    if not _ID_RE.match(str(cid or "")):
        raise ContainerImportError("Unknown container.")
    for c in rt.listing(runtime):
        if str(c.get("Id") or "").startswith(cid):
            if str(c.get("Id")) in _records():
                raise ContainerImportError("That container was imported already.")
            info = _describe(runtime, c)
            if not info:
                raise ContainerImportError("That container doesn't look like a Minecraft server.")
            return c, info
    raise ContainerImportError("That container isn't there any more. Look again.")


def preview(runtime, cid):
    """{"size", "free", "enough", ...the container}: what an import would copy, before it starts."""
    c, info = _find(runtime, cid)
    mount, _ = _data_mount(runtime, c)
    size = rt.mount_size(runtime, mount) if mount else None
    root = manager.servers_root()
    probe = root if os.path.isdir(root) else os.path.dirname(root.rstrip("/\\")) or root
    try:
        free = shutil.disk_usage(probe).free
    except OSError:
        free = None
    return {**info, "size": size, "free": free, "folder": root,
            "enough": None if size is None or free is None else free > size * 1.1 + 200 * 1024 * 1024}


# ---------------------------------------------------------------------------
# Importing (one at a time, in the background; job() says how it goes)
# ---------------------------------------------------------------------------
_job = {}
_lock = threading.Lock()


def job():
    with _lock:
        return dict(_job, lines=list(_job.get("lines", []))[-60:]) if _job else None


def _step(text):
    manager.write_log(f"[IMPORT] {text}")
    with _lock:
        _job.setdefault("lines", []).append(text[:400])


def _prefer_name(container_name):
    base = re.sub(r"[^a-z0-9-]+", "-", container_name.lower()).strip("-")
    base = re.sub(r"^minecraft-?", "", base)[:40].strip("-")
    return f"minecraft-{base or 'imported'}"


def start_import(runtime, cid, run_as=None, actor="admin"):
    """Starts importing a found container. run_as: "service", "docker" or "podman" for a Java
    server (the panel in Docker always uses "docker"). Returns the job."""
    c, info = _find(runtime, cid)
    if not info["can_import"]:
        raise ContainerImportError(info["why"])
    edition = info["edition"].lower()
    if edition == "bedrock":
        run_as = None
    else:
        if run_as not in (None, "", "service", "docker", "podman"):
            raise ContainerImportError("Run as must be Service, Docker or Podman.")
        run_as = None if run_as in (None, "", "service") else run_as
        try:
            run_as = containers.run_as_here(run_as, edition)
            if run_as:
                containers.require(run_as)
        except containers.ContainerError as e:
            raise ContainerImportError(str(e))
    with _lock:
        if _job.get("state") == "running":
            raise ContainerImportError(f"Already importing {_job.get('container')}; wait for it to finish.")
        _job.clear()
        _job.update(container=info["name"], runtime=runtime, id=info["id"], actor=actor, state="running",
                    started=int(time.time()), finished=None, error=None, server=None, notes=[], lines=[])
        snapshot = dict(_job)
    threading.Thread(target=_run, args=(runtime, c, info, run_as, actor), daemon=True,
                     name="container-import").start()
    return snapshot


def _run(runtime, c, info, run_as, actor):
    error, result = None, None
    try:
        result = do_import(runtime, c, info, run_as, actor)
    except Exception as e:                     # shown to the admin, and logged
        error = str(e) or type(e).__name__
        _step(f"Import of {info['name']} failed: {error}")
    with _lock:
        _job.update(state="failed" if error else "done", error=error, finished=int(time.time()),
                    **({"server": result["server"], "notes": result["notes"]} if result else {}))


def _drop_outside_links(root):
    """Removes every link in the copy that points out of it (or nowhere): links are copied, never
    followed, and none may lead the panel or the game out of the server's folder. Returns how many."""
    real_root, dropped = os.path.realpath(root), 0
    for here, dirs, files in os.walk(root):
        for n in dirs + files:
            p = os.path.join(here, n)
            if os.path.islink(p):
                target = os.path.realpath(p)
                if not (target == real_root or target.startswith(real_root + os.sep)) or not os.path.exists(target):
                    os.unlink(p)
                    dropped += 1
    return dropped


def _target(c, root):
    """(loader, minecraft, build) of a Java server's copy: the image's TYPE and VERSION, else what
    its jars and libraries say. Raises ContainerImportError when that can't be told."""
    env = _env(c)
    loader, minecraft = _loader(c), _version(c)
    sniffed = {}
    try:
        names = sorted(os.listdir(root))
    except OSError:
        names = []
    for n in names:
        p = os.path.join(root, n)
        if n.endswith(".jar") and os.path.isfile(p) and not os.path.islink(p):
            got = javaservers.sniff_jar(p)
            if got.get("loader") and got.get("minecraft") and (not loader or got["loader"] == loader):
                sniffed = got
                break
    if not sniffed:
        sniffed = javaservers.sniff_folder(root)
    loader = loader or sniffed.get("loader")
    minecraft = minecraft or (sniffed.get("minecraft") if sniffed.get("loader") == loader else None)
    if not loader:
        kind = str(env.get("TYPE") or "").strip()
        raise ContainerImportError((f"Its server type {kind[:40]} isn't one the panel installs" if kind else
                            "The panel can't tell which server software it runs")
                           + " (Vanilla, Paper, Purpur, Fabric, Quilt, Forge or NeoForge). Import its files as a backup instead.")
    if not minecraft:
        raise ContainerImportError("The panel can't tell which Minecraft version it runs: set VERSION on the container "
                           "(for example 1.21.4), start it once, then import it.")
    build = env.get(ITZG_BUILDS.get(loader, "")) or (sniffed.get("build") if sniffed.get("loader") == loader else None)
    build = build if build and str(build).upper() not in ("LATEST", "RECOMMENDED") else None
    return loader, minecraft, build


def _install(staging, loader, minecraft, build, run_as):
    """The panel's own copy of the same software, swapped into the copy. Returns the java."""
    tmp = manager.game_temp_dir(staging, ".redstonepanel-import-")
    try:
        kw = {"container": run_as} if run_as else {}
        try:
            info, java = manager._install_java(tmp, loader, minecraft, build=build, **kw)
        except manager.ServerError:
            if not build:
                raise
            _step(f"Build {build} isn't available; using the newest {javaservers.LOADERS[loader]} build for {minecraft}.")
            info, java = manager._install_java(tmp, loader, minecraft, **kw)
        javaservers.adopt(tmp, staging)
        return java
    finally:
        manager.remove_game_tree(tmp)


def _wait_up(name):
    """True once the new server's unit has stayed active for a few seconds (a server that can't
    start fails within seconds)."""
    deadline = time.time() + START_WAIT
    while time.time() < deadline:
        if services.state(name) == "active":
            time.sleep(3)
            return services.is_active(name)
        time.sleep(1)
    return False


def do_import(runtime, c, info, run_as, actor):
    """The import itself (see the module's docstring). Returns {"server", "notes"}."""
    name_c, cid, edition = info["name"], info["id"], info["edition"].lower()
    mount, _ = _data_mount(runtime, c)
    was_running = info["running"]
    staging, placed, notes = None, [], []
    _step(f"{actor} is importing the {info['edition']} server in {runtime} container {name_c}.")
    try:
        if was_running:
            _step(f"Stopping {name_c} (it has 90 seconds to save the world) ...")
            r = rt.stop(runtime, cid)
            if r.returncode != 0:
                raise ContainerImportError(f"Couldn't stop {name_c}: {(r.stderr or r.stdout or '').strip()[-300:]}")
        staging = tempfile.mkdtemp(prefix=".rp-import-", dir=manager._made_servers_root())
        _step(f"Copying its {'volume ' + mount['Name'] if mount.get('Type') == 'volume' else 'folder ' + str(mount.get('Source'))} ...")
        r = rt.copy_mount(runtime, mount, staging)
        if r.returncode != 0:
            raise ContainerImportError(f"Couldn't copy its files: {(r.stderr or r.stdout or '').strip()[-300:]}")
        dropped = _drop_outside_links(staging)
        if dropped:
            notes.append(f"{dropped} link{'s' if dropped != 1 else ''} pointing out of the server's folder "
                         f"{'were' if dropped != 1 else 'was'} left out.")
        if not os.path.isfile(os.path.join(staging, "server.properties")):
            raise ContainerImportError(f"Its {mount['Destination']} has no server.properties, so it isn't a server's folder.")
        manager.ensure_minecraft_user(staging)
        system.give_to_game_account(staging)
        manager.write_properties(staging, {"server-port": str(info["port"])})
        java = None
        if edition == "java":
            loader, minecraft, build = _target(c, staging)
            _step(f"Installing {javaservers.LOADERS[loader]} {minecraft}"
                  + (f" build {build}" if build else "") + " with the panel's own installer ...")
            java = _install(staging, loader, minecraft, build, run_as)
            if any(k in _env(c) for k in ("MODRINTH_PROJECTS", "PLUGINS", "MODS", "SPIGET_RESOURCES",
                                           "CF_API_KEY", "MODRINTH_PROJECT", "CF_SLUG")):
                notes.append("The image downloaded mods or plugins by itself; they were copied, and are now "
                             "updated from the panel's Mods and Plugins tabs.")
        res = manager.import_transferred(staging, edition, prefer_name=_prefer_name(name_c), java=java, start=True,
                                         on_placed=placed.append, run_as=run_as)
        staging = None
        server = res["name"]
        if res.get("old_port"):
            notes.append(f"Port {res['old_port']} is used by another server here, so it now uses port {res['port']}.")
        _step(f"Starting {server} on port {res['port']} ...")
        if not _wait_up(server):
            raise ContainerImportError(f"{server} didn't start, so the import was undone.")
        rec = {"name": name_c, "runtime": runtime, "server": server, "at": int(time.time()), "by": actor,
               "policy_before": info["restart"], "policy_set": False, "compose": info.get("compose"),
               "data": info.get("data")}
        r = rt.update_restart(runtime, cid, "no")
        rec["policy_set"] = r.returncode == 0
        if not rec["policy_set"]:
            notes.append(f"Couldn't set {name_c}'s restart policy to no ({(r.stderr or '').strip()[-200:]}). "
                         + ("Podman 5.1 or newer can; until then it stays stopped unless something starts it."
                            if runtime == "podman" else "Make sure it doesn't start again and take the port."))
        _save_record(cid, rec)
        where = (f"volume {info['data']['volume']}" if (info.get("data") or {}).get("volume")
                 else f"folder {(info.get('data') or {}).get('folder')}")
        notes.append(f"The container {name_c} and its {where} were kept, stopped. Delete them yourself once "
                     f"you're happy with {server}.")
        if info.get("compose"):
            notes.append(f"It belongs to the Compose project {info['compose']['project']}: `docker compose up` "
                         "would start it again. Take the service out of its Compose file, or run `docker compose down`.")
        _step(f"Imported {name_c} as {server}.")
        return {"server": server, "notes": notes}
    except Exception:
        if placed:
            try:
                manager.discard_server(placed[0])
            except Exception as e:
                _step(f"Couldn't remove the copy {placed[0]}: {e}")
        if staging:
            shutil.rmtree(staging, ignore_errors=True)
        if was_running:
            try:
                rt.start(runtime, cid)
                _step(f"Started {name_c} again.")
            except (CommandError, OSError) as e:
                _step(f"Couldn't start {name_c} again: {e}. Start it with: {runtime} start {name_c}")
        raise
