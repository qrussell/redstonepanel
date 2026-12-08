<?php
/**
 * Divi elements (Divi 4 builder modules; Divi 5 runs them in its backward-compatibility mode).
 * Loaded on `et_builder_ready`, so this file only runs when Divi's builder is active. Each
 * section of the community page is its own element: add, order, hide and style them with
 * Divi's own controls (fonts, background, borders, spacing, shadow, animation).
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

abstract class RSPC_Divi_Module extends ET_Builder_Module {
	public $vb_support = 'partial';
	public $icon_path  = '';
	/** Section name in RSPC_Render::SECTIONS. */
	protected $rpc_section = '';
	/** Which of the shared switches this element has. */
	protected $rpc_uses = array();

	public function init() {
		$label                  = RSPC_Render::SECTIONS[ $this->rpc_section ];
		$this->name             = 'Community: ' . $label;
		$this->plural           = 'Community: ' . $label;
		$this->slug             = 'rpc_' . $this->rpc_section;
		$this->main_css_element = '%%order_class%%';
		$this->settings_modal_toggles = array(
			'general'  => array( 'toggles' => array( 'main_content' => 'Community page' ) ),
			'advanced' => array( 'toggles' => array( 'rpc_text' => array( 'title' => 'Text', 'priority' => 45 ) ) ),
		);
		$this->advanced_fields = array(
			'fonts'          => array(
				'text' => array(
					'label'       => 'Text',
					'css'         => array( 'main' => '%%order_class%% .rpc-community', 'line_height' => '%%order_class%% .rpc-community' ),
					'toggle_slug' => 'rpc_text',
				),
			),
			'background'     => array( 'settings' => array( 'color' => 'alpha' ) ),
			'borders'        => array( 'default' => array() ),
			'box_shadow'     => array( 'default' => array() ),
			'margin_padding' => array( 'css' => array( 'important' => 'all' ) ),
			'max_width'      => array(),
			'text'           => false,
			'link_options'   => false,
		);
	}

	public function get_fields() {
		$yn = function ( $label ) {
			return array( 'label' => $label, 'type' => 'yes_no_button', 'options' => array( 'on' => 'Yes', 'off' => 'No' ), 'default' => 'on', 'toggle_slug' => 'main_content' );
		};
		$labels = array( 'heading' => 'Show the heading', 'discord' => 'Show the Discord button', 'addresses' => 'Show addresses', 'copy' => 'Show Copy buttons', 'status' => 'Show status and players', 'join' => 'Show "How to join" buttons', 'connect' => 'Show "Ports and how to connect"' );
		$f = array(
			'rpc_style' => array(
				'label' => 'Look', 'type' => 'select', 'toggle_slug' => 'main_content', 'default' => 'panel',
				'options' => array( 'panel' => 'The panel\'s style and colour', 'theme' => 'Plain (style it with Divi)' ),
			),
		);
		foreach ( $this->rpc_uses as $k ) {
			$f[ 'rpc_' . $k ] = $yn( $labels[ $k ] );
		}
		if ( 'servers' === $this->rpc_section ) {
			$f['rpc_layout'] = array( 'label' => 'Layout', 'type' => 'select', 'toggle_slug' => 'main_content', 'default' => 'auto',
				'options' => array( 'auto' => 'As set in the panel', 'fit' => 'As many columns as fit', 'grid-1' => '1 column', 'grid-2' => '2 columns', 'grid-3' => '3 columns', 'grid-4' => '4 columns', 'list' => 'List' ) );
			$f['rpc_servers'] = array( 'label' => 'Only these servers', 'type' => 'text', 'toggle_slug' => 'main_content', 'description' => 'Titles, comma separated. Empty shows all.' );
		}
		if ( in_array( $this->rpc_section, array( 'servers', 'announcements' ), true ) ) {
			$f['rpc_limit'] = array( 'label' => 'Show at most', 'type' => 'range', 'toggle_slug' => 'main_content', 'default' => '0', 'range_settings' => array( 'min' => 0, 'max' => 20, 'step' => 1 ), 'description' => '0 shows all.' );
		}
		return $f;
	}

	public function render( $attrs, $content = null, $render_slug = '' ) {
		$p = $this->props;
		$a = array( 'style' => isset( $p['rpc_style'] ) ? $p['rpc_style'] : 'panel' );
		foreach ( $this->rpc_uses as $k ) {
			$a[ $k ] = ( isset( $p[ 'rpc_' . $k ] ) && 'off' === $p[ 'rpc_' . $k ] ) ? 'no' : 'yes';
		}
		foreach ( array( 'layout', 'servers', 'limit' ) as $k ) {
			if ( isset( $p[ 'rpc_' . $k ] ) && '' !== $p[ 'rpc_' . $k ] ) {
				$a[ $k ] = $p[ 'rpc_' . $k ];
			}
		}
		RSPC_Plugin::enqueue_assets();
		$html = RSPC_Render::single( $this->rpc_section, RSPC_Source::get(), array_merge( RSPC_Render::defaults(), $a ) );
		return sprintf( '<div%1$s class="%2$s">%3$s</div>', $this->module_id( false ), $this->module_classname( $render_slug ), $html );
	}
}

class RSPC_Divi_Header extends RSPC_Divi_Module {
	protected $rpc_section = 'header';
	protected $rpc_uses    = array( 'discord' );
}
class RSPC_Divi_Welcome extends RSPC_Divi_Module {
	protected $rpc_section = 'welcome';
}
class RSPC_Divi_Discord extends RSPC_Divi_Module {
	protected $rpc_section = 'discord';
}
class RSPC_Divi_Steps extends RSPC_Divi_Module {
	protected $rpc_section = 'steps';
	protected $rpc_uses    = array( 'heading' );
}
class RSPC_Divi_Servers extends RSPC_Divi_Module {
	protected $rpc_section = 'servers';
	protected $rpc_uses    = array( 'heading', 'addresses', 'copy', 'status', 'join', 'connect' );
}
class RSPC_Divi_Announcements extends RSPC_Divi_Module {
	protected $rpc_section = 'announcements';
	protected $rpc_uses    = array( 'heading' );
}
class RSPC_Divi_Rules extends RSPC_Divi_Module {
	protected $rpc_section = 'rules';
	protected $rpc_uses    = array( 'heading' );
}
class RSPC_Divi_Faq extends RSPC_Divi_Module {
	protected $rpc_section = 'faq';
	protected $rpc_uses    = array( 'heading' );
}
class RSPC_Divi_Updated extends RSPC_Divi_Module {
	protected $rpc_section = 'updated';
}

new RSPC_Divi_Header();
new RSPC_Divi_Welcome();
new RSPC_Divi_Discord();
new RSPC_Divi_Steps();
new RSPC_Divi_Servers();
new RSPC_Divi_Announcements();
new RSPC_Divi_Rules();
new RSPC_Divi_Faq();
new RSPC_Divi_Updated();
