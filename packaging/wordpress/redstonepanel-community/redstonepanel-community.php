<?php
/**
 * Plugin Name:       RedstonePanel Community
 * Plugin URI:        https://redstonepanel.cielocloud.org
 * Description:       Shows your RedstonePanel community page (servers, status, Discord, rules, FAQ) on any WordPress page, from the panel's public JSON.
 * Version:           0.1.0
 * Requires at least: 5.8
 * Requires PHP:      7.4
 * Author:            RedstonePanel
 * License:           GPL-2.0-or-later
 * Text Domain:       redstonepanel-community
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'RPC_VERSION', '0.1.0' );
define( 'RPC_FILE', __FILE__ );
define( 'RPC_DIR', plugin_dir_path( __FILE__ ) );
define( 'RPC_URL', plugin_dir_url( __FILE__ ) );

require_once RPC_DIR . 'includes/class-rpc-data.php';
require_once RPC_DIR . 'includes/class-rpc-source.php';
require_once RPC_DIR . 'includes/class-rpc-render.php';
require_once RPC_DIR . 'includes/class-rpc-updater.php';
require_once RPC_DIR . 'includes/class-rpc-plugin.php';

RPC_Plugin::init();
