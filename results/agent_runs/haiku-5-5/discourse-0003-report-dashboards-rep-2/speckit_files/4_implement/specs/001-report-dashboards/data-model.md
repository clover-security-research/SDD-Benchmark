# Data Model: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All new tables live in the `discourse-data-explorer` plugin with the `data_explorer_` prefix. Migrations follow `.skills/discourse-migration`. Foreign keys are indexed. Timestamps are `timestamp` columns with Rails defaults.

## Changed existing table

### `data_explorer_queries` (add column)
| Column | Type | Notes |
|---|---|---|
| `pending_approval` | boolean, not null, default false | Set only by dashboard import (FR-046). When true, the runner and the refresh job refuse to run the query. Cleared by an admin approval. |

## Entities

### Dashboard (`data_explorer_dashboards`)
One row per group. Created lazily (research R3).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `group_id` | bigint, not null | Unique index. Owning group. |
| `layout` | jsonb, not null, default `[]` | Ordered array of `{ tile_id, x, y, w, h }`. Size values follow FR-002 (1×1, 2×1, 2×2). |
| `layout_version` | integer, not null, default 0 | Incremented on each layout save (research R18). |
| `created_at`, `updated_at` | timestamp | |

Constraints: at most `data_explorer_dashboard_max_tiles` tiles (FR-002, FR-050), enforced in the tile service, not by a DB constraint, so changing the setting needs no migration.

### Report manager (`data_explorer_dashboard_managers`)
Grants manager status for one group (FR-013). Group owners are managers without a row.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `group_id` | bigint, not null | |
| `user_id` | bigint, not null | |
| `granted_by_user_id` | bigint, not null | Owner or admin who granted it. |
| `created_at`, `updated_at` | timestamp | |

Unique index on `(group_id, user_id)`. Removing a row, or a user leaving the group, ends manager status. Its effect on share links and subscriptions is in the state transitions below.

### Tile (`data_explorer_dashboard_tiles`)
A report on a dashboard with saved parameters (FR-002, FR-011).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dashboard_id` | bigint, not null | FK to dashboards. Indexed. |
| `query_id` | bigint, not null | FK to `data_explorer_queries`. Indexed. |
| `creator_id` | bigint, not null | User who last saved the report or parameters (FR-011). |
| `title` | string(120), not null | FR-002. |
| `visualization` | string, not null | One of `table`, `number`, `bar`, `line`. |
| `size` | string, not null | One of `1x1`, `2x1`, `2x2`. |
| `params` | jsonb, not null, default `{}` | Saved parameter values, validated against the report's declared parameters on save (FR-004). |
| `needs_update` | boolean, not null, default false | Set when the report's declared parameters change after save (spec edge case). Cleared on re-save. |
| `embed_enabled` | boolean, not null, default false | FR-033. |
| `unavailable_reason` | string, null | Set by the refresh job or lifecycle hooks: `report_removed`, `creator_lost_access`, `report_deleted`, `report_pending`. Null when available. |
| `created_at`, `updated_at` | timestamp | |

Indexes: `dashboard_id`, `query_id`.

### Tile result (`data_explorer_tile_results`)
The latest output of a tile's report. One row per tile (research R2).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `tile_id` | bigint, not null | Unique index. |
| `payload` | jsonb, null | Result in the format the existing report views use (columns, rows, related objects). Null until the first successful refresh. |
| `public_safe` | boolean, not null, default false | True only when every related object in `payload` is visible to an anonymous guardian (research R7). |
| `refreshed_at` | timestamp, null | Time of the last successful refresh. Drives "Refreshed N min ago" (FR-006) and refresh ordering (FR-051). |
| `last_attempted_at` | timestamp, null | Time of the last attempt, successful or not. |
| `last_error` | string, null | Short failure text, for example timeout or query error. Cleared on success. |
| `last_error_at` | timestamp, null | Edge case: keep the last good result and show the failure time. |

Invariant: a failed refresh never clears `payload` or `refreshed_at` (spec edge case).

### Share link (`data_explorer_share_links`)
Unguessable, expiring grant to view one tile (FR-028 to FR-032).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `tile_id` | bigint, not null | Indexed. |
| `token` | string, not null | Unique index. Random 32 bytes, URL-safe (research R10). |
| `created_by_user_id` | bigint, not null | Manager who created it. Used when manager status is lost. |
| `expires_at` | timestamp, null | Null means never. Otherwise 7, 30 or 90 days from creation (FR-029). |
| `revoked_at` | timestamp, null | Set by revoke or by loss of manager status (FR-016). |
| `view_count` | integer, not null, default 0 | FR-031. |
| `created_at`, `updated_at` | timestamp | |

### Subscription (`data_explorer_subscriptions`)
A recurring delivery for a dashboard or one of its tiles (FR-018, FR-021).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `dashboard_id` | bigint, not null | |
| `tile_id` | bigint, null | Null means the whole dashboard (FR-021). |
| `creator_id` | bigint, not null | |
| `frequency` | string, not null | `daily`, `weekday` (Monday to Friday), `weekly`, `monthly`. |
| `time_of_day` | time, not null | Local wall-clock time. |
| `timezone` | string, not null | Named IANA zone. Default is the creator's timezone (spec assumption). |
| `format` | string, not null | `table`, `csv`, `table_and_csv` (FR-018). |
| `skip_when_empty` | boolean, not null, default false | FR-023. |
| `paused` | boolean, not null, default false | Set when the creator loses manager status (FR-016). |
| `next_run_at` | timestamp, not null | UTC. Recomputed after each send (research R11). |
| `last_sent_local_date` | date, null | Prevents a second send on the same local date across a DST fall-back. |
| `created_at`, `updated_at` | timestamp | |

Index: `(paused, next_run_at)` for the dispatch query.

### Subscription recipient (`data_explorer_subscription_recipients`)
One person on a subscription (FR-019, FR-026).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `subscription_id` | bigint, not null | Indexed. |
| `user_id` | bigint, null | Set for forum account holders. Null for email-only recipients. |
| `email` | string, null | Set for email-only recipients. Lowercased. Unique per subscription when set. |
| `format` | string, null | Overrides the subscription format for this recipient (FR-026). Null means inherit. |
| `paused` | boolean, not null, default false | FR-026. Also set when the user is removed from the group (spec edge case). |
| `added_via` | string, not null | `self`, `manager` or `colleague` (spec key entity). |
| `added_by_recipient_id` | bigint, null | Set when `added_via` is `colleague`. |
| `token` | string, not null | Unique index. Manage-link secret (FR-025). |
| `created_at`, `updated_at` | timestamp | |

Constraints:
- Exactly one of `user_id` or `email` is set.
- Unique `(subscription_id, user_id)` where `user_id` is set.
- Unique `(subscription_id, email)` where `email` is set.
- Email-only recipients count toward `data_explorer_subscription_max_email_recipients` per subscription (FR-019, FR-026). The count is enforced in the service, and includes colleagues.

### Dashboard export file (not stored)
Version 1 JSON, produced and consumed by services (FR-042). Described in `contracts/export-file-v1.md`.

## Relationships

- Group 1 — 0..1 Dashboard
- Dashboard 1 — 0..24 Tile (limit from setting)
- Tile 1 — 0..1 Tile result
- Tile 1 — 0..n Share link
- Dashboard 1 — 0..n Subscription; Tile 1 — 0..n Subscription (nullable `tile_id`)
- Subscription 1 — 1..n Recipient
- Tile n — 1 Query (`data_explorer_queries`); a query may be on many tiles and many dashboards
- Dashboard manager: Group 1 — n manager rows; owners are implicit managers

## State transitions

### Tile availability
```
available ──(report removed from group | report deleted | creator loses access | report pending)──▶ unavailable(reason)
unavailable(creator_lost_access) ──(a current manager re-saves the tile)──▶ available   (FR-017)
unavailable(report_removed)       ──(report shared with group again and tile re-saved)──▶ available
unavailable(report_pending)       ──(admin approves report)──▶ available, then refreshed (FR-048)
any ──(report declared parameters change)──▶ needs_update = true; no refresh until re-saved
```
Viewer-side visibility is computed per request from `user_can_access_query?` (research R6). The stored `unavailable_reason` is what managers see and what the refresh job honours.

### Tile result freshness
```
never refreshed ──(success)──▶ fresh(refreshed_at = now, last_error = nil)
fresh ──(due by age, or manual refresh allowed)──▶ refreshing
refreshing ──(success)──▶ fresh
refreshing ──(failure)──▶ fresh-but-stale(payload kept, last_error set, last_error_at = now)
```
A stale result remains visible with its failure time (spec edge case). A refresh producing `public_safe = false` after a share link or embed exists switches public views to the unavailable message until a later clean refresh (FR-041).

### Share link
```
active ──(expires_at passes)──▶ expired   (public page: "no longer available")
active ──(manager revokes, or creator loses manager status)──▶ revoked
```
Revoked and expired are terminal. A new link is created as a new row.

### Subscription
```
active ──(creator loses manager status)──▶ paused(by_owner_change)   (FR-016; not deleted)
paused ──(a current manager resumes)──▶ active
active ──(recipient pauses own delivery)──▶ recipient.paused = true (others unaffected, US5.4)
active ──(manager or recipient unsubscribes)──▶ recipient removed; subscription deleted when last recipient leaves
any ──(tile unavailable for the recipient)──▶ no delivery; empty tiles do not send a message (edge case)
```

### Recipient
```
account holder ──(removed from group)──▶ paused and deliveries stop (edge case, FR-015)
email-only ──(bounce or unsubscribe via manage link)──▶ removed
```

### Layout save
```
client reads layout_version = v
save(v) ──(dashboard.layout_version == v)──▶ layout replaced, layout_version = v + 1
save(v) ──(otherwise)──▶ rejected "layout changed"; client reloads (edge case)
```

### Pending import report
```
created by import (pending_approval = true, no group rows) ──(admin approve)──▶ pending_approval = false
approved report ──(admin shares it with the group)──▶ tiles become available and refresh (FR-048)
```

## Validation rules (from requirements)

- Title length ≤ 120 characters (FR-002).
- Size ∈ {1×1, 2×1, 2×2}; visualization ∈ {table, number, bar, line} (FR-002).
- Saved params must match declared parameters: type, required, allowed list values; the error names the parameter (FR-004). Missing required date parameter is rejected (US2.2).
- Dashboard tile count ≤ setting, default 24 (FR-002, US2.3).
- Email-only recipients per subscription ≤ setting, default 10; colleagues count (FR-019, FR-026).
- Email is unique per subscription; a colleague whose email is already on the subscription, or who is a current group member, is refused (edge case).
- Manual refresh: at most one per tile per minute; the response includes the next allowed time (edge case).
- Share link expiry ∈ {7, 30, 90 days, never}; default 90 days (FR-029).
- Share link or embed creation refused when `public_safe = false`, with the reason (FR-040).
- Import: all tiles validated before any write; any parameter failure rejects the whole file and names the tile (FR-047).
