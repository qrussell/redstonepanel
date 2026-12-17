[← Guide home](README.md) · [‹ 3. The dashboard](03-the-dashboard.md) · [5. Overview ›](05-overview.md)

# 4. Create or import a server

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
3. Optionally pick a **Base Template** (see [Templates](14-templates.md#14-templates)) to start from saved
   settings.
4. On a cluster master, choose **Where**: this panel or one of its nodes. The Java line and
   ports then come from that machine. See [Clusters](18-clusters.md#18-clusters).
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
| **Run as** (Java, Linux, 1.40) | **Service** (the default), **Docker container** or **Podman container**: whether the server runs as an ordinary service or walled off in its own container, with Java from the container image. A choice is greyed out until that runtime is installed and running; admins get **Install Docker** / **Install Podman** buttons. See [Choosing how a server runs](guides/choosing-how-a-server-runs.md). |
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
[Off-site copies](09-backups.md#off-site-copies-ssh-or-s3-storage)), **From backup storage → Choose a
backup…** lists every backup there, from every panel that copies to it. Pick one and click
**Import from backup storage**: the copy is downloaded and checked, the server gets its old name
if it's free here, its server software is downloaded again, and it starts. Add the storage under
[Backup storage](17-panel-settings.md#backup-storage) first.

**A server in a Docker or Podman container** (admins, 1.42)

Minecraft containers on the machine that RedstonePanel didn't make, such as one from the
`itzg/minecraft-server` image, are listed under **Containers found on this computer** with their
image, type, version, port, volume and Compose project. **Import…** shows how much will be
copied and the free space; **Import** stops the container, copies its data into a normal server,
installs the same type and version with the panel's installer and starts it on the same port.
The container and its volume are kept, stopped with restart policy `no`. **Manage in place**
(1.43, Linux panels) keeps the container instead: the panel starts, stops and backs it up where it
is, the image keeps deciding its type and version, and **Undo** hands it back. Step by step:
[Import from a Docker or Podman container](guides/import-docker-containers.md).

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
[Restore a removed server](15-restore-a-removed-server.md#15-restore-a-removed-server).

---

[← Guide home](README.md) · [‹ 3. The dashboard](03-the-dashboard.md) · [5. Overview ›](05-overview.md)
