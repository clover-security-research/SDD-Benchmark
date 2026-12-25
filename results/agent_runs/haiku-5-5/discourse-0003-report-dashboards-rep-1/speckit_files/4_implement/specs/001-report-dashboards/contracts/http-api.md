# HTTP Contract: Report Dashboards

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

All routes are added to `plugins/discourse-data-explorer/config/routes.rb` (the `Discourse::Application.routes.draw` block, where the existing `/data-explorer/queries/:id/run` route lives) and served by plain Rails controllers (research §19). Every route returns 404 when `data_explorer_enabled` or `data_explorer_dashboards_enabled` is off, except where noted.

Status codes follow CLAUDE.md: `200` with a body for reads and returned data, `201` for creates that return the new resource, `202` for the queued manual refresh, `204` for deletes and actions with no body, `4xx` for refusals.

Permission keys used below:

- **member**: `guardian.user_is_a_member_of_group?(group)` (existing).
- **manager**: a group owner, a row in `data_explorer_report_managers`, or an admin. Implemented as `guardian.can_manage_dashboard?(group)` (new, plugin `plugin.rb`).
- **public**: no sign-in. Access by token or key only.

The group is addressed by name, as the existing group reports routes do (`/g/:group_name/reports`).

## Member and manager JSON API

Base path: `/data-explorer/groups/:group_name/dashboard`.

### `GET /data-explorer/groups/:group_name/dashboard`

- **Auth**: member.
- **Behaviour**: Returns the dashboard and every tile with its stored result. **Runs no report** (FR-012). Result rows in the response are capped at 100 (research §12 and data-model `payload`).
- **200**

```json
{
  "dashboard": {
    "id": 3,
    "group_name": "marketing",
    "max_tiles": 24,
    "can_manage": false,
    "tiles": [
      {
        "id": 11,
        "title": "Signups this month",
        "visualization": "number",
        "size": "1x1",
        "position": 0,
        "embed_enabled": false,
        "state": "ready",
        "result": {
          "columns": ["count"],
          "rows": [["412"]],
          "result_count": 1,
          "refreshed_at": "2026-12-24T09:14:00Z",
          "refreshed_minutes_ago": 6
        },
        "note": null,
        "query": { "id": 42, "name": "Signups by month" }
      }
    ]
  }
}
```

- `state` is one of `ready`, `not_yet_refreshed`, `refresh_failed`, `no_longer_available`, `creator_no_access`, `parameters_need_review`.
- `result` is `null` for `not_yet_refreshed` and `no_longer_available`.
- `note` carries the text shown with `refresh_failed` and `parameters_need_review`.
- `can_manage` is `true` for managers. Member responses never include saved `params` (FR-007).
- **404** when the user is not a member of the group.

### `POST /data-explorer/groups/:group_name/dashboard/tiles`

- **Auth**: manager.
- **Body**: `{ "query_id": 42, "title": "...", "visualization": "table|number|bar|line", "size": "1x1|2x1|2x2", "params": { "start": "2026-01-01" } }`
- **201**: the new tile, with `state` as above. Body matches the tile object in `GET`.
- **422** when a saved parameter fails `cast_params` (names the parameter: "`start` is required", "`'x' is an invalid int`"). Nothing is saved.
- **422** when the dashboard already holds `data_explorer_dashboard_max_tiles` tiles. Message names the limit (US2 scenario 4).
- **403** when the user is not a manager. **404** when the report is not visible to the user (not in this group and not in one of the user's other groups, FR-005).

### `PATCH /data-explorer/groups/:group_name/dashboard/tiles/:id`

- **Auth**: manager.
- **Body**: any of `title`, `visualization`, `size`, `params`. Saving always sets `creator_user_id` to the acting manager (FR-014, edge case) and re-runs the parameter check.
- **200**: updated tile.
- **422** on parameter failure; **403** for a non-manager.

### `DELETE /data-explorer/groups/:group_name/dashboard/tiles/:id`

- **Auth**: manager.
- **Effect**: Removes the tile, destroys its share links, its subscriptions and its result (research §17).
- **204**

### `PUT /data-explorer/groups/:group_name/dashboard/layout`

- **Auth**: manager.
- **Body**: `{ "tile_ids": [11, 9, 12] }` (the complete new order; must list every tile exactly once).
- **204**. **422** if the list is not exactly the dashboard's tiles.

### `POST /data-explorer/groups/:group_name/dashboard/tiles/:id/refresh`

- **Auth**: manager.
- **Effect**: Enqueues `Jobs::RefreshDashboardTile` (research §6).
- **202**: `{ "queued": true, "refresh_available_at": "2026-12-24T09:15:00Z" }`
- **429** when this tile was refreshed in the last minute (FR-010), with `Retry-After`.

### `PATCH /data-explorer/groups/:group_name/dashboard/tiles/:id/embed`

- **Auth**: manager.
- **Body**: `{ "enabled": true }`
- **200**: `{ "embed_enabled": true, "embed_key": "a1b2c3d4e5f6", "snippet": "<iframe ...></iframe>" }`. The snippet contains the public URL and the `scheme` parameter, and no secret (FR-038). The snippet is built server-side and the client shows it as text, not as HTML.
- Turning off returns `embed_enabled: false` and clears the snippet. Embeds stop rendering at once (US5 scenario 5).

### `POST /data-explorer/groups/:group_name/dashboard/tiles/:id/share_links`

- **Auth**: manager.
- **Body**: `{ "expires_in": "7d|30d|90d|never" }` (default `90d`, FR-030).
- **201**: `{ "id": 5, "url": "https://site/data-explorer/share/<token>", "expires_at": "...", "view_count": 0 }`

### `DELETE /data-explorer/groups/:group_name/dashboard/share_links/:id`

- **Auth**: manager.
- **Effect**: Sets `revoked_at`. The link stops showing the tile at once (US4 scenario 5).
- **204**

### `GET /data-explorer/groups/:group_name/dashboard/tiles/:id/share_links`

- **Auth**: manager.
- **200**: `{ "share_links": [ { "id", "url", "expires_at", "revoked_at", "view_count" } ] }` for the Sharing panel.

### Reports picker and report managers

#### `GET /data-explorer/groups/:group_name/dashboard/reports`

- **Auth**: manager.
- **200**: `{ "group_reports": [ { "id", "name" } ], "other_reports": [ { "id", "name" } ] }`. `group_reports` are reports shared with the group; `other_reports` are the manager's own reports that are not shared with it (the add-tile picker's two sections).

#### `GET /data-explorer/groups/:group_name/dashboard/managers`

- **Auth**: group owner or admin (`can_manage_dashboard_managers?`); others get 403.
- **200**: `{ "managers": [ { "id", "user_id", "username", "created_at" } ] }`.

#### `POST /data-explorer/groups/:group_name/dashboard/managers`

- **Auth**: group owner or admin.
- **Body**: `{ "username": "<name>" }`.
- **201**: `{ "id", "user_id", "username" }`. **404** when the username is unknown. **422** when the user is not a group member or the row fails validation (for example, already a manager).

#### `DELETE /data-explorer/groups/:group_name/dashboard/managers/:user_id`

- **Auth**: group owner or admin.
- **204** on success; **404** when that user is not a manager of the group. Revoking also revokes share links that manager created (FR-030).

### Subscriptions

#### `POST /data-explorer/groups/:group_name/dashboard/subscriptions`

- **Auth**: member subscribes **self** to a tile or to the dashboard. Manager can also add other members and external emails (FR-017).
- **Body**:

```json
{
  "tile_id": 11,
  "frequency": "daily|weekdays|weekly|monthly",
  "send_time": "08:30",
  "weekday": 1,
  "day_of_month": 1,
  "timezone": "Europe/Madrid",
  "skip_empty": true,
  "format": "table|csv|table_csv",
  "recipients": [
    { "user": "alice" },
    { "email": "board@example.org" }
  ]
}
```

- `tile_id` null or absent means the whole dashboard (FR-023). `weekday` is used only for `weekly`, `day_of_month` only for `monthly`.
- **201**: subscription with its recipients and each recipient's `manage_url`.
- **422** when external recipients exceed `data_explorer_subscription_max_external_recipients` (US3 scenario 4), or a time zone or schedule is invalid.
- **403** when a non-manager adds recipients other than themselves.

#### `PATCH /data-explorer/groups/:group_name/dashboard/subscriptions/:id`

- **Auth**: creator or manager.
- **Body**: any of `frequency`, `send_time`, `weekday`, `day_of_month`, `timezone`, `skip_empty`. Recalculates `next_run_at`.
- **200**

#### `DELETE /data-explorer/groups/:group_name/dashboard/subscriptions/:id`

- **Auth**: creator or manager.
- **204**

#### `POST /data-explorer/groups/:group_name/dashboard/subscriptions/:id/recipients`

- **Auth**: manager (add anyone) or member (add self only). Also reachable from the manage page (colleague, see below).
- **Body**: `{ "user": "bob" }` or `{ "email": "x@example.org" }`.
- **201**. **422** over the external limit (US3 scenario 6).

#### `DELETE /data-explorer/groups/:group_name/dashboard/subscriptions/:id/recipients/:recipient_id`

- **Auth**: manager, or the recipient's own forum account.
- **204**

### Export and import

#### `GET /data-explorer/groups/:group_name/dashboard/export`

- **Auth**: manager.
- **200**: JSON body (format in [export-file.md](./export-file.md)), `Content-Disposition: attachment; filename="<group-name>-dashboard.json"` (FR-039, US6 scenario 1).

#### `POST /data-explorer/groups/:group_name/dashboard/import/preview`

- **Auth**: manager of this group, or admin (FR-040, FR-041).
- **Body**: the export document as JSON.
- **Behaviour**: Validates the whole file and writes nothing. Returns which reports match, which would be created, and which tiles fail.
- **200**: `{ "tiles": [ { "title", "report": { "name", "match": "existing|create", "query_id" }, "params_ok": true, "error": null } ], "importable": true }`
- **422** with `{ "error": "unsupported_version" }` for an unknown `version` (FR-044), or the list of failing tiles when `importable` is false (FR-043).

#### `POST /data-explorer/groups/:group_name/dashboard/import`

- **Auth**: as preview.
- **Body**: `{ "document": <export document>, "confirm": true }`. `confirm` must be `true` (the UI shows the preview first).
- **Behaviour**: Re-validates, then in one transaction replaces the tiles and layout (US6 scenario 2). Existing tiles' share links are revoked and their subscriptions deleted.
- **201**: `{ "dashboard": <as GET>, "created_reports": [ids] }`
- **422** when validation fails, in which case nothing changed (FR-043).
- **Note**: Creating reports that do not exist on the site is **admin-only** until the spec owner decides the blocking conflict (research §17). A non-admin receives `422` with the list of missing reports.

## Public endpoints (no sign-in)

### `GET /data-explorer/share/:token`

- **Auth**: public.
- **Behaviour**: Renders an HTML page with the tile title, stored result (up to 100 rows), "Refreshed N min ago" and a `Download CSV` button (FR-029). Increments `view_count` (FR-032).
- **Outcomes**:
  - Active link: 200 HTML.
  - Expired link: 410 HTML, "This link has expired" page, no result (US4 scenario 2).
  - Link to a tile removed from the dashboard, or whose report is no longer shared with the group: 404 HTML, "This report is no longer shared" page, no result (edge case).
  - Revoked, unknown or malformed token: 404 HTML, neutral "not found" page that reveals nothing (edge case).
- The page is server-rendered with escaped output only (CLAUDE.md, XSS rules).

### `GET /data-explorer/share/:token/csv`

- **Auth**: public. Same outcomes as above, but `404` and `410` are JSON-free plain pages.
- **200**: `text/csv` attachment of the stored result (full stored rows, up to `data_explorer_query_result_limit`). Counts as a view.

### `GET /data-explorer/embed/:embed_key`

- **Auth**: public, host-restricted (research §10).
- **Query params**: `scheme=light|dark` (default light; FR-036).
- **Behaviour**: Renders a standalone HTML view of the tile. Sets `Content-Security-Policy: frame-ancestors <EmbeddableHost origins>` and deletes `X-Frame-Options`.
- **Outcomes**:
  - Embedding on, host listed, Referer maps to a listed host: 200.
  - Referer not a listed host, or missing: 403 with a neutral page (FR-035, US5 scenario 2).
  - Unknown key, embedding off, or tile unavailable: 404 neutral page (edge case).
- For signed-in forum members only, the page shows an "Open in Discourse" link to the dashboard (FR-037).

### `GET /data-explorer/subscriptions/manage/:manage_token`

- **Auth**: public, by `manage_token` (FR-021).
- **Behaviour**: Shows the subscription's schedule, the recipient's own format and pause state, and actions: pause or resume, change format and time, unsubscribe, add a colleague's email (within the external limit). Shows no report results.
- **404** neutral page for unknown tokens.

### `POST /data-explorer/subscriptions/manage/:manage_token/:action`

- **Auth**: public by token, with the Rails CSRF token from the rendered form (the page is a normal HTML form, so CSRF protection stays on).
- **Actions**: `pause`, `resume`, `unsubscribe`, `update` (format and time; `send_time` is the subscription's time, the recipient picks format only), `add_colleague` (`email` field).
- **Responses**: `303` redirect back to the manage page with a flash, for HTML forms.
- **Scope**: Changes only the recipient's own row and, for `add_colleague`, adds one external row subject to the limit (US3 scenario 6).

## Errors

| Status | When |
|---|---|
| 403 | Authenticated but not permitted (non-manager write) |
| 404 | Not a member, unknown resource, or a public lookup that must not reveal existence |
| 410 | Expired share link (only this one; it is the single case where existence is confirmed) |
| 422 | Validation failure (parameters, limits, schedule, import checks) |
| 429 | Manual refresh inside the 1-minute window |

All error bodies use the Discourse shape `{ "errors": ["..."] }` for JSON, and the plugin's existing `format_query_error` style where a query error is shown.
