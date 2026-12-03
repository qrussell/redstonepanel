# Deployment 5: a cluster over several places, linked by a VPN

**Who this is for:** machines in more than one place (your house, a friend's house, an office) when you don't want any panel port open on the internet. A VPN makes them look like one private network.

**The picture:** [a cluster over several places, linked by a VPN in the deployment layouts](../../wiki/Deployment-Layouts.md#8-layout-5-a-cluster-over-several-places-linked-by-a-vpn) shows what talks to what. Read it first if you want to see the whole design; this page is the step-by-step.

## What you need

- Everything from [Deployment 4](deploy-4-mixed-cluster.md).
- A VPN between the places: Tailscale (each machine gets a `100.x` address) or a WireGuard site-to-site tunnel (built into pfSense). Each machine must reach the master's VPN address, and the master must reach each node's.

## Steps

1. **Set up the VPN** and test: from each node, open `https://<master VPN address>:8443/`; from the master, check each node's VPN address answers on 8443.
2. **Make the master** as in [Deployment 4](deploy-4-mixed-cluster.md), steps 1 and 2.
3. **Make the join code with the master's VPN address**, for example `https://100.101.1.2:8443`, then join each node with it (`redstonepanel join 'CODE'` or **Settings → Cluster → Join a cluster**).
4. **Game ports are per place.** Each place keeps its own forwards on its own router (or **Open on router**). In **Port forwarding → Nodes at other places**, set each node's public address, so join pages and Discord show the right one.
5. **Moving a server between places** works, but a large world takes a while over a home upload link. Prefer cross-node backup copies to a node at a place with good upload.
6. **Open dashboard** needs your browser to reach the node; on the VPN that is normal.

## Check that it works

- Every node is online on the Cluster page and its address is a VPN address.
- From mobile data (not on the VPN) a friend can join a server at each place.
- No panel port (8080 or 8443) is forwarded on any router.

## If it doesn't work

| What you see | Do this |
| --- | --- |
| "Nodes must reach the master from a private address" | The join came from a public address. Use the VPN address in the join code. |
| A place's servers can't be reached by players | That router has no forward, or the provider uses carrier-grade NAT there. See [A basic home router](network-home-router.md). |

## What next

A rented VPS in the mix, with a public IP: [Deployment 6](deploy-6-vps-cluster.md).

---

**Related:** [All deployment guides](deployments.md) · [Which network setup is mine?](network-setup.md) · [Backups and restore](backups-and-restore.md) · [Troubleshooting](../20-troubleshooting.md)
