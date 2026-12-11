<?php
// Wait (up to a minute) until the test database accepts connections: CI starts it beside the job.
$host = getenv( 'WP_TESTS_DB_HOST' ) ? getenv( 'WP_TESTS_DB_HOST' ) : '127.0.0.1';
$user = getenv( 'WP_TESTS_DB_USER' ) ? getenv( 'WP_TESTS_DB_USER' ) : 'root';
$pass = getenv( 'WP_TESTS_DB_PASS' ) ? getenv( 'WP_TESTS_DB_PASS' ) : '';
mysqli_report( MYSQLI_REPORT_OFF );
for ( $i = 0; $i < 60; $i++ ) {
	if ( @mysqli_connect( $host, $user, $pass ) ) {
		echo "Database is ready.\n";
		exit( 0 );
	}
	sleep( 1 );
}
fwrite( STDERR, "The database at $host did not answer within a minute.\n" );
exit( 1 );
