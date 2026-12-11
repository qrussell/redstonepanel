<?php
/**
 * The plugin in plain WordPress (any theme): shortcodes, blocks and the live-refresh route.
 * These run in every job, so a Divi job failing while this passes points at Divi.
 */
class PluginTest extends RSPC_TestCase {

	public function test_fixture_is_served_live() {
		$res = RSPC_Source::get();
		$this->assertSame( 'live', $res['source'] );
		$this->assertCount( 2, $res['data']['servers'] );
	}

	public function test_whole_page_shortcode() {
		$html = do_shortcode( '[redstonepanel_community]' );
		foreach ( self::expected() as $section => $text ) {
			$this->assertStringContainsString( $text, $html, "section $section" );
		}
		$this->assertStringContainsString( 'rpc-t-redstone rpc-a-green', $html );
	}

	public function test_section_shortcodes() {
		foreach ( self::expected() as $section => $text ) {
			$html = do_shortcode( '[redstonepanel_community_' . $section . ']' );
			$this->assertStringContainsString( 'rpc-sec-' . $section, $html, $section );
			$this->assertStringContainsString( $text, $html, $section );
		}
	}

	public function test_section_blocks() {
		$registry = WP_Block_Type_Registry::get_instance();
		foreach ( self::expected() as $section => $text ) {
			$this->assertTrue( $registry->is_registered( 'redstonepanel/' . $section ), $section );
			$html = do_blocks( '<!-- wp:redstonepanel/' . $section . ' /-->' );
			$this->assertStringContainsString( $text, $html, $section );
		}
		$html = do_blocks( '<!-- wp:redstonepanel/servers {"limit":1,"heading":false} /-->' );
		$this->assertStringContainsString( 'Survival', $html );
		$this->assertStringNotContainsString( 'Creative', $html );
	}

	public function test_panel_down_shows_saved_copy() {
		RSPC_Source::$http = function () {
			return 'connection refused';
		};
		$html = do_shortcode( '[redstonepanel_community_servers]' );
		$this->assertStringContainsString( 'Survival', $html );
	}

	public function test_live_route() {
		$response = rest_get_server()->dispatch( new WP_REST_Request( 'GET', '/redstonepanel/v1/community' ) );
		$this->assertSame( 200, $response->get_status() );
	}
}
