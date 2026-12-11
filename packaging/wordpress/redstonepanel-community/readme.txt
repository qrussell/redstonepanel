=== RedstonePanel Community ===
Contributors: qrussell
Tags: minecraft, game server, community, discord, server status
Requires at least: 5.8
Tested up to: 7.2
Requires PHP: 7.4
Stable tag: 0.1.2
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

Show your RedstonePanel Minecraft community page (servers, live status, Discord, rules, FAQ) on any WordPress page.

== Description ==

[RedstonePanel](https://redstonepanel.cielocloud.org) is a free, self-hosted panel for running Minecraft servers (Java and Bedrock). Its Community page lists your servers, their addresses and status, your Discord, rules and questions. This plugin shows that same page inside your WordPress site, so players find everything on the site you already have.

* Enter your panel's address once. The plugin reads the panel's public community data on your server, keeps a saved copy, and refreshes it every 30 seconds (you choose).
* Add the whole page with the shortcode `[redstonepanel_community]` or the "RedstonePanel Community" block, or build your own layout from nine parts (header, welcome, Discord button, get-started steps, servers, announcements, rules, questions, last updated). Each part is a block, a shortcode and a Divi module.
* Server cards show the edition, version, addresses with Copy buttons, a "How to join" link, and live status and players, which update in the visitor's browser without reloading.
* Uses the panel's own style, colour, logo and server layout, in light or dark to match the visitor's device or your site's theme switch, or a plain look that matches your theme.
* Keeps working when the panel is down: it shows the backup copy the panel saves to GitHub or GitLab, or its own last saved copy, and says so on the page.
* Settings > RedstonePanel Community shows at a glance whether the page is updating, when it last updated and what went wrong.

You need a RedstonePanel with the Community page turned on (Public pages > Community in the panel).

== Installation ==

1. Install and activate the plugin.
2. In RedstonePanel, open Public pages > Community, turn the page on and note its address.
3. In WordPress, go to Settings > RedstonePanel Community and enter that address (a domain such as `minecraft.example.org` is enough). Press "Check now".
4. Add the "RedstonePanel Community" block, or the shortcode `[redstonepanel_community]`, to a page.

Shortcode options: `layout` (auto = as set in the panel, fit, grid-1 to grid-4, list), `servers="Survival,Creative"` (only these), `style="theme"` (plain look), and `header`, `welcome`, `steps`, `discord`, `announcements`, `rules`, `faq`, `connect`, `updated`, `credit` set to `no` to hide a part. Single parts: `[redstonepanel_community_servers]`, `[redstonepanel_community_rules]` and so on.

== Frequently Asked Questions ==

= The settings page says the panel can't be reached =

The address must be public and use https. A panel on a home network address (such as 192.168.x.x) can't be read by a public website. In the panel, check that the Community page is on and that its address opens in a browser.

= Does the panel need to allow my WordPress site? =

No. The plugin reads the data from your WordPress server, not from the visitor's browser.

= Does the plugin add a link back to RedstonePanel? =

Not unless you want it. The "Community page by RedstonePanel" line at the bottom shows only when you tick "Credit" in Settings > RedstonePanel Community and the same switch is on in the panel's Community page. `credit="no"` on the shortcode hides it on one page.

== External services ==

This plugin connects to services you configure; it sends no data about your site or your visitors.

* **Your RedstonePanel.** To show the page, your WordPress server downloads the public community data from the panel address you enter (`https://<your panel>/join/_community.json`), at most once per refresh time. The request carries no cookies and no visitor data. The panel is software you run yourself; its terms and privacy are your own. Logo pictures are loaded by visitors' browsers from that same panel address. About RedstonePanel: https://redstonepanel.cielocloud.org
* **Backup address (optional).** If you enter one, your server downloads the saved copy from that address (for example raw.githubusercontent.com or your GitLab) when the panel can't be reached. GitHub terms: https://docs.github.com/site-policy/github-terms/github-terms-of-service and privacy: https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement
* **Discord.** The Discord button is a plain link to your server's invite (discord.gg). Nothing is sent to Discord unless a visitor clicks it. Discord terms: https://discord.com/terms and privacy: https://discord.com/privacy

== Screenshots ==

1. The community page on a WordPress site, in the panel's style.
2. Settings > RedstonePanel Community with the status box.

== Changelog ==

= 0.1.2 =
* Change: the "Community page by RedstonePanel" link is off unless you tick "Credit" in the settings (sites set up before 0.1.2 keep it until the settings are saved).
* Fix: the saved-copy folder check uses WordPress's own file functions.
* Under the hood: tested with WordPress 7.2; passes Plugin Check.

= 0.1.1 =
* Feature: the logo you upload in the panel now shows (with or without the name), and the text-only name style.
* Feature: the server layout picked in the panel is used by default; new "As many columns as fit" choice.
* Feature: "Ports and how to connect" text from the panel, under the servers (switch: `connect`).
* Feature: the panel's style follows the visitor's device in light or dark, and the site's own theme switch.
* Feature: "Closed" (opening hours), "Stopping" and "Asleep" server states.
* Fix: each server address sits on one line with Copy under it (grid) or beside it (list), as on the panel. Sites that installed the first 0.1.0 zip never got this.
* Feature: "Check for updates" link under the plugin on the Plugins screen asks GitHub right away; Dashboard > Updates > "Check again" does too.
* Fix: "By RedstonePanel" on the Plugins screen links to the RedstonePanel project on GitHub.
* Fix: a status that appears after the page loaded (panel back up) now shows without reloading.
* Fix: settings are carried over from 0.1.0 automatically (stored under new names).
* Under the hood: GPL licence file in the zip; WordPress.org-ready readme and build; the update popup links the plugin's changelog.

= 0.1.0 =
* First version.

== Upgrade Notice ==

= 0.1.2 =
The "Community page by RedstonePanel" link is now a setting (Credit), off unless you tick it.

= 0.1.1 =
Shows the panel's logo, layout and ports text, adds light and dark looks, the Closed state and a Check for updates link. Settings carry over.
