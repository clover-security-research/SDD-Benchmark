# Data Model: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-25 | **Research**: [research.md](./research.md)

All tables are new, live in the Data Explorer plugin (`plugins/discourse-data-explorer/db/migrate`), and are prefixed `data_explorer_`. Models are namespaced `DiscourseDataExplorer::`. Existing tables (`data_explorer_queries`, `data_explorer_query_groups`, `groups`, `group_users`, `users`) are read, never altered.

Migrations must be written with the `.skills/discourse-migration` skill. Foreign keys to plugin tables are enforced in the database; references to core tables (`users`, `groups`) are indexed integers cleaned up by the reconciler and by `group_destroyed` / `user_destroyed` handlers.

## Relationships

```text
Group 1──0..1 Dashboard 1──* Tile *──0..1 Query (existing)
                  │            ├──0..1 TileResult
                  │            ├──*    ShareLink
                  │            └──0..1 PendingReportRequest
                  ├──* Subscription *──0..1 Tile        (target: dashboard or one tile)
                  │         └──* SubscriptionRecipient
                  └──* PendingReportRequest
Group 1──* ReportManager *──1 User
```

## Entities

### Dashboard — `data_explorer_dashboards`

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint PK | |
| `group_id` | integer, not null, **unique** | One dashboard per group |
| `created_at`, `updated_at` | datetime | |

- Created lazily on a manager's first write; reading a dashboard never writes.
- Hidden from members while the group has no shared report (computed, not stored).

### ReportManager — `data_explorer_report_managers`

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint PK | |
| `group_id` | integer, not null | |
| `user_id` | integer, not null | Must be a current member when created |
| `designated_by_id` | integer, not null | Group owner or admin |
| `created_at` | datetime | |

- Unique index on `(group_id, user_id)`.
- Group owners and admins are managers without a row.
- **Effective manager** (computed on every check): account active and not suspended, and (admin, or current owner of the group, or has a row here **and** is a current member).
- Row is deleted when the person leaves the group (event fast path + reconciler).

### Tile — `data_explorer_dashboard_tiles`

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint PK | Never exposed in sign-in-free addresses |
| `dashboard_id` | bigint FK, not null | |
| `query_id` | bigint, null | Null only while awaiting approval; no FK because default reports have negative ids that may not be persisted |
| `pending_report_request_id` | bigint FK, null | Set while awaiting approval |
| `title` | string(120), not null | |
| `visualization` | integer enum, not null | `table`, `number`, `bar`, `line` |
| `size` | integer enum, not null | `1x1`, `2x1`, `2x2` |
| `position` | integer, not null | Order within the dashboard |
| `params` | jsonb, not null, default `{}` | Saved parameter values as entered (strings) |
| `params_error` | string, null | Set when saved values stop validating |
| `embed_enabled` | boolean, not null, default false | |
| `embed_token` | string, null, unique | Present only while embedding is on; replaced on every enable |
| `embed_enabled_by_id` | integer, null | Publisher, for the manager-loss rule |
| `last_saved_by_id` | integer, not null | Audit only; never used for access |
| `last_refresh_attempt_at` | datetime, null | |
| `last_refresh_error` | integer enum, null | `timeout`, `invalid_params`, `query_error` |
| `last_refresh_error_detail` | text, null | Database message; serialized to admins only |
| `refresh_requested_at` | datetime, null | Prioritises the tile (refresh now, report edited) |
| `created_at`, `updated_at` | datetime | |

Validation rules

- `title` present, ≤ 120 characters; `visualization` and `size` within the enums.
- Exactly one of `query_id` / `pending_report_request_id` is set.
- On create and update by a person: the report is not hidden, the saver can open it (`user_can_access_query?`), it has no internal parameters, and `params` pass `TileParameters` validation with errors keyed by parameter name (FR-008, FR-009).
- Count of tiles per dashboard ≤ `data_explorer_dashboard_max_tiles` (checked under a lock on the dashboard row).
- Embedding can be enabled only when the tile is group-shared and the site has at least one embeddable host.

Derived state (computed by `TileAvailability`, never stored)

| State | Condition | Members see | Managers see |
|-------|-----------|-------------|--------------|
| `awaiting_approval` | `pending_report_request_id` set | nothing | placeholder |
| `unavailable` | report missing, hidden, or (for a group tile) not shared with the dashboard's group | nothing | placeholder "report no longer available" |
| `needs_attention` | `params_error` set | nothing | what to fix |
| `preparing` | available, no stored result | "preparing" | same |
| `ready` | available, stored result exists | result + age | result + age + last failure category if any |

A tile built from one of the manager's other reports is additionally filtered per viewer by `user_can_access_query?`.

Deleting a tile deletes its result, share links and tile-level subscriptions (with their recipients).

### TileResult — `data_explorer_dashboard_tile_results`

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint PK | |
| `tile_id` | bigint FK, not null, **unique** | Latest result only; no history |
| `columns` | jsonb, not null | Column names |
| `column_types` | jsonb, not null | PostgreSQL type OIDs, for JSON/date rendering |
| `rows` | jsonb, not null | Raw values as returned (strings/nulls) |
| `row_count` | integer, not null | |
| `truncated` | boolean, not null, default false | Row or size cap hit |
| `duration_ms` | integer | |
| `query_sql_digest` | string(64), not null | Detects report edits |
| `params_digest` | string(64), not null | Detects parameter edits |
| `refreshed_at` | datetime, not null, indexed | Source of "Refreshed N min ago" |

- Contains no related-object data and nothing derived from any person's permissions.
- Replaced atomically on a successful refresh; kept on a failed refresh; deleted by the reconciler within one cycle (2 min) of the tile no longer being refreshable, and with its tile.

### Subscription — `data_explorer_dashboard_subscriptions`

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint PK | |
| `dashboard_id` | bigint FK, not null | |
| `tile_id` | bigint FK, null | Null = whole dashboard |
| `created_by_id` | integer, not null | |
| `frequency` | integer enum, not null | `daily`, `weekdays`, `weekly`, `monthly` |
| `day_of_week` | integer 0–6, null | Required for `weekly` |
| `day_of_month` | integer 1–31, null | Required for `monthly`; clamped to month end |
| `time_of_day` | time, not null | Minute precision |
| `timezone` | string, not null | Valid IANA name |
| `skip_when_empty` | boolean, not null, default false | |
| `created_at`, `updated_at` | datetime | |

- A subscription created by an ordinary member may only ever contain that member as recipient (enforced in the service and re-checked when recipients are added).
- Ends (is deleted) when it has no recipients left, when its tile is deleted (tile-level), or when the dashboard's group is destroyed.

### SubscriptionRecipient — `data_explorer_dashboard_subscription_recipients`

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint PK | |
| `subscription_id` | bigint FK, not null | |
| `user_id` | integer, null | Account holder |
| `email` | string, null | Email-only recipient, normalised lower-case |
| `added_via` | integer enum, not null | `self`, `manager`, `colleague` |
| `added_by_user_id` | integer, null | Publisher for manager-added rows |
| `added_by_recipient_id` | bigint, null | For colleague-added rows |
| `format` | integer enum, not null | `table`, `csv`, `table_and_csv` |
| `time_of_day_override` | time, null | Recipient's own delivery time |
| `paused` | boolean, not null, default false | |
| `paused_reason` | integer enum, null | `self`, `manager`, `publisher_lost_access`, `bounces` |
| `confirmed_at` | datetime, null | Null only for unconfirmed colleague rows |
| `confirmation_token_digest` | string(64), null, unique | Single use; cleared on confirm |
| `confirmation_expires_at` | datetime, null | 7 days |
| `manage_token` | string, not null, **unique** | 32 random bytes; stable for the life of the row |
| `next_delivery_at` | datetime, null, indexed | UTC; null while paused or unconfirmed |
| `last_delivered_at` | datetime, null | |
| `bounce_count` | integer, not null, default 0 | |
| `created_at`, `updated_at` | datetime | |

Validation rules

- Exactly one of `user_id` / `email`.
- Unique `(subscription_id, user_id)` and unique `(subscription_id, lower(email))`.
- `user_id` must be a current member of the dashboard's group when added (admins creating for others are held to the same rule for the people they add).
- Email-only rows (`manager` + `colleague`, confirmed or pending) per subscription ≤ `data_explorer_subscription_max_external_recipients`.
- `colleague` rows cannot create further `colleague` rows.
- An email that belongs to an account becomes a `user_id` row if that account is a member; otherwise it is refused.

State transitions

```text
colleague-added:  pending ──confirm (POST, token)──▶ active
                     └──7 days──▶ deleted
any:              active ◀──pause/resume (self or manager)──▶ paused
manager-added email-only:  active ──publisher loses manager──▶ paused(publisher_lost_access) ──manager resumes──▶ active (publisher := resuming manager)
email-only:       active ──repeated bounces──▶ paused(bounces)
account holder:   active ──leaves group / account removed──▶ deleted
any:              ──unsubscribe / removed by manager──▶ deleted
```

Delivery eligibility (checked at send time): not paused, confirmed, `next_delivery_at` due; account holders must be active, not suspended, not staged, and current members; manager-added email-only recipients require their publisher to still be an effective manager.

### ShareLink — `data_explorer_dashboard_share_links`

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint PK | |
| `tile_id` | bigint FK, not null | Follows the tile through rename, resize, reorder |
| `token_digest` | string(64), not null, **unique** | SHA-256 of the token; the token itself is not stored |
| `created_by_id` | integer, not null | Publisher |
| `expires_at` | datetime, null | Null = never; otherwise 7, 30 or 90 days from creation |
| `revoked_at` | datetime, null | |
| `revoked_reason` | integer enum, null | `manual`, `publisher_lost_access` |
| `view_count` | integer, not null, default 0 | Incremented atomically per successful page view |
| `last_viewed_at` | datetime, null | |
| `created_at` | datetime | |

Serves data only when all hold at request time: feature on; not revoked; not expired; creator is an effective manager of the tile's group; tile is group-shared and in state `ready` (state `preparing` renders the "not ready" notice). Not revoked or expired links work again if the report is re-shared with the group.

### PendingReportRequest — `data_explorer_pending_report_requests`

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint PK | |
| `dashboard_id` | bigint FK, not null | Group the approved report will be shared with |
| `requested_by_id` | integer, not null | Non-admin importer |
| `name` | string(255), not null | |
| `description` | text, null | ≤ 10 000 characters |
| `sql` | text, not null | ≤ 100 000 characters; **stored, never executed** |
| `status` | integer enum, not null | `pending`, `approved`, `rejected` |
| `resolved_by_id` | integer, null | Admin |
| `resolved_at` | datetime, null | |
| `query_id` | bigint, null | Report created on approval |
| `created_at`, `updated_at` | datetime | |

State transitions

```text
pending ──admin approves──▶ approved   (CreateQuery as that admin, tag imported-dashboard, shared with group; waiting tiles get query_id; sql column blanked)
pending ──admin rejects──▶ rejected    (sql blanked; waiting tiles become removable placeholders; requester notified)
pending ──dashboard re-imported / tiles removed──▶ deleted when no tile references it
```

Only an admin can read `sql` of a request. Length limits mirror the existing query limits.

## Settings (`plugins/discourse-data-explorer/config/settings.yml`)

| Setting | Default | Notes |
|---------|---------|-------|
| `data_explorer_dashboards_enabled` | `false` | `client: true`; gates every route, job and UI element |
| `data_explorer_dashboard_max_tiles` | `24` | min 1, max 100, `client: true` |
| `data_explorer_subscription_max_external_recipients` | `10` | min 0, max 100, `client: true` |

## Constants (code, not settings)

| Constant | Value |
|----------|-------|
| Target result age | 15 minutes (refresh scheduled at 12) |
| Refresh capacity | 200 tiles per rolling 15 minutes per site |
| Refresh now | 1 per tile per minute |
| Stored result cap | site result limit rows, 1 MB |
| Rows shown on dashboard / share / embed | 200 |
| Rows in a delivery | 100 per tile |
| Import file | 1 MB, format version 1 |
| Colleague confirmation lifetime | 7 days |
| Reconciler interval | 2 minutes |

## Requirement coverage

| Entity / rule | Requirements |
|---------------|--------------|
| Dashboard, Tile, limits | FR-002, FR-006–FR-009, FR-012 |
| ReportManager, effective manager | FR-003, FR-004, FR-019 |
| TileAvailability derived state | FR-010, FR-015, FR-017, FR-020 |
| TileResult | FR-011, FR-013–FR-016 |
| Subscription, SubscriptionRecipient | FR-018, FR-021–FR-030 |
| ShareLink | FR-031–FR-034 |
| Tile embed fields | FR-035–FR-039 |
| PendingReportRequest | FR-005, FR-041–FR-045 |
