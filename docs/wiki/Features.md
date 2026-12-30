# Features

Everything RedstonePanel does today, and what's planned next. It's free and open source (MIT),
with every feature in the one panel. The version in brackets is the release that added it. For
how each one works, see the [user manual](../guide/README.md); for the order of what comes next
and why, see the [Roadmap](Roadmap.md).

**Available** means it's in the current release (**1.43.0**). **Planned** means it's on the
roadmap; version numbers are targets, not promises.

## Available today

### Where it runs

- **Linux:** Ubuntu 24.04, 26.04 and 26.10, Linux Mint 22 and 23, Debian 13 and 64-bit
  Raspberry Pi OS, on x86-64 and ARM64 (1.16.9). One-line install, or the signed apt repository.
- **Windows:** an installer for Windows 11 and Windows Server 2022 and 2025 (1.22 to 1.24), every
  game server an ordinary Windows service. Windows 10 installs but isn't tested.
- **Docker:** the panel as an official image for macOS (Docker Desktop, OrbStack), NAS boxes and
  any Linux with Docker (1.41), with or without host networking (1.43).
- **Clusters:** one master panel manages the servers on every machine, Linux and Windows mixed
  (1.15, 1.24), and updates each node from its card (1.35.2).
- **Updates and removal:** **Update now** from the panel, also for the Docker image (1.41.1);
  removing the panel asks what happens to each server first (1.23.2).

### Servers

- **Java and Bedrock** side by side, on the Minecraft version you choose, each Java server with
  the Java it needs, installed on demand (1.13.1).
- **Server types:** Vanilla, Paper and Purpur for plugins; Fabric, Quilt, NeoForge and Forge for
  mods (1.9, 1.20).
- **Modpacks:** search Modrinth's modpacks, or upload a `.mrpack` or a CurseForge server pack;
  only the server-side mods are installed (1.20).
- **Run as a service, or in a Docker or Podman container** that sees only its own folder, per
  server, with Install Docker and Install Podman buttons: Java (1.40) and Bedrock (1.42) on Linux,
  Java in Docker Desktop on Windows (1.43).
- **Change type or version in place** with a preview, a backup first, Undo and Roll back the
  last update (1.19).
- **Templates, import and export** (.zip, .tar.gz, .tar), and **restore a removed server**
  (1.6).
- **Servers you set up yourself** are found and can be brought into the panel (1.21.3), and so
  can **Minecraft containers** you already run: import one, or manage it where it is, with Undo
  (1.41).
- **Choose where servers are kept** (1.21.1), **Start at boot** per server (1.25), **sleep mode**
  that stops an empty server and starts it when a player joins (1.26), and **opening hours**
  that start and stop a server by itself on the days and times you pick (1.39).
- **Scheduled restarts** that warn players in game first.

### Running a server day to day

- **Console and Live Chat** with **quick commands** (1.21.4), on Java and Bedrock.
- **Settings editors:** `server.properties`, a Visual Editor for any key=value file (1.21.7),
  greyed settings when a managed container sets them (1.43).
- **Files:** a file manager and text editor for each server's folder (1.10), **SFTP** for
  FileZilla or WinSCP (1.18), and a **terminal** in the browser for admins on Linux (1.21.10).
- **Players:** roles (operator and member), the whitelist, kick, ban and unban (1.16.2), and an
  access log of who joined, left or was turned away (1.14.2).
- **Ports:** each server's ports handed out without clashes, mod and plugin ports included
  (1.21.9), and a **port check** that finds and fixes conflicts (1.23.1).
- **Move or copy a server** to another machine in the cluster, with a pre-copy so big worlds are
  down for less time (1.16, 1.16.13).

### Mods, plugins and add-ons

- **Drag and drop** `.jar`, `.mcpack` and `.mcaddon` files, checked for the right Minecraft
  version and missing dependencies (1.12).
- **A catalog** from Modrinth and Hangar, with bundles, a starter set, dependencies installed for
  you, updates with a world backup first, and undo (1.13, 1.14).
- **Player packs:** the mods players need, built from a mod server's own folder and offered on
  its join page (1.21.6).
- **Phantom** for Bedrock servers, so a server on another port shows under LAN Games (1.13.2).

### Worlds and backups

- **Scheduled and on-demand backups** with retention by count and age, and restore with undo
  (1.7).
- **Copies off the machine:** on another cluster node (1.16.8), or on an SSH server or
  S3-compatible storage (1.16.11), and whole Bedrock backups (1.29.3).
- **A weekly restore check** of each server's newest backup (1.38.2).
- **A world library:** save, upload, switch and reuse worlds apart from any server (1.31).
- **A world map** for every server: BlueMap or squaremap in one click, or drawn by the panel for
  vanilla and Bedrock, also on join pages (1.30).

### Knowing what's going on

- **A dashboard** for each machine and the whole cluster: CPU, memory, disks, network and every
  server's use, with a **Needs attention** list (1.11).
- **Performance:** tick health (TPS), 24-hour and 7-day charts, suggestions, a Memory setting and
  optional hard memory and CPU limits (1.17).
- **Why did it crash?** A Last crash card with the cause in plain words and a fix to try
  (1.17.1).
- **Update alerts** for every server type, and automatic Bedrock updates (1.16.12).
- **Security checks** for each server (whitelist, online-mode, RCON, Log4Shell) with Fix buttons
  (1.33).
- **Notifications** to Discord or any webhook, an **activity log** of who changed what (1.38.2),
  and `redstonepanel doctor` for a support report (1.38.2).

### Players and your community

- **Join pages:** a public page per server with its address, whether it's online and how to
  join, off until you turn it on (1.21.5), through HAProxy or Cloudflare (1.21.9), with a
  **Start** button (1.26) and who may see it set by permission (1.28).
- **A Community page:** a public front page for your servers, Discord, rules and announcements
  (1.38), and a **WordPress plugin** that shows it on your own site (1.38.3).
- **Discord, through the panel's own bot:** `/start` (1.27), **Sign in with Discord** and
  **Whitelist by Discord** (1.28), a server list with a channel and roles per server (1.32),
  each server's **chat in Discord** both ways (1.34), `/mc` commands (1.35) and **invite links**
  with Apply to join and approval (1.36).

### Networking

- **Port forwarding:** a guide for your router (1.16.14), and **Open on router** that makes the
  forwards itself with UPnP (1.33.4).
- **Cloudflare Tunnel,** set up by the panel: the panel and join pages at your own names with a
  real certificate and nothing forwarded (1.29), and one host name per machine (1.29.1).
- **HTTPS** with Let's Encrypt or your own certificate, and real certificates for a master on the
  internet (1.15).
- **Finding panels on your network** for adding nodes (1.16.13), and the machine's own address
  for a panel in Docker (1.41.2).

### Signing in and security

- **Accounts:** Linux or Windows accounts and panel accounts, with **two-factor sign-in**
  (1.16.7), **passkeys** such as Windows Hello or a phone (1.24) and **Sign in with Discord**
  (1.28).
- **Permissions per server** for helpers, with Moderator and Co-owner presets (1.18), and
  **API tokens** for scripts and bots (1.25).
- **One-click sign-in** from the Windows Start menu (1.38.8), and optional trusted-LAN access.

### The panel itself

- **Light and dark** themes (1.21.2), a layout for **phones** that installs as an app (1.16.10),
  and a roomy sidebar with Find a server (1.38.3).
- **A first-run setup guide** (1.16.1), **? Help** links to the manual beside each section
  (1.37), Panel Settings with the basics first (1.34.4).
- **Accessible:** screen reader messages, named fields and readable colours (1.38.4).
- **A command line** (`redstonepanel`) for everything an admin does over SSH.
- **An AI assistant skill** with every release, to help set up, troubleshoot and report issues
  (1.41.3).

## Planned

### Next

- **The panel in your language** *(1.44, on main)*: a language menu on the sign-in page and
  in the panel's corner, Automatic by default (your browser's language), with **Spanish,
  Portuguese (Brazil), German and French** first. Each person's choice is kept in their own
  browser. [The design](../design/translations.md).
- **Bedrock in Docker Desktop on Windows panels** *(built, being tested)*: one Bedrock server
  per Windows PC in a container.
- **A Security card warning for risky containers** *(1.44, on main)*: a container
  managed in place that is privileged or can reach Docker itself is flagged, since it can take
  over the machine.
- **Send invite for the Players permission** *(1.44, on main)*: people who look after a server's
  players can send its join page or an invite link from Whitelist & Access, up to 20 an hour.
- **Manage in place, next steps:** maps drawn as the container's own account, and Bedrock
  containers managed in place.
- **The panel image on Docker Hub**, besides GitHub's registry.

### Later in the languages work

- More languages, once someone offers to check one
  ([translating](https://github.com/qrussell/redstonepanel/blob/main/docs/maintainers/translating.md)).
- The join pages, the Community page, Discord messages and the manual in other languages.
- Right-to-left languages.

### Ideas under consideration

- **Whitelist kept in step across servers** from the cluster master.
- **Scheduled commands and announcements,** such as a daily message or `save-all`.
- **World tools:** a new world with a seed, and pre-generating with Chunky from a button.
- **Send invite for helpers** with the Players permission (today admins only).
- **Windows on ARM.**

### When someone asks for it

- A **CurseForge** browser in the panel, with your own CurseForge API key.
- **Adopting a node over SSH.**
- **Velocity** proxy support for networks across nodes.

### Not planned

Requiring Docker, Flatpak, load balancing, converting worlds between Java and Bedrock,
downgrading worlds, and multi-tenant hosting or paid tiers. The reasons are on the
[Roadmap](Roadmap.md#not-planned-and-why).

Tell us what you'd use first in the
[discussions](https://github.com/qrussell/redstonepanel/discussions) or on
[Discord](https://discord.gg/B5YkQm3zaX).
