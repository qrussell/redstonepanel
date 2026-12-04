# Network setup: which one is mine?

> **For:** anyone deciding how people, and you, reach the panel and the game servers.
> **You end up with:** the one guide that fits your network, and a clear idea of what each choice
> opens to the internet.
> **Time:** 5 minutes to choose · **You need:** to know whether players are only at home or
> also outside.

RedstonePanel carries three kinds of traffic, and each can be reached in a different way. Choosing
a network setup means choosing, for each kind, who may reach it:

| Traffic | What it is | Port (default) |
| --- | --- | --- |
| **The game** | Java and Bedrock players | The server's port (Java 25565; Bedrock 19132 and up) |
| **The panel** | You and your helpers, signed in | 8080 (HTTP) or 8443 (HTTPS) |
| **Join pages** | A public page per server: address, version, online or not | 8444 |

A web address can pass through a tunnel or a proxy. **The game itself never does**: Minecraft's
own traffic needs a forwarded port (or a VPN). That one fact decides most setups.

## The picture

Diagrams are Mermaid, which GitHub and GitLab draw by themselves. An arrow points the way a connection is *started*; a dotted arrow is optional or outgoing. Addresses are examples.

```mermaid
flowchart LR
  Pl["Players away from home"]
  Fr["You and your helpers,<br/>away from home"]
  subgraph H["Your home or office"]
    R["Router<br/>(home router, pfSense, OPNsense)"]
    subgraph M["The machine"]
      G["Game servers<br/>Java TCP 25565<br/>Bedrock TCP + UDP"]
      J["Join pages 8444"]
      P["Panel 8080 or 8443"]
    end
    L["Players and you at home"]
  end
  L -->|"LAN address"| G
  L --> P
  Pl -->|"1. forwarded game ports"| R
  R --> G
  Pl -->|"2. a tunnel or proxy, web pages only"| T["Cloudflare Tunnel or HAProxy"]
  T -.->|"join pages (and the panel, if you choose)"| J
  Fr -->|"3. a VPN into your network"| P
```

Three ways in, for three jobs: **forwarded ports** carry the game, a **tunnel or proxy** carries
web pages, and a **VPN** carries everything for people you trust. Most homes use the first for
players and the second for the join pages.

## Pick your setup

| My situation | Guide |
| --- | --- |
| Only people on my home or office network play, and nobody needs to come in from outside | [Internal network only](network-internal-only.md) |
| Friends outside my home play, and I have a normal home router (the box from the provider, or a TP-Link, Asus, Ubiquiti and similar) | [A basic home router](network-home-router.md) |
| I want the panel and join pages on my own domain with a real certificate and no forwarded web port | [Cloudflare Tunnel](network-cloudflare-tunnel.md) (the game still needs the home-router guide) |
| I already run HAProxy (for example on pfSense) for my website | [HAProxy](network-haproxy.md) |
| I use pfSense or OPNsense and Bedrock players outside fail at the trust prompt | [Setup guide E](setup-guides.md#e-bedrock-behind-pfsense-or-opnsense), then [A basic home router](network-home-router.md) |
| My provider shares one address between homes (CGNAT), or a second router sits in front of mine | [A basic home router](network-home-router.md#when-forwarding-cant-work-cgnat-and-double-nat) |
| Several machines, some at other places | [Adding nodes](adding-nodes.md), then the guide for each place |

You can combine them. A common home setup is **a basic home router** for the game plus
**Cloudflare Tunnel** for the panel and join pages.

## What each setup opens

| Setup | The game from outside | The panel from outside | Join pages from outside | Ports opened on your router |
| --- | --- | --- | --- | --- |
| Internal network only | No | No | No | None |
| A basic home router | Yes | Not recommended | Optional | Game ports (and 8444 if you want join pages) |
| Cloudflare Tunnel | Needs forwarding too | Yes, on your domain | Yes, on your domain | None for web pages |
| HAProxy | Needs forwarding too | Not through the join-page proxy | Yes, on your domain | 443 on the proxy |
| A VPN (Tailscale, WireGuard) | Yes, for people on the VPN | Yes, for people on the VPN | Yes, for people on the VPN | None, or the VPN's own |

**Rules that hold for every setup**

- Never forward the panel's port (8080 or 8443) to the internet. Use a VPN, or a Cloudflare Tunnel
  with **Require two-factor for admins** turned on.
- Leave RCON, Bedrock's LAN discovery (UDP 7551) and Phantom closed to the internet.
- Give each machine a fixed LAN address (a DHCP reservation in the router) before you forward
  anything.
- Test from a phone on mobile data, not from home.

## Find out what your router allows

Open **🔀 Port forwarding → Your internet address → Ask the router**, then read the address:

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/port-forwarding.png"><img src="../images/port-forwarding.png" width="620" alt="The Port forwarding page: your internet address, what to forward, and Port check"></picture>

| The address you see | It means |
| --- | --- |
| A normal public address | You can forward ports. Use [a basic home router](network-home-router.md). |
| 100.64.x.x to 100.127.x.x | Your provider shares one address between homes (carrier-grade NAT). Forwarding can't work. |
| 192.168.x.x or 10.x.x.x | Another router sits in front of yours (double NAT). |

## If something doesn't work

Every network guide ends with its own checks. For the general ones, start with the manual's
[Players can't connect](../20-troubleshooting.md#players-cant-connect) and the **Port check** at the top of
**🔀 Port forwarding**.

## Related

[Setup guides](setup-guides.md) · [Architecture](../../wiki/Architecture.md) (what talks to what) ·
[User Manual: Port forwarding](../03-the-dashboard.md#port-forwarding) · [FAQ](../../wiki/FAQ.md)
