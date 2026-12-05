[← Guide home](README.md) · [‹ 10. World & Maps](10-worlds-and-maps.md) · [12. Mods, plugins and add-ons ›](12-mods-plugins-and-add-ons.md)

# 11. Files

**Files** (admins, and users given **Files** on the server) shows the server's folder in `/opt/minecraft-…`, so you can change
things the other tabs don't cover: plugin and mod settings, `ops.json`, `bukkit.yml`, and so on.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/files.png"><img src="images/files.png" alt="Files tab"></picture>

- Click a folder to open it; the path at the top goes back up.
- **Upload**, or drag files from your computer onto the tab, adds them to the folder you're
  in, with a progress bar for each. Uploading a file that already exists asks before
  replacing it. Up to 512 MB per file.
- Mods, plugins and Bedrock add-ons dropped at the top of the folder (or into `mods` or
  `plugins`) are checked and put in the right place, as on the
  [Mods / Plugins / Add-ons](12-mods-plugins-and-add-ons.md#12-mods-plugins-and-add-ons) tab.
- **Download** saves a file. To get a whole folder, use **Export Server** (Maintenance) or a
  [backup](09-backups.md#9-backups).
- **Rename**, **Delete** (a folder is deleted with everything in it), **New folder**,
  **New file**.
- Text files up to 1 MB (`.yml`, `.json`, `.properties`, `.toml`, `.txt`, logs and the like)
  open in the editor. **Save** (or Ctrl+S) writes the file. If the server changed the file
  after you opened it, saving stops and asks you to reload it, so neither change is lost
  silently.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/file-editor.png"><img src="images/file-editor.png" alt="Editing a plugin&#x27;s config.yml"></picture>

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/dialog-prompt.png"><img src="images/dialog-prompt.png" alt="Naming a new folder in the panel's own dialog"></picture>

- A file that is a list of `name=value` settings (`server.properties`, `eula.txt`, most `.cfg`,
  `.conf` and `.ini` files, any `.properties` file) opens in a **Visual Editor** like the one
  on [Configuration](07-configuration-and-whitelist.md#7-configuration-player-roles-and-the-whitelist): one card per setting, with **True**/**False** lists,
  number boxes and a filter. **Visual Editor** and **Raw Text** above it switch between the
  form and the plain text. They show the same file, so a change made in one is there in the
  other, and the panel opens the next file in the view you used last.
- The form changes only the values you change. Comments, blank lines, spacing and the order of
  the file stay as they were. To add or remove a setting, or edit a comment, use **Raw Text**.
- The switch appears only when every line of the file fits. `.yml`, `.json` and `.toml` files
  have their own layout and always open as text.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/file-visual.png"><img src="images/file-visual.png" alt="server.properties in the Files tab&#x27;s Visual Editor"></picture>

Most servers read their files when they start, so **Restart** after changing settings.
Some plugins have a reload command; check the plugin's documentation.

Safety:

- Nothing outside the server's folder can be reached. Symlinks are listed (with where they
  point) but never followed, and a file with other hard links isn't opened.
- Files and folders the panel creates belong to the `minecraft` user, like the rest of the
  server.
- Every change is in the activity log with who made it (`[FILES] alex saved …`).

## SFTP (FileZilla, WinSCP)

For moving a whole world or many files at once, use an SFTP program such as FileZilla or WinSCP
instead of the browser. SFTP is **off** until an admin turns it on under
**🛡️ Settings → SFTP** (port 2022 unless you change it). After that, the top of each server's
**Files** tab shows what to type:

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/sftp.png"><img src="images/sftp.png" alt="SFTP host, port and username on the Files tab"></picture>

- **Host** and **Port**: the panel's address and the SFTP port. **Open** starts your SFTP
  program with them filled in, and **Copy** copies the `sftp://` address.
- **Username**: your account, a dot, and the server, such as `alex.minecraft-java`. Each
  sign-in reaches one server's folder and nothing else.
- **Password**: your panel password (or Linux or Windows password, for such an account).
- Admins reach every server. A user account needs **Files** on the server
  (see [What a helper may do](16-users.md#what-a-helper-may-do)); taking it away ends their open session
  within 30 seconds.
- The first time, your SFTP program shows the server's **host key**. Compare it with the one
  on the Files tab before accepting.

**SSH keys.** Under **👤 Account → SSH keys**, paste a public key (the `.pub` file) to sign in
without a password. Accounts with [two-factor sign-in](02-sign-in.md#two-factor-sign-in) **must** use a key,
because an SFTP program can't ask for the six-digit code.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/ssh-keys.png"><img src="images/ssh-keys.png" alt="SSH keys in the Password dialog" width="420"></picture>

Good to know:

- It is SFTP only: no shell, no commands, no port forwarding. Files go through the same
  safety checks as the Files tab (nothing outside the folder, symlinks never followed) and
  belong to the `minecraft` user. On Windows they get the server's own account's rights, and
  names Windows can't hold (`CON`, `a:b`, a name ending in a dot) are refused.
- Uploads, deletes and renames are in the activity log (`[SFTP] alex uploaded …`), and wrong
  passwords count towards the same limit as the sign-in page (5 in 10 minutes).
- Turning SFTP on opens its port in this machine's firewall (ufw, or Windows Defender
  Firewall); turning it off closes it. For people outside your home, forward the port on your
  router too.
- On Linux it needs the `python3-paramiko` package, which is installed with the panel unless
  you installed without recommended packages; the setting tells you if it is missing. On
  Windows (from 1.24) the installer carries it, and SFTP runs as the Windows service
  **redstonepanel-sftp**.
- **On a cluster**, each machine serves SFTP for its own servers. For a server on a node, turn
  SFTP on in that node's own panel and sign in with an account of that panel; the master's
  accounts don't reach node servers over SFTP.

---

[← Guide home](README.md) · [‹ 10. World & Maps](10-worlds-and-maps.md) · [12. Mods, plugins and add-ons ›](12-mods-plugins-and-add-ons.md)
