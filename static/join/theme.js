/* Light / dark for the public pages (1.38.5). Runs before the page is drawn so there is no flash:
   a visitor's choice (Auto, Light or Dark) is kept in this browser only; Auto follows the device. */
(function () {
  try {
    var v = localStorage.getItem('rp-join-theme');
    if (v === 'light' || v === 'dark') document.documentElement.setAttribute('data-theme', v);
  } catch (e) { /* storage blocked: Auto */ }
})();
