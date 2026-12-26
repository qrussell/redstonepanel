// Any API call that comes back 401 (not signed in / session expired) sends the browser to the login page
(() => {
    const realFetch = window.fetch.bind(window);
    window.fetch = async (...args) => {
        const res = await realFetch(...args);
        const url = String(args[0] && args[0].url ? args[0].url : args[0]);
        if (res.status === 401 && !url.includes('/api/auth/login')) {
            window.location.replace('/static/login.html');
        }
        return res;
    };
})();

// Which panel a request goes to. On a cluster master, a server that lives on a node is reached
// through the master's proxy, /api/cluster/nodes/{id}/proxy/api/...; everything else is this panel.
// By default a request goes where the open server lives; opts.node picks a node explicitly
// (null = this panel), e.g. for New Server's "Where". Panel-wide calls (the server list, settings,
// users, the cluster page) use fetch() directly: they are always about this panel.
function apiUrl(path, node) {
    if (node === undefined) node = ServerApp.activeServer ? ServerApp.activeServer.node || null : null;
    if (!node || path.startsWith('/api/cluster/nodes/')) return path;
    return `/api/cluster/nodes/${encodeURIComponent(node)}/proxy${path}`;
}

function api(path, opts = {}) {
    const { node, ...init } = opts;
    return fetch(apiUrl(path, node), init);
}

// Help links: a small "? Help" link beside a section heading opens the matching page of the user manual.
// HELP_BASE is the one place that says where the manual lives: the repository's docs/guide/ folder on
// GitHub (main), which renders the pictures and diagrams and is the same for Linux and Windows panels.
// A panel with no internet still works; the link just doesn't open. HELP maps a key to a manual page,
// optionally with a #heading anchor. Chapter files are docs/guide/NN-name.md; step-by-step guides are
// docs/guide/guides/*.md.
const HELP_BASE = 'https://github.com/qrussell/redstonepanel/blob/main/docs/guide/';
const HELP = {
    // Dashboard and pages
    dashboard: '03-the-dashboard.md', ports: '03-the-dashboard.md#port-forwarding', join: '03-the-dashboard.md#join-pages',
    terminal: '03-the-dashboard.md#terminal', cluster: '18-clusters.md', deploy: '04-create-or-import-a-server.md',
    worldlib: '10-worlds-and-maps.md#the-world-library-page', worldmap: '10-worlds-and-maps.md#world-map-130',
    // A server's tabs
    overview: '05-overview.md', crash: '05-overview.md#last-crash', security: '05-overview.md#security-133',
    performance: '05-overview.md#performance', chat: '06-live-chat.md', config: '07-configuration-and-whitelist.md',
    players: '07-configuration-and-whitelist.md', maintenance: '08-maintenance.md',
    boot: '08-maintenance.md#start-at-boot', sleep: '08-maintenance.md#sleep-mode',
    restarts: '09-backups.md#scheduled-restarts', hours: '09-backups.md#opening-hours', templates: '14-templates.md',
    export: '08-maintenance.md#templates-export-update-and-uninstall', modpack: '08-maintenance.md#modpack',
    update: '08-maintenance.md#templates-export-update-and-uninstall', servertype: '08-maintenance.md#changing-a-servers-type',
    java: '08-maintenance.md#java-versions', 'run-as': 'guides/choosing-how-a-server-runs.md', memory: '08-maintenance.md#memory-and-limits',
    remove: '08-maintenance.md#removing-redstonepanel', backups: '09-backups.md', world: '10-worlds-and-maps.md',
    files: '11-files.md', mods: '12-mods-plugins-and-add-ons.md', console: '13-console.md',
    // Panel Settings (a card's key is its id)
    settings: '17-panel-settings.md', name: '17-panel-settings.md', connection: '17-panel-settings.md',
    signin: '02-sign-in.md', setup: 'guides/quick-start.md', 'servers-folder': '17-panel-settings.md#servers-folder',
    'api-tokens': '17-panel-settings.md#api-tokens', activity: '17-panel-settings.md#activity', users: '16-users.md', password: '02-sign-in.md#two-factor-sign-in',
    tunnel: 'guides/network-cloudflare-tunnel.md', 'server-names': 'guides/network-setup.md',
    storage: '17-panel-settings.md#backup-storage', sftp: '11-files.md#sftp-filezilla-winscp',
    notifications: '17-panel-settings.md#notifications', discord: '17-panel-settings.md#discord-start',
    'discord-signin': '17-panel-settings.md#sign-in-with-discord-128',
    'discord-whitelist': '17-panel-settings.md#whitelist-by-discord-128',
    'discord-access': '17-panel-settings.md#discord-access-and-the-server-list-132',
    'discord-list': '17-panel-settings.md#discord-access-and-the-server-list-132',
    'discord-chat': '17-panel-settings.md#minecraft-chat-in-discord-134',
    'discord-commands': '17-panel-settings.md#commands-from-discord-135',
    troubleshooting: '20-troubleshooting.md',
};
// Words the server sends and the panel shows as they are (a server's or service's state). Listed here so
// they're in the translation files: the page translates them like any other text.
// i18n-words
const SERVER_WORDS = ['online', 'offline', 'asleep', 'failed', 'active', 'inactive', 'activating', 'deactivating',
    'reloading', 'unknown', 'running', 'stopped', 'starting', 'stopping', 'exited', 'dead', 'enabled', 'disabled'];
// i18n-end
function helpLink(key, label = 'Help') {
    const page = HELP[key];
    if (!page) return '';
    return `<a href="${HELP_BASE}${page}" target="_blank" rel="noopener noreferrer" title="Open the manual page for this section (needs the internet)" class="ml-2 text-xs font-normal text-theme underline whitespace-nowrap">? <span>${label}</span></a>`;
}
// Fill the placeholders <span data-help="key"></span> of the static page
function applyHelpLinks(root = document) {
    root.querySelectorAll('[data-help]').forEach(el => { el.outerHTML = helpLink(el.dataset.help); });
}

const ServerApp = {
    activeServer: null,
    servers: [],
	rconOutputs: [],
    sortOrder: localStorage.getItem('serverSortOrder') || 'name-asc',
    currentUser: null,

    async init() {
        applyHelpLinks();
        this.loadPanelName();   // public, so it shows even while the sign-in check runs
        // Who is signed in? (a 401 here redirects to the login page)
        const me = await fetch('/api/auth/me');
        if (!me.ok) return;
        this.currentUser = await me.json();
        this.renderCurrentUser();
        // Panel Settings require two-factor for admins and this admin hasn't set it up yet:
        // nothing else works until they do (the API refuses it too).
        if (this.currentUser.needs_2fa_setup) {
            this.applyTheme();
            this.openAccountModal({ forced: true });
            return;
        }
        const ver = document.getElementById('panel-version');
        if (ver && this.currentUser.panel_version) {
            ver.innerText = 'v' + this.currentUser.panel_version;
            ver.title = `RedstonePanel ${this.currentUser.panel_version}` + (this.onWindows() ? ' for Windows' : '');
        }

        this.applyTheme();
        this.setupDropZones();
        this.setupPhone();
        // 1.24: just chose the first password with the installer's link: offer Windows Hello next
        let welcome = false;
        try { welcome = sessionStorage.getItem('rp_welcome') === '1'; sessionStorage.removeItem('rp_welcome'); } catch (e) {}
        if (welcome && this.onWindows()) setTimeout(() => this.openAccountModal({}), 0);
        // 1.28: back from Discord after Link Discord (or with why it didn't work)
        if (location.hash.startsWith('#discord')) {
            const h = location.hash;
            history.replaceState(null, '', location.pathname);
            setTimeout(async () => {
                await this.openAccountModal({});
                if (h === '#discord-linked') this.loadDiscordLink('Discord linked.', true);
                else this.loadDiscordLink(decodeURIComponent(h.replace(/^#discord=/, '')), false);
            }, 0);
        }
        // Many actions open the console; remember what was clicked so it can be kept in view
        document.addEventListener('click', e => {
            const el = e.target.closest && e.target.closest('button, a, input, select, label');
            if (el) this.lastClick = { el, at: Date.now() };
        }, true);
        window.addEventListener('resize', () => {
            if (this.consoleOpen()) this.setConsoleSpace(true);
        });
        this.fetchTemplates();
        const sortDropdown = document.getElementById('server-sort');
        if (sortDropdown) sortDropdown.value = this.sortOrder;
        
        await this.loadServers();
        this.startListRefresh();
    },

    // A cluster member's system as people say it (1.24: members report it; older ones are Linux)
    systemName(platform) {
        return platform === 'windows' ? 'Windows' : platform === 'container' ? 'Docker' : 'Linux';
    },

    // 1.41: the panel runs in Docker (the panel image): every server is a Docker container there
    inDocker() {
        return !!(this.currentUser && this.currentUser.in_docker);
    },

    onWindows() {
        return !!(this.currentUser && this.currentUser.system === 'windows');
    },

    // On a cluster master: the nodes from the last overview, [{id, name, state, error, ...}]
    clusterNodes: [],
    clusterLocal: null,         // a master's own entry in /api/cluster/overview (its name)

    isMaster() {
        const u = this.currentUser;
        return !!(u && u.cluster && u.cluster.role === 'master' && u.source !== 'trusted');
    },

    // --- 1.18: per-server permissions ---
    // Admins can do everything. A `user` account gets, with each server in the list, what an
    // admin ticked for it under Users → Servers (srv.perms); the API checks the same.
    can(perm, srv) {
        if (this.isAdmin()) return true;
        srv = srv || this.activeServer;
        return !!(srv && Array.isArray(srv.perms) && srv.perms.includes(perm));
    },

    // Shows only the tabs, sub-tabs and buttons this account may use on this server
    applyPerms(srv) {
        const show = (id, on) => { const el = document.getElementById(id); if (el) el.style.display = on ? '' : 'none'; };
        const c = p => this.can(p, srv);
        show('ws-power-controls', c('start') || c('power'));
        show('ws-btn-restart', c('power'));               // 1.28: "Start only" shows just Start
        show('ws-btn-stop', c('power'));
        show('tab-btn-chat', c('console'));
        show('tab-btn-properties', c('settings') || c('players'));
        show('tab-btn-maintenance', c('settings'));
        show('tab-btn-backups', c('backups'));
        show('tab-btn-world', c('view'));                  // 1.30: the world map is for anyone who can view
        show('tab-btn-files', c('files'));
        ['visual', 'raw'].forEach(t => show(`subtab-${t}`, c('settings')));
        ['players', 'access', 'permissions'].forEach(t => show(`subtab-${t}`, c('players')));
        show('export-card', c('files'));
        show('world-export-card', c('backups'));
        show('world-rename-card', c('settings'));
    },

    firstConfigSubTab() {
        return this.can('settings') ? 'visual' : 'players';
    },

    sameServer(a, b) {
        return !!(a && b && a.name === b.name && (a.node || null) === (b.node || null));
    },

    // "minecraft-java-1" here, or "minecraft-java-1 · Basement" for a node's server
    serverLabel(srv) {
        return srv.node ? `${srv.name} · ${srv.nodeName}` : srv.name;
    },

    // --- Phones (1.16.10) ---
    // Below the md breakpoint the sidebar is a menu behind the ☰ button in the top bar.
    // Picking anything in it (a server, Dashboard, New Server…) closes it again; folding a group
    // or changing the sort order doesn't.
    setupPhone() {
        const aside = document.getElementById('sidebar');
        aside.addEventListener('click', e => {
            const hit = e.target.closest('button, [onclick]');
            if (hit && !hit.hasAttribute('aria-expanded') && aside.contains(hit)) this.closeNav();
        });
        document.addEventListener('keydown', e => { if (e.key === 'Escape' && this.navOpen()) this.closeNav(); });
        window.matchMedia('(min-width: 768px)').addEventListener('change', e => { if (e.matches) this.closeNav(); });
        this.registerServiceWorker();
    },

    navOpen() {
        return document.body.classList.contains('rp-nav-open');
    },

    openNav() {
        document.body.classList.add('rp-nav-open');
        document.getElementById('nav-backdrop').classList.remove('hidden');
        document.getElementById('btn-nav').setAttribute('aria-expanded', 'true');
    },

    closeNav() {
        if (!this.navOpen()) return;
        document.body.classList.remove('rp-nav-open');
        document.getElementById('nav-backdrop').classList.add('hidden');
        document.getElementById('btn-nav').setAttribute('aria-expanded', 'false');
    },

    // What the phone's top bar says: the open server, the dashboard or the cluster page
    setMobileTitle(title, subtitle) {
        document.getElementById('mobile-title').innerText = title;
        document.getElementById('mobile-subtitle').innerText = subtitle || '';
    },

    // Live Chat on a phone: once the on-screen keyboard has opened (and the page has shrunk to
    // the space above it), bring the message box back into view.
    keepInView(el) {
        if (window.matchMedia('(min-width: 768px)').matches) return;
        setTimeout(() => el.scrollIntoView({ block: 'nearest' }), 300);
    },

    // Installing the panel as an app needs a service worker. It caches nothing (a panel that
    // can't reach its server has nothing true to show); when the server can't be reached it
    // says so instead of the browser's error page. Browsers only allow it over HTTPS (or on
    // localhost), so on plain HTTP this quietly does nothing.
    registerServiceWorker() {
        if (!('serviceWorker' in navigator) || !window.isSecureContext) return;
        navigator.serviceWorker.register('/static/sw.js', { scope: '/static/' }).catch(() => { /* an app is optional */ });
    },

    // --- "Open on your phone" (desktop): a QR code of this panel's address ---
    // Made by this panel (core/qr.py, GET /api/phone-qr), never an outside service. If the panel
    // was opened as localhost, a phone can't use that, so the machine's network addresses are
    // offered instead (from the dashboard's host info).
    async openPhoneQr() {
        const esc = t => this.escapeHtml(String(t ?? ''));
        const here = window.location;
        const port = here.port ? `:${here.port}` : '';
        const local = /^(localhost|127\.|\[::1\]$|::1$)/.test(here.hostname);
        let urls = local ? [] : [`${here.protocol}//${here.host}/`];
        let ips = [];
        try {
            if (!this.dashData) {
                const res = await fetch('/api/host');
                if (res.ok) this.dashData = await res.json();
            }
            ips = (this.dashData && this.dashData.host && this.dashData.host.ips) || [];
        } catch (e) { /* the current address is enough */ }
        ips.filter(ip => !/^(127\.|::1$|fe80:)/i.test(ip)).forEach(ip => {
            const u = `${here.protocol}//${ip.includes(':') ? `[${ip}]` : ip}${port}/`;
            if (!urls.includes(u)) urls.push(u);
        });
        if (!urls.length) urls = [`${here.protocol}//${here.host}/`];
        const https = here.protocol === 'https:';
        document.getElementById('modal-content').innerHTML = `
            <h3 class="text-lg font-bold text-gray-900 dark:text-white mb-1">📱 Open on your phone</h3>
            <p class="text-sm text-gray-600 dark:text-gray-300 mb-3">Point your phone's camera at the code. Your phone needs to be able to reach this address, usually by being on the same network.</p>
            <div class="rp-qr mx-auto w-60 max-w-full" id="phone-qr"></div>
            ${urls.length > 1 ? `<select id="phone-qr-url" onchange="ServerApp.drawPhoneQr(this.value)" class="mt-3 w-full bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-sm text-gray-900 dark:text-white">
                ${urls.map(u => `<option value="${esc(u)}">${esc(u)}</option>`).join('')}</select>`
                : `<p class="mt-3 text-center font-mono text-sm break-all text-gray-900 dark:text-gray-200" id="phone-qr-text">${esc(urls[0])}</p>`}
            <p class="text-xs text-gray-500 dark:text-gray-400 mt-3">${https
                ? `To keep it on your home screen, choose <b>Install app</b> (Android) or <b>Share → Add to Home Screen</b> (iPhone). It opens without the browser's bars.${/^self/.test(((this.dashData || {}).services || {}).https ? this.dashData.services.https.mode : '') ? ' With a self-signed certificate your phone will warn you first, as this browser did.' : ''}`
                : `The panel uses plain HTTP, so phones can only add it to the home screen as a bookmark. To install it as an app, turn on HTTPS in Panel Settings.`}</p>
            <button onclick="document.getElementById('modal-overlay').classList.add('hidden')" class="mt-4 w-full px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white font-bold transition">Close</button>`;
        document.getElementById('modal-overlay').classList.remove('hidden');
        this.drawPhoneQr(urls[0]);
    },

    drawPhoneQr(url) {
        const box = document.getElementById('phone-qr');
        box.innerHTML = `<img src="/api/phone-qr?url=${encodeURIComponent(url)}" alt="QR code for ${this.escapeHtml(url)}" class="block w-full h-auto">`;
        box.querySelector('img').onerror = () => {
            box.innerHTML = `<p class="text-sm text-red-600 p-4">Couldn't make a QR code for this address.</p>`;
        };
    },

    // Asks every node afresh: it runs after a change (a new, moved or removed server), so the
    // master's 10-second copy of a node's list would hide it (1.24.1). The Cluster page's timer
    // uses that copy.
    async loadServers() {
        this.listSeq++;                 // a background refresh still on its way is older: it is dropped
        const list = await this.fetchServerList(true);
        this.servers = list.servers;
        this.clusterNodes = list.nodes;
        this.clusterLocal = list.local;
                
        this.applySort();
        this.renderSidebar();
        this.loadRemovedServers();

        // Nothing selected: show the dashboard (unless the cluster page is open)
        if (!this.activeServer && document.getElementById('dashboard').classList.contains('hidden')
            && document.getElementById('cluster-view').classList.contains('hidden')
            && document.getElementById('worlds-view').classList.contains('hidden')) {
            this.showDashboard();
        }

        if (this.activeServer) {
            const srv = this.servers.find(s => this.sameServer(s, this.activeServer));
            if (srv) this.openWorkspace(srv);
        }
    },
    
    // The server list: { servers, nodes, local }. On a cluster master, every member's servers
    // (a node's marked with it), its nodes and its own entry; else this panel's own servers.
    // fresh asks every node now; without it the master's copy from the last 10 seconds is used.
    async fetchServerList(fresh) {
        if (this.isMaster()) {
            try {
                const res = await fetch('/api/cluster/overview' + (fresh ? '?fresh=1' : ''));
                if (res.ok) {
                    const ov = await res.json();
                    return {
                        nodes: ov.nodes.filter(n => !n.local),
                        local: ov.nodes.find(n => n.local) || null,
                        servers: ov.nodes.flatMap(n => (n.servers || []).map(s => n.local ? { ...s, node: null }
                            : { ...s, node: n.id, nodeName: n.name, nodeApi: n.cluster_api || 1 })),
                    };
                }
            } catch (e) { /* this panel's own list below */ }
        }
        const res = await fetch('/api/servers');
        return { servers: await res.json(), nodes: this.clusterNodes, local: this.clusterLocal };
    },

    // What the sidebar shows, to tell whether a refresh changed anything
    listShape() {
        return JSON.stringify([this.servers, this.clusterNodes.map(n => [n.id, n.name, n.state, n.cluster_api]),
                               this.clusterLocal && this.clusterLocal.name]);
    },

    // Keeps the server list current while the panel is open: a node that stops or starts
    // answering, and servers that start or stop elsewhere (Discord, opening hours, a crash),
    // show without reloading the page. Only the list is redrawn, and only when it changed;
    // an open server's page is left as it is.
    listTimer: null,
    listSeq: 0,

    startListRefresh() {
        clearInterval(this.listTimer);
        this.listTimer = setInterval(() => { if (!document.hidden) this.refreshServerList(); }, 15000);
    },

    async refreshServerList() {
        const seq = this.listSeq;
        let list;
        try {
            list = await this.fetchServerList(false);
        } catch (e) { return; }                     // not answering now: try again next time
        // loadServers ran meanwhile (after a change): its answer is newer than this one
        if (seq !== this.listSeq || !list || !Array.isArray(list.servers)) return;
        const before = this.listShape();
        this.servers = list.servers;
        this.clusterNodes = list.nodes;
        this.clusterLocal = list.local;
        this.applySort();
        if (this.listShape() !== before) this.renderSidebar();
    },

    // --- Which panel is this? (several servers may each run one) ---
    panelName: '',

    async loadPanelName() {
        try {
            const res = await fetch('/api/panel-info');
            if (res.ok) this.showPanelName((await res.json()).name);
        } catch (e) { /* the name is a convenience; the panel works without it */ }
    },

    showPanelName(name) {
        this.panelName = name || '';
        const el = document.getElementById('panel-name');
        if (el) {
            el.innerText = this.panelName;
            el.title = this.panelName;
        }
        document.title = this.panelName ? `${this.panelName} · RedstonePanel` : 'RedstonePanel';
    },

    // --- Theming & Preferences ---
    themeMode: localStorage.getItem('rp_themeMode') || 'dark',
    themeColor: localStorage.getItem('rp_themeColor') || 'redstone',

    accents: [['redstone', 'Redstone Red', '#d9261b'], ['diamond', 'Diamond Blue', '#2563eb'],
              ['emerald', 'Emerald Green', '#059669'], ['amethyst', 'Amethyst Purple', '#7c3aed']],

    applyTheme() {
        document.documentElement.classList.toggle('dark', this.themeMode === 'dark');
        document.documentElement.setAttribute('data-theme', this.themeColor);
        this.renderThemeControls();
    },

    // The light/dark switch and the accent colour dot: in the page's top right corner on a
    // desktop, at the right end of the top bar on a phone. One click each, saved in this browser.
    renderThemeControls() {
        const dark = this.themeMode === 'dark';
        const to = dark ? 'light' : 'dark';
        const btn = 'w-11 h-11 md:w-10 md:h-10 flex items-center justify-center rounded-full text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white transition';
        const sun = '<svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>';
        const moon = '<svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>';
        const dots = this.accents.map(([id, name, hex]) => `<button onclick="ServerApp.setAccent('${id}')" title="${name}" aria-label="${name}" aria-pressed="${id === this.themeColor}" class="w-11 h-11 md:w-9 md:h-9 flex items-center justify-center rounded-full hover:bg-gray-200 dark:hover:bg-gray-700"><span class="w-5 h-5 rounded-full ${id === this.themeColor ? 'ring-2 ring-offset-2 ring-gray-500 dark:ring-gray-300 ring-offset-white dark:ring-offset-gray-800' : ''}" style="background:${hex}"></span></button>`).join('');
        document.querySelectorAll('.theme-controls').forEach(el => {
            const open = !!el.querySelector('.accent-menu:not(.hidden)');
            el.innerHTML = `
                <div class="relative">
                    <button onclick="ServerApp.toggleAccentMenu(this)" title="Accent color" aria-label="Accent color" aria-haspopup="true" aria-expanded="${open}" class="${btn}"><span class="w-4 h-4 rounded-full bg-theme"></span></button>
                    <div class="accent-menu ${open ? '' : 'hidden'} absolute right-0 top-full mt-1 flex gap-1 p-1.5 rounded-lg shadow-xl bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 z-30">${dots}</div>
                </div>
                <button onclick="ServerApp.toggleThemeMode()" title="Switch to ${to} mode" aria-label="Switch to ${to} mode" class="${btn}">${dark ? sun : moon}</button>`;
            if (window.RP_I18N) el.insertBefore(this.languageMenu(btn), el.firstChild);
        });
    },

    // 1.44: the language button (a globe) and its menu: Automatic (the browser's language) or one of
    // the languages the panel has, each in its own words. Choosing one reloads the page in it.
    languageMenu(btn) {
        const I = window.RP_I18N, saved = I.saved();
        const globe = '<svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>';
        const item = (code, name, on) => `<button type="button" role="menuitemradio" aria-checked="${on}" ${code === 'auto' ? '' : `lang="${code}"`} onclick="RP_I18N.setLanguage('${code}')" class="block w-full text-left whitespace-nowrap px-3 py-2 md:py-1.5 rounded text-sm ${on ? 'font-bold text-theme' : 'text-gray-800 dark:text-gray-200'} hover:bg-gray-100 dark:hover:bg-gray-700">${name}</button>`;
        const wrap = document.createElement('div');
        wrap.className = 'relative';
        wrap.innerHTML = `
            <button onclick="ServerApp.toggleAccentMenu(this)" title="Language" aria-label="Language" aria-haspopup="true" aria-expanded="false" class="${btn}">${globe}</button>
            <div role="menu" class="accent-menu hidden absolute right-0 top-full mt-1 p-1.5 rounded-lg shadow-xl bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 z-30">
                ${item('auto', I.t('Automatic (browser language)'), saved === 'auto')}
                <div translate="no">${I.languages.map(([code, name]) => item(code, name, saved === code)).join('')}</div>
            </div>`;
        return wrap;
    },

    toggleThemeMode() {
        this.themeMode = this.themeMode === 'dark' ? 'light' : 'dark';
        try { localStorage.setItem('rp_themeMode', this.themeMode); } catch (e) {}
        this.applyTheme();
    },

    toggleAccentMenu(btn) {
        const menu = btn.nextElementSibling;
        const show = menu.classList.contains('hidden');
        this.closeAccentMenus();
        menu.classList.toggle('hidden', !show);
        btn.setAttribute('aria-expanded', String(show));
        if (show && !this._accentCloser) {
            // A click anywhere else, or Esc, closes it
            this._accentCloser = true;
            document.addEventListener('click', e => { if (!e.target.closest('.theme-controls')) this.closeAccentMenus(); });
            document.addEventListener('keydown', e => { if (e.key === 'Escape') this.closeAccentMenus(); });
        }
    },

    closeAccentMenus() {
        document.querySelectorAll('.theme-controls .accent-menu').forEach(m => {
            m.classList.add('hidden');
            m.previousElementSibling.setAttribute('aria-expanded', 'false');
        });
    },

    setAccent(color) {
        this.themeColor = color;
        try { localStorage.setItem('rp_themeColor', color); } catch (e) {}
        this.closeAccentMenus();
        this.applyTheme();
    },

    changeSortOrder(order) {
        this.sortOrder = order;
        localStorage.setItem('serverSortOrder', order); 
        this.applySort();
        this.renderSidebar();
    },

    applySort() {
        this.servers.sort((a, b) => {
            if (this.sortOrder === 'name-asc') {
                return a.name.localeCompare(b.name);
            } else if (this.sortOrder === 'name-desc') {
                return b.name.localeCompare(a.name);
            } else if (this.sortOrder === 'status-online') {
                if (a.status === b.status) return a.name.localeCompare(b.name);
                return a.status === 'online' ? -1 : 1;
            }
            return 0;
        });
    },

    // Sidebar headings the user collapsed (kept in this browser): 'java', 'bedrock', 'other',
    // 'node:<id>' for a whole node, 'node:<id>:java' and so on for a node's editions
    collapsedGroups: (() => {
        try { return new Set(JSON.parse(localStorage.getItem('rp_collapsedGroups') || '[]')); } catch (e) { return new Set(); }
    })(),

    toggleGroup(key) {
        if (this.collapsedGroups.has(key)) this.collapsedGroups.delete(key);
        else this.collapsedGroups.add(key);
        try { localStorage.setItem('rp_collapsedGroups', JSON.stringify([...this.collapsedGroups])); } catch (e) {}
        this.renderSidebar();
    },

    // The "Find a server" box (desktop): only servers whose name (or node's name) contains the text
    // are listed, and folded groups open while it is in use.
    setServerFilter(text) {
        this.serverFilter = String(text || '').trim().toLowerCase();
        this.renderSidebar();
    },

    renderSidebar() {
        const list = document.getElementById('server-list');
        const q = this.serverFilter || '';
        const shown = q ? this.servers.filter(s => `${s.name} ${s.nodeName || ''}`.toLowerCase().includes(q)) : this.servers;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const editions = [['java', 'Java Edition', s => s.edition === 'Java'],
                          ['bedrock', 'Bedrock Edition', s => s.edition === 'Bedrock'],
                          ['other', 'Unknown / Other', s => s.edition !== 'Java' && s.edition !== 'Bedrock']];

        const serverRow = srv => {
            const lamp = this.lamp(srv);
            const isActive = this.sameServer(this.activeServer, srv) ? 'rp-active bg-gray-200 dark:bg-gray-800' : 'hover:bg-gray-100 dark:hover:bg-gray-800';
            return `
                <div onclick="ServerApp.openWorkspace(${JSON.stringify(srv).replace(/"/g, '&quot;')})"
                     class="p-3 rounded cursor-pointer transition flex items-center gap-3 ${isActive}">
                    ${lamp}
                    <div class="min-w-0">
                        <div class="font-bold text-gray-900 dark:text-gray-200 truncate">${esc(srv.name)}${this.hasProxyProblem(srv) || this.hasConnectProblem(srv) ? ' <span class="text-yellow-600" title="Players may not be able to connect: see Overview">⚠</span>' : ''}</div>
                        <div class="text-xs text-gray-500">${esc(srv.edition)}${srv.version ? ' ' + esc(srv.version) : ''} • Port ${srv.port}${this.updateBadge(srv)}</div>
                    </div>
                </div>`;
        };

        // A heading that folds what's under it. When folded it shows how many servers it holds
        // and how many are online, so a folded group still tells you something.
        // level: 'top' (this machine's editions), 'node' (a cluster node) or 'sub' (a node's editions)
        const heading = (key, title, servers, level) => {
            const open = !!q || !this.collapsedGroups.has(key);
            const online = servers.filter(s => s.status === 'online').length;
            const count = servers.length ? `<span class="ml-auto font-normal normal-case tracking-normal">${open ? servers.length : `${online}/${servers.length} online`}</span>` : '';
            return `<button type="button" onclick="ServerApp.toggleGroup(${this.jsArg(key)})" aria-expanded="${open}"
                        class="w-full flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider rounded hover:text-gray-900 dark:hover:text-gray-100 transition ${level === 'node' ? 'text-gray-700 dark:text-gray-300' : 'text-gray-500'} ${level === 'sub' ? 'mt-2 mb-1 pl-5 pr-3' : 'mt-4 mb-1 px-3'}">
                        <span class="inline-block w-3 text-center transition-transform ${open ? 'rotate-90' : ''}" aria-hidden="true">▸</span>
                        <span class="truncate">${title}</span>${count}
                    </button>`;
        };

        // Edition groups for one machine. On a node they sit under its heading, indented.
        const editionGroups = (servers, prefix, sub) => editions.map(([id, title, match]) => {
            const group = servers.filter(match);
            if (!group.length) return '';
            const key = prefix + id;
            return heading(key, title, group, sub ? 'sub' : 'top')
                + ((!q && this.collapsedGroups.has(key)) ? '' : `<div class="${sub ? 'pl-3' : ''}">${group.map(serverRow).join('')}</div>`);
        }).join('');

        // A cluster master with nodes: its own servers sit under its own name (its Panel name, or
        // else its host name) like each node's, so every machine in the list is named (1.33).
        const own = shown.filter(s => !s.node);
        let html;
        if (this.clusterNodes.length && this.clusterLocal) {
            const key = 'node:local';
            html = (q && !own.length) ? '' : heading(key, `🌐 ${esc(this.clusterLocal.name)} <span class="normal-case tracking-normal font-normal text-gray-500">(master)</span>`, own, 'node');
            if (!own.length && !q) html += '<div class="text-xs text-yellow-600 dark:text-yellow-500 px-3 mb-1">No servers yet.</div>';
            if (q || !this.collapsedGroups.has(key)) html += editionGroups(own, `${key}:`, true);
        } else {
            html = editionGroups(own, '', false);
        }
        // A cluster master: each node's servers under the node's name, split by edition like this machine's
        this.clusterNodes.forEach(n => {
            const servers = shown.filter(s => s.node === n.id);
            if (q && !servers.length) return;   // searching: a machine with no match is left out, not "No servers yet"
            const key = `node:${n.id}`;
            const note = n.state !== 'ok' ? `⚠️ ${esc(this.clusterStates[n.state] || n.state)}`
                : (n.cluster_api || 1) < 2 ? 'Update RedstonePanel on this node to manage its servers here.'
                : (servers.length ? '' : 'No servers yet.');
            html += heading(key, `🌐 ${esc(n.name)}`, servers, 'node');
            if (note) html += `<div class="text-xs text-yellow-600 dark:text-yellow-500 px-3 mb-1">${note}</div>`;
            if (q || !this.collapsedGroups.has(key)) html += editionGroups(servers, `${key}:`, true);
        });
        if (q && !shown.length) html = '<div class="text-sm text-gray-500 dark:text-gray-400 px-3 py-2">No server matches.</div>';
        list.innerHTML = html;
    },

    async openWorkspace(srv) {
        this.activeServer = srv;
		this.chatHistoryIndex = -1;
		// Clear previous command outputs so they don't bleed into the new server tab
		this.rconOutputs = [];
        
		this.closeCluster();
		this.hideDashboard();
		document.getElementById('workspace').classList.remove('hidden');
        this.renderSidebar();

        this.updateAddonsTab(srv);
        this.applyPerms(srv);
        document.getElementById('ws-title').innerText = srv.name;
        document.getElementById('ws-subtitle').innerText = srv.node ? `🌐 ${srv.nodeName}: ${srv.directory}` : srv.directory;
        const wsIcon = srv.status === 'online' ? '🟢' : srv.sleeping ? '💤' : '🔴';
        document.getElementById('ws-status').innerText = wsIcon;
        document.getElementById('ws-status').title = srv.sleeping ? 'Asleep: starts when a player joins' : '';
        this.setMobileTitle(`${wsIcon} ${srv.name}`, srv.node ? `🌐 ${srv.nodeName}` : `${srv.edition}${srv.version ? ' ' + srv.version : ''}`);
        
        // Populate the live chat RCON port badge
        const rconBadge = document.getElementById('chat-rcon-port');
        if (rconBadge) rconBadge.innerText = srv.rcon_port;
        
        // Minecraft version; for Java also whether the installed Java is new enough to run it
        const esc = t => this.escapeHtml(String(t));
        let versionNote = '';
        if (srv.edition === 'Java' && srv.java_required) {
            if (!srv.java_installed) {
                versionNote = `<p class="text-xs text-red-500 mt-1">Needs Java ${esc(srv.java_required)}; Java isn't installed</p>`;
            } else if (srv.java_installed < srv.java_required) {
                versionNote = `<p class="text-xs text-red-500 mt-1">Needs Java ${esc(srv.java_required)}; installed: Java ${esc(srv.java_installed)}</p>`;
            } else {
                versionNote = `<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">Java ${esc(srv.java_installed)} (needs ${esc(srv.java_required)}+)</p>`;
            }
        } else if (!srv.version && srv.edition === 'Bedrock') {
            versionNote = `<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">Shown after the server's next start</p>`;
        }
        if (srv.update) {
            versionNote += `<p class="text-xs mt-1"><button onclick="ServerApp.switchTab('maintenance')" class="text-theme underline" title="Open Maintenance to update">⬆ Update available: ${esc(srv.update.label)}</button></p>`;
        }
        document.getElementById('overview-stats').innerHTML = `
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 p-4 rounded shadow-sm"><p class="text-gray-500 dark:text-gray-400 text-xs">Status</p><p class="font-bold uppercase ${srv.status === 'online' ? 'text-green-500' : srv.sleeping ? 'text-blue-600 dark:text-blue-400' : 'text-red-500'}">${srv.status === 'online' ? srv.status : srv.sleeping ? 'asleep' : srv.status}</p>${srv.sleeping ? '<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">Starts when a player joins</p>' : ''}</div>
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 p-4 rounded shadow-sm"><p class="text-gray-500 dark:text-gray-400 text-xs">Engine</p><p class="font-bold text-blue-600 dark:text-blue-400">${srv.edition}</p>${srv.run_as && srv.run_as !== 'service' ? `<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">📦 ${this.containerLabel(srv)}</p>` : ''}</div>
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 p-4 rounded shadow-sm"><p class="text-gray-500 dark:text-gray-400 text-xs">Minecraft Version</p><p class="font-bold text-gray-900 dark:text-gray-200">${srv.version ? esc(srv.version) : 'Unknown'}</p>${versionNote}</div>
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 p-4 rounded shadow-sm"><p class="text-gray-500 dark:text-gray-400 text-xs">Port (TCP/UDP)</p><p class="font-bold text-gray-900 dark:text-gray-200">${srv.port}</p></div>
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 p-4 rounded shadow-sm"><p class="text-gray-500 dark:text-gray-400 text-xs">Max RAM</p><p class="font-bold text-gray-900 dark:text-gray-200">${srv.ram}</p></div>
        `;
        document.getElementById('overview-notes').innerHTML = this.serverNotes(srv);
        document.getElementById('overview-crash').innerHTML = '';
        this.loadCrash();
        document.getElementById('overview-security').innerHTML = '';
        this.loadSecurity();
        this.perfData = null;
        document.getElementById('overview-perf').innerHTML = '<p class="text-sm text-gray-500">Loading performance…</p>';

        // A search typed for the previous server shouldn't hide this one's properties
        const propSearch = document.getElementById('prop-search');
        if (propSearch) propSearch.value = '';

        this.switchTab('overview');
        if (this.can('settings', srv)) this.switchConfigSubTab('visual');
    },

    // --- 1.17.1: the "Last crash" card on the Overview (core/crashes.py)
    async loadCrash() {
        const srv = this.activeServer;
        const box = document.getElementById('overview-crash');
        if (!srv || !box) return;
        let rec = null;
        try {
            const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/crash`);
            if (res.ok) rec = (await res.json()).crash;
        } catch (e) { /* no card */ }
        if (this.activeServer !== srv) return;
        this.crash = rec;
        box.innerHTML = rec && !rec.dismissed ? this.crashCard(rec) : '';
    },

    crashCard(rec) {
        const esc = t => this.escapeHtml(String(t));
        const admin = this.isAdmin();
        const noun = rec.noun || 'mod';
        const verb = rec.crashed === false ? 'stopped' : 'crashed';
        const causes = (rec.causes || []).map(c => `
            <div class="mt-2">
                <p class="font-bold text-gray-900 dark:text-white">${esc(c.title)}</p>
                <p class="text-gray-800 dark:text-gray-200">${esc(c.text)}</p>
                <p class="text-gray-600 dark:text-gray-400"><b>Fix:</b> ${esc(c.fix)}</p>
                ${admin && /port/.test(c.id || '') ? `<button onclick="ServerApp.openPorts()" class="mt-1 underline text-theme">Open the Port check</button>` : ''}
            </div>`).join('');
        const suspects = (rec.suspects || []).filter(s => s.present !== false).map(s => `
            <div class="mt-2 flex flex-wrap items-center gap-2">
                <span>Likely ${esc(noun)}: <b>${esc(s.name)}</b> <span class="font-mono text-xs text-gray-500 dark:text-gray-400">${esc(s.file)}</span>${s.enabled ? '' : ' (turned off)'}</span>
                ${admin && s.enabled ? `<button onclick="ServerApp.crashTurnOff(${this.jsArg(s.file)})" class="bg-theme hover-bg-theme text-white px-3 py-1.5 rounded text-sm font-bold">Turn off and restart</button>` : ''}
            </div>`).join('');
        const undo = rec.undo && admin ? `
            <div class="mt-2 flex flex-wrap items-center gap-2">
                <span>The last ${esc(noun)} update was ${esc(this.fmtAgo(rec.undo.at))} (${esc((rec.undo.files || []).join(', '))}).</span>
                <button onclick="ServerApp.crashUndo()" class="bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white px-3 py-1.5 rounded text-sm font-bold">Undo the last ${esc(noun)} update</button>
            </div>` : '';
        const none = !causes && !suspects ? `<p class="mt-2 text-gray-700 dark:text-gray-300">No known cause was found. The highlighted lines below are the errors to look at.</p>` : '';
        const lines = (rec.lines || []);
        const hl = lines.filter(l => l.hl).length;
        const log = lines.length ? `
            <details class="mt-3">
                <summary class="cursor-pointer text-sm text-theme">${esc(rec.source || 'Log')}: ${hl} error line${hl === 1 ? '' : 's'} highlighted (${lines.length} lines)</summary>
                <pre class="mt-2 max-h-80 overflow-auto text-xs font-mono p-2 rounded bg-gray-900 text-gray-300">${lines.map(l => l.hl
                    ? `<span class="text-red-300 bg-red-900/40">${esc(l.text)}</span>` : esc(l.text)).join('\n')}</pre>
            </details>` : '';
        return `
            <section class="p-4 rounded border border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-900/20 text-sm text-gray-900 dark:text-gray-100">
                <div class="flex items-start justify-between gap-2">
                    <h3 class="font-bold text-base">💥 Last crash: ${esc(verb)} ${esc(this.fmtAgo(rec.at))}${rec.exit ? ` <span class="font-normal text-xs text-gray-500 dark:text-gray-400">(${esc(rec.exit)})</span>` : ''}${helpLink('crash')}</h3>
                    ${this.can('power') ? `<button onclick="ServerApp.dismissCrash()" class="text-xs underline text-gray-600 dark:text-gray-400 whitespace-nowrap">Dismiss</button>` : ''}
                </div>
                ${causes}${suspects}${undo}${none}${log}
            </section>`;
    },

    async crashTurnOff(file) {
        const srv = this.activeServer;
        if (!await rpConfirm(`Turn off ${file} (renamed to ${file}.disabled) and restart ${srv.name}?`)) return;
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/crash/turn-off`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ file }) });
        if (!res.ok) return alert(await this.apiError(res));
        this.addonsChanged = this.addonsChanged || {};
        this.addonsChanged[srv.name] = true;
        await this.loadCrash();
    },

    async crashUndo() {
        const srv = this.activeServer;
        if (!await rpConfirm(`Put back the files the last update replaced and restart ${srv.name}?`)) return;
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/crash/undo`, { method: 'POST' });
        if (!res.ok) return alert(await this.apiError(res));
        this.addonsChanged = this.addonsChanged || {};
        this.addonsChanged[srv.name] = true;
        await this.loadCrash();
    },

    async dismissCrash() {
        const srv = this.activeServer;
        await api(`/api/servers/${encodeURIComponent(srv.name)}/crash`, { method: 'DELETE' });
        await this.loadCrash();
    },

    // --- 1.33: the Security card on the Overview (core/security.py)
    async loadSecurity() {
        const srv = this.activeServer;
        const box = document.getElementById('overview-security');
        if (!srv || !box) return;
        let rep = null;
        try {
            const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/security`);
            if (res.ok) rep = await res.json();
        } catch (e) { /* no card */ }
        if (this.activeServer !== srv) return;
        this.security = rep;
        box.innerHTML = rep ? this.securityCard(rep) : '';
    },

    securityCard(rep) {
        const esc = t => this.escapeHtml(String(t === null || t === undefined ? '' : t));
        const admin = this.isAdmin();
        const icon = { error: '⛔', warn: '⚠️', info: 'ℹ️', ok: '✅' };
        const tone = { error: 'border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-900/20',
            warn: 'border-yellow-300 dark:border-yellow-800 bg-yellow-50 dark:bg-yellow-900/20',
            info: 'border-gray-200 dark:border-gray-700', ok: 'border-gray-200 dark:border-gray-700' };
        const reach = { public: 'Reachable from the internet', shared: 'Its address is on a join page', home: 'Looks home-network only' };
        const openLabel = { properties: 'Open Properties', players: 'Open Players', maintenance: 'Open Maintenance' };
        const btn = 'px-3 py-1.5 rounded text-sm font-bold';
        const items = (rep.items || []).filter(i => i.level !== 'ok');
        const good = (rep.items || []).filter(i => i.level === 'ok');
        const rows = items.map(i => {
            const acc = i.accepted;
            const actions = [];
            if (!acc && admin && i.fix) actions.push(`<button onclick="ServerApp.securityFix(${this.jsArg(i.fix)}, ${this.jsArg(i.fix_label)}, this)" class="bg-theme hover-bg-theme text-white ${btn}">${esc(i.fix_label)}</button>`);
            if (!acc && i.open) actions.push(`<button onclick="ServerApp.securityOpen(${this.jsArg(i.open)})" class="underline text-theme text-sm">${esc(openLabel[i.open] || 'Open')}</button>`);
            if (!acc && admin && i.level !== 'info') actions.push(`<button onclick="ServerApp.securityAccept(${this.jsArg(i.id)}, ${this.jsArg(i.title)})" class="underline text-gray-600 dark:text-gray-400 text-sm">Accept risk</button>`);
            if (acc && admin) actions.push(`<button onclick="ServerApp.securityUnaccept(${this.jsArg(i.id)})" class="underline text-gray-600 dark:text-gray-400 text-sm">Take back</button>`);
            const accLine = acc ? `<p class="text-xs text-gray-600 dark:text-gray-400 mt-1">Accepted by ${esc(acc.by)} ${esc(this.fmtAgo(acc.at))}${acc.note ? `: “${esc(acc.note)}”` : ''}. It shows again if the setting or who can reach the server changes.</p>` : '';
            return `<div class="p-3 rounded border ${acc ? tone.info + ' opacity-70' : tone[i.level] || tone.info} text-sm text-gray-900 dark:text-gray-100">
                <p class="font-bold">${acc ? '☑️' : icon[i.level] || 'ℹ️'} ${esc(i.title)}</p>
                ${i.text ? `<p class="mt-1 text-gray-800 dark:text-gray-200">${esc(i.text)}</p>` : ''}${accLine}
                ${actions.length ? `<div class="mt-2 flex flex-wrap items-center gap-3">${actions.join('')}</div>` : ''}
            </div>`;
        }).join('');
        const okLine = good.length ? `<p class="text-xs text-gray-600 dark:text-gray-400 mt-2">✅ ${good.map(g => esc(g.title)).join(' · ')}</p>` : '';
        const head = rep.level === 'error' ? '⛔' : rep.level === 'warn' ? '⚠️' : '🛡️';
        return `
            <section class="p-4 rounded border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 shadow-sm">
                <div class="flex flex-wrap items-baseline justify-between gap-2">
                    <h3 class="font-bold text-base text-gray-900 dark:text-white">${head} Security${items.length ? '' : ': nothing found'}${helpLink('security')}</h3>
                    <span class="text-xs text-gray-500 dark:text-gray-400" title="${esc(rep.exposure_why)}">${esc(reach[rep.exposure] || '')}: ${esc(rep.exposure_why)}</span>
                </div>
                ${rows ? `<div class="mt-3 space-y-2">${rows}</div>` : ''}${okLine}
            </section>`;
    },

    securityOpen(where) {
        if (where === 'maintenance') return this.switchTab('maintenance');
        this.switchTab('properties');
        this.switchConfigSubTab(where === 'players' ? 'players' : 'visual');
    },

    async securityFix(fix, label, el) {
        const srv = this.activeServer;
        const ask = {
            whitelist_on: `${label} for ${srv.name}? The ops and everyone who played in the last 7 days are added first.`,
            whitelist_fill: `Add the ops and everyone who played in the last 7 days to ${srv.name}'s list?`,
            rcon_password: `Give ${srv.name} a new random RCON password? A running server restarts to use it.`,
            rcon_close: `Remove the firewall rule that lets other machines reach ${srv.name}'s RCON port?`,
        }[fix] || `${label}?`;
        if (!await rpConfirm(ask)) return;
        if (el) el.disabled = true;
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/security/fix`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ fix }) });
        if (!res.ok) { if (el) el.disabled = false; return alert(await this.apiError(res)); }
        const rep = await res.json();
        if (rep.message) alert(rep.message);
        if (this.activeServer === srv) document.getElementById('overview-security').innerHTML = this.securityCard(rep);
    },

    async securityAccept(check, title) {
        const srv = this.activeServer;
        const note = await rpPrompt(`Accept “${title}” on ${srv.name}? It stops showing in Needs attention until the setting or who can reach the server changes.\n\nA note for other admins (optional):`, '');
        if (note === null) return;
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/security/accept`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ check, note }) });
        if (!res.ok) return alert(await this.apiError(res));
        if (this.activeServer === srv) document.getElementById('overview-security').innerHTML = this.securityCard(await res.json());
    },

    async securityUnaccept(check) {
        const srv = this.activeServer;
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/security/accept/${encodeURIComponent(check)}`, { method: 'DELETE' });
        if (!res.ok) return alert(await this.apiError(res));
        if (this.activeServer === srv) document.getElementById('overview-security').innerHTML = this.securityCard(await res.json());
    },

    // A running Phantom proxy with a problem: worth a marker in the sidebar
    hasProxyProblem(srv) {
        return (srv.proxies || []).some(p => p.active === 'active' && p.problems && p.problems.length);
    },

    // Online but players can't connect: worth a marker in the sidebar too
    hasConnectProblem(srv) {
        return srv.status === 'online' && !!(srv.transport_rejected || srv.signaling_closed);
    },

    // Overview notes: how Bedrock players can join, and Phantom proxies the panel didn't create
    serverNotes(srv) {
        const esc = t => this.escapeHtml(String(t));
        const warn = 'p-3 rounded border border-yellow-300 bg-yellow-50 text-yellow-800 text-sm';
        const info = 'p-3 rounded border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 text-gray-700 dark:text-gray-300 text-sm';
        const notes = [];
        if (srv.edition === 'Bedrock' && srv.transport_rejected) {
            notes.push(`<div class="${warn}"><b>Players can't connect:</b> at its last start this server said it doesn't support ` +
                `transport=${esc(srv.transport || '(not set)')}. This release only accepts NetherNet: set transport=nethernet in Properties and restart.</div>`);
        } else if (srv.edition === 'Bedrock' && srv.signaling_closed) {
            notes.push(`<div class="${warn}"><b>Players can't connect:</b> the server started but isn't accepting clients ` +
                `on TCP port ${esc(srv.port)} (no "Accepting clients" line in its log since the last start). Restart it; ` +
                `if a player was connecting just before, wait a minute first so the port is free again.</div>`);
        } else if (srv.edition === 'Bedrock' && srv.transport === 'nethernet') {
            const udp = srv.udp_ports
                ? `gameplay uses UDP ${esc(srv.udp_ports)}`
                : 'gameplay uses random UDP ports (set server-udp-ports to a fixed port to make forwarding possible)';
            notes.push(`<div class="${info}"><b>NetherNet:</b> players connect to TCP port ${esc(srv.port)} (signaling); ${udp}. ` +
                `For players outside your network, forward both through your router.</div>`);
        }
        (srv.proxies || []).forEach(p => {
            const running = p.active === 'active';
            const state = `${running ? 'running' : 'stopped'}, ${p.enabled === 'enabled' ? 'starts at boot' : 'doesn\'t start at boot'}`;
            const problems = (p.problems || []).map(x => `<li>${esc(x)}</li>`).join('');
            const head = `<b>Phantom proxy ${esc(p.unit)}</b> (${esc(state)}): forwards to ${esc(p.target || '?')}, listens on UDP ${esc((p.listens || []).join(', '))}.`;
            if (running && problems) {
                notes.push(`<div class="${warn}">${head}<ul class="list-disc ml-5 mt-1 space-y-1">${problems}</ul>` +
                    `<p class="mt-1">Stop it with: <span class="font-mono">sudo systemctl disable --now ${esc(p.unit)}</span></p></div>`);
            } else {
                const note = problems ? ' Not a problem while it stays stopped.' : '';
                notes.push(`<div class="${info}">${head}${note}</div>`);
            }
        });
        return notes.join('');
    },

	chatInterval: null,
	chatHistory: {}, // Object mapping server names to arrays
	chatHistoryIndex: -1,
	
    async switchTab(tabId) {
        // Safely iterate all possible tabs to prevent null errors if a tab doesn't exist
        if (this.fileEditor && this.fileEditor.dirty && tabId !== 'files'
            && !await rpConfirm('Discard your unsaved changes to ' + this.fileEditor.path + '?')) return;
        if (tabId !== 'files') this.fileEditor = null;
        ['overview', 'properties', 'maintenance', 'backups', 'chat', 'world', 'files', 'addons'].forEach(t => {
            const tab = document.getElementById(`tab-${t}`);
            const btn = document.getElementById(`tab-btn-${t}`);
            if (tab) tab.classList.add('hidden-tab');
            if (btn) btn.classList.remove('tab-active');
        });
        
        const activeTab = document.getElementById(`tab-${tabId}`);
        const activeBtn = document.getElementById(`tab-btn-${tabId}`);
        if (activeTab) activeTab.classList.remove('hidden-tab');
        if (activeBtn) activeBtn.classList.add('tab-active');
        
        if (tabId === 'overview') this.startPerfPolling(); else this.stopPerfPolling();
        // Clear chat polling if we navigate away
        if (this.chatInterval) {
            clearInterval(this.chatInterval);
            this.chatInterval = null;
        }
        
        if (tabId === 'properties') this.switchConfigSubTab(this.firstConfigSubTab());
        if (tabId === 'maintenance') { this.refreshApplyTemplates(); this.loadBoot(); this.loadSleep(); this.loadHours(); this.loadRestarts(); this.loadUpdateOptions().then(() => this.loadModpack()); this.loadAutoUpdate(); this.loadConvert(); this.loadJavaChoice(); this.loadRunAs(); this.loadResources(); }
        if (tabId === 'world') { this.loadWorldName(); this.loadMap(); this.loadWorldLibraryCard(); } else this.stopMapPolling();
        if (tabId === 'backups') this.loadBackups();
        if (tabId === 'files') this.loadFiles(this.filesServer === this.serverKey(this.activeServer) ? this.filesPath : '');
        if (tabId === 'addons') this.loadAddons();
        if (tabId === 'chat') {
            this.loadChat();
            this.lastChatKey = null;
            // every 3 seconds, but not while the tab is hidden
            this.chatInterval = setInterval(() => { if (!document.hidden) this.loadChat(); }, 3000);
            this.openChatCommands();
        }
    },

    async clearChat() {
        if (!this.activeServer) return;
        this.rconOutputs = [];
        this.chatHistoryIndex = -1;
        // Tell the backend, otherwise the next 3-second poll just repaints the old history
        await api(`/api/servers/${this.activeServer.name}/chat/clear`, { method: 'POST' });
        document.getElementById('chat-history').innerHTML = '<p data-chat-note class="text-gray-500 italic">Chat cleared...</p>';
    },

    serverKey(srv) {
        return srv ? `${srv.node || ''}/${srv.name}` : '';
    },

    escapeHtml(t) {
        return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    },

    async loadChat() {
        if (!this.activeServer) return;
        const serverName = this.activeServer.name;
        const box = document.getElementById('chat-history');
        let data;
        try {
            const res = await api(`/api/servers/${serverName}/chat`);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            data = await res.json();
        } catch (e) {
            box.innerHTML = this.loadFailed('chat history', e, 'loadChat');
            return;
        }
        // The user may have switched servers while this request was in flight
        if (!this.activeServer || this.activeServer.name !== serverName) return;
        this.renderChatPack(data.chat_pack);
        
        // Increased threshold to 50px to account for sub-pixel rendering and line-heights
        const isScrolledToBottom = box.scrollHeight - box.clientHeight <= box.scrollTop + 50;

        // Nothing new since the last poll (same messages, same command output): don't rebuild the box
        const chatKey = JSON.stringify([serverName, data.messages || [], this.rconOutputs || []]);
        if (chatKey === this.lastChatKey) return;
        this.lastChatKey = chatKey;

        if (!data.messages || data.messages.length === 0) {
            box.innerHTML = '<p data-chat-note class="text-gray-500 italic">No recent messages...</p>';
            return;
        }
        
        // Player-typed text must be escaped before it goes into innerHTML
        const esc = t => this.escapeHtml(t);
        let htmlContent = data.messages.map(m => {
            let colorClass = 'text-gray-800 dark:text-gray-300';
            if (m.startsWith('[Server]')) colorClass = 'text-theme font-bold';
            else if (m.startsWith('* ')) colorClass = 'text-gray-500 dark:text-gray-400 italic';
            return `<div translate="no" class="${colorClass}">${esc(m)}</div>`;
        }).join('');
        
        // Append RCON command outputs at the bottom of the chat box
        if (this.rconOutputs && this.rconOutputs.length > 0) {
            htmlContent += this.rconOutputs.map(out => `<div translate="no" class="text-blue-600 dark:text-blue-400 font-bold whitespace-pre-wrap mt-3 border-l-2 border-blue-500 pl-2">${esc(out)}</div>`).join('');
        }
        
        box.innerHTML = htmlContent;
        
        // Wait for the browser to paint the new DOM nodes before reading the new scrollHeight
        if (isScrolledToBottom) {
            requestAnimationFrame(() => {
                box.scrollTop = box.scrollHeight;
            });
        }
    },

    // Bedrock doesn't log player chat: the chat relay pack does it (1.33.3: it needs Beta APIs,
    // which the panel turns on during a restart from here)
    renderChatPack(state) {
        const box = document.getElementById('chat-pack');
        if (!box) return;
        const html = state === 'missing'
            ? `Bedrock doesn't show player chat to the panel by itself. <b>Set up chat</b> adds a small chat relay pack to this world and turns on its <b>Beta APIs</b> experiment (scripting only, gameplay stays the same), so chat shows here and in Discord. <button onclick="ServerApp.setupChatPack()" class="ml-1 bg-theme hover-bg-theme text-white font-bold px-3 py-1 rounded">Set up chat</button>`
            : state === 'restart'
            ? `The chat relay pack is ready. Restart the server from here to turn it on. <button onclick="ServerApp.sendPower('restart')" class="ml-1 bg-theme hover-bg-theme text-white font-bold px-3 py-1 rounded">Restart now</button>`
            : '';
        if (box.dataset.state === (state || '')) return;
        box.dataset.state = state || '';
        box.innerHTML = html;
        box.classList.toggle('hidden', !html);
    },

    async setupChatPack() {
        if (!this.activeServer) return;
        const res = await api(`/api/servers/${this.activeServer.name}/chat/setup`, { method: 'POST' });
        if (!res.ok) {
            let msg = `HTTP ${res.status}`;
            try { msg = (await res.json()).detail || msg; } catch (e) { /* keep the status */ }
            const box = document.getElementById('chat-pack');
            if (box) { box.dataset.state = 'error'; box.textContent = `Setting up chat failed: ${msg}`; }
            return;
        }
        this.loadChat();
    },

    handleChatKey(event) {
		const input = document.getElementById('chat-input');
		if (!this.activeServer) return;
		
		const serverName = this.activeServer.name;
		// Initialize the array for this server if it doesn't exist yet
		if (!this.chatHistory[serverName]) this.chatHistory[serverName] = [];
		
		// Suggestions open: arrows move through them, Tab fills one in, Esc closes them.
		// Enter still sends, unless a suggestion was picked with the arrows first.
		const sug = this.chatSuggestion;
		if (sug && sug.items.length) {
			if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
				event.preventDefault();
				const n = sug.items.length, step = event.key === 'ArrowDown' ? 1 : -1;
				this.chatSuggestIndex = this.chatSuggestIndex < 0 ? (step > 0 ? 0 : n - 1) : (this.chatSuggestIndex + step + n) % n;
				this.renderChatSuggest();
				return;
			}
			if (event.key === 'Tab' || (event.key === 'Enter' && this.chatSuggestIndex >= 0)) {
				event.preventDefault();
				this.pickChatSuggestion(Math.max(this.chatSuggestIndex, 0));
				return;
			}
		}
		if (event.key === 'Escape' && sug) {
			this.chatSuggestDismissed = input.value;
			this.hideChatSuggest(true);
			return;
		}

		if (event.key === 'Enter') {
			this.sendChat();
		} else if (event.key === 'ArrowUp') {
			event.preventDefault(); 
			if (this.chatHistory[serverName].length > 0) {
				this.chatHistoryIndex = Math.min(this.chatHistoryIndex + 1, this.chatHistory[serverName].length - 1);
				input.value = this.chatHistory[serverName][this.chatHistoryIndex];
				this.hideChatSuggest(true);
			}
		} else if (event.key === 'ArrowDown') {
			event.preventDefault();
			if (this.chatHistoryIndex > 0) {
				this.chatHistoryIndex -= 1;
				input.value = this.chatHistory[serverName][this.chatHistoryIndex];
			} else if (this.chatHistoryIndex === 0) {
				this.chatHistoryIndex = -1;
				input.value = '';
			}
			this.hideChatSuggest(true);
		}
	},

    // Sends what is in the box, or `text` (a quick command or one built in the Commands form)
    async sendChat(text) {
		const input = document.getElementById('chat-input');
		const typed = typeof text !== 'string';
		const msg = (typed ? input.value : text).trim();
		if (!msg || !this.activeServer) return;
		this.hideChatSuggest(true);
		
		const serverName = this.activeServer.name;
		if (!this.chatHistory[serverName]) this.chatHistory[serverName] = [];

		// Save to history and reset index
		if (this.chatHistory[serverName][0] !== msg) {
			this.chatHistory[serverName].unshift(msg);
			if (this.chatHistory[serverName].length > 50) this.chatHistory[serverName].pop();
		}
		this.chatHistoryIndex = -1;

        // 1. Optimistic UI Update: Display the message instantly
        const box = document.getElementById('chat-history');
        if (box.querySelector('[data-chat-note]')) {
            box.innerHTML = '';
        }

        // Update this line inside sendChat()
		// Match the format the history endpoint returns, so the line doesn't change on the next poll
		const displayMsg = msg.startsWith('/') ? `<span class="text-blue-400">[Console]</span> ${this.escapeHtml(msg)}` : `[Server] ${this.escapeHtml(msg)}`;
		box.innerHTML += `<div translate="no" class="text-theme font-bold">${displayMsg}</div>`;
        box.scrollTop = box.scrollHeight;
        if (typed) input.value = '';

        // 2. Send the payload to the backend API
        const res = await api(`/api/servers/${this.activeServer.name}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: msg })
        });

        let data;
        try {
            data = await res.json();
        } catch (e) {
            data = { status: 'error', message: `Send failed (HTTP ${res.status}).` };
        }
    
		if (data.status === 'success' && data.response) {
			// Use .includes() to catch the command even if a pfid is prepended
			if (!data.response.includes('tellraw')) {
				this.rconOutputs.push(`[Console Output]\n${data.response}`);
				if (this.rconOutputs.length > 5) this.rconOutputs.shift();
			}
		} else if (data.status === 'info' || data.status === 'error') {
			alert(data.message);
		}

		this.loadChat(); // Refresh instantly to paint the output to the screen
    },

    // --- Live Chat: suggestions, the Commands form and quick commands (1.21.4) ---
    // The logic is in chat-commands.js (ChatCommands); the command list is static/commands.json.
    chatCatalog: null,
    chatAssist: {},            // server key -> { at, data } from GET .../chat/assist
    chatSuggestion: null,
    chatSuggestIndex: -1,
    chatSuggestDismissed: null,
    chatBuilderCmd: null,

    // What ChatCommands needs to know about the open server
    chatEnv() {
        const srv = this.activeServer || {};
        const assist = (this.chatAssist[this.serverKey(srv)] || {}).data || {};
        return { catalog: this.chatCatalog || { commands: [], lists: {}, quick: [], groups: [] },
                 edition: srv.edition === 'Bedrock' ? 'bedrock' : 'java', minecraft: srv.minecraft || null,
                 online: assist.online || [], known: assist.known || [],
                 commands: assist.commands || [], gamerules: assist.gamerules || [] };
    },

    async openChatCommands() {
        this.closeChatBuilder();
        this.hideChatSuggest(true);
        if (!this.chatCatalog) {
            try {
                const res = await fetch('/static/commands.json');
                if (res.ok) this.chatCatalog = await res.json();
            } catch (e) { /* typing commands by hand still works */ }
        }
        this.renderChatQuick();
        this.loadChatAssist();
    },

    // Who is online and what this server's own commands are. Asked again after 20 seconds,
    // when the box is used, so a player who just joined shows up.
    async loadChatAssist(force) {
        const srv = this.activeServer;
        if (!srv) return;
        const key = this.serverKey(srv);
        const hit = this.chatAssist[key];
        if (!force && hit && Date.now() - hit.at < 20000) return;
        this.chatAssist[key] = { at: Date.now(), data: hit ? hit.data : null };
        try {
            const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/chat/assist`);
            if (!res.ok) return;      // a node on an older version: no player names, the rest works
            this.chatAssist[key] = { at: Date.now(), data: await res.json() };
            if (this.activeServer && this.serverKey(this.activeServer) === key && document.activeElement === document.getElementById('chat-input')) this.updateChatSuggest();
        } catch (e) { /* suggestions without player names */ }
    },

    renderChatQuick() {
        const row = document.getElementById('chat-quick');
        if (!row) return;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const env = this.chatEnv();
        const cmds = ChatCommands.forEdition(env);
        if (!cmds.length) { row.innerHTML = ''; return; }
        const groups = env.catalog.groups.map(g => {
            const opts = cmds.map((c, i) => c.group === g ? `<option value="${i}">${esc(c.label)} (/${esc(c.name)})</option>` : '').join('');
            return opts ? `<optgroup label="${esc(g)}">${opts}</optgroup>` : '';
        }).join('');
        const chip = 'shrink-0 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200 border border-gray-300 dark:border-gray-600 px-3 py-2 rounded text-sm font-medium transition';
        const quick = (env.catalog.quick || []).filter(q => q.editions.includes(env.edition))
            .map(q => `<button type="button" title="/${esc(q.command)}" data-command="${esc(q.command)}" onclick="ServerApp.sendChat('/' + this.dataset.command)" class="${chip}">${esc(q.label)}</button>`).join('');
        row.innerHTML = `<select id="chat-cmd-select" aria-label="Commands" onchange="ServerApp.openChatBuilder(this.value)" class="shrink-0 max-w-[60%] md:max-w-xs bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 rounded px-2 py-2 text-sm font-bold text-gray-900 dark:text-white shadow-sm">
                <option value="">Commands…</option>${groups}</select>${quick}`;
    },

    updateChatSuggest() {
        const input = document.getElementById('chat-input');
        if (!input || !this.activeServer || document.activeElement !== input) return;
        if (this.chatSuggestDismissed !== null && this.chatSuggestDismissed === input.value) return;
        this.chatSuggestDismissed = null;
        this.loadChatAssist();
        const sug = ChatCommands.suggest(input.value, input.selectionStart, this.chatEnv());
        this.chatSuggestion = (sug.items.length || sug.hint) ? sug : null;
        this.chatSuggestIndex = -1;
        this.renderChatSuggest();
    },

    renderChatSuggest() {
        const box = document.getElementById('chat-suggest');
        const sug = this.chatSuggestion;
        if (!box) return;
        if (!sug) { box.classList.add('hidden'); box.innerHTML = ''; return; }
        const esc = t => this.escapeHtml(String(t ?? ''));
        const hint = sug.hint ? `<div class="px-3 py-2 font-mono text-xs border-b border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-500 dark:text-gray-400 sticky top-0 whitespace-normal break-words">
                ${sug.hint.parts.map(p => p.active ? `<span class="text-theme font-bold">${esc(p.text)}</span>` : esc(p.text)).join(' ')}
                ${sug.hint.about ? `<span class="font-sans ml-2">${esc(sug.hint.about)}${sug.hint.done ? '. Press Enter to run.' : ''}</span>` : ''}</div>` : '';
        const items = sug.items.map((it, i) => {
            const on = i === this.chatSuggestIndex;
            return `<div role="option" id="chat-sug-${i}" aria-selected="${on}" onpointerdown="event.preventDefault()" onclick="ServerApp.pickChatSuggestion(${i})"
                class="flex items-baseline gap-3 px-3 py-2 max-md:py-3 cursor-pointer ${on ? 'bg-gray-200 dark:bg-gray-700' : 'hover:bg-gray-100 dark:hover:bg-gray-700/60'}">
                <span class="font-mono font-bold shrink-0 ${it.kind === 'player' ? 'text-theme' : 'text-gray-900 dark:text-white'}">${it.kind === 'player' && it.detail === 'online' ? '🟢 ' : ''}${esc(it.label)}</span>
                <span class="text-xs text-gray-500 dark:text-gray-400 truncate">${esc(it.detail)}</span></div>`;
        }).join('');
        box.innerHTML = hint + items;
        box.classList.remove('hidden');
        const sel = document.getElementById(`chat-sug-${this.chatSuggestIndex}`);
        if (sel) sel.scrollIntoView({ block: 'nearest' });
    },

    // now: close at once. Otherwise wait a moment, so a tap on a suggestion still lands.
    hideChatSuggest(now) {
        const close = () => {
            if (!now && document.activeElement === document.getElementById('chat-input')) return;
            this.chatSuggestion = null;
            this.chatSuggestIndex = -1;
            this.renderChatSuggest();
        };
        if (now) close(); else setTimeout(close, 200);
    },

    pickChatSuggestion(i) {
        const input = document.getElementById('chat-input');
        const sug = this.chatSuggestion;
        if (!sug || !sug.items[i]) return;
        const done = ChatCommands.apply(input.value, sug, sug.items[i]);
        input.value = done.text;
        input.focus();
        input.setSelectionRange(done.caret, done.caret);
        this.updateChatSuggest();     // straight on to what the command wants next
    },

    // The Commands list: a form that asks only for what the picked command needs
    openChatBuilder(index) {
        const env = this.chatEnv();
        const cmd = ChatCommands.forEdition(env)[Number(index)];
        if (index === '' || !cmd) { this.closeChatBuilder(); return; }
        this.chatBuilderCmd = cmd;
        this.loadChatAssist();
        const esc = t => this.escapeHtml(String(t ?? ''));
        const field = 'w-full bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white';
        const change = 'oninput="ServerApp.chatBuilderChanged()" onchange="ServerApp.chatBuilderChanged()"';
        const playerSelect = (id, arg, selectors) => {
            const opt = n => `<option value="${esc(n)}">${esc(n)}</option>`;
            const online = env.online.map(opt).join('');
            const known = arg.online ? '' : env.known.map(opt).join('');
            return `<select id="${id}" ${change} class="${field}">
                    <option value="">Choose a player…</option>
                    ${selectors ? ChatCommands.SELECTORS.map(([s, what]) => `<option value="${s}">${esc(what[0].toUpperCase() + what.slice(1))} (${s})</option>`).join('') : ''}
                    ${online ? `<optgroup label="Online now">${online}</optgroup>` : ''}
                    ${known ? `<optgroup label="Seen before">${known}</optgroup>` : ''}
                    <option value="__other">Another name…</option></select>
                <input type="text" id="${id}-other" placeholder="Player name" autocomplete="off" autocapitalize="off" spellcheck="false" ${change} class="${field} mt-2 hidden">`;
        };
        const xyz = id => `<div id="${id}-xyz" class="flex gap-2">${['x', 'y', 'z'].map(p =>
            `<input type="text" id="${id}-${p}" placeholder="${p}" aria-label="${p}" inputmode="text" autocomplete="off" ${change} class="${field} min-w-0">`).join('')}</div>`;
        const fields = cmd.args.map((arg, i) => {
            const id = `cb-arg-${i}`;
            let html;
            if (arg.type === 'player') html = playerSelect(id, arg, false);
            else if (arg.type === 'target') html = playerSelect(id, arg, true);
            else if (arg.type === 'position') html = xyz(id);
            else if (arg.type === 'destination') {
                html = `<select id="${id}-mode" ${change} class="${field} mb-2"><option value="player">To a player</option><option value="xyz">To a place (x y z)</option></select>
                    <div id="${id}-player">${playerSelect(id, arg, false)}</div><div class="hidden" id="${id}-place">${xyz(id)}</div>`;
            } else if (arg.type === 'choice') {
                html = `<select id="${id}" ${change} class="${field}">${arg.optional ? '<option value="">(leave out)</option>' : ''}
                    ${ChatCommands.listFor(arg, env).map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('')}</select>`;
            } else if (arg.type === 'suggest') {
                html = `<input type="text" id="${id}" list="${id}-list" autocomplete="off" autocapitalize="off" spellcheck="false" ${change} class="${field}">
                    <datalist id="${id}-list">${ChatCommands.listFor(arg, env).map(c => `<option value="${esc(c)}"></option>`).join('')}</datalist>`;
            } else if (arg.type === 'number') {
                html = `<input type="number" id="${id}" ${arg.min !== undefined ? `min="${Number(arg.min)}"` : ''} step="1" inputmode="numeric" ${change} class="${field}">`;
            } else {
                html = `<input type="text" id="${id}" autocomplete="off" ${change} class="${field}">`;
            }
            return `<label class="block min-w-0"><span class="block text-xs font-bold text-gray-600 dark:text-gray-400 mb-1 capitalize">${esc(arg.name)}${arg.optional ? ' <span class="font-normal normal-case">(optional)</span>' : ''}</span>${html}</label>`;
        }).join('');
        const box = document.getElementById('chat-builder');
        box.innerHTML = `<div class="flex justify-between items-start gap-3 mb-3">
                <div class="min-w-0"><p class="font-bold text-gray-900 dark:text-white">${esc(cmd.label)}</p>
                <p class="text-xs text-gray-500 dark:text-gray-400">${esc(cmd.about)}.</p></div>
                <button type="button" onclick="ServerApp.closeChatBuilder()" aria-label="Close" class="shrink-0 text-xl leading-none px-2 text-gray-500 hover:text-gray-900 dark:hover:text-white">✕</button></div>
            ${fields ? `<div class="grid grid-cols-1 md:grid-cols-2 gap-3 mb-3">${fields}</div>` : ''}
            <p id="cb-error" class="hidden text-xs text-yellow-600 dark:text-yellow-500 mb-2"></p>
            <div class="flex flex-wrap items-center gap-2">
                <code id="cb-preview" class="flex-1 min-w-0 basis-full md:basis-0 font-mono text-sm bg-gray-100 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded px-3 py-2 text-gray-900 dark:text-white break-words"></code>
                <button type="button" id="cb-run" onclick="ServerApp.runChatBuilder()" class="bg-theme hover-bg-theme text-white px-5 py-2 rounded font-bold transition shadow-sm disabled:opacity-50">Run</button>
                <button type="button" id="cb-edit" onclick="ServerApp.editChatBuilder()" title="Put the command in the message box to change it" class="bg-gray-500 hover:bg-gray-600 text-white px-4 py-2 rounded font-bold transition shadow-sm">Edit</button>
            </div>`;
        box.classList.remove('hidden');
        this.chatBuilderChanged();
        const first = box.querySelector('select, input');
        if (first && window.matchMedia('(min-width: 768px)').matches) first.focus();
    },

    // What the form holds now: { argName: text }
    chatBuilderValues() {
        const val = id => { const el = document.getElementById(id); return el ? el.value.trim() : ''; };
        const show = (id, on) => { const el = document.getElementById(id); if (el) el.classList.toggle('hidden', !on); };
        const player = id => {
            const other = val(id) === '__other';
            show(`${id}-other`, other);
            return other ? val(`${id}-other`) : val(id);
        };
        const xyz = id => ['x', 'y', 'z'].map(p => val(`${id}-${p}`)).filter(Boolean).join(' ');
        const values = {};
        (this.chatBuilderCmd ? this.chatBuilderCmd.args : []).forEach((arg, i) => {
            const id = `cb-arg-${i}`;
            if (arg.type === 'player' || arg.type === 'target') values[arg.name] = player(id);
            else if (arg.type === 'position') values[arg.name] = xyz(id);
            else if (arg.type === 'destination') {
                const place = val(`${id}-mode`) === 'xyz';
                show(`${id}-player`, !place);
                show(`${id}-place`, place);
                values[arg.name] = place ? xyz(id) : player(id);
            } else values[arg.name] = val(id);
        });
        return values;
    },

    chatBuilderChanged() {
        if (!this.chatBuilderCmd) return null;
        const built = ChatCommands.build(this.chatBuilderCmd, this.chatBuilderValues());
        const ready = !built.missing.length && !built.error;
        document.getElementById('cb-preview').innerText = built.command + built.missing.map(m => ` <${m}>`).join('');
        document.getElementById('cb-run').disabled = !ready;
        const err = document.getElementById('cb-error');
        err.innerText = built.error || '';
        err.classList.toggle('hidden', !built.error);
        return ready ? built.command : null;
    },

    async runChatBuilder() {
        const command = this.chatBuilderChanged();
        const cmd = this.chatBuilderCmd;
        if (!command || !cmd) return;
        if (cmd.confirm && !await rpConfirm(`Run ${command} on ${this.activeServer.name}?\n\n${cmd.about}.`)) return;
        this.closeChatBuilder();
        this.sendChat(command);
    },

    // Puts the command, as far as it is filled in, into the message box to finish by hand
    editChatBuilder() {
        if (!this.chatBuilderCmd) return;
        const cmd = this.chatBuilderCmd;
        const built = ChatCommands.build(cmd, this.chatBuilderValues());
        this.closeChatBuilder();
        const input = document.getElementById('chat-input');
        input.value = built.command + (cmd.args.length ? ' ' : '');
        input.focus();
        this.updateChatSuggest();
    },

    closeChatBuilder() {
        this.chatBuilderCmd = null;
        const box = document.getElementById('chat-builder');
        if (box) { box.classList.add('hidden'); box.innerHTML = ''; }
        const sel = document.getElementById('chat-cmd-select');
        if (sel) sel.value = '';
    },

    switchConfigSubTab(subId) {
		['visual', 'raw', 'players', 'access', 'permissions'].forEach(t => {
			document.getElementById(`config-${t}`).classList.add('hidden-tab');
			document.getElementById(`subtab-${t}`).classList.remove('subtab-active');
			document.getElementById(`subtab-${t}`).classList.add('text-gray-600', 'dark:text-gray-400');
		});
		document.getElementById(`config-${subId}`).classList.remove('hidden-tab');
		document.getElementById(`subtab-${subId}`).classList.add('subtab-active');
		document.getElementById(`subtab-${subId}`).classList.remove('text-gray-600', 'dark:text-gray-400');
		
		if (subId === 'visual') this.loadProperties(this.activeServer.name);
		if (subId === 'raw') this.loadRawProperties();
		if (subId === 'players') this.loadPlayers();
		if (subId === 'access') this.loadAccess();
		if (subId === 'permissions') {
			// Dynamically change the editor title based on edition
			const titleEl = document.getElementById('permissions-editor-title');
			if (titleEl) {
				titleEl.innerText = this.activeServer.edition === 'Java' ? 'ops.json Editor' : 'permissions.json Editor';
			}
			this.loadRawPermissions();
		}
	},

    async loadRawPermissions() {
        const res = await api(`/api/servers/${this.activeServer.name}/permissions/raw`);
        const data = await res.json();
        document.getElementById('permissions-editor').value = data.content;
    },

    async saveRawPermissions() {
        const content = document.getElementById('permissions-editor').value;
        await api(`/api/servers/${this.activeServer.name}/permissions/raw`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content })
        });
        alert("Permissions file saved. Restart server to apply.");
    },

    // One card of a visual properties editor: the name on the left and, on the right, a True/False
    // list, a list of the known choices, a number box or a text box, picked from the value.
    // Shared by Configuration's Visual Editor and the Files tab's (PropFile.widget decides).
    propRowHtml(key, value, inputClass, attrs) {
        const esc = t => this.escapeHtml(String(t ?? ''));   // values go into HTML attributes (a motd may contain ")
        const cls = `${inputClass} w-full bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-gray-900 dark:text-white`;
        const w = PropFile.widget(key, value);
        let input;
        if (w.type === 'bool') {
            input = `<select ${attrs} class="${cls}">${w.options.map((o, i) =>
                `<option value="${esc(o)}" ${value === o ? 'selected' : ''}>${i ? 'False' : 'True'}</option>`).join('')}</select>`;
        } else if (w.type === 'enum') {
            input = `<select ${attrs} class="${cls}">${w.options.map(o =>
                `<option value="${esc(o)}" ${value === o ? 'selected' : ''}>${esc(o)}</option>`).join('')}</select>`;
        } else {
            input = `<input type="${w.type === 'number' ? 'number' : 'text'}" ${w.type === 'number' ? 'step="any"' : ''} ${attrs} value="${esc(value)}" class="${cls}">`;
        }
        // 1.33.4: Open on router keeps this one's address part current
        const routerNote = key === 'server-udp-ports' && this.activeServer && this.activeServer.udp_ports_router
            ? `<p class="text-xs font-normal mt-1 text-gray-500 dark:text-gray-400">Open on router keeps the address current. Ports you type here are kept.</p>` : '';
        return `
                <div class="prop-row bg-white dark:bg-gray-800 p-4 rounded border border-gray-200 dark:border-gray-700 flex justify-between items-center gap-4 shadow-sm" data-key="${esc(key)}">
                    <div class="flex-1 min-w-0"><label class="text-sm font-bold text-gray-700 dark:text-gray-300 break-words">${esc(key)}</label>${routerNote}</div>
                    <div class="w-1/2">${input}</div>
                </div>`;
    },

    async loadProperties(serverName) {
        const res = await api(`/api/servers/${serverName}/properties`);
        const props = await res.json();
        const editor = document.getElementById('properties-editor');
        editor.innerHTML = '';

        let html = '';
        for (const [key, value] of Object.entries(props)) html += this.propRowHtml(key, value, 'prop-input', `data-key="${this.escapeHtml(key)}"`);
        editor.innerHTML = html;
        await this.markLockedProperties(serverName, editor);
        this.filterProperties();   // keep the current search applied after a reload or save
    },

    // 1.43: a container managed in place whose environment writes some properties at every start:
    // those rows can't be changed here (the change would be lost); they say which variable sets them
    async markLockedProperties(serverName, editor) {
        let locked = {};
        try {
            const res = await api(`/api/servers/${encodeURIComponent(serverName)}/properties/locked`);
            if (res.ok) locked = (await res.json()).locked || {};
        } catch (e) { return; }
        editor.querySelectorAll('.prop-row').forEach(row => {
            const v = locked[row.dataset.key];
            if (!v) return;
            row.querySelectorAll('input, select, textarea').forEach(el => { el.disabled = true; });
            const label = row.querySelector('label');
            if (label) label.insertAdjacentHTML('afterend', `<p class="text-xs font-normal mt-1 text-gray-500 dark:text-gray-400">Set by the container's ${this.escapeHtml(v)} variable at every start: change it where the container is defined.</p>`);
        });
    },

    // Live filter for the Visual Editor. Matches the property name or its current value;
    // several words must all match ("rcon port"). Hidden rows stay in the page, so Save still sends everything.
    filterProperties() {
        const search = document.getElementById('prop-search');
        const rows = document.querySelectorAll('#properties-editor .prop-row');
        const terms = (search ? search.value : '').toLowerCase().split(/\s+/).filter(Boolean);
        let shown = 0;
        rows.forEach(row => {
            const input = row.querySelector('.prop-input');
            const haystack = `${row.dataset.key} ${input ? input.value : ''}`.toLowerCase();
            const match = terms.every(t => haystack.includes(t));
            row.style.display = match ? '' : 'none';
            if (match) shown++;
        });
        const count = document.getElementById('prop-search-count');
        if (count) count.innerText = terms.length ? `${shown} of ${rows.length}` : `${rows.length} properties`;
        const empty = document.getElementById('prop-search-empty');
        if (empty) empty.classList.toggle('hidden', !(terms.length && rows.length && shown === 0));
    },
    
    async saveProperties() {
        const inputs = document.querySelectorAll('.prop-input');
        const updatedProps = {};
        inputs.forEach(input => updatedProps[input.getAttribute('data-key')] = input.value);
        const res = await api(`/api/servers/${this.activeServer.name}/properties`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ properties: updatedProps })
        });
        if (!res.ok) return alert(`Not saved: ${await this.apiError(res)}`);
        alert("Properties saved. Restart server to apply.");
        this.loadProperties(this.activeServer.name);     // shows what Open on router filled in
    },

    async loadRawProperties() {
        const res = await api(`/api/servers/${this.activeServer.name}/properties/raw`);
        const data = await res.json();
        document.getElementById('raw-editor').value = data.content;
    },

    async saveRawProperties() {
        const content = document.getElementById('raw-editor').value;
        const res = await api(`/api/servers/${this.activeServer.name}/properties/raw`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content })
        });
        if (!res.ok) return alert(`Not saved: ${await this.apiError(res)}`);
        alert("Raw file saved.");
        this.loadRawProperties();
    },

    // Consolidated list: players seen in the logs + everyone in ops.json / permissions.json
    async loadPlayers() {
		const serverName = this.activeServer.name;
		const list = document.getElementById('player-list');
		list.innerHTML = "<p class='text-gray-400'>Loading players...</p>";
		let data;
		try {
			const res = await api(`/api/servers/${serverName}/players`);
			if (!res.ok) throw new Error(`HTTP ${res.status}`);
			data = await res.json();
		} catch (e) {
			list.innerHTML = this.loadFailed('players', e, 'loadPlayers');
			return;
		}
		if (!this.activeServer || this.activeServer.name !== serverName) return;

		const esc = t => this.escapeHtml(t);
		const file = data.file || 'permissions file';
		const help = document.getElementById('player-list-help');
		if (help) help.innerText = `Players seen in the server logs, plus everyone with a role in ${file}.`;

		if (!data.players || data.players.length === 0) {
			list.innerHTML = `<p class='text-gray-400'>No players found in the logs or in ${esc(file)}.</p>`;
			return;
		}

		const roles = data.roles || ['operator', 'member'];
		const label = r => r.charAt(0).toUpperCase() + r.slice(1);
		const badge = (text, cls, title) => `<span title="${esc(title)}" class="text-xs px-2 py-0.5 rounded border ${cls}">${esc(text)}</span>`;

		list.innerHTML = data.players.map(p => {
			const badges = [
				p.in_log ? badge('seen in logs', 'border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400', 'This player appears in the server logs') : '',
				p.in_file ? badge(`in ${file}`, 'border-blue-300 dark:border-blue-700 text-blue-700 dark:text-blue-300', `This player has an entry in ${file}`) : '',
			].join(' ');
			const options = roles.map(r => `<option value="${esc(r)}" ${p.role === r ? 'selected' : ''}>${esc(label(r))}</option>`).join('');
			const idLine = p.id ? `<div class="text-xs text-gray-500 dark:text-gray-400 font-mono truncate">${esc(p.id)}</div>` : '';
			// Without a name we can't write a proper entry, so the role can only be changed in the raw editor
			const disabled = p.name_known ? '' : 'disabled title="Name unknown: edit this entry in Permissions (Raw)"';
			return `
			<div class="flex flex-wrap justify-between items-center gap-x-4 gap-y-2 p-3 bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded shadow-sm">
				<div class="min-w-0">
					<div class="flex items-center gap-2 flex-wrap"><span class="font-bold text-gray-900 dark:text-white">${esc(p.name)}</span>${badges}</div>
					${idLine}
				</div>
				<select aria-label="Role for ${esc(p.name)}" data-player="${esc(p.name)}" data-player-id="${esc(p.id || '')}" data-prev="${esc(p.role)}" ${disabled}
					onchange="ServerApp.setPlayerRole(this)" class="bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-600 p-1 rounded text-sm text-gray-800 dark:text-gray-300">
					${options}
				</select>
			</div>`;
		}).join('');
	},

    // Whitelist & Access: the whitelist/allowlist, players turned away, and the access log
    fmtAgo(ts) {
		if (!ts) return 'never seen';
		const s = Math.max(0, Date.now() / 1000 - ts);
		if (s < 3600) return `${Math.max(1, Math.round(s / 60))} min ago`;
		if (s < 86400) return `${Math.round(s / 3600)} h ago`;
		const d = Math.round(s / 86400);
		return `${d} day${d === 1 ? '' : 's'} ago`;
	},

    async loadAccess() {
		const server = this.activeServer.name, esc = t => this.escapeHtml(t === null || t === undefined ? '' : t);
		const list = document.getElementById('wl-list');
		list.innerHTML = `<p class="p-3 text-gray-400">Loading...</p>`;
		let d;
		try {
			const res = await api(`/api/servers/${encodeURIComponent(server)}/whitelist`);
			if (!res.ok) throw new Error(`HTTP ${res.status}`);
			d = await res.json();
		} catch (e) {
			list.innerHTML = this.loadFailed('the whitelist', e, 'loadAccess', 'p-3');
			return;
		}
		if (!this.activeServer || this.activeServer.name !== server) return;
		this.accessData = d;
		await this.loadModeration();
		const word = d.edition === 'java' ? 'whitelist' : 'allowlist';
		document.getElementById('wl-state').innerHTML = d.enabled
			? `<span class="text-green-600 dark:text-green-400 font-bold">On</span> <span class="text-gray-500 dark:text-gray-400">(${esc(d.setting)}=true)</span>`
			: `<span class="text-yellow-600 dark:text-yellow-400 font-bold">Off</span> <span class="text-gray-500 dark:text-gray-400">(anyone can join; turn on ${esc(d.setting)} in the Visual Editor)</span>`;
		document.getElementById('wl-help').innerText = `Players in ${d.file}. ` + (d.live
			? 'The server is running, so changes apply at once.'
			: d.running ? (d.edition === 'java' ? "RCON isn't set up, so changes apply when the server restarts. Open Live Chat once to set it up."
				: "Changes apply when the server restarts.")
			: 'Changes apply when the server starts.');
		list.innerHTML = d.players.length ? d.players.map(p => `
			<div class="flex items-center justify-between gap-3 p-3">
				<div class="min-w-0">
					<div class="font-bold text-gray-900 dark:text-white">${esc(p.name)}</div>
					<div class="text-xs text-gray-500 dark:text-gray-400">${p.last_join ? `last joined ${esc(this.fmtAgo(p.last_join))}` : 'no join in the log'}${p.id ? ` · <span class="font-mono">${esc(p.id)}</span>` : ''}</div>
				</div>
				<button onclick="ServerApp.accessRemove(${this.jsArg(p.name)})" class="text-sm text-red-600 dark:text-red-400 hover:underline">Remove</button>
			</div>`).join('') : `<p class="p-3 text-gray-500 dark:text-gray-400">Nobody is on the ${word}${d.enabled ? ", so nobody can join" : ''}.</p>`;
		const away = d.turned_away || [];
		document.getElementById('wl-away-section').classList.toggle('hidden', !away.length);
		const reasons = { not_whitelisted: `not on the ${word}`, banned: 'banned', wrong_version: 'wrong game version', server_full: 'server full' };
		document.getElementById('wl-away').innerHTML = away.map(a => `
			<div class="flex items-center justify-between gap-3 p-3">
				<div><span class="font-bold text-gray-900 dark:text-white">${esc(a.name)}</span>
					<span class="text-xs text-gray-500 dark:text-gray-400">${a.count}× · ${esc(reasons[a.reason] || a.reason || 'refused')}</span></div>
				${a.reason === 'not_whitelisted' ? `<button onclick="ServerApp.accessAdd(${this.jsArg(a.name)})" class="text-sm text-theme hover:underline">Allow</button>`
				  : a.reason === 'banned' && this.modBanned(a.name) ? `<button onclick="ServerApp.modUnban(${this.jsArg(a.name)})" class="text-sm text-theme hover:underline">Unban</button>` : ''}
			</div>`).join('');
		this.loadAccessLog();
	},

    async accessAdd(name) {
		name = (name || '').trim();
		if (!name) return;
		await this.accessChange('add', name);
	},

    async accessRemove(name) {
		const word = this.accessData && this.accessData.edition === 'java' ? 'whitelist' : 'allowlist';
		if (!await rpConfirm(`Remove ${name} from the ${word}?`)) return;
		await this.accessChange('remove', name);
	},

    async accessChange(action, player) {
		let msg;
		try {
			const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/whitelist/${action}`, {
				method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ player })
			});
			const j = await res.json().catch(() => ({}));
			msg = res.ok ? j.message : `Not changed: ${j.detail || `HTTP ${res.status}`}`;
		} catch (e) {
			msg = `Not changed: ${e.message}`;
		}
		if (action === 'add') document.getElementById('wl-add-name').value = '';
		this.loadAccess();
		alert(msg);
	},

    accessLogSoon() {
		clearTimeout(this._accessLogTimer);
		this._accessLogTimer = setTimeout(() => this.loadAccessLog(), 300);
	},

    async loadAccessLog() {
		const server = this.activeServer.name, esc = t => this.escapeHtml(t === null || t === undefined ? '' : t);
		const q = new URLSearchParams({
			player: document.getElementById('al-player').value.trim(),
			event: document.getElementById('al-event').value,
			days: document.getElementById('al-days').value,
		});
		const rows = document.getElementById('al-rows');
		let d;
		try {
			const res = await api(`/api/servers/${encodeURIComponent(server)}/players/log?${q}`);
			if (!res.ok) throw new Error(`HTTP ${res.status}`);
			d = await res.json();
		} catch (e) {
			rows.innerHTML = `<tr><td colspan="4">${this.loadFailed('the access log', e, 'loadAccessLog', 'p-2')}</td></tr>`;
			return;
		}
		if (!this.activeServer || this.activeServer.name !== server) return;
		const word = this.accessData && this.accessData.edition === 'bedrock' ? 'allowlist' : 'whitelist';
		const reasons = Object.assign({}, d.reasons, { not_whitelisted: `not on the ${word}` });
		const label = e => e.ev === 'join' ? '<span class="text-green-600 dark:text-green-400">Joined</span>'
			: e.ev === 'leave' ? '<span class="text-gray-500 dark:text-gray-400">Left</span>'
			: `<span class="text-red-600 dark:text-red-400">Turned away</span> <span class="text-gray-500 dark:text-gray-400">(${esc(reasons[e.reason] || e.reason || 'refused')})</span>`;
		rows.innerHTML = d.events.length ? d.events.map(e => `
			<tr class="border-t border-gray-100 dark:border-gray-700">
				<td class="p-2 whitespace-nowrap text-gray-600 dark:text-gray-300" data-label="Time">${esc(new Date(e.ts * 1000).toLocaleString())}</td>
				<td class="p-2 font-bold text-gray-900 dark:text-white" data-label="Player">${esc(e.name)}</td>
				<td class="p-2" data-label="Event">${label(e)}</td>
				<td class="rp-card-actions p-2 text-right whitespace-nowrap">${this.modActions(e.name, 'text-xs')}</td>
			</tr>`).join('') : `<tr><td colspan="4" class="p-2 text-gray-500 dark:text-gray-400">Nothing in this period.</td></tr>`;
		document.getElementById('al-count').innerText = d.events.length >= 500
			? 'Showing the newest 500; narrow the filter to see more.'
			: `${d.events.length} event${d.events.length === 1 ? '' : 's'}. Kept for ${d.retention_days} days.`;
	},

    // Kick, ban and unban (1.16.2). Bans are Java only: Bedrock has no ban list.
    async loadModeration() {
		const server = this.activeServer.name, esc = t => this.escapeHtml(t === null || t === undefined ? '' : t);
		this.modData = null;
		let m;
		try {
			const res = await api(`/api/servers/${encodeURIComponent(server)}/moderation`);
			if (!res.ok) throw new Error(`HTTP ${res.status}`);
			m = await res.json();
		} catch (e) {
			document.getElementById('mod-online').innerHTML = this.loadFailed("who's online", e, 'loadModeration', 'p-3');
			return;
		}
		if (!this.activeServer || this.activeServer.name !== server) return;
		this.modData = m;
		document.getElementById('mod-online-note').innerText = !m.running ? 'The server is stopped.'
			: m.online_source === 'rcon' ? 'Live, from the server.'
			: 'From the server log; it can be up to 30 seconds behind.';
		document.getElementById('mod-online').innerHTML = m.online.length ? m.online.map(n => `
			<div class="flex items-center justify-between gap-3 p-3">
				<span class="font-bold text-gray-900 dark:text-white min-w-0 truncate"><span class="text-green-500">●</span> ${esc(n)}</span>
				<span class="flex gap-3 whitespace-nowrap">${this.modActions(n, 'text-sm')}</span>
			</div>`).join('') : `<p class="p-3 text-gray-500 dark:text-gray-400">${m.running ? 'Nobody is online.' : 'Nobody is online while the server is stopped.'}</p>`;

		document.getElementById('mod-ban-form').classList.toggle('hidden', !m.bans);
		document.getElementById('mod-banned').classList.toggle('hidden', !m.bans);
		document.getElementById('mod-ban-help').innerText = !m.bans
			? "Bedrock servers have no ban list. To keep someone out, turn on the allowlist and leave them off it; to remove someone now, use Kick."
			: `Players in banned-players.json can't join. ` + (m.live ? 'The server is running, so changes apply at once.'
				: m.running ? "RCON isn't set up, so bans can't change while the server runs. Open Live Chat once to set it up."
				: 'Changes apply when the server starts.');
		document.getElementById('mod-banned').innerHTML = m.banned.length ? m.banned.map(b => `
			<div class="flex items-center justify-between gap-3 p-3">
				<div class="min-w-0">
					<div class="font-bold text-gray-900 dark:text-white">${esc(b.name)}</div>
					<div class="text-xs text-gray-500 dark:text-gray-400">${esc(b.reason || 'No reason given')}${b.created ? ` · ${esc(b.created)}` : ''}${b.source ? ` · ${b.source === 'Rcon' ? 'from the panel or another RCON tool' : b.source === 'Server' ? 'from the server console' : `by ${esc(b.source)}`}` : ''}${b.expires && b.expires !== 'forever' ? ` · until ${esc(b.expires)}` : ''}</div>
				</div>
				<button onclick="ServerApp.modUnban(${this.jsArg(b.name)})" class="text-sm text-theme hover:underline">Unban</button>
			</div>`).join('') : `<p class="p-3 text-gray-500 dark:text-gray-400">Nobody is banned.</p>`;
	},

    modBanned(name) {
		const m = this.modData;
		return !!(m && m.banned.some(b => b.name.toLowerCase() === String(name).toLowerCase()));
	},

    // Kick (if online) and Ban (Java, if not banned) buttons for one player
    modActions(name, size) {
		const m = this.modData;
		if (!m) return '';
		const online = m.online.some(n => n.toLowerCase() === String(name).toLowerCase());
		const out = [];
		if (online) out.push(`<button onclick="ServerApp.modKick(${this.jsArg(name)})" class="${size} text-yellow-700 dark:text-yellow-400 hover:underline">Kick</button>`);
		if (m.bans && !this.modBanned(name)) out.push(`<button onclick="ServerApp.modBan(${this.jsArg(name)})" class="${size} text-red-600 dark:text-red-400 hover:underline">Ban</button>`);
		return out.join(' ');
	},

    async modKick(name) {
		const reason = await rpPrompt(`Kick ${name}? They can join again straight away.\n\nReason shown to them (optional):`, '');
		if (reason === null) return;
		await this.modAction('kick', name, reason);
	},

    async modBan(name) {
		const reason = await rpPrompt(`Ban ${name}? They're removed if online and can't join until you unban them.\n\nReason (optional):`, '');
		if (reason === null) return;
		await this.modAction('ban', name, reason);
	},

    async modBanFromForm() {
		const name = document.getElementById('mod-ban-name').value.trim();
		if (!name) return;
		if (!await rpConfirm(`Ban ${name}?`)) return;
		const ok = await this.modAction('ban', name, document.getElementById('mod-ban-reason').value);
		if (ok) {
			document.getElementById('mod-ban-name').value = '';
			document.getElementById('mod-ban-reason').value = '';
		}
	},

    async modUnban(name) {
		if (!await rpConfirm(`Unban ${name}? They'll be able to join again.`)) return;
		await this.modAction('unban', name, '');
	},

    async modAction(action, player, reason) {
		let msg, ok = false;
		try {
			const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/players/${action}`, {
				method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ player, reason: reason || '' })
			});
			const j = await res.json().catch(() => ({}));
			ok = res.ok;
			msg = res.ok ? j.message : `Not done: ${j.detail || `HTTP ${res.status}`}`;
		} catch (e) {
			msg = `Not done: ${e.message}`;
		}
		await this.loadAccess();
		alert(msg);
		return ok;
	},

    async setPlayerRole(select) {
        const player = select.dataset.player;
        const role = select.value;
        select.disabled = true;
        let ok = false, detail = '';
        try {
            const res = await api(`/api/servers/${this.activeServer.name}/players/role`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ player, role, player_id: select.dataset.playerId || null })
            });
            ok = res.ok;
            if (!ok) {
                detail = `HTTP ${res.status}`;
                try { detail = (await res.json()).detail || detail; } catch (e) {}
            }
        } catch (e) {
            detail = e.message;
        }
        if (!ok) {
            select.value = select.dataset.prev;   // put the dropdown back to what is really in the file
            select.disabled = false;
            return alert(`Role not changed: ${detail}`);
        }
        alert(`${player} is now ${role}. Restart the server if required.`);
        this.loadPlayers();   // refresh badges/IDs from the file
    },

    templates: [],
    editingTemplateId: null,

    async fetchTemplates() {
        const res = await fetch('/api/templates');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        this.templates = await res.json();
    },

    // Templates only fit servers of the same edition ("Java" / "Bedrock")
    templatesFor(edition) {
        const ed = String(edition || '').toLowerCase();
        return this.templates.filter(t => String(t.edition || '').toLowerCase() === ed);
    },

    templateOptionsHtml(edition, firstLabel) {
        const esc = t => this.escapeHtml(String(t));
        return `<option value="">${esc(firstLabel)}</option>` +
            this.templatesFor(edition).map(t => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join('');
    },

    // Fills the Maintenance tab's "Apply Template" dropdown for the open server
    async refreshApplyTemplates() {
        const select = document.getElementById('apply-temp-select');
        if (!select || !this.activeServer) return;
        const serverName = this.activeServer.name;
        select.innerHTML = '<option value="">Loading...</option>';
        try {
            await this.fetchTemplates();
        } catch (e) {
            select.innerHTML = '<option value="">Could not load templates</option>';
            return;
        }
        // The user may have switched servers while the request was in flight
        if (!this.activeServer || this.activeServer.name !== serverName) return;

        const edition = this.activeServer.edition;
        const count = this.templatesFor(edition).length;
        select.innerHTML = count
            ? this.templateOptionsHtml(edition, `Select a ${edition} template...`)
            : this.templateOptionsHtml(edition, `No ${edition} templates yet - save one first`);
    },

    async saveAsTemplate() {
        const name = document.getElementById('save-temp-name').value.trim();
        if (!name) return alert("Enter a template name.");
        // A node's server is saved as one of the master's templates, like every other template here
        const res = this.activeServer.node
            ? await fetch(`/api/cluster/nodes/${encodeURIComponent(this.activeServer.node)}/servers/${encodeURIComponent(this.activeServer.name)}/template`, {
                method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) })
            : await api(`/api/servers/${this.activeServer.name}/template/save`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name })
        });
        if (!res.ok) return alert(`Could not save template (HTTP ${res.status}).`);
        alert("Template saved!");
        document.getElementById('save-temp-name').value = '';
        await this.refreshApplyTemplates();
    },

    async applyTemplate() {
        const tempId = document.getElementById('apply-temp-select').value;
        if (!tempId) return alert("Select a template.");
        if (!await rpConfirm("This will overwrite existing properties and permissions (ports are preserved). Continue?")) return;
        if (this.activeServer.node && !await this.pushTemplate(this.activeServer.node, tempId)) return;

        const res = await api(`/api/servers/${this.activeServer.name}/template/apply`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ template_id: tempId })
        });
        if (!res.ok) {
            let detail = `HTTP ${res.status}`;
            try { detail = (await res.json()).detail || detail; } catch (e) {}
            return alert(`Template not applied: ${detail}`);
        }
        alert("Template applied. Restart the server for changes to take effect.");
        this.loadProperties(this.activeServer.name);
    },

    // The master's templates live on the master: copy one to a node before using it there
    async pushTemplate(node, templateId) {
        const res = await fetch(`/api/cluster/nodes/${encodeURIComponent(node)}/templates`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ template_id: templateId })
        });
        if (!res.ok) { alert(`The template couldn't be copied to the node: ${await this.apiError(res)}`); return false; }
        return true;
    },

    async openTemplateManager() {
        await this.fetchTemplates();
        document.getElementById('template-workspace').classList.remove('hidden');
        this.renderTemplateSidebar();
        document.getElementById('template-editor-main').classList.add('hidden');
    },

    renderTemplateSidebar() {
        const aside = document.getElementById('template-list-aside');
        aside.innerHTML = '<h3 class="font-bold text-gray-500 mb-2">Saved Templates</h3>';
        
        this.templates.forEach(t => {
            const isActive = this.editingTemplateId === t.id ? 'bg-gray-200 dark:bg-gray-800' : 'hover:bg-gray-100 dark:hover:bg-gray-800';
            aside.innerHTML += `
                <div onclick="ServerApp.openTemplateEditor('${t.id}')" class="p-3 mb-1 rounded cursor-pointer transition ${isActive}">
                    <div class="font-bold text-gray-900 dark:text-gray-200">${this.escapeHtml(t.name)}</div>
                    <div class="text-xs text-gray-500">${this.escapeHtml(t.edition)} Template</div>
                </div>
            `;
        });
        this.renderNodeTemplates(aside);
    },

    openTemplateEditor(id) {
        this.editingTemplateId = id;
        this.renderTemplateSidebar();
        
        const temp = this.templates.find(t => t.id === id);
        if (!temp) return;
        
        document.getElementById('template-editor-main').classList.remove('hidden');
        document.getElementById('editing-temp-title').innerText = `Edit Template: ${temp.name}`;
        this.renderTemplateCopy(temp);
        
        // Build properties editor
        const editor = document.getElementById('temp-properties-editor');
        editor.innerHTML = '';
        const inputClasses = 'temp-prop-input w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-gray-900 dark:text-white';
        
        for (const [key, value] of Object.entries(temp.properties)) {
            let inputHtml = `<input type="text" data-key="${key}" value="${value}" class="${inputClasses}">`;
            editor.innerHTML += `
                <div class="bg-white dark:bg-gray-800 p-3 rounded border border-gray-200 dark:border-gray-700 flex justify-between items-center gap-4 shadow-sm">
                    <div class="flex-1"><label class="text-xs font-bold text-gray-700 dark:text-gray-300">${key}</label></div>
                    <div class="w-1/2">${inputHtml}</div>
                </div>`;
        }
        
        // Build permissions editor
        document.getElementById('temp-permissions-editor').value = temp.permissions;
    },

    async saveTemplateEdits() {
        if (!this.editingTemplateId) return;
        
        const inputs = document.querySelectorAll('.temp-prop-input');
        const updatedProps = {};
        inputs.forEach(input => updatedProps[input.getAttribute('data-key')] = input.value);
        const perms = document.getElementById('temp-permissions-editor').value;
        
        await fetch(`/api/templates/${this.editingTemplateId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ properties: updatedProps, permissions: perms })
        });
        alert("Template updated globally.");
        await this.fetchTemplates();
    },

    async deleteTemplate() {
        if (!this.editingTemplateId) return;
        if (!await rpConfirm("Delete this template permanently?")) return;
        await fetch(`/api/templates/${this.editingTemplateId}`, { method: 'DELETE' });
        this.editingTemplateId = null;
        this.openTemplateManager();
    },

    async openDeployModal() {
        this.modalWide(false);
        await this.fetchTemplates(); // Ensure templates are loaded for the dropdown
        this.loadRemovedServers();   // fills the "Removed servers" section when it arrives
        const modal = document.getElementById('modal-overlay');
        
        // Only templates for the chosen edition; the list follows the edition dropdown
        const templateOptions = this.templateOptionsHtml('java', 'None (Standard Defaults)');

        // A cluster master can create the server on any node that answers (and is new enough)
        const nodes = this.isMaster() ? this.clusterNodes.filter(n => n.state === 'ok' && (n.cluster_api || 1) >= 2) : [];
        const esc = t => this.escapeHtml(String(t ?? ''));
        const where = this.activeServer && this.activeServer.node && nodes.some(n => n.id === this.activeServer.node)
            ? this.activeServer.node : '';
        this.deployNode = where || null;
        const whereHtml = nodes.length ? `
            <div class="mb-4">
                <label class="block text-sm text-gray-400 mb-1">Where</label>
                <select id="deploy-where" onchange="ServerApp.onDeployWhereChange(this.value)" class="w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white">
                    <option value="">${esc(this.panelName || 'This panel')} (this panel, the master)</option>
                    ${nodes.map(n => `<option value="${esc(n.id)}" ${n.id === where ? 'selected' : ''}>🌐 ${esc(n.name)}</option>`).join('')}
                </select>
                <p class="text-xs text-gray-500 mt-1">Ports are chosen on that server, a template is copied to it first, and a missing Java can be installed there.</p>
            </div>` : '';
        document.getElementById('modal-content').innerHTML = `
            <h3 class="text-xl font-bold mb-4">Deploy or Import Server${helpLink('deploy')}</h3>
            ${whereHtml}

            <div class="mb-4">
                <label class="block text-sm text-gray-400 mb-1">Engine Edition</label>
                <select id="deploy-edition" onchange="ServerApp.onDeployEditionChange(this.value)" class="w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white mb-2">
                    <option value="java">Java Edition (Auto-Port)</option>
                    <option value="bedrock">Bedrock Edition (Auto-Port)</option>
                </select>
                <p id="deploy-bedrock-note" class="text-xs text-gray-500 mb-2 hidden"></p>

                <div id="deploy-java-options">
                    <div class="grid grid-cols-2 gap-2">
                        <div>
                            <label class="block text-sm text-gray-400 mb-1">Server Type</label>
                            <select id="deploy-loader" onchange="ServerApp.loadDeployVersions(); ServerApp.refreshAdvanced()" class="w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white mb-2">
                                <option value="vanilla">Vanilla (Mojang)</option>
                                <optgroup label="Plugins">
                                    <option value="paper">Paper (plugins)</option>
                                    <option value="purpur" class="loader-1-20">Purpur (plugins)</option>
                                </optgroup>
                                <optgroup label="Mods">
                                    <option value="fabric">Fabric (mods)</option>
                                    <option value="quilt" class="loader-1-20">Quilt (mods)</option>
                                    <option value="neoforge" class="loader-1-20">NeoForge (mods)</option>
                                    <option value="forge" class="loader-1-20">Forge (mods)</option>
                                </optgroup>
                            </select>
                        </div>
                        <div>
                            <label class="block text-sm text-gray-400 mb-1">Minecraft Version</label>
                            <select id="deploy-version" onchange="ServerApp.showJavaRequirement(this.value || this.dataset.newest, 'deploy-java-note'); ServerApp.loadAdvancedBuilds()" class="w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white mb-2">
                                <option value="">Loading…</option>
                            </select>
                        </div>
                    </div>
                    <p id="deploy-java-note" class="text-xs text-gray-400 mb-2"></p>
                    <p id="deploy-loader-note" class="text-xs text-gray-500 mb-2 hidden"></p>
                </div>
                
                <label class="block text-sm text-gray-400 mb-1">Base Template (Optional)</label>
                <select id="deploy-template" onchange="ServerApp.advancedTemplateHints()" class="w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white mb-2">
                    ${templateOptions}
                </select>

                ${this.advancedOptionsHtml()}

                <button onclick="ServerApp.executeDeploy()" class="mt-2 w-full bg-green-600 hover:bg-green-700 py-2 rounded text-white font-bold transition">Deploy Fresh Server</button>
            </div>
            ${this.isAdmin() ? `<hr class="border-gray-200 dark:border-gray-700 my-4" />
            <div class="mb-2">
                <label class="block text-sm text-gray-400 mb-1">From a modpack</label>
                <p class="text-xs text-gray-500 mb-2">Pick a modpack from Modrinth, or upload a .mrpack or a CurseForge server pack.</p>
                <button id="deploy-modpack-btn" onclick="ServerApp.openModpackDialog()" class="w-full bg-theme hover-bg-theme py-2 rounded text-white font-bold transition">Choose a modpack…</button>
                <p id="deploy-modpack-note" class="text-xs text-gray-500 mt-1 hidden"></p>
            </div>` : ''}
            <hr class="border-gray-200 dark:border-gray-700 my-4" />
            <div class="mb-6">
                <label class="block text-sm text-gray-400 mb-1">Import Existing (.zip, .tar.gz, .tar)</label>
                <input type="file" id="import-file" accept=".zip,.tar.gz,.tgz,.tar,application/zip,application/gzip,application/x-tar" class="w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white text-sm mb-2" />
                <p class="text-xs text-gray-500 mb-2">A backup wrapped in a single folder is fine; its contents are used.</p>
                <button onclick="ServerApp.executeImport()" class="w-full bg-blue-600 hover:bg-blue-700 py-2 rounded text-white font-bold transition">Upload & Import</button>
            </div>
            ${!this.deployNode && this.currentUser && this.currentUser.role === 'admin' ? `<div class="mb-6">
                <label class="block text-sm text-gray-400 mb-1">From backup storage</label>
                <p class="text-xs text-gray-500 mb-2">Bring a server back from its off-site copies on SSH or S3 storage, for example after its machine died.</p>
                <div id="storage-import"><button onclick="ServerApp.openStorageImport()" class="w-full bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 py-2 rounded text-gray-900 dark:text-white font-bold transition">Choose a backup…</button></div>
            </div>` : ''}
            <div id="removed-servers" class="mb-6">${this.removedServersHtml()}</div>
            <div id="found-servers" class="mb-6">${this.foundServersHtml()}</div>
            <div id="found-containers" class="mb-6"></div>
            <button onclick="document.getElementById('modal-overlay').classList.add('hidden')" class="w-full px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white transition">Cancel</button>
        `;
        modal.classList.remove('hidden');
        this.showBedrockChoice();
        this.loadDeployVersions();
        this.refreshAdvanced();
        if (this.deployNode) this.loadRemovedServers();
        this.loadFoundServers();
        this.loadFoundContainers();
    },

    // --- New server's Advanced options (1.17.2): everything optional, checked again by the panel ---
    advancedOptionsHtml() {
        const input = 'w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white';
        const label = 'block text-sm text-gray-400 mb-1';
        const head = 'text-sm font-bold text-gray-700 dark:text-gray-200 mt-3 mb-1';
        const heaps = ['1G', '2G', '3G', '4G', '6G', '8G', '10G', '12G', '16G', '24G', '32G'];
        return `<details id="deploy-advanced" class="mb-2 border border-gray-200 dark:border-gray-700 rounded p-2">
            <summary class="cursor-pointer text-sm font-bold text-theme py-1">Advanced options</summary>
            <p id="adv-node-note" class="text-xs text-yellow-600 dark:text-yellow-400 mt-1 hidden"></p>
            <div id="adv-fields">
            <p class="text-xs text-gray-500 mt-1">All optional. Left empty, each one is decided as without Advanced options.</p>

            <h4 class="${head}">Server</h4>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <div><label class="${label}" for="adv-name">Name</label>
                    <div class="flex items-center gap-1"><span class="text-sm text-gray-500">minecraft-</span>
                    <input id="adv-name" type="text" maxlength="30" autocapitalize="none" spellcheck="false" placeholder="automatic" class="${input}"></div></div>
                <div><label class="${label}" for="adv-port">Game port</label>
                    <input id="adv-port" type="number" min="1024" max="65535" inputmode="numeric" placeholder="automatic" class="${input}"></div>
            </div>

            <div id="adv-run-as-wrap" class="hidden">
            <h4 class="${head}">Run as ${helpLink('run-as')}</h4>
            <select id="adv-run-as" class="${input}" aria-label="Run as" onchange="ServerApp.runAsChanged()">
                <option value="">Service (default)</option>
                <option value="docker">Docker container</option>
                <option value="podman">Podman container</option></select>
            <p id="adv-run-as-note" class="text-xs text-gray-500 mt-1"></p>
            <div id="adv-run-as-install" class="mt-1"></div>
            </div>

            <div id="adv-java-groups">
            <h4 class="${head}">Software</h4>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <div id="adv-build-wrap"><label class="${label}" for="adv-build">Build</label>
                    <select id="adv-build" class="${input}"><option value="">Latest stable</option></select></div>
                <div><label class="${label}" for="adv-java">Java</label>
                    <select id="adv-java" class="${input}"><option value="">Automatic</option></select></div>
            </div>
            <label id="adv-snapshot-wrap" class="flex items-center gap-2 text-sm mt-2"><input id="adv-snapshot" type="checkbox" onchange="ServerApp.loadDeployVersions()"> Show snapshots and pre-releases (Vanilla)</label>

            <h4 class="${head}">Memory</h4>
            <div><label class="${label}" for="adv-heap">Heap (Java's memory)</label>
                <select id="adv-heap" class="${input}"><option value="">Automatic (2 GB, or 1 GB on small machines)</option>
                ${heaps.map(h => `<option value="${h}">${h.replace('G', ' GB')}</option>`).join('')}</select>
                <p class="text-xs text-gray-500 mt-1">Refused if it leaves less than 1 GB for the system. Java also needs some memory outside the heap.</p></div>

            <h4 class="${head}">Startup flags</h4>
            <div><select id="adv-flags" class="${input}" aria-label="Startup flags preset">
                    <option value="none">None (Java's defaults)</option>
                    <option value="aikar">Aikar's flags (recommended for Paper)</option></select>
                ${this.isAdmin() ? `<label class="${label} mt-2" for="adv-flags-extra">Extra flags (admins)</label>
                <input id="adv-flags-extra" type="text" autocapitalize="none" spellcheck="false" placeholder="-XX:+UseZGC -Dfile.encoding=UTF-8" class="${input}">
                <p class="text-xs text-gray-500 mt-1">Only -XX: options, -D properties and -Xss. Set memory with Heap.</p>` : ''}</div>
            </div>

            <h4 class="${head}">Hard limits</h4>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <div><label class="${label}" for="adv-memory-limit">Hard memory limit</label>
                    <select id="adv-memory-limit" class="${input}"><option value="">Off</option>
                    <option value="auto" class="adv-java-only">Automatic (heap plus room for Java)</option>
                    ${['1G', '2G', '3G', '4G', '6G', '8G', '12G', '16G', '24G', '32G'].map(h => `<option value="${h}">${h.replace('G', ' GB')}</option>`).join('')}</select></div>
                <div><label class="${label}" for="adv-cpu">CPU limit (cores)</label>
                    <input id="adv-cpu" type="number" min="0" step="0.5" inputmode="decimal" placeholder="no limit" class="${input}"></div>
            </div>
            <p class="text-xs text-gray-500 mt-1">So one busy server can't slow the others. At the memory limit the server is stopped, so leave room above the heap.</p>

            <h4 class="${head}">World</h4>
            ${this.isAdmin() ? `<div class="mb-2"><label class="${label}" for="adv-world">Start with</label>
                <select id="adv-world" class="${input}" onchange="ServerApp.advancedWorldChanged()"><option value="">A new world</option></select>
                <p id="adv-world-note" class="text-xs text-gray-500 mt-1">A world from the 🌍 World library goes in before the first start; seed and world type then don't apply.</p></div>` : ''}
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <div><label class="${label}" for="adv-seed">Seed</label>
                    <input id="adv-seed" type="text" maxlength="64" placeholder="random" class="${input}"></div>
                <div><label class="${label}" for="adv-level-type">World type</label>
                    <select id="adv-level-type" class="${input}"></select></div>
                <div class="sm:col-span-2"><label class="${label}" for="adv-level-name">World folder name</label>
                    <input id="adv-level-name" type="text" maxlength="32" placeholder="world" class="${input}"></div>
            </div>

            <h4 class="${head}">Settings</h4>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <div class="sm:col-span-2"><label class="${label}" for="adv-motd">Server message (MOTD)</label>
                    <input id="adv-motd" type="text" maxlength="120" class="${input}"></div>
                <div><label class="${label}" for="adv-gamemode">Game mode</label>
                    <select id="adv-gamemode" class="${input}"><option value="">Default (survival)</option>
                    <option value="survival">Survival</option><option value="creative">Creative</option>
                    <option value="adventure">Adventure</option><option value="spectator" class="adv-java-only">Spectator</option></select></div>
                <div><label class="${label}" for="adv-difficulty">Difficulty</label>
                    <select id="adv-difficulty" class="${input}"><option value="">Default</option>
                    <option value="peaceful">Peaceful</option><option value="easy">Easy</option>
                    <option value="normal">Normal</option><option value="hard">Hard</option></select></div>
                <div><label class="${label}" for="adv-max-players">Max players</label>
                    <input id="adv-max-players" type="number" min="1" max="1000" inputmode="numeric" class="${input}"></div>
                <div><label class="${label}" for="adv-online">Online mode</label>
                    <select id="adv-online" class="${input}"><option value="">Default (on)</option>
                    <option value="true">On: players sign in with their account</option>
                    <option value="false">Off: anyone can use any name</option></select></div>
                <div class="sm:col-span-2"><label class="${label}" for="adv-whitelist"><span id="adv-whitelist-label">Whitelist</span>: players allowed to join</label>
                    <input id="adv-whitelist" type="text" autocapitalize="none" spellcheck="false" placeholder="Names separated by spaces; empty = anyone" class="${input}"></div>
                <div class="sm:col-span-2 adv-java-only"><label class="${label}" for="adv-ops">Operators</label>
                    <input id="adv-ops" type="text" autocapitalize="none" spellcheck="false" placeholder="Names separated by spaces" class="${input}"></div>
            </div>
            </div>
        </details>`;
    },

    // Shows what fits the chosen edition, type and machine; called whenever one of them changes
    async refreshAdvanced() {
        if (!document.getElementById('deploy-advanced')) return;
        const edition = document.getElementById('deploy-edition').value;
        const java = edition === 'java';
        const loader = java ? document.getElementById('deploy-loader').value : '';
        document.getElementById('adv-java-groups').classList.toggle('hidden', !java);
        document.querySelectorAll('#deploy-advanced .adv-java-only').forEach(e => e.classList.toggle('hidden', !java));
        document.getElementById('adv-whitelist-label').innerText = java ? 'Whitelist' : 'Allowlist';
        if (!java && document.getElementById('adv-memory-limit').value === 'auto') document.getElementById('adv-memory-limit').value = '';
        document.getElementById('adv-snapshot-wrap').classList.toggle('hidden', loader !== 'vanilla');
        if (loader !== 'vanilla') document.getElementById('adv-snapshot').checked = false;
        document.getElementById('adv-build-wrap').classList.toggle('hidden', !this.isJavaAddonKind(loader));
        this.refreshLoaderChoices();
        const types = java ? [['default', 'Default'], ['flat', 'Flat'], ['large_biomes', 'Large biomes'], ['amplified', 'Amplified']]
                           : [['default', 'Default'], ['flat', 'Flat']];
        const lt = document.getElementById('adv-level-type');
        const keep = lt.value;
        lt.innerHTML = types.map(([v, t]) => `<option value="${v}">${t}</option>`).join('');
        if (types.some(([v]) => v === keep)) lt.value = keep;
        // An older node would ignore the options it doesn't know, so they're only offered when it can use them
        const node = this.deployNode && this.clusterNodes.find(n => n.id === this.deployNode);
        const old = node && (node.cluster_api || 1) < 6;
        const note = document.getElementById('adv-node-note');
        note.classList.toggle('hidden', !old);
        note.innerText = old ? `Update RedstonePanel on ${node.name} to use Advanced options there.` : '';
        document.getElementById('adv-fields').classList.toggle('hidden', !!old);
        this.advancedTemplateHints();
        this.loadAdvancedWorlds(edition);
        if (java) { this.loadAdvancedBuilds(); this.loadAdvancedJavas(); }
        this.loadAdvancedRunAs();
    },

    // The 1.20 server types and modpacks need a node that knows them; and a line on what the
    // chosen type's installer does
    refreshLoaderChoices() {
        const select = document.getElementById('deploy-loader');
        if (!select) return;
        const node = this.deployNode && this.clusterNodes.find(n => n.id === this.deployNode);
        const old = !!(node && (node.cluster_api || 1) < 7);
        select.querySelectorAll('.loader-1-20').forEach(o => { o.disabled = old; });
        if (old && select.selectedOptions[0] && select.selectedOptions[0].disabled) { select.value = 'vanilla'; this.loadDeployVersions(); }
        const note = document.getElementById('deploy-loader-note');
        const loader = select.value;
        const text = old ? `Update RedstonePanel on ${node.name} to create Purpur, Quilt, Forge and NeoForge servers there.`
            : ['forge', 'neoforge'].includes(loader) ? `${this.loaderName(loader)}'s installer runs when the server is created, which takes a few minutes.`
            : loader === 'quilt' ? 'Quilt also loads Fabric mods. Its installer runs when the server is created.'
            : loader === 'purpur' ? 'Purpur is Paper with more settings; Paper plugins work on it.' : '';
        note.innerText = text;
        note.classList.toggle('hidden', !text || document.getElementById('deploy-edition').value !== 'java');
        const btn = document.getElementById('deploy-modpack-btn'), packNote = document.getElementById('deploy-modpack-note');
        if (btn) {
            btn.disabled = old;
            btn.classList.toggle('opacity-50', old);
            packNote.classList.toggle('hidden', !old);
            packNote.innerText = old ? `Update RedstonePanel on ${node.name} to create modpack servers there.` : '';
        }
    },

    // A template's own values show as hints, since the template is applied first and these win
    advancedTemplateHints() {
        const id = document.getElementById('deploy-template')?.value;
        const t = id && (this.templates || []).find(x => String(x.id) === String(id));
        const p = (t && t.properties) || {};
        const hint = (field, value, fallback) => {
            const el = document.getElementById(field);
            if (el) el.placeholder = value !== undefined && value !== '' ? `${value} (from the template)` : fallback;
        };
        hint('adv-seed', p['level-seed'], 'random');
        hint('adv-level-name', p['level-name'], 'world');
        hint('adv-motd', p['motd'] ?? p['server-name'], '');
        hint('adv-max-players', p['max-players'], '');
    },

    async loadAdvancedBuilds() {
        const loader = document.getElementById('deploy-loader')?.value;
        const select = document.getElementById('adv-build');
        if (!select || !this.isJavaAddonKind(loader)) return;
        const version = document.getElementById('deploy-version').value || document.getElementById('deploy-version').dataset.newest;
        const perVersion = !['fabric', 'quilt'].includes(loader);      // their loader versions fit every Minecraft version
        const key = `${loader}|${perVersion ? version : ''}`;
        if (select.dataset.key === key) return;
        select.dataset.key = key;
        select.innerHTML = `<option value="">${loader === 'forge' ? 'Recommended' : 'Latest stable'}</option>`;
        if (!version && perVersion) return;
        try {
            const res = await fetch(`/api/java/builds?loader=${encodeURIComponent(loader)}&version=${encodeURIComponent(version || '')}`);
            if (!res.ok || select.dataset.key !== key) return;
            const esc = t => this.escapeHtml(String(t));
            select.innerHTML += (await res.json()).builds.slice(0, 60)
                .map(b => `<option value="${esc(b.build)}">${esc(['fabric', 'quilt'].includes(loader) ? 'Loader ' + b.label : b.label)}</option>`).join('');
        } catch (e) { /* the latest stable build still works */ }
    },

    async loadAdvancedJavas() {
        const select = document.getElementById('adv-java');
        if (!select) return;
        const node = this.deployNode;
        const res = await api('/api/java/runtimes', { node });
        if (!res.ok || this.deployNode !== node) return;
        const keep = select.value;
        const esc = t => this.escapeHtml(String(t));
        const majors = (await res.json()).installed.map(j => j.major).sort((a, b) => a - b);
        select.innerHTML = '<option value="">Automatic (the version it needs)</option>'
            + majors.map(m => `<option value="${m}">Java ${esc(m)}</option>`).join('');
        if (majors.map(String).includes(keep)) select.value = keep;
    },

    // --- Run as (1.40): Service, Docker container or Podman container, per server (Bedrock from 1.42) ---
    // The short explanation beside each choice; the guide chapter has the long one (Help link)
    runAsHint(runtime, edition) {
        if (edition === 'bedrock' || edition === 'Bedrock') return {
            service: 'An ordinary system service, as in every release so far: the simplest setup. An add-on can read what the minecraft account can, other servers\' folders included.',
            docker: 'Runs in its own Docker container: the server sees only its own folder. Same folder, ports, console, updates and backups as a service.',
            podman: 'Runs in its own Podman container, started by the server\'s own service (no background daemon): the same isolation as Docker.',
        }[runtime || 'service'];
        return {
            service: 'An ordinary system service, as in every release so far: the simplest setup. It runs on the machine\'s Java, and a mod can read what the minecraft account can, other servers\' folders included.',
            docker: 'Runs in its own Docker container: a mod sees only this server\'s folder, and Java comes with the container image, so nothing to install. Same folder, ports, backups and mods as a service.',
            podman: 'Runs in its own Podman container, started by the server\'s own service (no background daemon): the same isolation as Docker, and Java comes with the image.',
        }[runtime || 'service'];
    },

    // 1.43: what a Docker server on a Windows panel depends on
    windowsDockerNote: 'On Windows, Docker Desktop runs only while someone is signed in, so this server starts once someone signs in to Windows (turn on "Start Docker Desktop when you sign in").',

    runAsLabel(runtime) {
        return { docker: 'Docker container', podman: 'Podman container' }[runtime] || 'Service';
    },

    // What the machine has: {supported, docker: {installed, running, usable, why}, podman: {...}}.
    // null when the panel (or node) is older than 1.40 or the call fails.
    async containerStatus(node, refresh = false) {
        try {
            const res = await api(`/api/containers${refresh ? '?refresh=1' : ''}`, { node });
            return res.ok ? await res.json() : null;
        } catch (e) { return null; }
    },

    // Install Docker / Install Podman buttons for what isn't installed (admins, Linux only)
    runAsInstallHtml(info, node, after) {
        if (!info || !info.supported || info.image_only || !this.isAdmin()) return '';
        const btn = 'border border-gray-300 dark:border-gray-600 px-2 py-1 rounded text-xs font-bold text-theme mr-2 mt-1';
        // 1.43: Windows panels use Docker Desktop, which the person installs and signs in to themselves
        if (info.windows) return info.docker && !info.docker.installed
            ? '<a class="text-theme underline text-xs" href="https://www.docker.com/products/docker-desktop/" target="_blank" rel="noopener">Get Docker Desktop</a>' : '';
        const nodeArg = node ? `'${this.escapeHtml(node)}'` : 'null';
        return ['docker', 'podman'].filter(r => info[r] && !info[r].installed && !(r === 'docker' && info[r].snap))
            .map(r => `<button class="${btn}" onclick="ServerApp.installRuntime('${r}', ${nodeArg}, '${after}')">Install ${r === 'docker' ? 'Docker' : 'Podman'}</button>`).join('');
    },

    async loadAdvancedRunAs() {
        const wrap = document.getElementById('adv-run-as-wrap');
        if (!wrap) return;
        const node = this.deployNode || null;
        const n = node && this.clusterNodes.find(x => x.id === node);
        const select = document.getElementById('adv-run-as');
        const note = document.getElementById('adv-run-as-note');
        const inst = document.getElementById('adv-run-as-install');
        const bedrock = (document.getElementById('deploy-edition') || {}).value === 'bedrock';
        if (n && (n.cluster_api || 1) < (bedrock ? 16 : 12)) {
            wrap.classList.remove('hidden');
            select.value = '';
            select.querySelectorAll('option[value="docker"], option[value="podman"]').forEach(o => { o.disabled = true; });
            note.innerText = `Update RedstonePanel on ${n.name} to run ${bedrock ? 'Bedrock servers' : 'servers'} in Docker or Podman there.`;
            inst.innerHTML = '';
            return;
        }
        // Another machine was picked under Where: don't leave the last machine's answer showing
        // while this one is asked (a node answers through the master, which can take a moment)
        const where = n ? n.name : (this.panelName || 'this panel');
        this.deployContainers = null;
        select.querySelectorAll('option[value="docker"], option[value="podman"]').forEach(o => {
            o.disabled = true;
            o.textContent = this.runAsLabel(o.value) + ' (checking…)';
        });
        if (select.selectedOptions[0] && select.selectedOptions[0].disabled) select.value = '';
        note.innerText = `Checking what ${where} has…`;
        inst.innerHTML = '';
        const info = await this.containerStatus(node);
        if ((this.deployNode || null) !== node) return;
        if (bedrock !== ((document.getElementById('deploy-edition') || {}).value === 'bedrock')) return;
        if (!info && node) {
            // The node didn't answer: say so instead of hiding the choice
            wrap.classList.remove('hidden');
            note.innerText = `Couldn't ask ${where} whether it has Docker or Podman.`;
            inst.innerHTML = '<button class="border border-gray-300 dark:border-gray-600 px-2 py-1 rounded text-xs font-bold text-theme mt-1" onclick="ServerApp.loadAdvancedRunAs()">Try again</button>';
            return;
        }
        // 32-bit ARM runs services only, the panel in Docker containers only (1.41), and a Windows
        // panel runs Java servers only in Docker Desktop (1.43): the choice isn't shown there
        const off = !info || !info.supported || !!info.image_only || (!!info.windows && bedrock);
        wrap.classList.toggle('hidden', off);
        if (off) { select.value = ''; return; }
        this.deployContainers = info;
        for (const r of ['docker', 'podman']) {
            const o = select.querySelector(`option[value="${r}"]`);
            const row = info[r] || {};
            o.hidden = !!info.windows && r === 'podman';
            o.disabled = !row.usable;
            o.textContent = this.runAsLabel(r) + (row.usable ? '' : row.installed ? ' (not running)' : ' (not installed)');
        }
        if (select.selectedOptions[0] && select.selectedOptions[0].disabled) select.value = '';
        inst.innerHTML = this.runAsInstallHtml(info, node, 'deploy');
        this.runAsChanged();
    },

    runAsChanged() {
        const select = document.getElementById('adv-run-as');
        const note = document.getElementById('adv-run-as-note');
        if (!select || !note) return;
        const info = this.deployContainers || {};
        const off = ['docker', 'podman'].filter(r => info[r] && !info[r].usable).map(r => info[r].why).filter(Boolean);
        const edition = (document.getElementById('deploy-edition') || {}).value;
        note.innerText = this.runAsHint(select.value, edition) + (info.windows && select.value === 'docker' ? ' ' + this.windowsDockerNote : '')
            + (off.length ? ' ' + off.join(' ') : '');
        // A container's Java is the image's: the Java choice doesn't apply
        const javaSel = document.getElementById('adv-java');
        if (javaSel) { javaSel.disabled = !!select.value; if (select.value) javaSel.value = ''; }
    },

    // Installs Docker (docker.io) or Podman from the distribution's packages, like the Java runtimes page
    async installRuntime(runtime, node, after) {
        const name = runtime === 'docker' ? 'Docker' : 'Podman';
        const pkg = runtime === 'docker' ? 'docker.io' : 'podman';
        const where = node ? ` on ${(this.clusterNodes.find(n => n.id === node) || {}).name || 'the node'}` : '';
        if (!await rpConfirm(`Install ${name}${where}? The panel installs the distribution's own ${pkg} package with apt (about 100 to 300 MB with what it needs)${runtime === 'docker' ? ' and starts the Docker service' : ''}. Servers already running aren't touched.`)) return;
        this.toggleConsole(true, node);
        const res = await api('/api/containers/install', {
            node, method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ runtime })
        });
        if (!res.ok) return alert(`${name} wasn't installed: ${await this.apiError(res)}`);
        let job = await res.json();
        const inst = document.getElementById(after === 'deploy' ? 'adv-run-as-install' : 'run-as-install');
        if (inst) inst.innerHTML = `<p class="text-sm">⏳ Installing ${name}…</p>`;
        try {
            while (job && job.state === 'running') {
                await new Promise(r => setTimeout(r, 1500));
                const r = await api('/api/containers/job', { node });
                if (!r.ok) throw new Error(await this.apiError(r));
                job = (await r.json()).job;
            }
        } catch (e) {
            job = { state: 'failed', error: e.message };
        }
        await this.containerStatus(node, true);       // drops the panel's 30-second cache
        if (after === 'deploy') this.loadAdvancedRunAs(); else this.loadRunAs();
        if (!job || job.state !== 'done') {
            const tail = job && job.lines && job.lines.length ? '\n\n' + job.lines.slice(-6).join('\n') : '';
            alert(`${name} wasn't installed: ${job ? job.error : 'the job disappeared'}${tail}`);
        }
    },

    // Maintenance → Run as: switch a server between a service and a container (same folder);
    // Bedrock servers too from 1.42, on nodes that know it
    async loadRunAs() {
        const card = document.getElementById('run-as-card');
        const body = document.getElementById('run-as-body');
        const srv = this.activeServer;
        if (!card || !srv) return;
        const n = srv.node && this.clusterNodes.find(x => x.id === srv.node);
        const show = (srv.edition === 'Java' || (srv.edition === 'Bedrock' && !(n && (n.cluster_api || 1) < 16)))
            && this.isAdmin() && 'run_as' in srv;
        card.classList.toggle('hidden', !show);
        if (!show) return;
        const esc0 = t => this.escapeHtml(t == null ? '' : String(t));
        if (srv.run_as === 'adopted') {
            // 1.43: a container managed in place: the image decides how it runs; Undo hands it back
            const a = srv.adopted || {};
            body.innerHTML = `<p class="text-sm text-gray-600 dark:text-gray-300">Runs in its own <b>${a.runtime === 'podman' ? 'Podman' : 'Docker'} container ${esc0(a.container)}</b>, managed in place.</p>
                <p class="text-xs text-gray-500 dark:text-gray-400 mt-1">Image ${esc0(a.image)}${a.type ? ', type ' + esc0(a.type) : ''}${a.version ? ', version ' + esc0(a.version) : ''}. Its data stays in ${esc0(a.source)}${a.compose && a.compose.project ? `; Compose project ${esc0(a.compose.project)}` : ''}.
                The image decides the server type, version and Java: change TYPE or VERSION where the container is defined and recreate it, and the panel attaches to the new one.</p>
                <div class="mt-3"><button onclick="ServerApp.undoAdopted(${this.jsArg(srv.name)}, this)" class="px-3 py-1 rounded text-sm font-bold bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Undo: hand it back</button></div>`;
            return;
        }
        const info = await this.containerStatus(srv.node || null);
        if (!this.activeServer || this.activeServer.name !== srv.name) return;
        const current = srv.run_as || 'service';
        if ((!info || !info.supported || (info.windows && srv.edition === 'Bedrock')) && current === 'service') { card.classList.add('hidden'); return; }
        const esc = t => this.escapeHtml(String(t));
        if (info && info.image_only) {
            body.innerHTML = `<p class="text-sm text-gray-600 dark:text-gray-300">Runs as a <b>docker container</b>.</p>
                <p class="text-xs text-gray-500 dark:text-gray-400 mt-1">${esc(this.runAsHint('docker', srv.edition))} This panel runs in Docker, so every server it makes runs in a container of the Docker engine it uses.</p>`;
            return;
        }
        const input = 'bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-1 text-sm text-gray-900 dark:text-white';
        const btn = 'bg-theme hover-bg-theme text-white px-3 py-1 rounded font-bold text-sm';
        const opts = ['service', 'docker', 'podman'].filter(r => !(info && info.windows && r === 'podman')).map(r => {
            const row = (info || {})[r];
            const ok = r === 'service' || r === current || (row && row.usable);
            const why = r !== 'service' && !ok ? (row && row.installed ? ' (not running)' : ' (not installed)') : '';
            return `<option value="${r}" ${r === current ? 'selected' : ''} ${ok ? '' : 'disabled'}>${this.runAsLabel(r)}${r === current ? ' (current)' : ''}${why}</option>`;
        }).join('');
        body.innerHTML = `<p class="text-sm text-gray-600 dark:text-gray-300">Runs as a <b>${esc(this.runAsLabel(current).toLowerCase())}</b>.</p>
            <p class="text-xs text-gray-500 dark:text-gray-400 mt-1">${esc(this.runAsHint(current, srv.edition))}${info && info.windows && current === 'docker' ? ' ' + esc(this.windowsDockerNote) : ''}</p>
            <div class="mt-3 flex items-center gap-2">
                <select id="run-as-choice" class="${input}" aria-label="Run as">${opts}</select>
                <button onclick="ServerApp.switchRunAs(document.getElementById('run-as-choice').value)" class="${btn}">Switch</button>
            </div>
            <p class="text-xs mt-1 text-gray-500 dark:text-gray-400">The folder, world, mods and backups stay as they are, and you can switch back at any time. A running server stops and starts again.</p>
            <div id="run-as-install" class="mt-2">${this.runAsInstallHtml(info, srv.node || null, 'maintenance')}</div>`;
    },

    async switchRunAs(to) {
        const srv = this.activeServer;
        if (!srv || to === (srv.run_as || 'service')) return;
        const java = srv.edition === 'Bedrock'
            ? (to === 'service' ? 'It runs as an ordinary service again.' : 'Its program, world and settings stay in its folder; the container image is downloaded first if this machine doesn\'t have it.')
            : to === 'service'
            ? `It runs on the machine's Java again${srv.java_required ? ` (Java ${srv.java_required} or newer, installed if needed)` : ''}.`
            : `Its Java comes from the container image from now on${srv.java_required ? ` (Java ${srv.java_required})` : ''}, downloaded first if this machine doesn't have it.`;
        if (!await rpConfirm(`Run ${srv.name} as a ${this.runAsLabel(to).toLowerCase()}? ${java} ${srv.status === 'online' ? 'It stops now and starts again.' : ''} You can switch back at any time.`)) return;
        const body = document.getElementById('run-as-body');
        if (body) body.insertAdjacentHTML('beforeend', '<p class="text-sm mt-2">⏳ Switching…</p>');
        const res = await this.withJava(await api(`/api/servers/${encodeURIComponent(srv.name)}/run-as`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ run_as: to })
        }), () => api(`/api/servers/${encodeURIComponent(srv.name)}/run-as`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ run_as: to })
        }), srv.node || null);
        if (!res.ok) { alert(`Not switched: ${await this.apiError(res)}`); this.loadRunAs(); return; }
        await this.loadServers();
        this.switchTab('maintenance');
    },

    // The advanced object for /api/servers/deploy: only what was filled in
    advancedPayload(edition) {
        if (!document.getElementById('deploy-advanced') || document.getElementById('adv-fields').classList.contains('hidden')) return null;
        const v = id => { const el = document.getElementById(id); return el ? String(el.value || '').trim() : ''; };
        const a = {};
        if (v('adv-name')) a.name = v('adv-name');
        if (v('adv-port')) a.port = +v('adv-port');
        if (edition === 'java') {
            if (v('adv-build') && !document.getElementById('adv-build-wrap').classList.contains('hidden')) a.build = v('adv-build');
            if (document.getElementById('adv-snapshot').checked) a.snapshot = true;
            if (v('adv-run-as')) a.run_as = v('adv-run-as');
            else if (v('adv-java')) a.java = +v('adv-java');       // a container's Java comes with its image
            if (v('adv-heap')) a.heap = v('adv-heap');
            if (v('adv-memory-limit') === 'auto') a.memory_limit = 'auto';
            const extra = v('adv-flags-extra').split(/\s+/).filter(Boolean);
            if (v('adv-flags') !== 'none' || extra.length) a.flags = { preset: v('adv-flags'), extra };
            if (v('adv-ops')) a.ops = v('adv-ops');
        }
        if (v('adv-memory-limit') && v('adv-memory-limit') !== 'auto') a.memory_limit = v('adv-memory-limit');
        if (v('adv-cpu') && +v('adv-cpu') > 0) a.cpu = +v('adv-cpu');
        const fromLibrary = !!v('adv-world');
        if (v('adv-seed') && !fromLibrary) a.seed = v('adv-seed');
        if (v('adv-level-type') && v('adv-level-type') !== 'default' && !fromLibrary) a.level_type = v('adv-level-type');
        if (v('adv-level-name')) a.level_name = v('adv-level-name');
        if (v('adv-motd')) a.motd = v('adv-motd');
        if (v('adv-gamemode')) a.gamemode = v('adv-gamemode');
        if (v('adv-difficulty')) a.difficulty = v('adv-difficulty');
        if (v('adv-max-players')) a.max_players = +v('adv-max-players');
        if (v('adv-online')) a.online_mode = v('adv-online') === 'true';
        if (v('adv-whitelist')) { a.whitelist = true; a.whitelist_players = v('adv-whitelist'); }
        return Object.keys(a).length ? a : null;
    },

    // Mojang only makes Bedrock Dedicated Server for x86-64: an ARM64 machine (a Raspberry Pi)
    // runs Java servers only. node: a node id, or null for this panel. Unknown (an older node) = allowed.
    bedrockSupported(node) {
        if (!node) return !(this.currentUser && this.currentUser.bedrock_supported === false);
        const n = this.clusterNodes.find(x => x.id === node);
        return !(n && n.machine && !['x86_64', 'amd64'].includes(String(n.machine).toLowerCase()));
    },

    showBedrockChoice() {
        const select = document.getElementById('deploy-edition');
        const note = document.getElementById('deploy-bedrock-note');
        if (!select || !note) return;
        const ok = this.bedrockSupported(this.deployNode);
        const opt = select.querySelector('option[value="bedrock"]');
        opt.disabled = !ok;
        opt.textContent = ok ? 'Bedrock Edition (Auto-Port)' : 'Bedrock Edition (needs an x86-64 machine)';
        note.classList.toggle('hidden', ok);
        note.innerText = ok ? '' : 'This machine is ARM64 (for example a Raspberry Pi), and Mojang only makes the Bedrock server '
            + 'for 64-bit Intel and AMD machines. Java servers work, and Bedrock players can join one through Geyser.';
        if (!ok && select.value === 'bedrock') {
            select.value = 'java';
            this.onDeployEditionChange('java');
        }
    },

    // New Server's "Where": null = this panel, else a node id
    deployNode: null,

    onDeployWhereChange(node) {
        this.deployNode = node || null;
        this.showBedrockChoice();
        this.refreshAdvanced();
        const version = document.getElementById('deploy-version');
        if (version) this.showJavaRequirement(version.value || version.dataset.newest, 'deploy-java-note');
        this.loadRemovedServers();
        this.loadFoundServers();
        this.loadFoundContainers();
    },

    onDeployEditionChange(edition) {
        document.getElementById('deploy-template').innerHTML = this.templateOptionsHtml(edition, 'None (Standard Defaults)');
        document.getElementById('deploy-java-options').classList.toggle('hidden', edition !== 'java');
        this.refreshAdvanced();
    },

    // --- Java server software: loader, Minecraft version, and the Java it needs ---
    javaVersions: {},

    async fetchJavaVersions(loader) {
        if (this.javaVersions[loader]) return this.javaVersions[loader];
        const res = await fetch(`/api/java/versions?loader=${encodeURIComponent(loader)}`);
        if (!res.ok) throw new Error(await this.apiError(res));
        const versions = (await res.json()).versions;
        this.javaVersions[loader] = versions;
        return versions;
    },

    async loadDeployVersions() {
        const loader = document.getElementById('deploy-loader').value;
        const select = document.getElementById('deploy-version');
        const note = document.getElementById('deploy-java-note');
        select.innerHTML = '<option value="">Loading…</option>';
        note.innerText = '';
        try {
            const versions = await this.fetchJavaVersions(loader);
            if (document.getElementById('deploy-loader').value !== loader) return;   // changed meanwhile
            const esc = t => this.escapeHtml(String(t));
            // Advanced options: Vanilla snapshots and pre-releases of the current cycle, listed first
            let snapshots = [];
            if (loader === 'vanilla' && document.getElementById('adv-snapshot')?.checked) {
                const r = await fetch('/api/java/snapshots');
                if (r.ok) snapshots = (await r.json()).versions;
            }
            select.dataset.newest = versions[0] || '';
            select.innerHTML = `<option value="">Newest release (${esc(versions[0] || '?')})</option>`
                + (snapshots.length ? `<optgroup label="Snapshots and pre-releases">${snapshots.map(v => `<option value="${esc(v)}">${esc(v)}</option>`).join('')}</optgroup><optgroup label="Releases">` : '')
                + versions.map(v => `<option value="${esc(v)}">${esc(v)}</option>`).join('')
                + (snapshots.length ? '</optgroup>' : '');
            if (versions[0]) this.showJavaRequirement(versions[0], 'deploy-java-note');
            this.loadAdvancedBuilds();
        } catch (e) {
            select.innerHTML = '<option value="">Newest</option>';
            note.className = 'text-xs text-red-400 mb-2';
            note.innerText = `Couldn't list versions: ${e.message}`;
        }
    },

    // "Needs Java 21 (installed)" or which package to install
    async showJavaRequirement(version, noteId) {
        const note = document.getElementById(noteId);
        if (!note || !version) return;
        note.dataset.version = version;
        const res = await api(`/api/java/requirement?version=${encodeURIComponent(version)}`,
            noteId === 'deploy-java-note' ? { node: this.deployNode } : {});
        if (note.dataset.version !== version) return;
        if (!res.ok) { note.innerText = ''; return; }
        const r = await res.json();
        const base = noteId === 'deploy-java-note' ? 'text-xs mb-2 ' : 'text-xs mt-1 ';
        // This system's package sources may not have that Java (Debian 13 packages only 21 and 25)
        const substitute = r.package_major && r.package_major !== r.java_required
            ? ` This system doesn't package Java ${r.java_required}, so it would get Java ${r.package_major}`
              + (r.java_required <= 11 && r.package_major >= 17 ? ', which some old Minecraft versions and mods don\'t start on.' : ', which usually works.') : '';
        if (r.java_used === null && r.package_major === null) {
            note.className = base + 'text-red-400';
            note.innerText = `Minecraft ${r.minecraft} needs Java ${r.java_required}, and this system's package sources `
                + `have no Java that new (they have: ${(r.packaged || []).join(', ') || 'none'}). Choose another version.`;
        } else if (r.java_used === null) {
            const verb = noteId === 'deploy-java-note' ? 'create the server' : 'update';
            note.className = base + (this.isAdmin() ? 'text-yellow-600 dark:text-yellow-400' : 'text-red-400');
            note.innerText = `Minecraft ${r.minecraft} needs Java ${r.java_required}, which isn't installed. `
                + (this.isAdmin() ? `You'll be asked to install it (${r.package}) when you ${verb}.`
                                  : `Ask an admin to install it, or: sudo apt install ${r.package}`) + substitute;
        } else {
            note.className = base + 'text-gray-400';
            note.innerText = `Minecraft ${r.minecraft} needs Java ${r.java_required}; it will run on Java ${r.java_used}`
                + (r.java_used !== r.java_required ? ` (Java ${r.java_required} isn't installed; a newer one usually works).` : '.');
        }
    },

    // --- Java runtimes (admins): install the Java a server needs, remove one no server uses,
    // and choose the Java a server runs on. apt runs on the panel in one background job. ---
    isAdmin() { return !!(this.currentUser && this.currentUser.role === 'admin'); },
    javaJob: null,

    // node: where to install it (undefined = where the open server lives, null = this panel)
    async installJava(major, why, node) {
        const host = this.nodeName(node);
        if (!await rpConfirm(`${why ? why + '\n\n' : ''}Install Java ${major} (openjdk-${major}-jre-headless) ${host ? 'on ' + host + ' ' : ''}now? `
            + `apt downloads it from ${host ? 'that' : 'this'} machine's package sources (roughly 50–100 MB); it takes a minute or two.`)) return false;
        return this.runJavaJob('install', major, node);
    },

    // The node's name for messages, or '' for this panel
    nodeName(node) {
        if (node === undefined) node = this.activeServer ? this.activeServer.node : null;
        const n = node && this.clusterNodes.find(x => x.id === node);
        return n ? n.name : '';
    },

    async removeJava(major) {
        if (!await rpConfirm(`Remove Java ${major} (openjdk-${major}-jre-headless)? No server uses it.\n\n`
            + `Anything else on this machine that runs Java ${major} stops working. A server that needs it later `
            + `can install it again.`)) return;
        await this.runJavaJob('remove', major);
    },

    async runJavaJob(action, major, node) {
        const done = action === 'install' ? 'installed' : 'removed';
        this.toggleConsole(true, node);
        const res = await api(`/api/java/runtimes/${action}`, {
            node, method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ major })
        });
        if (!res.ok) { alert(`Java ${major} wasn't ${done}: ${await this.apiError(res)}`); return false; }
        this.javaJob = (await res.json());
        this.refreshJavaViews();
        let job = this.javaJob;
        try {
            while (job && job.state === 'running') {
                await new Promise(r => setTimeout(r, 1500));
                const r = await api('/api/java/runtimes/job', { node });
                if (!r.ok) throw new Error(await this.apiError(r));
                job = (await r.json()).job;
            }
        } catch (e) {
            job = { state: 'failed', error: e.message };
        }
        this.javaJob = null;
        await this.loadServers();
        this.refreshJavaViews();
        if (!job || job.state !== 'done') {
            const tail = job && job.lines && job.lines.length ? '\n\n' + job.lines.slice(-6).join('\n') : '';
            alert(`Java ${major} wasn't ${done}: ${job ? job.error : 'the job disappeared'}${tail}`);
            return false;
        }
        if (job.rebound && job.rebound.length) {
            alert(`Java ${major} is installed. ${job.rebound.map(r => r.name).join(', ')} now run${job.rebound.length === 1 ? 's' : ''} on it.`);
        }
        return true;
    },

    refreshJavaViews() {
        if (!document.getElementById('dashboard').classList.contains('hidden')) this.loadDashboard();
        if (this.activeServer && document.getElementById('java-card')) this.loadJavaChoice();
    },

    // A request refused because the server needs a Java that isn't installed (HTTP 409 with
    // {java: {required, package}}): an admin can install it and send the request again.
    async withJava(res, send, node) {
        if (res.status !== 409 || !this.isAdmin()) return res;
        let data = {};
        try { data = await res.clone().json(); } catch (e) { return res; }
        if (!data.java) return res;
        // major: the Java this system packages for it (null when its package sources have none new enough)
        const major = data.java.major === undefined ? data.java.required : data.java.major;
        if (major === null) return res;
        if (!await this.installJava(major, data.detail, node)) return res;
        return send();
    },

    // Maintenance tab: which Java this server runs on, and switching to another installed one
    // -----------------------------------------------------------------------------------------
    // 1.17: performance. The Overview's Performance card (tick health, memory, history charts,
    // suggestions), Maintenance > Memory and limits, and the dashboard's history charts.
    // Charts are inline SVG: one measure per chart (small multiples), never two y-scales.
    // -----------------------------------------------------------------------------------------
    perfRange: 'day',
    perfTimer: null,
    perfData: null,
    charts: {},
    hostHistory: null,
    hostHistoryAt: 0,
    hostRange: 'day',

    startPerfPolling() {
        this.stopPerfPolling();
        this.loadPerf();
        this.perfTimer = setInterval(() => {
            const tab = document.getElementById('tab-overview');
            const ws = document.getElementById('workspace');
            if (!this.activeServer || !tab || tab.classList.contains('hidden-tab') || ws.classList.contains('hidden')) {
                this.stopPerfPolling();
                return;
            }
            this.tickPerfUpdated();
            if (!document.hidden) this.loadPerf();
        }, 10000);
    },

    stopPerfPolling() {
        clearInterval(this.perfTimer);
        this.perfTimer = null;
    },

    setPerfRange(r) {
        this.perfRange = r;
        this.loadPerf();
    },

    async loadPerf() {
        const box = document.getElementById('overview-perf');
        const srv = this.activeServer;
        if (!box || !srv) return;
        let p;
        try {
            const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/perf?range=${this.perfRange}`);
            if (!res.ok) throw new Error(await this.apiError(res));
            p = await res.json();
        } catch (e) {
            if (!this.perfData || this.perfData.server !== srv.name) {
                box.innerHTML = this.loadFailed('performance', e, 'loadPerf', 'text-sm');
            }
            this.tickPerfUpdated();
            return;
        }
        if (!this.activeServer || this.activeServer.name !== srv.name) return;
        this.perfData = p;
        box.innerHTML = this.perfHtml(p);
    },

    tickPerfUpdated() {
        const el = document.getElementById('perf-updated');
        if (!el) return;
        const ago = Math.max(0, Math.round(Date.now() / 1000 - (+el.dataset.t)));
        el.textContent = ago < 5 ? 'updated just now' : `updated ${this.fmtDuration(ago)} ago`;
        el.classList.toggle('text-yellow-600', ago > 60);
    },

    // TPS as a state with an icon and a word, never colour alone
    tpsState(tps) {
        if (tps === null || tps === undefined) return null;
        if (tps >= 19) return { icon: '●', word: 'Smooth', cls: 'text-green-600 dark:text-green-400' };
        if (tps >= 15) return { icon: '▲', word: 'Some lag', cls: 'text-yellow-600 dark:text-yellow-400' };
        return { icon: '■', word: 'Lagging', cls: 'text-red-600 dark:text-red-400' };
    },

    perfHtml(p) {
        const esc = t => this.escapeHtml(t === null || t === undefined ? '' : String(t));
        const card = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded shadow-sm';
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const tile = (title, big, lines, extra = '') => `
            <div class="${card} p-4 min-w-0">
                <p class="${note}">${title}</p>
                <p class="text-xl font-bold text-gray-900 dark:text-white mt-1">${big}</p>${extra}
                <p class="${note} mt-1">${lines}</p>
            </div>`;
        const t = p.tick || {};
        let tickTile;
        if (t.available) {
            const st = this.tpsState(t.tps);
            const more = t.source === 'tps'
                ? `5 min ${esc(t.tps_5m)} · 15 min ${esc(t.tps_15m)}${t.mspt !== null && t.mspt !== undefined ? ` · ${esc(t.mspt)} ms per tick` : ''}`
                : `${esc(t.mspt)} ms per tick${t.p95 ? ` · 95 % under ${esc(t.p95)} ms` : ''}${t.state && t.state !== 'normal' ? ` · ${esc(t.state)}` : ''}`;
            tickTile = tile('Tick health (TPS)', `${esc(t.tps)} <span class="text-sm font-bold ${st.cls}">${st.icon} ${st.word}</span>`, more);
        } else {
            tickTile = tile('Tick health (TPS)', '<span class="text-base text-gray-500 dark:text-gray-400">Not available</span>', esc(t.why || ''));
        }
        const m = p.memory || {};
        const cap = m.limit || m.heap_bytes;
        const memLines = [m.heap ? `Max heap ${esc(m.heap)}` : null, m.limit ? `hard limit ${this.fmtBytes(m.limit)}` : null,
            p.cpu_limit ? `CPU limit ${esc(p.cpu_limit)} cores` : null].filter(Boolean).join(' · ') || 'No limits set';
        const memTile = tile('Memory (whole process)', m.used !== null && m.used !== undefined ? this.fmtBytes(m.used) : '—', memLines,
            cap && m.used ? `<div class="mt-2">${this.bar(100 * m.used / cap)}</div>` : '');
        const playersTile = tile('Players', p.players !== null && p.players !== undefined ? `${p.players} / ${p.max_players}` : '—',
            p.connections !== null && p.connections !== undefined ? `${p.connections} connection${p.connections === 1 ? '' : 's'} to port ${esc(p.port)}` : (p.edition === 'Bedrock' ? 'Not counted for Bedrock' : 'Shown while it runs, with RCON on'));
        const worldTile = tile('World', p.world_size !== null && p.world_size !== undefined ? this.fmtBytes(p.world_size) : '<span class="text-base text-gray-500">measuring…</span>',
            p.addons !== null && p.addons !== undefined ? `${p.addons} ${p.addons_folder === 'plugins' ? 'plugin' : 'mod'}${p.addons === 1 ? '' : 's'} installed` : esc(p.edition));
        const held = (p.held_back || []).length ? `<div class="p-3 rounded border border-yellow-300 bg-yellow-50 dark:bg-yellow-900/30 dark:border-yellow-800 text-yellow-800 dark:text-yellow-200 text-sm">▲ <b>Held back by its limits:</b> ${p.held_back.map(esc).join(' ')}</div>` : '';

        // History: small multiples, one measure each
        const h = p.history || { points: [], fields: [] };
        const col = f => h.points.map(r => [r[0], r[1 + h.fields.indexOf(f)]]);
        const w = this.chartWidth('overview-perf', 2, 2);
        const charts = [
            this.chartCard(`perf-cpu`, 'CPU (% of the machine)', col('cpu'), { fmt: v => `${v.toFixed(1)} %`, max: null, range: h.range, step: h.step, w }),
            this.chartCard(`perf-mem`, 'Memory', col('memory'), { fmt: v => this.fmtBytes(v), max: m.limit || null, range: h.range, step: h.step, w }),
            this.chartCard(`perf-players`, 'Players online', col('players'), { fmt: v => `${Math.round(v * 10) / 10}`, max: null, minMax: 5, range: h.range, step: h.step, w }),
        ];
        if (p.edition === 'Java') {
            charts.push(this.chartCard(`perf-tps`, 'TPS', col('tps'), { fmt: v => v.toFixed(1), max: 20, range: h.range, step: h.step, w,
                empty: 'Nothing measured yet. TPS needs Java 1.20.3 or newer (or Paper) and RCON on.' }));
        }
        const rangeBtn = (r, label) => `<button onclick="ServerApp.setPerfRange('${r}')" class="px-3 py-1 text-sm rounded ${this.perfRange === r ? 'subtab-active' : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'}" aria-pressed="${this.perfRange === r}">${label}</button>`;

        // Suggestions
        const where = { properties: ['properties', 'Open Configuration'], memory: ['maintenance', 'Open Memory and limits'], type: ['maintenance', 'Open Server type'],
            addons: ['addons', 'Open Mods'], backups: ['backups', 'Open Backups'], files: ['files', 'Open Files'], chat: ['chat', 'Open Live Chat'] };
        const sug = (p.suggestions || []).map(s => {
            const w = where[s.where];
            const tabBtn = w && document.getElementById(`tab-btn-${w[0]}`);
            const link = tabBtn && !tabBtn.classList.contains('hidden')
                ? ` <button onclick="ServerApp.switchTab('${w[0]}')" class="underline text-theme whitespace-nowrap">${w[0] === 'maintenance' ? w[1] : 'Open ' + esc(tabBtn.textContent.trim())}</button>` : '';
            const warn = s.level === 'warn';
            return `<li class="p-3 rounded border ${warn ? 'border-yellow-300 dark:border-yellow-800 bg-yellow-50 dark:bg-yellow-900/30' : 'border-gray-200 dark:border-gray-700'} text-sm text-gray-800 dark:text-gray-200">${warn ? '▲' : '💡'} ${esc(s.text)}${link}</li>`;
        }).join('');

        return `
            <div class="flex flex-wrap items-baseline justify-between gap-2 mb-2">
                <h3 class="text-lg font-bold text-theme">Performance${helpLink('performance')}</h3>
                <p class="${note}">${p.address ? `${esc(p.address)} · ` : ''}<span id="perf-updated" data-t="${p.updated}">updated just now</span></p>
            </div>
            <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 md:gap-4">${tickTile}${memTile}${playersTile}${worldTile}</div>
            ${held ? `<div class="mt-3">${held}</div>` : ''}
            <div class="flex flex-wrap items-center justify-between gap-2 mt-4 mb-2">
                <h4 class="font-bold text-gray-900 dark:text-white">History</h4>
                <div class="flex gap-1" role="group" aria-label="History range">${rangeBtn('day', 'Last 24 hours')}${rangeBtn('week', 'Last 7 days')}</div>
            </div>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-3 md:gap-4">${charts.join('')}</div>
            <p class="${note} mt-2">Measured every minute whether anyone is watching; the last 7 days are kept as 15-minute averages.</p>
            ${sug ? `<h4 class="font-bold text-gray-900 dark:text-white mt-4 mb-2">Suggestions</h4><ul class="space-y-2">${sug}</ul>
                <p class="${note} mt-1">Nothing here is changed for you: each change trades how the world plays for speed.</p>` : ''}`;
    },

    // One chart in a card: title, latest value, the SVG (or a note when nothing was measured)
    chartCard(id, title, pts, opts) {
        const esc = t => this.escapeHtml(String(t));
        const vals = pts.filter(p => p[1] !== null && p[1] !== undefined);
        const last = vals.length ? vals[vals.length - 1][1] : null;
        const body = vals.length ? this.chartSvg(id, title, pts, opts)
            : `<p class="text-sm text-gray-500 dark:text-gray-400 py-6 text-center">${esc(opts.empty || 'Nothing measured yet: the first point is written a minute after the panel starts.')}</p>`;
        return `
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded shadow-sm p-3 min-w-0">
                <div class="flex justify-between gap-2 text-sm"><span class="font-bold text-gray-900 dark:text-white">${esc(title)}</span>
                <span class="text-gray-700 dark:text-gray-300">${last !== null ? esc(opts.fmt(last)) : ''}</span></div>
                ${body}
            </div>`;
    },

    // The drawing width of one chart in a grid of cards (1 column on phones, md and xl columns above)
    chartWidth(containerId, mdCols, xlCols) {
        const el = document.getElementById(containerId);
        const full = el && el.clientWidth ? el.clientWidth : 640;
        const vw = window.innerWidth;
        const cols = vw >= 1280 ? xlCols : vw >= 768 ? mdCols : 1;
        return (full - 16 * (cols - 1)) / cols - 26;
    },

    niceMax(v) {
        if (!(v > 0)) return 1;
        const p = Math.pow(10, Math.floor(Math.log10(v)));
        const n = v / p;
        return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
    },

    // An SVG line chart. series: [[t, v], ...] (opts.series2: a second line of the same unit,
    // with a legend). Lines break where nothing was measured. Hover or touch shows the value.
    chartSvg(id, title, pts, opts) {
        // Drawn at the size it's shown (opts.w), so text and lines stay 1:1 on phones and wide screens
        const W = Math.max(240, Math.round(opts.w || 320)), H = 130, L = 52, R = 8, T = 8, B = 20;
        const span = opts.range === 'week' ? 7 * 86400 : 86400;
        const now = Math.floor(Date.now() / 1000);
        const t0 = now - span;
        const all = pts.concat(opts.series2 || []).filter(p => p[1] !== null && p[1] !== undefined);
        const top = opts.max || this.niceMax(Math.max(opts.minMax || 0, ...all.map(p => p[1])));
        const x = t => L + (W - L - R) * Math.max(0, Math.min(1, (t - t0) / span));
        const y = v => T + (H - T - B) * (1 - Math.max(0, Math.min(1, v / top)));
        const gap = (opts.step || 60) * 2.5;
        const path = series => {
            let d = '', prev = null;
            series.forEach(([t, v]) => {
                if (v === null || v === undefined || t < t0) { prev = null; return; }
                d += `${prev === null || t - prev > gap ? 'M' : 'L'}${x(t).toFixed(1)},${y(v).toFixed(1)}`;
                prev = t;
            });
            return d;
        };
        const d1 = path(pts);
        const fmt = opts.fmt;
        const grid = [0, 0.5, 1].map(f => {
            const yy = y(top * f).toFixed(1);
            return `<line class="grid" x1="${L}" x2="${W - R}" y1="${yy}" y2="${yy}"/><text class="axis" x="${L - 4}" y="${+yy + 3}" text-anchor="end">${this.escapeHtml(fmt(top * f))}</text>`;
        }).join('');
        const xl = `<text class="axis" x="${L}" y="${H - 4}">${opts.range === 'week' ? '7 days ago' : '24 h ago'}</text><text class="axis" x="${W - R}" y="${H - 4}" text-anchor="end">now</text>`;
        const vals = all.map(p => p[1]);
        const summary = vals.length ? `${title}: lowest ${fmt(Math.min(...vals))}, highest ${fmt(Math.max(...vals))}, latest ${fmt(vals[vals.length - 1])}` : title;
        this.charts[id] = { pts, s2: opts.series2 || null, x, y, t0, span, L, R, W, fmt, names: opts.names || null };
        const legend = opts.series2 ? `<p class="text-xs text-gray-600 dark:text-gray-300 mt-1"><span class="rp-swatch" style="background:var(--chart-1)"></span> ${this.escapeHtml(opts.names[0])} &nbsp; <span class="rp-swatch" style="background:var(--chart-2)"></span> ${this.escapeHtml(opts.names[1])}</p>` : '';
        return `
            <div class="relative mt-1">
                <svg class="rp-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${this.escapeHtml(summary)}">
                    ${grid}${xl}
                    ${opts.series2 ? '' : `<path class="area" d="${this.areaPath(d1, y(0))}"/>`}
                    <path class="line s1" d="${d1}"/>
                    ${opts.series2 ? `<path class="line s2" d="${path(opts.series2)}"/>` : ''}
                    <g id="${id}-hover" style="display:none"><line class="cross" y1="${T}" y2="${H - B}"/><circle class="dot s1" r="4"/>${opts.series2 ? '<circle class="dot s2" r="4"/>' : ''}</g>
                    <rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent"
                        onpointermove="ServerApp.chartHover(event, '${id}')" onpointerdown="ServerApp.chartHover(event, '${id}')" onpointerleave="ServerApp.chartLeave('${id}')"/>
                </svg>
                <div id="${id}-tip" class="hidden absolute z-10 pointer-events-none px-2 py-1 rounded text-xs bg-gray-900 text-white shadow whitespace-nowrap"></div>
                ${legend}
            </div>`;
    },

    // The area under a line: each drawn segment closed down to the baseline
    areaPath(d, base) {
        return (d.match(/M[^M]*/g) || []).map(seg => {
            const pts = seg.slice(1).split('L');
            const first = pts[0].split(','), last = pts[pts.length - 1].split(',');
            return `${seg}L${last[0]},${base}L${first[0]},${base}Z`;
        }).join('');
    },

    chartHover(ev, id) {
        const c = this.charts[id];
        const svg = ev.currentTarget.ownerSVGElement;
        if (!c || !svg) return;
        const box = svg.getBoundingClientRect();
        const sx = (ev.clientX - box.left) * (c.W / box.width);
        const t = c.t0 + (sx - c.L) / (c.W - c.L - c.R) * c.span;
        const near = series => series.reduce((best, p) => p[1] !== null && p[1] !== undefined && (!best || Math.abs(p[0] - t) < Math.abs(best[0] - t)) ? p : best, null);
        const p = near(c.pts);
        if (!p) return;
        const g = document.getElementById(`${id}-hover`);
        const tip = document.getElementById(`${id}-tip`);
        const px = c.x(p[0]);
        g.style.display = '';
        const line = g.querySelector('line');
        line.setAttribute('x1', px); line.setAttribute('x2', px);
        const dots = g.querySelectorAll('circle');
        dots[0].setAttribute('cx', px); dots[0].setAttribute('cy', c.y(p[1]));
        let text = `${this.fmtChartTime(p[0], c.span)} · ${c.names ? c.names[0] + ' ' : ''}${c.fmt(p[1])}`;
        if (c.s2) {
            const q = c.s2.find(r => r[0] === p[0]);
            if (q && q[1] !== null) {
                dots[1].setAttribute('cx', px); dots[1].setAttribute('cy', c.y(q[1]));
                text += ` · ${c.names[1]} ${c.fmt(q[1])}`;
            }
        }
        tip.textContent = text;
        tip.classList.remove('hidden');
        const left = px / c.W * box.width;
        tip.style.top = '0px';
        tip.style.left = `${Math.min(Math.max(0, left - tip.offsetWidth / 2), box.width - tip.offsetWidth)}px`;
    },

    chartLeave(id) {
        const g = document.getElementById(`${id}-hover`), tip = document.getElementById(`${id}-tip`);
        if (g) g.style.display = 'none';
        if (tip) tip.classList.add('hidden');
    },

    fmtChartTime(t, span) {
        const d = new Date(t * 1000);
        const hm = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        return span > 86400 ? `${d.toLocaleDateString([], { weekday: 'short' })} ${hm}` : hm;
    },

    // Maintenance > Memory and limits
    async loadResources() {
        const card = document.getElementById('resources-card');
        const body = document.getElementById('resources-body');
        const srv = this.activeServer;
        if (!card || !srv) return;
        card.classList.remove('hidden');
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/resources`);
        if (!res.ok) { body.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
        const r = await res.json();
        if (!this.activeServer || this.activeServer.name !== srv.name) return;
        this.resourcesData = r;
        body.innerHTML = this.resourcesHtml(r);
        this.onLimitModeChange();
        const st = document.getElementById('res-status');
        if (this.resourcesSaved && st) {
            st.className = 'text-sm text-green-600 dark:text-green-400';
            st.textContent = this.resourcesSaved;
            card.scrollIntoView({ block: 'nearest' });
        }
        this.resourcesSaved = null;
    },

    resourcesHtml(r) {
        const esc = t => this.escapeHtml(t === null || t === undefined ? '' : String(t));
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const input = 'bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-1 text-sm text-gray-900 dark:text-white';
        const admin = this.isAdmin();
        const limitNow = r.memory_limit === 'auto' ? `Automatic (${this.fmtBytes(r.memory_max)})`
            : r.memory_limit === 'off' ? 'Off' : this.fmtBytes(r.memory_limit);
        const machine = `This machine has ${this.fmtBytes(r.host_memory)} of memory and ${esc(r.cores)} CPU core${r.cores === 1 ? '' : 's'}.`
            + (r.java ? ` Other running Java servers use up to ${this.fmtBytes(r.others_running)}; ${this.fmtBytes(r.room)} is left after ${this.fmtBytes(r.reserve)} for the system.` : '');
        if (!admin) {
            return `<p class="text-sm text-gray-700 dark:text-gray-300">${r.java ? `Memory: <b>${esc(r.xms)}</b> to start, at most <b>${esc(r.xmx)}</b>. ` : ''}
                Hard memory limit: <b>${esc(limitNow)}</b>. CPU limit: <b>${r.cpu_limit ? esc(r.cpu_limit) + ' cores' : 'none'}</b>.</p>
                <p class="${note} mt-2">Only an admin can change these.</p>`;
        }
        const custom = typeof r.memory_limit === 'number';
        return `
            <p class="${note} mb-3">${machine}</p>
            ${r.java ? `
            <p class="text-sm font-bold text-gray-900 dark:text-white">Memory (Java heap)</p>
            <div class="flex flex-wrap items-end gap-3 mt-1">
                <label class="text-sm text-gray-700 dark:text-gray-300">To start <input id="res-xms" class="${input} w-24 block mt-1" value="${esc(r.xms)}" placeholder="1G" autocomplete="off"></label>
                <label class="text-sm text-gray-700 dark:text-gray-300">At most <input id="res-xmx" class="${input} w-24 block mt-1" value="${esc(r.xmx)}" placeholder="2G" autocomplete="off"></label>
            </div>
            <p class="${note} mt-1">Write sizes like 2G or 1536M. A new server on this machine gets ${esc(r.default_heap.xms)} to ${esc(r.default_heap.xmx)}. A running server uses a new size after it restarts.</p>` : ''}
            <p class="text-sm font-bold text-gray-900 dark:text-white mt-4">Hard memory limit</p>
            <div class="flex flex-wrap items-center gap-2 mt-1">
                <select id="res-limit-mode" onchange="ServerApp.onLimitModeChange()" class="${input}">
                    <option value="off" ${r.memory_limit === 'off' ? 'selected' : ''}>Off</option>
                    ${r.java ? `<option value="auto" ${r.memory_limit === 'auto' ? 'selected' : ''}>Automatic (${this.fmtBytes(r.auto_limit)})</option>` : ''}
                    <option value="custom" ${custom ? 'selected' : ''}>Custom</option>
                </select>
                <input id="res-limit" class="${input} w-24" value="${custom ? esc(this.heapText(r.memory_limit)) : ''}" placeholder="3G" autocomplete="off">
            </div>
            <p class="${note} mt-1">${this.onWindows()
                ? "Windows refuses the server more memory than this, so Java runs out of memory and stops instead of starving the others; the Last crash card on the Overview says when that happened."
                : "systemd stops the server if its whole process goes over this, so one runaway server can't starve the others."}${r.java ? ' Automatic is its memory plus half again, for what Java uses outside the heap.' : ''}</p>
            <p class="text-sm font-bold text-gray-900 dark:text-white mt-4">CPU limit</p>
            <label class="flex flex-wrap items-center gap-2 mt-1 text-sm text-gray-700 dark:text-gray-300">
                <input id="res-cpu" type="number" min="0" max="${esc(r.cores)}" step="0.5" class="${input} w-24" value="${r.cpu_limit || 0}"> cores (0 = no limit)
            </label>
            <p class="${note} mt-1">Limits apply at once, without a restart. Minecraft's main loop uses one core, so a limit under 1 makes it lag.</p>
            ${r.java && r.running ? `<label class="flex items-center gap-2 mt-4 text-sm text-gray-700 dark:text-gray-300"><input type="checkbox" id="res-restart"> Restart now if the memory changes</label>` : ''}
            <div class="mt-4 flex items-center gap-3">
                <button onclick="ServerApp.saveResources()" class="bg-theme hover-bg-theme text-white px-4 py-2 rounded font-bold text-sm">Save</button>
                <span id="res-status" class="text-sm"></span>
            </div>`;
    },

    heapText(n) {
        return n % (1024 ** 3) === 0 ? `${n / 1024 ** 3}G` : `${Math.max(1, Math.floor(n / 1024 ** 2))}M`;
    },

    onLimitModeChange() {
        const mode = document.getElementById('res-limit-mode'), box = document.getElementById('res-limit');
        if (mode && box) box.classList.toggle('hidden', mode.value !== 'custom');
    },

    async saveResources() {
        const srv = this.activeServer, r = this.resourcesData;
        if (!srv || !r) return;
        const val = id => { const el = document.getElementById(id); return el ? el.value.trim() : null; };
        const mode = val('res-limit-mode');
        const body = {
            memory: mode === 'custom' ? val('res-limit') : mode,
            cpu: parseFloat(val('res-cpu') || '0') || 0,
            restart: !!(document.getElementById('res-restart') || {}).checked,
        };
        if (r.java) { body.xms = val('res-xms'); body.xmx = val('res-xmx'); }
        const status = document.getElementById('res-status');
        status.className = 'text-sm text-gray-500';
        status.textContent = 'Saving…';
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/resources`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
        });
        if (!res.ok) {
            status.className = 'text-sm text-red-500';
            status.textContent = await this.apiError(res);
            return;
        }
        const out = await res.json();
        // Refresh the server list (Max RAM, status) but stay on Maintenance: loadServers reopens
        // the server on its Overview
        await this.loadServers();
        if (!this.activeServer || this.activeServer.name !== srv.name) return;
        // switchTab reloads the card; it shows this once it has
        this.resourcesSaved = out.restarted ? 'Saved and restarted.' : out.restart_needed ? 'Saved. The new memory is used after the next restart.' : 'Saved.';
        this.switchTab('maintenance');
    },

    // Dashboard: host history (fetched at most once a minute; the tiles refresh every 10 s)
    async loadHostHistory(force) {
        if (!force && this.hostHistory && Date.now() - this.hostHistoryAt < 55000) return;
        try {
            const r = await fetch(`/api/host/history?range=${this.hostRange}`);
            if (r.ok) { this.hostHistory = await r.json(); this.hostHistoryAt = Date.now(); }
        } catch (e) { /* keep the last answer */ }
    },

    async setHostRange(r) {
        this.hostRange = r;
        await this.loadHostHistory(true);
        if (this.dashData) this.renderDashboard();
    },

    hostHistoryHtml() {
        const h = this.hostHistory;
        if (!h) return '';
        const col = f => h.points.map(r => [r[0], r[1 + h.fields.indexOf(f)]]);
        const btn = (r, label) => `<button onclick="ServerApp.setHostRange('${r}')" class="px-3 py-1 text-sm rounded ${this.hostRange === r ? 'subtab-active' : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'}" aria-pressed="${this.hostRange === r}">${label}</button>`;
        const o = { range: h.range, step: h.step, w: this.chartWidth('dash-body', 2, 4) };
        return `
            <section>
                <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
                    <h3 class="font-bold text-gray-900 dark:text-white">History</h3>
                    <div class="flex gap-1" role="group" aria-label="History range">${btn('day', 'Last 24 hours')}${btn('week', 'Last 7 days')}</div>
                </div>
                <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
                    ${this.chartCard('host-cpu', 'CPU', col('cpu'), { ...o, fmt: v => `${Math.round(v)} %`, max: 100 })}
                    ${this.chartCard('host-mem', 'Memory used', col('memory'), { ...o, fmt: v => `${Math.round(v)} %`, max: 100 })}
                    ${this.chartCard('host-disk', 'Game servers disk', col('disk'), { ...o, fmt: v => `${Math.round(v)} %`, max: 100 })}
                    ${this.chartCard('host-net', 'Network', col('rx'), { ...o, fmt: v => this.fmtRate(v), series2: col('tx'), names: ['↓ in', '↑ out'] })}
                </div>
            </section>`;
    },

    async loadJavaChoice() {
        const card = document.getElementById('java-card');
        const body = document.getElementById('java-card-body');
        const srv = this.activeServer;
        if (!card || !srv) return;
        card.classList.toggle('hidden', srv.edition !== 'Java' || !this.isAdmin());
        if (srv.edition !== 'Java' || !this.isAdmin()) return;
        if (srv.run_as === 'adopted') {
            body.innerHTML = `<p class="text-sm text-gray-600 dark:text-gray-300">Its Java comes with its own container's image. Change it where the container is defined.</p>`;
            return;
        }
        if (srv.run_as && srv.run_as !== 'service') {
            // A container server's Java comes with its image (1.40): there's nothing to pick here
            body.innerHTML = `<p class="text-sm text-gray-600 dark:text-gray-300">Runs on <b>Java ${this.escapeHtml(String(srv.java_installed || '?'))}</b>
                from the ${srv.run_as === 'docker' ? 'Docker' : 'Podman'} container image. To use the machine's Java, switch Run as to Service below.</p>`
                + this.flagsHtml(srv);
            return;
        }
        const res = await api('/api/java/runtimes');
        if (!res.ok) { body.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
        const rt = await res.json();
        if (!this.activeServer || this.activeServer.name !== srv.name) return;
        const esc = t => this.escapeHtml(String(t));
        const need = srv.java_required, using = srv.java_installed;
        const busy = rt.job && rt.job.state === 'running' ? rt.job : this.javaJob;
        const usable = rt.installed.filter(j => !need || j.major >= need);
        const btn = 'bg-theme hover-bg-theme text-white px-3 py-1 rounded font-bold text-sm';
        let html = `<p class="text-sm text-gray-600 dark:text-gray-300">`
            + (using ? `Runs on <b>Java ${esc(using)}</b>` : `<span class="text-red-500 font-bold">Its Java isn't installed</span>`)
            + (srv.java_path ? ` <span class="text-xs text-gray-500 dark:text-gray-400 break-all">(${esc(srv.java_path)})</span>` : '')
            + (need ? `. ${srv.minecraft ? 'Minecraft ' + esc(srv.minecraft) : 'This version'} needs Java ${esc(need)}${using && using > need ? ' or newer' : ''}.` : '.')
            + `</p>`;
        if (busy) {
            html += `<p class="text-sm mt-2">⏳ ${busy.action === 'install' ? 'Installing' : 'Removing'} Java ${esc(busy.major)}…</p>`;
        } else {
            if (need && !rt.installed.some(j => j.major === need)) {
                html += `<p class="text-sm mt-2">Java ${esc(need)} itself isn't installed${using ? `, so it runs on the closest newer one` : ''}.
                    <button onclick="ServerApp.installJava(${need})" class="underline text-theme">Install Java ${esc(need)}</button></p>`;
            }
            if (usable.length > 1 || (usable.length === 1 && usable[0].major !== using)) {
                html += `<div class="mt-3 flex items-center gap-2">
                    <select id="java-choice" class="bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-1 text-sm text-gray-900 dark:text-white">
                        ${usable.map(j => `<option value="${j.major}" ${j.major === using ? 'selected' : ''}>Java ${esc(j.major)}${j.major === need ? ' (what it needs)' : ''}${j.major === using ? ' (current)' : ''}</option>`).join('')}
                    </select>
                    <button onclick="ServerApp.useJava(+document.getElementById('java-choice').value)" class="${btn}">Use</button>
                </div>
                <p class="text-xs mt-1 text-gray-500 dark:text-gray-400">Only Java ${esc(need || '')} and newer are listed. A running server restarts.</p>`;
            }
        }
        html += this.flagsHtml(srv);
        body.innerHTML = html;
    },

    // Maintenance → Java: the startup flags (1.17.2), the same choice as New server's Advanced options
    flagsHtml(srv) {
        if (!srv || !('jvm_flags' in srv)) return '';      // a node older than 1.17.2
        const esc = t => this.escapeHtml(String(t));
        const f = srv.jvm_flags || { preset: 'none', extra: [] };
        const input = 'w-full bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-sm text-gray-900 dark:text-white';
        return `<div class="mt-4 pt-3 border-t border-gray-200 dark:border-gray-700">
            <p class="text-sm font-bold text-gray-700 dark:text-gray-200">Startup flags</p>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-2">
                <select id="flags-preset" class="${input}" aria-label="Startup flags preset">
                    <option value="none" ${f.preset !== 'aikar' ? 'selected' : ''}>None (Java's defaults)</option>
                    <option value="aikar" ${f.preset === 'aikar' ? 'selected' : ''}>Aikar's flags (recommended for Paper)</option>
                </select>
                <input id="flags-extra" type="text" autocapitalize="none" spellcheck="false" value="${esc((f.extra || []).join(' '))}"
                    placeholder="Extra flags, e.g. -XX:+UseZGC" aria-label="Extra startup flags" class="${input}">
            </div>
            <div class="mt-2 flex items-center gap-2"><button onclick="ServerApp.saveFlags()" class="shrink-0 whitespace-nowrap bg-theme hover-bg-theme text-white px-3 py-1 rounded font-bold text-sm">Save flags</button>
            <span class="text-xs text-gray-500 dark:text-gray-400">Only -XX: options, -D properties and -Xss. A running server restarts.</span></div>
        </div>`;
    },

    async saveFlags() {
        const srv = this.activeServer;
        if (!srv) return;
        const preset = document.getElementById('flags-preset').value;
        const extra = document.getElementById('flags-extra').value.trim().split(/\s+/).filter(Boolean);
        if (srv.status === 'online' && !await rpConfirm(`Save ${srv.name}'s startup flags? It restarts now.`)) return;
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/jvm-flags`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ preset, extra })
        });
        if (!res.ok) return alert(`Flags not saved: ${await this.apiError(res)}`);
        await this.loadServers();
        this.switchTab('maintenance');
    },

    async useJava(major) {
        const srv = this.activeServer;
        if (!srv) return;
        if (major === srv.java_installed) return;
        if (srv.status === 'online' && !await rpConfirm(`Run ${srv.name} on Java ${major}? It restarts now.`)) return;
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/java`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ major })
        });
        if (!res.ok) return alert(`Java not changed: ${await this.apiError(res)}`);
        await this.loadServers();
        this.loadJavaChoice();
    },

    // Maintenance tab: Java servers can pick the Minecraft version to update to (never older)
    async loadUpdateOptions() {
        const srv = this.activeServer;
        const text = document.getElementById('update-text');
        const select = document.getElementById('update-version');
        const note = document.getElementById('update-java-note');
        if (!srv || !text) return;
        note.innerText = '';
        const backupRow = document.getElementById('update-backup-row');
        if (backupRow) backupRow.classList.toggle('hidden', srv.edition !== 'Java');
        if (srv.edition !== 'Java') {
            select.classList.add('hidden');
            text.innerText = 'Download the newest Bedrock Dedicated Server release.';
            return;
        }
        const loader = srv.loader || 'vanilla';
        const kind = this.loaderName(loader);
        text.innerText = srv.minecraft
            ? `Runs ${kind} ${srv.minecraft}. Download the newest build, or move to a newer Minecraft version (worlds can't go back).`
            : `Download the newest ${kind} server.`;
        select.classList.remove('hidden');
        select.innerHTML = '<option value="">Loading…</option>';
        try {
            const versions = await this.fetchJavaVersions(loader);
            if (!this.activeServer || this.activeServer.name !== srv.name) return;
            const key = v => v.split('.').map(Number);
            const newerOrSame = v => {
                if (!srv.minecraft) return true;
                const a = key(v), b = key(srv.minecraft);
                for (let i = 0; i < Math.max(a.length, b.length); i++) {
                    if ((a[i] || 0) !== (b[i] || 0)) return (a[i] || 0) > (b[i] || 0);
                }
                return true;
            };
            const esc = t => this.escapeHtml(String(t));
            const allowed = versions.filter(newerOrSame);
            select.innerHTML = `<option value="">Newest (${esc(versions[0] || '?')})</option>`
                + allowed.map(v => `<option value="${esc(v)}" ${v === srv.minecraft ? 'selected' : ''}>${esc(v)}${v === srv.minecraft ? ' (current)' : ''}</option>`).join('');
            select.onchange = () => this.showJavaRequirement(select.value || versions[0], 'update-java-note');
            this.showJavaRequirement(select.value || versions[0], 'update-java-note');
        } catch (e) {
            select.innerHTML = '<option value="">Newest</option>';
            note.innerText = `Couldn't list versions: ${e.message}`;
        }
    },

    // Maintenance tab (Java): Server type card, Undo type change and Roll back the last update (1.19)
    async loadConvert() {
        const card = document.getElementById('convert-card');
        const srv = this.activeServer;
        if (!card || !srv) return;
        const roll = document.getElementById('rollback-content');
        if (srv.edition !== 'Java') {
            card.classList.add('hidden');
            if (roll) roll.innerHTML = '';
            return;
        }
        card.classList.remove('hidden');
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/convert`);
        if (!this.activeServer || this.activeServer.name !== srv.name) return;
        if (!res.ok) {
            document.getElementById('convert-body').innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`;
            return;
        }
        this.renderConvert(await res.json());
    },

    renderConvert(info) {
        const body = document.getElementById('convert-body');
        const roll = document.getElementById('rollback-content');
        if (!body) return;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const when = t => t ? esc(new Date(t * 1000).toLocaleString()) : '';
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const isAdmin = this.isAdmin();
        const job = info.job;
        const running = job && job.state === 'running';
        const icon = { done: '✓', running: '⏳', failed: '✕', waiting: '○', skipped: '–' };
        const tone = { done: 'text-green-600 dark:text-green-500', running: 'text-theme font-bold', failed: 'text-red-500 font-bold', waiting: 'text-gray-500 dark:text-gray-400', skipped: 'text-gray-400' };
        const verb = { convert: 'Changing', undo: 'Undoing the change', rollback: 'Rolling back the update' };
        let jobBox = '';
        if (running) {
            jobBox = `<div class="mt-3 border border-gray-200 dark:border-gray-700 rounded p-3">
                <p class="text-sm font-bold text-gray-900 dark:text-white mb-1">${esc(verb[job.action] || 'Working')}: ${esc(job.from.name || this.typeName(job.from))} → ${esc(this.typeName(job.to))}</p>
                <ul class="text-sm space-y-1">${job.steps.map(s => `<li class="${tone[s.state] || ''}">${icon[s.state] || ''} ${esc(s.label)}</li>`).join('')}</ul>
                <p class="${note} mt-2">Leave this page if you like; it carries on. If the server doesn't start within ${Math.round(info.start_wait / 60)} minutes, everything is put back.</p></div>`;
        } else if (job && job.state === 'failed') {
            const why = job.why || {};
            jobBox = `<div class="mt-3 border border-red-300 dark:border-red-800 bg-red-50 dark:bg-gray-900 rounded p-3">
                <p class="text-sm font-bold text-red-600 dark:text-red-400">${job.action === 'convert' ? `Changing to ${esc(this.typeName(job.to))} didn't work` : 'Putting the old server back didn\'t work'} (${when(job.finished)})</p>
                <p class="text-sm text-gray-700 dark:text-gray-300 mt-1">${esc(job.error)}</p>
                ${(why.causes || []).map(c => `<p class="text-sm text-gray-700 dark:text-gray-300 mt-2"><b>${esc(c.title)}.</b> ${esc(c.text)} ${esc(c.fix)}</p>`).join('')}
                ${(why.lines || []).length ? `<details class="mt-2"><summary class="${note} cursor-pointer">What the server's log said</summary><pre class="text-xs whitespace-pre-wrap break-all text-gray-700 dark:text-gray-300 mt-1">${why.lines.map(esc).join('\n')}</pre></details>` : ''}</div>`;
        } else if (job && job.state === 'done' && (job.notes || []).length) {
            jobBox = `<div class="mt-3 ${note}">${job.notes.map(esc).join('<br>')}</div>`;
        }
        const u = info.undo;
        let undoBox = '';
        if (u && u.kind === 'convert' && !running) {
            undoBox = `<div class="mt-3 border-t border-gray-200 dark:border-gray-700 pt-3">
                <p class="text-sm text-gray-700 dark:text-gray-300">Changed from <b>${esc(u.from.name)}</b> to <b>${esc(u.to.name)}</b> on ${when(u.at)} by ${esc(u.by)}.</p>
                ${u.available
                    ? (isAdmin ? `<button onclick="ServerApp.undoConvert('convert')" class="mt-2 bg-yellow-600 hover:bg-yellow-700 text-white px-4 py-2 rounded font-bold text-sm">Undo type change</button>` : '')
                      + `<p class="${note} mt-2">Undo puts ${esc(u.from.name)} and the world from before the change back ("Before type change" on the Backups tab). What was built since is saved as a "Before restore" backup, not kept in the world.</p>`
                    : `<p class="${note} mt-1">It can't be undone any more: ${esc(u.reason)}.</p>`}</div>`;
        }
        const types = info.types.map(t => `<button onclick="ServerApp.previewConvert(${this.jsArg(t.id)})" class="bg-theme hover-bg-theme text-white px-4 py-2 rounded font-bold text-sm">Change to ${esc(t.name)}…</button>`).join('');
        body.innerHTML = `
            <p class="text-sm text-gray-600 dark:text-gray-300">Runs <b>${esc(info.current.name)}</b>. Change it to another type and keep the world, settings, players and schedules: Paper or Purpur for plugins; Fabric, Quilt, NeoForge or Forge for mods; Vanilla for neither.</p>
            ${running ? '' : isAdmin
                ? `<div class="flex flex-wrap gap-2 mt-3">${types}</div>
                   <p class="${note} mt-2">You see what will happen before anything changes. A backup is always taken first, and the old type comes back by itself if the new one doesn't start.</p>`
                : `<p class="${note} mt-2">Only an admin can change a server's type.</p>`}
            ${jobBox}${undoBox}`;
        if (roll) {
            roll.innerHTML = (u && u.kind === 'update' && !running) ? `
                <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-4 shadow-sm">
                    <p class="text-sm text-gray-700 dark:text-gray-300">Last update: <b>${esc(u.from.name)}</b> → <b>${esc(u.to.name)}</b> on ${when(u.at)} by ${esc(u.by)}.</p>
                    ${u.available
                        ? (isAdmin ? `<button onclick="ServerApp.undoConvert('update')" class="mt-2 bg-yellow-600 hover:bg-yellow-700 text-white px-4 py-2 rounded font-bold text-sm">Roll back the last update</button>` : '')
                          + `<p class="${note} mt-2">Puts ${esc(u.from.name)} and the world from before the update back ("Before update" on the Backups tab). A newer world can't be opened by an older version, so what was built since is saved as a "Before restore" backup, not kept in the world.</p>`
                        : `<p class="${note} mt-1">It can't be rolled back: ${esc(u.reason)}.</p>`}
                </div>` : '';
        }
        clearTimeout(this.convertTimer);
        if (running) {
            const name = info.server;
            this.convertTimer = setTimeout(async () => {
                if (!this.activeServer || this.activeServer.name !== name) return;
                const r = await api(`/api/servers/${encodeURIComponent(name)}/convert`);
                if (!r.ok || !this.activeServer || this.activeServer.name !== name) return;
                const next = await r.json();
                if (!next.job || next.job.state !== 'running') {
                    await this.loadServers();
                    this.loadUpdateOptions();
                    this.loadAutoUpdate();
                    this.loadJavaChoice();
                }
                if (document.getElementById('convert-body')) this.renderConvert(next);
            }, 2000);
        }
    },

    typeName(t) {
        const names = ServerApp.LOADER_NAMES;
        return t ? `${names[t.loader] || t.loader || ''} ${t.minecraft || ''}`.trim() : '';
    },

    // The preview of a type change: nothing changes until the button at the bottom is pressed
    async previewConvert(to, minecraft) {
        const srv = this.activeServer;
        if (!srv) return;
        const modal = document.getElementById('modal-overlay');
        const content = document.getElementById('modal-content');
        const esc = t => this.escapeHtml(String(t ?? ''));
        const names = ServerApp.LOADER_NAMES;
        const cancel = `<button onclick="ServerApp.closeModal()" class="flex-1 px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Cancel</button>`;
        content.innerHTML = `<h3 class="text-xl font-bold mb-3 text-gray-900 dark:text-white">Change ${esc(srv.name)} to ${esc(names[to] || to)}</h3>
            <p class="text-sm text-gray-500 dark:text-gray-400">Checking what would change…</p><div class="flex gap-2 mt-4">${cancel}</div>`;
        modal.classList.remove('hidden');
        const q = `to=${encodeURIComponent(to)}` + (minecraft ? `&minecraft=${encodeURIComponent(minecraft)}` : '');
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/convert?${q}`);
        if (!this.activeServer || this.activeServer.name !== srv.name) return;
        if (!res.ok) {
            content.innerHTML = `<h3 class="text-xl font-bold mb-3 text-gray-900 dark:text-white">Change ${esc(srv.name)} to ${esc(names[to] || to)}</h3>
                <p class="text-sm text-red-500">${esc(await this.apiError(res))}</p><div class="flex gap-2 mt-4">${cancel}</div>`;
            return;
        }
        const p = await res.json();
        this.convertPlan = p;
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const row = (title, html) => `<div class="border-t border-gray-200 dark:border-gray-700 py-3"><p class="text-sm font-bold text-gray-900 dark:text-white mb-1">${title}</p>${html}</div>`;
        const text = t => `<p class="text-sm text-gray-700 dark:text-gray-300">${t}</p>`;
        const versions = p.versions.includes(p.to.minecraft) ? p.versions : [p.to.minecraft, ...p.versions];
        const versionSelect = `<select id="convert-version" onchange="ServerApp.previewConvert(${this.jsArg(to)}, this.value)" class="bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-sm text-gray-900 dark:text-white">
            ${versions.map(v => `<option value="${esc(v)}" ${v === p.to.minecraft ? 'selected' : ''}>${esc(v)}${v === p.from.minecraft ? ' (same as now)' : ''}</option>`).join('')}</select>`;
        const java = p.java ? (p.java.installed
            ? `Runs on Java ${esc(p.java.used)}, which is installed.`
            : `Needs Java ${esc(p.java.required)}, which isn't installed yet. You're asked to install it when you press the button.`) : '';
        const software = text(`${esc(p.from.name)} ${esc(p.from.minecraft)} → <b>${esc(p.to.name)} ${esc(p.to.minecraft)}</b>${p.to.build && to !== 'fabric' ? ` (build ${esc(p.to.build)})` : ''}. ${java}`)
            + `<label class="flex flex-wrap items-center gap-2 text-sm text-gray-700 dark:text-gray-300 mt-2">Minecraft version ${versionSelect}</label>
               <p class="${note} mt-1">Only the same version or newer: a world can't go back to an older one.</p>`;
        const moves = p.world.moves.map(m => `<li><code>${esc(m.from)}</code> → <code>${esc(m.to)}</code></li>`).join('');
        const world = text(esc(p.world.note)) + (moves ? `<ul class="text-xs text-gray-600 dark:text-gray-400 mt-1 list-disc ml-5">${moves}</ul>` : '');
        const a = p.addons;
        let addons = '';
        if (a.action === 'off') {
            const eq = a.items.filter(i => i.equivalent && i.enabled);
            const n = a.items.length;
            const cant = to === 'vanilla' ? 'Vanilla loads neither mods nor plugins' : `${esc(p.to.name)} can't load ${esc(p.from.name)} ${esc(a.noun)}s`;
            addons = text(`${cant}, so the <code>${esc(a.folder)}</code> folder (${n} ${esc(a.noun)}${n === 1 ? '' : 's'}) is renamed <code>${esc(a.folder)}.off</code> and kept for switching back.`)
                + (eq.length ? `<p class="text-sm text-gray-700 dark:text-gray-300 mt-2">These also have a ${esc(p.to.name)} build. Install it now:</p>
                    <div class="mt-1 space-y-1">${eq.map(i => `<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300"><input type="checkbox" name="convert-install" value="${esc(i.equivalent.project)}" checked> ${esc(i.equivalent.title || i.name)}</label>`).join('')}</div>
                    <p class="${note} mt-1">Their settings and saved data aren't carried over: a ${esc(a.noun)} and its ${esc(p.to.name)} build keep them differently.${to === 'fabric' ? ' Fabric API, which most mods need, is installed with them.' : ''}</p>` : '')
                + (to !== 'vanilla' && n > eq.length ? `<p class="${note} mt-1">The others have no ${esc(p.to.name)} build on Modrinth${n - eq.length === n ? '' : ' (or aren\'t from Modrinth)'}.</p>` : '');
        } else if (a.action === 'keep') {
            addons = text(esc(a.note));
            a.note = null;
        } else {
            addons = text(p.from.loader === 'vanilla' ? 'Vanilla has none to carry over.' : `No ${esc(a.noun || 'add-on')}s are installed.`);
        }
        if (a.restore) addons += `<p class="text-sm text-gray-700 dark:text-gray-300 mt-2"><code>${esc(a.restore)}.off</code> from before comes back as <code>${esc(a.restore)}</code>.</p>`;
        if (a.note) addons += `<p class="${note} mt-1">${esc(a.note)}</p>`;
        if (p.suggest && to !== 'vanilla') addons += `<p class="${note} mt-1">Afterwards, the Mods tab offers the ${esc(p.suggest)} bundle for ${esc(p.to.name)}.</p>`;
        const c = p.content;
        const danger = p.confirm_name ? `<div class="border border-red-300 dark:border-red-800 bg-red-50 dark:bg-gray-900 rounded p-3 my-3">
            <p class="text-sm font-bold text-red-600 dark:text-red-400">This world uses things that mods added</p>
            <p class="text-sm text-gray-700 dark:text-gray-300 mt-1">Without these mods, their blocks, items and mobs disappear from the world when ${esc(p.to.name)} opens it${c.dimensions.length ? `, and their dimensions (${c.dimensions.map(esc).join(', ')}) can't be reached` : ''}:</p>
            <ul class="text-sm text-gray-700 dark:text-gray-300 list-disc ml-5 mt-1">${c.mods.map(m => `<li><b>${esc(m.name)}</b> <span class="${note}">adds ${esc(m.adds.join(', '))}</span></li>`).join('')}</ul>
            <p class="text-sm text-gray-700 dark:text-gray-300 mt-2">Undo brings them back with the world from before. To go ahead, type the server's name (<b>${esc(p.server)}</b>):</p>
            <input id="convert-confirm" type="text" autocomplete="off" oninput="ServerApp.checkConvertConfirm()" class="mt-1 w-full bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded p-2 text-gray-900 dark:text-white"></div>` : '';
        const mb = n => `${Math.max(1, Math.round(n / 1048576)).toLocaleString()} MB`;
        const safety = text(`A <b>Before type change</b> backup is always taken first (about ${mb(p.backup.needed)}${p.backup.free != null ? `; ${mb(p.backup.free)} free` : ''}). ${p.running ? 'The server stops for the change, then starts' : 'The server is started'} on ${esc(p.to.name)} to check it${p.running ? '' : ', and stopped again'}. If it doesn't start, ${esc(p.from.name)} and the world are put back by themselves.`);
        const blockers = p.blockers.map(b => `<p class="text-sm text-red-600 dark:text-red-400 mt-1">✕ ${esc(b)}</p>`).join('');
        const warnings = p.warnings.map(w => `<p class="text-sm text-yellow-700 dark:text-yellow-500 mt-1">⚠ ${esc(w)}</p>`).join('');
        content.innerHTML = `
            <h3 class="text-xl font-bold mb-1 text-gray-900 dark:text-white">Change ${esc(p.server)} to ${esc(p.to.name)}</h3>
            <p class="${note} mb-3">Nothing changes until you press the button. Port, settings, players, whitelist, backups and restart schedules stay as they are.</p>
            ${row('Server software', software)}
            ${row('World', world)}
            ${row(p.from.loader === 'paper' ? 'Plugins' : 'Mods and plugins', addons)}
            ${row('Safety', safety)}
            ${danger}${warnings}${blockers}
            <div class="flex gap-2 mt-4">${cancel}
                <button id="convert-go" onclick="ServerApp.startConvert(this)" ${p.ok ? '' : 'disabled'} class="flex-1 px-4 py-2 rounded font-bold text-white ${p.ok ? 'bg-theme hover-bg-theme' : 'bg-gray-400 cursor-not-allowed'}">Change to ${esc(p.to.name)}</button></div>`;
        this.checkConvertConfirm();
    },

    checkConvertConfirm() {
        const p = this.convertPlan, go = document.getElementById('convert-go'), box = document.getElementById('convert-confirm');
        if (!p || !go || !p.ok || !p.confirm_name) return;
        const ok = box && box.value.trim() === p.server;
        go.disabled = !ok;
        go.className = `flex-1 px-4 py-2 rounded font-bold text-white ${ok ? 'bg-red-600 hover:bg-red-700' : 'bg-gray-400 cursor-not-allowed'}`;
    },

    async startConvert(button) {
        const p = this.convertPlan;
        if (!p || !this.activeServer || this.activeServer.name !== p.server) return;
        const install = [...document.querySelectorAll('input[name="convert-install"]:checked')].map(e => e.value);
        const confirmBox = document.getElementById('convert-confirm');
        button.disabled = true;
        const send = () => api(`/api/servers/${encodeURIComponent(p.server)}/convert`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ to: p.to.loader, minecraft: p.to.minecraft, confirm: confirmBox ? confirmBox.value.trim() : null, install })
        });
        const res = await this.withJava(await send(), send);
        if (!res.ok) {
            button.disabled = false;
            return alert(`Not changed: ${await this.apiError(res)}`);
        }
        this.closeModal();
        this.loadConvert();
    },

    async undoConvert(kind) {
        const srv = this.activeServer;
        if (!srv) return;
        const sure = kind === 'update'
            ? `Roll back ${srv.name}'s last update? The server stops, the old version and the world from before the update are put back, and it starts again. What was built since the update is saved as a "Before restore" backup, but isn't in the world any more.`
            : `Undo ${srv.name}'s type change? The server stops, the old type and the world from before the change are put back, and it starts again. What was built since the change is saved as a "Before restore" backup, but isn't in the world any more.`;
        if (!await rpConfirm(sure)) return;
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/${kind === 'update' ? 'update/rollback' : 'convert/undo'}`, { method: 'POST' });
        if (!res.ok) return alert(`Not done: ${await this.apiError(res)}`);
        this.loadConvert();
    },

    // "⬆ 1.26.10.4" next to a server's version when the update check found a newer one (1.16.12)
    updateBadge(srv) {
        if (!srv || !srv.update) return '';
        return ` <span class="text-theme font-bold whitespace-nowrap" title="Update available: ${this.escapeHtml(String(srv.update.label))}">⬆ ${this.escapeHtml(String(srv.update.latest))}</span>`;
    },

    // Maintenance tab: the update check for this server and Bedrock's Update automatically
    async loadAutoUpdate() {
        const box = document.getElementById('autoupdate-content');
        if (!box || !this.activeServer) return;
        const name = this.activeServer.name;
        const res = await api(`/api/servers/${encodeURIComponent(name)}/updates`);
        if (!this.activeServer || this.activeServer.name !== name) return;
        if (!res.ok) {
            box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`;
            return;
        }
        this.renderAutoUpdate(await res.json());
    },

    renderAutoUpdate(info) {
        const box = document.getElementById('autoupdate-content');
        if (!box) return;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const when = t => t ? esc(new Date(t * 1000).toLocaleString()) : '';
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const found = info.update
            ? `<p class="text-sm font-bold text-theme">⬆ Update available: ${esc(info.update.label)}</p>
               <p class="${note}">This server runs ${esc(info.current || 'an unknown version')}. ${info.edition === 'java' ? 'Choose the version above and press Check & Update.' : 'Press Check & Update above, or let it update itself.'}</p>`
            : info.error
                ? `<p class="text-sm text-yellow-600 dark:text-yellow-500">Couldn't check for updates: ${esc(info.error)}</p>`
                : `<p class="text-sm text-gray-600 dark:text-gray-300">${info.checked ? '✓ Runs the newest version' : 'Not checked yet'}${info.current ? ` (${esc(info.current)})` : ''}.</p>`;
        const last = info.last;
        const lastLine = last ? (last.ok
            ? `<p class="${note}">Last update: ${when(last.at)}, ${esc(last.from || '?')} → ${esc(last.to)} (${esc(last.by || '')}).</p>`
            : `<p class="text-xs text-red-500 mt-1">Updating to ${esc(last.to)} failed ${when(last.at)}: ${esc(last.error)}.${last.rolled_back ? ` It was put back on ${esc(last.from || 'the old version')}.` : ''}</p>`) : '';
        const auto = info.edition === 'bedrock' ? (info.supported ? `
            <label class="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300 mt-3">
                <input type="checkbox" id="autoupdate-enabled" class="mt-1" ${info.auto ? 'checked' : ''} onchange="ServerApp.saveAutoUpdate(this)">
                <span><b>Update automatically</b><span class="block ${note}">Bedrock players' apps update themselves and then can't join an older server. When a new release is out, players are warned in game, ${esc(info.warn_minutes)} minutes later the server stops, is backed up ("Before update"), updated and started. If the new version doesn't start, the old one and its world are put back.</span></span>
            </label>` : `<p class="${note} mt-2">Bedrock servers can't run on this machine's processor, so they can't be updated here.</p>`)
            : `<p class="${note} mt-2">Java servers are never updated automatically: a new version can break mods and plugins. You get an alert here, on the dashboard and by webhook instead.</p>`;
        box.innerHTML = `
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-5 max-w-xl shadow-sm">
                ${found}
                ${lastLine}
                ${auto}
                <div class="flex flex-wrap items-center gap-3 mt-3">
                    <button onclick="ServerApp.checkUpdatesNow(this)" class="bg-gray-500 hover:bg-gray-600 text-white px-3 py-2 rounded font-bold text-sm">Check now</button>
                    <span class="${note}">${info.checked ? `Checked ${when(info.checked)}` : ''}${info.next_check ? ` · next check ${when(info.next_check)}` : ''}</span>
                </div>
            </div>`;
    },

    async saveAutoUpdate(input) {
        input.disabled = true;
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/updates`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ enabled: input.checked })
        });
        input.disabled = false;
        if (!res.ok) {
            input.checked = !input.checked;
            return alert(`Couldn't change automatic updates: ${await this.apiError(res)}`);
        }
        this.renderAutoUpdate(await res.json());
    },

    async checkUpdatesNow(button) {
        button.disabled = true;
        button.innerText = 'Checking…';
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/updates/check`, { method: 'POST' });
        button.disabled = false;
        button.innerText = 'Check now';
        if (!res.ok) return alert(`Couldn't check for updates: ${await this.apiError(res)}`);
        this.renderAutoUpdate(await res.json());
        this.loadServers();
    },

    // --- Backups tab: schedule, list, back up now, download, restore, delete ---
    backupInfo: null,

    formatSize(bytes) {
        if (bytes >= 1073741824) return (bytes / 1073741824).toFixed(1) + ' GB';
        if (bytes >= 1048576) return (bytes / 1048576).toFixed(1) + ' MB';
        return Math.max(1, Math.round(bytes / 1024)) + ' KB';
    },

    async loadBackups() {
        if (!this.activeServer) return;
        const name = this.activeServer.name;
        const res = await api(`/api/servers/${encodeURIComponent(name)}/backups`);
        if (!this.activeServer || this.activeServer.name !== name) return;   // switched server meanwhile
        const box = document.getElementById('backups-content');
        if (!res.ok) {
            box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`;
            return;
        }
        this.backupInfo = await res.json();
        this.backupCopies = null;
        this.backupCopiesAll = null;
        this.renderBackups();
        this.loadBackupCopies();
        this.loadOffsite();
    },

    // --- 1.16.8: copies of a server's backups on another cluster member (set on the master) ---
    backupMember() {
        return (this.activeServer && this.activeServer.node) || 'local';
    },

    async loadBackupCopies() {
        const role = this.currentUser && this.currentUser.cluster ? this.currentUser.cluster.role : 'standalone';
        const box = document.getElementById('backup-copies-box');
        if (!box || !this.activeServer) return;
        const card = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-5 shadow-sm';
        if (role === 'node') {
            box.className = card;
            box.innerHTML = `<p class="text-xs text-gray-500 dark:text-gray-400">A copy of these backups on another cluster member is set on the cluster's master, on this server's Backups tab there.</p>`;
            return;
        }
        if (role !== 'master') return;
        const name = this.activeServer.name;
        const res = await fetch(`/api/cluster/backup-copies/${encodeURIComponent(this.backupMember())}/${encodeURIComponent(name)}`);
        if (!this.activeServer || this.activeServer.name !== name) return;
        box.className = card;
        if (!res.ok) {
            box.innerHTML = `<p class="text-sm text-red-500">Backup copies: ${this.escapeHtml(await this.apiError(res))}</p>`;
            return;
        }
        this.backupCopies = await res.json();
        this.renderBackupCopies();
    },

    copyRows(list, actions) {
        const esc = t => this.escapeHtml(String(t ?? ''));
        const kindLabel = { scheduled: 'Scheduled', manual: 'Manual', 'pre-restore': 'Before restore', 'pre-change': 'Before mod changes', 'pre-update': 'Before update', 'pre-convert': 'Before type change' };
        return list.map(c => `
            <tr class="border-t border-gray-200 dark:border-gray-700">
                <td class="rp-card-head py-2 pr-3 whitespace-nowrap">${esc(new Date(c.created * 1000).toLocaleString())}</td>
                <td class="py-2 pr-3" data-label="Type">${esc(kindLabel[c.kind] || c.kind)}</td>
                <td class="py-2 pr-3" data-label="Server">${esc(c.server)}${c.panel_name ? ` <span class="text-xs text-gray-500 dark:text-gray-400">from ${esc(c.panel_name)}</span>` : ''}</td>
                <td class="py-2 pr-3" data-label="Kept on">${esc(c.holder_name)}</td>
                <td class="py-2 pr-3 text-right whitespace-nowrap" data-label="Size">${esc(this.formatSize(c.size))}</td>
                <td class="rp-card-actions py-2 text-right whitespace-nowrap">${actions(c)}</td>
            </tr>`).join('');
    },

    copyPath(c) {
        return [c.holder, c.panel, c.server, c.file].map(encodeURIComponent).join('/');
    },

    renderBackupCopies() {
        const box = document.getElementById('backup-copies-box');
        const v = this.backupCopies;
        if (!box || !v || !v.available) return;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const isAdmin = this.currentUser && this.currentUser.role === 'admin';
        const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
        const btn = 'px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
        const options = [`<option value="">Nowhere else (only this machine)</option>`]
            .concat(v.members.map(m => `<option value="${esc(m.id)}" ${m.id === v.to ? 'selected' : ''}>${esc(m.name)}${m.id === 'local' ? ' (the master)' : ''}</option>`)).join('');
        let status = '';
        const st = v.status;
        if (v.to && st) {
            const when = new Date(st.at * 1000).toLocaleString();
            status = st.ok
                ? `<p class="text-xs text-gray-500 dark:text-gray-400">Last checked ${esc(when)}: every backup has its copy on ${esc(v.to_name)}${st.last_copied_at ? `; last copied ${esc(new Date(st.last_copied_at * 1000).toLocaleString())}` : ''}.</p>`
                : `<p class="text-xs text-red-500">Copying to ${esc(v.to_name)} failed (${esc(when)}): ${esc(st.error)}. The master tries again every few minutes.</p>`;
        } else if (v.to) {
            status = `<p class="text-xs text-gray-500 dark:text-gray-400">Copying to ${esc(v.to_name)} starts within a few minutes.</p>`;
        }
        const actions = c => `
            <a href="/api/cluster/backup-copies/file/${this.copyPath(c)}" class="${btn}" title="Download">⬇</a>
            ${isAdmin ? `<button onclick="ServerApp.putCopyInto(${this.jsArg(c.holder)}, ${this.jsArg(c.panel)}, ${this.jsArg(c.server)}, ${this.jsArg(c.file)})" class="px-2 py-1 rounded bg-yellow-600 hover:bg-yellow-700 text-white" title="Copy it into this server's backups, to restore from there">Put back</button>
            <button onclick="ServerApp.deleteCopy(${this.jsArg(c.holder)}, ${this.jsArg(c.panel)}, ${this.jsArg(c.server)}, ${this.jsArg(c.file)})" class="${btn} hover:bg-red-700 hover:text-white" title="Delete this copy">🗑</button>` : ''}`;
        const head = `<thead><tr class="text-left text-xs text-gray-500 dark:text-gray-400"><th class="pb-1">Taken</th><th class="pb-1">Type</th><th class="pb-1">Server</th><th class="pb-1">Kept on</th><th class="pb-1 text-right">Size</th><th><span class="sr-only">Actions</span></th></tr></thead>`;
        const table = list => `<div class="overflow-x-auto -mx-3 sm:mx-0"><table class="rp-cards w-full text-sm text-gray-700 dark:text-gray-300">${head}<tbody>${this.copyRows(list, actions)}</tbody></table></div>`;
        const missing = (v.unreachable || []).length
            ? `<p class="text-xs text-yellow-600 dark:text-yellow-500 mt-2">Not answering, so their copies aren't listed: ${v.unreachable.map(m => esc(m.name)).join(', ')}.</p>` : '';
        const all = this.backupCopiesAll;
        const others = all ? all.copies.filter(c => !v.copies.some(x => x.holder === c.holder && x.panel === c.panel && x.file === c.file)) : null;
        box.innerHTML = `
            <div class="flex items-center justify-between mb-2">
                <p class="text-sm font-bold text-gray-900 dark:text-white">Copies on another cluster member</p>
                <p class="text-xs text-gray-500 dark:text-gray-400">${v.copies.length} · ${esc(this.formatSize(v.copies.reduce((a, c) => a + c.size, 0)))}</p>
            </div>
            <div class="flex flex-wrap items-center gap-2 mb-2">
                <label class="text-sm text-gray-700 dark:text-gray-300" for="backup-copy-to">Also keep a copy on</label>
                <select id="backup-copy-to" class="${field}" ${isAdmin ? '' : 'disabled'}>${options}</select>
                ${isAdmin ? `<button onclick="ServerApp.saveCopyTarget(this)" class="bg-theme hover-bg-theme text-white px-3 py-2 rounded font-bold text-sm">Save</button>` : ''}
            </div>
            <p class="text-xs text-gray-500 dark:text-gray-400 mb-2">A backup on the same disk doesn't survive losing the disk. After each scheduled or manual backup, the master copies it to that member within a few minutes and checks it arrived whole (SHA-256). Scheduled copies are kept to the same number as here; manual ones stay until you delete them. Copies stay there even if this machine is lost.</p>
            ${status}
            ${v.copies.length ? `<div class="mt-3">${table(v.copies)}</div>
                <p class="text-xs text-gray-500 dark:text-gray-400 mt-2"><b>Put back</b> copies a backup into this server's list above, where <b>Restore</b> brings its world back.</p>`
                : `<p class="text-sm text-gray-500 dark:text-gray-400 mt-2">No copies yet.</p>`}
            ${missing}
            ${isAdmin ? (others === null
                ? `<button onclick="ServerApp.loadAllCopies(this)" class="mt-3 text-sm underline text-theme">Use a copy of another server's backup…</button>`
                : `<div class="mt-4"><p class="text-sm font-bold text-gray-900 dark:text-white mb-1">Copies of other servers' backups</p>
                    <p class="text-xs text-gray-500 dark:text-gray-400 mb-2">For a server whose machine is gone: make a new server of the same edition and version here, then put one of its copies back into it and restore.</p>
                    ${others.length ? table(others) : `<p class="text-sm text-gray-500 dark:text-gray-400">There are no others.</p>`}</div>`) : ''}`;
    },

    async saveCopyTarget(button) {
        const to = document.getElementById('backup-copy-to').value || null;
        button.disabled = true;
        const res = await fetch(`/api/cluster/backup-copies/${encodeURIComponent(this.backupMember())}/${encodeURIComponent(this.activeServer.name)}`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ to })
        });
        button.disabled = false;
        if (!res.ok) return alert(`Couldn't save: ${await this.apiError(res)}`);
        this.backupCopies = await res.json();
        this.renderBackupCopies();
    },

    async loadAllCopies(button) {
        button.disabled = true;
        const res = await fetch('/api/cluster/backup-copies');
        if (!res.ok) { button.disabled = false; return alert(`Couldn't list the copies: ${await this.apiError(res)}`); }
        this.backupCopiesAll = await res.json();
        this.renderBackupCopies();
    },

    async putCopyInto(holder, panel, server, file) {
        const target = this.activeServer.name;
        if (!await rpConfirm(`Copy ${file} into ${target}'s backups?\n\nNothing is restored yet: afterwards, use Restore on it in the list of backups.`)) return;
        const res = await fetch(`/api/cluster/backup-copies/file/${this.copyPath({ holder, panel, server, file })}/into`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ member: this.backupMember(), server: target })
        });
        if (!res.ok) return alert(`Couldn't put it back: ${await this.apiError(res)}`);
        const r = await res.json();
        alert(r.existed ? `${target} already has this backup (${r.file}).` : `It's in ${target}'s backups now as ${r.file}. Use Restore on it to bring that world back.`);
        this.loadBackups();
    },

    async deleteCopy(holder, panel, server, file) {
        if (!await rpConfirm(`Delete the copy ${file}? This can't be undone.`)) return;
        const res = await fetch(`/api/cluster/backup-copies/file/${this.copyPath({ holder, panel, server, file })}`, { method: 'DELETE' });
        if (!res.ok) return alert(`Delete failed: ${await this.apiError(res)}`);
        this.loadBackupCopies();
    },

    // --- Files tab (admins): browse, edit text, upload, download, rename, delete ---
    filesPath: '',
    filesServer: null,
    filesData: null,
    fileEditor: null,     // {path, modified, dirty}

    filesUrl(suffix, params) {
        const q = new URLSearchParams(params || {}).toString();
        return apiUrl(`/api/servers/${encodeURIComponent(this.activeServer.name)}/files${suffix}${q ? '?' + q : ''}`);
    },

    joinPath(...parts) {
        return parts.filter(p => p).join('/');
    },

    async loadFiles(path) {
        const box = document.getElementById('files-content');
        if (!this.activeServer || !box) return;
        this.fileEditor = null;
        const res = await api(this.filesUrl('', { path: path || '' }));
        if (!res.ok) {
            const msg = await this.apiError(res);
            if (path) return this.loadFiles('');           // the folder went away: back to the top
            box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(msg)}</p>`;
            return;
        }
        this.filesData = await res.json();
        this.filesPath = this.filesData.path;
        this.filesServer = this.serverKey(this.activeServer);
        this.renderFiles();
        this.loadSftpInfo();
    },

    // --- 1.18: SFTP (core/sftp.py). The Files tab says how to connect with FileZilla or WinSCP.
    sftpInfo: null,

    async loadSftpInfo() {
        try {
            const res = await fetch('/api/sftp');
            this.sftpInfo = res.ok ? await res.json() : null;
        } catch (e) { this.sftpInfo = null; }
        const box = document.getElementById('files-sftp');
        if (box) box.innerHTML = this.sftpCardHtml();
    },

    sftpAddress() {
        const i = this.sftpInfo, srv = this.activeServer;
        if (!i || !srv || !i.account) return null;
        const host = window.location.hostname.includes(':') ? `[${window.location.hostname}]` : window.location.hostname;
        const user = `${i.account}.${srv.name}`;
        return { host: window.location.hostname, port: i.port, user, url: `sftp://${encodeURIComponent(user)}@${host}:${i.port}/` };
    },

    sftpCardHtml() {
        const i = this.sftpInfo, srv = this.activeServer;
        if (!i || !srv) return '';
        const esc = t => this.escapeHtml(String(t ?? ''));
        const box = 'mb-3 p-3 rounded border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 text-sm text-gray-700 dark:text-gray-300';
        const small = 'px-2 py-1 rounded text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
        if (srv.node) {
            return this.isAdmin() ? `<div class="${box}"><b class="text-gray-900 dark:text-white">SFTP</b> for this server comes from ${esc(srv.nodeName)}'s own panel: turn it on there (Panel Settings → SFTP) and sign in with an account of that panel.</div>` : '';
        }
        if (!i.enabled || !i.running) {
            if (!this.isAdmin()) return '';
            return `<div class="${box}"><b class="text-gray-900 dark:text-white">SFTP</b> ${i.enabled ? 'is on but its service isn\'t running.' : 'is off.'} To move files with FileZilla or WinSCP, turn it on under <button onclick="ServerApp.openPanelSettings('sftp')" class="underline text-theme">Panel Settings → SFTP</button>.</div>`;
        }
        const a = this.sftpAddress();
        if (!a) return '';
        const row = (label, value) => `<span class="whitespace-nowrap">${label} <span class="font-mono text-gray-900 dark:text-white select-all">${esc(value)}</span></span>`;
        return `<div class="${box}">
            <div class="flex flex-wrap items-center gap-x-4 gap-y-1">
                <b class="text-gray-900 dark:text-white">SFTP</b>
                ${row('Host', a.host)} ${row('Port', a.port)} ${row('Username', a.user)}
                <span class="flex gap-2 ml-auto">
                    <button onclick="ServerApp.copySftp(this)" class="${small}">Copy</button>
                    <a href="${esc(a.url)}" class="${small}" title="Opens FileZilla, WinSCP or another SFTP program">Open</a>
                </span>
            </div>
            <p class="text-xs text-gray-500 dark:text-gray-400 mt-1">${i.two_factor
                ? 'Your account has two-factor sign-in, so SFTP needs an SSH key: add one under 👤 Account → SSH keys.'
                : 'Password: your panel password, or an SSH key from 👤 Account → SSH keys.'}${i.host_key ? ` Host key: <span class="font-mono break-all">${esc(i.host_key)}</span>` : ''}</p>
        </div>`;
    },

    async copySftp(button) {
        const a = this.sftpAddress();
        if (!a) return;
        const done = () => { const t = button.innerText; button.innerText = 'Copied'; setTimeout(() => { button.innerText = t; }, 1500); };
        if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(a.url).then(done).catch(async () => await rpPrompt('Copy the address:', a.url));
        else await rpPrompt('Copy the address:', a.url);
    },

    filesNotice: null,

    renderFiles() {
        const d = this.filesData;
        const notice = this.filesNotice;
        this.filesNotice = null;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const attr = t => esc(t).replace(/'/g, '&#39;');
        const card = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded shadow-sm';
        const btn = 'px-3 py-1.5 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
        const small = 'px-2 py-1 rounded text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';

        const parts = d.path ? d.path.split('/') : [];
        let crumbs = `<button onclick="ServerApp.loadFiles('')" class="text-theme hover:underline">${esc(this.activeServer.name)}</button>`;
        parts.forEach((p, i) => {
            const to = parts.slice(0, i + 1).join('/');
            crumbs += ` <span class="text-gray-400">/</span> <button onclick="ServerApp.loadFiles('${attr(to)}')" class="text-theme hover:underline">${esc(p)}</button>`;
        });

        const rows = d.entries.map(e => {
            const full = this.joinPath(d.path, e.name);
            const icon = { dir: '📁', file: '📄', link: '🔗', other: '❔' }[e.type];
            let name;
            if (e.type === 'dir') name = `<button onclick="ServerApp.loadFiles('${attr(full)}')" class="text-theme hover:underline text-left">${esc(e.name)}</button>`;
            else if (e.editable) name = `<button onclick="ServerApp.openFileEditor('${attr(full)}')" class="hover:underline text-left text-gray-900 dark:text-gray-200">${esc(e.name)}</button>`;
            else name = `<span class="text-gray-900 dark:text-gray-200">${esc(e.name)}</span>`;
            if (e.type === 'link') name += ` <span class="text-xs text-gray-500">→ ${esc(e.target || '?')} (not followed)</span>`;
            const actions = [
                e.editable ? `<button onclick="ServerApp.openFileEditor('${attr(full)}')" class="${small}">Edit</button>` : '',
                e.type === 'file' ? `<a href="${this.filesUrl('/download', { path: full })}" class="${small}">Download</a>` : '',
                e.type !== 'other' ? `<button onclick="ServerApp.renameFile('${attr(full)}')" class="${small}">Rename</button>` : '',
                `<button onclick="ServerApp.deleteFile('${attr(full)}', '${e.type}')" class="px-2 py-1 rounded text-xs bg-red-600 hover:bg-red-700 text-white">Delete</button>`,
            ].join(' ');
            return `<tr class="border-t border-gray-200 dark:border-gray-700">
                <td class="rp-card-icon py-1.5 pl-3 pr-2 w-6">${icon}</td>
                <td class="rp-card-head py-1.5 pr-3 break-all">${name}</td>
                <td class="py-1.5 pr-3 text-right whitespace-nowrap text-gray-500 dark:text-gray-400" ${e.size === null ? '' : 'data-label="Size"'}>${e.size === null ? '' : esc(this.formatSize(e.size))}</td>
                <td class="py-1.5 pr-3 whitespace-nowrap text-gray-500 dark:text-gray-400" data-label="Changed">${esc(new Date(e.modified * 1000).toLocaleString())}</td>
                <td class="rp-card-actions py-1.5 pr-3 text-right whitespace-nowrap">${actions}</td>
            </tr>`;
        }).join('');

        document.getElementById('files-content').innerHTML = `
            <div id="files-sftp">${this.sftpCardHtml()}</div>
            <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
                <div class="text-sm font-mono break-all">${crumbs}</div>
                <div class="flex flex-wrap gap-2">
                    ${d.path ? `<button onclick="ServerApp.loadFiles('${attr(parts.slice(0, -1).join('/'))}')" class="${btn}">⬆ Up</button>` : ''}
                    <button onclick="ServerApp.newFolder()" class="${btn}">New folder</button>
                    <button onclick="ServerApp.newTextFile()" class="${btn}">New file</button>
                    <button onclick="document.getElementById('files-upload').click()" class="px-3 py-1.5 rounded text-sm bg-theme hover-bg-theme text-white">Upload</button>
                    <input type="file" id="files-upload" multiple class="hidden" onchange="ServerApp.uploadFiles(this.files)">
                </div>
            </div>
            <div id="files-status" class="space-y-2 mb-2"></div>
            ${(notice || []).length ? `<div class="${card} p-3 mb-2 text-sm space-y-1 text-gray-800 dark:text-gray-200">${notice.map(m => `<p>${esc(m)}</p>`).join('')}<p class="text-xs text-gray-500 dark:text-gray-400">Restart the server to load them.</p></div>` : ''}
            <p class="text-xs text-gray-500 dark:text-gray-400 mb-2">Drop files anywhere on this tab to upload them here.${this.addonKind(this.activeServer) ? ` Mods, plugins and add-ons dropped at the top are checked and put in the right folder.` : ''}</p>
            <div class="${card} overflow-x-auto">
                <table class="rp-cards w-full text-sm">
                    <tbody>${rows || '<tr><td class="p-3 text-gray-500">This folder is empty.</td></tr>'}</tbody>
                </table>
            </div>
            ${d.truncated ? '<p class="text-xs text-yellow-600 mt-2">Only the first 5000 entries are shown.</p>' : ''}
            <p class="text-xs text-gray-500 dark:text-gray-400 mt-2">Text files up to ${esc(this.formatSize(d.max_text))} can be edited here; anything else, download and upload. Symlinks are listed but never followed. Most changes apply when the server restarts.</p>`;
    },

    async openFileEditor(path, isNew) {
        let data = { path, content: '', modified: null };
        if (!isNew) {
            const res = await api(this.filesUrl('/text', { path }));
            if (!res.ok) return alert(`Can't open ${path}: ${await this.apiError(res)}`);
            data = await res.json();
        }
        // A text box turns Windows line endings (CRLF) into LF; remember them so Save writes them back
        // (Bedrock's server.properties and many plugin files use them).
        const lf = (data.content.match(/\n/g) || []).length, crlf = (data.content.match(/\r\n/g) || []).length;
        this.fileEditor = { path, modified: data.modified, dirty: false, mode: 'raw', crlf: crlf > 0 && crlf * 2 >= lf };
        const esc = t => this.escapeHtml(String(t ?? ''));
        const tab = 'px-3 py-1 text-sm rounded text-gray-600 dark:text-gray-400';
        document.getElementById('files-content').innerHTML = `
            <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
                <div class="text-sm font-mono break-all text-gray-900 dark:text-gray-200">${esc(this.activeServer.name)}/${esc(path)}${isNew ? ' <span class="text-xs text-gray-500">(new)</span>' : ''}</div>
                <div class="flex gap-2">
                    <span id="file-editor-status" class="text-xs text-gray-500 dark:text-gray-400 self-center"></span>
                    <button onclick="ServerApp.saveFileEditor()" class="px-3 py-1.5 rounded text-sm bg-green-600 hover:bg-green-700 text-white">Save</button>
                    <button onclick="ServerApp.closeFileEditor()" class="px-3 py-1.5 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Close</button>
                </div>
            </div>
            <div id="file-editor-modes" class="hidden rp-tabs flex gap-2 mb-3 bg-gray-200 dark:bg-gray-800 p-1 rounded w-max max-w-full border border-gray-300 dark:border-gray-700">
                <button onclick="ServerApp.setFileEditorMode('visual')" id="file-mode-visual" class="${tab}">Visual Editor</button>
                <button onclick="ServerApp.setFileEditorMode('raw')" id="file-mode-raw" class="${tab}">Raw Text</button>
            </div>
            <div id="file-visual" class="hidden">
                <div class="flex items-center gap-3 mb-4">
                    <input type="search" id="file-prop-search" placeholder="Filter settings (e.g. port, rcon)..." autocomplete="off"
                           oninput="ServerApp.filterFileProps()" onkeydown="if (event.key === 'Escape') { this.value = ''; ServerApp.filterFileProps(); }"
                           class="flex-1 min-w-0 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white">
                    <span id="file-prop-count" class="text-sm text-gray-500 dark:text-gray-400 whitespace-nowrap"></span>
                </div>
                <p id="file-prop-empty" class="hidden text-sm text-gray-500 dark:text-gray-400 italic mb-4">No settings match your search.</p>
                <div id="file-props" class="grid grid-cols-1 xl:grid-cols-2 gap-4 pb-4"></div>
                <p class="text-xs text-gray-500 dark:text-gray-400 pb-4">Comments, blank lines and the order of the file are kept. To add or remove a setting, or to edit a comment, use <b>Raw Text</b>.</p>
            </div>
            <textarea id="file-editor" spellcheck="false" class="w-full min-h-[400px] font-mono text-sm bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-3 text-gray-900 dark:text-gray-200 outline-none" style="height: 65vh; tab-size: 4;"></textarea>`;
        const ta = document.getElementById('file-editor');
        ta.value = data.content;
        ta.addEventListener('input', () => this.fileEditorChanged());
        // After typing in Raw Text, offer (or stop offering) the Visual Editor for what the file is now
        ta.addEventListener('change', () => this.offerFileVisual());
        const saveKey = e => {
            if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); this.saveFileEditor(); }
        };
        ta.addEventListener('keydown', saveKey);
        const visual = document.getElementById('file-visual');
        visual.addEventListener('keydown', saveKey);
        // A change in the form is written straight into the text, so both views always agree
        const fromForm = e => {
            const input = e.target.closest('.file-prop-input');
            if (!input) return;
            const before = ta.value;
            ta.value = PropFile.setValue(before, +input.dataset.line, input.value, this.fileEditor.path);
            if (ta.value !== before) this.fileEditorChanged();
        };
        visual.addEventListener('input', fromForm);
        visual.addEventListener('change', fromForm);
        // Files that are a list of key=value settings open in the view used last (the form at first)
        let last = 'visual';
        try { last = localStorage.getItem('rp_fileEditorMode') || 'visual'; } catch (e) {}
        if (this.offerFileVisual() && last === 'visual') this.setFileEditorMode('visual', true);
        else ta.focus();
    },

    // The text to save, with the file's own line endings.
    fileEditorText() {
        const text = document.getElementById('file-editor').value;
        return this.fileEditor.crlf ? text.replace(/\r?\n/g, '\r\n') : text;
    },

    fileEditorChanged() {
        this.fileEditor.dirty = true;
        document.getElementById('file-editor-status').innerText = 'Unsaved changes';
    },

    // Shows the Visual Editor / Raw Text switch when the text is a list of key=value settings.
    offerFileVisual() {
        const ed = this.fileEditor, modes = document.getElementById('file-editor-modes');
        if (!ed || !modes) return false;
        const ok = PropFile.parse(document.getElementById('file-editor').value, ed.path).ok;
        if (ok) ed.offered = true;     // once shown it stays, and says why if the file stops fitting
        modes.classList.toggle('hidden', !ed.offered);
        this.markFileEditorMode();
        return ok;
    },

    markFileEditorMode() {
        ['visual', 'raw'].forEach(m => {
            const b = document.getElementById(`file-mode-${m}`), on = this.fileEditor.mode === m;
            b.classList.toggle('subtab-active', on);
            b.classList.toggle('text-gray-600', !on);
            b.classList.toggle('dark:text-gray-400', !on);
        });
    },

    setFileEditorMode(mode, quiet) {
        const ed = this.fileEditor, ta = document.getElementById('file-editor');
        if (!ed || !ta) return;
        if (mode === 'visual') {
            const p = PropFile.parse(ta.value, ed.path);
            if (!p.ok) {
                if (!quiet) alert(`The Visual Editor can't show this file as it is now: ${p.line ? `line ${p.line}: ` : ''}${p.reason}. Fix it in Raw Text, or keep editing there.`);
                return;
            }
            let html = '', at = 0;
            const esc = t => this.escapeHtml(String(t ?? ''));
            for (const e of p.entries) {
                while (at < p.sections.length && p.sections[at].line < e.line) {
                    html += `<h4 style="grid-column: 1 / -1" class="file-prop-section text-sm font-bold text-gray-900 dark:text-white mt-2">${esc(p.sections[at++].name)}</h4>`;
                }
                html += this.propRowHtml(e.key, e.value, 'file-prop-input', `data-line="${e.line}"`);
            }
            document.getElementById('file-props').innerHTML = html;
        }
        ed.mode = mode;
        document.getElementById('file-visual').classList.toggle('hidden', mode !== 'visual');
        ta.classList.toggle('hidden', mode === 'visual');
        this.markFileEditorMode();
        if (mode === 'visual') this.filterFileProps(); else ta.focus();
        if (!quiet) { try { localStorage.setItem('rp_fileEditorMode', mode); } catch (e) {} }
    },

    // Live filter, as in Configuration: every word must be in the setting's name or value.
    filterFileProps() {
        const terms = (document.getElementById('file-prop-search').value || '').toLowerCase().split(/\s+/).filter(Boolean);
        const rows = document.querySelectorAll('#file-props .prop-row');
        let shown = 0;
        rows.forEach(row => {
            const input = row.querySelector('.file-prop-input');
            const match = terms.every(t => `${row.dataset.key} ${input ? input.value : ''}`.toLowerCase().includes(t));
            row.style.display = match ? '' : 'none';
            if (match) shown++;
        });
        // A section heading shows only while one of its settings does
        document.querySelectorAll('#file-props .file-prop-section').forEach(h => {
            let n = h.nextElementSibling, any = false;
            for (; n && !n.classList.contains('file-prop-section'); n = n.nextElementSibling) any = any || n.style.display !== 'none';
            h.style.display = any ? '' : 'none';
        });
        document.getElementById('file-prop-count').innerText = terms.length ? `${shown} of ${rows.length}` : `${rows.length} settings`;
        document.getElementById('file-prop-empty').classList.toggle('hidden', !(terms.length && rows.length && shown === 0));
    },

    async saveFileEditor() {
        const ed = this.fileEditor;
        if (!ed) return;
        const res = await api(this.filesUrl('/text'), {
            method: 'PUT', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: ed.path, content: this.fileEditorText(), modified: ed.modified })
        });
        if (!res.ok) return alert(`Couldn't save: ${await this.apiError(res)}`);
        const r = await res.json();
        ed.modified = r.modified;
        ed.dirty = false;
        document.getElementById('file-editor-status').innerText = `Saved ${new Date().toLocaleTimeString()}`;
    },

    async closeFileEditor() {
        if (this.fileEditor && this.fileEditor.dirty && !await rpConfirm('Discard your unsaved changes?')) return;
        this.loadFiles(this.filesPath);
    },

    async newFolder() {
        const name = await rpPrompt('New folder name:');
        if (!name) return;
        const res = await api(this.filesUrl('/mkdir'), {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: this.joinPath(this.filesPath, name) })
        });
        if (!res.ok) alert(`Couldn't create the folder: ${await this.apiError(res)}`);
        this.loadFiles(this.filesPath);
    },

    async newTextFile() {
        const name = await rpPrompt('New file name (for example config.yml):');
        if (!name) return;
        if (name.includes('/')) return alert('Choose a name without slashes.');
        if (this.filesData.entries.some(e => e.name === name)) return alert(`'${name}' already exists.`);
        this.openFileEditor(this.joinPath(this.filesPath, name), true);
    },

    async renameFile(path) {
        const old = path.split('/').pop();
        const name = await rpPrompt(`Rename '${old}' to:`, old);
        if (!name || name === old) return;
        const res = await api(this.filesUrl('/rename'), {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path, name })
        });
        if (!res.ok) alert(`Couldn't rename: ${await this.apiError(res)}`);
        this.loadFiles(this.filesPath);
    },

    async deleteFile(path, type) {
        const what = type === 'dir' ? `the folder '${path}' and everything in it` : `'${path}'`;
        if (!await rpConfirm(`Permanently delete ${what}? This can't be undone.`)) return;
        const res = await api(this.filesUrl('', { path }), { method: 'DELETE' });
        if (!res.ok) alert(`Couldn't delete: ${await this.apiError(res)}`);
        this.loadFiles(this.filesPath);
    },

    async uploadFiles(fileList) {
        const status = document.getElementById('files-status');
        const folder = this.filesPath;
        for (const f of Array.from(fileList)) {
            if (this.filesData && f.size > this.filesData.max_upload) {
                alert(`${f.name} is larger than ${this.formatSize(this.filesData.max_upload)}; it can't be uploaded here.`);
                continue;
            }
            const row = this.progressRow(status, f.name);
            const send = overwrite => this.xhrUpload(this.filesUrl('/upload', { path: folder, overwrite }), f, p => row.set(p));
            let r = await send(false);
            if (r.status === 409 && await rpConfirm(`'${f.name}' already exists here. Replace it?`)) r = await send(true);
            if (r.ok) row.done('done');
            else {
                row.done(r.status === 409 ? 'skipped' : 'failed', true);
                if (r.status !== 409) alert(`Couldn't upload ${f.name}: ${r.data.detail || 'HTTP ' + r.status}`);
            }
        }
        this.loadFiles(folder);
    },

    // --- Mods, plugins and Bedrock add-ons (admins): drag and drop, and the installed list ---
    addonsData: null,
    addonsChanged: {},          // server -> true after an install/enable/remove this session

    // Java server types (1.20): plugins in plugins/ (Paper, Purpur) or mods in mods/ (the rest)
    LOADER_NAMES: { vanilla: 'Vanilla', paper: 'Paper', purpur: 'Purpur', fabric: 'Fabric', quilt: 'Quilt', forge: 'Forge', neoforge: 'NeoForge' },
    PLUGIN_KINDS: ['paper', 'purpur'],
    MOD_KINDS: ['fabric', 'quilt', 'forge', 'neoforge'],
    loaderName(kind) { return this.LOADER_NAMES[kind] || kind || ''; },
    isPluginKind(kind) { return this.PLUGIN_KINDS.includes(kind); },
    isJavaAddonKind(kind) { return this.PLUGIN_KINDS.includes(kind) || this.MOD_KINDS.includes(kind); },
    addonNoun(kind, plural = true) { return (this.isPluginKind(kind) ? 'plugin' : 'mod') + (plural ? 's' : ''); },

    addonKind(srv) {
        if (!srv) return null;
        if (srv.edition === 'Bedrock') return 'bedrock';
        return this.isJavaAddonKind(srv.loader) ? srv.loader : null;
    },

    addonsUrl(params) {
        const q = new URLSearchParams(params || {}).toString();
        return apiUrl(`/api/servers/${encodeURIComponent(this.activeServer.name)}/addons${q ? '?' + q : ''}`);
    },

    // The Mods / Plugins / Add-ons tab: admins and accounts with Mods & plugins, on Fabric, Paper and Bedrock servers
    updateAddonsTab(srv) {
        const btn = document.getElementById('tab-btn-addons');
        if (!btn) return;
        const kind = this.addonKind(srv);
        const show = kind && this.can('mods', srv);
        btn.classList.toggle('hidden', !show);
        btn.innerText = kind === 'bedrock' ? 'Add-ons' : this.isPluginKind(kind) ? 'Plugins' : 'Mods';
    },

    // Uploads one file with a progress callback; resolves {status, ok, data}
    xhrUpload(url, file, onProgress) {
        return new Promise(resolve => {
            const xhr = new XMLHttpRequest();
            xhr.open('POST', url);
            xhr.upload.onprogress = e => { if (e.lengthComputable && onProgress) onProgress(e.loaded / e.total); };
            xhr.onload = () => {
                if (xhr.status === 401) return window.location.replace('/static/login.html');
                let data = {};
                try { data = JSON.parse(xhr.responseText); } catch (e) {}
                resolve({ status: xhr.status, ok: xhr.status >= 200 && xhr.status < 300, data });
            };
            xhr.onerror = () => resolve({ status: 0, ok: false, data: { detail: 'The upload was interrupted.' } });
            const form = new FormData();
            form.append('file', file, file.name);
            xhr.send(form);
        });
    },

    // One row per file in the progress box (#upload-progress inside the current tab)
    progressRow(box, name) {
        const row = document.createElement('div');
        row.className = 'text-xs text-gray-700 dark:text-gray-300';
        row.innerHTML = `<div class="flex justify-between gap-2"><span class="truncate"></span><span class="pct">0%</span></div>
            <div class="w-full h-1.5 rounded bg-gray-200 dark:bg-gray-700 overflow-hidden"><div class="bar h-1.5 bg-theme" style="width:0%"></div></div>`;
        row.querySelector('.truncate').innerText = name;
        if (box) box.appendChild(row);
        return {
            set: p => { row.querySelector('.bar').style.width = `${Math.round(p * 100)}%`; row.querySelector('.pct').innerText = `${Math.round(p * 100)}%`; },
            done: (text, bad) => { row.querySelector('.pct').innerText = text; row.querySelector('.bar').className = `bar h-1.5 ${bad ? 'bg-red-500' : 'bg-green-500'}`; row.querySelector('.bar').style.width = '100%'; },
        };
    },

    // Installs files through the add-ons endpoint (jars sorted into mods/ or plugins/, packs unpacked)
    async installAddons(fileList, box) {
        const server = this.activeServer.name;
        const results = [];
        for (const f of Array.from(fileList)) {
            const row = this.progressRow(box, f.name);
            const send = overwrite => this.xhrUpload(this.addonsUrl({ overwrite }), f, p => row.set(p));
            let r = await send(false);
            if (r.status === 409 && await rpConfirm(r.data.detail || `${f.name} is already installed. Replace it?`)) r = await send(true);
            if (r.ok) {
                this.addonsChanged[server] = true;
                const what = (r.data.installed || []).map(i => i.name || i.file).join(', ');
                row.done(r.data.fits === false ? 'installed, check version' : 'installed');
                results.push(`✅ ${what || f.name}` + (r.data.replaced && r.data.replaced.length ? ` (replaced ${r.data.replaced.join(', ')})` : '')
                    + (r.data.fits === false ? ' — made for a different Minecraft version' : ''));
            } else if (r.status === 409) {
                row.done('skipped', true);
            } else {
                row.done('refused', true);
                results.push(`⛔ ${f.name}: ${r.data.detail || 'HTTP ' + r.status}`);
            }
        }
        return results;
    },

    async loadAddons() {
        const box = document.getElementById('addons-content');
        if (!this.activeServer || !box) return;
        const res = await api(this.addonsUrl());
        if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
        this.addonsData = await res.json();
        if (this.addonsFor !== this.activeServer.name) {
            this.addonsFor = this.activeServer.name;
            this.addonsView = 'installed';
            this.addonUpdates = null;
            this.addonSearch = null;
            this.addonCatalog = null;
            this.addonDetail = null;
        }
        if (this.addonsView === 'browse') return this.renderAddonBrowser();
        if (this.addonsView === 'pack' && this.MOD_KINDS.includes(this.addonsData.kind)) return this.loadPlayerPack();
        if (this.addonsView === 'pack') this.addonsView = 'installed';
        this.renderAddons();
        if (this.isJavaAddonKind(this.addonsData.kind)) this.loadAddonUpdates();
        if (this.addonsData.kind === 'bedrock') this.loadPhantom();
    },

    // --- Server tools (Bedrock): Phantom, which makes a server on another port show up as a LAN game
    phantomUrl(tail) {
        return apiUrl(`/api/servers/${encodeURIComponent(this.activeServer.name)}/phantom${tail || ''}`);
    },

    async loadPhantom() {
        const server = this.activeServer && this.activeServer.name;
        if (!server) return;
        const res = await api(this.phantomUrl());
        const data = res.ok ? await res.json() : { error: await this.apiError(res) };
        if (!this.activeServer || this.activeServer.name !== server) return;
        this.phantomData = { ...data, for: server };
        this.renderPhantom();
    },

    renderPhantom() {
        const box = document.getElementById('phantom-card');
        if (box) box.innerHTML = this.phantomCard();
    },

    phantomCard() {
        const p = this.phantomData, esc = t => this.escapeHtml(String(t ?? ''));
        const small = 'px-2 py-1 rounded text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white disabled:opacity-50';
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        if (!p || p.for !== this.activeServer.name) return `<p class="p-3 ${note}">Checking Phantom…</p>`;
        if (p.error) return `<p class="p-3 text-xs text-red-500">${esc(p.error)}</p>`;
        const busy = this.phantomBusy ? 'disabled' : '';
        const state = u => {
            const on = u.active === 'active';
            const color = on ? 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-300'
                : u.active === 'failed' ? 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300'
                : 'bg-gray-200 text-gray-700 dark:bg-gray-700 dark:text-gray-300';
            return `<span class="text-xs px-1.5 py-0.5 rounded ${color}">${esc(u.active)}</span>`
                + (u.enabled === 'enabled' ? ` <span class="${note}">starts at boot</span>` : '');
        };
        const buttons = (u, removeLabel) => {
            const on = u.active === 'active';
            const b = (action, label) => `<button ${busy} onclick="ServerApp.phantomAction('${action}', ${this.jsArg(u.unit)})" class="${small}">${label}</button>`;
            return [on ? b('stop', 'Stop') : b('start', 'Start'), on ? b('restart', 'Restart') : '',
                `<button ${busy} onclick="ServerApp.phantomAction('remove', ${this.jsArg(u.unit)}, ${u.managed ? 'true' : 'false'})" class="px-2 py-1 rounded text-xs bg-red-600 hover:bg-red-700 text-white disabled:opacity-50">${removeLabel}</button>`].join(' ');
        };
        const problems = u => (u.problems || []).map(t => `<p class="text-xs mt-1 text-yellow-700 dark:text-yellow-300">⚠️ ${esc(t)}</p>`).join('');
        const unitRow = (u, removeLabel, extra) => `
            <div class="flex flex-wrap items-start justify-between gap-3">
                <div class="min-w-0 flex-1">
                    <p class="text-sm text-gray-900 dark:text-white"><span class="font-mono">${esc(u.unit)}</span> ${state(u)}</p>
                    <p class="${note}">Forwards to ${esc(u.target)} · listens on UDP ${(u.listens || []).map(esc).join(' and ')}${u.managed ? '' : ' · made outside the panel'}</p>
                    ${problems(u)}${extra || ''}
                </div>
                <div class="flex gap-2 whitespace-nowrap">${buttons(u, removeLabel)}</div>
            </div>`;
        let body;
        if (p.phantom) {
            const logs = (p.phantom.logs || []).length
                ? `<details class="mt-2"><summary class="${note} cursor-pointer">Recent log</summary><pre class="mt-1 p-2 rounded bg-gray-100 dark:bg-gray-900 text-xs overflow-x-auto max-h-48">${p.phantom.logs.map(esc).join('\n')}</pre></details>` : '';
            const repair = p.phantom.target_port !== p.port || p.phantom.active === 'failed'
                ? `<p class="mt-2"><button ${busy} onclick="ServerApp.phantomAction('install')" class="${small}">Repair</button></p>` : '';
            body = unitRow(p.phantom, 'Uninstall', logs + repair);
        } else if (p.can_install) {
            body = `<div class="flex flex-wrap items-center justify-between gap-3">
                <p class="${note} flex-1">Not installed. Install downloads Phantom ${esc(p.version)} from GitHub (checked against a pinned SHA-256), runs it as the service phantom-${esc(p.server)}, and opens UDP 19132 and a proxy port in ufw.</p>
                <button ${busy} onclick="ServerApp.phantomAction('install')" class="px-3 py-1.5 rounded text-sm bg-theme hover-bg-theme text-white disabled:opacity-50">${this.phantomBusy === 'install' ? 'Installing…' : 'Install'}</button></div>`;
        } else {
            body = `<p class="text-xs text-gray-600 dark:text-gray-300">${esc(p.blocker)}</p>`;
        }
        const others = (p.others || []).map(u => `<div class="pt-3 mt-3 border-t border-gray-200 dark:border-gray-700">${unitRow(u, 'Remove unit')}</div>`).join('');
        return `<div class="p-3">
            <p class="font-bold text-gray-900 dark:text-white">Phantom <span class="text-xs font-normal text-gray-500">LAN proxy · jhead/phantom ${esc(p.version)}</span></p>
            <p class="${note} mb-3">${p.transport === 'nethernet'
                ? 'Phantom makes a RakNet server on a port other than 19132 appear under Friends → LAN Games. This server uses NetherNet, which does that by itself.'
                : `Makes this server (port ${esc(p.port)}) appear under Friends → LAN Games on consoles and phones on your network. Only a RakNet server on port 19132 shows up there on its own.`}</p>
            ${body}${others}
        </div>`;
    },

    async phantomAction(action, unit, managed) {
        const server = this.activeServer.name;
        let url;
        if (action === 'remove') {
            const msg = managed
                ? `Uninstall Phantom for ${server}? Its service is stopped and deleted, and its ports are closed in ufw. The game server is not touched.`
                : `Remove ${unit}? It was made outside the panel. The service is stopped and its unit file deleted; the phantom program it runs stays where it is.`;
            if (!await rpConfirm(msg)) return;
            url = `/api/servers/${encodeURIComponent(server)}/phantom-remove`;
        } else url = this.phantomUrl(`/${action}`);
        this.phantomBusy = action;
        this.renderPhantom();
        try {
            const res = await api(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ unit: unit || null }) });
            if (!res.ok) alert(`Phantom: ${await this.apiError(res)}`);
            else if (this.activeServer && this.activeServer.name === server) this.phantomData = { ...(await res.json()), for: server };
        } finally {
            this.phantomBusy = null;
            if (this.activeServer && this.activeServer.name === server) this.renderPhantom();
        }
    },

    renderAddons(messages) {
        messages = messages || this.addonMessages;
        const d = this.addonsData, esc = t => this.escapeHtml(String(t ?? ''));
        const card = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded shadow-sm';
        const small = 'px-2 py-1 rounded text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const title = d.kind === 'bedrock' ? 'Add-ons' : this.isPluginKind(d.kind) ? 'Plugins' : 'Mods';
        const accepts = d.accepts.join(', ');
        const where = d.kind === 'bedrock' ? 'behavior_packs/ or resource_packs/, and enabled for the world'
            : `${d.folder}/`;
        const items = d.items.map(i => {
            const warn = [];
            if (i.problem) warn.push(`⛔ ${esc(i.problem)}`);
            if (i.fits === false) warn.push(`⚠️ Made for Minecraft ${esc(i.minecraft)}; this server runs ${esc(d.minecraft)}.`);
            if (i.missing && i.missing.length) warn.push(`⚠️ Needs ${i.missing.map(esc).join(', ')}, which ${i.missing.length === 1 ? "isn't" : "aren't"} installed.`);
            const u = this.addonUpdates && this.addonUpdates.items ? this.addonUpdates.items[i.file] : null;
            const src = u ? `<a href="${esc(this.addonProjectUrl(u))}" target="_blank" rel="noopener noreferrer" class="underline">${u.source === 'hangar' ? 'Hangar' : 'Modrinth'}</a>` : '';
            const sub = [i.version ? `v${esc(i.version)}` : '', i.authors && i.authors.length ? `by ${i.authors.slice(0, 3).map(esc).join(', ')}` : '',
                d.kind === 'bedrock' ? `${esc(i.type)} pack` : esc(i.file), i.size ? esc(this.formatSize(i.size)) : '', src].filter(Boolean).join(' · ');
            const upd = u && u.update && i.enabled
                ? `<button onclick="ServerApp.updateAddons([${esc(JSON.stringify(i.file))}])" class="px-2 py-1 rounded text-xs bg-theme hover-bg-theme text-white">Update to ${esc(u.update.version)}${u.update.channel && u.update.channel !== 'release' ? ` (${esc(u.update.channel)})` : ''}</button>` : '';
            return `<div class="flex flex-wrap items-start justify-between gap-3 p-3 border-t border-gray-200 dark:border-gray-700 first:border-t-0 ${i.enabled ? '' : 'opacity-60'}">
                <div class="min-w-0 flex-1">
                    <p class="font-bold text-gray-900 dark:text-white break-words">${esc(i.name || i.file)}${i.enabled ? '' : ' <span class="text-xs font-normal px-1.5 py-0.5 rounded bg-gray-200 dark:bg-gray-700">disabled</span>'}</p>
                    <p class="${note} break-all">${sub}</p>
                    ${i.description ? `<p class="text-xs text-gray-600 dark:text-gray-300 mt-1">${esc(String(i.description).slice(0, 200))}</p>` : ''}
                    ${warn.map(w => `<p class="text-xs mt-1 text-yellow-700 dark:text-yellow-300">${w}</p>`).join('')}
                </div>
                <div class="flex gap-2 whitespace-nowrap">
                    ${upd}
                    ${i.folder !== null || d.kind !== 'bedrock' ? `<button onclick="ServerApp.toggleAddon(${this.jsArg(i.file)}, ${!i.enabled})" class="${small}">${i.enabled ? 'Disable' : 'Enable'}</button>` : ''}
                    <button onclick="ServerApp.removeAddon(${this.jsArg(i.file)}, ${this.jsArg(i.name || i.file)})" class="px-2 py-1 rounded text-xs bg-red-600 hover:bg-red-700 text-white">Remove</button>
                </div>
            </div>`;
        }).join('');
        const changed = this.addonsChanged[this.activeServer.name];
        document.getElementById('addons-content').innerHTML = `
            <div class="flex flex-wrap items-center justify-between gap-2">
                <h3 class="text-lg font-bold text-gray-900 dark:text-white">${title}${d.minecraft ? ` <span class="text-sm font-normal text-gray-500">for ${esc(this.loaderName(d.kind))} ${esc(d.minecraft)}</span>` : ''}</h3>
                <span class="${note}">${d.items.length} installed</span>
            </div>
            ${this.addonViewSwitch()}
            ${this.addonUpdatesBar()}
            <div id="addons-drop" class="${card} border-2 border-dashed p-6 text-center cursor-pointer" onclick="document.getElementById('addons-upload').click()">
                <p class="font-bold text-gray-900 dark:text-white">Drop ${esc(accepts)} files here</p>
                <p class="${note} mt-1">or click to choose them. They go into ${esc(where)}.${d.kind === 'fabric' ? ' Most Fabric mods also need the Fabric API mod.' : d.kind === 'quilt' ? ' Quilt also loads Fabric mods; most need Quilted Fabric API (QFAPI/QSL).' : d.kind === 'neoforge' ? ' NeoForge loads Forge mods only up to Minecraft 1.20.4.' : ''}</p>
                <input type="file" id="addons-upload" multiple accept="${esc(accepts)}" class="hidden" onchange="ServerApp.dropOnAddons(this.files)">
            </div>
            <div id="upload-progress" class="space-y-2"></div>
            ${(messages || []).length ? `<div class="${card} p-3 text-sm space-y-1 text-gray-800 dark:text-gray-200">${messages.map(m => `<p>${esc(m)}</p>`).join('')}</div>` : ''}
            ${changed ? `<div class="p-3 rounded text-sm bg-blue-50 dark:bg-blue-900/30 border border-blue-300 dark:border-blue-800 text-gray-900 dark:text-gray-100">Restart the server to load your changes. <button onclick="ServerApp.sendPower('restart')" class="underline text-theme">Restart now</button></div>` : ''}
            <div class="${card}">${items || `<p class="p-4 text-sm text-gray-500 dark:text-gray-400">No ${esc(title.toLowerCase())} yet.</p>`}</div>
            ${d.kind === 'bedrock' ? `<h3 class="text-lg font-bold text-gray-900 dark:text-white pt-2">Server tools</h3>
            <div id="phantom-card" class="${card}">${this.phantomCard()}</div>` : ''}
            <p class="${note}">${d.kind === 'bedrock'
                ? 'Packs are unpacked into the server folder and added to the active world. Disable takes a pack out of the world; Remove deletes it. Resource packs reach players only if they accept server packs.'
                : `Disable renames the file to .jar.disabled, which the server skips. Files are read, never run, to check they suit this server.`}</p>`;
    },

    // --- Modrinth and Hangar (Fabric and Paper servers)
    addonView(view) {
        this.addonsView = view;
        if (view === 'browse') {
            if (!this.addonSearch) this.searchAddons();
            else this.renderAddonBrowser();
        } else if (view === 'pack') this.loadPlayerPack();
        else this.loadAddons();
    },

    addonViewSwitch() {
        const d = this.addonsData;
        if (!this.isJavaAddonKind(d.kind)) return '';
        const b = (v, label) => `<button onclick="ServerApp.addonView('${v}')" class="px-3 py-1.5 rounded text-sm ${this.addonsView === v
            ? 'bg-theme text-white' : 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white hover:bg-gray-300 dark:hover:bg-gray-600'}">${label}</button>`;
        return `<div class="flex flex-wrap gap-2">${b('installed', 'Installed')}${b('browse', `Find ${this.addonNoun(d.kind)}`)}${this.MOD_KINDS.includes(d.kind) ? b('pack', 'Player pack') : ''}</div>`;
    },

    // --- Player pack (1.21.6): the mods players need, worked out from this server's mods folder
    playerPackUrl(tail) {
        return apiUrl(`/api/servers/${encodeURIComponent(this.activeServer.name)}/player-pack${tail || ''}`);
    },

    async loadPlayerPack(fresh) {
        const box = document.getElementById('addons-content');
        if (!this.activeServer || !box) return;
        const server = this.activeServer.name;
        if (!this.playerPack || this.playerPack.server !== server) {
            this.playerPack = null;
            this.renderPlayerPack();
        }
        const res = await api(this.playerPackUrl(fresh ? '?fresh=true' : ''));
        if (!this.activeServer || this.activeServer.name !== server || this.addonsView !== 'pack') return;
        if (!res.ok) return this.renderPlayerPack(await this.apiError(res));
        this.playerPack = await res.json();
        this.renderPlayerPack();
    },

    async savePlayerPack(body) {
        const server = this.activeServer.name;
        const res = await api(this.playerPackUrl(), { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
        if (!this.activeServer || this.activeServer.name !== server) return;
        if (!res.ok) return this.renderPlayerPack(await this.apiError(res));
        this.playerPack = await res.json();
        this.renderPlayerPack();
    },

    addPlayerPackExtra() {
        const box = document.getElementById('pack-extra');
        const name = box ? box.value.trim() : '';
        if (name) this.savePlayerPack({ add_extra: name });
    },

    renderPlayerPack(error) {
        const box = document.getElementById('addons-content');
        if (!box) return;
        const d = this.addonsData, p = this.playerPack, esc = t => this.escapeHtml(String(t ?? ''));
        const card = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded shadow-sm';
        const small = 'px-2 py-1 rounded text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const field = 'px-2 py-1 rounded text-sm border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 text-gray-900 dark:text-white';
        const head = `<div class="flex flex-wrap items-center justify-between gap-2">
                <h3 class="text-lg font-bold text-gray-900 dark:text-white">Player pack${d.minecraft ? ` <span class="text-sm font-normal text-gray-500">for ${esc(this.loaderName(d.kind))} ${esc(d.minecraft)}</span>` : ''}</h3>
                ${p ? `<span class="${note}">pack ${esc(p.version)}</span>` : ''}
            </div>
            ${this.addonViewSwitch()}
            ${error ? `<div class="p-3 rounded text-sm bg-red-50 dark:bg-red-900/30 border border-red-300 dark:border-red-800 text-gray-900 dark:text-gray-100">${esc(error)}</div>` : ''}`;
        if (!p) {
            box.innerHTML = head + (error ? '' : `<p class="${note}">Working out which mods players need…</p>`);
            return;
        }
        const c = p.counts, given = c.in + c.optional + c.bundled;
        const badge = { in: ['In the pack', 'bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-200'],
            optional: ['Optional', 'bg-blue-100 dark:bg-blue-900/40 text-blue-800 dark:text-blue-200'],
            bundled: ['File in the pack', 'bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-200'],
            out: ['Left out', 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300'] };
        const choices = [['auto', 'Automatic'], ['in', 'Include'], ['optional', 'Optional'], ['out', 'Leave out']];
        const row = (m, extra) => {
            const b = badge[m.state] || badge.out;
            const name = m.slug && (m.on_modrinth || extra) ? `<a href="https://modrinth.com/mod/${encodeURIComponent(m.slug)}" target="_blank" rel="noopener noreferrer" class="hover:underline">${esc(m.name)}</a>` : esc(m.name);
            const pick = extra
                ? `<button onclick="ServerApp.savePlayerPack({ remove_extra: ${this.jsArg(m.key)} })" class="${small}">Remove</button>`
                : `<select aria-label="What players get of ${esc(m.name)}" onchange="ServerApp.savePlayerPack({ mods: { [${this.jsArg(m.file)}]: this.value } })" class="${field}">${choices.map(([v, label]) => `<option value="${v}"${m.choice === v ? ' selected' : ''}>${label}</option>`).join('')}</select>`;
            return `<div class="flex flex-wrap items-start justify-between gap-3 p-3 border-t border-gray-200 dark:border-gray-700 first:border-t-0">
                <div class="min-w-0 flex-1">
                    <p class="font-bold text-gray-900 dark:text-white break-words">${name} <span class="text-xs font-normal px-1.5 py-0.5 rounded ${b[1]}">${b[0]}</span></p>
                    <p class="${note} break-all">${[m.version ? `v${esc(m.version)}` : '', extra ? '' : esc(m.file), esc(m.why)].filter(Boolean).join(' · ')}</p>
                </div>
                <div class="whitespace-nowrap">${pick}</div>
            </div>`;
        };
        const jp = p.join_page || {};
        const onNode = !!this.activeServer.node;
        const where = !p.active ? ''
            : onNode ? 'Players download it from this server\'s join page (Public pages in the sidebar of the cluster master).'
            : jp.enabled && jp.site ? `Players download it from <a class="underline text-theme" target="_blank" rel="noopener noreferrer" href="${esc(`${jp.url || `${jp.scheme}://${location.hostname}:${jp.port}`}/join/${encodeURIComponent(jp.path)}`)}">this server's join page</a>.`
            : 'Players download it from this server\'s join page, which is off. Turn it on under <button class="underline text-theme" onclick="ServerApp.openJoin()">Public pages</button>.';
        const state = p.active
            ? `The player pack is <b>on</b>${p.mode === 'auto' ? ' (automatic)' : ''}: ${given} mod${given === 1 ? '' : 's'}${c.optional ? `, ${c.optional} optional` : ''}; ${c.out} left out.`
            : p.mode === 'off' ? 'The player pack is <b>off</b>.'
            : 'The player pack is <b>off</b> (automatic): this server was made from a Modrinth modpack, so its join page links to that pack. Turn the player pack on if you have added or removed mods since.';
        const modes = [['auto', 'Automatic'], ['on', 'On'], ['off', 'Off']];
        box.innerHTML = head + `
            <div class="${card} p-4 space-y-3">
                <p class="text-sm text-gray-800 dark:text-gray-200">${state} ${where}</p>
                <div class="flex flex-wrap items-end gap-3">
                    <label class="text-xs text-gray-600 dark:text-gray-300">Player pack<br>
                        <select onchange="ServerApp.savePlayerPack({ mode: this.value })" class="${field} mt-1">${modes.map(([v, label]) => `<option value="${v}"${p.mode === v ? ' selected' : ''}>${label}</option>`).join('')}</select></label>
                    <label class="text-xs text-gray-600 dark:text-gray-300">Name players see<br>
                        <input id="pack-name" maxlength="60" value="${esc(p.name)}" placeholder="The server's name" class="${field} mt-1 w-56"></label>
                    <button onclick="ServerApp.savePlayerPack({ name: document.getElementById('pack-name').value })" class="${small}">Save name</button>
                    <span class="flex-1"></span>
                    ${p.active && given ? `<a href="${esc(this.playerPackUrl('/file'))}" class="px-3 py-1.5 rounded text-sm bg-theme hover-bg-theme text-white">Download .mrpack</a>` : ''}
                    <button onclick="ServerApp.loadPlayerPack(true)" class="${small}">Check again</button>
                </div>
                ${(p.problems || []).map(x => `<p class="text-xs text-yellow-700 dark:text-yellow-300">⚠️ ${esc(x)}</p>`).join('')}
                ${p.loader_version ? '' : `<p class="text-xs text-yellow-700 dark:text-yellow-300">⚠️ This server's record doesn't say which ${esc(p.loader_name)} version it runs, so the pack leaves the loader to the player's launcher.</p>`}
            </div>
            <div class="${card}">${p.mods.map(m => row(m, false)).join('') || `<p class="p-4 text-sm text-gray-500 dark:text-gray-400">No mods are installed yet.</p>`}</div>
            <h3 class="text-base font-bold text-gray-900 dark:text-white pt-2">Extras for players</h3>
            <p class="${note}">Mods the server doesn't run but players may like, such as shaders or a minimap. They go in the pack as optional.</p>
            <div class="${card}">${p.extras.map(m => row(m, true)).join('')}
                <div class="flex flex-wrap gap-2 p-3 border-t border-gray-200 dark:border-gray-700 first:border-t-0">
                    <input id="pack-extra" placeholder="A Modrinth mod, such as sodium, or its page address" class="${field} flex-1 min-w-0" onkeydown="if (event.key === 'Enter') ServerApp.addPlayerPackExtra()">
                    <button onclick="ServerApp.addPlayerPackExtra()" class="px-3 py-1.5 rounded text-sm bg-theme hover-bg-theme text-white">Add</button>
                </div>
            </div>
            <p class="${note}">The panel asks Modrinth which mod each file is and which side of the game it runs on. Mods that run only on the server are left out; a file Modrinth doesn't know is left out unless you choose Include, which copies the file itself into the pack. The pack is rebuilt whenever the mods folder changes.</p>`;
    },

    addonProjectUrl(u) {
        if (u.source === 'hangar') return `https://hangar.papermc.io/search?query=${encodeURIComponent(u.slug || u.project)}`;
        const kind = this.addonsData ? this.addonNoun(this.addonsData.kind, false) : 'mod';
        return `https://modrinth.com/${kind}/${encodeURIComponent(u.slug || u.project)}`;
    },

    addonUpdatesBar() {
        const u = this.addonUpdates, esc = t => this.escapeHtml(String(t ?? ''));
        const box = 'p-3 rounded text-sm border flex flex-wrap items-center justify-between gap-2';
        const paper = this.isPluginKind(this.addonsData.kind);
        if (!this.isJavaAddonKind(this.addonsData.kind)) return '';
        if (!u) return `<p class="text-xs text-gray-500 dark:text-gray-400">Checking Modrinth${paper ? ' and Hangar' : ''} for updates…</p>`;
        if (u.error) return `<p class="text-xs text-yellow-700 dark:text-yellow-300">Couldn't check for updates: ${esc(u.error)}</p>`;
        const n = Object.values(u.items || {}).filter(i => i.update).length;
        let html = '';
        if (u.undo) html += `<div class="${box} bg-gray-50 dark:bg-gray-800 border-gray-200 dark:border-gray-700 text-gray-900 dark:text-gray-100">
            <span>The last update replaced ${u.undo.files.length} file${u.undo.files.length === 1 ? '' : 's'}. The old ones are kept until the next update.</span>
            <button onclick="ServerApp.undoAddonUpdate()" class="px-2 py-1 rounded text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600">Undo</button></div>`;
        if (n) html += `<div class="${box} bg-blue-50 dark:bg-blue-900/30 border-blue-300 dark:border-blue-800 text-gray-900 dark:text-gray-100">
            <span>${n} update${n === 1 ? '' : 's'} available.</span>
            <span class="flex items-center gap-3"><label class="text-xs flex items-center gap-1"><input type="checkbox" id="addons-backup" checked> Back up the world first</label>
            <button onclick="ServerApp.updateAddons([])" class="px-3 py-1.5 rounded text-sm bg-theme hover-bg-theme text-white">Update all</button></span></div>`;
        else {
            const known = Object.keys(u.items || {}).length, unknown = (u.unknown || []).length;
            const parts = [];
            if (known) parts.push(`Everything from Modrinth${paper ? ' or Hangar' : ''} is up to date.`);
            if (unknown) parts.push(`${unknown} file${unknown === 1 ? '' : 's'} not found on Modrinth${paper ? ' or Hangar' : ''}, so ${unknown === 1 ? "it isn't" : "they aren't"} checked for updates.`);
            if (parts.length) html += `<p class="text-xs text-gray-500 dark:text-gray-400">${parts.join(' ')}</p>`;
        }
        return html;
    },

    async loadAddonUpdates() {
        const server = this.activeServer.name;
        const res = await api(this.addonsUrl().replace(/\?.*$/, '') + '/updates');
        if (!this.activeServer || this.activeServer.name !== server) return;
        this.addonUpdates = res.ok ? await res.json() : { error: await this.apiError(res) };
        if (this.addonsView === 'installed' && document.getElementById('addons-drop')) this.renderAddons();
        this.addonMessages = null;
    },

    async updateAddons(fileList) {
        const box = document.getElementById('addons-backup');
        const backup = fileList.length === 0 && box ? box.checked : false;
        const what = fileList.length ? fileList.join(', ') : 'every mod and plugin with an update';
        if (!await rpConfirm(`Update ${what} on ${this.activeServer.name}?${backup ? ' The world is backed up first.' : ''} The old files are kept so you can undo.`)) return;
        this.addonUpdates = null;
        this.renderAddons(['Updating…']);
        const res = await api(this.addonsUrl().replace(/\?.*$/, '') + '/update', {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ files: fileList, backup })
        });
        let messages = [];
        if (!res.ok) messages = [`⛔ ${await this.apiError(res)}`];
        else {
            const r = await res.json();
            if (r.updated.length) this.addonsChanged[this.activeServer.name] = true;
            messages = r.updated.map(u => `✅ ${u.title || u.file} ${u.from || ''} → ${u.to}`)
                .concat(r.failed.map(f => `⛔ ${f.file}: ${f.error}`))
                .concat(r.backup ? [`World backed up first: ${r.backup}`] : []);
            if (!messages.length) messages = ['Nothing to update.'];
        }
        this.addonMessages = messages;
        await this.loadAddons();
    },

    async undoAddonUpdate() {
        if (!await rpConfirm('Put back the files the last update replaced?')) return;
        const res = await api(this.addonsUrl().replace(/\?.*$/, '') + '/undo', { method: 'POST' });
        if (!res.ok) return alert(await this.apiError(res));
        const r = await res.json();
        this.addonsChanged[this.activeServer.name] = true;
        this.addonMessages = [`↩️ Put back ${r.restored.join(', ')}`];
        this.addonUpdates = null;
        await this.loadAddons();
    },

    // --- The catalog (Fabric and Paper): starter set and bundles, search with category and sort, details
    addonApi(path, params) {
        const q = new URLSearchParams(params || {}).toString();
        return apiUrl(`/api/servers/${encodeURIComponent(this.activeServer.name)}/addons/${path}${q ? '?' + q : ''}`);
    },

    async loadAddonCatalog() {
        const server = this.activeServer.name;
        this.addonCatalog = { loading: true, for: server };
        const res = await api(this.addonApi('catalog'));
        const data = res.ok ? await res.json() : { error: await this.apiError(res) };
        if (!this.activeServer || this.activeServer.name !== server) return;
        this.addonCatalog = { ...data, for: server };
        if (this.addonsView === 'browse') this.renderAddonBrowser();
    },

    addonHome() {
        const s = this.addonSearch;
        return !s || (!s.q && !s.category && !s.sort);
    },

    async searchAddons(more) {
        const d = this.addonsData;
        const s = this.addonSearch || { source: 'modrinth', q: '', category: '', sort: '', hits: [], total: 0 };
        const val = id => { const el = document.getElementById(id); return el ? el.value : null; };
        if (val('addon-q') !== null) s.q = val('addon-q').trim();
        if (val('addon-source') !== null && val('addon-source') !== s.source) { s.source = val('addon-source'); s.category = ''; s.categories = null; }
        else if (val('addon-category') !== null) s.category = val('addon-category');
        if (val('addon-sort') !== null) s.sort = val('addon-sort');
        if (!more) s.hits = [];
        s.loading = true; s.error = null;
        this.addonSearch = s;
        if (!this.addonCatalog || this.addonCatalog.for !== this.activeServer.name) this.loadAddonCatalog();
        this.renderAddonBrowser();
        const res = await api(this.addonApi('search', { source: s.source, q: s.q, offset: s.hits.length, category: s.category, sort: s.sort }));
        s.loading = false;
        if (!res.ok) s.error = await this.apiError(res);
        else {
            const r = await res.json();
            s.hits = s.hits.concat(r.hits);
            s.total = r.total;
            s.sources = r.sources;
            s.categories = r.categories;
            s.sorts = r.sorts;
        }
        if (this.addonsView === 'browse' && this.addonsData === d) this.renderAddonBrowser();
    },

    addonFilter(category) {
        const el = document.getElementById('addon-category');
        if (el) el.value = category;
        this.searchAddons();
    },

    clearAddonSearch() {
        const s = this.addonSearch;
        if (s) { s.q = ''; s.category = ''; s.sort = ''; }
        ['addon-q', 'addon-category', 'addon-sort'].forEach(id => { const el = document.getElementById(id); if (el) el.value = ''; });
        this.searchAddons();
    },

    // Projects with an update waiting, from the Installed view's update check
    addonUpdateKeys() {
        const keys = new Set();
        Object.values((this.addonUpdates && this.addonUpdates.items) || {}).forEach(u => {
            if (u.update) { keys.add(`${u.source}:${u.project}`); if (u.slug) keys.add(`${u.source}:${u.slug}`); }
        });
        return keys;
    },

    addonBadge(h, updates) {
        const pill = (cls, text) => `<span class="text-xs px-2 py-0.5 rounded whitespace-nowrap ${cls}">${text}</span>`;
        if (h.installed && (updates.has(`${h.source}:${h.project}`) || updates.has(`${h.source}:${h.slug}`)))
            return pill('bg-blue-100 dark:bg-blue-900/40 text-blue-800 dark:text-blue-200', 'Update available');
        if (h.installed) return pill('bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-200', 'Installed');
        if (h.fits === false) return pill('bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300', this.escapeHtml(h.not_fit || 'Not for this version'));
        return '';
    },

    addonCard(h, updates, compact) {
        const esc = t => this.escapeHtml(String(t ?? ''));
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const fmt = n => n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1e3 ? `${Math.round(n / 1e3)}k` : String(n || 0);
        const icon = h.icon && /^https:\/\//.test(h.icon)
            ? `<img src="${esc(h.icon)}" alt="" loading="lazy" referrerpolicy="no-referrer" class="w-10 h-10 rounded shrink-0 bg-gray-100 dark:bg-gray-700">`
            : '<div class="w-10 h-10 rounded shrink-0 bg-gray-100 dark:bg-gray-700"></div>';
        const open = `ServerApp.openAddonDetail(${this.jsArg(h.source)}, ${this.jsArg(h.slug || h.project)})`;
        const badge = this.addonBadge(h, updates);
        const action = h.installed || h.fits === false ? badge
            : `<button onclick="event.stopPropagation(); ServerApp.installFromCatalog(${this.jsArg(h.source)}, ${this.jsArg(h.project)}, ${this.jsArg(h.title || h.project)})" class="px-3 py-1 rounded text-sm bg-theme hover-bg-theme text-white whitespace-nowrap">Install</button>`;
        const cats = (h.categories || []).slice(0, 3).map(c => `<span class="px-1.5 rounded bg-gray-100 dark:bg-gray-700">${esc(this.addonCategoryLabel(c, h.source))}</span>`).join(' ');
        return `<div onclick="${open}" class="flex items-start gap-3 p-3 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-700/40 ${compact ? 'rounded border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800' : 'border-t border-gray-200 dark:border-gray-700 first:border-t-0'} ${h.fits === false ? 'opacity-70' : ''}">
            ${icon}
            <div class="min-w-0 flex-1">
                <p class="font-bold text-gray-900 dark:text-white break-words">${esc(h.title)}${h.author ? ` <span class="${note} font-normal">by ${esc(h.author)}</span>` : ''}</p>
                <p class="text-xs text-gray-600 dark:text-gray-300 mt-0.5 ${compact ? 'line-clamp-2' : ''}">${esc(String(h.description || '').slice(0, 220))}</p>
                <p class="${note} mt-1 flex flex-wrap items-center gap-x-2 gap-y-1">${fmt(h.downloads)} downloads${h.updated ? ` · updated ${esc(String(h.updated).slice(0, 10))}` : ''} ${cats}</p>
            </div>
            <div class="flex flex-col items-end gap-1">${action}</div>
        </div>`;
    },

    addonCategoryLabel(id, source) {
        const lists = [this.addonSearch && this.addonSearch.categories, this.addonCatalog && this.addonCatalog.categories];
        for (const l of lists) { const c = (l || []).find(c => c.id === id); if (c) return c.label; }
        return String(id).replace(/[-_]/g, ' ');
    },

    async openAddonDetail(source, project) {
        const server = this.activeServer.name;
        this.addonDetail = { source, project, loading: true };
        this.renderAddonBrowser();
        const el = document.getElementById('addon-detail');
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        const res = await api(this.addonApi('details', { source, project }));
        const data = res.ok ? await res.json() : { error: await this.apiError(res) };
        if (!this.activeServer || this.activeServer.name !== server || !this.addonDetail || this.addonDetail.project !== project) return;
        this.addonDetail = { source, project, data };
        if (this.addonsView === 'browse') this.renderAddonBrowser();
    },

    closeAddonDetail() {
        this.addonDetail = null;
        this.renderAddonBrowser();
    },

    addonDetailCard() {
        const det = this.addonDetail;
        if (!det) return '';
        const esc = t => this.escapeHtml(String(t ?? ''));
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const safeUrl = u => /^https:\/\//.test(String(u || '')) ? esc(u) : '#';
        const close = `<button onclick="ServerApp.closeAddonDetail()" class="px-2 py-1 rounded text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Close</button>`;
        const box = inner => `<div id="addon-detail" class="p-4 rounded border-2 border-theme bg-white dark:bg-gray-800 space-y-3">${inner}</div>`;
        if (det.loading) return box(`<div class="flex justify-between"><p class="${note}">Loading ${esc(det.project)}…</p>${close}</div>`);
        const h = det.data;
        if (h.error) return box(`<div class="flex justify-between gap-2"><p class="text-sm text-red-500">${esc(h.error)}</p>${close}</div>`);
        const fmt = n => n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1e3 ? `${Math.round(n / 1e3)}k` : String(n || 0);
        const site = h.source === 'hangar' ? 'Hangar' : 'Modrinth';
        const linkNames = { source_url: 'Source code', issues_url: 'Issues', wiki_url: 'Wiki', discord_url: 'Discord' };
        const links = [`<a href="${safeUrl(h.url)}" target="_blank" rel="noopener noreferrer" class="underline">${site} page</a>`]
            .concat(Object.entries(h.links || {}).map(([k, u]) => `<a href="${safeUrl(u)}" target="_blank" rel="noopener noreferrer" class="underline">${linkNames[k] || k}</a>`)).join(' · ');
        const ins = h.install || {};
        let plan;
        if (ins.error) plan = `<p class="text-sm text-yellow-700 dark:text-yellow-300">⚠️ ${esc(ins.error)}</p>`;
        else plan = `<div class="text-sm text-gray-800 dark:text-gray-200 space-y-1">
                <p>Install puts <b>${esc(ins.version)}</b>${ins.channel && ins.channel !== 'release' ? ` (${esc(ins.channel)})` : ''} on this server: <span class="font-mono text-xs">${esc(ins.file)}</span>${ins.size ? ` · ${esc(this.formatSize(ins.size))}` : ''}</p>
                ${(ins.also || []).length ? `<p>It also installs what it needs: ${ins.also.map(a => `<b>${esc(a.title)}</b> ${esc(a.version || '')}`).join(', ')}</p>` : ''}
                ${(ins.notes || []).map(n => `<p class="text-yellow-700 dark:text-yellow-300">⚠️ ${esc(n)}</p>`).join('')}
            </div>`;
        const button = h.installed ? this.addonBadge(h, this.addonUpdateKeys())
            : ins.error ? '' : `<button onclick="ServerApp.installFromCatalog(${this.jsArg(h.source)}, ${this.jsArg(h.project)}, ${this.jsArg(h.title || h.project)})" class="px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white">Install</button>`;
        return box(`
            <div class="flex items-start gap-3">
                ${h.icon && /^https:\/\//.test(h.icon) ? `<img src="${esc(h.icon)}" alt="" referrerpolicy="no-referrer" class="w-14 h-14 rounded shrink-0 bg-gray-100 dark:bg-gray-700">` : ''}
                <div class="min-w-0 flex-1">
                    <p class="text-lg font-bold text-gray-900 dark:text-white">${esc(h.title)}</p>
                    <p class="text-sm text-gray-700 dark:text-gray-300">${esc(h.description)}</p>
                    <p class="${note} mt-1">${fmt(h.downloads)} downloads · ${fmt(h.follows)} ${h.source === 'hangar' ? 'stars' : 'followers'}${h.updated ? ` · updated ${esc(String(h.updated).slice(0, 10))}` : ''}${h.license ? ` · ${esc(h.license)}` : ''}</p>
                    <p class="${note} mt-1">${links}</p>
                </div>
                ${close}
            </div>
            ${plan}
            <div class="flex justify-end">${button}</div>`);
    },

    addonBundles() {
        const c = this.addonCatalog;
        if (!c || !(c.bundles || []).length) return '';
        const esc = t => this.escapeHtml(String(t ?? ''));
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const cards = c.bundles.map(b => {
            const chips = b.items.map(i => `<span class="inline-flex items-center gap-1 text-xs px-1.5 py-0.5 rounded ${i.installed ? 'bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-200' : i.fits ? 'bg-gray-100 dark:bg-gray-700 text-gray-800 dark:text-gray-200' : 'bg-gray-100 dark:bg-gray-700 text-gray-500 line-through'}">${i.installed ? '✓ ' : ''}${esc(i.title)}</span>`).join(' ');
            const n = b.missing.length;
            const action = n
                ? `<button onclick="ServerApp.installBundle(${this.jsArg(b.id)}, ${this.jsArg(b.title)})" class="px-3 py-1.5 rounded text-sm bg-theme hover-bg-theme text-white whitespace-nowrap">Install ${n === b.items.length ? 'all' : n} </button>`
                : `<span class="${note}">${b.items.length ? 'All installed' : 'Nothing for this version'}</span>`;
            return `<div class="p-3 rounded border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 flex flex-col gap-2">
                <p class="font-bold text-gray-900 dark:text-white">${esc(b.title)}</p>
                <p class="text-xs text-gray-600 dark:text-gray-300 flex-1">${esc(b.description)}</p>
                <div class="flex flex-wrap gap-1">${chips}</div>
                ${b.unavailable.length ? `<p class="${note}">Not available for ${esc(c.minecraft)} yet: ${b.unavailable.map(esc).join(', ')}.</p>` : ''}
                <div class="flex justify-end">${action}</div>
            </div>`;
        }).join('');
        return `<div class="space-y-2">
            <div class="flex flex-wrap items-center justify-between gap-2"><h4 class="font-bold text-gray-900 dark:text-white">Bundles</h4>
            <label class="text-xs flex items-center gap-1 text-gray-700 dark:text-gray-300"><input type="checkbox" id="bundle-backup" ${this.bundleBackup === false ? '' : 'checked'} onchange="ServerApp.bundleBackup = this.checked"> Back up the world before installing a bundle</label></div>
            <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">${cards}</div></div>`;
    },

    addonGroups(updates) {
        const c = this.addonCatalog;
        if (!c) return '';
        if (c.loading) return `<p class="text-xs text-gray-500 dark:text-gray-400">Loading the catalog…</p>`;
        if (c.error) return `<p class="text-xs text-yellow-700 dark:text-yellow-300">Couldn't load the catalog: ${this.escapeHtml(c.error)}</p>`;
        return (c.groups || []).map(g => `<div class="space-y-2">
            <h4 class="font-bold text-gray-900 dark:text-white">${this.escapeHtml(g.title)}</h4>
            <div class="grid gap-2 md:grid-cols-2">${g.items.map(h => this.addonCard(h, updates, true)).join('')}</div></div>`).join('');
    },

    renderAddonBrowser(messages) {
        const d = this.addonsData, s = this.addonSearch || { source: 'modrinth', q: '', category: '', sort: '', hits: [] };
        const esc = t => this.escapeHtml(String(t ?? ''));
        const card = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded shadow-sm';
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const field = 'bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded px-2 py-1.5 text-sm text-gray-900 dark:text-white';
        const noun = this.addonNoun(d.kind);
        const loader = this.loaderName(d.kind);
        const sources = s.sources || (this.isPluginKind(d.kind) ? ['modrinth', 'hangar'] : ['modrinth']);
        const cat = this.addonCatalog && this.addonCatalog.for === this.activeServer.name ? this.addonCatalog : null;
        const categories = s.categories || (s.source === 'modrinth' && cat ? cat.categories : null) || [];
        const sorts = s.sorts || (cat && cat.sorts) || [];
        const updates = this.addonUpdateKeys();
        const home = this.addonHome();
        const rows = s.hits.map(h => this.addonCard(h, updates, false)).join('');
        const site = s.source === 'hangar' ? 'Hangar' : 'Modrinth';
        const sortLabel = (sorts.find(x => x.id === s.sort) || {}).label;
        const catLabel = (categories.find(x => x.id === s.category) || {}).label;
        const resultsTitle = home ? `Most downloaded on ${site}`
            : [s.q ? `“${esc(s.q)}”` : '', catLabel ? esc(catLabel) : '', sortLabel ? esc(sortLabel.toLowerCase()) : ''].filter(Boolean).join(' · ') + ` on ${site}`;
        const changed = this.addonsChanged[this.activeServer.name];
        const chips = home && categories.length ? `<div class="flex flex-wrap gap-1">${categories.slice(0, 10).map(c => `<button onclick="ServerApp.addonFilter(${this.jsArg(c.id)})" class="px-2 py-1 rounded-full text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">${esc(c.label)}</button>`).join('')}</div>` : '';
        document.getElementById('addons-content').innerHTML = `
            <div class="flex flex-wrap items-center justify-between gap-2">
                <h3 class="text-lg font-bold text-gray-900 dark:text-white">Find ${noun} <span class="text-sm font-normal text-gray-500">for ${loader} ${esc(d.minecraft || '')}</span></h3>
            </div>
            ${this.addonViewSwitch()}
            <form class="flex flex-wrap gap-2" onsubmit="event.preventDefault(); ServerApp.searchAddons()">
                <input id="addon-q" type="search" value="${esc(s.q)}" placeholder="Search ${noun}" class="flex-1 min-w-[12rem] ${field} px-3">
                ${sources.length > 1 ? `<select id="addon-source" onchange="ServerApp.searchAddons()" class="${field}" aria-label="Site">
                    ${sources.map(x => `<option value="${x}" ${x === s.source ? 'selected' : ''}>${x === 'hangar' ? 'Hangar' : 'Modrinth'}</option>`).join('')}</select>` : ''}
                <select id="addon-category" onchange="ServerApp.searchAddons()" class="${field}" aria-label="Category">
                    <option value="">All categories</option>
                    ${categories.map(c => `<option value="${esc(c.id)}" ${c.id === s.category ? 'selected' : ''}>${esc(c.label)}</option>`).join('')}</select>
                <select id="addon-sort" onchange="ServerApp.searchAddons()" class="${field}" aria-label="Sort">
                    <option value="">${s.q ? 'Best match' : 'Most downloaded'}</option>
                    ${sorts.filter(x => s.q || x.id !== 'downloads').map(x => `<option value="${esc(x.id)}" ${x.id === s.sort ? 'selected' : ''}>${esc(x.label)}</option>`).join('')}</select>
                <button class="px-3 py-1.5 rounded text-sm bg-theme hover-bg-theme text-white">Search</button>
                ${home ? '' : `<button type="button" onclick="ServerApp.clearAddonSearch()" class="px-3 py-1.5 rounded text-sm bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white">Back to the catalog</button>`}
            </form>
            ${chips}
            ${(messages || []).length ? `<div class="${card} p-3 text-sm space-y-1 text-gray-800 dark:text-gray-200">${messages.map(m => `<p>${esc(m)}</p>`).join('')}</div>` : ''}
            ${changed ? `<div class="p-3 rounded text-sm bg-blue-50 dark:bg-blue-900/30 border border-blue-300 dark:border-blue-800 text-gray-900 dark:text-gray-100">Restart the server to load your changes. <button onclick="ServerApp.sendPower('restart')" class="underline text-theme">Restart now</button></div>` : ''}
            ${this.addonDetailCard()}
            ${home ? this.addonBundles() + this.addonGroups(updates) : ''}
            <h4 class="font-bold text-gray-900 dark:text-white">${resultsTitle}${s.total && !home ? ` <span class="${note} font-normal">${s.total} found</span>` : ''}</h4>
            ${s.error ? `<p class="text-sm text-red-500">${esc(s.error)}</p>` : ''}
            <div class="${card}">${rows || `<p class="p-4 text-sm text-gray-500 dark:text-gray-400">${s.loading ? 'Searching…' : `No ${noun} found for this Minecraft version.`}</p>`}</div>
            ${s.hits.length && s.hits.length < (s.total || 0) ? `<button onclick="ServerApp.searchAddons(true)" class="px-3 py-1.5 rounded text-sm bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white" ${s.loading ? 'disabled' : ''}>${s.loading ? 'Loading…' : 'More'}</button>` : ''}
            <p class="${note}">Only ${noun} with a build for ${loader} ${esc(d.minecraft || '')} that run on a server are listed (the starter set marks the ones not updated yet). Click one for details. Install picks the newest release build, checks its hash, and installs what it needs${d.kind === 'fabric' ? ' (such as Fabric API)' : ''} too.</p>`;
    },

    // After an install, every view that shows "Installed" is out of date
    addonsInstalled() {
        this.addonsChanged[this.activeServer.name] = true;
        this.addonUpdates = null;
        if (this.addonDetail && this.addonDetail.data) this.openAddonDetail(this.addonDetail.source, this.addonDetail.project);
        this.loadAddonCatalog();
    },

    async installFromCatalog(source, project, title) {
        const s = this.addonSearch;
        this.renderAddonBrowser([`Installing ${title}…`]);
        const res = await api(this.addonApi('install'), {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ source, project })
        });
        let messages;
        if (!res.ok) messages = [`⛔ ${title}: ${await this.apiError(res)}`];
        else {
            const r = await res.json();
            messages = r.installed.map(i => `✅ ${i.name || i.file} ${i.version || ''}${i.channel && i.channel !== 'release' ? ` (${i.channel})` : ''}`
                + (i.fits === false ? ' — made for a different Minecraft version' : '')).concat(r.notes.map(n => `⚠️ ${n}`));
            if (s) s.hits.forEach(h => { if (h.project === project || r.installed.some(i => i.project === h.project)) h.installed = true; });
            this.addonsInstalled();
        }
        this.renderAddonBrowser(messages);
    },

    async installBundle(bundle, title) {
        const backup = this.bundleBackup !== false;
        if (!await rpConfirm(`Install the ${title} bundle on ${this.activeServer.name}?${backup ? ' The world is backed up first.' : ''} `
            + `Restart the server afterwards to load them.`)) return;
        this.renderAddonBrowser([`Installing ${title}${backup ? ' (backing up the world first)' : ''}…`]);
        const res = await api(this.addonApi('bundle'), {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ bundle, backup })
        });
        let messages;
        if (!res.ok) messages = [`⛔ ${title}: ${await this.apiError(res)}`];
        else {
            const r = await res.json();
            messages = [];
            if (r.backup) messages.push(`💾 World backed up (${r.backup}).`);
            messages = messages.concat(r.installed.map(i => `✅ ${i.name || i.file} ${i.version || ''}`))
                .concat(r.skipped.length ? [`Already installed: ${r.skipped.join(', ')}`] : [])
                .concat(r.failed.map(f => `⛔ ${f.project}: ${f.error}`))
                .concat(r.notes.map(n => `⚠️ ${n}`));
            if (!r.installed.length && !r.failed.length) messages.push('Nothing to install: everything in it is already here.');
            if (r.installed.length) this.addonsInstalled();
        }
        this.renderAddonBrowser(messages);
    },

    async dropOnAddons(fileList) {
        const box = document.getElementById('upload-progress');
        const messages = await this.installAddons(fileList, box);
        await this.loadAddons();
        this.renderAddons(messages);
    },

    async toggleAddon(item, enabled) {
        const res = await api(this.addonsUrl().replace(/\?.*$/, '') + '/toggle', {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ item, enabled })
        });
        if (!res.ok) return alert(await this.apiError(res));
        this.addonsChanged[this.activeServer.name] = true;
        this.loadAddons();
    },

    async removeAddon(item, label) {
        if (!await rpConfirm(`Remove ${label} from ${this.activeServer.name}? The file is deleted.`)) return;
        const res = await api(this.addonsUrl({ item }), { method: 'DELETE' });
        if (!res.ok) return alert(await this.apiError(res));
        this.addonsChanged[this.activeServer.name] = true;
        this.loadAddons();
    },

    // Drag and drop onto the Files and Mods/Plugins tabs (set up once)
    setupDropZones() {
        const zone = (id, onDrop) => {
            const el = document.getElementById(id);
            if (!el) return;
            let depth = 0;
            const on = v => el.classList.toggle('ring-4', v);
            el.addEventListener('dragenter', e => { if (e.dataTransfer.types.includes('Files')) { e.preventDefault(); depth++; on(true); } });
            el.addEventListener('dragover', e => { if (e.dataTransfer.types.includes('Files')) e.preventDefault(); });
            el.addEventListener('dragleave', () => { if (--depth <= 0) { depth = 0; on(false); } });
            el.addEventListener('drop', e => {
                e.preventDefault(); depth = 0; on(false);
                if (e.dataTransfer.files.length) onDrop(e.dataTransfer.files);
            });
        };
        zone('tab-files', files => this.dropOnFiles(files));
        zone('tab-addons', files => this.dropOnAddons(files));
    },

    // Files tab: mods, plugins and packs dropped at the top or in their folder are installed
    // (sorted and checked); everything else is uploaded into the folder you're in.
    async dropOnFiles(fileList) {
        const kind = this.addonKind(this.activeServer);
        const folder = this.isPluginKind(kind) ? 'plugins' : this.MOD_KINDS.includes(kind) ? 'mods' : undefined;
        const asAddon = f => {
            const n = f.name.toLowerCase();
            if (kind === 'bedrock') return n.endsWith('.mcpack') || n.endsWith('.mcaddon');
            return !!folder && n.endsWith('.jar') && (this.filesPath === '' || this.filesPath === folder);
        };
        const all = Array.from(fileList);
        const addons = all.filter(asAddon), plain = all.filter(f => !asAddon(f));
        const status = document.getElementById('files-status');
        let messages = [];
        if (addons.length) {
            messages = await this.installAddons(addons, status);
        }
        this.filesNotice = messages;          // shown once, above the list, by renderFiles
        if (plain.length) await this.uploadFiles(plain);
        else await this.loadFiles(this.filesPath);
    },

    async checkRestore(button) {
        button.disabled = true;
        button.innerText = 'Checking…';
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/backups/check`, { method: 'POST' });
        if (!res.ok) { button.disabled = false; button.innerText = 'Check the newest backup now'; return alert(await this.apiError(res)); }
        this.loadBackups();
    },

    renderBackups() {
        const info = this.backupInfo;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const s = info.schedule;
        const isAdmin = this.currentUser && this.currentUser.role === 'admin';
        const card = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-5 shadow-sm';
        const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
        const freqOptions = Object.entries(info.frequencies)
            .map(([id, label]) => `<option value="${esc(id)}" ${id === s.frequency ? 'selected' : ''}>${esc(label)}</option>`).join('');
        const kindLabel = { scheduled: 'Scheduled', manual: 'Manual', 'pre-restore': 'Before restore', 'pre-change': 'Before mod changes', 'pre-update': 'Before update', 'pre-convert': 'Before type change' };

        let last = '';
        if (info.last) {
            const when = new Date(info.last.at * 1000).toLocaleString();
            last = info.last.ok
                ? `<p class="text-xs text-gray-500 dark:text-gray-400">Last backup: ${esc(when)}${info.last.consistent === false
                    ? ' <span class="text-yellow-600 dark:text-yellow-500">(copied while the server was writing: see the console)</span>' : ''}</p>`
                : `<p class="text-xs text-red-500">Last backup failed (${esc(when)}): ${esc(info.last.error)}</p>`;
        }
        // 1.38.2: does the newest backup really restore? (checked weekly, core/restoretest.py)
        const rt = info.restore_test;
        const rtLine = info.backups.length ? (rt
            ? (rt.ok
                ? `<p class="text-xs text-green-600 dark:text-green-400">✓ Restore check passed ${esc(new Date(rt.t * 1000).toLocaleString())}: ${esc(rt.file)} opens, has its world (${esc((rt.worlds || []).join(', '))}) and a readable level.dat.</p>`
                : `<p class="text-xs text-red-500">✗ Restore check failed ${esc(new Date(rt.t * 1000).toLocaleString())}: ${esc(rt.file)}. ${esc(rt.error)} Make a new backup.</p>`)
            : '<p class="text-xs text-gray-500 dark:text-gray-400">The newest backup is checked once a week to make sure it restores. Not checked yet.</p>')
            + (isAdmin ? ' <button onclick="ServerApp.checkRestore(this)" class="text-xs underline text-theme">Check the newest backup now</button>' : '') : '';
        const javaNoRcon = this.activeServer.edition === 'Java' && !/^\d+$/.test(String(this.activeServer.rcon_port || ''));

        const rows = info.backups.map(b => `
            <tr class="border-t border-gray-200 dark:border-gray-700">
                <td class="rp-card-head py-2 pr-3 whitespace-nowrap">${esc(new Date(b.created * 1000).toLocaleString())}</td>
                <td class="py-2 pr-3" data-label="Type">${esc(kindLabel[b.kind] || b.kind)}</td>
                <td class="py-2 pr-3 whitespace-nowrap" data-label="Made by" title="The server software that last wrote this backup's world">${b.made_by ? esc(b.made_by.label) : '<span class="text-gray-400">not recorded</span>'}</td>
                <td class="py-2 pr-3 text-right whitespace-nowrap" data-label="Size">${esc(this.formatSize(b.size))}</td>
                <td class="rp-card-actions py-2 text-right whitespace-nowrap">
                    <a href="${apiUrl(`/api/servers/${encodeURIComponent(this.activeServer.name)}/backups/${encodeURIComponent(b.file)}`)}" class="px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white" title="Download">⬇</a>
                    ${isAdmin ? `<button onclick="ServerApp.restoreBackup('${esc(b.file)}')" class="px-2 py-1 rounded bg-yellow-600 hover:bg-yellow-700 text-white" title="Restore this world">Restore</button>
                    <button onclick="ServerApp.deleteBackup('${esc(b.file)}')" class="px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-red-700 hover:text-white text-gray-900 dark:text-white" title="Delete">🗑</button>` : ''}
                </td>
            </tr>`).join('');

        document.getElementById('backups-content').innerHTML = `
            <div class="${card} max-w-xl">
                <div class="flex items-center justify-between mb-3">
                    <p class="text-sm font-bold text-gray-900 dark:text-white">Schedule</p>
                    <label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300">
                        <input type="checkbox" id="backup-enabled" ${s.enabled ? 'checked' : ''}> Automatic backups
                    </label>
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-2 mb-3">
                    <select id="backup-frequency" aria-label="How often to back up" class="${field}">${freqOptions}</select>
                    <input type="time" id="backup-time" aria-label="Time of day to back up" value="${esc(s.time)}" class="${field}" title="Time of day on the server${info.timezone ? ` (${esc(info.timezone)})` : ''}">
                    <label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300">Keep
                        <input type="number" id="backup-keep" min="1" max="365" value="${esc(s.keep)}" class="${field} w-20"></label>
                </div>
                <label class="flex flex-wrap items-center gap-2 text-sm text-gray-700 dark:text-gray-300 mb-3">Also delete them after
                    <input type="number" id="backup-keep-days" min="0" max="3650" value="${s.keep_days ? esc(s.keep_days) : ''}" placeholder="never" class="${field} w-24"> days</label>
                <p class="text-xs text-gray-500 dark:text-gray-400 mb-3">The time is the server's clock${info.timezone ? ` (${esc(info.timezone)})` : ''}, not your browser's. Runs as a systemd timer, so backups happen even while the panel is stopped. Only scheduled backups are pruned to the number (and age) kept, and the newest one always stays; manual ones stay until you delete them.</p>
                ${info.next_run && s.enabled ? `<p class="text-xs text-gray-500 dark:text-gray-400 mb-2">Next backup: ${esc(info.next_run)}</p>` : ''}
                ${last}
                ${rtLine}
                <div class="flex flex-wrap gap-2 mt-3">
                    <button onclick="ServerApp.saveBackupSchedule(this)" class="bg-theme hover-bg-theme text-white px-4 py-2 rounded font-bold text-sm">Save schedule</button>
                    <button onclick="ServerApp.backupNow(this)" class="bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white px-4 py-2 rounded font-bold text-sm">Back up now</button>
                </div>
                ${javaNoRcon ? `<p class="text-xs text-yellow-600 dark:text-yellow-500 mt-3">RCON isn't set up for this server, so backups taken while it runs copy files it may be writing. Open the Live Chat tab once to set RCON up.</p>` : ''}
            </div>
            <div class="${card}">
                <div class="flex flex-wrap gap-x-3 items-center justify-between mb-2">
                    <p class="text-sm font-bold text-gray-900 dark:text-white">Backups</p>
                    <p class="text-xs text-gray-500 dark:text-gray-400 break-all" title="${esc(info.directory)}">${info.backups.length} · ${esc(this.formatSize(info.total_size))} in ${esc(info.directory)}</p>
                </div>
                ${info.backups.length ? `
                <div class="overflow-x-auto -mx-3 sm:mx-0"><table class="rp-cards w-full text-sm text-gray-700 dark:text-gray-300">
                    <thead><tr class="text-left text-xs text-gray-500 dark:text-gray-400"><th class="pb-1">Taken</th><th class="pb-1">Type</th><th class="pb-1">Made by</th><th class="pb-1 text-right">Size</th><th><span class="sr-only">Actions</span></th></tr></thead>
                    <tbody>${rows}</tbody>
                </table></div>
                <p class="text-xs text-gray-500 dark:text-gray-400 mt-3">Restore replaces the current world with the backup's. The server is stopped while that happens, and the world it replaces is saved first as a "Before restore" backup. A world made by a newer Minecraft version than the server runs isn't restored, because the older version would damage it.</p>`
                : `<p class="text-sm text-gray-500 dark:text-gray-400">No backups yet.</p>`}
            </div>
            <div id="backup-copies-box"></div>
            <div id="offsite-box"></div>`;
    },

    async saveBackupSchedule(button) {
        const body = {
            enabled: document.getElementById('backup-enabled').checked,
            frequency: document.getElementById('backup-frequency').value,
            time: document.getElementById('backup-time').value,
            keep: parseInt(document.getElementById('backup-keep').value, 10) || 0,
            keep_days: parseInt(document.getElementById('backup-keep-days').value, 10) || 0,
        };
        button.disabled = true;
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/backups/schedule`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
        });
        button.disabled = false;
        if (!res.ok) return alert(`Couldn't save the schedule: ${await this.apiError(res)}`);
        this.loadBackups();
    },

    // --- 1.25: Start at boot. Off: the server stays stopped after the machine starts, until
    // someone starts it (here, a schedule or the API). Hidden on a node older than 1.25 (404).
    async loadBoot() {
        const card = document.getElementById('boot-card');
        if (!this.activeServer) return;
        const name = this.activeServer.name;
        const res = await api(`/api/servers/${encodeURIComponent(name)}/boot`);
        if (!this.activeServer || this.activeServer.name !== name) return;
        if (res.status === 404) { card.classList.add('hidden'); return; }
        card.classList.remove('hidden');
        const box = document.getElementById('boot-content');
        if (!res.ok) {
            box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`;
            return;
        }
        const info = await res.json();
        const may = this.isAdmin() || (this.activeServer.perms || []).includes('settings');
        box.innerHTML = `
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-5 max-w-xl shadow-sm">
                <label class="flex items-start gap-3 text-sm text-gray-700 dark:text-gray-300">
                    <input type="checkbox" id="boot-enabled" class="mt-1" ${info.enabled ? 'checked' : ''} ${may ? '' : 'disabled'}
                        onchange="ServerApp.saveBoot(this)">
                    <span><span class="font-bold text-gray-900 dark:text-white">Start this server when the machine starts</span><br>
                    <span class="text-xs text-gray-500 dark:text-gray-400">Turn it off for a server you only run now and then: after a reboot it stays stopped until you start it. Start, Stop and Restart, schedules and restarts after a crash work as before.</span></span>
                </label>
                ${info.sleep ? `<p class="text-xs text-blue-600 dark:text-blue-400 mt-3">☾ Sleep mode is on, so the machine never starts this server by itself. ${info.enabled ? 'After a reboot it goes to sleep and starts when a player joins.' : 'After a reboot it stays stopped, and doesn\'t wake until you start it.'}</p>` : ''}
            </div>`;
    },

    async saveBoot(box) {
        const enabled = box.checked;
        box.disabled = true;
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/boot`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ enabled })
        });
        box.disabled = false;
        if (!res.ok) alert(`Couldn't change Start at boot: ${await this.apiError(res)}`);
        this.loadBoot();
    },

    // 1.26: a server's lamp in lists: green running, a blue moon asleep (sleep mode), grey stopped
    lamp(srv) {
        if (srv.status !== 'online' && srv.sleeping) {
            return '<span class="text-blue-600 dark:text-blue-400" title="Asleep: starts when a player joins">☾</span>';
        }
        return `<span class="${srv.status === 'online' ? 'rp-lamp-on' : 'rp-lamp-off'}">●</span>`;
    },

    // --- 1.26: Sleep mode. Stops the server after N minutes with nobody on; the panel then
    // answers on its port and starts it when someone joins. Hidden on a node older than 1.26 (404).
    async loadSleep() {
        const card = document.getElementById('sleep-card');
        if (!this.activeServer) return;
        const name = this.activeServer.name;
        const res = await api(`/api/servers/${encodeURIComponent(name)}/sleep`);
        if (!this.activeServer || this.activeServer.name !== name) return;
        if (res.status === 404) { card.classList.add('hidden'); return; }
        card.classList.remove('hidden');
        const box = document.getElementById('sleep-content');
        const esc = t => this.escapeHtml(String(t ?? ''));
        if (!res.ok) {
            box.innerHTML = `<p class="text-sm text-red-500">${esc(await this.apiError(res))}</p>`;
            return;
        }
        const s = await res.json();
        const perms = this.activeServer.perms || [];
        const may = this.isAdmin() || perms.includes('settings');
        const mayPower = this.isAdmin() || perms.includes('power');
        const java = this.activeServer.edition === 'Java';
        const nethernet = !java && this.activeServer.transport === 'nethernet';
        const when = t => new Date(t * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        let state = '';
        if (s.enabled) {
            if (s.state === 'asleep') {
                state = `<p class="text-sm"><span class="text-blue-600 dark:text-blue-400 font-bold">☾ Asleep</span>${s.since ? ' since ' + esc(when(s.since)) : ''}. `
                    + (s.listening ? `The panel answers on port ${esc(this.activeServer.port)} and starts the server when a player joins.`
                                   : `<span class="text-red-500">It can't wake right now: ${esc(s.error || 'the panel isn\'t listening on its port')}.</span> The panel tries again every 30 seconds.`)
                    + '</p>';
            } else if (s.state === 'awake' && s.empty_since) {
                state = `<p class="text-sm">Running. Nobody has played since ${esc(when(s.empty_since))}: it goes to sleep at ${esc(when(s.empty_since + s.minutes * 60))} unless someone joins.</p>`;
            } else if (s.state === 'awake') {
                state = '<p class="text-sm">Running. It goes to sleep once nobody has played for the time below.</p>';
            } else {
                state = '<p class="text-sm">Stopped. It doesn\'t wake when a player joins until you start it, or press <b>Sleep now</b>.</p>';
            }
        }
        const why = s.why_not ? `<p class="text-sm text-yellow-600 dark:text-yellow-400 mt-2">${esc(s.why_not)}</p>` : '';
        box.innerHTML = `
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-5 max-w-xl shadow-sm space-y-3">
                <label class="flex items-start gap-3 text-sm text-gray-700 dark:text-gray-300">
                    <input type="checkbox" id="sleep-enabled" class="mt-1" ${s.enabled ? 'checked' : ''} ${may && (s.enabled || !s.why_not) ? '' : 'disabled'}
                        onchange="ServerApp.saveSleep()">
                    <span><span class="font-bold text-gray-900 dark:text-white">Sleep when nobody is playing</span><br>
                    <span class="text-xs text-gray-500 dark:text-gray-400">Saves memory and CPU: the server stops after the time below with nobody on, and starts again when someone joins. ${java
                        ? 'The server list shows it as sleeping; joining starts it and tells the player to join again in about 30 seconds.'
                        : nethernet ? 'The first try to join starts it; the player joins again once it runs (about 30 seconds). Minecraft can\'t show it as sleeping in the server list.'
                        : 'The server list shows it as sleeping; the first try to join starts it, then the player joins again (about 30 seconds).'}
                    It doesn't start at boot while this is on: it goes to sleep instead (if Start at Boot is on).</span></span>
                </label>
                <label class="flex flex-wrap items-center gap-2 text-sm text-gray-700 dark:text-gray-300">After
                    <input type="number" id="sleep-minutes" min="${s.min}" max="${s.max}" value="${s.minutes}" ${may ? '' : 'disabled'}
                        class="w-24 p-2 rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 text-gray-900 dark:text-white">
                    minutes with nobody on
                    ${may && s.enabled ? '<button type="button" onclick="ServerApp.saveSleep()" class="px-3 py-2 rounded text-xs font-bold text-white bg-gray-500 hover:bg-gray-600">Save</button>' : ''}
                </label>
                ${state}
                ${s.enabled && mayPower && s.state !== 'asleep' ? '<button type="button" onclick="ServerApp.sleepNow(this)" class="px-3 py-2 rounded text-xs font-bold text-white bg-blue-600 hover:bg-blue-700">☾ Sleep now</button>' : ''}
                ${why}
            </div>`;
    },

    async saveSleep() {
        const enabled = document.getElementById('sleep-enabled').checked;
        const minutes = parseInt(document.getElementById('sleep-minutes').value, 10);
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/sleep`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled, minutes: Number.isFinite(minutes) ? minutes : null })
        });
        if (!res.ok) alert(`Couldn't change sleep mode: ${await this.apiError(res)}`);
        this.loadSleep();
        this.loadBoot();
    },

    async sleepNow(button) {
        const srv = this.activeServer;
        if (srv.status === 'online' && !await rpConfirm(`Put ${srv.name} to sleep now? It stops (players on it are disconnected) and starts again when someone joins.`)) return;
        button.disabled = true;
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/sleep/now`, { method: 'POST' });
        if (!res.ok) alert(`Couldn't put it to sleep: ${await this.apiError(res)}`);
        setTimeout(() => { this.loadSleep(); this.loadServers(); }, 3000);
    },

    // Opening hours (1.39): days and times the server is up; it starts and stops by itself
    async loadHours() {
        const card = document.getElementById('hours-card');
        if (!this.activeServer) return;
        const name = this.activeServer.name;
        const res = await api(`/api/servers/${encodeURIComponent(name)}/hours`);
        if (!this.activeServer || this.activeServer.name !== name) return;
        if (res.status === 404) { card.classList.add('hidden'); return; }
        card.classList.remove('hidden');
        const box = document.getElementById('hours-content');
        if (!res.ok) {
            box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`;
            return;
        }
        this.hoursInfo = await res.json();
        this.hoursRows = this.hoursInfo.hours.rows.map(r => ({ days: [...r.days], start: r.start, stop: r.stop }));
        this.renderHours();
    },

    renderHours() {
        const info = this.hoursInfo, s = info.hours, box = document.getElementById('hours-content');
        const esc = t => this.escapeHtml(String(t ?? ''));
        const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
        const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
        const tz = info.timezone ? ` (${esc(info.timezone)})` : '';
        const rows = this.hoursRows.map((r, i) => `
            <div class="hours-row mb-3 pb-3 border-b border-gray-200 dark:border-gray-700" data-row="${i}">
                <div class="flex flex-wrap gap-1 mb-2" role="group" aria-label="Days">
                    ${days.map((d, n) => `<label class="flex items-center gap-1 text-xs text-gray-700 dark:text-gray-300 border border-gray-300 dark:border-gray-600 rounded px-2 py-1 cursor-pointer">
                        <input type="checkbox" class="hours-day" value="${n}" ${r.days.includes(n) ? 'checked' : ''}> ${d}</label>`).join('')}
                </div>
                <div class="flex flex-wrap items-center gap-2">
                <input type="time" class="hours-start ${field}" value="${esc(r.start)}" aria-label="Opens at" title="Opens at${tz}">
                <span class="text-sm text-gray-500">to</span>
                <input type="time" class="hours-stop ${field}" value="${esc(r.stop)}" aria-label="Closes at" title="Closes at${tz}">
                ${this.hoursRows.length > 1 ? `<button type="button" onclick="ServerApp.removeHoursRow(${i})" class="text-xs text-red-600 dark:text-red-400 hover:underline">Remove</button>` : ''}
                </div>
            </div>`).join('');
        const warnOptions = info.warn_choices
            .map(m => `<option value="${m}" ${m === s.warn ? 'selected' : ''}>${m ? `Warn players ${m} min before closing` : 'No warning before closing'}</option>`).join('');
        const when = t => t ? new Date(t * 1000).toLocaleString([], { weekday: 'short', hour: '2-digit', minute: '2-digit' }) : '';
        const now = !s.enabled ? '' : info.open ? `Open now, closes ${esc(when(info.next_close))}.` : `${esc(info.closed || 'Closed now')}.`;
        const javaNoRcon = this.activeServer.edition === 'Java' && !/^\d+$/.test(String(this.activeServer.rcon_port || ''));
        box.innerHTML = `
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-5 max-w-2xl shadow-sm">
                <div class="flex items-center justify-between mb-3">
                    <p class="text-sm text-gray-600 dark:text-gray-300">Start and stop the server by itself on these days and times. Outside them it stays closed: sleep mode, its join page and Discord /start say when it opens.</p>
                    <label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 whitespace-nowrap ml-3">
                        <input type="checkbox" id="hours-enabled" ${s.enabled ? 'checked' : ''}> On
                    </label>
                </div>
                <div id="hours-rows">${rows}</div>
                ${this.hoursRows.length < info.max_rows ? `<button type="button" onclick="ServerApp.addHoursRow()" class="text-sm text-theme hover:underline mb-3">+ Add hours</button>` : ''}
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-3">
                    <select id="hours-warn" class="${field}">${warnOptions}</select>
                </div>
                <label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 mb-1"><input type="checkbox" id="hours-show" ${s.show ? 'checked' : ''}> Show the hours on its join page and in Discord</label>
                <label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 mb-3"><input type="checkbox" id="hours-backup" ${s.backup ? 'checked' : ''}> Back up after each scheduled stop</label>
                <p class="text-xs text-gray-500 dark:text-gray-400 mb-2">Times are the server's clock${tz}. A closing time earlier than the opening time runs past midnight. Pressing Start outside the hours starts it until the next closing time. Start at boot only starts it inside the hours.</p>
                ${now ? `<p class="text-sm text-gray-700 dark:text-gray-300 mb-2" id="hours-now">${now}</p>` : ''}
                ${javaNoRcon ? `<p class="text-xs text-yellow-600 dark:text-yellow-500 mb-2">RCON isn't set up for this server, so players can't be warned. Open the Live Chat tab once to set it up.</p>` : ''}
                <button onclick="ServerApp.saveHours(this)" class="bg-theme hover-bg-theme text-white px-4 py-2 rounded font-bold text-sm mt-1">Save hours</button>
            </div>`;
    },

    readHoursRows() {
        return [...document.querySelectorAll('#hours-rows .hours-row')].map(row => ({
            days: [...row.querySelectorAll('.hours-day:checked')].map(c => parseInt(c.value, 10)),
            start: row.querySelector('.hours-start').value,
            stop: row.querySelector('.hours-stop').value,
        }));
    },

    addHoursRow() {
        this.hoursRows = this.readHoursRows();
        this.hoursRows.push({ days: [], start: '18:00', stop: '21:00' });
        this.renderHours();
    },

    removeHoursRow(i) {
        this.hoursRows = this.readHoursRows();
        this.hoursRows.splice(i, 1);
        this.renderHours();
    },

    async saveHours(button) {
        const body = {
            enabled: document.getElementById('hours-enabled').checked,
            rows: this.readHoursRows(),
            warn: parseInt(document.getElementById('hours-warn').value, 10) || 0,
            show: document.getElementById('hours-show').checked,
            backup: document.getElementById('hours-backup').checked,
        };
        button.disabled = true;
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/hours`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
        });
        button.disabled = false;
        if (!res.ok) return alert(`Couldn't save the opening hours: ${await this.apiError(res)}`);
        this.loadHours();
        this.loadBoot();
    },

    async loadRestarts() {
        if (!this.activeServer) return;
        const name = this.activeServer.name;
        const res = await api(`/api/servers/${encodeURIComponent(name)}/restarts`);
        if (!this.activeServer || this.activeServer.name !== name) return;
        const box = document.getElementById('restart-content');
        if (!res.ok) {
            box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`;
            return;
        }
        const info = await res.json();
        const esc = t => this.escapeHtml(String(t ?? ''));
        const s = info.schedule;
        const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
        const freqOptions = Object.entries(info.frequencies)
            .map(([id, label]) => `<option value="${esc(id)}" ${id === s.frequency ? 'selected' : ''}>${esc(label)}</option>`).join('');
        const warnOptions = info.warn_choices
            .map(m => `<option value="${m}" ${m === s.warn ? 'selected' : ''}>${m ? `${m} min warning` : 'No warning'}</option>`).join('');
        const tz = info.timezone ? ` (${esc(info.timezone)})` : '';
        const javaNoRcon = this.activeServer.edition === 'Java' && !/^\d+$/.test(String(this.activeServer.rcon_port || ''));
        box.innerHTML = `
            <div class="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-5 max-w-xl shadow-sm">
                <div class="flex items-center justify-between mb-3">
                    <p class="text-sm text-gray-600 dark:text-gray-300">Restart the server regularly, warning players in game first.</p>
                    <label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 whitespace-nowrap ml-3">
                        <input type="checkbox" id="restart-enabled" ${s.enabled ? 'checked' : ''}> On
                    </label>
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-2 mb-3">
                    <select id="restart-frequency" class="${field}">${freqOptions}</select>
                    <input type="time" id="restart-time" value="${esc(s.time)}" class="${field}" title="Time of day on the server${tz}">
                    <select id="restart-warn" class="${field}">${warnOptions}</select>
                </div>
                <p class="text-xs text-gray-500 dark:text-gray-400 mb-2">The time is the server's clock${tz}. Players see "Server restarts in N minutes" in chat, then again 1 minute and 10 seconds before. A stopped server stays stopped, and a restart waits for a running backup to finish.</p>
                ${info.next_restart && s.enabled ? `<p class="text-xs text-gray-500 dark:text-gray-400 mb-2">Next restart: ${esc(new Date(info.next_restart * 1000).toLocaleString())}</p>` : ''}
                ${javaNoRcon ? `<p class="text-xs text-yellow-600 dark:text-yellow-500 mb-2">RCON isn't set up for this server, so players can't be warned. Open the Live Chat tab once to set it up.</p>` : ''}
                <button onclick="ServerApp.saveRestartSchedule(this)" class="bg-theme hover-bg-theme text-white px-4 py-2 rounded font-bold text-sm mt-1">Save schedule</button>
            </div>`;
    },

    async saveRestartSchedule(button) {
        const body = {
            enabled: document.getElementById('restart-enabled').checked,
            frequency: document.getElementById('restart-frequency').value,
            time: document.getElementById('restart-time').value,
            warn: parseInt(document.getElementById('restart-warn').value, 10) || 0,
        };
        button.disabled = true;
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/restarts`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
        });
        button.disabled = false;
        if (!res.ok) return alert(`Couldn't save the restart schedule: ${await this.apiError(res)}`);
        this.loadRestarts();
    },

    async backupNow(button) {
        button.disabled = true;
        button.innerText = 'Backing up…';
        this.toggleConsole(true);
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/backups`, { method: 'POST' });
        if (!res.ok) alert(`Backup failed: ${await this.apiError(res)}`);
        else if (this.backupCopies && this.backupCopies.to) {
            // Copy it to the other member now, not at the master's next pass
            fetch(`/api/cluster/backup-copies/${encodeURIComponent(this.backupMember())}/${encodeURIComponent(this.activeServer.name)}/sync`, { method: 'POST' });
        }
        this.loadBackups();
    },

    async restoreBackup(file) {
        const b = this.backupInfo.backups.find(x => x.file === file);
        const when = b ? new Date(b.created * 1000).toLocaleString() : file;
        if (!await rpConfirm(`Replace ${this.activeServer.name}'s world with the backup from ${when}?\n\nThe server stops while this happens. The current world is saved first as a "Before restore" backup.`)) return;
        this.toggleConsole(true);
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/backups/${encodeURIComponent(file)}/restore`, { method: 'POST' });
        if (!res.ok) alert(`Restore failed: ${await this.apiError(res)}`);
        else alert('World restored.');
        this.loadBackups();
    },

    async deleteBackup(file) {
        if (!await rpConfirm(`Delete the backup ${file}? This can't be undone.`)) return;
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/backups/${encodeURIComponent(file)}`, { method: 'DELETE' });
        if (!res.ok) alert(`Delete failed: ${await this.apiError(res)}`);
        this.loadBackups();
    },

    // --- 1.16.11: copies on SSH or S3-compatible backup storage (Panel Settings → Backup storage) ---
    offsite: null,

    async loadOffsite() {
        const box = document.getElementById('offsite-box');
        if (!box || !this.activeServer) return;
        const name = this.activeServer.name;
        const res = await api(`/api/servers/${encodeURIComponent(name)}/offsite`);
        if (!this.activeServer || this.activeServer.name !== name) return;
        box.className = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-5 shadow-sm';
        if (res.status === 404 && (await res.clone().json().catch(() => ({}))).detail === 'Not Found') {
            box.innerHTML = `<p class="text-xs text-gray-500 dark:text-gray-400">Off-site copies need RedstonePanel 1.16.11 or later on ${this.escapeHtml(this.activeServer.node_name || 'this machine')}.</p>`;
            return;
        }
        if (!res.ok) {
            box.innerHTML = `<p class="text-sm text-red-500">Off-site copies: ${this.escapeHtml(await this.apiError(res))}</p>`;
            return;
        }
        this.offsite = await res.json();
        this.renderOffsite();
    },

    renderOffsite() {
        const box = document.getElementById('offsite-box');
        const v = this.offsite;
        if (!box || !v) return;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const isAdmin = this.currentUser && this.currentUser.role === 'admin';
        const onNode = !!(this.activeServer && this.activeServer.node);
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const btn = 'px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
        const kindLabel = { scheduled: 'Scheduled', manual: 'Manual' };
        const head = `<p class="text-sm font-bold text-gray-900 dark:text-white mb-1">Off-site copies</p>`;
        if (!v.targets.length) {
            box.innerHTML = `${head}<p class="${note}">A backup on the same disk doesn't survive losing the disk. Copy these backups to an SSH server (a NAS, another PC, a VPS) or S3-compatible storage (Backblaze B2, Wasabi, Cloudflare R2, MinIO, AWS S3)${onNode
                ? `: add the storage in Panel Settings → Backup storage on ${esc(this.activeServer.node_name || 'the node')}'s own panel, since each machine copies its own servers' backups.`
                : isAdmin ? ` under <button onclick="ServerApp.openPanelSettings('storage')" class="underline text-theme">Panel Settings → Backup storage</button>.` : '. An admin adds it under Panel Settings → Backup storage.'}</p>`;
            return;
        }
        const blocks = v.targets.map(t => {
            const st = t.status;
            let state = '';
            if (t.enabled && st) {
                const when = new Date(st.at * 1000).toLocaleString();
                state = st.ok
                    ? `<p class="${note}">Last checked ${esc(when)}: every backup it keeps has its copy${st.last_copied_at ? `; last copied ${esc(new Date(st.last_copied_at * 1000).toLocaleString())}` : ''}.</p>`
                    : `<p class="text-xs text-red-500">Copying failed (${esc(when)}): ${esc(st.error)}</p>`;
            } else if (t.enabled) {
                state = `<p class="${note}">Not copied yet: the first copy starts within a few minutes.</p>`;
            }
            const rows = t.copies.map(c => `
                <tr class="border-t border-gray-200 dark:border-gray-700">
                    <td class="rp-card-head py-2 pr-3 whitespace-nowrap">${esc(new Date(c.created * 1000).toLocaleString())}</td>
                    <td class="py-2 pr-3" data-label="Type">${esc(kindLabel[c.kind] || c.kind)}</td>
                    <td class="py-2 pr-3 text-right whitespace-nowrap" data-label="Size">${esc(this.formatSize(c.size))}</td>
                    <td class="rp-card-actions py-2 text-right whitespace-nowrap">${isAdmin ? `
                        <button onclick="ServerApp.restoreOffsite(${this.jsArg(t.id)}, ${this.jsArg(c.file)})" class="px-2 py-1 rounded bg-yellow-600 hover:bg-yellow-700 text-white" title="Download it, check it, and restore its world">Restore</button>
                        <button onclick="ServerApp.deleteOffsite(${this.jsArg(t.id)}, ${this.jsArg(c.file)})" class="${btn} hover:bg-red-700 hover:text-white" title="Delete this copy">🗑</button>` : ''}</td>
                </tr>`).join('');
            const retention = `keeps ${esc(t.keep)} scheduled${t.keep_days ? `, at most ${esc(t.keep_days)} days old` : ''}, and every manual one`;
            return `<div class="border-t border-gray-200 dark:border-gray-700 pt-3 mt-3">
                <label class="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300 ${isAdmin ? 'cursor-pointer' : ''}">
                    <input type="checkbox" class="mt-1" ${t.enabled ? 'checked' : ''} ${isAdmin ? '' : 'disabled'} onchange="ServerApp.toggleOffsite(${this.jsArg(t.id)}, this.checked, this)">
                    <span>Copy to <b class="text-gray-900 dark:text-white">${esc(t.name)}</b> <span class="${note}">${t.type === 's3' ? 'S3' : 'SSH'} · <span class="break-all">${esc(t.where)}</span> · ${retention}</span></span>
                </label>
                ${state}
                ${t.error ? `<p class="text-xs text-red-500">Couldn't list the copies: ${esc(t.error)}</p>` : ''}
                ${t.copies.length ? `<div class="overflow-x-auto -mx-3 sm:mx-0 mt-2"><table class="rp-cards w-full text-sm text-gray-700 dark:text-gray-300">
                    <thead><tr class="text-left text-xs text-gray-500 dark:text-gray-400"><th class="pb-1">Taken</th><th class="pb-1">Type</th><th class="pb-1 text-right">Size</th><th><span class="sr-only">Actions</span></th></tr></thead>
                    <tbody>${rows}</tbody></table></div>` : t.enabled && !t.error ? `<p class="${note} mt-1">No copies there yet.</p>` : ''}
            </div>`;
        }).join('');
        const anyOn = v.targets.some(t => t.enabled);
        box.innerHTML = `${head}
            <p class="${note}">Copied after each scheduled or manual backup, checked with SHA-256 when it arrives and again before a restore. Copies run in the background, so a slow upload never holds the server up. Old scheduled copies are deleted there by the storage's own Keep; the newest copy always stays.</p>
            ${blocks}
            ${anyOn ? `<div class="flex flex-wrap gap-2 mt-3"><button onclick="ServerApp.offsiteCopyNow(this)" class="${btn} text-sm font-bold px-3 py-1.5">Copy now</button></div>` : ''}
            ${isAdmin && anyOn ? `<p class="${note} mt-2"><b>Restore</b> downloads the copy into the backups above, checks it, then restores its world as usual (the current world is saved first).</p>` : ''}`;
    },

    async toggleOffsite(tid, enabled, input) {
        input.disabled = true;
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/offsite/${encodeURIComponent(tid)}`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ enabled })
        });
        if (!res.ok) alert(`Couldn't change it: ${await this.apiError(res)}`);
        this.loadOffsite();
    },

    async offsiteCopyNow(button) {
        button.disabled = true;
        button.innerText = 'Copying…';
        this.toggleConsole(true);
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/offsite/sync`, { method: 'POST' });
        if (!res.ok) { alert(await this.apiError(res)); button.disabled = false; button.innerText = 'Copy now'; return; }
        setTimeout(() => this.loadOffsite(), 4000);
    },

    async restoreOffsite(tid, file) {
        const name = this.activeServer.name;
        if (!await rpConfirm(`Restore ${name}'s world from the off-site copy ${file}?\n\nThe copy is downloaded into this server's backups and checked first. Then the server stops while its world is replaced; the current world is saved first as a "Before restore" backup.`)) return;
        this.toggleConsole(true);
        const res = await api(`/api/servers/${encodeURIComponent(name)}/offsite/${encodeURIComponent(tid)}/fetch`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ file })
        });
        if (!res.ok) { alert(`Couldn't download the copy: ${await this.apiError(res)}`); return; }
        const got = await res.json();
        const r = await api(`/api/servers/${encodeURIComponent(name)}/backups/${encodeURIComponent(got.file)}/restore`, { method: 'POST' });
        if (!r.ok) alert(`The copy is in the backups list as ${got.file}, but restoring failed: ${await this.apiError(r)}`);
        else alert('World restored from the off-site copy.');
        this.loadBackups();
    },

    async deleteOffsite(tid, file) {
        if (!await rpConfirm(`Delete the off-site copy ${file}? This can't be undone.`)) return;
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/offsite/${encodeURIComponent(tid)}/${encodeURIComponent(file)}`, { method: 'DELETE' });
        if (!res.ok) alert(`Delete failed: ${await this.apiError(res)}`);
        this.loadOffsite();
    },

    // Import → From backup storage: a new server from a copy (the machine it came from is gone)
    async openStorageImport() {
        const box = document.getElementById('storage-import');
        if (!box) return;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const field = 'w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white text-sm mb-2';
        box.innerHTML = `<p class="text-xs text-gray-500">Loading…</p>`;
        const res = await fetch('/api/settings/backup-storage');
        if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${esc(await this.apiError(res))}</p>`; return; }
        const d = await res.json();
        if (!d.targets.length) {
            box.innerHTML = `<p class="text-xs text-gray-500">No backup storage yet. Add the storage the old machine copied to under <button onclick="ServerApp.openPanelSettings('storage')" class="underline text-theme">Panel Settings → Backup storage</button>, then come back here.</p>`;
            return;
        }
        box.innerHTML = `<select id="storage-import-target" onchange="ServerApp.browseStorage(this.value)" class="${field}">
                ${d.targets.map(t => `<option value="${esc(t.id)}">${esc(t.name)} (${esc(t.where)})</option>`).join('')}
            </select>
            <div id="storage-import-list"><p class="text-xs text-gray-500">Loading…</p></div>`;
        this.browseStorage(d.targets[0].id);
    },

    async browseStorage(tid) {
        const list = document.getElementById('storage-import-list');
        const esc = t => this.escapeHtml(String(t ?? ''));
        list.innerHTML = `<p class="text-xs text-gray-500">Loading…</p>`;
        const res = await fetch(`/api/settings/backup-storage/${encodeURIComponent(tid)}/browse`);
        if (!res.ok) { list.innerHTML = `<p class="text-sm text-red-500">${esc(await this.apiError(res))}</p>`; return; }
        const d = await res.json();
        this.storageCopies = d.copies;
        if (!d.copies.length) { list.innerHTML = `<p class="text-xs text-gray-500">No backups there.</p>`; return; }
        const field = 'w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white text-sm mb-2';
        list.innerHTML = `<select id="storage-import-copy" class="${field}">
                ${d.copies.map((c, i) => `<option value="${i}">${esc(c.server)} · ${esc(new Date(c.created * 1000).toLocaleString())} · ${esc(this.formatSize(c.size))} · from ${esc(c.panel)}${c.panel === d.panel_id ? ' (this machine)' : ''}</option>`).join('')}
            </select>
            <p class="text-xs text-gray-500 mb-2">The server gets its old name if it's free here. Its server software is downloaded again (a Java server at the same Minecraft version and type), then it starts.</p>
            <button onclick="ServerApp.importFromStorage(this)" class="w-full bg-blue-600 hover:bg-blue-700 py-2 rounded text-white font-bold transition">Import from backup storage</button>`;
    },

    async importFromStorage(button) {
        const tid = document.getElementById('storage-import-target').value;
        const c = this.storageCopies[parseInt(document.getElementById('storage-import-copy').value, 10)];
        if (!c) return;
        button.disabled = true;
        button.innerText = 'Downloading, checking and setting up…';
        this.toggleConsole(true);
        const res = await fetch(`/api/settings/backup-storage/${encodeURIComponent(tid)}/import`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ panel: c.panel, server: c.server, file: c.file })
        });
        if (!res.ok) {
            alert(`Import failed: ${await this.apiError(res)}`);
            button.disabled = false;
            button.innerText = 'Import from backup storage';
            return;
        }
        const r = await res.json();
        document.getElementById('modal-overlay').classList.add('hidden');
        alert(`Imported as ${r.name} (port ${r.port}).${r.old_port ? ` Its old port ${r.old_port} is in use here.` : ''}`);
        this.loadServers && this.loadServers();
    },

    // Panel Settings → Backup storage
    storage: null,
    storageEdit: null,

    async loadStorageSettings() {
        const box = document.getElementById('set-storage');
        if (!box) return;
        const res = await fetch('/api/settings/backup-storage');
        if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
        this.storage = await res.json();
        this.renderStorageSettings();
    },

    renderStorageSettings(message, ok) {
        const box = document.getElementById('set-storage');
        const d = this.storage;
        if (!box || !d) return;
        this.setBadge('storage', d.targets.length ? `${d.targets.length} place${d.targets.length === 1 ? '' : 's'}` : 'None', d.targets.length ? 'ok' : 'off');
        const esc = t => this.escapeHtml(String(t ?? ''));
        const note = 'text-xs text-gray-500 dark:text-gray-400';
        const small = 'text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white px-3 py-1.5 rounded font-bold transition';
        const rows = d.targets.map(t => `
            <div class="border border-gray-200 dark:border-gray-700 rounded p-3 mb-2">
                <div class="flex flex-wrap items-center justify-between gap-2">
                    <p class="text-sm text-gray-900 dark:text-white"><b>${esc(t.name)}</b> <span class="${note}">${t.type === 's3' ? 'S3' : 'SSH'} · <span class="break-all">${esc(t.where)}</span></span></p>
                    <div class="flex flex-wrap gap-1">
                        <button onclick="ServerApp.testStorage(${this.jsArg(t.id)}, this)" class="${small}">Test</button>
                        <button onclick="ServerApp.editStorage(${this.jsArg(t.id)})" class="${small}">Edit</button>
                        <button onclick="ServerApp.removeStorage(${this.jsArg(t.id)})" class="${small}">Remove</button>
                    </div>
                </div>
                <p class="${note} mt-1">${t.servers === 'all' ? 'Every server' : t.servers.length ? `${t.servers.length} server${t.servers.length === 1 ? '' : 's'}: ${esc(t.servers.join(', '))}` : 'No servers yet: tick it on a server\'s Backups tab'} ·
                    keeps ${t.keep_count ? `${esc(t.keep_count)} scheduled copies` : 'as many scheduled copies as each server keeps'}${t.keep_days ? `, at most ${esc(t.keep_days)} days old` : ''}</p>
                ${t.type === 'ssh' ? `<p class="${note} mt-1">Host key: ${t.host_key ? `<span class="font-mono break-all">${esc(t.host_key)}</span> <button onclick="ServerApp.forgetHostKey(${this.jsArg(t.id)})" class="underline text-theme">Forget host key</button>` : 'not seen yet (recorded on the first connection)'}</p>` : ''}
            </div>`).join('');
        box.innerHTML = `
            ${rows || `<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">No backup storage yet.</p>`}
            ${message ? `<p class="text-sm mb-2 ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'}">${esc(message)}</p>` : ''}
            ${d.public_key ? `<details class="mb-2"><summary class="text-sm cursor-pointer text-gray-700 dark:text-gray-300">This panel's SSH key</summary>
                <p class="${note} mt-1">For SSH storage, add this line to <span class="font-mono">~/.ssh/authorized_keys</span> of the user the panel signs in as there (one line, on that machine):</p>
                <textarea readonly rows="2" onclick="this.select()" class="w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-xs font-mono text-gray-900 dark:text-white mt-1">${esc(d.public_key)}</textarea>
            </details>` : `<p class="${note} mb-2">SSH storage needs the OpenSSH client${d.tools && d.tools.uses === 'sftp' ? '' : ' and rsync'}. ${esc((d.tools && d.tools.hint) || '')}</p>`}
            ${d.tools && !d.tools.rsync ? `<p class="text-xs text-yellow-600 dark:text-yellow-500 mb-2">rsync isn't installed, so SSH copies can't run. Install it with: <span class="font-mono">sudo apt install rsync</span></p>` : ''}
            <div id="storage-form">${this.storageEdit ? this.storageFormHtml(this.storageEdit) : `<button onclick="ServerApp.editStorage(null)" class="${small}">Add storage</button>`}</div>`;
    },

    storageFormHtml(t) {
        const esc = t => this.escapeHtml(String(t ?? ''));
        const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white mt-1';
        const label = 'text-xs text-gray-500 dark:text-gray-400';
        const small = 'text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white px-3 py-1.5 rounded font-bold transition';
        const s3 = t.type === 's3';
        const radio = (v, text) => `<label class="flex items-center gap-1 text-sm text-gray-700 dark:text-gray-300"><input type="radio" name="st-type" value="${v}" ${t.type === v ? 'checked' : ''} onchange="ServerApp.storageType(this.value)"> ${text}</label>`;
        return `<div class="border border-gray-300 dark:border-gray-600 rounded p-3">
            <p class="text-sm font-bold text-gray-900 dark:text-white mb-2">${t.id ? `Edit ${esc(t.name)}` : 'Add storage'}</p>
            ${t.id ? '' : `<div class="flex gap-4 mb-2">${radio('ssh', this.onWindows() ? 'SSH server (sftp)' : 'SSH server (rsync)')}${radio('s3', 'S3-compatible')}</div>`}
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <label class="${label} sm:col-span-2">Name<input id="st-name" value="${esc(t.name)}" placeholder="${s3 ? 'Backblaze B2' : 'NAS'}" class="${field}"></label>
                ${s3 ? `
                <label class="${label} sm:col-span-2">Endpoint<input id="st-endpoint" value="${esc(t.endpoint)}" placeholder="https://s3.eu-central-003.backblazeb2.com" class="${field} font-mono"></label>
                <label class="${label}">Bucket<input id="st-bucket" value="${esc(t.bucket)}" class="${field} font-mono"></label>
                <label class="${label}">Folder in the bucket (optional)<input id="st-prefix" value="${esc(t.prefix)}" placeholder="minecraft" class="${field} font-mono"></label>
                <label class="${label}">Region<input id="st-region" value="${esc(t.region || '')}" placeholder="us-east-1 (R2: auto)" class="${field} font-mono"></label>
                <label class="${label} flex items-end gap-2 pb-2"><input type="checkbox" id="st-path-style" ${t.path_style === false ? '' : 'checked'}> Path-style addresses (MinIO, most providers)</label>
                <label class="${label}">Access key<input id="st-access" autocomplete="off" placeholder="${t.id ? 'unchanged' : ''}" class="${field} font-mono"></label>
                <label class="${label}">Secret key<input id="st-secret" type="password" autocomplete="new-password" placeholder="${t.id ? 'unchanged' : ''}" class="${field} font-mono"></label>`
                : `
                <label class="${label}">Host<input id="st-host" value="${esc(t.host)}" placeholder="nas.lan or 192.168.1.20" class="${field} font-mono"></label>
                <label class="${label}">Port<input id="st-port" type="number" min="1" max="65535" value="${esc(t.port || 22)}" class="${field}"></label>
                <label class="${label}">User<input id="st-user" value="${esc(t.user)}" placeholder="backup" class="${field} font-mono"></label>
                <label class="${label}">Folder<input id="st-folder" value="${esc(t.folder || 'redstonepanel-backups')}" class="${field} font-mono"></label>`}
                <label class="${label}">Scheduled copies to keep<input id="st-keep" type="number" min="0" max="365" value="${esc(t.keep_count || '')}" placeholder="same as each server" class="${field}"></label>
                <label class="${label}">Delete copies after (days)<input id="st-days" type="number" min="0" max="3650" value="${esc(t.keep_days || '')}" placeholder="never" class="${field}"></label>
                <label class="${label} sm:col-span-2 flex items-center gap-2"><input type="checkbox" id="st-all" ${t.servers === 'all' ? 'checked' : ''}> Copy every server's backups (or choose on each server's Backups tab)</label>
            </div>
            ${this.setHint(s3 ? 'Give the key read, write, list and delete on the bucket only. The secret is kept on this machine (root only) and never shown again.'
                : 'The panel signs in with its own SSH key (above) and records the host key on the first connection, as ssh does. The folder is relative to that user\'s home unless it starts with /.' + (this.onWindows() ? ' That machine needs sha256sum (or shasum) to check copies.' : ' That machine needs rsync.'), s3 ? 'Which key to use' : 'How the panel signs in there', 'mt-2')}
            <p id="st-msg" class="hidden text-sm mt-2"></p>
            <div class="flex flex-wrap gap-2 mt-3">
                <button onclick="ServerApp.saveStorage(this)" class="bg-theme hover-bg-theme text-white px-3 py-1.5 rounded font-bold text-xs">Save</button>
                <button onclick="ServerApp.testStorage(null, this)" class="${small}">Test</button>
                <button onclick="ServerApp.storageEdit = null; ServerApp.renderStorageSettings()" class="${small}">Cancel</button>
            </div>
        </div>`;
    },

    editStorage(tid) {
        const t = tid ? this.storage.targets.find(x => x.id === tid) : null;
        this.storageEdit = t ? { ...t } : { type: 'ssh', servers: 'all', port: 22, folder: 'redstonepanel-backups' };
        this.renderStorageSettings();
        const el = document.getElementById('storage-form');
        if (el) el.scrollIntoView({ block: 'nearest' });
    },

    storageType(type) {
        this.storageEdit = { ...this.storageFields(), type, servers: this.storageEdit.servers };
        document.getElementById('storage-form').innerHTML = this.storageFormHtml(this.storageEdit);
    },

    storageFields() {
        const val = id => { const el = document.getElementById(id); return el ? el.value.trim() : ''; };
        const t = this.storageEdit || {};
        const f = { type: t.type, name: val('st-name'), keep_count: parseInt(val('st-keep'), 10) || 0,
                    keep_days: parseInt(val('st-days'), 10) || 0 };
        const all = document.getElementById('st-all');
        f.servers = all && all.checked ? 'all' : (t.servers === 'all' ? [] : (t.servers || []));
        if (t.type === 's3') {
            Object.assign(f, { endpoint: val('st-endpoint'), bucket: val('st-bucket'), prefix: val('st-prefix'),
                region: val('st-region'), access_key: val('st-access'), secret_key: val('st-secret'),
                path_style: !!(document.getElementById('st-path-style') || {}).checked });
        } else {
            Object.assign(f, { host: val('st-host'), port: parseInt(val('st-port'), 10) || 22, user: val('st-user'), folder: val('st-folder') });
        }
        return f;
    },

    storageMessage(text, ok) {
        const el = document.getElementById('st-msg');
        if (!el) return this.renderStorageSettings(text, ok);
        el.innerText = text;
        el.className = `text-sm mt-2 ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'}`;
    },

    async saveStorage(button) {
        const t = this.storageEdit;
        button.disabled = true;
        const res = await fetch(t.id ? `/api/settings/backup-storage/${encodeURIComponent(t.id)}` : '/api/settings/backup-storage', {
            method: t.id ? 'PUT' : 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(this.storageFields())
        });
        button.disabled = false;
        if (!res.ok) return this.storageMessage(await this.apiError(res), false);
        this.storage = await res.json();
        this.storageEdit = null;
        this.renderStorageSettings('Saved. Use Test to check it can write there.', true);
    },

    async testStorage(tid, button) {
        const old = button.innerText;
        button.disabled = true;
        button.innerText = 'Testing…';
        const body = tid ? { id: tid } : { id: this.storageEdit.id || null, fields: this.storageFields() };
        const res = await fetch('/api/settings/backup-storage/test', {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
        });
        button.disabled = false;
        button.innerText = old;
        if (!res.ok) return this.storageMessage(await this.apiError(res), false);
        const r = await res.json();
        const done = r.steps.length ? ` (${r.steps.join(', ')})` : '';
        const text = r.ok ? `It works: ${r.steps.join(', ')}.${r.host_key ? ` Host key ${r.host_key}.` : ''}` : `${r.error}${done ? ` Done before that: ${r.steps.join(', ')}.` : ''}`;
        if (tid) {
            await this.loadStorageSettings();
            this.renderStorageSettings(text, r.ok);
        } else {
            this.storageMessage(text, r.ok);
        }
    },

    async removeStorage(tid) {
        const t = this.storage.targets.find(x => x.id === tid);
        if (!await rpConfirm(`Remove the backup storage ${t ? t.name : tid}?\n\nNo more copies go there. The copies already there stay there; delete them on the storage itself if you want them gone.`)) return;
        const res = await fetch(`/api/settings/backup-storage/${encodeURIComponent(tid)}`, { method: 'DELETE' });
        if (!res.ok) return this.renderStorageSettings(await this.apiError(res), false);
        this.storage = await res.json();
        this.renderStorageSettings('Removed.', true);
    },

    async forgetHostKey(tid) {
        if (!await rpConfirm('Forget the host key recorded for this storage?\n\nOnly do this if that machine was reinstalled or its SSH keys changed on purpose: the next connection accepts whatever key it finds then.')) return;
        const res = await fetch(`/api/settings/backup-storage/${encodeURIComponent(tid)}/forget-host-key`, { method: 'POST' });
        if (!res.ok) return this.renderStorageSettings(await this.apiError(res), false);
        this.storage = await res.json();
        this.renderStorageSettings('Host key forgotten. Use Test to connect and record the new one.', true);
    },

    // --- Found servers: Minecraft servers on this machine that the panel doesn't manage ---
    foundServers: [],
    takenOver: [],
    foundNotes: [],
    foundLooked: false,       // true once the panel has answered, so "none found" isn't shown too early

    async loadFoundServers(message, ok) {
        try {
            const res = this.isAdmin() ? await fetch('/api/found-servers') : { ok: false };
            const d = res.ok ? await res.json() : {};
            this.foundServers = d.servers || [];
            this.takenOver = d.taken_over || [];
            this.foundNotes = d.noticed || [];
            this.foundLooked = res.ok;
        } catch (e) {
            this.foundServers = [];
            this.takenOver = [];
            this.foundNotes = [];
            this.foundLooked = false;
        }
        const box = document.getElementById('found-servers');
        if (box) box.innerHTML = this.foundServersHtml(message, ok);
        return this.foundServers;
    },

    foundServersHtml(message, ok) {
        if (this.deployNode || !(this.foundLooked || this.foundServers.length || this.takenOver.length || message)) return '';
        const esc = t => this.escapeHtml(t == null ? '' : String(t));
        const button = 'px-3 py-1 rounded text-sm font-bold whitespace-nowrap disabled:opacity-50';
        const rows = this.foundServers.map((f, i) => `
                <div class="p-2 mb-2 rounded border border-gray-200 dark:border-gray-700 flex flex-col sm:flex-row sm:items-center gap-2">
                    <div class="flex-1 min-w-0">
                        <div class="text-sm text-gray-900 dark:text-white"><b>${esc(f.edition)}${f.version ? ' ' + esc(f.version) : ''}</b> on port ${esc(f.port)}${f.running ? '' : ' <span class="text-xs text-gray-500">(stopped)</span>'}</div>
                        <div class="text-xs text-gray-500 dark:text-gray-400 font-mono break-all">${esc(f.folder)}</div>
                        <div class="text-xs text-gray-500 dark:text-gray-400">Started by ${esc(f.started_by)}${f.user ? ', as ' + esc(f.user) : ''}${f.heap ? ', memory ' + esc(f.heap) : ''}</div>
                    </div>
                    <button onclick="ServerApp.manageFound(${i}, this)" class="${button} bg-theme hover-bg-theme text-white">Manage with RedstonePanel</button>
                </div>`).join('');
        const taken = this.takenOver.map(t => `
                <div class="p-2 mb-2 rounded border border-gray-200 dark:border-gray-700 flex flex-col sm:flex-row sm:items-center gap-2">
                    <div class="flex-1 min-w-0">
                        <div class="text-sm text-gray-900 dark:text-white"><b>${esc(t.name)}</b> <span class="text-xs text-gray-500">taken over${t.service ? ' from ' + esc(t.service) : ''}</span></div>
                        <div class="text-xs text-gray-500 dark:text-gray-400 font-mono break-all">${esc(t.folder)}</div>
                    </div>
                    <button onclick="ServerApp.undoFound(${this.jsArg(t.name)}, this)" class="${button} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Undo</button>
                </div>`).join('');
        const notes = this.foundNotes.map(n => `
                <div class="p-2 mb-2 rounded border border-dashed border-gray-300 dark:border-gray-600">
                    <div class="text-sm text-gray-700 dark:text-gray-300"><b>${esc(n.title)}</b> <span class="text-xs text-gray-500">can't be managed yet</span></div>
                    ${n.folder ? `<div class="text-xs text-gray-500 dark:text-gray-400 font-mono break-all">${esc(n.folder)}</div>` : ''}
                    <div class="text-xs text-gray-500 dark:text-gray-400">${esc(n.reason)}</div>
                </div>`).join('');
        const none = !(rows || taken || notes) ? `<p class="text-sm text-gray-500 dark:text-gray-400 mb-2">No other Minecraft servers were found running on this computer. A server has to be running to be found.</p>` : '';
        return `
            <hr class="border-gray-200 dark:border-gray-700 my-4" />
            <label class="block text-sm text-gray-400 mb-1">Found on this computer</label>
            <p class="text-xs text-gray-500 mb-2">Minecraft servers here that were set up outside RedstonePanel. Nothing about them is changed until you choose Manage. Then the panel stops the service that runs one and turns it off (it isn't deleted), and runs the server from the same folder itself; no files are copied or moved, and Undo puts it back.</p>
            ${message ? `<p class="text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-2">${esc(message)}</p>` : ''}
            ${none}${rows}${taken}${notes}`;
    },

    async manageFound(index, button) {
        const f = this.foundServers[index];
        if (!f) return;
        const how = f.service ? `${f.service} will be stopped and turned off (not deleted). Players are disconnected for a moment.`
                              : 'It must already be stopped where you started it.';
        if (!await rpConfirm(`Hand the ${f.edition} server in ${f.folder} to RedstonePanel?\n\n${how}\nIts files stay where they are and are given to the minecraft account. Undo puts everything back.`)) return;
        button.disabled = true; button.innerText = 'Taking over…';
        const res = await fetch('/api/found-servers/manage', {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ folder: f.folder })
        });
        if (!res.ok) return this.loadFoundServers(await this.apiError(res), false);
        const d = await res.json();
        await this.loadFoundServers(`${d.name} now runs the server in ${d.folder}.`, true);
        if (this.loadServers) this.loadServers();
    },

    async undoFound(name, button) {
        if (!await rpConfirm(`Hand ${name} back to how it ran before?\n\nThe panel's service for it is removed, with its backup and restart schedules. Its files and world stay, and the service that ran it before is started again.`)) return;
        button.disabled = true; button.innerText = 'Handing back…';
        const res = await fetch(`/api/found-servers/${encodeURIComponent(name)}/undo`, { method: 'POST' });
        if (!res.ok) return this.loadFoundServers(await this.apiError(res), false);
        await this.loadFoundServers(`${name} was handed back.`, true);
        if (this.loadServers) this.loadServers();
    },

    // --- Found containers (1.42): Minecraft containers in Docker or Podman, imported into normal servers ---
    foundContainers: null,
    foundContainersNode: null,
    containerPreview: {},
    containerTimer: null,

    // The master offers it for a node from CLUSTER_API 14 on; New server's "Where" picks the machine
    foundContainersApiOk() {
        const node = this.deployNode && this.clusterNodes.find(n => n.id === this.deployNode);
        return !this.deployNode || !!(node && (node.cluster_api || 1) >= 14);
    },

    async loadFoundContainers(message, ok) {
        const node = this.deployNode || null;
        if (this.foundContainersNode !== node) {
            // the list on screen is another machine's: clear it while this one is asked
            this.foundContainers = null;
            const box = document.getElementById('found-containers');
            if (box) box.innerHTML = '';
        }
        let d = null;
        try {
            const res = this.isAdmin() && this.foundContainersApiOk() ? await api('/api/containers/found', { node }) : { ok: false };
            d = res.ok ? await res.json() : null;
        } catch (e) {
            d = null;
        }
        if ((this.deployNode || null) !== node) return;
        this.foundContainers = d;
        this.foundContainersNode = node;
        this.containerPreview = {};
        const box = document.getElementById('found-containers');
        if (box) box.innerHTML = this.foundContainersHtml(message, ok);
        if (d && d.job && d.job.state === 'running') this.watchContainerImport();
    },

    foundContainersHtml(message, ok) {
        const d = this.foundContainers;
        if (!d || !(d.containers.length || d.imported.length || (d.adopted || []).length || (d.job && d.job.state === 'running') || message)) return '';
        const esc = t => this.escapeHtml(t == null ? '' : String(t));
        const button = 'px-3 py-1 rounded text-sm font-bold whitespace-nowrap disabled:opacity-50';
        const where = this.deployNode ? ` on ${esc(this.nodeName(this.deployNode))}` : '';
        const rt = r => r === 'podman' ? 'Podman' : 'Docker';
        const rows = d.containers.map((c, i) => {
            const what = [c.type || c.edition, c.version].filter(Boolean).join(' ');
            const data = c.data ? (c.data.volume ? `volume ${esc(c.data.volume)}` : `folder ${esc(c.data.folder)}`) + ` at ${esc(c.data.at)}` : 'no mounted data';
            const p = this.containerPreview[i];
            return `
                <div class="p-2 mb-2 rounded border border-gray-200 dark:border-gray-700">
                    <div class="flex flex-col sm:flex-row sm:items-center gap-2">
                        <div class="flex-1 min-w-0">
                            <div class="text-sm text-gray-900 dark:text-white"><b>${esc(c.name)}</b> <span class="text-xs text-gray-500">${rt(c.runtime)}${c.running ? '' : ', stopped'}</span></div>
                            <div class="text-xs text-gray-500 dark:text-gray-400">${esc(what)} on port ${esc(c.port)}${c.world ? `, world “${esc(c.world)}”` : ''}</div>
                            <div class="text-xs text-gray-500 dark:text-gray-400 font-mono break-all">${esc(c.image)}; ${data}</div>
                            ${c.compose ? `<div class="text-xs text-gray-500 dark:text-gray-400">Compose project ${esc(c.compose.project)}${c.compose.service ? ', service ' + esc(c.compose.service) : ''}</div>` : ''}
                            ${c.can_import ? '' : `<div class="text-xs text-yellow-600 dark:text-yellow-400 mt-1">${esc(c.why)}</div>`}
                            ${c.can_import && c.why_manage && this.foundContainersTakeoverOk() ? `<div class="text-xs text-gray-500 dark:text-gray-400 mt-1">Manage in place: ${esc(c.why_manage)}</div>` : ''}
                        </div>
                        ${c.can_import && !p ? `<div class="flex gap-2">
                            ${this.foundContainersTakeoverOk() && c.can_manage ? `<button onclick="ServerApp.manageContainer(${i}, this)" title="Keep the container and its data where they are; the panel starts and stops it" class="${button} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Manage in place</button>` : ''}
                            <button onclick="ServerApp.previewContainer(${i}, this)" class="${button} bg-theme hover-bg-theme text-white">Import…</button></div>` : ''}
                    </div>
                    ${p ? this.containerPreviewHtml(c, i, p) : ''}
                </div>`;
        }).join('');
        const imported = d.imported.map(r => `
                <div class="p-2 mb-2 rounded border border-dashed border-gray-300 dark:border-gray-600 text-xs text-gray-500 dark:text-gray-400">
                    <b class="text-gray-700 dark:text-gray-300">${esc(r.name)}</b> (${rt(r.runtime)}) was imported as <b>${esc(r.server)}</b>${r.at ? ' on ' + new Date(r.at * 1000).toLocaleDateString() : ''}.
                    The container and its data are still there, stopped${r.policy_set ? ' with restart policy “no”' : ''}; delete them yourself when you no longer need them.
                </div>`).join('');
        const adopted = (d.adopted || []).map(a => `
                <div class="p-2 mb-2 rounded border border-gray-200 dark:border-gray-700 flex flex-col sm:flex-row sm:items-center gap-2">
                    <div class="flex-1 min-w-0">
                        <div class="text-sm text-gray-900 dark:text-white"><b>${esc(a.server)}</b> <span class="text-xs text-gray-500">runs ${rt(a.runtime)} container ${esc(a.container)} in place</span></div>
                        <div class="text-xs text-gray-500 dark:text-gray-400 font-mono break-all">${esc(a.source)}</div>
                    </div>
                    <button onclick="ServerApp.undoAdopted(${this.jsArg(a.server)}, this)" class="${button} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Undo</button>
                </div>`).join('');
        const job = d.job && (d.job.state === 'running' || message) ? this.containerJobHtml(d.job) : '';
        const notes = (d.notes || []).map(n => `<p class="text-xs text-gray-500 mb-2">${esc(n)}</p>`).join('');
        const none = !rows ? `<p class="text-sm text-gray-500 dark:text-gray-400 mb-2">No other Minecraft containers were found${where}.</p>` : '';
        return `
            <hr class="border-gray-200 dark:border-gray-700 my-4" />
            <label class="block text-sm text-gray-400 mb-1">Containers found${where || ' on this computer'}</label>
            <p class="text-xs text-gray-500 mb-2">Minecraft servers in Docker or Podman containers that weren't made by RedstonePanel. Import copies one into a normal server: the container is stopped, its files are copied, the panel installs the same server type and version, and the new server starts on the same port. Manage in place keeps the container and its data where they are: the panel starts, stops and backs it up, the image keeps deciding its type and version, and Undo hands it back. The container and its data are never deleted. <a href="${HELP_BASE}guides/import-docker-containers.md" target="_blank" rel="noopener" class="underline">How importing works</a></p>
            ${message ? `<p class="text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-2">${esc(message)}</p>` : ''}
            ${job}${none}${rows}${adopted}${imported}${notes}`;
    },

    containerPreviewHtml(c, i, p) {
        const esc = t => this.escapeHtml(t == null ? '' : String(t));
        if (p.loading) return '<p class="text-xs text-gray-500 mt-2">Measuring its files…</p>';
        if (p.error) return `<p class="text-xs text-red-500 mt-2">${esc(p.error)}</p>`;
        const d = this.foundContainers;
        const size = p.size == null ? 'an unknown amount' : this.fmtBytes(p.size);
        const free = p.free == null ? '' : `, and ${this.fmtBytes(p.free)} is free in ${esc(p.folder)}`;
        const low = p.enough === false ? `<p class="text-xs text-red-500 mt-1">There isn't enough free space for the copy.</p>` : '';
        const runtimes = (d.runtimes || []);
        const choice = c.edition === 'Java' && !d.image_only ? `
            <label class="block text-xs text-gray-500 mt-2">Run the imported server as</label>
            <select id="container-import-runas-${i}" class="bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-1 text-sm text-gray-900 dark:text-white">
                <option value="service">Service (systemd)</option>
                ${runtimes.map(r => `<option value="${esc(r)}">${r === 'podman' ? 'Podman' : 'Docker'} container</option>`).join('')}
            </select>` : '';
        return `
            <div class="mt-2 p-2 rounded bg-gray-50 dark:bg-gray-900/40 text-xs text-gray-600 dark:text-gray-300">
                <p>${esc(size)} will be copied${free}.${c.running ? ` ${esc(c.name)} is stopped first, so players are disconnected; it is started again if the import fails.` : ''}</p>
                ${low}${choice}
                <div class="flex gap-2 mt-2">
                    <button onclick="ServerApp.importContainer(${i}, this)" ${p.enough === false ? 'disabled' : ''} class="px-3 py-1 rounded text-sm font-bold bg-theme hover-bg-theme text-white disabled:opacity-50">Import</button>
                    <button onclick="ServerApp.cancelContainerPreview(${i})" class="px-3 py-1 rounded text-sm font-bold bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Cancel</button>
                </div>
            </div>`;
    },

    containerJobHtml(job) {
        const esc = t => this.escapeHtml(t == null ? '' : String(t));
        const head = job.state === 'running' ? `Importing ${esc(job.container)}…`
            : job.state === 'done' ? `Imported ${esc(job.container)} as ${esc(job.server)}.` : `Importing ${esc(job.container)} failed: ${esc(job.error)}`;
        const color = job.state === 'failed' ? 'text-red-500' : job.state === 'done' ? 'text-green-600 dark:text-green-400' : 'text-gray-700 dark:text-gray-300';
        return `
            <div class="p-2 mb-2 rounded border border-gray-200 dark:border-gray-700">
                <p class="text-sm font-bold ${color}">${head}</p>
                <div class="text-xs text-gray-500 dark:text-gray-400 font-mono max-h-32 overflow-y-auto">${(job.lines || []).map(esc).join('<br>')}</div>
                ${(job.notes || []).map(n => `<p class="text-xs text-gray-600 dark:text-gray-300 mt-1">${esc(n)}</p>`).join('')}
            </div>`;
    },

    // Manage in place (1.43) from CLUSTER_API 15 on
    foundContainersTakeoverOk() {
        const node = this.deployNode && this.clusterNodes.find(n => n.id === this.deployNode);
        return !this.deployNode || !!(node && (node.cluster_api || 1) >= 15);
    },

    containerLabel(srv) {
        if (srv.run_as === 'adopted') {
            const a = srv.adopted || {};
            return `Its own ${a.runtime === 'podman' ? 'Podman' : 'Docker'} container${a.container ? ' ' + a.container : ''}, managed in place`;
        }
        return `In a ${srv.run_as === 'docker' ? 'Docker' : 'Podman'} container`;
    },

    async manageContainer(i, button) {
        const c = this.foundContainers && this.foundContainers.containers[i];
        if (!c) return;
        const node = this.foundContainersNode;
        if (!await rpConfirm(`Let RedstonePanel manage ${c.name} in place?\n\n${c.running ? 'It is stopped and started again under the panel, so players are disconnected for a moment. ' : ''}Nothing is copied: its data stays in its ${c.data && c.data.volume ? 'volume ' + c.data.volume : 'folder'}, and only its restart policy is changed (to no; the panel starts it at boot instead). The image keeps deciding the server type, version and Java. Undo hands it back as it was.`)) return;
        button.disabled = true; button.innerText = 'Taking over…';
        const res = await api('/api/containers/found/manage', { node, method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ runtime: c.runtime, id: c.id }) });
        if (!res.ok) return this.loadFoundContainers(await this.apiError(res), false);
        const d = await res.json();
        await this.loadFoundContainers(`${d.name} now runs ${c.name} in place.${(d.notes || []).length ? ' ' + d.notes.join(' ') : ''}`, true);
        if (this.loadServers) this.loadServers();
    },

    async undoAdopted(name, button) {
        if (!await rpConfirm(`Hand ${name} back?\n\nThe panel's service for it and its backup and restart schedules are removed. The container gets its old restart policy back and is started again if it is running now. Its data is not touched.`)) return;
        button.disabled = true; button.innerText = 'Handing back…';
        const node = document.getElementById('found-containers') ? this.foundContainersNode : (this.activeServer && this.activeServer.node) || null;
        const res = await api(`/api/containers/adopted/${encodeURIComponent(name)}/undo`, { node, method: 'POST' });
        if (!res.ok) {
            const msg = await this.apiError(res);
            if (document.getElementById('found-containers')) return this.loadFoundContainers(msg, false);
            button.disabled = false; button.innerText = 'Undo: hand it back';
            return rpAlert(msg);
        }
        if (document.getElementById('found-containers')) await this.loadFoundContainers(`${name} was handed back.`, true);
        if (this.loadServers) this.loadServers();
    },

    async previewContainer(i, button) {
        const c = this.foundContainers && this.foundContainers.containers[i];
        if (!c) return;
        const node = this.foundContainersNode;
        this.containerPreview[i] = { loading: true };
        this.redrawFoundContainers();
        try {
            const res = await api('/api/containers/found/preview', { node, method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ runtime: c.runtime, id: c.id }) });
            this.containerPreview[i] = res.ok ? await res.json() : { error: await this.apiError(res) };
        } catch (e) {
            this.containerPreview[i] = { error: 'The panel didn\'t answer.' };
        }
        this.redrawFoundContainers();
    },

    cancelContainerPreview(i) {
        delete this.containerPreview[i];
        this.redrawFoundContainers();
    },

    redrawFoundContainers(message, ok) {
        const box = document.getElementById('found-containers');
        if (box) box.innerHTML = this.foundContainersHtml(message, ok);
    },

    async importContainer(i, button) {
        const c = this.foundContainers && this.foundContainers.containers[i];
        if (!c) return;
        const node = this.foundContainersNode;
        const pick = document.getElementById(`container-import-runas-${i}`);
        button.disabled = true; button.innerText = 'Starting…';
        const res = await api('/api/containers/found/import', { node, method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ runtime: c.runtime, id: c.id, run_as: pick ? pick.value : null }) });
        if (!res.ok) return this.loadFoundContainers(await this.apiError(res), false);
        const job = await res.json();
        this.foundContainers.job = job;
        this.containerPreview = {};
        this.redrawFoundContainers();
        this.watchContainerImport();
    },

    watchContainerImport() {
        clearTimeout(this.containerTimer);
        const node = this.foundContainersNode;
        this.containerTimer = setTimeout(async () => {
            if (!document.getElementById('found-containers') || (this.deployNode || null) !== node) return;
            let job = null;
            try {
                const res = await api('/api/containers/found/job', { node });
                job = res.ok ? (await res.json()).job : null;
            } catch (e) { job = null; }
            if (!job) return;
            if (job.state === 'running') {
                this.foundContainers.job = job;
                this.redrawFoundContainers();
                return this.watchContainerImport();
            }
            await this.loadFoundContainers(job.state === 'done' ? `Imported ${job.container} as ${job.server}.` : `Import failed: ${job.error}`, job.state === 'done');
            if (this.foundContainers) { this.foundContainers.job = job; this.redrawFoundContainers(job.state === 'done' ? 'Done.' : 'The container was put back as it was.', job.state === 'done'); }
            if (job.state === 'done' && this.loadServers) this.loadServers();
        }, 2000);
    },

    // --- Removed servers: uninstalled with "Keep World", files still in /opt ---
    removedServers: [],

    async loadRemovedServers() {
        try {
            // Removed servers are an admin's business (1.18)
            const res = this.isAdmin() ? await api('/api/servers/removed', { node: this.removedNode() }) : { ok: false };
            this.removedServers = res.ok ? await res.json() : [];
        } catch (e) {
            this.removedServers = [];
        }
        const hint = document.getElementById('removed-hint');
        if (hint) {
            const n = this.removedServers.length;
            hint.classList.toggle('hidden', n === 0);
            hint.innerHTML = n === 0 ? '' : `
                <button onclick="ServerApp.openDeployModal()" class="w-full text-left text-xs text-gray-500 dark:text-gray-400 hover:text-gray-800 dark:hover:text-gray-200 underline">
                    ♻️ ${n} removed server${n === 1 ? '' : 's'}: restore</button>`;
        }
        const box = document.getElementById('removed-servers');
        if (box) box.innerHTML = this.removedServersHtml();
        return this.removedServers;
    },

    // Removed servers are listed for the New Server dialog's "Where" while it is open
    removedNode() {
        return document.getElementById('removed-servers') ? this.deployNode : null;
    },

    removedServersHtml() {
        if (!this.removedServers.length) return '';
        const esc = t => this.escapeHtml(String(t ?? ''));
        // Deleting a removed server's files can't be undone, so it's never done from the master
        const isAdmin = this.currentUser && this.currentUser.role === 'admin' && !this.removedNode();
        const rows = this.removedServers.map(s => {
            const details = [s.edition, s.port ? `port ${esc(s.port)}` : '', s.world ? `world “${esc(s.world)}”` : '']
                .filter(Boolean).join(' • ');
            let note = '';
            if (!s.can_restore) {
                note = `<p class="text-xs text-yellow-500 mt-1">Can't tell whether this is a Java or Bedrock server, so it can't be restored here.</p>`;
            } else if (!s.has_binary) {
                note = `<p class="text-xs text-yellow-500 mt-1">The server binary is missing; the latest ${esc(s.edition)} release will be downloaded.${s.edition === 'Java' ? ' A world from an older version is upgraded and can\'t go back, so export it first.' : ''}</p>`;
            }
            if (s.moved_to) {
                note += `<p class="text-xs text-gray-400 mt-1">Left behind by a move to ${esc(s.moved_to)}. Restore it only if the move went wrong.</p>`;
            }
            const when = s.removed_at ? ` • removed ${new Date(s.removed_at * 1000).toLocaleDateString()}` : '';
            const masterAdmin = this.isMaster() && this.currentUser.role === 'admin' && this.removedNode() && s.moved_to;
            return `
                <div class="border border-gray-200 dark:border-gray-700 rounded p-2 mb-2">
                    <div class="flex items-center justify-between gap-2">
                        <div class="min-w-0">
                            <div class="font-bold text-gray-900 dark:text-white truncate">${esc(s.name)}</div>
                            <div class="text-xs text-gray-400 truncate" title="${esc(s.directory)}">${details}${when}</div>
                        </div>
                        <div class="flex gap-1 shrink-0">
                            <button onclick="ServerApp.restoreRemoved('${esc(s.name)}', this)" ${s.can_restore ? '' : 'disabled'}
                                class="px-3 py-1 rounded text-sm font-bold text-white ${s.can_restore ? 'bg-green-600 hover:bg-green-700' : 'bg-gray-600 cursor-not-allowed'}">Restore</button>
                            ${isAdmin ? `<button onclick="ServerApp.deleteRemoved('${esc(s.name)}')" title="Delete its files permanently"
                                class="px-2 py-1 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-red-700 text-gray-900 dark:text-white hover:text-white">🗑</button>` : ''}
                            ${masterAdmin ? `<button onclick="ServerApp.deleteMovedCopy(${this.jsArg(this.removedNode())}, ${this.jsArg(s.name)}, this)" title="Delete the files this move left behind"
                                class="px-2 py-1 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-red-700 text-gray-900 dark:text-white hover:text-white">🗑</button>` : ''}
                        </div>
                    </div>
                    ${note}
                </div>`;
        }).join('');
        return `
            <hr class="border-gray-200 dark:border-gray-700 my-4" />
            <label class="block text-sm text-gray-400 mb-1">Removed servers</label>
            <p class="text-xs text-gray-500 mb-2">Uninstalled with "Keep World". Their files are still on this machine; restoring gives them a new service under the same name.</p>
            ${rows}`;
    },

    async restoreRemoved(name, button) {
        const srv = this.removedServers.find(s => s.name === name);
        if (!srv) return;
        this.logNode = this.removedNode();
        if (!srv.has_binary && !await rpConfirm(`${name} has no server binary. Download the latest ${srv.edition} release and restore it?`)) return;
        if (button) { button.disabled = true; button.innerText = 'Restoring…'; }
        this.toggleConsole(true);
        const node = this.removedNode();
        const send = () => api(`/api/servers/removed/${encodeURIComponent(name)}/restore`, { node, method: 'POST' });
        const res = await this.withJava(await send(), send, node);
        if (!res.ok) {
            alert(`Restore failed: ${await this.apiError(res)}`);
        } else {
            const data = await res.json();
            this.closeModal();
            alert(data.old_port
                ? `Restored ${name}. Its old port ${data.old_port} is used by another server, so it now uses port ${data.port}.`
                : `Restored ${name} on port ${data.port}.`);
        }
        await this.loadServers();
    },

    async deleteRemoved(name) {
        if (!await rpConfirm(`Permanently delete ${name} and all its worlds from this machine? This can't be undone.`)) return;
        const res = await fetch(`/api/servers/removed/${encodeURIComponent(name)}`, { method: 'DELETE' });
        if (!res.ok) alert(`Delete failed: ${await this.apiError(res)}`);
        await this.loadRemovedServers();
    },

    async executeDeploy() {
        const edition = document.getElementById('deploy-edition').value;
        const tempId = document.getElementById('deploy-template').value;
        const payload = { edition: edition };
        if (tempId) payload.template_id = tempId;
        if (edition === 'java') {
            payload.loader = document.getElementById('deploy-loader').value;
            const version = document.getElementById('deploy-version').value;
            if (version) payload.version = version;
        }
        const advanced = this.advancedPayload(edition);
        if (advanced) payload.advanced = advanced;
        const world = document.getElementById('adv-world');
        if (world && world.value && !document.getElementById('adv-fields').classList.contains('hidden')) payload.world = world.value;
        const node = this.deployNode;
        if (node && tempId && !await this.pushTemplate(node, tempId)) return;
        document.getElementById('modal-overlay').classList.add('hidden');
        this.toggleConsole(true, node);

        const send = () => api('/api/servers/deploy', {
            node,
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const res = await this.withJava(await send(), send, node);
        if (!res.ok) {
            let detail = `HTTP ${res.status}`;
            try { detail = (await res.json()).detail || detail; } catch (e) {}
            alert(`Deploy failed: ${detail}`);
        }
        this.loadServers();
    },

    exportServer() {
        if (!this.activeServer) return;
        window.location.href = apiUrl(`/api/servers/${encodeURIComponent(this.activeServer.name)}/export`);
    },

    async executeImport() {
        const fileInput = document.getElementById('import-file');
        if (!fileInput.files.length) return alert("Select a server backup (.zip, .tar.gz or .tar) first.");

        const formData = new FormData();
        formData.append("file", fileInput.files[0]);

        const node = this.deployNode;
        document.getElementById('modal-overlay').classList.add('hidden');
        this.toggleConsole(true, node);

        const res = await api('/api/servers/import', {
            node,
            method: 'POST',
            body: formData
        });
        if (!res.ok) {
            alert(`Import failed: ${await this.apiError(res)}`);
        } else {
            const data = await res.json();
            if (data.server) alert(`Imported as ${data.server}.`);
        }

        this.loadServers();
    },
    
    // --- Modpacks (1.20): a server from a Modrinth modpack, a .mrpack or a server pack ---
    modpack: { view: 'modrinth', q: '', loader: '', hits: null, total: 0, error: null, pick: null, versions: null },

    openModpackDialog() {
        this.modpack = { view: 'modrinth', q: '', loader: '', hits: null, total: 0, error: null, pick: null, versions: null };
        this.renderModpackDialog();
        this.searchModpacks();
    },

    modpackOptionsHtml() {
        const input = 'w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white';
        const label = 'block text-sm text-gray-400 mb-1';
        return `<div class="grid grid-cols-1 sm:grid-cols-3 gap-2 mb-3">
                <div><label class="${label}" for="pack-name">Server name</label>
                    <input id="pack-name" type="text" maxlength="30" autocapitalize="none" spellcheck="false" placeholder="Automatic" class="${input}"></div>
                <div><label class="${label}" for="pack-port">Game port</label>
                    <input id="pack-port" type="number" inputmode="numeric" min="1024" max="65535" placeholder="Automatic" class="${input}"></div>
                <div><label class="${label}" for="pack-memory">Memory (heap)</label>
                    <input id="pack-memory" type="text" maxlength="8" autocapitalize="characters" spellcheck="false" placeholder="Automatic (up to 4G)" class="${input}"></div>
            </div>`;
    },

    renderModpackDialog() {
        const m = this.modpack, esc = t => this.escapeHtml(String(t ?? ''));
        this.modalWide(true);
        const input = 'w-full bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white';
        const label = 'block text-sm text-gray-400 mb-1';
        const tab = (v, text) => `<button onclick="ServerApp.modpackView('${v}')" class="flex-1 px-3 py-2 rounded text-sm font-bold ${m.view === v
            ? 'bg-theme text-white' : 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white hover:bg-gray-300 dark:hover:bg-gray-600'}">${text}</button>`;
        const where = this.deployNode ? ` on ${esc(this.nodeName(this.deployNode))}` : '';
        let body;
        if (m.view === 'upload') {
            body = `
                <label class="${label}" for="pack-file">Pack file (.mrpack or server pack .zip)</label>
                <input type="file" id="pack-file" accept=".mrpack,.zip,application/zip" class="${input} text-sm mb-2" />
                <p class="text-xs text-gray-500 mb-3">A <b>.mrpack</b> is a Modrinth modpack. A <b>server pack</b> is the zip most CurseForge packs offer under Files → Additional Files → Server Pack: download it there and upload it here. Its mods and config are used; its start scripts are never run, and the panel installs the loader itself.</p>
                <details class="mb-3 rounded border border-gray-200 dark:border-gray-700">
                    <summary class="cursor-pointer select-none px-3 py-2 text-sm font-bold text-gray-900 dark:text-white">If the pack doesn't say what it needs</summary>
                    <div class="px-3 pb-3">
                        <p class="text-xs text-gray-500 mb-2">Only for server packs, and only when the panel can't work it out from the pack. Leave empty otherwise.</p>
                        <div class="grid grid-cols-1 sm:grid-cols-3 gap-2">
                            <div><label class="${label}" for="pack-loader">Loader</label>
                                <select id="pack-loader" class="${input}"><option value="">From the pack</option><option value="forge">Forge</option><option value="neoforge">NeoForge</option><option value="fabric">Fabric</option><option value="quilt">Quilt</option></select></div>
                            <div><label class="${label}" for="pack-minecraft">Minecraft version</label>
                                <input id="pack-minecraft" type="text" maxlength="12" spellcheck="false" placeholder="From the pack" class="${input}"></div>
                            <div><label class="${label}" for="pack-loader-version">Loader version</label>
                                <input id="pack-loader-version" type="text" maxlength="40" spellcheck="false" placeholder="Recommended" class="${input}"></div>
                        </div>
                    </div>
                </details>
                ${this.modpackOptionsHtml()}
                <button onclick="ServerApp.createModpackServer('upload')" class="w-full bg-green-600 hover:bg-green-700 py-2 rounded text-white font-bold transition">Upload & create server${where}</button>`;
        } else if (m.pick) {
            const p = m.pick, vs = m.versions;
            body = `
                <button onclick="ServerApp.modpackBack()" class="text-sm text-theme underline mb-3 min-h-[44px] sm:min-h-0">← Back to the list</button>
                <div class="flex gap-3 items-start mb-3">
                    ${p.icon ? `<img src="${esc(p.icon)}" alt="" class="w-14 h-14 rounded shrink-0" loading="lazy" referrerpolicy="no-referrer">` : ''}
                    <div class="min-w-0">
                        <p class="font-bold text-gray-900 dark:text-white">${esc(p.title)}</p>
                        <p class="text-sm text-gray-600 dark:text-gray-300">${esc(p.description || '')}</p>
                        <a href="${esc(p.url)}" target="_blank" rel="noopener" class="text-xs text-theme underline">Open on Modrinth</a>
                    </div>
                </div>
                <label class="${label}" for="pack-version">Version</label>
                ${vs === null ? `<p class="text-sm text-gray-500 mb-3">Loading versions…</p>`
                  : !vs.length ? `<p class="text-sm text-yellow-700 dark:text-yellow-300 mb-3">This pack has no version the panel can install.</p>`
                  : `<select id="pack-version" class="${input} mb-3">${vs.map((v, i) => `<option value="${esc(v.id)}">${esc(v.version || v.name)}: ${esc((v.loaders || []).map(l => this.loaderName(l)).join('/'))} for Minecraft ${esc((v.minecraft || []).slice(-1)[0] || '?')}${v.channel !== 'release' ? ` (${esc(v.channel)})` : ''}</option>`).join('')}</select>`}
                ${this.modpackOptionsHtml()}
                <p class="text-xs text-gray-500 mb-3">Only the pack's server-side files are downloaded, each checked against the pack's hash. Big packs take several minutes; the console shows progress.</p>
                <button onclick="ServerApp.createModpackServer('modrinth')" ${vs && vs.length ? '' : 'disabled'} class="w-full bg-green-600 hover:bg-green-700 py-2 rounded text-white font-bold transition ${vs && vs.length ? '' : 'opacity-50'}">Create server${where}</button>`;
        } else {
            const rows = m.error ? `<p class="p-3 text-sm text-red-500">${esc(m.error)}</p>`
                : m.hits === null ? `<p class="p-3 text-sm text-gray-500">Searching Modrinth…</p>`
                : !m.hits.length ? `<p class="p-3 text-sm text-gray-500">No modpacks found.</p>`
                : m.hits.map((h, i) => `
                    <button onclick="ServerApp.pickModpack(${i})" class="w-full text-left flex gap-3 items-center p-3 min-h-[44px] border-b border-gray-200 dark:border-gray-700 last:border-b-0 hover:bg-gray-100 dark:hover:bg-gray-700">
                        ${h.icon ? `<img src="${esc(h.icon)}" alt="" class="w-10 h-10 rounded shrink-0" loading="lazy" referrerpolicy="no-referrer">` : '<span class="w-10 h-10 rounded shrink-0 bg-gray-200 dark:bg-gray-700"></span>'}
                        <span class="min-w-0 flex-1">
                            <span class="block font-bold text-gray-900 dark:text-white truncate">${esc(h.title)}</span>
                            <span class="text-xs text-gray-600 dark:text-gray-400 line-clamp-2">${esc(h.description || '')}</span>
                            <span class="block text-xs text-gray-500">${esc((h.loaders || []).map(l => this.loaderName(l)).join(', '))}${h.latest_minecraft ? ` · up to ${esc(h.latest_minecraft)}` : ''} · ${esc(this.compactCount(h.downloads))} downloads</span>
                        </span>
                    </button>`).join('');
            body = `
                <div class="flex flex-col sm:flex-row gap-2 mb-3">
                    <input id="pack-q" type="search" value="${esc(m.q)}" placeholder="Search modpacks on Modrinth" onkeydown="if (event.key === 'Enter') ServerApp.searchModpacks()" class="${input} flex-1">
                    <select id="pack-filter-loader" onchange="ServerApp.searchModpacks()" class="${input} sm:w-40">
                        <option value="">Any loader</option>${['neoforge', 'forge', 'fabric', 'quilt'].map(l => `<option value="${l}" ${m.loader === l ? 'selected' : ''}>${this.loaderName(l)}</option>`).join('')}
                    </select>
                    <button onclick="ServerApp.searchModpacks()" class="px-4 py-2 rounded bg-theme hover-bg-theme text-white font-bold">Search</button>
                </div>
                <div class="rounded border border-gray-200 dark:border-gray-700 mb-2 max-h-[50vh] overflow-y-auto">${rows}</div>
                <p class="text-xs text-gray-500 mb-3">Modpacks from Modrinth that can run on a server${m.hits && m.total > m.hits.length ? `; showing the first ${m.hits.length} of ${esc(this.compactCount(m.total))}` : ''}. CurseForge packs: download the pack's server pack and use Upload a pack.</p>`;
        }
        document.getElementById('modal-content').innerHTML = `
            <h3 class="text-xl font-bold mb-1">New server from a modpack</h3>
            <p class="text-xs text-gray-500 mb-3">${this.deployNode ? `It will be created on ${esc(this.nodeName(this.deployNode))}.` : ''}</p>
            <div class="flex gap-2 mb-4">${tab('modrinth', 'Modrinth')}${tab('upload', 'Upload a pack')}</div>
            ${body}
            <div class="flex gap-2 mt-3">
                <button onclick="ServerApp.openDeployModal()" class="flex-1 px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white transition">Back</button>
                <button onclick="ServerApp.closeModal()" class="flex-1 px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white transition">Cancel</button>
            </div>`;
        document.getElementById('modal-overlay').classList.remove('hidden');
    },

    compactCount(n) {
        n = Number(n) || 0;
        return n >= 1e6 ? `${(n / 1e6).toFixed(n >= 1e7 ? 0 : 1)}M` : n >= 1e3 ? `${Math.round(n / 1e3)}k` : String(n);
    },

    modpackView(view) { this.modpack.view = view; this.modpack.pick = null; this.renderModpackDialog(); },
    modpackBack() { this.modpack.pick = null; this.renderModpackDialog(); },

    async searchModpacks() {
        const m = this.modpack;
        const q = document.getElementById('pack-q'), l = document.getElementById('pack-filter-loader');
        if (q) m.q = q.value.trim();
        if (l) m.loader = l.value;
        m.hits = null; m.error = null;
        this.renderModpackDialog();
        const asked = `${m.q}|${m.loader}`;
        const res = await api(`/api/modpacks/search?q=${encodeURIComponent(m.q)}&loader=${encodeURIComponent(m.loader)}`, { node: this.deployNode });
        if (this.modpack !== m || asked !== `${m.q}|${m.loader}`) return;
        if (!res.ok) { m.error = `Couldn't search Modrinth: ${await this.apiError(res)}`; m.hits = []; }
        else { const d = await res.json(); m.hits = d.hits; m.total = d.total; }
        if (m.view === 'modrinth' && !m.pick) this.renderModpackDialog();
    },

    async pickModpack(i) {
        const m = this.modpack;
        m.pick = m.hits[i]; m.versions = null;
        this.renderModpackDialog();
        const res = await api(`/api/modpacks/versions?project=${encodeURIComponent(m.pick.project)}`, { node: this.deployNode });
        if (this.modpack !== m || !m.pick || m.pick.project !== m.hits[i].project) return;
        m.versions = res.ok ? (await res.json()).versions : [];
        this.renderModpackDialog();
    },

    async createModpackServer(how) {
        const v = id => { const el = document.getElementById(id); return el ? String(el.value || '').trim() : ''; };
        const form = new FormData();
        if (how === 'modrinth') {
            form.append('source', 'modrinth');
            form.append('project', this.modpack.pick.project);
            form.append('version_id', v('pack-version'));
        } else {
            const input = document.getElementById('pack-file');
            if (!input.files.length) return alert('Choose a .mrpack or a server pack .zip first.');
            const file = input.files[0];
            form.append('source', /\.mrpack$/i.test(file.name) ? 'mrpack' : 'serverpack');
            form.append('file', file);
            for (const [k, id] of [['loader', 'pack-loader'], ['minecraft', 'pack-minecraft'], ['loader_version', 'pack-loader-version']]) form.append(k, v(id));
        }
        for (const [k, id] of [['name', 'pack-name'], ['port', 'pack-port'], ['memory', 'pack-memory']]) form.append(k, v(id));
        const node = this.deployNode;
        this.closeModal();
        this.toggleConsole(true, node);
        const send = () => api('/api/servers/modpack', { node, method: 'POST', body: form });
        const res = await this.withJava(await send(), send, node);
        if (!res.ok) alert(`The modpack server wasn't created: ${await this.apiError(res)}`);
        else {
            const d = await res.json();
            alert(`Created ${d.name} from ${d.pack ? d.pack.name : 'the pack'}${d.pack && d.pack.version ? ' ' + d.pack.version : ''}.`
                + ` Its first start takes a few minutes.${(d.notes || []).length ? '\n\n' + d.notes.join('\n') : ''}`);
        }
        this.loadServers();
    },

    // Maintenance → Modpack: what this server was made from, and moving it to a newer version
    async loadModpack() {
        const card = document.getElementById('modpack-card'), body = document.getElementById('modpack-body');
        const srv = this.activeServer;
        if (!card || !srv) return;
        this.activePack = null;
        if (srv.edition !== 'Java') { card.classList.add('hidden'); return; }
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/modpack`);
        if (!this.activeServer || this.activeServer.name !== srv.name) return;
        const pack = res.ok ? (await res.json()).pack : null;
        this.activePack = pack;
        card.classList.toggle('hidden', !pack);
        if (!pack) return;
        const esc = t => this.escapeHtml(String(t ?? ''));
        const admin = this.isAdmin();
        const btn = 'px-3 py-2 rounded font-bold text-sm min-h-[44px] sm:min-h-0';
        body.innerHTML = `
            <p class="text-sm text-gray-900 dark:text-white"><b>${esc(pack.name)}</b>${pack.version ? ` ${esc(pack.version)}` : ''}</p>
            <p class="text-xs text-gray-600 dark:text-gray-400 mt-1">${esc(this.loaderName(pack.loader))} for Minecraft ${esc(pack.minecraft)} · ${pack.files} mod file${pack.files === 1 ? '' : 's'} from the pack · ${pack.kind === 'serverpack' ? 'an uploaded server pack' : pack.can_check ? `from <a href="${esc(pack.url || '#')}" target="_blank" rel="noopener" class="text-theme underline">Modrinth</a>` : 'an uploaded .mrpack'}</p>
            ${admin ? `
            <p class="text-xs text-gray-600 dark:text-gray-400 mt-3">Updating swaps the pack's mods for the new version's and installs the loader it needs. The world, player data, your settings and mods you added yourself are kept.</p>
            <label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 mt-2"><input type="checkbox" id="modpack-backup" checked> Back up the server first</label>
            <div id="modpack-check" class="mt-3">${pack.can_check ? `<button onclick="ServerApp.checkModpackUpdate()" class="${btn} bg-theme hover-bg-theme text-white">Check for a newer version</button>` : ''}</div>
            <div class="mt-3 flex flex-col sm:flex-row gap-2 sm:items-center">
                <input type="file" id="modpack-file" accept=".mrpack,.zip,application/zip" class="flex-1 min-w-0 bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white">
                <button onclick="ServerApp.updateModpack('upload')" class="${btn} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white shrink-0">Upload a newer version</button>
            </div>` : `<p class="text-xs text-gray-500 mt-2">An admin can update the pack.</p>`}`;
        const text = document.getElementById('update-text');
        if (text) text.innerText = `Runs ${this.loaderName(pack.loader)} ${pack.minecraft} for the ${pack.name} modpack. Update the pack under Modpack instead: a different Minecraft version here would break its mods. This only downloads the newest ${this.loaderName(pack.loader)} build.`;
    },

    async checkModpackUpdate() {
        const box = document.getElementById('modpack-check'), srv = this.activeServer;
        const esc = t => this.escapeHtml(String(t ?? ''));
        box.innerHTML = '<p class="text-sm text-gray-500">Asking Modrinth…</p>';
        const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/modpack/check`, { method: 'POST' });
        if (!this.activeServer || this.activeServer.name !== srv.name) return;
        if (!res.ok) { box.innerHTML = `<p class="text-sm text-yellow-700 dark:text-yellow-300">Couldn't check: ${esc(await this.apiError(res))}</p>`; return; }
        const d = await res.json();
        if (!d.available) { box.innerHTML = `<p class="text-sm text-green-700 dark:text-green-400">✓ ${esc(d.current || 'This version')} is the newest version of the pack.</p>`; return; }
        const options = d.versions.map(v => `<option value="${esc(v.id)}" ${v.id === d.latest.id ? 'selected' : ''}>${esc(v.version || v.name)} for Minecraft ${esc((v.minecraft || []).slice(-1)[0] || '?')}${v.channel !== 'release' ? ` (${esc(v.channel)})` : ''}</option>`).join('');
        box.innerHTML = `
            <p class="text-sm text-gray-900 dark:text-white">⬆ <b>${esc(d.latest.version || d.latest.name)}</b> is available${d.current ? ` (this server has ${esc(d.current)})` : ''}.</p>
            <div class="mt-2 flex flex-col sm:flex-row gap-2">
                <select id="modpack-version" class="flex-1 min-w-0 bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-sm text-gray-900 dark:text-white">${options}</select>
                <button onclick="ServerApp.updateModpack('modrinth')" class="px-3 py-2 rounded font-bold text-sm bg-theme hover-bg-theme text-white min-h-[44px] sm:min-h-0 shrink-0">Update the pack</button>
            </div>`;
    },

    async updateModpack(how) {
        const srv = this.activeServer, pack = this.activePack;
        if (!srv || !pack) return;
        const form = new FormData();
        const backup = document.getElementById('modpack-backup').checked;
        form.append('backup', backup ? 'true' : 'false');
        let what = 'the uploaded version';
        if (how === 'modrinth') {
            const sel = document.getElementById('modpack-version');
            form.append('source', 'modrinth');
            form.append('version_id', sel.value);
            what = sel.selectedOptions[0].text;
        } else {
            const input = document.getElementById('modpack-file');
            if (!input.files.length) return alert("Choose the newer version's .mrpack or server pack .zip first.");
            form.append('source', /\.mrpack$/i.test(input.files[0].name) ? 'mrpack' : 'serverpack');
            form.append('file', input.files[0]);
        }
        if (!await rpConfirm(`Update ${srv.name} to ${what}?\n\n${backup ? 'A backup is taken first. ' : 'No backup will be taken. '}The server stops while the pack's mods are swapped${srv.status === 'online' ? ' and starts again afterwards' : ''}. Players need the same version of the pack to join.`)) return;
        this.toggleConsole(true);
        const send = () => api(`/api/servers/${encodeURIComponent(srv.name)}/modpack/update`, { method: 'POST', body: form });
        const res = await this.withJava(await send(), send);
        if (!res.ok) alert(`The pack wasn't updated: ${await this.apiError(res)}`);
        else {
            const d = await res.json();
            alert(`${srv.name} now has ${d.pack.name}${d.pack.version ? ' ' + d.pack.version : ''}.`
                + (d.backup ? `\nThe backup from before is ${d.backup}.` : '') + ((d.notes || []).length ? '\n\n' + d.notes.join('\n') : ''));
        }
        await this.loadServers();
        this.loadModpack();
    },

    logInterval: null,

    // node: whose panel log to show (undefined = where the open server lives, null = this panel)
    logNode: null,

    toggleConsole(forceOpen = false, node) {
        const dock = document.getElementById('console-dock');
        if (forceOpen) {
            const wasOpen = this.consoleOpen();
            this.logNode = node === undefined ? (this.activeServer ? this.activeServer.node || null : null) : node;
            const title = document.getElementById('console-node');
            if (title) title.innerText = this.logNode ? `(${this.nodeName(this.logNode)})` : '';
            dock.classList.remove('translate-y-full');
            this.setConsoleSpace(true);
            if (!wasOpen) this.revealLastClick();
            this.startLogPolling();
        } else {
            dock.classList.add('translate-y-full');
            this.setConsoleSpace(false);
            this.stopLogPolling();
        }
    },

    consoleOpen() {
        return !document.getElementById('console-dock').classList.contains('translate-y-full');
    },

    // The page beside the sidebar ends above the open console (see the <style> in index.html)
    setConsoleSpace(open) {
        const dock = document.getElementById('console-dock');
        document.documentElement.style.setProperty('--console-space', open ? `${dock.offsetHeight}px` : '0px');
    },

    // When a click just opened the console (Back up now, Save, Start…), keep that control in
    // view: once the page has made room, scroll it up above the console if it ended up behind it.
    revealLastClick() {
        const c = this.lastClick;
        if (!c || Date.now() - c.at > 2000) return;
        const dock = document.getElementById('console-dock');
        let done = false;
        const reveal = () => {
            if (done) return;
            done = true;
            if (!c.el.isConnected) return;
            const r = c.el.getBoundingClientRect();
            // Where the console's top ends up (offsetHeight ignores the slide's transform)
            if (r.height && r.bottom > window.innerHeight - dock.offsetHeight)
                c.el.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
        };
        // Once the console has slid up and the page has made room for it (same timing)
        dock.addEventListener('transitionend', reveal, { once: true });
        setTimeout(reveal, 1000);   // in case no transition runs
    },

    startLogPolling() {
        if (this.logInterval) return;
        this.fetchLogs();
        this.lastLogText = null;
        // Not while the tab is hidden: nobody is looking, and it catches up when they come back
        this.logInterval = setInterval(() => { if (!document.hidden) this.fetchLogs(); }, 1000);
    },

    stopLogPolling() {
        clearInterval(this.logInterval);
        this.logInterval = null;
    },

    // An inline "could not load" message with a Retry button (read out as an alert by screen readers).
    // `retry` is the name of a ServerApp method that loads the same thing again.
    loadFailed(what, e, retry, pad = '') {
        const msg = this.escapeHtml((e && e.message) || 'unknown error');
        return `<div role="alert" class="${pad} text-red-700 dark:text-red-400 flex items-center gap-3 flex-wrap"><span>Couldn't load ${this.escapeHtml(what)} (${msg}).</span>`
            + `<button type="button" onclick="ServerApp.${retry}()" class="px-3 py-1 rounded text-sm bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white hover:bg-gray-300 dark:hover:bg-gray-600">Retry</button></div>`;
    },

    async fetchLogs() {
        try {
            const res = await api('/api/logs', { node: this.logNode });
            const data = await res.json();
            const out = document.getElementById('console-output');
            // Same text as a second ago: leave the page alone (no rebuild, no lost text selection)
            const text = data.content || '';
            if (text === this.lastLogText) return;
            this.lastLogText = text;
            const isScrolledToBottom = out.scrollHeight - out.clientHeight <= out.scrollTop + 10;
            out.innerHTML = this.colorizeLog(text);
            if (isScrolledToBottom) {
                out.scrollTop = out.scrollHeight;
            }
        } catch (e) {
            const out = document.getElementById('console-output');
            if (out && !this.lastLogText) out.textContent = "Couldn't load the console log. Trying again...";
            this.lastLogText = null;   // the next good answer replaces this message
        }
    },

    // One <div> per log line, coloured by what kind of line it is
    colorizeLog(text) {
        const rules = [
            [/\[(ERROR|CRASH)\]|\bERROR\b|\bFATAL\b|Exception|Traceback|\bfailed\b/i, 'text-red-400'],
            [/\[WARNING\]|\bWARN(ING)?\b/i, 'text-yellow-300'],
            [/^\s*\[SYSTEM\] Executing:/, 'text-gray-500'],
            [/\[(BACKUP|RESTART|RESTORE|NOTIFY)\]/, 'text-sky-300'],
            [/\[(AUTH|SETTINGS|CLUSTER|USERS?|FILES)\]/, 'text-purple-300'],
            [/\bINFO\b|\bDone\b|\bSaved\b|\bsuccess/i, 'text-green-300'],
        ];
        return text.split('\n').map(line => {
            const rule = rules.find(([re]) => re.test(line));
            return `<div class="${rule ? rule[1] : 'text-gray-300'}">${this.escapeHtml(line) || '&nbsp;'}</div>`;
        }).join('');
    },

    async sendPower(action) {
        if (!this.activeServer) return;
        this.toggleConsole(true);
        await api(`/api/servers/${this.activeServer.name}/action`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action })
        });
        this.loadServers();
    },

    async updateServer() {
        const select = document.getElementById('update-version');
        const version = this.activeServer.edition === 'Java' && select ? select.value : '';
        const target = version ? `Minecraft ${version}` : 'the newest version';
        let warn = '';
        const backupBox = document.getElementById('update-backup');
        const backupFirst = !backupBox || backupBox.checked;
        const kind = this.addonKind(this.activeServer);
        if (version && version !== this.activeServer.minecraft && this.isJavaAddonKind(kind) && this.currentUser && this.currentUser.role === 'admin') {
            const r = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/addons/compatibility?minecraft=${encodeURIComponent(version)}`);
            if (r.ok) {
                const c = await r.json();
                const noun = this.addonNoun(kind);
                if (c.missing.length) warn += `\n\nThese ${noun} have no build for ${version} yet, so the server may not start:\n- ` + c.missing.map(m => m.title).join('\n- ');
                if (c.unknown.length) warn += `\n\nThese ${noun} couldn't be checked (not found on Modrinth or Hangar):\n- ` + c.unknown.map(m => m.title).join('\n- ');
            }
        }
        const sure = this.activeServer.edition === 'Bedrock'
            ? `Update ${this.activeServer.name} to the newest Bedrock release? It stops, is backed up first ("Before update" on the Backups tab), and goes back to the old version and world if the new one doesn't start.`
            : `Update ${this.activeServer.name} to ${target}? The server restarts. ${backupFirst
                ? 'It is backed up first ("Before update" on the Backups tab), and Roll back the last update puts that world and the old version back.'
                : 'No backup is taken first: a world opened by a newer version can\'t go back.'}${warn}`;
        if (!await rpConfirm(sure)) return;
        this.toggleConsole(true);
        const name = this.activeServer.name;
        const send = () => api(`/api/servers/${encodeURIComponent(name)}/update`, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(version ? { version, backup: backupFirst } : { backup: backupFirst })
        });
        const res = await this.withJava(await send(), send);
        if (!res.ok) alert(`Update failed: ${await this.apiError(res)}`);
        await this.loadServers();
        this.loadUpdateOptions();
        this.loadAutoUpdate();
        this.loadConvert();
        this.loadJavaChoice();
    },

    async uninstallServer(keepWorld) {
        if (!this.activeServer || !await rpConfirm(`WARNING: ${keepWorld ? 'Uninstall' : 'Completely purge'} ${this.activeServer.name}?`)) return;
        // 1.31: the world can be kept in the world library, apart from the server's files. Three
        // buttons, so backing out (Cancel) never removes the server
        const name = this.escapeHtml(this.activeServer.name), verb = keepWorld ? 'Uninstall' : 'Purge';
        const btn = 'w-full px-4 py-2 rounded font-bold transition';
        document.getElementById('modal-content').innerHTML = `
            <h3 class="text-xl font-bold mb-2">Keep ${name}'s world?</h3>
            <p class="text-sm text-gray-600 dark:text-gray-300 mb-4">The world library keeps worlds apart from any server, so you can put this one into another server or start a new server with it later. A running server is stopped first, so its world is saved whole.</p>
            ${keepWorld ? '' : `<label class="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300 mb-4"><input type="checkbox" id="purge-backups" class="mt-1" checked> <span>Also delete its backups on this machine. Copies in backup storage and worlds in the library stay.</span></label>`}
            <div class="flex flex-col gap-2">
                <button onclick="ServerApp.removeServer(${keepWorld}, true)" class="${btn} bg-theme hover-bg-theme text-white">Save to the library, then ${verb.toLowerCase()}</button>
                <button onclick="ServerApp.removeServer(${keepWorld}, false)" class="${btn} bg-red-600 hover:bg-red-700 text-white">${verb} without saving it</button>
                <button onclick="ServerApp.closeModal()" class="${btn} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Cancel: keep the server</button>
            </div>`;
        document.getElementById('modal-overlay').classList.remove('hidden');
    },

    async removeServer(keepWorld, library) {
        const dropBackups = !keepWorld && !!(document.getElementById('purge-backups') || {}).checked;      // 1.32.1
        this.closeModal();
        if (!this.activeServer) return;
        this.toggleConsole(true);
        const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}?keep_world=${keepWorld}${library ? '&library=true' : ''}${dropBackups ? '&delete_backups=true' : ''}`, { method: 'DELETE' });
        if (!res.ok) return alert(`Uninstall failed: ${await this.apiError(res)}`);
        this.activeServer = null;
        this.showDashboard();
        this.loadServers();
    },
	// Add inside your ServerApp object:

	exportWorld() {
		if (!this.activeServer) return;
		// Direct browser navigation forces the browser to download the payload as a file
		window.location.href = apiUrl(`/api/servers/${encodeURIComponent(this.activeServer.name)}/worlds/export`);
	},

	currentWorldName: null,

	// --- 1.30: the world map (World & Maps tab) ---
	// The map itself never runs at the panel's address: it is an iframe of the join site's own
	// port, opened with a one-minute ticket from the panel (core/mapsite.py).
	mapData: null,
	mapTimer: null,
	mapFrameKey: null,

	stopMapPolling() {
		if (this.mapTimer) { clearTimeout(this.mapTimer); this.mapTimer = null; }
	},

	async loadMap(keepFrame) {
		const box = document.getElementById('world-map-body');
		if (!box || !this.activeServer) return;
		const srv = this.activeServer, key = this.serverKey(srv);
		this.stopMapPolling();
		let d;
		try {
			const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/map`);
			if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
			d = await res.json();
		} catch (e) {
			box.innerHTML = '<p class="text-sm text-red-500">The map settings couldn\'t be loaded.</p>';
			return;
		}
		if (this.serverKey(this.activeServer) !== key) return;
		this.mapData = d;
		this.renderMap(d, keepFrame && this.mapFrameKey === key);
		if (d.draw && d.draw.state === 'drawing') this.mapTimer = setTimeout(() => this.loadMap(true), 10000);
	},

	mapOrigin(site) {
		// The join site's address as this browser reaches the panel; its public address when the
		// panel is opened from the internet by name and the join pages have one (1.21.9, 1.29)
		const here = location.hostname;
		const local = /^(localhost|[0-9.]+|\[?[0-9a-f:]+\]?)$/i.test(here) || here.endsWith('.local') || here.endsWith('.lan');
		if (site.join_url && !local) {
			try { const u = new URL(site.join_url); if (u.hostname !== here) return u.origin; } catch (e) {}
		}
		const host = here.includes(':') ? `[${here}]` : here;
		return `${site.scheme || 'http'}://${host}:${site.port}`;
	},

	async openMapFrame(newTab) {
		const srv = this.activeServer;
		if (!srv) return;
		const url = srv.node ? `/api/cluster/nodes/${encodeURIComponent(srv.node)}/servers/${encodeURIComponent(srv.name)}/map-ticket`
			: `/api/servers/${encodeURIComponent(srv.name)}/map/ticket`;
		const res = await fetch(url, { method: 'POST' });
		if (!res.ok) return alert(await this.apiError(res));
		let t = await res.json();
		// 1.30: a node's own panel opened from outside (through the master's tunnel) shows its
		// map through the master's join pages address, which reaches this node
		const here = location.hostname;
		const local = /^(localhost|[0-9.]+|\[?[0-9a-f:]+\]?)$/i.test(here) || here.endsWith('.local') || here.endsWith('.lan');
		let origin;
		if (t.via && !local) { origin = t.via.origin; t = Object.assign({}, t, { path: t.via.path, frame: t.via.frame }); }
		else origin = this.mapOrigin(t);
		const full = origin + t.path;
		if (newTab) return window.open(full, '_blank', 'noopener');
		const frame = document.getElementById('world-map-frame');
		if (!frame) return;
		// A frame can't show the browser's certificate warning, only an empty error. When the
		// browser doesn't trust the map's address yet (a self-signed certificate is trusted one
		// address and port at a time), say so and offer the new tab, where it can be accepted.
		const reachable = await fetch(origin + '/map/_rp/ping', { mode: 'no-cors', cache: 'no-store' }).then(() => true, () => false);
		const warn = document.getElementById('world-map-unreachable');
		// The check can say no where the frame still works (a browser that accepted the
		// certificate for pages but not for this check), so the map is always loaded and the
		// hint only shows beside it.
		if (warn) warn.classList.toggle('hidden', reachable);
		frame.src = origin + (t.frame || t.path); this.mapFrameKey = this.serverKey(srv);
	},

	mapSize(n) {
		if (n == null) return '';
		return n > 1073741824 ? `${(n / 1073741824).toFixed(1)} GB` : n > 1048576 ? `${(n / 1048576).toFixed(0)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;
	},

	renderMap(d, keepFrame) {
		const box = document.getElementById('world-map-body');
		const esc = t => this.escapeHtml(String(t ?? ''));
		const note = 'text-sm text-gray-600 dark:text-gray-300';
		const small = 'text-xs text-gray-500 dark:text-gray-400';
		const btn = 'px-4 py-2 rounded font-bold text-white bg-theme hover-bg-theme min-h-[44px] md:min-h-0';
		const grey = 'px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white min-h-[44px] md:min-h-0';
		const admin = this.isAdmin(), settings = this.can('settings');
		const m = d.map, s = d.settings, small_machine = d.machine && (d.machine.arm || (d.machine.memory && d.machine.memory <= 8 * 1073741824));
		const agree = id => `<label class="flex items-start gap-2 text-sm cursor-pointer"><input type="checkbox" id="${id}" class="mt-1"><span>BlueMap may download Minecraft's block textures from Mojang<br><span class="${small}">BlueMap draws the world with Minecraft's own textures, which it downloads once from Mojang (its <span class="font-mono">accept-download</span> setting).</span></span></label>`;
		if (!m) {
			if (!admin) { box.innerHTML = `<p class="${note}">This server has no map yet. An admin can add one here.</p>`; return; }
			if (d.can_draw) {
				box.innerHTML = `<p class="${note} mb-3">${d.kind === 'bedrock' ? 'Bedrock servers can\'t run map add-ons, so the panel draws the map itself: it copies the world, converts the copy to a Java world with Chunker and draws it with BlueMap.' : 'Vanilla servers can\'t run map plugins, so the panel draws the map itself with BlueMap\'s standalone renderer.'} It's drawn every night at 3:00 (you can change that), only when the world changed, at low priority so the game never waits. You see it here and, if you like, on the join page, with nothing to forward on the router.</p>
					${small_machine ? `<p class="${small} mb-3">On a Raspberry Pi or a small machine the first drawing of a big world can take hours; later ones only redo what changed${d.kind === 'bedrock' ? ' (Bedrock maps are drawn whole each time)' : ''}.</p>` : ''}
					${agree('map-agree')}
					<button onclick="ServerApp.addMap(null, this)" class="${btn} mt-3">Draw a map</button>
					<p id="map-msg" class="${small} mt-2"></p>`;
				return;
			}
			if (d.can_add.length) {
				const order = small_machine ? [...d.can_add].sort((a, b) => (a.id === 'squaremap' ? -1 : 0) - (b.id === 'squaremap' ? -1 : 0)) : d.can_add;
				box.innerHTML = `<p class="${note} mb-3">Add a map and players can see the world from above. It opens here and, if you like, on the join page, with nothing to forward on the router.</p>
					<div class="grid grid-cols-1 md:grid-cols-2 gap-3">${order.map(t => `<div class="rounded border border-gray-200 dark:border-gray-700 p-3">
						<p class="font-bold text-gray-900 dark:text-white">${esc(t.name)}${small_machine && t.id === 'squaremap' ? ' <span class="text-xs font-normal text-theme">suggested for this machine</span>' : ''}</p>
						<p class="${small} mb-2">${t.id === 'bluemap' ? 'A 3D map you can fly around. Drawing it takes more CPU and disk.' : 'A flat map from above, like a paper map. Small and light, good on a Raspberry Pi.'}</p>
						${t.id === 'bluemap' ? agree('map-agree') : ''}
						<button onclick="ServerApp.addMap('${esc(t.id)}', this)" class="${btn} mt-2">Add ${esc(t.name)}</button></div>`).join('')}</div>
					<p class="${small} mt-2">From Modrinth. The server needs a restart to start the map.</p><p id="map-msg" class="${small} mt-2"></p>`;
				return;
			}
			box.innerHTML = `<p class="${note}">This kind of server can't show a map.</p>`;
			return;
		}
		let status = '';
		if (m.drawn) {
			const st = d.draw || {};
			status = st.state === 'drawing' ? `Drawing now (started ${new Date(st.started * 1000).toLocaleTimeString()})…`
				: st.state === 'failed' ? `<span class="text-red-500">The last drawing failed: ${esc(st.error)}</span>`
				: st.finished ? `Drawn ${new Date(st.finished * 1000).toLocaleString()}` + (st.tiles === 0 ? `, but there's nothing to show yet: the map shows the places players have explored` : '') : 'Not drawn yet';
			if (st.next) status += ` · next ${new Date(st.next * 1000).toLocaleString()}`;
			else if (s.schedule === 'backup') status += ' · next after the next scheduled backup';
		} else {
			status = d.running ? 'live' : 'server stopped: showing the map as last drawn' + (m.id === 'dynmap' ? ' (Dynmap needs the server running)' : '');
		}
		const drawnOnce = !m.drawn ? !(d.needs_restart || (d.restart_for_settings && !d.size)) :(d.draw && (d.draw.finished || d.draw.state === 'drawing'));
		let warn = '';
		if (d.needs_restart) warn += `<p class="text-sm text-yellow-600 dark:text-yellow-400 mb-2">${esc(m.name)} is installed. Restart the server to start it; the map fills in as it draws.</p>`;
		else if (d.restart_for_settings && d.running) warn += `<p class="text-sm text-yellow-600 dark:text-yellow-400 mb-2">Restart the server so ${esc(m.name)} starts with the panel's settings (listening on this machine only${m.id === 'bluemap' ? ', textures allowed' : ''}); the map fills in as it draws.</p>`;
		if (d.accept_needed && !m.drawn && admin) warn += `<div class="rounded border border-yellow-400 p-3 mb-2"><p class="text-sm mb-2">BlueMap is waiting for permission to download Minecraft's textures, so it isn't drawing yet.</p><button onclick="ServerApp.saveMap({accept_download: true}, this)" class="${grey}">Allow it to download them</button></div>`;
		if (d.java_needed && m.drawn) warn += `<div class="rounded border border-yellow-400 p-3 mb-2"><p class="text-sm ${admin ? 'mb-2' : ''}">Drawing the map needs Java ${esc(d.java_needed)} or newer on this machine, for BlueMap. ${admin ? 'Install it, then press Draw now.' : 'An admin can install it.'}</p>${admin ? `<button onclick="ServerApp.installMapJava(${Number(d.java_needed)})" class="${grey}">Install Java ${esc(d.java_needed)}</button>` : ''}</div>`;
		const frame = drawnOnce ? `<div class="relative w-full rounded overflow-hidden border border-gray-200 dark:border-gray-700 bg-gray-900" style="height: min(70vh, 720px)"><iframe id="world-map-frame" title="World map" class="w-full h-full" referrerpolicy="same-origin" allow="fullscreen"></iframe></div><div id="world-map-unreachable" class="hidden mt-2 rounded border border-yellow-400 p-3"><p class="text-sm mb-2">If the map stays empty: it opens at this panel's join page address (port ${esc(d.site && d.site.port)}), and this browser can't reach it or doesn't trust its certificate yet. With the panel's own certificate, open the map in a new tab once and accept the warning there, then press Try again.</p><div class="flex flex-wrap gap-2"><button onclick="ServerApp.openMapFrame(true)" class="${grey}">Open in a new tab</button><button onclick="ServerApp.openMapFrame()" class="${grey}">Try again</button></div></div>` : m.drawn ? `<p class="${note}">The first drawing hasn't run yet.</p>` : '';
		const worlds = [['overworld', 'Overworld'], ['nether', 'Nether'], ['end', 'The End']];
		const sched = m.drawn && settings ? `<div class="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
				<label class="${small}">When to draw<select id="map-schedule" class="w-full mt-1 p-2 rounded bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 text-base md:text-sm">${Object.entries(d.schedules).map(([k, v]) => `<option value="${k}" ${s.schedule === k ? 'selected' : ''}>${esc(v)}</option>`).join('')}</select></label>
				<label class="${small}">At<input id="map-time" type="time" value="${esc(s.time)}" class="w-full mt-1 p-2 rounded bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 text-base md:text-sm"></label>
				<div class="${small}">Worlds<div class="flex flex-wrap gap-3 mt-1">${worlds.map(([k, v]) => `<label class="inline-flex items-center gap-1 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" id="map-world-${k}" ${s.worlds.includes(k) ? 'checked' : ''}> ${v}</label>`).join('')}</div></div>
			</div>` : '';
		if (!m.drawn && admin && !m.local && !s.local_only) warn += `<div class="rounded border border-gray-300 dark:border-gray-600 p-3 mb-2"><p class="text-sm mb-2">${esc(m.name)}'s own web server can be reached from the network on port ${esc(m.port)}. The panel can keep it on this machine only and show it through the panel instead, so the port needn't be open or forwarded.</p><button onclick="ServerApp.saveMap({local_only: true}, this)" class="${grey}">Show it only through the panel</button></div>`;
		const local = !m.drawn && admin ? `<label class="flex items-start gap-2 text-sm cursor-pointer"><input type="checkbox" id="map-local" ${s.local_only ? 'checked' : ''} class="mt-1"><span>Only through the panel<br><span class="${small}">${esc(m.name)}'s own web server listens on this machine only (port ${esc(m.port)}), so nothing needs opening or forwarding. Untick to reach it directly as before.</span></span></label>` : '';
		const explore = settings && m.id === 'bluemap' ? `<label class="block ${small}">Make new land as you look around the map<select id="map-explore" class="w-full md:w-auto mt-1 p-2 rounded bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 text-base md:text-sm">${[[0, 'Off'], [500, 'Up to 500 blocks around the view'], [1000, 'Up to 1,000 blocks around the view'], [2000, 'Up to 2,000 blocks around the view']].map(([k, v]) => `<option value="${k}" ${Number(s.explore ?? 1000) === k ? 'selected' : ''}>${v}</option>`).join('')}</select><span class="block mt-1">While you look at the map here and the server is running, it makes the land you're looking at that nobody has explored yet, one square at a time. Zoomed out further, only the middle of the view is made. Join page visitors never make land.</span></label>` : '';
		const settingsBox = (sched || local || explore) ? `<details class="mt-3"><summary class="cursor-pointer text-sm font-bold text-gray-900 dark:text-white min-h-[44px] md:min-h-0">Map settings</summary><div class="space-y-3 mt-3">${sched}${explore}${local}
				<button onclick="ServerApp.saveMapForm(this)" class="${grey}">Save</button></div></details>` : '';
		const rest = `			<div class="flex flex-wrap items-center justify-between gap-2 mt-2">
				<p class="${small}">${esc(m.name)}${m.drawn ? ' (drawn by the panel)' : ''} · ${status}${d.size ? ` · ${this.mapSize(d.size)}` : ''}</p>
				<div class="flex flex-wrap gap-2">
					${drawnOnce ? `<button onclick="ServerApp.openMapFrame(true)" class="${grey}">Open in a new tab ↗</button>` : ''}
					${m.drawn && settings ? `<button onclick="ServerApp.drawMap(this)" class="${grey}" ${d.draw && d.draw.state === 'drawing' ? 'disabled' : ''}>Draw now</button>` : ''}
					${m.drawn ? `<button onclick="ServerApp.showMapLog()" class="${grey}">Output</button>` : ''}
				</div>
			</div>
			<p class="${small} mt-1">Map blank? Open it in a new tab once: with the panel's own certificate the browser asks once for the public pages' port too. ${admin ? 'To show it on the join page, tick <b>Show the world map</b> under Public pages.' : ''}</p>
			${settingsBox}
			${admin && (m.drawn || d.size) ? `<div class="flex flex-wrap gap-2 mt-3">${d.size ? `<button onclick="ServerApp.deleteMapFiles(this)" class="${grey}">Delete the map</button>` : ''}${m.drawn ? `<button onclick="ServerApp.mapOff(this)" class="${grey}">Turn the map off</button>` : ''}</div>` : ''}
			<p id="map-msg" class="${small} mt-2"></p>`;
		// While a drawing runs this is called every 10 s: the open map keeps its frame (a new
		// frame would jump back to where the map opens), and the settings keep what's being typed
		const keep = keepFrame && drawnOnce && document.getElementById('world-map-frame') && document.getElementById('world-map-rest');
		if (keep) {
			document.getElementById('world-map-warn').innerHTML = warn;
			const restBox = document.getElementById('world-map-rest');
			const open = restBox.querySelector('details[open]');
			if (open && open.contains(document.activeElement)) return;
			restBox.innerHTML = rest;
			if (open) { const dd = restBox.querySelector('details'); if (dd) dd.open = true; }
			return;
		}
		box.innerHTML = `<div id="world-map-warn">${warn}</div>${frame}<div id="world-map-rest">${rest}</div>`;
		// A new iframe gets a fresh ticket (a ticket works for one minute)
		if (drawnOnce) this.openMapFrame(false);
	},

	mapMsg(text, ok) {
		const el = document.getElementById('map-msg');
		if (el) { el.className = `text-sm mt-2 ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'}`; el.innerText = text; }
	},

	async addMap(tool, button) {
		const agree = document.getElementById('map-agree');
		if ((!tool || tool === 'bluemap') && agree && !agree.checked) return this.mapMsg('Tick the box to let BlueMap download Minecraft\'s textures first.');
		button.disabled = true;
		this.mapMsg(tool ? 'Installing from Modrinth…' : 'Getting the map tools ready…', true);
		const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/map/add`, { method: 'POST',
			headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tool, accept_download: !!(agree && agree.checked) }) });
		if (!res.ok) { button.disabled = false; return this.mapMsg(await this.apiError(res)); }
		const d = await res.json();
		this.loadMap();
		if (d.restart && await rpConfirm('The map is installed. Restart the server now to start it?')) this.sendPower('restart');
	},

	async saveMap(body, button) {
		if (button) button.disabled = true;
		const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/map`, { method: 'PUT',
			headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		if (!res.ok) { if (button) button.disabled = false; return this.mapMsg(await this.apiError(res)); }
		this.loadMap(true);
	},

	saveMapForm(button) {
		const el = id => document.getElementById(id), body = {};
		if (el('map-schedule')) {
			body.schedule = el('map-schedule').value;
			body.time = el('map-time').value;
			body.worlds = ['overworld', 'nether', 'end'].filter(w => el(`map-world-${w}`).checked);
		}
		if (el('map-local')) body.local_only = el('map-local').checked;
		if (el('map-explore')) body.explore = Number(el('map-explore').value);
		this.saveMap(body, button);
	},

	async installMapJava(major) {
		if (await this.installJava(major, 'BlueMap, which draws the map, needs it.')) this.loadMap();
	},

	async drawMap(button) {
		button.disabled = true;
		const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/map/draw`, { method: 'POST' });
		if (!res.ok) { button.disabled = false; return this.mapMsg(await this.apiError(res)); }
		this.loadMap(true);
	},

	async showMapLog() {
		const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/map/log`);
		const d = res.ok ? await res.json() : { content: await this.apiError(res) };
		this.modalWide(true);
		document.getElementById('modal-content').innerHTML = `<h3 class="text-lg font-bold mb-2 text-gray-900 dark:text-white">The last drawing's output</h3>
			<pre class="text-xs bg-gray-900 text-green-400 p-3 rounded max-h-[60vh] overflow-auto whitespace-pre-wrap">${this.escapeHtml(d.content || 'Nothing yet.')}</pre>
			<button onclick="ServerApp.closeModal()" class="mt-4 w-full px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white font-bold">Close</button>`;
		document.getElementById('modal-overlay').classList.remove('hidden');
	},

	async deleteMapFiles(button) {
		if (!await rpConfirm('Delete the map\'s files? The map tool and its settings stay; the next drawing starts from scratch.')) return;
		button.disabled = true;
		const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/map/files`, { method: 'DELETE' });
		if (!res.ok) { button.disabled = false; return this.mapMsg(await this.apiError(res)); }
		this.loadMap();
	},

	async mapOff(button) {
		if (!await rpConfirm('Stop drawing this server\'s map? Its files stay until you delete them.')) return;
		button.disabled = true;
		const res = await api(`/api/servers/${encodeURIComponent(this.activeServer.name)}/map/off`, { method: 'POST' });
		if (!res.ok) { button.disabled = false; return this.mapMsg(await this.apiError(res)); }
		this.loadMap();
	},

	// Shows the active world (level-name in server.properties) above the rename box
	async loadWorldName() {
		const label = document.getElementById('current-world-name');
		if (!label || !this.activeServer) return;
		const serverName = this.activeServer.name;
		this.currentWorldName = null;
		label.innerText = 'Loading...';
		try {
			const res = await api(`/api/servers/${serverName}/properties`);
			if (!res.ok) throw new Error(`HTTP ${res.status}`);
			const props = await res.json();
			if (!this.activeServer || this.activeServer.name !== serverName) return;
			// The server falls back to "world" when level-name is not set
			this.currentWorldName = props['level-name'] || 'world';
			label.innerText = this.currentWorldName;
		} catch (e) {
			label.innerText = 'Unknown (could not read server.properties)';
		}
	},

	async renameWorld() {
		const newNameInput = document.getElementById('new-world-name');
		const newName = newNameInput.value.trim();

		if (!newName) return alert("Please enter a new world name.");
		if (newName === this.currentWorldName) return alert("That is already the current world name.");

		const from = this.currentWorldName ? `from '${this.currentWorldName}' ` : '';
		if(await rpConfirm(`Are you sure you want to rename the world ${from}to '${newName}'? The server will temporarily stop.`)) {
			this.toggleConsole(true);
			const res = await api(`/api/servers/${this.activeServer.name}/worlds/rename`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ new_name: newName })
			});
			if (!res.ok) {
				let detail = `HTTP ${res.status}`;
				try { detail = (await res.json()).detail || detail; } catch (e) {}
				return alert(`World not renamed: ${detail}`);
			}
			newNameInput.value = '';
			alert("World renamed successfully.");
			this.loadWorldName();
			this.loadServers();
		}
	},

	// --- Signed-in user, sign out, panel user management ---
	renderCurrentUser() {
		const u = this.currentUser;
		if (!u) return;
		const trusted = u.source === 'trusted';   // on a trusted LAN, not signed in
		document.getElementById('current-user-name').innerText = trusted ? 'Local network' : u.username;
		document.getElementById('current-user-detail').innerText = trusted
			? 'Not signed in · user'
			: `${u.source === 'linux' ? (this.onWindows() ? 'Windows account' : 'Linux account') : 'Panel account'} · ${u.role}`;
		document.getElementById('current-user-name').title = document.getElementById('current-user-detail').innerText;
		const signOut = document.getElementById('btn-sign-out');
		signOut.innerHTML = `<span class="rp-ico">${trusted ? '🔑' : '🚪'}</span> ${trusted ? 'Sign in' : 'Sign out'}`;
		signOut.title = trusted ? 'Sign in' : 'Sign out';
		signOut.onclick = trusted ? () => window.location.assign('/static/login.html') : () => this.logout();
		document.getElementById('btn-manage-users').classList.toggle('hidden', u.role !== 'admin');
		document.getElementById('btn-panel-settings').classList.toggle('hidden', u.role !== 'admin');
		document.getElementById('btn-change-password').classList.toggle('hidden', trusted);
		// Uninstall and purge are admin-only (the API refuses them too)
		document.querySelectorAll('.admin-only').forEach(el => el.classList.toggle('hidden', u.role !== 'admin'));
		document.getElementById('uninstall-admin-note').classList.toggle('hidden', u.role === 'admin');
		const banner = document.getElementById('https-error-banner');
		banner.innerText = u.https_error ? `⚠️ ${u.https_error} Check Panel Settings.` : '';
		banner.classList.toggle('hidden', !u.https_error);
		// Clusters: a master gets the Cluster page (signed-in users only); a node shows who manages it
		const c = u.cluster || { role: 'standalone' };
		document.getElementById('btn-cluster').classList.toggle('hidden', c.role !== 'master' || trusted);
		const badge = document.getElementById('cluster-badge');
		badge.innerText = c.role === 'node' ? `Node of ${c.name} · managed by ${c.master_name}`
			: c.role === 'master' ? `Master of cluster ${c.name}` : '';
		badge.classList.toggle('hidden', c.role === 'standalone');
	},

	// --- 1.18: Panel Settings → SFTP (its own switch; saving it never restarts the panel) ---
	async loadSftpSettings(message, ok) {
		const box = document.getElementById('set-sftp');
		if (!box) return;
		const res = await fetch('/api/sftp');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = this.sftpInfo = await res.json();
		this.setBadge('sftp', d.enabled ? (d.running ? 'On' : 'Not running') : 'Off', d.enabled ? (d.running ? 'ok' : 'warn') : 'off');
		const esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const state = !d.available ? `<p class="text-sm text-yellow-700 dark:text-yellow-300 mb-2">SFTP needs the ${esc(d.package)} package. Install it on this server with <span class="font-mono">sudo apt install ${esc(d.package)}</span>, then turn it on here.</p>`
			: d.enabled ? `<p class="${note} mb-2">${d.running ? `<span class="text-green-600 dark:text-green-400 font-bold">Running</span> on port ${esc(d.port)}.` : '<span class="text-red-500 font-bold">Not running.</span> Check <span class="font-mono">systemctl status redstonepanel-sftp</span>.'}${d.host_key ? ` Host key: <span class="font-mono break-all">${esc(d.host_key)}</span>` : ''}</p>` : '';
		box.innerHTML = `
			<label class="flex items-start gap-2 mb-2 text-sm ${d.available ? 'cursor-pointer' : ''}">
				<input type="checkbox" id="set-sftp-on" ${d.enabled ? 'checked' : ''} ${d.available ? '' : 'disabled'} class="mt-1">
				<span><b class="text-gray-900 dark:text-white">Let people move files with FileZilla or WinSCP (SFTP)</b></span>
			</label>
			${this.setHint('They sign in as <span class="font-mono">account.server</span> (shown on each server\'s Files tab) with their panel password or an SSH key, and see only that server\'s folder. Admins reach every server; other accounts need <b>Files</b> on it (👥 Users). Accounts with two-factor must use a key.', 'How people sign in', 'ml-6 mb-3')}
			<div class="flex flex-wrap items-end gap-2 mb-2">
				<label class="${note}">Port<br><input id="set-sftp-port" type="number" min="1" max="65535" value="${esc(d.port)}" ${d.available ? '' : 'disabled'} class="${field} w-28 mt-1"></label>
				<button onclick="ServerApp.saveSftpSettings(this)" ${d.available ? '' : 'disabled'} class="px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold text-sm disabled:opacity-50">Save SFTP</button>
			</div>
			${state}
			<p id="set-sftp-msg" class="${message ? '' : 'hidden'} text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-1">${esc(message || '')}</p>
			${this.setHint('The port is opened in this server\'s firewall (ufw). People outside your home also need it forwarded on your router.', 'Reaching it from outside your home')}`;
	},

	async saveSftpSettings(button) {
		button.disabled = true;
		const res = await fetch('/api/settings/sftp', {
			method: 'PUT', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ enabled: document.getElementById('set-sftp-on').checked,
			                       port: parseInt(document.getElementById('set-sftp-port').value, 10) || 0 })
		});
		if (!res.ok) return this.loadSftpSettings(await this.apiError(res), false);
		const d = await res.json();
		this.loadSftpSettings(d.enabled ? `SFTP is on, port ${d.port}.` : 'SFTP is off.', true);
	},

	// --- 1.29: Panel Settings → Cloudflare Tunnel. With cloudflared running, the panel puts its own
	// names (the panel, the join pages) on the tunnel and in DNS, and keeps them in step.
	// --- 1.29: Server names on Cloudflare. 1.29.1: a host name per machine (minecraft.example.org,
	// an A record to its public address, kept up to date) that every server on it shares with its
	// port; a name per server is optional (a CNAME to the host name, plus SRV for Java) ---
	async loadServerNames(message, ok) {
		const box = document.getElementById('set-server-names');
		if (!box) return;
		const res = await fetch('/api/settings/server-names');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = this.namesInfo = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const grey = 'px-3 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-sm text-gray-900 dark:text-white disabled:opacity-50';
		const main = 'px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold text-sm disabled:opacity-50';
		const named = d.servers.filter(s => s.host);
		const hosts = (d.hosts || []).filter(h => h.name && (h.member === 'local' || h.mode === 'own'));
		const badge = (t, tone) => { if (this.setBadge) this.setBadge('server-names', t, tone); };
		if (d.cluster_role === 'node') {
			badge('On the master', 'off');
			box.innerHTML = `<p class="${note}">This panel is a cluster node. Names are set on the master, which names this machine and its servers too.</p>`;
			return;
		}
		if (!d.ready) {
			badge('Not set up', 'off');
			box.innerHTML = `<p class="${note}">First add the API token and choose your domain in the <b>Cloudflare Tunnel</b> card. Names use the same token (Zone · DNS · Edit). No tunnel is needed for them.</p>`;
			return;
		}
		const errs = named.filter(s => s.error).length + (d.hosts || []).filter(h => h.error).length;
		const on = hosts.length + named.length;
		badge(!on ? 'Off' : d.ip_error || errs ? 'Needs attention' : hosts.length ? hosts.map(h => h.name).join(', ') : `${named.length} name${named.length === 1 ? '' : 's'}`,
			!on ? 'off' : d.ip_error || errs ? 'warn' : 'ok');
		const nameBox = (attr, value, placeholder, label) => `
			<span class="flex items-center flex-1 min-w-[12rem]">
				<input ${attr} value="${esc(value)}" placeholder="${esc(placeholder)}" maxlength="63" class="${field} w-full min-w-0 font-mono" aria-label="${esc(label)}">
				<span class="ml-1 text-sm font-mono text-gray-500 dark:text-gray-400 whitespace-nowrap">.${esc(d.zone)}</span>
			</span>`;
		const hostStatus = h => {
			if (!h.name) return '';
			const own = h.status === 'yours' || h.status === 'adopted' || (h.status === 'error' && /your own record/.test(h.error));
			const line = {
				made: `<span class="text-green-600 dark:text-green-400">✓ In Cloudflare, pointing at <b class="font-mono">${esc(h.points_at)}</b>.</span>`,
				yours: `<span class="text-green-600 dark:text-green-400">✓ Your own record already points at <b class="font-mono">${esc(h.points_at)}</b>. The panel uses it as it is.</span>`,
				adopted: `<span class="text-green-600 dark:text-green-400">✓ Your own record. The panel keeps it pointing at <b class="font-mono">${esc(h.points_at)}</b>.</span>`,
				error: `<span class="text-red-500">${esc(h.error)}</span>`,
			}[h.status] || `<span class="text-yellow-700 dark:text-yellow-300">Not in Cloudflare yet. Save to make it.</span>`;
			return `<p class="text-xs mt-1">${line}</p>${own ? `
				<label class="flex items-start gap-2 text-xs text-gray-700 dark:text-gray-300 mt-1 cursor-pointer"><input type="checkbox" data-host-take="${esc(h.member)}" ${h.take_over ? 'checked' : ''} class="mt-0.5">
					<span><b>Let the panel keep it up to date</b> when the public address changes. It's never deleted: removing the names leaves it in Cloudflare.</span></label>` : ''}`;
		};
		const local = (d.hosts || []).find(h => h.member === 'local') || { member: 'local', name: '', label: '' };
		const fill = !local.name && local.suggest;
		const label = n => n && d.zone && n.endsWith('.' + d.zone) ? n.slice(0, -d.zone.length - 1) : n;
		const nodeRow = h => {
			const m = esc(h.member), mode = h.mode || 'auto';
			const found = h.found_ip
				? (h.own_address
					? `Its public address is <b class="font-mono">${esc(h.found_ip)}</b>, not this panel's, so it gets its own host name.`
					: `Same public address as this panel (<b class="font-mono">${esc(h.found_ip)}</b>): its servers use ${local.name ? `<b class="font-mono">${esc(local.name)}</b>` : 'this panel\'s host name'}. Nothing to set.`)
				: (h.found_error ? `<span class="text-red-500">${esc(h.found_error)}</span>` : 'Save to ask it for its public address.');
			const showName = mode === 'own' || (mode === 'auto' && (h.own_address || h.name));
			return `
			<div class="py-2 border-t border-gray-100 dark:border-gray-700" data-host-row="${m}">
				<div class="flex flex-wrap items-center gap-2">
					<span class="w-40 shrink-0 text-sm font-bold text-gray-900 dark:text-white truncate">${esc(h.member_name)} <span class="${note} font-normal">node</span></span>
					<select data-host-mode="${m}" class="${field} py-1" onchange="const r = this.closest('[data-host-row]'); r.querySelector('[data-own-name]').classList.toggle('hidden', this.value === 'same'); r.querySelector('[data-own-ip]').classList.toggle('hidden', this.value !== 'own')">
						<option value="auto" ${mode === 'auto' ? 'selected' : ''}>Find out by itself</option>
						<option value="same" ${mode === 'same' ? 'selected' : ''}>Same address as this panel</option>
						<option value="own" ${mode === 'own' ? 'selected' : ''}>Its own address, typed</option>
					</select>
					<span data-own-ip class="${mode === 'own' ? '' : 'hidden'}"><input data-host-ip="${m}" value="${esc(h.ip || h.suggest_ip)}" placeholder="public IPv4" class="${field} w-40 font-mono py-1" aria-label="Public address of ${esc(h.member_name)}"></span>
				</div>
				${mode === 'auto' ? `<p class="${note} mt-1">${found}${h.found_at && h.found_ip ? ` <span>(asked ${esc(new Date(h.found_at * 1000).toLocaleTimeString())})</span>` : ''}</p>` : ''}
				<div data-own-name class="${showName ? '' : 'hidden'} mt-2 flex flex-wrap items-center gap-2">${nameBox(`data-host-name="${m}"`, h.label, 'vps1', 'Host name for ' + h.member_name)}</div>
				${h.status && h.status !== 'needs_name' ? hostStatus(h) : h.status === 'needs_name' ? `<p class="text-xs text-yellow-700 dark:text-yellow-300 mt-1">Type a host name for it and save, so its servers get the right address.</p>` : ''}
			</div>`;
		};
		const nodes = (d.hosts || []).filter(h => h.member !== 'local');
		const players = s => {
			const p = s.players || {};
			const parts = [p.java ? `Java: <b class="font-mono">${esc(p.java)}</b>` : '',
				p.bedrock ? `Bedrock: <b class="font-mono">${esc(p.bedrock.host)}</b> port <b class="font-mono">${esc(p.bedrock.port)}</b>` : ''].filter(Boolean);
			if (s.host && !s.live) return `<span class="text-yellow-700 dark:text-yellow-300">${esc(s.host)} isn't in Cloudflare yet</span>`;
			return parts.length ? 'Players type ' + parts.join(' · ') + (s.host && s.edition === 'Java' && s.srv ? ` <span class="${note}">(an SRV record sends Java players to port ${esc(s.port)})</span>` : '') : '';
		};
		// Grouped under each machine (this panel first), so a long machine name is never cut off
		const row = s => `
			<div class="py-2 border-b border-gray-100 dark:border-gray-700 last:border-0">
				<div class="flex flex-wrap items-center gap-2">
					<span class="w-40 shrink-0 text-sm font-bold text-gray-900 dark:text-white break-all">${esc(s.name)}</span>
					<span class="${note} w-40 shrink-0 whitespace-nowrap">${esc(s.edition || '?')} · port ${esc(s.port || '?')}</span>
					${nameBox(`data-names-key="${esc(s.key)}"`, s.label, 'none', 'Name for ' + s.name + (s.member_name ? ' on ' + s.member_name : ''))}
				</div>
				${players(s) ? `<p class="${note} mt-1">${players(s)}</p>` : ''}
				${s.error ? `<p class="text-xs text-red-500 mt-1">${esc(s.error)}</p>` : ''}
			</div>`;
		const groups = [];
		d.servers.forEach(s => {
			const machine = s.member_name || '';
			let g = groups.find(x => x.machine === machine);
			if (!g) groups.push(g = { machine, servers: [] });
			g.servers.push(s);
		});
		groups.sort((x, y) => (x.machine ? 1 : 0) - (y.machine ? 1 : 0) || x.machine.localeCompare(y.machine));
		const rows = groups.map(g => `
			<div class="mt-3 first:mt-0">
				<p class="text-xs uppercase tracking-wider text-theme bg-gray-100 dark:bg-gray-900 rounded px-2 py-1">🖥️ ${g.machine ? esc(g.machine) : 'This panel'} <span class="${note} normal-case tracking-normal">· ${g.servers.length} server${g.servers.length === 1 ? '' : 's'}</span></p>
				${g.servers.map(row).join('')}
			</div>`).join('');
		const last = d.last || {};
		box.innerHTML = `
			${message ? `<p class="text-sm mb-2 ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'}">${esc(message)}</p>` : ''}
			<p class="text-sm font-bold text-gray-900 dark:text-white mb-1">Host name <span class="${note} font-normal">(every server here is reached at it, with its port)</span></p>
			<div class="mb-3" data-host-row="local">
				<div class="flex flex-wrap items-center gap-2">
					<span class="w-40 shrink-0 text-sm font-bold text-gray-900 dark:text-white">This panel</span>
					${nameBox('data-host-name="local"', fill ? label(local.suggest) : local.label, 'minecraft', 'Host name for this panel')}
				</div>
				${fill ? `<p class="${note} mt-1">Filled in from Port forwarding's public address. Save to use it.</p>` : ''}
				${hostStatus(local)}
				<p class="text-sm text-gray-700 dark:text-gray-300 mt-2 mb-1">Public address: ${d.current_ip ? `<b class="font-mono">${esc(d.current_ip)}</b>` : '<i>not found yet</i>'}${d.ip_at ? ` <span class="${note}">(checked ${esc(new Date(d.ip_at * 1000).toLocaleTimeString())}, again every ${Math.round(d.check_every / 60)} minutes)</span>` : ''}</p>
				${d.ip_error ? `<p class="text-sm text-red-500 mb-1">${esc(d.ip_error)}</p>` : ''}
				${!d.ip_error && last.ok === false && last.error && !errs ? `<p class="text-sm text-red-500 mb-1">${esc(last.error)}</p>` : ''}
				<div class="space-y-1">
					<label class="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300 cursor-pointer"><input type="radio" name="names-ip-mode" value="auto" ${d.ip_mode === 'auto' ? 'checked' : ''} class="mt-1" onchange="document.getElementById('names-ip').disabled = true">
						<span><b>Find it by itself</b> <span class="${note}">(asks Cloudflare which address this machine's traffic comes from)</span></span></label>
					<label class="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300 cursor-pointer"><input type="radio" name="names-ip-mode" value="typed" ${d.ip_mode === 'typed' ? 'checked' : ''} class="mt-1" onchange="document.getElementById('names-ip').disabled = false">
						<span><b>Always use this address</b> <input id="names-ip" value="${esc(d.ip)}" placeholder="203.0.113.7" ${d.ip_mode === 'typed' ? '' : 'disabled'} class="${field} ml-1 w-40 font-mono py-1 disabled:opacity-50"></span></label>
				</div>
				${nodes.map(nodeRow).join('')}
			</div>
			<details class="mb-3 rounded border border-gray-200 dark:border-gray-700 p-2" ${named.length ? 'open' : ''}>
				<summary class="text-sm font-bold text-gray-900 dark:text-white cursor-pointer">Names for single servers <span class="${note} font-normal">(optional${named.length ? `, ${named.length} set` : ''})</span></summary>
				<p class="${note} my-2">Only if you want one, like <span class="font-mono">survival.${esc(d.zone)}</span>. It points at the host name (a CNAME), and a Java server on another port also gets an SRV record, so Java players can leave the port off. Bedrock players still type the port. Leave empty for none.</p>
				<label class="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300 cursor-pointer mb-2"><input type="checkbox" id="names-java-proxy" ${d.java_proxy ? 'checked' : ''} class="mt-1">
					<span><b>A proxy routes Java players by name</b> <span class="${note}">(HAProxy, mc-router, Velocity, …, listening on port 25565). Java names then get no SRV record and players type just the name, with no port; a Java server may use its machine's host name. Each Java server needs its own name. Bedrock players still type the port.</span></span></label>
				<div>${rows || `<p class="${note}">No servers yet.</p>`}</div>
			</details>
			<div class="flex flex-wrap gap-2">
				<button onclick="ServerApp.saveServerNames(this)" class="${main}">Save names</button>
				${on ? `<button onclick="ServerApp.serverNamesAction(this, 'check')" class="${grey}">Check now</button>
				<button onclick="ServerApp.serverNamesAction(this, 'remove')" class="${grey}">Remove all names</button>` : ''}
			</div>`;
	},

	async saveServerNames(button) {
		const names = {}, hosts = {}, q = sel => document.querySelector(`#set-server-names ${sel}`);
		document.querySelectorAll('#set-server-names [data-names-key]').forEach(i => { names[i.dataset.namesKey] = i.value.trim(); });
		document.querySelectorAll('#set-server-names [data-host-row]').forEach(row => {
			const m = row.dataset.hostRow, take = q(`[data-host-take="${m}"]`), mode = q(`[data-host-mode="${m}"]`);
			const h = { name: (q(`[data-host-name="${m}"]`) || {}).value?.trim() || '', take_over: !!(take && take.checked) };
			if (m !== 'local') { h.mode = mode ? mode.value : 'auto'; h.ip = h.mode === 'own' ? ((q(`[data-host-ip="${m}"]`) || {}).value?.trim() || '') : ''; if (h.mode === 'same') h.name = ''; }
			hosts[m] = h;
		});
		const mode = (document.querySelector('#set-server-names input[name="names-ip-mode"]:checked') || {}).value || 'auto';
		const proxy = document.getElementById('names-java-proxy');
		const body = { names, hosts, ip_mode: mode, ...(proxy ? { java_proxy: proxy.checked } : {}) };
		if (mode === 'typed') body.ip = document.getElementById('names-ip').value.trim();
		button.disabled = true; button.textContent = 'Saving…';
		const res = await fetch('/api/settings/server-names', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		if (!res.ok) return this.loadServerNames(await this.apiError(res), false);
		const d = await res.json();
		const bad = d.servers.filter(s => s.error).length + (d.hosts || []).filter(h => h.error).length;
		this.loadServerNames(d.ip_error || (bad ? `Saved. ${bad} name${bad === 1 ? '' : 's'} couldn't be made: see below.` : 'Saved. Cloudflare has the names; players can use them within a minute or two.'), !d.ip_error && !bad);
	},

	async serverNamesAction(button, what) {
		if (what === 'remove' && !await rpConfirm('Remove every name the panel made in Cloudflare? Records you made yourself stay. Players will need the address again.')) return;
		button.disabled = true;
		const res = await fetch(`/api/settings/server-names/${what}`, { method: 'POST' });
		if (!res.ok) return this.loadServerNames(await this.apiError(res), false);
		this.loadServerNames(what === 'remove' ? 'Removed every name the panel made in Cloudflare.' : 'Checked: Cloudflare is up to date.', true);
	},

	async loadTunnelSettings(message, ok, extra) {
		const box = document.getElementById('set-tunnel');
		if (!box) return;
		const res = await fetch('/api/settings/tunnel');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = this.tunnelInfo = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		this.setBadge('tunnel', d.cluster_role === 'node' ? 'On the master' : d.applied ? ((d.found || {}).running ? 'On' : 'Set up · not running') : 'Not set up',
			d.cluster_role !== 'node' && d.applied ? ((d.found || {}).running ? 'ok' : 'warn') : 'off');
		if (this.namesInfo && this.namesInfo.ready !== !!(d.has_token && d.zone_id)) this.loadServerNames();   // token or domain changed
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const grey = 'px-3 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-sm text-gray-900 dark:text-white disabled:opacity-50';
		const main = 'px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold text-sm disabled:opacity-50';
		if (d.cluster_role === 'node') {
			box.innerHTML = `<p class="${note}">This panel is a cluster node. In a cluster only the master is reachable from the internet: set up Cloudflare Tunnel on the master. It serves the public pages of every server, this node's too.${d.found.running ? ' <b class="text-yellow-700 dark:text-yellow-300">cloudflared is running on this node</b>, so it may be reachable from the internet by itself.' : ''}</p>`;
			return;
		}
		const f = d.found || {};
		const applied = d.applied;
		const kind = d.where === 'elsewhere' ? 'on another machine (a tunnel managed in Cloudflare)'
			: !f.installed ? null
			: f.mode === 'remote' ? `on this machine, tunnel managed in Cloudflare${f.tunnel_id ? ` (<span class="font-mono">${esc(f.tunnel_id.slice(0, 8))}…</span>)` : ''}`
			: f.mode === 'local' ? `on this machine, tunnel managed in the file <span class="font-mono break-all">${esc(f.config)}</span>`
			: 'on this machine, but its tunnel wasn\'t found (no token and no config file)';
		const found = kind
			? `<p class="text-sm mb-2">${f.running || d.where === 'elsewhere' ? '<span class="text-green-600 dark:text-green-400 font-bold">cloudflared</span>' : '<span class="text-red-500 font-bold">cloudflared isn\'t running</span>'} ${kind}. <button onclick="ServerApp.tunnelDetect(this)" class="underline text-theme">Look again</button></p>`
			: `<p class="text-sm mb-2">cloudflared isn't set up on this machine yet. Paste the API token, choose the domain and the names, then press <b>Set up a tunnel</b>: the panel installs cloudflared from Cloudflare's own package source, makes a tunnel in your Cloudflare account and starts it. Nothing to run yourself. <button onclick="ServerApp.tunnelDetect(this)" class="underline text-theme">Look again</button></p>`;
		const made = d.made && d.made.tunnel ? `<p class="${note} mb-2">The panel set this tunnel up (<span class="font-mono">${esc(d.made.name)}</span>, ${esc(new Date(d.made.at * 1000).toLocaleString())}). <b>Remove the tunnel</b> takes all of it away again.</p>` : '';
		const setup = d.can_setup && !applied;
		const ready = f.installed || d.where === 'elsewhere';
		const zones = d.zones.map(z => `<option value="${esc(z.id)}" ${z.id === d.zone_id ? 'selected' : ''}>${esc(z.name)}</option>`).join('');
		const links = applied ? (applied.rules || []).map(r => {
			const url = `https://${r.hostname}${r.path ? '/join' : ''}`;
			return `<a href="${esc(url)}" target="_blank" rel="noopener" class="underline text-theme font-mono">${esc(url)} ↗</a>`;
		}).join(' · ') : '';
		const pv = d.preview || {};
		const last = d.last || {};
		const signInNote = !(this.settingsData || {}).require_2fa_admins && d.panel_public && d.panel_host
			? `<p class="text-xs text-yellow-700 dark:text-yellow-300 mt-1">Recommended while the panel is public: tick <b>Require two-factor for admins</b> under <button onclick="ServerApp.openPanelSettings('signin')" class="underline">Basics → Sign-in</button>.</p>` : '';
		box.innerHTML = `
			${found}${made}
			<div class="flex flex-wrap gap-4 mb-2 text-sm">
				<label class="flex items-center gap-2 cursor-pointer"><input type="radio" name="tunnel-where" value="here" ${d.where === 'here' ? 'checked' : ''} onchange="ServerApp.tunnelWhere()"> cloudflared runs on this machine</label>
				<label class="flex items-center gap-2 cursor-pointer"><input type="radio" name="tunnel-where" value="elsewhere" ${d.where === 'elsewhere' ? 'checked' : ''} onchange="ServerApp.tunnelWhere()"> on another machine</label>
			</div>
			<div id="tunnel-elsewhere" class="${d.where === 'elsewhere' ? '' : 'hidden'} grid grid-cols-1 sm:grid-cols-2 gap-2 mb-2">
				<label class="${note}">That machine's address<input id="tunnel-cf-ip" value="${esc(d.cloudflared_ip)}" placeholder="10.0.0.2" class="${field} mt-1 font-mono"></label>
				<label class="${note}">This panel's address, as that machine reaches it<input id="tunnel-origin" value="${esc(d.origin_host)}" placeholder="this machine's address" class="${field} mt-1 font-mono"></label>
				<label class="${note} sm:col-span-2">Tunnel<span class="flex gap-2 mt-1"><select id="tunnel-id" class="${field}"><option value="${esc(d.tunnel_id)}">${d.tunnel_id ? esc(d.tunnel_id) : 'Choose after saving the token'}</option></select><button onclick="ServerApp.tunnelList(this)" class="${grey} whitespace-nowrap">Load my tunnels</button></span></label>
			</div>
			<label class="${note} block mb-1">Cloudflare API token ${d.has_token ? `(saved, ends <span class="font-mono">${esc(d.token_hint)}</span>)` : ''}
				<input id="tunnel-token" type="password" autocomplete="off" placeholder="${d.has_token ? 'Paste a new token to replace it' : 'Paste the API token'}" class="${field} mt-1 font-mono"></label>
			<p class="${note} mb-1">Kept on this machine, never shown again.${f.mode === 'local' && d.where === 'here' ? ' For a tunnel managed in a file the token is optional: it only adds the DNS names.' : ''}${d.has_token ? ` <button onclick="ServerApp.saveTunnel(this, { forget_token: true })" class="underline text-red-600">Forget the token</button>` : ''}</p>
			${this.setHint('Use a profile token: <a href="https://dash.cloudflare.com/profile/api-tokens" target="_blank" rel="noopener" class="underline text-theme">Cloudflare → My Profile → API Tokens ↗</a> → Create Token → Custom token, with two policies. <b>Account</b> (Account Resources: include your account): <b>Cloudflare One Connector: cloudflared · Edit</b> (once called Cloudflare Tunnel), and <b>Access: Apps and Policies · Edit</b> only for Cloudflare Access. <b>Zone</b> (Zone Resources: your domain): <b>Zone · Read</b> and <b>DNS · Edit</b>. The summary must show both your account and your domain.', 'How to make the API token', 'mb-3')}
			<label class="${note} block mb-2">Domain<select id="tunnel-zone" class="${field} mt-1" ${d.zones.length ? '' : 'disabled'}>${d.zones.length ? `<option value="">Choose…</option>${zones}` : '<option>Save a token first</option>'}</select></label>
			<div class="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-2">
				<label class="${note}">Panel's name<input id="tunnel-panel" value="${esc(d.panel_host)}" placeholder="panel${d.zone ? '.' + esc(d.zone) : '.example.org'}" class="${field} mt-1 font-mono"><span class="block mt-1">Sign in with Discord uses this name once applied.</span></label>
				<label class="${note}">Public pages' name<input id="tunnel-join" value="${esc(d.join_host)}" placeholder="play${d.zone ? '.' + esc(d.zone) : '.example.org'}" class="${field} mt-1 font-mono"><span class="block mt-1">Every join link, and Sign in with Discord on public pages, uses this name once applied. Use a name of its own, not one that points players at your game servers.</span></label>
			</div>
			<label class="flex items-start gap-2 mb-1 text-sm cursor-pointer"><input type="checkbox" id="tunnel-panel-public" ${d.panel_public ? 'checked' : ''} class="mt-1"><span><b class="text-gray-900 dark:text-white">Public access to the admin panel</b><br><span class="${note}">Off: only the public pages are public.</span></span></label>
			${this.setHint('On: the panel opens at its name from anywhere, behind its sign-in. Off: only the public pages are public, and the panel is reached on your own network as today.', 'What\'s this?', 'ml-6 mb-1')}
			${signInNote}
			${d.cluster_role === 'master' && (d.nodes || []).length ? `
			<div class="mt-3 mb-2 p-3 rounded border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50">
				<p class="text-sm font-bold text-gray-900 dark:text-white">Node dashboards (optional)</p>
				<p class="${note} mb-2">Give a node a name to open its own panel from anywhere, through this master's tunnel. The node isn't published by itself: cloudflared here reaches it on your network over HTTPS and checks its certificate with the cluster's CA. Leave a name empty to keep that node on your network only.${d.where !== 'here' ? ' <b>Needs cloudflared on this machine.</b>' : ''}</p>
				<div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
				${d.nodes.map(n => `<label class="${note}">${esc(n.name)} <span class="font-mono">(${esc(n.url)})</span><input id="tunnel-node-${esc(n.id)}" data-node="${esc(n.id)}" value="${esc((d.node_hosts || {})[n.id] || '')}" placeholder="${esc(String(n.name).toLowerCase().replace(/[^a-z0-9-]+/g, '-').replace(/^-+|-+$/g, '') || 'node')}${d.zone ? '.' + esc(d.zone) : '.example.org'}" class="${field} mt-1 font-mono"></label>`).join('')}
				</div>
				<p class="${note} mt-2">Turn on <b>Require two-factor for admins</b> on each node you name: its sign-in page will be on the internet.</p>
			</div>` : ''}
			<label class="flex items-start gap-2 mt-2 mb-1 text-sm cursor-pointer"><input type="checkbox" id="tunnel-access" ${d.access ? 'checked' : ''} class="mt-1"><span><b class="text-gray-900 dark:text-white">Cloudflare Access in front of the panel</b> (recommended, optional)<br><span class="${note}">Only these email addresses get in:</span></span></label>
			${this.setHint(`Before even seeing the panel\'s sign-in page${d.cluster_role === 'master' && Object.keys(d.node_hosts || {}).length ? ' (and the named node dashboards)' : ''}, visitors enter a code Cloudflare emails them. Only the addresses listed here get one.`, 'What\'s this?', 'ml-6 mb-1')}
			<textarea id="tunnel-emails" rows="2" placeholder="you@example.org" class="${field} font-mono mb-2">${esc((d.access_emails || []).join('\n'))}</textarea>
			${d.system === 'windows' ? `<p class="${note} mb-2">Passkeys belong to the address they were made at: add one again after signing in at the panel's new name.</p>` : ''}
			<div class="flex flex-wrap gap-2 mb-2">
				<button onclick="ServerApp.saveTunnel(this)" class="${grey}">Save</button>
				${setup ? `<button onclick="ServerApp.setupTunnel(this)" class="${main}">Set up a tunnel</button>` : ''}
				${ready && !setup || applied ? `<button onclick="ServerApp.applyTunnel(this)" class="${main}">${applied ? 'Apply changes' : 'Apply'}</button>` : ''}
				${applied ? `<button onclick="ServerApp.checkTunnel(this)" class="${grey}">Check from outside</button>` : ''}
				${applied && !(d.made && d.made.tunnel) ? `<button onclick="ServerApp.removeTunnel(this)" class="${grey}">Remove</button>` : ''}
				${d.made && d.made.tunnel ? `<button onclick="ServerApp.teardownTunnel(this)" class="${grey}">Remove the tunnel</button>` : ''}
				${d.made && !d.made.tunnel && d.made.program && !applied ? `<button onclick="ServerApp.teardownTunnel(this, true)" class="${grey}">Uninstall cloudflared</button>` : ''}
			</div>
			${d.made && d.made.tunnel && d.made.program ? `<label class="flex items-center gap-2 mb-2 ${note} cursor-pointer"><input type="checkbox" id="tunnel-remove-program"> When removing the tunnel, also uninstall cloudflared (the panel installed it)</label>` : ''}
			<p id="tunnel-msg" class="${message ? '' : 'hidden'} text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-1 whitespace-pre-line">${esc(message || '')}</p>
			${extra || ''}
			${applied ? `<p class="text-sm mb-1">In place since ${esc(new Date(applied.at * 1000).toLocaleString())}: ${links || 'no names'}</p>` : ''}
			${last.ok === false ? `<p class="text-sm text-red-500 mb-1">The last update failed: ${esc(last.error)}</p>` : ''}
			${(last.commands || []).length ? `<p class="${note} mt-1">Without a token, add the DNS names yourself on the machine cloudflared runs on:</p><pre class="mt-1 p-2 rounded bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 text-xs font-mono whitespace-pre overflow-x-auto">${esc(last.commands.join('\n'))}</pre>` : ''}
			${pv.error ? `<p class="${note} mt-1">${esc(pv.error)}</p>` : (pv.changes || []).length ? `<p class="${note} mt-2">${applied ? 'With these settings the tunnel has' : 'Apply will add'}:</p><ul class="${note} list-disc ml-5">${pv.changes.map(c => `<li>${esc(c)}</li>`).join('')}</ul>` : ''}
			${pv.block && !d.has_token && f.mode !== 'local' ? `<p class="${note} mt-2">Or paste these lines into cloudflared's config.yml yourself, at the top of its ingress list:</p><pre class="mt-1 p-2 rounded bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 text-xs font-mono whitespace-pre overflow-x-auto">${esc(pv.block)}</pre>` : ''}`;
	},

	tunnelWhere() {
		const v = (document.querySelector('input[name="tunnel-where"]:checked') || {}).value;
		document.getElementById('tunnel-elsewhere').classList.toggle('hidden', v !== 'elsewhere');
	},

	tunnelForm() {
		const val = id => (document.getElementById(id) || {}).value || '';
		const body = {
			where: (document.querySelector('input[name="tunnel-where"]:checked') || {}).value || 'here',
			panel_host: val('tunnel-panel').trim(), join_host: val('tunnel-join').trim(),
			panel_public: document.getElementById('tunnel-panel-public').checked,
			access: document.getElementById('tunnel-access').checked,
			access_emails: val('tunnel-emails'),
		};
		if (body.where === 'elsewhere') Object.assign(body, { cloudflared_ip: val('tunnel-cf-ip').trim(), origin_host: val('tunnel-origin').trim(), tunnel_id: val('tunnel-id') });
		const nodes = document.querySelectorAll('#set-tunnel input[data-node]');
		if (nodes.length) body.node_hosts = Object.fromEntries([...nodes].map(i => [i.dataset.node, i.value.trim()]));
		const token = val('tunnel-token').trim();
		if (token) body.token = token;
		const zone = document.getElementById('tunnel-zone');
		if (zone && !zone.disabled) body.zone_id = zone.value;
		return body;
	},

	async saveTunnel(button, only) {
		button.disabled = true;
		let body = only || this.tunnelForm();
		if (!only && body.token && !body.zone_id) delete body.zone_id;
		const res = await fetch('/api/settings/tunnel', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		if (!res.ok) { const msg = await this.apiError(res); button.disabled = false; this.tunnelMessage(msg, false); return false; }
		if (!only || only.forget_token) this.loadTunnelSettings(only ? 'The token was forgotten.' : 'Saved.', true);
		return true;
	},

	tunnelMessage(text, ok) {
		const el = document.getElementById('tunnel-msg');
		if (!el) return;
		el.textContent = text;
		el.className = `text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-1 whitespace-pre-line`;
	},

	async applyTunnel(button) {
		button.disabled = true;
		const res0 = await fetch('/api/settings/tunnel', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(this.tunnelForm()) });
		if (!res0.ok) { button.disabled = false; return this.tunnelMessage(await this.apiError(res0), false); }
		this.tunnelMessage('Applying… (a tunnel managed in a file restarts cloudflared, a few seconds)', true);
		const res = await fetch('/api/settings/tunnel/apply', { method: 'POST' });
		if (!res.ok) return this.loadTunnelSettings(await this.apiError(res), false);
		const d = await res.json();
		this.loadTunnelSettings((d.done || []).join('\n') || 'Done.', true);
	},

	async removeTunnel(button) {
		if (!await rpConfirm('Take the panel\'s names off the tunnel and out of DNS? Your own routes and records stay as they are.')) return;
		button.disabled = true;
		const res = await fetch('/api/settings/tunnel/remove', { method: 'POST' });
		if (!res.ok) return this.loadTunnelSettings(await this.apiError(res), false);
		const d = await res.json();
		this.loadTunnelSettings((d.done || []).join('\n') || 'Removed.', true);
	},

	async setupTunnel(button) {
		button.disabled = true;
		const res0 = await fetch('/api/settings/tunnel', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(this.tunnelForm()) });
		if (!res0.ok) { button.disabled = false; return this.tunnelMessage(await this.apiError(res0), false); }
		this.tunnelMessage('Setting up: installing cloudflared, making the tunnel in Cloudflare and starting it… (about a minute)', true);
		const res = await fetch('/api/settings/tunnel/setup', { method: 'POST' });
		if (!res.ok) return this.loadTunnelSettings(await this.apiError(res), false);
		const d = await res.json();
		this.loadTunnelSettings((d.done || []).join('\n') || 'Done.', true);
	},

	async teardownTunnel(button, onlyProgram) {
		const program = onlyProgram || (document.getElementById('tunnel-remove-program') || {}).checked;
		if (!await rpConfirm(onlyProgram ? 'Uninstall cloudflared, which the panel installed?' : `Take the panel's names out of DNS, stop cloudflared's service and delete the tunnel the panel made from Cloudflare${program ? ', then uninstall cloudflared' : ''}?`)) return;
		button.disabled = true;
		this.tunnelMessage('Removing the tunnel…', true);
		const res = await fetch('/api/settings/tunnel/teardown', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ remove_program: !!program }) });
		if (!res.ok) return this.loadTunnelSettings(await this.apiError(res), false);
		const d = await res.json();
		this.loadTunnelSettings((d.done || []).join('\n') || 'Removed.', true);
	},

	async checkTunnel(button) {
		button.disabled = true;
		this.tunnelMessage('Checking each name from outside…', true);
		const res = await fetch('/api/settings/tunnel/check', { method: 'POST' });
		button.disabled = false;
		if (!res.ok) return this.tunnelMessage(await this.apiError(res), false);
		const d = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		const rows = (d.names || []).map(n => `<li class="${n.ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'}">${n.ok ? '✓' : '✗'} ${esc(n.name)}: ${esc(n.text)}</li>`).join('');
		const t = d.tunnel ? `<li>Tunnel: ${esc(d.tunnel.status)}${d.tunnel.connections != null ? `, ${d.tunnel.connections} connection${d.tunnel.connections === 1 ? '' : 's'} to Cloudflare` : ''}${d.tunnel.error ? ` (${esc(d.tunnel.error)})` : ''}</li>` : '';
		this.loadTunnelSettings('', true, `<ul class="text-sm mb-2">${rows}${t}</ul>`);
	},

	async tunnelDetect(button) {
		button.disabled = true;
		await fetch('/api/settings/tunnel/detect', { method: 'POST' });
		this.loadTunnelSettings();
		this.loadServerNames();
	},

	async tunnelList(button) {
		button.disabled = true;
		const res = await fetch('/api/settings/tunnel/tunnels');
		button.disabled = false;
		if (!res.ok) return this.tunnelMessage(await this.apiError(res), false);
		const d = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		const sel = document.getElementById('tunnel-id'), cur = (this.tunnelInfo || {}).tunnel_id;
		sel.innerHTML = '<option value="">Choose…</option>' + d.tunnels.map(t => `<option value="${esc(t.id)}" ${t.id === cur ? 'selected' : ''}>${esc(t.name)} (${esc(t.status)})</option>`).join('');
	},

	// --- 1.21.10: Panel Settings → Terminal (its own switch; saving never restarts the panel) ---
	async loadTerminalSettings(message, ok) {
		const box = document.getElementById('set-terminal');
		if (!box) return;
		const [st, ses] = await Promise.all([fetch('/api/terminal'), fetch('/api/terminal/sessions')]);
		if (!st.ok) return;
		const d = await st.json();
		const wrap = document.getElementById('set-terminal-wrap');
		if (!wrap) return;                     // Settings was closed or opened again meanwhile
		wrap.classList.toggle('hidden', !d.supported);
		if (!d.supported) return;
		const s = this.settingsData || {};
		const sessions = ses.ok ? (await ses.json()).sessions : [];
		const esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const node = this.currentUser && this.currentUser.cluster && this.currentUser.cluster.role === 'node';
		const check = (id, on, title, text, more) => `
			<label class="flex items-start gap-2 ${more ? '' : 'mb-2'} text-sm cursor-pointer">
				<input type="checkbox" id="${id}" ${on ? 'checked' : ''} class="mt-1">
				<span><b class="text-gray-900 dark:text-white">${title}</b><br><span class="${note}">${text}</span></span>
			</label>${more ? this.setHint(more, 'What\'s this?', 'ml-6 mb-2') : ''}`;
		box.innerHTML = `
			${check('set-term-on', d.enabled, 'Let admins open a terminal on this machine',
				'Only over HTTPS. Helpers never get a terminal.',
				'A <b>⌨️ Terminal</b> button on the Dashboard. The shell runs as a Linux account, never as the panel itself: an admin who signed in with their Linux account gets that account; others type a Linux account and its password. Accounts with <span class="font-mono">nologin</span> (like <span class="font-mono">minecraft</span>) can\'t log in.')}
			${check('set-term-root', s.terminal_allow_root, 'Allow logging in as root', 'Off is safer: log in as yourself and use <span class="font-mono">sudo</span>.')}
			${node ? check('set-term-master', s.terminal_from_master, 'Allow a terminal from the cluster master',
				'Admins on the master can open a terminal here.', 'They still need a Linux account and password on this machine; the password passes through the master.') : ''}
			<div class="flex flex-wrap items-end gap-2 mb-2">
				<label class="${note}">Close after (minutes with nothing typed)<br><input id="set-term-idle" type="number" min="5" max="120" value="${esc(s.terminal_idle_minutes ?? 15)}" class="${field} w-28 mt-1"></label>
				<label class="${note}">Skip the password after a Linux sign-in for (minutes, 0 = always ask)<br><input id="set-term-recent" type="number" min="0" max="60" value="${esc(s.terminal_recent_minutes ?? 15)}" class="${field} w-28 mt-1"></label>
				<button onclick="ServerApp.saveTerminalSettings(this)" class="px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold text-sm">Save terminal</button>
			</div>
			<p id="set-term-msg" class="${message ? '' : 'hidden'} text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-1">${esc(message || '')}</p>
			${d.enabled && !d.secure ? '<p class="text-sm text-yellow-700 dark:text-yellow-300 mb-2">The terminal needs HTTPS (<button type="button" onclick="ServerApp.settingsGo(\'connection\')" class="underline">Connection</button>), so the passwords and everything shown can\'t be read on the network.</p>' : ''}
			${this.setHint('Every terminal that opens or closes, and every wrong password, is written to the panel log. What is typed is never recorded. Five wrong passwords in 10 minutes block that account and address for 10 minutes.', 'What is logged')}
			${sessions.length ? `<div class="mt-3"><p class="${note} mb-1">Open now:</p>${sessions.map(x => `
				<div class="flex items-center justify-between gap-2 text-sm py-1 border-t border-gray-100 dark:border-gray-700">
					<span class="text-gray-900 dark:text-gray-200 min-w-0 break-words"><b>${esc(x.panel_user)}</b> as <span class="font-mono">${esc(x.account || '(signing in)')}</span> from ${esc(x.ip)}${x.via ? ` ${esc(x.via)}` : ''}, ${esc(this.fmtWhen(x.started))}</span>
					<button onclick="ServerApp.endTerminal(${this.jsArg(x.id)})" class="px-3 py-1 rounded text-xs font-bold text-white bg-red-600 hover:bg-red-700">End</button>
				</div>`).join('')}</div>` : ''}`;
	},

	async saveTerminalSettings(button) {
		button.disabled = true;
		const get = id => document.getElementById(id);
		const body = { terminal_enabled: get('set-term-on').checked, terminal_allow_root: get('set-term-root').checked,
			terminal_idle_minutes: parseInt(get('set-term-idle').value, 10) || 0,
			terminal_recent_minutes: parseInt(get('set-term-recent').value, 10) || 0 };
		if (get('set-term-master')) body.terminal_from_master = get('set-term-master').checked;
		const res = await fetch('/api/settings/terminal', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		if (!res.ok) return this.loadTerminalSettings(await this.apiError(res), false);
		const d = await res.json();
		Object.assign(this.settingsData || {}, d);
		this.loadTerminalSettings(d.terminal_enabled ? 'The terminal is on.' : 'The terminal is off.', true);
		this.loadDashboard();
	},

	async endTerminal(id) {
		await fetch(`/api/terminal/sessions/${encodeURIComponent(id)}`, { method: 'DELETE' });
		this.loadTerminalSettings();
	},

	// --- Panel Settings: where new game servers are kept (1.21.1) ---
	async loadServersFolder(message, ok, typed) {
		const box = document.getElementById('set-servers-folder');
		if (!box) return;
		const res = await fetch('/api/settings/servers-folder');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json(), esc = t => this.escapeHtml(t);
		const gb = n => n == null ? '' : (n / 1e9 >= 100 ? Math.round(n / 1e9) : (n / 1e9).toFixed(1)) + ' GB';
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const others = d.folders.filter(f => !f.current && f.servers);
		// Windows: a list of this computer's drives; picking one fills in the folder the panel suggests there
		const drives = d.drives || [], shown = typed != null ? typed : (d.is_default ? '' : d.folder);
		const onDrive = ((shown || d.default).match(/^[A-Za-z]:/) || [''])[0].toUpperCase();
		this.serversDrives = drives;
		const driveList = drives.length ? `
				<select id="set-servers-folder-drive" aria-label="Drive" onchange="ServerApp.pickServersDrive(this.value)" class="${field}" style="flex:0 0 auto;width:auto;max-width:100%">
					${drives.some(v => v.drive === onDrive) ? '' : `<option value="" selected>${esc(onDrive || 'Drive')}</option>`}
					${drives.map(v => `<option value="${esc(v.drive)}" ${v.drive === onDrive ? 'selected' : ''}>${esc(v.drive)}${v.label ? ' ' + esc(v.label) : ''} (${gb(v.free)} free)</option>`).join('')}
				</select>` : '';
		box.innerHTML = `
			<div class="flex flex-col sm:flex-row gap-2 mb-1">${driveList}
				<input id="set-servers-folder-path" value="${esc(shown)}" placeholder="${esc(d.default)}" spellcheck="false" autocomplete="off" class="${field} font-mono">
				<button onclick="ServerApp.saveServersFolder(this)" class="px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold text-sm disabled:opacity-50 whitespace-nowrap">Save folder</button>
			</div>
			<p id="set-servers-folder-msg" class="${message ? '' : 'hidden'} text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-1">${esc(message || '')}</p>
			<p class="${note} mb-1">New servers are made in <b class="font-mono">${esc(d.folder)}</b>${d.folders[0] && d.folders[0].free != null ? ` (${gb(d.folders[0].free)} free of ${gb(d.folders[0].total)})` : ''}.${others.length ? ' Still in use: ' + others.map(f => `<span class="font-mono">${esc(f.folder)}</span> (${f.servers} server${f.servers === 1 ? '' : 's'})`).join(', ') + '.' : ''}</p>
			${this.setHint(`${drives.length ? `Choose a drive and the panel fills in <span class="font-mono">\\Minecraft\\servers</span> on it, the same path whatever the drive letter. You can change the path, or` : 'Give the full path of a folder on the disk you want them on;'} leave it empty for the usual place, <span class="font-mono">${esc(d.default)}</span>. The folder is made if it isn't there. Servers you already have stay where they are and keep working.`, 'Choosing a folder')}`;
	},

	pickServersDrive(drive) {
		const chosen = (this.serversDrives || []).find(v => v.drive === drive);
		if (chosen) document.getElementById('set-servers-folder-path').value = chosen.suggested;
	},

	async saveServersFolder(button) {
		button.disabled = true;
		const typed = document.getElementById('set-servers-folder-path').value.trim();
		const res = await fetch('/api/settings/servers-folder', {
			method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ folder: typed })
		});
		if (!res.ok) return this.loadServersFolder(await this.apiError(res), false, typed);
		const d = await res.json();
		this.loadServersFolder(`New servers will be made in ${d.folder}.`, true);
	},

	// --- Panel Settings: connection (HTTP/HTTPS) and sign-in (admins only) ---
	async openPanelSettings(section) {
		const overlay = document.getElementById('settings-overlay');
		const box = document.getElementById('settings-content');
		box.innerHTML = '<p class="text-gray-500">Loading settings...</p>';
		overlay.classList.remove('hidden');
		const res = await fetch('/api/settings');
		if (!res.ok) { box.innerHTML = `<p class="text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json();
		const s = this.settingsData = d.settings, esc = t => this.escapeHtml(t);
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const radio = (name, value, current, title, desc) => `
			<label class="flex gap-3 p-3 rounded border border-gray-200 dark:border-gray-700 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-900">
				<input type="radio" name="${name}" value="${value}" ${current === value ? 'checked' : ''} onchange="ServerApp.updateSettingsForm()" class="mt-1">
				<span><span class="font-bold text-gray-900 dark:text-white">${title}</span><br><span class="text-xs text-gray-500 dark:text-gray-400">${desc}</span></span>
			</label>`;
		const now = d.runtime.scheme ? `${d.runtime.scheme.toUpperCase()} on port ${d.runtime.port}` : 'unknown (not started by run.py)';
		const clusterRole = ((this.currentUser || {}).cluster || {}).role || 'standalone';
		const ss = d.self_signed;

		// 1.29: Panel Settings in tabs. Each setting sits in its own card (title, one line on what it
		// is, an expandable "How this works" hint), and the cards are grouped into tabs. Every card
		// stays in the page while another tab shows, so the one Save below still reads them all.
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const hint = (html, label = 'How this works') => `
			<details class="rp-hint mt-2 text-xs">
				<summary class="inline-flex items-center gap-1 cursor-pointer select-none text-theme font-semibold"><span class="rp-hint-caret" aria-hidden="true">▸</span>${label}</summary>
				<div class="rp-hint-body mt-1.5 pl-3 text-gray-600 dark:text-gray-300 space-y-1.5">${html}</div>
			</details>`;
		// i18n-off: search words, not shown
		// Everyday words people search with that a card's own text may not use (Find a setting)
		const keys = {
			name: 'host name sidebar title rename', setup: 'checklist getting started first steps guide',
			notifications: 'alerts alert webhook crash crashed failed backup message channel notify',
			connection: 'https http ssl tls certificate cert port address url domain lets encrypt certbot win-acme reverse proxy',
			signin: 'login log in password 2fa two-factor two factor totp authenticator lan local network trusted',
			'api-tokens': 'api key keys bot script scripts automation token rest',
			terminal: 'shell ssh command prompt console bash powershell cmd',
			users: 'accounts account people user users permissions roles helpers moderators staff add user admin admins invite',
			password: 'my password change password 2fa two-factor two factor passkey passkeys authenticator security key',
			ports: 'router port ports forward forwarding nat pfsense firewall ufw outside friends internet public ip address 25565 19132 upnp play join from outside',
			join: 'join link join page public pages invite players website share address modpack client pack server list',
			tunnel: 'cloudflare domain dns hostname host name https certificate public internet outside remote web address url node nodes node dashboard',
			'server-names': 'host hostname host name vps domain dns name names address ddns dynamic dns srv public ip a record cloudflare join address hostname',
			storage: 's3 offsite off-site remote backup backups ssh copy cloud nas',
			'servers-folder': 'path directory folder disk drive location opt',
			sftp: 'filezilla winscp ftp upload download files transfer',
			backups: 'backup backups schedule schedules restore keep daily world worlds',
			discord: 'bot /start start slash command wake sleep', 'discord-signin': 'login log in oauth sign-in',
			'discord-whitelist': 'whitelist allowlist allow list roles minecraft name',
			'discord-access': 'roles role member group groups age kids adults channel channels invite access',
			'discord-list': 'server list channel channels servers status message register start embed',
			'discord-chat': 'chat bridge relay messages talk channel minecraft discord both ways joins',
			'discord-commands': 'commands mc gamerule gamemode op deop kick whitelist weather time difficulty moderator audit',
			cluster: 'node nodes master machines computers multiple', 'cluster-page': 'node nodes master machines all servers',
			remove: 'uninstall delete remove', 
		};
		// i18n-on
		// Cards shown open: the Basics tab, plus the Cluster and Remove tabs (one card each); every other card starts closed (Open on its header)
		const basic = ['name', 'servers-folder', 'connection', 'signin', 'ports', 'backups', 'setup', 'cluster', 'remove'];
		const card = (id, icon, title, lead, hints, body, extra = '', adv = id && !basic.includes(id) && !extra.includes('link')) => `
			<section ${id ? `id="set-section-${id}" data-keys="${keys[id] || ''}"` : ''} class="rp-set-card ${extra.includes('link') ? 'rp-set-link ' : ''}rounded-lg border ${extra.includes('danger') ? 'border-red-300 dark:border-red-900' : 'border-gray-200 dark:border-gray-700'} bg-white dark:bg-gray-800 shadow-sm scroll-mt-28">
				<header class="flex items-start gap-3 px-4 py-3 rounded-t-lg border-b ${extra.includes('danger') ? 'bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-900' : 'rp-set-head'}">
					<span class="text-lg leading-6 shrink-0" aria-hidden="true">${icon}</span>
					<div class="min-w-0 flex-1">
						<h4 class="flex flex-wrap items-center gap-x-2 gap-y-1 font-bold text-gray-900 dark:text-white">${title}${id ? `<span id="set-badge-${id}" class="rp-set-badge hidden"></span>` : ''}${id ? helpLink(id) : ''}</h4>
						<p class="${note}">${lead}</p>
						${hints ? hint(hints) : ''}
					</div>
					${adv ? `<button type="button" onclick="ServerApp.settingsCardToggle('${id}')" aria-expanded="false" aria-controls="set-body-${id}" class="rp-set-toggle shrink-0 px-2.5 py-1 rounded text-xs font-bold bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white"><span class="rp-set-toggle-text">Open</span> <span aria-hidden="true">▾</span></button>` : ''}
				</header>
				<div ${adv ? `id="set-body-${id}"` : ''} class="rp-set-body p-4 ${adv ? 'hidden' : ''}">${body}</div>
			</section>`;
		const loading = id => `<div id="${id}"><p class="${note}">Loading...</p></div>`;
		// A card that points to the page where something is set, so it's found from Settings too
		const go = (label, action) => `<button onclick="ServerApp.closePanelSettings(); ${action}" class="px-3 py-1.5 rounded text-sm font-bold bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">${label} →</button>`;
		const tabs = [
			['general', '🚀', 'Basics'],
			['security', '👥', 'Accounts & access'],
			['internet', '🌍', 'Internet & players'],
			['files', '💾', 'Backups & files'],
			['discord', '💬', 'Alerts & Discord'],
			['cluster', '🖧', 'Cluster'],
			['remove', '🗑️', 'Remove'],
		];
		const tabBar = tabs.map(([id, icon, label]) => `
			<button id="set-tab-${id}" data-tone="${id}" role="tab" aria-controls="set-panel-${id}" aria-selected="false" tabindex="-1" onclick="ServerApp.settingsTab('${id}')" onkeydown="ServerApp.settingsTabKey(event)"
				class="rp-set-tab shrink-0 flex items-center gap-1.5 px-3 py-2.5 text-sm font-semibold whitespace-nowrap text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white border-b-2 border-transparent transition"><span aria-hidden="true">${icon}</span>${label}</button>`).join('');
		const panel = (id, intro, cards) => `
			<div id="set-panel-${id}" data-tone="${id}" role="tabpanel" aria-labelledby="set-tab-${id}" class="rp-set-panel hidden space-y-4">
				<p class="rp-set-panel-title hidden items-center gap-2 text-sm font-bold text-gray-900 dark:text-white"><span class="rp-set-dot"></span>${(tabs.find(t => t[0] === id) || [])[2] || ''}</p>
				<p class="${note}">${intro}</p>
				${cards}
			</div>`;

		box.innerHTML = `
			<div class="sticky -top-4 sm:-top-6 z-10 -mx-4 sm:-mx-6 -mt-4 sm:-mt-6 px-4 sm:px-6 pt-4 sm:pt-6 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
				<div class="flex justify-between items-start mb-2">
					<div>
						<h3 class="text-xl font-bold text-gray-900 dark:text-white">Panel Settings${helpLink('settings')}</h3>
						<p class="${note}">Currently serving: <b>${esc(now)}</b></p>
					</div>
					<button onclick="ServerApp.closePanelSettings()" class="text-gray-500 hover:text-gray-900 dark:hover:text-white text-xl leading-none" aria-label="Close">✕</button>
				</div>
				<input id="set-find" type="search" autocomplete="off" placeholder="🔍 Find a setting, like router, 2FA, whitelist or domain" oninput="ServerApp.settingsFind(this.value)" aria-label="Find a setting"
					class="w-full mb-2 bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded px-3 py-1.5 text-sm text-gray-900 dark:text-white">
				<nav role="tablist" aria-label="Settings sections" class="flex overflow-x-auto md:flex-wrap -mb-px">${tabBar}</nav>
			</div>
			<p id="set-find-none" class="hidden mt-4 text-sm text-gray-500 dark:text-gray-400">No setting matches. Try another word.</p>
			${d.runtime.https_error ? `<p class="text-sm p-2 mt-4 rounded bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-200">⚠️ ${esc(d.runtime.https_error)}</p>` : ''}

			<div class="mt-4 -mx-2 sm:mx-0 p-2 sm:p-4 rounded-lg bg-gray-100 dark:bg-gray-900">
			${panel('general', 'Everything the panel needs to host Minecraft servers. The advanced features are in the other tabs, closed until you open them. Panel name, Connection and Sign-in are saved with <b>Save</b> at the bottom.', `
				${card('name', '🏷️', 'Panel name', 'The name shown in the sidebar, the browser tab and on the sign-in page.',
					`<p>It tells this server's panel apart from others, and anyone can see it on the sign-in page before signing in.</p>
					 <p>Leave it empty to use the server's host name, <b>${esc(d.defaults.panel_name)}</b>. Saved with <b>Save</b> at the bottom.</p>`,
					`<input id="set-panel-name" maxlength="40" value="${esc(s.panel_name)}" placeholder="${esc(d.defaults.panel_name)}" class="${field}" aria-label="Panel name">`)}
				${card('servers-folder', '📁', 'Servers folder', 'Where new game servers are made.',
					`<p>Changing it only affects new servers. Servers you already have stay where they are and keep working.</p>`,
					loading('set-servers-folder'))}
				${card('connection', '🔐', 'Connection', 'HTTP or HTTPS, and the ports the panel listens on.',
					`<p><b>HTTP</b> is fine on a home network you trust. <b>HTTPS</b> encrypts everything, including passwords; it's needed for the terminal, passkeys and installing the panel as an app.</p>
					 <p>A self-signed certificate makes browsers warn until each device imports the panel's CA certificate. Your own certificate (for a real domain name) is trusted as it is.</p>
					 <p>Publishing the panel on the internet? Use <button onclick="ServerApp.openPanelSettings('tunnel')" class="underline text-theme">Cloudflare Tunnel</button> (Internet &amp; players tab) or a reverse proxy such as Caddy or nginx with a real domain, instead of forwarding the panel's port on your router.</p>
					 <p>Saving a change here restarts the panel on its new address, and this page follows it there.</p>`,
					`<div class="space-y-2 mb-3">
						${clusterRole === 'master'
							? `${radio('https_mode', 'cluster', s.https_mode, 'HTTPS from the cluster', 'The cluster CA\'s certificate. Browsers warn until each device imports the cluster CA.')}
						${radio('https_mode', 'custom', s.https_mode, 'HTTPS with my own certificate', 'For a master on the internet: a ' + (this.onWindows() ? 'win-acme' : 'certbot') + ' (Let\'s Encrypt) certificate for its domain name. Browsers trust it as it is; nodes keep their cluster certificates on private addresses, because only the master talks to them.')}`
							: clusterRole === 'node'
							? radio('https_mode', s.https_mode, s.https_mode, s.https_mode === 'custom' ? 'HTTPS with my own certificate' : 'HTTPS from the cluster', 'This panel is a cluster node, so its HTTPS settings are fixed. Leave the cluster to change them.')
							: `${radio('https_mode', 'off', s.https_mode, 'HTTP (simple)', 'Unencrypted. Fine on a home network you trust.')}
						${radio('https_mode', 'self_signed', s.https_mode, 'HTTPS with a self-signed certificate', 'Encrypted. Browsers warn unless each device imports the panel\'s CA certificate.')}
						${radio('https_mode', 'custom', s.https_mode, 'HTTPS with my own certificate', 'For a real domain name, e.g. a Let\'s Encrypt certificate from ' + (this.onWindows() ? 'win-acme' : 'certbot') + '.')}`}
					</div>
					<div class="grid grid-cols-2 gap-3 mb-3">
						<label class="${note}">HTTP port<input id="set-http-port" type="number" min="1" max="65535" value="${esc(s.http_port)}" class="${field} mt-1"></label>
						<label class="${note}" id="set-https-port-wrap">HTTPS port<input id="set-https-port" type="number" min="1" max="65535" value="${esc(s.https_port)}" class="${field} mt-1"></label>
					</div>
					<p id="set-redirect-note" class="${note} mb-3">While HTTPS is on, the HTTP port only redirects to HTTPS.</p>
					<div id="set-custom-cert" class="grid grid-cols-1 gap-2 mb-3">
						<label class="${note}">Certificate file (full chain, PEM)<input id="set-cert-file" value="${esc(s.cert_file)}" placeholder="${this.onWindows() ? 'C:\\Certificates\\example.com-chain.pem' : '/etc/letsencrypt/live/example.com/fullchain.pem'}" class="${field} mt-1 font-mono"></label>
						<label class="${note}">Private key file (PEM)<input id="set-key-file" value="${esc(s.key_file)}" placeholder="${this.onWindows() ? 'C:\\Certificates\\example.com-key.pem' : '/etc/letsencrypt/live/example.com/privkey.pem'}" class="${field} mt-1 font-mono"></label>
						${hint(`<p>When ${this.onWindows() ? 'win-acme' : 'certbot'} renews the certificate, the panel notices within ten minutes and restarts to serve the new one.${this.onWindows() ? ' In win-acme, choose to store the certificate as PEM files and give their paths here.' : ''}</p>`, 'About certificate files')}
					</div>
					<div id="set-self-signed-info" class="${note}">
						${ss ? `CA certificate: expires ${esc(ss.expires || '?')} · SHA-256 <span class="font-mono break-all">${esc(ss.sha256 || '?')}</span> · <a href="/api/settings/ca.crt" class="underline text-theme">Download to import on your devices</a>`
						     : 'A certificate is created automatically when you save.'}
					</div>`)}
				${card('signin', '👤', 'Sign-in', 'Who has to sign in, and whether admins need two-factor.',
					`<p><b>Always required</b> is the safe choice: everyone signs in with ${this.onWindows() ? 'a Windows' : 'a Linux'} or panel account.</p>
					 <p><b>Not required on the local network</b> lets devices on your trusted networks manage servers without signing in. Users and these settings still need an admin sign-in.</p>`,
					`<div class="space-y-2 mb-3">
						${radio('login_mode', 'required', s.login_mode, 'Always required (recommended)', this.onWindows() ? 'Everyone signs in with a Windows or panel account.' : 'Everyone signs in with a Linux or panel account.')}
						${radio('login_mode', 'trusted_networks', s.login_mode, 'Not required on the local network', 'Devices on the networks below can manage servers without signing in.')}
					</div>
					<label class="flex items-start gap-2 mb-1 text-sm cursor-pointer">
						<input type="checkbox" id="set-require-2fa" ${s.require_2fa_admins ? 'checked' : ''} class="mt-1">
						<span><b class="text-gray-900 dark:text-white">Require two-factor for admins</b><br><span class="${note}">Admins without it must set it up before they can do anything else.</span></span>
					</label>
					<div class="ml-6 mb-3">${hint(`<p>Admins without two-factor are sent to set it up (👤 Account) right after signing in. Set it up for your own account first, or you'll be sent there too.</p>`, 'More about two-factor')}</div>
					${this.onWindows() ? `<label class="flex items-start gap-2 mb-1 text-sm cursor-pointer">
						<input type="checkbox" id="set-start-menu" ${s.start_menu_sign_in !== false ? 'checked' : ''} class="mt-1">
						<span><b class="text-gray-900 dark:text-white">One-click sign-in from the Start menu</b><br><span class="${note}">RedstonePanel in the Start menu opens the panel already signed in as the Windows account that clicked it.</span></span>
					</label>
					<div class="ml-6 mb-3">${hint(`<p>Anyone signed in to this PC with a Windows account that may use the panel (Administrators or the RedstonePanel group) can open it without typing a password. Two-factor is still asked when that account has it. It works only in a browser on this PC. Turn it off if other people use this PC with such an account.</p>`, 'More about one-click sign-in')}</div>` : ''}
					<div id="set-trusted" class="mb-1 p-3 rounded border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50">
						<label class="${note}">Trusted networks (private ranges only, one per line)
							<textarea id="set-trusted-networks" rows="4" class="${field} mt-1 font-mono">${esc(s.trusted_networks.join('\n'))}</textarea></label>
						<p class="${note} mt-1">Your address right now: <b>${esc(d.your_ip || '?')}</b>.</p>
						${hint(`<p>Default: all private ranges (${esc(d.defaults.trusted_networks.join(', '))}). Public addresses are never accepted here.</p>`, 'About trusted networks')}
						<label class="${note} block mt-3">Extra host names for this server (optional, one per line)
							<textarea id="set-extra-hosts" rows="2" placeholder="minecraft.lan" class="${field} mt-1 font-mono">${esc(s.extra_hosts.join('\n'))}</textarea></label>
						${hint(`<p>Without signing in, the panel only answers to its own IP addresses and host name. Add any other local name you use to reach it.</p>`, 'About extra host names')}
						<p class="text-xs text-yellow-700 dark:text-yellow-300 mt-2">⚠️ Don't use this if the panel sits behind a reverse proxy on the same network: everyone coming through the proxy would look local. (Requests carrying proxy headers are never trusted.)</p>
					</div>`)}
				${card('ports', '🔀', 'Port forwarding', 'What to forward on your router so players outside your home can join. On the Port forwarding page.',
					`<p>It lists each server's game port, the protocol (TCP or UDP) and this machine's address on your network, in the words your router uses, and checks from outside whether each port is open.</p>`,
					go('🔀 Open Port forwarding', 'ServerApp.openPorts()'), 'link')}
				${card('backups', '🗓️', 'Backup schedules', 'When each server backs up and how many copies it keeps. On each server\'s Backups tab.',
					`<p>Pick a server in the sidebar, then its <b>Backups</b> tab. Backup storage, above, only adds a second copy somewhere else.</p>`,
					`<p class="${note}">Daily at 04:00, keeping 7, is a good start.</p>`, 'link')}
				${card('setup', '🧭', 'Setup guide', 'The checklist on the dashboard that walks through the first steps.',
					`<p>It shows on the dashboard until every step is done or you hide it. Hiding it never changes a setting.</p>`,
					this.setupSettingsRow())}`)}

			${panel('security', 'Advanced: people, tokens and the terminal. Click <b>Open</b> on a card to see it. People and their permissions are on the <b>Users</b> page.', `
				${card('users', '👥', 'Users and permissions', 'Add people and choose what they may do on each server. On the Users page.',
					`<p>Admins can do everything. Everyone else gets permissions per server, like starting it, using the console or editing files. ${this.onWindows() ? 'Windows' : 'Linux'} accounts can sign in too, and Discord roles can give permissions (Discord tab).</p>`,
					go('👥 Open Users', 'ServerApp.openUsersModal()'), 'link')}
				${card('activity', '🕘', 'Activity', 'Who changed what on this panel, with the time. Searchable.',
					`<p>Every change made while signed in (starting a server, a backup, a setting, a user) is listed with the account, the server and whether it worked. The request's contents, like passwords and chat text, are never kept. About the last 4 MB are kept.</p>`,
					go('🕘 Open Activity', 'ServerApp.openActivity()'), 'link')}
				${card('password', '👤', 'Your password, two-factor and passkeys', 'Your own account. In 👤 Account at the bottom of the sidebar.',
					`<p>Each person sets their own two-factor and passkeys there, and links their Discord account. The switch to require two-factor for every admin is in <b>Sign-in</b>, above.</p>`,
					go('👤 Open Account', 'ServerApp.openChangePasswordModal()'), 'link')}
				${card('api-tokens', '🎟️', 'API tokens', 'Keys for scripts and bots to start servers or make backups.',
					`<p>A script or bot sends its token with each request and may do, on the servers you choose, only what the ticked permissions allow, like a user account. A token is never an admin.</p>
					 <p>For example a Discord bot that starts a server, or a script that backs one up. A token can never manage users or panel settings, or create and delete servers. Everything it changes is logged as <span class="font-mono">token:NAME</span>, and the API is described at <a href="/docs" target="_blank" rel="noopener" class="underline text-theme">/docs</a>.</p>
					 <p>The token is shown once when it's made. Revoke it here and requests with it are refused at once.</p>`,
					loading('set-api-tokens'))}
				<div id="set-terminal-wrap" class="hidden">
				${card('terminal', '⌨️', 'Terminal', 'A command prompt on this server, in the browser.',
					`<p>Only admins can open it. It needs HTTPS (Connection, above), so passwords and everything shown can't be read on the network.</p>`,
					loading('set-terminal'))}
				</div>`)}

			${panel('internet', 'Advanced: how players and you reach things from outside your home. Click <b>Open</b> on a card to see it.', `
				<div class="grid sm:grid-cols-2 gap-3 text-sm">
					<div class="p-3 rounded-lg bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700">
						<p class="font-bold text-gray-900 dark:text-white">🎮 Playing: the game itself</p>
						<p class="${note} mt-1">Minecraft connects straight to a server's game port (Java 25565, Bedrock 19132). For friends outside your home, that port is forwarded on your router. <b>Port forwarding</b> lists exactly what to forward, and <b>Server names</b> gives each server a name to type instead of your address. A tunnel can't carry the game.</p>
					</div>
					<div class="p-3 rounded-lg bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700">
						<p class="font-bold text-gray-900 dark:text-white">🌐 Web pages: this panel and the public pages</p>
						<p class="${note} mt-1">Opened in a browser. <b>Public pages</b> tell players the address and how to join. <b>Cloudflare Tunnel</b> puts the panel and the public pages at your own names with nothing to forward.</p>
					</div>
				</div>
				${card('join', '🔗', 'Public pages', 'A public page per server with its address and how to join, and the mods players need. On the Public pages page.',
					`<p>Turn them on, choose which servers have one and who can see it, and share the link. Players reach them through the Cloudflare Tunnel below, or through the public pages' own port forwarded on your router.</p>`,
					go('🔗 Open Public pages', 'ServerApp.openJoin()'), 'link')}
				${card('tunnel', '☁️', 'Cloudflare Tunnel', 'Your own names for the panel and the public pages, through Cloudflare, with a real certificate.',
					`<p>Reach the panel and the public pages from anywhere at your own names, like <span class="font-mono">panel.example.org</span> and <span class="font-mono">play.example.org</span>, with a real certificate and nothing to forward on the router for them. The panel sets up the tunnel's routes and the DNS names itself, and keeps them in step when its ports or HTTPS change.</p>
					 <p>Game ports still need forwarding (Port forwarding): a tunnel carries web pages only. The panel only ever changes or removes what it made itself.</p>`,
					loading('set-tunnel'))}
				${card('server-names', '🏷️', 'Server names', 'One name for this machine, like minecraft.example.org, that players type with the server\'s port instead of your public address.',
					`<p>A DNS-only name in Cloudflare (grey cloud), pointing at your public address. Every server here is reached at it with its own port. A node with its own public address, like a VPS, gets its own name. A name for a single server is optional.</p>
					 <p>The panel checks the public address every 5 minutes and moves the names when it changes. The game ports are still forwarded on your router (Port forwarding): a tunnel can't carry the game. It uses the token and domain above (Zone · DNS · Edit); no tunnel is needed.</p>`,
					loading('set-server-names'))}`)}

			${panel('files', 'Advanced: a second place for backup copies, and moving files with SFTP.', `
				${card('storage', '🗄️', 'Backup storage', 'Another place to copy backups to: an SSH server or S3-compatible storage.',
					`<p>Copies of the game servers' backups off this machine, so they survive losing its disk. Each server's <b>Backups</b> tab says which storage gets its copies and lets you restore from them.</p>
					 <p>A server can also be brought back on a new machine from here (Import → From backup storage). In a cluster, each machine copies its own servers' backups.</p>`,
					loading('set-storage'))}
				${card('sftp', '🔄', 'SFTP', 'Move files with FileZilla or WinSCP.',
					`<p>SFTP has its own switch: turning it on or off never restarts the panel. People outside your home also need its port forwarded on your router.</p>`,
					loading('set-sftp'))}`)}

			${panel('discord', 'Advanced: alerts when something happens to a server, and connecting the panel to your Discord server (a bot for /start, signing in with Discord, a whitelist from Discord roles). Click <b>Open</b> on a card to see it.', `
				${card('notifications', '🔔', 'Notifications', 'Messages to a Discord channel or a web address when something happens to a server.',
					`<p>Send a message to a Discord channel, or any web address that takes a JSON POST, when something happens to a server. Crashes are reported even while the panel itself is stopped.</p>`,
					loading('set-notifications'))}
				${card('discord', '🤖', 'Discord bot', 'Lets people in your Discord start a server with /start, or wake it from Sleep Mode.',
					`<p>The panel itself is the bot: it connects out to Discord, so nothing has to be forwarded. It can only start the servers you choose, and everything it does is logged as <span class="font-mono">discord:NAME</span>.</p>
					 <p>Sign in with Discord and Whitelist by Discord below use the same bot.</p>`,
					loading('set-discord'))}
				${card('discord-signin', '🔑', 'Sign in with Discord', 'A Sign in with Discord button on the sign-in page.',
					`<p>Admins and helpers link their own account to Discord under <b>👤 Account</b> and sign in with it (their two-factor still applies).</p>
					 <p>Roles in your Discord server can also give people permissions on chosen servers, like the <b>Users</b> page does; a role never makes anyone an admin. Public pages can use the same sign-in (Public pages, <b>Who can see this page</b>).</p>`,
					loading('set-discord-signin'))}
				${card('discord-whitelist', '📜', 'Whitelist by Discord', 'Who may play on each server, from Discord roles.',
					`<p>People link their Minecraft name in your Discord server (a <b>Link your Minecraft name</b> button, or <code>/minecraft</code>), and the panel adds it to the whitelist of each server they may play on, and takes it off when they lose the role, leave or are blocked.</p>
					 <p>You choose per server who may play: anyone in your Discord, chosen roles, or only people a moderator approved. Names you add by hand on the Whitelist tab are never touched.</p>`,
					loading('set-discord-whitelist'))}
				${card('discord-access', '🗝️', 'Discord access', 'Which Discord roles open each server, with or without public pages.',
					`<p>A <b>Member</b> role can open every server, a <b>group</b> role opens some servers (for example Ages 10-16 and Adults), and a server can have a role of its own. A server is open to all of them that apply.</p>
					 <p>The server list gives each server a channel only those roles can see, Whitelist by Discord uses the same roles, and a join page can follow them (<b>Same as Discord access</b>). The panel never knows anyone's age: you and your moderators give the roles, or invites do.</p>`,
					loading('set-discord-access'))}
				${card('discord-list', '📋', 'Server list in Discord', 'A message per server in Discord, kept up to date: status, address, Start and Register.',
					`<p>The bot posts one message per server and edits it when something changes, so nobody gets a notification. Each server goes in a channel that only the people who may see it can open.</p>
					 <p>Servers come from <b>Discord access</b> and from public pages with <b>Show in Discord's server list</b> ticked.</p>`,
					loading('set-discord-list'))}
				${card('discord-chat', '💬', 'Minecraft chat in Discord', 'Server chat in a Discord channel, one way or both ways.',
					`<p>The bot posts each server's chat (and, if you like, joins, leaves, starts and stops) in the server's own channel: the one the server list made for it, else one it makes. Tick <b>Chat in a separate channel</b> to keep chat apart. The roles that open the server under <b>Discord access</b> can read it. With <b>Both ways</b> they can also write there, and it shows in game as <code>[Discord] Name: text</code>.</p>
					 <p>Nothing is installed on the server: Java chat is read from its log and sent with RCON; Bedrock needs the chat relay pack (Live Chat, <b>Set up chat</b>). Mentions never ping anyone, and nothing typed in Discord can become a command.</p>`,
					loading('set-discord-chat'))}
				${card('discord-commands', '⌨️', 'Commands from Discord', 'Let chosen people change game rules, game modes and players with /mc.',
					`<p><code>/mc</code> runs only the commands you tick here, with values picked from lists: game rules, difficulty, time, weather, game mode, kick, whitelist, and op if you allow it. There is no free-text console from Discord.</p>
					 <p>Two checks, both needed: the server allows the command, and the person may run it. People whose Discord is linked to a panel account get what that account may do (<b>Console & chat</b>: world settings, <b>Players</b>: players, admins: everything). Role rows below give the same to Discord roles. Discord server admins get nothing by default.</p>`,
					loading('set-discord-commands'))}`)}

			${panel('cluster', 'One panel (the master) sees and controls the game servers of other RedstonePanels (its nodes).', `
				${card('cluster', '🖧', 'Cluster', 'Create a cluster, join one, or manage its members.',
					`<p>Cluster panels use HTTPS with certificates from the master, and restart when you create or join one.</p>
					 <p>The master can run game servers on its nodes, but never changes a node's users, settings or HTTPS. Nodes never call the master.</p>`,
					loading('set-cluster'))}
				${clusterRole === 'master' ? card('cluster-page', '🌐', 'Cluster page', 'Every node and its servers on one page. In the sidebar.',
					`<p>Start, stop and open the nodes' servers, and see which node is up. This card is where the cluster itself is created or changed.</p>`,
					go('🌐 Open Cluster', 'ServerApp.openCluster()'), 'link') : ''}`)}

			${panel('remove', 'Taking the panel off this machine, safely.', `
				${card('remove', '🗑️', 'Remove RedstonePanel', 'Back up, decide what happens to each game server, then remove the panel.',
					`<p>Don't just uninstall the ${this.onWindows() ? 'app' : 'package'}: game servers that are running or start ${this.onWindows() ? 'with Windows' : 'at boot'} ${this.onWindows() ? 'would be left without the panel' : 'would stay on this machine with nothing to manage them'}.</p>
					 <p>Also from a prompt: <span class="font-mono">${this.onWindows() ? 'redstonepanel uninstall' : 'sudo redstonepanel uninstall'}</span>.</p>`,
					`<button onclick="ServerApp.openUninstall()" class="px-4 py-2 rounded text-sm font-bold text-white bg-red-600 hover:bg-red-700">Remove RedstonePanel…</button>`, 'danger')}`)}
			</div>

			<div id="set-savebar" class="sticky -bottom-4 sm:-bottom-6 z-10 -mx-4 sm:-mx-6 -mb-4 sm:-mb-6 mt-4 px-4 sm:px-6 py-3 bg-white dark:bg-gray-800 border-t border-gray-200 dark:border-gray-700">
				<p id="set-error" class="hidden text-sm text-red-500 mb-2"></p>
				<p class="${note} mb-2">Save applies the panel name, Connection and Sign-in (all on Basics).</p>
				<div class="flex gap-2">
					<button onclick="ServerApp.closePanelSettings()" class="flex-1 px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Cancel</button>
					<button id="set-save" onclick="ServerApp.savePanelSettings()" class="flex-1 px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold">Save</button>
				</div>
			</div>`;
		this.updateSettingsForm();
		this.setBadge('connection', s.https_mode === 'off' ? 'HTTP · not encrypted' : 'HTTPS', s.https_mode === 'off' ? 'warn' : 'ok');
		this.setBadge('signin', s.login_mode === 'required' ? (s.require_2fa_admins ? 'Required · 2FA for admins' : 'Required') : 'Not needed on the local network',
			s.login_mode === 'required' ? 'ok' : 'warn');
		this.setBadge('cluster', { master: 'Master', node: 'Node' }[clusterRole] || 'Not in a cluster', clusterRole === 'standalone' ? 'off' : 'ok');
		document.getElementById('set-https-port').disabled = clusterRole !== 'standalone';
		this.loadClusterSettings();
		this.loadNotificationSettings();
		this.storageEdit = null;
		this.loadStorageSettings();
		this.loadSetupSettings();
		this.loadSftpSettings();
		this.loadTerminalSettings();
		this.loadApiTokens();
		this.loadDiscordSettings().then(() => { this.loadDiscordSignin(); this.loadDiscordWhitelist(); this.loadDiscordAccess(); this.loadDiscordList(); this.loadDiscordChat(); this.loadDiscordCommands(); });   // all use the bot's Discord servers
		this.loadServersFolder();
		this.loadTunnelSettings();
		this.loadServerNames();
		this.settingsTab(this.settingsTabFor(section) || this.settingsTabLast || 'general', section);
	},

	// The short state beside a Settings card's title ("HTTPS", "Off", "Connected"), so a glance down
	// the cards shows what is set up. tone: ok (green), warn (yellow), off (grey)
	setBadge(id, text, tone = 'off') {
		const b = document.getElementById(`set-badge-${id}`);
		if (!b) return;
		b.textContent = text || '';
		b.className = `rp-set-badge rp-set-badge-${tone}${text ? '' : ' hidden'}`;
	},

	// An expandable hint inside a card, in the tab's colour (the same look as "How this works")
	setHint(html, label = 'What\'s this?', cls = 'mt-1') {
		return `<details class="rp-hint text-xs ${cls}">
			<summary class="inline-flex items-center gap-1 cursor-pointer select-none text-theme font-semibold"><span class="rp-hint-caret" aria-hidden="true">▸</span>${label}</summary>
			<div class="rp-hint-body mt-1.5 pl-3 text-gray-600 dark:text-gray-300 space-y-1.5">${html}</div>
		</details>`;
	},

	// Go straight to one card from a link inside Settings
	settingsGo(section) {
		this.settingsTab(this.settingsTabFor(section) || 'general', section);
	},

	// Find a setting: every tab's cards at once, keeping those that have all the words typed
	settingsFind(q) {
		const words = String(q || '').trim().toLowerCase().split(/\s+/).filter(Boolean);
		const root = document.getElementById('settings-content');
		if (!root) return;
		root.classList.toggle('rp-set-searching', words.length > 0);
		let any = false;
		root.querySelectorAll('.rp-set-panel').forEach(p => {
			let hit = false;
			p.querySelectorAll('.rp-set-card').forEach(c => {
				const text = `${c.textContent} ${c.dataset.keys || ''}`.toLowerCase();
				const ok = !words.length || words.every(w => text.includes(w));
				c.classList.toggle('rp-set-miss', !ok);
				if (ok && words.length) this.settingsCardToggle(c.id.replace('set-section-', ''), true);
				if (ok && !c.closest('.hidden:not(.rp-set-panel)')) hit = true;
			});
			if (words.length) p.classList.toggle('hidden', !hit);
			any = any || hit;
		});
		// The two "how players reach things" boxes on Internet & players only show on that tab
		root.querySelectorAll('#set-panel-internet > .grid').forEach(g => g.classList.toggle('hidden', words.length > 0));
		document.getElementById('set-find-none').classList.toggle('hidden', !words.length || any);
		if (!words.length) this.settingsTab(this.settingsTabLast || 'general');
		else {
			document.querySelectorAll('#settings-content .rp-set-tab').forEach(t => { t.classList.remove('tab-active'); t.setAttribute('aria-selected', 'false'); });
			const bar = document.getElementById('set-savebar');
			if (bar) bar.classList.add('hidden');
		}
	},

	// Advanced cards start closed: Open shows the card's settings
	settingsCardToggle(id, open) {
		const body = document.getElementById(`set-body-${id}`), sec = document.getElementById(`set-section-${id}`);
		if (!body || !sec) return;
		const show = open === undefined ? body.classList.contains('hidden') : !!open;
		body.classList.toggle('hidden', !show);
		const b = sec.querySelector('.rp-set-toggle');
		if (b) { b.setAttribute('aria-expanded', show ? 'true' : 'false'); b.querySelector('.rp-set-toggle-text').textContent = show ? 'Close' : 'Open'; }
	},

	// Which tab a card is on (openPanelSettings('tunnel') and the links into Settings)
	settingsTabFor(section) {
		const card = section && document.getElementById(`set-section-${section}`);
		const p = card && card.closest('.rp-set-panel');
		return p ? p.id.replace('set-panel-', '') : null;
	},

	settingsTab(id, section) {
		const find = document.getElementById('set-find');      // a tab chosen ends a search
		if (find) find.value = '';
		document.getElementById('settings-content').classList.remove('rp-set-searching');
		document.querySelectorAll('#settings-content .rp-set-miss').forEach(c => c.classList.remove('rp-set-miss'));
		document.querySelectorAll('#set-panel-internet > .grid').forEach(g => g.classList.remove('hidden'));
		const none = document.getElementById('set-find-none');
		if (none) none.classList.add('hidden');
		const panels = document.querySelectorAll('#settings-content .rp-set-panel');
		if (!panels.length || !document.getElementById(`set-panel-${id}`)) id = 'general';
		panels.forEach(p => p.classList.toggle('hidden', p.id !== `set-panel-${id}`));
		document.querySelectorAll('#settings-content .rp-set-tab').forEach(t => {
			const on = t.id === `set-tab-${id}`;
			t.classList.toggle('tab-active', on);
			t.setAttribute('aria-selected', on ? 'true' : 'false');
			t.tabIndex = on ? 0 : -1;
			if (on) t.scrollIntoView({ block: 'nearest', inline: 'nearest' });
		});
		// Save only covers the panel name and Connection / Sign-in, so it shows on their tabs
		const bar = document.getElementById('set-savebar');
		if (bar) bar.classList.toggle('hidden', id !== 'general');
		this.settingsTabLast = id;
		const box = document.getElementById('settings-content');
		const target = section && document.getElementById(`set-section-${section}`);
		if (target) { this.settingsCardToggle(section, true); target.scrollIntoView({ block: 'start' }); }
		else if (box) box.scrollTop = 0;
	},

	// Arrow keys, Home and End move between the tabs (the usual tab list keys)
	settingsTabKey(e) {
		const tabs = [...document.querySelectorAll('#settings-content .rp-set-tab')];
		const i = tabs.indexOf(e.currentTarget);
		const to = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
		if (to === undefined || i < 0) return;
		e.preventDefault();
		const t = tabs[(to + tabs.length) % tabs.length];
		this.settingsTab(t.id.replace('set-tab-', ''));
		t.focus();
	},

	// --- 1.25: API tokens. A script or bot sends `Authorization: Bearer rpa_...` and may do on the
	// chosen servers what the ticked permissions allow, like a user account. Never an admin.
	async loadApiTokens(made) {
		const box = document.getElementById('set-api-tokens');
		if (!box) return;
		const res = await fetch('/api/settings/api-tokens');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		const nTok = (d.tokens || []).length;
		this.setBadge('api-tokens', nTok ? `${nTok} token${nTok === 1 ? '' : 's'}` : 'None', nTok ? 'ok' : 'off');
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const when = t => t ? new Date(t * 1000).toLocaleDateString() : '';
		const label = p => (d.labels || {})[p] || p;
		const serverLabel = key => {
			if (key === '*') return 'every server';
			const [node, name] = key.includes('/') ? key.split('/') : [null, key];
			const n = node && (this.clusterNodes || []).find(x => x.id === node);
			return node ? `${name} on ${n ? n.name : node}` : name;
		};
		const rows = d.tokens.map(t => `
			<div class="flex flex-col sm:flex-row sm:items-center gap-2 p-3 rounded border border-gray-200 dark:border-gray-700">
				<div class="flex-1 min-w-0">
					<p class="text-sm font-bold text-gray-900 dark:text-white">${esc(t.name)}${t.expired ? ' <span class="text-xs font-normal text-red-500">expired</span>' : ''}</p>
					<p class="${note}">${Object.entries(t.grants).map(([k, v]) => `${esc(serverLabel(k))}: ${v.map(p => esc(label(p))).join(', ')}`).join(' · ')}</p>
					<p class="${note}">Made ${esc(when(t.created))} by ${esc(t.created_by || '?')} · ${t.last_used ? `last used ${esc(new Date(t.last_used * 1000).toLocaleString())} from ${esc(t.last_ip || '?')}` : 'never used'}${t.expires ? ` · ${t.expired ? 'expired' : 'expires'} ${esc(when(t.expires))}` : ''}</p>
				</div>
				<button onclick="ServerApp.revokeApiToken(${this.jsArg(t.id)}, ${this.jsArg(t.name)})" class="px-3 py-2 rounded text-sm font-bold text-white bg-red-600 hover:bg-red-700 self-start sm:self-auto">Revoke</button>
			</div>`).join('');
		const servers = (this.servers || []).map(s => ({ key: s.node ? `${s.node}/${s.name}` : s.name,
			label: s.node ? `${s.name} (${s.nodeName || s.node})` : s.name }));
		const origin = window.location.origin;
		const insecure = origin.startsWith('https') ? ' Add <span class="font-mono">-k</span> while the panel\'s certificate is self-signed.' : '';
		box.innerHTML = `
			${made ? `<div class="p-3 mb-3 rounded border-2 border-green-500 bg-green-50 dark:bg-green-900/30">
				<p class="text-sm font-bold text-gray-900 dark:text-white mb-1">Token ${esc(made.name)} made. Copy it now: it isn't shown again.</p>
				<div class="flex gap-2 mb-2"><input id="api-token-made" readonly value="${esc(made.token)}" class="${field} font-mono"><button onclick="ServerApp.copyApiToken(this)" class="px-3 py-2 rounded text-sm font-bold text-white bg-theme hover-bg-theme">Copy</button></div>
				<p class="${note}">Try it: <span class="font-mono break-all">curl -H "Authorization: Bearer ${esc(made.token)}" ${esc(origin)}/api/servers</span>.${insecure}</p>
			</div>` : ''}
			<div class="space-y-2 mb-3">${rows || `<p class="${note}">No tokens yet.</p>`}</div>
			<details class="rounded border border-gray-200 dark:border-gray-700 p-3">
				<summary class="text-sm font-bold text-gray-900 dark:text-white cursor-pointer">New token</summary>
				<label class="${note} block mt-3">Name<input id="api-token-name" maxlength="40" placeholder="Discord bot" class="${field} mt-1"></label>
				<p class="${note} mt-3 mb-1">Servers</p>
				<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300"><input type="radio" name="api-token-scope" value="all" checked onchange="ServerApp.apiTokenScope()"> Every server, including ones made later</label>
				<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300"><input type="radio" name="api-token-scope" value="some" onchange="ServerApp.apiTokenScope()"> Only these:</label>
				<div id="api-token-servers" class="hidden ml-6 mt-1 grid grid-cols-1 sm:grid-cols-2 gap-1">
					${servers.map(s => `<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300"><input type="checkbox" class="api-token-server" value="${esc(s.key)}"> ${esc(s.label)}</label>`).join('') || `<p class="${note}">No servers yet.</p>`}
				</div>
				<p class="${note} mt-3 mb-1">It may</p>
				<div class="grid grid-cols-2 sm:grid-cols-4 gap-1">
					${d.perms.map(p => `<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300"><input type="checkbox" class="api-token-perm" value="${esc(p)}" ${p === 'view' ? 'checked' : ''}> ${esc(label(p))}</label>`).join('')}
				</div>
				<label class="${note} block mt-3">Expires
					<select id="api-token-days" class="${field} mt-1">
						<option value="">Never</option><option value="30">In 30 days</option><option value="90" selected>In 90 days</option><option value="365">In a year</option>
					</select></label>
				<p id="api-token-error" class="hidden text-sm text-red-500 mt-2"></p>
				<button onclick="ServerApp.createApiToken(this)" class="mt-3 px-4 py-2 rounded text-sm font-bold text-white bg-theme hover-bg-theme">Make token</button>
			</details>`;
	},

	apiTokenScope() {
		const some = (document.querySelector('input[name="api-token-scope"]:checked') || {}).value === 'some';
		document.getElementById('api-token-servers').classList.toggle('hidden', !some);
	},

	async createApiToken(button) {
		const err = document.getElementById('api-token-error');
		const perms = [...document.querySelectorAll('.api-token-perm:checked')].map(b => b.value);
		const some = (document.querySelector('input[name="api-token-scope"]:checked') || {}).value === 'some';
		const keys = some ? [...document.querySelectorAll('.api-token-server:checked')].map(b => b.value) : ['*'];
		const grants = Object.fromEntries(keys.map(k => [k, perms]));
		const days = document.getElementById('api-token-days').value;
		button.disabled = true;
		const res = await fetch('/api/settings/api-tokens', {
			method: 'POST', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ name: document.getElementById('api-token-name').value, grants, days: days ? parseInt(days, 10) : null })
		});
		button.disabled = false;
		if (!res.ok) { err.textContent = await this.apiError(res); err.classList.remove('hidden'); return; }
		this.loadApiTokens(await res.json());
	},

	async copyApiToken(button) {
		const input = document.getElementById('api-token-made');
		try { await navigator.clipboard.writeText(input.value); }
		catch (e) { input.select(); }
		button.innerText = 'Copied';
	},

	async revokeApiToken(id, name) {
		if (!await rpConfirm(`Revoke the token ${name}? Scripts using it stop working at once.`)) return;
		const res = await fetch(`/api/settings/api-tokens/${encodeURIComponent(id)}`, { method: 'DELETE' });
		if (!res.ok) alert(`Couldn't revoke it: ${await this.apiError(res)}`);
		this.loadApiTokens();
	},

	// --- 1.27: Discord /start. The panel is the bot: a bot token from Discord's Developer Portal,
	// the game servers /start may start, the Discord servers it answers in and, if wanted, roles.
	async loadDiscordSettings() {
		const box = document.getElementById('set-discord');
		if (!box) return;
		const res = await fetch('/api/settings/discord');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		this.discordData = d;
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const check = 'flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300';
		const st = d.status || {};
		this.setBadge('discord', !d.enabled ? (d.has_token ? 'Off' : 'Not set up') : st.state === 'online' ? 'Connected' : st.state === 'error' ? 'Stopped' : 'Connecting',
			!d.enabled ? 'off' : st.state === 'online' ? 'ok' : 'warn');
		const state = !d.enabled ? (d.has_token ? 'Off.' : 'Not set up.')
			: st.state === 'online' ? `<span class="text-green-600 dark:text-green-400 font-bold">● Connected</span> as <b>${esc(st.user || 'the bot')}</b>.`
			: st.state === 'error' ? `<span class="text-red-500 font-bold">● Stopped:</span> ${esc(st.error)}`
			: `<span class="text-yellow-600 dark:text-yellow-400 font-bold">● Connecting…</span>${st.error ? ' ' + esc(st.error) : ''}`;
		const all = d.servers.includes('*');
		const servers = (this.servers || []).map(s => ({ key: s.node ? `${s.node}/${s.name}` : s.name,
			label: s.node ? `${s.name} (${s.nodeName || s.node})` : s.name }));
		const guilds = st.guilds || [];
		const known = new Set(guilds.map(g => g.id));
		const gone = d.guilds.filter(id => !known.has(id));
		const roles = guilds.filter(g => d.guilds.includes(g.id)).flatMap(g => (g.roles || []).map(r => ({ ...r, guild: g.name })));
		const roleIds = new Set(roles.map(r => r.id));
		box.innerHTML = `
			<p class="text-sm text-gray-700 dark:text-gray-300 mb-3">${state}</p>
			${d.enabled && st.state === 'online' && !d.guilds.some(id => known.has(id)) ? `<p class="text-sm p-2 mb-3 rounded bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-200">⚠️ ${guilds.length ? 'The bot answers /start nowhere yet: tick your Discord server under <b>Answer in these Discord servers</b> and click <b>Save Discord settings</b>.' : 'The bot isn\'t in a Discord server yet: use <b>Add the bot to your Discord server</b>, then click <b>Refresh</b> and tick it.'}</p>` : ''}
			<details class="rounded border border-gray-200 dark:border-gray-700 p-3 mb-3" ${d.has_token ? '' : 'open'}>
				<summary class="text-sm font-bold text-gray-900 dark:text-white cursor-pointer">How to make the bot</summary>
				<ol class="${note} list-decimal ml-5 mt-2 space-y-1">
					<li>Open the <a href="https://discord.com/developers/applications" target="_blank" rel="noopener" class="underline text-theme">Discord Developer Portal</a> and choose <b>New Application</b>. Its name is the bot's name.</li>
					<li>Under <b>Installation</b>, set <b>Install Link</b> to <b>None</b>. Under <b>Bot</b>, turn <b>Public Bot</b> off so only you can add it to a Discord server.</li>
					<li>Still under <b>Bot</b>, choose <b>Reset Token</b>, copy the token and paste it below. No privileged intents are needed.</li>
					<li>Save. When it says Connected, use <b>Add the bot to your Discord server</b>, then tick that Discord server here.</li>
				</ol>
			</details>
			<label class="${note} block">Bot token<input id="discord-token" type="password" autocomplete="off" placeholder="${d.has_token ? `Saved (ends in ${esc(d.token_hint)}). Paste a new one to change it.` : 'Paste the bot token'}" class="${field} mt-1 font-mono"></label>
			<label class="${check} mt-3"><input type="checkbox" id="discord-enabled" ${d.enabled ? 'checked' : ''}> <b>Answer /start in Discord</b></label>
			${d.invite ? `<p class="mt-3"><a href="${esc(d.invite)}" target="_blank" rel="noopener" class="inline-block px-3 py-2 rounded text-sm font-bold text-white bg-theme hover-bg-theme">Add the bot to your Discord server ↗</a></p>` : ''}
			<p class="${note} mt-3 mb-1">Answer in these Discord servers</p>
			<div class="ml-1 grid grid-cols-1 sm:grid-cols-2 gap-1">
				${guilds.map(g => `<label class="${check}"><input type="checkbox" class="discord-guild" value="${esc(g.id)}" ${d.guilds.includes(g.id) || (!d.guilds.length && guilds.length === 1) ? 'checked' : ''}> ${esc(g.name)}</label>`).join('')}
				${gone.map(id => `<label class="${check}"><input type="checkbox" class="discord-guild" value="${esc(id)}" checked> <span class="font-mono">${esc(id)}</span> <span class="${note}">(the bot isn't in it now)</span></label>`).join('')}
				${guilds.length || gone.length ? '' : `<p class="${note}">${d.enabled && st.state === 'online' ? 'The bot isn\'t in any Discord server yet. Add it, then this list fills in.' : 'Shown once the bot is connected.'}</p>`}
			</div>
			<p class="${note} mt-3 mb-1">Who may use it</p>
			<label class="${check}"><input type="radio" name="discord-who" value="all" ${d.roles.length ? '' : 'checked'} onchange="ServerApp.discordWho()"> Everyone in those Discord servers</label>
			<label class="${check}"><input type="radio" name="discord-who" value="some" ${d.roles.length ? 'checked' : ''} onchange="ServerApp.discordWho()"> Only people with these roles:</label>
			<div id="discord-roles" class="${d.roles.length ? '' : 'hidden'} ml-6 mt-1 grid grid-cols-1 sm:grid-cols-2 gap-1">
				${roles.map(r => `<label class="${check}"><input type="checkbox" class="discord-role" value="${esc(r.id)}" ${d.roles.includes(r.id) ? 'checked' : ''}> ${esc(r.name)}${guilds.length > 1 ? ` <span class="${note}">(${esc(r.guild)})</span>` : ''}</label>`).join('')}
				${d.roles.filter(id => !roleIds.has(id)).map(id => `<label class="${check}"><input type="checkbox" class="discord-role" value="${esc(id)}" checked> <span class="font-mono">${esc(id)}</span></label>`).join('')}
				${roles.length || d.roles.length ? '' : `<p class="${note}">Tick a Discord server above and save to see its roles.</p>`}
			</div>
			<p class="${note} mt-3 mb-1">Servers /start may start</p>
			<label class="${check}"><input type="radio" name="discord-scope" value="all" ${all ? 'checked' : ''} onchange="ServerApp.discordScope()"> Every server, including ones made later</label>
			<label class="${check}"><input type="radio" name="discord-scope" value="some" ${all ? '' : 'checked'} onchange="ServerApp.discordScope()"> Only these:</label>
			<div id="discord-servers" class="${all ? 'hidden' : ''} ml-6 mt-1 grid grid-cols-1 sm:grid-cols-2 gap-1">
				${servers.map(s => `<label class="${check}"><input type="checkbox" class="discord-server" value="${esc(s.key)}" ${d.servers.includes(s.key) ? 'checked' : ''}> ${esc(s.label)}</label>`).join('') || `<p class="${note}">No servers yet.</p>`}
			</div>
			${this.setHint('/start only starts servers; it never stops one (Sleep Mode does that). A server starts at most once every 2 minutes from Discord, and each person may ask 5 times an hour. Discord\'s own <b>Server Settings → Integrations</b> can also limit the command to some channels.', 'Limits', 'mt-3')}
			<p id="discord-error" class="hidden text-sm text-red-500 mt-2"></p>
			<div class="flex flex-wrap gap-2 mt-3">
				<button onclick="ServerApp.saveDiscordSettings(this)" class="px-4 py-2 rounded text-sm font-bold text-white bg-theme hover-bg-theme">Save Discord settings</button>
				${d.has_token ? `<button onclick="ServerApp.saveDiscordSettings(this, true)" class="px-4 py-2 rounded text-sm font-bold text-white bg-red-600 hover:bg-red-700">Remove the bot token</button>` : ''}
				<button onclick="ServerApp.loadDiscordSettings()" class="px-4 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Refresh</button>
			</div>`;
		if (d.enabled && st.state === 'connecting' && !this.discordRetry) {
			this.discordRetry = setTimeout(() => { this.discordRetry = null; this.loadDiscordSettings(); }, 3000);
		}
	},

	discordScope() {
		const some = (document.querySelector('input[name="discord-scope"]:checked') || {}).value === 'some';
		document.getElementById('discord-servers').classList.toggle('hidden', !some);
	},

	discordWho() {
		const some = (document.querySelector('input[name="discord-who"]:checked') || {}).value === 'some';
		document.getElementById('discord-roles').classList.toggle('hidden', !some);
	},

	async saveDiscordSettings(button, forget) {
		const err = document.getElementById('discord-error');
		const ticked = cls => [...document.querySelectorAll(`.${cls}:checked`)].map(b => b.value);
		const some = (document.querySelector('input[name="discord-scope"]:checked') || {}).value === 'some';
		const someRoles = (document.querySelector('input[name="discord-who"]:checked') || {}).value === 'some';
		if (forget && !await rpConfirm('Remove the bot token? /start stops working until you paste one again.')) return;
		const body = forget ? { forget_token: true } : {
			token: document.getElementById('discord-token').value.trim(),
			enabled: document.getElementById('discord-enabled').checked,
			servers: some ? ticked('discord-server') : ['*'],
			guilds: ticked('discord-guild'),
			roles: someRoles ? ticked('discord-role') : []
		};
		button.disabled = true;
		const res = await fetch('/api/settings/discord', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		button.disabled = false;
		if (!res.ok) { err.textContent = await this.apiError(res); err.classList.remove('hidden'); return; }
		setTimeout(() => this.loadDiscordSettings(), 1500);
		this.loadDiscordSettings();
	},

	// --- 1.28: Sign in with Discord (core/discordauth.py) ---
	async loadDiscordSignin() {
		const box = document.getElementById('set-discord-signin');
		if (!box) return;
		const res = await fetch('/api/settings/discord-signin');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		this.discordSignin = d;
		this.setBadge('discord-signin', d.enabled ? 'On' : 'Off', d.enabled ? 'ok' : 'off');
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white';
		const check = 'flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300';
		const grey = 'px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
		const bot = (this.discordData && this.discordData.status) || {};
		const guilds = bot.guilds || [];
		const guild = guilds.find(g => g.id === d.guild);
		this.discordRows = (d.roles || []).map(r => ({ ...r }));
		const panelUrl = d.panel_url || location.origin;
		const redirect = `${panelUrl}/api/auth/discord/callback`;
		const joinBase = d.join_base;
		// 1.33.1: each address is set in one place; elsewhere it's shown with a link to that place
		const tunnelLink = `the <button type="button" onclick="ServerApp.openPanelSettings('tunnel')" class="underline text-theme">Cloudflare Tunnel</button> card`;
		const joinLink = `<button type="button" onclick="ServerApp.openJoin()" class="underline text-theme">Public pages</button>`;
		box.innerHTML = `
			<p class="text-sm text-gray-700 dark:text-gray-300 mb-3">${d.enabled ? '<span class="text-green-600 dark:text-green-400 font-bold">● On</span>' : d.has_secret ? 'Off.' : 'Not set up.'}${d.bot_checks ? ' Roles are checked again every 10 minutes through the /start bot.' : d.guild ? ' Without the /start bot in your Discord server, roles are read at sign-in and kept for that sign-in (12 hours on the panel, 30 minutes on public pages).' : ''}</p>
			<details class="rounded border border-gray-200 dark:border-gray-700 p-3 mb-3" ${d.has_secret ? '' : 'open'}>
				<summary class="text-sm font-bold text-gray-900 dark:text-white cursor-pointer">How to set it up</summary>
				<ol class="${note} list-decimal ml-5 mt-2 space-y-1">
					<li>Open the <a href="https://discord.com/developers/applications" target="_blank" rel="noopener" class="underline text-theme">Discord Developer Portal</a> and choose your application (the /start bot's, or a <b>New Application</b>).</li>
					<li>Under <b>OAuth2</b>, copy the <b>Client ID</b> and the <b>Client Secret</b> (<b>Reset Secret</b>) into the boxes below.</li>
					<li>Still under <b>OAuth2</b>, <b>Add Redirect</b> for each address below, exactly as shown, and <b>Save Changes</b>.</li>
					<li>Pick your Discord server, add role rows if you want roles to give access, tick <b>Show Sign in with Discord</b> and save.</li>
				</ol>
				<div class="mt-2 space-y-1">${[redirect, joinBase ? `${joinBase}/join/_discord/callback` : null].filter(Boolean).map(u => `<div class="flex flex-wrap items-center gap-2"><code class="text-xs font-mono break-all bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded px-2 py-1">${esc(u)}</code><button type="button" onclick="ServerApp.copyJoinLink('${esc(u)}', this)" class="${grey}">Copy</button></div>`).join('')}</div>
			</details>
			<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
				<label class="${note} block">Client ID${bot.app_id && !d.client_id ? ` (empty: the /start bot's, ${esc(bot.app_id)})` : ''}<input id="dsi-client" inputmode="numeric" value="${esc(d.client_id)}" placeholder="${esc(bot.app_id || '123456789012345678')}" class="${field} mt-1 font-mono"></label>
				<label class="${note} block">Client secret<input id="dsi-secret" type="password" autocomplete="off" placeholder="${d.has_secret ? `Saved (ends in ${esc(d.secret_hint)}). Paste a new one to change it.` : 'Paste the client secret'}" class="${field} mt-1 font-mono"></label>
				${d.panel_url_from === 'tunnel'
					? `<div class="${note}">The address you open the panel at<input id="dsi-panel-url" type="hidden" value="${esc(panelUrl)}"><div class="mt-1 font-mono text-sm text-gray-900 dark:text-white break-all">${esc(panelUrl)}</div><span class="block mt-1">Set by ${tunnelLink}. Discord sends people back here. Sign in with Discord starts from this address.</span></div>`
					: `<label class="${note} block">The address you open the panel at<input id="dsi-panel-url" value="${esc(panelUrl)}" class="${field} mt-1 font-mono"><span class="block mt-1">Discord sends people back here. Sign in with Discord starts from this address. A panel name on ${tunnelLink} sets it instead.</span></label>`}
				<div class="${note}">The public pages address<div class="mt-1 font-mono text-sm text-gray-900 dark:text-white break-all">${joinBase ? esc(joinBase) : 'Not set'}</div><span class="block mt-1">For reference: ${d.join_base_from === 'tunnel' ? `set by ${tunnelLink}` : d.join_base_from === 'join' ? `set under ${joinLink}` : `the address from <button type="button" onclick="ServerApp.openPorts()" class="underline text-theme">Port forwarding</button> with the join port (an address under ${joinLink} sets it instead)`}. Discord sends players back here after they sign in on a join page.</span></div>
			</div>
			<label class="${note} block mt-3">Your Discord server (its roles count)
				${guilds.length ? `<select id="dsi-guild" class="${field} mt-1"><option value="">None</option>${guilds.map(g => `<option value="${esc(g.id)}" ${g.id === d.guild ? 'selected' : ''}>${esc(g.name)}</option>`).join('')}${d.guild && !guild ? `<option value="${esc(d.guild)}" selected>${esc(d.guild)}</option>` : ''}</select>`
					: `<input id="dsi-guild" inputmode="numeric" value="${esc(d.guild)}" placeholder="Server ID (Developer Mode, right-click the server, Copy Server ID)" class="${field} mt-1 font-mono">`}
			</label>
			<p class="text-sm font-bold text-gray-900 dark:text-white mt-4 mb-1">What roles give on this panel</p>
			${this.setHint('People with no linked account sign in only if a row matches one of their roles. Rows add up. Leave the table empty to allow only linked accounts.', 'How role rows work', 'mb-2')}
			<div id="dsi-rows"></div>
			<div class="flex flex-wrap gap-2 mt-2">
				${guild ? `<select id="dsi-add-role" class="${field} md:w-auto"><option value="*">Anyone in the Discord server</option>${(guild.roles || []).map(r => `<option value="${esc(r.id)}">${esc(r.name)}</option>`).join('')}</select>`
					: `<input id="dsi-add-role" inputmode="numeric" placeholder="Role ID, or * for anyone in the server" class="${field} md:w-72 font-mono">`}
				<button type="button" onclick="ServerApp.discordRowAdd()" class="${grey}">Add role</button>
			</div>
			<label class="${check} mt-3"><input type="checkbox" id="dsi-mfa" ${d.require_mfa ? 'checked' : ''} class="mt-1"> <span>Only Discord accounts with two-factor on<br><span class="${note}">For people signing in on their roles (linked accounts keep their own two-factor).</span></span></label>
			<label class="${check} mt-2"><input type="checkbox" id="dsi-enabled" ${d.enabled ? 'checked' : ''} class="mt-1"> <b>Show Sign in with Discord on the sign-in page</b></label>
			<p id="dsi-error" class="hidden text-sm text-red-500 mt-2"></p>
			<div class="flex flex-wrap gap-2 mt-3">
				<button onclick="ServerApp.saveDiscordSignin(this)" class="px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold">Save sign-in settings</button>
				${d.has_secret ? `<button onclick="ServerApp.saveDiscordSignin(this, true)" class="${grey}">Remove the secret</button>` : ''}
			</div>
			${d.accounts.length ? `<p class="text-sm font-bold text-gray-900 dark:text-white mt-5 mb-1">Discord accounts that signed in</p>
			<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${d.accounts.map(a => `<div class="flex flex-wrap items-center justify-between gap-2 py-2">
				<span class="text-sm min-w-0 break-words"><b class="text-gray-900 dark:text-white">${esc(a.name)}</b> <span class="${note}">${a.linked ? 'linked to ' + esc(a.linked.replace(/^(panel|linux):/, '')) + ' · ' : ''}${a.blocked ? '<b class="text-red-500">blocked</b> · ' : ''}last ${a.last ? new Date(a.last * 1000).toLocaleString() : 'never'}</span></span>
				<span class="flex gap-2"><button onclick="ServerApp.discordBlock('${esc(a.id)}', ${!a.blocked}, this)" class="${grey}">${a.blocked ? 'Unblock' : 'Block'}</button></span>
			</div>`).join('')}</div>` : ''}`;
		this.renderDiscordRows();
	},

	renderDiscordRows() {
		const box = document.getElementById('dsi-rows');
		if (!box) return;
		const esc = t => this.escapeHtml(String(t ?? ''));
		const bot = (this.discordData && this.discordData.status) || {};
		const guild = (bot.guilds || []).find(g => g.id === (this.discordSignin || {}).guild);
		const roleName = r => r.role === '*' ? 'Anyone in the Discord server'
			: ((guild && (guild.roles || []).find(x => x.id === r.role)) || {}).name || r.name || r.role;
		const servers = [{ key: '*', label: 'Every server' }, ...(this.servers || []).map(s => ({ key: s.node ? `${s.node}/${s.name}` : s.name,
			label: s.node ? `${s.name} (${s.nodeName || s.node})` : s.name }))];
		const perms = [['view', 'View'], ['start', 'Start only'], ['console', 'Console & chat'], ['power', 'Start/stop/restart'], ['players', 'Players'],
			['files', 'Files'], ['mods', 'Mods'], ['settings', 'Settings'], ['backups', 'Backups']];
		const rows = this.discordRows || [];
		box.innerHTML = rows.length ? rows.map((r, i) => `<div class="rounded border border-gray-200 dark:border-gray-700 p-2 mb-2">
			<div class="flex flex-wrap items-center justify-between gap-2"><b class="text-sm text-gray-900 dark:text-white break-words">${esc(roleName(r))}</b>
				<button type="button" onclick="ServerApp.discordRowRemove(${i})" class="text-sm underline text-red-600 dark:text-red-400 min-h-[44px] md:min-h-0">Remove</button></div>
			<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">On</p>
			<div class="flex flex-wrap gap-x-3">${servers.map(s => `<label class="inline-flex items-center gap-1 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" class="dsi-srv-${i}" value="${esc(s.key)}" ${r.servers.includes(s.key) ? 'checked' : ''}> ${esc(s.label)}</label>`).join('')}</div>
			<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">May</p>
			<div class="flex flex-wrap gap-x-3">${perms.map(([p, l]) => `<label class="inline-flex items-center gap-1 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" class="dsi-perm-${i}" value="${p}" ${r.perms.includes(p) ? 'checked' : ''}> ${l}</label>`).join('')}</div>
		</div>`).join('') : '<p class="text-sm text-gray-500 dark:text-gray-400">No role rows: only linked accounts can sign in with Discord.</p>';
	},

	discordRowsSync() {
		(this.discordRows || []).forEach((r, i) => {
			const got = cls => [...document.querySelectorAll(`.${cls}`)].filter(b => b.checked).map(b => b.value);
			if (document.querySelector(`.dsi-srv-${i}`)) { r.servers = got(`dsi-srv-${i}`); r.perms = got(`dsi-perm-${i}`); }
		});
	},

	discordRowAdd() {
		const el = document.getElementById('dsi-add-role');
		const role = (el.value || '').trim();
		if (!role) return;
		this.discordRowsSync();
		const name = el.tagName === 'SELECT' ? el.options[el.selectedIndex].text : '';
		this.discordRows.push({ role, name, servers: ['*'], perms: ['view', 'power'] });
		this.renderDiscordRows();
	},

	discordRowRemove(i) {
		this.discordRowsSync();
		this.discordRows.splice(i, 1);
		this.renderDiscordRows();
	},

	async saveDiscordSignin(button, forget) {
		const err = document.getElementById('dsi-error');
		err.classList.add('hidden');
		if (forget && !await rpConfirm('Remove the client secret? Sign in with Discord stops working until you paste one again.')) return;
		this.discordRowsSync();
		const v = id => document.getElementById(id).value.trim();
		const body = forget ? { forget_secret: true } : {
			client_id: v('dsi-client'), secret: v('dsi-secret'), panel_url: v('dsi-panel-url'),
			guild: v('dsi-guild'), require_mfa: document.getElementById('dsi-mfa').checked,
			enabled: document.getElementById('dsi-enabled').checked, roles: this.discordRows };
		button.disabled = true;
		const res = await fetch('/api/settings/discord-signin', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		button.disabled = false;
		if (!res.ok) { err.textContent = await this.apiError(res); err.classList.remove('hidden'); return; }
		this.loadDiscordSignin();
	},

	async discordBlock(id, blocked, button) {
		if (blocked && !await rpConfirm('Block this Discord account? It is signed out of the panel and public pages, and can\'t sign in with Discord until you unblock it.')) return;
		button.disabled = true;
		const res = await fetch(`/api/settings/discord-signin/accounts/${encodeURIComponent(id)}`, { method: 'PUT',
			headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ blocked }) });
		button.disabled = false;
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.loadDiscordSignin();
	},

	// --- 1.32: Discord access (core/discordaccess.py) ---
	async loadDiscordAccess() {
		const box = document.getElementById('set-discord-access');
		if (!box) return;
		const res = await fetch('/api/settings/discord-access');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json();
		this.acc = { ...d, groups: JSON.parse(JSON.stringify(d.groups || [])), servers: JSON.parse(JSON.stringify(d.servers || {})) };
		this.setBadge('discord-access', d.enabled ? 'On' : 'Off', d.enabled ? 'ok' : 'off');
		this.renderDiscordAccess();
	},

	accRoleSelect(cls, value, attrs = '') {
		const esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white';
		const roles = ((this.acc || {}).roles || []).filter(r => r.name !== '@everyone');
		if (!roles.length) return `<input class="${cls} ${field} font-mono w-48" ${attrs} inputmode="numeric" value="${esc(value)}" placeholder="Role ID">`;
		return `<select class="${cls} ${field}" ${attrs}><option value="">No role</option>${roles.map(r => `<option value="${esc(r.id)}" ${r.id === value ? 'selected' : ''}>${esc(r.name)}</option>`).join('')}</select>`;
	},

	renderDiscordAccess() {
		const box = document.getElementById('set-discord-access');
		if (!box || !this.acc) return;
		const d = this.acc, esc = t => this.escapeHtml(String(t ?? ''));
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white';
		const grey = 'px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
		const check = 'flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300';
		const servers = d.servers_known || [];
		const roleName = id => ((d.roles || []).find(r => r.id === id) || {}).name || id;
		const invite = role => this.invRoleLinks(role);   // 1.36: the role's invite links (static/js/invites.js)
		const botNote = !d.bot_on ? '<b class="text-amber-600 dark:text-amber-400">The Discord bot isn\'t connected:</b> set it up under <b>Discord bot</b> above. Roles can still be typed as IDs.' : '';
		box.innerHTML = `
			<p class="text-sm text-gray-700 dark:text-gray-300 mb-3">${d.enabled ? '<span class="text-green-600 dark:text-green-400 font-bold">● On.</span>' : 'Off.'} ${botNote}</p>
			${this.invWaitingHtml()}
			${(d.role_problems || []).length ? `<p class="text-sm text-amber-600 dark:text-amber-400 mb-3">The bot can't give ${d.role_problems.map(r => '<b>' + esc(r.name) + '</b>').join(', ')}: in Discord's <b>Server Settings, Roles</b>, drag the bot's role above them.</p>` : ''}
			<p class="text-sm font-bold text-gray-900 dark:text-white mb-1">Member role</p>
			<div class="flex flex-wrap items-center gap-2">${this.accRoleSelect('acc-member', d.member_role, 'id="acc-member"')}
				<button type="button" class="${grey}" onclick="ServerApp.accMakeRole('member', 'Member', this)">Make it</button>${invite(d.member_role)}</div>
			<label class="${check} mt-2"><input type="checkbox" id="acc-member-all" ${d.member_all ? 'checked' : ''} class="mt-1"> <span>Member opens every server<br><span class="${note}">Untick to choose per server below.</span></span></label>
			<p class="text-sm font-bold text-gray-900 dark:text-white mt-4 mb-1">Groups</p>
			<p class="${note} mb-2">A role that opens several servers, for example <b>Ages 10-16</b> for two survival servers and a creative one, and <b>Adults</b> for anarchy. Each group's servers get a Discord category of that name.</p>
			<div id="acc-groups">${d.groups.map((g, i) => `<div class="acc-group rounded border border-gray-200 dark:border-gray-700 p-2 mb-2" data-i="${i}">
				<div class="flex flex-wrap items-center gap-2"><input class="acc-g-name ${field} w-48" maxlength="60" value="${esc(g.name)}" placeholder="Group name">
					${this.accRoleSelect('acc-g-role', g.role)}
					<button type="button" class="${grey}" onclick="ServerApp.accMakeRole('group', ${i}, this)">Make its role</button>${invite(g.role)}
					<button type="button" class="text-sm underline text-red-600 dark:text-red-400" onclick="ServerApp.accGroupRemove(${i})">Remove</button></div>
				<div class="flex flex-wrap gap-x-3 mt-1">${servers.map(s => `<label class="inline-flex items-center gap-1 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" class="acc-g-server" value="${esc(s.key)}" ${(g.servers || []).includes(s.key) ? 'checked' : ''}> ${esc(s.name + (s.where ? ' on ' + s.where : ''))}</label>`).join('')}</div>
			</div>`).join('')}</div>
			<button type="button" class="${grey}" onclick="ServerApp.accGroupAdd()">Add a group</button>
			<p class="text-sm font-bold text-gray-900 dark:text-white mt-4 mb-1">Servers</p>
			<p class="${note} mb-2">A server's own role opens only that server (for example <b>minecraft-java</b>). <b>Opened by</b> is every role that opens it.</p>
			<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${servers.map(s => { const r = d.servers[s.key] || {}; const mem = typeof r.member === 'boolean' ? r.member : d.member_all;
				return `<div class="acc-server py-2" data-key="${esc(s.key)}">
				<div class="flex flex-wrap items-center gap-2"><b class="text-sm text-gray-900 dark:text-white min-w-[8rem]">${esc(s.name)}${s.where ? ` <span class="${note}">on ${esc(s.where)}</span>` : ''}</b>
					${this.accRoleSelect('acc-s-role', r.role || '')}
					<button type="button" class="${grey}" onclick="ServerApp.accMakeRole('server', '${esc(s.key)}', this)">Make its role</button>${invite(r.role)}</div>
				<div class="flex flex-wrap gap-x-4 mt-1">
					<label class="inline-flex items-center gap-1 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" class="acc-s-member" ${mem ? 'checked' : ''} ${d.member_role ? '' : 'disabled'}> Member opens it</label>
					<label class="inline-flex items-center gap-1 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" class="acc-s-listed" ${r.listed === false ? '' : 'checked'}> In the Discord server list</label>
					<label class="inline-flex items-center gap-1 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" class="acc-s-approval" ${r.approval ? 'checked' : ''}> A moderator approves each player</label>
				</div>
				<p class="${note}">Opened by: ${s.roles.length ? s.roles.map(x => esc(roleName(x))).join(', ') : 'no role yet (not decided here)'}${s.roles.length ? ' · category ' + esc(s.category) : ''}</p>
			</div>`; }).join('') || `<p class="${note}">No servers yet.</p>`}</div>
			<label class="${check} mt-3"><input type="checkbox" id="acc-enabled" ${d.enabled ? 'checked' : ''} class="mt-1"> <b>Turn on Discord access</b></label>
			<p id="acc-error" class="hidden text-sm text-red-500 mt-2"></p>
			<button onclick="ServerApp.saveDiscordAccess(this)" class="mt-3 px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold">Save Discord access</button>
			${this.invSectionsHtml()}`;
	},

	accCollect() {
		const box = document.getElementById('set-discord-access');
		const d = this.acc;
		const val = el => el ? el.value.trim() : '';
		d.member_role = val(box.querySelector('#acc-member'));
		d.member_all = box.querySelector('#acc-member-all').checked;
		d.enabled = box.querySelector('#acc-enabled').checked;
		d.groups = [...box.querySelectorAll('.acc-group')].map(g => ({ name: val(g.querySelector('.acc-g-name')), role: val(g.querySelector('.acc-g-role')),
			servers: [...g.querySelectorAll('.acc-g-server')].filter(b => b.checked).map(b => b.value) }));
		const servers = {};
		box.querySelectorAll('.acc-server').forEach(div => {
			const member = div.querySelector('.acc-s-member').checked;
			servers[div.dataset.key] = { role: val(div.querySelector('.acc-s-role')), listed: div.querySelector('.acc-s-listed').checked,
				approval: div.querySelector('.acc-s-approval').checked, member: member === d.member_all ? null : member };
		});
		d.servers = servers;
		return { enabled: d.enabled, member_role: d.member_role, member_all: d.member_all, groups: d.groups, servers };
	},

	accGroupAdd() { this.accCollect(); this.acc.groups.push({ name: '', role: '', servers: [] }); this.renderDiscordAccess(); },
	accGroupRemove(i) { this.accCollect(); this.acc.groups.splice(i, 1); this.renderDiscordAccess(); },

	async accMakeRole(kind, which, button) {
		this.accCollect();
		const d = this.acc;
		const known = d.servers_known || [];
		const suggest = kind === 'member' ? 'Member' : kind === 'group' ? (d.groups[which].name || 'Group')
			: (() => { const s = known.find(x => x.key === which); const n = s ? s.name : which; return n.toLowerCase().startsWith('minecraft') ? n : 'minecraft-' + n; })();
		const name = await rpPrompt('Name of the new Discord role:', suggest);
		if (!name) return;
		button.disabled = true;
		const res = await fetch('/api/settings/discord-access/role', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) });
		button.disabled = false;
		if (!res.ok) { alert(await this.apiError(res)); return; }
		const r = await res.json();
		d.roles = [...(d.roles || []), r];
		if (kind === 'member') d.member_role = r.id;
		else if (kind === 'group') d.groups[which].role = r.id;
		else d.servers[which] = { ...(d.servers[which] || {}), role: r.id };
		this.renderDiscordAccess();
		const err = document.getElementById('acc-error');
		err.className = 'text-sm text-green-600 dark:text-green-400 mt-2';
		err.textContent = `Made the role ${r.name} in Discord. Save Discord access to use it.`;
	},

	async accInvite(role, button) {
		button.disabled = true;
		const res = await fetch('/api/settings/discord-access/invite', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role }) });
		button.disabled = false;
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.loadDiscordAccess();
	},

	async saveDiscordAccess(button) {
		const err = document.getElementById('acc-error');
		err.className = 'hidden text-sm text-red-500 mt-2';
		const body = this.accCollect();
		button.disabled = true;
		const res = await fetch('/api/settings/discord-access', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		button.disabled = false;
		if (!res.ok) { err.textContent = await this.apiError(res); err.classList.remove('hidden'); return; }
		const d = await res.json();
		this.acc = { ...d, groups: JSON.parse(JSON.stringify(d.groups || [])), servers: JSON.parse(JSON.stringify(d.servers || {})) };
		this.setBadge('discord-access', d.enabled ? 'On' : 'Off', d.enabled ? 'ok' : 'off');
		this.renderDiscordAccess();
		this.loadDiscordSettings();   // the Add the bot link asks for more permissions once access is on
		this.loadDiscordList();
		this.loadDiscordWhitelist();
	},

	// --- 1.32: the server list in Discord (core/discordlist.py) ---
	async loadDiscordList() {
		const box = document.getElementById('set-discord-list');
		if (!box) return;
		const res = await fetch('/api/settings/discord-list');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		this.dlist = d;
		this.setBadge('discord-list', d.enabled ? (d.warning ? 'Problem' : 'On') : 'Off', d.enabled ? (d.warning ? 'warn' : 'ok') : 'off');
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white';
		const check = 'flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300';
		const grey = 'px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
		const chans = d.channels || [];
		const chanSelect = (id, value, none, attrs = '') => chans.length
			? `<select id="${id}" ${attrs} class="${field} mt-1"><option value="">${none}</option>${chans.map(c => `<option value="${esc(c.id)}" ${c.id === value ? 'selected' : ''}>#${esc(c.name)}</option>`).join('')}</select>`
			: `<input id="${id}" ${attrs} inputmode="numeric" value="${esc(value)}" placeholder="Channel ID" class="${field} mt-1 font-mono">`;
		const botNote = !d.bot_on ? 'Set up the bot under <b>Discord bot</b> above first.'
			: d.bot.state !== 'online' ? `The bot isn't connected (${esc(d.bot.error || d.bot.state)}).` : '';
		box.innerHTML = `
			<p class="text-sm text-gray-700 dark:text-gray-300 mb-3">${d.enabled ? '<span class="text-green-600 dark:text-green-400 font-bold">● On.</span>' : 'Off.'} ${d.last_sync ? `Last brought up to date ${new Date(d.last_sync * 1000).toLocaleTimeString()}.` : ''} ${botNote}</p>
			${d.warning ? `<p class="text-sm text-amber-600 dark:text-amber-400 mb-3">${esc(d.warning)}</p>` : ''}
			${d.enabled && d.bot_on && !d.guild_used ? `<p class="text-sm text-amber-600 dark:text-amber-400 mb-3">Nothing is posted yet: the bot is in more than one Discord server, so the panel doesn't know which one is your community. Under <b>Discord bot</b> above, tick only your community's server (or set the server in <b>Whitelist by Discord</b>).</p>` : ''}
			${d.enabled && d.guild_used && !(d.plan || []).length ? `<p class="text-sm text-amber-600 dark:text-amber-400 mb-3">No server is listed yet. A server is listed when it has a join page shown in the Discord list, or a role under <b>Discord access</b>. ${(d.skipped || []).length ? 'See why below.' : ''}</p>` : ''}
			<p class="text-sm font-bold text-gray-900 dark:text-white mb-1">Where</p>
			<label class="${check}"><input type="radio" name="dl-where" value="make" ${d.where !== 'channel' ? 'checked' : ''} class="mt-1"> <span>Let the panel make the channels<br><span class="${note}">#servers for servers everyone may see, and a channel per server or set of roles that only they can open. Needs the bot's Manage Channels: ${d.bot_invite ? `<a href="${esc(d.bot_invite)}" target="_blank" rel="noopener" class="underline text-theme">add the bot again ↗</a> after turning this on` : 'add it again once set up'}.</span></span></label>
			<label class="${check} mt-2"><input type="radio" name="dl-where" value="channel" ${d.where === 'channel' ? 'checked' : ''} class="mt-1"> <span>Post in a channel I choose<br><span class="${note}">One channel; only servers everyone in your Discord may see. Its permissions are left as they are, so make it one members can read but not post in.</span></span></label>
			<label class="${note} block mt-2 md:w-80">The channel (for Post in a channel I choose)${chanSelect('dl-channel', d.channel, 'Choose')}</label>
			<p class="text-sm font-bold text-gray-900 dark:text-white mt-4 mb-1">Show</p>
			<label class="${check}"><input type="checkbox" id="dl-address" ${d.show_address ? 'checked' : ''} class="mt-1"> The address players type (only where every reader may see it)</label>
			<label class="${check} mt-1"><input type="checkbox" id="dl-players" ${d.show_players ? 'checked' : ''} class="mt-1"> How many are playing (names only when the join page shows them)</label>
			<label class="${check} mt-1"><input type="checkbox" id="dl-start" ${d.show_start ? 'checked' : ''} class="mt-1"> A Start button (each press is checked against the presser's roles, with /start's limits)</label>
			${(d.plan || []).length ? `<p class="text-sm font-bold text-gray-900 dark:text-white mt-4 mb-1">Channels</p>
			<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${d.plan.map(c => `<div class="dl-chan py-2" data-key="${esc(c.key)}">
				<p class="text-sm"><b class="text-gray-900 dark:text-white">#${esc(c.name)}</b> <span class="${note}">${esc(c.category)} · ${c.roles ? 'for ' + esc((c.role_names || c.roles).join(', ')) : 'everyone'} · ${esc(c.servers.join(', '))}</span></p>
				${d.where !== 'channel' ? `<label class="${note} block md:w-80">Use an existing channel instead${chanSelect('dl-pick-' + this.joinId(c.key), d.picked[c.key] || '', 'No: the panel makes and keeps it', 'data-pick="' + esc(c.key) + '"')}</label>` : ''}
			</div>`).join('')}</div>` : ''}
			${(d.skipped || []).length ? `<p class="${note} mt-2">Not listed: ${d.skipped.map(x => `<b>${esc(x.name)}</b> (${esc(x.why)})`).join(', ')}.</p>` : ''}
			<label class="${check} mt-3"><input type="checkbox" id="dl-enabled" ${d.enabled ? 'checked' : ''} class="mt-1"> <b>Keep a server list in Discord</b></label>
			${d.enabled ? `<label class="${check} mt-1 ml-6"><input type="checkbox" id="dl-remove-channels" checked class="mt-1"> <span>When turned off, also remove the channels it made<br><span class="${note}">Its messages always go. Channels you picked are never removed.</span></span></label>` : ''}
			<p id="dl-error" class="hidden text-sm text-red-500 mt-2"></p>
			<div class="flex flex-wrap gap-2 mt-3"><button onclick="ServerApp.saveDiscordList(this)" class="px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold">Save server list</button>
			${d.enabled ? `<button onclick="ServerApp.tidyDiscordList(this)" class="${grey}">Tidy up now</button>` : ''}</div>`;
	},

	async saveDiscordList(button) {
		const err = document.getElementById('dl-error');
		err.classList.add('hidden');
		const box = document.getElementById('set-discord-list');
		const picked = {};
		box.querySelectorAll('[data-pick]').forEach(el => { if (el.value.trim()) picked[el.dataset.pick] = el.value.trim(); });
		const enabled = document.getElementById('dl-enabled').checked;
		const rc = document.getElementById('dl-remove-channels');
		if (this.dlist.enabled && !enabled && !await rpConfirm('Turn the server list off? The panel removes its messages' + (rc && rc.checked ? ' and the channels it made.' : '.'))) return;
		const body = { enabled, where: (box.querySelector('input[name="dl-where"]:checked') || {}).value || 'make',
			channel: (document.getElementById('dl-channel').value || '').trim(), picked,
			show_address: document.getElementById('dl-address').checked, show_players: document.getElementById('dl-players').checked,
			show_start: document.getElementById('dl-start').checked, remove_channels: rc ? rc.checked : true };
		button.disabled = true;
		const res = await fetch('/api/settings/discord-list', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		button.disabled = false;
		if (!res.ok) { err.textContent = await this.apiError(res); err.classList.remove('hidden'); return; }
		await this.loadDiscordSettings();
		this.loadDiscordList();
	},

	async tidyDiscordList(button) {
		button.disabled = true;
		const res = await fetch('/api/settings/discord-list/tidy', { method: 'POST' });
		button.disabled = false;
		if (!res.ok) { alert(await this.apiError(res)); return; }
		button.textContent = 'Posting it again…';
		setTimeout(() => this.loadDiscordList(), 8000);
	},

	// --- 1.34: Minecraft chat in Discord (core/discordchat.py) ---
	async loadDiscordChat() {
		const box = document.getElementById('set-discord-chat');
		if (!box) return;
		if (this.currentUser && this.currentUser.cluster && this.currentUser.cluster.role === 'node') {
			// 1.34.3: the master's bot carries a node's chat, so there is nothing to set here
			this.setBadge('discord-chat', 'On the master', 'off');
			box.innerHTML = `<p class="text-sm text-gray-700 dark:text-gray-300">This panel is a node of a cluster. <b>Minecraft chat in Discord is set up on the master's card</b>: its bot carries the chat of every server on every node, here included. Open <b>Settings → Discord</b> on the master and choose this machine's servers there. Keep the master and this node on the same version.</p>`;
			return;
		}
		const res = await fetch('/api/settings/discord-chat');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		this.dchat = d;
		const on = (d.servers || []).filter(s => s.row.mode !== 'off');
		this.setBadge('discord-chat', on.length ? (d.warning ? 'Problem' : 'On') : 'Off', on.length ? (d.warning ? 'warn' : 'ok') : 'off');
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white';
		const check = 'inline-flex items-center gap-1 text-sm text-gray-700 dark:text-gray-300 min-h-[44px] md:min-h-0';
		const chans = d.channels || [];
		const modes = [['off', 'Off'], ['out', 'Minecraft to Discord'], ['both', 'Both ways']];
		const modeSelect = (value, extra = '') => `<select class="dc-mode ${field}">${extra}${modes.map(([v, t]) => `<option value="${v}" ${v === value ? 'selected' : ''}>${t}</option>`).join('')}</select>`;
		const chanSelect = value => chans.length
			? `<select class="dc-channel ${field}"><option value="">The panel makes one</option>${chans.map(c => `<option value="${esc(c.id)}" ${c.id === value ? 'selected' : ''}>#${esc(c.name)}</option>`).join('')}</select>`
			: `<input class="dc-channel ${field} font-mono w-48" inputmode="numeric" value="${esc(value)}" placeholder="Channel ID (empty: the panel makes one)">`;
		const ticks = r => `<label class="${check}"><input type="checkbox" class="dc-joins" ${r.joins ? 'checked' : ''}> Joins and leaves</label>
			<label class="${check}"><input type="checkbox" class="dc-power" ${r.power ? 'checked' : ''}> Starts and stops</label>
			<label class="${check}"><input type="checkbox" class="dc-linked" ${r.linked ? 'checked' : ''}> Both ways: only people who linked a Minecraft name may talk</label>
			<label class="${check}"><input type="checkbox" class="dc-separate" ${r.separate ? 'checked' : ''}> Chat in a separate channel</label>`;
		const botNote = !d.bot_on ? 'Set up the bot under <b>Discord bot</b> above first.'
			: d.bot.state !== 'online' ? `The bot isn't connected (${esc(d.bot.error || d.bot.state)}).` : '';
		const where = s => s.row.mode === 'off' ? '' : s.row.channel && !s.made_name
			? `Posts in ${esc((chans.find(c => c.id === s.row.channel) || {}).name ? '#' + chans.find(c => c.id === s.row.channel).name : s.row.channel)} (its permissions are left as they are).`
			: s.in_list ? `Posts in the server's own channel <b>#${esc(s.made_name)}</b> (from the server list), readable by ${s.roles.length ? esc(s.role_names.join(', ')) : 'everyone in your Discord'}${s.row.mode === 'both' ? ', who can also write there' : ''}.`
			: s.made_name ? `Posts in <b>#${esc(s.made_name)}</b>, readable by ${s.roles.length ? esc(s.role_names.join(', ')) : 'everyone in your Discord'}${s.row.mode === 'both' ? ', who can also write there' : ''}.`
			: 'The panel makes its channel once you save.';
		const every = d.every || {};
		box.innerHTML = `
			<p class="text-sm text-gray-700 dark:text-gray-300 mb-3">${on.length ? `<span class="text-green-600 dark:text-green-400 font-bold">● On</span> for ${on.length} server${on.length === 1 ? '' : 's'}.` : 'Off.'} ${botNote}</p>
			${d.warning ? `<p class="text-sm text-amber-600 dark:text-amber-400 mb-3">${esc(d.warning)}</p>` : ''}
			${d.content_intent === 'off' ? `<p class="text-sm text-amber-600 dark:text-amber-400 mb-3">Messages from Discord can't reach the game yet: in the <a href="https://discord.com/developers/applications" target="_blank" rel="noopener" class="underline text-theme">Developer Portal ↗</a>, open your application, <b>Bot</b>, turn on <b>Message Content Intent</b>, then save here again. Chat still goes from Minecraft to Discord.</p>` : ''}
			${on.length && d.bot_invite ? `<p class="${note} mb-3">The panel makes the chat channels, so the bot needs <b>Manage Channels</b> and <b>Add Reactions</b>: <a href="${esc(d.bot_invite)}" target="_blank" rel="noopener" class="underline text-theme">add the bot again ↗</a> if it was added before this was on.</p>` : ''}
			<div class="dc-row rounded border border-gray-200 dark:border-gray-700 p-2 mb-3" data-key="*">
				<p class="text-sm font-bold text-gray-900 dark:text-white mb-1">Every server</p>
				<div class="flex flex-wrap items-center gap-2">${modeSelect(every.mode)} ${chanSelect(every.channel)}</div>
				<div class="flex flex-wrap gap-x-4 mt-1">${ticks(every)}</div>
				<p class="${note} mt-1">Servers set to <b>Same as every server</b> follow this. A channel chosen here is shared, and each line starts with the server's name.</p>
			</div>
			<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${(d.servers || []).map(s => `<div class="dc-row py-2" data-key="${esc(s.key)}">
				<div class="flex flex-wrap items-center gap-2"><b class="text-sm text-gray-900 dark:text-white min-w-[8rem]">${esc(s.name)}${s.where ? ` <span class="${note}">on ${esc(s.where)}</span>` : ''} <span class="${note}">${esc(s.edition)}</span></b>
					<select class="dc-same ${field}" onchange="this.closest('.dc-row').querySelector('.dc-own').classList.toggle('hidden', this.value === 'same')"><option value="same" ${s.own ? '' : 'selected'}>Same as every server</option><option value="own" ${s.own ? 'selected' : ''}>Its own</option></select></div>
				<div class="dc-own ${s.own ? '' : 'hidden'} mt-1"><div class="flex flex-wrap items-center gap-2">${modeSelect(s.row.mode)} ${chanSelect(s.row.channel && !s.made_name ? s.row.channel : '')}</div>
					<div class="flex flex-wrap gap-x-4 mt-1">${ticks(s.row)}</div></div>
				<p class="${note}">${s.row.mode === 'off' ? 'Off.' : (s.row.mode === 'both' ? 'Both ways. ' : 'Minecraft to Discord. ') + where(s)}${s.edition === 'Bedrock' && s.row.mode !== 'off' && !s.pack ? ' Bedrock needs the chat relay pack: Live Chat, <b>Set up chat</b>.' : ''}</p>
				${s.pack === 'missing' ? `<p class="text-sm text-amber-600 dark:text-amber-400">This Bedrock server has no chat relay pack, so its players' chat can't reach Discord. <button onclick="ServerApp.setupDiscordChatPack('${esc(s.name)}', this)" class="ml-1 bg-theme hover-bg-theme text-white font-bold px-3 py-1 rounded">Set up chat</button> then restart the server.</p>`
					: s.pack === 'restart' ? `<p class="text-sm text-amber-600 dark:text-amber-400">The chat relay pack is installed. Restart this server from the panel to turn it on.</p>` : ''}
			</div>`).join('') || `<p class="${note}">No servers yet.</p>`}</div>
			<p id="dc-error" class="hidden text-sm text-red-500 mt-2"></p>
			<button onclick="ServerApp.saveDiscordChat(this)" class="mt-3 px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold">Save chat in Discord</button>`;
	},

	async setupDiscordChatPack(name, button) {
		button.disabled = true;
		const res = await api(`/api/servers/${encodeURIComponent(name)}/chat/setup`, { method: 'POST' });
		if (!res.ok) {
			const err = document.getElementById('dc-error');
			err.textContent = await this.apiError(res); err.classList.remove('hidden');
			button.disabled = false;
			return;
		}
		this.loadDiscordChat();
	},

	async saveDiscordChat(button) {
		const err = document.getElementById('dc-error');
		err.classList.add('hidden');
		const box = document.getElementById('set-discord-chat');
		const servers = {};
		box.querySelectorAll('.dc-row').forEach(row => {
			const key = row.dataset.key, same = row.querySelector('.dc-same');
			if (same && same.value === 'same') { servers[key] = null; return; }
			servers[key] = { mode: row.querySelector('.dc-mode').value, channel: (row.querySelector('.dc-channel').value || '').trim(),
				joins: row.querySelector('.dc-joins').checked, power: row.querySelector('.dc-power').checked, linked: row.querySelector('.dc-linked').checked,
				separate: row.querySelector('.dc-separate').checked };
		});
		button.disabled = true;
		const res = await fetch('/api/settings/discord-chat', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ servers }) });
		button.disabled = false;
		if (!res.ok) { err.textContent = await this.apiError(res); err.classList.remove('hidden'); return; }
		await this.loadDiscordSettings();
		this.loadDiscordChat();
		setTimeout(() => this.loadDiscordChat(), 6000);   // the channels are made a few seconds later
	},

	// --- 1.35: Commands from Discord (core/discordcmd.py) ---
	async loadDiscordCommands() {
		const box = document.getElementById('set-discord-commands');
		if (!box) return;
		const res = await fetch('/api/settings/discord-commands');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		this.dcmd = await res.json();
		this.dcmd.roles = JSON.parse(JSON.stringify(this.dcmd.roles || []));
		this.renderDiscordCommands();
	},

	renderDiscordCommands() {
		const box = document.getElementById('set-discord-commands');
		const d = this.dcmd, esc = t => this.escapeHtml(String(t ?? ''));
		if (!box || !d) return;
		const on = [d.every, ...(d.servers || []).map(s => s.row)].some(r => r.enabled);
		this.setBadge('discord-commands', on ? 'On' : 'Off', on ? 'ok' : 'off');
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white';
		const check = 'inline-flex items-center gap-1 text-sm text-gray-700 dark:text-gray-300 min-h-[44px] md:min-h-0';
		const grey = 'px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
		const groupName = { world: 'World', players: 'Players', ops: 'Ops' };
		const labels = { gamerule: 'gamerule', difficulty: 'difficulty', time: 'time', weather: 'weather', gamemode: 'gamemode', kick: 'kick', whitelist: 'whitelist', op: 'op', deop: 'deop' };
		const rowForm = r => `<label class="${check}"><input type="checkbox" class="dm-enabled" ${r.enabled ? 'checked' : ''}> <b>Commands from Discord</b></label>
			<div class="mt-1 text-sm text-gray-700 dark:text-gray-300">${['world', 'players', 'ops'].map(g => `<div class="flex flex-wrap gap-x-3"><span class="${note} w-16 pt-1">${groupName[g]}</span>${d.commands.filter(c => d.groups[c] === g).map(c => `<label class="${check}"><input type="checkbox" class="dm-cmd" value="${c}" ${r.commands.includes(c) ? 'checked' : ''}> <code>${labels[c]}</code></label>`).join('')}</div>`).join('')}</div>
			<label class="${note} block mt-1">Game rules allowed (empty: all), separated by commas
				<input class="dm-rules ${field} w-full md:w-96 font-mono block mt-1" value="${esc((r.gamerules || []).join(', '))}" placeholder="keepInventory, mobGriefing"></label>
			<div class="flex flex-wrap gap-x-3 mt-1"><span class="${note} pt-1">Game modes</span>${d.gamemodes.map(m => `<label class="${check}"><input type="checkbox" class="dm-mode" value="${m}" ${r.gamemodes.includes(m) ? 'checked' : ''}> ${m[0].toUpperCase() + m.slice(1)}</label>`).join('')}</div>
			<label class="${check} mt-1"><input type="checkbox" class="dm-op" ${r.allow_op ? 'checked' : ''}> <span><b>Allow op from Discord</b> <span class="${note}">An operator can do everything in game. Each op needs Confirm, nobody can op their own linked name, and servers with online-mode off refuse it.</span></span></label>`;
		const roles = (d.discord_roles || []).filter(r => r.name !== '@everyone');
		const roleSelect = v => roles.length
			? `<select class="dm-role ${field}"><option value="">Choose a role</option>${roles.map(r => `<option value="${esc(r.id)}" ${r.id === v ? 'selected' : ''}>${esc(r.name)}</option>`).join('')}</select>`
			: `<input class="dm-role ${field} font-mono w-48" inputmode="numeric" value="${esc(v)}" placeholder="Role ID">`;
		const chans = d.channels || [];
		const audit = chans.length
			? `<select id="dm-audit" class="${field}"><option value="">None (the panel's log only)</option>${chans.map(c => `<option value="${esc(c.id)}" ${c.id === d.audit_channel ? 'selected' : ''}>#${esc(c.name)}</option>`).join('')}</select>`
			: `<input id="dm-audit" class="${field} font-mono w-48" inputmode="numeric" value="${esc(d.audit_channel)}" placeholder="Channel ID (optional)">`;
		const botNote = !d.bot_on ? 'Set up the bot under <b>Discord bot</b> above first.' : '';
		box.innerHTML = `
			${botNote ? `<p class="text-sm text-amber-600 dark:text-amber-400 mb-3">${botNote}</p>` : ''}
			<div class="dm-row rounded border border-gray-200 dark:border-gray-700 p-2 mb-3" data-key="*">
				<p class="text-sm font-bold text-gray-900 dark:text-white mb-1">Every server</p>${rowForm(d.every)}
			</div>
			<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${(d.servers || []).map(s => `<div class="dm-row py-2" data-key="${esc(s.key)}">
				<div class="flex flex-wrap items-center gap-2"><b class="text-sm text-gray-900 dark:text-white min-w-[8rem]">${esc(s.name)}${s.where ? ` <span class="${note}">on ${esc(s.where)}</span>` : ''} <span class="${note}">${esc(s.edition)}</span></b>
					<select class="dm-same ${field}" onchange="this.closest('.dm-row').querySelector('.dm-own').classList.toggle('hidden', this.value === 'same')"><option value="same" ${s.own ? '' : 'selected'}>Same as every server</option><option value="own" ${s.own ? 'selected' : ''}>Its own</option></select>
					<span class="${note}">${s.row.enabled ? (s.row.allow_op ? 'On, op allowed' : 'On') : 'Off'}</span></div>
				<div class="dm-own ${s.own ? '' : 'hidden'} mt-1">${rowForm(s.row)}</div>
			</div>`).join('') || `<p class="${note}">No servers yet.</p>`}</div>
			<p class="text-sm font-bold text-gray-900 dark:text-white mt-4 mb-1">Discord roles</p>
			<p class="${note} mb-2">People with a linked panel account already get what it may do. Here you can let a Discord role run a group of commands too, on every server or chosen ones. Ops is never given unless ticked, and only works where op is allowed.</p>
			<div id="dm-roles">${d.roles.map((r, i) => `<div class="dm-rolerow rounded border border-gray-200 dark:border-gray-700 p-2 mb-2" data-i="${i}">
				<div class="flex flex-wrap items-center gap-2">${roleSelect(r.role)}
					${['world', 'players', 'ops'].map(g => `<label class="${check}"><input type="checkbox" class="dm-group" value="${g}" ${r.groups.includes(g) ? 'checked' : ''}> ${groupName[g]}</label>`).join('')}
					<label class="${check}"><input type="checkbox" class="dm-creative" ${r.creative ? 'checked' : ''}> Creative and Spectator</label>
					<button type="button" class="text-sm underline text-red-600 dark:text-red-400" onclick="ServerApp.dmRoleRemove(${i})">Remove</button></div>
				<div class="flex flex-wrap gap-x-3 mt-1"><label class="${check}"><input type="checkbox" class="dm-r-server" value="*" ${r.servers.includes('*') ? 'checked' : ''}> Every server</label>
					${(d.servers || []).map(s => `<label class="${check}"><input type="checkbox" class="dm-r-server" value="${esc(s.key)}" ${r.servers.includes(s.key) ? 'checked' : ''}> ${esc(s.name + (s.where ? ' on ' + s.where : ''))}</label>`).join('')}</div>
			</div>`).join('')}</div>
			<button type="button" class="${grey}" onclick="ServerApp.dmRoleAdd()">Add a role</button>
			<p class="text-sm font-bold text-gray-900 dark:text-white mt-4 mb-1">Audit</p>
			<label class="${note} block">Every command run or refused goes to the panel's log. Also post it in${audit}</label>
			<p id="dm-error" class="hidden text-sm text-red-500 mt-2"></p>
			<button onclick="ServerApp.saveDiscordCommands(this)" class="mt-3 px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold">Save commands from Discord</button>`;
	},

	dmCollectRoles() {
		const box = document.getElementById('set-discord-commands');
		return [...box.querySelectorAll('.dm-rolerow')].map(el => ({ role: (el.querySelector('.dm-role').value || '').trim(),
			groups: [...el.querySelectorAll('.dm-group:checked')].map(x => x.value), creative: el.querySelector('.dm-creative').checked,
			servers: [...el.querySelectorAll('.dm-r-server:checked')].map(x => x.value) }));
	},

	dmRoleAdd() { this.dcmd.roles = [...this.dmCollectRoles(), { role: '', groups: ['world'], creative: false, servers: ['*'] }]; this.renderDiscordCommands(); },
	dmRoleRemove(i) { const rows = this.dmCollectRoles(); rows.splice(i, 1); this.dcmd.roles = rows; this.renderDiscordCommands(); },

	async saveDiscordCommands(button) {
		const err = document.getElementById('dm-error');
		err.classList.add('hidden');
		const box = document.getElementById('set-discord-commands');
		const servers = {};
		box.querySelectorAll('.dm-row').forEach(row => {
			const key = row.dataset.key, same = row.querySelector('.dm-same');
			if (same && same.value === 'same') { servers[key] = null; return; }
			const own = same ? row.querySelector('.dm-own') : row;
			servers[key] = { enabled: own.querySelector('.dm-enabled').checked, allow_op: own.querySelector('.dm-op').checked,
				commands: [...own.querySelectorAll('.dm-cmd:checked')].map(x => x.value), gamemodes: [...own.querySelectorAll('.dm-mode:checked')].map(x => x.value),
				gamerules: own.querySelector('.dm-rules').value };
		});
		const roles = this.dmCollectRoles().filter(r => r.role || r.groups.length);
		if (Object.values(servers).some(r => r && r.allow_op) && !(this.dcmd.every.allow_op || (this.dcmd.servers || []).some(s => s.row.allow_op))
			&& !await rpConfirm('Allow op from Discord? Operators can do everything in game. Only people you gave Ops (or panel admins) can use it, and each op needs Confirm.')) return;
		button.disabled = true;
		const res = await fetch('/api/settings/discord-commands', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ servers, roles, audit_channel: (document.getElementById('dm-audit').value || '').trim() }) });
		button.disabled = false;
		if (!res.ok) { err.textContent = await this.apiError(res); err.classList.remove('hidden'); return; }
		this.dcmd = await res.json();
		this.renderDiscordCommands();
	},

	// --- 1.28: Whitelist by Discord (core/discordwl.py, the bot's side in core/discordbot_wl.py) ---
	async loadDiscordWhitelist() {
		const box = document.getElementById('set-discord-whitelist');
		if (!box) return;
		const res = await fetch('/api/settings/discord-whitelist');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json(), esc = t => this.escapeHtml(String(t ?? ''));
		this.wl = d;
		this.setBadge('discord-whitelist', d.enabled ? 'On' : 'Off', d.enabled ? 'ok' : 'off');
		this.wlServers = JSON.parse(JSON.stringify(d.servers || {}));
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white';
		const check = 'flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300';
		const grey = 'px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white';
		const guilds = (d.bot && d.bot.guilds) || [];
		const guild = guilds.find(g => g.id === d.guild_used);
		const roles = (guild && guild.roles || []).filter(r => r.name !== '@everyone');
		const roleSelect = (id, value, none) => roles.length
			? `<select id="${id}" class="${field} mt-1"><option value="">${none}</option>${roles.map(r => `<option value="${esc(r.id)}" ${r.id === value ? 'selected' : ''}>${esc(r.name)}</option>`).join('')}</select>`
			: `<input id="${id}" inputmode="numeric" value="${esc(value)}" placeholder="Role ID" class="${field} mt-1 font-mono">`;
		const channelSelect = (id, value) => (d.channels || []).length
			? `<select id="${id}" class="${field} mt-1"><option value="">None</option>${d.channels.map(c => `<option value="${esc(c.id)}" ${c.id === value ? 'selected' : ''}>#${esc(c.name)}</option>`).join('')}</select>`
			: `<input id="${id}" inputmode="numeric" value="${esc(value)}" placeholder="Channel ID" class="${field} mt-1 font-mono">`;
		const roleChecks = (cls, chosen) => roles.length
			? `<div class="flex flex-wrap gap-x-3">${roles.map(r => `<label class="inline-flex items-center gap-1 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" class="${cls}" value="${esc(r.id)}" ${(chosen || []).includes(r.id) ? 'checked' : ''}> ${esc(r.name)}</label>`).join('')}</div>`
			: `<input class="${cls} ${field} font-mono" data-ids="1" value="${esc((chosen || []).join(', '))}" placeholder="Role IDs, separated by commas">`;
		this.wlRoleChecks = roleChecks;
		const invites = {};
		(d.invite_list || []).forEach(i => { invites[i.code] = { ...i, ...(d.invites[i.code] || { trust: 'approval', role: '' }) }; });
		Object.entries(d.invites || {}).forEach(([code, i]) => { if (!invites[code]) invites[code] = { code, gone: true, ...i }; });
		const waiting = (d.accounts || []).filter(a => a.requests.length);
		const serverName = k => k === '*' ? 'the servers' : k.split('/').pop();
		const botNote = !d.bot_on ? 'Set up the bot under <b>Discord</b> above first: it answers the button and <code>/minecraft</code>.'
			: d.bot.state !== 'online' ? `The bot isn't connected (${esc(d.bot.error || d.bot.state)}).`
			: d.bot.warning ? `<b class="text-amber-600 dark:text-amber-400">${esc(d.bot.warning)}</b>` : '';
		box.innerHTML = `
			<p class="text-sm text-gray-700 dark:text-gray-300 mb-3">${d.enabled ? '<span class="text-green-600 dark:text-green-400 font-bold">● On</span>' : 'Off.'} ${d.accounts.length} linked account${d.accounts.length === 1 ? '' : 's'}${d.waiting ? `, <b>${d.waiting} waiting for a moderator</b>` : ''}. ${botNote}</p>
			<details class="rounded border border-gray-200 dark:border-gray-700 p-3 mb-3" ${d.enabled ? '' : 'open'}>
				<summary class="text-sm font-bold text-gray-900 dark:text-white cursor-pointer">How to set it up</summary>
				<ol class="${note} list-decimal ml-5 mt-2 space-y-1">
					<li>Set up the bot under <b>Discord</b> above, in your community's Discord server.</li>
					<li>Recommended: in the <a href="https://discord.com/developers/applications" target="_blank" rel="noopener" class="underline text-theme">Developer Portal</a>, under <b>Bot</b>, turn on <b>Server Members Intent</b>, then tick it below. The panel then hears role changes, joins and leaves at once; without it, it reads linked people's roles every 5 minutes.</li>
					<li>Choose who may play on each server below, tick <b>Turn on Whitelist by Discord</b> and save. Each server it covers gets its whitelist (Bedrock: allowlist) turned on, with its ops and the last week's players added first so nobody you know is locked out.</li>
					<li>Add the bot again with the extra permissions it now needs (see and send messages, Manage Server to tell invites apart, Manage Roles to give roles): ${d.bot_invite ? `<a href="${esc(d.bot_invite)}" target="_blank" rel="noopener" class="underline text-theme">add the bot again ↗</a>` : 'the link appears once the bot is set up'}. In Discord's <b>Roles</b> settings, drag the bot's role above the roles it gives.</li>
					<li>Post the <b>Link your Minecraft name</b> button in a channel new members see.</li>
				</ol>
			</details>
			${guilds.length > 1 ? `<label class="${note} block mb-3">Your community's Discord server<select id="dwl-guild" class="${field} mt-1"><option value="">The one chosen for Sign in with Discord</option>${guilds.map(g => `<option value="${esc(g.id)}" ${g.id === d.guild ? 'selected' : ''}>${esc(g.name)}</option>`).join('')}</select></label>`
				: `<input type="hidden" id="dwl-guild" value="${esc(d.guild)}">`}
			<p class="text-sm font-bold text-gray-900 dark:text-white mt-2 mb-1">Who may play on each server</p>
			<p class="${note} mb-2"><b>Every server</b> is the default for servers without their own row.</p>
			<div id="dwl-servers"></div>
			<p class="text-sm font-bold text-gray-900 dark:text-white mt-4 mb-1">Is a role enough?</p>
			<label class="${check}"><input type="radio" name="dwl-trust" value="roles" ${d.trust !== 'approve' ? 'checked' : ''} class="mt-1"> <span>Yes: the right role lets someone play<br><span class="${note}">For a private community where only friends get in.</span></span></label>
			<label class="${check} mt-2"><input type="radio" name="dwl-trust" value="approve" ${d.trust === 'approve' ? 'checked' : ''} class="mt-1"> <span>No: a moderator approves each new person once (or they came through a trusted invite)<br><span class="${note}">For a public invite, for example on Reddit. After that, roles decide as above.</span></span></label>
			<p class="text-sm font-bold text-gray-900 dark:text-white mt-4 mb-1">Moderators and invites</p>
			<p class="${note} mb-1">Since 1.36 they're set in one place for the whole community: <b>Discord access</b> below, under <b>Applicants</b> (who may Approve, the moderators' channel, what Approve gives) and the <b>invite links</b> (which invite lets people in straight away, and which waits for a moderator). One approval there counts here too.</p>
			<label class="${check} mt-3"><input type="checkbox" id="dwl-intent" ${d.members_intent ? 'checked' : ''} class="mt-1"> <span>Server Members Intent is on in the Developer Portal<br><span class="${note}">Leave this off unless you turned it on there: Discord refuses the bot otherwise.</span></span></label>
			<label class="${check} mt-2"><input type="checkbox" id="dwl-enabled" ${d.enabled ? 'checked' : ''} class="mt-1"> <b>Turn on Whitelist by Discord</b></label>
			<p id="dwl-error" class="hidden text-sm text-red-500 mt-2"></p>
			<button onclick="ServerApp.saveDiscordWhitelist(this)" class="mt-3 px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold">Save whitelist settings</button>
			${d.enabled ? `<p class="text-sm font-bold text-gray-900 dark:text-white mt-5 mb-1">The Link your Minecraft name button</p>
			<div class="flex flex-wrap items-end gap-2"><label class="${note} block flex-1 min-w-[12rem]">Channel${channelSelect('dwl-link-channel', d.link_channel)}</label>
				<button onclick="ServerApp.postWhitelistButton(this)" class="${grey}">Post the button</button></div>
			<p id="dwl-button-note" class="${note} mt-1"></p>` : ''}
			${waiting.length ? `<p class="text-sm font-bold text-gray-900 dark:text-white mt-5 mb-1">Waiting for a moderator</p>
			<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${waiting.map(a => a.requests.map(k => `<div class="flex flex-wrap items-center justify-between gap-2 py-2">
				<span class="text-sm min-w-0 break-words"><b class="text-gray-900 dark:text-white">${esc(a.name)}</b> <span class="${note}">${esc([a.java, a.bedrock].filter(Boolean).join(', '))} · asks to join ${esc(serverName(k))}${a.via ? ' · invite ' + esc(a.via) : ''}</span></span>
				<span class="flex gap-2"><button onclick="ServerApp.whitelistDecide('${esc(a.id)}', '${esc(k)}', true, this)" class="px-3 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold">Approve</button><button onclick="ServerApp.whitelistDecide('${esc(a.id)}', '${esc(k)}', false, this)" class="${grey}">Turn down</button></span>
			</div>`).join('')).join('')}</div>` : ''}
			${d.accounts.length ? `<p class="text-sm font-bold text-gray-900 dark:text-white mt-5 mb-1">Linked accounts</p>
			<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${d.accounts.map(a => `<div class="py-2">
				<div class="flex flex-wrap items-center justify-between gap-2">
				<span class="text-sm min-w-0 break-words"><b class="text-gray-900 dark:text-white">${esc(a.name)}</b> <span class="${note}">${esc([a.java && 'Java ' + a.java, a.bedrock && 'Bedrock ' + a.bedrock].filter(Boolean).join(' · '))}${a.member ? '' : ' · <b class="text-red-500">left the Discord server</b>'}${d.trust === 'approve' ? (a.approved ? ` · approved${a.approved_by ? ' by ' + esc(a.approved_by) : ''}` : ' · not approved') : ''} · on ${a.servers.length ? esc(a.servers.map(serverName).join(', ')) : 'no server'}</span></span>
				<span class="flex flex-wrap gap-2">${d.trust === 'approve' ? `<button onclick="ServerApp.whitelistAccount('${esc(a.id)}', { approved: ${!a.approved} }, this)" class="${grey}">${a.approved ? 'Un-approve' : 'Approve'}</button>` : ''}
					<button onclick="ServerApp.whitelistAccount('${esc(a.id)}', { forget: true }, this)" class="${grey}">Forget</button></span></div>
				<details class="mt-1"><summary class="${note} cursor-pointer">Exceptions for this person</summary>
					<div class="flex flex-wrap gap-2 mt-1">${this.wlServerList().map(s => `<label class="${note} inline-flex items-center gap-1">${esc(s.label)} <select class="dwl-exc-${esc(a.id)} ${field} w-auto" data-key="${esc(s.key)}"><option value="">As the rules say</option><option value="allow" ${a.exceptions[s.key] === 'allow' ? 'selected' : ''}>Always allow</option><option value="deny" ${a.exceptions[s.key] === 'deny' ? 'selected' : ''}>Keep off</option></select></label>`).join('')}
					<button onclick="ServerApp.whitelistExceptions('${esc(a.id)}', this)" class="${grey}">Save exceptions</button></div>
				</details>
			</div>`).join('')}</div>` : ''}`;
		this.renderWhitelistServers();
	},

	wlServerList() {
		return (this.servers || []).map(s => ({ key: s.node ? `${s.node}/${s.name}` : s.name,
			label: s.node ? `${s.name} (${s.nodeName || s.node})` : s.name }));
	},

	renderWhitelistServers() {
		const box = document.getElementById('dwl-servers');
		if (!box) return;
		const esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white';
		const labels = (this.wl && this.wl.mode_labels) || {};
		const rows = [{ key: '*', label: 'Every server' }, ...this.wlServerList()];
		box.innerHTML = rows.map(s => {
			const r = this.wlServers[s.key] || { mode: s.key === '*' ? 'off' : '', roles: [], skip: [] };
			const opts = (s.key === '*' ? [] : [['', 'Same as every server']]).concat(Object.entries(labels));
			return `<div class="rounded border border-gray-200 dark:border-gray-700 p-2 mb-2" data-key="${esc(s.key)}">
				<div class="flex flex-wrap items-center justify-between gap-2"><b class="text-sm text-gray-900 dark:text-white break-words">${esc(s.label)}</b>
				<select class="dwl-mode ${field}" onchange="ServerApp.whitelistMode('${esc(s.key)}', this.value)">${opts.map(([v, l]) => `<option value="${v}" ${(r.mode || '') === v ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select></div>
				${r.mode === 'roles' ? `<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">People with any of these roles</p>${this.wlRoleChecks('dwl-roles', r.roles)}` : ''}
				${r.mode === 'approval' ? `<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">These roles skip approval (optional)</p>${this.wlRoleChecks('dwl-skip', r.skip)}` : ''}
			</div>`;
		}).join('');
	},

	wlPicked(scope, cls) {
		const els = [...scope.querySelectorAll(`.${cls}`)];
		if (els.length === 1 && els[0].dataset.ids) return els[0].value.split(/[\s,]+/).filter(Boolean);
		return els.filter(b => b.checked).map(b => b.value);
	},

	whitelistSyncServers() {
		document.querySelectorAll('#dwl-servers [data-key]').forEach(div => {
			const r = this.wlServers[div.dataset.key];
			if (!r) return;
			if (r.mode === 'roles') r.roles = this.wlPicked(div, 'dwl-roles');
			if (r.mode === 'approval') r.skip = this.wlPicked(div, 'dwl-skip');
		});
	},

	whitelistMode(key, mode) {
		this.whitelistSyncServers();
		if (!mode) delete this.wlServers[key];
		else this.wlServers[key] = { roles: [], skip: [], ...(this.wlServers[key] || {}), mode };
		this.renderWhitelistServers();
	},

	async saveDiscordWhitelist(button) {
		const err = document.getElementById('dwl-error');
		err.classList.add('hidden');
		this.whitelistSyncServers();
		const servers = this.wlServers;
		const v = id => (document.getElementById(id) || { value: '' }).value.trim();
		const box = document.getElementById('set-discord-whitelist');
		const body = { enabled: document.getElementById('dwl-enabled').checked, guild: v('dwl-guild'),
			trust: (document.querySelector('input[name="dwl-trust"]:checked') || {}).value || 'roles',
			members_intent: document.getElementById('dwl-intent').checked, servers };
		button.disabled = true;
		const res = await fetch('/api/settings/discord-whitelist', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		button.disabled = false;
		if (!res.ok) { err.textContent = await this.apiError(res); err.classList.remove('hidden'); return; }
		await this.loadDiscordSettings();
		this.loadDiscordWhitelist();
	},

	async postWhitelistButton(button) {
		const channel = (document.getElementById('dwl-link-channel').value || '').trim();
		const out = document.getElementById('dwl-button-note');
		button.disabled = true;
		const res = await fetch('/api/settings/discord-whitelist/link-button', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ channel }) });
		button.disabled = false;
		out.textContent = res.ok ? 'Posted. Pin it so new members find it.' : await this.apiError(res);
	},

	async whitelistDecide(id, server, approve, button) {
		button.disabled = true;
		const res = await fetch(`/api/settings/discord-whitelist/accounts/${encodeURIComponent(id)}/decide`, { method: 'POST',
			headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ server, approve }) });
		button.disabled = false;
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.loadDiscordWhitelist();
	},

	async whitelistAccount(id, change, button) {
		if (change.forget && !await rpConfirm('Forget this person\'s linked names? The panel takes them off the whitelists it added them to. They can link again in Discord.')) return;
		button.disabled = true;
		const res = await fetch(`/api/settings/discord-whitelist/accounts/${encodeURIComponent(id)}`, { method: 'PUT',
			headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(change) });
		button.disabled = false;
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.loadDiscordWhitelist();
	},

	whitelistExceptions(id, button) {
		const exceptions = {};
		document.querySelectorAll(`.dwl-exc-${CSS.escape(id)}`).forEach(s => { if (s.value) exceptions[s.dataset.key] = s.value; });
		this.whitelistAccount(id, { exceptions }, button);
	},

	async loadSetupSettings() {
		try {
			const r = await fetch('/api/settings/setup');
			if (r.ok) this.setupData = await r.json();
		} catch (e) { return; }
		const el = document.getElementById('set-setup-guide');
		if (el) el.outerHTML = this.setupSettingsRow();
	},

	async loadNotificationSettings() {
		const box = document.getElementById('set-notifications');
		if (!box) return;
		const res = await fetch('/api/settings/notifications');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = await res.json();
		this.setBadge('notifications', d.configured ? 'On' : 'Off', d.configured ? 'ok' : 'off');
		const esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const small = 'text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white px-3 py-1.5 rounded font-bold transition';
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const checks = Object.entries(d.event_names).map(([id, label]) => `
			<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300">
				<input type="checkbox" name="notify-event" value="${esc(id)}" ${d.events.includes(id) ? 'checked' : ''}> ${esc(label)}
			</label>`).join('');
		box.innerHTML = `
			<p class="text-sm mb-2 text-gray-700 dark:text-gray-300">${d.configured
				? `Webhook: <span class="font-mono">${esc(d.url_hint)}</span> (${d.kind === 'discord' ? 'Discord' : 'JSON'})`
				: 'No webhook set.'}</p>
			<input id="notify-url" type="password" autocomplete="off" placeholder="${d.configured ? 'Paste a new URL to replace it' : 'https://discord.com/api/webhooks/…'}" class="${field} mb-1">
			${this.setHint('In Discord: channel settings → Integrations → Webhooks → New Webhook → Copy Webhook URL. Anyone with the URL can post in the channel, so the panel never shows it again.', 'Where to find a Discord webhook URL', 'mb-3')}
			<p class="text-sm font-bold text-gray-900 dark:text-white mb-1">Send a message when</p>
			<div class="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-3">${checks}</div>
			<p id="notify-msg" class="hidden text-sm mb-2"></p>
			<div class="flex flex-wrap gap-2">
				<button onclick="ServerApp.saveNotifications()" class="${small}">Save notifications</button>
				${d.configured ? `<button onclick="ServerApp.testNotifications(this)" class="${small}">Send a test</button>
				<button onclick="ServerApp.saveNotifications(true)" class="${small}">Remove webhook</button>` : ''}
			</div>`;
	},

	notifyMessage(text, ok) {
		const el = document.getElementById('notify-msg');
		el.innerText = text;
		el.className = `text-sm mb-2 ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'}`;
	},

	async saveNotifications(clear = false) {
		const url = document.getElementById('notify-url').value.trim();
		const events = [...document.querySelectorAll('input[name="notify-event"]:checked')].map(e => e.value);
		const res = await fetch('/api/settings/notifications', {
			method: 'PUT', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(clear ? { clear: true } : { url: url || null, events })
		});
		if (!res.ok) return this.notifyMessage(await this.apiError(res), false);
		await this.loadNotificationSettings();
		this.notifyMessage(clear ? 'Webhook removed.' : 'Saved.', true);
	},

	async testNotifications(button) {
		button.disabled = true;
		const res = await fetch('/api/settings/notifications/test', { method: 'POST' });
		button.disabled = false;
		this.notifyMessage(res.ok ? 'Test message sent. Check your channel.' : await this.apiError(res), res.ok);
	},

	// Show only the fields that apply to the chosen options
	updateSettingsForm() {
		const mode = (document.querySelector('input[name="https_mode"]:checked') || {}).value;
		const login = (document.querySelector('input[name="login_mode"]:checked') || {}).value;
		document.getElementById('set-https-port-wrap').classList.toggle('hidden', mode === 'off');
		document.getElementById('set-redirect-note').classList.toggle('hidden', mode === 'off');
		document.getElementById('set-custom-cert').classList.toggle('hidden', mode !== 'custom');
		document.getElementById('set-self-signed-info').classList.toggle('hidden', mode !== 'self_signed');
		document.getElementById('set-trusted').classList.toggle('hidden', login !== 'trusted_networks');
	},

	// --- 1.23.2: Panel Settings → Remove RedstonePanel. Back up, choose what happens to every game
	// server (stop and keep files / keep running / delete), then remove the panel. ---
	async openUninstall(message, ok) {
		const overlay = document.getElementById('settings-overlay');
		const box = document.getElementById('settings-content');
		overlay.classList.remove('hidden');
		if (!message) box.innerHTML = '<p class="text-gray-500">Loading…</p>';
		const res = await fetch('/api/uninstall');
		if (!res.ok) { box.innerHTML = `<p class="text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = this.uninstallData = await res.json();
		const esc = t => this.escapeHtml(String(t ?? ''));
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const boot = d.windows ? 'starts with Windows' : 'starts at boot';
		const options = [['stop', 'Stop it, keep its files (recommended)'], ...(d.keep_possible ? [['keep', 'Keep it running without the panel']] : []), ['delete', 'Delete it completely']];
		const kept = new Set((d.plan && d.plan.keep) || []);
		const rows = d.servers.map(s => {
			const state = [s.running ? '<span class="text-green-600 dark:text-green-400 font-bold">running</span>' : 'stopped', s.enabled ? boot : ''].filter(Boolean).join(', ');
			const fresh = s.last_backup && (Date.now() / 1000 - s.last_backup) < d.recent_backup_hours * 3600;
			return `<div class="py-2 border-t border-gray-100 dark:border-gray-700 flex flex-col sm:flex-row sm:items-center gap-2">
				<div class="min-w-0 flex-1 text-sm text-gray-900 dark:text-gray-200">
					<b>${esc(s.name)}</b> <span class="${note}">${esc(s.edition || '')}${s.run_as && s.run_as !== 'service' ? ` · ${this.containerLabel(s).toLowerCase()}` : ''} · port ${esc(s.port || '?')} · ${state}</span><br>
					<span class="${note}">Last backup: ${s.last_backup ? esc(this.fmtWhen(s.last_backup)) : '<span class="text-red-500">never</span>'}${fresh ? ' ✓' : ''}</span>
				</div>
				<select data-uninstall="${esc(s.name)}" onchange="ServerApp.uninstallChoiceChanged()" aria-label="What happens to ${esc(s.name)}" class="${field} sm:w-72">
					${options.map(([v, label]) => `<option value="${v}" ${(kept.has(s.name) ? 'keep' : 'stop') === v ? 'selected' : ''}>${label}</option>`).join('')}
				</select>
			</div>`;
		}).join('');
		const done = d.servers.length === 0;
		box.innerHTML = `
			<div class="flex justify-between items-start mb-4">
				<div>
					<button onclick="ServerApp.openPanelSettings('remove')" class="${note} underline mb-1">← Panel Settings</button>
					<h3 class="text-xl font-bold text-gray-900 dark:text-white">Remove RedstonePanel</h3>
				</div>
				<button onclick="ServerApp.closePanelSettings()" class="text-gray-500 hover:text-gray-900 dark:hover:text-white text-xl leading-none" aria-label="Close">✕</button>
			</div>
			<div class="text-sm p-3 mb-4 rounded border border-red-300 dark:border-red-700 bg-red-50 dark:bg-red-900/30 text-red-800 dark:text-red-200">
				<b>Uninstalling the panel while game servers are running or ${d.windows ? 'start with Windows' : 'start at boot'} ${d.windows ? 'stops them and leaves their files with nothing to run them' : 'leaves them on this machine with nothing to manage them'}.</b>
				${d.windows ? '' : 'They keep starting at boot and holding their ports, with no backups, restarts or updates, until someone stops them by hand.'}
				Choose what happens to each one first. Uninstalling never deletes a world on its own.
			</div>
			${message ? `<p class="text-sm mb-3 ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'}">${esc(message)}</p>` : ''}

			<h4 class="font-bold text-gray-900 dark:text-white mb-1">1. Back up every server</h4>
			${done ? `<p class="${note} mb-4">There are no game servers on this machine.</p>` : `
			<p class="${note} mb-2">Backups stay in <span class="font-mono">${esc(d.backup_root)}</span> after the panel is gone, and in your backup storage if you use one.</p>
			<button id="uninstall-backup" onclick="ServerApp.uninstallBackupAll(this)" class="mb-1 px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold text-sm disabled:opacity-50">Back up every server now</button>
			<p id="uninstall-backup-msg" class="${note} mb-4"></p>`}

			<h4 class="font-bold text-gray-900 dark:text-white mb-1">2. Choose what happens to each server</h4>
			${done ? `<p class="${note} mb-4">Nothing to choose.</p>` : `
			<ul class="${note} mb-2 list-disc pl-5 space-y-1">
				<li><b>Stop it, keep its files</b>: its service is ${d.windows ? 'removed' : 'stopped, turned off and removed'}; the world and settings stay in its folder. Install the panel again and bring it back from <b>New server → Removed servers</b>.</li>
				${d.keep_possible ? `<li><b>Keep it running without the panel</b>: it stays an ordinary service that ${boot} and holds its ports. Nothing backs it up, restarts it or updates it. Stop it later with <span class="font-mono">sudo systemctl disable --now minecraft-NAME</span>.</li>` : ''}
				<li><b>Delete it completely</b>: its service and folder go. Needs a backup from the last ${esc(d.recent_backup_hours)} hours; its backups stay unless you tick the box below.</li>
			</ul>
			${d.servers.length > 1 ? `<label class="${note} block mb-1">For all of them: <select onchange="ServerApp.uninstallChooseAll(this.value)" class="${field} mt-1"><option value="">Choose for each</option>${options.map(([v, label]) => `<option value="${v}">${label}</option>`).join('')}</select></label>` : ''}
			<div class="mb-2">${rows}</div>
			<div id="uninstall-delete" class="hidden mb-2 p-3 rounded border border-red-300 dark:border-red-700">
				<label class="${note} block mb-2">Type <b>DELETE</b> to delete the servers marked "Delete it completely"<br><input id="uninstall-confirm" autocomplete="off" spellcheck="false" class="${field} mt-1 font-mono w-40"></label>
				<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300"><input type="checkbox" id="uninstall-delete-backups"> Delete their backups too</label>
			</div>
			<p id="uninstall-apply-msg" class="hidden text-sm text-red-500 mb-2"></p>
			<button onclick="ServerApp.uninstallApply(this)" class="mb-4 px-4 py-2 rounded text-sm font-bold text-white bg-red-600 hover:bg-red-700 disabled:opacity-50">Carry out these choices</button>`}

			<h4 class="font-bold text-gray-900 dark:text-white mb-1">3. Remove the panel</h4>
			${d.left_behind.length && !done ? `<p class="text-sm text-yellow-700 dark:text-yellow-300 mb-2">Still running or set to start: ${d.left_behind.map(esc).join(', ')}. Carry out your choices above first.</p>` : ''}
			${d.windows
				? `<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">Then remove it in Windows: <b>${esc(d.command)}</b>. The servers' folders, worlds and backups stay; installing the panel again brings back the ones you stopped.</p>`
				: `<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">From a terminal: <span class="font-mono">${esc(d.command)}</span> (keeps the panel's accounts and settings) or <span class="font-mono">${esc(d.purge_command)}</span> (deletes them too). Either way, worlds and backups stay.</p>
				${d.can_run ? `<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 mb-2"><input type="checkbox" id="uninstall-purge"> Also delete the panel's accounts and settings</label>
				<button id="uninstall-run" onclick="ServerApp.uninstallRun(this)" class="px-4 py-2 rounded text-sm font-bold text-white bg-red-600 hover:bg-red-700 disabled:opacity-50">Uninstall now</button>` : ''}`}
			${d.plan && d.plan.keep && d.plan.keep.length ? `<p class="${note} mt-3">You chose to keep ${d.plan.keep.map(esc).join(', ')} running. <button onclick="ServerApp.uninstallCancel()" class="underline">Not removing the panel after all</button></p>` : ''}`;
		this.uninstallChoiceChanged();
	},

	uninstallChoices() {
		const out = {};
		document.querySelectorAll('select[data-uninstall]').forEach(el => { out[el.dataset.uninstall] = el.value; });
		return out;
	},

	uninstallChooseAll(value) {
		if (!value) return;
		document.querySelectorAll('select[data-uninstall]').forEach(el => { el.value = value; });
		this.uninstallChoiceChanged();
	},

	uninstallChoiceChanged() {
		const del = Object.values(this.uninstallChoices()).includes('delete');
		const box = document.getElementById('uninstall-delete');
		if (box) box.classList.toggle('hidden', !del);
	},

	async uninstallBackupAll(button) {
		button.disabled = true;
		const msg = document.getElementById('uninstall-backup-msg');
		const names = ((this.uninstallData || {}).servers || []).map(s => s.name);
		const failed = [];
		for (const [i, name] of names.entries()) {
			msg.textContent = `Backing up ${name} (${i + 1} of ${names.length})…`;
			const r = await fetch(`/api/servers/${encodeURIComponent(name)}/backups`, { method: 'POST' });
			if (!r.ok) failed.push(`${name}: ${await this.apiError(r)}`);
		}
		this.openUninstall(failed.length ? `Some backups failed. ${failed.join(' ')}` : `Backed up ${names.length} server${names.length === 1 ? '' : 's'}.`, !failed.length);
	},

	async uninstallApply(button) {
		button.disabled = true;
		const msg = document.getElementById('uninstall-apply-msg');
		const confirmEl = document.getElementById('uninstall-confirm'), backupsEl = document.getElementById('uninstall-delete-backups');
		const res = await fetch('/api/uninstall/apply', { method: 'POST', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ choices: this.uninstallChoices(), confirm: confirmEl ? confirmEl.value : '', delete_backups: !!(backupsEl && backupsEl.checked) }) });
		if (!res.ok) { msg.textContent = await this.apiError(res); msg.classList.remove('hidden'); button.disabled = false; return; }
		const d = await res.json();
		const parts = [['stopped', 'Stopped, files kept'], ['kept', 'Left running'], ['deleted', 'Deleted']].filter(([k]) => d[k].length).map(([k, l]) => `${l}: ${d[k].join(', ')}.`);
		this.loadServers && this.loadServers();
		this.openUninstall(parts.join(' ') + ' Now remove the panel (step 3).', true);
	},

	async uninstallRun(button) {
		if (button.dataset.sure !== '1') { button.dataset.sure = '1'; button.textContent = 'Click again to remove the panel'; return; }
		button.disabled = true;
		const purge = !!(document.getElementById('uninstall-purge') || {}).checked;
		const res = await fetch('/api/uninstall/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ purge }) });
		if (!res.ok) return this.openUninstall(await this.apiError(res), false);
		document.getElementById('settings-content').innerHTML = `
			<h3 class="text-xl font-bold text-gray-900 dark:text-white mb-2">Removing RedstonePanel</h3>
			<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">The panel is being removed and will stop answering in a moment. Worlds and backups stay on this machine (backups in <span class="font-mono">${this.escapeHtml((this.uninstallData || {}).backup_root || '')}</span>).</p>
			<p class="text-xs text-gray-500 dark:text-gray-400">To use it again, install the package again: your stopped servers are under New server → Removed servers${purge ? '' : ', and your accounts and settings are still there'}.</p>`;
	},

	async uninstallCancel() {
		await fetch('/api/uninstall/plan', { method: 'DELETE' });
		this.openUninstall('Nothing will be left running on purpose. Your servers carry on as before.', true);
	},

	closePanelSettings() {
		document.getElementById('settings-overlay').classList.add('hidden');
	},

	async savePanelSettings() {
		const val = id => document.getElementById(id).value;
		const lines = id => val(id).split(/[\s,]+/).map(x => x.trim()).filter(Boolean);
		const body = {
			https_mode: document.querySelector('input[name="https_mode"]:checked').value,
			http_port: Number(val('set-http-port')),
			https_port: Number(val('set-https-port')),
			cert_file: val('set-cert-file'),
			key_file: val('set-key-file'),
			login_mode: document.querySelector('input[name="login_mode"]:checked').value,
			require_2fa_admins: document.getElementById('set-require-2fa').checked,
			start_menu_sign_in: document.getElementById('set-start-menu') ? document.getElementById('set-start-menu').checked : true,
			trusted_networks: lines('set-trusted-networks'),
			extra_hosts: lines('set-extra-hosts'),
			panel_name: val('set-panel-name'),
		};
		const err = document.getElementById('set-error');
		const btn = document.getElementById('set-save');
		err.classList.add('hidden');
		btn.disabled = true;
		btn.innerText = 'Saving...';
		const res = await fetch('/api/settings', {
			method: 'PUT',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(body)
		});
		if (!res.ok) {
			err.innerText = await this.apiError(res);
			err.classList.remove('hidden');
			btn.disabled = false;
			btn.innerText = 'Save';
			return;
		}
		const data = await res.json();
		this.showPanelName(data.name);
		if (!data.restart) {
			this.closePanelSettings();
			alert('Settings saved.');
			return;
		}
		this.showRestarting(data.url, body.https_mode === 'self_signed'
			? 'Your browser will warn about the self-signed certificate; that is expected.' : '');
	},

	// The panel restarts on its new address; give it a moment, then go there
	showRestarting(url, note) {
		const target = `${url}/static/index.html`;
		document.getElementById('settings-overlay').classList.remove('hidden');
		document.getElementById('settings-content').innerHTML = `
			<h3 class="text-xl font-bold mb-2 text-gray-900 dark:text-white">Restarting the panel...</h3>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-2">New address: <a class="underline text-theme font-mono" href="${this.escapeHtml(target)}">${this.escapeHtml(url)}</a></p>
			<p class="text-sm text-gray-500 dark:text-gray-400">You'll be taken there in a few seconds. ${this.escapeHtml(note || '')} Sign in again if asked.</p>`;
		setTimeout(() => window.location.assign(target), 4000);
	},

	// --- Dashboard (no server selected): this machine, its game servers and supporting services ---
	dashTimer: null,
	dashData: null,
	dashHosts: null,
	setupData: null,

	async showDashboard() {
		if (this.fileEditor && this.fileEditor.dirty
			&& !await rpConfirm('Discard your unsaved changes to ' + this.fileEditor.path + '?')) return;
		this.fileEditor = null;
		this.activeServer = null;
		this.renderSidebar();
		this.closeCluster();
		document.getElementById('workspace').classList.add('hidden');
		document.getElementById('dashboard').classList.remove('hidden');
		this.setMobileTitle('📊 Dashboard', this.panelName);
		this.loadDashboard();
		clearInterval(this.dashTimer);
		this.dashTimer = setInterval(() => { if (!document.hidden) this.loadDashboard(); }, 10000);
	},

	hideDashboard() {
		this.closePorts();
		clearInterval(this.dashTimer);
		this.dashTimer = null;
		document.getElementById('dashboard').classList.add('hidden');
	},

	async loadDashboard() {
		const body = document.getElementById('dash-body');
		try {
			const res = await fetch('/api/host');
			if (!res.ok) throw new Error(await this.apiError(res));
			this.dashData = await res.json();
		} catch (e) {
			if (!this.dashData) body.innerHTML = this.loadFailed('the dashboard', e, 'loadDashboard');
			return;
		}
		this.resumePanelUpdate();
		// 1.24.1: these four ask at the same time, and the cluster's hosts (the slowest, since
		// each member answers for itself) are drawn when they come, not before anything else
		const shown = () => { if (!document.getElementById('dashboard').classList.contains('hidden')) this.renderDashboard(); };
		const cl = this.dashData.services.cluster;
		const hosts = (async () => {
			if (!(cl && cl.role === 'master')) { this.dashHosts = null; return; }
			try {
				const r = await fetch('/api/cluster/hosts');
				this.dashHosts = r.ok ? await r.json() : null;
			} catch (e) { /* keep the last answer */ }
		})();
		await Promise.all([
			(async () => {
				if (!(this.isAdmin() && !this.dashData.redacted)) { this.setupData = null; return; }
				try {
					const r = await fetch('/api/settings/setup');
					this.setupData = r.ok ? await r.json() : null;
				} catch (e) { /* keep the last answer */ }
			})(),
			(async () => {
				if (!this.isAdmin()) { this.terminalInfo = null; return; }
				try {
					const r = await fetch('/api/terminal');
					this.terminalInfo = r.ok ? await r.json() : null;
				} catch (e) { /* keep the last answer */ }
			})(),
			this.loadHostHistory(),
		]);
		shown();
		await hosts;
		if (cl && cl.role === 'master') shown();
	},

	// --- 1.21.10: the terminal (static/js/terminal.js). Admins only, on a Linux machine, when on. ---
	openTerminal(nodeId, nodeName) {
		const t = this.terminalInfo || {};
		const name = nodeName || (this.dashData && this.dashData.host && (this.dashData.host.name || this.dashData.host.hostname));
		RPTerminal.start({ node: nodeId || '', name, idleMinutes: t.idle_minutes });
	},

	// 1.25: a master admin opens a node's own panel signed in (the node allows it unless its admin
	// turned it off under Panel Settings > Cluster)
	canSignInToNode(n) {
		return !!(this.isAdmin() && n.state === 'ok' && (n.cluster_api || 1) >= 10 && n.master_sign_in);
	},

	async openNodeSignedIn(nodeId, button) {
		const win = window.open('', '_blank');          // now, while the click still counts (pop-up blockers)
		button.disabled = true;
		const res = await fetch(`/api/cluster/nodes/${encodeURIComponent(nodeId)}/sign-in`, { method: 'POST' });
		button.disabled = false;
		if (!res.ok) {
			const msg = await this.apiError(res);
			if (win) win.close();
			alert(`Couldn't open it signed in: ${msg}`);
			return;
		}
		const { url } = await res.json();
		if (win) { win.opener = null; win.location.href = url; } else window.location.href = url;
	},

	canOpenNodeTerminal(n) {
		const t = n.local ? (this.terminalInfo && this.terminalInfo.available)
			: n.terminal && n.terminal.supported && n.terminal.enabled && n.terminal.from_master;
		return !!(this.isAdmin() && n.state === 'ok' && t && (n.local || (n.cluster_api || 1) >= 8)
			&& this.terminalInfo && this.terminalInfo.secure);
	},

	// Formatting helpers
	fmtBytes(n) {
		if (n === null || n === undefined) return '—';
		const units = ['B', 'KB', 'MB', 'GB', 'TB'];
		let i = 0;
		while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
		return (i === 0 ? n : n.toFixed(n >= 100 ? 0 : 1)) + ' ' + units[i];
	},
	fmtRate(n) { return n === null || n === undefined ? '—' : this.fmtBytes(n) + '/s'; },
	fmtDuration(s) {
		if (s === null || s === undefined) return '—';
		s = Math.floor(s);
		const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
		if (d) return `${d} d ${h} h`;
		if (h) return `${h} h ${m} min`;
		return m ? `${m} min` : `${s} s`;
	},
	fmtWhen(t) {
		if (!t) return '—';
		const diff = t - Date.now() / 1000;
		if (Math.abs(diff) > 7 * 86400) return (diff >= 0 ? 'on ' : 'since ') + new Date(t * 1000).toLocaleDateString();
		const rel = this.fmtDuration(Math.abs(diff));
		return diff >= 0 ? `in ${rel}` : `${rel} ago`;
	},
	fmtPct(p) { return p === null || p === undefined ? '—' : `${Math.round(p)}%`; },
	barColor(p) { return p >= 90 ? 'rp-level rp-level-high' : p >= 75 ? 'rp-level rp-level-warn' : 'rp-level rp-level-ok'; },
	bar(p) {
		const w = Math.max(0, Math.min(100, p || 0));
		return `<div class="w-full h-2 rounded bg-gray-200 dark:bg-gray-700"><div class="h-2 rounded ${this.barColor(w)}" style="width:${w}%"></div></div>`;
	},

	openServerByName(name, tab) {
		const srv = this.servers.find(s => s.name === name);
		if (!srv) return;
		this.openWorkspace(srv);
		if (tab === 'access') {
			this.switchTab('properties');
			this.switchConfigSubTab('access');
		} else if (tab) this.switchTab(tab);
	},

	renderDashboard() {
		const d = this.dashData, esc = t => this.escapeHtml(t === null || t === undefined ? '' : t);
		const card = 'bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 shadow';
		const h3 = 'font-bold text-gray-900 dark:text-white';
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const row = (k, v) => `<div class="flex justify-between gap-3 py-1 border-t border-gray-100 dark:border-gray-700 first:border-t-0"><span class="text-gray-500 dark:text-gray-400">${k}</span><span class="text-right text-gray-900 dark:text-gray-200 min-w-0 break-words">${v}</span></div>`;
		const svc = d.services || {};
		const hostLine = [d.host.os, d.host.uptime ? `up ${this.fmtDuration(d.host.uptime)}` : null].filter(Boolean).join(' · ');
		document.getElementById('dash-title').innerText = d.host.name || d.host.hostname;
		document.getElementById('btn-terminal').classList.toggle('hidden', !(this.terminalInfo && this.terminalInfo.available));
		document.getElementById('dash-subtitle').innerText = `${hostLine}${hostLine ? ' · ' : ''}refreshes every 10 seconds`;

		// Needs attention
		const icon = { error: '⛔', warn: '⚠️', info: 'ℹ️' };
		const tone = { error: 'border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-900/30',
			warn: 'border-yellow-300 dark:border-yellow-800 bg-yellow-50 dark:bg-yellow-900/30',
			info: 'border-blue-300 dark:border-blue-800 bg-blue-50 dark:bg-blue-900/30' };
		const nodeIssues = (this.dashHosts ? this.dashHosts.nodes : []).filter(n => !n.local && n.state !== 'ok')
			.map(n => ({ level: 'warn', text: `Cluster node ${n.name}: ${this.clusterStates[n.state] || n.state}` }));
		const attention = (d.attention || []).concat(nodeIssues);
		const attentionHtml = attention.length ? `
			<section class="${card} p-4">
				<h3 class="${h3} mb-2">Needs attention</h3>
				<div class="space-y-2">${attention.map(a => {
					const tab = a.where === 'backups' ? 'backups' : a.where === 'access' ? 'access' : '';
					const link = (a.server ? ` <button onclick="ServerApp.openServerByName(${this.jsArg(a.server)}, ${this.jsArg(tab)})" class="underline text-theme whitespace-nowrap">Open ${esc(a.server)}</button>`
						: a.where === 'update' && this.isAdmin() ? ` <button onclick="ServerApp.startPanelUpdate()" class="underline text-theme whitespace-nowrap">Update now</button>` : '')
						+ (a.where === 'ports' && this.isAdmin() ? ` <button onclick="ServerApp.openPorts()" class="underline text-theme whitespace-nowrap">Port check</button>` : '')
						+ (a.where === 'tunnel' && this.isAdmin() ? ` <button onclick="ServerApp.openPanelSettings('tunnel')" class="underline text-theme whitespace-nowrap">Cloudflare Tunnel</button>` : '');
					return `<div class="text-sm p-2 rounded border ${tone[a.level] || tone.warn} text-gray-900 dark:text-gray-100">${icon[a.level] || '⚠️'} ${esc(a.text)}${link}</div>`;
				}).join('')}</div>
			</section>` : `
			<section class="${card} p-4 text-sm text-gray-700 dark:text-gray-300">✅ Nothing needs attention.</section>`;

		// Tiles
		const servers = d.servers || [];
		const srvDisk = (d.disks || []).find(x => x.holds.includes('Game servers')) || (d.disks || [])[0];
		const net = d.network || [];
		const rx = net.reduce((a, n) => a + n.rx, 0), tx = net.reduce((a, n) => a + n.tx, 0);
		const m = d.memory;
		const tile = (title, big, barP, lines) => `
			<div class="${card} p-4">
				<p class="${note} uppercase tracking-wider font-bold">${title}</p>
				<p class="text-2xl font-bold text-gray-900 dark:text-white my-1">${big}</p>
				${barP === null ? '' : this.bar(barP)}
				<p class="${note} mt-2">${lines}</p>
			</div>`;
		const tiles = `
			<section class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
				${tile('CPU', this.fmtPct(d.cpu.percent), d.cpu.percent, `${d.cpu.cores || '?'} cores · load ${d.cpu.load ? d.cpu.load.join(' ') : '—'}${d.cpu.model ? `<br>${esc(d.cpu.model)}` : ''}`)}
				${tile('Memory', `${this.fmtBytes(m.used)} <span class="text-sm font-normal text-gray-500">of ${this.fmtBytes(m.total)}</span>`, m.percent,
					`${this.fmtBytes(m.available)} available · swap ${m.swap_total ? `${this.fmtBytes(m.swap_used)} of ${this.fmtBytes(m.swap_total)}` : 'none'}`)}
				${srvDisk ? tile('Disk', `${this.fmtBytes(srvDisk.free)} <span class="text-sm font-normal text-gray-500">free</span>`, srvDisk.percent,
					`${this.fmtPct(srvDisk.percent)} of ${this.fmtBytes(srvDisk.total)} used on ${esc(srvDisk.mount)}`) : ''}
				${tile('Game servers', `${servers.filter(s => s.status === 'online').length} <span class="text-sm font-normal text-gray-500">of ${servers.length} online</span>`, null,
					`${servers.reduce((a, s) => a + (s.players || 0), 0)} players online (Java, over RCON) · network ↓ ${this.fmtRate(rx)} ↑ ${this.fmtRate(tx)}`)}
			</section>`;

		// Game servers
		const th = 'text-left font-bold px-3 py-2 whitespace-nowrap';
		const td = 'px-3 py-2 whitespace-nowrap';
		const serverRows = servers.map(s => {
			const crash = s.crash_loop;
			const dot = s.status === 'online' ? 'rp-lamp-on' : crash || s.state === 'failed' ? 'text-red-500' : s.sleeping ? 'text-blue-600 dark:text-blue-400' : 'text-gray-400';
			const stateText = crash ? 'crash loop' : s.state === 'failed' ? 'failed' : s.sleeping && s.status !== 'online' ? 'asleep' : s.status;
			const lb = s.last_backup;
			const backupNote = lb ? (lb.ok ? `last ${this.fmtWhen(lb.at)}` : '<span class="text-red-500">last failed</span>') : 'none yet';
			return `
				<tr class="border-t border-gray-100 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700/50 cursor-pointer" onclick="ServerApp.openServerByName(${this.jsArg(s.name)})">
					<td class="${td}"><span class="${dot}">●</span> <b class="text-gray-900 dark:text-white">${esc(s.name)}</b><div class="${note}">${esc(s.edition)} ${esc(s.version || '')} · port ${esc(s.port)}${this.updateBadge(s)}</div></td>
					<td class="${td}" data-label="State">${esc(stateText)}<span class="${note} md:block">${s.uptime !== null ? ' up ' + this.fmtDuration(s.uptime) : ''}</span></td>
					<td class="${td}" data-label="CPU">${this.fmtPct(s.cpu_percent)}</td>
					<td class="${td}" data-label="Memory">${this.fmtBytes(s.memory)}<span class="${note} md:block">${s.heap && s.heap !== 'N/A' ? ' max heap ' + esc(s.heap) : ''}</span></td>
					<td class="${td}" data-label="Players">${s.players !== null ? `${s.players} / ${s.max_players}` : '—'}</td>
					<td class="${td}" data-label="TPS">${s.tps !== null && s.tps !== undefined ? `<span class="${this.tpsState(s.tps).cls}">${this.tpsState(s.tps).icon}</span> ${s.tps}` : '—'}</td>
					<td class="${td}" data-label="Folder">${s.folder_size !== null ? this.fmtBytes(s.folder_size) : '<span class="' + note + '">measuring…</span>'}</td>
					<td class="${td}" data-label="Backups">${s.backups ? `${s.backups} · ${this.fmtBytes(s.backups_size)}` : '—'}<span class="${note} md:block"> ${backupNote}</span></td>
					<td class="${td}" data-label="Next backup">${s.next_backup ? this.fmtWhen(s.next_backup) : '—'}</td>
					<td class="${td}" data-label="Next restart">${s.next_restart ? this.fmtWhen(s.next_restart) : '—'}</td>
				</tr>`;
		}).join('');
		const serverTable = `
			<section class="${card}">
				<h3 class="${h3} p-4 pb-2">Game servers</h3>
				${servers.length ? `<div class="overflow-x-auto"><table class="rp-cards w-full text-sm text-gray-700 dark:text-gray-300">
					<thead class="text-xs text-gray-500 dark:text-gray-400"><tr>
						<th class="${th}">Server</th><th class="${th}">State</th><th class="${th}">CPU</th><th class="${th}">Memory</th>
						<th class="${th}">Players</th><th class="${th}">TPS</th><th class="${th}">Folder</th><th class="${th}">Backups</th>
						<th class="${th}">Next backup</th><th class="${th}">Next restart</th>
					</tr></thead><tbody>${serverRows}</tbody></table></div>
					<p class="${note} px-4 py-2">CPU is a share of the whole machine. Folder sizes are measured in the background every 10 minutes.</p>`
				: `<p class="px-4 pb-4 text-sm text-gray-500 dark:text-gray-400">No Minecraft servers yet. Use ➕ New Server to make one.</p>`}
			</section>`;

		// Host, disks, services
		const host = `
			<section class="${card} p-4 text-sm">
				<h3 class="${h3} mb-2">Host</h3>
				${row('Host name', esc(d.host.hostname))}
				${d.host.os ? row('System', esc(d.host.os)) : ''}
				${d.host.kernel ? row('Kernel', esc(d.host.kernel)) : ''}
				${row('Up', this.fmtDuration(d.host.uptime))}
				${row('Time zone', esc(d.host.timezone))}
				${d.host.ips ? row('Addresses', d.host.ips.map(esc).join('<br>') || '—') : ''}
				${d.host.version ? row('RedstonePanel', esc(d.host.version) + (d.host.update ? ` <span class="text-blue-500">(${esc(d.host.update)} available)</span>` : '')
					+ (this.isAdmin() && !d.redacted ? (d.host.update
						? ` <button onclick="ServerApp.startPanelUpdate()" class="ml-1 px-2 py-0.5 rounded text-xs bg-theme hover-bg-theme text-white font-bold">Update now</button>`
						: `<br><button onclick="ServerApp.checkPanelUpdate(this)" class="underline text-xs text-theme">Check for updates</button>`) : '')) : ''}
				${net.length ? row('Network', net.map(n => `${esc(n.name)} ↓ ${this.fmtRate(n.rx)} ↑ ${this.fmtRate(n.tx)}`).join('<br>')) : ''}
			</section>`;
		const disks = `
			<section class="${card} p-4 text-sm">
				<h3 class="${h3} mb-2">Disks</h3>
				${(d.disks || []).map(x => `
					<div class="mb-3">
						<div class="flex justify-between gap-2"><span class="font-bold text-gray-900 dark:text-gray-200">${esc(x.mount)}</span><span>${this.fmtBytes(x.free)} free of ${this.fmtBytes(x.total)}</span></div>
						${this.bar(x.percent)}
						<p class="${note} mt-1">${esc(x.holds.join(', '))}${x.fstype ? ' · ' + esc(x.fstype) : ''}</p>
					</div>`).join('')}
				${servers.length ? `<p class="${note}">Game servers: ${this.fmtBytes(servers.reduce((a, s) => a + (s.folder_size || 0), 0))} · backups: ${this.fmtBytes(servers.reduce((a, s) => a + (s.backups_size || 0), 0))}</p>` : ''}
			</section>`;
		const ok = (good, text) => `<span class="${good ? 'text-green-600 dark:text-green-400' : 'text-yellow-600 dark:text-yellow-400'}">${good ? '●' : '▲'}</span> ${text}`;
		const p = svc.panel || {};
		const fw = svc.firewall, https = svc.https, notif = svc.notifications, cl = svc.cluster;
		const timers = servers.filter(s => s.next_backup || s.next_restart);
		const services = `
			<section class="${card} p-4 text-sm">
				<h3 class="${h3} mb-2">Supporting services</h3>
				${row('RedstonePanel', ok(p.state === 'active', `<span>${esc(p.state)}</span>${p.uptime ? ', up ' + this.fmtDuration(p.uptime) : ''}${p.memory ? ' · ' + this.fmtBytes(p.memory) : ''}`))}
				${row('Failed units', svc.failed_units && svc.failed_units.length ? ok(false, svc.failed_units.map(esc).join('<br>')) : ok(true, 'none'))}
				${svc.java ? row('Java', this.javaRow(svc, servers, d.redacted)) : ''}
				${row('screen', ok(svc.screen, svc.screen ? 'installed' : 'not installed (Bedrock chat and backups need it)'))}
				${fw ? row('Firewall (ufw)', !fw.installed ? 'not installed' : ok(true, fw.active ? 'on' : 'off')) : ''}
				${svc.phantoms && svc.phantoms.length ? row('Phantom proxies', svc.phantoms.map(x => ok(x.active === 'active', `${esc(x.unit)}: ${esc(x.active)}`)).join('<br>')) : ''}
				${row('Backup / restart timers', timers.length ? `${servers.filter(s => s.next_backup).length} backup, ${servers.filter(s => s.next_restart).length} restart` : 'none scheduled')}
				${https ? row('HTTPS', https.mode === 'off' ? 'off' : ok(!https.error, `${esc(https.mode.replace('_', '-'))}${https.cert_expires ? ', certificate expires ' + this.fmtWhen(https.cert_expires) : ''}`)) : ''}
				${notif ? row('Notifications', notif.configured ? ok(true, esc(notif.kind || 'webhook')) : 'not set up') : ''}
				${cl ? row('Cluster', cl.role === 'standalone' ? 'not in a cluster' : `${esc(cl.role)} of ${esc(cl.name || '?')}${cl.role === 'master' ? ` · ${cl.nodes} node${cl.nodes === 1 ? '' : 's'}` : ''}${cl.cert_expires ? `, certificate expires ${this.fmtWhen(cl.cert_expires)}` : ''}`) : ''}
			</section>`;

		// Cluster nodes (master)
		let nodes = '';
		if (this.dashHosts) {
			nodes = `
				<section>
					<h3 class="${h3} mb-2">Cluster: ${esc(this.dashHosts.cluster)}</h3>
					<div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">${this.dashHosts.nodes.map(n => this.nodeCard(n)).join('')}</div>
				</section>`;
		}

		// 1.18: an account limited to some servers sees those, and a note when it has none yet
		if (d.limited && !this.servers.length) {
			document.getElementById('dash-body').innerHTML = `
				<section class="${card} p-6 text-sm text-gray-700 dark:text-gray-300">
					<h3 class="${h3} mb-1">No servers yet</h3>
					<p>Your account can't use any server on this panel yet. Ask an admin to give it access (👥 Users → Servers).</p>
				</section>`;
			return;
		}
		document.getElementById('dash-body').innerHTML = this.setupCard() + attentionHtml + tiles + this.hostHistoryHtml() + serverTable
			+ `<section class="grid grid-cols-1 lg:grid-cols-3 gap-4">${host}${disks}${d.limited ? '' : services}</section>` + nodes
			+ (d.redacted ? `<p class="${note}">You're on the trusted local network without signing in, so addresses, versions and settings are hidden.</p>` : '');
	},

	// Supporting services → Java: each installed Java and the servers on it, what's missing,
	// and (admins) install / remove
	javaRow(svc, servers, redacted) {
		const esc = t => this.escapeHtml(t === null || t === undefined ? '' : String(t));
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const link = 'underline text-xs text-theme';
		const admin = this.isAdmin() && !redacted;
		const job = (svc.java_job && svc.java_job.state === 'running') ? svc.java_job : this.javaJob;
		const lines = svc.java.map(j => {
			const users = j.servers.length ? `<span class="${note}">${j.servers.map(esc).join(', ')}</span>`
				: `<span class="${note} italic">no server</span>`;
			const remove = admin && !job && j.removable
				? ` <button onclick="ServerApp.removeJava(${j.major})" class="underline text-xs text-red-600 dark:text-red-400">Remove</button>` : '';
			return `Java ${esc(j.major)}${j.default ? ` <span class="${note}">(default)</span>` : ''}: ${users}${remove}`;
		});
		for (const n of svc.java_needed || []) {
			const install = admin && !job ? ` <button onclick="ServerApp.installJava(${n.major})" class="${link}">Install</button>` : '';
			lines.push(`<span class="text-red-600 dark:text-red-400">▲</span> Java ${esc(n.major)} needed by ${n.servers.map(esc).join(', ')}${install}`);
		}
		if (job) lines.push(`⏳ ${job.action === 'install' ? 'Installing' : 'Removing'} Java ${esc(job.major)}…`);
		if (!svc.java.length && !(svc.java_needed || []).length) {
			lines.push(servers.some(s => s.edition === 'Java') ? 'not installed' : `none <span class="${note}">(installed when a Java server needs it)</span>`);
		}
		if (admin && !job && (svc.java_installable || []).length) {
			lines.push(`<span class="${note}">Install: ${svc.java_installable.map(i => `<button onclick="ServerApp.installJava(${i.major})" class="${link}">${esc(i.major)}</button>`).join(' · ')}</span>`);
		}
		return lines.join('<br>');
	},

	// --- Updating RedstonePanel itself (admins). The upgrade runs in its own systemd unit
	// because the package restarts the panel; this page waits for it to come back, then reloads.
	// nodeId: a cluster node's card on the master's dashboard (1.35.2); none = this panel. The node
	// does the same as it does for its own dashboard, through the master's proxy.
	panelUpdateUrl(nodeId, tail) {
		return `${nodeId ? `/api/cluster/nodes/${encodeURIComponent(nodeId)}/proxy` : ''}/api/panel/update${tail || ''}`;
	},

	async checkPanelUpdate(button, nodeId) {
		if (button) { button.disabled = true; button.innerText = 'Checking…'; }
		const node = nodeId && this.dashHosts ? this.dashHosts.nodes.find(n => n.id === nodeId) : null;
		const res = await fetch(this.panelUpdateUrl(nodeId, '/check'), { method: 'POST' });
		if (!res.ok) {
			alert(`Couldn't check for updates${node ? ` on ${node.name}` : ''}: ${await this.apiError(res)}`);
		} else {
			const st = await res.json();
			const who = node ? `${node.name} runs RedstonePanel ${st.version}` : `RedstonePanel ${st.version}`;
			alert(st.available ? `RedstonePanel ${st.available} is available${node ? ` for ${node.name}` : ''}.` : `${who}, the newest version.`);
		}
		await this.loadDashboard();
	},

	async startPanelUpdate(nodeId) {
		const node = nodeId && this.dashHosts ? this.dashHosts.nodes.find(n => n.id === nodeId) : null;
		const s = node ? (node.summary || {}) : null;
		const h = node ? { version: s.version, update: s.update, image: s.image } : ((this.dashData && this.dashData.host) || {});
		const windows = node ? node.platform === 'windows' : this.onWindows();
		if (!await rpConfirm(`Update ${node ? node.name + "'s " : ''}RedstonePanel ${h.version || ''} to ${h.update || 'the newest version'}?\n\n`
			+ `The panel${node ? ' on ' + node.name : ''} restarts during the update${node ? '' : '; this page reconnects and reloads by itself, usually within a minute'}. `
			+ (windows ? `Minecraft servers${node ? ' on ' + node.name : ''} restart: they stop for about a minute while the Windows installer runs, and the ones that were running start again. Players on them are disconnected.`
				: h.image ? `It runs in Docker: the new image is downloaded, and the panel's container is replaced by one with the same settings and data. Game servers keep running.`
				: `Game servers keep running.`))) return;
		const res = await fetch(this.panelUpdateUrl(nodeId), { method: 'POST' });
		if (!res.ok) return alert(`The update didn't start: ${await this.apiError(res)}`);
		const st = await res.json();
		await this.watchPanelUpdate((st.upgrade && st.upgrade.to) || h.update, nodeId);
	},

	// The update's progress (1.38.4): one entry per panel being updated (this one, or a node by id).
	// It shows as a box over the page with apt's last lines; Hide (or the ✕) closes the box and the
	// update goes on in the background as a small chip in the corner, which reopens it. Nothing
	// here blocks the panel: the watcher is a timer, and the update itself runs in its own unit.
	panelUpdateBox(key, message, lines, closable, patch) {
		const all = this.panelUpdates = this.panelUpdates || {};
		const u = all[key] = Object.assign(all[key] || { open: true }, patch || {}, { message, lines: lines || [], closable: !!closable });
		this.renderPanelUpdates();
		return u;
	},

	renderPanelUpdates() {
		const all = this.panelUpdates || {};
		const esc = t => this.escapeHtml(String(t));
		const keys = Object.keys(all);
		let el = document.getElementById('panel-update-overlay');
		const shown = keys.find(k => all[k].open);
		if (!shown) { if (el) el.remove(); } else {
			const u = all[shown];
			if (!el) {
				el = document.createElement('div');
				el.id = 'panel-update-overlay';
				el.className = 'fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4';
				document.body.appendChild(el);
			}
			const k = JSON.stringify(shown).replace(/"/g, '&quot;');
			el.innerHTML = `
				<div class="bg-white dark:bg-gray-800 rounded-lg shadow-xl max-w-2xl w-full p-5 text-sm text-gray-800 dark:text-gray-200">
					<div class="flex items-start justify-between gap-3 mb-2">
						<h3 class="font-bold text-lg text-gray-900 dark:text-white">Updating RedstonePanel${u.name ? ' on ' + esc(u.name) : ''}</h3>
						<button onclick="ServerApp.hidePanelUpdate(${k})" aria-label="Close" title="Close: the update carries on in the background" class="text-gray-500 hover:text-gray-900 dark:hover:text-white text-xl leading-none px-1">✕</button>
					</div>
					<p class="mb-3">${u.closable ? '' : '⏳ '}${esc(u.message)}</p>
					${u.lines.length ? `<pre class="text-xs bg-gray-100 dark:bg-gray-900 rounded p-2 max-h-64 overflow-auto whitespace-pre-wrap break-all">${u.lines.map(esc).join('\n')}</pre>` : ''}
					<div class="mt-3 flex items-center justify-between gap-3">
						<span class="text-xs text-gray-500 dark:text-gray-400">${u.closable ? '' : 'You can close this: the update carries on in the background.'}</span>
						<button onclick="ServerApp.hidePanelUpdate(${k})" class="bg-theme hover-bg-theme text-white px-4 py-2 rounded font-bold">${u.closable ? 'Close' : 'Hide'}</button>
					</div>
				</div>`;
		}
		let chips = document.getElementById('panel-update-chips');
		const hidden = keys.filter(k => !all[k].open);
		if (!hidden.length) { if (chips) chips.remove(); return; }
		if (!chips) {
			chips = document.createElement('div');
			chips.id = 'panel-update-chips';
			chips.style.cssText = 'position:fixed;bottom:16px;right:16px;z-index:40;display:flex;flex-direction:column;gap:8px;align-items:flex-end;max-width:calc(100vw - 32px)';
			chips.setAttribute('role', 'status');
			document.body.appendChild(chips);
		}
		chips.innerHTML = hidden.map(k => {
			const u = all[k];
			const kk = JSON.stringify(k).replace(/"/g, '&quot;');
			return `<div class="flex items-center gap-2 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg shadow-lg px-3 py-2 text-xs text-gray-800 dark:text-gray-200">
				<span>${u.closable ? '' : '⏳ '}${esc(u.name ? u.name + ': ' : '')}${esc(u.message)}</span>
				<button onclick="ServerApp.showPanelUpdate(${kk})" class="underline text-theme whitespace-nowrap">Details</button>
				${u.closable ? `<button onclick="ServerApp.dismissPanelUpdate(${kk})" aria-label="Dismiss" class="text-gray-500 hover:text-gray-900 dark:hover:text-white px-1">✕</button>` : ''}
			</div>`;
		}).join('');
	},

	hidePanelUpdate(key) {
		const u = (this.panelUpdates || {})[key];
		if (!u) return;
		if (u.closable) delete this.panelUpdates[key]; else u.open = false;
		this.renderPanelUpdates();
	},
	showPanelUpdate(key) {
		for (const k of Object.keys(this.panelUpdates || {})) this.panelUpdates[k].open = (k === key);
		this.renderPanelUpdates();
	},
	dismissPanelUpdate(key) {
		if (this.panelUpdates) delete this.panelUpdates[key];
		this.renderPanelUpdates();
	},

	// Is an update of this panel already running (started from another tab, or before a reload)?
	// Picks up watching it so its progress shows in the corner. Called once per page load.
	async resumePanelUpdate() {
		if (this.updateResumeChecked || !this.isAdmin()) return;
		this.updateResumeChecked = true;
		try {
			const r = await fetch(this.panelUpdateUrl(null), { cache: 'no-store' });
			if (!r.ok) return;
			const st = await r.json();
			const u = st.upgrade || {};
			if (u.state === 'running' && !(this.panelUpdates || {}).self) await this.watchPanelUpdate(u.to, null, true);
		} catch (e) { /* not an admin, or restarting: nothing to resume */ }
	},

	async watchPanelUpdate(target, nodeId, background) {
		const node = nodeId && this.dashHosts ? this.dashHosts.nodes.find(n => n.id === nodeId) : null;
		const key = nodeId || 'self';
		const of = node ? ` on ${node.name}` : '';
		const started = Date.now();
		let lines = [];
		let wentAway = false;
		const box = (msg, closable) => this.panelUpdateBox(key, msg, lines, closable);
		this.panelUpdateBox(key, `Updating${of} to ${target || 'the newest version'}…`, lines, false, { open: !background, name: node ? node.name : '' });
		while (Date.now() - started < 15 * 60 * 1000) {
			await new Promise(r => setTimeout(r, 2000));
			let st = null;
			try {
				const r = await fetch(this.panelUpdateUrl(nodeId), { cache: 'no-store' });
				if (r.ok) st = await r.json();
			} catch (e) { /* restarting */ }
			if (!st) {
				wentAway = true;
				box(`The panel${of} is restarting with the new version…`);
				continue;
			}
			const u = st.upgrade || {};
			lines = u.lines || lines;
			if (u.state === 'failed') {
				box(`The update${of} failed: ${u.error || 'see the log below'}. RedstonePanel ${st.version} is still running.`, true);
				this.showPanelUpdate(key);   // a failure is always put in front
				return;
			}
			if (u.state === 'done' && st.version === (u.to || target)) {
				if (node) {          // the master stays as it is: just look again at the node's card
					box(`Updated to ${st.version}.`, true);
					this.loadDashboard();
					return;
				}
				box(`Updated to ${st.version}. Reloading…`);
				setTimeout(() => location.reload(), 1500);
				return;
			}
			box(wentAway ? `Finishing the update${of}…` : `Updating${of} ${u.from || ''} → ${u.to || target}…`);
		}
		box(node ? `The update${of} is taking longer than expected. Look at its card later, or open its own dashboard.` : 'The update is taking longer than expected. Reload this page later, or check with: sudo redstonepanel status', true);
	},

	// First-run setup guide (admins): four steps, each ticked from the panel's real state
	// (GET /api/settings/setup) and each opening the dialog that already does the job
	setupCard() {
		const g = this.setupData;
		if (!g || g.dismissed) return '';
		const esc = t => this.escapeHtml(t === null || t === undefined ? '' : String(t));
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const btn = 'px-3 py-1 rounded text-xs bg-theme hover-bg-theme text-white font-bold';
		const link = 'underline text-xs text-theme';
		const step = Object.fromEntries(g.steps.map(x => [x.id, { ...x }]));
		// On a cluster master, servers on the nodes count too; each node's own guide covers their backups
		const nodeServers = (this.dashHosts ? this.dashHosts.nodes : []).filter(n => !n.local && n.summary)
			.reduce((a, n) => a + (n.summary.servers_total || 0), 0);
		if (!step.server.servers && nodeServers) {
			step.server.done = true;
			step.backups.done = true;
			step.backups.onNodes = true;
		}
		const done = Object.values(step).filter(x => x.done).length;
		if (done === g.total) return '';

		const fw = step.server.firewall;
		const unscheduled = step.backups.unscheduled || [];
		const plural = n => n === 1 ? '' : 's';
		const items = [
			{ s: step.server, title: 'Create your first server',
			  body: step.server.done
				? (step.server.servers ? `${step.server.servers} server${plural(step.server.servers)} on this panel.` : `${nodeServers} server${plural(nodeServers)} on the cluster's nodes.`)
				: `Java (Vanilla, Paper, Purpur, Fabric, Quilt, Forge or NeoForge, or a modpack) or Bedrock, on the version you pick. The panel installs the Java it needs.`
				  + (fw === 'missing' ? `<br><span class="text-yellow-700 dark:text-yellow-300">⚠️ The firewall ufw isn't installed, so the panel can't open game ports for you. If this machine has another firewall, open each server's port in it.</span>`
				   : fw === 'off' ? `<br><span class="text-yellow-700 dark:text-yellow-300">ℹ️ The firewall ufw is installed but off. The panel adds a rule for each server's ports, which takes effect when you turn ufw on.</span>` : ''),
			  action: step.server.done ? '' : `<button onclick="ServerApp.openDeployModal()" class="${btn}">➕ New Server</button>` },
			{ s: step.backups, title: 'Back up your worlds',
			  body: step.backups.onNodes ? `Backups of the nodes' servers are set on each node.`
				: step.backups.done ? 'Every server has a backup schedule.'
				: !step.server.done ? 'Once you have a server, give it a backup schedule.'
				: `Give each server a schedule on its <b>Backups</b> tab. Daily at 04:00, keeping 7, is a good start. Backups run even while the panel is stopped.`,
			  action: step.server.done && !step.backups.done ? `<div class="flex flex-wrap gap-2">${unscheduled.map(n =>
				`<button onclick="ServerApp.openServerByName(${this.jsArg(n)}, 'backups')" class="${btn}">${esc(n)}</button>`).join('')}</div>` : '' },
			{ s: step.connection, title: 'Choose how the panel is reached',
			  body: step.connection.cluster_role === 'node' ? 'HTTPS comes from the cluster.'
				: step.connection.https_mode !== 'off' ? 'The panel uses HTTPS.'
				: step.connection.http_ok ? 'You chose plain HTTP on a network you trust. Phones can only add it to the home screen as a bookmark; installing it as an app needs HTTPS.'
				: `The panel uses plain HTTP, so anyone who can watch your network can read passwords as you sign in. That's usually fine on a home network you trust. Elsewhere, turn on HTTPS. HTTPS also lets phones install the panel as an app.`,
			  action: step.connection.done ? ''
				: `<div class="flex flex-wrap gap-3 items-center"><button onclick="ServerApp.openPanelSettings('connection')" class="${btn}">Turn on HTTPS</button>
				   <button onclick="ServerApp.setupAnswer({ http_ok: true })" class="${link}">Keep HTTP, this is my home network</button></div>` },
			{ s: step.notifications, title: 'Get told when something breaks',
			  body: step.notifications.done ? 'Crash and backup alerts go to your webhook.'
				: `Send crashes and failed backups to a Discord channel or any webhook, even while the panel is stopped.`,
			  action: step.notifications.done ? '' : `<button onclick="ServerApp.openPanelSettings('notifications')" class="${btn}">Set up alerts</button>` },
		];
		const next = items.findIndex(i => !i.s.done);
		return `
			<section class="bg-white dark:bg-gray-800 rounded-lg border-2 border-theme shadow p-4">
				<div class="flex justify-between items-start gap-3 mb-3">
					<div>
						<h3 class="font-bold text-gray-900 dark:text-white">🚀 Set up RedstonePanel</h3>
						<p class="${note}">${done} of ${g.total} done. Each step opens the place where it's done, and ticks itself when it is.</p>
					</div>
					<button onclick="ServerApp.setupAnswer({ dismissed: true })" class="${note} underline whitespace-nowrap" title="Reopen it from Panel Settings">Hide guide</button>
				</div>
				<ol class="space-y-2">${items.map((i, n) => `
					<li class="flex gap-3 p-2 rounded ${n === next ? 'bg-gray-50 dark:bg-gray-900/50' : ''}">
						<span class="text-lg leading-6">${i.s.done ? '✅' : n === next ? '👉' : '⬜'}</span>
						<div class="min-w-0 flex-1">
							<p class="font-bold text-sm ${i.s.done ? 'text-gray-500 dark:text-gray-400' : 'text-gray-900 dark:text-white'}">${n + 1}. ${i.title}</p>
							<p class="${note} mt-0.5">${i.body}</p>
							${i.action ? `<div class="mt-2">${i.action}</div>` : ''}
						</div>
					</li>`).join('')}
				</ol>
			</section>`;
	},

	async setupAnswer(changes) {
		const res = await fetch('/api/settings/setup', {
			method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(changes)
		});
		if (!res.ok) return alert(await this.apiError(res));
		this.setupData = await res.json();
		if (this.dashData && !document.getElementById('dashboard').classList.contains('hidden')) this.renderDashboard();
		const el = document.getElementById('set-setup-guide');
		if (el) el.outerHTML = this.setupSettingsRow();
	},

	// Panel Settings: reopen (or close) the guide, and take back "keep HTTP"
	setupSettingsRow() {
		const g = this.setupData;
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		if (!g) return `<p id="set-setup-guide" class="${note}">Loading...</p>`;
		const conn = g.steps.find(x => x.id === 'connection') || {};
		const http = conn.http_ok ? ` You chose to keep plain HTTP: <button onclick="ServerApp.setupAnswer({ http_ok: false })" class="underline text-theme">ask again</button>.` : '';
		return g.dismissed
			? `<p id="set-setup-guide" class="${note}">The setup guide is hidden (${g.done} of ${g.total} steps done). <button onclick="ServerApp.setupAnswer({ dismissed: false })" class="underline text-theme">Show it on the dashboard</button>.${http}</p>`
			: `<p id="set-setup-guide" class="${note}">${g.complete ? 'All setup steps are done.' : `The setup guide is on the dashboard (${g.done} of ${g.total} steps done). <button onclick="ServerApp.setupAnswer({ dismissed: true })" class="underline text-theme">Hide it</button>.`}${http}</p>`;
	},

	// One panel of the cluster: the few numbers core.host.summary() gives
	// 1.35.2: whether a panel's version is older than another's (1.35.1 < 1.35.2)
	versionOlder(a, b) {
		const num = v => String(v || '').split(/[.~+-]/).slice(0, 3).map(x => parseInt(x, 10) || 0);
		const x = num(a), y = num(b);
		for (let i = 0; i < 3; i++) { if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) < (y[i] || 0); }
		return false;
	},

	// The update line of a node's card (or the master's own): "Up to date", or the newer version it
	// found, with Update now; Check for updates asks it to look again. Admins only.
	nodeUpdateLine(n) {
		const esc = t => this.escapeHtml(t === null || t === undefined ? '' : String(t));
		const s = n.summary || {};
		const id = n.local ? '' : n.id;
		const arg = n.local ? '' : this.jsArg(n.id);
		const btn = 'px-2 py-0.5 rounded text-xs font-bold text-white';
		const master = this.dashData && this.dashData.host ? this.dashData.host.version : null;
		const behind = !n.local && master && this.versionOlder(s.version, master);
		const old = !n.local && this.versionOlder(s.version, '1.35.2');       // it can't be told from here
		const admin = this.isAdmin() && !(this.dashData && this.dashData.redacted);
		let text;
		if (s.update) text = `<span class="inline-block px-2 py-0.5 rounded-full text-xs font-bold bg-blue-100 dark:bg-blue-900/40 text-blue-800 dark:text-blue-200">⬆ ${esc(s.update)} available</span>`;
		else if (behind) text = `<span class="inline-block px-2 py-0.5 rounded-full text-xs font-bold bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-200" title="This panel runs ${esc(master)}. Check for updates to see what the node's package source offers.">⬆ older than ${esc(master)} (the master)</span>`;
		else text = `<span class="text-xs text-green-600 dark:text-green-400">✓ Up to date</span>`;
		if (old) {
			// Before 1.35.2 a node takes no update from the master: Update opens its own dashboard
			// (signed in where it allows that), where Update now is one click
			const go = !admin || !(s.update || behind) ? ''
				: this.canSignInToNode(n)
					? ` <button onclick="ServerApp.openNodeSignedIn(${arg}, this)" title="Opens ${esc(n.name)}'s own dashboard, signed in as you: press Update now there" class="${btn} bg-theme hover-bg-theme">Update ↗</button>`
					: ` <a href="${esc(n.url)}/" target="_blank" rel="noopener" title="Opens ${esc(n.name)}'s own dashboard: sign in and press Update now there" class="${btn} bg-theme hover-bg-theme">Update ↗</a>`;
			return `<p class="mt-1 flex flex-wrap items-center gap-1">${text}${go}</p><p class="text-xs text-gray-500 dark:text-gray-400 mt-1">This node runs a version from before 1.35.2, so it updates on its own dashboard this once. After that, it updates right here.</p>`;
		}
		// As on the dashboard: Update now when a newer version is found, otherwise the quiet Check for updates link
		const buttons = admin ? (s.update
			? ` <button onclick="ServerApp.startPanelUpdate(${arg})" class="${btn} bg-theme hover-bg-theme">Update now</button>`
			: ` <button onclick="ServerApp.checkPanelUpdate(this${arg ? ', ' + arg : ''})" class="underline text-xs text-theme">Check for updates</button>`) : '';
		return `<p class="mt-1 flex flex-wrap items-center gap-1">${text}${buttons}</p>`;
	},

	nodeCard(n) {
		const esc = t => this.escapeHtml(t === null || t === undefined ? '' : t);
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const s = n.summary;
		const head = `
			<div class="flex justify-between gap-2 items-start">
				<div class="min-w-0">
					<p class="font-bold text-gray-900 dark:text-white truncate"><span class="${n.state === 'ok' ? 'text-green-500' : 'text-yellow-500'}">●</span> ${esc(n.name)}${n.local ? ` <span class="${note} font-normal">(this panel)</span>` : ''}</p>
					<p class="${note}">${s ? `RedstonePanel ${esc(s.version || '?')} · up ${this.fmtDuration(s.uptime)}` : esc(n.url || '')}</p>
					${s ? this.nodeUpdateLine(n) : ''}
				</div>
				${n.local ? '' : this.canSignInToNode(n)
					? `<button onclick="ServerApp.openNodeSignedIn(${this.jsArg(n.id)}, this)" title="Opens ${esc(n.name)}'s own panel, signed in as you" class="text-xs underline text-theme whitespace-nowrap">Open ↗</button>`
					: `<a href="${esc(n.url)}/" target="_blank" rel="noopener" class="text-xs underline text-theme whitespace-nowrap">Open ↗</a>`}
			</div>`;
		if (!s) {
			return `<div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 shadow p-4 text-sm">${head}
				<p class="mt-2 text-sm p-2 rounded bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-200">⚠️ ${esc(this.clusterStates[n.state] || n.state)}${n.state === 'too_old' ? ' (1.11 or newer shows its resources here)' : ''}</p></div>`;
		}
		const line = (label, p, text) => `
			<div class="mt-2"><div class="flex justify-between ${note}"><span>${label}</span><span>${text}</span></div>${this.bar(p)}</div>`;
		const mem = s.memory || {};
		return `<div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 shadow p-4 text-sm">${head}
			${line('CPU', s.cpu_percent, `${this.fmtPct(s.cpu_percent)} of ${s.cores || '?'} cores`)}
			${line('Memory', mem.percent, `${this.fmtBytes(mem.available)} free of ${this.fmtBytes(mem.total)}`)}
			${s.disk ? line('Disk', s.disk.percent, `${this.fmtBytes(s.disk.free)} free of ${this.fmtBytes(s.disk.total)}`) : ''}
			<p class="mt-2 text-gray-700 dark:text-gray-300">${s.servers_online} of ${s.servers_total} servers online${s.attention.length ? ` · <span class="text-yellow-600 dark:text-yellow-400">${s.attention.length} need${s.attention.length === 1 ? 's' : ''} attention</span>` : ''}</p>
			${s.attention.slice(0, 3).map(a => `<p class="${note} mt-1">${a.level === 'error' ? '⛔' : '⚠️'} ${esc(a.text)}</p>`).join('')}
		</div>`;
	},

	// --- Cluster page (master): every panel's servers, with start/stop/restart ---
	clusterTimer: null,
	clusterData: null,
	clusterStates: {
		unreachable: "Can't reach this panel. Is it running and on the network?",
		rejected: 'This panel no longer accepts this master: it left the cluster, or another panel was promoted to master.',
		cert_error: 'Certificate problem. Renew its certificate in Panel Settings > Cluster.',
		too_old: 'Update RedstonePanel on this server.',
		error: 'Something went wrong talking to this panel.',
	},

	// --- Port forwarding (1.16.14, admins): what to forward on the internet router so players
	// outside the home can join, per server and per cluster member (core/portforward.py)
	portsData: null,
	portsCheck: null,
	portsRouter: (() => { try { return localStorage.getItem('rp_portsRouter') || 'pfsense'; } catch (e) { return 'pfsense'; } })(),

	// --- World library (1.31, admins): saved worlds kept apart from any server (core/worldlib.py).
	// On a cluster master every member's library is shown; a node's through the master's proxy.
	worldsData: null,

	openWorlds() {
		this.hideDashboard();
		this.closeCluster();
		this.activeServer = null;
		this.renderSidebar();
		document.getElementById('workspace').classList.add('hidden');
		document.getElementById('worlds-view').classList.remove('hidden');
		this.setMobileTitle('🌍 World library', this.panelName);
		this.loadWorlds();
	},

	closeWorlds() {
		const v = document.getElementById('worlds-view');
		if (v) v.classList.add('hidden');
	},

	// One member's library: { worlds, targets, ... } or throws with the reason
	async fetchLibrary(node) {
		const res = await api('/api/library', { node: node || null });
		if (!res.ok) throw new Error(await this.apiError(res));
		return res.json();
	},

	async loadWorlds() {
		const body = document.getElementById('worlds-body');
		if (!this.worldsData) body.innerHTML = '<p class="text-gray-500">Loading...</p>';
		let local;
		try {
			local = await this.fetchLibrary(null);
		} catch (e) {
			body.innerHTML = this.loadFailed('the world library', e, 'loadWorlds');
			return;
		}
		const members = [{ id: 'local', name: local.panel, data: local }];
		const nodes = (local.members || []).filter(m => m.id !== 'local');
		const answers = await Promise.all(nodes.map(n => this.fetchLibrary(n.id).then(d => ({ data: d }), e => ({ error: e.message }))));
		nodes.forEach((n, i) => members.push({ id: n.id, name: n.name, ...answers[i] }));
		this.worldsData = { members, targets: local.targets || [], role: local.role };
		this.renderWorlds();
	},

	worldServers(memberId, edition) {
		return (this.servers || []).filter(s => (s.node || 'local') === memberId
			&& String(s.edition || '').toLowerCase() === edition);
	},

	worldLine(w) {
		const esc = t => this.escapeHtml(String(t));
		const bits = [];
		if (w.loader && w.loader !== 'vanilla') bits.push(this.loaderName ? this.loaderName(w.loader) : w.loader);
		if (w.minecraft) bits.push(w.minecraft);
		const made = w.created ? new Date(w.created * 1000).toLocaleString() : '';
		const from = { server: 'Saved from', switch: 'Swapped out of', removed: 'Kept when removing' }[w.origin];
		const where = from && w.source_server ? `${from} ${esc(w.source_server)}` : w.origin === 'upload' ? 'Uploaded'
			: w.origin === 'copy' ? `Copied from ${esc(w.source_panel || 'another member')}` : w.origin === 'storage' ? 'From backup storage' : '';
		return `<span class="inline-block text-xs font-bold px-1.5 py-0.5 rounded ${w.edition === 'java' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' : 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200'}">${w.edition === 'java' ? 'Java' : 'Bedrock'}</span>
			${bits.length ? `<span class="text-sm text-gray-600 dark:text-gray-300">${esc(bits.join(' '))}</span>` : ''}
			<span class="text-sm text-gray-500">· ${this.fmtBytes(w.size)}${made ? ' · ' + esc(made) : ''}</span>
			<p class="text-xs text-gray-500 mt-1">${where}${w.seed ? `${where ? ' · ' : ''}seed <span class="font-mono">${esc(w.seed)}</span>` : ''}${w.consistent === false ? ' · ⚠️ copied while the server was writing (no RCON)' : ''}</p>`;
	},

	renderWorlds() {
		const body = document.getElementById('worlds-body');
		const d = this.worldsData;
		if (!body || !d) return;
		const esc = t => this.escapeHtml(String(t));
		const card = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-4 shadow-sm';
		const input = 'bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white';
		const btn = 'px-3 py-2 rounded text-sm font-bold';
		const grey = `${btn} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white`;
		const many = d.members.length > 1;
		const reachable = d.members.filter(m => m.data);
		const upload = `<section class="${card} max-w-3xl">
			<h3 class="font-bold text-gray-900 dark:text-white mb-1">Upload a world</h3>
			<p class="text-sm text-gray-500 mb-3">A world folder as a .zip or .tar.gz, a whole server backup (its world is taken out), or a Bedrock .mcworld. It needs a level.dat.</p>
			<div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
				<input id="wl-up-file" type="file" accept=".zip,.tar.gz,.tgz,.tar,.mcworld" class="sm:col-span-2 text-sm">
				<input id="wl-up-name" type="text" maxlength="80" placeholder="Name (from the file if empty)" class="${input}">
				<input id="wl-up-note" type="text" maxlength="500" placeholder="Note (optional)" class="${input}">
				${many ? `<select id="wl-up-member" class="${input}" aria-label="Library to upload to">${reachable.map(m => `<option value="${esc(m.id)}">Into ${esc(m.name)}'s library</option>`).join('')}</select>` : ''}
				<button id="wl-up-btn" onclick="ServerApp.uploadWorld(this)" class="${btn} bg-theme hover-bg-theme text-white">Upload</button>
			</div>
			<p id="wl-up-status" class="text-sm mt-2 hidden"></p>
		</section>`;
		const sections = d.members.map(m => {
			const head = many ? `<h3 class="text-lg font-bold text-gray-900 dark:text-white">${m.id === 'local' ? '🖥️' : '🌐'} ${esc(m.name)}</h3>` : '';
			if (!m.data) return `<section class="space-y-2">${head}<p class="text-sm text-red-500">Couldn't read this member's library: ${esc(m.error || 'no answer')}</p></section>`;
			const worlds = m.data.worlds || [];
			const free = m.data.free !== null && m.data.free !== undefined ? ` · ${this.fmtBytes(m.data.free)} free` : '';
			const info = `<p class="text-sm text-gray-500">${worlds.length} ${worlds.length === 1 ? 'world' : 'worlds'}, ${this.fmtBytes(m.data.size || 0)}${free} · kept in <span class="font-mono break-all">${esc(m.data.folder)}</span></p>`;
			const rows = worlds.map(w => this.worldCard(m, w)).join('') ||
				`<div class="${card} text-sm text-gray-500">No worlds yet. Save one from a server's 🌍 World &amp; Maps tab, or upload one above.</div>`;
			return `<section class="space-y-2">${head}${info}${rows}</section>`;
		}).join('');
		const storage = d.targets.length ? `<section class="${card} max-w-3xl">
			<h3 class="font-bold text-gray-900 dark:text-white mb-1">From backup storage</h3>
			<p class="text-sm text-gray-500 mb-2">Library worlds copied to your backup storage, from this machine or another one that shares it.</p>
			<div class="flex flex-wrap gap-2"><select id="wl-st-target" class="${input}">${d.targets.map(t => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join('')}</select>
			<button onclick="ServerApp.listStorageWorlds(this)" class="${grey}">Look</button></div>
			<div id="wl-st-list" class="mt-2 space-y-1"></div>
		</section>` : '';
		body.innerHTML = upload + sections + storage;
	},

	worldCard(m, w) {
		const esc = t => this.escapeHtml(String(t));
		const card = 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded p-4 shadow-sm';
		const input = 'bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-sm text-gray-900 dark:text-white min-w-0';
		const btn = 'px-3 py-2 rounded text-sm font-bold whitespace-nowrap';
		const grey = `${btn} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white`;
		const key = `${m.id}-${w.id}`;
		const servers = this.worldServers(m.id, w.edition);
		const others = this.worldsData.members.filter(x => x.id !== m.id && x.data);
		const targets = m.id === 'local' ? this.worldsData.targets : [];
		const node = m.id === 'local' ? null : m.id;
		const file = apiUrl(`/api/library/${w.id}/file`, node), zip = apiUrl(`/api/library/${w.id}/zip`, node);
		return `<div class="${card}">
			<div class="flex flex-wrap items-start justify-between gap-2">
				<div class="min-w-0"><p class="font-bold text-gray-900 dark:text-white break-words">${esc(w.name)}</p>${this.worldLine(w)}</div>
			</div>
			${w.note ? `<p class="text-sm text-gray-700 dark:text-gray-300 mt-2 whitespace-pre-line break-words">${esc(w.note)}</p>` : ''}
			<div class="flex flex-wrap gap-2 mt-3">
				${servers.length ? `<select id="wl-srv-${key}" class="${input}" aria-label="Server to put it into">${servers.map(s => `<option value="${esc(s.name)}">${esc(s.name)}${s.status === 'online' ? ' (running)' : ''}</option>`).join('')}</select>
				<button onclick="ServerApp.loadWorldInto('${m.id}', '${w.id}')" class="${btn} bg-theme hover-bg-theme text-white">Put into server…</button>`
				: `<span class="text-sm text-gray-500 self-center">No ${w.edition === 'java' ? 'Java' : 'Bedrock'} server here to put it into; New server → Advanced options → World starts one with it.</span>`}
			</div>
			<div class="flex flex-wrap gap-2 mt-2">
				<a href="${file}" class="${grey}">⬇ .tar.gz</a>
				<a href="${zip}" class="${grey}">⬇ ${w.edition === 'bedrock' ? '.mcworld' : '.zip'}</a>
				<button onclick="ServerApp.editWorld('${m.id}', '${w.id}')" class="${grey}">Rename / note</button>
				${others.length ? `<select id="wl-to-${key}" class="${input}" aria-label="Member to copy it to">${others.map(x => `<option value="${esc(x.id)}">${esc(x.name)}</option>`).join('')}</select>
				<button onclick="ServerApp.copyWorld('${m.id}', '${w.id}', this)" class="${grey}">Copy there</button>` : ''}
				${targets.length ? `<select id="wl-tg-${key}" class="${input}" aria-label="Backup storage">${targets.map(t => `<option value="${esc(t.id)}">${esc(t.name)}${(w.storage || {})[t.id] ? ' ✓' : ''}</option>`).join('')}</select>
				<button onclick="ServerApp.worldToStorage('${w.id}', this)" class="${grey}">Copy to storage</button>` : ''}
				<button onclick="ServerApp.deleteWorld('${m.id}', '${w.id}')" class="${btn} bg-red-600 hover:bg-red-700 text-white">Delete</button>
			</div>
		</div>`;
	},

	findWorld(memberId, wid) {
		const m = (this.worldsData?.members || []).find(x => x.id === memberId);
		return m && m.data ? (m.data.worlds || []).find(w => w.id === wid) : null;
	},

	async uploadWorld(button) {
		const input = document.getElementById('wl-up-file');
		if (!input.files.length) return alert('Choose a world file first.');
		const member = document.getElementById('wl-up-member')?.value || 'local';
		const form = new FormData();
		form.append('file', input.files[0]);
		form.append('name', document.getElementById('wl-up-name').value.trim());
		form.append('note', document.getElementById('wl-up-note').value.trim());
		const status = document.getElementById('wl-up-status');
		button.disabled = true;
		status.className = 'text-sm mt-2 text-gray-500';
		status.innerText = 'Uploading and checking the world…';
		try {
			const res = await api('/api/library/upload', { node: member === 'local' ? null : member, method: 'POST', body: form });
			if (!res.ok) throw new Error(await this.apiError(res));
			const w = await res.json();
			status.className = 'text-sm mt-2 text-green-600 dark:text-green-400';
			status.innerText = `Added '${w.name}' (${w.edition === 'java' ? 'Java' : 'Bedrock'}${w.minecraft ? ' ' + w.minecraft : ''}).`;
			await this.loadWorlds();
		} catch (e) {
			status.className = 'text-sm mt-2 text-red-500';
			status.innerText = `Not added: ${e.message}`;
		} finally {
			button.disabled = false;
		}
	},

	async loadWorldInto(memberId, wid) {
		const w = this.findWorld(memberId, wid);
		const server = document.getElementById(`wl-srv-${memberId}-${wid}`)?.value;
		if (!w || !server) return;
		const srv = this.servers.find(s => s.name === server && (s.node || 'local') === memberId);
		const running = srv && srv.status === 'online';
		if (!await rpConfirm(`Put '${w.name}' into ${server}?\n\n${server}'s world is backed up first and also saved to the library, `
			+ `so nothing is lost.${running ? ` ${server} is stopped for the swap and started again.` : ''}`)) return;
		await this.sendWorldLoad(memberId === 'local' ? null : memberId, wid, server, true);
		this.loadWorlds();
	},

	async sendWorldLoad(node, wid, server, saveCurrent) {
		this.toggleConsole(true, node);
		const res = await api(`/api/library/${wid}/load`, {
			node, method: 'POST', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ server, save_current: saveCurrent })
		});
		if (!res.ok) { alert(`World not changed: ${await this.apiError(res)}`); return null; }
		const out = await res.json();
		alert(`${server} now has '${out.name}'. Its old world is in the backup ${out.pre_backup}`
			+ (out.saved ? ` and in the library as '${out.saved.name}'.` : '.'));
		return out;
	},

	async editWorld(memberId, wid) {
		const w = this.findWorld(memberId, wid);
		if (!w) return;
		const name = await rpPrompt('Name of this world:', w.name);
		if (name === null) return;
		const note = await rpPrompt('Note (what it is, who it was for, when):', w.note || '');
		if (note === null) return;
		const res = await api(`/api/library/${wid}`, {
			node: memberId === 'local' ? null : memberId, method: 'PUT',
			headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, note })
		});
		if (!res.ok) return alert(`Not changed: ${await this.apiError(res)}`);
		this.loadWorlds();
	},

	async deleteWorld(memberId, wid) {
		const w = this.findWorld(memberId, wid);
		if (!w || !await rpConfirm(`Delete '${w.name}' from the library for good? Servers that use it keep their own copy.`)) return;
		const res = await api(`/api/library/${wid}`, { node: memberId === 'local' ? null : memberId, method: 'DELETE' });
		if (!res.ok) return alert(`Not deleted: ${await this.apiError(res)}`);
		this.loadWorlds();
	},

	async copyWorld(memberId, wid, button) {
		const to = document.getElementById(`wl-to-${memberId}-${wid}`)?.value;
		if (!to) return;
		button.disabled = true;
		button.innerText = 'Copying…';
		try {
			const res = await fetch('/api/cluster/world-library/copy', {
				method: 'POST', headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ from_member: memberId, id: wid, to_member: to })
			});
			if (!res.ok) throw new Error(await this.apiError(res));
			const out = await res.json();
			alert(out.existed ? `${out.to_name} already has this world.` : `Copied to ${out.to_name}'s library.`);
			this.loadWorlds();
		} catch (e) {
			alert(`Not copied: ${e.message}`);
		} finally {
			button.disabled = false;
			button.innerText = 'Copy there';
		}
	},

	async worldToStorage(wid, button) {
		const target = document.getElementById(`wl-tg-local-${wid}`)?.value;
		if (!target) return;
		button.disabled = true;
		button.innerText = 'Copying…';
		try {
			const res = await api(`/api/library/${wid}/storage`, {
				node: null, method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ target })
			});
			if (!res.ok) throw new Error(await this.apiError(res));
			this.loadWorlds();
		} catch (e) {
			alert(`Not copied: ${e.message}`);
			button.disabled = false;
			button.innerText = 'Copy to storage';
		}
	},

	async listStorageWorlds(button) {
		const target = document.getElementById('wl-st-target').value;
		const box = document.getElementById('wl-st-list');
		const esc = t => this.escapeHtml(String(t));
		box.innerHTML = '<p class="text-sm text-gray-500">Looking…</p>';
		button.disabled = true;
		try {
			const res = await api(`/api/library/storage/${encodeURIComponent(target)}`, { node: null });
			if (!res.ok) throw new Error(await this.apiError(res));
			const d = await res.json();
			box.innerHTML = d.worlds.length ? d.worlds.map(w => `<div class="flex flex-wrap items-center gap-2 text-sm">
				<span class="font-mono">${esc(w.id)}</span><span class="text-gray-500">${esc(w.panel === d.panel_id ? 'this machine' : w.panel)} · ${this.fmtBytes(w.size)}</span>
				${w.here ? '<span class="text-gray-500">(in the library)</span>' : `<button onclick="ServerApp.fetchStorageWorld('${esc(target)}', '${esc(w.panel)}', '${esc(w.file)}', this)" class="px-2 py-1 rounded font-bold bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600">Bring back</button>`}
			</div>`).join('') : '<p class="text-sm text-gray-500">No library worlds on this storage yet.</p>';
		} catch (e) {
			box.innerHTML = `<p class="text-sm text-red-500">${esc(e.message)}</p>`;
		} finally {
			button.disabled = false;
		}
	},

	async fetchStorageWorld(target, panel, file, button) {
		button.disabled = true;
		button.innerText = 'Downloading…';
		const res = await api(`/api/library/storage/${encodeURIComponent(target)}/fetch`, {
			node: null, method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ panel, file })
		});
		if (!res.ok) { button.disabled = false; button.innerText = 'Bring back'; return alert(`Not brought back: ${await this.apiError(res)}`); }
		this.loadWorlds();
	},

	// World & Maps tab: save this server's world to the library, or switch to a saved one
	async loadWorldLibraryCard() {
		const box = document.getElementById('world-library-body');
		if (!box || !this.activeServer || !this.isAdmin()) return;
		const srv = this.activeServer;
		const node = srv.node || null;
		const esc = t => this.escapeHtml(String(t));
		const input = 'bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-700 rounded p-2 text-gray-900 dark:text-white min-w-0';
		const btn = 'px-4 py-2 rounded font-bold whitespace-nowrap';
		let lib;
		try {
			lib = await this.fetchLibrary(node);
		} catch (e) {
			box.innerHTML = `<p class="text-sm text-gray-500">${node ? `Update RedstonePanel on ${esc(srv.nodeName || 'this node')} to 1.31 to use the world library there.` : `The world library isn't available: ${esc(e.message)}`}</p>`;
			return;
		}
		if (!this.activeServer || !this.sameServer(this.activeServer, srv)) return;
		const edition = String(srv.edition || '').toLowerCase();
		const worlds = (lib.worlds || []).filter(w => w.edition === edition);
		box.innerHTML = `<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">Keep a copy of this world apart from the server (never pruned like backups), or swap in a saved one: for seasons, events, or a fresh start.</p>
			<div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
				<input id="wl-save-name" type="text" maxlength="80" placeholder="Name (optional)" class="${input}">
				<input id="wl-save-note" type="text" maxlength="500" placeholder="Note (optional)" class="${input}">
			</div>
			<button id="wl-save-btn" onclick="ServerApp.saveWorldToLibrary(this)" class="mt-2 ${btn} bg-theme hover-bg-theme text-white">Save to library</button>
			<p class="text-xs text-gray-500 mt-1">Safe while the server runs: saving is paused while the world is copied${edition === 'java' ? ' (needs RCON, as backups do)' : ''}.</p>
			<h4 class="font-bold text-gray-900 dark:text-white mt-5 mb-2">Switch world</h4>
			${worlds.length ? `<div class="flex flex-col sm:flex-row gap-2">
				<select id="wl-switch" class="flex-1 ${input}" aria-label="World to switch to">${worlds.map(w => `<option value="${esc(w.id)}">${esc(w.name)}${w.minecraft ? ' · ' + esc(w.minecraft) : ''}</option>`).join('')}</select>
				<button onclick="ServerApp.switchWorld()" class="${btn} bg-blue-600 hover:bg-blue-700 text-white">Switch world</button>
			</div>
			<label class="flex items-center gap-2 text-sm mt-2"><input id="wl-switch-save" type="checkbox" checked> Save the current world to the library first</label>
			<p class="text-xs text-gray-500 mt-1">A backup is always taken first. The server stops for the swap and starts again if it was running.</p>`
			: `<p class="text-sm text-gray-500">No ${edition === 'java' ? 'Java' : 'Bedrock'} worlds in the library yet.</p>`}
			<button onclick="ServerApp.openWorlds()" class="mt-4 text-sm underline text-theme">Open the 🌍 World library</button>`;
	},

	async saveWorldToLibrary(button) {
		const srv = this.activeServer;
		if (!srv) return;
		button.disabled = true;
		button.innerText = 'Saving…';
		this.toggleConsole(true, srv.node || null);
		try {
			const res = await api(`/api/servers/${encodeURIComponent(srv.name)}/library`, {
				method: 'POST', headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ name: document.getElementById('wl-save-name').value.trim() || null,
					note: document.getElementById('wl-save-note').value.trim() })
			});
			if (!res.ok) throw new Error(await this.apiError(res));
			const w = await res.json();
			alert(`Saved '${w.name}' to the world library (${this.fmtBytes(w.size)}).`
				+ (w.consistent === false ? '\n\nIt was copied while the server was writing, since RCON is off. Open Live Chat once to set RCON up.' : ''));
			this.loadWorldLibraryCard();
		} catch (e) {
			alert(`Not saved: ${e.message}`);
		} finally {
			button.disabled = false;
			button.innerText = 'Save to library';
		}
	},

	async switchWorld() {
		const srv = this.activeServer;
		const select = document.getElementById('wl-switch');
		if (!srv || !select || !select.value) return;
		const name = select.selectedOptions[0].innerText;
		const save = document.getElementById('wl-switch-save').checked;
		if (!await rpConfirm(`Switch ${srv.name} to '${name}'?\n\nA backup of the current world is taken first`
			+ (save ? ', and it is saved to the library' : '') + '. The server stops for the swap.')) return;
		await this.sendWorldLoad(srv.node || null, select.value, srv.name, save);
		this.loadWorldName();
		this.loadWorldLibraryCard();
		this.loadServers();
	},

	// New server → Advanced options → World: the worlds in the chosen member's library
	async loadAdvancedWorlds(edition) {
		const select = document.getElementById('adv-world');
		if (!select) return;
		const keep = select.value;
		let worlds = [];
		try { worlds = ((await this.fetchLibrary(this.deployNode || null)).worlds || []).filter(w => w.edition === edition); }
		catch (e) { worlds = []; }
		const esc = t => this.escapeHtml(String(t));
		select.innerHTML = '<option value="">A new world</option>' + worlds.map(w =>
			`<option value="${esc(w.id)}">${esc(w.name)}${w.minecraft ? ' (' + esc(w.minecraft) + ')' : ''}</option>`).join('');
		if (worlds.some(w => w.id === keep)) select.value = keep;
		this.advancedWorldChanged();
	},

	advancedWorldChanged() {
		const select = document.getElementById('adv-world');
		const fromLibrary = !!(select && select.value);
		['adv-seed', 'adv-level-type'].forEach(id => { const el = document.getElementById(id); if (el) el.disabled = fromLibrary; });
	},

	openPorts() {
		this.closeJoin();
		this.hideDashboard();
		this.closeCluster();
		this.activeServer = null;
		this.renderSidebar();
		document.getElementById('workspace').classList.add('hidden');
		document.getElementById('ports-view').classList.remove('hidden');
		this.setMobileTitle('🔀 Port forwarding', this.panelName);
		this.loadPorts();
	},

	closePorts() {
		const v = document.getElementById('ports-view');
		if (v) v.classList.add('hidden');
		this.closeJoin();
		this.closeWorlds();
	},

	// --- Join pages (1.21.5, admins): a public page per server that tells players how to join,
	// served on its own port (core/joinpage.py, core/joinsite.py)
	PAGES_NAME: 'Public pages',   // 1.38: what "Join pages" is called in the panel (one place to change it)
	joinData: null,
	joinOpen: {},          // which servers' forms are open: { 'member/server': true }
	joinNote: null,        // { key, text, ok } shown under the form that was saved

	openJoin() {
		this.hideDashboard();
		this.closeCluster();
		this.activeServer = null;
		this.renderSidebar();
		document.getElementById('workspace').classList.add('hidden');
		document.getElementById('join-view').classList.remove('hidden');
		this.setMobileTitle('🔗 ' + this.PAGES_NAME, this.panelName);
		this.loadJoin();
	},

	closeJoin() {
		const v = document.getElementById('join-view');
		if (v) v.classList.add('hidden');
	},

	async loadJoin() {
		const body = document.getElementById('join-body');
		if (!this.joinData) body.innerHTML = '<p class="text-gray-500">Loading...</p>';
		try {
			const res = await fetch('/api/join-pages');
			if (!res.ok) throw new Error(await this.apiError(res));
			this.joinData = await res.json();
		} catch (e) {
			body.innerHTML = this.loadFailed('the public pages', e, 'loadJoin');
			return;
		}
		this.renderJoin();
	},

	async saveJoinListener(button) {
		button.disabled = true;
		const res = await fetch('/api/settings/join', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ enabled: document.getElementById('join-on').checked,
			                       port: parseInt(document.getElementById('join-port').value, 10) || 0,
			                       index: document.getElementById('join-index').checked,
			                       header: document.getElementById('join-header').checked,
			                       newtab: document.getElementById('join-newtab').checked }) });
		if (!res.ok) {
			this.joinNote = { key: '', text: await this.apiError(res), ok: false };
			return this.loadJoin();
		}
		this.joinData = await res.json();
		const l = this.joinData.listener;
		this.joinNote = { key: '', ok: !l.error, text: l.error || (l.enabled ? `Public pages are on, port ${l.port}.` : 'Public pages are off.') };
		this.renderJoin();
	},

	async saveJoinProxy(button) {
		button.disabled = true;
		const l = this.joinData.listener;
		const res = await fetch('/api/settings/join', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ enabled: l.enabled, port: l.port, index: l.index,
			                       proxies: document.getElementById('join-proxies').value,
			                       proxy_only: document.getElementById('join-proxy-only').checked,
			                       url: document.getElementById('join-url').value.trim(),
			                       cloudflare: document.getElementById('join-cloudflare').checked }) });
		if (!res.ok) {
			this.joinNote = { key: 'proxy', text: await this.apiError(res), ok: false };
			return this.loadJoin();
		}
		this.joinData = await res.json();
		const p = this.joinData.proxy;
		const who = [...p.addresses, ...(p.cloudflare ? ['Cloudflare'] : [])];
		this.joinNote = { key: 'proxy', ok: true, text: who.length ? `Saved. Requests from ${who.join(', ')} are treated as your proxy.` : 'Saved. No proxy is set.' };
		this.renderJoin();
	},

	toggleJoinForm(key) {
		this.joinOpen[key] = !this.joinOpen[key];
		this.renderJoin();
	},

	async saveJoinPage(member, server, button, newLink) {
		const key = `${member}/${server}`, id = n => document.getElementById(`join-${n}-${this.joinId(key)}`);
		button.disabled = true;
		const res = await fetch('/api/join-pages/page', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ member, server, enabled: id('enabled').checked, slug: id('slug').value.trim(),
				unlisted: id('unlisted').checked, new_link: !!newLink, address: id('address').value.trim(),
				note: id('note').value, ...this.joinLinkValues(key), link_label: id('link-label').value.trim(),
				pack_url: id('pack-url') ? id('pack-url').value.trim() : '', show_players: id('players').checked,
				allow_start: id('start').checked, show_map: id('map').checked, map_players: id('map-players').checked, map_land: id('map-land').checked,
				show_in_discord: id('in-discord') ? id('in-discord').checked : null,
				...this.joinAccessValues(key), ...this.joinDiscordValues(key) }) });
		if (!res.ok) {
			button.disabled = false;
			const note = id('msg');
			note.className = 'text-sm text-red-500 mt-2';
			note.innerText = await this.apiError(res);
			return;
		}
		const d = await res.json();
		this.joinNote = { key, ok: true, text: d.page.enabled ? 'Saved. The page is public.' : 'Saved. The page is off.' };
		this.loadJoin();
	},

	joinId(key) { return key.replace(/[^A-Za-z0-9_-]/g, '_'); },

	// --- 1.28: who can see a join page, and Start and Stop by permission ---
	joinRuleLabel(who, signin, saved) {
		if (who === 'signed') return 'Anyone who signs in';
		if (who === 'anyone') return 'Visitors who aren\'t signed in';
		if (who === 'panel_perms') return 'Panel accounts, by their permissions on this server';
		if (who === 'discord_member') return 'Anyone in our Discord server';
		if (who.startsWith('panel:')) return `Panel account: ${who.slice(6)}`;
		if (who.startsWith('discord_role:')) {
			const r = (signin.roles || []).find(x => x.id === who.slice(13));
			return `Discord role: ${r ? r.name : (saved && saved.name) || who.slice(13)}`;
		}
		return who;
	},

	joinAccessHtml(key, id, p, signin) {
		const esc = t => this.escapeHtml(String(t ?? ''));
		this.joinRules = this.joinRules || {};
		this.joinRules[key] = (p.rules || []).map(r => ({ ...r }));
		this.joinSignin = signin;
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'p-2 rounded bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 text-gray-900 dark:text-white text-base md:text-sm';
		const radio = (v, label, help) => `<label class="flex items-start gap-2 text-sm cursor-pointer"><input type="radio" name="join-access-${id}" value="${v}" ${p.access === v ? 'checked' : ''} onchange="ServerApp.joinAccessShow('${esc(key)}')" class="mt-1"><span><b class="text-gray-900 dark:text-white">${label}</b><br><span class="${note}">${help}</span></span></label>`;
		const dOk = signin.discord, dSetup = signin.discord_setup;
		const opts = [['anyone', 'Visitors who aren\'t signed in (see and Start only)'], ['signed', 'Anyone who signs in'], ['panel_perms', 'Panel accounts, by their permissions on this server'],
			['discord_member', 'Anyone in our Discord server'],
			...(signin.roles || []).map(r => [`discord_role:${r.id}`, `Discord role: ${r.name}`]),
			...(signin.accounts || []).map(u => [`panel:${u}`, `Panel account: ${u}`])];
		return `<div class="rounded border border-gray-200 dark:border-gray-700 p-3 space-y-2">
			<p class="font-bold text-sm text-gray-900 dark:text-white">Who can see this page</p>
			${radio('anyone', 'Anyone with the link', 'As before: no sign-in.')}
			${radio('signed', 'Anyone who signs in', 'Visitors sign in first. Everyone signed in sees how to join, and can press Start if you allow it below. Nobody gets Stop: for Stop, or different rights per role, choose Signed in, by permission.')}
			${radio('permission', 'Signed in, by permission', 'Choose who may see how to join, who may start the server and who may stop it.')}
			${radio('discord', 'Same as Discord access', 'Visitors sign in with Discord. The roles that open this server under Panel Settings, Discord, Discord access, may see how to join and start it; the page\'s Discord invite is the one made there for this server.')}
			<div id="join-access-more-${id}" class="${p.access === 'anyone' ? 'hidden' : ''} space-y-2 pl-6">
				<p class="${note}">How visitors sign in:</p>
				<label class="flex items-start gap-2 text-sm cursor-pointer"><input type="checkbox" id="join-signin-panel-${id}" ${p.signin_panel ? 'checked' : ''} class="mt-1"><span>With a panel account<br><span class="${note}">Accounts from the Users page (a plain account with no server permissions is fine for a player). This computer's own accounts can't sign in on a public page.</span></span></label>
				<label class="flex items-start gap-2 text-sm ${dOk || p.signin_discord ? 'cursor-pointer' : 'opacity-60'}"><input type="checkbox" id="join-signin-discord-${id}" ${p.signin_discord ? 'checked' : ''} ${dOk || p.signin_discord ? '' : 'disabled'} class="mt-1"><span>With Discord<br><span class="${note}">${dOk ? 'Uses Sign in with Discord from Panel Settings.' : dSetup ? 'Enter the public pages address under Panel Settings, Discord, first.' : 'Set up Sign in with Discord under Panel Settings, Discord, first.'}</span></span></label>
				<label class="flex items-start gap-2 text-sm cursor-pointer ml-6"><input type="checkbox" id="join-discord-member-${id}" ${p.discord_member ? 'checked' : ''} ${signin.guild ? '' : 'disabled'} class="mt-1"><span>Must be in our Discord server<br><span class="${note}">${signin.guild ? 'Discord visitors who aren\'t in it see the invite below and Join our Discord first.' : 'Choose your Discord server under Panel Settings, Discord, first.'}</span></span></label>
				<p class="${note} ml-6">The invite they see is this page's <b>Discord buttons</b> below.</p>
				<div id="join-rules-box-${id}" class="${p.access === 'permission' ? '' : 'hidden'}">
					<p class="${note} mb-1">Who may do what (rows add up; panel admins can always do everything):</p>
					<div id="join-rules-${id}"></div>
					<div class="flex flex-wrap gap-2 mt-2">
						<select id="join-rule-add-${id}" class="${field} min-w-0 max-w-full">${opts.map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join('')}</select>
						<button type="button" onclick="ServerApp.joinRuleAdd('${esc(key)}')" class="px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Add</button>
					</div>
					<p class="${note} mt-1">"By their permissions": <b>View</b> on this server lets them see how to join, <b>Start only</b> lets them start it, <b>Start/stop/restart</b> lets them start and stop it (Users page).</p>
				</div>
			</div>
		</div>`;
	},

	joinAccessShow(key) {
		const id = this.joinId(key);
		const v = (document.querySelector(`input[name="join-access-${id}"]:checked`) || {}).value || 'anyone';
		document.getElementById(`join-access-more-${id}`).classList.toggle('hidden', v === 'anyone');
		document.getElementById(`join-rules-box-${id}`).classList.toggle('hidden', v !== 'permission');
		this.renderJoinRules(key);
	},

	joinRulesSync(key) {
		const id = this.joinId(key);
		(this.joinRules[key] || []).forEach((r, i) => {
			['see', 'start', 'stop', 'map'].forEach(k => {
				const box = document.getElementById(`join-rule-${k}-${id}-${i}`);
				if (box) r[k] = box.checked;
			});
		});
	},

	renderJoinRules(key) {
		const esc = t => this.escapeHtml(String(t ?? ''));
		const id = this.joinId(key), box = document.getElementById(`join-rules-${id}`);
		if (!box) return;
		const rows = this.joinRules[key] || [];
		const tick = (r, i, k, label) => `<label class="inline-flex items-center gap-1 text-sm cursor-pointer min-h-[44px] md:min-h-0"><input type="checkbox" id="join-rule-${k}-${id}-${i}" ${r[k] ? 'checked' : ''}> ${label}</label>`;
		box.innerHTML = rows.length ? rows.map((r, i) => `<div class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 py-2 border-b border-gray-100 dark:border-gray-700/60">
				<span class="text-sm font-bold text-gray-900 dark:text-white break-words min-w-0">${esc(this.joinRuleLabel(r.who, this.joinSignin || {}, r))}</span>
				<span class="flex flex-wrap items-center gap-3">${tick(r, i, 'see', 'See how to join')}${tick(r, i, 'map', 'See the map')}${tick(r, i, 'start', 'Start')}${r.who === 'anyone' ? '<span class="text-xs text-gray-500 dark:text-gray-400">Stop needs a sign-in</span>' : tick(r, i, 'stop', 'Stop')}
				<button type="button" onclick="ServerApp.joinRuleRemove('${esc(key)}', ${i})" class="text-sm underline text-red-600 dark:text-red-400 min-h-[44px] md:min-h-0">Remove</button></span>
			</div>`).join('') : '<p class="text-sm text-gray-500 dark:text-gray-400">No rows yet: nobody signed in can see the page.</p>';
	},

	joinRuleAdd(key) {
		const id = this.joinId(key), sel = document.getElementById(`join-rule-add-${id}`);
		this.joinRulesSync(key);
		const rows = this.joinRules[key] = this.joinRules[key] || [];
		if (!rows.some(r => r.who === sel.value)) {
			const role = sel.value.startsWith('discord_role:') ? (sel.options[sel.selectedIndex].text || '').replace(/^Discord role: /, '') : '';
			const all = sel.value === 'panel_perms';      // its ticks only cap what the account's permissions give
			rows.push({ who: sel.value, see: true, map: true, start: all, stop: all, name: role });
		}
		this.renderJoinRules(key);
	},

	joinRuleRemove(key, i) {
		this.joinRulesSync(key);
		(this.joinRules[key] || []).splice(i, 1);
		this.renderJoinRules(key);
	},

	joinAccessValues(key) {
		const id = this.joinId(key), el = n => document.getElementById(`join-${n}-${id}`);
		if (!el('signin-panel')) return {};
		this.joinRulesSync(key);
		return { access: (document.querySelector(`input[name="join-access-${id}"]:checked`) || {}).value || 'anyone',
			signin_panel: el('signin-panel').checked, signin_discord: el('signin-discord').checked,
			discord_member: el('discord-member').checked,
			rules: this.joinRules[key] || [] };
	},

	async copyJoinLink(url, button) {
		const done = () => { const old = button.innerText; button.innerText = 'Copied'; setTimeout(() => { button.innerText = old; }, 1500); };
		if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(url).then(done).catch(async () => await rpPrompt('Copy the link:', url));
		else await rpPrompt('Copy the link:', url);
	},

	renderJoin() {
		const d = this.joinData, l = d.listener, esc = t => this.escapeHtml(String(t ?? ''));
		const card = 'bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4';
		const h = 'text-lg font-bold text-gray-900 dark:text-white mb-2';
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const btn = 'px-3 py-2 rounded text-sm font-bold transition';
		const grey = `${btn} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-white`;
		const warn = t => `<p class="text-sm p-3 rounded bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-200 border border-yellow-300 dark:border-yellow-700">${t}</p>`;
		const msg = key => this.joinNote && this.joinNote.key === key
			? `<p class="text-sm ${this.joinNote.ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mt-2">${esc(this.joinNote.text)}</p>` : '';
		const base = d.public_url || d.lan_url;
		const multi = d.members.length > 1;

		const state = !l.enabled ? ''
			: l.error ? `<p class="text-sm text-red-500 mt-2"><b>Not running.</b> ${esc(l.error)}</p>`
			: !l.managed ? `<p class="${note} mt-2">The pages start with the panel's own service.</p>`
			: l.running ? `<p class="${note} mt-2"><span class="text-green-600 dark:text-green-400 font-bold">Running</span> on port ${esc(l.serving_port)} (${l.scheme === 'https' ? 'HTTPS, with the panel\'s certificate' : 'HTTP'}).</p>`
			: `<p class="text-sm text-red-500 mt-2"><b>Not running.</b> Restart the panel, or pick another port.</p>`;
		const listenerCard = `<div class="${card}">
			<h3 class="${h}">The public port</h3>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">Public pages have their own port, so you can forward it on your router and keep the panel itself off the internet. That port answers nothing but the public pages: no sign-in page and none of the panel.</p>
			<label class="flex items-start gap-2 mb-2 text-sm cursor-pointer">
				<input type="checkbox" id="join-on" ${l.enabled ? 'checked' : ''} class="mt-1">
				<span><b class="text-gray-900 dark:text-white">Turn public pages on</b><br><span class="${note}">Each server's page still has to be turned on below.</span></span>
			</label>
			<label class="flex items-start gap-2 mb-3 text-sm cursor-pointer">
				<input type="checkbox" id="join-index" ${l.index ? 'checked' : ''} class="mt-1">
				<span><b class="text-gray-900 dark:text-white">Also list the public pages at /join</b><br><span class="${note}">Off: a page is found only by its own link.</span></span>
			</label>
			<label class="flex items-start gap-2 mb-3 text-sm cursor-pointer">
				<input type="checkbox" id="join-header" ${l.header ? 'checked' : ''} class="mt-1">
				<span><b class="text-gray-900 dark:text-white">Show the site menu on each server's page</b><br><span class="${note}">The list at /join and the Community page always have it, so they read as one website. Off: a server's page stands alone, which suits a link given to one person.</span></span>
			</label>
			<label class="flex items-start gap-2 mb-3 text-sm cursor-pointer">
				<input type="checkbox" id="join-newtab" ${l.newtab ? 'checked' : ''} class="mt-1">
				<span><b class="text-gray-900 dark:text-white">Open a server's page in a new tab</b><br><span class="${note}">For links from the list, the menu and the Community page.</span></span>
			</label>
			<div class="flex flex-wrap items-end gap-2">
				<label class="${note}">Port<br><input id="join-port" type="number" min="1" max="65535" value="${esc(l.port)}" class="${field} w-28 mt-1"></label>
				<button onclick="ServerApp.saveJoinListener(this)" class="${btn} bg-theme hover-bg-theme text-white">Save</button>
			</div>
			${state}${msg('')}
			<p class="${note} mt-2">The port is opened in this server's firewall. For players outside your home, forward TCP ${esc(l.port)} to this machine on your router as well.</p>
		</div>`;

		const px = d.proxy || { addresses: [], only: false, url: '', cloudflare: false, haproxy: '', cloudflared: '' };
		const proxyCard = `<div class="${card}">
			<h3 class="${h}">Through a proxy (HAProxy or Cloudflare, optional)</h3>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">Already run HAProxy (for example on pfSense) or Cloudflare? Send <span class="font-mono">/join</span> on your own domain to the port above, and players get the pages with your domain and certificate. The port above keeps working too.</p>
			<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
				<label class="${note}">The proxy's address<input id="join-proxies" maxlength="300" value="${esc(px.addresses.join(', '))}" placeholder="10.0.0.1" class="${field} w-full mt-1 font-mono">
					<span class="block mt-1">The address HAProxy or a Cloudflare Tunnel connects from: pfSense's LAN address, or 127.0.0.1 for a tunnel on this machine. Only requests from it may say which player they are for, so each player keeps their own limit.</span></label>
				<label class="${note}">Address players open<input id="join-url" maxlength="200" value="${esc(px.tunnel || px.url)}" placeholder="https://play.example.com" class="${field} w-full mt-1 font-mono${px.tunnel ? ' opacity-70' : ''}" ${px.tunnel ? 'readonly' : ''}>
					<span class="block mt-1">${px.tunnel ? `Set by <button type="button" onclick="ServerApp.openPanelSettings('tunnel')" class="underline text-theme">Cloudflare Tunnel</button> (its public pages' name). Every join link uses it. Your own address comes back if the tunnel's join name is removed.` : 'Used for every join link the panel shows, and for Sign in with Discord on public pages. Empty: the address from Port forwarding with the port above.'}</span></label>
			</div>
			<label class="flex items-start gap-2 mt-3 text-sm cursor-pointer">
				<input type="checkbox" id="join-cloudflare" ${px.cloudflare ? 'checked' : ''} class="mt-1">
				<span><b class="text-gray-900 dark:text-white">Cloudflare's proxy (orange cloud) sends players here</b><br><span class="${note}">For a domain proxied by Cloudflare with a port forwarded on your router (Cloudflare carries 443, 8443 or 2053, not 8444). Requests from Cloudflare's own addresses may name the player. Not needed for a Cloudflare Tunnel.</span></span>
			</label>
			<label class="flex items-start gap-2 mt-3 text-sm cursor-pointer">
				<input type="checkbox" id="join-proxy-only" ${px.only ? 'checked' : ''} class="mt-1">
				<span><b class="text-gray-900 dark:text-white">Only through the proxy</b><br><span class="${note}">The port above answers nobody but the proxy. Don't forward it on your router then.</span></span>
			</label>
			<div class="flex flex-wrap gap-2 mt-3">
				<button onclick="ServerApp.saveJoinProxy(this)" class="${btn} bg-theme hover-bg-theme text-white">Save</button>
			</div>
			${msg('proxy')}
			<details class="mt-3"><summary class="text-sm font-bold text-gray-900 dark:text-white cursor-pointer">HAProxy settings to copy</summary>
				<pre id="join-haproxy" class="mt-2 p-3 rounded bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 text-xs font-mono whitespace-pre overflow-x-auto text-gray-800 dark:text-gray-200">${esc(px.haproxy)}</pre>
				<button onclick="ServerApp.copyJoinLink(document.getElementById('join-haproxy').innerText, this)" class="${grey} mt-2">Copy</button>
				<p class="${note} mt-2">On pfSense: Services &gt; HAProxy. The manual's "Public pages through a proxy" section shows each screen.</p>
			</details>
			<details class="mt-3"><summary class="text-sm font-bold text-gray-900 dark:text-white cursor-pointer">Cloudflare Tunnel settings to copy</summary>
				<pre id="join-cloudflared" class="mt-2 p-3 rounded bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 text-xs font-mono whitespace-pre overflow-x-auto text-gray-800 dark:text-gray-200">${esc(px.cloudflared)}</pre>
				<button onclick="ServerApp.copyJoinLink(document.getElementById('join-cloudflared').innerText, this)" class="${grey} mt-2">Copy</button>
				<p class="${note} mt-2">For cloudflared on this machine. In the Cloudflare dashboard instead: add a public hostname with path <span class="font-mono">^/join</span>, the service above, and No TLS Verify on. Then enter 127.0.0.1 as the proxy's address.</p>
			</details>
		</div>`;

		const addressCard = d.public_address ? '' : `<div class="${card}">${warn(`No internet address is set yet, so the pages can't tell players what to type. Set it under <button onclick="ServerApp.openPorts()" class="underline font-bold">🔀 Port forwarding</button>, or type an address for each server below.`)}</div>`;

		const row = (m, s) => {
			const key = `${m.id}/${s.name}`, id = this.joinId(key), p = s.page, open = !!this.joinOpen[key];
			const url = `${base}/${encodeURIComponent(s.path)}`;
			const kind = [s.edition, s.loader && s.loader !== 'Vanilla' ? s.loader : '', s.minecraft].filter(Boolean).join(' · ');
			const live = p.enabled && l.enabled;
			const badge = p.enabled
				? `<span class="text-xs font-bold px-2 py-0.5 rounded bg-green-100 dark:bg-green-900/40 text-green-700 dark:text-green-300">${p.unlisted ? 'Public, unlisted' : 'Public'}</span>`
				: `<span class="text-xs font-bold px-2 py-0.5 rounded bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300">Off</span>`;
			const link = !p.enabled ? '' : `<div class="flex flex-wrap items-center gap-2 mt-2">
					<a href="${esc(url)}" target="_blank" rel="noopener" class="text-sm font-mono break-all underline text-theme">${esc(url)}</a>
					<button onclick="ServerApp.copyJoinLink('${esc(url)}', this)" class="${grey}">Copy link</button>
				</div>${live ? '' : `<p class="${note} mt-1">The link works once public pages are turned on above.</p>`}`;
			const form = !open ? '' : `<div class="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700 space-y-3">
				<label class="flex items-start gap-2 text-sm cursor-pointer">
					<input type="checkbox" id="join-enabled-${id}" ${p.enabled ? 'checked' : ''} class="mt-1">
					<span><b class="text-gray-900 dark:text-white">Make this server's join page public</b><br><span class="${note}">Anyone with the link sees the server's name, version, whether it's online, how many are playing and how to join.</span></span>
				</label>
				<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
					<label class="${note}">Link name<input id="join-slug-${id}" maxlength="40" value="${esc(p.slug)}" class="${field} w-full mt-1 font-mono">
						<span class="block mt-1 break-all">The page's web link: ${d.public_url ? `${esc(d.public_url)}/<b>${esc(p.slug)}</b>` : `/join/<b>${esc(p.slug)}</b>`}${(d.proxy || {}).tunnel ? ` (web address set by <button type="button" onclick="ServerApp.openPanelSettings('tunnel')" class="underline text-theme">Cloudflare Tunnel</button>)` : ''}</span></label>
					<label class="${note}">Server address in Minecraft<input id="join-address-${id}" maxlength="260" value="${esc(p.address)}" placeholder="${esc(d.public_address || 'play.example.com')}" class="${field} w-full mt-1 font-mono">
						<span class="block mt-1">What players type in Minecraft under Multiplayer → Add Server, shown on the page. It's the game server, not the page's web link. Empty: ${d.public_address ? `<b>${esc(d.public_address)}</b>, from Port forwarding,` : 'the address from Port forwarding'} with this server's port. Add <span class="font-mono">:port</span> if the router shows a different one outside.</span></label>
				</div>
				<label class="flex items-start gap-2 text-sm cursor-pointer">
					<input type="checkbox" id="join-unlisted-${id}" ${p.unlisted ? 'checked' : ''} class="mt-1">
					<span><b class="text-gray-900 dark:text-white">Unlisted: use a random link instead of the link name</b><br><span class="${note}">For a friends-only server. The page can't be guessed and never appears in the list at /join.${p.unlisted && p.enabled ? ` <button onclick="ServerApp.saveJoinPage('${esc(m.id)}', '${esc(s.name)}', this, true)" class="underline text-theme">Make a new link</button> (the old one stops working).` : ''}</span></span>
				</label>
				<label class="flex items-start gap-2 text-sm cursor-pointer">
					<input type="checkbox" id="join-players-${id}" ${p.show_players ? 'checked' : ''} class="mt-1">
					<span><b class="text-gray-900 dark:text-white">Show who is playing</b><br><span class="${note}">Off: only the number of players is shown, never their names.</span></span>
				</label>
				<label class="flex items-start gap-2 text-sm cursor-pointer">
					<input type="checkbox" id="join-start-${id}" ${p.allow_start ? 'checked' : ''} class="mt-1">
					<span><b class="text-gray-900 dark:text-white">Let visitors start the server</b><br><span class="${note}">Shows <b>Start the server</b> on the page while it is stopped, so a friend can start it and join. Anyone who can open the page can press it: one start every 2 minutes per server, and 3 an hour per visitor. On a page open to anyone it never stops a server (for Stop, see Who can see this page below)${s.sleep ? '' : '; with Sleep mode (Maintenance tab) it stops by itself again when nobody plays'}.</span></span>
				</label>
				<label class="flex items-start gap-2 text-sm cursor-pointer">
					<input type="checkbox" id="join-map-${id}" ${p.show_map ? 'checked' : ''} class="mt-1">
					<span><b class="text-gray-900 dark:text-white">Show the world map</b><br><span class="${note}">Adds <b>Open the map</b> to the page, for the map in the server's World &amp; Maps tab (add one there first). With Who can see this page set to by permission, the <b>See the map</b> tick says who may open it.</span></span>
				</label>
				<label class="flex items-start gap-2 text-sm cursor-pointer ml-6">
					<input type="checkbox" id="join-map-players-${id}" ${p.map_players ? 'checked' : ''} class="mt-1">
					<span>Show where players are on that map<br><span class="${note}">Off: visitors see the world, never where anyone is right now.</span></span>
				</label>
				<label class="flex items-start gap-2 text-sm cursor-pointer ml-6">
					<input type="checkbox" id="join-map-land-${id}" ${p.map_land ? 'checked' : ''} class="mt-1">
					<span>Let visitors make new land as they look around<br><span class="${note}">While the server runs, the land a visitor looks at that nobody has explored yet is made, up to 500 blocks around their view (BlueMap maps). Off: only people in the panel make land.</span></span>
				</label>
				${this.joinAccessHtml(key, id, p, d.signin || {})}
				${this.joinDiscordHtml(key, id, s)}
				<label class="flex items-start gap-2 text-sm cursor-pointer">
					<input type="checkbox" id="join-in-discord-${id}" ${(p.show_in_discord === null || p.show_in_discord === undefined ? !p.unlisted : p.show_in_discord) ? 'checked' : ''} class="mt-1">
					<span><b class="text-gray-900 dark:text-white">Show in Discord's server list</b><br><span class="${note}">When the server list is on (Panel Settings, Discord), this server gets a message there, in a channel only the people who may see this page can open.</span></span>
				</label>
				<label class="${note} block">A note for players (rules, when you play)<textarea id="join-note-${id}" rows="3" maxlength="600" class="${field} w-full mt-1">${esc(p.note)}</textarea></label>
				<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
					<label class="${note}">A link of your own (a Discord invite, a website)${this.joinLinkPickHtml(key, id, s, p)}</label>
					<label class="${note}">What the link's button says<input id="join-link-label-${id}" maxlength="40" value="${esc(p.link_label)}" placeholder="Join our Discord" class="${field} w-full mt-1"></label>
				</div>
				${s.mods ? `<label class="${note} block">Where players get the mods<input id="join-pack-url-${id}" maxlength="300" value="${esc(p.pack_url)}" placeholder="https://www.curseforge.com/minecraft/modpacks/..." class="${field} w-full mt-1">
					<span class="block mt-1">A server made from a Modrinth modpack links to that exact pack by itself. For anything else, paste the pack's page here.</span></label>` : ''}
				<div class="flex flex-wrap gap-2">
					<button onclick="ServerApp.saveJoinPage('${esc(m.id)}', '${esc(s.name)}', this)" class="${btn} bg-theme hover-bg-theme text-white">Save page</button>
					<button onclick="ServerApp.toggleJoinForm('${esc(key)}')" class="${grey}">Close</button>
				</div>
				<p id="join-msg-${id}" class="hidden"></p>
			</div>`;
			return `<div class="py-3 border-b border-gray-100 dark:border-gray-700/60 last:border-b-0">
				<div class="flex flex-wrap items-center justify-between gap-2">
					<div class="min-w-0">
						<p class="font-bold text-gray-900 dark:text-white break-words">${esc(s.name)} ${badge}</p>
						<p class="${note}">${esc(kind)}${multi ? ` · ${m.local ? esc(m.name) : '🌐 ' + esc(m.name)}` : ''}</p>
					</div>
					<span class="flex flex-wrap gap-2"><button onclick="ServerApp.sendInviteOpen('${esc(m.id)}', '${esc(s.name)}')" class="${grey}">Send invite</button>
					<button onclick="ServerApp.toggleJoinForm('${esc(key)}')" class="${grey}">${open ? 'Close' : p.enabled ? 'Change' : 'Set up'}</button></span>
				</div>
				${link}${msg(key)}${form}
			</div>`;
		};
		const rows = d.members.flatMap(m => m.servers.map(s => row(m, s))).join('');
		const down = d.members.filter(m => m.state !== 'ok').map(m => `<li>🌐 ${esc(m.name)}: couldn't be reached (${esc(m.error || m.state)}), so its servers aren't listed. Their pages show as offline meanwhile.</li>`).join('');
		const serversCard = `<div class="${card}">
			<h3 class="${h}">Servers</h3>
			${rows || `<p class="text-sm text-gray-500">No servers yet.</p>`}
			${down ? `<ul class="${note} list-disc ml-5 mt-3">${down}</ul>` : ''}
		</div>`;

		document.getElementById('join-body').innerHTML = listenerCard + proxyCard + addressCard + serversCard;
		Object.keys(this.joinOpen || {}).filter(k => this.joinOpen[k]).forEach(k => this.renderJoinRules(k));
		this.joinNote = null;
	},

	async loadPorts() {
		const body = document.getElementById('ports-body');
		if (!this.portsData) body.innerHTML = '<p class="text-gray-500">Loading...</p>';
		try {
			const res = await fetch('/api/port-forwarding');
			if (!res.ok) throw new Error(await this.apiError(res));
			this.portsData = await res.json();
		} catch (e) {
			body.innerHTML = this.loadFailed('port forwarding', e, 'loadPorts');
			return;
		}
		this.renderPorts();
	},

	setPortsRouter(kind) {
		this.portsRouter = kind;
		try { localStorage.setItem('rp_portsRouter', kind); } catch (e) { /* only a convenience */ }
		this.renderPorts();
	},

	async saveMachineAddress() {
		const res = await fetch('/api/port-forwarding/machine', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ machine_ip: document.getElementById('ports-machine-ip').value.trim(),
				router_ip: document.getElementById('ports-router-ip').value.trim() }) });
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.portsCheck = null;
		this.loadPorts();
	},

	async savePublicAddress() {
		const value = document.getElementById('ports-public').value.trim();
		const res = await fetch('/api/port-forwarding/settings', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ public_address: value }) });
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.portsCheck = null;
		this.loadPorts();
	},

	async lookupPublicAddress(btn) {
		const note = document.getElementById('ports-lookup-note');
		btn.disabled = true;
		note.className = 'text-xs text-gray-500 mt-2';
		note.innerText = 'Asking the router...';
		const res = await fetch('/api/port-forwarding/lookup', { method: 'POST' });
		btn.disabled = false;
		if (!res.ok) {
			note.className = 'text-xs text-yellow-700 dark:text-yellow-300 mt-2';
			note.innerText = await this.apiError(res);
			return;
		}
		const d = await res.json();
		document.getElementById('ports-public').value = d.address;
		note.innerText = `The router at ${d.gateway} says its internet address is ${d.address} (asked with ${d.method}). Press Save to keep it.`;
	},

	// 1.29.2: a node on another internet connection (core/publicip.py). The same choice as
	// Settings > Server names: one store.
	async savePortsNode(id) {
		const mode = document.getElementById(`pf-node-mode-${id}`).value;
		const ip = (document.getElementById(`pf-node-ip-${id}`) || {}).value || '';
		const res = await fetch(`/api/port-forwarding/nodes/${encodeURIComponent(id)}`, { method: 'PUT',
			headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ mode, ip }) });
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.portsCheck = null;
		this.loadPorts();
	},

	portsNodeMode(id) {
		const own = document.getElementById(`pf-node-mode-${id}`).value === 'own';
		document.getElementById(`pf-node-ip-${id}`).classList.toggle('hidden', !own);
	},

	async askPortsNodes(btn) {
		btn.disabled = true;
		btn.innerText = 'Asking...';
		const res = await fetch('/api/port-forwarding/nodes/refresh', { method: 'POST' });
		btn.disabled = false;
		btn.innerText = 'Ask the nodes now';
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.portsData = await res.json();
		this.portsCheck = null;
		this.renderPorts();
	},

	// Open on router (1.33.4): each machine asks the router (UPnP) for its own servers' forwards;
	// a node is switched through the master's proxy
	portsRouterCard() {
		const d = this.portsData, esc = t => this.escapeHtml(String(t ?? ''));
		const multi = d.members.length > 1;
		const rows = d.members.filter(m => m.state === 'ok').map(m => {
			const r = m.router, node = m.local ? '' : m.id;
			const name = multi ? `<b>${esc(m.name)}</b> ` : '';
			if (!r) return `<li>${name}<span class="text-gray-500">runs an older RedstonePanel: update it to use this.</span></li>`;
			const open = Object.values(r.rows || {}).filter(x => x.state === 'open').length;
			const bad = Object.entries(r.rows || {}).filter(([, x]) => x.state !== 'open');
			const moved = Object.entries(r.outside || {}).flatMap(([srv, ports]) => Object.entries(ports)
				.filter(([k, o]) => String(o) !== k.split('/')[1]).map(([k, o]) => `${esc(srv)} ${esc(k.split('/')[0].toUpperCase())} ${esc(o)} → ${esc(k.split('/')[1])}`));
			const status = !r.enabled ? '<span class="text-gray-500">Off</span>'
				: r.error ? `<span class="text-red-600 dark:text-red-400">${esc(r.error)}</span>`
				: `<span class="text-green-700 dark:text-green-300">${open} forward${open === 1 ? '' : 's'} on the router${r.router ? ' at ' + esc(r.router) : ''}</span>`;
			return `<li class="py-2 border-b border-gray-100 dark:border-gray-700/60">
				<div class="flex flex-wrap items-center gap-3">
					${name}<label class="inline-flex items-center gap-2"><input type="checkbox" ${r.enabled ? 'checked' : ''} onchange="ServerApp.setRouter('${esc(node)}', this.checked, this.checked && !${r.enabled} && ${!!d.java_proxy} ? false : null, this)"> Open on router</label>
					<label class="inline-flex items-center gap-2 text-xs"><input type="checkbox" ${r.java ? 'checked' : ''} ${r.enabled ? '' : 'disabled'} onchange="ServerApp.setRouter('${esc(node)}', true, this.checked, this)"> Java game ports too</label>
					<span class="text-xs">${status}</span>
				</div>
				${moved.length ? `<p class="text-xs mt-1">Another machine has the usual port, so the router uses another outside port: ${moved.join(', ')}. Public pages, Discord and Server names show it.</p>` : ''}
				${bad.length ? `<p class="text-xs mt-1 text-red-700 dark:text-red-300">Not forwarded: ${bad.map(([k, x]) => `${esc(k.toUpperCase())} (${esc(x.detail || x.state)})`).join('; ')}</p>` : ''}
				${(r.restart || []).length ? `<p class="text-xs mt-1 text-yellow-700 dark:text-yellow-300">Restart ${r.restart.map(esc).join(', ')} from the panel so Bedrock players are sent to the router's gameplay port.</p>` : ''}
			</li>`;
		}).join('');
		return `<div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4">
			<h3 class="text-lg font-bold text-gray-900 dark:text-white mb-2">Open on router (UPnP)</h3>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-2">The panel asks your router to forward each server's ports to the machine it runs on, renews them and removes only the ones it made. Every server keeps its own port; when another machine already has that port on the router, this one gets the next free outside port. Off by default: turn on UPnP on the router first, and allow only these machines (see <b>How to set it up</b>). ${d.java_proxy ? 'A proxy routes Java players by name, so leave <b>Java game ports too</b> off where the proxy takes 25565.' : ''}</p>
			<ul class="text-sm text-gray-700 dark:text-gray-300">${rows}</ul>
		</div>`;
	},

	async setRouter(node, enabled, java, el) {
		if (el) el.disabled = true;
		try {
			const body = { enabled };
			if (java !== null) body.java = java;
			const r = await api('/api/port-forwarding/router', { node: node || null, method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
			if (!r.ok) { alert(await this.apiError(r)); return; }
			await this.loadPorts();
		} catch (e) {
			alert(`Open on router: ${e.message}`);
		} finally {
			if (el) el.disabled = false;
		}
	},

	portsNodesCard() {
		const d = this.portsData, esc = t => this.escapeHtml(String(t ?? ''));
		const nodes = d.role === 'master' ? d.members.filter(m => !m.local && m.public_ip) : [];
		if (!nodes.length) return '';
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'p-1.5 rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 text-gray-900 dark:text-white text-sm';
		const how = { interface: 'its own network card', router: 'asked its router', cloudflare: 'asked Cloudflare' };
		const rows = nodes.map(m => {
			const p = m.public_ip, id = esc(m.id);
			const found = p.found ? `found <b class="font-mono">${esc(p.found)}</b> (${esc(how[p.how] || 'found')}${p.at ? ', ' + esc(new Date(p.at * 1000).toLocaleTimeString()) : ''})` : 'has no address found yet';
			const uses = p.effective
				? `Its servers are reached on <b class="font-mono">${esc(p.effective)}</b>${p.name ? ` (${esc(p.name)})` : ''}: forward its ports on the router where it is. Its public pages use that address.`
				: `Its servers are reached on this panel's address${p.master_ip ? ` (<span class="font-mono">${esc(p.master_ip)}</span>)` : ''}, through this router.`;
			return `<div class="py-2 border-b border-gray-100 dark:border-gray-700 last:border-0">
				<div class="flex flex-wrap items-center gap-2">
					<span class="w-40 shrink-0 text-sm font-bold text-gray-900 dark:text-white truncate">🌐 ${esc(m.name)}</span>
					<select id="pf-node-mode-${id}" onchange="ServerApp.portsNodeMode('${id}')" class="${field}" aria-label="How to find ${esc(m.name)}'s address">
						<option value="auto" ${p.mode === 'auto' ? 'selected' : ''}>Find it by itself</option>
						<option value="same" ${p.mode === 'same' ? 'selected' : ''}>Same as this panel's</option>
						<option value="own" ${p.mode === 'own' ? 'selected' : ''}>Always use this address</option>
					</select>
					<input id="pf-node-ip-${id}" value="${esc(p.ip)}" placeholder="203.0.113.7" class="${field} w-40 font-mono ${p.mode === 'own' ? '' : 'hidden'}" aria-label="${esc(m.name)}'s public address">
					<button onclick="ServerApp.savePortsNode('${id}')" class="px-3 py-1.5 rounded text-sm font-bold bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-white">Save</button>
				</div>
				<p class="${note} mt-1">${p.mode === 'auto' ? `It ${found}. ` : ''}${uses}</p>
				${p.mode === 'auto' && p.error ? `<p class="text-xs text-yellow-700 dark:text-yellow-300 mt-1">${esc(p.error)}${p.found ? ' Its last address is kept.' : ''}</p>` : ''}
			</div>`;
		}).join('');
		return `<div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4">
			<div class="flex flex-wrap items-center justify-between gap-2 mb-2">
				<h3 class="text-lg font-bold text-gray-900 dark:text-white">Nodes at other places</h3>
				<button onclick="ServerApp.askPortsNodes(this)" class="px-3 py-2 rounded text-sm font-bold bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-white">Ask the nodes now</button>
			</div>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-2">A node on another internet connection (a VPS, another house, a second line) is reached on its own address. Every 5 minutes each node looks it up: on its own network card (a VPS), from its router (NAT-PMP or UPnP), and, only when you use Server names on Cloudflare, from Cloudflare. A node at home keeps this panel's address. Settings › Server names shows the same choice.</p>
			${rows}
		</div>`;
	},

	async checkPorts(btn) {
		btn.disabled = true;
		btn.innerText = 'Checking...';
		const res = await fetch('/api/port-forwarding/check', { method: 'POST' });
		btn.disabled = false;
		btn.innerText = 'Check from here';
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.portsCheck = await res.json();
		this.renderPorts();
	},

	// --- 1.23.1: the Port check (core/portaudit.py). Each member's report arrives with its
	// port forwarding rows; Move goes to the member that runs the server.
	portsRouterCheck: null,
	portsMoveNote: null,

	portCheckCard() {
		const d = this.portsData, esc = t => this.escapeHtml(String(t ?? ''));
		const card = 'bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4';
		const btn = 'px-3 py-1.5 rounded text-sm font-bold transition';
		const grey = `${btn} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-white`;
		const icon = { error: '⛔', warn: '⚠️', info: 'ℹ️' };
		const tone = { error: 'border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-900/30',
			warn: 'border-yellow-300 dark:border-yellow-800 bg-yellow-50 dark:bg-yellow-900/30',
			info: 'border-blue-300 dark:border-blue-800 bg-blue-50 dark:bg-blue-900/30' };
		const multi = d.members.length > 1;
		const items = [], notes = [], unknown = [];
		for (const m of d.members) {
			const pc = m.port_check;
			const where = multi ? ` <span class="text-xs text-gray-500">(${m.local ? esc(m.name) : '🌐 ' + esc(m.name)})</span>` : '';
			if (m.state !== 'ok') continue;
			if (!pc) { notes.push(`${esc(m.name)} runs an older RedstonePanel without the Port check. Update it to see its ports.`); continue; }
			if (pc.error) { notes.push(`${esc(m.name)}: the Port check couldn't run (${esc(pc.error)}).`); continue; }
			for (const p of pc.problems || []) {
				if (p.fix === 'auto') continue;
				const holders = (p.holders || []).filter(h => h.exe || h.command || h.service || h.container);
				const details = holders.length ? `<details class="mt-1"><summary class="cursor-pointer text-xs text-theme">Which program</summary>
					<dl class="mt-1 text-xs grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5">${holders.map(h => [
						['Program', h.program], ['Process', h.pid], ['Path', h.exe], ['Command', h.command],
						[h.service && h.service.endsWith('.service') ? 'systemd unit' : 'Service', h.service],
						['Container', h.container], ['Account', h.user]].filter(x => x[1]).map(x =>
						`<dt class="text-gray-500">${esc(x[0])}</dt><dd class="font-mono break-all">${esc(x[1])}</dd>`).join('')).join('<dt class="col-span-2 border-t border-gray-200 dark:border-gray-700 my-1"></dt>')}</dl></details>` : '';
				const move = p.fix === 'move' && p.server
					? ` <button onclick="ServerApp.portCheckMove(${this.jsArg(m.local ? null : m.id)}, ${this.jsArg(p.server)}, this)" class="${grey} ml-1">Move to a free port</button>` : '';
				const open = p.server ? ` <button onclick="ServerApp.openServerByName(${this.jsArg(p.server)}, '')" class="underline text-theme whitespace-nowrap">Open ${esc(p.server)}</button>` : '';
				items.push(`<div class="text-sm p-2 rounded border ${tone[p.level] || tone.warn} text-gray-900 dark:text-gray-100">${icon[p.level] || '⚠️'} ${esc(p.text)}${where}${move}${open}${details}</div>`);
			}
			for (const [server, moves] of Object.entries(pc.moved || {})) {
				for (const mv of moves) items.push(`<div class="text-sm p-2 rounded border ${tone.info} text-gray-900 dark:text-gray-100">${icon.info} The panel moved ${esc(server)}'s ${esc(mv.label)} from ${esc(mv.old)} to ${esc(mv.new)} (${esc(mv.why)}). ${esc(server)} uses it from its next start.${where}</div>`);
			}
			for (const u of pc.unknown || []) unknown.push(`<span class="font-mono whitespace-nowrap">${esc(u.server)} ${esc(u.proto.toUpperCase())} ${esc(u.port)}</span>`);
		}
		const moved = this.portsMoveNote ? `<p class="text-sm mt-2 ${this.portsMoveNote.ok ? 'text-green-700 dark:text-green-400' : 'text-red-500'}">${esc(this.portsMoveNote.text)}</p>` : '';
		const rc = this.portsRouterCheck;
		const router = rc ? `<div class="mt-3 text-sm">${rc.answered
			? (rc.problems.length ? rc.problems.map(p => `<div class="p-2 mt-1 rounded border ${tone[p.level] || tone.warn} text-gray-900 dark:text-gray-100">${icon[p.level] || '⚠️'} ${esc(p.text)}</div>`).join('')
				: `<p class="text-green-700 dark:text-green-400">✅ The router's ${rc.mappings} forward${rc.mappings === 1 ? '' : 's'} match the servers.</p>`)
			: ''}<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">${esc(rc.note || '')}</p></div>` : '';
		return `<div class="${card}">
			<div class="flex flex-wrap items-center justify-between gap-2 mb-2">
				<h3 class="text-lg font-bold text-gray-900 dark:text-white">Port check</h3>
				<button onclick="ServerApp.portCheckRouter(this)" class="${grey}">Check the router</button>
			</div>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">Every port the servers and the panel need, and what is really using it on ${multi ? 'each machine' : 'this machine'}. The panel moves RCON, Query and mod ports by itself; it never stops another program or changes your router.</p>
			${items.length ? `<div class="space-y-2">${items.join('')}</div>` : '<p class="text-sm text-green-700 dark:text-green-400">✅ No port conflicts found.</p>'}
			${moved}
			${notes.length ? `<ul class="list-disc ml-5 mt-3 text-sm text-gray-600 dark:text-gray-300">${notes.map(n => `<li>${n}</li>`).join('')}</ul>` : ''}
			${unknown.length ? `<p class="text-xs text-gray-500 dark:text-gray-400 mt-3">Ports servers opened through a mod or plugin the panel doesn't know (no other server or mod is given them): ${unknown.join(', ')}.</p>` : ''}
			${router}
		</div>`;
	},

	async portCheckMove(node, server, btn) {
		if (!await rpConfirm(`Move ${server} to the next free port? If it's running it is stopped and started again, and players use the new port from then on.`)) return;
		btn.disabled = true;
		btn.innerText = 'Moving...';
		const res = await fetch(apiUrl(`/api/servers/${encodeURIComponent(server)}/ports/move`, node), {
			method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
		this.portsMoveNote = res.ok ? { ok: true, text: `${server}: ${(await res.json()).note}` } : { ok: false, text: await this.apiError(res) };
		this.loadPorts();
	},

	async portCheckRouter(btn) {
		btn.disabled = true;
		btn.innerText = 'Asking the router...';
		const res = await fetch('/api/port-check/router', { method: 'POST' });
		btn.disabled = false;
		btn.innerText = 'Check the router';
		if (!res.ok) { alert(await this.apiError(res)); return; }
		this.portsRouterCheck = await res.json();
		this.renderPorts();
	},

	// Every row of every server on every member, with where it goes
	portsRouterNote(x) {
		const r = x.m && x.m.router;
		if (!r || !r.enabled || x.r.kind !== 'forward') return '';
		const st = (r.rows || {})[`${x.r.proto}/${x.r.inside}`];
		if (!st) return '';
		return st.state === 'open'
			? '<div class="text-xs text-green-700 dark:text-green-300">✓ Forwarded on the router by the panel (UPnP)</div>'
			: `<div class="text-xs text-red-700 dark:text-red-300">Not forwarded on the router: ${this.escapeHtml(st.detail || st.state)}</div>`;
	},

	portsRows() {
		const out = [];
		for (const m of this.portsData.members) {
			for (const s of m.servers || []) {
				for (const r of s.rows || []) out.push({ m, s, r, ip: m.forward_to || '?' });
			}
			for (const r of m.machine || []) out.push({ m, s: null, r, ip: m.forward_to || '?' });
		}
		return out;
	},

	portsJoinAddress(s, rows, m) {
		const addr = (m && m.public_ip && m.public_ip.effective) || this.portsData.public_address || 'your-public-address';
		const game = rows.find(x => x.s === s && x.r.kind === 'forward');
		if (!game) return null;
		if (s.edition === 'Java') return game.r.port === '25565' ? addr : `${addr}:${game.r.port}`;
		return `${addr}, port ${game.r.port}`;
	},

	portsText() {
		return this.portsRows().filter(x => x.r.kind === 'forward').map(x =>
			`${x.r.proto.toUpperCase()} ${x.r.port.replace(':', '-')} -> ${x.ip}:${x.r.inside.replace(':', '-')}  ${x.s.name} (${x.r.what})${x.m.local ? '' : ' on ' + x.m.name}`).join('\n');
	},

	async copyPorts() {
		const text = this.portsText();
		if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).catch(async () => await rpPrompt('Copy the list:', text));
		else await rpPrompt('Copy the list:', text);
	},

	// pfSense takes TCP and UDP for the same port in one rule (Protocol: TCP/UDP)
	portsRules() {
		const rules = [];
		for (const x of this.portsRows().filter(x => x.r.kind === 'forward')) {
			const same = rules.find(y => y.ip === x.ip && y.port === x.r.port && y.inside === x.r.inside && y.server === x.s.name);
			if (same) { if (!same.protos.includes(x.r.proto)) same.protos.push(x.r.proto); continue; }
			rules.push({ ip: x.ip, port: x.r.port, inside: x.r.inside, protos: [x.r.proto], server: x.s.name,
				member: x.m.local ? '' : x.m.name });
		}
		return rules;
	},

	portsCheckCell(x) {
		if (!this.portsCheck || !x.s) return '';
		const hit = this.portsCheck.results.find(c => c.member === x.m.id && c.server === x.s.name && c.port === x.r.port && c.proto === x.r.proto);
		if (!hit) return '';
		if (hit.result === 'reached') {
			return hit.same_server === false
				? `<span class="text-yellow-700 dark:text-yellow-300" title="${this.escapeHtml(hit.answer?.motd || '')}">⚠️ Another server answered</span>`
				: '<span class="text-green-700 dark:text-green-400">✅ Reached</span>';
		}
		if (hit.result === 'no_answer') return `<span class="text-gray-600 dark:text-gray-300" title="${this.escapeHtml(hit.error || '')}">❔ No answer</span>`;
		return '<span class="text-gray-400" title="UDP ports without a ping can\'t be tried this way">— Not tried</span>';
	},

	// 1.34.3: the router answered UPnP as pfSense, OPNsense or another FreeBSD miniupnpd, and a machine here has
	// a Bedrock server: the outgoing port must stay the same (static port), or players outside fail at the trust prompt
	routerTip(d) {
		const esc = t => this.escapeHtml(String(t ?? ''));
		const hits = (d.members || []).filter(m => m.router_device && ['pfsense', 'opnsense', 'freebsd'].includes(m.router_device.kind)
			&& (m.servers || []).some(s => s.edition === 'Bedrock'));
		if (!hits.length) return '';
		const kind = hits[0].router_device.kind, name = { pfsense: 'pfSense', opnsense: 'OPNsense', freebsd: 'pfSense or OPNsense (a FreeBSD router)' }[kind];
		const machines = hits.map(m => `${esc(m.name)} (${esc(m.lan_ip || '?')})`).join(', ');
		const menu = kind === 'opnsense' ? 'Firewall &gt; NAT &gt; Outbound, <b>Hybrid outbound NAT rule generation</b>, then add a rule with <b>Static-port</b> on'
			: 'Firewall &gt; NAT &gt; Outbound, <b>Hybrid Outbound NAT</b>, then add a rule with <b>Static Port</b> ticked';
		return `<div class="mt-3 p-3 rounded border border-yellow-300 dark:border-yellow-700 bg-yellow-50 dark:bg-yellow-900/30 text-sm text-gray-800 dark:text-gray-200">
			<p class="font-bold">Your router looks like ${esc(name)}: Bedrock needs one more rule</p>
			<p class="mt-1">${esc(name)} changes the outgoing port of traffic from your network. Bedrock (1.26.50 and later) needs that port kept the same, or players outside get as far as the trust prompt and then an error. For each machine with a Bedrock server (${machines}): ${menu}, with Interface WAN and the machine's address <code>/32</code> as the source. The server's <code>server-udp-ports</code> also needs your public address (<b>Open on router</b> writes it). Java servers don't need this. <a href="https://github.com/qrussell/redstonepanel/blob/main/docs/guide/guides/setup-guides.md#e-bedrock-behind-pfsense-or-opnsense" target="_blank" rel="noopener" class="underline text-theme">Step by step ↗</a></p>
		</div>`;
	},

	renderPorts() {
		const d = this.portsData, esc = t => this.escapeHtml(String(t ?? ''));
		const rows = this.portsRows();
		const fwd = rows.filter(x => x.r.kind === 'forward');
		const optional = rows.filter(x => x.r.kind === 'optional');
		const closed = rows.filter(x => ['lan', 'never', 'ipv6'].includes(x.r.kind));
		const card = 'bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4';
		const h = 'text-lg font-bold text-gray-900 dark:text-white mb-2';
		const btn = 'px-3 py-2 rounded text-sm font-bold transition';
		const grey = `${btn} bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-800 dark:text-white`;
		const warn = t => `<p class="text-sm p-3 rounded bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-200 border border-yellow-300 dark:border-yellow-700">${t}</p>`;
		const own = m => (m.public_ip && m.public_ip.effective) || '';
		const memberLabel = m => m.local ? esc(m.name) : `🌐 ${esc(m.name)}${own(m) ? ` <span class="text-yellow-700 dark:text-yellow-300">(its own router, ${esc(own(m))})</span>` : ''}`;
		const multi = d.members.length > 1;
		const proto = p => p.toUpperCase();
		const port = p => esc(String(p).replace(':', '–'));

		document.getElementById('ports-subtitle').innerText = fwd.length
			? `${fwd.length} port${fwd.length === 1 ? '' : 's'} to forward on your internet router so players outside your home can join.`
			: 'What to set up on your internet router so players outside your home can join.';

		// 1. The public address
		const kindNote = {
			cgnat: warn(`<b>${esc(d.public_address)}</b> is a carrier-grade NAT address: your internet provider shares one address between many customers, so forwarding ports on your own router can't work. Ask the provider for a public IPv4 address (often called a static or dedicated IP).`),
			private: warn(`<b>${esc(d.public_address)}</b> is a private address, so there's another router in front of yours (double NAT), usually the provider's modem. Put the modem in bridge mode, or forward the same ports on the modem to your router's WAN address as well.`),
		}[d.public_kind] || '';
		const addressCard = `<div class="${card}">
			<h3 class="${h}">Your internet address</h3>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">The address players type to reach you from outside: your router's WAN address, or a dynamic DNS name that points to it. The panel only asks your own router for it, never an outside website.</p>
			<div class="flex flex-wrap gap-2">
				<input id="ports-public" value="${esc(d.public_address)}" placeholder="e.g. 81.2.69.160 or play.example.com" class="flex-1 min-w-0 sm:min-w-[16rem] p-2 rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 text-gray-900 dark:text-white">
				<button onclick="ServerApp.savePublicAddress()" class="${btn} bg-theme hover-bg-theme text-white">Save</button>
				<button onclick="ServerApp.lookupPublicAddress(this)" class="${grey}">Ask the router</button>
			</div>
			<p id="ports-lookup-note" class="text-xs text-gray-500 mt-2">“Ask the router” uses NAT-PMP or UPnP on your router (${esc(d.members[0].gateway || 'no gateway found')}). On pfSense they're under Services &gt; UPnP &amp; NAT-PMP and are off by default; the WAN address is also on the pfSense Dashboard.</p>
			${kindNote ? `<div class="mt-3">${kindNote}</div>` : ''}
			${this.routerTip(d)}
		</div>`;

		// 2. Ports two servers both need on the one public address
		const clashes = (d.conflicts || []).map(c => `<li><b>${proto(c.proto)} ${port(c.port)}</b>: ${c.users.map(u => `${esc(u.server)}${multi ? ' on ' + esc(u.member) : ''}`).join(' and ')}</li>`).join('');
		const clashCard = clashes ? `<div class="p-4 rounded-lg bg-red-50 dark:bg-red-900/30 border border-red-300 dark:border-red-700 text-sm text-red-800 dark:text-red-200">
			<p class="font-bold mb-1">Two servers want the same outside port</p>
			<p class="mb-2">You have one internet address, so the router can send each outside port to only one server. Give one of them another port in its Configuration tab (a Java server's players then add <code>:port</code> to the address).</p>
			<ul class="list-disc ml-5">${clashes}</ul></div>` : '';

		// 3. What to forward
		const issues = d.members.flatMap(m => (m.servers || []).flatMap(s => (s.issues || []).map(i => `<li><b>${esc(s.name)}</b>${multi ? ' on ' + memberLabel(m) : ''}: ${esc(i)}</li>`))).join('');
		// Windows: port ranges Hyper-V, WSL or Docker Desktop reserved (nothing can listen there)
		const reserved = d.members.flatMap(m => (m.reserved || []).map(r => `<span class="font-mono whitespace-nowrap">${r.start === r.end ? r.start : `${r.start}–${r.end}`}/${esc(r.proto)}</span>`));
		const reservedNote = reserved.length ? `<p class="text-xs text-gray-500 dark:text-gray-400 mt-3">Ports Windows keeps for itself right now (Hyper-V, WSL or Docker Desktop reserve them when they start; no server can use them): ${reserved.join(', ')}.</p>` : '';
		const memberNotes = d.members.map(m => {
			if (m.state !== 'ok') return `<li>${memberLabel(m)}: couldn't be reached (${esc(m.error || m.state)}), so its servers aren't listed.</li>`;
			if (m.old) return `<li>${memberLabel(m)} runs an older RedstonePanel: only its game ports are listed, and its address comes from the cluster (${esc(m.url_host)}). Update it for the full list.</li>`;
			if (!m.lan_ip) return `<li>${memberLabel(m)}: couldn't tell which address the router reaches it on.</li>`;
			if (m.image && !m.machine_ip && !m.local) return `<li>${memberLabel(m)} runs the panel in Docker and shows Docker's own address (${esc(m.lan_ip)}). On its own dashboard, set <b>This machine on your network</b> under Port forwarding.</li>`;
			return '';
		}).join('');
		const table = (list, closed = false) => { const checks = this.portsCheck && !closed; return `<div class="overflow-x-auto -mx-3 sm:mx-0"><table class="rp-cards w-full text-sm text-gray-700 dark:text-gray-300">
			<thead><tr class="text-left text-xs uppercase text-gray-500 border-b border-gray-200 dark:border-gray-700">
				<th class="py-2 pr-3">Server</th><th class="py-2 pr-3">${closed ? 'Port' : 'Outside port'}</th><th class="py-2 pr-3">Protocol</th>
				<th class="py-2 pr-3">${closed ? 'Machine' : 'Forward to'}</th><th class="py-2 pr-3">What it's for</th>${checks ? '<th class="py-2 pr-3">From here</th>' : ''}</tr></thead>
			<tbody>${list.map(x => `<tr class="border-b border-gray-100 dark:border-gray-700/60 align-top">
				<td class="rp-card-head py-2 pr-3">${x.s ? esc(x.s.name) : 'This machine'}${multi ? `<div class="text-xs text-gray-500 font-normal">${memberLabel(x.m)}</div>` : ''}</td>
				<td data-label="${closed ? 'Port' : 'Outside port'}" class="py-2 pr-3 font-mono">${port(x.r.port)}</td>
				<td data-label="Protocol" class="py-2 pr-3 font-mono">${proto(x.r.proto)}</td>
				<td data-label="${closed ? 'Machine' : 'Forward to'}" class="py-2 pr-3 font-mono">${closed ? esc(x.ip) : `${esc(x.ip)}:${port(x.r.inside)}`}</td>
				<td data-label="For" class="py-2 pr-3">${esc(x.r.what)}${x.r.note ? `<div class="text-xs text-gray-500">${esc(x.r.note)}</div>` : ''}${this.portsRouterNote(x)}${x.r.ufw === false ? `<div class="text-xs text-yellow-700 dark:text-yellow-300">${this.onWindows() ? 'Windows Defender Firewall' : 'ufw'} on this machine doesn't allow it yet.</div>` : ''}</td>
				${checks ? `<td data-label="From here" class="py-2 pr-3">${this.portsCheckCell(x)}</td>` : ''}
			</tr>`).join('')}</tbody></table></div>`; };
		const joins = d.members.flatMap(m => (m.servers || []).map(s => ({ s, a: this.portsJoinAddress(s, rows, m) })))
			.filter(j => j.a).map(j => `<li><b>${esc(j.s.name)}</b> (${esc(j.s.edition)}): <code>${esc(j.a)}</code></li>`).join('');
		const forwardCard = `<div class="${card}">
			<div class="flex flex-wrap items-center justify-between gap-2 mb-2">
				<h3 class="text-lg font-bold text-gray-900 dark:text-white">Forward these</h3>
				<div class="flex flex-wrap gap-2">
					${fwd.length ? `<button onclick="ServerApp.copyPorts()" class="${grey}">Copy as text</button>
					<button onclick="ServerApp.checkPorts(this)" ${d.public_address ? '' : 'disabled title="Save your internet address first"'} class="${grey}">Check from here</button>` : ''}
				</div>
			</div>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">One port forward per line, from your internet address to the machine the server runs on. Keep the outside port the same as the inside port unless you have a reason not to (Bedrock needs them the same).</p>
			${fwd.length ? table(fwd) : '<p class="text-sm text-gray-500">No servers yet, so there\'s nothing to forward.</p>'}
			${issues ? `<div class="mt-3">${warn('<b>Fix these first</b><ul class="list-disc ml-5 mt-1">' + issues + '</ul>')}</div>` : ''}
			${reservedNote}
			${memberNotes ? `<ul class="list-disc ml-5 mt-3 text-sm text-gray-600 dark:text-gray-300">${memberNotes}</ul>` : ''}
			${this.portsCheck ? `<p class="text-xs text-gray-500 mt-3">Checked ${esc(new Date(this.portsCheck.checked * 1000).toLocaleTimeString())} by connecting from ${esc(d.members[0].name)} to ${esc(this.portsCheck.address)}. This only works when the router loops connections back to the inside (pfSense: NAT reflection). “No answer” doesn't prove the forward is wrong: the surest test is a phone on mobile data, with Wi-Fi off.</p>` : ''}
			${joins ? `<p class="text-sm font-bold text-gray-900 dark:text-white mt-4">Players outside join with</p><ul class="list-disc ml-5 text-sm text-gray-700 dark:text-gray-300">${joins}</ul>` : ''}
		</div>`;

		// 4. Optional and closed ports
		const optionalCard = optional.length ? `<div class="${card}"><h3 class="${h}">Only if you need them</h3>${table(optional, false)}</div>` : '';
		const web = d.members[0].web || {};
		const closedCard = `<div class="${card}">
			<h3 class="${h}">Leave these closed</h3>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">Don't forward these. They're only for your home network, or they'd let strangers try to take control.</p>
			${closed.length ? table(closed, true) : ''}
			<div class="mt-3 text-sm text-gray-700 dark:text-gray-300">
				<p class="font-bold">The panel itself (${esc((web.scheme || 'http').toUpperCase())} ${esc(web.port || '')}): optional, and not recommended</p>
				<p class="mt-1">Forward it only if you must manage servers from outside, and then only with HTTPS, two-factor sign-in for every admin, and trusted-LAN sign-in off. A VPN into your home network (pfSense has WireGuard and OpenVPN) is safer: the panel then never faces the internet.${web.scheme !== 'https' ? ' <b class="text-red-600 dark:text-red-400">This panel is on plain HTTP: never forward it as it is.</b>' : ''}</p>
				${multi ? '<p class="mt-2">Cluster members talk to each other over the home network; there\'s nothing to forward for the cluster.</p>' : ''}
			</div>
		</div>`;

		// 5. How to do it on the router
		const tabBtn = (k, label) => `<button onclick="ServerApp.setPortsRouter('${k}')" class="py-2 px-4 text-sm font-bold ${this.portsRouter === k ? 'tab-active' : 'text-gray-500 dark:text-gray-400'}">${label}</button>`;
		const ips = [...new Set(d.members.filter(m => m.forward_to).map(m => `${m.local && !multi ? 'this machine' : m.name} (${m.forward_to})`))].join(', ');
		const rules = this.portsRules();
		// UPnP access list: each machine may map any outside port to its own game ports only
		const acl = d.members.filter(m => m.forward_to).map(m => {
			const ins = (m.servers || []).flatMap(s => (s.rows || []).filter(r => r.kind === 'forward')
				.flatMap(r => String(r.inside).split(':').map(Number))).filter(n => n > 0);
			return ins.length ? `allow 1024-65535 ${esc(m.forward_to)}/32 ${Math.min(...ins)}-${Math.max(...ins)}` : '';
		}).filter(Boolean).join('\n');
		const bedrockIps = d.members.filter(m => m.forward_to && (m.servers || []).some(s => s.edition === 'Bedrock'))
			.map(m => m.forward_to).join(', ');
		const pfRules = rules.map(r => `<tr class="border-b border-gray-100 dark:border-gray-700/60">
			<td class="rp-card-head py-1.5 pr-3">${esc(r.server)}${r.member ? ` <span class="text-xs text-gray-500 font-normal">on ${esc(r.member)}</span>` : ''}</td>
			<td data-label="Protocol" class="py-1.5 pr-3 font-mono">${r.protos.length > 1 ? 'TCP/UDP' : proto(r.protos[0])}</td>
			<td data-label="Port range" class="py-1.5 pr-3 font-mono">${port(r.port)}</td>
			<td data-label="Target IP" class="py-1.5 pr-3 font-mono">${esc(r.ip)}</td>
			<td data-label="Target port" class="py-1.5 pr-3 font-mono">${port(r.inside)}</td>
			<td data-label="Description" class="py-1.5 pr-3">RedstonePanel ${esc(r.server.replace(/^minecraft-/, ''))}${r.member ? ' ' + esc(r.member) : ''}</td></tr>`).join('');
		const pfsense = `<ol class="list-decimal ml-5 space-y-2">
			<li><b>Give each machine a fixed address</b> so a forward keeps pointing at the right one: Services &gt; DHCP Server &gt; LAN &gt; DHCPv4 Static Mappings (pfSense with Kea: the same page) for ${esc(ips || 'each machine')}.</li>
			<li>Go to <b>Firewall &gt; NAT &gt; Port Forward</b> and press <b>Add</b> (the arrow pointing down adds at the bottom).</li>
			<li>For each line below set <b>Interface</b> WAN, <b>Address Family</b> IPv4, the <b>Protocol</b>, <b>Destination</b> “WAN address”, the <b>Destination port range</b> (From and To), the <b>Redirect target IP</b> (type “Address or Alias”) and <b>Redirect target port</b>, a <b>Description</b>, and leave <b>Filter rule association</b> on “Add associated filter rule”. Save.
				${pfRules ? `<div class="overflow-x-auto -mx-3 sm:mx-0 mt-2"><table class="rp-cards w-full text-sm"><thead><tr class="text-left text-xs uppercase text-gray-500 border-b border-gray-200 dark:border-gray-700">
				<th class="py-1.5 pr-3">Server</th><th class="py-1.5 pr-3">Protocol</th><th class="py-1.5 pr-3">Destination port range</th><th class="py-1.5 pr-3">Redirect target IP</th><th class="py-1.5 pr-3">Redirect target port</th><th class="py-1.5 pr-3">Description</th></tr></thead><tbody>${pfRules}</tbody></table></div>` : ''}</li>
			<li>Press <b>Apply Changes</b>. pfSense adds a matching pass rule under Firewall &gt; Rules &gt; WAN for each forward.</li>
			<li><b>Optional, for players at home who use the internet address:</b> System &gt; Advanced &gt; Firewall &amp; NAT, set <b>NAT Reflection mode for port forwards</b> to “Pure NAT”, or set it on each forward. It's also what lets “Check from here” work. Players at home can always use the LAN address instead.</li>
			<li><b>IPv6:</b> IPv6 isn't forwarded. If your provider gives you IPv6 and you want players to use it, add a pass rule on Firewall &gt; Rules &gt; WAN to each machine's IPv6 address for the same ports.</li>
			<li><b>If the WAN address changes</b> (most home connections), set up Services &gt; Dynamic DNS and give players the name instead.</li>
		</ol>
		<p class="font-bold mt-4">Or let the panel make them (Open on router)</p>
		<ol class="list-decimal ml-5 space-y-2 mt-1">
			<li>Go to <b>Services &gt; UPnP IGD &amp; PCP</b> (<b>UPnP &amp; NAT-PMP</b> on older pfSense). Tick <b>Enable</b> and <b>Allow UPnP Port Mapping</b>, set <b>External Interface</b> to WAN and <b>Interfaces</b> to LAN.</li>
			<li>Tick <b>Default deny</b> and add these lines under <b>ACL entries</b>, so only these machines can ask for forwards, and only to their game ports:
				${acl ? `<pre class="mt-2 p-2 rounded bg-gray-100 dark:bg-gray-900 font-mono text-xs overflow-x-auto">${acl}</pre>` : ''}</li>
			<li>Save, then tick <b>Open on router</b> above for each machine. Its forwards show under <b>Status &gt; UPnP IGD &amp; PCP</b> as “RedstonePanel <i>server</i>”.</li>
		</ol>
		<p class="font-bold mt-4">Bedrock servers</p>
		<p class="mt-1">pfSense changes the port on traffic going out, which Bedrock's gameplay connection doesn't survive. Go to <b>Firewall &gt; NAT &gt; Outbound</b>, pick <b>Hybrid Outbound NAT rule generation</b> and save, then add a rule for each machine with Bedrock servers${bedrockIps ? ` (${esc(bedrockIps)})` : ''}: <b>Interface</b> WAN, <b>Source</b> Network, the machine's address with <b>/32</b>, <b>Translation</b> Interface Address, and tick <b>Static Port</b>. Save and <b>Apply Changes</b>.</p>`;
		const generic = `<ol class="list-decimal ml-5 space-y-2">
			<li>Sign in to your router (usually <code>http://${esc(d.members[0].gateway || '192.168.1.1')}</code>). The setting is called <b>Port Forwarding</b>, <b>Virtual Servers</b>, <b>NAT</b> or <b>Applications &amp; Gaming</b>, depending on the make.</li>
			<li><b>Give each machine a fixed address</b> first, so the forwards keep working after a restart: look for <b>DHCP reservation</b>, <b>Static lease</b> or <b>Address reservation</b>, for ${esc(ips || 'each machine')}.</li>
			<li>Add one forward per line in <b>Forward these</b>: the outside (external/public/WAN) port, the protocol, the inside (internal/private/LAN) address and port. If a line needs both TCP and UDP, pick <b>Both</b> or add two forwards.</li>
			<li>Leave <b>UPnP</b> as it is: the panel doesn't need it, and it doesn't open anything itself.</li>
			<li>Some routers have a separate firewall page; if so, allow the same ports there too.</li>
			<li>Test from outside: a phone on mobile data (Wi-Fi off), joining the address under <b>Players outside join with</b>. Many home routers can't loop back, so the internet address may not work from inside your home even when everything is right.</li>
		</ol>`;
		const away = d.members.filter(m => own(m));
		const awayNote = away.length ? `<p class="text-sm mb-3 text-gray-700 dark:text-gray-300">${away.map(m => `<b>${esc(m.name)}</b>'s forwards go on the router where it is (${esc(own(m))}), not on this one.`).join(' ')}</p>` : '';
		const howCard = `<div class="${card}">
			<h3 class="${h}">How to set it up</h3>${awayNote}
			<div class="rp-tabs flex border-b border-gray-200 dark:border-gray-700 mb-3">${tabBtn('pfsense', 'pfSense')}${tabBtn('generic', 'Other routers')}</div>
			<div class="text-sm text-gray-700 dark:text-gray-300">${this.portsRouter === 'generic' ? generic : pfsense}</div>
		</div>`;

		// 1.41.2: a panel in Docker (Mac, NAS) sees only Docker's own network: it is told this
		// machine's and the router's addresses on the home network
		const me = d.members[0] || {};
		const input = 'w-40 p-2 rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 text-gray-900 dark:text-white font-mono';
		const machineCard = me.image ? `<div class="${card}">
			<h3 class="${h}">This machine on your network</h3>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">The panel runs in Docker, so it only sees Docker's own network${me.machine_ip ? '' : ` (it found ${esc(me.lan_ip || 'no address')}${me.gateway ? '' : ' and no router'})`}. Type the address your router knows this computer by (on a Mac: System Settings &gt; Wi-Fi or Network &gt; Details) and your router's address. Port forwarding, join pages and <b>Open on router</b> then use them.</p>
			<div class="flex flex-wrap items-end gap-3">
				<label class="text-sm text-gray-700 dark:text-gray-300">This machine<br><input id="ports-machine-ip" value="${esc(me.machine_ip)}" placeholder="e.g. 10.0.0.214" class="${input}"></label>
				<label class="text-sm text-gray-700 dark:text-gray-300">Router<br><input id="ports-router-ip" value="${esc(me.router_ip)}" placeholder="e.g. 10.0.0.1" class="${input}"></label>
				<button onclick="ServerApp.saveMachineAddress()" class="${btn} bg-theme hover-bg-theme text-white">Save</button>
			</div>
			${me.machine_ip ? '' : `<div class="mt-3">${warn('Until this is set, the addresses below are Docker\'s own, which players can\'t reach.')}</div>`}
		</div>` : '';
		document.getElementById('ports-body').innerHTML = this.portCheckCard() + machineCard + addressCard + this.portsNodesCard() + this.portsRouterCard() + clashCard + forwardCard + howCard + optionalCard + closedCard;
	},

	openCluster() {
		this.hideDashboard();
		this.activeServer = null;
		this.renderSidebar();
		document.getElementById('workspace').classList.add('hidden');
		document.getElementById('cluster-view').classList.remove('hidden');
		this.setMobileTitle('🌐 Cluster', this.panelName);
		this.loadCluster();
		clearInterval(this.clusterTimer);
		this.clusterTimer = setInterval(() => { if (!document.hidden) this.loadCluster(); }, 15000);
	},

	closeCluster() {
		this.closePorts();
		clearInterval(this.clusterTimer);
		this.clusterTimer = null;
		document.getElementById('cluster-view').classList.add('hidden');
	},

	async loadCluster() {
		const box = document.getElementById('cluster-nodes');
		// 1.24.1: servers and hosts are asked at the same time; the members and their servers
		// are drawn first, and each member's CPU, memory and disk when they come
		const hosts = fetch('/api/cluster/hosts').then(h => h.ok ? h.json() : null).catch(() => null);
		const res = await fetch('/api/cluster/overview');
		if (!res.ok) {
			box.innerHTML = `<p class="text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`;
			return;
		}
		this.clusterData = await res.json();
		const open = () => !document.getElementById('cluster-view').classList.contains('hidden');
		if (open()) this.renderCluster();
		this.clusterHosts = await hosts;
		if (open()) this.renderCluster();
	},

	// A value for an inline onclick="...(here)" handler: JSON, then HTML-escaped
	jsArg(v) {
		return this.escapeHtml(JSON.stringify(String(v)));
	},

	renderCluster() {
		const d = this.clusterData, esc = t => this.escapeHtml(t);
		const all = d.nodes.flatMap(n => n.servers || []);
		document.getElementById('cluster-title').innerText = `Cluster: ${d.cluster}`;
		document.getElementById('cluster-subtitle').innerText =
			`${d.nodes.length} panel${d.nodes.length === 1 ? '' : 's'} · ${all.filter(s => s.status === 'online').length} of ${all.length} servers online · refreshes every 15 seconds`;
		const btn = 'px-3 py-1 rounded text-xs font-bold text-white transition';
		document.getElementById('cluster-nodes').innerHTML = d.nodes.map(n => {
			const ok = n.state === 'ok';
			const rows = (n.servers || []).map(s => `
				<div class="flex items-center justify-between gap-3 p-3 border-t border-gray-200 dark:border-gray-700">
					<div class="flex items-center gap-3 min-w-0">
						${this.lamp(s)}
						<div class="min-w-0">
							<div class="font-bold text-gray-900 dark:text-gray-200 truncate">${esc(s.name)}</div>
							<div class="text-xs text-gray-500">${esc(s.edition)}${s.version ? ' ' + esc(s.version) : ''} • Port ${esc(s.port)}${this.updateBadge(s)}</div>
						</div>
					</div>
					<div class="flex flex-wrap justify-end gap-2">
						${ok && (n.local || (n.cluster_api || 1) >= 2) ? `<button onclick="ServerApp.openClusterServer(${this.jsArg(n.local ? '' : n.id)}, ${this.jsArg(s.name)})" class="${btn} bg-gray-500 hover:bg-gray-600">Open</button>` : ''}
						${this.canMoveFrom(n) ? `<button onclick="ServerApp.openMoveDialog('move', ${this.jsArg(n.id)}, ${this.jsArg(s.name)})" title="Move it to another cluster member" class="${btn} bg-gray-500 hover:bg-gray-600">Move…</button>
						<button onclick="ServerApp.openMoveDialog('copy', ${this.jsArg(n.id)}, ${this.jsArg(s.name)})" title="Copy it, to another member or this one" class="${btn} bg-gray-500 hover:bg-gray-600">Copy…</button>` : ''}
						<button onclick="ServerApp.clusterPower(${this.jsArg(n.id)}, ${this.jsArg(s.name)}, 'start', this)" class="${btn} bg-green-600 hover:bg-green-700">Start</button>
						<button onclick="ServerApp.clusterPower(${this.jsArg(n.id)}, ${this.jsArg(s.name)}, 'restart', this)" class="${btn} bg-theme hover-bg-theme">Restart</button>
						<button onclick="ServerApp.clusterPower(${this.jsArg(n.id)}, ${this.jsArg(s.name)}, 'stop', this)" class="${btn} bg-red-600 hover:bg-red-700">Stop</button>
					</div>
				</div>`).join('');
			return `
				<div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 shadow">
					<div class="flex items-center justify-between gap-3 p-4">
						<div class="min-w-0">
							<h3 class="font-bold text-lg text-gray-900 dark:text-white truncate">
								<span class="${ok ? 'text-green-500' : 'text-yellow-500'}">●</span> ${esc(n.name)}
								${n.local ? '<span class="text-xs font-normal text-gray-500 dark:text-gray-400">(this panel, the master)</span>' : ''}
							</h3>
							${n.local ? '' : `<p class="text-xs text-gray-500 dark:text-gray-400 font-mono">${esc(n.url)} · RedstonePanel ${esc(n.version || '?')} · ${this.systemName(n.platform)}</p>`}
							${this.nodeResources(n.id)}
						</div>
						<div class="flex flex-wrap justify-end items-center gap-3">
						${this.canOpenNodeTerminal(n) ? `<button onclick="ServerApp.openTerminal(${this.jsArg(n.local ? '' : n.id)}, ${this.jsArg(n.name)})" title="A shell on this machine, as a Linux account" class="${btn} bg-gray-500 hover:bg-gray-600">⌨️ Terminal</button>` : ''}
						${n.local ? '' : this.canSignInToNode(n)
							? `<button onclick="ServerApp.openNodeSignedIn(${this.jsArg(n.id)}, this)" title="Opens ${esc(n.name)}'s own panel, signed in as you" class="text-sm underline text-theme whitespace-nowrap">Open dashboard ↗</button>`
							: `<a href="${esc(n.open_url || n.url)}/" target="_blank" rel="noopener" class="text-sm underline text-theme whitespace-nowrap">Open dashboard ↗</a>`}
						</div>
					</div>
					${ok ? '' : `<p class="mx-4 mb-3 text-sm p-2 rounded bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-200">⚠️ ${esc(this.clusterStates[n.state] || n.state)}${n.error ? ` <span class="text-xs">(${esc(n.error)})</span>` : ''}</p>`}
					${rows || (ok ? '<p class="px-4 pb-4 text-sm text-gray-500 dark:text-gray-400">No Minecraft servers on this panel yet.</p>' : '')}
				</div>`;
		}).join('');
	},

	// --- 1.16: move or copy a server to another cluster member (master admins) ---
	canMoveFrom(n) {
		return this.currentUser && this.currentUser.role === 'admin' && n.state === 'ok'
			&& (n.local || (n.cluster_api || 1) >= 3);
	},

	moveTargets(kind, from) {
		return (this.clusterData ? this.clusterData.nodes : [])
			.filter(n => n.state === 'ok' && (n.local || (n.cluster_api || 1) >= 3) && (kind === 'copy' || n.id !== from));
	},

	// 1.16.13: a pre-copy needs both ends on cluster contract 5 (the master itself always is)
	precopyBlocked(from) {
		const old = n => n && !n.local && (n.cluster_api || 1) < 5;
		const nodes = this.clusterData ? this.clusterData.nodes : [];
		return old(nodes.find(n => n.id === from)) || nodes.some(n => old(n));
	},

	openMoveDialog(kind, from, server) {
		const esc = t => this.escapeHtml(t);
		const targets = this.moveTargets(kind, from);
		if (!targets.length) {
			return alert('No other cluster member can take it. Each one needs RedstonePanel 1.16 or later and must be reachable from the master.');
		}
		const src = this.clusterData.nodes.find(n => n.id === from) || { name: '?' };
		const move = kind === 'move';
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		document.getElementById('modal-content').innerHTML = `
			<h2 class="text-xl font-bold text-gray-900 dark:text-white mb-2">${move ? 'Move' : 'Copy'} ${esc(server)}</h2>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">${move
				? `From <b>${esc(src.name)}</b>. The server stops while its folder is copied, then starts on the new member with the same name and ports if they're free there. Its memory, Java, backup and restart schedules and Phantom come along. The files on ${esc(src.name)} stay as a removed server until you delete them, so nothing is lost if something goes wrong.`
				: `From <b>${esc(src.name)}</b>, without stopping it (the world is saved first, as backups do). The copy gets its own name and ports where needed, and no schedules.`}</p>
			<label class="block text-sm text-gray-500 dark:text-gray-400 mb-1">To</label>
			<select id="move-to" class="${field} mb-3">${targets.map(n =>
				`<option value="${esc(n.id)}">${esc(n.name)}${n.local ? ' (this panel)' : ''}${n.id === from ? ' (same panel)' : ''}</option>`).join('')}</select>
			${move ? `<label class="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300 mb-3"><input type="checkbox" id="move-precopy" class="mt-1">
				<span><b>Pre-copy while it runs</b> (for big worlds): copy everything first while players stay on, then stop it and copy only what changed. The server is down for seconds instead of minutes.${this.precopyBlocked(from) ? ` <span class="text-xs text-gray-500 dark:text-gray-400">Needs RedstonePanel 1.16.13 or later on both members.</span>` : ''}</span></label>`
				: `<label class="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 mb-3"><input type="checkbox" id="move-start"> Start the copy when it's ready</label>`}
			<div class="flex gap-2">
				<button id="move-go" onclick="ServerApp.startMove(${this.jsArg(kind)}, ${this.jsArg(from)}, ${this.jsArg(server)})" class="flex-1 px-4 py-2 bg-theme hover-bg-theme text-white rounded font-bold">${move ? 'Move' : 'Copy'}</button>
				<button onclick="ServerApp.closeModal()" class="flex-1 px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Cancel</button>
			</div>`;
		document.getElementById('modal-overlay').classList.remove('hidden');
	},

	async startMove(kind, from, server) {
		const to = document.getElementById('move-to').value;
		const startBox = document.getElementById('move-start');
		const preBox = document.getElementById('move-precopy');
		document.getElementById('move-go').disabled = true;
		const res = await fetch('/api/cluster/moves', {
			method: 'POST', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ kind, server, from_node: from, to_node: to, start: !!(startBox && startBox.checked),
				precopy: !!(preBox && preBox.checked) })
		});
		if (!res.ok) {
			document.getElementById('move-go').disabled = false;
			return alert(await this.apiError(res));
		}
		this.watchMove(await res.json());
	},

	async watchMove(job) {
		this.renderMoveJob(job);
		if (job.state !== 'running') {
			this.loadCluster();
			this.loadServers();             // the sidebar lists servers under their member
			return;
		}
		setTimeout(async () => {
			const res = await fetch(`/api/cluster/moves/${encodeURIComponent(job.id)}`);
			if (res.ok) this.watchMove(await res.json());
		}, 1500);
	},

	renderMoveJob(job) {
		const esc = t => this.escapeHtml(t);
		const box = document.getElementById('modal-content');
		if (!box) return;
		const move = job.kind === 'move';
		const pct = job.total ? Math.min(100, Math.round(job.bytes * 100 / job.total)) : null;
		let body;
		if (job.state === 'running') {
			body = `<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">${esc(job.step)}…</p>
				${pct !== null ? `<div class="w-full h-2 rounded bg-gray-200 dark:bg-gray-700 mb-1"><div class="h-2 rounded bg-theme" style="width:${pct}%"></div></div>
				<p class="text-xs text-gray-500 dark:text-gray-400 mb-3">${this.fmtBytes(job.bytes)} of ${this.fmtBytes(job.total)}</p>` : ''}
				<p class="text-xs text-gray-500 dark:text-gray-400">You can close this; it carries on, and the console shows each step.</p>`;
		} else if (job.state === 'done') {
			const r = job.result || {};
			const changes = [r.renamed ? `its name was taken there, so it's now <b>${esc(r.name)}</b>` : '',
				r.old_port ? `port ${esc(r.old_port)} was taken there, so it now uses port <b>${esc(r.port)}</b>` : ''].filter(Boolean);
			body = `<p class="text-sm text-green-600 dark:text-green-400 font-bold mb-2">${move ? 'Moved' : 'Copied'} to ${esc(job.to.name)} as ${esc(r.name)} (port ${esc(r.port)}).</p>
				${job.downtime !== null && job.downtime !== undefined ? `<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">It was down for ${esc(job.downtime < 60 ? `${job.downtime} s` : `${Math.floor(job.downtime / 60)} min ${job.downtime % 60} s`)}${job.precopy ? ' (with a pre-copy)' : ''}.</p>` : ''}
				${changes.length ? `<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">Note: ${changes.join('; ')}.</p>` : ''}
				${job.warning ? `<p class="text-sm p-2 rounded bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-200 mb-2">⚠️ ${esc(job.warning)}</p>` : ''}
				${move && !job.warning ? `<p class="text-sm text-gray-700 dark:text-gray-300 mb-3">The old files on ${esc(job.from.name)} are kept as a removed server, ${esc(job.server)}. Once the server works on ${esc(job.to.name)}, delete them to free the space.</p>
				<button onclick="ServerApp.deleteMovedCopy(${this.jsArg(job.from.id)}, ${this.jsArg(job.server)}, this)" class="w-full mb-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded font-bold">Delete the old copy on ${esc(job.from.name)}</button>` : ''}`;
		} else {
			body = `<p class="text-sm text-red-500 font-bold mb-2">${move ? 'Moving' : 'Copying'} failed: ${esc(job.error)}</p>
				<p class="text-sm text-gray-700 dark:text-gray-300 mb-3">${esc(job.step)}</p>`;
		}
		box.innerHTML = `
			<h2 class="text-xl font-bold text-gray-900 dark:text-white mb-1">${move ? 'Moving' : 'Copying'} ${esc(job.server)}${job.precopy ? ' <span class="text-xs font-normal text-gray-500 dark:text-gray-400">with a pre-copy</span>' : ''}</h2>
			<p class="text-xs text-gray-500 dark:text-gray-400 mb-3">${esc(job.from.name)} → ${esc(job.to.name)}</p>
			${body}
			<button onclick="ServerApp.closeModal()" class="w-full px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Close</button>`;
	},

	async deleteMovedCopy(member, name, button) {
		if (!await rpConfirm(`Permanently delete the old copy of ${name} (the files the move left behind)? This can't be undone.`)) return;
		if (button) button.disabled = true;
		const res = await fetch(`/api/cluster/moved/${encodeURIComponent(member || 'local')}/${encodeURIComponent(name)}`, { method: 'DELETE' });
		if (!res.ok) {
			if (button) button.disabled = false;
			return alert(`Not deleted: ${await this.apiError(res)}`);
		}
		if (button) { button.innerText = 'Deleted'; }
		if (document.getElementById('removed-servers')) await this.loadRemovedServers();
	},

	// The master's template manager: copy a template to a node, or a node's template here
	async renderTemplateCopy(temp) {
		const box = document.getElementById('temp-copy');
		if (!box) return;
		const nodes = this.isMaster() ? this.clusterNodes.filter(n => n.state === 'ok' && (n.cluster_api || 1) >= 2) : [];
		box.innerHTML = nodes.length ? `
			<select id="temp-copy-to" class="bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white">
				${nodes.map(n => `<option value="${this.escapeHtml(n.id)}">${this.escapeHtml(n.name)}</option>`).join('')}</select>
			<button onclick="ServerApp.copyTemplateTo(${this.jsArg(temp.id)})" class="bg-gray-500 hover:bg-gray-600 text-white px-4 py-2 rounded font-bold">Copy to node</button>` : '';
	},

	async copyTemplateTo(id) {
		const node = document.getElementById('temp-copy-to').value;
		if (await this.pushTemplate(node, id)) {
			const n = this.clusterNodes.find(x => x.id === node);
			alert(`Copied to ${n ? n.name : 'the node'}.`);
		}
	},

	async renderNodeTemplates(aside) {
		if (!this.isMaster()) return;
		const esc = t => this.escapeHtml(t);
		const nodes = this.clusterNodes.filter(n => n.state === 'ok' && (n.cluster_api || 1) >= 3);
		const lists = await Promise.all(nodes.map(async n => {
			try {
				const r = await fetch(`/api/cluster/nodes/${encodeURIComponent(n.id)}/proxy/api/templates`);
				return { n, list: r.ok ? await r.json() : [] };
			} catch (e) { return { n, list: [] }; }
		}));
		const mine = new Set(this.templates.map(t => t.id));
		const html = lists.map(({ n, list }) => {
			const own = (Array.isArray(list) ? list : []).filter(t => t && !t.from_master && !mine.has(t.id));
			if (!own.length) return '';
			return `<h3 class="font-bold text-gray-500 mt-4 mb-2">On ${esc(n.name)}</h3>` + own.map(t => `
				<div class="p-3 mb-1 rounded border border-gray-200 dark:border-gray-800">
					<div class="font-bold text-gray-900 dark:text-gray-200">${esc(t.name)}</div>
					<div class="text-xs text-gray-500 mb-1">${esc(t.edition)} Template</div>
					<button onclick="ServerApp.copyTemplateHere(${this.jsArg(n.id)}, ${this.jsArg(t.id)})" class="text-xs underline text-theme">Copy to this panel</button>
				</div>`).join('');
		}).join('');
		if (html && document.getElementById('template-list-aside') === aside) aside.insertAdjacentHTML('beforeend', html);
	},

	async copyTemplateHere(node, id) {
		const res = await fetch('/api/cluster/nodes/local/templates', {
			method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ template_id: id, from_node: node })
		});
		if (!res.ok) return alert(`Not copied: ${await this.apiError(res)}`);
		await this.fetchTemplates();
		this.renderTemplateSidebar();
	},

	// "CPU 12% · 3.1 GB memory free · 40 GB disk free" for a node on the cluster page
	nodeResources(id) {
		const h = this.clusterHosts && this.clusterHosts.nodes.find(x => x.id === id);
		const s = h && h.summary;
		if (!s) return '';
		const parts = [`CPU ${this.fmtPct(s.cpu_percent)}`, `${this.fmtBytes((s.memory || {}).available)} memory free`];
		if (s.disk) parts.push(`${this.fmtBytes(s.disk.free)} disk free`);
		if (s.attention.length) parts.push(`⚠️ ${s.attention.length} need${s.attention.length === 1 ? 's' : ''} attention`);
		return `<p class="text-xs text-gray-500 dark:text-gray-400">${parts.join(' · ')}</p>`;
	},

	// The cluster page's "Open": the server's own tabs, wherever it lives
	async openClusterServer(nodeId, name) {
		const find = () => this.servers.find(s => s.name === name && (s.node || '') === nodeId);
		if (!find()) await this.loadServers();
		const srv = find();
		if (srv) this.openWorkspace(srv);
	},

	async clusterPower(nodeId, server, action, button) {
		if (action === 'stop' && !await rpConfirm(`Stop ${server}? Players on it will be disconnected.`)) return;
		button.disabled = true;
		const res = await fetch(`/api/cluster/nodes/${encodeURIComponent(nodeId)}/servers/${encodeURIComponent(server)}/action`, {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ action })
		});
		if (!res.ok) alert(await this.apiError(res));
		setTimeout(() => this.loadCluster(), 1500);
	},

	// --- Panel Settings > Cluster (admins) ---
	fmtTime(t) {
		return t ? new Date(t * 1000).toLocaleString() : 'never';
	},

	async loadClusterSettings() {
		const box = document.getElementById('set-cluster');
		if (!box) return;
		const res = await fetch('/api/settings/cluster');
		if (!res.ok) { box.innerHTML = `<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const d = this.clusterSettings = await res.json();
		const esc = t => this.escapeHtml(t);
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const small = 'text-xs bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white px-3 py-1.5 rounded font-bold transition';
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const caLine = d.ca ? `<p class="${note} mb-3">Cluster CA: SHA-256 <span class="font-mono break-all">${esc(d.ca.sha256 || '?')}</span> · <a href="/api/cluster/ca.crt" class="underline text-theme">Download</a> and import it on your devices once to trust every panel in the cluster. This panel's certificate expires ${esc(this.fmtTime(d.cert_expires))}.</p>` : '';

		if (d.role === 'standalone') {
			box.innerHTML = `
				<div class="grid grid-cols-2 gap-3">
					<div class="p-3 rounded border border-gray-200 dark:border-gray-700">
						<p class="font-bold text-sm text-gray-900 dark:text-white mb-2">Make this panel a master</p>
						<input id="cl-name" maxlength="40" placeholder="Cluster name, e.g. Home" class="${field} mb-2">
						<button onclick="ServerApp.createCluster()" class="${small}">Create cluster</button>
					</div>
					<div class="p-3 rounded border border-gray-200 dark:border-gray-700">
						<p class="font-bold text-sm text-gray-900 dark:text-white mb-2">Join a cluster</p>
						<textarea id="cl-code" rows="2" placeholder="rpjoin1:... (from the master: Add node)" class="${field} mb-2 font-mono"></textarea>
						<button onclick="ServerApp.joinCluster()" class="${small}">Join</button>
					</div>
				</div>
				<p id="cl-error" class="hidden text-sm text-red-500 mt-2"></p>`;
			return;
		}

		if (d.role === 'node') {
			box.innerHTML = `
				<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">This panel is a <b>node</b> of cluster <b>${esc(d.name)}</b>. Its master, <b>${esc(d.master_name)}</b> (<span class="font-mono">${esc(d.master_url)}</span>), can see and manage its game servers (every tab, creating servers, Java and Phantom). It can't change this panel's users, settings or HTTPS, or erase a server's files.</p>
				<p class="${note} mb-2">Last contact from the master: ${esc(this.fmtTime(d.last_used))}${d.last_ip ? ' from ' + esc(d.last_ip) : ''}.</p>
				<label class="flex items-start gap-2 mb-3 text-sm cursor-pointer">
					<input type="checkbox" id="cl-master-sign-in" ${d.master_sign_in ? 'checked' : ''} onchange="ServerApp.saveMasterSignIn(this)" class="mt-1">
					<span><b class="text-gray-900 dark:text-white">Let the master's admins sign in here</b><br><span class="${note}">Admins on ${esc(d.master_name)} can click <b>Open dashboard</b> on its Cluster page and land on this panel signed in, as an admin, without an account here. Turn it off to make them sign in with an account of this panel.</span></span>
				</label>
				${caLine}
				<button onclick="ServerApp.leaveCluster(false)" class="${small}">Leave cluster</button>
				<p id="cl-error" class="hidden text-sm text-red-500 mt-2"></p>`;
			return;
		}

		// master
		const nodeRows = d.nodes.map(n => `
			<div class="flex items-center justify-between gap-2 p-2 border-t border-gray-200 dark:border-gray-700">
				<div class="min-w-0">
					<p class="text-sm font-bold text-gray-900 dark:text-white truncate">${esc(n.name)} <span class="font-normal font-mono text-xs text-gray-500">${esc(n.url)}</span></p>
					<p class="${note}">RedstonePanel ${esc(n.version || '?')} on ${this.systemName(n.platform)}${(n.cluster_api || 1) < 2 ? ' (update it to manage its servers from here)' : ''} · certificate expires ${esc(this.fmtTime(n.cert_expires))}${n.verify === 'cluster' ? ' (renewed automatically ' + esc(d.renew_within_days) + ' days before)' : ''} · last answered ${esc(this.fmtTime(n.last_ok))}</p>
					<p class="${note}">Certificate checked with
						<select onchange="ServerApp.setNodeVerify(${this.jsArg(n.id)}, this.value)" class="bg-transparent border border-gray-300 dark:border-gray-600 rounded text-xs">
							<option value="cluster" ${n.verify === 'cluster' ? 'selected' : ''}>the cluster CA</option>
							<option value="system" ${n.verify === 'system' ? 'selected' : ''}>the system's trust store (its own public certificate)</option>
						</select></p>
					${n.renew_error ? `<p class="text-xs text-red-500">Automatic renewal failed: ${esc(n.renew_error)}</p>` : ''}
				</div>
				<div class="flex gap-2">
					${n.verify === 'cluster' ? `<button onclick="ServerApp.renewNodeCert(${this.jsArg(n.id)}, this)" class="${small}">Renew cert</button>` : ''}
					<button onclick="ServerApp.removeNode(${this.jsArg(n.id)}, ${this.jsArg(n.name)}, ${this.jsArg(n.platform || 'linux')})" class="${small}">Remove</button>
				</div>
			</div>`).join('');
		const joins = d.joins.map(j => `
			<p class="${note}">Join code ${esc(j.id)}… made by ${esc(j.created_by)}, valid until ${esc(this.fmtTime(j.expires))} · <a href="#" onclick="ServerApp.cancelJoin(${this.jsArg(j.id)}); return false;" class="underline">cancel</a></p>`).join('');
		box.innerHTML = `
			<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">This panel is the <b>master</b> of cluster <b>${esc(d.name)}</b>. Signed-in users manage every node's servers here: they're listed in the sidebar under each node's name, with all their tabs, and on the <b>🌐 Cluster</b> page. Admins here are admins on the nodes too (except for users, settings and cluster membership); users here have a user's rights there.</p>
			${caLine}
			<div class="rounded border border-gray-200 dark:border-gray-700 mb-3">
				<p class="p-2 text-sm font-bold text-gray-900 dark:text-white">Nodes (${d.nodes.length})</p>
				${nodeRows || `<p class="p-2 border-t border-gray-200 dark:border-gray-700 ${note}">No nodes yet.</p>`}
			</div>
			<div class="p-3 rounded border border-gray-200 dark:border-gray-700 mb-3">
				<p class="font-bold text-sm text-gray-900 dark:text-white mb-2">Add a node</p>
				<label class="${note}">Address nodes use to reach this master
					<input id="cl-join-url" value="${esc(d.join_url)}" class="${field} mt-1 mb-2 font-mono"></label>
				<details class="mb-2 rounded border border-gray-200 dark:border-gray-700 p-2">
					<summary class="text-sm text-gray-900 dark:text-white cursor-pointer">A node on another network, like a VPS <span class="${note}">(optional)</span></summary>
					<p class="${note} my-2">The master reaches such a node by name, with the node's own certificate. Type its name and public address: the master puts the name in Cloudflare now (Settings › Server names, same token), so the node can get its certificate before it joins, and keeps it up to date afterwards. The node reaches this master during the join only: use the master's Cloudflare Tunnel name as the address above${this.tunnelInfo && this.tunnelInfo.panel_host ? ` (<a href="#" class="underline" onclick="document.getElementById('cl-join-url').value = 'https://${esc(this.tunnelInfo.panel_host)}'; return false;">use https://${esc(this.tunnelInfo.panel_host)}</a>)` : ''}, or a forwarded port with the master's own certificate. Or link the two with a VPN (Tailscale, or WireGuard on pfSense) and type the master's VPN address above, like <span class="font-mono">https://100.101.1.2:8443</span>: nodes join from a VPN address like from the home network, with no name or certificate of their own.</p>
					<div class="flex flex-wrap gap-2">
						<input id="cl-node-name" placeholder="vps1.example.org" class="${field} font-mono flex-1 min-w-[12rem]" aria-label="The node's host name">
						<input id="cl-node-ip" placeholder="public IPv4" class="${field.replace('w-full ', '')} font-mono w-40" aria-label="The node's public address">
					</div>
				</details>
				<div class="flex flex-wrap gap-2">
					<button onclick="ServerApp.makeJoinCode()" class="${small}">Make a join code</button>
					<button id="cl-find" onclick="ServerApp.findPanels()" class="${small}">Find panels on your network</button>
				</div>
				<div id="cl-found" class="hidden mt-3"></div>
				<div id="cl-join-out" class="hidden mt-3"></div>
				${joins ? `<div class="mt-2">${joins}</div>` : ''}
			</div>
			<div class="p-3 rounded border border-gray-200 dark:border-gray-700 mb-3">
				<p class="font-bold text-sm text-gray-900 dark:text-white mb-1">Backup</p>
				<p class="${note} mb-2">Everything needed to make another panel the master if this one is lost: the cluster CA, the nodes and their tokens, panel accounts and templates. Encrypted with your passphrase. Download a new one after adding or removing nodes, and keep it off this server.</p>
				<div class="flex gap-2">
					<input id="cl-pass" type="password" autocomplete="new-password" placeholder="Passphrase (10+ characters)" class="${field}">
					<button onclick="ServerApp.downloadClusterBackup()" class="${small} whitespace-nowrap">Download backup</button>
				</div>
			</div>
			${this.nightlyHtml(d.nightly, { field, small, note })}
			<div class="flex gap-2">
				<button onclick="ServerApp.renewNodeCert('local', this)" class="${small}">Renew this master's certificate</button>
				${d.nodes.length ? '' : `<button onclick="ServerApp.leaveCluster(true)" class="${small}">Dissolve cluster</button>`}
			</div>
			<p id="cl-error" class="hidden text-sm text-red-500 mt-2"></p>`;
	},

	// Nightly backups: an encrypted copy of the cluster state every night, kept on the master
	nightlyHtml(n, { field, small, note }) {
		const esc = t => this.escapeHtml(String(t ?? ''));
		const files = (n.files || []).map(f => `<a href="/api/settings/cluster/backups/${encodeURIComponent(f.file)}" class="underline text-theme">${esc(f.file.replace(/^redstonepanel-cluster-|\.rpbackup$/g, ''))}</a>`).join(' · ');
		return `
			<div class="p-3 rounded border border-gray-200 dark:border-gray-700 mb-3">
				<p class="font-bold text-sm text-gray-900 dark:text-white mb-1">Nightly backups ${n.enabled ? '<span class="text-green-600 text-xs">on</span>' : '<span class="text-gray-500 text-xs">off</span>'}</p>
				<p class="${note} mb-2">Every night after 3:00 the master writes an encrypted backup to its data folder and keeps the last ${esc(n.keep)}. The passphrase is stored on this master so it can do that unattended. These copies only help while this server's disk survives: still download one now and then.</p>
				${n.last_error ? `<p class="text-xs text-red-500 mb-2">Last nightly backup failed: ${esc(n.last_error)}</p>` : ''}
				${files ? `<p class="${note} mb-2">Download: ${files}</p>` : ''}
				<div class="flex gap-2">
					<input id="cl-nightly-pass" type="password" autocomplete="new-password" placeholder="${n.enabled ? 'New passphrase (optional)' : 'Passphrase (10+ characters)'}" class="${field}">
					<button onclick="ServerApp.setNightly(true)" class="${small} whitespace-nowrap">${n.enabled ? 'Change passphrase' : 'Turn on'}</button>
					${n.enabled ? `<button onclick="ServerApp.setNightly(false)" class="${small} whitespace-nowrap">Turn off</button>` : ''}
				</div>
			</div>`;
	},

	async setNightly(enabled) {
		const passphrase = enabled ? document.getElementById('cl-nightly-pass').value : null;
		if (enabled && !passphrase && !this.clusterSettings.nightly.enabled) return this.clusterError('Give the passphrase the backups are encrypted with.');
		if (enabled && !passphrase) return;
		const data = await this.clusterPost('/api/settings/cluster/nightly', { enabled, passphrase }, 'PUT');
		if (data) this.loadClusterSettings();
	},

	async setNodeVerify(id, verify) {
		const data = await this.clusterPost(`/api/settings/cluster/nodes/${encodeURIComponent(id)}`, { verify }, 'PATCH');
		if (data) this.loadClusterSettings();
	},

	clusterError(msg) {
		const el = document.getElementById('cl-error');
		if (!el) return alert(msg);
		el.innerText = msg;
		el.classList.toggle('hidden', !msg);
	},

	async clusterPost(url, body, method = 'POST') {
		const res = await fetch(url, {
			method,
			headers: { 'Content-Type': 'application/json' },
			body: body === undefined ? undefined : JSON.stringify(body)
		});
		if (!res.ok) { this.clusterError(await this.apiError(res)); return null; }
		return res.json();
	},

	async createCluster() {
		const name = document.getElementById('cl-name').value.trim();
		if (!name) return this.clusterError('Give the cluster a name.');
		if (!await rpConfirm(`Create cluster "${name}" with this panel as its master? The panel restarts on HTTPS.`)) return;
		const data = await this.clusterPost('/api/settings/cluster', { name });
		if (data) this.showRestarting(data.url, 'Your browser will warn about the certificate until you import the cluster CA from Panel Settings.');
	},

	async joinCluster() {
		const code = document.getElementById('cl-code').value.trim();
		if (!code) return this.clusterError('Paste the join code from the master.');
		if (!await rpConfirm('Join this cluster? Its master will be able to see and control this panel\'s game servers. The panel restarts on HTTPS.')) return;
		this.clusterError('Joining...');
		const data = await this.clusterPost('/api/settings/cluster/join', { code });
		if (data) this.showRestarting(data.url, 'Your browser will warn about the certificate until you import the cluster CA.');
	},

	async saveMasterSignIn(box) {
		const res = await fetch('/api/settings/master-sign-in', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ enabled: box.checked }) });
		if (!res.ok) { alert(await this.apiError(res)); box.checked = !box.checked; }
	},

	async leaveCluster(dissolve) {
		if (!await rpConfirm(dissolve ? 'Dissolve the cluster? This panel goes back to standalone with self-signed HTTPS.'
			: 'Leave the cluster? The master loses access to this panel\'s servers, and this panel goes back to self-signed HTTPS. Remove it on the master too.')) return;
		const data = await this.clusterPost('/api/settings/cluster/leave', {});
		if (data) this.showRestarting(data.url, '');
	},

	// 1.16.13: Find panels on your network (RedstonePanels on this master's private networks)
	async findPanels() {
		const box = document.getElementById('cl-found'), button = document.getElementById('cl-find');
		const esc = t => this.escapeHtml(String(t ?? ''));
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		box.innerHTML = `<p class="${note}">Looking on your network for other RedstonePanels (on ports 8443 and 8080). This takes up to half a minute…</p>`;
		box.classList.remove('hidden');
		button.disabled = true;
		const d = await this.clusterPost('/api/settings/cluster/discover');
		button.disabled = false;
		if (!d) { box.classList.add('hidden'); return; }
		const state = p => p.node ? `already a node here (${esc(p.node)})`
			: p.cluster === 'master' ? 'the master of another cluster'
			: p.cluster === 'node' ? 'a node of another cluster'
			: p.cluster === 'standalone' ? 'not in a cluster' : 'an older RedstonePanel (before 1.16.13)';
		const canAdd = p => !p.node && (p.cluster === 'standalone' || !p.cluster);
		const rows = d.panels.map(p => `
			<div class="flex items-center justify-between gap-2 py-2 border-t border-gray-200 dark:border-gray-700">
				<div class="min-w-0">
					<p class="text-sm font-bold text-gray-900 dark:text-white truncate">${esc(p.name)} <a href="${esc(p.url)}/" target="_blank" rel="noopener" class="font-normal font-mono text-xs underline text-theme">${esc(p.url)} ↗</a></p>
					<p class="${note}">${state(p)}</p>
				</div>
				${canAdd(p) ? `<button onclick="ServerApp.makeJoinCode(${this.jsArg(p.name)}, ${this.jsArg(p.url)})" class="text-xs bg-theme hover-bg-theme text-white px-3 py-1.5 rounded font-bold whitespace-nowrap">Add to cluster</button>` : ''}
			</div>`).join('');
		box.innerHTML = `
			<p class="${note} mb-1">Searched ${esc(d.networks.join(', '))} in ${esc(d.seconds)} s: ${d.panels.length ? `found ${d.panels.length} other panel${d.panels.length === 1 ? '' : 's'}.` : 'no other RedstonePanels answered. A panel behind a firewall, or on another port, can still join with a join code.'}</p>
			${rows}`;
	},

	async makeJoinCode(forName, forUrl) {
		const url = document.getElementById('cl-join-url').value.trim();
		const nodeName = forUrl ? '' : (document.getElementById('cl-node-name') || {}).value?.trim() || '';
		const body = { url };
		if (nodeName) { body.node_name = nodeName; body.node_ip = (document.getElementById('cl-node-ip') || {}).value?.trim() || ''; }
		const j = await this.clusterPost('/api/settings/cluster/joins', body);
		if (!j) return;
		const esc = t => this.escapeHtml(t);
		const out = document.getElementById('cl-join-out');
		const remote = j.node ? `<div class="text-sm text-gray-700 dark:text-gray-300 mb-2 p-2 rounded bg-gray-50 dark:bg-gray-900">
			<p class="mb-1"><b class="font-mono">${esc(j.node.name)}</b> ${j.node.status === 'yours' ? 'already points' : 'now points'} at <b class="font-mono">${esc(j.node.ip)}</b> in Cloudflare. On the node, before it joins:</p>
			<ol class="list-decimal ml-5 space-y-0.5">
				<li>Panel Settings › Connection › <b>HTTPS with my own certificate</b> for <span class="font-mono">${esc(j.node.name)}</span>.</li>
				<li>Let its HTTPS port in on its firewall (only from this master's public address, if you like).</li>
				<li>Join with the code below. The name becomes the node's host name here; if the code isn't used, the name is removed.</li>
			</ol></div>` : '';
		const where = forUrl ? `<p class="text-sm text-gray-700 dark:text-gray-300 mb-2">To add <b>${esc(forName)}</b>: <a href="${esc(forUrl)}/" target="_blank" rel="noopener" class="underline text-theme">open it ↗</a>, sign in as an admin, and paste this code into <b>Panel Settings › Cluster › Join a cluster</b>. It shows up under Nodes here once it has joined.</p>` : '';
		out.innerHTML = remote + where + `
			<p class="text-xs text-yellow-700 dark:text-yellow-300 mb-1">Shown only once. Works once, until ${esc(this.fmtTime(j.expires))}. Anyone with it can add a server to this cluster, so treat it like a password.</p>
			<p class="text-xs text-gray-500 dark:text-gray-400">On the new server (with RedstonePanel installed), run on <b>Linux</b>:</p>
			<textarea readonly rows="3" onclick="this.select()" class="w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-xs font-mono text-gray-900 dark:text-white mb-1">${esc(j.command)}</textarea>
			${j.windows_command ? `<p class="text-xs text-gray-500 dark:text-gray-400">or on <b>Windows</b>, in a command prompt opened as administrator:</p>
			<textarea readonly rows="3" onclick="this.select()" class="w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-xs font-mono text-gray-900 dark:text-white mb-1">${esc(j.windows_command)}</textarea>` : ''}
			<p class="text-xs text-gray-500 dark:text-gray-400">or paste just the code into that panel's Panel Settings > Cluster > Join:</p>
			<textarea readonly rows="3" onclick="this.select()" class="w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-xs font-mono text-gray-900 dark:text-white">${esc(j.code)}</textarea>`;
		out.classList.remove('hidden');
	},

	async cancelJoin(id) {
		const res = await fetch(`/api/settings/cluster/joins/${encodeURIComponent(id)}`, { method: 'DELETE' });
		if (!res.ok) return this.clusterError(await this.apiError(res));
		this.loadClusterSettings();
	},

	async removeNode(id, name, system) {
		if (!await rpConfirm(`Remove ${name} from the cluster? It goes back to being a standalone panel (if it can be reached).`)) return;
		const res = await fetch(`/api/settings/cluster/nodes/${encodeURIComponent(id)}`, { method: 'DELETE' });
		if (!res.ok) return this.clusterError(await this.apiError(res));
		const d = await res.json();
		if (!d.node_confirmed) alert(`${name} was removed here, but couldn't be told (${d.problem}). Run "${system === 'windows' ? 'redstonepanel leave' : 'sudo redstonepanel leave'}" on it${system === 'windows' ? ', in a command prompt opened as administrator' : ''}.`);
		this.loadClusterSettings();
	},

	async renewNodeCert(id, button) {
		if (id === 'local' && !await rpConfirm('Renew this master\'s certificate? The panel restarts.')) return;
		button.disabled = true;
		const data = await this.clusterPost(`/api/settings/cluster/nodes/${encodeURIComponent(id)}/renew`);
		button.disabled = false;
		if (!data) return;
		if (data.restart) return this.showRestarting(data.url, '');
		this.loadClusterSettings();
	},

	async downloadClusterBackup() {
		const passphrase = document.getElementById('cl-pass').value;
		const res = await fetch('/api/settings/cluster/backup', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ passphrase })
		});
		if (!res.ok) return this.clusterError(await this.apiError(res));
		const name = (res.headers.get('Content-Disposition') || '').match(/filename="([^"]+)"/);
		const a = document.createElement('a');
		a.href = URL.createObjectURL(await res.blob());
		a.download = name ? name[1] : 'redstonepanel-cluster.rpbackup';
		document.body.appendChild(a);
		a.click();
		a.remove();
		document.getElementById('cl-pass').value = '';
		this.clusterError('');
	},

	async logout() {
		await fetch('/api/auth/logout', { method: 'POST' });
		window.location.replace('/static/login.html');
	},

	async apiError(res) {
		let detail = `HTTP ${res.status}`;
		try { detail = (await res.json()).detail || detail; } catch (e) {}
		return detail;
	},

	closeModal() {
		document.getElementById('modal-overlay').classList.add('hidden');
		this.modalWide(false);
	},

	// The modpack dialog is a list to read, so it gets a wider box than the other dialogs
	modalWide(on) {
		const c = document.getElementById('modal-content');
		c.classList.toggle('max-w-2xl', on);
		c.classList.toggle('max-w-md', !on);
	},

	openChangePasswordModal() {
		this.openAccountModal({});
	},

	// 👤 Account: the signed-in account's password (panel accounts) and two-factor sign-in (all accounts)
	async openAccountModal(opts) {
		this.accountForced = !!(opts && opts.forced);
		const me = this.currentUser || {};
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-gray-900 dark:text-white mb-3';
		const grey = 'px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white';
		const password = me.source === 'panel' && !this.accountForced ? `<div id="pw-section">
			<h3 class="text-xl font-bold mb-4 text-gray-900 dark:text-white">Change Password</h3>
			<label class="block text-sm text-gray-500 dark:text-gray-400 mb-1">Current password</label>
			<input type="password" id="pw-current" autocomplete="current-password" class="${field}">
			<label class="block text-sm text-gray-500 dark:text-gray-400 mb-1">New password (8+ characters)</label>
			<input type="password" id="pw-new" autocomplete="new-password" class="${field}">
			<label class="block text-sm text-gray-500 dark:text-gray-400 mb-1">Repeat new password</label>
			<input type="password" id="pw-new2" autocomplete="new-password" class="${field}">
			<p id="pw-error" class="hidden text-sm text-red-500 mb-3"></p>
			<button onclick="ServerApp.changeOwnPassword()" class="w-full px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold mb-6">Change Password</button></div>`
			: (me.source === 'linux' && !this.accountForced ? `<div id="pw-section">
			<h3 class="text-xl font-bold mb-2 text-gray-900 dark:text-white">Your Account${helpLink('password')}</h3>
			<p class="text-sm text-gray-500 dark:text-gray-400 mb-6">${this.onWindows() ? 'This is a Windows account: change its password in Windows (Ctrl+Alt+Del, then <b>Change a password</b>).' : 'This is a Linux account: change its password on the server with <span class="font-mono">passwd</span>.'}</p></div>` : '');
		const forcedIntro = this.accountForced ? `
			<h3 class="text-xl font-bold mb-2 text-gray-900 dark:text-white">Set Up Two-Factor Sign-In</h3>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-4">This panel requires a second step at sign-in for admins. Set it up now to continue.</p>` : '';
		const footer = this.accountForced
			? `<button onclick="ServerApp.logout()" class="mt-4 w-full ${grey}">Sign out</button>`
			: `<button onclick="ServerApp.closeModal()" class="mt-4 w-full ${grey}">Close</button>`;
		if (me.source === 'discord') {
			// 1.28: signed in with Discord on its roles: nothing to change here
			document.getElementById('modal-content').innerHTML = `
				<h3 class="text-xl font-bold mb-2 text-gray-900 dark:text-white">Your Account${helpLink('password')}</h3>
				<p class="text-sm text-gray-600 dark:text-gray-300 mb-2">You signed in with Discord as <b>${this.escapeHtml(me.username.replace(/^discord:/, ''))}</b>. Your roles in the Discord server decide what you can do here.</p>
				<p class="text-sm text-gray-500 dark:text-gray-400">There's no password or two-factor to set up on this panel: Discord's own two-factor protects the sign-in.</p>
				${footer}`;
			document.getElementById('modal-overlay').classList.remove('hidden');
			return;
		}
		document.getElementById('modal-content').innerHTML = `
			${password}${forcedIntro}
			<div id="tf-box"><p class="text-sm text-gray-500">Loading two-factor sign-in...</p></div>
			${this.accountForced ? '' : '<div id="pk-box" class="mt-6 hidden"></div><div id="dc-box" class="mt-6 hidden"></div><div id="dev-box" class="mt-6 hidden"></div><div id="ssh-box" class="mt-6"></div>'}
			${footer}`;
		document.getElementById('modal-overlay').classList.remove('hidden');
		const res = await fetch('/api/auth/2fa');
		if (!res.ok) { this.tfBox(`<p class="text-sm text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`); return; }
		this.tfStatus = await res.json();
		if (this.accountForced && !this.tfStatus.enabled) return this.startTwoFactorSetup();
		this.renderTwoFactor();
		this.loadPasskeys();
		this.loadDiscordLink();
		this.loadDevices();
		this.loadSshKeys();
	},

	// --- 1.28: Link Discord (👤 Account → Discord) ---
	async loadDiscordLink(message, ok) {
		const box = document.getElementById('dc-box');
		if (!box) return;
		const res = await fetch('/api/auth/discord/link');
		if (!res.ok) { box.classList.add('hidden'); return; }
		const d = await res.json();
		if (!d.available && !d.linked) { box.classList.add('hidden'); return; }
		const esc = t => this.escapeHtml(String(t ?? ''));
		const grey = 'px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white';
		box.classList.remove('hidden');
		box.innerHTML = `<h3 class="text-xl font-bold mb-2 text-gray-900 dark:text-white">Discord</h3>
			${message ? `<p class="text-sm mb-2 ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'}">${esc(message)}</p>` : ''}
			${d.linked ? `<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">Linked to the Discord account <b>${esc(d.linked)}</b>. <b>Sign in with Discord</b> signs you in as this account${this.tfStatus && this.tfStatus.enabled ? ', then asks for your two-factor code' : ''}.</p>
				<button onclick="ServerApp.unlinkDiscord(this)" class="${grey}">Unlink Discord</button>`
			: `<p class="text-sm text-gray-600 dark:text-gray-300 mb-3">Link your Discord account to sign in with <b>Sign in with Discord</b>. Your two-factor sign-in still applies.</p>
				<button onclick="ServerApp.linkDiscord(this)" class="px-4 py-2 rounded text-white font-bold" style="background:#5865f2">Link Discord</button>`}`;
	},

	async linkDiscord(button) {
		button.disabled = true;
		const res = await fetch('/api/auth/discord/link', { method: 'POST' });
		if (!res.ok) { button.disabled = false; return this.loadDiscordLink(await this.apiError(res), false); }
		location.href = (await res.json()).url;
	},

	async unlinkDiscord(button) {
		if (!await rpConfirm('Unlink Discord? Sign in with Discord stops signing you in as this account.')) return;
		button.disabled = true;
		const res = await fetch('/api/auth/discord/link', { method: 'DELETE' });
		this.loadDiscordLink(res.ok ? 'Discord unlinked.' : await this.apiError(res), res.ok);
	},

	// --- 1.24: Remember this device (👤 Account → Remembered devices) ---
	async loadDevices(message, ok) {
		const box = document.getElementById('dev-box');
		if (!box) return;
		const res = await fetch('/api/auth/devices');
		if (!res.ok) { box.classList.add('hidden'); return; }
		const d = await res.json();
		const esc = t => this.escapeHtml(String(t ?? ''));
		const when = t => t ? new Date(t * 1000).toLocaleDateString() : '';
		const others = d.devices.filter(x => !x.current).length;
		const list = d.devices.map(x => `
			<div class="flex items-start justify-between gap-2 p-2 mb-2 rounded border border-gray-200 dark:border-gray-700">
				<div class="min-w-0 text-sm">
					<div class="font-bold text-gray-900 dark:text-white truncate">${esc(x.name)}${x.current ? ' <span class="font-normal text-xs text-green-600 dark:text-green-400">this device</span>' : ''}</div>
					<div class="text-xs text-gray-500 dark:text-gray-400">Since ${esc(when(x.created))} · last used ${esc(when(x.last_used))}${x.last_ip ? ` from ${esc(x.last_ip)}` : ''}</div>
				</div>
				<button data-id="${esc(x.id)}" data-current="${x.current ? 1 : ''}" onclick="ServerApp.forgetDevice(this.dataset.id, !!this.dataset.current)" class="px-2 py-1 rounded text-xs bg-red-600 hover:bg-red-700 text-white shrink-0">Forget</button>
			</div>`).join('');
		box.innerHTML = `
			<h4 class="font-bold text-gray-900 dark:text-white mb-1">Remembered devices</h4>
			<p class="text-sm text-gray-500 dark:text-gray-400 mb-3">${d.devices.length
				? `These stay signed in for ${esc(d.days)} days from when you ticked <b>Remember this device</b>. Forget one you no longer use, or have lost; it is signed out at once.`
				: `None. Tick <b>Remember this device</b> when you sign in on your own computer or phone to stay signed in there for ${esc(d.days)} days.`}</p>
			${list}
			<p id="dev-msg" class="${message ? '' : 'hidden'} text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-2">${esc(message || '')}</p>
			${others ? '<button onclick="ServerApp.forgetOtherDevices()" class="w-full px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Forget All Other Devices</button>' : ''}`;
		box.classList.remove('hidden');
	},

	async forgetDevice(id, current) {
		if (current && !await rpConfirm('Forget this device? You will be signed out here.')) return;
		const res = await fetch(`/api/auth/devices/${encodeURIComponent(id)}`, { method: 'DELETE' });
		if (!res.ok) return this.loadDevices(await this.apiError(res), false);
		if (current) { location.replace('/static/login.html'); return; }
		this.loadDevices('Forgotten: that device has to sign in again.', true);
	},

	async forgetOtherDevices() {
		if (!await rpConfirm('Sign out every other remembered device? This one stays signed in.')) return;
		const res = await fetch('/api/auth/devices', { method: 'DELETE' });
		if (!res.ok) return this.loadDevices(await this.apiError(res), false);
		const d = await res.json();
		this.loadDevices(`Forgotten: ${d.forgotten} device${d.forgotten === 1 ? '' : 's'}.`, true);
	},

	// --- 1.24: passkeys (Windows Hello) on Windows panels (👤 Account → Passkeys) ---
	async loadPasskeys(message, ok) {
		const box = document.getElementById('pk-box');
		if (!box) return;
		const res = await fetch('/api/auth/passkeys');
		if (!res.ok) { box.classList.add('hidden'); return; }
		const d = await res.json();
		if (!d.supported) { box.classList.add('hidden'); return; }
		const esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white mb-2';
		const when = t => t ? new Date(t * 1000).toLocaleDateString() : 'never';
		const list = d.passkeys.map(k => `
			<div class="flex items-start justify-between gap-2 p-2 mb-2 rounded border border-gray-200 dark:border-gray-700">
				<div class="min-w-0 text-sm">
					<div class="font-bold text-gray-900 dark:text-white truncate">${esc(k.name)} <span class="font-normal text-xs text-gray-500">${esc(k.rp_id)}</span></div>
					<div class="text-xs text-gray-500 dark:text-gray-400">Added ${esc(when(k.created))} · last used ${esc(when(k.last_used))}</div>
				</div>
				<button data-id="${esc(k.id)}" onclick="ServerApp.removePasskey(this.dataset.id)" class="px-2 py-1 rounded text-xs bg-red-600 hover:bg-red-700 text-white shrink-0">Remove</button>
			</div>`).join('');
		const can = d.usable && window.rpPasskey && rpPasskey.browserCan();
		box.innerHTML = `
			<h4 class="font-bold text-gray-900 dark:text-white mb-1">Passkeys (Windows Hello)</h4>
			<p class="text-sm text-gray-500 dark:text-gray-400 mb-3">Sign in with your face, fingerprint or Windows Hello PIN instead of your password, or with your phone: when Windows asks, choose a phone and scan the QR code. A passkey works at the address it was added at (${esc(location.hostname)}).</p>
			${list}
			${can ? `<input type="password" id="pk-password" autocomplete="current-password" placeholder="Your password, to add a passkey" class="${field}">
			<input id="pk-name" maxlength="60" placeholder="Name (optional), e.g. Desk PC" class="${field}">` :
			`<p class="text-sm text-yellow-700 dark:text-yellow-300 mb-2">${esc(d.why || 'This browser can\'t make passkeys here.')}</p>`}
			<p id="pk-msg" class="${message ? '' : 'hidden'} text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-2">${esc(message || '')}</p>
			${can ? '<button onclick="ServerApp.addPasskey()" class="w-full px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Add Passkey</button>' : ''}`;
		box.classList.remove('hidden');
	},

	async addPasskey() {
		try {
			await rpPasskey.add(document.getElementById('pk-password').value, document.getElementById('pk-name').value);
		} catch (e) {
			if (rpPasskey.cancelled(e)) return this.loadPasskeys('Cancelled: no passkey was added.', false);
			return this.loadPasskeys(e.message || 'The passkey was not added.', false);
		}
		this.loadPasskeys('Passkey added. Next time, choose Sign in with Windows Hello.', true);
	},

	async removePasskey(id) {
		if (!await rpConfirm('Remove this passkey? Windows Hello may still list it; it just won\'t sign in to this panel any more.')) return;
		const res = await fetch(`/api/auth/passkeys/${encodeURIComponent(id)}`, { method: 'DELETE' });
		this.loadPasskeys(res.ok ? 'Passkey removed.' : await this.apiError(res), res.ok);
	},

	// --- 1.18: SSH keys for SFTP (👤 Account → SSH keys) ---
	async loadSshKeys(message, ok) {
		const box = document.getElementById('ssh-box');
		if (!box) return;
		const res = await fetch('/api/auth/ssh-keys');
		if (!res.ok) { box.innerHTML = ''; return; }
		const d = await res.json();
		const esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'w-full bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white mb-2';
		const keys = d.keys.map(k => `
			<div class="flex items-start justify-between gap-2 p-2 mb-2 rounded border border-gray-200 dark:border-gray-700">
				<div class="min-w-0 text-sm">
					<div class="font-bold text-gray-900 dark:text-white truncate">${esc(k.label || 'Key')} <span class="font-normal text-xs text-gray-500">${esc(k.type.replace('ssh-', '').replace('ecdsa-sha2-', 'ecdsa '))}</span></div>
					<div class="text-xs font-mono text-gray-500 dark:text-gray-400 break-all">${esc(k.fingerprint)}</div>
				</div>
				<button data-fp="${esc(k.fingerprint)}" onclick="ServerApp.removeSshKey(this.dataset.fp)" class="px-2 py-1 rounded text-xs bg-red-600 hover:bg-red-700 text-white shrink-0">Remove</button>
			</div>`).join('');
		box.innerHTML = `
			<h4 class="font-bold text-gray-900 dark:text-white mb-1">SSH keys</h4>
			<p class="text-sm text-gray-500 dark:text-gray-400 mb-3">For SFTP (FileZilla, WinSCP): sign in with a key instead of your password.${(this.tfStatus || {}).enabled ? ' <b>With two-factor on, SFTP only accepts a key.</b>' : ''}</p>
			${keys}
			<textarea id="ssh-key" rows="3" placeholder="ssh-ed25519 AAAA… (your public key, the .pub file)" autocapitalize="none" autocomplete="off" spellcheck="false" class="${field} font-mono"></textarea>
			<input id="ssh-label" maxlength="60" placeholder="Name for this key (optional), e.g. Laptop" class="${field}">
			<p id="ssh-msg" class="${message ? '' : 'hidden'} text-sm ${ok ? 'text-green-600 dark:text-green-400' : 'text-red-500'} mb-2">${esc(message || '')}</p>
			<button onclick="ServerApp.addSshKey()" class="w-full px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Add Key</button>`;
	},

	async addSshKey() {
		const res = await fetch('/api/auth/ssh-keys', {
			method: 'POST', headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ key: document.getElementById('ssh-key').value, label: document.getElementById('ssh-label').value })
		});
		if (!res.ok) {
			const msg = document.getElementById('ssh-msg');
			msg.innerText = await this.apiError(res);
			msg.className = 'text-sm text-red-500 mb-2';
			return;
		}
		this.loadSshKeys('Key added.', true);
	},

	async removeSshKey(fingerprint) {
		if (!await rpConfirm('Remove this key? SFTP programs using it will stop signing in.')) return;
		const res = await fetch(`/api/auth/ssh-keys/${encodeURIComponent(fingerprint)}`, { method: 'DELETE' });
		this.loadSshKeys(res.ok ? 'Key removed.' : await this.apiError(res), res.ok);
	},

	// The password part hides while setting up or showing codes, so the dialog stays short
	tfBox(html, focused) {
		const box = document.getElementById('tf-box');
		if (box) box.innerHTML = html;
		const pw = document.getElementById('pw-section');
		if (pw) pw.classList.toggle('hidden', !!focused);
		const ssh = document.getElementById('ssh-box');
		if (ssh) ssh.classList.toggle('hidden', !!focused);
		for (const id of ['pk-box', 'dev-box']) {
			const el = document.getElementById(id);
			if (el && focused) el.classList.add('hidden');
			else if (el && !focused && el.innerHTML.trim()) el.classList.remove('hidden');
		}
	},

	renderTwoFactor() {
		const st = this.tfStatus || {};
		const grey = 'px-3 py-2 text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white';
		const heading = '<h4 class="font-bold text-gray-900 dark:text-white mb-1">Two-factor sign-in</h4>';
		if (!st.enabled) {
			this.tfBox(`${heading}
				<p class="text-sm text-gray-500 dark:text-gray-400 mb-3">Off. Ask for a six-digit code from an authenticator app (Google Authenticator, Microsoft Authenticator, Aegis, 1Password, Bitwarden...) after your password.${st.required ? ' <b>Required for admins on this panel.</b>' : ''}</p>
				<p id="tf-error" class="hidden text-sm text-red-500 mb-2"></p>
				<button onclick="ServerApp.startTwoFactorSetup()" class="w-full px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold">Set Up Two-Factor</button>`);
			return;
		}
		const low = st.recovery_left <= 3;
		this.tfBox(`${heading}
			<p class="text-sm text-gray-500 dark:text-gray-400 mb-1"><span class="text-green-600 dark:text-green-400 font-bold">On.</span> You'll be asked for a code from your app after your password.</p>
			<p class="text-sm mb-3 ${low ? 'text-yellow-700 dark:text-yellow-300' : 'text-gray-500 dark:text-gray-400'}">${st.recovery_left} of 10 recovery codes left.${low ? ' Make new ones soon.' : ''}</p>
			<label class="block text-xs text-gray-500 dark:text-gray-400 mb-1">To change it, enter a current code from your app</label>
			<input id="tf-code" autocomplete="one-time-code" placeholder="123456" maxlength="20" class="w-full mb-2 bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 font-mono tracking-widest text-gray-900 dark:text-white">
			<p id="tf-error" class="hidden text-sm text-red-500 mb-2"></p>
			<div class="flex gap-2">
				<button onclick="ServerApp.newRecoveryCodes()" class="flex-1 ${grey}">New recovery codes</button>
				${st.required ? '' : `<button onclick="ServerApp.disableTwoFactor()" class="flex-1 px-3 py-2 text-sm bg-red-600 hover:bg-red-700 rounded text-white">Turn off</button>`}
			</div>
			${st.required ? '<p class="text-xs text-gray-500 dark:text-gray-400 mt-2">Required for admins on this panel, so it can\'t be turned off here. New phone? Another admin can reset it (Users), or run <span class="font-mono">sudo redstonepanel reset-2fa NAME</span>.</p>' : ''}`);
	},

	tfError(msg) {
		const err = document.getElementById('tf-error');
		if (!err) return alert(msg);
		err.innerText = msg;
		err.classList.toggle('hidden', !msg);
	},

	async startTwoFactorSetup() {
		const res = await fetch('/api/auth/2fa/setup', { method: 'POST' });
		if (!res.ok) return this.tfError(await this.apiError(res));
		const d = await res.json();
		const key = d.secret.replace(/(.{4})/g, '$1 ').trim();
		const grey = 'px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white';
		this.tfBox(`
			<h4 class="font-bold text-gray-900 dark:text-white mb-1">1. Scan this with your authenticator app</h4>
			<div class="w-48 h-48 mx-auto my-3 rounded overflow-hidden border border-gray-200 dark:border-gray-700">${d.qr_svg}</div>
			<p class="text-xs text-gray-500 dark:text-gray-400 mb-1">Can't scan? Add an account by key (time-based) and type:</p>
			<p class="font-mono text-sm text-center select-all break-all bg-gray-100 dark:bg-gray-900 rounded p-2 mb-4 text-gray-900 dark:text-white">${this.escapeHtml(key)}</p>
			<h4 class="font-bold text-gray-900 dark:text-white mb-1">2. Enter the code it shows</h4>
			<input id="tf-code" autocomplete="one-time-code" inputmode="numeric" placeholder="123456" maxlength="7"
				onkeydown="if (event.key === 'Enter') ServerApp.confirmTwoFactor()"
				class="w-full mb-2 bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 font-mono tracking-widest text-lg text-gray-900 dark:text-white">
			<p id="tf-error" class="hidden text-sm text-red-500 mb-2"></p>
			<div class="flex gap-2">
				${this.accountForced ? '' : `<button onclick="ServerApp.cancelTwoFactorSetup()" class="flex-1 ${grey}">Cancel</button>`}
				<button onclick="ServerApp.confirmTwoFactor()" class="flex-1 px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold">Turn On</button>
			</div>`, true);
		const input = document.getElementById('tf-code');
		if (input) input.focus();
	},

	async cancelTwoFactorSetup() {
		await fetch('/api/auth/2fa/disable', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code: '' }) });
		this.renderTwoFactor();
	},

	async confirmTwoFactor() {
		const code = document.getElementById('tf-code').value;
		const res = await fetch('/api/auth/2fa/confirm', {
			method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code })
		});
		if (!res.ok) return this.tfError(await this.apiError(res));
		const d = await res.json();
		this.tfStatus = Object.assign({}, this.tfStatus, { enabled: true, recovery_left: d.recovery_codes.length });
		if (this.currentUser) { this.currentUser.two_factor = true; this.currentUser.needs_2fa_setup = false; }
		this.showRecoveryCodes(d.recovery_codes, 'Two-factor sign-in is on.');
	},

	showRecoveryCodes(codes, title) {
		this.recoveryCodes = codes;
		this.tfBox(`
			<h4 class="font-bold text-green-600 dark:text-green-400 mb-1">${this.escapeHtml(title)}</h4>
			<p class="text-sm text-gray-600 dark:text-gray-300 mb-3"><b>Save these recovery codes</b> somewhere safe (a password manager, or printed). Each one signs you in once if you lose your phone. They won't be shown again.</p>
			<ol class="grid grid-cols-2 gap-x-4 gap-y-1 font-mono text-sm bg-gray-100 dark:bg-gray-900 rounded p-3 mb-3 text-gray-900 dark:text-white list-decimal list-inside">
				${codes.map(c => `<li>${this.escapeHtml(c)}</li>`).join('')}
			</ol>
			<div class="flex gap-2">
				<button onclick="ServerApp.copyRecoveryCodes()" class="flex-1 px-3 py-2 text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Copy</button>
				<button onclick="ServerApp.downloadRecoveryCodes()" class="flex-1 px-3 py-2 text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Download</button>
				<button onclick="ServerApp.recoveryCodesSaved()" class="flex-1 px-3 py-2 text-sm bg-theme hover-bg-theme rounded text-white font-bold">I saved them</button>
			</div>`, true);
	},

	recoveryCodesText() {
		const me = this.currentUser || {};
		return `RedstonePanel recovery codes for ${me.username || ''} on ${document.title}\n`
			+ `Each code signs in once, instead of a code from your authenticator app.\n\n`
			+ (this.recoveryCodes || []).join('\n') + '\n';
	},

	async copyRecoveryCodes() {
		const text = this.recoveryCodesText();
		if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).catch(async () => await rpPrompt('Copy the codes:', text));
		else await rpPrompt('Copy the codes:', (this.recoveryCodes || []).join(' '));
	},

	downloadRecoveryCodes() {
		const a = document.createElement('a');
		a.href = URL.createObjectURL(new Blob([this.recoveryCodesText()], { type: 'text/plain' }));
		a.download = 'redstonepanel-recovery-codes.txt';
		document.body.appendChild(a);
		a.click();
		a.remove();
	},

	recoveryCodesSaved() {
		this.recoveryCodes = null;
		if (this.accountForced) { window.location.reload(); return; }
		this.renderTwoFactor();
	},

	async newRecoveryCodes() {
		const code = document.getElementById('tf-code').value;
		const res = await fetch('/api/auth/2fa/recovery-codes', {
			method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code })
		});
		if (!res.ok) return this.tfError(await this.apiError(res));
		const d = await res.json();
		this.tfStatus.recovery_left = d.recovery_codes.length;
		this.showRecoveryCodes(d.recovery_codes, 'New recovery codes. The old ones no longer work.');
	},

	async disableTwoFactor() {
		const code = document.getElementById('tf-code').value;
		if (!code.trim()) return this.tfError('Enter a current code from your app first.');
		if (!await rpConfirm('Turn off two-factor sign-in? Your password alone will sign you in.')) return;
		const res = await fetch('/api/auth/2fa/disable', {
			method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code })
		});
		if (!res.ok) return this.tfError(await this.apiError(res));
		this.tfStatus = Object.assign({}, this.tfStatus, { enabled: false, recovery_left: 0 });
		if (this.currentUser) this.currentUser.two_factor = false;
		this.renderTwoFactor();
	},

	async changeOwnPassword() {
		const err = document.getElementById('pw-error');
		const show = msg => { err.innerText = msg; err.classList.remove('hidden'); };
		const current = document.getElementById('pw-current').value;
		const next = document.getElementById('pw-new').value;
		if (next !== document.getElementById('pw-new2').value) return show('The new passwords do not match.');
		const res = await fetch('/api/auth/password', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ current_password: current, new_password: next })
		});
		if (!res.ok) return show(await this.apiError(res));
		this.closeModal();
		alert('Password changed. Other signed-in sessions for this account were signed out.');
	},

	// 1.38.2: who changed what (core/activity.py)
	async openActivity(before) {
		const content = document.getElementById('modal-content');
		const esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const q = new URLSearchParams();
		const f = this.activityFilter || (this.activityFilter = { user: '', server: '', text: '', failed: false });
		if (before === undefined && document.getElementById('act-text')) {
			f.user = document.getElementById('act-user').value;
			f.server = document.getElementById('act-server').value;
			f.text = document.getElementById('act-text').value.trim();
			f.failed = document.getElementById('act-failed').checked;
		}
		for (const k of ['user', 'server', 'text']) if (f[k]) q.set(k, f[k]);
		if (f.failed) q.set('failed', 'true');
		if (before) q.set('before', before);
		q.set('limit', '100');
		if (!before) { content.innerHTML = '<p class="text-gray-500">Loading activity...</p>'; document.getElementById('modal-overlay').classList.remove('hidden'); }
		const res = await api('/api/activity?' + q.toString());
		if (!res.ok) { content.innerHTML = `<p class="text-red-500">${esc(await this.apiError(res))}</p>`; return; }
		const d = await res.json();
		const opt = (list, cur) => ['', ...list].map(v => `<option value="${esc(v)}" ${v === cur ? 'selected' : ''}>${v ? esc(v) : 'Everyone / every server'}</option>`).join('');
		const rows = d.entries.map(e => `<tr class="border-t border-gray-200 dark:border-gray-700 align-top">
			<td class="py-1 pr-2 whitespace-nowrap">${esc(new Date(e.t * 1000).toLocaleString())}</td>
			<td class="py-1 pr-2">${esc(e.user)}${e.via === 'token' ? ' <span class="text-gray-500">(token)</span>' : ''}</td>
			<td class="py-1 pr-2">${esc(e.server)}</td>
			<td class="py-1 pr-2 break-words">${esc(e.what)}</td>
			<td class="py-1 ${e.status >= 400 ? 'text-red-500' : 'text-green-600 dark:text-green-400'}" title="${esc(e.route)} from ${esc(e.ip)}">${e.status >= 400 ? 'refused or failed (' + e.status + ')' : 'ok'}</td></tr>`).join('');
		const more = d.entries.length >= 100 ? `<button onclick="ServerApp.openActivity(${d.entries[d.entries.length - 1].t})" class="mt-2 px-3 py-1 rounded bg-gray-200 dark:bg-gray-700 text-sm">Older…</button>` : '';
		if (before) {
			document.getElementById('act-more').remove();
			document.getElementById('act-rows').insertAdjacentHTML('beforeend', rows);
			document.getElementById('act-table').insertAdjacentHTML('afterend', `<div id="act-more">${more}</div>`);
			return;
		}
		content.innerHTML = `
			<h3 class="text-xl font-bold mb-3 text-gray-900 dark:text-white">Activity <span data-help="activity"></span></h3>
			<div class="flex flex-wrap gap-2 mb-3 text-sm">
				<select id="act-user" aria-label="Who" class="${field}">${opt(d.users, f.user)}</select>
				<select id="act-server" aria-label="Server" class="${field}">${opt(d.servers, f.server)}</select>
				<input id="act-text" aria-label="Search" value="${esc(f.text)}" placeholder="Search" class="${field}">
				<label class="flex items-center gap-1"><input type="checkbox" id="act-failed" ${f.failed ? 'checked' : ''}> Only refused or failed</label>
				<button onclick="ServerApp.openActivity()" class="px-3 py-1 rounded bg-theme hover-bg-theme text-white font-bold">Show</button>
			</div>
			${d.entries.length ? `<div class="overflow-x-auto max-h-[60vh] overflow-y-auto text-xs text-gray-800 dark:text-gray-200"><table id="act-table" class="w-full text-left"><thead><tr class="text-gray-500"><th>When</th><th>Who</th><th>Server</th><th>What</th><th>Result</th></tr></thead><tbody id="act-rows">${rows}</tbody></table></div><div id="act-more">${more}</div>`
				: '<p class="text-gray-500 dark:text-gray-400">Nothing recorded for this filter yet. Changes made from now on are listed here.</p>'}
			<button onclick="document.getElementById('modal-overlay').classList.add('hidden')" class="mt-4 w-full px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Close</button>`;
	},

	async openUsersModal() {
		const content = document.getElementById('modal-content');
		content.innerHTML = '<p class="text-gray-500">Loading users...</p>';
		document.getElementById('modal-overlay').classList.remove('hidden');
		const res = await fetch('/api/users');
		if (!res.ok) { content.innerHTML = `<p class="text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const data = await res.json();
		const esc = t => this.escapeHtml(t);
		const me = this.currentUser || {};
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const when = ts => ts ? new Date(ts * 1000).toLocaleString() : 'never';

		const rows = data.users.length ? data.users.map(u => {
			const self = me.source === 'panel' && me.username === u.username;
			return `
			<div class="p-3 border border-gray-200 dark:border-gray-700 rounded mb-2 ${u.disabled ? 'opacity-60' : ''}">
				<div class="flex items-center justify-between gap-2">
					<div class="min-w-0">
						<span class="font-bold text-gray-900 dark:text-white">${esc(u.username)}</span>
						${u.disabled ? '<span class="text-xs ml-1 px-2 py-0.5 rounded border border-red-400 text-red-500">disabled</span>' : ''}
						${u.two_factor ? '<span class="text-xs ml-1 px-2 py-0.5 rounded border border-green-500 text-green-600 dark:text-green-400" title="Two-factor sign-in is on">2FA</span>' : ''}
						${u.passkeys ? `<span class="text-xs ml-1 px-2 py-0.5 rounded border border-green-500 text-green-600 dark:text-green-400" title="Can sign in with Windows Hello">${u.passkeys === 1 ? 'passkey' : `${u.passkeys} passkeys`}</span>` : ''}
						${self ? '<span class="text-xs ml-1 text-gray-500">(you)</span>' : ''}
						<div class="text-xs text-gray-500 dark:text-gray-400">Last sign-in: ${esc(when(u.last_login))}</div>
						<div class="text-xs text-gray-500 dark:text-gray-400">${u.role === 'admin' ? 'Everything on every server' : esc(this.grantsSummary(u.grants))}</div>
					</div>
					<select data-user="${esc(u.username)}" onchange="ServerApp.updateUser(this.dataset.user, {role: this.value})" ${self ? 'disabled title="You can\'t change your own role"' : ''} class="${field}">
						<option value="admin" ${u.role === 'admin' ? 'selected' : ''}>Admin</option>
						<option value="user" ${u.role === 'user' ? 'selected' : ''}>User</option>
					</select>
				</div>
				<div class="flex flex-wrap gap-2 mt-2 text-xs">
					${u.role === 'user' ? `<button data-user="${esc(u.username)}" onclick="ServerApp.openUserGrants(this.dataset.user)" class="px-2 py-1 rounded bg-theme hover-bg-theme text-white font-bold">Servers</button>` : ''}
					<button data-user="${esc(u.username)}" onclick="ServerApp.resetUserPassword(this.dataset.user)" class="px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Reset password</button>
					${(u.two_factor || u.passkeys) && !self ? `<button data-user="${esc(u.username)}" onclick="ServerApp.resetUserTwoFactor(this.dataset.user)" class="px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">${u.two_factor ? 'Reset two-factor' : 'Remove passkeys'}</button>` : ''}
					${self ? '' : `<button data-user="${esc(u.username)}" onclick="ServerApp.updateUser(this.dataset.user, {disabled: ${!u.disabled}})" class="px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">${u.disabled ? 'Enable' : 'Disable'}</button>
					<button data-user="${esc(u.username)}" onclick="ServerApp.deleteUser(this.dataset.user)" class="px-2 py-1 rounded bg-red-600 hover:bg-red-700 text-white">Delete</button>`}
				</div>
			</div>`;
		}).join('') : '<p class="text-sm text-gray-500 dark:text-gray-400 mb-2">No panel users yet.</p>';

		content.innerHTML = `
			<h3 class="text-xl font-bold mb-1 text-gray-900 dark:text-white">Panel Users${helpLink('users')}</h3>
			${this.onWindows() ? `<p class="text-xs text-gray-500 dark:text-gray-400 mb-4">Windows accounts in the <b>Administrators</b> group, or in a local group named <b>RedstonePanel</b>, can also sign in (as admins) with their Windows password, or with Windows Hello (face, fingerprint or PIN) once they add a passkey under 👤 Account; they are managed in Windows, not here (to reset their two-factor and passkeys: in an administrator prompt, <span class="font-mono">redstonepanel reset-2fa NAME</span>).</p>`
			: `<p class="text-xs text-gray-500 dark:text-gray-400 mb-4">Linux accounts in the ${data.linux_groups.map(g => `<b>${esc(g)}</b>`).join(' or ')} group can also sign in (as admins); they are managed on the server, not here (two-factor for them: <span class="font-mono">sudo redstonepanel reset-2fa NAME</span>).</p>`}
			<div class="max-h-72 overflow-y-auto mb-4">${rows}</div>
			<div class="border-t border-gray-200 dark:border-gray-700 pt-4">
				<p class="text-sm font-bold mb-2 text-gray-900 dark:text-white">Add user</p>
				<input id="new-user-name" placeholder="Username" autocomplete="off" autocapitalize="none" class="w-full mb-2 ${field}">
				<input id="new-user-pass" type="password" placeholder="Password (8+ characters)" autocomplete="new-password" class="w-full mb-2 ${field}">
				<select id="new-user-role" class="w-full mb-2 ${field}">
					<option value="user">User: only the servers you choose</option>
					<option value="admin">Admin: everything, and panel users</option>
				</select>
				<p id="new-user-error" class="hidden text-sm text-red-500 mb-2"></p>
				<button onclick="ServerApp.createUser()" class="w-full bg-theme hover-bg-theme text-white py-2 rounded font-bold">Add User</button>
			</div>
			<button onclick="ServerApp.closeModal()" class="mt-3 w-full px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Close</button>`;
	},

	async createUser() {
		const err = document.getElementById('new-user-error');
		const res = await fetch('/api/users', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({
				username: document.getElementById('new-user-name').value,
				password: document.getElementById('new-user-pass').value,
				role: document.getElementById('new-user-role').value
			})
		});
		if (!res.ok) { err.innerText = await this.apiError(res); err.classList.remove('hidden'); return; }
		// A new user account can't do anything yet: go straight to choosing its servers
		const name = document.getElementById('new-user-name').value.trim().toLowerCase();
		if (document.getElementById('new-user-role').value === 'user') return this.openUserGrants(name);
		this.openUsersModal();
	},

	// --- 1.18: Users → Servers: what a `user` account may do on each server ---
	grantsSummary(grants) {
		const keys = Object.keys(grants || {});
		if (!keys.length) return 'No servers yet: choose them under Servers';
		const n = keys.filter(k => k !== '*').length;
		const all = grants['*'] ? `Every server (${grants['*'].length} of 8)` : '';
		const some = n ? `${n} server${n === 1 ? '' : 's'}` : '';
		return [all, some && (all ? `more on ${some}` : some)].filter(Boolean).join(', ');
	},

	async openUserGrants(username) {
		const content = document.getElementById('modal-content');
		content.innerHTML = '<p class="text-gray-500">Loading...</p>';
		document.getElementById('modal-overlay').classList.remove('hidden');
		const res = await fetch('/api/users');
		if (!res.ok) { content.innerHTML = `<p class="text-red-500">${this.escapeHtml(await this.apiError(res))}</p>`; return; }
		const data = await res.json();
		const u = data.users.find(x => x.username === username);
		if (!u) return this.openUsersModal();
		const grants = JSON.parse(JSON.stringify(u.grants || {}));
		const rows = [{ key: '*', label: 'Every server', note: 'Also servers added later' }];
		this.servers.forEach(s => rows.push({ key: s.node ? `${s.node}/${s.name}` : s.name, label: s.name,
			note: `${s.edition}${s.node ? ` · on ${s.nodeName}` : ''}` }));
		// Kept for servers that aren't listed right now (a node that's switched off)
		Object.keys(grants).forEach(k => { if (!rows.some(r => r.key === k)) rows.push({ key: k, label: k.split('/').pop(), note: 'Not reachable right now' }); });
		this.grantsEdit = { username, perms: data.perms, presets: data.presets, grants, rows, open: {} };
		this.renderUserGrants();
	},

	grantPreset(perms) {
		const g = this.grantsEdit, have = [...(perms || [])].sort().join(',');
		if (!have) return 'none';
		return Object.keys(g.presets).find(p => [...g.presets[p]].sort().join(',') === have) || 'custom';
	},

	renderUserGrants(error) {
		const g = this.grantsEdit, esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-sm text-gray-900 dark:text-white';
		const names = { none: 'No access', moderator: 'Moderator', 'co-owner': 'Co-owner', custom: 'Custom' };
		const rows = g.rows.map((r, i) => {
			const perms = g.grants[r.key] || [];
			const preset = this.grantPreset(perms);
			const open = perms.length || g.open[r.key];
			const boxes = open ? `<div class="grid grid-cols-2 gap-x-3 mt-2">${g.perms.map(p => `
				<label class="flex items-center gap-2 py-2 text-sm text-gray-800 dark:text-gray-200 cursor-pointer">
					<input type="checkbox" ${perms.includes(p.id) || (p.id === 'start' && perms.includes('power')) ? 'checked' : ''} ${p.id === 'start' && perms.includes('power') ? 'disabled title="Start/stop/restart includes it"' : ''} onchange="ServerApp.toggleGrant(${i}, '${p.id}', this.checked)"> ${esc(p.label)}</label>`).join('')}</div>` : '';
			return `
			<div class="p-3 border border-gray-200 dark:border-gray-700 rounded mb-2">
				<div class="flex items-center justify-between gap-2">
					<div class="min-w-0">
						<div class="font-bold text-gray-900 dark:text-white truncate">${esc(r.label)}</div>
						<div class="text-xs text-gray-500 dark:text-gray-400 truncate">${esc(r.note)}</div>
					</div>
					<select aria-label="Access to ${esc(r.label)}" onchange="ServerApp.setGrantPreset(${i}, this.value)" class="${field} shrink-0">
						${['none', 'moderator', 'co-owner', 'custom'].map(p => `<option value="${p}" ${preset === p ? 'selected' : ''}>${names[p]}</option>`).join('')}
					</select>
				</div>${boxes}
			</div>`;
		}).join('');
		document.getElementById('modal-content').innerHTML = `
			<h3 class="text-xl font-bold mb-1 text-gray-900 dark:text-white">What ${esc(g.username)} may do</h3>
			<p class="text-xs text-gray-500 dark:text-gray-400 mb-3"><b>Moderator</b>: view, console and players. <b>Co-owner</b>: everything on the server except deleting it, restoring backups, Java and memory limits, which stay with admins. <b>Files</b> also lets them use SFTP.</p>
			<div class="mb-3">${rows}</div>
			<p id="grants-error" class="${error ? '' : 'hidden'} text-sm text-red-500 mb-2">${esc(error || '')}</p>
			<div class="flex gap-2">
				<button onclick="ServerApp.openUsersModal()" class="flex-1 px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-gray-900 dark:text-white">Back</button>
				<button onclick="ServerApp.saveUserGrants()" class="flex-1 px-4 py-2 bg-theme hover-bg-theme rounded text-white font-bold">Save</button>
			</div>`;
	},

	setGrantPreset(i, preset) {
		const g = this.grantsEdit, key = g.rows[i].key;
		if (preset === 'none') { delete g.grants[key]; g.open[key] = false; }
		else if (preset === 'custom') { g.open[key] = true; if (!g.grants[key]) g.grants[key] = ['view']; }
		else g.grants[key] = [...g.presets[preset]];
		this.renderUserGrants();
	},

	toggleGrant(i, perm, on) {
		const g = this.grantsEdit, key = g.rows[i].key;
		let perms = new Set(g.grants[key] || []);
		if (on) { perms.add(perm); perms.add('view'); if (perm === 'power') perms.delete('start'); }   // power includes start
		else if (perm === 'view') perms = new Set();          // nothing works without seeing the server
		else perms.delete(perm);
		g.open[key] = true;
		if (perms.size) g.grants[key] = g.perms.map(p => p.id).filter(p => perms.has(p)); else delete g.grants[key];
		this.renderUserGrants();
	},

	async saveUserGrants() {
		const g = this.grantsEdit;
		const res = await fetch(`/api/users/${encodeURIComponent(g.username)}/grants`, {
			method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ grants: g.grants })
		});
		if (!res.ok) return this.renderUserGrants(await this.apiError(res));
		this.openUsersModal();
	},

	async updateUser(username, changes) {
		const res = await fetch(`/api/users/${encodeURIComponent(username)}`, {
			method: 'PATCH',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(changes)
		});
		if (!res.ok) alert(`Not changed: ${await this.apiError(res)}`);
		this.openUsersModal();
	},

	async resetUserPassword(username) {
		const pw = await rpPrompt(`New password for ${username} (8+ characters). They will be signed out everywhere.`);
		if (pw === null) return;
		await this.updateUser(username, { password: pw });
	},

	async resetUserTwoFactor(username) {
		if (!await rpConfirm(`Turn off two-factor sign-in for '${username}' and remove their passkeys (Windows panels)? Use this when they lost their phone or PC: they sign in with their password and set it up again.`)) return;
		const res = await fetch(`/api/users/${encodeURIComponent(username)}/reset-2fa`, { method: 'POST' });
		if (!res.ok) alert(`Not reset: ${await this.apiError(res)}`);
		this.openUsersModal();
	},

	async deleteUser(username) {
		if (!await rpConfirm(`Delete panel user '${username}'? They will be signed out immediately.`)) return;
		const res = await fetch(`/api/users/${encodeURIComponent(username)}`, { method: 'DELETE' });
		if (!res.ok) alert(`Not deleted: ${await this.apiError(res)}`);
		this.openUsersModal();
	},
};

window.onload = () => ServerApp.init();