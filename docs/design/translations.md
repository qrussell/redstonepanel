# Languages

Status: on main, ships in 1.44 · Asked for by Quentin, 26 Dec 2026

The panel in the reader's own language: the sign-in page and every page of the panel, chosen per
browser, with English where a translation is missing.

## What a person sees

- **Sign-in page:** a language list in the top right corner, beside the light/dark switch.
- **Panel:** a globe button in the same corner (desktop) or top bar (phone), beside the accent
  colour and light/dark. Its menu has **Automatic (browser language)** and each language in its own
  words. Choosing one reloads the page in it.
- **Automatic** (the default) uses the first of the browser's languages the panel has: German for
  `de-AT`, Brazilian Portuguese for `pt-PT`, English when none fits.
- The choice is kept in the browser (`localStorage` `rp_lang`) and a cookie of the same name, so
  the server can use it later for pages it builds itself. It's per browser, like light/dark, not per
  account: a shared PC can be in one language and a phone in another.

First languages: Spanish, Portuguese (Brazil), German and French (the largest Minecraft
server-admin audiences after English). Machine-translated first; each file says so, and anyone can
correct it ([translating](../maintainers/translating.md)).

## How it works

**The English text is its own key.** `static/i18n/<lang>.json` maps each piece of English the panel
shows to that language:

```json
{ "name": "Español", "english_name": "Spanish", "note": "…",
  "strings": { "Back up now": "Hacer copia ahora", "Deleted {name}": "Eliminado {name}" } }
```

No ids to invent, no change to the 12,000 lines of `app.js` for plain text, and a translator reads
the real sentence. When the English changes, the old entry stops matching and the new one shows in
English until translated: never a wrong or stale translation.

**`static/js/i18n.js`** loads first, in `<head>` of both pages:

1. It picks the language (saved choice, else the browser's), sets `<html lang>`, and for a language
   other than English writes a `<script src="/static/i18n/<lang>.js">` while the page is still being
   read, so the strings are there before `app.js` draws anything.
2. On `DOMContentLoaded` it translates the page, then a `MutationObserver` translates every text
   node and `title` / `placeholder` / `aria-label` / `alt` the panel adds or changes later. One
   lookup per piece of text, in a `Map`; text it has already done is remembered (`WeakMap`).
3. Text with values in it matches entries with `{placeholders}`: `Deleted {name}` is a pattern
   that matches "Deleted survival". Patterns are grouped by their first word, so a lookup tries only
   the few that could match.
4. Code that builds a string itself can call `t('Saved {name}', {name})` (`window.t`,
   `RP_I18N.t`). Needed only where text never reaches the page as a whole piece, such as the text of
   a native `<select>`'s chosen option measured by code, or text compared by code.

**Left alone:** anything inside `translate="no"` (the console, Live Chat lines, the language names),
`<code>`, `<pre>`, `<textarea>`, `<svg>`, and form values. Server, player and file names are
almost never whole matches for panel text; where one could be, its container gets
`translate="no"`.

**Safety:** translations are only ever set as text (`node.data`, `setAttribute`), never as HTML, so
a translation can't add markup or script. The test also refuses translations that add tags, and
ones that drop or rename a `{placeholder}`.

**Served by** `GET /static/i18n/{lang}.js` in `main.py`: the JSON's `strings` wrapped in
`RP_I18N.load(…)`, cached until the file changes, `no-cache` like the pages. The name must be a
language tag (`es`, `pt-BR`) with a file; no sign-in needed (the sign-in page uses it, and the text
is the panel's own).

**Finding the English:** `packaging/i18n/extract.py` reads the pages, the browser code and the
server's error messages (`detail=` in `main.py` and `core/`) and lists every piece of text that reads
like words (about 3,700). A template literal's `${expr}` becomes `{name}`. `--update` adds new
text to every language file (empty) and drops text that's gone; run it before translating and at
release time. In the browser, `RP_I18N.collect(true)` then `RP_I18N.missing()` lists text the
page showed in English, for anything built at run time that the script can't see.

**Text split by markup** (`Deleted <b>${name}</b>.`) reaches the page as separate pieces ("Deleted",
"."), so it's translated piece by piece. That's fine for most sentences; where word order makes
it read badly, the code can build the sentence with `t()` instead.

## Not in this release

- **Pages for players:** join pages, the Community page and the WordPress plugin. They're built
  by the server for visitors and need the server to pick the language (`Accept-Language`), a
  follow-up using the same files.
- **Discord bot messages** (`/start`, `/mc`, the server list): one language per panel, a setting,
  later.
- **The manual and website:** English only.
- **Right-to-left languages** (Arabic, Hebrew): the layout needs `dir="rtl"` work first.
- **Dates and numbers** stay as the panel writes them today; most already use the browser's
  `toLocaleString`.

## Tests

`tests/test_i18n.py` (every merge): files are valid, placeholders kept, no markup added, the
languages offered match the files, the server serves a language and refuses anything else, both
pages load `i18n.js` in `<head>`, and the extractor finds panel text and skips code. It prints each
language's coverage. `tests/js/i18n.test.js` (Node): choosing the language, loading its strings,
plain and pattern lookups, `t()` with values, the missing-text collector.
