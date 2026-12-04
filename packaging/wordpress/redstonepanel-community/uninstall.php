<?php
if ( ! defined( 'WP_UNINSTALL_PLUGIN' ) ) {
	exit;
}
delete_option( 'rpc_settings' );
delete_option( 'rpc_status' );
delete_option( 'rpc_cache_live' );
delete_option( 'rpc_cache_backup' );
delete_site_transient( 'rpc_update_check' );
$u = wp_upload_dir();
$dir = trailingslashit( $u['basedir'] ) . 'redstonepanel-community';
foreach ( (array) glob( $dir . '/*' ) as $f ) {
	@unlink( $f );
}
@rmdir( $dir );
