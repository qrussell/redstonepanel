[← Guide home](README.md) · [‹ 16. Users](16-users.md) · [18. Clusters ›](18-clusters.md)

# 17. Panel Settings: name, HTTPS, sign-in

**🛡️ Settings** (admins). The settings are in tabs. The first tab, **🚀 Basics**, has everything the
panel needs to host Minecraft servers, all open. The advanced features are on the other tabs,
and their cards stay closed until you press **Open** on them:

| Tab | What's on it |
| --- | --- |
| 🚀 **Basics** | Panel name, Servers folder, Connection (HTTP or HTTPS), Sign-in, Port forwarding, Backup schedules, Setup guide |
| 👥 **Accounts & access** | Users and permissions, your password, API tokens, Terminal |
| 🌍 **Internet & players** | Join pages, Cloudflare Tunnel, Server names |
| 💾 **Backups & files** | Backup storage, SFTP |
| 💬 **Alerts & Discord** | Notifications, Discord bot, Sign in with Discord, Whitelist by Discord, Discord access, Server list, Minecraft chat |
| 🖧 **Cluster** | Cluster, Cluster page |
| 🗑️ **Remove** | Remove RedstonePanel |

Each card shows its state beside its title (for example **HTTPS**, **On** or **Not set up**), and
the longer explanations are hints you open with **How this works**. Not sure where something is?
Type in **Find a setting** at the top, in everyday words like `router`, `backup` or `discord`:
it searches every tab at once and opens the cards it finds. Cards such as Port forwarding and
Users and permissions point to the page where those are set. **Save** at the bottom of
**Basics** covers the panel name, Connection and Sign-in; the other cards have their own buttons.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/panel-settings.png"><img src="images/panel-settings.png" alt="Panel Settings in tabs: the Basics tab with Find a setting"></picture>

**Panel name**: shown in the sidebar, the browser tab and on the sign-in page. It defaults to
the machine's host name and helps when you run several panels.

**Setup guide**: how many of the dashboard's setup steps are done, with **Show it on the
dashboard** or **Hide it** (see [The dashboard](03-the-dashboard.md#3-the-dashboard)).

**Connection** (on **Basics**):

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/panel-settings-1.png"><img src="images/panel-settings-1.png" alt="Panel Settings on a cluster master: connection and sign-in"></picture>

- **HTTP (simple)**: port 8080, fine on a trusted home network.
- **HTTPS with a self-signed certificate**: the panel makes its own certificate authority.
  Download its CA certificate from here and install it on your devices once to get rid of
  the browser warning.
- **HTTPS with my own certificate**: point it at a certificate and key you already have, for
  example from certbot on Linux or [win-acme](https://www.win-acme.com) on Windows (choose to
  store the certificate as **PEM files**, then give the `-chain.pem` and `-key.pem` files here).
  When the certificate is renewed, the panel notices within ten minutes and restarts itself to
  serve the new one *(1.24)*; no hook script is needed.

In a cluster, the choices are different (as in the screenshot): a node always uses the
cluster's HTTPS, and a master chooses between **HTTPS from the cluster** and **HTTPS with my
own certificate**. See [Clusters](18-clusters.md#18-clusters).

**SFTP**: tick **Let people move files with FileZilla or WinSCP (SFTP)**, choose the port
(2022 by default) and **Save SFTP**. It's off until you turn it on. See
[SFTP](11-files.md#sftp-filezilla-winscp).

## Activity

Under **Advanced: people, tokens and the terminal**, the **Activity** card opens a list of every change made while signed in: the time, the account (an API token shows as "token"), the server, what was done and whether it worked. Filter by person or server, search for a word, or show only what was refused or failed. Hover a result for the exact request and the address it came from. The panel keeps about the last 4 MB, nothing from the request itself is stored (so no passwords, tokens or chat text), and only admins can open it..

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/activity-card.png"><img src="images/activity-card.png" alt="The Activity card under Advanced in Panel Settings"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/activity.png"><img src="images/activity.png" alt="The Activity list: when, who, which server, what and the result"></picture>

## Notifications

Get a message in Discord, or any service that takes a webhook, when something happens.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/notifications.png"><img src="images/notifications.png" alt="Notification settings"></picture>

1. In Discord, open the channel's settings → **Integrations** → **Webhooks** → **New
   Webhook**, then **Copy Webhook URL**.
2. Paste it into **Notifications** and tick the events you want:
   - **Server crashed**: the server stopped without being asked to. It starts again by itself
     after 20 seconds (Java and Bedrock alike).
   - **Server started** / **Server stopped**: every start and stop, including your own.
   - **Scheduled restart**: a [scheduled restart](09-backups.md#scheduled-restarts) happened, or failed.
   - **Backup finished** / **Backup failed**.
   - **Update available**: a newer version is out for a server, once per version (see
     [Update alerts](08-maintenance.md#update-alerts-and-automatic-bedrock-updates)).
   - **Bedrock server updated** / **Server update failed**: a Bedrock update finished, or
     didn't and the old version was put back.
   - **Backup copy to another member or storage failed**: an
     [off-site copy](09-backups.md#off-site-copies-ssh-or-s3-storage) or a copy on another cluster member
     failed (once, until it works again).
   - **Player joined** / **Player turned away**: from the access log (see
     [Whitelist & Access](07-configuration-and-whitelist.md#7-configuration-player-roles-and-the-whitelist)), within about 30 seconds.
     Turned-away messages are sent at most once a minute per server.
   - **Security risk found**: a new error on a server's [Security](05-overview.md#security-133) card, such
     as the whitelist off on a server reachable from the internet (once, until it changes).
   - **TPS under 15 for 5 minutes** (Java servers whose tick health the panel can read) and
     **Disk over 95 % full** (any disk holding servers, backups or panel data): at most once an
     hour per server or disk. Both are off until you tick them.
3. Click **Save notifications**, then **Send a test**.

Setting up a whole Discord for your community, with a private space per Minecraft server, is
explained step by step on the [Discord setup](guides/discord-community.md) page.

By default only crashes, failed backups and scheduled restarts are sent. A server that keeps
crashing sends one message every 5 minutes, not one per crash.

Crash, start and stop messages come straight from systemd, so they arrive even while the panel
is stopped. The webhook URL lets anyone post in your channel, so the panel stores it readable
only by root and never shows it again. Paste a new one to replace it, or **Remove webhook**.

Other services receive a JSON POST with the fields `text`, `event`, `server`, `panel`,
`message` and `time`.

## Backup storage

Where the [off-site copies](09-backups.md#off-site-copies-ssh-or-s3-storage) of this machine's backups go.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/backup-storage.png"><img src="images/backup-storage.png" alt="Backup storage settings"></picture>

Click **Add storage** and choose:

- **SSH server (rsync)**: the **Host**, **Port**, **User** and **Folder** (relative to that
  user's home unless it starts with `/`). Open **This panel's SSH key** and add the line shown to
  `~/.ssh/authorized_keys` of that user on the SSH server. That machine needs `rsync` (`sudo apt
  install rsync`). The panel records the server's host key on the first connection, as `ssh`
  does, and refuses to send anything if it changes later; if that machine was reinstalled, click
  **Forget host key** and **Test** again.
- **S3-compatible**: the **Endpoint** (for example `https://s3.eu-central-003.backblazeb2.com`,
  `https://<account>.r2.cloudflarestorage.com` or `http://192.168.1.30:9000` for MinIO), the
  **Bucket**, an optional **Folder in the bucket**, the **Region** (`auto` for Cloudflare R2) and
  an **Access key** and **Secret key** that can read, write, list and delete in that bucket. Leave
  **Path-style addresses** ticked unless your provider needs bucket names in the host name.
  The secret is stored on this machine readable only by root and never shown again; leave it
  empty when editing to keep it.

For both:

- **Scheduled copies to keep**: empty keeps as many as each server keeps here. **Delete copies
  after (days)**: empty never deletes by age. Manual copies stay until you delete them.
- **Copy every server's backups** (the default), or leave it off and tick the storage on each
  server's **Backups** tab.
- **Test** writes a small file, lists it and deletes it, and says which step failed.
- **Remove** stops copying there. The copies already there stay; delete them on the storage if
  you want them gone.

Each machine in a cluster copies its own servers' backups: add the storage on each node's own
panel (the master can't change a node's settings).

**Sign-in**:

- **Always required (recommended)**.
- **Not required on the local network**: devices on the private networks you list can manage
  servers without signing in. Things to know:
  - they get the *User* role, so users, settings and uninstalling servers still need an
    admin sign-in;
  - it never applies to requests coming through a reverse proxy;
  - everyone on those networks gets in, including guests on your Wi-Fi.

**Require two-factor for admins** (off by default): an admin without
[two-factor sign-in](02-sign-in.md#two-factor-sign-in) is sent to set it up right after signing in, and
can't do anything else until they have. Set it up for your own account first; the panel won't
turn this on before you do. While it's on, admins can't turn their own two-factor off (another
admin or `reset-2fa` can reset it). Users (not admins) can still choose.

**One-click sign-in from the Start menu** (Windows panels, from 1.38.8, on by default):
**RedstonePanel** in the PC's Start menu opens the panel signed in as the Windows account that
clicked it, if that account may use the panel; two-factor is still asked. Turn it off if other
people use that PC with an administrator account. See
[One click from the Start menu](02-sign-in.md#one-click-from-the-start-menu-windows).

Trusted-network access is unchanged by two-factor: it never gives admin rights. Cluster nodes
don't use it either: the master reaches them with its node token, not a person's sign-in.

If a change locks you out, run `sudo redstonepanel reset-security` on the machine (see
[Troubleshooting](20-troubleshooting.md#20-troubleshooting)).

**Don't forward port 8080 to the internet.** For remote access use a VPN (WireGuard,
Tailscale), or a reverse proxy with a real certificate as described in the
[README](../../README.md#exposing-the-panel-to-the-internet).

## Servers folder

Where new servers are made. Out of the box that is `/opt`, on the system disk. If your room is
on a second drive or another partition, type the full path of a folder there, for example
`/srv/minecraft` or `/mnt/disk2/minecraft`, and click **Save folder**. The panel makes the
folder if it isn't there and shows how much space is free on that disk. Leave the box empty to
go back to `/opt`.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/servers-folder.png"><img src="images/servers-folder.png" alt="The Servers folder section of Panel Settings"></picture>

- **New servers go there**: ones you create, import, restore from backup storage, install from
  a modpack or move in from another cluster member.
- **Servers you already have stay where they are** and keep working. The section lists any
  other folder that still has servers in it.
- The panel says no, with the reason, to a folder it can't use: a system folder, the top
  folder of a disk such as `/mnt` (give a folder of its own inside it), a name with spaces, a
  disk mounted read-only or `noexec`, or a folder the `minecraft` account can't get into.
- In a cluster, each machine has its own servers folder, set in that machine's own panel.

## API tokens

For scripts and bots: a Discord bot that starts a server when someone asks, a script that makes
a backup before you change something, a page that shows who is online. Each token may do only
what you tick, on the servers you choose, in the same way as a
[helper's permissions](16-users.md#what-a-helper-may-do). A token is never an admin: it can't manage
users or panel settings, create or delete servers, open the terminal or change a password.

1. In **Panel Settings → API tokens**, open **New token**.
2. Give it a name you'll recognise later (it shows in the log), choose **Every server** (including
   ones made later) or **Only these**, tick what it may do, and pick when it expires (never, in
   30 or 90 days, or in a year).
3. Click **Make token** and copy it straight away. It is shown only once; the panel keeps only a
   fingerprint of it.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/api-tokens.png"><img src="images/api-tokens.png" alt="API tokens in Panel Settings: a new token shown once, two tokens and the New token form"></picture>

A script sends it in a header:

```bash
curl -H "Authorization: Bearer rpa_..." https://panel.example:8443/api/servers
curl -H "Authorization: Bearer rpa_..." -H "Content-Type: application/json"      -d '{"action":"restart"}' https://panel.example:8443/api/servers/minecraft-survival/action
```

Every route is described at `/docs` on your panel. Add `-k` while the panel's certificate is
self-signed. The list shows when each token was last used and from where. **Revoke** stops a
token at once. Everything a token changes is in the panel log as `token:NAME`. Wrong tokens count
towards the sign-in limit (5 in 10 minutes from one address).

From a prompt: `sudo redstonepanel token list`, `sudo redstonepanel token create "Discord bot"
--perms view,power --servers minecraft-survival --days 90`, and `sudo redstonepanel token
revoke "Discord bot"`.

## Discord /start

Let people in your Discord start a server, or wake it from [Sleep Mode](08-maintenance.md#sleep-mode), by typing
`/start` in a channel. The panel itself is the bot: it connects out to Discord, so there is no
port to forward and no website to publish, and it works the same on Linux and Windows. It only
ever starts servers, and only the ones you choose; nobody can stop or change anything from
Discord.

**Make the bot (once, about five minutes):**

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and choose
   **New Application**. Its name is the bot's name in your Discord.
2. Under **Installation**, set **Install Link** to **None**. Under **Bot**, turn **Public Bot**
   off, so only you can add it to a Discord server.
3. Still under **Bot**, choose **Reset Token** and copy the token. No privileged intents are
   needed.

**Connect it to the panel:**

1. In **Panel Settings → Discord**, paste the token into **Bot token**, tick **Answer /start in
   Discord** and click **Save Discord settings**. After a few seconds it says **Connected as**
   your bot's name.
2. Click **Add the bot to your Discord server ↗**, pick your Discord server and click
   **Authorize**. It asks for no permissions: it only answers its own command.
3. Back in the panel, click **Refresh**, tick your Discord server under **Answer in these Discord
   servers** and save. The bot answers nowhere until you tick a Discord server.
4. Choose who may use it (everyone in those Discord servers, or only people with the roles you
   tick; the Discord server's owner and people with Administrator there always may) and which
   servers it may start (every server, including later ones, or only some).

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-settings.png"><img src="images/discord-settings.png" alt="The Discord section of Panel Settings: connected as Redstone Bot, one Discord server ticked, only the Players role may use it, every server"></picture>

**Using it:** type `/start` and pick the server from the list Discord shows (only the servers
you allowed are listed). The bot answers in the channel, "Starting survival for Steve", and
edits that message to "survival is online. Join at play.example.com" as soon as the server
answers (it gives up after 5 minutes and says so). A server that's already online gets its
address back; with only one server allowed, `/start` on its own starts it. The address is the
one on the server's [join page](03-the-dashboard.md#join-pages), or the public address on the Port forwarding page.

**Limits:** a server is started at most once every 2 minutes from Discord, and each person may
ask 5 times an hour. Discord's own **Server Settings → Integrations → your bot** can also limit
`/start` to some channels or roles. Everything is in the panel log as
`[DISCORD] discord:NAME (Discord user id) started survival from Discord (your Discord server)`.

**In a cluster**, set it up on the master: it can start servers on every node. A node can have a
bot of its own, but needs a different bot token (one token is one connection).

**If it doesn't connect:** "Discord refused the bot token" means the token was reset or copied
wrongly: reset it again and paste the new one. The panel needs to reach `discord.com` and
`gateway.discord.gg` on port 443. **Remove the bot token** turns it off and forgets the token.

## Sign in with Discord *(1.28)*

Put a **Sign in with Discord** button on the panel's sign-in page and, if you like, on
[join pages](03-the-dashboard.md#who-can-see-a-join-page-128). It is optional: nothing changes until you set it up.

- **Admins and helpers** link their own account: **👤 Account → Discord → Link Discord**. After
  that, **Sign in with Discord** signs them in as that account, and their two-factor sign-in
  still asks for its code. **Unlink Discord** undoes it.
- **People without a panel account** can sign in on their Discord roles. Each row under **What
  roles give on this panel** names a role (or anyone in your Discord server), the servers and what
  it may do there, with the same ticks as the [Users](16-users.md#what-a-helper-may-do) page. Rows add up.
  A role never makes anyone a panel admin; leave the table empty to allow only linked accounts.

**Set it up (about five minutes):**

1. In the [Discord Developer Portal](https://discord.com/developers/applications), open your
   application. The [/start bot's](#discord-start) application is fine; a **New Application**
   works too.
2. Under **OAuth2**, copy the **Client ID** and the **Client Secret** (**Reset Secret**) into
   **Panel Settings → Sign in with Discord**.
3. Still under **OAuth2**, **Add Redirect** for each address the panel shows under **How to set
   it up** (one for the panel, one for join pages) and **Save Changes**.
4. Check **The address you open the panel at** (Discord sends people back there). With a panel
   name on the Cloudflare Tunnel card it's set there and shown here with a link. **The join pages
   address** is shown for reference with a link to where it's set: **Join pages** (Address players
   open), the **Cloudflare Tunnel** card, or Port forwarding with the join port. *(1.33.1)*
5. Pick **Your Discord server** (its roles count), add role rows if you want them, tick **Show
   Sign in with Discord on the sign-in page** and **Save sign-in settings**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-signin-settings.png"><img src="images/discord-signin-settings.png" alt="Sign in with Discord in Panel Settings: client ID, redirect addresses, the Discord server, a Players and a Moderators role row, and the Discord accounts that signed in"></picture>

The panel only asks Discord who someone is and which roles they have in your Discord server. It
reads them once at sign-in and throws Discord's token away. When the /start bot is in your
Discord server, roles are checked again every 10 minutes, so someone who leaves or loses a role
loses access within 10 minutes; without it, roles count until the sign-in ends (12 hours).
**Only Discord accounts with two-factor on** refuses role sign-ins from Discord accounts without
it.

Everyone who signed in with Discord is listed under **Discord accounts that signed in**.
**Block** signs one out of the panel and join pages at once and keeps them out until you unblock
them. Role sign-ins have no password to change. Sign-ins are in the
panel log as `discord:NAME (Discord user id)`.

**In a cluster**, each panel has its own sign-in settings and accounts, like its Users page.
The panel needs to reach `discord.com` on port 443.

## Whitelist by Discord *(1.28)*

Players link their Minecraft name in your Discord server and the panel puts it on the whitelist
(Bedrock: allowlist) of each server they may play on. When they lose the role, leave your
Discord or are [blocked](#sign-in-with-discord-128), the panel takes the name off again. Names you add
yourself on the [Whitelist & Access tab](07-configuration-and-whitelist.md#7-configuration-player-roles-and-the-whitelist) are never touched; the panel only removes names it
added.

**How players link their name:** a **Link your Minecraft name** button that the panel posts in
a channel (it opens a small form for the Java name and, for Bedrock, the Xbox gamertag), or
`/minecraft java:Steve` anywhere in your Discord. Java names are checked with Mojang. A name can
belong to only one Discord account. The answer tells them which servers they can play on now and
shows **Ask to join** buttons for servers that need a moderator.

**Who may play on each server.** Each server has one choice, and **Every server** is the default
for servers without their own:

| Choice | Who gets on the whitelist |
|---|---|
| **Off** | Nobody: Discord never touches this server's whitelist (the default) |
| **Anyone in our Discord** | Everyone in your Discord server who linked a name |
| **These roles** | People with one of the roles you tick, for example **Peaceful** on one server and **Anarchy** on another |
| **Moderator approval** | People a moderator approved for this server; roles you tick can skip that |

**Is a role enough?** For a group of friends, yes: the right role lets someone play. For a public
invite (say, on Reddit), choose **No: a moderator approves each new person once**. Their request
then appears in your moderators' channel with **Approve** and **Deny** buttons (and in Panel
Settings), and after approval their roles decide as above. **Approving someone also gives them** a
role (for example **Member**) and can take one away (for example **Applicant**).

**Invites.** The panel tells which [invite link](#invite-links-136) each new member used. People who
join through an **Auto member** link (the one you give friends) don't need approving, because the link
gives them their roles straight away. People who join through an **Approve by hand** link, or whose
link can't be told apart, wait as **Applicants** until a moderator approves them. Approval links
take only Discord accounts of a minimum age (30 days by default), which stops brand-new throwaway
accounts. Discord's own **Onboarding** questions can still hand out roles, but they can't ask for a
Minecraft name; that's what the button is for.

**Set it up:**

1. Set up the [Discord /start](#discord-start) bot in your Discord server (Whitelist by Discord
   uses the same bot).
2. Recommended: in the [Discord Developer Portal](https://discord.com/developers/applications),
   under **Bot**, turn on **Server Members Intent**, and tick **Server Members Intent is on** in
   the panel. The panel then hears role changes, joins and leaves at once; without it, it reads
   linked people's roles every 5 minutes.
3. In **Panel Settings → Whitelist by Discord**, choose who may play on each server and whether a
   role is enough. Since 1.36 your moderators, their channel and what **Approve** gives are set once
   under **Discord access → Applicants**. Tick **Turn on Whitelist by Discord** and
   **Save whitelist settings**. Since 1.32.1 the panel turns on the whitelist (Bedrock: allowlist)
   of each server it covers, once, with the server's ops and everyone who played in the last 7
   days added first, so nobody you know is locked out. If you turn a list off again by hand, it
   stays off (the server's Security card says so from 1.33).
4. Add the bot again with the link under **How to set it up**: it now needs to see and send
   messages, **Manage Server** (to tell invites apart) and **Manage Roles** (to give roles). In
   Discord's **Server Settings → Roles**, drag the bot's role above the roles it gives.
5. Pick a channel new members see and press **Post the button**. Pin the message.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-whitelist.png"><img src="images/discord-whitelist.png" alt="Whitelist by Discord in Panel Settings: a choice per server, a moderator approves each new person, a note that moderators and invites live under Discord access, a request waiting and the linked accounts"></picture>

**Linked accounts** lists everyone who linked a name, their servers and whether they're
approved. **Exceptions for this person** can always allow them on a server, or keep them off one,
whatever their roles say. **Forget** takes their names off the whitelists the panel added them to.
Every link, request, approval and whitelist change is in the panel log as `[DISCORD]`.

**In a cluster**, set it up on the master: it keeps the whitelists of servers on its nodes too.
The panel needs to reach `discord.com` on port 443.


## Discord access and the server list *(1.32)*

**Discord access** (Panel Settings → **Discord**) decides which Discord roles open each server,
with or without join pages. Three kinds of role, which you can mix:

| Role | Opens | Example |
|---|---|---|
| **Member** | Every server (with **Member opens every server**), or the servers whose **Member opens it** is ticked | Everyone who joined through your community invite |
| A **group** role | The servers you tick for that group | **Ages 10-16** opens two survival servers and a creative one; **Adults** opens anarchy |
| A **server's own role** | That server only | **minecraft-java**, for a friend invited to play on the Java server |

A server is open to every role that applies. Pick each role from the list, or press **Make it**
(the panel makes a plain role with no Discord permissions). **Make invite** makes an **Auto member**
[invite link](#invite-links-136) that gives the role and never expires, so a person who joins through the Java server's invite gets
**minecraft-java** straight away. The panel never knows anyone's age: you and your moderators give
the roles, or the invites do.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-access.png"><img src="images/discord-access.png" alt="Discord access: a new member waiting with their answers, the Member role with its invite link, an Ages 10-16 group, each server's own role, and the invite links with the Applicants settings"></picture>

What follows from it:

- **Whitelist by Discord** uses the same roles for these servers (**These roles**, or **A moderator
  approves each player**).
- **The server list** gives each server a channel only those roles can open.
- A **join page** set to **Same as Discord access** lets the same roles see it and press Start, and
  shows the server's own invite as **Join our Discord**.

**The server list in Discord.** Tick **Keep a server list in Discord** and the bot posts one
message per server: its name, edition and version, whether it's online (and how many are playing),
the address, a **Join page** link and **Start** and **Register** buttons. When something changes the
bot edits the message, so nobody gets a notification. Each server goes in a channel only the people
who may see it can open:

- servers set up under Discord access get a channel of their own (**#minecraft-java**), in a
  category named after their group (**Ages 10-16**) when they're in exactly one;
- other servers come from join pages with **Show in Discord's server list** ticked: pages anyone may
  see go in **#servers**, pages for some Discord roles in a channel only those roles can open;
- a page only panel accounts can see isn't listed.

Members can read these channels but not post in them. You can rename or move the channels in
Discord, or choose **Use an existing channel instead** for one; with **Post in a channel I
choose** there's one channel and only servers everyone may see. **Tidy up now** posts the whole list
again in order. Turning the list off removes its messages and, if you tick it, the channels it made;
it never deletes anything it didn't post or make.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-list.png"><img src="images/discord-list.png" alt="Server list in Discord: the panel makes the channels, shows the address, players and a Start button, with a channel per server and the roles that open it"></picture>

**Start and Stop** check the person who pressed them: their roles must open the server (or give
Start on its join page). Starts share `/start`'s limits. **Stop** appears only in a channel where
every reader may stop the server.

**Register** (with Whitelist by Discord on): a player types their Java name, or their Bedrock
gamertag on a Bedrock server, and is whitelisted on that server if their roles allow it. One name
per Discord account per server, and it can be a different name on each server. Registering again
replaces the name on that server only; **Leave this server** takes it off. A name linked with
`/minecraft` or the 1.28 button still counts on servers where they haven't registered one of their
own. **`/servers`** answers privately with the servers that person may see.

The bot needs **Manage Channels**, **Manage Roles** and **Create Invite** for this: use **add the bot
again** in the card, and in Discord's **Server Settings → Roles** drag the bot's role above the
roles it gives (the card warns when it isn't).

## Invite links *(1.36)*

Under **Discord access**, **Invite links** lists every Discord invite the panel manages. Each has a
type that says what happens to people who join through it (the bot tells which link each new member
used):

| Type | What happens |
|---|---|
| **Auto member** | Gets the link's roles (for example **Member**, or **minecraft-java**) straight away. For people you know. |
| **Approve by hand** | Gets only the **Applicant** role, and waits until a moderator approves. For public invites. |
| **Onboarding + approve** | Goes through Discord's own Onboarding and rules first, then waits for a moderator. |
| **Join only** | Nothing is added; you give roles yourself. |

Under each link, and in every list where you pick one (a join page's Discord buttons, the Community
page's invite, **Send invite**), a line says which role it gives and when: for example *gives Member
right away*, or *2 questions, Applicant until a moderator approves, then Member*. *(1.38.8)*

**Make invite** on a role row makes an Auto member link; the **Applicants** row makes approval
links. **Remake** replaces a link's code (the old one stops working), and deleting a link deletes the
invite in Discord.

**Applicants.** Before a public link: **Make an Applicant role** (in Discord, let it see only your
welcome channel), pick what **Approve** gives and takes away, your moderators and their channel, then
**Post the button**. Approval links take only Discord accounts at least 30 days old by default (a
moderator can still let a newer one in), and joins the panel can't place wait for a moderator too.

**Apply to join.** An approval link can ask up to five written questions. A new approval link starts
with suggested questions (Minecraft name, how they heard of you, why they want to join, whether
they read the rules); change them, then **Save these as my default for new links** so every new link
starts with yours. **Use the suggested questions** brings the built-in ones back. *(1.38.8)* People answer with the
**Apply to join** button in Discord, or on a join page signed in with Discord, even before they
join. Each request goes to the moderators' channel with **Approve**, **Deny** and **Talk to them**
(a private thread), and shows in the panel. One application per Discord account: answers are final,
and leaving and joining again changes nothing. A denied person stays denied until a moderator
presses **Let them apply again**, or the link's wait passes; their Minecraft name is flagged if
another account links it. A Deny can also kick (the bot needs **Kick Members**).

**Looking after it.** Requests waiting more than 4 hours show under **Needs attention** and can send
the **New Discord member waiting** webhook alert. Each person has **Undo approval** and **Forget**
(answers or everything). **Members without the Member role** lists people from before, to give Member
or ask to apply one by one. The panel never changes people already in your Discord on its own.

**Join pages.** Each page can show **Our Discord server** and **This server's channel**, each
picking one of your invite links (grouped by what they do) or a custom link. Visitors signed in with
Discord who are already in your Discord go straight to the channel; applicants see where their
request stands.

**Send invite.** On Panel Settings → **Join pages**, and on each server's **Whitelist & Access** tab
(also for accounts with the server's **Players** permission), **Send invite** writes an invite
from a message you can change (per server, or for the whole panel) and opens it in your own email
app, sends it as a Discord message, or copies it. An Auto member link goes out as a personal copy
that works once, for 7 days.

Invite links need **Server Members Intent** (Discord Developer Portal → your application → **Bot**
→ **Privileged Gateway Intents**), and the bot needs **Create Invite**: use **add the bot again** in
the card. If an intent is off, the bot leaves it out and says so on its card instead of reconnecting.

## Minecraft chat in Discord *(1.34)*

The panel's bot can carry a server's chat into Discord, and Discord messages back into the game,
without a plugin or mod. Under Panel Settings → **Discord** → **Minecraft chat in Discord**, choose
for **Every server**, or for one server with **Its own**:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-chat.png"><img src="images/discord-chat.png" alt="Minecraft chat in Discord: Every server one way, a Java server both ways in its own channel, a Bedrock server with a separate chat channel"></picture>

| Setting | What it does |
|---|---|
| **Off** | Nothing (the default). |
| **Minecraft to Discord** | Chat goes to the server's channel, including what you send from Live Chat in the panel (under the server's name). People there read it but can't write. |
| **Both ways** | People who can read the channel can also write there; it shows in game as **[Discord] Name: text**. |
| **Channel** | **The panel makes one**: the server's own channel, the one the [server list](#discord-access-and-the-server-list-132) already made for it (**#minecraft-java**), or one the panel makes with that name when the list has none. Or pick an existing channel. A channel picked under Every server is shared, and each line starts with the server's name. |
| **Chat in a separate channel** | Off by default. Puts chat in a channel of its own (**#minecraft-java-chat**) and leaves the server's channel read only. |
| **Joins and leaves**, **Starts and stops** | Also post *Steve joined*, *Server started* and so on. |
| **Only people who linked a Minecraft name may talk** | Both ways: only people who linked a name with Whitelist by Discord (`/minecraft` or **Register**). Others get a 🔗 reaction. |

A message that doesn't reach the game gets a reaction and, since 1.34.3, a short reply saying why
(an unlinked name, or a server that isn't running), at most once every 10 minutes for each person.
On a cluster node, the chat card says the setting lives on the master's card.

On a cluster, channel names start with the machine the server runs on (**#vader-minecraft-bedrock**,
**#captain-minecraft-java**), so servers with the same name on different machines can be told apart.
So each server has one channel in Discord: its status message from the server list at the top,
and its chat below. The channel can be read by the roles that open the server under **Discord
access** (else everyone in your Discord). Turning a server's chat off keeps the channel and its
history, but nobody can write there any more.

- **Java** chat is read from the server's log and Discord messages are sent with RCON. If RCON isn't
  set up yet, send one message from **Live Chat** first: the panel sets it up there (that restarts
  the server once); the chat bridge never restarts a server.
- **Bedrock** needs the chat relay pack, because Bedrock doesn't write chat to its log: Live Chat →
  **Set up chat**, then restart. It also turns on `content-log-console-output-enabled` in
  `server.properties`, which Bedrock needs before the pack's chat lines reach its log, and the chat
  card warns when a bridged Bedrock server has no pack yet.
- **Both ways** needs **Message Content Intent**: in the Discord Developer Portal, your application
  → **Bot** → turn it on, then save the card again. Without it chat still goes from Minecraft to
  Discord, and the card says so.
- The bot needs **Manage Channels** and **Add Reactions**: use **add the bot again** in the card.

Mentions never ping anyone, links don't unfurl, and nothing typed in Discord can become a command:
the text is always data inside a `tellraw`. Lines are sent together at most every 1.5 seconds per
channel; a flood is cut short with *…and 12 more lines (see Live Chat)*. From Discord, each person
may send one message every 2 seconds and a channel 20 in 10 seconds (⏳). A stopped or sleeping
server gets 💤 instead. Chat itself is never stored or logged by the panel. On a cluster the
master's bot handles every node's servers.

## Commands from Discord *(1.35)*

`/mc` lets chosen people change a server from Discord without the panel: a game rule, the
difficulty, the time or weather, a player's game mode, kick, the whitelist, and op if you allow it.
There's no free-text console: each value is picked from a list or checked, and the panel builds the
command. Panel Settings → **Discord** → **Commands from Discord**.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/discord-commands.png"><img src="images/discord-commands.png" alt="Commands from Discord in Panel Settings: Every server with the world and player commands ticked and op off, creative-lab with its own list (keepInventory and mobGriefing, Creative allowed), a Moderators role row and an audit channel"></picture>

**Which server.** In a server's own channel (its chat channel, or the one the server list made for it) leave **server** empty: `/mc` runs on that channel's server, the list offers only that server, and naming another one is refused. In the general or an admin channel, or one shared by several servers, you pick the server.

**Which commands each server allows.** The **Every server** row holds the defaults; any server can
have **Its own**:

- **Commands from Discord** on or off (off until you turn it on).
- A tick per command. World (`gamerule`, `difficulty`, `time`, `weather`) and Players
  (`gamemode`, `kick`, `whitelist`) are ticked; `op` and `deop` aren't.
- **Game rules allowed**: empty for all, or a list such as `keepInventory, mobGriefing` for an event
  server (old and new names both match, so `keep_inventory` counts too).
- **Game modes**: Survival and Adventure are ticked; tick Creative and Spectator on a creative
  server.
- **Allow op from Discord** (off).

**Who may run them.** Both have to agree: the server allows the command, and the person may run it.

| Who | World | Players | Ops |
|---|---|---|---|
| Discord linked to a panel account with **Console & chat** on the server | ✓ | | |
| … with **Players** | | ✓ (and Creative) | |
| … a panel admin | ✓ | ✓ | ✓ where op is allowed |
| A **Discord role** row you add (every server or chosen ones) | if ticked | if ticked | if ticked, where op is allowed |
| Roles that give permissions under **Sign in with Discord** | like a panel account | like a panel account | never |
| Discord server admins, with none of the above | nothing | nothing | nothing |

**Op is everything in game**, so besides **Allow op** and an Ops grant: the person presses
**Confirm** within a minute, nobody can op the Minecraft name linked to their own Discord (unless
they're a panel admin), and a server with `online-mode=false` refuses it. At most 3 op changes an
hour per person. Bedrock's **visitor** role isn't offered: Bedrock reads it only at start, so set it
on the server's Players tab.

Answers are private. Each person can run 10 commands a minute, each server takes 30. A stopped
server answers that it isn't running. Every command, run or refused, is written to the panel's log
(`discord:NAME (id) ran gamemode adventure Steve on minecraft-java`), and to an **audit channel**
if you pick one. Java servers need RCON, which Live Chat sets up the first time you send a message.

---

[← Guide home](README.md) · [‹ 16. Users](16-users.md) · [18. Clusters ›](18-clusters.md)
