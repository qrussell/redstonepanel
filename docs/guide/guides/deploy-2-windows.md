# Deployment 2: one Windows PC

**Who this is for:** a Windows 11 PC, or Windows Server 2022 or 2025 (64-bit Intel or AMD), that stays on. You install a normal installer and the panel works the same as on Linux. See [what differs from Linux](../../wiki/Deployment-Layouts.md#4-linux-or-windows-what-differs).

**The picture:** [one Windows PC in the deployment layouts](../../wiki/Deployment-Layouts.md#3-layout-2-one-windows-pc) shows what talks to what. Read it first if you want to see the whole design; this page is the step-by-step.

## What you need

- An administrator account for the install.
- A PC that can stay awake and plugged in.
- A fixed LAN address (a DHCP reservation).

## Steps

1. **Download** `RedstonePanel-x.y.z-x64.msi` from the [latest release](https://github.com/qrussell/redstonepanel/releases/latest). SmartScreen warns because the installer isn't signed yet: **More info → Run anyway**.
2. **Pick where servers live** (default `C:\ProgramData\RedstonePanel`; no spaces in the folder name). Leave **Open RedstonePanel in my browser** ticked, then **Finish**.
3. **Choose a password** for the account **admin** on the page that opens (the link works once). Later you can also sign in with a Windows account in **Administrators**, a member of the local group **RedstonePanel**, a panel account, or Windows Hello. → [Chapter 1: On Windows](../01-install.md#on-windows), [Chapter 2](../02-sign-in.md).
4. **Keep the PC awake**: never sleep while plugged in. The panel warns about sleep and pending Windows Updates under **Needs attention**.
5. **Create a server** as on Linux. Each server is a Windows service and its ports are rules in the **RedstonePanel** group in Windows Defender Firewall. → [Quick start](quick-start.md).
6. **Run Port check.** If something invisible holds a port (WSL, Hyper-V, Docker), the panel says so.
7. **Let people in** from the internet: [Which network setup is mine?](network-setup.md).

## Check that it works

- The dashboard shows the server **Running** and **Needs attention** is empty (or you know why each item is there).
- **Port forwarding → Port check** shows the server's ports as open on this machine.
- **Services** in Windows shows `RedstonePanel` and each `minecraft-NAME` as running.
- After a restart of Windows the servers start again.

## If it doesn't work

| What you see | Do this |
| --- | --- |
| Servers stop at night | The PC sleeps. Set sleep to Never; see [Windows troubleshooting](../20-troubleshooting.md#windows-troubleshooting). |
| A port is refused | Run **Port check**; reserved ranges are named there. |
| No terminal | By design on Windows; open a command prompt on the PC. |

## What next

Add Linux machines or a Pi: [Deployment 4](deploy-4-mixed-cluster.md). Forgot the password? In an administrator prompt: `redstonepanel reset-password admin`.

---

**Related:** [All deployment guides](deployments.md) · [Which network setup is mine?](network-setup.md) · [Backups and restore](backups-and-restore.md) · [Troubleshooting](../20-troubleshooting.md)
