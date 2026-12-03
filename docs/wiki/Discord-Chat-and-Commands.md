# Discord: server list, chat and commands

> **For:** admins who want each server to live in Discord: its status and a Start button, its chat,
> and a few safe commands for moderators.
> **You end up with:** one Discord channel per server with a status message, optional two-way chat,
> and `/mc` for chosen people.
> **Time:** about 20 minutes · **You need:** [the bot](Discord-Bot-and-Start.md) connected, and
> **Discord access** set (see [Whitelist and who plays where](Discord-Whitelist-and-Access.md)).

Each part is independent: use the list, the chat or the commands, or all three. In a cluster, do all
of it on the master; channel names start with the machine's name (`#vader-minecraft-bedrock`) and chat
settings exist only on the master's card.

## The server list

**What you get:** the bot posts one message per server: its name, edition and version, whether it's
online and how many are playing, the address, a **Join page** link and **Start** and **Register**
buttons. When something changes it edits the message, so nobody is notified. Each server goes in a
channel only the people who may see it can open. Members can read these channels but not post.

1. The bot needs **Manage Channels**, **Manage Roles** and **Create Invite**: use **add the bot again**
   in the card if one is missing. Drag the bot's role above the roles it gives.
2. **🛡️ Settings → Alerts & Discord → Discord → Keep a server list in Discord**, tick it and save.
3. Servers set up under Discord access get a channel of their own (**#minecraft-java**), in a
   category named after their group when they're in exactly one. Servers from join pages with **Show
   in Discord's server list** ticked go in **#servers**, or a channel only their roles can open.
4. You can rename or move channels, or choose **Use an existing channel instead**. With **Post in a
   channel I choose** there is one channel and only servers everyone may see. **Tidy up now** reposts
   the whole list in order.

**Start and Stop** check the person who pressed: their roles must open the server. **Stop** appears
only in a channel where every reader may stop it. Starts share `/start`'s limits. **Register** (with
Whitelist by Discord on) lets a player type their Java name or Bedrock gamertag for that server only.
`/servers` answers privately with the servers that person may see.

Turning the list off removes its messages and, if you tick it, the channels it made. It never deletes
anything it didn't post or make.

<picture><source media="(prefers-color-scheme: light)" srcset="../guide/images/light/discord-list.png"><img src="../guide/images/discord-list.png" alt="Server list in Discord: the panel makes the channels, shows the address, players and a Start button, with a channel per server and the roles that open it"></picture>

## Minecraft chat in Discord

**What you get:** a server's chat in its channel, and optionally Discord's chat in the game, without a
plugin or mod.

1. In the Developer Portal → your application → **Bot**, turn on **Message Content Intent** if you
   want **Both ways**. Without it, chat still goes from Minecraft to Discord, and the card says so.
2. The bot needs **Manage Channels** and **Add Reactions**.
3. **Settings → Alerts & Discord → Discord → Minecraft chat in Discord**: choose a setting for **Every
   server**, or **Its own** per server:

   | Setting | What it does |
   | --- | --- |
   | **Off** (default) | Nothing. |
   | **Minecraft to Discord** | Chat goes to the server's channel, including what you send from Live Chat. People read it but can't write. |
   | **Both ways** | People who can read the channel can also write there; it shows in game as `[Discord] Name: text`. |

4. **Channel:** the server's own channel by default. **Chat in a separate channel** (off by default)
   makes `#minecraft-java-chat` and leaves the server's channel read only.
5. Optional **Joins and leaves** and **Starts and stops**.
6. Optional **Only people who linked a Minecraft name may talk**: others get a 🔗 reaction and, at
   most once every 10 minutes, a short reply saying why.

**Java** chat is read from the server's log, and Discord messages are sent with RCON. If RCON isn't
set up, send one message from **Live Chat** first: the panel sets it up there (that restarts the
server once); the bridge never restarts a server.

**Bedrock** doesn't write chat to its log. Live Chat → **Set up chat**, then restart the server. The
panel also turns on `content-log-console-output-enabled`.

**What's safe:** mentions never ping anyone, links don't unfurl, and nothing typed in Discord can
become a command. Lines go out together at most every 1.5 seconds, and from Discord each person may
send one message every 2 seconds. The panel never stores or logs chat itself.

<picture><source media="(prefers-color-scheme: light)" srcset="../guide/images/light/discord-chat.png"><img src="../guide/images/discord-chat.png" alt="Minecraft chat in Discord: Every server one way, a Java server both ways in its own channel, a Bedrock server with a separate chat channel"></picture>

## Commands from Discord (/mc)

**What you get:** chosen people can change a server from Discord without opening the panel: a game
rule, the difficulty, the time or weather, a player's game mode, kick, whitelist, and op if you allow
it. There is no free-text console; each value is picked from a list or checked, and the panel builds
the command.

1. **Settings → Alerts & Discord → Discord → Commands from Discord**: turn it on. It's off until you do.
2. For **Every server** (the defaults) and any server's **Its own**, tick the commands. World
   (`gamerule`, `difficulty`, `time`, `weather`) and Players (`gamemode`, `kick`, `whitelist`) are
   ticked; `op` and `deop` aren't.
3. **Game rules allowed**: empty for all, or a list such as `keepInventory, mobGriefing` for an event
   server. **Game modes**: tick Creative and Spectator on a creative server.
4. **Who may run them:** both must agree, the server allows the command and the person may run it.
   A panel admin may; a Discord-linked panel account with **Console & chat** (World) or **Players**
   (Players) on the server may; or add a **Discord role** row. Discord server admins with none of
   these get nothing.
5. Optional **audit channel**: every command, run or refused, is also written there and to the log.

**Which server.** In a server's own channel, leave **server** empty: `/mc` runs on that channel's
server and refuses another. In a general or admin channel you pick the server.

**Op is everything in game.** Besides **Allow op from Discord** and an Ops grant: the person presses
**Confirm** within a minute; nobody can op the Minecraft name linked to their own Discord (unless
they're a panel admin); a server with `online-mode=false` refuses it; at most 3 op changes an hour
per person.

Answers are private. Each person can run 10 commands a minute, each server takes 30. Java servers
need RCON, which Live Chat sets up the first time you send a message.

<picture><source media="(prefers-color-scheme: light)" srcset="../guide/images/light/discord-commands.png"><img src="../guide/images/discord-commands.png" alt="Commands from Discord in Panel Settings: Every server with the world and player commands ticked and op off, creative-lab with its own list, a Moderators role row and an audit channel"></picture>

## Test it

1. **List:** the channel for a server exists and its message shows the right status; press **Start**
   on a stopped server.
2. **Chat:** type in Minecraft; it shows in the channel. With **Both ways**, type in the channel; it
   shows in game.
3. **Commands:** run `/mc` in the server's channel with a moderator account and check the audit
   channel.

## If something doesn't work

| What you see | Do this |
| --- | --- |
| The server list makes no channels | The bot needs **Manage Channels**; use **add the bot again**. |
| Both-ways chat does nothing | Turn on **Message Content Intent** and save the card again. |
| 🔗 on a message | The person hasn't linked a Minecraft name: `/minecraft`, or **Register**. |
| A 💤 reaction | The server is stopped or asleep. |
| Bedrock chat is empty | **Live Chat → Set up chat**, then restart the server. |
| `/mc` refuses a command | The server doesn't allow it, or the person's role doesn't. Check both. |
| A node's chat card says "master's card" | Chat settings live only on the master. |

## Next

[Discord guides](Discord-Guides.md) · [Discord for your Minecraft community](Discord.md) (channel
layout, voice) · [User Manual: the server list](../guide/README.md#discord-access-and-the-server-list-132),
[chat](../guide/README.md#minecraft-chat-in-discord-134),
[commands](../guide/README.md#commands-from-discord-135)
