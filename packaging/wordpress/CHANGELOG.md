# RedstonePanel Community (WordPress plugin) changelog

The plugin has its own version, bumped only when the plugin changes. Its zip rides along with every
RedstonePanel release. Keep each section in step with the `== Changelog ==` entry in
`redstonepanel-community/readme.txt`.

## 0.1.2 (2026-12-11)

Ready for WordPress.org (not listed there yet; the GitHub copy and its updater stay as they are).

### Changes
- **Credit link is your choice.** The "Community page by RedstonePanel" line at the bottom shows only when "Credit" is ticked in Settings > RedstonePanel Community (and the panel's own switch is on). WordPress.org requires such links to be off unless the site's admin turns them on. Sites set up before 0.1.2 keep showing it until the settings are saved.

### Fixes
- The check that the saved-copy folder is writable uses WordPress's `wp_is_writable()`.

### Under the hood
- Tested up to WordPress 7.2. Plugin Check 2.2.0 reports no errors or warnings on the WordPress.org build.
- Directory pictures (icon, banner, screenshots) in `packaging/wordpress/.wordpress-org/`.

## 0.1.1 (2026-12-09)

Shows what the panel's Community page has gained since 0.1.0, in light or dark.

### New
- **Your logo.** The logo uploaded on the panel's Community page now shows in the header, with or without the name, and the text-only name style works too. From the backup copy in GitHub or GitLab, the logo saved next to it is used.
- **The panel's server layout.** Server cards use the layout picked in the panel (grid of 1 to 4 columns, or a list) unless you choose one in the block, Divi module or shortcode. New choice: "As many columns as fit".
- **Ports and how to connect.** The panel's text about ports shows under the servers. Hide it with `connect="no"` or the switch on the Servers element.
- **Light and dark.** The panel's style follows the visitor's device, and your site's own light/dark switch when it sets `class="dark"`/`"light"` or `data-theme` on `<html>`.
- **Check for updates.** A "Check for updates" link under the plugin on the Plugins screen asks GitHub right away and says whether a newer version is out; Dashboard > Updates > "Check again" now asks GitHub too (before, the plugin only looked every 12 hours). If GitHub can't be reached, it tries again after an hour instead of 12.
- **More server states.** "Closed" (outside opening hours), "Stopping" and "Asleep".

### Fixes
- Each server address sits on one line with Copy under it (grid) or beside it (list), as on the panel. Sites that installed the first 0.1.0 zip never got this, because the version number didn't change.
- When the panel comes back after the page was drawn from a saved copy, status and players now appear without reloading.
- "By RedstonePanel" on the Plugins screen links to the project on GitHub (https://github.com/qrussell/redstonepanel); the plugin's website is https://redstonepanel.cielocloud.org.
- The update popup shows a link to this changelog instead of the whole panel release notes, plus the WordPress and PHP versions the plugin needs.

### Upgrading
- Settings are now stored under new names (`rspc_*`); they are carried over from 0.1.0 the first time 0.1.1 runs. Pages built with the block, shortcodes or Divi modules keep working unchanged.

### Under the hood
- The plugin zip now carries its licence (GPL-2.0-or-later) as `LICENSE`.
- Ready for an optional WordPress.org listing: full `readme.txt` (installation, FAQ, external services), a 4-letter code prefix, and a `--wporg` build without the GitHub updater (see https://github.com/qrussell/redstonepanel/blob/main/packaging/wordpress/RELEASING.md).

## 0.1.0 (2026-12-05)

First version: shortcode and block, nine section elements (blocks, shortcodes, Divi 4 and Divi 5 modules), live refresh, saved copy and backup address, status box, updates from GitHub releases. Shipped with RedstonePanel 1.38.3.
