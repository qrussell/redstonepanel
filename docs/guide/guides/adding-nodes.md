# Adding panel host nodes

A **node** is another machine running RedstonePanel that one **master** panel manages. You make
servers on any of them, move servers between them and back them up to each other, all from the
master. Linux, Windows and Raspberry Pi machines can be mixed.

**Contents**

1. [Before you start](#1-before-you-start)
2. [Make the master](#2-make-the-master)
3. [Add a Linux node](#3-add-a-linux-node)
4. [Add a Windows node](#4-add-a-windows-node)
5. [Add a Raspberry Pi](#5-add-a-raspberry-pi)
6. [A node on another network](#6-a-node-on-another-network)
7. [Players and the router](#7-players-and-the-router)
8. [After joining](#8-after-joining)
9. [If it doesn't work](#9-if-it-doesnt-work)

---

## 1. Before you start

- **The same version everywhere.** Install the same RedstonePanel version on the master and every
  node (a Windows member needs 1.24 or later). Mismatches cause odd failures such as chat not
  working on a node or a slow server list. Update the master first, then each node.
- **Fixed addresses.** Give every machine a fixed LAN address (a DHCP reservation).
- **The master must reach each node's panel port.** That is 8443 (HTTPS), master to node. Nodes
  never connect to the master, except once while joining. See the
  [Architecture](../../wiki/Architecture.md#3-a-cluster-master-and-nodes) picture.
- **Accounts are per panel.** You manage the cluster from the master with the master's accounts; a
  node's own accounts only work on that node.
- **Clocks.** Keep the time right on each machine (certificates are time-sensitive).
- **Pick the master:** a machine that is usually on. It can also run servers.

## 2. Make the master

1. Open the master's panel → **Settings → Cluster → Make this panel a master**.
2. Name the cluster and **Create cluster**. The panel restarts on HTTPS (port 8443); open it again at
   `https://<master>:8443/`.
3. Optionally install the **cluster CA** on your devices (download it under **Settings → Cluster**)
   so the browser stops warning.

## 3. Add a Linux node

1. On the node: install RedstonePanel (see the [Quick start](quick-start.md)); a fresh install with
   no servers is fine.
2. Allow **TCP 8443** from the master in the node's firewall.
3. On the master: **Settings → Cluster → make a join code**, or **Find panels on your network** and
   **Add to cluster**. A code works once and expires in an hour.
4. On the node: **Settings → Cluster → Join a cluster**, paste the code, **Join**. Or in a terminal:

   ```bash
   sudo redstonepanel join 'THE-CODE'
   ```
5. The node appears in the master's sidebar with a 🌐 name and on the **Cluster** page.

## 4. Add a Windows node

1. Install the MSI on the node (see [Setup guides → B](setup-guides.md#b-one-windows-pc)) and keep the
   PC awake.
2. The panel opens **TCP 8443** in Windows Defender Firewall by itself when the PC creates or joins
   a cluster (from 1.24.1).
3. On the master make a join code. On the PC: **Settings → Cluster → Join a cluster**, or in a command
   prompt opened as administrator: `redstonepanel join "THE-CODE"`.
4. A Linux master can manage a Windows node and the other way round. Java servers move both ways;
   Bedrock servers get the new machine's own Bedrock program when moved. File names Windows can't
   hold stop a move to Windows, with a list.

## 5. Add a Raspberry Pi

Same as a Linux node. A Pi can run Java servers (and Paper plugins) but not Bedrock, so keep Bedrock on
an x86-64 machine in the cluster. Bedrock servers can't be moved to a Pi.

## 6. A node on another network

For a VPS or a friend's house, where the master can't reach a private address.

- **With Cloudflare.** On the master, under **Add a node → A node on another network**, enter the
  node's name (`vps1.example.org`) and its public address, and make the join code. On the node set
  **Settings → Connection → HTTPS with my own certificate** for that name, open 8443 (only from the
  master if you like), then join. This needs the Cloudflare API token on the master.
- **With a VPN** (Tailscale, WireGuard). Make the join code with the master's VPN address; no panel
  port is open to the internet.

The node's servers are then reached on **its own address**, and its forwards go on **its own router**
(see **Port forwarding → Nodes at other places**).

## 7. Players and the router

- Every machine needs its own game-port forwards (or **Open on router** per machine). The **Port
  forwarding** page lists them for every node.
- **The NAT caveat.** One internet address sends each outside port to only one machine. If two
  machines both use 25565, one forward wins: use **Open on router** (it gives the second machine
  another outside port), change a port, or use name routing.
- **pfSense and OPNsense** rewrite the outgoing port, which breaks Bedrock from outside. Each machine
  with Bedrock servers needs its own **static-port outbound NAT** rule and its public address in
  `server-udp-ports`. See [Setup guides → E](setup-guides.md#e-bedrock-behind-pfsense-or-opnsense).
- A node behind **carrier-grade NAT** can't be reached from outside however you set the router.
- The master serves the **join pages** for every node's servers and runs the **Discord** bot for them.

## 8. After joining

1. **Cluster** page: check each member's version, system and free disk.
2. Create a server on the node (**New Server → Where**) or **Move…** one there.
3. **Backup copies:** in a server's **Backups** tab choose **Also keep a copy on** another member.
4. **Nightly backups** of the cluster (under **Settings → Cluster**), and download one now and then.
5. Keep a working admin on each node, for when the master is down.

## 9. If it doesn't work

| What you see | Do this |
| --- | --- |
| The code is refused | Make a new one (one use, one hour) and paste it whole. |
| The node can't be reached | Check 8443 from the master to the node, the node's address, and the node's firewall. |
| Certificate errors | Check both clocks; the master's address in the code must be reachable from the node. |
| A feature fails only on a node | Versions differ: update the master and every node. |
| The server list is slow | Update the master (fixed in 1.34.2). |
| Chat settings are missing on a node | They exist only on the master's Discord card. |
| Can't move a server to Windows | The window lists file names Windows can't hold; rename them in **Files**. |

More in [Troubleshooting → Clusters](../20-troubleshooting.md#clusters-troubleshooting).

---

**Related:** [User Manual → Clusters](../18-clusters.md#18-clusters) ·
[Setup guides → F](setup-guides.md#f-a-cluster-master-and-nodes) · [Architecture](../../wiki/Architecture.md)
