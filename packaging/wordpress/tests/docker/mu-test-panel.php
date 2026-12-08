<?php // TEST ONLY: let WordPress reach the mock panel on the private Docker network
add_filter( 'http_request_host_is_external', function ( $ok, $host ) { return 'panel.test' === $host ? true : $ok; }, 10, 2 );
add_filter( 'http_request_args', function ( $a, $url ) { if ( false !== strpos( $url, 'panel.test' ) ) { $a['sslverify'] = false; } return $a; }, 10, 2 );
