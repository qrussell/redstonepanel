"""Browser smoke test: every page of a real panel, in Chromium, fails on any JavaScript error.

Signs in as an admin, then opens what a person opens: the dashboard, each sidebar page and
dialog (Panel Settings with every tab and card, Users, Cluster, Ports, Worlds, Public pages,
Templates, New server, Remove RedstonePanel, the phone QR code, Change password), and each
server's workspace with every tab. It does that on a desktop screen in the dark and the light
theme, and on a phone. It changes nothing (no Save, no confirm). A page error, a console error
or an API answer of 500 (not 502-504: a site outside couldn't be
reached) is a failure, with the page it happened on.

    python3 packaging/test/test-browser.py BASE USER PASSWORD
    (BASE like http://172.17.0.2:8080; packaging/test/test-browser.sh builds the panel for it)
Exit status 0 when nothing went wrong. Needs Python Playwright and its Chromium.
"""
import sys

from playwright.sync_api import sync_playwright

BASE, USER, PASSWORD = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
# What a page may print without anything being wrong: the browser's own notes about a request
# the panel answers with an expected error (a 401 before sign-in, a 404 for something not made).
# 502-504 are the panel saying Mojang, PaperMC, Modrinth... couldn't be reached, which it shows.
EXPECTED = tuple(f"Failed to load resource: the server responded with a status of {c}" for c in (401, 404, 409, 502, 503, 504))
OUTSIDE = (502, 503, 504)
DIALOGS = ("openPanelSettings", "openUsersModal", "openCluster", "openPorts", "openWorlds", "openJoin",
           "openTemplateManager", "openDeployModal", "openUninstall", "openPhoneQr", "openChangePasswordModal")
problems, visited = [], []


def run(browser, label, **ctx_args):
    theme = ctx_args.pop("theme", "dark")
    ctx = browser.new_context(**ctx_args)
    ctx.add_init_script(f"try {{ localStorage.setItem('rp_themeMode', '{theme}'); }} catch (e) {{}}")
    page = ctx.new_page()
    where = {"now": "sign-in"}

    def note(kind, text):
        if not any(text.startswith(e) for e in EXPECTED):
            problems.append(f"[{label}] {where['now']}: {kind}: {text[:400]}")

    page.on("pageerror", lambda e: note("page error", str(e)))
    page.on("console", lambda m: m.type == "error" and note("console error", m.text))
    page.on("response", lambda r: r.status >= 500 and r.status not in OUTSIDE and r.url.startswith(BASE)
            and note("server error", f"{r.status} {r.request.method} {r.url[len(BASE):]}"))

    def at(name, fn, settle=1500):
        where["now"] = name
        visited.append(f"{label}: {name}")
        try:
            fn()
            page.wait_for_timeout(settle)
        except Exception as e:      # noqa: BLE001 (a test: report and go on to the next page)
            problems.append(f"[{label}] {name}: could not open: {str(e).splitlines()[0][:300]}")

    def close():
        page.keyboard.press("Escape")
        page.evaluate("""() => document.querySelectorAll('#modal-overlay, #settings-overlay, .modal-overlay, [id$="-modal"], #template-workspace')
                         .forEach(e => e.classList.add('hidden'))""")
        page.wait_for_timeout(300)

    page.goto(BASE + "/static/login.html")
    page.wait_for_timeout(1000)
    r = ctx.request.post(BASE + "/api/auth/login", data={"username": USER, "password": PASSWORD})
    if not r.ok:
        sys.exit(f"sign-in failed: {r.status}")
    at("dashboard", lambda: page.goto(BASE + "/static/index.html"), settle=4000)

    for fn in DIALOGS:
        at(fn, lambda fn=fn: page.evaluate(f"() => ServerApp.{fn}()"), settle=2500)
        if fn == "openPanelSettings":
            tabs = page.evaluate("() => [...document.querySelectorAll('#settings-content .rp-set-tab')].map(t => t.id.replace('set-tab-', ''))")
            for tab in tabs:
                at(f"Panel Settings > {tab}", lambda tab=tab: page.evaluate(f"() => ServerApp.settingsTab('{tab}')"), settle=800)
                cards = page.evaluate(f"() => [...document.querySelectorAll('#set-panel-{tab} [id^=set-section-]')].map(c => c.id.replace('set-section-', ''))")
                for card in cards:
                    at(f"Panel Settings > {tab} > {card}",
                       lambda card=card: page.evaluate(f"() => ServerApp.settingsCardToggle('{card}', true)"), settle=600)
        close()

    servers = page.evaluate("() => (ServerApp.servers || []).map(s => [s.name, !!s.node])")
    if not servers:
        problems.append(f"[{label}] the dashboard lists no servers")
    for name, node in servers:
        at(f"{name}", lambda: page.evaluate("""([name, node]) => ServerApp.openWorkspace(
                ServerApp.servers.find(s => s.name === name && !!s.node === node))""", [name, node]), settle=2500)
        tabs = page.evaluate("() => [...document.querySelectorAll('[id^=tab-btn-]')].filter(b => b.offsetParent).map(b => b.id.replace('tab-btn-', ''))")
        for tab in tabs:
            at(f"{name} > {tab}", lambda tab=tab: page.click(f"#tab-btn-{tab}"), settle=2000)
        close()
    at("back to the dashboard", lambda: page.evaluate("() => ServerApp.showDashboard()"), settle=1500)
    ctx.close()


with sync_playwright() as p:
    browser = p.chromium.launch()
    run(browser, "desktop dark", viewport={"width": 1440, "height": 900}, theme="dark")
    run(browser, "desktop light", viewport={"width": 1440, "height": 900}, theme="light")
    run(browser, "phone", viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    browser.close()

print(f"Opened {len(visited)} pages, tabs and dialogs.")
for v in visited:
    print("  " + v)
if problems:
    print(f"\n{len(problems)} problem(s):")
    for x in problems:
        print("FAIL  " + x)
    sys.exit(1)
print("PASS  no JavaScript errors and no server errors")
