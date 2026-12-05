#!/usr/bin/env python3
"""Builds the WordPress plugin zip: dist/redstonepanel-community-<plugin version>.zip.

    python3 packaging/build-wordpress.py [output-dir]

The plugin version comes from the plugin's own header (packaging/wordpress/redstonepanel-community/
redstonepanel-community.php), not from the panel's version: it changes only when the plugin changes.
The same zip is attached to every release; the plugin's updater offers an update only when the
version in the zip name is higher than the one installed. The zip is reproducible (fixed times).
Standard library only.
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "packaging", "wordpress", "redstonepanel-community")
SLUG = "redstonepanel-community"


def version():
    with open(os.path.join(SRC, SLUG + ".php"), encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"^\s*\*\s*Version:\s*(\d+\.\d+\.\d+)\s*$", text, re.M)
    c = re.search(r"define\(\s*'RPC_VERSION',\s*'([^']+)'", text)
    if not m or not c or m.group(1) != c.group(1):
        sys.exit("The plugin header Version and RPC_VERSION must be the same X.Y.Z.")
    return m.group(1)


def build(out_dir):
    v = version()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{SLUG}-{v}.zip")
    files = sorted(os.path.join(d, n) for d, _, ns in os.walk(SRC) for n in ns)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for full in files:
            info = zipfile.ZipInfo(f"{SLUG}/{os.path.relpath(full, SRC).replace(os.sep, '/')}", (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(full, "rb") as f:
                z.writestr(info, f.read())
    return path


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist")))
