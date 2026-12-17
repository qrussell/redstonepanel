"""cloudflared in the panel image: not installed by the panel. A tunnel runs as its own container
beside the panel (Cloudflare's cloudflare/cloudflared image, with the tunnel's token); the
panel's routes and names work the same once the tunnel points at the panel's ports."""
from core.platform.linux.tunnel import *         # noqa: F401,F403


def find(timeout=10):
    return []


def restart(service, timeout=60):
    raise OSError("cloudflared runs in its own container next to the panel; restart that container.")


def install_hint():
    return ("When the panel runs in Docker, run cloudflared as its own container next to it: "
            "docker run -d --name cloudflared --restart unless-stopped --network host "
            "cloudflare/cloudflared tunnel run --token <token>")


def program():
    return ""


def install_program(timeout=900):
    raise OSError(install_hint())


def uninstall_program(added, timeout=600):
    raise OSError("cloudflared isn't installed in the panel's container.")


def service_install(prog, token, timeout=120):
    raise OSError(install_hint())


def service_uninstall(prog, timeout=120):
    raise OSError("Remove the cloudflared container next to the panel instead.")
