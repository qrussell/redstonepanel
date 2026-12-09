# Show your community page on a WordPress site

**Who it's for:** you already have a WordPress website and want your community page (servers, live status, Discord button, rules, questions) on one of its pages.

**What you end up with:** a page on your site that looks like the panel's Community page, refreshes on its own, and keeps showing the last good copy if the panel is ever offline.

## Before you start

1. In the panel, turn on the **Community page** (Public pages tab) and check it opens at `https://<your join address>/join/_community`.
2. Download `redstonepanel-community-<version>.zip` from the assets of the latest [RedstonePanel release](https://github.com/qrussell/redstonepanel/releases/latest). Every release carries it.

## Steps

1. WordPress admin: **Plugins > Add New > Upload Plugin**, choose the zip, **Install**, **Activate**.
2. **Settings > RedstonePanel Community**. Type your panel's address (for example `minecraft.example.org`). A domain is enough; the plugin adds `/join/_community.json`.
3. Press **Check now**. The box at the top turns green and says **Working: the page is showing live data**, with the time of the last update.
4. Edit a page and add the block **RedstonePanel Community**, or type the shortcode `[redstonepanel_community]`.

The plugin's server reads the panel, so you don't have to add your website to the panel's "Sites allowed to read it" list.

## Build your own layout (blocks and Divi)

Every part of the community page is its own element, so you can place, order, hide and style them yourself: **Header**, **Welcome text**, **Discord button**, **Get started steps**, **Servers**, **Announcements**, **Rules**, **Questions** and **Last updated line**.

- **Block editor:** add blocks named **Community: ...** (search "Community"). Each has switches in the sidebar (heading, addresses, Copy buttons, status and players, "How to join" buttons, layout, only these servers, show at most).
- **Divi (4 and 5):** the plugin notices Divi and adds the same elements as Divi modules, called **Community: ...**. Use the module's **Content** tab for the switches and Divi's **Design** and **Advanced** tabs for fonts, background, borders, spacing and shadow. Choose **Look: Plain (style it with Divi)** if you want Divi's styling to be the only styling. Divi 4 gets Divi 4 modules; Divi 5 gets native Divi 5 modules (no compatibility note). Pages built earlier with the Divi 4 modules keep working in Divi 5.
- **Shortcodes:** `[redstonepanel_community_servers]`, `..._header`, `..._welcome`, `..._discord`, `..._steps`, `..._announcements`, `..._rules`, `..._faq`, `..._updated`, with the same options (for example `heading="no"`, `status="no"`, `limit="2"`).

The single `[redstonepanel_community]` shortcode and the one **RedstonePanel Community** block still show the whole page.

Tested with Divi 4.27.6 and Divi 5.0.1, on a normal page and in the visual builder.

## Options

`[redstonepanel_community layout="grid-3" servers="Survival,Creative" style="theme" rules="no"]`

| Option | Values |
| --- | --- |
| `layout` | `auto` (the layout picked in the panel, the default), `fit` (as many columns as fit), `grid-1` to `grid-4`, `list` |
| `servers` | server titles, comma separated (default: all) |
| `style` | `panel` (the panel's style and colour) or `theme` (matches your WordPress theme) |
| `header`, `welcome`, `steps`, `discord`, `announcements`, `rules`, `faq`, `connect` (Ports and how to connect), `updated`, `credit` | `no` hides that part |

The panel's style uses the logo, colour and server layout set on the panel's Community page. It is light or dark to match the visitor's device; if your site has its own light/dark switch that sets `class="dark"`/`"light"` or `data-theme` on `<html>`, it follows that instead.

## When the panel can't be reached

The plugin keeps its own saved copy in a file (`wp-content/uploads/redstonepanel-community/`), so it works without any GitHub or GitLab setup. The page says **Last updated** with the time, and where the data came from (live, backup copy, or last saved copy). Live status pills are hidden when the data isn't live.

If you set up the panel's **snapshot** (it saves a summary in a GitHub or GitLab repository), paste that file's address as the **Backup address**. The plugin tries the panel first, then the backup address, then its own saved copy.

The status box in **Settings > RedstonePanel Community** shows the last successful update, the last attempt, what the page is showing right now, and the last problem in plain words.

## Updates

The plugin checks the RedstonePanel releases on GitHub twice a day for a newer plugin zip. When there is one it shows in **Dashboard > Updates** and **Plugins** like any plugin: update with one click, or turn on **Enable auto-updates**. Panel releases that didn't change the plugin don't offer an update. To look right away, click **Check for updates** under the plugin on the **Plugins** screen (from 0.1.1), or **Check again** in **Dashboard > Updates**. Turn the check off in the settings if you prefer.

Version 0.1.1 renamed the plugin's stored settings; they are carried over automatically when you update from 0.1.0.

The plugin can also be published on WordPress.org (optional); the copy from WordPress.org gets its updates from there instead of GitHub. How releases work: [packaging/wordpress/RELEASING.md](../../../packaging/wordpress/RELEASING.md).

## When it doesn't work

| You see | Do this |
| --- | --- |
| "The address answered HTTP 404" | Turn on the Community page in the panel, and check the address opens in a browser. |
| "Could not reach ..." | The panel's join address must be reachable from the internet (not only your home network). |
| "not with the panel's community data" | The address isn't a panel; use the join address, not the panel's dashboard port. |
| The page is empty | Check **Servers** are chosen in the panel's Community page and their join pages are on. |
