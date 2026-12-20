# Reporting bugs and requesting features

RedstonePanel's issues and discussions are on GitHub: https://github.com/qrussell/redstonepanel. The
code's main home is the maintainer's own GitLab, but reports go to GitHub, where anyone can file them.

| What | Where |
| --- | --- |
| A bug: something broken, an error, a regression | An issue with the **Bug report** form |
| A limitation or a concrete feature they need | An issue with the **Feature request** form |
| An open-ended idea, or "would people want…?" | Discussions, category **Ideas** |
| A question about setup | Discussions **Q&A**, or the Discord: https://discord.gg/B5YkQm3zaX |
| A security problem | Privately, never in public: see [Security problems](#security-problems) |

## Rules for you, the assistant

1. **Issues are public.** Never post anything without showing the person the exact title and text
   first and getting a clear yes. Post it from their GitHub account, or give them a link to post it
   themselves. Never post from an account that isn't theirs.
2. **One problem per issue.** Two bugs are two issues.
3. **Search first.** If an issue already covers it, suggest adding their details there (or a 👍)
   instead of a new issue.
4. **No secrets, no private data.** Check against the list in
   [diagnostics.md](diagnostics.md#before-anything-is-shared) before anything is shared.
5. **Be exact and short.** Steps someone else can repeat, what happened, what should have happened.
   Quote error messages and log lines exactly, in code blocks. Say what you've ruled out.
6. **Say an assistant helped.** End the text with the line
   `_Drafted with an AI assistant using the RedstonePanel skill {{VERSION}}._`
   The person still checks every word, and the maintainer can ask them follow-up questions.

## 1. Search for an existing issue

With GitHub's command line, if they have it:

```bash
gh search issues --repo qrussell/redstonepanel --state open "bedrock port"
gh search issues --repo qrussell/redstonepanel --state closed "bedrock port"   # fixed already?
```

Or give them the link: `https://github.com/qrussell/redstonepanel/issues?q=is%3Aissue+bedrock+port`.
A closed issue fixed in a newer version means: update (`redstonepanel upgrade`, or **Update now**).

## 2. Write it

### Bug report

```markdown
### What happened
<one or two sentences, with the exact error>

### Steps to reproduce
1. …
2. …

### What should have happened
…

### Version and system
- RedstonePanel: {{VERSION}}
- Runs on: Ubuntu 24.04 / Windows 11 / Raspberry Pi OS / Docker on macOS
- Machines: one machine / a cluster (master + N nodes, all on the same version?)
- Server(s) involved: Java Paper 1.21.4 as a service / Bedrock 1.26.70 / in Docker

### Logs
<the relevant lines from `redstonepanel doctor`, panel.log or the server's log, cleaned of secrets>

### Already tried
…
```

Title: the symptom, in plain words. Good: "Bedrock server on a node shows Offline after a node
restart". Not: "Bug" or "Doesn't work".

### Feature requests

Before writing one:

- Check `wiki/Roadmap.md`. If it's **planned**, say so and point to the issue or roadmap item instead.
  If it's under **Not planned, and why**, explain the reason; they can still ask, but the request
  should answer that reason.
- Remember who the panel is for: people running servers for themselves, friends or a small community
  on their own machines, with one developer maintaining it. It is not a hosting or reseller panel.
  Requests that fit the design rules (protect worlds first, use the system's own services, nothing
  that weakens security) are the ones that get built.

```markdown
### The problem
<what they're trying to do, and what gets in the way today; not the solution yet>

### Who it affects
<their setup, and who else would likely hit this>

### What they do today
<the workaround, if any, and what it costs them>

### What would help
<the change they'd like; a sketch of the screen or setting is welcome>

### Other panels or tools
<optional: how another panel or tool handles it>
```

Title: what they want to do. Good: "Schedule a world reset for minigame servers". Not: "Feature
request" or a solution name alone.

## 3. Post it (after their yes)

Pick the first one that works for them.

**a. GitHub's command line (`gh`), signed in as them:**

```bash
gh issue create --repo qrussell/redstonepanel --title "TITLE" --body-file issue.md
```

Don't pass `--label`: only the maintainer can label, and GitHub may refuse the whole call. The
maintainer labels it.

**b. A ready-filled link they open and submit.** The forms prefill from the address. URL-encode each
value, and keep the whole link under about 8,000 characters (put long logs in after opening it):

```
https://github.com/qrussell/redstonepanel/issues/new?template=bug_report.yml&title=TITLE&what-happened=TEXT&steps=TEXT&expected=TEXT&version={{VERSION}}&system=TEXT&logs=TEXT
https://github.com/qrussell/redstonepanel/issues/new?template=feature_request.yml&title=TITLE&problem=TEXT&who=TEXT&today=TEXT&solution=TEXT
```

**c. By hand:** give them the title and text to paste at
https://github.com/qrussell/redstonepanel/issues/new/choose.

**Discussions** (open-ended ideas, questions): give them the text and the link
https://github.com/qrussell/redstonepanel/discussions/new?category=ideas (or `category=q-a`).

Afterwards, give them the issue's link and tell them they'll get GitHub notifications when the
maintainer answers.

## Security problems

If it could let someone do what they shouldn't (get admin without being given it, read or change files
outside a server's folder, use a token beyond what it allows, get past sign-in or two-factor, reach
another member's data in a cluster), it is a security problem:

- **Don't** open an issue or discussion, or post it in Discord.
- Report it privately at https://github.com/qrussell/redstonepanel/security/advisories/new (the
  repository's **Security** tab, **Report a vulnerability**). Only the maintainer sees it.
- Include: the version and system, what kind of account is needed (none, user, admin, API token,
  cluster node, Discord member), the steps, and what an attacker gains. Leave out real passwords,
  tokens and join codes.
- By design, and not a vulnerability on its own: an admin effectively has root; the terminal gives an
  admin a shell; trusted-LAN access lets local devices in without signing in (never as admin).
