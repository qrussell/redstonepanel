// Community page (1.38): the admin's side of core/community.py. Its own page in the sidebar.
// The public page is GET /join/_community on the join site. Loaded after app.js.
Object.assign(ServerApp, {
	communityData: null,
	communityNote: null,

	joinTab: 'pages',

	// Join pages / Public pages has two tabs: the servers' join pages, and the Community page
	setJoinTab(tab) {
		this.joinTab = tab;
		this.renderJoinTabs();
		if (tab === 'community') this.loadCommunity(); else this.renderJoin();
	},

	renderJoinTabs() {
		const el = document.getElementById('join-tabs');
		if (!el) return;
		const tab = (id, label) => `<button onclick="ServerApp.setJoinTab('${id}')" class="px-4 py-2 text-sm font-bold border-b-2 ${this.joinTab === id ? 'border-red-500 text-gray-900 dark:text-white' : 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-800 dark:hover:text-white'}">${label}</button>`;
		el.innerHTML = tab('pages', 'Server join pages') + tab('community', 'Community page');
		const name = this.PAGES_NAME;
		const t = document.getElementById('join-title');
		if (t && t.firstChild) t.firstChild.textContent = name + ' ';
		const b = document.getElementById('btn-join');
		if (b) b.innerHTML = `<span class="rp-ico">🔗</span> <span class="rp-s">${this.escapeHtml(name.split(' ').pop().replace(/^./, c => c.toUpperCase()))}</span><span class="rp-l">${this.escapeHtml(name)}</span>`;
	},

	async loadCommunity() {
		const body = document.getElementById('join-body');
		if (!this.communityData) body.innerHTML = '<p class="text-gray-500">Loading...</p>';
		try {
			const res = await fetch('/api/community');
			if (!res.ok) throw new Error(await this.apiError(res));
			this.communityData = await res.json();
		} catch (e) {
			body.innerHTML = `<p class="text-red-500">Couldn't load the community page settings: ${this.escapeHtml(e.message)}</p>`;
			return;
		}
		this.renderCommunity();
	},

	async communityDiscordPick() {
		const sel = document.getElementById('cm-discord-link');
		if (sel.value === 'make') {
			sel.value = '';
			if (await rpConfirm('Make the link under Panel Settings, Discord, Discord access (its role rows and Applicants), then pick it here. Go there now?')) this.openPanelSettings('discord-access');
		}
		document.getElementById('cm-discord').classList.toggle('hidden', sel.value !== 'custom');
	},

	renderCommunity() {
		const d = this.communityData, c = d.settings, esc = t => this.escapeHtml(String(t ?? ''));
		const card = 'bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4';
		const h = 'text-lg font-bold text-gray-900 dark:text-white mb-2';
		const note = 'text-xs text-gray-500 dark:text-gray-400';
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white w-full';
		const box = (id, on, title, hint) => `<label class="flex items-start gap-2 mb-2 text-sm cursor-pointer min-h-[44px] md:min-h-0"><input type="checkbox" id="cm-${id}" ${on ? 'checked' : ''} class="mt-1"><span><b class="text-gray-900 dark:text-white">${title}</b>${hint ? `<br><span class="${note}">${hint}</span>` : ''}</span></label>`;
		const opts = (map, cur) => Object.entries(map).map(([k, v]) => `<option value="${esc(k)}" ${k === cur ? 'selected' : ''}>${esc(v)}</option>`).join('');
		const warn = t => `<p class="text-sm p-3 rounded bg-yellow-100 dark:bg-yellow-900/40 text-yellow-800 dark:text-yellow-200 border border-yellow-300 dark:border-yellow-700">${t}</p>`;
		const msg = this.communityNote ? `<p class="text-sm ${this.communityNote.ok ? 'text-green-700 dark:text-green-400' : 'text-red-500'} mt-2">${esc(this.communityNote.text)}</p>` : '';
		const tun = d.address.tunnel, game = d.address.game_host, sy = d.sync;
		const clash = game && [tun.join_host, tun.panel_host, tun.host].includes(game);
		const gameWarn = clash ? warn(`<b>${esc(game)}</b> is the name players type in Minecraft, and a Cloudflare Tunnel name has a proxied record that would stop the game ports working. Use another name for the tunnel, or serve this page on 443 through HAProxy (way B below).`) : '';
		const status = !d.join_on ? warn('The join pages are off, and the Community page is served by them. Turn them on under <b>Join pages</b> first.')
			: !d.running ? warn('The join pages are on but not running. See <b>Join pages</b>.') : '';
		const link = d.url ? `<p class="${note} mt-2">Public address: <a class="underline" href="${esc(d.url)}" target="_blank" rel="noopener">${esc(d.url)}</a></p>` : '';
		const servers = d.servers.length ? d.servers.map(s => `<label class="flex items-center gap-2 text-sm min-h-[44px] md:min-h-0"><input type="checkbox" class="cm-server" value="${esc(s.key)}" ${!c.servers.length || c.servers.includes(s.key) ? 'checked' : ''} ${s.open ? '' : 'disabled'}> ${esc(s.title)}${s.open ? '' : ` <span class="${note}">(its join page needs sign-in, so it is not shown)</span>`}</label>`).join('')
			: `<p class="${note}">No join page is on and listed yet. Turn one on under <b>Join pages</b>, and leave "Unlisted" off.</p>`;
		const channel = d.channels.length
			? `<select id="cm-channel" class="${field}"><option value="">Pick a channel</option>${d.channels.map(ch => `<option value="${esc(ch.id)}" ${ch.id === c.announce_channel ? 'selected' : ''}>#${esc(ch.name)}</option>`).join('')}</select>`
			: `<input id="cm-channel" class="${field} font-mono" inputmode="numeric" value="${esc(c.announce_channel)}" placeholder="Channel ID">`;
		// 1.38.8: the Discord invite is picked like a join page's Discord buttons (invites.js)
		const dlink = c.discord_link || (c.discord_url ? 'custom' : ''), choices = d.invite_choices || [];
		const groups = [['member', 'Member'], ['role', 'Other roles'], ['applicant', 'Applicant (a moderator approves)'], ['other', 'Other']];
		const known = !dlink || dlink === 'custom' || choices.some(ch => ch.id === dlink);
		const discord = `<select id="cm-discord-link" class="${field} mt-1" onchange="ServerApp.communityDiscordPick()">
			<option value="">${d.discord_auto ? `Same as the first join page (${esc(d.discord_auto.replace(/^https:\/\//, ''))})` : 'Same as the first join page'}</option>
			${groups.map(([g, label]) => {
				const rows = choices.filter(ch => ch.group === g);
				return rows.length ? `<optgroup label="${esc(label)}">${rows.map(ch => `<option value="${esc(ch.id)}" ${dlink === ch.id ? 'selected' : ''} ${ch.gone ? 'disabled' : ''}>${esc(ch.name)}: ${esc(ch.text)}</option>`).join('')}</optgroup>` : '';
			}).join('')}
			${known ? '' : `<option value="${esc(dlink)}" selected disabled>That invite link is gone: pick another</option>`}
			<option value="custom" ${dlink === 'custom' ? 'selected' : ''}>Custom link…</option><option value="make">Make a link for this…</option></select>
			<input id="cm-discord" maxlength="100" value="${esc(c.discord_url)}" placeholder="https://discord.gg/abc123" class="${field} mt-1 ${dlink === 'custom' ? '' : 'hidden'}">`;
		const faq = (c.faq.length ? c.faq : []).map((f, i) => this.communityFaqRow(f, i)).join('');
		document.getElementById('join-body').innerHTML = `${msg ? `<div class="sticky top-0 z-10 p-2 rounded bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700">${msg}</div>` : ''}
		<div class="${card}">
			<h3 class="${h}">The page</h3>
			${status}
			${box('enabled', c.enabled, 'Turn the Community page on', 'Public, like the join pages: anyone with the address can read it.')}
			${box('home', c.home, 'Make it the home page', 'The bare address (nothing after the name) opens this page instead of the list of join pages.')}
			<div class="grid sm:grid-cols-2 gap-3 mt-2">
				<label class="${note}">Style<select id="cm-template" class="${field} mt-1">${opts(d.templates, c.template)}</select></label>
				<label class="${note}">Colour<select id="cm-accent" class="${field} mt-1">${opts(d.accents, c.accent)}</select></label>
				<p class="${note} sm:col-span-2 -mt-1">Every style has a light and a dark look. It follows the visitor's device, and the <b>Auto / Light / Dark</b> button at the top of the page lets them pick.</p>
				<label class="${note}">Community name<input id="cm-name" class="${field} mt-1" maxlength="60" value="${esc(c.name)}" placeholder="RedstonePanel Minecraft"></label>
				<label class="${note}">Tagline<input id="cm-tagline" class="${field} mt-1" maxlength="160" value="${esc(c.tagline)}" placeholder="A friendly community, run from home."></label>
			</div>
			<div class="mt-3 rounded border border-gray-200 dark:border-gray-700 p-3">
				<b class="text-sm text-gray-900 dark:text-white">Logo</b>
				<div class="grid sm:grid-cols-2 gap-3 mt-1">
					<label class="${note}">Show<select id="cm-logo-mode" class="${field} mt-1">${opts(d.logo_modes || {}, c.logo_mode)}</select></label>
					<div class="${note}">Your picture (PNG, JPEG, GIF or WebP, up to 400 KB)
						<input id="cm-logo-file" type="file" accept="image/png,image/jpeg,image/gif,image/webp" onchange="ServerApp.uploadCommunityLogo(this)" class="${field} mt-1">
						<div id="cm-logo-extra">${this.communityLogoExtra()}</div>
					</div>
				</div>
				${box('logo-show-name', c.logo_show_name, 'Show the community name next to the logo')}
			</div>
			<label class="${note} block mt-3">Welcome text (a blank line starts a new paragraph)<textarea id="cm-welcome" rows="4" maxlength="1200" class="${field} mt-1">${esc(c.welcome)}</textarea></label>
			${link}
		</div>
		<div class="${card}">
			<h3 class="${h}">Where it lives (the address)</h3>
			<p class="${note} mb-2">Type the page's address once. Cloudflare, the saved copy, the summary for your website and the proxy lines below all use it.</p>
			${gameWarn}
			<div class="flex flex-wrap items-end gap-2">
				<label class="${note} grow">Address of this page (a host name on any domain)<input id="cm-address" class="${field} mt-1 font-mono" maxlength="253" value="${esc(c.address)}" placeholder="${esc(tun.zone ? 'community.' + tun.zone : 'community.example.org')}"></label>
				<button data-save-row onclick="ServerApp.communitySave(this)" class="px-3 py-2 rounded text-sm font-bold bg-theme hover-bg-theme text-white">Save</button>
				<button onclick="ServerApp.checkCommunityAddress(this)" class="px-3 py-2 rounded text-sm font-bold bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white">Check it works</button>
			</div>
			${this.communityCheck ? `<p class="text-sm mt-1 ${this.communityCheck.ok ? 'text-green-700 dark:text-green-400' : 'text-red-500'}">${esc(this.communityCheck.text)}</p>` : ''}
			<p class="${note} mt-1">Leave it empty to use the join pages' own address${d.address.main_url ? ` (<span class="font-mono">${esc(d.address.main_url)}</span>)` : ''}; <span class="font-mono">/join/_community</span> always works there.</p>
			<p class="${note} mt-3 mb-2"><b>How people reach it.</b> Pick the one that fits; the address above is used in each.</p>
			<div class="mb-4"><b class="text-sm text-gray-900 dark:text-white">A. Cloudflare Tunnel</b>
				${tun.ready ? (d.address.typed && d.address.in_zone
					? `<p class="${note}">The panel adds a route and a DNS record for <span class="font-mono">${esc(d.address.typed)}</span> in <b>${esc(tun.zone)}</b>.</p>
					<button onclick="ServerApp.saveCommunityHost(this)" class="mt-1 px-3 py-2 rounded text-sm font-bold bg-theme hover-bg-theme text-white">Add it to Cloudflare</button>
					${tun.applied ? `<p class="${note} mt-1">In place: <a class="underline" href="${esc(tun.url)}" target="_blank" rel="noopener">${esc(tun.url)}</a></p>` : ''}`
					: `<p class="${note}">Type an address ending in <b>${esc(tun.zone)}</b> above, save it, then add it to Cloudflare here.</p>`)
				+ (this.communityHostNote ? `<p class="text-sm mt-1 ${this.communityHostNote.ok ? 'text-green-700 dark:text-green-400' : 'text-red-500'}">${esc(this.communityHostNote.text)}</p>` : '')
				: `<p class="${note}">Needs Cloudflare Tunnel: add your API token and domain in Panel Settings first.</p>`}</div>
			<div class="mb-4"><b class="text-sm text-gray-900 dark:text-white">B. HAProxy or another proxy on port 443</b>
				<p class="${note}">Point the name's DNS record (DNS only) at your public address and let the proxy send web visits to the join site. If this is also the name players type in Minecraft${game ? ` (<span class="font-mono">${esc(game)}</span>)` : ''}, game ports keep working.</p>
				<details class="mt-1"><summary class="text-sm cursor-pointer text-gray-700 dark:text-gray-300">Show the HAProxy lines for <span class="font-mono">${esc(d.address.proxy_host)}</span></summary>
				<pre class="text-xs p-2 mt-1 rounded bg-gray-100 dark:bg-gray-900 overflow-x-auto">${esc(d.address.haproxy)}</pre>
				<p class="${note}">Replace the machine name with how HAProxy reaches this one, and add your certificate.</p></details></div>
			<div><b class="text-sm text-gray-900 dark:text-white">C. Your own domain and router (no proxy, no Cloudflare)</b>
				<ol class="${note} list-decimal ml-5">
					<li>Make a DNS record for the address that points at your public IP (an A record at your domain host).</li>
					<li>Forward port 443 on the router to this machine's join pages port${d.join_port ? ` (<span class="font-mono">${esc(d.join_port)}</span>)` : ''}, or turn on HTTPS on the join site with a certificate for the name.</li>
					<li>Press <b>Check it works</b> above.</li></ol></div>
		</div>
		<div class="${card}">
			<h3 class="${h}">A website of your own (optional)</h3>
			<div class="mb-3 p-3 rounded border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/40">
				<p class="text-sm text-gray-900 dark:text-white"><b>Have a WordPress site?</b> The free <b>RedstonePanel Community</b> plugin shows this page on it, with live status, in a block, a shortcode or Divi modules. It reads the summary below for you, so you only type this page's address.</p>
				<p class="${note} mt-1"><a class="underline" href="https://github.com/qrussell/redstonepanel/releases/latest" target="_blank" rel="noopener">Download the plugin</a> (redstonepanel-community-&hellip;.zip on the latest release) &middot; <a class="underline" href="${HELP_BASE}guides/wordpress-plugin.md" target="_blank" rel="noopener">How to set it up</a></p>
			</div>
			<p class="${note} mb-2">A static site (GitHub Pages or any host) can show your community even when your servers are down. It reads this summary while the panel answers and a saved copy when it doesn't. The summary holds only what the public page shows, no keys.</p>
			<label class="${note}">Summary address (for the site)<input readonly onclick="this.select()" class="${field} mt-1 font-mono" value="${esc(d.json_url || 'Type the address above, or set the join pages\' address, first')}"></label>
			<label class="${note} block mt-3">Sites allowed to read it, one per line<textarea id="cm-origins" rows="2" class="${field} mt-1 font-mono" placeholder="https://rp-minecraft.example.org">${esc(c.site_origins.join('\n'))}</textarea></label>
			<div class="mt-4">
				${box('snapshot-on', c.snapshot_on, 'Keep a saved copy in a git repository', 'The panel commits the summary when something changes. Works with GitLab, GitHub, Gitea or any host that takes an https address and an access token.')}
				${sy.git ? '' : warn('git isn\'t installed on this machine, so the saved copy can\'t be made. Install git first.')}
				<div class="grid sm:grid-cols-2 gap-3">
					<label class="${note} sm:col-span-2">Repository address<input id="cm-snap-url" class="${field} mt-1 font-mono" value="${esc(c.snapshot_url)}" placeholder="https://gitlab.example.org/me/site.git"></label>
					<label class="${note}">Branch<input id="cm-snap-branch" class="${field} mt-1 font-mono" value="${esc(c.snapshot_branch)}"></label>
					<label class="${note}">File<input id="cm-snap-path" class="${field} mt-1 font-mono" value="${esc(c.snapshot_path)}"></label>
					<label class="${note}">User name<input id="cm-snap-user" class="${field} mt-1 font-mono" value="${esc(c.snapshot_user)}"></label>
					<label class="${note}">Access token (write access to that repository)<input id="cm-snap-token" type="password" autocomplete="off" class="${field} mt-1 font-mono" placeholder="${sy.has_token ? 'Saved, ends ' + esc(sy.token_hint) + '. Type to replace.' : 'Paste the token'}"></label>
				</div>
				<details class="mt-3 rounded border border-gray-200 dark:border-gray-700 p-3">
					<summary class="cursor-pointer text-sm font-bold text-gray-900 dark:text-white">How to set this up</summary>
					<div class="${note} space-y-3 mt-2 leading-relaxed">
						<p>The panel needs a token that may write to one repository. It uses it only to commit the one file, and keeps it on this machine.</p>
						<div><b class="text-gray-900 dark:text-white">GitLab</b>
							<ol class="list-decimal ml-5">
								<li>Open the project, then <b>Settings → Access tokens → Add new token</b> (or your profile's <b>Preferences → Access tokens</b>).</li>
								<li>Give it a name, an expiry date, the role <b>Maintainer</b> (so it may push to a protected main) and the scope <b>write_repository</b>. Copy the token, GitLab shows it once.</li>
								<li>Repository address: <span class="font-mono">https://your-gitlab/group/project.git</span></li>
								<li>User name: <span class="font-mono">oauth2</span> (any name works with a token). Branch: the project's main branch.</li>
							</ol></div>
						<div><b class="text-gray-900 dark:text-white">GitHub</b>
							<ol class="list-decimal ml-5">
								<li>Open <b>Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token</b>.</li>
								<li>Choose <b>Only select repositories</b> and pick the repository. Under <b>Repository permissions</b> set <b>Contents</b> to <b>Read and write</b>. Pick an expiry and copy the token.</li>
								<li>Repository address: <span class="font-mono">https://github.com/account/repository.git</span></li>
								<li>User name: your GitHub account name (<span class="font-mono">x-access-token</span> also works). Branch: usually <span class="font-mono">main</span>.</li>
							</ol>
							<p>If the repository is mirrored from GitLab, keep this panel pointed at the GitLab one: a push straight to the mirrored GitHub repository is overwritten by the next mirror update.</p></div>
						<p><b class="text-gray-900 dark:text-white">Then:</b> press <b>Save</b>, wait for "Saved", and press <b>Save the copy now</b>. "Last saved" shows the time and commit.</p>
						<p><b class="text-gray-900 dark:text-white">If it says the repository refused the token:</b> make a new one and paste it again. If it says the token may not write: raise its role or scope. The file is the one you named above (default <span class="font-mono">community.json</span>); the site reads it from the same repository.</p>
					</div>
				</details>
				${sy.has_token ? `<label class="flex items-center gap-2 text-sm mt-1"><input type="checkbox" id="cm-snap-forget"> Forget the saved token</label>` : ''}
				<div class="flex flex-wrap items-center gap-3 mt-2"><button onclick="ServerApp.saveCommunity(this)" class="px-3 py-2 rounded text-sm font-bold bg-theme hover-bg-theme text-white">Save</button><button onclick="ServerApp.pushCommunitySnapshot(this)" class="px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Save the copy now</button>
				<span class="${note}">${sy.at ? 'Last saved ' + esc(new Date(sy.at * 1000).toLocaleString()) + (sy.commit ? ' (' + esc(sy.commit) + ')' : '') + '.' : 'Not saved yet.'}</span></div>
				${sy.error ? `<p class="text-sm text-red-500 mt-1">${esc(sy.error)}</p>` : ''}
				${this.communityPushNote ? `<p class="text-sm mt-1 ${this.communityPushNote.ok ? 'text-green-700 dark:text-green-400' : 'text-red-500'}">${esc(this.communityPushNote.text)}</p>` : ''}
			</div>
		</div>
		<div class="${card}">
			<h3 class="${h}">Servers</h3>
			${box('show-servers', c.show_servers, 'Show the servers with their status', 'Online, asleep or offline, and how many are playing. Each server links to its join page.')}
			<label class="${note} block mb-2 max-w-xs">Layout<select id="cm-layout" class="${field} mt-1">${opts(d.layouts || {}, c.servers_layout)}</select></label>
			${box('show-addresses', c.show_addresses, 'Show the addresses with a Copy button', 'The same addresses the join page shows.')}
			<div class="mt-2">${servers}</div>
			<p class="${note} mt-1">Only servers whose join page is on, listed and open to anyone can appear.</p>
			<label class="${note} block mt-3">Ports and how to connect (optional, shown under the servers; a blank line starts a new paragraph)<textarea id="cm-connect" rows="3" maxlength="600" class="${field} mt-1" placeholder="Java uses port 25565. Bedrock uses 19132. Players at home: use the LAN address.">${esc(c.connect_note)}</textarea></label>
		</div>
		<div class="${card}">
			<h3 class="${h}">Discord</h3>
			${box('show-discord', c.show_discord, 'Show a Join our Discord button')}
			${box('show-steps', c.show_steps, 'Show the "Get started" steps', 'Join the Discord, link your Minecraft name, then connect.')}
			<label class="${note} block">Invite link${discord}</label>
			<p class="${note} mt-1">Picked from the invite links under Panel Settings, Discord, Discord access, the same list as the join pages' Discord buttons.</p>
			<div class="mt-4">
				${box('show-announcements', c.show_announcements, 'Show announcements from a Discord channel', "Read-only: the panel's bot reads the newest messages of one channel and refreshes every two minutes.")}
				${d.bot ? '' : warn('The Discord bot is not set up yet (Panel Settings, Discord). Announcements need it.')}
				<div class="grid sm:grid-cols-2 gap-3 mt-2">
					<label class="${note}">Channel${channel}</label>
					<label class="${note}">How many (1 to 10)<input id="cm-count" type="number" min="1" max="10" class="${field} mt-1" value="${esc(c.announce_count)}"></label>
				</div>
				${d.announce_error ? `<p class="text-sm text-red-500 mt-1">Discord didn't give the messages: ${esc(d.announce_error)}. The bot needs View Channel and Read Message History there.</p>` : ''}
			</div>
		</div>
		<div class="${card}">
			<h3 class="${h}">Rules</h3>
			${box('show-rules', c.show_rules, 'Show the rules')}
			<label class="${note}">One rule per line (up to 20)<textarea id="cm-rules" rows="5" class="${field} mt-1" placeholder="Be kind and respectful.">${esc(c.rules.join('\n'))}</textarea></label>
		</div>
		<div class="${card}">
			<h3 class="${h}">Questions and answers</h3>
			${box('show-faq', c.show_faq, 'Show the questions')}
			<div id="cm-faq">${faq}</div>
			<button onclick="ServerApp.communityAddFaq()" class="mt-2 px-3 py-2 rounded text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-900 dark:text-white">Add a question</button>
		</div>
		<div class="${card}">
			<h3 class="${h}">RedstonePanel</h3>
			${box('show-referral', c.show_referral, 'Show "Community page by RedstonePanel" at the bottom', 'A small link to redstonepanel.cielocloud.org for people who want to run their own.')}
		</div>
		<div class="flex items-center gap-3"><button onclick="ServerApp.saveCommunity(this)" class="px-4 py-2 rounded text-sm font-bold bg-theme hover-bg-theme text-white">Save all</button>${msg}</div>`;
		// A Save beside each section's own controls, so nobody has to scroll to the bottom (the
		// snapshot section and the Cloudflare name have theirs next to their action buttons)
		const cards = [...document.querySelectorAll('#join-body > div.' + card.split(' ')[0])];
		cards.forEach(el => {
			if (el.classList.contains('sticky') || el.querySelector('[data-save-row]') || (el.textContent.includes('A website of your own') || (window.t && el.textContent.includes(window.t('A website of your own'))))) return;
			el.insertAdjacentHTML('beforeend', `<div data-save-row class="flex items-center gap-3 mt-3"><button onclick="ServerApp.saveCommunity(this)" class="px-3 py-2 rounded text-sm font-bold bg-theme hover-bg-theme text-white">Save</button></div>`);
		});
	},

	// The picture and its answer. Only this part is redrawn after an upload or removal, so
	// whatever was typed elsewhere in the tab stays as it is.
	communityLogoExtra() {
		const d = this.communityData, esc = t => this.escapeHtml(String(t ?? ''));
		const n = this.communityLogoNote;
		return `${d.logo && d.logo.has ? `<div class="flex items-center gap-3 mt-2">${d.home_url ? `<img src="${esc(d.home_url)}join/_community/logo?v=${esc(d.logo.version)}" alt="" style="max-height:48px;max-width:160px">` : '<span class="text-xs">Uploaded.</span>'}<button onclick="ServerApp.removeCommunityLogo(this)" class="text-xs text-red-500 underline">Remove it</button></div>` : ''}
			${n ? `<p class="text-sm mt-1 ${n.ok ? 'text-green-700 dark:text-green-400' : 'text-red-500'}">${esc(n.text)}</p>` : ''}`;
	},

	communityLogoRefresh() {
		const box = document.getElementById('cm-logo-extra');
		if (box) box.innerHTML = this.communityLogoExtra();
	},

	async uploadCommunityLogo(input) {
		const f = input.files[0];
		if (!f) return;
		this.communityLogoNote = null;
		if (f.size > 400 * 1024) { this.communityLogoNote = { ok: false, text: 'That picture is over 400 KB.' }; this.communityLogoRefresh(); return; }
		const data = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(String(fr.result).split(',')[1] || ''); fr.readAsDataURL(f); });
		const res = await fetch('/api/community/logo', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ data }) });
		if (!res.ok) { this.communityLogoNote = { ok: false, text: await this.apiError(res) }; this.communityLogoRefresh(); return; }
		this.communityData = await res.json();
		const sel = document.getElementById('cm-logo-mode');
		if (sel) sel.value = 'image';
		this.communityLogoNote = { ok: true, text: 'Uploaded. "My own logo" is chosen; press Save to show it.' };
		this.communityLogoRefresh();
	},

	async removeCommunityLogo(button) {
		button.disabled = true;
		const res = await fetch('/api/community/logo', { method: 'DELETE' });
		this.communityLogoNote = res.ok ? { ok: true, text: 'The logo was removed.' } : { ok: false, text: await this.apiError(res) };
		if (res.ok) {
			this.communityData = await res.json();
			const sel = document.getElementById('cm-logo-mode');
			if (sel && sel.value === 'image') sel.value = 'default';
		}
		this.communityLogoRefresh();
	},

	async pushCommunitySnapshot(button) {
		button.disabled = true;
		this.communityPushNote = null;
		if (!await this.communitySave(null, true)) return;     // the typed settings are saved first, then the copy is made
		const res = await fetch('/api/community/snapshot/push', { method: 'POST' });
		this.communityPushNote = res.ok ? { ok: true, text: 'Saved to the repository.' } : { ok: false, text: await this.apiError(res) };
		if (res.ok) this.communityData = await res.json();
		this.renderCommunity();
	},

	async checkCommunityAddress(button) {
		button.disabled = true;
		if (!await this.communitySave(null, true)) return;
		const res = await fetch('/api/community/check', { method: 'POST' });
		this.communityCheck = res.ok ? await res.json() : { ok: false, text: await this.apiError(res) };
		this.renderCommunity();
	},

	async saveCommunityHost(button) {
		button.disabled = true;
		const host = (this.communityData && this.communityData.settings.address) || '';
		const send = async (path, body) => fetch(path, { method: 'POST' === body ? 'POST' : 'PUT', headers: { 'Content-Type': 'application/json' }, body: body === 'POST' ? undefined : JSON.stringify(body) });
		let res = await send('/api/settings/tunnel', { community_host: host });
		if (res.ok) res = await fetch('/api/settings/tunnel/apply', { method: 'POST' });
		this.communityHostNote = res.ok ? { ok: true, text: host ? `Done: ${host} now shows the Community page.` : 'The name was removed.' } : { ok: false, text: await this.apiError(res) };
		await this.loadCommunity();
	},

	communityFaqRow(f, i) {
		const esc = t => this.escapeHtml(String(t ?? ''));
		const field = 'bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded p-2 text-base md:text-sm text-gray-900 dark:text-white w-full';
		return `<div class="cm-faq-row border border-gray-200 dark:border-gray-700 rounded p-2 mb-2">
			<input class="cm-q ${field}" maxlength="150" value="${esc(f.q)}" placeholder="Question">
			<textarea class="cm-a ${field} mt-1" rows="2" maxlength="600" placeholder="Answer">${esc(f.a)}</textarea>
			<button onclick="this.closest('.cm-faq-row').remove()" class="mt-1 text-xs text-red-500 underline">Remove</button></div>`;
	},

	communityAddFaq() {
		document.getElementById('cm-faq').insertAdjacentHTML('beforeend', this.communityFaqRow({ q: '', a: '' }, 0));
	},

	communityForm() {
		const v = id => document.getElementById('cm-' + id), on = id => v(id).checked;
		const picked = [...document.querySelectorAll('.cm-server')];
		const all = picked.every(b => b.checked || b.disabled);
		const dl = v('discord-link'), dlOpt = dl.selectedOptions[0];
		const discordLink = !dlOpt || dlOpt.disabled || dl.value === 'make' ? '' : dl.value;
		const body = {
			enabled: on('enabled'), home: on('home'), address: v('address') ? v('address').value.trim() : undefined, template: v('template').value, accent: v('accent').value,
			logo_mode: v('logo-mode').value, logo_show_name: on('logo-show-name'),
			name: v('name').value, connect_note: v('connect').value, tagline: v('tagline').value, welcome: v('welcome').value,
			show_servers: on('show-servers'), servers_layout: v('layout').value, show_addresses: on('show-addresses'),
			servers: all ? [] : picked.filter(b => b.checked).map(b => b.value),
			show_discord: on('show-discord'), show_steps: on('show-steps'), discord_link: discordLink,
			discord_url: discordLink === 'custom' ? v('discord').value.trim() : '',
			show_announcements: on('show-announcements'), announce_channel: v('channel').value.trim(), announce_count: parseInt(v('count').value, 10) || 3,
			show_rules: on('show-rules'), rules: v('rules').value,
			show_faq: on('show-faq'),
			faq: [...document.querySelectorAll('.cm-faq-row')].map(r => ({ q: r.querySelector('.cm-q').value, a: r.querySelector('.cm-a').value })),
			show_referral: on('show-referral'),
			site_origins: v('origins').value,
			snapshot_on: on('snapshot-on'), snapshot_url: v('snap-url').value.trim(), snapshot_branch: v('snap-branch').value.trim(),
			snapshot_path: v('snap-path').value.trim(), snapshot_user: v('snap-user').value.trim(),
			...(v('snap-token').value ? { snapshot_token: v('snap-token').value } : {}),
			...(document.getElementById('cm-snap-forget') && document.getElementById('cm-snap-forget').checked ? { forget_snapshot_token: true } : {}),
		};
		return body;
	},

	// Saves the whole tab. Returns true when it was saved; the tab is drawn again with the answer.
	async communitySave(button, quiet) {
		const body = this.communityForm();
		if (button) button.disabled = true;
		const res = await fetch('/api/community', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
		if (!res.ok) {
			this.communityNote = { ok: false, text: await this.apiError(res) };
			this.renderCommunity();
			return false;
		}
		this.communityData = await res.json();
		if (!quiet) this.communityNote = { ok: true, text: this.communityData.settings.enabled ? 'Saved. The Community page is on.' : 'Saved. The Community page is off.' };
		this.renderCommunity();
		return true;
	},

	async saveCommunity(button) {
		await this.communitySave(button);
	},
});

// The tabs sit on top of Join pages' own drawing: its renderJoin runs for the first tab.
(() => {
	const drawPages = ServerApp.renderJoin;
	ServerApp.renderJoin = function () {
		this.renderJoinTabs();
		if (this.joinTab === 'community') return this.communityData ? this.renderCommunity() : this.loadCommunity();
		return drawPages.call(this);
	};
	const loadPages = ServerApp.loadJoin;
	ServerApp.loadJoin = function () {
		if (this.joinTab === 'community') { this.renderJoinTabs(); return this.loadCommunity(); }
		return loadPages.call(this);
	};
	if (document.readyState !== 'loading') ServerApp.renderJoinTabs(); else document.addEventListener('DOMContentLoaded', () => ServerApp.renderJoinTabs());
})();
