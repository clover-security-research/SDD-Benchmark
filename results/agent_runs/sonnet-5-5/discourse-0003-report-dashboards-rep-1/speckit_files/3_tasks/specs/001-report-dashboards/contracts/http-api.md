# Contract: authenticated group-scoped endpoints

Base: Discourse app routes registered in the plugin's `config/routes.rb`. All require login unless stated, return JSON, and respond `404` (not `403`) when the feature setting is off, the group is not visible to the user, or the user is not entitled to know the dashboard exists. Mutations are `POST`/`PUT`/`PATCH`/`DELETE` with CSRF. `:group_name` is the group's name (follows renames, FR edge case).

Roles: **member** = group member, **manager** = owner or marked manager, **admin**. "Entitled" means `DashboardTiles::Access` (research D-05).

## Dashboard

| Method & path | Who | Success | Notes |
|---|---|---|---|
| `GET /g/:group_name/reports/dashboard` | member, admin | `200` | Tiles in order. Each tile: `id, title, visualization, size, position, state` (`ok|refreshing|failed|inactive|locked`), and, only when entitled and live, `columns, rows (≤100), relations cards, refreshed_at, truncated`. `locked` tiles carry the title only. `can_manage` flag. Never runs a report. |
| `POST /g/:group_name/reports/dashboard/tiles` | manager, admin | `201` | Body: `query_id, title, visualization, size, parameters`. Queues first refresh. `422` with `parameter` name on bad parameters; `422` limit message at max tiles; `404` if the report is hidden or not openable by the manager. |
| `PUT /g/:group_name/reports/dashboard/tiles/:id` | manager, admin | `200` | Editable: `title, visualization, size, parameters`. `query_id` is rejected if present and different (`422`). Editor becomes creator. Returns `fallback: "table"` when Number/Chart cannot render. |
| `DELETE /g/:group_name/reports/dashboard/tiles/:id` | manager, admin | `204` | Requires `confirm=true` when the tile has links or subscriptions; the `GET …/tiles/:id/impact` response lists what will be removed (counts). |
| `GET /g/:group_name/reports/dashboard/tiles/:id/impact` | manager, admin | `200` | `{share_links, subscriptions, embedding}` |
| `PUT /g/:group_name/reports/dashboard/layout` | manager, admin | `200` | Body: `tile_ids: [..]` in desired order. Server reconciles (research D-02) and returns the full ordered list plus `layout_changed`. Never loses or duplicates tiles. |
| `POST /g/:group_name/reports/dashboard/tiles/:id/refresh` | manager, admin | `204` | `429` + "try again shortly" within one minute (per tile). |
| `GET /g/:group_name/reports/dashboard/tiles/:id/csv` | entitled member, admin | `200 text/csv` | Full stored result (cap D-04); `404` if not entitled/live. |
| `GET /g/:group_name/reports/dashboard/available_reports` | manager, admin | `200` | `{group_reports: [...], other_reports: [...]}`; hidden reports excluded (FR-004). |

## Managers

| Method & path | Who | Success |
|---|---|---|
| `GET /g/:group_name/reports/managers` | member, admin | `200` list `{user, granted_by}` |
| `PUT /g/:group_name/reports/managers/:user_id` | owner, admin | `204` (user must be a member) |
| `DELETE /g/:group_name/reports/managers/:user_id` | owner, admin | `204` |

## Subscriptions

Body fields: `tile_id` (null = dashboard), `frequency` (`daily|weekdays|weekly|monthly`), `local_time`, `timezone`, `day_of_week`, `day_of_month`, `skip_when_empty`, `format` (for the creator's own recipient).

| Method & path | Who | Success |
|---|---|---|
| `GET /g/:group_name/reports/subscriptions` | member (own), manager/admin (all) | `200` with `state` (`active|suspended`) and recipients (manager sees emails and who added them; a member sees only their own) |
| `POST /g/:group_name/reports/subscriptions` | member (self only), manager/admin (with `recipients`) | `201`. `422` if not entitled (members) or limit exceeded. `recipients: [{user_id}|{email}, ...]` allowed for managers only. |
| `PATCH /g/:group_name/reports/subscriptions/:id` | creator while eligible, manager/admin | `200` |
| `POST /g/:group_name/reports/subscriptions/:id/recipients` | manager/admin | `201`; same limits and generic refusals as the manage page |
| `DELETE /g/:group_name/reports/subscriptions/:id/recipients/:recipient_id` | manager/admin; a member for their own | `204`; last recipient removed → subscription removed |
| `POST /g/:group_name/reports/subscriptions/:id/takeover` | manager/admin | `200` makes caller the creator |
| `DELETE /g/:group_name/reports/subscriptions/:id` | creator, manager/admin | `204` |

## Sharing (managers)

| Method & path | Who | Success |
|---|---|---|
| `GET /g/:group_name/reports/dashboard/tiles/:id/sharing` | manager, admin | `200`: `{embed: {enabled, available, unavailable_reason, snippet}, links: [{id, token_hint, expires_at, view_count, revoked_at}]}` |
| `POST …/tiles/:id/share_links` | manager, admin | `201` with `{id, url, expires_at}`; `url` appears **only** in this response. Body `expires_in_days` ∈ `7,30,90,null`; default 90. |
| `DELETE …/tiles/:id/share_links/:link_id` | manager, admin | `204`, effective immediately |
| `PUT …/tiles/:id/embedding` | manager, admin | `200`; body `{enabled, acknowledged_exposure}`; enabling requires `acknowledged_exposure: true` (`422` otherwise) and at least one embeddable host (`422` otherwise) |

## Export / import

| Method & path | Who | Success |
|---|---|---|
| `GET /g/:group_name/reports/dashboard/export` | manager, admin | `200` file `<group>.dcdashboard.json`, schema in [dashboard-export.schema.json](./dashboard-export.schema.json). Admin: includes SQL. Non-admin: fingerprint only. |
| `POST /g/:group_name/reports/dashboard/import/preview` | manager (own group), admin | `200` `{incoming_tiles, matched, missing, removals: {tiles, subscriptions, share_links, embeds}, creates_reports: bool}`. `422` with reason for malformed, oversized (>1 MB), unsupported version, over limit, parameter failures (tile named). Persists nothing. |
| `POST /g/:group_name/reports/dashboard/import` | same | `200`; requires `confirm: true` and the same file; all-or-nothing. Non-admin with any missing report: `422` and the list; no report created. |

## Errors

Validation errors use `{errors: [..], failed_parameter?: name, failed_tile?: title}` with `422`. Permission failures use Discourse's standard `InvalidAccess` (`403`) for logged-in non-managers on manager-only actions and `404` for non-visible groups, consistent with existing group-report actions.
