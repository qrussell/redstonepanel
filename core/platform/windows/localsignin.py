"""One-click sign-in from the Start menu (1.38.8): the local pipe the shortcut's helper asks.

The panel service (the system account) serves \\\\.\\pipe\\RedstonePanel-SignIn. The Start menu's
RedstonePanel runs packaging/windows/open_panel.py as the person who clicked it; the helper
connects, writes one line, and gets one line back: "ok <ticket>", "no <reason>" or "off". Who is
asking comes from Windows (the pipe client's token), never from what the helper writes.

- Local only: PIPE_REJECT_REMOTE_CLIENTS, and the pipe's DACL denies Network logons, gives the
  system full control and gives Interactive logons (people at the PC, Remote Desktop included)
  only read and write-data: not FILE_CREATE_PIPE_INSTANCE, so nobody else can serve this name
  while the panel does. FILE_FLAG_FIRST_PIPE_INSTANCE refuses to start if someone else got there
  first, and the helper checks that the pipe's server runs in session 0 (services).
- The helper connects at Identification level: the panel can read the caller's SID, not act as it.
- Only real user accounts (S-1-5-21-..., Entra ID S-1-12-1-...) get an answer other than "no".

Standard library and ctypes. Nothing here touches Windows when the module is imported.
"""
import ctypes
import threading
import time
from ctypes import wintypes

PIPE_NAME = "\\\\.\\pipe\\RedstonePanel-SignIn"
# Deny Network, system: everything, Interactive: FILE_GENERIC_READ | FILE_WRITE_DATA (0x12008B)
PIPE_SDDL = "D:P(D;;GA;;;NU)(A;;GA;;;SY)(A;;0x12008b;;;IU)"
USER_SID_PREFIXES = ("S-1-5-21-", "S-1-12-1-")
MAX_INSTANCES = 4
CLIENT_SECONDS = 5

PIPE_ACCESS_DUPLEX = 0x3
FILE_FLAG_FIRST_PIPE_INSTANCE = 0x00080000
PIPE_TYPE_BYTE, PIPE_WAIT, PIPE_REJECT_REMOTE_CLIENTS = 0x0, 0x0, 0x8
ERROR_PIPE_CONNECTED = 535
TOKEN_QUERY = 0x0008
TOKEN_USER_CLASS = 1

_state = {"thread": None}


def is_user_sid(sid):
    return isinstance(sid, str) and sid.startswith(USER_SID_PREFIXES)


def answer_line(kind, text=""):
    """The one line the pipe sends back (bytes, newline-ended, no line breaks inside)."""
    text = " ".join(str(text).split())[:300]
    return (f"{kind} {text}".strip() + "\n").encode("utf-8")


class _SA(ctypes.Structure):
    _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p),
                ("bInheritHandle", wintypes.BOOL)]


def _apis():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    a = ctypes.WinDLL("advapi32", use_last_error=True)
    H, B, D = wintypes.HANDLE, wintypes.BOOL, wintypes.DWORD
    k.CreateNamedPipeW.restype = H
    k.CreateNamedPipeW.argtypes = [wintypes.LPCWSTR, D, D, D, D, D, D, ctypes.c_void_p]
    k.ConnectNamedPipe.restype = B
    k.ConnectNamedPipe.argtypes = [H, ctypes.c_void_p]
    k.DisconnectNamedPipe.restype = B
    k.DisconnectNamedPipe.argtypes = [H]
    k.ReadFile.restype = B
    k.ReadFile.argtypes = [H, ctypes.c_void_p, D, ctypes.POINTER(D), ctypes.c_void_p]
    k.WriteFile.restype = B
    k.WriteFile.argtypes = [H, ctypes.c_void_p, D, ctypes.POINTER(D), ctypes.c_void_p]
    k.FlushFileBuffers.restype = B
    k.FlushFileBuffers.argtypes = [H]
    k.CloseHandle.restype = B
    k.CloseHandle.argtypes = [H]
    k.GetCurrentThread.restype = H
    k.GetCurrentThread.argtypes = []
    k.LocalFree.restype = ctypes.c_void_p
    k.LocalFree.argtypes = [ctypes.c_void_p]
    a.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = B
    a.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        wintypes.LPCWSTR, D, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
    a.ImpersonateNamedPipeClient.restype = B
    a.ImpersonateNamedPipeClient.argtypes = [H]
    a.RevertToSelf.restype = B
    a.RevertToSelf.argtypes = []
    a.OpenThreadToken.restype = B
    a.OpenThreadToken.argtypes = [H, D, B, ctypes.POINTER(H)]
    a.GetTokenInformation.restype = B
    a.GetTokenInformation.argtypes = [H, ctypes.c_int, ctypes.c_void_p, D, ctypes.POINTER(D)]
    a.ConvertSidToStringSidW.restype = B
    a.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR)]
    a.LookupAccountSidW.restype = B
    a.LookupAccountSidW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, wintypes.LPWSTR, ctypes.POINTER(D),
                                    wintypes.LPWSTR, ctypes.POINTER(D), ctypes.POINTER(D)]
    return k, a


def _client_sid_and_name(k, a, h):
    """(SID string, "DOMAIN\\name") of the pipe's client, or (None, None). The caller has read
    from the pipe already (Windows refuses to impersonate before that)."""
    if not a.ImpersonateNamedPipeClient(h):
        return None, None
    tok = wintypes.HANDLE()
    try:
        ok = a.OpenThreadToken(k.GetCurrentThread(), TOKEN_QUERY, True, ctypes.byref(tok))
    finally:
        if not a.RevertToSelf():                 # never go on acting as the client
            raise SystemExit("RevertToSelf failed")
    if not ok:
        return None, None
    try:
        need = wintypes.DWORD()
        a.GetTokenInformation(tok, TOKEN_USER_CLASS, None, 0, ctypes.byref(need))
        if not need.value or need.value > 4096:
            return None, None
        buf = ctypes.create_string_buffer(need.value)
        if not a.GetTokenInformation(tok, TOKEN_USER_CLASS, buf, need, ctypes.byref(need)):
            return None, None
        psid = ctypes.c_void_p.from_buffer(buf).value          # TOKEN_USER.User.Sid
        text = wintypes.LPWSTR()
        if not a.ConvertSidToStringSidW(psid, ctypes.byref(text)):
            return None, None
        try:
            sid = text.value
        finally:
            k.LocalFree(ctypes.cast(text, ctypes.c_void_p))
        name = ctypes.create_unicode_buffer(256)
        cch = wintypes.DWORD(256)
        dom = ctypes.create_unicode_buffer(256)
        cchd = wintypes.DWORD(256)
        use = wintypes.DWORD()
        if not a.LookupAccountSidW(None, psid, name, ctypes.byref(cch), dom, ctypes.byref(cchd), ctypes.byref(use)):
            return sid, None
        return sid, (f"{dom.value}\\{name.value}" if dom.value else name.value)
    finally:
        k.CloseHandle(tok)


def _serve_one(k, a, h, ask, log):
    """One client: read its line, find who it is, write the answer, hang up."""
    timer = threading.Timer(CLIENT_SECONDS, lambda: k.DisconnectNamedPipe(h))   # a silent client
    timer.daemon = True
    timer.start()
    try:
        buf, n = ctypes.create_string_buffer(64), wintypes.DWORD()
        if not k.ReadFile(h, buf, 64, ctypes.byref(n), None) or not n.value:
            return
        if buf.raw[:n.value].strip() != b"ticket":
            reply = answer_line("no", "Unknown request.")
        else:
            sid, account = _client_sid_and_name(k, a, h)
            if not is_user_sid(sid) or not account:
                reply = answer_line("no", "Only a person's Windows account can sign in this way.")
            else:
                try:
                    kind, text = ask(account)
                except Exception as e:                       # noqa: BLE001
                    log(f"[AUTH] One-click sign-in: {e}")
                    kind, text = "no", "The panel couldn't make a sign-in ticket."
                reply = answer_line(kind, text)
        written = wintypes.DWORD()
        k.WriteFile(h, reply, len(reply), ctypes.byref(written), None)
        k.FlushFileBuffers(h)
    finally:
        timer.cancel()
        k.DisconnectNamedPipe(h)
        k.CloseHandle(h)


def _loop(ask, log):
    k, a = _apis()
    sd = ctypes.c_void_p()
    if not a.ConvertStringSecurityDescriptorToSecurityDescriptorW(PIPE_SDDL, 1, ctypes.byref(sd), None):
        log(f"[AUTH] One-click sign-in is off: couldn't make the pipe's permissions ({ctypes.get_last_error()}).")
        return
    sa = _SA(ctypes.sizeof(_SA), sd, False)
    invalid = wintypes.HANDLE(-1).value
    first, warned = True, False
    while True:
        flags = PIPE_ACCESS_DUPLEX | (FILE_FLAG_FIRST_PIPE_INSTANCE if first else 0)
        h = k.CreateNamedPipeW(PIPE_NAME, flags, PIPE_TYPE_BYTE | PIPE_WAIT | PIPE_REJECT_REMOTE_CLIENTS,
                               MAX_INSTANCES, 512, 512, 0, ctypes.byref(sa))
        if not h or h == invalid:
            err = ctypes.get_last_error()
            if first and not warned:
                log(f"[AUTH] One-click sign-in: the pipe is taken by another program (error {err}); "
                    "trying again every 30 seconds.")
                warned = True
            time.sleep(30 if first else 1)
            continue
        first = False
        if not k.ConnectNamedPipe(h, None) and ctypes.get_last_error() != ERROR_PIPE_CONNECTED:
            k.CloseHandle(h)
            continue
        threading.Thread(target=_serve_one, args=(k, a, h, ask, log), name="signin-pipe-client",
                         daemon=True).start()


def serve(ask, log=print):
    """Starts serving the pipe in the background (once). ask(account) -> (kind, text)."""
    if _state["thread"] and _state["thread"].is_alive():
        return False
    t = threading.Thread(target=_loop, args=(ask, log), name="signin-pipe", daemon=True)
    _state["thread"] = t
    t.start()
    return True
