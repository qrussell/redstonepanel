( function ( wp ) {
	var el = wp.element.createElement;
	var C = wp.components;
	wp.blocks.registerBlockType( 'redstonepanel/community', {
		edit: function ( props ) {
			var a = props.attributes, set = props.setAttributes;
			function toggle( key, label ) {
				return el( C.ToggleControl, { label: label, checked: !! a[ key ], onChange: function ( v ) { var o = {}; o[ key ] = v; set( o ); } } );
			}
			return el( 'div', wp.blockEditor.useBlockProps(),
				el( wp.blockEditor.InspectorControls, null,
					el( C.PanelBody, { title: 'Community page' },
						el( C.SelectControl, { label: 'Server layout', value: a.layout, options: [ { label: 'As set in the panel', value: 'auto' }, { label: 'As many columns as fit', value: 'fit' }, { label: '1 column', value: 'grid-1' }, { label: '2 columns', value: 'grid-2' }, { label: '3 columns', value: 'grid-3' }, { label: '4 columns', value: 'grid-4' }, { label: 'List', value: 'list' } ], onChange: function ( v ) { set( { layout: v } ); } } ),
						el( C.SelectControl, { label: 'Style', value: a.style, options: [ { label: 'Plugin default', value: '' }, { label: 'Use the panel\'s style', value: 'panel' }, { label: 'Match my theme', value: 'theme' } ], onChange: function ( v ) { set( { style: v } ); } } ),
						el( C.TextControl, { label: 'Only these servers (comma separated titles)', value: a.servers, onChange: function ( v ) { set( { servers: v } ); } } ),
						toggle( 'header', 'Header' ), toggle( 'steps', 'Get started steps' ), toggle( 'announcements', 'Announcements' ), toggle( 'rules', 'Rules' ), toggle( 'faq', 'Questions' )
					)
				),
				el( wp.serverSideRender, { block: 'redstonepanel/community', attributes: a } )
			);
		},
		save: function () { return null; }
	} );
} )( window.wp );
