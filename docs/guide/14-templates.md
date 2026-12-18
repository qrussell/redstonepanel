[← Guide home](README.md) · [‹ 13. Console](13-console.md) · [15. Restore a removed server ›](15-restore-a-removed-server.md)

# 14. Templates

**📋 Templates** opens the template manager. A template is a set of `server.properties`
values plus an operators/permissions list, for one edition.

<picture><source media="(prefers-color-scheme: light)" srcset="images/light/templates.png"><img src="images/templates.png" alt="Template manager"></picture>

- Create one from a server you've set up: **Maintenance → Save as Template**.
- Use it when deploying (**➕ New Server → Base Template**), or apply it to an existing
  server (**Maintenance → Apply Template**). Ports are never copied from a template, so
  servers made from the same template don't clash.

## Managing templates

Only admins see **📋 Templates**. The manager lists every saved template on the left, with its
edition (Java or Bedrock). Click one to open it on the right.

- **Change a template:** edit any property value, or the operators/permissions list at the
  bottom, then click **Save All Updates**. The change applies to the template only. Servers
  already made from it, or that it was applied to, keep their current settings until you apply
  the template to them again (**Maintenance → Apply Template**, then restart the server).
- **Add a setting a template doesn't have:** the manager edits the values a template already
  holds; it can't add new ones. Set it on a server, then **Save as Template** from that server
  and delete the old template.
- **Rename a template:** there is no rename. Save a new one with the name you want from a
  server, then delete the old one. Saving with a name that's already used adds a second
  template with the same name; it doesn't replace the first.
- **Delete a template:** open it, click the red **Delete** button at the top right, and confirm.
  It's removed for good (there's no undo). Servers made from it keep running with their own
  settings: a template is copied into a server when it's used, never linked to it.
- **Close** at the top right leaves the manager.

### Templates on a cluster

Each panel keeps its own list of templates. On the master, open a template and use
**Copy to node** to send it to a node. Copying it again later replaces the node's copy with
your edited version. Templates made on a node's own panel are listed under **On *node name***,
with **Copy to this panel**.

Deleting a template only removes it from the panel you're on. To remove a copy on a node, use
**Open dashboard ↗** on that node in the master's Cluster page, open **📋 Templates** there,
and delete it the same way (see [Accounts in a cluster](18-clusters.md#accounts-in-a-cluster)).

---

[← Guide home](README.md) · [‹ 13. Console](13-console.md) · [15. Restore a removed server ›](15-restore-a-removed-server.md)
