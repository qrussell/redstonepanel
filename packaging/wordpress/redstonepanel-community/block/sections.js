( function ( wp ) {
	var el = wp.element.createElement, C = wp.components, cfg = window.rpcSections || { sections: {} };
	var TOGGLES = { heading: 'Show the heading', discord: 'Show the Discord button', addresses: 'Show addresses', copy: 'Show Copy buttons', status: 'Show status and players', join: 'Show "How to join" buttons' };
	var USES = { header: [ 'discord' ], steps: [ 'heading' ], servers: [ 'heading', 'addresses', 'copy', 'status', 'join' ], announcements: [ 'heading' ], rules: [ 'heading' ], faq: [ 'heading' ] };
	Object.keys( cfg.sections ).forEach( function ( name ) {
		wp.blocks.registerBlockType( 'redstonepanel/' + name, {
			title: 'Community: ' + cfg.sections[ name ], category: 'widgets', icon: 'groups',
			attributes: { style: { type: 'string', default: '' }, layout: { type: 'string', default: 'auto' }, servers: { type: 'string', default: '' }, limit: { type: 'number', default: 0 },
				heading: { type: 'boolean', default: true }, discord: { type: 'boolean', default: true }, addresses: { type: 'boolean', default: true }, copy: { type: 'boolean', default: true }, status: { type: 'boolean', default: true }, join: { type: 'boolean', default: true } },
			edit: function ( props ) {
				var a = props.attributes, set = props.setAttributes, ctl = [];
				ctl.push( el( C.SelectControl, { key: 'style', label: 'Style', value: a.style, options: [ { label: 'Plugin default', value: '' }, { label: 'Use the panel\'s style', value: 'panel' }, { label: 'Match my theme', value: 'theme' } ], onChange: function ( v ) { set( { style: v } ); } } ) );
				( USES[ name ] || [] ).forEach( function ( k ) { ctl.push( el( C.ToggleControl, { key: k, label: TOGGLES[ k ], checked: !! a[ k ], onChange: function ( v ) { var o = {}; o[ k ] = v; set( o ); } } ) ); } );
				if ( name === 'servers' ) {
					ctl.push( el( C.SelectControl, { key: 'layout', label: 'Layout', value: a.layout, options: [ 'auto', 'grid-1', 'grid-2', 'grid-3', 'grid-4', 'list' ].map( function ( v ) { return { label: v, value: v }; } ), onChange: function ( v ) { set( { layout: v } ); } } ) );
					ctl.push( el( C.TextControl, { key: 'servers', label: 'Only these servers (titles, comma separated)', value: a.servers, onChange: function ( v ) { set( { servers: v } ); } } ) );
				}
				if ( name === 'servers' || name === 'announcements' ) {
					ctl.push( el( C.TextControl, { key: 'limit', type: 'number', label: 'Show at most (0 = all)', value: a.limit, onChange: function ( v ) { set( { limit: parseInt( v, 10 ) || 0 } ); } } ) );
				}
				return el( 'div', wp.blockEditor.useBlockProps(), el( wp.blockEditor.InspectorControls, null, el( C.PanelBody, { title: cfg.sections[ name ] }, ctl ) ),
					el( wp.serverSideRender, { block: 'redstonepanel/' + name, attributes: a } ) );
			},
			save: function () { return null; }
		} );
	} );
} )( window.wp );
