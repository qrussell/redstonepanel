# Discord: alerts for crashes and failed backups

> **For:** every admin. The smallest Discord feature, and the one that tells you something is wrong
> before your players do.
> **You end up with:** a message in a Discord channel when a server crashes, a backup fails, a
> restart happens, and the other events you choose.
> **Time:** about 2 minutes · **You need:** the right to make a webhook in a Discord channel.

No bot is needed. A **webhook** is a private web address that lets the panel post in one channel.
The same page also works with any service that takes a webhook (it receives a JSON message).

## Before you start

- Make a private channel for staff, for example `#panel-alerts`. Alerts name servers and can include
  player names; keep them away from the public.
- Remember: **anyone who has the webhook URL can post in the channel.** The panel stores it readable
  only by root and never shows it again.

## Steps

1. In Discord, open the channel's settings → **Integrations** → **Webhooks** → **New Webhook**, then
   **Copy Webhook URL**.
2. In the panel, open **🛡️ Settings → Alerts & Discord → Notifications** and paste the URL.
3. Tick the events you want:

   | Event | When |
   | --- | --- |
   | **Server crashed** (default on) | The server stopped without being asked to. It starts again by itself after 20 seconds. |
   | **Backup failed** (default on) | A scheduled or manual backup didn't finish. |
   | **Scheduled restart** (default on) | A scheduled restart happened or failed. |
   | **Backup finished** | Every backup that works. |
   | **Server started** / **Server stopped** | Every start and stop, including your own. |
   | **Update available** | A newer version is out for a server, once per version. |
   | **Backup copy to another member or storage failed** | An off-site copy didn't arrive, once, until it works again. |
   | **Player joined** / **Player turned away** | Within about 30 seconds; turned-away messages at most once a minute per server. |
   | **Security risk found** | For example, a whitelist off on a server reachable from the internet. |
   | **TPS under 15 for 5 minutes**, **Disk over 95 % full** | At most once an hour per server or disk. Off until you tick them. |

4. **Save notifications**, then **Send a test**.

<picture><source media="(prefers-color-scheme: light)" srcset="../images/light/notifications.png"><img src="../images/notifications.png" width="620" alt="Notification settings: the webhook and the events to send"></picture>

A server that keeps crashing sends one message every 5 minutes, not one per crash. Crash, start and
stop messages come straight from the operating system, so they arrive even while the panel is
stopped.

## Test it

Press **Send a test**. The message should appear in the channel within a few seconds. To test the
real thing, stop a server from the panel with **Server stopped** ticked.

## Remove it

**Remove webhook** stops the messages. To replace it, paste a new URL.

## If something doesn't work

| What you see | Do this |
| --- | --- |
| The test says it failed | The webhook was deleted or copied wrongly. Make a new one. The panel must reach `discord.com` on port 443. |
| Nothing arrives for a crash | Tick **Server crashed** and save. |
| Far too many messages | Untick **Server started** and **Server stopped**, which include your own. |

## Next

[The bot and /start](discord-bot-and-start.md) · [Discord guides](discord-guides.md) ·
[User Manual: Notifications](../17-panel-settings.md#notifications)
