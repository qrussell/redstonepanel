// Languages (1.44): how static/js/i18n.js picks a language and turns English into it.
// Run: node --test tests/js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const SRC = fs.readFileSync(path.join(__dirname, '../../static/js/i18n.js'), 'utf8');

// i18n.js in a bare page: a saved choice and the browser's languages, nothing drawn yet
function load({ saved = null, browser = ['en-US'], strings = null } = {}) {
    const store = saved ? { rp_lang: saved } : {};
    const written = [];
    const document = {
        readyState: 'loading', cookie: '', currentScript: { src: '/static/js/i18n.js?v=1.44.0-abc' },
        documentElement: {}, addEventListener() {}, write: s => written.push(s),
    };
    const ctx = {
        localStorage: { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = String(v); } },
        navigator: { languages: browser, language: browser[0] }, document, location: { reload() {} },
    };
    ctx.window = ctx;
    vm.createContext(ctx);
    vm.runInContext(SRC, ctx);
    if (strings) ctx.RP_I18N.load(strings);
    return { I: ctx.RP_I18N, ctx, written, document };
}

test('English needs no strings and loads none', () => {
    const { I, written, document } = load();
    assert.equal(I.lang, 'en');
    assert.equal(document.documentElement.lang, 'en');
    assert.deepEqual(written, []);
    assert.equal(I.t('Saved {name}', { name: 'survival' }), 'Saved survival');
});

test("the browser's language, or the nearest one the panel has", () => {
    assert.equal(load({ browser: ['de-AT', 'en'] }).I.lang, 'de');
    assert.equal(load({ browser: ['pt-PT'] }).I.lang, 'pt-BR');
    assert.equal(load({ browser: ['ja-JP', 'fr-CA'] }).I.lang, 'fr');
    assert.equal(load({ browser: ['ja-JP'] }).I.lang, 'en');
});

test('a saved choice wins over the browser, "auto" or an unknown one does not', () => {
    assert.equal(load({ saved: 'es', browser: ['de'] }).I.lang, 'es');
    assert.equal(load({ saved: 'auto', browser: ['de'] }).I.lang, 'de');
    assert.equal(load({ saved: 'xx', browser: ['fr'] }).I.lang, 'fr');
});

test("the language's strings load before the page goes on, with the page's version", () => {
    const { written } = load({ saved: 'pt-BR' });
    assert.deepEqual(written, ['<script src="/static/i18n/pt-BR.js?v=1.44.0-abc"><\/script>']);
});

test('plain text, and text with values in it', () => {
    const { I } = load({ saved: 'es', strings: {
        'Back up now': 'Hacer copia ahora',
        'Deleted {name}': 'Eliminado {name}',
        '{count} players online': '{count} jugadores en línea',
        'Move {server} to {node}?': '¿Mover {server} a {node}?',
        'Not translated yet': '',
    } });
    assert.equal(I.t('Back up now'), 'Hacer copia ahora');
    // code that fills in the values itself
    assert.equal(I.t('Deleted {name}', { name: 'survival' }), 'Eliminado survival');
    // text the page already shows, values and all
    assert.equal(I.t('Deleted creative-lab'), 'Eliminado creative-lab');
    assert.equal(I.t('3 players online'), '3 jugadores en línea');
    assert.equal(I.t('Move survival to garage-pi?'), '¿Mover survival a garage-pi?');
    // nothing to go on: English
    assert.equal(I.t('Not translated yet'), 'Not translated yet');
    assert.equal(I.t('Something new'), 'Something new');
});

test('a value is never read as part of the sentence around it', () => {
    const { I } = load({ saved: 'de', strings: { 'Saved {name}.': '{name} gespeichert.' } });
    assert.equal(I.t('Saved my.server.'), 'my.server gespeichert.');
    assert.equal(I.t('Saved'), 'Saved');
});

test('a value that is a sentence of its own is translated too, and a value may be empty', () => {
    const { I } = load({ saved: 'de', strings: {
        'players connect to TCP port {1}; {udp}.': 'Spieler verbinden sich mit TCP-Port {1}; {udp}.',
        'gameplay uses UDP {0}': 'das Spiel nutzt UDP {0}',
        'Deploy or Import Server{0}': 'Server bereitstellen oder importieren{0}',
    } });
    assert.equal(I.t('players connect to TCP port 19132; gameplay uses UDP 19133.'),
        'Spieler verbinden sich mit TCP-Port 19132; das Spiel nutzt UDP 19133.');
    // a server name is left as it is
    assert.equal(I.t('players connect to TCP port 19132; my server.'), 'Spieler verbinden sich mit TCP-Port 19132; my server.');
    // the help link after the title is its own element
    assert.equal(I.t('Deploy or Import Server'), 'Server bereitstellen oder importieren');
});

test('the most specific pattern wins, and an icon in front is kept', () => {
    const { I } = load({ saved: 'de', strings: {
        '{0} failed: {1}': '{0} fehlgeschlagen: {1}',
        'The last backup of {0} failed: {1}': 'Das letzte Backup von {0} ist fehlgeschlagen: {1}',
    } });
    assert.equal(I.t('⚠️ The last backup of survival failed: disk full'), '⚠️ Das letzte Backup von survival ist fehlgeschlagen: disk full');
    assert.equal(I.t('Update failed: timeout'), 'Update fehlgeschlagen: timeout');
});

test('the text English shows while collecting, for a translator', () => {
    const { I } = load({ saved: 'fr', strings: { 'Start': 'Démarrer' } });
    I.collect(true);
    I.t('Start'); I.t('Stop'); I.t('Restart');
    assert.deepEqual(I.missing(), ['Restart', 'Stop']);
});
