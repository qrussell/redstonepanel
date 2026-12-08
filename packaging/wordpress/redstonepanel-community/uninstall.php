<?php
if ( ! defined( 'WP_UNINSTALL_PLUGIN' ) ) {
	exit;
}
// rpc_* are the names used before 0.2.0
foreach ( array( 'rspc', 'rpc' ) as $rspc_prefix ) {
	delete_option( $rspc_prefix . '_settings' );
	delete_option( $rspc_prefix . '_status' );
	delete_option( $rspc_prefix . '_cache_live' );
	delete_option( $rspc_prefix . '_cache_backup' );
	delete_site_transient( $rspc_prefix . '_update_check' );
}
$rspc_uploads = wp_upload_dir();
$rspc_dir     = trailingslashit( $rspc_uploads['basedir'] ) . 'redstonepanel-community';
foreach ( is_dir( $rspc_dir ) ? (array) scandir( $rspc_dir ) : array() as $rspc_name ) {
	if ( is_file( $rspc_dir . '/' . $rspc_name ) ) {
		wp_delete_file( $rspc_dir . '/' . $rspc_name );
	}
}
if ( is_dir( $rspc_dir ) ) {
	rmdir( $rspc_dir ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_operations_rmdir
}
