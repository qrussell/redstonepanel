// Invite links (1.36): the panel's side of core/discordinvites.py.
//
// Discord access lists every way into the community's Discord: each role row's invite links,
// the Applicants row (approval links, who moderates, Apply to join), Other invites, the invite
// messages, and the people waiting for a moderator at the top. Join pages pick their two Discord
// buttons from these links, and Send invite (Join pages) writes a message with one.
//
// Loaded after app.js; adds its functions to ServerApp.
Object.assign(ServerApp, {
	INV_FIELD: 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white',
	INV_GREY: 'px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white',
	INV_NOTE: 'text-xs text-gray-500 dark:text-gray-400',
	INV_TYPES: [['auto', 'Auto member', 'Gives its roles (for example Member) straight away.'],
		['approve', 'Approve by hand', 'They get only the Applicant role until a moderator presses Approve.'],
		['onboard', 'Onboarding + approve', 'Discord\'s own Onboarding and rules first, then a moderator approves.'],
		['join', 'Join only', 'Just joins the Discord: nothing extra.']],

	invData() { return (this.acc || {}).invite_links || { links: [], people: [], waiting: [], templates: {}, placeholders: [] }; },
	invEsc(t) { return this.escapeHtml(String(t ?? '')); },
	invRoleName(id) { return (((this.acc || {}).roles || []).find(r => r.id === id) || {}).name || id; },
	invChannelName(id) { return (((this.acc || {}).channels || []).find(c => c.id === id) || {}).name || id; },

	invRoleChecks(cls, picked) {
		const esc = t => this.invEsc(t);
		const roles = ((this.acc || {}).roles || []).filter(r => r.name !== '@everyone');
		if (!roles.length) return `<input class="${cls} ${this.INV_FIELD} font-mono w-full" value="${esc((picked || []).join(', '))}" placeholder="Role IDs, separated by commas">`;
		return `<div class="flex flex-wrap gap-x-3">${roles.map(r => `<label class="inline-flex items-center gap-1 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" class="${cls}" value="${esc(r.id)}" ${(picked || []).includes(r.id) ? 'checked' : ''}> ${esc(r.name)}</label>`).join('')}</div>`;
	},

	invPicked(root, cls) {
		const boxes = [...root.querySelectorAll('.' + cls)];
		if (boxes.length === 1 && boxes[0].tagName === 'INPUT' && boxes[0].type !== 'checkbox') return boxes[0].value.split(',').map(x => x.trim()).filter(Boolean);
		return boxes.filter(b => b.checked).map(b => b.value);
	},

	invChannelSelect(id, value, empty = 'None') {
		const esc = t => this.invEsc(t);
		const chans = (this.acc || {}).channels || [];
		if (!chans.length) return `<input id="${id}" class="${this.INV_FIELD} font-mono w-full mt-1" inputmode="numeric" value="${esc(value)}" placeholder="Channel ID">`;
		return `<select id="${id}" class="${this.INV_FIELD} w-full mt-1"><option value="">${esc(empty)}</option>${chans.map(c => `<option value="${esc(c.id)}" ${c.id === value ? 'selected' : ''}>#${esc(c.name)}</option>`).join('')}</select>`;
	},

	invCopy(url, button) { this.copyJoinLink(url, button); },

	// One link, in any list: what it does, its link, which pages use it, and its buttons
	invLinkRow(l) {
		const esc = t => this.invEsc(t), note = this.INV_NOTE;
		const pages = (l.pages || []).map(k => k.split('/').pop());
		return `<div class="py-2 flex flex-wrap items-start justify-between gap-2">
			<div class="min-w-0 flex-1">
				<p class="text-sm text-gray-900 dark:text-white"><b>${esc(l.name)}</b> <span class="${note}">${esc(l.type_label)}</span>${l.gone ? ' <span class="text-xs font-bold text-red-600 dark:text-red-400">no longer works</span>' : ''}</p>
				<p class="${note}">${esc(l.text)}</p>
				<p class="${note}"><code>${esc(l.url.replace('https://', ''))}</code>${l.uses ? ` · used ${l.uses} time${l.uses === 1 ? '' : 's'}` : ''}${pages.length ? ` · on the join page${pages.length === 1 ? '' : 's'} of ${pages.map(esc).join(', ')}` : ''}${(l.questions || []).length ? ` · ${l.questions.length} question${l.questions.length === 1 ? '' : 's'}` : ''}</p>
			</div>
			<span class="flex flex-wrap gap-2">
				${l.gone ? '' : `<button type="button" class="${this.INV_GREY}" onclick="ServerApp.invCopy('${esc(l.url)}', this)">Copy</button>`}
				<button type="button" class="${this.INV_GREY}" onclick="ServerApp.invEdit('${esc(l.id)}')">Change</button>
				<button type="button" class="${this.INV_GREY}" onclick="ServerApp.invRemake('${esc(l.id)}', this)" title="A fresh Discord invite with the same settings; join pages keep showing it">Make a new one like it</button>
				<button type="button" class="text-sm underline text-red-600 dark:text-red-400" onclick="ServerApp.invDelete('${esc(l.id)}', this)">Delete</button>
			</span>
		</div>`;
	},

	// The invite links of one role row (Member, a group, a server's own role)
	invRoleLinks(role) {
		if (!role) return '';
		const esc = t => this.invEsc(t), note = this.INV_NOTE;
		const mine = this.invData().links.filter(l => l.type === 'auto' && (l.give || []).includes(role) && !l.gone);
		const chips = mine.map(l => `<span class="${note}" title="${esc(l.text)}"><b>${esc(l.name)}</b> <code>${esc(l.url.replace('https://', ''))}</code> <button type="button" class="underline text-theme" onclick="ServerApp.invCopy('${esc(l.url)}', this)">Copy</button> <button type="button" class="underline text-theme" onclick="ServerApp.invEdit('${esc(l.id)}')">Change</button></span>`).join(' ');
		return `${chips} <button type="button" class="${this.INV_GREY}" onclick="ServerApp.invEdit(null, 'auto', '${esc(role)}')">${mine.length ? 'Add link' : 'Make invite'}</button>`;
	},

	// --- New members waiting (top of Discord access) ---
	invPersonHtml(p, full) {
		const esc = t => this.invEsc(t), note = this.INV_NOTE;
		const flags = [];
		if (p.unplaced) flags.push('the panel couldn\'t tell which invite they used');
		if (p.young) flags.push('came through an Auto member link with a too-new account');
		if (p.state === 'too_new') flags.push('account too new to apply');
		if (p.joins > 1) flags.push(`joined ${p.joins} times`);
		if ((p.denied_before || []).length) flags.push('denied before');
		if (p.mc_flag) flags.push(`their Minecraft name belongs to ${p.mc_flag}, who was denied`);
		const act = (a, label, cls = this.INV_GREY) => `<button type="button" class="${cls}" onclick="ServerApp.invAct('${esc(p.id)}', '${a}', this)">${label}</button>`;
		const primary = 'px-3 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold';
		const buttons = p.state === 'waiting' || p.state === 'too_new' || p.state === 'applying' ? act('approve', 'Approve', primary) + act('deny', 'Deny')
			: p.state === 'approved' ? act('undo', 'Undo approval') : p.state === 'denied' ? act('allow_again', 'Let them apply again') : '';
		return `<div class="py-2">
			<div class="flex flex-wrap items-start justify-between gap-2">
				<div class="min-w-0"><p class="text-sm text-gray-900 dark:text-white"><b>${esc(p.name)}</b> <span class="${note}">${esc({ waiting: 'waiting', too_new: 'waiting (account too new)', applying: 'answering the questions', onboarding: 'in Onboarding', approved: 'approved', denied: 'denied', member: 'joined' }[p.state] || p.state)}${p.member === false ? ', left the Discord' : ''}</span></p>
					<p class="${note}">${p.link ? 'Through ' + esc(p.link) + ' · ' : ''}Discord account ${p.age_days} days old${p.decided ? ` · ${p.decided.approve ? 'approved' : 'denied'} by ${esc(p.decided.by)}${p.decided.reason ? ': ' + esc(p.decided.reason) : ''}` : ''}</p>
					${flags.length ? `<p class="text-xs text-amber-600 dark:text-amber-400">⚠️ ${flags.map(esc).join('; ')}</p>` : ''}</div>
				<span class="flex flex-wrap gap-2">${buttons}</span>
			</div>
			${p.picks_first ? `<p class="${note}">Onboarding picks: ${esc(p.picks_first.join(', ') || 'none')}</p>` : ''}
			${(p.answers || []).length ? `<details class="mt-1"${full ? '' : ' open'}><summary class="${note} cursor-pointer">Their answers${p.answered_on ? ' (from ' + esc(p.answered_on) + ')' : ''}</summary>${p.answers.map(a => `<p class="text-sm mt-1"><b>${esc(a.q)}</b><br><span class="whitespace-pre-wrap break-words">${esc(a.a)}</span></p>`).join('')}</details>` : ''}
			${full ? `<details class="mt-1"><summary class="${note} cursor-pointer">History and privacy</summary>
				<ul class="${note} list-disc ml-5">${(p.history || []).map(h => `<li>${new Date(h.at * 1000).toLocaleString()}: ${esc(h.what)}</li>`).join('')}</ul>
				<p class="mt-1 flex flex-wrap gap-2">${act('forget', 'Delete their answers')}${act('forget_all', 'Forget everything about them')}${act('same', 'Same person as…')}</p></details>` : ''}
		</div>`;
	},

	invWaitingHtml() {
		const d = this.invData();
		if (!(d.waiting || []).length) return d.applying ? `<p class="${this.INV_NOTE} mb-3">${d.applying} new member${d.applying === 1 ? ' is' : 's are'} answering the questions.</p>` : '';
		return `<div class="rounded border border-amber-300 dark:border-amber-700 bg-amber-50 dark:bg-amber-900/20 p-3 mb-3">
			<p class="text-sm font-bold text-gray-900 dark:text-white">New members waiting for a moderator (${d.waiting.length})</p>
			<p class="${this.INV_NOTE}">Moderators can also press Approve or Deny on each request in Discord.</p>
			<div class="divide-y divide-amber-200 dark:divide-amber-800/60">${d.waiting.map(p => this.invPersonHtml(p, false)).join('')}</div>
		</div>`;
	},

	// --- Applicants, Other invites, invite messages, people ---
	invSectionsHtml() {
		const d = this.invData(), a = this.acc || {}, esc = t => this.invEsc(t), note = this.INV_NOTE, field = this.INV_FIELD, grey = this.INV_GREY;
		const h = t => `<p class="text-sm font-bold text-gray-900 dark:text-white mt-5 mb-1">${t}</p>`;
		const approval = d.links.filter(l => l.type === 'approve' || l.type === 'onboard');
		const others = d.links.filter(l => l.type === 'join' || (l.type === 'auto' && !(l.give || []).some(r => r === a.member_role || (a.groups || []).some(g => g.role === r) || Object.values(a.servers || {}).some(s => s.role === r))));
		const known = new Set(d.links.map(l => l.code));
		const adoptable = (a.invite_list || []).filter(i => !known.has(i.code));
		const intent = a.members_intent || {};
		const kinds = [['page', 'Join page only'], ['auto', 'Auto member link'], ['approve', 'Approve by hand link'], ['onboard', 'Onboarding + approve link'], ['join', 'Join only link']];
		return `<div class="mt-6 pt-4 border-t border-gray-200 dark:border-gray-700">
			<p class="text-base font-bold text-gray-900 dark:text-white">Invite links</p>
			<p class="${note} mb-2">Every way into your Discord. The bot tells which link each new member used and does what the link says. Join pages pick their Discord buttons from these links.${d.active ? '' : ' Make a link (and turn on Discord access) to start: members already in your Discord are never changed.'}</p>
			${intent.refused ? `<p class="text-sm text-amber-600 dark:text-amber-400 mb-2">Discord refused the <b>Server Members Intent</b>, which invite links need to see who joins: turn it on in the <a href="https://discord.com/developers/applications" target="_blank" rel="noopener" class="underline">Developer Portal</a> (Bot, Privileged Gateway Intents), then save the Discord bot settings.</p>` : (d.active ? '' : `<p class="${note} mb-2">Invite links need the <b>Server Members Intent</b>: turn it on in the Developer Portal (Bot, Privileged Gateway Intents) before making links.</p>`)}
			<div id="inv-editor"></div>
			${h('Applicants')}
			<p class="${note} mb-2">People who come through an approval link get only the Applicant role (make it see just your welcome channel in Discord) until a moderator approves them.</p>
			<div id="inv-applicants" class="space-y-2">
				<div class="flex flex-wrap items-center gap-2">${this.accRoleSelect('inv-a-role', d.applicant_role, 'id="inv-a-role"')}
					<button type="button" class="${grey}" onclick="ServerApp.invMakeApplicantRole(this)">Make an Applicant role</button>
					<button type="button" class="${grey}" onclick="ServerApp.invEdit(null, 'approve')">Make invite</button></div>
				<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${approval.map(l => this.invLinkRow(l)).join('') || `<p class="${note}">No approval links yet.</p>`}</div>
				<p class="${note}">Approve gives (empty: Member)</p>${this.invRoleChecks('inv-a-give', d.approve_give)}
				<p class="${note}">and takes away, besides Applicant</p>${this.invRoleChecks('inv-a-take', d.approve_take)}
				<p class="${note}">Moderators: who may press Approve and Deny (people with Administrator in Discord always may; panel admins here)</p>${this.invRoleChecks('inv-a-approvers', d.approvers)}
				<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
					<label class="${note} block">Moderators' channel: requests appear there, with Approve and Deny${this.invChannelSelect('inv-a-mod', d.mod_channel)}</label>
					<label class="${note} block">Apply to join button and private talks in${this.invChannelSelect('inv-a-apply', d.apply_channel)}<span class="block mt-1">${d.apply_message ? 'The button is posted.' : 'Usually #welcome.'} <button type="button" class="underline text-theme" onclick="ServerApp.invPostApply(this)">${d.apply_message ? 'Post it again' : 'Post the button'}</button></span></label>
					<label class="${note} block">Joins the panel can't place (two at once, the vanity link, while the panel was off)<select id="inv-a-unplaced" class="${field} w-full mt-1"><option value="approve" ${d.unplaced !== 'join' ? 'selected' : ''}>Wait for a moderator</option><option value="join" ${d.unplaced === 'join' ? 'selected' : ''}>Just join (nothing extra)</option></select></label>
					<label class="${note} block">Questions for people who joined another way<select id="inv-a-other" class="${field} w-full mt-1"><option value="">None (a moderator decides)</option>${approval.map(l => `<option value="${esc(l.id)}" ${l.id === d.other_link ? 'selected' : ''}>${esc(l.name)}'s</option>`).join('')}</select></label>
					<label class="${note} block">Remove applicants who never answer after (days, 0: never)<input id="inv-a-kick" type="number" min="0" max="365" value="${esc(d.kick_after_days)}" class="${field} w-full mt-1"></label>
					<label class="${note} block">Keep answers after a decision for (days)<input id="inv-a-keep" type="number" min="1" max="3650" value="${esc(d.answers_days)}" class="${field} w-full mt-1"></label>
				</div>
				<label class="flex items-start gap-2 text-sm"><input type="checkbox" id="inv-a-talk" ${d.talk ? 'checked' : ''} class="mt-1"> <span>Talk to them<br><span class="${note}">Adds a Talk to them button to each request: a private thread with the applicant in the Apply channel.</span></span></label>
				<button type="button" class="px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold" onclick="ServerApp.invSaveApplicants(this)">Save applicant settings</button>
				<p id="inv-a-msg" class="hidden text-sm"></p>
			</div>
			${h('Other invites')}
			<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${others.map(l => this.invLinkRow(l)).join('') || `<p class="${note}">None.</p>`}</div>
			<div class="flex flex-wrap items-center gap-2 mt-2">
				<button type="button" class="${grey}" onclick="ServerApp.invEdit(null, 'join')">Make a Join only link</button>
				${adoptable.length ? `<select id="inv-adopt" class="${field}">${adoptable.map(i => `<option value="${esc(i.code)}">${esc(i.code)}${i.channel_name ? ' (#' + esc(i.channel_name) + ')' : ''}${i.inviter ? ' by ' + esc(i.inviter) : ''} · used ${i.uses}</option>`).join('')}</select>
				<button type="button" class="${grey}" onclick="ServerApp.invEdit(null, 'join', null, document.getElementById('inv-adopt').value)">Manage this one</button>` : ''}
			</div>
			${h('Invite messages')}
			<p class="${note} mb-2">What <b>Send invite</b> (Join pages) writes. Placeholders: ${(d.placeholders || []).map(x => '<code>{' + esc(x) + '}</code>').join(' ')}. A line whose placeholder is empty is left out.</p>
			<details class="rounded border border-gray-200 dark:border-gray-700 p-2"><summary class="text-sm cursor-pointer">Change the messages</summary>
				${kinds.map(([k, label]) => { const t = (d.templates || {})[k] || {}; return `<div class="inv-tmpl mt-3" data-kind="${k}">
					<p class="text-sm font-bold">${label}${(d.custom_templates || []).includes(k) ? ` <button type="button" class="${note} underline" onclick="ServerApp.invResetTemplate('${k}')">Back to the built-in one</button>` : ''}</p>
					<input class="inv-t-subject ${field} w-full mt-1" maxlength="120" value="${esc(t.subject)}">
					<textarea class="inv-t-text ${field} w-full mt-1 font-mono" rows="6" maxlength="1500">${esc(t.text)}</textarea></div>`; }).join('')}
				<button type="button" class="mt-2 px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold" onclick="ServerApp.invSaveTemplates(this)">Save messages</button>
			</details>
			${h('People')}
			<details class="rounded border border-gray-200 dark:border-gray-700 p-2"><summary class="text-sm cursor-pointer">Everyone who joined through a link (${(d.people || []).length})</summary>
				<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${(d.people || []).map(p => this.invPersonHtml(p, true)).join('') || `<p class="${note}">Nobody yet.</p>`}</div>
			</details>
			<details class="rounded border border-gray-200 dark:border-gray-700 p-2 mt-2" ontoggle="if (this.open) ServerApp.invMembersWithout()"><summary class="text-sm cursor-pointer">Members from before without the Member role</summary>
				<p class="${note} mt-1">The panel never changes people who were in your Discord before invite links. Give them Member, or ask them to apply, one by one.</p>
				<div id="inv-without" class="${note}">Loading…</div>
			</details>
		</div>`;
	},

	// --- The link editor (new or change) ---
	invEdit(lid, type, role, adopt) {
		const d = this.invData(), esc = t => this.invEsc(t), note = this.INV_NOTE, field = this.INV_FIELD;
		const box = document.getElementById('inv-editor');
		if (!box) return;
		const l = lid ? d.links.find(x => x.id === lid) : { type: type || 'auto', give: role ? [role] : [], take: [], deny: 'kick',
			min_age_days: type === 'approve' || type === 'onboard' ? 30 : 0, reapply_days: null, questions: (d.default_questions || []).map(q => ({ ...q })), note: '',
			name: role ? `${this.invRoleName(role)} invite` : type === 'approve' ? 'Applicant invite' : type === 'onboard' ? 'Onboarding invite' : 'Invite' };
		if (!l) return;
		this.invEditing = { lid, adopt: adopt || null };
		const qs = [...(l.questions || [])];
		box.innerHTML = `<div class="rounded border-2 border-theme p-3 mb-3 space-y-2">
			<p class="text-sm font-bold text-gray-900 dark:text-white">${lid ? 'Change ' + esc(l.name) : adopt ? 'Manage ' + esc(adopt) : 'New invite link'}</p>
			<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
				<label class="${note} block">Name (only you see it)<input id="inv-e-name" maxlength="60" value="${esc(l.name)}" class="${field} w-full mt-1"></label>
				<label class="${note} block">What it does<select id="inv-e-type" class="${field} w-full mt-1" onchange="ServerApp.invEditShow()">${this.INV_TYPES.map(([v, label, help]) => `<option value="${v}" ${l.type === v ? 'selected' : ''} title="${esc(help)}">${label}: ${esc(help)}</option>`).join('')}</select></label>
			</div>
			<div id="inv-e-give-box"><p class="${note}">It gives (Auto member: straight away; approval links: when approved; empty: Member)</p>${this.invRoleChecks('inv-e-give', l.give)}</div>
			<div class="inv-e-approval space-y-2">
				<p class="${note}">Approve takes away, besides Applicant</p>${this.invRoleChecks('inv-e-take', l.take)}
				<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
					<label class="${note} block">Deny<select id="inv-e-deny" class="${field} w-full mt-1"><option value="kick" ${l.deny === 'kick' ? 'selected' : ''}>Kicks them</option><option value="ban" ${l.deny === 'ban' ? 'selected' : ''}>Bans them</option><option value="keep" ${l.deny === 'keep' ? 'selected' : ''}>Leaves them as applicants</option></select></label>
					<label class="${note} block">After a denial, they may apply again<select id="inv-e-reapply" class="${field} w-full mt-1" onchange="document.getElementById('inv-e-reapply-days').classList.toggle('hidden', this.value !== 'days')"><option value="never" ${l.reapply_days ? '' : 'selected'}>Never (a moderator can let them)</option><option value="days" ${l.reapply_days ? 'selected' : ''}>After some days</option></select>
						<input id="inv-e-reapply-days" type="number" min="1" max="3650" value="${esc(l.reapply_days || 30)}" class="${field} w-full mt-1 ${l.reapply_days ? '' : 'hidden'}"></label>
				</div>
				<p class="${note}">Questions (Apply to join): up to 5, answered once, in Discord or on a join page. Nobody is let in by their answers: a moderator reads them.${lid || adopt ? '' : ' New links start with your default questions.'}</p>
				<div id="inv-e-qs" class="space-y-2">${this.invQuestionRows(qs)}</div>
				<div class="flex flex-wrap gap-x-3 gap-y-1"><button type="button" class="${note} underline" onclick="ServerApp.invFillQuestions('default')">Use my default questions</button>
					<button type="button" class="${note} underline" onclick="ServerApp.invFillQuestions('suggested')">Use the suggested questions</button>
					<button type="button" class="${note} underline" onclick="ServerApp.invSaveDefaultQuestions(this)">Save these as my default for new links</button>
					<span id="inv-e-qmsg" class="${note}"></span></div>
			</div>
			<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
				<label class="${note} block">Only Discord accounts at least this many days old (younger: a moderator decides)<input id="inv-e-age" type="number" min="0" max="365" value="${esc(l.min_age_days || 0)}" class="${field} w-full mt-1"></label>
				<label class="${note} block">Shown under the join page button (optional)<input id="inv-e-note" maxlength="200" value="${esc(l.note)}" class="${field} w-full mt-1"></label>
				${lid || adopt ? '' : `<label class="${note} block">Opens the channel${this.invChannelSelect('inv-e-channel', '', 'The best one for it')}</label>
				<label class="${note} block">Ends<select id="inv-e-days" class="${field} w-full mt-1"><option value="0">Never</option>${[1, 2, 3, 5, 7].map(n => `<option value="${n}">After ${n} day${n === 1 ? '' : 's'}</option>`).join('')}</select></label>
				<label class="${note} block">Uses (0: no limit, up to 100)<input id="inv-e-uses" type="number" min="0" max="100" value="0" class="${field} w-full mt-1"></label>`}
			</div>
			<p id="inv-e-msg" class="hidden text-sm text-red-500"></p>
			<div class="flex flex-wrap gap-2"><button type="button" class="px-4 py-2 rounded text-sm bg-theme hover-bg-theme text-white font-bold" onclick="ServerApp.invSave(this)">${lid ? 'Save link' : adopt ? 'Manage it' : 'Make the link'}</button>
				<button type="button" class="${this.INV_GREY}" onclick="document.getElementById('inv-editor').innerHTML = ''">Cancel</button></div>
		</div>`;
		this.invEditShow();
		box.scrollIntoView({ behavior: 'smooth', block: 'center' });
	},

	// Five question rows (empty ones are left out when saved)
	invQuestionRows(list) {
		const esc = t => this.invEsc(t), field = this.INV_FIELD;
		const qs = [...(list || [])].slice(0, 5);
		while (qs.length < 5) qs.push({ label: '', style: 'short', required: true, hint: '' });
		return qs.map((q, i) => `<div class="inv-e-q flex flex-wrap items-center gap-2"><input class="inv-q-label ${field} flex-1 min-w-[12rem]" maxlength="45" value="${esc(q.label)}" placeholder="Question ${i + 1} (up to 45 characters)">
					<select class="inv-q-style ${field}"><option value="short" ${q.style !== 'paragraph' ? 'selected' : ''}>Short answer</option><option value="paragraph" ${q.style === 'paragraph' ? 'selected' : ''}>Long answer</option></select>
					<label class="inline-flex items-center gap-1 text-sm"><input type="checkbox" class="inv-q-req" ${q.required !== false ? 'checked' : ''}> Required</label>
					<input class="inv-q-hint ${field} w-full md:w-56" maxlength="100" value="${esc(q.hint || '')}" placeholder="Hint (optional)"></div>`).join('');
	},

	invEditorQuestions() {
		return [...document.querySelectorAll('#inv-editor .inv-e-q')].map(q => ({ label: q.querySelector('.inv-q-label').value.trim(), style: q.querySelector('.inv-q-style').value,
			required: q.querySelector('.inv-q-req').checked, hint: q.querySelector('.inv-q-hint').value.trim() })).filter(q => q.label);
	},

	invFillQuestions(which) {
		const d = this.invData(), box = document.getElementById('inv-e-qs');
		if (box) box.innerHTML = this.invQuestionRows(which === 'suggested' ? d.suggested_questions : d.default_questions);
	},

	// Saved without redrawing Discord access, so the link being made stays as it is
	async invSaveDefaultQuestions(button) {
		const m = document.getElementById('inv-e-qmsg');
		button.disabled = true;
		const res = await fetch('/api/settings/discord-access/applicants', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ default_questions: this.invEditorQuestions() }) });
		button.disabled = false;
		if (!res.ok) { if (m) { m.className = 'text-xs text-red-500'; m.textContent = await this.apiError(res); } return; }
		const d = await res.json();
		if (d && d.invite_links && this.acc && this.acc.invite_links) this.acc.invite_links.default_questions = d.invite_links.default_questions;
		if (m) { m.className = 'text-xs text-green-600 dark:text-green-400'; m.textContent = 'Saved: new links start with these.'; }
	},

	invEditShow() {
		const t = (document.getElementById('inv-e-type') || {}).value;
		document.querySelectorAll('.inv-e-approval').forEach(e => e.classList.toggle('hidden', t !== 'approve' && t !== 'onboard'));
		const give = document.getElementById('inv-e-give-box');
		if (give) give.classList.toggle('hidden', t === 'join');
	},

	invEditorValues() {
		const box = document.getElementById('inv-editor'), v = id => (document.getElementById(id) || { value: '' }).value;
		const type = v('inv-e-type');
		const out = { name: v('inv-e-name').trim(), type, give: type === 'join' ? [] : this.invPicked(box, 'inv-e-give'),
			take: this.invPicked(box, 'inv-e-take'), deny: v('inv-e-deny') || 'kick', min_age_days: parseInt(v('inv-e-age') || '0', 10) || 0,
			reapply_days: v('inv-e-reapply') === 'days' ? parseInt(v('inv-e-reapply-days') || '30', 10) : null, note: v('inv-e-note').trim(),
			questions: this.invEditorQuestions() };
		if (document.getElementById('inv-e-channel')) Object.assign(out, { channel: v('inv-e-channel'), days: parseInt(v('inv-e-days') || '0', 10), uses: parseInt(v('inv-e-uses') || '0', 10) || 0 });
		return out;
	},

	async invRequest(method, url, body, button, msgId) {
		if (button) button.disabled = true;
		const res = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: body === undefined ? undefined : JSON.stringify(body) });
		if (button) button.disabled = false;
		if (!res.ok) {
			const text = await this.apiError(res);
			const el = msgId && document.getElementById(msgId);
			if (el) { el.className = 'text-sm text-red-500'; el.textContent = text; } else alert(text);
			return null;
		}
		const d = await res.json();
		if (d && d.invite_links) {
			this.acc = { ...this.acc, ...d, groups: (this.acc || {}).groups || d.groups, servers: (this.acc || {}).servers || d.servers };
			this.acc.invite_links = d.invite_links;
			this.acc.invite_list = d.invite_list;
			this.renderDiscordAccess();
		}
		return d;
	},

	async invSave(button) {
		const e = this.invEditing || {};
		const body = this.invEditorValues();
		const d = e.lid ? await this.invRequest('PUT', `/api/settings/discord-access/links/${encodeURIComponent(e.lid)}`, body, button, 'inv-e-msg')
			: await this.invRequest('POST', '/api/settings/discord-access/links', e.adopt ? { ...body, adopt: e.adopt } : body, button, 'inv-e-msg');
		if (d) this.invEditing = null;
	},

	async invRemake(lid, button) {
		if (!await rpConfirm('Make a fresh Discord invite with the same settings? The old invite stops working; join pages show the new one.')) return;
		await this.invRequest('POST', `/api/settings/discord-access/links/${encodeURIComponent(lid)}/remake`, {}, button);
	},

	async invDelete(lid, button) {
		const l = this.invData().links.find(x => x.id === lid) || {};
		const pages = (l.pages || []).length ? ` It's on ${l.pages.length} join page${l.pages.length === 1 ? '' : 's'}, which then show no invite on that button.` : '';
		if (!await rpConfirm(`Delete ${l.name || 'this link'}? The invite stops working in Discord too.${pages}`)) return;
		await this.invRequest('DELETE', `/api/settings/discord-access/links/${encodeURIComponent(lid)}`, undefined, button);
	},

	async invMakeApplicantRole(button) {
		const name = await rpPrompt('Name of the new Discord role:', 'Applicant');
		if (!name) return;
		button.disabled = true;
		const res = await fetch('/api/settings/discord-access/role', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) });
		button.disabled = false;
		if (!res.ok) { alert(await this.apiError(res)); return; }
		const r = await res.json();
		this.acc.roles = [...(this.acc.roles || []), r];
		await this.invRequest('PUT', '/api/settings/discord-access/applicants', { applicant_role: r.id }, null, 'inv-a-msg');
		alert(`Made the role ${r.name}. In Discord, let it see only your welcome channel (Server Settings, Roles, and each channel's permissions).`);
	},

	invApplicantValues() {
		const box = document.getElementById('inv-applicants'), v = id => (document.getElementById(id) || { value: '' }).value.trim();
		return { applicant_role: v('inv-a-role'), approve_give: this.invPicked(box, 'inv-a-give'), approve_take: this.invPicked(box, 'inv-a-take'),
			approvers: this.invPicked(box, 'inv-a-approvers'), mod_channel: v('inv-a-mod'), apply_channel: v('inv-a-apply'),
			unplaced: v('inv-a-unplaced') || 'approve', other_link: v('inv-a-other'), kick_after_days: parseInt(v('inv-a-kick') || '0', 10) || 0,
			answers_days: parseInt(v('inv-a-keep') || '90', 10) || 90, talk: document.getElementById('inv-a-talk').checked };
	},

	async invSaveApplicants(button) {
		const d = await this.invRequest('PUT', '/api/settings/discord-access/applicants', this.invApplicantValues(), button, 'inv-a-msg');
		if (d) { const m = document.getElementById('inv-a-msg'); if (m) { m.className = 'text-sm text-green-600 dark:text-green-400'; m.textContent = 'Saved.'; } this.loadDiscordSettings(); }
	},

	async invPostApply(button) {
		const channel = (document.getElementById('inv-a-apply') || {}).value;
		if (!channel) { alert('Choose the channel for the Apply to join button first.'); return; }
		await this.invRequest('POST', '/api/settings/discord-access/apply-button', { channel }, button, 'inv-a-msg');
	},

	async invAct(did, action, button) {
		const body = { action };
		if (action === 'deny') {
			const reason = await rpPrompt('Deny: why? (only moderators see it; optional)', '');
			if (reason === null) return;
			body.reason = reason;
		} else if (action === 'forget_all') {
			if (!await rpConfirm('Forget everything about them? If they were denied, they could apply again.')) return;
		} else if (action === 'forget') {
			if (!await rpConfirm('Delete their answers?')) return;
		} else if (action === 'same') {
			const other = await rpPrompt('The other Discord account\'s ID (Developer Mode in Discord, right-click them, Copy User ID):', '');
			if (!other) return;
			body.other = other.trim();
		} else if (action === 'undo') {
			if (!await rpConfirm('Undo the approval? Their roles are taken back and they wait for a moderator again.')) return;
		}
		if (button && button.dataset.name) body.name = button.dataset.name;
		const d = await this.invRequest('POST', `/api/settings/discord-access/people/${encodeURIComponent(did)}`, body, button);
		if (d && (action === 'give_member' || action === 'ask_to_apply')) this.invMembersWithout();
	},

	async invMembersWithout() {
		const box = document.getElementById('inv-without');
		if (!box) return;
		const esc = t => this.invEsc(t);
		box.textContent = 'Loading…';
		const res = await fetch('/api/settings/discord-access/members-without-role');
		if (!res.ok) { box.textContent = await this.apiError(res); return; }
		const d = await res.json();
		box.innerHTML = d.members.length ? `<div class="divide-y divide-gray-100 dark:divide-gray-700/60">${d.members.map(m => `<div class="py-2 flex flex-wrap items-center justify-between gap-2">
			<span class="text-sm text-gray-900 dark:text-white"><b>${esc(m.name)}</b> <span class="${this.INV_NOTE}">${m.joined ? 'joined ' + new Date(m.joined * 1000).toLocaleDateString() : ''}${m.roles.length ? ' · ' + m.roles.map(esc).join(', ') : ''}</span></span>
			<span class="flex flex-wrap gap-2"><button type="button" class="${this.INV_GREY}" data-name="${esc(m.name)}" onclick="ServerApp.invAct('${esc(m.id)}', 'give_member', this)">Give Member</button>
			<button type="button" class="${this.INV_GREY}" data-name="${esc(m.name)}" onclick="ServerApp.invAct('${esc(m.id)}', 'ask_to_apply', this)">Ask to apply</button></span></div>`).join('')}</div>`
			: 'Everyone has the Member role.';
	},

	async invSaveTemplates(button) {
		const templates = {};
		document.querySelectorAll('.inv-tmpl').forEach(div => {
			const k = div.dataset.kind, t = (this.invData().default_templates || {})[k] || {};
			const subject = div.querySelector('.inv-t-subject').value.trim(), text = div.querySelector('.inv-t-text').value.trim();
			if (subject !== t.subject || text !== t.text) templates[k] = { subject, text };
		});
		await this.invRequest('PUT', '/api/settings/discord-access/applicants', { templates }, button);
	},

	async invResetTemplate(kind) {
		const templates = {};
		document.querySelectorAll('.inv-tmpl').forEach(div => {
			const k = div.dataset.kind, t = (this.invData().default_templates || {})[k] || {};
			const subject = div.querySelector('.inv-t-subject').value.trim(), text = div.querySelector('.inv-t-text').value.trim();
			if (k !== kind && (subject !== t.subject || text !== t.text)) templates[k] = { subject, text };
		});
		await this.invRequest('PUT', '/api/settings/discord-access/applicants', { templates });
	},

	// --- Join pages: the two Discord buttons ---
	joinDiscordHtml(key, id, s) {
		const esc = t => this.invEsc(t), note = this.INV_NOTE, field = this.INV_FIELD;
		const disc = s.discord || { buttons: {}, choices: [], channel: '' };
		this.joinDisc = this.joinDisc || {};
		this.joinDisc[key] = disc;
		const groups = [['server', 'Opens this server'], ['member', 'Member'], ['role', 'Other roles'], ['applicant', 'Applicant (a moderator approves)'], ['other', 'Other']];
		const select = (b, row) => {
			const opts = groups.map(([g, label]) => {
				const rows = disc.choices.filter(c => c.group === g);
				return rows.length ? `<optgroup label="${esc(label)}">${rows.map(c => `<option value="${esc(c.id)}" ${row.link === c.id ? 'selected' : ''} ${c.gone ? 'disabled' : ''}>${esc(c.name)}: ${esc(c.text)}</option>`).join('')}</optgroup>` : '';
			}).join('');
			return `<select id="join-db-link-${b}-${id}" class="${field} w-full mt-1" onchange="ServerApp.joinDiscordPick('${esc(key)}', '${b}')">
				<option value="">Pick an invite link…</option>${opts}<option value="custom" ${row.link === 'custom' ? 'selected' : ''}>Custom link…</option><option value="make">Make a link for this…</option></select>
				<input id="join-db-url-${b}-${id}" maxlength="80" value="${esc(row.url || '')}" placeholder="https://discord.gg/abc123" class="${field} w-full mt-1 ${row.link === 'custom' ? '' : 'hidden'}">`;
		};
		const one = (b, title, help, placeholder) => {
			const row = (disc.buttons || {})[b] || {};
			return `<div class="mt-2"><label class="flex items-start gap-2 text-sm cursor-pointer"><input type="checkbox" id="join-db-on-${b}-${id}" ${row.on ? 'checked' : ''} class="mt-1"><span><b class="text-gray-900 dark:text-white">${title}</b><br><span class="${note}">${help}</span></span></label>
				<div class="ml-6 grid grid-cols-1 md:grid-cols-2 gap-2"><label class="${note} block">Button says<input id="join-db-label-${b}-${id}" maxlength="40" value="${esc(row.label || '')}" placeholder="${esc(placeholder)}" class="${field} w-full mt-1"></label>
				<label class="${note} block">Invite link${select(b, row)}</label></div></div>`;
		};
		return `<div class="rounded border border-gray-200 dark:border-gray-700 p-3">
			<p class="font-bold text-sm text-gray-900 dark:text-white">Discord buttons</p>
			<p class="${note}">Picked from the invite links under Panel Settings, Discord, Discord access. Visitors signed in with Discord who are already in your Discord get the channel straight away; applicants see that a moderator will look at their request.</p>
			${one('server', 'Our Discord server', 'The community\'s Discord.', 'Join our Discord')}
			${one('channel', 'This server\'s channel', 'Its own channel in your Discord' + (disc.channel ? ` (#${esc(disc.channel)})` : '') + '.', disc.channel ? `Join #${disc.channel} on Discord` : 'Join our channel on Discord')}
		</div>`;
	},

	// --- Join pages: the page's own link button (1.38.8), picked from the same invite links ---
	joinLinkPickHtml(key, id, s, p) {
		const esc = t => this.invEsc(t), field = this.INV_FIELD;
		const choices = ((s.discord || {}).choices || []);
		const cur = p.link_invite || (p.link_url ? 'custom' : '');
		const known = !p.link_invite || choices.some(c => c.id === p.link_invite && !c.gone);
		const groups = [['server', 'Opens this server'], ['member', 'Member'], ['role', 'Other roles'], ['applicant', 'Applicant (a moderator approves)'], ['other', 'Other']];
		const opts = groups.map(([g, label]) => {
			const rows = choices.filter(c => c.group === g);
			return rows.length ? `<optgroup label="${esc(label)}">${rows.map(c => `<option value="${esc(c.id)}" ${cur === c.id ? 'selected' : ''} ${c.gone ? 'disabled' : ''}>${esc(c.name)}: ${esc(c.text)}</option>`).join('')}</optgroup>` : '';
		}).join('');
		return `<select id="join-link-pick-${id}" class="${field} w-full mt-1" onchange="ServerApp.joinLinkPick('${esc(key)}')">
			<option value="">No link</option>${opts}${known ? '' : `<option value="${esc(p.link_invite)}" selected disabled>That invite link is gone: pick another</option>`}
			<option value="custom" ${cur === 'custom' ? 'selected' : ''}>Custom link (a website or another invite)…</option><option value="make">Make an invite link for this…</option></select>
			<input id="join-link-url-${id}" maxlength="300" value="${esc(p.link_url)}" placeholder="https://..." class="${field} w-full mt-1 ${cur === 'custom' ? '' : 'hidden'}">`;
	},

	async joinLinkPick(key) {
		const id = this.joinId(key), sel = document.getElementById(`join-link-pick-${id}`);
		if (sel.value === 'make') {
			sel.value = '';
			if (await rpConfirm('Make the link under Panel Settings, Discord, Discord access (its role rows and Applicants), then pick it here. Go there now?')) this.openPanelSettings('discord-access');
		}
		document.getElementById(`join-link-url-${id}`).classList.toggle('hidden', sel.value !== 'custom');
	},

	joinLinkValues(key) {
		const id = this.joinId(key), sel = document.getElementById(`join-link-pick-${id}`), url = document.getElementById(`join-link-url-${id}`);
		if (!sel) return { link_url: url ? url.value.trim() : '' };
		const opt = sel.selectedOptions[0], v = !opt || opt.disabled || sel.value === 'make' ? '' : sel.value;
		return { link_invite: v === 'custom' ? '' : v, link_url: v === 'custom' ? url.value.trim() : '' };
	},

	async joinDiscordPick(key, b) {
		const id = this.joinId(key), sel = document.getElementById(`join-db-link-${b}-${id}`);
		if (sel.value === 'make') {
			sel.value = '';
			if (await rpConfirm('Make the link under Panel Settings, Discord, Discord access (its role rows and Applicants), then pick it here. Go there now?')) this.openPanelSettings('discord-access');
			return;
		}
		document.getElementById(`join-db-url-${b}-${id}`).classList.toggle('hidden', sel.value !== 'custom');
		if (sel.value) document.getElementById(`join-db-on-${b}-${id}`).checked = true;
	},

	joinDiscordValues(key) {
		const id = this.joinId(key), el = n => document.getElementById(`join-db-${n}-${id}`);
		if (!el('on-server')) return {};
		const row = b => ({ on: el(`on-${b}`).checked, label: el(`label-${b}`).value.trim(), link: el(`link-${b}`).value === 'make' ? '' : el(`link-${b}`).value,
			url: el(`url-${b}`).value.trim() });
		return { discord_buttons: { server: row('server'), channel: row('channel') } };
	},

	// --- Send invite ---
	// The server's own route (admins and accounts with its Players permission); a node's server has
	// its route on the master, where join pages and invite links live
	sendInviteUrl(member, server) {
		const s = encodeURIComponent(server);
		return member && member !== 'local' ? `/api/cluster/nodes/${encodeURIComponent(member)}/servers/${s}/send-invite` : `/api/servers/${s}/send-invite`;
	},

	async sendInviteOpen(member, server) {
		const res = await fetch(this.sendInviteUrl(member, server));
		if (!res.ok) { alert(await this.apiError(res)); return; }
		const info = await res.json();
		this.sendInv = { member, server, choices: info.choices || [], page: info.page || {}, via: 'email', template: null };
		let el = document.getElementById('send-invite-overlay');
		if (!el) {
			el = document.createElement('div');
			el.id = 'send-invite-overlay';
			el.className = 'fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4';
			document.body.appendChild(el);
		}
		this.sendInviteRender();
		this.sendInvitePreview(true);
	},

	sendInviteRender() {
		const st = this.sendInv, esc = t => this.invEsc(t), note = this.INV_NOTE, field = this.INV_FIELD;
		const el = document.getElementById('send-invite-overlay');
		const groups = [['server', 'Opens this server'], ['member', 'Member (let in straight away)'], ['role', 'Other roles'], ['applicant', 'A moderator approves'], ['other', 'Other']];
		const opts = groups.map(([g, label]) => { const rows = st.choices.filter(c => c.group === g); return rows.length ? `<optgroup label="${esc(label)}">${rows.map(c => `<option value="${esc(c.id)}">${esc(c.name)}: ${esc(c.text)}</option>`).join('')}</optgroup>` : ''; }).join('');
		const via = (v, label) => `<label class="inline-flex items-center gap-1 text-sm"><input type="radio" name="si-via" value="${v}" ${st.via === v ? 'checked' : ''} onchange="ServerApp.sendInv.via = this.value; ServerApp.sendInviteVia()"> ${label}</label>`;
		el.innerHTML = `<div class="bg-white dark:bg-gray-800 rounded-lg shadow-xl max-w-2xl w-full p-5 text-sm text-gray-800 dark:text-gray-200 max-h-[90vh] overflow-y-auto">
			<h3 class="font-bold text-lg mb-2 text-gray-900 dark:text-white">Send invite: ${esc(st.server)}</h3>
			<div class="grid grid-cols-1 md:grid-cols-2 gap-3">
				<label class="${note} block">What to send<select id="si-what" class="${field} w-full mt-1" onchange="ServerApp.sendInvitePreview(true)"><option value="page">The join page${st.page.enabled ? '' : ' (this server has none yet)'}</option>${opts}</select></label>
				<label class="${note} block">Their name (optional)<input id="si-name" maxlength="40" class="${field} w-full mt-1" oninput="ServerApp.sendInvitePreviewSoon()"></label>
			</div>
			<p class="mt-3 flex flex-wrap gap-4">${via('email', 'Email')}${via('discord', 'Discord message')}${via('copy', 'Copy it')}</p>
			<label id="si-to-box" class="${note} block mt-2"><span id="si-to-label">Their email address</span><input id="si-to" maxlength="120" class="${field} w-full mt-1"></label>
			<label class="${note} block mt-3">Subject<input id="si-subject" maxlength="120" class="${field} w-full mt-1" oninput="ServerApp.sendInvitePreviewSoon()"></label>
			<label class="${note} block mt-2">Message (placeholders like <code>{name}</code> are filled in below)<textarea id="si-text" rows="8" maxlength="1500" class="${field} w-full mt-1 font-mono" oninput="ServerApp.sendInvitePreviewSoon()"></textarea></label>
			${this.isAdmin() ? `<label class="inline-flex items-center gap-1 text-sm mt-1"><input type="checkbox" id="si-save"> Use this message for ${esc(st.server)} from now on</label>` : ''}
			<p class="${note} mt-3">What they get:</p>
			<pre id="si-preview" class="text-sm bg-gray-100 dark:bg-gray-900 rounded p-2 whitespace-pre-wrap break-words max-h-64 overflow-auto"></pre>
			<p id="si-omitted" class="${note} mt-1"></p>
			<p id="si-msg" class="hidden text-sm mt-2"></p>
			<div class="mt-3 flex flex-wrap justify-end gap-2">
				<button class="${this.INV_GREY}" onclick="document.getElementById('send-invite-overlay').remove()">Close</button>
				<button id="si-send" class="bg-theme hover-bg-theme text-white px-4 py-2 rounded font-bold" onclick="ServerApp.sendInviteSend(this)">Open in my email app</button>
			</div>
		</div>`;
		this.sendInviteVia();
	},

	sendInviteVia() {
		const v = this.sendInv.via;
		document.getElementById('si-to-box').classList.toggle('hidden', v === 'copy');
		document.getElementById('si-to-label').textContent = v === 'discord' ? 'Their Discord username (they must be in your Discord)' : 'Their email address';
		document.getElementById('si-send').textContent = { email: 'Open in my email app', discord: 'Send in Discord', copy: 'Copy message' }[v];
	},

	sendInvitePreviewSoon() {
		clearTimeout(this.sendInvTimer);
		this.sendInvTimer = setTimeout(() => this.sendInvitePreview(false), 400);
	},

	sendInviteBody(fresh) {
		const st = this.sendInv, v = id => document.getElementById(id).value;
		const body = { member: st.member, server: st.server, what: v('si-what'), name: v('si-name').trim() };
		if (!fresh) Object.assign(body, { subject: v('si-subject'), text: v('si-text') });
		return body;
	},

	async sendInvitePreview(fresh) {
		const res = await fetch(this.sendInviteUrl(this.sendInv.member, this.sendInv.server), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(this.sendInviteBody(fresh)) });
		const msg = document.getElementById('si-msg');
		if (!res.ok) { msg.className = 'text-sm text-red-500 mt-2'; msg.textContent = await this.apiError(res); return; }
		msg.className = 'hidden';
		const d = await res.json();
		if (fresh) { document.getElementById('si-subject').value = d.template.subject; document.getElementById('si-text').value = d.template.text; }
		document.getElementById('si-preview').textContent = (d.subject ? d.subject + '\n\n' : '') + d.text;
		document.getElementById('si-omitted').textContent = (d.omitted || []).length ? 'Left out: ' + d.omitted.join('; ') + '.' : '';
	},

	async sendInviteSend(button) {
		const st = this.sendInv, msg = document.getElementById('si-msg');
		const body = { ...this.sendInviteBody(false), send: true, via: st.via, to: document.getElementById('si-to').value.trim(), save_for_server: !!(document.getElementById('si-save') || {}).checked };
		button.disabled = true;
		const res = await fetch(this.sendInviteUrl(st.member, st.server), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		button.disabled = false;
		if (!res.ok) { msg.className = 'text-sm text-red-500 mt-2'; msg.textContent = await this.apiError(res); return; }
		const d = await res.json();
		document.getElementById('si-preview').textContent = (d.subject ? d.subject + '\n\n' : '') + d.text;
		msg.className = 'text-sm text-green-600 dark:text-green-400 mt-2';
		if (st.via === 'email') {
			window.location.href = `mailto:${encodeURIComponent(d.to)}?subject=${encodeURIComponent(d.subject)}&body=${encodeURIComponent(d.text)}`;
			msg.textContent = 'Your email app opened with the message. Press Send there.';
		} else if (st.via === 'discord') {
			msg.textContent = 'Sent as a Discord message.';
		} else {
			const all = (d.subject ? d.subject + '\n\n' : '') + d.text;
			if (navigator.clipboard && window.isSecureContext) { try { await navigator.clipboard.writeText(all); msg.textContent = 'Copied. Paste it wherever you like.'; } catch (e) { msg.textContent = 'Select the message above and copy it.'; } }
			else msg.textContent = 'Select the message above and copy it.';
		}
	},
});
