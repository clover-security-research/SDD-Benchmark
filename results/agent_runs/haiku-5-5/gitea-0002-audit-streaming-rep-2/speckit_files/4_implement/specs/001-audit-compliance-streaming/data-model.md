# Data Model: Audit Log & Compliance Streaming

Tables use the repository's XORM conventions (`models/audit`, `pk autoincr`, `INDEX`, `timestamp_unix`). Migration 370 creates them. Nothing here is written when `[audit] COMPLIANCE_ENABLED` is off, except that the columns exist and stay empty.

## Changed: `audit_event`

| Column | Type | Notes |
|---|---|---|
| `organization_id` | BIGINT, INDEX | New. Organization the event belongs to, set at record time: the org for organization-scoped events, and the owner for repository events when that owner is an organization. Zero otherwise. Not rewritten on repository transfer. |
| `prev_hash` | VARCHAR(64), nullable | New. Hash of the previous event in the chain. Empty when the event is not chained. |
| `hash` | VARCHAR(64), nullable | New. SHA-256 hex over the canonical event fields and `prev_hash`. Empty when not chained. |

Existing columns are unchanged. Redacted values are stored in `metadata` and `message` as `***`.

**Validation rules**
- `organization_id` is set only for events whose scope is an organization or a repository owned by one.
- `prev_hash` and `hash` are both set or both empty.
- An event is never updated or deleted by a product interface (FR-050). The only delete path is the retention purge, which honours holds.

## New: `audit_stream_destination`

| Field | Type | Notes |
|---|---|---|
| `id` | BIGINT pk | |
| `owner_id` | BIGINT, UNIQUE(owner) | Organization ID, or `0` for the site-wide destination. One row per owner. |
| `type` | VARCHAR(16) | `https` or `tls_syslog`. |
| `address` | VARCHAR(2048) | `https://` URL or `host:port` for syslog. Plain `http://` and `tcp://` are refused on save. |
| `credential_header` | VARCHAR(128), nullable | Header name for HTTPS credentials. Empty for syslog. |
| `credential_encrypted` | TEXT, nullable | `modules/secret` ciphertext. Never returned to the UI after save. |
| `enabled` | BOOL | Set to false to pause delivery without deleting the destination. |
| `cursor_event_id` | BIGINT | Highest `audit_event.id` delivered or parked. Starts at the max id when the destination is created (FR-017). |
| `health` | VARCHAR(16) | `unknown`, `healthy`, `unhealthy`. |
| `last_success_unix` | BIGINT | Time of the last successful batch. |
| `last_error` | VARCHAR(512) | Last error text, with credentials removed. |
| `undeliverable_count` | BIGINT | Events counted as undeliverable after the 72-hour window. |
| `lost_count` | BIGINT | Events purged by retention or a hold change before delivery (D2). |
| `late_skipped_count` | BIGINT | Events skipped after the 30-second wait for a missing id (D2). |
| `lease_owner` | VARCHAR(255) | Instance holding the delivery lease. |
| `lease_until_unix` | BIGINT | Lease expiry. |
| `created_unix`, `updated_unix` | BIGINT | |

**Validation rules**
- `type` is one of the two allowed values (FR-010).
- `address` passes `policy.CheckHost` at save and at every connection (FR-018).
- `credential_encrypted` is required for HTTPS only when a credential header is set.
- At most one destination per owner (site or one organization). Site and organization destinations are independent (FR-016).

**State transitions**
- `health`: `unknown` → `healthy` on first success; `healthy` ↔ `unhealthy` on each health check or batch result.
- Removing a destination deletes its row and its parked events; it does not touch `audit_event`.

## New: `audit_stream_parked`

| Field | Type | Notes |
|---|---|---|
| `id` | BIGINT pk | |
| `destination_id` | BIGINT, INDEX | |
| `event_id` | BIGINT | `audit_event.id` that the receiver rejected. |
| `attempts` | INT | |
| `next_attempt_unix` | BIGINT, INDEX | |
| `last_error` | VARCHAR(512) | |

**Rules**: a row is removed when the event is delivered, or when the event is older than 72 hours. In the second case the destination's `undeliverable_count` is incremented (Edge Cases, Assumptions "Retry window").

## New: `audit_legal_hold`

| Field | Type | Notes |
|---|---|---|
| `id` | BIGINT pk | |
| `kind` | VARCHAR(16) | `organization`, `user` or `time_range`. |
| `target_id` | BIGINT, nullable | Organization ID or user ID for those kinds. |
| `start_unix`, `end_unix` | BIGINT, nullable | Bounds for `time_range`. |
| `created_unix` | BIGINT | |
| `created_by` | BIGINT | Site admin who placed the hold. |
| `lifted_unix` | BIGINT, default 0 | Zero while active. |
| `lifted_by` | BIGINT, nullable | |

**Rules**
- An event is covered when it matches an active hold: `organization` matches `organization_id`; `user` matches `actor_id`; `time_range` matches `timestamp_unix` within bounds.
- Holds may overlap. Lifting a hold does not release events that another active hold covers (FR-033).
- A hold with no matching events is valid and has no effect (Edge Cases).

## New: `audit_purge_range`

| Field | Type | Notes |
|---|---|---|
| `id` | BIGINT pk | |
| `first_event_id`, `last_event_id` | BIGINT | Contiguous range of deleted ids. |
| `purged_unix` | BIGINT | |

**Rules**: written by the purge for every contiguous run it deletes from a chained region. Validation accepts a link across a range (see research.md section 12). Holes not covered by a range are reported as the first break.

## New: `audit_chain_state`

| Field | Type | Notes |
|---|---|---|
| `id` | BIGINT pk (always `1`) | Single row. |
| `enabled` | BOOL | Mirrors the site tamper-evidence setting. |
| `enabled_unix` | BIGINT | Start of the chain. Events before this are not covered (Assumptions). |
| `head_hash` | VARCHAR(64) | Hash of the most recent chained event. Empty at enable. |
| `version` | INT | Optimistic version for the row (MSSQL path). |

**State transitions**
- `enabled = false` → `true`: writes the head row and an `audit_chain_enabled` event in one transaction.
- `enabled = true` → `false`: stops chaining new events. The enable and disable actions are both recorded.

## New: `audit_service_account`

| Field | Type | Notes |
|---|---|---|
| `user_id` | BIGINT pk | The flagged account. |
| `flagged_unix` | BIGINT | |
| `excluded_count` | BIGINT | Routine events not recorded since the flag was set (FR-072). |

**Rules**: a row exists only while the account is flagged. Unflagging deletes the row and the count is no longer shown, but the flag change is recorded as an audit event before deletion.

## Settings in `system_setting` (`models/system`)

| Key | Value | Default when absent |
|---|---|---|
| `audit.retention_days` | integer; `0` means forever | Config `RETENTION_DAYS` (365 when the feature is on and unset) |
| `audit.tamper_evidence` | `true` / `false` | `false` |
| `audit.sensitive_fields` | JSON array of field names | `["password","token","secret","private_key","api_key"]` |

**Rules**: changes are recorded as audit events (FR-060). Retention and the sensitive-field list apply to events recorded after the change (FR-042).

## Entity relationships

```text
audit_event (1) ──── prev/next via prev_hash = hash ──── audit_event
audit_event (n) ──── covered by ──── audit_legal_hold (n)
audit_event (n) ──── delivered via cursor ──── audit_stream_destination (1)
audit_stream_destination (1) ──── parks ──── audit_stream_parked (n)
audit_event range removed ──── recorded in ──── audit_purge_range (n)
user (1) ──── optional flag ──── audit_service_account (0..1)
audit_chain_state (1) ──── head of ──── audit_event chain
```

## Indexes

- `audit_event(organization_id, timestamp_unix)`: org scope listing and purge predicate.
- `audit_event(actor_id, timestamp_unix)`: user holds and actor filter.
- `audit_stream_destination(owner_id)`: unique; one per owner.
- `audit_stream_parked(destination_id, next_attempt_unix)`: retry scan.
- `audit_legal_hold(kind, target_id, lifted_unix)`: purge predicate lookups.

Declare indexes in the model tags as well as the migration, because `SyncAllTables` drops indexes absent from the model (AGENTS.md backend guidelines, XORM gotchas).
