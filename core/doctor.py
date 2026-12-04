"""`redstonepanel doctor` (1.38.2): one report to read, or to paste into a support request.

It gathers what the dashboard already knows (versions, disk, memory, services, each server's
state and port, what Needs attention, the last restore check of each backup) into plain text.
Nothing is changed and no secret is included: no tokens, passwords, keys or Discord ids. The
addresses are the machine's own; remove them before posting somewhere public if you prefer.
"""
import time

from core import backups, restoretest


def _gb(n):
    return f"{(n or 0) / 1024 ** 3:.1f} GB"


def _uptime(sec):
    try:
        sec = int(float(sec))
    except (TypeError, ValueError):
        return str(sec)
    d, rest = divmod(sec, 86400)
    return (f"{d} d " if d else "") + f"{rest // 3600} h {rest % 3600 // 60} min"


def _when(t):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(t)) if t else "never"


def render(rep, now=None):
    """The report (the dict from host.report()) as lines of text."""
    h, mem = rep.get("host", {}), rep.get("memory", {})
    lines = ["RedstonePanel doctor", "=" * 20,
             f"Panel:    {h.get('version')} on {h.get('os')} ({h.get('hostname')}), up {_uptime(h.get('uptime'))}",
             f"Update:   {h.get('update') or 'none waiting'}",
             f"Machine:  {rep.get('cpu', {}).get('cores')} cores, load {rep.get('cpu', {}).get('load')}, "
             f"memory {mem.get('percent')}% used of {_gb(mem.get('total'))}"]
    for d in rep.get("disks", []):
        lines.append(f"Disk:     {d.get('mount')}: {_gb(d.get('free'))} free of {_gb(d.get('total'))} "
                     f"({d.get('percent')}% used; holds {', '.join(d.get('holds') or []) or 'nothing of ours'})")
    sv = rep.get("services", {})
    lines.append(f"Panel service: {sv.get('panel', {}).get('state')}; HTTPS {sv.get('https', {}).get('mode')}"
                 + (f" (error: {sv['https']['error']})" if sv.get("https", {}).get("error") else ""))
    if sv.get("failed_units"):
        lines.append("Failed units: " + ", ".join(str(u) for u in sv["failed_units"]))
    c = sv.get("cluster", {})
    lines.append(f"Cluster:  {c.get('role')}" + (f" '{c.get('name')}'" if c.get("name") else ""))
    lines += ["", "Servers", "-------"]
    servers = rep.get("servers", [])
    for s in servers:
        test = restoretest.last(s.get("name"))
        check = ("no backup checked yet" if not test else
                 f"newest backup {'restores' if test.get('ok') else 'WOULD NOT RESTORE: ' + str(test.get('error'))}"
                 f" (checked {_when(test.get('t'))})")
        lines.append(f"{s.get('name')}: {s.get('status')}, {s.get('edition') or ''} {s.get('version') or ''}, "
                     f"port {s.get('port')}; {check}")
    if not servers:
        lines.append("(no servers)")
    lines += ["", "Needs attention", "---------------"]
    att = rep.get("attention", [])
    lines += [f"[{a['level']}] {a['text']}" for a in att] or ["Nothing."]
    lines += ["", "To roll back a bad update: see docs/guide/guides/server-maintenance.md (section 4, Updates)."]
    return lines
