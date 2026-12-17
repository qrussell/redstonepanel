"""The platform layer: everything the panel asks of the operating system goes through here.

Until 1.21 the panel called `systemctl`, `ufw`, `screen`, `apt` and friends from wherever it
needed them. Those calls now live in one place per system, so a second system is a second folder
next to `linux/`, not a change to every feature. `windows/` is that second system (from
1.22).

    from core.platform import services, firewall, console, packages, system, certs, terminal, tunnel, paths

    services.start("minecraft-java")        # systemctl start minecraft-java.service
    firewall.allow(25565, "tcp")            # ufw allow 25565/tcp
    console.send("minecraft-bedrock", "save hold")

Each name is a small stand-in that hands the call to the system in use, so
`from core.platform import services` keeps working after `use("fake")` in a test.

What each area is for:

    services   game server and panel services, schedules (timers), their logs
    firewall   opening and closing ports
    console    typing a command into a server that has no RCON (Bedrock)
    packages   the system's package manager: Java, and the panel's own package
    system     this machine: addresses, accounts, file ownership
    certs      making and checking certificates
    terminal   the panel's terminal (1.21.10): checking an account's password, a login shell
    tunnel     cloudflared (1.29): finding its service, restarting it, checking its file
    containers Docker and Podman (1.40): pulling images, making and inspecting containers
    paths      where things live (core/platform/paths.py)

Rules for code outside this package:
  * never run a system program yourself (tests/test_platform.py checks the source for it);
  * never write a system path as a string; take it from `paths`;
  * catch `CommandError` (the program is missing, timed out or couldn't be run).
"""
import importlib
import os
import subprocess

from core.platform import paths            # noqa: F401  (re-exported)

# What a platform call raises when its program is missing, can't be run or times out.
CommandError = (OSError, subprocess.SubprocessError)
TimeoutExpired = subprocess.TimeoutExpired

AREAS = ("services", "firewall", "console", "packages", "system", "certs", "terminal", "tunnel", "containers")
SYSTEMS = ("linux", "windows", "container", "fake")

_state = {"name": None, "areas": {}}


def default_system():
    """The system this machine runs: "windows" (from 1.22), "container" (the panel image, 1.41:
    RP_PLATFORM=container, set by the image and never guessed) or "linux"."""
    return paths.SYSTEM


def use(name=None):
    """Switches every area to another system ("linux", or "fake" for tests). Returns the name."""
    name = name or default_system()
    if name not in SYSTEMS:
        raise ValueError(f"Unknown platform '{name}'.")
    _state["areas"] = {a: importlib.import_module(f"core.platform.{name}.{a}") for a in AREAS}
    _state["name"] = name
    return name


def name():
    """"linux", "windows", "container" or "fake"."""
    if _state["name"] is None:
        use()
    return _state["name"]


def area(which):
    """The module doing `which` ("services", ...) on the system in use."""
    if _state["name"] is None:
        use()
    return _state["areas"][which]


_before_start = []


def on_before_start(fn):
    """Sleep mode (1.26): fn(unit_name) runs before any game server or unit is started or
    restarted through services, so the panel can let go of a port it holds for it."""
    if fn not in _before_start:
        _before_start.append(fn)


def before_start(unit_name):
    """Called by each system's services.control() for start and restart. Never raises."""
    for fn in list(_before_start):
        try:
            fn(unit_name)
        except Exception:
            pass


class _Area:
    """`services.start(...)` -> the current system's services.start(...)."""

    def __init__(self, which):
        object.__setattr__(self, "_which", which)

    def __getattr__(self, attr):
        return getattr(area(self._which), attr)

    def __setattr__(self, attr, value):          # so mock.patch.object(services, "start", ...) works
        setattr(area(self._which), attr, value)

    def __delattr__(self, attr):
        delattr(area(self._which), attr)

    def __repr__(self):
        return f"<core.platform.{name()}.{self._which}>"


services = _Area("services")
firewall = _Area("firewall")
console = _Area("console")
packages = _Area("packages")
system = _Area("system")
certs = _Area("certs")
terminal = _Area("terminal")
tunnel = _Area("tunnel")
containers = _Area("containers")

__all__ = ["services", "firewall", "console", "packages", "system", "certs", "terminal", "tunnel", "containers", "paths",
           "CommandError", "TimeoutExpired", "use", "name", "area", "on_before_start", "before_start"]
