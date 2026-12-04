# Server maintenance: what to do, how often, and why

A routine for keeping Minecraft servers healthy, and what each setting is for, so you can decide
when to change it. The panel does much of this by itself (schedules, alerts, crash fixes); this page
says what to turn on and what to look at yourself.

**Contents**

1. [A routine you can follow](#1-a-routine-you-can-follow)
2. [The settings, and why you might change them](#2-the-settings-and-why-you-might-change-them)
3. [Backups](#3-backups)
4. [Updates](#4-updates)
5. [Restarts](#5-restarts)
6. [Memory, CPU and lag](#6-memory-cpu-and-lag)
7. [Disk space and world size](#7-disk-space-and-world-size)
8. [Logs and crashes](#8-logs-and-crashes)
9. [Players](#9-players)
10. [Security](#10-security)
11. [Maintenance when you have several machines](#11-maintenance-when-you-have-several-machines)

---

## 1. A routine you can follow

| How often | What | Where |
| --- | --- | --- |
| Always on | Automatic backups, crash and backup-failed alerts, **Needs attention** | **Backups**, **Panel Settings → Notifications**, dashboard |
| Daily | Glance at the dashboard: anything red or in **Needs attention**? | Dashboard |
| Weekly | Look at **Performance** (lag, memory), the **Last crash** card, free disk | Server **Overview** |
| Weekly | Check the newest backup exists, and its size looks right | **Backups** |
| Monthly | Update servers, mods and the panel; then restart when nobody plays | **Maintenance**, **Mods** |
| Monthly | Try a restore into a test server | **Backups**, **New Server** |
| Every few months | Review operators, whitelist, accounts and two-factor | **Whitelist & Access**, **Users** |
| After any router or machine change | **Port forwarding → Port check** | Port forwarding |

## 2. The settings, and why you might change them

Open a server → **Configuration → Visual Editor**. It shows every line of the server's
`server.properties`, so the list is whatever your Minecraft version writes there. Filter by name,
**Save Changes**, then **Restart**. Defaults are fine to start; change one when you have the reason
below. Names marked *(Java)* or *(Bedrock)* exist only on that edition; a setting you can't find isn't
in that server's file (Raw Text can add a line).

### Game rules

| Setting | Why you might change it |
| --- | --- |
| `motd` (Java) / `server-name` (Bedrock) | What players see in their server list. Make it say who the server is for. |
| `gamemode` | A creative-build server wants `creative`; survival is the default. |
| `force-gamemode` | Resets players to the default mode each time they join, so a visiting op's creative mode doesn't stick. |
| `difficulty` | `peaceful` for young players, `hard` for a challenge. |
| `pvp` (Java) | Turn off on a friendly server so players can't hurt each other. |
| `hardcore` (Java) | One life; use only on purpose and with a backup. |
| `spawn-protection` (Java) | Radius around spawn only ops may change. Raise on public servers, `0` on private ones. |
| `allow-flight` (Java) | Needed by some mods and plugins that let people fly; otherwise players get kicked for "flying". |
| `allow-cheats` (Bedrock) | Lets operators use commands and cheats in this world. |
| `level-seed`, `level-name` | The world's seed and folder name. Set the seed before the first world is made; changing `level-name` later loads a different (new) world. |

### Players and access

| Setting | Why you might change it |
| --- | --- |
| `white-list` (Java) / `allow-list` (Bedrock) | **Keep on** for anything players can reach from the internet, so strangers can't join. If it's on and the list is empty, nobody can join (on Bedrock the error looks like a closed port). |
| `max-players` | A cap that matches your machine and network. Too high lets a crowd lag everyone. |
| `online-mode` | Checks players' accounts. Keep it on. Turning it off lets anyone join as an operator's name; only use it behind a proxy that checks for you. |
| `enforce-secure-profile` (Java) | Chat signing; some setups (proxies, Geyser) turn it off. |
| `default-player-permission-level` (Bedrock) | What new players may do: `visitor`, `member` or `operator`. Keep `member`. |
| `op-permission-level` (Java) | What operators can do. Leave unless you know. |

### Performance and size

| Setting | Why you might change it |
| --- | --- |
| `view-distance` | How many chunks players see (Bedrock calls the loaded area `tick-distance` too). The largest cost on a busy server: lower it first when lagging. |
| `simulation-distance` (Java) / `tick-distance` (Bedrock) | How far entities and crops tick. Lowering it saves CPU without changing what players see. |
| `max-tick-time` (Java) | How long a tick may take before the server's watchdog stops it. Raise on a slow disk, or leave. |
| `network-compression-threshold` (Java) / `compression-threshold` (Bedrock) | Smaller packets cost CPU; lower for slow connections, raise on a fast LAN. |
| `entity-broadcast-range-percentage` (Java) | Lower to send less entity data to far-away players. |
| `max-world-size` (Java) | A hard world border, to stop exploring growing the world without end. |
| `sync-chunk-writes` (Java) | Off speeds up saving but risks more loss in a crash. Leave on. |

### Network

| Setting | Why you might change it |
| --- | --- |
| `server-port` (and `server-portv6` on Bedrock) | Change only for a clash (two servers, another program). The panel's **Port check** can move it for you. |
| `server-udp-ports` (Bedrock) | Each Bedrock server needs its own UDP gameplay port. Forward the outside port the same as inside. Behind pfSense or OPNsense it carries your public address too. |
| `enable-rcon`, `rcon.port`, `rcon.password` (Java) | The panel uses RCON for Live Chat, backups and warnings. Leave on, keep the port closed to the internet. |
| `enable-query`, `query.port` (Java) | Only for server-list sites. Off otherwise. |
| `server-ip` (Java) | Leave empty. Setting it binds to one network card and breaks others. |
| `enable-status` (Java) | Off hides the server from list pings; players then can't see it online. |

## 3. Backups

**Why:** a backup is the only thing that gets a world back after a bad update, a griefer, a
corrupted chunk or a lost disk.

1. **Backups → Automatic backups.** Daily is a good default; hourly for a busy server.
2. **Keep** a number you can afford: seven dailies is a week. **Also delete them after** N days
   caps age. The newest backup is never deleted.
3. **Keep a copy somewhere else**: on a cluster, **Also keep a copy on** another machine; or **Backup
   storage** for an SSH server or S3-compatible storage. A backup on the same disk doesn't survive that
   disk.
4. **Turn on the Backup failed alert** (**Panel Settings → Notifications**).
5. **Check that it restores.** Once a week the panel opens each server's newest backup and checks that a
   restore would work: the file reads to the end, it holds the world, and the world's `level.dat` is
   readable. The result is on the **Backups** tab (press **Check the newest backup now** for an
   immediate check), and a failure appears under Needs attention. It doesn't replace trying a real
   restore into a new test server now and then: that also proves the world loads.
6. **Before risky changes** (a version update, a mod update, a world edit) press **Back up now**.

Restore replaces the world and saves the old one first as **Before restore**, so you can undo it.

## 4. Updates

**Why:** security fixes, bug fixes and new versions players expect.

- **The panel**: `sudo apt update && sudo apt upgrade` (Linux), **Update now** on the dashboard
  (Windows). Servers keep running; restart each one when nobody plays.
- **Minecraft**: **Maintenance → Update**. The panel backs up first. Players' clients must match the
  version, so announce it. A Java world made by a newer version can't be restored on an older server.
- **Roll back** the last update from **Maintenance** if it broke something.
- **Rolling back the panel itself:** the panel's own data and the servers are not touched by an
  update, so rolling back means installing the older version again. On Linux, `sudo apt install
  redstonepanel=<older version>` (see versions with `apt list -a redstonepanel`), or download the older `.deb`
  from the [releases](https://github.com/qrussell/redstonepanel/releases) and `sudo apt install
  ./redstonepanel_<version>_all.deb`. On Windows, run the older version's `.msi` over the new one.
  Servers keep running during either. Run `redstonepanel doctor` afterwards to confirm the version and
  that nothing needs attention.
- **Asking for help:** run `redstonepanel doctor` and paste its output; it holds versions, disk,
  services, each server's state and what needs attention, and no passwords or tokens.
- **Bedrock**: choose **Update alerts and automatic Bedrock updates** if you want it to follow the newest
  version by itself (with a backup and a rollback). Bedrock clients update fast and refuse an old server.
- **Mods and plugins**: **Mods / Plugins → Updates**. A backup is taken first (**Before mod changes**).
  Update mods together with the Minecraft version; read each mod's notes first.
- **Java**: the panel picks one that fits; **Maintenance → Java versions** shows it.

## 5. Restarts

**Why:** a nightly restart clears slow memory growth and picks up changes.

- **Maintenance → Scheduled Restarts**: daily at a quiet hour, with a 5-minute warning to players
  (Java: needs RCON, set up by opening **Live Chat** once).
- **Sleep mode** stops a server nobody plays on and starts it again when someone joins; it saves memory
  on a shared machine.
- **Start at boot**: tick it for servers that must come back after a power cut; untick for ones you start
  by hand.
- **Restart now** after changing configuration or the panel's own updates.

## 6. Memory, CPU and lag

**Why:** a server with too little memory crashes or stutters; too much starves the machine.

1. Open **Overview → Performance**. **Tick health (TPS)** should read *Smooth* (19+). *Lagging* is
   under 15.
2. If it lags: lower `simulation-distance`, then `view-distance`; check **Suggestions** (the panel names
   what it measured and where to change it). Use **spark** (a Paper plugin) to see which plugin or
   area costs the most.
3. **Heap size** (**Maintenance → Memory and limits**): enough for the world and mods, never more
   than the machine can spare (leave 1 GB for the system). A modpack needs far more than Vanilla.
4. **CPU and hard memory limits**: set them when several servers share a machine so one can't take it
   all.
5. After changing, watch **Performance → History** for a day.

## 7. Disk space and world size

**Why:** a full disk stops servers, backups and the panel.

- Check free space on the dashboard; the panel warns when it's low.
- **Worlds** grow as players explore. Set a **world border** (`max-world-size` or the in-game border)
  and pre-generate it with **Chunky** instead of letting exploring generate chunks at peak times.
- **Logs**: a `logs` folder over 1 GB gets a suggestion. Old logs are safe to delete from **Files**.
- **Old backups** are pruned by your **Keep** setting; manual backups stay until you delete them.
- **World library** keeps spare worlds off the live servers; remove ones you don't need.
- **Moving a server** to a machine with more space is a click on a cluster (**Move…**).
- To shrink a world, restore a backup to a test server and trim it with a tool such as MCA Selector,
  then compare before swapping.

## 8. Logs and crashes

**Why:** when something breaks, the log says why.

- **Overview → Last crash** explains a crash in plain words when it recognises the cause (a port taken,
  out of memory, a bad mod) and offers the fix.
- **Live Chat** and **Console** show the server's output live; **Files → logs/latest.log** is the log.
- The panel's own log is `/var/log/redstonepanel/panel.log` (on Windows, in the panel's data folder).
  Lines say who did what: `[MODS] alex installed …`, `[BACKUP]`, `[CLUSTER]`.
- On Linux the service log is `journalctl -u minecraft-NAME -n 100`.
- A server that keeps restarting: read the first error in the log after it starts, not the last.

## 9. Players

**Why:** knowing who can join and who did what keeps a community calm.

- **Whitelist & Access** shows who's online, the whitelist, **Turned away in the last 7 days** (new
  players who need approving), the ban list (Java) and the access log for 90 days.
- **Kick** removes someone for now; **Ban** keeps them out until **Unban**. Bedrock has no ban list: use
  the allowlist.
- **Player Roles**: give operator to few people and only those you trust; review the list quarterly.
- **Users**: give helpers a panel account with only the servers and actions they need (a **Moderator**
  preset exists), never admin.
- Whitelist by Discord can keep whitelists in step with Discord roles ([Discord setup guide](discord-setup-guide.md)).

## 10. Security

**Why:** the panel runs as root and servers face the internet.

- Keep the whitelist on, **online-mode** on, and **RCON** closed to the internet.
- Read the **Security** card on each server's Overview. **Fix** buttons are one click; **Accept risk**
  silences a warning on purpose.
- Turn on **two-factor sign-in** for admins and **Require two-factor for admins**.
- Don't forward the panel's port: use a VPN or a Cloudflare Tunnel.
- Keep the panel and Minecraft updated; restart servers after panel updates.

## 11. Maintenance when you have several machines

- Keep **every panel on the same version**; update the master, then each node.
- Back up the cluster (**Nightly backups**) and download one now and then.
- **Backup copies on another member** protect against losing a machine.
- Check the **Cluster** page for each member's version, free disk and whether it's reachable.
- Check **Port forwarding → Port check** on the master: it covers every node.

---

**Related:** [Quick start](quick-start.md) · [User Manual → Backups](../09-backups.md#9-backups) ·
[Performance](../05-overview.md#performance) · [Troubleshooting](../20-troubleshooting.md#20-troubleshooting)
