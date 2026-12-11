<?php
/**
 * WordPress test suite settings. The database comes from environment variables
 * (WP_TESTS_DB_NAME, _USER, _PASS, _HOST). The tests EMPTY its tables: use a throwaway database.
 */
$rspc_env = static function ( $name, $default ) {
	$value = getenv( $name );
	return false === $value ? $default : $value;
};

// WordPress itself, installed by Composer (johnpbloch/wordpress-core)
define( 'ABSPATH', __DIR__ . '/vendor/johnpbloch/wordpress-core/' );
define( 'WP_DEFAULT_THEME', 'default' );
define( 'WP_DEBUG', true );

define( 'DB_NAME', $rspc_env( 'WP_TESTS_DB_NAME', 'wordpress_test' ) );
define( 'DB_USER', $rspc_env( 'WP_TESTS_DB_USER', 'root' ) );
define( 'DB_PASSWORD', $rspc_env( 'WP_TESTS_DB_PASS', '' ) );
define( 'DB_HOST', $rspc_env( 'WP_TESTS_DB_HOST', '127.0.0.1' ) );
define( 'DB_CHARSET', 'utf8mb4' );
define( 'DB_COLLATE', '' );

$table_prefix = 'wptests_';

define( 'WP_TESTS_DOMAIN', 'example.org' );
define( 'WP_TESTS_EMAIL', 'admin@example.org' );
define( 'WP_TESTS_TITLE', 'Test Blog' );
define( 'WP_PHP_BINARY', 'php' );
define( 'WPLANG', '' );

foreach ( array( 'AUTH_KEY', 'SECURE_AUTH_KEY', 'LOGGED_IN_KEY', 'NONCE_KEY', 'AUTH_SALT', 'SECURE_AUTH_SALT', 'LOGGED_IN_SALT', 'NONCE_SALT' ) as $rspc_key ) {
	define( $rspc_key, 'rspc-tests-' . $rspc_key );
}
