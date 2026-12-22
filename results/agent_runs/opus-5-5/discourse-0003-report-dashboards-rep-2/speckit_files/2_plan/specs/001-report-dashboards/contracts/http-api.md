# Contract: Authenticated JSON API

Every endpoint below:

- is JSON (`defaults: { format: :json }`) and requires XHR or an API key, like the other group-report endpoints;
- returns **404** when `data_explorer_enabled` or `data_explorer_dashboards_enabled` is off, when the group does not exist, or when the caller cannot view the dashboard. Using 404 means non-members cannot discover whether a group has a dashboard;
- returns **403** when the caller can view but lacks the role for the action (`Discourse::InvalidAccess`);
- returns **422** for contract, model or validation failures (`render_json_error`), with `errors[]` and, where useful, `error_type` and field-level `details`;
- returns **429** for rate limits (`RateLimiter::LimitExceeded`, with `extras.wait_seconds`, and `extras.available_at` for Refresh now).

Base path: `/g/:group_name/reports/dashboard`. Roles: **M** = group member (or admin), **RM** = report manager (owner, appointed manager or admin), **O** = group owner or admin.

## Dashboard

| Method | Path | Role | Service | Success |
|---|---|---|---|---|
| GET | `/g/:group_name/reports/dashboard` | M | — (read) | 200 `DashboardPayload` |
| GET | `…/report-picker` | RM | — | 200 `{ this_group: QueryRef[], other_groups: QueryRef[] }` |
| POST | `…/access-requests` `{ query_id }` | RM | `RequestReportAccess` | 204 |
| PUT | `…/layout` `{ tiles: [{ id, position, size }] }` | RM | `UpdateLayout` | 204 |

`DashboardPayload`:

```json
{
  "dashboard": {
    "id": 12, "group_id": 41, "max_tiles": 24,
    "can_manage": true, "can_appoint_managers": false,
    "public_sharing_enabled": true, "embedding_available": true,
    "tiles": [TilePayload]
  }
}
```

`TilePayload` (the `result` is viewer-scoped; see research R-07):

```json
{
  "id": 301, "title": "Backlog — last 2 weeks", "visualization": "bar", "size": "two_by_one",
  "position": 0, "query": { "id": 17, "name": "Ticket backlog by priority" },
  "params": { "days": "14" },
  "status": "ok | report_unavailable | needs_new_owner | parameters_invalid",
  "refresh_state": "fresh | waiting | failed",
  "refreshed_at": "2026-12-12T08:15:00Z", "last_failed_at": null,
  "last_error": "only for RM",
  "creator": { "id": 5, "username": "maya" },        // RM only
  "embed_enabled": false,                              // RM only
  "refresh_available_at": null,                        // RM only
  "result": {                                          // omitted unless status == ok and a result exists
    "columns": ["priority", "count"], "rows": [["high", "12"]], "result_count": 1, "truncated": false,
    "relations": {}, "colrender": {}, "hidden_relations": {}
  }
}
```

- Members (non-RM) receive **only** tiles with `status == ok`, with no `creator`, `last_error` or `params` keys beyond display. RMs receive all tiles with their status (FR-010, US3-1).
- `params` are read-only for members (FR-008). The dashboard GET writes **only** the `DashboardView` upsert and never runs a report (FR-011).

## Tiles

| Method | Path | Role | Service | Success |
|---|---|---|---|---|
| POST | `…/tiles` `{ query_id, title, visualization, size, params }` | RM | `CreateTile` | 201 `TilePayload` |
| PUT | `…/tiles/:id` `{ query_id?, title?, visualization?, size?, params? }` | RM | `UpdateTile` (creator := actor) | 200 `TilePayload` |
| DELETE | `…/tiles/:id` | RM | `DestroyTile` | 204 |
| POST | `…/tiles/:id/refresh` | RM | `RefreshTileNow` | 202 `{ refresh_available_at }` |
| POST | `…/tiles/:id/take-over` | RM | `TakeOverTile` | 200 `TilePayload` |

Errors (422): `query_not_shared_with_group`, `query_uses_internal_params`, `invalid_params` (with `details: { days: "…" }`), `tile_limit_reached` (message names the limit), `title_too_long`.

## Report managers

| Method | Path | Role | Service | Success |
|---|---|---|---|---|
| GET | `…/managers` | M | — | 200 `{ owners: User[], managers: [{ user, appointed_by, created_at }] }` |
| POST | `…/managers` `{ username }` | O | `AppointReportManager` | 201 |
| DELETE | `…/managers/:user_id` | O | `RemoveReportManager` | 204 |

## Subscriptions

| Method | Path | Role | Service | Success |
|---|---|---|---|---|
| GET | `…/subscriptions` | M | — | 200 `{ subscriptions: SubscriptionPayload[] }`. Members see only their own `self` subscriptions; RMs see all (FR-027) |
| POST | `…/subscriptions` | M / RM | `CreateSubscription` | 201 `SubscriptionPayload` |
| PUT | `…/subscriptions/:id` | owner of self-sub, or RM | `UpdateSubscription` | 200 |
| DELETE | `…/subscriptions/:id` | owner of self-sub, or RM | `DestroySubscription` | 204 |
| POST | `…/subscriptions/:id/take-over` | RM | `TakeOverSubscription` | 200 |
| DELETE | `…/subscriptions/:id/recipients/:recipient_id` | RM | `RemoveRecipient` | 204 |

Create body:

```json
{
  "tile_id": 301,                       // null for whole dashboard
  "frequency": "weekdays", "time_of_day": "08:30", "timezone": "Europe/Madrid",
  "day_of_week": null, "day_of_month": null,
  "skip_when_empty": true,
  "format": "table_and_csv",            // applied to self or to each added recipient
  "usernames": ["tomas"],               // RM only; omitted means "just me"
  "emails": ["board1@example.org"]      // RM only; ≤ max_external_recipients
}
```

Rules:

- A non-RM may only create a subscription for themselves. A non-RM request containing `usernames` (other than self) or `emails` gets **403** (US4-7).
- Every username must be a current group member, otherwise 422 `not_a_member`.
- Emails require public sharing to be on (else 403 `public_sharing_disabled`) and are subject to the per-subscription limit (422 `too_many_external_recipients`) and the per-group daily cap (422 `external_recipient_daily_cap`).

`SubscriptionPayload` (RM view) contains id, tile, schedule, skip_when_empty, creator, `status` (`ok | needs_new_owner`) and `recipients[]` (`{ id, user?, email?, added_via, format, paused, confirmed, next_delivery_at }`). A member's view of their own subscription omits other recipients.

## Sharing (tile level)

| Method | Path | Role | Service | Success |
|---|---|---|---|---|
| GET | `…/tiles/:id/sharing` | RM | — | 200 `{ share_links: ShareLinkPayload[], embed: EmbedPayload, public_sharing_enabled, embedding_available }` |
| POST | `…/tiles/:id/share-links` `{ expires_in: "7" \| "30" \| "90" \| "never" }` | RM | `CreateShareLink` | 201 `ShareLinkPayload` |
| DELETE | `…/tiles/:id/share-links/:link_id` | RM | `RevokeShareLink` | 204 |
| POST | `…/tiles/:id/share-links/:link_id/take-over` | RM | `TakeOverShareLink` | 200 |
| PUT | `…/tiles/:id/embed` `{ enabled: bool }` | RM | `UpdateEmbedding` | 200 `EmbedPayload` |
| POST | `…/tiles/:id/embed/regenerate` | RM | `RegenerateEmbedKey` | 200 `EmbedPayload` |
| POST | `…/tiles/:id/embed/take-over` | RM | `TakeOverEmbed` | 200 `EmbedPayload` |

- `ShareLinkPayload`: `{ id, url, expires_at, creator, views_count, last_viewed_at, status: "active" | "needs_new_owner" }`. Revoked and expired links are not listed (FR-032). `url` is re-derived from the nonce (R-08).
- `EmbedPayload`: `{ enabled, snippet, url, owner, status }`. The snippet is `<iframe src="https://site/data-explorer/embed/<key>?scheme=light" …></iframe>`, plus the translated notice "Anyone who has this address can see this tile."
- `expires_in` defaults to `"90"` (FR-028). With public sharing off, create, enable and regenerate return 403 (FR-044).
- Enabling embedding with no `EmbeddableHost` returns 422 `no_embeddable_hosts` (FR-033).

## Export / import

| Method | Path | Role | Service | Success |
|---|---|---|---|---|
| GET | `…/export` | RM | — | 200 `application/json` attachment `<group>.dcdashboard.json` |
| POST | `…/import/preview` (multipart `file`) | RM | `PreviewImport` | 200 `{ tiles: [{ title, report_name, outcome: "attach" \| "create" \| "missing" }], can_import: bool, missing_reports: [name] }` |
| POST | `…/import` (multipart `file`) | RM | `ImportDashboard` | 200 `DashboardPayload` |
| POST | `…/import/request-reports` (multipart `file`) | RM | `RequestImportReports` | 204 |

- `outcome: "create"` appears only for admins. For non-admins a missing report gives `"missing"` and `can_import: false`.
- `ImportDashboard` re-validates everything. It returns 422 `missing_reports` (non-admin), `invalid_file`, `unsupported_version`, `file_too_large`, `tile_limit_reached` or `invalid_params` (`details: { tile: "<title>", param: "days" }`). Nothing is written on any failure (FR-043).
- An RM of another group is not an RM here, so 403 (non-member gets 404; US7-7).

## Admin

There are no new admin-only endpoints. Admins act through the same routes with the RM and O roles on every group (FR-004).
