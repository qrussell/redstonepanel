const { chromium } = require('playwright');
const fs = require('fs'); const { execSync } = require('child_process');
const out = '/mnt/project-files/wordpress-plugin/shots/';
(async () => {
  const b = await chromium.launch(); const errs = [];
  const ctx = await b.newContext({ viewport: { width: 1200, height: 900 }, deviceScaleFactor: 1 });
  const pg = await ctx.newPage(); pg.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); pg.on('pageerror', e => errs.push(String(e)));
  await pg.goto('http://localhost:8080/?page_id=4'); await pg.screenshot({ path: out + 'front-panel-style.png', fullPage: true });
  // copy button
  await pg.context().grantPermissions(['clipboard-read','clipboard-write']);
  await pg.click('.rpc-copy'); await pg.waitForTimeout(300); console.log('copy label:', await pg.textContent('.rpc-copy'), 'clipboard:', await pg.evaluate(() => navigator.clipboard.readText()));
  // live refresh: change a server status in the panel's data, wait for the poll
  const f = '/home/user/wptest/panel/community.json'; const d = JSON.parse(fs.readFileSync(f)); d.servers[0].players = { online: 9, max: 20 }; d.servers[1].status = 'online'; fs.writeFileSync(f, JSON.stringify(d));
  await pg.waitForFunction(() => document.querySelector('[data-rpc-title="Survival"] [data-rpc-players]').textContent.startsWith('9/20'), null, { timeout: 100000 });
  console.log('live refresh ok:', await pg.textContent('[data-rpc-title="Survival"] [data-rpc-players]'), '|', await pg.textContent('[data-rpc-title="Bedrock Fun"] [data-rpc-pill]'));
  await pg.goto('http://localhost:8080/?page_id=5'); await pg.screenshot({ path: out + 'front-theme-style.png', fullPage: true });
  const ph = await b.newContext({ viewport: { width: 390, height: 800 }, deviceScaleFactor: 2 }); const pp = await ph.newPage();
  await pp.goto('http://localhost:8080/?page_id=4'); await pp.screenshot({ path: out + 'front-phone.png', fullPage: true });
  // admin
  await pg.goto('http://localhost:8080/wp-login.php'); await pg.fill('#user_login', 'admin'); await pg.fill('#user_pass', 'adminpass'); await pg.click('#wp-submit');
  await pg.goto('http://localhost:8080/wp-admin/options-general.php?page=rspc-community'); await pg.screenshot({ path: out + 'admin-working.png' });
  fs.writeFileSync('/home/user/wptest/cookies.json', JSON.stringify(await ctx.cookies()));
  // panel down -> after the 30 s cache and the retry gap
  execSync('docker exec wpt-panel touch /data/down'); execSync('sleep 65');
  await pg.goto('http://localhost:8080/?page_id=4'); await pg.screenshot({ path: out + 'front-panel-down.png', fullPage: true });
  await pg.goto('http://localhost:8080/wp-admin/options-general.php?page=rspc-community'); await pg.screenshot({ path: out + 'admin-panel-down.png' });
  execSync('docker exec wpt-panel rm -f /data/down');
  // block editor
  await pg.goto('http://localhost:8080/wp-admin/post.php?post=5&action=edit'); await pg.waitForTimeout(8000);
  try { await pg.click('.components-modal__header button', { timeout: 3000 }); } catch (e) {}
  await pg.screenshot({ path: out + 'block-editor.png' });
  console.log('console errors:', JSON.stringify(errs.slice(0, 5)));
  await b.close();
})();
