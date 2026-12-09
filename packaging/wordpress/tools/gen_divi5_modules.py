#!/usr/bin/env python3
"""Writes the Divi 5 module metadata (module.json and the two defaults files) for each section of
the community page into redstonepanel-community/divi5/<section>/. Re-run after changing SECTIONS.

    python3 packaging/wordpress/tools/gen_divi5_modules.py

The metadata follows Divi 5's own module.json format (the shared "module" attribute carries
Divi's design options: background, border, spacing, sizing, animation ...); "options" holds this
plugin's switches. Standard library only.
"""
import json
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "redstonepanel-community", "divi5")

SECTIONS = {
    "header": ("Header", ["discord"]),
    "welcome": ("Welcome text", []),
    "discord": ("Discord button", []),
    "steps": ("Get started steps", ["heading"]),
    "servers": ("Servers", ["heading", "addresses", "copy", "status", "join", "connect", "layout", "servers", "limit"]),
    "announcements": ("Announcements", ["heading", "limit"]),
    "rules": ("Rules", ["heading"]),
    "faq": ("Questions", ["heading"]),
    "updated": ("Last updated line", []),
}
FIELDS = {
    "heading": ("Show the heading", "toggle", "on"),
    "discord": ("Show the Discord button", "toggle", "on"),
    "addresses": ("Show addresses", "toggle", "on"),
    "copy": ("Show Copy buttons", "toggle", "on"),
    "status": ("Show status and players", "toggle", "on"),
    "join": ('Show "How to join" buttons', "toggle", "on"),
    "connect": ('Show "Ports and how to connect"', "toggle", "on"),
    "layout": ("Layout", "select", "auto"),
    "servers": ("Only these servers (titles, comma separated)", "text", ""),
    "limit": ("Show at most (0 = all)", "range", "0"),
}
LAYOUTS = {"auto": "As set in the panel", "fit": "As many columns as fit", "grid-1": "1 column", "grid-2": "2 columns", "grid-3": "3 columns", "grid-4": "4 columns", "list": "List"}
DESC = {"layout": "How the server cards are arranged.", "servers": "Leave empty to show every server.", "limit": "0 shows all."}

DECORATION = ["animation", "attributes", "background", "border", "boxShadow", "conditions", "disabledOn", "filters",
              "interactions", "overflow", "order", "position", "scroll", "sizing", "spacing", "sticky", "transform",
              "transition", "zIndex"]


def field(name, prio):
    label, kind, default = FIELDS[name]
    comp = {"type": "field", "name": {"toggle": "divi/toggle", "select": "divi/select", "text": "divi/text", "range": "divi/text"}[kind]}
    if kind == "select":
        comp["props"] = {"options": {k: {"label": v} for k, v in LAYOUTS.items()}}
    return {
        "groupSlug": "contentOptions", "attrName": "options.innerContent", "subName": name, "label": label,
        "description": DESC.get(name, ""), "category": "basic_option",
        "features": {"hover": False, "sticky": False, "responsive": False, "preset": "content"},
        "render": True, "priority": prio, "component": comp,
    }


def metadata(section):
    label, uses = SECTIONS[section]
    items = {k: field(k, 10 * (i + 1)) for i, k in enumerate(uses)}
    attrs = {
        "module": {
            "type": "object", "selector": "{{selector}}",
            "settings": {
                "meta": {"meta": {}},
                "advanced": {"html": {}, "link": {}, "loop": {}, "text": {}},
                "decoration": {k: {} for k in DECORATION},
            },
        },
        "options": {
            "type": "object", "selector": "{{selector}}",
            "settings": {"innerContent": {"groupType": "group-items", "items": dict({"look": {
                "groupSlug": "contentOptions", "attrName": "options.innerContent", "subName": "look", "label": "Look",
                "description": "The panel's style and colour, or plain so Divi's design options are the only styling.",
                "category": "basic_option", "features": {"hover": False, "sticky": False, "responsive": False, "preset": "content"},
                "render": True, "priority": 5,
                "component": {"type": "field", "name": "divi/select", "props": {"options": {"panel": {"label": "The panel's style and colour"}, "theme": {"label": "Plain (style it with Divi)"}}}},
            }}, **items)}},
        },
    }
    return {
        "name": f"rpc/{section}", "moduleClassName": f"rpc_{section}", "moduleOrderClassName": f"rpc_{section}",
        "title": f"Community: {label}", "titles": f"Community: {label}", "moduleIcon": "divi/module-code",
        "category": "module", "attributes": attrs, "customCssFields": {},
        "settings": {"content": "auto", "design": "auto", "advanced": "auto", "groups": {"contentOptions": {
            "panel": "content", "priority": 10, "groupName": "options", "multiElements": True,
            "component": {"name": "divi/composite", "props": {"groupLabel": "Community page"}}}}},
    }


def defaults(section):
    uses = SECTIONS[section][1]
    val = {"look": "panel"}
    val.update({k: FIELDS[k][2] for k in uses})
    return {"options": {"innerContent": {"desktop": {"value": val}}}}


def main():
    for s in SECTIONS:
        d = os.path.join(OUT, s)
        os.makedirs(d, exist_ok=True)
        for name, data in (("module.json", metadata(s)), ("module-default-render-attributes.json", defaults(s)),
                           ("module-default-printed-style-attributes.json", {})):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1, ensure_ascii=False)
                f.write("\n")
    print("wrote", len(SECTIONS), "modules to", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
