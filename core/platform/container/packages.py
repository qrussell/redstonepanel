"""Packages in the panel image: nothing is installed at run time. Servers get their Java from
their own images, and the panel is updated by pulling a new image (the panel shows the command);
apt in the image is the image build's, not the panel's."""
import os

from core.platform import paths
from core.platform.linux.packages import *       # noqa: F401,F403
from core.platform.linux.packages import PANEL_PACKAGE


def available():
    return False


def has_catalog():
    return False


def policy(package, timeout=30, env=None):
    return ""


def names(prefix, timeout=30):
    return []


def installed_version(package=PANEL_PACKAGE, timeout=10):
    """The image's version (RP_VERSION, set when the image is built) for the panel; None else."""
    if package != PANEL_PACKAGE:
        return None
    v = os.environ.get("RP_VERSION", "").strip()
    if v:
        return v
    try:
        with open(os.path.join(paths.APP_DIR, "debian", "changelog"), encoding="utf-8") as f:
            line = f.readline()
    except OSError:
        return None
    return line.split("(", 1)[1].split(")", 1)[0] if "(" in line and ")" in line else None
