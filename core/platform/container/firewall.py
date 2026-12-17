"""The firewall in the panel image: ufw isn't in the image, so the panel opens nothing itself and
the Firewall page says which ports to allow on the machine (as on Linux without ufw)."""
from core.platform.linux.firewall import *       # noqa: F401,F403


def installed():
    return False
