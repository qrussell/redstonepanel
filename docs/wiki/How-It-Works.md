# How RedstonePanel works

A plain description of the parts, so the guides make sense. For the pictures of what connects to
what, see [Architecture](Architecture.md). For the steps, see the
[guide](../guide/README.md).

## The panel and the game servers are separate

- **The panel** is a web page you open in a browser. It runs on one of your machines (Ubuntu,
  Debian, a Raspberry Pi, or a Windows PC) and manages Minecraft servers on that machine.
- **Every game server is a service of the operating system** (a systemd unit on Linux, a Windows
  service on Windows), running as its own limited account. If the panel is stopped, uninstalled or
  crashes, the servers keep running, and so do their scheduled backups and restarts.
- The panel makes, starts and stops the servers, changes their settings, backs them up and updates
  them. It uses what the system already provides (services, timers, the firewall) instead of
  inventing its own.

→ Details: [Chapter 1: Install](../guide/01-install.md), [Chapter 5: Overview](../guide/05-overview.md).

## Java and Bedrock side by side

Java servers (Vanilla, Paper, Purpur, Fabric, Quilt, NeoForge, Forge, or from a modpack) and Bedrock
servers run on the same machine, each with its own port. The panel picks free ports and opens them
in the machine's firewall. → [Create or import a server](../guide/04-create-or-import-a-server.md),
[Modded servers](../guide/guides/modded-servers.md).

## People and access

- **Admins** manage everything. **Helpers and users** get only the permissions an admin gives them,
  per server.
- Sign-in uses the machine's own accounts, panel accounts, passkeys, optional two-factor, and
  optionally Discord. A Discord role never makes anyone an admin.
→ [Sign in](../guide/02-sign-in.md), [Users](../guide/16-users.md).

## How players reach the servers

Three kinds of traffic, each with its own port: the **game**, the **panel**, and the **join pages**
(a public page per server that says how to join). A tunnel or proxy can carry web pages; **the game
itself needs a forwarded port or a VPN**. Which setup you need depends on who plays and what your
router allows. → [Which network setup is mine?](../guide/guides/network-setup.md),
[Architecture](Architecture.md).

## Keeping worlds safe

Backups come first. They are scheduled on the machine, can also be copied to another machine in a
cluster, and to an SSH server or S3 storage, and are checked when they're copied and restored. A
restore saves the world it replaces first. → [Backups and restore](../guide/guides/backups-and-restore.md).

## Several machines: clusters

One panel (the **master**) can manage servers on other machines (**nodes**), Linux and Windows
together, with every tab. Nodes never call the master or each other, so only the master needs to be reachable from outside. → [Adding nodes](../guide/guides/adding-nodes.md),
[Chapter 18: Clusters](../guide/18-clusters.md).

## Discord

The panel itself is the Discord bot: it connects out to Discord, so there is nothing to forward.
Each Discord feature (alerts, `/start`, sign-in, whitelist, server list, chat, commands) is optional.
→ [Discord guides](../guide/guides/discord-guides.md).

## What the panel keeps, and where

On Linux, its state is in `/var/lib/redstonepanel` (readable only by root), its log in
`/var/log/redstonepanel/panel.log`, servers in `/opt/minecraft-<name>`, and backups in
`/var/backups/redstonepanel/`. The main [README](../../README.md) lists them all and describes the
security model.

## Design rules

The panel protects worlds first, uses the operating system instead of replacing it, treats every
file or command feature as a security feature, adds no hard dependencies the distribution doesn't
carry, and builds what people ask for. → [Roadmap](Roadmap.md),
[design notes](../design/roadmap.md).
