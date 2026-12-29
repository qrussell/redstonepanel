[← Guide home](README.md) · [‹ 6. Live Chat](06-live-chat.md) · [8. Maintenance: templates, export, update, uninstall ›](08-maintenance.md)

# 7. Configuration, player roles and the whitelist

**Visual Editor**: every setting in `server.properties`, as a form.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/configuration.png"><img src="images/configuration.png" alt="Configuration, visual editor"></picture>

Type in the filter box to find a setting quickly, for example `difficulty`, `pvp`, `rcon` or
`port`.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/configuration-filter.png"><img src="images/configuration-filter.png" alt="Filtering properties"></picture>

Click **Save Changes**, then **Restart** the server so it reads the new settings.

**Raw Text** is the same file as plain text, for pasting a whole configuration or editing
settings the form doesn't know.

**A Bedrock server that shows only its ports?** Bedrock servers created before 1.16.4 got a
`server.properties` with only `server-port`, `server-portv6` and `query.port`. They run on
Bedrock's built-in defaults, but the form has nothing else to show. Updating the server's
Bedrock version doesn't replace that file. Either add the settings you want as lines in **Raw
Text** (for example `difficulty=normal`), or stop the server, copy `server.properties` from a
fresh Bedrock download into its folder with **Files**, set `server-port` and `server-portv6`
back to the values it had, and start it again.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/configuration-raw.png"><img src="images/configuration-raw.png" alt="Raw server.properties"></picture>

**Player Roles** lists players seen in the server's logs plus everyone already in the
permissions file, with a role for each:

- **Java:** *Operator* (in `ops.json`) or *Member*;
- **Bedrock:** *Operator*, *Member* or *Visitor* (in `permissions.json`).

Changing a role takes effect at the next restart.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/player-roles.png"><img src="images/player-roles.png" alt="Player roles"></picture>

**Whitelist & Access** shows who is on, who may join and who has tried:

- **Online now**: the players on the server, each with **Kick** and, on Java, **Ban**. Java
  servers with RCON answer straight away; otherwise the list comes from the server's log and
  can be up to 30 seconds behind.
- **Whitelist** (Java `whitelist.json`, Bedrock `allowlist.json`): whether it's on
  (`white-list` or `allow-list` in `server.properties`; turn it on in the Visual Editor), each
  player on it with their last join, **Allow** to add a player and **Remove**. While the server
  runs, changes go through its console (RCON for Java, screen for Bedrock) and apply at once;
  otherwise the panel edits the file and the server reads it when it starts. A Java player
  needs a UUID, which the panel takes from its access log, `usercache.json`, the offline-mode
  formula or Mojang, in that order.
  **Send invite** beside **Allow** sends someone this server's join page or one of your
  [invite links](17-panel-settings.md#invite-links-136), by your email app, a Discord message or
  copied. Admins and accounts with the server's **Players** permission can use it, up to 20 invites
  an hour each; only admins can save the message as the server's own.
- **Banned** (Java, `banned-players.json`): each banned player with the reason, when, and who
  banned them, and **Unban**. Type a name and an optional reason to ban someone who isn't
  online. Bedrock has no ban list: keep someone out with the allowlist, or remove them now
  with **Kick**.
- **Turned away in the last 7 days**: players the server refused who still aren't allowed,
  how often, and why. **Allow** puts one on the whitelist, and **Unban** lifts a ban.
- **Access log**: who joined, left or was turned away (not on the whitelist, banned, wrong game
  version, server full). Filter by player name or ID, event and period (24 hours to 90 days).
  Each row has **Kick** while that player is online and, on Java, **Ban**.

**Kick** removes a player, with an optional reason they see; they can join again straight away.
**Ban** also removes them if they're online, and keeps them out until you **Unban** them. A kick
needs the server running. On a running Java server, kicking, banning and unbanning go through
RCON: open **Live Chat** once to set it up. A stopped Java server's ban list is edited directly,
and the server reads it when it starts. Bans are by name and UUID, never by address. Users and admins may kick and ban,
as with the console, and each one goes in the activity log with who did it.

The access log comes from the server's own console and log files, which the panel reads every
30 seconds, so it covers players who joined before the panel was installed too, as far back as
the logs go. Only names and IDs are kept, never addresses, in
`/var/lib/redstonepanel/players/`, for 90 days. Purging a server deletes its log. Bedrock
doesn't log refused joins, so on Bedrock the log shows joins and leaves only.

The dashboard's **Needs attention** lists players turned away in the last 24 hours who still
aren't allowed, and **Notifications** can send a message when a player joins or is turned away.

**Permissions (Raw)** edits `ops.json` (Java) or `permissions.json` (Bedrock) directly.

---

[← Guide home](README.md) · [‹ 6. Live Chat](06-live-chat.md) · [8. Maintenance: templates, export, update, uninstall ›](08-maintenance.md)
