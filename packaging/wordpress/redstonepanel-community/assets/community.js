(function () {
	'use strict';
	document.addEventListener('click', function (e) {
		var b = e.target.closest && e.target.closest('[data-rpc-copy]');
		if (!b || !navigator.clipboard) { return; }
		navigator.clipboard.writeText(b.getAttribute('data-rpc-copy')).then(function () {
			var old = b.textContent; b.textContent = 'Copied'; setTimeout(function () { b.textContent = old; }, 1500);
		});
	});
	var how = { live: 'live from the server panel', backup: 'from the backup copy; live status is unavailable',
		cache: 'from the last saved copy; the panel could not be reached', 'backup-cache': 'from the last saved backup copy; live status is unavailable' };
	function apply(root, d) {
		if (!d || !d.ok) { return; }
		var live = d.source === 'live';
		d.servers.forEach(function (s) {
			var card = null;
			root.querySelectorAll('[data-rpc-title]').forEach(function (c) { if (c.getAttribute('data-rpc-title') === s.title) { card = c; } });
			if (!card) { return; }
			var pill = card.querySelector('[data-rpc-pill]');
			var head = card.querySelector('header');
			if (!pill && live && s.status && head && head.getAttribute('data-rpc-status') !== 'off') {
				pill = document.createElement('span'); pill.setAttribute('data-rpc-pill', ''); head.appendChild(pill);
			}
			if (pill) {
				pill.style.display = live ? '' : 'none';
				if (s.status) { pill.className = 'rpc-pill rpc-' + s.status; pill.textContent = s.label; }
			}
			var pl = card.querySelector('[data-rpc-players]');
			if (pl) { pl.textContent = live ? s.players : ''; }
			else if (live && s.players && head && head.getAttribute('data-rpc-status') !== 'off') {
				pl = document.createElement('span'); pl.className = 'rpc-muted'; pl.setAttribute('data-rpc-players', ''); pl.textContent = s.players;
				head.insertAdjacentElement('afterend', pl);
			}
		});
		var t = root.querySelector('[data-rpc-updated]');
		if (t) { t.setAttribute('data-rpc-updated', d.at); t.textContent = new Date(d.at * 1000).toLocaleString(); }
		var src = root.querySelector('[data-rpc-source]');
		if (src && how[d.source]) { src.textContent = how[d.source]; }
	}
	function tick(root) {
		var url = root.getAttribute('data-rpc-url');
		if (document.hidden || !url) { return; }
		fetch(url, { credentials: 'omit' }).then(function (r) { return r.json(); }).then(function (d) { apply(root, d); }).catch(function () {});
	}
	document.querySelectorAll('[data-rpc-updated]').forEach(function (t) {
		var n = parseInt(t.getAttribute('data-rpc-updated'), 10); if (n) { t.textContent = new Date(n * 1000).toLocaleString(); }
	});
	document.querySelectorAll('[data-rpc-root]').forEach(function (root) {
		var every = parseInt(root.getAttribute('data-rpc-every'), 10) || 30;
		setInterval(function () { tick(root); }, every * 1000);
	});
}());
