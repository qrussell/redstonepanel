# Deployment reference

Every way to run RedstonePanel, in one table. Each model has two documents that point at each other:

- the **architecture picture**, which shows what talks to what (in the wiki), and
- the **deployment guide**, the step-by-step setup (in the repository, updated with every release).

| # | Model | Who it is for | Architecture | Deployment guide |
| --- | --- | --- | --- | --- |
| 1 | One Linux machine | One home server or VPS for friends or a community | [picture](../../wiki/Deployment-Layouts.md#2-layout-1-one-linux-machine) | [Deployment 1](deploy-1-linux.md) |
| 2 | One Windows PC | A PC you already have, with a normal installer | [picture](../../wiki/Deployment-Layouts.md#3-layout-2-one-windows-pc) | [Deployment 2](deploy-2-windows.md) |
| 3 | A Raspberry Pi | A small always-on Java server | [picture](../../wiki/Deployment-Layouts.md#5-layout-3-a-raspberry-pi) | [Deployment 3](deploy-3-raspberry-pi.md) |
| 4 | Cluster in one place, Linux and Windows mixed | Several machines at home, one panel | [picture](../../wiki/Deployment-Layouts.md#6-layout-4-a-cluster-in-one-place-linux-and-windows-mixed) | [Deployment 4](deploy-4-mixed-cluster.md) |
| 5 | Cluster over several places, linked by a VPN | Machines at different houses, no panel port on the internet | [picture](../../wiki/Deployment-Layouts.md#8-layout-5-a-cluster-over-several-places-linked-by-a-vpn) | [Deployment 5](deploy-5-vpn-cluster.md) |
| 6 | Cluster over the internet, public-IP VPS nodes | Servers close to players, not tied to a home link | [picture](../../wiki/Deployment-Layouts.md#9-layout-6-a-cluster-over-the-internet-with-public-ip-vps-nodes) | [Deployment 6](deploy-6-vps-cluster.md) |
| + | Your own domain, no forwarded port | An add-on to any model | [picture](../../wiki/Deployment-Layouts.md#10-putting-the-panel-on-your-own-domain-cloudflare-tunnel) | [Cloudflare Tunnel](network-cloudflare-tunnel.md) |

## Reference pieces every model uses

| Topic | Where |
| --- | --- |
| Linux or Windows differences | [Architecture](../../wiki/Deployment-Layouts.md#4-linux-or-windows-what-differs) |
| How the master and nodes talk (ports, sign-in, joining) | [Architecture](../../wiki/Deployment-Layouts.md#7-how-the-master-and-the-nodes-talk) |
| What a master can and can't do on a node | [Architecture](../../wiki/Deployment-Layouts.md#11-what-the-master-can-and-cant-do-on-a-node) |
| Every port in and out | [Architecture → ports](../../wiki/Architecture.md) |
| Adding nodes in detail | [Adding nodes](adding-nodes.md), [Chapter 18: Clusters](../18-clusters.md) |
| Letting outside players in | [Which network setup is mine?](network-setup.md) |
| Backups and restore | [Backups and restore](backups-and-restore.md) |
| Problems | [Troubleshooting](../20-troubleshooting.md) |

Not sure which model? Start with the table in [Which layout is mine?](../../wiki/Deployment-Layouts.md#1-which-layout-is-mine).
