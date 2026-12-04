"""Community page snapshot (1.38): keeps the page's summary in a git repository.

A website of your own (GitHub Pages, any static host) can read the live summary from the join
site (GET /join/_community.json) and fall back to a copy committed to its repository, so it still
shows the community when your servers are down. This module makes that copy: when the summary
changes (and on "Push now") it clones the repository, writes one JSON file, commits and pushes.

Any git host that takes an https address and an access token works (GitLab, GitHub, Gitea...);
nothing here knows which. The token is kept in DATA_DIR/community-token (readable by the panel
only), is never shown again (only its last four characters), and is handed to git through the
environment, so it isn't on a command line or in a URL. The snapshot has no status, players or
announcements, so it changes only when the admin changes something. Needs git on the machine.
"""
import base64
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time

from core import community, manager

TOKEN_FILE = "community-token"
STATE_FILE = "community-snapshot.json"
CHECK_EVERY = 600            # seconds between looks for a change
MIN_GAP = 60                 # seconds between two pushes
GIT_TIMEOUT = 90
_lock = threading.Lock()
_started = {"thread": None}


def _file(name):
    return os.path.join(manager.DATA_DIR, name)


def _read(name):
    try:
        with open(_file(name)) as f:
            return f.read().strip()
    except OSError:
        return ""


def token():
    return _read(TOKEN_FILE)


def set_token(value):
    os.makedirs(manager.DATA_DIR, exist_ok=True)
    value = str(value or "").strip()
    if not value:
        try:
            os.remove(_file(TOKEN_FILE))
        except OSError:
            pass
        return
    if len(value) > 500 or any(c.isspace() for c in value):
        raise community.CommunityError("The access token looks wrong: no spaces, and under 500 characters.")
    tmp = _file(TOKEN_FILE) + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(value)
    os.replace(tmp, _file(TOKEN_FILE))


def state():
    try:
        with open(_file(STATE_FILE)) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_state(**kw):
    cur = dict(state(), **kw)
    tmp = _file(STATE_FILE) + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cur, f)
    os.replace(tmp, _file(STATE_FILE))


def status():
    """For the admin's tab."""
    t, st = token(), state()
    return {"git": shutil.which("git") is not None, "has_token": bool(t), "token_hint": t[-4:] if t else "",
            "at": st.get("at"), "error": st.get("error") or "", "commit": st.get("commit") or ""}


def snapshot_files(cfg=None):
    """Files saved beside the JSON: the logo, when the admin uploaded one (1.38.3)."""
    cfg = cfg or community.load()
    got = community.logo() if cfg["logo_mode"] == "image" else None
    return {f"community-logo.{got[2]}": got[0]} if got else {}


def snapshot_text(cfg=None):
    """The JSON that would be saved, and its fingerprint (the logo counts too)."""
    from core import communitypage, joinsite
    import sys
    site = sys.modules[joinsite.__name__]
    cfg = cfg or community.load()
    views = communitypage.pick_views(site, cfg)
    data = communitypage.summary(site, cfg, views, live=False, base=joinsite.public_base() or "")
    text = json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    h = hashlib.sha256(text.encode())
    for name, blob in sorted(snapshot_files(cfg).items()):
        h.update(name.encode())
        h.update(blob)
    # the day it was saved, for the site's "last updated"; not part of the fingerprint, so a day
    # passing alone never makes a commit
    data["saved_at"] = time.strftime("%Y-%m-%d", time.gmtime())
    text = json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    return text, h.hexdigest()


def _clean_error(text, secret):
    text = str(text or "")
    for bad in (secret, base64.b64encode(f":{secret}".encode()).decode()) if secret else ():
        text = text.replace(bad, "***")
    low = text.lower()
    if "could not read username" in low or "authentication failed" in low or "http basic: access denied" in low \
            or "returned error: 401" in low:
        return ("The repository refused the user name and token: the token is wrong, has expired, or was made for "
                "another project. Make a new token for this repository and paste it again.")
    if "returned error: 403" in low or "you are not allowed to push" in low or "protected branch" in low \
            or "pre-receive hook declined" in low:
        return ("The token can read the repository but may not write to this branch. Give it write access "
                "(the write_repository scope, and a role that may push to the branch: Maintainer when the branch "
                "is protected).")
    if "remote branch" in low and "not found" in low:
        return "The branch wasn't found in the repository. Check its name, and that the repository isn't empty."
    if ("repository" in low and "not found" in low) or "returned error: 404" in low:
        return "The repository address wasn't found. Check it, including .git at the end."
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return (" ".join(lines[-3:]) or "git failed")[:300]


def _git(args, cwd, env, secret):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        r = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True,
                           timeout=GIT_TIMEOUT, creationflags=flags)
    except FileNotFoundError:
        raise community.CommunityError("git isn't installed on this machine.")
    except subprocess.TimeoutExpired:
        raise community.CommunityError("git took too long.")
    if r.returncode != 0:
        raise community.CommunityError(_clean_error(r.stderr or r.stdout, secret))
    return r.stdout


def push(cfg, text, secret, files=None):
    """Clone, write, commit, push. Returns the commit id, or '' when the file was already the same."""
    auth = base64.b64encode(f"{cfg['snapshot_user']}:{secret}".encode()).decode()
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="http.extraHeader",
               GIT_CONFIG_VALUE_0=f"Authorization: Basic {auth}", GIT_CONFIG_NOSYSTEM="1")
    work = tempfile.mkdtemp(prefix="rp-community-")
    try:
        repo = os.path.join(work, "repo")
        _git(["clone", "--quiet", "--depth", "1", "--branch", cfg["snapshot_branch"], "--", cfg["snapshot_url"], repo],
             work, env, secret)
        target = os.path.join(repo, *cfg["snapshot_path"].split("/"))
        if not os.path.abspath(target).startswith(os.path.abspath(repo) + os.sep):
            raise community.CommunityError("The file name must stay inside the repository.")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        folder = os.path.dirname(target)
        for name, blob in (files or {}).items():
            with open(os.path.join(folder, name), "wb") as f:
                f.write(blob)
        # an old logo (another type, or removed) goes
        for old in [n for n in os.listdir(folder) if n.startswith("community-logo.") and n not in (files or {})]:
            os.remove(os.path.join(folder, old))
        _git(["add", "-A", "--", os.path.relpath(folder, repo) if folder != repo else "."], repo, env, secret)
        if not _git(["status", "--porcelain"], repo, env, secret).strip():
            return ""
        _git(["-c", "user.name=RedstonePanel", "-c", "user.email=redstonepanel@localhost", "commit", "--quiet", "-m",
              "Update the community summary (RedstonePanel)"], repo, env, secret)
        _git(["push", "--quiet", "origin", "HEAD:refs/heads/" + cfg["snapshot_branch"]], repo, env, secret)
        return _git(["rev-parse", "--short", "HEAD"], repo, env, secret).strip()
    finally:
        shutil.rmtree(work, ignore_errors=True)


def sync(force=False, actor="the panel"):
    """Saves the snapshot if it changed (or force). Returns {"ok", "pushed", "error"}."""
    cfg = community.load()
    if not cfg["snapshot_on"] or not cfg["snapshot_url"]:
        return {"ok": False, "pushed": False, "error": "The snapshot is off."}
    secret = token()
    if not secret:
        return {"ok": False, "pushed": False, "error": "Add the repository's access token first."}
    with _lock:
        text, digest = snapshot_text(cfg)
        st = state()
        if not force and st.get("hash") == digest and not st.get("error"):
            return {"ok": True, "pushed": False, "error": ""}
        if time.time() - float(st.get("tried") or 0) < MIN_GAP and not force:
            return {"ok": True, "pushed": False, "error": ""}
        _save_state(tried=time.time())
        try:
            commit = push(cfg, text, secret, snapshot_files(cfg))
        except community.CommunityError as e:
            _save_state(error=str(e))
            manager.write_log(f"[COMMUNITY] The summary couldn't be saved to the repository: {e}")
            return {"ok": False, "pushed": False, "error": str(e)}
        _save_state(hash=digest, at=int(time.time()), error="", commit=commit or st.get("commit", ""))
        if commit:
            manager.write_log(f"[COMMUNITY] {actor} saved the community summary to the repository ({commit}).")
        return {"ok": True, "pushed": bool(commit), "error": ""}


def sync_soon():
    cfg = community.load()
    if cfg["snapshot_on"]:
        threading.Thread(target=lambda: sync(), name="community-snapshot", daemon=True).start()


def start():
    """Looks for a change every few minutes while the panel runs (called at startup)."""
    with _lock:
        t = _started["thread"]
        if t and t.is_alive():
            return

        def loop():
            while True:
                time.sleep(CHECK_EVERY)
                try:
                    sync()
                except Exception as e:                 # never let the loop die
                    manager.write_log(f"[COMMUNITY] snapshot check failed: {e}")
        _started["thread"] = threading.Thread(target=loop, name="community-snapshot-loop", daemon=True)
        _started["thread"].start()
