# Data Model: Report Dashboards

This document describes the logical records needed for the requirements in [spec.md](spec.md). It extends Data Explorer's existing `data_explorer_queries` and `data_explorer_query_groups`; it does not replace report definitions or group membership.

## Existing records used

### Data Explorer query (`DiscourseDataExplorer::Query`)

The existing admin-authored report definition: name, SQL, description, owner, hidden state, and declared parameters parsed from SQL. Dashboard tiles reference persisted report IDs. Group sharing continues to use `DiscourseDataExplorer::QueryGroup` and is rechecked before refresh, display, sharing, embedding, and delivery.

### Group and group membership (`Group`, `GroupUser`)

The dashboard belongs to one group. Current membership and `GroupUser.owner` determine viewer/owner access. Membership is checked on each protected read and action; a former member has no dashboard or future group delivery access.

## New records

### Group dashboard (`DiscourseDataExplorer::Dashboard`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `group_id` | integer | Required, unique; one dashboard per group |
| `created_by_id` | integer | Required user reference for audit |
| `created_at`, `updated_at` | datetime | Required |

Relationships: belongs to a group; has ordered tiles, manager assignments, subscriptions, and share records through its tiles. A dashboard is created when needed or on first management action; an empty dashboard is valid. Feature-disabled requests do not expose it.

### Dashboard manager (`DiscourseDataExplorer::DashboardManager`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_id` | bigint | Required |
| `user_id` | integer | Required; unique with `dashboard_id` |
| `assigned_by_id` | integer | Required user reference for audit |
| `created_at` | datetime | Required |

Only dashboard members can be assigned. Group owners and site admins can assign/unassign; owners and site admins retain manager capability through their roles. The assignment alone grants no SQL authoring rights. Remove assignments on membership loss, and revoke the user's manager-created public shares when manager authority ends.

### Dashboard tile (`DiscourseDataExplorer::DashboardTile`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key and stable identity for links |
| `dashboard_id` | bigint | Required |
| `query_id` | bigint | Required reference to a persisted Data Explorer query |
| `report_access_group_id` | integer | Required group through which the manager selected/accesses the query |
| `position` | integer | Required, zero-based unique order within dashboard |
| `title` | string | Required, bounded length |
| `parameters` | jsonb | Required object of normalized declared parameter values; never client-overridable by viewers |
| `visualization` | string | `table`, `number`, `bar`, or `line` |
| `size` | string | `1x1`, `2x1`, or `2x2` |
| `embed_enabled` | boolean | Required, defaults false |
| `embed_token_digest` | string | Nullable unique digest for a stable opaque embed identity; generated when enabled and rotated on re-enable |
| `created_at`, `updated_at` | datetime | Required |

Relationships: belongs to one dashboard and one query; has one latest result and many share links; can be a target of subscriptions. Query parameters must match the report's declared parameter types, required values, and supported allowed values. A tile's access group is revalidated so removing that report's share/access suppresses the snapshot and derived output. The dashboard group is the intended audience for results selected for that dashboard.

### Dashboard tile result (`DiscourseDataExplorer::DashboardTileResult`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_tile_id` | bigint | Required, unique; one latest snapshot per tile |
| `result` | jsonb | Latest normalized Data Explorer result; bounded by existing query result limits |
| `query_fingerprint` | string | Fingerprint of SQL and declared parameters used for this snapshot |
| `refreshed_at` | datetime | Set only when a result is successfully stored |
| `status` | string | `available`, `empty`, or `failed`; failure payload must not expose SQL/internal errors to viewers |
| `updated_at` | datetime | Required |

Missing snapshot is distinct from an empty result. Update result/fingerprint/status atomically after a successful execution. Clear or mark unavailable when query SQL, declared parameters, report access, tile parameters, or tile authorization changes. Dashboard rendering reads this record and never triggers execution.

### Dashboard subscription (`DiscourseDataExplorer::DashboardSubscription`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_id` | bigint | Required |
| `dashboard_tile_id` | bigint | Optional; null means whole dashboard, otherwise the subscription targets one tile in the same dashboard |
| `created_by_id` | integer | Required user reference |
| `frequency` | string | `daily`, `weekdays`, `weekly`, or `monthly` |
| `delivery_time` | time | Required local wall-clock time |
| `timezone` | string | Required valid IANA timezone |
| `format` | string | `table`, `csv`, or `table_and_csv`; default for recipients |
| `skip_when_empty` | boolean | Required |
| `paused_at` | datetime | Null means active |
| `created_at`, `updated_at` | datetime | Required |

Relationships: belongs to one dashboard and optionally one tile; has one or more recipients. Validate that a target tile belongs to the referenced dashboard. Frequency and default local delivery time/timezone define the shared schedule; a recipient may override their delivery time/timezone through their manage link. Due time is tracked per recipient.

### Subscription recipient (`DiscourseDataExplorer::SubscriptionRecipient`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `subscription_id` | bigint | Required |
| `user_id` | integer | Optional; account recipient when present |
| `email` | string | Required for email-only recipient; normalized and validated |
| `format` | string | `table`, `csv`, or `table_and_csv` |
| `delivery_time_override` | time | Optional recipient-local time override |
| `timezone_override` | string | Optional valid IANA timezone override |
| `next_delivery_at` | datetime | Required UTC due time for this recipient; recalculated after each occurrence or schedule edit |
| `token_digest` | string | Required unique digest for a stable recipient-specific manage token |
| `paused_at` | datetime | Null means active |
| `unsubscribed_at` | datetime | Null means subscribed |
| `created_at`, `updated_at` | datetime | Required |

Require exactly one of an account user or an email-only address. Enforce the site-configured maximum of email-only recipients per subscription (default 10). Management token plaintext exists only in the emailed URL; revoke/rotate by replacing the digest. Validate account membership before future group deliveries and before signed-in changes. Email-only management is bearer-token based, recipient-scoped, and must use a mutation-safe session/CSRF-protected form flow. Account recipients also manage only their own pause/format/time settings; manager-owned schedule changes remain shared defaults.

### Dashboard share (`DiscourseDataExplorer::DashboardShare`)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `dashboard_tile_id` | bigint | Required |
| `created_by_id` | integer | Required user reference |
| `token_digest` | string | Required unique digest for the opaque public token |
| `expires_at` | datetime | Null for no expiry; otherwise 7, 30, or 90 days, 90-day default |
| `revoked_at` | datetime | Null means not revoked |
| `created_at`, `updated_at` | datetime | Required |

A link continues to identify the tile through title, size, order, or report-definition changes. Every read checks expiry/revocation, report availability, and that the creator retains manager authority. Revoke shares created by a manager when that person's manager authority is removed. Tile deletion revokes associated links.

## Settings

Add plugin site settings in `plugins/discourse-data-explorer/config/settings.yml`:

| Setting | Default | Purpose |
|---|---:|---|
| `data_explorer_dashboards_enabled` | `false` | Enables dashboard UI and routes; Data Explorer must also be enabled |
| `data_explorer_dashboard_max_tiles` | `24` | Per-dashboard tile limit |
| `data_explorer_dashboard_max_external_recipients` | `10` | Email-only recipient limit per subscription |

Embedding uses existing admin-managed `EmbeddableHost` entries and the existing embedded-content policy. Do not add an independent host allowlist.

## Key state transitions

- **Tile snapshot**: `missing → available|empty`; on failed refresh retain the previous snapshot only while it is still authorized and mark refresh status failed; authorization loss or report invalidation makes it unavailable immediately.
- **Subscription recipient**: `active ↔ paused → unsubscribed`; unsubscribe is terminal for that recipient unless a new recipient record is explicitly created.
- **Dashboard share**: `active → expired` when expiry passes or `active → revoked`; neither state can return to active. A manager may create a replacement share.
- **Tile embed**: `disabled ↔ enabled`; each request also requires a currently approved host and valid tile/report access.
- **Import**: `validate/preview → confirmed transaction → complete`; any validation or persistence error rolls back new reports and dashboard replacement together.

