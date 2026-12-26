# Phase 1 Data Model: Report Dashboards

Tables are created with `bin/rails g plugin_migration … --plugin-name=discourse-data-explorer`. All keys are `bigint`; all tables have `created_at` and `updated_at` unless noted. Discourse does not use foreign key constraints, so every lookup tolerates missing parents. Reasons are in [research.md](research.md).

## Overview

```text
groups ─1:1─ dashboards ─1:n─ tiles ─1:1─ tile_results
   │              │             ├─1:n─ share_links
   │              │             └─n:1─ data_explorer_queries (or report_requests while waiting)
   │              ├─1:n─ subscriptions ─1:n─ recipients ─1:n─ deliveries
   │              └─1:n─ dashboard_views
   ├─1:n─ report_managers
   └─1:n─ report_requests
```

**Bindings.** Columns named `*_group_user_id` and `*_query_group_id` hold the id of the exact `group_users` or `data_explorer_query_groups` row that justified the record. If that row is gone, the record is dead for good, even if equivalent access is granted again. A null `*_group_user_id` means the person acted as an admin.

## `data_explorer_dashboards`

| Column | Type | Notes |
|---|---|---|
| group_id | bigint | not null, unique |
| layout_version | integer | default 0; increases on every add, remove, move or import |

Created on first write. A group with no row has an empty dashboard.

## `data_explorer_report_managers`

| Column | Type | Notes |
|---|---|---|
| group_id, user_id | bigint | unique together |
| group_user_id | bigint | binding: the role ends when the membership does |
| granted_by_id | bigint | |

`Access#report_manager?(user, group)` = admin, **or** current owner, **or** a row here whose `group_user_id` still exists. Only admins and owners may add or remove rows.

## `data_explorer_dashboard_tiles`

| Column | Type | Notes |
|---|---|---|
| dashboard_id | bigint | not null, indexed |
| query_id | bigint | null only while waiting for approval; immutable once set (FR-011); indexed |
| report_request_id | bigint | set while waiting |
| title | string(120) | not null |
| visualization | integer | enum `table`, `number`, `bar`, `line` |
| size | integer | enum `1x1`, `2x1`, `2x2` |
| position | integer | not null |
| params | jsonb | default `{}`; validated against the query |
| created_by_id | bigint | |
| refresh_attempted_at | datetime | any attempt |
| background_attempted_at | datetime | indexed; used for the 200-per-15-minutes budget |
| refresh_error_kind | integer | enum `timeout`, `database`, `invalid_params`, `too_large`; null after success |
| refresh_error_detail | string(500) | shown only to managers who can open the report |
| embed_enabled | boolean | default false |
| embed_enabled_by_id, embed_group_user_id, embed_query_group_id | bigint | who turned it on, and the bindings |
| embed_nonce, embed_token_digest | string(64) | digest unique; kept when turned off, replaced on reset |
| embed_ended_reason | integer | enum shared with links |

**Rules**: count per dashboard ≤ `data_explorer_dashboard_max_tiles`, checked with the dashboard row locked. The creator must be able to open the query when saving. No internal parameters.

**State** (computed, never stored):

| State | Condition, first match wins |
|---|---|
| `unavailable` | Viewer cannot open the report: nothing else is returned |
| `waiting_approval`, `supply_needed`, `declined` | From the report request |
| `viewer_dependent` | Query has an internal parameter |
| `needs_attention` | Saved values no longer fit |
| `waiting_refresh` | No result, or its digest is not current |
| `ready` | Result is current; `refresh_failed` flag if the last attempt failed |

`unavailable` applies to waiting tiles too: people who cannot manage the dashboard see only the placeholder.

## `data_explorer_tile_results`

| Column | Type | Notes |
|---|---|---|
| tile_id | bigint | not null, unique |
| definition_digest | string(64) | SHA-256 of SQL and canonical saved values |
| columns, column_types | jsonb | names; PostgreSQL type ids, needed to recognise JSON columns |
| rows | jsonb | raw values, no related objects |
| row_count | integer | |
| refreshed_at | datetime | only ever set by a successful run |

Deleted when the tile is removed, its values or query change, or the report is deleted.

## `data_explorer_tile_share_links`

| Column | Type | Notes |
|---|---|---|
| tile_id | bigint | indexed |
| token_digest | string(64) | unique; the token itself is not stored |
| created_by_id | bigint | |
| group_user_id, query_group_id | bigint | bindings of creator and report |
| expires_at | datetime | null = never |
| revoked_at, revoked_by_id, ended_reason | | |
| views_count | integer | default 0, incremented atomically |

**Usable** when not revoked, not expired, the tile exists, the query is not hidden, `query_group_id` exists, and the creator is still a report manager under the same binding.

`ended_reason` enum: `revoked`, `expired`, `tile_removed`, `report_withdrawn`, `creator_not_manager`, `left_group`, `removed_by_manager`, `unsubscribed`, `account_ended`.

## `data_explorer_dashboard_subscriptions`

| Column | Type | Notes |
|---|---|---|
| dashboard_id | bigint | indexed |
| tile_id | bigint | null = whole dashboard; indexed |
| kind | integer | enum `personal`, `team` |
| created_by_id, group_user_id | bigint | |
| frequency | integer | enum `daily`, `weekdays`, `weekly`, `monthly` |
| weekday | integer | 0–6, required for weekly |
| month_day | integer | 1–31, required for monthly, default 1 |
| delivery_minute | integer | 0–1439, local |
| timezone | string | valid IANA name |
| format | integer | enum `table`, `csv`, `table_csv` |
| skip_empty | boolean | default false |
| outside_paused_at | datetime | set when the creator stops being a manager (FR-047) |
| outside_confirmed_by_id, outside_group_user_id | bigint | the manager now answering for outside recipients |
| ended_at, ended_reason | | |

`personal` has exactly one recipient, the creator, and never an address. Outside recipients depend on the latest confirming manager, or on the creator if there was no confirmation. If that person stops being a manager, outside delivery pauses again.

## `data_explorer_subscription_recipients`

| Column | Type | Notes |
|---|---|---|
| subscription_id | bigint | indexed |
| user_id, group_user_id | bigint | set for members, and privately for addresses that belong to members |
| email | string(513) | normalized; null for people added by username |
| added_by_id | bigint | manager, or the member themselves |
| added_by_recipient_id | bigint | set for colleagues |
| format, delivery_minute, timezone | | null = use the subscription's |
| confirmed_at | datetime | set at once unless a colleague |
| invite_token_digest, invite_expires_at | | colleagues only; 7 days |
| manage_nonce, manage_token_digest | string(64) | digest unique |
| paused_at | datetime | by the recipient |
| next_delivery_at | datetime | indexed; null when paused, pending or ended |
| ended_at, ended_reason | | |

Unique among rows not ended: `(subscription_id, user_id)` where `email` is null, and `(subscription_id, email)`. Adding again after an end inserts a new row with a new nonce (FR-034).

**Limit**: rows with an `email`, not ended, invitation not lapsed ≤ `data_explorer_subscription_max_external_recipients`.

**May add a colleague**: team subscription, `added_by_recipient_id` null, confirmed, not ended, and outside delivery not paused.

| From | Event | To |
|---|---|---|
| (new, colleague) | invited | pending |
| pending | confirms on the page | active |
| pending | 7 days pass | ended |
| active ⇄ paused | recipient's choice | |
| active, paused | removed, unsubscribed, leaves group, account ended, report withdrawn | ended |

Ending a recipient through removal or loss of access also ends colleagues they added. Unsubscribing does not: managers still see and control those rows. `email` is cleared 30 days after a row ends.

## `data_explorer_dashboard_deliveries`

| Column | Type | Notes |
|---|---|---|
| subscription_id, recipient_id | bigint | |
| destination_key | string(64) | SHA-256 of `user:<id>` or `email:<address>` |
| occurrence_on | date | in the recipient's timezone |
| scheduled_for | datetime | |
| status | integer | enum `claimed`, `sending`, `sent`, `skipped`, `failed` |
| reason | string | why it was skipped or failed |
| sent_at | datetime | |
| post_id, email_log_id | bigint | |

Unique `(subscription_id, destination_key, occurrence_on)`. Kept for 90 days.

## `data_explorer_report_requests`

| Column | Type | Notes |
|---|---|---|
| group_id | bigint | indexed |
| kind | integer | enum `share_existing`, `create_imported` |
| query_id | bigint | for `share_existing`, and the outcome of `create_imported` |
| name, description, sql | | from the file; `sql` null if not included |
| definition_digest | string(64) | what an approval must quote |
| requested_by_id | bigint | |
| status | integer | enum `pending`, `approved`, `declined`; indexed |
| decided_by_id, decided_at | | |

Contents are immutable. At most one pending request per group and definition; several tiles can wait on it. `sql` is served to admins only.

## `data_explorer_dashboard_views`

`dashboard_id`, `user_id`, `viewed_on` (date); unique together; no `updated_at`.

## Changes to existing tables

`data_explorer_queries.definition_exportable` boolean, not null, default false (FR-051). Set by admins only.

## Lifecycle: what ends what

| Trigger | Share links | Embed | Recipients | Stored result |
|---|---|---|---|---|
| Report removed from the dashboard's group | revoked | off | On subscriptions to that tile: outside recipients end, and members who can no longer open it end. On dashboard subscriptions the tile is left out | kept only while someone can still open the report through another group |
| Report deleted | revoked | off | All on subscriptions to that tile end | deleted |
| Person leaves the group | those they created: revoked | off if they enabled it | theirs end, with colleagues; outside recipients that relied on them pause | – |
| Person stops being manager | those they created: revoked | off if they enabled it | outside recipients that relied on them pause | – |
| Tile removed or replaced | revoked | off | subscriptions to that tile end | deleted |
| Group destroyed | all | all | all | all |
| Account suspended | – | – | deliveries skipped while suspended | – |
| Account deleted or anonymized | as for leaving | as for leaving | end, addresses cleared | – |

A dashboard subscription follows the dashboard's current content (FR-025): if a report is shared with the group again, its tile is included again. Nothing in the table above revives.
