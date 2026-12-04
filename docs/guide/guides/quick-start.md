# Quick start: one Java and one Bedrock server

About 15 minutes on one Linux machine. At the end a Java server and a Bedrock server are running,
set up the way you want them with each server's **Configuration** tab, and you can join both from
your home network. (Windows: install the MSI instead of steps 1 and 2, then the rest is the same.
A Raspberry Pi can run the Java server only.)

Nothing else is needed to host a server: the panel's own settings can wait. Everything that decides
how a *game* plays is on the server's own page, in the **Configuration** tab (section 5).

**You need:** Ubuntu 24.04 or newer or Debian 13 (x86-64 for Bedrock), `sudo` rights, and 4 GB of
memory or more for two servers.

## 1. Install the panel

```bash
curl -fsSL https://raw.githubusercontent.com/qrussell/redstonepanel/main/install.sh | sudo sh
```

(Or add the apt repository and `sudo apt install redstonepanel`; see [Installation](installation.md).)

## 2. Sign in

Open `http://<machine>:8080/` and sign in with your Linux account (it must be in the `sudo` group).
Prefer a separate panel login? `sudo redstonepanel add-user NAME --role admin`.

## 3. Create the Java server

1. **➕ New Server → Java Edition**.
2. **Server Type**: **Paper** (fast, runs plugins) or **Vanilla** (the plain game). **Minecraft
   Version**: *Newest*, or the version your players' game uses.
3. **Deploy Fresh Server**. The panel downloads it and, if needed, installs the right Java (it asks
   you to confirm).
4. When the dot turns green the server is running. **Overview** shows its address and port (25565).

The **Advanced options** in the dialog (name, port, memory, a Java version, a base template) are
optional; the defaults work.

## 4. Create the Bedrock server

1. **➕ New Server → Bedrock Edition** (x86-64 machines only).
2. **Deploy Fresh Server**. The panel downloads the current Bedrock server, gives it its own ports
   and opens them in the firewall.
3. When it's green, note the port on **Overview**.

## 5. Set each server up in its Configuration tab

Open a server → **Configuration**. The **Visual Editor** lists every setting of the server's
`server.properties` as a form; the filter box finds a setting fast (try `difficulty`). Change what you
want, **Save Changes**, then **Restart** the server.

The settings most people change first. Names marked *(Java)* or *(Bedrock)* exist on that edition
only; the form shows whatever your server's file has:

| Setting | What it does | Typical choice |
| --- | --- | --- |
| `motd` (Java) / `server-name` (Bedrock) | The name players see in the server list | Your community's name |
| `gamemode` | Survival, creative, adventure | `survival` |
| `difficulty` | peaceful, easy, normal, hard | `normal` |
| `max-players` | How many can be on at once | What your machine and network handle |
| `white-list` (Java) / `allow-list` (Bedrock) | Only listed players may join | **On**, for anything players can reach |
| `online-mode` | Checks players' accounts | Keep it **on** |
| `view-distance`, and `simulation-distance` (Java) or `tick-distance` (Bedrock) | How far the server loads and ticks; the biggest lag lever | Lower them on a small machine |
| `level-seed`, `level-name` | The world's seed and folder (set before the first world is made) | Blank for random |
| `server-port` (and `server-udp-ports` on Bedrock) | The ports. Change only for a clash | Leave as the panel set them |

More on each, and why you might change it, in [Server maintenance](server-maintenance.md#2-the-settings-and-why-you-might-change-them).

**Whitelist and players** (the next tab, **Whitelist & Access**): turn the list on and **Allow** your
friends. On Bedrock, an allow list that is **on but empty** turns everyone away, with a connection
error that looks like a closed port.

**Roles**: **Player Roles** makes someone an operator (or, on Bedrock, an operator, member or
visitor). It takes effect at the next restart.

## 6. Join

From the same network:

- **Java:** Minecraft Java → **Multiplayer → Add Server** → `machine-address:25565`.
- **Bedrock:** **Servers → Add Server** with the machine's address and the port from Overview. Join
  once this way; after that it also appears in the friends/LAN list.

The machine's address is its LAN address, like `192.168.1.20`.

## 7. Protect the worlds

For each server: **Backups** → **Back up now**, then tick **Automatic backups** (daily is a good
start). Look at the dashboard's **Needs attention**: it should be empty, and says how to fix anything
it lists.

## 8. Next

| Want to | Go to |
| --- | --- |
| Look after the servers: backups, updates, restarts, logs, disk and memory | [Server maintenance](server-maintenance.md) |
| Let friends join from the internet | [Setup guides → D](setup-guides.md#d-players-from-the-internet) |
| Add mods or a modpack | [Modded servers](modded-servers.md) |
| Add a second machine | [Adding nodes](adding-nodes.md) |
| Turn on HTTPS, two-factor sign-in, alerts and the rest of the panel's settings | [User Manual](../17-panel-settings.md#17-panel-settings-name-https-sign-in) |
| Something doesn't work | [Troubleshooting](../20-troubleshooting.md#20-troubleshooting) |
| See what talks to what | [Architecture](../../wiki/Architecture.md) |
