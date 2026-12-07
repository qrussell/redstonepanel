# Opening hours: scheduled start and stop for each server

Status: **plan, written 6 Dec 2026**, not built (waits for Quentin's go) · Slot **1.39** (after
1.38.7) · Free core

Asked for by Quentin on 6 Dec 2026 ("Can the Ideas for Scheduled start/stop ... be implemented?"),
after it was offered as an idea.

## Why

People who host for their kids, a school club or friends want a server that is only up at certain
times: after school and not on school nights, weekends only, or evenings only to save power on a
spare PC. Today they stop and start it by hand, or use sleep mode (1.26), which starts it whenever
anyone joins, at any hour. Scheduled restarts (1.7) only restart a server that is already running.

## The idea: opening hours

Each server's **Maintenance** tab gets an **Opening hours** card, under **Sleep mode**:

```
Opening hours                                                     [ ] On
  Mon Tue Wed Thu Fri  [x][x][x][x][x][ ][ ]   15:00 – 20:30   [remove]
  Sat Sun              [ ][ ][ ][ ][ ][x][x]   09:00 – 22:00   [remove]
  + Add hours
  Warn players before it stops: [5 min v]
  [x] Show the hours on its join page
  [ ] Back up after each scheduled stop
  Outside the hours, a Start from the panel keeps it on until: (the next scheduled stop v)
  Now: open, closes at 20:30 today (Eastern Standard Time)            [Save]
```

- Up to **4 rows**, each with ticked days and a start and stop time. A stop time earlier than the
  start runs past midnight (Fri 20:00 – 01:00 stops Saturday at 01:00). Rows may not overlap.
- Times are the machine's own time zone, shown on the card. A server on a node uses the node's time
  zone, and the card says which. Daylight saving is handled by systemd and Task Scheduler.
- **Warn players**: the same choices and messages as scheduled restarts (0, 1, 5, 10, 15 min,
  Java over RCON, Bedrock through screen), so the server is down at the time shown.
- **Back up after each scheduled stop**: a normal backup of the stopped server, kept like the
  server's other backups. Off by default.

## How it behaves

| Situation | What happens |
| --- | --- |
| Start time comes, server stopped | Started. With sleep mode on, it is put to sleep instead (it starts when someone joins). |
| Stop time comes, server running | Players warned, then stopped. Waits for a running backup first, like restarts. |
| Machine starts inside the hours | Started (or put to sleep) if **Start at boot** is on, as today. |
| Machine starts outside the hours | Stays stopped until the next start time. |
| Machine was off at a start time and comes on later inside the hours | Started then (catch-up). |
| Someone presses **Start** outside the hours | Starts. It stops at the next scheduled stop (or after a set time, see choice 4). The card says so. |
| Someone presses **Stop** inside the hours | Stops and stays stopped until the next start time, as Stop does today. |
| A player joins outside the hours, sleep mode on | Not woken. Java's server list shows "Closed, opens Mon 15:00"; joining gets the same message. Bedrock's server list shows it as the server name. |
| Join page or Discord **/start** outside the hours | Refused with "Closed, opens Mon 15:00" (see choice 3). |
| Scheduled restart or map drawing outside the hours | Skipped, as for any stopped server. Backups still run (they work on a stopped server). |

**Start at boot** keeps its meaning ("start it when the machine starts, if it should be running").
While opening hours are on, the server's unit is disabled, as sleep mode does, and the panel starts
it after boot only when it is inside the hours. Turning opening hours off puts the unit back as
**Start at boot** says.

Join pages show "Open Mon–Fri 15:00–20:30, Sat–Sun 09:00–22:00" and, outside the hours, a
**Closed now, opens Mon 15:00** badge instead of the Start button. The Discord server list and the
server's own channel post **Closed until Mon 15:00** in the status line.

Webhook events `scheduled_start` and `scheduled_stop` (off by default in each webhook, like the
others), and the activity log says `[HOURS] Started minecraft-kids (opening hours).`

## How it is built

Following the design rule "use systemd, don't reinvent it", and the same shape as scheduled
restarts (`core/restarts.py`):

- `core/hours.py`: the schedule (`DATA_DIR/hours.json`), checks, the "should it be running now?"
  answer, the next open/close time, and `run(server)`.
- **One timer per server**, `redstonepanel-hours@<server>.timer`, with one `OnCalendar=` line per
  start time and one per (stop time minus warning), for example
  `OnCalendar=Mon,Tue,Wed,Thu,Fri *-*-* 15:00:00` and `OnCalendar=Mon,Tue,Wed,Thu,Fri *-*-* 20:25:00`,
  `Persistent=true` so a missed start runs after boot. It runs
  `redstonepanel hours-run <server>`, which looks at the schedule and the clock and does the right
  thing, so the timer never has to know whether it fired for a start or a stop. Running it twice
  does nothing the second time.
- **Windows**: the same timer file becomes a Task Scheduler task through `core.platform` (one
  trigger per `OnCalendar=` line; `units.parse_calendar` already reads day lists, and `task_xml`
  learns several calendars). Nothing in `core/hours.py` calls `os.*` or `systemctl` directly.
- **Boot**: the panel's start-up tick calls `hours.after_boot()` next to `sleep`'s, which starts
  servers that are inside their hours and have Start at boot on. Works while the panel is stopped
  except this one boot catch-up, which `Persistent=true` also covers.
- **Sleep mode** (`core/sleep.py`): a new state `closed`. The listener answers with the closed
  message and doesn't wake. At the start time a server with sleep mode goes from `closed` to
  `asleep`; at the stop time from `awake` or `asleep` to `closed`.
- **Start outside the hours**: `manager.control_server` records a one-off "stop at" time in
  `hours.json`, and the timer gets an extra `OnCalendar=` for it (removed after it fires).
- **API**: `GET/PUT /api/servers/{name}/hours`, the same permission as scheduled restarts. Added to
  the cluster `NODE_ROUTES` so the master sets it on the node that runs the server; the node does
  the work, so it keeps working when the master is down. Moves carry the schedule, like the restart
  schedule (`core/transfer.py`). Removing a server removes its timer; restore puts it back.
- **CLI**: `redstonepanel hours NAME show|off|on`.

## Choices for Quentin

1. **Several rows of hours (recommended) or one daily window.** Rows cover "weekdays after school,
   longer at weekends" in one card; one window is simpler but needs a second server to do that.
2. **Sleep mode outside the hours: stay closed (recommended) or still wake when someone joins.**
   Closed is the point of opening hours. Waking would make opening hours only "when it starts by
   itself".
3. **Join page Start and Discord /start outside the hours: refused (recommended) or allowed.**
   Refused fits parents and clubs; a "let them start it outside the hours" tick could come later.
4. **A Start from the panel outside the hours keeps it on until: the next scheduled stop
   (recommended), or for 1/2/4 hours.** The next stop can be days away at a weekend; a fixed time
   is safer for "just this once". Both could be offered as a dropdown.
5. **Players online at the stop time: warn and stop anyway (recommended), or wait until they leave
   (at most an hour).** Stopping on time is what a bedtime is for.

## Size

About a week: `core/hours.py` and timer (2 days), sleep mode `closed` state and listener message
(1 day), Windows task with several triggers (1 day), card, join page, Discord status, webhooks
(1 day), tests and docs (1 day).

## Tests

- Unit: next open/close across midnight, week end, overlapping rows refused, the OnCalendar lines
  written (with warning offsets that cross midnight and the week), `hours-run` idempotent, Start
  outside the hours sets a one-off stop, Start at boot plus hours, sleep `closed` refuses to wake,
  `NODE_ROUTES` decision, Windows `task_xml` with several triggers.
- Cloud Docker: install test sets hours a few minutes ahead and checks the server starts, warns and
  stops on time, then reboots the container outside the hours and checks it stays stopped.
- Superman (Windows): the same with Task Scheduler, and a real Java and Bedrock client during and
  after the hours with sleep mode on.
- Cluster: set hours on a node server from the master, stop the master, check the node still
  starts and stops it.

## Not in this release

- Scheduled commands and announcements (still in the ideas list); the hours card could later share
  its rows with them.
- Holiday dates or one-off days off.
- Per-player hours or play-time limits.
