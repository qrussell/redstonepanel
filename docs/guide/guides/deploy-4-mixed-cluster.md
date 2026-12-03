# Deployment 4: a cluster in one place, Linux and Windows mixed

**Who this is for:** several machines in the same house or office (a Linux home server, a Windows PC, a Raspberry Pi) and you want one place to see, create, move and back up every server.

**The picture:** [a cluster in one place, Linux and Windows mixed in the deployment layouts](../../wiki/Deployment-Layouts.md#6-layout-4-a-cluster-in-one-place-linux-and-windows-mixed) shows what talks to what. Read it first if you want to see the whole design; this page is the step-by-step.

## What you need

- Two or more machines, each already working as [Deployment 1](deploy-1-linux.md), [2](deploy-2-windows.md) or [3](deploy-3-raspberry-pi.md) (or a fresh install).
- **The same RedstonePanel version on all of them** (1.24 or later for a Windows member). Update the master first, then each node.
- A fixed LAN address for every machine, and correct clocks.
- The master must be able to reach each node's **TCP 8443**.

## Steps

1. **Pick the master**: the machine you'll manage from, that is usually on. It can also run servers.
2. **Make the master:** **Settings → Cluster → Make this panel a master**, name it, **Create cluster**. The panel restarts on HTTPS; open `https://<master>:8443/`. Install the cluster CA on your devices (download it under **Settings → Cluster**) to stop browser warnings.
3. **Add each node.** Install RedstonePanel on it. Allow 8443 from the master in the node's firewall (the panel opens it by itself on Windows). On the master make a **join code** (one use, one hour), or use **Find panels on your network → Add to cluster**.
4. **On the node:** **Settings → Cluster → Join a cluster**, paste the code, **Join**. Or run `sudo redstonepanel join 'CODE'` (Windows: `redstonepanel join "CODE"` in an administrator prompt).
5. **Check the Cluster page:** every member's version, system and free disk. Create servers where you want them (**New Server → Where**) and use **Move…** and **Copy…** to shift servers between machines.
6. **Backup copies:** in a server's **Backups** tab choose **Also keep a copy on** another member. Turn on **Nightly backups** of the cluster and download one now and then.
7. **Keep one working admin on each node**, for when the master is down.
8. **Players:** give each machine its own game-port forwards (or **Open on router** per machine). The master serves join pages and the Discord bot for all nodes. → [Which network setup is mine?](network-setup.md)

The full walk-through with every detail is [Adding nodes](adding-nodes.md). How the master and nodes talk: [the architecture page](../../wiki/Deployment-Layouts.md#7-how-the-master-and-the-nodes-talk).

## Check that it works

- The **Cluster** page lists every node as online with the same version.
- A server created **Where: the node** runs there.
- **Open dashboard** on a node opens its own panel, signed in.
- Turn off the master for a minute: the nodes' game servers keep running.

## If it doesn't work

| What you see | Do this |
| --- | --- |
| The code is refused | Make a new one and paste it whole. |
| The node can't be reached | Check 8443 from master to node, the node's address and firewall. |
| A feature fails only on one node | The versions differ: update master first, then each node. |
| Can't move a server to Windows | The window lists file names Windows can't hold; rename them in **Files**. |

More: [Chapter 18: Clusters](../18-clusters.md).

## What next

Machines in other places: [Deployment 5](deploy-5-vpn-cluster.md) or [Deployment 6](deploy-6-vps-cluster.md).

---

**Related:** [All deployment guides](deployments.md) · [Which network setup is mine?](network-setup.md) · [Backups and restore](backups-and-restore.md) · [Troubleshooting](../20-troubleshooting.md)
