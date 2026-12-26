# RedstonePanel wiki

**RedstonePanel** is a free, self-hosted web panel for Minecraft **Java** and **Bedrock**
servers on your own Ubuntu or Debian machine, Raspberry Pi or Windows PC, or in Docker on a Mac or
a NAS. Every game server is a plain systemd service (a Windows service on Windows), or, if you
choose, its own Docker or Podman container; the panel installs with one command or an installer
and updates with `apt` (or **Update now** on Windows). Latest version: see [Releases](https://github.com/qrussell/redstonepanel/releases/latest).

<picture><source media="(prefers-color-scheme: light)" srcset="../guide/images/light/dashboard.png"><img src="../guide/images/dashboard.png" alt="The RedstonePanel dashboard"></picture>

## Start here

The wiki explains what RedstonePanel is and how it fits together. The step-by-step guides, the
reference for every screen, and the release notes live in the repository, so they are updated with
each release and always match the version you install.

| I want to… | Go to |
| --- | --- |
| Understand what it is and how it works | [How RedstonePanel works](How-It-Works.md) · [Architecture](Architecture.md) (what connects to what) · [Deployment layouts](../guide/guides/deployment-layouts.md) (every way to deploy) |
| Decide if it fits me | [FAQ](FAQ.md) |
| Set it up from nothing | [The guide: set up the panel](../guide/README.md) |
| Choose the right guide | [Which guide do I need?](Setup-Guides.md) |
| See what's coming | [Roadmap](Roadmap.md) |
| See what changed in a release | [What's New](../guide/guides/whats-new.md) |

## Install in one line

**Linux** (Ubuntu, Debian, Raspberry Pi OS):

```bash
curl -fsSL https://raw.githubusercontent.com/qrussell/redstonepanel/main/install.sh | sudo sh
```

Then open `http://<your-server>:8080/` and sign in with a Linux account in the `sudo` group.

**Windows** 11 or Server 2022/2025: download `RedstonePanel-<version>-x64.msi` from the
[latest release](https://github.com/qrussell/redstonepanel/releases/latest), open it and click
through; the panel opens in your browser. Details in [On Windows](../guide/guides/installation.md#on-windows).

**Mac, NAS or any Linux with Docker** (1.41): run the official image
`ghcr.io/qrussell/redstonepanel`, with host networking. Steps in
[Run the panel in Docker](../guide/guides/run-the-panel-in-docker.md).

## What it does

- **Servers:** Java (Vanilla, Paper, Purpur, Fabric, Quilt, NeoForge, Forge, any version, or from a modpack) and Bedrock side by side, each with
  the Java it needs. Create, import, export, update, uninstall and restore.
- **Mods and plugins:** a Modrinth and Hangar catalog with bundles, dependencies and updates
  with undo; drag-and-drop `.jar`, `.mcpack` and `.mcaddon` files.
- **Worlds kept safe:** scheduled backups of running servers, one-click restore with undo.
- **Players:** live chat and commands, player roles, whitelist editing and an access log.
- **Files:** a file manager and text editor for each server's folder.
- **Awareness:** a host dashboard, Needs attention, Discord and webhook notifications, an
  activity log, scheduled restarts that warn players.
- **Containers (optional):** run a Java server in its own Docker or Podman container, run the
  panel itself in Docker, or import or manage the Minecraft containers you already run.
- **Clusters:** one master panel manages the servers on all your machines, with every tab.
- **Security:** Linux, Windows or panel accounts with roles, passkeys, optional two-factor
  sign-in, HTTPS, optional trusted-LAN access.

The whole list, with what's planned next: [Features](Features.md).

## Help and feedback

- Chat, quick questions and release announcements: the
  [RedstonePanel Discord](https://discord.gg/B5YkQm3zaX).
- Questions and ideas: the
  [features and roadmap discussion](https://github.com/qrussell/redstonepanel/discussions).
- Bugs: [open an issue](https://github.com/qrussell/redstonepanel/issues).
- Security problems: a private
  [security advisory](https://github.com/qrussell/redstonepanel/security/advisories/new).

*These pages are kept in the repository under `docs/wiki/` and published here whenever they
change. To suggest an edit, open a merge request or issue against that folder.*
