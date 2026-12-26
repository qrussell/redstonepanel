# Invite links in Discord access: one place for every way into your Discord

Status: **released in 1.36.0 (4 Dec 2026)**; plan written up and decided 2 Dec 2026. As built, Send invite is on Panel Settings → Join pages (admins), route `POST /api/settings/discord-access/send-invite`, not the per-server route below · Slot **1.36** (after 1.34 chat in Discord and 1.35 commands
from Discord) · Written 2 Dec 2026 · Free core (Discord is core, like 1.27 to 1.35)

Asked for by Quentin on 2 Dec 2026, after testing the 1.35 commands:

> I want to add a discord server invite link that goes to the discord server instead of the
> minecraft channel ... I need to have the option to invite people to the discord server and
> assign a role.

> If I post a link to the join page on reddit, I want to approve users that join the discord
> server. I also might post the same link into the reddit for users to join the discord, and they
> would need to go through the onboarding process to determine if they are a good fit for the
> discord server. And others might get a private invite where they are already vetted or a friend
> that automatically gets the member role.

> Now there is a link in each minecraft server join page ... Can that change to point to the link
> setting in the discord settings? Like a dropdown with the description of the type of link? For a
> small private server, the join page will only be seen by referrals and the auto member may be
> used on the join page. A post on reddit might be the onboarding link or the public, needs
> approval link. But any link should be selectable for the join page.

## The problem today

Invites are set in three places that don't know about each other:

1. **Each join page** has a typed **Discord invite link** (1.28). Whatever is typed is shown as
   **Join our Discord**; the panel doesn't know what joining through it does.
2. **Whitelist by Discord → Invites** (1.28) lists the Discord server's invites and marks each
   **Trusted** or **Needs approval**, optionally giving a role. But "needs approval" only means
   "needs approval *for the whitelist*": the person is in the Discord with full access meanwhile.
3. **Discord access** (1.32) makes a never-expiring trusted invite per role, which a join page set
   to **Same as Discord access** shows.

So an admin can't say "this link is for Reddit: new people wait in a lobby until a moderator lets
them in", and can't see from a join page what its invite does.

## The idea: invite links, each with a type

**Invite links live inside Discord access** (Panel Settings → Discord → Discord access, 1.32), not in
a new card. Quentin, 2 Dec 2026: "The Discord access section in settings allows for creating the
various links." Discord access already decides which roles open which servers (Member, groups, a
role per server) and already has a **Make invite** button on each role; this plan grows that into
the one place for invites, so there is no second copy of the same setting (the lesson of 1.33.1's
three join addresses).

How it fits into Discord access:
- **Each role row keeps its invites** where **Make invite** is today: the Member row lists its
  Member links, each group row its group's links, each server row its server channel links, with
  **Add link** (Auto member is the default there) and each link's uses, expiry and **Copy**.
- **A new Applicants row** next to Member (Quentin, 2 Dec 2026: "Can you add an applicant role and a
  make invite button?"): the **Applicant** role (pick or **Make an Applicant role**), the same
  **Make invite** button as the other rows (it makes an Approve by hand link; the type can be
  switched to Onboarding + approve), what **Approve** gives (default Member) and takes away,
  **Deny does**, and the applicant links with their **Apply to join** questions.
- **Other invites** at the bottom: Join only links and invites made in Discord by hand, with
  **Manage this one**, the "joins the panel can't place" choice, and **Invite message** templates.
- **New members waiting** (the approval queue) shows at the top of Discord access when someone is
  waiting.
- **Whitelist by Discord's Invites table goes away**; its rows move here (migration below). The
  whitelist keeps only whitelist things (per-server choice, moderators, link button) and points
  to Discord access for invites.

Each link has a name the admin picks (Reddit, Friends, Club), a **type**, and a few settings. The
panel's bot tells which invite each new member used (it already does this for 1.28) and does what
that link's type says.

| Type | What happens to someone who joins | Fits |
| --- | --- | --- |
| **Auto member** | Gets the link's role (for example **Member**) straight away and counts as approved. | Friends, vetted people, a small private server whose join page only referrals see. |
| **Approve by hand** | Gets an **Applicant** role that only opens your welcome channel. A moderator presses **Approve** (gives Member, takes Applicant away) or **Deny**. | A public post where you want to look at each person. |
| **Onboarding + approve** | Goes through Discord's own Onboarding and rules screen first (and the panel's optional **Apply to join** questions, see below). Only then do they show up for approval, with their answers next to their name. | A public post where you want to judge fit, not just a name. |
| **Join only** | Nothing extra: Discord's own settings and Onboarding decide. | A community-wide invite, and old links the panel adopts as they are. |

Any link can be picked on any join page (below). One person, one approval: approving someone here
also counts as the "approved" of Whitelist by Discord, so they don't need approving twice.

### Settings for each link

- **Name** (shown in the panel and on join page dropdowns) and an optional **note for visitors**,
  shown on the join page under **Join our Discord** (for example "A moderator lets new people in,
  usually within a day").
- **Lands in:** the channel the invite opens (Discord invites point at a channel). Pick #welcome or
  #rules for a community link, or a server's own channel as today.
- **Gives** (Auto member) / **Approve gives** (the two approval types): one or more roles, default
  the Discord access **Member** role when there is one. **Approve also takes away:** the Applicant
  role, plus any roles ticked.
- **Applicant role** (the two approval types): a role that only opens the welcome channel. Picked from
  the list or made by the panel (**Make an Applicant role**).
- **Deny does:** leave them as they are, **kick** (default; they can try again with a new invite),
  or **ban**.
- **Uses and expiry:** Discord itself allows at most 100 uses and an expiry of up to 7 days (or
  never). The panel adds its own **expires on** date for longer: on that day it deletes the invite in
  Discord. Friends' links default to 10 uses and 30 days; public links to no limit.
- **Accounts at least N days old** (Auto member; the 1.28 setting moves here, per link): a newer
  account is treated as **Approve by hand** on that link instead, never let in automatically.
- The row shows its URL with **Copy**, uses so far, what's left, when it expires, and which join
  pages show it.

Links are made by the panel (**Make invite** or **Add link** on a role row: it creates the invite in Discord with the
settings above) or **adopted**: invites made in Discord by hand are listed under **Other invites
in your Discord**, each with **Manage this one**.

**Joins the panel can't place** (the vanity URL, Server Discovery, a join while the panel was off,
two invites used in the same second, an invite not in the list): one setting, **Treat as Approve by
hand** (default) or **Join only**. Never as Auto member, the same rule as 1.28.

## What each type looks like, end to end

**Auto member** (a friend gets a private link, or a referrals-only join page shows it)
1. They join the Discord. The bot sees the invite, checks the account age, gives Member.
2. Member opens the channels and, through Discord access (1.32) and Whitelist by Discord (1.28),
   the servers. They press **Register** or **Link your Minecraft name** and can play.
3. Logged: `[DISCORD] discord:sam (123...) joined through Friends (Auto member) and got Member.`

**Approve by hand** (a Reddit post)
1. They join and get the **Applicant** role: they see #welcome only (the panel checks that, below).
2. The bot posts in the moderators' channel: "**quickfire314** joined through **Reddit**. Account
   12 days old. [Approve] [Deny]". The same request is in the panel under **New members waiting**.
3. **Approve** swaps Applicant for Member; the card is edited to "Approved by alex". From here it's the
   Auto member path. **Deny** does what the link says (kick by default).
4. Signed in with Discord on a join page, a pending visitor sees "You're waiting for a moderator"
   instead of a bare "you don't have access".

**Onboarding + approve** (a Reddit post where fit matters)
1. They join. Discord shows its Onboarding questions and rules screen (set up in Discord: Server
   Settings → Onboarding; needs a Community server). Until they finish, Discord itself keeps them
   from talking, and the panel does nothing.
2. When Discord says they finished (the member's *completed onboarding* flag, and *pending* off
   after the rules screen), the bot gives the Applicant role. If the link has **Apply to join** questions, the
   request waits for their answers (next section).
3. The request appears with their answers: the Onboarding options they picked (the panel reads the
   questions so it can show "Which servers? Survival, Creative" rather than role IDs) and the Apply
   to join answers. Approve and Deny as above.

## Apply to join: how it works

Discord's Onboarding questions are multiple choice only: they hand out roles and channels and
can't ask "Why do you want to join?" or "Which server did you play on before?". **Apply to join**
adds written questions, asked by the panel's bot or on the join page. It's a setting on the two
approval types (Approve by hand and Onboarding + approve), so each link can ask its own questions,
or none.

**Setting it up (Discord access → Applicants → a link → Apply to join)**
- Up to **5 questions** (Discord's limit for one form). Each has a label (up to 45 characters, a
  Discord limit), short answer or paragraph, required or optional, an optional hint inside the box,
  and a maximum length (up to 4000 characters, Discord's limit). Example for Reddit:
  1. *How did you find us?* (short, required)
  2. *How old are you?* (short, required)
  3. *Java or Bedrock, and your Minecraft name* (short, required)
  4. *What do you like to do in Minecraft?* (paragraph, required)
  5. *Anything else we should know?* (paragraph, optional)
- **Welcome channel:** where the bot posts the **Apply to join** message with its button (the
  channel the link lands in, by default). The panel posts it once and edits it when the questions
  change; **Post it again** puts it back if someone deletes it.
- **Talk to them** (optional): lets a moderator talk to the applicant, see step 5.

**What the applicant sees**
1. **On the join page, before Discord** (when the page uses this link and has Sign in with
   Discord on): the page shows **Apply to join** under **Join our Discord**. They sign in with
   Discord, answer the questions on the page (a normal web form, so long answers are easy on a
   phone), press **Send**, and the page says "Thanks. Now join our Discord; a moderator will let you
   in." The answers wait under their Discord account for up to 14 days.
2. **In Discord** (the usual path, or if they skipped the page): they join through the link and land
   in #welcome, the only channel the Applicant role can read. The bot's pinned message says "New here? Press
   **Apply to join** and answer a few questions. A moderator will let you in." Pressing it opens a
   Discord form with the same questions. **Send** answers privately (only they see it): "Thanks,
   your application is with the moderators."
3. Someone who already answered on the join page isn't asked again: joining matches them by their
   Discord account and the request goes straight to the moderators.
4. **Answers are final once sent.** The form says so before **Send** ("You can answer once. A
   moderator reads every answer."). While they wait, the join page (signed in with Discord) says
   "Your application is waiting for a moderator" and shows their answers read-only; the Discord
   button answers the same privately. There is no **Change answers**; a moderator can ask for more
   with **Talk to them**.

**What moderators see**
5. A card in the moderators' channel:
   > **quickfire314** applied through **Reddit (fit)** · account 2 years old · joined 10 minutes ago
   > First application (or: "Applied before: denied 3 Nov by alex, *spam answers*; left and rejoined twice")
   > Onboarding: Which servers? Survival · Do you play Java or Bedrock? Java
   > 1. How did you find us? *r/admincraft post*
   > 2. How old are you? *19* ... (all answers)
   > [Approve] [Deny] [Talk to them]

   **Talk to them** (when turned on) opens a private thread in #welcome with the applicant and the
   moderators in it, so a moderator can ask a follow-up question; the applicant can see a private
   thread they're added to even with the Applicant role. The same request is in the panel under **New members
   waiting** with the same answers and buttons.
6. Only people with the 1.28 **Moderators** roles (and panel admins) can press the buttons; the bot
   checks each press.

**What a decision does**
7. **Approve:** Applicant is taken away and the link's roles given (Member). The card becomes
   "Approved by alex" and the answers are folded away. The applicant gets a short message (in their
   private thread if there is one, else a direct message, which they may have turned off): "You're
   in! Link your Minecraft name in #welcome to play." Whitelist by Discord counts them as approved,
   so the Register and **Link your Minecraft name** buttons work straight away. If they typed a
   Minecraft name in an answer, the moderator can tick **Also link this name** on the panel's request.
8. **Deny:** an optional reason, which the bot sends them, then the link's **Deny does**: leave
   them as applicants, kick (default) or ban. Whatever it does, the denial stays on their Discord
   account (next section), so coming back doesn't give a fresh try.

**Waiting too long**
9. Nobody pressed **Apply to join** after 2 days: the bot reminds them once in #welcome (mentioning
   only them). After a setting's days (off by default) they can be kicked. Requests waiting longer
   than a few hours get the 1.28 reminder in the moderators' channel.
10. Someone who leaves the Discord before a decision: the request shows **Left**. If they come back,
    the same application (same answers) is picked up again; they aren't asked again.

**Privacy:** answers are only in the moderators' channel (the panel warns if @everyone can read it)
and the panel. After a decision the card in Discord keeps only the name, the link and who decided.
The panel keeps answers 90 days after a decision (a setting), and the decision record itself (who,
when, which link, approved or denied, the reason) as long as the person isn't **Forgotten** by an
admin, because that record is what stops retries.

### One try per Discord account: no retrying the questions

Quentin, 2 Dec 2026: "how someone can beat it by retrying the questions to get an automatic
approval, or a likely approval by hand ... the user would not easily be able to repeat the process
since their user will be logged for the first try."

- **Nothing is ever approved by its answers.** No answer, Onboarding pick or keyword lets anyone in
  on its own; a moderator always decides on approval links. So there is no "right answer" to find
  by trying again, and the form gives no hint of what a moderator wants.
- **One application per Discord account**, kept by the Discord user ID (which never changes, unlike
  the username). The first answers sent are the ones moderators see. Asking again (the bot's button,
  the join page, another approval link) shows "You've already applied" and the status.
- **Leaving and rejoining doesn't reset it.** Rejoining through any link finds the same record: a
  waiting application carries on, a denied person stays denied (and is given the Applicant role
  again, or kicked or banned, as the link's **Deny does** says), an approved one gets their roles
  back. Discord's own *rejoined* flag is shown on the card too.
- **Onboarding picks are kept from the first time.** Discord lets someone who leaves and rejoins go
  through Onboarding again and pick differently; the panel keeps the first picks next to any later
  ones, so a moderator sees "Onboarding: Do you play on our servers? No (first time), Yes (after
  rejoining)".
- **Denied means denied until a moderator says otherwise.** Each applicant link has **After a
  denial**: **Never again** (default), or **May apply again after N days** (for example 90). A
  moderator can always press **Let them apply again** on the person (in the panel and on the card),
  which keeps the old answers in the history.
- **History on every card:** earlier applications with their answers (while kept), decisions,
  reasons, who decided, joins and leaves, and other Discord accounts a moderator linked by hand as
  "same person".
- **A new Discord account is the one way round this**, and it's the same for any Discord bot or
  Discord's own Apply to join. The defences:
  - **Accounts at least N days old** on applicant links too (default **30 days** on links the panel
    makes for public posts): newer accounts are told "Your Discord account is too new to apply
    here" and logged; a moderator can still let one in.
  - The card shows the account's age first, and **New account** in red under 30 days.
  - **The same Minecraft name**: if an applicant's answers or later `/minecraft` link use a Java or
    Bedrock name already tied to a denied Discord account, the card and the panel say "This
    Minecraft name belongs to a denied applicant (quickfire314)". Java names are checked by UUID, so
    a renamed Java account still matches.
  - Discord's own **Verification level** (a verified email or phone) is recommended in the guide for
    public links; the panel shows the server's level next to applicant links.

**What Discord's own "Apply to join" is, and why the panel doesn't use it:** a Community server can
turn on Server Settings → Access → Apply to join. It asks written questions before anyone gets in,
but it applies to every invite, friends' links included, and bots can't read the answers or decide
on them. The guide mentions it for admins who want everything inside Discord and have no friends'
links.

**Join only**: nothing changes; the link is listed so join pages can pick it.

**Join only**: nothing changes; the link is listed so join pages can pick it.

## Join pages: one or two Discord buttons

Quentin, 2 Dec 2026: "Can the join page offer a configurable button that links to the discord server
or the minecraft server discord channel or both", picked from the panel's member, server channel
and applicant links, "or a custom link ... a fallback in case the admin doesn't fully understand they
can create links for member role, server roles, or applicant role in the panel."

A join page's settings get a **Discord buttons** box with two rows. Each is on or off on its own, so
a page shows none, either one, or both:

| Button | Default label (editable) | Takes visitors to |
| --- | --- | --- |
| **Discord server** | Join our Discord | The community: usually lands in #welcome or #rules. |
| **This server's channel** | Join #survival on Discord | This Minecraft server's own Discord channel (the 1.32 Discord access channel, or one picked). |

Each row has a dropdown of the panel's invite links, grouped by what they're for, and a typed link
at the end (Quentin, 2 Dec 2026). **Every option says in plain words what the link does**, built
from the link's settings (type, roles, landing channel, Apply to join, limits), so the admin never
has to remember what "Auto member" means:

```
Discord server button                        [on]   Label [ Join our Discord        ]
  [ Friends: gives Member right away, opens #welcome · 7 of 10 uses left              v ]
    Member links        Friends: gives Member right away, opens #welcome · 7 of 10 uses left
    Applicant links     Reddit: a moderator approves each person, opens #welcome
                        Reddit (fit): Discord's Onboarding and 5 questions, then a moderator approves
    Other links         Community: just joins the Discord, opens #rules
    Custom link...      Type any Discord link (the panel can't tell what it does)
    Make a link for...  Member · Applicants

This server's channel button                 [on]   Label [ Join #survival on Discord ]
  [ Survival: gives minecraft-survival right away, opens #survival                    v ]
    Server channel links  Survival: gives minecraft-survival right away, opens #survival
    Member links          Friends: gives Member right away (Member opens #survival)
    Applicant links       Reddit: a moderator approves each person, then Member opens #survival
    Custom link...        Type any Discord link
    Make a link for...    this server's role (minecraft-survival)
```

The descriptions come from a short list of phrases, one per setting:

| Setting | Words in the dropdown |
| --- | --- |
| Auto member | "gives ROLE right away" |
| Approve by hand | "a moderator approves each person" |
| Onboarding + approve | "Discord's Onboarding, then a moderator approves" |
| Apply to join questions | "N questions" (added before "then a moderator approves") |
| Join only | "just joins the Discord" |
| Lands in | "opens #channel" |
| Use limit / expiry | "7 of 10 uses left", "until 30 Dec" |
| Account age | "accounts 30+ days old" |
| Used up, expired or deleted | "no longer works" (shown greyed, can't be picked) |

The same description is shown on the link's row in Discord access and in the Send invite form.

**How the panel groups links** (from what each link gives, so the admin never sets a group):
- **Member links:** Auto member links that give the Discord access **Member** role (1.32) or another
  role that opens every server.
- **Server channel links:** Auto member links that give a role opening *this* server: its own role or
  a group's (1.32 Discord access), landing in its channel. Listed first on the channel button.
- **Applicant links:** Approve by hand and Onboarding + approve links.
- **Other links:** Join only links and anything else.
- **Custom link...** is the fallback: a text box for any Discord link, exactly as today's typed
  field. Typing a code the panel already manages snaps to that link.
- **Make a link for...** makes the missing link in one click with sensible settings (Member: Auto
  member, 10 uses, 30 days; Applicants: Approve by hand with an Applicant role; this server's role:
  Auto member landing in its channel), so an admin who hasn't found Discord access's invites still gets the
  right kind. This is the "doesn't fully understand" case handled without a custom link.

**What each visitor sees:**
- Not signed in, or not in the Discord yet: the buttons as set, each with the link's **note for
  visitors** under it ("A moderator lets new people in").
- Signed in with Discord and **already a member**: no invite is needed, so the buttons open the
  Discord server and the channel directly (`https://discord.com/channels/<guild>/<channel>`), and a
  Discord server button for someone already in it is hidden. A member who can't see the channel yet
  gets "You'll see #survival once you have the minecraft-survival role" instead.
- Applicant (waiting for approval): "Your application is waiting for a moderator" in place of both.
- With both buttons on the same applicant link, the page shows one button (no point joining twice).

- **Custom link...** details: when the typed code is another invite in your Discord, the panel
  offers **Manage this one** (it becomes a Join only link you can change). Anything else (another
  Discord server, a vanity URL) is kept as a **custom link**, shown to visitors as it is, and the
  settings say "The panel can't tell what joining through this link does."

- Every link is selectable on every page (Quentin: "any link should be selectable for the join
  page"). Each option says its type in words, so the choice explains itself.
- **Warnings, never blocks:** an Auto member link on a page **Anyone with the link** can see that
  is also listed (not on its random link) gets "Anyone who finds this page joins as Member". A link
  with a use limit or expiry on a page gets "This link runs out; the page will then show no invite".
- **Same as Discord access** pages keep working: their channel button defaults to the server's
  Discord access link, and the dropdown lets the admin pick another.
- **Migration:** a page's old typed invite becomes its **Discord server** button (or the channel
  button when the invite lands in the server's own channel), with the old label "Join our Discord".
- **When a link is used up, expires or is deleted in Discord**, the page shows no invite (never a
  different one silently), the link's row in Discord access says so, and a **Needs attention** item names the
  pages that lost their invite, with **Make a new one like it** (same type and settings, new code).
- Join pages of a cluster's node servers are served by the master (1.21.5), so they pick from the
  master's links. No new node routes.

## Send an invite from a server's page

Quentin, 2 Dec 2026: "In the server panel, send invite with a link to the join page, discord
onboarding page, or discord auto-member link, and an email address, or discord username, like when
a discord user is invited to the discord server."

A **Send invite** button on each server's page (next to its join page settings, and on the
Whitelist & Access tab) opens a small form:

- **What to send:** this server's **join page**, or any **invite link** (shown with its type, as in
  the dropdown). With a join page, the message also names the page's own Discord invite.
- **Who it's for:** a name for the greeting, and an **email address** typed here (it goes into the
  email app's To line), or a Discord member.
- **The message**, filled in from the template (below) and editable in the form before sending,
  with a preview. Changes made here are for this one invite; **Save as this server's template**
  keeps them.
- Three buttons: **Open in my email app**, **Copy message**, and **Send as a Discord message** (for
  people already in a Discord server the bot is in).

**Each send of an Auto member link makes its own personal invite**: a copy of the chosen link with
**1 use** and a 7-day expiry, so a forwarded email can't let a crowd in. The panel remembers who it
was for ("Friends, for Sam, by alex"), and when someone joins through it the log and
the moderators' channel say so. Approval links and join pages are sent as they are (the approval is
the gate). An unlisted join page is sent with its random link.

**Who may send:** panel admins, and accounts with the server's **Players** permission (1.18), which
already covers the whitelist. Limits: 20 sends an hour per account; every send is logged with who,
what and for whom.

### By email: your own email app, no email settings

Quentin, 2 Dec 2026: email settings in the panel go against how simple RedstonePanel is to set up,
so the panel never sends email itself.

- **Open in my email app** opens a `mailto:` link: the person's address (if typed), a subject
  ("You're invited to play on Survival") and the message already written. The admin's own email app
  (Outlook, Gmail in the browser if it's set to open mail links, Apple Mail, Thunderbird, a phone's
  mail app) opens a new email ready to send. Nothing to set up, and it comes from the admin's own
  address, so it doesn't land in spam.
- **Copy message** copies the same text, for WhatsApp, Signal, a text message or anything else.
- The email address isn't kept: it only goes into the `mailto:` link.

### The message is a template you can change

Quentin, 2 Dec 2026: "Is the message configurable?" Yes, at three levels, each falling back to the
one above:

1. **Built-in defaults**, one per kind of link (join page, Auto member, Approve by hand, Onboarding
   + approve, Join only), so the "what happens next" sentence fits the link.
2. **Panel-wide templates** under Discord access → Other invites → **Invite message**: subject and text for each kind.
   **Reset** brings the built-in one back.
3. **A server's own template** (optional) on its Send invite form, for example a different greeting
   for a family server.

The form always starts from the template and can be edited for one send.

**Placeholders** (typed as `{name}`; the form lists them with a button to insert each):

| Placeholder | Becomes |
| --- | --- |
| `{name}` | The name typed in **Who it's for** (left out with its comma if empty). |
| `{sender}` | The sender's display name (Discord name if linked, else panel account). |
| `{server}` | The Minecraft server's name as its join page shows it. |
| `{edition}` | Java or Bedrock. |
| `{version}` | The game version, for example 1.21.10. |
| `{address}` | How to connect: the address and port players use (the join page's **Address players open** for the game, or the tunnel's name), as the join page shows it. |
| `{join_page}` | The server's join page link (its random link when unlisted). |
| `{invite}` | The Discord invite link (a personal one-use copy for Auto member). |
| `{next_steps}` | The built-in sentence for the link's kind ("A moderator lets new people in after you answer a few questions."). |
| `{community}` | The Discord server's name. |

Default text for a join page:

```
Subject: You're invited to play on {server}

Hi {name},

{sender} invited you to play Minecraft ({edition} {version}) on {server}.

Server address: {address}
Everything you need to join: {join_page}

Join our Discord too: {invite}
{next_steps}
```

**The address in the message:** `{address}` is filled only when the join page shows the address to
anyone with the link. When the page hides it behind a sign-in (1.28 access rules) or the server is
on an Approve by hand link, the line is left out and `{join_page}` tells them where to find it once
let in, so a message can't hand out an address the page keeps private. The form says when a line
was left out and why. Lines whose placeholders come out empty are dropped.

**Limits:** text up to 1500 characters, so the whole `mailto:` link stays within what every email
app and browser accepts (about 2000 characters); the form counts as you type. Discord messages
have the same text. Templates are stored in `discord-invites.json` (`templates`, and per server
`server_templates`), changed by admins (server templates also by the server's **Players**
permission), and logged.

### By Discord

- **A bot can only message people who share a Discord server with it**, and only if they allow
  direct messages from that server's members. It can't look up an arbitrary Discord username, and it
  can't send friend requests or the "invite a friend" message Discord's own app sends. So
  **Discord member** lists people in the Discord servers the bot is in (searched by name), and is
  for people who are already there: for example sending a Member the link to a new server's join
  page, or an Auto member link for a second community.
- If the DM is refused (DMs closed), the panel says so and offers **Copy message** to send it
  yourself.
- **Someone not in your Discord yet** gets the invite through **Open in my email app** or **Copy
  message**. The form explains this when a typed name isn't found.

## Gaps found on review, and how the plan covers them

Quentin asked on 2 Dec 2026 whether there were gaps. These were found and are part of the plan:

1. **People already in the Discord when this is turned on.** They joined before any link had a
   type. Turning on an Applicant lobby must not lock them out: at turn-on, everyone already in the
   Discord is recorded as **Joined before invite links** and left as they are (never given
   Applicant). Discord access lists those without Member, with **Give Member** and **Ask to apply**
   per person or for all of them.
2. **Someone who joined through a Join only link and later wants to play.** The **Apply to join**
   button in #welcome works for anyone without the approved roles, not only people who came through
   an applicant link; which questions they get is a setting (**Questions for people who joined
   another way**, default the first applicant link's).
3. **Onboarding + approve when Onboarding is off in Discord.** Discord never sets the "finished
   Onboarding" flag then, so people would wait for ever. The panel reads whether Onboarding is on
   (`GET /guilds/{g}/onboarding`); when it's off, the link warns in Discord access and behaves as
   Approve by hand until it's turned on.
4. **Moderators who aren't watching Discord.** A waiting applicant also raises a **Needs attention**
   item after a few hours and a `member_waiting` webhook (1.8 webhooks), so the panel's alerts reach
   whoever looks after the panel.
5. **Approved by mistake.** **Undo approval** on the person (panel and the card's history) takes the
   roles back, gives Applicant again, and the whitelist removes the names it added for them; logged.
6. **Personal one-use invites that are never used.** Each Send invite of an Auto member link makes
   an invite in Discord, and Discord caps how many a server can hold. Unused personal invites are
   deleted when they expire (7 days), and Discord access shows how many are open.
7. **What is asked, and kept.** Answers can be personal (age, where someone lives). The guide says
   to ask only what moderators need and not to ask for full names, addresses or other accounts;
   Discord requires members to be 13 or older, so an age question is for fit, not legal checks.
   **Forget** on a person deletes their answers (the decision record goes only if an admin ticks
   **Also forget the decision**, which lets them apply again).
8. **Busy moments.** Two people joining in the same second through different links can't be told
   apart (a Discord limit). They go to the "can't place" rule, so a friend could end up waiting
   for approval during a Reddit rush; the card says "couldn't tell which invite" and **Approve**
   fixes it. Friends' personal one-use links make this rarer, because a vanished invite is told
   apart even in a rush.
9. **The bot offline.** Joins while the panel is off can't be placed (approval), and the Apply
   button doesn't answer; the join page's Apply form keeps working only while the panel runs too.
   On start the panel reads members who joined while it was off and puts those without a record in
   the "can't place" rule, so nobody slips in unchecked.

## Moving existing settings across (first start on 1.36)

Nothing an admin set stops working. At first start, once the bot has read the Discord server's
invites (or at once without a bot):

1. **Whitelist by Discord's invite table** becomes invite links: **Trusted** → Auto member with its
   role and the old minimum account age. **Needs approval** → **Join only**, because before 1.36 it
   never held anyone in a lobby: it only meant the whitelist's own "a moderator approves each new
   person" applies, and that keeps working as today. The admin switches a link to Approve by hand
   when they want the new lobby.
2. **Discord access's per-role invites** become Auto member links named "Discord access: ROLE".
3. **Each join page's typed link:** if its code is one of the Discord server's invites, the page
   points at that link (adopting it as **Join only** if it isn't in the list yet). Several pages
   with the same code share one link. If it isn't (another Discord server, the vanity URL, already
   expired, or no bot set up), the page keeps it as a **typed link**, still shown to visitors, exactly
   as **Custom link...** does. It goes on the **Discord server** button.
4. The old fields stay in the files for one release, so going back to 1.35 still works; the
   panel log lists what moved.

The 1.28 global **Approving someone also gives** and **takes away** become the defaults for new
approval links.

## What the bot needs

| Needs | Why | Already asked for? |
| --- | --- | --- |
| **Server Members Intent** (privileged, Developer Portal) | To see joins at all (`GUILD_MEMBER_ADD`) and Onboarding finishing (`GUILD_MEMBER_UPDATE`). **Invite links need it**; without it Discord access says so and invite types do nothing. | Optional since 1.28; required for invite types. |
| `GUILD_INVITES` intent (not privileged) | Invite made or deleted, to keep use counts right. | Yes (1.28). |
| **Manage Server** | List invites and their use counts; read the Onboarding questions. | Yes (1.28). |
| **Create Invite** | Make and replace links. | Yes (1.32). |
| **Manage Roles**, bot role above Applicant and Member | Give and take Applicant and Member. | Yes (1.28); Discord access already warns when the bot's role is too low (the problem found in the 1.28 test). |
| **Create Private Threads**, **Manage Threads** | **Talk to them** on an application. | **New**, only when turned on. |
| **Kick Members** | Deny → kick. | **New**, only when a link uses it. |
| **Ban Members** | Deny → ban. | **New**, only when a link uses it. |
| **Manage Channels** | **Make an Applicant role** sets the welcome channel so the Applicant role can read it. | Yes (1.32). |

The **Add the bot again** link already builds its permissions from what's switched on; it adds
Kick or Ban only when a link needs them.

**Is the lobby really a lobby?** The Applicant role only keeps people out if @everyone can't see the
other channels. Discord access checks the Discord server's channel permissions and warns: "@everyone can
read #general, so applicants see it too", with a one-line how-to. The panel doesn't change
@everyone's permissions itself.

## Where Discord's own limits apply

- **An invite can't give a role by itself.** The panel's bot does it by noticing which invite's use
  count went up. That's reliable one join at a time; two joins in the same second through different
  links can't be told apart, and those count as "can't place" (approval by default). Check Discord's
  changelog before building, in case invites with roles arrive natively.
- **Invite limits:** at most 100 uses and 7 days' expiry per invite; longer expiry is the panel
  deleting the invite on the day.
- **A one-use invite disappears on its use.** The bot already handles this ("the invite that
  vanished is the one used", 1.28).
- **Onboarding** needs a Community server and is multiple choice only; the rules screen holds new
  members as *pending* until accepted. The panel waits for both before asking for approval. Whether
  a role can be given to someone still pending is to be checked in the real test; the plan gives
  Applicant only after.
- **Discord's own "Apply to join"** (Server Settings → Access) applies to every invite, friends'
  ones included, and bots can't read its answers, so the panel doesn't use it. The guide mentions it
  as the all-Discord alternative.
- **Forms** hold at most 5 questions; Discord buttons stop working if the bot is offline, and the
  panel's own list works anyway.
- The bot has to be online to see a join. Joins while the panel was off can't be placed and go to
  the "can't place" rule.

## How it's built

- `core/discordinvites.py`, Discord access's invite part (kept in its own file because the bot's
  join handling is large): links in `DATA_DIR/discord-invites.json` (0600), replacing Discord
  access's `invites` (role → code) and the whitelist's `invites` table:
  `links: {id: {name, code, type, channel, give: [roles], pending_role, take: [roles], deny,
  max_uses, expires, min_age_days, questions: [...], note, adopted}}`, `unplaced`,
  `requests: {discord id: {link, at, onboarding: [...], answers: [...], state}}`. `create()`,
  `adopt()`, `replace()`, `expire_sweep()`, `joined(did, code)`, `onboarded(did, member)`,
  `decide(did, approve, actor)`, `for_page(id)`, `migrate()`.
- `core/discordwl.py`: `invites` and `min_age_days` read through `discordinvites`; an approval here
  sets the link's `approved` so the whitelist doesn't ask again. `joined()` there is called by
  `discordinvites.joined()`.
- `core/discordaccess.py`: `make_invite()` makes an Auto member link; `invite_for()` returns a link
  id.
- `core/discordbot_wl.py`: `GUILD_MEMBER_ADD` → `which_invite()` (unchanged) →
  `discordinvites.joined()`; `GUILD_MEMBER_UPDATE` → `onboarded()`; Approve, Deny and Apply buttons
  and the Apply modal (custom ids `rpinv:...`), checked against the 1.28 Moderators roles.
- `core/joinpage.py`: `discord_buttons: {"server": {on, label, link (id or "custom"), url},
  "channel": {on, label, link, url, channel}}` replaces `discord_invite`; URLs come from the links at
  render, and member visitors get `discord.com/channels/...` links. `discordinvites.groups_for(key)`
  sorts links into Member, Server channel, Applicant and Other. `core/joinsite.py` shows the link's note and "waiting for a
  moderator".
- Routes (admin only, master only; none on the node allowlist) under Discord access's own:
  `POST /api/settings/discord-access/invite` (today's Make invite, now with a type and settings),
  `POST .../invites/{id}` (change), `POST .../invites/{id}/replace`, `DELETE .../invites/{id}`,
  `POST .../requests/{did}` (approve or deny). `tests/test_cluster.py` gets them as master-only.
- `static/js/app.js`: `renderDiscordAccess()` gets the links on each role row, the Applicants row,
  Other invites and **New members waiting**; Whitelist by Discord's Invites table is removed; the join page
  dropdown. Works at 390 x 844.
- Send invite: `discordinvites.prepare(server, what, name, text, actor)` (placeholders filled on
  the server, so the address rule can't be bypassed in the browser) makes the one-use copy
  when needed and returns the subject and text; the browser builds the `mailto:` link and copies the
  text. DMs through `POST /users/@me/channels` then a message; member search with
  `GET /guilds/{g}/members/search`. Route `POST /api/servers/{name}/send-invite` (Players
  permission). Sends are recorded in `discord-invites.json` `sent`. No email code in the panel.
- Apply to join: questions per link; `POST /join/<link>/apply` on the join site (signed in with
  Discord, the join site's own rate limits and Origin checks), the bot's modal (custom id
  `rpinv:apply:<link>`), private threads with `POST /channels/{id}/threads` (type 12) when **Talk to
  them** is on (needs **Create Private Threads** and **Manage Threads**).
- Everything goes through `core.platform`; Linux and Windows alike. No new dependencies.

## Safety

- Off until the admin makes or adopts a link; existing behaviour is kept by the migration.
- Nothing ever becomes Auto member by accident: unclear joins, new accounts, and links the panel
  doesn't know all go the cautious way.
- Approve and Deny buttons check the presser's roles each time; panel admins can always decide.
- Apply answers are private to moderators (the request card shows them in the moderators' channel
  only), kept 90 days after the decision; the decision record is kept so a person can't retry.
  One application per Discord account; nothing is approved by its answers.
- Every create, adopt, delete, approval and denial is in the panel log with who did it.

## Building it in parts

1. Invite links in Discord access, types Auto member / Approve by hand / Join only, approval queue in the panel
   and Discord, the join page dropdown, migration. (This covers friends and the Reddit lobby.)
2. Onboarding + approve: waiting for Discord's Onboarding and rules screen, showing the picked
   answers, Apply to join (in Discord and on the join page), Talk to them.
3. Panel-side expiry, **Make a new one like it**, the @everyone check, **Make an Applicant role**.
4. **Send invite**: the form with Open in my email app and Copy message, personal one-use Auto
   member invites, Discord messages.
5. **Gaps from review** (section above): existing members at turn-on, Apply for Join only joiners,
   the Onboarding-off check, Needs attention and the `member_waiting` webhook, Undo approval,
   cleaning up unused personal invites, the start-up re-read, the guide's advice on questions.

## Tests

- Unit (`tests/test_discordinvites.py`): each type on join (with and without account age), unclear
  joins, Approve and Deny (roles given and taken, kick), approval counting for the whitelist,
  Onboarding flags, Apply answers kept and purged, expiry sweep, migration of each old shape
  (whitelist table, Discord access invites, typed join links incl. other servers), the join page
  dropdown's saved value, master-only routes. Send invite: one-use copies, permission and limits,
  DM refused, the `mailto:` link (encoding, length). Apply to join: the form on the join page and
  in Discord, answers matched on joining, a second application refused, leave and rejoin keeps the record (waiting, denied, approved), first Onboarding picks kept, After a denial (never, after N days, Let them apply again), account age on applicant links, a denied applicant's Minecraft name (by UUID) flagged, reminders, Left.
- Gaps: turn-on with existing members (none given Applicant), Apply from a Join only joiner,
  Onboarding off makes the link behave as Approve by hand, Needs attention and webhook, Undo
  approval, expired personal invites deleted, joins while the panel was off.
- Mock screenshots of Discord access with links and the join page buttons (light, dark, 390 px).
- Real test on Quentin's test Discord "RedstonePanel Minecraft" with two accounts (the second
  account is still untested from 1.28 and 1.32): a Friends link gives Member; a Reddit link leaves
  the second account an applicant, Approve from Discord and from the panel; Onboarding + approve with an
  Apply form; a used-up link on a join page raises Needs attention.

## Size

About three and a half weeks: part 1 a week and a half, parts 2 and 3 half a week each, Send
invite (part 4) half a week, the gaps (part 5) half a week. Part 4 could be its own point release (1.36.1) if 1.36 gets long.

## Decisions (Quentin, 2 Dec 2026)

All taken on 2 Dec 2026 ("Yes to all three"):

1. **Version:** 1.36, after 1.34 chat in Discord and 1.35 commands from Discord.
2. **Join only** is the fourth type: old links keep doing what they did, and it fits a plain
   community invite.
3. **Apply to join** is in 1.36 (part 2), up to 5 written questions.
4. **No email settings:** Send invite uses **Open in my email app** and **Copy message**.
5. **Apply to join on the join page too**, as well as with the button in Discord.

Building still waits for Quentin's go.

## As built (1.36)

- Rules and state: `core/discordinvites.py` (DATA_DIR/discord-invites.json, 0600). The bot's side:
  `core/discordbot_inv.py` (custom ids `rpinv:`; the sweep runs every minute beside the gateway).
  Panel: `static/js/invites.js`, loaded after app.js. Tests: `tests/test_discordinvites.py`.
- Member events reach invite links even when Whitelist by Discord is off; the bot asks for the
  members and invites intents as soon as a link exists (Discord access on).
- Routes (admin, under `/api/settings/discord-access/`): `links` (make, or `adopt` an existing
  invite), `links/{id}` (change, delete), `links/{id}/remake`, `applicants`, `apply-button`,
  `people/{discord id}`, `members-without-role`, `send-invite` (Send invite is admin-only).
- Join pages: `discord_buttons` beside the old `discord_invite`, which is kept in step with the
  server button so going back to 1.35 still shows an invite. The Apply form posts to
  `/join/<link>/apply` (same-site only, at most 32 KB).
- New webhook event `member_waiting`; Needs attention lists requests waiting more than 4 hours and
  join page links that stopped working.
- Whitelist by Discord's moderators, approval roles and invite table moved to Discord access
  (copied once by `migrate()` at start; the old fields stay in the file).
