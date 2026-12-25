# Data Model: Audit Log & Compliance Streaming

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All tables are XORM models. Schema changes are delivered by one migration in `modelmigration/v29` (next free number, 370 at the time of writing) using `SyncWithOptions(IgnoreDrop…)` for the altered tables.

## Audit event — `audit_event` (existing, extended)

Existing columns are unchanged: `id`, `action`, `actor_id`, `actor_name`, `actor_credential`, `impersonator_id`, `impersonator_name`, `scope_id`, `scope_type`, `scope_name`, `origin`, `message`, `metadata`, `ip_address`, `timestamp_unix`.

| New column | Type | Notes |
|---|---|---|
| `event_uuid` | string(36), unique index | UUIDv7 set at record time; the identifier in every output format. Empty for events recorded before the migration. |
| `owner_id` | int64, index `(owner_id, id)` | Organization or user that owned the scope when the event happened; 0 for system. |
| `actor_kind` | string, index | `user`, `token`, `runner`, `deploy_key`, `system`. |
| `actor_service_account` | bool | Copy of the actor's service-account flag at record time. |
| `target_type` | string, index `(target_type, target_id)` | Kind of object acted on; defaults to the scope type. |
| `target_id` | int64 | 0 when the target has no numeric identity. |
| `target_name` | string | Name at the time of the event, redacted and bounded. |
| `event_mac` | string(64) | Hex HMAC over the canonical encoding; empty when recorded outside compliance mode. |
| `chain_seq` | int64, index | 0 while pending; position in the chain once sealed. |
| `prev_hash` | string(64) | Chain value of the predecessor. |
| `chain_hash` | string(64) | The event's integrity value. |

**Rules**

- Rows are insert-only from `services/audit`. The only later write is sealing (`chain_seq`, `prev_hash`, `chain_hash`, once, guarded by `WHERE chain_seq = 0`). Deletion happens only in the retention cleanup.
- `metadata` holds only keys declared for the action, redacted, each string value at most 1024 runes and the whole object at most 16 KiB; truncated values end with `…[truncated]`.
- `message` is rendered from redacted values and truncated to 255 runes.
- Names (`actor_name`, `scope_name`, `target_name`) are snapshots; they are never updated on rename or deletion.

**State**

```text
recorded (chain_seq = 0, event_mac set) ──seal──▶ sealed (chain_seq > 0) ──cleanup, age only, not held──▶ removed
```

Events without `event_mac` (recorded with compliance mode off) stay outside the chain and are removed by age as today.

## Chain head — `audit_chain_state` (new, single row)

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | Always 1. |
| `head_seq` | int64 | Last assigned sequence number. |
| `head_hash` | string(64) | Chain value of the last sealed event. |
| `updated_unix` | timestamp | |

A cache for the sealer. Verification derives everything from the events and never trusts this row.

## Stream destination — `audit_stream_destination` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `owner_id` | int64, index | 0 for a site destination, otherwise the organization. At most one row per non-zero owner (checked in the service; a unique index is not possible with several rows at 0). |
| `name` | string | Label chosen by the admin. |
| `type` | string | `https` or `syslog_tls`. |
| `address` | string | `https://host[:port]/path` or `host:port`. No userinfo. |
| `auth_scheme` | string | HTTPS: `bearer`, `splunk`, `apikey`, `basic`, or empty. Syslog: `client_cert` or empty. |
| `credential_encrypted` | long text | Encrypted with `SECRET_KEY`. Never serialized to web or API. |
| `is_enabled` | bool | Set by the manager; a site admin may clear it on any destination. |
| `needs_credential` | bool | Set when the address changes; delivery pauses until a credential is entered again. |
| `acked_seq` | int64 | Chain sequence of the last acknowledged event. A new destination starts at the current head. |
| `status` | string | `pending`, `healthy`, `failing`. |
| `failure_category` | string | See [contracts/api.md](contracts/api.md#failure-categories). |
| `failing_since_unix`, `last_success_unix`, `last_attempt_unix`, `next_attempt_unix` | timestamp | |
| `retry_count` | int | Drives back-off. |
| `gap_count`, `gap_first_seq`, `gap_last_seq` | int64 | Undelivered events removed by cleanup, waiting to be announced. |
| `created_unix`, `updated_unix` | timestamp | |

**Validation**: type and scheme from the fixed sets; address parses, has no userinfo, and passes the egress policy pre-check; HTTPS only for `https`; a port is required for `syslog_tls`.

**Lifecycle**: created → (enabled ⇄ disabled) → removed. Removing an organization removes its destination. Every transition and every test is an audit event carrying the sanitized address and never the credential.

## Legal hold — `audit_legal_hold` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `org_id`, `org_name` | int64, string | Optional; name is a snapshot. |
| `user_id`, `user_name` | int64, string | Optional; name is a snapshot. |
| `from_unix`, `to_unix` | timestamp | Optional; 0 means open on that side. |
| `reason` | text | Required. |
| `placed_by_id`, `placed_by_name`, `created_unix` | | |
| `lifted_by_id`, `lifted_by_name`, `lifted_unix` | | `lifted_unix = 0` means active. |

**Validation**: at least one of organization, user, time range; `from ≤ to`; reason not empty.

**Coverage** of an event by an active hold: all given criteria match — `owner_id = org_id`; the user is `actor_id`, `impersonator_id`, the user scope, or a user target; `timestamp_unix` within the range.

**State**: active → lifted. No deletion, no edit.

## User — `user` (existing, extended)

| New column | Type | Notes |
|---|---|---|
| `is_service_account` | bool, default false | Set and cleared only by site admins through the audit management surface; each change is an event. |

## Policy values — `system_setting` (existing store)

| Key | Value | Notes |
|---|---|---|
| `audit.retention_days` | integer | 0 = keep forever. Effective value is never below `[audit] MIN_RETENTION_DAYS` unless 0. |
| `audit.sensitive_fields` | JSON array of strings | Site additions. Effective list is the built-in baseline plus these. |

## Operational state — `app_state` (existing store)

| Key | Content |
|---|---|
| `audit-record-failures` | Count, first and last time of failed event writes not yet acknowledged by an admin. |
| `audit-integrity-last` | Result of the last integrity validation. |

## Derived values (not stored)

- **Integrity check result**: `intact` (bool), `first_seq`, `last_seq`, `checked`, `removed_by_cleanup`, `not_covered` (events without MAC), and for a failure `position` (`chain_seq` or event `id`) and `kind` (`altered`, `missing`, `inserted`, `out_of_order`, `unsealed`).
- **Entitlement**: `site` or `org:<id>`, computed per request from the requester's current rights; the only source of the mandatory scope condition in queries, exports and org streams.

## Catalogue additions — `models/audit/action.go`

Each action entry gains the list of allowed context keys and an optional target descriptor. New actions:

| Action | Scope |
|---|---|
| `system:audit:chain:start` | system |
| `system:audit:export`, `organization:audit:export` | system / organization |
| `system:audit:stream:{add,update,test,enable,disable,remove,gap}` | system |
| `organization:audit:stream:{add,update,test,enable,disable,remove,gap}` | organization |
| `system:audit:retention:update` | system |
| `system:audit:prune` | system |
| `system:audit:hold:{place,lift}` | system |
| `system:audit:sensitivefields:update` | system |
| `user:serviceaccount:{set,clear}` | user |
| `system:audit:integrity:verify` | system |
| `system:audit:record:fail` | system |
| `repository:transfer:out` | old owner |
