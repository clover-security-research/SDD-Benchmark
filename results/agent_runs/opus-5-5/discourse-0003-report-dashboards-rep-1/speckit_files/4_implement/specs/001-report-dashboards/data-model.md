# Data Model: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the `discourse-data-explorer` plugin and use the `data_explorer_` prefix. Ruby classes live in the `DiscourseDataExplorer::` namespace under `plugins/discourse-data-explorer/app/models/discourse_data_explorer/`. Migrations go in `plugins/discourse-data-explorer/db/migrate/`; follow the `discourse-migration` skill.

The plugin follows the core convention of no database foreign keys. Integrity comes from model validations, `dependent:` options and event-driven cleanup (see [Lifecycle and cleanup](#lifecycle-and-cleanup)). Every timestamp column is `timestamptz`, and every id column is `bigint` unless noted.

## Entity overview

```text
Group (core) 1───1 Dashboard 1───* Tile 1───1 TileResult
  │                               │  │
  │                               │  └──* ShareLink
  │                               └──* Subscription (scope = tile)
  ├──* ReportManager (user_id → User)
  └──* Subscription (scope = dashboard) 1───* SubscriptionRecipient
Query (existing, data_explorer_queries) 1───* Tile
Query 1───* QueryGroup (existing; sharing with the group)
ReviewableDashboardImportedReport (core reviewables table, plugin type) 1───* Tile (pending)
```

---

## ReportManager — `data_explorer_report_managers`

This table records report managers who were designated explicitly. Group owners are always report managers and never get a row (spec assumption).

| Column | Type | Null | Notes |
|---|---|---|---|
| id | bigint PK | no | |
| group_id | integer | no | → `groups.id` |
| user_id | integer | no | → `users.id` |
| designated_by_id | integer | no | The owner or admin who designated them. |
| created_at / updated_at | timestamptz | no | |

**Indexes**: unique `(group_id, user_id)`, plus an index on `user_id`.

**Validation and rules**:
- The user must be a current member of the group when designated (FR-004).
- Only admins and group owners can create or destroy rows. This is enforced by `Guardian#can_designate_report_managers?` in the service policy.
- Effective manager check (FR-003), with the current membership check run at query time:

  ```sql
  admin
    OR group_users.owner
    OR (EXISTS report_manager row AND EXISTS group_users row)
  ```
- The row is deleted on `:user_removed_from_group`. US8 AS3 holds even before cleanup, because the effective check joins `group_users`.

---

## Dashboard — `data_explorer_dashboards`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | bigint PK | no | |
| group_id | integer | no | Unique. One dashboard per group. |
| layout_version | integer | no, default 0 | Increments on each layout save. Used for "last save wins" (US1 AS7) and returned to clients. |
| created_at / updated_at | timestamptz | no | |

**Indexes**: unique `(group_id)`.

The dashboard row is created lazily, the first time a manager adds a tile or imports. Tile order is stored on the tiles (`position`), not as a JSON blob, so a share link survives layout changes (FR-029).

---

## Tile — `data_explorer_dashboard_tiles`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | bigint PK | no | Internal only. It never appears in public URLs. |
| dashboard_id | bigint | no | |
| query_id | bigint | yes | → `data_explorer_queries.id`. NULL while `pending_approval` or `rejected`. |
| title | string(120) | no | FR-005. |
| visualization | integer (enum) | no | `table: 0, number: 1, bar_chart: 2, line_chart: 3`. |
| size | integer (enum) | no | `one_by_one: 0, two_by_one: 1, two_by_two: 2` (1×1, 2×1, 2×2). |
| position | integer | no | 0-based order within the dashboard. |
| params | jsonb | no, default `{}` | Saved parameter values, keyed by parameter identifier. Values are strings, as `Parameter#cast_to_ruby` expects. |
| status | integer (enum) | no | See [Tile states](#tile-states). |
| refresh_user_id | integer | no | → `users.id`. The creator or last editor (FR-014, FR-016). |
| embed_enabled | boolean | no, default false | FR-031. |
| embed_key | string(32) | yes | A random URL-safe identifier, present while embedding is on or was on. It is regenerated on request (FR-033). |
| imported_report_reviewable_id | bigint | yes | → `reviewables.id` while the tile waits for admin approval. |
| pending_report_name | string | yes | Shows the report name on pending or rejected tiles. |
| last_manual_refresh_at | timestamptz | yes | For display. The rate limit itself is the `RateLimiter` described in [research.md#r7-rate-limits](./research.md#r7-rate-limits). |
| created_at / updated_at | timestamptz | no | |

**Indexes**:
- `(dashboard_id, position)`
- `(query_id)`
- unique `(embed_key)` where `embed_key IS NOT NULL`
- `(status)` partial, where `status = active`, for the refresh scheduler
- `(imported_report_reviewable_id)` where it is not NULL

**Validation rules**:
- The `title` is required and at most 120 characters (FR-005).
- `visualization` and `size` must be in their enums; this is also enforced on import (FR-040).
- The dashboard may hold at most `SiteSetting.data_explorer_dashboards_max_tiles` tiles. The count is checked in the create and import services under a row lock on the dashboard (FR-006).
- On save, `params` is validated by `Dashboards::TileParamsValidator`. For each `query.params` entry that is not internal, it calls `cast_to_ruby` and checks required values and allowed lists. Unknown keys are rejected. Errors are reported per identifier (FR-008, US1 AS3).
- The `query` must be in `Query.for_group(dashboard.group)` (that is, shared and not hidden), and must not declare internal parameters (FR-007, [R4](./research.md#r4-refresh-identity-and-reports-that-use-current_user_id)).
- When a manager edits a tile, `refresh_user_id` is set to that editor (FR-016), and `status` is recomputed (`needs_resave` and `params_invalid` become `active` if valid).

### Tile states

`status` is the stored state:

| Value | Meaning | Data shown to members |
|---|---|---|
| `active` (0) | Normal. | Latest result |
| `pending_approval` (1) | Created by a non-admin import; waiting for its reviewable (FR-039). | No data, plus the "Pending admin approval" message |
| `rejected` (2) | The admin rejected the imported report. | No data. Managers see "Rejected by an admin". |
| `needs_resave` (3) | The refresh user lost eligibility (D7). | Last result until the refresh stops; then "Needs a report manager to re-save" (managers), or the stale age (members) |
| `params_invalid` (4) | The report SQL changed and the saved params no longer validate. | Last result; managers see "Parameters need updating". |

`unavailable` is **derived** on every read, not stored. A tile is unavailable when `query_id` is NULL in the `active` state, when `query.hidden` is set, or when the query is not shared with the group. Every surface computes it at request or delivery time. G5 and SC-008 therefore hold immediately, with no background job between the admin's change and the next request.

State transitions:

```text
          create (manager, valid)              admin import / approve
  ┌──────────────► active ◄──────────────────────── pending_approval ──reject──► rejected
  │                 │  ▲                                  ▲
  │  refresh finds  │  │ manager edits & saves            │ non-admin import, report missing
  │  identity       │  │ (becomes refresh identity)       │
  │  ineligible     ▼  │                                  │
  │           needs_resave                              (import)
  │                 │  ▲
  │  refresh finds  │  │ manager edits & saves
  │  params invalid ▼  │
  │          params_invalid
  │
  └── delete (any state) → tile, result, share links and tile subscriptions removed
```

### Eligibility (`Dashboards::TileEligibility`)

A refresh and the public surfaces (share link, embed, email-only delivery) all require these conditions:

1. Dashboards are enabled.
2. `status == active`.
3. The tile is not derived-unavailable.
4. The refresh user exists, is active, is not suspended, is not staged, and is an admin or an effective report manager of the group.

Share links also require that the **link creator** is an admin or an effective report manager (FR-029). Member views of the dashboard need only conditions 1 and 3, plus membership or admin. They show the stored result even while the tile is in `needs_resave`, with the stale age (spec edge case).

---

## TileResult — `data_explorer_dashboard_tile_results`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | bigint PK | no | |
| tile_id | bigint | no | Unique. |
| columns | jsonb | no | Array of column names. |
| column_types | integer[] | no | PG type OIDs, one per column. `StoredResult#ftype` uses them ([R5](./research.md#r5-related-object-cards-on-stored-results-fr-009-d2)). |
| rows | jsonb | no | Array of row arrays holding string values, capped at `data_explorer_query_result_limit`. |
| row_count | integer | no | Number of rows stored. |
| truncated | boolean | no, default false | True if the report hit the row limit. |
| duration_ms | float | yes | |
| refreshed_at | timestamptz | yes | The time of the last *successful* refresh. NULL means "Waiting for first refresh" (US1 AS5). |
| last_attempted_at | timestamptz | yes | |
| last_error | text | yes | A sanitized message from `QueryErrorFormatter`, shown to managers only. |
| last_error_at | timestamptz | yes | |
| created_at / updated_at | timestamptz | no | |

**Indexes**: unique `(tile_id)`, plus `(refreshed_at)`, which the scheduler uses for oldest-first ordering.

**Rules**:
- A successful refresh overwrites `columns`, `column_types`, `rows`, `row_count`, `truncated`, `duration_ms` and `refreshed_at`, and clears `last_error`.
- A failed refresh (error or timeout) sets only `last_error`, `last_error_at` and `last_attempted_at`. The last good result keeps its original `refreshed_at` (spec edge case).
- Every surface shows only the first 100 rows, with "Showing 100 of N rows". CSV downloads and attachments use all stored rows.

---

## ShareLink — `data_explorer_dashboard_share_links`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | bigint PK | no | Internal only. |
| tile_id | bigint | no | |
| created_by_id | integer | no | → `users.id`. Re-checked on every view (FR-029, D7). |
| nonce | string(64) | no | Random. The token is derived as `HMAC(secret_key_base, "share:#{id}:#{nonce}")` ([R6](./research.md#r6-unguessable-secrets-fr-022-fr-030-fr-033-sc-009)). |
| token_digest | string(64) | no | SHA-256 hex digest of the token. Unique. |
| expires_at | timestamptz | yes | NULL means **Never**. Otherwise 7, 30 or 90 days after creation. |
| revoked_at | timestamptz | yes | |
| revoked_by_id | integer | yes | |
| views_count | integer | no, default 0 | Incremented with `update_counters` on each successful view (FR-028). |
| last_viewed_at | timestamptz | yes | |
| created_at / updated_at | timestamptz | no | |

**Indexes**: unique `(token_digest)` and `(tile_id)`.

**Rules**:
- The expiry is one of `7`, `30`, `90` (days) or `never`, with a default of 90 (FR-027).
- A link is *serving* only when all of these hold: it is not revoked, it has not expired, its tile exists, `TileEligibility.public?(tile)` is true, and its creator is still an admin or an effective manager. Otherwise the visitor gets the generic "no longer available" page (FR-029, FR-030).
- The Sharing panel lists links where `revoked_at IS NULL AND (expires_at IS NULL OR expires_at > now)`.

---

## Subscription — `data_explorer_dashboard_subscriptions`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | bigint PK | no | Internal only. |
| dashboard_id | bigint | no | |
| tile_id | bigint | yes | NULL means the subscription covers the whole dashboard. |
| kind | integer (enum) | no | `self: 0` (member subscribes themselves), `team: 1` (created by a manager or admin). |
| owner_id | integer | no | → `users.id`. The creator. A manager or admin can take a team subscription over (US4 AS9). |
| name | string(200) | no | Defaults to the tile or dashboard title. Shown on the manage page. |
| frequency | integer (enum) | no | `daily: 0, weekdays: 1, weekly: 2, monthly: 3`. |
| time_of_day | integer | no | Minutes after midnight, 0–1439. |
| day_of_week | integer | yes | 0–6 (Sunday = 0). Required for `weekly`. Default 1 (Monday). |
| timezone | string(64) | no | IANA name. Must be valid for `ActiveSupport::TimeZone[...]`. |
| skip_when_empty | boolean | no, default false | |
| allow_colleague_additions | boolean | no | Defaults to true for `team` and is always false for `self` (FR-024, D4). |
| created_at / updated_at | timestamptz | no | |

**Indexes**: `(dashboard_id)`, `(tile_id)` and `(owner_id)`.

**Rules**:
- A `self` subscription has exactly one recipient, the owner, as an account recipient. It cannot have email-only recipients (US3 AS6).
- A `team` subscription can be created only by an effective manager or admin. Its email-only recipients must not exceed `SiteSetting.data_explorer_dashboards_max_outside_recipients`, and colleague additions count toward that limit (FR-018, FR-024).
- When a tile subscription's tile is deleted, the subscription is destroyed and its recipients go with it (spec edge case).
- At delivery (FR-021), `team` deliveries to email-only recipients require `owner` to be an admin or an effective manager. If that check fails, those recipients are skipped silently. Their `next_delivery_at` still advances, and managers see "Needs a new owner".

---

## SubscriptionRecipient — `data_explorer_dashboard_subscription_recipients`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | bigint PK | no | Internal only. |
| subscription_id | bigint | no | |
| user_id | integer | yes | Set for account recipients. |
| email | string(513) | yes | Set for email-only recipients and stored normalized in lowercase. |
| added_via | integer (enum) | no | `self: 0, manager: 1, colleague: 2` (FR-024). |
| added_by_id | integer | yes | The manager who added the recipient. For `colleague`, NULL; the inviting recipient is held in `invited_by_recipient_id`. |
| invited_by_recipient_id | bigint | yes | For `colleague` additions. |
| format | integer (enum) | no | `table: 0, csv: 1, table_and_csv: 2`. |
| time_of_day | integer | yes | Personal override (D8, FR-025). NULL means the subscription's time is used. |
| paused | boolean | no, default false | |
| paused_reason | integer (enum) | yes | `recipient: 0, bounced: 1`. |
| bounce_score | float | no, default 0 | Email-only recipients only ([R11](./research.md#r11-delivery-channels-email-logging-and-bounces-fr-019-fr-026-bounce-edge-case)). |
| nonce | string(64) | no | The manage token is derived as `HMAC(secret_key_base, "manage:#{id}:#{nonce}")`. |
| token_digest | string(64) | no | Unique. Used for lookup. |
| next_delivery_at | timestamptz | yes | UTC. NULL while paused. |
| last_delivered_at | timestamptz | yes | |
| created_at / updated_at | timestamptz | no | |

**Indexes**:
- unique `(token_digest)`
- `(next_delivery_at)` where `paused = false`, for the delivery scheduler
- unique `(subscription_id, user_id)` where `user_id IS NOT NULL`
- unique `(subscription_id, email)` where `email IS NOT NULL`

**Validation rules**:
- Exactly one of `user_id` or `email` is set.
- `email` must pass `EmailValidator` and must not duplicate another recipient on the same subscription. An address that matches an existing account is accepted as email-only. The response never reveals whether such an account exists (spec edge case).
- Account recipients must be members of the group or admins when they are added, and again at every delivery (FR-021).
- On unsubscribe, the row is destroyed. After that, the manage token resolves to nothing, and the page shows "You are unsubscribed" (spec edge case; see [contracts/http-api.md](./contracts/http-api.md#manage-pages)).
- Recipients never see each other's addresses. The manage page serializer exposes only the viewing recipient's own fields (FR-023).

Recipient state:

```text
 active ──pause (manage page)──► paused(recipient) ──resume──► active
   │  ──bounce score ≥ threshold──► paused(bounced) ──resume (manager or recipient)──► active (score reset)
   └──unsubscribe / manager removes──► (deleted)
```

---

## ReviewableDashboardImportedReport (core `reviewables` table, plugin type)

| Field | Where | Notes |
|---|---|---|
| type | `reviewables.type` | `DiscourseDataExplorer::ReviewableDashboardImportedReport` |
| created_by_id | `reviewables` | The importing manager. |
| target | none | The reviewable has no target record; it stores a payload instead. |
| reviewable_by_moderator | `reviewables` | Always `false`, so only admins see it. |
| payload | jsonb | `{ group_id, name, description, sql, source_site, tile_ids: [...] }` |

**Actions**:
- `approve_imported_report`: the `CreateQuery` service runs as the approving admin, with `tags: ["imported-dashboard"]` and `group_ids: [group_id]`. All waiting tiles get `query_id` set, become `active` with `refresh_user_id` set to the admin, and are queued for refresh.
- `reject_imported_report`: the waiting tiles move to `rejected`.

Both actions write a group history entry (FR-042).

---

## Non-persistent structures

- **`Dashboards::StoredResult`**: wraps a `TileResult` and responds to `fields`, `ftype(i)`, `column_values(i)`, `values`, `ntuples` and `each`. This lets the existing `DataExplorer.add_extra_data` and `ResultToMarkdown` run on stored data ([R5](./research.md#r5-related-object-cards-on-stored-results-fr-009-d2)).
- **Dashboard export file**: versioned JSON. The format is described in [contracts/dcdashboard-file.md](./contracts/dcdashboard-file.md).
- **Import plan**: the result of `Dashboards::ImportDashboard` running in preview mode. It lists each tile and its resolution: `attach` (with the query id), `pending_approval`, `admin_create`, or `error` (with a message).

---

## GroupHistory actions

These are registered with the new core plugin API `register_group_history_action` ([R12](./research.md#r12-group-activity-log-entries-fr-042)). Plugin ids start at 1000.

| Action | Id | subject | prev_value / new_value |
|---|---|---|---|
| `data_explorer_report_manager_added` | 1001 | none | target_user = the designated user |
| `data_explorer_report_manager_removed` | 1002 | none | target_user |
| `data_explorer_tile_created` | 1003 | tile title | new_value = report name |
| `data_explorer_tile_edited` | 1004 | tile title | prev_value and new_value hold a summary of the changed fields |
| `data_explorer_tile_removed` | 1005 | tile title | none |
| `data_explorer_subscription_created` | 1006 | subscription name | new_value = `self` or `team` |
| `data_explorer_subscription_removed` | 1007 | subscription name | none |
| `data_explorer_recipient_added_by_colleague` | 1008 | `manage_link` | new_value = masked address |
| `data_explorer_share_link_created` | 1009 | tile title | new_value = expiry |
| `data_explorer_share_link_revoked` | 1010 | tile title | none |
| `data_explorer_embedding_enabled` | 1011 | tile title | none |
| `data_explorer_embedding_disabled` | 1012 | tile title | none |
| `data_explorer_embed_key_regenerated` | 1013 | tile title | none |
| `data_explorer_dashboard_imported` | 1014 | file name | new_value = a summary such as "N attached, M pending" |
| `data_explorer_imported_report_approved` | 1015 | report name | none |
| `data_explorer_imported_report_rejected` | 1016 | report name | none |

Actions taken through a manage link use `acting_user = Discourse.system_user` and `subject = "manage_link"`.

---

## Lifecycle and cleanup

| Trigger | Effect |
|---|---|
| Tile destroyed | `dependent: :destroy` removes its result, share links and tile-scoped subscriptions (with their recipients). Dashboard subscriptions simply leave out the tile. |
| `:user_removed_from_group` | The `ReportManager` row is deleted. Account recipients stay but are skipped at delivery. Tiles and links whose refresh user or creator lost access stop serving immediately through the eligibility checks. |
| `:group_destroyed` | `Jobs::DataExplorer::PurgeGroupDashboard` deletes the dashboard, tiles, results, share links, subscriptions, recipients and manager rows (spec edge case). |
| Admin unshares a report or hides it (`QueryGroup` removed, `hidden` set) | No write is needed. Tiles become derived-unavailable on the next read (G5, SC-008). |
| `DeleteHiddenQueries` job hard-deletes a query | Tiles keep a dangling `query_id`, which reads as unavailable. Managers remove them. |
| `data_explorer_dashboards_enabled` turned off | Every controller and job checks the setting and stops. Data is kept (spec edge case). |
