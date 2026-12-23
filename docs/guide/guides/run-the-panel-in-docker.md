# Run the panel in Docker (Mac, NAS and more)

*RedstonePanel 1.41 and later.*

RedstonePanel is installed from a `.deb` on Ubuntu, Debian and Raspberry Pi OS, and from an
installer on Windows. Those stay the main way to run it. For everything else, the panel also
comes as a Docker image:

- **macOS**, with [Docker Desktop](https://www.docker.com/products/docker-desktop/) (4.34 or later) or [OrbStack](https://orbstack.dev/), on Intel and Apple silicon.
- **NAS boxes** with Docker (Synology, QNAP, TrueNAS SCALE, Unraid) and **Linux systems that
  can't take a `.deb`** (Fedora, Fedora Silverblue, Bazzite, Arch).
- Any Linux machine where you would rather keep everything in Docker.

In the image, **every server runs in its own Docker container**, next to the panel's own
container. The panel starts, stops, limits and backs up each one through Docker, so you get the
isolation described in [Choosing how a server runs](choosing-how-a-server-runs.md#3-docker-container)
without installing Java or anything else on the machine.

## Contents

1. [What you need](#1-what-you-need)
2. [On Linux (NAS, Fedora, any Linux)](#2-on-linux-nas-fedora-any-linux)
3. [On a Mac](#3-on-a-mac)
4. [The first sign-in](#4-the-first-sign-in)
5. [What is different from the installed panel](#5-what-is-different-from-the-installed-panel)
6. [Updating](#6-updating)
7. [Backups and where your files are](#7-backups-and-where-your-files-are)
8. [Joining a cluster](#8-joining-a-cluster)
9. [Security](#9-security)
10. [Troubleshooting](#10-troubleshooting)

## 1. What you need

- [Docker Engine](https://docs.docker.com/engine/install/) **26 or later** (the panel mounts each
  server's own folder out of its volume, which needs Docker 26), or
  [Docker Desktop](https://www.docker.com/products/docker-desktop/) **4.34 or later** with host
  networking turned on (see below), or [OrbStack](https://orbstack.dev/) on a Mac. From 1.43 the
  panel also runs without host networking, with its servers' ports published
  ([Without host networking](#without-host-networking-143)): that is how it runs on Docker
  Desktop for Windows.
  Podman works too, rootful, through its Docker-compatible socket: `sudo systemctl enable --now
  podman.socket`, then mount `/run/podman/podman.sock` at `/var/run/docker.sock` instead of
  Docker's. Tested with Podman 4.9 (Ubuntu 24.04) and 5.4 (Debian 13). Install Podman with its
  recommended packages (`catatonit` and `nftables` come with them). On Podman before 5.1 an imported
  container keeps its own restart policy. Rootless Podman isn't supported.
- A 64-bit PC (amd64) or ARM machine (arm64, Apple silicon included).
- Ports: **8080** for the panel (8443 once HTTPS is on) and **25565** and up for the servers.

## 2. On Linux (NAS, Fedora, any Linux)

Save [packaging/docker/compose.yaml](../../../packaging/docker/compose.yaml) in a folder and run:

```
docker compose up -d
docker logs redstonepanel
```

Or without Compose:

```
docker run -d --name redstonepanel --restart unless-stopped --network host \
  -e RP_SELF=redstonepanel -e TZ=Europe/London \
  -v redstonepanel:/var/lib/redstonepanel \
  -v /var/run/docker.sock:/var/run/docker.sock \
  ghcr.io/qrussell/redstonepanel:1
```

- `--network host` puts the panel and its servers on the machine's own network: players join at
  the machine's address, and sleep mode, the Port check and Open on router work as on an installed
  panel.
- `TZ` is your time zone: scheduled backups, restarts and opening hours run on its clock.
- The `redstonepanel` volume holds everything: settings, accounts, servers and backups.

## 3. On a Mac

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) (4.34 or later) or [OrbStack](https://orbstack.dev/).
2. Docker Desktop only: **Settings > Resources > Network > Enable host networking**, then
   **Apply & restart** (Docker's documentation says to sign in to Docker Desktop first).
   OrbStack has it on.
3. Save [packaging/docker/compose.mac.yaml](../../../packaging/docker/compose.mac.yaml), set your
   time zone in it (`TZ`), and run:

```
docker compose -f compose.mac.yaml up -d
docker logs redstonepanel
```

4. Open `http://localhost:8080`.

Players on your network join at your Mac's address (System Settings > Wi-Fi > Details > IP
address) and the server's port. The Mac's own firewall (System Settings > Network > Firewall)
must allow Docker to accept connections.

The Mac Compose file starts two containers: the panel, and a **socket filter** that stands between
the panel and Docker (see [Security](#9-security)).

**Your Mac's disk.** Docker Desktop keeps the panel's volume inside its own disk image (64 GB by
default, Settings > Resources > Advanced). Worlds and backups count against it, and you won't see
them in Finder: use the panel's file manager and backups, and set up
[off-site backups](backups-and-restore.md) so a copy lives somewhere else.

**Starting when the Mac starts.** Turn on **Start at login** in OrbStack (Settings > General), or
**Start Docker Desktop when you sign in to your computer** in Docker Desktop (Settings > General).
When it starts, the panel and the socket filter start with it (the Compose file gives both
`restart: unless-stopped`), and the panel starts the servers that have **Start at boot** on.
macOS starts OrbStack or Docker Desktop only once someone signs in, so for a Mac that runs on its
own, turn on automatic login (System Settings > Users & Groups > Automatically log in as; not
offered while FileVault is on) and keep it awake (below).

**Sleep.** While the Mac sleeps, its servers stop answering. For a server people play on day and
night, a machine that doesn't sleep is a better home.
To keep it awake: System Settings > Battery (or Energy) > **Prevent automatic sleeping when
the display is off**, and on a laptop keep it plugged in.

### Without host networking (1.43)

Where host networking isn't available or wanted (Docker Desktop on Windows, Docker Desktop on a
Mac with it off, a NAS), run the panel on a network of its own with
[packaging/docker/compose.ports.yaml](../../../packaging/docker/compose.ports.yaml):

```
docker compose -f compose.ports.yaml up -d
docker logs redstonepanel
```

Then open `http://localhost:8080`. The panel sees that it isn't on the host's network (or reads
`RP_NETWORK`), and every server it starts:

- joins the panel's network, so the panel reaches its console (RCON) there;
- publishes its game port on this machine, plus the query port when query is on and the ports
  of Simple Voice Chat and Geyser, read from the server's files at every start (a port you change
  is used from the next start).

What's different from host networking:

- **Sleep mode is off**: it answers players on the server's port while the server sleeps, which
  needs the host's network.
- **Web maps' own pages** (BlueMap, Dynmap, squaremap) aren't reachable through the join site;
  the map pictures the panel draws still work.
- **Open on router** can't find your router from Docker's network, and **Port forwarding** needs
  **This machine on your network** filled in (as on a Mac).
- **On Windows**, allow the game ports in Windows Defender Firewall if players on other machines
  can't join (Docker Desktop usually asks the first time).

To go back to host networking, use the other Compose file; the servers pick it up at their next
start.

## 4. The first sign-in

The first time it starts, the panel makes one account, `admin`, and prints its password and a
one-use link to choose your own password:

```
[redstonepanel] First start: made the account 'admin'.
[redstonepanel]   Password: 3f9a1c-77b20e-c4d815
[redstonepanel]   Or choose your own password: http://<this machine's address>:8080/static/login.html#first=...
```

See them again with `docker logs redstonepanel`, or in `first-sign-in.txt` on the volume. Change the
password after signing in (delete that file then: `docker exec redstonepanel rm
/var/lib/redstonepanel/first-sign-in.txt`). Add more accounts under **Users**, or with
`docker exec -it redstonepanel redstonepanel add-user NAME`.

There are no machine accounts to sign in with in the image: use panel accounts, passkeys,
two-factor sign-in and [Sign in with Discord](discord-sign-in.md).

## 5. What is different from the installed panel

| | Installed panel (.deb, Windows) | Panel in Docker |
| --- | --- | --- |
| How servers run | Service, Docker or Podman, per server | Always a Docker container |
| Bedrock servers | Yes | Not yet |
| Network | The machine's | The host's (Linux, OrbStack, Docker Desktop with host networking), or the panel's own network with ports published (1.43) |
| Java | Installed by the panel, or the container's | The container image's, nothing to install |
| Scheduled backups, restarts, opening hours, map drawing | systemd timers (run while the panel is stopped) | Run by the panel: they wait while the panel's container is stopped |
| Start at boot | systemd | Docker's restart policy (`unless-stopped`) |
| Updating the panel | Update now | Update now (a helper swaps the image, below) |
| Terminal, Start menu sign-in, machine accounts | Yes | No |
| Install Docker / Podman buttons, Java runtimes page | Yes | Not needed |
| Port forwarding | Finds this machine's and the router's addresses | Type them under **This machine on your network** (1.41.2): Docker's own network isn't your home network. See [A panel in Docker](../03-the-dashboard.md#a-panel-in-docker-this-machine-on-your-network-1412) |
| Firewall page | Opens ports with ufw (Linux) or Windows Firewall | Shows which ports to allow; opens none |
| Cloudflare Tunnel | The panel installs cloudflared | Run cloudflared as its own container next to the panel |

Everything else is the same panel: Live Chat and the console (RCON), the file manager, mods,
plugins and modpacks, backups and restore, the world map and library, join pages, the Community
page, Discord, sleep mode and the Port check.

## 6. Updating

From 1.41.1 the panel updates itself like an installed one. When a release is out, the dashboard's
**Host** card (and, on a cluster, the master's card for this node) shows it with **Update now**;
**Check for updates** asks GitHub again instead of waiting for the daily check. Update now:

1. downloads the new image (the same tag the container runs: `1` stays `1`; a container on an
   exact version such as `1.41.0` moves to the new one),
2. starts a short helper container from it, which stops the panel, makes a new container with the
   same name, settings, volumes and network on the new image, and starts it,
3. removes the old container once the new one has kept running for 20 seconds. If the new one
   doesn't start or stops, the helper removes it and starts the old one again.

Your servers keep running throughout, and the volume keeps everything. Docker Compose still knows
the new container as its own. On a Mac, the socket filter's container keeps its old image until the
next `docker compose pull`; that's fine, it changes rarely.

By hand, or before 1.41.1:

```
docker compose pull
docker compose up -d
```

(Or `docker pull ghcr.io/qrussell/redstonepanel:1`, then remove and start the container again with
the same `docker run` line.) Tags: `1` (the newest 1.x, recommended), `1.41` (fixes only),
`1.41.0` (exactly that release).

## 7. Backups and where your files are

Everything is in the `redstonepanel` volume, at `/var/lib/redstonepanel` in the panel's container:
`servers/minecraft-NAME` for each server, `backups/` for backups. The panel's backups work as on an
installed panel; for a copy of the whole panel, stop it and copy the volume:

```
docker compose stop redstonepanel
docker run --rm -v redstonepanel:/v -v "$PWD":/out debian:trixie-slim tar czf /out/redstonepanel.tar.gz -C /v .
docker compose start redstonepanel
```

## 8. Joining a cluster

A panel in Docker can be a **node** of a master on Linux or Windows running 1.41 or later. Make a
join code on the master, then:

```
docker exec redstonepanel redstonepanel join 'rpjoin1:...'
docker restart redstonepanel
```

A master older than 1.41 is refused: update it first. On the master, the node shows as **Docker**,
and every server made or moved there runs in a container.

## 9. Security

The Docker socket gives the panel control of Docker. On Linux that is root on the machine, the
same as the installed panel, which runs as root.

On a Mac it would be more: Docker Desktop shares your Mac's folders (`/Users`, `/Volumes`,
`/private`, `/tmp`) with containers, so a container that mounts them can read your home folder.
That is why the Mac Compose file never gives the panel the socket. The **socket filter** holds it
and passes only what the panel does with its servers and images; it refuses any container that
mounts a folder of your Mac, is privileged, adds capabilities or devices, or shares the Mac's
process namespaces, and every other Docker call (`exec`, builds, plugins, swarm). Also trim
Docker Desktop's file sharing (Settings > Resources > File sharing) to what you need.

As everywhere, a request to the panel can never choose an image, a mount or a Docker option:
servers get the Java images RedstonePanel pins, and only their own folder.

## 10. Troubleshooting

| What you see | What to do |
| --- | --- |
| "The panel can't reach Docker" | The container has no Docker socket: add `-v /var/run/docker.sock:/var/run/docker.sock` (Linux) or use the Mac Compose file. |
| A server won't start: "isn't on a volume or folder mounted into the panel's container" | Keep servers under the panel's volume (the default). A servers folder elsewhere must be mounted into the panel's container too. |
| A server won't start: "volume-subpath" unknown | Docker is older than 26 (Docker Desktop older than 4.29): update Docker. |
| Join (or anything to another machine at home) times out on a Mac | macOS asks once whether Docker Desktop or OrbStack may reach your local network: click **Allow**. If you missed it, turn it on in **System Settings > Privacy & Security > Local Network**, restart Docker Desktop or OrbStack, and try again. |
| Without host networking: the console says RCON isn't answering | The server must be on the panel's network: restart it from the panel (it joins at every start). Check `RP_NETWORK` names a network the panel's container is on. |
| Without host networking: sleep mode is greyed out | It needs host networking; see [Without host networking](#without-host-networking-143). |
| Players can't join from other machines (Mac) | Turn on host networking in Docker Desktop (step 2 above), and allow Docker in the Mac's firewall. |
| Port forwarding, join pages or Open on router show a 192.168.65.x or 172.x address | That is Docker's own network. Under **Port forwarding**, fill in **This machine on your network** (1.41.2) with this computer's and the router's addresses. |
| Scheduled backups didn't run | They run while the panel's container runs. Check `docker ps`; the Compose files restart it with Docker. |
| Forgot the admin password | `docker exec -it redstonepanel redstonepanel reset-password admin` |

See also: [Choosing how a server runs](choosing-how-a-server-runs.md),
[Installation](installation.md), [Adding nodes](adding-nodes.md).
