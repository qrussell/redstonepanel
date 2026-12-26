#!/usr/bin/env python3
"""Finds the English text the panel shows, and keeps the translation files in step with it.

    python3 packaging/i18n/extract.py            # coverage of every language
    python3 packaging/i18n/extract.py --update   # add new text to static/i18n/*.json, drop text that's gone
    python3 packaging/i18n/extract.py --list     # every string found, one per line

The panel's English text is its own key (docs/design/translations.md): static/js/i18n.js looks up
each piece of text the page shows in the chosen language's file. This script reads the same places
a person would look: the two pages (static/index.html, static/login.html), the browser code
(static/js/*.js) and the server's error messages (main.py and core/, `detail=`), and lists every
piece of text in them that reads like words. A `${...}` in a template literal, or an `{...}` in a
Python f-string, becomes a {name} placeholder: the panel fills it in at run time, so one entry
covers "Deleted survival" and "Deleted creative".

It finds text the way a reader would, not by parsing: a few entries are bits of code that look like
words, and a few strings built at run time aren't found. Both are harmless: an extra entry is never
shown, and text that isn't found stays English (the run-time collector in i18n.js lists it).
"""
import argparse
import ast
import html.parser
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
I18N_DIR = os.path.join(ROOT, "static", "i18n")
PAGES = ["static/index.html", "static/login.html"]
# Browser code whose text the panel shows. Vendor code (xterm) and the public join pages' own
# scripts aren't the panel's.
JS = ["static/js/i18n.js", "static/js/app.js", "static/js/dialogs.js", "static/js/invites.js", "static/js/chat-commands.js",
      "static/js/community.js", "static/js/passkey.js", "static/js/propfile.js", "static/js/terminal.js"]
TEXT_ATTRS = ("title", "placeholder", "aria-label", "alt")
# Elements whose content is never panel text
SKIP_TAGS = {"script", "style", "svg", "code", "pre", "textarea"}


def placeholder(expr, n):
    """{name} for a ${...} expression: its last plain identifier, or {n} when it's more than that."""
    expr = expr.strip()
    m = re.fullmatch(r"(?:[A-Za-z_$][\w$]*\.)*([A-Za-z_$][\w$]*)(?:\(\))?", expr)
    return "{%s}" % (m.group(1) if m else n)


_TAGS = r"(?:a|button|input|select|textarea|label|option|details|script|style|code|pre|svg|h[1-6])"


def looks_like_text(s):
    """True for "Back up now" or "Port {port} is in use"; False for classes, ids, paths and code."""
    s = s.strip()
    bare = re.sub(r"\{[\w$]+\}", "", s)
    letters = re.findall(r"[A-Za-z]", bare)
    if len(letters) < 2:
        return False
    if re.search(r"[<>]|=>|&&|\|\||===|!==|\bfunction\b|\breturn\b|;\s*$", s):
        return False
    if re.fullmatch(r"[\w./:#?&=%@+-]+", s) and not re.fullmatch(r"[A-Z][a-z]+(?:-[a-z]+)*(?:[.!?]|\.\.\.)?", s):
        # one token: an id, class, path, URL, key or option value; a single capitalised word
        # ("Backups", "Start") is text
        return False
    if re.fullmatch(r"(?:[a-z0-9:/\[\].%-]+\s+)*[a-z0-9:/\[\].%-]*-[a-z0-9:/\[\].%-]*(?:\s+[a-z0-9:/\[\].%-]+)*", s):
        return False  # a list of CSS classes: "w-11 h-11 rounded"
    if re.fullmatch(r"[\w.$]+\(.*\)", s) or (re.search(r"^\.|^#|^/|^https?:|^[a-z]+:[a-z]|^\[", s) and " " not in s):
        return False  # a call, a selector, a path or a URL
    if (re.fullmatch(r"[#.\[]\S*(\s+[#.\[a-z{]\S*){0,3}", s) and not re.match(r"[.#] ", s)) or \
            re.search(r"\[data-|\[name=|:checked|:not\(|\(min-width|\(max-width|\\[sdwSDW]|^[a-z]+\.[a-z]+\b|Max-Age=", s):
        return False  # a CSS selector, media query or regular expression
    if re.fullmatch(r"[\w{}$:./~=-]+", s) and "{" in s and (re.search(r"[-:/_=]", s) or s.endswith("px")):
        return False  # an id, class or path built from parts: "join-rule-{id}", "{0}px"
    if "{" in s and " " not in s and not re.search(r"[a-z]", bare):
        return False  # numbers and placeholders: an SVG path
    if re.match(r"\[[A-Z]+\] ", s):
        return False  # a log line: "[PORTS] ..."
    if re.search(r"^\\x|^\^|^/\*|^use strict$|^[\w{}$]*://|^mailto:|^~/|^(?:sudo|curl|redstonepanel) ", s):
        return False  # an escape, a regular expression, code, an address or a command to type
    if re.fullmatch(r"(?:[a-z0-9:/\[\].%-]+\s+)*[a-z0-9:/\[\].%-]*-[a-z0-9:/\[\].%-]*(?:\s+[a-z0-9:/\[\].%-]+)*",
                    re.sub(r"\$?\{[\w$]+\}", "", s).strip()):
        return False  # CSS classes with a part filled in: "text-sm mb-2 {0}"
    if re.search(r"[a-z-]+:[^;]+;[a-z-]+:", s) or all(re.fullmatch(_TAGS + r"(?:\[[^\]]*\])?|\[[^\]]*\]", x.strip()) for x in s.split(",")) \
            or re.fullmatch(r"[a-z]+\[[^\]]+\]", s) or "monospace" in s:
        return False  # inline CSS, a list of selectors or a font list
    if re.fullmatch(r"[a-z][a-zA-Z0-9]*", s):
        return False  # camelCase name
    if re.fullmatch(r"[A-Z0-9_]+", s):
        return False  # CONSTANT
    return True


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


class _Data(str):
    """Text between tags: there a single word ("free", "Loading...") is text, not code."""


class _Html(html.parser.HTMLParser):
    """Text and text attributes of an HTML fragment."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self.skip += 1
        for k, v in attrs:
            if k in TEXT_ATTRS and v:
                self.found.append(v)

    def handle_startendtag(self, tag, attrs):
        for k, v in attrs:
            if k in TEXT_ATTRS and v:
                self.found.append(v)

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.found.append(_Data(data))


def html_text(fragment):
    p = _Html()
    try:
        p.feed(fragment)
        p.close()
    except Exception:  # half a tag in a string: take what it read
        pass
    return p.found


def pieces(s):
    """The text in one string: the whole of it, or the text and attributes when it holds HTML."""
    if re.search(r"<[a-zA-Z/!]", s):
        return html_text(s)
    if re.search(r"(?:^|\s)[\w-]+=[\"']", s):
        # the attributes of a tag built in pieces ('disabled title="..."'): only their text counts
        return html_text("<x " + s + ">")
    return [s]


# --- JavaScript ------------------------------------------------------------------------------

_REGEX_BEFORE = set("(,=:[!&|?{};+-*%~^<>") | {""}


def js_strings(src):
    """Every string and template literal in src, templates with ${...} turned into {name}.
    Code between // i18n-off and // i18n-on (search words, for example) is left out."""
    src = re.sub(r"//\s*i18n-off.*?//\s*i18n-on", "", src, flags=re.S)
    # words the server sends (online, offline...), listed between // i18n-words and // i18n-end: text, one word or not
    words = [_Data(w) for block in re.findall(r"//\s*i18n-words(.*?)//\s*i18n-end", src, flags=re.S)
             for w in re.findall(r"'([^'\\]+)'", block)]
    out = words
    i, n = 0, len(src)
    last = ""  # last significant character, to tell a regex from a division
    inner = []  # strings inside ${...}, added after the template they sit in
    joining, k = False, 0  # 'one ' + `two ${x}`: literals joined by + are one piece of text

    def add(val, e):
        nonlocal joining
        if joining and out:
            out[-1] += val
        else:
            out.append(val)
        joining = bool(re.match(r"\s*\+\s*['\"`]", src[e:e + 400]))

    def template(i, k=0):
        """src[i] is the opening backtick; returns (text, index after the closing backtick, next placeholder number)."""
        buf, j = [], i + 1
        while j < n:
            c = src[j]
            if c == "\\":
                buf.append(src[j:j + 2]); j += 2; continue
            if c == "`":
                return "".join(buf), j + 1, k
            if c == "$" and j + 1 < n and src[j + 1] == "{":
                depth, e = 1, j + 2
                while e < n and depth:
                    ch = src[e]
                    if ch in "'\"":
                        e = skip_quoted(e)
                        continue
                    if ch == "`":
                        e = template(e)[1]
                        continue
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                    e += 1
                expr = src[j + 2:e - 1]
                inner.extend(js_strings(expr))  # strings inside the expression count on their own
                buf.append(placeholder(expr, k)); k += 1
                j = e
                continue
            buf.append(c); j += 1
        return "".join(buf), n, k

    def skip_quoted(i):
        q, j = src[i], i + 1
        while j < n and src[j] != q:
            if src[j] == "\\":
                j += 1
            elif src[j] == "\n":
                break
            j += 1
        return j + 1

    while i < n:
        c = src[i]
        if c in " \t\r\n":
            i += 1; continue
        if src.startswith("//", i):
            e = src.find("\n", i); i = n if e < 0 else e; continue
        if src.startswith("/*", i):
            e = src.find("*/", i + 2); i = n if e < 0 else e + 2; continue
        if c in "'\"":
            e = skip_quoted(i)
            raw = src[i + 1:e - 1]
            try:
                val = json.loads('"' + raw.replace('"', '\\"').replace("\\'", "'") + '"') if c == "'" else json.loads(src[i:e])
            except Exception:
                val = raw
            add(val, e)
            if not joining:
                k = 0
            i, last = e, "a"; continue
        if c == "`":
            text, i, k = template(i, k if joining else 0)
            try:
                text = json.loads('"' + text.replace('"', '\\"').replace("\\'", "'").replace("\\`", "`").replace("\\$", "$").replace("\n", "\\n") + '"')
            except Exception:
                pass
            add(text, i)
            if not joining:
                out.extend(inner); inner.clear()
                k = 0
            last = "a"; continue
        if c == "/" and (last in _REGEX_BEFORE or re.search(r"\b(return|typeof|case|in|of)\s*$", src[max(0, i - 8):i])):
            j, cls = i + 1, False
            while j < n and src[j] != "\n":
                if src[j] == "\\":
                    j += 2; continue
                if src[j] == "[":
                    cls = True
                elif src[j] == "]":
                    cls = False
                elif src[j] == "/" and not cls:
                    break
                j += 1
            i, last = j + 1, "a"; continue
        if c.isalnum() or c in "_$":
            m = re.match(r"[\w$]+", src[i:])
            i += m.end(); last = "a"; continue
        last = c
        i += 1
    return out + inner


# --- Python error messages -------------------------------------------------------------------

def py_messages(src):
    """detail="..." / detail=f"..." messages: what the panel shows when a request fails."""
    out = []
    for m in re.finditer(r"""detail\s*=\s*(f?)(["'])((?:\\.|(?!\2).)*)\2""", src):
        text = m.group(3)
        if m.group(1):
            k = [0]

            def ph(mm):
                k[0] += 1
                return placeholder(mm.group(1).split("!")[0].split(":")[0], k[0] - 1)
            text = re.sub(r"\{([^{}]+)\}", ph, text)
        out.append(text.replace("\\'", "'").replace('\\"', '"'))
    return out


def py_attention(src):
    """The Needs attention lines the server builds (functions named *attention*, or that say they make
    Needs attention text): f-strings and strings joined with +, values turned into {name}."""
    def val(n, k):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return n.value, k, True
        if isinstance(n, ast.JoinedStr):
            out = ""
            for v in n.values:
                if isinstance(v, ast.Constant):
                    out += v.value
                else:
                    out += placeholder(ast.unparse(v.value), k); k += 1
            return out, k, True
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            a, k, la = val(n.left, k)
            b, k, lb = val(n.right, k)
            return a + b, k, la or lb
        return placeholder(ast.unparse(n), k), k + 1, False

    out = []
    for f in ast.walk(ast.parse(src)):
        if not isinstance(f, ast.FunctionDef):
            continue
        if "attention" not in f.name and "Needs attention" not in (ast.get_docstring(f) or ""):
            continue
        doc = f.body[0].value if isinstance(f.body[0], ast.Expr) else None
        done = set()
        for n in ast.walk(f):
            if n is doc or id(n) in done or not isinstance(n, (ast.Constant, ast.JoinedStr, ast.BinOp)):
                continue
            text, _, literal = val(n, 0)
            if literal:
                done.update(id(m) for m in ast.walk(n))
                out.append(text)
    return out


def collect():
    """{key: [file, ...]} for every piece of text found."""
    found = {}

    def add(s, where):
        for p in pieces(s):
            word = isinstance(p, _Data) and re.fullmatch(r"\s*(?:[A-Z][a-z]+(?:-[a-z]+)*|[a-z]{2,})(?:\.\.\.)?\s*", p)
            p = clean(p)
            if word or looks_like_text(p):
                found.setdefault(p, [])
                if where not in found[p]:
                    found[p].append(where)

    for rel in PAGES:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            src = f.read()
        # inline scripts are code: read their strings as JS, the rest as HTML
        for m in re.finditer(r"<script\b[^>]*>(.*?)</script>", src, re.S):
            for s in js_strings(m.group(1)):
                add(s, rel)
        for p in html_text(src):
            add(p, rel)
    for rel in JS:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            for s in js_strings(f.read()):
                add(s, rel)
    py = ["main.py"] + sorted("core/" + f for f in os.listdir(os.path.join(ROOT, "core")) if f.endswith(".py"))
    for rel in py:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            src = f.read()
            for s in py_messages(src) + py_attention(src):
                add(s, rel)
    return found


def languages():
    return sorted(f[:-5] for f in os.listdir(I18N_DIR) if f.endswith(".json"))


def load(lang):
    with open(os.path.join(I18N_DIR, lang + ".json"), encoding="utf-8") as f:
        return json.load(f)


def save(lang, data):
    with open(os.path.join(I18N_DIR, lang + ".json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write("\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--update", action="store_true", help="add new text to every language file, drop text that's gone")
    ap.add_argument("--list", action="store_true", help="print every string found")
    a = ap.parse_args()
    found = collect()
    if a.list:
        for k in sorted(found):
            print(k)
        return 0
    print(f"{len(found)} pieces of English text found")
    for lang in languages():
        data = load(lang)
        strings = data.get("strings", {})
        done = sum(1 for k in found if strings.get(k))
        gone = [k for k in strings if k not in found]
        print(f"  {lang:6} {data.get('name', '')}: {done}/{len(found)} translated ({100 * done // max(1, len(found))}%), {len(gone)} no longer used")
        if a.update:
            # keep the order of the file, new text at the end so a diff shows what's new
            new = {k: v for k, v in strings.items() if k in found}
            for k in sorted(found):
                new.setdefault(k, "")
            data["strings"] = new
            save(lang, data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
