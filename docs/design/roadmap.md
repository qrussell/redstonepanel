# RedstonePanel roadmap

Status: planning · Written after 1.5.0 (17 Nov 2026), updated for 1.43.0 (25 Dec 2026) and the 1.44 languages plan (26 Dec 2026), with the release order revised the same day: moving servers between cluster members, a first-run setup guide, kick and ban with the redstone branding, a folding server list, two-factor sign-in (1.16.7), backups on another node (1.16.8), newer Ubuntu, Debian, ARM64 and Raspberry Pi (1.16.9), a phone-friendly panel (1.16.10), backups off the machine without a cluster (1.16.11) Bedrock auto-updates and update alerts (1.16.12) pre-copy and LAN discovery (1.16.13) a port forwarding guide (1.16.14), performance (1.17), crash explanations (1.17.1), Advanced options on New server (1.17.2), per-server permissions and SFTP (1.18), changing a server's type or version (1.19) Forge, NeoForge, Quilt, Purpur and modpacks (1.20) the groundwork for Windows (1.21) a servers folder you choose (1.21.1), a one-click light/dark switch (1.21.2), finding servers set up outside the panel (1.21.3), quick commands in Live Chat (1.21.4), join pages (1.21.5), player packs (1.21.6) a Visual Editor for settings files (1.21.7) security fixes from code scanning (1.21.8) join pages through a proxy (1.21.9) a terminal in the panel (1.21.10) the Windows preview (1.22) the whole single machine on Windows (1.23) a port check (1.23.1) removing the panel safely (1.23.2) and mixed Linux and Windows clusters with Windows Hello sign-in (1.24) with its Windows cluster fixes (1.24.1), API tokens, Start at boot and Open dashboard signed in (1.25), sleep mode with Start on the join page (1.26), a Discord /start command (1.27), and Sign in with Discord, join pages by permission and Whitelist by Discord (1.28) with an Open dashboard fix (1.28.1), and web addresses through Cloudflare Tunnel set up by the panel, with node dashboards, server names and Panel Settings in tabs (1.29) with a host name per machine (1.29.1) and nodes at other places on Port forwarding (1.29.2) and whole Bedrock backups (1.29.3), and a world map for every server (1.30) with a map timer fix (1.30.1) and a world library (1.31) and a server list in Discord with Discord access (1.32) with the master's name in the server list and Whitelist by Discord turning the whitelist on (1.32.1) and security checks for each server (1.33) with one join pages address (1.33.1) and clearly named join page addresses (1.33.2) and Bedrock chat reaching the panel (1.33.3) and forwards made on the router with UPnP and a switch for a proxy that routes Java by name (1.33.4) and Minecraft chat in Discord (1.34) and commands from Discord (1.35) with updating nodes from the master (1.35.2) and invite links (1.36) and help links (1.37) and the Community page (1.38) with its follow-ups (1.38.4, 1.38.5, 1.38.6, 1.38.7) and one-click sign-in from the Windows Start menu (1.38.8) and opening hours (1.39) with a Windows update fix (1.39.1) and a Windows roll back fix (1.39.2) and servers in Docker or Podman containers (1.40) and the panel in Docker with importing and managing Minecraft containers (1.41) with New server and RCON fixes (1.41.1) and this machine's address for a panel in Docker with a server list that refreshes itself (1.41.2) and an AI assistant skill with every release (1.41.3) and Bedrock servers in containers (1.42) and Docker on Windows panels (1.43) shipped, the panel in other languages (1.44) merged on main for the next release, with proposed additions below · Author: Quentin Russell

The public summary of this plan is [docs/wiki/Roadmap.md](../wiki/Roadmap.md); keep the two in
step when either changes.

This is the working plan for what to build next and in what order. It replaces an earlier
generic draft. Each item says why it matters, how it fits the panel's design (Ubuntu package,
systemd units, Docker never required, no database), and roughly how big it is. Version numbers are
targets, not promises.

## Guiding rules

- **Protect people's worlds first.** Anything that prevents data loss comes before anything
  that adds convenience.
- **Use systemd, don't reinvent it.** Schedules are timers, crash handling is `Restart=` and
  `OnFailure=`, resource numbers come from the unit's cgroup. Work keeps happening when the
  panel itself is stopped.
  On Windows (from 1.22) the same rule reads "use the system's own service manager and
  scheduler": Windows services, Task Scheduler and Job Objects.
- **The panel runs as root.** Every feature that touches files or runs commands is a security
  feature. Confine it to the server's own folder and do the work as the `minecraft` user.
- **No new hard dependencies** unless they're in Ubuntu's archive. On Windows, nothing the
  installer doesn't carry.
- **One developer.** One major feature per minor release. Build a feature once someone asks
  for it, not because a competitor has it.

## What already exists (1.17)

The current list of everything the panel does, and everything planned, is
[Features](../wiki/Features.md). The paragraph below is the list as it stood at 1.17, kept for history.

Java (vanilla, Paper, Fabric, any release, the right Java per server) and Bedrock servers
as systemd units with `Restart=on-failure`, templates,
`server.properties` and permissions editors, player roles, live chat over RCON or screen,
zip export and .zip/.tar.gz/.tar import, a file manager, drag-and-drop mods, plugins and Bedrock add-ons, a Modrinth and Hangar catalog with bundles and updates, Java installed per server on demand, a host dashboard, Phantom LAN proxies for Bedrock servers, restoring removed servers, scheduled backups with restore (and, in a cluster, a copy on another member), webhook notifications, scheduled restarts, dark/light themes, a layout for phones and an installable app (PWA), an activity log, HTTPS modes,
trusted-LAN sign-in, two-factor sign-in with recovery codes, clusters (managing every node's servers from the master, with real
certificates for a master on the internet, and moving or copying servers between members), a first-run setup guide, kick, ban and unban, the redstone logo and theme, a server list that folds by node and edition, the signed apt repository, and Bedrock connection
diagnostics. The Bedrock download already uses the official download-links API, with the
minecraft.net page only as a fallback.

## Release plan

### 1.6.0: restore removed servers *(released 18 Nov 2026)*

"Uninstall (Keep World)" deleted the systemd unit but left `/opt/minecraft-*`, and nothing in
the panel could bring it back. The panel now lists server folders that have no unit, and can
restore one: a new unit, a free port if the old one was taken, and the server binary downloaded
again only if it's missing. Uninstall now keeps the binary, so a restore runs the same game
version as before.

### 1.7.0: scheduled backups *(Nov 2026)*

A `redstonepanel-backup@<server>.timer` per server, so backups run while the panel is down.
Running servers are copied consistently (Java `save-off` / `save-all flush` / `save-on` over
RCON, Bedrock `save hold` / `save query` / `save resume`). Archives go to
`/var/backups/redstonepanel/<server>/`, outside the server folder, and scheduled ones are pruned
to the last N. The Backups tab schedules, lists, downloads and restores; a restore keeps the
replaced world as one more backup.

Testing the release candidate on a real host found that Bedrock 1.26 keeps its world in
`worlds/level` and panel-made servers have no `level-name`; worth remembering for anything
else that looks for a Bedrock world.

### 1.8.0: know what's happening *(Nov 2026)*

3. **Discord (and generic) webhook notifications.** Started, stopped, crashed, scheduled
   restart, backup done or failed. Done with a systemd drop-in shipped in the package
   (`/usr/lib/systemd/system/minecraft-.service.d/redstonepanel.conf`) rather than
   `OnFailure=`. Its `ExecStopPost` runs on every stop and sees `$SERVICE_RESULT`, so it tells
   a crash from a normal stop, covers servers made before 1.8 without rewriting their units,
   and fires without the panel. It also sets `SuccessExitStatus=143`: Java exits 143
   when stopped, which systemd counted as a failure. Testing found that a crashed Bedrock
   server was never restarted: `screen` exits 0 when `bedrock_server` dies, so
   `Restart=on-failure` didn't fire. The hook now treats an unrequested stop without Bedrock's
   "Quit correctly" as a crash and starts the server again after 20 s (`systemd-run`). A stop is
   "requested" when systemd has a job queued on the unit, which also covers Bedrock's `screen`
   exiting 1 on every `systemctl stop`. The webhook URL is stored root-only and
   never shown back in full; crash loops are limited to one message per 5 minutes.
4. **Scheduled restarts.** Same timer mechanism as backups
   (`redstonepanel-restart@<server>.timer`), firing the warning time early so the restart
   happens at the time shown. Warns at N minutes, 1 minute and 10 seconds; skips stopped
   servers; waits for a running backup.
5. **Console colouring.** Errors, warnings, backups/restarts, sign-ins/settings and the
   panel's own commands each get a colour. Front-end only.

### 1.8.1: only admins delete *(Nov 2026)*

Uninstall and purge needed no more than the `user` role, which trusted-LAN visitors get
without signing in. Both are admin-only now (API and UI), and the log names who did it.

### 1.9.0: more than vanilla *(Nov 2026)*

6. **Paper and Fabric.** New Java servers can be vanilla, Paper or Fabric, on a chosen
   Minecraft release (newest by default); Update can move a server to a newer release, never
   an older one.
   - Paper: the Fill API v3 (`fill.papermc.io`), newest STABLE build, SHA-256 checked. It
     asks clients for a User-Agent naming the software.
   - Fabric: the meta server-launcher jar for the newest stable loader and installer.
   - Every jar is `server.jar`, so units, backups, export and import didn't change. What it
     is goes in `.redstonepanel-server.json`; older servers are recognised from the jar.
   - Java: Mojang's per-version data (`javaVersion.majorVersion`) is the requirement for all
     three loaders (26.x: 25, 1.20.5+: 21, 1.18+: 17, 1.17: 16, older: 8; Ubuntu has no Java 16, so 1.17 gets 17). The unit runs the matching JRE
     from `/usr/lib/jvm`, or the closest newer one; deploy and update stop before downloading
     and name the `openjdk-*` package when none is new enough.
   - Not done: switching an existing server between loaders, and installing plugins or mods
     (see Later).

### 1.10.0: edit files *(Nov 2026)*

7. **File manager.** A **Files** tab (admins only): browse, edit UTF-8 text up to 1 MB,
   upload (512 MB), download, rename, new folder, delete.
   - Rather than `realpath` and a prefix check, which a symlink swapped in between check and
     use defeats, every path is opened one component at a time from the server folder with
     `openat(O_NOFOLLOW)`. Every symlink is refused, not only those pointing outside; the
     list shows them and their targets. Files with other hard links, FIFOs and devices aren't
     opened. Folder deletes use `shutil.rmtree(dir_fd=)`.
   - The panel writes as root but through those directory fds, then `fchown`s new files to
     the folder's owner (`minecraft`); replacing a file keeps its mode. Writes are atomic
     (temp file + rename).
   - Saving checks the file's mtime against when it was opened, so a change the game made
     meanwhile isn't overwritten silently.
   - Each change is logged with the admin's name.

### 1.11.0: host dashboard *(Nov 2026)*

8. **A dashboard where the empty screen is.** With no server selected, the right side of
   the panel is blank. Fill it with the state of the machine and everything the panel relies
   on, so "is anything wrong?" has an answer without opening each server or SSHing in.

   Why here: it's read-only (low risk), every admin sees it on every visit, and it builds the
   sampler that the resource graphs need, so it takes most of the work out of item 21 (1.17)
   rather than adding to the plan. It comes before 2.0 because per-server permissions and API
   tokens change who can see what; a dashboard that already exists only needs a filter then.

   **What it shows** (refreshed every 5–10 s while the page is visible):
   - **Needs attention**, first and only when something is wrong: disk over 90 % (or under
     5 GB free), memory or swap nearly full, a failed `minecraft-*` or `redstonepanel-*`
     unit, a server crash-looping, the last backup of a server failed, a Java server whose
     Java isn't installed, a certificate expiring within 14 days, a cluster node that hasn't
     answered, a newer RedstonePanel in apt. Each links to where it's fixed.
   - **Host:** name, Ubuntu release, kernel, uptime, time zone, IP addresses, the panel's
     version and whether an update is waiting (`apt-cache policy redstonepanel`, read
     without running `apt update`).
   - **CPU:** model, cores, load average, use in % (from two `/proc/stat` samples).
   - **Memory:** used, available and swap (`/proc/meminfo`).
   - **Disk:** the file systems holding `/opt` (servers), `/var/backups/redstonepanel`
     and `/var/lib/redstonepanel`, with free space (`statvfs`). Per server: folder size and
     backups size. Folder sizes are walked in the background and cached (every 10 min), never
     during a request.
   - **Network:** receive and send rate per interface (`/proc/net/dev`).
   - **Game servers:** one row each: state, uptime, CPU %, memory (from the unit's cgroup:
     `CPUUsageNSec`, `MemoryCurrent`, `ActiveEnterTimestamp`), players online where RCON
     allows, next backup and next restart. Clicking a row opens the server.
   - **Supporting services:** `redstonepanel.service` (state, uptime, memory), the backup
     and restart timers (next run, last result), Phantom proxies, `ufw` (on, and whether each
     game port is open), installed Java runtimes and which servers use each, `screen`,
     HTTPS mode and certificate expiry, notifications (configured or not, last send error),
     cluster role and certificate expiry.
   - **Cluster (on a master):** a card per node with the same summary: reachable or last
     seen, version, CPU, memory, disk, servers online. Needs one more read-only route on the
     node allowlist (`GET /api/host`); it fits the cluster rule that a master can see and
     run game servers but never change a node's settings.

   **How:** `core/host.py` reads `/proc`, `statvfs` and `systemctl show`; no `psutil`, no
   database, no new dependency. One `GET /api/host` for signed-in users. Trusted-LAN visitors
   get the same view minus IP addresses and versions. The CPU and network samples are kept
   in memory between requests; that sampler becomes 1.17's history. Lay it out for phones
   too (see 1.16.10).

   **Size:** about a week. The background folder-size walk and the per-node cards are the
   fiddly parts.

   **As built:** `core/host.py` and `GET /api/host` (plus `/api/cluster/hosts` on a master);
   the dashboard is also behind a **📊 Dashboard** sidebar button, and the Cluster page shows
   each panel's CPU, memory and free disk. Timer times come from `systemctl show` run with
   `TZ=UTC` (systemd 255 ignores `--timestamp=unix` for timer properties). A server counts as
   crash-looping while it's activating after 3 or more automatic restarts, not only in the
   short `auto-restart` pause. Not done: the last notification error (the panel doesn't keep
   one yet), and the sidebar itself still isn't laid out for phones.

### 1.12.0: drop in mods and plugins *(Nov 2026)*

9. **Drag and drop, and the installed list.** Getting a mod onto a server today means the
   Files tab, the right folder, Upload, Restart. Make it one drop, and show what's installed.

   Why here: asked for after 1.11, it's what people running Paper or Fabric do every week,
   and it's small because 1.10 already does the dangerous part (writing into a server folder
   without following symlinks, owned by `minecraft`). It comes before the Modrinth browser
   (item 10) because the browser installs into the same list.

   - **Drag and drop** onto the Files tab uploads into the folder you're in: several files at
     once, a progress bar per file, the existing "replace?" question, the 512 MB limit.
   - **Jars go to the right place.** A dropped `.jar` is opened as a zip (stdlib `zipfile`,
     metadata only, never run) and sorted: `fabric.mod.json` → `mods/` on Fabric;
     `plugin.yml` / `paper-plugin.yml` → `plugins/` on Paper. A jar that can't work there is
     refused with the reason: a Forge/NeoForge mod (`META-INF/mods.toml`) anywhere, a mod on
     Paper, a plugin on Fabric, anything on vanilla. Dropping onto a server's **Mods** or
     **Plugins** list does the same.
   - **Installed list** (a **Mods** or **Plugins** section, admins): name, version, author and
     the Minecraft versions each jar declares, read from the same metadata and cached by
     mtime. A jar declaring a different Minecraft version than the server's is marked. Fabric
     mods whose required dependencies (`depends`, e.g. `fabric-api`) aren't installed are
     marked too. **Disable** renames to `.jar.disabled` (the loaders skip it); **Enable**
     renames back; **Remove** deletes. Each says to restart.
   - **Bedrock add-ons.** A dropped `.mcpack` or `.mcaddon` is unpacked (same checks as
     import: no absolute paths, no `..`, size and file-count limits) into
     `behavior_packs/` or `resource_packs/` by its `manifest.json` module type, and added to
     the active world's `world_behavior_packs.json` / `world_resource_packs.json`.

   **How:** `core/mods.py` for reading jar and pack metadata and placing files; all writes go
   through `core/files.py`. Admin-only, logged as `[MODS] alex installed …`. The browser
   upload uses `XMLHttpRequest` for progress; the endpoint is the existing streaming upload.

   **Size:** about 3 days. The Bedrock world-pack JSON is the fiddly part.

   **As built:** `core/mods.py` and `/api/servers/{name}/addons` (list, install, toggle,
   remove), admin-only. The tab is called **Mods**, **Plugins** or **Add-ons** by server type
   and is hidden on vanilla. Fabric jar-in-jar modules (`META-INF/jars/`) count as installed,
   so a mod needing `fabric-networking-api-v1` is satisfied by Fabric API. Pack folders are
   written into a hidden staging folder first and renamed into place, and are matched by
   their manifest uuid, so dropping a newer version replaces the old one. A browser drag and
   drop test installs and lists jars; a real Fabric 1.21.4 server loaded Fabric API installed
   this way and skipped a `.jar.disabled` mod.

### 1.13.0: Modrinth and Hangar browser *(Nov 2026)*

10. **Find and install mods and plugins from the panel.** Search, install, update, with the
    right build picked for the server.

    Why here: it replaces "download on your PC, then upload" for most people, and builds on
    1.12's installed list. Modrinth (Fabric mods, Paper plugins) and Hangar (Paper plugins)
    have open APIs without keys. Not CurseForge: its API needs a key, and some authors block
    third-party downloads, so a CurseForge button would often fail.

    - **Search** filtered to the server: Modrinth `/v2/search` with facets for the loader
      (`fabric`, or `paper`/`spigot`/`bukkit`), the server's Minecraft version and the project
      type; Hangar `/api/v1/projects` with platform `PAPER` and the version. Results show
      downloads, last update and a link to the project page.
    - **Install** picks the newest release build that matches loader and Minecraft version,
      downloads it from the API's file URL, checks the hash the API gives (Modrinth `sha512`,
      Hangar `sha256`), and installs required dependencies the same way (e.g. Fabric API).
    - **Updates.** The source of each installed jar (project and version id) is kept in
      `.redstonepanel-mods.json` in the server folder, so the list can show **Update
      available** and offer **Update all**. Jars added by hand are matched by hash through
      Modrinth's `version_files` lookup where possible.
    - **Before a Minecraft update** (Maintenance → Update, from 1.9), list the installed mods
      and plugins that have no build for the target version yet, so nobody updates into a
      server that won't start.
    - **Safety.** Admins only. Downloads only from `cdn.modrinth.com` and Hangar's CDN over
      HTTPS, with the upload size limit, written through `core/files.py`. Installing or
      updating several at once takes a pre-change backup first (a new backup kind), so it can
      be undone from the Backups tab. Everything is logged.

    **How:** `core/modrinth.py` and `core/hangar.py`, stdlib `urllib` with the panel's
    User-Agent and the 10-minute JSON cache from `javaservers`; no new dependency.

    **Size:** one to two weeks. Dependency resolution and matching hand-added jars are the
    fiddly parts.

    **As built:** `core/sources.py` (cached JSON, and downloads only over HTTPS from
    `cdn.modrinth.com` and `hangarcdn.papermc.io`, redirects included, hash-checked, size
    limited), `core/modrinth.py`, `core/hangar.py` and `core/catalog.py`; routes under
    `/api/servers/{name}/addons/` (`search`, `install`, `updates`, `update`, `undo`,
    `compatibility`), admin-only. Search asks Modrinth for `server_side` required or optional,
    so client-only mods aren't offered. Install takes the newest release, else beta, never
    alpha. Updates use Modrinth's `version_files/update` (one request for every jar), and
    jars added by hand are matched with `version_files`. Two changes from the plan:
    - **Undo is per update, not only from Backups.** A world backup can't undo a mod change,
      because restore puts back the world, not `mods/`. So updating renames the old jar to
      `….jar.previous` (neither loader loads it) and **Undo** puts the last batch back.
      **Update all** can still take a world backup first, as a new **pre-change** kind, for
      mods that change world data.
    - Single installs don't take a backup: they only add files, and **Remove** undoes them.

    Tested in the systemd container against the real APIs: AppleSkin installed Fabric API
    with it, a hand-added older Fabric API was recognised by hash and updated (with backup)
    and undone, a real Fabric 1.21.4 server started with the installed mods, and WorldEdit
    (Hangar) and LuckPerms (Modrinth) went into a Paper server's `plugins/`.

    Next after this (in Later): Modrinth modpacks (`.mrpack`), which reuse this downloader.

### 1.13.1: Java when it's needed *(Nov 2026)*

Asked for after 1.13: a host shouldn't carry Java versions no server uses, and the first
Java server shouldn't stop with "install this package first".

**As built:** the package suggests Java instead of recommending it, so a fresh install
has none. When creating, updating or restoring a Java server finds its Java missing, the
API answers 409 with the version and package, and an admin's browser offers to install it
and retries. `core/runtimes.py` runs apt in one background job at a time (package names
only from `openjdk-{8,11,17,21,25}-jre-headless`, `DPkg::Lock::Timeout`, an `apt update`
only when the package isn't in the lists), then rebinds every server waiting for that
Java and starts the enabled ones. The dashboard's Java row lists each Java with its
servers, what servers need, and Install / Remove; Maintenance → Java switches a server
to another installed Java that's new enough. Removing purges only the JRE package, refuses
while a server uses it or when apt would take anything else, and then purges the
dependencies that only it needed (the autoremove list before and after, nothing that was
already waiting). Binding stays the full path in each root-owned unit: no symlink in the
server folder, which the game user and the file manager can change and which a backup or
import would carry to a host where it points nowhere.

Also in 1.13.1, asked for alongside it: **Update now** on the dashboard. The upgrade can't run
inside the panel's process, because the package's postinst restarts `redstonepanel.service` and
systemd would kill apt mid-dpkg, so the panel starts `redstonepanel upgrade` as a transient
unit (`systemd-run --unit=redstonepanel-upgrade`) that writes its outcome to
`/var/lib/redstonepanel/upgrade.json`; the page polls through the restart and reloads. And
removing a server now closes its ufw port and resets its failed state; failed units with no
unit file are cleared instead of shown.

Tested in the systemd container: a fresh install had no Java; creating a 1.21.4 server got
409, installed Java 21 and created it; an imported server needing Java 25 was moved onto
it when 25 was installed; switching Java and the too-old refusal; removing 25, then the
last Java with `java-common` and `ca-certificates-java`, leaving the panel installed.

### 1.13.2: Phantom from the panel *(Nov 2026)*

Asked for after 1.13.1: install, uninstall, start, stop and check Phantom LAN proxies for
Bedrock servers, managed like add-ons. 1.11 already found Phantom units and their mistakes
(`core/proxies.py`); this makes them.

**As built:** `core/phantom.py`. The binary is jhead/phantom v0.5.4 (the last release, 2021),
downloaded through `core/sources.download` from github.com and its asset hosts only, and
checked against SHA-256 values pinned per architecture (x86_64, aarch64, armv7l), since the
project publishes none. It goes in `/usr/local/lib/redstonepanel/phantom/` because the panel's
data folder is root-only and the unit runs as `minecraft`. One unit per server,
`phantom-<server>.service`, marked `X-RedstonePanel-Server=` so only the panel's own units are
rewritten; `-server 127.0.0.1:<port> -bind_port <19300..19399>` so ufw can allow a fixed
port. Phantom binds 19132 with SO_REUSEPORT, so several share it, but a Bedrock server on 19132
doesn't: install is refused while one exists. Units made by hand that point at the server
or hold its port can be started, stopped and removed (unit file only). Removing a server
removes its Phantom; the last Phantom closes 19132 unless a server uses it.

Tested in the systemd container with the real download: two Phantoms on 19132 with proxy
ports 19300 and 19301 under the minecraft user, ufw rules opened and closed, a server on
19132 blocking install, a hand-made loop unit removed, purge removing a server's Phantom,
and non-admins refused.

### 1.14.0: a catalog of mods and plugins *(Nov 2026)*

Asked for after 1.13.2: make Find mods / Find plugins feel like a catalog of popular mods and
plugins, not just a search box.

**As built:** the browse view opens on **bundles** and a **starter set** grouped as
Performance, Admin tools, For players and Libraries. Both are hand-picked Modrinth slugs in
`core/featured.py` (20 for Fabric, 14 for Paper), looked up in one `/projects` request and
cached for an hour, and checked against the server's loader and Minecraft version from each
project's own lists: no build for the loader hides it, not updated for the version yet marks
it. Cards carry Installed / Update available / Not for this version badges. Search gains
category and sort filters on both sites (Modrinth facets and `index`, Hangar `category` and
`sort`), validated against fixed lists. Clicking a project shows its details and exactly what
Install would do (the build, its file and size, the dependencies it adds), resolved but not
downloaded. A bundle installs what's missing with dependencies, after an optional world
backup (taken only if something will be installed), and one that fails doesn't stop the
rest. Paper has spark built in, so it isn't offered there.

Tested against the live APIs in the systemd container: Fabric "Server essentials" installed
six jars (Fabric API and Fabric Language Kotlin as dependencies) after a backup, and running it
again installed nothing and took no backup; on Paper, "Build protection" brought WorldEdit for
WorldGuard.

### 1.14.1: NetherNet-aware firewall and Phantom *(Nov 2026)*

Found on a live host: a Bedrock server switched to `transport=nethernet` listens on TCP
server-port (signaling), UDP `server-udp-ports` (gameplay) and UDP 7551 (LAN discovery), but
the panel only ever opened UDP server-port, and the Phantom card offered a RakNet proxy that
can't carry NetherNet players.

**As built:** `manager.firewall_rules(edition, props)` derives the rules from
server.properties; `list_servers` reports them. Deploy, import and restore open them; saving
properties (form, raw editor, template) opens what's new and closes what's gone; removal closes
only rules no remaining server needs (7551 is shared). The dashboard checks each rule (port
ranges included) and names the missing ones with the ufw command. Every ufw change clears the
host cache so the dashboard is current at once. Phantom refuses NetherNet servers with the
reason, and its port bookkeeping treats them as holding their UDP ports and 7551, not 19132.
Existing servers aren't changed on upgrade; the dashboard lists what's missing.

**Fixed in 1.16.11:** a server.properties with no `transport` line was treated as RakNet, so
only UDP server-port was opened. Found in the 1.16.11 off-site backup test, where an older
backup brought back with a fresh Bedrock 1.26 took players on TCP 19140 and UDP 7551. Checked
against a real BDS 1.26.66.1 in Docker: with no `transport` line it runs NetherNet (TCP
server-port as one dual-stack socket, so server-portv6 is unused, plus UDP 7551, which stays
open even with `enable-lan-visibility=false`); without `server-udp-ports` it takes gameplay
ports from the kernel's random range; it never writes keys back to server.properties. Now only
`transport=raknet` means RakNet (UDP server-port and server-portv6). Import, restore and moves
give a server without `server-udp-ports` its own server-port, as new servers get. Once after
upgrading, the panel does the same for existing Bedrock servers and opens the rules they need,
closing nothing (`/var/lib/redstonepanel/bedrock-firewall-1.16.11` records that it ran).
The panel also keeps ufw in step when server.properties changes without it: it notes the rules
it opened for each server (`firewall-rules.json`), and every two minutes and whenever the
dashboard loads it opens what a hand-edited server now needs, closes what it no longer needs,
and closes the rules of a server whose unit was deleted by hand (never a rule another server or
a Phantom still uses). A rule on a game port (7551, 19132-19999, 25565-25999) that no server
needs gets a dashboard note with the `ufw delete` command; the panel doesn't close rules it
didn't open. A rule the panel opened and an admin later deleted isn't put back; the dashboard
names it as missing.

### 1.14.2: who joined, who was turned away *(Nov 2026)*

Asked for after the whitelist was turned on on every server: see who has been joining and who
the whitelist keeps out, without SSH. The panel had no whitelist editing at all (Player Roles
only sets ops/permissions).

**As built:** `core/playerlog.py` parses join, leave and refused-login lines (vanilla, Paper and
Fabric prefixes; Bedrock "Player connected/disconnected") from the journal and the server's log
files, keeps names and UUIDs/XUIDs (never the address in the line) as JSON lines per server,
90 days, and scans every 30 s from a thread run.py starts. The first scan reads rotated logs too.
`core/whitelist.py` edits whitelist.json / allowlist.json, through RCON or screen when the server
runs. Configuration gains **Whitelist & Access**; Needs attention lists players turned away in the
last 24 h; webhooks gain Player joined / Player turned away (off by default). Bedrock doesn't log
refused joins, so those are Java only.

### 1.15.0: manage every node from the master *(Nov 2026)*

11. **Clusters phase 2 ([fleet.md](fleet.md) §13).** Asked for after 1.13.1: with only the
    master reachable, you can't create a server on a node or use most of a node server's
    tabs, and a panel on the internet has only self-signed or cluster certificates.

    **Every server, every tab, from the master.** The master's server list shows each node's
    servers under the node's name, and opening one shows the same tabs as a local server:
    Overview, Live Chat, Configuration, Maintenance, Backups, World & Maps, Files, Mods,
    Java, Phantom.
    - A proxy route, `/api/cluster/nodes/{id}/proxy/{path}`, forwards the request with the
      node's token. The node checks it against a phase-2 allowlist: the server routes,
      deploy and remove, templates, Java runtimes and Phantom, but still never users,
      panel settings or cluster membership.
    - `app.js` gets one `api(path, opts)` helper that knows which panel a server lives on,
      replacing its direct `fetch` calls.
    - Both panels log the action with the master user's name (`[CLUSTER] alex@master: …`).
    - Master admins can do everything; master users only what their role allows (per-server
      grants come in 1.18).

    **Create a server on a node.** New Server gets a **Where** choice. A master template is
    pushed to the node first, then deployed there. Ports are checked on the node, and a
    missing Java is installed there (1.13.1).

    **Certificates for a panel on the internet.**
    - The master can use a real certificate for browsers: a certbot certificate or one you
      upload (`https_mode: "custom"`, refused in a cluster today). The browser only ever
      talks to the master, so nodes can stay on private addresses with cluster-CA
      certificates and never be exposed.
    - A node that does have a public name and certificate is checked with the system's
      trust store instead of the cluster CA (`verify: "system"`, fleet.md §6).
    - Node certificates renew automatically 30 days before expiry, and the cluster backup
      runs nightly.

    **Size:** two to three weeks. The proxy, the allowlist and making every tab panel-aware
    are most of it.

    **As built:** the proxy streams requests and answers both ways (uploads and downloads too),
    never passes on the cluster's own routes, and turns a node's 401 into a 502 so the browser
    isn't signed out. Nodes refuse purging from the master; uninstalling keeps the world. The
    master sends the user's role; master admins are admins on nodes, everyone else a user. A
    master-side route copies a template to a node, and Save as Template on a node's server makes
    a master template. Housekeeping runs hourly on the master: renewal 30 days ahead (a failure is
    shown on the node's row) and the nightly backup after 3:00, keeping 7, with the passphrase
    stored on the master. 1.14 nodes keep phase 1 and are asked to update.

### 1.16.0: move a server to another node *(Nov 2026)*

12. **Move or copy a server between cluster members** (fleet.md phase 3). Asked for after
    1.13.1 together with 1.15, which it needs.

    **Shipped in 1.16.0** as designed in [move.md](move.md): move and copy (to another member or
    the same one), the streamed archive with its SHA-256, names and ports kept when free, Java
    installed on the target, schedules and Phantom carried over, rollback on failure, the old
    copy kept as a removed server until an admin deletes it, and templates copied both ways.
    **Still to do (1.16.13):** the pre-copy for big worlds below, and fleet.md's LAN discovery.

    - **Move:** stop the server and export it the way a backup does (save-off over RCON,
      `save hold` on Bedrock). The archive is streamed from node A through the master into
      an import on node B, in chunks with a SHA-256 checked at the end and no 1 MB limit.
    - **On B:** keep the server's name and port if they're free there (else pick another and
      say so), install its Java if needed, bring along its backup schedule, restart schedule,
      mods tracking and Phantom, start it, and wait until it's running.
    - **On A:** the folder stays as a removed server (1.6), restorable, until you confirm the
      move. Nothing is deleted on A before B is up.
    - **Copy:** the same without removing it from A, under a new name, for a test copy of a
      world.
    - **Shorter downtime for big worlds:** an optional pre-copy while the server keeps
      running, then a final copy of only the files that changed after it stops.
    - **Templates** can be copied between members too.
    - Not automatic: there's still nothing to balance (see Not planned). An admin chooses
      when and where.

    **Size:** one to two weeks; the streaming import and the rollback on failure are the
    careful parts.

### 1.16.1: a first-run setup guide *(Nov 2026)*

13. **Get a new owner to a safe setup without reading the manual.** Added to the plan after
    1.16.0 from a comparison with other panels: installing is already one command, but the
    first visit lands on an empty dashboard, and backups, HTTPS and notifications stay off
    unless the owner finds Panel Settings and each server's Backups tab. Beginners on other
    panels get a guided start; here that gap is the cheapest one to close.

    Why here: it's small, it touches no server or cluster code, and it's what every new
    owner sees first, so it ships as a point release ahead of the rest of 1.16.x and
    performance (1.17).

    - **A Setup card on the dashboard** (admins only), shown while any step is unfinished:
      1. **Create your first server**: opens New Server.
      2. **Back up your worlds**: a schedule on each server, with a suggested daily one;
         opens that server's Backups tab.
      3. **Choose how the panel is reached**: HTTP on a trusted LAN, self-signed HTTPS or
         your own certificate; opens Panel Settings → Connection, and says plainly what HTTP
         means for passwords.
      4. **Get told when something breaks**: a Discord or webhook address and a test
         message; opens Panel Settings → Notifications.
    - **Every step is an existing dialog.** The guide only links and explains; it adds no
      second way to do anything.
    - **Steps are ticked from the panel's real state**, not from clicks: a server exists,
      every server has a backup schedule, HTTPS is on (or HTTP was chosen on purpose), a
      webhook is saved. So a step done elsewhere (the CLI, another admin) ticks itself, and
      a panel upgraded from 1.16.0 shows only what's still missing.
    - **Dismissable**, and reopened from Panel Settings. The dismissal is a panel setting, so
      it holds for every admin.
    - **On a cluster** a node's HTTPS step is done by joining, and the master's card counts
      servers on every node.
    - **Firewall:** when `ufw` isn't installed or is inactive, say so on step 1, since the
      panel opens game ports only through it.

    **How:** `GET /api/settings/setup` returns each step's state from existing settings and
    server data, and `PUT` stores the two answers the guide keeps (dismissed, keep HTTP) in
    `data/setup.json`; the card and its links are in `app.js`.

    **Size:** a few days. Wording, and the screenshots for the manual, are most of it.

### 1.16.2: kick and ban from the panel *(Nov 2026)*

14. **Kick, ban and unban without typing commands.** Added after 1.16.0 from the comparison
    with other panels: every other panel has buttons for these, and here they need `/kick` and
    `/ban` typed in Live Chat. 1.14.2's Whitelist & Access already lists who joined and who was
    turned away, so the buttons go there.

    - **Kick** (with an optional reason) from the online players list and the access log.
      Java over RCON, Bedrock through its `screen` session.
    - **Ban and unban** on Java: over RCON while the server runs (`ban`, `pardon`), and by
      editing `banned-players.json` while it's stopped, so the list is the same either way.
      A **Banned** list beside the whitelist, with the reason, who banned and when.
    - **Bedrock has no ban list**, so it gets kick only, and the panel says to use the
      allowlist to keep someone out.
    - Bans by name and UUID only, never by IP address, in line with 1.14.2's access log.
    - Each action goes to the activity log with who did it. Users and admins both may kick and
      ban (it's server management, like the console); trusted-LAN visitors too.

    **How:** `core/whitelist.py` grows `banned-players.json` handling next to the whitelist;
    `POST /api/servers/{name}/players/kick|ban|unban`, allowed for the cluster master.

    **Size:** a few days.

    **Shipped in 1.16.2**, in `core/moderation.py`. A running Java server without RCON is
    refused rather than having its ban file edited, since it would overwrite the change. The
    release also brought the RedstonePanel logo and a stone-and-redstone theme, with Redstone
    Red as the default accent.

### 1.16.3: a server list that folds *(Nov 2026)*

    Not planned ahead: added after 1.16.2 because the sidebar grows long on a cluster. Every
    heading in the server list (this machine's Java and Bedrock Edition, each node) folds with
    a click and, folded, shows how many of its servers are online. A node's servers get their
    own Java and Bedrock headings, like this machine's. What's folded is kept in the browser
    (`rp_collapsedGroups` in localStorage), so nothing is stored on the server. The planned
    point releases below each moved up one number.

### 1.16.4: Bedrock settings fix *(Nov 2026)*

    Not planned ahead: a fix. New Bedrock servers had lost every `server.properties` setting
    except the ports, because the deploy replaced the file from the Bedrock download instead
    of setting the ports in it. The planned point releases below each moved up one number.

### 1.16.5: Bedrock gameplay ports *(Nov 2026)*

    Not planned ahead: a fix for 1.16.4. Keeping Mojang's `server.properties` also kept its
    `server-udp-ports=19132`, so a second Bedrock server's gameplay port clashed with the
    first's. Each Bedrock server now gets its own, on the same number as its TCP port, and
    `server-udp-ports` counts when the panel picks ports. The planned point releases below each
    moved up one number again.

### 1.16.6: a console that makes room *(Nov 2026)*

    Not planned ahead: the console slid up over the bottom of the window, sidebar included, and
    new users didn't know to close it. While it's open, the page beside the sidebar now ends
    above it, it starts at the sidebar's edge, it's at most 35% of the window's height, and the
    button that opened it is scrolled back into view. The planned point releases below each
    moved up one number again.

### 1.16.7: two-factor sign-in *(released 21 Nov 2026)*

15. **A second step at sign-in for admin accounts.** An admin is effectively root, and a
    password alone is a thin wall once the panel is reachable from outside the home network.
    Other panels offer it; this closes the most-noticed security gap.

    - **TOTP** (the six-digit codes from any authenticator app), set up under **🔑 Password**
      for panel accounts and Linux (PAM) accounts alike: a QR code and the key to type, then
      a code to confirm. Python's standard library does TOTP with `hmac`; the QR code is drawn
      in the page by a small script shipped with the panel, so nothing new is installed.
    - **Ten recovery codes** shown once at setup, each usable once.
    - **Panel Settings → Sign-in → Require two-factor for admins** (off by default): an admin
      without it is sent to set it up after signing in.
    - **Recovery from the server:** `sudo redstonepanel reset-2fa NAME`, as with
      `reset-security`.
    - Trusted-LAN sign-in is unchanged (it never gives admin), and cluster node tokens don't
      use it (they're machine credentials, not people).
    - Failed codes count towards the existing sign-in rate limit.

    **How:** secrets in `data/totp.json` (0600, root only), checked in `core/auth.py` between
    the password and issuing the session.

    **Size:** about a week, most of it the sign-in flow and recovery.

    **As built:** `core/twofactor.py` (RFC 6238 TOTP with `hmac`, SHA-1, 30-second steps, one
    step of drift either way, a used code can't be replayed) and `core/qr.py`, a small QR
    encoder (byte mode, level M, versions 1-10). The QR code is drawn on the server as an SVG
    rather than by a script in the page: same result, nothing new installed, and the encoder
    is unit-tested in Python. Accounts are keyed `panel:NAME` / `linux:NAME` in
    `data/totp.json` (0600); recovery codes are stored as SHA-256 only. Sign-in: the right
    password on an account with 2FA returns `code_needed` and a five-minute ticket in its own
    cookie (`rp_2fa`, path `/api/auth/login`, signed with a key derived for that purpose so it
    can never pass as a session); `POST /api/auth/login/code` exchanges it for the session.
    The password step no longer resets the failure count when a code is still needed, so
    re-entering the password can't be used to keep guessing codes. Sessions record that they
    passed the second step, so turning 2FA on signs out every other session (this browser
    gets a fresh cookie). **Require two-factor for admins** is enforced in the API, not just
    the page: until they set it up, such an admin reaches only `/api/auth/me`,
    `/api/auth/2fa*` and sign-out. The panel refuses to turn the setting on for an admin who
    hasn't set up 2FA themselves, and while it's on admins can't turn their own off.
    Additions to the plan: **Reset two-factor** for panel accounts on the Users screen, new
    recovery codes from **🔑 Password**, a **2FA** badge on Users, `redstonepanel status`
    lists who has it, and the 🔑 Password button now shows for Linux accounts too. A damaged
    `totp.json` asks every account for a code (fails closed); `reset-2fa` moves it aside.
    Tested: 27 new unit tests (RFC 6238 vectors, replay, recovery codes, the rate limit,
    enforcement, admin reset), every QR version and mask decoded by an independent decoder
    (zxing-cpp), and the whole flow in Chromium against a running panel (setup, sign-in with
    a code, a wrong code, a recovery code, a second admin forced through setup), including
    decoding the QR code from the screenshot.

### 1.16.8: backups on another cluster node *(released 21 Nov 2026)*

16. **A copy of every backup off the machine it protects.** A backup on the same disk doesn't
    survive losing the disk, and the guiding rule is to protect worlds first. Clusters make the
    cheap version nearly free: the members already trust each other over HTTPS, so copying to
    another member needs no new credentials or services.

    - On a server's **Backups** tab: **Also keep a copy on** another cluster member (on a
      master, any node; on a node, the master or another node through it).
    - After each scheduled or manual backup, the archive is streamed to that member with a
      SHA-256 check, the same way 1.16.0 moves servers, and stored under
      `/var/backups/redstonepanel/remote/<panel>/<server>/` there.
    - **Same retention** as the server's own backups. The copies are listed on the Backups tab
      and can be downloaded or restored from, even after the original machine is gone.
    - A failed copy is a **Needs attention** item and a webhook event (`backup_copy_failed`).
    - Standalone panels don't get it; SFTP/rsync and S3-compatible storage stay in the
      proposals below for them.

    **How:** a copy step at the end of `run_backup`, sent over the cluster client. Nodes
    accept copies only from cluster members.

    **Size:** about a week.

    **As built:** `core/backup_copies.py`. The plan's copy step at the end of `run_backup`
    couldn't work for nodes: a node has no credential to call the master or another node
    (node tokens only go master to node), and `run_backup` runs from a systemd timer. So, as
    with moves, **the master does the copying**: every 5 minutes, and straight after **Back up
    now** or turning copies on, it lists each configured source's backups and streams any
    missing ones source to master to holder, with Content-Length and SHA-256 checks. A
    scheduled backup's copy can therefore be up to about 5 minutes late, and nothing is copied
    while the master is down (it catches up after). Holders store copies in
    `/var/backups/redstonepanel/remote/<member id>/<server>/` (0600) with a `.sha256` sidecar
    and prune scheduled copies to the source's **Keep**; manual copies stay until deleted.
    Settings and status live only on the master (`backup-copies.json`,
    `backup-copies-status.json`), and removing a node drops its settings. Copies can be
    downloaded, deleted or **Put back** into the server's backups and restored; **Use a copy
    of another server's backup…** lists every copy in the cluster for a server whose machine
    is gone. A failure is a **Needs attention** item and a `backup_copy_failed` webhook event
    (on by default, sent once per failure streak). Cluster contract 4 adds node-token-only
    routes under `/api/cluster/held-backups` that the proxy never passes on; nodes older than
    1.16.8 get an "update it" message. Tested: 16 new unit tests and
    `packaging/test/test-backup-copies.sh`, a master and two nodes in systemd containers
    (33/33), including restoring a stopped node's world from the other node's copy.

### 1.16.9: newer Ubuntu, Debian, ARM64 and Raspberry Pi *(released 21 Nov 2026)*

17. **Ubuntu 26.04 LTS and 26.10, Debian 13, and ARM64 machines such as a Raspberry Pi, for
    Java servers.** Ubuntu 26.04 is the LTS most new machines will run, and 25.04 and 25.10
    have reached the end of their support, yet `install.sh` refuses everything but 24.04 and
    25.04. Many home servers are also Debian or a Pi, which it refuses too. The package is
    already `Architecture: all` and its dependencies are in Ubuntu's and Debian's archives, so
    most of the work is testing.

    - `install.sh` accepts Ubuntu 24.04, 26.04 and 26.10 and Debian 13 (which 64-bit Raspberry
      Pi OS reports itself as), on amd64 and arm64; Ubuntu 25.04 and 25.10 still install, with a
      note that they no longer get updates. It refuses 32-bit systems (armhf, 32-bit Pi OS) and
      Debian 12 with a message saying what to install instead.
    - **Debian 12 is left for later** (decided 21 Nov 2026): it ships Python 3.11, FastAPI 0.92
      and Starlette 0.26, below the package's minimums, and its Python has no safe tar
      extraction (`filter="data"`), which backups, imports and moves rely on. Raspberry Pi OS
      moved to Debian 13 in late 2025.
    - **Newer Ubuntu releases:** check that their Python, FastAPI and Starlette still meet the
      package's minimum versions and that the panel runs on them, and that their OpenJDK
      packages cover the Java versions Minecraft needs.
    - **Ubuntu 25.04 and 25.10** stay accepted for existing installs but leave the test matrix.
    - **Java:** the panel offers the OpenJDK versions each release packages (asked from apt:
      Debian 13 has only 21 and 25), and says so when a Minecraft version needs a Java the
      release doesn't have.
    - **Bedrock is hidden on ARM64**, because Mojang only ships it for x86-64; Phantom too.
      Creating, importing, restoring, updating or moving a Bedrock server onto an ARM64 machine
      is refused; cluster members report their machine type so the master hides Bedrock for
      ARM64 nodes.
    - **Raspberry Pi:** Pi 4 or 5 with 64-bit Pi OS; a smaller default heap (1 GB) on machines
      with 3 GB or less; the docs cover memory per Pi size, SSD over microSD, and cooling.
    - The install tests run on Ubuntu 24.04, 26.04 and 26.10 and Debian 13, and on ARM64
      for Ubuntu 26.04 and Debian 13; the unit tests also run against each system's own
      Python packages.
    - The README, installation page, user manual, FAQ and man page list the supported systems.

    **Size:** about a week, mostly the test matrix.

    **As built:** as planned. `install.sh` accepts Ubuntu 24.04, 26.04 and 26.10 and Debian 13
    on amd64 and arm64, warns on 25.04 and 25.10, and refuses Debian 12, 32-bit systems and
    anything else (`FORCE=1` still overrides). Java comes from `apt-cache pkgnames` for
    `openjdk-N-jre-headless` (cached 10 minutes, falling back to Ubuntu's list): Debian 13
    offers 21 and 25, Ubuntu 26.04 adds 26 and 26.10 adds 27 and 28. A Minecraft version
    needing a Java the system lacks gets the closest newer one with a note in the New Server
    dialog, or a clear message when nothing is new enough; the 409 for a missing Java now
    carries `major`, which also fixed installing Java 16 for Minecraft 1.17. Bedrock on ARM64
    is refused for create, import, restore, update and move/copy, with a pointer to Geyser;
    `/api/auth/me` reports `machine` and `bedrock_supported`, and cluster `hello`/join report
    each node's `machine` so the master greys Bedrock out for ARM64 nodes. New Java servers
    get `-Xms512M -Xmx1G` on machines with 3 GB or less. The cluster proxy ignores a query
    string in `raw_path` (older Starlette test clients put one there). Tested: 12 new unit
    tests, the unit suite against each system's own Python packages (new `python-system`
    GitLab job on Ubuntu 24.04, 26.04, 26.10 and Debian 13), and install tests on all four
    systems on amd64 plus Ubuntu 26.04 and Debian 13 on GitHub's ARM64 runners, including
    Paper booting on ARM Java and Bedrock refused with nothing left behind.

### 1.16.10: a panel that works on a phone *(released 21 Nov 2026)*

18. **Every page usable on a phone, and the panel installable as an app.** Restarting a
    crashed server or answering "is it up?" from a phone is one of the commonest reasons to
    open a panel, and today the fixed sidebar takes most of a phone's width: the dashboard,
    server pages and the setup guide are squeezed into a strip beside it. Other panels work on
    phones; this closes that gap. It takes over the "mobile pass" from Groundwork.

    Why here: after the 1.16.2–1.16.9 point releases it touches every page, so it goes after
    them, and before 1.17 so the performance charts are designed for small screens from the
    start.

    - **Sidebar becomes a menu** below the `md` breakpoint: a top bar with the panel name, the
      current server and a ☰ button that slides the sidebar in, closing when a server is picked.
    - **Server pages:** Start, Restart and Stop stay at the top as large buttons; the tabs
      scroll sideways instead of wrapping; dialogs fill the screen.
    - **Tables become cards** on narrow screens: the dashboard's server table, backups, the
      file manager, mods and players.
    - **Live Chat and the console** keep the input above the on-screen keyboard and stop the
      page from zooming on focus (16 px inputs).
    - **Touch targets** of at least 44 px for every button, and no actions that only appear on
      hover.
    - **An installable app (PWA):** a web app manifest and icons, so phones offer "Install" or
      "Add to Home Screen" and the panel opens without browser bars. Browsers only allow
      installing over HTTPS, so on plain HTTP it stays a home-screen bookmark, and the setup
      guide's HTTPS step says so. No offline mode: a panel that can't reach its server has
      nothing true to show.
    - The screenshot demo also takes phone-sized pictures (390 x 844) for the manual.

    **How:** Tailwind's responsive classes in `index.html` and the markup `app.js` builds, a
    `static/manifest.json` and icons, and a minimal service worker (required for
    installing; it caches nothing). No framework, no new dependency.

    **Size:** one to two weeks; the tables and every dialog are most of it.

    **As built:** below `md` the sidebar is a slide-in menu under a top bar
    (`ServerApp.openNav/closeNav`, `.rp-sidebar` in `input.css`), and closes when something in
    it is picked. The dashboard's server table, backups (and backup copies from 1.16.8), the
    file manager and the access log turn into cards through one CSS rule (`table.rp-cards`,
    labels from `data-label`). The PWA keeps the existing `manifest.json` (adding `id`, `scope`
    and `description`) rather than a new `.webmanifest`, and `static/sw.js` caches nothing,
    only replacing the browser's error page when the panel can't be reached; it registers only
    in a secure context. Added on request: **📱 Open on your phone**, a QR code of the panel's
    address made by `core/qr.py` (`GET /api/phone-qr`, http/https addresses only, signed-in
    users only), offering the machine's addresses when the panel was opened as localhost.
    The screenshot demo takes phone pictures at 390x844. Tested in Chromium with phone
    emulation (390x844), the installability check and against a QR reader. Not yet tried on
    a real iPhone or Android phone.

### 1.16.11: backups off the machine, without a cluster *(released 21 Nov 2026)*

19. **Copy every backup to an SSH server or S3-compatible storage.** 1.16.8 only helps people
    with a second machine in a cluster, and most panels are a single machine. A backup on the
    same disk doesn't survive the disk, and protecting worlds is the first guiding rule, so
    this goes ahead of everything that only adds convenience.

    Why here: right after 1.16.8, which adds the copy step and the remote listing this reuses,
    and before 1.17, which is mostly read-only. It moves "copying backups off the machine" and
    "retention by age" up from Later.

    - **Panel Settings → Backup storage** (admins): add one or more targets.
      - **SSH/rsync:** host, port, user and folder. The panel makes an SSH key for itself and
        shows the public key to add to the target's `authorized_keys`, and checks the host key
        on first use, as `ssh` does. Copies run `rsync -e ssh`, which can resume.
      - **S3-compatible** (Backblaze B2, Wasabi, Cloudflare R2, MinIO, AWS S3): endpoint,
        bucket, prefix, access key and secret. Uploads are signed with AWS Signature v4 using
        Python's `hmac` and `hashlib`, in parts for archives over 100 MB, so nothing new is
        installed.
      - **Test** writes, lists and deletes a small file, and says which step failed.
    - On a server's **Backups** tab, **Also keep a copy on** lists cluster members (1.16.8) and
      these targets. Each copy is checked against the archive's SHA-256.
    - **Retention by age** as well as by count ("keep 14 days"), for local backups and copies
      alike, with separate settings for the copy (for example 7 here, 30 off the machine).
    - **Restore from a copy:** the copies are listed on the Backups tab; restoring downloads
      the archive, checks it and restores as usual. A copy can also be imported as a new server
      on a fresh machine (Import → **From backup storage**), which is the "the machine died"
      case.
    - A failed copy is a **Needs attention** item and a `backup_copy_failed` webhook event, as
      in 1.16.8. Copies run after the backup unit finishes, so a slow upload never holds the
      server's save off.
    - Secrets are stored in `/var/lib/redstonepanel/backup-targets.json` (0600, root only) and
      never sent to the browser after they're saved.

    **How:** `core/backup_targets.py` (rsync and S3 clients, retention), called from the copy
    step that 1.16.8 adds to `run_backup`. `rsync` and `openssh-client` are in Ubuntu's and
    Debian's archives; they become Recommends. Tested against a real SSH host, MinIO in the
    test container, and one hosted S3 provider.

    **Size:** about a week; S3 multipart upload and the restore-on-a-new-machine path are most
    of it.

    **As built:** `core/backup_targets.py`, standard library only (`hmac`/`hashlib` SigV4,
    `http.client` with a CONNECT tunnel when `https_proxy` is set, `xml.etree` for listings;
    `ssh`, `rsync` and `ssh-keygen` as subprocesses, never through a shell on this side). What
    changed from the plan:
    - **Each panel copies its own servers' backups**, standalone, master or node, rather than
      the 1.16.8 copy step. Storage is a Panel Settings item, so a master can't add it on a node
      (it can tick an existing one on a node server's Backups tab through the proxy, as for any
      server setting). The Backups tab has its own **Off-site copies** section with a checkbox
      per storage (several at once) instead of extra entries in **Also keep a copy on**.
    - **When:** `redstonepanel backup` (the timer) starts the copy in its own transient unit
      (`systemd-run --collect`, `redstonepanel-offsite-<server>`), so it runs after the backup
      unit has finished and also while the panel is stopped; **Back up now** starts it in the
      panel. A sweep every 5 minutes retries failures and copies anything missing, but only
      contacts the storage when a backup is new, a copy is due for deletion, or 6 hours have
      passed since it last listed it (S3 list requests cost money on some providers). A per
      target and server lock file keeps the panel and the unit from copying the same thing.
    - **Layout:** `<folder or prefix>/<panel id>/<server>/<file>` with a `.sha256` file next to
      each copy. The panel id is the host name plus four random hex digits, made once, so
      several panels can share a bucket and a new machine finds the old one's backups.
    - **Checks:** S3 requests carry their body's real SHA-256 (`x-amz-content-sha256`, per part
      for multipart), which the storage verifies; SSH copies are checked on the storage with
      `sha256sum` (or `shasum -a 256`) before they take their final name. Restores and imports
      check the downloaded file against the `.sha256` again.
    - **Retention:** the storage keeps its own count (or the server's Keep) and an optional age;
      local schedules got an optional age too ("Also delete them after N days"). The newest
      scheduled backup or copy is never deleted by age. Manual copies stay until deleted;
      before-restore and before-update backups aren't copied.
    - **SSH host keys** are checked with `StrictHostKeyChecking=accept-new` and the panel's own
      `known_hosts`; a changed key stops copies until an admin clicks **Forget host key**.
    - **Import → From backup storage** unpacks the copy as a removed server and runs the 1.16
      restore path, which downloads the server binary again; for Java at the recorded Minecraft
      version and loader, because backups now include `.redstonepanel-server.json`.
    - `rsync` and `openssh-client` became Recommends. New commands: `redstonepanel
      offsite-copy NAME` and `redstonepanel offsite-key`. The webhook event stays
      `backup_copy_failed` ("Backup copy to another member or storage failed").

    Tested: `tests/test_backup_targets.py` (29 tests: the AWS documentation's two SigV4
    examples, an in-process S3 server that checks each request's signature and body SHA-256
    including multipart and paged listings, a stand-in `ssh` with real rsync, retention, the
    once-per-failure webhook, fetch and import); by hand against a real OpenSSH server and the
    moto S3 server (12 MB multipart upload, download, delete); and
    `packaging/test/test-offsite.sh` (panel, SSH storage, SeaweedFS's S3 server, which checks
    signatures like real S3, and a second panel as the new machine) in Docker: 39 checks passed
    in a cloud thread (copy after Back up now and after scheduled backups with the panel
    stopped, retention on the storage, a storage that's down, restore, a damaged copy refused, a
    changed host key, a 110 MB multipart S3 upload and download, the new machine's import), and
    on Quentin's PC with the internet the import downloaded the real Bedrock server and started
    it. MinIO no longer publishes images that can be pulled, so the test uses SeaweedFS 3.80.

### 1.16.12: Bedrock that keeps up, and update alerts *(released 21 Nov 2026)*

20. **Bedrock servers that update themselves (opt-in), and a notice when any server has an
    update.** Bedrock clients update automatically and then can't join an older server, so
    owners update by hand within hours of every release. Java owners don't hear about new
    Paper or Fabric builds or Minecraft releases unless they go looking.

    - **Bedrock, per server:** **Update automatically** (off by default). A daily systemd timer
      (`redstonepanel-bedrock-update@`) checks the download-links API. When there's a new
      version it warns players in game, waits five minutes, backs up, updates and restarts, and
      posts a webhook event. A failed update puts the old server back from the "Before update"
      backup and shows under **Needs attention**.
    - **Update alerts for every server:** the same daily check looks for a newer Bedrock
      release, Minecraft release, Paper build or Fabric loader for each server, and shows
      **Update available** on the dashboard row and the server header, with the existing
      **Update** one click away. It also sends one webhook message per new version, never
      repeated. Snapshots and pre-releases are ignored.
    - Works on cluster nodes: the master shows each node's alerts, and a node runs its own timer.

    **How:** `core/updates.py`, reusing the version lookups in `core/javaservers.py` and the
    Bedrock downloader. Results are cached in `/var/lib/redstonepanel/updates.json` so the
    dashboard never waits on the network.

    **Size:** a few days.

    **As built:** `core/updates.py`. Changes from the plan:
    - **One timer for the machine, every 6 hours** (`redstonepanel-updates.timer`, 00:15, 06:15,
      12:15, 18:15 plus up to 15 minutes' random delay, `Persistent=true`) instead of a daily
      `redstonepanel-bedrock-update@` per server: one look at Mojang's API covers every Bedrock
      server, and a day's wait would lock Bedrock players out for most of it. It runs
      `redstonepanel check-updates`, so it works while the panel is stopped. The panel writes and
      enables the units when it starts, so upgrading the package sets it up.
    - **The download comes first.** The zip is downloaded (minecraft.net and
      minecraft-services.net hosts only, also after redirects) and checked (a real zip, no
      `..`, absolute paths or links, has `bedrock_server`) before anyone is warned, so a failed
      download changes nothing. The panel now unpacks Bedrock in Python instead of `curl | jq`,
      `wget` and `unzip`, for new servers and the Update button too.
    - **Rollback** keeps every file the zip replaces in a staging folder, so the old program goes
      back exactly. The world comes back from the "Before update" backup (`pre-update`, the
      newest three kept); the world the new version may have converted is kept as a "Before
      restore" backup. "Started" means BDS logged `Server started.` within 3 minutes; screen
      exiting means it stopped. The stop before the backup sends Bedrock's own `stop` first, so
      it saves the world.
    - **The Update button uses the same path** (no warning, since someone pressed it).
    - **Java servers are never updated automatically**; they get the alert only, because a new
      Minecraft version can break mods and plugins. The alert covers a newer release (vanilla,
      Paper, Fabric), a newer stable Paper build of the same release, and a newer stable Fabric
      loader.
    - **Clusters:** alerts travel in the `update` field of each server in `/api/servers`, which
      the master already reads from its nodes, so no new cluster routes; the settings routes are
      under `/api/servers/{name}/updates`, which nodes already accept from the master.
    - Webhook events `update_available` (on by default, once per version per server), `updated`
      and `update_failed` (on by default). Failures show under **Needs attention** until the next
      successful update.

    **Tested:** `tests/test_updates.py` (30 tests: the links API and a retried non-zip download, and host allowlist, Java alert
    rules, unsafe zips, symlinks in the server folder, keep-files, put-back, alert once per
    version, stale alerts, warning steps and order, failed download/backup/start, rollback,
    stopped servers stay stopped, the timer only updates opted-in servers). End to end,
    `packaging/test/test-bedrock-update.sh` (43 checks, in CI with the cluster scripts): a
    stand-in BDS and a stand-in download API in a systemd container; the timer's run warns,
    stops with `stop`, backs up, keeps settings and world, starts 1.0.0.2; a release that dies
    on start is rolled back to 1.0.0.2 with its world; the Update button; refused hosts and
    damaged zips leave the server running. With a real Bedrock Dedicated Server on Quentin's PC
    (Docker, 21 Nov 2026): a new server got 1.26.66.1 from minecraft.net and stayed up; the
    timer updated a real 1.26.65.1 server to 1.26.66.1 (warnings in chat, `stop` and "Quit
    correctly", Before update backup, settings kept, "Server started."); the Update button
    reinstalled it the same way. Once minecraft.net answered a third download in five minutes
    with something that wasn't a zip, so a non-zip answer is now logged (size, type, first
    bytes) and the download is tried once more after 30 seconds. The screenshot demo takes
    `update-alert.png` and `bedrock-auto-update.png` in both themes.

    **Fixed in the same release: Bedrock always saves before it stops.** Found while testing:
    the ordinary **Stop** and **Restart** of a Bedrock server only ran `systemctl stop`, whose
    SIGTERM goes to `screen`, which hangs up on `bedrock_server`, so it quit without saving and
    the last minutes of play could be lost. The game servers' drop-in now has
    `ExecStop=redstonepanel stop-unit %N $MAINPID`, which types Bedrock's own `stop` into its
    console and waits up to 75 seconds for it to exit (it logs "Quit correctly") before systemd
    ends what is left. Because it is in the unit, every stop is covered: Stop, Restart, backups,
    restores, moves, updates, scheduled restarts, uninstalling and shutting the machine down.
    Java servers are untouched (they save on SIGTERM). Tested with `tests/test_safe_stop.py`
    and `packaging/test/test-bedrock-stop.sh` (a stand-in BDS that only writes its world when it
    gets `stop`, through the Stop and Restart buttons, the restart timer and `systemctl stop`),
    and a real Bedrock Dedicated Server on Quentin's PC.

### 1.16.13: less downtime for big worlds, and finding panels on the network *(released 21 Nov 2026)*

20a. **The rest of 1.16's moves: a pre-copy, and Find panels.** Left over from 1.16.0 (item 12)
    and fleet.md phase 3. Moving a big world stops the server for as long as the whole folder
    takes to pack, copy and unpack, which is minutes for a world of several gigabytes. And adding
    a node means knowing its address and visiting it to paste a join code.

    - **Pre-copy while it runs** (an option in the **Move** window): the folder is packed and
      sent while the server keeps running, and the target unpacks it into a hidden folder next
      to its servers. Then the server stops and only what changed since (and a list of what was
      deleted) is packed and applied over that copy. The server is down for that second, small
      step only. The move window says how long the server was down.
    - **Find panels on your network** (Panel Settings › Cluster › Add a node): the master asks
      every address of its own private networks (each up to a /24, at most four) for
      `/api/panel-info` on ports 8443 and 8080, and lists the RedstonePanels that answer with
      their name, address and whether they're standalone, already a node here, or in another
      cluster. **Add to cluster** makes a join code and says where to paste it. Nothing is
      added without an admin pasting the code into the other panel, as before.

    **How:** `core/transfer.py` gets `precopy`/`base` on export, `stage()` and a `base` on
    import (cluster contract 5, new node route `POST /api/cluster/transfers/{id}/stage`);
    `core/moves.py` runs the two rounds. `core/discovery.py` does the search with the standard
    library (`ip -j addr`, http.client, a thread pool). `/api/panel-info` adds
    `"app": "RedstonePanel"` and the cluster role.

    **Size:** a few days. The careful parts: never missing a changed file (a file's size,
    times and inode are noted *before* it is read, and anything changed within two seconds of
    that counts as changed), and applying the changes without writing through links.

    **As built:** as above. Unit tests in `tests/test_precopy.py`: the second
    archive holds only changed, new and deleted files; a world edited in place (same size),
    new and deleted files, a deleted folder, a file that became a folder and a new link all
    arrive so B's folder equals A's; a file that shrinks while read keeps the archive valid;
    deletions and changes can't reach outside the staged folder through a link; cancelling
    removes the staged copy; the master's job runs in order and cleans up both members after a
    failure in either round; older nodes are refused a pre-copy with a clear message. Discovery:
    only private networks, capped at /24 and four networks, never this machine, HTTPS preferred,
    nodes recognised, answers from other software ignored, a real HTTP answer read. The
    multi-panel test `packaging/test/test-move.sh` (Ubuntu 24.04 containers in a cloud thread,
    48 checks, all passing) moves a stand-in Bedrock server that writes to its world ten times a
    second, with a 20 MB world file, using a pre-copy: down for 1 to 2 seconds, every world file
    identical on the node and the file it kept writing complete up to the stop, nothing staged
    or archived left behind. Find panels, run on the master, found the node (marked as a node
    here) and a third, standalone panel on the same /24 in about 12 seconds; a master user
    (not admin) is refused. Not tested: a multi-gigabyte world, and real Java/Bedrock servers
    (the pre-copy doesn't depend on the edition: it reads files, never the game).

### 1.16.14: port forwarding, for players outside your home *(released 21 Nov 2026)*

21. **A page that says what to forward on the internet router.** Asked for by Quentin
    (21 Nov 2026). The panel already keeps `ufw` on each machine in step, but players outside
    the house also need port forwards on the router in front (pfSense here), and which ports
    a server needs isn't obvious: Bedrock 1.26.50+ uses TCP plus fixed UDP ports, Java servers
    may also run Geyser or a voice-chat plugin, and in a cluster each server lives on a
    different machine behind one public address.

    - **🔀 Port forwarding** (admins): per server and per cluster member, the outside port,
      protocol, the machine's LAN address and inside port, and what each is for. Rows say
      **forward**, **only if you need them** (Query) or **leave closed** (RCON, NetherNet LAN
      discovery on UDP 7551, Phantom, the panel itself).
    - The game ports come from `manager.firewall_rules()`, the same logic ufw uses (1.16.11),
      so the router list and ufw never disagree. Extras read from the server folder: Query,
      RCON, Geyser (`bedrock: port`, `clone-remote-port`), Simple Voice Chat.
    - Two servers that want the same outside port on the one public address are called out.
    - The public address is typed in, or asked of the router itself (NAT-PMP, then UPnP on the
      default gateway); never an outside "what's my IP" service. Carrier-grade NAT (100.64/10)
      and double NAT are explained.
    - **Check from here** connects to the public address (Java status ping and RakNet ping
      confirm it's the right server; NetherNet TCP connect), with a plain note that it needs
      NAT reflection and that a phone on mobile data is the real test.
    - Step-by-step for pfSense (Firewall > NAT > Port Forward, the exact values per rule,
      TCP/UDP in one rule, static DHCP mappings, NAT reflection, IPv6, dynamic DNS) and for
      other routers.

    **How:** `core/portforward.py`; `GET /api/port-forwarding` (the master asks each node's
    `GET /api/port-forwarding/local`, added to the node allowlist; nodes older than 1.16.14
    fall back to their server list). `CLUSTER_API` unchanged. No new dependencies.

    **Size:** a few days.

    **As built (MR, 21 Nov 2026):** as planned. Tested with `tests/test_portforward.py` (34
    tests: port parsing, Geyser and voice-chat configs, Bedrock NetherNet/RakNet rows, clashes,
    old-node fallback, NAT-PMP against a stand-in, Java status and RakNet pings against stand-in
    servers, the API and admin-only access) and the new `packaging/test/test-port-forwarding.sh`
    (master + node in Docker with ufw, stand-in Bedrock servers, 26 checks: each machine's LAN
    address, rows per server, the clash and its fix after a port change, double NAT and CGNAT
    warnings, no NAT-PMP/UPnP on Docker's gateway, and Check from here before and after a
    listener), run in a cloud thread. Not tested: a real pfSense with NAT-PMP or UPnP turned on,
    and a Bedrock player joining through a real port forward from outside.

    **Fixed in the same release: the phone menu's last servers.** Found in 1.16.10's screenshots:
    on a short phone the ☰ menu pinned the account footer (name, Sign out, Users, Settings,
    Password) over the bottom of the menu, leaving the server list a strip about two servers
    high, so the last servers looked hidden behind the footer. Below 768 px the whole menu now
    scrolls as one page and the footer comes after the last server. Desktop is unchanged.
    Tested with `tests/test_phone.py` (the phone CSS and the footer's place in the page) and
    Playwright at 360 x 640, 375 x 667 and 390 x 844 in both themes (canned data, four servers).

### 1.17: server performance and tuning *(released 22 Nov 2026)*

21. **How well each server runs, its history, and what to change.** 1.11 answers "is the
    machine all right?". This answers "is the game lagging, since when, and why?", and
    suggests fixes based on what was measured, not a fixed checklist.

    Why here: asked for after 1.12 (from a "performance dashboard" proposal, reviewed below).
    It's mostly read-only and builds on 1.11's sampler. It comes after 1.14 because several
    suggestions are "install this mod or plugin" (Lithium, FastAsyncWorldEdit, spark), which
    1.14 makes one click, and after 1.16 because one fix is moving a
    server to a less busy node. It takes the resource graphs out of 2.0, because TPS without
    history only says how things are right now.

    **What 1.11 already shows** from the proposal: CPU, memory and disk use, network rates,
    players online, uptime, per-server memory, folder size, warning colours, and webhook
    messages when a server stops or crashes (1.8). Those stay as they are.

    **New on each server's Overview (a Performance card) and the dashboard's server rows:**
    - **Tick health.** Paper: RCON `tps` (1, 5, 15 min) and `mspt`. Vanilla and Fabric
      1.20.3+: RCON `tick query` (average and percentile ms per tick); TPS is
      `min(20, 1000 / ms)`. Older Java releases and Bedrock have no command for it, so the card
      says "not available" rather than guessing. Polled every 30 s per running server with
      RCON, alongside the player list.
    - **Memory.** The heap limit (`-Xmx` from the unit) next to what the process uses (the
      unit's cgroup). Heap actually in use needs the JDK's `jcmd`, which the headless JRE
      doesn't have, so it isn't shown.
    - **World size** (the world folder, in 1.11's background size walk), **mods/plugins
      loaded** (1.12's list), and **connections** to the game port (`/proc/net/tcp` and
      `tcp6`, counted per port, no new tool).
    - **Address and "updated N s ago"** in the server header, so a stale view is obvious.

    **History (moved from 2.0).** 1.11's sampler writes every 60 s to a small fixed-size ring
    file per server and for the host under `/var/lib/redstonepanel/metrics/`: CPU, memory,
    players, TPS/MSPT; host CPU, memory, disk, network. 24 hours at 1-minute resolution,
    7 days at 15 minutes. Charts are drawn as inline SVG by `app.js` (no chart library) on the
    Performance card and the dashboard. Live numbers keep refreshing every 10 s only while the
    page is visible; history is written whether anyone is watching or not. No `psutil`, no
    database.

    **Memory setting.** Every Java server is made with `-Xms1G -Xmx2G` and nothing in the
    panel changes it. Add **Memory** to Maintenance (admins): rewrite the unit's `-Xms`/`-Xmx`,
    refuse a total across running servers that leaves under 1 GB for the system, and restart
    on request.

    **Resource limits (moved up from the proposals).** Beside Memory, optional **Hard memory
    limit** and **CPU share** per server, written as systemd `MemoryMax=` and `CPUQuota=` in the
    unit, so one runaway server can't starve the others. The memory limit defaults to the heap
    plus a margin for Java's own use, and the card shows when a server is being held back.

    **Suggestions.** Each one is shown only when its condition is measured, says what was
    seen, and links to where it's changed (the `server.properties` editor, Memory, the Mods
    tab, Backups). Nothing is applied automatically, because every change here trades world
    behaviour for speed and only the owner can make that call.
    - TPS under 18 for 10 minutes: lower `simulation-distance` first, then `view-distance`
      (Bedrock: `tick-distance`). Profile with **spark** (a Paper plugin and Fabric mod).
    - Fabric with no performance mods: **Lithium** (and **FerriteCore** when memory is
      tight). Vanilla with low TPS: switch it to Paper or Fabric (1.19; until then, a new
      server).
    - Paper with WorldEdit: **FastAsyncWorldEdit** does the same edits off the main thread.
    - Process memory at its `-Xmx` with frequent restarts: raise Memory, if the host has
      room. All `-Xmx` together above the host's RAM minus 1 GB, or swap in use: lower one or
      move a server to another node.
    - A big world with no world border (`worldborder get`): set one, and pre-generate with
      **Chunky** so exploring doesn't generate chunks during play.
    - No backup schedule; `logs/` over 1 GB; worlds on a rotating disk
      (`/sys/block/*/queue/rotational`).

    **Alerts.** The 1.8 webhook gains "TPS under 15 for 5 minutes" and "disk over 95 %",
    each at most once an hour per server. Off by default.

    **Left out of the proposal, and why.**
    - A separate Node.js or Python monitor with its own installer: the panel already runs
      as that process, so this is a feature of it.
    - Fixed advice such as "set `-Xmx6G`", "upgrade to 8–16 GB" or "dual-core": the right
      heap depends on the host and the other servers, so suggestions come from measurements.
      Minecraft's main loop is one thread; core speed matters, core count much less.
    - Raising `view-distance` to 10–12 adds load rather than removing it.
      `sync-chunk-writes=true` and `max-tick-time=60000` are already the defaults;
      `entity-broadcast-radius-per-player` isn't a real setting (the nearest is
      `entity-broadcast-range-percentage`); `use-native-transport` is on by default.
    - Citizens → CustomNPCs and Vault → "SimpleVault": CustomNPCs is a Forge mod that
      can't run on Paper, and Vault is already tiny. Only replacements that exist for the
      server's loader are suggested.
    - Setting `server-ip`, CDNs for resource packs, "clustering for large player bases"
      (see Not planned: load balancing), and version control for config files (Backups
      already keep them).

    **How:** `core/perf.py` (RCON parsing, ring files, suggestions) next to `core/host.py`;
    `GET /api/servers/{name}/perf` and `GET /api/host/history`. The RCON command runs as a
    read-only query, never changing state.

    **Size:** one to two weeks. The ring file format and the SVG charts are the fiddly parts.

    **As built:** `core/perf.py`, built as one release in stages (asked 21 Nov 2026). Tick health
    sends only `tps`/`mspt` (Paper, Purpur, Folia) or `tick query` (everything else, and Paper as
    a fallback), cached 25 s per server; no RCON, Bedrock, a stopped server or an older version
    each say why it's not available. History is one ring file per server plus `host.ring` under
    `/var/lib/redstonepanel/metrics/` (0700, files 0600): an 8-byte header, then 1,440 one-minute
    and 672 fifteen-minute slots of a uint32 time and five float32 values (NaN = not measured),
    about 50 KB each. A slot is found from its time, so there's no head pointer to lose in a
    crash; each write recomputes its 15-minute average from the minute slots. A daemon thread
    (`perf.sampler()`, started in `run.py` next to the backup-copy sweep, nice 10) samples every
    60 s with its own previous sample, so it doesn't disturb the dashboard's rates. Server
    fields: CPU % of the machine, process memory, players, TPS, MSPT; host: CPU %, memory %, the
    servers' disk %, network in and out (without `lo`). Routes: `GET /api/servers/{name}/perf`,
    `GET|PUT /api/servers/{name}/resources` (PUT admins only, logged as `[PERF]`) and
    `GET /api/host/history` (also on the node allowlist, read-only); the dashboard's server rows
    gain `tps` and `mspt`. **Memory** and the limits ended up as one **Memory and limits** card
    on Maintenance rather than two settings. The heap check counts only *running* Java servers
    and keeps 1 GB for the system, or 768 MB on machines with 3 GB or less, because a 2 GB
    Raspberry Pi reports about 1.8 GB and its default 1 GB heap must still fit. Limits are a
    drop-in (`minecraft-NAME.service.d/redstonepanel-limits.conf`), not part of the unit, so
    every path that rewrites the unit (update, Java change, restore, move) keeps them; they're
    also set live with `systemctl set-property --runtime`. "Automatic" is the heap plus half
    again (at least 512 MB): a smaller margin made healthy servers look like crashes. Limits stay
    on the machine (a move doesn't take them; a restore puts them back from `limits.json`).
    "Held back" reads `cpu.stat` `throttled_usec` between samples, `MemoryCurrent` against the
    limit, and `Result=oom-kill`. Suggestions dropped "move a server to another node" as its own
    rule (it's part of the memory ones) and added swap; "frequent restarts" means `NRestarts` ≥ 2.
    The webhook gets `tps_low` and `disk_full`, off by default, once an hour per server or disk.
    Charts are inline SVG drawn at their real width (text stays readable on phones), one
    measure per chart, a crosshair and tooltip on hover or touch, two colours checked for colour
    blindness and contrast on both themes. Tested: 37 unit tests (`tests/test_perf.py`: tick
    parsers with Paper's colour codes, ring wrap-around and averaging, refusals, the 2 GB Pi,
    drop-in contents, suggestions, alerts); `test-install.sh` on Ubuntu 24.04 in a systemd
    container with a stand-in Java server: Memory rewrites the unit with the same Java and the
    restart picks it up, `MemoryMax`/`CPUQuota` applied live, limits off, history written,
    uninstall removes the drop-in (cgroup `memory.max`/`cpu.max` are checked where the host has
    cgroup v2 controllers); the screens with canned data at 1440 and 390 px in both themes.

### 1.17.1: why did it crash? *(released 22 Nov 2026)*

22. **When a server crashes or won't start, say why in plain words, and offer the fix.** Today
    the owner gets a "crashed" webhook and then reads `crash-reports/` and `logs/latest.log`
    by hand. Mod and plugin conflicts, missing dependencies and the wrong Java are the
    commonest reasons a server won't come up, and the panel already knows the mods, their
    dependencies and the Java each version needs.

    - **A "Last crash" card** on the server's Overview after a crash or a failed start: the
      newest crash report or the end of the log, with the error lines highlighted and the
      rest folded away.
    - **Known causes, named:** a missing dependency ("Sodium requires Fabric API"), a mod for
      the wrong loader or Minecraft version, the wrong Java (`UnsupportedClassVersionError`),
      the port already in use (`FAILED TO BIND TO PORT`), out of memory, an unaccepted EULA,
      and a corrupt chunk or `level.dat`.
    - **The likely mod or plugin:** frames and "Suspected Mods" lines in the crash report are
      matched against the installed list, and the card names it, with **Turn off and restart**
      (renamed to `.disabled`, as 1.12 already does) and **Undo the last mod update** when that
      is the most recent change.
    - The crash webhook gains one line with the cause, and **Needs attention** links to the card.
    - Nothing is changed without a click, and a backup runs first when the fix touches the world.

    **How:** `core/crashes.py` (pattern table and matching), run from the existing
    `ExecStopPost` notification. Tested against real crash reports for each cause, collected
    on purpose in the systemd container.

    **Size:** about a week; the pattern table is most of it and grows with what people report.

    **As built (1.17.1):** `core/crashes.py`, called from `notify.unit_event()` (the drop-in's
    `ExecStopPost`) whenever a stop wasn't asked for, so a failed start counts too: a port in
    use or an unaccepted EULA makes Minecraft exit 0, and those are reported as "stopped" with
    the cause. It reads a crash report from `crash-reports/` only if written in the last 10
    minutes, the end (256 KB) of `logs/latest.log` (Bedrock `server.log`), and this run's
    journal by `_SYSTEMD_INVOCATION_ID`, because the wrong Java fails before the server opens
    its log; a log older than 10 minutes is looked at last. Files are opened one component at a
    time with `O_NOFOLLOW` (the hook runs as root). Causes are a table of line patterns, first
    match per cause: Fabric's "Mod 'X' (x) … requires … which is missing / wrong version"
    (every missing dependency of that mod in one line, with friendly names such as Fabric API),
    Paper's "Unknown/missing dependency plugins" and "Unsupported API version",
    `UnsupportedClassVersionError` (class file version minus 44 gives the Java, both needed and
    running), `FAILED TO BIND TO PORT` and Bedrock's "Network port occupied" (with the port from
    `server.properties`), `OutOfMemoryError` or systemd's `oom-kill` (the 1.17 hard limit), the
    EULA, `level.dat`, and chunk/region errors. A real crash report often only says "Failed to
    initialize server", so the log's causes are added to the report's. Suspects come from
    "Suspected Mods", mixin "from mod", Paper's "Error occurred while enabling" and "Could not
    load 'plugins/x.jar'", and the mod named in missing-dependency lines, matched against the
    installed jars' ids, names and file names. The record is `/var/lib/redstonepanel/crashes/
    NAME.json` (0600): causes, up to 400 log lines with error lines marked, suspects, and the
    last mod update if it was in the last 3 days. Routes: `GET|DELETE /api/servers/{name}/crash`,
    `POST …/crash/turn-off` (only a file the record names) and `POST …/crash/undo` (both admins
    only, logged as `[CRASH]`, then restart and close the card). The webhook message gets the
    first cause, or "Likely cause: the mod X"; **Needs attention** shows an undismissed crash for
    a week (and adds the cause to "keeps crashing"). The world-touching fixes in the plan
    (restoring a backup for a damaged world) stay as advice pointing at the Backups tab, which
    already backs up first, so nothing here touches the world. Found while testing:
    `stop_requested()` counted any queued job, and a server that dies within a second of starting
    exits while its start job waits for `ExecStartPost`, so the wrong Java was reported as
    "stopped"; now only stop and restart jobs count. Tested: `tests/test_crashes.py` (23 tests)
    with logs and crash reports from real servers made to fail on purpose with Java 21: vanilla
    26.3 (needs Java 25), vanilla 1.21.4 without the EULA, with its port taken, with a
    corrupted `level.dat` and with a 40 MB heap, and Fabric 0.20.1 with Ledger from Modrinth but
    no Fabric API or Fabric Language Kotlin, all named correctly (`tests/crash_samples/`);
    `packaging/test/test-crashes.sh` (21 checks, also in the GitHub `cluster` job): the installed
    .deb's real hooks write the record as root, the webhook line, Needs attention, the API,
    Turn off and restart, the wrong Java from the journal, a failed start that exits 0, Dismiss;
    the card with canned data from the real Fabric failure at 1440 and 390 px in both themes.
    The release also makes the RedstonePanel logo and name link to the project website
    (redstonepanel.cielocloud.org).

### 1.17.2: Advanced options on New server *(released 22 Nov 2026)*

- **Choose what New server otherwise decides: name, port, build, Java, heap, startup flags,
    world and the common settings.** Asked for on 21 Nov 2026 after trying
    [minecraft-server-manager](https://github.com/anefzaoui/minecraft-server-manager), a
    Docker-based Java panel whose wizard exposes every setting of its server image. The ideas
    that fit a native systemd panel are rebuilt here (no code taken; it is MIT licensed).
    Plan: the Claude Doc "Advanced options for new Java servers".

    Why here: it reuses 1.17's memory checks, needs nothing from 1.18 or 1.19, and gives 1.20's
    new types and modpacks a place for their builds.

    - **A collapsed Advanced options section** under the existing form. Closed, New server works
      as before. Every field is optional; empty means "as without Advanced options".
    - **Server:** the name (`minecraft-NAME`, lower-case letters, digits and dashes; a Bedrock
      name can't contain "java") and the game port, both checked for clashes before anything is
      downloaded.
    - **Software (Java):** pin a Paper build or Fabric loader version (listed from Fill and Fabric
      meta, unstable ones labelled), show Vanilla snapshots and pre-releases of the current
      cycle, and choose an installed Java (never older than the version needs).
    - **Memory (Java):** the heap, refused when it leaves under 1 GB for the system (768 MB on
      machines with 3 GB or less). Java starts with half of it.
    - **Hard limits (Java and Bedrock):** 1.17's hard memory limit (Automatic for Java, or a size)
      and CPU limit in cores, set through `perf.set_resources()` before the first start, so the
      drop-in is there from the start. A size too close to the heap is refused before any download.
    - **Startup flags (Java):** none, or Aikar's flags (with the heap fully allocated up front,
      as Aikar recommends), plus extra flags for admins: only `-XX:`, `-D` and `-Xss`, never
      `-XX:OnError`, `OnOutOfMemoryError`, `Flags` or `VMOptionsFile`, and none of the characters
      systemd interprets. Kept in `/var/lib/redstonepanel/jvm-flags.json` and written into the
      unit on every rewrite, so Update, Memory, a Java switch, restore and moves keep them.
      **Maintenance → Java → Startup flags** changes them later.
    - **World:** seed, world type (Java: Default, Flat, Large biomes, Amplified; Bedrock:
      Default, Flat) with the right `level-type` spelling for the version, and the world
      folder name.
    - **Settings:** MOTD (Bedrock `server-name`), game mode, difficulty (numbers before Java 1.14),
      max players, online mode, whitelist/allowlist players and Java operators. A chosen template
      is applied first and these win; its values show as hints.
    - **Nodes:** the master sends the same object; nodes need contract 6, otherwise the section
      says to update RedstonePanel there.

    **Not included, and why:** Spigot/CraftBukkit (BuildTools compiles on the machine; Paper runs
    their plugins), Folia, Pufferfish and Leaf (Folia breaks most plugins; the forks can join the
    Paper family if asked), hybrids such as Mohist and Arclight (mods plus plugins break
    unpredictably), Limbo and Sponge, CurseForge auto-download (see 1.20), Docker settings, JMX,
    disk quotas, auto-pause (a scheduled-commands idea, not a deploy option). Add-ons at creation
    join 1.20.

    **How:** `core/deployopts.py` (checks, Aikar's flags, the flags store),
    `ServerDeployRequest.advanced`, `GET /api/java/builds`, `GET /api/java/snapshots`,
    `POST /api/servers/{name}/jvm-flags`; `CLUSTER_API` 6.

    **Size:** about a week.

    **As built (21 Nov 2026, MR on `feature/advanced-deploy-options`):** as planned, except that
    templates don't store the Software, Memory and Startup flags groups yet. Rebased on 1.17.1
    on 22 Nov 2026 and the hard limits added. Tested:
    `tests/test_deployopts.py` (29 tests, including the hard limits: every check, flags in the unit across rewrites, pinned
    Paper and Fabric builds, snapshots and the downgrade check, deploy with every option,
    template order, Maintenance flags); `test-install.sh` (refusals with nothing left behind,
    flags on Maintenance, `jvm-flags.json` 0600); `packaging/test/test-advanced-deploy.sh`
    with real downloads on Docker Desktop, 33/33: Paper 26.3 with every option (build 256 pinned,
    Java 25, Aikar's flags plus an extra flag, flat world, Notch whitelisted and op), Fabric with
    loader 0.20.0 pinned, and Vanilla 26.4-snapshot-10, each reaching "Done"; updating the
    snapshot back to 26.3 refused. Rerun after the rebase with the hard limits (build 257 pinned;
    Automatic memory 1.5G and 1.5 cores in the drop-in and applied by systemd): all passed, as did
    `test-install.sh` with the limit refusals.

### 1.18: helpers with their own access, and SFTP *(released 22 Nov 2026)*

23. **Give a helper access to only their servers, and let people use FileZilla or WinSCP.**
    Today any `user` account can do everything to every server, which stops owners from
    adding a helper. SFTP is the most-noticed table-stakes gap: Pterodactyl, AMP and
    PufferPanel all have it, and it's how people move big worlds and edit many configs with the
    tools they know. The two go together, because an SFTP login must only reach the servers
    its account may use.

    Why here: moved up from 2.0, ahead of type switching, because it changes who can safely use
    the panel at all, while the rest are conveniences for the owner. It comes after 1.16.7
    (two-factor) because helpers' accounts make the sign-in matter more.

    **Per-server permissions.**
    - **Users → (account) → Servers:** for each server, tick **View**, **Console & chat**,
      **Start/stop/restart**, **Players** (whitelist, kick, ban), **Files**, **Mods & plugins**,
      **Settings** and **Backups** (make and download; restore stays admin-only). Presets:
      **Moderator** (view, console, players) and **Co-owner** (everything but deleting).
    - Admins stay admins: they're effectively root anyway. A user with no grants sees an
      empty dashboard with a note to ask an admin.
    - The dashboard, server list, Needs attention and webhooks list only what the user may
      view, and every API route checks the grant, with a test per route as the cluster's
      allowlist already has.
    - On a cluster, grants for node servers are kept on the master, as the master's users are.

    **SFTP.**
    - A built-in SFTP server on port 2022 (configurable), run as its own systemd unit
      `redstonepanel-sftp.service`. Sign in as `account.server` with the panel password or an
      SSH key added under **🔑 Password → SSH keys**. Accounts with two-factor on must use a key,
      since SFTP clients can't ask for a code.
    - Each session sees only that server's folder, and files are read and written through the
      same confined code as the file manager (`openat(O_NOFOLLOW)` per component, written as
      `minecraft`). Needs the **Files** grant; admins can reach every server.
    - The server page shows the address, port and username, with a **Copy** button and a
      `sftp://` link that FileZilla and WinSCP open.
    - Uploads and deletes are logged with who did them (`[SFTP] alex uploaded …`), and failed
      sign-ins count towards the existing rate limit.
    - Cluster nodes run their own SFTP server for their servers and check sign-ins with the
      master over the cluster link.

    **How:** grants in `/var/lib/redstonepanel/grants.json`, checked by one dependency in
    `core/auth.py`. SFTP uses `python3-paramiko`, which is in Ubuntu's and Debian's archives, as
    a Recommends; without it the SFTP setting explains how to install it. `core/sftp.py` maps
    SFTP operations onto `core/files.py`.

    **Size:** two to three weeks: one for the permissions and their per-route tests, the rest
    for SFTP and its security tests (path escapes, symlinks, the sign-in limit).

    **As built (22 Nov 2026, MR !103):** as planned, with these
    differences.
    - **One rule per route, not a dependency.** `core/grants.py` holds a table with a rule for
      every API route (`public`, `user`, `signed`, `admin`, `node`, `proxy`, or a permission,
      optionally with the path parameter that names the server). The middleware in `main.py`
      finds the route's template and applies the rule; a route missing from the table is
      admin-only, and `tests/test_grants.py` fails when a route has no rule. Server lists, the
      dashboard, Needs attention, the cluster overview and the activity log are cut down to
      what the account may view, and each server carries the account's `perms` so the page
      hides the tabs and buttons that would be refused.
    - **Clusters:** the master keeps node grants under `<node id>/<server>` and checks the
      inner route's rule before it proxies, then tells the node what the user may do in an
      `X-RedstonePanel-Perms` header that only a node token can send. A master older than 1.18
      sends no header and the node gives its users what they could always do. `CLUSTER_API`
      stays 6. A moved server takes its grants along.
    - **Updating:** the first start of 1.18 gives the user accounts that already exist the old
      user rights (everything except Files and Mods & plugins) on every server, so nothing
      changes for them; accounts made afterwards start with nothing. Trusted-LAN visitors
      keep the same old rights.
    - **Tightened for users:** importing a server, the removed-servers list and restore,
      editing and deleting templates, the cluster's list of moves and pushing a template to a
      node are admin-only now, since none of them belongs to one server a grant could name.
    - **SFTP is off by default** and turned on under **Panel Settings → SFTP**: opening a new
      port on a machine that may face the internet should be the owner's choice. The panel
      writes `redstonepanel-sftp.service` (`redstonepanel sftp-serve`) itself and opens or
      closes the port in ufw.
    - **Node servers aren't reachable through the master's SFTP,** and nodes don't check
      sign-ins with the master: nodes never call the master (a design rule of the cluster).
      Each machine serves SFTP for its own servers and its own panel's accounts; a node
      server's Files tab says so on the master.
    - **Sign-in:** `account.server` is split at the last `.minecraft`, so account names with
      dots work. Password (panel or Linux account) or an SSH key (Ed25519, ECDSA, RSA of 2048
      bits or more; ten per account, in `data/ssh_keys.json`). Accounts with two-factor must
      use a key. Failed sign-ins share the panel's limit through
      `/run/redstonepanel/signin-fails.json`. A session re-checks the account and its
      **Files** grant every 30 seconds, so disabling an account or taking the grant away ends
      it. Only the `sftp` subsystem is offered: no shell, exec or forwarding. The host key is
      ECDSA P-256 and its fingerprint is shown on the Files tab.
    - **Files:** new descriptor-based helpers in `core/files.py` (`open_fd`, `scan`,
      `stat_path`, `move`, `remove_file`, `remove_empty_dir`, `set_mtime`) walk each path
      component with `O_NOFOLLOW`, refuse files with other hard links and give new files to
      the folder's owner. Symlinks are listed but can't be followed, made or read through.
    - **Tested:** `tests/test_grants.py` (31 tests: the store, every route has a rule and each
      per-server route needs its permission, filtered lists, the proxy and the node side) and
      `tests/test_sftp.py` (19 tests against a live paramiko server: sign-in by password and
      key, two-factor, the grant, path and symlink escapes, hard links, revocation, no shell).
      `packaging/test/test-permissions-sftp.sh` (also in the GitHub `cluster` job) installs the
      .deb on Ubuntu 24.04 (paramiko 2.12) with two stand-in servers and checks, with the real
      OpenSSH `sftp` client: what each permission opens and refuses, the filtered dashboard,
      SFTP off until turned on, password and key sign-in for panel and Linux accounts, upload
      and download checksums, escapes through `..` and symlinks, a refused shell, access ending
      when a grant is removed, the shared sign-in limit, changing the port, turning it off,
      a start with no grants file (as after updating from 1.17.2) and running without
      `python3-paramiko`. `test-install.sh` still passes. Not tested on a real
      cluster end to end; the node side is covered by unit tests.

### 1.19: change a server's type or version *(released 23 Nov 2026)*

24. **Turn a Vanilla server into Paper or Fabric (and any other way round), and roll back an
    update, without making a new server.** Today a server keeps the type it was created with
    (1.9 left switching out), and **Update Server** only goes up. The usual dead end: someone
    starts on Vanilla, then wants plugins or mods, and has to make a new server and copy the
    world by hand. The second one: an update breaks a mod, and there's no clean way back.

    Why here: it's self-contained (Maintenance tab, `core/convert.py`) and needs nothing from
    1.16, 1.17 or 1.18, so it can be pulled forward if it's asked for first. It comes before
    1.20, which adds more types to the two families it defines. 1.17's "Vanilla with low TPS"
    suggestion then becomes "switch to Paper" instead of "make a new server".

    **What changes between types.** Every type shares `server.properties`, `ops.json`, the
    whitelist and ban lists, player data, advancements, statistics, data packs
    (`world/datapacks`) and the region files. Two things differ:

    - **World layout.** Vanilla and Fabric keep the Nether and End inside the world folder
      (`world/DIM-1`, `world/DIM1`). Paper keeps them in their own folders
      (`world_nether/DIM-1`, `world_the_end/DIM1`); it moves a vanilla world into that layout by
      itself on its first start, but never back.
    - **Add-ons.** Vanilla has none, Fabric loads mods from `mods/`, Paper loads plugins from
      `plugins/`. A mod can't run as a plugin or the other way round, though many Modrinth
      projects publish both (LuckPerms, Chunky, spark, Geyser, Floodgate).

    Later loaders (1.20) slot into the same two families: Quilt, Forge and NeoForge use the
    vanilla layout and mods; Purpur uses Paper's layout and plugins.

    **Every combination, at the same Minecraft version:**

    | From → to | World | Mods and plugins | Risk |
    | --- | --- | --- | --- |
    | Vanilla → Paper | Paper splits off the Nether and End on its first start; the panel doesn't touch the world. | None to carry. Offer the Paper bundles afterwards. | Low. |
    | Vanilla → Fabric | Nothing moves. | None to carry. Offer Fabric API and the performance bundle. | Low. |
    | Paper → Vanilla | The panel moves `world_nether/DIM-1` to `world/DIM-1` and `world_the_end/DIM1` to `world/DIM1`, and refuses if either target already exists. | `plugins/` is renamed `plugins.off`, kept for switching back. | Low to medium: what plugins kept (regions, homes, economy, logs) is unused; blocks they placed stay. |
    | Paper → Fabric | Moved back as above. | `plugins.off`; for each plugin whose Modrinth project has a Fabric build, offer that build. Its settings and data aren't carried over. | Medium, as above. |
    | Fabric → Vanilla | Nothing moves. | `mods/` is renamed `mods.off`. | **High if any mod adds content:** its blocks, items and entities disappear and its dimensions (`world/dimensions/<mod>/`) can't be reached. Server-side mods (Lithium, FerriteCore, Krypton) are safe to drop. |
    | Fabric → Paper | Paper splits the dimensions on first start. | `mods.off`; offer the Paper/Bukkit build of the same Modrinth projects. | High with content mods, as above. |

    Content mods are recognised from what the panel already knows: each mod's Modrinth
    categories and its client/server sides (from 1.13's lookup), the namespaces in the
    world's `level.dat` data-pack list, and folders under `world/dimensions/`. When any are
    found, the preview names them and the change needs the server's name typed to confirm.

    **Versions.**

    - **Up:** **Update Server** as today. Changing type and version together is allowed upwards
      only, and happens in that order (type at the current version, then the update) with one
      backup. If the new type has no build for the current version (Paper is often days behind a
      new release; Fabric starts at 1.14), the preview lists the versions both support.
    - **Down:** a world opened by a newer version can't safely go back, so there is no general
      downgrade. Instead, **Roll back the last update** restores the "Before update" backup
      *together with* the server software it was taken with. That needs the groundwork below.
      To play an older version with a fresh world, make a new server (already possible).
    - **Bedrock** has one type and always updates to the newest release, so none of this
      applies; rolling back a Bedrock update would need older downloads, which Mojang doesn't
      keep listed.
    - **Java ↔ Bedrock** isn't a type change: the world formats are different, and converters
      are lossy (see Not planned). For mixed players, the **Bedrock players** bundle (Geyser,
      Floodgate) already lets Bedrock clients join a Java server.

    **How a change runs** (Maintenance → **Change type or version**, admins; also from the
    master for a node's server, since it's under `/api/servers/minecraft*`):

    1. **Preview, changing nothing:** the target build, the Java it needs (offered for install as
       usual), the world moves, what happens to each mod or plugin (turned off, equivalent
       available, needs a library such as Fabric API), content-mod warnings, and whether there's
       room on disk for the backup.
    2. **Download first:** the new `server.jar` goes into a staging folder, as Update already
       does, so a failed download changes nothing.
    3. **Back up, always:** a "Before type change" backup (not optional, unlike mod updates).
    4. **Stop, swap and move:** replace `server.jar` and `.redstonepanel-server.json`, keep the
       old ones as `server.jar.previous` and `.redstonepanel-server.previous.json`, move world
       folders when leaving Paper, rename the add-on folder, install the chosen equivalents,
       rewrite the unit if the Java changes. Port, properties, players, backup and restart
       schedules and templates stay as they are.
    5. **Start and check:** wait for the server's "Done (" line (5 minutes). If it doesn't come up,
       put everything back automatically (old jar and info, world from the backup, add-on folder
       renamed back), start the old server, and show the log lines that explain why.
    6. **Undo:** **Undo type change** stays available until the next change or update, and does
       the same as step 5's automatic rollback.

    Every step goes in the activity log (`[UPDATE] alex changed minecraft-java from Vanilla 1.21.4
    to Paper 1.21.4 (build 232)`), and a "Server type changed" notification can be sent.

    **Groundwork it needs (useful on its own):**

    - **Backups record what made them.** Today backups leave out `server.jar` and every
      `.redstonepanel-*` file, so a backup doesn't say which type and version wrote its world.
      Add a small manifest to each archive (type, Minecraft version, build, panel version) and
      show it on the Backups tab. Restoring a world made by a *newer* version than the server
      runs is then refused with an explanation, instead of corrupting it.
    - **Update backs up first**, as mod updates already do (ticked by default), as a "Before
      update" backup that Roll back uses.

    **How:** `core/convert.py` (plan, layout moves, rollback) next to `core/javaservers.py`;
    `GET /api/servers/{name}/convert?to=paper&minecraft=1.21.4` (the preview),
    `POST /api/servers/{name}/convert`, `POST /api/servers/{name}/convert/undo`,
    `POST /api/servers/{name}/update/rollback`. Tests: layout moves and conflict refusals on a
    temp folder, content-mod detection, the manifest; an end-to-end run in the systemd container
    taking one real world Vanilla → Paper → Vanilla → Fabric → Paper and checking that the seed,
    region files and player data come through, plus a failed start that must roll back.

    **Size:** one to two weeks. The world moves are simple; the rollback on a failed start and
    the content-mod checks are the careful parts.

    **As built (22 Nov 2026, MR !105):** as planned, with these
    differences.

    - **Minecraft 26.1 changed the world layout** after this was written: every type, Paper
      included, now keeps all dimensions under `world/dimensions/`. So the folder moves apply
      only to worlds still in the older layout (up to 1.21.11); the panel tells the layouts apart
      from the folders on disk, and refuses a 26.1+ world that still has Paper's old folders
      beside the new ones (an unfinished upgrade). Paper 26.1+ still differs in one way, found by
      the end-to-end test: it keeps `game_rules.dat`, `scheduled_events.dat`, `weather.dat` and
      `world_gen_settings.dat` in each dimension's `data/minecraft` instead of
      `world/data/minecraft`, and Vanilla and Fabric won't start without them ("Overworld
      settings missing"). Leaving Paper, the panel moves the Overworld's copies back.
    - **Going to Paper,** the panel moves the dimensions itself when Paper's own folder
      (`world_nether`) is left from an earlier stay, because Paper only moves a dimension into a
      folder it can create.
    - **Content mods** are recognised from the jars themselves (block states, item models,
      dimensions, world generation; one level into bundled jars) and from Modrinth's categories
      and client side, not from `level.dat` alone, whose data-pack list turned out to name few
      mods. Disabled mods don't count.
    - **Changing type and version together** is one step with one backup, not two.
    - **Fabric API** is installed along with any Fabric builds chosen in the preview, since
      nearly all of them need it.
    - **Same type, newer version** stays with **Update Server**, which now takes a "Before
      update" backup first (ticked by default, newest three kept) and keeps the old
      `server.jar`, so **Roll back the last update** is the same undo.
    - **Undo restores the world before the software,** so its "Before restore" backup is
      labelled with the newer software that wrote it and can't be restored onto the older one
      by mistake.
    - The backup manifest is `.redstonepanel-backup.json`, the first member of every archive;
      Java backups since 1.16.11 already carried the server info file and show **Made by** too.
    - The change runs in the background (`GET /api/servers/{name}/convert` is its progress and,
      with `?to=`, the preview), so it also works through the master's proxy for a node's server.

    Files: `core/convert.py`; routes `GET`/`POST /api/servers/{name}/convert`,
    `POST …/convert/undo`, `POST …/update/rollback` (admins; reachable by the master like every
    route of a server, `CLUSTER_API` unchanged); new notification **Server type changed**.
    Tested: `tests/test_convert.py` (33 tests: layout moves and refusals, symlinks, content
    detection, the plan, every step of a change, a failed start, undo, update roll back, the
    manifest and the newer-world refusal); `test-install.sh` (status and refusals on an
    unrecognised jar); `packaging/test/test-convert.sh` with real downloads in the systemd
    container (a cloud Docker host, 22 Nov 2026): one world with a block placed in the Overworld,
    the Nether and the End goes Vanilla → Paper → Vanilla → Fabric → Paper, with LuckPerms'
    Fabric build swapped for its Paper build on the way; then Undo type change, a Fabric that
    can't start because a mod's dependency is missing (Vanilla comes back by itself, with the
    log line that says why), the typed-name check for a mod that adds blocks, and a Vanilla
    update rolled back. The blocks, seed and player data are checked after every step. 84/84
    on Minecraft 1.21.11 (Paper build 132, Paper's separate folders) and 81/81 with
    `MC=26.1.2 OLD=26.1.1` (the shared layout, Java 25). The first 1.21.11 run found two bugs in
    undo (the add-on tracking file, and the "Before restore" backup's label), fixed before
    this MR. The default (1.21.11) run is in the GitHub `cluster` job.

### 1.20: Forge, NeoForge, Quilt, Purpur and modpacks *(released 23 Nov 2026)*

25. **Run the server types and modpacks people actually ask for.** Forge, NeoForge and
    modpacks are the commonest reason a Java owner can't use the panel at all. 1.19 sorted
    every type into two families (vanilla layout with mods, Paper layout with plugins), so new
    types now slot into creating, updating, switching and the catalog.

    - **New types when creating a server:** **NeoForge**, **Forge** and **Quilt** (mods, vanilla
      layout) and **Purpur** (plugins, Paper layout). Purpur and Quilt are a `server.jar` like
      Paper and Fabric. Forge and NeoForge run their installer as `minecraft` in a staging
      folder, and the unit starts them with the `@libraries/…/unix_args.txt` file the installer
      writes, with `-Xms`/`-Xmx` from 1.17's Memory setting rather than `user_jvm_args.txt`.
    - **The catalog** filters Modrinth by the new loaders, and Hangar and Modrinth plugins work
      on Purpur as on Paper. 1.12's drop-in check accepts Forge and NeoForge mods on those
      types instead of refusing them.
    - **Modrinth modpacks:** **New server → From a modpack** searches Modrinth's modpacks, or
      takes an uploaded `.mrpack`. The panel reads `modrinth.index.json`, installs the loader
      and Minecraft version it names, downloads only server-side files (checked against the
      pack's SHA-512 hashes, from the hosts the format allows), and copies `overrides/` and
      `server-overrides/`. Updating to a newer pack version backs up first and keeps the world.
    - **CurseForge server packs, by upload:** most CurseForge modpacks publish a "server pack"
      zip. **New server → From a modpack → Upload server pack** unpacks it like an import, works
      out the loader and version from the pack, installs that loader itself (it never runs the
      pack's own start scripts) and keeps the pack's `mods/` and `config/`. The owner downloads
      the pack from CurseForge, so no API key is needed and authors' download choices are
      respected.
    - **Java per type:** Forge and NeoForge need the same Java as their Minecraft version, which
      the panel already installs.

    **Not included, and why.** A CurseForge browser in the panel: CurseForge's API needs a key
    issued to the project, its terms limit what third-party apps may do, and authors can
    block third-party downloads of their files, so many installs would fail half-way. Add it
    only if people ask, with each admin pasting their own key and blocked files linking to
    CurseForge's download page. SpigotMC and similar sites have no file hashes and many paid or
    external-link resources, so they stay drag-and-drop.

    **How:** new type handlers in `core/javaservers.py` (Forge/NeoForge installer runs, Purpur's
    and Quilt's download APIs), `core/modpacks.py` for `.mrpack` and server packs, built on
    1.13's downloader. Tested end to end with a real pack of each kind, and type switching
    (1.19) tested for Fabric ↔ Quilt and Paper ↔ Purpur.

    **Size:** two to three weeks; Forge's installer and the modpack update path are the slow
    parts.

    **As built (22 Nov 2026, MR !104):** as planned, with these
    differences. Quilt is not a `server.jar`: like Forge and NeoForge it has an installer, which
    the panel runs as `minecraft` in the new server's folder (or, for an update, in a staging
    folder that is swapped in only when it worked). What the unit starts is recorded as `launch`
    in `.redstonepanel-server.json` and checked against a strict pattern before it goes into
    `ExecStart`, because that file is writable by `minecraft` and the unit belongs to root. Forge
    covers 1.12.2 and newer, Quilt 1.14.4 and newer, NeoForge 1.20.2 and newer. Forge before 1.17
    doesn't start on a newer Java than it was made for, so those servers get Java 8 (below 1.13)
    or at most Java 11. Ubuntu's Java 8 package has no `release` file and was never found by the
    panel before; it is now. Backups leave the loader's libraries out, and a restore runs the
    installer again at the recorded build. NeoForge servers take Forge mods only up to Minecraft
    1.20.4. A modpack server is given 4 GB of heap when the machine has room, gets no server
    software update alert (the pack decides), and a pack update removes only the mods the old
    pack version installed. An uploaded server pack's scripts, installers, server jars and
    libraries are never copied or run. Modpack installs and searches work on nodes
    (`CLUSTER_API` 7; older nodes show the new types greyed out). New routes:
    `GET /api/modpacks/search`, `GET /api/modpacks/versions`, `POST /api/servers/modpack`,
    `GET /api/servers/{name}/modpack`, `POST …/modpack/check`, `POST …/modpack/update`.
    Tested: `tests/test_loaders.py` and `tests/test_modpacks.py` (45 tests: version lists and
    build choice for each type, the installer run and what it records, the unit, old Forge's
    Java, mods accepted and refused per type, update alerts, reading and refusing packs, hashes
    and hosts, path safety, create and update). `packaging/test/test-loaders-modpacks.sh` with
    real downloads in a systemd container, 92/92: Purpur 1.21.4, Quilt 1.21.4, NeoForge 1.21.1
    (a pinned build, then updated to the newest), Forge 1.20.1 on Java 17 and Forge 1.12.2 on
    Java 8 each reaching "Done"; a NeoForge mod accepted and a Fabric one refused; the Modrinth
    pack Adrenaserver installed at an older version, then updated across Minecraft versions with
    a backup first, the world, settings and the owner's own mod kept; an uploaded `.mrpack` and
    an uploaded Forge server pack started; a wrong hash, a download from another host, a
    CurseForge client zip and a non-admin all refused with nothing left behind. The new dialogs
    were checked at 390 x 844. Rebased on 1.18 and 1.19 on 22 Nov 2026: 1.19's type changes take the new types (Purpur
    counts as Paper for the world layout; Paper ↔ Purpur and Fabric ↔ Quilt leave plugins and
    mods in place; other mod loaders set each other's `mods` aside), Quilt, Forge and NeoForge
    keep no `server.jar.previous` and are put back by running their installer again for the
    recorded build, a modpack server keeps its type, and the modpack routes have their rules in
    `core/grants.py` (admins; the Modpack card is visible with view access). The end-to-end
    script gained a NeoForge update roll back and Paper → Purpur → undo, Fabric → Quilt → undo,
    Quilt → Fabric → undo, and passes 119/119 on the rebased build. Not tested: ARM64 (the installers are plain Java).

### 1.21 to 1.24: RedstonePanel on Windows

Decided 22 Nov 2026: a native Windows version that keeps every feature, built after 1.20 so
the releases before it aren't refactored underneath. One codebase and the same web UI; no
Docker and no WSL. The four releases below ship in order, and each has a gate the next one
waits for. From 1.21 on, every new feature is built against the platform layer and lands on
both systems in the same release.

**Why:** many people's spare machine is a Windows PC, and "install Ubuntu first" is where they
stop. The panel's promise carries over: each game server is an ordinary Windows service that
`services.msc`, `sc query` and Task Scheduler show, the way `systemctl` does on Linux.

**What maps to what.** Every Linux-specific part has an equivalent that ships with Windows:

| Linux today | Windows |
| --- | --- |
| systemd unit `minecraft-<name>.service`, `Restart=on-failure` | Windows service `minecraft-<name>` hosted by the panel's runner, restarted by service recovery actions |
| `screen` for the Bedrock console | The runner's console pipe (administrators and the system only) and a rotated log file |
| systemd timers (backups, restarts, update check, firewall sync) | Task Scheduler tasks run as SYSTEM, so they work while the panel is stopped |
| `ExecStopPost` crash hook, journal | The runner writes to the Windows Event Log; a task triggered by that entry sends the webhook |
| `ufw` | Windows Defender Firewall rules in a `RedstonePanel` group |
| cgroup `MemoryMax` and `CPUQuota`, cgroup numbers | Job Object limits and accounting |
| User `minecraft` | A virtual service account per server, with rights to its own folder only |
| PAM and the `sudo` group | Windows sign-in check and the Administrators group; panel accounts are the default |
| `/opt/minecraft-<name>`, `/var/lib`, `/var/backups`, `/var/log` | `C:\ProgramData\RedstonePanel\servers\<name>`, `\data`, `\backups`, `\logs`; the installer offers another drive |
| `.deb`, signed apt repository, `redstonepanel upgrade` | MSI installer carrying Python and the web framework, published on GitHub Releases with SHA-256 sums, updated by a one-off scheduled task |
| `openjdk-N-jre-headless` from apt | Eclipse Temurin JREs from the Adoptium API, hash-checked, one folder per version |
| Bedrock's Linux build | Mojang's Windows build from the same download-links API |
| `ssh` and `rsync --partial` for off-site backups | `ssh` and `sftp` from the OpenSSH client that ships with Windows |
| `openssl` command, certbot | The `cryptography` library; a Windows ACME client for Let's Encrypt |

**The runner.** Windows can't run `java.exe` as a service, hold its console and cap its memory
on its own. Each server's service is a short Python program (standard library and `ctypes`)
that talks to the service manager, starts the game inside a Job Object, holds its console for
commands and a clean `stop`, and logs starts, stops and crashes. Bundling WinSW was considered
and stays as the fallback for the service part only.

**What won't match exactly** (each gets a line in the docs):

- A memory limit refuses memory, so Java reports out of memory and exits, where Linux kills
  the process. Crash explanations gain a "reached its memory limit" result.
- Let's Encrypt needs a different client; self-signed, cluster CA and your own certificate
  come first.
- Windows accounts that sign in with a PIN, Hello or a passwordless Microsoft account have no
  password to check, so they can't be used to sign in to the panel.
- An unsigned installer shows a SmartScreen warning. The preview ships unsigned with SHA-256
  sums while the project applies to SignPath Foundation for free open-source signing.
- apt no longer updates Java, so the update check also looks for newer Temurin builds.
- Windows locks a running server's jars, so replacing a loaded jar needs a stop first.

**Systems:** Windows 11 and Windows Server 2022 or 2025, 64-bit Intel or AMD. Windows 10
installs with an end-of-support note and isn't tested. Windows on ARM is left for later.

26. **1.21: groundwork, no visible change** *(released 23 Nov 2026)*. Move every Linux-specific call behind a new
    `core/platform/` package with a Linux side only (about 105 `systemctl` calls in 13 files,
    48 `ufw` calls in 5, about 59 `screen` references in 11 and 48 apt or dpkg calls in 7, at
    1.17.2). Paths come from one module; `curl`, `wget`, `jq`, `unzip` and `tar` give way to
    Python where they're still used; unit tests gain a fake platform so they run on any
    system. **Gate:** every existing unit test and install script passes unchanged on all
    supported Linux systems. **Size:** large; it touches most of `core/`.

    **As built (23 Nov 2026, MR !108):** as planned for programs and paths, with a line drawn
    under them. `core/platform/` has six areas (`services`, `firewall`, `console`, `packages`,
    `system`, `certs`) and `paths.py`; about 180 program calls left 29 files, including the
    loader installer and modpack calls 1.20 added, which the new guard test found on the
    rebase. Every program runs with the same arguments as before (the old tests check the
    command lines), `grep`, `find` and a `systemctl | cut` fallback became Python, and `curl`,
    `wget`, `jq`, `unzip` and `tar` were already gone. `core/platform/fake/` is a second side
    that runs nothing and records every call. `tests/test_platform.py` reads the source and
    fails when a file outside the layer starts a system program or spells out a system path,
    and when the two sides' functions differ. Two files still start programs on purpose:
    `core/manager.py` (`run_and_log`, and Bedrock's own program for an XUID lookup) and
    `core/backup_targets.py` (`ssh`, `ssh-keygen`, `rsync`). **Not moved, and now part of
    1.22:** the text of systemd unit files (game servers, timers, Phantom, SFTP, the limits
    drop-in), the `/proc` and cgroup readers, `pwd`, `fcntl` and PAM, and messages that quote a
    Linux command to type; each needs its Windows shape before it gets a good function name.
    The old unit tests still replace `subprocess.run`, so they need Linux; only new tests use
    the fake. Design notes: [platform.md](platform.md). Tested: the 784 unit tests from before
    pass unchanged, plus 20 new; no test script was changed; `test-install.sh` 131/131 on
    Ubuntu 24.04 in Docker; GitLab CI on Ubuntu 24.04, 26.04, 26.10 and Debian 13; and the
    GitHub matrix on the branch (install tests on all four systems and ARM64, the cluster and
    feature scripts). Not tested: nothing runs on Windows yet.

27. **1.22: Windows preview** *(released 24 Nov 2026)*. One machine, Java servers. The MSI installer with bundled
    Python, the panel service, the runner, Java from Adoptium, Defender Firewall, Task
    Scheduler schedules, backups and restore, console, file manager (refusing symlinks,
    junctions and Windows trap names such as `CON` and `name:stream`), catalog, webhooks,
    panel accounts with two-factor, self-signed HTTPS, the host dashboard and the first-run
    guide. Labelled a preview in the panel and the release notes. **Gate:** a Windows install
    test passes on GitHub's `windows-2022` and `windows-2025` runners. **Size:** large.

    **As built (released 24 Nov 2026).** As planned, with these differences. The runner is the
    panel's own Python program (`core/platform/windows/runner.py`, standard library and
    `ctypes`), not WinSW. Windows keeps the same systemd-format unit files, which the runner
    reads, so feature code is shared; timers become Task Scheduler tasks. Each server runs as
    its own virtual account (`NT SERVICE\minecraft-<name>`) with rights to its own folder only.
    Event-log triggers in Task Scheduler didn't fire reliably, so the crash task reads the
    runner's own event files. Python 3.13 makes folders with inheritance turned off, so the panel
    turns it on below each server folder; a jar moved in from elsewhere keeps its old rights, so
    a found server's files are granted by name. Releases made while it was built came along:
    the servers folder on any drive (1.21.1, with a drive list on Windows), Found servers (1.21.3,
    with the Windows process tree and services), quick commands, join pages and player packs,
    the Visual Editor. Not in the preview: the terminal (1.21.10), which needs ConPTY and Windows
    account sign-in; it is left for a later Windows release. Found while testing: Linux-only calls outside
    `core/platform` (`os.major`) broke the Performance card on Windows; fixed, and the Windows
    install test now opens it. Tested: `.github/workflows/windows.yml` on `windows-2022` and
    `windows-2025` (staged install and MSI, upgrade over itself, removal), and Quentin's own
    Windows PC. The release attaches the MSI and its SHA-256; the MSI isn't signed yet
    (SignPath application pending).

28. **1.23: the whole single machine** *(released 25 Nov 2026)*. Bedrock and its auto-update, Phantom, hard limits and
    performance history, crash explanations with Windows causes, off-site backups over `sftp`
    and S3, self-update, Windows account sign-in, the port forwarding guide and diagnostics
    (including port ranges reserved by Hyper-V or WSL), and Needs attention notes when the PC
    is set to sleep or a Windows Update restart is pending. **Gate:** every 1.17.2 feature
    checked on a real Windows machine. **Size:** large.

    **As built (released 25 Nov 2026, MR !150).** As planned, plus Quilt, Forge, NeoForge and
    modpacks (Quentin's choice), and with these differences. **No terminal on Windows, ever**
    (Quentin, 24 Nov): the owner usually sits at that PC and can open a command prompt, and it
    keeps a way to run any command as any account out of the panel. **SFTP moves to 1.24.**
    Limits are Job Objects (`core/platform/windows/jobs.py`): Windows refuses committed memory
    past the limit, so Java stops with out of memory; the runner records it as `oom-kill` so the
    crash card says it hit its limit. Loader installers run as the new server's virtual account
    by pointing its service at `runner.py service UNIT --task` for one run
    (`services.run_as_server`), since Windows starts a virtual account only through its
    service. SSH storage uses OpenSSH's `sftp` (resuming with `reput`) instead of `rsync`.
    Self-update downloads the release's MSI from GitHub, checks it against the `.sha256` file and
    GitHub's digest, and a detached PowerShell runs `msiexec /qn`, restarts the panel and the
    servers that ran, and writes the exit code the new panel reads back
    (`core/platform/windows/panelpkg.py`); game servers stop for about a minute, unlike Linux.
    1.22 panels can't update themselves, so the first update is by hand. Windows sign-in uses
    `LogonUser` (network logon); Administrators (by SID) or a local group **RedstonePanel** may
    sign in, and every spelling of an account (`.\name`, `PC\name`, a Microsoft account's
    e-mail) becomes one panel identity. Needs attention reads `netsh` excluded port ranges,
    `powercfg` and the Windows Update restart keys. Found on a real PC (Quentin's): the router
    address was always empty on Windows (now `system.default_gateway`, from
    `GetIpForwardTable`), and with HTTPS on only the HTTP port had a firewall rule (the
    installer and Panel Settings now keep the panel's rule in step). Also in this release, on
    both systems: a new Bedrock server's automatic port skips UDP ports another program holds,
    and Geyser's port is read on NeoForge and BungeeCord. Tested: `windows.yml` on
    `windows-2022` and `windows-2025` (staged install and MSI, the full install test including
    limits, S3 copies, a Bedrock server with auto-update and Phantom, a Forge server, the servers
    folder, Found servers and Windows accounts, upgrade over itself, removal); Quentin's PC as
    administrator with HTTPS on and servers on another drive, 96 of 104 checks (the 8 failures
    were the test's own assumptions, fixed; the run stopped at the Bedrock step, so Forge, the
    servers folder and Found servers were covered there by CI only); 1,065 unit tests; the
    Linux release workflow on every supported system and ARM64.

29. **1.24: mixed Linux and Windows clusters** *(released Nov 2026)*. Windows nodes and masters; members report
    their system (`CLUSTER_API` goes up by one). Java servers move both ways unchanged;
    Bedrock servers move with their program downloaded again for the target system. Before a
    move or restore onto Windows the master checks for file names Windows can't hold (names
    differing only by case, `:` or trailing dots, reserved names) and refuses with the list.
    Backup copies cross systems, and paths are never sent between members. Let's Encrypt
    through a Windows client, and 1.18's SFTP and permissions confirmed on Windows. The
    preview label comes off. **Size:** medium.

    **As built (1.24):** as planned, with `CLUSTER_API` 9. Members report `platform`; the
    Cluster page and Panel Settings say *Linux* or *Windows*, and join codes come with a command
    for each system. The Windows certificate code (the `cryptography` library standing in for
    `openssl`) gained `req -verify`, `x509 -ext subjectAltName`, `verify -attime` and `enc` in
    OpenSSL's own format, so cluster CAs, node certificates and encrypted cluster backups work
    across systems. The name check is `core/winnames.py`: the source refuses before it stops
    the server (the master asks with `for_windows`), and a Windows panel checks every archive,
    pre-copy and restore too. Bedrock gets this system's program of the version it ran
    (`updates.same_version`) or the newest, and the other system's program goes. SFTP runs on
    Windows as `redstonepanel-sftp` (paramiko in the MSI). "HTTPS with my own certificate"
    restarts the panel when certbot or win-acme renews the files. Added after testing: a server
    moved away and back keeps its name, numbered (`minecraft-survival-2`); start, stop and
    restart on a node wait up to 3 minutes for its answer; and, asked by Quentin, the installer's
    Finish page opens the panel and the Start menu gets **RedstonePanel** (both open
    `RedstonePanel.url`, which the panel rewrites on every start). Not possible: a Docker Desktop
    container can't join a Windows master on the same PC (the master sees the PC's own address),
    so that direction was tested with the roles swapped and in CI. Tests: 1,149 unit tests; the
    Windows install and MSI tests on Server 2022 and 2025 (SFTP, a Windows master with an
    encrypted backup read back, archives with bad names refused); the Linux release workflow;
    and a real mixed cluster on Quentin's PC (a Linux master in Docker Desktop, the Windows panel
    as its node): Java and Bedrock moves both ways with pre-copy, the name refusal, backup copies
    both ways with a restore across, the cluster backup read by `openssl` on both systems, and
    SFTP on the node, all passing.

    **Sign-in on Windows, added to 1.24 (Quentin, 26 Nov 2026; first planned as 1.24.1):**
    Windows panels sign in with Windows accounts and panel accounts, optional two-factor, and
    **Windows Hello passkeys** (WebAuthn, `core/passkeys.py`): any account adds one under
    **🔑 Password** after typing its password, and **Sign in with Windows Hello** needs no user
    name. The passkey can be on the PC (Windows Hello), a phone (Windows shows a QR code) or a
    security key: no authenticator attachment is asked for, after Quentin tried his phone in the
    first test. Only the public key is kept (`data/passkeys.json`); ES256 and RS256; user verification
    required, so a passkey sign-in counts as both steps (and meets "require two-factor for
    admins"); one-use 2-minute challenges; the origin and host name are checked, and a counter
    that goes backwards is refused. Browsers allow passkeys at `localhost` or a host name over
    HTTPS, never a bare IP, which the panel explains where it can't offer them. `reset-2fa` and
    the admin's reset remove passkeys too. Linux panels are unchanged (Linux accounts, panel
    accounts, optional two-factor). **Remember this device** came with it too (Quentin's ask while testing, `core/devices.py`): a box on
    the sign-in page makes a 30-day session tied to a device record (`data/devices.json`), checked
    on every request, listed under **🔑 Password** with Forget and Forget All Other Devices; signing
    out, a new password, or a disabled or deleted account forgets it. Two small fixes came with it: the installer's Finish page now
    opens a **one-use link to choose the admin password** (`core/firstsignin.py`, 7 days, the
    token after `#`, the file readable only by the person who ran the installer; using it deletes
    `first-sign-in.txt`), and `redstonepanel reset-password NAME` sets a forgotten panel
    password from an administrator prompt. Google, GitHub and Apple sign-in stay out of the free
    panel (the paid Teams bundle's roadmap). Tests: unit tests with a synthetic authenticator
    (ES256 and RS256, replay, wrong origin or host, no user verification, bad signature, counter,
    disabled account, rate limit), the first sign-in link and `reset-password`; the Windows test
    walks the link on Server 2022 and 2025.

**Alongside 1.18 to 1.20:** new code that runs `systemctl`, `ufw`, `apt` or a shell tool goes
in a small helper function, with no new hard-coded `/opt` or `/var` paths, so the port doesn't
grow. A runner prototype on a Windows PC (start a Paper server as a service, send it `stop`,
cap its memory, survive a reboot) can start at any time; it's new files only.

**Testing:** unit tests on both systems (the Windows run in GitHub Actions on the mirror,
since GitLab CI has no Windows runner); a Windows install test on GitHub's Windows runners;
several panels side by side on one runner for cluster tests; mixed clusters on a Windows PC
with Linux nodes in Docker Desktop. A tag publishes the `.deb` and the MSI together, and only
when both systems' tests pass.

**Risks to settle with the prototype:** the runner itself, backing up a live world whose
files the server holds open (fallback: a Volume Shadow Copy snapshot), antivirus scanning
slowing or locking world saves, clean stops inside the time Windows allows at shutdown, and
third-party firewalls that ignore Defender's rules.

### 1.21.1: choose where servers are kept *(released 23 Nov 2026)*

**Why.** Servers have always gone in `/opt`, which is on the system disk. On a machine with a
small system disk and a big second drive, or separate partitions, that is the wrong place, and
there was no supported way to change it. Quentin asked for it on 23 Nov 2026 while trying the
Windows preview, where the same question is "which drive".

**How.** One setting, **Panel Settings → Servers folder** (`servers_folder` in the settings
file, empty for the usual place), with its own API (`GET`/`PUT /api/settings/servers-folder`,
admins only, never reachable by a cluster master). It decides where *new* servers are made.
Servers already made stay put: each unit file has always carried its own folder, so nothing
about a running server depends on the setting. Every folder that was ever chosen is remembered
(`servers_folders_used`), and everything that used to look in `/opt` now looks in all of them:
free names, used ports, removed servers, what may be deleted. What is a fit folder is the
platform layer's business (`system.check_servers_folder`, `system.prepare_servers_folder`).

**Size.** Small: one setting, about thirty places that named the folder.

**As built.** As planned. Refused, with the reason: system folders, the top folder of a disk
(`/mnt`, `/home`), names with spaces or other odd characters, read-only and `noexec` disks, a
folder the `minecraft` account can't reach, and paths containing "java" or "bedrock" (the panel
tells the two editions apart by those words in a unit's start command). An unpacked backup
becomes a server by a rename on the disk it was unpacked on. Not in this release: moving an
existing server to the new folder, and choosing where backups go. Tested: 15 unit tests
(`tests/test_servers_folder.py`); `test-install.sh` on Ubuntu 24.04 (158 checks, 27 of them
new: refusals, a folder on `/srv`, import there under a name `/opt` doesn't use, ownership,
unit file, file manager, backup, uninstall keeping the world, Removed servers, going back to
`/opt`, deleting for good).

### 1.21.2: a simple light/dark switch *(released 23 Nov 2026)*

**Why.** Light/dark mode and the accent color sat behind a ⚙️ button in the sidebar that opened
a dialog titled "Panel Settings". It looked like a second Settings button, next to the real
**🛡️ Settings** at the bottom of the sidebar, and changing the mode took four clicks. Quentin
asked on 23 Nov 2026 for a simple switch in the top right corner.

**How.** A sun/moon button fixed in the top right corner of the page (in the top bar on a
phone) toggles the mode with one click; a colored dot beside it opens four swatches for the
accent color. The ⚙️ button and its dialog are removed. The sign-in page gets the switch too.
Still browser-only preferences (`rp_themeMode`, `rp_themeColor` in localStorage), so saved
choices carry over. No API or package change.

**As built.** As planned. Page headers keep clear of the corner with extra right padding from
`md` up. Tested: Chromium at 1280 x 800 and 390 x 844 (toggle and accent saved, swatches close
on a pick, Esc and a click elsewhere, no sideways scroll, 44 px buttons on the phone); 819 unit
tests. Every manual screenshot was retaken, since they all show the sidebar or a page header.

### 1.21.3: servers you set up yourself *(released 23 Nov 2026)*

**Why.** People who install RedstonePanel often already run a Minecraft server on the machine,
from their own service or a `screen` session. The panel ignored it, apart from avoiding its
port and name, so that server could only be brought in by importing a copy. Quentin asked on
23 Nov 2026 for the panel to find such servers, treat them as custom installations and allow
managing them.

**How.** Look at the running Java and Bedrock programs, keep the ones whose working folder has
a `server.properties` and isn't a panel server, and work out what started each (a systemd
service, or a terminal). List them read-only under **Found on this computer** in New server.
**Manage with RedstonePanel** stops and disables the old service, never deletes it, and writes
the panel's own unit pointing at the same folder; **Undo** reverses it from a record kept in
the panel's data folder. Never automatic. Admins only, and not through a node token.

**As built.** As planned, in `core/found.py` with the machine-specific parts behind
`core.platform` (`system.game_programs`, `services.other_control`). The first run on a real
system found three bugs, fixed before release: a foreign unit file in `/etc/systemd/system`
was taken for one of the panel's, the panel's default starting memory could be larger than the
server's own maximum, and a server that failed to start was reported as handed over. It now
keeps the server's own memory settings, waits to see the server running, and puts everything
back with the server's last output if it isn't. A server whose version the panel can't tell
runs with the Java it already used. A server started from a terminal has to be stopped by
hand and stays listed for an hour. Also in this release: a new server no longer shows the Last
crash of a removed server with the same name. Tested: `packaging/test/test-found.sh`, 43
checks on Ubuntu 24.04 in a systemd container (in the GitHub `cluster` job), and 838 unit
tests. The Windows side ships with the 1.22 preview. The manual's picture uses sample data.

### 1.21.4: quick commands in Live Chat *(released 23 Nov 2026)*

**Why.** Live Chat ran any command, but only if you knew how to write it. Quentin asked on
23 Nov 2026 for quick commands: a command builder that asks for the player, place and other
values a command needs, quick buttons for the common ones, and suggestions as in the game,
with the players who match what is typed. He liked autocomplete with a list to pick a command
from. It serves the short visit: "make Steve creative", "set it to day", "who is on".

**How.** Three ways to the same command line, all in the Live Chat tab and all under the
existing **Console & chat** permission. (1) Suggestions while typing: commands after `/`, then
a usage line with the current part highlighted and the players, selectors or fixed choices
that fit; Tab or a click fills one in. (2) A **Commands…** list that opens a form asking only
for what the picked command needs, with the exact command shown before **Run**. (3) A row of
one-click buttons for commands that take nothing. The commands are a curated list per edition
in `static/commands.json`; the logic is plain functions in `static/js/chat-commands.js`. The
only new route, `GET /api/servers/{name}/chat/assist`, says who is online and who was seen
before and, for a running Java server that answers `help` over RCON with a usage line per
command (Vanilla, Fabric, Quilt, Forge, NeoForge), which commands and game rules it really
has. It sends `list`, `help` and `help gamerule` and nothing else.

**As built.** As planned, in `core/chatassist.py` (no machine-specific code; it uses
`moderation`, `playerlog` and `backups`, which go through `core.platform`). No change to the
cluster contract: the route is under the server's own routes, and a node on an older version
simply gives no player names. Commands that are hard to take back (`stop`, `kill`, `clear`)
ask first and are never one-click. Bedrock gets no **List players** or **Save world** button
because it sends no reply to the panel. Paper and Purpur answer `help` with paged text, so
plugin commands are not suggested; game rules then follow the Minecraft version. Tested:
every Java command in the list, with and without its optional values, each item, effect and
game rule, against real vanilla 1.21.10 and 1.21.11 servers over RCON (131 command lines each,
none refused as wrong), and the same for Bedrock against a real Bedrock Dedicated Server
1.26.66.1 through its console (113 lines, none refused); `tests/test_chatassist.py` and
`tests/js/chat-commands.test.js` (13 Node tests, run by the unit tests when Node is
installed); `packaging/test/test-chat-commands.sh`, 25 checks in a systemd container with
stand-in servers that answer RCON as a real one does (in the GitHub `cluster` job); and 29
browser checks at 1280 and 390 pixels wide with sample data. Not tested with a real player
online: no game client was available, so player names came from the stand-in. The manual's
two Quick commands pictures use sample data; the Live Chat pictures were retaken.

### 1.21.5: join pages for players *(released 23 Nov 2026)*

**Why.** Getting a friend onto a server means sending the address, the version and, for a
modded server, which mods to install, and sending it again when any of it changes. Quentin
asked on 23 Nov 2026 for a web page hosted by the panel for joining its servers, with links
to the modpack that follow what the server runs. It also delivers the "read-only status page
for players" idea: players stop asking whether the server is up.

**How.** A public page per server, off by default, that shows the name, whether it's online,
the player count, the address to type, the Minecraft version and loader, and how to join. A
server made from a Modrinth modpack links to the exact pack version it runs; other mod
servers show a link the admin pastes. The pages get their own port (8444) so the panel never
has to face the internet, and that port answers nothing else. Player packs the panel builds
itself from a hand-assembled mods folder (`.mrpack`, packwiz) came in 1.21.6.

**As built.** `core/joinpage.py` holds each page's settings (`data/join-pages.json`), what
this machine knows about a server, and `public_view()`, the fixed list of fields that may
leave it. `core/joinsite.py` is the public side: a second, tiny web server on a thread of the
panel (so there is no new service to install per operating system; the port is opened
through `core.platform`). It answers only GET and HEAD under `/join`, sets no cookies, reads
no request bodies, sends a strict Content-Security-Policy and builds every page on the server
with every value escaped; its stylesheet and script are its own, with nothing loaded from the
panel. It uses the panel's certificate when the panel serves HTTPS. Who is online comes from
the game server's own status ping on this machine, reused for 30 seconds, and requests are
limited per address. The address is only ever what an admin typed (per page, or the public
address on the Port forwarding page). Pages can be unlisted (a random link), and a list at
`/join` is a separate switch. Changed from the plan: no change to the cluster contract. The
master reads a node's server through `GET /api/servers/{name}/join-info`, which is under the
server's own routes; a node older than 1.21.5 gives the type, version and whether it runs,
without player counts. A node's own join pages can't be set from the master. Everything on
the admin side is admin-only. Tested: `tests/test_joinpage.py` (24 tests: the fields that
leave, escaping, links that aren't web links, the listener starting, moving and stopping on
real ports) and `packaging/test/test-join-page.sh`, 87 checks in systemd containers with
stand-in servers that answer the status ping as a real one does (in the GitHub `cluster`
job): every route the panel has, 209 of them with its files, is tried on the public port and
gets Not found; a plugin, a modpack and a Bedrock server's page; unlisted pages; a stopped
server; a panel restart; and a master serving a node's server over HTTPS, staying up when the
node is unreachable. Not tested: a real player following a page from outside the home, the
Modrinth App button on a real desktop, and the Add server button on a real phone. The
manual's pictures are of the test container's stand-in servers.


### 1.21.6: player packs *(released 24 Nov 2026)*

**Why.** The second half of Quentin's request of 23 Nov 2026: the join page should link a
modpack that follows the mods the server uses. A server made from a Modrinth modpack already
links to that pack (1.21.5); a server whose mods were picked by hand had nothing to link.

**How.** Hash every jar in the server's mods folder, ask Modrinth which file each is, and sort
by the project's client side: required goes in, optional goes in marked optional, unsupported
(server-only) stays out, and a file Modrinth doesn't know stays out and is named on the page.
Build a `.mrpack` that points at Modrinth's own files by checksum, serve it from the join page,
and rebuild it whenever the folder changes. Offer the same list as a packwiz folder.

**As built.** `core/playerpack.py`. The admin's choices are in `data/player-packs.json`: mode
(automatic, on, off), a name, a choice per file, and client-only extras by Modrinth project.
`manifest()` is the whole pack as plain JSON, cached on the folder's names, sizes and times;
its eight-character version is a hash of what players get. Added to the plan: what a required
mod depends on (from the jars' own metadata) is required too, because Modrinth calls Fabric
API optional on the client; and **Include** on a file Modrinth doesn't know copies the jar
into the pack's `overrides` (64 MB together). Automatic means on unless the server came from
a Modrinth modpack. If Modrinth can't be reached the last manifest stands. The public side is
`/join/<link>/pack.mrpack` and `/join/<link>/packwiz/...` on the join port, under the same
rate limit. A cluster master builds a node server's pack itself from the public part of the
node's manifest, which rides in `join-info` and is checked field by field (file names,
checksums, Modrinth-only download addresses); a jar the admin chose to hand out is fetched
from the node through `GET /api/servers/{name}/player-pack/file` and checked against its
checksum. No change to the cluster contract. The Mods tab has a third view, **Player pack**
(Mods & plugins permission). `RP_MODRINTH_API` points the panel at a stand-in for tests.
Tested: `tests/test_playerpack.py` (17 tests), `packaging/test/test-player-pack.sh` (55
checks in systemd containers, in the GitHub `cluster` matrix), and the sorting against
Modrinth's real answers for six mods. Not tested: importing the pack into Modrinth App or
Prism Launcher on a real desktop, and packwiz-installer.

### 1.21.7: a Visual Editor for settings files on the Files tab *(released 24 Nov 2026)*

**Why.** Configuration has a Visual Editor for `server.properties`, but every other settings
file (a plugin's `.properties` or `.cfg`, `eula.txt`, a second properties file) opened on the
Files tab as plain text. Quentin asked on 23 Nov 2026 for a visual editor for any file that
resembles a property file, like the one used for server properties, with a way to switch
between it and the current editor.

**How.** Nothing new on the server: the Files tab's editor already reads and saves the text
under the **Files** permission, and the form is another view of that text. When every line of
a file is blank, a comment, a `[section]` heading or `name=value`, a **Visual Editor** /
**Raw Text** switch appears above it. The form uses the same cards as Configuration (now one
shared function): True/False lists, the choices for `difficulty` and `gamemode`, number boxes,
text boxes and a filter. A change in the form rewrites that one value in the text, so comments,
blank lines, order, spacing and Windows line endings are kept and the two views cannot differ.

**As built.** `static/js/propfile.js` (plain functions) and the editor in `app.js`; no route,
no Python and no change to the cluster contract, so it works on nodes and on Windows as it is.
`.properties` files are read and written with Java's escapes, as `core/properties.py` does;
other files are plain `name=value`. A file with one line that does not fit (a value continued
with a backslash, a name with spaces) is not offered the form, and one that stops fitting while
you type says which line. `.yml`, `.json`, `.toml` and scripts always open as text. The form
does not add or remove settings; Raw Text does. Tested: `tests/js/propfile.test.js` (9 Node
tests) and `tests/test_propfile.py`, which also checks that values written by the form are read
back the same by `core/properties.py`; 24 browser checks at 1440, 1280 and 390 pixels wide in
both themes with sample data (form to text, text to form, save, filter, sections, a file that
stops fitting, Configuration's own editor); and the .deb installed in a systemd container with
a stand-in Java server, edited in a browser: `server.properties` saved with Java's escapes and
read back by Configuration, a `.cfg` with sections, `eula.txt`, each save logged as `[FILES]`.
That run found that a text box turns Windows line endings (CRLF) into LF, which the old text
editor did too; the editor now remembers a file's line endings and saves them back. The
manual's picture uses sample data.

### 1.21.8: security fixes from code scanning *(released 24 Nov 2026)*

**Why.** GitHub code scanning (CodeQL), set up on 24 Nov 2026, and the review of its 212 alerts
that Quentin asked for found real problems along with the false alarms. Quentin chose to ship
the fixes on their own as 1.21.8 ("the best, not the quickest"), with join pages through a
proxy moving to 1.21.9.

**How.**
- **Player names reach the console checked** (!129). Configuration → Players took any text as a
  Bedrock player's name and, when the Xbox lookups failed, typed it into the server's console
  with a line break in it (so it could run any command), with the server started as root.
  Names and IDs are now checked like the whitelist's, and that lookup runs the server as
  `minecraft`. !133 fixes a name clash in that change that cost Java players their UUID.
- **Server names and world names** (!130). Every route with a server name in it answers 404
  before anything else unless the name is a `minecraft*` unit name, a backup's world name must
  be a plain path inside the server folder, and the website's demo console escapes its text.
- **The panel works in server folders as the game account.** The panel runs as root, the game
  account owns its servers' folders, and the server or a plugin can put a link there
  (`server.properties` → `/etc/shadow`, `level-name=../../etc`). Plain `open()`, `rename()` and
  `shutil` calls as root followed such links, so settings, operators, the whitelist, a server or
  world download, a world rename, the Live Chat log and installs could read or change files
  anywhere. `core/files.py` (Files tab, SFTP) already opened each path step with `O_NOFOLLOW`;
  everything else now runs inside `system.game_files()`, which switches only the calling
  thread's file-access user and group to `minecraft` (Linux `setfsuid`/`setfsgid`), so a link
  reaches only what the game account could reach anyway and new files belong to it. The
  panel's own log and data are written with `system.panel_files()` from inside such a block.
  Downloads leave links out; a world outside the folder is refused; `chown -R -h` and
  `chmod +x` no longer follow a link; staging folders for installs and updates are made by
  the game account. On the first start of 1.21.8, files the panel wrote in server folders as
  root before are handed to `minecraft`, or it couldn't change them any more. A file the game
  account can't open is answered with 403 and logged as `[SECURITY]`.

**As built.** `core/platform/linux/system.py` (`game_files`, `panel_files`; the fake platform
has both, doing nothing), used in `manager`, `javaservers`, `updates`, `backups`, `convert`,
`modpacks`, `whitelist`, `playerlog`, `transfer` and `archive.zip_tree`. New code that touches
a server folder outside `core/files.py` must do it inside `system.game_files()`, must not start
threads there (they would inherit the switch), and needs the folder to belong to `minecraft`
first. Tested: `tests/test_game_files.py` (root only: links to root files are refused, new
files belong to `minecraft`, other threads keep root), `tests/test_player_roles.py`,
`packaging/test/test-game-files.sh` (27 checks; 16 of them fail on 1.21.7: it plants links
as `minecraft` and checks that settings, operators, whitelist, downloads, world rename and
Live Chat never read or change a root-only file), the install test and `test-bedrock-update.sh`.

### 1.21.9: join pages through a proxy (HAProxy or Cloudflare) *(released 24 Nov 2026)*

**Why.** Join pages (1.21.5) have a port of their own, 8444, to forward on the router. Quentin
asked on 24 Nov 2026 to also let HAProxy (his runs on pfSense) route to them, and then
Cloudflare. A proxy already reaches the pages, since they use relative links, but three things
went wrong behind one: every player looked like the proxy and shared one rate limit, the panel
showed `address:8444` links, and the port couldn't be closed to everyone but the proxy.
He chose 1.21.8, after the visual editor and before the Windows preview; it moved to 1.21.9 when
1.21.8 became a security-only release (24 Nov 2026).

**As built.** A **Through a proxy (HAProxy or Cloudflare)** card in Join pages: the proxy's
address (requests from it may name the player in `X-Forwarded-For`, read from the right and
skipping proxies; anyone else's header is ignored), the address players open (used for the
panel's links), **Cloudflare's proxy (orange cloud)** (requests from Cloudflare's published
networks may name the player in `CF-Connecting-IP`; `core/cloudflare.py` ships the list and
refreshes it from cloudflare.com daily, checking it before use) and **Only through the proxy**.
It shows HAProxy and Cloudflare Tunnel lines to copy, filled in. Nothing changes on the public
pages and the cluster contract is unchanged. Tested: unit tests for the address rules, the
settings and the Cloudflare list; `test-join-page.sh` runs a real HAProxy on exactly the lines
the panel offers (pages and health check through it, a separate limit per player, a forged
header ignored, the port closed to others). Not tested: a real Cloudflare Tunnel or proxied
domain.

**Also: upgrades leave game servers running.** Upgrading the 1.21.6 test build on Quentin's
Ubuntu 25.04 panel restarted one of his game servers: Ubuntu's `needrestart` restarts services
that still use an old copy of a library after any apt install. The package now installs
`/etc/needrestart/conf.d/redstonepanel.conf`, which tells needrestart to leave `minecraft*` and
`phantom-minecraft*` services alone; they pick up new libraries at their next restart.
`test-needrestart.sh` runs needrestart in automatic mode against a stand-in game server, a
stand-in Phantom proxy and an ordinary service that all use a deleted library: only the
ordinary one is restarted, and without the rule the game server would have been.

### 1.21.10: a terminal in the panel *(released 24 Nov 2026)*

**Why.** Quentin asked on 24 Nov 2026 for a terminal inside the panel, so an admin can fix
something on the machine without a separate SSH program, from any browser or phone. It has to
work without giving anyone the panel's own root. Placed after 1.21.9 (join pages through a
proxy) and before 1.22 (Windows preview), at Quentin's choice: it is Linux-only, so it doesn't
wait for Windows.

**How.**
- **Who.** A **⌨️ Terminal** button on the Dashboard (and on each member of the Cluster page)
  for panel **admins**, only on a Linux machine and only when **Panel Settings → Terminal** is
  on (off by default). `user` accounts and trusted-LAN visitors never get one, and the API
  refuses them (`core/grants.py`: admin rules).
- **As which account.** The shell runs as a Linux account, never as the panel. An admin who
  signed in **with their Linux account** gets a shell as that account, with no prompt while the
  sign-in is recent (**Skip the password for**, 15 minutes by default) and that account's
  password after that. A **panel-only admin** gets a `login:` prompt and types a Linux account
  and its password. Accounts are never linked by matching names: any admin can create a panel
  account, so a name match would let them become any Linux user. `root` only when **Allow
  logging in as root** is on; `nologin` accounts (such as `minecraft`) never.
- **Checks.** The password is checked through PAM (as the panel's sign-in does) and never
  reaches the shell or a log. With panel two-factor on, the code is asked after the password.
  Wrong passwords count per account and per address in the sign-in failure store: 5 in 10
  minutes blocks for 10 minutes, with 2 seconds after each.
- **The shell.** `login -f -h <address> <account>` on a new pseudo-terminal (the
  `core/platform` area `terminal`), so the account gets its own groups, home, limits, PAM
  session (in the system log) and logind session, like a console login. The panel checks that the foreground process
  runs as that account and closes it otherwise.
- **The browser.** xterm.js 5.5 (MIT, vendored in `static/vendor/xterm`, loaded only when a
  terminal opens) over a websocket. `POST /api/terminal/ticket` gives a one-use ticket for 30
  seconds (cross-site checks apply); the websocket checks the ticket, the session cookie and its
  Origin. HTTPS only, except from the machine itself. A phone gets a key row (Esc, Tab, Ctrl,
  arrows).
- **Limits.** Closes after N minutes with nothing typed (15 by default, warning a minute
  before), after 12 hours, when the admin signs out (sign-out now also stops that cookie
  opening terminals) or stops being an admin, and when the terminal is turned off. 3 per
  admin, 10 per machine. **Open now** in Panel Settings lists them with **End**.
- **Logging.** `[TERMINAL]` lines for every open, close (with why) and failed login; what is
  typed is never recorded.
- **Never on the join port.** The join pages' server has no `/api` and accepts no websocket.
- **Clusters.** A node allows a terminal from the master only when its own admin turns on
  **Allow a terminal from the cluster master** (the master can't change a node's settings). The
  master copies bytes between the browser and the node's `/api/terminal/node-ws` (its token);
  the node shows its own prompt and checks its own passwords. `CLUSTER_API` 8.
- **Command line.** `redstonepanel terminal on|off`.

**Size.** About 1.18's: one feature, one new dependency (`python3-websockets`, in Ubuntu's and
Debian's archives; uvicorn needs it for websockets), one vendored library.

**As built.** `core/terminal.py` (tickets, sessions, the login prompt, the relay),
`core/platform/linux/terminal.py` (PAM check, `login -f` on a pseudo-terminal, foreground uid
check; a fallback without `login` sets groups and ids itself) and a fake side for tests,
`static/js/terminal.js`. Session tokens gained a random part so two sign-ins in the same second
differ, and sign-out marks that cookie signed out. Ubuntu 24.04's `login` writes no wtmp entry,
so the logins are checked in the journal (`session opened for user`). Tested by
`tests/test_terminal.py` (33 tests) and `packaging/test/test-terminal.sh` (46 checks in two
systemd containers: the button, the prompt, a linked sign-in, wrong passwords and the block,
root refused, `sudo`, idle close, sign-out, limits, the node opt-in through the master, and no
websocket on the join port).

### 1.23.1: a port check *(released Nov 2026)*

Asked for by Quentin on 25 Nov 2026 ("a port audit to identify and fix port conflicts outside of
the expected use cases"), after 1.23 so Bedrock and Phantom on Windows are covered from the start.

**Why:** the panel picks free ports when it makes a server and moves known mods off shared
ports (1.21.9), but a home server is shared with other things: an old server started by hand, a
Docker container, another panel, a mod nobody told the panel about, a server.properties edited
by hand. Then a server crash-loops on a taken port and the admin has to find out with `ss` who
holds it.

**How:** `core/portaudit.py` puts the ports every server needs (game, IPv6, Query, RCON,
gameplay, known mods) and the panel's own (web, join pages, SFTP, Phantom) next to every
listening socket from `system.listeners()` (Linux: `/proc/net/*` and each process's open files;
Windows: `Get-NetTCPConnection`/`Get-NetUDPEndpoint` and the process and service lists) and
`docker ps`. It fixes by itself only what nobody outside the machine relies on (RCON, Query,
known mod ports, an unknown mod's port when exactly one config line sets it); a game port moves
on the admin's click; another program is named and never touched. A start from the panel is
refused while another program holds the game port. The report sits at the top of Port
forwarding (each member's comes with its rows, so no new node route), in Needs attention, behind
`redstonepanel ports`, and in the `port_conflict` webhook. **Check the router** reads the
router's forwards over UPnP. Windows reserved ranges stay 1.23's (`system.reserved_ports()`) and
are avoided by Move.

**Size:** medium. One core module, three platform functions, a card on an existing page.

**As built (1.23.1):** `core/portaudit.py` with `system.listeners()`, `docker_ps()`,
`ephemeral_ports()` and `can_bind()` on Linux, Windows and the fake platform. The bind probe
was added after the 1.23 work found that WSL mirrored networking holds ports no socket list
shows. `modports.resolve(held=)` moves known mod ports off outside holders. The check runs in
`manager.control_server` (refuses the start) and in the firewall sweep (moves, `port_conflict`
webhook, state in `DATA_DIR/port-check.json`). The report rides on the existing
`/api/port-forwarding/local` node route; new master routes `GET /api/port-check`,
`POST /api/port-check/router` (UPnP `GetGenericPortMappingEntry`) and
`POST /api/servers/{name}/ports/move`, all admin. The sidebar keeps the name "Port forwarding".
Tested by `tests/test_portaudit.py` (24 tests), `packaging/test/test-port-check.sh` (31 checks
in a systemd container, in release.yml), a Port check section in `test-windows.py` (Windows
Server 2022 and 2025) and a test build on a live panel with four servers.

### 1.23.2: removing the panel without leaving servers behind *(released Nov 2026)*

**Why.** Uninstalling the package (`apt remove`) left every game server running and enabled with
nothing to manage it, and the panel's backup, restart and update timers firing a command that no
longer existed. Quentin found one such server, left by an old Linux panel inside WSL, still
holding TCP 19132 days later and silently stopping the Windows panel's Bedrock server from
accepting players. Nothing on screen said how to remove the panel properly.

**How.** `core/uninstall.py`, **Panel Settings → Remove RedstonePanel** (linked from every
server's **Maintenance** tab) and `sudo redstonepanel uninstall` follow the same steps: back up
every server, choose for each one (**stop it, keep its files**, recommended, which is Uninstall
with Keep World; **keep it running without the panel**, Linux only; **delete it**, after a backup
from the last 24 hours and typing DELETE, backups kept unless asked), then remove the package
(**Uninstall now** runs `redstonepanel remove-package` in a transient unit). A new prerm runs
`redstonepanel uninstall-hook` on remove: it never stops a server nobody chose for, but turns off
the panel's own timers and services (schedules kept) and prints every server left running or
starting at boot with the command to stop it. The panel turns those servers' schedules back on
when it is installed again. The postinst message and the Windows installer's last page say how
to remove the panel safely. Size: S.

**As built (1.23.2):** as above. The plan of servers to keep is `DATA_DIR/uninstall.json`;
`run.py` calls `uninstall.after_reinstall()` on start. Keep running is refused on Windows (its
services run through the panel's own program, which the MSI removes). Tests: 17 unit tests
(`tests/test_uninstall.py`) and `packaging/test/test-uninstall.sh`, 30 of 30 checks in a systemd
container (in the GitHub release workflow's cluster job), also run on Superman; the overview
and the refusals were checked read-only against the real servers of the Windows panel.

### 1.24.1: Windows cluster fixes *(released Nov 2026)*

**Why.** Quentin installed 1.24.0 on a second Windows 11 PC and it couldn't be reached by its
master. A fresh Windows install has HTTPS off, so the installer's rule ("RedstonePanel panel")
opened only 8080; joining turned on cluster HTTPS on 8443 and restarted, but only saving Panel
Settings updated that rule. He also found that a server created on a node from the master
appeared only after a reload.

**As built (1.24.1):** `settings.sync_panel_firewall()` makes the panel's rule open exactly
`settings.panel_ports()` (HTTP, and HTTPS when it's on). `cluster._set_https()` calls it, which
covers create, join, leave, dissolve and promote from the page and the CLI; Panel Settings uses it;
`run.py` calls it at every start, so 1.24.0 nodes fix themselves. On Windows the script leaves
the rule alone when it already opens those ports. `loadServers()` asks
`/api/cluster/overview?fresh=1`, which skips the master's 10-second copy of each node's list, and
`cluster_client.forget_cached()` counts per node so a fetch that started before a change can't
store its older answer. A master's Dashboard and Cluster page were slow (4 nodes, 9 servers): every
`/api/host` ran the 1.23.1 port check through `sync_firewall()`, about 5 seconds on Windows. The
dashboard now calls `sync_firewall(ports=False)`, the firewall watcher keeps the port check every
2 minutes, and Needs attention reuses its socket list (`portaudit.ATTENTION_AGE`). The pages ask
for servers and hosts at the same time and draw members first. Tests: `tests/test_overview_cache.py`, the firewall cases in
`tests/test_cluster.py` and `tests/test_windows.py`.

### 1.25: an API for scripts and bots *(released 26 Nov 2026)*

30. **API tokens.** The API already exists (FastAPI, with `/docs`) and the cluster code already
    has tokens limited by a route allowlist. Reuse that: admin-created tokens with a named set
    of allowed routes and, after 1.18, the servers they may touch. Shown once, revocable, and
    logged under the token's name. Per-server permissions moved to 1.18. Planned as 2.0 until
    26 Nov 2026, when Quentin chose to keep numbering releases 1.24, 1.25 and on.

    **As built (1.25):** Panel Settings has an **API tokens** section, and `redstonepanel token
    list|create|revoke` does the same from a prompt. A token is a name, the servers it may touch
    (every server, including later ones, or chosen ones, also on cluster nodes) and the same
    permissions as a 1.18 helper account, with view always included, and an expiry (never, 30, 90
    or 365 days; 90 by default). It looks like `rpa_<8 hex id>_<43 random characters>`, is shown
    once, and is kept only as an scrypt hash in `api-tokens.json` (0600); checked hashes are
    remembered for 60 seconds so a busy script doesn't cost a hash per request. A script sends
    `Authorization: Bearer rpa_...`. Rather than a second allowlist, a token goes through the
    same per-route rules as a helper (`core/grants.py`), so it can never reach the admin areas
    (users, panel settings, node-only and cluster routes, creating or deleting servers), sign-in
    and password routes or the terminal. Wrong tokens count towards the 5-in-10-minutes sign-in
    limit per address. Every change a token makes is logged as `[API] token:NAME: METHOD path (from
    ip)`; making and revoking tokens is logged with who did it. Renaming or deleting a server
    updates or drops it from every token, as for helpers. Tests: `tests/test_apitokens.py`, and
    `test-install.sh` (a token from the CLI restarts its server, gets 403 for users, settings,
    tokens and passwords, 401 for a wrong token and at once after revoking; the file is 0600 and
    holds no token).

31. **Start at boot, per server.** Asked for by Quentin on 26 Nov 2026: some servers are only
    played now and then and shouldn't start every time the machine does. **As built (1.25):** a
    **Start at boot** switch at the top of the Maintenance tab (needs the settings permission;
    hidden for nodes older than 1.25) and `redstonepanel boot NAME on|off`. On Linux it enables or
    disables the server's systemd unit; on Windows it sets the service's start type to Automatic
    or Manual. Start, Stop, Restart, scheduled restarts and restarts after a crash work as before.
    The choice is kept in `boot.json` (only the servers turned off) and applied wherever the panel
    sets a server up again, so a restore, a reinstall of the panel, taking over a found server
    and a move to another node (the move carries it; an older member means on) keep it. Deleting a
    server for good forgets it. Tests: `tests/test_bootstart.py`, and `test-install.sh` (off from
    the page and the CLI, `systemctl is-enabled` follows, the server keeps running, logged).

33. **Open dashboard, signed in, from the master.** Asked for by Quentin on 26 Nov 2026: a node
    on a PC someone else was using had no account he knew, so he couldn't reach its Update now.
    **As built (1.25):** an admin's **Open dashboard ↗** on the master's Cluster page asks the
    node (`POST /api/cluster/sign-in`, node token, contract 10) for a ticket signed with the
    node's own secret, good for 60 seconds and once. The browser opens
    `/api/auth/master-sign-in?ticket=...` on the node, which sets an ordinary session cookie for
    `<admin>@<master>` with the admin role (source `master`) through a small page that then loads
    the dashboard. The session is checked on every request against the cluster state: it ends when
    the node leaves, gets a new master (epoch) or turns **Let the master's admins sign in here**
    off (Settings → Cluster on the node; on by default, so a node nobody can sign in to is still
    reachable). It has no account on the node: `/api/auth/*` other than `me` and `logout` is
    refused. Wrong or used tickets count towards the sign-in limit. This changes rule "a master
    never changes a node's users or settings" for admins who click through, which is why the node
    can turn it off. Tests: `tests/test_mastersignin.py`, and `test-cluster.sh` (link, admin on
    the node, its Users page, no account to change, once only, off ends the session and refuses
    new links, a promoted master ends the old master's sessions).

### 1.26: sleep mode (start when a player joins) *(released 26 Nov 2026)*

32. **Sleep mode.** Asked for by Quentin on 26 Nov 2026, after Start at boot: a server that
    nobody is playing on stops by itself, and starts again when someone tries to join. It saves
    memory and CPU on machines that hold several servers. **How:** after the server has been
    empty for a chosen time (for example 15 minutes, read from the player count the panel already
    has), the panel stops it and listens on its game port itself. For Java it answers the server
    list ping with a "Sleeping: join to wake it" message and, when someone joins, starts the
    server and tells them to join again in about a minute; for Bedrock it answers the RakNet ping
    the same way and starts the server on the first connection attempt. The listener lets go of
    the port before the server starts. Off by default, per server, on Linux and Windows, and
    cluster nodes do it on their own (the master only shows "sleeping"). Works with Start at boot
    off. Not for servers behind a proxy (Velocity or BungeeCord) or with Phantom until tested.
    **Size:** about two weeks.
    **As built (1.26):** `core/sleep.py`, a thread of the panel (no service or program of its
    own, so Linux and Windows are the same code). Every 30 s it counts the players of each awake
    server with sleep mode on: the Server List Ping for Java, the RakNet ping for RakNet Bedrock,
    the player log for NetherNet Bedrock; no answer never counts as empty. After the chosen
    minutes (15 by default, 1 to 1440) it takes the server's backup lock (no sleeping in the
    middle of a backup; also not while moving or changing type), stops it and listens on its game
    port. Java: the status answer echoes the client's protocol, shows the MOTD with "Sleeping:
    join to start it", the icon and 0 players; a login gets a Login Disconnect ("starting up,
    join again in about 30 seconds", a minute for modded) and wakes it, unless the whitelist or
    ban list would refuse that name. RakNet Bedrock: a pong (version and protocol remembered from
    the last real pong) and Open Connection Request 1 wakes it. NetherNet has no status to
    answer, so a TCP connection that sends anything wakes it. **Changes from the plan:** the
    listener lets go of the port through a hook in the platform layer (`platform.before_start()`,
    called by every system's `services.control()` for start and restart), so any start in the
    panel's process frees the port first; a start from outside is noticed within 2 s. A socket
    closed while `select()` waits on it stays open in the kernel until select returns, which the
    first real test caught (the woken server's port check found 25565 taken); the loop now waits
    on a wake-up socket too and a close waits for the round to end. **Stop means stopped**: Stop
    (panel or API) turns waking off until the next Start or **Sleep now**; a crash or a stop from
    outside is the same. **Boot:** the unit is always disabled while sleep mode is on
    (`bootstart.apply()`), the Start at boot switch keeps showing the choice, and after the
    machine starts the panel puts the server to sleep if the choice is on and leaves it stopped
    if not. A reboot is told from a panel restart by `system.boot_time()` (Linux: when process 1
    started, which is the container's start under Docker; Windows: GetTickCount64). State in
    `sleep.json` (root-only) so notify-unit can say "went to sleep" and `redstonepanel ports`
    counts the panel's listener as the server's (`portaudit.owner()`). Moves carry the minutes
    (`sleep` in the server's details; older members ignore it). Bedrock servers with Phantom are
    refused until tested. CLI `redstonepanel sleep NAME on [MINUTES]|off`.
    **Tested:** `tests/test_sleep.py` (36: the Java status, login, whitelist and ban answers over
    a socket pair, the RakNet pong and wake, real listeners on free ports, the empty clock, the
    backup lock, before_start, Stop, wake and failed wake, starts from outside, reboot and panel
    restart, Start at boot, the Port check owner, moves, the stop notification, and the join
    page Start). `packaging/test/test-sleep.sh` in Docker with a real vanilla 1.21.11 server and
    a real mineflayer client, and a real Bedrock server over RakNet and NetherNet (added to
    release.yml's cluster jobs).

34. **Start the server from its join page.** Asked for by Quentin on 26 Nov 2026, for a
    community server a friend wants to join while it's stopped. **As built (1.26):** a per-page
    switch **Let visitors start the server** (off by default). The page shows **Start the server**
    while the server is stopped or asleep, and says Starting until it answers. The button is the
    join site's only POST (`/join/<link>/start`); it needs the header `X-Join-Start: 1`, which a
    form on another site can't send, and is a 404 where the switch is off. The panel starts a
    server at most once every 2 minutes from its page and each address at most 3 times an hour;
    the page never stops a server (sleep mode does that). On a master a node's server is started
    through the node's own action route. Logged with the visitor's address. Tested in
    `tests/test_sleep.py` and `test-sleep.sh`. A Discord `/start` with an API token is planned for
    1.27.

### 1.27: Discord /start *(released 27 Nov 2026)*

35. **Start a server from Discord.** Asked for by Quentin on 26 Nov 2026, after sleep mode and
    API tokens: friends who want to play shouldn't need the panel or the join page to start a
    stopped or sleeping server. **How:** a `/start` slash command in the owner's Discord, built on
    the 1.25 API token rules (a chosen set of servers, never more than starting them, logged by
    name) and 1.26 sleep mode (a sleeping server is woken). **Size:** about a week.
    **As built (1.27):** `core/discordbot.py`. Quentin chose the bot inside the panel over a
    separate program calling the API with a token: one place to set it up, nothing to forward,
    the same code on Linux and Windows. Panel Settings has a **Discord** section: the bot token
    (kept in `discord.json`, 0600, never sent back to the browser; only its last four characters
    are shown), **Answer /start in Discord**, the Discord servers it answers in (none until ticked,
    so a bot someone else adds answers nowhere), optionally the roles that may use it, and the
    servers it may start (every server, `*`, or chosen ones, keyed like API token grants, so
    deleting or moving a server updates it). The panel keeps one outgoing connection to Discord's
    gateway (v10, GUILDS intent only, heartbeat, resume, reconnect with backoff; a refused token
    stops it and says so) through a small standard-library websocket client, and registers
    `/start` (guild-only, one optional `server` option with autocomplete) with a bulk overwrite at
    each connect. `/start` answers within Discord's 3 seconds: already online gives the address
    (the join page's or the Port forwarding page's public address); otherwise it starts the
    server through the same code as the join page's Start button (`joinpage.start_server`: a local
    server is woken from sleep or started, a node's through the node's action route) and edits
    its answer when the server answers its ping (5 minutes at most). Limits: one start per server
    every 2 minutes and 5 per Discord user an hour. Answers never mention anyone
    (`allowed_mentions` empty). Logged as `[DISCORD] discord:NAME (id) started X from Discord
    (guild)`. It never stops a server. **Tested:** `tests/test_discordbot.py` (35: settings and
    the token kept private, deleted and moved servers, every refusal (Discord server, role, game
    server, direct message, other commands), autocomplete, cooldown and per-user limit, wake and
    node starts, the follow-up edit, the websocket client against a real socket (sizes, fragments,
    ping, close codes, refused handshake), and the gateway with a stand-in connection: identify,
    READY, roles, interactions, resume after a reconnect request, a refused token, a missed
    heartbeat, an invalid session and Discord asking for a heartbeat).

### 1.28: Sign in with Discord, who can see a join page, and Whitelist by Discord *(released 28 Nov 2026)*

36. **Sign in with Discord, and join pages by permission.** Asked for by Quentin on 27 Nov 2026:
    communities that host their own servers already organise people in Discord. Discord sign-in
    moves into the free core (other outside sign-ins stay in the paid Teams bundle). Two parts:
    **Sign in with Discord** on the panel, where Discord roles in the community's Discord server
    give 1.18 permissions on chosen servers (and an admin can link their own account to Discord);
    and **Who can see this page** on each join page: anyone with the link (today), anyone who signs
    in, or signed in by permission, with sign-in by panel account or Discord, an optional "must be
    in our Discord" with its invite link, and per account or Discord role ticks for **See how to
    join**, **Start** and a new **Stop**. Works with no Discord set up. **How:** OAuth2
    authorization code with `identify guilds.members.read`, the token thrown away after reading the
    member, re-checks through the 1.27 bot when it's there; the same Discord application as the bot.
    Plan: [discord-sign-in.md](discord-sign-in.md). **Size:** about two and a half weeks.
    **As built (1.28):** `core/discordauth.py` (settings in `discord-signin.json`, 0600; the OAuth2
    code flow; role grants; linked accounts; member re-checks through the 1.27 bot every 10
    minutes), `core/joinpage.py` and `core/joinsite.py` for the access choices, sign-in on the join
    port and Stop. Added during the real-Discord test: a **Start only** permission (accounts, API
    tokens, Discord roles; a node older than 1.28 refuses it, which is safe) and a **Visitors who
    aren't signed in** row (see and Start, never Stop). See "As built" in the plan.

37. **Whitelist by Discord.** Asked for by Quentin on 27 Nov 2026 during the 1.28 test: a player
    links their Minecraft name in Discord and is whitelisted, and admins choose per server how
    strict that is. Planned as 1.28.1; Quentin chose on 28 Nov to ship it in 1.28.0 with Sign in
    with Discord. Plan: [discord-whitelist.md](discord-whitelist.md). **As built (1.28):**
    `core/discordwl.py` (rules and state in `discord-whitelist.json`, 0600) and
    `core/discordbot_wl.py` (the **Link your Minecraft name** button and form, `/minecraft`, **Ask
    to join**, **Approve** and **Deny** in the moderators' channel, member and invite events, the
    role re-check), carried by the /start bot. Per server Off, anyone in our Discord, these roles,
    or moderator approval, with an **Every server** default; trust by role or by a moderator's
    one-time approval, trusted invites (with a minimum account age) and invite roles; per-person
    exceptions. The panel only removes names it added and never claims a hand-added name; a master
    keeps its nodes' whitelists. With the Server Members Intent changes arrive at once (a full
    re-read runs daily); without it linked people's roles are read every 5 minutes, and a refused
    intent falls back instead of stopping the bot. Also: the Discord server's owner and
    administrators may use `/start` without a listed role, and the panel refuses an application's
    Public Key pasted as the client secret. **Tested:** `tests/test_discordwl.py` (34) and a real
    Discord community server (link, approve, whitelist by role, join in game).

### 1.28.1: Open dashboard signs in again *(released 28 Nov 2026)*

38. **Fix: Open dashboard from the master asked for the node's password** (found by Quentin on 28
    Nov 2026 with two Windows nodes). The Cluster page chooses the signed-in button from a node's
    `master_sign_in`, but `cluster_client._node_servers` and `_node_host` never passed it on, so
    since 1.25.0 every node got the plain link. Both lists carry it now, and the Dashboard's node
    card **Open ↗** signs in too. The 1.25 tests called the sign-in API directly; new tests check
    the lists. Only the master needs the update.

### 1.29: web addresses through Cloudflare Tunnel, set up by the panel *(released 28 Nov 2026)*

39. **Cloudflare Tunnel hostnames, set up by the panel.** Asked for by Quentin on 27 Nov 2026, to
    simplify the many web pages a panel serves. Once cloudflared runs, the admin picks a domain and
    names (`panel.example.org`, `play.example.org`) and the panel keeps the tunnel's rules and the
    DNS records in step: through Cloudflare's API for a tunnel managed in Cloudflare, or its own
    block in `config.yml` (checked, restarted, rolled back on failure) for one managed in a file.
    In a cluster the master serves every join page, as it already does since 1.21.5, so only the
    master needs a tunnel and nodes stay private. Gives 1.28's Discord sign-in its public redirect
    addresses, a real certificate and no router forwards for the web ports; game ports still need
    port forwarding. In a cluster only the master is on the internet (Quentin's decision). The admin
    panel is public by default (password protected) with a switch to turn that off; two-factor for
    admins and Cloudflare Access are recommended. Linux and Windows through `core.platform`. Plan:
    [cloudflare-tunnel.md](cloudflare-tunnel.md). **Size:** about two weeks.

    **As built.** Quentin's go on 28 Nov 2026. `core/cftunnel.py` holds the settings
    (`data/cloudflare-tunnel.json`, 0600, with the API token, which is never sent back or logged)
    and does Apply, Remove, the outside check and the visitor's address. A new platform area,
    `core.platform.tunnel` (Linux: the `cloudflared*` systemd units; Windows: the `Cloudflared`
    service), finds cloudflared and its command line, restarts it and runs
    `cloudflared tunnel ingress validate`. From the command line the panel reads the tunnel and
    account IDs in the tunnel token and drops its secret; `--token-file` and `--config` (or the
    default file) are read too. A tunnel managed in Cloudflare gets its routes through the API
    (`cfd_tunnel/{id}/configurations`): the panel's routes first, every other route and setting
    kept, the catch-all last; someone else's route for the same name is refused unless it already
    goes to the panel's port (the 1.21.9 copy box made those, so they're taken over). A tunnel
    managed in a file gets a block between `# BEGIN RedstonePanel` and `# END RedstonePanel` at the
    top of its `ingress:` list, written by plain text editing (no YAML library), checked by
    cloudflared on a copy first, then cloudflared is restarted; when it doesn't come back (its
    `/ready` page, or the service's own state when it has none) the old file goes back. Files laid
    out unusually (tabs, `url:`, a one-line list) are left alone with the lines shown to paste.
    DNS names are proxied CNAMEs to `<tunnel>.cfargotunnel.com` with the comment "Made by
    RedstonePanel"; a record the panel didn't make is never changed or deleted, and without a
    token the card shows `cloudflared tunnel route dns` commands. **Public access to the admin
    panel** is on by default with its switch; **Cloudflare Access** (one click, the admin's email
    addresses, Cloudflare's emailed code) is offered, off by default, and refused when the join
    pages share the panel's name. After Apply the join pages' address and proxies follow (only
    what the panel set is undone by Remove), Discord's panel address follows when none was typed,
    the sign-in limit and activity log name the visitor from `CF-Connecting-IP` only when the
    request comes from the local cloudflared (or the named machine), trusted-LAN access also
    refuses `CF-Connecting-IP`, and the routes follow a new join port or HTTPS setting by
    themselves (and at every start). A node refuses (Quentin: only the master is on the
    internet), and a node running cloudflared gets a Needs attention note. Tested:
    `tests/test_cftunnel.py` (43 tests, Cloudflare's API as a stand-in: merging, taking over,
    refusals, DNS, Access, Remove leaving the admin's routes and records, a token without
    permissions, the token never in a reply or the log, config.yml edits and roll back, the
    visitor's address, clusters, Discord) and `packaging/test/test-cloudflare-tunnel.sh` (42
    checks in a systemd container with Cloudflare's real cloudflared package: the panel finds the
    service and its file, the real cloudflared checks it and then routes
    `play.example.org/join/...` to the join port, `panel.example.org` to the panel and the
    admin's own route as before; a new join port followed; public access off; a failed restart
    rolled back; per-visitor sign-in limits through the tunnel and a forged header from elsewhere
    ignored; Remove leaving `config.yml` byte for byte as it was). Not tested yet: Cloudflare's
    real API and a real tunnel (api.cloudflare.com isn't reachable from the cloud test machine),
    and cloudflared as a Windows service.
    **Set up a tunnel and Remove the tunnel** (added 28 Nov 2026, Quentin: no commands to run on
    the master). With the API token and the names in place and no cloudflared service on the
    machine, **Set up a tunnel** installs cloudflared from Cloudflare's own source
    (`platform.tunnel.install_program`: Linux adds `pkg.cloudflare.com`'s signed apt repository
    and installs the package, so it updates with the system; Windows installs the latest release's
    MSI after checking GitHub's SHA-256 and a valid Authenticode signature from Cloudflare), makes
    a tunnel managed in Cloudflare (`POST cfd_tunnel`, `config_src: cloudflare`, named
    `redstonepanel-<name>`, a short suffix when the name is taken), gets its token
    (`cfd_tunnel/{id}/token`) and hands it straight to `cloudflared service install`; the token
    is never kept, logged or shown. Then Apply runs as before. What the panel made (the program,
    the service, the tunnel) is remembered as `made`; **Remove the tunnel** takes away the names,
    the service (and its token file), the tunnel in Cloudflare, and the program when asked and
    only when the panel installed it. A failed step undoes the later ones (a service that doesn't
    start is uninstalled again, with cloudflared's own reason shown; the new tunnel is deleted). A
    tunnel or cloudflared the admin set up is never deleted or uninstalled. Master or standalone
    only, on its own machine. Tests: 10 more in `tests/test_cftunnel.py`; the end-to-end test also
    runs the panel's Linux steps against the real cloudflared (`service install` failing without
    Cloudflare is explained and leaves nothing behind; a service with its token in
    `/etc/cloudflared/token` is found as a tunnel managed in Cloudflare; `service uninstall` takes
    it and the token file away). Not tested yet: Cloudflare's apt repository and the MSI
    (unreachable from the cloud test machine), a real tunnel made by the panel.

    **Server names on Cloudflare** (added to 1.29 on 28 Nov 2026, Quentin). With the tunnel
    card's API token and domain (Zone · DNS · Edit; no tunnel needed), each game server can get a
    name. `core/cfnames.py` (`data/cloudflare-names.json`, 0600) keeps a DNS-only A record per name
    to the public IPv4 address and, for a Java server on a port other than 25565, an SRV record
    `_minecraft._tcp.<name>` to `<name>:<port>`; Bedrock reads no SRV, so it shows name and port.
    The public address is asked of Cloudflare (`https://1.1.1.1/cdn-cgi/trace`) or typed, checked
    every 5 minutes, and the records follow a change (dynamic DNS); shared (CGNAT, 100.64/10) and
    private (double NAT) addresses are refused with what to do. Names are kept per join-page key, so
    the master names its nodes' servers too. Only records with the panel's own ids are changed or
    removed; someone else's record, or a CNAME (a tunnel name) on the name, is shown as that
    server's error while the others carry on; two Java servers on one name, the domain itself and
    the tunnel's own names are refused. The join page (and Discord's /start) show the name: the
    page's own typed address still wins, then the Cloudflare name, then Port forwarding's public
    address; a Java server whose SRV record is missing shows `name:port`. Forget token waits until
    the names are removed. Tests: `tests/test_cfnames.py` (19); the end-to-end test checks the
    installed panel's routes and that the check stays quiet with no names. Not tested yet: real
    Cloudflare records and a real address change.

    **Node dashboards through the master's tunnel** (added 28 Nov 2026, Quentin: the master
    optionally gives nodes names so they're reachable through its tunnel; design Phase 2). On the
    master's card, `node_hosts` holds an optional name per node; `desired()` adds a route per named
    node to its cluster address, with `originRequest.caPool` set to the cluster CA when the node
    uses the cluster's HTTPS (never `noTLSVerify`), and a DNS name made like the panel's. Only with
    cloudflared on the master (`where: here`); names must be unique and not the panel's or join
    pages'. Cloudflare Access covers the named nodes too (`self_hosted_domains`). Removing a node
    takes its route and name away. On a node, `visitor_ip` trusts `CF-Connecting-IP` only from the
    master's last address, so each visitor keeps their own sign-in limit. **Open dashboard ↗** and
    the signed-in link use the node's name when the master's page is open at its own tunnel name
    (by the Host header: uvicorn already puts cloudflared's X-Forwarded-For in `request.client`,
    found in the real test). Tests: 9 in `tests/test_cftunnel.py`.

    **Panel Settings in tabs** (added 28 Nov 2026, Quentin: easier to find a setting for someone
    new). The one long page became tabs by scope (General; Sign-in & security; Players & internet;
    Files & backups; Discord; Cluster; Remove), each card bordered with its state as a badge,
    longer notes as `<details>` hints, cards that point to the pages where things are set (Port
    forwarding, Users), and **Find a setting** across every tab with everyday words. Save shows on
    the two tabs it covers. `openPanelSettings(section)` opens the card's tab, so every link into
    Settings still lands on its card. The sidebar got headings and Password became Account. The
    panel's `app.js` and stylesheet (and the join pages') are linked with a hash of their content,
    since the .deb's fixed file dates let browsers and Cloudflare revalidate an old copy.

    **Basics first** (3 Dec 2026, Quentin: the first page should be only what the panel needs to
    host a Minecraft server). The first tab is now **Basics**, all open: Panel name, Servers
    folder, Connection, Sign-in, and links to Port forwarding and Backup schedules, plus the
    Setup guide. Everything else sits on **Accounts & access**, **Internet & players**,
    **Backups & files** and **Alerts & Discord** (Notifications moved there) with each card
    closed until **Open** is pressed; Cluster and Remove keep their tabs. Links into Settings and
    Find a setting open the card they land on. **Save** shows only on Basics. Display only: no
    setting, endpoint or stored value changed.

    **Real test** (28 Nov 2026, Quentin's Cloudflare account, Docker on his PC): **Set up a
    tunnel** on a panel without cloudflared installed it from Cloudflare's apt source, made the
    tunnel and opened the panel and join pages at their names; the token checks found a token
    without account access and said so; a master and a node in a cluster, with the node's
    dashboard at its own name, signed in through the master, each visitor's address on the node;
    a server name made as a DNS-only record; **Remove the tunnel** took the routes, names, service,
    tunnel and program away. Still not tried for real: cloudflared as a Windows service (the MSI),
    Cloudflare Access, a local `config.yml` tunnel, cloudflared on another machine, and an address
    change for server names.

### 1.29.1: one host name per machine, and nodes on other networks *(released 29 Nov 2026)*

40. **Host names instead of a name per server** (Quentin, 29 Nov 2026, after trying 1.29.0: one
    name per host, like minecraft.example.org pointing at the public IP, that all its servers share
    with their ports; a node with its own public IP, like a VPS, needs its own; a node on the same
    IP needs nothing; and the master should make a remote node's name when it makes its join code).
    `hosts` in
    `cloudflare-names.json` holds `local` and, on a master, each node: `auto` (default; the master
    asks the node at `GET /api/cluster/public-ip`, node-token only, every 5 minutes: the master's
    address means it shares the master's host name, another one means it needs its own, and until
    it has one its servers show the node's address, never the master's; a node that can't answer
    keeps its last address), `same`, or `own` (typed address and own name; Quentin's design:
    the same IP needs nothing, a different one is shown and used for its DNS record). Each host name gets one A record;
    a server's own name, now optional, is a CNAME to its host name (an A record, as in 1.29.0,
    when there is none), and its SRV record targets the host name. A host record the admin made
    is used as it is when it already points at the address (`yours`), taken over only with **Let
    the panel keep it up to date** (`adopted`), and never deleted: Remove all names forgets it.
    Join pages and /start show the server's own name, else `host:port`, else Port forwarding's
    address. The host name field is filled in from Port forwarding's public address when it's in
    the zone, and a typed node IP from its cluster address when that's public. A join code can carry a name for a node on another network
    (`prepare_node`): the master makes its A record at once (kept in `pending` per join id), so the
    node can get its own certificate for it before it joins (`verify: system`); on the join the name
    becomes the node's host name (`node_joined`, its typed address seeded until it answers), and a
    cancelled or expired code removes it. Tests: 10 more in `tests/test_cfnames.py`.

### 1.29.2: Port forwarding for nodes at other places *(released 29 Nov 2026)*

41. **Port forwarding knows a node's own address** (Quentin, 29 Nov 2026: "rebuild !200's Port
    forwarding extras on top of 1.29.1"; !200 was built on 1.29.0 and overlapped 1.29.1's node
    detection). `core/publicip.py`, with **one store**: Server names' state
    (`cloudflare-names.json`: `hosts[node].mode` auto/same/own, `node_ips`, and `master_found`
    for this panel's own answer), so Settings › Server names and Port forwarding's **Nodes at
    other places** card show and change the same choice (`PUT /api/port-forwarding/nodes/{id}`
    keeps the node's host name; `POST /api/port-forwarding/nodes/refresh` asks now). A machine's
    own address: its network card when that's a public IPv4 (a VPS), else its router (NAT-PMP,
    then UPnP), else Cloudflare's trace page only with `cloudflare=1`, which the master sends only
    when Server names are in use (a 1.29.1 master sends none and gets Cloudflare, as before); kept
    4 minutes, `fresh=1` skips that. The master asks every 5 minutes: Server names' own check when
    it's in use, else `publicip.tick()`. "Another address" compares with this panel's: its names'
    address, else what it found itself, else Port forwarding's address when that's an IP; with
    none known, a node on the master's gateway and /24 is at home. A node set to `own` no longer
    needs a host name (it shows its address until it has one). Port forwarding: clashes count per
    address, a node's lines say "its own router", How to set it up says where those forwards go,
    Check tries a node's forwards at its address, and join pages show the node's address without
    Cloudflare too. The join refusal from a public address now suggests a VPN (Tailscale, or
    WireGuard on pfSense) with the join code made for the master's VPN address, as does the Add a
    node card. No cluster contract bump. Tests: `tests/test_publicip.py` (15);
    `test-port-forwarding.sh` moves the node behind a stand-in router answering NAT-PMP with another
    address and checks the join page, the per-node choice and the clash. Not tested for real: a
    router answering UPnP, a real VPS.

### 1.29.3: whole Bedrock backups *(released 30 Nov 2026)*

An unplanned fix release (Quentin, 30 Nov 2026: "Release 1.29.3 now"), found while testing the
1.30 Map on the master's 229 MB Bedrock world. `save query` prints the held files on one long
console line (5,325 characters there); the screen log is flushed in about 4 KB pieces, and
`parse_bedrock_file_list` took the first piece as the whole list (108 of 146 files, no
`level.dat`). It now returns nothing until the list's line has ended and it names `level.dat`,
strips `\r` and joins wrapped lines; `_bedrock_hold` keeps asking until then. It also carries the
join page Start fix (!207: the button is always in pages open to anyone, hidden while the
server runs). Tests: `test_bedrock_file_list_only_when_whole` in `tests/test_backups.py`.

### 1.30: a world map *(released 30 Nov 2026)*

42. **World map** (Quentin, 27 Nov 2026: "How can you put a world map view in the panel?"; built
    28-30 Nov, MR !190; plan and as built: [world-map.md](world-map.md)). A **Map** card on World & Maps. One-click BlueMap and squaremap from
    Modrinth (Paper, Purpur, Fabric, Forge, NeoForge; squaremap suggested on a Pi); BlueMap,
    squaremap, Pl3xMap and Dynmap added by hand are found, and their web server can be moved to
    127.0.0.1 (`core/worldmap.py`, ports from `core/modports.py`). Vanilla and Bedrock:
    `core/mapdraw.py` draws with the BlueMap CLI 5.29 (Java 25; Install Java 25 on the card),
    Bedrock converted first with Chunker 1.21.0 to JAVA_26_3 (no light data: drawn with
    ambient light 1.0), pinned by SHA-256; `redstonepanel map-draw NAME [--now]` on a
    `redstonepanel-map@NAME.timer` (systemd) or a Task Scheduler task, lowest priority, nightly /
    after each scheduled backup / Draw now, skipped when the world hasn't changed. **Maps never
    run at the panel's origin** (BlueMap needs `unsafe-eval`): `core/mapsite.py` serves them on
    the join site listener at `/map/<member>/<server>/` and `/join/<link>/map/` with a one-minute
    ticket -> `rp_map` cookie (HttpOnly, per-map Path, own CSP, GET/HEAD only), proxied while
    running and from files when stopped (never wakes a sleeping server). **Map land**
    (`core/mapgen.py`): the frame `/_rp/frame` posts the view about once a second and the server
    makes the land around it, nearest first (Java `forceload` 64-block squares over RCON, Bedrock
    `tickingarea` 160), pace = the last square's time (0.3-30 s), Off/500/1,000/2,000 blocks
    (Settings permission); drawn maps are redrawn every 4 squares and the open map calls
    BlueMap's `updateMap()` once the view holds still; it opens flat on the largest made block.
    Join pages: Show the world map (embedded card, `frame-src 'self'`), player positions off
    by default, See the map per permission row, visitor land only with `map_land` (500 max, 90
    a minute per IP). Cloudflare Tunnel: the join route covers `/map`, the Map tab loads from the
    join pages name. Clusters: `/api/cluster/maps/...` node routes (NODE_ROUTES), the master
    sends its join site in `X-RedstonePanel-Map-Site`, and a node's own panel opened from outside
    uses the master's site with a node-signed ticket. Map tiles are left out of backups. Tests:
    `tests/test_worldmap.py`; real tests on Superman (Paper + BlueMap, vanilla 26.3, BDS
    1.26.66) and master 10.0.0.36 with a Windows node from outside. Not tested for real:
    squaremap, Fabric/Forge BlueMap, the overnight schedule.

### 1.30.1: no false map alerts *(released 30 Nov 2026)*

Found on the master the morning after 1.30 (Quentin, 30 Nov 2026: "redstonepanel-map@minecraft-bedrock.service
has failed"): a timer run that found a drawing in progress raised `DrawError` and exited 1, and
the timer unit stayed failed after later good drawings, which run as Draw now in a transient
unit. `mapdraw.Busy` makes `redstonepanel map-draw` skip with exit 0, and a good drawing calls
`mapdraw.forget_failures` (`reset-failed redstonepanel-map@NAME.service`). Test:
`test_the_timer_skips_a_turn_and_clears_old_failures`.

### 1.31: a world library *(released 30 Nov 2026)*

43. **A world library: save, archive and reuse worlds** (Quentin, 28 Nov 2026; built 29 Nov on his
    "Build 1.31"). Planned under Proposed additions (MR !193).

    **As built.** `core/worldlib.py`. Each panel has its own library in `<backups>/library/`
    (`/var/backups/redstonepanel/library`, the panel's backups folder on Windows through
    `core.platform.paths`), one `w-<16 hex>.tar.gz` and its `.json` per world, root-only (0600 in
    a 0700 folder) and never pruned. The archive holds `.redstonepanel-world.json` first, then the
    world under fixed names, `world/` and for Paper or Purpur worlds `world_nether/` and
    `world_the_end/` (Bedrock: the contents of `worlds/<level>/` as `world/`). The description
    has name, note, edition, Minecraft version, loader, build, seed (read from `level.dat`: Java's
    gzipped NBT, Bedrock's little-endian NBT, through `convert._nbt_payload`, which now takes a
    byte order), level name, source server and panel, how it got there, size, unpacked size and
    SHA-256.
    - **Save to library** (World & Maps, admins; `POST /api/servers/{name}/library`): taken like a
      backup while the server runs (`save-off`, `save-all flush`, `save-on` over RCON; Bedrock
      `save hold` and only the bytes it reports), never at the same time as a backup (the same
      lock). Without RCON it's copied live and marked so.
    - **Upload a world** (World library page): `.zip`, `.tar.gz`, `.tar` or `.mcworld`, unpacked by
      `core/archive.py` (its path checks, disk check and Windows name check) into a staging
      folder inside the library; the world is the shallowest folder with a `level.dat`
      (Bedrock when `db/` sits next to it), with `<name>_nether` and `<name>_the_end` beside it
      taken too, so a whole server backup works. Refused without a `level.dat`.
    - **Put into server / Switch world** (`POST /api/library/{id}/load`): same edition only; a
      world last opened by a newer Minecraft than the server is refused (409); on Windows, names
      Windows can't hold are refused first. A `pre-restore` backup is always taken, and the
      server's own world is saved to the library first (*Save the current world to the library
      first*, on by default). Unlike the plan, a running server isn't refused: it's stopped for
      the swap and started again, as Restore does. Every folder of the old world goes (Paper
      would otherwise pair a new overworld with the old Nether), and a Paper world going into a
      vanilla or modded server has its `DIM-1` and `DIM1` moved back inside the level folder.
      Bedrock's chat relay pack is put back if the old world had it.
    - **New server from world**: New server → Advanced options → World → *Start with*
      (admins). The world goes in through `deploy_server`'s `prepare` hook before the first start,
      into the folder a template or *World folder name* will name; seed and world type are greyed
      out. A world newer than the chosen version is refused before the server is made.
    - **Removing a server** asks *Keep the world in the library first?* (`library=true` on
      `DELETE /api/servers/{name}`), for Uninstall and Purge alike; nothing is removed if saving
      fails.
    - **Download** as `.tar.gz` (as kept, also what uploads take) or `.zip` (Java) / `.mcworld`
      (Bedrock, opens in Minecraft), rename, note, delete.
    - **Backup storage** (1.16.11): *Copy to storage* puts it at `<panel id>/world-library/<id>.tar.gz`
      with its `.sha256`, beside the backups (the backup sweep and Import → From backup storage
      ignore it); *From backup storage* lists library worlds of every panel sharing the storage
      and brings one back, checked.
    - **Clusters**: the master's World library page shows every member's library (nodes through the
      proxy; `/api/library…` added to the node allowlist, admins only there too) and **Copy
      there** streams a world between members through the master
      (`POST /api/cluster/world-library/copy`; the receiving end
      `PUT /api/cluster/world-library/in/{id}` is node plumbing, refused to browsers), checked by
      length and SHA-256 with backup copies' `Receiver`. A copy keeps the world's id, so copying
      again changes nothing. No cluster contract bump: an older node refuses the routes, which
      shows as "update it to 1.31".
    - The dashboard report carries the library's count and size (`library`).
    - Tests: `tests/test_worldlib.py` (25: saving stopped and running, split dimensions, level.dat
      for both editions, uploads incl. a server backup, an `.mcworld` and refused ones, switch,
      Paper ↔ vanilla, Bedrock, refusals, New server, copies, the routes);
      `packaging/test/test-world-library.sh` (32 checks, master and node in systemd containers with
      stand-in Bedrock servers: save, upload, download, switch with backup and old world kept,
      copy both ways, load on the node through the proxy, purge with Keep in library, delete,
      who may), added to the GitHub `cluster` job. UI checked with canned data at 1280 and 390 px.
      Real tests on Superman (30 Nov): Paper 26.3 and 1.21.11, vanilla 26.3 and BDS 1.26.66 saved
      while running, switched, a new server from a library world, a newer world refused on 1.20.1,
      .zip/.mcworld round trips, removal with Keep in library. They found two 26.x gaps, fixed: the
      seed now also comes from `world_gen_settings.dat`, and `place` moves Paper 26.x's
      `PAPER_LEVEL_FILES` back to `<level>/data/minecraft` for vanilla and modded servers. Not
      tested for real yet: S3/SSH storage.

### 1.32: a server list in Discord *(released 30 Nov 2026)*

44. **A server list in Discord and Discord access** (Quentin, 29 Nov 2026: "Can the servers channel
    auto create based on the servers that have join pages?"; plan MRs !202 and !208, built on his
    "Build 1.31 and 1.32"). Plan and as-built notes:
    [discord-server-list.md](discord-server-list.md).

    **As built.** `core/discordaccess.py` (Member, groups, server roles, making roles and trusted
    invites, the bot's role check), `core/discordlist.py` (plan, channels, message slots edited in
    place, the 60 s sweep, Start/Stop/Register buttons, the Register form, `/servers`), per-server
    names in `core/discordwl.py`, and join pages' **Same as Discord access** and **Show in
    Discord's server list**. Routes under `/api/settings/discord-access` and
    `/api/settings/discord-list` (admins). The master lists every node's servers; nodes need no
    update.
    - Found in the real test on the master (30 Nov): the bot link now asks for Manage Channels,
      Create Invite and Manage Roles once Discord access is on; the card says why nothing is
      posted; with no Discord server ticked the only one the bot is in is used; Discord
      administrators who register may play without holding the role; stopping a server in the
      panel clears a leftover Starting (join pages too) and a failed start doesn't block the
      next `/start`; `/servers` answers at once and fills in afterwards (Discord waits 3 s).
    - Not done: Bedrock names on Java servers with Geyser and Floodgate.

    **Tested.** `tests/test_discordlist.py` (39) and the whole suite (1,659). Real Discord on the
    master 10.0.0.36 (RedstonePanel Minecraft): channels made, Register with a Java name and a
    Bedrock gamertag (whitelisted, and again after removal), Start from the list and `/start`,
    `/servers`. Not tested for real: a second Discord account holding only one server's role.

### 1.32.1: the master's name in the server list *(released 30 Nov 2026)*

Quentin, 30 Nov 2026: "In the server list, can the master host also show the name?" Since 1.31
a node's heading follows its own name, but the master's own servers had no heading at all. On a
master with nodes, `renderSidebar` now puts them under `🌐 <name> (master)` (fold key
`node:local`), split by edition like a node's. The name is the `local` entry's from
`/api/cluster/overview` (`panel_settings.display_name()`: the Panel name, or else
`socket.gethostname()`, so Windows too). Frontend only; a standalone panel looks as before.

Folded in the same day (Quentin: "let's include all of these"): Whitelist by Discord turns the
list on (`whitelist.turn_on`, ops and last 7 days' players first; `discordwl` state `gated` so
it happens once per rule; `POST {_S}/whitelist/on` for nodes; 1.33's Security card reuses it),
Purge's **Also delete its backups** (`backups.delete_server_backups`, `delete_backups=true`,
off for API callers), the manual's version and New since rows with
`tests/test_release_notes.py` `Manual`, the phone join page shot's map strip, and the Windows
install test's Performance-before-RCON check from `feature/windows-perf-rcon`.

### 1.33: security checks for each server *(released 1 Dec 2026)*

45. **Security risks on each server, with Fix and Accept risk** (Quentin, 30 Nov 2026: "What
    about an alert for minecraft servers to show security risks, like whitelist/allowlist is
    disabled?"; plan agreed and built the same day on his "go ahead").

    **Why.** Most break-ins on small servers aren't clever: a server on the internet with its
    whitelist off, offline mode letting anyone use an op's name, or RCON open with the password
    from a tutorial. The panel already knows the settings and who can reach the server, so it can
    say so in plain words.

    **As built.** `core/security.py`, read-only except for three Fix buttons.
    - **Exposure** decides how serious a finding is: *public* (this machine's own address is
      public, Check from here on Port forwarding reached the game port in the last 30 days, or
      Cloudflare has a live name for it), *shared* (its join page is on) or *home*. The same
      setting is an error, a warning or a note.
    - **Checks** (Java and Bedrock unless noted): whitelist/allowlist off; Whitelist by Discord
      set while the list is off (always an error: since 1.32.1 `discordwl` turns the list on once
      when a rule starts, so this is an admin turning it off afterwards, or a node older than
      1.32.1); online-mode off (only a note behind Velocity, from Paper's `config/paper-global.yml`,
      or BungeeCord, from `spigot.yml`; the message names the ops); RCON password under 12
      characters or a common one; RCON's port allowed in the firewall, or no firewall on a public
      machine; the 1.21.9+ management server beyond `localhost` (worse without TLS); Log4Shell on
      Java 1.7 to 1.18.0 without Mojang's flag or config file (an error only for vanilla; other
      server types got fixed builds, so a note); who has op; an update available.
    - **Where it shows**: a Security card on the Overview (`GET /api/servers/{name}/security`,
      the View permission), warn and error findings in **Needs attention** (`where: "security"`,
      reused for 30 seconds), and a new `security_risk` webhook, on by default, once per error
      until it changes (from the two-minute firewall sweep).
    - **Accept risk** (admins, with a note, `POST …/security/accept`, `DELETE …/accept/{check}`):
      kept in `DATA_DIR/security.json` (0600) with the finding's fingerprint (its level and the
      values it saw), so it shows again when the setting or the exposure changes. Logged with
      who.
    - **Fixes** (admins, `POST …/security/fix`): *Turn the whitelist on* adds the ops and
      everyone who joined in the last 7 days first (1.32.1's `whitelist.turn_on()`, which Whitelist
      by Discord uses too; through the console when running, so no restart), then sets the property; *New password* writes a 32-character random RCON
      password and restarts a running server; *Close it* removes RCON's firewall rule (refused
      when another server's game port is the same number). online-mode is never switched by the
      panel: Java player IDs change.
    - Windows and Linux alike: files are read as the game account, the firewall through
      `core.platform`. Clusters: the routes are under the server's own, so nodes serve their card
      through the master's proxy with no allowlist change; a node judges exposure by its own
      address, firewall and Check-from-here results (Discord rules and Cloudflare names live on
      the master).
    - Tests: `tests/test_security.py` (42: exposure, each check and level, Discord, proxies,
      Log4Shell versions, accept and re-raise, fixes, webhook once, routes and rules);
      `packaging/test/test-security.sh` (30 checks in a systemd container with ufw and a
      stand-in server: levels, Needs attention, user refused, accept and re-raise, all three
      fixes, state file mode, no Traceback), added to the GitHub `cluster` job. UI checked with
      canned data at 1280 and 390 px in both themes. Windows (Superman, test MSI from c5006d0,
      1 Dec): the card on Quentin's own servers (join page → shared, allowlist on, ops), a
      throwaway vanilla server with online-mode off, a weak RCON password and the management
      server on 0.0.0.0 without TLS: levels right, Needs attention, New password (restart),
      Turn the whitelist on while running (through RCON), Accept risk, re-raised after a change,
      Take back, purge forgets it. Two fixes from that test, on Quentin's ask: Windows swap is
      now the page files' own use (`NtQuerySystemInformation(SystemPageFileInformation)`) instead
      of the commit numbers, which showed "Swap is 100% used" with 385 MB of a 64 GB page file in
      use; and Bedrock ops are named from the allowlist and the server's log too, else "an op not
      seen joining yet (xuid …)". Not tested yet: Close it on Windows Firewall, a real public
      VPS, Cloudflare names.

### 1.33.1: one join pages address *(released 1 Dec 2026)*

46. **Each address is set in one place** (Quentin, 1 Dec 2026: his join links still showed
    `minecraft.cielocloud.xyz:8444` while the tunnel's join name was `rp-join.cielocloud.xyz`, and
    "Why do we have join pages in 3 locations in settings?"). Before, the join pages' address was in
    Join pages, the Cloudflare Tunnel card and Sign in with Discord, and a typed address beat the
    tunnel's name without a word.

    **As built.** The tunnel's join name, once applied, overwrites Join pages' **Address players
    open** (a typed address or one with the join port), which then shows **Set by Cloudflare
    Tunnel** with a link; the typed address is kept and comes back when the join name is removed.
    Sign in with Discord no longer has its own join pages address: it shows the one address for
    reference with a link to whatever sets it (Join pages, the tunnel, or Port forwarding with the
    join port), and an old one moves to Join pages at start when that's empty. The panel address
    works the same: the tunnel's panel name overwrites Discord's typed one (shown read-only with a
    link, the typed one comes back on removal). A panel that starts with addresses that drifted
    (from before 1.33.1) brings them back in line with the tunnel. `joinsite.public_base()` is
    the one place the join address is worked out.

    **1.33.2** *(released 2 Dec 2026)*: Quentin then found a page's form showing
    `minecraft.cielocloud.xyz` under "Address players type" while the link used the tunnel's
    name. That box is the game's address, so it's now **Server address in Minecraft** (what players
    type under Multiplayer → Add Server), and **Link name** shows the page's whole web link, noting
    when the Cloudflare Tunnel sets it.

### 1.33.3: Bedrock chat reaches the panel *(released 2 Dec 2026)*

Quentin, 2 Dec 2026, testing chat in Discord on Bedrock: "I can only see chats going from the
panel to the game, not from the game to the panel." The chat relay pack asked for the stable
Script API (`@minecraft/server` 2.0.0), but `world.afterEvents.chatSend` is still only in the beta
module, so the pack's script stopped at its first line and no chat ever reached `server.log`
(Live Chat on Bedrock had the same problem since the pack was added).

**As built.** The pack now asks for the beta module of the Bedrock version installed
(`CHAT_PACK_BETA`, from the `@minecraft/server` releases: 1.26.60 runs 2.12.0-beta, counting on
one minor version per ten patch versions past the table), and `core/bedrocklevel.py` turns on the
world's Beta APIs experiment (`experiments.gametest` in level.dat, little-endian NBT read and
written back tag for tag) while the server is stopped. A restart from the panel stops, turns it
on, then starts; every start from the panel and every Bedrock update refresh the pack's module
version. Tests: `tests/test_bedrocklevel.py`.

### 1.33.4: names and ports for machines behind one address *(released 2 Dec 2026)*

Quentin, 2 Dec 2026: "I have haproxy configured so by changing the hostname for the java servers
and the port number for the bedrock servers, all servers should be able to host without
conflicts." A Java server's own name on another port got an SRV record, which sends players to that
port, past a proxy on 25565 that routes by the name in the handshake. **As built:** Server names
has **A proxy routes Java players by name** (`java_proxy` in `cloudflare-names.json`): no SRV
records, Java addresses without a port, and a Java server may take its machine's host name (no
CNAME is made: the host's A record is the name). Each Java server still needs its own name. The
single-server names are also grouped under a heading per machine, so long machine names aren't cut
off. Tests: `tests/test_cfnames.py`. Port forwarding doesn't call Java servers sharing TCP 25565 a
clash while the switch is on (Quentin: "We still need the option to be able to use the HAproxy and
not report conflicts that do not exist").

**Open on router (UPnP).** Quentin, 2 Dec 2026: "upnp was asked for and would be a useful
feature", then "Does upnp support port forwarding from the router to different servers and ports?
So that the random port configured on the router forwards to the standard port on the server? ...
Making it once per server rather than having the master do all of the reconciliation. The recent
changes for port forwarding resolve buttons can be reverted." A Resolve button that rewrote
server.properties from the master was built and reverted before release. **As built:**
`core/routerfwd.py`, off by default, per machine (`router-forwards.json`). Each machine forwards its
own servers' rows (UPnP `AddPortMapping`, since miniupnpd lets a device map only to itself; the
master switches a node through `PUT /api/port-forwarding/router` over its proxy). The outside port
is the server's own when the router has it free, else the next free one (an outside port held by
another machine is skipped or refused with 718); once chosen it's kept at each renewal. Leases of
2 h renewed at half from the firewall watcher, permanent when the router refuses leases (725),
724 (same port only) and 606 (ACL) explained. Only its own mappings are renewed or removed.
`joinpage.local_summary()` reports the outside port, so join pages, Discord and Server names' SRV
follow it; Port forwarding's rows show it, so no clash is reported. NetherNet gameplay: the
outside UDP port is written into `server-udp-ports` as `address:outside:inside` with the router's
GetExternalIPAddress (rewritten when it changes; put back when turned off), with a restart note.
Quentin's test through pfSense (BDS 1.26.66): with `19141` or `19141:19141` players outside got
the trust prompt, then the connection error; with `173.41.136.110:19141:19141` they joined, and so
did a player at home on the LAN address. The 1.26.63 warning about that form was dropped. pfSense
also needs an outbound NAT rule with Static Port per Bedrock machine (shown on the pfSense tab). Java game ports can be left to a proxy. Port forwarding's pfSense tab
writes the ACL lines. Tests: `tests/test_routerfwd.py`.

**At home on join pages.** Quentin's test the same night: "If I am inside my network, the join page
doesn't work": the page loaded, but captain's name led to the UPnP port 25567, which pfSense doesn't
reflect. A visitor on the server's home network (`joinsite.at_home()`: a private address that isn't
loopback, the router or a listed proxy, or this home's own public address when coming through
Cloudflare) also gets **At home**, the machine's LAN address and the server's own port, from
`local_summary()["lan"]`; `public_view()` leaves it out for everyone else. With the proxy switch on,
ticking Open on router leaves Java game ports off. Tests: `tests/test_joinpage.py`.

### 1.34: Minecraft chat in Discord *(released 3 Dec 2026)*

Quentin, 30 Nov 2026: "What about optional chat messages coming from the server in Discord?" The
panel's own bot (1.27) carries a server's chat to a Discord channel, and with **Both ways** messages
back into the game, with nothing installed on the server. Plan:
[discord-chat-bridge.md](discord-chat-bridge.md) (part 1).

- `core/discordchat.py`: settings per server with an **Every server** row (Off, Minecraft to
  Discord, Both ways; channel; joins and leaves; starts and stops; linked names only), in
  `discord-chat.json`. A reader thread with the bot tails each bridged server's log by cursor
  (`ino:offset`; a new or shorter file starts from its beginning, a flood skips to the newest
  256 KB): Java `logs/latest.log` (vanilla, Paper, Fabric prefixes), Bedrock `server.log` with the
  chat relay pack. Lines wait per channel and go together, one message every 1.5 s, flood cut at 40
  lines, `allowed_mentions` none, embeds suppressed, Markdown escaped.
- Channels (Quentin, 2 Dec 2026: one channel per server): chat goes in the channel the server list
  made for the server alone (`discordlist.own_channel`), whose permissions let readers post when
  chat goes both ways; else the panel makes **#<server>** in the server list's category. **Chat in a
  separate channel** (off by default) makes **#<server>-chat** instead. On a cluster names start with
  the machine's name (**#vader-minecraft-bedrock**). An admin's own channel is left alone; a deleted
  one is made again; turning a server off keeps the channel read-only. What Live Chat sends from the
  panel goes to Discord too (read from the panel's own record, cursor `log;sent`).
- Both ways: `GUILD_MESSAGES` and the privileged Message Content intent only while some server
  goes both ways; the application's flags (`GET /applications/@me`) are checked before identify,
  and a 4014 falls back to one way with a warning. A message becomes
  `tellraw @a [...]` built with `json.dumps` (Java over RCON, never restarting a server to set RCON
  up; Bedrock `rawtext` through `core.platform` console). Bots and webhooks are never relayed;
  1 message per person every 2 s, 20 per channel in 10 s (⏳), stopped servers get 💤, failures ❌.
- Clusters: the master reads a node's lines through `GET /api/cluster/chat-feed/{server}` and
  sends through `POST /api/cluster/chat-relay/{server}` (node token only; it takes nothing but a
  Discord `tellraw` the master built).
- Panel Settings → Discord → **Minecraft chat in Discord** card; Needs attention for problems.
  Tests: `tests/test_discordchat.py`. *Linux and Windows, no new dependencies.*

### 1.35: server commands from Discord *(Dec 2026)*

Quentin, 30 Nov 2026: "enabling optional server commands from Discord, like setting a gamerule or
gamemode, or setting a player to op or other player role", and "How can certain commands be allowed
or disallowed by server?" Plan: [discord-chat-bridge.md](discord-chat-bridge.md) (part 2).

- `core/discordcmd.py`: `/mc` with fixed subcommands (gamerule, difficulty, time, weather;
  gamemode, kick, whitelist; op, deop). The panel builds every command from checked values;
  `SHAPES` lists the only command shapes that may reach a server (checked again on a node).
- Per server, with an **Every server** row: on/off (off), which subcommands (op and deop off),
  "only these" game rules (old and new names match), game modes (Creative and Spectator off), and
  **Allow op from Discord** (off).
- Who: a linked panel account's `console` (World) and `players` (Players), panel admins everything;
  Sign in with Discord's role permissions count the same; role rows give groups on chosen servers;
  Discord administrators get nothing by default. Creative/Spectator need `players` or the row's tick.
- Op: Allow op + an Ops grant, a Confirm button (60 s, the asker only, rules checked again), never
  one's own linked Minecraft name (unless a panel admin), refused with online-mode off; 3 an hour.
- Limits 10 a minute per person, 30 per server; only running servers; RCON only when set up.
  Every command run or refused is logged (`[DISCORD] discord:NAME (id) ran ...`), optionally in an
  audit channel. Nodes: `POST /api/cluster/discord-command/{server}` (node token only).
- Panel Settings → Discord → **Commands from Discord** card. Tests: `tests/test_discordcmd.py`.

### 1.35.2: update nodes from the master *(Dec 2026)*

Quentin, 3 Dec 2026: "can the update check be on each node card in the master dashboard?", then a
button on the card "so I don't need to go to the node dashboard", behaving exactly as each panel's
own dashboard does.

As built: a node accepts `GET`/`POST /api/panel/update` and `POST /api/panel/update/check` from its
master (node allowlist, cluster contract 11), and only from a master admin. The master's dashboard
cards show each node's own update check (**⬆ X available** / **✓ Up to date**) with **Check for
updates** and **Update now** through the proxy; a Windows node's confirm says its Minecraft servers
restart. A node before 1.35.2 gets **Update ↗**, which opens its dashboard signed in (a terminal
fallback was built and dropped: it only mattered for that one first update). Tested: unit tests
(node side: admin passes, master user and older masters refused; proxy passes the three routes),
cards checked with canned data in light and dark.

### 1.36: invite links *(Dec 2026)*

Quentin, 2 Dec 2026: Discord access becomes the one place for invites, each with a type, with
approval for public links, Discord buttons on join pages and a **Send invite** that needs no email
settings. Plan: [discord-invite-links.md](discord-invite-links.md).

As built: `core/discordinvites.py` (links, applicant settings, people, join page buttons, Send
invite) and `core/discordbot_inv.py` (making and adopting invites, member joins, Apply to join
cards, Approve/Deny/Talk buttons, catch-up and sweep). Link types **Auto member**, **Approve by
hand**, **Onboarding + approve** and **Join only**; the bot tells the link used by comparing invite
uses. **Apply to join** (up to five questions) from a Discord button or a join page signed in with
Discord, one application per account; denials stick until **Let them apply again** or the link's
wait. Accounts under 30 days wait on approval links. Whitelist by Discord's trusted invites and
Discord access's invites migrate to links on first start, keeping the old files. Needs Server
Members Intent; the bot reads the application's intent flags before connecting and leaves out any
privileged intent that's off, and stops after 30 logins in an hour so Discord never resets its
token (found when the first test build looped on captain). Tested: unit tests (39 new), and live on
captain by Quentin.

### 1.37: help links *(Dec 2026)*

Quentin, 4 Dec 2026: a small **Help** link on each section heading that opens the matching manual
page. As built: one table, `HELP` in `static/js/app.js`, maps a key to a manual page and anchor;
`HELP_BASE` is the one place that says where the manual lives (the repository's `docs/guide/` on
GitHub, `main`, so the pictures and diagrams show and it is the same on Linux and Windows panels;
the link needs internet, the panel doesn't). Static headings carry `<span data-help="key">`,
dynamic ones call `helpLink(key)`, and each Panel Settings card uses its id. `tests/test_helplinks.py`
checks every key has a target. The node cards' **Check for updates** became the dashboard's quiet
link, and the check shows only when no update is found, as on the dashboard. Docs: the manual is
chapters in `docs/guide/`, guides in `docs/guide/guides/`, the wiki an overview.

### 1.38.8: Start menu sign-in, and invite links on every Discord button *(7 Dec 2026)*

Windows only: the Start menu shortcut runs `packaging/windows/open_panel.py` as the clicking user; it asks the
service over `\\.\pipe\RedstonePanel-SignIn` (remote clients rejected, Network denied, caller SID from the pipe
token) for a one-use, 2-minute, memory-only ticket (`core/oneclick.py`), and `POST /api/auth/oneclick` redeems it
only from a loopback peer at a `localhost` Host, with no proxy headers. Same group rule as a password sign-in;
two-factor still asked; setting `start_menu_sign_in`, on by default. As built:
[start-menu-sign-in.md](start-menu-sign-in.md). `discordinvites.describe()` always names the role a link gives
and when (Approve's roles, else the Applicants row's, else Member) and what it takes away; new approval links
start from `default_questions` (else `SUGGESTED_QUESTIONS`). The Community page's `discord_link` and a join
page's `link_invite` pick an invite link id like the join page's Discord buttons, with `custom` for a typed URL.

### 1.38.7: join pages after a node re-joins, and /mc player names *(6 Dec 2026)*

`cluster.forget_node` parks a node's join pages by node name (`join-pages-parked.json`); `accept_join` moves pages
parked for the same name to the new id. Pages whose node is gone are never served, listed or counted against a link
name. `/mc` player autocomplete asks node servers through the cluster (Live Chat assist route, 2 s timeout, 20 s
cache) and, before a server is picked, offers the union of the member's allowed servers within Discord's 3 s.

### 1.38.6: a Community header that fits, and one address *(6 Dec 2026)*

The header's name takes two lines beside a larger logo, its buttons are compact, and pages are up to 1080 px
wide (also on the fallback website). One `address` setting (`core/community.py`) drives the saved copy's
`live_json`, the shown link, the Cloudflare route and the HAProxy lines; `POST /api/community/check` asks it
the way a visitor would. The saved copy no longer reads a stale applied tunnel address.

### 1.38.5: the manual catches up *(5 Dec 2026)*

Docs and housekeeping only: the Public pages chapter covers the join list header, the two settings and the
Auto / Light / Dark button; `windows.yml` uses upload-artifact 7; the website menu wraps to a second row.

### 1.38.4: Bedrock chat buttons, join page header, accessibility *(5 Dec 2026)*

As built: Bedrock's Live Chat row gained List players and Save world (`save hold`, `save query`, then always
`save resume`, the backup path). The join list at `/join` renders the Community page's header; two Public pages
switches choose the site menu on server pages (off) and new tabs (on). Accessibility: one polite live region
`#rp-live`, names for unlabelled fields, contrast fixes found with axe-core in both themes, and an inline
message with Retry where a load fails. The Community page and join pages follow light or dark with an Auto / Light / Dark button (!333). Update now (panel and node cards) can be hidden while the update runs; a corner note reopens it (!332). The Community card shows a server's address on one line.

### 1.38.3: roomier sidebar and Community page *(5 Dec 2026)*

Quentin, 4 Dec 2026: the server list was squeezed into a tight scrolling box under many buttons. As built
(desktop, md and up): `#sidebar` is two columns, `.rp-rail` (76 px: icon over a short name, the
user's name and Users, Settings, Account, Sign out at the bottom) and `.rp-panel` (header, Find a server
`#server-search` + sort, the list with tighter rows); 20 rem wide, so `#console-dock` starts at 20 rem. On a
phone both wrappers are `display: contents` and CSS `order` lines the pieces up: head, a grid of New Server
and Dashboard plus a row of tool buttons (short names in `.rp-s`, long names in `.rp-l`), the search and
sort line, the list, and at the end (not pinned) who is signed in with Users, Settings, Account and
Sign out. Same element ids as before, so the admin toggles and the cluster button work unchanged.
`ServerApp.setServerFilter` filters `renderSidebar`. The Community page also gained a Save button per
section, a server layout (`servers_layout`), a header with a logo and menu, and `live_json` in the copy.

### 1.38.2: trust, support and look and feel *(released 4 Dec 2026)*

Second polish release. As built: `static/js/dialogs.js` (`rpConfirm`, `rpPrompt`, `rpAlert`; `alert` is
replaced by the non-blocking themed one). All 102 `confirm`/`prompt` calls in app.js and invites.js now
`await` them, and the functions around them became `async` where needed (`tests/test_static.py` fails if a
native call comes back). A MutationObserver on `#modal-overlay` gives the pop-up window dialog semantics,
focus in and out, a Tab trap and Esc. `:empty::before` shows Loading... in lists filled by a fetch.
`login.html` still uses the browser's `alert` once.

Polish C went into the same release (Quentin, 4 Dec): `core/restoretest.py` (weekly check of each
server's newest backup, streaming, no disk writes: readable archive, world folder, `level.dat`;
result in `restore-tests.json`, error-level Needs attention, `POST .../backups/check`),
`core/doctor.py` and `redstonepanel doctor` (text from `host.report()` plus the restore checks), rollback
steps in the maintenance guide, and `core/activity.py` (JSON lines of every signed-in change, 2 MB
rotation, `GET /api/activity`, Panel Settings card). Sign-ins are not in Activity.

### 1.38.1: quick wins *(tagged 4 Dec 2026, never published: its build failed, shipped in 1.38.2)*

First of the polish releases (review: `reviews/polish-review-1.35.2.md`). As built: `GZipMiddleware` on
`/static/` only (the API sends downloads and streams); files fetched with `?v=<version>-<hash>` get a
year-long `immutable` cache, everything else stays `no-cache`; the console and Live Chat skip a poll
while `document.hidden` and don't rebuild when the text is unchanged; `read_backup` checks the gzip
header so a wrong passphrase that passes AES padding (1 in 256) is still "Wrong passphrase"; the last
user-visible "Join pages" now say Public pages. Next: 1.38.2 look and feel, 1.38.3 trust and support.

### 1.38: community page *(released 4 Dec 2026)*

Quentin, 4 Dec 2026: the community's website is built into the panel and served by the master
instead of a separate site, with page styles, switchable sections, a Discord button, announcements
from a Discord channel, a "Powered by RedstonePanel" link, and its own tab in the page that was
**Join pages** (renamed **Public pages**; the name is one constant, `PAGES_NAME` in app.js).

As built: `core/community.py` (settings in `community.json`, announcements read by the Discord
bot, cached two minutes), `core/communitypage.py` (the HTML, all text escaped, no inline style),
`static/join/community.css` (three styles, five colours), route `GET /join/_community` on the join
site and `/` when **Make it the home page** is on, admin routes `GET/PUT /api/community`,
`static/js/community.js` (the tab). The address: the join pages' own address, its own name in
Cloudflare (`community_host` in `core/cftunnel.py`, refused when it is the game address because a
proxied record would stop the game ports), or HAProxy on 443 with a DNS-only record. Only
join pages open to anyone are shown. Quentin added a link to a static site: `GET /join/_community.json` (live summary; CORS only for the sites the admin lists) and `core/communitysync.py` (commits a status-free snapshot to any https git repository with a token kept in `community-token`, handed to git through the environment; checked every 10 minutes and on save). A fallback copy for when the servers are down is the separate
`lab/redstonepanel-minecraft` static site (GitHub Pages).

### 1.39.2: Roll back on Windows, download retries, Community tab tidy-up *(11 Dec 2026)*

Found by the new Windows install test (update then roll back, !375): `core/convert.py` `_log_tail` used `os.pread`,
which Windows lacks, so Roll back failed and left the server stopped (!382: seek + read). `javaservers.with_retries()`
tries Mojang/PaperMC/Fabric/Forge/Modrinth requests again after 3 s and 10 s (429 Retry-After up to a minute; 404,
refused redirect or bad checksum fail at once) (!379). Community tab (!384, Quentin: fix it before 1.39.2): style names
without "dark"/"light", one Save in Where it lives, `communitypage.public_root` shared by the Summary address and the
snapshot's `live_json`, `tailwind.css` rebuilt (the WordPress box's `dark:bg-gray-900/40` was never built). Also in
this release: the test hardening of 11 Dec (Windows unit tests, upgrade tests, browser smoke test, release/* e2e).

### 1.39.1: Windows servers can open their files after an update *(11 Dec 2026)*

Found on Superman after an update to 26.4: updates stage downloads in `tempfile.mkdtemp()` inside the server's
folder, and on Python 3.13 that folder gets an ACL of its own (SYSTEM, Administrators, owner). Files moved out of
it kept it, so `NT SERVICE\<server>` couldn't read `server.jar` and the service restarted every 20 s.

As built: `manager.game_temp_dir()` calls `system.rights_from_folder_above` (Windows: the staging folder inherits the
server folder's ACL; no-op on Linux), used by update, convert, restore and the world library. On start,
`manager.repair_server_rights_once()` runs `system.adopt_folder` for every server in the background and writes a
marker only when all succeed, so a failure is retried next start. CLI `redstonepanel repair-files [NAME]`.

### 1.39.0: opening hours, scheduled start and stop *(7 Dec 2026)*

Quentin, 6 Dec 2026: servers that start and stop on a weekly schedule. Plan:
[scheduled-start-stop.md](scheduled-start-stop.md). Each server's Maintenance tab gets an
**Opening hours** card (up to four rows of days with a start and stop time, warnings before the
stop as for scheduled restarts). One systemd timer per server (`redstonepanel-hours@NAME`, a Task
Scheduler task on Windows) runs `redstonepanel hours-run NAME`, which starts or stops the server to
match the hours. Outside the hours sleep mode answers "Closed, opens ..." and doesn't wake, and
join page Start and Discord /start are refused; Start at boot only starts it inside the hours. Set
from the master for node servers, run by the node. Size: about a week.

As built: `core/hours.py` keeps `DATA_DIR/hours.json` (the week as 10080 minutes; rows that touch merge, overlaps
refused). One `redstonepanel-hours@NAME.timer` has an OnCalendar line per opening and per closing less the warning;
`hours-run` decides start or stop from the clock (15-minute late window) and otherwise does nothing. With sleep mode,
opening puts it asleep and closing stops it asleep; `sleep._closed` makes the listener answer "Closed, opens ...".
The Start at boot unit is disabled while hours are on and `hours.after_boot` starts it only inside the hours.
Windows Task Scheduler tasks take several triggers (`units.task_xml` list, `next_run_any`). API
`GET/PUT /api/servers/{name}/hours`, CLI `redstonepanel hours NAME show|on|off`.

### 1.40.0: servers in Docker or Podman containers *(16 Dec 2026)*

As built (!389 plan, !390 groundwork, !391): **Run as: Service / Docker / Podman** for Java servers on Linux panels,
on New server's Advanced options and Maintenance (`manager.set_run_as`, `POST /api/servers/{name}/run-as`). New
platform area `containers` (Linux driver, Windows answers "not available", fake for tests); record per server in
`containers/<name>.json`; images = eclipse-temurin JREs pinned by digest in `core/images/Dockerfile` (Dependabot
docker ecosystem). Docker units: `docker create` at every start (so unit changes apply like a service), `start -a`,
`--restart no`, `--cgroup-parent rp_<escaped>.slice` carrying the limits (MemorySwapMax=0); Podman: `run --rm
--replace`, Type=notify, Delegate=yes, `--cgroups split`, SuccessExitStatus=143. Both: `--init`, host network, the
minecraft uid, cap-drop ALL, no-new-privileges, read-only root, /tmp in memory with exec. Map tools and installers run
in the image (`containers.run_tool`/`run_map_tool`); OOM read from `inspect` (exit 137); a two-minute watcher takes
back a Docker container running without its unit; moves carry `run_as` (service when the target lacks the runtime);
Install Docker / Install Podman = apt job (`docker.io`/`podman`, refuses snap). `CLUSTER_API` 12, hello() reports
runtimes. Found on the Superman test: the port checks read only the last cgroup component, so a container server's
own Java looked like another program (restart refused, RCON moved); `_cgroup_unit` now maps Podman's libpod-payload
and Docker's rp_ slice back to the server. Bedrock stays a service (choice 5). Guide: Choosing how a server runs.

### After 1.43: Docker and Podman follow-ups *(planned)*

Agreed with Quentin on 18 Dec 2026 ("start on these"); what is left after 1.43.0:

- **Bedrock in Docker Desktop on Windows panels** (draft !425): Linux's `bedrock_server` in the
  container, one Bedrock server per Windows panel when one is in Docker (UDP 7551 can't be shared).
  Built; tested on Superman, waiting for a last check.
- **Security card for risky managed containers** (!430): a container managed in place that is
  privileged or mounts the Docker or Podman socket is flagged, as [docker.md](docker.md)'s Security
  section asks. Built, waiting for review.
- **Manage in place, part 2:** map tools run as the container's owner, and Bedrock containers.
- **Docker Hub:** publish the panel image there too, besides ghcr.io. Last, since it needs
  Quentin's Docker Hub account and token.

### 1.43.0: Docker on Windows panels, published ports, managed-container follow-ups *(25 Dec 2026)*

**!421:** Java servers in Docker Desktop on Windows panels: the server stays its own Windows service whose unit runs
`docker run --rm -i` under the runner (ports published from server.properties and known mod configs at each start,
`stop` typed into stdin, a leftover container cleared, memory and CPU from `docker stats`); the service account joins
docker-users and docker-users gets Modify on the folder; Hyper-V firewall rules for WSL's mirrored networking. Found on
the Superman test and fixed: the port check took the server's own published ports for another program's (moved
rcon.port while it ran), and deleting a server left its docker-users entry and Hyper-V rule. Bedrock and Podman not
offered on Windows. **!422:** the panel image without host networking (servers join the panel's network and publish
their game ports; RCON over the network; sleep mode refused there), `compose.ports.yaml`. **!423:** itzg env-locked
properties greyed and refused (409), cgroup v1/v2 usage fallback for managed containers. **!424:** RCON `stop` before
the container stops (Linux units' `stop-unit`, image `_stop_game`), `TimeoutStopSec` 255.

### 1.42.0: Bedrock servers in Docker or Podman containers *(22 Dec 2026)*

**!418:** Run as (New server → Advanced options, Maintenance) offers Docker and Podman for Bedrock on Linux panels.
The folder's own `bedrock_server` runs in the newest pinned Temurin image (Ubuntu with glibc and CA certificates;
its Java unused) as the minecraft account, stdin open, `LD_LIBRARY_PATH=.`. No RCON, so the unit runs `screen`
around the container (`docker start -ai`, `podman run -i`) in root's session; `console.send()` types into root's
session when there is one. The unit's ExecStop types `stop`, waits up to 75 s, then stops the container (Podman:
`stop --ignore`, its `--rm` container is gone by then; Podman Bedrock units are `Type=simple` with
`--log-driver none`). Switching back to a service gives the folder back to the minecraft account; moves keep the
container when the new machine has the runtime and `screen`. `CLUSTER_API` 16 gates nodes. Run as moved above
Software in Advanced options. The panel image still makes Java servers only; x86-64 only (Mojang). Tested:
`tests/test_bedrock_containers.py`, `packaging/test/test-bedrock-containers.sh` 12/12 Docker and Podman with a
stand-in, and real BDS 1.26.71.1 on Superman (Docker and Podman: console, Stop, restart saves, Xbox sign-in).

### 1.41.3: AI assistant skill, issue forms, UPnP access list message *(20 Dec 2026)*

**!414:** miniupnpd answers 718 (ConflictInMappingEntry) both for a taken port and when its access list leaves the
machine out. `core/routerfwd.py` counts the 718 answers on ports the router's own list shows free; when every port
tried was refused that way it returns `ACCESS_LIST` (pfSense: Services > UPnP IGD & PCP). Found on Quentin's Mac
panel (10.0.0.214 missing from pfSense's list). **!415:** `packaging/ai-skill/redstonepanel/` (SKILL.md + setup
playbook, diagnostics, reporting issues; `{{VERSION}}` stamped) built by `packaging/build-ai-skill.py` into
`dist/redstonepanel-ai-skill.zip` with the guide's Markdown and the wiki overview pages; a fixed name so
`releases/latest/download/redstonepanel-ai-skill.zip` works. The GitLab release job and GitHub `release.yml` attach
it. `.github/ISSUE_TEMPLATE` bug and feature forms (their field ids are the skill's prefill keys; tests keep them in
step). The skill shows the person the issue text and gets a yes before posting; security goes to a private advisory.

### 1.41.2: This machine on your network, server list refreshes itself *(18 Dec 2026)*

**!406:** a panel in Docker Desktop (Mac) or on a NAS sees only Docker's network (192.168.65.x, no gateway).
`core/portforward.py` keeps `machine_ip` and `router_ip` (typed on the Ports page, PUT
`/api/port-forwarding/machine`, private IPv4 only); `primary_ip()`, `lan_ips()` and `default_gateway()` use
them, so UPnP is asked at the router's own address (unicast) for a forward to this machine. The card shows
only when `paths.CONTAINER`; the master notes a Docker node without them. Inside ports stay native per
machine; only the router's outside port is made unique (Quentin's design). Not yet tested against a real
router from a Mac. **!411:** `static/js/app.js` refreshes the sidebar list every 15 s while the tab is
visible, from the master's 10-second node cache (not `fresh=1`), redrawing only on change and dropping a
background answer older than a `loadServers()`; tests in `tests/js/server-list.test.js`.

### 1.41.1: Update now in Docker, New server follows Where, RCON from the start *(18 Dec 2026)*

Found by Quentin on his own panel after 1.41.0. **!404** (Quentin chose one-click over Watchtower or the pull command): `core/platform/container/imageupdate.py`, GitHub releases/latest for the newest version, a helper container from the new image recreates the panel from its inspect through Docker's API, with rollback. **!401:** `loadAdvancedRunAs` (static/js/app.js) clears
`deployContainers`, shows "checking…" on the Docker/Podman options and a Try again note when a node doesn't
answer; `loadFoundContainers` clears the list when the machine changes. **!402:** `deploy_server` writes
`enable-rcon`, `rcon.port` from `_free_rcon_port()` (after the game port, so it is skipped) and a random
password for every new Java server; before, a second Java server took 25575 too, and the first Live Chat
command moved the port and restarted it (Connection refused on Captain, minecraft-javap).

### 1.41.0: the panel in Docker, import and manage in place *(17 Dec 2026)*

As built (!395 panel image, !396 import, !397 manage in place; planned as 1.41, 1.42 and 1.43, released
together as 1.41.0 on Quentin's call, 17 Dec 2026). Details per part in [docker.md](docker.md) ("1.41 as
built", "1.42 as built", "1.43 as built"). **Panel image:** `RP_PLATFORM=container`, every server a sibling
container through the socket (docker CLI), one data volume, host network only, `volume-subpath` folders
(Engine 26+), the Mac socket filter (`core/sockfilter.py`), ghcr.io multi-arch on tags (`image.yml`).
**Import:** `core/dockerimport.py`, Containers found on New server, copy through a helper container in the
image, records in `containers/imported.json`. **Manage in place:** `core/takeover.py`, data bind-mounted
at the server folder by a mount unit, unit runs `docker|podman start -a ID`, runtime `adopted`, Undo.
`CLUSTER_API` 13, 14 and 15 all ship in 1.41.0. Tested in the cloud, on Superman (Docker 29.1 and Podman
4.9 in a systemd container: manage in place and Undo) and on a MacBook Pro (Apple silicon, Docker Desktop
4.103: image, import, the Mac Compose file). Found on the Mac test: Minecraft 1.21 saves on SIGTERM but logs
nothing while doing it (services too); idea: `stop` over RCON first so the console shows it.

#### The plan as proposed (kept for reference)

**Each server runs as a service (as today), a Docker container or a Podman container; the panel
itself can also run as a Docker image, which brings macOS and systems that can't take a .deb.**
Plan: [docker.md](docker.md).

**Why here.** Quentin, 15 and 16 Dec 2026: deploy Minecraft servers as systemd services or in Docker or
Podman, keep the panel native on Linux and Windows, and offer the panel in Docker for Mac. The two
goals are **more deployment platforms and server isolation**. It was under Not planned as "two
backends to maintain"; on a native Linux panel a container server is still a
`minecraft-<name>.service` unit, so there is one backend.

- **Groundwork:** a spike with real images under systemd (Docker and Podman, cgroup v2, stop while
  saving, OOM, `live-restore`), one `launch()` lookup replacing the ~39 `ExecStart` readers,
  and `run_as()` from the record. Services stay as they are; isolation is the container choice.
  *About a week.*
- **1.40, create (isolation):** **Run as: Service / Docker / Podman** on New server and on a
  server's Maintenance tab (Java, Linux panels): the same folder, downloads, mods and backups, with
  Java from an official image; map and installers run in the same image; **Install Docker** and
  **Install Podman** buttons so nobody needs a terminal. *About three and a half weeks.*
- **1.41, panel image (platforms):** an official amd64 and arm64 image that drives Docker through its
  socket, every server a container, host network on Linux; for macOS (Docker Desktop, OrbStack,
  Podman Desktop, behind a socket filter) and systems that can't take a .deb. A third platform side.
  *About four to five weeks.*
- **1.42, import:** Found on this computer lists Docker and Podman containers; **Import** copies one
  into a normal server and leaves the container stopped, never deleted. *About a week and a half.*
- **1.43, manage in place:** **Manage with RedstonePanel** runs an existing container from the panel,
  with Undo. The image keeps updating itself, so Update and Switch type stay off. *About three weeks.*

**How.** Docker units attach with `docker start -a` and stop with `docker stop` in the unit itself,
which waits for the save. Docker containers sit in a per-server slice so memory, CPU and limits keep
working; Podman runs inside the unit's own cgroup (`--sdnotify=conmon --cgroups=split`). No image,
mount or option is ever taken from a request. `docker.io` and `podman` are Suggests. `CLUSTER_API`
12 to 15, one per release. Flatpak is not planned (it sandboxes desktop apps; the panel is a root
service).

### 1.44: the panel in your language *(on main, ships in 1.44)*

Asked for by Quentin (26 Dec 2026). A language menu on the sign-in page and in the panel's corner,
Automatic by default (the browser's language), with Spanish, Portuguese (Brazil), German and
French first. The English text is the key, so the 12,000 lines of `app.js` stay as they are: a
small script translates whatever the panel draws. Join pages, the Community page, Discord messages
and the manual stay English for now. Design: [translations.md](translations.md).

Also on main for 1.44: Send invite for accounts with the Players permission (a per-server
route, 20 sends an hour), a Security card warning for privileged containers or ones with the
Docker or Podman socket, and a world map's web server moved off the panel's own port (squaremap
used 8080). End-to-end tests for Java in Docker and the world map now run in CI.

## Groundwork (do alongside, before promoting)

- **Tests for `core/manager.py`.** Deploy, import, remove, restore and port allocation run as
  root against `/opt`; cover them with a temp `SERVERS_ROOT` and a stubbed `systemctl`, and in
  the systemd test container.
- **Security review** of sign-in, import (archive unpacking) and anything that builds paths.
  Do it before 1.16.11 and 1.18, which add stored credentials for backup targets and an SFTP
  server; other panels had path-traversal and XSS advisories in 2026.
- ~~**Mobile pass**~~ on the dashboard, server list and console: *scheduled as 1.16.10
  (item 18 above).*
- ~~**README screenshots**~~ *(done with 1.15.0: a screenshot tour in the README, retaken by
  `packaging/screenshots/demo.sh`)*. A short GIF is still to do.
- ~~**`install.sh`**~~ *(done with 1.15.0: `install.sh` in the repository root, served from
  raw.githubusercontent.com; it checks the key's fingerprint)*.
- ~~**A wiki**~~ *(done with 1.15.0: `docs/wiki/`, published to the GitHub wiki by
  `.github/workflows/wiki.yml`)*. Each release adds its highlights to `Whats-New.md`.

## Proposed additions (suggested after 1.15, not scheduled)

A review of what people choosing a panel look for, against what RedstonePanel has. Each
fits the guiding rules. Suggested slots are only suggestions; nothing here moves the plan above
until it's agreed.

**Protect worlds (first, per the guiding rules)**

- ~~**Off-machine backups.**~~ *Scheduled: to another cluster node as 1.16.8 (item 16), to
  SSH/rsync or S3-compatible storage as 1.16.11 (item 19).*
- ~~**Automatic Bedrock updates.**~~ *Scheduled as 1.16.12 (item 20 above).*

**Security**

- ~~**Two-factor sign-in (TOTP).**~~ *Scheduled as 1.16.7 (item 15 above).*
- ~~**One-click sign-in from the Start menu**~~ (Quentin, 6 Dec 2026; *released in 1.38.8, Windows
  only*). The Windows Start menu's **RedstonePanel** opens the panel already signed in as the
  Windows account that clicked it, when that account may use the panel. A small helper gets a
  one-use, 2-minute ticket from the panel over a local named pipe, where Windows says who is
  asking; the browser redeems it only from loopback at a `localhost` address. Two-factor is still
  asked; on by default, with a switch under Sign-in. Plan, security and tests:
  [start-menu-sign-in.md](start-menu-sign-in.md).
- ~~**Reach the master panel through a Cloudflare Tunnel**~~ *(released in 1.29, set up by the
  panel with an API token; plan: [cloudflare-tunnel.md](cloudflare-tunnel.md))* (opt-in). Today a panel on the
  internet needs a port opened or forwarded to 8443 and a certificate (1.15.0). With
  `cloudflared`, the machine makes an outbound connection to Cloudflare, and the panel is
  served at a hostname like `panel.example.com` with Cloudflare's certificate. No inbound port
  is opened and the home IP address stays hidden. Suggested after 1.16.7, so admins have a
  second sign-in step before the panel is reachable from anywhere.
  - **Panel Settings → Connection → Cloudflare Tunnel:** paste the tunnel token from the
    Cloudflare dashboard. The panel writes a token-based `cloudflared` service pointing at
    `http://127.0.0.1:8080`, starts it, and shows the tunnel's state and public hostname on
    the dashboard. Turn off stops and removes the service. CLI: `redstonepanel tunnel on|off|status`.
  - **cloudflared isn't in Ubuntu's archive**, so it stays optional (a Suggests, not a
    Depends). The panel tells the admin how to install it from Cloudflare's apt repository
    and detects it; it doesn't download binaries itself.
  - **Security:** tunnel visitors must never count as the trusted LAN. The current check
    already refuses them, because `cloudflared` adds `X-Forwarded-For` and the Host is the
    public name; keep a test for it. Everything through the tunnel arrives from 127.0.0.1, so
    the sign-in rate limit and the activity log must use `Cf-Connecting-IP`, but only for
    requests from the local `cloudflared`. Suggest Cloudflare Access (an email or SSO check
    in front of the panel) in the setting's help text.
  - **The master only.** Nodes keep talking to the master over the cluster's own HTTPS.
    Players' game traffic doesn't go through the tunnel: a free Cloudflare Tunnel carries
    HTTP to the panel, not Minecraft's TCP/UDP, so game ports are unchanged.
  - *Size: about a week, mostly the service handling, the IP handling and the manual.*

**Getting started**

- ~~**First-run setup guide.**~~ *Scheduled as 1.16.1 (item 13 above).*

**Day-to-day management**

- ~~**Player actions:** kick, ban and unban with a ban list per server~~ *(shipped in
  1.16.2, item 14 above)*. Still proposed: on a cluster master, apply a whitelist change to
  several servers at once.
- **Send invite for helpers:** 1.36 built **Send invite** for admins only
  (`/api/settings/discord-access/send-invite`); its plan gave it to anyone with the Players
  permission on that server. A per-server route would close the gap.
- **Scheduled commands and announcements:** a list of commands per server on a schedule
  (`redstonepanel-command@.timer`), for messages, `save-all` or event toggles.
- ~~**Version update alerts.**~~ *Scheduled with automatic Bedrock updates as 1.16.12 (item 20).*
- ~~**A world library: save, archive and reuse worlds.**~~ *Built as 1.31 (item 43 above).* Asked for by Quentin on 28 Nov 2026.
  Suggested slot: **1.31**, after 1.30's world Map tab. Today a world belongs to one server: its
  backups are pruned by that server's schedule, World & Maps can download or rename only the
  active world, and templates hold settings, not worlds. The library is one list of saved worlds
  per panel, kept apart from any server and never pruned.
  - **Save to library** on World & Maps: the active world (Java: the level folder and its
    `_nether` and `_the_end` folders when Paper or Spigot split them; Bedrock: `worlds/<name>`),
    taken safely while it runs the way backups are (`save-off` and `save-all flush`, Bedrock
    `save hold`), with a name and a note. Stored as `.tar.gz` with its SHA-256 and a manifest
    (edition, Minecraft version, loader, seed, size, source server, date) under
    `/var/backups/redstonepanel/library/` (the panel's data folder on Windows, through
    `core.platform`).
  - **Upload a world** (a `.zip`, `.tar.gz` or Bedrock `.mcworld`) into the library, unpacked with
    the same path checks as Import and refused without a `level.dat`. This replaces the upload
    half of the old World tools idea.
  - **Use a world:** *Load into server* (a stopped server of the same edition; a backup first; the
    old world is kept in the library; refused when the world is from a newer Minecraft version
    than the server, since downgrades aren't planned) and *New server from world* (New server →
    Advanced options → World). *Switch world* on a server does both in one step, for seasonal
    or event maps.
  - **Archive:** removing a server offers *Keep the world in the library* besides keeping the
    whole folder. Library worlds can be downloaded, renamed, noted and deleted, and copied to
    1.16.11's backup storage (SSH or S3) for keeping off the machine.
  - **Clusters:** the master lists every member's library and copies a world between members over
    the same streamed, checked transfer moves use (no shared library, like accounts).
  - **Who:** admins only, since a library world can go into any server. The dashboard's disk card
    shows the library's size.
  - **Not included:** converting between Java and Bedrock and downgrading worlds (both under Not
    planned). Still proposed separately: a new world with a seed and Chunky pre-generation from a
    button.
  - *Size: about a week and a half. No new dependencies; Linux and Windows.*

**More servers and machines**

- ~~**Modrinth modpacks (`.mrpack`)** and **Forge/NeoForge**~~ *Scheduled as 1.20 (item 25),
  with Quilt, Purpur and CurseForge server packs by upload.*
- ~~**Per-server resource limits.**~~ *Scheduled with 1.17's Memory setting (item 21).*
- ~~**SFTP access.**~~ *Not in the first review; scheduled with per-server permissions as 1.18
  (item 23).*
- ~~**Ubuntu 26.04 and 26.10, Debian 13 and ARM64 (Raspberry Pi)** for Java servers.~~ *Scheduled as
  1.16.9 (item 17 above).*
- **Windows on ARM.** The Windows version is x86-64 only; 1.21 to 1.24 said it comes later.

**For players**

- ~~**A read-only status page**~~ *(built as the join pages, 1.21.5)*.
- ~~**A server list in Discord, kept up to date by the panel.**~~ *(released as 1.32, item 44)* Asked for by Quentin on 29 Nov 2026
  ("Can the servers channel auto create based on the servers that have join pages?"). Suggested
  slot: **1.32**, after 1.31's world library. The 1.27 bot keeps a **#servers** channel with one
  message per server that has a join page: name, version, status and players, address, a
  **Join page** link and a **Start** button, added, edited and removed as join pages and servers
  change. It respects 1.28's join page access: pages everyone may see go in #servers, pages for
  some Discord roles go in a channel only those roles can open (for example #servers-moderator),
  and pages only panel accounts see aren't listed. Button presses are checked against the
  presser's own roles and share `/start`'s limits; `/servers` answers privately with what that
  person may see. With Whitelist by Discord, each message has a **Register** button: a Member types
  their Java name or Bedrock gamertag and is whitelisted on that server, one name per Discord
  account per server (a different name on each server is fine; the 1.28 panel-wide name still
  covers servers without one). A **Discord access** section decides which roles open each
  server, with or without join pages: a **Member** role that opens every server, **groups** whose
  role opens several servers (for example Ages 10-16 and Adults), a **role per server**
  (minecraft-java), or a mix; roles are picked from a list or made by the panel. Each listed
  server gets its own channel visible to those roles, and the whitelist rules, invites and (when
  asked) join pages follow. Messages are edited in place (no notifications), only when
  something changed.
  On a cluster the master lists every node's servers. Plan:
  [discord-server-list.md](discord-server-list.md). *Size: about three weeks. No new
  dependencies; Linux and Windows.*
- ~~**Minecraft chat in Discord, and server commands from Discord**~~ *(released as 1.34 and
  1.35)* (Quentin, 30 Nov 2026): a
  per-server chat channel, one way or both ways, through the panel's own bot (Java log and RCON,
  Bedrock with the chat relay pack, Linux and Windows), and an allowlisted `/mc` command (game
  rules, game modes, kick, whitelist, op) checked against linked panel accounts and Discord role
  rows, with op off by default and every command logged. Suggested 1.34 (chat) and 1.35
  (commands). Plan: [discord-chat-bridge.md](discord-chat-bridge.md).

**Docs and reach**

- A short GIF for the README. ~~A GitHub Pages site~~ *(done: the website at
  redstonepanel.cielocloud.org is `docs/index.html`, with demo videos)*.
- **One features list** for people choosing a panel: [Features](../wiki/Features.md) (26 Dec
  2026), kept up to date with each release alongside this plan.

## Later (only when asked for)

- A CurseForge browser in the panel, with each admin's own API key (see 1.20 for why it isn't
  planned yet; CurseForge server packs can be uploaded from 1.20).
- Adopting a node over SSH (fleet.md phase 4). Finding panels on the LAN shipped in 1.16.13.
- Velocity proxy support, for people running a network across nodes.
- More languages, once someone offers to check one (1.44 brings Spanish, Portuguese, German and
  French; [translating](https://github.com/qrussell/redstonepanel/blob/main/docs/maintainers/translating.md)).

## Not planned

| Idea | Why not |
| --- | --- |
| Docker or Podman as a requirement, Compose editing, images of your choice | Containers stay optional ([docker.md](docker.md)). Choosing images or options is root on the machine, and Portainer already does it. |
| Flatpak | Flatpak sandboxes desktop apps; the panel is a root service. The panel image covers systems where Flatpak is the usual way to install. |
| SPA framework rewrite | The UI is already one page with JavaScript; weeks of work for no visible gain. |
| Load balancing / auto-migration | A Minecraft server is one stateful process; there's nothing to balance. "Move server to node" covers the real need. |
| Converting worlds between Java and Bedrock | Different world formats; converters lose blocks, entities and redstone behaviour, and a bad conversion looks fine until players find the damage. Geyser and Floodgate (one click in the catalog) let Bedrock players join Java servers instead. |
| Downgrading a world to an older Minecraft version | Minecraft doesn't support it and worlds break in subtle ways. 1.19's "Roll back the last update" restores the backup from before the update, with its server software. |
| White-label / multi-tenant hosting | A business, not a feature: tenant isolation, billing and support for other people's customers. |
| Founders badges, premium tiers, bug bounties | An MIT project with no paid tier and no budget. |
