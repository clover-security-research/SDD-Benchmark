# Data Model: Report Dashboards

**Plan**: [plan.md](./plan.md) | **Decisions**: [research.md](./research.md)

## Conventions

- Models live in `DiscourseDataExplorer`. All tables are new, except where noted.
- Ids are `bigint`. All tables have `created_at` and `updated_at` unless noted.
- No foreign keys, per `.skills/discourse-migration`. Clean-up is described [below](#clean-up).
- "Report" in the spec is `Query` (`data_explorer_queries`) in code. `query_id` can be negative for built-in reports, which may have no row, so always load through `Query.find` or the shared loader.
- 🔒 marks a secret. Never serialize or log it, and add it to `DataExplorer.sensitive_column_names`.

```text
Group ─1:1─ GroupDashboard ─1:n─ DashboardTile ─1:1─ TileResult
  │               │                   ├─1:n─ TileShareLink
  │               │                   ├─1:1─ TileEmbed
  │               │                   └─n:1─ Query  or  PendingQuery
  │               ├─1:n─ DashboardSubscription ─1:n─ SubscriptionRecipient ─1:n─ SubscriptionDelivery
  │               ├─1:n─ DashboardImport ─1:n─ PendingQuery
  │               └─1:n─ DashboardVisit
  └─ group_users ─1:1─ GroupReportManager
```

## Dashboards and tiles

### GroupDashboard: `data_explorer_group_dashboards`

| Column | Type | Rules |
|---|---|---|
| group_id | integer | not null, unique |
| version | integer | not null, default 0; +1 on every tile or layout change |

Created on the first change. Reading a group without one gives an empty dashboard.

### GroupReportManager: `data_explorer_group_managers`

| Column | Type | Rules |
|---|---|---|
| group_id | integer | not null, index |
| group_user_id | integer | not null, unique; the `group_users` row |
| appointed_by_id | integer | not null |

Counts only while `group_users` has a row with that id and group. Owners are managers without a row here.

### DashboardTile: `data_explorer_dashboard_tiles`

| Column | Type | Rules |
|---|---|---|
| dashboard_id | bigint | not null, index |
| query_id | bigint | null only when `pending_query_id` is set; index |
| pending_query_id | bigint | null unless waiting or rejected; index |
| owner_id | integer | not null; creator, or whoever last took it over |
| params | jsonb | not null, default `{}`; declared, non-internal parameters only |
| visualization | integer | enum: table 0, number 1, bar 2, line 3 |
| title | string(120) | not null, 1 to 120 characters |
| size | integer | enum: 1×1 0, 2×1 1, 2×2 2 |
| position | integer | not null; index with `dashboard_id` |
| config_revision | integer | not null, default 1; +1 when the report or params change |

**Rules**

- A new tile needs room under `data_explorer_dashboard_max_tiles`, checked under the dashboard lock. Existing tiles stay if the limit is lowered.
- Saving needs a manager who can open the report, and a report with no internal parameters.
- Each value must pass `Parameter#cast_to_ruby`. Unknown names are rejected. Errors name the parameter. `user_list` and `group_list` raise `NoMethodError` for unknown names today; treat that as a validation error.
- Saving a borrowed tile sets `owner_id` to the person saving (take over). Moving or removing it does not.

**State is computed, not stored**

| State | When |
|---|---|
| waiting | `pending_query_id` set, pending report undecided |
| rejected | pending report rejected |
| unavailable | report deleted, hidden, or viewer-dependent |
| needs attention | borrowed and its owner lost access; or last refresh failed; or saved values no longer fit |
| preparing | active, no result for the current `config_revision` |
| active | otherwise |

### TileResult: `data_explorer_tile_results`

| Column | Type | Rules |
|---|---|---|
| tile_id | bigint | not null, unique |
| config_revision | integer | null until the first success; the revision `payload` was computed for |
| payload | json | `{columns, column_types, rows}`; null until the first success |
| row_count | integer | not null, default 0 |
| truncated | boolean | not null, default false |
| refreshed_at | datetime | last **success** |
| attempted_at | datetime | last attempt; index, used for refresh order |
| error_code | string | null when the last attempt succeeded; one of `timeout`, `invalid_params`, `sql_error`, `too_large` |
| error_message | text | shown to managers only |

`json`, not `jsonb`, keeps values exactly as returned. NaN and infinity are stored as strings. A failed attempt updates only `attempted_at` and the error columns.

## Outside access

### TileShareLink: `data_explorer_tile_share_links`

| Column | Type | Rules |
|---|---|---|
| tile_id | bigint | not null, index |
| token_digest | string(64) | not null, unique; SHA-256 of the secret |
| created_by_id | integer | not null; the responsible manager |
| expires_at | datetime | null means never; set from 7, 30 or 90 days |
| revoked_at | datetime | null while usable |
| revoked_by_id | integer | |
| views_count | integer | not null, default 0; page views only, increased atomically |

Computed state: `revoked`, `expired`, `stopped` (responsible person is no longer a manager, or the report is not a group report), or `active`. Only `stopped` can become active again.

### TileEmbed: `data_explorer_tile_embeds`

| Column | Type | Rules |
|---|---|---|
| tile_id | bigint | not null, unique |
| token 🔒 | string(64) | not null, unique |
| enabled_by_id | integer | not null; the responsible manager |

Turning embedding off deletes the row. Reset and take over replace `token` and `enabled_by_id`, so old addresses never work again.

## Subscriptions

### DashboardSubscription: `data_explorer_dashboard_subscriptions`

| Column | Type | Rules |
|---|---|---|
| dashboard_id | bigint | not null, index |
| tile_id | bigint | null means the whole dashboard; index |
| kind | integer | enum: personal 0, team 1 |
| created_by_id | integer | not null |
| responsible_user_id | integer | not null; changes on take over |
| frequency | integer | enum: daily 0, weekdays 1, weekly 2, monthly 3 |
| day_of_week | integer | 0 to 6; required for weekly, otherwise null |
| local_time | string(5) | not null, `HH:MM` |
| timezone | string | not null, a valid zone name |
| format | integer | enum: table 0, csv 1, table_csv 2 |
| skip_empty | boolean | not null, default false |

A personal subscription has exactly one recipient: its creator.

### SubscriptionRecipient: `data_explorer_subscription_recipients`

| Column | Type | Rules |
|---|---|---|
| subscription_id | bigint | not null |
| user_id | integer | set for members; exactly one of `user_id` and `email` |
| email | string | stored lower case |
| token 🔒 | string(64) | not null, unique; replaced when a removed or stopped entry is added again |
| added_by_user_id | integer | the manager, when a manager added them |
| added_by_recipient_id | bigint | the recipient, when a colleague added them; index |
| format, local_time, timezone | | null means use the subscription's value |
| next_delivery_at | datetime | null when not deliverable; partial index where not null |
| last_scheduled_on | date | local date of the last claimed slot |
| linked_user_id | integer | email entries: matching account; index |
| linked_group_user_id | integer | email entries: that account's membership row |
| paused_at, unsubscribed_at, removed_at, stopped_at | datetime | see below |

Unique indexes: `(subscription_id, user_id)` where `user_id` is not null, and `(subscription_id, email)` where `email` is not null.

**State**

```text
active ⇄ paused                  by the recipient
active/paused → unsubscribed     by the recipient;      only a manager can add again
active/paused → removed          by a manager;          link stops; only a manager can add again
active/paused → stopped          FR-021, email entries;  only a manager can add again
```

- Rows are kept after they end, so a colleague cannot add an address back.
- Leaving the group stops *member* recipients through the live access check, without a stored state.
- The limit counts active and paused email entries, under a lock on the subscription.
- A colleague may be added only when all of these hold: team subscription; live responsible manager; `added_by_recipient_id` is null for the person adding; the address has no ended entry in **any** subscription of this group.
- Addresses must pass `EmailAddressValidator` and not be blocked by `ScreenedEmail`.

### SubscriptionDelivery: `data_explorer_subscription_deliveries`

| Column | Type | Rules |
|---|---|---|
| recipient_id | bigint | not null |
| scheduled_on | date | not null, recipient's local date; unique with `recipient_id` |
| scheduled_at | datetime | not null |
| status | integer | enum below; index with `updated_at` |
| skip_reason | string | `empty`, `no_access`, `feature_off`, `emails_disabled` |
| post_id | bigint | for PMs |
| attempts | integer | not null, default 0; how often an email was tried, to stop after three |

```text
pending → sent | skipped                       PM: saved together with the post
pending → sending → sent | unconfirmed         email: "sending" is committed first
sending → pending                              only if no connection was made; at most 3 times
```

`pending` rows older than 10 minutes are enqueued again. `sending` rows older than 30 minutes become `unconfirmed` and are not resent.

## Import

### DashboardImport: `data_explorer_dashboard_imports`

| Column | Type | Rules |
|---|---|---|
| dashboard_id | bigint | not null, index |
| imported_by_id | integer | not null |
| filename | string | shown to admins |

### PendingQuery: `data_explorer_pending_queries`

| Column | Type | Rules |
|---|---|---|
| import_id | bigint | not null, index |
| name, description, sql | text | from the file; never changed after creation |
| content_digest | string(64) | SHA-256 over name, description, SQL and group id |
| status | integer | enum: waiting 0, approved 1, rejected 2, withdrawn 3; index |
| decided_by_id, decided_at | | set on decision |
| query_id | bigint | the report created or reused on approval |

`waiting → approved` runs in one transaction with a row lock: check the digest, reuse a visible report with the same name and SQL or create one, share it with the group, then point the tiles at it and clear `pending_query_id`. A waiting report whose last tile is removed becomes `withdrawn`.

This is a separate table, not a flag on `data_explorer_queries`, so existing code that lists or runs queries cannot reach unapproved SQL (SC-009).

## Usage

### DashboardVisit: `data_explorer_dashboard_visits`

`dashboard_id`, `user_id`, `visited_on` (date), all not null, unique together. No timestamps. Written with `ON CONFLICT DO NOTHING`.

## Clean-up

| Trigger | Effect |
|---|---|
| Tile removed or replaced by import | delete its result, share links, embed and tile subscriptions |
| Tile switched to another report | bump `config_revision`, revoke share links, delete embed |
| Report deleted (`DestroyQuery`, `QueryDestroyer`) | delete results of its tiles; the tiles stay as unavailable |
| Group deleted (`:group_destroyed`) | delete the dashboard and everything under it |
| Users merged (`:merging_users`) | move user references; drop recipients that would be duplicates |
| Daily job | delete orphans, deliveries older than 90 days, visits older than 400 days |

Access checks never depend on clean-up having run.

## Changes to existing data structures

| Where | Change |
|---|---|
| `GroupHistory.actions` (core) | also includes registered plugin actions |
| `QueryDetailsSerializer` | `outside_access_groups`, admins only (FR-046) |
| `group_show` serializer | `can_manage_report_dashboard` |
| `DataExplorer.sensitive_column_names` | the 🔒 columns and `subscription_recipients.email` |
| `db/structure.sql` | regenerate with `bin/rake db:dump_structure` |

`Query` is a JavaScript `RestModel` with no `Fields` interface, and the existing plugin attribute on `Group` is not typed either, so no model types change.
