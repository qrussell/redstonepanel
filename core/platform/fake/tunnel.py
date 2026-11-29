"""Pretend cloudflared: fake.state.tunnel_services, fake.state.tunnel_validate."""
from core.platform import fake


def find(timeout=10):
    return [dict(s) for s in fake.state.tunnel_services]


def restart(service, timeout=60):
    fake.record("tunnel.restart", service)
    for s in fake.state.tunnel_services:
        if s["service"] == service:
            s["running"] = fake.state.tunnel_restart_ok
    return fake.state.tunnel_restart_ok


def validate(program, config, timeout=30):
    fake.record("tunnel.validate", config)
    ok = fake.state.tunnel_validate
    return (ok(config) if callable(ok) else ok), ("OK" if ok is True else "Validation failed")


def default_configs():
    return list(fake.state.tunnel_configs)


def install_hint():
    return "Install cloudflared."


def program():
    return fake.state.tunnel_program


def install_program(timeout=900):
    fake.record("tunnel.install_program")
    if fake.state.tunnel_program:
        return {"program": fake.state.tunnel_program, "package": False}
    if fake.state.tunnel_install_error:
        raise RuntimeError(fake.state.tunnel_install_error)
    fake.state.tunnel_program = "/usr/bin/cloudflared"
    return {"program": fake.state.tunnel_program, "package": True}


def uninstall_program(added, timeout=600):
    fake.record("tunnel.uninstall_program", bool(added.get("package")))
    if added.get("package"):
        fake.state.tunnel_program = ""


def service_install(prog, token, timeout=120):
    fake.record("tunnel.service_install", prog)
    if fake.state.tunnel_service_error:
        raise RuntimeError(fake.state.tunnel_service_error)
    fake.state.tunnel_services.append({"service": "cloudflared.service", "running": True,
                                       "argv": [prog, "--no-autoupdate", "tunnel", "run", "--token", token]})
    return "cloudflared.service"


def service_uninstall(prog, timeout=120):
    fake.record("tunnel.service_uninstall", prog)
    fake.state.tunnel_services[:] = [s for s in fake.state.tunnel_services if s["service"] != "cloudflared.service"]
