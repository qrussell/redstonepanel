# What's new

The highlights of each RedstonePanel release, newest first. Each version links to its full
release notes. To update, run `sudo apt update && sudo apt upgrade`, or click **Update now** on
the dashboard.

*Maintainers: add each release at the top of this page in the same merge request as its
`release-notes/vX.Y.Z.md`.*

---

## 1.43.0: Docker on Windows panels *(December 2026)*

- **Java servers in Docker on a Windows panel.** With [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed, **Run as → Docker container** works on Windows too. The server keeps its own Windows service, its ports and firewall rules are set up for you, and Stop lets the world save. See [Docker on a Windows panel](choosing-how-a-server-runs.md#6-docker-on-a-windows-panel).
- **The panel in Docker without host networking.** Its servers join the panel's own Docker network and publish their game ports. See [Without host networking](run-the-panel-in-docker.md#without-host-networking-143).
- **Managed containers:** settings the container's environment sets are greyed out, and memory and CPU show even when systemd can't see them. See [Import Docker containers](import-docker-containers.md).
- **The console shows the shutdown** of a Java server in a container: the panel sends `stop` over RCON first.

[Release notes](../../../release-notes/v1.43.0.md)

## 1.42.0: Bedrock servers in containers *(December 2026)*

- **Run as Docker or Podman for Bedrock servers** on Linux panels, as for Java servers since 1.40. Pick it under **New server → Advanced options → Run as**, or switch an existing Bedrock server on its **Maintenance** tab. The server sees only its own folder; the console, Live Chat, the allowlist, Discord chat and backups work as before, and every stop lets Bedrock save first. See [Choosing how a server runs](choosing-how-a-server-runs.md#5-bedrock-servers-in-a-container).
- **Run as comes first** in New server's Advanced options, before Software.

[Release notes](../../../release-notes/v1.42.0.md)

## 1.41.3: An AI assistant skill, issue forms, and a clearer UPnP refusal *(December 2026)*

- **`redstonepanel-ai-skill.zip`** comes with every release: give it to an AI assistant and it can walk you through the setup, troubleshoot, and help you write a bug report or feature request. See [Get help from an AI assistant](ai-assistant.md).
- **Bug reports and feature requests** on GitHub now use short forms.
- **Open on router** says when the router's UPnP access list leaves this machine out, instead of blaming another device. See [Troubleshooting](../20-troubleshooting.md).

[Release notes](../../../release-notes/v1.41.3.md)

## 1.41.2: This machine on your network, and a server list that refreshes itself *(December 2026)*

- **A panel in Docker** (Mac, NAS) is told this computer's and the router's addresses on the **Port forwarding** page, so Port forwarding, join pages and **Open on router** use addresses players can reach. See [A panel in Docker](../03-the-dashboard.md#a-panel-in-docker-this-machine-on-your-network-1412).
- The **server list** in the sidebar refreshes itself, so a node that comes back shows its servers without reloading the page.

[Release notes](../../../release-notes/v1.41.2.md)

## 1.41.1: Update now in Docker, New server follows Where, RCON from the start *(December 2026)*

- **The panel image on Podman:** each server gets only its own folder; tested on Podman 4.9 and 5.4.
- **Update now for the panel in Docker:** new releases show on the dashboard and the master's node card, and one click swaps in the new image. See [Updating](run-the-panel-in-docker.md#6-updating).
- **New server** asks the machine you pick under **Where** whether it has Docker or Podman, so **Run as**, **Install Docker** and **Containers found** are that machine's.
- New Java servers have **RCON** on their own port from the start, so **Live Chat** and Discord commands work on the first try.

[Release notes](../../../release-notes/v1.41.1.md)

## 1.41.0: The panel in Docker, and Minecraft containers you already run *(December 2026)*

- **The panel in Docker:** an official image runs RedstonePanel on a **Mac** (Docker Desktop or OrbStack), a **NAS** or any Linux machine with Docker, on Intel, AMD and ARM. Every server gets its own Docker container next to it. See [Run the panel in Docker](run-the-panel-in-docker.md).
- **Import a container:** **New server** lists Minecraft containers the panel didn't make, such as `itzg/minecraft-server`. **Import** copies one into a normal server with the same type, version and port; the container is stopped and kept.
- **Manage in place** (Linux panels): the panel runs the container where it is, with start, stop, limits and backups, and **Undo** hands it back. See [Import from a Docker or Podman container](import-docker-containers.md).

[Release notes](../../../release-notes/v1.41.0.md)

## 1.40.0: Servers in Docker or Podman containers *(December 2026)*

- **Run as:** a Java server on a Linux panel can run as a **service** (as before), in its own **Docker container** or in its own **Podman container**. Pick it under **New server → Advanced options**, or switch an existing server on its **Maintenance** tab; the folder, world, mods and backups stay, and you can switch back.
- **Kept apart:** a container server sees only its own folder, runs without extra privileges and gets its Java from an official image, so the machine needs no Java for it.
- **Install Docker / Install Podman** buttons install your distribution's own package from the panel.
- Limits, maps, type changes, moves, crash explanations, Remove RedstonePanel and `redstonepanel doctor` all know about container servers.
- New guide: [Choosing how a server runs](choosing-how-a-server-runs.md).

[Release notes](../../../release-notes/v1.40.0.md)

## 1.39.2: Roll back on Windows, and Community tab fixes *(December 2026)*

- **Fixed (Windows):** **Roll back** after an update stopped with *module 'os' has no attribute 'pread'* and left the server stopped. It now starts the server again on the version it had.
- **Fewer failed downloads:** creating, updating or changing a server's type tries Mojang, PaperMC, Fabric, Forge and Modrinth again after a moment when one of them is slow or busy.
- **Community tab:** the **Style** names no longer call a style dark or light (every style has both, and visitors pick with **Auto / Light / Dark**); **Where it lives** has one **Save**; the **Summary address** under **A website of your own** uses the address you typed; the WordPress plugin box is readable in the dark theme. See [Community page](../03-the-dashboard.md#community-page).
- **WordPress plugin 0.1.2:** ready for WordPress.org; the "Community page by RedstonePanel" credit link is now a setting, off unless ticked (sites set up before keep it).

[Release notes](../../../release-notes/v1.39.2.md)

## 1.39.1: Windows servers that start again after an update *(December 2026)*

- **Fixed (Windows):** after **Update** (or a type change, restore or world from the library) a server could no longer open its `server.jar`, said *Unable to access jarfile server.jar* and restarted every 20 seconds. Its new files now get the server folder's rights.
- **Upgrading repairs it:** the first start after upgrading gives every server its files back, by itself. `redstonepanel repair-files [NAME]` does the same on demand. See [Command line](../19-command-line.md).

[Release notes](../../../release-notes/v1.39.1.md)

## 1.39.0: Opening hours *(December 2026)*

- **Opening hours:** under **Maintenance → Opening Hours**, pick the days and times a server is up, for example weekdays 15:00 to 20:30 and weekends 09:00 to 22:00. It starts at the opening time and warns players, then stops at the closing time, with an optional backup after each stop.
- **Closed in between:** sleep mode answers *Closed, opens ...* and doesn't wake, join page **Start** and Discord **/start** say when it opens, and the join page and Discord server list show **Closed** with the hours. **Start** by hand still works and runs until the next closing time.
- Works on Windows and for node servers set from the master. See [Opening hours](../09-backups.md#opening-hours).

[Release notes](../../../release-notes/v1.39.0.md)

## 1.38.8: One-click sign-in from the Start menu, and invite links on every Discord button *(December 2026)*

- **Start menu sign-in (Windows):** **RedstonePanel** in the Start menu opens the panel already signed in as your Windows account, when it may use the panel. Two-factor is still asked, and a switch under **Panel Settings → Basics → Sign-in** turns it off. See [One click from the Start menu](../02-sign-in.md#one-click-from-the-start-menu-windows).
- **Invite links everywhere:** the Community page's **Join our Discord** button and a join page's own link button pick from the invite links made under Discord access, like the join page's Discord buttons. **Custom link…** still takes a website or another invite.
- **Each invite link says which role it gives**, and when, for example *2 questions, Applicant until a moderator approves, then Member*.
- **Default questions:** new approval links start with four suggested questions; save your own as the default.

[Release notes](../../../release-notes/v1.38.8.md)

## 1.38.7: Join pages that survive a node re-joining, and player names in /mc *(December 2026)*

- **Join pages:** remove a node and join the same machine again, and its servers' join pages come back with their settings. Saving them no longer fails with "Another server's join page already uses the link name".
- **Discord /mc:** player names are offered for servers on nodes too, and in a general or admin channel you see players from every server you may use before picking one, online players first.

[Release notes](../../../release-notes/v1.38.7.md)

## 1.38.6: A Community header that fits, and one address *(December 2026)*

- **Header:** a long community name takes up to two lines beside a larger logo; the Discord button, the Server join pages menu and the Auto / Light / Dark button are compact and centred. Pages are up to 1080 pixels wide.
- **One address:** type the Community page's address once (any domain). The saved copy, the summary for your website, the public link, Cloudflare and the proxy lines all use it. Check it works tells you what is wrong in plain words.

[Release notes](../../../release-notes/v1.38.6.md)

## 1.38.5: The manual covers the join pages list *(December 2026)*

- **Manual:** the Public pages chapter explains the join list's Community header, the two new Public pages settings and the Auto / Light / Dark button, with pictures.
- **Behind the scenes:** a newer upload-artifact action in the Windows workflow, and a tidier menu on the project website.

[Release notes](../../../release-notes/v1.38.5.md)

## 1.38.4: Bedrock chat buttons, matching join pages, accessibility *(December 2026)*

- **Bedrock Live Chat:** List players and Save world buttons, as on Java servers.
- **Join pages:** the list at `/join` has the Community page's header, and two Public pages settings choose the site menu on server pages and new tabs.
- **Community page:** a server's address on one line, with Copy under it.
- **Community page:** an optional Ports and how to connect text under the servers, and your logo as the picture in link previews.
- **Community page and join pages:** light and dark, with an Auto / Light / Dark button in the header.
- **Update now:** close the box and the update carries on in the background, with a progress note at the bottom right.
- **Accessibility:** screen readers read out messages, fields have names, colours are easier to read, and a list that fails to load shows a Retry button.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/join-list.png"><img src="../images/join-list.png" alt="The list of join pages with the Community page's header" width="640"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/update-progress.png"><img src="../images/update-progress.png" alt="Update now's progress note in the bottom right corner" width="640"></picture>

[Release notes](../../../release-notes/v1.38.4.md)

## 1.38.3: A roomier sidebar and more Community page *(December 2026)*

- **Desktop:** a rail of buttons (icon over a short name) beside a server list that has the whole height; about 20 servers fit on a 1080p screen instead of 5.
- **Find a server:** a box above the list filters it as you type (desktop and phone).
- **WordPress plugin:** a zip attached to the release shows your Community page on your own WordPress site (shortcode, block, Divi modules).
- **Phone:** the servers come first; the tools are one row of icons with names, and the account buttons at the end of the menu have names too.
- **Community page:** a Save button in each section, a layout choice for the servers (grid or list), a header with your logo and a menu, and an easier setup for a website of your own.

[Release notes](../../../release-notes/v1.38.3.md)

## 1.38.2: Trust, support and look and feel *(December 2026)*

- **Backups are checked** weekly: the newest backup of each server must open, hold its world and a readable `level.dat`; a failure is a Needs attention item.
- **`redstonepanel doctor`** prints one report to read or paste into a support request, and the maintenance guide explains rolling back an update.
- **Activity** lists who changed what, searchable, under Panel Settings (Advanced).
- **The panel's own dialogs** replace the browser's grey boxes, in the light or dark theme: Esc cancels, Enter accepts, Tab stays inside.
- **Pop-up windows** move the focus inside, keep Tab inside and close with Esc.
- **Loading states** instead of blank boxes, and less motion when your system asks for it.

[Release notes](../../../release-notes/v1.38.2.md)

---

## 1.38.1: Quick wins *(December 2026)*

- **Faster pages:** the panel's files are compressed and kept by the browser until an update changes them.
- **Calmer console and Live Chat:** they pause while the tab is hidden and don't redraw when nothing changed.
- **Cluster backups:** a wrong passphrase is always reported as one.
- **Public pages** is now the name everywhere, including the player pack note and the world map help.

[Release notes](../../../release-notes/v1.38.1.md)

---

## 1.38.0: Community page *(December 2026)*

- **A Community page** under **Public pages** (the new name of Join pages): your community's front
  page with the servers and their status, a Join our Discord button, rules, questions and
  announcements from a Discord channel. Three styles, five colours, every section can be turned off.
- **Its address:** the join address (as the home page), its own Cloudflare Tunnel name that the panel
  creates, or HAProxy by host name on port 443 for the name players type in Minecraft.
- **A website of your own** can read the page as data and the panel can keep a saved copy in a git
  repository, so the site still shows your community when the servers are down.

[Release notes](../../../release-notes/v1.38.0.md)

---

## 1.37.0: help links *(December 2026)*

- **? Help beside each section heading** opens the matching page of this manual in a new tab: the
  server tabs, Maintenance, World, Backups, Files, Mods, the Dashboard, Cluster, Port forwarding, Join
  pages, every Panel Settings card, Users and New server. It needs the internet to open, the panel
  itself doesn't.
- **Node cards** on the master's Cluster page show **Update now** when a newer version is found,
  otherwise **Check for updates** as a quiet link, the same as the dashboard.
- **The manual** is now a set of chapters in the repository, with step-by-step guides for network
  setups, Discord, backups and deployment layouts. The wiki is a short overview that links to them.

[Release notes](../../../release-notes/v1.37.0.md)

---

## 1.36.0: invite links *(December 2026)*

- **Invite links under Discord access:** each invite has a type: **Auto member**, **Approve by hand**
  (an **Applicant** role until a moderator approves), **Onboarding + approve**, or **Join only**.
- **Apply to join:** approval links can ask up to five questions, answered in Discord or on a join
  page. Moderators get **Approve**, **Deny** and **Talk to them** in their channel and in the panel.
- **Discord buttons on join pages** and **Send invite** (email app, Discord message or copy) for
  each server.
- **Upgrading:** turn on **Server Members Intent** in the Developer Portal and press **Add the bot
  again** on the Discord bot card.

[Release notes](../../../release-notes/v1.36.0.md)

---

## 1.35.2: update nodes from the master *(December 2026)*

- **Each node's card on the master's dashboard** shows whether a newer RedstonePanel is available,
  with **Check for updates** and **Update now** for admins.
- **Windows nodes** ask first, because their Minecraft servers restart during the update.
- **Nodes before 1.35.2** are updated on their own dashboard once; the card's **Update ↗** opens it.

[Release notes](../../../release-notes/v1.35.2.md)

---

## 1.35.1: `/mc` in a server's own channel *(December 2026)*

- **In a server's own Discord channel, `/mc` means that server:** no server to pick, the list offers
  only that server, and naming another one there is refused.
- **Elsewhere you still pick the server.** The server box is now last and optional.

[Release notes](../../../release-notes/v1.35.1.md)

---

## 1.35.0: commands from Discord *(December 2026)*

- **`/mc` runs chosen commands on a server from Discord:** a game rule, difficulty, time, weather,
  a player's game mode, kick, the whitelist, and (only where you allow it) op.
- **Each server has its own list of allowed commands,** off until you turn it on. Who may use them
  follows the panel's permissions; op needs a Confirm press; every command is logged.
- **Works on servers on nodes** too: upgrade the nodes.

[Release notes](../../../release-notes/v1.35.0.md)

---

## 1.34.4: Basics first in Panel Settings *(December 2026)*

- **Panel Settings starts with a Basics tab:** panel name, servers folder, connection, sign-in, and
  links to Port forwarding and Backup schedules, all open.
- **The advanced features are on other tabs,** closed until you press **Open**: Accounts & access,
  Internet & players, Backups & files, and Alerts & Discord.
- **Links and Find a setting open the card they land on.**

[Release notes](../../../release-notes/v1.34.4.md)

---

## 1.34.3: setup help *(December 2026)*

- **An allow list that is on but empty is flagged.** Nobody can join, and on Bedrock it fails like a
  closed port. The Security card and Needs attention say so and can add the ops and recent players.
- **Discord says why a message was refused**, in a short reply, as well as with the reaction.
- **A node's chat card points to the master's.**
- **pfSense and OPNsense get the Bedrock static-port tip** on the Port forwarding page.
- **New guides:** troubleshooting, setup guides, quick start, Discord setup, maintenance, modded
  servers, adding nodes and architecture diagrams.

[Release notes](../../../release-notes/v1.34.3.md)

---

## 1.34.2: nodes stay in the server list, Open on router with several adapters *(December 2026)*

- **A node no longer shows as disconnected now and then.** Listing a node's servers is several times
  faster, the master waits up to 15 seconds for it, and one missed answer keeps the last list instead
  of dropping the node. `panel.log` says when a node is marked unreachable, and why.
- **Open on router finds the router on machines with several network adapters**, such as a Windows PC
  with VMware or VPN adapters.
- **Chat from Discord reads properly in Bedrock on Windows**: colour codes, accents and emoji no longer
  show as strange characters.

[Release notes](../../../release-notes/v1.34.2.md)

---

## 1.34.1: chat in Discord on cluster nodes *(December 2026)*

- **Chat in Discord for servers on a node** now works in both directions. A node refused its master's
  chat requests, so only the master's own servers could chat. Upgrade the nodes as well as the master.

[Release notes](../../../release-notes/v1.34.1.md)

---

## 1.34.0: Minecraft chat in Discord *(December 2026)*

- **Minecraft chat in Discord** under Panel Settings → Discord, off by default: the panel's bot
  posts each server's chat in Discord, and with **Both ways** messages from Discord reach the game
  as `[Discord] Name: text`. Nothing is installed on the server (Bedrock uses the chat relay pack
  from Live Chat), and what's typed in Discord can never become a command.
- **One Discord channel per server**: chat goes in the channel the server list made for it, readable
  by the roles that open the server. **Chat in a separate channel** gives it one of its own.
- What you send from **Live Chat** in the panel goes to Discord too.
- On a cluster, Discord channel names start with the machine's name (`#vader-minecraft-bedrock`).

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-chat.png"><img src="../images/discord-chat.png" alt="Minecraft chat in Discord settings" width="640"></picture>

[Release notes](../../../release-notes/v1.34.0.md)

---

## 1.33.4: open on router, and a proxy switch *(December 2026)*

- **Open on router (UPnP)** on Port forwarding, off by default: each machine asks your router to
  forward its servers' ports to it, and renews them. Servers keep their own ports; when another
  machine already has that port on the router, this one gets the next free outside port. Join
  pages, the Discord server list and Server names show the outside port, so Java players with a
  name still type just the name. Bedrock servers are told your internet address and outside
  gameplay port, which players outside need. pfSense steps and access-list lines are on the page.
- **A proxy routes Java players by name** under Server names, for HAProxy, mc-router or Velocity
  on 25565: no SRV records, no port in Java addresses, and no clash reported for Java servers
  sharing 25565.
- **Names for single servers are grouped by machine**, so long machine names aren't cut off.
- **At home** on join pages: visitors on the server's home network also get its home address,
  since a router may not loop the public address back inside.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/port-forwarding-router.png"><img src="../images/port-forwarding-router.png" alt="Open on router on Port forwarding" width="640"></picture>

[Release notes](../../../release-notes/v1.33.4.md)

## 1.33.3: Bedrock chat reaches the panel *(December 2026)*

- Players' chat on a **Bedrock** server shows in **Live Chat** again. Its chat event is only in
  Bedrock's beta scripting, so the chat relay pack now uses the beta module for your Bedrock
  version, and the panel turns on the world's **Beta APIs** experiment while the server is
  stopped (scripting only; gameplay stays the same).
- Live Chat on Bedrock shows **Set up chat**, then **Restart now**. Bedrock updates keep the
  pack matched to the new version.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/live-chat-bedrock.png"><img src="../images/live-chat-bedrock.png" alt="Live Chat on a Bedrock server: the note with Set up chat" width="640"></picture>

[Release notes](../../../release-notes/v1.33.3.md)

## 1.33.2: join page addresses, clearly named *(December 2026)*

- A join page's form now shows the page's whole web link under **Link name**, with "set by
  Cloudflare Tunnel" when the tunnel's join name is used.
- The game address is called **Server address in Minecraft**: what players type under
  Multiplayer → Add Server, which can differ from the page's web link.

[Release notes](../../../release-notes/v1.33.2.md)

## 1.33.1: one join pages address *(December 2026)*

- With a join pages' name on the **Cloudflare Tunnel** card, every join link uses it. It
  replaces an address typed under **Join pages** (or the Port forwarding address with port
  8444), and Join pages shows **Set by Cloudflare Tunnel** with a link. Remove the join name and
  your own address comes back.
- **Sign in with Discord** shows the join pages address for reference, with a link to where it's
  set, instead of a box of its own. The panel address works the same way with the tunnel's
  panel name.

[Release notes](../../../release-notes/v1.33.1.md)

## 1.33: security checks for each server *(December 2026)*

- **A Security card on every server's Overview.** It flags the whitelist (Bedrock: allowlist)
  off, online-mode off, a weak RCON password or RCON open in the firewall, the management
  server open beyond the machine and Log4Shell on old Java versions.
- **Rated by who can reach the server**: the same setting is an error on the internet, a
  warning when a join page gives the address out, and a note at home.
- **Fix buttons**: turn the whitelist on (ops and the last week's players first), set a long
  random RCON password, close RCON's port. Admins can **Accept risk** with a note; it comes back
  when anything changes.
- Errors go to **Needs attention** and a new **Security risk found** webhook.
- On Windows, the dashboard's swap figure is the page file's real use (no more false "Swap is
  100% used"), and Bedrock ops are shown by name.

[Release notes](../../../release-notes/v1.33.0.md)

## 1.32.1: the master's name in the server list *(November 2026)*

- On a cluster master, the master's own servers now sit under its name (its Panel name, or else
  its host name), marked (master), folded and grouped by edition like each node's.
- **Whitelist by Discord turns the whitelist on**, once per server, with its ops and the last
  week's players added first. Before, the list was filled but not used.
- **Purge** can delete the server's backups too (Windows kept them in a folder only the panel
  can open).
- The user manual is written for the current version again.

[Release notes](../../../release-notes/v1.32.1.md)

## 1.32: your servers in Discord *(November 2026)*

- **A server list kept by the bot.** One message per server, with status, players, address, a
  **Join page** link and **Start**, edited in place (no notifications) when something changes.
  Servers everyone may see go in #servers; the rest get a channel only their roles can open.
- **Discord access.** Decide which roles open which servers: a **Member** role for every server,
  **groups** of servers (for example Ages 10-16 and Adults), a **role per server**, or a mix. Pick
  roles from a list or let the panel make them, each with an invite that gives the role.
- **Register in Discord.** Members press **Register** on a server's message and type their Java
  name or Bedrock gamertag to be whitelisted there, one name per server.
- **`/servers`** answers privately with the servers that person can play on.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-access.png"><img src="../images/discord-access.png" alt="Discord access in Panel Settings" width="640"></picture>

[Release notes](../../../release-notes/v1.32.0.md)

## 1.31: a world library *(November 2026)*

- **Save worlds apart from their server.** **Save to library** on World & Maps keeps a copy with
  a name and a note, safely while the server runs. Library worlds are never pruned like backups.
- **Switch worlds.** Put a saved world into any server of the same edition, for seasons, events
  or a fresh start: a backup is taken first, and the old world goes into the library too.
- **Reuse them.** Start a new server with a library world (Advanced options → World), upload
  worlds (`.zip`, a server backup or a Bedrock `.mcworld`), keep a removed server's world, and
  download one to play it yourself.
- **Keep them safe.** Copy library worlds to your backup storage (SSH or S3) and bring them
  back on a new machine; in a cluster, copy them between machines.
- **Fixed:** a cluster node renamed on its own machine now shows its new name on the master.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/world-library.png"><img src="../images/world-library.png" alt="The World library page" width="640"></picture>

[Release notes](../../../release-notes/v1.31.0.md)
## 1.30.1: no false map alerts *(November 2026)*

- A scheduled map drawing that starts while another is running skips its turn instead of
  failing, and a good drawing clears an earlier failure, so Needs attention no longer says
  `redstonepanel-map@… has failed` when the map is fine.

[Release notes](../../../release-notes/v1.30.1.md)

## 1.30: a world map *(November 2026)*

- **A Map on World & Maps.** Drag and zoom the server's world right in the panel. Add BlueMap or
  squaremap with one click on Paper, Purpur, Fabric, Forge and NeoForge; for vanilla and Bedrock
  the panel draws the map itself (nightly, after backups, or Draw now).
- **New land as you look around.** A running server makes the land you look at, so a new
  world's map fills in as you pan (Off, 500, 1,000 or 2,000 blocks).
- **On join pages.** Show the map below how to join, with player positions hidden unless you
  choose, and optional new land for visitors (up to 500 blocks).
- Maps never run at the panel's own address, work through the panel's Cloudflare Tunnel, and a
  cluster node's map goes through the master.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/world-map.png"><img src="../images/world-map.png" alt="The Map card on World &amp; Maps" width="640"></picture>

[Release notes](../../../release-notes/v1.30.0.md)

## 1.29.3: whole Bedrock backups *(November 2026)*

- **Backups of a running Bedrock server are whole again.** The panel could read Bedrock's list
  of files to copy before it was finished, so a large world could be backed up without some of
  its files. If you back up a big Bedrock world while it runs, take a fresh backup after
  updating.
- Join pages open to anyone show **Start** when the server stops, without a reload.

[Release notes](../../../release-notes/v1.29.3.md)

## 1.29.2: nodes at other places *(November 2026)*

- **Port forwarding knows where each node is.** A cluster node on another internet connection,
  like a VPS or a friend's house, is reached on its own address. **Nodes at other places** shows
  each node's address, found by itself (its network card, its router, or Cloudflare when you use
  Server names) or typed by you.
- Its forwards are marked for **its own router**, it no longer clashes with your home servers
  over a port, **Check from here** tries its own address, and its join pages show it.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/port-forwarding.png"><img src="../images/port-forwarding.png" alt="Port forwarding with the Nodes at other places card" width="640"></picture>

[Release notes](../../../release-notes/v1.29.2.md)

## 1.29.1: one name per machine *(November 2026)*

- **A host name for each machine**, like `minecraft.example.org`, that every server on it shares
  with its port, kept pointing at your public address. A record you made in Cloudflare yourself
  is used as it is, or kept up to date if you let the panel. A name per server is now optional.
- **Nodes on other networks**: each node says its public address. One on the master's address
  needs nothing; one on another, like a VPS, gets its own name, which follows it. The master can
  make that name when it makes the node's join code.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/server-names.png"><img src="../images/server-names.png" alt="The Server names card: the machine's host name, the nodes and optional names for single servers" width="640"></picture>

[Release notes](../../../release-notes/v1.29.1.md)

## 1.29.0: your own domain through Cloudflare Tunnel *(November 2026)*

- **Cloudflare Tunnel, set up by the panel**: paste a Cloudflare API token, pick your domain and
  names and press **Set up a tunnel**. The panel installs cloudflared, makes the tunnel and the DNS
  names, and your panel and join pages open from anywhere with a real certificate, nothing
  forwarded for them. **Remove the tunnel** takes it all away. A tunnel you already run gets the
  panel's names added instead.
- **Node dashboards**: on a cluster master, give a node a name and its own panel opens from
  anywhere through the master's tunnel. The node itself stays private.
- **Server names on Cloudflare**: a name like `survival.example.org` per game server, kept
  pointing at your public address when it changes, with SRV records so Java players type just
  the name.
- **Panel Settings in tabs**, grouped by what they're for, with each card's state beside its
  title, hints to open and **Find a setting** to search them all.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/cloudflare-tunnel.png"><img src="../images/cloudflare-tunnel.png" alt="The Cloudflare Tunnel card in Panel Settings" width="640"></picture>

[Release notes](../../../release-notes/v1.29.0.md)

## 1.28.1: Open dashboard signs in again *(November 2026)*

- **Open dashboard ↗** on the master's Cluster page signs you in to a node again (broken since
  1.25.0), and the **Open ↗** link on the Dashboard's node cards signs in too. Update the master.

[Release notes](../../../release-notes/v1.28.1.md)

## 1.28.0: Discord for your community *(November 2026)*

- **Sign in with Discord** on the panel: admins and helpers link their own account, and roles in
  your Discord server give people permissions on chosen servers (never admin).
- **Who can see a join page**: anyone with the link, anyone who signs in, or by permission, with
  ticks for **See how to join**, **Start** and a new **Stop**. A page can require joining your
  Discord first.
- **Whitelist by Discord**: players link their Minecraft name in Discord and the panel keeps each
  server's whitelist, per server by role, for anyone in your Discord, or after a moderator's
  **Approve**. Trusted invites skip approval. Names added by hand are never touched.
- **Start only**: a permission to start a server but not stop it.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-whitelist.png"><img src="../images/discord-whitelist.png" alt="Whitelist by Discord in Panel Settings"></picture>

[Release notes](../../../release-notes/v1.28.0.md)

## 1.27.0: Discord /start *(November 2026)*

- **/start in your Discord**: pick a server and the panel starts it, or wakes it from sleep
  mode, then edits its answer to say when it's online and where to join.
- **The panel is the bot**: in **Panel Settings → Discord**, paste a bot token and choose the
  Discord servers and roles that may use it and the game servers it may start. Nothing to
  forward, Linux and Windows.
- It only ever starts servers, once every 2 minutes per server and 5 times an hour per person,
  and logs who asked.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-settings.png"><img src="../images/discord-settings.png" alt="The Discord section of Panel Settings"></picture>

[Release notes](../../../release-notes/v1.27.0.md)

## 1.26.0: sleep mode, and Start on the join page *(November 2026)*

- **Sleep mode** on each server's **Maintenance** tab: a server nobody plays on stops after the
  minutes you choose, and the panel answers on its port. Java shows **Sleeping: join to start
  it** in the server list; joining starts it and the player joins again about 30 seconds later.
  Bedrock starts on the first try to join. Linux, Windows and cluster nodes.
- **Let visitors start the server** on a join page: a **Start the server** button for a stopped
  server, off by default, with a cooldown.
- A sleeping server never starts at boot; it goes back to sleep if **Start at boot** is on.
- No more false "another program holds it" port alert right after a server starts.

[Release notes](../../../release-notes/v1.26.0.md)

## 1.25.0: API tokens, Start at boot, and one click into a node *(November 2026)*

- **API tokens** for scripts and bots, limited to the servers and permissions you choose, never
  an admin, shown once, expiring and revocable (**Panel Settings → API tokens**).
- **Start at boot** on each server's **Maintenance** tab: off, the server stays stopped after a
  reboot. Works on Linux and Windows and survives restores and moves.
- **Open dashboard, signed in:** an admin on the master opens a node's own panel without an
  account there. Each node can turn it off.
- **Update now works on Windows again.** Panels on 1.24.x need 1.25.0 installed by hand once.

[Release notes](../../../release-notes/v1.25.0.md)

## 1.24.1: Windows cluster fixes *(November 2026)*

- A Windows PC that joins or creates a cluster now opens the panel's HTTPS port (8443) in
  Windows Defender Firewall, so its master can reach it. A PC that joined on 1.24.0 fixes itself
  after the update.
- A server created on a node from the master shows in the list without reloading the page.
- A master's **Dashboard and Cluster page load much faster**; update every member.

[Release notes](../../../release-notes/v1.24.1.md)

## 1.24.0: mixed Linux and Windows clusters *(November 2026)*

- A Windows PC can be a cluster's **master or a node** next to Linux machines. Java and Bedrock
  servers move both ways (Bedrock gets the new machine's program), and a move onto Windows is
  refused, with the list, when the server holds file names Windows can't.
- Backup copies and restores work across systems. **SFTP** works on Windows. Windows is no
  longer a preview.
- Windows panels: **Sign in with Windows Hello** (face, fingerprint, PIN or your phone) once you add a
  passkey under **🔑 Password**, and the installer opens a page to **choose the admin password**.
- **Remember this device** at sign-in keeps your own computer or phone signed in for 30 days;
  forget one under **🔑 Password**.
- `redstonepanel reset-password NAME` sets a forgotten panel password.

[Release notes](../../../release-notes/v1.24.0.md)

## 1.23.2: removing the panel safely *(November 2026)*

- **Panel Settings → Remove RedstonePanel** and `sudo redstonepanel uninstall` back up every
  server, ask what happens to each one (stop it and keep its files, keep it running without the
  panel, or delete it after a recent backup), then remove the panel. The Maintenance tab links
  to it.
- A plain `apt remove` never stops a server nobody chose for: it turns off the panel's own
  timers and lists every server left running or starting at boot, with the command to stop it.
  Installing the panel again turns their schedules back on.

[Release notes](../../../release-notes/v1.23.2.md)

## 1.23.1: a port check *(November 2026)*

- **Port check** on the Port forwarding page finds port conflicts the panel can't prevent:
  another program on a server's port, servers edited onto one port, unknown mods, a server on
  the panel's own port. It names the other program (process, path, service or Docker container)
  and never touches it.
- RCON, Query and mod ports move by themselves; **Move to a free port** moves a game port on a
  click. A server whose port another program holds isn't started.
- **Check the router** compares your router's forwards (UPnP) with the servers. Also in Needs
  attention, `redstonepanel ports` and the `port_conflict` webhook. Linux and Windows.

[Release notes](../../../release-notes/v1.23.1.md)

## 1.23: the whole single machine on Windows *(November 2026)*

- **Bedrock servers on Windows**, with automatic updates and Phantom.
- **Quilt, Forge, NeoForge and modpacks**, **memory and processor limits**, **off-site
  backups** (SSH storage and S3) and crash explanations with Windows causes.
- **Update now** updates the panel on Windows, from the GitHub release.
- **Sign in with a Windows account** in Administrators or a local **RedstonePanel** group.
- Needs attention warns about ports Hyper-V or WSL reserved, a PC set to sleep and a pending
  Windows Update restart. The terminal stays Linux-only by design.
- Coming from 1.22 on Windows? Run the 1.23 installer once; after that, **Update now** does it.

[Release notes](../../../release-notes/v1.23.0.md)

## 1.22: RedstonePanel on Windows (preview) *(November 2026)*

- **A Windows installer** for Windows 11 and Windows Server 2022 or 2025, no WSL needed: Java
  servers on one computer, with nearly everything the Linux panel has. See
  [On Windows](installation.md#on-windows).
- Bedrock, more loaders, modpacks, limits, off-site backups, SFTP, the terminal and clusters
  follow on Windows in 1.23 and 1.24.
- **Found on this computer** says what it saw and can't manage, and when nothing was found.
- A new server takes the lowest free port, also after you removed a server and kept its files.

[Release notes](../../../release-notes/v1.22.0.md)

## 1.21.10: a terminal in the panel *(November 2026)*

- **⌨️ Terminal** on the Dashboard and on each machine of the Cluster page opens a shell on the
  machine in your browser, for admins, on Linux. On a phone it has a row of keys for Esc, Tab,
  Ctrl and the arrows.
- It runs as a Linux account, never as the panel: your own if you signed in with it, otherwise
  the account you log in with at its `login:` prompt. See
  [Terminal](../03-the-dashboard.md#terminal).
- Off until an admin turns it on under **🛡️ Settings → Terminal**, HTTPS only, closed when
  idle, and every terminal is logged. A cluster node decides for itself whether the master may
  open one there.

[Release notes](../../../release-notes/v1.21.10.md)

## 1.21.9: join pages through a proxy *(November 2026)*

- **🔗 Join pages → Through a proxy (HAProxy or Cloudflare)**: HAProxy (for example on
  pfSense) or a Cloudflare Tunnel can send `/join` on your own domain to the join pages. Each
  player keeps their own request limit, and the section shows the settings to copy. See
  [Join pages through a proxy](../03-the-dashboard.md#join-pages-through-a-proxy-haproxy-or-cloudflare-1219).
- Cloudflare-proxied domains (orange cloud), an address for the panel's links, and **Only
  through the proxy**.
- Mods with a port of their own (Simple Voice Chat, Geyser, BlueMap and more) get a free port
  each when two servers would share one, instead of one server crashing.
- Fixed: upgrades no longer let Ubuntu's `needrestart` restart Minecraft servers.

[Release notes](../../../release-notes/v1.21.9.md)

## 1.21.8: security fixes *(November 2026)*

- The panel now works in server folders with the `minecraft` account's rights, so a link a
  server or plugin puts in its folder can't make the panel read or change other files.
  Server and world downloads leave links out.
- Bedrock player names on **Configuration → Players** are checked before they can reach the
  server's console.
- A world outside the server folder is refused, and unknown server names are refused up front.
- Fixed: Java players keep their UUID on Configuration → Players.

[Release notes](../../../release-notes/v1.21.8.md)

## 1.21.7: a Visual Editor for settings files *(November 2026)*

- **Files → Visual Editor**: `server.properties`, `eula.txt` and other `name=value` files
  (`.properties`, most `.cfg`, `.conf`, `.ini`) open in a form like Configuration's, with
  True/False lists, number boxes and a filter.
- **Visual Editor** and **Raw Text** switch between the form and the text, which always show
  the same file. Comments, spacing and order are kept. See
  [Files](../11-files.md#11-files).
- Fixed: saving from the Files tab no longer turns Windows line endings into Unix ones.

[Release notes](../../../release-notes/v1.21.7.md)

## 1.21.6: player packs *(November 2026)*

- **Player packs**: for a Fabric, Quilt, Forge or NeoForge server, the panel works out which
  mods players need from the server's own mods folder and offers them on the join page as
  one download (`.mrpack`) for Modrinth App, Prism Launcher and other launchers.
- **It follows the server**: add, update or remove a mod and the pack is the new one.
- Server-only mods are left out, mods players can do without are optional, and a mod Modrinth
  doesn't know is named on the page.
- A **Player pack** view in the Mods tab to overrule any line, add extras such as shaders,
  name the pack or turn it off. Also offered as a packwiz folder. See
  [Player packs](../12-mods-plugins-and-add-ons.md#player-packs).

[Release notes](../../../release-notes/v1.21.6.md)

## 1.21.5: join pages for players *(November 2026)*

- **🔗 Join pages**: a public page for each server that tells players how to join, with the
  address, whether it's online, how many are playing and the Minecraft version. Off until you
  turn it on.
- A server made from a Modrinth modpack links to **the exact pack version it runs**, with
  steps for Modrinth App and Prism Launcher. Bedrock servers get an **Add this server to
  Minecraft** button.
- The pages have **a port of their own** that answers nothing else, so the panel can stay off
  the internet.
- Unlisted pages with a random link, a note and a link of your own, and player names only if
  you turn them on. On a cluster master, pages for the servers on every node. See
  [Join pages](../03-the-dashboard.md#join-pages).

[Release notes](../../../release-notes/v1.21.5.md)

## 1.21.4: quick commands in Live Chat *(November 2026)*

- **Live Chat suggests as you type**, like the game: commands after `/`, then the players
  online, players seen before or the fixed choices for each part. **Tab** fills one in.
- **Commands…** opens a form that asks only for what the picked command needs and shows the
  exact command before **Run**.
- **One-click buttons** for List players, Save world, Day, Night and Clear weather.
- A running Vanilla, Fabric, Quilt, Forge or NeoForge server tells the panel its own commands
  and game rules, so mod commands are suggested too. See
  [Live Chat](../06-live-chat.md#6-live-chat).

[Release notes](../../../release-notes/v1.21.4.md)

## 1.21.3: servers you set up yourself *(November 2026)*

- **New server → Found on this computer** lists Minecraft servers on the machine that were set
  up outside the panel, with folder, port, version and what started them.
- **Manage with RedstonePanel** takes one over in place: the old service is stopped and turned
  off, never deleted, no file is moved, and **Undo** puts it back. See
  [A server you set up yourself](../04-create-or-import-a-server.md#4-create-or-import-a-server).
- Fixed: a new server no longer opens with a removed server's **Last crash**.

[Release notes](../../../release-notes/v1.21.3.md)

## 1.21.2: a simple light/dark switch *(November 2026)*

- **A sun/moon switch in the top right corner** of every page changes between light and dark
  mode with one click. On a phone it is at the right end of the top bar.
- **A colored dot beside it** picks the accent color.
- The **⚙️** button in the sidebar, which looked like a second Settings button, is gone.

[Release notes](../../../release-notes/v1.21.2.md)

## 1.21.1: choose where servers are kept *(November 2026)*

- **Panel Settings → Servers folder** takes the full path of a folder on any disk or
  partition. New servers go there; leave it empty for `/opt`.
- **Servers you already have stay where they are** and keep working.
- Folders that won't work (system folders, read-only or `noexec` disks, names with spaces)
  are refused with the reason. See
  [Keeping servers on another disk](installation.md#keeping-servers-on-another-disk).

[Release notes](../../../release-notes/v1.21.1.md)

## 1.21: groundwork for Windows *(November 2026)*

- **Nothing changes on screen.** Everything the panel asks of the operating system now goes
  through one internal package, so a Windows version can be built next to the Linux one.
- **Same commands, same behaviour** on Linux, and nothing to do after upgrading.
- **Next:** 1.22 is planned as the Windows preview. See the [Roadmap](../../wiki/Roadmap.md).

[Release notes](../../../release-notes/v1.21.0.md)

## 1.20: Forge, NeoForge, Quilt, Purpur and modpacks *(November 2026)*

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/modpack-search.png"><img src="../images/modpack-search.png" alt="Choosing a modpack from Modrinth"></picture>

- **Four more server types:** **Purpur** for plugins, **Quilt**, **NeoForge** and **Forge** for
  mods, each with the Java it needs (Forge 1.12.2 runs on Java 8).
- **New server → From a modpack:** search Modrinth's modpacks, or upload a `.mrpack` or a
  CurseForge server pack. The panel installs what the pack needs and only its server-side
  files, and never runs anything from a pack.
- **Modpack** on the Maintenance tab updates the pack, with a backup first. The world, settings
  and your own mods stay.
- **Mods and the catalog** follow the server's type, and **Server type** changes to and from
  the new types.

[Release notes](../../../release-notes/v1.20.0.md)

## 1.19: change a server's type in place *(November 2026)*

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/change-type-preview.png"><img src="../images/change-type-preview.png" alt="Preview of changing a server from Paper to Fabric"></picture>

- **Server type** on the Maintenance tab: move a Java server between **Vanilla, Paper and
  Fabric** and keep the world, port, settings and players. A preview comes first, a backup
  always, and the old type comes back by itself if the new one doesn't start.
- **Undo type change** returns to the old software and the world from before.
- **Mods and plugins** are set aside, and the same project's build for the new type is offered.
- **Roll back the last update:** Java updates back up first and can be undone.
- Backups show **Made by** (type and version), and a newer world isn't restored onto an older
  server.

[Release notes](../../../release-notes/v1.19.0.md)

## 1.18: helpers with their own access, and SFTP *(November 2026)*

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/user-servers.png"><img src="../images/user-servers.png" alt="What a user account may do on each server"></picture>

- **Per-server permissions:** **Users → Servers** sets what a user account may do on each
  server (view, console and chat, start/stop/restart, players, files, mods and plugins,
  settings, backups), with **Moderator** and **Co-owner** presets. Users see only their servers.
- **SFTP** for FileZilla or WinSCP, off until you turn it on under **Panel Settings → SFTP**:
  sign in as `account.server` with your password or an **SSH key**, and reach only that
  server's folder.
- Existing user accounts keep what they could do; new ones start with no servers.

[Release notes](../../../release-notes/v1.18.0.md)

## 1.17.2: advanced options on New server *(November 2026)*

- **Advanced options** under New server, all optional: the name and port, a **Paper build** or
  **Fabric loader**, **Vanilla snapshots**, the **Java** to run on, the **heap**, **hard memory
  and CPU limits**, **startup flags** (Aikar's flags, plus extra flags for admins), the
  **world** (seed, type, folder) and the common **settings** (MOTD, game mode, difficulty,
  players, whitelist, operators).
- Everything is checked **before anything is downloaded**.
- **Startup flags** can be changed later under **Maintenance → Java**, and stay through
  updates, Java changes, restores and moves.

[Release notes](../../../release-notes/v1.17.2.md)

## 1.17.1: why did it crash? *(November 2026)*

- **Last crash** on a server's Overview: when it crashes or won't start, the cause in plain
  words (missing dependency, mod for another version, wrong Java, port in use, out of memory,
  EULA, damaged world) and the likely mod or plugin, with the log's error lines highlighted.
- **Turn off and restart** the suspected mod or plugin, or **Undo the last mod update**, in one
  click (admins). Nothing changes without a click.
- **Crash alerts say why**, and **Needs attention** links to the card.
- The **RedstonePanel logo** opens the project website.

[Release notes](../../../release-notes/v1.17.1.md)

## 1.17.0: server performance and tuning *(November 2026)*

- **Performance** on each server's Overview: TPS and MSPT, memory against its heap and limit,
  players, and **Held back by its limits** when a limit is biting.
- **History charts** for 24 hours and 7 days, for every server and for the machine on the
  dashboard, and a **TPS** column in the server list.
- **Memory and limits** under **Maintenance**: the Java heap, and optional hard memory and CPU
  limits per server.
- **Suggestions** based on what was measured, never applied for you, and optional **low TPS**
  and **disk nearly full** alerts.

[Release notes](../../../release-notes/v1.17.0.md)

## 1.16.14: port forwarding, for players outside your home *(November 2026)*

- **🔀 Port forwarding** lists what to forward on your internet router for every server, and on
  a cluster for every machine with its LAN address: ports, TCP or UDP, and what each is for.
- **Step-by-step for pfSense** and other routers, a warning when two servers want the same
  outside port, and **Check from here**.
- **The phone menu shows every server**: on short phones it now scrolls as one page, with your
  account buttons after the last server.

[Release notes](../../../release-notes/v1.16.14.md)

## 1.16.13: less downtime for big worlds, and finding panels on the network *(November 2026)*

- **Pre-copy while it runs**, an option in the **Move** window: the world is copied while
  players stay on, then the server stops only while what changed is sent. The window says how
  long it was down.
- **Find panels on your network** under **🛡️ Settings → Cluster → Add a node**, with **Add to
  cluster** for each one found.

[Release notes](../../../release-notes/v1.16.13.md)

## 1.16.12: Bedrock that keeps up, and update alerts *(November 2026)*

- **Update available** on the dashboard, sidebar and a server's Overview when a newer
  Minecraft release, Paper build, Fabric loader or Bedrock version is out, with an optional
  webhook message.
- **Bedrock servers update themselves** if you turn on **Update automatically** under
  **Maintenance → Update Server**: players are warned, a backup is made, and a failed update
  is rolled back.
- **Bedrock saves before every stop**, so the last minutes of play are no longer lost on
  **Stop** or **Restart**.

[Release notes](../../../release-notes/v1.16.12.md)

## 1.16.11: backups off the machine, without a cluster *(November 2026)*

- **Copy backups to an SSH server or S3-compatible storage**, set up under **🛡️ Settings →
  Backup storage** and chosen per server on its **Backups** tab. Each copy is checked with
  SHA-256.
- **Keep backups by age** ("14 days") as well as by count, for local backups and for each
  storage.
- **Restore from a copy**, or bring a server back on a new machine with **New Server → From
  backup storage**.
- **Bedrock firewall fix:** servers using Bedrock's default NetherNet transport get TCP and
  UDP 7551 opened, and the panel follows **server.properties** edited by hand.

[Release notes](../../../release-notes/v1.16.11.md)

## 1.16.10: a panel that works on a phone *(November 2026)*

- **Every page fits a phone:** a ☰ menu instead of the sidebar, big **Start**, **Restart** and
  **Stop** buttons, tables as cards and full-screen dialogs.
- **Install it as an app** from your phone's browser over HTTPS, so it opens like any other
  app.
- **📱 Open on your phone** on the desktop shows a QR code of the panel's address.

[Release notes](../../../release-notes/v1.16.10.md)

## 1.16.9: newer Ubuntu, Debian, ARM64 and Raspberry Pi *(November 2026)*

- **Ubuntu 26.04 LTS and 26.10, Debian 13**, as well as Ubuntu 24.04, on x86-64 and ARM64.
- **Raspberry Pi 4 or 5** with the 64-bit Raspberry Pi OS, for Java servers. See
  [On a Raspberry Pi](installation.md#on-a-raspberry-pi) for memory, storage and cooling.
- **Bedrock is x86-64 only**, so it's greyed out on ARM64 machines and nodes; Bedrock players
  can join a Java server through Geyser.
- **The Java versions your system packages** (Debian has 21 and 25), with a note when a
  Minecraft version needs one it doesn't have.

[Release notes](../../../release-notes/v1.16.9.md)

## 1.16.8: backups on another cluster node *(November 2026)*

- **Also keep a copy on** another cluster member, from a server's **Backups** tab on the
  master. Each copy is checked with SHA-256 and kept to the same number as the server's own.
- **Restore from a copy** even after the original machine is gone: **Use a copy of another
  server's backup…** on a new server, then **Put back** and **Restore**.
- A failed copy shows under **Needs attention** and can send a webhook alert.

[Release notes](../../../release-notes/v1.16.8.md)

## 1.16.7: two-factor sign-in *(November 2026)*

- **A code from your phone after your password**, for panel and Linux accounts. Set it up
  under **🔑 Password** by scanning a QR code with any authenticator app.
- **Ten recovery codes** for a lost phone, and **Reset two-factor** for admins
  (`sudo redstonepanel reset-2fa NAME` on the server).
- **Require two-factor for admins**, an optional setting under **🛡️ Settings → Sign-in**.

[Release notes](../../../release-notes/v1.16.7.md)

## 1.16.6: a console that makes room *(November 2026)*

- **The console no longer hides the page.** While it's open, the page beside the sidebar ends
  above it, so buttons near the bottom of a tab can still be reached, and the sidebar's buttons
  stay visible.
- It's at most a third of the window's height, and when a click opens it, the button you
  clicked is scrolled back into view.

[Release notes](../../../release-notes/v1.16.6.md)

## 1.16.5: a gameplay port for each Bedrock server *(November 2026)*

- **Several Bedrock servers on one machine work again.** Since 1.16.4 every new Bedrock server
  used UDP 19132 for gameplay, so a second one clashed with the first. Each now gets its own,
  on the same number as its port (19132, 19134, …), which is also easy to forward on a router.

[Release notes](../../../release-notes/v1.16.5.md)

## 1.16.4: Bedrock settings fix *(November 2026)*

- **New Bedrock servers keep all their settings.** A newly created Bedrock server's
  `server.properties` had only its ports, so Configuration showed almost nothing to edit. It
  now has every setting from the official Bedrock download.

[Release notes](../../../release-notes/v1.16.4.md)

## 1.16.3: a server list that folds *(November 2026)*

A long server list, especially on a cluster, is now easy to tidy.

- **Click any heading** in the sidebar (Java Edition, Bedrock Edition or a cluster node) to fold
  it. A folded heading shows how many of its servers are online, and the browser remembers it.
- **Each cluster node's servers** get their own Java and Bedrock headings, like this machine's.

[Release notes](../../../release-notes/v1.16.3.md)

## 1.16.2: kick and ban, and a new look *(November 2026)*

Remove or ban a player with a click, and RedstonePanel now looks like itself.

- **Kick, ban and unban** in **Configuration → Whitelist & Access**: kick anyone online, ban
  and unban on Java (running or stopped), a **Banned** list, and Kick/Ban on each access log row.
  Bedrock has no ban list, so it gets kick only. By name, never by IP address.
- **A new look:** an original RedstonePanel logo and favicon, and warm stone greys with
  redstone-red accents in both the dark and light themes. **Redstone Red** is the new default
  accent; a palette you picked before is kept.
- **Stop** is now an outlined button, so it no longer looks like Restart.

[Release notes](../../../release-notes/v1.16.2.md)

## 1.16.1: a setup guide for new panels *(November 2026)*

A new panel now shows you how to get to a safe setup, right on the dashboard.

- **Set up RedstonePanel** (admins): four steps to create your first server, put every server on
  a backup schedule, choose HTTPS (or keep HTTP on a network you trust) and get crash alerts in
  Discord or any webhook. Each step opens the place where it's done.
- **Steps tick themselves** from what the panel can see, so work done elsewhere counts, and an
  upgraded panel only shows what's missing.
- **Hide guide** when you're done; **Panel Settings → Setup guide** brings it back.

[Release notes](../../../release-notes/v1.16.1.md)

## 1.16.0: move a server to another machine *(November 2026)*

Move a server to another machine in your cluster, or copy it, from the master's cluster page.
Nothing is deleted until you say so.

- **Move…** on every server of the 🌐 Cluster page (admins). The server stops, its whole folder
  is streamed to the other machine and checked byte for byte, and it starts there with the same
  name and ports when they're free, the Java it needs, its memory, backup and restart schedules
  and Phantom.
- **Nothing is lost.** The old machine keeps its files as a removed server marked "moved to …"
  until you click **Delete the old copy**. A move that fails undoes itself and starts the server
  where it was.
- **Copy…** a server, to another machine or the same one, without stopping it.
- **Templates** can be copied from the master to a node and from a node to the master.

[Release notes](../../../release-notes/v1.16.0.md)

## 1.15.0: manage every node from the master *(November 2026)*

Manage every node's servers from the cluster master: every tab, new servers on any node, and
real certificates for a master on the internet.

- **Every server, every tab, from the master.** Node servers are listed in the master's sidebar
  under the node's name and open with Configuration, Backups, Files, Mods, Java, Phantom and the
  rest. Uploads and downloads work through the master too.
- **Rights follow the master's accounts.** Master admins are admins on the nodes and master
  users are users. Both panels log each change as `[CLUSTER] user@master`.
- **New Server → Where.** Create a server on any node. Its template is copied over first, and
  the Java it needs can be installed there.
- **Real certificates** (certbot) for a master on the internet, and nodes with public
  certificates can join.
- **Automatic certificate renewal** 30 days before expiry, and **nightly encrypted cluster
  backups** (keeps 7).

[Release notes](../../../release-notes/v1.15.0.md)

## 1.14.2: who joined, who was turned away *(20 November 2026)*

See who joins your servers, who the whitelist keeps out, and edit the whitelist from the panel
(**Configuration → Whitelist & Access**). Names and IDs only, never addresses.
[Release notes](../../../release-notes/v1.14.2.md)

## 1.14.1: NetherNet-aware firewall and Phantom *(20 November 2026)*

The panel knows about Bedrock's NetherNet transport: it opens the right firewall ports, checks
them on the dashboard, and doesn't offer Phantom where it can't help.
[Release notes](../../../release-notes/v1.14.1.md)

## 1.14.0: a catalog of mods and plugins *(20 November 2026)*

**Find mods** and **Find plugins** became a catalog: bundles, a hand-picked starter set,
categories and sorting, and a details view that says exactly what Install will do.
[Release notes](../../../release-notes/v1.14.0.md)

## 1.13.2: Phantom from the panel *(20 November 2026)*

Bedrock servers on any port can show up under **Friends → LAN Games**: the panel installs and
runs Phantom LAN proxies for them. [Release notes](../../../release-notes/v1.13.2.md)

## 1.13.1: Java when it's needed *(20 November 2026)*

Java is installed when a server needs it, and only the versions your servers use stay
installed. The panel can update itself from the dashboard.
[Release notes](../../../release-notes/v1.13.1.md)

## 1.13.0: Modrinth and Hangar *(19 November 2026)*

Find, install and update mods and plugins from Modrinth and Hangar, inside the panel.
[Release notes](../../../release-notes/v1.13.0.md)

## 1.12.0: drop in mods and plugins *(19 November 2026)*

Add mods, plugins and Bedrock add-ons by dropping them on the server. Each is checked and put
in the right place. [Release notes](../../../release-notes/v1.12.0.md)

## 1.11.0: host dashboard *(18 November 2026)*

See the whole machine at a glance: the panel's empty screen became a dashboard with a
**Needs attention** list. [Release notes](../../../release-notes/v1.11.0.md)

## 1.10.0: edit files *(18 November 2026)*

A file manager and text editor for each server's folder: plugin configs, `ops.json`, mods and
more. [Release notes](../../../release-notes/v1.10.0.md)

## 1.9.0: more than vanilla *(18 November 2026)*

Paper and Fabric servers, on the Minecraft version you choose, each with the Java it needs.
[Release notes](../../../release-notes/v1.9.0.md)

## 1.8.1: only admins delete *(18 November 2026)*

Only admins can uninstall or purge a server. [Release notes](../../../release-notes/v1.8.1.md)

## 1.8.0: know what's happening *(18 November 2026)*

Discord and webhook notifications when a server crashes, scheduled restarts that warn players,
and crashed Bedrock servers come back by themselves.
[Release notes](../../../release-notes/v1.8.0.md)

## 1.7.0: scheduled backups *(18 November 2026)*

Back up worlds on a schedule, and put one back with a click.
[Release notes](../../../release-notes/v1.7.0.md)

## 1.6.0: restore removed servers *(18 November 2026)*

Bring back a server you uninstalled with **Keep World**.
[Release notes](../../../release-notes/v1.6.0.md)

## 1.5.0: clusters *(17 November 2026)*

Run several RedstonePanels from one: a master panel sees and controls the game servers on the
others. [Release notes](../../../release-notes/v1.5.0.md)

## 1.4.0: Bedrock connection diagnostics *(17 November 2026)*

Shows why Bedrock players can't connect, including Phantom proxies the panel didn't install.
[Release notes](../../../release-notes/v1.4.0.md)

## Earlier

1.0.0 to 1.3.1 (14–16 November 2026): the first releases, with Java and Bedrock servers as
systemd services, live chat over RCON, the `server.properties` editor, templates, export,
importing `.zip`, `.tar.gz` and `.tar` backups, and panel names. See
[all releases](https://github.com/qrussell/redstonepanel/releases).
