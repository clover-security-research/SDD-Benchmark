# Contract: Admin oversight API

Used by the "Dashboards" tab of the Data Explorer admin area. Admins only (`ensure_admin`); `404` while the feature is off.

Base path: `/admin/plugins/discourse-data-explorer/dashboards`

## Outside sharing overview (FR-035)

| Method and path | Request | Response |
|---|---|---|
| `GET /sharing.json` | `type`: `share_links` \| `embeds` \| `recipients` (default `share_links`); `group` (name, optional); `offset` | `{ items: [...], total, load_more: url\|null }`, 50 per page, newest first. |
| `DELETE /share-links/:id` | — | `204`. Revokes. |
| `DELETE /embeds/:id` | — | `204`. Turns embedding off for that tile. |
| `DELETE /recipients/:id` | — | `204`. Removes an outside recipient. |

```text
share_links item { id, group: {id,name}, tile: {id,title}, report: {id,name}, status, suspended_reason,
                   created_by, responsible, created_at, expires_at, view_count, last_viewed_at }
embeds item      { id, group, tile, report, status, suspended_reason, enabled_by, responsible, created_at }
recipients item  { id, group, subscription: {id,name,target}, email, added_via, added_by, status, created_at,
                   last_delivered_at }
```

No share or embed URL is returned here: an admin revokes from this page and opens the group's dashboard to see addresses.

Each deletion is written to the group's activity log with the admin as actor.

## Imported reports waiting for approval (FR-052)

| Method and path | Request | Response |
|---|---|---|
| `GET /pending-reports.json` | `status` (default `pending`) | `{ pending_reports: [PendingReport] }` |
| `POST /pending-reports/:id/approve` | `{ sql_digest }` | `200 { pending_report, query: { id, name } }`. Creates the report (owned by the approving admin, tagged `imported`), shares it with the dashboard's group, attaches the waiting tiles and queues their refresh. `409` if `sql_digest` is not the row's current digest. `422` if the SQL fails the checks the query editor applies when saving. |
| `POST /pending-reports/:id/reject` | — | `200 { pending_report }`. Deletes the waiting tiles. |

```text
PendingReport { id, group: {id,name}, name, description, sql, sql_digest, param_info: [...],
                source_site, imported_by: BasicUser, created_at, waiting_tiles: [{id,title}],
                status, reviewed_by, reviewed_at }
```

Approval never runs the SQL; the first run happens in the background refresh, with the usual read-only, time and row limits.

## Site settings

The feature and outside-sharing switches and the two limits are ordinary site settings (see [data-model.md](../data-model.md#site-settings-and-constants)); the tab links to them filtered by `data_explorer_dashboard`.
