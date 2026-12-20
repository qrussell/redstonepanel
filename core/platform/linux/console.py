"""Typing into a game server's console on Linux.

Bedrock Dedicated Server has no RCON, so its unit runs it inside `screen` and commands are
"stuffed" into that session as the `minecraft` account. Java servers use RCON instead.

A Bedrock server in a Docker or Podman container (1.42) has its screen session held by root (the
unit has no User=; screen wraps the container's stdin), so commands go to root's session when
there is one for the server.
"""
import os
import shutil
import subprocess

PROGRAM = "screen"
ACCOUNT = "minecraft"
SESSIONS = "/run/screen"             # screen's socket folders, one per account: S-<account>


def available():
    """True when the program that holds consoles is installed."""
    return bool(shutil.which(PROGRAM))


def program():
    return shutil.which(PROGRAM)


def send_command(server, text, program_path=PROGRAM):
    """The command line that types `text` and Enter into the server's console."""
    return ["sudo", "-u", ACCOUNT, program_path, "-S", server, "-p", "0", "-X", "stuff", text + "\r"]


def _session_account(server, sessions=None):
    """"root" when root holds a screen session named for the server (a container server), else
    the game account."""
    try:
        names = os.listdir(os.path.join(sessions or SESSIONS, "S-root"))
    except OSError:
        return ACCOUNT
    return "root" if any(n.split(".", 1)[-1] == server for n in names) else ACCOUNT


def send(server, text, timeout=None, run=None, find=True):
    """Types `text` and Enter into the server's console. Returns the CompletedProcess, or None
    when there is no console program. find=False runs "screen" from PATH without looking for
    it first (the unit's stop hook, where PATH is systemd's)."""
    path = PROGRAM
    if find:
        path = program()
        if not path:
            return None
    kw = {"capture_output": True, "text": True}
    if timeout is not None:
        kw["timeout"] = timeout
    cmd = send_command(server, text, path)
    if _session_account(server) == "root":
        cmd = cmd[3:]                                  # the panel is root: no sudo for root's session
    return (run or subprocess.run)(cmd, **kw)


def start_command(server, folder, command="./bedrock_server", program_path="/usr/bin/screen"):
    """What the server's unit runs so its console can be typed into and is logged to
    <folder>/server.log."""
    return f"{program_path} -c {folder}/screenrc -L -Logfile {folder}/server.log -DmS {server} {command}"
