# Network setup: internal network only

> **For:** a household, club, school or office where everyone who plays is on the same network (or
> on a VPN into it), and nothing should be open to the internet.
> **You end up with:** servers and a panel that work on your network, with nothing forwarded on the
> router.
> **Time:** about 10 minutes · **You need:** the panel installed, and the machine's LAN address.

This is the simplest and safest setup. Players on your network join with the machine's **LAN
address**. People who are away join over a **VPN** (see the end), which treats them as if they were
home.

## The layout

Diagrams are Mermaid, which GitHub and GitLab draw by themselves. An arrow points the way a connection is *started*; a dotted arrow is optional or outgoing. Addresses are examples.

```mermaid
flowchart LR
  subgraph LAN["Your network, 192.168.1.0/24"]
    D["Your PC or phone<br/>browser"]
    C["Players<br/>PCs, phones, consoles"]
    subgraph M["The machine, 192.168.1.20 (fixed address)"]
      P["Panel 8080 or 8443"]
      S["Game servers<br/>Java 25565, Bedrock 19132 and up"]
    end
    R["Router<br/>no forwards, UPnP off"]
  end
  D -->|"http://192.168.1.20:8080"| P
  C -->|"192.168.1.20:25565"| S
  P -->|"starts, stops, backs up"| S
  M -.->|"outgoing only: downloads, Discord"| I["The internet"]
  R ---|"no inbound forwards"| I
  V["Trusted friends away from home"] -.->|"VPN (WireGuard, Tailscale)"| LAN
```

Nothing from the internet reaches the machine. The dotted lines are the only traffic that crosses
the router, and all of it starts inside.

## Before you start

- Give the machine a **fixed LAN address**: a DHCP reservation in the router. Everything below
  depends on the address not changing.
- Find that address: **🔀 Port forwarding** lists each machine's LAN address.
- Your router needs no changes. **Do not** turn on **Open on router** or forward any port.

## Steps

1. **Open the panel on your network.** On the machine itself it is `http://localhost:8080`; from
   another device use `http://<LAN address>:8080`. Windows uses the same ports.
2. **Choose the connection.** Under **🛡️ Settings → Basics → Connection**, plain **HTTP** is fine
   on a trusted home network. Choose **HTTPS** when other people share the network (a school or
   office), or when you want passkeys or to install the panel on a phone: browsers allow both only
   over HTTPS. The panel makes its own certificate; install its CA on your devices once to remove
   the browser warning (the card has a download).
3. **Decide how people sign in.** **Sign-in** under **Basics** offers **Always required
   (recommended)** and **Not required on the local network**. The second lets devices on the
   private networks you list manage servers without signing in, as the *User* role, but everyone on
   those networks gets in, **including guests on your Wi-Fi**. Use it only on a network you
   control. Users, settings and uninstalling always need an admin sign-in.

   <picture><source media="(prefers-color-scheme: light)" srcset="../images/light/panel-settings-1.png"><img src="../images/panel-settings-1.png" width="420" alt="Panel Settings: the Connection and Sign-in choices"></picture>

4. **Give players the address.** Create a server, then give players
   `<LAN address>:<port>` (for example `192.168.1.20:25565`). A Bedrock server also needs its
   port. A **Join page** can show what to type: a visitor on the server's own network sees an
   **At home** line with the machine's LAN address and the server's port. With no internet
   address set anywhere, the page asks everyone else to get the address from you.

   <picture><source media="(prefers-color-scheme: light)" srcset="../images/light/join-page.png"><img src="../images/join-page.png" width="420" alt="A server's join page, as a player sees it"></picture>
5. **Bedrock on consoles and phones.** The panel opens UDP 7551 in the machine's firewall so
   Bedrock servers appear under **Friends → LAN Games**. A Bedrock server not on port 19132 can be
   given a **Phantom** (Add-ons → **Server tools**) so consoles still list it.
6. **Keep the machine's firewall closed to the rest.** The panel manages `ufw` for you (Linux) or
   Windows Defender Firewall rules (Windows). **Needs attention** on the dashboard lists any game
   port that is blocked, with the command that opens it.

## What works without the internet, and what doesn't

The panel and your servers run on your network. Some features reach out to other companies'
servers and need **outgoing** access only (no forwarded port):

| Feature | It needs to reach |
| --- | --- |
| Creating or updating servers, mods and modpacks | The software vendors' download sites (Mojang, PaperMC, Modrinth and so on) |
| Discord bot, alerts, sign-in | `discord.com` and `gateway.discord.gg` on port 443 |
| Cloudflare Tunnel | Cloudflare on outgoing port 7844 |
| Update checks | The release sources the panel uses |

If a machine has no outgoing access, existing servers keep running, but creating or updating
servers fails until it has it.

## Test it

1. From a second device on the network, open `http://<LAN address>:8080` and sign in.
2. From that device, add the server in Minecraft with `<LAN address>:<port>`.
3. In the panel, open **🔀 Port forwarding → Port check**. It must show no problems.

## Let people in from outside without opening the router: a VPN

Players you trust can reach a server at home through a VPN: **WireGuard** (built into pfSense and
OPNsense) or **Tailscale**. Their VPN address then works like a LAN address:

- Each person installs the VPN and joins it.
- They use the machine's address **on the VPN** (for Tailscale, its `100.x` address) in Minecraft
  and in the browser.
- Nothing is forwarded on your router, and the panel stays off the internet.

For a cluster over a VPN, make the join code with the master's VPN address; see
[Adding nodes](adding-nodes.md).

## If something doesn't work

| What you see | Do this |
| --- | --- |
| A device on the network can't open the panel | Check the machine's firewall and that you used the LAN address and the right port (8080 for HTTP, 8443 for HTTPS). |
| Players can't join from another device | Check `ufw status` or Windows Firewall: **Needs attention** lists blocked game ports. Check the server's version matches the player's. |
| The browser says the connection isn't private | HTTPS uses the panel's own certificate. Accept it once, or install the CA from **Settings → Connection**. |
| The LAN address changed | Make a DHCP reservation in the router, then update what players use. |
| A Bedrock server doesn't appear in the LAN list | Join once through **Servers → Add Server** with the address and port; after that the LAN list works. See [Troubleshooting](../20-troubleshooting.md#bedrock-servers). |

## Related

[Network setup: which one is mine?](network-setup.md) ·
[A basic home router](network-home-router.md) · [Quick start](quick-start.md) ·
[User Manual: Settings and HTTPS](../17-panel-settings.md#17-panel-settings-name-https-sign-in)
