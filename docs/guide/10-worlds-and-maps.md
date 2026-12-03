[← Guide home](README.md) · [‹ 9. Backups](09-backups.md) · [11. Files ›](11-files.md)

# 10. World & Maps

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/world.png"><img src="images/world.png" alt="World &amp; Maps"></picture>

- **Download World**: only the world folder, as a zip. Use it to open the world in
  single-player or a map viewer.
- **Rename World**: renames the world folder, updates `level-name` in `server.properties`, and
  restarts the server.
- **World library** (admins, 1.31): **Save to library** keeps a copy of this world apart from
  the server, with a name and a note. It's safe while the server runs (saving pauses while the
  world is copied; Java needs RCON, as backups do). **Switch world** puts a saved world into
  this server: a backup is taken first, the current world is saved to the library (untick
  *Save the current world to the library first* to skip that), and a running server is stopped
  for the swap and started again. A world from a newer Minecraft version than the server is
  refused, and Java and Bedrock worlds never mix.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/world-library-card.png"><img src="images/world-library-card.png" alt="The World library card on World &amp; Maps"></picture>

## The World library page

**🌍 World library** in the sidebar (admins) lists every saved world: its edition, Minecraft
version and server type, size, seed and where it came from.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/world-library.png"><img src="images/world-library.png" alt="The World library page"></picture>
 Library worlds are kept in
`/var/backups/redstonepanel/library` (the panel's backups folder on Windows), outside every
server folder, and are never pruned like backups.

- **Upload a world**: a world folder as a `.zip` or `.tar.gz`, a whole server backup (its world is
  taken out), or a Bedrock `.mcworld`. It needs a `level.dat`.
- **Put into server…**: the same as Switch world, for the server you pick.
- **New server with a world**: ➕ New Server → Advanced options → World → **Start with**.
- **⬇ .tar.gz** downloads it as kept; **⬇ .zip** (Java) or **⬇ .mcworld** (Bedrock, opens in
  Minecraft with a double-click) for playing it yourself.
- **Rename / note**, **Delete**.
- **Copy to storage** copies it to your [backup storage](09-backups.md#9-backups) (SSH or S3), and
  **From backup storage** brings one back, also on a new machine.
- Removing a server asks whether to **keep its world in the library** first (a running server is
  stopped, so the world is saved whole). **Cancel** keeps the server.
- In a cluster, the master shows every member's library, and **Copy there** copies a world to
  another member, checked on arrival. Each member keeps its own library.

## World map *(1.30)*

The **Map** card at the top of World & Maps shows the server's world as a map you can drag and
zoom, right in the panel.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/world-map.png"><img src="images/world-map.png" alt="The Map card on World &amp; Maps"></picture>

**Paper, Purpur, Fabric, Forge and NeoForge servers.** Press **Add BlueMap** (3D, the
best looking) or **Add squaremap** (flat, very light; the panel suggests it on a Raspberry Pi). The panel installs it from Modrinth like any other plugin or mod, and the map
appears after the next restart. BlueMap downloads Minecraft's textures from Mojang the first
time; the panel asks you to agree to that first, because it's Mojang's rule.

**A map you added yourself.** BlueMap, squaremap, Pl3xMap and Dynmap are found on their own.
If its web map is reachable from the network, the card offers **Show it only through the
panel**, which makes it listen on this machine only so its port no longer needs to be open or
forwarded.

**Vanilla and Bedrock servers.** These have no plugins, so after **Draw a map** the panel draws
the map itself: every night at 03:00 by default, after each scheduled backup, or only when you press **Draw
now** (**Map settings** has the time and which worlds to draw: Overworld, Nether, End). The
first drawing of a big world can take an hour or more; later ones only redraw what changed,
and nothing is drawn when nobody played. It runs at the lowest priority, so players don't
notice. For Bedrock, the panel first converts a copy of the world with Chunker (it needs about
three times the world's size in free disk space); Bedrock maps are drawn evenly lit, without
night-time shadows, because converted worlds carry no light. Drawing needs Java 25 or newer
(for BlueMap); if the machine doesn't have it, the card offers **Install Java 25**. A world
nobody has explored yet has nothing to draw: the map fills in as players walk around. **Output** shows the drawing's log.

**Who can see it.** The map opens at the panel machine's join page address (port 8444 by
default, the same as [join pages](03-the-dashboard.md#join-pages)), never at the panel's own address, so a map's
web page can't touch your panel session. Anyone who can see the server in the panel can see
its map. If the panel uses its own (self-signed) certificate, the browser asks once more for
the join page address: the card says so, and **Open in a new tab** lets you accept it. To show it to players, tick **Show the world map** on the server's join page: the map shows
right on the page, below how to join, wide like the Map tab, with a link to open it full screen. Player
positions are hidden there unless you also tick **Show where players are on that map**. On a join page by
permission, the **See the map** tick in each row says who may open it. Opening a map never
starts a sleeping server: a stopped server shows its last map.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-page-map.png"><img src="images/join-page-map.png" alt="A join page showing the world map"></picture>

**Making the land you look at.** Minecraft only makes the world where players have been, so a
new world's map is a small patch. With BlueMap (the panel's own drawings, and BlueMap on Paper),
while you look at the map in the panel and the server is running, the server makes the land
you're looking at, one small square at a time, nearest first, and the map fills in. Pan and it makes the
land you pan over as you go, about once a second; a drawn (vanilla or Bedrock) map is drawn
again every few squares, one drawing after another, and the open map shows each new drawing
when you stop moving. The map opens flat (top-down), zoomed in on the land made so far, so it fills the view. **Map settings → Make new land as you look around the map**
sets how much one view may make: Off, or up to 500, 1,000 (the default) or 2,000 blocks around
the middle of the view; zoomed out further, only the middle is made. The same choice is on the
map itself (**New land**, bottom right), so you can change it while you look. It needs the server's
Settings permission. Java servers need RCON for it (sending any command from Live Chat once
turns it on). Each square waits
as long as the last one took, so a busy server makes land more slowly instead of lagging.

Join page visitors make no land unless you switch on **Let visitors make new land as they look
around** in that join page's settings (under Show the world map). Then they make up to 500 blocks
around their view, never more than the server's own setting (Off stays off), and each visitor
can ask at most 90 times a minute.

**Backups.** Map tiles are never put in backups: they can be drawn again, and they can be
bigger than the world.

**From outside your network (Cloudflare Tunnel).** When the panel set up Cloudflare Tunnel
with a join pages name, maps go through it too: join page maps under that name, and the Map
tab, opened from the panel's own name, loads the map from the join pages name. No port needs
forwarding, and Cloudflare's certificate means no browser warning. A tunnel set up before 1.30
gets the map's route by itself a few minutes after the update. Keep both names under the same
domain (like panel.example.org and play.example.org): the browser only signs the Map tab in to a
map on a name of the same domain; otherwise use **Open in a new tab**.

**Clusters.** A node's map opens through the master like its other servers; the node's map
stays private to the cluster. A node's own panel opened from outside (Open dashboard, through the
master's Cloudflare Tunnel) shows its maps through the master's join pages name too.

**On a Raspberry Pi.** Use squaremap for plugin servers. Drawing a vanilla map with BlueMap
works on a Pi 4 or 5 with 4 GB or more, but the first drawing is slow; choose **Only when I
press Draw now** or the nightly time.

---

[← Guide home](README.md) · [‹ 9. Backups](09-backups.md) · [11. Files ›](11-files.md)
