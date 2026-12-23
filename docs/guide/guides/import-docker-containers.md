# Import a Minecraft server from a Docker or Podman container

*New in 1.41.* For anyone who already runs a Minecraft server in a container, such as one made
from the popular `itzg/minecraft-server` image with Docker Compose, and wants RedstonePanel to run
it from now on.

**What you end up with:** a normal RedstonePanel server with the same world, settings, players
and port. The panel installed its own copy of the same server type and version, so updates,
Java, backups, the map and everything else work as for any other server. Your old container and
its data are kept, stopped, until you delete them yourself.

> Want to keep the container and have the panel start, stop and back it up where it is? That is
> **Manage in place**, below. Importing makes a copy and leaves the container alone;
> managing in place changes nothing about where the files are.

## Before you start

- The container's world must be in a **volume** or a **mounted folder** (for the itzg image, the
  one at `/data`). A world that only exists inside the container can't be found; add a volume, or
  copy the files out with `docker cp`, first.
- There must be room for a copy of its data in the panel's servers folder. The panel shows both
  sizes before it starts.
- The server type must be one the panel installs: Vanilla, Paper, Purpur, Fabric, Quilt, Forge or
  NeoForge. For a modpack image, the panel recognises an installed Forge, NeoForge or Fabric folder.
- Players are disconnected while it is copied: the container is stopped first so the world is
  saved and complete.

## Steps

1. Open **New server** (the **+** on the dashboard). On a cluster, pick the machine the container
   is on under **Where**.
2. Scroll to **Containers found on this computer**. Each Minecraft container is listed with its
   image, type and version, world, port, its volume or folder, and the Compose project it belongs
   to. Containers made by RedstonePanel itself aren't listed.

   <picture><source media="(prefers-color-scheme: light)" srcset="../images/light/containers-found.png"><img src="../images/containers-found.png" width="400" alt="New server's Containers found list: a container with Manage in place and Import buttons, one managed in place with Undo, and one already imported"></picture>
3. Click **Import…** on the one you want. The panel measures its data and shows the size and the
   free space.
4. On a Linux panel, pick how the imported server runs: **Service** (systemd, as usual), or in a
   **Docker** or **Podman** container of the panel's own (see
   [Choosing how a server runs](choosing-how-a-server-runs.md)). When the panel itself runs in
   Docker, it is always a Docker container.
5. Click **Import** and watch the steps:
   1. the container is stopped (it gets 90 seconds to save the world);
   2. its data is copied next to your other servers; links are copied as links, and a link that
      points out of the server's folder is left out;
   3. the panel downloads the same type and version with its own installer;
   4. the new server starts on the same port (the port the container published, so players use
      the same address);
   5. once it is up, the container's restart policy is set to `no`, so it doesn't come back after
      a reboot and take the port.
6. The new server appears on the dashboard, named after the container (a container called
   `survival` becomes `minecraft-survival`).

## If something goes wrong

The panel undoes everything by itself: the copy is removed and the container is started again if
it was running. The message says why, for example:

- *Its server type MOHIST isn't one the panel installs*: import a backup of its folder instead
  (**Import Existing**), and choose the type in Maintenance afterwards.
- *The panel can't tell which Minecraft version it runs*: set `VERSION` on the container (for
  example `1.21.4`), start it once, then import it.
- *It's part of a Docker Swarm service*, *run by Kubernetes*, or *started by the systemd unit ...*:
  something else would start it again; stop that first, or import a copy of its files.

## Afterwards

- **The old container** is stopped with restart policy `no`. It is listed under the found
  containers as imported. When you're happy with the new server, delete it yourself:
  `docker rm <name>`, and its volume with `docker volume rm <volume>`.
- **Docker Compose:** `docker compose up` would start the old container again (and it would fight
  the new server for the port). Take the service out of your `compose.yaml`, or run
  `docker compose down` in its folder. The panel never edits a Compose file.
- **Podman before 5.1** can't change a container's restart policy; the panel says so. The
  container stays stopped unless something starts it.
- **Settings from environment variables** (`MOTD`, `DIFFICULTY`, `OPS` and so on) were already
  written into `server.properties` and the other files by the image, so they come along. Change
  them in the panel from now on.
- **Mods and plugins the image downloaded by itself** (`MODRINTH_PROJECTS`, `PLUGINS` and the
  like) were copied, and are now kept up to date from the server's Mods and Plugins tabs.

## When the panel runs in Docker

The panel reads the container's volume through a short-lived helper container with no network.
On a Mac with the socket filter (`compose.mac.yaml`), only **volumes** can be read: the filter
refuses to mount folders of the machine. Move a bind-mounted world into a volume first, or run the
panel without the filter on Linux.

## Manage in place instead

**Manage in place**, next to **Import…**, keeps the container and its data where they are. Use it
when you want to keep your Compose file and image (for example the image's own mod-pack handling)
but have the panel run the rest. Linux panels only; Java servers only.

What happens:

1. The container's data folder (its volume's folder, or the folder you mounted) is mounted at
   `/opt/minecraft-<name>` too, so the panel's file manager, backups and world tools reach it.
   They work with the rights of the account that owns the files (user 1000 for the itzg image).
2. Its restart policy is noted and set to `no`.
3. A `minecraft-<name>` service starts the **same** container and attaches to it, and stops it with
   90 seconds to save. Start, Stop, scheduled restarts, opening hours, backups and Start at boot
   work as for any server. Players are disconnected for a moment while it is restarted under the
   panel.

What works differently:

- **Console and Live Chat** talk to the server over RCON at the container's own address (looked
  up on every connect), so RCON doesn't need to be published.
- **Update, server type, Java and memory flags** are the image's: the panel refuses them and
  says so. Change `TYPE` or `VERSION` where the container is defined and recreate it.
- **Settings the container's environment sets** (1.43): the itzg image writes some
  server.properties keys from its variables at every start (`MOTD`, `MODE`, `DIFFICULTY`,
  `MAX_PLAYERS`, `CUSTOM_SERVER_PROPERTIES` and the rest), so a change in the panel would be lost.
  The panel's properties editor shows those keys greyed out with the variable that sets them, and
  refuses to change them; change the variable where the container is defined and recreate it.
  With `OVERRIDE_SERVER_PROPERTIES=false` or `SKIP_SERVER_PROPERTIES=true` nothing is locked.
- **Memory and CPU limits** are set on the container (`docker update`). Compose's own values win
  again after `docker compose up`. The dashboard reads its memory and CPU from systemd, or from
  the container's own cgroup when Docker or Podman uses the cgroupfs driver (1.43).
- **Ports** the container publishes count as taken, so the panel never gives them to another server.
- **Firewall:** ufw doesn't apply to ports Docker publishes; Docker opens them itself.
- **Sleep mode** is refused while the image's own `ENABLE_AUTOPAUSE` or `ENABLE_AUTOSTOP` is on.
- **Moving** it to another machine: Undo, Import it, then move the normal server.
- **Docker Compose:** when `docker compose up` replaces the container with a new one that uses the
  same data folder, the panel attaches to the new one within two minutes and sets its restart
  policy to `no` again. If the container is gone and nothing replaced it, the panel log says it
  needs attention.

**Undo** (on the server's Maintenance tab under **Run as**, or in the found containers list), and
**Remove** on the server, hand it back: the panel's service and the extra mount go, the old restart
policy comes back, and the container is started again if it was running. Its data is never touched.

The panel says why when it can't manage one in place: its files belong to root or to a user ID with
no account on this machine, Docker remaps user IDs (`userns-remap`) or runs rootless, it is a
Bedrock server, or the panel itself runs in Docker. **Import** works for all of these.

## What isn't shown

Podman containers that a user started without `sudo` (rootless) belong to that user; the panel
runs as root and can't see them. The list says so when Podman is installed.

See also: [Create or import a server](../04-create-or-import-a-server.md) ·
[Run the panel in Docker](run-the-panel-in-docker.md)
