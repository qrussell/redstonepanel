# Docker: game servers in containers, on any panel machine

Status: **plan, written 15 Dec 2026**, not built (waits for Quentin's go) · Slots **1.40, 1.41 and
1.42** (after 1.39.2) · Linux machines, standalone, master or node · Free core

Asked for by Quentin on 15 Dec 2026 ("I want to enhance the redstonepanel to support docker on
panel nodes"): run game servers in Docker, covering new ones the panel makes, containers that
already run, and bringing a container's world into a normal server. This takes "Docker mode" off the
Not planned list. What stays the same: Docker is optional, and a server without it works as today.

## Why

- People who already run `itzg/minecraft-server` (or its Bedrock sibling) on one of their machines
  can't see it in the panel today. Found on this computer misses it: the program's folder reads as
  `/data`, which is a path inside the container.
- Moving such a server to the panel means copying the world out by hand.
- A mod or plugin on a normal server can read whatever the `minecraft` account can, including the
  other servers' folders. A container shows it only its own folder.

## The idea: systemd still runs every server

The old objection was "two backends to maintain". This plan avoids a second backend: **a container
server is still a `minecraft-<name>.service` unit**, and the unit runs the container.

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

`systemctl`, `journalctl`, scheduled restarts, opening hours, crash webhooks, Start at boot and the
server list keep working on the unit they already know. What differs sits behind a new
`core.platform` area, `containers`, and one record per server (`DATA_DIR/docker/<name>.json`:
container ID, image, folder, owner, how to undo).

### What was tested for this plan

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

## Release 1: import and see (1.40)

**New server → Found on this computer** also lists Minecraft containers, running or stopped: name,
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

## Release 2: manage existing containers in place (1.41)

**Manage with RedstonePanel** on a found container, as for custom installations (1.21.3): nothing is
copied, and **Undo** puts everything back. The panel records the restart policy, sets it to `no`,
bind-mounts a named volume if there is one, writes the unit and attaches.

| Feature | Container the panel made (1.42) | Container taken over (1.41) |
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

## Release 3: new servers in a container (1.42)

**New server → Advanced options → Run in a container** (off by default, shown when the machine has
Docker). The panel does what it does today: the same folder in `/opt`, the same downloads, updates,
mods and backups. The container supplies only Java and the walls around it:

- Image: the Docker official `eclipse-temurin:<N>-jre` for the Java the version needs, on amd64 and
  arm64. No openjdk package is installed on the machine.
- `--network host`: ports, ufw, RCON on 127.0.0.1, port forwarding and the port check stay exactly
  as they are.
- Only the server's folder is mounted. `--user` the `minecraft` account, `--cap-drop ALL`,
  `--security-opt no-new-privileges`, `--read-only` with a `/tmp` in memory, and a process limit.
- `--log-driver none`: the journal has the log already, and Docker's own copy would grow without end.
- **Java first.** Bedrock needs a different image, and Mojang's server is x86-64 only; it follows once
  a real Bedrock server has run this way for a while.

A server's **Maintenance** tab gets **Run in a container / Run without one**. The folder doesn't
change, so it is a stop, a new unit and a start, and it can be turned back.

## Clusters

The node does all the work, as everywhere else. `hello()` reports `docker` (installed, running,
version), `CLUSTER_API` goes to **12**, and the master hides these choices for older nodes, Windows
nodes and nodes without Docker.

The container choice on New server uses the deploy route nodes already allow. Listing, importing,
taking over and handing back are new routes, master admins only. They take **a container ID and
nothing else**; the node looks the container up and makes its own checks.

## Security

- **Nobody can pass Docker an image name, a mount or an option through the panel or its API.**
  Control of Docker is root on the machine. Images come from a fixed list in the code, and a request
  carries only a container ID or a yes/no.
- The `minecraft` account is never put in the `docker` group. The unit talks to Docker as root, and
  the game runs as `minecraft` (or the image's own account).
- **The account must come from the record, not the unit.** These units have no `User=`, and the panel
  reads that today as "runs as root, so use root's rights on its files". `services.run_as()` has to
  answer with the game's account, with a test, before anything else is built.
- Privileged containers, or ones that mount the Docker socket, can be taken over but are flagged on
  the Security card.
- Environment variables can hold passwords and API keys. The API returns only the few names the panel
  understands, never the whole list, and never a password.
- Host networking means a container isn't cut off from the network, and the manual must say so. It
  protects the machine's files, not its network.

## Not included

- Compose files written or edited by the panel, images of the admin's choice, or a general Docker
  manager. Portainer does that.
- Windows with Docker Desktop, Podman, rootless Docker, Swarm and Kubernetes.
- The panel itself in a container: it needs the machine's systemd.

## Choices for Quentin

1. **Order: import, take over, create (recommended), or create first.** Import is the smallest, helps
   people switch, and builds the part that finds and reads containers for the other two.
2. **Panel-made containers on the host's network (recommended), or Docker's own with published
   ports.** Published ports go around ufw, and the firewall page, port check and Phantom would each
   need a second way of working. The price is weaker isolation.
3. **Docker only (recommended), or Podman for panel-made ones.** Podman fits systemd better (its
   containers can live inside the unit's own cgroup) and is also in Ubuntu's archive, but existing
   containers are in Docker, and supporting both is the double work this plan avoids.
4. **Import and take over from the master (recommended), or only on the node's own panel.** Custom
   installations can't be taken over from the master today. A container ID is safe to accept, and
   without this "Docker on nodes" means signing in to each node.
5. **Bedrock in panel-made containers: later (recommended), or in 1.42.** Import and take over cover
   Bedrock from the start either way.

## How it is built

- `core/platform/linux/containers.py` (with `fake` and `windows` sides; Windows says "not
  available"): `info`, `list`, `inspect`, `create`, `start`, `stop`, `update_limits`, `set_restart_policy`, `stats`.
  It runs the `docker` program; no new Python package. `docker.io` becomes a Suggests.
- `core/containers.py`: which containers are Minecraft, the records, import, take over, undo, drift.
- `core/manager.py`: `_write_unit` learns the container unit. `unit_java`, `unit_java_major` and
  `unit_heap` read the Java command from `ExecStart`, so for these servers they ask the record.
- `core/platform/linux/services.py`: `run_as` (above), and `limit_counters` and
  `set_runtime_limits`, which look at the unit's cgroup. The game runs in the container's cgroup, so
  CPU, memory and the limits must be read and set there.
- `run.py` `stop-unit` (with `core/notify.py`): runs `docker stop` for Java, and types Bedrock's `stop` first.
- `core/found.py`: lists containers beside programs, and skips programs inside a container.

## Size

| Release | What | About |
| --- | --- | --- |
| 1.40 | Platform area, list, import, their cluster routes | 1.5 weeks |
| 1.41 | Unit, records, take over and undo, limits and performance, drift, their cluster routes | 3 weeks |
| 1.42 | Panel-made Java containers, switch on an existing server, moves | 2 weeks |

Before 1.41, spend a day on the untested part: a real Paper server from `itzg/minecraft-server` under
systemd on Ubuntu 24.04 with cgroup v2, stopped, killed, rebooted, and with Docker upgraded under it.
If the world isn't saved every time, 1.41 changes before it's built.

## Tests

- Unit: Minecraft containers recognised from saved `docker inspect` answers (bind mount, volume,
  Compose, no mount), the unit text, `run_as` never answering root for a container server, secrets
  left out of the API, no route accepting an image or option, `NODE_ROUTES` decisions.
- `packaging/test/test-docker.sh`: Docker inside the systemd container with stand-in images. Import and
  failed import, take over and undo, stop while saving, the command killed, `docker restart` by hand,
  Docker restarted, reboot, a Compose-style replacement.
- Superman, for anything needing Docker Hub: real `itzg/minecraft-server` (Paper, Fabric) and
  `itzg/minecraft-bedrock-server`, joined from both editions, with a backup restored.
- ARM64: 1.42 on the GitHub arm64 runner. Cluster: all of it from the master, then with it stopped.

## Sources

- Docker, [Packet filtering and firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/): published ports and ufw.
- itzg/minecraft-server, [server properties](https://docker-minecraft-server.readthedocs.io/en/latest/configuration/server-properties/): variables, RCON on by default with a new random password each start unless one is set.
- [itzg/minecraft-bedrock-server](https://github.com/itzg/docker-minecraft-bedrock-server): `send-command`, and the server updating itself when the container starts.
- [eclipse-temurin](https://hub.docker.com/_/eclipse-temurin/tags): Java images and machine types.
