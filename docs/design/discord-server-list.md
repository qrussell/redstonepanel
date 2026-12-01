# A server list in Discord, kept up to date by the panel

Status: **released in 1.32.0** (branch feature/discord-server-list, 29 Nov 2026) · Suggested slot: **1.32** (after 1.30's world Map and 1.31's world
library) · Written 29 Nov 2026 · Registering per server and Discord access (Member, groups, server roles) added 29 Nov 2026

Asked for by Quentin on 29 Nov 2026: "Can the servers channel auto create based on the servers that
have join pages?" Free core, built on the 1.27 bot (`/start`), 1.28 Sign in with Discord and join
pages by permission, and 1.29's server names.

## The admin problem

A community's Discord usually has a #servers channel that someone keeps by hand: each server's
name, address, version and how to join. It goes stale the day an address, a version or a modpack
changes, and it can't say whether a server is running. The panel already knows all of that from
the join pages, and since 1.28 it knows who may see each page. With this, the admin ticks one box
and the bot keeps the channel right: a server gets a join page and it appears; its page is turned
off or the server is removed and it goes; it starts, sleeps or stops and its message says so.

## What players see

One message per server, in the order of the join pages' names:

- **Title**: the server's name (the join page's title), with its edition, Minecraft version and
  loader (for example *Java 1.21.10 · Fabric*).
- **Status**, with the message's colour: **Online · 3 of 20 players**, **Asleep (starts when you
  join)**, **Starting…**, **Stopped**. Player names only when the join page shows them.
- **Address**: the same one the join page shows (1.29 server name, host name and port, or Port
  forwarding's address), with Bedrock's port. Left out where the channel's readers may not see it
  (below).
- **Buttons**: **Join page ↗** (a link to the page; left out when the panel has no public join
  page address), **Start** when the server is stopped or asleep and the page lets this channel's
  readers start it, and **Stop** only in a channel where every reader may stop it (a moderators'
  channel), and **Register** when the server uses Whitelist by Discord (see "Registering for a
  server from its message"). A press is checked against the presser's own roles, so a shared
  button never lets someone do more than their join page would.
- A footer: "Kept up to date by RedstonePanel".

The panel's messages are the only ones in a channel it made; members can read but not post there.

## Respecting who may see a page

A server set up under **Discord access** (below) is open to the roles listed there, and its page
follows them when it's set to **Same as Discord access**. A join page with its own 1.28 rules is
placed by those rules, as follows.

Discord can't hide one message from some readers of a channel, so the panel shows each page in a
channel that only its audience can open (Quentin chose a channel per role group over one #servers
channel only, 29 Nov 2026). From each page's 1.28 access settings:

| Page access | Who in Discord may see it | Where it's listed |
| --- | --- | --- |
| Open to anyone with the link, or anyone who signs in | Everyone in the Discord server | **#servers** |
| By permission, with **Visitors who aren't signed in**, **Anyone who signs in** or **Anyone in our Discord** able to see it | Everyone in the Discord server | **#servers** |
| By permission, with Discord role rows that may see it | Only those roles | A channel for that set of roles, for example **#servers-moderator** |
| By permission, panel accounts only (no Discord rows) | Nobody the bot can check | Not listed (the settings card says why) |

- Pages with the same set of roles share one channel. A channel that holds one server is named
  after it (**#minecraft-java**); one that several servers share is named after its roles
  (**#servers-moderator**). The panel makes them inside a **Minecraft servers** category, with
  `@everyone` unable to view the role channels, and the listed roles able to view but not post.
  Instead of a new channel, the admin can pick an existing one for a role group (a community that
  already has #minecraft-java keeps it); the panel then posts there and leaves its permissions
  alone, warning when the channel's readers don't match the page's roles. An admin may rename or
  move the channels in Discord; the panel keeps them by ID and never renames them back.
- In a role channel the address is shown only when every role in its set may **see how to join**;
  a role that may only **Start** gets the status and the Start button, not the address.
- The Discord server's owner and administrators see every channel; that's Discord's rule, and they
  may already do everything on a join page from Discord (1.28).
- An **unlisted** page (secret link) is left out unless its **Show in Discord's server list** tick is
  on; then its link goes only to the channel of its own audience.
- **`/servers`** answers privately with every server the asking person may see and start, worked
  out from their own roles, including ones in channels they don't read. It's the same list as the
  channels, so it costs little and covers anyone who left a channel muted.

## Settings

Panel Settings → **Discord** tab → **Server list channel** card (admin only):

- **Keep a server list in Discord** (off by default).
- **Where:** **Let the panel make the channels** (default; needs the bot's **Manage Channels**
  permission, which the card's permissions link adds) or **Post in a channel I choose** (one existing
  channel, only the servers everyone in the Discord may see, and the panel doesn't change its
  permissions; it warns when `@everyone` can post there).
- **Show:** **Address**, **Players online** and **Start button** ticks, all on.
- Each join page gets **Show in Discord's server list** (on for listed pages, off for unlisted).
- The card lists the channels it made and each server's channel (or why it isn't listed), and
  **Tidy up now** posts the whole list again in order.
- Which Discord server: the one chosen under **Sign in with Discord** (its roles are the ones join
  page rows use); with only `/start` set up, the card asks for one of the bot's Discord servers.

## How it stays up to date

- **Slots, not reposts.** Each channel holds a row of the panel's messages, one per server, in order.
  When a server is added, removed or renamed, the panel edits the slots so they read in order, adds
  one at the end or deletes the last. Edits make no notification and no unread badge; new messages
  are sent with Discord's silent flag.
- **When something changes:** saving a join page, turning one off, removing, renaming or moving a
  server, changing Discord settings, and every start or stop (from the panel, a join page, `/start`
  or the list) asks for a sync a few seconds later.
- **Status:** every 60 seconds the panel reads each listed server's summary (the join page's own,
  cached 30 seconds) and edits only the messages whose content changed, so a quiet list makes no
  calls. Discord allows about 5 edits per 5 seconds in a channel; `api()` already waits on a 429.
- **Repairs:** a message someone deleted is posted again (and the slots after it, to keep the
  order); a channel the panel made that was deleted is made again; a chosen channel that's gone or
  can't be posted in turns the list off with a **Needs attention** item. After the bot reconnects
  it does a full sync.
- **Turning it off** removes the panel's messages, and with **Also remove the channels it made**
  (on by default) its channels and category. It never deletes anything it didn't post or make.
- State in `discord-serverlist.json` (0600, through `core.platform` paths): the settings, the
  channels it made (ID per role set), and each channel's slots (message ID and a hash of what it
  shows).

## Start and Stop from the list

A press runs the same checks as a signed-in Discord visitor on the join page: the Discord server
must be the panel's, the person's roles (from the interaction) go through `joinpage.abilities()`,
and Discord server administrators may do everything. It shares `/start`'s limits (one start per
server every 2 minutes, 5 per person an hour) and the join page's Stop limit, starts through
`joinpage.start_server` (wakes a sleeping server, starts a node's through its action route), answers
privately ("Starting Survival. This list says when it's ready."), and the message itself shows
**Starting…** and then **Online**. Logged as `[DISCORD] discord:NAME (id) started X from the server
list (guild)`.

## Discord access: which roles open each server

Quentin, 29 Nov 2026: admins organise players by Discord role, with or without join pages. A server
may have a role of its own, belong to a group of servers that one role opens, or open to everyone
with the community's Member role, and an admin can mix these. For example a family or club Discord
with an **Ages 10-16** group (two survival servers and a creative server) and an **Adults** group
(an anarchy server), where the roles a person holds decide which servers' channels they see, where
they can register, and which whitelists they're on.

A new section **Discord access** on Panel Settings → **Discord** holds it. It works with no join
pages at all; join pages can follow it.

- **Member role** (optional): pick a role from the list or **Make it**, with **Member opens every
  server** on or off.
- **Groups** (optional, any number): a name (**Ages 10-16**), a role (pick or **Make it**, named
  after the group) and the servers it opens. A server may be in several groups.
- **Servers**: every server on the panel (cluster nodes' too, on a master), each with:
  - **Its own role** (optional; pick or **Make it**, named after the server: **minecraft-java**),
  - its groups and whether Member opens it, shown as ticks,
  - **In Discord**: **Listed** (a channel and message, Register, Start) or **Not in Discord**.
- What a server is open to: its own role, plus the roles of its groups, plus Member when Member
  opens it (or when the server's Member tick is on). So:
  - all Member (Quentin's A): one role for everything,
  - all own roles (B): someone with minecraft-bedrock sees only #minecraft-bedrock,
  - groups: someone with **Ages 10-16** sees the three servers of that group and none of the
    Adults one,
  - or a mix: a server in a group that also has its own role for a guest.
- The panel never knows anyone's age; the roles are given by the admin's moderators or by invites,
  as today.

What follows from it:

- **Channels:** each listed server gets its own channel (**#minecraft-java**), visible only to the
  roles that open it, where its message, Register and Start live. Channels go in a category per
  group (**Ages 10-16**, **Adults**) when a server is in exactly one group, otherwise in a
  **Minecraft servers** category. An existing channel can be picked for a server instead, as
  above.
- **Whitelist:** a listed server's Whitelist by Discord rule is **These roles** with the same roles
  (or Moderator approval with those roles skipping it, if the admin ticks **Moderator approval**).
- **Invites:** for each own role and group role, a trusted invite that gives it (never expiring,
  **Copy** button), and one for Member. Approve in the moderators' channel offers the same roles.
- **Join pages** are optional. A server without one still gets its channel and message (the
  address from 1.29's server names or Port forwarding, no **Join page** link). A server with one
  can set the page's **Who can see this page** to **Same as Discord access**, so the page's rows
  follow the roles here, and its Discord invite is the server's invite (its own role's, else its
  first group's, else Member's). A page with hand-made 1.28 rows is shown as **Custom**: its
  message goes to the channel for its own rows (see "Respecting who may see a page") and it's left
  alone until the admin chooses **Same as Discord access**.
- A server with no role from this section and no join page isn't listed.

The section shows what saving will change (roles made, channels made or re-permissioned, rules,
invites, pages) before it's saved. It needs the bot's **Manage Roles** and **Manage Channels**
(in the permissions link), and the bot's role must sit above the roles it gives; the section
warns when it doesn't (the 1.28 test found this the hard way). Roles the panel made are never
deleted by it; turning the section off leaves roles and whitelists as they are and stops keeping
them in step.

State: `discord-access.json` (0600): the Member role and switch, groups (name, role, server keys),
and each server's own role and listed choice, keyed like the rest so removing, renaming or moving
a server updates it.

## Registering for a server from its message

Quentin, 29 Nov 2026: a new person joins the Discord through a friend's invite or is approved by a
moderator, and either way gets the **Member** role (1.28's trusted invites and **Approve** already
give it). With Member, they register their Minecraft name on the server they want to play, right on
that server's message, and are whitelisted there. Java and Bedrock servers take different names,
and a person may use a different name on each server.

- **Register** button on each server's message, shown when the server's Whitelist by Discord
  choice isn't **Off**. It opens a form with one field: **Java Edition name** on a Java server,
  **Bedrock (Xbox) gamertag** on a Bedrock server. The Java name is checked with Mojang as today.
- **One name per Discord account per server.** Registering again on the same server replaces the
  name: the panel removes the old name it added and adds the new one. Another server keeps its own.
- **Who gets in** stays 1.28's per-server choice. With **These roles: Member**, a Member is
  whitelisted at once; someone without the role is told to get it (the invite or **Ask to join**,
  which posts the request in the moderators' channel). **Moderator approval** servers queue the
  request; **Anyone in our Discord** adds them straight away.
- The answer is private: "You're on Survival's whitelist as Steve", "Waiting for a moderator", or why
  not, with **Change name** and **Leave this server** (which removes their name from it).
- **The panel-wide name stays.** `/minecraft` and the 1.28 **Link your Minecraft name** button
  still set one Java and one Bedrock name used on every server that has no name of its own, so
  people who linked in 1.28 keep playing and "link once, play everywhere" still works. A server's
  own name wins over it. `/minecraft` gains an optional `server` option for the same per-server
  name.
- **A Minecraft name belongs to one Discord account.** A name another Discord account already uses
  (on any server, or as its panel-wide name) is refused with "Ask a moderator".
- **Role channels and server roles work together** (see the table above): each server lands in
  its own channel, and its Register button is seen only by people with Member or that server's
  role.
- **Java servers with Geyser and Floodgate** take a Bedrock gamertag too (the form offers both, one
  name is kept); the panel adds it through Floodgate's prefix the way the server expects. To be
  checked against a real Floodgate server during the build.
- Logged as today: `[DISCORD] discord:NAME (id) registered Steve on Survival (was Alex)`.
- **Panel side:** the Discord accounts list (Whitelist & Access) shows each person's panel-wide names
  and their per-server names, and an admin can change or remove either.
- **Data:** `links[<discord id>]["servers"][<server key>] = {"name", "uuid"}` in
  `discord-whitelist.json`; removing, renaming or moving a server updates these keys like the rest
  of 1.28's per-server state. `wanted()` takes the server's own name first, else the panel-wide one.

## Clusters and Windows

- The master hosts every node's join page, so the master's bot lists every server in the cluster;
  node servers' status comes through the existing join-info route. No new cluster route, and
  `CLUSTER_API` stays as it is.
- A node with its own bot and its own join pages can keep its own list; the card says not to point
  two panels at the same channel.
- Nothing is platform-specific: the same code on Linux and Windows.

## Not included

- Pinned messages, or channel names that show a player count (Discord allows two renames per
  10 minutes per channel, too few for a live count).
- Two-way game chat (still proposed separately as the Discord chat bridge).
- Lists for panel accounts without Discord: they use the join pages index.

## Tests

- `tests/test_discordlist.py`, against a stand-in Discord API: every access setting and row kind
  maps to the right channel; the address is hidden in mixed channels; unlisted pages; adding,
  removing and renaming servers keeps the order with edits only; an unchanged status makes no call;
  a deleted message or channel is repaired; a chosen channel that's gone turns the list off; turning
  off removes only the panel's own messages and channels; Start and Stop presses are checked per
  person and share the `/start` limits; `/servers` answers per person.
- More in `tests/test_discordwl.py`: Register on a Java and a Bedrock server with different names;
  registering again replaces only that server's name; the panel-wide name applies where a server
  has none; a name used by another Discord account is refused; Member gets in at once, someone
  without it is told how to ask, and a moderated server queues; Leave this server; a removed or
  renamed server's names follow it.
- Channels: a group with one server is named after the server; an existing channel picked for a
  group is used and its permissions left alone.
- `tests/test_discordaccess.py`: Member for all, own roles only, groups (Ages 10-16 and Adults),
  and mixes give the right roles per server, channels, categories, whitelist rules and invites;
  a server with no join page is listed with the right address; **Same as Discord access** pages
  follow, Custom pages are left alone; removed, renamed and moved servers; the too-low bot role
  warning; turning off leaves roles and whitelists.
- A real Discord test on the Superman test panel with the **RedstonePanel Minecraft** server
  (Administrator, Moderator and Member roles), a join page open to everyone and one by role, and
  a second Discord account that joins with a friend's invite, gets Member, and registers on one
  Java and one Bedrock server with different names; and a third that joins with the
  minecraft-java invite, sees only #minecraft-java, and registers there only.

*Size: about two weeks with registering, plus about a week for Discord access (groups, roles, channels and invites without join pages). No new dependencies.*

## Built (29 Nov 2026, released in 1.32.0 on 30 Nov 2026)

`core/discordaccess.py` (Discord access: Member, groups, server roles, making roles and trusted
invites, the bot's role check), `core/discordlist.py` (plan, channels, slots, the sweep, buttons,
the Register form, `/servers`), per-server names in `core/discordwl.py` (`register`, `leave`,
`name_for`), join pages' **Same as Discord access** and **Show in Discord's server list**, routes
under `/api/settings/discord-access` and `/api/settings/discord-list` (admins only, like all of
`/api/settings`), and two cards on the Discord tab. Differences from the plan:

- Discord access doesn't copy anything into Whitelist by Discord or the join pages: they ask
  `discordaccess` each time, so turning it off leaves their own settings as they were. A join page
  follows it only when set to **Same as Discord access**, so there's no "Custom" state to manage.
- **Java servers with Geyser and Floodgate** take Java names only for now. A Bedrock player there
  needs Floodgate's prefixed name and an XUID from GeyserMC's API, which wasn't tested against a
  real Floodgate server; left for a later release.
- Discord access's servers always get a channel of their own; a set of roles shared by several
  join pages (not Discord access) still shares one channel.
- Stop on access servers is for Discord administrators only (it has no per-role Stop).

**Tested:** `tests/test_discordlist.py` (37: Member, groups, server roles and mixes; refusals;
moved and removed servers; the whitelist follows; making roles and trusted invites; invite order;
placement of open, role, Start-only, panel-only and unlisted pages; one chosen channel; Same as
Discord access; channel permissions and categories; order kept with edits only and no calls when
nothing changed; status, address and buttons; the address hidden for Start-only roles; a deleted
message and a deleted channel put back; a refused channel warns; turning off removes only the
panel's own; permissions follow role changes; Start per person with `/start`'s limits; Stop;
Register on Java and Bedrock with different names, replacing, Leave, the panel-wide fallback, one
Discord account per name, a server role reaching only its server; `/servers` per person; the bot's
routing). The whole suite passes (1,527). The settings cards and the join page editor were checked
in Chromium with canned data at 1280 and 390 wide (no sideways scroll). Not yet tested against real
Discord: that needs the test panel on Quentin's PC.
