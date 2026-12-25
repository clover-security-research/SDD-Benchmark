# Data Model: Report Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by plugin migrations in `plugins/discourse-data-explorer/db/migrate/`. Names follow the plugin's `data_explorer_` prefix. Enum columns are stored as integers, with values listed in declaration order. New values are appended only.

## Entity overview

```text
group ──1:1── dashboard ──1:N── dashboard_tile ──1:1── tile_result
                                  │  │
                                  │  └──1:N── share_link
                                  │
                                  └──0..1:N── dashboard_subscription (tile scope; dashboard scope when tile_id is null)
                                                    │
                                                    └──1:N── subscription_recipient ──1:N── subscription_delivery

group ──1:N── report_manager (marked by owner or admin)
query (DE report) ──1:N── dashboard_tile     (query_groups grant access; existing tables)
```

## Tables

### `data_explorer_dashboards`

One per group. Created on first access (research C9).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `group_id` | bigint | no | FK `groups`. Unique index. |
| `created_at`, `updated_at` | timestamp | no | |

### `data_explorer_dashboard_tiles`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK. Used in the embed URL. |
| `dashboard_id` | bigint | no | FK. Index with `position`. |
| `query_id` | bigint | no | FK `data_explorer_queries`. Index. |
| `creator_id` | bigint | no | FK `users`. The manager whose access the tile refreshes with (FR-009). Index. |
| `position` | integer | no | Default 0. Dashboard order. |
| `title` | string(120) | no | FR-002. |
| `visualization` | integer | no | 0 `table`, 1 `number`, 2 `bar`, 3 `line` |
| `size` | integer | no | 0 `1x1`, 1 `2x1`, 2 `2x2` |
| `saved_params` | jsonb | no | Default `{}`. Validated against the report's declared parameters on save (FR-004, FR-016). |
| `allow_embedding` | boolean | no | Default false (FR-034). |
| `suspended_at` | timestamp | yes | Set when the creator loses access (FR-010). Cleared on a successful save by a current manager. |
| `created_at`, `updated_at` | timestamp | no | |

**Rules**

- At most `data_explorer_dashboard_max_tiles` tiles per dashboard (FR-002). Enforced in `CreateTile` under a row lock on the dashboard.
- Saving a tile sets `creator_id` to the saving manager and clears `suspended_at` (FR-009, FR-010, US3 AC5).
- Removing a tile deletes its `tile_result`, `share_link` rows and tile-scoped subscriptions, and writes `GroupHistory` entries (FR-044).
- Duplicate tiles (same `query_id` and `saved_params`) are allowed with a warning in the UI (edge case). No database constraint.

### `data_explorer_tile_results`

One row per tile. Replaced on each refresh (spec: Key Entities, Tile result).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `tile_id` | bigint | no | FK, unique index |
| `payload` | jsonb | no | Default `{}`. Columns, up to 1,000 rows (the DE result limit), the display subset, related-object cards, `row_count`, `truncated`. Capped at 500 KB. |
| `refreshed_at` | timestamp | yes | Time of the last successful refresh. Source of "Refreshed N min ago" (FR-006). Null means never refreshed ("Not refreshed yet", US1 AC3). |
| `attempted_at` | timestamp | yes | Time of the most recent attempt. |
| `failed_at` | timestamp | yes | Set when the most recent attempt failed. Cleared on success. |
| `failure_reason` | string(255) | yes | Short, user-safe message. Shown as "Refresh failed" with the `refreshed_at` time (edge case). |
| `created_at`, `updated_at` | timestamp | no | |

**Rules**

- A failed refresh never overwrites `payload` or `refreshed_at` (edge case: keep previous result).
- The dashboard shows at most 100 rows per table tile (display subset). The full stored payload is used only for CSV and deliveries, and deliveries cap at 100 rows (FR-022).

### `data_explorer_report_managers`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `group_id` | bigint | no | FK. Unique index with `user_id`. |
| `user_id` | bigint | no | FK `users` |
| `granted_by_id` | bigint | yes | FK `users`. The owner or admin who marked the user. |
| `created_at` | timestamp | no | |

**Rules**

- Report manager = group owner (`group_users.owner`) OR a row here OR admin (FR-017, FR-018).
- Only owners and admins may add or remove rows (FR-017).
- Removing a row or an owner's ownership stops the user's manager rights immediately (FR-013). Their sponsored email recipients stop delivering at the next cycle (research R10).

### `data_explorer_share_links`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `tile_id` | bigint | no | FK. Index. |
| `creator_id` | bigint | no | FK `users`. Index. |
| `token` | string(43) | no | 32 random bytes, URL-safe base64. Unique index. The link is `https://<site>/reports/share/<token>` (FR-028). |
| `expires_at` | timestamp | yes | 7, 30 or 90 days after creation, or null for Never (FR-030). Default 90 days in the UI. |
| `revoked_at` | timestamp | yes | Set by revocation. The row is kept (US5, spec: "the link itself remains stored"). |
| `view_count` | integer | no | Default 0. Incremented atomically per HTML view (FR-033). |
| `created_at`, `updated_at` | timestamp | no | |

**Rules**

- Serving requires `TileAccess` with `:share` and the link not expired or revoked (FR-030, FR-032).
- Deleting the tile deletes its share links (research R12).

### `data_explorer_dashboard_subscriptions`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `dashboard_id` | bigint | no | FK. Index. |
| `tile_id` | bigint | yes | FK. Null means the whole dashboard (FR-023). Index. |
| `creator_id` | bigint | no | FK `users`. Index. |
| `skip_when_empty` | boolean | no | Default false (FR-019). |
| `created_at`, `updated_at` | timestamp | no | |

**Rules**

- A tile-scoped subscription is deleted with its tile (research R12).
- Members can subscribe themselves to a tile or the whole dashboard (FR-019). Managers can add recipients (FR-020).

### `data_explorer_subscription_recipients`

One row per person receiving a subscription. Holds the schedule per recipient (research C6).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `subscription_id` | bigint | no | FK. Index. |
| `user_id` | bigint | yes | FK `users`. Set for account holders. |
| `email` | string(255) | yes | Lower-cased. Set for email-only recipients. Never serialized to other users. |
| `sponsor_user_id` | bigint | yes | FK `users`. Required for email-only recipients: the manager who added them, or the sponsor of the colleague who added them. Null for self-added account holders. |
| `added_via` | integer | no | 0 `self`, 1 `manager`, 2 `colleague` (FR-025) |
| `format` | integer | no | 0 `table`, 1 `csv`, 2 `table_csv` (FR-019) |
| `frequency` | integer | no | 0 `daily`, 1 `weekdays`, 2 `weekly`, 3 `monthly` (FR-019) |
| `deliver_time` | time | no | Local time in `time_zone` |
| `time_zone` | string | no | IANA name |
| `next_delivery_at` | timestamp | no | UTC. Computed by `Schedule` (research C5). Index with `paused_at` and `unsubscribed_at`. |
| `paused_at` | timestamp | yes | FR-025 |
| `unsubscribed_at` | timestamp | yes | FR-027. Row kept for audit. |
| `undeliverable_at` | timestamp | yes | Set on bounce (research R5). |
| `manage_token` | string(43) | no | Unique index. Same for every delivery (FR-026). Credential: excluded from logs and serializers. |
| `created_at`, `updated_at` | timestamp | no | |

**Constraints and rules**

- Exactly one of `user_id` and `email` is set. Enforced by a check constraint and by the model.
- Unique partial indexes on `(subscription_id, user_id)` where `user_id` is not null, and `(subscription_id, lower(email))` where `email` is not null.
- Active email-only recipients per subscription (not unsubscribed) are at most `data_explorer_subscription_max_external_recipients` (FR-020, US4 AC2). Enforced in `AddRecipient` under a row lock on the subscription.
- Eligibility at delivery time is defined in research R10.

### `data_explorer_subscription_deliveries`

Delivery ledger (FR-045).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `recipient_id` | bigint | no | FK. Unique index with `scheduled_for`. |
| `scheduled_for` | timestamp | no | The `next_delivery_at` value this delivery satisfies. |
| `outcome` | integer | no | 0 `sent`, 1 `skipped_empty`, 2 `skipped_ineligible`, 3 `failed` |
| `sent_at` | timestamp | yes | |
| `post_id` | bigint | yes | FK `posts`. For private message deliveries. |
| `email_log_id` | bigint | yes | FK `email_logs`. For email deliveries. |
| `error` | string(255) | yes | Short reason for `failed` or `skipped_ineligible` |
| `created_at` | timestamp | no | |

**Rules**

- The unique key makes retries idempotent: a second attempt for the same `scheduled_for` does nothing.
- Retention: rows are kept for 90 days, then pruned by a scheduled job (outside v1 scope; noted for tasks).

## State transitions

**Tile**

```text
active ──(creator loses access, found by refresh or sweep)──► suspended (suspended_at set)
suspended ──(current manager saves tile)──► active (creator = saver, suspended_at cleared)
active ──(report hidden, or removed from every group)──► unavailable (no state change; TileAccess denies)
unavailable ──(report shared again, creator has access)──► active (TileAccess allows)
any ──(tile removed)──► deleted (cascade)
```

`unavailable` and `suspended` both show "Report no longer available" or "Needs a manager" in the UI, and both stop refresh.

**Share link**

```text
active ──(now > expires_at)──► expired (410, no result; stored)
active ──(manager revokes)──► revoked (410, no result; stored)
```

**Recipient**

```text
active ──(pause)──► paused ──(resume)──► active
active|paused ──(unsubscribe)──► unsubscribed (terminal)
active ──(bounce)──► undeliverable (manager sees it; deliveries stop)
active ──(group removal or sponsor loses role)──► ineligible (deliveries skipped; row kept until removal)
```

## Validation rules (service level)

| Rule | Source | Where enforced |
|---|---|---|
| Title ≤ 120 characters, not blank | FR-002 | `CreateTile` / `UpdateTile` |
| Size and visualization in enum | FR-002 | Model validation |
| Saved params present for each required declared parameter | FR-004, FR-016 | `SavedParams.validate!` (shared with import) |
| Saved param value matches declared type | FR-004 | Same |
| Saved param value in declared list values (when a list exists) | FR-004 | Same |
| Refusal names the failing parameter | FR-016 | Error payload `{ parameter: name, message: ... }` |
| Tiles ≤ max setting | FR-002, US2 AC3 | `CreateTile` under dashboard lock |
| Email-only recipients ≤ max setting | FR-020, US4 AC2 | `AddRecipient` under subscription lock |
| Share link expiry ∈ {7, 30, 90, never} | FR-030 | `CreateShareLink` |
| Refresh-now ≤ 1 per minute per tile | FR-006 | `RefreshTile` via `RateLimiter` |
| Import file ≤ 1 MB, format version 1, valid tiles | FR-041, dashboard file | `FileFormat` and `PreviewImport` |

## Site settings

Defined in `plugins/discourse-data-explorer/config/settings.yml`.

| Setting | Type | Default | Notes |
|---|---|---|---|
| `data_explorer_dashboards_enabled` | bool | `false` | Client-visible. Gates every route, job and endpoint (FR-043). |
| `data_explorer_dashboard_max_tiles` | integer | `24` | FR-002. Min 1, max 100. |
| `data_explorer_subscription_max_external_recipients` | integer | `10` | FR-020. Min 1, max 50. |
| `data_explorer_dashboard_refresh_budget` | integer | `200` | Refreshes per site per 15-minute window (research R7). Hidden. |

## Indexes summary

- `data_explorer_dashboards(group_id)` unique
- `data_explorer_dashboard_tiles(dashboard_id, position)`, `(query_id)`, `(creator_id)`
- `data_explorer_tile_results(tile_id)` unique
- `data_explorer_report_managers(group_id, user_id)` unique, `(user_id)`
- `data_explorer_share_links(token)` unique, `(tile_id)`, `(creator_id)`
- `data_explorer_dashboard_subscriptions(dashboard_id)`, `(tile_id)`, `(creator_id)`
- `data_explorer_subscription_recipients(manage_token)` unique, `(subscription_id, user_id)` partial unique, `(subscription_id, lower(email))` partial unique, `(next_delivery_at)` partial where not paused and not unsubscribed and not undeliverable, `(sponsor_user_id)`
- `data_explorer_subscription_deliveries(recipient_id, scheduled_for)` unique

## Core change

`app/models/group_history.rb` gains nine action values, appended after `remove_user_as_group_owner: 5`:

| Name | Value |
|---|---|
| `dashboard_tile_created` | 6 |
| `dashboard_tile_removed` | 7 |
| `dashboard_subscription_created` | 8 |
| `dashboard_subscription_removed` | 9 |
| `dashboard_share_link_created` | 10 |
| `dashboard_share_link_revoked` | 11 |
| `dashboard_embedding_enabled` | 12 |
| `dashboard_embedding_disabled` | 13 |
| `dashboard_imported` | 14 |

## Migration notes

- All new tables are created with the plugin's migration path. No existing table is altered.
- Indexes on new tables are created in the same migration, since the tables are empty.
- Follow `.skills/discourse-migration` for the migration file, including the post-migrate split if any backfill is needed. No backfill is needed: dashboards are created on first access (research C9).
