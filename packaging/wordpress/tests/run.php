<?php
// Plain-PHP tests (no WordPress needed): php packaging/wordpress/tests/run.php
define( 'ABSPATH', __DIR__ . '/' );
define( 'RPC_VERSION', '0.1.0' );
define( 'RPC_FILE', __DIR__ . '/x.php' );
define( 'HOUR_IN_SECONDS', 3600 );
$GLOBALS['opts'] = array(); $GLOBALS['trans'] = array();
$tmp = sys_get_temp_dir() . '/rpc-test-' . getmypid();
@mkdir( $tmp );
function get_option( $k, $d = false ) { return array_key_exists( $k, $GLOBALS['opts'] ) ? $GLOBALS['opts'][ $k ] : $d; }
function update_option( $k, $v, $a = null ) { $GLOBALS['opts'][ $k ] = $v; return true; }
function delete_option( $k ) { unset( $GLOBALS['opts'][ $k ] ); return true; }
function get_site_transient( $k ) { return isset( $GLOBALS['trans'][ $k ] ) ? $GLOBALS['trans'][ $k ] : false; }
function set_site_transient( $k, $v, $t = 0 ) { $GLOBALS['trans'][ $k ] = $v; return true; }
function wp_upload_dir( $a = null, $b = true ) { return array( 'basedir' => $GLOBALS['tmp'] ); }
function wp_mkdir_p( $d ) { return @mkdir( $d, 0777, true ); }
function trailingslashit( $s ) { return rtrim( $s, '/' ) . '/'; }
function wp_json_encode( $v ) { return json_encode( $v ); }
function is_wp_error( $x ) { return false; }
function esc_html( $s ) { return htmlspecialchars( (string) $s, ENT_QUOTES, 'UTF-8' ); }
function esc_attr( $s ) { return esc_html( $s ); }
function esc_url( $u, $p = null ) { $x = parse_url( $u ); return ( $x && isset( $x['scheme'] ) && in_array( $x['scheme'], (array) $p, true ) ) ? esc_html( $u ) : ''; }
function wp_date( $f, $t ) { return gmdate( 'Y-m-d H:i', $t ); }
$GLOBALS['tmp'] = $tmp;
require __DIR__ . '/../redstonepanel-community/includes/class-rpc-data.php';
require __DIR__ . '/../redstonepanel-community/includes/class-rpc-source.php';
require __DIR__ . '/../redstonepanel-community/includes/class-rpc-render.php';
require __DIR__ . '/../redstonepanel-community/includes/class-rpc-updater.php';
function get_option_stub() {}
$fail = 0; $n = 0;
function ok( $c, $m ) { global $fail, $n; $n++; if ( ! $c ) { $fail++; echo "FAIL: $m\n"; } }

// --- address normalising
$P = 'RPC_Data::normalize_panel_url';
ok( $P( 'mc.example.org' ) === 'https://mc.example.org/join/_community.json', 'bare domain' );
ok( $P( 'https://mc.example.org/' ) === 'https://mc.example.org/join/_community.json', 'domain slash' );
ok( $P( 'https://mc.example.org/join/_community' ) === 'https://mc.example.org/join/_community.json', 'page path' );
ok( $P( 'https://mc.example.org/join' ) === 'https://mc.example.org/join/_community.json', 'join path' );
ok( $P( 'https://mc.example.org:8444/join/_community.json' ) === 'https://mc.example.org:8444/join/_community.json', 'port and full' );
ok( $P( 'http://mc.example.org' ) === '', 'http refused' );
ok( $P( 'https://u:p@mc.example.org' ) === '', 'userinfo refused' );
ok( $P( 'javascript:alert(1)' ) === '', 'js refused' );
$B = 'RPC_Data::normalize_backup_url';
ok( $B( 'https://github.com/me/site/blob/main/community.json' ) === 'https://raw.githubusercontent.com/me/site/main/community.json', 'github blob' );
ok( $B( 'https://gitlab.example.org/me/site/-/blob/main/community.json' ) === 'https://gitlab.example.org/me/site/-/raw/main/community.json', 'gitlab blob' );
ok( $B( 'https://me.github.io/site/' ) === 'https://me.github.io/site/community.json', 'pages dir' );
ok( $B( 'http://x.org/a.json' ) === '', 'backup http refused' );
ok( RPC_Data::zip_version( 'redstonepanel-community-1.2.3.zip' ) === '1.2.3', 'zip version' );
ok( RPC_Data::zip_version( 'evil.zip' ) === '', 'zip name' );

// --- cleaning, hostile input
$good = json_encode( array( 'format' => 1, 'live' => true, 'name' => 'My <b>Craft</b>', 'tagline' => 't', 'template' => 'nope', 'accent' => 'blue',
	'discord_url' => 'https://discord.gg/abc123', 'show_steps' => true, 'join_base' => 'https://mc.example.org', 'referral' => true,
	'servers' => array( array( 'title' => 'Survival', 'edition' => 'Java', 'loader' => '', 'version' => '1.21', 'java' => 'mc.example.org', 'bedrock' => array( 'host' => 'mc.example.org', 'port' => '19132' ),
		'join_path' => '/join/survival', 'status' => 'online', 'players' => array( 'online' => 2, 'max' => 20 ) ),
		array( 'title' => '<script>x</script>', 'join_path' => 'javascript:alert(1)', 'status' => 'evil' ) ),
	'rules' => array( 'Be kind', '' ), 'faq' => array( array( 'q' => 'Q?', 'a' => 'A.' ), array( 'q' => 'only q' ) ),
	'announcements' => array( array( 'text' => 'Hi', 'author' => 'me', 'at' => '2026-12-04' ) ), 'extra_unknown' => 5 ) );
$d = RPC_Data::clean( $good );
ok( is_array( $d ), 'good json cleans' );
ok( $d['template'] === 'redstone' && $d['accent'] === 'blue', 'template fallback' );
ok( $d['servers'][1]['join_path'] === '' && $d['servers'][1]['status'] === '', 'bad path/status dropped' );
ok( count( $d['faq'] ) === 1 && count( $d['rules'] ) === 1, 'incomplete rows dropped' );
ok( is_string( RPC_Data::clean( 'not json' ) ), 'not json is an error string' );
ok( is_string( RPC_Data::clean( '[1,2]' ) ), 'list is an error string' );
ok( RPC_Data::clean( json_encode( array( 'format' => 9, 'name' => 'x', 'servers' => array() ) ) )['newer'] === true, 'newer format flagged' );
ok( RPC_Data::clean( json_encode( array( 'name' => 'x', 'discord_url' => 'https://evil.example/x' ) ) )['discord_url'] === '', 'foreign discord refused' );

// --- render escapes
$html = RPC_Render::page( array( 'data' => $d, 'at' => 1700000000, 'source' => 'live' ), array() );
ok( strpos( $html, '<script>' ) === false && strpos( $html, '<b>Craft' ) === false, 'no raw html' );
ok( strpos( $html, 'href="https://mc.example.org/join/survival"' ) !== false, 'join link' );
ok( strpos( $html, 'javascript:' ) === false, 'no js link' );
ok( strpos( $html, 'Last updated' ) !== false && strpos( $html, 'live from the server panel' ) !== false, 'updated line live' );
$html2 = RPC_Render::page( array( 'data' => $d, 'at' => 1700000000, 'source' => 'cache' ), array( 'servers' => 'survival', 'rules' => 'no', 'layout' => 'list' ) );
ok( strpos( $html2, 'could not be reached' ) !== false, 'updated line cache' );
ok( strpos( $html2, 'Be kind' ) === false && strpos( $html2, 'rpc-l-list' ) !== false, 'attrs: rules off, layout' );
ok( strpos( $html2, 'x</script>' ) === false && strpos( $html2, 'data-rpc-title="Survival"' ) !== false, 'server filter' );
ok( strpos( $html2, 'rpc-pill' ) === false && strpos( $html2, '3/20' ) === false, 'saved copy hides status and players' );
ok( strpos( $html, 'rpc-pill' ) !== false && strpos( $html, '2/20 online' ) !== false, 'live shows status and players' );
ok( strpos( RPC_Render::page( null ), 'unavailable' ) !== false, 'null -> message' );


// --- single sections (blocks, shortcodes, Divi elements)
$res = array( 'data' => $d, 'at' => 1700000000, 'source' => 'live' );
$one = RPC_Render::single( 'servers', $res, array( 'status' => 'no', 'limit' => '1', 'heading' => 'no', 'copy' => 'no' ) );
ok( strpos( $one, 'rpc-sec-servers' ) !== false && strpos( $one, 'rpc-pill' ) === false, 'servers alone, status off' );
ok( substr_count( $one, 'class="rpc-server"' ) === 1, 'limit 1 server' );
ok( strpos( $one, '<h3>Servers' ) === false && strpos( $one, 'rpc-copy' ) === false, 'heading and copy buttons off' );
ok( strpos( RPC_Render::single( 'rules', $res, array() ), 'Be kind' ) !== false, 'rules alone' );
ok( strpos( RPC_Render::single( 'discord', $res, array() ), 'https://discord.gg/abc123' ) !== false, 'discord button alone' );
ok( RPC_Render::single( 'rules', array( 'data' => array_merge( $d, array( 'rules' => array() ) ), 'at' => 1, 'source' => 'live' ), array() ) === '', 'empty section prints nothing' );
ok( strpos( RPC_Render::single( 'nope', $res, array() ), 'unavailable' ) !== false, 'unknown section is refused' );
ok( strpos( RPC_Render::single( 'servers', array( 'data' => $d, 'at' => 1, 'source' => 'cache' ), array() ), 'rpc-pill' ) === false, 'section from saved copy hides status' );
ok( strpos( RPC_Render::single( 'updated', $res, array() ), 'Last updated' ) !== false, 'updated line alone' );

// --- source: fetch, files, fallbacks
$calls = array(); $mode = array( 'live' => 'ok', 'bak' => 'ok' ); $t = 1000000;
RPC_Source::$now  = function () use ( &$t ) { return $t; };
RPC_Source::$http = function ( $url ) use ( &$calls, &$mode, $good ) {
	$calls[] = $url;
	$m = ( false !== strpos( $url, '/join/' ) ) ? $mode['live'] : $mode['bak'];
	return 'ok' === $m ? array( 200, $good ) : ( '404' === $m ? array( 404, '' ) : ( 'junk' === $m ? array( 200, 'hello' ) : 'timed out' ) );
};
update_option( 'rpc_settings', array( 'panel_url' => 'mc.example.org', 'backup_url' => 'https://me.github.io/site/community.json', 'ttl' => 30 ) );
$r = RPC_Source::get();
ok( $r && $r['source'] === 'live' && count( $calls ) === 1, 'first get is live' );
ok( file_exists( "$tmp/redstonepanel-community/live.json" ), 'live copy file written' );
$t += 10; RPC_Source::get();
ok( count( $calls ) === 1, 'fresh copy: no new request' );
$t += 40; $mode['live'] = 'timeout'; $r = RPC_Source::get();
ok( $r['source'] === 'backup' && RPC_Source::status()['serving'] === 'backup', 'panel down -> backup' );
ok( strpos( RPC_Source::status()['error'], 'Panel:' ) !== false, 'error recorded' );
$n0 = count( $calls ); $t += 5; $r = RPC_Source::get();
ok( count( $calls ) === $n0 && $r['source'] === 'backup-cache', 'backoff serves saved copy without calling' );
$t += 100; $mode['bak'] = '404'; $r = RPC_Source::get();
ok( $r['source'] === 'backup-cache' || $r['source'] === 'cache', 'both down -> saved copy' );
ok( RPC_Source::status()['failures'] >= 1 && RPC_Source::status()['last_success'] > 0, 'status keeps last success' );
$t += 100; $mode['live'] = 'junk'; $r = RPC_Source::get();
ok( $r && strpos( RPC_Source::status()['error'], 'not with the panel' ) !== false, 'junk answer explained' );
$t += 100; $mode['live'] = 'ok'; $r = RPC_Source::get();
ok( $r['source'] === 'live' && RPC_Source::status()['failures'] === 0, 'recovers' );
// no backup, no files: nothing
foreach ( glob( "$tmp/redstonepanel-community/*.json" ) as $f ) { unlink( $f ); }
delete_option( 'rpc_status' ); update_option( 'rpc_settings', array( 'panel_url' => 'mc.example.org', 'backup_url' => '' ) );
$mode['live'] = 'timeout'; $t += 100;
ok( RPC_Source::get() === null && RPC_Source::status()['serving'] === 'nothing', 'nothing to show' );
// unwritable folder -> options fallback
$GLOBALS['tmp'] = '/proc/nonexistent'; delete_option( 'rpc_status' ); $mode['live'] = 'ok'; $t += 100;
$r = RPC_Source::get();
ok( $r && get_option( 'rpc_cache_live' ), 'option fallback when folder not writable' );

// --- updater
RPC_Updater::$release = function () { return array( 'body' => 'notes', 'html_url' => 'https://github.com/x', 'assets' => array(
	array( 'name' => 'redstonepanel_1.39.0_all.deb', 'browser_download_url' => 'https://github.com/qrussell/redstonepanel/releases/download/v1.39.0/redstonepanel_1.39.0_all.deb' ),
	array( 'name' => 'redstonepanel-community-0.2.0.zip', 'browser_download_url' => 'https://github.com/qrussell/redstonepanel/releases/download/v1.39.0/redstonepanel-community-0.2.0.zip' ) ) ); };
$l = RPC_Updater::latest();
ok( $l && $l['version'] === '0.2.0', 'updater finds zip' );
RPC_Updater::$release = function () { return array( 'assets' => array( array( 'name' => 'redstonepanel-community-9.9.9.zip', 'browser_download_url' => 'https://evil.example/redstonepanel-community-9.9.9.zip' ) ) ); };
$GLOBALS['trans'] = array();
ok( RPC_Updater::latest() === null, 'foreign download url refused' );
function plugin_basename( $f ) { return 'redstonepanel-community/redstonepanel-community.php'; }
update_option( 'rpc_settings', array( 'check_updates' => 1 ) );
RPC_Updater::$release = function () { return array( 'assets' => array( array( 'name' => 'redstonepanel-community-0.2.0.zip', 'browser_download_url' => 'https://github.com/qrussell/redstonepanel/releases/download/v1.39.0/redstonepanel-community-0.2.0.zip' ) ) ); };
$GLOBALS['trans'] = array();
$tr = RPC_Updater::inject( (object) array( 'response' => array(), 'no_update' => array() ) );
ok( count( $tr->response ) === 1 && count( $tr->no_update ) === 0, 'newer zip -> update offered' );
RPC_Updater::$release = function () { return array( 'assets' => array( array( 'name' => 'redstonepanel-community-0.1.0.zip', 'browser_download_url' => 'https://github.com/qrussell/redstonepanel/releases/download/v1.39.1/redstonepanel-community-0.1.0.zip' ) ) ); };
$GLOBALS['trans'] = array();
$tr = RPC_Updater::inject( (object) array( 'response' => array(), 'no_update' => array() ) );
ok( count( $tr->response ) === 0 && count( $tr->no_update ) === 1, 'same version -> no update' );
update_option( 'rpc_settings', array( 'check_updates' => 0 ) );
$tr = RPC_Updater::inject( (object) array( 'response' => array(), 'no_update' => array() ) );
ok( count( $tr->response ) === 0 && count( $tr->no_update ) === 0, 'updates switched off' );

echo "$n checks, $fail failed\n";
exit( $fail ? 1 : 0 );
