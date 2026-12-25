# Data Model: Audit Log & Compliance Streaming

Created by migration `modelmigration/v28/v356.go`. Existing columns of `audit_event` are unchanged.

## audit_event (extended) — Audit Event

| Column | Type | Notes |
|---|---|---|
| `seq` | BIGINT, unique index, default 0 | Monotonic chain sequence; 0 for pre-existing/unchained rows |
| `org_id` | BIGINT, index `(org_id, seq)` | Owning org for org/repo scopes, else 0 |
| `outcome` | VARCHAR(16), default `success` | `success`, `denied`, `failed` |
| `actor_service_account` | BOOL, default false | Actor was flagged as service account at event time |
| `prev_hash` | VARCHAR(64) | Hex SHA-256 of previous event; empty when unchained |
| `hash` | VARCHAR(64) | Hex SHA-256 over canonical fields + `prev_hash` |

Existing fields still carry actor id/name, `actor_credential` (token/runner/deploy key), scope, origin, IP, metadata, timestamp. Hashed fields: seq, action, actor id/name/credential, service-account flag, impersonator, scope type/id/name, org_id, outcome, origin, message, metadata, IP, timestamp, prev_hash. Additional indexes: `timestamp_unix` (exists), `(actor_id)` (exists), `action` (exists).

Rules: no update/delete path exists in code except retention purge; metadata is redacted and sanitized before insert; message ≤ 255 runes.

## audit_chain_state

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | Always 1 |
| `last_seq` | BIGINT | |
| `last_hash` | VARCHAR(64) | |

## audit_checkpoint — Integrity Checkpoint

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `kind` | VARCHAR(16) | `purge`, `enable` |
| `from_seq`, `to_seq` | BIGINT | Contiguous range removed (for `enable`: 0 and last pre-existing id) |
| `first_prev_hash` | VARCHAR(64) | `prev_hash` of the event at `from_seq` |
| `last_hash` | VARCHAR(64) | Hash of the event at `to_seq` |
| `created_unix` | BIGINT | |

## audit_destination — Stream Destination

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `org_id` | BIGINT, index | 0 = instance destination |
| `type` | VARCHAR(16) | `https`, `syslog` |
| `url` | VARCHAR(2048) | `https://host/path` or `tls://host:port` |
| `auth_type` | VARCHAR(16) | `none`, `bearer`, `header`, `client_cert` |
| `credential_encrypted` | TEXT | Write-only; never serialized |
| `enabled` | BOOL | |
| `cursor_seq` | BIGINT | Last delivered seq |
| `status` | VARCHAR(16) | `healthy`, `unhealthy`, `unknown` |
| `last_success_unix`, `last_attempt_unix` | BIGINT | |
| `last_error` | VARCHAR(255) | Sanitized, no credentials |
| `created_unix`, `updated_unix` | BIGINT | |

Rules: URL must be https/tls and pass the egress policy at save and each delivery; one instance destination and at most one per org (keeps UI simple). New destination starts its cursor at the current `last_seq` (no historic backfill) unless created with `from_start`.

## audit_legal_hold — Legal Hold

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `org_id` | BIGINT | Match events with this org (0 = unused) |
| `user_id` | BIGINT | Match events with this actor (0 = unused; survives user deletion) |
| `from_unix`, `to_unix` | BIGINT | Time range (0 = open) |
| `reason` | VARCHAR(255) | |
| `placed_by_id` | BIGINT | |
| `placed_unix`, `lifted_unix` | BIGINT | `lifted_unix = 0` means active |

Rules: exactly one of org, user, time range is the primary criterion (validated); never deleted, only lifted.

## Settings (system_setting keys, instance)

| Key | Default | Notes |
|---|---|---|
| `audit.retention_days` | 365 | ≥ `[audit] MIN_RETENTION_DAYS` (90) |
| `audit.sensitive_fields` | `[]` | Additions only; built-ins in code |

## user (extended)

`is_service_account` BOOL default false, admin-only change, audited as `service_account.set`.

## State transitions

- Destination: `unknown → healthy ⇄ unhealthy`; disabled stops delivery, cursor kept.
- Hold: `active → lifted` (terminal).
- Chain: `unchained (seq 0) → enable checkpoint → chained`; purge adds checkpoints and never rewrites rows.
