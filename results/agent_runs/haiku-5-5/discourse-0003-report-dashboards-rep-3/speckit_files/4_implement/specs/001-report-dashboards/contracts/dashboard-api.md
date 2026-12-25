# Contract: Dashboard JSON API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md)

All endpoints are under `/data-explorer/` and return JSON. Every endpoint returns **404** when `data_explorer_dashboards_enabled` is off or the plugin is disabled (FR-043). Write endpoints require a logged-in user and CSRF protection, as all Discourse mutations do.

Implementation uses the JSON:API Kit where the existing Kit API fits, and plain plugin controllers otherwise (research R2). The shapes below are the request and response contract. They do not fix the Kit or controller class.

## Conventions

- **Authorization**: a *viewer* is any member of the group or an admin (FR-007). A *manager* is an owner, a marked report manager or an admin (FR-017, FR-018). A *creator* of a tile is the manager who last saved it.
- **Refusal for non-members**: 404 with the same body the group Reports endpoints return today (`group_reports_index` raises `Discourse::NotFound`). Verified in T036; see research.md Implementation decisions.
- **Errors**: `{ "errors": [{ "code": "<code>", "message": "<sentence case>", "parameter": "<name, optional>", "retry_after": "<seconds, optional>" }] }`. Codes used here: `parameter_invalid`, `tile_limit_reached`, `tile_removed`, `recipient_limit_reached`, `refresh_rate_limited`, `refresh_budget_exhausted`, `report_unavailable`, `import_invalid_file`, `import_tile_failed`, `import_requires_admin`, `share_expiry_invalid`.
- **Status codes**: 200 for reads and state-changing actions that return data, 201 for creates with data, 202 when a refresh is queued, 204 for deletes with no body, 409 for conflicting concurrent edits, 422 for validation failures, 429 for rate limits.
- **Times**: ISO 8601 UTC. Relative age ("Refreshed N min ago") is computed by the client from `refreshed_at`.

## Dashboard

### `GET /data-explorer/groups/:group_id/dashboard`

Viewer. Returns the dashboard, creating it on first access (research C9). Reads stored results only and runs no report (FR-008, SC-002).

**200**

```json
{
  "dashboard": {
    "id": 12,
    "group_id": 4,
    "viewer_can_manage": true,
    "max_tiles": 24,
    "tiles": [
      {
        "id": 101,
        "position": 0,
        "title": "Weekly signups",
        "visualization": "bar",
        "size": "2x1",
        "query": { "id": 7, "name": "Signups by week" },
        "saved_params": { "start_date": "2026-12-01" },
        "allow_embedding": false,
        "creator": { "id": 3, "username": "maya" },
        "suspended": false,
        "availability": "available",
        "result": {
          "columns": ["week", "count"],
          "rows": [["2026-12-21", 41]],
          "row_count": 1,
          "truncated": false,
          "related": {},
          "colrender": {},
          "hidden_relations": {},
          "refreshed_at": "2026-12-24T09:40:00Z",
          "failed": false,
          "failure_reason": null
        },
        "duplicate_of_position": null,
        "subscribed_by_viewer": true
      }
    ]
  }
}
```

- `availability` is one of `available`, `report_unavailable` (report hidden or in no group), `needs_manager` (creator lost access), or `not_refreshed` (result is null, US1 AC3).
- `result` is `null` when the tile has never been refreshed.
- `result.rows` is capped at 100 (FR-022 display cap). `truncated` is true when the stored result had more.
- `related`, `colrender` and `hidden_relations` carry the same card payloads that report results use today (FR-005).
- A tile the viewer cannot see under `TileAccess` (`:viewer`) is omitted from `tiles` (FR-011). The count of omitted tiles is not returned.

**Performance**: one query for tiles, one for results, with preloads.

### `GET /data-explorer/groups/:group_id/dashboard/tile-sources`

Manager. Reports the manager may place on the dashboard (FR-003). **200**:

```json
{
  "sources": {
    "group_reports": [{ "id": 7, "name": "Signups by week", "parameters": [{ "identifier": "start_date", "type": "date", "default": null, "nullable": false }] }],
    "other_reports": []
  }
}
```

- **Gap recorded (T056)**: no endpoint in the original contract listed the picker's reports. The existing query listing is admin-only and cannot filter by group for managers, and the group Reports listing requires membership, so this action was added.
- A report is listed only when it is visible, is in at least one group and the manager can open it through one of their groups. Each section is capped at 100 reports.
- `parameters` lists the report's declared, non-internal parameters, so the editor needs no second request. The request spec asserts the query count and that no DE run occurs (SC-001, SC-002).

### `PUT /data-explorer/groups/:group_id/dashboard/layout`

Manager. Sets `position` for each tile. Body: `{ "tile_ids": [101, 98, 102] }` (full ordering). **200** with the dashboard body above. **422** `parameter_invalid` with `parameter: "tile_ids"` if the list is not exactly the dashboard's tile IDs.

## Tiles

### `POST /data-explorer/groups/:group_id/dashboard/tiles`

Manager. Adds a tile. Creator is the requesting manager (FR-009).

**Body**

```json
{
  "query_id": 7,
  "title": "Weekly signups",
  "visualization": "bar",
  "size": "2x1",
  "saved_params": { "start_date": "2026-12-01" }
}
```

- The picker source is either "This group's reports" (`query.groups` includes this group) or "Your other reports" (`query` accessible through any group of the manager). The server rejects a `query_id` the requester cannot open, with 422 `report_unavailable` (FR-003).
- `saved_params` is checked against the report's declared parameters (FR-004). Refusal names the parameter (FR-016).

**201** with `{ "tile": { ...tile body... } }`, and the refresh is queued. The write body has no `result`; clients reload the dashboard to show results.
**422** `tile_limit_reached` (US2 AC3), `parameter_invalid` (US2 AC2).
**Warning**: a duplicate tile (same query and params) is allowed. The response includes `"duplicate_of_position": n` so the UI can warn (edge case).

### `PATCH /data-explorer/dashboard/tiles/:id`

Manager. Updates `title`, `visualization`, `size`, `saved_params`, `allow_embedding`. Saving makes the requester the creator and clears `suspended_at` (FR-009, FR-010). Changing `allow_embedding` writes `dashboard_embedding_enabled` or `dashboard_embedding_disabled` to `GroupHistory` (FR-044).

**200** with `{ "tile": { ...tile body... } }`, and a refresh is queued. **422** `parameter_invalid` with `parameter`. **409** `tile_removed` if the tile was removed concurrently.

Members receive **403** (FR-015 and US2 AC5). Non-members receive **404**, as reads do.

### `DELETE /data-explorer/dashboard/tiles/:id`

Manager. Removes the tile, its result, share links and tile-scoped subscriptions. Writes `dashboard_tile_removed` (FR-044).

**204**. Members receive **403**.

### `POST /data-explorer/dashboard/tiles/:id/refresh`

Manager. Refresh now (FR-006). Queues a refresh as the tile's creator.

- **202** with `{ "queued": true, "tile_id": 101, "refresh_allowed_at": "..." }`.
- **429** `refresh_rate_limited` with `retry_after` seconds (also sent as the `Retry-After` header). Triggered by a second call within one minute for the same tile (US2 AC4).
- **422** `report_unavailable` when the creator can no longer refresh the tile (suspended or report not openable).
- **429** `refresh_budget_exhausted` when the site's 15-minute refresh budget is used up (research R7).

## Subscriptions

### `GET /data-explorer/groups/:group_id/dashboard/subscriptions`

Viewer. Returns subscriptions the viewer may see: the viewer's own, plus all of them for managers. Each recipient's email is shown to managers only and masked otherwise.

### `POST /data-explorer/groups/:group_id/dashboard/subscriptions`

Viewer for self-subscription (FR-019). Manager for team subscriptions (FR-020).

**Body**

```json
{
  "tile_id": 101,
  "skip_when_empty": true,
  "schedule": { "frequency": "weekdays", "deliver_time": "08:00", "time_zone": "Europe/London" },
  "format": "table_csv",
  "recipients": [{ "user_id": 9 }, { "email": "sponsor@example.org" }]
}
```

- `tile_id` omitted or null means the whole dashboard (FR-023).
- Self-subscription must omit `recipients` or send only the requester.
- Each email recipient counts toward the external limit (FR-020).

**201** with the subscription and its recipients (each recipient includes `next_delivery_at` in its own zone and `manage_link` only for the requester and for managers creating it, see `public-pages.md`).
**422** `recipient_limit_reached` (US4 AC2), `parameter_invalid`.

### `DELETE /data-explorer/subscriptions/:id`

Creator or manager. Removes the subscription and its recipients. Writes `dashboard_subscription_removed`.

**204**.

### `POST /data-explorer/subscriptions/:id/recipients`

Manager (adds group members or email-only addresses) or the sponsor's subscription creator.

**Body**: `{ "user_id": 9 }` or `{ "email": "name@example.org" }`.

- Adds a recipient with the subscription's default schedule (research C6).
- Email-only addresses are subject to the external limit (FR-020). Refusal: `recipient_limit_reached` with the limit in the message (US4 AC2).
- A user already on the subscription returns **422** with `parameter_invalid` on `user_id`.

**201** with the recipient.

### `PATCH /data-explorer/subscription-recipients/:id`

The recipient's own account, the sponsor, or a manager of the group may update `format`, `schedule` and `paused`. Changing `paused` does not affect other recipients (FR-025, research C6).

**200** with the recipient.

### `DELETE /data-explorer/subscription-recipients/:id`

Recipient's account, sponsor or a manager. Removes the recipient. Writes nothing to `GroupHistory` unless a manager removes it (then `dashboard_subscription_removed`).

**204**.

## Share links

### `POST /data-explorer/dashboard/tiles/:id/share-links`

Manager (FR-028). Body: `{ "expiry": "90" }` where `expiry` is `"7" | "30" | "90" | "never"`. Writes `dashboard_share_link_created`.

**201**

```json
{ "share_link": { "id": 5, "url": "https://forum.example.org/reports/share/AbC...", "expires_at": "2027-03-24T00:00:00Z", "view_count": 0 } }
```

**422** `share_expiry_invalid`.

### `POST /data-explorer/share-links/:id/revoke`

Manager of the tile (FR-031). Sets `revoked_at` and keeps the row (US5). Writes `dashboard_share_link_revoked`.

**200** with the share link (URL is shown but serves the revoked page).

### `GET /data-explorer/dashboard/tiles/:id/share-links`

Manager. Lists share links with `view_count`, `expires_at` and `revoked_at`.

## Export and import

### `GET /data-explorer/groups/:group_id/dashboard/export`

Manager or admin (FR-038). Returns the file described in [dashboard-file.md](./dashboard-file.md).

**200**, `Content-Type: application/json`, `Content-Disposition: attachment; filename="<group-name>.dcdashboard.json"`. The group name is sanitized to a safe filename. Writes nothing to `GroupHistory`.

### `POST /data-explorer/groups/:group_id/dashboard/import/preview`

Manager of this group, or admin (FR-039). Multipart body with `file`. Parses, validates and plans. Writes nothing.

**200**

```json
{
  "tiles": [
    { "position": 0, "title": "Weekly signups", "action": "attach", "query": { "id": 7, "name": "Signups by week" } },
    { "position": 1, "title": "Refunds", "action": "create", "query": null }
  ],
  "requires_admin": false,
  "can_import": true
}
```

- `action` is `attach` (existing accessible report with the same name and SQL, research R13) or `create` (admin only, research C1).
- `requires_admin: true` with `can_import: false` when a manager's file contains a `create` tile (research C1).

**422** `import_invalid_file` for a file that is not a valid version 1 dashboard file (US6 AC7). **422** `import_tile_failed` with `parameter` and tile `position` when a tile's saved parameters fail FR-004 (US6 AC5).

### `POST /data-explorer/groups/:group_id/dashboard/import`

Manager of this group, or admin. Multipart body with `file` and `confirm=true`. Runs the same validation as preview, then applies everything in one transaction. Replaces tiles and layout (FR-039). Writes `dashboard_imported` (FR-044).

**200** with the dashboard body.
**422** on any failure. Nothing changes (FR-041). The message names the failing tile.
**403** with `import_requires_admin` when a manager's file needs a new report (research C1).

## Compatibility

- No existing DE endpoint changes. The List tab continues to use existing endpoints (FR-043).
- No JSON:API Kit file is changed. Any Kit change needed would require `@discourse/dev-xp` coordination (CLAUDE.md).
