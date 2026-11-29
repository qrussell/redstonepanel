# A server list in Discord, kept up to date by the panel

Status: **planned, not built** · Suggested slot: **1.32** (after 1.30's world Map and 1.31's world
library) · Written 29 Nov 2026 · Registering per server added 29 Nov 2026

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

## Roles: Member, and a role for each server

Quentin, 29 Nov 2026: two kinds of role, both given by invites.

- **Member** is the community role. It opens several servers (each server's page lists it), and a
  Member can register a name on each of them. A Discord-wide invite (or a moderator's **Approve**)
  gives Member.
- **A server role** such as **minecraft-java** or **minecraft-bedrock** opens one server. An invite
  made for that server gives only its role, so a friend invited to play on the Java server sees
  that server's channel and registers there, and nothing else.
- Someone can hold several server roles (both minecraft-java and minecraft-bedrock) and register
  on each, with a different name on each if they like; Member covers the same servers in one role.

How this maps onto the panel, with nothing new in the rules:

| Panel setting (1.28) | For the Java server | For the Bedrock server |
| --- | --- | --- |
| Join page rows (see, Start) | **Member** and **minecraft-java** | **Member** and **minecraft-bedrock** |
| Whitelist by Discord | **These roles**: Member, minecraft-java | **These roles**: Member, minecraft-bedrock |
| Channel (from the page's roles) | **#minecraft-java** | **#minecraft-bedrock** |
| Trusted invite gives | minecraft-java | minecraft-bedrock |

A Member then sees both channels and can register on both servers; someone with only
minecraft-java sees #minecraft-java and registers on that server only. The Discord-wide invite
gives Member. 1.28 already has trusted invites that give one role and skip approval, and
**Approve** that can give Member.

### Server access by roles (a section on the Discord tab)

Quentin, 29 Nov 2026: two ways to give access, which an admin can use one or the other or mix.
A section **Server access by roles** on Panel Settings → **Discord** sets this up, instead of
editing each join page's rows and each Whitelist by Discord rule by hand:

- **A. Member role:** one community role opens every server. With it, a person sees every
  server's channel (#minecraft-bedrock and #minecraft-java) and can register on each server
  there.
- **B. Server roles:** a role for each server (**minecraft-bedrock**, **minecraft-java**) opens
  only that server. Someone with only minecraft-bedrock sees #minecraft-bedrock and can register
  and play there, but can't see #minecraft-java or register on that server.

The section has:

- **Member role** (pick one, or **Make it**) with **Member opens every server** on or off.
- **Server roles** on or off.
- A row per server (each server with a join page): **Member** and **Its own role** ticks
  (defaulting to the two switches above), its role (pick or **Make it**, named after the server),
  its channel, and its invite. So all A, all B, or mixed: for example, Member opens the Java and
  Bedrock servers while the hardcore server only opens to its own role.

What saving does, shown before it's saved:

- Each server's join page gets "by permission" rows for the ticked roles (see and Start), and its
  Whitelist by Discord rule becomes **These roles** with the same roles (a moderated server stays
  moderated, with these roles skipping approval only if the admin ticks that).
- The server's channel is visible to exactly those roles (it follows from the page, see "Respecting
  who may see a page"), so each server gets its own channel.
- Invites: a trusted invite that gives the server's role (never expiring, **Copy** button) and,
  with Member on, a Discord-wide invite that gives Member. The server's invite goes on its join
  page as its **Discord invite** (the 1.28 field each page already has), so a player who opens the
  Java server's join page and presses **Join our Discord** arrives with minecraft-java, sees
  #minecraft-java and can register there. With only Member ticked for a server, its page gets the
  Member invite. A page keeps an invite the admin typed unless they choose to replace it.
- A server whose page already has hand-made 1.28 rows is shown as **Custom** and left alone until
  the admin chooses **Use these roles** for it.

It needs the bot's **Manage Roles** (already in the 1.28 permissions link), and the bot's role must
sit above the roles it gives; the section warns when it doesn't (the 1.28 test found this the hard
way). Approval still works as in 1.28: an untrusted invite or **Ask to join** goes to the
moderators, and **Approve** can give Member or the server's role.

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
  group is used and its permissions left alone; **Server access by roles** in A, B and mixed
  setups writes the right rows, rules, channel permissions and invites (a Member sees and registers
  on both servers; a minecraft-bedrock-only person sees only #minecraft-bedrock), leaves Custom
  pages alone, and warns when the bot's role is too low.
- A real Discord test on the Superman test panel with the **RedstonePanel Minecraft** server
  (Administrator, Moderator and Member roles), a join page open to everyone and one by role, and
  a second Discord account that joins with a friend's invite, gets Member, and registers on one
  Java and one Bedrock server with different names; and a third that joins with the
  minecraft-java invite, sees only #minecraft-java, and registers there only.

*Size: about two weeks with registering, plus about three days for Server access by roles. No new dependencies.*
