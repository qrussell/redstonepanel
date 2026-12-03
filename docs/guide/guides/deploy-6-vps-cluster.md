# Deployment 6: a cluster over the internet, with public-IP VPS nodes

**Who this is for:** communities that want servers close to different groups of players, or servers that don't depend on a home internet link. You rent small VPS machines with public IP addresses and manage them all from one master (at home or on a VPS too).

**The picture:** [a cluster over the internet, with public-IP VPS nodes in the deployment layouts](../../wiki/Deployment-Layouts.md#9-layout-6-a-cluster-over-the-internet-with-public-ip-vps-nodes) shows what talks to what. Read it first if you want to see the whole design; this page is the step-by-step.

## What you need

- One or more VPS machines running Ubuntu or Debian, each with a **public IP** and a **name** such as `vps1.example.org` pointing at it (a DNS A record). Bedrock needs an x86-64 VPS.
- The same RedstonePanel version everywhere.
- A master that the nodes can reach at the moment of joining (a public name for the master, or a VPN).
- Optional: the Cloudflare API token on the master, so the panel can make the DNS record for each node's name. → [Cloudflare Tunnel](network-cloudflare-tunnel.md).

## Steps

1. **Install RedstonePanel** on each VPS ([Deployment 1](deploy-1-linux.md), steps 1 and 2).
2. **Give the VPS its own certificate** for its public name: **Settings → Connection → HTTPS with my own certificate** (certbot). The master will reach it by that name and check it with the system's certificate store, so no private network is needed.
3. **Firewall on the VPS:** allow TCP **8443** (only from the master's address if you can) and the game ports from everyone. If your provider has its own cloud firewall, open the same ports there. There is no router and no port forwarding: the VPS already has the public address.
4. **On the master:** **Add a node → A node on another network**, enter the node's name (`vps1.example.org`) and make the join code. The master must be reachable by the node while it joins.
5. **On the VPS:** join with the code. After that the master calls out to the node; the node never calls the master.
6. **Bedrock on a VPS** needs its public address in `server-udp-ports`; the **Port forwarding** page shows the line to use.
7. **Join pages and Discord** stay on the master and list every VPS server's own address.
8. **Safety net:** download the cluster's nightly backup and keep a working admin on each node, so any node can be promoted if the master is lost (`sudo redstonepanel cluster promote FILE`).

**Safer variant:** put a VPN between the master and the VPS machines and keep 8443 closed: that is [Deployment 5](deploy-5-vpn-cluster.md) with VPS nodes. How the master and nodes talk: [the architecture page](../../wiki/Deployment-Layouts.md#7-how-the-master-and-the-nodes-talk).

## Check that it works

- The node is online on the Cluster page and its address is `https://vps1.example.org:8443`.
- A friend on mobile data joins a server on the VPS directly.
- 8443 on the VPS refuses a connection from an address that is not the master (if you restricted it).

## If it doesn't work

| What you see | Do this |
| --- | --- |
| The master can't reach the node | Check the name resolves, 8443 is open from the master, and the certificate is valid for that name. |
| Join says the node must give its public name | Set **HTTPS with my own certificate** on the node first. |
| Players can't connect | Open the game ports in the provider's firewall as well as the VPS's own. |

## What next

Put the master's panel and join pages on your own domain: [Cloudflare Tunnel](network-cloudflare-tunnel.md). The tunnel carries web pages only, never the game.

---

**Related:** [All deployment guides](deployments.md) · [Which network setup is mine?](network-setup.md) · [Backups and restore](backups-and-restore.md) · [Troubleshooting](../20-troubleshooting.md)
