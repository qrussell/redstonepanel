# Discord: whitelist, access and who plays where

> **For:** admins of a family, friends or community server who want Discord roles to decide who may
> play on which Minecraft server, and members to put themselves on the whitelist.
> **You end up with:** players who link their Minecraft name once, and a whitelist (Bedrock:
> allowlist) the panel keeps in step with their Discord roles.
> **Time:** about 30 minutes · **You need:** [the bot](discord-bot-and-start.md) connected, and a
> plan for which roles open which servers.

The panel never asks for a person's age and never adds anyone because of what they said. It uses the
person's Discord account, their roles in your Discord server, and the Minecraft name they type in
themselves. Names you add by hand under **Whitelist & Access** are never touched.

## Plan it first

Write down, for each Minecraft server, who may play. Then pick the matching choice:

| Choice, per server | Who gets on the whitelist |
| --- | --- |
| **Off** (default) | Nobody: Discord never touches this server's whitelist |
| **Anyone in our Discord** | Everyone in your Discord server who linked a name |
| **These roles** | People with a role you tick (for example **Peaceful** on one server, **Anarchy** on another) |
| **Moderator approval** | People a moderator approved for this server; roles you tick can skip that |

Is a role enough? For a group of friends, yes. For a public invite (for example on Reddit), choose
**No: a moderator approves each new person once**, so a stranger with an invite waits for you.

## Steps

### 1. Prepare the bot

1. Finish [The bot and /start](discord-bot-and-start.md).
2. In the Developer Portal under **Bot**, turn on **Server Members Intent** and tick **Server Members
   Intent is on** in the panel. The panel then hears role changes, joins and leaves at once. Without
   it, it reads linked people's roles every 5 minutes.
3. Add the bot again with the link under **How to set it up** in the panel: it now needs to see and
   send messages, **Manage Server** (to tell invites apart) and **Manage Roles** (to give roles).
4. In Discord's **Server Settings → Roles**, drag the bot's role above the roles it gives.

### 2. Decide which roles open which server (Discord access)

**🛡️ Settings → Alerts & Discord → Discord → Discord access.** Three kinds of role, which you can mix:

| Role | Opens | Example |
| --- | --- | --- |
| **Member** | Every server, or those with **Member opens it** ticked | Everyone who joined through your community invite |
| A **group** role | The servers you tick for that group | **Family** opens `family-survival` and `creative`; **Adults** opens `anarchy` |
| A **server's own role** | That server only | **minecraft-java**, for a friend who only plays Java |

A server is open to every role that applies. Pick each role from the list, or press **Make it** (a
plain role with no Discord permissions). **Make invite** creates an **Auto member** [invite link](../17-panel-settings.md#invite-links-136) that gives
the role and never expires.

The same roles then decide: the server's whitelist, which Discord channels exist for it, and who sees
and starts it on its join page (**Same as Discord access**).

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-access.png"><img src="../images/discord-access.png" alt="Discord access: a new member waiting with their answers, the Member role with its invite link, an Ages 10-16 group, each server's own role, and the invite links with the Applicants settings"></picture>

### 3. Turn on Whitelist by Discord

1. **Settings → Alerts & Discord → Whitelist by Discord**: for **Every server**, and per server,
   choose who may play (the table above).
2. For a public community choose **No: a moderator approves each new person once**. Since 1.36 the
   moderators, their channel and what **Approve** gives and takes away (for example give `Member`,
   take away `Applicant`) are set once under **Discord access → Applicants**. Requests there have
   **Approve** and **Deny** buttons.
3. **Invite links** (Discord access): the type of link decides what happens to someone who joins
   through it, and the panel tells which link each new member used.
   - **Auto member**: gets the link's roles at once. Give this one to friends.
   - **Approve by hand**: gets only `Applicant` until a moderator approves. Use it for public posts;
     it accepts only Discord accounts of a minimum age (30 days by default), so a throwaway account
     can't use it.
   - **Onboarding + approve**: Discord's own Onboarding first, then a moderator.
   Someone who came in through an Auto member link, or whom a moderator approved, counts as approved
   for the whitelist too. More in [setup guide F](discord-setup-guide.md#10-recipes) and the manual's
   [Invite links](../17-panel-settings.md#invite-links-136).
4. Tick **Turn on Whitelist by Discord** and **Save whitelist settings**. The panel turns on the
   whitelist of every server it covers, once, with ops and the last 7 days' players added first, so
   nobody you know is locked out. If you turn a list off by hand, it stays off, and the server's
   **Security** card says so.
5. Make **Link your Minecraft name** available: choose a channel members see
   (`#pick-your-servers`) and press **Post the button**. Pin it.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/discord-whitelist.png"><img src="../images/discord-whitelist.png" alt="Whitelist by Discord in Panel Settings: a choice per server, a moderator approves each new person, a note that moderators and invites live under Discord access, a request waiting and the linked accounts"></picture>

### 4. Join pages that follow the same roles

On each server's join page, **Who can see this page → Same as Discord access** (or **Signed in, by
permission**, row by row) lets the same roles see how to join and press **Start**. **Must be in our
Discord server** shows the **Discord invite link** you paste to visitors who aren't in it. This needs
[Sign in with Discord](discord-sign-in.md) for the Discord rows.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/join-access.png"><img src="../images/join-access.png" width="620" alt="Who can see this page: signed in, by permission; anyone in our Discord server may see and start, the Moderators role may also stop"></picture>

## How players link their name

- Press the **Link your Minecraft name** button, or type `/minecraft java:Steve` anywhere in your
  Discord. For Bedrock, the Xbox gamertag.
- Java names are checked with Mojang. A name belongs to one Discord account.
- The answer says which servers they can play now and shows **Ask to join** buttons for servers that
  need a moderator.

## Look after it

- **Linked accounts** lists everyone who linked a name, their servers and whether they're approved.
- **Exceptions for this person** can always allow them on a server or keep them off one, whatever
  their roles say.
- **Forget** takes their names off the whitelists the panel added them to. **Block** removes someone
  from the panel and join pages at once.
- Never let Discord's **Onboarding** hand out a role that gives access (staff, adult servers) just
  because someone clicked an answer. Give them **Applicant**, and let a moderator approve.
- Every link, request, approval and whitelist change is in the log as `[DISCORD]`.

## Test it

1. With a second Discord account, link a Minecraft name.
2. Check the server's **Whitelist & Access** tab: the name appears, added by the panel.
3. Remove the role: the name goes off the whitelist (immediately with the Members intent, within 5
   minutes without).
4. Join the server with that name from Minecraft.

## In a cluster

Set it up on the master: it keeps the whitelists of servers on its nodes too.

## If something doesn't work

| What you see | Do this |
| --- | --- |
| Roles take minutes to apply | Turn on **Server Members Intent** and tick it in the panel. |
| The bot can't give a role | Drag the bot's role above that role; check **Manage Roles**. |
| 🔗 on a chat message | The person hasn't linked a Minecraft name: they use `/minecraft` or **Register**. |
| "You are not white-listed on this server!" | The whitelist is on and the name isn't on it. Check the person's roles and linked name. |
| Bedrock spyglass error | `allow-list` is on and empty, or the gamertag isn't on it. |
| A name I added by hand disappeared | The panel only removes names it added, so check who else edited the whitelist. |

## Next

[Server list, chat and commands](discord-chat-and-commands.md) · [Discord guides](discord-guides.md) ·
[Discord setup guide: recipes](discord-setup-guide.md#10-recipes) ·
[User Manual: Whitelist by Discord](../17-panel-settings.md#whitelist-by-discord-128)
