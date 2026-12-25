# Data Model: Report Dashboards

All tables are created by plugin migrations (`plugins/discourse-data-explorer/db/migrate/`), prefix `data_explorer_`, additive only. Models live in `DiscourseDataExplorer::`. Migration authoring follows the `discourse-migration` skill (one table per migration, indexes named explicitly, no foreign key constraints, per Discourse convention).

A **dashboard** has no table (research D-02): it is the set of tiles, managers and subscriptions sharing a `group_id`.

## `data_explorer_report_managers` → `ReportManager`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| group_id | bigint, not null | |
| user_id | bigint, not null | |
| granted_by_id | bigint, not null | owner or admin who marked them |
| created_at, updated_at | datetime | |

Indexes: unique `(group_id, user_id)`; `(user_id)`.

Rules: only owners/admins create or delete rows (FR-014). A manager is valid only while `user` is a group member; group owners are managers implicitly with no row.

## `data_explorer_dashboard_tiles` → `DashboardTile`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| group_id | bigint, not null | the dashboard |
| query_id | bigint, not null | **immutable after create** (FR-012) |
| creator_id | bigint, not null | entitlement identity for refresh; set to the editor on every edit (FR-011) |
| title | string(120), not null | 1–120 chars after strip |
| visualization | integer enum, not null | `table 0`, `number 1`, `bar 2`, `line 3` |
| size | integer enum, not null | `s1x1 0`, `s2x1 1`, `s2x2 2` |
| parameters | jsonb, not null, default `{}` | validated against the report's declared params (FR-005) |
| position | integer, not null | dense order within the group (FR-013) |
| embed_enabled | boolean, not null, default false | |
| created_at, updated_at | datetime | |

Indexes: `(group_id, position)` (unique, deferred renumbering done in one statement); `(query_id)`; `(creator_id)`.

Validation: title length; size/visualization enum; tile count per group ≤ `data_explorer_dashboards_max_tiles` (checked in service under a group-level `DistributedMutex` so concurrent adds cannot exceed it); parameters pass `Parameter` type, required and allowed-values checks, naming the failing parameter; report must be visible and openable by the creator.

Relationships: `belongs_to :group`, `:query`, `:creator (User)`; `has_one :result` (`DashboardTileResult`, `dependent: :delete`); `has_many :subscriptions`, `:share_links` (`dependent: :destroy`, matching "a removed tile stops links, embedding and its subscriptions", while dashboard subscriptions are unaffected).

Derived (never stored): `live?` and per-viewer visibility via `DashboardTiles::Access` (research D-05).

## `data_explorer_dashboard_tile_results` → `DashboardTileResult`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| tile_id | bigint, not null | |
| columns | jsonb | column names/types as produced by the run |
| rows | jsonb | stored rows, capped (research D-04) |
| relations | jsonb | related object ids by type (users, topics, posts, badges, groups) |
| row_count | integer | rows stored |
| truncated | boolean, default false | cap hit |
| status | integer enum, not null | `pending 0`, `ok 1`, `failed 2` |
| last_error | text | short sanitized message, never SQL |
| refreshed_at | datetime | last **successful** refresh |
| failed_at | datetime | |
| claimed_until | datetime | refresh claim (prevents double run) |
| created_at, updated_at | datetime | |

Indexes: unique `(tile_id)`; `(refreshed_at)` for the scheduler's oldest-first scan.

State transitions: `pending` (created, never refreshed) → `ok` (success) → `failed` on error (rows/columns kept, `refreshed_at` unchanged) → `ok` on the next success. A result is **served** only when the tile is live for the audience (FR-012, FR-055); the row is never cleared by access changes, so regaining access restores the tile at the next refresh with its existing links and subscriptions (User Story 2, scenario 3).

## `data_explorer_dashboard_subscriptions` → `DashboardSubscription`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| group_id | bigint, not null | |
| tile_id | bigint, null | null = whole dashboard |
| creator_id | bigint, not null | |
| frequency | integer enum, not null | `daily`, `weekdays`, `weekly`, `monthly` |
| local_time | string(5), not null | `HH:MM` |
| timezone | string, not null | IANA name, validated against `ActiveSupport::TimeZone` |
| day_of_week | integer, null | weekly |
| day_of_month | integer, null | monthly, 1–31, clamped to month length at run time |
| skip_when_empty | boolean, default false | |
| created_at, updated_at | datetime | |

Indexes: `(group_id)`; `(tile_id)`; `(creator_id)`.

Behavior: **active** is derived: creator still entitled as in FR-024 (admin, or manager and member) and tile (if any) exists; otherwise recipients are not delivered but rows stay visible to managers for takeover/removal (FR-024). A subscription with no recipients is deactivated: `DashboardSubscription#recipients.none?` → treated inactive and excluded from deliveries; removed with the last recipient's unsubscribe (FR-032).

## `data_explorer_dashboard_subscription_recipients` → `DashboardSubscriptionRecipient`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| subscription_id | bigint, not null | |
| user_id | bigint, null | account recipient |
| email | string(254), null | email-only recipient, stored lowercase |
| format | integer enum, not null | `table`, `csv`, `table_and_csv` |
| paused | boolean, default false | |
| added_via | integer enum, not null | `self`, `manager`, `colleague` |
| added_by_id | bigint, null | user id; null when a colleague added by an email recipient |
| added_by_recipient_id | bigint, null | the recipient who used "Add a colleague" |
| local_time | string(5), null | personal override (assumption on personal schedules) |
| timezone | string, null | personal override |
| next_run_at | datetime, not null | UTC; atomic claim target (research D-07) |
| last_delivered_at | datetime | |
| manage_salt | string, not null | random, rotatable (research D-08) |
| manage_token_digest | string(64), not null | SHA-256 of the derived token |
| created_at, updated_at | datetime | |

Constraints (CHECK): exactly one of `user_id`, `email` is set. Indexes: unique `(subscription_id, user_id)` where `user_id IS NOT NULL`; unique `(subscription_id, lower(email))` where `email IS NOT NULL`; unique `(manage_token_digest)`; `(next_run_at)` where `paused = false`.

Validation: email format and ≤254 chars; external (email-only) recipients per subscription ≤ `data_explorer_dashboards_max_external_recipients`, counting colleague additions (FR-018, FR-031), enforced under a subscription-level lock; an email belonging to an existing account becomes an account recipient only if that user is a member entitled to the content, else the refusal message is generic and identical to other refusals (spec US4 scenario 8); account recipients must be group members entitled to the content.

## `data_explorer_dashboard_share_links` → `DashboardShareLink`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| tile_id | bigint, not null | stable target through edits (FR-034) |
| creator_id | bigint, not null | its entitlement is part of `live?` (FR-012) |
| token_digest | string(64), not null | SHA-256 of a 32-byte random token; plaintext shown once |
| token_hint | string(4), not null | last four characters, for the panel list |
| expires_at | datetime, null | 7/30/90 days or null = Never |
| revoked_at | datetime, null | |
| view_count | integer, not null, default 0 | atomic increment |
| last_viewed_at | datetime, null | |
| created_at, updated_at | datetime | |

Indexes: unique `(token_digest)`; `(tile_id)`.

A link is *usable* when not revoked, not expired, its tile is live and the creator is still a manager/admin. Anything else yields the same neutral response as an unknown token (FR-035).

## Settings (`plugins/discourse-data-explorer/config/settings.yml`)

| Name | Type | Default | Notes |
|---|---|---|---|
| `data_explorer_dashboards_enabled` | bool | false | `client: true` |
| `data_explorer_dashboards_max_tiles` | int | 24 | min 1, max 100, `client: true` |
| `data_explorer_dashboards_max_external_recipients` | int | 10 | min 0, max 50, `client: true` |

## Core change

`GroupHistory.actions` gains the ten dashboard actions listed in research D-13 (additive enum values, English labels in core locales). No schema change (the column stores integers).

## Entity relationship summary

```text
Group 1─* ReportManager *─1 User
Group 1─* DashboardTile *─1 Query (immutable) ; DashboardTile *─1 User (creator)
DashboardTile 1─1 DashboardTileResult
DashboardTile 1─* DashboardShareLink
Group 1─* DashboardSubscription *─0..1 DashboardTile
DashboardSubscription 1─* DashboardSubscriptionRecipient *─0..1 User
```

## Export file (not stored)

See [contracts/dashboard-export.schema.json](./contracts/dashboard-export.schema.json).
