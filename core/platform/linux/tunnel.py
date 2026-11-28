"""cloudflared on Linux (1.29): installing and removing it, its systemd service, checking its file.

cloudflared isn't in Ubuntu's or Debian's archive. When the admin asks the panel to set a tunnel up
(Quentin, 28 Nov 2026), it adds Cloudflare's own signed apt repository (pkg.cloudflare.com, the
steps Cloudflare gives) and installs the package from it, so cloudflared updates with the rest of
the system. `cloudflared service install <token>` then makes the systemd service. Otherwise the
panel looks for the service an admin made, reads its command line, and restarts it after changing
a tunnel that is managed in a file.
"""
import os
import re
import shutil
import urllib.request

from core.platform.linux._run import quiet

# Where cloudflared looks for its file when the service names none, in its own order
CONFIG_FILES = ("/etc/cloudflared/config.yml", "/etc/cloudflared/config.yaml",
                "/usr/local/etc/cloudflared/config.yml", "/usr/local/etc/cloudflared/config.yaml")
PROGRAM = "cloudflared"
UNIT_RE = re.compile(r"^cloudflared[@.\w-]*\.service$")
REPO = "https://pkg.cloudflare.com/cloudflared"
# Cloudflare's signing key: the current file first, then the one it used before
KEY_URLS = ("https://pkg.cloudflare.com/cloudflare-public-v2.gpg", "https://pkg.cloudflare.com/cloudflare-main.gpg")
KEYRING = "/usr/share/keyrings/cloudflare-redstonepanel"          # .gpg (binary) or .asc (armored)
SOURCE_FILE = "/etc/apt/sources.list.d/cloudflared.list"
PROGRAMS = ("/usr/bin/cloudflared", "/usr/local/bin/cloudflared")
TOKEN_FILE = "/etc/cloudflared/token"


def _argv(exec_start):
    """`systemctl show -p ExecStart --value` -> the first command's argv."""
    m = re.search(r"argv\[\]=(.*?) ;", exec_start or "")
    return m.group(1).split() if m else []


def find(timeout=10):
    """[{"service", "running", "argv"}] for each cloudflared service on this machine."""
    try:
        r = quiet(["systemctl", "list-units", "--all", "--type=service", "--plain", "--no-legend", "--no-pager",
                   "cloudflared*"], timeout=timeout)
        names = [line.split()[0] for line in r.stdout.splitlines() if line.split()]
        r2 = quiet(["systemctl", "list-unit-files", "--type=service", "--plain", "--no-legend", "--no-pager",
                    "cloudflared*"], timeout=timeout)
        names += [line.split()[0] for line in r2.stdout.splitlines() if line.split()]
    except (OSError, ValueError):
        return []
    out = []
    for name in dict.fromkeys(n for n in names if UNIT_RE.match(n) and "@." not in n and "-update" not in n):
        try:
            r = quiet(["systemctl", "show", name, "-p", "ActiveState", "-p", "ExecStart"], timeout=timeout)
        except OSError:
            continue
        props = dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line)
        out.append({"service": name, "running": props.get("ActiveState") == "active",
                    "argv": _argv(props.get("ExecStart"))})
    return out


def restart(service, timeout=60):
    """Restarts cloudflared's service. Returns True when it is running again."""
    if not UNIT_RE.match(service or ""):
        raise ValueError(service)
    from core import manager
    manager.write_log(f"[TUNNEL] restarting {service}")
    quiet(["systemctl", "restart", service], timeout=timeout)
    return quiet(["systemctl", "is-active", service], timeout=10).stdout.strip() == "active"


def validate(program, config, timeout=30):
    """(ok, what cloudflared said) for `cloudflared --config FILE tunnel ingress validate`."""
    program = program or PROGRAM
    if os.path.basename(program) not in (PROGRAM, PROGRAM + ".exe"):
        raise ValueError(program)
    r = quiet([program, "--config", config, "tunnel", "ingress", "validate"], timeout=timeout)
    return r.returncode == 0, ((r.stdout or "") + (r.stderr or "")).strip()[-2000:]


def default_configs():
    """The files cloudflared reads when its service names none."""
    return list(CONFIG_FILES)


def install_hint():
    """What to run to install cloudflared by hand on this system (shown, never run)."""
    return ("Press Set up a tunnel and the panel installs cloudflared for you. To do it yourself: install cloudflared "
            "from Cloudflare's own package repository (pkg.cloudflare.com), then run the install command the "
            "Cloudflare dashboard shows for your tunnel: sudo cloudflared service install <token>")


def program():
    """Where cloudflared is installed, or ''."""
    return next((p for p in PROGRAMS if os.access(p, os.X_OK)), "") or shutil.which("cloudflared") or ""


def _key():
    """Cloudflare's signing key from pkg.cloudflare.com -> (bytes, file extension)."""
    last = None
    for url in KEY_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "RedstonePanel"})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read(256 * 1024)
        except OSError as e:
            last = e
            continue
        if data.lstrip().startswith(b"-----BEGIN PGP PUBLIC KEY BLOCK-----"):
            return data, ".asc"
        if data[:1] and data[0] & 0x80 and 100 < len(data) < 200 * 1024:      # an OpenPGP packet
            return data, ".gpg"
        last = ValueError(f"{url} isn't a signing key")
    raise RuntimeError(f"Couldn't get Cloudflare's signing key from pkg.cloudflare.com ({getattr(last, 'reason', None) or last}).")


def _apt_error(r, what):
    lines = [l for l in ((r.stdout or "") + "\n" + (r.stderr or "")).splitlines() if l.strip()]
    errs = [l for l in lines if l.startswith(("E:", "Err:"))]
    return f"{what} failed: " + ((errs or lines or [f"exit code {r.returncode}"])[-1])[:300]


def install_program(timeout=900):
    """Installs cloudflared from Cloudflare's signed apt repository. Returns what was added, so it
    can be taken away again: {"program", "source", "key", "package"}."""
    from core import manager
    have = program()
    if have:
        return {"program": have, "source": "", "key": "", "package": False}
    if not shutil.which("apt-get"):
        raise RuntimeError("The panel installs cloudflared with apt-get, and this system has none.")
    added = {"program": "", "source": "", "key": "", "package": False}
    if not os.path.exists(SOURCE_FILE):
        data, ext = _key()
        key = KEYRING + ext
        os.makedirs(os.path.dirname(key), mode=0o755, exist_ok=True)
        with open(os.open(key, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644), "wb") as f:
            f.write(data)
        with open(os.open(SOURCE_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644), "w") as f:
            f.write("# Added by RedstonePanel for Cloudflare Tunnel; taken away again when the panel removes cloudflared\n"
                    f"deb [signed-by={key}] {REPO} any main\n")
        added.update(source=SOURCE_FILE, key=key)
        manager.write_log(f"[TUNNEL] added Cloudflare's package repository ({REPO})")
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    try:
        r = quiet(["apt-get", "update", "-o", f"Dir::Etc::sourcelist={SOURCE_FILE}", "-o", "Dir::Etc::sourceparts=-",
                   "-o", "APT::Get::List-Cleanup=0"], timeout=300, env=env)
        if r.returncode != 0:
            raise RuntimeError(_apt_error(r, "Reading Cloudflare's package repository"))
        manager.write_log("[TUNNEL] installing cloudflared")
        r = quiet(["apt-get", "install", "-y", "-q", "cloudflared"], timeout=timeout, env=env)
        if r.returncode != 0:
            raise RuntimeError(_apt_error(r, "Installing cloudflared"))
    except BaseException:
        _drop_source(added)
        raise
    added.update(program=program() or PROGRAMS[0], package=True)
    return added


def _drop_source(added):
    for f in (added.get("source"), added.get("key")):
        if f in (SOURCE_FILE, KEYRING + ".gpg", KEYRING + ".asc"):
            try:
                os.remove(f)
            except OSError:
                pass


def uninstall_program(added, timeout=600):
    """Takes away what install_program added (the package, the repository and its key)."""
    from core import manager
    if added.get("package"):
        manager.write_log("[TUNNEL] removing cloudflared")
        r = quiet(["apt-get", "remove", "-y", "-q", "cloudflared"], timeout=timeout,
                  env=dict(os.environ, DEBIAN_FRONTEND="noninteractive"))
        if r.returncode != 0:
            raise RuntimeError(_apt_error(r, "Removing cloudflared"))
    _drop_source(added)


def _hide(text, token):
    return (text or "").replace(token, "<token>") if token else (text or "")


def service_install(prog, token, timeout=120):
    """`cloudflared service install <token>`: the systemd service that runs the tunnel. Returns its
    name. The token goes only to cloudflared, never to the log."""
    prog = prog or program()
    if os.path.basename(prog or "") != PROGRAM:
        raise ValueError(prog)
    r = quiet([prog, "service", "install", token], timeout=timeout)
    if r.returncode != 0:
        # It installs the service, then fails when the tunnel doesn't start (no way out to
        # Cloudflare, a wrong token): say why, and take the broken service away again.
        said = _hide((r.stderr or "") + (r.stdout or ""), token).strip().splitlines()
        why = said[-1][:300] if said else f"exit code {r.returncode}"
        try:
            j = quiet(["journalctl", "-u", "cloudflared.service", "-n", "30", "--no-pager", "-o", "cat"], timeout=15)
            errs = [l for l in _hide(j.stdout, token).splitlines() if " ERR " in l or "Could not" in l or "failed" in l.lower()]
            if errs:
                why = errs[-1].strip()[:300]
            quiet([prog, "service", "uninstall"], timeout=timeout)
        except (OSError, ValueError):
            pass
        raise RuntimeError("cloudflared's service didn't start: " + why)
    return "cloudflared.service"


def service_uninstall(prog, timeout=120):
    """`cloudflared service uninstall`: stops and takes away the service service_install made."""
    prog = prog or program()
    if os.path.basename(prog or "") != PROGRAM:
        raise ValueError(prog)
    r = quiet([prog, "service", "uninstall"], timeout=timeout)
    if r.returncode != 0:
        said = ((r.stderr or "") + (r.stdout or "")).strip().splitlines()
        raise RuntimeError("cloudflared couldn't remove its service: " + (said[-1][:300] if said else f"exit code {r.returncode}"))
    try:
        os.remove(TOKEN_FILE)                 # the tunnel's token, which service install keeps there
    except OSError:
        pass
