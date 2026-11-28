"""cloudflared on Windows (1.29): installing and removing it, its Windows service, checking its file.

When the admin asks the panel to set a tunnel up (Quentin, 28 Nov 2026), it installs Cloudflare's own
MSI from cloudflared's latest GitHub release, after checking it twice: the SHA-256 GitHub keeps for
the file, and a valid Authenticode signature from Cloudflare. `cloudflared.exe service install
<token>` then makes a service named Cloudflared running as the system account; its file, when it
has one, is in the system account's profile.
"""
import hashlib
import json
import os
import re
import urllib.request

from core.platform import paths
from core.platform.windows import _win

PROGRAM = "cloudflared"
NAME_RE = re.compile(r"^cloudflared[\w.-]*$", re.I)
LATEST = "https://api.github.com/repos/cloudflare/cloudflared/releases/latest"
MSI = "cloudflared-windows-amd64.msi"         # Cloudflare's one Windows installer (runs on ARM64 too)
ALLOWED_HOSTS = ("api.github.com", "github.com", "objects.githubusercontent.com",
                 "release-assets.githubusercontent.com")
MAX_MSI = 200 * 1024 * 1024
PRODUCT_RE = re.compile(r"^\{[0-9A-Fa-f-]{36}\}$")


def _split(command):
    """A Windows service command line -> argv (quoted program, then plain words)."""
    command = (command or "").strip()
    if command.startswith('"'):
        end = command.find('"', 1)
        program, rest = (command[1:end], command[end + 1:]) if end > 0 else (command[1:], "")
    else:
        program, _, rest = command.partition(" ")
    return [program] + [w.strip('"') for w in rest.split()]


def find(timeout=10):
    """[{"service", "running", "argv"}] for each cloudflared service on this machine."""
    out = []
    for svc in _win.services_like("(?i)cloudflared"):
        name = str(svc.get("name") or "")
        if not NAME_RE.match(name):
            continue
        out.append({"service": name, "running": str(svc.get("state") or "").lower() == "running",
                    "argv": _split(svc.get("path"))})
    return out


def restart(service, timeout=60):
    """Restarts cloudflared's service. Returns True when it is running again."""
    if not NAME_RE.match(service or ""):
        raise ValueError(service)
    from core import manager
    manager.write_log(f"[TUNNEL] restarting {service}")
    _win.stop_service(service, wait=timeout)
    _win.start_service(service, wait=timeout)
    return _win.service_status(service)[0] == "running"


def validate(program, config, timeout=30):
    """(ok, what cloudflared said) for `cloudflared --config FILE tunnel ingress validate`."""
    program = program or PROGRAM
    if os.path.basename(program).lower() not in (PROGRAM, PROGRAM + ".exe"):
        raise ValueError(program)
    r = _win.quiet([program, "--config", config, "tunnel", "ingress", "validate"], timeout=timeout)
    return r.returncode == 0, ((r.stdout or "") + (r.stderr or "")).strip()[-2000:]


def default_configs():
    """The files cloudflared reads when its service names none (the system account's profile)."""
    root = os.environ.get("SystemRoot", "C:\\Windows")
    prof = os.path.join(root, "System32", "config", "systemprofile", ".cloudflared")
    return [os.path.join(prof, "config.yml"), os.path.join(prof, "config.yaml")]


def install_hint():
    """What to run to install cloudflared by hand on this system (shown, never run)."""
    return ("Press Set up a tunnel and the panel installs cloudflared for you. To do it yourself: install cloudflared "
            "for Windows (winget install --id Cloudflare.cloudflared), then run the install command the Cloudflare "
            "dashboard shows for your tunnel, in an administrator terminal: cloudflared.exe service install <token>")


def _programs():
    out = []
    for var in ("ProgramFiles(x86)", "ProgramFiles"):
        root = os.environ.get(var)
        if root:
            out.append(os.path.join(root, "cloudflared", "cloudflared.exe"))
    return out


def program():
    """Where cloudflared.exe is installed, or ''."""
    import shutil
    return next((p for p in _programs() if os.path.isfile(p)), "") or shutil.which("cloudflared") or ""


def _open(url, timeout=60):
    host = urllib.request.urlparse(url).hostname or ""
    if not url.startswith("https://") or host not in ALLOWED_HOSTS:
        raise RuntimeError(f"Not an address the panel downloads cloudflared from: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "RedstonePanel", "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def _download():
    """Cloudflare's MSI from the latest release, checked against GitHub's SHA-256. Returns its path."""
    with _open(LATEST, timeout=20) as r:
        release = json.load(r)
    asset = next((a for a in release.get("assets") or [] if isinstance(a, dict) and a.get("name") == MSI), None)
    digest = str((asset or {}).get("digest") or "")
    if not asset or not asset.get("browser_download_url"):
        raise RuntimeError(f"cloudflared's latest release has no {MSI}.")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise RuntimeError(f"GitHub gives no SHA-256 for {MSI}, so the panel won't install it.")
    folder = os.path.join(paths.DATA_DIR, "upgrade")
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, MSI)
    tmp = dest + ".part"
    h, got = hashlib.sha256(), 0
    try:
        with _open(asset["browser_download_url"], timeout=120) as r, open(tmp, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                got += len(chunk)
                if got > MAX_MSI:
                    raise RuntimeError("The download is larger than cloudflared's installer; stopped.")
                h.update(chunk)
                f.write(chunk)
        if h.hexdigest() != digest[7:]:
            raise RuntimeError(f"The download doesn't match GitHub's SHA-256 for {MSI}; nothing was installed.")
        os.replace(tmp, dest)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    return dest


def _signed_by_cloudflare(path):
    r = _win.powershell(f"$s = Get-AuthenticodeSignature -FilePath {_win.ps_quote(path)}; "
                        "$s.Status.ToString() + '|' + $s.SignerCertificate.Subject", timeout=60)
    status, _, subject = (r.stdout or "").strip().partition("|")
    return status == "Valid" and re.search(r"\bO=\"?Cloudflare, Inc\.", subject) is not None


def install_program(timeout=900):
    """Installs cloudflared with Cloudflare's MSI. Returns what was added: {"program", "package", "msi"}."""
    from core import manager
    have = program()
    if have:
        return {"program": have, "package": False}
    msi = _download()
    try:
        if not _signed_by_cloudflare(msi):
            raise RuntimeError(f"{MSI} isn't signed by Cloudflare, so the panel won't install it.")
        manager.write_log("[TUNNEL] installing cloudflared")
        exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "msiexec.exe")
        r = _win.quiet([exe, "/i", msi, "/qn", "/norestart"], timeout=timeout)
        if r.returncode not in (0, 3010):
            raise RuntimeError(f"Installing cloudflared failed (msiexec exit code {r.returncode}).")
    finally:
        try:
            os.remove(msi)
        except OSError:
            pass
    return {"program": program() or _programs()[0], "package": True}


def _product_code():
    r = _win.powershell(
        "Get-ItemProperty 'HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*',"
        "'HKLM:\\Software\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*' -ErrorAction SilentlyContinue | "
        "Where-Object { $_.DisplayName -match '^cloudflared' } | Select-Object -First 1 -ExpandProperty PSChildName",
        timeout=60)
    code = (r.stdout or "").strip()
    return code if PRODUCT_RE.match(code) else ""


def uninstall_program(added, timeout=600):
    """Takes away what install_program added (cloudflared's MSI)."""
    from core import manager
    if not added.get("package"):
        return
    code = _product_code()
    if not code:
        return
    manager.write_log("[TUNNEL] removing cloudflared")
    exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "msiexec.exe")
    r = _win.quiet([exe, "/x", code, "/qn", "/norestart"], timeout=timeout)
    if r.returncode not in (0, 1605, 3010):
        raise RuntimeError(f"Removing cloudflared failed (msiexec exit code {r.returncode}).")


def _check(prog):
    prog = prog or program()
    if os.path.basename(prog or "").lower() not in (PROGRAM, PROGRAM + ".exe"):
        raise ValueError(prog)
    return prog


def service_install(prog, token, timeout=120):
    """`cloudflared.exe service install <token>`: the Windows service that runs the tunnel. Returns
    its name. The token goes only to cloudflared, never to the log."""
    r = _win.quiet([_check(prog), "service", "install", token], timeout=timeout)
    if r.returncode != 0:
        said = ((r.stderr or "") + (r.stdout or "")).replace(token, "<token>").strip().splitlines()
        raise RuntimeError("cloudflared couldn't install its service: " + (said[-1][:300] if said else f"exit code {r.returncode}"))
    return "Cloudflared"


def service_uninstall(prog, timeout=120):
    """`cloudflared.exe service uninstall`: stops and takes away the service service_install made."""
    r = _win.quiet([_check(prog), "service", "uninstall"], timeout=timeout)
    if r.returncode != 0:
        said = ((r.stderr or "") + (r.stdout or "")).strip().splitlines()
        raise RuntimeError("cloudflared couldn't remove its service: " + (said[-1][:300] if said else f"exit code {r.returncode}"))
