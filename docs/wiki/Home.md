# RedstonePanel wiki

**RedstonePanel** is a free, self-hosted web panel for Minecraft **Java** and **Bedrock**
servers on your own Ubuntu or Debian machine, Raspberry Pi or Windows PC.
Every game server is a plain systemd service (a Windows service on Windows); the panel
installs with one command or an installer and updates with `apt` (or **Update now** on Windows). Latest version: see [Releases](https://github.com/qrussell/redstonepanel/releases/latest).

<picture><source media="(prefers-color-scheme: light)" srcset="../guide/images/light/hero.png"><img src="../guide/images/hero.png" alt="The RedstonePanel dashboard"></picture>

## Start here

| | |
| --- | --- |
| ⬇️ **[Installation](Installation.md)** | Windows installer, or on Linux one command, apt by hand or a `.deb`. First steps after installing. |
| 📖 **[User Manual](../guide/README.md)** | Every feature, step by step, with screenshots. |
| ✨ **[What's New](Whats-New.md)** | The highlights of every release, newest first. |
| 🚀 **[Quick start](Quick-Start.md)** | One Java and one Bedrock server running in about 15 minutes. |
| 🔧 **[Server maintenance](Server-Maintenance.md)** | A routine, and why each server setting might be needed. |
| 🧱 **[Modded servers](Modded-Servers.md)** | Loaders, modpacks, mods, memory and ports. |
| 🖧 **[Adding nodes](Adding-Nodes.md)** | Add Linux, Windows and Pi machines to a cluster. |
| 🌐 **[Network setup](Network-Setup.md)** | Which network setup is yours: [internal only](Network-Internal-Only.md), [a basic home router](Network-Home-Router.md), [Cloudflare Tunnel](Network-Cloudflare-Tunnel.md) or [HAProxy](Network-HAProxy.md). |
| 💾 **[Backups and restore](Backups-and-Restore.md)** | Schedule, copy off the machine, and practice a restore. |
| 🤖 **[Discord guides](Discord-Guides.md)** | What do you want Discord to do? Alerts, `/start`, sign-in, whitelist, server list, chat and commands. |
| 🗺️ **[Architecture](Architecture.md)** | Diagrams of what talks to what, and which ports to open. |
| 🧭 **[Setup guides](Setup-Guides.md)** | Start to finish: one machine, Windows, Pi, router and pfSense, Bedrock, clusters, Cloudflare, Discord. |
| 🤖 **[Discord setup guide](Discord-Setup-Guide.md)** | The Developer Portal, the bot, roles, Onboarding and who plays on which server. |
| 💬 **[Discord](Discord.md)** | Set up a Discord for your community: a private space per Minecraft server, the panel's alerts, chat bridges and voice. |
| ❓ **[FAQ](FAQ.md)** | Is RedstonePanel right for you? Common questions and answers. |
| 🛣️ **[Roadmap](Roadmap.md)** | What's coming next, and ideas being considered. |

## Install in one line

**Linux** (Ubuntu, Debian, Raspberry Pi OS):

```bash
curl -fsSL https://raw.githubusercontent.com/qrussell/redstonepanel/main/install.sh | sudo sh
```

Then open `http://<your-server>:8080/` and sign in with a Linux account in the `sudo` group.

**Windows** 11 or Server 2022/2025: download `RedstonePanel-<version>-x64.msi` from the
[latest release](https://github.com/qrussell/redstonepanel/releases/latest), open it and click
through; the panel opens in your browser. Details in [On Windows](Installation.md#on-windows).

## What it does

- **Servers:** Java (Vanilla, Paper, Purpur, Fabric, Quilt, NeoForge, Forge, any version, or from a modpack) and Bedrock side by side, each with
  the Java it needs. Create, import, export, update, uninstall and restore.
- **Mods and plugins:** a Modrinth and Hangar catalog with bundles, dependencies and updates
  with undo; drag-and-drop `.jar`, `.mcpack` and `.mcaddon` files.
- **Worlds kept safe:** scheduled backups of running servers, one-click restore with undo.
- **Players:** live chat and commands, player roles, whitelist editing and an access log.
- **Files:** a file manager and text editor for each server's folder.
- **Awareness:** a host dashboard, Needs attention, Discord and webhook notifications, an
  activity log, scheduled restarts that warn players.
- **Clusters:** one master panel manages the servers on all your machines, with every tab.
- **Security:** Linux, Windows or panel accounts with roles, passkeys, optional two-factor
  sign-in, HTTPS, optional trusted-LAN access.

## Help and feedback

- Chat, quick questions and release announcements: the
  [RedstonePanel Discord](https://discord.gg/B5YkQm3zaX).
- Questions and ideas: the
  [features and roadmap discussion](https://github.com/qrussell/redstonepanel/discussions).
- Bugs: [open an issue](https://github.com/qrussell/redstonepanel/issues).
- Security problems: a private
  [security advisory](https://github.com/qrussell/redstonepanel/security/advisories/new).

*These pages are kept in the repository under `docs/wiki/` and published here whenever they
change. To suggest an edit, open a merge request or issue against that folder.*
