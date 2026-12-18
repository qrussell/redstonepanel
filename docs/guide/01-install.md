[← Guide home](README.md) · [2. Sign in ›](02-sign-in.md)

# 1. Install

RedstonePanel runs on **Ubuntu 24.04, 26.04 or 26.10**, **Linux Mint 22 or 23**, **Debian 13** and
**64-bit Raspberry Pi OS** (on a Raspberry Pi 4 or 5), on x86-64 and ARM64 machines. On ARM64, including every
Raspberry Pi, it runs **Java servers only**, because Mojang makes Bedrock Dedicated Server for
x86-64 only (see [On a Raspberry Pi](#on-a-raspberry-pi)). Ubuntu 25.04 and 25.10 still work
but no longer get updates; Debian 12, Linux Mint 21 and 32-bit systems aren't supported. From 1.22 there is also
a Windows installer (see [On Windows](#on-windows)), and from 1.41 a Docker image for a Mac, a NAS or
any other Linux with Docker (see [On a Mac, a NAS or another Linux](#on-a-mac-a-nas-or-another-linux-the-docker-image)). On Linux, the quickest way is
the installer, which adds
the signed qrussell-repo apt repository (checking its key) and installs the panel:

```bash
curl -fsSL https://raw.githubusercontent.com/qrussell/redstonepanel/main/install.sh | sudo sh
```

Or do the same by hand, so that `apt upgrade` brings each new version:

```bash
sudo apt install -y curl ca-certificates
curl -fsSL https://qrussell.github.io/qrussell-repo/deb/qrussell-repo.gpg | sudo tee /usr/share/keyrings/qrussell-repo.gpg >/dev/null
echo "deb [signed-by=/usr/share/keyrings/qrussell-repo.gpg] https://qrussell.github.io/qrussell-repo/deb ./" | sudo tee /etc/apt/sources.list.d/qrussell.list
sudo apt update
sudo apt install redstonepanel
```

The package doesn't install Java. The first time you create a Java Edition server, the panel
offers to install the Java that Minecraft version needs (see [Java versions](08-maintenance.md#java-versions)),
so a machine that only runs Bedrock never gets Java.

**Docker or Podman for some servers (optional).** A Java server can also run in its own Docker or
Podman container instead of as a service (1.40), with its Java from an official image. The panel
has **Install Docker** and **Install Podman** buttons, so there is nothing to install now. Which to
pick: [Choosing how a server runs](guides/choosing-how-a-server-runs.md).

Install `ufw` too if you want the panel to open each game server's ports in the firewall for
you: TCP for Java, and for Bedrock (NetherNet, the default since Bedrock 1.26.50, also when
server.properties has no `transport` line) TCP on its port, UDP on its `server-udp-ports` and
UDP 7551 for LAN discovery. A Bedrock server set to `transport=raknet` gets UDP on its port and
its IPv6 port instead. It follows port and transport changes you make in Configuration, and
closes the ports again when the server is removed (7551 stays open while another NetherNet
server needs it). If you edit server.properties by hand, the panel moves the rules within two
minutes or when you open the dashboard. The dashboard also names any game-port rule that no
server uses, with the command to close it.

**Updating.** When a new version is out, the dashboard's **Needs attention** says so and the
**Host** card shows **Update now** (admins). Click it: the panel updates its package with apt,
restarts, and the page reloads by itself, usually within a minute. Game servers keep running.
The progress box has a **Hide** button (or ✕): the update carries on in the background, with a small
progress note in the corner of the page that reopens the box with **Details**, and the panel stays
usable. The same goes for **Update now** on a node's card.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/update-progress.png"><img src="images/update-progress.png" alt="The dashboard with Update now's box hidden: a progress note in the bottom right corner"></picture>

**Check for updates** on the Host card asks apt straight away instead of waiting for the daily
check. From a terminal, `sudo redstonepanel upgrade` does the same, or use
`sudo apt update && sudo apt upgrade`.

The panel then runs as the `redstonepanel` service on port **8080**. Open
`http://<server>:8080/` in a browser.

## On a Raspberry Pi

Use a **Raspberry Pi 4 or 5**, ideally with 4 GB of memory or more.

1. In **Raspberry Pi Imager**, choose **Raspberry Pi OS Lite (64-bit)**, write it to an SSD or
   a microSD card, and turn on SSH in the settings it offers before writing. An SSD (USB 3, or
   NVMe on a Pi 5) is faster and lasts longer than a card under world saves and backups.
2. Start the Pi, sign in over SSH, and run the installer above.
3. Open `http://<pi>:8080/` and create a **Paper** server: it uses noticeably less CPU than
   Vanilla, which matters on a Pi.

**Bedrock** isn't offered: the **New Server** dialog shows it greyed out with the reason, and a
Bedrock backup can't be imported. To let Bedrock players join, add the **Bedrock players**
bundle (Geyser) to a Java server (see [Finding mods and plugins](12-mods-plugins-and-add-ons.md#finding-mods-and-plugins)).
In a cluster, a Pi can be the master or a node next to an x86-64 machine that runs the Bedrock
servers; a Bedrock server can't be moved to a Pi.

**Memory.** A new Java server may use up to 2 GB (1 GB on a machine with 3 GB or less);
**Overview → Max RAM** shows it. Leave about 1 GB for the system:

| Pi | What fits |
| --- | --- |
| 2 GB | Not recommended: one small server, which gets 1 GB. |
| 4 GB | One server at 2 GB, for about 5 to 10 players. |
| 8 GB | Two or three servers at 2 GB, or one at 4 to 5 GB. |
| 16 GB | Several servers; the CPU is the limit. |

To change a server's memory, use **Maintenance → [Memory and limits](08-maintenance.md#memory-and-limits)**.
On a machine with 3 GB or less (a 2 GB Pi reports about 1.8 GB) the panel keeps 768 MB for the
system instead of 1 GB, so the default 1 GB heap still fits. Updates and moves keep the setting.

**Java.** Raspberry Pi OS (like Debian 13) packages Java 21 and 25, which run Minecraft 1.17 and
newer. For older versions, which ask for Java 8, the panel says the Pi doesn't have it and
offers Java 21, which some old versions and modpacks don't start on.

**World maps.** For a plugin server use squaremap, which is light enough for a Pi; the panel
suggests it there. Drawing a vanilla server's map works on a Pi 4 or 5 with 4 GB or more, but
the first drawing can take hours (see [World map](10-worlds-and-maps.md#world-map-130)).

**Cooling.** A Pi 5 needs its active cooler (or a case with a fan) to run a server all day
without slowing itself down.

## On Windows

From 1.22 RedstonePanel also installs on **Windows 11** and **Windows Server 2022 or 2025**
(64-bit Intel or AMD) with its own installer, no WSL needed. From 1.23 it runs everything one
computer needs: Java servers of every type and Bedrock servers, with backups and off-site
copies, schedules, the console, Live Chat, the file manager, add-ons, the firewall, memory and
processor limits, crash explanations, webhooks, two-factor sign-in and **Update now**. From 1.24
it is no longer a preview: a Windows PC can be a cluster's master or one of its nodes, next to
Linux machines (see [Clusters](18-clusters.md#18-clusters)), and [SFTP](11-files.md#sftp-filezilla-winscp) works there
too. The [terminal](03-the-dashboard.md#terminal) is Linux-only by design: on Windows, open a command prompt on
the PC.

1. Download `RedstonePanel-x.y.z-x64.msi` from the
   [latest release](https://github.com/qrussell/redstonepanel/releases/latest) and open it.
   The installer isn't signed yet, so SmartScreen says **Windows protected your PC**: choose
   **More info**, then **Run anyway**. The release lists the file's SHA-256 next to it.
2. The installer asks where servers, backups and settings are kept. The default is
   `C:\ProgramData\RedstonePanel`; the folder's name can't have a space in it.
3. Leave **Open RedstonePanel in my browser** ticked and click **Finish**. On a first install
   the browser opens a page to **choose a password** for the panel account **admin** (from 1.24;
   the link works once, for 7 days, and only for you). Type it twice and click
   **Set Password and Sign In**. If you skip it, the random password is in `first-sign-in.txt`
   in that folder (open it as an administrator); choosing your own deletes that file. Later,
   open **RedstonePanel** from the Start menu; it follows the panel if you change its port or
   turn on HTTPS, and (from 1.38.8) signs you in with one click as your Windows account; see
   [One click from the Start menu](02-sign-in.md#one-click-from-the-start-menu-windows). You can also sign in with your own Windows account if it is in
   **Administrators**, or in a local group named **RedstonePanel** that you make, and add
   **Windows Hello** (face, fingerprint or PIN) to skip the password; see
   [Windows Hello](02-sign-in.md#windows-hello-passkeys). A Microsoft account signs in with its email
   address and its Microsoft account password; the Windows PIN is not a password Windows checks
   for other programs. If you never use a password (a passwordless Microsoft account), sign in
   as **admin** once and add Windows Hello there. Windows accounts always sign in as admins; for
   people who should only run some servers, make panel accounts under **Users**.

Java (Eclipse Temurin) is downloaded the first time a server needs it. Each game server is a
Windows service (`minecraft-<name>`) running as its own account that can reach only its own
folder; schedules are tasks under **RedstonePanel** in Task Scheduler, and game ports are rules
in the **RedstonePanel** group in Windows Defender Firewall. To update, click **Update now** on
the dashboard (from 1.23; game servers stop for about a minute), or run the newer installer.
Needs attention also warns when the PC is set to sleep, when Windows Update waits to restart it,
and when a server's port is in a range Hyper-V, WSL or Docker Desktop reserved. To remove it, use **Settings → Apps → Installed apps**. Your worlds and backups stay
in the folder from step 2. More detail is in the wiki's
[Installation](https://github.com/qrussell/redstonepanel/wiki/Installation#on-windows)
page.

If the machine already runs Minecraft servers that something else set up, **New server** lists
them under **Found on this computer** (see [section 4](04-create-or-import-a-server.md#4-create-or-import-a-server)).

## On a Mac, a NAS or another Linux (the Docker image)

From 1.41 the panel also comes as a Docker image, for **macOS** (Docker Desktop 4.34 or later, or
OrbStack, on Intel and Apple silicon), **NAS boxes** (Synology, QNAP, TrueNAS SCALE, Unraid) and
**Linux systems that can't take a `.deb`** (Fedora, Silverblue, Bazzite, Arch). Every server
runs in its own Docker container next to the panel's, and one volume holds everything.

On Linux, with Docker Engine 26 or later:

```bash
docker run -d --name redstonepanel --restart unless-stopped --network host \
  -e RP_SELF=redstonepanel -e TZ=Europe/London \
  -v redstonepanel:/var/lib/redstonepanel \
  -v /var/run/docker.sock:/var/run/docker.sock \
  ghcr.io/qrussell/redstonepanel:1
docker logs redstonepanel
```

On a Mac:

1. Install Docker Desktop and turn on **Settings → Resources → Network → Enable host
   networking**, then **Apply & restart** (OrbStack has it on).
2. Save [compose.mac.yaml](../../packaging/docker/compose.mac.yaml), set your time zone (`TZ`) in
   it, and run `docker compose -f compose.mac.yaml up -d`.
3. Open `http://localhost:8080`.

The first start prints the `admin` password and a link to choose your own (`docker logs
redstonepanel`). Updating, backups, joining a cluster, security and troubleshooting:
[Run the panel in Docker](guides/run-the-panel-in-docker.md).

## On Windows with WSL

For Bedrock servers, modpacks and clusters on a Windows PC before the Windows version has them,
RedstonePanel also runs in Ubuntu under WSL. Install **Ubuntu 24.04**
(`wsl --install -d Ubuntu-24.04` in PowerShell), open it, and run the installer above inside
it. Ubuntu under WSL starts systemd by default, which the panel and its game servers need. If
`ps -p 1 -o comm=` doesn't print `systemd`, add `systemd=true` under `[boot]` in
`/etc/wsl.conf` and run `wsl --shutdown` in PowerShell.

The panel then opens in your Windows browser at `http://localhost:8080/`, and creating servers
works as usual. Players on other PCs, though, can't reach them yet: by default WSL keeps Ubuntu
behind its own private network. To let them in:

1. **Turn on mirrored networking** (Windows 11 22H2 or newer). Put this in
   `%UserProfile%\.wslconfig`, then run `wsl --shutdown`:

   ```ini
   [wsl2]
   networkingMode=mirrored
   ```

   Ubuntu then shares your PC's network address. Players connect to your **Windows PC's IP
   address** (from `ipconfig`) and the port shown on the server's **Overview**.

2. **Allow the game ports through the Hyper-V firewall** that sits in front of WSL. In an
   admin PowerShell, for example for the first Bedrock server:

   ```powershell
   New-NetFirewallHyperVRule -Name "MinecraftTCP" -DisplayName "Minecraft TCP" -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol TCP -LocalPorts 19132
   New-NetFirewallHyperVRule -Name "MinecraftUDP" -DisplayName "Minecraft UDP" -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol UDP -LocalPorts 19140,7551
   ```

3. **Allow the same ports in Windows Defender Firewall**, and make sure Windows treats your
   network as **Private**:

   ```powershell
   New-NetFirewallRule -DisplayName "Minecraft TCP" -Direction Inbound -Protocol TCP -LocalPort 19132 -Action Allow
   New-NetFirewallRule -DisplayName "Minecraft UDP" -Direction Inbound -Protocol UDP -LocalPort 19140,7551 -Action Allow
   ```

**Which ports?** A **Java** server needs TCP on its port (25565 for the first one). Current
**Bedrock** servers use the NetherNet transport: TCP on their `server-port` (19132 for the
first), UDP on their `server-udp-ports` (both in **Configuration**) and UDP 7551 for LAN
discovery. Opening only UDP 19132, as older Bedrock guides say, isn't enough. Each new server
gets its own ports, so add rules for those too. To open the panel from other PCs, allow TCP
8080 (or 8443 with HTTPS) the same way. If `ufw` is active inside Ubuntu, the panel opens the
game ports there as usual; the Windows firewalls still need their own rules.

**Keep in mind:**

- **WSL can stop Ubuntu when nothing on Windows is using it**, for example a while after you
  close the last Ubuntu window, and it only starts after you sign in to Windows. Your game
  servers stop with it. For servers that are always up, keep an Ubuntu window open, or use a
  real Ubuntu machine or VM.
- For players outside your home, forward the same ports on your router to your **Windows
  PC's** IP address.

---

[← Guide home](README.md) · [2. Sign in ›](02-sign-in.md)
