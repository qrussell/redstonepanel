# Quick start: one Bedrock and one Java server

About 15 minutes on one Linux machine. At the end you have a Java server and a Bedrock server
running, and you can join both from your home network. (Windows: install the MSI instead of steps
1 and 2, then the rest is the same. A Raspberry Pi can run the Java server only.)

**You need:** Ubuntu 24.04 or newer or Debian 13 (x86-64 for Bedrock), `sudo` rights, and 4 GB of
memory or more for two servers.

## 1. Install the panel

On the machine:

```bash
curl -fsSL https://raw.githubusercontent.com/qrussell/redstonepanel/main/install.sh | sudo sh
```

(Or add the apt repository and `sudo apt install redstonepanel`; see [Installation](Installation.md).)

## 2. Sign in

Open `http://<machine>:8080/` in a browser and sign in with your Linux account (it must be in the
`sudo` group). Prefer a separate panel login? `sudo redstonepanel add-user NAME --role admin`.

## 3. Make the Java server

1. **➕ New Server** → **Java Edition**.
2. **Server Type: Paper (plugins)**; **Minecraft Version: Newest**. (Paper is quick and runs
   plugins. Choose Vanilla for the plain game.)
3. Leave the rest alone and **Deploy Fresh Server**. The panel downloads the server and, if needed,
   installs the right Java (it asks you to confirm).
4. When the dot turns green, open the server: **Overview** shows its address and port (25565).

## 4. Make the Bedrock server

1. **➕ New Server** → **Bedrock Edition**.
2. **Deploy Fresh Server**. The panel downloads the current Bedrock server, gives it its own ports
   and opens them in the firewall.
3. When it's green, open it and note its port on **Overview**.

## 5. Join

On the same network:

- **Java:** Minecraft Java → **Multiplayer → Add Server** → `machine-address:25565`.
- **Bedrock:** **Servers → Add Server** with the machine's address and the port from Overview. Join
  once this way; after that it also appears in the friends/LAN list.

(The machine's address is its LAN address, like `192.168.1.20`, shown on the dashboard.)

## 6. Protect the worlds

For each server:

1. **Whitelist & Access**: turn the whitelist on (Bedrock: allowlist) and **add yourself and your
   friends**. A Bedrock allowlist that is on but empty turns everyone away.
2. **Backups**: **Back up now**, then a schedule (daily is a good start).
3. Dashboard: **Needs attention** should be empty. If it lists something, it says how to fix it.

## 7. Next

| Want to | Go to |
| --- | --- |
| Let friends join from the internet | [Setup guides → D](Setup-Guides.md#d-players-from-the-internet) |
| Add mods or a modpack | [Modded servers](Modded-Servers.md) |
| Add a second machine | [Adding nodes](Adding-Nodes.md) |
| Turn on HTTPS, two-factor, alerts | [User Manual](../guide/README.md#17-panel-settings-name-https-sign-in) |
| Something doesn't work | [Troubleshooting](../guide/README.md#20-troubleshooting) |
| See what talks to what | [Architecture](Architecture.md) |
