// Themed dialogs (1.38.2): the panel's own Alert, Confirm and Prompt in place of the browser's.
//   await rpConfirm(message, {ok, cancel, danger}) -> true / false
//   await rpPrompt(message, default, {ok, multiline}) -> text, or null when cancelled
//   rpAlert(message) / alert(message): shows the message, doesn't block the code that called it.
// They follow the light and dark theme, move focus into the dialog and back out, close with Esc,
// accept with Enter and keep Tab inside. Messages are plain text (a line break is kept).
(function () {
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
    window.rpAlert = message => { show('alert', message); };
    // The 130 places that said alert(...) keep working: the message appears in the panel's dialog.
    window.alert = window.rpAlert;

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
})();
