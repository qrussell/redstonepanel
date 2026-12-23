[← Guide home](README.md) · [‹ 7. Configuration, player roles and the whitelist](07-configuration-and-whitelist.md) · [9. Backups ›](09-backups.md)

# 8. Maintenance: templates, export, update, uninstall

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/maintenance.png"><img src="images/maintenance.png" alt="Maintenance tab"></picture>

## Start at boot

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/start-at-boot.png"><img src="images/start-at-boot.png" alt="The Start at boot switch on the Maintenance tab"></picture>

At the top of the tab. Ticked (the default), the server starts by itself whenever the machine
starts. Untick it for a server you only play now and then: after a reboot it stays stopped until
someone clicks **Start**. Nothing else changes: **Start**, **Stop**, **Restart**, scheduled
restarts and restarts after a crash work as before, and unticking it doesn't stop a server
that's running.

- On Linux it enables or disables the server's systemd service; on Windows it sets the service
  to start **Automatic** or **Manual**.
- The choice is kept when you restore the server, reinstall the panel or move the server to
  another cluster member.
- Helpers need the **Settings** permission for that server to change it.
- From a prompt: `sudo redstonepanel boot minecraft-NAME off` (or `on`).
- With [Sleep mode](#sleep-mode) on, the machine never starts the server by itself; this switch
  then says what happens after a reboot: ticked, the server goes to sleep (and starts when a
  player joins); unticked, it stays stopped.

## Sleep mode

*(1.26)* Under **Start at boot**. A server nobody is playing on stops by itself, and starts
again when someone tries to join. It saves memory and CPU on a machine that holds several
servers, without anyone having to open the panel to start one.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/sleep-mode.png"><img src="images/sleep-mode.png" alt="The Sleep Mode card on the Maintenance tab"></picture>

Tick **Sleep when nobody is playing** and choose how long the server may sit empty (15 minutes
unless you change it, from 1 minute to a day). After that time with nobody on, the panel stops
the server and listens on its game port itself. The server is then **asleep**: a blue moon ☾
next to it in the server list, the Dashboard and the Cluster page.

- **Java:** Minecraft's server list shows the server's message of the day with **Sleeping: join
  to start it**, its icon and 0 players. Joining starts it, and the player sees "The server was
  asleep and is starting up for you. Join again in about 30 seconds" (about a minute for a
  modded server). Players the whitelist or ban list would turn away are told so, and don't wake
  it.
- **Bedrock over RakNet** (`transport=raknet`): the server list shows it as sleeping; the first
  try to join starts it, and the player joins again once it runs.
- **Bedrock over NetherNet** (the default since Bedrock 1.26.50): there is no server list answer
  to give, so the server shows as offline in the **Servers** tab (looking at it doesn't start
  it). Pressing **Join** starts it; the player joins again once it runs.

What else to know:

- **Stop means stopped.** Pressing **Stop** on a running or sleeping server stops it for good:
  it doesn't wake when someone joins until you **Start** it, or press **☾ Sleep now**, which
  puts it to sleep straight away.
- **At boot** the machine never starts a server with sleep mode on. After a reboot it goes to
  sleep if [Start at boot](#start-at-boot) is ticked, and stays stopped if not.
- A server never goes to sleep during a backup, a move or a type change. The panel counts
  players with the same server list ping Minecraft uses (Java and RakNet Bedrock) or from the
  player log (NetherNet Bedrock); if the server doesn't answer, it isn't counted as empty.
- The panel itself must run for a server to wake: while the panel is stopped or updating, a
  sleeping server stays asleep. The **Port check** knows the panel holds the port for the
  sleeping server and doesn't report it.
- Notifications: a server going to sleep sends **Server stopped** (if you turned that on) with
  "went to sleep"; waking sends **Server started**.
- In a cluster each node puts its own servers to sleep and wakes them; the master shows them
  asleep. A move keeps the setting. Not available for a Bedrock server that Phantom forwards to
  (not tested yet), and not tested behind Velocity or BungeeCord.
- Helpers need the **Settings** permission to change it and **Power** for **Sleep now**. From a
  prompt: `sudo redstonepanel sleep minecraft-NAME on 30` (or `off`).

## Templates, export, update and uninstall

- **Save as Template**: saves this server's properties and permissions as a reusable
  template.
- **Apply Template**: overwrites this server's settings with a template, keeping its ports.
  Restart afterwards.
- **Export Server → Download .zip**: the whole server folder as a zip, to move it to another
  machine. Import it there with **➕ New Server → Import**.
- **Update Server → Check & Update**: for Java, choose **Newest** or a Minecraft version (the
  server keeps its type: a Paper server gets the newest Paper build of that version). Older
  versions than the server's own aren't offered, because a world can't go back. The new jar is
  downloaded before the server is stopped, so a failed download changes nothing. Then it stops
  the server, installs the download and starts it again. Your world, settings, ports,
  operators and allowlist are kept. With **Back up first** ticked (it is, unless you untick
  it), a Java server gets a "Before update" backup while it is stopped, and **Roll back the
  last update** appears under the button afterwards: see
  [Rolling back an update](#rolling-back-an-update). Bedrock servers always update to the newest release,
  the same safe way as [automatic updates](#update-alerts-and-automatic-bedrock-updates): a
  "Before update" backup first, and the old version put back if the new one doesn't start.
  A Forge or NeoForge server runs its installer again for the new version, in a separate
  folder, and only swaps the result in when it worked. A server made from a modpack is updated
  with its pack instead: see [Modpack](#modpack) below.
  On Fabric, Quilt, Paper and Purpur servers, moving to a newer Minecraft version first lists the mods or
  plugins that have no build for it yet on Modrinth or Hangar (and any it couldn't check),
  so you can wait rather than update into a server that won't start. If the new version
  needs a Java that isn't installed, you're asked to install it first.
- **Server type** (Java servers): change Vanilla, Paper, Purpur, Fabric, Quilt, NeoForge or
  Forge to another type and keep the world. See [Changing a server's type](#changing-a-servers-type) below.
- **Java** (admins, Java servers): which Java the server runs on and which it needs. Choose
  another installed Java that's new enough and click **Use**; a running server restarts.
- **Memory and limits**: see below.
- **Modpack** (servers made from a modpack): see below.

## Modpack

A server made from a modpack has a **Modpack** card on **Maintenance** with the pack's name,
version, server type and Minecraft version.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/modpack-card.png"><img src="images/modpack-card.png" alt="Modpack card on the Maintenance tab"></picture>

- **Check for a newer version** (Modrinth packs) asks Modrinth for a newer version of the pack
  for this server's type and Minecraft version or newer. Pick one and click **Update the
  pack**.
- **Upload a newer version** takes a newer `.mrpack` or server pack `.zip`.

An update downloads and checks everything first, so a failed download changes nothing. Then
the server is backed up (**Before mod changes** on the **Backups** tab; untick **Back up the server first** to
skip it), stopped, moved to the pack's new server type version if that changed, and started
again. The mods the old pack version installed and the new one doesn't have are removed. The
world, `server.properties`, the whitelist, operators and bans, and any mods you added yourself
are kept. Config files the pack ships are replaced with the pack's new ones.

The panel doesn't show **Update available** for the server software of a modpack server,
because the pack decides which version it runs on. Which pack a server came from is kept in
`.redstonepanel-modpack.json` in its folder.

## Changing a server's type

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/server-type.png"><img src="images/server-type.png" alt="Server type on the Maintenance tab"></picture>

A server that started on Vanilla can become Paper or Purpur (for plugins) or Fabric, Quilt,
NeoForge or Forge (for mods), and any type can become any other, without making a new server. The world, port, settings, operators,
whitelist, bans, backups and restart schedules stay as they are. Only admins can do it, and
only for Java servers: Bedrock has one type. A server made from a modpack keeps the type its
pack needs.

1. On **Maintenance → Server type**, click **Change to Paper…** (or another type).
2. Read the preview. Nothing has changed yet.
3. Click **Change to Paper**. The card shows each step; you can leave the page.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/change-type-preview.png"><img src="images/change-type-preview.png" alt="Preview of a type change"></picture>

**What the preview tells you**

- **Server software**: the build that will be downloaded and the Java it runs on. You can
  choose a newer Minecraft version at the same time, never an older one. If the new type has
  no build for your version yet (Paper is often a few days behind a new release), it lists
  the versions it has.
- **World**: before Minecraft 26.1, Paper kept the Nether and the End in their own folders
  (`world_nether`, `world_the_end`) and Vanilla and Fabric keep them inside `world`. Paper
  moves them out by itself; when a server leaves Paper, the panel moves them back in. From
  26.1 every type uses the same folders, but Paper keeps the world's game rules, weather and
  world generation settings with each dimension; when a server leaves Paper, the panel moves
  those files back to where Vanilla and Fabric look for them. The preview lists every move.
- **Mods and plugins**: a mod can't run as a plugin, or the other way round. The folder the
  new type can't load is renamed (`mods` to `mods.off`, `plugins` to `plugins.off`) and comes
  back if you return to that type. The same happens between mod loaders that can't load each
  other's mods (Fabric and NeoForge, for example). Two pairs keep everything in place: Purpur
  runs Paper's plugins and keeps the world the way Paper does, and Quilt runs Fabric's mods.
  Where the same Modrinth project also has a build for the
  new type (LuckPerms, Chunky, Geyser and many others), it's ticked for install. Their
  settings and saved data aren't carried over.
- **Safety**: how much room the backup needs.

**Mods that add things to the world.** If a Fabric, Quilt, NeoForge or Forge server has mods that add blocks, items,
mobs, dimensions or world generation, those things disappear from the world when a type
without them opens it. The preview names each such mod, and you have to type the server's
name to go ahead. Mods that only run on the server (Lithium, FerriteCore, spark) are safe to
drop.

**What happens when you confirm**

1. The new server software is downloaded first. If that fails, nothing has changed.
2. The server stops and a **Before type change** backup is taken, always.
3. The software is swapped (the old `server.jar` is kept as `server.jar.previous`), the world
   and add-on folders move, and the chosen mods or plugins are installed. Quilt, NeoForge and
   Forge are more than one file, so nothing of theirs is kept: putting one of them back runs
   its installer again for the same build, which needs the internet.
4. The server starts, and the panel waits up to 5 minutes for it to say it's ready. A server
   that was stopped before is stopped again afterwards.
5. If it doesn't start, the old type, its add-ons and the world from the backup are put back
   by themselves, the old server is started, and the card shows why (the log lines, and what
   the panel recognises from [crash explanations](05-overview.md#last-crash)).

**Undo type change** stays on the card until the next change or update. It puts the old
type and the world *from before the change* back. What was built since then is saved as a
"Before restore" backup, but isn't in the world any more, because the old type may not be
able to open it. Undo isn't offered once its backup has been deleted.

Each change is in the activity log with who did it, and the **Server type changed**
notification can be sent to your webhook.

## Rolling back an update

Updating a Java server with **Back up first** ticked keeps the old `server.jar` and a "Before
update" backup (the newest three are kept). Until the next update or type change, **Roll back
the last update** under **Update Server** puts both back: the old version, and the world as
it was before the update. A world that a newer Minecraft version has opened can't be opened
by an older one, so what was built since the update is saved as a "Before restore" backup
and isn't in the world afterwards.

There is still no way to take a world to an older Minecraft version than it has been played
on; rolling back works only because the backup is from before the update.

## Memory and limits

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/memory-and-limits.png"><img src="images/memory-and-limits.png" alt="Memory and limits on the Maintenance tab"></picture>

Everyone can see these; only admins can change them.

- **Memory (Java heap)**: how much memory the server starts with (**To start**, `-Xms`) and may
  use at most (**At most**, `-Xmx`). Write sizes like `2G` or `1536M`. A new server gets 1 to 2 GB
  (512 MB to 1 GB on a machine with 3 GB or less). The panel refuses a size that, with the other
  *running* Java servers, would leave under 1 GB for the system (768 MB on a machine with 3 GB or
  less). A running server uses the new size after a restart: tick **Restart now if the memory
  changes**, or restart it later. The server keeps its Java, and updates, moves and restores keep
  the setting.
- **Hard memory limit** (systemd `MemoryMax=`): if the whole server process goes over it, systemd
  stops the server (and, as after any crash, starts it again 20 seconds later). It stops one
  runaway server from starving the others. **Automatic** is the heap plus half again (at least
  512 MB more), for what Java uses outside the heap; a custom size must be at least 256 MB more
  than the heap. Bedrock servers take a custom size.
- **CPU limit** (systemd `CPUQuota=`): the most CPU the server may use, in cores; `0` is no
  limit. Minecraft's main loop runs on one core, so a limit under 1 makes it lag.

Limits apply at once, without a restart, and are kept in a drop-in file
(`/etc/systemd/system/minecraft-NAME.service.d/redstonepanel-limits.conf`), so rewriting the
server's unit keeps them. Uninstalling a server removes the drop-in; restoring it puts it back.
Limits belong to the machine, so a server moved to another cluster member doesn't take them along.

## Update alerts and automatic Bedrock updates

Every 6 hours the panel looks for a newer Bedrock Dedicated Server, Minecraft release, Paper
or Purpur build, Fabric or Quilt loader, or Forge or NeoForge build for each server (never snapshots or pre-releases). When there is one,
the server shows **⬆** and the new version in the sidebar, on the dashboard, on its
**Overview** and under **Maintenance → Update Server**. **Check now** looks right away. With
[notifications](17-panel-settings.md#notifications) on, you get one **Update available** message per new version.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/update-alert.png"><img src="images/update-alert.png" alt="Update available on a Paper server"></picture>

Bedrock players' apps update themselves, and then can't join a server on the older version.
So a Bedrock server can update itself: tick **Update automatically** under **Maintenance →
Update Server** (it's off until you do).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/bedrock-auto-update.png"><img src="images/bedrock-auto-update.png" alt="Update automatically on a Bedrock server"></picture>

When a new release is out:

1. The new version is downloaded from minecraft.net and checked. If that fails, nothing else
   happens and the server keeps running.
2. Players see "Server updates to the new Minecraft version in 5 minutes" in chat, then again
   1 minute and 10 seconds before.
3. The server stops and is backed up (**Before update** on the **Backups** tab; the newest
   three are kept).
4. The new files go in. The server's `server.properties`, `permissions.json` and
   `allowlist.json` stay as they are, and so do its worlds and add-ons.
5. The server starts. When it says "Server started.", the update is done (**Bedrock server
   updated** notification).

If the new version doesn't finish starting within 3 minutes, the old files and the world from
the "Before update" backup go back, the server starts on the old version, and the failure
shows under **Needs attention** and as a **Server update failed** notification. A stopped
server is updated but stays stopped.

Java servers are never updated automatically, because a new version can break mods and
plugins: you get the alert and update with **Check & Update** when you're ready. Bedrock
can't run on ARM64 machines such as a Raspberry Pi, so there is nothing to update there.

On a cluster, each member checks its own servers (also while its panel is stopped), and the
master shows the nodes' alerts. From the command line, `sudo redstonepanel check-updates` does
the same check and updates.

## Java versions

Each Minecraft version needs a particular Java: 26.1 and newer need Java 25, 1.20.5 to
1.21.11 Java 21, 1.18 to 1.20.4 Java 17, and older versions Java 8. Each server's systemd unit
names its own Java (`/usr/lib/jvm/java-21-openjdk-amd64/bin/java`), so servers needing
different versions run side by side, and the system's default `java` doesn't matter.

The panel offers the Java versions your system's package sources have. Ubuntu packages 8, 11,
17, 21 and 25 (newer releases also newer ones); Debian 13 and Raspberry Pi OS only 21 and 25.
When a Minecraft version needs a Java the system doesn't package, the line under **Minecraft
Version** says so and the panel offers the closest newer one instead: Java 17 for 1.17's
Java 16 on Ubuntu, or Java 21 for an old version's Java 8 on Debian, which some old versions
and modpacks don't start on. If the system has nothing new enough, it says so and installs
nothing.

- **Installing.** When you create, update or restore a Java server and the Java it needs isn't
  installed, the panel asks to install it (`openjdk-21-jre-headless`, for example) with apt,
  shows the progress in **🖥️ Console**, and then carries on. Servers that were waiting for
  that Java, such as an imported one that couldn't start, are moved onto it and started.
  You can also install one ahead of time from the dashboard: **Supporting services → Java →
  Install**. Only admins can install or remove Java.
- **Removing.** A Java that no server uses shows **Remove** on the dashboard, and the
  dashboard's **Needs attention** mentions it. The panel removes only the
  `openjdk-N-jre-headless` package, and refuses if apt would take anything else with it
  (a JDK you installed, for example); remove those yourself. Anything else on the machine that
  uses that Java stops working, so check before removing. A removed server that's restored
  later installs its Java again.
- **When the exact Java isn't installed**, a server runs on the closest newer one, which
  usually works. **Maintenance → Java** offers to install the exact one and switch to it.

Uninstalling and purging need an **admin**; other accounts, and visitors on a trusted local
network, don't see these two sections.

- **Uninstall (Keep World)**: removes the server's systemd service, so it leaves the panel.
  Its files stay in `/opt/minecraft-…` and its backups stay too, so it can be
  [restored](15-restore-a-removed-server.md#15-restore-a-removed-server).
- **Danger Zone → Purge Data**: removes the service and deletes the server's folder,
  world included. This can't be undone. Backups in `/var/backups/redstonepanel` are kept.

Both also remove the server's backup and restart timers, close its game ports in `ufw`, and
clear it from systemd's list of failed units. Failed units left behind by servers removed
with older versions are cleared the next time the dashboard loads.

## Run as

*(1.40, Java servers on Linux panels; Bedrock servers from 1.42; Java servers on Windows panels with Docker Desktop from 1.43)* Shows whether the server runs as a **service**, in a
**Docker container** or in a **Podman container**, and switches it: pick another option and press
**Switch**. The folder, world, mods and backups stay; a running server stops and starts again; you
can switch back at any time. A container server's Java comes with its image, so the **Java** card
shows that Java and offers no other. A Bedrock server keeps its own program in its folder either
way, and its console works the same. What each option means, and when to pick which:
[Choosing how a server runs](guides/choosing-how-a-server-runs.md).

## Removing RedstonePanel

Don't just uninstall the package (`apt remove`) or the Windows app. Game servers that are
running or start on their own would stay on the machine with nothing to manage them: on Linux
they keep starting at boot and holding their ports, with no backups, restarts or updates.

Use **Panel Settings → Remove RedstonePanel** (also linked from every server's **Maintenance**
tab), or `sudo redstonepanel uninstall` in a terminal. Both go through the same steps:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/remove-panel.png"><img src="images/remove-panel.png" alt="Panel Settings, Remove RedstonePanel: back up, then choose for each server"></picture>

1. **Back up every server** (one button; backups stay in `/var/backups/redstonepanel` after the
   panel is gone).
2. **Choose what happens to each server**, or one choice for all of them:
   - **Stop it, keep its files** (recommended): its service is stopped, turned off and removed;
     the world stays in its folder. Install the panel again and bring it back from **New server
     → Removed servers**.
   - **Keep it running without the panel** (Linux only): it stays an ordinary service. Stop it
     later with `sudo systemctl disable --now minecraft-NAME`.
   - **Delete it completely**: needs a backup from the last 24 hours and typing **DELETE**. Its
     backups stay unless you tick **Delete their backups too**.
3. **Remove the panel**: **Uninstall now** (Linux), or `sudo apt remove redstonepanel`
   (`purge` also deletes the panel's accounts and settings). On Windows: **Settings → Apps →
   RedstonePanel → Uninstall**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/remove-panel-steps.png"><img src="images/remove-panel-steps.png" alt="Typing DELETE, carrying out the choices and Uninstall now"></picture>

If someone runs `apt remove` without these steps, the panel still never stops a game server or
deletes a world: it turns off its own timers and services and prints every server left running
or starting at boot, with the command to stop it. Installing the panel again turns the left
servers' backup and restart schedules back on.

---

[← Guide home](README.md) · [‹ 7. Configuration, player roles and the whitelist](07-configuration-and-whitelist.md) · [9. Backups ›](09-backups.md)
