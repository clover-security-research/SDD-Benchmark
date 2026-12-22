# Contract: Authenticated HTTP API (JSON)

**Feature**: `001-report-dashboards` | [plan.md](../plan.md) | [data-model.md](../data-model.md)

These are classic Rails JSON endpoints (research R2), registered in `plugins/discourse-data-explorer/config/routes.rb` inside `Discourse::Application.routes.draw`.

## Common rules

- Every endpoint answers **404** when `Dashboards.enabled?` is false (FR-001).
- Every endpoint answers **404** when the group does not exist, or when the user is neither a member nor an admin. This is the same response as `group_reports_index` (FR-005, US1-AS7).
- **403** (`Discourse::InvalidAccess`) is returned when a member calls a manager-only endpoint. "M" in the tables below means manager-only; managers include owners and admins.
- Validation failures answer **422** with `{ "errors": [...], "error_type": "invalid_parameters", "extras": { "tile_errors"?: [...], "param_errors"?: [...] } }`.
- Writes require CSRF (standard Ember `ajax`).
- Writes are implemented as `Service::Base` services, and controllers map outcomes with `on_success`, `on_failed_policy`, `on_failed_contract` and `on_model_not_found`.
- Successful deletes answer **204** (`head :no_content`) and creates answer **201** with the created object (CLAUDE.md HTTP rules).

Base path: `/g/:group_name/reports`

## Dashboard

### `GET /dashboard.json` — members

This endpoint never runs a report (FR-014).

```json
{
  "dashboard": {
    "group": { "id": 41, "name": "support" },
    "can_manage": true,
    "can_appoint_managers": false,
    "max_tiles": 24,
    "embedding_available": true,
    "tiles": [
      {
        "id": 7,
        "title": "Backlog — last 2 weeks",
        "visualization": "bar",
        "size": "two_by_one",
        "position": 0,
        "state": "live",
        "query": { "id": 12, "name": "Ticket backlog by priority" },
        "params": { "days": "14" },
        "result": {
          "columns": ["priority", "count"],
          "rows": [["high", 12]],
          "colrender": {},
          "relations": {},
          "row_count": 4,
          "truncated": false
        },
        "refreshed_at": "2026-12-12T08:01:00Z",
        "manager": {
          "last_error": null,
          "last_error_at": null,
          "needs_resave": false,
          "refresh_available_at": "2026-12-12T08:02:00Z",
          "embed_enabled": false,
          "share_link_count": 1,
          "awaiting_review": false
        }
      }
    ],
    "my_subscriptions": [{ "id": 3, "tile_id": 7 }, { "id": 4, "tile_id": null }]
  }
}
```

- `manager` is present only when `can_manage` is true (US1-AS4). `query.id` and `params` are also manager-only, because members cannot change parameters (FR-010).
- `result.rows` is truncated to 100 in this payload.
- `result` is `null` when the tile has never refreshed, or when it is unavailable and the viewer is an admin. Admins get an extra `"unavailable_reason": "unshared|hidden|deleted"`.
- `relations` follows the existing `ResultFormatConverter` JSON shape so the existing result renderers work (FR-012).

### `GET /dashboard/picker.json` — M

Returns the reports the manager can choose from.

```json
{
  "group_reports": [
    {
      "id": 12,
      "name": "...",
      "description": "...",
      "param_info": [...],
      "usable": true
    },
    {
      "id": 13,
      "name": "My stats",
      "usable": false,
      "unusable_reason": "current_user_param"
    }
  ],
  "other_reports": [
    {
      "id": 20,
      "name": "...",
      "usable": false,
      "unusable_reason": "not_shared_with_group",
      "groups": ["finance"]
    }
  ]
}
```

- `other_reports` lists queries shared with any other group the manager belongs to; for admins, all visible queries.
- `other_reports` entries are always `usable: false` unless the report is also shared with this group (FR-008).

### `POST /dashboard/tiles` — M → 201 `{ "tile": <tile> }`

Body: `{ "query_id", "params": {..}, "visualization", "title", "size" }`

- The tile is appended at the last position.
- The refresh user is set to the current user, and `RefreshDashboardTile` is enqueued (US1-AS2).
- Audit: `dashboard_tile_created`.

Errors:

- 422 `param_errors: [{ "identifier": "days", "message": "'abc' is an invalid int - Not an integer" }]` (US1-AS3)
- 422 `tile_limit_reached`
- 422 `report_not_shared_with_group`
- 422 `current_user_param`

### `PUT /dashboard/tiles/:tile_id` — M → 200 `{ "tile": <tile> }`

- Accepts the same fields as create, all optional. The refresh user becomes the current user (FR-016).
- If `query_id` or `params` changed, a refresh is enqueued.
- If the title changed, the titles of tile subscriptions are updated.
- Audit: `dashboard_tile_updated`.

### `DELETE /dashboard/tiles/:tile_id` — M → 204

- Cascades the tile's result, share links and tile subscriptions.
- Audit: `dashboard_tile_removed`.

### `PUT /dashboard/layout` — M → 200 `{ "tiles": [{ "id", "position", "size" }] }`

Body: `{ "tiles": [{ "id": 7, "size": "two_by_two" }, ...] }`

- The array order is the new order.
- The body must list exactly the dashboard's tile IDs, otherwise 422.

### `POST /dashboard/tiles/:tile_id/refresh` — M → 202 `{ "refresh_available_at" }`

- 429 `{ "errors": ["This tile can be refreshed again in under a minute."], "extras": { "wait_seconds": 30 } }` when refreshed or requested less than one minute ago (FR-017, US1-AS5).
- 422 `needs_resave` when the tile is not `refreshable?`.
- When the result is stored, a MessageBus message is published on `/data-explorer/dashboards/:group_id`, restricted to group members and admins: `{ "type": "tile_refreshed", "tile_id" }`.

### `GET /dashboard/tiles/:tile_id/result.csv` — members

- Returns the full stored result as CSV with formula escaping (research R9).
- 404 if the tile is not visible to the user.

### `GET /dashboard/export` — M

- Responds with `Content-Disposition: attachment; filename=<group>.dcdashboard.json`.
- The body is described in [dcdashboard-file.md](./dcdashboard-file.md) (FR-040).

### `POST /dashboard/import/preview` — M

Body: `{ "file": <parsed dcdashboard JSON> }`. The request is limited to 1 MB, with an early 413 or 422.

200:

```json
{
  "tiles": [
    { "index": 0, "title": "...", "outcome": "attach", "query_id": 12 },
    { "index": 1, "title": "...", "outcome": "review" },
    { "index": 2, "title": "...", "outcome": "create" }
  ],
  "replaces_tile_count": 5
}
```

- The `create` outcome is only possible when the importer is an admin.
- 422 `{ "extras": { "tile_errors": [{ "index": 3, "title": "...", "message": "..." }] } }` for any failure, or `{ "errors": ["Unsupported version"] }` (FR-045).

### `POST /dashboard/import` — M → 200 `{ "dashboard": <as GET> }`

- Same body as preview. The server re-validates everything and applies it atomically (FR-041 to FR-045).
- Audit: `dashboard_imported`.

## Embedding and share links (tile Sharing panel)

### `GET /dashboard/tiles/:tile_id/sharing` — M

```json
{
  "share_links": [
    {
      "id": 5,
      "url": "https://forum/data-explorer/s/<token>",
      "created_by": { "username": "priya" },
      "expires_at": null,
      "revoked_at": null,
      "view_count": 12,
      "usable": true
    }
  ],
  "embedding": {
    "available": true,
    "unavailable_reason": null,
    "enabled": false,
    "snippet": null
  }
}
```

### `POST /dashboard/tiles/:tile_id/share-links` — M → 201 `{ "share_link": {...} }`

- Body: `{ "expires_in": "7d" | "30d" | "90d" | "never" }`, default `"90d"` (FR-032).
- Audit: `dashboard_share_link_created`.

### `DELETE /dashboard/tiles/:tile_id/share-links/:id` — M → 204

- Sets `revoked_at`.
- Audit: `dashboard_share_link_revoked`.

### `PUT /dashboard/tiles/:tile_id/embedding` — M → 200 `{ "embedding": {...} }`

- Body: `{ "enabled": true, "acknowledged": true }`.
- 422 `acknowledgement_required` if `acknowledged` is not true when enabling.
- 422 `no_embeddable_hosts` when no host is configured (US5-AS2).
- When enabled, `snippet` is:
  ```html
  <iframe src="https://forum/data-explorer/embed/<embed_key>?scheme=light" width="600" height="400" frameborder="0" loading="lazy" title="<escaped title>"></iframe>
  ```
- Audit: `dashboard_embed_enabled` or `dashboard_embed_disabled`.

## Subscriptions

### `GET /dashboard/subscriptions.json` — members

- Members receive only their personal subscriptions.
- Managers also receive every subscription of the group, with all recipients (FR-031): `email`, `username`, `format`, `paused`, `paused_reason`, `added_via`, and the effective `next_run_at` in ISO 8601 UTC with the effective timezone.
- Recipients never receive other recipients' manage tokens.

### `POST /dashboard/subscriptions` — members (personal) / M (team) → 201 `{ "subscription": {...} }`

Body:

```json
{
  "tile_id": 7,
  "frequency": "weekdays",
  "day_of_week": null,
  "day_of_month": null,
  "time": "08:30",
  "timezone": "Europe/Madrid",
  "format": "table_and_csv",
  "skip_when_empty": false,
  "personal": true,
  "usernames": [],
  "emails": []
}
```

- `tile_id: null` subscribes to the whole dashboard.
- `personal: true` ignores `usernames` and `emails` and makes the caller the only recipient.
- `personal: false` requires a manager. A member gets 403 (US3-AS7).
- The response includes `next_run_at` and `next_run_local`, the latter formatted in the chosen timezone (US2-AS1).
- 422 `already_subscribed` if a personal subscription already exists for that scope.
- 422 `email_limit_reached` with the limit in the message (US3-AS2).
- 422 for an invalid timezone, a `day_of_month` outside 1–28, or a non-member username.
- Audit: `dashboard_subscription_created`.

### `PUT /dashboard/subscriptions/:id` — owner (personal) / M

- Accepts the schedule fields, `skip_when_empty` and a default format.
- Recomputes `next_run_at` for recipients without overrides.

### `DELETE /dashboard/subscriptions/:id` — owner (personal) / M → 204

- Audit: `dashboard_subscription_removed`.

### `POST /dashboard/subscriptions/:id/recipients` — M → 201

- Body: `{ "usernames": [...], "emails": [...] }`.
- Adding a recipient who is already on the subscription is a no-op that reports success.

### `DELETE /dashboard/subscriptions/:id/recipients/:recipient_id` — M → 204

Managers can remove any recipient, including colleagues (FR-031).

### `PUT /dashboard/subscriptions/:id/take-ownership` — M → 200

- Sets `owner_id` to the current manager, which resumes external deliveries (FR-021, FR-031).
- Audit: `dashboard_subscription_owner_changed`.

## Report managers

### `GET /managers.json` — members

`{ "managers": [{ "username", "owner": true|false, "appointed_by" }], "can_appoint": bool }`

### `POST /managers` — owners/admins → 201

- Body: `{ "username" }`.
- 403 for non-owners (US7-AS2). 422 `not_a_member` (US7-AS3).
- Audit: `report_manager_added`.

### `DELETE /managers/:username` — owners/admins → 204

- 422 `cannot_unmark_owner`.
- Audit: `report_manager_removed`.

## Core plugin API addition (generic, research R15)

`register_group_history_action(name, id)` is added to `Plugin::Instance`.

- `GroupHistory.actions` includes registered names.
- IDs must be at least 100 and unique, otherwise registration raises.
- `BasicGroupHistorySerializer` does not redact `prev_value` and `new_value` for registered actions.
- The client already labels actions via `group_histories.actions.<name>`, which the plugin supplies.
