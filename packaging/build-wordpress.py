#!/usr/bin/env python3
"""Builds the WordPress plugin zip: dist/redstonepanel-community-<plugin version>.zip.

    python3 packaging/build-wordpress.py [output-dir]
    python3 packaging/build-wordpress.py --wporg [output-dir]   -> <output-dir>/wporg/redstonepanel-community.zip

--wporg is the optional WordPress.org build (packaging/wordpress/RELEASING.md): the same plugin without
the GitHub updater (WordPress.org delivers updates itself and doesn't allow plugins to update from
elsewhere); the zip has no version in its name, as the directory expects.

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


WPORG_LEAVE_OUT = {"includes/class-rpc-updater.php"}


def version():
    with open(os.path.join(SRC, SLUG + ".php"), encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"^\s*\*\s*Version:\s*(\d+\.\d+\.\d+)\s*$", text, re.M)
    c = re.search(r"define\(\s*'RSPC_VERSION',\s*'([^']+)'", text)
    with open(os.path.join(SRC, "readme.txt"), encoding="utf-8") as f:
        t = re.search(r"^Stable tag:\s*(\S+)\s*$", f.read(), re.M)
    if not m or not c or m.group(1) != c.group(1):
        sys.exit("The plugin header Version and RSPC_VERSION must be the same X.Y.Z.")
    if not t or t.group(1) != m.group(1):
        sys.exit("readme.txt Stable tag must be the plugin version " + m.group(1) + ".")
    return m.group(1)


def build(out_dir, wporg=False):
    v = version()
    if wporg:
        out_dir = os.path.join(out_dir, "wporg")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{SLUG}.zip" if wporg else f"{SLUG}-{v}.zip")
    files = sorted(os.path.join(d, n) for d, _, ns in os.walk(SRC) for n in ns
                   if not (wporg and os.path.relpath(os.path.join(d, n), SRC).replace(os.sep, "/") in WPORG_LEAVE_OUT))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for full in files:
            info = zipfile.ZipInfo(f"{SLUG}/{os.path.relpath(full, SRC).replace(os.sep, '/')}", (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(full, "rb") as f:
                z.writestr(info, f.read())
    return path


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--wporg"]
    print(build(args[0] if args else os.path.join(ROOT, "dist"), wporg="--wporg" in sys.argv[1:]))
