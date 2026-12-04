# Discord setup guide: the bot, the server and who may play where

A start-to-finish guide to using Discord with RedstonePanel for a community that runs **several
Minecraft servers**: making the bot, connecting it, designing the Discord server (channels, roles,
Onboarding), and letting only the right people into each Minecraft server. It sits between two
other pages and doesn't repeat them:

- [Discord for your Minecraft community](discord-community.md) is the plain "how do I lay out a Discord"
  walk-through, with alerts by webhook and optional chat bridges.
- The [User Manual](../17-panel-settings.md#17-panel-settings-name-https-sign-in) describes each panel
  setting in detail.

If you only want one thing from Discord (alerts, `/start`, sign-in), the [Discord guides](discord-guides.md) are shorter and organised by use case.

Everything here works the same on Linux and Windows, and on a cluster you do it **once, on the
master**. Nothing needs a forwarded port: the panel's bot connects out to Discord.

**Contents**

1. [What the panel can do with Discord](#1-what-the-panel-can-do-with-discord)
2. [Links you will use](#2-links-you-will-use)
3. [Design your Discord server first](#3-design-your-discord-server-first)
4. [Make the bot in the Developer Portal](#4-make-the-bot-in-the-developer-portal)
5. [Connect the bot to the panel](#5-connect-the-bot-to-the-panel)
6. [Roles, Onboarding and who sees which server](#6-roles-onboarding-and-who-sees-which-server)
7. [Whitelist by Discord](#7-whitelist-by-discord)
8. [Sign in with Discord](#8-sign-in-with-discord)
9. [The server list, /start and chat](#9-the-server-list-start-and-chat)
10. [Recipes](#10-recipes)
11. [Keep it safe, and keep it kind](#11-keep-it-safe-and-keep-it-kind)
12. [If something doesn't work](#12-if-something-doesnt-work)
13. [Checklist](#13-checklist)

---

## 1. What the panel can do with Discord

Each one is optional and independent. Turn on only what you want.

| Feature | What it does | Needs |
| --- | --- | --- |
| **Alerts** (webhook) | Crashes, failed backups and "player turned away" go to a staff channel. | A webhook URL, no bot. |
| **/start** (the bot) | People type `/start` to start or wake a server. | The bot. |
| **Sign in with Discord** | A button on the panel's sign-in page and on join pages; roles decide what people may do. | OAuth2 (same application). |
| **Whitelist by Discord** | Players link their Minecraft name; the panel keeps each server's whitelist in step with their roles. | The bot, plus **Server Members Intent** recommended. |
| **Discord access** and the **server list** | Which roles open which servers; one channel and one message per server with status, address and buttons. | The bot with channel and role permissions. |
| **Minecraft chat in Discord** | A server's chat in its channel, and optionally Discord's chat in the game. | The bot, plus **Message Content Intent** for both ways. |

The panel never reads private messages, never asks for a person's age, and never puts anyone on a
whitelist because of what they said. What it uses from Discord is a person's Discord account,
their roles in your Discord server, and the Minecraft name they type in themselves.

## 2. Links you will use

| What | Link or place |
| --- | --- |
| Discord Developer Portal (applications, bot, OAuth2) | <https://discord.com/developers/applications> |
| Developer documentation | <https://discord.com/developers/docs/intro> |
| Discord Terms of Service | <https://discord.com/terms> |
| Community Guidelines | <https://discord.com/guidelines> |
| Developer Terms and Policy | <https://discord.com/developers/docs/policy> |
| Safety Center (for parents and moderators) | <https://discord.com/safety> |
| Developer Mode (to copy IDs) | Discord → **User Settings → Advanced → Developer Mode** |
| Community, rules screening and Onboarding | Discord → **Server Settings → Enable Community**, then **Onboarding** |
| In the panel | **Panel Settings → Discord**, **Sign in with Discord**, **Whitelist by Discord** |
| RedstonePanel Discord (questions, release news) | <https://discord.gg/B5YkQm3zaX> |

Discord renames and moves menu items now and then. If a name below isn't where it says, look for
the same words nearby.

## 3. Design your Discord server first

Ten minutes of planning saves a lot of renaming. Decide these before you click anything.

**Which servers, and who for?** Write down each Minecraft server and its audience, for example:

| Server | Edition | For |
| --- | --- | --- |
| `family-survival` | Java (Paper) | Family and close friends, all ages |
| `creative` | Java | Everyone in the community |
| `anarchy` | Java (Paper) | Adults who chose it |
| `bedrock` | Bedrock | Console and phone players |
| `modded` | Java (Fabric) | People who installed the pack |

**Channels.** Keep it small and the same for each server:

- **Community** (everyone): `#rules`, `#announcements` (staff post only), `#general`, `#help`,
  `#pick-your-servers`.
- **One category per Minecraft server**, only visible to people who may play there: its status and
  chat channel (the panel makes it, see section 9), a voice channel if you like, and
  `#server-help`.
- **Staff** (private): `#panel-alerts` for the webhook, `#moderation`, `#approvals`.

**Roles.** Roles are the whole system. The panel decides who may play from roles, so make them
meaningful and few:

| Role | Who gets it | Notes |
| --- | --- | --- |
| **Staff** | You and moderators | *Manage Messages*, *Kick*, *Timeout*, *Manage Roles*. *Administrator* only for you. |
| **Member** | Everyone you accepted | Opens the community and the open servers. |
| **One role per server** (`family-survival`, `anarchy`…) | People who may play there | No permissions; only unlocks channels and the whitelist. |
| **Group roles** (`Under 13`, `Teens`, `Adults`; or `Family`, `Friends`; or `English`, `Español`) | Chosen by the person, or given by a moderator | See the note on ages below. |
| **Applicant** | People waiting to be approved | Sees only `#rules` and `#apply`. |
| **Bot** | The panel's bot | Must sit **above** every role it gives. |

**A note on ages and "demographics".** Don't collect more than you need. Use **roles people choose
for themselves**, or that a parent or moderator gives, and nothing that has to be proved. Never ask
for a birth date, address, school or photo, and don't store anyone's answers outside Discord. Discord's
minimum age is 13 in most countries; look up your own country and read the
[Terms](https://discord.com/terms) and [Community Guidelines](https://discord.com/guidelines). For
adult content use Discord's own **Age-Restricted Channel** setting (Edit Channel → Overview), which
makes Discord ask the person to confirm they are an adult, instead of building your own check. For a
children's or family server, the safest rule is *access by invitation*: a parent or you gives the
role, and the server's whitelist follows it.

## 4. Make the bot in the Developer Portal

You need one **application** with a **bot**. Takes about five minutes; do it signed in as the person
who owns the Discord server.

1. Open the [Developer Portal](https://discord.com/developers/applications) and choose **New
   Application**. Its name is the bot's name in your Discord (for example *Redstone Bot*).
2. **Installation**: set **Install Link** to **None**. **Bot**: turn **Public Bot** off, so only you
   can add it.
3. **Bot → Reset Token**, then copy the token. It's a password: it is shown once, never post it,
   and reset it if it leaks.
4. **Bot → Privileged Gateway Intents.** These are the switches people forget:
   - **Server Members Intent**: recommended for **Whitelist by Discord** and roles, so the panel
     hears role changes and leaves at once. Without it the panel reads linked people's roles every
     5 minutes.
   - **Message Content Intent**: required for **Both ways** chat (Discord into the game). Without
     it chat still goes from Minecraft to Discord.
   - **Presence Intent**: not needed.

   Below 100 Discord servers these intents are just switches; you never need Discord's approval
   for your own community.
5. **OAuth2** (only for **Sign in with Discord**; see section 8): copy the **Client ID** and **Reset
   Secret** to copy the **Client Secret**, and add the **Redirects** the panel shows you.
6. **Inviting the bot.** Don't build the link by hand. The panel shows an **Add the bot to your
   Discord server ↗** link (and **add the bot again** after you turn on more features) that already
   has the right scopes (`bot` and `applications.commands`) and permissions. If you ever make one in
   **OAuth2 → URL Generator**, tick scopes `bot` and `applications.commands`, and permissions:
   View Channels, Send Messages, Add Reactions, Read Message History, Embed Links, **Manage
   Channels**, **Manage Roles**, **Manage Server** (to tell which invite someone used) and **Create
   Invite**. Nothing else; never *Administrator*.

## 5. Connect the bot to the panel

1. **Panel Settings → Discord**: paste the **Bot token**, tick **Answer /start in Discord** and
   **Save Discord settings**. After a few seconds it says **Connected as** your bot's name. If it
   says Discord refused the token, reset the token and paste the new one.
2. Press **Add the bot to your Discord server ↗**, choose your Discord server, **Authorize**.
3. Back in the panel: **Refresh**, tick your Discord server under **Answer in these Discord
   servers**, choose who may use `/start` (everyone, or only some roles) and which servers it may
   start, and save.
4. In Discord, **Server Settings → Roles**: drag the **bot's role above** the roles it will give
  . Staff stays above the bot, so the bot can never change staff.
5. For alerts: **Server Settings → Integrations → Webhooks** (or a channel's **Edit Channel →
   Integrations → Webhooks**) → **New Webhook** in `#panel-alerts` → **Copy Webhook URL**, and paste
   it under **Panel Settings → Notifications**. Press the test button.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-settings.png"><img src="../images/discord-settings.png" width="620" alt="The Discord section of Panel Settings: connected as the bot, one Discord server ticked, who may use /start"></picture>

The panel must reach `discord.com` and `gateway.discord.gg` on port 443 (outgoing).

## 6. Roles, Onboarding and who sees which server

**Make the Discord server a Community.** **Server Settings → Enable Community** turns on the
rules screen and Onboarding. Discord asks for a rules channel and a staff-updates channel, and for
a safety level (**Server Settings → Safety Setup**: set verification to at least *Low*, and
turn on AutoMod).

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-access.png"><img src="../images/discord-access.png" width="620" alt="Discord access: the Member role, a group role, and each server's own role"></picture>

**Rules screening.** Put your rules where **Onboarding → Server Rules** asks for them: be kind, no
hacking or griefing, how to play together, and what the rules are for the adult server. New people
must agree before they can talk.

**Onboarding** has default channels, then questions. Ask only what you use:

1. *"Which servers do you want to play on?"* (multiple choice) → each answer gives that server's
   role (`family-survival`, `creative`, `bedrock`…). Only list servers anyone may choose.
2. *"What do you play on?"* → `Java` or `Bedrock` roles, if you want to tell them apart.
3. *"Which language do you prefer?"* → language roles and channels.
4. *"Do you want to join the adult servers?"* → gives **Applicant**, not the adult role. A
   moderator approves from there (section 7). Anything with access consequences should **never be
   given just by clicking an answer**.

Onboarding only gives roles for what people answer; it can't ask for a Minecraft name, so the panel's
**Link your Minecraft name** button does that (section 7).

**Let the panel control who sees which server: Discord access.** Under **Panel Settings →
Discord → Discord access**, three kinds of role, which you can mix:

| Kind | Opens | Example |
| --- | --- | --- |
| **Member** | Every server, or the ones with **Member opens it** ticked | Everyone you accepted |
| A **group** role | The servers you tick for that group | `Family` opens `family-survival` and `creative`; `Adults` opens `anarchy` |
| A **server's own role** | That one server only | `bedrock` for a friend who only plays Bedrock |

A server is open to every role that applies. **Make it** creates a plain role with no permissions;
**Make invite** makes an **Auto member** invite link that gives the role and never expires (see
**Invite links** below). The same roles then
decide: the server's whitelist, which Discord channels exist for it, and who sees and starts it on
its join page (**Same as Discord access**).

## 7. Whitelist by Discord

Players link their Minecraft name once; the panel adds it to the whitelist (Bedrock: allowlist) of
each server their roles open, and takes it off when they lose the role or leave.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-whitelist.png"><img src="../images/discord-whitelist.png" width="620" alt="Whitelist by Discord: a choice per server, moderator approval, a request waiting and linked accounts"></picture>

1. Finish sections 4 and 5. Turn on **Server Members Intent** and tick the box in the panel.
2. **Panel Settings → Whitelist by Discord**: for **Every server**, and per server, choose who may
   play: **Off** (the default; Discord never touches this server), **Anyone in our Discord**,
   **These roles**, or **Moderator approval**.
3. Choose **No: a moderator approves each new person once** for a public community, so a stranger
   with an invite still waits for you. Since 1.36 the moderators, their channel and what Approve
   gives are set once, under **Discord access → Applicants**, and invites are **invite links**
   there: someone who came in through an **Auto member** link, or whom a moderator approved there,
   counts as approved here too.
5. Tick **Turn on Whitelist by Discord** and save. The panel turns on the whitelist of every server
   it covers, once, with ops and the last week's players added first, so nobody is locked out.
6. Make **Link your Minecraft name** available: choose a channel members see (`#pick-your-servers`)
   and press **Post the button**. Pin it. People can also type `/minecraft java:Steve` (Bedrock:
   their Xbox gamertag in the form).

Names you add by hand under **Whitelist & Access** are never touched. Java names are checked with
Mojang; a name belongs to one Discord account.

## 8. Sign in with Discord

An optional button for the panel's sign-in page and for join pages. Admins link their own account
(**👤 Account → Discord → Link Discord**); other people sign in on their roles, never as admin.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-signin-settings.png"><img src="../images/discord-signin-settings.png" width="620" alt="Sign in with Discord in Panel Settings: client ID, redirects, role rows and the accounts that signed in"></picture>

1. Developer Portal → your application → **OAuth2**: copy the **Client ID**, **Reset Secret** and
   copy the **Client Secret**, into **Panel Settings → Sign in with Discord**.
2. Under **OAuth2 → Redirects**, **Add Redirect** for *every* address the panel shows under **How to
   set it up** (one for the panel, one for join pages) and **Save Changes**. They must match exactly,
   including `https://` and the port.
3. Check **The address you open the panel at**. If you use the Cloudflare Tunnel, its name is used
   automatically, and the redirect must be added for that name.
4. Choose **Your Discord server**, add role rows if you want people without a panel account to
   sign in (each row says which servers and what they may do; rows add up and never make anyone an
   admin), tick **Show Sign in with Discord on the sign-in page** and save.
5. Tick **Only Discord accounts with two-factor on** if you want that; ask admins to turn on
   two-factor in the panel as well.

## 9. The server list, /start and chat

Once the bot is connected and Discord access is set:

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-list.png"><img src="../images/discord-list.png" width="620" alt="Server list in Discord: a channel per server with its status, address and Start button"></picture>

- **Keep a server list in Discord** (Panel Settings → Discord) makes one channel per server, visible
  only to the roles that open it, with a message showing its status, players, address, a **Join
  page** link and **Start** and **Register** buttons. Make sure the bot has **Manage Channels**,
  **Manage Roles** and **Create Invite**; use **add the bot again** if the card says one is missing.
- **/start** lets people wake a server from Discord. Choose who may use it and which servers. Pair it
  with [Sleep mode](../08-maintenance.md#sleep-mode) so servers stop themselves when nobody plays.
- **Minecraft chat in Discord**: choose **Minecraft to Discord** or **Both ways** for every server
  or per server. The chat shares the server's channel (or a separate `-chat` channel if you tick that).
  **Both ways** needs **Message Content Intent**. On a **Bedrock** server press **Set up chat** on
  Live Chat first (and restart it). Optionally tick **Only people who linked a Minecraft name may
  talk**: it keeps strangers out of the game's chat; others get a 🔗 reaction.
- **A cluster**: do all this on the master. Channel names start with the machine's name
  (`#garage-minecraft-java`), and chat settings exist only on the master's card.

## 10. Recipes

**A. Family and friends only (small, private).**
No public invite. Roles: `Member`, `Family`. Discord access: `Family` opens every server. Whitelist
by Discord: **These roles**. Hand out roles yourself, or make an **Auto member** invite link
that gives `Family`. Skip Onboarding questions about access; people don't need to choose.

**B. A public community with open and gated servers.**
`Member` opens `creative` and `survival`. A moderator-approved `Adults` role opens `anarchy`.
Onboarding offers the open servers as choices; the adult server shows **Do you want to join the
adult servers?**, which gives `Applicant` and sends the request to `#approvals`. Whitelist: **No: a
moderator approves each new person once**.

**C. Age-appropriate servers.**
Don't ask ages. Make `Kids` and `Adults` **roles you or a parent give** (not a self-service
question), and tick which servers each opens under Discord access: `Kids` opens
`family-survival` and `creative`; `Adults` opens `anarchy`. Keep voice and DMs in mind for younger
players, put adult content only in channels set to **Age-Restricted**, and consider in-game chat
off for the youngest players (leave chat off for that server). Follow Discord's rules for age.

**D. Regions or languages.**
Language roles (`English`, `Español`…) from Onboarding, each with its own `#general-xx` channel. They
don't need to change server access: leave Discord access to server roles and use the language roles
only for channels and announcements.

**E. Trusted or whitelisted players only.**
Whitelist: **Moderator approval**. Make each new person link a Minecraft name, wait in
`Applicant`, and get `Member` when approved. Review **Linked accounts** now and then; **Block**
removes someone from the panel and join pages at once.

**F. Invite by link (1.36).** Every way into your Discord is an **invite link** under **Discord
access**, and the bot tells which one each new member used:

| Type | What happens | Typical use |
| --- | --- | --- |
| **Auto member** | Gets the link's roles (for example `Member`) at once | The private link for friends |
| **Approve by hand** | Gets only `Applicant` until a moderator presses **Approve** | A public post (Reddit) |
| **Onboarding + approve** | Discord's own Onboarding and rules first, then a moderator | A public post, with Discord's questions |
| **Join only** | Nothing extra | An old general invite |

1. Turn on **Server Members Intent** in the Developer Portal (invite links need it).
2. Under **Applicants**, choose or **Make an Applicant role** and, in Discord, let it see only
   `#welcome`. Pick your moderators, their channel, and the channel for **Apply to join**; press
   **Post the button**.
3. **Make invite** on a role row (Auto member) or under Applicants (approval). An approval link can
   ask up to five questions. People answer once (in Discord, or on a join page signed in with
   Discord before they even join); a moderator reads them and presses **Approve**, **Deny** or
   **Talk to them**. Nobody is ever let in by their answers. Leaving and joining again doesn't reset
   anything, and a denied person stays denied until a moderator presses **Let them apply again**
   (or the link's wait passes).
4. On each join page, the **Discord buttons** pick a link for **Our Discord server** and **This
   server's channel**. Members signed in with Discord go straight to the channel.
5. **Send invite** (Join pages) writes a message from a template with the join page and a link, and
   opens it in your own email app, sends it as a Discord message, or copies it. An Auto member link
   is sent as a personal copy that works once, for 7 days.

People who were in your Discord before are never changed: **Members from before without the Member
role** lists them, to give Member or ask to apply one by one.

## 11. Keep it safe, and keep it kind

- **Secrets.** The bot token, OAuth2 client secret and webhook URL are passwords. Panel admins can
  read the panel's settings; only make trusted people admins. Reset anything that leaks.
- **Least permission.** The bot needs the permissions in section 4 and nothing more. Never give it
  *Administrator*.
- **Roles that grant power.** Never let Onboarding hand out **Staff**, **Adults** or an admin-like
  role. A person clicking an answer is not approval.
- **Don't collect sensitive data.** The panel asks only for a Minecraft name. Don't ask for ages,
  addresses, schools or photos in forms or `#apply`, and don't copy private details out of Discord.
  Remove old requests.
- **Children.** Discord requires users to be at least 13 in most places. Read the
  [Community Guidelines](https://discord.com/guidelines) and the
  [Safety Center](https://discord.com/safety); moderate voice channels and DMs for younger players;
  use **Age-Restricted Channel** for adult material, not a homemade check.
- **Your own rules.** Post them in `#rules`, enforce them the same for everyone, and tell people how
  to report problems to staff.
- **Backups.** Your worlds matter more than your Discord: schedule backups on each server.

## 12. If something doesn't work

| What you see | Do this |
| --- | --- |
| "Discord refused the bot token" | Reset the token in **Bot** and paste the new one. |
| `/start` doesn't answer | Tick the Discord server under **Answer in these Discord servers**; check the person's role. |
| "redirect_uri" error on sign-in | Add every redirect shown in the panel under **OAuth2 → Redirects**, exactly. |
| Both-ways chat does nothing | Turn on **Message Content Intent** and save the card again. |
| 🔗 on a message | The person hasn't linked a Minecraft name; they use `/minecraft` or **Register**. |
| The bot can't give a role | Drag the bot's role above that role; check **Manage Roles**. |
| The server list makes no channels | The bot needs **Manage Channels**; use **add the bot again**. |
| Roles take minutes to apply | Turn on **Server Members Intent**. |
| Bedrock chat is empty | **Live Chat → Set up chat**, then restart; the panel also sets `content-log-console-output-enabled`. |

More in the manual's [Troubleshooting](../20-troubleshooting.md#20-troubleshooting).

## 13. Checklist

- [ ] Servers, audiences and roles written down.
- [ ] Discord server made a **Community**; rules, verification and AutoMod on.
- [ ] Application and bot made; token copied; **Public Bot** off; intents set.
- [ ] Bot connected in **Panel Settings → Discord** and added to your Discord server; its role is
      above the roles it gives.
- [ ] Webhook in `#panel-alerts`, test sent.
- [ ] Roles: **Staff**, **Member**, a role per server, group roles if you need them.
- [ ] **Discord access** set; an **invite link** for each way people join (Auto member for friends,
      an approval link for public posts).
- [ ] **Whitelist by Discord** on, moderators and `#approvals` chosen, **Link your Minecraft name**
      posted and pinned.
- [ ] Optional: Sign in with Discord (redirects added), server list, `/start`, chat.
- [ ] Onboarding questions give only open-server roles; adult access goes through approval.
- [ ] Nothing sensitive collected; the Terms and Guidelines read.

---

**Related pages:** [Discord for your Minecraft community](discord-community.md) ·
[User Manual → Discord /start](../17-panel-settings.md#discord-start) ·
[Whitelist by Discord](../17-panel-settings.md#whitelist-by-discord-128) ·
[Minecraft chat in Discord](../17-panel-settings.md#minecraft-chat-in-discord-134) ·
[Setup guides](setup-guides.md) · [FAQ](../../wiki/FAQ.md)
