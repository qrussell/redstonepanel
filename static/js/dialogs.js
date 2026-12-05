// Themed dialogs (1.38.2): the panel's own Alert, Confirm and Prompt in place of the browser's.
//   await rpConfirm(message, {ok, cancel, danger}) -> true / false
//   await rpPrompt(message, default, {ok, multiline}) -> text, or null when cancelled
//   rpAlert(message) / alert(message): shows the message, doesn't block the code that called it.
// They follow the light and dark theme, move focus into the dialog and back out, close with Esc,
// accept with Enter and keep Tab inside. Messages are plain text (a line break is kept).
(function () {
    // The dialog's look lives here so every page that loads this file (the panel, the sign-in page) has it
    const style = document.createElement('style');
    style.textContent = `
        /* Themed dialogs (static/js/dialogs.js) */
        .rp-dlg-back { position: fixed; inset: 0; z-index: 100; display: flex; align-items: center; justify-content: center; padding: 16px; background: rgba(0, 0, 0, .55); }
        .rp-dlg { box-sizing: border-box; width: 100%; max-width: 28rem; max-height: 90vh; overflow: auto; padding: 20px; border-radius: 10px; background: #fff; color: #1f2937; border: 1px solid #d1d5db; box-shadow: 0 20px 40px rgba(0, 0, 0, .35); }
        .dark .rp-dlg { background: #1f2937; color: #e5e7eb; border-color: #4b5563; }
        .rp-dlg-text { white-space: pre-wrap; overflow-wrap: anywhere; font-size: 14px; line-height: 1.5; }
        .rp-dlg-input { box-sizing: border-box; width: 100%; margin-top: 12px; padding: 8px; border-radius: 6px; font-size: 16px; font-family: inherit; background: #f9fafb; color: inherit; border: 1px solid #9ca3af; }
        .dark .rp-dlg-input { background: #111827; border-color: #4b5563; }
        textarea.rp-dlg-input { min-height: 6rem; }
        .rp-dlg-row { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
        .rp-dlg-btn { min-height: 40px; padding: 0 16px; border-radius: 6px; font-weight: 700; font-size: 14px; cursor: pointer; background: #e5e7eb; color: #111827; border: 1px solid #9ca3af; }
        .dark .rp-dlg-btn { background: #374151; color: #f3f4f6; border-color: #4b5563; }
        .rp-dlg-btn.rp-dlg-ok { background: var(--accent-base, #dc2626); color: #fff; border-color: transparent; }
        .rp-dlg-btn.rp-dlg-danger { background: #b91c1c; }
        .rp-dlg-btn:focus-visible, .rp-dlg-input:focus-visible { outline: 2px solid #3b82f6; outline-offset: 2px; }
`;
    document.head.appendChild(style);
    const queue = [];
    let open = false;

    function el(tag, cls, text) {
        const e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text !== undefined) e.textContent = text;
        return e;
    }

    function show(kind, message, opts, initial) {
        return new Promise(resolve => {
            queue.push({ kind, message, opts: opts || {}, initial, resolve });
            if (!open) next();
        });
    }

    function next() {
        const job = queue.shift();
        if (!job) { open = false; return; }
        open = true;
        const before = document.activeElement;
        const back = el('div', 'rp-dlg-back');
        const box = el('div', 'rp-dlg');
        box.setAttribute('role', job.kind === 'alert' ? 'alertdialog' : 'dialog');
        box.setAttribute('aria-modal', 'true');
        const text = el('div', 'rp-dlg-text', String(job.message ?? ''));
        text.id = 'rp-dlg-text-' + Date.now();
        box.setAttribute('aria-describedby', text.id);
        box.appendChild(text);
        let input = null;
        if (job.kind === 'prompt') {
            input = job.opts.multiline ? el('textarea', 'rp-dlg-input') : el('input', 'rp-dlg-input');
            if (!job.opts.multiline) input.type = 'text';
            input.value = job.initial ?? '';
            input.setAttribute('aria-labelledby', text.id);
            box.appendChild(input);
        }
        const row = el('div', 'rp-dlg-row');
        const finish = value => {
            document.removeEventListener('keydown', onKey, true);
            back.remove();
            if (before && before.isConnected && before.focus) { try { before.focus(); } catch (e) { /* gone */ } }
            job.resolve(value);
            next();
        };
        const cancelValue = job.kind === 'prompt' ? null : false;
        const okValue = () => job.kind === 'prompt' ? input.value : (job.kind === 'alert' ? undefined : true);
        let cancel = null;
        if (job.kind !== 'alert') {
            cancel = el('button', 'rp-dlg-btn', job.opts.cancel || 'Cancel');
            cancel.type = 'button';
            cancel.onclick = () => finish(cancelValue);
            row.appendChild(cancel);
        }
        const ok = el('button', 'rp-dlg-btn rp-dlg-ok' + (job.opts.danger ? ' rp-dlg-danger' : ''), job.opts.ok || 'OK');
        ok.type = 'button';
        ok.onclick = () => finish(okValue());
        row.appendChild(ok);
        box.appendChild(row);
        back.appendChild(box);
        function onKey(ev) {
            if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); finish(job.kind === 'alert' ? undefined : cancelValue); }
            else if (ev.key === 'Enter' && !(input && job.opts.multiline) && ev.target.tagName !== 'BUTTON') { ev.preventDefault(); finish(okValue()); }
            else if (ev.key === 'Tab') {
                const items = [...box.querySelectorAll('button, input, textarea')];
                const i = items.indexOf(document.activeElement);
                if (ev.shiftKey && i <= 0) { ev.preventDefault(); items[items.length - 1].focus(); }
                else if (!ev.shiftKey && i === items.length - 1) { ev.preventDefault(); items[0].focus(); }
                else if (i < 0) { ev.preventDefault(); items[0].focus(); }
            }
        }
        document.addEventListener('keydown', onKey, true);
        back.addEventListener('mousedown', ev => { if (ev.target === back && job.kind !== 'alert') finish(cancelValue); });
        document.body.appendChild(back);
        // an input gets the focus; for a risky confirm the safe button does
        (input || (job.opts.danger && cancel) || ok).focus();
        if (input) input.select();
    }

    window.rpConfirm = (message, opts) => show('confirm', message, opts);
    window.rpPrompt = (message, initial, opts) => show('prompt', message, opts, initial);
    window.rpAlert = message => show('alert', message);          // a promise that resolves when it is closed
    // The 130 places that said alert(...) keep working: the message appears in the panel's dialog.
    window.alert = message => { window.rpAlert(message); };

    // The panel's own pop-up window (#modal-overlay, opened and closed by taking "hidden" on and off):
    // focus moves into it, Tab stays inside, Esc closes it and the focus goes back where it was.
    function watchModal() {
        const overlay = document.getElementById('modal-overlay');
        const content = document.getElementById('modal-content');
        if (!overlay || !content) return;
        content.setAttribute('role', 'dialog');
        content.setAttribute('aria-modal', 'true');
        let before = null, wasOpen = false;
        const focusable = () => [...content.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')]
            .filter(e => !e.disabled && e.offsetParent !== null);
        const sync = () => {
            const isOpen = !overlay.classList.contains('hidden');
            if (isOpen && !wasOpen) {
                before = document.activeElement;
                const heading = content.querySelector('h1, h2, h3');
                if (heading) { if (!heading.id) heading.id = 'modal-title'; content.setAttribute('aria-labelledby', heading.id); }
                const first = content.querySelector('input:not([type=hidden]), select, textarea') || focusable()[0];
                if (first) first.focus();
            } else if (!isOpen && wasOpen) {
                if (before && before.isConnected && before.focus) { try { before.focus(); } catch (e) { /* gone */ } }
            }
            wasOpen = isOpen;
        };
        new MutationObserver(sync).observe(overlay, { attributes: true, attributeFilter: ['class'] });
        document.addEventListener('keydown', ev => {
            if (overlay.classList.contains('hidden') || document.querySelector('.rp-dlg-back')) return;
            if (ev.key === 'Escape') { overlay.classList.add('hidden'); ev.preventDefault(); }
            else if (ev.key === 'Tab') {
                const items = focusable();
                if (!items.length) return;
                const i = items.indexOf(document.activeElement);
                if (ev.shiftKey && i <= 0) { ev.preventDefault(); items[items.length - 1].focus(); }
                else if (!ev.shiftKey && i === items.length - 1) { ev.preventDefault(); items[0].focus(); }
            }
        });
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watchModal); else watchModal();

    // Screen readers and keyboards (1.38.4) -------------------------------------------------------
    // 1) Status lines: when the text of a message box (an id ending in "msg" or "status", or a
    //    role="status"/"alert" element) changes, the new text is spoken through one polite live region.
    // 2) Fields without a name get one from the label or text beside them, or their placeholder/title.
    // 3) Scrolling tables can be reached and scrolled with the keyboard.
    // The scans only add attributes, so they never trigger themselves.
    function setupAccessibility() {
        const live = el('div', 'rp-live');
        live.id = 'rp-live';
        live.setAttribute('role', 'status');
        live.setAttribute('aria-live', 'polite');
        live.setAttribute('aria-atomic', 'true');
        live.style.cssText = 'position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0';
        document.body.appendChild(live);

        let lastText = '', lastAt = 0, speakTimer = null, scanTimer = null, uid = 0;
        const statusBox = node => {
            const e = node && node.nodeType === 1 ? node : node && node.parentElement;
            if (!e || e.closest('#rp-live')) return null;
            return e.closest('[role="status"], [role="alert"], [id$="msg"], [id$="-status"], [id="https-error-banner"]');
        };
        const speak = box => {
            if (!box || !box.isConnected || box.offsetParent === null) return;
            const text = (box.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 240);
            if (!text || (text === lastText && Date.now() - lastAt < 2000)) return;
            lastText = text; lastAt = Date.now();
            live.textContent = '';
            setTimeout(() => { live.textContent = text; }, 30);
        };
        const nameOf = f => {
            const clean = t => (t || '').replace(/\s+/g, ' ').trim().slice(0, 80);
            const prev = f.previousElementSibling;
            if (prev && prev.tagName === 'LABEL' && !prev.htmlFor && !prev.contains(f)) {
                if (!f.id) f.id = 'rp-field-' + (++uid);
                prev.htmlFor = f.id;
                return null;                       // linked, nothing more to set
            }
            const cell = f.closest('td[data-label]');
            const wrap = f.closest('label');
            const row = f.closest('tr');
            const first = row && row.firstElementChild && row.firstElementChild !== cell ? clean(row.firstElementChild.textContent) : '';
            return clean(f.getAttribute('title')) || clean(f.getAttribute('placeholder'))
                || (cell ? clean(cell.getAttribute('data-label')) + (first ? ' for ' + first : '') : '')
                || (prev && clean(prev.textContent).length ? clean(prev.textContent) : '')
                || (wrap ? clean(wrap.textContent) : '');
        };
        const scan = () => {
            document.querySelectorAll('input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=reset]), select, textarea').forEach(f => {
                if (f.hasAttribute('aria-label') || f.hasAttribute('aria-labelledby') || (f.labels && f.labels.length)) return;
                const name = nameOf(f);
                if (name) f.setAttribute('aria-label', name);
            });
            document.querySelectorAll('.overflow-x-auto, .overflow-auto, .overflow-y-auto').forEach(b => {
                if (!b.hasAttribute('tabindex') && b.scrollWidth > b.clientWidth + 1 && b.clientWidth > 0) {
                    b.setAttribute('tabindex', '0');
                    if (!b.hasAttribute('role')) b.setAttribute('role', 'region');
                    if (!b.hasAttribute('aria-label')) b.setAttribute('aria-label', 'Scrollable content');
                }
            });
        };
        new MutationObserver(muts => {
            let box = null;
            for (const m of muts) {
                if (m.target.id === 'rp-live') continue;
                const b = statusBox(m.target);
                if (b) box = b;
            }
            if (box) { clearTimeout(speakTimer); speakTimer = setTimeout(() => speak(box), 150); }
            clearTimeout(scanTimer); scanTimer = setTimeout(scan, 200);
        }).observe(document.body, { childList: true, subtree: true, characterData: true });
        scan();
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setupAccessibility); else setupAccessibility();
})();
