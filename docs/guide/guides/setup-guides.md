# Setup guides, start to finish

One guide for each way people run RedstonePanel. Pick the one that looks like your setup, follow it
from the top, and use the [Troubleshooting](../20-troubleshooting.md#20-troubleshooting) section of the
User Manual when something doesn't work. Each guide says which manual sections hold the details.

**Which guide?**

| I want to… | Guide |
| --- | --- |
| Run a Java or Bedrock server on one Linux machine, for friends | [A. One Linux machine](#a-one-linux-machine-java-or-bedrock) |
| Do the same on a Windows PC | [B. One Windows PC](#b-one-windows-pc) |
| Use a Raspberry Pi | [C. A Raspberry Pi](#c-a-raspberry-pi) |
| Choose a network setup | [Network setup: which one is mine?](network-setup.md) |
| Let players from the internet in | [D. Players from the internet](#d-players-from-the-internet) (home router, pfSense or OPNsense, CGNAT), or the [home router guide](network-home-router.md) |
| Run Bedrock for outside players behind pfSense or OPNsense | [E. Bedrock behind pfSense or OPNsense](#e-bedrock-behind-pfsense-or-opnsense) |
| Manage several machines from one panel | [F. A cluster](#f-a-cluster-master-and-nodes) |
| Put the panel and join pages on my own domain, with no forwarded port | [G. Cloudflare Tunnel and server names](#g-cloudflare-tunnel-and-server-names) |
| Add Discord (bot, sign-in, whitelist, chat) | [H. Discord](#h-discord), or the [Discord guides](discord-guides.md) by use case |
| Back up and keep it healthy | [I. Backups and upkeep](#i-backups-and-upkeep), or [Backups and restore](backups-and-restore.md) |

Terms: the **master** is the panel you manage a cluster from; a **node** is another machine it
manages. **LAN** is your home network; the **WAN address** is your internet address.

---

## A. One Linux machine, Java or Bedrock

*For*: Ubuntu 24.04, 26.04, 26.10 or Debian 13, on x86-64 or ARM64. About 20 minutes.

1. **Install.** On the machine, as in the manual's [Install](../01-install.md#1-install) section:
   add the apt repository or run `install.sh`, then `sudo apt install redstonepanel`.
2. **Sign in.** Open `http://<machine>:8080/` and sign in with a Linux account in the `sudo` group,
   or make a panel account with `sudo redstonepanel add-user NAME --role admin`.
3. **First-run guide.** A new panel's dashboard walks you through a first server, backups, HTTPS
   and alerts. Follow it.
4. **Create a server** (**New Server**). *Java*: pick Vanilla, Paper, Purpur, Fabric, Quilt, Forge,
   NeoForge or **From a modpack**; the panel installs the Java it needs. *Bedrock*: pick Bedrock
   (x86-64 only); it gets a TCP port and its own UDP gameplay port.
5. **Check ports.** Open **Port forwarding** and look at **Port check**. The panel opens the
   machine's firewall (`ufw`) by itself; **Needs attention** shows anything missing.
6. **Join from the same network** with `LAN-address:port`. For Bedrock 1.26.50 and later, add the
   server once through **Servers → Add Server** (address and port) before using the LAN list.
7. **Turn on what protects the world.** Whitelist (**Whitelist & Access**), a backup schedule
   (**Backups**), and **Needs attention** alerts (**Panel Settings → Notifications**).
8. **Let people in from the internet**: [guide D](#d-players-from-the-internet).

Optional next steps: HTTPS ([Panel Settings](../17-panel-settings.md#17-panel-settings-name-https-sign-in)),
two-factor sign-in ([Sign in](../02-sign-in.md#2-sign-in)), [Join pages](../03-the-dashboard.md#join-pages),
[Sleep mode](../08-maintenance.md#sleep-mode).

## B. One Windows PC

*For*: Windows 11, Windows Server 2022 or 2025 (64-bit). No WSL needed.

1. Download `RedstonePanel-x.y.z-x64.msi` from the
   [latest release](https://github.com/qrussell/redstonepanel/releases/latest). SmartScreen warns
   because the installer isn't signed yet: **More info → Run anyway**.
2. Choose where servers and backups live (default `C:\ProgramData\RedstonePanel`; no spaces in the
   folder name). Keep **Open RedstonePanel in my browser** ticked.
3. On the page that opens, **choose a password** for the account **admin**. The link works once.
   Later, sign in with a Windows account in **Administrators** (or a local group named
   **RedstonePanel**), a panel account, or a Windows Hello passkey.
4. **Keep the PC awake.** Set it to never sleep while plugged in and turn off the screen-off pause
   (see [Troubleshooting](../20-troubleshooting.md#windows-troubleshooting)). The panel warns about sleep
   and pending Windows Updates under **Needs attention**.
5. Create a server as in [guide A](#a-one-linux-machine-java-or-bedrock). Each server is a Windows service, and its ports are rules in
   Windows Defender Firewall's **RedstonePanel** group.
6. Run **Port check**. If a port is held by something invisible (WSL, Hyper-V or Docker reserved
   ranges), the panel says so.
7. Let outside players in: [guide D](#d-players-from-the-internet).

The terminal is Linux-only; use a command prompt on the PC. A Windows PC can be a cluster master or
node next to Linux machines ([guide F](#f-a-cluster-master-and-nodes)).

## C. A Raspberry Pi

*For*: a Pi 4 or 5, 64-bit Raspberry Pi OS Lite, 4 GB or more recommended.

1. Write **Raspberry Pi OS Lite (64-bit)** with Raspberry Pi Imager to an SSD if you can (a card
   wears out under world saves). Turn on SSH in the Imager's settings.
2. SSH in and install RedstonePanel as in [guide A](#a-one-linux-machine-java-or-bedrock).
3. Create a **Paper** server (lighter than Vanilla). Bedrock isn't offered on a Pi; give Bedrock
   players access with the **Bedrock players** bundle (Geyser), or run a Bedrock server on an x86-64
   node of the same cluster.
4. Memory: a 4 GB Pi runs one server at 2 GB; leave about 1 GB for the system. A Pi 5 needs its
   cooler.
5. A Pi is a good cluster **node** or **master** next to a bigger machine ([guide F](#f-a-cluster-master-and-nodes)). World maps: use
   squaremap; drawing a vanilla map the first time can take hours.

## D. Players from the internet

**Full details:** [home router guide](network-home-router.md), with a comparison of forwarding by hand and UPnP, and what to do behind carrier-grade NAT.

Players outside your home reach your **WAN address**, and the router must pass each game port to the
right machine. Choose the path that fits your router.

First, **find out what you have.** Open **Port forwarding → Your internet address → Ask the
router**. Then:

| The address you see | It means | Do |
| --- | --- | --- |
| A normal public address | You can forward ports | Path 1, 2 or 3 below |
| 100.64.x.x to 100.127.x.x | Your provider shares one address (carrier-grade NAT) | Path 4 |
| 192.168.x.x or 10.x.x.x | Another router sits in front of yours (double NAT) | Put it in bridge mode, or forward on both; else path 4 |

Give each machine a **fixed LAN address** first (a DHCP reservation in the router), or forwards break
when the address changes.

**Path 1: a home router, forwarding by hand.**
1. Open **Port forwarding**. It lists every forward: outside port, protocol, the machine's LAN
   address and inside port.
2. In your router's NAT or port-forwarding page, add each line. Java: TCP on the server port.
   Bedrock 1.26.50 and later: TCP on the server port **and** UDP on its `server-udp-ports`, outside
   and inside the same. Older Bedrock: UDP on the server port.
3. Leave RCON, 7551 and the panel's own port closed. For the panel use a VPN or a
   [Cloudflare Tunnel](#g-cloudflare-tunnel-and-server-names).
4. Test from a phone on mobile data, not at home.

**Path 2: let the panel do it with UPnP (Open on router).**
1. Turn on UPnP on the router.
2. In **Port forwarding**, tick **Open on router** for each machine (nodes are listed too; each
   machine asks the router for its own forwards).
3. Two servers on different machines that want the same port get the next free outside port, shown
   on join pages and in Discord. A Bedrock server gets your public address in `server-udp-ports`
   (`address:outside:inside`) and needs one restart from the panel when that changes.
4. Check **Check the router** and test from mobile data.

**Path 3: pfSense or OPNsense.** See **E** for Bedrock. For Java it is the same as above:
- pfSense: **Firewall → NAT → Port Forward** for each line (the panel's **How to set it up** gives
  exact values), or **Services → UPnP IGD & PCP** with one ACL line per machine.
- OPNsense: **Firewall → NAT → Port Forward**, or the `os-upnp` plugin with its ACL.
- At home, use the LAN address: these routers don't loop UPnP forwards back inside.

**Path 4: carrier-grade or double NAT.** Port forwarding can't work. Ask your provider for a public
IPv4 address or bridge mode; or run a node on a VPS ([guide F](#f-a-cluster-master-and-nodes), *A node on another network*);
or use a VPN for trusted players. A tunnel carries web pages only, never the game.

**A name instead of an address.** Use a dynamic DNS name, or [guide G](#g-cloudflare-tunnel-and-server-names)'s server names.

## E. Bedrock behind pfSense or OPNsense

pfSense and OPNsense rewrite the outgoing port of traffic from your network. Bedrock's
NetherNet connection needs that port kept the same, or outside players get as far as the trust
prompt and then an error. Most home routers don't do this; if Java works from outside and Bedrock
doesn't, treat yours like pfSense. Do this once per machine that runs Bedrock.

```mermaid
flowchart LR
  Pl["Bedrock player on the internet"] -->|"TCP 19132 and UDP 19141"| R
  subgraph FW["pfSense or OPNsense"]
    R["Port forward<br/>outside 19141 = inside 19141"]
    N["Outbound NAT, static port<br/>(a rule for this machine)"]
  end
  R --> B["Bedrock machine, 192.168.1.30<br/>server-udp-ports = 203.0.113.7:19141:19141"]
  B -->|"replies leave from the same port"| N
  N --> Pl
```

Without the static-port rule the firewall changes the reply's port, and players get as far as the
trust prompt and then an error.

1. **Forward or open the ports** ([guide D](#d-players-from-the-internet), path 2 or 3): TCP on the server port, UDP on
   `server-udp-ports`, outside and inside the same.
2. **Outbound NAT with a static port.**
   - *pfSense*: **Firewall → NAT → Outbound**, mode **Hybrid Outbound NAT**, add a rule: Interface
     **WAN**, Source the machine's address `/32`, Translation **Interface address**, tick **Static
     Port**.
   - *OPNsense*: **Firewall → NAT → Outbound**, **Hybrid outbound NAT rule generation**, add a rule
     with the same fields and **Static-port** on.
3. **`server-udp-ports` with your public address**: `PUBLIC_IP:outside:inside`, for example
   `203.0.113.7:19141:19141`. **Open on router** writes it and keeps the address current. If you
   forward by hand, set it in **Configuration** yourself, and restart the server.
4. **Test from mobile data.** At home, join with the LAN address.

If it still fails: carrier-grade NAT ([guide D](#d-players-from-the-internet)), a second router, or the allowlist: **Configuration →
allow-list** on with an empty list turns everyone away with the same error.

## F. A cluster: master and nodes

*For*: two or more machines, Linux and Windows mixed if you like. Every panel must be on the **same
version** (1.24 or later for a Windows member).

1. **Pick the master**: the machine you'll manage from, and that stays on. It can also run
   servers.
2. On the master: **Settings → Cluster → Make this panel a master**, name it, **Create cluster**.
   The panel restarts on HTTPS (8443).
3. **Add each node.** Install RedstonePanel on it and make sure the master can reach its 8443.
   On the master make a **join code** (one use, an hour), or use **Find panels on your network**
   and **Add to cluster**. On the node: **Settings → Cluster → Join a cluster** and paste it, or run
   `sudo redstonepanel join 'CODE'` (Windows: `redstonepanel join …` as administrator).
4. **Install the cluster CA** on your devices once (**Settings → Cluster**), to stop the browser
   warning.
5. **Create servers** where you want them (**New Server → Where**). **Move…** and **Copy…** on the
   **🌐 Cluster** page move servers between machines; Bedrock can't move to a Pi.
6. **Accounts are per panel.** Make your account on the master and manage everything from there;
   **Open dashboard ↗** signs you in to a node. Keep one working admin on each node.
7. **Back up the cluster**: turn on **Nightly backups** and download one now and then, so another
   panel can become master (`sudo redstonepanel cluster promote FILE`).
8. **Players.** Each node's servers are reached on the node's own LAN address. Use **Open on router**
   per machine, or forward each node's ports (the **Port forwarding** page lists them). The master
   serves join pages for every node.

**A node on another network** (a VPS, a friend's house): give it its own HTTPS name (**Settings →
Connection → HTTPS with my own certificate**), open 8443 to the master, and add it under **A node
on another network** on the master (needs the Cloudflare token for the name). Or join it over a VPN
(Tailscale, WireGuard) with the master's VPN address. Then its servers use **Nodes at other
places** for their public address, and its forwards go on its own router.

**Keep versions in step.** After updating the master, update every node. A mismatch is the cause of
"chat doesn't work on that node" and "the server list is slow".

## G. Cloudflare Tunnel and server names

*A fuller guide, with the API token step by step: [Cloudflare Tunnel](network-cloudflare-tunnel.md). Using HAProxy instead: [HAProxy](network-haproxy.md).*

*For*: the panel and join pages on your own domain with a real certificate and no forwarded port,
and a name players type for the game. You need a domain on Cloudflare.

1. **Make an API token** with two policies: **Account → Cloudflare One Connector: cloudflared →
   Edit** and **Zone → Zone → Read** and **Zone → DNS → Edit** for your domain. The manual's *Making
   the API token* lists the clicks. Paste it in **Settings → Cloudflare Tunnel**.
2. **Set up a tunnel.** Choose the domain and two names (`play.example.org` for join pages,
   `panel.example.org` for the panel) and press **Set up a tunnel**. The machine needs outgoing port
   7844 to Cloudflare.
3. Turn on **Require two-factor for admins**, and consider **Cloudflare Access** in front of the
   panel.
4. **Server names** (**Settings → Players & internet**): type a **Host name** (`minecraft.example.org`)
   and save. It's a DNS-only A record that follows your address. Optionally add names for single
   servers (Java also gets an SRV record; Bedrock players still type the port).
5. **Game ports still need forwarding** ([guide D](#d-players-from-the-internet)). A tunnel carries web pages only.
6. In a cluster only the master needs a tunnel; nodes get names under the master's card.

## H. Discord

Pick what you want Discord to do in the [Discord guides](discord-guides.md). To set up a whole community, follow the [Discord setup guide](discord-setup-guide.md): it covers the Developer Portal, the
bot, roles, Onboarding, and who may play on which server. In short:

1. Create the application and bot; set the intents.
2. Connect it in **Panel Settings → Discord**, add it to your Discord server.
3. Set **Discord access**, **Whitelist by Discord**, the server list and chat as you need.
4. Optional **Sign in with Discord**: add each redirect shown in the panel.

## I. Backups and upkeep

*The full version, including restoring after the machine is lost: [Backups and restore](backups-and-restore.md).*

1. **Schedule backups** on each server's **Backups** tab, and keep a copy off the machine: **Also keep
   a copy on** another cluster member, or **Backup storage** (SSH or S3).
2. **Try a restore** once, onto a test name.
3. **Scheduled restarts** at a quiet hour.
4. **Updates**: `sudo apt upgrade` or **Update now**; restart servers when nobody plays. Update
   every panel in a cluster.
5. Turn on **Notifications** (webhook) so a crash or failed backup tells you.
6. Review **Needs attention** and **Port check** after changes to your router or machines.

---

**Related pages:** [User Manual](../README.md) ·
[Troubleshooting](../20-troubleshooting.md#20-troubleshooting) · [Discord setup guide](discord-setup-guide.md) ·
[Installation](installation.md) · [Backup community page](community-backup-site.md) · [Community JSON reference](community-json-reference.md) · [FAQ](../../wiki/FAQ.md)
