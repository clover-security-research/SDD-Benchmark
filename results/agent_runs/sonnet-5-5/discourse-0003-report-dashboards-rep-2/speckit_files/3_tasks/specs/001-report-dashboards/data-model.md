# Data Model: Report Dashboards

All tables are plugin-owned, prefixed `data_explorer_`, models under `DiscourseDataExplorer::`.
A **Dashboard** has no table: it is the ordered set of tiles for a `group_id` (research R1).

## DashboardTile (`data_explorer_dashboard_tiles`)
| Field | Type | Rules |
|---|---|---|
| id | bigint PK | |
| group_id | integer, not null, indexed | dashboard owner group |
| query_id | bigint, not null, indexed | the report; tile marked unavailable if hidden/unshared |
| title | string(120), not null | max 120 chars (FR-002) |
| visualization | string enum: `table number bar line` | |
| size | string enum: `1x1 2x1 2x2` | |
| params | jsonb, default `{}` | validated against `Query#params` on save (type, required, allowed values) |
| position | integer, not null | unique with group_id; layout order |
| allow_embedding | boolean, default false | |
| embedding_confirmed_at | datetime, null | set only when manager confirms the notice |
| owner_id | integer, null | user whose authority refreshes; nulled when authority ends (FR-023) |
| created_by_id | integer | |
| timestamps | | |

Validations: count per group <= `data_explorer_dashboard_max_tiles`; params valid; `number` needs a
single-value result shape, `bar`/`line` need at least one numeric column (checked at render, not at save).
Relations: has_one `TileResult`, has_many `ShareLink`, has_many `Subscription` (tile-scoped).
State: `available` / `unavailable` (derived: report hidden or not shared with group) ; `needs_attention` (params no longer validate).

## TileResult (`data_explorer_tile_results`)
| Field | Type | Rules |
|---|---|---|
| tile_id | bigint, unique | |
| result | jsonb | last good result (columns, rows, relations ids) |
| refreshed_at | datetime | true age shown to users |
| last_attempt_at, failed_at | datetime, null | |
| last_error | string, null | short, admin-safe message |

Transitions: `never refreshed -> refreshing -> fresh`; `fresh -> failed(keeps last good) -> fresh`.

## ReportManager (`data_explorer_report_managers`)
group_id, user_id (unique together), designated_by_id, created_at. Deleted when the user leaves the group.
Group owners are managers implicitly (no row); admins are managers everywhere.

## Subscription (`data_explorer_subscriptions`)
| Field | Type | Rules |
|---|---|---|
| id | bigint | |
| group_id | integer | |
| tile_id | bigint, null | null = whole dashboard |
| created_by_id | integer | authority owner for manager-created ones |
| frequency | enum `daily weekdays weekly monthly` | |
| day | smallint, null | weekday 0-6 (weekly) or 1-31 (monthly) |
| time_of_day | time / minutes since midnight | |
| timezone | string | valid `ActiveSupport::TimeZone` |
| format | enum `table csv table_csv` | default per recipient |
| skip_when_empty | boolean | |
| next_run_at | datetime (UTC), indexed | |
| active | boolean | false when creator authority ends |

## SubscriptionRecipient (`data_explorer_subscription_recipients`)
| Field | Type | Rules |
|---|---|---|
| subscription_id | bigint | |
| user_id | integer, null | account holder |
| email | string, null | email-only; exactly one of user_id/email present |
| format | enum | overrides subscription |
| time_of_day / timezone | optional overrides | "change format and time" |
| paused | boolean | |
| added_via | enum `self manager colleague` | |
| added_by_recipient_id / added_by_user_id | nullable | traceability (FR-031) |
| uuid | uuid, unique | basis of manage link (research R9) |

Uniqueness: (subscription_id, lower(email)) and (subscription_id, user_id). External recipients
(including colleagues) per subscription <= `data_explorer_subscription_max_external_recipients`.

## ShareLink (`data_explorer_share_links`)
tile_id, created_by_id, token_digest (unique), expires_at (null = Never), revoked_at, revoked_reason,
view_count (integer, default 0), created_at. Effective state also depends on Authority checks at serve time.

## Settings
`data_explorer_dashboards_enabled` (bool, default false, client), `data_explorer_dashboard_max_tiles` (int, default 24),
`data_explorer_subscription_max_external_recipients` (int, default 10).

## Indexes (performance)
tiles (group_id, position); tile_results (tile_id); subscriptions (active, next_run_at); share_links (token_digest);
recipients (uuid); recipients (subscription_id, user_id/email).
