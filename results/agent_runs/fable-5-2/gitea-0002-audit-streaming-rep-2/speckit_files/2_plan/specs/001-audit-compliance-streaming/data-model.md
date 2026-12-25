# Data Model: Audit Log & Compliance Streaming

**Feature**: `001-audit-compliance-streaming` | **Date**: 2026-12-25

All tables are XORM models registered in `models/audit` and created or altered by one migration (number 370, `modelmigration/v29`). Decisions referenced as D*n* are in [research.md](research.md).

## Audit event (`audit_event`, extended)

Existing columns are unchanged: `id`, `action`, `actor_id`, `actor_name`, `actor_credential`, `impersonator_id`, `impersonator_name`, `scope_id`, `scope_type`, `scope_name`, `origin`, `message`, `metadata`, `ip_address`, `timestamp_unix`.

New columns (empty on rows recorded without compliance mode):

| Column | Type | Meaning | Requirement |
|--------|------|---------|-------------|
| `event_uid` | string(32) | Stable identifier, random hex | FR-006 |
| `actor_kind` | string, indexed | `user`, `token`, `runner`, `system` | FR-002, FR-014 |
| `actor_service` | bool, indexed | Actor was a service (bot) account | FR-044 |
| `owner_id` | int64 | Owner of the target at event time; 0 for instance events | FR-012 |
| `truncated` | bool | Context was cut at the size cap | Edge case |
| `prev_hash` | string(64) | Integrity value of the preceding chained event | FR-035 |
| `hash` | string(64) | Integrity value of this event; empty when not chained | FR-035 |

New indexes: `(actor_id, timestamp_unix)`, `(owner_id, id)`.

Rules:

- `id` is the position in the recording order; in compliance mode ascending `id` equals commit order (D6).
- Immutable: the model package exposes insert and the retention purge only. No update or single-row delete function exists (FR-005).
- `metadata` and `message` are stored after redaction; `metadata` is at most `64 * 1024` bytes encoded (D5).
- "Target" in the specification is the existing scope triple (`scope_type`, `scope_id`, `scope_name`).
- Organization slice: `owner_id = <organization id>`.

## Chain state (`audit_chain_state`, single row)

| Column | Type | Meaning |
|--------|------|---------|
| `id` | int64, pk | Always 1 |
| `head_seq` | int64 | Count of compliance-mode events; the write that serialises recording |
| `head_event_id` | int64 | `id` of the last chained event |
| `head_hash` | string(64) | Its integrity value |
| `first_event_id` | int64 | `id` of the first event ever chained |
| `seal` | string(64) | Keyed MAC over the fields above |

State transitions: updated in the same transaction as every compliance-mode insert. When the chain is off, only `head_seq` advances.

## Purge marker (`audit_chain_purge`)

| Column | Type | Meaning |
|--------|------|---------|
| `id` | int64, pk | |
| `first_event_id`, `last_event_id` | int64 | Range of purged chained events |
| `from_hash` | string(64), indexed | `prev_hash` of the first purged event |
| `to_hash` | string(64) | `hash` of the last purged event |
| `event_count` | int64 | Events in the run |
| `created_unix` | timestamp | |
| `seal` | string(64) | Keyed MAC over the fields above |

Rules: one marker per maximal run of consecutively purged chained events; a marker whose `from_hash` equals another's `to_hash` is merged with it.

## Stream destination (`audit_stream_destination`)

| Column | Type | Meaning | Requirement |
|--------|------|---------|-------------|
| `id` | int64, pk | | |
| `owner_id` | int64, unique | 0 = instance destination, otherwise the organization | FR-020 |
| `transport` | string | `https` or `syslog-tls` | FR-021 |
| `address` | string | `https://…` or `syslog+tls://host[:port]` | FR-021 |
| `credential_encrypted` | text | Encrypted with `SECRET_KEY`; never serialised | FR-023 |
| `enabled` | bool | Set by whoever manages the destination | FR-020 |
| `admin_disabled` | bool | Set and cleared by site admins only | FR-028 |
| `cursor_event_id` | int64 | Last confirmed event | FR-024 |
| `last_success_unix`, `last_attempt_unix`, `next_attempt_unix` | timestamp | Health and backoff | FR-026 |
| `failure_count` | int64 | Consecutive failures | FR-024 |
| `last_failure` | string | `policy`, `dns`, `connect`, `tls`, `timeout`, `status` | FR-026 |
| `last_status` | int | HTTP status of the last failure, site admins only | FR-026 |
| `created_unix`, `updated_unix` | timestamp | | |

Validation on save: scheme matches transport; host present; no userinfo, query credential or fragment; passes the outbound policy; credential only with `https` (D10). The credential is write-only: reads expose `has_credential` only.

States: *active* (`enabled` and not `admin_disabled`) → delivering or backing off; *disabled* (cursor kept, backlog grows); *removed* (row deleted, backlog dropped).

## Legal hold (`audit_legal_hold`)

| Column | Type | Meaning |
|--------|------|---------|
| `id` | int64, pk | |
| `org_id`, `org_name` | int64, string | Organization criterion; name kept for display after deletion |
| `user_id`, `user_name` | int64, string | User criterion |
| `from_unix`, `to_unix` | timestamp | Time-range criterion |
| `reason` | text, not empty | Reason or case reference |
| `placed_by_id`, `placed_by_name`, `created_unix` | | Who and when |
| `lifted_by_id`, `lifted_by_name`, `lifted_unix` | | Zero while active |

Validation: at least one criterion; `reason` non-empty; `from_unix <= to_unix` when both set; the organization or user must exist when the hold is placed.

Coverage: an event is covered when it satisfies every criterion the hold sets.

- organization: `owner_id = org_id`
- user: `actor_id = user_id` or `impersonator_id = user_id` or (`scope_type = 'user'` and `scope_id = user_id`)
- time range: `timestamp_unix` between `from_unix` and `to_unix`, an unset bound being open

State: *active* → *lifted* (terminal; the row is kept as a record).

## Audit setting (`audit_setting`)

| Key | Value | Requirement |
|-----|-------|-------------|
| `retention_days` | Integer; 0 = keep forever; otherwise not below `[audit] RETENTION_MIN_DAYS` | FR-029 |
| `sensitive_fields` | JSON list of site-admin additions, lower case | FR-010 |

Columns: `setting_key` (unique), `setting_value` (text), `updated_unix`. Absent keys fall back to `[audit] RETENTION_DAYS` and to an empty list. The built-in baseline of sensitive terms is a constant in code, always applied, and not stored.

## Service-account flag

The existing `user.type = bot` (D4). No schema change.

## Relationships

```text
audit_event.owner_id ─────────► user.id (organization or user; kept after deletion)
audit_stream_destination.owner_id ─► 0 | user.id (organization)
audit_stream_destination.cursor_event_id ─► audit_event.id
audit_legal_hold.org_id / user_id ─► user.id (kept after deletion)
audit_chain_state.head_event_id ─► audit_event.id
audit_chain_purge.from_hash / to_hash ─► audit_event.hash / prev_hash of the surviving neighbours
```

No foreign keys are declared, in line with the rest of the schema; deleting a user, organization or repository never deletes events, holds or markers.

## New actions

Registered in `models/audit/action.go`. Instance-level actions use the `system:` family; the organization variants are recorded with the organization as target so they fall into its slice.

| Action | Recorded when |
|--------|---------------|
| `system:audit:stream:add` / `update` / `remove` / `test` | Instance destination managed |
| `organization:audit:stream:add` / `update` / `remove` / `test` | Organization destination managed, including a site admin disabling it |
| `system:audit:stream:gap`, `organization:audit:stream:gap` | Undelivered events were purged |
| `system:audit:retention:update` | Retention age changed (old, new) |
| `system:audit:retention:purge` | Cleanup purged events (count, first and last timestamp) |
| `system:audit:hold:add` / `remove` | Hold placed or lifted (criteria, reason) |
| `system:audit:sensitivefields:update` | Additions changed (added, removed) |
| `system:audit:export`, `organization:audit:export` | Export started (filters) |
| `system:audit:integrity:verify` | Verification ran (verdict, range) |
| `system:audit:integrity:resume` | Chain resumed after a period without coverage (gap range) |

Further actions found missing by the completeness review (D20) are added in the same file.
