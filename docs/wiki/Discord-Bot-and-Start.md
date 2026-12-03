# Discord: the bot and /start

> **For:** admins who want people to start or wake a server from Discord. It's also the first step
> for every other bot feature.
> **You end up with:** a bot online in your Discord server that answers `/start` for the people and
> servers you choose.
> **Time:** about 10 minutes · **You need:** an owner or manager role in your Discord server, and a
> Discord account for the Developer Portal.

The panel itself is the bot. It connects out to Discord, so there is no port to forward and no
website to publish. It only starts servers, and only the ones you choose: `/start` cannot stop or
change anything.

## Before you start

- Decide which Discord server and which people (everyone, or certain roles).
- Decide which Minecraft servers `/start` may start.
- Pair it with [Sleep mode](../guide/README.md#sleep-mode) so servers stop themselves again when
  nobody plays.

## Steps

### 1. Make the bot in the Developer Portal

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and choose **New
   Application**. Its name is the bot's name in your Discord (for example *Redstone Bot*).
2. **Installation**: set **Install Link** to **None**. **Bot**: turn **Public Bot** off, so only you
   can add it.
3. **Bot → Reset Token** and copy the token. It's a password: shown once, never posted, reset if it
   leaks.
4. **Privileged Gateway Intents** are only needed for other features. Leave them off for `/start`
   alone. The guides for [whitelist](Discord-Whitelist-and-Access.md) and
   [chat](Discord-Chat-and-Commands.md) say which to turn on.

### 2. Connect it to the panel

1. **🛡️ Settings → Alerts & Discord → Discord**: paste the token into **Bot token**, tick **Answer
   /start in Discord** and **Save Discord settings**. After a few seconds it says **Connected as**
   your bot's name.
2. Press **Add the bot to your Discord server ↗**, choose your Discord server and **Authorize**. Use
   this link: it already has the right scopes and permissions for what you've turned on.
3. Back in the panel, **Refresh**, tick your Discord server under **Answer in these Discord
   servers** and save. The bot answers nowhere until you do.
4. Choose who may use it: everyone in those Discord servers, or only people with roles you tick. The
   Discord server's owner and anyone with Administrator there always may.
5. Choose which servers it may start: every server (including later ones), or only some.

<picture><source media="(prefers-color-scheme: light)" srcset="../guide/images/light/discord-settings.png"><img src="../guide/images/discord-settings.png" alt="The Discord section of Panel Settings: connected as Redstone Bot, one Discord server ticked, only the Players role may use it, every server"></picture>

### 3. Roles, if you will give any

If the bot will give roles later (whitelist, access), open **Server Settings → Roles** in Discord and
drag the **bot's role above** the roles it gives. Staff stays above the bot, so the bot can never
change staff.

## Use it

Type `/start` and pick the server from the list Discord shows (only the servers you allowed are
listed). The bot answers "Starting survival for Steve" and edits that message to "survival is online.
Join at play.example.com" when the server answers; it gives up after 5 minutes and says so. A server
that's already online gets its address back. With only one server allowed, `/start` on its own starts
it.

**Limits:** a server starts at most once every 2 minutes from Discord, and each person may ask 5
times an hour. Discord's **Server Settings → Integrations → your bot** can also limit `/start` to some
channels or roles. Every start is in the panel log as `[DISCORD]` with who asked.

## Test it

Type `/start` in a channel the bot can see. Check the log under `[DISCORD]` if nothing happens.

## In a cluster

Set it up on the master: it can start servers on every node. A node can have a bot of its own, but
needs a different token (one token is one connection).

## Remove it

**Remove the bot token** turns the bot off and forgets the token.

## If something doesn't work

| What you see | Do this |
| --- | --- |
| "Discord refused the bot token" | Reset the token under **Bot** and paste the new one. |
| `/start` doesn't answer | Tick your Discord server under **Answer in these Discord servers**, and check the person's role. |
| The bot never says Connected | The panel must reach `discord.com` and `gateway.discord.gg` on port 443. |
| The bot can't give a role | Drag its role above the roles it gives; check **Manage Roles**. |

## Next

[Whitelist and who plays where](Discord-Whitelist-and-Access.md) ·
[Sign in with Discord](Discord-Sign-In.md) ·
[Server list, chat and commands](Discord-Chat-and-Commands.md) · [Discord guides](Discord-Guides.md) ·
[User Manual: Discord /start](../guide/README.md#discord-start)
