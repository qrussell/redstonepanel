# Deployment 3: a Raspberry Pi

**Who this is for:** a small, quiet, cheap always-on Java server on a Raspberry Pi 4 or 5 (64-bit Raspberry Pi OS Lite, 4 GB or more recommended). It is Deployment 1 with two limits: no Bedrock, and a smaller default heap.

**The picture:** [a Raspberry Pi in the deployment layouts](../../wiki/Deployment-Layouts.md#5-layout-3-a-raspberry-pi) shows what talks to what. Read it first if you want to see the whole design; this page is the step-by-step.

## What you need

- A Pi 4 or 5 with 64-bit **Raspberry Pi OS Lite**, preferably on an SSD (a card wears out under world saves).
- SSH turned on in the Imager's settings.

## Steps

1. **Write the OS** with Raspberry Pi Imager and boot the Pi. → [Chapter 1: On a Raspberry Pi](../01-install.md#on-a-raspberry-pi).
2. **SSH in and install** RedstonePanel as in [Deployment 1](deploy-1-linux.md).
3. **Create a Paper server** (lighter than Vanilla). A 4 GB Pi runs one server at 2 GB and keeps about 1 GB for the system. A Pi 5 needs its cooler.
4. **Bedrock players:** Bedrock servers aren't offered on a Pi (x86-64 only). Either add the Geyser bundle (**Bedrock players**) to the Java server, or run Bedrock on an x86-64 node of a cluster ([Deployment 4](deploy-4-mixed-cluster.md)).
5. **World maps:** use squaremap; drawing a vanilla map the first time can take hours.

## Check that it works

- The dashboard shows the server **Running** and **Needs attention** is empty (or you know why each item is there).
- **Port forwarding → Port check** shows the server's ports as open on this machine.
- `Needs attention` has no memory or temperature warnings.

## If it doesn't work

| What you see | Do this |
| --- | --- |
| The server is slow | Lower the player count and view distance; use Paper. |
| Bedrock deploy is refused | Expected on ARM64. Use Geyser or a cluster node. |

## What next

A Pi makes a good cluster **node** or **master** next to a bigger machine: [Deployment 4](deploy-4-mixed-cluster.md).

---

**Related:** [All deployment guides](deployments.md) · [Which network setup is mine?](network-setup.md) · [Backups and restore](backups-and-restore.md) · [Troubleshooting](../20-troubleshooting.md)
