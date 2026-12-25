# Data Model: Report Dashboards

All tables are plugin tables in `plugins/discourse-data-explorer/db/migrate`, namespaced
`data_explorer_dashboard_*`, models in `DiscourseDataExplorer::`. Timestamps on all. Foreign keys to core
tables are plain integer columns with indexes; deletions are handled with `dependent:` and event handlers
rather than DB-level FKs to core (plugin convention). Follow the `discourse-migration` skill.

## Dashboard (`data_explorer_dashboards`)
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| group_id | integer, unique, not null | one per group; destroyed with group |
Relationships: has_many tiles (ordered by `position`), has_many report_managers (via group).
Rules: created lazily; hidden from members while the group has no shared report (tiles are kept).

## Report manager (`data_explorer_dashboard_report_managers`)
| Field | Type | Notes |
|---|---|---|
| group_id, user_id | integer, unique pair | |
| granted_by_id | integer | group owner/admin who marked them |
Rules: only owners/admins may create/destroy. Effective manager also requires current membership and active
user. Owners are implicit.

## Tile (`data_explorer_dashboard_tiles`)
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | internal only; never in public addresses |
| public_id | string(22), unique, not null | random 128-bit, embed address |
| dashboard_id | bigint, index | |
| query_id | bigint, index | report; deleting the report destroys the tile |
| params | jsonb, default {} | saved parameter values |
| visualization | string | `table`/`number`/`bar`/`line` |
| title | string(120) | |
| size | string | `1x1`/`2x1`/`2x2` |
| position | integer | order |
| refreshing_user_id | integer | creator; editing sets editor |
| allow_embedding | boolean, default false | |
| embedding_enabled_by_id | integer, null | |
| status | string | `preparing`/`ok`/`needs_attention` |
| attention_reason | string, null | `access_lost`/`invalid_params`/`report_changed` |
| last_error | text, null | managers only |
| last_manual_refresh_at | datetime, null | |
| lock_version | integer | optimistic locking |
Validation: title ≤120; size/visualization enums; tile count ≤ `data_explorer_dashboard_max_tiles` (checked in
a lock on the dashboard row); params validated via `Query#cast_params` with the failing parameter named;
query must be shared with the group.
Transitions: `preparing → ok` (first success); `ok → needs_attention` (access lost / params invalid);
`needs_attention → ok` only after a current manager re-saves (re-validation passes) and a refresh succeeds;
refresh failure keeps `ok` and sets `last_error`.

## Tile result (`data_explorer_dashboard_tile_results`)
| Field | Type | Notes |
|---|---|---|
| tile_id | bigint, unique | one per tile, replaced on refresh |
| columns | jsonb | names |
| column_types | jsonb | PG OIDs |
| rows | jsonb | capped, see research R4 |
| row_count | integer | |
| truncated | boolean | |
| duration_ms | integer | |
| refreshed_at | datetime, index | drives dispatcher ordering |

## Subscription (`data_explorer_dashboard_subscriptions`)
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | internal only |
| dashboard_id | bigint, index | |
| tile_id | bigint, null | null = whole dashboard; tile deletion destroys it |
| created_by_id | integer | |
| created_by_manager | boolean | manager-created enables colleagues and email-only |
| skip_when_empty | boolean | |
| frequency | string | `daily`/`weekday`/`weekly`/`monthly` |
| day_of_week, day_of_month | smallint, null | for weekly/monthly |

## Subscription recipient (`data_explorer_dashboard_subscription_recipients`)
| Field | Type | Notes |
|---|---|---|
| subscription_id | bigint, index | |
| user_id | integer, null | account holder |
| email | string, null | email-only; lower-cased; check: exactly one of user_id/email |
| format | string | `table`/`csv`/`table_csv` |
| time_of_day | time | |
| timezone | string | IANA |
| paused | boolean | |
| manage_secret | string, unique | random 256-bit, stable |
| added_via | string | `self`/`manager`/`colleague` |
| added_by_recipient_id | bigint, null | for colleagues |
| next_due_at | datetime, index | UTC; dispatcher key |
| last_delivered_at | datetime, null | |
| suppressed_at | datetime, null | bounce/complaint |
Rules: unique `(subscription_id, user_id)` and `(subscription_id, lower(email))`; email-only count ≤
`data_explorer_dashboard_max_email_recipients`, enforced server-side in a locked transaction (colleagues
count); an email that matches an account becomes `user_id`.

## Share link (`data_explorer_dashboard_share_links`)
| Field | Type | Notes |
|---|---|---|
| tile_id | bigint, index | |
| created_by_id | integer | |
| secret_digest | string, unique | SHA-256 of the secret |
| secret_hint | string(4) | |
| expires_at | datetime, null | null = Never |
| revoked_at | datetime, null | |
| view_count | integer, default 0 | |

## Export file (not stored)
Format version 1; schema in [contracts/dashboard-export.schema.json](./contracts/dashboard-export.schema.json).

## Cascades
- Group deleted → dashboard, tiles, results, subscriptions, recipients, links, managers.
- Report deleted → its tiles and all dependents.
- Tile replaced by import or deleted → results, links, subscriptions of that tile (FR-029).
- User deleted → managers rows; their links/subscriptions/recipient entries revoked; tiles they refresh as
  become `needs_attention`.
