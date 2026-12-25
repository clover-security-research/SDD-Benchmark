# Contract: Signed-in API (members, report managers, admins)

**Feature**: `001-report-dashboards` | Related: [data-model.md](../data-model.md), [public-endpoints.md](./public-endpoints.md)

Classic Discourse JSON endpoints (not JSON:API), served by controllers in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/`. Requests use the session and CSRF token like every other Discourse XHR.

## Rules that apply to every endpoint here

- Plugin off or `data_explorer_dashboards_enabled` off → `404`.
- Unknown group, or caller is neither a current member of the group nor an admin → `404` (same body in both cases).
- Caller is a member but lacks the role in the **Role** column → `403`.
- Roles: **member** = current group member or admin; **manager** = effective report manager (admin, group owner, or designated member; see data model); **owner** = group owner or admin; **admin**.
- Role and report access are evaluated on every request (FR-020).
- Validation failures → `422` with `{ "errors": [...] }`; parameter problems add `"param_errors": { "<identifier>": "<message>" }`.
- Successful writes that return nothing useful → `204`. Creations → `201` with the created object.
- Report SQL is never returned by any endpoint here except Export.
- Tokens are returned only where stated.

`G` below stands for `/g/:group_name/reports/dashboard`.

## Dashboard

| Method & path | Role | Purpose |
|---------------|------|---------|
| `GET G.json` | member | Dashboard with the tiles this caller may see |
| `PUT G/layout` | manager | Save tile order. Body `{ "tile_ids": [..] }` — must be exactly the dashboard's tile ids; last write wins → `204` |
| `GET G/available-reports.json` | manager | Picker data: `{ group_reports: [...], other_reports: [...] }`; each `{ id, name, description, param_info, usable, unusable_reason }` |

`GET G.json` response

```json
{
  "dashboard": {
    "group_name": "support",
    "can_manage": false,
    "can_designate_managers": false,
    "max_tiles": 24,
    "tiles": [
      {
        "id": 12,
        "title": "Backlog — last 2 weeks",
        "visualization": "bar",
        "size": "2x1",
        "position": 0,
        "state": "ready",
        "refreshed_at": "2026-12-25T10:02:11Z",
        "result": {
          "columns": ["priority", "count"],
          "rows": [["high", "4"]],
          "row_count": 1,
          "shown_rows": 1,
          "truncated": false,
          "relations": {},
          "colrender": {}
        }
      }
    ]
  }
}
```

- `state` ∈ `ready`, `preparing` for members. Tiles in any other state, and tiles the caller cannot open, are omitted for members.
- `relations` / `colrender` are computed with the caller's own guardian.
- Managers additionally get, per tile: `query_id`, `query_name`, `params`, `source` (`group` | `other`), `state` values `unavailable`, `needs_attention`, `awaiting_approval`, `params_error`, `last_refresh_error` (category), `embed_enabled`, `share_link_count`, `can_share`. Admins additionally get `last_refresh_error_detail`.
- This request never runs a report.

## Tiles

| Method & path | Role | Purpose |
|---------------|------|---------|
| `POST G/tiles` | manager | Create. Body `{ tile: { query_id, title, visualization, size, params } }` → `201` tile |
| `PUT G/tiles/:tile_id` | manager | Update title, visualization, size, params, (query_id) → `200` tile |
| `DELETE G/tiles/:tile_id` | manager | Remove tile and everything attached → `204` |
| `POST G/tiles/:tile_id/refresh` | manager | Queue a refresh → `202`; more than one per minute per tile → `429` |

Refusals: report hidden, not openable by the caller, or dependent on the person running it → `422`; tile limit reached → `422` with an explanation; `tile_id` not on this group's dashboard → `404`.

## Report managers

| Method & path | Role | Purpose |
|---------------|------|---------|
| `GET G/managers.json` | manager | `{ owners: [user], designated: [{ user, designated_by }] }` |
| `PUT G/managers/:user_id` | owner | Designate a current member → `204`; non-member → `422` |
| `DELETE G/managers/:user_id` | owner | Remove designation → `204` (publishing cascade follows) |

## Subscriptions

| Method & path | Role | Purpose |
|---------------|------|---------|
| `GET G/subscriptions.json` | member | Member: subscriptions they receive. Manager: all, with every recipient and how each was added |
| `POST G/subscriptions` | member | Create. Body `{ subscription: { tile_id?, frequency, day_of_week?, day_of_month?, time_of_day, timezone, skip_when_empty, format, recipients? } }` |
| `PUT G/subscriptions/:id` | creator or manager | Change schedule / skip-when-empty |
| `DELETE G/subscriptions/:id` | creator or manager | Remove subscription |
| `POST G/subscriptions/:id/recipients` | manager | Body `{ usernames: [], emails: [] }` |
| `PUT G/subscriptions/:id/recipients/:recipient_id` | manager, or the recipient themself | `{ paused?, format?, time_of_day? }` |
| `DELETE G/subscriptions/:id/recipients/:recipient_id` | manager, or the recipient themself | Remove / unsubscribe |

- A member's `POST` may not include `recipients`; the member becomes the only recipient. Supplying others → `403`.
- `tile_id` must be a tile the caller can see.
- Usernames must be current group members → otherwise `422` naming the username.
- Emails: over the limit → `422` with the limit; any address that cannot be added → `422` with one generic message that does not say why.
- Recipient objects returned to managers: `{ id, user?: { id, username }, email?, added_via, added_by, paused, paused_reason, confirmed, format, time_of_day }`. `manage_token` is never returned.
- Recipient lists are returned to managers only; a member sees only their own recipient entry.

## Sharing (per tile)

| Method & path | Role | Purpose |
|---------------|------|---------|
| `GET G/tiles/:tile_id/sharing.json` | manager | `{ can_share, cannot_share_reason?, share_links: [...], embed: { available, enabled, snippet?, allowed_hosts: [...] } }` |
| `POST G/tiles/:tile_id/share-links` | manager | Body `{ expires_in_days: 7 | 30 | 90 | null }` (default 90) → `201` `{ share_link: { id, url, expires_at } }` — **the only response that contains the address** |
| `DELETE G/tiles/:tile_id/share-links/:id` | manager | Revoke → `204` |
| `PUT G/tiles/:tile_id/embed` | manager | Turn on; always issues a new token → `200` `{ embed: { enabled: true, snippet } }` |
| `DELETE G/tiles/:tile_id/embed` | manager | Turn off; token cleared → `204` |

- Listed share links: `{ id, created_by, created_at, expires_at, revoked_at, view_count, last_viewed_at, working }` — no address.
- Tile not built from a report shared with this group → `422` for both share links and embed, with the explanation shown in the panel.
- No embeddable hosts configured → `PUT .../embed` → `422`.
- Other `expires_in_days` values → `422`.

## Export and import

| Method & path | Role | Purpose |
|---------------|------|---------|
| `GET G/export` | manager | Download `<group>.dcdashboard.json` ([format](./dashboard-file-format.md)) with `Content-Disposition: attachment` |
| `POST G/import/preview` | manager | Multipart `file` → `200` plan, no changes |
| `POST G/import` | manager | Multipart `file` + `confirm=true` → `200` result; all-or-nothing |

Preview / result body

```json
{
  "import": {
    "tiles": [
      { "title": "Backlog", "outcome": "attach", "query_id": 41 },
      { "title": "New KPI", "outcome": "awaiting_approval" },
      { "title": "Other", "outcome": "create_report" }
    ],
    "removes": { "tiles": 5, "tile_subscriptions": 2, "share_links": 3, "embeds": 1 }
  }
}
```

- `outcome` is `attach`, `awaiting_approval` (non-admin importer) or `create_report` (admin importer only).
- Invalid file, unsupported version, over 1 MB, too many tiles, or any tile failing parameter checks → `422` `{ errors, failed_tile?: { index, title }, param_errors? }` and nothing changes.
- A non-admin import never creates or runs a report.

## Admin: import requests

Mounted in the plugin's admin engine (`/admin/plugins/discourse-data-explorer`), admin only (`403`/`404` per core admin conventions otherwise).

| Method & path | Purpose |
|---------------|---------|
| `GET report-requests.json` | Pending requests: `{ id, name, description, sql, group, requested_by, created_at, waiting_tiles, identical_report_id? }` |
| `POST report-requests/:id/approve` | Creates the report as the acting admin (tag `imported-dashboard`, shared with the group), attaches waiting tiles → `200` `{ query_id }` |
| `POST report-requests/:id/reject` | Discards the definition, notifies the requester → `204` |

Acting on a request that is no longer pending → `404`.

## Group serializer

No new attribute is added to `group_show`; the Dashboard tab is shown when `siteSettings.data_explorer_dashboards_enabled` and the existing `has_visible_data_explorer_queries` are both true. If implementation does add a group attribute, the group model's `Fields` interface and type test must be updated in the same change.
