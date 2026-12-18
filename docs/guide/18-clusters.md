[← Guide home](README.md) · [‹ 17. Panel Settings: name, HTTPS, sign-in](17-panel-settings.md) · [19. Command line ›](19-command-line.md)

# 18. Clusters

Running RedstonePanel on several machines? One panel can be the **master** of a cluster and
manage every **node's** game servers. In the master's sidebar, each node's servers are listed
under the node's name (🌐), and opening one gives you every tab, just like a server on the
master. The **🌐 Cluster** page shows every panel at once, with start, stop, restart and **Open**
for each server, and each panel's CPU, memory and free disk. The master's dashboard has a card
per panel.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster.png"><img src="images/cluster.png" alt="The Cluster page"></picture>

**A node's server, opened on the master.** The header says which machine it's on
(🌐 Creative Lab), and every tab works as it does on the master: changes go through the master
to the node.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/node-server.png"><img src="images/node-server.png" alt="A node&#x27;s Fabric server opened from the master"></picture>

**Setting up a cluster**

1. On the master: **Settings → Cluster → Make this panel a master**, give the cluster a name,
   and click **Create cluster**. The panel restarts on HTTPS (port 8443).
2. On the master: make a **join code**. Codes work once and expire after an hour. Or click
   **Find panels on your network** *(1.16.13)*: the master lists the other RedstonePanels on its
   local networks (it asks each address on ports 8443 and 8080), says which are already in a
   cluster, and **Add to cluster** makes the code and links to the panel to paste it into.

   <picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster-find.png"><img src="images/cluster-find.png" alt="Find panels on your network"></picture>
3. On each node: paste the code under **Settings → Cluster → Join a cluster**, and click
   **Join**. Or run the command shown with the code: `sudo redstonepanel join '…'` on Linux, or
   `redstonepanel join …` in a command prompt opened as administrator on Windows.
4. Download the cluster CA from **Settings → Cluster** and install it on your devices once.

**A node on another network** *(1.29.1)*, like a VPS with its own public address: the master
reaches it by name, checked with the node's own certificate, and the node reaches the master only
while it joins. With the Cloudflare token set up (**Server names**):

1. On the master, under **Add a node**, open **A node on another network** and type the node's
   name (like `vps1.example.org`) and its public address. Use the master's **Cloudflare Tunnel**
   name as the address nodes use to reach the master (there's a link to fill it in), so the
   master needs no forwarded port. With Cloudflare Access on, turn it off while the node joins.
2. **Make a join code.** The master puts the name in Cloudflare right away, pointing at the node.
3. On the node: **Settings → Connection → HTTPS with my own certificate** for that name, let its
   HTTPS port (8443) in on its firewall (only from the master's public address, if you like), then
   join with the code.

The name becomes the node's host name under **Server names**, and follows the node's address from
then on. If the code is cancelled or expires unused, the name is removed.

**Or over a VPN.** If the two places are linked by a VPN, such as Tailscale (each machine gets a
`100.x` address) or a WireGuard site-to-site tunnel (built into pfSense), the node joins like one
at home: make the code with the master's VPN address (for example `https://100.101.1.2:8443`).
The master manages the node over the VPN, no panel port is open to the internet, and the node
needs no certificate of its own. Players still reach the node over the internet, so forward its
game ports on its own router; under **Server names**, the master finds out the node's public
address by itself. If the VPN sends all of the node's internet traffic through the master, choose
**Its own address, typed** for that node.

**Linux and Windows together** *(1.24)*: a cluster can mix Ubuntu, Debian, Raspberry Pi and
Windows machines, and any of them can be the master. Each member says which system it runs
(**Settings → Cluster** and the **🌐 Cluster** page show *Linux* or *Windows*). Everything above
works between them, including moves, copies and backup copies:

- **Java servers** move both ways as they are. A Forge or NeoForge server starts with the
  arguments file for the system it lands on.
- **Bedrock servers** get the new machine's own Bedrock program, of the version they ran when
  minecraft.net still offers it (else the newest), downloaded during the move; worlds, packs and
  settings come along, and the other system's program is removed.
- **File names Windows can't hold.** Linux allows names Windows refuses or reads differently:
  device names (`CON`, `NUL`, `COM1`, also as `con.txt`), a colon or `< > " | ? *`, a name ending
  in a dot or space, and two names that differ only in upper and lower case. Before a server
  moves or is copied to a Windows machine, the old machine checks its folder and the move is
  refused with the list, before anything is stopped. Rename or remove them (in **Files**) and
  try again. A Windows panel checks the same when it restores a backup or imports an archive.
- Both machines need RedstonePanel 1.24 or later for a Windows member; Linux members on 1.16 or
  later still move servers between themselves.
- **Firewall on Windows.** A cluster member is reached on its HTTPS port (8443 unless you
  changed it). The panel opens it in Windows Defender Firewall when the PC creates or joins a
  cluster (from 1.24.1). Players' game ports are opened for each server as usual.

**Creating a server on a node:** in **New Server**, pick the node under **Where**. A template
you choose is copied to the node first, ports are picked on the node, and if the node doesn't have
the Java that Minecraft version needs, you're asked to install it there. **Save as Template** on a
node's server adds the template to the master's list.

**Moving a server to another machine** *(1.16)*: on the **🌐 Cluster** page, admins have
**Move…** and **Copy…** next to every server. Choose where it goes:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster-move.png"><img src="images/cluster-move.png" alt="Moving a server to another cluster member"></picture>

A move stops the server, packs its whole folder (world, server software, mods and settings),
streams it through the master to the other machine, where every byte is checked, and starts it
there. It keeps its name and ports when they're free on the new machine; if not, it gets others
and the window tells you which. The Java it needs is installed there, and its memory, backup and
restart schedules and Phantom come along. A progress bar follows the copy, and both consoles log
each step (`[MOVE] …`).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster-moved.png"><img src="images/cluster-moved.png" alt="A finished move, with the old copy still kept"></picture>

The old machine keeps the files as a removed server marked **moved to …**. Check the server on
its new machine, then click **Delete the old copy** (or 🗑 next to it in **New Server → Removed
servers** with that machine chosen under **Where**). Until then you can restore it there like any
removed server. If anything fails along the way, the new copy is removed and the server starts
again where it was. While a move runs, the server can't be started on the old machine.

**Copy…** works the same way without stopping the server (its world is saved first, as backups
do) and without removing anything. Copying to the same machine always gives the copy a new name;
you choose whether to start it. Schedules and Phantom stay with the original.

Both machines need RedstonePanel 1.16 or later. Older backups and the player history stay on the
old machine.

**Pre-copy while it runs** *(1.16.13)*: for a big world, tick this in the **Move** window. The
folder is copied to the other machine while players stay on, then the server stops and only the
files that changed since are copied and checked. The server is down for seconds instead of
minutes, and the window says how long it was down. Both machines need RedstonePanel 1.16.13 or
later for this.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/cluster-precopy.png"><img src="images/cluster-precopy.png" alt="Moving a server with a pre-copy"></picture>

**Templates between machines:** in the template manager, **Copy to node** sends one of the
master's templates to a node. Templates a node made on its own panel are listed under its name,
with **Copy to this panel**. Deleting a template removes it only from the panel you're on (see
[Managing templates](14-templates.md#templates-on-a-cluster)).

## Accounts in a cluster

Each panel keeps **its own accounts**. Joining a cluster doesn't copy, share or sync them, on
Linux or Windows:

- **You manage the cluster from the master, with the master's accounts.** Sign in there with a
  panel account, or with a system account the master accepts (on Linux, in **sudo** or
  **redstonepanel**; on Windows, in **Administrators** or **RedstonePanel**). A Windows account
  can't sign in to a Linux master, and a Linux account can't sign in to a Windows master: only
  the machine an account belongs to can check its password.
- **Admins on the master manage the whole cluster:** every server on every node, moves and
  copies, backup copies, templates and the cluster's settings. They need no account on the
  nodes; a node trusts its master through the cluster certificate.
- **User accounts on the master** get only what you tick for them under **Users → Servers**,
  and that includes node servers (the master keeps those ticks too; see
  [What a helper may do](16-users.md#what-a-helper-may-do)). Moving servers and choosing backup copies stay
  with admins.
- **Every change is logged with the master user's name**, on the master and on the node, e.g.
  `[CLUSTER] alex@Main: start minecraft-java on Garage`.
- **A node's own accounts keep working on the node.** Signing in at a node's own address shows
  only that machine, as a standalone panel would. The master can never change a node's users,
  settings or HTTPS, or erase a server's files.
- **Open dashboard, signed in (1.25).** On the master's Cluster page, an admin's
  **Open dashboard ↗** on a node opens that node's own panel in a new tab, already signed in as
  `you@<master>` with the admin role, so you can reach its Users, Settings and **Update now**
  without an account there. The master gets a one-use link from the node that works for a
  minute. The sign-in has no account on the node, so it can't change a password or two-factor
  there, and it ends when the node leaves the cluster or gets a new master. Each node decides:
  **Settings → Cluster → Let the master's admins sign in here** (on by default) on the node.
  Both panels log it.
- **Updating nodes from the master (1.35.2).** Under **Cluster** on the master's dashboard, each
  node's card says **⬆ 1.35.2 available** or **✓ Up to date**, from the node's own update check.
  Admins get **Check for updates** and **Update now** there, which do exactly what they do on the
  node's own dashboard: Linux nodes keep their game servers running, and on a Windows node the
  panel asks first, because its Minecraft servers restart while the installer runs. A node older
  than 1.35.2 can't take an update from the master: its card's **Update ↗** opens its own
  dashboard (signed in, where the node allows it) so you can press **Update now** there, once.
- **So:** give each person one account, on the master. Keep a working admin on every node too
  (the one made at install is enough), for when the master is down.

**Certificates:** the master renews the nodes' certificates, and its own, 30 days before they
expire. A master on the internet can serve its own certificate (certbot, or win-acme on Windows)
to browsers: **Settings →
Connection → HTTPS with my own certificate**. A node with its own public certificate can join too;
under **Settings → Cluster** it shows as checked with "the system's trust store".

**Settings → Cluster on the master** lists every node with its address, version and certificate,
how the master checks it (the cluster CA or the system's trust store), **Renew** and **Remove**,
plus join codes, the cluster backup and **Nightly backups**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/panel-settings.png"><img src="images/panel-settings.png" alt="Cluster settings on the master: the node list"></picture>

**Nightly backups** write an encrypted cluster backup after 3:00 every night to
`/var/lib/redstonepanel/cluster/backups/` (on Windows, `data\cluster\backups` in the panel's
folder) and keep the last 7. Turning them on asks for a
passphrase, which is stored on the master (readable only by root) so the backup can run
unattended; turning them off forgets it. Download one now and then and keep it off the master:
it's what lets `sudo redstonepanel cluster promote FILE` make another panel the master (Linux or
Windows: a backup made on one opens on the other).
Below them, **Connection** lets a master choose between the cluster's HTTPS and its own
certificate.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/panel-settings-1.png"><img src="images/panel-settings-1.png" alt="Nightly backups and the master&#x27;s HTTPS choices"></picture>

Each node keeps its own dashboard, and its game servers keep running if the master is down.
Download an encrypted **cluster backup** after adding or removing nodes, or turn on **Nightly
backups**, so another panel can take over if the master is lost. Details are in the
[README](../../README.md#clusters-several-servers-from-one-panel).

---

[← Guide home](README.md) · [‹ 17. Panel Settings: name, HTTPS, sign-in](17-panel-settings.md) · [19. Command line ›](19-command-line.md)
