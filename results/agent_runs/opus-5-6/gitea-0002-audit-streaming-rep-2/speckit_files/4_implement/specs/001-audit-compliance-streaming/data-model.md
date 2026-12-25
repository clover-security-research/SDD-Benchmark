# Data Model: Audit Log & Compliance Streaming

Models live in `models/audit`. The schema is added by migrations in `modelmigration/v29`, starting at the next free number (370 at the time of writing). Reasons are in [research.md](research.md).

## audit_event (extended)

Existing columns stay unchanged. New columns default to empty or zero.

| Column | Type | Notes |
|--------|------|-------|
| `uuid` | VARCHAR(36), index | Stable public identifier. Empty on legacy events. Not a unique index, because legacy rows share the empty value |
| `seq` | BIGINT, index | Chain position from 1. Zero means unprotected |
| `mac` | VARCHAR(64) | HMAC-SHA-256, hexadecimal |
| `key_id` | VARCHAR(16) | Identifies the integrity key |
| `chain_version` | INT | Version of the canonical encoding |
| `timestamp_ms` | BIGINT | Occurrence time in UTC milliseconds. `timestamp_unix` stays in step |
| `target_type`, `target_id`, `target_name` | VARCHAR(32), BIGINT, VARCHAR(255) | Defaults to the scope |
| `org_id`, `org_name` | BIGINT, VARCHAR(255) | Owning organization at the time, zero if none |
| `prev_org_id`, `prev_org_name` | BIGINT, VARCHAR(255) | Only on a completed transfer from an organization |
| `outcome` | VARCHAR(16) | `success` or `failure`. Empty on legacy events |
| `is_service_account` | BOOL | Actor's status when the event occurred |
| `is_late` | BOOL | Recorded from the spool |

**Indexes added**: `(org_id, timestamp_unix)`, `(org_id, seq)`, `(prev_org_id, seq)`, `(target_type, target_id)`, `uuid`, `seq`. All are declared on the model, or `SyncAllTables` drops them.

**Metadata** keeps its JSON object. Old and new values go under `changes`: `{"visibility": {"old": "private", "new": "public"}}`.

**Rules**
- Inserted only through `services/audit`. No update function exists. The only delete function is the purge.
- Redacted, sanitized and shortened before the MAC is computed.
- Migration sets `org_id`/`org_name` from the scope where `scope_type = 'organization'`.

## audit_chain_state (one row, id 1)

| Column | Notes |
|--------|-------|
| `chain_id` | Random UUID created on first enablement |
| `enabled` | Compliance mode as last recorded |
| `last_seq`, `last_mac`, `key_id` | Current head |
| `updated_unix` | |

## audit_chain_segment

| Column | Notes |
|--------|-------|
| `id` | |
| `kind` | `purged` or `unprotected` |
| `from_seq`, `to_seq` | For `purged` |
| `prev_mac`, `last_mac` | MAC before the range and of its last event |
| `from_id`, `to_id` | Row ids, for `unprotected` |
| `event_count`, `from_unix`, `to_unix` | |
| `purge_id` | Latest purge that extended the range |
| `key_id`, `mac` | Authenticates the row |

`purged` ranges never overlap. Adjacent ranges are merged in the transaction that extends them.

## audit_policy (one row, id 1)

| Column | Notes |
|--------|-------|
| `retention_days` | 0 keeps events forever |
| `extra_sensitive_fields` | JSON list of normalized names. Built-in names are in code |
| `org_streaming_enabled` | Default true |
| `revision` | Updated first by hold placement and by every purge batch, as their shared lock |

Validation: `retention_days` is 0 or at least `MIN_RETENTION_DAYS`.

## audit_hold

| Column | Notes |
|--------|-------|
| `id`, `reason` | Reason is required, up to 1,000 characters |
| `org_id`, `org_name` | Optional criterion |
| `user_id`, `user_name` | Optional criterion |
| `from_unix`, `until_unix` | Optional criterion, either end may be open |
| `created_by_id`, `created_by_name`, `created_unix` | |
| `lifted_unix` | Set when a due lift is recorded. Rows are never deleted |

At least one criterion is required. Criteria are combined with AND and are immutable.

| Criterion | Matches |
|-----------|---------|
| Organization | `org_id` or `prev_org_id` |
| User | `actor_id`, `impersonator_id`, target of type user, or scope of type user |
| Time | `timestamp_unix` |

## audit_pending_change

| Column | Notes |
|--------|-------|
| `id`, `kind` | `retention` or `hold_lift` |
| `hold_id` / `retention_days` | Subject or new value |
| `requested_by_id`, `requested_by_name`, `created_unix` | |
| `effective_unix` | Creation plus 7 days |
| `status` | `pending`, `applied`, `canceled` |
| `canceled_by_id`, `canceled_by_name` | |

```text
pending --(effective time reached)--> applied
pending --(any site admin cancels)--> canceled
```

At most one pending change exists per hold and one for retention. A new retention change replaces the pending one and restarts the waiting period if it shortens retention. Lengthening applies at once and cancels a pending shortening.

A due change counts as effective even while its status is still `pending`.

## audit_stream

One row per destination *configuration*.

| Column | Notes |
|--------|-------|
| `id` | |
| `org_id`, `org_name` | Zero is the site |
| `type` | `https` or `syslog_tls` |
| `address` | HTTPS URL, or `host:port` |
| `credential_encrypted` | Never returned |
| `status` | `active`, `draining`, `stopped` |
| `start_seq` | First event to send |
| `cursor_seq` | Last event acknowledged |
| `end_seq`, `drain_until_unix` | Set when draining |
| `healthy`, `failure_count`, `last_success_unix`, `last_failure_unix`, `last_error` | `last_error` is a category |
| `next_attempt_unix` | |
| `gap_count`, `gap_from_unix`, `gap_to_unix` | Undelivered events lost to retention or rejection |
| `created_unix`, `updated_unix` | |

```text
(saved) -> active -> draining -> stopped
```

- `active -> draining`: address or type changed, disabled, removed, organization deleted, or organization streaming switched off.
- `draining -> stopped`: `end_seq` delivered, or 24 hours passed. Undelivered events are counted as a gap.
- At most one `active` row per `org_id`, enforced by a lock in the saving transaction.
- Turning organization streaming on again does not restart streams. Each owner enables theirs.
- Credential handling: a change of type, host or port without a new credential clears it.

## audit_purge

| Column | Notes |
|--------|-------|
| `id`, `started_unix`, `finished_unix` | `finished_unix` zero means interrupted |
| `retention_days`, `cutoff_unix` | Policy applied |
| `event_count`, `from_unix`, `to_unix` | |

## audit_verification

| Column | Notes |
|--------|-------|
| `id`, `requested_by_id`, `requested_by_name`, `started_unix`, `finished_unix` | |
| `status` | `running`, `passed`, `failed`, `unverifiable`, `error` |
| `from_seq`, `to_seq`, `checked_count`, `unprotected_count`, `purged_count` | |
| `first_bad_seq`, `reason` | `altered`, `missing`, `inserted`, `reordered`, `truncated`, `checkpoint_mismatch` |
| `checkpoint_seq`, `checkpoint_result` | `matched`, `mismatched`, `not_comparable` |

`failed` wins over `unverifiable`, which wins over `passed`. A run left `running` by a restart becomes `error` at startup.

## user (extended)

`is_service_account BOOL NOT NULL DEFAULT false`. A column, not a user setting, because the acting user is already loaded when an event is recorded. It affects audit labels only.

## Not stored in the database

- **Event catalog**: Go code in `models/audit/action.go`. Each entry has a message, recording mode, field declarations and a compliance-only flag.
- **Checkpoint**: computed on request. See [event format](contracts/event-format.md).
- **Spool**: files under `<APP_DATA_PATH>/audit-spool`.
