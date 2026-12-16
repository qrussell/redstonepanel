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
