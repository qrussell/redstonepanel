// The sidebar's server list keeps itself current (1.41.2): a node that answers again shows its
// servers without a page reload. Run: node --test tests/js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// app.js in a bare page: just enough window/document for ServerApp to load
function loadApp(answers) {
    const el = () => ({ innerHTML: '', innerText: '', value: '', style: {}, classList: { contains: () => true, add() {}, remove() {}, toggle() {} } });
    const elements = {};
    const calls = [];
    const store = {};
    const window = {
        fetch: async url => {
            calls.push(url);
            const body = answers[url.split('?')[0]];
            return { ok: body !== undefined, status: body === undefined ? 500 : 200, json: async () => JSON.parse(JSON.stringify(body)) };
        },
        location: { replace() {} },
        addEventListener() {},
    };
    const ctx = {
        window, console, setTimeout, clearTimeout, setInterval: () => 0, clearInterval() {},
        localStorage: { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = String(v); } },
        sessionStorage: { getItem: () => null, setItem() {}, removeItem() {} },
        document: { hidden: false, getElementById: id => (elements[id] = elements[id] || el()),
                    querySelectorAll: () => [], addEventListener() {}, documentElement: el() },
    };
    ctx.fetch = (...a) => window.fetch(...a);
    vm.createContext(ctx);
    const src = fs.readFileSync(path.join(__dirname, '../../static/js/app.js'), 'utf8');
    vm.runInContext(src + '\n;globalThis.ServerApp = ServerApp;', ctx);
    const app = ctx.ServerApp;
    app.currentUser = { role: 'admin', cluster: { role: 'master' } };
    return { app, calls, list: () => elements['server-list'].innerHTML };
}

const overview = state => ({
    cluster: 'home', nodes: [
        { id: 'local', name: 'captain', state: 'ok', local: true, servers: [{ name: 'survival', edition: 'Java', status: 'online', port: 25565 }] },
        state === 'ok'
            ? { id: 'n1', name: 'batman', state: 'ok', cluster_api: 12, servers: [{ name: 'minecraft-bedrock', edition: 'Bedrock', status: 'online', port: 19132 }] }
            : { id: 'n1', name: 'batman', state, error: 'timed out', cluster_api: 12, servers: [] },
    ],
});

test('a node that answers again shows its servers at the next refresh', async () => {
    const answers = { '/api/cluster/overview': overview('unreachable') };
    const { app, calls, list } = loadApp(answers);
    app.showDashboard = () => {};
    await app.loadServers();
    assert.match(list(), /batman/);
    assert.doesNotMatch(list(), /minecraft-bedrock/);
    assert.ok(calls.includes('/api/cluster/overview?fresh=1'));

    answers['/api/cluster/overview'] = overview('ok');
    await app.refreshServerList();
    assert.strictEqual(calls[calls.length - 1], '/api/cluster/overview');   // the master's cached copy
    assert.strictEqual(app.clusterNodes[0].state, 'ok');
    assert.match(list(), /minecraft-bedrock/);
    assert.doesNotMatch(list(), /⚠️/);
});

test('a refresh that finds nothing new leaves the list alone', async () => {
    const answers = { '/api/cluster/overview': overview('ok') };
    const { app, list } = loadApp(answers);
    app.showDashboard = () => {};
    await app.loadServers();
    let drawn = 0;
    const render = app.renderSidebar;
    app.renderSidebar = function () { drawn++; return render.call(this); };
    await app.refreshServerList();
    assert.strictEqual(drawn, 0);
    answers['/api/cluster/overview'].nodes[1].servers[0].status = 'offline';
    await app.refreshServerList();
    assert.strictEqual(drawn, 1);
    assert.match(list(), /minecraft-bedrock/);
});

test('an older background answer does not undo a newer list', async () => {
    const answers = { '/api/cluster/overview': overview('ok') };
    const { app } = loadApp(answers);
    app.showDashboard = () => {};
    await app.loadServers();
    answers['/api/cluster/overview'] = overview('unreachable');
    const slow = app.refreshServerList();          // asked before the change below
    answers['/api/cluster/overview'] = overview('ok');
    await app.loadServers();
    await slow;
    assert.strictEqual(app.clusterNodes[0].state, 'ok');
});

test('a panel without nodes refreshes its own list', async () => {
    const answers = { '/api/servers': [{ name: 'survival', edition: 'Java', status: 'offline', port: 25565 }] };
    const { app, list } = loadApp(answers);
    app.currentUser = { role: 'admin' };
    app.showDashboard = () => {};
    await app.loadServers();
    answers['/api/servers'][0].status = 'online';
    await app.refreshServerList();
    assert.strictEqual(app.servers[0].status, 'online');
    assert.match(list(), /survival/);
});
