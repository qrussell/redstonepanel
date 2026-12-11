[← Guide home](README.md) · [‹ 18. Clusters](18-clusters.md) · [20. Troubleshooting ›](20-troubleshooting.md)

# 19. Command line

Everything below runs as root (`sudo`). `man redstonepanel` has the details.

| Command | What it does |
| --- | --- |
| `redstonepanel status` | Address, HTTPS and sign-in mode, panel users. |
| `redstonepanel doctor` | One report to read or paste into a support request: versions, disk, memory, services, each server and its latest restore check, and what needs attention. Changes nothing; no passwords or tokens. |
| `redstonepanel add-user NAME [--role admin\|user]` | Create a panel account (asks for the password). |
| `redstonepanel set-name "NAME"` | Set the panel name (`""` = host name). |
| `redstonepanel reset-password NAME` | Set a panel account's new password (asks for it) and sign it out everywhere. |
| `redstonepanel token list` / `token create NAME --perms view,power [--servers a,b] [--days 90]` / `token revoke NAME` | Manage [API tokens](17-panel-settings.md#api-tokens) for scripts and bots; `create` prints the token once. |
| `redstonepanel boot NAME on\|off` | Start a server when the machine starts, or not ([Start at boot](08-maintenance.md#start-at-boot)). |
| `redstonepanel sleep NAME on [MINUTES]\|off` | [Sleep mode](08-maintenance.md#sleep-mode): stop a server after MINUTES (15) with nobody on, and start it when a player joins. |
| `redstonepanel reset-security` | Back to plain HTTP on 8080 with sign-in required. |
| `redstonepanel reset-2fa NAME` | Turn off two-factor sign-in for an account that lost its phone and recovery codes. |
| `redstonepanel terminal on\|off` | Turn the [terminal](03-the-dashboard.md#terminal) on or off; off closes open terminals within a minute. |
| `redstonepanel removed` | List servers uninstalled with Keep World. |
| `redstonepanel restore NAME` | Restore a removed server. |
| `redstonepanel backup NAME` | Back up a server now. |
| `redstonepanel restart-server NAME` | Warn players, then restart a server (what its restart timer runs). |
| `redstonepanel map-draw NAME [--now]` | Draw a vanilla or Bedrock server's [world map](10-worlds-and-maps.md#world-map-130) (what its map timer runs; `--now` draws even when the world hasn't changed). |
| `redstonepanel offsite-copy NAME` | Copy a server's backups to its [backup storage](17-panel-settings.md#backup-storage) now. |
| `redstonepanel offsite-key` | Show this panel's SSH public key for backup storage. |
| `redstonepanel check-updates` | Look for newer server versions and update the Bedrock servers set to update automatically (what the update timer runs every 6 hours). |
| `redstonepanel notify-test` | Send a test notification. |
| `redstonepanel repair-files [NAME]` | Windows: let every server (or one) open all the files in its folder again, such as a `server.jar` an update left to administrators only ("Unable to access jarfile"). The panel does this once by itself after upgrading. |
| `redstonepanel ports` | The [Port check](03-the-dashboard.md#port-check) from the command line: which program holds each port, and the conflicts found (works while the panel is stopped). |
| `redstonepanel upgrade` | Update the redstonepanel package, as the **Update** button does. |
| `redstonepanel uninstall` | [Remove the panel safely](08-maintenance.md#removing-redstonepanel): choose what happens to each server first. |
| `redstonepanel cluster create "NAME"` | Make this panel a cluster master. |
| `redstonepanel cluster status` | Role, nodes and certificates. |
| `redstonepanel cluster join-code` | Make a join code (master). |
| `redstonepanel join 'CODE'` | Join a cluster. |
| `redstonepanel leave` | Leave the cluster. |
| `redstonepanel cluster backup FILE` / `cluster promote FILE` | Back up the cluster / make this panel the master from a backup. |
| `redstonepanel cluster nightly on\|off` | Nightly encrypted cluster backups on the master (keeps 7). |
| `redstonepanel cluster-https` | Turn cluster HTTPS back on after `reset-security`. |

Game servers are ordinary systemd services, so the usual tools work too:

```bash
systemctl status minecraft-java
journalctl -u minecraft-java -f
systemctl list-timers 'redstonepanel-backup@*'
```

---

[← Guide home](README.md) · [‹ 18. Clusters](18-clusters.md) · [20. Troubleshooting ›](20-troubleshooting.md)
