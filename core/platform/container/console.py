"""Consoles in the panel image: Bedrock servers (the only ones without RCON) aren't offered in
the image yet, so there is no console program."""
from core.platform.linux.console import *        # noqa: F401,F403


def available():
    return False


def program():
    return None


def send(server, text, timeout=None, run=None, find=True):
    return None
