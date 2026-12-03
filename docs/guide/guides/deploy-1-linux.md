# Deployment 1: one Linux machine

**Who this is for:** one Ubuntu 24.04, 26.04, 26.10 or Debian 13 machine (x86-64 or ARM64), for friends, family or a small community. About 20 minutes.

**The picture:** [one Linux machine in the deployment layouts](../../wiki/Deployment-Layouts.md#2-layout-1-one-linux-machine) shows what talks to what. Read it first if you want to see the whole design; this page is the step-by-step.

## What you need

- The machine, with `sudo` (or root) access and an internet connection for downloads.
- 4 GB of memory runs two small servers.
- A fixed LAN address for the machine (a DHCP reservation on your router).

## Steps

1. **Install.** Add the apt repository or run `install.sh`, then `sudo apt install redstonepanel`. → [Chapter 1: Install](../01-install.md), [Installation guide](installation.md).
2. **Sign in** at `http://<machine>:8080/` with a Linux account in the `sudo` group, or make a panel account: `sudo redstonepanel add-user NAME --role admin`. → [Chapter 2: Sign in](../02-sign-in.md).
3. **Follow the first-run guide** on the dashboard (first server, backups, HTTPS, alerts).
4. **Create a server**: Java (Vanilla, Paper, Purpur, Fabric, Quilt, Forge, NeoForge or a modpack) or Bedrock (x86-64 only). → [Quick start](quick-start.md), [Chapter 4](../04-create-or-import-a-server.md).
5. **Protect the world.** Turn on the whitelist, a backup schedule and **Needs attention** alerts. → [Backups and restore](backups-and-restore.md).
6. **Secure the panel.** Turn on [two-factor sign-in](../02-sign-in.md#two-factor-sign-in); never forward the panel's own port (8080 or 8443) to the internet.
7. **Let people in.** Same network: give them `LAN-address:port`. From the internet: choose a network setup in [Which network setup is mine?](network-setup.md).

## Check that it works

- The dashboard shows the server **Running** and **Needs attention** is empty (or you know why each item is there).
- **Port forwarding → Port check** shows the server's ports as open on this machine.
- A friend on your network joins with `LAN-address:port`.
- A restart of the machine brings the panel and the servers back by themselves (`systemctl` services start at boot).

## If it doesn't work

| What you see | Do this |
| --- | --- |
| Can't open the panel | Check `http://<machine>:8080/` from another computer and `sudo ufw status`. |
| Outside players can't join | Work through [A basic home router](network-home-router.md). |
| Bedrock refuses to deploy | Bedrock needs x86-64; see [Raspberry Pi](deploy-3-raspberry-pi.md). |

## What next

Add a second machine: [Deployment 4](deploy-4-mixed-cluster.md). Put the panel on your own domain: [Cloudflare Tunnel](network-cloudflare-tunnel.md).

---

**Related:** [All deployment guides](deployments.md) · [Which network setup is mine?](network-setup.md) · [Backups and restore](backups-and-restore.md) · [Troubleshooting](../20-troubleshooting.md)
