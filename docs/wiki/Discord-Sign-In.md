# Discord: Sign in with Discord

> **For:** admins who want a **Sign in with Discord** button on the panel's sign-in page and/or on
> join pages.
> **You end up with:** admins and helpers who sign in with a linked Discord account, and optionally
> members who sign in on their Discord roles with only the permissions you give them.
> **Time:** about 10 minutes · **You need:** a Discord application (the [bot](Discord-Bot-and-Start.md)'s
> is fine), and to know the address people open the panel at.

Nothing changes for anyone until you set it up. **No Discord role ever makes anyone a panel
admin.**

## Choose what you want

| I want… | Do |
| --- | --- |
| Admins and helpers to sign in with Discord instead of a password | Set up the application (below), then each person links their own account. |
| Members without a panel account to sign in to join pages, or to see a server | Also add **role rows**. |
| Join pages that need sign-in (see who may see and start a server) | The same setup, plus **Who can see this page** on the join page. |

## Before you start

- **The address people open the panel at.** Discord sends people back there, so it must be exact,
  including `https://` and the port. If you use a [Cloudflare Tunnel](Network-Cloudflare-Tunnel.md), its
  panel name is used automatically.
- If join pages are on a different address, you need a redirect for that one too.

## Steps

1. In the [Developer Portal](https://discord.com/developers/applications), open your application. The
   bot's is fine; a **New Application** also works.
2. **OAuth2**: copy the **Client ID**, and **Reset Secret** to copy the **Client Secret**. Paste both
   into **🛡️ Settings → Alerts & Discord → Sign in with Discord**.
3. **OAuth2 → Redirects → Add Redirect** for **every** address the panel shows under **How to set it
   up** (one for the panel, one for join pages) and **Save Changes**. They must match exactly.
4. Check **The address you open the panel at**. With a Cloudflare Tunnel name it's set there and
   shown with a link. **The join pages address** is shown for reference with a link to where it's set.
5. Pick **Your Discord server** (its roles count).
6. Optional **role rows** under **What roles give on this panel**: a role (or anyone in your Discord
   server), the servers and what it may do there, with the same ticks as the Users page. Rows add up.
   Leave the table empty to allow only linked accounts.
7. Tick **Show Sign in with Discord on the sign-in page** and **Save sign-in settings**.
8. Optional: **Only Discord accounts with two-factor on** refuses role sign-ins from Discord accounts
   without it.

<picture><source media="(prefers-color-scheme: light)" srcset="../guide/images/light/discord-signin-settings.png"><img src="../guide/images/discord-signin-settings.png" alt="Sign in with Discord in Panel Settings: client ID, redirect addresses, the Discord server, a Players and a Moderators role row, and the Discord accounts that signed in"></picture>

### Link your own account (admins and helpers)

**👤 Account → Discord → Link Discord**. After that, **Sign in with Discord** signs you in as that
account, and its two-factor sign-in still asks for its code. **Unlink Discord** undoes it.

## What the panel reads

Only who someone is and which roles they have in your Discord server, once at sign-in. Discord's
token is thrown away. When the bot is in your Discord server, roles are rechecked every 10 minutes:
someone who leaves or loses a role loses access within 10 minutes. Without the bot, roles count
until the sign-in ends (12 hours).

## Manage who signed in

**Discord accounts that signed in** lists everyone. **Block** signs someone out of the panel and join
pages at once and keeps them out until you unblock them. Sign-ins are in the log as
`discord:NAME (Discord user id)`.

## Test it

1. Open the panel's sign-in page in a private window: the button should be there.
2. Sign in with a linked admin account.
3. Open a join page that needs sign-in and sign in with a role.

## In a cluster

Each panel has its own sign-in settings and accounts, like its Users page.

## If something doesn't work

| What you see | Do this |
| --- | --- |
| A `redirect_uri` error | Add every redirect shown in the panel under **OAuth2 → Redirects**, exactly: `https://`, host and port. |
| The button doesn't show | Tick **Show Sign in with Discord on the sign-in page** and save. |
| It signs in but nothing is allowed | A role-sign-in person needs a role row, or a linked account. |
| The panel's address changed | Add the new redirect in the Developer Portal. Windows passkeys must be added again at the new name. |
| Someone lost access after leaving the Discord server | That is expected; roles are rechecked every 10 minutes. |

## Next

[Whitelist and who plays where](Discord-Whitelist-and-Access.md) · [Discord guides](Discord-Guides.md) ·
[User Manual: Sign in with Discord](../guide/README.md#sign-in-with-discord-128) ·
[Join pages](../guide/README.md#who-can-see-a-join-page-128)
