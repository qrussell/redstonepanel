<?php
/** Draws the community page. Every value is escaped here; no HTML from the data is ever printed. */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class RSPC_Render {
	const STATES = array(
		'online'   => array( 'on', 'Online' ),
		'starting' => array( 'wait', 'Starting' ),
		'stopping' => array( 'wait', 'Stopping' ),
		'sleeping' => array( 'sleep', 'Asleep' ),
		'stopped'  => array( 'off', 'Offline' ),
		'offline'  => array( 'off', 'Offline' ),
		'closed'   => array( 'off', 'Closed' ),
	);

	/** The page sections, in order. Each can also be used alone (shortcode, block, Divi element). */
	const SECTIONS = array(
		'header'        => 'Header (name, tagline, logo, Discord button)',
		'welcome'       => 'Welcome text',
		'discord'       => 'Discord button',
		'steps'         => 'Get started steps',
		'servers'       => 'Servers',
		'announcements' => 'Announcements',
		'rules'         => 'Rules',
		'faq'           => 'Questions',
		'updated'       => 'Last updated line',
	);

	public static function defaults() {
		return array( 'layout' => 'auto', 'servers' => '', 'header' => 'yes', 'steps' => 'yes', 'discord' => 'yes',
			'announcements' => 'yes', 'rules' => 'yes', 'faq' => 'yes', 'welcome' => 'yes', 'updated' => 'yes', 'credit' => 'yes', 'connect' => 'yes', 'style' => '',
			'heading' => 'yes', 'addresses' => 'yes', 'copy' => 'yes', 'status' => 'yes', 'join' => 'yes', 'limit' => '0' );
	}

	private static function on( $v ) {
		return ! in_array( strtolower( (string) $v ), array( 'no', 'false', '0', 'off' ), true );
	}

	private static function paragraphs( $t ) {
		$o = '';
		foreach ( preg_split( "/\n\s*\n/", (string) $t ) as $p ) {
			if ( '' !== trim( $p ) ) {
				$o .= '<p>' . esc_html( trim( $p ) ) . '</p>';
			}
		}
		return $o;
	}

	private static function copy_row( $label, $value, $copy ) {
		return '<div class="rpc-row"><span class="rpc-label">' . esc_html( $label ) . '</span><code>' . esc_html( $value ) . '</code>'
			. ( $copy ? '<button type="button" class="rpc-copy" data-rpc-copy="' . esc_attr( $value ) . '" aria-label="' . esc_attr( 'Copy ' . $label ) . '">Copy</button>' : '' ) . '</div>';
	}

	private static function pill( $status ) {
		if ( ! isset( self::STATES[ $status ] ) ) {
			return '';
		}
		list( $cls, $label ) = self::STATES[ $status ];
		return '<span class="rpc-pill rpc-' . esc_attr( $cls ) . '" data-rpc-pill>' . esc_html( $label ) . '</span>';
	}

	public static function server_card( $s, $d, $a = array() ) {
		$a    = array_merge( self::defaults(), $a );
		$bits = array_filter( array( $s['edition'], $s['loader'], $s['version'] ) );
		$html = '<article class="rpc-server" data-rpc-title="' . esc_attr( $s['title'] ) . '"><header' . ( self::on( $a['status'] ) ? '' : ' data-rpc-status="off"' ) . '><div><h3>' . esc_html( $s['title'] ) . '</h3>'
			. '<span class="rpc-muted">' . esc_html( implode( ' · ', $bits ) ) . '</span></div>' . ( self::on( $a['status'] ) ? self::pill( $s['status'] ) : '' ) . '</header>';
		if ( self::on( $a['status'] ) ) {
			$html .= '<span class="rpc-muted" data-rpc-players>' . ( $s['players'] && $s['players']['max'] > 0 ? (int) $s['players']['online'] . '/' . (int) $s['players']['max'] . ' online' : '' ) . '</span>';
		}
		$copy = self::on( $a['copy'] );
		if ( self::on( $a['addresses'] ) ) {
			if ( $s['java'] ) {
				$html .= self::copy_row( 'Java address', $s['java'], $copy );
			}
			if ( $s['bedrock'] ) {
				$html .= self::copy_row( 'Bedrock address', $s['bedrock']['host'], $copy );
				if ( '' !== $s['bedrock']['port'] ) {
					$html .= self::copy_row( 'Bedrock port', $s['bedrock']['port'], $copy );
				}
			}
		}
		if ( self::on( $a['join'] ) && $s['join_path'] && $d['join_base'] ) {
			$html .= '<p><a class="rpc-btn" href="' . esc_url( $d['join_base'] . $s['join_path'], array( 'https' ) ) . '" rel="noopener">How to join</a></p>';
		}
		return $html . '</article>';
	}

	private static function title( $text, $a ) {
		return self::on( $a['heading'] ) ? '<h3>' . esc_html( $text ) . '</h3>' : '';
	}

	private static function discord_button( $d, $primary = true ) {
		return $d['discord_url'] ? '<a class="rpc-btn' . ( $primary ? ' rpc-primary' : '' ) . '" href="' . esc_url( $d['discord_url'], array( 'https' ) ) . '" rel="noopener noreferrer">Join our Discord</a>' : '';
	}

	/** One section's HTML (no outer wrapper); '' when it has nothing to show. */
	public static function section( $name, $res, $a ) {
		$a = array_merge( self::defaults(), array_map( 'strval', (array) $a ) );
		$d = $res['data'];
		switch ( $name ) {
			case 'header':
				$h    = '<header class="rpc-hero">';
				$name = $d['name'] ? $d['name'] : 'Our Minecraft community';
				$img  = 'image' === $d['logo_mode'] && $d['logo'];
				if ( $img ) {
					$h .= '<img class="rpc-logo" src="' . esc_url( $d['logo'], array( 'https' ) ) . '" alt="' . ( $d['logo_name'] ? '' : esc_attr( $name ) ) . '" loading="lazy">';
				}
				if ( ! $img || $d['logo_name'] ) {
					$h .= '<h2' . ( 'text' === $d['logo_mode'] ? ' class="rpc-wordmark"' : '' ) . '>' . esc_html( $name ) . '</h2>';
				}
				if ( $d['tagline'] ) {
					$h .= '<p class="rpc-tagline">' . esc_html( $d['tagline'] ) . '</p>';
				}
				if ( self::on( $a['discord'] ) && $d['discord_url'] ) {
					$h .= '<p>' . self::discord_button( $d ) . '</p>';
				}
				return $h . '</header>';
			case 'welcome':
				return $d['welcome'] ? '<section class="rpc-card">' . self::paragraphs( $d['welcome'] ) . '</section>' : '';
			case 'discord':
				return $d['discord_url'] ? '<p class="rpc-discord">' . self::discord_button( $d ) . '</p>' : '';
			case 'steps':
				if ( ! $d['discord_url'] || ! $d['show_steps'] ) {
					return '';
				}
				return '<section class="rpc-card">' . self::title( 'Get started', $a ) . '<ol><li>Join the Discord with the button above.</li>'
					. '<li>Link your Minecraft name there when the bot asks (or type <code>/minecraft</code>).</li>'
					. '<li>Wait for approval if the Discord says you need it; you are whitelisted automatically.</li>'
					. '<li>Pick a server below and add its address in Minecraft.</li></ol></section>';
			case 'servers':
				$want  = array_filter( array_map( 'trim', explode( ',', strtolower( $a['servers'] ) ) ) );
				$limit = max( 0, (int) $a['limit'] );
				$cards = '';
				$n     = 0;
				foreach ( $d['servers'] as $sv ) {
					if ( $want && ! in_array( strtolower( $sv['title'] ), $want, true ) ) {
						continue;
					}
					if ( $limit && ++$n > $limit ) {
						break;
					}
					$cards .= self::server_card( $sv, $d, $a );
				}
				$note = ( self::on( $a['connect'] ) && $d['connect_note'] ) ? '<div class="rpc-connect"><h4>Ports and how to connect</h4>' . self::paragraphs( $d['connect_note'] ) . '</div>' : '';
				return '<section class="rpc-card rpc-servers">' . self::title( 'Servers', $a ) . ( $cards ? '<div class="rpc-grid">' . $cards . '</div>' : '<p>No servers are shown yet.</p>' ) . $note . '</section>';
			case 'announcements':
				if ( ! $d['announcements'] ) {
					return '';
				}
				$limit = max( 0, (int) $a['limit'] );
				$h     = '<section class="rpc-card">' . self::title( 'Announcements', $a ) . '<ul class="rpc-news">';
				foreach ( $limit ? array_slice( $d['announcements'], 0, $limit ) : $d['announcements'] as $n ) {
					$h .= '<li><p>' . esc_html( $n['text'] ) . '</p><span class="rpc-muted">' . esc_html( trim( $n['author'] . ( $n['at'] ? ' · ' . $n['at'] : '' ), ' ·' ) ) . '</span></li>';
				}
				return $h . '</ul></section>';
			case 'rules':
				if ( ! $d['rules'] ) {
					return '';
				}
				$h = '<section class="rpc-card">' . self::title( 'Rules', $a ) . '<ol class="rpc-rules">';
				foreach ( $d['rules'] as $r ) {
					$h .= '<li>' . esc_html( $r ) . '</li>';
				}
				return $h . '</ol></section>';
			case 'faq':
				if ( ! $d['faq'] ) {
					return '';
				}
				$h = '<section class="rpc-card">' . self::title( 'Questions', $a );
				foreach ( $d['faq'] as $f ) {
					$h .= '<details><summary>' . esc_html( $f['q'] ) . '</summary>' . self::paragraphs( $f['a'] ) . '</details>';
				}
				return $h . '</section>';
			case 'updated':
				return self::updated_line( $res );
		}
		return '';
	}

	/** The outer element: look classes + the data the live-refresh script reads. */
	public static function wrap( $inner, $res, $a, $extra = '' ) {
		$a      = array_merge( self::defaults(), array_map( 'strval', (array) $a ) );
		$d      = $res['data'];
		$style  = '' !== $a['style'] ? $a['style'] : RSPC_Source::settings()['style'];
		// "auto" (the default) follows the layout picked in the panel; "fit" is as many columns as fit
		$layout = in_array( $a['layout'], array( 'grid-1', 'grid-2', 'grid-3', 'grid-4', 'list', 'fit' ), true ) ? $a['layout'] : ( isset( $d['layout'] ) ? $d['layout'] : 'auto' );
		$layout = 'auto' === $layout ? 'fit' : $layout;
		$look   = 'theme' !== $style ? 'rpc-t-' . $d['template'] . ' rpc-a-' . $d['accent'] : 'rpc-theme';
		$live   = function_exists( 'rest_url' ) ? ' data-rpc-url="' . esc_url( rest_url( 'redstonepanel/v1/community' ), array( 'https', 'http' ) ) . '" data-rpc-every="30"' : '';
		return '<div class="' . esc_attr( trim( 'rpc-community ' . $look . ' rpc-l-' . $layout . ' ' . $extra ) ) . '" data-rpc-root' . $live . '>' . $inner . '</div>';
	}

	private static function unavailable() {
		return '<div class="rpc-community rpc-theme"><p class="rpc-note">The community page is unavailable right now. Please try again in a few minutes.</p></div>';
	}

	/** Old saved copies and backups have no live status: hide it. */
	private static function prepare( $res ) {
		if ( 'live' !== $res['source'] ) {
			foreach ( $res['data']['servers'] as $i => $sv ) {
				$res['data']['servers'][ $i ]['status']  = '';
				$res['data']['servers'][ $i ]['players'] = null;
			}
		}
		return $res;
	}

	/** One section on its own (shortcode / block / Divi element). */
	public static function single( $name, $res, $atts = array() ) {
		if ( ! $res || ! isset( self::SECTIONS[ $name ] ) ) {
			return self::unavailable();
		}
		$res = self::prepare( $res );
		$in  = self::section( $name, $res, $atts );
		return '' === $in ? '' : self::wrap( $in, $res, $atts, 'rpc-single rpc-sec-' . $name );
	}

	/** $res = RSPC_Source::get() result (or null). The whole page. */
	public static function page( $res, $atts = array() ) {
		$a = array_merge( self::defaults(), array_map( 'strval', (array) $atts ) );
		if ( ! $res ) {
			return self::unavailable();
		}
		$res = self::prepare( $res );
		$in  = '';
		foreach ( array( 'header' => 'header', 'welcome' => 'welcome', 'steps' => 'steps', 'servers' => '', 'announcements' => 'announcements', 'rules' => 'rules', 'faq' => 'faq' ) as $name => $switch ) {
			if ( '' === $switch || self::on( $a[ $switch ] ) ) {
				$in .= self::section( $name, $res, $a );
			}
		}
		if ( self::on( $a['updated'] ) ) {
			$in .= self::updated_line( $res );
		}
		if ( $res['data']['referral'] && self::on( $a['credit'] ) && ! empty( RSPC_Source::settings()['credit'] ) ) {
			$in .= '<footer class="rpc-foot">Community page by <a href="https://redstonepanel.cielocloud.org" rel="noopener noreferrer">RedstonePanel</a>.</footer>';
		}
		return self::wrap( $in, $res, $a );
	}

	public static function updated_line( $res ) {
		$when = wp_date( get_option( 'date_format' ) . ' ' . get_option( 'time_format' ), $res['at'] );
		$how  = array( 'live' => 'live from the server panel', 'backup' => 'from the backup copy; live status is unavailable', 'cache' => 'from the last saved copy; the panel could not be reached', 'backup-cache' => 'from the last saved backup copy; live status is unavailable' );
		$src  = isset( $how[ $res['source'] ] ) ? $how[ $res['source'] ] : '';
		return '<p class="rpc-updated rpc-src-' . esc_attr( $res['source'] ) . '">Last updated <time data-rpc-updated="' . (int) $res['at'] . '">' . esc_html( $when ) . '</time> (<span data-rpc-source>' . esc_html( $src ) . '</span>)</p>';
	}

	/** Data for the live-refresh script: only what changes. */
	public static function live( $res ) {
		if ( ! $res ) {
			return array( 'ok' => false );
		}
		$rows = array();
		foreach ( $res['data']['servers'] as $s ) {
			$st = isset( self::STATES[ $s['status'] ] ) ? self::STATES[ $s['status'] ] : null;
			$rows[] = array( 'title' => $s['title'], 'status' => $st ? $st[0] : '', 'label' => $st ? $st[1] : '',
				'players' => ( $s['players'] && $s['players']['max'] > 0 ) ? (int) $s['players']['online'] . '/' . (int) $s['players']['max'] . ' online' : '' );
		}
		return array( 'ok' => true, 'at' => (int) $res['at'], 'source' => $res['source'], 'servers' => $rows );
	}
}
