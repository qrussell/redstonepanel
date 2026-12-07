"""One-click sign-in from the Start menu (1.38.8, Windows).

The Start menu's RedstonePanel runs a small helper as the person who clicked it. The helper asks
the panel for a ticket over a local channel where the system says who is asking
(system.serve_local_signin: a named pipe on Windows), then opens the browser at
`login.html#oneclick=<ticket>`, and the sign-in page trades the ticket for a session.

Tickets: random, one use, 2 minutes, kept only in memory (as a hash), at most 3 per account.
They are redeemed only by a browser on this computer: the connection itself comes from loopback,
with no proxy headers, at a localhost address (a reverse proxy or Cloudflare Tunnel on this
machine also connects from loopback, but adds forwarding headers and uses the public name).
The ticket stands for the password only: an account with two-factor still types its code.
Design: docs/design/start-menu-sign-in.md.
"""
import hashlib
import hmac
import ipaddress
import secrets
import threading
import time

from core import auth, twofactor
from core import settings as panel_settings
from core.platform import system

TICKET_SECONDS = 120
PER_ACCOUNT = 3
SETTING = "start_menu_sign_in"
LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]", "::1")
PROXY_HEADERS = ("x-forwarded-for", "x-forwarded-host", "forwarded", "x-real-ip", "cf-connecting-ip")

_tickets = {}          # sha256 hex -> (account, expires)
_lock = threading.Lock()


class OneClickError(ValueError):
    """Refused (message is safe to show)."""


def supported():
    return bool(getattr(system, "LOCAL_SIGNIN", False))


def enabled(settings=None):
    s = settings or panel_settings.load()
    return supported() and bool(s.get(SETTING, True))


def _hash(ticket):
    return hashlib.sha256(str(ticket).encode()).hexdigest()


def _prune(now):
    for h in [h for h, (_a, exp) in _tickets.items() if exp <= now]:
        del _tickets[h]


def ask(account):
    """What the local channel answers the helper for `account` (the system's name for the
    caller): ("ok", ticket), ("no", reason) or ("off", "")."""
    if not enabled():
        return "off", ""
    name = system.canonical_account(account) or ""
    if not name or not auth.linux_user_allowed(name):
        who = name or str(account or "?")
        return "no", (f"Your Windows account ({who}) isn't an administrator or in the RedstonePanel "
                      "group. Sign in with a panel account.")
    ticket = secrets.token_urlsafe(32)
    now = time.time()
    with _lock:
        _prune(now)
        mine = sorted((exp, h) for h, (a, exp) in _tickets.items() if a == name)
        for _exp, h in mine[:max(0, len(mine) - PER_ACCOUNT + 1)]:
            del _tickets[h]
        _tickets[_hash(ticket)] = (name, now + TICKET_SECONDS)
    return "ok", ticket


def local_request(peer, headers):
    """True when the request comes from a browser on this computer, straight to the panel."""
    try:
        if not peer or not ipaddress.ip_address(peer).is_loopback:
            return False
    except ValueError:
        return False
    if any(headers.get(h) for h in PROXY_HEADERS):
        return False
    host = (headers.get("host") or "").strip().lower()
    if host.startswith("["):
        host = host[:host.find("]") + 1] if "]" in host else host
    else:
        host = host.rsplit(":", 1)[0] if host.count(":") == 1 else host
    return host in LOCAL_HOSTS


def redeem(ticket, peer, headers):
    """The session identity for a ticket (dict(identity, pending=True) when two-factor is on),
    or raises OneClickError. Right or wrong, a ticket is gone after this."""
    ip = peer or "unknown"
    keys = (f"ip:{ip}",)
    if not supported():
        raise OneClickError("One-click sign-in from the Start menu is for panels on Windows.")
    if not enabled():
        raise OneClickError("One-click sign-in is turned off (Panel Settings > Basics > Sign-in).")
    if not local_request(peer, headers):
        raise OneClickError("One-click sign-in works only in a browser on the panel's own computer.")
    if auth.throttled(keys):
        raise OneClickError("Too many failed sign-in attempts. Try again in a few minutes.")
    now = time.time()
    found = None
    if isinstance(ticket, str) and 20 <= len(ticket) <= 100:
        h = _hash(ticket)
        with _lock:
            _prune(now)
            for known in list(_tickets):
                if hmac.compare_digest(known, h):
                    found = _tickets.pop(known)
                    break
    if not found:
        auth.record_fail(keys)
        raise OneClickError("This one-click sign-in has expired or was already used. Open RedstonePanel "
                            "from the Start menu again, or sign in below.")
    name = found[0]
    if auth.account_role("linux", name) is None:
        raise OneClickError("This account can't sign in to the panel any more.")
    identity = {"u": name, "src": "linux", "v": 0}
    if twofactor.is_enabled(twofactor.account_key("linux", name)):
        return dict(identity, pending=True)          # the code still comes next
    auth.clear_fails(keys)
    return identity


def start(log=print):
    """At panel start (run.py): serve the local channel. When the setting is off it answers "off",
    so turning it on or off needs no restart."""
    if not supported():
        return False
    try:
        return system.serve_local_signin(ask, log)
    except Exception as e:                       # noqa: BLE001
        log(f"[AUTH] Couldn't start one-click sign-in: {e}")
        return False


def reset():
    """Tests: forget every ticket."""
    with _lock:
        _tickets.clear()
