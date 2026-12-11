"""The Community page's HTML (1.38). Settings and announcements: core/community.py; the route:
core/joinsite.py. Everything an admin typed goes through html.escape; the page loads only the join
site's own files (CSP: no inline style or script)."""
import html
from urllib.parse import quote

from core import community
from core import joinpage

WEBSITE = "https://redstonepanel.cielocloud.org"


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _paragraphs(text):
    return "".join(f"<p>{e(p)}</p>" for p in text.split("\n\n") if p.strip()) if text else ""


def _status(site, view):
    cls, label = site.STATES.get(view["status"], site.STATES["offline"])
    return f'<span class="pill status {cls}">{e(label)}</span>'


def _server_card(site, view, addresses):
    tab = ' target="_blank" rel="noopener"' if newtab() else ""
    bits = " · ".join(x for x in (view["edition"], view["loader"] if view["needs"] == "mods" else "",
                                  view["minecraft"]) if x)
    pl = view.get("players")
    count = f'<span class="muted count">{e(pl["online"])}/{e(pl["max"])} online</span>' if pl and pl.get("max") else '<span class="muted count"></span>'
    rows = ""
    if addresses:
        a = view["address"]
        if a.get("java"):
            rows += site._copy_row("Java address", a["java"], "the Java address")
        b = a.get("bedrock")
        if b:
            rows += site._copy_row("Bedrock address", b["host"], "the Bedrock address")
            rows += site._copy_row("Bedrock port", b["port"], "the Bedrock port")
    return (f'<article class="server" data-path="{e(view["path"])}" data-edition="{e(view["edition"].lower())}" '
            f'data-title="{e(view["title"].lower())}"><header><div><h3>{e(view["title"])}</h3>'
            f'<span class="muted">{e(bits)}</span></div>{_status(site, view)}</header>{count}'
            f'<div class="addr">{rows}</div>'
            f'<p class="act"><a class="btn" href="/join/{e(quote(view["path"], safe=""))}"{tab}>How to join</a></p></article>')


def pick_views(site, cfg):
    """The servers the page shows: join pages that are on, listed, and open to anyone."""
    want = set(cfg["servers"])
    views = []
    for key, page in joinpage.listed():
        if page.get("access", "anyone") != "anyone" or (want and key not in want):
            continue
        try:
            views.append(site._view(key, page))
        except joinpage.JoinError:
            continue
    return views


def nav(site):
    """1.38.3: what the header menu links to, from the panel's own configuration: the list of join
    pages when it is on, and every join page that is on and listed (an unlisted one stays unlisted)."""
    from core import settings as panel_settings
    pages = []
    for key, page in joinpage.listed():
        try:
            pages.append({"title": site._view(key, page)["title"], "path": "/join/" + quote(joinpage.path_of(page), safe="")})
        except joinpage.JoinError:
            continue
    return {"join_index": bool(panel_settings.load().get("join_index")), "pages": pages}


LOGO = ('<svg class="logo" viewBox="0 0 32 32" width="28" height="28" aria-hidden="true"><rect x="3" y="3" width="26" '
        'height="26" rx="6" fill="currentColor" opacity=".18"/><rect x="9" y="9" width="14" height="14" rx="3" '
        'fill="currentColor"/><rect x="13" y="13" width="6" height="6" rx="1.5" fill="#fff" opacity=".85"/></svg>')


def _brand(cfg, name, href="{e(href)}"):
    """The header's left side: the redstone mark, the admin's own logo, or the name as styled text."""
    mode = cfg["logo_mode"]
    got = community.logo() if mode == "image" else None
    if mode == "image" and got:
        mark = f'<img class="logo-img" src="/join/_community/logo?v={e(got[3])}" alt="" height="32">'
        return (f'<a class="brand" href="{e(href)}">{mark}<span>{e(name)}</span></a>' if cfg["logo_show_name"]
                else f'<a class="brand" href="{e(href)}">{mark}<span class="sr">{e(name)}</span></a>')
    if mode == "text":
        return f'<a class="brand brand-text" href="{e(href)}"><span>{e(name)}</span></a>'
    return f'<a class="brand" href="{e(href)}">{LOGO}<span>{e(name)}</span></a>'


def _topbar(cfg, name, url, menu, has, href="#top", before="", blank=False):
    items = before
    if menu["pages"]:
        tab = ' target="_blank" rel="noopener"' if blank else ""
        links = "".join(f'<a href="{e(p["path"])}"{tab}>{e(p["title"])}</a>' for p in menu["pages"])
        items += f'<details class="dd"><summary>Server join pages</summary><div class="dd-list">{links}</div></details>'
    if menu["join_index"]:
        items += '<a href="/join">All join pages</a>'
    for anchor, label in has:
        items += f'<a href="#{anchor}">{e(label)}</a>'
    if url:
        items += f'<a class="btn primary small-btn" href="{e(url)}" rel="noopener noreferrer">Discord</a>'
    return (f'<header class="topbar"><div class="bar">{_brand(cfg, name, href)}'
            f'<button type="button" class="menu-btn" aria-expanded="false" aria-controls="menu" aria-label="Menu">&#9776;</button>'
            f'<nav id="menu">{items}<button type="button" class="theme-btn" aria-label="Colours: Auto" title="Colours: Auto, Light or Dark">Auto</button></nav></div></header>')


def newtab():
    """Setting: do links to a server's join page open in a new tab (default yes)."""
    try:
        from core import settings as panel_settings
        return bool(panel_settings.load().get("join_newtab", True))
    except Exception:
        return True


def site_header(site):
    """1.38.4: the Community page's header over the join pages (the list and every page), so the
    menu is the same everywhere. It follows the Community page's logo, name, colours and Discord
    button while that page is on; when it is off, a plain header with the redstone mark and the
    list of join pages. Any failure gives no header: the page itself still works."""
    try:
        cfg = community.load()
        on = bool(cfg["enabled"])
        if not on:
            cfg = dict(community.DEFAULTS)
        name = (cfg["name"] if on else "") or ("Our Minecraft community" if on else "Minecraft servers")
        menu = nav(site)
        if not on and not menu["join_index"]:      # list off and no Community page: don't name servers the owner didn't list
            menu["pages"] = []
        before = '<a href="/join/_community">Community</a>' if on else ""
        url = discord_url(cfg) if on and cfg["show_discord"] else ""
        if not (on or menu["pages"] or menu["join_index"]):
            return ""
        href = "/join/_community" if on else ("/join" if menu["join_index"] else "#top")
        top = _topbar(cfg, name, url, menu, [], href, before, blank=newtab())
        return (f'<div class="community sitehead t-{e(cfg["template"])} a-{e(cfg["accent"])}">'
                f'<a class="skip" href="#main">Skip to the content</a>{top}</div>')
    except Exception:
        return ""


def discord_url(cfg):
    link = cfg.get("discord_link") or ""
    if link == "custom" or (not link and cfg["discord_url"]):
        return cfg["discord_url"]
    if link:                                         # an invite link from Discord access
        try:
            from core import discordinvites
            got = discordinvites.load()["links"].get(link)
            if got and not got.get("gone") and discordinvites.url(got):
                return discordinvites.url(got)
        except Exception:
            pass
    try:                                             # else the first join page's server button
        from core import discordinvites
        for key, page in joinpage.listed():
            for b in discordinvites.page_buttons(key, page, None).get("buttons") or []:
                if community.DISCORD_RE.match(str(b.get("url") or "")):
                    return b["url"]
    except Exception:
        pass
    return ""


def render(site, cfg, views, announcements):
    menu = nav(site)
    name = cfg["name"] or "Our Minecraft community"
    url = discord_url(cfg) if cfg["show_discord"] else ""
    discord = f'<a class="btn primary" href="{e(url)}" rel="noopener noreferrer">Join our Discord</a>' if url else ""
    servers_link = '<a class="btn" href="#servers">See the servers</a>' if cfg["show_servers"] and views else ""
    body = (f'<header class="hero"><h1>{e(name)}</h1>'
            + (f'<p class="tagline">{e(cfg["tagline"])}</p>' if cfg["tagline"] else "")
            + (f'<p class="buttons">{discord}{servers_link}</p>' if discord or servers_link else "")
            + "</header>")
    if cfg["welcome"]:
        body += f'<section class="card welcome">{_paragraphs(cfg["welcome"])}</section>'
    if cfg["show_steps"] and url:
        body += ('<section class="card"><h2>Get started</h2><ol>'
                 "<li>Join the Discord with the button above.</li>"
                 "<li>Link your Minecraft name there when the bot asks (or type <code>/minecraft</code>).</li>"
                 "<li>Wait for approval if the Discord says you need it; you are whitelisted automatically.</li>"
                 "<li>Pick a server below and add its address in Minecraft.</li></ol></section>")
    if cfg["show_servers"]:
        cards = "".join(_server_card(site, v, cfg["show_addresses"]) for v in views)
        filt = ('<div class="filters" hidden><input type="search" class="find" placeholder="Find a server" aria-label="Find a server">'
                '<button type="button" class="chip on" data-ed="">All</button><button type="button" class="chip" data-ed="java">Java</button>'
                '<button type="button" class="chip" data-ed="bedrock">Bedrock</button></div>') if len(views) > 3 else ""
        body += (f'<section id="servers" class="card"><h2>Servers</h2>{filt}'
                 + (f'<div class="servers l-{e(cfg["servers_layout"])}">{cards}</div>' if cards else "<p>No servers are shown yet.</p>")
                 + (f'<div class="connect"><h3>Ports and how to connect</h3>{_paragraphs(cfg["connect_note"])}</div>' if cfg["connect_note"] else "")
                 + "</section>")
    if cfg["show_announcements"] and announcements:
        rows = "".join(f'<li><p>{e(a["text"])}</p><span class="muted">{e(a["author"])}'
                       f'{" · " + e(a["at"]) if a["at"] else ""}</span></li>' for a in announcements)
        body += f'<section id="news" class="card"><h2>Announcements</h2><ul class="news">{rows}</ul></section>'
    if cfg["show_rules"] and cfg["rules"]:
        body += ('<section id="rules" class="card"><h2>Rules</h2><ol class="rules">'
                 + "".join(f"<li>{e(r)}</li>" for r in cfg["rules"]) + "</ol></section>")
    if cfg["show_faq"] and cfg["faq"]:
        body += ('<section id="faq" class="card"><h2>Questions</h2>'
                 + "".join(f'<details><summary>{e(q["q"])}</summary>{_paragraphs(q["a"])}</details>'
                           for q in cfg["faq"]) + "</section>")
    has = ([("servers", "Servers")] if cfg["show_servers"] and views else []) \
        + ([("news", "Announcements")] if cfg["show_announcements"] and announcements else []) \
        + ([("rules", "Rules")] if cfg["show_rules"] and cfg["rules"] else []) \
        + ([("faq", "Questions")] if cfg["show_faq"] and cfg["faq"] else [])
    top = _topbar(cfg, name, url, menu, has, blank=newtab())
    foot = (f'<footer>Community page by <a href="{WEBSITE}" rel="noopener noreferrer">RedstonePanel</a>, '
            'the free self-hosted Minecraft server panel.</footer>' if cfg["show_referral"] else "")
    v = quote(site._asset_version(), safe="")
    desc = e((cfg["tagline"] or cfg["welcome"] or f"{name}: servers, rules and how to join.")[:200].replace("\n", " "))
    icon = (f'<link rel="icon" href="/join/_community/logo?v={e(community.logo()[3])}">'
            if cfg["logo_mode"] == "image" and community.logo() else "")
    # link previews need an ABSOLUTE address for the picture: the uploaded logo on the join address
    base = ""
    try:
        base = (site.public_base() or "").rstrip("/") if cfg["logo_mode"] == "image" and community.logo() else ""
    except Exception:
        pass
    image = (f'<meta property="og:image" content="{e(base)}/join/_community/logo?v={e(community.logo()[3])}">'
             if base.startswith("https://") else "")
    meta = (f'<meta name="description" content="{desc}"><meta property="og:type" content="website">'
            f'<meta property="og:title" content="{e(name)}"><meta property="og:description" content="{desc}">'
            f'<meta name="twitter:card" content="summary">{icon}{image}')
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{e(name)}</title>{meta}"
            f"<link rel=\"stylesheet\" href=\"/join/assets/join.css?v={v}\">"
            f"<link rel=\"stylesheet\" href=\"/join/assets/community.css?v={v}\">"
            f"<script src=\"/join/assets/theme.js?v={v}\"></script>"
            f"<script src=\"/join/assets/join.js?v={v}\" defer></script>"
            f"<script src=\"/join/assets/community.js?v={v}\" defer></script></head>"
            f"<body id=\"top\" class=\"community t-{e(cfg['template'])} a-{e(cfg['accent'])}\"><a class=\"skip\" href=\"#main\">Skip to the content</a>{top}<main id=\"main\">{body}</main>{foot}</body></html>\n")


def summary(site, cfg, views, announcements=None, live=True, base=""):
    """1.38: the page as data, for a website of the admin's own. Only what the public page shows.
    live=False is the snapshot kept in a git repository: no status, no players, no announcements,
    so it changes only when the admin changes something (not each time a server stops)."""
    servers = []
    for v in views if cfg["show_servers"] else []:
        a = v["address"] if cfg["show_addresses"] else {}
        b = a.get("bedrock")
        row = {"title": v["title"], "edition": v["edition"], "loader": v["loader"] if v["needs"] == "mods" else "",
               "version": v["minecraft"], "java": a.get("java") or "",
               "bedrock": {"host": b["host"], "port": str(b["port"])} if b else None,
               "join_path": "/join/" + quote(v["path"], safe="")}
        if live:
            pl = v.get("players")
            row.update(status=v["status"], players=({"online": pl["online"], "max": pl["max"]}
                                                    if pl and pl.get("max") else None))
        servers.append(row)
    out = {"format": 1, "live": bool(live), "name": cfg["name"], "tagline": cfg["tagline"],
           "welcome": cfg["welcome"], "connect_note": cfg["connect_note"] if cfg["show_servers"] else "", "template": cfg["template"], "accent": cfg["accent"],
           "servers_layout": cfg["servers_layout"],
           "discord_url": discord_url(cfg) if cfg["show_discord"] else "", "show_steps": cfg["show_steps"],
           "servers": servers, "join_base": base,
           "rules": cfg["rules"] if cfg["show_rules"] else [], "faq": cfg["faq"] if cfg["show_faq"] else [],
           "referral": cfg["show_referral"]}
    out.update(nav(site))
    # where the live summary is: the site reads the saved copy first, learns this address from it
    # and then asks here, so a renamed community address only needs a change in the panel
    root = public_root(cfg, base)
    out["live_json"] = f"{root}/join/_community.json" if root else ""
    got = community.logo() if cfg["logo_mode"] == "image" else None
    out["logo_show_name"] = cfg["logo_show_name"]
    out["logo_mode"] = cfg["logo_mode"] if (cfg["logo_mode"] != "image" or got) else "default"
    if got:
        # live: the panel's own address (the image is served to any site); snapshot: the file the
        # panel commits next to community.json
        out["logo_url"] = (f"{base}/join/_community/logo?v={got[3]}" if base else "") if live else f"community-logo.{got[2]}"
    if live:
        out["announcements"] = list(announcements or []) if cfg["show_announcements"] else []
    return out


def public_root(cfg, base):
    """The Community page's public root (https://name, no slash), or "" when not known.

    The ONE address typed on the Community tab wins; else the Cloudflare name that is set now
    (an applied address can be left over from a name that was since changed or removed); else
    the join site's own address. The Community tab's links and the summary's live_json use it."""
    try:
        from core import cftunnel
        root = f"https://{cfg['address']}" if cfg.get("address") else ""
        if not root:
            host = (cftunnel.load().get("community_host") or "").strip()
            root = f"https://{host}" if host and cftunnel.community_url() else ""
        return root or (base or "").rstrip("/")
    except Exception:
        return (base or "").rstrip("/")
