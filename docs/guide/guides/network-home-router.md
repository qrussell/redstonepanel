# Network setup: a basic home router

> **For:** you run servers at home and friends outside your home should join, with a normal home
> router (the provider's box, or TP-Link, Asus, Ubiquiti and similar).
> **You end up with:** players on the internet joining your Java and Bedrock servers, with the panel
> still private.
> **Time:** about 20 minutes · **You need:** admin access to the router, and a router that has a
> public address (checked in step 1).

pfSense and OPNsense need two extra things for Bedrock; use [setup guide E](setup-guides.md#e-bedrock-behind-pfsense-or-opnsense)
alongside this one.

## The layout

Diagrams are Mermaid, which GitHub and GitLab draw by themselves. An arrow points the way a connection is *started*; a dotted arrow is optional or outgoing. Addresses are examples.

```mermaid
flowchart LR
  Pl["Friends on the internet"] -->|"203.0.113.7 plus the game port"| R
  subgraph H["Your home"]
    R["Router<br/>WAN address 203.0.113.7"]
    subgraph M1["Machine 1, 192.168.1.20"]
      J["Java 25565 (TCP)"]
      B["Bedrock 19132 (TCP)<br/>and its UDP gameplay port"]
      W["Join pages 8444 (TCP)"]
    end
    subgraph M2["Machine 2, 192.168.1.21 (a node)"]
      J2["Java 25565 (TCP)"]
    end
    R -->|"forward 25565 to .20"| J
    R -->|"forward 19132 + UDP to .20"| B
    R -->|"forward 8444 to .20, optional"| W
    R -->|"forward 25566 to .21:25565"| J2
  end
  M1 -.->|"UPnP, if you chose Open on router"| R
  M2 -.->|"UPnP: each machine asks for its own"| R
  L["You, at home"] -->|"192.168.1.20:25565<br/>(the LAN address)"| J
```

Each outside port can go to only one machine, so the second Java server is offered as outside port
25566. The panel's own port (8080 or 8443) is not forwarded. People at home use the LAN address.

## Before you start

- **Fixed LAN addresses.** In the router, give each machine that runs servers a DHCP reservation. A
  forward stops working when the machine's address changes.
- **Which kind of player is it?** Players at home use the LAN address and need no router changes
  (see [Internal network only](network-internal-only.md)). This guide is for players elsewhere.

## Steps

### 1. Check that forwarding can work

Open **🔀 Port forwarding → Your internet address → Ask the router** (or type your address).

- A normal public address: continue.
- **100.64.x.x to 100.127.x.x** (your provider shares one address) or a **private address**
  (192.168.x.x, 10.x.x.x, a second router in front of yours): forwarding can't work yet. Go to
  [When forwarding can't work](#when-forwarding-cant-work-cgnat-and-double-nat).

The panel never asks an outside "what's my IP" website. It asks your own router (NAT-PMP or UPnP);
if that doesn't answer, type the address or a dynamic DNS name.

### 2. Choose how to forward: by hand, or with UPnP

| | By hand | Open on router (UPnP) |
| --- | --- | --- |
| You do | Add each forward in the router | Turn on UPnP once; the panel makes and renews the forwards |
| Two machines both want 25565 | You choose the outside ports | The second gets the next free outside port automatically |
| Bedrock address | You set `server-udp-ports` yourself | The panel writes it and keeps your address current |
| Good for | A router with UPnP off, or double NAT | A router that supports UPnP and a household you trust |

#### By hand

1. Open **🔀 Port forwarding**. **Forward these** lists every forward: outside port, protocol, the
   machine's LAN address, inside port, and what it's for. **Copy as text** copies the list.
2. In your router's NAT or port-forwarding page, add each line:
   - **Java:** TCP on the server port.
   - **Bedrock 1.26.50 and later** (the default): TCP on the server port **and** UDP on its
     `server-udp-ports`. Keep the outside and inside port the same.
   - **Older Bedrock** (`transport=raknet`): UDP on the server port.
   - Geyser (UDP) and Simple Voice Chat (UDP) appear in the list when they're set up.
3. **How to set it up** on the same page writes the exact values for pfSense and for other routers.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/port-forwarding.png"><img src="../images/port-forwarding.png" width="620" alt="The Port forwarding page: what to forward, for every machine"></picture>

#### With UPnP (Open on router)

1. Turn on UPnP (or NAT-PMP) in the router. Many routers ship with it off.
2. In **Port forwarding**, tick **Open on router** for each machine. On a cluster master the nodes
   are listed too, and each machine asks the router for its own forwards.
3. Press **Check the router**. It reads the router's forwards and says which point to the wrong
   machine or port.
4. Two servers on different machines that want 25565 get different outside ports (for example
   25566 to the second one). Join pages, Discord and Server names show the outside port.
5. A Bedrock server gets your public address in `server-udp-ports` (`address:outside:inside`) and
   needs one restart from the panel each time that address changes.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/port-forwarding-router.png"><img src="../images/port-forwarding-router.png" width="620" alt="Open on router: a forward for each machine, one of them on another outside port"></picture>

### 3. Join pages for your friends (optional)

A join page tells players the address, version and how to join. It has its own port, **8444**, so
you can forward just that and keep the panel off the internet.

1. **🔗 Public pages**: confirm the public port, then **Set up** a server, tick **Make this server's
   join page public** and **Save page**.
2. Forward **TCP 8444** to the panel's machine.
3. Copy the link and send it.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/join-pages.png"><img src="../images/join-pages.png" width="620" alt="The Join pages page in the panel"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/join-page-addresses.png"><img src="../images/join-page-addresses.png" width="620" alt="A join page's form: the link name and the Server address in Minecraft"></picture>

Prefer a name on your own domain and no forwarded web port? Use a
[Cloudflare Tunnel](network-cloudflare-tunnel.md) for this step.

### 4. Give players a name instead of a number (optional)

Your address can change. **Server names** (Cloudflare) keeps a name pointing at it; or use any
dynamic DNS service and type its name under **Your internet address**. See
[Cloudflare Tunnel](network-cloudflare-tunnel.md#server-names-for-the-game).

## Test it

1. Use a phone **on mobile data**, not Wi-Fi.
2. Add the server in Minecraft with `<your address or name>:<outside port>`.
3. At home, join with the LAN address instead: many routers don't loop the public address back
   inside. A join page's **At home** line shows it.
4. **Port forwarding → Check from here** only works when your router loops connections back
   inside, so "No answer" doesn't prove a forward is wrong. The phone test does.

## When forwarding can't work: CGNAT and double NAT

```mermaid
flowchart LR
  Pl["Friends on the internet"] -->|"shared address 100.64.x.x"| C["Your provider's router<br/>(shares one address between homes)"]
  C -->|"your router gets a private WAN address"| R["Your router, forwards stop here"]
  R --> M["Machine"]
```

If your address starts with 100.64 to 100.127, or your router's WAN address is private, forwarding
can't work whatever the router says. What does:

- Ask your provider for a **public IPv4 address** (often free or a small fee), or for **bridge mode**
  on their box if it is doing the NAT. For double NAT, put the first router in bridge mode, or
  forward on both.
- Run the game server on a **cluster node on a VPS** with a public address, and keep the master at
  home. See [Adding nodes](adding-nodes.md).
- Use a **VPN** (Tailscale, WireGuard) for players you trust. See
  [Internal network only](network-internal-only.md#let-people-in-from-outside-without-opening-the-router-a-vpn).
- A Cloudflare Tunnel doesn't help the game: it carries web pages only.

## If something doesn't work

| What you see | Do this |
| --- | --- |
| Friends can't connect, you can | Test from mobile data. Check **Port check** and the machine's firewall (`sudo ufw status`). **Needs attention** lists blocked ports with the fix. |
| Open on router says the router didn't answer | UPnP must be on. A second router in front of yours doesn't pass UPnP: forward on both or bridge the first. On Windows with several network adapters, update to 1.34.2 or later. |
| Bedrock players get to the trust prompt, then an error | The router rewrites outgoing ports (pfSense and OPNsense do): [setup guide E](setup-guides.md#e-bedrock-behind-pfsense-or-opnsense). Also check `server-udp-ports` has your public address. |
| Bedrock "spyglass" error and nothing in the log | `allow-list` is on and empty. See [Players can't connect](../20-troubleshooting.md#players-cant-connect). |
| Two servers want the same outside port | Turn on **Open on router**, or give one server another port in **Configuration**. |
| A forward stopped working by itself | The machine's LAN address changed. Make a DHCP reservation, then fix the forward. |
| The join page shows an address that doesn't work | Check **Your internet address** and the page's **Server address in Minecraft** (add `:port` if the router shows another port outside). |

## Related

[Network setup: which one is mine?](network-setup.md) ·
[Setup guides D and E](setup-guides.md#d-players-from-the-internet) ·
[User Manual: Port forwarding](../03-the-dashboard.md#port-forwarding) ·
[The router in Troubleshooting](../20-troubleshooting.md#the-router-forwards-upnp-pfsense-and-opnsense)
