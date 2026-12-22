# Data Model: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the Data Explorer plugin, and all models live under `DiscourseDataExplorer::`. Existing tables used are `groups`, `group_users`, `users`, `data_explorer_queries`, `data_explorer_query_groups`, `group_histories`, `email_logs`, `uploads` and `topics`.

Migrations are purely additive (`create_table` with indexes) and need no data backfill. Following `.skills/discourse-migration`, they add no foreign-key constraints. Cleanup is done in code, through `dependent:` options, the group-destroy job and the prune job.

```text
Group 1──1 Dashboard 1──* DashboardTile 1──1 TileResult
  │            │               │  └──* ShareLink
  │            │               └──(query_id)── Query ──* QueryGroup ──(group_id)── Group
  │            └──* DashboardSubscription ──(tile_id?)── DashboardTile
  │                        └──* SubscriptionRecipient ──* DashboardDelivery
  ├──* ReportManager ── User
  └──* DashboardView
```

---

## Dashboard — `data_explorer_dashboards`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| group_id | integer, not null | **unique index** |
| created_at / updated_at | datetime | |

- There is one dashboard per group. It is created lazily on the first manager write or on the first `GET` by a member when the group has at least one shared report (FR-002). A plain view needs no row: the serializer returns an empty dashboard.
- Layout is not a separate document. It is derived from `DashboardTile.position` and `size` (spec: "Holds the tile layout").
- Associations: `belongs_to :group`; `has_many :tiles, -> { order(:position, :id) }, dependent: :destroy`; `has_many :subscriptions, dependent: :destroy`; `has_many :views`.

## ReportManager — `data_explorer_report_managers`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| group_id | integer, not null | |
| user_id | integer, not null | |
| appointed_by_id | integer, not null | owner or admin who appointed |
| created_at / updated_at | datetime | |

- Indexes: **unique `(group_id, user_id)`**, plus `(user_id)`.
- Validation: the user must be a current member of the group when appointed, must not be an owner (owners are implicit), and cannot be a bot.
- An effective manager of G is `admin ∨ group_users(G, u).owner ∨ (ReportManager(G, u) ∧ group_users(G, u) exists)`. This is computed by `TileAuthority.manager_ids_for(group_ids)` in a single SQL union.
- Lifecycle: the row is deleted on `:user_removed_from_group` (US8-3) and on `RemoveReportManager`.

## DashboardTile — `data_explorer_dashboard_tiles`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| dashboard_id | bigint, not null | index `(dashboard_id, position)` |
| query_id | bigint, not null | index; may be negative (default queries) |
| title | string(120), not null | FR-005; stripped; shown as text only |
| visualization | integer, not null | enum `table: 0, number: 1, bar: 2, line: 3` |
| size | integer, not null | enum `one_by_one: 0, two_by_one: 1, two_by_two: 2` |
| position | integer, not null | 0-based, dense after each layout save |
| params | jsonb, not null, default `{}` | raw string values keyed by parameter identifier |
| creator_id | integer, not null | authority holder (FR-013c, FR-014) |
| embed_enabled | boolean, not null, default false | |
| embed_owner_id | integer, null | manager who last turned embedding on or regenerated the key; gates the embed like a share link's creator (US3-2) |
| embed_key_nonce | string(32), null | set on first enable; replaced on regenerate |
| embed_key_digest | string(64), null | **unique partial index** `WHERE embed_key_digest IS NOT NULL` |
| refresh_enqueued_at | datetime, null | dedupe guard for refresh jobs |
| created_at / updated_at | datetime | |

**Validation rules**

- `title`: present, ≤ 120 characters.
- `query_id`: on create, update and import, `Query.for_group(dashboard.group).exists?(id: query_id)` (FR-007). The query must not declare an internal parameter (R-05).
- `params`: `query.cast_params(params)` must not raise (FR-008). Keys not declared by the query are dropped.
- Count: `dashboard.tiles.count < SiteSetting.data_explorer_dashboard_max_tiles` on create (FR-006). An existing over-limit dashboard keeps its tiles but cannot add more (edge case).
- The embed serves data only when the tile is `ok` **and** `embed_owner_id` is a current manager or admin. Otherwise the panel shows "Needs a new owner" for the embed, and **Take over** sets `embed_owner_id`.
- `embed_enabled = true` requires `EmbeddableHost.exists?` and `SiteSetting.data_explorer_dashboards_allow_public_sharing` (FR-033, FR-044).

**Derived status** (not stored; computed by `TileAuthority`)

| Status | Condition | Effect |
|---|---|---|
| `ok` | report shared with group ∧ visible ∧ creator is manager or admin ∧ params cast | serves the stored result |
| `report_unavailable` | report not shared with the group, hidden, or deleted (FR-013 a/b) | no data anywhere; result discarded; managers see "Report no longer available to this group" |
| `needs_new_owner` | creator not a manager or admin (FR-013 c) | no data anywhere; result kept; managers see "Needs a new owner" + **Take over** |
| `parameters_invalid` | `cast_params` fails after an admin SQL edit | no refresh; last valid result still shown with true age; managers see "Parameters need updating" |

Display sub-states come from `TileResult`: `waiting` (no result yet), `failed` (`last_failed_at > refreshed_at`) and `stale`.

**State transitions**

```text
created ──refresh ok──▶ ok(fresh) ──15 min──▶ ok(due) ──refresh──▶ ok(fresh)
   │                         │
   │          report unshared/hidden ──▶ report_unavailable ──reshared + take over/re-save──▶ ok
   │          creator loses role       ──▶ needs_new_owner   ──take over (creator := actor)──▶ ok
   │          admin edits params away  ──▶ parameters_invalid ──manager re-saves params──▶ ok
   └──destroy──▶ (tile, result, share links, tile subscriptions removed)
```

Editing or taking over a tile sets `creator_id = acting user` (FR-014).

## TileResult — `data_explorer_dashboard_tile_results`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| tile_id | bigint, not null | **unique index** |
| columns | jsonb, not null | `["name", "user_id", …]` |
| column_types | jsonb, not null | PG type OIDs, which `StoredResult#ftype` needs for JSON-column detection |
| rows | jsonb, not null | array of arrays of strings or null (the `pg_result.values` shape) |
| row_count | integer, not null | |
| truncated | boolean, not null, default false | set when the 1 MB payload cap trims rows |
| duration_ms | float | |
| refreshed_at | datetime, null | last **successful** refresh; index for oldest-first |
| last_failed_at | datetime, null | |
| last_error | string(1000), null | formatted with `QueryErrorFormatter`; shown to managers only |
| created_at / updated_at | datetime | |

- There is one row per tile, replaced in place on each successful refresh (upsert on `tile_id`).
- Discard (FR-013) deletes the row.
- Rows never contain related-object cards. Cards are computed per viewer at read time (R-07).
- The due-tile query is `LEFT JOIN tile_results … WHERE refreshed_at IS NULL OR refreshed_at < now() - interval '15 minutes' ORDER BY refreshed_at NULLS FIRST, tiles.id`, supported by an index on `refreshed_at`.

## DashboardSubscription — `data_explorer_dashboard_subscriptions`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| dashboard_id | bigint, not null | index |
| tile_id | bigint, null | null = whole dashboard; index |
| frequency | integer, not null | enum `daily: 0, weekdays: 1, weekly: 2, monthly: 3` |
| time_of_day_minutes | integer, not null | 0–1439 |
| timezone | string, not null | must be in `ActiveSupport::TimeZone::MAPPING.values` or TZInfo identifiers |
| day_of_week | integer, null | 0–6, required when weekly |
| day_of_month | integer, null | 1–31, required when monthly; clamped at runtime |
| skip_when_empty | boolean, not null, default false | |
| creator_id | integer, not null | FR-022 authority for non-self recipients |
| created_at / updated_at | datetime | |

- Validation: when `tile_id` is set, the tile must belong to `dashboard_id`.
- A member-created subscription has exactly one `self` recipient, which is the creator. A manager-created subscription may have many recipients.
- Deleting a tile deletes its tile subscriptions (`dependent: :destroy`). Dashboard subscriptions skip tiles that are not `ok` and note them in the delivery.

## SubscriptionRecipient — `data_explorer_dashboard_subscription_recipients`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| subscription_id | bigint, not null | |
| user_id | integer, null | account recipient |
| email | string(500), null | email-only recipient, normalized lowercase |
| added_via | integer, not null | enum `self: 0, manager: 1, colleague: 2` |
| added_by_id | integer, null | user who added; null for colleague (anonymous) |
| format | integer, not null, default 2 | enum `table: 0, csv: 1, table_and_csv: 2` |
| time_override_minutes | integer, null | FR-025 |
| timezone_override | string, null | FR-025 |
| paused_at | datetime, null | |
| paused_reason | string, null | `recipient`, `bounced` |
| confirmed_at | datetime, null | always set at creation for account recipients |
| manage_key_nonce | string(32), not null | never changes (FR-023) |
| manage_key_digest | string(64), not null | **unique index** |
| next_delivery_at | datetime, null | UTC; index `(next_delivery_at) WHERE paused_at IS NULL AND confirmed_at IS NOT NULL` |
| last_delivered_at | datetime, null | |
| bounce_score | float, not null, default 0 | R-12 |
| created_at / updated_at | datetime | `created_at` feeds the per-group daily cap |

**Validation rules**

- Exactly one of `user_id` or `email` is present (DB `CHECK` constraint plus model validation).
- Indexes: **unique `(subscription_id, user_id) WHERE user_id IS NOT NULL`** and **unique `(subscription_id, email) WHERE email IS NOT NULL`**, so the same address is stored once (edge case).
- `user_id` must be a current group member at creation (FR-017). For `added_via: self`, it must equal the acting user (FR-016).
- Email recipients: count per subscription ≤ `data_explorer_dashboard_max_external_recipients`; new email recipients across the group in the last 24 h ≤ `data_explorer_dashboard_daily_external_recipient_cap`; `data_explorer_dashboards_allow_public_sharing` must be on.
- Only managers or admins may add `manager` recipients. `colleague` recipients can only be added through a manage-link action and are always email-only.

**State transitions (email-only)**

```text
added ──confirmation mail──▶ pending ──POST confirm──▶ active ──POST pause──▶ paused ──POST resume──▶ active
                                                 │                 bounce score ≥ threshold ──▶ paused(bounced)
                                                 └──POST unsubscribe / manager remove──▶ (row deleted)
```

Account recipients start as `active` (`confirmed_at = created_at`).

**Delivery eligibility** (checked at send time):

- Not paused and confirmed. The feature is on.
- Account: still a group member (or admin), `active`, not `suspended?`, not `staged`, and accepts PMs from the system user (`user_option.allow_private_messages` / `UserCommScreener`).
- Email: public sharing on, and the subscription creator is still a manager (FR-022, US3-4).
- Non-self recipients are skipped while the creator fails FR-013(c) (FR-022).

## ShareLink — `data_explorer_dashboard_share_links`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| tile_id | bigint, not null | index |
| key_nonce | string(32), not null | |
| key_digest | string(64), not null | **unique index** |
| creator_id | integer, not null | |
| expires_at | datetime, null | null = never; one of 7, 30 or 90 days from creation (FR-028) |
| revoked_at | datetime, null | |
| views_count | integer, not null, default 0 | FR-029 |
| last_viewed_at | datetime, null | |
| created_at / updated_at | datetime | |

- A link is usable when `revoked_at IS NULL ∧ (expires_at IS NULL ∨ expires_at > now) ∧ tile exists ∧ TileAuthority(tile) == ok ∧ public sharing on ∧ feature on`.
- The link creator **also** gates the link. US3-2 requires that every share link a manager created stops serving data when that manager loses the role. The full condition is therefore `… ∧ creator_id ∈ effective managers of the group (or admin)`. While that fails, the Sharing panel shows the link as "Needs a new owner" with **Take over**, which sets `creator_id` to the acting manager. The link keeps its key, so copies already pasted elsewhere work again (US3-3).
- Lifecycle: `dependent: :delete_all` from the tile. Revoked or expired links are deleted by the prune job after 30 days.

## DashboardDelivery — `data_explorer_dashboard_deliveries`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| recipient_id | bigint, not null | |
| scheduled_for | datetime, not null | **unique `(recipient_id, scheduled_for)`**, which gives at-most-once delivery |
| status | integer, not null | enum `pending: 0, sent: 1, skipped: 2, failed: 3` |
| reason | string, null | e.g. `empty`, `not_member`, `suspended`, `pms_disabled`, `public_sharing_off`, `creator_not_manager` |
| topic_id | integer, null | PM topic (FR-047) |
| email_log_id | bigint, null | (FR-047) |
| delivered_at | datetime, null | |
| created_at | datetime | |

Rows are pruned after 90 days.

## DashboardView — `data_explorer_dashboard_views`

| Column | Type | Notes |
|---|---|---|
| dashboard_id | bigint, not null | |
| user_id | integer, not null | |
| viewed_on | date, not null | |

The table has a **unique `(dashboard_id, user_id, viewed_on)`** index and is upserted on dashboard GET (SC-010). Rows are pruned after 180 days.

## Dashboard export file (not persisted)

The file is versioned JSON. See [contracts/dashboard-export-v1.schema.json](./contracts/dashboard-export-v1.schema.json). It holds `format_version`, `exported_at`, `source` (group name), `tiles[]` (`title`, `visualization`, `size`, `position`, `params`, `report_ref`) and `reports[]` (`ref`, `name`, `description`, `sql`, `param_info`). Each report is listed once and referenced by tiles.

## GroupHistory entries (existing core table, new `custom` action)

| Event (FR-046) | `subject` | `target_user_id` | `new_value` / `prev_value` |
|---|---|---|---|
| Tile created / edited / removed | `report_dashboard_tile_created` / `_updated` / `_removed` | — | tile title (+ report name) |
| Manager appointed / removed | `report_dashboard_manager_appointed` / `_removed` | user | — |
| Subscription created / edited / removed | `report_dashboard_subscription_created` / `_updated` / `_removed` | — | subscription title + schedule summary |
| External recipient added / removed | `report_dashboard_recipient_added` / `_removed` | — | masked email (`j***@example.com`) + `via manage link` when anonymous |
| Share link created / revoked | `report_dashboard_share_link_created` / `_revoked` | — | tile title + expiry (never the key) |
| Embedding on / off, key regenerated | `report_dashboard_embedding_enabled` / `_disabled` / `_key_regenerated` | — | tile title |
| Dashboard imported | `report_dashboard_imported` | — | tile count, created report count |
| Report access requested | `report_dashboard_access_requested` | — | report name |

`acting_user_id` is the acting user. For anonymous manage-link actions it is `Discourse.system_user.id`, with "via manage link" in `new_value`.

## Migrations (ordered)

1. `create_data_explorer_dashboards`
2. `create_data_explorer_report_managers`
3. `create_data_explorer_dashboard_tiles`
4. `create_data_explorer_dashboard_tile_results`
5. `create_data_explorer_dashboard_subscriptions`
6. `create_data_explorer_dashboard_subscription_recipients` (with the `CHECK (num_nonnulls(user_id, email) = 1)` constraint)
7. `create_data_explorer_dashboard_share_links`
8. `create_data_explorer_dashboard_deliveries`
9. `create_data_explorer_dashboard_views`

None of them alters an existing table, so none needs a post-migration. The core `GroupHistory` `custom: 6` change is an enum value only and needs no migration.
