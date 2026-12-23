# Data Model: Custom Workspace Dashboards

The models below are persisted in PostgreSQL through Django. UUID identifiers and audit timestamps/users follow `plane.db.models.base.BaseModel`. Workspace-owned records cascade with workspace/dashboard deletion except where history retention is explicitly required by repository policy.

## Dashboard

One named report owned by a workspace member.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key |
| `workspace_id` | FK | Required; workspace scope |
| `owner_id` | FK User | Required; active workspace member; transferable by owner/admin |
| `name` | string | Required, trimmed, bounded by standard Plane name limits |
| `description` | text, nullable | Optional |
| `icon` | string, nullable | Optional supported icon identifier |
| `sharing_scope` | enum | `private`, `selected`, or `workspace`; default `private` |
| `default_filters` | JSON object | Date range, priority, label IDs, assignee IDs; validated on write |
| `public_enabled` | boolean | Default false; also gated by workspace and instance config |
| `public_token_hash` | string, nullable | Unique hash of current random public token; replaced on rotation |
| `public_token_rotated_at` | datetime, nullable | Audit and invalidation marker |
| `deleted_at` | datetime, nullable | Soft deletion/revocation marker if consistent with workspace model deletion behavior |

**Relationships**: one dashboard has many dashboard members, widgets, digests, public/embed grants, and audit events. The owner and all selected project sources must belong to its workspace.

**Validation**: workspace scope cannot change; the owner must be an active workspace member; selected sharing requires explicit member rows; workspace sharing includes guests; public access requires both scope-level feature switches.

## DashboardMember

Join row granting explicit dashboard access.

| Field | Type | Rules |
|---|---|---|
| `dashboard_id` | FK | Required |
| `member_id` | FK User | Required; active member/guest in the same workspace |
| `role` | enum | `editor` or `viewer`; owner is represented by `Dashboard.owner_id` |

**Constraints and transitions**: unique `(dashboard_id, member_id)`. Owner/admin may add or remove members and promote/demote editors. Viewers can view and duplicate; editors can update widgets and digests. Dashboard role does not bypass project access.

## DashboardWidget

One configured number, chart, table, or external metric widget.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key |
| `dashboard_id` | FK | Required |
| `kind` | enum | `number`, `bar`, `line`, `pie`, `donut`, `table`, `external_metric` |
| `title` | string | Required, bounded |
| `position` | JSON object | Integer `x`, `y`, `w`, `h`; must fit 12 columns and positive row height |
| `configuration` | JSON object | Kind-specific validated config: selected project IDs, measure, grouping/time axis, widget filters, table columns/limit |
| `sort_order` | integer | Stable ordering fallback |

**Validation**: no more than 24 active widgets per dashboard; project IDs must be in the owner's workspace/project scope; table limit is 1–50; accepted measures and dimensions are enumerated in the spec; layout dimensions stay in the 12-column grid. Position updates are saved transactionally to avoid partial layouts.

## ExternalMetricSource

External JSON source settings and latest fetch result associated with one external metric widget.

| Field | Type | Rules |
|---|---|---|
| `widget_id` | one-to-one FK | Widget kind must be `external_metric` |
| `url` | URL string | HTTP(S) only; validate on test and every fetch |
| `request_header_ciphertext` | text, nullable | Encrypted; only returned masked to authorized editors; available when URL is edited |
| `value_path` | string | Bounded dot/index path; resolves to a finite number |
| `unit` | string, nullable | Optional display unit |
| `show_sparkline` | boolean | Default false |
| `refresh_interval_minutes` | integer | One of 5, 15, 60 |
| `next_refresh_at` | datetime | Worker scheduling cursor |
| `last_good_value` | decimal, nullable | Retained after later failures |
| `last_success_at` | datetime, nullable | Latest successful fetch |
| `last_status_code` | integer, nullable | Latest HTTP status if available |
| `last_error_excerpt` | text, nullable | Bounded/sanitized diagnostic excerpt; no secrets |

**Transitions**: configured → success updates value/time and clears error; configured/success → failure stores latest status/error while preserving last good value. Connection test returns status and at most 4 KiB body, without persisting the preview as the last good value.

## WorkspaceDashboardSettings

Workspace policy and sender display settings.

| Field | Type | Rules |
|---|---|---|
| `workspace_id` | one-to-one FK | Required |
| `public_dashboards_enabled` | boolean | Default true; workspace admin controls |
| `external_metric_allowed_hosts` | JSON list | Exact hostnames; normalized and validated |
| `external_metric_allowed_networks` | JSON list | Valid CIDRs; workspace admin controls |
| `digest_sender_name` | string, nullable | Workspace admin configured |

Instance-level public dashboard and external metric switches use `InstanceConfiguration`, default enabled, managed only by instance admins.

## DashboardDigest

Saved delivery configuration for a dashboard snapshot.

| Field | Type | Rules |
|---|---|---|
| `dashboard_id` | FK | Required |
| `created_by_id` | FK User | Owner or editor |
| `subject` | string | Required |
| `frequency` | enum | `daily`, `weekly`, `monthly` |
| `weekdays` | JSON list | Required for weekly; ISO weekday values 1–7 |
| `month_day` | integer, nullable | Required for monthly; 1–31 with end-of-month clamp |
| `local_time` | time | Required |
| `timezone` | string | Valid IANA timezone |
| `next_send_at` | datetime | UTC instant calculated from local calendar schedule |
| `is_enabled` | boolean | Disabled digests are not claimed |

**Validation**: maximum five digests per dashboard; must include at least one workspace member or external email recipient; no dynamic beat schedule per digest.

## DigestRecipient

One recipient and subscription/delivery state for a digest.

| Field | Type | Rules |
|---|---|---|
| `digest_id` | FK | Required |
| `member_id` | FK User, nullable | Same-workspace recipient |
| `email` | email string | Required for external recipient; normalized |
| `recipient_type` | enum | `workspace_member` or `external` |
| `unsubscribe_token_hash` | string | Unique high-entropy token hash |
| `is_subscribed` | boolean | Per-recipient state |
| `last_delivery_status` | enum | `pending`, `sent`, `failed`, `unsubscribed` |
| `last_delivery_error` | string, nullable | Bounded, secret-free operational detail |

**Constraints**: at most 20 external recipient rows per digest; uniqueness on digest plus normalized email/member. Unsubscribe changes only this row and is exposed through a token endpoint.

## DigestSend

One scheduled or manually requested send attempt and its immutable snapshot identity.

| Field | Type | Rules |
|---|---|---|
| `digest_id` | FK | Required |
| `idempotency_key` | string | Unique; derived from digest and scheduled/manual send identity |
| `trigger` | enum | `scheduled` or `immediate` |
| `scheduled_for` | datetime, nullable | Scheduled occurrence when applicable |
| `status` | enum | `queued`, `rendering`, `sent`, `partial`, `failed` |
| `recipient_count` | integer | Count at send claim time |
| `started_at` / `completed_at` | datetime, nullable | Processing timestamps |
| `error_summary` | text, nullable | Bounded operational detail |

Create/claim in a transaction before queueing delivery. The generated dashboard data snapshot is owner-scoped and shared by all recipients for the send.

## DashboardEmbedGrant

Revocable embed credential.

| Field | Type | Rules |
|---|---|---|
| `dashboard_id` | FK | Required |
| `token_hash` | string | Unique hash of a random token |
| `expires_at` | datetime | Exactly 365 days from issuance |
| `revoked_at` | datetime, nullable | Immediate invalidation |

Public-link rotation revokes the current link credential and existing embed grants. Disabling public access invalidates the public page and all embed grants for that dashboard.

## DashboardActivity

Semantic activity needed for workspace activity and operational reporting.

| Field | Type | Rules |
|---|---|---|
| `workspace_id` | FK | Required |
| `dashboard_id` | FK, nullable | Retain a tombstone reference or dashboard identifier for deletion events |
| `actor_id` | FK User, nullable | Null for system-triggered delivery |
| `event_type` | enum | `created`, `deleted`, `sharing_changed`, `public_access_changed`, `digest_sent` |
| `metadata` | JSON object | Small allowlisted values; digest sends include trigger and recipient count |
| `occurred_at` | datetime | Required |

Do not store metric credentials, public tokens, issue titles, or recipient address lists in activity metadata.
