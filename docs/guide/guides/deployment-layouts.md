# Deployment layouts: every way to run RedstonePanel

These are the **deployment models**: pictures of everything you can build with RedstonePanel, from one machine to a cluster spread over
the internet. Find the layout that looks like yours, read its **Who this is for**, and follow the
link to its deployment guide, which is the step-by-step version written from the user guide's side. The [deployment reference](deployments.md) lists every model with links to both.

Diagrams are Mermaid, which GitHub and GitLab draw by themselves. An arrow points the way a
connection is *started*. Port numbers are the defaults.

**Contents**

1. [Which layout is mine?](#1-which-layout-is-mine)
2. [Layout 1: one Linux machine](#2-layout-1-one-linux-machine)
3. [Layout 2: one Windows PC](#3-layout-2-one-windows-pc)
4. [Linux or Windows: what differs](#4-linux-or-windows-what-differs)
5. [Layout 3: a Raspberry Pi](#5-layout-3-a-raspberry-pi)
6. [Layout 4: a cluster in one place, Linux and Windows mixed](#6-layout-4-a-cluster-in-one-place-linux-and-windows-mixed)
7. [How the master and the nodes talk](#7-how-the-master-and-the-nodes-talk)
8. [Layout 5: a cluster over several places, linked by a VPN](#8-layout-5-a-cluster-over-several-places-linked-by-a-vpn)
9. [Layout 6: a cluster over the internet, with public-IP VPS nodes](#9-layout-6-a-cluster-over-the-internet-with-public-ip-vps-nodes)
10. [Putting the panel on your own domain (Cloudflare Tunnel)](#10-putting-the-panel-on-your-own-domain-cloudflare-tunnel)
11. [What the master can and can't do on a node](#11-what-the-master-can-and-cant-do-on-a-node)
12. [Layout 7: the panel in Docker (Mac, NAS, other Linux)](#12-layout-7-the-panel-in-docker-mac-nas-other-linux)

---

## 1. Which layout is mine?

| I have… | And I want… | Layout |
| --- | --- | --- |
| One Ubuntu or Debian machine | Servers for friends or family | [1. One Linux machine](#2-layout-1-one-linux-machine) |
| One Windows PC | The same, on the PC I already have | [2. One Windows PC](#3-layout-2-one-windows-pc) |
| A Raspberry Pi | A small, always-on Java server | [3. A Raspberry Pi](#5-layout-3-a-raspberry-pi) |
| Several machines at home, some Windows, some Linux | One panel for all of them | [4. A cluster in one place](#6-layout-4-a-cluster-in-one-place-linux-and-windows-mixed) |
| Machines in more than one place (home, a friend's house, an office) | One panel, no panel port on the internet | [5. A cluster linked by a VPN](#8-layout-5-a-cluster-over-several-places-linked-by-a-vpn) |
| Rented VPS servers with public IP addresses | Servers near players, managed from one panel | [6. A cluster with public-IP VPS nodes](#9-layout-6-a-cluster-over-the-internet-with-public-ip-vps-nodes) |
| A Mac, a NAS, or a Linux that can't take a `.deb` (Fedora, Arch) | The panel in Docker | [7. The panel in Docker](#12-layout-7-the-panel-in-docker-mac-nas-other-linux) |
| Any of the above | The panel and join pages on my own web address, with no forwarded port | [Cloudflare Tunnel](#10-putting-the-panel-on-your-own-domain-cloudflare-tunnel) (an add-on to any layout) |

Terms: the **master** is the panel you manage a cluster from. A **node** is another machine it
manages. A **game server** is one Minecraft server (Java or Bedrock). A **LAN** is your home network.

Not sure yet? Start with layout 1 or 2. Any panel can become a cluster's master later without
losing its servers.

---

## 2. Layout 1: one Linux machine

**Who this is for:** one Ubuntu 24.04, 26.04, 26.10 or Debian 13 machine (an old PC, a mini PC, a
home server or a single VPS) running Java and Bedrock servers for friends, family or a small
community. It is the simplest layout and the one most people start with.

```mermaid
flowchart LR
  B["Your browser or phone"] -->|"HTTP 8080 or HTTPS 8443"| P
  subgraph M["One Linux machine"]
    P["RedstonePanel<br/>(one systemd service, runs as root)"]
    S1["Java servers<br/>minecraft-NAME.service<br/>TCP 25565 and up"]
    S2["Bedrock servers<br/>TCP 19132 and UDP gameplay port"]
    T["systemd timers<br/>backups, restarts"]
    P -->|"start, stop, files, backups"| S1
    P --> S2
    T --> S1
  end
  Pl["Players"] -->|"game ports"| S1
  Pl --> S2
```

- Every game server is its own systemd service running as the user `minecraft`. Backups and
  restarts are systemd timers, so they keep working while the panel is stopped.
- The panel's own port is for **you**. Players only ever need the game ports (and the join page
  port if you use join pages).
- Only your own machine's firewall (`ufw`) needs a change, and the panel does that by itself.
- **Optional (1.40):** any Java server can run in its own **Docker or Podman container** instead
  of as a service. It is still started by its own `minecraft-NAME.service` and uses the host's
  network, so ports and backups are the same; it sees only its own folder and brings its own
  Java. Services and containers mix freely on one machine. See
  [Choosing how a server runs](choosing-how-a-server-runs.md).

**Deployment guide:** [set it up step by step](deploy-1-linux.md) ·
**More:** [Setup guides → A](setup-guides.md#a-one-linux-machine-java-or-bedrock) ·
**Players from outside:** [Setup guides → D](setup-guides.md#d-players-from-the-internet)

---

## 3. Layout 2: one Windows PC

**Who this is for:** someone whose spare or everyday PC is the server. You install a normal Windows
installer (.msi), and the panel works the same as on Linux. Good for a household or a small group
when the PC stays on.

```mermaid
flowchart LR
  B["Your browser or phone"] -->|"HTTP 8080 or HTTPS 8443"| P
  subgraph W["One Windows PC"]
    P["RedstonePanel<br/>(Windows service, runs as SYSTEM)"]
    S1["Java servers<br/>service minecraft-NAME<br/>its own account, its own folder"]
    S2["Bedrock servers<br/>(x86-64)"]
    T["Task Scheduler<br/>backups, restarts"]
    F["Windows Defender Firewall<br/>group RedstonePanel"]
    P -->|"start, stop, files, backups"| S1
    P --> S2
    T --> S1
    P -.->|"opens game ports"| F
  end
  Pl["Players"] -->|"game ports"| S1
  Pl --> S2
```

- The panel is the Windows service **RedstonePanel**. Each game server is its own service running
  as its own account, which can reach only that server's folder.
- Servers, backups and settings are kept in `C:\ProgramData\RedstonePanel` (or the folder you chose
  in the installer).
- Keep the PC **awake** and plugged in: a sleeping PC is an offline server. The panel's **Needs
  attention** list warns about sleep and pending restarts.

**Deployment guide:** [set it up step by step](deploy-2-windows.md) ·
**More:** [Setup guides → B](setup-guides.md#b-one-windows-pc) ·
[Installation → On Windows](../01-install.md#on-windows)

---

## 4. Linux or Windows: what differs

The panel, its screens and its servers look and work the same. What changes is what runs underneath
and a few features that belong to one system.

| | **Linux** (Ubuntu, Debian, Raspberry Pi OS) | **Windows** (11, Server 2022, 2025) |
| --- | --- | --- |
| Installed with | `apt` (or `install.sh`) | the `.msi` installer |
| The panel runs as | systemd service, as root | Windows service **RedstonePanel**, as SYSTEM |
| A game server is | systemd service `minecraft-NAME`, as user `minecraft` | Windows service `minecraft-NAME`, as its own account |
| Schedules | systemd timers | tasks in Task Scheduler |
| Firewall | `ufw` | Windows Defender Firewall, rule group **RedstonePanel** |
| Updates | with the system's `apt`, or **Update now** | **Update now** or a newer installer (servers stop about a minute) |
| Where things live | `/opt/minecraft-NAME`, `/var/lib/redstonepanel`, `/var/backups/redstonepanel` | `C:\ProgramData\RedstonePanel` (or your chosen folder) |
| Who signs in | Linux accounts in the `sudo` group, and panel accounts | Windows accounts in **Administrators** (or the local group **RedstonePanel**), and panel accounts |
| Passkeys (Windows Hello, phone, security key) | No | Yes |
| Two-factor codes | Yes | Yes |
| Built-in terminal | Yes | No (open a command prompt on the PC) |
| Architectures | x86-64 and ARM64 (Bedrock x86-64 only) | x86-64 |
| Java | the system's OpenJDK, from `apt` | Eclipse Temurin, downloaded when a server needs it |
| Servers can move to the other system | Yes, Java both ways; Bedrock gets the new machine's own Bedrock program | Same. Names Windows can't hold stop a move to Windows, with a list |
| Can be a cluster master or node | Yes | Yes (1.24 or later) |

What stays the same: every server type, the console and files, backups and off-site backups,
Discord, join pages, the world map, SFTP, clusters and the API.

**Rule of thumb:** use Linux for an always-on machine that nobody sits at (it's lighter and updates
itself with the system). Use Windows when the PC is already yours and you want a normal installer.
Both are first-class.

---

## 5. Layout 3: a Raspberry Pi

**Who this is for:** a small, quiet, cheap always-on server for Java and a few friends. A Pi 4 or 5 on
64-bit Raspberry Pi OS (Debian 13) is the same as layout 1 with two limits.

- **Bedrock servers are x86-64 only**, so a Pi runs Java. Keep Bedrock on an x86-64 machine (in a
  cluster, that is a perfectly good split: see layout 4).
- A new Java server gets a 1 GB heap on machines with 3 GB of memory or less.

**Deployment guide:** [set it up step by step](deploy-3-raspberry-pi.md) ·
**More:** [Setup guides → C](setup-guides.md#c-a-raspberry-pi)

---

## 6. Layout 4: a cluster in one place, Linux and Windows mixed

**Who this is for:** you have several machines in the same house or office (a Linux home server, a
Windows gaming PC, a Raspberry Pi) and want one place to see, create, move and back up every server.
The machines can be any mix of Linux, Windows and Pi.

```mermaid
flowchart TB
  B["Your browser"] -->|"HTTPS 8443"| MP
  subgraph LAN["One LAN (your home or office)"]
    MP["MASTER panel<br/>(Linux or Windows)<br/>+ its own game servers"]
    N1["NODE 1: Linux<br/>panel 8443"]
    N2["NODE 2: Windows PC<br/>panel 8443"]
    N3["NODE 3: Raspberry Pi<br/>panel 8443"]
    MP -->|"HTTPS 8443, cluster CA<br/>API, moves, backup copies"| N1
    MP --> N2
    MP --> N3
    N1 --> G1["Java and Bedrock servers"]
    N2 --> G2["Java and Bedrock servers"]
    N3 --> G3["Java servers"]
  end
  R["Router<br/>(port forwards or UPnP)"]
  Pl["Players on the internet"] --> R
  R -->|"each machine's game ports"| G1
  R --> G2
  R --> G3
  Pl -->|"join pages (8444, master only)"| MP
```

- The **master** can run game servers too. The master reaches each **node** on its panel port, **8443**.
  Nodes never call the master or each other (apart from the single moment a node joins with a code).
- **Game servers on a node keep running** if the master is turned off, and each node's own panel
  still manages its own servers.
- Make servers on any machine (**New Server → Where**), **Move…** or **Copy…** them between
  machines, and keep **backup copies** on another machine so a dead disk costs you nothing.
- The master serves the **join pages** for every node's servers and runs the **Discord** bot for all
  of them.
- Every panel must be on the **same version**.

**Deployment guide:** [set it up step by step](deploy-4-mixed-cluster.md) ·
**More:** [Adding nodes](adding-nodes.md) · [Setup guides → F](setup-guides.md#f-a-cluster-master-and-nodes)

---

## 7. How the master and the nodes talk

### Network and ports

The master always starts the connection, over HTTPS on the node's panel port (8443), checked with
the cluster's own certificate authority (CA). One panel is the master, the rest are nodes, and each
node holds a token that lets the master do only what the allowlist says.

| From | To | Port | When |
| --- | --- | --- | --- |
| Master | Node | TCP **8443** | Always: server list, start and stop, files, backups, moves, backup copies |
| Node | Master | the master's 8443 | **Once**, when the node joins with a code |
| Your browser | Master | 8443 | Every day |
| Your browser | Node | 8443 | Only when you press **Open dashboard** on that node |
| Players | Each machine | game ports | Always |
| Players | Master | join page port 8444 | Only if you use join pages |

**Nodes never call each other**, and after joining a node never calls the master. If a node can't be
reached, the master shows it as offline and keeps working with the rest.

### Who signs in where

```mermaid
sequenceDiagram
  participant A as Admin's browser
  participant M as Master panel
  participant N as Node panel
  A->>M: sign in (master's accounts)
  A->>M: start server "survival" on the node
  M->>N: HTTPS 8443 with the node token (cluster CA)
  N-->>M: done
  M-->>A: shown in the cluster dashboard
  Note over A,N: Open dashboard on a node:
  A->>M: Open dashboard
  M->>N: ask for a one-minute, one-use sign-in ticket
  N-->>M: ticket
  M-->>A: link to the node with the ticket
  A->>N: opens the node's own panel, signed in as an admin
```

- **Accounts are per panel.** You sign in to the master with the master's accounts and manage every
  node from there. A node's own accounts only work on that node.
- **Open dashboard** (1.25) opens a node's own panel, signed in, so you don't need an account on
  it. Your **browser** goes straight to the node's 8443 for that, so the node must be reachable from
  wherever you sit. A node's owner can switch this off (**Settings → Cluster → Let the master's
  admins sign in here**).
- The browser only talks to the panel it opened; the master calls the nodes from the server side.
  Node tokens never reach a browser.
- Keep one working admin account on each node, for the day the master is down.

### Joining

1. On the master, make a **join code** (one use, valid for an hour).
2. On the node, paste the code (**Settings → Cluster → Join a cluster**, or `redstonepanel join`).
3. The node gives the master its address and a certificate request. The master signs it with the
   cluster CA and adds the node to the list.

A node that joins with the cluster CA must reach the master from a **private address** (home LAN,
or a VPN address). A node with its **own public certificate** (for example a VPS with a certbot
certificate for `vps1.example.org`) is reached by name and checked with the system's trust store
instead. That is what makes layout 6 possible.

---

## 8. Layout 5: a cluster over several places, linked by a VPN

**Who this is for:** machines in more than one place (your house, a friend's house, an office) and
you don't want any panel port open on the internet. A VPN makes them look like one private network.

```mermaid
flowchart TB
  B["Your browser"] -->|"over the VPN"| MP
  subgraph H1["Home"]
    MP["MASTER panel"]
    G0["its game servers"]
    R1["Home router<br/>game port forwards"]
  end
  subgraph H2["Friend's house"]
    N1["NODE (Windows PC)"]
    G1["its game servers"]
    R2["That router<br/>game port forwards"]
  end
  subgraph H3["Office"]
    N2["NODE (Linux)"]
    G2["its game servers"]
    R3["That router"]
  end
  MP <-->|"VPN: Tailscale, or WireGuard site to site<br/>HTTPS 8443 over the VPN address"| N1
  MP <-->|"VPN"| N2
  Pl["Players on the internet"] --> R1
  Pl --> R2
  Pl --> R3
```

- Make the join code on the master with the master's **VPN address** (for example
  `https://100.101.1.2:8443`), then join each node with it. Nothing about the panel is exposed.
- Each place keeps **its own game-port forwards** on **its own router**. Each node's servers are
  reached at that place's public address; the panel's **Port forwarding → Nodes at other places**
  holds the address of each.
- Move and copy still work between places, but a big world takes a while over a home upload link.
- **Carrier-grade NAT** at a place (an address starting 100.64 to 100.127 on the router's WAN side)
  means players can't reach servers there, VPN or not.

**Deployment guide:** [set it up step by step](deploy-5-vpn-cluster.md) ·
**More:** [Adding nodes → A node on another network](adding-nodes.md#6-a-node-on-another-network) ·
[Setup guides → D](setup-guides.md#d-players-from-the-internet)

---

## 9. Layout 6: a cluster over the internet, with public-IP VPS nodes

**Who this is for:** communities that want servers close to different groups of players, or servers
that don't depend on a home internet link. You rent small VPS machines with public IP addresses,
and the panel manages them all from one master, whether the master is at home or on a VPS too.

```mermaid
flowchart TB
  B["Your browser"] -->|"HTTPS 8443"| MP
  subgraph Home["Home or a VPS: the master"]
    MP["MASTER panel<br/>+ join pages (8444) + Discord bot"]
  end
  subgraph V1["VPS 1, public IP, name vps1.example.org"]
    N1["NODE panel 8443<br/>own certificate (certbot)"]
    G1["Java + Bedrock servers"]
    F1["Firewall: 8443 from the master,<br/>game ports from everyone"]
  end
  subgraph V2["VPS 2, public IP, name vps2.example.org"]
    N2["NODE panel 8443<br/>own certificate (certbot)"]
    G2["Java servers"]
  end
  MP -->|"HTTPS 8443 over the internet<br/>checked with the node's certificate"| N1
  MP --> N2
  N1 --> G1
  N2 --> G2
  Pl["Players"] -->|"game ports straight to each VPS"| G1
  Pl --> G2
  Pl -->|"join pages"| MP
```

How it fits together:

- **Each VPS has its own public name and certificate**, for example `vps1.example.org`, made in
  **Settings → Connection → HTTPS with my own certificate** (certbot). The master reaches the node
  by that name and trusts it through the system's certificate store, so no private network is needed.
- **Open 8443 on the VPS's firewall, only from the master's address if you can.** That is the only
  panel port on the internet, and it needs the node token and a valid certificate.
- **Game ports are open to everyone** on each VPS, because players connect straight to it. There is
  no router and no port forwarding to do: the VPS already has the public address. (VPS providers
  with their own cloud firewall need the same ports opened there too.)
- **Bedrock** on a VPS needs its public address in `server-udp-ports`; the **Port forwarding** page
  lists the line to use. Bedrock servers run on x86-64 VPS machines only.
- **The master serves the join pages** for every VPS's servers, so players have one address to
  visit and each server's own game address listed.
- **Add the node from the master:** under **Add a node → A node on another network**, enter the
  node's name and public address and make the join code. The master needs to be reachable at the
  moment of joining; after that it only calls out. If the Cloudflare token is set up on the master,
  the panel can also make the DNS record for each node's name.
- **The cheapest safe version** puts a VPN (Tailscale or WireGuard) between the master and the VPS
  machines instead of opening 8443. Then it is [layout 5](#8-layout-5-a-cluster-over-several-places-linked-by-a-vpn) with VPS nodes.
- A VPS can also be the **master**, so nothing depends on your home internet at all. Keep a
  working admin on each node and the cluster's **nightly backups** downloaded, so any node can be
  promoted if the master is lost.

**Deployment guide:** [set it up step by step](deploy-6-vps-cluster.md) ·
**More:** [Adding nodes → A node on another network](adding-nodes.md#6-a-node-on-another-network)

---

## 10. Putting the panel on your own domain (Cloudflare Tunnel)

**Who this is for:** anyone with a domain on Cloudflare who wants the panel and join pages on a
real web address with a real certificate, and no forwarded port. It is an add-on to **any** layout
above.

```mermaid
flowchart LR
  V["Visitors and you"] -->|"https://play.example.org<br/>https://panel.example.org"| CF["Cloudflare"]
  CF -.->|"carried by a connection the master opens outward (7844)"| C["cloudflared on the master"]
  C --> J["Join pages (8444)"]
  C --> P["Panel (8443)"]
  Pl["Players"] -->|"game ports, NOT through the tunnel"| G["Game servers"]
```

- **The tunnel carries web pages only, never game traffic.** The game ports still need port forwards
  (or a VPS's public address).
- **Only the master needs a tunnel.** It serves every node's join pages. Nodes stay private.
- Turn on **Require two-factor for admins** and consider **Cloudflare Access** in front of the panel.

**Guide:** [Cloudflare Tunnel](network-cloudflare-tunnel.md)

---

## 11. What the master can and can't do on a node

A master is trusted, but not completely, on purpose. A node token works only on a short list of
routes (the **allowlist**, tested in the automated tests for every route).

| The master **can** | The master **can't** |
| --- | --- |
| Create, start, stop, restart and back up game servers on a node | Change the node's users, passwords or settings |
| Edit server files and settings | Change the node's HTTPS certificate or sign-in mode |
| Move and copy servers to and from a node | Delete a server |
| Keep backup copies on a node | Reach any other node (nodes talk only to the master) |
| Sign an admin in to the node's own panel (**Open dashboard**) unless the node's owner switches it off | Hold the node's accounts: accounts are never shared between panels |

So a stolen master can control game servers but can't take over the machines. Every change is
logged with who made it.

---

## 12. Layout 7: the panel in Docker (Mac, NAS, other Linux)

**Who this is for:** a Mac with Docker Desktop or OrbStack, a NAS with Docker (Synology, QNAP,
TrueNAS SCALE, Unraid), or a Linux system that can't install the `.deb` (Fedora, Silverblue,
Bazzite, Arch). From 1.41 the panel runs there as the official image
`ghcr.io/qrussell/redstonepanel`.

```mermaid
flowchart LR
  B["Your browser"] -->|"HTTP 8080"| P
  subgraph M["One machine with Docker (host network)"]
    P["Panel container<br/>volume redstonepanel"]
    F["Socket filter<br/>(Mac only)"]
    D["Docker"]
    S1["Server container<br/>minecraft-NAME, TCP 25565"]
    S2["Server container<br/>TCP 25566"]
    P -->|"Docker API"| F --> D
    D --> S1
    D --> S2
  end
  Pl["Players"] -->|"game ports"| S1
  Pl --> S2
```

- Every server is its own Docker container next to the panel's, with its Java from an official
  image. One volume holds settings, servers and backups.
- **Host networking** (Docker Desktop 4.34+ setting, on by default in OrbStack and on Linux):
  players join at the machine's address, exactly as with layout 1.
- Schedules (backups, restarts) run inside the panel's container, so they pause while it is
  stopped, and a Mac that sleeps stops its servers.
- Java servers only for now; Bedrock needs an installed panel.
- It can be a cluster **node** of a master on 1.41 or later.

**Deployment guide:** [Run the panel in Docker](run-the-panel-in-docker.md)

---

**Related pages:** [Architecture (ports and connections)](../../wiki/Architecture.md) ·
[Setup guides](../../wiki/Setup-Guides.md) · [Adding nodes](adding-nodes.md) · [Installation](installation.md) ·
[User Manual → Clusters](../18-clusters.md)
