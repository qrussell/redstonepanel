[← Guide home](README.md) · [‹ 2. Sign in](02-sign-in.md) · [4. Create or import a server ›](04-create-or-import-a-server.md)

# 3. The dashboard

When no server is selected, the right side shows the state of this machine and everything the
panel relies on. It's what you see after signing in, and **📊 Dashboard** in the sidebar brings
it back. It refreshes every 10 seconds while the page is open.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/dashboard.png"><img src="images/dashboard.png" alt="The dashboard on a cluster master"></picture>

- **Set up RedstonePanel** (admins) comes first on a new panel: four steps to a safe setup.
  1. **Create your first server**: opens **➕ New Server**. If the firewall `ufw` is missing or
     off, it says so here, because the panel opens game ports only through `ufw`.
  2. **Back up your worlds**: a button for each server without a backup schedule, which opens
     its **Backups** tab ([Backups](09-backups.md#9-backups)).
  3. **Choose how the panel is reached**: **Turn on HTTPS** opens Panel Settings at
     **Connection**. On a home network you trust, **Keep HTTP, this is my home network** ticks
     the step instead.
  4. **Get told when something breaks**: opens Panel Settings at
     [Notifications](17-panel-settings.md#notifications).

  <picture><source media="(prefers-color-scheme: light)" srcset="images/light/setup-guide.png"><img src="images/setup-guide.png" alt="The setup guide on the dashboard, three of four steps done"></picture>

  Steps tick themselves from what the panel can see, so a step done from the command line or by
  another admin counts too. On a cluster node, joining the cluster ticks the HTTPS step; on a
  master, servers on the nodes count for the first step. The card goes away when every step is
  done. **Hide guide** hides it for every admin; Panel Settings → **Setup guide** shows it again,
  and is also where you can take back **Keep HTTP**.
- **Needs attention** comes first, and only lists what's wrong: a disk over 90% full, memory
  or swap nearly full, a failed or crash-looping server, a failed backup, a Java server whose
  Java isn't installed, a game port the firewall (ufw) blocks, a stopped Phantom proxy, a
  certificate expiring within 14 days, an unreachable cluster node, or a newer RedstonePanel
  in apt. Items about a server have an **Open** link.
- **CPU, Memory, Disk, Game servers**: use right now, with the load average, swap, the free
  space where the servers live, players online and network traffic.
- **History**: charts of the machine's CPU, memory, the disk holding the servers, and network
  traffic in and out, for the **Last 24 hours** (one point a minute) or the **Last 7 days**
  (15-minute averages). The panel measures every minute whether anyone is watching. Point at
  a chart, or touch it on a phone, to read a value.
- **Game servers**: one row per server with its state and uptime, CPU (a share of the whole
  machine), memory, players online and **TPS** (Java servers with RCON set up), folder size, backups and
  when the next backup and restart are due. Click a row to open the server. Folder sizes are
  measured in the background every 10 minutes, so a new server shows *measuring…* at first.
- **Host**: host name, Ubuntu release, kernel, uptime, time zone, addresses, the panel's
  version and whether an update is waiting.
- **Disks**: each file system holding the servers, backups and panel data, with free space.
- **Supporting services**: the panel itself, failed units, installed Java versions and which
  servers use each (with **Install** and **Remove**, see [Java versions](08-maintenance.md#java-versions)), `screen`, the firewall, Phantom proxies, backup and restart timers, HTTPS
  and its certificate, notifications, and the cluster.
- On a cluster master, **Cluster** adds a card per panel with its CPU, memory, disk, servers
  online and anything that needs attention. Nodes need RedstonePanel 1.11 or newer for this.

Visitors from a trusted local network who haven't signed in see the dashboard without
addresses, versions, certificates or settings.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/overview.png"><img src="images/overview.png" alt="Dashboard with a Java server selected"></picture>

The sidebar on the left holds everything that isn't about one server:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/sidebar-find.png"><img src="images/sidebar-find.png" alt="The sidebar: the rail of buttons, and Find a server filtering the list"></picture>

| Item | What it does |
| --- | --- |
| **RedstonePanel** logo, version and name | The redstone "R" logo, the panel's version (for example `v1.16.4`) and its name, such as **Survival Box**, so you can tell several panels apart. |
| **➕ New Server** | Create a server, import one, or restore a removed one. |
| **📊 Dashboard** | This machine's resources, services and what needs attention (above). |
| **🌐 Cluster** | On a cluster master: every panel's servers (see [Clusters](18-clusters.md#18-clusters)). |
| **🔀 Port forwarding** | Admins: what to set up on your internet router so players outside your home can join (see [Port forwarding](#port-forwarding)). |
| **🔗 Public pages** | Admins: a public page per server that tells players how to join (see [Join pages](#join-pages)). |
| **🖥️ Console** | The panel's live activity log. |
| **📋 Templates** | Saved server settings to reuse. |
| **Sort by** | Name A–Z, Z–A, or online servers first. |
| Server list | Every server, grouped by edition: green dot = running, grey = stopped, with its version and port. Click one to open it. On a cluster master, the master's own servers sit under its 🌐 name, marked (master), and each node's servers follow under the node's 🌐 name, grouped by edition the same way. A machine's name is its Panel name, or else its host name. Click a heading to fold it; a folded heading shows how many of its servers are online, and the panel remembers what you folded in this browser. |
| **♻️ N removed servers: restore** | Shown when servers were uninstalled with **Keep World**. |
| **👥 Users / 🛡️ Settings / 👤 Account** | Accounts and panel settings (admins), and changing your own password (panel accounts) and two-factor sign-in (all accounts). |

In the **top right corner** of every page (at the right end of the top bar on a phone) are two
small buttons, also saved in your browser:

- The **sun** or **moon** switches between light and dark mode with one click. The sign-in page
  has it too.
- The **colored dot** picks the accent color: **Redstone Red** (the default), Diamond Blue,
  Emerald Green or Amethyst Purple.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/accent-color.png"><img src="images/accent-color.png" alt="The accent color choices under the colored dot, beside the sun/moon switch"></picture>

## Port forwarding

Players on your home network join with the machine's LAN address. Players anywhere else reach
your internet address, so your internet router (pfSense, or the box from your provider) has to
pass each game port on to the right machine. **🔀 Port forwarding** (admins) lists exactly what
to forward, for every server on this panel and, on a cluster master, on every node, with each
machine's LAN address. This is about the router in front of your machines; the panel already
looks after the firewall (`ufw`) on each machine.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/port-forwarding.png"><img src="images/port-forwarding.png" alt="The Port forwarding page on a cluster master"></picture>

- **Your internet address**: type your router's WAN address, or a dynamic DNS name for it.
  **Ask the router** asks your own router with NAT-PMP or UPnP (on pfSense: Services > UPnP &
  NAT-PMP, off by default). The panel never asks an outside "what's my IP" website. If the
  address starts with 100.64 to 100.127, your provider shares it between customers (carrier-grade
  NAT) and port forwarding can't work; a private address (192.168.x.x, 10.x.x.x) means a second
  router in front of yours.
- **Forward these**: one line per forward: outside port, protocol, the machine's LAN address and
  inside port, and what it's for. **Copy as text** copies the list.
  - Java: TCP on the server port. If they're set up, also Geyser (UDP, Bedrock players on a
    Java server) and Simple Voice Chat (UDP).
  - Bedrock 1.26.50 and later (NetherNet, the default): TCP on the server port and UDP on its
    `server-udp-ports` (the panel sets both to the same port). Keep the outside and inside port
    the same. Bedrock with `transport=raknet`: UDP on the server port.
- **Two servers want the same outside port**: with one internet address, each outside port can
  go to only one server. Two servers on different machines that both use 25565 can't both be
  forwarded; give one another port in its **Configuration** tab, or turn on **Open on router**
  below, which gives the second one another outside port on the router. With **A proxy routes
  Java players by name** on (Server names), Java servers sharing 25565 aren't a clash.
- **Open on router (UPnP)** *(1.33.4, off by default)*: the panel makes the forwards on your
  router itself, with UPnP, and renews them. Tick it for each machine (on a cluster master, the
  nodes are listed too; each machine asks the router for its own, since a router only lets a
  device forward ports to itself). Every server keeps its own port: when another machine already
  has that port on the router, this one gets the next free outside port, for example outside
  25566 to Batman's 25565. Join pages, the Discord server list and Server names (its SRV record,
  so Java players still type just the name) show the outside port. A Bedrock server (1.26.50 and
  later) is told your internet address and the outside gameplay port in its `server-udp-ports`
  (`address:outside:inside`, the address from the router, kept up to date when it changes), and
  needs one restart from the panel each time that changes. An outside port or a port range you
  type into `server-udp-ports` is kept; the panel only keeps the address current. Saving
  server.properties in the panel updates the router at once; an edit made outside the panel is
  picked up within about 2 minutes. Without the address, players outside
  get as far as the trust prompt and then the connection error. Untick **Java game ports too** where a proxy such as HAProxy
  takes 25565. Turning it off removes only the forwards the panel made and puts
  `server-udp-ports` back.

  On **pfSense**: Services > UPnP IGD & PCP (UPnP & NAT-PMP on older versions): tick **Enable**
  and **Allow UPnP Port Mapping**, External Interface WAN, Interfaces LAN, tick **Default deny**
  and add one ACL line per machine, which **How to set it up** writes for you, for example
  `allow 1024-65535 192.168.1.20/32 19132-25565`. The forwards show under Status > UPnP IGD &
  PCP. For Bedrock, also go to Firewall > NAT > Outbound, switch to **Hybrid Outbound NAT**, and
  add a rule per machine with Bedrock servers: Interface WAN, Source that machine's address `/32`,
  **Static Port** ticked. It keeps the gameplay port the same on the way out. A router with UPnP off, or a second router in front (double NAT, carrier-grade NAT), still
  needs the forwards by hand.

  <picture><source media="(prefers-color-scheme: light)" srcset="images/light/port-forwarding-router.png"><img src="images/port-forwarding-router.png" alt="Open on router: a forward for each machine, one of them on another outside port because another machine has the usual one"></picture>
- **A router that looks like pfSense or OPNsense** *(1.34.3)*: when the router's UPnP answer shows a
  FreeBSD miniupnpd and a machine has a Bedrock server, a note under your internet address shows the
  static-port outbound NAT rule that machine needs. Nothing else changes.
- **Check from here** connects to your internet address from this machine and, for Java and
  RakNet servers, asks the server for its name so it can tell when the wrong server answered.
  It only works when the router loops connections back inside (pfSense: **NAT Reflection**);
  "No answer" doesn't prove a forward is wrong. The real test is a phone on mobile data.
- **How to set it up**: step-by-step for **pfSense** (Firewall > NAT > Port Forward, with the
  exact values for each rule, and TCP/UDP in one rule where a port needs both) and for **other
  routers**. Give each machine a fixed address first (a DHCP static mapping or reservation), or a
  forward stops working when its address changes.
- **Only if you need them**: Query (UDP), for server-list websites.
- **Leave these closed**: RCON, NetherNet LAN discovery (UDP 7551) and Phantom are for the home
  network only. The panel's own port is listed as optional and not recommended: a VPN into
  your home (pfSense has WireGuard and OpenVPN) is safer than putting the panel on the internet.
  If you do forward it, use HTTPS and two-factor sign-in for every admin.

Nodes older than 1.16.14 show only their game ports, with the address the master knows them by.

### Nodes at other places *(1.29.2)*

A cluster node doesn't have to be in your home: it can be a VPS, at a friend's house or on a second
internet line, behind a router of its own. Its servers are then reached on **that** address, so
the master needs to know it. On a cluster master, **Nodes at other places** shows each node's
public address and where its servers are reached:

- **Find it by itself** (the default): every 5 minutes the master asks each node, and the node
  looks it up on its own network card (a VPS has its public address there), then from its router
  (NAT-PMP or UPnP, as **Ask the router** does) and, only when you use [Server names on
  Cloudflare](#server-names-on-cloudflare-129-host-names-1291), from Cloudflare. A node whose
  address is the same as the master's is at home and changes nothing. **Ask the nodes now** asks
  straight away. A node that misses one answer keeps its last address.
- **Same as this panel's**: always the master's address.
- **Always use this address**: type the node's public IPv4 address, from its router's status
  page or the VPS provider's.

This is the same choice as the node's row under **Settings → Server names**: change it in either
place. When a node is somewhere else, its servers' **join pages** (still served by the master) show
the node's address (or its host name on Cloudflare), **Forward these** marks its lines "its own
router", **How to set it up** says those forwards go on the node's router, and two servers at
different addresses no longer clash over a port. **Check from here** tries a node's forwards at its
own address. A node that can't tell (its router answers neither NAT-PMP nor UPnP, or it runs an
older RedstonePanel) keeps the master's address until you type one. To join such a node to the
cluster, see [A node on another network](18-clusters.md#18-clusters).

### A panel in Docker: This machine on your network *(1.41.2)*

A panel [running in Docker](guides/run-the-panel-in-docker.md) on a Mac (Docker Desktop or OrbStack)
or a NAS sees only Docker's own network, such as 192.168.65.3, with no router. Players can't reach
that address, and UPnP can't find the router from there. On such a panel, Port forwarding starts
with **This machine on your network**:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/port-forwarding-docker.png"><img src="images/port-forwarding-docker.png" alt="This machine on your network: boxes for this machine's and the router's addresses, with a warning until they are set"></picture>

- **This machine**: the address your router knows this computer by (on a Mac: System Settings >
  Wi-Fi or Network > Details), for example 10.0.0.214. Give it a fixed address on the router
  (a DHCP reservation) so it doesn't change.
- **Router**: your router's address, for example 10.0.0.1.

Click **Save**. **Forward these**, the join pages' **At home** line and **Open on router** then use
them; UPnP is asked at the router's address. Servers keep their usual inside ports; with **Open on
router**, only the router's outside port moves when another machine already has it. On a cluster
master, a node that runs the panel in Docker and hasn't set its addresses is pointed out under
**Forward these**: set them on that node's own dashboard. Installed panels (Linux, Windows) find
their addresses by themselves and don't show the card.

### Port check

The top of the page (since 1.23.1) compares every port the servers and the panel need with what
is really using each port on the machine (on a cluster master, on every member). It catches
what can happen outside the panel: another program on a server's port (a Docker container, a
server started by hand, another panel), two servers edited by hand onto one port, a mod or plugin
the panel doesn't know opening a port, and a server set to the panel's own port.

- **Who holds a port** is named, so you can change or stop that program yourself: its name,
  process id, path and command line (which often shows the port setting itself), the systemd
  unit or Windows service it runs as, or the Docker container and its published port. A Java or
  Bedrock server the panel didn't start is recognised as one. The panel never stops or changes
  another program. When nothing visible holds a port (Docker publishing it through firewall rules
  only, or the Windows HTTP service), it says so and gives the command that shows more.
- **Fixed by itself**, because nothing outside the machine relies on them: RCON and Query ports,
  the known mods' ports above (now also when another program holds them), and a port a mod the
  panel doesn't know opened, when exactly one line in that server's `config` or `plugins` files
  sets it. **Needs attention** says what moved until the server restarts.
- **Move to a free port** moves a server's game port (with its IPv6, Query and gameplay ports)
  to the next free one, stops and starts the server if it was running, opens the new port in the
  firewall and tells you what to change on your router. The join page follows by itself.
- **Starting** a server from the panel while another program holds its game port is refused with
  the reason, instead of the server crashing and restarting over and over.
- Ports a server opened through a mod the panel doesn't know are listed and remembered, so no
  new server or mod is given them.
- **Check the router** reads the router's forwards over UPnP and says which point to the wrong
  machine or port, are turned off, or lead to a port no server uses now. pfSense lists only the
  forwards UPnP made, not the ones under Firewall > NAT > Port Forward.
- Problems also show under **Needs attention** with a **Port check** link, the **Last crash** card
  links here when a port was taken, and the `port_conflict` webhook (Panel Settings >
  Notifications, on by default) sends each new problem once.
- `sudo redstonepanel ports` prints the same list on the command line, also while the panel is
  stopped (for example when another program took the panel's own port).

## Community page

**Public pages** (called **Join pages** before 1.38) has two tabs. **Community page** is the front page
for the whole community, served by the same public port as the join pages: a welcome, the servers with
their status and Copy buttons, a **Join our Discord** button, the rules, questions and answers, and
(optionally) the latest announcements from a channel of your Discord. Nothing is public until you
turn it on.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/community-page.png"><img src="images/community-page.png" alt="The Community page tab of Public pages in the panel"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/community-public.png"><img src="images/community-public.png" alt="The Community page, as a visitor sees it"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/community-header.png"><img src="images/community-header.png" alt="The Community tab: name, style, logo and welcome text, with its Save button"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/community-servers.png"><img src="images/community-servers.png" alt="The Community tab: the server list layout"></picture>

- **Style and colour**: Redstone, Clean or Compact; five colours. All three follow the visitor's light or dark
  setting, and an **Auto / Light / Dark** button in the header lets a visitor pick (kept in their browser only).
  Every text you type is shown as plain text.
- **Sections**: servers, addresses, Discord button, get-started steps, rules, questions and the
  small "Community page by RedstonePanel" link can each be turned off.
- **Discord**: **Invite link** is a dropdown, the same list as a join page's **Discord buttons**: the invite
  links made under **Panel Settings**, **Discord**, **Discord access**, grouped by what they give. **Same as
  the first join page** (the default) uses the first listed join page's server button, **Custom link…** takes
  any `https://discord.gg/...` invite, and **Make a link for this…** opens Discord access. If a picked link is
  deleted, the page falls back to the first join page's button until you pick another. A link typed before
  1.38.8 shows as **Custom link…**.
- **Servers** shown are the ones whose join page is on, listed and open to anyone. **Layout** picks a grid with as many columns as fit, a grid of 1 to 4 columns, or a list with one row per server (phones always use one column).
- **Ports and how to connect** (optional, under the servers): a few lines of your own, such as "Java uses 25565, Bedrock 19132, at home use the LAN address". Ports themselves come from each server and its join page address; this text is for anything players need to know about them. It is also in the JSON as `connect_note` and shown on a backup site.
- **Link previews**: with your own logo uploaded and an https join address, links to the page show the logo in Discord and other chat apps.
- **Announcements**: pick a channel; the panel's Discord bot reads the newest messages (read-only,
  it needs View Channel and Read Message History) and refreshes them every two minutes. Mentions are
  shown as plain words and never ping anyone.
- **Address**: type the page's address **once** (a host name on any domain, such as `community.example.org`;
  a pasted web address is cut down to the name). The saved copy, the summary for a website of your own,
  the public link, the Cloudflare route and the proxy lines all use it. Leave it empty to use the join
  pages' own address (`/join/_community`, or the bare name with **Make it the home page**). Then pick how
  people reach it: **A.** Cloudflare Tunnel, where the panel adds the route and DNS record when the name
  ends in your Cloudflare domain; **B.** HAProxy (or another proxy) on port 443, with the lines shown for
  your name; **C.** your own domain and router, with no proxy and no Cloudflare: an A record at your domain
  host and port 443 forwarded to the join pages port (or HTTPS on the join site with a certificate for the
  name). **Check it works** asks the address the way a visitor would and says in plain words whether DNS,
  the connection or the proxy is the problem. A Cloudflare Tunnel name must never be the game address: it
  would stop the game ports.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/community-address.png"><img src="images/community-address.png" alt="Where the Community page lives: the one address, how people reach it, and the summary for a website of your own"></picture>

**Which way for which name?** The name players type in Minecraft (for example `minecraft.example.org`)
stays a **DNS-only** record that points at your public address, so the game ports keep working. To
show the Community page on that same name, let HAProxy choose by host name on port 443 and send web
visits to the join site (the panel shows these lines with your values, under *Show the HAProxy
lines*):

```
frontend https_in
    bind :443 ssl crt /etc/haproxy/certs/
    mode http
    option forwardfor
    acl redstonepanel_host hdr(host) -i minecraft.example.org
    acl redstonepanel_path path /
    acl redstonepanel_path path /join
    acl redstonepanel_path path_beg /join/
    use_backend redstonepanel_join if redstonepanel_host redstonepanel_path

backend redstonepanel_join
    mode http
    server panel 10.0.0.36:8444 check ssl verify none
```

A **separate sub-domain** such as `community.example.org` needs none of this: enter it in the
Address box and the panel adds the route to your Cloudflare Tunnel and creates the DNS record.

**A website of your own.** A static site (GitHub Pages or any host) can show your community even
when your servers are down, with no key or secret in it. The panel offers the page as data at
`/join/_community.json` (the same things the public page shows, nothing else). List the site's
address under *Sites allowed to read it* and the site can read it from the browser. Turn on
*Keep a saved copy in a git repository*, enter the repository's https address, a branch, a file
name and an access token with write access, and the panel commits a copy (status, players and
announcements left out, so it changes only when you change something). The site reads the live
summary first and the saved copy when the panel doesn't answer. It works with any git host
(GitLab, GitHub, Gitea) and needs `git` on the panel's machine. The token is kept on that machine
only, never shown again, and given to git through its environment, not a command line.

**On WordPress?** The free **RedstonePanel Community** plugin shows the Community page on your WordPress site (a block, a shortcode or Divi modules, with live status and a saved copy for when the panel is down). Download `redstonepanel-community-<version>.zip` from the [latest release](https://github.com/qrussell/redstonepanel/releases/latest) and follow [Show your community page on a WordPress site](guides/wordpress-plugin.md). The Community tab links to both under **A website of your own**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/community-website.png"><img src="images/community-website.png" alt="The Community tab: A website of your own, with the WordPress plugin, the summary address and the saved copy"></picture>

Guides: [the WordPress plugin](guides/wordpress-plugin.md), [a backup community page](guides/community-backup-site.md) and the [community summary (JSON) reference](guides/community-json-reference.md) for building it into another site.

## Join pages

Telling a new player how to join usually means a message with the address, the version and,
for a modded server, which mods to get. **🔗 Public pages** (admins) gives each server a public
page that says all of it and keeps itself up to date: whether the server is online, how many
are playing, the address to type, the Minecraft version, and for a modpack server the exact
pack to install.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-page.png"><img src="images/join-page.png" alt="A server's join page, as a player sees it"></picture>

Nothing is public until you turn it on, twice: the port, and then each server's page.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-pages.png"><img src="images/join-pages.png" alt="The Join pages page in the panel"></picture>

- **The public port** (8444 unless you change it). Join pages have a port of their own, so you
  can forward that one port on your router and keep the panel off the internet. The port
  answers nothing but the join pages: there is no sign-in page on it and none of the panel.
  It uses HTTPS with the panel's certificate when the panel does. The panel opens the port in
  this machine's firewall; for players outside your home, forward TCP 8444 on your router too
  (see [Port forwarding](#port-forwarding)).
- **Also list the public pages at /join** adds a page that lists them. Off, a page is found
  only by its own link. The list wears the Community page's header (your logo, name, colours and
  Discord button, with a **Server join pages** menu), so the list and the Community page read as one website.
  With the Community page off it gets a plain header.
- **Show the site menu on each server's page** puts that same header on every server's join page.
  Off (the default), a server's page stands alone, which suits a link given to one person.
- **Open a server's page in a new tab** (on by default) applies to links from the list, the menu and the
  Community page.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-public-port.png"><img src="images/join-public-port.png" alt="The public port card in Public pages, with the site menu and new tab switches"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-list.png"><img src="images/join-list.png" alt="The list of join pages at /join, with the Community page's header"></picture>

- **Servers**: press **Set up** next to a server, tick **Make this server's join page
  public** and **Save page**. The link appears under the server, with **Copy link** to send
  to your players.
  - **Link name** is the end of the link, for example `/join/survival`. Under it is the page's
    whole web link, which uses the join pages' address (the Cloudflare Tunnel's join name when
    there is one).
  - **Server address in Minecraft** is what players type under **Multiplayer → Add Server**: the
    game server, not the page's web link, so it can differ from it (for example
    `minecraft.example.org` for the game and `join.example.org` for the page). *(1.33.2)* Leave it empty to use your internet address from **🔀 Port
    forwarding** with the server's own port. Type one here for a server with its own name, and
    add `:port` when your router shows a different port outside. The panel never publishes an
    address it worked out by itself: with no address anywhere, the page asks players to get it
    from you. *(1.33.4)* A visitor on the server's own home network also sees **At home** with
    the machine's LAN address and the server's own port, since many routers don't loop the public
    address back inside (pfSense never does for forwards made over UPnP). Nobody else sees it.

    <picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-page-addresses.png"><img src="images/join-page-addresses.png" alt="A join page's form: the Link name with the page's whole web link, set by Cloudflare Tunnel, and the Server address in Minecraft"></picture>
  - **Unlisted** gives the page a long random link instead of the link name, for a
    friends-only server. It can't be guessed and never appears in the list. **Make a new
    link** replaces it; the old link stops working.
  - **Show who is playing** adds the players' names. Off, only the number is shown.
  - **Let visitors start the server** *(1.26)* shows a **Start the server** button on the page
    while the server is stopped or asleep, so a friend can start it without an account. The
    page then says **Starting** and turns **Online** when they can join. Anyone who can open
    the page can press it, so it's off by default: the panel starts a server at most once every
    2 minutes from its page, and each visitor at most 3 times an hour. On a page open to
    anyone it never stops a server; pair it with [Sleep mode](08-maintenance.md#sleep-mode) so it stops by itself
    again when nobody plays. To let only some people start it, or let moderators stop it, see
    [Who can see a join page](#who-can-see-a-join-page-128).
  - **A note for players** and **a link of your own** (a Discord invite, a website) appear at
    the top of the page. *(1.38.8)* The link is a dropdown, like the **Discord buttons**: pick one of
    the invite links from **Discord access**, each with its description (which role it gives), or
    **Custom link…** to type any `https://` link. A picked invite's button says **Join our Discord**
    unless you name it. If the invite is deleted later, the button disappears until you pick another.
  - **Where players get the mods** (mod servers). A server made **From a modpack** on Modrinth
    links to that exact pack version by itself, with an **Open in Modrinth App** button and
    steps for Modrinth App and Prism Launcher. Any other mod server offers its
    [player pack](12-mods-plugins-and-add-ons.md#player-packs) *(1.21.6)*: a download made from the server's own mods. A
    link pasted here is shown only when the player pack is off.

What a page shows depends on the server:

| Server | The page says |
| --- | --- |
| Vanilla, Paper, Purpur | The address, the Minecraft version, "No mods are needed", and how to add the server in the game. |
| Paper or Purpur with Geyser | The same, and the address and port for Bedrock players. |
| Fabric, Quilt, Forge, NeoForge | The loader and version, the modpack to install (see above), and how to join with a launcher that handles mods. |
| Bedrock | The address and port, an **Add this server to Minecraft** button for phones, tablets and Windows, and the steps by hand. |

<img src="images/phone-join-page.png" width="280" alt="A join page on a phone">

A page never shows a LAN address, the machine's or a node's name, a folder, the panel's
version, account names or the list of plugins. A page open to anyone sets no cookies and has
no forms. The server is asked for its player count at most once every 30 seconds, however many
people look.

On a cluster master the list includes the servers on every node, and the master serves their
pages; nodes open nothing. A node's own join pages belong to that node's admin and can't be
turned on from the master. If a node can't be reached, its servers' pages stay up and say
offline.

### Who can see a join page *(1.28)*

**Who can see this page**, in a server's join page settings, decides who sees how to join and
who may press **Start** and **Stop**:

- **Anyone with the link**: as before, no sign-in.
- **Anyone who signs in**: visitors sign in first. Everyone signed in sees how to join, and can
  press **Start the server** if **Let visitors start the server** is ticked. Nobody gets **Stop**
  in this mode, and role rows don't count.
- **Signed in, by permission**: you choose, row by row, who may **See how to join**, **Start**
  and **Stop**. Rows add up. A row can be anyone who signs in, a panel account, panel accounts
  by their permissions on this server (**View** lets them see, **Start only** lets them start,
  **Start/stop/restart** lets them start and stop, as set on the [Users](16-users.md#what-a-helper-may-do)
  page), anyone in your Discord
  server, a Discord role, or **Visitors who aren't signed in**. That last row lets everyone with the
  link see the page and press **Start** without signing in, while signing in adds what other rows
  give (for example **Stop** for moderators); it can never give Stop. Panel admins can always do
  everything. For example: anyone in
  your Discord server sees the address and may start the server, the **Moderators** role may
  also stop it.

Visitors sign in **with a panel account** (from the Users page; a plain account with no server
permissions is enough for a player), **with Discord** (once
[Sign in with Discord](17-panel-settings.md#sign-in-with-discord-128) is set up), or either. Discord is optional: a page
that needs sign-in works with panel accounts alone. This computer's own Linux or Windows
accounts can't sign in on a public page, and the page's sign-in is never a panel sign-in: it
only opens join pages.

**Must be in our Discord server** turns away Discord visitors who aren't in it. They see the
**Discord invite link** you paste (shown as **Join our Discord**; make one that never expires)
and can come back once they joined. Someone who signs in but may not see the page is told so,
with the same invite.

**Stop** asks first when people are playing. The page refuses to stop a server while a backup,
a restore or an update runs, and stops it at most once every 2 minutes. Each signed-in visitor
may press **Start** 5 times an hour. Starts and stops from a page are in the panel log with who
pressed them, for example `[JOIN] discord:Steve (Discord user id) (from 203.0.113.7) stopped
survival from its join page.`

A page that needs sign-in uses a cookie that is only for the join pages and lasts 12 hours.
Discord roles are checked again every 10 minutes through the [/start bot](17-panel-settings.md#discord-start) when it
is in your Discord server; without it, Discord visitors sign in again after 30 minutes. A Discord
account that leaves your Discord server or loses its role loses what the role gave. The sign-in
form only accepts posts from the page itself. Panel sign-in limits apply to it too, and panel accounts with
two-factor sign-in on are asked for their code.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-access.png"><img src="images/join-access.png" alt="Who can see this page: signed in, by permission; anyone in our Discord server may see and start, the Moderators role and panel accounts by their permissions may also stop"></picture>

### Join pages through a proxy (HAProxy or Cloudflare) *(1.21.9)*

Already run HAProxy (for example the HAProxy package on pfSense) or Cloudflare for your
website? Then players can open the join pages on your own domain and certificate, like
`https://play.example.com/join/survival`. The proxy sends every path that starts with `/join` to
the panel's join port. The port itself keeps working as before.

In **🔗 Public pages**, under **Through a proxy (HAProxy or Cloudflare, optional)**:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/join-pages-proxy.png"><img src="images/join-pages-proxy.png" alt="The Through a proxy section of Join pages, with the HAProxy settings to copy"></picture>

- **The proxy's address**: the address HAProxy or a Cloudflare Tunnel connects to the panel
  from. On pfSense that's its LAN address, for example `10.0.0.1`; for `cloudflared` on the
  panel's own machine it's `127.0.0.1`. Only requests from this address may say which player
  they are for (the `X-Forwarded-For` header). That keeps a separate request limit for each
  player instead of one shared limit for everyone behind the proxy. Anyone else who sends the
  header is ignored, so nobody can use it to get around the limit.
- **Address players open**, for example `https://play.example.com`. The panel uses it for every
  join link it shows (this page, the Mods tab, the map, Discord) and for Sign in with Discord on
  join pages. Leave it empty to keep using your Port forwarding address with port 8444. *(1.33.1)*
  With a join pages' name on the **Cloudflare Tunnel** card, the tunnel sets it: the box shows
  **Set by Cloudflare Tunnel** with a link to that card, and your own address comes back if you
  remove the tunnel's join name.
- **Cloudflare's proxy (orange cloud) sends players here**: for a domain proxied by Cloudflare
  with a port forwarded on your router. Requests from Cloudflare's own addresses may then name
  the player (the `CF-Connecting-IP` header). The panel ships Cloudflare's list of addresses and
  refreshes it from cloudflare.com once a day. Not needed for a Cloudflare Tunnel.
- **Only through the proxy** makes the join port refuse everyone but the proxy (and Cloudflare,
  when that's on). With a tunnel or HAProxy, don't forward 8444 on your router then.
- **HAProxy settings to copy** and **Cloudflare Tunnel settings to copy** show the lines to
  paste, already filled in with this panel's address and port.

**HAProxy on pfSense** (**Services > HAProxy**):

1. **Backend** tab, **Add**: name it `redstonepanel_join`. Under **Server list**, add a server
   with this panel's LAN address and port `8444`. Tick **Encrypt (SSL)** when the panel uses
   HTTPS, and leave **SSL checks** off, because the panel's own certificate is self-signed.
   Under **Health checking**, choose **HTTP** and set **Http check URI** to
   `/join/assets/join.css`.
2. **Frontend** tab: open the HTTPS frontend that already serves your domain. Under **Default
   backend, access control lists and actions**, add an ACL named `join` with **Path starts
   with** `/join`, and an action **Use Backend** `redstonepanel_join` for the ACL `join`.
   Make sure **Use "forwardfor" option** is ticked.
3. **Apply Changes**, then enter pfSense's LAN address as **The proxy's address** in the panel.

**Cloudflare Tunnel** (no port forwarding at all):

1. In the Cloudflare dashboard, open your tunnel (**Networks > Tunnels**) and add a **public
   hostname**: your domain, path `^/join`, service type **HTTPS** (or **HTTP** when the panel
   uses HTTP) and URL `localhost:8444` when `cloudflared` runs on the panel's machine, or the
   panel's LAN address with port 8444 when it runs elsewhere. Under **Additional application
   settings > TLS**, turn on **No TLS Verify**, because the panel's certificate is
   self-signed. A tunnel run from a `config.yml` file takes the lines from **Cloudflare Tunnel
   settings to copy** instead.
2. In the panel, enter the address `cloudflared` connects from as **The proxy's address**
   (`127.0.0.1` on the same machine), and tick **Only through the proxy**.

**Cloudflare's proxy (orange cloud) with port forwarding**: Cloudflare carries only some
ports, and 8444 isn't one of them. Forward a port it does carry, such as 8443 or 2053, on your
router to the panel's port 8444, set the **Address players open** to
`https://play.example.com:8443` (or leave out the port when you forward 443), and tick
**Cloudflare's proxy (orange cloud) sends players here**. Set Cloudflare's SSL/TLS mode to
**Full**, because the panel's certificate is self-signed.

On a cluster, point the proxy at the master only. It serves the pages of every node's servers.

### Cloudflare Tunnel, set up by the panel *(1.29)*

With `cloudflared` running, the panel can set up the tunnel itself, for the join pages and for
the panel: **🛡️ Settings → Cloudflare Tunnel**. You pick a domain and two names, like
`play.example.org` for the join pages and `panel.example.org` for the panel, and the panel adds
the tunnel's routes and the DNS names, and keeps them in step when its ports or HTTPS change.
Players and you then open them from anywhere with a real certificate, and nothing needs
forwarding on the router for them. Game ports still do (see Port forwarding): a tunnel carries
web pages only. SFTP stays a forwarded port too.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cloudflare-tunnel.png"><img src="images/cloudflare-tunnel.png" alt="The Cloudflare Tunnel card: a tunnel the panel set up, the panel's and join pages' names, and a node dashboard"></picture>

#### Making the API token

The panel uses a **profile API token** with two permission policies: one for your **account**
(tunnels and Access belong to the account) and one for your **domain** (DNS names belong to the
zone). A token with only a zone policy can't make or change tunnels, however many zone
permissions it has.

1. In the Cloudflare dashboard open **My Profile → API Tokens → Create Token**, and press
   **Get started** next to **Create Custom Token**. Give it a name, like `RedstonePanel`.
2. **Account policy.** Under **Permissions**, set the first row to:
   - **Account** · **Cloudflare One Connector: cloudflared** · **Edit** (older dashboards call it
     **Cloudflare Tunnel**). The panel uses it to make the tunnel, get its token, change its routes,
     check its health and delete it.
   - Only if you'll use Cloudflare Access: press **+ Add more** and add **Account** ·
     **Access: Apps and Policies** · **Edit**.
3. **Zone policy.** Press **+ Add more** and add:
   - **Zone** · **Zone** · **Read**: to find your domain when you save the token;
   - **Zone** · **DNS** · **Edit**: to add and remove the panel's DNS names.
4. **Account Resources:** **Include** → your account (the one your domain is in). Without this the
   account permissions do nothing.
5. **Zone Resources:** **Include** → **Specific zone** → your domain (for example
   `example.org`).
6. Leave **Client IP Address Filtering** empty, or add this machine's public address. Set a **TTL**
   if you want the token to expire (then paste a new one before it does).
7. **Continue to summary.** It must show two lines: one starting with your **account** and listing
   Cloudflare One Connector: cloudflared: Edit (and Access: Apps and Policies: Edit), and one
   starting with your **domain** listing Zone: Read and DNS: Edit. Press **Create Token** and copy
   it (Cloudflare shows it once).
8. Paste it into **🛡️ Settings → Cloudflare Tunnel → Cloudflare API token** and press **Save**. It's
   kept on this machine only, never shown again.

Nothing else is needed: extra permissions only make the token more powerful if it ever leaks.

**Starting from nothing: Set up a tunnel.** Paste the API token (see *Making the API token* above), choose the domain and the
names, and press **Set up a tunnel**. With no commands to run, the panel:

1. installs `cloudflared` from Cloudflare's own package source: its signed apt repository
   (`pkg.cloudflare.com`) on Linux and the Raspberry Pi, so it updates with the rest of the system,
   or Cloudflare's MSI on Windows, checked against GitHub's SHA-256 and Cloudflare's signature;
2. makes a tunnel managed in Cloudflare, named after the panel, in your account;
3. installs and starts cloudflared's service with that tunnel's token, which goes straight to
   cloudflared and is never shown or kept by the panel;
4. adds the routes and DNS names (Apply, below).

If cloudflared's service doesn't start (often because the machine can't reach Cloudflare on
outgoing port 7844), the panel says why, takes the half-made service away and deletes the new
tunnel. **Remove the tunnel** takes everything away again: the panel's names in DNS and Access,
cloudflared's service, and the tunnel in Cloudflare. Tick **also uninstall cloudflared** to remove
the program too when the panel installed it. A tunnel you made yourself is never deleted.

**Already have cloudflared?** Made with Cloudflare's own steps (Cloudflare dashboard → **Zero
Trust → Networks → Tunnels → Create a tunnel**, then `sudo cloudflared service install <token>` on
Linux or `cloudflared.exe service install <token>` in an administrator terminal on Windows), the
panel finds it and adds its names to it with **Apply**. The card says what it found:

- **Tunnel managed in Cloudflare** (what the dashboard makes): the panel changes the tunnel's
  routes through Cloudflare's API. It needs the **API token** (see *Making the API token* below).
  cloudflared picks up a change within seconds, without a restart.
- **Tunnel managed in a file** (`config.yml`, made with `cloudflared tunnel create`): the panel
  writes its routes between two marked lines at the top of the file's `ingress:` list, has
  cloudflared check the file, and restarts cloudflared (a few seconds without web pages). If the
  check or the restart fails, the old file goes back. The token is optional here: with one the
  panel also adds the DNS names, without one it shows the `cloudflared tunnel route dns` commands
  to run.
- **On another machine** (a Pi, a router, a container): choose it, enter that machine's address
  and this panel's address as it reaches it, and pick the tunnel from **Load my tunnels**. This
  works for tunnels managed in Cloudflare.

Then **Apply**. The card lists what it will add first. Only what the panel made is ever changed
or removed: your own routes, DNS records and Access applications stay as they are, and a name that
already points somewhere else is refused rather than taken over. **Remove** takes the panel's
names off again. **Check from outside** opens each name the way a visitor does and shows the
tunnel's health.

- **Public access to the admin panel** is on, since the panel asks everyone to sign in. Turn it
  off to publish only the join pages; the panel is then reached on your own network as before.
  While it's on, tick **Require two-factor for admins** under Sign-in.
- **Cloudflare Access in front of the panel** (recommended, optional): visitors must enter a code
  Cloudflare emails to one of the addresses you list before they even see the sign-in page.
  The join pages never get it, so give them their own name.
- The join pages' address and **The proxy's address** above follow by themselves, and Sign in
  with Discord's panel address becomes the panel's new name (add its redirect in Discord's
  Developer Portal). Each visitor keeps their own sign-in limit through the tunnel. *(1.33.1)*
  The tunnel's names win over addresses typed elsewhere: **Join pages** and **Sign in with
  Discord** show them as **Set by Cloudflare Tunnel**, with a link here. Give the join pages a
  name of their own, not a name that points players at your game servers (that one stays a
  DNS-only record).
- Windows passkeys belong to the address they were made at: add one again at the new name.
- **In a cluster only the master is on the internet.** The master serves every server's join
  page, so only it needs a tunnel; a node's card says so, and a node that runs `cloudflared`
  itself shows a Needs attention note.
- **Node dashboards** (optional, on the master): under **Node dashboards** on the master's card,
  give a node a name (like `basement.example.org`) and press **Apply changes**. The node's own
  panel then opens at that name from anywhere, through the master's tunnel: `cloudflared` on the
  master reaches the node on your network over HTTPS and checks its certificate with the
  cluster's CA. The node itself is never published, runs no `cloudflared` and keeps no token.
  **Open dashboard ↗** on the Cluster page uses the name when you're on the master through its
  tunnel. Leave a name empty to keep that node on your network only. Cloudflare Access, when on,
  covers the named nodes too. Turn on **Require two-factor for admins** on each node you name.
  Needs `cloudflared` on the master itself.

### Server names on Cloudflare *(1.29, host names 1.29.1)*

With the API token saved, the panel can give this machine a **host name**, like
`minecraft.example.org`, that players type instead of your public address. Every server on the
machine is reached at that one name with its own port, like `minecraft.example.org:25566`. Under
**🛡️ Settings → Internet & players → Server names**, type the name under **Host name** and press
**Save names**. If **Port forwarding**'s public address is already a name in your Cloudflare
domain, the field is filled in from it.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/server-names.png"><img src="images/server-names.png" alt="Server names: the machine's host name, and optional names for single servers, with what Java and Bedrock players type"></picture>

The panel then keeps an **A record** for the host name in Cloudflare, pointing at your public
address. It is **DNS only** (grey cloud), because Cloudflare can't carry Minecraft's own traffic.
The card, the join page and the Discord bot's /start all show exactly what to type.

**A record you made yourself.** If the host name already has an A record that you made, and it
points at the right address, the panel uses it as it is and doesn't change it. Tick **Let the
panel keep it up to date** to have the panel move it when your address changes. It is never
deleted: **Remove all names** leaves it in Cloudflare.

**Names for single servers (optional).** Open **Names for single servers** to give a server its
own name too, like `survival.example.org`:

- the name is a **CNAME** to the host name, so only the host name's record follows your address;
- a **Java** server on any port other than 25565 also gets an **SRV record**, so Java players can
  type just the name without a port. Each Java server needs its own name; a Java and a Bedrock
  server may share one;
- **Bedrock** doesn't read SRV records, so Bedrock players still type the name and the port.

The servers are listed under a heading for each machine (this panel first, then each node). *(1.33.4)*

**A proxy that routes Java players by name.** If a proxy such as HAProxy, mc-router or Velocity
listens on port 25565 and sends each Java player to the right server by the name they typed, tick
**A proxy routes Java players by name**. Then Java names get no SRV record (it would send players
past the proxy, straight to the server's own port), Java join addresses show just the name, and a
Java server may use its machine's host name as its own name. Each Java server still needs its own
name, since that's all the proxy can tell them apart by. Bedrock players still type the name and
the port. *(1.33.4)*

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/server-names-by-machine.png"><img src="images/server-names-by-machine.png" alt="Names for single servers, under a heading for each machine, with A proxy routes Java players by name ticked"></picture>

Without a host name, a server's own name is an A record to your address, as in 1.29.0. Names made
in 1.29.0 turn into CNAMEs once you set a host name; clear the ones you don't need and the panel
removes them.

**Clusters and VPS.** On a master, each node has a row under the host name. By default
(**Find out by itself**) the master asks each node for its public address every 5 minutes (the
node looks at its own network card, then asks its router, then Cloudflare; since 1.29.2 Port
forwarding shows and sets the same choice, see [Nodes at other places](#nodes-at-other-places-1292)):

- a node with the **same address** as the master, behind the same router, needs nothing: its
  servers use this panel's host name with their ports;
- a node with **another address**, like a VPS or a friend's house, shows that address and asks for
  its own host name, like `vps1.example.org`. The panel keeps that name's A record pointing at the
  node's address and follows it when it changes. Until it has a name, its servers show the node's
  address, never the master's.

Choose **Same address as this panel** or **Its own address, typed** to set a node by hand, for
example one older than 1.29.1, which can't say its address. Only the master needs the Cloudflare
token: it makes every record, and the join pages and node dashboards come through its tunnel.

The panel finds your public address by asking Cloudflare which address its requests come from,
and checks again **every 5 minutes**: when your provider gives you a new address, the names follow
by themselves (a built-in dynamic DNS). Choose **Always use this address** to type it yourself
instead.

What it can't do:

- **The game ports still need forwarding** on your router. **🔀 Port forwarding** lists them.
- It doesn't work behind **carrier-grade NAT** (your provider shares one address between homes) or
  **double NAT** (another router in front of yours). The card says when it sees either.

It uses the same token as the tunnel: **Zone · DNS · Edit** is all it needs, and no tunnel is
needed for it. As with the tunnel, only records the panel made are ever changed or removed: a
name that already has someone else's record is refused and shown in red. **Remove all names**
takes the panel's records away again (needed before **Forget token**).

On the right is the selected server. **Start**, **Restart** and **Stop** are always at the top
(**Stop** is the outlined red one), with six tabs underneath. Admins also get **Files** and, on Fabric, Paper and Bedrock servers,
**Mods**, **Plugins** or **Add-ons**.

## Terminal

Admins can open a shell on the machine from the browser: **⌨️ Terminal** at the top of the
Dashboard, or on a machine's card on the Cluster page. It is a full terminal (colours, `htop`,
`nano`, `sudo`), on a phone too, with a row of keys a phone keyboard doesn't have (Esc, Tab,
Ctrl, arrows).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/terminal.png"><img src="images/terminal.png" alt="A terminal open on the Dashboard, logged in as a Linux account"></picture>

<p><img src="images/phone-terminal.png" alt="The terminal on a phone, with its row of keys" width="260"></p>

It is **off** until an admin turns it on under **🛡️ Settings → Terminal**, and it only works
over HTTPS, so what you type can't be read on your network.

**Which account the shell runs as.** Never the panel's own (root). It is always a Linux account
on that machine:

- If you signed in to the panel **with your Linux account**, the terminal opens as that account.
  For 15 minutes after signing in it opens straight away; after that it asks for that account's
  password once (**Skip the password for** changes the 15 minutes; 0 always asks).
- If you signed in with a **panel account**, the terminal shows a `login:` prompt. Type a Linux
  account on that machine and its password, as you would over SSH. A panel account named like a
  Linux account is not that account.
- With [two-factor sign-in](02-sign-in.md#two-factor-sign-in) on, the terminal asks for a code after the
  password.
- `root` can't log in unless you tick **Allow logging in as root**: log in as yourself and use
  `sudo`. Accounts that can't log in at all, like `minecraft`, can't log in here either.

**Who can't.** User accounts (helpers) never get a terminal, whatever they're allowed to do on
their servers, and neither do visitors let in by **trusted networks**. The join pages' port
has no terminal.

Good to know:

- A terminal closes after 15 minutes with nothing typed (a minute's warning first; **Close
  after** changes it), after 12 hours, when you sign out, and when the terminal is turned off.
  Restarting or updating the panel closes open terminals too.
- Each admin can have 3 open, and a machine 10. **Settings → Terminal → Open now** lists them
  with an **End** button.
- Five wrong passwords in 10 minutes block that account and your address for 10 minutes.
- Every terminal that opens or closes, and every wrong password, is in the activity log
  (`[TERMINAL] alex opened a shell as alex from 192.168.1.20`). What you type is never recorded.
  The logins are also in the system's own log (`journalctl`, or `/var/log/auth.log`), as
  `session opened for user alex`.
- **On a cluster**, the master can open a terminal on a node only when that node's own admin
  ticks **Allow a terminal from the cluster master** in the node's settings. You log in with an
  account of the node; your password passes through the master, encrypted on both legs.
<picture><source media="(prefers-color-scheme: light)" srcset="images/light/terminal-settings.png"><img src="images/terminal-settings.png" alt="Settings, Terminal: on or off, Close after, Skip the password for, root, and the terminals open now"></picture>

- In an emergency, `sudo redstonepanel terminal off` turns it off from SSH.
- Not on Windows yet: the button doesn't appear on a Windows machine.

---

[← Guide home](README.md) · [‹ 2. Sign in](02-sign-in.md) · [4. Create or import a server ›](04-create-or-import-a-server.md)
