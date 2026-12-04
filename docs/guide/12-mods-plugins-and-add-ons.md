[← Guide home](README.md) · [‹ 11. Files](11-files.md) · [13. Console ›](13-console.md)

# 12. Mods, plugins and add-ons

Admins see a **Mods** tab on Fabric, Quilt, Forge and NeoForge servers, **Plugins** on Paper
and Purpur servers and **Add-ons** on Bedrock servers. Vanilla servers can't load mods or plugins, so they don't have one.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/mods.png"><img src="images/mods.png" alt="Mods tab on a Fabric server"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/plugins.png"><img src="images/plugins.png" alt="Plugins tab on a Paper server"></picture>

**Adding:** drag `.jar` files (Java servers) or `.mcpack` / `.mcaddon` files (Bedrock) onto
the tab, or click the box to choose them. Each one is checked before it's installed:

- A mod goes into `mods/`, a Paper or Bukkit/Spigot plugin into `plugins/`.
- A file that can't work on this server is refused with the reason: a mod for another loader
  (a Forge mod on a Fabric server, a Fabric mod on a NeoForge server), a plugin on a mod
  server, a mod on a Paper or Purpur server, a proxy (Velocity, BungeeCord) plugin, or a jar
  that isn't a mod or plugin at all. Quilt servers take Fabric mods too, and NeoForge servers
  take Forge mods up to Minecraft 1.20.4, where the two were still the same.
- A newer version of something already installed (same mod id, different file name) asks
  first and then replaces the old file, so the server never has two copies.
- The panel only reads each jar's description file; nothing in it is run.

**The list** shows each mod or plugin's name, version, authors and file, and warns when:

- it was made for a different Minecraft version than the server runs (from the mod's
  `fabric.mod.json`, `quilt.mod.json` or `mods.toml`, or the plugin's `api-version`);
- it needs another mod or plugin that isn't installed, for example *Needs fabric-api* (most
  Fabric mods need [Fabric API](https://modrinth.com/mod/fabric-api)).

**Disable** renames the file to `….jar.disabled`, which the server skips; **Enable** renames
it back. **Remove** deletes it. Changes apply when the server restarts; the tab offers
**Restart now**.

**Bedrock add-ons.** A `.mcpack` holds one pack, a `.mcaddon` usually a behavior pack and a
resource pack. Each pack is unpacked into `behavior_packs/` or `resource_packs/` and added to
the active world (`world_behavior_packs.json`, `world_resource_packs.json`), so it's on after
a restart. **Disable** takes a pack out of the world and keeps its files; **Remove** deletes
it. Players download resource packs only if they accept server packs. Skin packs and world
templates are refused.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/addons-bedrock.png"><img src="images/addons-bedrock.png" alt="Add-ons tab on a Bedrock server"></picture>

## Server tools: Phantom (Bedrock)

Consoles and phones list a Bedrock server under **Friends → LAN Games** only when it runs on
port 19132. [Phantom](https://github.com/jhead/phantom) answers those LAN pings for a server
on any other port and forwards players to it. The Add-ons tab of a Bedrock server has a
**Server tools** card for it (admins):

- **Install** downloads Phantom 0.5.4 from GitHub once, checks it against a SHA-256 built into
  the panel (Phantom publishes none), and keeps it in `/usr/local/lib/redstonepanel/phantom/`.
  It then creates `phantom-<server>.service`, which runs as the `minecraft` user, forwards to
  the server on this machine and starts at boot, and opens UDP 19132 and the Phantom's own
  port (19300 and up, one per server) in ufw.
- The card shows whether it's running, where it forwards, the UDP ports it listens on and its
  recent log, with **Stop** / **Start**, **Restart** and **Uninstall**. Uninstall stops and
  deletes the service and closes the ports no other Phantom needs.
- If you change the server's port, the card says the Phantom points at the old one; **Repair**
  points it at the new port.
- Several servers can each have a Phantom: they share UDP 19132. A Bedrock server on 19132
  can't share it, so Install is refused while one is on this machine (move it to another port
  in Configuration). A server on 19132 needs no Phantom anyway.
- A server using the NetherNet transport (`transport=nethernet`) gets no Phantom: Phantom only
  relays the older RakNet protocol. It doesn't need one either: it announces itself to
  consoles on the same network on UDP 7551, which the panel opens in ufw, and it doesn't hold
  UDP 19132 (its `server-port` is TCP), so other servers' Phantoms can run next to it.
- Phantom services you made yourself that point at the server or use its port are listed too,
  with what's wrong with them, Start / Stop and **Remove unit**, which deletes only the unit
  file, never the program. If yours is called `phantom-<server>.service`, remove it before
  installing the panel's.

Removing a server removes its Phantom as well.

## Player packs

*(1.21.6)* On a Fabric, Quilt, Forge or NeoForge server, players need the same mods as the
server to join. The **Player pack** view of the Mods tab works out that list from the
server's own `mods` folder and hands it to players on the server's [join page](03-the-dashboard.md#join-pages)
as a pack their launcher installs in one go. It follows the folder: add, update or remove a
mod and the pack players download is the new one, with a new pack number.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/player-pack.png"><img src="images/player-pack.png" alt="The Player pack view of the Mods tab"></picture>

For each file the panel asks Modrinth which mod it is and which side of the game it runs on:

| Modrinth says | In the pack |
| --- | --- |
| Players need it | **In the pack** |
| Works without it on the player's side | **Optional**: the launcher lets the player leave it out |
| Works without it, but a mod in the pack needs it (Fabric API, for one) | **In the pack** |
| Runs only on the server | **Left out** |
| Modrinth doesn't know the file | **Left out**, and named on the join page so players know to ask |

- The menu on each line overrules that: **Include**, **Optional** or **Leave out**.
  **Include** on a file Modrinth doesn't know copies the file itself into the pack (up to
  64 MB of such files together). Only do that with mods you may hand out.
- **Extras for players** adds mods the server doesn't run, such as shaders or a minimap, by
  their Modrinth name or page address. They go in as optional.
- **Player pack: Automatic** is on, unless the server was made **From a modpack** on
  Modrinth: its join page then links to that pack. Choose **On** if you have added or removed
  mods since, or **Off** to hand out nothing.
- **Download .mrpack** gives you the same file players get.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-page-pack.png"><img src="images/join-page-pack.png" alt="A join page offering the server's player pack"></picture>

The pack is a Modrinth pack (`.mrpack`), which Modrinth App, Prism Launcher and most other
launchers import. It holds no mods, only where each one is on Modrinth and its checksum, so
the launcher downloads them from Modrinth. The join page also offers the pack as a
[packwiz](https://packwiz.infra.link) folder for players who set their launcher up to check
the server's mods every time the game starts.

The panel needs to reach Modrinth to work the list out. If it can't, the last pack it built
stays in place.

## Mods and plugins that open their own port

Some mods and plugins open a network port of their own next to the game port, with the same
default on every server. Two servers on one machine that both run one of them would fight over
it: the second can't open it, and Simple Voice Chat on Fabric even stops the whole server. The
panel knows where these keep their port:

| Mod or plugin | Config file | Default |
|---|---|---|
| Simple Voice Chat | `config/voicechat/` or `plugins/voicechat/voicechat-server.properties` (`port`) | UDP 24454 |
| Geyser | `config.yml` in its folder (`bedrock: port`) | UDP 19132 |
| BlueMap | `webserver.conf` (`port`) | TCP 8100 |
| Dynmap | `configuration.txt` (`webserver-port`) | TCP 8123 |
| Plan | `plugins/Plan/config.yml` (`Webserver: Port`) | TCP 8804 |
| NuVotifier | `config.yml` in its folder (`port`) | TCP 8192 |

- When two servers are set to the same port, or one is set to a port a server uses for the game,
  RCON or query, the panel moves one of them to the **next free port** in its config file (a port
  no other server uses and nothing on the machine is listening on). The server that has the port
  now keeps it. The panel checks before it starts a server, after a server stops unexpectedly (so
  the restart 20 seconds later works), and every two minutes. Most of these mods write their
  config file the first time they start, so a new one is moved after that first start.
- A server whose port moved uses the new one from its next start. **Needs attention** says which
  port moved and where to until you restart it.
- The panel opens these ports in the firewall (`ufw`) with the game port, and **Port
  forwarding** lists them. Voice chat and Geyser are for players outside; the web maps, Plan and
  NuVotifier are listed under "Only if you need them".
- Geyser with `clone-remote-port: true` and voice chat with `port=-1` share the game port's
  number and are left alone. If a mod the panel doesn't know can't open its port, the **Last
  crash** card says a mod's port was taken, and names the port when the log does; the **Port
  check** (under Port forwarding) names what holds it and, when one config line sets it, moves it.

## Finding mods and plugins

On Java servers other than Vanilla, **Find mods** (or **Find plugins**) is a catalog of
[Modrinth](https://modrinth.com) and, for Paper and Purpur, [Hangar](https://hangar.papermc.io),
PaperMC's plugin site. It lists what Modrinth has for the server's own type: Forge mods on a
Forge server, NeoForge mods on a NeoForge server, Quilt and Fabric mods on a Quilt server. It opens on:

- **Bundles**: a few mods or plugins that belong together, installed with one click.
  - Fabric: **Performance pack** (Lithium, FerriteCore, Krypton, C2ME, ScalableLux), **Server
    essentials** (spark, Chunky, LuckPerms, Ledger) and **Bedrock players** (Geyser,
    Floodgate).
  - Paper: **Server essentials** (Chunky, LuckPerms, EssentialsX, CoreProtect), **Build
    protection** (WorldEdit, WorldGuard, CoreProtect) and **Bedrock players** (Geyser).
  - Quilt has Fabric's bundles and Purpur has Paper's.
  - NeoForge: **Performance pack** (Lithium, FerriteCore, ModernFix, ScalableLux), **Server
    essentials** (spark, Chunky, LuckPerms) and **Bedrock players** (Geyser, Floodgate).
  - Forge: **Performance pack** (FerriteCore, ModernFix, ServerCore) and **Server essentials**
    (spark, Chunky, LuckPerms).

  A bundle installs only what's missing, with what each one needs, after a world backup
  (**Back up the world before installing a bundle**, on by default; skipped when there's
  nothing to install). One that can't be installed is named and doesn't stop the others.
- **A starter set** of popular server mods or plugins, picked for RedstonePanel and grouped
  as Performance, Admin tools, For players and Libraries. One that hasn't been updated for the
  server's Minecraft version yet is shown greyed out as **Not for 1.21.x yet**.
- **Most downloaded**, below that, and category buttons to browse by (Optimization,
  Management, Economy, …).

Each card shows downloads, when it was last updated, its categories, and **Installed** or
**Update available** when it's on the server. Search by name, pick a **category**, and sort by
**most downloaded**, **most followed**, **recently updated** or **newest**; **Back to the
catalog** clears them. Only projects with a build for the server's loader and Minecraft
version, and that run on a server, are listed, so client-only mods such as Sodium don't
appear. Paper has spark built in, so it's only offered for Fabric.

**Click a mod or plugin** for its details: description, downloads, followers, licence, links
to its page and source code, and exactly what Install would do: the version and file it
picks, and the mods or plugins it needs that would be installed with it (for example
WorldGuard brings WorldEdit).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/mods-details.png"><img src="images/mods-details.png" alt="Details of a mod before installing it"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/mods-catalog.png"><img src="images/mods-catalog.png" alt="The mod catalog on a Fabric server"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/mods-browse.png"><img src="images/mods-browse.png" alt="Finding mods on Modrinth"></picture>

**Install** picks the newest release build (a beta only when there's no release, never an
alpha), downloads it from the site's own download server, checks it against the checksum the
site gives, and then installs it like a dropped file. Mods and plugins it needs are installed
first, for example Fabric API. A dependency that isn't on the same site, or a Hangar plugin
that's downloaded from somewhere else, is named so you can get it yourself.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/plugins-hangar.png"><img src="images/plugins-hangar.png" alt="Plugins from Hangar on a Paper server"></picture>

## Updates

When you open the tab, the panel asks Modrinth and Hangar whether anything installed has a
newer build for the server's Minecraft version. Jars installed from the tab are known by
their project; jars you added by hand are looked up on Modrinth by their checksum, so most of
them are found too. Each one shows where it's from, with **Update to …** when there's
something newer.

![Mods with an update available](images/mods-updates.png)

- **Update all** updates every one, and can back up the world first (ticked by default): the
  backup shows on the Backups tab as **Before mod changes**.
- An update keeps the old file as `….jar.previous`, which the server doesn't load, and
  **Undo** puts the last update's old files back. They're kept until the next update.
- Restart the server to load the new versions.

Where each jar came from is kept in `.redstonepanel-mods.json` in the server folder.

Every install, change and removal goes in the activity log (`[MODS] alex installed Sodium …`).

---

[← Guide home](README.md) · [‹ 11. Files](11-files.md) · [13. Console ›](13-console.md)
