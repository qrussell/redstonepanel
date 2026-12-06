/* The Community page's own behaviour (core/communitypage.py): menu, dropdown, finding a server,
   the section the visitor is reading, and live status. Nothing here changes what the page says;
   without it the page still reads and every link works. */
(function () {
  var doc = document;
  doc.documentElement.classList.add('js');
  var btn = doc.querySelector('.menu-btn'), menu = doc.getElementById('menu');
  if (btn && menu) {
    btn.addEventListener('click', function () {
      var open = menu.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    menu.addEventListener('click', function (e) {
      if (e.target.tagName === 'A') { menu.classList.remove('open'); btn.setAttribute('aria-expanded', 'false'); }
    });
  }
  // Auto / Light / Dark, kept in this browser only (theme.js applies it before the page is drawn)
  var tbtn = doc.querySelector('.theme-btn');
  if (tbtn) {
    var order = ['auto', 'light', 'dark'], names = { auto: 'Auto', light: 'Light', dark: 'Dark' };
    var show = function (m) { tbtn.textContent = names[m]; tbtn.setAttribute('aria-label', 'Colours: ' + names[m]); };
    var cur = doc.documentElement.getAttribute('data-theme') || 'auto';
    show(cur);
    tbtn.addEventListener('click', function () {
      cur = order[(order.indexOf(cur) + 1) % 3];
      if (cur === 'auto') doc.documentElement.removeAttribute('data-theme'); else doc.documentElement.setAttribute('data-theme', cur);
      try { if (cur === 'auto') localStorage.removeItem('rp-join-theme'); else localStorage.setItem('rp-join-theme', cur); } catch (e) { /* kept for this visit only */ }
      show(cur);
    });
  }
  // the dropdown closes when the visitor clicks elsewhere or presses Escape
  function closeDropdowns(except) {
    doc.querySelectorAll('details.dd[open]').forEach(function (d) { if (d !== except) d.removeAttribute('open'); });
  }
  doc.addEventListener('click', function (e) { closeDropdowns(e.target.closest ? e.target.closest('details.dd') : null); });
  doc.addEventListener('keydown', function (e) { if (e.key === 'Escape') { closeDropdowns(null); if (menu) menu.classList.remove('open'); } });

  // find a server: by name, and by edition
  var filters = doc.querySelector('.filters');
  var cards = [].slice.call(doc.querySelectorAll('.servers .server'));
  if (filters && cards.length) {
    filters.hidden = false;
    var find = filters.querySelector('.find'), chips = [].slice.call(filters.querySelectorAll('.chip')), edition = '';
    var none = doc.createElement('p'); none.className = 'muted'; none.hidden = true; none.textContent = 'No server matches.';
    filters.parentNode.appendChild(none);
    var apply = function () {
      var q = (find.value || '').trim().toLowerCase(), shown = 0;
      cards.forEach(function (c) {
        var ok = (!q || c.getAttribute('data-title').indexOf(q) >= 0) && (!edition || c.getAttribute('data-edition') === edition);
        c.hidden = !ok; if (ok) shown++;
      });
      none.hidden = shown > 0;
    };
    find.addEventListener('input', apply);
    chips.forEach(function (c) {
      c.addEventListener('click', function () {
        edition = c.getAttribute('data-ed');
        chips.forEach(function (o) { o.classList.toggle('on', o === c); });
        apply();
      });
    });
  }

  // the menu link of the section being read
  var links = [].slice.call(doc.querySelectorAll('#menu a[href^="#"]'));
  if (links.length && 'IntersectionObserver' in window) {
    var seen = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { seen[en.target.id] = en.isIntersecting; });
      var current = null;
      links.forEach(function (a) { if (seen[a.getAttribute('href').slice(1)] && !current) current = a; });
      links.forEach(function (a) { a.classList.toggle('here', a === current); });
    }, { rootMargin: '-30% 0px -55% 0px' });
    links.forEach(function (a) { var t = doc.getElementById(a.getAttribute('href').slice(1)); if (t) io.observe(t); });
  }

  // live status: the same summary the page was drawn from, every half minute while the tab is open
  var STATES = { online: ['on', 'Online'], starting: ['starting', 'Starting'], sleeping: ['sleeping', 'Asleep'],
                 offline: ['off', 'Offline'], stopping: ['starting', 'Stopping'], closed: ['off', 'Closed'] };
  function refresh() {
    if (doc.hidden || !cards.length) return;
    fetch('/join/_community.json', { cache: 'no-cache', credentials: 'omit' }).then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.servers) return;
        d.servers.forEach(function (s) {
          var card = doc.querySelector('.server[data-path="' + s.join_path.replace('/join/', '').replace(/"/g, '') + '"]');
          if (!card || !s.status) return;
          var st = STATES[s.status] || STATES.offline, pill = card.querySelector('.status');
          if (pill) { pill.className = 'pill status ' + st[0]; pill.textContent = st[1]; }
          var count = card.querySelector('.count');
          if (count) count.textContent = s.players ? s.players.online + '/' + s.players.max + ' online' : '';
        });
      }).catch(function () { /* the next try */ });
  }
  setInterval(refresh, 30000);
  doc.addEventListener('visibilitychange', function () { if (!doc.hidden) refresh(); });
})();
