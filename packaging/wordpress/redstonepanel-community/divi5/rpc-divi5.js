/* Native Divi 5 modules for the community page. Plain JS (no build step): uses Divi 5's own
   packages through window.divi.* and registers one module per section. */
( function () {
	'use strict';
	var cfg = window.rspcDivi5, wp = window.wp, divi = window.divi;
	// Divi 5 ships its own React copy (window.vendor.React); its modules must use that one, not WordPress's.
	var React = ( window.vendor && window.vendor.React ) || window.React;
	if ( ! cfg || ! wp || ! wp.hooks || ! divi || ! React ) { window.console.warn( '[RedstonePanel Community] Divi 5 packages not found' ); return; }
	window.console.log( '[RedstonePanel Community] Divi 5 script loaded' );
	var h = React.createElement;

	function atts( a ) {
		var v = ( a && a.options && a.options.innerContent && a.options.innerContent.desktop && a.options.innerContent.desktop.value ) || {};
		return v;
	}

	function makeEdit( section ) {
		return function Edit( props ) {
			var ModuleContainer = divi.module.ModuleContainer;
			var attrs = props.attrs, ref = React.useRef( null );
			var st = React.useState( '' ), html = st[ 0 ], setHtml = st[ 1 ];
			var key = JSON.stringify( atts( attrs ) );
			React.useEffect( function () {
				var alive = true;
				wp.apiFetch( { path: '/redstonepanel/v1/preview?section=' + section + '&atts=' + encodeURIComponent( key ) } ).then( function ( r ) {
					if ( alive ) { setHtml( r && r.html ? r.html : '' ); }
				} ).catch( function () { if ( alive ) { setHtml( '<p>Community page: preview not available.</p>' ); } } );
				return function () { alive = false; };
			}, [ key ] );
			return h( ModuleContainer, {
				attrs: attrs, defaultPrintedStyleAttrs: props.defaultPrintedStyleAttrs, domRef: ref, elements: props.elements,
				id: props.id, isFirst: props.isFirst, isLast: props.isLast, name: props.name,
				classnamesFunction: function ( p ) {
					var el = divi.module.elementClassnames, tx = divi.module.textOptionsClassnames;
					if ( tx ) { p.classnamesInstance.add( tx( p.attrs && p.attrs.module && p.attrs.module.advanced && p.attrs.module.advanced.text ) ); }
					if ( el ) { p.classnamesInstance.add( el( { attrs: ( p.attrs && p.attrs.module && p.attrs.module.decoration ) || {}, breakpoint: p.breakpoint, state: p.state } ) ); }
				},
				isLooped: props.isLooped, loopIndex: props.loopIndex
			}, props.elements.styleComponents( { attrName: 'module' } ), h( 'div', { dangerouslySetInnerHTML: { __html: html || '<p class="rpc-note">Loading the community page ...</p>' } } ) );
		};
	}

	var done = false;
	function registerAll() {
		if ( done ) { return; }
		Object.keys( cfg.modules ).forEach( function ( section ) {
			var m = cfg.modules[ section ];
			try {
				divi.moduleLibrary.registerModule( m.metadata, {
					defaultAttrs: m.defaultAttrs,
					defaultPrintedStyleAttrs: {},
					renderers: { edit: makeEdit( section ) },
					callbacks: { content: { elements: divi.moduleUtils.elementsCallbacks } },
					placeholderContent: {}
				} );
			} catch ( e ) { window.console.error( '[RedstonePanel Community] could not register ' + section, e ); }
		} );
		done = true;
		window.console.log( '[RedstonePanel Community] Divi 5 modules registered' );
	}
	// Divi registers its module library once; this script may load before or after that.
	function storeReady() {
		try { return !! ( divi.data && divi.data.select && divi.data.select( 'divi/module-library' ) ); } catch ( e ) { return false; }
	}
	wp.hooks.addAction( 'divi.moduleLibrary.registerModuleLibraryStore.after', 'rspc-community', registerAll );
	if ( storeReady() ) { registerAll(); } else {
		var tries = 0, t = setInterval( function () {
			if ( done || ++tries > 200 ) { clearInterval( t ); return; }
			if ( storeReady() ) { clearInterval( t ); registerAll(); }
		}, 50 );
	}
}() );
