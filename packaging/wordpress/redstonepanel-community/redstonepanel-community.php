<?php
/**
 * Plugin Name:       RedstonePanel Community
 * Plugin URI:        https://redstonepanel.cielocloud.org
 * Description:       Shows your RedstonePanel community page (servers, status, Discord, rules, FAQ) on any WordPress page, from the panel's public JSON.
 * Version:           0.1.2
 * Requires at least: 5.8
 * Requires PHP:      7.4
 * Author:            RedstonePanel
 * Author URI:        https://github.com/qrussell/redstonepanel
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       redstonepanel-community
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'RSPC_VERSION', '0.1.2' );
define( 'RSPC_FILE', __FILE__ );
define( 'RSPC_DIR', plugin_dir_path( __FILE__ ) );
define( 'RSPC_URL', plugin_dir_url( __FILE__ ) );

require_once RSPC_DIR . 'includes/class-rpc-data.php';
require_once RSPC_DIR . 'includes/class-rpc-source.php';
require_once RSPC_DIR . 'includes/class-rpc-render.php';
require_once RSPC_DIR . 'includes/class-rpc-plugin.php';
// The GitHub updater. The WordPress.org build leaves this file out: WordPress.org sends the updates there.
if ( is_readable( RSPC_DIR . 'includes/class-rpc-updater.php' ) ) {
	require_once RSPC_DIR . 'includes/class-rpc-updater.php';
}

RSPC_Plugin::init();
