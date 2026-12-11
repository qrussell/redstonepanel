<?php
/**
 * Gets the panel's community data and keeps it: a live copy and a backup copy in files under
 * uploads/redstonepanel-community/ (options as a fallback when the folder isn't writable),
 * plus a status record the admin page shows.
 *
 * Order: fresh live copy -> live panel -> backup address (GitHub/GitLab snapshot) -> the last
 * good live copy -> the last good backup copy -> nothing.
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class RSPC_Source {
	const MAX_BYTES = 262144;
	const RETRY_AFTER = 60; // seconds to leave a failing panel alone

	/** @var callable|null test hook: fn(string $url): array(code, body) or string error */
	public static $http = null;
	/** @var callable|null test hook: fn(): int */
	public static $now = null;

	public static function now() {
		return self::$now ? call_user_func( self::$now ) : time();
	}

	public static function settings() {
		$s = get_option( 'rspc_settings', array() );
		$s = is_array( $s ) ? $s : array();
		// The "Community page by RedstonePanel" link is off unless the site's admin turns it on.
		// Sites set up before 0.1.2 showed it, so they keep it until they save the settings.
		if ( $s && ! isset( $s['credit'] ) ) {
			$s['credit'] = 1;
		}
		return array_merge( array( 'panel_url' => '', 'backup_url' => '', 'ttl' => 30, 'style' => 'panel', 'check_updates' => 1, 'credit' => 0 ), $s );
	}

	public static function status() {
		$s = get_option( 'rspc_status', array() );
		return array_merge( array( 'last_attempt' => 0, 'last_success' => 0, 'source' => '', 'error' => '', 'failures' => 0, 'servers' => 0, 'serving' => '' ), is_array( $s ) ? $s : array() );
	}

	private static function set_status( $changes ) {
		update_option( 'rspc_status', array_merge( self::status(), $changes ), false );
	}

	private static function fetch( $url ) {
		if ( self::$http ) {
			return call_user_func( self::$http, $url );
		}
		$r = wp_safe_remote_get( $url, array( 'timeout' => 5, 'redirection' => 3, 'limit_response_size' => self::MAX_BYTES, 'headers' => array( 'Accept' => 'application/json' ), 'user-agent' => 'RedstonePanel-Community-WP/' . RSPC_VERSION ) );
		if ( is_wp_error( $r ) ) {
			return $r->get_error_message();
		}
		return array( (int) wp_remote_retrieve_response_code( $r ), (string) wp_remote_retrieve_body( $r ) );
	}

	/** One address -> cleaned data array, or a plain-words error string. */
	private static function load_url( $url ) {
		$r = self::fetch( $url );
		if ( is_string( $r ) ) {
			return 'Could not reach ' . wp_parse_url( $url, PHP_URL_HOST ) . ': ' . $r;
		}
		list( $code, $body ) = $r;
		if ( 200 !== $code ) {
			return 'The address answered HTTP ' . $code . ( 404 === $code ? ' (not found: is the Community page turned on, and is the path right?)' : '' ) . '.';
		}
		if ( strlen( $body ) > self::MAX_BYTES ) {
			return 'The answer is too big to be the community data.';
		}
		return RSPC_Data::clean( $body, $url );
	}

	// ---- the two cached copies -------------------------------------------------------------
	private static function dir() {
		$u = wp_upload_dir( null, false );
		if ( ! empty( $u['error'] ) ) {
			return '';
		}
		$d = trailingslashit( $u['basedir'] ) . 'redstonepanel-community';
		if ( ! is_dir( $d ) ) {
			wp_mkdir_p( $d );
			@file_put_contents( $d . '/index.php', "<?php // silence\n" );
			@file_put_contents( $d . '/.htaccess', "Require all denied\nDeny from all\n" );
		}
		return is_dir( $d ) && wp_is_writable( $d ) ? $d : '';
	}

	public static function read_copy( $which ) {
		$d   = self::dir();
		$raw = '';
		if ( $d && is_readable( "$d/$which.json" ) ) {
			$raw = (string) file_get_contents( "$d/$which.json" );
		}
		if ( '' === $raw ) {
			$raw = (string) get_option( 'rspc_cache_' . $which, '' );
		}
		$c = '' !== $raw ? json_decode( $raw, true ) : null;
		return ( is_array( $c ) && isset( $c['data'], $c['at'] ) ) ? $c : null;
	}

	private static function write_copy( $which, $data ) {
		$raw = wp_json_encode( array( 'at' => self::now(), 'data' => $data ) );
		$d   = self::dir();
		if ( $d && false !== @file_put_contents( "$d/$which.json", $raw, LOCK_EX ) ) {
			delete_option( 'rspc_cache_' . $which );
		} else {
			update_option( 'rspc_cache_' . $which, $raw, false );
		}
	}

	/**
	 * What the page shows: array( 'data' => cleaned, 'at' => unix time of that copy,
	 * 'source' => live|backup|cache|backup-cache ) or null when nothing is available.
	 */
	public static function get( $force = false ) {
		$s    = self::settings();
		$live = self::normalize_url( 'panel', $s );
		$bak  = self::normalize_url( 'backup', $s );
		$now  = self::now();
		$ttl  = max( 10, min( 3600, (int) $s['ttl'] ) );
		$st   = self::status();
		$copy = self::read_copy( 'live' );

		if ( ! $force && $copy && $now - $copy['at'] < $ttl && $st['source'] === 'live' ) {
			return array( 'data' => $copy['data'], 'at' => $copy['at'], 'source' => 'live' );
		}
		$errors = array();
		$backoff = ! $force && $st['failures'] > 0 && $now - $st['last_attempt'] < self::RETRY_AFTER;
		if ( ! $backoff ) {
			self::set_status( array( 'last_attempt' => $now ) );
			if ( $live ) {
				$d = self::load_url( $live );
				if ( is_array( $d ) ) {
					self::write_copy( 'live', $d );
					self::set_status( array( 'last_success' => $now, 'source' => 'live', 'serving' => 'live', 'error' => '', 'failures' => 0, 'servers' => count( $d['servers'] ) ) );
					return array( 'data' => $d, 'at' => $now, 'source' => 'live' );
				}
				$errors[] = 'Panel: ' . $d;
			} else {
				$errors[] = 'No panel address is set.';
			}
			if ( $bak ) {
				$d = self::load_url( $bak );
				if ( is_array( $d ) ) {
					self::write_copy( 'backup', $d );
					self::set_status( array( 'last_success' => $now, 'source' => 'backup', 'serving' => 'backup', 'error' => implode( ' ', $errors ), 'failures' => 1, 'servers' => count( $d['servers'] ) ) );
					return array( 'data' => $d, 'at' => $now, 'source' => 'backup' );
				}
				$errors[] = 'Backup: ' . $d;
			}
			self::set_status( array( 'error' => implode( ' ', $errors ), 'failures' => (int) $st['failures'] + 1 ) );
		}
		// Nothing answered (or we are leaving a failing panel alone): the last good copies.
		$bc = self::read_copy( 'backup' );
		$use = null;
		if ( $copy && ( ! $bc || $copy['at'] >= $bc['at'] || ! $bak ) ) {
			$use = array( 'data' => $copy['data'], 'at' => $copy['at'], 'source' => 'cache' );
		} elseif ( $bc ) {
			$use = array( 'data' => $bc['data'], 'at' => $bc['at'], 'source' => 'backup-cache' );
		}
		self::set_status( array( 'serving' => $use ? $use['source'] : 'nothing' ) );
		return $use;
	}

	/** Which address to use from settings. */
	public static function normalize_url( $which, $s ) {
		return 'panel' === $which ? RSPC_Data::normalize_panel_url( $s['panel_url'] ) : RSPC_Data::normalize_backup_url( $s['backup_url'] );
	}
}
