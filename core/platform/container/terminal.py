"""The panel's terminal isn't offered in the panel image: a shell there would be a shell in the
panel's own container, which holds the Docker socket."""
from core.platform.linux.terminal import *       # noqa: F401,F403


def supported():
    return False


def check_password(user, password):
    return False


def spawn(user, rows, cols, remote_host):
    raise OSError("The terminal isn't available when the panel runs in Docker.")
