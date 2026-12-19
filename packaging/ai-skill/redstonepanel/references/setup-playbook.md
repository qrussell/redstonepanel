# Setup playbook

The order to take someone through, start to finish. Each stage says what to check before moving on.
Stop at the stage that covers what they need; they can come back for the rest. The details for every
step are in the guide: follow its links instead of repeating it from memory.

## 1. The machine

- **Linux:** Ubuntu 24.04, 26.04 or 26.10, Linux Mint 22 or 23, Debian 13, or 64-bit Raspberry Pi OS
  on a Pi 4 or 5. x86-64 or ARM64. Debian 12, Linux Mint 21 and 32-bit systems aren't supported.
- **Windows:** Windows 11, or Windows Server 2022 or 2025 (the .msi from the releases page).
- **Mac, NAS or another Linux:** the Docker image `ghcr.io/qrussell/redstonepanel`.
- **Memory:** 4 GB runs two small servers. Java servers need most of it.
- **Bedrock is x86-64 only.** On ARM64 (every Raspberry Pi) only Java servers run. Bedrock and phone or
  console players can still join a Java server through Geyser (a plugin), see the modded servers guide.

Read: `guide/01-install.md`, `guide/guides/installation.md`, `guide/guides/setup-guides.md`
(start-to-finish layouts: one Linux machine, Windows, Pi, router, cluster).

**Check:** `redstonepanel status` (Linux, or an administrator prompt on Windows) prints the address.

## 2. Install and sign in

- Linux: `curl -fsSL https://raw.githubusercontent.com/qrussell/redstonepanel/main/install.sh | sudo sh`,
  or add the apt repository by hand (`guide/01-install.md`) so `apt upgrade` brings updates.
- Windows: run `RedstonePanel-x.y.z-x64.msi` from the latest release.
- Docker: the `docker run` line in `guide/01-install.md`; the first admin password is in `docker logs redstonepanel`.
- Open `http://<machine>:8080/`. On Linux, members of the `sudo` group sign in with their Linux
  account; on Windows, members of Administrators (or the local group RedstonePanel) are admins.
  Panel accounts come from **Users** or `redstonepanel add-user NAME`.
- The first-run setup guide in the panel walks through the rest; let it.

**Check:** they're signed in and see the dashboard. Version is at the bottom of the sidebar.

## 3. First servers

- **➕ New Server**, pick Java or Bedrock, the type (Vanilla, Paper, Fabric, Forge, NeoForge, Quilt,
  Purpur, a modpack) and the version. The panel offers to install the right Java the first time.
- Then each server's **Configuration** tab: name in the server list (MOTD), game mode, difficulty,
  whitelist, players.
- Already have servers? **Import** (a zip or folder), or the panel finds servers set up outside it.
- Docker or Podman per server is optional (**Run as**), see `guide/guides/choosing-how-a-server-runs.md`.

Read: `guide/guides/quick-start.md` (one Java and one Bedrock in about 15 minutes),
`guide/04-create-or-import-a-server.md`.

**Check:** the server shows Running, and someone on the same network can join with
`<machine address>:<port>`.

## 4. Players from outside

Decide with `guide/guides/network-setup.md`. The one fact that decides most setups: **web pages can
go through a tunnel or proxy, the game never does.** Minecraft needs a forwarded port (or a VPN).

- Home router: `guide/guides/network-home-router.md`. The panel's **Port forwarding** page lists the
  ports and can **Open on router** with UPnP.
- Own domain for the panel and join pages: `guide/guides/network-cloudflare-tunnel.md`.
- Existing HAProxy: `guide/guides/network-haproxy.md`.
- pfSense or OPNsense with Bedrock: setup guide E in `guide/guides/setup-guides.md`.
- CGNAT or double NAT: the section in the home router guide.

Rules for every setup: never forward the panel's port (8080 or 8443) to the internet; keep RCON, UDP
7551 and Phantom closed to the internet.

**Check:** **Port forwarding → Port check** shows no conflicts, and a friend outside (or a phone on
mobile data) can join. Testing from inside the home often fails on routers without NAT loopback: use
the LAN address at home.

## 5. Protect the worlds

Schedule backups on each server's **Backups** tab, keep a copy off the machine (another node, or
**Settings → Backup storage**), turn on alerts, and practise one restore.

Read: `guide/guides/backups-and-restore.md`, `guide/09-backups.md`.

**Check:** a backup exists, and **Check the newest backup now** on the **Backups** tab passes.

## 6. Secure the panel

Two-factor sign-in, **Require two-factor for admins**, helpers as **user** with per-server permissions,
HTTPS (**Settings → Connection**, or a Cloudflare Tunnel name).

Read: `guide/02-sign-in.md`, `guide/16-users.md`, `guide/17-panel-settings.md`.

## 7. Extras, when they want them

| Want | Read |
| --- | --- |
| Discord alerts, /start, sign-in, whitelist, chat | `guide/guides/discord-guides.md`, then the one it names |
| Mods, plugins, modpacks, Geyser | `guide/guides/modded-servers.md` |
| More machines | `guide/guides/adding-nodes.md`, `guide/guides/deployment-layouts.md` |
| Servers that sleep when empty, opening hours | `guide/08-maintenance.md` |
| A public join page or Community page | `guide/03-the-dashboard.md`, `guide/guides/wordpress-plugin.md` |
| Files over SFTP (FileZilla, WinSCP) | `guide/11-files.md` |
| Scripts and bots | API tokens in `guide/17-panel-settings.md` |

## 8. Keep it healthy

`guide/guides/server-maintenance.md`: updates (**Update now** on the Host card, or
`redstonepanel upgrade`), every panel in a cluster on the same version, disk space, restarts.
