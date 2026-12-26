# Contract: Signed-in JSON API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Endpoints used by the forum UI. All are JSON, require a signed-in user and the usual CSRF token, and live in the Data Explorer plugin.

## Rules common to every endpoint

| Situation | Response |
|---|---|
| `data_explorer_enabled` or `data_explorer_dashboards_enabled` is off | `404` |
| Group unknown, or caller is neither a member nor an admin | `404` (identical body; FR-006) |
| Caller is a member but the action needs a report manager | `403` |
| Validation failure | `422` with `{ "errors": [...] }`; parameter errors also carry `{ "param_errors": { "<identifier>": "<message>" } }` |
| Rate limited | `429` |
| Success with nothing to return | `204` |
| Resource created | `201` with the resource |

Roles: **member** = current group member or admin. **manager** = admin, group owner, or member marked as report manager. **owner** = group owner or admin. **admin** = site admin.

No endpoint in this file accepts SQL, a report definition, or a list of groups to share a report with — except the import file upload, which is handled as described in [dashboard-file.md](./dashboard-file.md).

`:group_name` is the group's name. Routes are declared before the existing `/g/:group_name/reports/:id`.

---

## Dashboard

### `GET /g/:group_name/reports/dashboard` — member

Never runs a report. Response `200`:

```json
{
  "dashboard": {
    "group_id": 41,
    "can_manage": true,
    "can_assign_managers": true,
    "max_tiles": 24,
    "embedding_available": true,
    "tiles": [
      {
        "id": 7,
        "position": 0,
        "size": "2x1",
        "state": "ok",
        "title": "Backlog — last 2 weeks",
        "visualization": "bar",
        "refreshed_at": "2026-12-25T08:15:02Z",
        "result": {
          "columns": ["priority", "count"],
          "rows": [["high", "12"]],
          "row_count": 1,
          "truncated": false,
          "colrender": {},
          "relations": {}
        },
        "shareable": true,
        "manage": {
          "query_id": 12,
          "query_name": "Ticket backlog by priority",
          "params": { "days": "14" },
          "created_by": { "id": 3, "username": "maya" },
          "updated_by": { "id": 3, "username": "maya" },
          "error": null,
          "hint": null
        }
      }
    ]
  }
}
```

- `state`: `ok` | `pending` | `unavailable` | `restricted` | `waiting_for_report` | `declined` | `needs_attention` | `failed`.
- `result` is present only for `ok`, and for `failed` while the last good result is under 24 hours old. Rows are capped at 100 for tables and 500 for charts; `truncated` says so.
- `relations` / `colrender` have the shape report results use today and are built for the calling user only.
- A `restricted` tile carries `id`, `position`, `size` and `state` only — no title, no result (FR-012).
- For members who are not managers, `unavailable` / `needs_attention` / `waiting_for_report` / `declined` tiles carry `title` and `state` only.
- `manage` is present only when `can_manage` is true. `error` is the failure reason (FR-024); `hint` is e.g. `chart_fallback_to_table`.

### `PUT /g/:group_name/reports/dashboard/layout` — manager

Body `{ "tile_ids": [9, 7, 8] }`. Tiles not listed keep their relative order after the listed ones; unknown ids are ignored. `204`.

### `GET /g/:group_name/reports/dashboard/available-reports` — manager

`200`:

```json
{
  "group_reports": [{ "id": 12, "name": "…", "description": "…", "param_info": [] }],
  "other_reports": [{ "id": 30, "name": "…", "description": "…", "param_info": [] }]
}
```

`other_reports` are visible reports the caller can open through other groups (for an admin: all visible reports not shared with this group). Hidden reports and reports with a per-viewer parameter are never listed. No SQL.

---

## Tiles — manager

| Method and path | Body | Success |
|---|---|---|
| `POST /g/:group_name/reports/dashboard/tiles` | `{ "tile": { "query_id", "title", "visualization", "size", "params": {…} } }` | `201` tile |
| `PUT /g/:group_name/reports/dashboard/tiles/:id` | any of the fields above | `200` tile |
| `DELETE /g/:group_name/reports/dashboard/tiles/:id` | — | `204` |
| `POST /g/:group_name/reports/dashboard/tiles/:id/refresh` | — | `204` (queued) |

- `visualization` ∈ `table`, `number`, `bar`, `line`; `size` ∈ `1x1`, `2x1`, `2x2`; `title` 1–120 characters.
- `query_id` must be a visible report that is shared with the group or that the caller can open; otherwise `422` with the same message as for an unknown report.
- `params` are validated against the report's declarations: unknown identifiers, missing required values, wrong types and values outside a declared list are `422` with `param_errors`.
- At the tile limit, `POST` is `422` with an explanation.
- `refresh`: at most once per minute per tile, for everyone including admins; otherwise `429`. Refused with `422` for tiles that are not `active`.
- Deleting a tile ends its share links, embed, tile subscriptions and stored result.

---

## Report managers

| Method and path | Role | Success |
|---|---|---|
| `GET /g/:group_name/reports/dashboard/managers` | manager | `200` `{ "managers": [{ "user": {…}, "owner": false, "marked_by": {…} }] }` |
| `PUT /g/:group_name/reports/dashboard/managers/:user_id` | owner | `204` |
| `DELETE /g/:group_name/reports/dashboard/managers/:user_id` | owner | `204` |

`PUT` for a user who is not a member of the group is `422`. Removing a marking immediately suspends the links, embeds and team subscriptions that person created, unless they are an owner or admin.

---

## Subscriptions

| Method and path | Role | Notes |
|---|---|---|
| `GET /g/:group_name/reports/dashboard/subscriptions` | member | Members get their own; managers get all, including recipients |
| `POST /g/:group_name/reports/dashboard/subscriptions` | member (self) / manager (team) | `201` |
| `PUT /g/:group_name/reports/dashboard/subscriptions/:id` | creator of a self-subscription / manager | `200` |
| `DELETE /g/:group_name/reports/dashboard/subscriptions/:id` | creator of a self-subscription / manager | `204` |
| `POST /g/:group_name/reports/dashboard/subscriptions/:id/recipients` | manager | `201` |
| `DELETE /g/:group_name/reports/dashboard/subscriptions/:id/recipients/:recipient_id` | manager | `204` |
| `POST /g/:group_name/reports/dashboard/subscriptions/:id/reinstate` | manager | `200`; caller becomes owner |

Create body:

```json
{
  "subscription": {
    "tile_id": 7,
    "team": false,
    "frequency": "weekdays",
    "weekday": null,
    "time": "08:30",
    "timezone": "Europe/Madrid",
    "format": "table_csv",
    "skip_empty": true,
    "recipients": { "user_ids": [], "emails": [] }
  }
}
```

- `tile_id: null` targets the whole dashboard. `frequency` ∈ `daily`, `weekdays`, `weekly` (needs `weekday` 0–6), `monthly`. `format` ∈ `table`, `csv`, `table_csv`. `timezone` must be a known IANA zone.
- `team: false`: `recipients` is ignored; the caller is the only recipient.
- `team: true` (manager): every `user_id` must be a current group member; `emails` must be valid, not blocked, and within `data_explorer_subscription_max_external_recipients` — otherwise `422` naming the rule. The response for an email never depends on whether it belongs to a forum account.
- Recipient objects returned to managers: `id`, `user` or `email`, `format`, `time`, `paused`, `pause_reason`, `added_via`, `added_by`, `pending`. Manage codes are never returned.
- A member's own subscription includes `manage_url` for that member only.

---

## Share links — manager

| Method and path | Body | Success |
|---|---|---|
| `GET /g/:group_name/reports/dashboard/tiles/:tile_id/share-links` | — | `200` list |
| `POST /g/:group_name/reports/dashboard/tiles/:tile_id/share-links` | `{ "expires_in_days": 90, "acknowledged": true }` | `201` |
| `DELETE /g/:group_name/reports/dashboard/tiles/:tile_id/share-links/:id` | — | `204` (revoked, irreversible) |
| `POST /g/:group_name/reports/dashboard/tiles/:tile_id/share-links/:id/reinstate` | — | `200`; caller becomes owner |

- `expires_in_days` ∈ `7`, `30`, `90`, `null` (never); omitted means `90`. `acknowledged` must be `true`.
- `422` when the tile is not active or its report is not shared with the group (FR-012, FR-038).
- Link object: `id`, `url`, `created_by`, `created_at`, `expires_at`, `revoked_at`, `suspended`, `view_count`, `last_viewed_at`, `status` (`active` | `expired` | `revoked` | `suspended`). `url` is returned for `active` links only.
- A revoked link cannot be reinstated.

## Embedding — manager

| Method and path | Body | Success |
|---|---|---|
| `GET /g/:group_name/reports/dashboard/tiles/:tile_id/embed` | — | `200` `{ "embed": null }` or embed object |
| `PUT /g/:group_name/reports/dashboard/tiles/:tile_id/embed` | `{ "enabled": true, "acknowledged": true }` | `200` embed object |
| `PUT /g/:group_name/reports/dashboard/tiles/:tile_id/embed` | `{ "enabled": false }` | `204` |
| `POST /g/:group_name/reports/dashboard/tiles/:tile_id/embed/reinstate` | — | `200`; caller becomes owner |

- Enabling is `422` when no embedding host is configured, when the tile is not active, or when its report is not shared with the group.
- Embed object: `url`, `snippet`, `created_by`, `created_at`, `suspended`.
- Enabling when already enabled returns the existing embed unchanged. Disabling then enabling returns a new `url`; the old one stays dead.

## Suspended items — manager

`GET /g/:group_name/reports/dashboard/suspended-items` → `200` `{ "share_links": [...], "embeds": [...], "subscriptions": [...] }`, each with its former owner and the time it was suspended. Reinstate through the endpoints above; remove through the ordinary delete / revoke / disable endpoints.

---

## Export and import — manager

| Method and path | Notes |
|---|---|
| `GET /g/:group_name/reports/dashboard/export` | Download; `Content-Disposition: attachment; filename="<group>.dcdashboard.json"` |
| `POST /g/:group_name/reports/dashboard/import/preview` | multipart `file`; no changes |
| `POST /g/:group_name/reports/dashboard/import` | multipart `file`, `digest`, `confirm=true` |

Preview response `200`:

```json
{
  "digest": "9f2c…",
  "tiles": [
    { "index": 0, "title": "Backlog", "report_name": "Ticket backlog by priority", "outcome": "ready" },
    { "index": 1, "title": "Churn", "report_name": "Churn by month", "outcome": "waiting_for_admin" }
  ],
  "will_remove": { "tiles": 3, "share_links": 2, "embeds": 1, "subscriptions": 4 }
}
```

- `outcome` ∈ `ready`, `waiting_for_admin`, and for admin callers `will_create_report` (with the report's `sql` included so the admin sees what will be created).
- Any failure is `422` with `{ "errors": [...], "tile_index": <n or null>, "rule": "<rule>" }` and nothing changes (FR-058). Rules: `too_large`, `malformed`, `unsupported_version`, `unknown_key`, `too_many_tiles`, `unknown_visualization`, `unknown_size`, `title_too_long`, `invalid_report`, `per_viewer_parameter`, `invalid_params`.
- `import` is `409` when `digest` does not match the uploaded file, and `422` without `confirm=true`. Success is `200` with the new dashboard payload.

---

## Proposed reports — admin

Mounted with the plugin's admin routes (`/admin/plugins/discourse-data-explorer/…`).

| Method and path | Success |
|---|---|
| `GET /admin/plugins/discourse-data-explorer/report-proposals?status=pending` | `200` list with `name`, `description`, `sql`, `proposed_by`, `group`, `waiting_tiles`, `created_at`, `status` |
| `POST /admin/plugins/discourse-data-explorer/report-proposals/:id/approve` | `200` `{ "query_id": … }` |
| `POST /admin/plugins/discourse-data-explorer/report-proposals/:id/reject` | `204` |

Non-admins get `404`. Deciding an already decided proposal is `422`. Approval is the only request in this feature that turns text from an import file into a report.

---

## Existing endpoints

Unchanged: `/g/:group_name/reports`, `/g/:group_name/reports/:id`, `/g/:group_name/reports/:id/run`, everything under `/api/data-explorer/`, and the admin query endpoints.
