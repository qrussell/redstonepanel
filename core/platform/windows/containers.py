"""Docker and Podman on Windows panels: not available yet (docs/design/docker.md, choice 3: after
1.43, reusing the panel image's driver with Docker Desktop). Every function answers "none"."""
RUNTIMES = ("docker", "podman")
PULL_TIMEOUT = 1800
_NOT = "Docker and Podman servers aren't available on Windows panels yet."


def program(runtime):
    return None


def snap_docker():
    return False


def info(timeout=10):
    return {rt: {"installed": False, "running": False, "version": None, "snap": False} for rt in RUNTIMES}


def pull(runtime, image, timeout=PULL_TIMEOUT):
    raise FileNotFoundError(_NOT)


def has_image(runtime, image, timeout=30):
    return False


def create(runtime, args, timeout=120):
    raise FileNotFoundError(_NOT)


def remove(runtime, name, timeout=120):
    raise FileNotFoundError(_NOT)


def inspect(runtime, name, timeout=30):
    return None


def run_tool(runtime, args, log_path=None, timeout=None):
    raise FileNotFoundError(_NOT)


def game_ids(account="minecraft"):
    return None
