[← Guide home](README.md) · [‹ 15. Restore a removed server](15-restore-a-removed-server.md) · [17. Panel Settings: name, HTTPS, sign-in ›](17-panel-settings.md)

# 16. Users

**👥 Users** (admins) manages panel accounts.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/users.png"><img src="images/users.png" alt="Panel users"></picture>

- **Add user**: a username, a password of at least 8 characters, and a role:
  - **User** can do what you allow on the servers you pick, under **Servers**
    (see [What a helper may do](#what-a-helper-may-do)). A new user account sees no servers
    until you give it some;
  - **Admin** can do everything on every server, and also manage panel users and Panel
    Settings, create, import, uninstall and purge servers, restore backups, and delete backups
    and removed servers.
- For each account you can change the role, **Reset password**, **Disable** (it can't sign
  in until enabled again) or **Delete**.
- Accounts with two-factor sign-in on show **2FA**. **Reset two-factor** turns it off for
  someone who lost their phone; they sign in with their password and set it up again.
- Linux accounts aren't listed here; they're managed with the usual Linux tools.

An admin account controls a service that runs as root, so treat it like `sudo` access.

## What a helper may do

**Servers** next to a user account opens what that account may do, server by server:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/user-servers.png"><img src="images/user-servers.png" alt="What a user account may do on each server"></picture>

| Tick | Lets them |
| --- | --- |
| **View** | See the server on the dashboard and in the list, its Overview, performance and logs. |
| **Start only** *(1.28)* | Start it (and wake it from sleep mode), but not stop or restart it. |
| **Console & chat** | Read the console, send commands and chat. |
| **Start/stop/restart** | Start, stop and restart it, and dismiss a crash card. |
| **Players** | Whitelist, operators, kick, ban, and the access log. |
| **Files** | The Files tab, **Export Server**, and SFTP for this server. |
| **Mods & plugins** | Install, update, turn off and remove mods, plugins and add-ons. |
| **Settings** | `server.properties`, scheduled restarts, updating the server and its update settings, saving and applying templates. |
| **Backups** | Make and download backups and world downloads, and set the schedule. Restoring stays with admins. |

- Pick **Moderator** (view, console and players) or **Co-owner** (everything in the table)
  from the list, or tick boxes yourself. **No access** hides the server from them.
- **Every server** at the top applies to all servers, including ones added later.
- Creating, importing, uninstalling and restoring servers, editing templates, Java, memory
  and limits, moving servers between machines and Panel Settings stay with admins whatever
  is ticked.
- A user sees only their servers: the dashboard, the list, Needs attention and the activity
  log leave the rest out. With nothing ticked they see a note to ask an admin.
- On a cluster, the master keeps what its users may do on node servers too.
- **Updating from before 1.18:** user accounts that already existed keep what users could
  always do (everything in the table except **Files** and **Mods & plugins**) on every
  server, so nothing changes for them until you narrow it. Visitors let in by trusted-LAN
  sign-in have the same rights.

---

[← Guide home](README.md) · [‹ 15. Restore a removed server](15-restore-a-removed-server.md) · [17. Panel Settings: name, HTTPS, sign-in ›](17-panel-settings.md)
