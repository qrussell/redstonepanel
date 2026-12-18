"""Updating the panel image from the panel (1.41.1): what apt does for the .deb.

A panel in Docker can't replace itself from inside: stopping its own container ends the program
doing the work. So Update now

  1. pulls the new image (the same repository, with the tag moved to the new version when the
     container runs a version tag such as 1.41.0; a moving tag such as 1, 1.41 or latest is
     pulled as it is),
  2. starts a short-lived helper container from that new image, with the panel's own mounts (the
     data volume, and the Docker socket or the Mac socket filter's volume) and no network,
     running `redstonepanel update-helper OLD_ID IMAGE VERSION`,
  3. and the helper, through Docker's API: stops the panel, renames it NAME-previous, creates a
     new container with the same name and settings (environment, volumes, network, restart
     policy, Compose labels) from the new image, starts it and checks that it stays up; then it
     removes the old container. If anything fails, it removes the new one, gives the old one
     its name back and starts it again.

The outcome goes to upgrade.json and upgrade.log on the data volume, which the new panel (or the
old one, started again) reads back, as after an apt upgrade. Game servers are containers of their
own, so they keep running. Newer versions are found from the project's GitHub releases (the
image is published by the same tag), once a day or when an admin presses Check for updates.
"""
import http.client
import json
import os
import re
import socket
import time
import urllib.parse
import urllib.request

from core.platform import paths
from core.platform.container import _docker

REPO = "qrussell/redstonepanel"
LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
USER_AGENT = "RedstonePanel (update check)"
CHECK_EVERY = 24 * 3600
HELPER_SUFFIX = "-update"
PREVIOUS_SUFFIX = "-previous"
HELPER_LABEL = "io.redstonepanel.role=update-helper"
STAY_UP = 20               # seconds the new panel must keep running before the old one is removed
VERSION_RE = re.compile(r"^[0-9]+(?:\.[0-9]+){0,2}$")


class Problem(Exception):
    pass


# ---------------------------------------------------------------------------
# Which version is the newest
# ---------------------------------------------------------------------------
def _key(v):
    return [int(x) if x.isdigit() else x for x in re.findall(r"[0-9]+|[A-Za-z]+", str(v or ""))]


def is_older(installed, candidate):
    try:
        return _key(installed) < _key(candidate)
    except TypeError:
        return str(installed) < str(candidate)


def _release_file():
    return os.path.join(paths.DATA_DIR, "upgrade", "image-release.json")


def parse_release(data):
    """'1.41.1' from a GitHub release (the API's JSON), or None for a draft, pre-release or odd tag."""
    if not isinstance(data, dict) or data.get("draft") or data.get("prerelease"):
        return None
    tag = str(data.get("tag_name") or "")
    v = tag[1:] if tag.startswith("v") else tag
    return v if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", v) else None


def latest(refresh=False, fetch=None):
    """The newest released version, asked of GitHub once a day (or now, with refresh). The saved
    answer is used in between and when GitHub can't be reached (refresh raises instead)."""
    try:
        with open(_release_file(), encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        saved = {}
    if not isinstance(saved, dict):
        saved = {}
    if not refresh and saved.get("at") and time.time() - saved["at"] < CHECK_EVERY:
        return saved.get("version")
    try:
        if fetch:
            data = fetch()
        else:
            req = urllib.request.Request(LATEST, headers={"User-Agent": USER_AGENT,
                                                          "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.load(r)
    except (OSError, ValueError):
        if refresh:
            raise Problem("Couldn't ask GitHub for the newest RedstonePanel release.")
        return saved.get("version")
    version = parse_release(data)
    try:
        os.makedirs(os.path.dirname(_release_file()), exist_ok=True)
        with open(_release_file(), "w", encoding="utf-8") as f:
            json.dump({"at": time.time(), "version": version}, f)
    except OSError:
        pass
    return version


def newer(current, refresh=False, fetch=None):
    """The newest version when it is newer than current, else None."""
    try:
        v = latest(refresh=refresh, fetch=fetch)
    except Problem:
        if refresh:
            raise
        return None
    return v if v and current and current != "dev" and is_older(current, v) else None


# ---------------------------------------------------------------------------
# Which image to pull
# ---------------------------------------------------------------------------
def split_ref(ref):
    """'ghcr.io/x/y:1.41.0' -> ('ghcr.io/x/y', '1.41.0'); a digest or no tag gives tag None."""
    ref = str(ref or "")
    if "@" in ref:
        return ref.split("@", 1)[0], None
    last = ref.rsplit("/", 1)[-1]
    if ":" in last:
        return ref[: len(ref) - len(last)] + last.split(":", 1)[0], last.split(":", 1)[1]
    return ref, None


def target_ref(current_ref, version):
    """The image to pull for version: a version tag moves to the same depth of the new version
    (1.41.0 -> 1.41.1, 1.40 -> 1.41, 1 -> 1); latest or another word is pulled as it is; a digest
    pin or no tag becomes the full new version."""
    repo, tag = split_ref(current_ref)
    if tag is None:
        return f"{repo}:{version}"
    if VERSION_RE.fullmatch(tag):
        depth = tag.count(".") + 1
        return f"{repo}:{'.'.join(version.split('.')[:depth])}"
    return f"{repo}:{tag}"


# ---------------------------------------------------------------------------
# Docker's API (the helper needs the whole container definition, which the CLI can't create from)
# ---------------------------------------------------------------------------
class _UnixConnection(http.client.HTTPConnection):
    def __init__(self, path, timeout=60):
        super().__init__("localhost", timeout=timeout)
        self._path = path

    def connect(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        s.connect(self._path)
        self.sock = s


def _socket_path():
    host = paths.DOCKER_SOCKET or "unix:///var/run/docker.sock"
    if not host.startswith("unix://"):
        raise Problem(f"The panel reaches Docker at {host}; updating from the panel needs a unix socket.")
    return host[len("unix://"):]


def api(method, path, body=None, timeout=120, ok=(200, 201, 204, 304)):
    """One call to Docker's API -> parsed JSON (or None). Raises Problem with Docker's message."""
    conn = _UnixConnection(_socket_path(), timeout=timeout)
    try:
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        conn.request(method, path, body=data, headers=headers)
        r = conn.getresponse()
        raw = r.read()
    except OSError as e:
        raise Problem(f"Docker didn't answer: {e}")
    finally:
        conn.close()
    if r.status not in ok:
        try:
            msg = json.loads(raw).get("message")
        except (ValueError, AttributeError):
            msg = raw.decode("utf-8", "replace").strip()
        raise Problem(f"Docker refused {method} {path.split('?')[0]}: {msg or r.status}")
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


def _q(s):
    return urllib.parse.quote(str(s), safe="")


# ---------------------------------------------------------------------------
# The new container's definition
# ---------------------------------------------------------------------------
def create_body(old, old_image, new_ref):
    """Docker's create request for a container like `old` (its inspect) on the image new_ref.
    Whatever came from the old image (its environment, command, labels) is left for the new
    image to give; whatever the admin set (docker run options, Compose) is kept."""
    cfg = dict(old.get("Config") or {})
    img_cfg = (old_image or {}).get("Config") or {}
    img_env = set(img_cfg.get("Env") or [])
    body = {k: cfg[k] for k in ("User", "Tty", "OpenStdin", "StdinOnce", "AttachStdin", "AttachStdout",
                                "AttachStderr", "WorkingDir", "StopSignal", "StopTimeout",
                                "Healthcheck", "ExposedPorts", "Volumes")
            if cfg.get(k) not in (None, "", {}, [])}
    # The image's own variables (PATH, RP_VERSION ...) come from the new image
    body["Env"] = [e for e in cfg.get("Env") or [] if e not in img_env]
    for k in ("Cmd", "Entrypoint"):
        if cfg.get(k) and cfg.get(k) != img_cfg.get(k):
            body[k] = cfg[k]
    img_labels = img_cfg.get("Labels") or {}
    body["Labels"] = {k: v for k, v in (cfg.get("Labels") or {}).items() if img_labels.get(k) != v}
    if body.get("WorkingDir") == img_cfg.get("WorkingDir"):
        body.pop("WorkingDir", None)
    if body.get("User") == img_cfg.get("User"):
        body.pop("User", None)
    host = dict(old.get("HostConfig") or {})
    mode = host.get("NetworkMode") or "default"
    # A host name only where Docker allows one, and only one the admin chose (Docker's own is
    # the old container's short id)
    hostname = cfg.get("Hostname") or ""
    if hostname and not str(old.get("Id", "")).startswith(hostname) and mode not in ("host", "none") \
            and not mode.startswith("container:"):
        body["Hostname"] = hostname
        if cfg.get("Domainname"):
            body["Domainname"] = cfg["Domainname"]
    body["Image"] = new_ref
    body["HostConfig"] = host
    nets = ((old.get("NetworkSettings") or {}).get("Networks") or {})
    if mode not in ("host", "none", "default") and not mode.startswith("container:") and mode in nets:
        n = nets[mode] or {}
        ep = {}
        aliases = [a for a in n.get("Aliases") or [] if not str(old.get("Id", "")).startswith(a)]
        if aliases:
            ep["Aliases"] = aliases
        if n.get("IPAMConfig"):
            ep["IPAMConfig"] = n["IPAMConfig"]
        body["NetworkingConfig"] = {"EndpointsConfig": {mode: ep}}
    return body


# ---------------------------------------------------------------------------
# Panel side: pull, then start the helper
# ---------------------------------------------------------------------------
def start(version, log):
    """Pulls the image for version and starts the helper. log(line) records progress. Returns
    the helper's container name."""
    me = _docker.inspect(_docker.self_id())
    if not me:
        raise Problem("The panel can't find its own container (set RP_SELF to its name, as the Compose files do).")
    name = str(me.get("Name", "")).lstrip("/")
    ref = target_ref((me.get("Config") or {}).get("Image") or "", version)
    log(f"$ docker pull {ref}")
    r = _docker.run(["pull", ref], timeout=900)
    for line in (r.stdout + r.stderr).splitlines()[-15:]:
        log(line)
    if r.returncode != 0:
        raise Problem(f"Couldn't pull {ref}.")
    img = _docker.run(["image", "inspect", "--format", "{{json .Config.Env}}", ref], timeout=30)
    try:
        env = json.loads(img.stdout or "[]") or []
    except ValueError:
        env = []
    got = next((e.split("=", 1)[1] for e in env if e.startswith("RP_VERSION=")), None)
    if not got or is_older(got, version):
        raise Problem(f"{ref} holds RedstonePanel {got or 'of an unknown version'}, not {version} yet. "
                      "The image is published a few minutes after a release; try again soon.")
    helper = name + HELPER_SUFFIX
    _docker.run(["rm", "-f", helper], timeout=60)
    args = ["run", "-d", "--rm", "--name", helper, "--label", HELPER_LABEL, "--network", "none"]
    for m in me.get("Mounts") or []:
        if m.get("Type") == "volume" and m.get("Name"):
            args += ["--mount", f"type=volume,source={m['Name']},target={m['Destination']}"]
        elif m.get("Type") == "bind" and m.get("Source"):
            args += ["-v", f"{m['Source']}:{m['Destination']}"]
    for e in (me.get("Config") or {}).get("Env") or []:
        if e.split("=", 1)[0] in ("DOCKER_HOST", "RP_DATA_DIR", "TZ"):
            args += ["-e", e]
    args += [ref, "update-helper", str(me.get("Id")), ref, version]
    log("Starting the update helper.")
    r = _docker.run(args, timeout=120)
    if r.returncode != 0:
        raise Problem(f"Couldn't start the update helper: {(r.stderr or r.stdout).strip()[-300:]}")
    return helper


# ---------------------------------------------------------------------------
# Helper side
# ---------------------------------------------------------------------------
def _state(st, log, **changes):
    from core import selfupdate
    st.update(changes)
    selfupdate._write_state(st)
    return st


def helper(old_id, new_ref, version):
    """`redstonepanel update-helper`: swaps the panel's container for one on new_ref. Returns 0/1."""
    from core import selfupdate
    st = selfupdate._read_state()
    if st.get("state") != "running":
        st = {"state": "running", "from": None, "to": version, "actor": "command line",
              "started": int(time.time()), "finished": None, "error": None}
    logf = open(selfupdate.LOG_FILE, "a", encoding="utf-8")

    def log(line):
        logf.write(line.rstrip("\n") + "\n")
        logf.flush()

    old = name = previous = new_id = None
    renamed = False
    time.sleep(3)          # lets the panel answer the Update now request before it is stopped
    try:
        old = api("GET", f"/containers/{_q(old_id)}/json")
        name = str(old.get("Name", "")).lstrip("/")
        previous = name + PREVIOUS_SUFFIX
        old_image = api("GET", f"/images/{_q(old.get('Image'))}/json")
        body = create_body(old, old_image, new_ref)
        stop = (old.get("Config") or {}).get("StopTimeout") or 60
        log(f"Stopping {name} (servers keep running).")
        api("POST", f"/containers/{_q(old_id)}/stop?t={int(stop)}", timeout=int(stop) + 60)
        try:
            api("DELETE", f"/containers/{_q(previous)}?force=1", ok=(200, 204, 404))
        except Problem:
            pass
        api("POST", f"/containers/{_q(old_id)}/rename?name={_q(previous)}")
        renamed = True
        log(f"Creating {name} from {new_ref}.")
        new_id = api("POST", f"/containers/create?name={_q(name)}", body)["Id"]
        api("POST", f"/containers/{_q(new_id)}/start")
        time.sleep(STAY_UP)
        info = api("GET", f"/containers/{_q(new_id)}/json")
        if not (info.get("State") or {}).get("Running"):
            raise Problem(f"The new panel stopped with exit code {(info.get('State') or {}).get('ExitCode')}.")
        api("DELETE", f"/containers/{_q(old_id)}?v=0", ok=(200, 204, 404))
        log(f"RedstonePanel {version} is running.")
        _state(st, log, state="done", installed=version, finished=int(time.time()))
        return 0
    except Exception as e:
        log(f"Update failed: {e}")
        if old is not None:
            try:
                if new_id:
                    api("DELETE", f"/containers/{_q(new_id)}?force=1", ok=(200, 204, 404))
                if renamed:
                    api("POST", f"/containers/{_q(old_id)}/rename?name={_q(name)}")
                api("POST", f"/containers/{_q(old_id)}/start")
                log("The panel was started again on the version it had.")
            except Exception as e2:
                log(f"Couldn't start the old panel again: {e2}. Start it with: docker start {old_id[:12]}")
        _state(st, log, state="failed", finished=int(time.time()), error=str(e))
        return 1
    finally:
        logf.close()
