<?php
/**
 * The plugin inside a real WordPress (the official test suite, wp-phpunit/wp-phpunit), with a
 * real theme when RSPC_TEST_THEME is set (Divi, in the wordpress-divi CI job). No test reaches
 * the internet: RSPC_Source's test hook answers the panel address with community-fixture.json.
 */
$rspc_tests = __DIR__;

if ( ! file_exists( $rspc_tests . '/vendor/wp-phpunit/wp-phpunit/includes/functions.php' ) ) {
	fwrite( STDERR, "The WordPress test suite is missing: run composer install in this folder first.\n" );
	exit( 1 );
}

putenv( 'WP_PHPUNIT__TESTS_CONFIG=' . $rspc_tests . '/wp-tests-config.php' );
define( 'WP_TESTS_PHPUNIT_POLYFILLS_PATH', $rspc_tests . '/vendor/yoast/phpunit-polyfills' );

require_once $rspc_tests . '/vendor/wp-phpunit/wp-phpunit/includes/functions.php';

// A real theme, such as Divi (installed into wp-content/themes/ by the CI job)
$rspc_theme = getenv( 'RSPC_TEST_THEME' );
if ( $rspc_theme ) {
	$rspc_use_theme = static function () use ( $rspc_theme ) {
		return $rspc_theme;
	};
	tests_add_filter( 'pre_option_template', $rspc_use_theme );
	tests_add_filter( 'pre_option_stylesheet', $rspc_use_theme );
}

tests_add_filter(
	'muplugins_loaded',
	static function () {
		require dirname( __DIR__, 2 ) . '/redstonepanel-community/redstonepanel-community.php';
	}
);

require $rspc_tests . '/vendor/wp-phpunit/wp-phpunit/includes/bootstrap.php';
require_once $rspc_tests . '/class-rspc-testcase.php';
