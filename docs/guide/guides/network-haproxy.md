# Network setup: HAProxy

> **For:** you already run HAProxy (for example the HAProxy package on pfSense or OPNsense) for a
> website, and want the join pages on your own domain and certificate, behind it.
> **You end up with:** `https://play.example.com/join/survival` served through HAProxy, with a
> separate request limit for each visitor, and only the proxy allowed to reach the join port.
> **Time:** about 20 minutes · **You need:** HAProxy already serving your domain over HTTPS, and the
> panel's LAN address.

**What HAProxy does here.** It forwards every path that starts with `/join` to the panel's join
port (**8444**). It never carries the panel's own pages (the sign-in page and dashboard) and it
doesn't carry the game. Do not forward 8444 on your router as well, if you tick **Only through the
proxy** below.

If you don't run HAProxy, a [Cloudflare Tunnel](network-cloudflare-tunnel.md) does the same job
without any forwarded port.

## The layout

Diagrams are Mermaid, which GitHub and GitLab draw by themselves. An arrow points the way a connection is *started*; a dotted arrow is optional or outgoing. Addresses are examples.

```mermaid
flowchart LR
  V["Visitors"] -->|"https://play.example.com/join/survival"| H
  subgraph FW["pfSense, 10.0.0.1"]
    H["HAProxy, HTTPS 443<br/>your certificate"]
  end
  H -->|"path starts with /join<br/>backend redstonepanel_join"| J
  H -->|"any other path"| W["Your website"]
  subgraph M["The panel machine, 10.0.0.20"]
    J["Join pages 8444<br/>(only from 10.0.0.1 with Only through the proxy)"]
    P["Panel 8080 or 8443<br/>not reachable from outside"]
  end
  Pl["Players"] -->|"game ports, NOT through HAProxy"| G["Game servers"]
```

HAProxy passes `/join` pages to the panel's join port and nothing else. The panel itself and the game
don't go through it.

## Before you start

- HAProxy answers HTTPS for your domain (for example `play.example.com`) with a real certificate.
- You know the panel machine's **LAN address** and that the join port is **8444**.
- You know which **address HAProxy connects from** (on pfSense, its LAN address, for example
  `10.0.0.1`). The panel needs it to tell visitors apart.
- At least one server has a public join page (**🔗 Public pages → Set up → Make this server's join page
  public**).

## Steps

### 1. Tell the panel about the proxy

In **🔗 Public pages**, under **Through a proxy (HAProxy or Cloudflare, optional)**:

1. **The proxy's address**: the address HAProxy connects to the panel from (pfSense's LAN address).
   Only requests from this address may say which visitor they are for (the `X-Forwarded-For`
   header). Anyone else who sends that header is ignored.
2. **Address players open**: `https://play.example.com`. The panel uses it for every join link it
   shows (the page, the Mods tab, the map, Discord) and for Sign in with Discord on join pages.
3. **HAProxy settings to copy** shows the lines to paste, already filled in with this panel's address
   and port.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/join-pages-proxy.png"><img src="../images/join-pages-proxy.png" width="620" alt="The Through a proxy section of Join pages, with the HAProxy settings to copy"></picture>

### 2. Configure HAProxy on pfSense (Services → HAProxy)

1. **Backend → Add**: name it `redstonepanel_join`.
   - **Server list**: add a server with the panel's LAN address and port `8444`.
   - Tick **Encrypt (SSL)** when the panel uses HTTPS, and leave **SSL checks** off (the panel's own
     certificate is self-signed).
   - **Health checking**: **HTTP**, and set **Http check URI** to `/join/assets/join.css`.
2. **Frontend**: open the HTTPS frontend that already serves your domain. Under **Default backend,
   access control lists and actions**, add:
   - an ACL named `join` with **Path starts with** `/join`;
   - an action **Use Backend** `redstonepanel_join` for the ACL `join`.
   - Make sure **Use "forwardfor" option** is ticked.
3. **Apply Changes**.

### 3. Close the side door

Tick **Only through the proxy** so the join port refuses everyone but HAProxy. Then don't forward
8444 on your router.

## Optional: HAProxy in front of the game itself

```mermaid
flowchart LR
  P1["Java player types<br/>survival.example.org"] --> X["Proxy on 25565<br/>(HAProxy, mc-router or Velocity)"]
  P2["Java player types<br/>creative.example.org"] --> X
  X -->|"by the name typed"| S1["survival, port 25565"]
  X -->|"by the name typed"| S2["creative, port 25566"]
```

If HAProxy, mc-router or Velocity listens on Java's port **25565** and sends each player to the
right server by the name they typed, tell the panel:

1. **🛡️ Settings → Internet & players → Server names → A proxy routes Java players by name**.
   Java names then get no SRV record (it would send players past the proxy), join addresses show
   just the name, and every Java server needs a name of its own.
2. In **🔀 Port forwarding → Open on router**, untick **Java game ports too**, so the panel doesn't
   forward 25565 itself.
3. Two Java servers sharing 25565 stop being a clash.

The panel doesn't configure that routing. Set it up in HAProxy (or the other proxy) with that
program's own documentation. Bedrock players still type the name and the port: Bedrock doesn't
read SRV records and isn't routed by name.

## Test it

1. Open `https://play.example.com/join/<link name>` from your phone on mobile data. The page
   should show the server's status and address.
2. In HAProxy's stats, the `redstonepanel_join` backend should show the panel's server as up.
3. Open `http://<panel LAN address>:8444/join/<link name>` directly from outside your network:
   with **Only through the proxy** ticked it must be refused.

## If something doesn't work

| What you see | Do this |
| --- | --- |
| HAProxy shows the backend down | Check the LAN address and port 8444, and that the check URI is `/join/assets/join.css`. With HTTPS on the panel, tick **Encrypt (SSL)** and leave SSL checks off. |
| Every visitor shares one request limit | The panel doesn't know it's behind a proxy: set **The proxy's address** to the address HAProxy connects from, and tick **Use "forwardfor" option**. |
| Join links show the wrong address | Set **Address players open** to the public name, with `https://`. |
| Sign in with Discord says `redirect_uri` is wrong | The join pages' address changed: add its redirect in Discord's Developer Portal. |
| Visitors can still reach 8444 directly | Tick **Only through the proxy** and remove the forward on the router. |
| Players can't reach the game | HAProxy here carries web pages. Forward the game ports, or route Java by name (above). |

## Related

[Network setup: which one is mine?](network-setup.md) · [Cloudflare Tunnel](network-cloudflare-tunnel.md) ·
[User Manual: Join pages through a proxy](../03-the-dashboard.md#join-pages-through-a-proxy-haproxy-or-cloudflare-1219) ·
[Server names](../03-the-dashboard.md#server-names-on-cloudflare-129-host-names-1291)
