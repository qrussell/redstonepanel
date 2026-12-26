[← Guide home](README.md) · [‹ 4. Create or import a server](04-create-or-import-a-server.md) · [6. Live Chat ›](06-live-chat.md)

# 5. Overview

The **Overview** tab (shown in [The dashboard](03-the-dashboard.md#3-the-dashboard)) shows quick stats:

- status;
- engine;
- Minecraft version;
- the port players connect to;
- the Java heap limit.

For Java servers it also shows which Java version the server needs and which one is installed.

## Last crash

When a server crashes, or stops without anyone asking it to (a start that fails, say), a
**Last crash** card appears under the quick stats. It says what went wrong in plain words and
what to do about it.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/overview-crash.png"><img src="images/overview-crash.png" alt="The Last crash card of a Fabric server that is missing Fabric API"></picture>

- **The cause, named**, when it's one the panel knows: a missing dependency ("Ledger requires
  Fabric API and Fabric Language Kotlin, which aren't installed"), a mod or plugin made for
  another Minecraft version, the wrong Java (`UnsupportedClassVersionError`), the port already
  in use, out of memory (including being stopped for going over its
  [hard memory limit](08-maintenance.md#memory-and-limits)), an EULA that hasn't been accepted, and a damaged
  `level.dat` or world chunk.
- **The likely mod or plugin**: names in the crash report ("Suspected Mods"), in the log and in
  the missing-dependency lines are matched against what's installed. Admins get
  **Turn off and restart**, which renames the jar to `.disabled` (as the Mods tab does) and
  starts the server again.
- **Undo the last mod update**, when the mods or plugins were updated in the last three days.
  It puts back the files the update replaced, then restarts the server.
- **The log**: the newest crash report if one was just written, otherwise the end of
  `logs/latest.log` (Bedrock: `server.log`) or of what the server printed before it had a log.
  The error lines are highlighted; open it with the link under the card.

Nothing is changed until you click. **Dismiss** hides the card; the next crash brings it back.
The [crash notification](17-panel-settings.md#notifications) gets the same one-line cause, and the dashboard's
**Needs attention** lists the crash for a week with a link to the card.

## Security *(1.33)*

Every server's Overview has a **Security** card. It looks at the server's settings for ways the
wrong people could get in or take over, and says how serious each one is for *this* server:

- **Who can reach it** is shown at the top. A server counts as reachable from the internet when
  this machine has a public address (a VPS), when **Check from here** on
  [Port forwarding](03-the-dashboard.md#port-forwarding) reached its game port (for 30 days after), or when
  Cloudflare has a name for it. A server with a [join page](03-the-dashboard.md#join-pages) gives its address out.
  Otherwise it looks home-network only.
- **The whitelist (Bedrock: allowlist) is on but empty** *(1.34.3)*: nobody can join, and the failure
  looks like a closed port (on Bedrock, the spyglass icon). It's a warning, also under **Needs
  attention**, with **Add the ops and recent players** and a link to **Whitelist & Access** to type a
  name. With Whitelist by Discord on, it's only a note: the list fills as people link their names.
- **The whitelist (Bedrock: allowlist) is off**: anyone who can reach the server can join. An
  error on a server reachable from the internet, a warning when a join page gives its address
  out, and only a note at home. **Turn the whitelist on** first adds the ops and everyone who
  played in the last 7 days, so nobody you know is locked out. When
  [Whitelist by Discord](17-panel-settings.md#whitelist-by-discord-128) has a rule for the server but the list itself
  was turned off afterwards, that's always an error: Discord fills the list, but the server
  doesn't use it. With both
  on, the card says **Gated by Discord**.
- **online-mode is off**: accounts aren't checked, so anyone can join with an op's name. Behind a
  Velocity or BungeeCord proxy (Paper's or Spigot's settings say so) it's only a note, because
  the proxy checks accounts. Turning it on gives Java players new IDs, so the card sends you to
  Properties rather than doing it for you.
- **The RCON password is weak** (under 12 characters, or a common one): **New password** sets a
  long random one and restarts a running server so the panel uses it too. **RCON's port open in
  the firewall** (or no firewall on a machine with a public address): **Close it** removes the
  rule. The panel only uses RCON on the same machine.
- **The management server** (Java 1.21.9 and newer) listening beyond `localhost`, worse without
  TLS.
- **Log4Shell**: Minecraft Java 1.7 to 1.18.0 without Mojang's fix (a startup flag or config
  file), which lets a chat message run code on the machine.
- **Its container can take over this machine**: a Docker or Podman container the panel
  [manages in place](04-create-or-import-a-server.md) runs privileged, or has the Docker or Podman socket mounted in.
  Minecraft needs neither, and with either one a hole in a mod or plugin gives full control of the
  machine. Remove them from the container's settings (its Compose file) and recreate it; the panel
  attaches to the new container.
- Notes: who has **op**, and an **update** that's available.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/security-card.png"><img src="images/security-card.png" alt="The Security card on a server's Overview"></picture>

Admins can **Accept risk** on a finding, with a note for the other admins ("LAN parties only").
It turns grey, says who accepted it and when, and leaves **Needs attention**. If the setting or
who can reach the server changes, it shows again. **Take back** undoes it.

Warnings and errors nobody accepted are listed under the dashboard's **Needs attention** with a
link to the server, and a new error sends the **Security risk found**
[notification](17-panel-settings.md#notifications). On a cluster, each node checks its own servers; Whitelist by
Discord and Cloudflare names are known on the master, so a node's servers are judged by the
node's own address and firewall.

## Performance

Under the quick stats, **Performance** answers "is the game lagging, since when, and why?". It
refreshes every 10 seconds while the tab is open, and says when it was last updated, so a stale
view is obvious.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/performance.png"><img src="images/performance.png" alt="The Performance card of a Java server"></picture>

- **Tick health (TPS)**: Minecraft aims for 20 ticks a second. 19 or more is **Smooth**, 15 to
  19 is **Some lag**, under 15 is **Lagging**. Paper servers report the 1, 5 and 15 minute
  averages and milliseconds per tick (`tps`, `mspt`); Vanilla and Fabric 1.20.3 and newer report
  milliseconds per tick (`tick query`). The panel only asks; it never changes the tick rate.
  It needs RCON (turn it on in **Live Chat**). Older Java versions and Bedrock have no such
  command, so the card says *Not available* rather than guessing.
- **Memory**: what the whole server process uses, next to its heap (**Max heap**) and hard
  limit, if it has one. Java uses some memory outside the heap, so the process is normally a
  little bigger than the heap.
- **Players** and the number of connections to the game port; **World** size and how many
  plugins or mods are installed.
- **Held back by its limits**: shown when the server's [CPU limit](08-maintenance.md#memory-and-limits) slowed it
  down in the last minute, when it's at its hard memory limit, or when systemd stopped it for
  going over.
- **History**: CPU, memory, players and TPS for the last 24 hours or 7 days, written every
  minute whether anyone is watching. A gap means the server (or the panel) wasn't running.
- **Suggestions**, each shown only when what it's about was measured, with a link to where it's
  changed. Nothing is applied for you, because each change trades how the world plays for speed:
  - TPS under 18 for 10 minutes: lower `simulation-distance`, then `view-distance`; profile
    with **spark**. On Vanilla, Paper or Fabric run the same world much faster.
  - A Fabric server without **Lithium** (and **FerriteCore** when memory is tight); a Paper
    server with WorldEdit but not **FastAsyncWorldEdit**.
  - A server that uses all of its memory and keeps restarting, or that hit its hard limit;
    all Java servers together promised more memory than the machine has; swap in use.
  - A world over 4 GB with no world border: set one and pre-generate it with **Chunky**.
  - No backup schedule, a `logs` folder over 1 GB, or worlds on a spinning hard disk.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/overview-bedrock.png"><img src="images/overview-bedrock.png" alt="Bedrock server overview"></picture>

Players connect to `<server address>:<port>`. On Bedrock, use the port shown here; the
default 19132 belongs to the first Bedrock server.

---

[← Guide home](README.md) · [‹ 4. Create or import a server](04-create-or-import-a-server.md) · [6. Live Chat ›](06-live-chat.md)
