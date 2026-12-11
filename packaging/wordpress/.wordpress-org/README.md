Pictures for the WordPress.org plugin page (optional; used only if the plugin is listed there).
`wporg-deploy.sh` copies every image in this folder to the SVN `assets/` folder. Not part of the plugin zip.

| File | Size | Shows |
| --- | --- | --- |
| `icon-256x256.png` (and `icon-128x128.png`) | 256x256, 128x128 | Plugin icon |
| `banner-1544x500.png` (and `banner-772x250.png`) | 1544x500, 772x250 | Banner at the top of the page |
| `screenshot-1.png` | any | "The community page on a WordPress site" (readme.txt `== Screenshots ==` 1) |
| `screenshot-2.png` | any | "Settings > RedstonePanel Community with the status box" (2) |

How they were made (0.1.2, 2026-12-11): the icon is `static/img/redstonepanel-icon.svg`; the banner is an HTML page
around that icon; the screenshots come from WordPress 7.2 with the Twenty Twenty-Five theme and a made-up community
("Blocky Valley", play.example.org) fed to the plugin by a test-only mu-plugin. Retake the screenshots when the page
or the settings screen changes visibly, and keep the captions in readme.txt `== Screenshots ==` in step.
