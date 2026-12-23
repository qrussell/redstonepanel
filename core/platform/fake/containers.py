"""Pretend Docker and Podman: fake.state.runtimes, fake.state.containers, fake.state.images."""
from core.platform import fake
from core.platform.fake._result import done

RUNTIMES = ("docker", "podman")
PULL_TIMEOUT = 1800


def program(runtime):
    row = fake.state.runtimes.get(runtime) or {}
    return f"/usr/bin/{runtime}" if row.get("installed") else None


def snap_docker():
    return bool((fake.state.runtimes.get("docker") or {}).get("snap"))


def info(timeout=10):
    out = {}
    for rt in RUNTIMES:
        row = fake.state.runtimes.get(rt) or {}
        out[rt] = {"installed": bool(row.get("installed")), "running": bool(row.get("installed") and row.get("running", True)),
                   "version": row.get("version") if row.get("installed") else None, "snap": bool(row.get("snap"))}
    return out


def pull(runtime, image, timeout=PULL_TIMEOUT):
    fake.record("containers.pull", runtime, image)
    if fake.state.pull_error:
        return done(stderr=fake.state.pull_error, returncode=1)
    fake.state.images.add((runtime, image))
    return done()


def has_image(runtime, image, timeout=30):
    return (runtime, image) in fake.state.images


def create(runtime, args, timeout=120):
    fake.record("containers.create", runtime, list(args))
    name = args[args.index("--name") + 1] if "--name" in args else None
    fake.state.containers[(runtime, name)] = {"args": list(args), "state": "created"}
    return done(stdout=f"id-{name}\n")


def remove(runtime, name, timeout=120):
    fake.record("containers.remove", runtime, name)
    fake.state.containers.pop((runtime, name), None)
    return done()


def inspect(runtime, name, timeout=30):
    c = fake.state.containers.get((runtime, name))
    if c is None:
        return None
    return {"Id": f"id-{name}", "Name": "/" + str(name), "State": {"Status": c.get("state", "created"),
            "Running": c.get("state") == "running", "OOMKilled": bool(c.get("oom")), "ExitCode": c.get("exit", 0)}}


def run_tool(runtime, args, log_path=None, timeout=None):
    fake.record("containers.run_tool", runtime, list(args))
    return done(returncode=fake.state.tool_exit)


def game_ids(account="minecraft"):
    return (999, 999) if account in fake.state.accounts else None


# 1.42: containers the panel didn't make (fake.state.found, fake.state.found_files)
def listing(runtime, timeout=60):
    return [dict(v) for (r, _), v in sorted(fake.state.found.items()) if r == runtime]


def _found(runtime, name):
    for (r, n), v in fake.state.found.items():
        if r == runtime and (n == name or v.get("Id") == name):
            return v
    return None


def stop(runtime, name, timeout=150):
    fake.record("containers.stop", runtime, name)
    c = _found(runtime, name)
    if c:
        c["State"] = {**c.get("State", {}), "Running": False, "Status": "exited"}
    return done(returncode=0 if c else 1)


def start(runtime, name, timeout=120):
    fake.record("containers.start", runtime, name)
    c = _found(runtime, name)
    if c:
        c["State"] = {**c.get("State", {}), "Running": True, "Status": "running"}
    return done(returncode=0 if c else 1)


def update_restart(runtime, name, policy, timeout=60):
    fake.record("containers.update_restart", runtime, name, policy)
    if fake.state.found_policy_error:
        return done(stderr=fake.state.found_policy_error, returncode=125)
    c = _found(runtime, name)
    if c:
        c.setdefault("HostConfig", {})["RestartPolicy"] = {"Name": policy}
    return done()


def _key(mount):
    return mount.get("Name") or mount.get("Source")


def copy_mount(runtime, mount, dest, timeout=None):
    import os
    fake.record("containers.copy_mount", runtime, _key(mount))
    files = fake.state.found_files.get(_key(mount))
    if files is None:
        return done(stderr="no such volume", returncode=1)
    for rel, text in files.items():
        path = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if isinstance(text, tuple) and text[0] == "link":
            os.symlink(text[1], path)
        else:
            with open(path, "w") as f:
                f.write(text)
    return done()


def mount_size(runtime, mount, timeout=300):
    files = fake.state.found_files.get(_key(mount))
    return None if files is None else sum(len(t) for t in files.values() if isinstance(t, str))


def read_mount_file(runtime, mount, rel, limit=65536):
    t = (fake.state.found_files.get(_key(mount)) or {}).get(rel)
    return t if isinstance(t, str) else None


def update_limits(runtime, name, memory_max=None, cpu=None, timeout=60):
    fake.record("containers.update_limits", runtime, name, memory_max, cpu)
    return done()


def security_options(runtime, timeout=20):
    return list(fake.state.security_options)


def cgroup_usage(runtime, cid):
    row = (getattr(fake.state, "cgroups", None) or {}).get(cid)
    return tuple(row) if row else None
