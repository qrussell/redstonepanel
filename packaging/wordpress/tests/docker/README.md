Real-WordPress test (Docker): WordPress + MariaDB + a TLS mock panel (`server.py`, serves the community JSON at panel.test).
A test-only mu-plugin allows the private host and trusts the test CA. `shots.js` (Playwright) checks the shortcode page,
block page, copy button, live refresh, panel-down fallback, admin status box and block editor. Run by hand; not in CI. The automated tests (real WordPress, and real Divi 4 and Divi 5) are in
[`../integration/`](../integration/README.md) and run in GitLab CI.

`mu-test-panel.php` is that test-only mu-plugin (copy it into `wp-content/mu-plugins/`; never ship it). Upgrade test:
install the zip of the previous plugin version, save settings, then `wp plugin install <new zip> --force` and check
the settings and page carried over. Also install the `--wporg` build: the settings page must not show "Plugin updates".
