# Data Model: Report Dashboards

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables live in the `discourse-data-explorer` plugin, use the existing `data_explorer_` prefix, and need no change to core tables. Models go in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/`.

## Entities

### Report manager (`data_explorer_report_managers`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `group_id` | bigint, not null | |
| `user_id` | bigint, not null | |
| `granted_by_user_id` | bigint, not null | Owner or admin who granted the role |
| `created_at`, `updated_at` | timestamp | |

- Unique index on `(group_id, user_id)`.
- Index on `user_id`.
- A user is a manager of a group if they are a group owner (`group_users.owner = true`) or have a row here.

### Dashboard (`data_explorer_dashboards`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `group_id` | bigint, not null | |
| `created_at`, `updated_at` | timestamp | |

- Unique index on `group_id`. One dashboard per group.
- Created the first time it is read by a member of a group that has a shared report (FR-002), so no setup step is needed.

### Dashboard tile (`data_explorer_dashboard_tiles`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dashboard_id` | bigint, not null | FK to `data_explorer_dashboards` |
| `query_id` | bigint, not null | The report, `data_explorer_queries.id` |
| `creator_user_id` | bigint, not null | Manager who last saved the tile (FR-014) |
| `title` | varchar(120), not null | FR-003 |
| `visualization` | varchar(16), not null | `table`, `number`, `bar`, `line` |
| `size` | varchar(3), not null | `1x1`, `2x1`, `2x2` |
| `position` | integer, not null | Order on the dashboard |
| `params` | jsonb, not null, default `{}` | Saved parameter values, keyed by identifier |
| `embed_enabled` | boolean, not null, default false | FR-033 |
| `embed_key` | varchar(12), not null | Non-secret identifier for embeds (research §11) |
| `refresh_started_at` | timestamp | Lease for the refresh claim (research §4) |
| `created_at`, `updated_at` | timestamp | |

- Unique index on `(dashboard_id, position)` is **not** used. Positions are rewritten in a transaction, so a deferred uniqueness check would be needed; use a non-unique index on `(dashboard_id, position)` instead.
- Index on `query_id`.
- Unique index on `embed_key`.
- Max tiles per dashboard: `data_explorer_dashboard_max_tiles` (default 24), enforced by `AddTile` under a row lock on the dashboard.
- Validation: `title` length 1..120; `visualization` and `size` within the allowed lists; `params` must pass `Query#cast_params` (research §16).

**Derived state** (not stored, computed when the dashboard is read):

| State | Rule |
|---|---|
| Ready | Stored result exists, status ok |
| Not yet refreshed | No `data_explorer_tile_results` row, or `refreshed_at` is null (US1 scenario 4) |
| Refresh failed | Last run failed; the last good payload is still shown with a note (edge case) |
| No longer available | The query is hidden or no longer in the group's `data_explorer_query_groups` (edge case) |
| Creator no longer has access | Creator's guardian fails `user_can_access_query?` |
| Parameters need review | Last run raised `ValidationError` for the saved params |

### Tile result (`data_explorer_tile_results`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `tile_id` | bigint, not null | Unique FK to `data_explorer_dashboard_tiles`, `on_delete: cascade` |
| `status` | varchar(24), not null | `ok`, `failed`, `creator_no_access`, `params_invalid` |
| `payload` | text | Serialized result: columns, rows (capped at `data_explorer_query_result_limit`), `result_count`, `colrender`, `relations`. Null until the first success |
| `refreshed_at` | timestamp | Last **successful** refresh; drives "Refreshed N min ago" (FR-009) |
| `last_attempt_at` | timestamp | Last attempt, any status |
| `error_message` | text | Shown as the "Refresh failed" note when status is `failed` |
| `created_at`, `updated_at` | timestamp | |

- Unique index on `tile_id`.
- Index on `refreshed_at` NULLS FIRST, used by the refresh queue.
- Stored as one row per tile, not one row per viewer, so every member sees the same result (research §3).
- Dashboard reads select this table with the tile join and never run a query (FR-012).

**State transitions** (`status`):

```
(no row) --refresh ok--> ok
ok --refresh error--> failed        (payload kept)
failed --refresh ok--> ok
ok|failed --creator loses access--> creator_no_access   (payload kept)
ok|failed --validation error--> params_invalid           (payload kept)
creator_no_access|params_invalid --manager saves tile--> (pending refresh)
```

### Share link (`data_explorer_tile_share_links`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `tile_id` | bigint, not null | FK, `on_delete: cascade` |
| `token` | varchar(64), not null | `SecureRandom.urlsafe_base64(32)`; the credential |
| `created_by_user_id` | bigint, not null | Used to revoke links when the manager loses the role (FR-049) |
| `expires_at` | timestamp | Null means never (FR-030) |
| `revoked_at` | timestamp | Null means active |
| `view_count` | integer, not null, default 0 | Incremented per view (FR-032) |
| `created_at`, `updated_at` | timestamp | |

- Unique index on `token`.
- Index on `(tile_id)`, and on `created_by_user_id`.
- Link is **active** when `revoked_at IS NULL` and (`expires_at IS NULL` or `expires_at > now`).
- The link is bound to the tile id it was created for. Renaming, resizing, moving or editing the report never changes what it shows (FR-031): the link shows the tile's stored result by id, and `embed_key` and title changes do not affect it. Removing the tile from the dashboard destroys its links.

### Subscription (`data_explorer_subscriptions`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dashboard_id` | bigint, not null | |
| `tile_id` | bigint | Null means the whole dashboard (FR-023); FK, `on_delete: cascade` |
| `creator_user_id` | bigint, not null | |
| `frequency` | varchar(16), not null | `daily`, `weekdays`, `weekly`, `monthly` (FR-016) |
| `send_time` | time, not null | Local time in `timezone` |
| `weekday` | smallint | 0 to 6, for `weekly` |
| `day_of_month` | smallint | 1 to 31, for `monthly`; clamped to month end |
| `timezone` | varchar(64), not null | IANA name, e.g. `Europe/Madrid` |
| `skip_empty` | boolean, not null, default false | FR-016 |
| `next_run_at` | timestamp, not null | Claimed by the minute job (research §12) |
| `last_run_at` | timestamp | |
| `paused_reason` | varchar(16) | Null when not paused by the system; `access` when the creator or the group access ended (FR-048) |
| `created_at`, `updated_at` | timestamp | |

- Index on `next_run_at`.
- Index on `dashboard_id`, and on `tile_id`.
- Tile subscriptions are deleted when their tile is removed (research §17).

### Subscription recipient (`data_explorer_subscription_recipients`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `subscription_id` | bigint, not null | FK, `on_delete: cascade` |
| `user_id` | bigint | Set for forum members |
| `email` | varchar(255) | Set for external addresses (FR-017) |
| `format` | varchar(16), not null | `table`, `csv`, `table_csv` (FR-016) |
| `added_via` | varchar(16), not null | `self`, `manager`, `colleague` |
| `added_by_user_id` | bigint | |
| `manage_token` | varchar(64), not null | Stable for the life of the row (FR-022) |
| `paused_at` | timestamp | Null means active (FR-020) |
| `paused_reason` | varchar(16) | `manual` or `access` (FR-048) |
| `created_at`, `updated_at` | timestamp | |

- Exactly one of `user_id` and `email` is set (check constraint).
- Unique index on `manage_token`.
- Unique on `(subscription_id, user_id)` where `user_id` is not null, and on `(subscription_id, email)` where `email` is not null.
- External recipients per subscription are capped at `data_explorer_subscription_max_external_recipients` (default 10), counted over rows where `user_id IS NULL` (FR-017, US3 scenario 4).
- A member who is also an email address gets PM delivery only (FR-018).

### Dashboard export file

Not a table. A versioned JSON document. Defined in [contracts/export-file.md](./contracts/export-file.md).

## Relationships

```text
Group 1──* DataExplorerReportManager
Group 1──1 Dashboard 1──* DashboardTile *──1 Query (data_explorer_queries)
DashboardTile 1──1 TileResult
DashboardTile 1──* ShareLink
DashboardTile 1──* Subscription (tile_id set)
Dashboard 1──* Subscription (tile_id null = whole dashboard)
Subscription 1──* SubscriptionRecipient
Query *──* Group (existing data_explorer_query_groups)
Query *──* QueryTag (existing; "dashboard-import" tag)
```

## Validation rules (from spec requirements)

| Rule | Source | Enforced in |
|---|---|---|
| Title 1..120 chars | FR-003 | `DashboardTile` model validation |
| Max tiles per dashboard (24) | FR-004 | `Dashboards::AddTile`, under lock |
| Saved params pass `cast_params` (type, required) | FR-006 | `Dashboards::AddTile`, `UpdateTile`, `ImportDashboard` |
| List params: each element matches element type | FR-006, research §16 | `Parameter#cast_to_ruby` (existing) |
| Only managers add, edit, remove tiles | FR-045 | `Guardian#can_manage_dashboard?` (new, in plugin `plugin.rb`) |
| Members cannot change params | FR-007 | Member routes expose no param write |
| One manual refresh per tile per minute | FR-010 | `RateLimiter` per tile |
| External recipients ≤ 10 per subscription | FR-017 | `Dashboards::ManageRecipients` |
| Share-link expiry ∈ {7, 30, 90 days, never} | FR-030 | `Dashboards::CreateShareLink` |
| Import version recognised | FR-044 | `Dashboards::ImportDashboard` (version gate) |
| Import all-or-nothing | FR-043 | One transaction in `Dashboards::ImportDashboard` |

## Indexes summary

| Table | Index | Purpose |
|---|---|---|
| `data_explorer_report_managers` | unique `(group_id, user_id)`; `(user_id)` | Manager checks; revocation on leave |
| `data_explorer_dashboards` | unique `(group_id)` | One per group |
| `data_explorer_dashboard_tiles` | `(dashboard_id, position)`; `(query_id)`; unique `(embed_key)` | Layout reads; query → tiles; embed lookup |
| `data_explorer_tile_results` | unique `(tile_id)`; `(refreshed_at)` | Dashboard read; refresh queue |
| `data_explorer_tile_share_links` | unique `(token)`; `(tile_id)`; `(created_by_user_id)` | Public lookup; tile scope; revocation |
| `data_explorer_subscriptions` | `(next_run_at)`; `(dashboard_id)`; `(tile_id)` | Due queue; listing |
| `data_explorer_subscription_recipients` | unique `(manage_token)`; partial unique on `(subscription_id, user_id)` and `(subscription_id, email)` | Manage page; dedupe |

## Migrations

Migration files go in `plugins/discourse-data-explorer/db/migrate/` with timestamps from `20261224000000` onward, in this order: report managers and dashboards; tiles and tile results; share links; subscriptions and recipients. Each is written after loading `.skills/discourse-migration`.
