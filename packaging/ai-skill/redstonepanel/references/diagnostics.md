# Diagnostics

How to find out what is wrong, and what to collect for a bug report. Read
`guide/20-troubleshooting.md` for the fix once you know the symptom.

## The three checks

Ask for these first; they answer most questions.

1. **Needs attention** on the dashboard. The panel lists what it found wrong (a closed firewall port, a
   held port, a failed backup, a crash, a pending restart) with the button or command that fixes it.
2. **Port forwarding → Port check** (admins). Compares every port each server needs with what really
   holds it on each machine, and names the other program. `redstonepanel ports` prints the same.
3. **The logs.** The panel's activity log, and the server's own log (below). Lines starting
   `[DISCORD]`, `[CLUSTER]`, `[ROUTER]`, `[PORTS]` and `[JOIN]` say what each part did and why it refused.

A server that crashed also has a **Last crash** card on its **Overview** with the panel's explanation.

## Running commands on each kind of panel

Commands run as root (Linux `sudo`, Windows an administrator prompt). Replace `NAME` with the server's
name as the panel shows it.

| | Linux | Windows | Panel in Docker |
| --- | --- | --- | --- |
| Run a panel command | `sudo redstonepanel doctor` | `redstonepanel doctor` in an administrator PowerShell or Command Prompt | `docker exec redstonepanel redstonepanel doctor` |
| Version | `dpkg -s redstonepanel \| grep Version` | bottom of the sidebar | `docker exec redstonepanel redstonepanel status` |
| Panel log | `sudo tail -n 200 /var/log/redstonepanel/panel.log` | `logs\panel.log` in the panel's folder (`C:\ProgramData\RedstonePanel` by default) | `docker logs redstonepanel` |
| A server's log | `journalctl -u minecraft-NAME -n 100 --no-pager` | the server's **Console** tab, or `logs\latest.log` in its folder | the server's **Console** tab |
| Panel service | `systemctl status redstonepanel` | `Get-Service redstonepanel` | `docker ps` |
| A game server | `systemctl status minecraft-NAME` | `Get-Service minecraft-NAME` | the server's **Overview** |

A server set to run in Docker or Podman is a container; `docker ps -a` or `podman ps -a` lists it, and
`docker logs <container>` (or `podman logs`) shows its log.

## The support report

`redstonepanel doctor` prints one report: versions, disk, memory, services, each server and its latest
restore check, and what needs attention. It changes nothing and leaves out passwords and tokens. Ask
for it first when something is wrong; it is also the best thing to attach to a bug report.

Other useful commands (all in `guide/19-command-line.md`):

- `redstonepanel status`: address, HTTPS and sign-in mode, panel users.
- `redstonepanel ports`: which program holds each port, and conflicts (works while the panel is stopped).
- `redstonepanel cluster status`: role, nodes and certificates.
- `redstonepanel reset-security`: back to plain HTTP on 8080 with sign-in required, when a setting
  locked them out.

## Before anything is shared

Whatever they paste to you, or into an issue, should not carry:

- passwords, two-factor or recovery codes, API tokens, cluster join codes (`rpjoin1:…`), Discord bot
  tokens, webhook URLs, Cloudflare tokens, SSH keys;
- public IP addresses and domain names they'd rather keep private (replace with `203.0.113.10`,
  `example.com`);
- player names or chat they don't want public.

`redstonepanel doctor` already leaves secrets out, but logs may hold addresses and player names. Point
out anything you notice before they share it.

## Telling a bug from a setup problem

It is likely a **setup problem** when the guide explains the symptom, **Needs attention** or **Port
check** names the cause, or the router, firewall, Minecraft itself or a mod is involved.

It is likely a **bug** when:

- the panel shows an error, a blank screen, a stack trace in `panel.log`, or a 500 response;
- it does something the guide says it won't, or ignores a setting that should change things;
- the same steps worked on an earlier version (a regression);
- a button reports success but nothing changed.

It is a **limitation** when the panel works as designed but can't do something reasonable they need.
Check `wiki/Roadmap.md` first: it may be planned, or deliberately not planned.

Problems in Minecraft itself, in server software (Paper, Fabric, Forge…) or in mods and plugins belong
to those projects, not RedstonePanel.

Then see [reporting-issues.md](reporting-issues.md).
