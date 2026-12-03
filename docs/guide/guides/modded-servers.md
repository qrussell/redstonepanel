# Adding modded servers

How to choose a loader, make a server for it, add mods or a whole modpack, give it the memory it
needs and let players join. For plugins (Paper, Purpur) the same steps apply with **Plugins**
instead of **Mods**.

**Contents**

1. [Pick a loader](#1-pick-a-loader)
2. [A server from a modpack](#2-a-server-from-a-modpack)
3. [A server you fill with mods yourself](#3-a-server-you-fill-with-mods-yourself)
4. [Memory and Java](#4-memory-and-java)
5. [Mods that open ports](#5-mods-that-open-ports)
6. [Let players join](#6-let-players-join)
7. [Updating and rolling back](#7-updating-and-rolling-back)
8. [Bedrock add-ons](#8-bedrock-add-ons)
9. [Troubleshooting](#9-troubleshooting)

---

## 1. Pick a loader

Mods are built for one **loader**. Ask which one your mods or pack use, then choose the same one.

| Loader | Good for | Minecraft |
| --- | --- | --- |
| **Fabric** | Light mods, performance mods, many newest-version mods | Most versions |
| **Quilt** | Fabric mods and Quilt mods | 1.14.4 and newer |
| **NeoForge** | Most new big modpacks | 1.20.2 and newer |
| **Forge** | The many older mods and packs | 1.12.2 and newer |
| **Paper / Purpur** | *Plugins*, not mods | Most versions |
| **Vanilla** | No mods or plugins | Any |

A file for the wrong loader is refused with the reason, so you can't break a server by dropping one
in. Quilt takes Fabric mods; NeoForge takes Forge mods only up to 1.20.4.

**Players need the same mods** (client side) for loader servers. For plugin servers they usually
don't.

## 2. A server from a modpack

The quickest way, and it picks the loader, Minecraft version and Java for you.

1. **➕ New Server → From a modpack**.
2. Search **Modrinth** (or upload a `.mrpack`, or a CurseForge *server pack* `.zip`). Pick the pack
   and a version.
3. Check the **Where** (a cluster node, if you have one), the name and the memory (section 4), then
   **Deploy**.
4. When it's green, the **Modpack** card on **Maintenance** shows the pack and its version. The
   join page, if you turn it on, links the exact pack with an **Open in Modrinth App** button.

Packs from other sources: put the pack's *server files* in a zip and upload it, or create a server of
the pack's loader and Minecraft version and add the mods by hand (next section).

## 3. A server you fill with mods yourself

1. **➕ New Server → Java Edition**, choose **Fabric**, **Quilt**, **NeoForge** or **Forge**, and the
   Minecraft version your mods need. Under **Advanced options → Software → Build** you can pick a
   specific loader version if a mod needs one.
2. Start it once so it makes its folders, then open the **Mods** tab (admins).
3. **Add**: drag `.jar` files onto the tab, or use **Find mods** (Modrinth) to search and install
   them. For Fabric, most mods need **Fabric API** first.
4. Read the warnings in the list: a mod made for another Minecraft version, or one that needs
   another mod that isn't installed.
5. **Restart** from the tab. Watch the log; a mod that can't load says why.

**Disable** (renames to `.jar.disabled`) is a safe way to test which mod causes a problem. Config
files are in the **Files** tab (`config/`).

## 4. Memory and Java

- **Heap (RAM).** A light Fabric server with a few mods: 2 to 4 GB. A big modpack: 6 to 10 GB or
  more; the pack's page usually says. Set it under **Maintenance → Memory and limits** (or in
  **Advanced options** when you create it). The panel refuses a heap that leaves under 1 GB for the
  system. A machine with 3 GB or less defaults to 1 GB.
- **Java.** The panel picks an installed Java that is new enough for the Minecraft version and
  offers to install the right one. **Maintenance → Java versions** shows and changes it.
- **Raspberry Pi.** Java 21 and 25 only; keep to small packs, or prefer Paper and plugins.
- Consider a hard memory limit under **Memory and limits** so a runaway server can't take the whole
  machine.

## 5. Mods that open ports

Some mods open a port of their own. Two servers on one machine fighting over it is a classic crash.

| Mod or plugin | Default |
| --- | --- |
| Simple Voice Chat | UDP 24454 |
| Geyser (Bedrock players on Java) | UDP 19132 |
| BlueMap | TCP 8100 |
| Dynmap | TCP 8123 |
| Plan | TCP 8804 |
| NuVotifier | TCP 8192 |

The panel moves a second server's port to the next free one in the mod's config, opens the ports in
the firewall and lists them under **Port forwarding**, so you only forward them on the router if
players outside need them. A mod the panel doesn't know that fails to open its port shows on the
**Last crash** card; **Port check** names what holds the port.

## 6. Let players join

1. **Join pages**: turn on the page for this server. A Modrinth modpack shows the exact pack; any
   other mod server offers a **player pack**, a download made from the server's own mods.
2. Players install the pack in Modrinth App or Prism Launcher, then add the server.
3. For outside players forward the game port (and any voice-chat port) as in the
   [Setup guides](setup-guides.md#d-players-from-the-internet).

## 7. Updating and rolling back

- **Mods:** the **Updates** area lists newer versions; updating replaces the file.
- **A modpack:** **Check for a newer version** or **Upload a newer version** on the Modpack card. It
  backs up first, keeps the world and your own mods, and replaces the pack's config files.
- **Minecraft version:** a modpack decides its own; for a hand-made server use **Maintenance →
  Update**.
- **Roll back** the last update from **Maintenance** if a new version broke something. Backups made
  **Before mod changes** are on the Backups tab.

## 8. Bedrock add-ons

Bedrock servers take **Add-ons**: drag `.mcpack` or `.mcaddon` files onto the tab. Each pack is
added to the active world; restart the server. More in the manual's
[Mods, plugins and add-ons](../12-mods-plugins-and-add-ons.md#12-mods-plugins-and-add-ons).

## 9. Troubleshooting

| What you see | Do this |
| --- | --- |
| A mod is refused | It's for another loader or version; the message says which. |
| The server won't start after adding a mod | Open **Last crash**; disable the newest mod. |
| "Needs fabric-api" | Install Fabric API first. |
| Out of memory | Raise the heap; remove heavy mods. |
| "Address already in use" | A mod's port clashes; see **Port check**. |
| Players can't join | Same mods and version on their side; see [Troubleshooting](../20-troubleshooting.md#players-cant-connect). |

---

**Related:** [User Manual → Mods and plugins](../12-mods-plugins-and-add-ons.md#12-mods-plugins-and-add-ons) ·
[Modpack](../08-maintenance.md#modpack) · [Quick start](quick-start.md) · [Architecture](../../wiki/Architecture.md)
