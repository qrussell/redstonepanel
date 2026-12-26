# Translating the panel

The panel shows each language from one file, `static/i18n/<code>.json` (for example `es.json`). The
English text is the key and your translation is the value:

```json
"Back up now": "Hacer copia ahora",
"Deleted {name}": "Eliminado {name}",
```

How it works inside: [docs/design/translations.md](../design/translations.md).

## Correcting a translation

1. Open the language's file and search for the English you see in the panel.
2. Change the text on the right. Keep every `{placeholder}` exactly as it is (you can move it):
   the panel puts a value there, such as a server name or a number.
3. Don't add HTML. Emoji at the start of English text (🗑️, 💾) belong in the translation too.
4. Open a pull request (see [CONTRIBUTING.md](../../CONTRIBUTING.md)). The tests check the file.

The first translations were made by machine. If a sentence reads oddly, it probably is: please fix
it.

## Missing text

An empty value (`""`) means not translated yet: the panel shows the English. Some text is in more
than one piece because of bold words or links in the middle; translate each piece so that the
pieces read well together.

To find text the panel shows in English, open the browser console on the panel and run
`RP_I18N.collect(true)`, use the pages, then `copy(RP_I18N.missing())`.

## Adding a language

1. Copy an existing file to `static/i18n/<code>.json` (a language tag: `it`, `pl`, `zh-CN`), set
   `name` (in the language itself), `english_name` and `note`, and empty every value
   (`python3 packaging/i18n/extract.py --update` fills in any missing keys).
2. Add `['<code>', '<name>']` to `LANGUAGES` in `static/js/i18n.js`.
   Add the file to the `static/i18n/` line of `debian/redstonepanel.install` (the .deb lists every
   file; the Windows and Docker builds take the whole folder).
3. Translate, run `python3 -m unittest tests.test_i18n`, open a pull request.

Right-to-left languages need layout work first; ask in Discussions.

## For maintainers

- When English text changes, the language files don't need to change in the same merge request:
  the new text shows in English until translated.
- At release time run `python3 packaging/i18n/extract.py --update` to add new text and drop text
  that's gone, and `python3 packaging/i18n/extract.py` for each language's coverage.
