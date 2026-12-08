[← Guide home](README.md) · [‹ 8. Maintenance: templates, export, update, uninstall](08-maintenance.md) · [10. World & Maps ›](10-worlds-and-maps.md)

# 9. Backups

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/backups.png"><img src="images/backups.png" alt="Backups tab, Java server"></picture>

**Set up automatic backups**

1. Tick **Automatic backups**.
2. Choose how often: every hour, every 6 or 12 hours, every day, or every Sunday.
3. Choose the time and how many scheduled backups to **Keep**. Optionally, **Also delete them
   after** a number of days ("keep 7, and none older than 14 days"); the newest backup always
   stays, so a server that has been stopped for a month still has one.
4. Click **Save schedule**. **Next backup** shows when the next one will run.

The time is the **server's clock**, and the form shows its time zone (UTC on most servers). A
"04:00" backup on a UTC server runs at 04:00 UTC, whatever time your browser shows.

**How it works**

- Each schedule is a systemd timer (`redstonepanel-backup@<server>.timer`), so backups happen
  even while the panel itself is stopped. If the machine was off at backup time, the backup
  runs when it boots.
- Running servers are copied consistently:
  - **Java:** the panel pauses saving over RCON while the files are copied. A Java server
    without RCON is copied while it runs, and the panel warns you; open its **Live Chat** tab
    once to set RCON up.
  - **Bedrock:** the server's own `save hold` / `save resume` commands are used.
- A backup is a `.tar.gz` of the server folder: the world, `server.properties`, operators,
  allowlist and so on. It leaves out what can be downloaded again (`server.jar`,
  `bedrock_server`, Bedrock's built-in packs) and logs.
- Backups are stored in `/var/backups/redstonepanel/<server>/`, readable only by root. To have
  backups that survive losing this machine, copy them to an SSH server or S3-compatible storage
  ([off-site copies](#off-site-copies-ssh-or-s3-storage), below) or, in a cluster, to another
  member.
- Only **Scheduled** backups are pruned to the number you keep. **Manual** and **Before
  restore** backups stay until you delete them.
- **Made by** shows the server software and Minecraft version that last wrote the world in
  each backup (Paper 1.21.4, Bedrock 1.26.66.1). It's recorded inside every backup taken since
  1.19; older Java backups show it too, and older Bedrock ones say "not recorded". A Java
  backup made by a newer Minecraft version than the server runs now isn't restored: the older
  version would open the world and damage it. Update the server first, then restore.

**Other buttons**

- **Back up now**: takes a manual backup immediately.
- **⬇️**: downloads a backup.
- **Restore** (admins): stops the server, replaces its world with the one in the backup, and
  starts it again. The world being replaced is saved first as a **Before restore** backup, so
  you can undo a restore by restoring that one. **Before mod changes** backups are taken by
  **Update all** on the Mods / Plugins tab.
- **🗑**: deletes a backup (admins).

**Copies on another cluster member** (cluster masters)

A backup on the same disk doesn't survive losing the disk. In a cluster, open a server's
**Backups** tab on the master and choose **Also keep a copy on**: the master, or another node.

- After each scheduled or manual backup, the master copies it to that member within a few
  minutes (straight away after **Back up now**) and checks it arrived whole with SHA-256. A
  node's backup going to another node passes through the master; nodes never talk to each
  other.
- Copies are kept in `/var/backups/redstonepanel/remote/<member>/<server>/` on the member that
  holds them. **Scheduled** copies are kept to the same number as the server's own; **Manual**
  ones stay until you delete them.
- If a copy fails (the member is off, or its disk is full), it shows under **Needs attention**
  on the master's dashboard, and as **Backup copy to another member or storage failed** in
  webhook notifications. The master tries again every few minutes and catches up on what it missed.
- **⬇️** downloads a copy. **Put back** (admins) copies it into the server's own backups, where
  **Restore** brings its world back.
- If a machine is lost, its servers' copies are still on the other member: make a new server
  of the same edition and version, open its **Backups** tab, click **Use a copy of another
  server's backup…**, **Put back** the copy you want, and **Restore** it.
- Every member needs RedstonePanel 1.16.8 or later. Standalone panels don't have this; they
  can use off-site copies instead.

## Checked weekly

Once a week the panel opens each server's newest backup and checks that a restore would work: the file reads to the end, it holds the world, and the world's `level.dat` is readable. The result is shown on the **Backups** tab, **Check the newest backup now** runs it at once, and a backup that would not restore appears under Needs attention. The check reads the file only; it does not touch the server or write to disk, so it does not prove the world loads in the game. [Server maintenance](guides/server-maintenance.md#3-backups) explains trying a real restore.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/dialog-confirm.png"><img src="images/dialog-confirm.png" alt="The panel's own question before restoring a backup, with the Backups tab behind it"></picture>

## Off-site copies (SSH or S3 storage)

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/offsite-copies.png"><img src="images/offsite-copies.png" alt="Off-site copies on the Backups tab"></picture>

Any panel, with or without a cluster, can copy its servers' backups off the machine:

- **An SSH server**: a NAS, another PC or a VPS with `rsync` installed. Copies resume where they
  stopped if the connection drops.
- **S3-compatible storage**: Backblaze B2, Wasabi, Cloudflare R2, MinIO, AWS S3 and others.
  Archives over 100 MB go up in parts.

An admin adds the storage once under [Panel Settings → Backup storage](17-panel-settings.md#backup-storage). After
that, each server's **Backups** tab has an **Off-site copies** section:

- Tick **Copy to** a storage to copy this server's backups there (a storage can be set to copy
  every server's backups, which is the default).
- After each scheduled or manual backup, the copy starts straight away in the background, so a
  slow upload never holds the server up, and it happens even while the panel itself is stopped.
  The panel also checks every few minutes for anything missing and copies it.
- Every copy is checked with SHA-256 when it arrives, and again before it's restored. A
  `.sha256` file is kept next to each copy.
- What's copied: every **Manual** backup, and the newest **Scheduled** ones, up to the storage's
  own **Keep** (or the server's, if the storage doesn't set one) and, if set, no older than its
  **Delete copies after** days. Older scheduled copies are deleted from the storage; the newest
  copy always stays. **Before restore** and **Before mod changes** backups stay on this machine.
  So you can keep, for example, 7 here and 30 days off the machine.
- **Restore** (admins) downloads the copy into the server's backups, checks it, and restores
  its world as usual (the current world is saved first as a **Before restore** backup).
- **🗑** deletes a copy from the storage (admins). **Copy now** copies anything missing straight
  away.
- If copying fails (the storage is off, the key was removed, the bucket is full), it shows under
  **Needs attention** on the dashboard and as **Backup copy to another member or storage
  failed** in webhook notifications, once until it works again. The panel keeps trying every
  few minutes.

On the storage, copies are kept as `<folder>/<panel id>/<server>/<backup>.tar.gz`. The panel id
is this machine's host name and four random characters (shown in Panel Settings), so several
panels can share one bucket or folder.

**If the machine dies:** install RedstonePanel on the new machine, add the same storage under
**Panel Settings → Backup storage** (for SSH, add the new panel's key on the storage too), then
**➕ New Server → From backup storage**: pick the backup, and the server is set up again with its
old name if it's free, its server software downloaded again (a Java server at the same
Minecraft version and type), and started.

From the command line, `sudo redstonepanel offsite-copy minecraft-java` copies a server's
backups now, and `sudo redstonepanel offsite-key` prints the panel's SSH key.

Bedrock servers work the same way:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/backups-bedrock.png"><img src="images/backups-bedrock.png" alt="Backups tab, Bedrock server"></picture>

From the command line, `sudo redstonepanel backup minecraft-java` takes a backup (and starts
its off-site copy).

## Scheduled restarts

**Maintenance → Scheduled Restarts** restarts the server every day, every 6 or 12 hours, or
every Sunday, at the time you pick (the server's clock).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/scheduled-restarts.png"><img src="images/scheduled-restarts.png" alt="Scheduled restarts"></picture>

1. Tick **On**.
2. Choose how often and the time.
3. Choose a warning: none, or 1, 5, 10 or 15 minutes.
4. Click **Save schedule**. **Next restart** shows when it will happen.

Players see "Server restarts in 5 minutes" in chat, then again 1 minute and 10 seconds before,
and the restart happens at the time you chose. Things to know:

- Java servers are warned over RCON. Open the **Live Chat** tab once so the panel sets it up;
  without it the restart still happens on time, without a warning.
- A server you stopped stays stopped.
- If a backup of the same server is running, the restart waits for it.
- The schedule is a systemd timer (`redstonepanel-restart@<server>.timer`), so it works while
  the panel is stopped.

## Opening hours

**Maintenance → Opening Hours** starts and stops the server by itself on the days and times you
pick, for example after school on weekdays and longer at weekends. Outside those hours the server
stays closed.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/opening-hours.png"><img src="images/opening-hours.png" alt="The Opening Hours card: weekdays 15:00 to 20:30 and weekends 09:00 to 22:00, a warning before closing, and switches for the join page and a backup after each stop"></picture>

1. Tick **On**.
2. In each row, tick the days and set when it opens and closes. A closing time earlier than the
   opening time runs past midnight (Fri 20:00 to 01:00 closes on Saturday at 01:00). Use
   **+ Add hours** for different times on other days (up to four rows; rows can't overlap).
3. Choose a warning before it closes: none, or 1, 5, 10 or 15 minutes.
4. Leave **Show the hours on its join page and in Discord** ticked to tell players when it's open.
5. Tick **Back up after each scheduled stop** if you want a backup every time it closes.
6. Click **Save hours**. The card says whether it is open now and when that changes.

What happens:

| When | What the panel does |
| --- | --- |
| Opening time | Starts the server. With sleep mode on, it is asleep instead and starts when a player joins. |
| Closing time | Warns players ("Server closes in 5 minutes", then 1 minute and 10 seconds before), waits for a running backup, and stops it. |
| You press **Start** outside the hours | It starts, and stops at the next closing time. |
| You press **Stop** inside the hours | It stays stopped until the next opening time. |
| The machine starts | The server starts only if it is inside its hours and **Start at boot** is on. |
| A player joins outside the hours (sleep mode on) | Java shows "Closed, opens Mon 15:00" in the server list and when joining; Bedrock shows it in the server list. The server isn't started. |
| Join page **Start**, Discord **/start** | Refused outside the hours, with when it opens. The join page and the Discord server list show **Closed**. |

Things to know:

- Times are the clock of the machine the server runs on. A server on a cluster node uses the
  node's clock, and the node starts and stops it even when the master is off.
- Scheduled restarts are skipped while the server is closed; backups still run.
- The schedule is a systemd timer (`redstonepanel-hours@<server>.timer`; a Task Scheduler task on
  Windows), so it works while the panel is stopped.
- From the command line: `sudo redstonepanel hours minecraft-java show` (or `on` / `off`).

---

[← Guide home](README.md) · [‹ 8. Maintenance: templates, export, update, uninstall](08-maintenance.md) · [10. World & Maps ›](10-worlds-and-maps.md)
