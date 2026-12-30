# Roadmap

What's being built now and what's planned after **1.43.0**, the latest release. Version numbers are targets, not promises, and your feedback
decides the order: tell us in the
[discussions](https://github.com/qrussell/redstonepanel/discussions) or on
[Discord](https://discord.gg/B5YkQm3zaX) what you'd use first.

The guiding rules stay the same: **protect people's worlds first**, use the system's own service manager rather than
reinventing it (systemd on Linux), and add no dependencies that aren't in Ubuntu's archive. The full working plan,
with the reasoning behind each item, is in [docs/design/roadmap.md](../design/roadmap.md).

## Next up

**The panel in your language (1.44, on main).** A language menu on the sign-in page and in the panel's
corner, Automatic by default (your browser's language), with **Spanish, Portuguese (Brazil),
German and French** first. The English text stays the key, so nothing in the panel has to be
rewritten, and each person's choice is kept in their own browser. Join pages, the Community page,
Discord messages and the manual stay in English for now; more languages come once someone offers
to check one.

**Docker and Podman, next steps.** 1.40 runs a Java server in its own container, 1.41 brings the
panel image, import and manage in place, 1.42 runs Bedrock servers in containers, and 1.43 adds
Docker Desktop on Windows panels and published ports for the panel image. Next:

- one Bedrock server per Windows PC in Docker Desktop (built, being tested);
- the Security card flags a container managed in place that is privileged or can reach Docker
  itself, since it can take over the machine (built, waiting for review);
- manage in place for Bedrock containers, and maps drawn as the container's own account;
- the panel image on Docker Hub, besides GitHub's registry.

[The plan](../design/docker.md).

Everything the panel does today, and all of the planned items in one list: [Features](Features.md).

## Recently shipped

One row per release, newest first. The full notes are in
[What's New](../guide/guides/whats-new.md) and the [release notes](https://github.com/qrussell/redstonepanel/releases).

| Version | Date | What it added |
| --- | --- | --- |
| 1.43.0 | 25 Dec | **Docker on Windows panels**: Java servers in Docker Desktop with their ports and firewall set up, the panel in Docker without host networking, greyed settings a managed container sets, and the shutdown shown in the console. |
| 1.42.0 | 22 Dec | **Bedrock servers in containers**: Run as Docker or Podman for Bedrock servers on Linux panels, with the console, Live Chat and Discord chat as before and a save on every stop. |
| 1.41.3 | 20 Dec | **An AI assistant skill and issue forms**: every release carries a skill that helps an AI assistant set up, troubleshoot and report issues, GitHub gets bug and feature forms, and Open on router names the UPnP access list when the router refuses this machine. |
| 1.41.2 | 18 Dec | **This machine on your network, and a server list that refreshes itself**: a panel in Docker is told this computer's and the router's addresses for Port forwarding, join pages and Open on router, and a node that comes back shows its servers without a reload. |
| 1.41.1 | 18 Dec | **Update now in Docker, New server follows Where, RCON from the start**: the panel image updates itself with one click, Run as, Install Docker and Containers found follow the machine picked, and new Java servers have RCON on their own port. |
| 1.41.0 | 17 Dec | **The panel in Docker, import and manage in place**: an official image for Mac, NAS and any Docker host, Minecraft containers imported into normal servers, or managed where they are with Undo. |
| 1.40.0 | 16 Dec | **Servers in Docker or Podman containers**: Run as Service, Docker or Podman per Java server, with Java from the image, Install Docker / Podman buttons and a guide to choosing. |
| 1.39.2 | 11 Dec | **Roll back on Windows, and Community tab fixes**: Roll back starts the server again, busy download sites are tried again, and the Community tab's style names, Save buttons and Summary address are tidied. |
| 1.39.1 | 11 Dec | **Windows servers that start again after an update**: an update no longer leaves `server.jar` unreadable by its server, and upgrading repairs servers it happened to. |
| 1.39.0 | 7 Dec | **Opening hours**: a server starts and stops by itself on the days and times you pick, warns players, and stays closed in between, with the hours on its join page and in Discord. |
| 1.38.8 | 7 Dec | **One-click sign-in from the Windows Start menu, and invite links on every Discord button**, each saying which role it gives, with default questions for new approval links. |
| 1.38.7 | 6 Dec | **Join pages that follow a re-joined node, and player names in Discord /mc** for node servers and general channels. |
| 1.38.6 | 6 Dec | **A Community header that fits long names, and one address for the Community page**, with ways to reach it and a Check it works button. |
| 1.38.5 | 5 Dec | **The manual catches up with the join pages list**: its Community header, the two Public pages settings and the Auto / Light / Dark button, with pictures. |
| 1.38.4 | 5 Dec | **Bedrock chat buttons, matching join pages, accessibility**: List players and Save world for Bedrock, the Community header on the join pages list, light and dark join pages, an Update now box that runs in the background, named fields, readable colours and Retry on failed loads. |
| 1.38.3 | 5 Dec | **A roomier sidebar**: a rail of buttons beside a server list with the whole height, Find a server, a phone menu with the servers first, and a layout choice, header and logo for the Community page. |
| 1.38.2 | 4 Dec | **Trust and look and feel**: weekly restore checks of each newest backup, `redstonepanel doctor`, an Activity list, the panel's own dialogs, keyboard-friendly pop-ups, Loading states. |
| 1.38.1 | 4 Dec | **Quick wins**: compressed and cached pages, a console and Live Chat that pause in a hidden tab, a steadier backup check, Public pages named the same everywhere. |
| 1.38.0 | 4 Dec | **Community page**: a public front page for your community (servers, Discord, rules, announcements), under **Public pages**; its own address through Cloudflare or HAProxy; a summary for a website of your own. |
| 1.37.0 | 4 Dec | **Help links**: a **? Help** link beside each section heading opens the matching manual page; the node cards show **Check for updates** as a quiet link. |
| 1.36.0 | 4 Dec | **Invite links**: each Discord invite has a type (Auto member, Approve by hand, Onboarding + approve, Join only), **Apply to join** with questions moderators approve or deny, Discord buttons on join pages, and **Send invite**. |
| 1.35.2 | 3 Dec | **Updates from the master**: each node's card shows whether a newer version is available, with **Check for updates** and **Update now**. |
| 1.35.1 | 3 Dec | **`/mc` in a server's own channel** runs on that channel's server, with no server to pick. |
| **1.35.0** | 3 Dec | **Commands from Discord.** `/mc` lets people you choose set a game rule, difficulty, time, weather, a game mode, kick, the whitelist and (only where you allow it) op, from Discord. Each server allows its own commands, who may use them follows the panel's permissions, and every command is logged. |
| 1.34.4 | 3 Dec | **Basics first in Panel Settings**: the first tab has only what the panel needs to host a server, and the advanced features are on other tabs, closed until opened. |
| 1.34.3 | 3 Dec | **Setup help**: an empty allow list is flagged, Discord says why a message was refused, and a pfSense or OPNsense router gets the Bedrock tip. |
| 1.34.2 | 3 Dec | **Nodes stay in the server list**: the listing is faster and a missed answer no longer drops a node, and Open on router works with several network adapters, and Discord chat reads properly in Bedrock on Windows. |
| 1.34.1 | 3 Dec | **Chat in Discord on cluster nodes** works in both directions. |
| **1.34.0** | 3 Dec | **Minecraft chat in Discord.** Each server's chat in its Discord channel, and with Both ways Discord's back into the game, on Java and Bedrock, with nothing installed on the server. Live Chat in the panel shares the conversation. On a cluster, channel names say which machine a server is on. |
| 1.33.4 | 2 Dec | **Open on router (UPnP)** forwards each machine's ports for you, with another outside port when one is taken; a proxy switch for Java names. |
| 1.33.3 | 2 Dec | **Bedrock chat reaches Live Chat** again, with a Set up chat button. |
| 1.33.2 | 2 Dec | **Join page addresses named clearly**: the page's web link and the address players type in Minecraft. |
| 1.33.1 | 1 Dec | **One join pages address**: the Cloudflare Tunnel's join name is the one every join link uses. |
| 1.33.0 | 1 Dec | **Security checks for each server**: whitelist, online-mode, RCON and Log4Shell, with Fix buttons and Accept risk. |
| 1.32.1 | 30 Nov | The master's name in the server list; Whitelist by Discord turns the whitelist on; Purge can delete backups. |
| 1.32.0 | 30 Nov | **Server list in Discord** and **Discord access**: one message per server, roles that decide who opens which server, `/servers`. |
| 1.31.0 | 30 Nov | **World library**: save, switch, upload and reuse worlds apart from any server. |
| 1.30.x | 30 Nov | **World map** for every server, in the panel and on join pages (1.30.1 fixes a false map alert). |
| 1.29.x | 28 to 30 Nov | **Cloudflare Tunnel** set up by the panel, server names, node dashboards; nodes at other places on Port forwarding; whole Bedrock backups. |
| 1.28.x | 28 Nov | **Sign in with Discord**, join pages by permission and **Whitelist by Discord**. |
| 1.27.0 | 27 Nov | **Discord `/start`**: start a server, or wake it from sleep mode, from Discord. |
| 1.26.0 | 26 Nov | **Sleep mode** (stop an empty server, start it when a player joins) and a Start button on join pages. |
| 1.25.0 | 26 Nov | **API tokens** for scripts and bots, **Start at boot**, and Open dashboard signed in on cluster nodes. |

Earlier releases, from 1.16 to 1.24, including the whole Windows version, are in [What's New](../guide/guides/whats-new.md).

## Ideas under consideration

Suggested after 1.15 and not scheduled yet. Each one fits the panel's rules; the ones marked ⭐
close the gaps people most often notice when choosing a panel.

| Idea | Why |
| --- | --- |
| **Whitelist kept in step across servers** from the cluster master. | Today each server's whitelist is changed on its own. |
| ~~**One-click sign-in from the Start menu**~~ *(released in 1.38.8, Windows)*: **RedstonePanel** in the Start menu opens the panel already signed in as the Windows account you're using, if it may use the panel. Only in a browser on that PC, one-use, two-factor still asked, and a switch to turn it off. [The plan](../design/start-menu-sign-in.md). | The owner is already signed in to the PC and types the same password again. |
| **Scheduled commands and announcements** (for example a daily message or `/save-all`). | Common on other panels, and a natural use of the same systemd timers as restarts. |
| ~~**World library**~~ *(released in 1.31)*: save a server's world to a library with a name and note, upload a world (`.zip` or `.mcworld`), load a saved world into a server or start a new server from it, switch a server between worlds, and keep a removed server's world. Library worlds are never pruned and can go to off-site backup storage. | Today a world belongs to one server: backups follow its schedule, and only the active world can be downloaded. |
| **World tools:** start a fresh world with a seed, pre-generate with Chunky from a button. | Uploading a world is part of the world library. |
| ~~**Server list in Discord**~~ *(released in 1.32)*: the panel's bot keeps a #servers channel with one message per server that has a join page (status, players, address, Join page link, Start and Register buttons), updated by itself. Members register their Java or Bedrock name right on a server's message to be whitelisted there, one name per server. Access by Discord role, with or without join pages: a **Member** role for every server, groups of servers (for example Ages 10-16 and Adults), a role per server, or a mix. Servers whose join page is for some Discord roles go in a channel only those roles can see. | Communities keep a #servers channel by hand, and it goes stale. |
| ~~**Security checks**~~ *(released in 1.33)*: each server's Overview gets a Security card that flags the whitelist (allowlist) off, online-mode off, a weak RCON password or RCON open in the firewall, the management server open beyond the machine and Log4Shell on old Java versions. How serious each one is depends on whether the server can be reached from the internet. **Fix** buttons turn the whitelist on (adding ops and recent players first), set a strong RCON password or close RCON's port; admins can **Accept risk** with a note, and it shows again if anything changes. Errors go to Needs attention and a webhook. | A server on the internet with its whitelist off, or RCON open with a tutorial's password, is the most common way small servers get griefed. |
| ~~**Discord two-way bridge**~~ *(released in 1.34)*: game chat to a Discord channel and back, Java and Bedrock, with nothing installed on the server. | Builds on the panel's own bot. |
| **Send invite for helpers** with the Players permission, on that server's own page. | Today only admins can send an invite. |
| **Windows on ARM.** | The Windows version runs on x86-64 PCs only. |
| ~~**Invite links and Send invite**~~ *(released in 1.36)*: each Discord invite gets a type: **Auto member** for friends, **Approve by hand** (a lobby until a moderator approves) or **Onboarding + approve** for a public post, or **Join only**. A join page can show a button for your Discord server, one for the server's own channel, or both, each picking one of these links (or a custom link), and **Send invite** opens your email app with the invite written. Public links can ask a few written questions first (**Apply to join**). | Communities want one public link that waits for approval and private links that let friends straight in. |

## Later, when someone asks for it

- A **CurseForge** browser in the panel, using your own CurseForge API key.
- Adopting a node over SSH (finding panels on the LAN shipped in 1.16.13).
- **Velocity** proxy support for networks across nodes.
- More languages, once someone offers to check one (1.44 brings Spanish, Portuguese, German and
  French; [translating](https://github.com/qrussell/redstonepanel/blob/main/docs/maintainers/translating.md)).

## Not planned, and why

| Idea | Why not |
| --- | --- |
| Requiring Docker, editing Compose files, or running any image | Containers stay optional. Portainer already manages Docker in general. |
| Flatpak | Flatpak is for sandboxed desktop apps, and the panel is a system service. The panel's Docker image covers systems where Flatpak is the usual way to install. |
| Load balancing or auto-migration | A Minecraft server is one stateful process; moving a server by choice (1.16) covers the real need. |
| Converting worlds between Java and Bedrock | Converters lose blocks and redstone behaviour. Geyser and Floodgate let Bedrock players join Java servers instead. |
| Downgrading a world to an older Minecraft version | Minecraft doesn't support it; 1.19 rolls back to the backup from before an update instead. |
| Multi-tenant hosting, billing or paid tiers | It's an MIT project with one developer, not a hosting business. |

## Earlier releases, in detail

<details>
<summary>Windows (1.21 to 1.24) and 1.25 to 1.29, as designed and built</summary>

### 1.21 to 1.24: RedstonePanel on Windows

A native Windows version with every feature of the Linux one: the same panel in your browser,
no Docker and no WSL. Each game server runs as an ordinary Windows service, schedules are Task
Scheduler tasks, and ports are opened in Windows Defender Firewall, so Windows' own tools
show everything the panel does. It arrives in four releases:

- **1.21: groundwork** *(released)*. The Linux panel is reorganised so one codebase can serve both systems.
  Nothing changes on screen.
- **1.22: Windows preview** *(released)*. An installer for Windows 11 and Windows Server 2022 or 2025, for
  one machine with Java servers: create, console, files, mods and plugins, backups, schedules,
  firewall, webhooks and two-factor sign-in. The first installer is unsigned, so Windows
  shows a warning; checksums are published with it.
- **1.23: everything on one machine** *(released)*. Bedrock servers with auto-update and Phantom, Quilt,
  Forge, NeoForge and modpacks, hard memory and CPU limits, crash explanations for Windows
  causes, off-site backups (SSH storage and S3), panel updates from the panel, signing in with
  a Windows account, and Needs attention notes for ports Hyper-V or WSL reserved, a PC set to
  sleep and a pending Windows Update restart. The terminal stays Linux-only by design: on
  Windows the owner is usually at that computer and can open a command prompt there. SFTP
  comes with 1.24.
- **1.23.1: port check** *(released)*. Finds port conflicts the panel can't prevent when it makes a server:
  another program on a server's port (named, with its process, path, command line, service or
  Docker container), servers edited by hand onto one port, mods the panel doesn't know, a server
  on the panel's own port and router forwards that don't match. It moves RCON, Query and mod
  ports by itself, offers **Move to a free port** for game ports, and refuses to start a server
  whose port another program holds. Linux and Windows.
- **1.23.2: removing the panel safely** *(released)*. **Panel Settings → Remove RedstonePanel** and
  `sudo redstonepanel uninstall` back up your servers and ask what happens to each one (stop it
  and keep its files, keep it running, or delete it) before removing the panel, so no server is
  left running with nothing to manage it by accident.
- **1.24: mixed clusters** *(released)*. Windows and Linux machines in one cluster, with either as the
  master, and servers and backup copies moving between them. Bedrock servers get the new
  machine's program; a move to Windows is refused, with the list, when the folder holds file
  names Windows can't (checked before anything stops). SFTP on Windows, and Let's Encrypt
  through win-acme (a renewed certificate is picked up by itself). Windows stops being a preview.
  Sign-in on Windows panels: Windows accounts and panel accounts, optional two-factor, and
  **Windows Hello** (face, fingerprint or PIN) through passkeys; the installer's Finish page
  opens a one-use link to choose the admin password, and `redstonepanel reset-password NAME`
  resets a forgotten one. Linux panels keep Linux accounts, panel accounts and two-factor.

A few things work differently on Windows and are documented: Windows accounts without a password can't sign in to the panel (panel accounts
can), and Windows 10 installs with an end-of-support note. Windows on ARM comes later.

### 1.25: an API for scripts and bots, and Start at boot *(released)*

- **API tokens** for scripts and bots (a Discord bot that starts a server, a script that backs
  one up): made in Panel Settings or with `redstonepanel token create`, limited to the servers
  and permissions you choose, never an admin, shown once, expiring, revocable, and logged under
  the token's name.
- **Start at boot**, per server, on the Maintenance tab: turn it off for a server you only play
  now and then and it stays stopped after a reboot until someone starts it. Works on Linux and
  Windows, and is kept through restores, reinstalls and moves to another node.
- **Open dashboard, signed in:** an admin on the master opens a node's own panel already signed
  in, without an account there. Each node can turn it off.

### 1.26: sleep mode, and Start on the join page *(released)*

- **Start when a player joins.** A server nobody is playing on stops after a time you choose,
  and the panel answers on its port instead ("Sleeping: join to start it"). When someone joins,
  it starts again and they join about 30 seconds later. For Java and Bedrock, per server, off by
  default, on Linux and Windows and on cluster nodes. A sleeping server doesn't start at boot:
  it goes to sleep instead.
- **Start the server from its join page.** An admin can let visitors of a server's public join
  page start it while it's stopped, with limits so nobody can start it over and over.

### 1.27: Discord /start *(released)*

- **Start a server from Discord.** People in your Discord type `/start`, pick a server, and the
  panel starts it (or wakes it from sleep mode), then says when it's online and where to join.
  The panel itself is the bot: paste a bot token in Panel Settings, choose the Discord servers
  and roles that may use it and the servers it may start. Nothing to forward, Linux and Windows.

### 1.28: Sign in with Discord, who can see a join page, and Whitelist by Discord *(released)*

- **Sign in with Discord** on the panel. Roles in your Discord server give people permissions on
  chosen servers, so giving someone the Mod role is all it takes. Free, in the core panel.
- **Join pages by permission.** Each join page can stay open to anyone, ask visitors to sign in
  (with a panel account or Discord), or go by permission: who may see how to join, who may
  **Start** the server and who may **Stop** it. A page can also require joining your Discord
  first and show its invite link. Discord is optional.
- **Whitelist by Discord.** Players link their Minecraft name in your Discord and the panel keeps
  each server's whitelist: per server for anyone in your Discord, by role, or after a moderator
  approves them. Trusted invites (your friends' link) skip approval; losing the role takes the
  name off again. Names you add by hand are never touched.

### 1.29: web addresses through Cloudflare Tunnel *(released)*

- **Cloudflare Tunnel, set up for you.** Paste a Cloudflare API token, pick your domain and names
  (like `panel.example.org` and `play.example.org`) and press **Set up a tunnel**: the panel
  installs cloudflared from Cloudflare's own source, makes the tunnel and sets up DNS itself, with
  no commands to run. No router forwards for the web pages and a real certificate. Already run
  cloudflared? The panel adds its names to your tunnel instead. **Remove the tunnel** takes it all
  away again. In a cluster the master
  serves every join page, so only the master needs a tunnel. Game ports still need port
  forwarding.
- **Server names on Cloudflare.** With the same token, give the machine one host name like
  `minecraft.example.org` (1.29.1): a DNS-only record to your public address, kept up to date
  when it changes, that every server on it shares with its port. A record you made yourself is
  used as it is. A VPS node gets its own host name, following its own address. Optionally, a server gets its own name too,
  with an SRV record for Java servers on other ports so players type just the name. Game ports
  are still forwarded on the router.
- **Node dashboards.** On a cluster master, give a node a name and its own panel opens from
  anywhere through the master's tunnel. The node itself is never published.
- **Panel Settings in tabs**, grouped by what they're for, with each card's state beside its
  title and **Find a setting** to search every tab.

</details>
