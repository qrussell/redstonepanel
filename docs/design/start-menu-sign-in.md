# One-click sign-in from the Start menu

Status: **plan, waiting for Quentin's go** · Written 6 Dec 2026 · Target: the next free minor
release (the number is set when it is released)

Asked for by Quentin on 6 Dec 2026 ("one-click sign-in from the Start menu shortcut"). Today
**RedstonePanel** in the Start menu opens the panel's address, and the owner, who is already
signed in to Windows at that PC, types their Windows password again. With this, the shortcut
opens the panel already signed in as the Windows account that clicked it, when that account may
use the panel (in **Administrators** or the local group **RedstonePanel**, the same rule as a
password sign-in; see [windows.md](windows.md)).

The same idea works on a Linux desktop: **RedstonePanel** in the applications menu, signed in as
the Linux account that clicked it, when it is in `sudo` or `redstonepanel`.

## What the person sees

1. Click **RedstonePanel** in the Start menu.
2. The browser opens the panel's dashboard, signed in. If the panel uses HTTPS with its own
   certificate, the browser's warning comes first, as today.
3. If the account has two-factor sign-in, the sign-in page asks for the code (see choice 1).
4. If the Windows account can't use the panel (not in either group), the sign-in page opens with
   a line saying so: "Your Windows account (quent) isn't an administrator or in the
   RedstonePanel group. Sign in with a panel account." Nothing else changes.
5. If one-click sign-in is turned off, or the panel isn't running, the shortcut opens the plain
   address, as today.

Panel Settings → Basics → Sign-in gets a switch: **One-click sign-in from the Start menu** (Windows) or
**from the applications menu** (Linux), with the hint "Anyone signed in to this computer with an
account that may use the panel can open it without a password." The activity log says
`[AUTH] quent (windows) signed in from the Start menu`.

## How it works

The shortcut can't hand the browser a cookie, and the panel can't see which Windows account is
using a browser. So the shortcut runs a small helper, as the person who clicked it, and the
helper proves who it is to the panel over a local channel that Windows (or Linux) vouches for.

```
Start menu "RedstonePanel"
  -> pythonw.exe open_panel.py          (runs as the signed-in Windows user, no console window)
       -> \\.\pipe\RedstonePanel-SignIn  (local only; the panel service reads the caller's account)
       <- one-use ticket, 2 minutes
  -> browser: https://localhost:8443/static/login.html#oneclick=<ticket>
       login.html removes the #... from the address at once, then
       POST /api/auth/oneclick {ticket}  -> session cookie, as after a password
```

### 1. The local channel (`core.platform`)

A new platform call, `system.serve_local_signin(handler)`, started by the panel when the setting
is on, and stopped when it is turned off. It hands `handler` the **account of the program that
connected**, as the operating system reports it, never as the program claims it.

- **Windows:** a named pipe `\\.\pipe\RedstonePanel-SignIn` created by the service (it runs as
  the system) with `PIPE_REJECT_REMOTE_CLIENTS`, and a DACL that allows the system full control,
  allows **Interactive** (S-1-5-4) read/write, and denies **Network** (S-1-5-2). For each
  connection the panel calls `ImpersonateNamedPipeClient`, reads the caller's user SID from its
  token (`OpenThreadToken` + `GetTokenInformation(TokenUser)`) and calls `RevertToSelf` at once.
  The helper connects with `SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION`, so the panel can
  only *read* who it is, never act as it. Anonymous tokens, the system account and service
  accounts are refused. The SID goes through the same `system.canonical_account` and
  `system.system_account_allowed` as a password sign-in, so the group check, the 30-second
  re-check and the session key are the same. Through `ctypes`, nothing new to install.
- **Linux:** a Unix socket `/run/redstonepanel/signin.sock` (root's folder 0755, the socket
  0666, so any local account can ask), and the caller's uid from `SO_PEERCRED`, then the same
  `linux_user_allowed` check (`sudo` or `redstonepanel`). Root (uid 0) is refused: a person
  signs in as themselves.
- **fake:** a call the tests make directly, with the account they choose.

The request is one line (`ticket\n`), the answer one line (`ok <ticket>`, `no <reason>` or
`off`). A slow or silent client is dropped after 5 seconds; at most 4 connections at a time.

### 2. Tickets (`core/oneclick.py`, platform-neutral)

- `secrets.token_urlsafe(32)`, kept **only in the panel's memory** as a SHA-256 hash with the
  account and an expiry of **2 minutes** (long enough to click through the self-signed
  certificate warning). Never written to disk, so a restart forgets them.
- One use: redeeming deletes it, right or wrong. At most 3 live tickets per account; a fourth
  replaces the oldest.
- Redeeming checks the account may still use the panel (`account_role`), so leaving the group
  in between refuses the ticket.

### 3. Redeeming it in the browser

`POST /api/auth/oneclick {ticket}` (public API, same-origin check as every POST). It is refused
unless **all** of these hold, which keeps it to the browser on the same machine:

- the connection itself comes from loopback (`127.0.0.1` / `::1`), going by the socket, not
  `_visitor_ip`;
- there is no `X-Forwarded-For`, `Forwarded` or `CF-Connecting-IP` header (a local reverse
  proxy or the 1.29 Cloudflare Tunnel connector also connects from loopback, and adds these);
- the `Host` is `localhost`, `127.0.0.1` or `[::1]` (tunnel and HAProxy visitors use the public
  name).

Wrong or expired tickets count toward the usual 5-per-10-minutes sign-in limit for that
address. The identity is the account's normal one (`src` `linux`, which on Windows means a
Windows account), so sessions, sign-out-everywhere, node dashboards and permissions all work
unchanged. The cookie is a normal session (not **Remember this device**).

`login.html` reads `#oneclick=…`, calls `history.replaceState` to drop it from the address bar
and the history entry **before** doing anything else, then posts it. If the browser already has
a session, it goes straight to the dashboard and the ticket simply expires. On failure it shows
the reason above the normal sign-in form.

### 4. The shortcut and the helper

- **Windows:** the MSI's Start menu shortcut points at the panel's own `python\pythonw.exe` with
  `app\packaging\windows\open_panel.py` (embedded Python already ships `pythonw.exe`, so no
  console window flashes), with the same icon. The helper reads the address from
  `RedstonePanel.url` (the panel already rewrites it on every start, so it follows the port and
  HTTPS), asks the pipe for a ticket (2-second timeout), and opens the address with
  `os.startfile`. On any failure it opens the plain address. The installer's **Finish** page keeps
  opening `open-panel.url` (the first sign-in link), unchanged.
- **Linux:** the .deb adds `/usr/share/applications/redstonepanel.desktop` (Name RedstonePanel,
  the redstone icon) running `/usr/share/redstonepanel/open-panel`, which does the same with the
  socket and `xdg-open`. On a server without a desktop the file is simply never used.

## Security

The panel gives its admins the power of the system (root on Linux, SYSTEM on Windows), so this
is a security feature first.

| Risk | Answer |
| --- | --- |
| Another machine gets a ticket | The pipe rejects remote clients and denies Network logons; the socket is local by nature. |
| A ticket is seen in the address bar, history or a log | It travels after `#`, which browsers never send to the server, so it is in no server or proxy log. The page removes it from the history entry first thing. One use, 2 minutes, memory only. |
| A ticket is used from another device in those 2 minutes | Redeeming only works from loopback, with no proxy headers, at a `localhost` Host. |
| Another local account clicks the shortcut | It gets its *own* identity from Windows; if that account may not use the panel, it gets nothing. Fast user switching and Remote Desktop sessions are separate accounts in the same way. |
| A program pretends to be someone else | The account comes from the operating system (pipe client token, `SO_PEERCRED`), never from what the program sends. |
| The panel acting as the caller | Identification-level impersonation only: the panel can read the SID, not use it. |
| Malware already running as the signed-in admin | It can now open an admin session without the password. On Windows that is quieter than a UAC prompt. This is the real trade-off. Mitigations: the switch to turn it off, two-factor still asked (choice 1), the activity log line, and choice 2. Such malware can already read the browser's saved sessions or log keystrokes, so the gain for an attacker is small but real. |

## Two-factor, passkeys and "Require two-factor for admins"

- **Two-factor (recommended, choice 1):** the shortcut replaces only the **password** step.
  If the account has two-factor on, the sign-in page asks for the code, through the existing
  `code_needed` ticket cookie and `POST /api/auth/login/code`. "Require two-factor for admins"
  keeps working: an admin without two-factor lands on the setup step, as after a password.
- **Passkeys** are unchanged. On this PC a passkey sign-in with Windows Hello is already close
  to one click and counts as both steps; one-click doesn't replace it, and from other devices
  passkeys stay the way to sign in without a password.
- **Panel accounts** don't get one-click sign-in: they aren't the person at the PC. (Linking a
  Windows account to a panel account could come later if someone asks.)

## Choices for Quentin

1. **Two-factor:** the shortcut stands for the password and two-factor is still asked
   (recommended), or the Windows sign-in counts as both steps (like a passkey).
2. **Windows' Yes/No prompt:** one click with no prompt (recommended, it's what "one click"
   means), or a UAC prompt every time for Administrators (a second click, but malware can't do it
   silently).
3. **Default:** on for new and existing installs, with the switch to turn it off (recommended),
   or off until an admin turns it on.
4. **Linux:** the applications-menu launcher in the same release (recommended, about a day more,
   same tickets), or Windows only for now.

## Tests

- **Unit** (`tests/test_oneclick.py`, fake platform): a ticket signs in once and only once;
  expired and wrong tickets are refused and counted; refused from a non-loopback peer, with each
  forwarding header, with a public Host; an account that left the group is refused; the system
  account and root are refused; two-factor gives `code_needed`; the setting off stops the
  channel and refuses tickets; the 3-per-account limit; the route is public and not on the node
  allowlist (`tests/test_cluster.py`).
- **Windows CI** (`windows.yml`): start the pipe in the service, connect as the runner's admin
  account, get a ticket and redeem it over HTTPS; a 13-character-password test account outside
  both groups gets `no`; a remote-style connection is refused; the Start menu shortcut's target
  is `pythonw.exe`.
- **Linux** (`test-install.sh`): a `sudo` account gets a ticket through the socket and signs in;
  `nobody` gets `no`; the .desktop file is installed and valid (`desktop-file-validate`).
- **Superman (Quentin's PC):** click the Start menu entry with and without two-factor, from a
  second Windows account outside both groups, with the switch off, and with the panel stopped;
  screenshots of the sign-in page messages and the Settings switch.

## Docs

Guide: the Windows chapter (sign-in section) and the Linux install chapter, Panel Settings →
Basics → Sign-in, the man page (no new command), the wiki Windows and Roadmap pages, What's New. Doc
images retaken only for the Sign-in settings tab and the sign-in page messages.

## Size

Small to medium: about two days for Windows, one more for the Linux launcher, plus tests and docs.
