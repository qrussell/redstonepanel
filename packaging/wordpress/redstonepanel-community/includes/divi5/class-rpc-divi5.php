<?php
/**
 * Native Divi 5 modules, one per community page section (same sections as the blocks and the
 * Divi 4 modules). Loaded only when Divi 5's module library is present. The server renders
 * with RSPC_Render, so every kind of page (front end, block editor, builder preview) shows the same HTML.
 */
namespace RSPC\Divi5;

use ET\Builder\Framework\DependencyManagement\Interfaces\DependencyInterface;
use ET\Builder\FrontEnd\BlockParser\BlockParserStore;
use ET\Builder\FrontEnd\Module\Style;
use ET\Builder\Packages\Module\Layout\Components\ModuleElements\ModuleElements;
use ET\Builder\Packages\Module\Module;
use ET\Builder\Packages\Module\Options\Css\CssStyle;
use ET\Builder\Packages\Module\Options\Element\ElementClassnames;
use ET\Builder\Packages\Module\Options\Text\TextClassnames;
use ET\Builder\Packages\ModuleLibrary\ModuleRegistration;
use ET\Builder\Packages\StyleLibrary\Declarations\Declarations;
use WP_Block;

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Module_Loader implements DependencyInterface {
	private $section;

	public function __construct( $section ) {
		$this->section = $section;
	}

	/** The "options" attribute -> shortcode-style attributes for RSPC_Render. */
	public static function atts( array $attrs ) {
		$v = isset( $attrs['options']['innerContent']['desktop']['value'] ) ? (array) $attrs['options']['innerContent']['desktop']['value'] : array();
		$a = array();
		foreach ( $v as $k => $val ) {
			$a[ 'look' === $k ? 'style' : $k ] = ( 'on' === $val ) ? 'yes' : ( 'off' === $val ? 'no' : (string) $val );
		}
		return $a;
	}

	public static function html( $section, array $attrs ) {
		\RSPC_Plugin::enqueue_assets();
		return \RSPC_Render::single( $section, \RSPC_Source::get(), array_merge( \RSPC_Render::defaults(), self::atts( $attrs ) ) );
	}

	public static function module_classnames( array $args ) {
		$args['classnamesInstance']->add( TextClassnames::text_options_classnames( $args['attrs']['module']['advanced']['text'] ?? array(), array( 'color' => false ) ), true );
		$args['classnamesInstance']->add(
			ElementClassnames::classnames(
				array( 'attrs' => array_merge( $args['attrs']['module']['decoration'] ?? array(), array( 'link' => $args['attrs']['module']['advanced']['link'] ?? array() ) ) )
			)
		);
	}

	public static function module_script_data( array $args ) {
		$args['elements']->script_data( array( 'attrName' => 'module' ) );
	}

	public static function module_styles( array $args ) {
		$attrs    = $args['attrs'] ?? array();
		$elements = $args['elements'];
		$settings = $args['settings'] ?? array();
		Style::add(
			array(
				'id'            => $args['id'],
				'name'          => $args['name'],
				'orderIndex'    => $args['orderIndex'],
				'storeInstance' => $args['storeInstance'],
				'styles'        => array(
					$elements->style(
						array(
							'attrName'   => 'module',
							'styleProps' => array(
								'disabledOn'     => array( 'disabledModuleVisibility' => $settings['disabledModuleVisibility'] ?? null ),
								'advancedStyles' => array(
									array( 'componentName' => 'divi/text', 'props' => array( 'attr' => $attrs['module']['advanced']['text'] ?? array() ) ),
									array(
										'componentName' => 'divi/common',
										'props'         => array(
											'attr'                => $attrs['module']['decoration']['border'] ?? array(),
											'declarationFunction' => function ( $params ) use ( $attrs ) {
												return Declarations::overflow_for_border_radius_style_declaration( $params, $attrs['module']['decoration']['overflow'] ?? array() );
											},
										),
									),
								),
							),
						)
					),
					CssStyle::style( array( 'selector' => $args['orderClass'], 'attr' => $attrs['css'] ?? array() ) ),
				),
			)
		);
	}

	public function load() {
		$section = $this->section;
		ModuleRegistration::register_module(
			RSPC_DIR . 'divi5/' . $section . '/',
			array(
				'render_callback' => function ( array $attrs, string $content, WP_Block $block, ModuleElements $elements ) use ( $section ) {
					$parent = BlockParserStore::get_parent( $block->parsed_block['id'], $block->parsed_block['storeInstance'] );
					return Module::render(
						array(
							'orderIndex'          => $block->parsed_block['orderIndex'],
							'storeInstance'       => $block->parsed_block['storeInstance'],
							'attrs'               => $attrs,
							'elements'            => $elements,
							'id'                  => $block->parsed_block['id'],
							'name'                => $block->block_type->name,
							'classnamesFunction'  => array( self::class, 'module_classnames' ),
							'moduleCategory'      => $block->block_type->category,
							'stylesComponent'     => array( self::class, 'module_styles' ),
							'scriptDataComponent' => array( self::class, 'module_script_data' ),
							'parentAttrs'         => $parent->attrs ?? array(),
							'parentId'            => $parent->id ?? '',
							'parentName'          => $parent->blockName ?? '',
							'children'            => $elements->style_components( array( 'attrName' => 'module' ) ) . self::html( $section, $attrs ),
						)
					);
				},
			)
		);
	}
}

/** Adds one module per section to Divi 5's module dependency tree. */
function register( $tree ) {
	foreach ( array_keys( \RSPC_Render::SECTIONS ) as $section ) {
		$tree->add_dependency( new Module_Loader( $section ) );
	}
}
