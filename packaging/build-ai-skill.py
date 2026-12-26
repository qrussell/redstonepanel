#!/usr/bin/env python3
"""Builds the AI assistant skill: dist/redstonepanel-ai-skill.zip.

    python3 packaging/build-ai-skill.py [output-dir]

The skill helps an AI assistant (Claude, or any assistant that reads Agent Skills) set up and
troubleshoot RedstonePanel, and report bugs and request features on GitHub. It is attached to every
GitLab and GitHub release, so https://github.com/qrussell/redstonepanel/releases/latest/download/
redstonepanel-ai-skill.zip is always the newest one.

The zip holds one folder, redstonepanel/, with:
  SKILL.md and references/*.md   from packaging/ai-skill/redstonepanel/ ({{VERSION}} = the panel's version)
  references/guide/              the user guide (docs/guide/, Markdown only; pictures stay online)
  references/wiki/               the overview pages (How it works, Architecture, FAQ, Features, Roadmap)

The version comes from debian/changelog. The zip is reproducible (fixed times, sorted names).
Standard library only.
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "packaging", "ai-skill", "redstonepanel")
GUIDE = os.path.join(ROOT, "docs", "guide")
WIKI = os.path.join(ROOT, "docs", "wiki")
WIKI_PAGES = ("How-It-Works.md", "Architecture.md", "FAQ.md", "Features.md", "Roadmap.md")
SLUG = "redstonepanel"
ZIP_NAME = "redstonepanel-ai-skill.zip"


def version():
    with open(os.path.join(ROOT, "debian", "changelog"), encoding="utf-8") as f:
        m = re.match(r"redstonepanel \((\d+\.\d+\.\d+)\)", f.readline())
    if not m:
        sys.exit("debian/changelog's first line has no X.Y.Z version.")
    return m.group(1)


def files():
    """(path in the zip, source file, stamp the version) for every file, sorted."""
    out = []
    for d, _, names in os.walk(SRC):
        for n in names:
            full = os.path.join(d, n)
            out.append((os.path.relpath(full, SRC).replace(os.sep, "/"), full, True))
    for d, dirs, names in os.walk(GUIDE):
        dirs[:] = [x for x in dirs if x != "images"]
        for n in names:
            if n.endswith(".md"):
                full = os.path.join(d, n)
                out.append(("references/guide/" + os.path.relpath(full, GUIDE).replace(os.sep, "/"), full, False))
    for n in WIKI_PAGES:
        out.append(("references/wiki/" + n, os.path.join(WIKI, n), False))
    return sorted(out)


def build(out_dir):
    v = version()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, ZIP_NAME)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, full, stamp in files():
            with open(full, "rb") as f:
                data = f.read()
            if stamp:
                data = data.replace(b"{{VERSION}}", v.encode())
            info = zipfile.ZipInfo(f"{SLUG}/{name}", (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    return path


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist")))
