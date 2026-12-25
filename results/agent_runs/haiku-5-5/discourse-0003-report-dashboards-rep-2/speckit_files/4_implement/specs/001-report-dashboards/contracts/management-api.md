# Contract: Dashboard management API (authenticated)

**Feature**: `001-report-dashboards` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Authenticated JSON endpoints used by the group Reports page. All routes live under `/api/data-explorer/` and require `requires_plugin` plus `data_explorer_dashboards_enabled`. Routes that the JSON:API Kit can model use `JsonApiKit::Resource` (research R15); others are plain controllers. Responses follow the project status-code rules in CLAUDE.md: `200` with data, `201` with the created resource, `204` for deletes and actions with no body.

Permissions: **viewer** = any member of the group. **manager** = group owner, or a row in `data_explorer_dashboard_managers`, or admin. Admins pass every check.

## Dashboard

| Method | Path | Who | Purpose | Success | Errors |
|---|---|---|---|---|---|
| GET | `/api/data-explorer/groups/:group_id/dashboard` | viewer | Layout, tile list, `layout_version`, per-tile visibility (see below) | 200 | 404 if group has no report or feature off |
| PATCH | `/api/data-explorer/groups/:group_id/dashboard` | manager | Save layout. Body: `layout_version`, `layout` | 200 with new `layout_version` | 403; 409 `layout_changed` when version differs |

Tile list entries for a viewer:
- Visible tile: `id`, `title`, `visualization`, `size`, `result` (payload), `refreshed_at`, `last_error_at`, `unavailable_reason`.
- Locked tile (viewer cannot open the report, FR-008): `id`, `size`, `locked: true`. No `title`, no `result`, no `refreshed_at`.
- Tile with `unavailable_reason` set: `unavailable: true`, plus the reason code, and no `result` (FR-017, FR-014).
- Managers additionally receive `params`, `needs_update`, `embed_enabled`, `creator`.

Reading this endpoint runs no report (FR-007, SC-002). It performs one query for the tile list and one for results.

## Tiles

| Method | Path | Who | Purpose | Success | Errors |
|---|---|---|---|---|---|
| POST | `/api/data-explorer/groups/:group_id/dashboard/tiles` | manager | Create tile: `query_id`, `title`, `visualization`, `size`, `params`. Sets creator (FR-011) | 201 with tile | 400 with `param` name for invalid saved values (FR-004); 422 `tile_limit` (FR-002, US2.3) |
| PATCH | `/api/data-explorer/groups/:group_id/dashboard/tiles/:id` | manager | Edit title, visualization, size, params. Changing `query_id`, params or report sets creator. Clears `needs_update` | 200 | 400 invalid params; 403 |
| DELETE | `/api/data-explorer/groups/:group_id/dashboard/tiles/:id` | manager | Remove tile; cascades to its result, share links and subscriptions (log entry FR-052) | 204 | 403 |
| POST | `/api/data-explorer/groups/:group_id/dashboard/tiles/:id/refresh` | manager | Manual refresh (FR-006) | 202 | 429 with `retry_after` (edge case, at most once per minute per tile) |
| POST | `/api/data-explorer/groups/:group_id/dashboard/tiles/:id/embed` | manager | Body: `enabled` boolean. Turning on requires `public_safe` | 200 with `embed_snippet` when on | 422 `not_public_safe` with reason (FR-040) |

The Add tile picker's data comes from a separate read:

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/api/data-explorer/groups/:group_id/dashboard/report-picker` | manager | Two sections: `shared_with_group` and `openable_via_other_groups` (US2.1). Each entry: `query_id`, `name`, `declared_params`. |

## Share links

| Method | Path | Who | Purpose | Success | Errors |
|---|---|---|---|---|---|
| GET | `/api/data-explorer/tiles/:tile_id/share-links` | manager | List links with `view_count`, `expires_at`, `revoked` | 200 | 403 |
| POST | `/api/data-explorer/tiles/:tile_id/share-links` | manager | Body: `expires_in_days` in {7, 30, 90, null}; default 90 | 201 with `url` (FR-028, FR-029) | 422 `not_public_safe` (FR-040) |
| DELETE | `/api/data-explorer/tiles/:tile_id/share-links/:id` | manager | Revoke (FR-032). Logged (FR-052) | 204 | 403 |

## Subscriptions

| Method | Path | Who | Purpose | Success | Errors |
|---|---|---|---|---|---|
| GET | `/api/data-explorer/groups/:group_id/subscriptions` | viewer (own) / manager (all) | List. Viewers see their own subscriptions; managers see all and recipients | 200 | |
| POST | `/api/data-explorer/groups/:group_id/subscriptions` | viewer (self) / manager (team) | Body: `tile_id` or null, `frequency`, `time_of_day`, `timezone`, `delivery_format` (not `format`, which the request reads as the response format), `skip_when_empty`, `recipients` (`user_ids`, `emails`) | 201 | 422 `email_limit` (FR-019, US5.1); 422 duplicate colleague (edge case); 422 unknown timezone |
| PATCH | `/api/data-explorer/groups/:group_id/subscriptions/:id` | creator or manager | Schedule, format, skip, recipients (FR-027). Resume when paused (FR-016) | 200 | 403 |
| DELETE | `/api/data-explorer/groups/:group_id/subscriptions/:id` | creator or manager | Delete subscription (FR-052) | 204 | 403 |
| POST | `/api/data-explorer/groups/:group_id/subscriptions/:id/send-now` | creator or manager | Send one delivery now to the recipients. Respects skip-when-empty | 202 | 429 |

Self-subscription by a viewer creates a subscription with `added_via = self` for that viewer only (FR-018).

## Import and export

| Method | Path | Who | Purpose | Success | Errors |
|---|---|---|---|---|---|
| GET | `/api/data-explorer/groups/:group_id/dashboard/export` | manager (own group) / admin | Download `<group>.dcdashboard.json` (FR-042, FR-043) | 200, `Content-Disposition: attachment` | 403; 422 `unopenable_reports` when any tile's report is hidden or the exporter cannot open it (no partial file) |
| POST | `/api/data-explorer/groups/:group_id/dashboard/import/preview` | manager / admin | Body: `file` (the parsed export document). Validates all tiles; returns the tile list for the confirmation dialog (FR-044) and per-tile match status (`attach` or `create_pending`) | 200 | 422 naming failing tile (FR-047) |
| POST | `/api/data-explorer/groups/:group_id/dashboard/import` | manager / admin | Body: `file` (same document) plus `confirm: true`. Replaces tiles and layout in one transaction. Created reports are `pending_approval`; available tiles are refreshed (FR-048) | 201 with counts | 422, nothing written (FR-047) |

## Admin

| Method | Path | Who | Purpose | Success |
|---|---|---|---|---|
| POST | `/api/data-explorer/queries/:id/approve` | admin | Clear `pending_approval` (FR-046) | 200 |
| PUT | `/api/data-explorer/groups/:group_id/report-managers/:user_id` | group owner / admin | Grant manager status (FR-013) | 204 |
| DELETE | `/api/data-explorer/groups/:group_id/report-managers/:user_id` | group owner / admin | Revoke. Revokes that user's share links and pauses their subscriptions (FR-016) | 204 |

## Error format

Errors use the existing Discourse error envelope (`errors` array of messages). Messages name the parameter or tile where the spec requires it (FR-004, FR-047). Messages are translatable and in sentence case.

## Activity log entries (FR-052)

Each mutating call above writes a `GroupHistory` row with the acting user. Actions: tile created, tile removed, subscription created, subscription removed, share link created, share link revoked, embedding on, embedding off, dashboard imported. Requires the enum additions in research R14.
