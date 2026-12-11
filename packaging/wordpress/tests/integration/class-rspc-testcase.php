<?php
/**
 * Base test case: the plugin points at a test panel whose answer is community-fixture.json,
 * served by RSPC_Source's test hook. Nothing reaches the internet: any other HTTP request
 * (Divi 5 asks WordPress.org for translations, for example) gets an empty 200 answer and is
 * recorded in $outside.
 */
abstract class RSPC_TestCase extends WP_UnitTestCase {
	const PANEL = 'https://panel.example.org';

	/** @var string[] addresses the plugin fetched */
	protected $requests = array();

	/** @var string[] other addresses WordPress or the theme asked for */
	protected $outside = array();

	public function set_up() {
		parent::set_up();
		$this->requests = array();
		$this->outside  = array();
		add_filter( 'pre_http_request', array( $this, 'no_internet' ), 10, 3 );
		$fixture        = file_get_contents( __DIR__ . '/community-fixture.json' );
		RSPC_Source::$http = function ( $url ) use ( $fixture ) {
			$this->requests[] = $url;
			return 0 === strpos( $url, self::PANEL . '/join/_community.json' ) ? array( 200, $fixture ) : array( 404, '' );
		};
		update_option( 'rspc_settings', array( 'panel_url' => self::PANEL ) );
		delete_option( 'rspc_status' );
		RSPC_Source::get( true ); // a fresh live copy for every test
	}

	public function no_internet( $pre, $args, $url ) {
		$this->outside[] = $url;
		return array(
			'headers'  => array(),
			'body'     => false !== strpos( $url, 'api.wordpress.org' ) ? '{"translations":[]}' : '',
			'response' => array( 'code' => 200, 'message' => 'OK' ),
			'cookies'  => array(),
			'filename' => null,
		);
	}

	public function tear_down() {
		RSPC_Source::$http = null;
		parent::tear_down();
	}

	/** What each section must show from community-fixture.json. */
	public static function expected() {
		return array(
			'header'        => 'Test Craft',
			'welcome'       => 'Welcome to the test community.',
			'discord'       => 'https://discord.gg/testinvite',
			'steps'         => 'Get started',
			'servers'       => 'https://mc.example.org/join/survival',
			'announcements' => 'Server reset on Friday',
			'rules'         => 'No griefing',
			'faq'           => 'Is it free?',
			'updated'       => 'Last updated',
		);
	}
}
