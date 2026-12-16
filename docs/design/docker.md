# Containers: Minecraft servers in Docker or Podman, and the panel in Docker for Mac

Status: **plan, revised 16 Dec 2026**, not built (waits for Quentin's go) · Slots **1.40 to 1.43**
(after 1.39.2) · Free core

Asked for by Quentin:

- 15 Dec 2026: "I want to enhance the redstonepanel to support docker on panel nodes."
- 16 Dec 2026: "The redstonepanel should be able to deploy Minecraft servers as it does in systemd
  services and docker or podman, the panel will remain native Linux or windows. But an option you
  deploy the panel in docker offers additional support for mac."

So there are two parts:

1. **Each server picks how it runs:** a service, as today (systemd on Linux, a Windows service on
   Windows), or a **Docker** or **Podman** container. The panel stays a native program on Linux and
   Windows, installed from the .deb or the MSI.
2. **The panel as a Docker image**, an extra way to install it. It is what makes **macOS** possible
   (Docker Desktop, OrbStack or Podman Desktop), and it also runs on any Linux or Windows machine with
   Docker. In that edition every server is a container.

This replaces the 24 Nov 2026 idea of containers as an add-on (Podman only, in the private addons
repo) and takes "Docker mode" off the Not planned list. A server without containers works exactly
as today.

## Why

- People who already run `itzg/minecraft-server` (or its Bedrock sibling) can't see it in the panel
  today. Found on this computer misses it: the program's folder reads as `/data`, a path inside the
  container. Moving such a server to the panel means copying the world out by hand.
- A mod or plugin on a normal server can read whatever the `minecraft` account can, including the
  other servers' folders. A container shows it only its own folder.
- A container brings its own Java, so an old Minecraft version doesn't need an old Java on the
  machine (Java 8 and 11 aren't in Debian 13's or a Pi's archive).
- macOS has neither systemd nor Windows services, so a native Mac panel would be a third backend.
  A panel image that drives Docker gives Mac users the panel without one.

## Part 1: servers in Docker or Podman, on a native panel (Linux)

### systemd still runs every server

The old objection was "two backends to maintain". On a native Linux panel there is still only one:
**a container server is still a `minecraft-<name>.service` unit**, and the unit runs the container.
`systemctl`, `journalctl`, scheduled restarts, opening hours, crash webhooks, Start at boot and the
server list keep working on the unit they already know. What differs sits behind a new
`core.platform` area, `containers`, with a `docker` and a `podman` driver, and one record per server
(`DATA_DIR/containers/<name>.json`: runtime, container ID, image, folder, owner, how to undo).

**Docker** (the daemon owns the container, so the unit attaches to it):

```
[Unit]
Requires=docker.service
After=docker.service
PartOf=docker.service

[Service]
WorkingDirectory=/opt/minecraft-java-2
ExecStart=/usr/bin/docker start -a minecraft-java-2
ExecStopPost=-/usr/bin/docker stop -t 90 minecraft-java-2
TimeoutStopSec=120
Restart=on-failure
RestartSec=20
```

**Podman** (no daemon: the container is a child of the unit, the way Podman's own systemd files do it):

```
[Service]
Type=notify
NotifyAccess=all
WorkingDirectory=/opt/minecraft-java-2
ExecStart=/usr/bin/podman run --rm --replace --name minecraft-java-2 --sdnotify=conmon \
    --cgroups=split --network host --user <minecraft uid>:<gid> ... <image>
ExecStop=/usr/bin/podman stop -t 90 minecraft-java-2
TimeoutStopSec=120
Restart=on-failure
RestartSec=20
```

Podman fits systemd better: the game stays inside the unit's own cgroup, so memory and CPU limits,
the performance card and `limit_counters` work unchanged. With Docker they must be read and set on
the container (`docker update`, the container's cgroup). Plain units are used rather than Quadlet
files, because Debian 12's Podman (4.3) predates Quadlet (4.4); Podman 4.4 or later is still
recommended. Both drivers run the `docker` or `podman` program: no new Python package, and both
become Suggests in the .deb.

### What was tested for this plan (Docker)

15 Dec 2026, Docker 29.10.1 with a small stand-in server that saves on SIGTERM or `stop`. **Not yet
tested:** real Minecraft images, the unit under systemd, and cgroup v2 (the test machine had v1).

| Test | Result | So the design |
| --- | --- | --- |
| SIGTERM to `docker start -a` | The command returned 0 without waiting; the server's save message never reached its log | Never relies on systemd's own signal. The stop hook runs `docker stop` and waits |
| `docker stop -t 30` while attached | The server saved; the command returned 143 | Same clean-stop code the drop-in already accepts |
| SIGTERM to `docker start -a` on a container that was **already** running | The container kept running | Same rule; a unit must never look stopped while its server runs |
| SIGKILL to the attached command | The container kept running | `ExecStopPost` stops it, so a restart can't meet its own old server |
| Someone runs `docker restart` by hand | The unit's command ends with 143, the container runs on | The panel notices within a minute and starts the unit, which attaches again (the attaching was tested) |
| The Docker daemon stops (a package upgrade) | The server saved and stopped; the command returned 143 | `Restart=on-failure` won't bring it back, so the unit needs `PartOf=docker.service` |
| The server's own crash code | Passed through `docker run` unchanged | Crash detection should work as it is |
| `screen` around `docker start -ai`, typing `stop` | Typed commands arrived; saved and quit cleanly | Bedrock's console can stay as it is |
| `docker update` of memory and CPU on a running container | Accepted, and the new values showed at once | The Performance limits should apply live, as today |
| A file in a named volume, read as its owner | **Permission denied**: `/var/lib/docker` is closed to everyone but root | Named volumes are bind-mounted into the servers folder (tested: readable) |


Podman needs the same table before 1.40 ships: stop while saving, the command killed, `podman stop`
by hand, reboot.

### Release 1.40: new servers in a container

**New server → Advanced options → Run as**: *Service* (default), *Docker container* or *Podman
container*. Each choice shows only when the machine has it. The panel does what it does today: the
same folder in `/opt`, the same downloads, updates, mods and backups. The container supplies only Java
and the walls around it:

- Image: Docker's official `eclipse-temurin:<N>-jre` for the Java the version needs, amd64 and
  arm64, pinned by digest in the code and updated by panel releases. No openjdk package is needed on
  the machine.
- `--network host`: ports, ufw, RCON on 127.0.0.1, port forwarding and the port check stay exactly
  as they are.
- Only the server's folder is mounted. `--user` the `minecraft` account, `--cap-drop ALL`,
  `--security-opt no-new-privileges`, `--read-only` with a `/tmp` in memory, and a process limit.
- Logs go to the journal only (`--log-driver none` for Docker, `passthrough` for Podman), so no second
  copy grows without end.
- **Java first.** Bedrock follows once a real Bedrock server has run this way for a while.

A server's **Maintenance** tab gets **Run as: Service / Docker / Podman**. The folder doesn't change,
so a switch is a stop, a new unit and a start, and it can be turned back.

### Release 1.41: find and import

**New server → Found on this computer** also lists Minecraft containers, Docker's and Podman's,, running or stopped: name,
image, edition, version, world, port, and the Compose project it belongs to. A container counts when a
bind mount or volume holds a `server.properties` next to a world or a server program.

**Import** copies one into a normal server:

1. The admin sees what will be copied, its size and the free space.
2. The container is stopped with `docker stop`, so the world is saved and complete.
3. Its data folder is copied to `/opt/minecraft-<name>`, without following links out of it, and
   given to the `minecraft` account.
4. The panel installs the same type and version with its own installer, so `server.jar` is the
   panel's, picks the right Java, and writes a normal unit.
5. The new server starts on the same port. Only when it is up is the container's restart policy
   set to `no`, so it doesn't come back after a reboot and fight for the port.

If anything fails, the copy is removed and the container starts again. The container, its volume and
its Compose file are **never deleted**; the result says where they are. Settings that came from
environment variables are already in `server.properties`. Add-ons the image downloads by itself are
copied, and the panel says it will update them from now on.


### Release 1.42: manage existing containers in place

**Manage with RedstonePanel** on a found container, as for custom installations (1.21.3): nothing is
copied, and **Undo** puts everything back. The panel records the restart policy, sets it to `no`,
bind-mounts a named volume if there is one, writes the unit and attaches.

| Feature | Container the panel made (1.40) | Container taken over (1.42) |
| --- | --- | --- |
| Start, stop, scheduled restarts, opening hours, Start at boot | Yes | Yes |
| Console, Live Chat, players | Yes | Yes, over RCON at the container's address; Bedrock through the image's `send-command` |
| Backups, restore, world library, map | Yes | Yes, with the folder owner's rights |
| Files, mods and plugins | Yes | Yes, with a note when the image manages add-ons itself |
| `server.properties` editor | Yes | Yes; settings held by an environment variable are locked and say which one |
| Update, Switch type or version, Java | Yes | No: the image does this. The card shows its `TYPE` and `VERSION` and what to change |
| Memory and CPU limits, performance card | Yes | Yes (`docker update`; Compose's own values win after `up`) |
| Sleep mode | Yes | Refused when the image's own autopause or autostop is on |
| Firewall | ufw, as today | **ufw doesn't apply** to ports Docker publishes; the Security card says so |
| Move to another machine | Yes, to a member with Docker; otherwise as a normal server | Import first |
| Remove | As today | Hands it back. Never deletes the container or its volume |

**Compose and drift.** `docker compose up` can replace a container with a new one and bring its
restart policy back. The panel keeps the Compose project and service as well as the ID. When the
container has been replaced it re-attaches to the new one if the data folder is the same, sets the policy again
and logs it; otherwise it raises a Needs attention item. It never edits a Compose file.

**Refused, with the reason:** containers with no mounted data folder (the world would go with the
container), images the panel can't recognise as Minecraft, rootless Docker, remapped user
namespaces, and Swarm or Kubernetes containers.


Podman containers taken over get a unit like the Podman one above, but with `podman start -a`
on the existing container, so nothing about the container changes.

### Windows panels

Windows panels keep Windows services. Docker Desktop on Windows runs Linux containers in a VM, so
a "Docker container" choice there would need the Part 2 driver (Docker supervises, ports published).
Proposed: after Part 2, reuse that driver on Windows panels that have Docker Desktop (a choice for
Quentin below).

## Part 2: the panel in Docker, for Mac (1.43)

An official multi-arch image (amd64 and arm64, so Apple silicon runs it natively), published with each
release. Install on a Mac with Docker Desktop, OrbStack or Podman Desktop (all three offer the Docker
API):

```
docker run -d --name redstonepanel --restart unless-stopped -p 8443:8443 \
  -v redstonepanel-data:/var/lib/redstonepanel \
  -v /var/run/docker.sock:/var/run/docker.sock \
  <registry>/redstonepanel:1.43.0
```

The same command works on Linux or Windows with Docker, and with Podman through `podman.socket`
(its Docker-compatible API), for people who prefer it or whose system can't take a .deb (Fedora
Silverblue, Bazzite). The .deb and MSI stay the main way on Linux and Windows.

**How it works inside.** There's no systemd in the container, so this edition gets its own platform
side, `core/platform/container/` (beside `linux`, `windows` and `fake`), chosen at start when the panel
runs in a container. Every server is a **sibling container** started through the Docker API: Docker
supervises it (`--restart unless-stopped`), and the panel reads its state, stats and exit codes from
Docker. That is the one place a second way of running servers exists, and it reuses Part 1's
`containers` drivers and records.

| Area | In the panel image |
| --- | --- |
| Servers | Java containers from Part 1's images. Bedrock: amd64 only, so on Apple silicon it needs Rosetta emulation; offered later, marked "may be slow" |
| Server files | One `redstonepanel-servers` volume, mounted in the panel and, per server, its own folder in each game container. The panel asks Docker for its own mounts to translate paths |
| Ports | Published (`-p`). Host networking on Docker Desktop is opt-in (4.34 or later, a setting), so it isn't relied on. Changing a port re-creates the container (the folder stays) |
| Console, Live Chat | RCON on the container network; Bedrock through its console stream |
| Limits, performance card | `docker update` and `docker stats` |
| Firewall, port check | macOS's firewall isn't managed; the page says which ports to allow. UPnP from inside Docker Desktop doesn't reach the router, so Open on router is hidden and the router steps are shown |
| Sign-in | Panel accounts, passkeys, 2FA and Discord. No OS accounts |
| Terminal, Start menu sign-in | Not offered |
| Backups, world library, map, join pages, Discord, opening hours | As today (timers run inside the panel) |
| Updates | The panel says a new image is out and shows the command; it doesn't replace itself |
| Clusters | Standalone, or a **node** of a Linux or Windows master (it speaks the same API on its published port). Master on a Mac later |

**Security.** Mounting the Docker socket gives the panel root over Docker. On a Mac that is Docker
Desktop's VM, not macOS; on Linux it's root on the machine, as the native panel already is. The same
rule as Part 1: no request can pass an image, mount or Docker option.

## Clusters

The node does all the work, as everywhere else. `hello()` reports `containers` (Docker and Podman:
installed, running, version) and whether the node is the panel image. `CLUSTER_API` goes to **12**,
and the master hides these choices for older nodes and nodes without a runtime.

The container choice on New server uses the deploy route nodes already allow. Listing, importing,
taking over and handing back are new routes, master admins only. They take **a container ID and
nothing else**; the node looks the container up and makes its own checks.

## Security

- **Nobody can pass Docker or Podman an image name, a mount or an option through the panel or its
  API.** Control of either is root on the machine. Images come from a fixed, digest-pinned list in the
  code, and a request carries only a server name, a container ID, a runtime from a fixed list, or a
  yes/no.
- The `minecraft` account is never put in the `docker` group. Units talk to Docker or Podman as root,
  and the game runs as `minecraft` (or the image's own account for taken-over containers). Rootless
  Podman and rootless Docker are not supported.
- **The account must come from the record, not the unit.** Container units have no `User=`, and the
  panel reads that today as "runs as root, so use root's rights on its files" (`services.run_as()`
  returns ""). `run_as()` has to answer with the game's account, with a test, before anything else
  is built.
- Privileged containers, or ones that mount the Docker socket, can be taken over but are flagged on
  the Security card.
- Environment variables can hold passwords and API keys. The API returns only the few names the panel
  understands, never the whole list, and never a password.
- Host networking means a container isn't cut off from the network, and the manual must say so. It
  protects the machine's files, not its network.

## Not included

- Compose files written or edited by the panel, images of the admin's choice, or a general container
  manager. Portainer does that.
- A native macOS program (launchd), Swarm, Kubernetes, rootless Docker or Podman.
- Windows containers (as opposed to Linux containers on Windows).
- **Flatpak** (asked 16 Dec 2026). Flatpak sandboxes desktop apps per user; the panel is a root
  service that writes systemd units, runs ufw, manages accounts and drives Docker or Podman, none of
  which works inside the sandbox without `flatpak-spawn --host`, which removes the sandbox. Flathub
  doesn't take system services, and Flatpak doesn't run on macOS. Immutable systems where Flatpak is
  the usual way to install (Fedora Silverblue, Bazzite, SteamOS) are covered by the panel image
  instead: Silverblue and Bazzite ship Podman, whose `podman.socket` speaks the Docker API.

## Choices for Quentin

1. **Order: create (1.40), import (1.41), manage in place (1.42), panel image for Mac (1.43)
   (recommended), or import first, or the Mac image first.** Creating is what was asked for first, and
   it builds the drivers, records and unit types the other three reuse.
2. **Panel-made containers on the host's network on Linux panels (recommended), or Docker's own
   network with published ports.** Published ports go around ufw, and the firewall page, port check
   and Phantom would each need a second way of working. The panel image has to publish ports anyway.
3. **Containers on Windows panels with Docker Desktop: after 1.43, reusing its driver
   (recommended), or not at all.**
4. **Import and take over from the master (recommended), or only on the node's own panel.**
5. **Bedrock in panel-made containers: later (recommended), or in 1.40.** Import and take over cover
   Bedrock from the start either way.
6. **Where the image is published: GitHub Container Registry `ghcr.io/qrussell/redstonepanel`
   (recommended: public, free, beside the GitHub releases), with rc images in the GitLab registry; or
   Docker Hub.**

## How it is built

- `core/platform/linux/containers.py` with `docker` and `podman` drivers (and `fake` and `windows`
  sides; Windows says "not available" until choice 3): `info`, `list`, `inspect`, `create`, `start`,
  `stop`, `update_limits`, `set_restart_policy`, `stats`, `unit_text`.
- `core/containers.py`: which containers are Minecraft, the records, run-as switching, import, take
  over, undo, drift.
- `core/manager.py`: `_write_unit` learns the two container units. `unit_java`, `unit_java_major` and
  `unit_heap` read the Java command from `ExecStart`, so for these servers they ask the record.
- `core/platform/linux/services.py`: `run_as` (above); `limit_counters` and `set_runtime_limits` ask
  the record and use the container's cgroup for Docker.
- `run.py` `stop-unit` (with `core/notify.py`): runs `docker stop` or `podman stop` for Java, and types
  Bedrock's `stop` first.
- `core/found.py`: lists containers beside programs, and skips programs inside a container.
- 1.43: `core/platform/container/` (services, console, firewall, packages, system, paths, certs over
  the Docker API through the socket, stdlib HTTP over a Unix socket, no new package);
  `packaging/docker/Dockerfile` (Debian slim, the same Python files as the .deb); a CI job that builds
  and pushes the multi-arch image at release.

## Size

| Release | What | About |
| --- | --- | --- |
| 1.40 | `containers` area with both drivers, records, run as, new Java servers, Maintenance switch, cluster route | 2.5 weeks |
| 1.41 | Find Docker and Podman containers, import, their cluster routes | 1.5 weeks |
| 1.42 | Take over and undo, limits and performance, drift, their cluster routes | 3 weeks |
| 1.43 | Panel image, `container` platform side, published ports, Mac install guide, image CI | 3 weeks |

Before 1.40 ships, spend a day on the untested part: a real Paper server under systemd on Ubuntu 24.04
with cgroup v2, in Docker and in Podman, stopped, killed, rebooted, and with the runtime upgraded under
it. If the world isn't saved every time, the units change before release.

## Tests

- Unit: the two unit texts, Minecraft containers recognised from saved `docker inspect` and
  `podman inspect` answers (bind mount, volume, Compose, no mount), `run_as` never answering root for a
  container server, secrets left out of the API, no route accepting an image or option, `NODE_ROUTES`
  decisions, the `container` platform side against a fake Docker API.
- `packaging/test/test-containers.sh`: Docker and Podman inside the systemd test container with
  stand-in images. Create, switch and switch back, import and failed import, take over and undo, stop
  while saving, the command killed, restart by hand, the runtime restarted, reboot, a Compose-style
  replacement.
- Panel image: start it in CI with the Docker socket, make a server, join with a stand-in client,
  update the image and check the servers keep running.
- Mac: Docker Desktop on an Apple silicon Mac (Quentin's or a GitHub macOS runner if Docker can run
  there), with a real Paper server joined from a client.
- Superman, for anything needing Docker Hub: real `itzg/minecraft-server` (Paper, Fabric) and
  `itzg/minecraft-bedrock-server`, joined from both editions, with a backup restored.
- ARM64: the GitHub arm64 runner. Cluster: all of it from the master, then with it stopped.

## Sources

- Docker, [Packet filtering and firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/): published ports and ufw.
- itzg/minecraft-server, [server properties](https://docker-minecraft-server.readthedocs.io/en/latest/configuration/server-properties/): variables, RCON on by default with a new random password each start unless one is set.
- [itzg/minecraft-bedrock-server](https://github.com/itzg/docker-minecraft-bedrock-server): `send-command`, and the server updating itself when the container starts.
- [eclipse-temurin](https://hub.docker.com/_/eclipse-temurin/tags): Java images and machine types.
- Docker, [Host network driver](https://docs.docker.com/engine/network/drivers/host/): host networking on Docker Desktop from 4.34, opt-in.
- Podman, [podman-run --sdnotify and --cgroups](https://docs.podman.io/en/latest/markdown/podman-run.1.html) and [Quadlet](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html) (Podman 4.4 or later).
