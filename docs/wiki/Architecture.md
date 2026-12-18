# How RedstonePanel talks to everything

Pictures of what connects to what, so you know which ports to open and which not to. The base
setup needs very little; each optional feature adds a layer, and you only pay for what you turn on.
Diagrams are Mermaid, which GitHub and GitLab draw by themselves.

**Reading the pictures:** an arrow points the way a connection is *started*. "Outgoing" means the
machine reaches out, so nothing needs opening on your router. Numbers are the default ports.

**Contents**

1. [The base: one machine](#1-the-base-one-machine)
2. [Players and your router](#2-players-and-your-router)
3. [A cluster: master and nodes](#3-a-cluster-master-and-nodes)
4. [Optional layers](#4-optional-layers)
5. [Everything outgoing, in one list](#5-everything-outgoing-in-one-list)
6. [Everything incoming, in one list](#6-everything-incoming-in-one-list)
7. [Containers: Docker and Podman](#7-containers-docker-and-podman)

---

## 1. The base: one machine

You, a browser, the panel and the game servers on one machine. Only the panel's own port is used
to manage it; the game servers are separate systemd services (Windows services on Windows).

```mermaid
flowchart LR
  B["Your browser or phone"] -->|"HTTP 8080 or HTTPS 8443"| P["RedstonePanel<br/>(runs as root / SYSTEM)"]
  P -->|"starts, stops, files, backups"| S1["Java server<br/>minecraft-NAME, TCP 25565"]
  P -->|"starts, stops, files, backups"| S2["Bedrock server<br/>TCP 19132 and UDP gameplay port"]
  P -->|"RCON, 127.0.0.1 only<br/>(Live Chat, backups)"| S1
  P -.->|"outgoing HTTPS: versions and downloads"| D["Mojang, Paper, Fabric,<br/>Modrinth, minecraft.net"]
  P -.->|"outgoing HTTPS: updates"| U["apt repository (Linux)<br/>or GitHub (Windows MSI)"]
  Pl["Players on the home network"] -->|"LAN address and game port"| S1
  Pl --> S2
```

What needs nothing opened for the panel itself: the downloads and updates are all outgoing.
RCON is only for the machine itself and is never forwarded.

## 2. Players and your router

Players outside your home reach your internet address. The router must pass each game port to the
right machine: by hand, or with UPnP (**Open on router**).

```mermaid
flowchart LR
  Pl["Players on the internet"] -->|"Java TCP 25565<br/>Bedrock TCP + UDP"| R["Your router<br/>(home router, pfSense, OPNsense)"]
  R -->|"port forward"| M1["Machine 1<br/>Java + Bedrock"]
  R -->|"port forward<br/>(another outside port)"| M2["Machine 2"]
  M1 -.->|"UPnP: SSDP UDP 1900 then the router's control port<br/>(NAT-PMP UDP 5351)"| R
  M2 -.-> R
  R -.->|"Bedrock needs the same outgoing port:<br/>static-port outbound NAT on pfSense and OPNsense"| Pl
```

- **Carrier-grade NAT** (a 100.64 to 100.127 address) or **double NAT** (a private WAN address)
  means nothing here can work; see [Setup guides → D](../guide/guides/setup-guides.md#d-players-from-the-internet).
- Players at home use the machine's LAN address; many routers don't loop the public address back.

## 3. A cluster: master and nodes

One panel is the **master**; the others are **nodes**. The master starts every connection, over
HTTPS on the node's panel port (8443), checked with the cluster's own certificate authority. Nodes
never call the master or each other, apart from the moment a node joins with its code.

```mermaid
flowchart LR
  B["Your browser"] -->|"HTTPS 8443"| MP["Master panel"]
  MP -->|"HTTPS 8443, cluster CA<br/>API, moves, backup copies"| N1["Node 1 panel (Linux)"]
  MP -->|"HTTPS 8443"| N2["Node 2 panel (Windows)"]
  N1 --> G1["its game servers"]
  N2 --> G2["its game servers"]
  N1 -. "join: one time, with a code" .-> MP
  Pl["Players"] -->|"game ports"| G1
  Pl -->|"game ports"| G2
  Pl -->|"join pages (8444)"| MP
```

- Keep **every panel on the same version**.
- The master serves the join pages for every node's servers, runs the Discord bot for all of them,
  and holds the Cloudflare token.
- Game servers on a node keep running if the master is down.
- A node on **another network** (a VPS, a friend's house) is reached by name on 8443, with its own
  certificate. A node on a **VPN** is reached on its VPN address.

## 4. Optional layers

Everything here is off until you turn it on. Each layer shows what it adds.

```mermaid
flowchart TB
  subgraph Core["Always"]
    P["Panel 8080 / 8443"]
    G["Game servers"]
  end
  subgraph Join["Join pages (optional)"]
    J["Public join port 8444<br/>pages only, no sign-in"]
  end
  subgraph CF["Cloudflare Tunnel (optional)"]
    T["cloudflared on the master<br/>outgoing UDP/TCP 7844 to Cloudflare"]
  end
  subgraph Disc["Discord (optional)"]
    DB["Bot: outgoing 443<br/>discord.com, gateway.discord.gg"]
    OA["Sign in: OAuth2 redirect to the panel or join page"]
  end
  subgraph Maps["World map (optional)"]
    MP["Panel-drawn map: nothing extra<br/>BlueMap TCP 8100, Dynmap TCP 8123"]
  end
  subgraph Files["Files (optional)"]
    SF["SFTP port 2022"]
  end
  subgraph Back["Off-site backups (optional)"]
    OB["Outgoing SSH or S3 HTTPS"]
  end
  P --> J
  P --> DB
  P --> OA
  P --> SF
  P --> OB
  G --> MP
  T -->|"web pages only"| P
  T -->|"web pages only"| J
```

| Layer | Needs from the internet | Direction | Opens a port on your router? |
| --- | --- | --- | --- |
| **Join pages** | TCP 8444 (the join port), or a proxy | Visitors → you | Yes, unless a proxy or tunnel carries it |
| **Join pages through HAProxy** | HTTPS 443 to the proxy; proxy → panel 8444 | Visitors → proxy → panel | The proxy's 443 |
| **Cloudflare Tunnel** | Outgoing 7844 to Cloudflare, API token for names | You → Cloudflare | No (web pages only; the game still needs forwards) |
| **Server names** | Cloudflare API (HTTPS) to keep DNS records | You → Cloudflare | No |
| **World map** (panel-drawn) | Nothing | Local | No |
| **BlueMap / Dynmap** | TCP 8100 / 8123 for a public web map | Visitors → you | Yes, if public |
| **Voice chat, Geyser** | UDP 24454, UDP 19132 | Players → you | Yes |
| **SFTP** | TCP 2022 | You → panel | Yes only for outside access; prefer a VPN |
| **Discord bot, /start, server list, chat** | Outgoing HTTPS 443 to Discord | You → Discord | No |
| **Sign in with Discord** | Browser redirect to your panel's or join page's address | Discord → visitor's browser → you | No (but the address must be reachable by the visitor) |
| **Off-site backups** | SSH (22 or yours) or S3 HTTPS | You → storage | No |
| **Webhook alerts** | Outgoing HTTPS to Discord or your webhook | You → webhook | No |
| **Sleep mode** | A tiny listener on the game port while asleep | Players → you | Same ports as the game |
| **Open on router (UPnP)** | SSDP UDP 1900 and the router's control port on your LAN | Machine → router | No (it makes the forwards) |
| **Phone and PWA** | HTTPS to the panel's address | Phone → panel | No (use a VPN or tunnel) |
| **Servers in containers** | Image downloads from Docker Hub (outgoing HTTPS) | You → registry | No (host network: same ports as a service) |

### The Discord data flow

```mermaid
sequenceDiagram
  participant Mc as Minecraft server
  participant P as Panel (master)
  participant D as Discord
  participant Pl as Discord member
  Mc->>P: chat line (Java log / Bedrock relay pack)
  P->>D: bot posts to the server's channel (outgoing 443)
  Pl->>D: types in the channel (Both ways)
  D->>P: gateway event (outgoing connection, Message Content Intent)
  P->>Mc: tellraw over RCON (Java) or the relay (Bedrock)
  Pl->>D: /start survival
  D->>P: interaction
  P->>Mc: start the service
```

The panel's bot opens one outgoing connection to Discord. Nothing in Discord can reach into your
network, and nothing typed in Discord can become a server command.

### The join pages' path

```mermaid
flowchart LR
  V["Visitor"] -->|"https://play.example.org/join/NAME"| X{"How does it arrive?"}
  X -->|"Cloudflare Tunnel"| T["cloudflared (outgoing 7844)"]
  X -->|"HAProxy / orange cloud"| H["Proxy: 443 forwards /join"]
  X -->|"Direct"| R["Router forward TCP 8444"]
  T --> J["Panel join port 8444"]
  H --> J
  R --> J
  J -->|"asks the server for players, at most every 30 s"| G["Game server"]
```

## 5. Everything outgoing, in one list

If the machine's firewall or a proxy only allows chosen hosts, allow these on port 443 (HTTPS)
unless noted. Only the ones for features you use matter.

| Used for | Hosts |
| --- | --- |
| Minecraft versions and Java servers | `piston-meta.mojang.com` (and the download host it points to), `api.mojang.com` (player names) |
| Paper / Purpur | `fill.papermc.io`, `api.purpurmc.org` |
| Fabric / Quilt / Forge / NeoForge | `meta.fabricmc.net`, `meta.quiltmc.org`, `maven.quiltmc.org`, `maven.minecraftforge.net`, `files.minecraftforge.net`, `maven.neoforged.net` |
| Mods and modpacks | `api.modrinth.com` and Modrinth's file host, `hangar.papermc.io`, `api.geysermc.org` (Geyser) |
| Bedrock | `net-secondary.web.minecraft-services.net` (download links) and `www.minecraft.net`; `playerdb.co` for gamertag lookups |
| Java (Windows) | Eclipse Temurin's download host (Adoptium) |
| Updates | the apt repository at `qrussell.github.io/qrussell-repo` (Linux) and GitHub releases (Windows) |
| Discord | `discord.com`, `gateway.discord.gg` |
| Cloudflare | `api.cloudflare.com`, outgoing 7844 for the tunnel, `pkg.cloudflare.com` (cloudflared's package), `1.1.1.1` and `www.cloudflare.com` to learn your public address |
| Router | your own LAN: UDP 1900 (SSDP), UDP 5351 (NAT-PMP) |
| Off-site backups | your SSH server or S3 endpoint |
| Servers in Docker or Podman | `registry-1.docker.io` and its download hosts (the `eclipse-temurin` Java images) |
| The panel's own Docker image | `ghcr.io` and its download host (`pkg-containers.githubusercontent.com`) |

A restricted network that blocks any of these makes only that feature fail, and the panel says which.

## 6. Everything incoming, in one list

| Port | Protocol | What | Forward on the router? |
| --- | --- | --- | --- |
| 8080 / 8443 | TCP | The panel (HTTP or HTTPS; a cluster uses 8443) | **No.** Use a VPN or Cloudflare Tunnel |
| 25565 (and next ones) | TCP | Java servers | Yes, for outside players |
| 19132 (and next ones) | TCP | Bedrock (NetherNet 1.26.50+) | Yes |
| each `server-udp-ports` | UDP | Bedrock gameplay | Yes, same outside and inside |
| 19132 | UDP | Older Bedrock (RakNet), Geyser | Yes if used |
| 7551 | UDP | Bedrock LAN discovery | **No**, home only |
| 24454 | UDP | Simple Voice Chat | Yes if used |
| 8444 | TCP | Join pages | Yes, unless proxy or tunnel |
| 2022 | TCP | SFTP | No, prefer a VPN |
| 8100 / 8123 | TCP | BlueMap / Dynmap | Only for a public map |
| 25575 | TCP | RCON | **Never** |

On a cluster, each machine opens its own game ports (the panel does this in `ufw` and Windows
Defender Firewall) and the master must reach each node's 8443.

## 7. Containers: Docker and Podman

On a Linux panel each Java server can run as a service (the default) or in its own Docker or
Podman container (1.40). A container server is still a `minecraft-<name>` systemd unit: the unit
starts the container, so the panel, backups and schedules treat it like any other server. It uses
the host's network, so ports, the firewall and forwards are the same as for a service.

```mermaid
flowchart LR
  P["RedstonePanel (.deb, root)"] -->|"systemctl"| U1["minecraft-survival.service"]
  P -->|"systemctl"| U2["minecraft-creative.service"]
  U1 --> J1["Java, as a service<br/>/opt/minecraft-survival"]
  U2 -->|"docker start / podman run"| C2["Container: eclipse-temurin image<br/>sees only /opt/minecraft-creative"]
  P -->|"RCON 127.0.0.1"| J1
  P -->|"RCON 127.0.0.1 (host network)"| C2
  Pl["Players"] -->|"game ports"| J1
  Pl --> C2
```

**The panel in Docker** (1.41): on a Mac, a NAS or any Linux with Docker, the panel runs as the
image `ghcr.io/qrussell/redstonepanel` with host networking. It drives Docker through the socket,
and every server is a container next to it, made from the same Java images; one volume holds
settings, servers and backups. On a Mac a small socket filter sits between the panel and Docker
and refuses containers that would mount the Mac's own folders or ask for more privileges.

```mermaid
flowchart LR
  B["Browser"] -->|"8080"| P["Panel container<br/>(volume redstonepanel)"]
  P -->|"Docker API via the socket<br/>(through the socket filter on a Mac)"| D["Docker Engine / Docker Desktop"]
  D --> C1["Server container 1"]
  D --> C2["Server container 2"]
  Pl["Players"] -->|"game ports, host network"| C1
  Pl --> C2
```

**Containers you already run** (1.41) can be imported into a normal server (copied, the old one
stopped and kept) or managed in place (the panel's unit starts the same container, with Undo).
→ [Choosing how a server runs](../guide/guides/choosing-how-a-server-runs.md) ·
[Run the panel in Docker](../guide/guides/run-the-panel-in-docker.md) ·
[Import from a Docker or Podman container](../guide/guides/import-docker-containers.md)

---

**Related pages:** [Deployment layouts](../guide/guides/deployment-layouts.md) · [Deployment guides](../guide/guides/deployments.md) · [Setup guides](../guide/guides/setup-guides.md) · [Quick start](../guide/guides/quick-start.md) ·
[Adding nodes](../guide/guides/adding-nodes.md) · [User Manual → Port forwarding](../guide/03-the-dashboard.md#port-forwarding)
