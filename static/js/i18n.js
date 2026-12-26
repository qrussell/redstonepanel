// Languages (1.44): the panel in the reader's own language. Design: docs/design/translations.md.
//
// The English text is its own key. static/i18n/<lang>.json maps each piece of English the panel
// shows to the same text in that language; packaging/i18n/extract.py finds the English and keeps
// the files in step. This file must load first, in <head>: it picks the language, loads that
// language's strings before the page draws, and then translates
//   - the page's own text, and every bit of text the panel draws later (a MutationObserver), so the
//     12,000 lines of app.js need no changes for plain text;
//   - text with values in it, through entries with {placeholders}: "Deleted {name}" matches
//     "Deleted survival" and becomes "Eliminado survival";
//   - title, placeholder, aria-label and alt attributes, and the page title;
//   - code that wants a string itself: t('Saved {name}', {name}) (also RP_I18N.t).
// Anything inside translate="no" (the console, Live Chat, file contents, player and server names)
// is left alone, and so are <code>, <pre>, <textarea> and form values.
// Text is only ever set as text (textContent / setAttribute), never as HTML, so a translation can't
// add markup to the page.
(function () {
    'use strict';
    // The languages the panel ships, in their own words. A language here needs static/i18n/<code>.json.
    const LANGUAGES = [
        ['en', 'English'],
        ['es', 'Español'],
        ['pt-BR', 'Português (Brasil)'],
        ['de', 'Deutsch'],
        ['fr', 'Français'],
    ];
    const codes = LANGUAGES.map(l => l[0]);

    // The reader's choice (saved in this browser, and in a cookie so the server knows it too), or
    // the first of the browser's languages that the panel has: pt-PT reads pt-BR, de-AT reads de.
    function choose() {
        let saved = '';
        try { saved = localStorage.getItem('rp_lang') || ''; } catch (e) {}
        if (saved && saved !== 'auto' && codes.includes(saved)) return saved;
        return fromBrowser();
    }

    function fromBrowser() {
        const wanted = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || 'en']);
        for (const w of wanted) {
            const tag = String(w);
            const exact = codes.find(c => c.toLowerCase() === tag.toLowerCase());
            if (exact) return exact;
            const base = tag.split('-')[0].toLowerCase();
            const near = codes.find(c => c.split('-')[0].toLowerCase() === base);
            if (near) return near;
        }
        return 'en';
    }

    const lang = choose();
    const exact = new Map();     // "Back up now" -> "Hacer copia ahora"
    const patterns = new Map();  // first word -> [{re, names, to}], for text with {placeholders}
    const loose = [];            // patterns that start with a placeholder
    const missing = new Set();   // text shown in English, when collecting (RP_I18N.collect())
    let collecting = false;
    try { collecting = localStorage.getItem('rp_i18n_collect') === '1'; } catch (e) {}

    function esc(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }

    // Adds a language's strings: called by /static/i18n/<lang>.js, which the server builds from the JSON.
    function load(strings) {
        for (const [from, to] of Object.entries(strings || {})) {
            if (!to) continue;
            if (!/\{[\w$]+\}/.test(from)) { exact.set(from, to); continue; }
            const names = [];
            const re = new RegExp('^' + from.split(/(\{[\w$]+\})/).map(part => {
                const m = /^\{([\w$]+)\}$/.exec(part);
                if (!m) return esc(part);
                names.push(m[1]);
                return '([\\s\\S]*?)';
            }).join('') + '$');
            const entry = { re, names, to, size: from.replace(/\{[\w$]+\}/g, '').length };
            const first = /^[^{\s]+/.exec(from);
            if (!first) { loose.push(entry); continue; }
            if (!patterns.has(first[0])) patterns.set(first[0], []);
            patterns.get(first[0]).push(entry);
        }
        // the most specific pattern first: "The last backup of {0} failed: {1}" before "{0} failed: {1}"
        const bySize = (a, b) => b.size - a.size;
        loose.sort(bySize);
        patterns.forEach(list => list.sort(bySize));
    }

    function fill(text, vals) {
        return text.replace(/\{([\w$]+)\}/g, (m, k) => (vals && Object.prototype.hasOwnProperty.call(vals, k) ? String(vals[k]) : m));
    }

    function match(entry, s, depth) {
        const m = entry.re.exec(s);
        if (!m) return null;
        const vals = {};
        entry.names.forEach((n, i) => {
            // A value that is itself a sentence ("gameplay uses UDP 19133") is translated too
            const v = m[i + 1];
            const inner = depth < 2 && /[A-Za-z]{2,}\s+[A-Za-z]/.test(v) ? lookup(v.trim(), depth + 1) : null;
            vals[n] = inner === null ? v : v.replace(v.trim(), inner);
        });
        return fill(entry.to, vals);
    }

    // The translation of one piece of text (already trimmed), or null when there is none
    function lookup(s, depth) {
        depth = depth || 0;
        const hit = exact.get(s);
        if (hit !== undefined) return hit;
        if (!/[A-Za-z]/.test(s)) return null;
        // an icon in front ("⚠️ The last backup..."): translate the text after it
        const icon = /^([^A-Za-z0-9{("'\[<]+?)\s*(?=[A-Za-z])/.exec(s);
        if (icon && !depth && icon[0]) {
            const r = lookup(s.slice(icon[0].length), depth + 1);
            if (r !== null) return icon[0] + r;
        }
        const first = /^[^\s]+/.exec(s);
        const bucket = first && patterns.get(first[0]);
        if (bucket) for (const e of bucket) { const r = match(e, s, depth); if (r !== null) return r; }
        for (const e of loose) { const r = match(e, s, depth); if (r !== null) return r; }
        if (collecting && !depth) missing.add(s);
        return null;
    }

    // t('Saved {name}', {name: 'survival'}): for code that builds a string itself
    function t(s, vals) {
        if (lang === 'en' || !s) return fill(s, vals);
        const hit = exact.get(s);
        if (hit !== undefined) return fill(hit, vals);
        const done = vals ? fill(s, vals) : s;
        const r = lookup(done);
        return r === null ? done : r;
    }

    // --- Translating the page ----------------------------------------------------------------

    const ATTRS = ['title', 'placeholder', 'aria-label', 'alt'];
    const SKIP = 'script,style,code,pre,textarea,svg,[translate="no"],[contenteditable="true"]';
    // A piece of text we translated, and what we made of it, so it isn't looked up again
    const done = new WeakMap();

    function skipped(el) { return !el || (el.closest && el.closest(SKIP)); }

    function textNode(node) {
        const raw = node.data;
        if (done.get(node) === raw) return;
        const s = raw.trim();
        if (!s || s.length > 2000) return;
        if (skipped(node.parentElement)) return;
        const r = lookup(s.replace(/\s+/g, ' '));
        if (r === null) return;
        const lead = raw.slice(0, raw.indexOf(s[0]));
        const trail = raw.slice(raw.lastIndexOf(s[s.length - 1]) + 1);
        const now = lead + r + trail;
        done.set(node, now);
        if (now !== raw) node.data = now;
    }

    function attrs(el) {
        for (const a of ATTRS) {
            const v = el.getAttribute(a);
            if (!v) continue;
            const key = 'rpI18n' + a.replace(/-./, x => x[1].toUpperCase());
            if (el.dataset && el.dataset[key] === v) continue;
            const r = lookup(v.trim().replace(/\s+/g, ' '));
            if (r === null) continue;
            if (el.dataset) el.dataset[key] = r;
            el.setAttribute(a, r);
        }
    }

    function walk(root) {
        if (root.nodeType === 3) { textNode(root); return; }
        if (root.nodeType !== 1 && root.nodeType !== 9 && root.nodeType !== 11) return;
        if (root.nodeType === 1) {
            if (skipped(root)) return;
            attrs(root);
        }
        const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
            acceptNode(n) {
                if (n.nodeType === 1) return n.matches(SKIP) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
                return NodeFilter.FILTER_ACCEPT;
            },
        });
        let n;
        while ((n = w.nextNode())) {
            if (n.nodeType === 3) textNode(n); else attrs(n);
        }
    }

    function start() {
        walk(document.documentElement);
        new MutationObserver(list => {
            for (const m of list) {
                if (m.type === 'childList') m.addedNodes.forEach(walk);
                else if (m.type === 'characterData') textNode(m.target);
                else if (m.type === 'attributes' && !skipped(m.target)) attrs(m.target);
            }
        }).observe(document.documentElement, {
            childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS,
        });
    }

    // --- Choosing a language -----------------------------------------------------------------

    function setLanguage(code) {
        const v = codes.includes(code) ? code : 'auto';
        try { localStorage.setItem('rp_lang', v); } catch (e) {}
        // the server reads it for pages it builds itself (a year, so it outlives a sign-in)
        document.cookie = 'rp_lang=' + encodeURIComponent(v) + '; Path=/; Max-Age=31536000; SameSite=Lax';
        location.reload();
    }

    function saved() {
        try { return localStorage.getItem('rp_lang') || 'auto'; } catch (e) { return 'auto'; }
    }

    // A <select> of the languages, for the sign-in page and the panel's corner menu
    function picker(cls) {
        const sel = document.createElement('select');
        sel.className = cls || '';
        sel.setAttribute('translate', 'no');
        sel.setAttribute('aria-label', t('Language'));
        sel.title = t('Language');
        const auto = document.createElement('option');
        auto.value = 'auto';
        auto.textContent = t('Automatic ({language})', { language: (LANGUAGES.find(l => l[0] === fromBrowser()) || LANGUAGES[0])[1] });
        sel.appendChild(auto);
        for (const [code, name] of LANGUAGES) {
            const o = document.createElement('option');
            o.value = code;
            o.textContent = name;
            o.lang = code;
            sel.appendChild(o);
        }
        sel.value = saved() !== 'auto' && codes.includes(saved()) ? saved() : 'auto';
        sel.addEventListener('change', () => setLanguage(sel.value));
        return sel;
    }

    window.RP_I18N = {
        lang, languages: LANGUAGES, load, t, setLanguage, saved, picker, translate: walk,
        // Lists the text shown in English on this page since collecting was turned on, for a translator:
        //   RP_I18N.collect(true), use the panel, then RP_I18N.missing()
        collect(on) {
            try { localStorage.setItem('rp_i18n_collect', on ? '1' : '0'); } catch (e) {}
            collecting = !!on;
        },
        missing() { return Array.from(missing).sort(); },
    };
    window.t = t;
    document.documentElement.lang = lang;

    if (lang === 'en') return;
    // The language's strings, before the rest of the page loads: a plain <script> written while the
    // page is still being read runs before the next one, so app.js starts with the strings in place.
    const me = document.currentScript && document.currentScript.src;
    const v = me && me.includes('?') ? me.slice(me.indexOf('?')) : '';
    document.write('<script src="/static/i18n/' + lang + '.js' + v + '"><\/script>');
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
    else start();
})();
