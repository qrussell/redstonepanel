<?php
/** Wires everything into WordPress: settings page, shortcode, block, live-refresh route. */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class RPC_Plugin {
	public static function init() {
		add_shortcode( 'redstonepanel_community', array( __CLASS__, 'shortcode' ) );
		foreach ( array_keys( RPC_Render::SECTIONS ) as $name ) {
			add_shortcode( 'redstonepanel_community_' . $name, function ( $atts ) use ( $name ) {
				return self::section_output( $name, (array) $atts );
			} );
		}
		add_action( 'init', array( __CLASS__, 'register_block' ) );
		// Divi's builder (4, and 5 in compatibility mode): the elements load only when it does
		add_action( 'et_builder_ready', function () {
			if ( class_exists( 'ET_Builder_Module' ) ) {
				require_once RPC_DIR . 'includes/divi/class-rpc-divi.php';
			}
		} );
		// native Divi 5 modules: these hooks only fire when Divi 5 is there
		add_action( 'divi_module_library_modules_dependency_tree', function ( $tree ) {
			require_once RPC_DIR . 'includes/divi5/class-rpc-divi5.php';
			\RPC\Divi5\register( $tree );
		} );
		add_action( 'divi_visual_builder_assets_before_enqueue_scripts', array( __CLASS__, 'divi5_builder_assets' ) );
		add_action( 'rest_api_init', array( __CLASS__, 'register_rest' ) );
		add_action( 'wp_enqueue_scripts', array( __CLASS__, 'register_assets' ) );
		// the Divi visual builder shows server-rendered previews: it needs the styles too
		add_action( 'wp_enqueue_scripts', function () {
			if ( function_exists( 'et_core_is_fb_enabled' ) && et_core_is_fb_enabled() ) {
				self::enqueue();
			}
		}, 20 );
		add_action( 'admin_menu', array( __CLASS__, 'menu' ) );
		add_action( 'admin_init', array( __CLASS__, 'register_settings' ) );
		add_action( 'admin_post_rpc_refresh', array( __CLASS__, 'handle_refresh' ) );
		add_filter( 'plugin_action_links_' . plugin_basename( RPC_FILE ), array( __CLASS__, 'links' ) );
		RPC_Updater::init();
	}

	public static function register_assets() {
		wp_register_style( 'rpc-community', RPC_URL . 'assets/community.css', array(), RPC_VERSION );
		wp_register_script( 'rpc-community', RPC_URL . 'assets/community.js', array(), RPC_VERSION, true );
	}

	public static function enqueue_assets() {
		self::enqueue();
	}

	private static function enqueue() {
		wp_enqueue_style( 'rpc-community' );
		wp_enqueue_script( 'rpc-community' );
	}

	public static function shortcode( $atts ) {
		self::enqueue();
		$atts = shortcode_atts( RPC_Render::defaults(), $atts, 'redstonepanel_community' );
		return RPC_Render::page( RPC_Source::get(), $atts );
	}

	public static function register_block() {
		register_block_type( RPC_DIR . 'block', array( 'render_callback' => array( __CLASS__, 'render_block' ) ) );
		// one block per section: add, hide and style the parts on their own
		$asset = include RPC_DIR . 'block/sections.asset.php';
		wp_register_script( 'rpc-sections-editor', RPC_URL . 'block/sections.js', $asset['dependencies'], $asset['version'], true );
		wp_add_inline_script( 'rpc-sections-editor', 'window.rpcSections=' . wp_json_encode( array( 'sections' => RPC_Render::SECTIONS ) ) . ';', 'before' );
		foreach ( array_keys( RPC_Render::SECTIONS ) as $name ) {
			register_block_type( 'redstonepanel/' . $name, array(
				'api_version'     => 3,
				'editor_script'   => 'rpc-sections-editor',
				'attributes'      => array(
					'style' => array( 'type' => 'string', 'default' => '' ), 'layout' => array( 'type' => 'string', 'default' => 'auto' ),
					'servers' => array( 'type' => 'string', 'default' => '' ), 'limit' => array( 'type' => 'number', 'default' => 0 ),
					'heading' => array( 'type' => 'boolean', 'default' => true ), 'discord' => array( 'type' => 'boolean', 'default' => true ),
					'addresses' => array( 'type' => 'boolean', 'default' => true ), 'copy' => array( 'type' => 'boolean', 'default' => true ),
					'status' => array( 'type' => 'boolean', 'default' => true ), 'join' => array( 'type' => 'boolean', 'default' => true ),
				),
				'render_callback' => function ( $attrs ) use ( $name ) {
					$map = array();
					foreach ( (array) $attrs as $k => $v ) {
						$map[ $k ] = is_bool( $v ) ? ( $v ? 'yes' : 'no' ) : $v;
					}
					return self::section_output( $name, $map );
				},
			) );
		}
	}

	public static function section_output( $name, $atts ) {
		self::enqueue();
		return RPC_Render::single( $name, RPC_Source::get(), array_merge( RPC_Render::defaults(), $atts ) );
	}

	public static function render_block( $attrs ) {
		self::enqueue();
		$map = array();
		foreach ( array( 'layout', 'style', 'servers' ) as $k ) {
			if ( isset( $attrs[ $k ] ) ) {
				$map[ $k ] = $attrs[ $k ];
			}
		}
		foreach ( array( 'header', 'steps', 'announcements', 'rules', 'faq' ) as $k ) {
			if ( isset( $attrs[ $k ] ) ) {
				$map[ $k ] = $attrs[ $k ] ? 'yes' : 'no';
			}
		}
		return RPC_Render::page( RPC_Source::get(), $map );
	}

	public static function register_rest() {
		self::register_preview_route();
		register_rest_route( 'redstonepanel/v1', '/community', array(
			'methods'             => 'GET',
			'permission_callback' => '__return_true',
			'callback'            => function () {
				$r = new WP_REST_Response( RPC_Render::live( RPC_Source::get() ) );
				$r->header( 'Cache-Control', 'public, max-age=15' );
				return $r;
			},
		) );
	}

	public static function divi5_builder_assets() {
		$meta = array();
		foreach ( array_keys( RPC_Render::SECTIONS ) as $section ) {
			$dir = RPC_DIR . 'divi5/' . $section . '/';
			$m   = json_decode( (string) file_get_contents( $dir . 'module.json' ), true );
			$d   = json_decode( (string) file_get_contents( $dir . 'module-default-render-attributes.json' ), true );
			$meta[ $section ] = array( 'metadata' => $m, 'defaultAttrs' => $d ? $d : new stdClass() );
		}
		wp_register_script( 'rpc-divi5', RPC_URL . 'divi5/rpc-divi5.js', array( 'divi-module', 'divi-module-utils', 'divi-module-library', 'divi-vendor-react', 'divi-vendor-wp-hooks', 'wp-api-fetch' ), RPC_VERSION, true );
		wp_add_inline_script( 'rpc-divi5', 'window.rpcDivi5=' . wp_json_encode( array( 'modules' => $meta ) ) . ';', 'before' );
		wp_enqueue_script( 'rpc-divi5' );
		wp_enqueue_style( 'rpc-community' );
	}

	public static function register_preview_route() {
		register_rest_route( 'redstonepanel/v1', '/preview', array(
			'methods'             => 'GET',
			'permission_callback' => function () {
				return current_user_can( 'edit_posts' );
			},
			'callback'            => function ( $req ) {
				$section = (string) $req->get_param( 'section' );
				$raw     = json_decode( (string) $req->get_param( 'atts' ), true );
				$atts    = array();
				foreach ( is_array( $raw ) ? $raw : array() as $k => $v ) {
					$k = preg_replace( '/[^a-z_]/', '', (string) $k );
					$atts[ 'look' === $k ? 'style' : $k ] = ( 'on' === $v ) ? 'yes' : ( 'off' === $v ? 'no' : (string) $v );
				}
				return array( 'html' => RPC_Render::single( $section, RPC_Source::get(), array_merge( RPC_Render::defaults(), $atts ) ) );
			},
		) );
	}

	// ---- admin ------------------------------------------------------------------------------
	public static function links( $l ) {
		array_unshift( $l, '<a href="' . esc_url( admin_url( 'options-general.php?page=rpc-community' ) ) . '">Settings</a>' );
		return $l;
	}

	public static function menu() {
		add_options_page( 'RedstonePanel Community', 'RedstonePanel Community', 'manage_options', 'rpc-community', array( __CLASS__, 'settings_page' ) );
	}

	public static function register_settings() {
		register_setting( 'rpc', 'rpc_settings', array( 'type' => 'array', 'sanitize_callback' => array( __CLASS__, 'sanitize' ), 'default' => array() ) );
	}

	public static function sanitize( $in ) {
		$in    = is_array( $in ) ? $in : array();
		$panel = isset( $in['panel_url'] ) ? trim( wp_unslash( $in['panel_url'] ) ) : '';
		$back  = isset( $in['backup_url'] ) ? trim( wp_unslash( $in['backup_url'] ) ) : '';
		$pn    = RPC_Data::normalize_panel_url( $panel );
		$bn    = RPC_Data::normalize_backup_url( $back );
		if ( '' !== $panel && '' === $pn ) {
			add_settings_error( 'rpc_settings', 'panel', 'The panel address must be a web address that starts with https:// (for example minecraft.example.org).' );
		}
		if ( '' !== $back && '' === $bn ) {
			add_settings_error( 'rpc_settings', 'backup', 'The backup address must start with https://.' );
		}
		delete_option( 'rpc_status' );
		return array(
			'panel_url'     => $pn,
			'backup_url'    => $bn,
			'ttl'           => max( 10, min( 3600, (int) ( isset( $in['ttl'] ) ? $in['ttl'] : 30 ) ) ),
			'style'         => ( isset( $in['style'] ) && 'theme' === $in['style'] ) ? 'theme' : 'panel',
			'check_updates' => empty( $in['check_updates'] ) ? 0 : 1,
		);
	}

	public static function handle_refresh() {
		if ( ! current_user_can( 'manage_options' ) ) {
			wp_die( 'Not allowed.' );
		}
		check_admin_referer( 'rpc_refresh' );
		RPC_Source::get( true );
		wp_safe_redirect( admin_url( 'options-general.php?page=rpc-community&tested=1' ) );
		exit;
	}

	private static function ago( $t ) {
		if ( ! $t ) {
			return 'never';
		}
		return human_time_diff( $t, time() ) . ' ago (' . wp_date( get_option( 'date_format' ) . ' ' . get_option( 'time_format' ), $t ) . ')';
	}

	public static function status_box() {
		$st  = RPC_Source::status();
		$s   = RPC_Source::settings();
		if ( '' === $s['panel_url'] && '' === $s['backup_url'] ) {
			return '<div class="notice notice-warning inline"><p><strong>Not set up yet.</strong> Enter your panel address below.</p></div>';
		}
		$age  = $st['last_success'] ? time() - $st['last_success'] : PHP_INT_MAX;
		$serv = $st['serving'];
		if ( 'live' === $serv && $age < max( 300, 5 * (int) $s['ttl'] ) ) {
			$cls = 'notice-success'; $head = 'Working: the page is showing live data.';
		} elseif ( in_array( $serv, array( 'backup', 'backup-cache' ), true ) ) {
			$cls = 'notice-warning'; $head = 'The panel can\'t be reached: the page is showing the backup copy.';
		} elseif ( 'cache' === $serv ) {
			$cls = 'notice-warning'; $head = 'The panel can\'t be reached: the page is showing the last saved copy.';
		} elseif ( 'nothing' === $serv ) {
			$cls = 'notice-error'; $head = 'Not working: the page has no data to show.';
		} else {
			$cls = 'notice-info'; $head = 'Waiting for the first visit. Press "Check now" to test.';
		}
		$h  = '<div class="notice ' . esc_attr( $cls ) . ' inline" style="padding:12px 16px"><p style="font-size:15px"><strong>' . esc_html( $head ) . '</strong></p><table class="widefat striped" style="max-width:640px"><tbody>';
		$h .= '<tr><td>Last successful update</td><td><strong>' . esc_html( self::ago( $st['last_success'] ) ) . '</strong></td></tr>';
		$h .= '<tr><td>Last attempt</td><td>' . esc_html( self::ago( $st['last_attempt'] ) ) . '</td></tr>';
		$h .= '<tr><td>Showing</td><td>' . esc_html( array( 'live' => 'Live panel', 'backup' => 'Backup copy (fresh)', 'cache' => 'Saved copy of the panel (stale)', 'backup-cache' => 'Saved backup copy (stale)', 'nothing' => 'Nothing', '' => 'Not checked yet' )[ $serv ] ) . '</td></tr>';
		$h .= '<tr><td>Servers on the page</td><td>' . (int) $st['servers'] . '</td></tr>';
		if ( $st['error'] ) {
			$h .= '<tr><td>Last problem</td><td>' . esc_html( $st['error'] ) . '</td></tr>';
		}
		return $h . '</tbody></table></div>';
	}

	public static function settings_page() {
		if ( ! current_user_can( 'manage_options' ) ) {
			return;
		}
		$s = RPC_Source::settings();
		echo '<div class="wrap"><h1>RedstonePanel Community</h1>';
		settings_errors();
		echo self::status_box();
		echo '<form method="post" action="' . esc_url( admin_url( 'admin-post.php' ) ) . '" style="margin:12px 0"><input type="hidden" name="action" value="rpc_refresh">';
		wp_nonce_field( 'rpc_refresh' );
		submit_button( 'Check now', 'secondary', 'submit', false );
		echo '</form><form method="post" action="options.php">';
		settings_fields( 'rpc' );
		echo '<table class="form-table" role="presentation">';
		echo '<tr><th><label for="rpc_panel">Panel address</label></th><td><input id="rpc_panel" class="regular-text" name="rpc_settings[panel_url]" value="' . esc_attr( $s['panel_url'] ) . '" placeholder="minecraft.example.org">'
			. '<p class="description">The address of your panel\'s join site. A domain is enough; the plugin adds <code>/join/_community.json</code>. Turn the Community page on in the panel first (Public pages).</p></td></tr>';
		echo '<tr><th><label for="rpc_backup">Backup address (optional)</label></th><td><input id="rpc_backup" class="regular-text" name="rpc_settings[backup_url]" value="' . esc_attr( $s['backup_url'] ) . '" placeholder="https://github.com/you/site/blob/main/community.json">'
			. '<p class="description">Where the panel saves its summary in GitHub or GitLab. Used when the panel can\'t be reached. Without it, the plugin shows its own last saved copy.</p></td></tr>';
		echo '<tr><th><label for="rpc_ttl">Refresh every (seconds)</label></th><td><input id="rpc_ttl" type="number" min="10" max="3600" name="rpc_settings[ttl]" value="' . (int) $s['ttl'] . '"></td></tr>';
		echo '<tr><th>Look</th><td><label><input type="radio" name="rpc_settings[style]" value="panel"' . checked( 'theme' !== $s['style'], true, false ) . '> Use the panel\'s style and colour</label><br>'
			. '<label><input type="radio" name="rpc_settings[style]" value="theme"' . checked( 'theme' === $s['style'], true, false ) . '> Match my theme</label></td></tr>';
		echo '<tr><th>Plugin updates</th><td><label><input type="checkbox" name="rpc_settings[check_updates]" value="1"' . checked( ! empty( $s['check_updates'] ), true, false ) . '> Check GitHub for new versions of this plugin (shows in Dashboard &gt; Updates)</label></td></tr>';
		echo '</table>';
		submit_button();
		echo '</form><h2>Use it</h2><p>Add the shortcode <code>[redstonepanel_community]</code> to a page, or the block "RedstonePanel Community". Options: <code>layout="grid-3"</code> (auto, grid-1 to grid-4, list), <code>servers="Survival,Creative"</code>, <code>style="theme"</code>, and <code>header</code>, <code>steps</code>, <code>discord</code>, <code>announcements</code>, <code>rules</code>, <code>faq</code> set to <code>no</code> to hide a section.</p></div>';
	}
}
