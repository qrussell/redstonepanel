[← Guide home](README.md) · [‹ 1. Install](01-install.md) · [3. The dashboard ›](03-the-dashboard.md)

# 2. Sign in

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/sign-in.png"><img src="images/sign-in.png" alt="Sign-in page"></picture>

There are two kinds of account:

- **Linux accounts** in the `sudo` or `redstonepanel` group sign in with their normal Linux
  username and password. They are panel admins. To let someone in without giving them
  `sudo`, run `sudo usermod -aG redstonepanel alice`.
- **Panel accounts** exist only in the panel. Admins create them under **👥 Users** (see
  [Users](16-users.md#16-users)), or root creates one with `sudo redstonepanel add-user alice --role user`.
  Forgot the password and no other admin can reset it under **Users**? Run
  `sudo redstonepanel reset-password NAME` on the server (in an administrator prompt on
  Windows, without `sudo`); it signs that account out everywhere.

Once an admin sets it up, **Sign in with Discord** works too; see
[Sign in with Discord](17-panel-settings.md#sign-in-with-discord-128) *(1.28)*.

On **Windows** the first kind is **Windows accounts** in **Administrators** or a local group named
**RedstonePanel**, with their Windows password, and both kinds can add
[Windows Hello](#windows-hello-passkeys).

Admins can turn sign-in off for devices on your home network; see
[Panel Settings](17-panel-settings.md#17-panel-settings-name-https-sign-in).

## Remember this device

From 1.24, tick **Remember this device for 30 days** when you sign in (with a password, a
two-factor code or [Windows Hello](#windows-hello-passkeys)) on your own computer or phone, and
that browser stays signed in for 30 days instead of 12 hours. Each panel remembers you on its
own, so tick it on every panel you use. Don't tick it on a shared or borrowed computer.

Your remembered devices are listed under **👤 Account → Remembered devices**, by browser and
system (for example *Edge on Windows*), with when and from where each was last used. **Forget**
signs one out at once (use it for a lost phone), and **Forget All Other Devices** signs out
every one but the device you are using. Signing out on a device forgets it too. A new password,
a disabled or deleted account forgets all of them. After 30 days the device asks you to sign in
again.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/remembered-devices.png"><img src="images/remembered-devices.png" alt="Remembered devices under the Password button" width="420"></picture>

## Two-factor sign-in

Any account, panel or Linux, can ask for a second step after the password: a six-digit code
from an authenticator app on your phone (Google Authenticator, Microsoft Authenticator, Aegis,
1Password, Bitwarden and so on).

1. Click **👤 Account** in the sidebar, then **Set Up Two-Factor**.
2. Scan the QR code with the app, or type the key under it.
3. Type the code the app shows and click **Turn On**.
4. **Save the ten recovery codes** it shows (Copy, Download, or print them). Each one signs you
   in once if you lose your phone. They aren't shown again.

From then on the sign-in page asks for a code after your password. Turning it on signs out
your other browsers, which sign in again with a code. Under **👤 Account** you can also see
how many recovery codes are left, make new ones, or turn it off (both need a current code).

Lost your phone and your recovery codes? Another admin can click **Reset two-factor** for a
panel account under **👥 Users**, or root runs `sudo redstonepanel reset-2fa NAME` (this works
for Linux accounts too). Wrong codes count towards the same limit as wrong passwords: five
in ten minutes and that account and address wait a few minutes.

Admins can make it compulsory for every admin; see
[Panel Settings](17-panel-settings.md#17-panel-settings-name-https-sign-in). A [Windows Hello](#windows-hello-passkeys)
sign-in counts as both steps.

## Windows Hello (passkeys)

From 1.24, on a panel installed on **Windows**, any account (Windows or panel) can sign in with
**Windows Hello**: your face, fingerprint or Windows Hello PIN, instead of a password. The panel
keeps only a public key (a *passkey*); the PIN or fingerprint never leaves Windows. Linux panels
keep Linux accounts, panel accounts and two-factor codes.

1. Sign in as usual, click **👤 Account**, and under **Passkeys (Windows Hello)** type your
   password, give the passkey a name if you like (for example *Desk PC*) and click
   **Add Passkey**. Windows asks for your face, fingerprint or PIN.
2. Next time, click **Sign in with Windows Hello** on the sign-in page. No user name needed:
   the passkey says whose it is.

<p><picture><source media="(prefers-color-scheme: light)" srcset="images/light/windows-hello.png"><img src="images/windows-hello.png" alt="The sign-in page of a Windows panel, with Sign in with Windows Hello" width="300"></picture> <picture><source media="(prefers-color-scheme: light)" srcset="images/light/passkeys.png"><img src="images/passkeys.png" alt="Passkeys (Windows Hello) under the Password button" width="340"></picture></p>

A passkey can also live on your **phone** (Android or iPhone) or a security key. When you click
**Add Passkey**, choose **Use another device** in the Windows window, scan the QR code with the
phone's camera and let it save the passkey; Bluetooth must be on on both. To sign in, click
**Sign in with Windows Hello**, choose the phone and scan the code again.

It counts as two-factor sign-in on its own (the PC's key plus your face, finger or PIN), so it
also meets **Require two-factor sign-in for admins**. Browsers allow passkeys only at a name,
not an IP address, and only over HTTPS or at `http://localhost`, so it works at
`http://localhost:8080` on the PC itself, or from other machines at a host name with a trusted
certificate (see [HTTPS](17-panel-settings.md#17-panel-settings-name-https-sign-in)). A passkey belongs to the
address it was added at: one added at `localhost` works there only. Each account can have up to
ten. **Remove** takes one away; an admin's **Reset two-factor** (or **Remove passkeys**) under
**👥 Users**, or `redstonepanel reset-2fa NAME` in an administrator prompt, removes them all.

## One click from the Start menu (Windows)

From 1.38.8, **RedstonePanel** in the Windows Start menu opens the panel already signed in as the
Windows account you're using, with no password to type, when that account may use the panel
(it is in **Administrators** or a local group named **RedstonePanel**). This also works for a
passwordless Microsoft account, which can't sign in with a password.

- If the account has [two-factor sign-in](#two-factor-sign-in), the sign-in page still asks for
  the code. **Require two-factor for admins** still applies.
- If the account can't use the panel, the sign-in page opens and says so; sign in with a panel
  account.
- It works only in a browser on the panel's own PC. Each click makes a one-use sign-in that
  lasts two minutes (enough to get past the browser's warning about the panel's own HTTPS
  certificate). Your browser never sees a password, and the address bar doesn't keep it.
- The activity log says *signed in from the Start menu*.

Anyone signed in to that PC with such an account can open the panel this way, and so can a
program running as that account. If other people use the PC with an administrator account,
turn it off: **⚙️ Panel Settings → Basics → Sign-in → One-click sign-in from the Start menu**.
Then the Start menu opens the sign-in page, as before 1.38.8. Linux panels don't have it.

## Language *(1.44)*

The panel speaks **English**, **Español**, **Português (Brasil)**, **Deutsch** and **Français**.
Pick one in the language menu on the sign-in page, or in the top-right corner of the panel, beside
the light and dark switch. **Automatic**, the default, uses the first of your browser's languages
the panel has (Portuguese from Portugal reads Brazilian Portuguese, Austrian German reads German),
and English otherwise.

- The choice is kept in this browser, not in your account: another browser or phone starts on
  Automatic again.
- Join pages, the Community page, Discord messages and this manual stay in English for now.
- A piece of text that has no translation yet shows in English.

Want another language, or a better word somewhere? Open a
[feature request](https://github.com/qrussell/redstonepanel/issues/new?template=feature_request.yml).

## On a phone

The panel works on a phone or a small tablet. Below 768 px wide:

- The sidebar becomes a menu: tap **☰** in the top bar, which also names the open server. The
  menu closes when you pick something, tap outside it or press Escape.
- On a server's page, **Start**, **Restart** and **Stop** are large buttons across the top, and
  the tabs scroll sideways.
- Tables (the dashboard's servers, backups, files, the access log) become cards, and dialogs
  fill the screen.
- Live Chat keeps its box above the on-screen keyboard, and fields don't make the page zoom in.

<p><img src="images/phone-dashboard.png" alt="The dashboard on a phone" width="260"> <img src="images/phone-menu.png" alt="The menu open on a phone" width="260"> <img src="images/phone-server.png" alt="A server's page on a phone" width="260"></p>

**Open on your phone.** On a computer, click **📱 Open on your phone** in the sidebar and scan the
QR code with the phone's camera. The code is made by the panel itself, so the address never
goes to an outside service. If you opened the panel as `localhost`, it offers this machine's
network addresses instead.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/phone-qr.png"><img src="images/phone-qr.png" alt="The Open on your phone dialog with a QR code"></picture>

**Install it as an app.** Over HTTPS, Android's Chrome offers **Install app** (or ⋮ → **Install
app**), and on an iPhone use Safari's **Share → Add to Home Screen**. The panel then opens in
its own window with the RedstonePanel icon, without the browser's address bar. Browsers only
install apps from HTTPS sites, so on plain HTTP the phone can only add a bookmark to its home
screen; turn on HTTPS in [Panel Settings](17-panel-settings.md#17-panel-settings-name-https-sign-in). If the phone
can't reach the panel, the app shows **Can't reach the panel** with **Try again**.

---

[← Guide home](README.md) · [‹ 1. Install](01-install.md) · [3. The dashboard ›](03-the-dashboard.md)
