# Discord: which guide do I need?

> **For:** anyone who wants Discord to do something for their Minecraft servers.
> **You end up with:** the right guide for what you want, in the right order.
> **Time:** 3 minutes to choose · **You need:** to know what you want Discord to do.

Every Discord feature is optional and independent. Start with the smallest one that gives you what
you want, and add more later. Everything works the same on Linux and Windows. On a cluster, you do
all of it **once, on the master**. Nothing needs a forwarded port: the panel connects out to
Discord (outgoing port 443 to `discord.com` and `gateway.discord.gg`).

## What do you want?

| I want to… | Needs the bot? | Guide |
| --- | --- | --- |
| Get a message in Discord when a server crashes or a backup fails | No, a webhook is enough | [Alerts](discord-alerts.md) |
| Let people start or wake a server by typing `/start` | Yes | [The bot and /start](discord-bot-and-start.md) |
| Let admins, helpers or members sign in to the panel or join pages with Discord | A Discord application (the same one works) | [Sign in with Discord](discord-sign-in.md) |
| Let players put themselves on the whitelist, with roles deciding who may play where | Yes | [Whitelist and who plays where](discord-whitelist-and-access.md) |
| Show each server's status, address and a Start button in Discord | Yes | [Server list, chat and commands](discord-chat-and-commands.md#the-server-list) |
| Carry Minecraft chat into Discord and back | Yes | [Server list, chat and commands](discord-chat-and-commands.md#minecraft-chat-in-discord) |
| Let moderators change a game rule, kick or whitelist from Discord | Yes | [Server list, chat and commands](discord-chat-and-commands.md#commands-from-discord-mc) |
| Design a whole Discord for a community with several servers | Yes | [Discord for your Minecraft community](discord-community.md) and the [full Discord setup guide](discord-setup-guide.md) |

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-settings.png"><img src="../images/discord-settings.png" width="560" alt="The Discord section of Panel Settings: connected as the bot, one Discord server ticked, who may use /start"></picture>

## The recommended order

1. [Alerts](discord-alerts.md): 2 minutes, no bot, useful straight away.
2. [The bot and /start](discord-bot-and-start.md): the bot every other feature uses.
3. [Whitelist and who plays where](discord-whitelist-and-access.md): if you have a community.
4. [Sign in with Discord](discord-sign-in.md): if people other than you need to sign in.
5. [Server list, chat and commands](discord-chat-and-commands.md): when you want it in Discord.

## Setups by kind of community

| Community | Start with | Then |
| --- | --- | --- |
| Just me and a few friends | Alerts, `/start` | Nothing else is needed |
| A family server | Alerts, `/start`, Whitelist by Discord with **These roles** | The server list, for the Start button |
| A public community with open and gated servers | The bot, Whitelist by Discord with moderator approval, Discord access | Sign in with Discord for join pages, chat, commands |
| A school or club | The bot, Whitelist by Discord with moderator approval | Roles per group; read [keeping it safe](discord-setup-guide.md#11-keep-it-safe-and-keep-it-kind) first |
| Several machines (a cluster) | Everything on the master | Channel names start with the machine's name |

The [full Discord setup guide](discord-setup-guide.md) has recipes for each (family only, public with
gated servers, age-appropriate servers, languages, trusted players only).

## Things to know first

- **The bot token, OAuth2 client secret and webhook URL are passwords.** Panel admins can read the
  panel's settings, so only make trusted people admins. Reset anything that leaks.
- **Give the bot the least it needs.** Never *Administrator*. The panel's own **Add the bot to your
  Discord server ↗** link asks for the right permissions for what you turned on.
- **No Discord role ever makes anyone a panel admin.** Admins link their own account.
- **Discord's rules apply.** Read the [Terms](https://discord.com/terms) and
  [Community Guidelines](https://discord.com/guidelines), and the
  [safety notes](discord-setup-guide.md#11-keep-it-safe-and-keep-it-kind).

## If something doesn't work

[Discord setup guide, section 12](discord-setup-guide.md#12-if-something-doesnt-work) lists the
common messages, and each guide above ends with its own. The manual's
[Troubleshooting](../20-troubleshooting.md#discord-bot-sign-in-and-whitelist) covers the rest.

## Related

[Discord for your Minecraft community](discord-community.md) · [Discord setup guide](discord-setup-guide.md) ·
[User Manual: Discord](../17-panel-settings.md#discord-start) · [Setup guides](setup-guides.md)
