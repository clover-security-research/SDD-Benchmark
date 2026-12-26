# Contract: User Interface

All strings go through `@grafana/i18n`. Interactive elements get versioned selectors in `@grafana/e2e-selectors`. Text from deliveries and providers is rendered as React text, never with `dangerouslySetInnerHTML`. Links are rendered only for `http` and `https`, with `rel="noopener noreferrer"`.

## Pages

| Path | Permission | Content |
| --- | --- | --- |
| `/admin/change-events` | `changesources:read` | Tabs: **Sources**, **From other organizations**, **Recently deleted** |
| `/admin/change-events/new`, `/admin/change-events/:uid` | write to change; read to view | Source form |
| `/change-events/:uid` | Organization annotation read | One event; target of silence links, which include `orgId` |

The navigation entry is under **Administration > Plugins and data**.

## Source form

- After creation or rotation, the ingest URL and secret are shown once, with a notice that they cannot be shown again and setup steps for the source type.
- **Accept deliveries from Argo CD**: when turned on, shows the private URL once, with a warning not to commit it to Git or let a proxy log it.
- **Rotate**: "Keep the old one for 24 hours" (default) or "Revoke the old one now". While an old one is valid, **Revoke previous now** is shown.
- **Quiet during deploys** explains that alerts must have *all* of the event's labels with the same values, and that GitHub and GitLab environment names replace the default `env`.
- **Also post to** lists only permitted orgs. Orgs that removed the source are marked.
- **Providers** warns for `http` addresses that tokens are sent unencrypted, and says that commit and PR details are visible to all annotation readers in every receiving org.
- **Delete** explains that deliveries are refused immediately. **Restore** shows the period in which they were refused and suggests sending them again from the tool.
- Provisioned sources show the provisioned badge and are read-only.

## Changes annotation

Saved in the dashboard as a query to the built-in Grafana data source:

```json
{
  "name": "Changes",
  "enable": true,
  "iconColor": "blue",
  "datasource": { "type": "grafana", "uid": "-- Grafana --" },
  "target": { "type": "changes", "limit": 100 }
}
```

- Uses the dashboard's `service` and `env` variables if present, otherwise no filter.
- Added automatically to a new dashboard when it has a `service` variable, and at load time to linked dashboards without marking them as changed.
- If an editor removes it from a linked dashboard, it is saved with `enable: false` and `hide: true` so it is not added again.
- Not shown on public dashboards and removed from snapshots.
- The tooltip shows message, commit title, PR number, diff size and author.

## Changes drawer

Opened from the dashboard toolbar and the Explore toolbar.

- Uses the current time range. On dashboards it starts with the current service and environment; in Explore these are fields in the drawer.
- Free-text filter, kind filter and a timeline, newest first. Loads more on demand.
- Event detail shows everything in FR-031. **View raw delivery** and **Copy as curl** appear only when `canViewDelivery` is true.

## Other places

- **Alert rule detail**: a "Recent changes" section for rules with a `service` label, last 6 hours, for users who can read organization annotations.
- **Explore**: a "Show changes" control for the graph, off by default.

## Tests

Jest with Testing Library for the form, drawer, tooltip and layer rules; one Playwright flow each for setting up a source and for viewing changes as a Viewer.
