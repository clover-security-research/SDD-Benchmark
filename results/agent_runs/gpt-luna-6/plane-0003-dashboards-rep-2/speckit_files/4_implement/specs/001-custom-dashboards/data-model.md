# Data Model: Custom Workspace Dashboards

The relational entities below are proposed for PostgreSQL and Django models in `apps/api/plane/db/models/dashboard.py`. UUIDs and common audit/timestamp fields follow the existing `BaseModel` conventions. Dashboard-owned entities cascade with the dashboard unless noted.

## Dashboard

Represents a named workspace report and its default view.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key |
| `workspace` | FK → Workspace | Required; indexed |
| `owner` | FK → User | Required; active workspace member; transfer owner must remain valid |
| `name` | string | Required; bounded length consistent with Plane names |
| `description` | text | Optional |
| `icon` | string / nullable | Optional icon identifier |
| `access_level` | enum | `private`, `specific_people`, `workspace`; default `private` |
| `default_filters` | JSON object | Validated date range, priority, label, and assignee defaults |
| `last_viewed_at` | datetime / nullable | Updated when an authorized dashboard view is opened |
| `last_refreshed_at` | datetime / nullable | Updated after successful background refresh from saved defaults |
| `public_enabled` | boolean | Default false; server-side workspace and instance switches still apply |
| `deleted_at` | datetime / nullable | Use normal Plane soft-delete behavior where appropriate |

**Relationships**: one dashboard has 0–24 widgets, 0+ collaborators, 0+ viewer preferences, at most five digests, one active public link, and 0+ embed grants.

**Validation**: Owner and dashboard must share a workspace; access-level changes must preserve a valid owner; widget project selection is a subset of projects the owner can access. Private access is the default. Dashboard creation, deletion, access changes, and ownership transfer emit audit/activity records.

## Dashboard collaborator

Associates a workspace member or guest with an explicitly shared dashboard.

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK → Dashboard | Required |
| `member` | FK → User | Required; active member of the dashboard workspace |
| `role` | enum | `editor` or `viewer` |

**Constraints**: Unique active `(dashboard, member)` pair. Owners are not duplicated as collaborators. Editor assignment is limited to eligible workspace admins and members; dashboard viewers may include workspace guests. Editors may edit content/manage digests but cannot transfer ownership or modify public-link state.

## Dashboard widget

Stores widget kind, configuration, layout, and the last good external metric state when applicable.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key |
| `dashboard` | FK → Dashboard | Required; indexed |
| `kind` | enum | `number`, `bar`, `line`, `pie`, `donut`, `table`, `external_metric` |
| `title` | string | Required |
| `config` | JSON object | Validated against widget kind; holds measure, grouping/time axis, configured project IDs, widget filters, and table columns as relevant |
| `x`, `y` | integer | Non-negative 12-column grid coordinates |
| `w`, `h` | integer | Positive; `x + w <= 12`; editor layout validates overlap/collision behavior |
| `external_header_ciphertext` | text / nullable | External metric only; encrypted at rest using existing instance-secret encryption helper |
| `external_last_value` | decimal/string / nullable | Last successfully parsed numeric value; retained across a later failure |
| `external_history` | JSON array | Optional bounded recent value/time samples for sparkline |
| `external_last_error` | JSON object / nullable | Latest status/error and bounded response excerpt; editor detail is permission-gated |
| `external_last_fetched_at` | datetime / nullable | Most recent attempted source fetch |
| `external_last_success_at` | datetime / nullable | Most recent successful fetch |

**Validation**: At most 24 widgets per dashboard, enforced transactionally on create/duplicate. Table page data is limited to 50 rows. Plane-data project IDs are owner-accessible and server-side query scope is the intersection with current viewer access. External refresh interval is 5, 15, or 60 minutes; request deadline is 10 seconds; body cap is 1 MB; editor test excerpt cap is 4 KB. Layout updates are persisted and validated as one dashboard edit.

## Dashboard viewer preference

Persists per-viewer filter choices independently from dashboard defaults.

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK → Dashboard | Required |
| `member` | FK → User | Required |
| `filters` | JSON object | Same schema as `Dashboard.default_filters`; not applied to another viewer or digest/public render |
| `last_viewed_at` | datetime / nullable | Updated on authorized open; drives recent-view refresh eligibility |

**Constraints**: Unique `(dashboard, member)`. Effective interactive filters are the dashboard defaults overlaid with this viewer's saved choices and request-scoped widget filters. The user preference never mutates the shared dashboard defaults. The refresh dispatcher rechecks current dashboard access and project membership before refreshing this viewer's scope.

## Dashboard digest

Stores a recurring or manually-triggered snapshot configuration.

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK → Dashboard | Required; indexed |
| `created_by` | FK → User | Required; authorized owner or editor |
| `name` | string | Optional UI label |
| `schedule_type` | enum | `daily`, `weekly`, `monthly` |
| `schedule_days` | JSON array / nullable | Selected weekdays for weekly; selected day 1–31 for monthly |
| `send_time` | time | Required |
| `timezone` | string | Valid IANA timezone |
| `subject` | string | Required; validated for email header safety |
| `is_enabled` | boolean | Disabled schedules do not dispatch |
| `next_send_at` | datetime | Computed in the configured timezone and stored as UTC |
| `last_sent_at` | datetime / nullable | Updated on successful dispatch |

**Validation**: Maximum five digests per dashboard. Each configured send requires at least one eligible recipient. Weekly schedule has one or more selected weekdays; monthly day is valid from 1–31 and dates absent in a month resolve to that month's final day. “Send now” uses the saved configured recipient list.

## Dashboard digest recipient

Tracks each workspace or external recipient separately to support independent unsubscribe and delivery status.

| Field | Type | Rules |
|---|---|---|
| `digest` | FK → DashboardDigest | Required |
| `member` | FK → User / nullable | Workspace member recipient |
| `email` | email / nullable | External recipient; normalized; unique per digest with recipient identity |
| `unsubscribe_token_hash` | string | One-way hash of a high-entropy token; token itself is only in unsubscribe URL |
| `unsubscribed_at` | datetime / nullable | Stops future scheduled sends to this recipient only |
| `last_delivery_status` | enum | `pending`, `sent`, `failed`, `unsubscribed` |
| `last_delivery_at` | datetime / nullable | Last successful delivery |

**Constraints**: Exactly one of `member` or `email` is set for each recipient. Maximum 20 external email addresses per digest. Workspace recipients are resolved to their current email at delivery time.

## Dashboard public link and embed grant

Public links and embed grants contain hashes of bearer tokens, never clear token values.

| Field | Type | Rules |
|---|---|---|
| `dashboard` | FK → Dashboard | Required |
| `kind` | enum | `public_link` or `embed` |
| `token_hash` | string | Unique; one-way hash of cryptographically random token |
| `issued_at` | datetime | Required |
| `expires_at` | datetime / nullable | Embed grants expire 365 days after issue; public-link expiry follows enable/disable/rotation lifecycle |
| `revoked_at` | datetime / nullable | Revoked/rotated access stops resolving immediately |

**Constraints**: One active public-link token per dashboard. Rotation revokes/replaces the previous active link atomically. Public link and embed reads require `Dashboard.public_enabled` and enabled workspace/instance settings. Public/embed response mode allows charts and aggregate totals only; table widgets expose row count only.

## Workspace dashboard settings

Stores workspace-level feature controls and operator-approved internal destination ranges. Instance-level global disablement remains in existing instance configuration.

| Field | Type | Rules |
|---|---|---|
| `workspace` | one-to-one FK → Workspace | Required |
| `dashboards_enabled` | boolean | Workspace dashboard feature switch |
| `public_dashboards_enabled` | boolean | Workspace admin control; cannot override instance disablement |
| `external_metrics_enabled` | boolean | Workspace availability control; cannot override instance disablement |
| `allowed_external_cidrs` | JSON array | Admin-configured CIDR strings, parsed and validated before use |
| `allowed_external_hosts` | JSON array | Optional exact host allowlist for dynamic internal DNS destinations |

**Validation**: Reject malformed CIDRs/hosts. Internal destinations are enabled only for self-managed/operator-approved settings and still use DNS resolution pinning, redirect revalidation, byte caps, and timeouts. Instance admins can disable public dashboards globally and disable external metrics globally.

## Dashboard audit event

An append-only workspace history record for dashboard configuration and delivery actions.

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace | Required; indexed |
| `dashboard_id` | UUID / nullable | Retain identifier even when the dashboard is deleted |
| `dashboard_name` | string | Snapshot at event time |
| `actor` | FK → User / nullable | Null only for system-triggered digest/refresh actions |
| `action` | enum | `created`, `deleted`, `ownership_transferred`, `sharing_changed`, `public_enabled`, `public_rotated`, `public_disabled`, `digest_sent` |
| `metadata` | JSON object | Minimal action details; never bearer tokens, headers, or result data |
| `created_at` | datetime | Append-only event timestamp |

**Constraints**: Events are written with the corresponding mutation/digest-send transaction where possible, cannot be edited through normal dashboard APIs, and are queryable from workspace activity/audit history. Index by workspace and timestamp.

## State transitions

- **Widget external source**: `unfetched → success`; `success → success` updates value/history; `success → error` retains last good value and records latest error; `error → success` clears current error and updates last-good value.
- **Public access**: `disabled → enabled` issues active link; `enabled → rotated` revokes old link and issues replacement; `enabled/rotated → disabled` revokes all grants and blocks public/embed reads.
- **Digest recipient**: `active → unsubscribed`; unsubscribe affects only that recipient; delivery attempts move `pending → sent|failed` without changing other recipients.
- **Dashboard ownership**: transfer updates owner only after validating target workspace membership and records an audit event; the owner is valid before future owner-scoped renders.
