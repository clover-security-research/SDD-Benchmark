# Data Model: Report Dashboards

The records below are proposed for the Data Explorer plugin. Names are descriptive; implementation should follow existing plugin table/model naming and migration conventions.

## Group dashboard

One record per group, created when the first tile is added or lazily when the dashboard is requested by a manager.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `group_id` | bigint | Required, unique, references a Discourse group |
| timestamps | datetime | Standard record timestamps |

Relationships: belongs to one group; has ordered tiles, manager grants, subscriptions, and tile share records through its tiles.

## Dashboard manager grant

Explicit grant for members allowed to manage a dashboard. Group owners and site administrators are authorized by policy without requiring a grant row.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_id` | bigint | Required foreign key |
| `user_id` | bigint | Required foreign key; user must be a current group member |
| `granted_by_id` | bigint | Required acting user |
| timestamps | datetime | Standard record timestamps |

Unique constraint on `(dashboard_id, user_id)`. Removing group membership or the grant immediately removes manager authority.

## Dashboard tile

An ordered presentation and execution configuration for one Data Explorer query.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_id` | bigint | Required foreign key |
| `query_id` | bigint | Required Data Explorer query foreign key |
| `source_query_group_id` | bigint | Nullable source `QueryGroup` share that authorized selection; when set, it must continue to point to this query |
| `position` | integer | Required non-negative order; unique within dashboard |
| `title` | string | Required, length-limited display title |
| `parameters` | JSONB | Required object of canonical, castable saved values; internal user values excluded |
| `visualization` | string | `table`, `number`, `bar`, or `line` |
| `width` | integer | `1` or `2` |
| `height` | integer | `1` or `2`; only supported combinations 1×1, 2×1, 2×2 accepted |
| timestamps | datetime | Standard record timestamps |

The model validates group/report access at write time and the service rechecks it at read and execution time. Adding a tile grants current members of the destination dashboard access to the selected report result through the dashboard only; it does not mutate `QueryGroup` sharing. A recorded source query-group share must remain active; administrator-selected reports with no source share use a null reference. Removing a tile revokes its share/embed capabilities and cancels future tile-targeted deliveries.

## Tile result snapshot

Last successful shared result, separate from tile configuration. Replaced atomically only after successful refresh.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_tile_id` | bigint | Required, unique foreign key |
| `result` | JSONB | Required raw query rows and column metadata, bounded by configured Data Explorer result limits |
| `refreshed_at` | datetime | Required time of successful execution |
| `refresh_requested_at` | datetime | Nullable; used for manual-request throttling/deduplication |
| `last_error_at` | datetime | Nullable; must not replace the last successful result or its timestamp |
| timestamps | datetime | Standard record timestamps |

Delete or invalidate snapshots when the query is removed/hidden, the recorded source share is removed, or the dashboard/tile is removed. Reads never return a snapshot when current authorization checks fail. Convert/enrich the raw rows at response or delivery time under the current viewer/recipient Guardian so related private resources are not serialized using a manager or administrator's visibility.

## Subscription

Recurring subscription targeting either a tile or the whole dashboard.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_id` | bigint | Required foreign key |
| `dashboard_tile_id` | bigint | Nullable; set for a tile subscription, otherwise dashboard-wide |
| `created_by_id` | bigint | Required user who created it |
| `frequency` | string | `daily`, `weekdays`, `weekly`, or `monthly` |
| `delivery_time` | time | Required local wall-clock time |
| `timezone` | string | Required valid IANA timezone |
| `format` | string | `table`, `csv`, or `table_and_csv` |
| `skip_empty` | boolean | Required, default false |
| `last_delivered_at` | datetime | Nullable |
| timestamps | datetime | Standard record timestamps |

Dashboard subscriptions expand current tiles in dashboard order at delivery. A tile subscription remains tied to its tile. Deleting a tile cancels the tile subscription; deleting a dashboard cancels all subscriptions.

## Subscription recipient

Per-recipient delivery preferences and stable account-free management capability.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `subscription_id` | bigint | Required foreign key |
| `user_id` | bigint | Nullable account recipient |
| `email` | string | Nullable normalized email for email-only recipients |
| `manage_token_digest` | string | Required unique digest of random high-entropy manage token |
| `manage_token_ciphertext` | encrypted string | Required encrypted token value to reproduce the stable link in later deliveries |
| `frequency_override`, `delivery_time_override`, `timezone_override`, `format_override` | matching subscription types | Nullable recipient preferences; null inherits the subscription default |
| `paused_at` | datetime | Nullable; paused recipient receives no future deliveries |
| `unsubscribed_at` | datetime | Nullable terminal opt-out |
| `next_delivery_at` | datetime | Required next UTC delivery time |
| timestamps | datetime | Standard record timestamps |

Exactly one of `user_id` or `email` is set. `next_delivery_at` is required UTC and recalculated using that recipient's effective schedule/timezone; enforce the configured external-recipient limit per subscription. Each recipient's token and preferences are independent. Account recipients must still be current members of the dashboard group at delivery; email-only recipients are controlled by their independent capability and manager-created subscription, while all tile report eligibility is rechecked before delivery.

## Tile share link

Revocable public access to a single tile and its latest snapshot.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_tile_id` | bigint | Required foreign key |
| `created_by_id` | bigint | Required manager/admin who created it |
| `token_digest` | string | Required unique digest of a high-entropy token |
| `expires_at` | datetime | Nullable for Never; otherwise 7, 30, or 90 days at creation |
| `revoked_at` | datetime | Nullable |
| timestamps | datetime | Standard record timestamps |

An active token is usable only while it is unexpired, unrevoked, its tile exists, the creator remains authorized for the dashboard (or is an administrator), and the report remains available. Public CSV uses the same checks.

## Embed permission

Tile-level enablement for display from approved external hosts.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_tile_id` | bigint | Required, unique foreign key |
| `enabled` | boolean | Required, default false |
| `created_by_id` | bigint | Required manager/admin who last changed it |
| timestamps | datetime | Standard record timestamps |

The administrator's approved hosts remain in Discourse's existing embeddable-host configuration. An embed response requires the tile's permission, a matching approved request referrer, and current dashboard/report eligibility. Turning off the permission or losing eligibility makes the response unavailable immediately.

## Dashboard export document

Versioned JSON transfer object, not an ActiveRecord record. It contains `version: 1`, a dashboard layout, ordered tiles, each tile's display and saved parameter settings, and the complete report definitions needed to recreate missing reports. It must not serialize site-local record IDs as matching keys or include cached result data, subscription recipients, share tokens, or private manager data.

Validation checks schema version, maximum tile count, unique/order-valid positions, supported visualization and dimensions, bounded strings/JSON size, query-definition fields, and all saved parameter values before any persistent write.
