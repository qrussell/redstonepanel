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

**Divi:** works on a normal page and inside a Divi Text or Code module (paste the shortcode). Tested with Divi 4.27.6 and Divi 5.0.1.

## Options

`[redstonepanel_community layout="grid-3" servers="Survival,Creative" style="theme" rules="no"]`

| Option | Values |
| --- | --- |
| `layout` | `auto`, `grid-1` to `grid-4`, `list` |
| `servers` | server titles, comma separated (default: all) |
| `style` | `panel` (the panel's style and colour) or `theme` (matches your WordPress theme) |
| `header`, `steps`, `discord`, `announcements`, `rules`, `faq` | `no` hides that part |

## When the panel can't be reached

The plugin keeps its own saved copy in a file (`wp-content/uploads/redstonepanel-community/`), so it works without any GitHub or GitLab setup. The page says **Last updated** with the time, and where the data came from (live, backup copy, or last saved copy). Live status pills are hidden when the data isn't live.

If you set up the panel's **snapshot** (it saves a summary in a GitHub or GitLab repository), paste that file's address as the **Backup address**. The plugin tries the panel first, then the backup address, then its own saved copy.

The status box in **Settings > RedstonePanel Community** shows the last successful update, the last attempt, what the page is showing right now, and the last problem in plain words.

## Updates

The plugin checks the RedstonePanel releases on GitHub twice a day for a newer plugin zip. When there is one it shows in **Dashboard > Updates** and **Plugins** like any plugin: update with one click, or turn on **Enable auto-updates**. Panel releases that didn't change the plugin don't offer an update. Turn the check off in the settings if you prefer.

## When it doesn't work

| You see | Do this |
| --- | --- |
| "The address answered HTTP 404" | Turn on the Community page in the panel, and check the address opens in a browser. |
| "Could not reach ..." | The panel's join address must be reachable from the internet (not only your home network). |
| "not with the panel's community data" | The address isn't a panel; use the join address, not the panel's dashboard port. |
| The page is empty | Check **Servers** are chosen in the panel's Community page and their join pages are on. |
