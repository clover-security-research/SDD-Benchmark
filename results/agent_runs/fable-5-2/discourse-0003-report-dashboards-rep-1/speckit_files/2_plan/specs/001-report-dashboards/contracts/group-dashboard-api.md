# Contract: Group dashboard API (signed-in members, report managers, admins)

JSON endpoints used by the Ember app on the group Reports page. They are plain plugin endpoints (research R2), not part of the versioned `/api/data-explorer/…` surface.

## Common rules

- **Base path**: `/g/:group_name/reports`. All routes below are declared before the existing `/g/:group_name/reports/:id`.
- **Feature off** (`data_explorer_enabled` or `data_explorer_dashboards_enabled` false): every route answers `404`.
- **Authentication**: a signed-in user (session, or an API key for that user). Anonymous → `404`.
- **Roles** (evaluated on every request, FR-005):

  | Role | Rule |
  |---|---|
  | member | Member of the group, or admin |
  | manager | Admin, owner of the group, or marked report manager who is still a member |
  | granter | Admin or owner of the group |

- **Errors**

  | Status | When | Body |
  |---|---|---|
  | `404` | Unknown group; caller is not a member; the tile, link, subscription or recipient does not exist, is on another dashboard, or is not visible to the caller | Standard Discourse not-found |
  | `403` | Member without the role the action needs | `{ "errors": [..], "error_type": "invalid_access" }` |
  | `409` | `lock_version` does not match the dashboard | `{ "errors": ["…reload…"], "error_type": "dashboard_changed", "lock_version": <current> }` |
  | `422` | Validation failure | `{ "errors": [..], "field": "<name>", "param": "<identifier, for parameter errors>" }` |
  | `422` | Confirmation needed (FR-039) | `{ "error_type": "confirmation_required", "impact": Impact }` |
  | `429` | Rate limit | Standard |

- **Writes that change the dashboard's structure** (tile create, update, delete, layout, import) take `lock_version` and return the new one.
- Ids are numeric and are never sufficient on their own: every lookup is scoped to the group in the path and to what the caller may see.
- Secrets (`secret_key`, digests) are never serialised. Share and embed **URLs** are serialised only to managers.

## Shapes

```text
Dashboard {
  group: { id, name, full_name },
  lock_version: integer,
  can_manage: boolean,
  can_grant_managers: boolean,
  outside_sharing_enabled: boolean,
  max_tiles: integer,
  tiles: [Tile | RestrictedTile],          // in position order; only what the caller may receive
  my_subscriptions: [Subscription]         // the caller's own
}

Tile {
  id, title, visualization: "table"|"number"|"bar"|"line", size: "1x1"|"2x1"|"2x2", position,
  state: "waiting_for_first_refresh"|"refreshed"|"refresh_failed"|"params_invalid"|"waiting_for_approval",
  refreshed_at: ISO-8601 | null,
  result: Result | null,
  // managers and admins only:
  report: { id, name } | null,
  params: { <identifier>: <string> },
  shared_with_group: boolean,
  audience_groups: [{ id, name }],         // present when the audience is narrower than the group
  last_error: string | null,
  visualization_fallback: boolean,         // the chosen visualization does not fit the result
  sharing_summary: { share_links, embed: boolean, subscriptions, outside_recipients, suspended }
}

RestrictedTile { id, position, size, restricted: true }   // managers only; no title, params or result

Result {
  columns: [string], rows: [[string|null]], result_count: integer, truncated: boolean,
  colrender: { <column index>: <kind> },
  relations: { <kind>: [object] },         // resolved for the caller (research R7)
  hidden_relations: { <kind>: [id] }       // only when the site shows detailed 404s, as today
}

Impact { share_links, embeds, subscriptions, outside_recipients }   // counts
```

In the dashboard response a table tile's `rows` holds at most 100 rows.

## Viewing

| Method and path | Role | Response |
|---|---|---|
| `GET /dashboard.json` | member | `{ dashboard: Dashboard }`. Runs no report. Records the caller's daily view. |
| `GET /dashboard/tiles/:tile_id.json` | member who may see the tile | `{ tile: Tile }` with the full stored result. |

## Tiles (manager)

| Method and path | Request | Response |
|---|---|---|
| `GET /dashboard/available-reports.json` | — | `{ group_reports: [Report], other_reports: [Report] }` where `Report = { id, name, description, param_info: [...], usable: boolean, unusable_reason: "current_user_param"|null, groups: [{id,name}] }`. Hidden reports are never listed. No SQL. |
| `POST /dashboard/tiles` | `{ lock_version, tile: { query_id, title, visualization, size, params } }` | `201 { tile: Tile, lock_version }`. The report choice and parameters are re-checked (FR-009, FR-011, FR-012); a first refresh is enqueued. |
| `PUT /dashboard/tiles/:tile_id` | `{ lock_version, tile: { title?, visualization?, size?, query_id?, params? }, confirm_impact?: true }` | `200 { tile, lock_version }`. Changing `query_id` or `params` while the tile has outside sharing or subscriptions needs `confirm_impact`. |
| `DELETE /dashboard/tiles/:tile_id` | `{ lock_version, confirm_impact?: true }` | `200 { lock_version }`. Needs `confirm_impact` when links, an embed or tile subscriptions will end. |
| `PUT /dashboard/layout` | `{ lock_version, tile_ids: [id, …] }` | `200 { lock_version }`. `tile_ids` must be exactly the dashboard's tiles (including restricted ones), otherwise `409`. |
| `POST /dashboard/tiles/:tile_id/refresh` | — | `202 { queued: true }`. Once per minute per tile, otherwise `429`. |
| `GET /dashboard/tiles/:tile_id/impact.json` | — | `{ impact: Impact }` |

## Sharing panel (manager)

Available only while outside sharing is on **and** the tile's report is shared with this group; otherwise `GET` reports why and the writes answer `422` with `error_type: "outside_sharing_unavailable"`.

| Method and path | Request | Response |
|---|---|---|
| `GET /dashboard/tiles/:tile_id/sharing.json` | — | `{ available, unavailable_reason: "report_not_shared_with_group"|"outside_sharing_disabled"|null, embedding_hosts_configured: boolean, share_links: [ShareLink], embed: Embed|null }` |
| `POST /dashboard/tiles/:tile_id/share-links` | `{ expires_in_days: 7|30|90|null }` (default 90, `null` = never) | `201 { share_link: ShareLink }` |
| `DELETE /dashboard/tiles/:tile_id/share-links/:id` | — | `204`. Revokes. |
| `POST /dashboard/tiles/:tile_id/share-links/:id/confirm` | — | `200 { share_link }`. Re-enables a suspended link; the caller becomes responsible. |
| `PUT /dashboard/tiles/:tile_id/embed` | `{ acknowledged: true }` | `200 { embed: Embed }`. `422` without the acknowledgement or with no embedding host configured. |
| `DELETE /dashboard/tiles/:tile_id/embed` | — | `204`. Every copy of the snippet stops working. |
| `POST /dashboard/tiles/:tile_id/embed/regenerate` | — | `200 { embed }` with a new address. |
| `POST /dashboard/tiles/:tile_id/embed/confirm` | — | `200 { embed }`. Re-enables a suspended embed. |

```text
ShareLink { id, url, status: "active"|"expired"|"suspended", suspended_reason,
            created_by: BasicUser, responsible: BasicUser, created_at, expires_at|null, view_count }
Embed     { url, snippet, status: "active"|"suspended", suspended_reason,
            enabled_by: BasicUser, responsible: BasicUser, created_at }
```

Revoked links are not listed.

## Subscriptions

| Method and path | Role | Request | Response |
|---|---|---|---|
| `GET /dashboard/subscriptions.json` | member | — | Managers: every subscription with its recipients. Others: their own only. |
| `POST /dashboard/subscriptions` | member | `{ subscription: { tile_id|null, name?, frequency, day_of_week?, day_of_month?, time_of_day: "HH:MM", timezone, skip_empty, allow_add_colleague?, format, recipients?: { usernames: [], emails: [] } } }` | `201 { subscription }`. Without `recipients` the caller subscribes themselves. A non-manager sending `recipients` (other than themselves) → `403`. |
| `PUT /dashboard/subscriptions/:id` | manager, or the member who owns a self-subscription | Same fields, without `recipients` | `200 { subscription }` |
| `DELETE /dashboard/subscriptions/:id` | as above | — | `204` |
| `POST /dashboard/subscriptions/:id/recipients` | manager | `{ usernames: [], emails: [], format? }` | `200 { subscription }`. Usernames must be current members. An email of a current member is added as that member. Outside addresses over the limit → `422` stating the limit. |
| `PUT /dashboard/subscriptions/:id/recipients/:recipient_id` | manager, or the recipient themselves | `{ paused?, format?, time_of_day? }` | `200 { recipient }` |
| `DELETE /dashboard/subscriptions/:id/recipients/:recipient_id` | manager, or the recipient themselves | — | `204` |
| `POST /dashboard/subscriptions/:id/recipients/:recipient_id/confirm` | manager | — | `200 { recipient }`. Re-enables a suspended outside recipient. |

```text
Subscription { id, target: { type: "tile"|"dashboard", tile_id|null, title }, name, frequency, day_of_week, day_of_month,
               time_of_day, timezone, skip_empty, allow_add_colleague, created_by: BasicUser, next_delivery_at,
               recipients: [Recipient] }
Recipient    { id, user: BasicUser|null, email|null, format, time_of_day|null, paused,
               added_via: "self"|"manager"|"colleague", added_by: BasicUser|null, added_by_email|null,
               status: "active"|"unconfirmed"|"suspended", last_delivered_at, last_skip_reason }
```

Outside email addresses appear only in responses to managers and admins.

## Report managers (granter)

| Method and path | Request | Response |
|---|---|---|
| `GET /report-managers.json` | — | `{ owners: [BasicUser], marked: [{ user: BasicUser, granted_by: BasicUser, created_at }] }`. Also readable by managers. |
| `PUT /report-managers/:username` | — | `200`. The user must be a current member and not an owner. Idempotent. |
| `DELETE /report-managers/:username` | — | `204`. Suspends the outside sharing that person was responsible for and notifies the remaining managers. |

## Export and import (manager)

| Method and path | Request | Response |
|---|---|---|
| `GET /dashboard/export` | — | `200`, `Content-Type: application/json`, `Content-Disposition: attachment; filename="<group name>.dcdashboard.json"`. Body per [dashboard-export.schema.json](./dashboard-export.schema.json). Logged. |
| `POST /dashboard/import/preview` | `multipart/form-data`: `file` | `200 { plan: ImportPlan, plan_digest }`, or `422 { errors, tile_index?, field? }`. Changes nothing. |
| `POST /dashboard/import` | `multipart/form-data`: `file`, `plan_digest`, `lock_version` | `200 { dashboard: Dashboard }`. `409` when the digest no longer matches (file, dashboard or site state changed since the preview). All-or-nothing. |

```text
ImportPlan {
  source_site, group, tile_count,
  tiles: [{ index, title, visualization, size,
            report: { name, action: "use_existing"|"create"|"needs_approval", existing_query_id|null } }],
  reports_to_create: [{ name, description, sql }],     // admins only; this is what the admin confirms
  reports_needing_approval: [{ name }],
  will_end: Impact                                      // on the tiles being replaced
}
```

The file's SQL is echoed back only in `reports_to_create`, and only to an admin.

## Delivery files

| Method and path | Role | Response |
|---|---|---|
| `GET /data-explorer/delivery-files/:id.csv` | The signed-in recipient of that delivery, still a member, still allowed to see the tile | `200 text/csv` attachment. Anything else `404`. |
