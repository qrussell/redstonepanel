"""Takes the user manual's screenshots from the demo cluster that demo.sh builds, in the dark and
the light theme.

Runs in the Playwright image on the demo's Docker network (demo.sh starts it). BASE is the
master's address, RP_USER/RP_PASS the demo admin. Every picture is 1440x900 unless noted. Dark
pictures go to /out (docs/guide/images), light ones to /out/light; the docs show the one that
matches the reader's theme (see docs/guide/README.md, "About the screenshots").

Phone pictures (1.16.10) are 390x844, like a phone, and named phone-*.png. The QR code dialog
(phone-qr.png) is the desktop's.

update-alert.png and bedrock-auto-update.png (1.16.12) are the Maintenance tab's Update Server
card: demo.sh deploys Paper 1.21.4 so there is something newer, turns on Update automatically
for the Bedrock server and runs the update check.

terminal.png and phone-terminal.png (1.21.10) log in to the master's terminal as steve, the
Linux account demo.sh adds with the demo admin's password, and run a few commands.

The world map (1.30): demo.sh adds BlueMap to the master's Paper server. Before the first map
picture, make_land asks for the land around spawn the way the panel's map does (core/mapgen.py)
and waits for BlueMap to draw it, so world.png, world-map.png and the join page's map
(join-page-map.png) show real land. The join page shows the map, and join-pages.png and
join-access.png show its See the map tick and the visitors' New land switch.

The world library (1.31): world-library.png saves the master's Paper and Bedrock servers' worlds
to the library (they stay there for later pictures) and shows the World library page;
world-library-card.png is its card on World & Maps.

The last step moves the demo's Bedrock server to the node and back (cluster-moved.png), with a
pre-copy (1.16.13) so the picture shows how long it was down, so it runs after everything else.

1.38.2 and 1.38.3: backups.png runs the restore check first; dialog-confirm.png and
dialog-prompt.png are the panel's own dialogs; activity.png is the Activity list;
community-header.png and community-servers.png are two sections of the Community tab, with a
logo drawn here and uploaded (1.39.2: community-website.png is a third, the WordPress plugin box and
the summary for a site of your own); sidebar-find.png is the sidebar filtered by Find a server.

1.41: containers-found.png is New server's Containers found list, from canned answers (the demo
machines have no Docker): a container to import or manage in place, one managed in place and one
imported.
"""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

BASE = os.environ["BASE"]
OUT = os.environ.get("OUT", "/out")
# The public join pages (1.21.5) are on the same machine as the panel, on their own port
JOIN_BASE = BASE.rsplit(":", 1)[0] + ":8444" if BASE.count(":") == 2 else BASE + ":8444"
THEMES = os.environ.get("THEMES", "dark light").split()
# ONLY="new server,modpack": take just these steps (the names given to step()), to retake a few
# pictures on a demo kept with KEEP=1. The sign-in picture and the move are skipped too.
ONLY = [s.strip() for s in os.environ.get("ONLY", "").split(",") if s.strip()]
taken, failed, skipped = [], [], []
LAND = {"made": False}          # the map's land is made once, before the first map picture


def folder(theme):
    d = OUT if theme == "dark" else os.path.join(OUT, theme)
    os.makedirs(d, exist_ok=True)
    return d


class Shooter:
    def __init__(self, browser, theme, phone=False):
        self.theme, self.out = theme, folder(theme)
        size = {"width": 390, "height": 844} if phone else {"width": 1440, "height": 900}
        extra = {"is_mobile": True, "has_touch": True, "device_scale_factor": 2} if phone else {}
        self.ctx = browser.new_context(ignore_https_errors=True, viewport=size, color_scheme=theme, **extra)
        # The panel keeps its theme in localStorage (Settings → Theme); set it before any page runs
        self.ctx.add_init_script(f"try {{ localStorage.setItem('rp_themeMode', '{theme}') }} catch (e) {{}}")
        self.page = self.ctx.new_page()
        self.page.on("dialog", lambda d: d.accept())   # "Delete the old copy" asks first

    def shot(self, name, full=False, element=None):
        self.page.wait_for_timeout(700)
        path = f"{self.out}/{name}.png"
        if element:
            self.page.locator(element).first.screenshot(path=path)
        else:
            self.page.screenshot(path=path, full_page=full)
        taken.append(f"{self.theme}/{name}")

    def tall_shot(self, name, element):
        """An element taller than the screen, in a scrolling pane: makes the screen tall enough to
        show all of it and hides the console dock waiting below the screen, then puts both back."""
        page = self.page
        size = page.viewport_size
        extra = page.evaluate("""() => [...document.querySelectorAll('body *')]
            .reduce((n, el) => Math.max(n, el.scrollHeight - el.clientHeight), 0)""")
        page.evaluate("document.getElementById('console-dock').style.visibility = 'hidden'")
        page.set_viewport_size({"width": size["width"], "height": size["height"] + extra})
        try:
            self.shot(name, element=element)
        finally:
            page.set_viewport_size(size)
            page.evaluate("document.getElementById('console-dock').style.visibility = ''")

    def step(self, name, fn):
        if ONLY and name not in ONLY:
            return
        try:
            fn()
        except Exception as e:  # keep going: one missing picture shouldn't stop the rest
            failed.append(f"{self.theme} {name}: {e}")
            print(f"FAIL  {self.theme} {name}: {e}")

    def open_server(self, name, node=False, tab="overview"):
        self.page.evaluate("""([name, node]) => {
            const s = ServerApp.servers.find(s => s.name === name && !!s.node === node);
            ServerApp.openWorkspace(s);
        }""", [name, node])
        self.page.wait_for_timeout(2500)
        if tab != "overview":
            self.page.click(f"#tab-btn-{tab}")
            self.page.wait_for_timeout(2500)

    def close_modals(self):
        self.page.keyboard.press("Escape")
        self.page.evaluate("""() => document.querySelectorAll('#modal-overlay, #settings-overlay, .modal-overlay, [id$="-modal"], #template-workspace')
                           .forEach(e => e.classList.add('hidden'))""")
        self.page.wait_for_timeout(300)

    def scroll_to_text(self, text):
        self.page.evaluate("""(text) => {
            const el = [...document.querySelectorAll('h2, h3, h4, label, div, p')]
                .find(e => e.childElementCount === 0 && e.textContent.trim() === text);
            if (el) el.scrollIntoView({block: 'start'});
        }""", text)
        self.page.wait_for_timeout(500)

    def sign_in(self, picture=True):
        page = self.page
        page.goto(BASE + "/static/login.html")
        page.wait_for_timeout(1500)
        if picture and not ONLY:
            self.step("sign-in", lambda: self.shot("sign-in", element="form"))
        r = self.ctx.request.post(BASE + "/api/auth/login",
                                  data={"username": os.environ["RP_USER"], "password": os.environ["RP_PASS"]})
        if not r.ok:
            sys.exit("sign-in failed")
        page.goto(BASE + "/static/index.html")
        page.wait_for_timeout(5000)

    def addons_browse(self, name, node, query=None, source=None):
        page = self.page
        self.open_server(name, node=node, tab="addons")
        page.evaluate("ServerApp.addonView('browse')")
        page.wait_for_timeout(4000)
        if source:
            page.select_option("#addon-source", source)
            page.wait_for_timeout(4000)
        if query:
            page.fill("#addon-q", query)
            page.keyboard.press("Enter")
            page.wait_for_timeout(4000)

    def terminal(self, commands):
        """Opens the master's terminal, logs in as steve at its login: prompt (the demo admin is a
        panel account) and runs commands."""
        page = self.page
        page.evaluate("ServerApp.openTerminal('', 'Survival Box')")
        page.wait_for_selector(".rp-terminal .xterm-rows:has-text('login:')", timeout=30000)
        page.keyboard.type("steve\n")
        page.wait_for_selector(".rp-terminal .xterm-rows:has-text('Password')", timeout=15000)
        page.keyboard.type(os.environ["RP_PASS"] + "\n")
        page.wait_for_selector(".rp-terminal .xterm-rows:has-text('steve@survival-box')", timeout=30000)
        page.keyboard.type("clear\n")
        page.wait_for_timeout(500)
        for c in commands:
            page.keyboard.type(c + "\n")
            page.wait_for_timeout(1500)
        page.wait_for_timeout(1000)

    def close_terminal(self):
        self.page.evaluate("document.querySelectorAll('.rp-terminal [data-act=close]').forEach(b => b.click())")
        self.page.wait_for_timeout(500)

    def make_land(self, radius=500):
        """1.30: makes the land within `radius` blocks of 0,0 on the Paper server's map, through
        the map frame's own land request (forceload, one 64-block square at a time), then waits
        for BlueMap in the server to draw it. Once per run."""
        if LAND["made"]:
            return
        r, srv = self.ctx.request, BASE + "/api/servers/minecraft-java"
        d = r.get(srv + "/map").json()
        if not d.get("map"):
            raise RuntimeError("the Paper server has no map (demo.sh adds BlueMap)")
        if d.get("needs_restart") or d.get("restart_for_settings"):
            r.post(srv + "/action", data={"action": "restart"})
            time.sleep(90)
        t = r.post(srv + "/map/ticket").json()
        p = self.ctx.new_page()
        land = """(body) => fetch('land', {method: 'POST', headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(body), credentials: 'same-origin', cache: 'no-store'})
                    .then(r => r.ok ? r.json() : r.text().then(t => ({error: r.status + ' ' + t})))"""
        try:
            p.goto(JOIN_BASE + t["frame"])
            p.wait_for_timeout(1000)
            # Only this request: the frame's own map would ask for its view instead
            p.evaluate("document.getElementById('m').remove()")
            got = p.evaluate(land, {"map": "world", "x": 0, "z": 0, "r": radius})
            print("land:", got, flush=True)
            for _ in range(180):                         # up to 30 minutes
                p.wait_for_timeout(10000)
                got = p.evaluate(land, {})
                if got.get("error"):
                    raise RuntimeError(f"making land: {got['error']}")
                if not got.get("working"):
                    break
                print(f"land: {got.get('queued')} squares to go", flush=True)
        finally:
            p.close()
        # BlueMap draws the new chunks as the server saves them: wait until its files stop growing
        last, still = None, 0
        for _ in range(90):
            size = r.get(srv + "/map").json().get("size")
            still = still + 1 if size == last else 0
            last = size
            if still >= 6:
                break
            time.sleep(10)
        print("map drawn:", last, "bytes", flush=True)
        LAND["made"] = True

    # ---------------------------------------------------------------------------
    def everything(self):
        page, step, shot = self.page, self.step, self.shot
        self.sign_in()

        # The setup guide (1.16.1): the demo has servers, backups and cluster HTTPS but no webhook,
        # so it shows 3 of 4. It's hidden again afterwards so the other dashboard pictures don't
        # change with it.
        def setup_guide():
            self.ctx.request.put(BASE + "/api/settings/setup", data={"dismissed": False})
            page.evaluate("ServerApp.showDashboard()")
            page.wait_for_selector("section:has-text('Set up RedstonePanel')", timeout=15000)
            shot("setup-guide", element="section:has-text('Set up RedstonePanel')")
        step("setup guide", setup_guide)
        self.ctx.request.put(BASE + "/api/settings/setup", data={"dismissed": True})
        page.evaluate("ServerApp.showDashboard()")
        page.wait_for_timeout(2500)
        step("dashboard", lambda: shot("dashboard", full=True))

        def accent_color():
            # 1.21.2: the colored dot beside the sun/moon switch, with its four choices open
            page.locator('#theme-corner button[aria-label="Accent color"]').click()
            page.wait_for_timeout(300)
            width = page.viewport_size["width"]
            page.screenshot(path=f"{self.out}/accent-color.png", clip={"x": width - 720, "y": 0, "width": 720, "height": 150})
            taken.append(f"{self.theme}/accent-color")
            page.keyboard.press("Escape")
        step("accent color", accent_color)

        def cluster():
            page.evaluate("ServerApp.openCluster()")
            page.wait_for_timeout(3500)
            shot("cluster")
            page.locator("button", has_text="Move…").first.click()
            shot("cluster-move")
            page.check("#move-precopy")                  # 1.16.13
            shot("cluster-precopy", element="#modal-content")
            page.evaluate("ServerApp.closeModal()")
        step("cluster", cluster)

        # Port forwarding (1.16.14): what to forward on the internet router, master and node
        def port_forwarding():
            page.evaluate("ServerApp.openPorts()")
            page.wait_for_selector("text=Forward these", timeout=30000)
            page.wait_for_timeout(1500)
            # The page scrolls inside #ports-body, so grow the window to fit it for one picture
            size = page.viewport_size
            tall = page.evaluate("document.getElementById('ports-body').scrollHeight + 200")
            page.set_viewport_size({"width": size["width"], "height": max(size["height"], tall)})
            shot("port-forwarding")
            page.set_viewport_size(size)
        step("port forwarding", port_forwarding)

        # 1.30: the World tab with the Paper server's map (BlueMap, from demo.sh) on the land
        # make_land made, and the Map card alone
        def world_map():
            self.make_land()
            self.open_server("minecraft-java", tab="world")
            page.wait_for_selector("#world-map-frame", timeout=30000)
            page.wait_for_timeout(15000)                 # the frame opens BlueMap, which loads its tiles
            shot("world")
            # The Map card whole, with a margin: taller than the screen, so the screen grows for it
            # (the map stays at its largest, 720 px) and the console dock below is hidden
            size = page.viewport_size
            page.evaluate("document.getElementById('console-dock').style.visibility = 'hidden'")
            page.set_viewport_size({"width": size["width"], "height": 1150})
            try:
                page.evaluate("document.getElementById('world-map-card').scrollIntoView({block: 'center'})")
                page.wait_for_timeout(6000)              # BlueMap fills the bigger view
                b = page.locator("#world-map-card").bounding_box()
                pad = 16
                page.screenshot(path=f"{self.out}/world-map.png",
                                clip={"x": b["x"] - pad, "y": b["y"] - pad, "width": b["width"] + 2 * pad,
                                      "height": b["height"] + 2 * pad})
                taken.append(f"{self.theme}/world-map")
            finally:
                page.set_viewport_size(size)
                page.evaluate("document.getElementById('console-dock').style.visibility = ''")
        step("world map", world_map)

        # 1.31: the World library page with a world from each of the master's servers, and the
        # World library card on World & Maps. The worlds stay for the pictures after this one.
        def world_library():
            have = self.ctx.request.get(BASE + "/api/library").json()
            names = {w.get("name") for w in have.get("worlds") or []}
            for server, name, note in (("minecraft-java", "Season 1", "The first summer, before the reset"),
                                       ("minecraft-bedrock", "Island start", "Clean start for the Bedrock crew")):
                if name not in names:
                    r = self.ctx.request.post(BASE + f"/api/servers/{server}/library",
                                              data={"name": name, "note": note}, timeout=180000)
                    if not r.ok:
                        raise RuntimeError(f"saving {server}: {r.status} {r.text()[:200]}")
            page.evaluate("ServerApp.openWorlds()")
            page.wait_for_selector("#worlds-body :text('Season 1')", timeout=30000)
            shot("world-library")
            page.evaluate("ServerApp.closeWorlds()")
            self.open_server("minecraft-java", tab="world")
            page.wait_for_selector("#world-library-card:not(.hidden)", timeout=15000)
            page.evaluate("document.getElementById('world-library-card').scrollIntoView({block: 'center'})")
            shot("world-library-card", element="#world-library-card")
        step("world library", world_library)

        # Join pages (1.21.5): the admin's page, and the master's Java server's public page as a
        # player sees it (on the join port, 8444, same host as the panel), with the world map
        # (1.30) that visitors may make new land on
        def join_pages():
            put = """async ([path, body]) => (await fetch(path, {method: 'PUT',
                     headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)})).status"""
            for path, body in (("/api/settings/join", {"enabled": True, "port": 8444, "index": False}),
                               ("/api/join-pages/page", {"member": "local", "server": "minecraft-java", "enabled": True,
                                                         "slug": "survival", "address": "play.example.org",
                                                         "note": "We play most evenings. Be kind, no griefing.",
                                                         "link_url": "https://discord.gg/example",
                                                         "link_label": "Join our Discord",
                                                         "show_map": True, "map_players": True, "map_land": True})):
                code = page.evaluate(put, [path, body])
                if code != 200:
                    raise RuntimeError(f"{path} answered {code}")
            page.evaluate("ServerApp.openJoin()")
            page.wait_for_selector("text=The public port", timeout=30000)
            page.wait_for_timeout(1500)
            # The Paper server's page open at Show the world map and its two switches
            page.evaluate("ServerApp.toggleJoinForm('local/minecraft-java')")
            page.wait_for_selector("#join-map-local_minecraft-java", timeout=15000)
            # centred on 1.32's Show in Discord's server list, with the map switches still above it
            page.evaluate("document.getElementById('join-in-discord-local_minecraft-java').scrollIntoView({block: 'center'})")
            shot("join-pages")
            # Who can see this page, by permission, with a See the map tick per row. The demo has
            # no Discord bot, so the sign-in choices and rows are laid over the panel's own answer.
            page.evaluate("""() => {
                const d = ServerApp.joinData, m = d.members.find(m => m.local) || d.members[0];
                const s = m.servers.find(s => s.name === 'minecraft-java');
                d.signin = Object.assign({}, d.signin, {discord: true, guild: true, discord_setup: true,
                    roles: [{id: '333333333333333333', name: 'Moderators'}, {id: '444444444444444444', name: 'Players'}]});
                Object.assign(s.page, {access: 'permission', signin_panel: true, signin_discord: true, discord_member: true,
                    discord_invite: 'https://discord.gg/example', rules: [
                        {who: 'discord_member', see: true, map: true, start: true, stop: false},
                        {who: 'discord_role:333333333333333333', name: 'Moderators', see: true, map: true, start: true, stop: true},
                        {who: 'panel_perms', see: true, map: true, start: true, stop: true}]});
                ServerApp.renderJoin();
            }""")
            box = "div.rounded:has(> p:text-is('Who can see this page'))"
            page.locator(box).first.scroll_into_view_if_needed()
            shot("join-access", element=box)
            page.evaluate("ServerApp.loadJoin()")        # back to what the panel has
            page.wait_for_timeout(1500)
            # 1.38.4: the public port card, with the site menu and new tab switches
            self.tall_shot("join-public-port", "div:has(> h3:text-is('The public port'))")
            # The Paper page's link name and address, as with a Cloudflare Tunnel set up (laid over
            # the panel's own answer, like the sign-in rows above)
            page.evaluate("""() => {
                const d = ServerApp.joinData, m = d.members.find(m => m.local) || d.members[0];
                m.servers.find(s => s.name === 'minecraft-java').page.address = '';
                d.public_url = 'https://join.example.org/join';
                d.public_address = 'minecraft.example.org';
                d.proxy = Object.assign({}, d.proxy, {tunnel: 'https://join.example.org'});
                ServerApp.renderJoin();
            }""")
            top = page.locator("label:has(> #join-enabled-local_minecraft-java)")
            grid = page.locator("div.grid:has(> label > #join-slug-local_minecraft-java)")
            grid.evaluate("e => e.scrollIntoView({block: 'center'})")
            page.wait_for_timeout(700)
            a, b = top.bounding_box(), grid.bounding_box()
            page.screenshot(path=f"{self.out}/join-page-addresses.png",
                            clip={"x": b["x"] - 12, "y": a["y"] - 14, "width": b["width"] + 24,
                                  "height": b["y"] + b["height"] - a["y"] + 28})
            taken.append(f"{self.theme}/join-page-addresses")
            page.evaluate("ServerApp.loadJoin()")
            page.wait_for_timeout(1500)
            # Through a proxy, filled in for a HAProxy on 10.0.0.1, with its settings open
            page.evaluate("""() => {
                const d = ServerApp.joinData;
                d.proxy = Object.assign({}, d.proxy, {addresses: ['10.0.0.1'], url: 'https://play.example.org', tunnel: ''});
                ServerApp.renderJoin();
                document.getElementById('join-haproxy').closest('details').open = true;
            }""")
            self.tall_shot("join-pages-proxy", "div:has(> h3:text-is('Through a proxy (HAProxy or Cloudflare, optional)'))")
            page.evaluate("ServerApp.loadJoin()")
            self.make_land()                             # the map's land, when the world map step didn't run
            public = self.ctx.new_page()
            try:
                public.goto(JOIN_BASE + "/join/survival")
                public.wait_for_selector("text=How to join", timeout=30000)
                public.locator(".mapcard").scroll_into_view_if_needed()
                public.wait_for_timeout(15000)           # the map frame loads when it comes into view
                public.screenshot(path=f"{self.out}/join-page-map.png")
                taken.append(f"{self.theme}/join-page-map")
                public.evaluate("window.scrollTo(0, 0)")  # the top, with the map's first rows drawn
                public.wait_for_timeout(1500)
                public.screenshot(path=f"{self.out}/join-page.png")
                taken.append(f"{self.theme}/join-page")
            finally:
                public.close()
        step("join pages", join_pages)

        # Community page (1.38): the admin's tab in Public pages, and the page as a visitor sees it
        def community_page():
            logo = page.evaluate("""async () => {
                const c = document.createElement('canvas'); c.width = c.height = 128;
                const g = c.getContext('2d');
                g.fillStyle = '#b91c1c'; g.fillRect(0, 0, 128, 128);
                g.fillStyle = '#ffffff'; g.font = 'bold 60px sans-serif';
                g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('SB', 64, 68);
                return (await fetch('/api/community/logo', {method: 'PUT', headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({data: c.toDataURL('image/png').split(',')[1]})})).status;
            }""")
            if logo != 200:
                raise RuntimeError(f"/api/community/logo answered {logo}")
            code = page.evaluate("""async (body) => (await fetch('/api/community', {method: 'PUT',
                     headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)})).status""",
                {"enabled": True, "home": False, "template": "redstone", "accent": "red",
                 "name": "Survival Box", "logo_mode": "image", "logo_show_name": True,
                 "servers_layout": "auto", "tagline": "A friendly community, run from home.",
                 "welcome": "Welcome! We play most evenings on Java and Bedrock. Everyone is welcome.",
                 "discord_url": "https://discord.gg/example",
                 "rules": "Be kind and respectful.\nNo griefing or stealing.\nNo cheating or unfair exploits.",
                 "faq": [{"q": "I can't join: not whitelisted",
                          "a": "Link your exact Minecraft name in Discord and wait for approval."}],
                 "address": "community.example.org",
                 "site_origins": "https://rp-minecraft.example.org",
                 "connect_note": "Java uses port 25565. Bedrock uses 19132. At home, use the LAN address."})
            if code != 200:
                raise RuntimeError(f"/api/community answered {code}")
            page.evaluate("ServerApp.openJoin()")
            page.wait_for_selector("text=The public port", timeout=30000)
            page.evaluate("ServerApp.setJoinTab('community')")
            page.wait_for_selector("text=Where it lives", timeout=30000)
            page.wait_for_timeout(1000)
            page.evaluate("document.querySelector('#join-body').scrollTo(0, 0)")
            page.wait_for_timeout(500)
            shot("community-page")
            card = "#join-body > div:has(> h3:text-is('{}'))"
            self.tall_shot("community-header", card.format("The page"))
            self.tall_shot("community-servers", card.format("Servers"))
            # 1.39.2: the WordPress plugin box and the summary for a site of your own
            self.tall_shot("community-website", card.format("A website of your own (optional)"))
            self.scroll_to_text("Where it lives (the address)")
            shot("community-address")
            page.evaluate("ServerApp.setJoinTab('pages')")
            public = self.ctx.new_page()
            try:
                public.goto(JOIN_BASE + "/join/_community")
                public.wait_for_selector("text=Get started", timeout=30000)
                public.wait_for_timeout(1500)
                public.screenshot(path=f"{self.out}/community-public.png", full_page=True)
                taken.append(f"{self.theme}/community-public")
                # 1.38.4: the list at /join wears the Community page's header
                index = """async (on) => (await fetch('/api/settings/join', {method: 'PUT',
                           headers: {'Content-Type': 'application/json'},
                           body: JSON.stringify({enabled: true, port: 8444, index: on})})).status"""
                if page.evaluate(index, True) != 200:
                    raise RuntimeError("couldn't turn the /join list on")
                try:
                    public.wait_for_timeout(3000)
                    public.goto(JOIN_BASE + "/join")
                    public.wait_for_selector("text=Pick a server", timeout=30000)
                    public.wait_for_timeout(1500)
                    public.screenshot(path=f"{self.out}/join-list.png")
                    taken.append(f"{self.theme}/join-list")
                finally:
                    page.evaluate(index, False)
            finally:
                public.close()
        step("community page", community_page)

        def master_java():
            self.ctx.request.post(BASE + "/api/servers/minecraft-java/backups/check", timeout=180000)
            self.open_server("minecraft-java")
            shot("overview")
            for tab, name in (("chat", "live-chat"), ("properties", "configuration"), ("maintenance", "maintenance"),
                              ("backups", "backups"), ("files", "files"), ("addons", "plugins")):
                self.open_server("minecraft-java", tab=tab)
                shot(name)
        step("master java tabs", master_java)

        # 1.17: the Performance card (tick health, history, suggestions) and Memory and limits.
        # The history is whatever the sampler measured since the demo started (one point a minute).
        def performance():
            self.ctx.request.put(BASE + "/api/servers/minecraft-java/resources", data={"memory": "auto", "cpu": 2})
            self.open_server("minecraft-java")
            page.wait_for_selector("#overview-perf h3", timeout=15000)
            for _ in range(12):                          # the first history point comes a minute after start
                if not page.locator("#overview-perf :text('Nothing measured yet')").count():
                    break
                page.wait_for_timeout(15000)
                self.open_server("minecraft-java")
                page.wait_for_selector("#overview-perf h3", timeout=15000)
            page.evaluate("document.getElementById('overview-perf').scrollIntoView({block: 'start'})")
            shot("performance")
            shot("performance-card", element="#overview-perf")
            self.open_server("minecraft-java", tab="maintenance")
            page.wait_for_selector("#res-limit-mode", timeout=15000)
            shot("memory-and-limits", element="#resources-card")
        step("performance", performance)

        # 1.33: the Security card on the Overview (core/security.py)
        def security():
            self.open_server("minecraft-java")
            page.wait_for_selector("#overview-security section h3", timeout=15000)
            page.evaluate("document.getElementById('overview-security').scrollIntoView({block: 'start'})")
            shot("security-card", element="#overview-security")
        step("security", security)

        def configuration():
            self.open_server("minecraft-java", tab="properties")
            page.fill("#prop-search", "difficulty")
            page.wait_for_timeout(800)
            shot("configuration-filter")
            page.fill("#prop-search", "")
            page.evaluate("ServerApp.switchConfigSubTab('raw')")
            page.wait_for_timeout(2000)
            shot("configuration-raw")
            page.evaluate("ServerApp.switchConfigSubTab('players')")
            page.wait_for_timeout(2500)
            shot("player-roles")
            page.evaluate("ServerApp.switchConfigSubTab('visual')")
        step("configuration", configuration)

        def restarts():
            self.open_server("minecraft-java", tab="maintenance")
            self.scroll_to_text("Scheduled Restarts")
            shot("scheduled-restarts")
        step("scheduled restarts", restarts)

        # 1.39: the Opening Hours card (left off: its suggested rows, nothing scheduled)
        def opening_hours():
            self.open_server("minecraft-java", tab="maintenance")
            page.wait_for_selector("#hours-enabled", timeout=15000)
            page.evaluate("document.getElementById('hours-card').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(500)
            shot("opening-hours", element="#hours-card")
        step("opening hours", opening_hours)

        # 1.16.12: the Paper server (1.21.4 in the demo) has an update alert; Bedrock updates itself
        def updates():
            self.open_server("minecraft-java", tab="maintenance")
            page.wait_for_selector("#autoupdate-content div", timeout=15000)
            shot("update-alert", element="div:has(> #autoupdate-content)")
            self.open_server("minecraft-bedrock", tab="maintenance")
            page.wait_for_selector("#autoupdate-enabled", timeout=15000)
            shot("bedrock-auto-update", element="div:has(> #autoupdate-content)")
        step("updates", updates)

        # 1.19: the Server type card and the preview of changing the Paper server to Fabric
        # (the preview changes nothing, so the demo's server stays as it is)
        def server_type():
            self.open_server("minecraft-java", tab="maintenance")
            page.wait_for_selector("#convert-body button", timeout=15000)
            shot("server-type", element="#convert-card")
            page.evaluate("ServerApp.previewConvert('fabric')")
            page.wait_for_selector("#convert-go", timeout=60000)
            shot("change-type-preview", element="#modal-content")
            page.evaluate("ServerApp.closeModal()")
        step("server type", server_type)

        def file_editor():
            self.open_server("minecraft-java", tab="files")
            page.evaluate("ServerApp.openFileEditor('plugins/Essentials/config.yml')")
            page.wait_for_timeout(3000)
            shot("file-editor")
        step("file editor", file_editor)

        def hangar():
            self.addons_browse("minecraft-java", False, source="hangar")
            shot("plugins-hangar")
        step("hangar", hangar)

        def bedrock():
            self.open_server("minecraft-bedrock")
            shot("overview-bedrock")
            for tab, name in (("backups", "backups-bedrock"), ("addons", "addons-bedrock")):
                self.open_server("minecraft-bedrock", tab=tab)
                shot(name)
        step("bedrock tabs", bedrock)

        def node_java():
            self.open_server("minecraft-java", node=True)
            shot("node-server")
            self.open_server("minecraft-java", node=True, tab="addons")
            shot("mods")
            if "update available" in page.inner_text("body").lower():
                shot("mods-updates")
            else:
                skipped.append(f"{self.theme}/mods-updates (no update available in the demo)")
        step("node server tabs", node_java)

        # 1.21.6: the Mods tab's Player pack view, for the Fabric server on the node (asks Modrinth)
        def player_pack():
            self.open_server("minecraft-java", node=True, tab="addons")
            page.evaluate("ServerApp.addonView('pack')")
            page.wait_for_selector("#pack-extra", timeout=30000)
            page.wait_for_timeout(1000)
            shot("player-pack")
        step("player pack", player_pack)

        def catalog():
            self.addons_browse("minecraft-java", True)
            shot("mods-catalog")
            self.addons_browse("minecraft-java", True, query="chunky")
            shot("mods-browse")
            page.locator("#addon-results [onclick^='ServerApp.openAddonDetail'], [onclick^='ServerApp.openAddonDetail']").first.click()
            page.wait_for_selector("#addon-detail", timeout=15000)
            page.wait_for_timeout(2500)
            shot("mods-details", element="#addon-detail")
        step("catalog", catalog)

        # Pictures of states the demo can't be put in (a crash, an update, a modpack, a Discord
        # bot, players online) take canned answers in the panel's own pages.
        def canned(answers, fn):
            def answer(body):
                return lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(body))
            for route, body in answers.items():
                page.route(route, answer(body))
            try:
                fn()
            finally:
                for route in answers:
                    page.unroute(route)

        def crash_card():
            now = int(time.time())
            lines = [{"text": f"[12:00:{i:02d}] [main/INFO]: Loading", "hl": False} for i in range(15)]
            lines += [{"text": "[12:00:16] [main/ERROR]: Incompatible mods found!", "hl": True}] * 6
            rec = {"server": "minecraft-java", "at": now - 420, "source": "logs/latest.log", "exit": "exited 1",
                   "causes": [{"id": "dependency", "title": "Missing or wrong dependency",
                               "text": "Ledger requires Fabric API and Fabric Language Kotlin, which aren't installed.",
                               "fix": "Install Fabric API and Fabric Language Kotlin on the Mods tab, or turn Ledger off."}],
                   "suspects": [{"file": "ledger-1.3.7-fix.jar", "name": "Ledger", "enabled": True, "present": True}],
                   "undo": {"at": now - 3 * 3600, "files": ["ledger-1.3.7-fix.jar"]}, "noun": "mod",
                   "lines": lines, "dismissed": False}

            def take():
                self.open_server("minecraft-java", node=True)
                page.wait_for_selector("#overview-crash section", timeout=15000)
                shot("overview-crash")
            canned({"**/proxy/api/servers/minecraft-java/crash": {"crash": rec}}, take)
        step("crash card", crash_card)

        def mod_updates():
            names = ["lithium-fabric-0.15.3+mc1.21.4.jar", "ferritecore-7.1.3-fabric.jar"]
            items = {n: {"source": "modrinth", "project": n.split("-")[0], "slug": n.split("-")[0],
                         "update": {"version": v, "channel": "release"} if v else None}
                     for n, v in zip(names, ("0.15.4+mc1.21.4", None))}

            def take():
                self.open_server("minecraft-java", node=True, tab="addons")
                page.evaluate("ServerApp.addonView('installed')")   # catalog left it on Browse
                page.wait_for_selector("button:has-text('Update to')", timeout=30000)
                shot("mods-updates")
            canned({"**/addons/updates*": {"items": items, "unknown": []}}, take)
        step("mod updates", mod_updates)

        def modpack_card():
            pack = {"name": "Adrenaserver", "version": "1.7.0+1.21.1.fabric", "loader": "fabric",
                    "minecraft": "1.21.1", "files": 11, "kind": "mrpack", "can_check": True,
                    "url": "https://modrinth.com/modpack/adrenaserver"}

            def take():
                self.open_server("minecraft-java", tab="maintenance")
                page.wait_for_selector("#modpack-card:not(.hidden)", timeout=15000)
                shot("modpack-card", element="#modpack-card")
            canned({"**/api/servers/minecraft-java/modpack": {"pack": pack}}, take)
        step("modpack card", modpack_card)

        def file_visual():
            self.open_server("minecraft-java", tab="files")
            page.evaluate("ServerApp.openFileEditor('server.properties')")
            page.wait_for_selector("#file-editor-modes:not(.hidden)", timeout=15000)
            page.evaluate("ServerApp.setFileEditorMode('visual', true)")
            shot("file-visual")
            page.evaluate("ServerApp.fileEditor = null")
        step("file visual", file_visual)

        def quick_commands():
            chat = {"messages": ["<Alex> hi", "<Sam> anyone up for the nether?"], "chat_pack": None}
            assist = {"online": ["Sam", "Steve"], "known": ["Stella"], "commands": [], "gamerules": []}

            def take():
                self.open_server("minecraft-java", tab="chat")
                page.wait_for_selector("#chat-cmd-select", timeout=15000)
                page.click("#chat-input")
                page.wait_for_timeout(1000)
                page.fill("#chat-input", "/gamemode creative s")
                page.wait_for_selector("#chat-suggest:not(.hidden)")
                shot("quick-commands")
                page.fill("#chat-input", "")
                page.evaluate("ServerApp.hideChatSuggest(true)")
                page.evaluate("""() => { const s = document.getElementById('chat-cmd-select');
                    s.value = [...s.options].find(o => o.text.includes('(/tp)')).value;
                    s.dispatchEvent(new Event('change')); }""")
                page.wait_for_selector("#chat-builder:not(.hidden)")
                selects = page.locator("#chat-builder select:visible")
                selects.nth(0).select_option("Steve")
                selects.nth(1).select_option(label="To a place (x y z)")
                boxes = page.locator("#chat-builder input:visible")
                for i, value in enumerate(("100", "64", "-20")):
                    boxes.nth(i).fill(value)
                shot("quick-commands-form")
            canned({"**/api/servers/minecraft-java/chat": chat,
                    "**/api/servers/minecraft-java/chat/assist": assist}, take)
        step("quick commands", quick_commands)

        def bedrock_chat():
            def take():
                self.open_server("minecraft-bedrock", tab="chat")
                page.wait_for_selector("#chat-pack:not(.hidden)", timeout=15000)
                shot("live-chat-bedrock", element="#tab-chat")
            canned({"**/api/servers/minecraft-bedrock/chat":
                    {"messages": ["[Server] Welcome to Bedrock level"], "chat_pack": "missing"}}, take)
        step("bedrock chat", bedrock_chat)

        def discord_whitelist():
            roles = [{"id": str(333333333333333333 + i), "name": n} for i, n in enumerate(
                ("Member", "Ages 10-16", "minecraft-java", "minecraft-bedrock", "Moderators", "Applicant"))]
            who = lambda did, name, **more: {"id": did, "name": name, "java": None, "bedrock": None, "approved": True,
                                             "approved_by": "steve", "member": True, "servers": [], "requests": [],
                                             "exceptions": {}, **more}
            data = {"enabled": True, "bot_on": True, "guild": "111111111111111111", "guild_used": "111111111111111111",
                    "bot": {"state": "online", "guilds": [{"id": "111111111111111111", "name": "Basement Crew",
                                                           "roles": roles}]},
                    "servers": {"*": {"mode": "roles", "roles": [roles[0]["id"]], "skip": []},
                                "minecraft-bedrock": {"mode": "approval", "roles": [], "skip": [roles[4]["id"]]}},
                    "trust": "approve", "members_intent": True, "link_channel": "555555555555555551",
                    "channels": [{"id": "555555555555555551", "name": "welcome"}], "invites": {}, "invite_list": [],
                    "mode_labels": {"off": "Off", "anyone": "Anyone in our Discord", "roles": "These roles",
                                    "approval": "Moderator approval"},
                    "waiting": 1,
                    "accounts": [who("222222222222222221", "alex_builds", java="AlexBuilds", servers=["minecraft-java"]),
                                 who("222222222222222222", "samcrafts", bedrock="SamCrafts",
                                     requests=["minecraft-bedrock"])]}

            def take():
                page.evaluate("ServerApp.openPanelSettings('discord-whitelist')")
                page.wait_for_selector("#set-discord-whitelist #dwl-servers b", timeout=20000)
                page.wait_for_timeout(1500)
                page.evaluate("document.querySelector('#set-discord-whitelist details').open = false")
                page.evaluate("document.querySelectorAll('body *').forEach(e => { if (getComputedStyle(e)"
                              ".position === 'sticky') e.style.position = 'static' })")
                self.tall_shot("discord-whitelist", "#set-section-discord-whitelist")
                self.close_modals()
            canned({"**/api/settings/discord-whitelist": data}, take)
        step("discord whitelist", discord_whitelist)

        def new_server():
            page.evaluate("ServerApp.openDeployModal()")
            page.wait_for_timeout(2500)
            page.select_option("#deploy-where", index=1)
            page.wait_for_timeout(2500)
            self.tall_shot("new-server", "#modal-content")   # taller than the screen since 1.20
            self.close_modals()
        step("new server", new_server)

        # 1.17.2: New server's Advanced options, opened and filled in for a Paper server on the
        # master (builds and Javas are the real lists), and Maintenance -> Java -> Startup flags.
        def new_server_advanced():
            page.evaluate("ServerApp.openDeployModal()")
            page.wait_for_timeout(2500)
            page.select_option("#deploy-where", index=0)
            page.select_option("#deploy-loader", "paper")
            page.evaluate("ServerApp.loadDeployVersions(); ServerApp.refreshAdvanced()")
            page.wait_for_timeout(3000)
            page.evaluate("document.getElementById('deploy-advanced').open = true")
            page.wait_for_timeout(2500)
            page.fill("#adv-name", "survival")
            page.fill("#adv-port", "25600")
            page.select_option("#adv-build", index=2)
            page.select_option("#adv-heap", "4G")
            page.select_option("#adv-flags", "aikar")
            page.select_option("#adv-memory-limit", "auto")
            page.fill("#adv-cpu", "2")
            page.fill("#adv-seed", "8675309")
            page.select_option("#adv-level-type", index=3)
            page.fill("#adv-motd", "Welcome to the SMP")
            page.select_option("#adv-difficulty", "hard")
            page.fill("#adv-max-players", "12")
            page.fill("#adv-whitelist", "Alex Sam")
            page.fill("#adv-ops", "Alex")
            self.tall_shot("new-server-advanced", "#modal-content")
            self.close_modals()
        step("new server advanced", new_server_advanced)

        # 1.20: New server -> From a modpack. The search is Modrinth's real list; the second picture
        # is the Modpack card on Maintenance, when the demo has a server made from a pack
        # (MODPACK_SERVER names it; demo.sh doesn't make one, because it would change every
        # picture with the server list in it).
        def modpack():
            page.evaluate("ServerApp.openDeployModal()")
            page.wait_for_timeout(2500)
            page.evaluate("ServerApp.openModpackDialog()")
            page.wait_for_selector("#pack-q")
            page.wait_for_timeout(5000)
            for _ in range(5):                           # the packs' icons come from Modrinth's CDN:
                missing = page.evaluate("""() => {       // ask again for any that didn't arrive
                    const bad = [...document.querySelectorAll('#modal-content img')].filter(i => !(i.complete && i.naturalWidth));
                    bad.forEach(i => { i.loading = 'eager'; const u = i.src; i.src = ''; i.src = u; });
                    return bad.length;
                }""")
                if not missing:
                    break
                page.wait_for_timeout(4000)
            shot("modpack-search")
            self.close_modals()
            server = os.environ.get("MODPACK_SERVER")
            if not server:
                skipped.append(f"{self.theme}/modpack-card (no MODPACK_SERVER)")
                return
            self.open_server(server, tab="maintenance")
            page.wait_for_selector("#modpack-card:not(.hidden)")
            page.wait_for_timeout(1500)
            shot("modpack-card", element="#modpack-card")
        step("modpack", modpack)

        # 1.40: Maintenance > Run as (the demo machines have no Docker or Podman: the card shows
        # Service with the Install buttons) and the Run as choice on New server's Advanced options
        def run_as():
            self.open_server("minecraft-java", tab="maintenance")
            page.wait_for_selector("#run-as-card:not(.hidden) #run-as-choice", timeout=15000)
            page.evaluate("document.getElementById('run-as-card').scrollIntoView({block: 'center'})")
            page.wait_for_timeout(500)
            shot("run-as", element="#run-as-card")
            page.evaluate("ServerApp.openDeployModal()")
            page.wait_for_timeout(2500)
            page.select_option("#deploy-where", index=0)
            page.select_option("#deploy-loader", "paper")
            page.evaluate("ServerApp.loadDeployVersions(); ServerApp.refreshAdvanced()")
            page.wait_for_timeout(3000)
            page.evaluate("document.getElementById('deploy-advanced').open = true")
            page.wait_for_selector("#adv-run-as-wrap:not(.hidden)", timeout=15000)
            page.evaluate("document.getElementById('adv-run-as-wrap').scrollIntoView({block: 'center'})")
            page.wait_for_timeout(500)
            shot("new-server-run-as", element="#adv-run-as-wrap")
            self.close_modals()
        step("run as", run_as)

        # 1.41: New server's Containers found (canned: the demo machines have no Docker), with a
        # container to import or manage in place, one managed in place (Undo) and one imported
        def containers_found():
            found = {
                "containers": [{
                    "runtime": "docker", "id": "4f2a9c1e7b3d", "name": "mc-family", "running": True,
                    "image": "itzg/minecraft-server:java21", "edition": "Java", "type": "Paper",
                    "version": "1.21.11", "port": 25570, "world": "family",
                    "data": {"volume": "mc-family-data", "at": "/data"},
                    "compose": {"project": "minecraft", "service": "family"},
                    "can_import": True, "why": None, "can_manage": True, "why_manage": None}],
                "adopted": [{"server": "minecraft-creative-old", "runtime": "docker",
                             "container": "mc-creative", "source": "itzg/minecraft-server:java21; volume mc-creative-data"}],
                "imported": [{"name": "mc-survival-2024", "runtime": "docker", "server": "minecraft-survival-2024",
                              "at": time.time() - 3 * 86400, "policy_set": True}],
                "runtimes": ["docker"], "notes": [], "job": None, "image_only": False}

            def take():
                page.evaluate("ServerApp.openDeployModal()")
                page.wait_for_selector("#found-containers button", timeout=15000)
                page.evaluate("document.getElementById('found-containers').scrollIntoView({block: 'center'})")
                page.wait_for_timeout(500)
                shot("containers-found", element="#found-containers")
                self.close_modals()
            canned({"**/api/containers/found*": found}, take)
        step("containers found", containers_found)

        def startup_flags():
            self.open_server("minecraft-java", tab="maintenance")   # chosen, not saved: no restart
            page.wait_for_selector("#flags-preset", timeout=15000)
            page.select_option("#flags-preset", "aikar")
            page.evaluate("document.getElementById('java-card').scrollIntoView({block: 'center'})")
            shot("startup-flags", element="#java-card")
        step("startup flags", startup_flags)

        def console():
            page.evaluate("ServerApp.toggleConsole(true)")
            page.wait_for_timeout(2500)
            shot("console")
            page.evaluate("ServerApp.toggleConsole(false)")
        step("console", console)

        def templates():
            page.evaluate("ServerApp.openTemplateManager()")
            page.wait_for_timeout(2500)
            shot("templates")
            self.close_modals()
        step("templates", templates)

        def users():
            page.evaluate("ServerApp.openUsersModal()")
            page.wait_for_timeout(2000)
            shot("users")
            self.close_modals()
        step("users", users)

        # 1.18: what a helper may do on each server, SFTP on the Files tab and in Panel Settings,
        # and SSH keys under Password
        def user_servers():
            page.evaluate("ServerApp.openUserGrants('alex')")
            page.wait_for_selector("#modal-content:has-text('Co-owner')", timeout=15000)
            page.wait_for_timeout(800)
            shot("user-servers")
            self.close_modals()
        step("user servers", user_servers)

        def sftp():
            self.open_server("minecraft-java", tab="files")
            page.wait_for_selector("#files-sftp:has-text('Username')", timeout=20000)
            shot("sftp", element="#files-sftp")
            page.evaluate("ServerApp.openAccountModal({})")
            page.wait_for_selector("#ssh-box", timeout=15000)
            page.wait_for_timeout(1500)
            page.evaluate("document.getElementById('ssh-box').scrollIntoView({block: 'center'})")
            shot("ssh-keys", element="#modal-content")
            self.close_modals()
        step("sftp", sftp)

        def settings():
            page.reload()
            page.wait_for_timeout(4000)
            page.evaluate("ServerApp.openPanelSettings()")
            page.wait_for_timeout(3500)
            shot("panel-settings")                 # 1.29: the first tab (Basics since 1.35), with the tab bar
            # Each card is on its tab (1.29): settingsGo opens the tab and scrolls to the card
            for card, name in (("notifications", "notifications"),
                               ("storage", "backup-storage"),        # 1.16.11: the demo's SSH storage on Creative Lab
                               ("servers-folder", "servers-folder"),  # 1.21.1
                               ("connection", "panel-settings-1")):   # Basics
                page.evaluate(f"ServerApp.settingsGo('{card}')")
                # the card scrolls to the top, under the sticky tab bar: show its title too
                page.evaluate("document.getElementById('settings-content').scrollBy(0, -110)")
                page.wait_for_timeout(800)
                shot(name)
            self.close_modals()
        step("settings", settings)

        # 1.21.10: the terminal, and its section in Settings
        def terminal():
            self.terminal(["systemctl status minecraft-java --no-pager -n 0 | head -8", "df -h /opt", "ls /opt"])
            shot("terminal")
            self.close_terminal()
            page.evaluate("ServerApp.openPanelSettings()")
            page.wait_for_selector("#set-terminal input", state="attached", timeout=20000)
            page.evaluate("ServerApp.settingsGo('terminal')")
            page.wait_for_timeout(1500)
            shot("terminal-settings", element="#set-terminal-wrap")
            self.close_modals()
        step("terminal", terminal)

        # 1.25: Start at boot (Maintenance tab), and API tokens with a new one shown once
        def api_tokens():
            self.open_server("minecraft-java", tab="maintenance")
            page.wait_for_selector("#boot-card:not(.hidden)", timeout=15000)
            shot("start-at-boot", element="#boot-card")
            for t in self.ctx.request.get(BASE + "/api/settings/api-tokens").json().get("tokens", []):
                self.ctx.request.delete(BASE + f"/api/settings/api-tokens/{t['id']}")
            page.evaluate("ServerApp.openPanelSettings()")
            page.wait_for_selector("#set-api-tokens details", state="attached", timeout=20000)
            page.evaluate("ServerApp.settingsGo('api-tokens')")
            page.evaluate("""fetch('/api/settings/api-tokens', {method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({name: 'Backup script', grants: {'*': ['view', 'backups']}, days: 90})})
                .then(r => r.json()).then(made => fetch('/api/settings/api-tokens', {method: 'POST',
                    headers: {'Content-Type': 'application/json'}, body: JSON.stringify({name: 'Discord bot',
                    grants: {'minecraft-java': ['view', 'power', 'console']}, days: null})}))
                .then(r => r.json()).then(made => ServerApp.loadApiTokens(made))""")
            page.wait_for_selector("#api-token-made", timeout=15000)
            page.evaluate("document.querySelector('#set-api-tokens details').open = true")
            page.evaluate("document.getElementById('set-section-api-tokens').scrollIntoView({block: 'start'})")
            page.wait_for_timeout(500)
            shot("api-tokens", element="#set-api-tokens")
            self.close_modals()
        step("api tokens", api_tokens)

        # 1.27: the Discord section. The demo has no Discord bot (and often no way out to
        # Discord), so its settings come from canned data: a bot connected to one Discord server.
        def discord_settings():
            canned = {"enabled": True, "has_token": True, "token_hint": "x7Qa", "servers": ["*"],
                      "guilds": ["111111111111111111"], "roles": ["333333333333333333"], "updated": None,
                      "updated_by": "steve", "invite": "https://discord.com/oauth2/authorize?client_id=999999999999999999"
                                                       "&scope=bot%20applications.commands&permissions=0",
                      "status": {"state": "online", "error": None, "user": "Redstone Bot", "app_id": "999999999999999999",
                                 "since": None, "guilds": [
                                     {"id": "111111111111111111", "name": "Basement Crew",
                                      "roles": [{"id": "333333333333333333", "name": "Players"},
                                                {"id": "444444444444444444", "name": "Moderators"}]}]}}
            route = "**/api/settings/discord"
            page.route(route, lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(canned)))
            try:
                page.evaluate("ServerApp.openPanelSettings('discord')")
                page.wait_for_selector("#set-discord #discord-token", timeout=20000)
                page.evaluate("document.querySelector('#set-discord details').open = false")
                page.evaluate("document.getElementById('set-section-discord').scrollIntoView({block: 'start'})")
                page.wait_for_timeout(500)
                shot("discord-settings", element="#set-discord")
                self.close_modals()
            finally:
                page.unroute(route)
        step("discord", discord_settings)

        # 1.32: Discord access and the server list in Discord, also from canned data: the same
        # bot, with Member, an Ages 10-16 group and a role per server.
        def discord_list():
            R = {"member": "333333333333333333", "kids": "333333333333333334", "java": "333333333333333336",
                 "bedrock": "333333333333333337", "mods": "444444444444444444"}
            roles = [{"id": R["member"], "name": "Member"}, {"id": R["kids"], "name": "Ages 10-16"},
                     {"id": R["java"], "name": "minecraft-java"}, {"id": R["bedrock"], "name": "minecraft-bedrock"},
                     {"id": R["mods"], "name": "Moderators"}]
            bot = {"enabled": True, "has_token": True, "token_hint": "x7Qa", "servers": ["*"],
                   "guilds": ["111111111111111111"], "roles": [], "updated": None, "updated_by": "steve",
                   "invite": "https://discord.com/oauth2/authorize?client_id=999999999999999999",
                   "status": {"state": "online", "error": None, "user": "Redstone Bot", "app_id": "999999999999999999",
                              "since": None, "guilds": [{"id": "111111111111111111", "name": "Basement Crew", "roles": roles}]}}
            known = [{"key": "minecraft-java", "name": "minecraft-java", "where": "", "edition": "Java",
                      "roles": [R["java"], R["kids"], R["member"]], "invite": "mcJava7Q", "category": "Ages 10-16"},
                     {"key": "minecraft-bedrock", "name": "minecraft-bedrock", "where": "", "edition": "Bedrock",
                      "roles": [R["bedrock"], R["member"]], "invite": "clubMemb", "category": "Minecraft servers"}]
            access = {"enabled": True, "member_role": R["member"], "member_all": False,
                      "groups": [{"id": "ages-10-16", "name": "Ages 10-16", "role": R["kids"], "servers": ["minecraft-java"]}],
                      "servers": {"minecraft-java": {"role": R["java"], "member": True, "listed": True, "approval": False},
                                  "minecraft-bedrock": {"role": R["bedrock"], "member": True, "listed": True, "approval": False}},
                      "invites": {R["java"]: "mcJava7Q", R["member"]: "clubMemb"}, "updated": None, "updated_by": "steve",
                      "guild_used": "111111111111111111", "servers_known": known, "roles": roles, "bot_on": True,
                      "bot_invite": bot["invite"], "role_problems": []}
            # 1.36: invite links, Applicants and one member waiting for a moderator (texts as describe() words them, 1.38.8)
            def link(lid, name, kind, label, text, code, **more):
                return {"id": lid, "name": name, "type": kind, "type_label": label, "text": text, "code": code,
                        "url": "https://discord.gg/" + code, "uses": 0, "gone": False, "give": [], "pages": [],
                        "questions": [], **more}
            R2 = {"applicant": "333333333333333338"}
            access["roles"] = roles + [{"id": R2["applicant"], "name": "Applicant"}]
            access["channels"] = [{"id": "555555555555555553", "name": "mods"},
                                  {"id": "555555555555555554", "name": "welcome"}]
            access["invite_links"] = {
                "active": True,
                "links": [
                    link("a1", "Member invite", "auto", "Auto member", "gives Member right away", "fr1ends", give=[R["member"]]),
                    link("a2", "minecraft-java invite", "auto", "Auto member", "gives minecraft-java right away", "mcJava7Q",
                         give=[R["java"]]),
                    link("b1", "Reddit", "approve", "Approve by hand",
                         "3 questions, Applicant until a moderator approves, then Member, opens #welcome, accounts 30+ days old",
                         "reddit7", uses=9, questions=[{}, {}, {}]),
                    link("b2", "Onboarding invite", "onboard", "Onboarding + approve",
                         "Discord's Onboarding, Applicant until a moderator approves, then Member", "onb0ard"),
                    link("c1", "Old general invite", "join", "Join only", "no role: just joins the Discord", "general")],
                "waiting": [{"id": "666666666666666661", "name": "creeperfan", "state": "waiting", "link": "Reddit",
                             "age_days": 412, "answered_on": "Discord",
                             "answers": [{"q": "Your Minecraft name?", "a": "CreeperFan22"},
                                         {"q": "How did you find us?", "a": "r/mcservers"},
                                         {"q": "Tell us a little about you",
                                          "a": "I build redstone farms and like quiet survival."}]}],
                "people": [], "applicant_role": R2["applicant"], "approve_give": [R["member"]],
                "approve_take": [], "approvers": [R["mods"]], "mod_channel": "555555555555555553",
                "apply_channel": "555555555555555554", "apply_message": True, "unplaced": "approve",
                "other_link": "", "kick_after_days": 14, "answers_days": 90, "talk": True, "templates": {},
                "custom_templates": [],
                "placeholders": ["name", "sender", "server", "edition", "version", "address", "join_page",
                                 "invite", "next_steps", "community"]}
            listing = {"enabled": True, "where": "make", "channel": "", "picked": {}, "show_address": True,
                       "show_players": True, "show_start": True, "warning": None, "last_sync": time.time() - 40,
                       "updated": None, "updated_by": "steve", "guild_used": "111111111111111111",
                       "plan": [{"key": "server:minecraft-bedrock", "name": "minecraft-bedrock", "category": "Minecraft servers",
                                 "roles": [R["bedrock"], R["member"]], "role_names": ["minecraft-bedrock", "Member"],
                                 "channel": "1", "servers": ["minecraft-bedrock"]},
                                {"key": "server:minecraft-java", "name": "minecraft-java", "category": "Ages 10-16",
                                 "roles": [R["java"], R["kids"], R["member"]], "role_names": ["minecraft-java", "Ages 10-16", "Member"],
                                 "channel": "2", "servers": ["minecraft-java"]}],
                       "skipped": [], "bot_on": True, "bot": {"state": "online"}, "bot_invite": bot["invite"],
                       "channels": [{"id": "555555555555555551", "name": "general"}, {"id": "555555555555555552", "name": "rules"}]}
            canned = {"**/api/settings/discord": bot, "**/api/settings/discord-access": access,
                      "**/api/settings/discord-list": listing}
            # one-argument handlers: Playwright passes (route, request) to a two-argument one
            def answer(body):
                return lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(body))
            for route, body in canned.items():
                page.route(route, answer(body))
            try:
                for sec in ("discord-access", "discord-list"):
                    page.evaluate(f"ServerApp.openPanelSettings('{sec}')")
                    page.wait_for_selector(f"#set-section-{sec}", timeout=20000)
                    page.wait_for_timeout(1500)
                    # the settings' sticky search and tabs would cover the top of a tall card
                    page.evaluate("document.querySelectorAll('body *').forEach(e => { if (getComputedStyle(e)"
                                  ".position === 'sticky') e.style.position = 'static' })")
                    page.evaluate(f"document.getElementById('set-section-{sec}').scrollIntoView({{block: 'start'}})")
                    page.wait_for_timeout(500)
                    if sec == "discord-access":
                        # the whole card, so its heading and ? Help show; it is taller than the
                        # screen, where a plain element shot is cut off and shows the console dock
                        self.tall_shot(sec, f"#set-section-{sec}")
                    else:
                        shot(sec, element=f"#set-{sec}")
                    self.close_modals()
            finally:
                for route in canned:
                    page.unroute(route)
        step("discord list", discord_list)

        # 1.34: Minecraft chat in Discord, from canned data like the cards above: Every server
        # one way, one Java server both ways in the server list's own channel, one Bedrock server
        # with chat in a channel of its own.
        def discord_chat():
            bot = {"enabled": True, "has_token": True, "token_hint": "x7Qa", "servers": ["*"],
                   "guilds": ["111111111111111111"], "roles": [], "updated": None, "updated_by": "steve",
                   "invite": "https://discord.com/oauth2/authorize?client_id=999999999999999999",
                   "status": {"state": "online", "error": None, "user": "Redstone Bot", "app_id": "999999999999999999",
                              "since": None, "guilds": [{"id": "111111111111111111", "name": "Basement Crew", "roles": []}]}}
            row = lambda mode, **k: dict({"mode": mode, "channel": "", "joins": True, "power": True, "linked": False,
                                          "separate": False}, **k)
            servers = [
                {"key": "survival", "name": "survival", "where": "Survival Box", "edition": "Java", "own": True,
                 "row": row("both", linked=True), "channel": "1", "made_name": "survival-box-minecraft-survival",
                 "in_list": True, "roles": ["3"], "role_names": ["Players"]},
                {"key": "bedrock-family", "name": "bedrock-family", "where": "Survival Box", "edition": "Bedrock",
                 "own": True, "row": row("both", separate=True), "channel": "2",
                 "made_name": "survival-box-minecraft-bedrock-family-chat", "in_list": False, "roles": ["3"],
                 "role_names": ["Players"]},
                {"key": "creative-lab", "name": "creative-lab", "where": "Creative Lab", "edition": "Java", "own": False,
                 "row": row("out"), "channel": "", "made_name": "", "in_list": False, "roles": [], "role_names": []}]
            canned = {"enabled": True, "every": row("out"), "servers": servers, "warning": None,
                      "content_intent": "on", "bot_on": True, "bot": {"state": "online"},
                      "bot_invite": bot["invite"], "channels": [{"id": "555555555555555551", "name": "general"}],
                      "updated": None, "updated_by": "steve"}
            routes = {"**/api/settings/discord": bot, "**/api/settings/discord-chat": canned}
            def answer(body):
                return lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(body))
            for route, body in routes.items():
                page.route(route, answer(body))
            try:
                page.evaluate("ServerApp.openPanelSettings('discord-chat')")
                page.wait_for_selector("#set-section-discord-chat", timeout=20000)
                page.wait_for_timeout(1500)
                page.evaluate("document.querySelectorAll('body *').forEach(e => { if (getComputedStyle(e)"
                              ".position === 'sticky') e.style.position = 'static' })")
                page.evaluate("document.getElementById('set-section-discord-chat').scrollIntoView({block: 'start'})")
                page.wait_for_timeout(500)
                shot("discord-chat", element="#set-discord-chat")
                self.close_modals()
            finally:
                for route in routes:
                    page.unroute(route)
        step("discord chat", discord_chat)

        # 1.35: Commands from Discord, from canned data: Every server with commands on, one server
        # with its own list for an event, and a Moderators role row.
        def discord_commands():
            bot = {"enabled": True, "has_token": True, "token_hint": "x7Qa", "servers": ["*"],
                   "guilds": ["111111111111111111"], "roles": [], "updated": None, "updated_by": "steve",
                   "invite": "https://discord.com/oauth2/authorize?client_id=999999999999999999",
                   "status": {"state": "online", "error": None, "user": "Redstone Bot", "app_id": "999999999999999999",
                              "since": None, "guilds": [{"id": "111111111111111111", "name": "Basement Crew",
                                                         "roles": [{"id": "333333333333333333", "name": "Moderators"}]}]}}
            row = lambda **k: dict({"enabled": True, "commands": ["gamerule", "difficulty", "time", "weather", "gamemode",
                                                                  "kick", "whitelist"],
                                    "gamerules": [], "gamemodes": ["survival", "adventure"], "allow_op": False}, **k)
            servers = [
                {"key": "survival", "name": "survival", "where": "Survival Box", "edition": "Java", "own": False,
                 "row": row()},
                {"key": "creative-lab", "name": "creative-lab", "where": "Creative Lab", "edition": "Java", "own": True,
                 "row": row(gamerules=["keepInventory", "mobGriefing"],
                            gamemodes=["survival", "adventure", "creative"])}]
            canned = {"every": row(), "servers": servers,
                      "roles": [{"role": "333333333333333333", "servers": ["*"], "groups": ["world", "players"],
                                 "creative": False}],
                      "audit_channel": "555555555555555552",
                      "commands": ["gamerule", "difficulty", "time", "weather", "gamemode", "kick", "whitelist", "op", "deop"],
                      "groups": {"gamerule": "world", "difficulty": "world", "time": "world", "weather": "world",
                                 "gamemode": "players", "kick": "players", "whitelist": "players", "op": "ops",
                                 "deop": "ops"},
                      "gamemodes": ["survival", "creative", "adventure", "spectator"], "updated": None,
                      "updated_by": "steve", "guild_used": "111111111111111111", "bot_on": True,
                      "bot": bot["status"], "discord_roles": bot["status"]["guilds"][0]["roles"],
                      "channels": [{"id": "555555555555555551", "name": "general"},
                                   {"id": "555555555555555552", "name": "mod-log"}]}
            routes = {"**/api/settings/discord": bot, "**/api/settings/discord-commands": canned}
            def answer(body):
                return lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(body))
            for route, body in routes.items():
                page.route(route, answer(body))
            page.set_viewport_size({"width": 1440, "height": 1300})     # the card is taller than the screen
            try:
                page.evaluate("ServerApp.openPanelSettings('discord-commands')")
                page.wait_for_selector("#set-section-discord-commands", timeout=20000)
                page.wait_for_timeout(1500)
                page.evaluate("document.querySelectorAll('body *').forEach(e => { if (getComputedStyle(e)"
                              ".position === 'sticky') e.style.position = 'static' })")
                page.evaluate("document.getElementById('set-section-discord-commands').scrollIntoView({block: 'start'})")
                page.wait_for_timeout(500)
                shot("discord-commands", element="#set-discord-commands")
                self.close_modals()
            finally:
                page.set_viewport_size({"width": 1440, "height": 900})
                for route in routes:
                    page.unroute(route)
        step("discord commands", discord_commands)

        # 1.29: the Cloudflare Tunnel card and Server names, on Internet & players. The demo has
        # no Cloudflare account (or tunnel), so both come from the panel's own answer with a
        # tunnel the panel set up laid over it: example.org names, and Creative Lab's dashboard
        # through the master's tunnel.
        def cloudflare():
            t = self.ctx.request.get(BASE + "/api/settings/tunnel").json()
            nodes = t.get("nodes") or []
            node_hosts = {nodes[0]["id"]: "creative.example.org"} if nodes else {}
            rules = [{"hostname": "play.example.org", "path": "^/(join(/.*)?)?$", "service": "https://localhost:8444"},
                     {"hostname": "panel.example.org", "service": "https://localhost:8443"}] +                     [{"hostname": h, "service": next(n["url"] for n in nodes if n["id"] == i)} for i, h in node_hosts.items()]
            at = int(time.time()) - 3600
            t.update(has_token=True, token_hint="Qx7a", zone_id="z1", zone="example.org",
                     zones=[{"id": "z1", "name": "example.org"}], panel_host="panel.example.org",
                     join_host="play.example.org", panel_public=True, where="here", node_hosts=node_hosts,
                     access=False, access_emails=[], can_setup=False, preview=None,
                     found={"installed": True, "service": "cloudflared.service", "running": True, "mode": "remote",
                            "account": "a1", "tunnel_id": "7ba202b6-f1b2-4300-9c5e-0d77dbf5ef98", "config": "",
                            "program": "/usr/bin/cloudflared", "error": ""}, mode="remote",
                     made={"tunnel": "7ba202b6-f1b2-4300-9c5e-0d77dbf5ef98", "name": "redstonepanel-survival-box",
                           "service": "cloudflared.service", "at": at, "by": "steve", "program": True},
                     applied={"mode": "remote", "tunnel": "7ba202b6-f1b2-4300-9c5e-0d77dbf5ef98", "rules": rules,
                              "nodes": node_hosts, "at": at, "by": "steve", "panel_url": "https://panel.example.org",
                              "join_url": "https://play.example.org"},
                     last={"ok": True, "at": at, "done": ["Routes updated in Cloudflare.", "DNS names in place."], "commands": []})
            n = self.ctx.request.get(BASE + "/api/settings/server-names").json()
            # 1.29.1: the machine's host name (the demo's node shares the master's address), and one
            # optional name for a single server
            main_host = "minecraft.example.org"
            servers = n.get("servers") or []
            for s in servers:
                port = str(s.get("port") or "")
                named = s.get("edition") == "Java" and not s.get("member_name") and port != "25565"
                host = "survival.example.org" if named else ""
                s.update(host=host, label=host.split(".")[0] if host else "", live=bool(host), error="",
                         srv=named, via=main_host, via_live=True)
                if named:
                    s["players"] = {"java": host, "bedrock": None}
                elif s.get("edition") == "Java":
                    s["players"] = {"java": main_host if port == "25565" else f"{main_host}:{port}", "bedrock": None}
                else:
                    s["players"] = {"java": None, "bedrock": {"host": main_host, "port": port}}
            hosts = n.get("hosts") or []
            for h in hosts:
                if h.get("member") == "local":
                    h.update(name=main_host, label="minecraft", status="made", error="", points_at="203.0.113.24")
                else:
                    h.update(mode="auto", found_ip="203.0.113.24", found_at=at, found_error="", own_address=False,
                             address="203.0.113.24", status="", error="")
            n.update(ready=True, zone="example.org", ip_mode="auto", current_ip="203.0.113.24", ip_at=at, ip_error="",
                     last={"ok": True, "at": at})
            routes = (("**/api/settings/tunnel", t), ("**/api/settings/server-names", n))
            def answer(body):                    # Playwright passes (route, request) to a two-argument handler
                return lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(body))                     if r.request.method == "GET" else r.continue_()
            for url, body in routes:
                page.route(url, answer(body))
            try:
                page.evaluate("ServerApp.openPanelSettings('tunnel')")
                page.wait_for_selector("#set-tunnel #tunnel-token", timeout=20000)
                page.wait_for_timeout(800)
                self.tall_shot("cloudflare-tunnel", "#set-section-tunnel")
                page.evaluate("ServerApp.settingsGo('server-names')")
                page.wait_for_selector("#set-server-names [data-host-name]", timeout=20000)
                page.evaluate("document.querySelector('#set-server-names details').open = true")  # what players type
                page.wait_for_timeout(800)
                self.tall_shot("server-names", "#set-section-server-names")
                self.close_modals()
            finally:
                for url, _ in routes:
                    page.unroute(url)
                self.close_modals()
        step("cloudflare", cloudflare)

        # 1.26: the Sleep Mode card, turned on for the shot and off again (on, it would stop the
        # demo's Paper server once it had sat empty for that long)
        def sleep_mode():
            self.ctx.request.put(BASE + "/api/servers/minecraft-java/sleep", data={"enabled": True, "minutes": 30})
            try:
                self.open_server("minecraft-java", tab="maintenance")
                page.wait_for_selector("#sleep-card:not(.hidden) #sleep-enabled:checked", timeout=15000)
                page.evaluate("document.getElementById('sleep-card').scrollIntoView({block: 'center'})")
                page.wait_for_timeout(500)
                shot("sleep-mode", element="#sleep-card")
            finally:
                self.ctx.request.put(BASE + "/api/servers/minecraft-java/sleep", data={"enabled": False})
        step("sleep mode", sleep_mode)

        # 1.16.11: off-site copies of the Paper server's backups on the SSH storage
        def offsite():
            self.open_server("minecraft-java", tab="backups")
            page.wait_for_selector("#offsite-box:has-text('Copy to')", timeout=20000)
            page.evaluate("document.getElementById('offsite-box').scrollIntoView({block: 'start'})")
            shot("offsite-copies")
        step("offsite copies", offsite)

        def find_panels():                               # 1.16.13: Settings > Cluster > Add a node
            page.evaluate("ServerApp.openPanelSettings('cluster')")
            page.wait_for_timeout(3500)
            page.click("#cl-find")
            page.wait_for_selector("#cl-found :text('Searched')", timeout=60000)
            page.locator("#cl-find").scroll_into_view_if_needed()
            shot("cluster-find", element="div.p-3:has(#cl-find)")
            self.close_modals()
        step("find panels", find_panels)

        # 1.38.2: the panel's own dialogs, from the real Restore and New folder buttons
        def dialogs():
            self.open_server("minecraft-java", tab="backups")
            page.locator("button[title='Restore this world']").first.click()
            page.wait_for_selector(".rp-dlg")
            shot("dialog-confirm")
            page.keyboard.press("Escape")
            self.open_server("minecraft-java", tab="files")
            page.evaluate("void ServerApp.newFolder()")
            page.wait_for_selector(".rp-dlg-input")
            page.fill(".rp-dlg-input", "datapacks")
            shot("dialog-prompt")
            page.keyboard.press("Escape")
        step("dialogs", dialogs)

        # 1.38.2: Panel Settings > Advanced's Activity card, and the list it opens
        def activity():
            page.evaluate("ServerApp.openPanelSettings()")
            page.wait_for_timeout(3000)
            page.evaluate("ServerApp.settingsGo('activity')")
            page.evaluate("document.getElementById('settings-content').scrollBy(0, -110)")
            page.wait_for_timeout(800)
            shot("activity-card")
            self.close_modals()
            page.evaluate("void ServerApp.openActivity()")
            page.wait_for_selector("#act-table", timeout=20000)
            shot("activity", element="#modal-content")
            self.close_modals()
        step("activity", activity)

        # 1.38.3: Find a server filters the sidebar's list
        def sidebar_find():
            page.evaluate("ServerApp.showDashboard()")
            page.wait_for_timeout(2500)
            page.fill("#server-search", "bed")
            page.wait_for_timeout(500)
            shot("sidebar-find")
            page.fill("#server-search", "")
        step("sidebar find", sidebar_find)

        # 1.38.4: Update now's progress note, once its box is hidden (nothing is updated)
        def update_note():
            page.evaluate("ServerApp.showDashboard()")
            page.wait_for_timeout(2500)
            page.evaluate("ServerApp.panelUpdateBox('self', 'Updating to 1.38.5…', [], false, {open: false})")
            try:
                shot("update-progress")
            finally:
                page.evaluate("ServerApp.dismissPanelUpdate('self')")
        step("update note", update_note)

        # Remove RedstonePanel (1.23): only opened and filled in, nothing is carried out
        def remove_panel():
            page.evaluate("ServerApp.showDashboard()")
            page.wait_for_timeout(2500)
            page.evaluate("void ServerApp.openUninstall()")
            page.wait_for_selector("select[data-uninstall]", timeout=20000)
            page.wait_for_timeout(800)
            shot("remove-panel")
            page.locator("select[data-uninstall]").first.select_option("delete")
            page.locator("button:has-text('Uninstall now')").scroll_into_view_if_needed()
            shot("remove-panel-steps")
            self.close_modals()
        step("remove panel", remove_panel)

        def phone_qr():
            page.evaluate("ServerApp.openPhoneQr()")
            page.wait_for_timeout(1500)
            shot("phone-qr", element="#modal-content")
            self.close_modals()
        step("phone qr", phone_qr)

    # Phone-sized pictures for the manual (1.16.10), from a 390x844 Shooter
    def phone(self):
        page, step, shot = self.page, self.step, self.shot
        self.sign_in(picture=False)
        step("phone dashboard", lambda: shot("phone-dashboard"))

        def menu():                                      # the whole menu: logo, every server, account buttons
            page.evaluate("ServerApp.openNav()")
            size = page.viewport_size
            extra = page.evaluate("""() => [document.getElementById('sidebar'),
                    ...document.querySelectorAll('#sidebar *')]
                .reduce((n, el) => n + Math.max(0, el.scrollHeight - el.clientHeight), 0)""")
            page.set_viewport_size({"width": size["width"], "height": size["height"] + extra})
            try:
                shot("phone-menu")
            finally:
                page.set_viewport_size(size)
            page.evaluate("ServerApp.closeNav()")
        step("phone menu", menu)

        def server():
            self.open_server("minecraft-java")
            shot("phone-server")
            self.tall_shot("phone-performance", "#overview-perf")
            for tab in ("backups", "chat"):
                page.evaluate(f"ServerApp.switchTab('{tab}')")
                page.wait_for_timeout(2500)
                shot(f"phone-{tab}")
        step("phone server", server)

        def ports():
            page.evaluate("ServerApp.openPorts()")
            page.wait_for_selector("text=Forward these", timeout=30000)
            page.wait_for_timeout(1500)                  # the forwards for the master and the node
            self.tall_shot("phone-port-forwarding", "div:has(> div > h3:text-is('Forward these'))")
        step("phone port forwarding", ports)

        def terminal():
            page.goto(BASE + "/static/index.html")
            page.wait_for_timeout(4000)
            self.terminal(["df -h /opt", "ls /opt"])
            shot("phone-terminal")
            self.close_terminal()
        step("phone terminal", terminal)

        def join_page():                             # turned on by the desktop's "join pages" step
            public = self.ctx.new_page()
            try:
                public.goto(JOIN_BASE + "/join/survival")
                public.wait_for_selector("text=How to join", timeout=30000)
                public.locator(".mapcard").scroll_into_view_if_needed()   # the map (1.30) loads in view
                public.wait_for_timeout(15000)
                public.evaluate("window.scrollTo(0, 0)")
                # 1.32.1: a full-page shot grows the page past the phone's screen, and the map drew
                # only the rows it had in view, leaving a strip at its edge: show the whole page
                # first and give the map time to draw all of it
                size = public.viewport_size
                tall = public.evaluate("document.documentElement.scrollHeight")
                public.set_viewport_size({"width": size["width"], "height": max(size["height"], tall)})
                public.wait_for_timeout(8000)
                public.screenshot(path=f"{self.out}/phone-join-page.png", full_page=True)
                public.set_viewport_size(size)
                taken.append(f"{self.theme}/phone-join-page")
            finally:
                public.close()
        step("phone join page", join_page)

    def move(self, server):
        """Moves a server to the other panel from the cluster page, pictures the finished move,
        then deletes the old copy (so the next move can keep the server's name)."""
        page = self.page

        def run():
            page.goto(BASE + "/static/index.html")
            page.wait_for_timeout(4000)
            page.evaluate("ServerApp.openCluster()")
            page.wait_for_timeout(3500)
            page.evaluate("""(server) => {
                const n = ServerApp.clusterData.nodes.find(n => (n.servers || []).some(s => s.name === server));
                ServerApp.openMoveDialog('move', n.id, server);
            }""", server)
            page.wait_for_timeout(800)
            page.check("#move-precopy")
            page.click("#move-go")
            page.wait_for_selector("text=Delete the old copy", timeout=180000)
            self.shot("cluster-moved")
            page.locator("button", has_text="Delete the old copy").click()
            page.locator(".rp-dlg-ok").click()
            page.wait_for_selector("button:has-text('Deleted')", timeout=60000)
            page.evaluate("ServerApp.closeModal()")
        self.step("cluster-moved", run)


with sync_playwright() as p:
    browser = p.chromium.launch(**({"executable_path": os.environ["CHROMIUM"]} if os.environ.get("CHROMIUM") else {}))
    browser_shooters = []
    for theme in THEMES:
        s = Shooter(browser, theme)
        s.everything()
        browser_shooters.append(s)
        phone = Shooter(browser, theme, phone=True)
        phone.phone()
        phone.ctx.close()
    # Last: a real move in each theme, to the node and back, so the demo ends as it began
    for s in browser_shooters:
        if not ONLY:
            s.move("minecraft-bedrock")
    if len(browser_shooters) % 2 and not ONLY:
        failed.append("the Bedrock server was left on the node: run with an even number of themes")
    browser.close()

print("taken:", ", ".join(taken))
if skipped:
    print("skipped:\n  " + "\n  ".join(skipped))
if failed:
    print("failed:\n  " + "\n  ".join(failed))
sys.exit(1 if failed else 0)
