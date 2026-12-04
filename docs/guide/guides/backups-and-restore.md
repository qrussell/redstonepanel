# Backups and restore: from the first schedule to a dead machine

> **For:** every admin. A backup you have never restored is a hope, so this guide ends with the
> restore.
> **You end up with:** scheduled backups, a copy somewhere other than the machine, an alert when a
> backup fails, and a practiced way back, even if the machine is lost.
> **Time:** about 30 minutes, plus 10 minutes for the first restore test · **You need:** admin
> sign-in, and for the off-site step an SSH server or S3-compatible storage (or a second machine in
> a cluster).

## How the layers fit

| Layer | Survives | Needs |
| --- | --- | --- |
| **1. Scheduled backups** on the machine | A bad update, a griefer, a wrong command | Nothing |
| **2. A copy on another cluster member** | Losing the machine's disk | A cluster (1.16.8 or later on every member) |
| **3. An off-site copy** (SSH or S3) | Losing the machine, the house | An SSH server with `rsync`, or S3-compatible storage |

Use layer 1 for everything, layer 3 for anything that matters, and layer 2 as well when you have a
cluster. Pick layer 2, layer 3 or both.

## Before you start

- Decide how many days you could stand to lose. Hourly is for a busy server, daily is the usual
  default.
- Know where it goes: backups are `.tar.gz` files in `/var/backups/redstonepanel/<server>/` (root
  only). Check that the disk has room for the number you keep.
- Turn on the alert so you hear about failures (below).

## Steps

### 1. Schedule backups on the machine

On the server's **Backups** tab:

1. Tick **Automatic backups**.
2. Choose how often: hourly, every 6 or 12 hours, daily, or every Sunday.
3. Choose the time and how many scheduled backups to **Keep**. Optionally **Also delete them after** a
   number of days. The newest backup always stays.
4. **Save schedule**. **Next backup** shows when it runs. The time is the **server's clock**, usually
   UTC.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/backups.png"><img src="../images/backups.png" width="620" alt="A Java server's Backups tab: schedule, Keep, Back up now and the list of backups"></picture>

What to know: each schedule is a systemd timer, so backups happen while the panel is stopped; a
machine that was off runs the backup at boot. A running Java server is paused saving over RCON while
it's copied (open **Live Chat** once if RCON isn't set up); Bedrock uses `save hold` and `save
resume`. Only **Scheduled** backups are pruned; **Manual** and **Before restore** backups stay until
you delete them.

### 2. Get told when something fails

**🛡️ Settings → Alerts & Discord → Notifications**: tick **Backup failed** and **Backup copy to another
member or storage failed**, and send a test. See [Discord alerts](discord-alerts.md). The dashboard's
**Needs attention** lists a failed backup too.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/notifications.png"><img src="../images/notifications.png" width="620" alt="Notification settings: tick Backup failed and the copy-failed alert"></picture>

### 3. Keep a copy off the machine

#### On a cluster: Also keep a copy on another member

1. On the master, open the server's **Backups** tab and choose **Also keep a copy on**: the master or
   another node.
2. The master copies each backup there within a few minutes (straight away after **Back up now**) and
   checks it arrived whole with SHA-256. A node's backup going to another node passes through the
   master.
3. Copies are kept in `/var/backups/redstonepanel/remote/<member>/<server>/` on the member that holds
   them, with the same **Keep** as the server's own.
4. A failed copy shows under **Needs attention**; the master retries every few minutes.

#### Anywhere: off-site copies to SSH or S3

1. **🛡️ Settings → Backups & files → Backup storage → Add storage**:
   - **SSH server (rsync):** the host, port, user and folder. Add the line under **This panel's SSH
     key** to `~/.ssh/authorized_keys` of that user on the SSH server. That machine needs `rsync`
     (`sudo apt install rsync`).
   - **S3-compatible** (Backblaze B2, Wasabi, Cloudflare R2, MinIO, AWS S3): endpoint, bucket,
     optional folder, region (`auto` for R2), access key and secret key that can read, write, list and
     delete in that bucket.
2. **Test** writes a small file, lists it and deletes it, and says which step failed.
3. **Scheduled copies to keep** and **Delete copies after (days)** can differ from the server's own,
   for example 7 on the machine and 30 days off it. Manual copies stay until you delete them.
4. Leave **Copy every server's backups** on, or untick it and tick the storage on each server's
   **Backups** tab.
5. In a cluster, add the storage on **each node's own panel**; the master can't change a node's settings.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/backup-storage.png"><img src="../images/backup-storage.png" width="620" alt="Backup storage settings: an SSH server and S3-compatible storage"></picture>

Copies start in the background straight after each backup, even while the panel is stopped, and the
panel checks every few minutes for anything missing. Each copy is checked with SHA-256 on arrival and
again before restore.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/offsite-copies.png"><img src="../images/offsite-copies.png" alt="Off-site copies on the Backups tab"></picture>

## Restore

### Put a world back on the same server

1. Open the server's **Backups** tab and find the backup. **Made by** shows the server software and
   Minecraft version that wrote it.
2. **Restore** (admins): the server stops, its world is replaced, and it starts again. The world being
   replaced is saved first as a **Before restore** backup, so you can undo a restore by restoring that
   one.
3. A Java backup made by a newer Minecraft than the server now runs isn't restored, because the older
   version would damage the world. Update the server first.

### A server you removed

**♻️ N removed servers: restore** in the sidebar (or **➕ New Server → Removed servers**) brings back a
server uninstalled with **Keep World**: same name, its old port unless another server took it, its
schedule. See [Restore a removed server](../15-restore-a-removed-server.md#15-restore-a-removed-server).

### The machine is gone (off-site copy)

1. Install RedstonePanel on the new machine.
2. **Backup storage**: add the same storage (for SSH, add the new panel's key on the storage too).
3. **➕ New Server → From backup storage → Choose a backup…**: it lists every backup there, from every
   panel that copies to it. Pick one and **Import from backup storage**. The copy is downloaded and
   checked, the server is set up with its old name if it's free (otherwise `-2`, `-3`…), its server
   software is downloaded again, and it starts.

### The machine is gone (cluster copy)

1. Make a new server of the **same edition and version** on another member.
2. On its **Backups** tab, **Use a copy of another server's backup…**.
3. **Put back** the copy you want, then **Restore**.

### Take just the world

**World library** can keep worlds apart from servers, and **From backup storage** brings one back
also on a new machine. See [User Manual: World library](../10-worlds-and-maps.md#the-world-library-page).

## Test it: practice a restore

Do this once now and monthly after.

1. Pick a server with an off-site copy.
2. **➕ New Server → From backup storage**, pick its newest backup and import it. The original keeps
   running; the copy gets a different name (for example `minecraft-java-2`) because the old one is
   taken, and a free port.
3. Open the copy's **Overview**: check the version, world and players' data; start it and join.
4. When you're done, uninstall the test server. Choose to delete its world, not to keep it.

Without off-site storage, restore in place during a quiet hour: take **Back up now**, then
**Restore** an older backup, and confirm the **Before restore** backup it makes.

## Weekly and monthly

| When | Check |
| --- | --- |
| Weekly | The newest backup exists and its size looks right. The dashboard shows no failed copies. |
| Monthly | A restore into a test server (above). Disk space for backups and copies. |
| After a panel or router change | **Needs attention** and the backup alert test. |

## If something doesn't work

| What you see | Do this |
| --- | --- |
| A backup says it was copied live | That Java server has no RCON. Open **Live Chat** once. |
| A copy on another member failed | Check that member is up and has free disk. It's in **Needs attention**. |
| Off-site backups fail | Check the storage's address and keys under **Backup storage**, press **Test**, and check the machine can reach it. For SSH, **Forget host key** if that machine was reinstalled. |
| Restore refused: backup made by a newer version | Update the server first, then restore. |
| The disk fills | Lower **Keep**, or move backups to bigger storage. Manual backups don't prune: delete old ones. |
| Backups seem to run at the wrong time | The time is the **server's clock** (usually UTC), not your browser's. |

## Related

[Server maintenance: backups](server-maintenance.md#3-backups) · [Setup guide I](setup-guides.md#i-backups-and-upkeep) ·
[User Manual: Backups](../09-backups.md#9-backups) ·
[Off-site copies](../09-backups.md#off-site-copies-ssh-or-s3-storage) ·
[Backup storage](../17-panel-settings.md#backup-storage) · [Troubleshooting](../20-troubleshooting.md#backups-troubleshooting)
