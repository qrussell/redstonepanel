[← Guide home](README.md) · [‹ 19. Command line](19-command-line.md)

# 20. Troubleshooting

Find your symptom below. Each answer says what to look at first and what fixes it. For
step-by-step setups from start to finish (home router, pfSense or OPNsense, a cluster, Cloudflare,
Discord and so on), see the [Setup guides](guides/setup-guides.md).

**Contents**

- [Three checks that answer most questions](#three-checks-that-answer-most-questions)
- [Getting into the panel](#getting-into-the-panel)
- [Installing and updating](#installing-and-updating)
- [Players can't connect](#players-cant-connect)
- [The router: forwards, UPnP, pfSense and OPNsense](#the-router-forwards-upnp-pfsense-and-opnsense)
- [Bedrock servers](#bedrock-servers)
- [Servers that crash or won't start](#servers-that-crash-or-wont-start)
- [Live Chat and chat in Discord](#live-chat-and-chat-in-discord)
- [Discord: bot, sign-in and whitelist](#discord-bot-sign-in-and-whitelist)
- [Clusters](#clusters-troubleshooting)
- [Cloudflare Tunnel and server names](#cloudflare-tunnel-and-server-names-troubleshooting)
- [Windows](#windows-troubleshooting)
- [Docker and Podman](#docker-and-podman-troubleshooting)
- [Backups](#backups-troubleshooting)
- [Asking for help](#asking-for-help)
- [Where is everything?](#where-is-everything)

## Three checks that answer most questions

1. **Needs attention** on the dashboard. The panel lists what it found wrong (a port that is
   closed in the firewall, a held port, a failed backup, a crash, a server that needs a restart)
   with a button or the command that fixes it.
2. **Port forwarding → Port check** (admins). It compares every port a server needs with what is
   really using it on each machine, and names the other program. `sudo redstonepanel ports`
   prints the same list on the command line.
3. **The log.** The panel's activity log is `/var/log/redstonepanel/panel.log` (Windows:
   `logs\panel.log` in the panel's folder), and a Linux server's own log is
   `journalctl -u minecraft-NAME -n 100`. Lines starting `[DISCORD]`, `[CLUSTER]`, `[ROUTER]`,
   `[PORTS]` and `[JOIN]` say what each part did and why it refused.

Also keep **every panel in a cluster on the same version** (see [Clusters](#clusters-troubleshooting)).
The version is at the bottom of the sidebar.

## Getting into the panel

**I can't reach the panel after changing a setting.** Run this on the machine:

```bash
sudo redstonepanel reset-security
```

It switches the panel back to plain HTTP on port 8080 with sign-in required. If HTTPS is
turned on but its certificate can't be used, the panel starts on HTTP by itself and warns
admins in the sidebar.

**The browser says the connection isn't private.** HTTPS with the panel's own certificate is
self-signed, so the browser warns until you either accept it once, install the cluster CA
(**Settings → Cluster**), or give the panel a real certificate (**Settings → Connection**, or a
[Cloudflare Tunnel](03-the-dashboard.md#cloudflare-tunnel-set-up-by-the-panel-129) name).

**I lost the phone with my authenticator app.** Sign in with one of your recovery codes
instead of the app's code, then set two-factor up again under **👤 Account**. No codes left?
Another admin can **Reset two-factor** under **👥 Users**, or run this on the machine:

```bash
sudo redstonepanel reset-2fa NAME
```

**"Too many attempts."** Sign-in allows 5 wrong passwords or codes in 10 minutes. Wait, or
restart the panel (`sudo systemctl restart redstonepanel`).

**I forgot the only admin's password.** On the machine: `sudo redstonepanel add-user NAME --role admin`
makes a new admin (on Windows, in a command prompt opened as administrator). A Linux account in
the `sudo` group, or a Windows account in **Administrators**, can also sign in with its own
password.

**My Windows account won't sign in.** It must be in **Administrators** or a local group named
**RedstonePanel**, and the panel must be on that same PC (a Windows account can't sign in to a
Linux master, nor the other way round). A passwordless Microsoft account can't type a password:
open **RedstonePanel** from the Start menu instead ([one click](02-sign-in.md#one-click-from-the-start-menu-windows),
from 1.38.8), or sign in as **admin** once and add [Windows Hello](02-sign-in.md#windows-hello-passkeys).

**The Start menu opens the sign-in page instead of signing me in.** The page says why. Usually
the Windows account isn't in **Administrators** or the **RedstonePanel** group, or
**One-click sign-in from the Start menu** is off (Panel Settings → Basics → Sign-in), or the panel
isn't running (then the browser can't reach it at all). *This one-click sign-in has expired*
means more than two minutes passed: click **RedstonePanel** in the Start menu again. The
activity log names the reason for each refusal.

**A passkey stopped working.** Passkeys belong to the address they were made at. After you move
the panel to a new name (for example with the Cloudflare Tunnel), add the passkey again there.

**Sign in with Discord says the redirect is wrong.** The address under **Panel Settings → Sign in
with Discord → How to set it up** must be added exactly, under **OAuth2 → Redirects** in the Discord
Developer Portal, for the panel and for join pages, with the same `https://` and port you open the
panel at. See [Discord](#discord-bot-sign-in-and-whitelist) below.

## Installing and updating

**The installer refuses my system.** Ubuntu 24.04, 26.04, 26.10 and Debian 13 (also 64-bit
Raspberry Pi OS) are supported. Debian 12 and 32-bit systems are refused because their Python
is too old; the message says what to install instead. Ubuntu 25.04 and 25.10 still install, with
an end-of-life note.

**Bedrock is greyed out.** On a Raspberry Pi or any ARM64 machine Bedrock isn't available (its
server program only exists for x86-64). Add the **Bedrock players** bundle (Geyser) to a Java
server, or run the Bedrock server on an x86-64 node of the same cluster.

**An old Minecraft version won't start on my Pi or Debian machine.** Versions that need Java 8
or 11 need a Java the system doesn't package. The panel says so and offers Java 21, which some old
versions and modpacks can't use. Use a newer Minecraft version, or an x86-64 Ubuntu machine.

**Windows says "Windows protected your PC".** The installer isn't signed yet: choose **More info**,
then **Run anyway**. The release page lists the file's SHA-256 to check.

**After an update some servers say they need a restart.** The panel never restarts a game server
by itself when it updates. Restart each server when nobody is playing.

**An update (`apt` or Update now) failed.** Run `sudo apt update && sudo apt install redstonepanel`
on the machine to see the error. On Windows, run the newer installer by hand.

## Players can't connect

Work down this list; the first item that is wrong is usually the whole answer.

1. **Is the server really up?** Green in the sidebar, and **Overview** shows the port. A server
   that crashed on start shows its reason in **Last crash**.
2. **Which kind of player is it?**
   - *On your home network*: the machine's LAN address and the server's port, for example
     `192.168.1.20:25565`. If that fails, the problem is the machine's firewall or the server;
     skip the router.
   - *Outside your home*: your **public** address and the port the router forwards. This needs
     [router forwarding](#the-router-forwards-upnp-pfsense-and-opnsense).
   - *You, at home, using the public name*: many routers (pfSense never does it for forwards made
     with UPnP) don't loop the public address back inside. Use the LAN address at home, as the
     join page's **At home** line says. Test the outside from a phone on mobile data.
3. **The machine's firewall.** `sudo ufw status`: TCP for Java; UDP for classic Bedrock; for a
   NetherNet Bedrock server (1.26.50 and later) TCP on its port and UDP on its
   `server-udp-ports` and 7551. **Needs attention** lists any that are missing, with the command to
   open them.
4. **Another program holds the port** (a Docker container, a server started by hand, another
   panel, or WSL on Windows). **Port check** names it. **Move to a free port** moves the server,
   or stop the other program.
5. **Version.** Java players need the server's Minecraft version, or one the server accepts
   (Paper with ViaVersion, Geyser for Bedrock players on Java). Bedrock players must be on the
   server's Bedrock version (**Overview** shows it; a client newer than the server says
   "Outdated server", an older one "Outdated client").
6. **The whitelist (Bedrock: allowlist).** See below.
7. **Your provider** puts several homes behind one address (carrier-grade NAT). See below.

**"You are not white-listed on this server!"** (Java) The whitelist is on and the player isn't on
it. Add them under **Whitelist & Access**, or let [Whitelist by Discord](17-panel-settings.md#whitelist-by-discord-128)
do it.

**Bedrock: the connection fails with a spyglass, or "unable to connect to world", and nothing is in
the log.** Check `allow-list` in **Configuration**. When it is **true** and `allowlist.json` is empty
(or the player isn't on it), the server turns everyone away. This is easy to miss, because
joining your own server then fails the same way as a closed port. Add the player under **Whitelist
& Access** (use their Xbox gamertag), or turn the allowlist off while testing. The dashboard's
**Security** card flags the opposite problem: a whitelist that is off.

**The join page or Discord shows an address that doesn't work.** The page only shows an address
you typed or one worked out from **Port forwarding**'s internet address. Open **Port forwarding**
and check **Your internet address**, and **Server address in Minecraft** on the page's settings
(add `:port` when your router shows another port outside).

**My provider's address starts with 100.64 to 100.127, or my router's WAN address is private
(192.168.x.x, 10.x.x.x).** Carrier-grade NAT (your provider shares one address between homes) or
double NAT (another router in front of yours). Port forwarding can't work behind either, however
the router is set. What does work:

- ask your provider for a public IPv4 address (often free or a small fee), or for **bridge mode**
  on their box if it is the one doing NAT (for double NAT: put the first router in bridge mode,
  or forward on both);
- run the game server on a **cluster node on a VPS** with a public address (see
  [Setting up a cluster](18-clusters.md#18-clusters), *A node on another network*) and keep the master at home;
- a VPN into your home, such as Tailscale or WireGuard, for players you trust. Cloudflare Tunnel
  carries the panel and join pages only, never the game itself.

**Two servers want the same outside port.** One internet address can send each outside port to
only one machine. Turn on **Open on router** (it gives the second server another outside port),
give one server a different port in **Configuration**, or use a name-routing proxy and tick **A
proxy routes Java players by name** under **Server names**.

**A forward stopped working by itself.** The machine's LAN address probably changed. Give each
machine a fixed address (a DHCP reservation in the router), then fix the forward.

## The router: forwards, UPnP, pfSense and OPNsense

**Home routers** (the box from your provider, a TP-Link, Asus, Ubiquiti or similar) usually keep
a game's port the same on its way out, so a normal port forward, or **Open on router** with
UPnP turned on, is all Bedrock needs. **pfSense and OPNsense** are different: by default they
rewrite the *outgoing* port of traffic from your network, which breaks Bedrock's NetherNet
connection from the internet (players get as far as the trust prompt and then an error, or
"door"). Other firewalls and mesh systems can behave the same; if players outside fail only on
Bedrock while Java works, treat your router like pfSense. Carrier-grade NAT is a separate problem
no router setting fixes (see above).

**Open on router says the router didn't answer.**

1. UPnP must be on in the router. pfSense: Services → UPnP IGD & PCP (UPnP & NAT-PMP on older
   versions); OPNsense: install the `os-upnp` plugin and turn it on (Services → Universal Plug
   and Play). Many routers call it UPnP or NAT-PMP and have it off for security.
2. With pfSense or OPNsense, tick **Default deny** and add one ACL line per machine, which
   **How to set it up** writes for you, for example `allow 1024-65535 192.168.1.20/32 19132-25565`.
   A machine not in the list is refused, and the panel says so. miniupnpd (pfSense, OPNsense)
   refuses it with the same error it uses for a taken port (718); when every outside port the
   panel tries is free on the router and still refused, the panel says the router refuses
   forwards to this machine. Add the machine's line, including a Mac or NAS that runs the panel
   in Docker (its address is the one in **This machine on your network**).
3. The machine must be on the router's LAN. A PC with several network adapters (VMware, Hyper-V,
   WSL, Docker or a VPN) used to search for the router through the wrong one; this is fixed in
   1.34.2, so update. On older versions turn the other adapter off while you press **Ask the
   router** once.
4. A second router or provider's box in front of yours (double NAT) doesn't pass UPnP: set up the
   forwards by hand on both, or bridge the first.

**Bedrock players from outside get as far as the trust prompt, then fail (pfSense, OPNsense).**
Two things are needed, once per machine that runs Bedrock servers:

1. **Outbound NAT with a static port.** pfSense: Firewall → NAT → **Outbound**, mode **Hybrid
   Outbound NAT**, add a rule: Interface **WAN**, Source the machine's address `/32` (or its
   network), Translation address **Interface address**, and tick **Static Port**. OPNsense:
   Firewall → NAT → **Outbound**, mode **Hybrid outbound NAT rule generation**, add the same rule
   with **Static-port** on. This keeps the gameplay port the same on the way out.
2. **`server-udp-ports` with your public address**: `PUBLIC_IP:outside:inside`, for example
   `203.0.113.7:19141:19141`. **Open on router** writes it and keeps the address current (the
   server then needs one restart, from the panel, each time the address changes). If you forward
   by hand, set it yourself in **Configuration**. A plain port, or only `outside:inside`, got
   players as far as the trust prompt and no further.

**I'm at home and can't join with the public name, but friends can.** NAT reflection: pfSense and
OPNsense don't loop UPnP-made forwards back inside. Join with the LAN address (the join page's **At
home** line shows it), or turn on NAT reflection for forwards you make by hand under Firewall →
Settings → Advanced.

**Check from here says "No answer".** It only works when the router loops connections back inside,
so it doesn't prove a forward is wrong. The real test is a phone on mobile data.

**The Port forwarding page lists my forwards as "its own router".** That machine is a node at
another place (a VPS, a friend's house); its forwards go on *its* router. **Nodes at other places**
shows the address the master uses for it.

## Bedrock servers

- **Which ports.** Bedrock 1.26.50 and later (NetherNet) needs TCP on the server port and UDP on
  `server-udp-ports`, with the outside and inside port the same. Older Bedrock, or `transport=raknet`,
  needs UDP on the server port. 7551 (LAN discovery) stays on the home network.
- **Each server needs its own UDP gameplay port** (`server-udp-ports`), so several run on one
  machine. The panel picks them; don't give two servers the same one.
- **Joining a new server from the friends/LAN list fails with a boat or an error.** A Bedrock client
  often refuses to join a new NetherNet server from its LAN list until it has joined once through
  **Servers → Add Server** with the address and port. After that, the LAN list works.
- **A Bedrock server won't start and the log never says "Accepting clients".** Something else holds
  its port. **Port check** names it. On a Windows PC a Linux copy of the server in WSL with
  mirrored networking can hold the port without showing in `netstat`; stop it there (see
  [Windows](#windows-troubleshooting)).
- **Allow list on but empty.** Everyone is refused, with the spyglass error. See [Players can't
  connect](#players-cant-connect).
- **Console shows no chat.** Bedrock doesn't write chat to its log; see
  [Live Chat and chat in Discord](#live-chat-and-chat-in-discord).
- **Bedrock on ARM64.** Not available; see [Installing and updating](#installing-and-updating).

## Servers that crash or won't start

**A server crashed or won't start.** Open it: the **Last crash** card on its **Overview** says
why, when the panel recognises the cause, and offers the fix (see [Last crash](05-overview.md#last-crash)).
If it found no known cause, the highlighted lines in its log are the place to look.

- **"Address already in use" or a bind error.** Another program or another server holds the port.
  **Port check** names it; **Move to a free port** fixes it. The panel refuses to start a server
  whose game port is held, with the reason, so it doesn't crash and restart in a loop.
- **A mod's port clashes** (Simple Voice Chat on UDP 24454 on two servers is the classic). The
  panel moves the second mod's port to the next free one in that mod's config (see
  [Mods and plugins that open their own port](12-mods-plugins-and-add-ons.md#mods-and-plugins-that-open-their-own-port)); open
  the new port in your router.
- **Out of memory.** Raise the heap under **Maintenance → Memory and limits**, or lower it on a
  small machine (a Pi with 2 GB keeps 1 GB).
- **Wrong Java.** Each server uses the Java it needs; **Maintenance → Java** shows and changes it.
- **The disk is full.** The dashboard warns; delete old backups or worlds, or move a server to a
  node with space.

**Live Chat says RCON isn't answering.** The server is probably still starting; wait a moment.
Otherwise **Restart** it so it picks up its RCON settings.

## Live Chat and chat in Discord

**Live Chat on a Bedrock server shows nothing, or the chat card says "no pack yet".** Bedrock
doesn't write chat to its log. Two things are needed, and the panel does both: **Live Chat → Set up
chat** (installs the chat relay pack and turns on the world's Beta APIs experiment) and
`content-log-console-output-enabled=true` in `server.properties` (set automatically since 1.34).
Then **restart** the server and have someone say something. On Windows before 1.34.2, accented
characters in Bedrock chat showed garbled; update.

**Java chat to Discord works but Discord to the game doesn't.** The server needs RCON. Servers made
from 1.41.1 on have it; on an older one, send one message from **Live Chat** first (the panel sets
RCON up then and restarts the server once). In
Discord's Developer Portal turn on **Message Content Intent** (your application → **Bot**), then
save the card again.

**Someone typed in the channel and only got a 🔗.** **Only people who linked a Minecraft name may
talk** is ticked, and that person hasn't linked one. They link with `/minecraft java:NAME` or the
**Register** button. Untick the setting to let everyone talk. The panel log has a `[DISCORD]` line with the reason for every
message it dropped.

**Other reactions.** ⏳ sent too fast (one message every 2 seconds per person), 💤 the server is
stopped or asleep.

**I can't find the chat settings on a node.** They live only on the master's card: the master's
bot handles every node's servers. Open **Panel Settings → Discord** on the master.

**Chat to Discord stops working for servers on a node.** The master and the node must be on the
same version: before 1.34.1 a node refused its master's chat requests. Update the node.

**The bot can't make channels.** It needs **Manage Channels** and **Add Reactions**: use **add the
bot again** in the card.

## Discord: bot, sign-in and whitelist

- **"Discord refused the bot token."** The token was reset or pasted wrongly. Reset it in the
  Developer Portal (**Bot → Reset Token**) and paste the new one. The panel must reach
  `discord.com` and `gateway.discord.gg` on port 443.
- **/start isn't answering.** Tick your Discord server under **Answer in these Discord servers**
  (nothing answers until you do), and check that the person has an allowed role.
- **Sign in with Discord fails.** The Client ID and secret must be from the same application, and
  every redirect shown under **How to set it up** must be added in **OAuth2 → Redirects** exactly.
- **Roles don't update.** Turn on **Server Members Intent** in the Developer Portal and tick the
  box in the panel; without it the panel reads linked people's roles every 5 minutes.
- **The bot can't give a role or make an invite.** Add the bot again with the link under **How to
  set it up**, and in Discord drag the bot's role **above** the roles it gives.
- **A name couldn't be linked.** Java names are checked with Mojang (a Mojang rate limit shows as a
  temporary failure: try again in a minute). A name belongs to one Discord account only.

## Clusters (troubleshooting)


- **Keep every member on the same version.** A newer master can ask a node for something an older
  node doesn't have (chat for a node's servers and listing a node's servers are examples that
  were fixed in 1.34.1 and 1.34.2). Update the master and then each node. The **🌐 Cluster** page
  shows each member's version.
- **A node shows offline or "can't be reached".** The master reaches nodes on their HTTPS port
  (8443). Check the node is up, its firewall allows 8443 from the master (the panel opens it on
  Linux with ufw and on Windows Defender Firewall), and the node's address hasn't changed (give it
  a fixed address). Game servers on a node keep running when the master is down.
- **The server list is slow or a node times out.** Fixed in 1.34.2: update the master.
- **The join code is refused.** A code works once and expires after an hour. Make a new one on the
  master, and paste it whole.
- **"Certificate" errors when a node joins or renews.** Check the clocks on both machines (a wrong
  date makes a certificate look not yet valid or expired), and that the master's address in the
  code is reachable from the node.
- **A node on another network.** The node must reach the master only while joining; the master must
  reach the node by name on 8443 with the node's own certificate. See *A node on another network*
  in [Clusters](18-clusters.md#18-clusters).
- **My account can't sign in to a node.** Accounts are per panel. Manage everything from the master,
  or use **Open dashboard ↗** (the node's setting **Let the master's admins sign in here** must be
  on).
- **A server can't move because of file names.** Moving to Windows refuses names Windows can't hold;
  the window lists them. Rename them in **Files**.
- **The master is lost.** `sudo redstonepanel cluster promote FILE` on another panel with the last
  cluster backup (turn on **Nightly backups**).

## Cloudflare Tunnel and server names (troubleshooting)


- **The tunnel can't be made or changed.** The token needs two policies, one for the **account**
  (Cloudflare One Connector: cloudflared: Edit) and one for the **domain** (Zone: Read, DNS: Edit).
  A token with only a zone policy can't make tunnels. See *Making the API token*.
- **cloudflared's service doesn't start.** The machine can't reach Cloudflare on outgoing port
  **7844**. Open it in your firewall; the panel removes the half-made tunnel for you.
- **A name is refused and shows in red.** It already points somewhere the panel didn't make. Remove
  or rename that record in Cloudflare; the panel never takes over other records.
- **Game servers aren't reachable through the tunnel.** A tunnel carries web pages only: forward
  the game ports on your router as usual. The game name must be **DNS only** (grey cloud).
- **Bedrock players can't use the name.** Bedrock doesn't read SRV records: they type the name and
  the port.
- **Behind carrier-grade or double NAT.** Names can't help; see above.
- **Join links show the wrong address.** The tunnel's names win over addresses typed elsewhere; see
  **Set by Cloudflare Tunnel** on **Join pages** and **Sign in with Discord**.
- **Passkeys stopped working** after the panel got a new name: add them again there.

## Windows (troubleshooting)


- **A server won't start and Port check says nothing holds its port.** On Windows with WSL in
  mirrored networking, a Linux server in WSL can hold a port invisibly (`netstat` shows nothing).
  The panel's bind test finds it; stop that server in WSL
  (`sudo systemctl disable --now minecraft-NAME`).
- **A port is in a range Hyper-V, WSL or Docker Desktop reserved.** **Needs attention** says so.
  Move the server to another port (**Move to a free port**).
- **The PC sleeps and the server stops.** Set the PC to never sleep while plugged in; the panel
  warns about this and about Windows Update waiting to restart it. On some PCs the screen turning
  off pauses everything (Modern Standby): turn the screen-off timer off too and turn off the
  network adapter's power saving.
- **Game ports are closed.** Rules are in the **RedstonePanel** group in Windows Defender
  Firewall; **Needs attention** lists missing ones.
- **A virtual adapter breaks UPnP or finding the router.** Update to 1.34.2.
- **A server restarts every 20 seconds with "Unable to access jarfile server.jar"** after an update.
  Before 1.39.1 an update could leave its files readable by administrators only. Upgrade: the first
  start after upgrading gives every server its files back. Or run `redstonepanel repair-files NAME`
  in a command prompt opened as administrator.
- **The terminal doesn't exist.** It is Linux-only by design: open a command prompt on the PC.
- **No first-sign-in page opened.** Open `first-sign-in.txt` in the panel's folder (as an
  administrator) for the first password.

## Docker and Podman (troubleshooting)

Servers in containers (1.40), the panel in Docker (1.41) and containers you import or manage in
place (1.41). Each guide has a longer list.

- **Run as Docker or Podman is greyed out.** It isn't installed or isn't running on that machine.
  Use **Install Docker** / **Install Podman** on the server's Maintenance tab, or
  `sudo systemctl enable --now docker`. Docker from the snap store isn't supported: remove it and
  install the distribution's package. On a Windows panel (1.43) only Java servers can run in Docker,
  with Docker Desktop installed and running; it runs only while someone is signed in to Windows.
- **Creating or switching says it couldn't download the image.** Docker Hub limits anonymous
  downloads; wait a few minutes and try again. The server keeps its previous setup.
- **A container server stopped "out of memory".** It reached its hard memory limit: raise it, or
  lower the heap, in Maintenance → Memory and limits.
- **Windows: a Docker server can't be reached from other machines.** The panel adds a Hyper-V
  firewall rule for each published port (WSL's mirrored networking needs it); see the guide.
- **The panel in Docker says it can't reach Docker.** Its container has no Docker socket: add
  `-v /var/run/docker.sock:/var/run/docker.sock`, or use the Mac Compose file.
- **The panel in Docker: a server won't start, "volume-subpath" unknown.** Docker is older than
  Engine 26 (Docker Desktop 4.29): update it.
- **The panel in Docker on a Mac: players can't join from other machines.** Turn on **Enable host
  networking** in Docker Desktop and allow Docker in the Mac's firewall.
- **Import was refused.** The message says why (an unknown server type, no version, no mounted
  data, Swarm or Kubernetes); the container is started again as it was.
- **Manage in place isn't offered.** It needs a Linux panel installed from the `.deb`, a Java
  container, and files owned by a normal account; the row says which is missing.

More: [Choosing how a server runs](guides/choosing-how-a-server-runs.md#11-troubleshooting),
[Run the panel in Docker](guides/run-the-panel-in-docker.md#10-troubleshooting),
[Import from a Docker or Podman container](guides/import-docker-containers.md#if-something-goes-wrong).

## Backups (troubleshooting)


**A backup says it was copied live.** That Java server has no RCON yet. Open its **Live Chat**
tab once; the panel sets RCON up and later backups are consistent.

- **A backup copy on another member failed.** It is in **Needs attention**; check that member is up
  and has free disk.
- **Off-site backups fail.** Check the storage's address and keys under **Backup storage**, and that
  the machine can reach it.

## Asking for help

When something doesn't fit anything above, collect:

```bash
dpkg -s redstonepanel | grep Version
sudo redstonepanel status
sudo redstonepanel ports
sudo tail -n 200 /var/log/redstonepanel/panel.log
journalctl -u minecraft-NAME -n 100 --no-pager
```

(Windows: the version is in the sidebar; the log is `logs\panel.log` in the panel's folder.) Remove
tokens, passwords and public addresses you don't want to share, then ask in the
[RedstonePanel Discord](https://discord.gg/B5YkQm3zaX) or open an issue on GitHub. Security problems
go to [SECURITY.md](../../SECURITY.md), never to a public issue.

An AI assistant can do much of this with you: the **AI assistant skill** attached to every release
knows this guide and how to write a good bug report or feature request. See
[Get help from an AI assistant](guides/ai-assistant.md). GitHub's issue forms for a
[bug report](https://github.com/qrussell/redstonepanel/issues/new?template=bug_report.yml) and a
[feature request](https://github.com/qrussell/redstonepanel/issues/new?template=feature_request.yml)
ask for the same things.

## Where is everything?

| What | Where |
| --- | --- |
| Game servers | `/opt/minecraft-*` |
| Backups | `/var/backups/redstonepanel/<server>/` |
| Notification webhook (root only) | `/var/lib/redstonepanel/notifications.json` |
| Panel settings, accounts, templates | `/var/lib/redstonepanel` |
| Activity log | `/var/log/redstonepanel/panel.log` |
| Panel service | `systemctl status redstonepanel` |

---

[← Guide home](README.md) · [‹ 19. Command line](19-command-line.md)
