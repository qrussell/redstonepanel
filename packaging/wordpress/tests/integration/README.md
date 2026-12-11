# WordPress integration tests (real WordPress, real Divi)

The RedstonePanel Community plugin inside a real WordPress, using WordPress's own test suite
([wp-phpunit/wp-phpunit](https://github.com/wp-phpunit/wp-phpunit), WordPress from
[johnpbloch/wordpress-core](https://github.com/johnpbloch/wordpress-core)). Nothing here goes
into the plugin zip.

| File | What it checks |
|---|---|
| `PluginTest.php` | The whole-page shortcode, the nine section shortcodes and blocks, switches, the saved copy when the panel is down, the live-refresh route. |
| `DiviTest.php` | With the real Divi theme active: Divi 4's nine "Community: ..." modules (`rpc_<section>`) register, offer their settings, render and honour their switches (heading, limit, layout, look, only these servers, Discord button) and load the styles. With Divi 5: the nine native modules (`rpc/<section>` blocks) register and render inside a section/row/column the way the builder saves them, honour their switches, the builder script gets every module's metadata, and pages saved with the Divi 4 modules still render. Skipped without Divi. |

No test reaches the internet: `RSPC_TestCase` answers the panel address
(`https://panel.example.org`) with `community-fixture.json`, and every other HTTP request
(Divi 5 asks WordPress.org for translations) with an empty answer.

## In CI

The GitLab job `wordpress` (`.gitlab-ci.yml`) runs on every merge request and on `main`, three
times: without Divi, with Divi 4 and with Divi 5. Divi is a **paid theme**: it is never committed
here (this repository mirrors to public GitHub). The zips live in the private GitLab project
[lab/wp-test-fixtures](https://gitlab.cielocloud.dev/lab/wp-test-fixtures)
(`themes/divi4/Divi.zip`, `themes/divi5/Divi.zip`); the job clones it with its own short-lived
job token, which works because `lab/redstonepanel` is on that project's CI/CD job token
allowlist. To test a newer Divi, replace the zip there; the job log prints the version.

## Run it yourself

Needs PHP 7.4+ with mysqli, Composer and an empty MySQL/MariaDB database, **which the tests wipe**:

```sh
docker run -d --name rp-wpdb -p 3306:3306 -e MARIADB_ROOT_PASSWORD=root -e MARIADB_DATABASE=wordpress_test mariadb:11
cd packaging/wordpress/tests/integration
composer install
WP_TESTS_DB_PASS=root vendor/bin/phpunit                       # without Divi

# with Divi: unzip it into the test WordPress (never into the repository's tracked files)
unzip -q /path/to/Divi.zip -d vendor/johnpbloch/wordpress-core/wp-content/themes/
RSPC_TEST_THEME=Divi WP_TESTS_DB_PASS=root vendor/bin/phpunit
```

`vendor/` is ignored by git. Remove `vendor/johnpbloch/wordpress-core/wp-content/themes/Divi`
before unzipping the other Divi version.

| Variable | Default |
|---|---|
| `WP_TESTS_DB_HOST` | `127.0.0.1` |
| `WP_TESTS_DB_NAME` | `wordpress_test` |
| `WP_TESTS_DB_USER` | `root` |
| `WP_TESTS_DB_PASS` | (empty) |
| `RSPC_TEST_THEME` | (none) `Divi` runs the Divi tests |

The browser-level checks (copy button, live refresh in a page, block editor) are still the
manual Docker run in [`../docker/`](../docker/README.md).
