# Network setup: Cloudflare Tunnel and server names

> **For:** you have a domain on Cloudflare and want the panel and join pages on your own name, with a
> real certificate and no forwarded web port. Optionally, a name players type for the game.
> **You end up with:** `panel.example.org` and `play.example.org` that work from anywhere, and
> `minecraft.example.org` for players.
> **Time:** about 20 minutes · **You need:** a domain whose DNS is on Cloudflare, a Cloudflare
> account, and this machine allowed to connect out to Cloudflare on **port 7844**.

**What a tunnel does and doesn't do.** A tunnel carries **web pages** (the panel, join pages, the
world map). It never carries the game: Java and Bedrock players still need a forwarded port (see
[A basic home router](network-home-router.md)) or a VPN. SFTP stays a forwarded port too.

## The layout

Diagrams are Mermaid, which GitHub and GitLab draw by themselves. An arrow points the way a connection is *started*; a dotted arrow is optional or outgoing. Addresses are examples.

```mermaid
flowchart LR
  V["You and visitors,<br/>anywhere"] -->|"https://panel.example.org<br/>https://play.example.org/join/survival"| CF["Cloudflare<br/>(certificate, optional Access)"]
  CF -.->|"carried by a connection your machine opens outward (7844)"| CD
  subgraph H["Your home"]
    subgraph M["The master"]
      CD["cloudflared"]
      P["Panel 8443"]
      J["Join pages 8444"]
    end
    G["Game servers"]
    R["Router"]
  end
  CD --> P
  CD --> J
  Pl["Players"] -->|"minecraft.example.org:25565<br/>DNS-only name, NOT through the tunnel"| R
  R -->|"port forward"| G
```

Two separate paths: the **web pages** go through Cloudflare and need no forwarded port, and the
**game** goes straight to your router through a forwarded port, using a name that Cloudflare only
points at your address (grey cloud).

## Before you start

- A Cloudflare account with your domain on it.
- The panel installed. It installs `cloudflared` for you: from Cloudflare's signed apt repository on
  Linux and Raspberry Pi, or Cloudflare's MSI on Windows.
- Decide the names: one for join pages (`play.example.org`), one for the panel
  (`panel.example.org`), and one for the game (`minecraft.example.org`).
- **In a cluster, only the master needs a tunnel.** Nodes can get names under the master's card.

## Steps

### 1. Make the API token

The panel uses a **profile API token** with two policies: one on your **account** and one on your
**domain**. A token with only a zone policy can't make tunnels.

1. Cloudflare → **My Profile → API Tokens → Create Token → Create Custom Token**. Name it
   `RedstonePanel`.
2. **Account policy:** **Account · Cloudflare One Connector: cloudflared · Edit** (older dashboards
   call it Cloudflare Tunnel). Only if you'll use Cloudflare Access: also **Account · Access: Apps
   and Policies · Edit**.
3. **Zone policy:** **Zone · Zone · Read** and **Zone · DNS · Edit**.
4. **Account Resources:** include your account. **Zone Resources:** include your domain.
5. **Continue to summary.** It must show two lines: one for the account and one for the domain.
   **Create Token** and copy it (shown once).
6. In the panel: **🛡️ Settings → Internet & players → Cloudflare Tunnel → Cloudflare API token**, paste
   and **Save**. It is kept on this machine only.

### 2. Set up the tunnel

1. Choose the domain and the two names: join pages and panel.
2. Press **Set up a tunnel**. The panel installs `cloudflared`, makes the tunnel, starts its service
   and adds the routes and DNS names.
3. If `cloudflared`'s service doesn't start (usually because outgoing port 7844 is blocked), the
   panel says why and removes the half-made tunnel.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/cloudflare-tunnel.png"><img src="../images/cloudflare-tunnel.png" width="620" alt="The Cloudflare Tunnel card: a tunnel the panel set up, the panel's and join pages' names"></picture>

**Already have a tunnel?** The panel finds one made with Cloudflare's own steps and adds its names
to it with **Apply**. Managed in Cloudflare, managed by a `config.yml`, or on another machine: the
card says what it found.

### 3. Lock the panel down

- **Require two-factor for admins** (Settings → Sign-in): do this before you leave **Public access to
  the admin panel** on.
- **Cloudflare Access in front of the panel** (recommended): visitors enter a code emailed to an
  address you list before they even see the sign-in page. Join pages never get it.
- Prefer to publish only join pages? Turn **Public access to the admin panel** off.
- **Windows passkeys** belong to the address they were made at: add them again at the new name.

### 4. What follows by itself

- The join pages' address, and **The proxy's address**, follow the tunnel. They show **Set by
  Cloudflare Tunnel** with a link back to this card.
- **Sign in with Discord**'s panel address becomes the panel's new name. Add that redirect in
  Discord's Developer Portal.
- **In a cluster:** under **Node dashboards** on the master, give a node a name and press **Apply
  changes**; its panel then opens at that name through the master's tunnel. Turn on **Require
  two-factor for admins** on each node you name.

### Server names for the game

1. **🛡️ Settings → Internet & players → Server names**: type a **Host name** (for example
   `minecraft.example.org`) and **Save names**.
2. The panel keeps a **DNS-only (grey cloud) A record** pointing at your public address. Cloudflare
   can't carry the game's traffic, so this one must not be proxied.
3. Optional **Names for single servers** (`survival.example.org`):
   - the name is a CNAME to the host name;
   - a Java server on a port other than 25565 also gets an SRV record, so players type just the name;
   - **Bedrock doesn't read SRV records**: Bedrock players type the name and the port.
4. Behind a proxy that routes Java players by name (HAProxy, mc-router, Velocity)? Tick **A proxy
   routes Java players by name**. Java names then get no SRV record.
5. A name you made yourself in Cloudflare is used as it is and never deleted. A name the panel
   didn't make and that points elsewhere shows in red and is refused, not taken over.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/server-names.png"><img src="../images/server-names.png" width="620" alt="Server names: the machine's host name, and optional names for single servers"></picture>

## Test it

1. **Check from outside** (on the Cloudflare Tunnel card) opens each name the way a visitor does and
   shows the tunnel's health.
2. Open `https://panel.example.org` from your phone on mobile data. You should reach the sign-in
   page.
3. Open a server's join page at `https://play.example.org/join/<name>`.

## Remove it

**Remove the tunnel** deletes the panel's names in DNS and Access, `cloudflared`'s service and the
tunnel in Cloudflare. Tick **also uninstall cloudflared** to remove the program too, when the panel
installed it. A tunnel you made yourself is never deleted.

## If something doesn't work

| What you see | Do this |
| --- | --- |
| The tunnel can't be made or changed | The token needs both policies (account and domain). See step 1. |
| `cloudflared`'s service doesn't start | The machine can't reach Cloudflare on outgoing port **7844**. Open it in the firewall. |
| A name is refused and shows in red | It already points somewhere the panel didn't make. Remove or rename that record in Cloudflare. |
| Players can't reach a game server through the tunnel | A tunnel carries web pages only. Forward the game port. The game name must be **DNS only**. |
| Bedrock players can't use the name | Bedrock doesn't read SRV records: type the name and the port. |
| Join links show the wrong address | The tunnel's names win over addresses typed elsewhere; look for **Set by Cloudflare Tunnel** on **Join pages**. |
| Passkeys stopped working | The panel got a new name: add the passkey again there. |
| Behind CGNAT or double NAT | Names can't help the game. See [A basic home router](network-home-router.md#when-forwarding-cant-work-cgnat-and-double-nat). |

## Related

[Network setup: which one is mine?](network-setup.md) · [HAProxy](network-haproxy.md) ·
[Setup guide G](setup-guides.md#g-cloudflare-tunnel-and-server-names) ·
[User Manual: Cloudflare Tunnel](../03-the-dashboard.md#cloudflare-tunnel-set-up-by-the-panel-129) ·
[Server names](../03-the-dashboard.md#server-names-on-cloudflare-129-host-names-1291)
