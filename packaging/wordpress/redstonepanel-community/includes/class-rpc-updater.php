<?php
/**
 * Plugin updates from GitHub releases of qrussell/redstonepanel, through WordPress's own update
 * system (Dashboard > Updates, one-click, bulk and auto-updates). Every panel release carries the
 * plugin zip; an update is offered only when the zip's plugin version is higher than the installed.
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class RSPC_Updater {
	const API = 'https://api.github.com/repos/qrussell/redstonepanel/releases/latest';
	const HOST_RE = '#^https://github\.com/qrussell/redstonepanel/releases/download/v[0-9.]+/redstonepanel-community-[0-9.]+\.zip$#';

	/** @var callable|null test hook returning the decoded release array or null */
	public static $release = null;

	public static function init() {
		add_filter( 'pre_set_site_transient_update_plugins', array( __CLASS__, 'inject' ) );
		add_filter( 'plugins_api', array( __CLASS__, 'details' ), 20, 3 );
	}

	/** array( version, url, notes ) of the newest plugin zip, or null. */
	public static function latest() {
		$c = get_site_transient( 'rspc_update_check' );
		if ( is_array( $c ) ) {
			return $c ? $c : null;
		}
		$rel = self::$release ? call_user_func( self::$release ) : null;
		if ( ! self::$release ) {
			$r = wp_remote_get( self::API, array( 'timeout' => 8, 'headers' => array( 'Accept' => 'application/vnd.github+json' ), 'user-agent' => 'RedstonePanel-Community-WP/' . RSPC_VERSION ) );
			if ( ! is_wp_error( $r ) && 200 === (int) wp_remote_retrieve_response_code( $r ) ) {
				$rel = json_decode( wp_remote_retrieve_body( $r ), true );
			}
		}
		$out = array();
		foreach ( is_array( $rel ) && isset( $rel['assets'] ) && is_array( $rel['assets'] ) ? $rel['assets'] : array() as $a ) {
			$v = RSPC_Data::zip_version( isset( $a['name'] ) ? $a['name'] : '' );
			$u = isset( $a['browser_download_url'] ) ? $a['browser_download_url'] : '';
			if ( $v && preg_match( self::HOST_RE, $u ) ) {
				$out = array( 'version' => $v, 'url' => $u, 'notes' => isset( $rel['body'] ) ? (string) $rel['body'] : '', 'page' => isset( $rel['html_url'] ) ? (string) $rel['html_url'] : '' );
				break;
			}
		}
		set_site_transient( 'rspc_update_check', $out, 12 * HOUR_IN_SECONDS );
		return $out ? $out : null;
	}

	public static function inject( $t ) {
		if ( ! is_object( $t ) || empty( RSPC_Source::settings()['check_updates'] ) ) {
			return $t;
		}
		$basename = plugin_basename( RSPC_FILE );
		$l        = self::latest();
		$info     = (object) array( 'id' => 'github.com/qrussell/redstonepanel/' . $basename, 'slug' => 'redstonepanel-community', 'plugin' => $basename,
			'new_version' => $l ? $l['version'] : RSPC_VERSION, 'url' => 'https://redstonepanel.cielocloud.org', 'package' => $l ? $l['url'] : '' );
		if ( $l && version_compare( $l['version'], RSPC_VERSION, '>' ) ) {
			$t->response[ $basename ] = $info;
		} else {
			$t->no_update[ $basename ] = $info;
		}
		return $t;
	}

	public static function details( $res, $action, $args ) {
		if ( 'plugin_information' !== $action || empty( $args->slug ) || 'redstonepanel-community' !== $args->slug ) {
			return $res;
		}
		$l    = self::latest();
		$head = get_file_data( RSPC_FILE, array( 'requires' => 'Requires at least', 'requires_php' => 'Requires PHP' ) );
		$log  = 'https://github.com/qrussell/redstonepanel/blob/main/packaging/wordpress/CHANGELOG.md';
		return (object) array( 'name' => 'RedstonePanel Community', 'slug' => 'redstonepanel-community', 'version' => $l ? $l['version'] : RSPC_VERSION,
			'author' => 'RedstonePanel', 'homepage' => 'https://redstonepanel.cielocloud.org', 'download_link' => $l ? $l['url'] : '',
			'requires' => $head['requires'], 'requires_php' => $head['requires_php'],
			'sections' => array(
				'description' => 'Shows your RedstonePanel community page on any WordPress page.',
				'changelog'   => '<p>What changed in each version of the plugin: <a href="' . esc_url( $log ) . '" target="_blank" rel="noopener noreferrer">plugin changelog</a>.</p>'
					. ( $l && $l['page'] ? '<p>Released with <a href="' . esc_url( $l['page'] ) . '" target="_blank" rel="noopener noreferrer">this RedstonePanel release</a>.</p>' : '' ),
			) );
	}
}
