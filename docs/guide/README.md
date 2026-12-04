# RedstonePanel user manual

How to set up RedstonePanel and use each of its features, step by step. It's written for
version **1.36.0**. The screenshots come from a demo cluster: a panel called "Survival Box"
(the master) running a Paper server with plugins and a Bedrock server, and a node called
"Creative Lab" running a Fabric server with mods.

**About the screenshots:** each one was taken in the panel's dark and light theme, and on GitHub
you see the one that matches your browser or system theme (GitLab shows the dark one). To
compare, open the [screenshot gallery](#screenshot-gallery) at the end, in either theme. The
close-up of mod updates is from an earlier version.

New to RedstonePanel? Start with [Install](#1-install), then
[Create or import a server](#4-create-or-import-a-server) and [Backups](#9-backups). For file
locations and the security model, see the main [README](../../README.md); for every
command-line option, run `man redstonepanel`. This manual is also published as the
[User Manual](https://github.com/qrussell/redstonepanel/wiki/User-Manual) page of the wiki.

**How do I…**

| …? | Where |
| --- | --- |
| Install or update the panel | [Install](#1-install) |
| Run it on a Windows PC | [On Windows](#on-windows), or [with WSL](#on-windows-with-wsl) |
| Create a Java or Bedrock server | [Create or import a server](#4-create-or-import-a-server) |
| Bring in a server I already have | [Import](#4-create-or-import-a-server) |
| Talk to players or run a command | [Live Chat](#6-live-chat) |
| Change difficulty, game mode, ports… | [Configuration](#7-configuration-player-roles-and-the-whitelist) |
| Make someone an operator, or whitelist them | [Player roles and the whitelist](#7-configuration-player-roles-and-the-whitelist) |
| Back up a world, or put one back | [Backups](#9-backups) |
| Keep backups off this machine (NAS, Backblaze B2, S3) | [Off-site copies](#off-site-copies-ssh-or-s3-storage) |
| Restart a server every night | [Scheduled restarts](#scheduled-restarts) |
| Keep a server from starting when the machine starts | [Start at boot](#start-at-boot) |
| Stop a server nobody plays on, and start it when someone joins | [Sleep mode](#sleep-mode) |
| Let friends start a stopped server from its join page | [Join pages](#join-pages) (**Let visitors start the server**) |
| Let only my Discord members, or chosen people, see a join page or start and stop the server | [Who can see a join page](#who-can-see-a-join-page-128) |
| Sign in to the panel with Discord | [Sign in with Discord](#sign-in-with-discord-128) |
| Let my Discord members onto the whitelist by themselves | [Whitelist by Discord](#whitelist-by-discord-128) |
| Keep a list of my servers in Discord, with a channel per server and roles by age group | [Discord access and the server list](#discord-access-and-the-server-list-132) |
| Find out why a server lags | [Performance](#performance) |
| Give a server more memory, or limit it | [Memory and limits](#memory-and-limits) |
| Update a server to a newer Minecraft version | [Maintenance](#8-maintenance-templates-export-update-uninstall) |
| Turn a Vanilla server into Paper or Fabric (or back) | [Changing a server's type](#changing-a-servers-type) |
| Go back after an update broke something | [Rolling back an update](#rolling-back-an-update) |
| Keep a Bedrock server on the newest version | [Automatic Bedrock updates](#update-alerts-and-automatic-bedrock-updates) |
| Add mods, plugins or Bedrock add-ons | [Mods, plugins and add-ons](#12-mods-plugins-and-add-ons) |
| Let Bedrock players join a Java server | [Finding mods and plugins](#finding-mods-and-plugins) (the **Bedrock players** bundle) |
| Edit a plugin's config file | [Files](#11-files) |
| Get a Discord message when a server crashes | [Notifications](#notifications) |
| Give a friend access to only some servers | [What a helper may do](#what-a-helper-may-do) |
| Move files with FileZilla or WinSCP | [SFTP](#sftp-filezilla-winscp) |
| Open a shell on the machine in the browser | [Terminal](#terminal) |
| Let a script or Discord bot start servers or make backups | [API tokens](#api-tokens) |
| Let friends start a server from Discord with /start | [Discord /start](#discord-start) |
| Turn on HTTPS | [Panel Settings](#17-panel-settings-name-https-sign-in) |
| Manage servers on several machines | [Clusters](#18-clusters) |
| Fix "players can't connect" or a lock-out | [Troubleshooting](#20-troubleshooting) |
| Get one Java and one Bedrock server running fast | [Quick start](../wiki/Quick-Start.md) |
| Look after a server: routine, and why each setting matters | [Server maintenance](../wiki/Server-Maintenance.md) |
| Add a modded server or modpack | [Modded servers](../wiki/Modded-Servers.md) |
| Add another machine to my cluster | [Adding nodes](../wiki/Adding-Nodes.md) |
| See what talks to what and which ports to open | [Architecture](../wiki/Architecture.md) |
| Follow a start-to-finish setup (home router, pfSense, cluster, Cloudflare) | [Setup guides](../wiki/Setup-Guides.md) |
| Set up Discord from the Developer Portal to roles and Onboarding | [Discord setup guide](../wiki/Discord-Setup-Guide.md) |

**New since 1.16**

| Version | What's new | Where |
| --- | --- | --- |
| 1.36.0 | **Invite links**: each Discord invite has a type (Auto member, Approve by hand, Onboarding + approve, Join only); **Apply to join** with questions moderators approve or deny; Discord buttons on join pages; **Send invite** by email app, Discord message or copy. | [Invite links](#invite-links-136) |
| 1.35.2 | **Updates from the master**: each node's card on the master's dashboard shows whether a newer version is available, with **Check for updates** and **Update now**. | [Clusters](#18-clusters) |
| 1.35.1 | **`/mc` in a server's own channel** runs on that channel's server, with no server to pick; elsewhere you still pick one. | [Commands from Discord](#commands-from-discord-135) |
| 1.35.0 | **Commands from Discord**: `/mc` sets a game rule, the difficulty, time or weather, a game mode, kicks, changes the whitelist and, where you allow it, ops, from Discord. Each server allows its own commands, who may use them follows the panel's permissions, and every command is logged. | [Commands from Discord](#commands-from-discord-135) |
| 1.34.4 | **Basics first in Panel Settings**: the first tab has only what the panel needs to host a server, and the advanced features are on other tabs, closed until you press **Open**. |
| 1.34.3 | **Setup help**: an allow list that is on but empty is flagged, Discord says why a message was refused, a node's chat card points to the master, and a pfSense or OPNsense router gets the Bedrock static-port tip. | [Security](#security-133), [Minecraft chat in Discord](#minecraft-chat-in-discord-134), [Port forwarding](#port-forwarding) |
| 1.34.2 | **Nodes stay in the server list**: listing a node's servers is faster and one missed answer no longer drops it. **Open on router** finds the router on PCs with several network adapters. | [Clusters](#18-clusters) |
| 1.34.1 | **Chat in Discord for servers on a node** works in both directions (a node refused its master's chat requests before). | [Minecraft chat in Discord](#minecraft-chat-in-discord-134) |
| 1.34.0 | **Minecraft chat in Discord**: the panel's bot carries a server's chat to Discord and, with Both ways, Discord's chat into the game, in one channel per server (the server list's); what you send from Live Chat goes there too; channels name the machine on a cluster. | [Minecraft chat in Discord](#minecraft-chat-in-discord-134) |
| 1.33.4 | **Open on router and a proxy switch**: Port forwarding can make the router's forwards itself with UPnP, giving a server another outside port when another machine has its own; Server names gets **A proxy routes Java players by name** and lists names under each machine. | [Port forwarding](#port-forwarding), [Server names](#server-names-on-cloudflare-129-host-names-1291) |
| 1.33.3 | **Bedrock chat reaches the panel**: Live Chat on a Bedrock server shows **Set up chat**, which adds the chat relay pack and turns on the world's Beta APIs experiment, so players' chat shows in the panel. | [Live Chat](#6-live-chat) |
| 1.33.2 | **Join page addresses, clearly named**: a page's form shows its whole web link and calls the game address **Server address in Minecraft**. | [Join pages](#join-pages) |
| 1.33.1 | **One join pages address**: the Cloudflare Tunnel's join name is the address every join link uses, and Join pages and Sign in with Discord say where an address is set, with a link. | [Through a proxy](#join-pages-through-a-proxy-haproxy-or-cloudflare-1219), [Cloudflare Tunnel](#cloudflare-tunnel-set-up-by-the-panel-129) |
| 1.33.0 | **Security checks for each server**: a Security card on each server's Overview flags the whitelist off, online-mode off, a weak or open RCON, the management server and Log4Shell, rated by who can reach the server, with **Fix** buttons and **Accept risk**. Errors go to Needs attention and a webhook. | [Security](#security-133) |
| 1.32.1 | **The master's name in the server list**: on a cluster master, its own servers sit under its name like each node's. **Purge** can delete the server's backups too. **Whitelist by Discord** turns each covered server's whitelist on, with its ops and the last week's players added first. | [The dashboard](#3-the-dashboard), [Whitelist by Discord](#whitelist-by-discord-128) |
| 1.32.0 | **Your servers in Discord**: one message per server with its status, players, address and Start and Register buttons; **Discord access** decides which roles open which servers, with channels and invites; `/servers` shows each person what they can play. | [Discord access and the server list](#discord-access-and-the-server-list-132) |
| 1.31.0 | **World library**: keep worlds apart from any server, switch a server's world, start new servers with a saved one, upload and download worlds; cluster nodes' names follow their own machine. | [The World library page](#the-world-library-page) |
| 1.30.1 | **No false map alerts**: a scheduled drawing that overlaps another skips its turn, and a good drawing clears an old failure. | [World map](#world-map-130) |
| 1.30 | **World map**: drag and zoom the world on World & Maps; BlueMap or squaremap in one click, or drawn by the panel for vanilla and Bedrock; the land you look at is made as you pan; join pages can show it. | [World map](#world-map-130) |
| 1.29.3 | **Whole Bedrock backups**: backing up a running Bedrock server no longer misses files of a large world; join pages open to anyone show Start without a reload. | [Backups](#9-backups) |
| 1.29.2 | **Port forwarding knows where each node is**: a node on another internet connection (a VPS, another house) is reached on its own address, found by itself or typed; its forwards go on its own router, it no longer clashes with your home servers, and its join pages show its address. | [Nodes at other places](#nodes-at-other-places-1292) |
| 1.29.1 | **One host name per machine** on Cloudflare, shared by its servers with their ports; nodes on other networks (a VPS) get their own, named by the master with the join code. | [Server names](#server-names-on-cloudflare-129-host-names-1291), [Setting up a cluster](#18-clusters) |
| 1.29.0 | **Cloudflare Tunnel, set up by the panel**: the panel and join pages on your own domain, node dashboards through the master's tunnel, a name per game server, and **Panel Settings in tabs** with Find a setting. | [Cloudflare Tunnel](#cloudflare-tunnel-set-up-by-the-panel-129), [Server names](#server-names-on-cloudflare-129-host-names-1291), [Panel Settings](#17-panel-settings-name-https-sign-in) |
| 1.28.1 | **Open dashboard** on a cluster master signs you in to a node again. | [Accounts in a cluster](#accounts-in-a-cluster) |
| 1.28.0 | **Sign in with Discord** for the panel and join pages, **join pages by permission** (who may see, Start and Stop), and **Whitelist by Discord**, which keeps whitelists in step with Discord roles. | [Sign in with Discord](#sign-in-with-discord-128), [Who can see a join page](#who-can-see-a-join-page-128), [Whitelist by Discord](#whitelist-by-discord-128) |
| 1.27.0 | **Discord /start**: people in your Discord start a server, or wake it from sleep mode, with a slash command. The panel is the bot. | [Discord /start](#discord-start) |
| 1.26.0 | **Sleep mode**: a server nobody plays on stops and starts again when a player joins; a **Start the server** button on join pages. | [Sleep mode](#sleep-mode), [Join pages](#join-pages) |
| 1.25.0 | **API tokens** for scripts and bots, a per-server **Start at boot** switch, and **Open dashboard** from the master signed in on a node. | [API tokens](#api-tokens), [Start at boot](#start-at-boot), [Accounts in a cluster](#accounts-in-a-cluster) |
| 1.24.1 | A Windows PC that joins or creates a cluster opens its HTTPS port (8443) in the firewall; a server created on a node shows without a reload; a master's Dashboard and Cluster page load much faster. | [Clusters](#18-clusters) |
| 1.24.0 | **Mixed Linux and Windows clusters**, SFTP on Windows, **Windows Hello** passkeys (or a phone), an easier first password on Windows, and **Remember this device** for 30 days. | [Clusters](#18-clusters), [Windows Hello](#windows-hello-passkeys), [Remember this device](#remember-this-device) |
| 1.23.2 | **Remove RedstonePanel** under Panel Settings (and `sudo redstonepanel uninstall`) backs up every server and asks what happens to each one before the panel goes. | [Removing RedstonePanel](#removing-redstonepanel) |
| 1.23.1 | **Port check** on the Port forwarding page: finds port conflicts, names the other program and fixes what it safely can. | [Port check](#port-check) |
| 1.23.0 | **🪟 Windows, the whole machine**: Bedrock, more loaders and modpacks, limits, off-site backups, **Update now** and Windows account sign-in. | [On Windows](#on-windows) |
| 1.22.0 | **🪟 Windows preview**: an installer for Windows 11 and Windows Server 2022 or 2025 that runs Java servers on one computer. | [On Windows](#on-windows) |
| 1.21.10 | **⌨️ Terminal**: a shell on the machine in your browser, for admins, as a Linux account. | [Terminal](#terminal) |
| 1.21.9 | **🔗 Join pages** can sit behind HAProxy or Cloudflare, on your own domain. | [Join pages through a proxy](#join-pages-through-a-proxy-haproxy-or-cloudflare-1219) |
| 1.21.6 | **Player packs**: the mods players need, as one download on the join page that follows the server. | [Player packs](#player-packs) |
| 1.21.5 | **🔗 Join pages**: a public page for each server that tells players how to join, on a port of its own. | [Join pages](#join-pages) |
| 1.21.2 | Light and dark mode is a **sun/moon switch in the top right corner**, with a colored dot beside it for the accent color. The ⚙️ button in the sidebar is gone. | [The dashboard](#3-the-dashboard) |
| 1.21.0 | Groundwork for the Windows version. Nothing new on screen. | [Roadmap](../wiki/Roadmap.md) |
| 1.20.0 | **Purpur, Quilt, NeoForge and Forge** servers; **From a modpack** (Modrinth, `.mrpack`, CurseForge server packs) and pack updates. | [Create or import a server](#4-create-or-import-a-server), [Modpack](#modpack) |
| 1.19.0 | **Server type**: change a Java server between Vanilla, Paper and Fabric in place, with a preview, a backup and undo; **Roll back the last update**; backups show what made them. | [Changing a server's type](#changing-a-servers-type), [Rolling back an update](#rolling-back-an-update) |
| 1.18.0 | **Per-server permissions** for user accounts, with Moderator and Co-owner presets, and **SFTP** for FileZilla or WinSCP with passwords or SSH keys. | [What a helper may do](#what-a-helper-may-do), [SFTP](#sftp-filezilla-winscp) |
| 1.17.0 | **Performance**: tick health, memory, history charts and suggestions for every server and the machine; **Memory and limits** for the heap and hard memory and CPU limits; low TPS and full disk alerts. | [Performance](#performance), [Memory and limits](#memory-and-limits) |
| 1.16.14 | **🔀 Port forwarding**: what to forward on your internet router (pfSense and others) for every server and node; the phone menu shows every server. | [Port forwarding](#port-forwarding), [On a phone](#on-a-phone) |
| 1.16.13 | **Pre-copy while it runs** for moves of big worlds, and **Find panels on your network** when adding a node. | [Clusters](#18-clusters) |
| 1.16.12 | **Update available** alerts for every server, **automatic updates for Bedrock** (opt-in) with a backup and rollback, and Bedrock servers that always save before stopping. | [Update alerts and automatic Bedrock updates](#update-alerts-and-automatic-bedrock-updates) |
| 1.16.11 | **Off-site backup copies** to an SSH server or S3-compatible storage, retention by age, and bringing a server back on a new machine; Bedrock servers get the firewall rules they really need. | [Off-site copies](#off-site-copies-ssh-or-s3-storage), [Backup storage](#backup-storage) |
| 1.16.10 | **Works on a phone**: a ☰ menu, big Start/Restart/Stop buttons and tables as cards; **installable as an app** over HTTPS; **📱 Open on your phone** shows a QR code on the desktop. | [On a phone](#on-a-phone) |
| 1.16.9 | Runs on **Ubuntu 26.04 and 26.10, Debian 13 and a Raspberry Pi 4 or 5** (64-bit Pi OS), on x86-64 and ARM64 (Java only on ARM64), with the Java versions each system packages. | [Install](#1-install), [On a Raspberry Pi](#on-a-raspberry-pi), [Java versions](#java-versions) |
| 1.16.8 | **Backup copies on another cluster member**, made by the master, checked with SHA-256 and restorable after losing the original machine. | [Backups](#9-backups) |
| 1.16.7 | **Two-factor sign-in** with an authenticator app and recovery codes, and an option to require it for admins. | [Two-factor sign-in](#two-factor-sign-in) |
| 1.16.6 | The console makes room instead of covering the page, and keeps the sidebar visible. | [Console](#13-console) |
| 1.16.5 | Each Bedrock server gets its own UDP gameplay port (`server-udp-ports`), so several can run on one machine. | [Create a server](#4-create-or-import-a-server) |
| 1.16.4 | New Bedrock servers keep every setting from the Bedrock download, so **Configuration** lists them all. | [Configuration](#7-configuration-player-roles-and-the-whitelist) |
| 1.16.3 | Fold the server list by edition and by cluster node; a folded heading shows how many servers are online. | [The dashboard](#3-the-dashboard) |
| 1.16.2 | **Kick**, **Ban** and **Unban** players, and a **Banned** list for Java servers. | [Kick, ban and unban](#7-configuration-player-roles-and-the-whitelist) |
| 1.16.2 | The RedstonePanel logo, a stone-and-redstone theme with **Redstone Red** accents, and an icon for a phone's home screen. | [The dashboard](#3-the-dashboard), [Sign in](#2-sign-in) |
| 1.16.1 | A setup guide on a new panel's dashboard: first server, backups, HTTPS and alerts. | [The dashboard](#3-the-dashboard) |
| 1.16.0 | Move or copy a server to another machine of a cluster. | [Clusters](#18-clusters) |

Every release's highlights are on the [What's New](../wiki/Whats-New.md) page.

**Contents**

1. [Install](#1-install)
   - [On Windows](#on-windows)
   - [On Windows with WSL](#on-windows-with-wsl)
2. [Sign in](#2-sign-in)
3. [The dashboard](#3-the-dashboard)
4. [Create or import a server](#4-create-or-import-a-server)
5. [Overview](#5-overview)
6. [Live Chat](#6-live-chat)
7. [Configuration, player roles and the whitelist](#7-configuration-player-roles-and-the-whitelist)
8. [Maintenance: templates, export, update, uninstall](#8-maintenance-templates-export-update-uninstall)
   - [Update alerts and automatic Bedrock updates](#update-alerts-and-automatic-bedrock-updates)
9. [Backups](#9-backups)
   - [Off-site copies (SSH or S3 storage)](#off-site-copies-ssh-or-s3-storage)
   - [Scheduled restarts](#scheduled-restarts)
10. [World & Maps](#10-world--maps)
   - [World map](#world-map-130)
11. [Files](#11-files)
12. [Mods, plugins and add-ons](#12-mods-plugins-and-add-ons)
13. [Console](#13-console)
14. [Templates](#14-templates)
15. [Restore a removed server](#15-restore-a-removed-server)
16. [Users](#16-users)
17. [Panel Settings: name, HTTPS, sign-in](#17-panel-settings-name-https-sign-in)
    - [Notifications](#notifications)
    - [Backup storage](#backup-storage)
    - [Servers folder](#servers-folder)
    - [API tokens](#api-tokens)
    - [Discord /start](#discord-start)
    - [Sign in with Discord](#sign-in-with-discord-128)
    - [Whitelist by Discord](#whitelist-by-discord-128)
    - [Discord access and the server list](#discord-access-and-the-server-list-132)
    - [Invite links](#invite-links-136)
    - [Minecraft chat in Discord](#minecraft-chat-in-discord-134)
18. [Clusters](#18-clusters)
19. [Command line](#19-command-line)
20. [Troubleshooting](#20-troubleshooting)

At the end: the [screenshot gallery](#screenshot-gallery), every screenshot in the light and the dark theme.

---

## 1. Install

RedstonePanel runs on **Ubuntu 24.04, 26.04 or 26.10**, **Linux Mint 22 or 23**, **Debian 13** and
**64-bit Raspberry Pi OS** (on a Raspberry Pi 4 or 5), on x86-64 and ARM64 machines. On ARM64, including every
Raspberry Pi, it runs **Java servers only**, because Mojang makes Bedrock Dedicated Server for
x86-64 only (see [On a Raspberry Pi](#on-a-raspberry-pi)). Ubuntu 25.04 and 25.10 still work
but no longer get updates; Debian 12, Linux Mint 21 and 32-bit systems aren't supported. From 1.22 there is also
a Windows installer (see [On Windows](#on-windows)). On Linux, the quickest way is
the installer, which adds
the signed qrussell-repo apt repository (checking its key) and installs the panel:

```bash
curl -fsSL https://raw.githubusercontent.com/qrussell/redstonepanel/main/install.sh | sudo sh
```

Or do the same by hand, so that `apt upgrade` brings each new version:

```bash
sudo apt install -y curl ca-certificates
curl -fsSL https://qrussell.github.io/qrussell-repo/deb/qrussell-repo.gpg | sudo tee /usr/share/keyrings/qrussell-repo.gpg >/dev/null
echo "deb [signed-by=/usr/share/keyrings/qrussell-repo.gpg] https://qrussell.github.io/qrussell-repo/deb ./" | sudo tee /etc/apt/sources.list.d/qrussell.list
sudo apt update
sudo apt install redstonepanel
```

The package doesn't install Java. The first time you create a Java Edition server, the panel
offers to install the Java that Minecraft version needs (see [Java versions](#java-versions)),
so a machine that only runs Bedrock never gets Java.

Install `ufw` too if you want the panel to open each game server's ports in the firewall for
you: TCP for Java, and for Bedrock (NetherNet, the default since Bedrock 1.26.50, also when
server.properties has no `transport` line) TCP on its port, UDP on its `server-udp-ports` and
UDP 7551 for LAN discovery. A Bedrock server set to `transport=raknet` gets UDP on its port and
its IPv6 port instead. It follows port and transport changes you make in Configuration, and
closes the ports again when the server is removed (7551 stays open while another NetherNet
server needs it). If you edit server.properties by hand, the panel moves the rules within two
minutes or when you open the dashboard. The dashboard also names any game-port rule that no
server uses, with the command to close it.

**Updating.** When a new version is out, the dashboard's **Needs attention** says so and the
**Host** card shows **Update now** (admins). Click it: the panel updates its package with apt,
restarts, and the page reloads by itself, usually within a minute. Game servers keep running.
**Check for updates** on the Host card asks apt straight away instead of waiting for the daily
check. From a terminal, `sudo redstonepanel upgrade` does the same, or use
`sudo apt update && sudo apt upgrade`.

The panel then runs as the `redstonepanel` service on port **8080**. Open
`http://<server>:8080/` in a browser.

### On a Raspberry Pi

Use a **Raspberry Pi 4 or 5**, ideally with 4 GB of memory or more.

1. In **Raspberry Pi Imager**, choose **Raspberry Pi OS Lite (64-bit)**, write it to an SSD or
   a microSD card, and turn on SSH in the settings it offers before writing. An SSD (USB 3, or
   NVMe on a Pi 5) is faster and lasts longer than a card under world saves and backups.
2. Start the Pi, sign in over SSH, and run the installer above.
3. Open `http://<pi>:8080/` and create a **Paper** server: it uses noticeably less CPU than
   Vanilla, which matters on a Pi.

**Bedrock** isn't offered: the **New Server** dialog shows it greyed out with the reason, and a
Bedrock backup can't be imported. To let Bedrock players join, add the **Bedrock players**
bundle (Geyser) to a Java server (see [Finding mods and plugins](#finding-mods-and-plugins)).
In a cluster, a Pi can be the master or a node next to an x86-64 machine that runs the Bedrock
servers; a Bedrock server can't be moved to a Pi.

**Memory.** A new Java server may use up to 2 GB (1 GB on a machine with 3 GB or less);
**Overview → Max RAM** shows it. Leave about 1 GB for the system:

| Pi | What fits |
| --- | --- |
| 2 GB | Not recommended: one small server, which gets 1 GB. |
| 4 GB | One server at 2 GB, for about 5 to 10 players. |
| 8 GB | Two or three servers at 2 GB, or one at 4 to 5 GB. |
| 16 GB | Several servers; the CPU is the limit. |

To change a server's memory, use **Maintenance → [Memory and limits](#memory-and-limits)**.
On a machine with 3 GB or less (a 2 GB Pi reports about 1.8 GB) the panel keeps 768 MB for the
system instead of 1 GB, so the default 1 GB heap still fits. Updates and moves keep the setting.

**Java.** Raspberry Pi OS (like Debian 13) packages Java 21 and 25, which run Minecraft 1.17 and
newer. For older versions, which ask for Java 8, the panel says the Pi doesn't have it and
offers Java 21, which some old versions and modpacks don't start on.

**World maps.** For a plugin server use squaremap, which is light enough for a Pi; the panel
suggests it there. Drawing a vanilla server's map works on a Pi 4 or 5 with 4 GB or more, but
the first drawing can take hours (see [World map](#world-map-130)).

**Cooling.** A Pi 5 needs its active cooler (or a case with a fan) to run a server all day
without slowing itself down.

### On Windows

From 1.22 RedstonePanel also installs on **Windows 11** and **Windows Server 2022 or 2025**
(64-bit Intel or AMD) with its own installer, no WSL needed. From 1.23 it runs everything one
computer needs: Java servers of every type and Bedrock servers, with backups and off-site
copies, schedules, the console, Live Chat, the file manager, add-ons, the firewall, memory and
processor limits, crash explanations, webhooks, two-factor sign-in and **Update now**. From 1.24
it is no longer a preview: a Windows PC can be a cluster's master or one of its nodes, next to
Linux machines (see [Clusters](#18-clusters)), and [SFTP](#sftp-filezilla-winscp) works there
too. The [terminal](#terminal) is Linux-only by design: on Windows, open a command prompt on
the PC.

1. Download `RedstonePanel-x.y.z-x64.msi` from the
   [latest release](https://github.com/qrussell/redstonepanel/releases/latest) and open it.
   The installer isn't signed yet, so SmartScreen says **Windows protected your PC**: choose
   **More info**, then **Run anyway**. The release lists the file's SHA-256 next to it.
2. The installer asks where servers, backups and settings are kept. The default is
   `C:\ProgramData\RedstonePanel`; the folder's name can't have a space in it.
3. Leave **Open RedstonePanel in my browser** ticked and click **Finish**. On a first install
   the browser opens a page to **choose a password** for the panel account **admin** (from 1.24;
   the link works once, for 7 days, and only for you). Type it twice and click
   **Set Password and Sign In**. If you skip it, the random password is in `first-sign-in.txt`
   in that folder (open it as an administrator); choosing your own deletes that file. Later,
   open **RedstonePanel** from the Start menu; it follows the panel if you change its port or
   turn on HTTPS. You can also sign in with your own Windows account if it is in
   **Administrators**, or in a local group named **RedstonePanel** that you make, and add
   **Windows Hello** (face, fingerprint or PIN) to skip the password; see
   [Windows Hello](#windows-hello-passkeys). A Microsoft account signs in with its email
   address and its Microsoft account password; the Windows PIN is not a password Windows checks
   for other programs. If you never use a password (a passwordless Microsoft account), sign in
   as **admin** once and add Windows Hello there. Windows accounts always sign in as admins; for
   people who should only run some servers, make panel accounts under **Users**.

Java (Eclipse Temurin) is downloaded the first time a server needs it. Each game server is a
Windows service (`minecraft-<name>`) running as its own account that can reach only its own
folder; schedules are tasks under **RedstonePanel** in Task Scheduler, and game ports are rules
in the **RedstonePanel** group in Windows Defender Firewall. To update, click **Update now** on
the dashboard (from 1.23; game servers stop for about a minute), or run the newer installer.
Needs attention also warns when the PC is set to sleep, when Windows Update waits to restart it,
and when a server's port is in a range Hyper-V, WSL or Docker Desktop reserved. To remove it, use **Settings → Apps → Installed apps**. Your worlds and backups stay
in the folder from step 2. More detail is in the wiki's
[Installation](https://github.com/qrussell/redstonepanel/wiki/Installation#on-windows)
page.

If the machine already runs Minecraft servers that something else set up, **New server** lists
them under **Found on this computer** (see [section 4](#4-create-or-import-a-server)).

### On Windows with WSL

For Bedrock servers, modpacks and clusters on a Windows PC before the Windows version has them,
RedstonePanel also runs in Ubuntu under WSL. Install **Ubuntu 24.04**
(`wsl --install -d Ubuntu-24.04` in PowerShell), open it, and run the installer above inside
it. Ubuntu under WSL starts systemd by default, which the panel and its game servers need. If
`ps -p 1 -o comm=` doesn't print `systemd`, add `systemd=true` under `[boot]` in
`/etc/wsl.conf` and run `wsl --shutdown` in PowerShell.

The panel then opens in your Windows browser at `http://localhost:8080/`, and creating servers
works as usual. Players on other PCs, though, can't reach them yet: by default WSL keeps Ubuntu
behind its own private network. To let them in:

1. **Turn on mirrored networking** (Windows 11 22H2 or newer). Put this in
   `%UserProfile%\.wslconfig`, then run `wsl --shutdown`:

   ```ini
   [wsl2]
   networkingMode=mirrored
   ```

   Ubuntu then shares your PC's network address. Players connect to your **Windows PC's IP
   address** (from `ipconfig`) and the port shown on the server's **Overview**.

2. **Allow the game ports through the Hyper-V firewall** that sits in front of WSL. In an
   admin PowerShell, for example for the first Bedrock server:

   ```powershell
   New-NetFirewallHyperVRule -Name "MinecraftTCP" -DisplayName "Minecraft TCP" -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol TCP -LocalPorts 19132
   New-NetFirewallHyperVRule -Name "MinecraftUDP" -DisplayName "Minecraft UDP" -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol UDP -LocalPorts 19140,7551
   ```

3. **Allow the same ports in Windows Defender Firewall**, and make sure Windows treats your
   network as **Private**:

   ```powershell
   New-NetFirewallRule -DisplayName "Minecraft TCP" -Direction Inbound -Protocol TCP -LocalPort 19132 -Action Allow
   New-NetFirewallRule -DisplayName "Minecraft UDP" -Direction Inbound -Protocol UDP -LocalPort 19140,7551 -Action Allow
   ```

**Which ports?** A **Java** server needs TCP on its port (25565 for the first one). Current
**Bedrock** servers use the NetherNet transport: TCP on their `server-port` (19132 for the
first), UDP on their `server-udp-ports` (both in **Configuration**) and UDP 7551 for LAN
discovery. Opening only UDP 19132, as older Bedrock guides say, isn't enough. Each new server
gets its own ports, so add rules for those too. To open the panel from other PCs, allow TCP
8080 (or 8443 with HTTPS) the same way. If `ufw` is active inside Ubuntu, the panel opens the
game ports there as usual; the Windows firewalls still need their own rules.

**Keep in mind:**

- **WSL can stop Ubuntu when nothing on Windows is using it**, for example a while after you
  close the last Ubuntu window, and it only starts after you sign in to Windows. Your game
  servers stop with it. For servers that are always up, keep an Ubuntu window open, or use a
  real Ubuntu machine or VM.
- For players outside your home, forward the same ports on your router to your **Windows
  PC's** IP address.

## 2. Sign in

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/sign-in.png"><img src="images/sign-in.png" alt="Sign-in page"></picture>

There are two kinds of account:

- **Linux accounts** in the `sudo` or `redstonepanel` group sign in with their normal Linux
  username and password. They are panel admins. To let someone in without giving them
  `sudo`, run `sudo usermod -aG redstonepanel alice`.
- **Panel accounts** exist only in the panel. Admins create them under **👥 Users** (see
  [Users](#16-users)), or root creates one with `sudo redstonepanel add-user alice --role user`.
  Forgot the password and no other admin can reset it under **Users**? Run
  `sudo redstonepanel reset-password NAME` on the server (in an administrator prompt on
  Windows, without `sudo`); it signs that account out everywhere.

Once an admin sets it up, **Sign in with Discord** works too; see
[Sign in with Discord](#sign-in-with-discord-128) *(1.28)*.

On **Windows** the first kind is **Windows accounts** in **Administrators** or a local group named
**RedstonePanel**, with their Windows password, and both kinds can add
[Windows Hello](#windows-hello-passkeys).

Admins can turn sign-in off for devices on your home network; see
[Panel Settings](#17-panel-settings-name-https-sign-in).

### Remember this device

From 1.24, tick **Remember this device for 30 days** when you sign in (with a password, a
two-factor code or [Windows Hello](#windows-hello-passkeys)) on your own computer or phone, and
that browser stays signed in for 30 days instead of 12 hours. Each panel remembers you on its
own, so tick it on every panel you use. Don't tick it on a shared or borrowed computer.

Your remembered devices are listed under **👤 Account → Remembered devices**, by browser and
system (for example *Edge on Windows*), with when and from where each was last used. **Forget**
signs one out at once (use it for a lost phone), and **Forget All Other Devices** signs out
every one but the device you are using. Signing out on a device forgets it too. A new password,
a disabled or deleted account forgets all of them. After 30 days the device asks you to sign in
again.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/remembered-devices.png"><img src="images/remembered-devices.png" alt="Remembered devices under the Password button" width="420"></picture>

### Two-factor sign-in

Any account, panel or Linux, can ask for a second step after the password: a six-digit code
from an authenticator app on your phone (Google Authenticator, Microsoft Authenticator, Aegis,
1Password, Bitwarden and so on).

1. Click **👤 Account** in the sidebar, then **Set Up Two-Factor**.
2. Scan the QR code with the app, or type the key under it.
3. Type the code the app shows and click **Turn On**.
4. **Save the ten recovery codes** it shows (Copy, Download, or print them). Each one signs you
   in once if you lose your phone. They aren't shown again.

From then on the sign-in page asks for a code after your password. Turning it on signs out
your other browsers, which sign in again with a code. Under **👤 Account** you can also see
how many recovery codes are left, make new ones, or turn it off (both need a current code).

Lost your phone and your recovery codes? Another admin can click **Reset two-factor** for a
panel account under **👥 Users**, or root runs `sudo redstonepanel reset-2fa NAME` (this works
for Linux accounts too). Wrong codes count towards the same limit as wrong passwords: five
in ten minutes and that account and address wait a few minutes.

Admins can make it compulsory for every admin; see
[Panel Settings](#17-panel-settings-name-https-sign-in). A [Windows Hello](#windows-hello-passkeys)
sign-in counts as both steps.

### Windows Hello (passkeys)

From 1.24, on a panel installed on **Windows**, any account (Windows or panel) can sign in with
**Windows Hello**: your face, fingerprint or Windows Hello PIN, instead of a password. The panel
keeps only a public key (a *passkey*); the PIN or fingerprint never leaves Windows. Linux panels
keep Linux accounts, panel accounts and two-factor codes.

1. Sign in as usual, click **👤 Account**, and under **Passkeys (Windows Hello)** type your
   password, give the passkey a name if you like (for example *Desk PC*) and click
   **Add Passkey**. Windows asks for your face, fingerprint or PIN.
2. Next time, click **Sign in with Windows Hello** on the sign-in page. No user name needed:
   the passkey says whose it is.

<p><picture><source media="(prefers-color-scheme: light)" srcset="images/light/windows-hello.png"><img src="images/windows-hello.png" alt="The sign-in page of a Windows panel, with Sign in with Windows Hello" width="300"></picture> <picture><source media="(prefers-color-scheme: light)" srcset="images/light/passkeys.png"><img src="images/passkeys.png" alt="Passkeys (Windows Hello) under the Password button" width="340"></picture></p>

A passkey can also live on your **phone** (Android or iPhone) or a security key. When you click
**Add Passkey**, choose **Use another device** in the Windows window, scan the QR code with the
phone's camera and let it save the passkey; Bluetooth must be on on both. To sign in, click
**Sign in with Windows Hello**, choose the phone and scan the code again.

It counts as two-factor sign-in on its own (the PC's key plus your face, finger or PIN), so it
also meets **Require two-factor sign-in for admins**. Browsers allow passkeys only at a name,
not an IP address, and only over HTTPS or at `http://localhost`, so it works at
`http://localhost:8080` on the PC itself, or from other machines at a host name with a trusted
certificate (see [HTTPS](#17-panel-settings-name-https-sign-in)). A passkey belongs to the
address it was added at: one added at `localhost` works there only. Each account can have up to
ten. **Remove** takes one away; an admin's **Reset two-factor** (or **Remove passkeys**) under
**👥 Users**, or `redstonepanel reset-2fa NAME` in an administrator prompt, removes them all.

### On a phone

The panel works on a phone or a small tablet. Below 768 px wide:

- The sidebar becomes a menu: tap **☰** in the top bar, which also names the open server. The
  menu closes when you pick something, tap outside it or press Escape.
- On a server's page, **Start**, **Restart** and **Stop** are large buttons across the top, and
  the tabs scroll sideways.
- Tables (the dashboard's servers, backups, files, the access log) become cards, and dialogs
  fill the screen.
- Live Chat keeps its box above the on-screen keyboard, and fields don't make the page zoom in.

<p><img src="images/phone-dashboard.png" alt="The dashboard on a phone" width="260"> <img src="images/phone-menu.png" alt="The menu open on a phone" width="260"> <img src="images/phone-server.png" alt="A server's page on a phone" width="260"></p>

**Open on your phone.** On a computer, click **📱 Open on your phone** in the sidebar and scan the
QR code with the phone's camera. The code is made by the panel itself, so the address never
goes to an outside service. If you opened the panel as `localhost`, it offers this machine's
network addresses instead.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/phone-qr.png"><img src="images/phone-qr.png" alt="The Open on your phone dialog with a QR code"></picture>

**Install it as an app.** Over HTTPS, Android's Chrome offers **Install app** (or ⋮ → **Install
app**), and on an iPhone use Safari's **Share → Add to Home Screen**. The panel then opens in
its own window with the RedstonePanel icon, without the browser's address bar. Browsers only
install apps from HTTPS sites, so on plain HTTP the phone can only add a bookmark to its home
screen; turn on HTTPS in [Panel Settings](#17-panel-settings-name-https-sign-in). If the phone
can't reach the panel, the app shows **Can't reach the panel** with **Try again**.

## 3. The dashboard

When no server is selected, the right side shows the state of this machine and everything the
panel relies on. It's what you see after signing in, and **📊 Dashboard** in the sidebar brings
it back. It refreshes every 10 seconds while the page is open.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/dashboard.png"><img src="images/dashboard.png" alt="The dashboard on a cluster master"></picture>

- **Set up RedstonePanel** (admins) comes first on a new panel: four steps to a safe setup.
  1. **Create your first server**: opens **➕ New Server**. If the firewall `ufw` is missing or
     off, it says so here, because the panel opens game ports only through `ufw`.
  2. **Back up your worlds**: a button for each server without a backup schedule, which opens
     its **Backups** tab ([Backups](#9-backups)).
  3. **Choose how the panel is reached**: **Turn on HTTPS** opens Panel Settings at
     **Connection**. On a home network you trust, **Keep HTTP, this is my home network** ticks
     the step instead.
  4. **Get told when something breaks**: opens Panel Settings at
     [Notifications](#notifications).

  <picture><source media="(prefers-color-scheme: light)" srcset="images/light/setup-guide.png"><img src="images/setup-guide.png" alt="The setup guide on the dashboard, three of four steps done"></picture>

  Steps tick themselves from what the panel can see, so a step done from the command line or by
  another admin counts too. On a cluster node, joining the cluster ticks the HTTPS step; on a
  master, servers on the nodes count for the first step. The card goes away when every step is
  done. **Hide guide** hides it for every admin; Panel Settings → **Setup guide** shows it again,
  and is also where you can take back **Keep HTTP**.
- **Needs attention** comes first, and only lists what's wrong: a disk over 90% full, memory
  or swap nearly full, a failed or crash-looping server, a failed backup, a Java server whose
  Java isn't installed, a game port the firewall (ufw) blocks, a stopped Phantom proxy, a
  certificate expiring within 14 days, an unreachable cluster node, or a newer RedstonePanel
  in apt. Items about a server have an **Open** link.
- **CPU, Memory, Disk, Game servers**: use right now, with the load average, swap, the free
  space where the servers live, players online and network traffic.
- **History**: charts of the machine's CPU, memory, the disk holding the servers, and network
  traffic in and out, for the **Last 24 hours** (one point a minute) or the **Last 7 days**
  (15-minute averages). The panel measures every minute whether anyone is watching. Point at
  a chart, or touch it on a phone, to read a value.
- **Game servers**: one row per server with its state and uptime, CPU (a share of the whole
  machine), memory, players online and **TPS** (Java servers with RCON set up), folder size, backups and
  when the next backup and restart are due. Click a row to open the server. Folder sizes are
  measured in the background every 10 minutes, so a new server shows *measuring…* at first.
- **Host**: host name, Ubuntu release, kernel, uptime, time zone, addresses, the panel's
  version and whether an update is waiting.
- **Disks**: each file system holding the servers, backups and panel data, with free space.
- **Supporting services**: the panel itself, failed units, installed Java versions and which
  servers use each (with **Install** and **Remove**, see [Java versions](#java-versions)), `screen`, the firewall, Phantom proxies, backup and restart timers, HTTPS
  and its certificate, notifications, and the cluster.
- On a cluster master, **Cluster** adds a card per panel with its CPU, memory, disk, servers
  online and anything that needs attention. Nodes need RedstonePanel 1.11 or newer for this.

Visitors from a trusted local network who haven't signed in see the dashboard without
addresses, versions, certificates or settings.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/overview.png"><img src="images/overview.png" alt="Dashboard with a Java server selected"></picture>

The sidebar on the left holds everything that isn't about one server:

| Item | What it does |
| --- | --- |
| **RedstonePanel** logo, version and name | The redstone "R" logo, the panel's version (for example `v1.16.4`) and its name, such as **Survival Box**, so you can tell several panels apart. |
| **➕ New Server** | Create a server, import one, or restore a removed one. |
| **📊 Dashboard** | This machine's resources, services and what needs attention (above). |
| **🌐 Cluster** | On a cluster master: every panel's servers (see [Clusters](#18-clusters)). |
| **🔀 Port forwarding** | Admins: what to set up on your internet router so players outside your home can join (see [Port forwarding](#port-forwarding)). |
| **🔗 Join pages** | Admins: a public page per server that tells players how to join (see [Join pages](#join-pages)). |
| **🖥️ Console** | The panel's live activity log. |
| **📋 Templates** | Saved server settings to reuse. |
| **Sort by** | Name A–Z, Z–A, or online servers first. |
| Server list | Every server, grouped by edition: green dot = running, grey = stopped, with its version and port. Click one to open it. On a cluster master, the master's own servers sit under its 🌐 name, marked (master), and each node's servers follow under the node's 🌐 name, grouped by edition the same way. A machine's name is its Panel name, or else its host name. Click a heading to fold it; a folded heading shows how many of its servers are online, and the panel remembers what you folded in this browser. |
| **♻️ N removed servers: restore** | Shown when servers were uninstalled with **Keep World**. |
| **👥 Users / 🛡️ Settings / 👤 Account** | Accounts and panel settings (admins), and changing your own password (panel accounts) and two-factor sign-in (all accounts). |

In the **top right corner** of every page (at the right end of the top bar on a phone) are two
small buttons, also saved in your browser:

- The **sun** or **moon** switches between light and dark mode with one click. The sign-in page
  has it too.
- The **colored dot** picks the accent color: **Redstone Red** (the default), Diamond Blue,
  Emerald Green or Amethyst Purple.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/accent-color.png"><img src="images/accent-color.png" alt="The accent color choices under the colored dot, beside the sun/moon switch"></picture>

### Port forwarding

Players on your home network join with the machine's LAN address. Players anywhere else reach
your internet address, so your internet router (pfSense, or the box from your provider) has to
pass each game port on to the right machine. **🔀 Port forwarding** (admins) lists exactly what
to forward, for every server on this panel and, on a cluster master, on every node, with each
machine's LAN address. This is about the router in front of your machines; the panel already
looks after the firewall (`ufw`) on each machine.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/port-forwarding.png"><img src="images/port-forwarding.png" alt="The Port forwarding page on a cluster master"></picture>

- **Your internet address**: type your router's WAN address, or a dynamic DNS name for it.
  **Ask the router** asks your own router with NAT-PMP or UPnP (on pfSense: Services > UPnP &
  NAT-PMP, off by default). The panel never asks an outside "what's my IP" website. If the
  address starts with 100.64 to 100.127, your provider shares it between customers (carrier-grade
  NAT) and port forwarding can't work; a private address (192.168.x.x, 10.x.x.x) means a second
  router in front of yours.
- **Forward these**: one line per forward: outside port, protocol, the machine's LAN address and
  inside port, and what it's for. **Copy as text** copies the list.
  - Java: TCP on the server port. If they're set up, also Geyser (UDP, Bedrock players on a
    Java server) and Simple Voice Chat (UDP).
  - Bedrock 1.26.50 and later (NetherNet, the default): TCP on the server port and UDP on its
    `server-udp-ports` (the panel sets both to the same port). Keep the outside and inside port
    the same. Bedrock with `transport=raknet`: UDP on the server port.
- **Two servers want the same outside port**: with one internet address, each outside port can
  go to only one server. Two servers on different machines that both use 25565 can't both be
  forwarded; give one another port in its **Configuration** tab, or turn on **Open on router**
  below, which gives the second one another outside port on the router. With **A proxy routes
  Java players by name** on (Server names), Java servers sharing 25565 aren't a clash.
- **Open on router (UPnP)** *(1.33.4, off by default)*: the panel makes the forwards on your
  router itself, with UPnP, and renews them. Tick it for each machine (on a cluster master, the
  nodes are listed too; each machine asks the router for its own, since a router only lets a
  device forward ports to itself). Every server keeps its own port: when another machine already
  has that port on the router, this one gets the next free outside port, for example outside
  25566 to Batman's 25565. Join pages, the Discord server list and Server names (its SRV record,
  so Java players still type just the name) show the outside port. A Bedrock server (1.26.50 and
  later) is told your internet address and the outside gameplay port in its `server-udp-ports`
  (`address:outside:inside`, the address from the router, kept up to date when it changes), and
  needs one restart from the panel each time that changes. An outside port or a port range you
  type into `server-udp-ports` is kept; the panel only keeps the address current. Saving
  server.properties in the panel updates the router at once; an edit made outside the panel is
  picked up within about 2 minutes. Without the address, players outside
  get as far as the trust prompt and then the connection error. Untick **Java game ports too** where a proxy such as HAProxy
  takes 25565. Turning it off removes only the forwards the panel made and puts
  `server-udp-ports` back.

  On **pfSense**: Services > UPnP IGD & PCP (UPnP & NAT-PMP on older versions): tick **Enable**
  and **Allow UPnP Port Mapping**, External Interface WAN, Interfaces LAN, tick **Default deny**
  and add one ACL line per machine, which **How to set it up** writes for you, for example
  `allow 1024-65535 192.168.1.20/32 19132-25565`. The forwards show under Status > UPnP IGD &
  PCP. For Bedrock, also go to Firewall > NAT > Outbound, switch to **Hybrid Outbound NAT**, and
  add a rule per machine with Bedrock servers: Interface WAN, Source that machine's address `/32`,
  **Static Port** ticked. It keeps the gameplay port the same on the way out. A router with UPnP off, or a second router in front (double NAT, carrier-grade NAT), still
  needs the forwards by hand.

  <picture><source media="(prefers-color-scheme: light)" srcset="images/light/port-forwarding-router.png"><img src="images/port-forwarding-router.png" alt="Open on router: a forward for each machine, one of them on another outside port because another machine has the usual one"></picture>
- **A router that looks like pfSense or OPNsense** *(1.34.3)*: when the router's UPnP answer shows a
  FreeBSD miniupnpd and a machine has a Bedrock server, a note under your internet address shows the
  static-port outbound NAT rule that machine needs. Nothing else changes.
- **Check from here** connects to your internet address from this machine and, for Java and
  RakNet servers, asks the server for its name so it can tell when the wrong server answered.
  It only works when the router loops connections back inside (pfSense: **NAT Reflection**);
  "No answer" doesn't prove a forward is wrong. The real test is a phone on mobile data.
- **How to set it up**: step-by-step for **pfSense** (Firewall > NAT > Port Forward, with the
  exact values for each rule, and TCP/UDP in one rule where a port needs both) and for **other
  routers**. Give each machine a fixed address first (a DHCP static mapping or reservation), or a
  forward stops working when its address changes.
- **Only if you need them**: Query (UDP), for server-list websites.
- **Leave these closed**: RCON, NetherNet LAN discovery (UDP 7551) and Phantom are for the home
  network only. The panel's own port is listed as optional and not recommended: a VPN into
  your home (pfSense has WireGuard and OpenVPN) is safer than putting the panel on the internet.
  If you do forward it, use HTTPS and two-factor sign-in for every admin.

Nodes older than 1.16.14 show only their game ports, with the address the master knows them by.

#### Nodes at other places *(1.29.2)*

A cluster node doesn't have to be in your home: it can be a VPS, at a friend's house or on a second
internet line, behind a router of its own. Its servers are then reached on **that** address, so
the master needs to know it. On a cluster master, **Nodes at other places** shows each node's
public address and where its servers are reached:

- **Find it by itself** (the default): every 5 minutes the master asks each node, and the node
  looks it up on its own network card (a VPS has its public address there), then from its router
  (NAT-PMP or UPnP, as **Ask the router** does) and, only when you use [Server names on
  Cloudflare](#server-names-on-cloudflare-129-host-names-1291), from Cloudflare. A node whose
  address is the same as the master's is at home and changes nothing. **Ask the nodes now** asks
  straight away. A node that misses one answer keeps its last address.
- **Same as this panel's**: always the master's address.
- **Always use this address**: type the node's public IPv4 address, from its router's status
  page or the VPS provider's.

This is the same choice as the node's row under **Settings → Server names**: change it in either
place. When a node is somewhere else, its servers' **join pages** (still served by the master) show
the node's address (or its host name on Cloudflare), **Forward these** marks its lines "its own
router", **How to set it up** says those forwards go on the node's router, and two servers at
different addresses no longer clash over a port. **Check from here** tries a node's forwards at its
own address. A node that can't tell (its router answers neither NAT-PMP nor UPnP, or it runs an
older RedstonePanel) keeps the master's address until you type one. To join such a node to the
cluster, see [A node on another network](#18-clusters).

#### Port check

The top of the page (since 1.23.1) compares every port the servers and the panel need with what
is really using each port on the machine (on a cluster master, on every member). It catches
what can happen outside the panel: another program on a server's port (a Docker container, a
server started by hand, another panel), two servers edited by hand onto one port, a mod or plugin
the panel doesn't know opening a port, and a server set to the panel's own port.

- **Who holds a port** is named, so you can change or stop that program yourself: its name,
  process id, path and command line (which often shows the port setting itself), the systemd
  unit or Windows service it runs as, or the Docker container and its published port. A Java or
  Bedrock server the panel didn't start is recognised as one. The panel never stops or changes
  another program. When nothing visible holds a port (Docker publishing it through firewall rules
  only, or the Windows HTTP service), it says so and gives the command that shows more.
- **Fixed by itself**, because nothing outside the machine relies on them: RCON and Query ports,
  the known mods' ports above (now also when another program holds them), and a port a mod the
  panel doesn't know opened, when exactly one line in that server's `config` or `plugins` files
  sets it. **Needs attention** says what moved until the server restarts.
- **Move to a free port** moves a server's game port (with its IPv6, Query and gameplay ports)
  to the next free one, stops and starts the server if it was running, opens the new port in the
  firewall and tells you what to change on your router. The join page follows by itself.
- **Starting** a server from the panel while another program holds its game port is refused with
  the reason, instead of the server crashing and restarting over and over.
- Ports a server opened through a mod the panel doesn't know are listed and remembered, so no
  new server or mod is given them.
- **Check the router** reads the router's forwards over UPnP and says which point to the wrong
  machine or port, are turned off, or lead to a port no server uses now. pfSense lists only the
  forwards UPnP made, not the ones under Firewall > NAT > Port Forward.
- Problems also show under **Needs attention** with a **Port check** link, the **Last crash** card
  links here when a port was taken, and the `port_conflict` webhook (Panel Settings >
  Notifications, on by default) sends each new problem once.
- `sudo redstonepanel ports` prints the same list on the command line, also while the panel is
  stopped (for example when another program took the panel's own port).

### Join pages

Telling a new player how to join usually means a message with the address, the version and,
for a modded server, which mods to get. **🔗 Join pages** (admins) gives each server a public
page that says all of it and keeps itself up to date: whether the server is online, how many
are playing, the address to type, the Minecraft version, and for a modpack server the exact
pack to install.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-page.png"><img src="images/join-page.png" alt="A server's join page, as a player sees it"></picture>

Nothing is public until you turn it on, twice: the port, and then each server's page.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-pages.png"><img src="images/join-pages.png" alt="The Join pages page in the panel"></picture>

- **The public port** (8444 unless you change it). Join pages have a port of their own, so you
  can forward that one port on your router and keep the panel off the internet. The port
  answers nothing but the join pages: there is no sign-in page on it and none of the panel.
  It uses HTTPS with the panel's certificate when the panel does. The panel opens the port in
  this machine's firewall; for players outside your home, forward TCP 8444 on your router too
  (see [Port forwarding](#port-forwarding)).
- **Also list the public pages at /join** adds a page that lists them. Off, a page is found
  only by its own link.
- **Servers**: press **Set up** next to a server, tick **Make this server's join page
  public** and **Save page**. The link appears under the server, with **Copy link** to send
  to your players.
  - **Link name** is the end of the link, for example `/join/survival`. Under it is the page's
    whole web link, which uses the join pages' address (the Cloudflare Tunnel's join name when
    there is one).
  - **Server address in Minecraft** is what players type under **Multiplayer → Add Server**: the
    game server, not the page's web link, so it can differ from it (for example
    `minecraft.example.org` for the game and `join.example.org` for the page). *(1.33.2)* Leave it empty to use your internet address from **🔀 Port
    forwarding** with the server's own port. Type one here for a server with its own name, and
    add `:port` when your router shows a different port outside. The panel never publishes an
    address it worked out by itself: with no address anywhere, the page asks players to get it
    from you. *(1.33.4)* A visitor on the server's own home network also sees **At home** with
    the machine's LAN address and the server's own port, since many routers don't loop the public
    address back inside (pfSense never does for forwards made over UPnP). Nobody else sees it.

    <picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-page-addresses.png"><img src="images/join-page-addresses.png" alt="A join page's form: the Link name with the page's whole web link, set by Cloudflare Tunnel, and the Server address in Minecraft"></picture>
  - **Unlisted** gives the page a long random link instead of the link name, for a
    friends-only server. It can't be guessed and never appears in the list. **Make a new
    link** replaces it; the old link stops working.
  - **Show who is playing** adds the players' names. Off, only the number is shown.
  - **Let visitors start the server** *(1.26)* shows a **Start the server** button on the page
    while the server is stopped or asleep, so a friend can start it without an account. The
    page then says **Starting** and turns **Online** when they can join. Anyone who can open
    the page can press it, so it's off by default: the panel starts a server at most once every
    2 minutes from its page, and each visitor at most 3 times an hour. On a page open to
    anyone it never stops a server; pair it with [Sleep mode](#sleep-mode) so it stops by itself
    again when nobody plays. To let only some people start it, or let moderators stop it, see
    [Who can see a join page](#who-can-see-a-join-page-128).
  - **A note for players** and **a link of your own** (a Discord invite, a website) appear at
    the top of the page. Only `https://` links are accepted.
  - **Where players get the mods** (mod servers). A server made **From a modpack** on Modrinth
    links to that exact pack version by itself, with an **Open in Modrinth App** button and
    steps for Modrinth App and Prism Launcher. Any other mod server offers its
    [player pack](#player-packs) *(1.21.6)*: a download made from the server's own mods. A
    link pasted here is shown only when the player pack is off.

What a page shows depends on the server:

| Server | The page says |
| --- | --- |
| Vanilla, Paper, Purpur | The address, the Minecraft version, "No mods are needed", and how to add the server in the game. |
| Paper or Purpur with Geyser | The same, and the address and port for Bedrock players. |
| Fabric, Quilt, Forge, NeoForge | The loader and version, the modpack to install (see above), and how to join with a launcher that handles mods. |
| Bedrock | The address and port, an **Add this server to Minecraft** button for phones, tablets and Windows, and the steps by hand. |

<img src="images/phone-join-page.png" width="280" alt="A join page on a phone">

A page never shows a LAN address, the machine's or a node's name, a folder, the panel's
version, account names or the list of plugins. A page open to anyone sets no cookies and has
no forms. The server is asked for its player count at most once every 30 seconds, however many
people look.

On a cluster master the list includes the servers on every node, and the master serves their
pages; nodes open nothing. A node's own join pages belong to that node's admin and can't be
turned on from the master. If a node can't be reached, its servers' pages stay up and say
offline.

#### Who can see a join page *(1.28)*

**Who can see this page**, in a server's join page settings, decides who sees how to join and
who may press **Start** and **Stop**:

- **Anyone with the link**: as before, no sign-in.
- **Anyone who signs in**: visitors sign in first. Everyone signed in sees how to join, and can
  press **Start the server** if **Let visitors start the server** is ticked. Nobody gets **Stop**
  in this mode, and role rows don't count.
- **Signed in, by permission**: you choose, row by row, who may **See how to join**, **Start**
  and **Stop**. Rows add up. A row can be anyone who signs in, a panel account, panel accounts
  by their permissions on this server (**View** lets them see, **Start only** lets them start,
  **Start/stop/restart** lets them start and stop, as set on the [Users](#what-a-helper-may-do)
  page), anyone in your Discord
  server, a Discord role, or **Visitors who aren't signed in**. That last row lets everyone with the
  link see the page and press **Start** without signing in, while signing in adds what other rows
  give (for example **Stop** for moderators); it can never give Stop. Panel admins can always do
  everything. For example: anyone in
  your Discord server sees the address and may start the server, the **Moderators** role may
  also stop it.

Visitors sign in **with a panel account** (from the Users page; a plain account with no server
permissions is enough for a player), **with Discord** (once
[Sign in with Discord](#sign-in-with-discord-128) is set up), or either. Discord is optional: a page
that needs sign-in works with panel accounts alone. This computer's own Linux or Windows
accounts can't sign in on a public page, and the page's sign-in is never a panel sign-in: it
only opens join pages.

**Must be in our Discord server** turns away Discord visitors who aren't in it. They see the
**Discord invite link** you paste (shown as **Join our Discord**; make one that never expires)
and can come back once they joined. Someone who signs in but may not see the page is told so,
with the same invite.

**Stop** asks first when people are playing. The page refuses to stop a server while a backup,
a restore or an update runs, and stops it at most once every 2 minutes. Each signed-in visitor
may press **Start** 5 times an hour. Starts and stops from a page are in the panel log with who
pressed them, for example `[JOIN] discord:Steve (Discord user id) (from 203.0.113.7) stopped
survival from its join page.`

A page that needs sign-in uses a cookie that is only for the join pages and lasts 12 hours.
Discord roles are checked again every 10 minutes through the [/start bot](#discord-start) when it
is in your Discord server; without it, Discord visitors sign in again after 30 minutes. A Discord
account that leaves your Discord server or loses its role loses what the role gave. The sign-in
form only accepts posts from the page itself. Panel sign-in limits apply to it too, and panel accounts with
two-factor sign-in on are asked for their code.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-access.png"><img src="images/join-access.png" alt="Who can see this page: signed in, by permission; anyone in our Discord server may see and start, the Moderators role and panel accounts by their permissions may also stop"></picture>

#### Join pages through a proxy (HAProxy or Cloudflare) *(1.21.9)*

Already run HAProxy (for example the HAProxy package on pfSense) or Cloudflare for your
website? Then players can open the join pages on your own domain and certificate, like
`https://play.example.com/join/survival`. The proxy sends every path that starts with `/join` to
the panel's join port. The port itself keeps working as before.

In **🔗 Join pages**, under **Through a proxy (HAProxy or Cloudflare, optional)**:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-pages-proxy.png"><img src="images/join-pages-proxy.png" alt="The Through a proxy section of Join pages, with the HAProxy settings to copy"></picture>

- **The proxy's address**: the address HAProxy or a Cloudflare Tunnel connects to the panel
  from. On pfSense that's its LAN address, for example `10.0.0.1`; for `cloudflared` on the
  panel's own machine it's `127.0.0.1`. Only requests from this address may say which player
  they are for (the `X-Forwarded-For` header). That keeps a separate request limit for each
  player instead of one shared limit for everyone behind the proxy. Anyone else who sends the
  header is ignored, so nobody can use it to get around the limit.
- **Address players open**, for example `https://play.example.com`. The panel uses it for every
  join link it shows (this page, the Mods tab, the map, Discord) and for Sign in with Discord on
  join pages. Leave it empty to keep using your Port forwarding address with port 8444. *(1.33.1)*
  With a join pages' name on the **Cloudflare Tunnel** card, the tunnel sets it: the box shows
  **Set by Cloudflare Tunnel** with a link to that card, and your own address comes back if you
  remove the tunnel's join name.
- **Cloudflare's proxy (orange cloud) sends players here**: for a domain proxied by Cloudflare
  with a port forwarded on your router. Requests from Cloudflare's own addresses may then name
  the player (the `CF-Connecting-IP` header). The panel ships Cloudflare's list of addresses and
  refreshes it from cloudflare.com once a day. Not needed for a Cloudflare Tunnel.
- **Only through the proxy** makes the join port refuse everyone but the proxy (and Cloudflare,
  when that's on). With a tunnel or HAProxy, don't forward 8444 on your router then.
- **HAProxy settings to copy** and **Cloudflare Tunnel settings to copy** show the lines to
  paste, already filled in with this panel's address and port.

**HAProxy on pfSense** (**Services > HAProxy**):

1. **Backend** tab, **Add**: name it `redstonepanel_join`. Under **Server list**, add a server
   with this panel's LAN address and port `8444`. Tick **Encrypt (SSL)** when the panel uses
   HTTPS, and leave **SSL checks** off, because the panel's own certificate is self-signed.
   Under **Health checking**, choose **HTTP** and set **Http check URI** to
   `/join/assets/join.css`.
2. **Frontend** tab: open the HTTPS frontend that already serves your domain. Under **Default
   backend, access control lists and actions**, add an ACL named `join` with **Path starts
   with** `/join`, and an action **Use Backend** `redstonepanel_join` for the ACL `join`.
   Make sure **Use "forwardfor" option** is ticked.
3. **Apply Changes**, then enter pfSense's LAN address as **The proxy's address** in the panel.

**Cloudflare Tunnel** (no port forwarding at all):

1. In the Cloudflare dashboard, open your tunnel (**Networks > Tunnels**) and add a **public
   hostname**: your domain, path `^/join`, service type **HTTPS** (or **HTTP** when the panel
   uses HTTP) and URL `localhost:8444` when `cloudflared` runs on the panel's machine, or the
   panel's LAN address with port 8444 when it runs elsewhere. Under **Additional application
   settings > TLS**, turn on **No TLS Verify**, because the panel's certificate is
   self-signed. A tunnel run from a `config.yml` file takes the lines from **Cloudflare Tunnel
   settings to copy** instead.
2. In the panel, enter the address `cloudflared` connects from as **The proxy's address**
   (`127.0.0.1` on the same machine), and tick **Only through the proxy**.

**Cloudflare's proxy (orange cloud) with port forwarding**: Cloudflare carries only some
ports, and 8444 isn't one of them. Forward a port it does carry, such as 8443 or 2053, on your
router to the panel's port 8444, set the **Address players open** to
`https://play.example.com:8443` (or leave out the port when you forward 443), and tick
**Cloudflare's proxy (orange cloud) sends players here**. Set Cloudflare's SSL/TLS mode to
**Full**, because the panel's certificate is self-signed.

On a cluster, point the proxy at the master only. It serves the pages of every node's servers.

#### Cloudflare Tunnel, set up by the panel *(1.29)*

With `cloudflared` running, the panel can set up the tunnel itself, for the join pages and for
the panel: **🛡️ Settings → Cloudflare Tunnel**. You pick a domain and two names, like
`play.example.org` for the join pages and `panel.example.org` for the panel, and the panel adds
the tunnel's routes and the DNS names, and keeps them in step when its ports or HTTPS change.
Players and you then open them from anywhere with a real certificate, and nothing needs
forwarding on the router for them. Game ports still do (see Port forwarding): a tunnel carries
web pages only. SFTP stays a forwarded port too.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cloudflare-tunnel.png"><img src="images/cloudflare-tunnel.png" alt="The Cloudflare Tunnel card: a tunnel the panel set up, the panel's and join pages' names, and a node dashboard"></picture>

##### Making the API token

The panel uses a **profile API token** with two permission policies: one for your **account**
(tunnels and Access belong to the account) and one for your **domain** (DNS names belong to the
zone). A token with only a zone policy can't make or change tunnels, however many zone
permissions it has.

1. In the Cloudflare dashboard open **My Profile → API Tokens → Create Token**, and press
   **Get started** next to **Create Custom Token**. Give it a name, like `RedstonePanel`.
2. **Account policy.** Under **Permissions**, set the first row to:
   - **Account** · **Cloudflare One Connector: cloudflared** · **Edit** (older dashboards call it
     **Cloudflare Tunnel**). The panel uses it to make the tunnel, get its token, change its routes,
     check its health and delete it.
   - Only if you'll use Cloudflare Access: press **+ Add more** and add **Account** ·
     **Access: Apps and Policies** · **Edit**.
3. **Zone policy.** Press **+ Add more** and add:
   - **Zone** · **Zone** · **Read**: to find your domain when you save the token;
   - **Zone** · **DNS** · **Edit**: to add and remove the panel's DNS names.
4. **Account Resources:** **Include** → your account (the one your domain is in). Without this the
   account permissions do nothing.
5. **Zone Resources:** **Include** → **Specific zone** → your domain (for example
   `example.org`).
6. Leave **Client IP Address Filtering** empty, or add this machine's public address. Set a **TTL**
   if you want the token to expire (then paste a new one before it does).
7. **Continue to summary.** It must show two lines: one starting with your **account** and listing
   Cloudflare One Connector: cloudflared: Edit (and Access: Apps and Policies: Edit), and one
   starting with your **domain** listing Zone: Read and DNS: Edit. Press **Create Token** and copy
   it (Cloudflare shows it once).
8. Paste it into **🛡️ Settings → Cloudflare Tunnel → Cloudflare API token** and press **Save**. It's
   kept on this machine only, never shown again.

Nothing else is needed: extra permissions only make the token more powerful if it ever leaks.

**Starting from nothing: Set up a tunnel.** Paste the API token (see *Making the API token* above), choose the domain and the
names, and press **Set up a tunnel**. With no commands to run, the panel:

1. installs `cloudflared` from Cloudflare's own package source: its signed apt repository
   (`pkg.cloudflare.com`) on Linux and the Raspberry Pi, so it updates with the rest of the system,
   or Cloudflare's MSI on Windows, checked against GitHub's SHA-256 and Cloudflare's signature;
2. makes a tunnel managed in Cloudflare, named after the panel, in your account;
3. installs and starts cloudflared's service with that tunnel's token, which goes straight to
   cloudflared and is never shown or kept by the panel;
4. adds the routes and DNS names (Apply, below).

If cloudflared's service doesn't start (often because the machine can't reach Cloudflare on
outgoing port 7844), the panel says why, takes the half-made service away and deletes the new
tunnel. **Remove the tunnel** takes everything away again: the panel's names in DNS and Access,
cloudflared's service, and the tunnel in Cloudflare. Tick **also uninstall cloudflared** to remove
the program too when the panel installed it. A tunnel you made yourself is never deleted.

**Already have cloudflared?** Made with Cloudflare's own steps (Cloudflare dashboard → **Zero
Trust → Networks → Tunnels → Create a tunnel**, then `sudo cloudflared service install <token>` on
Linux or `cloudflared.exe service install <token>` in an administrator terminal on Windows), the
panel finds it and adds its names to it with **Apply**. The card says what it found:

- **Tunnel managed in Cloudflare** (what the dashboard makes): the panel changes the tunnel's
  routes through Cloudflare's API. It needs the **API token** (see *Making the API token* below).
  cloudflared picks up a change within seconds, without a restart.
- **Tunnel managed in a file** (`config.yml`, made with `cloudflared tunnel create`): the panel
  writes its routes between two marked lines at the top of the file's `ingress:` list, has
  cloudflared check the file, and restarts cloudflared (a few seconds without web pages). If the
  check or the restart fails, the old file goes back. The token is optional here: with one the
  panel also adds the DNS names, without one it shows the `cloudflared tunnel route dns` commands
  to run.
- **On another machine** (a Pi, a router, a container): choose it, enter that machine's address
  and this panel's address as it reaches it, and pick the tunnel from **Load my tunnels**. This
  works for tunnels managed in Cloudflare.

Then **Apply**. The card lists what it will add first. Only what the panel made is ever changed
or removed: your own routes, DNS records and Access applications stay as they are, and a name that
already points somewhere else is refused rather than taken over. **Remove** takes the panel's
names off again. **Check from outside** opens each name the way a visitor does and shows the
tunnel's health.

- **Public access to the admin panel** is on, since the panel asks everyone to sign in. Turn it
  off to publish only the join pages; the panel is then reached on your own network as before.
  While it's on, tick **Require two-factor for admins** under Sign-in.
- **Cloudflare Access in front of the panel** (recommended, optional): visitors must enter a code
  Cloudflare emails to one of the addresses you list before they even see the sign-in page.
  The join pages never get it, so give them their own name.
- The join pages' address and **The proxy's address** above follow by themselves, and Sign in
  with Discord's panel address becomes the panel's new name (add its redirect in Discord's
  Developer Portal). Each visitor keeps their own sign-in limit through the tunnel. *(1.33.1)*
  The tunnel's names win over addresses typed elsewhere: **Join pages** and **Sign in with
  Discord** show them as **Set by Cloudflare Tunnel**, with a link here. Give the join pages a
  name of their own, not a name that points players at your game servers (that one stays a
  DNS-only record).
- Windows passkeys belong to the address they were made at: add one again at the new name.
- **In a cluster only the master is on the internet.** The master serves every server's join
  page, so only it needs a tunnel; a node's card says so, and a node that runs `cloudflared`
  itself shows a Needs attention note.
- **Node dashboards** (optional, on the master): under **Node dashboards** on the master's card,
  give a node a name (like `basement.example.org`) and press **Apply changes**. The node's own
  panel then opens at that name from anywhere, through the master's tunnel: `cloudflared` on the
  master reaches the node on your network over HTTPS and checks its certificate with the
  cluster's CA. The node itself is never published, runs no `cloudflared` and keeps no token.
  **Open dashboard ↗** on the Cluster page uses the name when you're on the master through its
  tunnel. Leave a name empty to keep that node on your network only. Cloudflare Access, when on,
  covers the named nodes too. Turn on **Require two-factor for admins** on each node you name.
  Needs `cloudflared` on the master itself.

#### Server names on Cloudflare *(1.29, host names 1.29.1)*

With the API token saved, the panel can give this machine a **host name**, like
`minecraft.example.org`, that players type instead of your public address. Every server on the
machine is reached at that one name with its own port, like `minecraft.example.org:25566`. Under
**🛡️ Settings → Internet & players → Server names**, type the name under **Host name** and press
**Save names**. If **Port forwarding**'s public address is already a name in your Cloudflare
domain, the field is filled in from it.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/server-names.png"><img src="images/server-names.png" alt="Server names: the machine's host name, and optional names for single servers, with what Java and Bedrock players type"></picture>

The panel then keeps an **A record** for the host name in Cloudflare, pointing at your public
address. It is **DNS only** (grey cloud), because Cloudflare can't carry Minecraft's own traffic.
The card, the join page and the Discord bot's /start all show exactly what to type.

**A record you made yourself.** If the host name already has an A record that you made, and it
points at the right address, the panel uses it as it is and doesn't change it. Tick **Let the
panel keep it up to date** to have the panel move it when your address changes. It is never
deleted: **Remove all names** leaves it in Cloudflare.

**Names for single servers (optional).** Open **Names for single servers** to give a server its
own name too, like `survival.example.org`:

- the name is a **CNAME** to the host name, so only the host name's record follows your address;
- a **Java** server on any port other than 25565 also gets an **SRV record**, so Java players can
  type just the name without a port. Each Java server needs its own name; a Java and a Bedrock
  server may share one;
- **Bedrock** doesn't read SRV records, so Bedrock players still type the name and the port.

The servers are listed under a heading for each machine (this panel first, then each node). *(1.33.4)*

**A proxy that routes Java players by name.** If a proxy such as HAProxy, mc-router or Velocity
listens on port 25565 and sends each Java player to the right server by the name they typed, tick
**A proxy routes Java players by name**. Then Java names get no SRV record (it would send players
past the proxy, straight to the server's own port), Java join addresses show just the name, and a
Java server may use its machine's host name as its own name. Each Java server still needs its own
name, since that's all the proxy can tell them apart by. Bedrock players still type the name and
the port. *(1.33.4)*

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/server-names-by-machine.png"><img src="images/server-names-by-machine.png" alt="Names for single servers, under a heading for each machine, with A proxy routes Java players by name ticked"></picture>

Without a host name, a server's own name is an A record to your address, as in 1.29.0. Names made
in 1.29.0 turn into CNAMEs once you set a host name; clear the ones you don't need and the panel
removes them.

**Clusters and VPS.** On a master, each node has a row under the host name. By default
(**Find out by itself**) the master asks each node for its public address every 5 minutes (the
node looks at its own network card, then asks its router, then Cloudflare; since 1.29.2 Port
forwarding shows and sets the same choice, see [Nodes at other places](#nodes-at-other-places-1292)):

- a node with the **same address** as the master, behind the same router, needs nothing: its
  servers use this panel's host name with their ports;
- a node with **another address**, like a VPS or a friend's house, shows that address and asks for
  its own host name, like `vps1.example.org`. The panel keeps that name's A record pointing at the
  node's address and follows it when it changes. Until it has a name, its servers show the node's
  address, never the master's.

Choose **Same address as this panel** or **Its own address, typed** to set a node by hand, for
example one older than 1.29.1, which can't say its address. Only the master needs the Cloudflare
token: it makes every record, and the join pages and node dashboards come through its tunnel.

The panel finds your public address by asking Cloudflare which address its requests come from,
and checks again **every 5 minutes**: when your provider gives you a new address, the names follow
by themselves (a built-in dynamic DNS). Choose **Always use this address** to type it yourself
instead.

What it can't do:

- **The game ports still need forwarding** on your router. **🔀 Port forwarding** lists them.
- It doesn't work behind **carrier-grade NAT** (your provider shares one address between homes) or
  **double NAT** (another router in front of yours). The card says when it sees either.

It uses the same token as the tunnel: **Zone · DNS · Edit** is all it needs, and no tunnel is
needed for it. As with the tunnel, only records the panel made are ever changed or removed: a
name that already has someone else's record is refused and shown in red. **Remove all names**
takes the panel's records away again (needed before **Forget token**).

On the right is the selected server. **Start**, **Restart** and **Stop** are always at the top
(**Stop** is the outlined red one), with six tabs underneath. Admins also get **Files** and, on Fabric, Paper and Bedrock servers,
**Mods**, **Plugins** or **Add-ons**.

### Terminal

Admins can open a shell on the machine from the browser: **⌨️ Terminal** at the top of the
Dashboard, or on a machine's card on the Cluster page. It is a full terminal (colours, `htop`,
`nano`, `sudo`), on a phone too, with a row of keys a phone keyboard doesn't have (Esc, Tab,
Ctrl, arrows).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/terminal.png"><img src="images/terminal.png" alt="A terminal open on the Dashboard, logged in as a Linux account"></picture>

<p><img src="images/phone-terminal.png" alt="The terminal on a phone, with its row of keys" width="260"></p>

It is **off** until an admin turns it on under **🛡️ Settings → Terminal**, and it only works
over HTTPS, so what you type can't be read on your network.

**Which account the shell runs as.** Never the panel's own (root). It is always a Linux account
on that machine:

- If you signed in to the panel **with your Linux account**, the terminal opens as that account.
  For 15 minutes after signing in it opens straight away; after that it asks for that account's
  password once (**Skip the password for** changes the 15 minutes; 0 always asks).
- If you signed in with a **panel account**, the terminal shows a `login:` prompt. Type a Linux
  account on that machine and its password, as you would over SSH. A panel account named like a
  Linux account is not that account.
- With [two-factor sign-in](#two-factor-sign-in) on, the terminal asks for a code after the
  password.
- `root` can't log in unless you tick **Allow logging in as root**: log in as yourself and use
  `sudo`. Accounts that can't log in at all, like `minecraft`, can't log in here either.

**Who can't.** User accounts (helpers) never get a terminal, whatever they're allowed to do on
their servers, and neither do visitors let in by **trusted networks**. The join pages' port
has no terminal.

Good to know:

- A terminal closes after 15 minutes with nothing typed (a minute's warning first; **Close
  after** changes it), after 12 hours, when you sign out, and when the terminal is turned off.
  Restarting or updating the panel closes open terminals too.
- Each admin can have 3 open, and a machine 10. **Settings → Terminal → Open now** lists them
  with an **End** button.
- Five wrong passwords in 10 minutes block that account and your address for 10 minutes.
- Every terminal that opens or closes, and every wrong password, is in the activity log
  (`[TERMINAL] alex opened a shell as alex from 192.168.1.20`). What you type is never recorded.
  The logins are also in the system's own log (`journalctl`, or `/var/log/auth.log`), as
  `session opened for user alex`.
- **On a cluster**, the master can open a terminal on a node only when that node's own admin
  ticks **Allow a terminal from the cluster master** in the node's settings. You log in with an
  account of the node; your password passes through the master, encrypted on both legs.
<picture><source media="(prefers-color-scheme: light)" srcset="images/light/terminal-settings.png"><img src="images/terminal-settings.png" alt="Settings, Terminal: on or off, Close after, Skip the password for, root, and the terminals open now"></picture>

- In an emergency, `sudo redstonepanel terminal off` turns it off from SSH.
- Not on Windows yet: the button doesn't appear on a Windows machine.

## 4. Create or import a server

Click **➕ New Server**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/new-server.png"><img src="images/new-server.png" alt="New Server dialog"></picture>

**Deploy a fresh server**

1. Choose **Java Edition** or **Bedrock Edition**. On an ARM64 machine such as a Raspberry Pi,
   Bedrock is greyed out: Mojang only makes the Bedrock server for x86-64.
2. For Java, choose the **Server Type** and **Minecraft Version**:
   - **Vanilla (Mojang)**: the official server.
   - **Paper (plugins)**: a faster server that runs Bukkit/Paper plugins. Put plugin `.jar`
     files in the server's `plugins` folder.
   - **Purpur (plugins)**: Paper with more settings to tune. It runs the same plugins as
     Paper, in the same `plugins` folder.
   - **Fabric (mods)**: runs Fabric mods. Put mod `.jar` files in the server's `mods`
     folder; players need the same mods.
   - **Quilt (mods)**: runs Quilt mods and most Fabric mods. Minecraft 1.14.4 and newer.
   - **NeoForge (mods)**: runs NeoForge mods. Most new modpacks use it. Minecraft 1.20.2 and
     newer.
   - **Forge (mods)**: runs Forge mods, including the many older ones. Minecraft 1.12.2 and
     newer.
   - **Newest** is the default. Pick an older version to match your players' clients or your
     plugins and mods.
   - The line under the lists says which Java that version needs and which installed Java
     will run it. If none is new enough, an admin is asked to install it when they click
     **Deploy Fresh Server**; other accounts are told which package an admin needs to install
     (`openjdk-21-jre-headless`, for example).
3. Optionally pick a **Base Template** (see [Templates](#14-templates)) to start from saved
   settings.
4. On a cluster master, choose **Where**: this panel or one of its nodes. The Java line and
   ports then come from that machine. See [Clusters](#18-clusters).
5. Optionally open **Advanced options** (see below).
6. Click **Deploy Fresh Server**.

**Advanced options**

Everything in this section is optional; a field left empty is decided as usual. All choices
are checked before anything is downloaded, so a taken name or port fails straight away.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/new-server-advanced.png"><img src="images/new-server-advanced.png" alt="New Server's Advanced options filled in for a Paper server"></picture>

| Group | What you can choose |
| --- | --- |
| **Server** | The name (it becomes `minecraft-NAME`) and the game port. |
| **Software** (Java) | **Build**: a specific Paper or Purpur build, or Fabric, Quilt, Forge or NeoForge version, instead of the newest stable one, for when a plugin or mod needs a known one. **Show snapshots and pre-releases** (Vanilla) lists the current test versions in **Minecraft Version**. **Java**: an installed Java to run on, never older than the version needs. |
| **Memory** (Java) | **Heap**: Java's memory. Refused if it would leave less than 1 GB for the system. |
| **Hard limits** | A hard memory limit (Automatic for Java: the heap plus room for Java) and a CPU limit in cores, the same as **Maintenance → Memory and limits**. |
| **Startup flags** (Java) | **Aikar's flags**, the usual tuning for Paper, and for admins extra flags: `-XX:` options, `-D` properties and `-Xss` only. |
| **World** | Seed, world type (Flat, Large biomes, Amplified; Bedrock: Flat) and the world folder name. |
| **Settings** | MOTD, game mode, difficulty, max players, online mode, players on the whitelist (Bedrock: allowlist) and, for Java, operators. |

A **Base Template** is applied first, and anything chosen here wins over it. A snapshot server
can't be "updated" back to an older release, because worlds can't go back. On a node, the node
needs RedstonePanel 1.17.2 or later. Startup flags can be changed later under
**Maintenance → Java → Startup flags** (a running server restarts); they stay through updates,
Java changes, restores and moves.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/startup-flags.png"><img src="images/startup-flags.png" alt="Maintenance, Java card with Startup flags"></picture>

The panel then:

- names the server (`minecraft-java`, then `minecraft-java-2`, and so on) and picks a free
  port (Java from 25565, Bedrock from 19132), unless you chose them in Advanced options;
- downloads the server: Mojang's `server.jar`, the newest stable Paper or Purpur build, or
  Fabric's server launcher for the chosen version (always saved as `server.jar`), or the latest
  Bedrock Dedicated Server. Vanilla, Paper and Purpur downloads are checked against their
  published checksums. For Quilt, Forge and NeoForge it downloads that project's installer
  (checked the same way) and runs it in the new server's folder as the `minecraft` user; the
  installer fetches Minecraft and the loader's libraries, which takes a few minutes. Forge
  picks its recommended build for the Minecraft version, NeoForge its newest stable one;
- sets the server's ports in its `server.properties`. A Bedrock server keeps the full file
  that comes with the Bedrock download, so every setting is there to change in
  **Configuration**, and gets UDP `server-udp-ports` (its gameplay port) on the same number as
  its TCP `server-port`, so each Bedrock server has its own;
- accepts the Minecraft EULA for you (`eula=true`), so by deploying a server you agree to it;
- creates a systemd service that runs as the `minecraft` user and restarts the server if it
  crashes;
- opens its ports in `ufw`, if `ufw` is installed;
- starts the server.

Watch the progress in **🖥️ Console**. A Java server is ready in about a minute; most of that
time is the first world being generated.

**From a modpack** (admins)

A modpack is a set of mods and settings that were made to work together. Click **Choose a
modpack…** under **From a modpack**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/modpack-search.png"><img src="images/modpack-search.png" alt="Choosing a modpack from Modrinth"></picture>

- **Modrinth**: type a name, pick a pack and then a version of it. Only packs for
  Fabric, Quilt, Forge and NeoForge are listed, and each version says which of those and which
  Minecraft version it uses.
- **Upload a pack**: a Modrinth `.mrpack` file, or a **server pack** `.zip`, which is how
  CurseForge packs are installed. On the pack's CurseForge page, open **Files**, pick the
  version and download its **Server Pack** (under *Additional files*), then upload that zip
  here. The panel has no CurseForge browser: you download the pack, so the authors' download
  rules are kept and no API key is needed.

Then click **Create server** (or **Upload & create server**). The panel:

1. reads the pack and works out the server type and Minecraft version it needs. For an
   `.mrpack` they are written in the pack. For a server pack the panel reads them from the
   pack's files; when it can't tell, choose them under **If the pack doesn't say what it needs**;
2. installs that server type itself, at the version the pack names, with the Java it needs;
3. downloads the pack's server-side mods (an `.mrpack` lists them with checksums, and each
   download is checked) and copies the pack's own `mods`, `config` and other folders in.
   Mods marked as not for servers are left out;
4. gives the server 4 GB of memory when the machine has room (change it under
   **Maintenance → Memory and limits**), and starts it.

The panel never runs anything from a pack. Start scripts, installers and server jars inside an
uploaded pack are not copied: the panel downloads the server software from its own project
instead. Players need the same pack in their launcher to join. A big pack can take ten
minutes or more to install; watch **🖥️ Console**.

On a Raspberry Pi or another small machine, pick light packs: many modpacks want 6 GB of
memory or more. On a cluster, a modpack server can be created on a node that runs
RedstonePanel 1.20 or later.

**Import a server you already have**

Under **Import Existing**, choose a `.zip`, `.tar.gz`/`.tgz` or `.tar` of a server folder and
click **Upload & Import**. A backup wrapped in a single folder is fine; its contents are used.
The panel gives it a name, a free port and a service, like a fresh deploy.

**Bring a server back from backup storage** (admins)

If a server's backups were copied to an SSH server or S3 storage (see
[Off-site copies](#off-site-copies-ssh-or-s3-storage)), **From backup storage → Choose a
backup…** lists every backup there, from every panel that copies to it. Pick one and click
**Import from backup storage**: the copy is downloaded and checked, the server gets its old name
if it's free here, its server software is downloaded again, and it starts. Add the storage under
[Backup storage](#backup-storage) first.

**A server you set up yourself, outside the panel** (admins)

If the machine already runs a Minecraft server that RedstonePanel didn't make, started by your
own systemd service, a script or a `screen` session, the dialog lists it under **Found on this
computer** with its folder, port, version and what started it. Looking changes nothing.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/found-servers.png"><img src="images/found-servers.png" alt="Found on this computer: two servers set up outside the panel, one already handed over with an Undo button, and a leftover service it can't manage"></picture>

Click **Manage with RedstonePanel** to hand one over:

- The service that ran it is stopped and turned off. It is not deleted.
- The panel runs the server from the **same folder** under a service of its own, with the memory
  it had. No file is copied or moved; the folder is given to the `minecraft` account, and a jar
  with another name is renamed `server.jar`.
- Players are disconnected for the moment it takes to restart.
- If the server doesn't start under the panel, everything is put back by itself.

A server started from a terminal or `screen` has no service the panel could stop safely: stop it
yourself (type `stop` in its console), and it stays listed, as stopped, for an hour so you can
hand it over.

**Undo**, next to a server you handed over, puts it back: the panel's service is removed, the
folder goes back to its owner, the jar gets its name back and the old service is turned on and
started again. The world is never touched.

The panel says why when it can't take a server over: a folder inside a home folder the
`minecraft` account can't get into, a path with a space, a port one of the panel's servers
already uses, or a Java server that isn't started with `-jar`.

Below them, dashed, the list names what the panel saw but can't manage, with the reason: a server
running from a folder that no longer has its `server.properties` (its settings and world were
moved or deleted), one whose folder the panel couldn't read, or a service named for Minecraft
that is stopped, whose folder is gone, or that runs something other than a game server (a
proxy, for example). These often come from another tool that was uninstalled. When there is
nothing at all, the section says so.

**Removed servers** are listed at the bottom of the same dialog. See
[Restore a removed server](#15-restore-a-removed-server).

## 5. Overview

The **Overview** tab (shown in [The dashboard](#3-the-dashboard)) shows quick stats:

- status;
- engine;
- Minecraft version;
- the port players connect to;
- the Java heap limit.

For Java servers it also shows which Java version the server needs and which one is installed.

### Last crash

When a server crashes, or stops without anyone asking it to (a start that fails, say), a
**Last crash** card appears under the quick stats. It says what went wrong in plain words and
what to do about it.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/overview-crash.png"><img src="images/overview-crash.png" alt="The Last crash card of a Fabric server that is missing Fabric API"></picture>

- **The cause, named**, when it's one the panel knows: a missing dependency ("Ledger requires
  Fabric API and Fabric Language Kotlin, which aren't installed"), a mod or plugin made for
  another Minecraft version, the wrong Java (`UnsupportedClassVersionError`), the port already
  in use, out of memory (including being stopped for going over its
  [hard memory limit](#memory-and-limits)), an EULA that hasn't been accepted, and a damaged
  `level.dat` or world chunk.
- **The likely mod or plugin**: names in the crash report ("Suspected Mods"), in the log and in
  the missing-dependency lines are matched against what's installed. Admins get
  **Turn off and restart**, which renames the jar to `.disabled` (as the Mods tab does) and
  starts the server again.
- **Undo the last mod update**, when the mods or plugins were updated in the last three days.
  It puts back the files the update replaced, then restarts the server.
- **The log**: the newest crash report if one was just written, otherwise the end of
  `logs/latest.log` (Bedrock: `server.log`) or of what the server printed before it had a log.
  The error lines are highlighted; open it with the link under the card.

Nothing is changed until you click. **Dismiss** hides the card; the next crash brings it back.
The [crash notification](#notifications) gets the same one-line cause, and the dashboard's
**Needs attention** lists the crash for a week with a link to the card.

### Security *(1.33)*

Every server's Overview has a **Security** card. It looks at the server's settings for ways the
wrong people could get in or take over, and says how serious each one is for *this* server:

- **Who can reach it** is shown at the top. A server counts as reachable from the internet when
  this machine has a public address (a VPS), when **Check from here** on
  [Port forwarding](#port-forwarding) reached its game port (for 30 days after), or when
  Cloudflare has a name for it. A server with a [join page](#join-pages) gives its address out.
  Otherwise it looks home-network only.
- **The whitelist (Bedrock: allowlist) is on but empty** *(1.34.3)*: nobody can join, and the failure
  looks like a closed port (on Bedrock, the spyglass icon). It's a warning, also under **Needs
  attention**, with **Add the ops and recent players** and a link to **Whitelist & Access** to type a
  name. With Whitelist by Discord on, it's only a note: the list fills as people link their names.
- **The whitelist (Bedrock: allowlist) is off**: anyone who can reach the server can join. An
  error on a server reachable from the internet, a warning when a join page gives its address
  out, and only a note at home. **Turn the whitelist on** first adds the ops and everyone who
  played in the last 7 days, so nobody you know is locked out. When
  [Whitelist by Discord](#whitelist-by-discord-128) has a rule for the server but the list itself
  was turned off afterwards, that's always an error: Discord fills the list, but the server
  doesn't use it. With both
  on, the card says **Gated by Discord**.
- **online-mode is off**: accounts aren't checked, so anyone can join with an op's name. Behind a
  Velocity or BungeeCord proxy (Paper's or Spigot's settings say so) it's only a note, because
  the proxy checks accounts. Turning it on gives Java players new IDs, so the card sends you to
  Properties rather than doing it for you.
- **The RCON password is weak** (under 12 characters, or a common one): **New password** sets a
  long random one and restarts a running server so the panel uses it too. **RCON's port open in
  the firewall** (or no firewall on a machine with a public address): **Close it** removes the
  rule. The panel only uses RCON on the same machine.
- **The management server** (Java 1.21.9 and newer) listening beyond `localhost`, worse without
  TLS.
- **Log4Shell**: Minecraft Java 1.7 to 1.18.0 without Mojang's fix (a startup flag or config
  file), which lets a chat message run code on the machine.
- Notes: who has **op**, and an **update** that's available.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/security-card.png"><img src="images/security-card.png" alt="The Security card on a server's Overview"></picture>

Admins can **Accept risk** on a finding, with a note for the other admins ("LAN parties only").
It turns grey, says who accepted it and when, and leaves **Needs attention**. If the setting or
who can reach the server changes, it shows again. **Take back** undoes it.

Warnings and errors nobody accepted are listed under the dashboard's **Needs attention** with a
link to the server, and a new error sends the **Security risk found**
[notification](#notifications). On a cluster, each node checks its own servers; Whitelist by
Discord and Cloudflare names are known on the master, so a node's servers are judged by the
node's own address and firewall.

### Performance

Under the quick stats, **Performance** answers "is the game lagging, since when, and why?". It
refreshes every 10 seconds while the tab is open, and says when it was last updated, so a stale
view is obvious.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/performance.png"><img src="images/performance.png" alt="The Performance card of a Java server"></picture>

- **Tick health (TPS)**: Minecraft aims for 20 ticks a second. 19 or more is **Smooth**, 15 to
  19 is **Some lag**, under 15 is **Lagging**. Paper servers report the 1, 5 and 15 minute
  averages and milliseconds per tick (`tps`, `mspt`); Vanilla and Fabric 1.20.3 and newer report
  milliseconds per tick (`tick query`). The panel only asks; it never changes the tick rate.
  It needs RCON (turn it on in **Live Chat**). Older Java versions and Bedrock have no such
  command, so the card says *Not available* rather than guessing.
- **Memory**: what the whole server process uses, next to its heap (**Max heap**) and hard
  limit, if it has one. Java uses some memory outside the heap, so the process is normally a
  little bigger than the heap.
- **Players** and the number of connections to the game port; **World** size and how many
  plugins or mods are installed.
- **Held back by its limits**: shown when the server's [CPU limit](#memory-and-limits) slowed it
  down in the last minute, when it's at its hard memory limit, or when systemd stopped it for
  going over.
- **History**: CPU, memory, players and TPS for the last 24 hours or 7 days, written every
  minute whether anyone is watching. A gap means the server (or the panel) wasn't running.
- **Suggestions**, each shown only when what it's about was measured, with a link to where it's
  changed. Nothing is applied for you, because each change trades how the world plays for speed:
  - TPS under 18 for 10 minutes: lower `simulation-distance`, then `view-distance`; profile
    with **spark**. On Vanilla, Paper or Fabric run the same world much faster.
  - A Fabric server without **Lithium** (and **FerriteCore** when memory is tight); a Paper
    server with WorldEdit but not **FastAsyncWorldEdit**.
  - A server that uses all of its memory and keeps restarting, or that hit its hard limit;
    all Java servers together promised more memory than the machine has; swap in use.
  - A world over 4 GB with no world border: set one and pre-generate it with **Chunky**.
  - No backup schedule, a `logs` folder over 1 GB, or worlds on a spinning hard disk.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/overview-bedrock.png"><img src="images/overview-bedrock.png" alt="Bedrock server overview"></picture>

Players connect to `<server address>:<port>`. On Bedrock, use the port shown here; the
default 19132 belongs to the first Bedrock server.

## 6. Live Chat

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/live-chat.png"><img src="images/live-chat.png" alt="Live Chat"></picture>

The chat players see in game. Type in the box and click **Send**:

- plain text is broadcast to everyone as `[Server] …`;
- text starting with `/` runs as a server command, for example `/time set day`,
  `/whitelist add Steve` or `/list`. The reply shows under the chat.

**Clear** empties the panel's view; it doesn't touch the server.

**Bedrock** doesn't write player chat to its log, so the panel adds a small chat relay pack to the
world: on a Bedrock server Live Chat shows a note with **Set up chat**, then **Restart now**. The pack uses Bedrock's beta scripting
API, so the panel also turns on the world's **Beta APIs** experiment (while the server is stopped,
during that restart) and keeps the pack matched to the Bedrock version after each update. Beta
APIs only add scripting features; they don't change gameplay. *(1.33.3)*

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/live-chat-bedrock.png"><img src="images/live-chat-bedrock.png" alt="Live Chat on a Bedrock server: the note with Set up chat"></picture>

### Quick commands

You don't have to remember how a command is written. There are three ways to run one:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/quick-commands.png"><img src="images/quick-commands.png" alt="Live Chat suggesting players for a command"></picture>

- **Type it, with suggestions, as in the game.** Type `/` and a list opens above the box with
  the commands that match and what each does. After the command, a line shows what it takes,
  for example `/tp <player> <player or x y z>`, with the part you are on highlighted, and the
  list changes to what fits there: the players online now (🟢), players seen before, `@a`
  for everyone, or the fixed choices such as `survival`, `creative`, `clear`, `rain`.
  **Tab** or a click fills in a suggestion, the arrow keys move through the list, **Esc** closes
  it, and **Enter** sends as before. In a plain message, type the first two letters of an online
  player's name and press **Tab** to finish it.
- **Pick it from Commands.** The **Commands…** list above the box groups the everyday
  commands under Players, World, Messages and Server. Pick one and a form asks only for what
  that command needs: a player from a list, a choice, three numbers for a place, a reason.
  The exact command is shown before you press **Run**. **Edit** puts it in the message box
  instead, to change by hand. Commands that are hard to take back (stop the server, kill,
  empty an inventory) ask first.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/quick-commands-form.png"><img src="images/quick-commands-form.png" alt="The Commands form for teleporting a player"></picture>

- **One click.** The buttons next to Commands run a command that needs nothing filled in:
  **List players**, **Save world**, **Day**, **Night** and **Clear weather**.

Things to know:

- The list holds about 35 everyday commands for each edition; Java and Bedrock servers each
  get their own (a Java server has `/whitelist` and `/ban`, a Bedrock server `/allowlist`).
  Anything else can still be typed in full.
- A running Vanilla, Fabric, Quilt, Forge or NeoForge server also tells the panel which
  commands and game rules it has, so commands added by mods are suggested too, and game rules
  are offered as that Minecraft version names them (they were renamed in 1.21.11). Paper and
  Purpur don't answer that question, so plugin commands aren't suggested.
- A Bedrock gamertag with a space is put in quotes for you: `/kick "Sam Carter"`.
- Bedrock servers don't send a reply back to the panel, so **List players** and **Save
  world** are offered on Java servers only. Who is online on a Bedrock server comes from its
  log and can be up to 30 seconds behind.
- Suggestions and the form are for anyone with **Console & chat** on the server, the same
  permission as the chat itself.

Java servers are reached over **RCON**. The first time you open this tab on a server without
RCON, the panel turns it on with a random password and restarts the server once; send your
message again when it's back. The RCON port is shown top right. Bedrock servers have no RCON;
the panel types into the server's own console instead.

## 7. Configuration, player roles and the whitelist

**Visual Editor**: every setting in `server.properties`, as a form.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/configuration.png"><img src="images/configuration.png" alt="Configuration, visual editor"></picture>

Type in the filter box to find a setting quickly, for example `difficulty`, `pvp`, `rcon` or
`port`.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/configuration-filter.png"><img src="images/configuration-filter.png" alt="Filtering properties"></picture>

Click **Save Changes**, then **Restart** the server so it reads the new settings.

**Raw Text** is the same file as plain text, for pasting a whole configuration or editing
settings the form doesn't know.

**A Bedrock server that shows only its ports?** Bedrock servers created before 1.16.4 got a
`server.properties` with only `server-port`, `server-portv6` and `query.port`. They run on
Bedrock's built-in defaults, but the form has nothing else to show. Updating the server's
Bedrock version doesn't replace that file. Either add the settings you want as lines in **Raw
Text** (for example `difficulty=normal`), or stop the server, copy `server.properties` from a
fresh Bedrock download into its folder with **Files**, set `server-port` and `server-portv6`
back to the values it had, and start it again.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/configuration-raw.png"><img src="images/configuration-raw.png" alt="Raw server.properties"></picture>

**Player Roles** lists players seen in the server's logs plus everyone already in the
permissions file, with a role for each:

- **Java:** *Operator* (in `ops.json`) or *Member*;
- **Bedrock:** *Operator*, *Member* or *Visitor* (in `permissions.json`).

Changing a role takes effect at the next restart.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/player-roles.png"><img src="images/player-roles.png" alt="Player roles"></picture>

**Whitelist & Access** shows who is on, who may join and who has tried:

- **Online now**: the players on the server, each with **Kick** and, on Java, **Ban**. Java
  servers with RCON answer straight away; otherwise the list comes from the server's log and
  can be up to 30 seconds behind.
- **Whitelist** (Java `whitelist.json`, Bedrock `allowlist.json`): whether it's on
  (`white-list` or `allow-list` in `server.properties`; turn it on in the Visual Editor), each
  player on it with their last join, **Allow** to add a player and **Remove**. While the server
  runs, changes go through its console (RCON for Java, screen for Bedrock) and apply at once;
  otherwise the panel edits the file and the server reads it when it starts. A Java player
  needs a UUID, which the panel takes from its access log, `usercache.json`, the offline-mode
  formula or Mojang, in that order.
- **Banned** (Java, `banned-players.json`): each banned player with the reason, when, and who
  banned them, and **Unban**. Type a name and an optional reason to ban someone who isn't
  online. Bedrock has no ban list: keep someone out with the allowlist, or remove them now
  with **Kick**.
- **Turned away in the last 7 days**: players the server refused who still aren't allowed,
  how often, and why. **Allow** puts one on the whitelist, and **Unban** lifts a ban.
- **Access log**: who joined, left or was turned away (not on the whitelist, banned, wrong game
  version, server full). Filter by player name or ID, event and period (24 hours to 90 days).
  Each row has **Kick** while that player is online and, on Java, **Ban**.

**Kick** removes a player, with an optional reason they see; they can join again straight away.
**Ban** also removes them if they're online, and keeps them out until you **Unban** them. A kick
needs the server running. On a running Java server, kicking, banning and unbanning go through
RCON: open **Live Chat** once to set it up. A stopped Java server's ban list is edited directly,
and the server reads it when it starts. Bans are by name and UUID, never by address. Users and admins may kick and ban,
as with the console, and each one goes in the activity log with who did it.

The access log comes from the server's own console and log files, which the panel reads every
30 seconds, so it covers players who joined before the panel was installed too, as far back as
the logs go. Only names and IDs are kept, never addresses, in
`/var/lib/redstonepanel/players/`, for 90 days. Purging a server deletes its log. Bedrock
doesn't log refused joins, so on Bedrock the log shows joins and leaves only.

The dashboard's **Needs attention** lists players turned away in the last 24 hours who still
aren't allowed, and **Notifications** can send a message when a player joins or is turned away.

**Permissions (Raw)** edits `ops.json` (Java) or `permissions.json` (Bedrock) directly.

## 8. Maintenance: templates, export, update, uninstall

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/maintenance.png"><img src="images/maintenance.png" alt="Maintenance tab"></picture>

### Start at boot

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/start-at-boot.png"><img src="images/start-at-boot.png" alt="The Start at boot switch on the Maintenance tab"></picture>

At the top of the tab. Ticked (the default), the server starts by itself whenever the machine
starts. Untick it for a server you only play now and then: after a reboot it stays stopped until
someone clicks **Start**. Nothing else changes: **Start**, **Stop**, **Restart**, scheduled
restarts and restarts after a crash work as before, and unticking it doesn't stop a server
that's running.

- On Linux it enables or disables the server's systemd service; on Windows it sets the service
  to start **Automatic** or **Manual**.
- The choice is kept when you restore the server, reinstall the panel or move the server to
  another cluster member.
- Helpers need the **Settings** permission for that server to change it.
- From a prompt: `sudo redstonepanel boot minecraft-NAME off` (or `on`).
- With [Sleep mode](#sleep-mode) on, the machine never starts the server by itself; this switch
  then says what happens after a reboot: ticked, the server goes to sleep (and starts when a
  player joins); unticked, it stays stopped.

### Sleep mode

*(1.26)* Under **Start at boot**. A server nobody is playing on stops by itself, and starts
again when someone tries to join. It saves memory and CPU on a machine that holds several
servers, without anyone having to open the panel to start one.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/sleep-mode.png"><img src="images/sleep-mode.png" alt="The Sleep Mode card on the Maintenance tab"></picture>

Tick **Sleep when nobody is playing** and choose how long the server may sit empty (15 minutes
unless you change it, from 1 minute to a day). After that time with nobody on, the panel stops
the server and listens on its game port itself. The server is then **asleep**: a blue moon ☾
next to it in the server list, the Dashboard and the Cluster page.

- **Java:** Minecraft's server list shows the server's message of the day with **Sleeping: join
  to start it**, its icon and 0 players. Joining starts it, and the player sees "The server was
  asleep and is starting up for you. Join again in about 30 seconds" (about a minute for a
  modded server). Players the whitelist or ban list would turn away are told so, and don't wake
  it.
- **Bedrock over RakNet** (`transport=raknet`): the server list shows it as sleeping; the first
  try to join starts it, and the player joins again once it runs.
- **Bedrock over NetherNet** (the default since Bedrock 1.26.50): there is no server list answer
  to give, so the server shows as offline in the **Servers** tab (looking at it doesn't start
  it). Pressing **Join** starts it; the player joins again once it runs.

What else to know:

- **Stop means stopped.** Pressing **Stop** on a running or sleeping server stops it for good:
  it doesn't wake when someone joins until you **Start** it, or press **☾ Sleep now**, which
  puts it to sleep straight away.
- **At boot** the machine never starts a server with sleep mode on. After a reboot it goes to
  sleep if [Start at boot](#start-at-boot) is ticked, and stays stopped if not.
- A server never goes to sleep during a backup, a move or a type change. The panel counts
  players with the same server list ping Minecraft uses (Java and RakNet Bedrock) or from the
  player log (NetherNet Bedrock); if the server doesn't answer, it isn't counted as empty.
- The panel itself must run for a server to wake: while the panel is stopped or updating, a
  sleeping server stays asleep. The **Port check** knows the panel holds the port for the
  sleeping server and doesn't report it.
- Notifications: a server going to sleep sends **Server stopped** (if you turned that on) with
  "went to sleep"; waking sends **Server started**.
- In a cluster each node puts its own servers to sleep and wakes them; the master shows them
  asleep. A move keeps the setting. Not available for a Bedrock server that Phantom forwards to
  (not tested yet), and not tested behind Velocity or BungeeCord.
- Helpers need the **Settings** permission to change it and **Power** for **Sleep now**. From a
  prompt: `sudo redstonepanel sleep minecraft-NAME on 30` (or `off`).

### Templates, export, update and uninstall

- **Save as Template**: saves this server's properties and permissions as a reusable
  template.
- **Apply Template**: overwrites this server's settings with a template, keeping its ports.
  Restart afterwards.
- **Export Server → Download .zip**: the whole server folder as a zip, to move it to another
  machine. Import it there with **➕ New Server → Import**.
- **Update Server → Check & Update**: for Java, choose **Newest** or a Minecraft version (the
  server keeps its type: a Paper server gets the newest Paper build of that version). Older
  versions than the server's own aren't offered, because a world can't go back. The new jar is
  downloaded before the server is stopped, so a failed download changes nothing. Then it stops
  the server, installs the download and starts it again. Your world, settings, ports,
  operators and allowlist are kept. With **Back up first** ticked (it is, unless you untick
  it), a Java server gets a "Before update" backup while it is stopped, and **Roll back the
  last update** appears under the button afterwards: see
  [Rolling back an update](#rolling-back-an-update). Bedrock servers always update to the newest release,
  the same safe way as [automatic updates](#update-alerts-and-automatic-bedrock-updates): a
  "Before update" backup first, and the old version put back if the new one doesn't start.
  A Forge or NeoForge server runs its installer again for the new version, in a separate
  folder, and only swaps the result in when it worked. A server made from a modpack is updated
  with its pack instead: see [Modpack](#modpack) below.
  On Fabric, Quilt, Paper and Purpur servers, moving to a newer Minecraft version first lists the mods or
  plugins that have no build for it yet on Modrinth or Hangar (and any it couldn't check),
  so you can wait rather than update into a server that won't start. If the new version
  needs a Java that isn't installed, you're asked to install it first.
- **Server type** (Java servers): change Vanilla, Paper, Purpur, Fabric, Quilt, NeoForge or
  Forge to another type and keep the world. See [Changing a server's type](#changing-a-servers-type) below.
- **Java** (admins, Java servers): which Java the server runs on and which it needs. Choose
  another installed Java that's new enough and click **Use**; a running server restarts.
- **Memory and limits**: see below.
- **Modpack** (servers made from a modpack): see below.

### Modpack

A server made from a modpack has a **Modpack** card on **Maintenance** with the pack's name,
version, server type and Minecraft version.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/modpack-card.png"><img src="images/modpack-card.png" alt="Modpack card on the Maintenance tab"></picture>

- **Check for a newer version** (Modrinth packs) asks Modrinth for a newer version of the pack
  for this server's type and Minecraft version or newer. Pick one and click **Update the
  pack**.
- **Upload a newer version** takes a newer `.mrpack` or server pack `.zip`.

An update downloads and checks everything first, so a failed download changes nothing. Then
the server is backed up (**Before mod changes** on the **Backups** tab; untick **Back up the server first** to
skip it), stopped, moved to the pack's new server type version if that changed, and started
again. The mods the old pack version installed and the new one doesn't have are removed. The
world, `server.properties`, the whitelist, operators and bans, and any mods you added yourself
are kept. Config files the pack ships are replaced with the pack's new ones.

The panel doesn't show **Update available** for the server software of a modpack server,
because the pack decides which version it runs on. Which pack a server came from is kept in
`.redstonepanel-modpack.json` in its folder.

### Changing a server's type

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/server-type.png"><img src="images/server-type.png" alt="Server type on the Maintenance tab"></picture>

A server that started on Vanilla can become Paper or Purpur (for plugins) or Fabric, Quilt,
NeoForge or Forge (for mods), and any type can become any other, without making a new server. The world, port, settings, operators,
whitelist, bans, backups and restart schedules stay as they are. Only admins can do it, and
only for Java servers: Bedrock has one type. A server made from a modpack keeps the type its
pack needs.

1. On **Maintenance → Server type**, click **Change to Paper…** (or another type).
2. Read the preview. Nothing has changed yet.
3. Click **Change to Paper**. The card shows each step; you can leave the page.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/change-type-preview.png"><img src="images/change-type-preview.png" alt="Preview of a type change"></picture>

**What the preview tells you**

- **Server software**: the build that will be downloaded and the Java it runs on. You can
  choose a newer Minecraft version at the same time, never an older one. If the new type has
  no build for your version yet (Paper is often a few days behind a new release), it lists
  the versions it has.
- **World**: before Minecraft 26.1, Paper kept the Nether and the End in their own folders
  (`world_nether`, `world_the_end`) and Vanilla and Fabric keep them inside `world`. Paper
  moves them out by itself; when a server leaves Paper, the panel moves them back in. From
  26.1 every type uses the same folders, but Paper keeps the world's game rules, weather and
  world generation settings with each dimension; when a server leaves Paper, the panel moves
  those files back to where Vanilla and Fabric look for them. The preview lists every move.
- **Mods and plugins**: a mod can't run as a plugin, or the other way round. The folder the
  new type can't load is renamed (`mods` to `mods.off`, `plugins` to `plugins.off`) and comes
  back if you return to that type. The same happens between mod loaders that can't load each
  other's mods (Fabric and NeoForge, for example). Two pairs keep everything in place: Purpur
  runs Paper's plugins and keeps the world the way Paper does, and Quilt runs Fabric's mods.
  Where the same Modrinth project also has a build for the
  new type (LuckPerms, Chunky, Geyser and many others), it's ticked for install. Their
  settings and saved data aren't carried over.
- **Safety**: how much room the backup needs.

**Mods that add things to the world.** If a Fabric, Quilt, NeoForge or Forge server has mods that add blocks, items,
mobs, dimensions or world generation, those things disappear from the world when a type
without them opens it. The preview names each such mod, and you have to type the server's
name to go ahead. Mods that only run on the server (Lithium, FerriteCore, spark) are safe to
drop.

**What happens when you confirm**

1. The new server software is downloaded first. If that fails, nothing has changed.
2. The server stops and a **Before type change** backup is taken, always.
3. The software is swapped (the old `server.jar` is kept as `server.jar.previous`), the world
   and add-on folders move, and the chosen mods or plugins are installed. Quilt, NeoForge and
   Forge are more than one file, so nothing of theirs is kept: putting one of them back runs
   its installer again for the same build, which needs the internet.
4. The server starts, and the panel waits up to 5 minutes for it to say it's ready. A server
   that was stopped before is stopped again afterwards.
5. If it doesn't start, the old type, its add-ons and the world from the backup are put back
   by themselves, the old server is started, and the card shows why (the log lines, and what
   the panel recognises from [crash explanations](#last-crash)).

**Undo type change** stays on the card until the next change or update. It puts the old
type and the world *from before the change* back. What was built since then is saved as a
"Before restore" backup, but isn't in the world any more, because the old type may not be
able to open it. Undo isn't offered once its backup has been deleted.

Each change is in the activity log with who did it, and the **Server type changed**
notification can be sent to your webhook.

### Rolling back an update

Updating a Java server with **Back up first** ticked keeps the old `server.jar` and a "Before
update" backup (the newest three are kept). Until the next update or type change, **Roll back
the last update** under **Update Server** puts both back: the old version, and the world as
it was before the update. A world that a newer Minecraft version has opened can't be opened
by an older one, so what was built since the update is saved as a "Before restore" backup
and isn't in the world afterwards.

There is still no way to take a world to an older Minecraft version than it has been played
on; rolling back works only because the backup is from before the update.

### Memory and limits

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/memory-and-limits.png"><img src="images/memory-and-limits.png" alt="Memory and limits on the Maintenance tab"></picture>

Everyone can see these; only admins can change them.

- **Memory (Java heap)**: how much memory the server starts with (**To start**, `-Xms`) and may
  use at most (**At most**, `-Xmx`). Write sizes like `2G` or `1536M`. A new server gets 1 to 2 GB
  (512 MB to 1 GB on a machine with 3 GB or less). The panel refuses a size that, with the other
  *running* Java servers, would leave under 1 GB for the system (768 MB on a machine with 3 GB or
  less). A running server uses the new size after a restart: tick **Restart now if the memory
  changes**, or restart it later. The server keeps its Java, and updates, moves and restores keep
  the setting.
- **Hard memory limit** (systemd `MemoryMax=`): if the whole server process goes over it, systemd
  stops the server (and, as after any crash, starts it again 20 seconds later). It stops one
  runaway server from starving the others. **Automatic** is the heap plus half again (at least
  512 MB more), for what Java uses outside the heap; a custom size must be at least 256 MB more
  than the heap. Bedrock servers take a custom size.
- **CPU limit** (systemd `CPUQuota=`): the most CPU the server may use, in cores; `0` is no
  limit. Minecraft's main loop runs on one core, so a limit under 1 makes it lag.

Limits apply at once, without a restart, and are kept in a drop-in file
(`/etc/systemd/system/minecraft-NAME.service.d/redstonepanel-limits.conf`), so rewriting the
server's unit keeps them. Uninstalling a server removes the drop-in; restoring it puts it back.
Limits belong to the machine, so a server moved to another cluster member doesn't take them along.

### Update alerts and automatic Bedrock updates

Every 6 hours the panel looks for a newer Bedrock Dedicated Server, Minecraft release, Paper
or Purpur build, Fabric or Quilt loader, or Forge or NeoForge build for each server (never snapshots or pre-releases). When there is one,
the server shows **⬆** and the new version in the sidebar, on the dashboard, on its
**Overview** and under **Maintenance → Update Server**. **Check now** looks right away. With
[notifications](#notifications) on, you get one **Update available** message per new version.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/update-alert.png"><img src="images/update-alert.png" alt="Update available on a Paper server"></picture>

Bedrock players' apps update themselves, and then can't join a server on the older version.
So a Bedrock server can update itself: tick **Update automatically** under **Maintenance →
Update Server** (it's off until you do).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/bedrock-auto-update.png"><img src="images/bedrock-auto-update.png" alt="Update automatically on a Bedrock server"></picture>

When a new release is out:

1. The new version is downloaded from minecraft.net and checked. If that fails, nothing else
   happens and the server keeps running.
2. Players see "Server updates to the new Minecraft version in 5 minutes" in chat, then again
   1 minute and 10 seconds before.
3. The server stops and is backed up (**Before update** on the **Backups** tab; the newest
   three are kept).
4. The new files go in. The server's `server.properties`, `permissions.json` and
   `allowlist.json` stay as they are, and so do its worlds and add-ons.
5. The server starts. When it says "Server started.", the update is done (**Bedrock server
   updated** notification).

If the new version doesn't finish starting within 3 minutes, the old files and the world from
the "Before update" backup go back, the server starts on the old version, and the failure
shows under **Needs attention** and as a **Server update failed** notification. A stopped
server is updated but stays stopped.

Java servers are never updated automatically, because a new version can break mods and
plugins: you get the alert and update with **Check & Update** when you're ready. Bedrock
can't run on ARM64 machines such as a Raspberry Pi, so there is nothing to update there.

On a cluster, each member checks its own servers (also while its panel is stopped), and the
master shows the nodes' alerts. From the command line, `sudo redstonepanel check-updates` does
the same check and updates.

### Java versions

Each Minecraft version needs a particular Java: 26.1 and newer need Java 25, 1.20.5 to
1.21.11 Java 21, 1.18 to 1.20.4 Java 17, and older versions Java 8. Each server's systemd unit
names its own Java (`/usr/lib/jvm/java-21-openjdk-amd64/bin/java`), so servers needing
different versions run side by side, and the system's default `java` doesn't matter.

The panel offers the Java versions your system's package sources have. Ubuntu packages 8, 11,
17, 21 and 25 (newer releases also newer ones); Debian 13 and Raspberry Pi OS only 21 and 25.
When a Minecraft version needs a Java the system doesn't package, the line under **Minecraft
Version** says so and the panel offers the closest newer one instead: Java 17 for 1.17's
Java 16 on Ubuntu, or Java 21 for an old version's Java 8 on Debian, which some old versions
and modpacks don't start on. If the system has nothing new enough, it says so and installs
nothing.

- **Installing.** When you create, update or restore a Java server and the Java it needs isn't
  installed, the panel asks to install it (`openjdk-21-jre-headless`, for example) with apt,
  shows the progress in **🖥️ Console**, and then carries on. Servers that were waiting for
  that Java, such as an imported one that couldn't start, are moved onto it and started.
  You can also install one ahead of time from the dashboard: **Supporting services → Java →
  Install**. Only admins can install or remove Java.
- **Removing.** A Java that no server uses shows **Remove** on the dashboard, and the
  dashboard's **Needs attention** mentions it. The panel removes only the
  `openjdk-N-jre-headless` package, and refuses if apt would take anything else with it
  (a JDK you installed, for example); remove those yourself. Anything else on the machine that
  uses that Java stops working, so check before removing. A removed server that's restored
  later installs its Java again.
- **When the exact Java isn't installed**, a server runs on the closest newer one, which
  usually works. **Maintenance → Java** offers to install the exact one and switch to it.

Uninstalling and purging need an **admin**; other accounts, and visitors on a trusted local
network, don't see these two sections.

- **Uninstall (Keep World)**: removes the server's systemd service, so it leaves the panel.
  Its files stay in `/opt/minecraft-…` and its backups stay too, so it can be
  [restored](#15-restore-a-removed-server).
- **Danger Zone → Purge Data**: removes the service and deletes the server's folder,
  world included. This can't be undone. Backups in `/var/backups/redstonepanel` are kept.

Both also remove the server's backup and restart timers, close its game ports in `ufw`, and
clear it from systemd's list of failed units. Failed units left behind by servers removed
with older versions are cleared the next time the dashboard loads.

### Removing RedstonePanel

Don't just uninstall the package (`apt remove`) or the Windows app. Game servers that are
running or start on their own would stay on the machine with nothing to manage them: on Linux
they keep starting at boot and holding their ports, with no backups, restarts or updates.

Use **Panel Settings → Remove RedstonePanel** (also linked from every server's **Maintenance**
tab), or `sudo redstonepanel uninstall` in a terminal. Both go through the same steps:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/remove-panel.png"><img src="images/remove-panel.png" alt="Panel Settings, Remove RedstonePanel: back up, then choose for each server"></picture>

1. **Back up every server** (one button; backups stay in `/var/backups/redstonepanel` after the
   panel is gone).
2. **Choose what happens to each server**, or one choice for all of them:
   - **Stop it, keep its files** (recommended): its service is stopped, turned off and removed;
     the world stays in its folder. Install the panel again and bring it back from **New server
     → Removed servers**.
   - **Keep it running without the panel** (Linux only): it stays an ordinary service. Stop it
     later with `sudo systemctl disable --now minecraft-NAME`.
   - **Delete it completely**: needs a backup from the last 24 hours and typing **DELETE**. Its
     backups stay unless you tick **Delete their backups too**.
3. **Remove the panel**: **Uninstall now** (Linux), or `sudo apt remove redstonepanel`
   (`purge` also deletes the panel's accounts and settings). On Windows: **Settings → Apps →
   RedstonePanel → Uninstall**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/remove-panel-steps.png"><img src="images/remove-panel-steps.png" alt="Typing DELETE, carrying out the choices and Uninstall now"></picture>

If someone runs `apt remove` without these steps, the panel still never stops a game server or
deletes a world: it turns off its own timers and services and prints every server left running
or starting at boot, with the command to stop it. Installing the panel again turns the left
servers' backup and restart schedules back on.

## 9. Backups

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/backups.png"><img src="images/backups.png" alt="Backups tab, Java server"></picture>

**Set up automatic backups**

1. Tick **Automatic backups**.
2. Choose how often: every hour, every 6 or 12 hours, every day, or every Sunday.
3. Choose the time and how many scheduled backups to **Keep**. Optionally, **Also delete them
   after** a number of days ("keep 7, and none older than 14 days"); the newest backup always
   stays, so a server that has been stopped for a month still has one.
4. Click **Save schedule**. **Next backup** shows when the next one will run.

The time is the **server's clock**, and the form shows its time zone (UTC on most servers). A
"04:00" backup on a UTC server runs at 04:00 UTC, whatever time your browser shows.

**How it works**

- Each schedule is a systemd timer (`redstonepanel-backup@<server>.timer`), so backups happen
  even while the panel itself is stopped. If the machine was off at backup time, the backup
  runs when it boots.
- Running servers are copied consistently:
  - **Java:** the panel pauses saving over RCON while the files are copied. A Java server
    without RCON is copied while it runs, and the panel warns you; open its **Live Chat** tab
    once to set RCON up.
  - **Bedrock:** the server's own `save hold` / `save resume` commands are used.
- A backup is a `.tar.gz` of the server folder: the world, `server.properties`, operators,
  allowlist and so on. It leaves out what can be downloaded again (`server.jar`,
  `bedrock_server`, Bedrock's built-in packs) and logs.
- Backups are stored in `/var/backups/redstonepanel/<server>/`, readable only by root. To have
  backups that survive losing this machine, copy them to an SSH server or S3-compatible storage
  ([off-site copies](#off-site-copies-ssh-or-s3-storage), below) or, in a cluster, to another
  member.
- Only **Scheduled** backups are pruned to the number you keep. **Manual** and **Before
  restore** backups stay until you delete them.
- **Made by** shows the server software and Minecraft version that last wrote the world in
  each backup (Paper 1.21.4, Bedrock 1.26.66.1). It's recorded inside every backup taken since
  1.19; older Java backups show it too, and older Bedrock ones say "not recorded". A Java
  backup made by a newer Minecraft version than the server runs now isn't restored: the older
  version would open the world and damage it. Update the server first, then restore.

**Other buttons**

- **Back up now**: takes a manual backup immediately.
- **⬇️**: downloads a backup.
- **Restore** (admins): stops the server, replaces its world with the one in the backup, and
  starts it again. The world being replaced is saved first as a **Before restore** backup, so
  you can undo a restore by restoring that one. **Before mod changes** backups are taken by
  **Update all** on the Mods / Plugins tab.
- **🗑**: deletes a backup (admins).

**Copies on another cluster member** (cluster masters)

A backup on the same disk doesn't survive losing the disk. In a cluster, open a server's
**Backups** tab on the master and choose **Also keep a copy on**: the master, or another node.

- After each scheduled or manual backup, the master copies it to that member within a few
  minutes (straight away after **Back up now**) and checks it arrived whole with SHA-256. A
  node's backup going to another node passes through the master; nodes never talk to each
  other.
- Copies are kept in `/var/backups/redstonepanel/remote/<member>/<server>/` on the member that
  holds them. **Scheduled** copies are kept to the same number as the server's own; **Manual**
  ones stay until you delete them.
- If a copy fails (the member is off, or its disk is full), it shows under **Needs attention**
  on the master's dashboard, and as **Backup copy to another member or storage failed** in
  webhook notifications. The master tries again every few minutes and catches up on what it missed.
- **⬇️** downloads a copy. **Put back** (admins) copies it into the server's own backups, where
  **Restore** brings its world back.
- If a machine is lost, its servers' copies are still on the other member: make a new server
  of the same edition and version, open its **Backups** tab, click **Use a copy of another
  server's backup…**, **Put back** the copy you want, and **Restore** it.
- Every member needs RedstonePanel 1.16.8 or later. Standalone panels don't have this; they
  can use off-site copies instead.

### Off-site copies (SSH or S3 storage)

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/offsite-copies.png"><img src="images/offsite-copies.png" alt="Off-site copies on the Backups tab"></picture>

Any panel, with or without a cluster, can copy its servers' backups off the machine:

- **An SSH server**: a NAS, another PC or a VPS with `rsync` installed. Copies resume where they
  stopped if the connection drops.
- **S3-compatible storage**: Backblaze B2, Wasabi, Cloudflare R2, MinIO, AWS S3 and others.
  Archives over 100 MB go up in parts.

An admin adds the storage once under [Panel Settings → Backup storage](#backup-storage). After
that, each server's **Backups** tab has an **Off-site copies** section:

- Tick **Copy to** a storage to copy this server's backups there (a storage can be set to copy
  every server's backups, which is the default).
- After each scheduled or manual backup, the copy starts straight away in the background, so a
  slow upload never holds the server up, and it happens even while the panel itself is stopped.
  The panel also checks every few minutes for anything missing and copies it.
- Every copy is checked with SHA-256 when it arrives, and again before it's restored. A
  `.sha256` file is kept next to each copy.
- What's copied: every **Manual** backup, and the newest **Scheduled** ones, up to the storage's
  own **Keep** (or the server's, if the storage doesn't set one) and, if set, no older than its
  **Delete copies after** days. Older scheduled copies are deleted from the storage; the newest
  copy always stays. **Before restore** and **Before mod changes** backups stay on this machine.
  So you can keep, for example, 7 here and 30 days off the machine.
- **Restore** (admins) downloads the copy into the server's backups, checks it, and restores
  its world as usual (the current world is saved first as a **Before restore** backup).
- **🗑** deletes a copy from the storage (admins). **Copy now** copies anything missing straight
  away.
- If copying fails (the storage is off, the key was removed, the bucket is full), it shows under
  **Needs attention** on the dashboard and as **Backup copy to another member or storage
  failed** in webhook notifications, once until it works again. The panel keeps trying every
  few minutes.

On the storage, copies are kept as `<folder>/<panel id>/<server>/<backup>.tar.gz`. The panel id
is this machine's host name and four random characters (shown in Panel Settings), so several
panels can share one bucket or folder.

**If the machine dies:** install RedstonePanel on the new machine, add the same storage under
**Panel Settings → Backup storage** (for SSH, add the new panel's key on the storage too), then
**➕ New Server → From backup storage**: pick the backup, and the server is set up again with its
old name if it's free, its server software downloaded again (a Java server at the same
Minecraft version and type), and started.

From the command line, `sudo redstonepanel offsite-copy minecraft-java` copies a server's
backups now, and `sudo redstonepanel offsite-key` prints the panel's SSH key.

Bedrock servers work the same way:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/backups-bedrock.png"><img src="images/backups-bedrock.png" alt="Backups tab, Bedrock server"></picture>

From the command line, `sudo redstonepanel backup minecraft-java` takes a backup (and starts
its off-site copy).

### Scheduled restarts

**Maintenance → Scheduled Restarts** restarts the server every day, every 6 or 12 hours, or
every Sunday, at the time you pick (the server's clock).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/scheduled-restarts.png"><img src="images/scheduled-restarts.png" alt="Scheduled restarts"></picture>

1. Tick **On**.
2. Choose how often and the time.
3. Choose a warning: none, or 1, 5, 10 or 15 minutes.
4. Click **Save schedule**. **Next restart** shows when it will happen.

Players see "Server restarts in 5 minutes" in chat, then again 1 minute and 10 seconds before,
and the restart happens at the time you chose. Things to know:

- Java servers are warned over RCON. Open the **Live Chat** tab once so the panel sets it up;
  without it the restart still happens on time, without a warning.
- A server you stopped stays stopped.
- If a backup of the same server is running, the restart waits for it.
- The schedule is a systemd timer (`redstonepanel-restart@<server>.timer`), so it works while
  the panel is stopped.

## 10. World & Maps

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/world.png"><img src="images/world.png" alt="World &amp; Maps"></picture>

- **Download World**: only the world folder, as a zip. Use it to open the world in
  single-player or a map viewer.
- **Rename World**: renames the world folder, updates `level-name` in `server.properties`, and
  restarts the server.
- **World library** (admins, 1.31): **Save to library** keeps a copy of this world apart from
  the server, with a name and a note. It's safe while the server runs (saving pauses while the
  world is copied; Java needs RCON, as backups do). **Switch world** puts a saved world into
  this server: a backup is taken first, the current world is saved to the library (untick
  *Save the current world to the library first* to skip that), and a running server is stopped
  for the swap and started again. A world from a newer Minecraft version than the server is
  refused, and Java and Bedrock worlds never mix.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/world-library-card.png"><img src="images/world-library-card.png" alt="The World library card on World &amp; Maps"></picture>

### The World library page

**🌍 World library** in the sidebar (admins) lists every saved world: its edition, Minecraft
version and server type, size, seed and where it came from.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/world-library.png"><img src="images/world-library.png" alt="The World library page"></picture>
 Library worlds are kept in
`/var/backups/redstonepanel/library` (the panel's backups folder on Windows), outside every
server folder, and are never pruned like backups.

- **Upload a world**: a world folder as a `.zip` or `.tar.gz`, a whole server backup (its world is
  taken out), or a Bedrock `.mcworld`. It needs a `level.dat`.
- **Put into server…**: the same as Switch world, for the server you pick.
- **New server with a world**: ➕ New Server → Advanced options → World → **Start with**.
- **⬇ .tar.gz** downloads it as kept; **⬇ .zip** (Java) or **⬇ .mcworld** (Bedrock, opens in
  Minecraft with a double-click) for playing it yourself.
- **Rename / note**, **Delete**.
- **Copy to storage** copies it to your [backup storage](#9-backups) (SSH or S3), and
  **From backup storage** brings one back, also on a new machine.
- Removing a server asks whether to **keep its world in the library** first (a running server is
  stopped, so the world is saved whole). **Cancel** keeps the server.
- In a cluster, the master shows every member's library, and **Copy there** copies a world to
  another member, checked on arrival. Each member keeps its own library.

### World map *(1.30)*

The **Map** card at the top of World & Maps shows the server's world as a map you can drag and
zoom, right in the panel.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/world-map.png"><img src="images/world-map.png" alt="The Map card on World &amp; Maps"></picture>

**Paper, Purpur, Fabric, Forge and NeoForge servers.** Press **Add BlueMap** (3D, the
best looking) or **Add squaremap** (flat, very light; the panel suggests it on a Raspberry Pi). The panel installs it from Modrinth like any other plugin or mod, and the map
appears after the next restart. BlueMap downloads Minecraft's textures from Mojang the first
time; the panel asks you to agree to that first, because it's Mojang's rule.

**A map you added yourself.** BlueMap, squaremap, Pl3xMap and Dynmap are found on their own.
If its web map is reachable from the network, the card offers **Show it only through the
panel**, which makes it listen on this machine only so its port no longer needs to be open or
forwarded.

**Vanilla and Bedrock servers.** These have no plugins, so after **Draw a map** the panel draws
the map itself: every night at 03:00 by default, after each scheduled backup, or only when you press **Draw
now** (**Map settings** has the time and which worlds to draw: Overworld, Nether, End). The
first drawing of a big world can take an hour or more; later ones only redraw what changed,
and nothing is drawn when nobody played. It runs at the lowest priority, so players don't
notice. For Bedrock, the panel first converts a copy of the world with Chunker (it needs about
three times the world's size in free disk space); Bedrock maps are drawn evenly lit, without
night-time shadows, because converted worlds carry no light. Drawing needs Java 25 or newer
(for BlueMap); if the machine doesn't have it, the card offers **Install Java 25**. A world
nobody has explored yet has nothing to draw: the map fills in as players walk around. **Output** shows the drawing's log.

**Who can see it.** The map opens at the panel machine's join page address (port 8444 by
default, the same as [join pages](#join-pages)), never at the panel's own address, so a map's
web page can't touch your panel session. Anyone who can see the server in the panel can see
its map. If the panel uses its own (self-signed) certificate, the browser asks once more for
the join page address: the card says so, and **Open in a new tab** lets you accept it. To show it to players, tick **Show the world map** on the server's join page: the map shows
right on the page, below how to join, wide like the Map tab, with a link to open it full screen. Player
positions are hidden there unless you also tick **Show where players are on that map**. On a join page by
permission, the **See the map** tick in each row says who may open it. Opening a map never
starts a sleeping server: a stopped server shows its last map.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-page-map.png"><img src="images/join-page-map.png" alt="A join page showing the world map"></picture>

**Making the land you look at.** Minecraft only makes the world where players have been, so a
new world's map is a small patch. With BlueMap (the panel's own drawings, and BlueMap on Paper),
while you look at the map in the panel and the server is running, the server makes the land
you're looking at, one small square at a time, nearest first, and the map fills in. Pan and it makes the
land you pan over as you go, about once a second; a drawn (vanilla or Bedrock) map is drawn
again every few squares, one drawing after another, and the open map shows each new drawing
when you stop moving. The map opens flat (top-down), zoomed in on the land made so far, so it fills the view. **Map settings → Make new land as you look around the map**
sets how much one view may make: Off, or up to 500, 1,000 (the default) or 2,000 blocks around
the middle of the view; zoomed out further, only the middle is made. The same choice is on the
map itself (**New land**, bottom right), so you can change it while you look. It needs the server's
Settings permission. Java servers need RCON for it (sending any command from Live Chat once
turns it on). Each square waits
as long as the last one took, so a busy server makes land more slowly instead of lagging.

Join page visitors make no land unless you switch on **Let visitors make new land as they look
around** in that join page's settings (under Show the world map). Then they make up to 500 blocks
around their view, never more than the server's own setting (Off stays off), and each visitor
can ask at most 90 times a minute.

**Backups.** Map tiles are never put in backups: they can be drawn again, and they can be
bigger than the world.

**From outside your network (Cloudflare Tunnel).** When the panel set up Cloudflare Tunnel
with a join pages name, maps go through it too: join page maps under that name, and the Map
tab, opened from the panel's own name, loads the map from the join pages name. No port needs
forwarding, and Cloudflare's certificate means no browser warning. A tunnel set up before 1.30
gets the map's route by itself a few minutes after the update. Keep both names under the same
domain (like panel.example.org and play.example.org): the browser only signs the Map tab in to a
map on a name of the same domain; otherwise use **Open in a new tab**.

**Clusters.** A node's map opens through the master like its other servers; the node's map
stays private to the cluster. A node's own panel opened from outside (Open dashboard, through the
master's Cloudflare Tunnel) shows its maps through the master's join pages name too.

**On a Raspberry Pi.** Use squaremap for plugin servers. Drawing a vanilla map with BlueMap
works on a Pi 4 or 5 with 4 GB or more, but the first drawing is slow; choose **Only when I
press Draw now** or the nightly time.

## 11. Files

**Files** (admins, and users given **Files** on the server) shows the server's folder in `/opt/minecraft-…`, so you can change
things the other tabs don't cover: plugin and mod settings, `ops.json`, `bukkit.yml`, and so on.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/files.png"><img src="images/files.png" alt="Files tab"></picture>

- Click a folder to open it; the path at the top goes back up.
- **Upload**, or drag files from your computer onto the tab, adds them to the folder you're
  in, with a progress bar for each. Uploading a file that already exists asks before
  replacing it. Up to 512 MB per file.
- Mods, plugins and Bedrock add-ons dropped at the top of the folder (or into `mods` or
  `plugins`) are checked and put in the right place, as on the
  [Mods / Plugins / Add-ons](#12-mods-plugins-and-add-ons) tab.
- **Download** saves a file. To get a whole folder, use **Export Server** (Maintenance) or a
  [backup](#9-backups).
- **Rename**, **Delete** (a folder is deleted with everything in it), **New folder**,
  **New file**.
- Text files up to 1 MB (`.yml`, `.json`, `.properties`, `.toml`, `.txt`, logs and the like)
  open in the editor. **Save** (or Ctrl+S) writes the file. If the server changed the file
  after you opened it, saving stops and asks you to reload it, so neither change is lost
  silently.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/file-editor.png"><img src="images/file-editor.png" alt="Editing a plugin&#x27;s config.yml"></picture>

- A file that is a list of `name=value` settings (`server.properties`, `eula.txt`, most `.cfg`,
  `.conf` and `.ini` files, any `.properties` file) opens in a **Visual Editor** like the one
  on [Configuration](#7-configuration-player-roles-and-the-whitelist): one card per setting, with **True**/**False** lists,
  number boxes and a filter. **Visual Editor** and **Raw Text** above it switch between the
  form and the plain text. They show the same file, so a change made in one is there in the
  other, and the panel opens the next file in the view you used last.
- The form changes only the values you change. Comments, blank lines, spacing and the order of
  the file stay as they were. To add or remove a setting, or edit a comment, use **Raw Text**.
- The switch appears only when every line of the file fits. `.yml`, `.json` and `.toml` files
  have their own layout and always open as text.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/file-visual.png"><img src="images/file-visual.png" alt="server.properties in the Files tab&#x27;s Visual Editor"></picture>

Most servers read their files when they start, so **Restart** after changing settings.
Some plugins have a reload command; check the plugin's documentation.

Safety:

- Nothing outside the server's folder can be reached. Symlinks are listed (with where they
  point) but never followed, and a file with other hard links isn't opened.
- Files and folders the panel creates belong to the `minecraft` user, like the rest of the
  server.
- Every change is in the activity log with who made it (`[FILES] alex saved …`).

### SFTP (FileZilla, WinSCP)

For moving a whole world or many files at once, use an SFTP program such as FileZilla or WinSCP
instead of the browser. SFTP is **off** until an admin turns it on under
**🛡️ Settings → SFTP** (port 2022 unless you change it). After that, the top of each server's
**Files** tab shows what to type:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/sftp.png"><img src="images/sftp.png" alt="SFTP host, port and username on the Files tab"></picture>

- **Host** and **Port**: the panel's address and the SFTP port. **Open** starts your SFTP
  program with them filled in, and **Copy** copies the `sftp://` address.
- **Username**: your account, a dot, and the server, such as `alex.minecraft-java`. Each
  sign-in reaches one server's folder and nothing else.
- **Password**: your panel password (or Linux or Windows password, for such an account).
- Admins reach every server. A user account needs **Files** on the server
  (see [What a helper may do](#what-a-helper-may-do)); taking it away ends their open session
  within 30 seconds.
- The first time, your SFTP program shows the server's **host key**. Compare it with the one
  on the Files tab before accepting.

**SSH keys.** Under **👤 Account → SSH keys**, paste a public key (the `.pub` file) to sign in
without a password. Accounts with [two-factor sign-in](#two-factor-sign-in) **must** use a key,
because an SFTP program can't ask for the six-digit code.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/ssh-keys.png"><img src="images/ssh-keys.png" alt="SSH keys in the Password dialog" width="420"></picture>

Good to know:

- It is SFTP only: no shell, no commands, no port forwarding. Files go through the same
  safety checks as the Files tab (nothing outside the folder, symlinks never followed) and
  belong to the `minecraft` user. On Windows they get the server's own account's rights, and
  names Windows can't hold (`CON`, `a:b`, a name ending in a dot) are refused.
- Uploads, deletes and renames are in the activity log (`[SFTP] alex uploaded …`), and wrong
  passwords count towards the same limit as the sign-in page (5 in 10 minutes).
- Turning SFTP on opens its port in this machine's firewall (ufw, or Windows Defender
  Firewall); turning it off closes it. For people outside your home, forward the port on your
  router too.
- On Linux it needs the `python3-paramiko` package, which is installed with the panel unless
  you installed without recommended packages; the setting tells you if it is missing. On
  Windows (from 1.24) the installer carries it, and SFTP runs as the Windows service
  **redstonepanel-sftp**.
- **On a cluster**, each machine serves SFTP for its own servers. For a server on a node, turn
  SFTP on in that node's own panel and sign in with an account of that panel; the master's
  accounts don't reach node servers over SFTP.

## 12. Mods, plugins and add-ons

Admins see a **Mods** tab on Fabric, Quilt, Forge and NeoForge servers, **Plugins** on Paper
and Purpur servers and **Add-ons** on Bedrock servers. Vanilla servers can't load mods or plugins, so they don't have one.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/mods.png"><img src="images/mods.png" alt="Mods tab on a Fabric server"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/plugins.png"><img src="images/plugins.png" alt="Plugins tab on a Paper server"></picture>

**Adding:** drag `.jar` files (Java servers) or `.mcpack` / `.mcaddon` files (Bedrock) onto
the tab, or click the box to choose them. Each one is checked before it's installed:

- A mod goes into `mods/`, a Paper or Bukkit/Spigot plugin into `plugins/`.
- A file that can't work on this server is refused with the reason: a mod for another loader
  (a Forge mod on a Fabric server, a Fabric mod on a NeoForge server), a plugin on a mod
  server, a mod on a Paper or Purpur server, a proxy (Velocity, BungeeCord) plugin, or a jar
  that isn't a mod or plugin at all. Quilt servers take Fabric mods too, and NeoForge servers
  take Forge mods up to Minecraft 1.20.4, where the two were still the same.
- A newer version of something already installed (same mod id, different file name) asks
  first and then replaces the old file, so the server never has two copies.
- The panel only reads each jar's description file; nothing in it is run.

**The list** shows each mod or plugin's name, version, authors and file, and warns when:

- it was made for a different Minecraft version than the server runs (from the mod's
  `fabric.mod.json`, `quilt.mod.json` or `mods.toml`, or the plugin's `api-version`);
- it needs another mod or plugin that isn't installed, for example *Needs fabric-api* (most
  Fabric mods need [Fabric API](https://modrinth.com/mod/fabric-api)).

**Disable** renames the file to `….jar.disabled`, which the server skips; **Enable** renames
it back. **Remove** deletes it. Changes apply when the server restarts; the tab offers
**Restart now**.

**Bedrock add-ons.** A `.mcpack` holds one pack, a `.mcaddon` usually a behavior pack and a
resource pack. Each pack is unpacked into `behavior_packs/` or `resource_packs/` and added to
the active world (`world_behavior_packs.json`, `world_resource_packs.json`), so it's on after
a restart. **Disable** takes a pack out of the world and keeps its files; **Remove** deletes
it. Players download resource packs only if they accept server packs. Skin packs and world
templates are refused.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/addons-bedrock.png"><img src="images/addons-bedrock.png" alt="Add-ons tab on a Bedrock server"></picture>

### Server tools: Phantom (Bedrock)

Consoles and phones list a Bedrock server under **Friends → LAN Games** only when it runs on
port 19132. [Phantom](https://github.com/jhead/phantom) answers those LAN pings for a server
on any other port and forwards players to it. The Add-ons tab of a Bedrock server has a
**Server tools** card for it (admins):

- **Install** downloads Phantom 0.5.4 from GitHub once, checks it against a SHA-256 built into
  the panel (Phantom publishes none), and keeps it in `/usr/local/lib/redstonepanel/phantom/`.
  It then creates `phantom-<server>.service`, which runs as the `minecraft` user, forwards to
  the server on this machine and starts at boot, and opens UDP 19132 and the Phantom's own
  port (19300 and up, one per server) in ufw.
- The card shows whether it's running, where it forwards, the UDP ports it listens on and its
  recent log, with **Stop** / **Start**, **Restart** and **Uninstall**. Uninstall stops and
  deletes the service and closes the ports no other Phantom needs.
- If you change the server's port, the card says the Phantom points at the old one; **Repair**
  points it at the new port.
- Several servers can each have a Phantom: they share UDP 19132. A Bedrock server on 19132
  can't share it, so Install is refused while one is on this machine (move it to another port
  in Configuration). A server on 19132 needs no Phantom anyway.
- A server using the NetherNet transport (`transport=nethernet`) gets no Phantom: Phantom only
  relays the older RakNet protocol. It doesn't need one either: it announces itself to
  consoles on the same network on UDP 7551, which the panel opens in ufw, and it doesn't hold
  UDP 19132 (its `server-port` is TCP), so other servers' Phantoms can run next to it.
- Phantom services you made yourself that point at the server or use its port are listed too,
  with what's wrong with them, Start / Stop and **Remove unit**, which deletes only the unit
  file, never the program. If yours is called `phantom-<server>.service`, remove it before
  installing the panel's.

Removing a server removes its Phantom as well.

### Player packs

*(1.21.6)* On a Fabric, Quilt, Forge or NeoForge server, players need the same mods as the
server to join. The **Player pack** view of the Mods tab works out that list from the
server's own `mods` folder and hands it to players on the server's [join page](#join-pages)
as a pack their launcher installs in one go. It follows the folder: add, update or remove a
mod and the pack players download is the new one, with a new pack number.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/player-pack.png"><img src="images/player-pack.png" alt="The Player pack view of the Mods tab"></picture>

For each file the panel asks Modrinth which mod it is and which side of the game it runs on:

| Modrinth says | In the pack |
| --- | --- |
| Players need it | **In the pack** |
| Works without it on the player's side | **Optional**: the launcher lets the player leave it out |
| Works without it, but a mod in the pack needs it (Fabric API, for one) | **In the pack** |
| Runs only on the server | **Left out** |
| Modrinth doesn't know the file | **Left out**, and named on the join page so players know to ask |

- The menu on each line overrules that: **Include**, **Optional** or **Leave out**.
  **Include** on a file Modrinth doesn't know copies the file itself into the pack (up to
  64 MB of such files together). Only do that with mods you may hand out.
- **Extras for players** adds mods the server doesn't run, such as shaders or a minimap, by
  their Modrinth name or page address. They go in as optional.
- **Player pack: Automatic** is on, unless the server was made **From a modpack** on
  Modrinth: its join page then links to that pack. Choose **On** if you have added or removed
  mods since, or **Off** to hand out nothing.
- **Download .mrpack** gives you the same file players get.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-page-pack.png"><img src="images/join-page-pack.png" alt="A join page offering the server's player pack"></picture>

The pack is a Modrinth pack (`.mrpack`), which Modrinth App, Prism Launcher and most other
launchers import. It holds no mods, only where each one is on Modrinth and its checksum, so
the launcher downloads them from Modrinth. The join page also offers the pack as a
[packwiz](https://packwiz.infra.link) folder for players who set their launcher up to check
the server's mods every time the game starts.

The panel needs to reach Modrinth to work the list out. If it can't, the last pack it built
stays in place.

### Mods and plugins that open their own port

Some mods and plugins open a network port of their own next to the game port, with the same
default on every server. Two servers on one machine that both run one of them would fight over
it: the second can't open it, and Simple Voice Chat on Fabric even stops the whole server. The
panel knows where these keep their port:

| Mod or plugin | Config file | Default |
|---|---|---|
| Simple Voice Chat | `config/voicechat/` or `plugins/voicechat/voicechat-server.properties` (`port`) | UDP 24454 |
| Geyser | `config.yml` in its folder (`bedrock: port`) | UDP 19132 |
| BlueMap | `webserver.conf` (`port`) | TCP 8100 |
| Dynmap | `configuration.txt` (`webserver-port`) | TCP 8123 |
| Plan | `plugins/Plan/config.yml` (`Webserver: Port`) | TCP 8804 |
| NuVotifier | `config.yml` in its folder (`port`) | TCP 8192 |

- When two servers are set to the same port, or one is set to a port a server uses for the game,
  RCON or query, the panel moves one of them to the **next free port** in its config file (a port
  no other server uses and nothing on the machine is listening on). The server that has the port
  now keeps it. The panel checks before it starts a server, after a server stops unexpectedly (so
  the restart 20 seconds later works), and every two minutes. Most of these mods write their
  config file the first time they start, so a new one is moved after that first start.
- A server whose port moved uses the new one from its next start. **Needs attention** says which
  port moved and where to until you restart it.
- The panel opens these ports in the firewall (`ufw`) with the game port, and **Port
  forwarding** lists them. Voice chat and Geyser are for players outside; the web maps, Plan and
  NuVotifier are listed under "Only if you need them".
- Geyser with `clone-remote-port: true` and voice chat with `port=-1` share the game port's
  number and are left alone. If a mod the panel doesn't know can't open its port, the **Last
  crash** card says a mod's port was taken, and names the port when the log does; the **Port
  check** (under Port forwarding) names what holds it and, when one config line sets it, moves it.

### Finding mods and plugins

On Java servers other than Vanilla, **Find mods** (or **Find plugins**) is a catalog of
[Modrinth](https://modrinth.com) and, for Paper and Purpur, [Hangar](https://hangar.papermc.io),
PaperMC's plugin site. It lists what Modrinth has for the server's own type: Forge mods on a
Forge server, NeoForge mods on a NeoForge server, Quilt and Fabric mods on a Quilt server. It opens on:

- **Bundles**: a few mods or plugins that belong together, installed with one click.
  - Fabric: **Performance pack** (Lithium, FerriteCore, Krypton, C2ME, ScalableLux), **Server
    essentials** (spark, Chunky, LuckPerms, Ledger) and **Bedrock players** (Geyser,
    Floodgate).
  - Paper: **Server essentials** (Chunky, LuckPerms, EssentialsX, CoreProtect), **Build
    protection** (WorldEdit, WorldGuard, CoreProtect) and **Bedrock players** (Geyser).
  - Quilt has Fabric's bundles and Purpur has Paper's.
  - NeoForge: **Performance pack** (Lithium, FerriteCore, ModernFix, ScalableLux), **Server
    essentials** (spark, Chunky, LuckPerms) and **Bedrock players** (Geyser, Floodgate).
  - Forge: **Performance pack** (FerriteCore, ModernFix, ServerCore) and **Server essentials**
    (spark, Chunky, LuckPerms).

  A bundle installs only what's missing, with what each one needs, after a world backup
  (**Back up the world before installing a bundle**, on by default; skipped when there's
  nothing to install). One that can't be installed is named and doesn't stop the others.
- **A starter set** of popular server mods or plugins, picked for RedstonePanel and grouped
  as Performance, Admin tools, For players and Libraries. One that hasn't been updated for the
  server's Minecraft version yet is shown greyed out as **Not for 1.21.x yet**.
- **Most downloaded**, below that, and category buttons to browse by (Optimization,
  Management, Economy, …).

Each card shows downloads, when it was last updated, its categories, and **Installed** or
**Update available** when it's on the server. Search by name, pick a **category**, and sort by
**most downloaded**, **most followed**, **recently updated** or **newest**; **Back to the
catalog** clears them. Only projects with a build for the server's loader and Minecraft
version, and that run on a server, are listed, so client-only mods such as Sodium don't
appear. Paper has spark built in, so it's only offered for Fabric.

**Click a mod or plugin** for its details: description, downloads, followers, licence, links
to its page and source code, and exactly what Install would do: the version and file it
picks, and the mods or plugins it needs that would be installed with it (for example
WorldGuard brings WorldEdit).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/mods-details.png"><img src="images/mods-details.png" alt="Details of a mod before installing it"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/mods-catalog.png"><img src="images/mods-catalog.png" alt="The mod catalog on a Fabric server"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/mods-browse.png"><img src="images/mods-browse.png" alt="Finding mods on Modrinth"></picture>

**Install** picks the newest release build (a beta only when there's no release, never an
alpha), downloads it from the site's own download server, checks it against the checksum the
site gives, and then installs it like a dropped file. Mods and plugins it needs are installed
first, for example Fabric API. A dependency that isn't on the same site, or a Hangar plugin
that's downloaded from somewhere else, is named so you can get it yourself.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/plugins-hangar.png"><img src="images/plugins-hangar.png" alt="Plugins from Hangar on a Paper server"></picture>

### Updates

When you open the tab, the panel asks Modrinth and Hangar whether anything installed has a
newer build for the server's Minecraft version. Jars installed from the tab are known by
their project; jars you added by hand are looked up on Modrinth by their checksum, so most of
them are found too. Each one shows where it's from, with **Update to …** when there's
something newer.

![Mods with an update available](images/mods-updates.png)

- **Update all** updates every one, and can back up the world first (ticked by default): the
  backup shows on the Backups tab as **Before mod changes**.
- An update keeps the old file as `….jar.previous`, which the server doesn't load, and
  **Undo** puts the last update's old files back. They're kept until the next update.
- Restart the server to load the new versions.

Where each jar came from is kept in `.redstonepanel-mods.json` in the server folder.

Every install, change and removal goes in the activity log (`[MODS] alex installed Sodium …`).

## 13. Console

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/console.png"><img src="images/console.png" alt="Console"></picture>

**🖥️ Console** opens the panel's activity log at the bottom of the screen, beside the sidebar:
deploys, updates, service starts and stops, firewall changes, backups, and who signed in. Lines
are coloured by kind: errors and crashes red, warnings yellow, backups and restarts blue,
sign-ins and settings purple, commands the panel runs grey. The same log is in
`/var/log/redstonepanel/panel.log`.

It also opens by itself when you start something that takes a while, such as creating, starting
or stopping a server, a backup or a restore, so you can watch it happen. While it's open, the
page above it ends where the console starts, so you can still scroll to everything on it, and
the button you clicked stays in view. It takes up to a third of the window's height. Close it
with **❌ Close** at its top right; **🖥️ Console** in the sidebar opens it again.

## 14. Templates

**📋 Templates** opens the template manager. A template is a set of `server.properties`
values plus an operators/permissions list, for one edition.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/templates.png"><img src="images/templates.png" alt="Template manager"></picture>

- Create one from a server you've set up: **Maintenance → Save as Template**.
- Edit its properties and permissions here, then click **Save All Updates**.
- Use it when deploying (**➕ New Server → Base Template**), or apply it to an existing
  server (**Maintenance → Apply Template**). Ports are never copied from a template, so
  servers made from the same template don't clash.

## 15. Restore a removed server

A server uninstalled with **Keep World** still has its files in `/opt`. The sidebar shows
**♻️ N removed servers: restore**, and they are listed under **➕ New Server → Removed servers**
(see the [New Server dialog](#4-create-or-import-a-server)).

- **Restore** gives the server a new systemd service under the same name and starts it:
  - it keeps its old port, unless another server took that port in the meantime; then it moves
    to the next free one and tells you;
  - the server binary is downloaded only if it's missing;
  - its backup schedule comes back.
- **🗑** (admins) permanently deletes the removed server's files. This can't be undone.

The same from a terminal:

```bash
sudo redstonepanel removed
sudo redstonepanel restore minecraft-java-2
```

## 16. Users

**👥 Users** (admins) manages panel accounts.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/users.png"><img src="images/users.png" alt="Panel users"></picture>

- **Add user**: a username, a password of at least 8 characters, and a role:
  - **User** can do what you allow on the servers you pick, under **Servers**
    (see [What a helper may do](#what-a-helper-may-do)). A new user account sees no servers
    until you give it some;
  - **Admin** can do everything on every server, and also manage panel users and Panel
    Settings, create, import, uninstall and purge servers, restore backups, and delete backups
    and removed servers.
- For each account you can change the role, **Reset password**, **Disable** (it can't sign
  in until enabled again) or **Delete**.
- Accounts with two-factor sign-in on show **2FA**. **Reset two-factor** turns it off for
  someone who lost their phone; they sign in with their password and set it up again.
- Linux accounts aren't listed here; they're managed with the usual Linux tools.

An admin account controls a service that runs as root, so treat it like `sudo` access.

### What a helper may do

**Servers** next to a user account opens what that account may do, server by server:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/user-servers.png"><img src="images/user-servers.png" alt="What a user account may do on each server"></picture>

| Tick | Lets them |
| --- | --- |
| **View** | See the server on the dashboard and in the list, its Overview, performance and logs. |
| **Start only** *(1.28)* | Start it (and wake it from sleep mode), but not stop or restart it. |
| **Console & chat** | Read the console, send commands and chat. |
| **Start/stop/restart** | Start, stop and restart it, and dismiss a crash card. |
| **Players** | Whitelist, operators, kick, ban, and the access log. |
| **Files** | The Files tab, **Export Server**, and SFTP for this server. |
| **Mods & plugins** | Install, update, turn off and remove mods, plugins and add-ons. |
| **Settings** | `server.properties`, scheduled restarts, updating the server and its update settings, saving and applying templates. |
| **Backups** | Make and download backups and world downloads, and set the schedule. Restoring stays with admins. |

- Pick **Moderator** (view, console and players) or **Co-owner** (everything in the table)
  from the list, or tick boxes yourself. **No access** hides the server from them.
- **Every server** at the top applies to all servers, including ones added later.
- Creating, importing, uninstalling and restoring servers, editing templates, Java, memory
  and limits, moving servers between machines and Panel Settings stay with admins whatever
  is ticked.
- A user sees only their servers: the dashboard, the list, Needs attention and the activity
  log leave the rest out. With nothing ticked they see a note to ask an admin.
- On a cluster, the master keeps what its users may do on node servers too.
- **Updating from before 1.18:** user accounts that already existed keep what users could
  always do (everything in the table except **Files** and **Mods & plugins**) on every
  server, so nothing changes for them until you narrow it. Visitors let in by trusted-LAN
  sign-in have the same rights.

## 17. Panel Settings: name, HTTPS, sign-in

**🛡️ Settings** (admins). The settings are in tabs. The first tab, **🚀 Basics**, has everything the
panel needs to host Minecraft servers, all open. The advanced features are on the other tabs,
and their cards stay closed until you press **Open** on them:

| Tab | What's on it |
| --- | --- |
| 🚀 **Basics** | Panel name, Servers folder, Connection (HTTP or HTTPS), Sign-in, Port forwarding, Backup schedules, Setup guide |
| 👥 **Accounts & access** | Users and permissions, your password, API tokens, Terminal |
| 🌍 **Internet & players** | Join pages, Cloudflare Tunnel, Server names |
| 💾 **Backups & files** | Backup storage, SFTP |
| 💬 **Alerts & Discord** | Notifications, Discord bot, Sign in with Discord, Whitelist by Discord, Discord access, Server list, Minecraft chat |
| 🖧 **Cluster** | Cluster, Cluster page |
| 🗑️ **Remove** | Remove RedstonePanel |

Each card shows its state beside its title (for example **HTTPS**, **On** or **Not set up**), and
the longer explanations are hints you open with **How this works**. Not sure where something is?
Type in **Find a setting** at the top, in everyday words like `router`, `backup` or `discord`:
it searches every tab at once and opens the cards it finds. Cards such as Port forwarding and
Users and permissions point to the page where those are set. **Save** at the bottom of
**Basics** covers the panel name, Connection and Sign-in; the other cards have their own buttons.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/panel-settings.png"><img src="images/panel-settings.png" alt="Panel Settings in tabs: the Basics tab with Find a setting"></picture>

**Panel name**: shown in the sidebar, the browser tab and on the sign-in page. It defaults to
the machine's host name and helps when you run several panels.

**Setup guide**: how many of the dashboard's setup steps are done, with **Show it on the
dashboard** or **Hide it** (see [The dashboard](#3-the-dashboard)).

**Connection** (on **Basics**):

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/panel-settings-1.png"><img src="images/panel-settings-1.png" alt="Panel Settings on a cluster master: connection and sign-in"></picture>

- **HTTP (simple)**: port 8080, fine on a trusted home network.
- **HTTPS with a self-signed certificate**: the panel makes its own certificate authority.
  Download its CA certificate from here and install it on your devices once to get rid of
  the browser warning.
- **HTTPS with my own certificate**: point it at a certificate and key you already have, for
  example from certbot on Linux or [win-acme](https://www.win-acme.com) on Windows (choose to
  store the certificate as **PEM files**, then give the `-chain.pem` and `-key.pem` files here).
  When the certificate is renewed, the panel notices within ten minutes and restarts itself to
  serve the new one *(1.24)*; no hook script is needed.

In a cluster, the choices are different (as in the screenshot): a node always uses the
cluster's HTTPS, and a master chooses between **HTTPS from the cluster** and **HTTPS with my
own certificate**. See [Clusters](#18-clusters).

**SFTP**: tick **Let people move files with FileZilla or WinSCP (SFTP)**, choose the port
(2022 by default) and **Save SFTP**. It's off until you turn it on. See
[SFTP](#sftp-filezilla-winscp).

### Notifications

Get a message in Discord, or any service that takes a webhook, when something happens.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/notifications.png"><img src="images/notifications.png" alt="Notification settings"></picture>

1. In Discord, open the channel's settings → **Integrations** → **Webhooks** → **New
   Webhook**, then **Copy Webhook URL**.
2. Paste it into **Notifications** and tick the events you want:
   - **Server crashed**: the server stopped without being asked to. It starts again by itself
     after 20 seconds (Java and Bedrock alike).
   - **Server started** / **Server stopped**: every start and stop, including your own.
   - **Scheduled restart**: a [scheduled restart](#scheduled-restarts) happened, or failed.
   - **Backup finished** / **Backup failed**.
   - **Update available**: a newer version is out for a server, once per version (see
     [Update alerts](#update-alerts-and-automatic-bedrock-updates)).
   - **Bedrock server updated** / **Server update failed**: a Bedrock update finished, or
     didn't and the old version was put back.
   - **Backup copy to another member or storage failed**: an
     [off-site copy](#off-site-copies-ssh-or-s3-storage) or a copy on another cluster member
     failed (once, until it works again).
   - **Player joined** / **Player turned away**: from the access log (see
     [Whitelist & Access](#7-configuration-player-roles-and-the-whitelist)), within about 30 seconds.
     Turned-away messages are sent at most once a minute per server.
   - **Security risk found**: a new error on a server's [Security](#security-133) card, such
     as the whitelist off on a server reachable from the internet (once, until it changes).
   - **TPS under 15 for 5 minutes** (Java servers whose tick health the panel can read) and
     **Disk over 95 % full** (any disk holding servers, backups or panel data): at most once an
     hour per server or disk. Both are off until you tick them.
3. Click **Save notifications**, then **Send a test**.

Setting up a whole Discord for your community, with a private space per Minecraft server, is
explained step by step on the [Discord setup](../wiki/Discord.md) page.

By default only crashes, failed backups and scheduled restarts are sent. A server that keeps
crashing sends one message every 5 minutes, not one per crash.

Crash, start and stop messages come straight from systemd, so they arrive even while the panel
is stopped. The webhook URL lets anyone post in your channel, so the panel stores it readable
only by root and never shows it again. Paste a new one to replace it, or **Remove webhook**.

Other services receive a JSON POST with the fields `text`, `event`, `server`, `panel`,
`message` and `time`.

### Backup storage

Where the [off-site copies](#off-site-copies-ssh-or-s3-storage) of this machine's backups go.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/backup-storage.png"><img src="images/backup-storage.png" alt="Backup storage settings"></picture>

Click **Add storage** and choose:

- **SSH server (rsync)**: the **Host**, **Port**, **User** and **Folder** (relative to that
  user's home unless it starts with `/`). Open **This panel's SSH key** and add the line shown to
  `~/.ssh/authorized_keys` of that user on the SSH server. That machine needs `rsync` (`sudo apt
  install rsync`). The panel records the server's host key on the first connection, as `ssh`
  does, and refuses to send anything if it changes later; if that machine was reinstalled, click
  **Forget host key** and **Test** again.
- **S3-compatible**: the **Endpoint** (for example `https://s3.eu-central-003.backblazeb2.com`,
  `https://<account>.r2.cloudflarestorage.com` or `http://192.168.1.30:9000` for MinIO), the
  **Bucket**, an optional **Folder in the bucket**, the **Region** (`auto` for Cloudflare R2) and
  an **Access key** and **Secret key** that can read, write, list and delete in that bucket. Leave
  **Path-style addresses** ticked unless your provider needs bucket names in the host name.
  The secret is stored on this machine readable only by root and never shown again; leave it
  empty when editing to keep it.

For both:

- **Scheduled copies to keep**: empty keeps as many as each server keeps here. **Delete copies
  after (days)**: empty never deletes by age. Manual copies stay until you delete them.
- **Copy every server's backups** (the default), or leave it off and tick the storage on each
  server's **Backups** tab.
- **Test** writes a small file, lists it and deletes it, and says which step failed.
- **Remove** stops copying there. The copies already there stay; delete them on the storage if
  you want them gone.

Each machine in a cluster copies its own servers' backups: add the storage on each node's own
panel (the master can't change a node's settings).

**Sign-in**:

- **Always required (recommended)**.
- **Not required on the local network**: devices on the private networks you list can manage
  servers without signing in. Things to know:
  - they get the *User* role, so users, settings and uninstalling servers still need an
    admin sign-in;
  - it never applies to requests coming through a reverse proxy;
  - everyone on those networks gets in, including guests on your Wi-Fi.

**Require two-factor for admins** (off by default): an admin without
[two-factor sign-in](#two-factor-sign-in) is sent to set it up right after signing in, and
can't do anything else until they have. Set it up for your own account first; the panel won't
turn this on before you do. While it's on, admins can't turn their own two-factor off (another
admin or `reset-2fa` can reset it). Users (not admins) can still choose.

Trusted-network access is unchanged by two-factor: it never gives admin rights. Cluster nodes
don't use it either: the master reaches them with its node token, not a person's sign-in.

If a change locks you out, run `sudo redstonepanel reset-security` on the machine (see
[Troubleshooting](#20-troubleshooting)).

**Don't forward port 8080 to the internet.** For remote access use a VPN (WireGuard,
Tailscale), or a reverse proxy with a real certificate as described in the
[README](../../README.md#exposing-the-panel-to-the-internet).

### Servers folder

Where new servers are made. Out of the box that is `/opt`, on the system disk. If your room is
on a second drive or another partition, type the full path of a folder there, for example
`/srv/minecraft` or `/mnt/disk2/minecraft`, and click **Save folder**. The panel makes the
folder if it isn't there and shows how much space is free on that disk. Leave the box empty to
go back to `/opt`.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/servers-folder.png"><img src="images/servers-folder.png" alt="The Servers folder section of Panel Settings"></picture>

- **New servers go there**: ones you create, import, restore from backup storage, install from
  a modpack or move in from another cluster member.
- **Servers you already have stay where they are** and keep working. The section lists any
  other folder that still has servers in it.
- The panel says no, with the reason, to a folder it can't use: a system folder, the top
  folder of a disk such as `/mnt` (give a folder of its own inside it), a name with spaces, a
  disk mounted read-only or `noexec`, or a folder the `minecraft` account can't get into.
- In a cluster, each machine has its own servers folder, set in that machine's own panel.

### API tokens

For scripts and bots: a Discord bot that starts a server when someone asks, a script that makes
a backup before you change something, a page that shows who is online. Each token may do only
what you tick, on the servers you choose, in the same way as a
[helper's permissions](#what-a-helper-may-do). A token is never an admin: it can't manage
users or panel settings, create or delete servers, open the terminal or change a password.

1. In **Panel Settings → API tokens**, open **New token**.
2. Give it a name you'll recognise later (it shows in the log), choose **Every server** (including
   ones made later) or **Only these**, tick what it may do, and pick when it expires (never, in
   30 or 90 days, or in a year).
3. Click **Make token** and copy it straight away. It is shown only once; the panel keeps only a
   fingerprint of it.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/api-tokens.png"><img src="images/api-tokens.png" alt="API tokens in Panel Settings: a new token shown once, two tokens and the New token form"></picture>

A script sends it in a header:

```bash
curl -H "Authorization: Bearer rpa_..." https://panel.example:8443/api/servers
curl -H "Authorization: Bearer rpa_..." -H "Content-Type: application/json"      -d '{"action":"restart"}' https://panel.example:8443/api/servers/minecraft-survival/action
```

Every route is described at `/docs` on your panel. Add `-k` while the panel's certificate is
self-signed. The list shows when each token was last used and from where. **Revoke** stops a
token at once. Everything a token changes is in the panel log as `token:NAME`. Wrong tokens count
towards the sign-in limit (5 in 10 minutes from one address).

From a prompt: `sudo redstonepanel token list`, `sudo redstonepanel token create "Discord bot"
--perms view,power --servers minecraft-survival --days 90`, and `sudo redstonepanel token
revoke "Discord bot"`.

### Discord /start

Let people in your Discord start a server, or wake it from [Sleep Mode](#sleep-mode), by typing
`/start` in a channel. The panel itself is the bot: it connects out to Discord, so there is no
port to forward and no website to publish, and it works the same on Linux and Windows. It only
ever starts servers, and only the ones you choose; nobody can stop or change anything from
Discord.

**Make the bot (once, about five minutes):**

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and choose
   **New Application**. Its name is the bot's name in your Discord.
2. Under **Installation**, set **Install Link** to **None**. Under **Bot**, turn **Public Bot**
   off, so only you can add it to a Discord server.
3. Still under **Bot**, choose **Reset Token** and copy the token. No privileged intents are
   needed.

**Connect it to the panel:**

1. In **Panel Settings → Discord**, paste the token into **Bot token**, tick **Answer /start in
   Discord** and click **Save Discord settings**. After a few seconds it says **Connected as**
   your bot's name.
2. Click **Add the bot to your Discord server ↗**, pick your Discord server and click
   **Authorize**. It asks for no permissions: it only answers its own command.
3. Back in the panel, click **Refresh**, tick your Discord server under **Answer in these Discord
   servers** and save. The bot answers nowhere until you tick a Discord server.
4. Choose who may use it (everyone in those Discord servers, or only people with the roles you
   tick; the Discord server's owner and people with Administrator there always may) and which
   servers it may start (every server, including later ones, or only some).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-settings.png"><img src="images/discord-settings.png" alt="The Discord section of Panel Settings: connected as Redstone Bot, one Discord server ticked, only the Players role may use it, every server"></picture>

**Using it:** type `/start` and pick the server from the list Discord shows (only the servers
you allowed are listed). The bot answers in the channel, "Starting survival for Steve", and
edits that message to "survival is online. Join at play.example.com" as soon as the server
answers (it gives up after 5 minutes and says so). A server that's already online gets its
address back; with only one server allowed, `/start` on its own starts it. The address is the
one on the server's [join page](#join-pages), or the public address on the Port forwarding page.

**Limits:** a server is started at most once every 2 minutes from Discord, and each person may
ask 5 times an hour. Discord's own **Server Settings → Integrations → your bot** can also limit
`/start` to some channels or roles. Everything is in the panel log as
`[DISCORD] discord:NAME (Discord user id) started survival from Discord (your Discord server)`.

**In a cluster**, set it up on the master: it can start servers on every node. A node can have a
bot of its own, but needs a different bot token (one token is one connection).

**If it doesn't connect:** "Discord refused the bot token" means the token was reset or copied
wrongly: reset it again and paste the new one. The panel needs to reach `discord.com` and
`gateway.discord.gg` on port 443. **Remove the bot token** turns it off and forgets the token.

### Sign in with Discord *(1.28)*

Put a **Sign in with Discord** button on the panel's sign-in page and, if you like, on
[join pages](#who-can-see-a-join-page-128). It is optional: nothing changes until you set it up.

- **Admins and helpers** link their own account: **👤 Account → Discord → Link Discord**. After
  that, **Sign in with Discord** signs them in as that account, and their two-factor sign-in
  still asks for its code. **Unlink Discord** undoes it.
- **People without a panel account** can sign in on their Discord roles. Each row under **What
  roles give on this panel** names a role (or anyone in your Discord server), the servers and what
  it may do there, with the same ticks as the [Users](#what-a-helper-may-do) page. Rows add up.
  A role never makes anyone a panel admin; leave the table empty to allow only linked accounts.

**Set it up (about five minutes):**

1. In the [Discord Developer Portal](https://discord.com/developers/applications), open your
   application. The [/start bot's](#discord-start) application is fine; a **New Application**
   works too.
2. Under **OAuth2**, copy the **Client ID** and the **Client Secret** (**Reset Secret**) into
   **Panel Settings → Sign in with Discord**.
3. Still under **OAuth2**, **Add Redirect** for each address the panel shows under **How to set
   it up** (one for the panel, one for join pages) and **Save Changes**.
4. Check **The address you open the panel at** (Discord sends people back there). With a panel
   name on the Cloudflare Tunnel card it's set there and shown here with a link. **The join pages
   address** is shown for reference with a link to where it's set: **Join pages** (Address players
   open), the **Cloudflare Tunnel** card, or Port forwarding with the join port. *(1.33.1)*
5. Pick **Your Discord server** (its roles count), add role rows if you want them, tick **Show
   Sign in with Discord on the sign-in page** and **Save sign-in settings**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-signin-settings.png"><img src="images/discord-signin-settings.png" alt="Sign in with Discord in Panel Settings: client ID, redirect addresses, the Discord server, a Players and a Moderators role row, and the Discord accounts that signed in"></picture>

The panel only asks Discord who someone is and which roles they have in your Discord server. It
reads them once at sign-in and throws Discord's token away. When the /start bot is in your
Discord server, roles are checked again every 10 minutes, so someone who leaves or loses a role
loses access within 10 minutes; without it, roles count until the sign-in ends (12 hours).
**Only Discord accounts with two-factor on** refuses role sign-ins from Discord accounts without
it.

Everyone who signed in with Discord is listed under **Discord accounts that signed in**.
**Block** signs one out of the panel and join pages at once and keeps them out until you unblock
them. Role sign-ins have no password to change. Sign-ins are in the
panel log as `discord:NAME (Discord user id)`.

**In a cluster**, each panel has its own sign-in settings and accounts, like its Users page.
The panel needs to reach `discord.com` on port 443.

### Whitelist by Discord *(1.28)*

Players link their Minecraft name in your Discord server and the panel puts it on the whitelist
(Bedrock: allowlist) of each server they may play on. When they lose the role, leave your
Discord or are [blocked](#sign-in-with-discord-128), the panel takes the name off again. Names you add
yourself on the [Whitelist & Access tab](#7-configuration-player-roles-and-the-whitelist) are never touched; the panel only removes names it
added.

**How players link their name:** a **Link your Minecraft name** button that the panel posts in
a channel (it opens a small form for the Java name and, for Bedrock, the Xbox gamertag), or
`/minecraft java:Steve` anywhere in your Discord. Java names are checked with Mojang. A name can
belong to only one Discord account. The answer tells them which servers they can play on now and
shows **Ask to join** buttons for servers that need a moderator.

**Who may play on each server.** Each server has one choice, and **Every server** is the default
for servers without their own:

| Choice | Who gets on the whitelist |
|---|---|
| **Off** | Nobody: Discord never touches this server's whitelist (the default) |
| **Anyone in our Discord** | Everyone in your Discord server who linked a name |
| **These roles** | People with one of the roles you tick, for example **Peaceful** on one server and **Anarchy** on another |
| **Moderator approval** | People a moderator approved for this server; roles you tick can skip that |

**Is a role enough?** For a group of friends, yes: the right role lets someone play. For a public
invite (say, on Reddit), choose **No: a moderator approves each new person once**. Their request
then appears in your moderators' channel with **Approve** and **Deny** buttons (and in Panel
Settings), and after approval their roles decide as above. **Approving someone also gives them** a
role (for example **Member**) and can take one away (for example **Applicant**).

**Invites.** The panel tells which invite each new member used. Mark the invite you give friends
**Trusted** and the people who join through it don't need approving; an invite can also give a
role. Anyone else, or anyone whose invite can't be told apart, needs approving.
**Trusted invites only count for Discord accounts at least this many days old** stops brand-new
throwaway accounts. Discord's own **Onboarding** questions can still hand out roles, but they
can't ask for a Minecraft name; that's what the button is for.

**Set it up:**

1. Set up the [Discord /start](#discord-start) bot in your Discord server (Whitelist by Discord
   uses the same bot).
2. Recommended: in the [Discord Developer Portal](https://discord.com/developers/applications),
   under **Bot**, turn on **Server Members Intent**, and tick **Server Members Intent is on** in
   the panel. The panel then hears role changes, joins and leaves at once; without it, it reads
   linked people's roles every 5 minutes.
3. In **Panel Settings → Whitelist by Discord**, choose who may play on each server, whether a
   role is enough, your moderators and their channel, tick **Turn on Whitelist by Discord** and
   **Save whitelist settings**. Since 1.32.1 the panel turns on the whitelist (Bedrock: allowlist)
   of each server it covers, once, with the server's ops and everyone who played in the last 7
   days added first, so nobody you know is locked out. If you turn a list off again by hand, it
   stays off (the server's Security card says so from 1.33).
4. Add the bot again with the link under **How to set it up**: it now needs to see and send
   messages, **Manage Server** (to tell invites apart) and **Manage Roles** (to give roles). In
   Discord's **Server Settings → Roles**, drag the bot's role above the roles it gives.
5. Pick a channel new members see and press **Post the button**. Pin the message.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-whitelist.png"><img src="images/discord-whitelist.png" alt="Whitelist by Discord in Panel Settings: a choice per server, a moderator approves each new person, the moderators' channel, a trusted and a needs-approval invite, a request waiting and the linked accounts"></picture>

**Linked accounts** lists everyone who linked a name, their servers and whether they're
approved. **Exceptions for this person** can always allow them on a server, or keep them off one,
whatever their roles say. **Forget** takes their names off the whitelists the panel added them to.
Every link, request, approval and whitelist change is in the panel log as `[DISCORD]`.

**In a cluster**, set it up on the master: it keeps the whitelists of servers on its nodes too.
The panel needs to reach `discord.com` on port 443.


### Discord access and the server list *(1.32)*

**Discord access** (Panel Settings → **Discord**) decides which Discord roles open each server,
with or without join pages. Three kinds of role, which you can mix:

| Role | Opens | Example |
|---|---|---|
| **Member** | Every server (with **Member opens every server**), or the servers whose **Member opens it** is ticked | Everyone who joined through your community invite |
| A **group** role | The servers you tick for that group | **Ages 10-16** opens two survival servers and a creative one; **Adults** opens anarchy |
| A **server's own role** | That server only | **minecraft-java**, for a friend invited to play on the Java server |

A server is open to every role that applies. Pick each role from the list, or press **Make it**
(the panel makes a plain role with no Discord permissions). **Make invite** makes an **Auto member**
[invite link](#invite-links-136) that gives the role and never expires, so a person who joins through the Java server's invite gets
**minecraft-java** straight away. The panel never knows anyone's age: you and your moderators give
the roles, or the invites do.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-access.png"><img src="images/discord-access.png" alt="Discord access: the Member role with its invite, an Ages 10-16 group opening two servers, and each server's own role, list setting and the roles that open it"></picture>

What follows from it:

- **Whitelist by Discord** uses the same roles for these servers (**These roles**, or **A moderator
  approves each player**).
- **The server list** gives each server a channel only those roles can open.
- A **join page** set to **Same as Discord access** lets the same roles see it and press Start, and
  shows the server's own invite as **Join our Discord**.

**The server list in Discord.** Tick **Keep a server list in Discord** and the bot posts one
message per server: its name, edition and version, whether it's online (and how many are playing),
the address, a **Join page** link and **Start** and **Register** buttons. When something changes the
bot edits the message, so nobody gets a notification. Each server goes in a channel only the people
who may see it can open:

- servers set up under Discord access get a channel of their own (**#minecraft-java**), in a
  category named after their group (**Ages 10-16**) when they're in exactly one;
- other servers come from join pages with **Show in Discord's server list** ticked: pages anyone may
  see go in **#servers**, pages for some Discord roles in a channel only those roles can open;
- a page only panel accounts can see isn't listed.

Members can read these channels but not post in them. You can rename or move the channels in
Discord, or choose **Use an existing channel instead** for one; with **Post in a channel I
choose** there's one channel and only servers everyone may see. **Tidy up now** posts the whole list
again in order. Turning the list off removes its messages and, if you tick it, the channels it made;
it never deletes anything it didn't post or make.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-list.png"><img src="images/discord-list.png" alt="Server list in Discord: the panel makes the channels, shows the address, players and a Start button, with a channel per server and the roles that open it"></picture>

**Start and Stop** check the person who pressed them: their roles must open the server (or give
Start on its join page). Starts share `/start`'s limits. **Stop** appears only in a channel where
every reader may stop the server.

**Register** (with Whitelist by Discord on): a player types their Java name, or their Bedrock
gamertag on a Bedrock server, and is whitelisted on that server if their roles allow it. One name
per Discord account per server, and it can be a different name on each server. Registering again
replaces the name on that server only; **Leave this server** takes it off. A name linked with
`/minecraft` or the 1.28 button still counts on servers where they haven't registered one of their
own. **`/servers`** answers privately with the servers that person may see.

The bot needs **Manage Channels**, **Manage Roles** and **Create Invite** for this: use **add the bot
again** in the card, and in Discord's **Server Settings → Roles** drag the bot's role above the
roles it gives (the card warns when it isn't).

### Invite links *(1.36)*

Under **Discord access**, **Invite links** lists every Discord invite the panel manages. Each has a
type that says what happens to people who join through it (the bot tells which link each new member
used):

| Type | What happens |
|---|---|
| **Auto member** | Gets the link's roles (for example **Member**, or **minecraft-java**) straight away. For people you know. |
| **Approve by hand** | Gets only the **Applicant** role, and waits until a moderator approves. For public invites. |
| **Onboarding + approve** | Goes through Discord's own Onboarding and rules first, then waits for a moderator. |
| **Join only** | Nothing is added; you give roles yourself. |

**Make invite** on a role row makes an Auto member link; the **Applicants** row makes approval
links. **Remake** replaces a link's code (the old one stops working), and deleting a link deletes the
invite in Discord.

**Applicants.** Before a public link: **Make an Applicant role** (in Discord, let it see only your
welcome channel), pick what **Approve** gives and takes away, your moderators and their channel, then
**Post the button**. Approval links take only Discord accounts at least 30 days old by default (a
moderator can still let a newer one in), and joins the panel can't place wait for a moderator too.

**Apply to join.** An approval link can ask up to five written questions. People answer with the
**Apply to join** button in Discord, or on a join page signed in with Discord, even before they
join. Each request goes to the moderators' channel with **Approve**, **Deny** and **Talk to them**
(a private thread), and shows in the panel. One application per Discord account: answers are final,
and leaving and joining again changes nothing. A denied person stays denied until a moderator
presses **Let them apply again**, or the link's wait passes; their Minecraft name is flagged if
another account links it. A Deny can also kick (the bot needs **Kick Members**).

**Looking after it.** Requests waiting more than 4 hours show under **Needs attention** and can send
the **New Discord member waiting** webhook alert. Each person has **Undo approval** and **Forget**
(answers or everything). **Members without the Member role** lists people from before, to give Member
or ask to apply one by one. The panel never changes people already in your Discord on its own.

**Join pages.** Each page can show **Our Discord server** and **This server's channel**, each
picking one of your invite links (grouped by what they do) or a custom link. Visitors signed in with
Discord who are already in your Discord go straight to the channel; applicants see where their
request stands.

**Send invite.** On Panel Settings → **Join pages**, each server's **Send invite** writes an invite
from a message you can change (per server, or for the whole panel) and opens it in your own email
app, sends it as a Discord message, or copies it. An Auto member link goes out as a personal copy
that works once, for 7 days.

Invite links need **Server Members Intent** (Discord Developer Portal → your application → **Bot**
→ **Privileged Gateway Intents**), and the bot needs **Create Invite**: use **add the bot again** in
the card. If an intent is off, the bot leaves it out and says so on its card instead of reconnecting.

### Minecraft chat in Discord *(1.34)*

The panel's bot can carry a server's chat into Discord, and Discord messages back into the game,
without a plugin or mod. Under Panel Settings → **Discord** → **Minecraft chat in Discord**, choose
for **Every server**, or for one server with **Its own**:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-chat.png"><img src="images/discord-chat.png" alt="Minecraft chat in Discord: Every server one way, a Java server both ways in its own channel, a Bedrock server with a separate chat channel"></picture>

| Setting | What it does |
|---|---|
| **Off** | Nothing (the default). |
| **Minecraft to Discord** | Chat goes to the server's channel, including what you send from Live Chat in the panel (under the server's name). People there read it but can't write. |
| **Both ways** | People who can read the channel can also write there; it shows in game as **[Discord] Name: text**. |
| **Channel** | **The panel makes one**: the server's own channel, the one the [server list](#discord-access-and-the-server-list-132) already made for it (**#minecraft-java**), or one the panel makes with that name when the list has none. Or pick an existing channel. A channel picked under Every server is shared, and each line starts with the server's name. |
| **Chat in a separate channel** | Off by default. Puts chat in a channel of its own (**#minecraft-java-chat**) and leaves the server's channel read only. |
| **Joins and leaves**, **Starts and stops** | Also post *Steve joined*, *Server started* and so on. |
| **Only people who linked a Minecraft name may talk** | Both ways: only people who linked a name with Whitelist by Discord (`/minecraft` or **Register**). Others get a 🔗 reaction. |

A message that doesn't reach the game gets a reaction and, since 1.34.3, a short reply saying why
(an unlinked name, or a server that isn't running), at most once every 10 minutes for each person.
On a cluster node, the chat card says the setting lives on the master's card.

On a cluster, channel names start with the machine the server runs on (**#vader-minecraft-bedrock**,
**#captain-minecraft-java**), so servers with the same name on different machines can be told apart.
So each server has one channel in Discord: its status message from the server list at the top,
and its chat below. The channel can be read by the roles that open the server under **Discord
access** (else everyone in your Discord). Turning a server's chat off keeps the channel and its
history, but nobody can write there any more.

- **Java** chat is read from the server's log and Discord messages are sent with RCON. If RCON isn't
  set up yet, send one message from **Live Chat** first: the panel sets it up there (that restarts
  the server once); the chat bridge never restarts a server.
- **Bedrock** needs the chat relay pack, because Bedrock doesn't write chat to its log: Live Chat →
  **Set up chat**, then restart. It also turns on `content-log-console-output-enabled` in
  `server.properties`, which Bedrock needs before the pack's chat lines reach its log, and the chat
  card warns when a bridged Bedrock server has no pack yet.
- **Both ways** needs **Message Content Intent**: in the Discord Developer Portal, your application
  → **Bot** → turn it on, then save the card again. Without it chat still goes from Minecraft to
  Discord, and the card says so.
- The bot needs **Manage Channels** and **Add Reactions**: use **add the bot again** in the card.

Mentions never ping anyone, links don't unfurl, and nothing typed in Discord can become a command:
the text is always data inside a `tellraw`. Lines are sent together at most every 1.5 seconds per
channel; a flood is cut short with *…and 12 more lines (see Live Chat)*. From Discord, each person
may send one message every 2 seconds and a channel 20 in 10 seconds (⏳). A stopped or sleeping
server gets 💤 instead. Chat itself is never stored or logged by the panel. On a cluster the
master's bot handles every node's servers.

### Commands from Discord *(1.35)*

`/mc` lets chosen people change a server from Discord without the panel: a game rule, the
difficulty, the time or weather, a player's game mode, kick, the whitelist, and op if you allow it.
There's no free-text console: each value is picked from a list or checked, and the panel builds the
command. Panel Settings → **Discord** → **Commands from Discord**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-commands.png"><img src="images/discord-commands.png" alt="Commands from Discord in Panel Settings: Every server with the world and player commands ticked and op off, creative-lab with its own list (keepInventory and mobGriefing, Creative allowed), a Moderators role row and an audit channel"></picture>

**Which server.** In a server's own channel (its chat channel, or the one the server list made for it) leave **server** empty: `/mc` runs on that channel's server, the list offers only that server, and naming another one is refused. In the general or an admin channel, or one shared by several servers, you pick the server.

**Which commands each server allows.** The **Every server** row holds the defaults; any server can
have **Its own**:

- **Commands from Discord** on or off (off until you turn it on).
- A tick per command. World (`gamerule`, `difficulty`, `time`, `weather`) and Players
  (`gamemode`, `kick`, `whitelist`) are ticked; `op` and `deop` aren't.
- **Game rules allowed**: empty for all, or a list such as `keepInventory, mobGriefing` for an event
  server (old and new names both match, so `keep_inventory` counts too).
- **Game modes**: Survival and Adventure are ticked; tick Creative and Spectator on a creative
  server.
- **Allow op from Discord** (off).

**Who may run them.** Both have to agree: the server allows the command, and the person may run it.

| Who | World | Players | Ops |
|---|---|---|---|
| Discord linked to a panel account with **Console & chat** on the server | ✓ | | |
| … with **Players** | | ✓ (and Creative) | |
| … a panel admin | ✓ | ✓ | ✓ where op is allowed |
| A **Discord role** row you add (every server or chosen ones) | if ticked | if ticked | if ticked, where op is allowed |
| Roles that give permissions under **Sign in with Discord** | like a panel account | like a panel account | never |
| Discord server admins, with none of the above | nothing | nothing | nothing |

**Op is everything in game**, so besides **Allow op** and an Ops grant: the person presses
**Confirm** within a minute, nobody can op the Minecraft name linked to their own Discord (unless
they're a panel admin), and a server with `online-mode=false` refuses it. At most 3 op changes an
hour per person. Bedrock's **visitor** role isn't offered: Bedrock reads it only at start, so set it
on the server's Players tab.

Answers are private. Each person can run 10 commands a minute, each server takes 30. A stopped
server answers that it isn't running. Every command, run or refused, is written to the panel's log
(`discord:NAME (id) ran gamemode adventure Steve on minecraft-java`), and to an **audit channel**
if you pick one. Java servers need RCON, which Live Chat sets up the first time you send a message.

## 18. Clusters

Running RedstonePanel on several machines? One panel can be the **master** of a cluster and
manage every **node's** game servers. In the master's sidebar, each node's servers are listed
under the node's name (🌐), and opening one gives you every tab, just like a server on the
master. The **🌐 Cluster** page shows every panel at once, with start, stop, restart and **Open**
for each server, and each panel's CPU, memory and free disk. The master's dashboard has a card
per panel.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster.png"><img src="images/cluster.png" alt="The Cluster page"></picture>

**A node's server, opened on the master.** The header says which machine it's on
(🌐 Creative Lab), and every tab works as it does on the master: changes go through the master
to the node.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/node-server.png"><img src="images/node-server.png" alt="A node&#x27;s Fabric server opened from the master"></picture>

**Setting up a cluster**

1. On the master: **Settings → Cluster → Make this panel a master**, give the cluster a name,
   and click **Create cluster**. The panel restarts on HTTPS (port 8443).
2. On the master: make a **join code**. Codes work once and expire after an hour. Or click
   **Find panels on your network** *(1.16.13)*: the master lists the other RedstonePanels on its
   local networks (it asks each address on ports 8443 and 8080), says which are already in a
   cluster, and **Add to cluster** makes the code and links to the panel to paste it into.

   <picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster-find.png"><img src="images/cluster-find.png" alt="Find panels on your network"></picture>
3. On each node: paste the code under **Settings → Cluster → Join a cluster**, and click
   **Join**. Or run the command shown with the code: `sudo redstonepanel join '…'` on Linux, or
   `redstonepanel join …` in a command prompt opened as administrator on Windows.
4. Download the cluster CA from **Settings → Cluster** and install it on your devices once.

**A node on another network** *(1.29.1)*, like a VPS with its own public address: the master
reaches it by name, checked with the node's own certificate, and the node reaches the master only
while it joins. With the Cloudflare token set up (**Server names**):

1. On the master, under **Add a node**, open **A node on another network** and type the node's
   name (like `vps1.example.org`) and its public address. Use the master's **Cloudflare Tunnel**
   name as the address nodes use to reach the master (there's a link to fill it in), so the
   master needs no forwarded port. With Cloudflare Access on, turn it off while the node joins.
2. **Make a join code.** The master puts the name in Cloudflare right away, pointing at the node.
3. On the node: **Settings → Connection → HTTPS with my own certificate** for that name, let its
   HTTPS port (8443) in on its firewall (only from the master's public address, if you like), then
   join with the code.

The name becomes the node's host name under **Server names**, and follows the node's address from
then on. If the code is cancelled or expires unused, the name is removed.

**Or over a VPN.** If the two places are linked by a VPN, such as Tailscale (each machine gets a
`100.x` address) or a WireGuard site-to-site tunnel (built into pfSense), the node joins like one
at home: make the code with the master's VPN address (for example `https://100.101.1.2:8443`).
The master manages the node over the VPN, no panel port is open to the internet, and the node
needs no certificate of its own. Players still reach the node over the internet, so forward its
game ports on its own router; under **Server names**, the master finds out the node's public
address by itself. If the VPN sends all of the node's internet traffic through the master, choose
**Its own address, typed** for that node.

**Linux and Windows together** *(1.24)*: a cluster can mix Ubuntu, Debian, Raspberry Pi and
Windows machines, and any of them can be the master. Each member says which system it runs
(**Settings → Cluster** and the **🌐 Cluster** page show *Linux* or *Windows*). Everything above
works between them, including moves, copies and backup copies:

- **Java servers** move both ways as they are. A Forge or NeoForge server starts with the
  arguments file for the system it lands on.
- **Bedrock servers** get the new machine's own Bedrock program, of the version they ran when
  minecraft.net still offers it (else the newest), downloaded during the move; worlds, packs and
  settings come along, and the other system's program is removed.
- **File names Windows can't hold.** Linux allows names Windows refuses or reads differently:
  device names (`CON`, `NUL`, `COM1`, also as `con.txt`), a colon or `< > " | ? *`, a name ending
  in a dot or space, and two names that differ only in upper and lower case. Before a server
  moves or is copied to a Windows machine, the old machine checks its folder and the move is
  refused with the list, before anything is stopped. Rename or remove them (in **Files**) and
  try again. A Windows panel checks the same when it restores a backup or imports an archive.
- Both machines need RedstonePanel 1.24 or later for a Windows member; Linux members on 1.16 or
  later still move servers between themselves.
- **Firewall on Windows.** A cluster member is reached on its HTTPS port (8443 unless you
  changed it). The panel opens it in Windows Defender Firewall when the PC creates or joins a
  cluster (from 1.24.1). Players' game ports are opened for each server as usual.

**Creating a server on a node:** in **New Server**, pick the node under **Where**. A template
you choose is copied to the node first, ports are picked on the node, and if the node doesn't have
the Java that Minecraft version needs, you're asked to install it there. **Save as Template** on a
node's server adds the template to the master's list.

**Moving a server to another machine** *(1.16)*: on the **🌐 Cluster** page, admins have
**Move…** and **Copy…** next to every server. Choose where it goes:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster-move.png"><img src="images/cluster-move.png" alt="Moving a server to another cluster member"></picture>

A move stops the server, packs its whole folder (world, server software, mods and settings),
streams it through the master to the other machine, where every byte is checked, and starts it
there. It keeps its name and ports when they're free on the new machine; if not, it gets others
and the window tells you which. The Java it needs is installed there, and its memory, backup and
restart schedules and Phantom come along. A progress bar follows the copy, and both consoles log
each step (`[MOVE] …`).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster-moved.png"><img src="images/cluster-moved.png" alt="A finished move, with the old copy still kept"></picture>

The old machine keeps the files as a removed server marked **moved to …**. Check the server on
its new machine, then click **Delete the old copy** (or 🗑 next to it in **New Server → Removed
servers** with that machine chosen under **Where**). Until then you can restore it there like any
removed server. If anything fails along the way, the new copy is removed and the server starts
again where it was. While a move runs, the server can't be started on the old machine.

**Copy…** works the same way without stopping the server (its world is saved first, as backups
do) and without removing anything. Copying to the same machine always gives the copy a new name;
you choose whether to start it. Schedules and Phantom stay with the original.

Both machines need RedstonePanel 1.16 or later. Older backups and the player history stay on the
old machine.

**Pre-copy while it runs** *(1.16.13)*: for a big world, tick this in the **Move** window. The
folder is copied to the other machine while players stay on, then the server stops and only the
files that changed since are copied and checked. The server is down for seconds instead of
minutes, and the window says how long it was down. Both machines need RedstonePanel 1.16.13 or
later for this.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster-precopy.png"><img src="images/cluster-precopy.png" alt="Moving a server with a pre-copy"></picture>

**Templates between machines:** in the template manager, **Copy to node** sends one of the
master's templates to a node. Templates a node made on its own panel are listed under its name,
with **Copy to this panel**.

### Accounts in a cluster

Each panel keeps **its own accounts**. Joining a cluster doesn't copy, share or sync them, on
Linux or Windows:

- **You manage the cluster from the master, with the master's accounts.** Sign in there with a
  panel account, or with a system account the master accepts (on Linux, in **sudo** or
  **redstonepanel**; on Windows, in **Administrators** or **RedstonePanel**). A Windows account
  can't sign in to a Linux master, and a Linux account can't sign in to a Windows master: only
  the machine an account belongs to can check its password.
- **Admins on the master manage the whole cluster:** every server on every node, moves and
  copies, backup copies, templates and the cluster's settings. They need no account on the
  nodes; a node trusts its master through the cluster certificate.
- **User accounts on the master** get only what you tick for them under **Users → Servers**,
  and that includes node servers (the master keeps those ticks too; see
  [What a helper may do](#what-a-helper-may-do)). Moving servers and choosing backup copies stay
  with admins.
- **Every change is logged with the master user's name**, on the master and on the node, e.g.
  `[CLUSTER] alex@Main: start minecraft-java on Garage`.
- **A node's own accounts keep working on the node.** Signing in at a node's own address shows
  only that machine, as a standalone panel would. The master can never change a node's users,
  settings or HTTPS, or erase a server's files.
- **Open dashboard, signed in (1.25).** On the master's Cluster page, an admin's
  **Open dashboard ↗** on a node opens that node's own panel in a new tab, already signed in as
  `you@<master>` with the admin role, so you can reach its Users, Settings and **Update now**
  without an account there. The master gets a one-use link from the node that works for a
  minute. The sign-in has no account on the node, so it can't change a password or two-factor
  there, and it ends when the node leaves the cluster or gets a new master. Each node decides:
  **Settings → Cluster → Let the master's admins sign in here** (on by default) on the node.
  Both panels log it.
- **Updating nodes from the master (1.35.2).** Under **Cluster** on the master's dashboard, each
  node's card says **⬆ 1.35.2 available** or **✓ Up to date**, from the node's own update check.
  Admins get **Check for updates** and **Update now** there, which do exactly what they do on the
  node's own dashboard: Linux nodes keep their game servers running, and on a Windows node the
  panel asks first, because its Minecraft servers restart while the installer runs. A node older
  than 1.35.2 can't take an update from the master: its card's **Update ↗** opens its own
  dashboard (signed in, where the node allows it) so you can press **Update now** there, once.
- **So:** give each person one account, on the master. Keep a working admin on every node too
  (the one made at install is enough), for when the master is down.

**Certificates:** the master renews the nodes' certificates, and its own, 30 days before they
expire. A master on the internet can serve its own certificate (certbot, or win-acme on Windows)
to browsers: **Settings →
Connection → HTTPS with my own certificate**. A node with its own public certificate can join too;
under **Settings → Cluster** it shows as checked with "the system's trust store".

**Settings → Cluster on the master** lists every node with its address, version and certificate,
how the master checks it (the cluster CA or the system's trust store), **Renew** and **Remove**,
plus join codes, the cluster backup and **Nightly backups**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/panel-settings.png"><img src="images/panel-settings.png" alt="Cluster settings on the master: the node list"></picture>

**Nightly backups** write an encrypted cluster backup after 3:00 every night to
`/var/lib/redstonepanel/cluster/backups/` (on Windows, `data\cluster\backups` in the panel's
folder) and keep the last 7. Turning them on asks for a
passphrase, which is stored on the master (readable only by root) so the backup can run
unattended; turning them off forgets it. Download one now and then and keep it off the master:
it's what lets `sudo redstonepanel cluster promote FILE` make another panel the master (Linux or
Windows: a backup made on one opens on the other).
Below them, **Connection** lets a master choose between the cluster's HTTPS and its own
certificate.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/panel-settings-1.png"><img src="images/panel-settings-1.png" alt="Nightly backups and the master&#x27;s HTTPS choices"></picture>

Each node keeps its own dashboard, and its game servers keep running if the master is down.
Download an encrypted **cluster backup** after adding or removing nodes, or turn on **Nightly
backups**, so another panel can take over if the master is lost. Details are in the
[README](../../README.md#clusters-several-servers-from-one-panel).

## 19. Command line

Everything below runs as root (`sudo`). `man redstonepanel` has the details.

| Command | What it does |
| --- | --- |
| `redstonepanel status` | Address, HTTPS and sign-in mode, panel users. |
| `redstonepanel add-user NAME [--role admin\|user]` | Create a panel account (asks for the password). |
| `redstonepanel set-name "NAME"` | Set the panel name (`""` = host name). |
| `redstonepanel reset-password NAME` | Set a panel account's new password (asks for it) and sign it out everywhere. |
| `redstonepanel token list` / `token create NAME --perms view,power [--servers a,b] [--days 90]` / `token revoke NAME` | Manage [API tokens](#api-tokens) for scripts and bots; `create` prints the token once. |
| `redstonepanel boot NAME on\|off` | Start a server when the machine starts, or not ([Start at boot](#start-at-boot)). |
| `redstonepanel sleep NAME on [MINUTES]\|off` | [Sleep mode](#sleep-mode): stop a server after MINUTES (15) with nobody on, and start it when a player joins. |
| `redstonepanel reset-security` | Back to plain HTTP on 8080 with sign-in required. |
| `redstonepanel reset-2fa NAME` | Turn off two-factor sign-in for an account that lost its phone and recovery codes. |
| `redstonepanel terminal on\|off` | Turn the [terminal](#terminal) on or off; off closes open terminals within a minute. |
| `redstonepanel removed` | List servers uninstalled with Keep World. |
| `redstonepanel restore NAME` | Restore a removed server. |
| `redstonepanel backup NAME` | Back up a server now. |
| `redstonepanel restart-server NAME` | Warn players, then restart a server (what its restart timer runs). |
| `redstonepanel map-draw NAME [--now]` | Draw a vanilla or Bedrock server's [world map](#world-map-130) (what its map timer runs; `--now` draws even when the world hasn't changed). |
| `redstonepanel offsite-copy NAME` | Copy a server's backups to its [backup storage](#backup-storage) now. |
| `redstonepanel offsite-key` | Show this panel's SSH public key for backup storage. |
| `redstonepanel check-updates` | Look for newer server versions and update the Bedrock servers set to update automatically (what the update timer runs every 6 hours). |
| `redstonepanel notify-test` | Send a test notification. |
| `redstonepanel ports` | The [Port check](#port-check) from the command line: which program holds each port, and the conflicts found (works while the panel is stopped). |
| `redstonepanel upgrade` | Update the redstonepanel package, as the **Update** button does. |
| `redstonepanel uninstall` | [Remove the panel safely](#removing-redstonepanel): choose what happens to each server first. |
| `redstonepanel cluster create "NAME"` | Make this panel a cluster master. |
| `redstonepanel cluster status` | Role, nodes and certificates. |
| `redstonepanel cluster join-code` | Make a join code (master). |
| `redstonepanel join 'CODE'` | Join a cluster. |
| `redstonepanel leave` | Leave the cluster. |
| `redstonepanel cluster backup FILE` / `cluster promote FILE` | Back up the cluster / make this panel the master from a backup. |
| `redstonepanel cluster nightly on\|off` | Nightly encrypted cluster backups on the master (keeps 7). |
| `redstonepanel cluster-https` | Turn cluster HTTPS back on after `reset-security`. |

Game servers are ordinary systemd services, so the usual tools work too:

```bash
systemctl status minecraft-java
journalctl -u minecraft-java -f
systemctl list-timers 'redstonepanel-backup@*'
```

## 20. Troubleshooting

Find your symptom below. Each answer says what to look at first and what fixes it. For
step-by-step setups from start to finish (home router, pfSense or OPNsense, a cluster, Cloudflare,
Discord and so on), see the [Setup guides](../wiki/Setup-Guides.md).

**Contents**

- [Three checks that answer most questions](#three-checks-that-answer-most-questions)
- [Getting into the panel](#getting-into-the-panel)
- [Installing and updating](#installing-and-updating)
- [Players can't connect](#players-cant-connect)
- [The router: forwards, UPnP, pfSense and OPNsense](#the-router-forwards-upnp-pfsense-and-opnsense)
- [Bedrock servers](#bedrock-servers)
- [Servers that crash or won't start](#servers-that-crash-or-wont-start)
- [Live Chat and chat in Discord](#live-chat-and-chat-in-discord)
- [Discord: bot, sign-in and whitelist](#discord-bot-sign-in-and-whitelist)
- [Clusters](#clusters-troubleshooting)
- [Cloudflare Tunnel and server names](#cloudflare-tunnel-and-server-names-troubleshooting)
- [Windows](#windows-troubleshooting)
- [Backups](#backups-troubleshooting)
- [Asking for help](#asking-for-help)
- [Where is everything?](#where-is-everything)

### Three checks that answer most questions

1. **Needs attention** on the dashboard. The panel lists what it found wrong (a port that is
   closed in the firewall, a held port, a failed backup, a crash, a server that needs a restart)
   with a button or the command that fixes it.
2. **Port forwarding → Port check** (admins). It compares every port a server needs with what is
   really using it on each machine, and names the other program. `sudo redstonepanel ports`
   prints the same list on the command line.
3. **The log.** The panel's activity log is `/var/log/redstonepanel/panel.log` (Windows:
   `logs\panel.log` in the panel's folder), and a Linux server's own log is
   `journalctl -u minecraft-NAME -n 100`. Lines starting `[DISCORD]`, `[CLUSTER]`, `[ROUTER]`,
   `[PORTS]` and `[JOIN]` say what each part did and why it refused.

Also keep **every panel in a cluster on the same version** (see [Clusters](#clusters-troubleshooting)).
The version is at the bottom of the sidebar.

### Getting into the panel

**I can't reach the panel after changing a setting.** Run this on the machine:

```bash
sudo redstonepanel reset-security
```

It switches the panel back to plain HTTP on port 8080 with sign-in required. If HTTPS is
turned on but its certificate can't be used, the panel starts on HTTP by itself and warns
admins in the sidebar.

**The browser says the connection isn't private.** HTTPS with the panel's own certificate is
self-signed, so the browser warns until you either accept it once, install the cluster CA
(**Settings → Cluster**), or give the panel a real certificate (**Settings → Connection**, or a
[Cloudflare Tunnel](#cloudflare-tunnel-set-up-by-the-panel-129) name).

**I lost the phone with my authenticator app.** Sign in with one of your recovery codes
instead of the app's code, then set two-factor up again under **👤 Account**. No codes left?
Another admin can **Reset two-factor** under **👥 Users**, or run this on the machine:

```bash
sudo redstonepanel reset-2fa NAME
```

**"Too many attempts."** Sign-in allows 5 wrong passwords or codes in 10 minutes. Wait, or
restart the panel (`sudo systemctl restart redstonepanel`).

**I forgot the only admin's password.** On the machine: `sudo redstonepanel add-user NAME --role admin`
makes a new admin (on Windows, in a command prompt opened as administrator). A Linux account in
the `sudo` group, or a Windows account in **Administrators**, can also sign in with its own
password.

**My Windows account won't sign in.** It must be in **Administrators** or a local group named
**RedstonePanel**, and the panel must be on that same PC (a Windows account can't sign in to a
Linux master, nor the other way round). A passwordless Microsoft account can't: sign in as
**admin** once and add [Windows Hello](#windows-hello-passkeys).

**A passkey stopped working.** Passkeys belong to the address they were made at. After you move
the panel to a new name (for example with the Cloudflare Tunnel), add the passkey again there.

**Sign in with Discord says the redirect is wrong.** The address under **Panel Settings → Sign in
with Discord → How to set it up** must be added exactly, under **OAuth2 → Redirects** in the Discord
Developer Portal, for the panel and for join pages, with the same `https://` and port you open the
panel at. See [Discord](#discord-bot-sign-in-and-whitelist) below.

### Installing and updating

**The installer refuses my system.** Ubuntu 24.04, 26.04, 26.10 and Debian 13 (also 64-bit
Raspberry Pi OS) are supported. Debian 12 and 32-bit systems are refused because their Python
is too old; the message says what to install instead. Ubuntu 25.04 and 25.10 still install, with
an end-of-life note.

**Bedrock is greyed out.** On a Raspberry Pi or any ARM64 machine Bedrock isn't available (its
server program only exists for x86-64). Add the **Bedrock players** bundle (Geyser) to a Java
server, or run the Bedrock server on an x86-64 node of the same cluster.

**An old Minecraft version won't start on my Pi or Debian machine.** Versions that need Java 8
or 11 need a Java the system doesn't package. The panel says so and offers Java 21, which some old
versions and modpacks can't use. Use a newer Minecraft version, or an x86-64 Ubuntu machine.

**Windows says "Windows protected your PC".** The installer isn't signed yet: choose **More info**,
then **Run anyway**. The release page lists the file's SHA-256 to check.

**After an update some servers say they need a restart.** The panel never restarts a game server
by itself when it updates. Restart each server when nobody is playing.

**An update (`apt` or Update now) failed.** Run `sudo apt update && sudo apt install redstonepanel`
on the machine to see the error. On Windows, run the newer installer by hand.

### Players can't connect

Work down this list; the first item that is wrong is usually the whole answer.

1. **Is the server really up?** Green in the sidebar, and **Overview** shows the port. A server
   that crashed on start shows its reason in **Last crash**.
2. **Which kind of player is it?**
   - *On your home network*: the machine's LAN address and the server's port, for example
     `192.168.1.20:25565`. If that fails, the problem is the machine's firewall or the server;
     skip the router.
   - *Outside your home*: your **public** address and the port the router forwards. This needs
     [router forwarding](#the-router-forwards-upnp-pfsense-and-opnsense).
   - *You, at home, using the public name*: many routers (pfSense never does it for forwards made
     with UPnP) don't loop the public address back inside. Use the LAN address at home, as the
     join page's **At home** line says. Test the outside from a phone on mobile data.
3. **The machine's firewall.** `sudo ufw status`: TCP for Java; UDP for classic Bedrock; for a
   NetherNet Bedrock server (1.26.50 and later) TCP on its port and UDP on its
   `server-udp-ports` and 7551. **Needs attention** lists any that are missing, with the command to
   open them.
4. **Another program holds the port** (a Docker container, a server started by hand, another
   panel, or WSL on Windows). **Port check** names it. **Move to a free port** moves the server,
   or stop the other program.
5. **Version.** Java players need the server's Minecraft version, or one the server accepts
   (Paper with ViaVersion, Geyser for Bedrock players on Java). Bedrock players must be on the
   server's Bedrock version (**Overview** shows it; a client newer than the server says
   "Outdated server", an older one "Outdated client").
6. **The whitelist (Bedrock: allowlist).** See below.
7. **Your provider** puts several homes behind one address (carrier-grade NAT). See below.

**"You are not white-listed on this server!"** (Java) The whitelist is on and the player isn't on
it. Add them under **Whitelist & Access**, or let [Whitelist by Discord](#whitelist-by-discord-128)
do it.

**Bedrock: the connection fails with a spyglass, or "unable to connect to world", and nothing is in
the log.** Check `allow-list` in **Configuration**. When it is **true** and `allowlist.json` is empty
(or the player isn't on it), the server turns everyone away. This is easy to miss, because
joining your own server then fails the same way as a closed port. Add the player under **Whitelist
& Access** (use their Xbox gamertag), or turn the allowlist off while testing. The dashboard's
**Security** card flags the opposite problem: a whitelist that is off.

**The join page or Discord shows an address that doesn't work.** The page only shows an address
you typed or one worked out from **Port forwarding**'s internet address. Open **Port forwarding**
and check **Your internet address**, and **Server address in Minecraft** on the page's settings
(add `:port` when your router shows another port outside).

**My provider's address starts with 100.64 to 100.127, or my router's WAN address is private
(192.168.x.x, 10.x.x.x).** Carrier-grade NAT (your provider shares one address between homes) or
double NAT (another router in front of yours). Port forwarding can't work behind either, however
the router is set. What does work:

- ask your provider for a public IPv4 address (often free or a small fee), or for **bridge mode**
  on their box if it is the one doing NAT (for double NAT: put the first router in bridge mode,
  or forward on both);
- run the game server on a **cluster node on a VPS** with a public address (see
  [Setting up a cluster](#18-clusters), *A node on another network*) and keep the master at home;
- a VPN into your home, such as Tailscale or WireGuard, for players you trust. Cloudflare Tunnel
  carries the panel and join pages only, never the game itself.

**Two servers want the same outside port.** One internet address can send each outside port to
only one machine. Turn on **Open on router** (it gives the second server another outside port),
give one server a different port in **Configuration**, or use a name-routing proxy and tick **A
proxy routes Java players by name** under **Server names**.

**A forward stopped working by itself.** The machine's LAN address probably changed. Give each
machine a fixed address (a DHCP reservation in the router), then fix the forward.

### The router: forwards, UPnP, pfSense and OPNsense

**Home routers** (the box from your provider, a TP-Link, Asus, Ubiquiti or similar) usually keep
a game's port the same on its way out, so a normal port forward, or **Open on router** with
UPnP turned on, is all Bedrock needs. **pfSense and OPNsense** are different: by default they
rewrite the *outgoing* port of traffic from your network, which breaks Bedrock's NetherNet
connection from the internet (players get as far as the trust prompt and then an error, or
"door"). Other firewalls and mesh systems can behave the same; if players outside fail only on
Bedrock while Java works, treat your router like pfSense. Carrier-grade NAT is a separate problem
no router setting fixes (see above).

**Open on router says the router didn't answer.**

1. UPnP must be on in the router. pfSense: Services → UPnP IGD & PCP (UPnP & NAT-PMP on older
   versions); OPNsense: install the `os-upnp` plugin and turn it on (Services → Universal Plug
   and Play). Many routers call it UPnP or NAT-PMP and have it off for security.
2. With pfSense or OPNsense, tick **Default deny** and add one ACL line per machine, which
   **How to set it up** writes for you, for example `allow 1024-65535 192.168.1.20/32 19132-25565`.
   A machine not in the list is refused, and the panel says so.
3. The machine must be on the router's LAN. A PC with several network adapters (VMware, Hyper-V,
   WSL, Docker or a VPN) used to search for the router through the wrong one; this is fixed in
   1.34.2, so update. On older versions turn the other adapter off while you press **Ask the
   router** once.
4. A second router or provider's box in front of yours (double NAT) doesn't pass UPnP: set up the
   forwards by hand on both, or bridge the first.

**Bedrock players from outside get as far as the trust prompt, then fail (pfSense, OPNsense).**
Two things are needed, once per machine that runs Bedrock servers:

1. **Outbound NAT with a static port.** pfSense: Firewall → NAT → **Outbound**, mode **Hybrid
   Outbound NAT**, add a rule: Interface **WAN**, Source the machine's address `/32` (or its
   network), Translation address **Interface address**, and tick **Static Port**. OPNsense:
   Firewall → NAT → **Outbound**, mode **Hybrid outbound NAT rule generation**, add the same rule
   with **Static-port** on. This keeps the gameplay port the same on the way out.
2. **`server-udp-ports` with your public address**: `PUBLIC_IP:outside:inside`, for example
   `203.0.113.7:19141:19141`. **Open on router** writes it and keeps the address current (the
   server then needs one restart, from the panel, each time the address changes). If you forward
   by hand, set it yourself in **Configuration**. A plain port, or only `outside:inside`, got
   players as far as the trust prompt and no further.

**I'm at home and can't join with the public name, but friends can.** NAT reflection: pfSense and
OPNsense don't loop UPnP-made forwards back inside. Join with the LAN address (the join page's **At
home** line shows it), or turn on NAT reflection for forwards you make by hand under Firewall →
Settings → Advanced.

**Check from here says "No answer".** It only works when the router loops connections back inside,
so it doesn't prove a forward is wrong. The real test is a phone on mobile data.

**The Port forwarding page lists my forwards as "its own router".** That machine is a node at
another place (a VPS, a friend's house); its forwards go on *its* router. **Nodes at other places**
shows the address the master uses for it.

### Bedrock servers

- **Which ports.** Bedrock 1.26.50 and later (NetherNet) needs TCP on the server port and UDP on
  `server-udp-ports`, with the outside and inside port the same. Older Bedrock, or `transport=raknet`,
  needs UDP on the server port. 7551 (LAN discovery) stays on the home network.
- **Each server needs its own UDP gameplay port** (`server-udp-ports`), so several run on one
  machine. The panel picks them; don't give two servers the same one.
- **Joining a new server from the friends/LAN list fails with a boat or an error.** A Bedrock client
  often refuses to join a new NetherNet server from its LAN list until it has joined once through
  **Servers → Add Server** with the address and port. After that, the LAN list works.
- **A Bedrock server won't start and the log never says "Accepting clients".** Something else holds
  its port. **Port check** names it. On a Windows PC a Linux copy of the server in WSL with
  mirrored networking can hold the port without showing in `netstat`; stop it there (see
  [Windows](#windows-troubleshooting)).
- **Allow list on but empty.** Everyone is refused, with the spyglass error. See [Players can't
  connect](#players-cant-connect).
- **Console shows no chat.** Bedrock doesn't write chat to its log; see
  [Live Chat and chat in Discord](#live-chat-and-chat-in-discord).
- **Bedrock on ARM64.** Not available; see [Installing and updating](#installing-and-updating).

### Servers that crash or won't start

**A server crashed or won't start.** Open it: the **Last crash** card on its **Overview** says
why, when the panel recognises the cause, and offers the fix (see [Last crash](#last-crash)).
If it found no known cause, the highlighted lines in its log are the place to look.

- **"Address already in use" or a bind error.** Another program or another server holds the port.
  **Port check** names it; **Move to a free port** fixes it. The panel refuses to start a server
  whose game port is held, with the reason, so it doesn't crash and restart in a loop.
- **A mod's port clashes** (Simple Voice Chat on UDP 24454 on two servers is the classic). The
  panel moves the second mod's port to the next free one in that mod's config (see
  [Mods and plugins that open their own port](#mods-and-plugins-that-open-their-own-port)); open
  the new port in your router.
- **Out of memory.** Raise the heap under **Maintenance → Memory and limits**, or lower it on a
  small machine (a Pi with 2 GB keeps 1 GB).
- **Wrong Java.** Each server uses the Java it needs; **Maintenance → Java** shows and changes it.
- **The disk is full.** The dashboard warns; delete old backups or worlds, or move a server to a
  node with space.

**Live Chat says RCON isn't answering.** The server is probably still starting; wait a moment.
Otherwise **Restart** it so it picks up its RCON settings.

### Live Chat and chat in Discord

**Live Chat on a Bedrock server shows nothing, or the chat card says "no pack yet".** Bedrock
doesn't write chat to its log. Two things are needed, and the panel does both: **Live Chat → Set up
chat** (installs the chat relay pack and turns on the world's Beta APIs experiment) and
`content-log-console-output-enabled=true` in `server.properties` (set automatically since 1.34).
Then **restart** the server and have someone say something. On Windows before 1.34.2, accented
characters in Bedrock chat showed garbled; update.

**Java chat to Discord works but Discord to the game doesn't.** The server needs RCON; send one
message from **Live Chat** first (the panel sets RCON up then and restarts the server once). In
Discord's Developer Portal turn on **Message Content Intent** (your application → **Bot**), then
save the card again.

**Someone typed in the channel and only got a 🔗.** **Only people who linked a Minecraft name may
talk** is ticked, and that person hasn't linked one. They link with `/minecraft java:NAME` or the
**Register** button. Untick the setting to let everyone talk. The panel log has a `[DISCORD]` line with the reason for every
message it dropped.

**Other reactions.** ⏳ sent too fast (one message every 2 seconds per person), 💤 the server is
stopped or asleep.

**I can't find the chat settings on a node.** They live only on the master's card: the master's
bot handles every node's servers. Open **Panel Settings → Discord** on the master.

**Chat to Discord stops working for servers on a node.** The master and the node must be on the
same version: before 1.34.1 a node refused its master's chat requests. Update the node.

**The bot can't make channels.** It needs **Manage Channels** and **Add Reactions**: use **add the
bot again** in the card.

### Discord: bot, sign-in and whitelist

- **"Discord refused the bot token."** The token was reset or pasted wrongly. Reset it in the
  Developer Portal (**Bot → Reset Token**) and paste the new one. The panel must reach
  `discord.com` and `gateway.discord.gg` on port 443.
- **/start isn't answering.** Tick your Discord server under **Answer in these Discord servers**
  (nothing answers until you do), and check that the person has an allowed role.
- **Sign in with Discord fails.** The Client ID and secret must be from the same application, and
  every redirect shown under **How to set it up** must be added in **OAuth2 → Redirects** exactly.
- **Roles don't update.** Turn on **Server Members Intent** in the Developer Portal and tick the
  box in the panel; without it the panel reads linked people's roles every 5 minutes.
- **The bot can't give a role or make an invite.** Add the bot again with the link under **How to
  set it up**, and in Discord drag the bot's role **above** the roles it gives.
- **A name couldn't be linked.** Java names are checked with Mojang (a Mojang rate limit shows as a
  temporary failure: try again in a minute). A name belongs to one Discord account only.

### Clusters (troubleshooting)


- **Keep every member on the same version.** A newer master can ask a node for something an older
  node doesn't have (chat for a node's servers and listing a node's servers are examples that
  were fixed in 1.34.1 and 1.34.2). Update the master and then each node. The **🌐 Cluster** page
  shows each member's version.
- **A node shows offline or "can't be reached".** The master reaches nodes on their HTTPS port
  (8443). Check the node is up, its firewall allows 8443 from the master (the panel opens it on
  Linux with ufw and on Windows Defender Firewall), and the node's address hasn't changed (give it
  a fixed address). Game servers on a node keep running when the master is down.
- **The server list is slow or a node times out.** Fixed in 1.34.2: update the master.
- **The join code is refused.** A code works once and expires after an hour. Make a new one on the
  master, and paste it whole.
- **"Certificate" errors when a node joins or renews.** Check the clocks on both machines (a wrong
  date makes a certificate look not yet valid or expired), and that the master's address in the
  code is reachable from the node.
- **A node on another network.** The node must reach the master only while joining; the master must
  reach the node by name on 8443 with the node's own certificate. See *A node on another network*
  in [Clusters](#18-clusters).
- **My account can't sign in to a node.** Accounts are per panel. Manage everything from the master,
  or use **Open dashboard ↗** (the node's setting **Let the master's admins sign in here** must be
  on).
- **A server can't move because of file names.** Moving to Windows refuses names Windows can't hold;
  the window lists them. Rename them in **Files**.
- **The master is lost.** `sudo redstonepanel cluster promote FILE` on another panel with the last
  cluster backup (turn on **Nightly backups**).

### Cloudflare Tunnel and server names (troubleshooting)


- **The tunnel can't be made or changed.** The token needs two policies, one for the **account**
  (Cloudflare One Connector: cloudflared: Edit) and one for the **domain** (Zone: Read, DNS: Edit).
  A token with only a zone policy can't make tunnels. See *Making the API token*.
- **cloudflared's service doesn't start.** The machine can't reach Cloudflare on outgoing port
  **7844**. Open it in your firewall; the panel removes the half-made tunnel for you.
- **A name is refused and shows in red.** It already points somewhere the panel didn't make. Remove
  or rename that record in Cloudflare; the panel never takes over other records.
- **Game servers aren't reachable through the tunnel.** A tunnel carries web pages only: forward
  the game ports on your router as usual. The game name must be **DNS only** (grey cloud).
- **Bedrock players can't use the name.** Bedrock doesn't read SRV records: they type the name and
  the port.
- **Behind carrier-grade or double NAT.** Names can't help; see above.
- **Join links show the wrong address.** The tunnel's names win over addresses typed elsewhere; see
  **Set by Cloudflare Tunnel** on **Join pages** and **Sign in with Discord**.
- **Passkeys stopped working** after the panel got a new name: add them again there.

### Windows (troubleshooting)


- **A server won't start and Port check says nothing holds its port.** On Windows with WSL in
  mirrored networking, a Linux server in WSL can hold a port invisibly (`netstat` shows nothing).
  The panel's bind test finds it; stop that server in WSL
  (`sudo systemctl disable --now minecraft-NAME`).
- **A port is in a range Hyper-V, WSL or Docker Desktop reserved.** **Needs attention** says so.
  Move the server to another port (**Move to a free port**).
- **The PC sleeps and the server stops.** Set the PC to never sleep while plugged in; the panel
  warns about this and about Windows Update waiting to restart it. On some PCs the screen turning
  off pauses everything (Modern Standby): turn the screen-off timer off too and turn off the
  network adapter's power saving.
- **Game ports are closed.** Rules are in the **RedstonePanel** group in Windows Defender
  Firewall; **Needs attention** lists missing ones.
- **A virtual adapter breaks UPnP or finding the router.** Update to 1.34.2.
- **The terminal doesn't exist.** It is Linux-only by design: open a command prompt on the PC.
- **No first-sign-in page opened.** Open `first-sign-in.txt` in the panel's folder (as an
  administrator) for the first password.

### Backups (troubleshooting)


**A backup says it was copied live.** That Java server has no RCON yet. Open its **Live Chat**
tab once; the panel sets RCON up and later backups are consistent.

- **A backup copy on another member failed.** It is in **Needs attention**; check that member is up
  and has free disk.
- **Off-site backups fail.** Check the storage's address and keys under **Backup storage**, and that
  the machine can reach it.

### Asking for help

When something doesn't fit anything above, collect:

```bash
dpkg -s redstonepanel | grep Version
sudo redstonepanel status
sudo redstonepanel ports
sudo tail -n 200 /var/log/redstonepanel/panel.log
journalctl -u minecraft-NAME -n 100 --no-pager
```

(Windows: the version is in the sidebar; the log is `logs\panel.log` in the panel's folder.) Remove
tokens, passwords and public addresses you don't want to share, then ask in the
[RedstonePanel Discord](https://discord.gg/B5YkQm3zaX) or open an issue on GitHub. Security problems
go to [SECURITY.md](../../SECURITY.md), never to a public issue.

### Where is everything?

| What | Where |
| --- | --- |
| Game servers | `/opt/minecraft-*` |
| Backups | `/var/backups/redstonepanel/<server>/` |
| Notification webhook (root only) | `/var/lib/redstonepanel/notifications.json` |
| Panel settings, accounts, templates | `/var/lib/redstonepanel` |
| Activity log | `/var/log/redstonepanel/panel.log` |
| Panel service | `systemctl status redstonepanel` |

## Screenshot gallery

Every screenshot in this manual, in the theme you pick:

<details>
<summary>🌙 <b>Show every screenshot in the dark theme</b></summary>

<table>
<tr><td><img src="images/sign-in.png" width="280" alt="Sign-in page (dark theme)"><br>Sign-in page</td><td><img src="images/dashboard.png" width="280" alt="The dashboard on a cluster master (dark theme)"><br>The dashboard on a cluster master</td><td><img src="images/overview.png" width="280" alt="Dashboard with a Java server selected (dark theme)"><br>Dashboard with a Java server selected</td></tr>
<tr><td><img src="images/new-server.png" width="280" alt="New Server dialog (dark theme)"><br>New Server dialog</td><td><img src="images/overview-bedrock.png" width="280" alt="Bedrock server overview (dark theme)"><br>Bedrock server overview</td><td><img src="images/live-chat.png" width="280" alt="Live Chat (dark theme)"><br>Live Chat</td></tr>
<tr><td><img src="images/configuration.png" width="280" alt="Configuration, visual editor (dark theme)"><br>Configuration, visual editor</td><td><img src="images/configuration-filter.png" width="280" alt="Filtering properties (dark theme)"><br>Filtering properties</td><td><img src="images/configuration-raw.png" width="280" alt="Raw server.properties (dark theme)"><br>Raw server.properties</td></tr>
<tr><td><img src="images/player-roles.png" width="280" alt="Player roles (dark theme)"><br>Player roles</td><td><img src="images/maintenance.png" width="280" alt="Maintenance tab (dark theme)"><br>Maintenance tab</td><td><img src="images/backups.png" width="280" alt="Backups tab, Java server (dark theme)"><br>Backups tab, Java server</td></tr>
<tr><td><img src="images/backups-bedrock.png" width="280" alt="Backups tab, Bedrock server (dark theme)"><br>Backups tab, Bedrock server</td><td><img src="images/scheduled-restarts.png" width="280" alt="Scheduled restarts (dark theme)"><br>Scheduled restarts</td><td><img src="images/world.png" width="280" alt="World & Maps (dark theme)"><br>World & Maps</td></tr>
<tr><td><img src="images/files.png" width="280" alt="Files tab (dark theme)"><br>Files tab</td><td><img src="images/file-editor.png" width="280" alt="Editing a plugin's config.yml (dark theme)"><br>Editing a plugin's config.yml</td><td><img src="images/mods.png" width="280" alt="Mods tab on a Fabric server (dark theme)"><br>Mods tab on a Fabric server</td></tr>
<tr><td><img src="images/plugins.png" width="280" alt="Plugins tab on a Paper server (dark theme)"><br>Plugins tab on a Paper server</td><td><img src="images/addons-bedrock.png" width="280" alt="Add-ons tab on a Bedrock server (dark theme)"><br>Add-ons tab on a Bedrock server</td><td><img src="images/mods-details.png" width="280" alt="Details of a mod before installing it (dark theme)"><br>Details of a mod before installing it</td></tr>
<tr><td><img src="images/mods-catalog.png" width="280" alt="The mod catalog on a Fabric server (dark theme)"><br>The mod catalog on a Fabric server</td><td><img src="images/mods-browse.png" width="280" alt="Finding mods on Modrinth (dark theme)"><br>Finding mods on Modrinth</td><td><img src="images/plugins-hangar.png" width="280" alt="Plugins from Hangar on a Paper server (dark theme)"><br>Plugins from Hangar on a Paper server</td></tr>
<tr><td><img src="images/console.png" width="280" alt="Console (dark theme)"><br>Console</td><td><img src="images/templates.png" width="280" alt="Template manager (dark theme)"><br>Template manager</td><td><img src="images/users.png" width="280" alt="Panel users (dark theme)"><br>Panel users</td></tr>
<tr><td><img src="images/panel-settings.png" width="280" alt="Panel Settings: name, notifications and cluster (dark theme)"><br>Panel Settings: name, notifications and cluster</td><td><img src="images/panel-settings-1.png" width="280" alt="Panel Settings on a cluster master: connection and sign-in (dark theme)"><br>Panel Settings on a cluster master: connection and sign-in</td><td><img src="images/notifications.png" width="280" alt="Notification settings (dark theme)"><br>Notification settings</td></tr>
<tr><td><img src="images/cluster.png" width="280" alt="The Cluster page (dark theme)"><br>The Cluster page</td><td><img src="images/node-server.png" width="280" alt="A node's Fabric server opened from the master (dark theme)"><br>A node's Fabric server opened from the master</td><td><img src="images/cluster-move.png" width="280" alt="Moving a server to another cluster member (dark theme)"><br>Moving a server to another cluster member</td></tr>
<tr><td><img src="images/cluster-moved.png" width="280" alt="A finished move, with the old copy still kept (dark theme)"><br>A finished move, with the old copy still kept</td><td><img src="images/port-forwarding.png" width="280" alt="The Port forwarding page (dark theme)"><br>The Port forwarding page</td><td><img src="images/overview-crash.png" width="280" alt="The Last crash card (dark theme)"><br>The Last crash card</td></tr>
<tr><td><img src="images/world-map.png" width="280" alt="The world map on World & Maps (dark theme)"><br>The world map on World & Maps</td><td><img src="images/join-page-map.png" width="280" alt="A join page showing the world map (dark theme)"><br>A join page showing the world map</td><td><img src="images/world-library.png" width="280" alt="The World library page (dark theme)"><br>The World library page</td></tr>
<tr><td><img src="images/world-library-card.png" width="280" alt="The World library card on World & Maps (dark theme)"><br>The World library card on World & Maps</td><td></td><td></td></tr>
</table>

</details>
<details>
<summary>☀️ <b>Show every screenshot in the light theme</b></summary>

<table>
<tr><td><img src="images/light/sign-in.png" width="280" alt="Sign-in page (light theme)"><br>Sign-in page</td><td><img src="images/light/dashboard.png" width="280" alt="The dashboard on a cluster master (light theme)"><br>The dashboard on a cluster master</td><td><img src="images/light/overview.png" width="280" alt="Dashboard with a Java server selected (light theme)"><br>Dashboard with a Java server selected</td></tr>
<tr><td><img src="images/light/new-server.png" width="280" alt="New Server dialog (light theme)"><br>New Server dialog</td><td><img src="images/light/overview-bedrock.png" width="280" alt="Bedrock server overview (light theme)"><br>Bedrock server overview</td><td><img src="images/light/live-chat.png" width="280" alt="Live Chat (light theme)"><br>Live Chat</td></tr>
<tr><td><img src="images/light/configuration.png" width="280" alt="Configuration, visual editor (light theme)"><br>Configuration, visual editor</td><td><img src="images/light/configuration-filter.png" width="280" alt="Filtering properties (light theme)"><br>Filtering properties</td><td><img src="images/light/configuration-raw.png" width="280" alt="Raw server.properties (light theme)"><br>Raw server.properties</td></tr>
<tr><td><img src="images/light/player-roles.png" width="280" alt="Player roles (light theme)"><br>Player roles</td><td><img src="images/light/maintenance.png" width="280" alt="Maintenance tab (light theme)"><br>Maintenance tab</td><td><img src="images/light/backups.png" width="280" alt="Backups tab, Java server (light theme)"><br>Backups tab, Java server</td></tr>
<tr><td><img src="images/light/backups-bedrock.png" width="280" alt="Backups tab, Bedrock server (light theme)"><br>Backups tab, Bedrock server</td><td><img src="images/light/scheduled-restarts.png" width="280" alt="Scheduled restarts (light theme)"><br>Scheduled restarts</td><td><img src="images/light/world.png" width="280" alt="World & Maps (light theme)"><br>World & Maps</td></tr>
<tr><td><img src="images/light/files.png" width="280" alt="Files tab (light theme)"><br>Files tab</td><td><img src="images/light/file-editor.png" width="280" alt="Editing a plugin's config.yml (light theme)"><br>Editing a plugin's config.yml</td><td><img src="images/light/mods.png" width="280" alt="Mods tab on a Fabric server (light theme)"><br>Mods tab on a Fabric server</td></tr>
<tr><td><img src="images/light/plugins.png" width="280" alt="Plugins tab on a Paper server (light theme)"><br>Plugins tab on a Paper server</td><td><img src="images/light/addons-bedrock.png" width="280" alt="Add-ons tab on a Bedrock server (light theme)"><br>Add-ons tab on a Bedrock server</td><td><img src="images/light/mods-details.png" width="280" alt="Details of a mod before installing it (light theme)"><br>Details of a mod before installing it</td></tr>
<tr><td><img src="images/light/mods-catalog.png" width="280" alt="The mod catalog on a Fabric server (light theme)"><br>The mod catalog on a Fabric server</td><td><img src="images/light/mods-browse.png" width="280" alt="Finding mods on Modrinth (light theme)"><br>Finding mods on Modrinth</td><td><img src="images/light/plugins-hangar.png" width="280" alt="Plugins from Hangar on a Paper server (light theme)"><br>Plugins from Hangar on a Paper server</td></tr>
<tr><td><img src="images/light/console.png" width="280" alt="Console (light theme)"><br>Console</td><td><img src="images/light/templates.png" width="280" alt="Template manager (light theme)"><br>Template manager</td><td><img src="images/light/users.png" width="280" alt="Panel users (light theme)"><br>Panel users</td></tr>
<tr><td><img src="images/light/panel-settings.png" width="280" alt="Panel Settings: name, notifications and cluster (light theme)"><br>Panel Settings: name, notifications and cluster</td><td><img src="images/light/panel-settings-1.png" width="280" alt="Panel Settings on a cluster master: connection and sign-in (light theme)"><br>Panel Settings on a cluster master: connection and sign-in</td><td><img src="images/light/notifications.png" width="280" alt="Notification settings (light theme)"><br>Notification settings</td></tr>
<tr><td><img src="images/light/cluster.png" width="280" alt="The Cluster page (light theme)"><br>The Cluster page</td><td><img src="images/light/node-server.png" width="280" alt="A node's Fabric server opened from the master (light theme)"><br>A node's Fabric server opened from the master</td><td><img src="images/light/cluster-move.png" width="280" alt="Moving a server to another cluster member (light theme)"><br>Moving a server to another cluster member</td></tr>
<tr><td><img src="images/light/cluster-moved.png" width="280" alt="A finished move, with the old copy still kept (light theme)"><br>A finished move, with the old copy still kept</td><td><img src="images/light/port-forwarding.png" width="280" alt="The Port forwarding page (light theme)"><br>The Port forwarding page</td><td><img src="images/light/overview-crash.png" width="280" alt="The Last crash card (light theme)"><br>The Last crash card</td></tr>
<tr><td><img src="images/light/world-map.png" width="280" alt="The world map on World & Maps (light theme)"><br>The world map on World & Maps</td><td><img src="images/light/join-page-map.png" width="280" alt="A join page showing the world map (light theme)"><br>A join page showing the world map</td><td><img src="images/light/world-library.png" width="280" alt="The World library page (light theme)"><br>The World library page</td></tr>
<tr><td><img src="images/light/world-library-card.png" width="280" alt="The World library card on World & Maps (light theme)"><br>The World library card on World & Maps</td><td></td><td></td></tr>
</table>

</details>
