# Get help from an AI assistant

> **For:** anyone who'd like an AI assistant (Claude, or another that reads skills) to walk them
> through setting up RedstonePanel, answer questions, or help report a bug or ask for a feature.
> **You end up with:** an assistant that knows this version of the panel, its guide and its
> troubleshooting, instead of guessing.
> **Time:** 2 minutes · **You need:** an AI assistant that can load a skill, or read uploaded files.

Every release has a file called **`redstonepanel-ai-skill.zip`** next to the `.deb` and the Windows
installer. It is a *skill*: instructions plus this whole guide (without pictures) for that version,
in the open [Agent Skills](https://agentskills.io) format. With it, an assistant can:

- take you through the setup in the right order, from the install to players joining from outside;
- answer "how do I…" questions with the panel's own button and setting names;
- troubleshoot with **Needs attention**, the **Port check**, `redstonepanel doctor` and the logs;
- tell a bug from a setup problem, and help you write a **bug report** or a **feature request**, and
  post it on GitHub with your OK (it shows you the text first; issues are public);
- send security problems to the private report form instead of a public issue.

## 1. Download the skill

- The newest: https://github.com/qrussell/redstonepanel/releases/latest/download/redstonepanel-ai-skill.zip
- For the version you run: the **Assets** of that version on the
  [releases page](https://github.com/qrussell/redstonepanel/releases) (or the GitLab release).

The version you run is at the bottom of the panel's sidebar. Using the skill of the same version
means the steps match your screens.

## 2. Give it to your assistant

- **Claude (claude.ai, the desktop app):** open **Settings**, find **Skills** (under **Capabilities**
  or **Features**, depending on the app's version), choose **Upload skill** and pick the zip. Skills
  need code execution turned on. Then ask your question in any chat; Claude loads the skill when the
  question is about RedstonePanel.
- **Claude Code:** unzip it into your skills folder, so the file is
  `~/.claude/skills/redstonepanel/SKILL.md` (or `.claude/skills/redstonepanel/SKILL.md` in a project).
- **Another assistant:** if it reads Agent Skills, install it the way it describes. Otherwise unzip the
  file and attach `redstonepanel/SKILL.md` and the pages you're asking about (in
  `redstonepanel/references/`), or upload the zip if it reads zip files.

## 3. Ask

Some examples:

- "Help me set up RedstonePanel on my Ubuntu PC for a Java and a Bedrock server my kids can join from
  their friends' houses."
- "Players outside my home can't join my Bedrock server. Here is what `sudo redstonepanel doctor` says: …"
- "I want the panel to restart my server only when nobody is online. Can it? If not, help me ask for it."

The assistant asks what it needs: where the panel runs, how many machines, who plays and from where.

## Keep it safe

- **Never give the assistant** passwords, two-factor codes, API tokens, cluster join codes, Discord bot
  tokens or webhook addresses. It doesn't need them, and it will tell you to change one you pasted.
- `redstonepanel doctor` leaves secrets out, but logs can hold your public address and player names.
  Remove what you don't want shared before it goes into a public issue.
- The assistant gives steps; you run them. Before anything that could lose a world (changing type or
  version, restoring, moving, removing), it asks you to make a backup first.

## Asking for features yourself

You don't need an assistant for this. Open the
[feature request form](https://github.com/qrussell/redstonepanel/issues/new?template=feature_request.yml)
(it asks for the problem, who it affects, what you do today and what would help), or, for an
open-ended idea, start a discussion in
[Ideas](https://github.com/qrussell/redstonepanel/discussions/new?category=ideas). Check the
[roadmap](../../wiki/Roadmap.md) first: it may already be planned. Bugs go in the
[bug report form](https://github.com/qrussell/redstonepanel/issues/new?template=bug_report.yml), and
security problems to [SECURITY.md](../../../SECURITY.md), never in public.
