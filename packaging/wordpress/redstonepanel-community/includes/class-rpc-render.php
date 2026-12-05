<?php
/** Draws the community page. Every value is escaped here; no HTML from the data is ever printed. */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class RPC_Render {
	const STATES = array(
		'online'   => array( 'on', 'Online' ),
		'starting' => array( 'wait', 'Starting' ),
		'sleeping' => array( 'wait', 'Sleeping' ),
		'stopped'  => array( 'off', 'Offline' ),
		'offline'  => array( 'off', 'Offline' ),
	);

	public static function defaults() {
		return array( 'layout' => 'auto', 'servers' => '', 'header' => 'yes', 'steps' => 'yes', 'discord' => 'yes',
			'announcements' => 'yes', 'rules' => 'yes', 'faq' => 'yes', 'style' => '' );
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

	private static function copy_row( $label, $value ) {
		return '<div class="rpc-row"><span class="rpc-label">' . esc_html( $label ) . '</span><code>' . esc_html( $value ) . '</code>'
			. '<button type="button" class="rpc-copy" data-rpc-copy="' . esc_attr( $value ) . '" aria-label="' . esc_attr( 'Copy ' . $label ) . '">Copy</button></div>';
	}

	private static function pill( $status ) {
		if ( ! isset( self::STATES[ $status ] ) ) {
			return '';
		}
		list( $cls, $label ) = self::STATES[ $status ];
		return '<span class="rpc-pill rpc-' . esc_attr( $cls ) . '" data-rpc-pill>' . esc_html( $label ) . '</span>';
	}

	public static function server_card( $s, $d ) {
		$bits = array_filter( array( $s['edition'], $s['loader'], $s['version'] ) );
		$html = '<article class="rpc-server" data-rpc-title="' . esc_attr( $s['title'] ) . '"><header><div><h3>' . esc_html( $s['title'] ) . '</h3>'
			. '<span class="rpc-muted">' . esc_html( implode( ' · ', $bits ) ) . '</span></div>' . self::pill( $s['status'] ) . '</header>';
		if ( $s['players'] && $s['players']['max'] > 0 ) {
			$html .= '<span class="rpc-muted" data-rpc-players>' . (int) $s['players']['online'] . '/' . (int) $s['players']['max'] . ' online</span>';
		} else {
			$html .= '<span class="rpc-muted" data-rpc-players></span>';
		}
		if ( $s['java'] ) {
			$html .= self::copy_row( 'Java address', $s['java'] );
		}
		if ( $s['bedrock'] ) {
			$html .= self::copy_row( 'Bedrock address', $s['bedrock']['host'] );
			if ( '' !== $s['bedrock']['port'] ) {
				$html .= self::copy_row( 'Bedrock port', $s['bedrock']['port'] );
			}
		}
		if ( $s['join_path'] && $d['join_base'] ) {
			$html .= '<p><a class="rpc-btn" href="' . esc_url( $d['join_base'] . $s['join_path'], array( 'https' ) ) . '" rel="noopener">How to join</a></p>';
		}
		return $html . '</article>';
	}

	/** $res = RPC_Source::get() result (or null). */
	public static function page( $res, $atts = array() ) {
		$a = array_merge( self::defaults(), array_map( 'strval', (array) $atts ) );
		if ( ! $res ) {
			return '<div class="rpc-community rpc-theme"><p class="rpc-note">The community page is unavailable right now. Please try again in a few minutes.</p></div>';
		}
		$d      = $res['data'];
		if ( 'live' !== $res['source'] ) { // a saved or backup copy: its status would be old news
			foreach ( $d['servers'] as $i => $sv ) {
				$d['servers'][ $i ]['status']  = '';
				$d['servers'][ $i ]['players'] = null;
			}
		}
		$style  = '' !== $a['style'] ? $a['style'] : RPC_Source::settings()['style'];
		$panel  = 'theme' !== $style;
		$layout = in_array( $a['layout'], array( 'grid-1', 'grid-2', 'grid-3', 'grid-4', 'list', 'auto' ), true ) ? $a['layout'] : 'auto';
		$cls    = 'rpc-community ' . ( $panel ? 'rpc-t-' . $d['template'] . ' rpc-a-' . $d['accent'] : 'rpc-theme' ) . ' rpc-l-' . $layout;
		$live   = function_exists( 'rest_url' ) ? ' data-rpc-url="' . esc_url( rest_url( 'redstonepanel/v1/community' ), array( 'https', 'http' ) ) . '" data-rpc-every="30"' : '';
		$h      = '<div class="' . esc_attr( $cls ) . '" data-rpc-root' . $live . '>';
		$url    = self::on( $a['discord'] ) ? $d['discord_url'] : '';

		if ( self::on( $a['header'] ) ) {
			$h .= '<header class="rpc-hero">';
			if ( $d['logo'] ) {
				$h .= '<img class="rpc-logo" src="' . esc_url( $d['logo'], array( 'https' ) ) . '" alt="" loading="lazy">';
			}
			$h .= '<h2>' . esc_html( $d['name'] ? $d['name'] : 'Our Minecraft community' ) . '</h2>';
			if ( $d['tagline'] ) {
				$h .= '<p class="rpc-tagline">' . esc_html( $d['tagline'] ) . '</p>';
			}
			if ( $url ) {
				$h .= '<p><a class="rpc-btn rpc-primary" href="' . esc_url( $url, array( 'https' ) ) . '" rel="noopener noreferrer">Join our Discord</a></p>';
			}
			$h .= '</header>';
		}
		if ( $d['welcome'] ) {
			$h .= '<section class="rpc-card">' . self::paragraphs( $d['welcome'] ) . '</section>';
		}
		if ( $url && $d['show_steps'] && self::on( $a['steps'] ) ) {
			$h .= '<section class="rpc-card"><h3>Get started</h3><ol><li>Join the Discord with the button above.</li>'
				. '<li>Link your Minecraft name there when the bot asks (or type <code>/minecraft</code>).</li>'
				. '<li>Wait for approval if the Discord says you need it; you are whitelisted automatically.</li>'
				. '<li>Pick a server below and add its address in Minecraft.</li></ol></section>';
		}
		$want = array_filter( array_map( 'trim', explode( ',', strtolower( $a['servers'] ) ) ) );
		$cards = '';
		foreach ( $d['servers'] as $s ) {
			if ( $want && ! in_array( strtolower( $s['title'] ), $want, true ) ) {
				continue;
			}
			$cards .= self::server_card( $s, $d );
		}
		$h .= '<section class="rpc-card rpc-servers"><h3>Servers</h3>' . ( $cards ? '<div class="rpc-grid">' . $cards . '</div>' : '<p>No servers are shown yet.</p>' ) . '</section>';
		if ( self::on( $a['announcements'] ) && $d['announcements'] ) {
			$h .= '<section class="rpc-card"><h3>Announcements</h3><ul class="rpc-news">';
			foreach ( $d['announcements'] as $n ) {
				$h .= '<li><p>' . esc_html( $n['text'] ) . '</p><span class="rpc-muted">' . esc_html( trim( $n['author'] . ( $n['at'] ? ' · ' . $n['at'] : '' ), ' ·' ) ) . '</span></li>';
			}
			$h .= '</ul></section>';
		}
		if ( self::on( $a['rules'] ) && $d['rules'] ) {
			$h .= '<section class="rpc-card"><h3>Rules</h3><ol class="rpc-rules">';
			foreach ( $d['rules'] as $r ) {
				$h .= '<li>' . esc_html( $r ) . '</li>';
			}
			$h .= '</ol></section>';
		}
		if ( self::on( $a['faq'] ) && $d['faq'] ) {
			$h .= '<section class="rpc-card"><h3>Questions</h3>';
			foreach ( $d['faq'] as $f ) {
				$h .= '<details><summary>' . esc_html( $f['q'] ) . '</summary>' . self::paragraphs( $f['a'] ) . '</details>';
			}
			$h .= '</section>';
		}
		$h .= self::updated_line( $res );
		if ( $d['referral'] ) {
			$h .= '<footer class="rpc-foot">Community page by <a href="https://redstonepanel.cielocloud.org" rel="noopener noreferrer">RedstonePanel</a>.</footer>';
		}
		return $h . '</div>';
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
