# Choosing how a server runs

From 1.40, every Java server on a Linux panel, and from 1.42 every Bedrock server too, can run in one of three ways: as a **service**
(the way every server has run so far), in a **Docker container**, or in a **Podman container**.
You choose under **New server → Advanced options → Run as**, and you can change it later on the
server's **Maintenance** tab. The choice is per server, so one machine can run all three side by
side.

**Contents**

1. [The three options at a glance](#1-the-three-options-at-a-glance)
2. [Service (default)](#2-service-default)
3. [Docker container](#3-docker-container)
4. [Podman container](#4-podman-container)
5. [Bedrock servers in a container](#5-bedrock-servers-in-a-container)
6. [Docker on a Windows panel](#6-docker-on-a-windows-panel)
7. [Docker or Podman?](#7-docker-or-podman)
8. [Mixing them on one machine and on a cluster](#8-mixing-them-on-one-machine-and-on-a-cluster)
9. [Installing Docker or Podman from the panel](#9-installing-docker-or-podman-from-the-panel)
10. [Switching a server](#10-switching-a-server)
11. [Troubleshooting](#11-troubleshooting)

---

> **The panel itself in Docker (1.41).** When the whole panel runs as a Docker image (on a Mac, a
> NAS, or any Linux), there is no choice: every server runs in its own Docker container. See
> [Run the panel in Docker](run-the-panel-in-docker.md).

## 1. The three options at a glance

| | Service (default) | Docker container | Podman container |
| --- | --- | --- | --- |
| What it is | The server is an ordinary system service, as in every release so far | The server runs inside a container that Docker manages | The server runs inside a container that the server's own service starts |
| Pick it when | You want the simplest setup | You want each server kept apart from the others and already use Docker | You want each server kept apart and use Podman (Fedora, RHEL, Silverblue, Bazzite) or prefer no background daemon |
| Isolation | None: a mod can read what the `minecraft` account can, including other servers' folders | Files: a mod sees only its own server's folder | Files, the same as Docker |
| Java | The machine's Java, installed by the panel | Comes with the container image; nothing to install | The same as Docker |
| Needs | Nothing extra | Docker installed and running (not the snap) | Podman (4.4 or later recommended) |
| Memory and CPU limits | As before | As before (the panel puts them on the container's slice) | As before (inside the service, like a normal server) |
| When the runtime upgrades | Not affected | Docker restarts, so the server restarts | Not affected until its service restarts |
| Switch back | | To Service at any time, same folder | To Service at any time, same folder |

Everything else is the same whichever you pick: the server's folder in `/opt` (or your servers
folder), its ports and firewall rules, backups, updates, mods and plugins, the console, live chat,
sleep mode, opening hours, world maps and moves between machines.

## 2. Service (default)

**What it is.** The server is a `minecraft-<name>.service` systemd unit that runs Java directly as
the `minecraft` account. This is how RedstonePanel has always worked. On Windows panels each server
is a Windows service, and a Java server can also run in Docker Desktop (section 6).

**When to pick it.** When you run your own servers for yourself and friends, and the mods you add
are ones you trust. It needs nothing extra and uses the least memory.

**What you need.** Nothing: the panel installs the Java each server needs (Panel Settings → Java).

**Stopping.** From 1.43 the panel sends a Java server's own `stop` over RCON before stopping it,
so the console shows the world being saved; without RCON it stops as before.

**Isolation.** Every server runs as the same `minecraft` account, so a mod or plugin on one server
can read and change the files of the others. If that worries you, pick a container.

## 3. Docker container

**What it is.** The server still has its own `minecraft-<name>.service`, but the service starts the
game inside a Docker container. The container is made from the official Eclipse Temurin Java image
(pinned to an exact version the panel was tested with), sees only that server's folder, and has no
extra privileges.

**When to pick it.** When you want each server walled off from the others (a modpack from someone
you don't know, a server you run for other people), or when you already use Docker on the machine.

**What you need.** Docker from your distribution (`docker.io` on Ubuntu and Debian), running. The
snap version of Docker isn't supported, because it can't reach `/opt`. The panel can install
Docker for you (section 8).

**What changes.**

- Java comes with the container image, so you don't install Java for this server. Creating or
  switching the server downloads the image (about 100 to 200 MB) once per Java version.
- The server uses the host's network, so its ports, the firewall, port forwarding and the port
  check work exactly as for a service.
- Map drawing, installers (Forge, NeoForge) and type changes run in the same image, so the machine
  doesn't need Java at all if all its servers are in containers.
- When Docker itself is upgraded or restarted, its containers stop, so the server restarts. The
  panel saves the world first, as it does for any stop.
- **Stopping shows in the console** (1.43). Before the container is stopped, the panel sends the
  server's own `stop` over RCON and waits up to 75 seconds, so the console and log show "Saving
  chunks" and "Stopping the server". Without RCON the container is stopped with a signal, which
  saves the world just the same but prints nothing.

## 4. Podman container

**What it is.** The same container as Docker, but started by the server's own service with
Podman. Podman has no background daemon: the container belongs to the service, and systemd sees
it like a normal server.

**When to pick it.** When you want the same isolation as Docker and your system uses Podman
(Fedora, RHEL, AlmaLinux, Rocky, Silverblue, Bazzite), or you prefer not to run Docker's daemon.

**What you need.** Podman from your distribution, 4.4 or later recommended (Ubuntu 24.04 has 4.9).
The panel can install it for you (section 8).

**What changes.** The same as Docker, except that upgrading Podman doesn't restart your servers:
the new version is used at each server's next start.

## 5. Bedrock servers in a container

From 1.42 a Bedrock server can run in a Docker or Podman container as well, chosen the same way
(New server → Advanced options → Run as, or Maintenance → Run as for a server you have). It gets
the same walls as a Java server: it sees only its own folder, runs as the `minecraft` account with
no extra privileges, and uses the host's network, so its UDP ports, the firewall and Open on router
work as for a service.

What's different from a Java server:

- **Bedrock comes from its folder, not the image.** The panel downloads Bedrock Dedicated Server
  into the server's folder exactly as for a service (Mojang doesn't allow it to be put in an
  image), and updates it there. The container only brings the Ubuntu system it needs, from the
  same pinned image the Java servers use; its Java isn't used.
- **The console works as before.** Bedrock has no RCON, so its console is held by `screen` on the
  machine, as for a service, around the container. Live Chat, commands, the allowlist, Discord chat
  and backups type into it as usual. `screen` must be installed (the panel's package recommends it).
- **The world is saved on every stop.** Bedrock loses unsaved play when it's simply killed, so the
  server's own service types Bedrock's `stop`, waits up to 75 seconds for it to save and quit, and
  only then stops the container. That happens whatever stops it: Stop, Restart, backups, updates,
  or the machine shutting down, even after RedstonePanel is removed.
- **x86-64 only.** Mojang makes Bedrock Dedicated Server for 64-bit Intel and AMD machines only, so
  a Raspberry Pi or ARM machine runs Java servers only, in a container or not.
- **Not yet in the panel image.** When the whole panel runs in Docker (a Mac, a NAS), it makes Java
  servers only for now.

## 6. Docker on a Windows panel

From 1.43 a Java or Bedrock server on a Windows panel can run in a Docker container too, using
[Docker Desktop](https://www.docker.com/products/docker-desktop/). It is the same Linux container
as on a Linux panel: the server sees only its own folder, runs without any extra privileges, and
a Java server's Java comes with the image. Podman isn't offered on Windows.

**Bedrock in Docker on Windows.** Docker Desktop runs Linux containers, so a Bedrock server in
Docker runs **Linux's** Bedrock Dedicated Server (`bedrock_server`), not Windows'
(`bedrock_server.exe`). The panel downloads the right one for you: when you make the server, when
you switch it under **Run as** (the same Bedrock version, if minecraft.net still has it; the world,
packs and settings stay) and when it updates Bedrock. Its ports are TCP and UDP on its game port,
the UDP ports in `server-udp-ports`, and UDP **7551**.

**One Bedrock server per PC in Docker.** Every Bedrock server takes players through UDP 7551 on
the PC itself, even when they join by address and port, and Docker Desktop can pass that port to
one container only. Tested with Bedrock 1.26.71: without 7551 a join ends in *Terracotta*; mapping
another PC port to it doesn't help; and a second Bedrock server beside the one in Docker quietly
gets another port, so joining it ends in *Door*. So the panel lets a Bedrock server run in Docker
only when it is the only Bedrock server on that Windows panel, and makes no other Bedrock server
beside it. Linux panels have no such limit (their containers use the machine's own network). For
several Bedrock servers, use services on Windows, or a Linux panel or node.

**What you need.**

1. Install Docker Desktop (it uses WSL 2), start it, and sign in to Windows as usual.
2. In Docker Desktop's **Settings → General**, turn on **Start Docker Desktop when you sign in**.
3. In RedstonePanel, pick **Docker container** under **Run as** (New server → Advanced options, or
   Maintenance → Run as for a server you have).

**How it works.** The server keeps its own Windows service (`minecraft-<name>`), so Start, Stop,
Restart, the console, backups, opening hours and Start at boot work as for any other server. The
service runs `docker run` and holds its console: Stop types `stop` into it and waits for the world
to save, as for a service. To make that work, the panel:

- adds the server's service account (`NT SERVICE\minecraft-<name>`) to Docker Desktop's
  **docker-users** group, which may use Docker;
- lets **docker-users** into the server's folder, because Docker Desktop opens the folder as the
  signed-in user;
- publishes the server's ports at every start, read from server.properties and the mods it knows
  (Java: game port, query port, voice chat, Geyser; Bedrock: its game port, TCP and UDP). RCON and web maps are published on this PC only
  (127.0.0.1). A port changed in the panel is used from the next start;
- adds a rule to the **Hyper-V firewall** for each port, besides the usual Windows Defender Firewall
  rule. With WSL's *mirrored* networking, the published ports pass that firewall too.

Switching a server back to **Service** takes the account out of docker-users and the folder rights
away again.

**What's different from a Windows service.**

- **Docker Desktop only runs while someone is signed in.** It is an app, not a Windows service, so
  after a reboot a Docker server starts once someone signs in to Windows (its service keeps trying
  every 20 seconds until then). For servers that must come up at boot with nobody signed in, keep
  them as services, or use a Linux machine.
- **Memory and CPU limits** (Maintenance → Memory and limits) don't reach the container yet. The
  dashboard shows the container's own memory and CPU use.
- **World maps** are drawn with the machine's Java, as for a service (the panel offers to install
  it). The map's web page is published on this PC only.
- **Files the server writes belong to the signed-in user** on NTFS. Nothing to do about it; the
  panel still reads and backs them up as usual.

## 7. Docker or Podman?

Both give the same isolation, run the same image and work the same way in the panel. The
difference is who looks after the container:

- **Docker** runs a background service (`docker.service`) that owns every container. Many people
  already have it for other things. Restarting or upgrading Docker restarts the servers.
- **Podman** has no background service. Each server's own service starts its container directly,
  so an upgrade or a problem with one container never touches the others.

If you already use one of them, pick that one. If you use neither, Podman is slightly simpler to
live with; Docker is the one more guides on the internet talk about.

## 8. Mixing them on one machine and on a cluster

**On one machine.** The choice is per server. A Linux machine can run some servers as services,
some in Docker and some in Podman at the same time, as long as it has Docker and Podman
installed. Each server keeps its own port and folder whichever way it runs.

**On a cluster.** Each master and node offers only what that machine has:

| Machine | Service | Docker | Podman |
| --- | --- | --- | --- |
| Linux panel (.deb) | Yes | When Docker is installed and running | When Podman is installed |
| Windows panel (MSI) | Yes | When Docker Desktop is installed and running (section 6; Bedrock from 1.43) | No |
| Node on RedstonePanel older than 1.40 | Yes | No (update the node) | No (update the node) |
| Bedrock servers on a node older than 1.42 | Yes | No (update the node) | No (update the node) |

A server moved to another machine keeps running in its container when the new machine has the
same runtime ready; otherwise it becomes a service there, and the move's log says so.

## 9. Installing Docker or Podman from the panel

When Docker or Podman is missing, admins see **Install Docker** and **Install Podman** buttons
under **Run as** (New server → Advanced options, and the Maintenance tab). The button installs
your distribution's own package with `apt` (`docker.io` or `podman`), never a script from the
internet, and starts Docker afterwards. The panel shows that it's installing, and the result goes
to the log. On a cluster the master's admins can do this for a node from the same place.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/new-server-run-as.png"><img src="../images/new-server-run-as.png" width="620" alt="New server's Advanced options: the Run as choice of Service, Docker or Podman, with the Install buttons"></picture>

The button isn't offered on Windows panels (install Docker Desktop yourself, see section 6), and refuses when the snap version of Docker is
installed (remove it first with `sudo snap remove docker`). Removing Docker or Podman is a
terminal job; don't remove a runtime that servers still use.

## 10. Switching a server

On the server's **Maintenance** tab, **Run as** shows how it runs now. Pick another option and
press **Switch**.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/run-as.png"><img src="../images/run-as.png" width="620" alt="The Maintenance tab's Run as card: how the server runs now, the choice and the Switch button"></picture>

The panel:

1. downloads the container image first, if needed (nothing changes if that fails),
2. stops the server (saving the world),
3. writes its new service and moves its memory and CPU limits along,
4. starts it again if it was running.

The folder, world, mods, backups and settings don't change, so you can switch back at any time.
Switching to **Service** uses the machine's Java again; the panel offers to install it if it's
missing. A Bedrock server needs no Java either way.

## 11. Troubleshooting

**"Docker isn't installed on this machine" / the option is greyed out.** Install it with the
button (section 9) or `sudo apt install docker.io`, then reopen New server.

**"Docker is installed but not running."** Start it: `sudo systemctl enable --now docker`.
On Windows, start Docker Desktop and turn on **Start Docker Desktop when you sign in**: it runs only
while someone is signed in.

**Windows: players can't reach a Docker server from the network, but the panel's console works.**
With WSL's mirrored networking, the Hyper-V firewall also has to let the port in. The panel adds
those rules (Windows 11 22H2 or newer); check them in PowerShell as administrator with
`Get-NetFirewallHyperVRule | Where-Object Name -like 'RedstonePanel*'`.

**Windows: "Access is denied" when a Docker server starts.** Docker Desktop couldn't open the
server's folder. Switch the server to Service and back to Docker container, which gives
**docker-users** its rights again, or run
`icacls "<server folder>" /grant "docker-users:(OI)(CI)M"` as administrator.

**"Docker from the snap store isn't supported."** Remove it (`sudo snap remove docker`) and install
the distribution's package instead.

**Creating or switching takes a while, or says it couldn't download the image.** The panel
downloads the Java image from Docker Hub the first time. Docker Hub limits anonymous downloads;
wait a few minutes and try again. Nothing is half made: the server keeps its previous setup.

**The server stopped and the Overview says it ran out of memory.** The container reached the
server's hard memory limit. Raise the limit or lower the heap in Maintenance → Memory and limits.

**`redstonepanel doctor` says a container's restart policy isn't `no`.** Something changed the
container by hand. Stop and start the server from the panel: the container is made again with the
right settings at every start.

**The panel log says a container was running without its service.** Docker started the container
on its own (for example someone ran `docker start`). The panel starts the server's service, which
stops that container cleanly and starts it again under the panel's control.

**A Bedrock server in a container doesn't take console commands.** Check that `screen` is
installed (`sudo apt install screen`), then restart the server: its console is a `screen` session
around the container, started with the server.

More: [Chapter 8: Maintenance](../08-maintenance.md), [Chapter 20: Troubleshooting](../20-troubleshooting.md).
