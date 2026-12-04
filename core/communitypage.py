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
    return f'<span class="pill {cls}">{e(label)}</span>'


def _server_card(site, view, addresses):
    bits = " · ".join(x for x in (view["edition"], view["loader"] if view["needs"] == "mods" else "",
                                  view["minecraft"]) if x)
    pl = view.get("players")
    count = f'<span class="muted count">{e(pl["online"])}/{e(pl["max"])} online</span>' if pl and pl.get("max") else ""
    rows = ""
    if addresses:
        a = view["address"]
        if a.get("java"):
            rows += site._copy_row("Java address", a["java"], "the Java address")
        b = a.get("bedrock")
        if b:
            rows += site._copy_row("Bedrock address", b["host"], "the Bedrock address")
            rows += site._copy_row("Bedrock port", b["port"], "the Bedrock port")
    return (f'<article class="server"><header><div><h3>{e(view["title"])}</h3>'
            f'<span class="muted">{e(bits)}</span></div>{_status(site, view)}</header>{count}'
            f'<div class="addr">{rows}</div>'
            f'<p class="act"><a class="btn" href="/join/{e(quote(view["path"], safe=""))}">How to join</a></p></article>')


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


def discord_url(cfg):
    if cfg["discord_url"]:
        return cfg["discord_url"]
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
        body += (f'<section id="servers" class="card"><h2>Servers</h2>'
                 + (f'<div class="servers l-{e(cfg["servers_layout"])}">{cards}</div>' if cards else "<p>No servers are shown yet.</p>")
                 + "</section>")
    if cfg["show_announcements"] and announcements:
        rows = "".join(f'<li><p>{e(a["text"])}</p><span class="muted">{e(a["author"])}'
                       f'{" · " + e(a["at"]) if a["at"] else ""}</span></li>' for a in announcements)
        body += f'<section class="card"><h2>Announcements</h2><ul class="news">{rows}</ul></section>'
    if cfg["show_rules"] and cfg["rules"]:
        body += ('<section class="card"><h2>Rules</h2><ol class="rules">'
                 + "".join(f"<li>{e(r)}</li>" for r in cfg["rules"]) + "</ol></section>")
    if cfg["show_faq"] and cfg["faq"]:
        body += ('<section class="card"><h2>Questions</h2>'
                 + "".join(f'<details><summary>{e(q["q"])}</summary>{_paragraphs(q["a"])}</details>'
                           for q in cfg["faq"]) + "</section>")
    foot = (f'<footer>Community page by <a href="{WEBSITE}" rel="noopener noreferrer">RedstonePanel</a>, '
            'the free self-hosted Minecraft server panel.</footer>' if cfg["show_referral"] else "")
    v = quote(site._asset_version(), safe="")
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{e(name)}</title>"
            f"<link rel=\"stylesheet\" href=\"/join/assets/join.css?v={v}\">"
            f"<link rel=\"stylesheet\" href=\"/join/assets/community.css?v={v}\">"
            f"<script src=\"/join/assets/join.js?v={v}\" defer></script></head>"
            f"<body class=\"community t-{e(cfg['template'])} a-{e(cfg['accent'])}\"><main>{body}</main>{foot}</body></html>\n")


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
           "welcome": cfg["welcome"], "template": cfg["template"], "accent": cfg["accent"],
           "servers_layout": cfg["servers_layout"],
           "discord_url": discord_url(cfg) if cfg["show_discord"] else "", "show_steps": cfg["show_steps"],
           "servers": servers, "join_base": base,
           "rules": cfg["rules"] if cfg["show_rules"] else [], "faq": cfg["faq"] if cfg["show_faq"] else [],
           "referral": cfg["show_referral"]}
    if live:
        out["announcements"] = list(announcements or []) if cfg["show_announcements"] else []
    return out
