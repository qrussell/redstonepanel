# A backup community page (GitHub Pages or any host)

The Community page on your panel goes down when your machine does. A **backup page** is a static
website on GitHub Pages (or any host) that keeps showing your community: name, Discord button,
rules, the servers and how to join. It uses live data while the panel answers, and a saved copy
the panel keeps in a git repository when it doesn't. No API key goes to the site.

How the data is shaped: [Community summary (JSON) reference](community-json-reference.md).

## How it fits together

1. The panel keeps a **saved copy** (`community.json`) in a git repository, updated whenever you
   change a setting and every 10 minutes.
2. The website reads that copy first and shows it, then asks the panel's live address (written into
   the copy as `live_json`) for fresh status, and refreshes every 30 seconds.
3. If the panel doesn't answer, the page keeps the copy.

## Set it up

1. **Make the repository.** On GitHub (or GitLab, Gitea) create a repository for the site. For
   GitHub Pages: **Settings → Pages → Deploy from a branch → main**.
2. **Add the site.** Copy the example site's `index.html` into the repository. (RedstonePanel
   Minecraft's own site is a good starting point; its page file reads `community.json` and needs
   no editing.)
3. **Allow the site to read the live data.** In the panel: **Public pages → Community page → A
   website of your own → Sites allowed to read it**, add the site's address (`https://you.github.io`
   or your own name), then **Save**.
4. **Give the panel a token** that may write to the repository, as in **How to set this up** in
   that same card (GitLab: role Maintainer, scope `write_repository`; GitHub: fine-grained token,
   Contents read and write). Fill in the repository address, branch, user name and token, tick
   **Keep a saved copy in a git repository**, press **Save**, then **Save the copy now**.
5. **Your own name (optional).** Put the name in a `CNAME` file in the repository and point a DNS
   `CNAME` record at `<account>.github.io`, DNS only.

If the repository is a mirror of a GitLab one, point the panel at the GitLab repository; a push to
the mirrored GitHub copy is overwritten by the next mirror update.

## Other hosts

Anything that serves static files works (Cloudflare Pages, Netlify, your own web server): it needs
`index.html` and `community.json` in the same folder, and the panel must be able to push to the
repository the host builds from. A host with no git can fetch
`https://<panel>/join/_community.json` itself on a timer and store the result as `community.json`;
the format is the same.

## Putting it in WordPress or another site

On WordPress, use the free **RedstonePanel Community** plugin: it does all of this for you, and takes this
backup copy as its **Backup address**. See [Show your community page on a WordPress site](wordpress-plugin.md).

For another site, read the JSON yourself: see the [reference](community-json-reference.md). A page in WordPress can
fetch the live summary on the server, keep the last good answer, and show the community with
your theme's own look.

## If it doesn't update

- "Last saved" in the panel is empty: the copy was never made. Press **Save the copy now** and read the message beside it.
- The site shows the copy but not live status: its address isn't in **Sites allowed to read it**, or the panel isn't reachable from the internet.
- The panel says the repository refused the token: make a new one with write access.
