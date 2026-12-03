# Minecraft chat in Discord, and server commands from Discord

Status: **1.34 built** (feature/discord-chat), **1.35 built** (feature/discord-commands) · Slots: **1.34** chat bridge, **1.35** commands from Discord ·
Written 30 Nov 2026

Asked for by Quentin on 30 Nov 2026: "What about optional chat messages coming from the server in
Discord? And enabling optional server commands from Discord, like setting a gamerule or gamemode,
or setting a player to op or other player role." Free core. It replaces the roadmap's "Discord
two-way chat bridge" line and builds on the bot inside the panel (1.27 `/start`), Sign in with
Discord and Whitelist by Discord (1.28) and the server list with Discord access (1.32).

## The admin problem

A community lives in Discord, the game lives in Minecraft, and today the panel's Live Chat is the
only place that sees both. Admins install a chat-bridge plugin per server (DiscordSRV, a Fabric
mod, nothing for Bedrock), each with its own bot token and config file. Moderators who aren't at a
computer also want to fix small things (someone stuck in the wrong game mode, `keepInventory` for
an event, a kick) without a panel account. Both can be done by the bot the panel already runs,
with the roles it already knows.

## Part 1: chat bridge (1.34)

### What players see

- **Minecraft → Discord**: in the server's chat channel, `**Steve**: anyone want to trade?`,
  plus `Steve joined` / `Steve left` and `Server started` / `Server stopped` lines (each event
  type a tick). Several lines arriving together go in one message.
- **Discord → Minecraft** (optional): a message in that channel appears in game as
  `[Discord] Alex: on my way` in a different colour.

### Settings (per server, off by default)

Panel Settings → **Discord** tab → a **Chat bridge** card, with an **Every server** row and a row
per server, like Whitelist by Discord:

- **Chat in Discord**: Off (default) / **Minecraft to Discord** / **Both ways**.
- **Channel**: **Make one** (default) or **Use a channel I choose**.
- **Show**: chat, joins and leaves, starts and stops (all on); deaths and advancements later.
- **Who may talk from Discord** (Both ways only): anyone who can post in the channel (default), or
  only people with a linked Minecraft name (from Whitelist by Discord's `/minecraft`).

### Which channel

One channel per server (Quentin, 2026-12-02): when the 1.32 server list made a channel for this
server alone (Discord access, or a role page with just this server), chat goes there, below the
status message, and the list's permissions let readers post when chat goes Both ways
(`discordlist.own_channel`, `discordchat.mode_in`). A chat channel made before that is deleted.
Without such a channel the bridge makes one, named after the server (**#minecraft-java**) in the
same **Minecraft servers** category, visible to the same roles that see the server in Discord
access (its own role, its groups, Member). With Both ways those roles may post; otherwise they
read only. The per-server option **Chat in a separate channel** (off by default) gives chat its
own **#minecraft-java-chat** and leaves the list's channel read only. 1.35 `/mc` commands use the
server's channel too. An admin can pick an
existing channel instead (the panel then leaves its permissions alone and warns when `@everyone`
can read a server that isn't open to everyone). Two servers may share one chosen channel; lines
then start with the server's name.

### How chat is read and sent (Linux and Windows)

Nothing new is installed on the game server; it reuses what Live Chat already does.

| | Java (any loader) | Bedrock |
| --- | --- | --- |
| Read chat | `logs/latest.log`, the lines Live Chat already parses (`<Name> text`, joins, leaves) | `server.log` with the **Chat Relay** pack (vanilla BDS never prints chat; the card offers **Add the chat relay pack**, needs a restart) |
| Send to game | RCON `tellraw @a [...]` built with `json.dumps`, so nothing in the text can become a command | console `tellraw @a {"rawtext":[...]}` through `core.platform` console (screen on Linux, the runner's named pipe on Windows) |
| Joins and leaves | `core.playerlog` (already watches every server) | same |

- One reader thread for the whole panel, next to `playerlog`'s loop, tails each bridged server's
  log from the end (never replays history after a restart) and survives log rotation.
- **Cluster**: the master runs the bot. For a node's server it reads new lines through the node's
  chat endpoint with a cursor (every 2 seconds, only while bridged and running) and sends through
  the node's action route, like `/start` does.
- **Discord → Minecraft** needs the bot to read messages: the **Message Content** intent (a tick in
  the Developer Portal, like Server Members for 1.28; the card checks and explains). Without it the
  bridge stays one way and says why. Discord's own `/say`-style slash command isn't needed.

### Safety and limits

- Discord posts never ping: `allowed_mentions: {"parse": []}` on every message, Markdown in player
  names and text escaped (`_`, `*`, `` ` ``, `~`, `|`, `>`), invite links left as text.
- Game side: newlines, control characters and `§` colour codes removed; at most 256 characters;
  the Discord name is the member's display name, cut to 32 characters.
- Discord allows about 5 messages per 5 seconds in a channel. The bridge sends at most one
  message every 1.5 seconds per channel, joining waiting lines (up to 2,000 characters); if more
  than 40 lines wait, it sends "…and 37 more lines (see Live Chat)" instead of falling behind.
  `api()` already waits on a 429.
- From Discord: 1 message per person every 2 seconds, 20 per channel per 10 seconds; extra messages
  get a ❌ reaction, nothing in game.
- Messages from bots and webhooks (including the panel's own) are never relayed back, so two
  bridges can't loop.
- A sleeping or stopped server: Discord messages get a 💤 reaction instead of being queued.
- Logged once per change of setting, never per message (chat isn't kept in the panel log).

## Part 2: commands from Discord (1.35)

### What moderators see

One slash command, **`/mc`**, with fixed subcommands. There is no free-text console: the panel only
ever sends commands it built itself from checked values.

| Group | Subcommands | Options (all picked from lists or checked) |
| --- | --- | --- |
| **World** | `gamerule`, `difficulty`, `time`, `weather` | rule name from the server's own list (1.21.4 `help gamerule` cache, snake_case on Java 1.21.11+), value true/false or a whole number |
| **Players** | `gamemode`, `kick`, `whitelist add/remove` | player from online and known players (`playerlog`), names checked (Java `[A-Za-z0-9_]{1,16}`, Bedrock gamertags quoted) |
| **Ops** | `op`, `deop` | as above |

The `server` option autocompletes only servers the person may run that group on. The answer is
private (ephemeral) and shows the server's reply ("Set the game mode of Steve to Creative").
"Other player roles": op and deop give and take operator on both editions (member is Bedrock's
default). Bedrock's **visitor** is left out: BDS sets it only in `permissions.json`, which it reads
at start, so it can't be changed live (the panel's Players tab can set it). Plugin groups
(LuckPerms) are left for later, when asked for.

### Who may run what

Per server (with an **Every server** row), off until the admin turns on **Commands from Discord**:

| Who | World | Players | Ops |
| --- | --- | --- | --- |
| A Discord member whose **linked panel account** has `console` on the server | ✓ | | |
| … has `players` | | ✓ | |
| … is a **panel admin** | ✓ | ✓ | ✓ if the server's **Allow op from Discord** is on |
| A **Discord role** row the admin added (pick roles, tick groups) | as ticked | as ticked | only if Allow op is on *and* the row's Ops tick is on |
| Discord server administrators with no row and no linked account | nothing | nothing | nothing |

- No Discord role grants panel admin, and no role gets anything until a row says so.
- **Ops is effectively admin in game** (an op can run any command, give items, change the world,
  op others). So: **Allow op from Discord** is per server and off; the Ops tick is never part of
  a preset; `op` and `role operator` ask the person to press **Confirm** within 60 seconds; a
  person may not op the Minecraft name linked to their own Discord account unless their linked
  panel account is a panel admin; and `op` is refused on a server whose `online-mode` is false
  (anyone could join as that name). 1.33's **ops** alert then shows the new op in the panel.
- Game modes **Creative** and **Spectator** count as the Players group but have their own tick
  (off) on role rows, since creative mode on a survival server is easy to misuse.

### Which commands each server allows

Each server's row in the **Commands from Discord** card has a **Commands** list: one tick per
subcommand (`gamerule`, `difficulty`, `time`, `weather`, `gamemode`, `kick`, `whitelist`, `op`,
`deop`). The **Every server** row holds the defaults, and a server's own row
overrides them (**Same as every server** or its own ticks), like Whitelist by Discord.

- Defaults: World and Players commands ticked, `op` and `deop` unticked.
- `gamerule` can go further: **All game rules** or **Only these** (picked from the server's own list),
  so an event server may allow `keepInventory` and nothing else.
- `gamemode` has ticks per mode (Survival and Adventure on, Creative and Spectator off).
- A command a server doesn't allow is left out of `/mc`'s autocomplete for that server, and
  refused with "Not allowed on survival" if typed anyway.
- What a person may run is both checks together: the server allows the command, **and** their
  linked account or role row allows its group. So a creative server can allow `gamemode creative`
  while a survival server refuses it for the same moderator role.

### Audit

- Every command, allowed or refused, goes to the panel log:
  `[DISCORD] discord:NAME (id) ran "gamemode creative Steve" on survival (RedstonePanel Minecraft)`.
- Optionally the same line goes to an **audit channel** the admin picks (for example #mod-log).
  (Built: Java servers also print `[Rcon: ...]` lines to their operators; nothing extra is written
  to the console.)
- 1.33's security checks see a new op from the server's `ops.json` like any other.

### Limits

10 commands per person a minute, 30 per server a minute, `op`/`role operator` 3 per person an hour;
a server that isn't running answers "survival is stopped" (no queueing).

## Code (both parts)

- `core/discordchat.py`: settings in `discord-chat.json` (0600, `core.platform` paths), the log
  tailer, batching and limits; `core/discordcmd.py`: the command table, value checks, permission
  check through `grants` and the 1.28 linked accounts, building command text.
- `core/discordbot.py`: `GUILD_MESSAGES` (+ Message Content) intent only when a bridge is Both ways,
  `MESSAGE_CREATE` handling, `/mc` registration and autocomplete, Confirm buttons.
- Sending goes through `manager.send_chat_message`'s RCON / `core.platform` console path, so
  Linux, Windows and mixed clusters behave the same.
- Tests: unit tests for escaping, batching, limits, loop prevention and every permission row
  (including "Discord admin gets nothing", "can't op yourself", "online-mode false refuses op");
  a stand-in RCON and console like `test-chat-commands.sh`. Real Discord test on the Superman test
  panel (the cloud can't reach discord.com).

## Release order

1.32 Discord server list (releasing), 1.33 security alerts (being built), then:

- **1.34 chat bridge**: builds straight on 1.32's channels and access roles, while they're fresh.
- **1.35 commands from Discord**: after 1.33 so op changes show up as alerts, and its checked
  command builder is the base the proposed scheduled commands can reuse.
- Then the ChatGPT review's scheduled commands, whitelist across servers and doctor move to
  1.36–1.38.

*Size: about one week for the bridge, one to two weeks for commands. No new dependencies.*
