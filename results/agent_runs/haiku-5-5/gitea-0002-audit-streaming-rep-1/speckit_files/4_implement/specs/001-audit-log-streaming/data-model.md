# Data Model: Audit Log & Compliance Streaming

**Feature**: `001-audit-log-streaming` | **Date**: 2026-12-24

Tables use the repository's XORM conventions (`models/audit`, `xorm` tags). Columns marked **new** need the migration in `modelmigration/` (see plan, Phase 1). Times are Unix seconds (`timeutil.TimeStamp`), as in `audit_event`.

## Audit Event (`audit_event`, existing, extended)

| Field | Type | Status | Notes |
|---|---|---|---|
| `id` | bigint pk | existing | Unique identifier; exported as `id` (FR-021) |
| `sequence` | bigint, unique | **new** | Commit-ordered number; set only in compliance mode, NULL before enablement |
| `action` | varchar, indexed | existing | Catalog action |
| `actor_id`, `actor_name`, `actor_credential` | | existing | Credential is identity only, never a secret |
| `impersonator_id`, `impersonator_name` | | existing | Admin acting as the actor (FR-005) |
| `scope_type`, `scope_id`, `scope_name` | | existing | Affected entity |
| `organization_id` | bigint, indexed with `timestamp_unix` | **new** | Owning organization, 0 for none (FR-012, decision 4) |
| `origin`, `ip_address`, `message` | | existing | `message` is VARCHAR(255) |
| `metadata` | LONGTEXT JSON | existing | Redacted before storage (FR-008) |
| `timestamp_unix` | bigint, indexed | existing | |
| `prev_hash` | char(64) NULL | **new** | Hash of the previous hashed event; NULL outside the chain |
| `hash` | char(64) NULL | **new** | SHA-256 over the stored columns in a fixed order (decision 6) |

**Constraints**: No update or delete through any interface, except the retention cleanup (FR-016). `sequence` is unique when set.

**Indexes**: keep `(action)`, `(actor_id)`, `(scope_type, scope_id)`, `(origin)`, `(timestamp_unix)`. Add `(organization_id, timestamp_unix)` and the unique `(sequence)`.

**Validation**: `metadata` must be JSON after redaction. `action` must exist in the catalog.

## Audit Chain Head (`audit_chain_head`, **new**)

| Field | Type | Notes |
|---|---|---|
| `id` | int pk | Always 1 |
| `last_sequence` | bigint | Last claimed sequence; claimed with a conditional `UPDATE` in the event's transaction (decision 6) |
| `last_hash` | char(64) NULL | Hash of the last hashed event |

**State**: `last_sequence` only increases. A rollback of the event's transaction also rolls back the claim, so there are no sequence gaps from failed actions.

## Stream Destination (`audit_stream_destination`, **new**)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `owner_type` | varchar | `site` or `organization` |
| `owner_id` | bigint | 0 for site; unique with `owner_type` (one per owner, FR-017, FR-018) |
| `transport` | varchar | `https` or `syslog` |
| `address` | varchar | Host, port and path. Checked against the egress policy on save and before each delivery (FR-025) |
| `credential_encrypted` | text NULL | HTTPS bearer value, encrypted with the instance secret key; write-only (FR-024) |
| `enabled` | bool | |
| `cursor_sequence` | bigint | Highest sequence delivered; starts at the highest sequence when created (decision 7) |
| `last_success_unix` | bigint NULL | Time of the last successful delivery (FR-026) |
| `stalled_since_unix` | bigint NULL | Set after 24 hours without success; retries stop until re-enabled |
| `last_probe_unix` | bigint NULL | Last health probe (FR-026) |
| `last_error` | text | Last delivery or probe error, with credentials removed |
| `created_unix`, `updated_unix`, `updated_by` | | |

**State transitions**:
- `enabled` ⇄ `disabled` (admin action)
- `active` → `stalled` after 24 hours of failed delivery (automatic)
- `stalled` → `active` on re-enable or credential replacement (admin action)

**Derived values** (not stored): `undelivered = count(events where sequence > cursor_sequence)`.

## Legal Hold (`audit_legal_hold`, **new**)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `scope_type` | varchar | `organization`, `user` or `time_range` |
| `organization_id` | bigint NULL | Set when `scope_type = organization` |
| `user_id` | bigint NULL | Set when `scope_type = user` |
| `from_unix`, `to_unix` | bigint NULL | Set when `scope_type = time_range`; `from < to` |
| `description` | varchar(255) | Required (FR-029) |
| `created_by`, `created_unix` | | Admin who placed it |
| `lifted_by`, `lifted_unix` | NULL until lifted | |

**Rules**:
- Exactly one target field is set, matching `scope_type`.
- A hold is active while `lifted_unix` is NULL. Lifting is one-way (FR-030).
- An event is covered when: `organization` holds match `organization_id` on the event; `user` holds match the event's actor, impersonator, or user-scope target; `time_range` holds match `timestamp_unix` within bounds.

## Purge Record (`audit_purge_record`, **new**)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `purged_unix` | bigint | When the cleanup ran (FR-031) |
| `cutoff_unix` | bigint | Events before this time were eligible |
| `removed_count` | bigint | Events removed |

**Rule**: Written only by a cleanup that removed at least one event (FR-031 applies to every cleanup that removes events; a no-op cleanup writes nothing).

## Sensitive-Field Rule (`audit_sensitive_field`, **new**)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `name` | varchar(255) unique | Stored lowercase |
| `created_by`, `created_unix` | | |

**Built-in rules** are in code and not in the table: `password`, `token`, `secret`, `private_key`, `api_key`, `passphrase`, `authorization`. The table holds admin additions only. Built-in rules cannot be removed (FR-010).

## Service Account Flag (`audit_service_account`, **new**)

| Field | Type | Notes |
|---|---|---|
| `user_id` | bigint pk | One row per flagged user |
| `flagged_by`, `flagged_unix` | | Flag changes are also recorded as events (FR-037) |

## Runtime Settings (existing `system` settings store, keys added)

| Key | Value | Notes |
|---|---|---|
| `audit.retention_days` | integer | 0 keeps events forever. Default 365 in compliance mode (decision 9, **Confirm**) |
| `audit.chain_enabled` | bool | Default true in compliance mode (FR-032) |

**Ini (not runtime)**: `[audit] COMPLIANCE_ENABLED`, default `false` (FR-038, decision 10).

## Entity relationships

- `audit_event.organization_id` → `organization.id` (no foreign key constraint; events outlive the organization, spec edge case)
- `audit_stream_destination.owner_id` → `organization.id` when `owner_type = organization`
- `audit_legal_hold.organization_id`, `user_id` → the matching entity (no constraint; a hold survives deletion of its user, spec edge case)
- `audit_service_account.user_id` → `user.id`

## Migration plan (summary)

1. Add columns to `audit_event`: `sequence`, `organization_id`, `prev_hash`, `hash`; add indexes.
2. Backfill `organization_id` for existing `repository` and `organization` scope rows (batched).
3. Create `audit_chain_head` (single row inserted at first use), `audit_stream_destination`, `audit_legal_hold`, `audit_purge_record`, `audit_sensitive_field`, `audit_service_account`.
4. Migration tests: `make test-migration`.

Each migration step is a new numbered migration after 369, in `modelmigration/` (decision: the next migration id is 370).
