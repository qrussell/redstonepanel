"""RedstonePanel in the Start menu (1.38.8): open the panel, signed in with one click.

Run by the Start menu shortcut as `pythonw.exe -X utf8 -B open_panel.py`, as the person who
clicked it (no console window). It asks the panel service for a one-use sign-in ticket over the
local pipe \\\\.\\pipe\\RedstonePanel-SignIn, where Windows tells the panel who is asking, and
opens the browser at the panel's sign-in page with the ticket after "#" (never sent to a
server or written to a log; the page removes it from the address bar at once). Whatever goes
wrong, it opens the panel's plain address instead, as the shortcut did before 1.38.8.

Standard library only: it runs from the installer's embedded Python and imports nothing of the
panel. Design: docs/design/start-menu-sign-in.md.
"""
import os
import re
import sys
import urllib.parse

PIPE = "\\\\.\\pipe\\RedstonePanel-SignIn"
LINK = "RedstonePanel.url"
DEFAULT_URL = "http://localhost:8080/"
URL_RE = re.compile(r"^https?://(localhost|127\.0\.0\.1|\[::1\])(:\d{1,5})?/$")
TICKET_RE = re.compile(r"^[A-Za-z0-9_-]{20,100}$")

# FILE_GENERIC_READ | FILE_WRITE_DATA: exactly what the pipe gives people at the PC. GENERIC_WRITE
# would also ask for FILE_CREATE_PIPE_INSTANCE, which nobody but the panel has, and be refused.
PIPE_ACCESS = 0x0012008B
OPEN_EXISTING = 3
SECURITY_SQOS_PRESENT, SECURITY_IDENTIFICATION = 0x00100000, 0x00010000
ERROR_PIPE_BUSY = 231
LAST_ERROR = {"where": "", "code": 0}      # why ask_pipe() gave None (for tests and diagnosis)


def program_folder():
    """Program Files\\RedstonePanel (this file is app\\packaging\\windows\\open_panel.py in it)."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(here)))


def panel_url(folder=None):
    """The address the panel wrote in RedstonePanel.url (it follows the port and HTTPS), only
    ever a localhost one."""
    try:
        with open(os.path.join(folder or program_folder(), LINK), encoding="utf-8") as f:
            for line in f:
                if line.startswith("URL="):
                    url = line[4:].strip()
                    if not url.endswith("/"):
                        url += "/"
                    if URL_RE.match(url):
                        return url
    except OSError:
        pass
    return DEFAULT_URL


def parse_reply(raw):
    """("ok", ticket) / ("no", reason) / ("off", "") from the pipe's one line, else None."""
    try:
        line = raw.decode("utf-8").split("\n", 1)[0].strip()
    except (UnicodeDecodeError, AttributeError):
        return None
    kind, _, text = line.partition(" ")
    if kind == "ok" and TICKET_RE.match(text):
        return "ok", text
    if kind == "no":
        return "no", text[:300]
    if kind == "off":
        return "off", ""
    return None


def target(url, reply):
    """What to open for the pipe's answer."""
    if reply and reply[0] == "ok":
        return f"{url}static/login.html#oneclick={reply[1]}"
    if reply and reply[0] == "no" and reply[1]:
        return f"{url}static/login.html#oneclick-refused={urllib.parse.quote(reply[1])}"
    return url


def ask_pipe(timeout_ms=2000):
    """The panel's raw answer (bytes), or None."""
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    H, B, D = wintypes.HANDLE, wintypes.BOOL, wintypes.DWORD
    k.CreateFileW.restype = H
    k.CreateFileW.argtypes = [wintypes.LPCWSTR, D, D, ctypes.c_void_p, D, D, H]
    k.WaitNamedPipeW.restype = B
    k.WaitNamedPipeW.argtypes = [wintypes.LPCWSTR, D]
    k.GetNamedPipeServerSessionId.restype = B
    k.GetNamedPipeServerSessionId.argtypes = [H, ctypes.POINTER(wintypes.ULONG)]
    k.WriteFile.restype = B
    k.WriteFile.argtypes = [H, ctypes.c_void_p, D, ctypes.POINTER(D), ctypes.c_void_p]
    k.ReadFile.restype = B
    k.ReadFile.argtypes = [H, ctypes.c_void_p, D, ctypes.POINTER(D), ctypes.c_void_p]
    k.CloseHandle.restype = B
    k.CloseHandle.argtypes = [H]
    invalid = wintypes.HANDLE(-1).value

    def failed(where):
        LAST_ERROR.update(where=where, code=ctypes.get_last_error())
        return None
    h = None
    for _attempt in range(2):
        # Identification level: the panel may read who we are, never act as us
        h = k.CreateFileW(PIPE, PIPE_ACCESS, 0, None, OPEN_EXISTING,
                          SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION, None)
        if h and h != invalid:
            break
        h = None
        if ctypes.get_last_error() != ERROR_PIPE_BUSY or not k.WaitNamedPipeW(PIPE, timeout_ms):
            return failed("open")
    if not h:
        return failed("busy")
    try:
        # Only a service (session 0) may answer: a program someone started can't stand in for the panel
        session = wintypes.ULONG(1)
        if not k.GetNamedPipeServerSessionId(h, ctypes.byref(session)) or session.value != 0:
            return failed(f"server session {session.value}")
        req, n = b"ticket\n", D()
        if not k.WriteFile(h, req, len(req), ctypes.byref(n), None):
            return failed("write")
        data, buf = b"", ctypes.create_string_buffer(512)
        while len(data) < 1024 and b"\n" not in data:
            if not k.ReadFile(h, buf, 512, ctypes.byref(n), None) or not n.value:
                break
            data += buf.raw[:n.value]
        return data or failed("read")
    finally:
        k.CloseHandle(h)


def main():
    url = panel_url()
    try:
        reply = parse_reply(ask_pipe())
    except Exception:                    # noqa: BLE001  (an old panel, no pipe, anything: plain address)
        reply = None
    os.startfile(target(url, reply))     # the default browser
    return 0


if __name__ == "__main__":
    sys.exit(main())
