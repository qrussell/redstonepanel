# Community summary (JSON) reference

For people who build the community page into another site: a WordPress page or plugin, a static
site, a game-server list. The panel publishes everything its **Community page** shows as one JSON
document. You read it; you never need a key. For the setup steps see
[A backup community page](community-backup-site.md). On WordPress you don't need to write any code: the
[RedstonePanel Community plugin](wordpress-plugin.md) reads this document for you.

## Where it is

| What | Address | Holds |
|---|---|---|
| Live summary | `https://<panel's public address>/join/_community.json` | everything below, with status, players and announcements |
| Saved copy | `community.json` in your git repository (name and branch are set in the panel) | the same, without the live fields, plus `live_json` |
| Logo (live) | the `logo_url` of the live summary | the picture, if one is uploaded |
| Logo (saved copy) | `community-logo.png`, `.jpg`, `.gif` or `.webp` next to `community.json` | the same picture |

The live summary exists only while **Turn the Community page on** is ticked (otherwise 404). The
address is the one under Public pages, or the Cloudflare name you gave the Community page. The
saved copy is written by the panel whenever a setting changes and every 10 minutes, so it can be
a few minutes behind and is as old as the last time the panel was running.

## Rules for readers

- **Format version.** `format` is `1`. Fields may be added; existing ones keep their name and type
  inside format 1. Ignore fields you don't know. A breaking change would raise `format`: if
  `format` is not `1`, don't show the data.
- **Allowed sites (CORS).** A browser only lets a page read the live summary if the page's address
  is listed in the panel under **A website of your own, Sites allowed to read it** (one address
  per line, `https://` and no path, for example `https://news.example.org`). Server-side code (PHP,
  `curl`) isn't limited by this.
- **Caching.** The live summary is cached for 30 seconds. Ask at most every 30 seconds. The saved
  copy changes only when settings change.
- **Treat every value as text.** Insert it with `textContent` (JS) or `esc_html()` (PHP), never as
  HTML. The panel already strips markup, but your page is where it would run.
- **Fall back.** Try the live summary with a short timeout (4 seconds); on failure show the saved
  copy. The saved copy is for when the machine is off or the network is down.

## Finding the live address from the saved copy

The saved copy carries `live_json`, the panel's own live address. A site reads the saved copy
first, shows it, then asks `live_json` for fresh data. A renamed address then needs a change in
the panel only.

## Fields

| Field | Type | Notes |
|---|---|---|
| `format` | number | Always `1`. |
| `live` | boolean | `true` for the live summary, `false` for the saved copy. |
| `saved_at` | string | Saved copy only: the day it was written (`YYYY-MM-DD`, UTC). |
| `live_json` | string | Full address of the live summary (`https://…/join/_community.json`), or `""`. |
| `name` | string | Community name. |
| `tagline` | string | One line under the name. |
| `connect_note` | string | "Ports and how to connect" text shown under the servers; `""` when empty or the server list is off. |
| `welcome` | string | Welcome text; a blank line starts a paragraph. |
| `template` | string | `redstone` (dark), `clean` (light) or `compact`. |
| `accent` | string | `red`, `green`, `blue`, `gold` or `purple`. |
| `servers_layout` | string | `auto`, `grid-1` to `grid-4`, or `list`. |
| `logo_mode` | string | `default` (the redstone mark), `image` or `text` (the name, styled). |
| `logo_show_name` | boolean | Show the name next to an uploaded logo. |
| `logo_url` | string | Present only when `logo_mode` is `image`. Live: an absolute address. Saved copy: a file name relative to `community.json`. |
| `discord_url` | string | Invite link, or `""` when the Discord button is off. |
| `show_steps` | boolean | Show the "Get started" steps. |
| `referral` | boolean | Show the "Community page by RedstonePanel" link. |
| `join_base` | string | Address of the join pages (no trailing slash), or `""`. Prefix it to `join_path`. |
| `join_index` | boolean | The list of all join pages is on: link to `join_base + "/join"`. |
| `pages` | array | The server join pages that are on and listed: `{ "title": string, "path": string }`. Link to `join_base + path`. |
| `servers` | array | See below. Empty when the server list is switched off. |
| `rules` | array of string | Empty when rules are off. |
| `faq` | array | `{ "q": string, "a": string }`; empty when off. |
| `announcements` | array | Live summary only. `{ "text": string, "author": string, "at": "YYYY-MM-DD" }`, newest first; empty when off. |

Each entry of `servers`:

| Field | Type | Notes |
|---|---|---|
| `title` | string | Name shown to players. |
| `edition` | string | `Java` or `Bedrock`. |
| `loader` | string | Mod loader name for modded servers, else `""`. |
| `version` | string | Minecraft version. |
| `java` | string | Java address, `host` or `host:port`, or `""` (also `""` when addresses are hidden). |
| `bedrock` | object or null | `{ "host": string, "port": string }`. |
| `join_path` | string | Path of the server's join page, e.g. `/join/survival`. |
| `status` | string | Live only: `online`, `starting`, `sleeping`, `offline`, `stopping`. |
| `players` | object or null | Live only: `{ "online": number, "max": number }`. |

## Example

```json
{
 "format": 1, "live": true, "name": "RedstonePanel Minecraft",
 "live_json": "https://community.example.org/join/_community.json",
 "tagline": "A friendly community, run from home.", "welcome": "Hello!",
 "template": "redstone", "accent": "red", "servers_layout": "grid-3",
 "logo_mode": "image", "logo_show_name": true,
 "logo_url": "https://community.example.org/join/_community/logo?v=ab12cd34ef",
 "discord_url": "https://discord.gg/abc123", "show_steps": true, "referral": true,
 "join_base": "https://community.example.org", "join_index": true,
 "pages": [{ "title": "Survival", "path": "/join/survival" }],
 "servers": [{ "title": "Survival", "edition": "Java", "loader": "", "version": "1.21.4",
   "java": "play.example.org", "bedrock": null, "join_path": "/join/survival",
   "status": "online", "players": { "online": 3, "max": 20 } }],
 "rules": ["Be kind."], "faq": [{ "q": "Is it free?", "a": "Yes." }],
 "announcements": [{ "text": "Maintenance tonight", "author": "Admin", "at": "2026-12-04" }]
}
```

## Reading it

JavaScript in a page (the site must be in "Sites allowed to read it"):

```js
const r = await fetch("https://community.example.org/join/_community.json");
const d = await r.json();
if (d.format === 1) document.querySelector("h1").textContent = d.name;   // text, never innerHTML
```

PHP, for WordPress (server side, with a saved copy of the last good answer):

```php
$res = wp_remote_get( $url, [ 'timeout' => 4 ] );
if ( ! is_wp_error( $res ) && 200 === wp_remote_retrieve_response_code( $res ) ) {
    $d = json_decode( wp_remote_retrieve_body( $res ), true );
    if ( is_array( $d ) && 1 === ( $d['format'] ?? 0 ) ) {
        set_transient( 'rp_community', $d, DAY_IN_SECONDS );      // keep for when the panel is off
    }
}
$d = get_transient( 'rp_community' );
echo esc_html( $d['name'] ?? '' );
```

Links to join pages: `esc_url( $d['join_base'] . $server['join_path'] )`, and only when `join_base`
starts with `https://`.

## What is never in it

No tokens, no player names, no addresses of nodes, no hidden servers: only servers whose join page
is on, listed and open to anyone appear. Anything the admin switched off is empty.
