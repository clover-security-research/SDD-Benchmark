# Phase 1 Data Model: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-24 | **Research**: [research.md](./research.md)

All new tables belong to the Data Explorer plugin and use its `data_explorer_` prefix. Models live in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/` in the `DiscourseDataExplorer` namespace.

Conventions (from `.skills/discourse-migration`, to be re-read before writing the migrations):

- Migrations are generated with `bin/rails g plugin_migration <Name> --plugin-name=discourse-data-explorer`, are reversible, and contain no application code.
- `bigint` primary keys; `created_at` / `updated_at` on every table.
- No database foreign keys; integrity is enforced in models, services and the reconciliation job.
- Enums are integer columns mapped with `enum` in the model.
- Columns are `NOT NULL` with defaults unless "nullable" is stated.

## Existing entities used unchanged

| Entity | Table | Used for |
|---|---|---|
| Report | `data_explorer_queries` (`DiscourseDataExplorer::Query`) | What a tile shows. Ids may be negative (built-in reports). `hidden` means deleted. |
| Sharing of a report with a group | `data_explorer_query_groups` (`QueryGroup`) | Tile audience; the grant that outside sharing is bound to. |
| Group, membership, ownership | `groups`, `group_users` (`owner`) | Roles. |
| Group activity log | `group_histories` | FR-055 (new action types, no schema change). |
| Embedding hosts | `embeddable_hosts` | FR-045. |
| Email log | `email_logs` | FR-056, bounces. |
| Report tags | `data_explorer_tags`, `data_explorer_query_tags` | The `imported` mark on reports created by import. |

## Entity overview

```text
Group 1───0..1 Dashboard 1───* Tile 1───0..1 TileResult
  │                │             │ ├───* ShareLink
  │                │             │ ├───0..1 TileEmbed
  │                │             │ └───* Subscription (tile target)
  │                │             └── Query  (or PendingReport while waiting for approval)
  │                ├───* Subscription (dashboard target) 1───* SubscriptionRecipient
  │                ├───* PendingReport
  │                └───* DashboardView
  └───* ReportManager (mark)
Subscription 1───* DeliveryFile
```

---

## Dashboard — `data_explorer_dashboards`

The single arrangement of tiles of one group. Created on the first management action; a group without a row has an empty dashboard.

| Column | Type | Notes |
|---|---|---|
| `group_id` | integer | Unique index. |
| `lock_version` | integer, default 0 | Rails optimistic locking. Sent to clients and required on every structural write. |

- Every create, update, delete, reorder of a tile and every import increments `lock_version` in the same transaction. A write carrying a stale value fails with 409 and the manager is asked to reload (edge case "two managers edit at once").
- Deleted with its group (`:group_destroyed` and reconciliation), together with everything below.

## Report manager mark — `data_explorer_report_managers`

| Column | Type | Notes |
|---|---|---|
| `group_id` | integer | |
| `user_id` | integer | |
| `granted_by_id` | integer | Owner or admin who set the mark. |

- Unique index `(group_id, user_id)`; index on `user_id`.
- Validation: the user must currently be a member of the group; owners need no mark and cannot be marked.
- A mark counts only while the membership exists (checked live) and is deleted when the member leaves.
- *Report manager of a group* = admin **or** `group_users.owner` **or** (mark **and** membership).

## Tile — `data_explorer_dashboard_tiles`

| Column | Type | Notes |
|---|---|---|
| `dashboard_id` | bigint | Index `(dashboard_id, position)`. |
| `query_id` | bigint, nullable | The report. Index. Null only while waiting for approval. |
| `pending_report_id` | bigint, nullable | Set instead of `query_id` for a tile waiting for admin approval. |
| `title` | string(120) | Required, 1–120 characters after stripping. |
| `visualization` | integer enum | `table: 0, number: 1, bar: 2, line: 3`. |
| `size` | integer enum | `one_by_one: 0, two_by_one: 1, two_by_two: 2`. |
| `position` | integer | Order on the dashboard; unique per dashboard after each write. |
| `params` | jsonb, default `{}` | Saved parameter values, keyed by parameter identifier, values as strings. |
| `created_by_id` | integer | |
| `updated_by_id` | integer | Who last set the report or parameters. |

- Check constraint: exactly one of `query_id`, `pending_report_id` is set.
- Validations on save and import: tile count ≤ `data_explorer_dashboard_max_tiles`; the acting manager can currently open the report and it is not hidden (FR-009); `Dashboards::TileParams.validate` passes (FR-011, FR-012).
- Changing `query_id` or `params` deletes the tile's stored result in the same transaction (the old result no longer describes the tile) and, when the tile has active outside sharing or subscriptions, requires the FR-039 confirmation. If the new report is not shared with the dashboard's group, the tile's share links and embed are deleted and tile subscriptions lose their outside recipients, as stated in the confirmation.
- Renaming, resizing and moving a tile do not touch its result, links or embed (FR-042).
- Deleting a tile deletes its result, share links, embed, tile subscriptions (with recipients) and delivery files.

**Derived, never stored**

| Property | Rule |
|---|---|
| Visible to a viewer | Viewer is an admin, or the query is not hidden and is shared with a group the viewer belongs to. Pending tiles are visible to report managers and admins only. |
| Shared with the dashboard's group | `QueryGroup(query_id, dashboard.group_id)` exists and the query is not hidden. |
| Narrower audience | Not shared with the dashboard's group; managers are shown which groups give access. |
| Outside-shareable | Shared with the dashboard's group, feature on, outside sharing on. |

**Display states (FR-019)**, derived from the tile and its result:

| State | Condition | Members see | Managers also see |
|---|---|---|---|
| `waiting_for_approval` | `pending_report_id` set | (tile not shown) | Notice |
| `waiting_for_first_refresh` | No result row, or no `refreshed_at` | Placeholder | Failure reason, if an attempt failed |
| `refreshed` | `refreshed_at` set, last attempt succeeded | Result and age | — |
| `refresh_failed` | `refreshed_at` set, last attempt failed or timed out | Last good result and its real age | Reason |
| `params_invalid` | Last attempt was `params_invalid` | Last good result and its real age, if any | Which parameter no longer fits |

## Stored tile result — `data_explorer_tile_results`

One row per tile, replaced on each successful refresh.

| Column | Type | Notes |
|---|---|---|
| `tile_id` | bigint | Unique index. |
| `columns` | jsonb, default `[]` | Column names in order. |
| `column_types` | jsonb, default `[]` | PostgreSQL type OIDs (needed to recognise JSON columns). |
| `rows` | jsonb, default `[]` | Array of arrays of strings or nulls, as returned by the run. |
| `result_count` | integer, default 0 | |
| `duration_ms` | integer, default 0 | |
| `refreshed_at` | datetime, nullable | Last successful refresh. The age shown everywhere. |
| `last_attempt_at` | datetime, nullable | Index; drives "oldest first". |
| `last_attempt_status` | integer enum | `ok: 0, failed: 1, timeout: 2, params_invalid: 3, too_large: 4`. |
| `last_error` | text, nullable | Formatted message; serialised to managers and admins only. |

- A failed attempt updates only the three `last_*` columns.
- No related-object data and no viewer identity is stored (research R7).
- Deleted when: the tile is deleted; its report or parameters change; the report is hidden, deleted, or un-shared from the dashboard's group; nobody but admins can open the report.

## Share link — `data_explorer_share_links`

| Column | Type | Notes |
|---|---|---|
| `tile_id` | bigint | Index. |
| `secret_key` | string(64) | Random; input to the address (research R11). Never serialised. |
| `token_digest` | string(64) | SHA-256 of the address token. Unique index. |
| `created_by_id` | integer | Shown on the Sharing panel. |
| `responsible_user_id` | integer | Creator, or the manager who last confirmed it. Index. |
| `query_group_id` | bigint | The `QueryGroup` row it was granted under. |
| `expires_at` | datetime, nullable | Null = never. Set from 7, 30 or 90 days (default 90) at creation; not editable. |
| `revoked_at` | datetime, nullable | |
| `revoked_by_id` | integer, nullable | |
| `suspended_at` | datetime, nullable | |
| `suspended_reason` | integer enum, nullable | `manager_departed: 0, report_access_removed: 1`. |
| `view_count` | integer, default 0 | Incremented atomically on each successful page view. |
| `last_viewed_at` | datetime, nullable | |

**State** (stored fields plus live checks; anything but `active` renders the generic page):

```text
            create
              │
              ▼
          ┌────────┐  expires_at passes   ┌─────────┐
          │ active │ ───────────────────▶ │ expired │   (final)
          └────────┘                      └─────────┘
            │   ▲  │ revoke (manager/admin)
            │   │  └────────────────────▶ revoked      (final)
 suspend    │   │ confirm / re-enable
 (manager   ▼   │ (current manager or admin; tile must be outside-shareable;
  departed,  ┌───────────┐   sets responsible_user_id and query_group_id)
  report     │ suspended │
  access     └───────────┘ ── remove ──▶ revoked
  removed)
```

Served only when all hold at request time: feature on; outside sharing on; `revoked_at` and `suspended_at` null; not expired; the tile's query is visible; `QueryGroup.exists?(id: query_group_id, query_id: tile.query_id, group_id: dashboard.group_id)`; the responsible user is currently a report manager of the group.

## Embed grant — `data_explorer_tile_embeds`

| Column | Type | Notes |
|---|---|---|
| `tile_id` | bigint | Unique index: at most one embed address per tile. |
| `secret_key` | string(64) | Replaced by "regenerate". |
| `token_digest` | string(64) | Unique index. |
| `enabled_by_id` | integer | |
| `responsible_user_id` | integer | Index. |
| `query_group_id` | bigint | As for share links. |
| `suspended_at` | datetime, nullable | |
| `suspended_reason` | integer enum, nullable | Same values as share links. |

- "Allow embedding" on = row created (requires at least one `EmbeddableHost`, the tile to be outside-shareable, and `acknowledged: true`). Off = row deleted. Regenerate = new `secret_key` and `token_digest`.
- Served under the same live checks as a share link, plus at least one embedding host.

## Subscription — `data_explorer_dashboard_subscriptions`

| Column | Type | Notes |
|---|---|---|
| `dashboard_id` | bigint | Index. |
| `tile_id` | bigint, nullable | Null = the whole dashboard. Index. |
| `name` | string(120), nullable | Optional label; defaults to the tile or dashboard title at display time. |
| `frequency` | integer enum | `daily: 0, weekdays: 1, weekly: 2, monthly: 3`. |
| `day_of_week` | integer, nullable | 0–6 (Sunday = 0); required for `weekly`. |
| `day_of_month` | integer, nullable | 1–31, default 1; required for `monthly`; clamped to the month's last day. |
| `time_of_day` | integer | Minutes after local midnight, 0–1439. |
| `timezone` | string | IANA name; must be known to `ActiveSupport::TimeZone`. Default: the creator's. |
| `skip_empty` | boolean, default false | |
| `allow_add_colleague` | boolean, default true | FR-030; managers can turn it off. |
| `created_by_id` | integer | |

- A member who is not a report manager may create a subscription only with themselves as its single recipient, for a tile they can see or for the dashboard, and may edit or delete only that one (FR-020, FR-021).
- Removed with its dashboard or tile; a subscription with no recipients left is deleted.

## Subscription recipient — `data_explorer_subscription_recipients`

| Column | Type | Notes |
|---|---|---|
| `subscription_id` | bigint | |
| `user_id` | integer, nullable | Forum account. |
| `email` | string, nullable | Outside address, stored lower-cased. |
| `format` | integer enum | `table: 0, csv: 1, table_and_csv: 2`. |
| `time_of_day` | integer, nullable | The recipient's own delivery time; null = the subscription's. |
| `paused` | boolean, default false | |
| `added_via` | integer enum | `self_service: 0, manager: 1, colleague: 2`. |
| `added_by_user_id` | integer, nullable | Manager or the member themselves. |
| `added_by_recipient_id` | bigint, nullable | The outside recipient who used "Add a colleague". |
| `responsible_user_id` | integer, nullable | Outside recipients only: the manager who vouches (for colleagues, the inviter's). Index. |
| `confirmed_at` | datetime, nullable | Set at creation except for colleagues, who confirm by email. |
| `confirmation_digest` | string(64), nullable | SHA-256 of the confirmation token; unique partial index. |
| `confirmation_sent_at` | datetime, nullable | Unconfirmed rows are deleted 7 days later. |
| `suspended_at` | datetime, nullable | FR-037. |
| `suspended_reason` | integer enum, nullable | `manager_departed: 0`. |
| `secret_key` | string(64) | Behind the manage link. |
| `token_digest` | string(64) | Unique index. |
| `next_delivery_at` | datetime, nullable | UTC. Partial index where not null. Null while paused, unconfirmed or suspended. |
| `last_delivered_at` | datetime, nullable | |
| `last_skip_reason` | string, nullable | Shown to managers (e.g. site email disabled). |

- Check constraint: exactly one of `user_id`, `email`.
- Unique indexes: `(subscription_id, user_id)` and `(subscription_id, email)`, each partial on its column being present.
- Validation rules:
  - `user_id` must be a current member of the dashboard's group.
  - An email that belongs to a current member is stored as that member (`user_id`), and does not count toward the limit.
  - An email must pass `Email.is_valid?`, must not be screened (`ScreenedEmail.should_block?`) and must satisfy the site's domain allow/block lists.
  - Outside recipients, confirmed or not, per subscription ≤ `data_explorer_subscription_max_external_recipients`.
  - Outside recipients are allowed only when every tile the subscription could deliver to them is outside-shareable: for a tile subscription the tile must be; for a dashboard subscription they simply receive only the outside-shareable tiles (FR-022, FR-024).
  - `added_via: colleague` rows never get "Add a colleague" (no chaining).
- Eligible for a delivery, checked when sending:
  - Member: not paused; user active, not suspended, not staged; still a member of the group.
  - Outside: not paused; confirmed; not suspended; outside sharing on; responsible user still a report manager.

**Outside recipient lifecycle**

```text
manager adds ─────────────────────────────▶ active ◀──── manager/admin confirms ────┐
colleague invited ─▶ unconfirmed ─ confirms ─▶ active                               │
                        │ 7 days                │ responsible manager departs       │
                        ▼                       ▼                                   │
                     (deleted)              suspended ──────────────────────────────┘
active / suspended ── unsubscribe, bounce, manager or admin removes ──▶ (deleted; slot freed)
```

## Delivery file — `data_explorer_delivery_files`

The CSV of one tile as delivered by personal message (research R17).

| Column | Type | Notes |
|---|---|---|
| `subscription_id` | bigint | Index. |
| `tile_id` | bigint | |
| `delivered_at` | datetime | Index (for expiry). |
| `filename` | string | `<tile-title-slug>-<date>.csv`. |
| `content` | binary | UTF-8 CSV with BOM, as `ResultFormatConverter` produces. |

- One row per tile per delivery run, shared by that run's member recipients.
- Download requires a signed-in user who is a recipient (`user_id`) of the subscription, still an active member of the group, and still allowed to see the tile. Otherwise 404.
- Deleted after 30 days, and with the subscription or tile.

## Pending imported report — `data_explorer_pending_reports`

| Column | Type | Notes |
|---|---|---|
| `dashboard_id` | bigint | Index. |
| `name` | string | 1–255 characters. |
| `description` | text, nullable | Up to 10 000 characters. |
| `sql` | text | Up to 100 000 characters (the limits the query tools already use). Stored, never executed. |
| `sql_digest` | string(64) | SHA-256 of `sql`; approval must quote it. |
| `source_site` | string, nullable | From the file; informational. |
| `imported_by_id` | integer | |
| `status` | integer enum | `pending: 0, approved: 1, rejected: 2`. Index. |
| `reviewed_by_id` | integer, nullable | |
| `reviewed_at` | datetime, nullable | |
| `query_id` | bigint, nullable | The report created on approval. |

```text
pending ── admin approves ──▶ approved   creates Query (owner: the admin, tag "imported") and QueryGroup for the
   │                                     dashboard's group; waiting tiles get query_id; refresh enqueued
   └───── admin rejects ───▶ rejected   waiting tiles deleted
```

- One pending row per distinct `(dashboard, name, sql_digest)`; several tiles may wait on it.
- A later import that replaces the dashboard deletes pending rows no tile refers to.
- Approved and rejected rows are kept as a record.

## Dashboard view — `data_explorer_dashboard_views`

| Column | Type | Notes |
|---|---|---|
| `dashboard_id` | bigint | |
| `user_id` | integer | |
| `viewed_on` | date | |

- Unique index `(dashboard_id, user_id, viewed_on)`; written with an upsert when a member loads the dashboard (SC-013). No `updated_at`.

---

## Dashboard export file (not stored)

Described normatively by [contracts/dashboard-export.schema.json](./contracts/dashboard-export.schema.json). It carries: format, version, source site, group name, export time, and an ordered list of tiles, each with title, visualization, size, saved parameters and its report (name always; description and SQL only when the report is shared with the dashboard's group). It never carries results, subscriptions, recipients, share links, embed addresses, ids or user names.

## Group activity log entries

Written with `Dashboards::ActivityLog.log` into `group_histories`, using action types registered through the new core extension point (research R15). `subject` is a short non-secret label; outside addresses are masked.

| Action | Actor | Target user | Subject |
|---|---|---|---|
| `report_manager_marked` / `report_manager_unmarked` | Owner or admin (system when the member left) | The member | — |
| `dashboard_tile_created` / `_edited` / `_removed` | Manager | — | Tile title |
| `dashboard_subscription_created` / `_removed` | Manager or member | — | Subscription name |
| `dashboard_recipient_added` | Manager, or system for a colleague | Member, if any | Masked address and route (`manager`, `self`, `colleague`) |
| `dashboard_recipient_confirmed` | System (the recipient has no account), or the confirming manager for a suspended recipient | — | Masked address |
| `dashboard_recipient_removed` | Manager, admin, or system (unsubscribe, bounce, left group) | Member, if any | Masked address and cause |
| `dashboard_share_link_created` / `_revoked` / `_suspended` / `_confirmed` | Manager, admin, or system for suspension | Departed manager, on suspension | Tile title and link id |
| `dashboard_embed_enabled` / `_disabled` / `_regenerated` (and `_suspended` / `_confirmed`) | Manager, admin, or system | Departed manager, on suspension | Tile title |
| `dashboard_exported` / `dashboard_imported` | Manager or admin | — | Tile count |
| `dashboard_report_approved` / `_rejected` | Admin | Importer | Report name |

## Site settings and constants

| Name | Kind | Default |
|---|---|---|
| `data_explorer_dashboards_enabled` | site setting (bool) | `false` |
| `data_explorer_dashboard_max_tiles` | site setting (integer 1–100) | `24` |
| `data_explorer_subscription_max_external_recipients` | site setting (integer 0–100) | `10` |
| `data_explorer_dashboard_outside_sharing_enabled` | site setting (bool) | `true` |
| `data_explorer_dashboard_refresh_capacity` | `GlobalSetting` | `200` tiles per cycle |
| Refresh interval | constant | 15 minutes |
| Rows per tile in a delivery | constant | 100 |
| Colleague invitation lifetime | constant | 7 days |
| Delivery file lifetime | constant | 30 days |
| Import file size | constant | 3 MB |
| Stored result size | constant | 5 MB |

## Requirement coverage

| Requirements | Where in the model |
|---|---|
| FR-001 – FR-006 | Settings; live role rules (ReportManager, guardian); PendingReport for FR-006 |
| FR-007 – FR-014 | Tile, TileResult, derived visibility |
| FR-015 – FR-019 | TileResult columns and display states |
| FR-020 – FR-032 | Subscription, SubscriptionRecipient, DeliveryFile |
| FR-033 – FR-039 | `query_group_id` / `responsible_user_id` / `suspended_*` on ShareLink, TileEmbed, SubscriptionRecipient |
| FR-040 – FR-043 | ShareLink |
| FR-044 – FR-049 | TileEmbed |
| FR-050 – FR-054 | Export file, PendingReport |
| FR-055 – FR-056 | Group activity log entries; EmailLog; personal messages |
| SC-013 | DashboardView |
