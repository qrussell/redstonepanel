<?php
/**
 * Pure helpers: address normalising and cleaning the panel's JSON. No WordPress calls here,
 * so the PHPUnit-free tests (tests/run.php) can run them directly.
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class RSPC_Data {
	const FORMAT = 1;
	const JSON_PATH = '/join/_community.json';

	/** What the admin typed -> the panel's JSON address, or '' when it can't be one. */
	public static function normalize_panel_url( $in ) {
		$in = trim( (string) $in );
		if ( '' === $in ) {
			return '';
		}
		if ( ! preg_match( '#^[a-z][a-z0-9+.-]*://#i', $in ) ) {
			$in = 'https://' . $in;
		}
		$p = self::parse( $in );
		if ( ! $p || empty( $p['host'] ) || strtolower( $p['scheme'] ) !== 'https' || isset( $p['user'] ) || isset( $p['pass'] ) ) {
			return '';
		}
		if ( ! preg_match( '/^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$/i', $p['host'] ) ) {
			return '';
		}
		$path = isset( $p['path'] ) ? rtrim( $p['path'], '/' ) : '';
		if ( preg_match( '#\.json$#i', $path ) ) {
			// as typed
		} elseif ( preg_match( '#/join/_community$#', $path ) ) {
			$path .= '.json';
		} elseif ( preg_match( '#/join$#', $path ) ) {
			$path .= '/_community.json';
		} elseif ( '' === $path ) {
			$path = self::JSON_PATH;
		} else {
			$path .= self::JSON_PATH;
		}
		return 'https://' . strtolower( $p['host'] ) . ( isset( $p['port'] ) ? ':' . (int) $p['port'] : '' ) . $path;
	}

	/** The backup copy's address: https; GitHub/GitLab "blob" pages turned into raw files. */
	public static function normalize_backup_url( $in ) {
		$in = trim( (string) $in );
		if ( '' === $in ) {
			return '';
		}
		if ( ! preg_match( '#^[a-z][a-z0-9+.-]*://#i', $in ) ) {
			$in = 'https://' . $in;
		}
		$p = self::parse( $in );
		if ( ! $p || empty( $p['host'] ) || strtolower( $p['scheme'] ) !== 'https' || isset( $p['user'] ) || isset( $p['pass'] ) ) {
			return '';
		}
		$host = strtolower( $p['host'] );
		$path = isset( $p['path'] ) ? $p['path'] : '/';
		if ( 'github.com' === $host && preg_match( '#^/([^/]+)/([^/]+)/blob/(.+)$#', $path, $m ) ) {
			// phpcs:ignore PluginCheck.CodeAnalysis.Offloading.OffloadedContent -- the address of the admin's own JSON data file, read server-side; no images, scripts or styles.
			return 'https://raw.githubusercontent.com/' . $m[1] . '/' . $m[2] . '/' . $m[3];
		}
		if ( preg_match( '#^(.*)/-/blob/(.+)$#', $path, $m ) && false !== strpos( $host, 'gitlab' ) ) {
			return 'https://' . $host . $m[1] . '/-/raw/' . $m[2];
		}
		if ( '/' === substr( $path, -1 ) ) {
			$path .= 'community.json';
		}
		return 'https://' . $host . ( isset( $p['port'] ) ? ':' . (int) $p['port'] : '' ) . $path;
	}

	public static function text( $v, $max = 300 ) {
		if ( ! is_scalar( $v ) ) {
			return '';
		}
		$s = preg_replace( '/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/', '', str_replace( "\r", '', (string) $v ) );
		$s = trim( $s );
		return function_exists( 'mb_substr' ) ? mb_substr( $s, 0, $max ) : substr( $s, 0, $max );
	}

	public static function https_url( $v ) {
		$v = self::text( $v, 500 );
		$p = self::parse( $v );
		return ( $p && isset( $p['scheme'], $p['host'] ) && 'https' === strtolower( $p['scheme'] ) && ! isset( $p['user'] ) ) ? $v : '';
	}

	public static function discord_url( $v ) {
		$v = self::text( $v, 100 );
		return preg_match( '#^https://(discord\.gg|discord\.com/invite|discordapp\.com/invite)/[A-Za-z0-9-]{2,40}$#', $v ) ? $v : '';
	}

	/**
	 * The panel's JSON text -> a cleaned array, or a string describing why it can't be used.
	 * Unknown fields are dropped; every text is length-limited; links must be https.
	 */
	public static function clean( $json, $from = '' ) {
		$raw = json_decode( (string) $json, true );
		if ( ! is_array( $raw ) || ! isset( $raw['servers'] ) && ! isset( $raw['name'] ) ) {
			return 'The address answered, but not with the panel\'s community data.';
		}
		$fmt = isset( $raw['format'] ) ? (int) $raw['format'] : 1;
		$out = array(
			'format'      => $fmt,
			'newer'       => $fmt > self::FORMAT,
			'live'        => ! empty( $raw['live'] ),
			'name'        => self::text( isset( $raw['name'] ) ? $raw['name'] : '', 60 ),
			'tagline'     => self::text( isset( $raw['tagline'] ) ? $raw['tagline'] : '', 160 ),
			'welcome'     => self::text( isset( $raw['welcome'] ) ? $raw['welcome'] : '', 1200 ),
			'template'    => in_array( isset( $raw['template'] ) ? $raw['template'] : '', array( 'redstone', 'clean', 'compact' ), true ) ? $raw['template'] : 'redstone',
			'accent'      => in_array( isset( $raw['accent'] ) ? $raw['accent'] : '', array( 'red', 'green', 'blue', 'gold', 'purple' ), true ) ? $raw['accent'] : 'red',
			'discord_url' => self::discord_url( isset( $raw['discord_url'] ) ? $raw['discord_url'] : '' ),
			'show_steps'  => ! empty( $raw['show_steps'] ),
			'join_base'   => rtrim( self::https_url( isset( $raw['join_base'] ) ? $raw['join_base'] : '' ), '/' ),
			'referral'    => ! isset( $raw['referral'] ) || ! empty( $raw['referral'] ),
			'connect_note' => self::text( isset( $raw['connect_note'] ) ? $raw['connect_note'] : '', 600 ),
			'layout'      => in_array( isset( $raw['servers_layout'] ) ? $raw['servers_layout'] : '', array( 'auto', 'grid-1', 'grid-2', 'grid-3', 'grid-4', 'list' ), true ) ? $raw['servers_layout'] : 'auto',
			'logo_mode'   => in_array( isset( $raw['logo_mode'] ) ? $raw['logo_mode'] : '', array( 'default', 'image', 'text' ), true ) ? $raw['logo_mode'] : 'default',
			'logo_name'   => ! isset( $raw['logo_show_name'] ) || ! empty( $raw['logo_show_name'] ),
			'logo'        => '',
			'servers'     => array(),
			'rules'       => array(),
			'faq'         => array(),
			'announcements' => array(),
		);
		foreach ( array_slice( isset( $raw['servers'] ) && is_array( $raw['servers'] ) ? $raw['servers'] : array(), 0, 100 ) as $s ) {
			if ( ! is_array( $s ) ) {
				continue;
			}
			$bed = null;
			if ( isset( $s['bedrock'] ) && is_array( $s['bedrock'] ) && ! empty( $s['bedrock']['host'] ) ) {
				$bed = array( 'host' => self::text( $s['bedrock']['host'], 120 ), 'port' => self::text( isset( $s['bedrock']['port'] ) ? $s['bedrock']['port'] : '', 6 ) );
			}
			$jp = self::text( isset( $s['join_path'] ) ? $s['join_path'] : '', 300 );
			$pl = null;
			if ( isset( $s['players'] ) && is_array( $s['players'] ) && isset( $s['players']['max'] ) ) {
				$pl = array( 'online' => (int) ( isset( $s['players']['online'] ) ? $s['players']['online'] : 0 ), 'max' => (int) $s['players']['max'] );
			}
			$out['servers'][] = array(
				'title'     => self::text( isset( $s['title'] ) ? $s['title'] : '', 80 ),
				'edition'   => self::text( isset( $s['edition'] ) ? $s['edition'] : '', 20 ),
				'loader'    => self::text( isset( $s['loader'] ) ? $s['loader'] : '', 30 ),
				'version'   => self::text( isset( $s['version'] ) ? $s['version'] : '', 30 ),
				'java'      => self::text( isset( $s['java'] ) ? $s['java'] : '', 120 ),
				'bedrock'   => $bed,
				'join_path' => ( preg_match( '#^/join/[A-Za-z0-9%._~-]+$#', $jp ) ) ? $jp : '',
				'status'    => in_array( isset( $s['status'] ) ? $s['status'] : '', array( 'online', 'starting', 'stopping', 'offline', 'sleeping', 'stopped', 'closed' ), true ) ? $s['status'] : '',
				'players'   => $pl,
			);
		}
		foreach ( array_slice( isset( $raw['rules'] ) && is_array( $raw['rules'] ) ? $raw['rules'] : array(), 0, 30 ) as $r ) {
			$r = self::text( $r, 300 );
			if ( '' !== $r ) {
				$out['rules'][] = $r;
			}
		}
		foreach ( array_slice( isset( $raw['faq'] ) && is_array( $raw['faq'] ) ? $raw['faq'] : array(), 0, 20 ) as $f ) {
			if ( is_array( $f ) && ! empty( $f['q'] ) && ! empty( $f['a'] ) ) {
				$out['faq'][] = array( 'q' => self::text( $f['q'], 150 ), 'a' => self::text( $f['a'], 600 ) );
			}
		}
		foreach ( array_slice( isset( $raw['announcements'] ) && is_array( $raw['announcements'] ) ? $raw['announcements'] : array(), 0, 10 ) as $a ) {
			if ( is_array( $a ) && ! empty( $a['text'] ) ) {
				$out['announcements'][] = array(
					'text'   => self::text( $a['text'], 500 ),
					'author' => self::text( isset( $a['author'] ) ? $a['author'] : '', 60 ),
					'at'     => self::text( isset( $a['at'] ) ? $a['at'] : '', 10 ),
				);
			}
		}
		$out['logo'] = self::logo_url( isset( $raw['logo_url'] ) ? $raw['logo_url'] : '', $from, $out['join_base'] );
		if ( 'image' === $out['logo_mode'] && '' === $out['logo'] ) {
			$out['logo_mode'] = 'default';
		}
		return $out;
	}

	/**
	 * The uploaded logo: the live summary gives a full address on the panel, the saved copy in git
	 * gives the file next to community.json (community-logo.png). Only pictures from the host the
	 * data came from, or the panel's own join address, are used.
	 */
	public static function logo_url( $v, $from, $join_base = '' ) {
		$v    = self::text( $v, 500 );
		$from = (string) $from;
		$fp   = '' !== $from ? self::parse( $from ) : null;
		if ( '' === $v || ! $fp || empty( $fp['host'] ) ) {
			return '';
		}
		if ( preg_match( '/^community-logo\.(png|jpe?g|gif|webp)$/i', $v ) ) {
			return substr( $from, 0, strrpos( $from, '/' ) + 1 ) . $v;
		}
		$u = self::https_url( $v );
		$p = '' !== $u ? self::parse( $u ) : null;
		$jp = '' !== $join_base ? self::parse( $join_base ) : null;
		$ok = array( strtolower( $fp['host'] ), $jp && ! empty( $jp['host'] ) ? strtolower( $jp['host'] ) : '' );
		return ( $p && ! empty( $p['host'] ) && in_array( strtolower( $p['host'] ), $ok, true ) ) ? $u : '';
	}

	private static function parse( $u ) {
		return function_exists( 'wp_parse_url' ) ? wp_parse_url( $u ) : parse_url( $u ); // phpcs:ignore WordPress.WP.AlternativeFunctions.parse_url_parse_url
	}

	/** Version compare for the updater: pulls X.Y.Z out of redstonepanel-community-X.Y.Z.zip. */
	public static function zip_version( $name ) {
		return preg_match( '/^redstonepanel-community-(\d+\.\d+\.\d+)\.zip$/', (string) $name, $m ) ? $m[1] : '';
	}
}
