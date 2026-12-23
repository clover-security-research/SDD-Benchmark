# Data Model: Report Dashboards

New records live in plugins/discourse-data-explorer. Existing DiscourseDataExplorer::Query and QueryGroup remain authoritative for SQL definitions and query-to-group grants. Follow application-level integrity conventions rather than adding foreign keys by default.

## Dashboard

One record per group.

| Field | Type | Rules |
|---|---|---|
| id | bigint | Primary key |
| group_id | integer | Required, unique; dashboard belongs to one existing group |
| created_by_id | integer | Required creator |
| created_at, updated_at | datetime | Required |

Relationships: group, ordered tiles, manager assignments. Visible to current group members and administrators only. Each tile also requires the source query's current grant to this group. Create the dashboard lazily when the group first has an eligible shared report. An empty dashboard can then be arranged by a manager.

## Dashboard tile

| Field | Type | Rules |
|---|---|---|
| id | bigint | Primary key |
| dashboard_id | bigint | Required |
| query_id | bigint | Existing Data Explorer query |
| position | integer | Nonnegative; unique within dashboard |
| title | string | Required, bounded display title |
| visualization | string | table, number, bar, or line |
| size | string | 1x1, 2x1, or 2x2 |
| params | jsonb | Object validated against current query parameters on write, refresh, and import |
| result | jsonb | Latest successful normalized result; initially absent |
| refreshed_at | datetime | Last successful snapshot time; initially absent |
| refresh_requested_at | datetime | Atomic cooldown timestamp set when a manual refresh is accepted |
| refresh_error_at | datetime | Latest failure time; initially absent |
| created_at, updated_at | datetime | Required |

A tile belongs to a dashboard and references a query. It has share links, embed grants, and subscriptions. Its stable record ID survives title, size, order, or source-query edits. Query parameter changes that invalidate saved values block refresh and show an actionable manager error; they do not overwrite the last successful snapshot.

Validation: query is visible and currently granted to dashboard group; required params and declared types/list values are valid; queries declaring internal current_user_id are ineligible; visualizations and sizes are enumerated; configured tile maximum is enforced. Dashboard viewers cannot alter params.

## Report manager assignment

| Field | Type | Rules |
|---|---|---|
| id | bigint | Primary key |
| group_id | integer | Required |
| user_id | integer | Required current group member |
| created_by_id | integer | Required group owner or administrator |
| created_at, updated_at | datetime | Required |

Unique on group_id/user_id. Group owners/admins add or remove assignments. Assignment allows dashboard arrangement, team subscriptions, sharing, embedding, and import/export; it does not grant SQL editing. Membership and assignment are rechecked for every manager operation.

## Subscription

One target, either a tile or whole dashboard.

| Field | Type | Rules |
|---|---|---|
| id | bigint | Primary key |
| dashboard_id | bigint | Required, authorization scope |
| target_type | string | dashboard or tile |
| target_id | bigint | Target record; must belong to dashboard_id |
| created_by_id | integer | Required creator |
| created_at, updated_at | datetime | Required |

Each subscription has one or more recipient records. Removing a target stops its dependent deliveries through application-level cleanup.

## Subscription recipient

One row is one account or external-email recipient, with recipient-specific schedule, format, status, and credential.

| Field | Type | Rules |
|---|---|---|
| id | bigint | Primary key |
| subscription_id | bigint | Required |
| user_id | integer | Nullable; account recipient |
| email | string | Nullable; normalized, valid external address |
| frequency | string | daily, weekday, weekly, or monthly |
| delivery_time | time | Required wall-clock time in recipient timezone |
| time_zone | string | Required valid timezone |
| format | string | table, csv, or table_and_csv |
| skip_empty | boolean | Required, default false |
| paused_at | datetime | Null means active |
| schedule_anchor_date | date | Required anchor for weekly/monthly occurrence calculation |
| next_delivery_at | datetime | Required next occurrence in UTC |
| manage_token_digest | string | Unique lookup digest |
| manage_token_ciphertext | text | Encrypted recoverable token, used to repeat the stable URL in later deliveries |
| last_delivered_at | datetime | Optional |
| created_at, updated_at | datetime | Required |

Exactly one of user_id/email is set. External rows per subscription cannot exceed the configured cap, including addresses added through a management URL. Account recipients must remain group members and report-authorized at send time. For manager-created external recipients, the creating manager must retain group management authority; losing it stops those deliveries. The management token is encrypted at rest because scheduled messages must reproduce the stable URL; its digest is used for lookup. The opaque token permits pause/resume, schedule/format changes, unsubscribe, and adding an external address within the cap; it cannot change the subscription target.

## Tile share link

| Field | Type | Rules |
|---|---|---|
| id | bigint | Primary key |
| tile_id | bigint | Required, stable tile identity |
| token_digest | string | Unique; raw bearer token returned at creation |
| expires_at | datetime | Null means never; otherwise 7, 30, or 90 days |
| revoked_at | datetime | Null means active |
| created_by_id | integer | Authorized manager/admin |
| created_at, updated_at | datetime | Required |

Requires active unexpired credential, existing tile, current query grant, and the creator's current group management authority. Exposes title, latest snapshot/time, and CSV from that snapshot. Revocation applies on the next request.

## Tile embed grant

| Field | Type | Rules |
|---|---|---|
| id | bigint | Primary key |
| tile_id | bigint | Required |
| token_digest | string | Unique credential digest |
| revoked_at | datetime | Null means active |
| created_by_id | integer | Authorized manager/admin |
| created_at, updated_at | datetime | Required |

Embedding also requires tile permission, administrator-approved host, current report grant, and the creator's current group management authority. Disabling embedding deactivates/revokes its grant. Token alone is insufficient.

## Dashboard export document

A versioned JSON file, not a database row. Root fields: format, version, group_dashboard, and ordered tiles. Each tile includes title, visualization, size, saved parameters, and report definition snapshot (name, SQL, description). Excludes results, credentials, memberships, assignments, recipients, and subscriptions. Import matches by exact name and normalized definition; otherwise creates a query granted only to destination group. Preview has no writes; confirmed apply is all-or-nothing.

## State changes

- Tile result: never_run → refreshed on success; refreshed → newer snapshot on success; failure records error while retaining last successful payload/time. Invalid access hides the tile immediately regardless of snapshot.
- Recipient: active ↔ paused; active/paused → unsubscribed; due → delivered then next occurrence computed. Authorization failure suppresses report content and disables or pauses delivery until explicitly reauthorized.
- Share/embed: active → revoked; share expires at expires_at; any capability becomes unavailable while tile/report access is invalid.
- Import: upload → read-only preview → confirmed transaction or rejection. Any validation failure leaves stored dashboard and query data unchanged.
