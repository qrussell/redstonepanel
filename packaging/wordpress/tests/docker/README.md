Real-WordPress test (Docker): WordPress + MariaDB + a TLS mock panel (`server.py`, serves the community JSON at panel.test).
A test-only mu-plugin allows the private host and trusts the test CA. `shots.js` (Playwright) checks the shortcode page,
block page, copy button, live refresh, panel-down fallback, admin status box and block editor. Run by hand; not in CI.
