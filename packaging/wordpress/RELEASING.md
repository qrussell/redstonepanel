# Releasing the WordPress plugin (RedstonePanel Community)

The plugin lives in this repository (`packaging/wordpress/redstonepanel-community/`), not in a repository
of its own. GitLab is the source of truth; GitHub is the push mirror. It has its **own version**
(0.1.0, 0.2.0, ...), bumped only when the plugin changes.

## How it ships (every panel release)

- `python3 packaging/build-wordpress.py dist` builds `dist/redstonepanel-community-<plugin version>.zip`.
  It refuses to build unless the plugin header `Version:`, `RSPC_VERSION` and readme.txt `Stable tag:` match.
- GitLab CI (`.gitlab-ci.yml`, release job) and GitHub Actions (`.github/workflows/release.yml`) attach that
  zip to **every** panel release, next to the .deb and MSI.
- Sites running the GitHub copy check `releases/latest` of qrussell/redstonepanel twice a day
  (`includes/class-rpc-updater.php`) and are offered an update only when the zip's version is higher than
  what they run. So a plugin change that isn't released with a version bump never reaches anyone.

Conventions (from the wordpress-plugin-release skill, adapted): code prefix `rspc` (4+ characters; Divi slugs
`rpc_*`, block names and shortcodes stay as they are because pages store them); GPL-2.0-or-later with `LICENSE` in the
zip; Author RedstonePanel with Author URI https://github.com/qrussell/redstonepanel and Plugin URI https://redstonepanel.cielocloud.org (Quentin's choice for this plugin); CHANGELOG uses full URLs.
Steps of the skill that don't apply here: own repository, `bin/build-zip.sh`/`build-zip.ps1` (use
`packaging/build-wordpress.py`), plugin tags and the plugin's own CI release jobs (the panel's release carries the zip).

## Changing the plugin

1. Branch from GitLab `main`, change the plugin, open a GitLab MR (never on GitHub).
2. Checks: `php packaging/wordpress/tests/run.php` and `python3 -m unittest tests.test_wordpress_plugin`.
   The GitLab job `wordpress` runs the real-WordPress tests (`tests/integration/`) without Divi and with the real
   Divi 4 and Divi 5 (from the private lab/wp-test-fixtures project); check all three passed on the MR.
   Browser-level checks stay manual in a real WordPress (`tests/docker/`).
   After changing a section or option, re-run `python3 packaging/wordpress/tools/gen_divi5_modules.py`.
3. In the same MR (the plugin version is the plugin's own, so it doesn't wait for the panel's release):
   - `redstonepanel-community.php`: header `Version:` and `RSPC_VERSION`
   - `readme.txt`: `Stable tag:`, a short `= X.Y.Z =` entry under `== Changelog ==` (and `== Upgrade Notice ==`),
     `Tested up to:` = the current WordPress major.minor
   - `packaging/wordpress/CHANGELOG.md`: a `## X.Y.Z (YYYY-MM-DD)` section, same changes as readme.txt
   - patch (0.2.x) for fixes and small things, minor (0.x.0) for features
4. Mention the plugin in that panel release's notes (`release-notes/vX.md`), one line with the new plugin version.

The plugin ships with the next panel release, in version order, and like every tag that needs Quentin's go.

## Optional: WordPress.org

Nothing here is required for a panel release. Use it once the plugin is listed (or to submit it).

- **Two builds from one commit.** `python3 packaging/build-wordpress.py --wporg dist` makes
  `dist/wporg/redstonepanel-community.zip`: the same plugin without the GitHub updater, because WordPress.org
  delivers updates itself and does not allow plugins that update from elsewhere. The settings page hides the
  "Plugin updates" switch in that build.
- **Keep them in step.** When listed, every plugin version goes to both: the zip on the panel release and
  WordPress.org SVN, same version, same changelog.
- **Plugin Check runs in CI.** The GitLab job `wordpress-plugin-check` installs WordPress (from Packagist) and
  Plugin Check (its GitHub tag, `PLUGIN_CHECK_VERSION`), installs the --wporg build and fails on any error or warning,
  so the plugin stays ready without anyone running it by hand. To run it yourself, copy the commands from that job
  (WordPress must not sit under a `vendor/` folder: Plugin Check skips those files). The GitHub build is expected to
  fail it (the updater), which is why the check uses the --wporg build. Check `Tested up to:` against the newest WordPress
  (`johnpbloch/wordpress-core` on Packagist shows it) and bump Plugin Check now and then.
- **What WordPress.org asks that Plugin Check doesn't catch** (checked for 0.1.2, keep it so): no updater in the
  WordPress.org build; the "Community page by RedstonePanel" credit link is off until the site's admin ticks "Credit";
  every outside connection is listed under `== External services ==` in readme.txt; no remote scripts or styles;
  settings and saved copies removed in `uninstall.php`; GPL licence file in the zip.
- **Until it is approved:** after each plugin version, copy the fresh --wporg zip to project files
  `redstonepanel-community-wporg/redstonepanel-community.zip`, ready to upload.
- **First submission** (once): upload the --wporg zip at https://wordpress.org/plugins/developers/add/
  (account qrussell). Reviewers may ask for changes; they go through a GitLab MR like any change.
- **Directory pictures** are in `packaging/wordpress/.wordpress-org/` (see its README; icon, banner and two screenshots, made for 0.1.2) and are copied to SVN `assets/`.
- **Each listed release:** after the panel release that carries the new plugin version is tagged, run
  `packaging/wordpress/wporg-deploy.sh X.Y.Z` on a machine with `svn`. It builds the --wporg zip, updates SVN
  `trunk/`, copies it to `tags/X.Y.Z/`, syncs `assets/`, shows the changes and asks before committing.
  The commit needs Quentin's WordPress.org password, so Quentin runs it (or types it at the prompt).
