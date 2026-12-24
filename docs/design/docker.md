# Containers: Minecraft servers in Docker or Podman, and the panel in Docker for Mac

Status: **plan, revised 16 Dec 2026 after review; go given 16 Dec 2026** (groundwork first, recommended choices) · Slots
**1.40 to 1.43** (after 1.39.2), with groundwork first · Free core

Asked for by Quentin:

- 15 Dec 2026: "I want to enhance the redstonepanel to support docker on panel nodes."
- 16 Dec 2026: "The redstonepanel should be able to deploy Minecraft servers as it does in systemd
  services and docker or podman, the panel will remain native Linux or windows. But an option you
  deploy the panel in docker offers additional support for mac."
- 16 Dec 2026, the goals: "The reason for adding docker support is to expand deployment platforms
  and server isolation."

So there are two parts, one per goal:

1. **Each server picks how it runs:** a service, as today (systemd on Linux, a Windows service on
   Windows), or a **Docker** or **Podman** container. The panel stays a native program on Linux and
   Windows, installed from the .deb or the MSI.
2. **The panel as a Docker image**, an extra way to install it. It is what makes **macOS** possible
   (Docker Desktop, OrbStack or Podman Desktop), and it also runs on any Linux or Windows machine with
   Docker. In that edition every server is a container.

Releases are ordered by those goals: creating servers in containers (isolation) first, then the
panel image (platforms), then importing and taking over containers people already run, which help
people move in but serve neither goal directly.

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
ExecStop=/usr/bin/docker stop -t 90 minecraft-java-2
ExecStopPost=-/usr/bin/docker stop -t 90 minecraft-java-2
SuccessExitStatus=143
TimeoutStopSec=180
Restart=on-failure
RestartSec=20
```

The container itself is created once with `--restart no` (systemd is the only supervisor),
`--init` (Java must not be PID 1: without an init it ignored SIGTERM after a restart by hand and
was killed without saving, see the spike), `--tmpfs /tmp:exec` (Paper loads native libraries from
`/tmp`) and `--cgroup-parent=<escaped name>.slice` (see "Memory, CPU and limits" below).
`SuccessExitStatus=143` is in the unit itself, not only in the package's drop-in, so it still holds
after the panel is removed.

**The stop lives in the unit, not in the panel.** The package's drop-in runs `redstonepanel
stop-unit` first (it types Bedrock's `stop`), then the unit's own `ExecStop` runs `docker stop`,
which waits for the save. Because `docker stop` is in the unit, a server kept running after
"Remove RedstonePanel safely" (1.23.2) still stops cleanly once the panel and its drop-in are gone.
The waits are one budget: Bedrock's 75 s in stop-unit plus `docker stop -t 90` must fit in
`TimeoutStopSec`, so container units get 180 s.

**Podman** (no daemon: the container is a child of the unit, the way Podman's own systemd files do it):

```
[Service]
Type=notify
NotifyAccess=all
Delegate=yes
WorkingDirectory=/opt/minecraft-java-2
ExecStart=/usr/bin/podman run --rm --replace --name minecraft-java-2 --sdnotify=conmon \
    --cgroups=split --init --tmpfs /tmp:exec --network host --user <minecraft uid>:<gid> ... <image>
ExecStop=/usr/bin/podman stop -t 90 minecraft-java-2
SuccessExitStatus=143
TimeoutStopSec=180
Restart=on-failure
RestartSec=20
```

`Delegate=yes` is required: without it, `systemctl set-property` (how the panel applies limits
live) strips the controllers from Podman's sub-cgroup and its stats stop working (spike, case 8).
Podman's "ready" means the container started, not the server: a server that fails at once still
shows a successful start, so crash detection must not trust the start result alone.

Podman fits systemd better: the game stays inside the unit's own cgroup, so memory and CPU limits,
the performance card and `limit_counters` work unchanged. With Docker they must be read and set on
the container (`docker update`, the container's cgroup). Plain units are used rather than Quadlet
files, because Debian 12's Podman (4.3) predates Quadlet (4.4); Podman 4.4 or later is still
recommended. Both drivers run the `docker` or `podman` program: no new Python package, and both
become Suggests in the .deb. Program paths come from `paths`, never from the code.

### Memory, CPU and limits

The panel reads every server's numbers from its unit: the dashboard and performance history use
`MemoryCurrent` and `CPUUsageNSec` (`core/host.py`, `core/perf.py`), limits are `MemoryMax=` and
`CPUQuota=` in a drop-in plus `systemctl set-property` (`services.set_runtime_limits`), and the
out-of-memory and throttling counters come from the unit's cgroup (`services.limit_counters`).
With Docker the unit's cgroup holds only the `docker start -a` client, so all of these would read
near zero and the limits would cap the client, not the game.

So both runtimes are made to put the game in a cgroup systemd knows:

- **Podman:** `--cgroups=split` with `Delegate=yes` keeps the game inside the unit's cgroup.
  Nothing changes for the panel (spike: service 1.41 GB, `podman stats` 1.39 GB).
- **Docker:** the container is created with `--cgroup-parent=<escaped name>.slice` (Docker's
  systemd cgroup driver, the default on cgroup v2). The panel reads numbers and sets limits on that
  slice instead of the service, through `services`, so callers don't change (spike: slice 1.82 GB,
  service 10 MB; a slice `MemoryMax` applied at once).
- The slice name is the server name escaped with `systemd-escape`, because a dash in a slice name
  means nesting: unescaped, one server's slice can sit inside another's and inherit its limits.
- Every `MemoryMax` comes with `MemorySwapMax=0`: with only a slice limit the game went to swap
  instead of being stopped (spike, case 7).
- Servers the panel didn't make (1.43) have no slice; for them `services.show_many` merges `docker
  stats` into the same fields and limits use `docker update`. Either way no caller outside
  `core/platform` learns about Docker.

### Java, heap and flags: one lookup

About 39 call sites in 9 modules read a server's Java, heap or flags by parsing the unit's
`ExecStart` (`unit_java`, `unit_heap`, `_unit_exec_start` in manager, convert, perf, runtimes,
transfer, mapdraw, phantom, proxies and security). A container unit's `ExecStart` is `docker start
-a`. Before any container code, one function, `manager.launch(server)`, returns the Java, heap,
flags and runtime from the unit or from the container record, and every call site moves to it with
no change in behaviour (groundwork, below).

### Java tools that run beside the server

Map drawing (BlueMap and Chunker, `core/mapdraw.py`), the Forge, NeoForge and Quilt installers and
type switching (`core/convert.py`) run a Java program on the machine with the server's Java. For a
container server these run in the same Temurin image with `docker run --rm` (or `podman run
--rm`), only the server's folder mounted, through a new `containers.run_tool()`. So a machine whose
servers are all containers needs no Java package; one with service servers keeps its Java as today.
The panel image needs `run_tool()` for every server anyway.

### Isolation

Containers give each server **file isolation**: a mod sees only its own folder. With host
networking (the default, choice 2) a server can still reach every port on the machine, including
the panel's local ports and other servers' RCON. The manual says so. The further step toward the
isolation goal:

- **Isolated network** (opt-in per server, after 1.43): Docker's or Podman's own network with only the
  game ports published. It needs the Port check to understand published ports (see 1.43) and ufw's
  note, so it comes after them.

**Two ways to run a server** (Quentin, 16 Dec 2026): as a service, exactly as today, or isolated in a
container (Docker or Podman, both supported). Services get no extra sandbox; isolation is what the
container choice is for.

### The spike with a real server (16 Dec 2026)

Ubuntu 24.04 with systemd 255 and cgroup v2 (a throwaway systemd container on Superman's Docker
Desktop), Docker 29.1.3 and Podman 4.9.3, Paper 1.21.11 build 133 on `eclipse-temurin:21-jre`.
**Both save the world on a normal stop, on a reboot and when the server crashes, and a per-server
slice carries Docker's memory and CPU.** The units above already include its fixes.

| # | Case | Docker | Podman | So the design |
| --- | --- | --- | --- | --- |
| 1 | `systemctl stop` | Saved in 2 s, exit 143, unit succeeds | Saved in 2 s, but the unit ended failed (143) | `SuccessExitStatus=143` in both units |
| 2 | The unit's main process killed (-9) | The container kept running; `ExecStopPost` stopped it with a save; restarted after 20 s | Main process is conmon; killing it: systemd stopped Java with a save, restarted | As planned |
| 3 | Restart by hand (`docker restart` / `podman stop`) | **Without `--init`: the new server ignored SIGTERM and was killed after 90 s without saving (2 of 2).** With `--init`: saved at once, but the server stays down | Saved, restarted after 20 s | `--init` in both. The panel restarts a Docker server stopped this way (see 6 below) |
| 4 | Docker daemon restarted | Saved (`PartOf=` stops the unit first), back in about 8 s | n/a | As planned |
| 5 | `live-restore` on | Planned daemon restart: as 4. **Daemon crash: Java kept running, the unit stuck in "auto-restart"**; a start re-attached | n/a | The panel watches for "container running, unit not active" |
| 6 | Crash (SEGV, missing jar) | 139 and 1, unit restarts | 139 and 1, but `systemctl start` reported success | Crash detection reads the exit, not the start result |
| 7 | Out of memory | 137, `OOMKilled=true` (with `--memory` and with the slice's `MemoryMax`) | `--memory`: `Result=oom-kill`, 137. **Slice `MemoryMax` alone: no OOM, 1.3 GB went to swap** | Every `MemoryMax` comes with `MemorySwapMax=0` |
| 8 | Memory and CPU numbers | Slice 1.82 GB, service 10 MB, `docker stats` 1.61 GiB. Slice `MemoryMax=900M` applied at once | Service 1.41 GB, `podman stats` 1.39 GB. Without `Delegate=yes`, `set-property` broke stats | Docker reads the slice, Podman the service; `Delegate=yes` |
| 9 | Reboot | Saved, back up, world intact | Saved, back up, world intact | As planned |

Slice names are escaped (`systemd-escape`): a dash nests a slice, so `minecraft-spike-p.slice`
landed inside `minecraft-spike.slice` and would have inherited its limits.

The earlier test with a stand-in server (15 Dec 2026, Docker 29.10.1, cgroup v1):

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


Still to check before 1.40 ships: snap Docker (Ubuntu's installer offers it; its service is
`snap.docker.dockerd.service` and its program `/snap/bin/docker`, so `Requires=docker.service`
fails): refused with a reason for now. A Bedrock server in a container is tested before Bedrock is
offered (choice 5).

### Release 1.40: new servers in a container

**New server → Advanced options → Run as**: *Service* (default), *Docker container* or *Podman
container*. Each choice shows only when the machine has it. The panel does what it does today: the
same folder in `/opt`, the same downloads, updates, mods and backups. The container supplies only Java
and the walls around it:

- Image: Docker's official `eclipse-temurin:<N>-jre` for the Java the version needs, amd64 and
  arm64, pinned by digest. The pins live in `packaging/images/Dockerfile` (`FROM` lines only, never
  built) so Dependabot's docker updates and a CI check catch new Java security fixes between panel
  releases; the panel reads the digests from it. A failed pull (Docker Hub's rate limit, no network)
  is shown plainly and nothing is half made. 32-bit ARM (armv7) hides the container choice.
- The map, installers and type switching run in the same image (`containers.run_tool()`, above), so
  no Java package is needed for container servers.
- `--network host`: ports, ufw, RCON on 127.0.0.1, port forwarding and the port check stay exactly
  as they are.
- Only the server's folder is mounted. `--user` the `minecraft` account, `--cap-drop ALL`,
  `--security-opt no-new-privileges`, `--read-only` with a `/tmp` in memory (`exec` allowed: Paper loads native libraries there), `--init`, `HOME` set to that
  `/tmp` (the account has no home in the image; Java's preferences and some mods write there), and a
  process limit.
- Logs go to the journal only (`--log-driver none` for Docker, `passthrough` for Podman), so no second
  copy grows without end.
- **Java first.** Bedrock follows once a real Bedrock server has run this way for a while.

A server's **Maintenance** tab gets **Run as: Service / Docker / Podman**. The folder doesn't change,
so a switch is a stop, a new unit and a start, and it can be turned back. The confirm says that the
server's Java changes from the machine's to the image's, and the Java runtimes page counts the
server under the image, not the package.

**Install Docker / Install Podman** (Quentin, 16 Dec 2026). When a runtime is missing, the **Run
as** hint offers a button to install it, admins only, so nobody needs a terminal. It works like the
Java runtimes page (`core/runtimes.py`): one apt job (`docker.io`, or `podman`), its progress in the
panel, the result logged. The confirm says what will be installed and its size. It installs only
the distribution's own package, never a script from the internet; it refuses when snap Docker is
present (it says why) and is hidden on Windows and in the panel image. On a cluster the master's
admins can run it on a node through the same route as the node's other jobs (`CLUSTER_API` 12).
Removing a runtime stays a terminal job, and the panel refuses to while any server uses it.

Container servers are listed on "Remove RedstonePanel safely" (keep running, or stop and remove the
container; the folder follows the existing choices) and checked by `redstonepanel doctor` (runtime
present, container exists, restart policy `no`).

### Release 1.41: the panel in Docker

See Part 2. It comes second because it is the release that adds platforms, and it needs the most
design time.

### Release 1.42: find and import

**New server → Found on this computer** also lists Minecraft containers, Docker's and Podman's, running or stopped: name,
image, edition, version, world, port, and the Compose project it belongs to. A container counts when a
bind mount or volume holds a `server.properties` next to a world or a server program. Root's
`podman ps` can't see users' rootless Podman containers, so the list says they aren't shown rather
than look empty.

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


### Release 1.43: manage existing containers in place

**Manage with RedstonePanel** on a found container, as for custom installations (1.21.3): nothing is
copied, and **Undo** puts everything back. The panel records the restart policy, sets it to `no`,
bind-mounts a named volume if there is one, writes the unit and attaches.

| Feature | Container the panel made (1.40) | Container taken over (1.43) |
| --- | --- | --- |
| Start, stop, scheduled restarts, opening hours, Start at boot | Yes | Yes |
| Console, Live Chat, players | Yes | Yes, over RCON at the container's address, looked up on every connect (it changes on each start); players counted over RCON, since the machine's `/proc/net/tcp` doesn't see the container's connections; Bedrock through the image's `send-command` |
| Backups, restore, world library, map | Yes | Yes, with the folder owner's rights |
| Files, mods and plugins | Yes | Yes, with a note when the image manages add-ons itself |
| `server.properties` editor | Yes | Yes; settings held by an environment variable are locked and say which one |
| Update, Switch type or version, Java | Yes | No: the image does this. The card shows its `TYPE` and `VERSION` and what to change |
| Memory and CPU limits, performance card | Yes | Yes, through `docker update` and `docker stats` (it has no panel slice); Compose's own values win after `up` |
| Port check | As today | Published ports from `docker inspect` count as taken. With Docker's `userland-proxy` off nothing listens on the machine, so without this the Port check could hand the port to another server |
| Sleep mode | Yes | Refused when the image's own autopause or autostop is on |
| Firewall | ufw, as today | **ufw doesn't apply** to ports Docker publishes; the Security card says so |
| Move to another machine | Yes, to a member with Docker; otherwise as a normal server | Import first |
| Crash explanations | Yes | Yes; an exit of 137 is checked against `State.OOMKilled` |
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
Proposed: after 1.43, reuse that driver on Windows panels that have Docker Desktop (a choice for
Quentin below).

*As built (1.43):* not the panel image's driver but the runner: a Java server stays its own
Windows service, and its unit runs `docker run --rm -i` (no host network, no slice) under the
runner, which adds `-p` options from server.properties and the known mods' configs at each start,
types `stop` into stdin, removes a container left behind (`docker stop -t 90`, `rm -f`) before a
start and after a stop that timed out, and reads memory and CPU from `docker stats`. Spike on
Superman (Docker Desktop 4.66, WSL 2 mirrored): the pipe lets in SYSTEM, Administrators and
docker-users, so the server's `NT SERVICE` account is added to docker-users; Docker Desktop opens
bind mounts as the signed-in user (even when SYSTEM asks), so the folder grants docker-users
Modify; mirrored networking needs Hyper-V firewall rules (WSL VM creator) for published ports;
killing the docker client leaves the container running. Docker Desktop runs only after sign-in.
Docker only. Maps use the machine's Java. Bedrock (later in 1.43): Linux's `bedrock_server` in
the folder (`manager.bedrock_program(d)`: Linux's when the record says docker), downloaded with
`serverBedrockLinux` at deploy, at a Run as switch (same version) and at updates; the unused
program is removed after a switch. Published: TCP server-port, UDP server-udp-ports (NetherNet) or
UDP server-port/portv6 (RakNet), and UDP 7551. Superman test (BDS 1.26.71.1, 23-24 Dec 2026): a
join by address got Terracotta until the PC's UDP 7551 was published to the container's (then
joined and spawned); 7552->7551 didn't work; inside, the only UDP socket is 7551 (never
server-udp-ports); a native Bedrock started while the container held 7551 fell back to a random
port (Door). So one Bedrock server per Windows panel when one is in Docker
(`manager.check_windows_bedrock`, at deploy and Run as). The runner keeps server.log as for
Windows' program.

## Part 2: the panel in Docker, for Mac and more (1.41)

An official multi-arch image (amd64 and arm64, so Apple silicon runs it natively), published with each
release. It is the part that adds platforms: macOS (Docker Desktop, OrbStack or Podman Desktop),
systems that can't take a .deb (Fedora Silverblue, Bazzite, NAS boxes with Docker), and any Linux or
Windows machine with Docker. The .deb and MSI stay the main way on Linux and Windows.

On a Mac (Docker Desktop, OrbStack or Podman Desktop) the guide installs it with a small Compose
file: the panel, plus a socket filter in front of Docker (see Security below).

On Linux the image runs on the **host's network**, so sleep mode, UPnP (Open on router), the Port
check and the firewall page work as on a native panel:

```
docker run -d --name redstonepanel --restart unless-stopped --network host \
  -e RP_PLATFORM=container \
  -v redstonepanel-data:/var/lib/redstonepanel \
  -v /var/run/docker.sock:/var/run/docker.sock \
  <registry>/redstonepanel:1.41.0
```

Podman works through `podman.socket` (its Docker-compatible API).

*As built (1.43), published-ports mode:* where the panel's own container isn't on the host
network (HostConfig.NetworkMode, or `RP_NETWORK`), container/services.py rewrites a server's
`--network host` into the panel's network plus `-p` options read from the folder at every start
(`core/modconfigs.published(local=False)`: game TCP, query UDP, voice chat, Geyser). RCON goes to
the server's address on that network (`takeover.rcon_host` -> `_docker.address_on`). Sleep mode is
refused (`containers.publishes`). Compose file `packaging/docker/compose.ports.yaml`.

**How it works inside.** There's no systemd in the container, so this edition gets its own platform
side, `core/platform/container/` (beside `linux`, `windows` and `fake`). It is chosen by
`RP_PLATFORM=container`, which the image sets, never by guessing. Every server is a **sibling
container** started through the Docker API: Docker supervises it (`--restart unless-stopped`), and
the panel reads its state, stats and exit codes from Docker. That is the one place a second way of
running servers exists, and it reuses Part 1's `containers` drivers, records and `run_tool()`.

**It is a third system, not a variant of Linux.** `core/platform/paths.py` picks its paths at import
from `os.name`, so it gains a container branch (servers, backups and data under the mounted
volumes). About 47 places outside `core/platform` branch on Linux or Windows (`paths.WINDOWS`,
`os.name`, `platform.name()`); each is checked and either moved into the platform layer or given
the container answer. That audit is the first task of 1.41, and the main reason it is sized at 4 to 5
weeks.

| Area | In the panel image |
| --- | --- |
| Servers | Java containers from Part 1's images. Bedrock: amd64 only, so on Apple silicon it needs Rosetta emulation; offered later, marked "may be slow" |
| Server files | One `redstonepanel-servers` volume, mounted in the panel and, per server, its own folder in each game container. The panel asks Docker for its own mounts to translate paths |
| Ports | Linux: host network, as on a native panel. Docker Desktop: published (`-p`), because host networking there is opt-in (4.34 or later, a setting). Changing a port re-creates the container (the folder stays) |
| Console, Live Chat | Linux: RCON on 127.0.0.1. Docker Desktop: RCON on the container network, never published. Bedrock through its console stream |
| Limits, performance card | `docker update` and `docker stats` |
| Firewall, port check | Linux: as today. Docker Desktop: macOS's firewall isn't managed, the page says which ports to allow; UPnP from inside Docker Desktop doesn't reach the router, so Open on router is hidden and the router steps are shown |
| Sleep mode, opening hours' "Closed" message | Linux: as today. Docker Desktop: the panel's listener can't hold a published port, so both are hidden with the reason |
| Sign-in | Panel accounts, passkeys, 2FA and Discord. No OS accounts |
| Terminal, Start menu sign-in | Not offered |
| Backups, world library, map, join pages, Discord, opening hours | As today, but their timers run inside the panel: while the panel container is stopped, scheduled backups and restarts don't run (on native panels they are systemd timers and keep going). The dashboard says so |
| Where data lives (Mac) | Inside Docker Desktop's VM disk (64 GB by default), not in Finder. The dashboard shows how full it is, and the Mac guide points to off-site backups |
| Updates | The panel says a new image is out and shows the command; it doesn't replace itself |
| Clusters | Standalone, or a **node** of a Linux or Windows master (it speaks the same API on its published port). Master on a Mac later |

**Security.** Mounting the Docker socket gives the panel root over Docker. On Linux that is root on
the machine, as the native panel already is. On a Mac it is **more than Docker's VM**: Docker
Desktop shares `/Users`, `/Volumes`, `/private` and `/tmp` with containers by default, so a flaw in
the panel could start a container that mounts the Mac user's home folder. So:

- The Mac Compose file puts a small **socket filter** in its own container between the panel and
  Docker. It passes container and image calls only, and refuses a create that binds a host path, is
  privileged, adds capabilities or asks for the host's namespaces. Ready-made socket proxies filter
  by endpoint only, so this is a small piece of our own, tested like the rest.
- The Mac guide tells people to trim Docker Desktop's file sharing to what they need.
- The same rule as Part 1: no request can pass an image, mount or Docker option.

### 1.41 as built (MR for feature/panel-image-1.41)

- `core/platform/container/` re-exports the Linux side and replaces services (Docker units read
  from the same unit files, kept under the data volume; the panel's own units and timers run in
  the panel), containers (folders translated to the daemon's view: a sub-path of the panel's
  volume, `volume-subpath`, Docker Engine 26+, or the matching part of a bind mount), console
  (no Bedrock yet), terminal (off), tunnel (cloudflared as its own container) and packages.
  It drives the `docker` program (Debian's docker-cli) over the socket instead of raw HTTP: the
  1.40 drivers already speak it, and it works with podman.socket too.
- **One volume** holds settings, servers and backups (`/var/lib/redstonepanel`).
- **Host networking only** for now, on Docker Desktop too (4.34+ setting) and OrbStack. A
  published-ports mode is a follow-up: RCON, maps, sleep mode and join pages assume 127.0.0.1.
- Restart policy follows Start at boot (`unless-stopped`, else `on-failure`); crashes Docker
  restarts are noticed by the panel's monitor (StartedAt changes) and notified.
- The socket filter is `core/sockfilter.py`, run from the same image (`socket-filter`).
- First start makes `admin` with a random password and a choose-your-password link in the log.
- CLUSTER_API 13: join codes carry the master's API; the image refuses a master below 13.
- CI: `.github/workflows/image.yml` runs `packaging/test/test-image.sh` and publishes the
  multi-arch image to ghcr.io on tags. (GitLab rc images: later.)

### 1.42 as built (MR for feature/container-import-1.42)

- `core/dockerimport.py` looks (`scan`, `preview`) and imports (`start_import`, one job at a
  time, `job()` for progress). Every containers area got `listing`, `stop`, `start`,
  `update_restart`, `copy_mount`, `mount_size` and `read_mount_file`. A request names only a
  runtime, a container ID the runtime itself listed, and Run as.
- A container counts when a mount holds `server.properties` (Linux panels read it), or its image
  names Minecraft (or `EULA=TRUE`) and it mounts `/data`. The panel's own servers and tools
  (`redstonepanel.server`, `redstonepanel.tool` labels) are left out. Refused with a reason: no
  mounted data, Swarm, Kubernetes, Podman Quadlet/`generate systemd` units, Bedrock in the image.
- Type and version from the itzg `TYPE`, `VERSION` and build variables, else from the copied jars
  (`sniff_jar`) or libraries (`sniff_folder`); a type the panel can't install, or no version, is
  refused (the container is started again). The port is the published one, else the server's own.
- Links are copied as links; any that point out of the copy are dropped. The copy goes through
  `manager.import_transferred`, so ports, firewall, unit, Start at boot are as for a move.
- In the panel image the data is read by a throwaway container of the panel's own image (no
  network, `/from` read-only, the copy target translated like a server folder). Behind the Mac
  socket filter only volumes can be read.
- Podman below 5.1 has no `update --restart`; the result says so. Records in
  `DATA_DIR/containers/imported.json` keep the container's old restart policy (1.43's Undo needs it).
- CLUSTER_API 14 (`IMPORT_API`): the master's New server lists and imports a node's containers
  through the proxy. `packaging/test/test-import.sh` (in image.yml) tests it with real Docker.

### 1.43 as built (MR for feature/container-takeover-1.43)

- `core/takeover.py`. Linux panels, root's Docker or Podman, Java only; refused with a reason for
  the panel image, Bedrock, root-owned files or a uid without an account, userns-remap/rootless.
- The data folder is bind-mounted at `SERVERS_ROOT/minecraft-<name>` by a systemd mount unit
  (`/var/lib/docker` is 0710, so the files' owner couldn't reach a volume's `_data` there); the
  panel works on it as the files' owner (`server_run_as` answers the record's `user`).
  `system.is_mount_point` reads mountinfo (`os.path.ismount` misses same-filesystem bind mounts).
- Unit: `ExecStart=docker start -a ID`, `ExecStop=docker stop -t 90 ID`, `Requires=` the mount (and
  docker.service). `launch()` says runtime `"adopted"`; `_write_unit`, `reinstall_java`,
  `update_server_binary`, `set_run_as`, convert and transfer export refuse with the image message.
- RCON: `takeover.rcon_host(folder)` at the four RCON call sites. Limits: `docker update`
  (`perf._apply_limits`); readings from the `docker-ID.scope` / `libpod-ID.scope` unit (systemd
  cgroup driver; with cgroupfs the unit's own small numbers stay). OOM by ID.
- Published ports count in `_used_ports`. Remove and uninstall hand it back (`undo`), never delete.
- Compose drift in the two-minute check (`takeover.watch`): same project and service, or same name,
  and the same data folder: re-attach and set `no` again; otherwise a "Needs attention" log line.
- Not done (follow-ups): env-locked `server.properties` keys in the editor, `docker stats` when there
  is no scope, the map renderer as the files' owner, Bedrock (`send-command`).
- CLUSTER_API 15 (`TAKEOVER_API`). `packaging/test/test-takeover.sh`: 12 checks on a .deb panel with
  Docker (also covers 1.42's native import).

## Clusters

**Mixing on one machine (Quentin asked, 16 Dec 2026).** "Run as" is chosen per server, so one
Linux machine, master or node, can run any mix of services, Docker servers and Podman servers side
by side. Each choice shows only where that runtime is installed on that machine, and the master
shows each node's own choices. All of them use the host's network, so the panel hands out ports
across the three kinds exactly as it does today, and backups, moves within the machine's folder,
schedules and the server list treat them alike.

| Machine | Service | Docker | Podman |
| --- | --- | --- | --- |
| Linux panel (.deb), master or node | Yes | Yes, when Docker is installed | Yes, when Podman is installed |
| Windows panel (MSI) | Yes | Not yet (choice 3: after 1.43, with Docker Desktop) | No |
| Panel image (1.41) | No (no systemd inside) | Yes: every server is a container | Through `podman.socket` |
| Node on an older panel (below `CLUSTER_API` 12) | Yes | Hidden until the node is updated | Hidden until the node is updated |

The node does all the work, as everywhere else. `hello()` reports `containers` (Docker and Podman:
installed, running, version, and which of create, import and take over it supports) and
`platform: "container"` for the panel image. `CLUSTER_API` goes up once per release, each with a
named constant as `UPDATE_API` is today: **12** in 1.40 (Run as), **13** in 1.41 (panel-image
nodes), **14** in 1.42 (import), **15** in 1.43 (take over). The master hides each choice for nodes
below its number and nodes without a runtime.

Older masters read any system they don't know as `linux` (`cluster.clean_system`), so a 1.40 master
would offer a panel-image node `sudo redstonepanel join`, the terminal and ufw. The node therefore
refuses to join a master below API 13, with a message saying to update the master first.

The container choice on New server uses the deploy route nodes already allow. Listing, importing,
taking over and handing back are new routes in `NODE_ROUTES`, master admins only. They take **a
container ID and nothing else**; the node looks the container up and makes its own checks.

Moves carry the runtime in their metadata (`transfer.py`'s export). A target without that runtime
gets a normal service, and the move's summary says so.

## Security

- **Nobody can pass Docker or Podman an image name, a mount or an option through the panel or its
  API.** Control of either is root on the machine. Images come from a fixed, digest-pinned list
  (`packaging/images/Dockerfile`), and a request carries only a server name, a container ID, a runtime from a fixed list, or a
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
  protects the machine's files, not its network. The opt-in isolated network (see Isolation) is the
  later step.
- Snap Docker and Docker with `live-restore` are handled as the spike decides (refused with a reason
  unless it shows a safe way).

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

**Decided 16 Dec 2026:** Quentin gave his go on the groundwork and the recommended option of each
choice below.

1. **Order: groundwork, then create (1.40), panel image (1.41), import (1.42), manage in place (1.43)
   (recommended), or the earlier order with the panel image last.** It follows the two goals:
   isolation first, then platforms; import and take over help people move in but serve neither goal
   directly. Creating builds the drivers, records and `run_tool()` the panel image reuses.
2. **Panel-made containers on the host's network on Linux panels (recommended), or Docker's own
   network with published ports.** Published ports go around ufw, and the firewall page, port check
   and Phantom would each need a second way of working. The panel image uses the host's network on
   Linux too; only Docker Desktop publishes ports. An opt-in isolated network per server comes later.
3. **Containers on Windows panels with Docker Desktop: after 1.43, reusing the panel image's driver
   (recommended), or not at all.**
4. **Import and take over from the master (recommended), or only on the node's own panel.**
5. **Bedrock in panel-made containers: later (recommended), or in 1.40.** Bedrock's stop (typing
   `stop`, then `docker stop`) is the riskiest path. Import and take over cover Bedrock from the start
   either way.
   *As built (1.42):* Bedrock in panel-made containers on Linux panels. The folder's own
   `bedrock_server` runs in the newest pinned Temurin image (Ubuntu with glibc and CA certificates;
   its Java unused), as the `minecraft` account with `-i` and `LD_LIBRARY_PATH=.`. The unit runs
   `screen -DmS NAME docker start -ai NAME` (Podman: `screen ... podman run --rm --replace -i ...`,
   `Type=simple`, `--log-driver none` since passthrough refuses a terminal), so the console, Live
   Chat and server.log work as for a service; the session is root's, and `console.send()` types
   into root's session when there is one. The stop lives in the unit: `screen -X stuff "stop\r"`,
   `timeout 75 docker wait`, then `docker stop` (Podman `stop --ignore`, the `--rm` container is
   gone by then); `TimeoutStopSec` 255. CLUSTER_API 16. The panel image still refuses Bedrock (its
   servers are started without the machine's screen). Tested with a stand-in Bedrock server on
   Docker and Podman (`packaging/test/test-bedrock-containers.sh`, 12 checks).
6. **Where the image is published: GitHub Container Registry `ghcr.io/qrussell/redstonepanel`
   (recommended: public, free, beside the GitHub releases), with rc images in the GitLab registry; or
   Docker Hub.** Built by the release jobs, like the .deb.

## Groundwork (before 1.40)

None of this needs Docker on anyone's machine, and each piece can ship in a small release of its
own, in version order, if that suits:

1. **The spike**: done 16 Dec 2026 (the table above). Docker and Podman both saved the world every
   time once the units had the fixes now in them.
2. **`manager.launch(server)`**: the one lookup for Java, heap, flags and runtime; every `ExecStart`
   reader moves to it with no change in behaviour.
3. **`run_as()` answers from the record** when there is one, with a test that it never answers root
   for a container server.

Items 2 and 3 are built in draft MR !390.

## How it is built

- `core/platform/__init__.py`: `containers` joins `AREAS`, with `linux`, `windows` and `fake`
  modules, so `tests/test_platform.py` keeps every `docker` and `podman` call inside the package.
- `core/platform/linux/containers.py` with `docker` and `podman` drivers (Windows says "not
  available" until choice 3): `info`, `list`, `inspect`, `create`, `start`, `stop`, `update_limits`,
  `set_restart_policy`, `stats`, `unit_text`, `run_tool`.
- `core/containers.py`: which containers are Minecraft, the records, run-as switching, import, take
  over, undo, drift.
- `core/manager.py`: `_write_unit` learns the two container units; `launch()` (groundwork) answers
  for every server.
- `core/platform/linux/services.py`: `run_as` (above); `show_many`, `limit_counters` and
  `set_runtime_limits` read and set the server's slice for Docker (or merge `docker stats` and use
  `docker update`, as the spike decides).
- Container units carry their own `docker stop` / `podman stop`. `run.py` `stop-unit` (with
  `core/notify.py`) keeps typing Bedrock's `stop` first.
- `core/crashes.py`: exit 137 checked against `State.OOMKilled`; a Podman start that "succeeded"
  is not taken as a running server.
- A watcher (in the panel's existing minute check): a container running while its unit is not
  active (Docker daemon crash with `live-restore`, a restart by hand) gets its unit started, which
  re-attaches, and the event is logged.
- `core/mapdraw.py`, `core/convert.py`: Java tools through `containers.run_tool()` for container
  servers.
- `core/portaudit.py`: published ports of taken-over containers count as taken (1.43).
- `core/found.py`: lists containers beside programs, and skips programs inside a container.
- `core/uninstall.py`, `core/doctor.py`: container servers.
- `core/cluster.py`: the API constants, `hello()` fields, `NODE_ROUTES`; `core/transfer.py`: the
  runtime in a move's metadata.
- `packaging/images/Dockerfile`: the digest pins (never built; read by the panel and Dependabot).
- 1.41: `core/platform/container/` (services, console, firewall, packages, system, certs, terminal
  and tunnel over the Docker API through the socket: stdlib HTTP over a Unix socket, no new package),
  a container branch in `core/platform/paths.py`, the 47-place audit; `packaging/docker/Dockerfile`
  (Debian slim, the same Python files as the .deb); the Mac Compose file and socket filter; a CI job
  that builds and pushes the multi-arch image at release.

## Size

| Release | What | About |
| --- | --- | --- |
| Groundwork | Spike, `launch()`, `run_as` | 1 week |
| 1.40 | `containers` area with both drivers, records, slices, `run_tool`, run as, new Java servers, Maintenance switch, Install Docker / Podman buttons, uninstall and doctor, cluster route | 3.5 weeks |
| 1.41 | Panel image, `container` platform side, paths and the 47-place audit, socket filter, Mac install guide, image CI | 4 to 5 weeks |
| 1.42 | Find Docker and Podman containers, import, their cluster routes | 1.5 weeks |
| 1.43 | Take over and undo, limits and performance, Port check, drift, their cluster routes | 3 weeks |

## Explaining the choices (Quentin, 16 Dec 2026)

Every option gets a clear, plain explanation in the docs, and the same short version beside the
choice in the panel (a hint under **Run as**, with a Help link to the guide chapter). 1.40 adds a
guide chapter, `docs/guide/` "Choosing how a server runs", that starts with this table and then
gives each option its own section (what it is, when to pick it, what you need installed, what
changes, how to switch back), plus troubleshooting entries. Draft of the table:

| | Service (default) | Docker container | Podman container |
| --- | --- | --- | --- |
| What it is | The server is an ordinary system service, as in every release so far | The server runs inside a container that Docker manages | The server runs inside a container that the server's own service starts |
| Pick it when | You want the simplest setup, or you're on Windows | You want each server kept apart from the others and already use Docker | You want each server kept apart and use Podman (Fedora, RHEL, Silverblue, Bazzite) or prefer no background daemon |
| Isolation | None: a mod can read what the `minecraft` account can, including other servers' folders | Files: a mod sees only its own server's folder | Files, the same as Docker |
| Java | The machine's Java, installed by the panel | Comes with the container image; nothing to install | The same as Docker |
| Needs | Nothing extra | Docker installed and running (not the snap) | Podman 4.4 or later recommended |
| Memory and CPU limits | As today | As today (the panel sets them on Docker) | As today (inside the service, like a normal server) |
| When the runtime upgrades | Not affected | Docker restarts its containers, so the server restarts | Not affected unless its service is restarted |
| Switch back | | To Service at any time, same folder | To Service at any time, same folder |

The chapter also says plainly that the choice is per server: one machine can run services, Docker
servers and Podman servers together, and which choices a master or node offers depends on what that
machine has installed (the table under Clusters).

The panel image (1.41) gets the same treatment: a guide that explains when to install the panel
from the image instead of the .deb or MSI (macOS, systems that can't take a .deb), what works
differently there (the table in Part 2) and how to update it. Import (1.42) and Manage in place
(1.43) each explain the difference between them ("copy into a normal server" versus "keep the
container, the panel drives it") in the guide and on the confirm.

## Docs in each release

Each release's own MR updates what still says the panel has no Docker: `README.md` (the intro and
"Something that stays out of the way"), `docs/discussions/features-and-roadmap.md`, the website,
plus a `docs/guide/` chapter, its troubleshooting entries and the screenshots of every screen that
gains a choice (the screenshot rule). 1.41 adds a Mac install guide and a panel-image guide.

## Tests

- Unit: the two unit texts, Minecraft containers recognised from saved `docker inspect` and
  `podman inspect` answers (bind mount, volume, Compose, no mount), `run_as` never answering root for a
  container server, secrets left out of the API, no route accepting an image or option, `NODE_ROUTES`
  decisions, `launch()` giving the same answers as the old `ExecStart` readers, the socket filter
  refusing host binds and privileged creates, the `container` platform side against a fake Docker
  API.
- `packaging/test/test-containers.sh`: Docker and Podman inside the systemd test container with
  stand-in images. Create, switch and switch back, import and failed import, take over and undo, stop
  while saving, the command killed, restart by hand, the runtime restarted (also with
  `live-restore`), reboot, an OOM, a Compose-style replacement, removing the panel with servers kept
  running and stopping them afterwards.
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
- Docker Desktop, [File sharing settings](https://docs.docker.com/desktop/settings-and-maintenance/settings/#file-sharing): `/Users`, `/Volumes`, `/private` and `/tmp` shared by default on a Mac.
- Docker, [Host network driver](https://docs.docker.com/engine/network/drivers/host/): host networking on Docker Desktop from 4.34, opt-in.
- Podman, [podman-run --sdnotify and --cgroups](https://docs.podman.io/en/latest/markdown/podman-run.1.html) and [Quadlet](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html) (Podman 4.4 or later).

## Manage-in-place follow-ups (1.43)

*As built:* `takeover.locked_from_env()` maps the itzg image's variables to server.properties keys
(its files/property-definitions.json, 79 keys, plus `ENABLE_WHITELIST`/`WHITELIST` and
`CUSTOM_SERVER_PROPERTIES`; none when `SKIP_SERVER_PROPERTIES` or `OVERRIDE_SERVER_PROPERTIES=false`).
`GET /api/servers/NAME/properties/locked` lists them, the editor greys them out, and both property
saves answer 409 when one would change. Memory and CPU fall back to the container's cgroup v2
folder (`containers.cgroup_usage`: systemd scope, `docker/<id>`, `libpod_parent/libpod-<id>`; v1 too) when
systemd has no scope. Still open: maps drawn as the files' owner, and Bedrock containers in place.

## Console shows the shutdown (1.43)

*As built:* Minecraft 1.21 saves on SIGTERM but logs nothing, so a container stop looked like a
kill (seen on the Mac, 1.41). `notify.stop_java()` sends `stop` over RCON (`rcon.send_stop`, no
wait for the answer) and waits up to 75 s for the server to end; without RCON, or when RCON
doesn't answer, nothing waits. Linux container units run `ExecStop=-+redstonepanel stop-unit NAME
$MAINPID` before `docker/podman stop` (the drop-in's ExecStop would come after it); services get
it from the drop-in's existing stop-unit; the panel image calls it in `_stop_game` before
`docker stop`. `TimeoutStopSec` 255 for every container unit. Windows panels already type `stop`.

