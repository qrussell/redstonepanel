<?php
/**
 * The Divi elements inside the real Divi theme. Runs only when Divi is installed in the test
 * site and active (RSPC_TEST_THEME=Divi): the wordpress-divi CI job does that twice, with
 * Divi 4 and with Divi 5, from the private project lab/wp-test-fixtures. Skipped elsewhere.
 *
 * Divi 4: the nine "Community: ..." modules (rpc_<section>) are Divi builder modules.
 * Divi 5: the same nine as native Divi 5 modules (blocks rpc/<section>), and the Divi 4 ones
 * still work through Divi 5's backward-compatibility mode, for pages built with Divi 4.
 */
class DiviTest extends RSPC_TestCase {

	public function set_up() {
		parent::set_up();
		if ( 'Divi' !== get_template() ) {
			$this->markTestSkipped( 'Divi is not installed: run with RSPC_TEST_THEME=Divi (see README.md).' );
		}
	}

	private static function divi5() {
		return function_exists( 'et_builder_d5_enabled' ) && et_builder_d5_enabled();
	}

	/** What Divi loaded, for failure messages. */
	private function state() {
		return wp_json_encode(
			array(
				'divi'             => wp_get_theme( 'Divi' )->get( 'Version' ),
				'divi5'            => self::divi5(),
				'et_builder_ready' => did_action( 'et_builder_ready' ),
				'divi4_modules'    => class_exists( 'RSPC_Divi_Module', false ),
				'divi5_modules'    => class_exists( 'RSPC\Divi5\Module_Loader', false ),
			)
		);
	}

	/** Divi loads its builder on the front end: visit a page so it has run. */
	private function load_builder() {
		if ( ! did_action( 'et_builder_ready' ) ) {
			$this->go_to( get_permalink( self::factory()->post->create( array( 'post_type' => 'page' ) ) ) );
		}
		if ( ! did_action( 'et_builder_ready' ) && function_exists( 'et_builder_add_main_elements' ) ) {
			et_builder_add_main_elements();
		}
	}

	/** Divi 4's modules by slug. */
	private function divi4_modules() {
		$this->load_builder();
		return class_exists( 'ET_Builder_Element' ) ? (array) ET_Builder_Element::get_modules() : array();
	}

	/** A Divi 5 page: the module inside a section, row and column, as the builder saves it. */
	private static function divi5_page( $section, $values = array() ) {
		$attrs = $values ? array( 'options' => array( 'innerContent' => array( 'desktop' => array( 'value' => $values ) ) ) ) : array();
		return do_blocks(
			'<!-- wp:divi/placeholder --><!-- wp:divi/section --><!-- wp:divi/row --><!-- wp:divi/column -->'
			. '<!-- wp:rpc/' . $section . ( $attrs ? ' ' . wp_json_encode( $attrs ) : '' ) . ' /-->'
			. '<!-- /wp:divi/column --><!-- /wp:divi/row --><!-- /wp:divi/section --><!-- /wp:divi/placeholder -->'
		);
	}

	public function test_divi_is_active() {
		$this->assertSame( 'Divi', get_template() );
		$this->assertTrue( defined( 'ET_CORE_VERSION' ) || function_exists( 'et_setup_theme' ), 'Divi\'s code is loaded. ' . $this->state() );
		fwrite( STDERR, "\nDivi " . wp_get_theme( 'Divi' )->get( 'Version' ) . ( self::divi5() ? ' (Divi 5)' : '' ) . "\n" );
	}

	public function test_divi4_modules_are_registered() {
		$modules = $this->divi4_modules();
		foreach ( array_keys( RSPC_Render::SECTIONS ) as $section ) {
			$this->assertArrayHasKey( 'rpc_' . $section, $modules, $this->state() );
			$this->assertTrue( shortcode_exists( 'rpc_' . $section ), 'rpc_' . $section );
			$this->assertStringStartsWith( 'Community: ', $modules[ 'rpc_' . $section ]->name );
		}
	}

	public function test_divi4_module_settings() {
		$modules = $this->divi4_modules();
		$this->assertArrayHasKey( 'rpc_servers', $modules, $this->state() );
		$fields = $modules['rpc_servers']->get_fields();
		foreach ( array( 'rpc_style', 'rpc_heading', 'rpc_addresses', 'rpc_copy', 'rpc_status', 'rpc_join', 'rpc_connect', 'rpc_layout', 'rpc_servers', 'rpc_limit' ) as $field ) {
			$this->assertArrayHasKey( $field, $fields, $field );
		}
		$this->assertArrayHasKey( 'grid-3', $fields['rpc_layout']['options'] );
		$this->assertArrayHasKey( 'rpc_discord', $modules['rpc_header']->get_fields() );
		$this->assertArrayNotHasKey( 'rpc_layout', $modules['rpc_rules']->get_fields() );
	}

	public function test_divi4_modules_render() {
		$this->divi4_modules();
		foreach ( self::expected() as $section => $text ) {
			$html = do_shortcode( '[rpc_' . $section . ' _builder_version="4.27"][/rpc_' . $section . ']' );
			$this->assertStringContainsString( 'et_pb_module', $html, $section . ' ' . $this->state() );
			$this->assertStringContainsString( 'rpc_' . $section . '_0', $html, $section );
			$this->assertStringContainsString( 'rpc-sec-' . $section, $html, $section );
			$this->assertStringContainsString( $text, $html, $section );
		}
	}

	public function test_divi4_module_switches() {
		$this->divi4_modules();
		$html = do_shortcode( '[rpc_servers rpc_heading="off" rpc_limit="1" rpc_layout="list" rpc_style="theme" _builder_version="4.27"][/rpc_servers]' );
		$this->assertStringContainsString( 'Survival', $html );
		$this->assertStringNotContainsString( 'Creative', $html, 'Show at most 1' );
		$this->assertStringNotContainsString( '<h3>Servers</h3>', $html, 'heading off' );
		$this->assertStringContainsString( 'rpc-l-list', $html );
		$this->assertStringContainsString( 'rpc-theme', $html, 'Plain look' );

		$html = do_shortcode( '[rpc_servers rpc_servers="Creative" _builder_version="4.27"][/rpc_servers]' );
		$this->assertStringContainsString( 'Creative', $html );
		$this->assertStringNotContainsString( 'Survival', $html, 'Only these servers' );

		$html = do_shortcode( '[rpc_header rpc_discord="off" _builder_version="4.27"][/rpc_header]' );
		$this->assertStringContainsString( 'Test Craft', $html );
		$this->assertStringNotContainsString( 'discord.gg', $html, 'Discord button off' );
	}

	public function test_divi4_module_enqueues_styles() {
		$this->divi4_modules();
		ob_start(); // Divi prints its font styles here
		do_action( 'wp_enqueue_scripts' );
		ob_end_clean();
		do_shortcode( '[rpc_welcome _builder_version="4.27"][/rpc_welcome]' );
		$this->assertTrue( wp_style_is( 'rspc-community', 'enqueued' ) );
		$this->assertTrue( wp_script_is( 'rspc-community', 'enqueued' ) );
	}

	public function test_divi5_modules_are_registered() {
		if ( ! self::divi5() ) {
			$this->markTestSkipped( 'This Divi is not Divi 5.' );
		}
		$registry = WP_Block_Type_Registry::get_instance();
		foreach ( array_keys( RSPC_Render::SECTIONS ) as $section ) {
			$this->assertTrue( $registry->is_registered( 'rpc/' . $section ), 'rpc/' . $section . ' ' . $this->state() );
		}
	}

	public function test_divi5_modules_render() {
		if ( ! self::divi5() ) {
			$this->markTestSkipped( 'This Divi is not Divi 5.' );
		}
		foreach ( self::expected() as $section => $text ) {
			$html = self::divi5_page( $section );
			$this->assertStringContainsString( 'et_pb_section', $html, $section );
			$this->assertStringContainsString( 'rpc_' . $section . '_0', $html, $section . ' ' . $this->state() );
			$this->assertStringContainsString( 'rpc-sec-' . $section, $html, $section );
			$this->assertStringContainsString( $text, $html, $section );
		}
	}

	public function test_divi5_module_switches() {
		if ( ! self::divi5() ) {
			$this->markTestSkipped( 'This Divi is not Divi 5.' );
		}
		$html = self::divi5_page( 'servers', array( 'heading' => 'off', 'limit' => '1', 'layout' => 'list', 'look' => 'theme' ) );
		$this->assertStringContainsString( 'Survival', $html );
		$this->assertStringNotContainsString( 'Creative', $html, 'Show at most 1' );
		$this->assertStringNotContainsString( '<h3>Servers</h3>', $html, 'heading off' );
		$this->assertStringContainsString( 'rpc-l-list', $html );
		$this->assertStringContainsString( 'rpc-theme', $html, 'Plain look' );

		$html = self::divi5_page( 'header', array( 'discord' => 'off' ) );
		$this->assertStringContainsString( 'Test Craft', $html );
		$this->assertStringNotContainsString( 'discord.gg', $html, 'Discord button off' );
	}

	public function test_divi5_builder_script() {
		if ( ! self::divi5() ) {
			$this->markTestSkipped( 'This Divi is not Divi 5.' );
		}
		do_action( 'divi_visual_builder_assets_before_enqueue_scripts' );
		$this->assertTrue( wp_script_is( 'rspc-divi5', 'enqueued' ) );
		$inline = implode( '', (array) wp_scripts()->get_data( 'rspc-divi5', 'before' ) );
		foreach ( array_keys( RSPC_Render::SECTIONS ) as $section ) {
			$this->assertStringContainsString( '"rpc\/' . $section . '"', $inline, $section );
		}
	}

	public function test_divi5_still_runs_divi4_pages() {
		if ( ! self::divi5() ) {
			$this->markTestSkipped( 'This Divi is not Divi 5.' );
		}
		$this->divi4_modules();
		$html = do_shortcode( '[rpc_rules _builder_version="4.27"][/rpc_rules]' );
		$this->assertStringContainsString( 'No griefing', $html, 'A page saved with Divi 4 still shows the element. ' . $this->state() );
	}
}
