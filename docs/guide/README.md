# RedstonePanel guide

How to set up RedstonePanel, and where to find everything else. It's written for
version **1.43.0**. The screenshots come from a demo cluster: a panel called "Survival Box"
(the master) running a Paper server with plugins and a Bedrock server, and a node called
"Creative Lab" running a Fabric server with mods.

This guide lives in the repository and is updated with every release, so what you read here matches
the version you install. The [wiki](https://github.com/qrussell/redstonepanel/wiki) explains what
RedstonePanel is and how it fits together, and sends you back here for the steps.

**About the screenshots:** each one was taken in the panel's dark and light theme, and on GitHub
you see the one that matches your browser or system theme (GitLab shows the dark one). The
[screenshot gallery](screenshot-gallery.md) shows every one in either theme.

## Set up the panel, start to finish

Follow these in order the first time. Each step names the chapter or guide with the details, so
you can stop at the point that fits what you need, and come back for the rest later.

### 1. Check what you're installing it on

A Linux machine (Ubuntu 24.04 or newer, Debian 13, a Raspberry Pi 4 or 5 on 64-bit Pi OS), or a
Windows 11 PC or Windows Server 2022 or 2025. 4 GB of memory runs two small servers.
→ [Installation guide](guides/installation.md), and
[Chapter 1: Install](01-install.md) for Windows, WSL and the Raspberry Pi.

### 2. Install and sign in

One command on Linux, an installer on Windows. Open the panel at `http://<machine>:8080/` and sign
in. → [Chapter 1: Install](01-install.md), [Chapter 2: Sign in](02-sign-in.md).

### 3. Create your first server

**➕ New Server**, then pick Java or Bedrock, the type and the version. The panel gives it a name,
a port and a service. → [Quick start](guides/quick-start.md) (one Java and one Bedrock server in
about 15 minutes), [Chapter 4: Create or import a server](04-create-or-import-a-server.md).
Already have a server? [Import it](04-create-or-import-a-server.md).

### 4. Let people join

- **Friends on your network:** give them the machine's address and the server's port. Nothing else is
  needed. → [Internal network only](guides/network-internal-only.md)
- **Friends outside your home:** choose the network setup that fits your router and domain.
  → [Which network setup is mine?](guides/network-setup.md): a [basic home router](guides/network-home-router.md),
  a [Cloudflare Tunnel](guides/network-cloudflare-tunnel.md), or [HAProxy](guides/network-haproxy.md).
  The panel's [Port forwarding](03-the-dashboard.md#port-forwarding) page and
  [Join pages](03-the-dashboard.md#join-pages) tell players how to join.

### 5. Protect your worlds

Schedule backups, keep a copy off the machine, get an alert when one fails, and practice one
restore. → [Backups and restore](guides/backups-and-restore.md), [Chapter 9: Backups](09-backups.md).

### 6. Secure the panel

Turn on two-factor sign-in, require it for admins, and give helpers only what they need.
→ [Two-factor sign-in](02-sign-in.md#two-factor-sign-in), [Chapter 16: Users](16-users.md),
[Chapter 17: Panel Settings](17-panel-settings.md).

### 7. Add what you need, when you need it

| I want… | Go to |
| --- | --- |
| Mods, plugins or a modpack | [Modded servers](guides/modded-servers.md), [Chapter 12](12-mods-plugins-and-add-ons.md) |
| Discord (alerts, `/start`, sign-in, whitelist, chat) | [Discord guides](guides/discord-guides.md) |
| Another machine in the same panel | [Adding nodes](guides/adding-nodes.md), [Chapter 18: Clusters](18-clusters.md) |
| The panel and join pages on my own domain | [Cloudflare Tunnel](guides/network-cloudflare-tunnel.md) |
| Servers that stop when nobody plays | [Sleep mode](08-maintenance.md#sleep-mode) |
| Kick, ban, whitelist, operators | [Chapter 7](07-configuration-and-whitelist.md) |
| Files and FileZilla or WinSCP | [Chapter 11: Files](11-files.md) |

### 8. Keep it healthy

A routine for updates, backups, disk space and restarts. → [Server maintenance](guides/server-maintenance.md),
[Chapter 8: Maintenance](08-maintenance.md). When something is wrong, start with
[Chapter 20: Troubleshooting](20-troubleshooting.md).

## Guides by use case

Longer, start-to-finish guides. Each says who it's for, what you end up with, the steps, how to test
it, and what to do when it doesn't work.

| Area | Guides |
| --- | --- |
| **Getting started** | [Installation](guides/installation.md) · [Run the panel in Docker](guides/run-the-panel-in-docker.md) (Mac, NAS) · [Quick start](guides/quick-start.md) · [Setup guides](guides/setup-guides.md) (one Linux machine, Windows, Pi, router, cluster) |
| **Network** | [Which setup is mine?](guides/network-setup.md) · [Internal network only](guides/network-internal-only.md) · [A basic home router](guides/network-home-router.md) · [Cloudflare Tunnel](guides/network-cloudflare-tunnel.md) · [HAProxy](guides/network-haproxy.md) |
| **Discord** | [Which guide?](guides/discord-guides.md) · [Alerts](guides/discord-alerts.md) · [The bot and /start](guides/discord-bot-and-start.md) · [Sign in with Discord](guides/discord-sign-in.md) · [Whitelist and access](guides/discord-whitelist-and-access.md) · [Server list, chat, commands](guides/discord-chat-and-commands.md) · [Community layout](guides/discord-community.md) · [Full setup guide](guides/discord-setup-guide.md) |
| **Website** | [Community page on WordPress](guides/wordpress-plugin.md) |
| **Backups** | [Backups and restore](guides/backups-and-restore.md) |
| **Help** | [Get help from an AI assistant](guides/ai-assistant.md) (setup, troubleshooting, bug reports and feature requests) |
| **Servers** | [Modded servers](guides/modded-servers.md) · [Import or manage a Docker container](guides/import-docker-containers.md) · [Server maintenance](guides/server-maintenance.md) · [Adding nodes](guides/adding-nodes.md) |

## Chapters

The reference for every screen and setting, in order.

1. [Install](01-install.md) (Linux, Raspberry Pi, Windows, WSL)
2. [Sign in](02-sign-in.md) (accounts, two-factor, Windows Hello, language, phones)
3. [The dashboard](03-the-dashboard.md) (Port forwarding, Join pages, Terminal)
4. [Create or import a server](04-create-or-import-a-server.md)
5. [Overview](05-overview.md) (last crash, security, performance)
6. [Live Chat](06-live-chat.md)
7. [Configuration, player roles and the whitelist](07-configuration-and-whitelist.md)
8. [Maintenance](08-maintenance.md) (start at boot, sleep mode, updates, memory and limits)
9. [Backups](09-backups.md) (off-site copies, scheduled restarts)
10. [World & Maps](10-worlds-and-maps.md) (World library, world map)
11. [Files](11-files.md) (SFTP)
12. [Mods, plugins and add-ons](12-mods-plugins-and-add-ons.md)
13. [Console](13-console.md)
14. [Templates](14-templates.md)
15. [Restore a removed server](15-restore-a-removed-server.md)
16. [Users](16-users.md)
17. [Panel Settings](17-panel-settings.md) (notifications, backup storage, API tokens, Discord)
18. [Clusters](18-clusters.md)
19. [Command line](19-command-line.md)
20. [Troubleshooting](20-troubleshooting.md)

## Quick lookups

- [How do I…](how-do-i.md): a task, and where it's explained.
- [New since 1.16](new-since.md): what each release added to this guide.
- [What's New](guides/whats-new.md): every release's highlights.
- [Screenshot gallery](screenshot-gallery.md).
- `man redstonepanel` lists every command-line option; see also [Chapter 19](19-command-line.md).
- File locations and the security model: the main [README](../../README.md).
- Design rules and what's planned: the [roadmap](../design/roadmap.md).
