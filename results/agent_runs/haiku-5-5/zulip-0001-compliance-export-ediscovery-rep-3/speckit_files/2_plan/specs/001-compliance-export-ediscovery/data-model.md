# Data Model: Compliance Export & eDiscovery

**Feature**: `001-compliance-export-ediscovery` | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Models live in a new `zerver/models/compliance.py`, with the audit extension in `zerver/models/realm_audit_logs.py` and the preservation link in `zerver/models/messages.py` next to `ArchiveTransaction`. All tables are realm-scoped. Every query filters on `realm_id` before any other predicate (FR-006).

Naming follows the existing models: `CamelCase` class names, `snake_case` fields, and `on_delete` chosen explicitly.

## Entities

### ComplianceHold (Legal Hold)

| Field | Type | Notes |
|-------|------|-------|
| `id` | AutoField | |
| `realm` | FK Realm | |
| `matter` | CharField(max_length=64) | Matter identifier such as `LIT-2027-014`. Free text, validated for length and charset. |
| `created_by` | FK UserProfile, `on_delete=PROTECT` | Operator who placed the hold. Protected so the actor is never lost. |
| `placed_at` | DateTimeField | FR-011: shown to counsel as preservation coverage start. |
| `released_at` | DateTimeField, null | Null while active. |
| `released_by` | FK UserProfile, null, `on_delete=PROTECT` | |

**Constraints**: Index `(realm, released_at)`. Hold is active iff `released_at IS NULL`.

**Lifecycle**: `active` → `released`. Release is one-way. A released hold cannot be reactivated, and a new hold is created instead (keeps the audit story simple).

### ComplianceHoldCustodian

| Field | Type | Notes |
|-------|------|-------|
| `hold` | FK ComplianceHold, `on_delete=CASCADE` | |
| `custodian` | FK UserProfile, `on_delete=PROTECT` | FR-015: deactivation does not remove the row. Users are deactivated, never hard-deleted while a hold exists. |

**Constraints**: Unique `(hold, custodian)`. Index on `custodian` for the "is under an active hold" lookup used by deletion, retention, and vacuum.

**Derived rule**: A user is a custodian under hold iff a `ComplianceHoldCustodian` row exists whose hold has `released_at IS NULL`. This is the only definition used by the deletion, retention, and vacuum code (FR-008, FR-014).

### LegalHoldPreservation

Added to `zerver/models/messages.py` alongside `ArchiveTransaction`.

| Field | Type | Notes |
|-------|------|-------|
| `archive_transaction` | FK ArchiveTransaction, `on_delete=CASCADE` | |
| `custodian` | FK UserProfile, `on_delete=PROTECT` | Held sender whose messages this transaction contains. |

**Constraints**: Unique `(archive_transaction, custodian)`. Index on `custodian`.

**Use**: `clean_archived_data` skips any `ArchiveTransaction` that has a `LegalHoldPreservation` row whose custodian is currently under hold (research §1). When the hold is released, the row stops blocking vacuum, which satisfies FR-014.

### ComplianceExportJob

| Field | Type | Notes |
|-------|------|-------|
| `id` | AutoField | Sequential is allowed (FR-006 forbids relying on secrecy). |
| `realm` | FK Realm | |
| `matter` | CharField(max_length=64) | Matter identifier, copied from the hold or schedule. |
| `created_by` | FK UserProfile, `on_delete=PROTECT` | |
| `schedule` | FK ComplianceExportSchedule, null, `on_delete=SET_NULL` | Null for one-off jobs. |
| `date_from` | DateTimeField, null | Inclusive, UTC (FR-016). Null means no lower bound. |
| `date_to` | DateTimeField, null | Inclusive, UTC. Null means no upper bound. |
| `channel_ids` | JSONField, null | Null means no channel set (FR-018). |
| `state` | PositiveSmallIntegerField | See state machine below. |
| `progress` | JSONField | Chunk counters: `{"messages_done": n, "conversations_done": n}`. Visible to the operator (edge case). |
| `failure_reason` | TextField, null | Required when `state = failed` (FR-022). |
| `manifest` | JSONField, null | Scope actually used, per-custodian and per-conversation counts, checksum per part (FR-020). Survives deletion (FR-037). |
| `bundle_storage_key` | TextField, null | Null after the bundle is removed. |
| `bundle_sha256` | CharField(max_length=64), null | |
| `bundle_wrapped_key` | BinaryField, null | Per-job data key, wrapped by the server key (research §6). |
| `destination` | FK ComplianceDeliveryDestination, null, `on_delete=PROTECT` | |
| `delivery_state` | PositiveSmallIntegerField | `not_requested`, `pending`, `delivered`, `delivery_failed` (FR-030, FR-032). |
| `date_created`, `date_started`, `date_completed` | DateTimeField | |
| `expires_at` | DateTimeField, null | Set on completion. Undelivered bundles expire after the configured window (FR-036). |
| `date_deleted` | DateTimeField, null | Job record kept for audit (FR-025). |

**Job states** (`state`): `queued`, `running`, `completed`, `failed`, `expired`, `deleted`.

**Transitions**:
- `queued` → `running` (queue worker picks it up)
- `running` → `completed` (every in-scope item captured, manifest written)
- `running` → `failed` (any item cannot be captured; `failure_reason` set; no bundle is presented as complete)
- `completed` → `expired` (undelivered and past `expires_at`; bundle removed)
- `completed` → `deleted` (operator delete; delivery stopped, bundle removed, audit written)
- `failed` → `deleted`
- `expired` → `deleted`

**Delivery states** (`delivery_state`), independent of job state:
- `not_requested` → `pending` → `delivered` (after destination confirms and checksum matches)
- `pending` → `delivery_failed` (retries exhausted; operator notified)
- `delivered` → bundle removed from product storage (FR-037); job and manifest stay.

A job cannot be `completed` and presented as full while `delivery_state` is `pending` for a destination that was requested. The download link is still issued, because the operator may need the bundle while delivery is pending.

### ComplianceExportJobCustodian

| Field | Type | Notes |
|-------|------|-------|
| `job` | FK ComplianceExportJob, `on_delete=CASCADE` | |
| `custodian` | FK UserProfile, `on_delete=PROTECT` | |
| `message_count` | PositiveIntegerField, default 0 | FR-020 per-custodian count. A zero count is valid (User Story 3, scenario 6). |

**Constraints**: Unique `(job, custodian)`.

### ComplianceExportSchedule

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK Realm | |
| `matter` | CharField(max_length=64) | |
| `created_by` | FK UserProfile, `on_delete=PROTECT` | |
| `custodian_ids` / `channel_ids` | JSONField | Scope, fixed at creation. Changes create a new schedule (keeps scope stable for audit). |
| `interval` | PositiveSmallIntegerField | Initially `weekly` only (FR-033 example). |
| `destination` | FK ComplianceDeliveryDestination, null, `on_delete=PROTECT` | |
| `state` | PositiveSmallIntegerField | `active`, `paused`, `stopped`, `deleted` (spec Key Entities). |
| `last_successful_run_at` | DateTimeField, null | Watermark for "content created since the previous successful run" (FR-033). |
| `next_run_at` | DateTimeField, null | |

**Rules**: `stopped` is set automatically when no active hold remains on `matter` (FR-034). Creating runs requires `state = active`.

### ComplianceDeliveryDestination

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK Realm | |
| `kind` | PositiveSmallIntegerField | `webhook` or `s3`. |
| `address` | URLField / CharField | Webhook URL (HTTPS only, FR-027) or S3 endpoint URL. |
| `region` | CharField(max_length=64), null | S3 only (FR-026). |
| `bucket` | CharField, null | S3 only. |
| `credential_ciphertext` | BinaryField, null | Encrypted with the server key (research §6, FR-028). Never returned. |
| `credential_hint` | CharField(max_length=8), null | Last 4 characters only, for display. |
| `created_by` | FK UserProfile, `on_delete=PROTECT` | |
| `deactivated_at` | DateTimeField, null | Soft delete, so jobs that reference it stay valid for audit. |

**Validation rules**:
- `kind = webhook` and scheme is not `https` → refused on save (FR-027).
- Host resolves to a private, loopback, link-local, or unspecified address and `COMPLIANCE_ALLOW_PRIVATE_DESTINATIONS` is false → refused on save (FR-029). Delivery-time enforcement is in the outbound proxy (research §5).
- Credential fields are write-only. Responses carry `credential_hint` only (FR-028).

### ComplianceDeliveryAttempt

| Field | Type | Notes |
|-------|------|-------|
| `job` | FK ComplianceExportJob, `on_delete=CASCADE` | |
| `attempt_number` | PositiveSmallIntegerField | |
| `started_at`, `finished_at` | DateTimeField | |
| `next_attempt_at` | DateTimeField, null | Set when a retry is scheduled (FR-030 increasing waits). |
| `succeeded` | BooleanField | |
| `error` | TextField, null | Destination rejection reason (edge case: rejected upload). |

**Constraints**: Unique `(job, attempt_number)`. Each rejection is one failed attempt.

### ComplianceDownloadLink

| Field | Type | Notes |
|-------|------|-------|
| `job` | FK ComplianceExportJob, `on_delete=CASCADE` | Bound to one job (FR-031). |
| `purpose` | PositiveSmallIntegerField | `operator_download` (15 minutes, FR-024) or `webhook_fetch` (configurable window). |
| `recipient` | FK UserProfile, null | Set for `operator_download`; the link works only for this user (FR-024). |
| `token_sha256` | CharField(max_length=64) | Only the digest is stored. |
| `expires_at` | DateTimeField | |
| `revoked_at` | DateTimeField, null | Set when the job is deleted or expires. |

**Constraints**: Unique `token_sha256`.

### ComplianceCredential (Automation Credential)

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK Realm | |
| `minted_by` | FK UserProfile, `on_delete=PROTECT` | FR-041 attribution. Must be a compliance operator at mint time. |
| `label` | CharField(max_length=128) | |
| `token_sha256` | CharField(max_length=64) | Only the digest is stored. |
| `status` | PositiveSmallIntegerField | `active` or `revoked`. |
| `expires_at` | DateTimeField, null | Null means no expiry (FR-042). |
| `revoked_at` | DateTimeField, null | Checked on every request (FR-043). |
| `last_used_at` | DateTimeField, null | |

**Rules**: Credential requests are authorized only for compliance endpoints (FR-044). Each use writes an audit record.

### Audit Record (RealmAuditLog extension)

No new table. New `AuditLogEventType` values in `zerver/models/realm_audit_logs.py`, one for each FR-038 action (for example `COMPLIANCE_HOLD_PLACED`, `COMPLIANCE_HOLD_RELEASED`, `COMPLIANCE_EXPORT_CREATED`, `COMPLIANCE_EXPORT_COMPLETED`, `COMPLIANCE_EXPORT_FAILED`, `COMPLIANCE_DELIVERY_ATTEMPTED`, `COMPLIANCE_DELIVERY_SUCCEEDED`, `COMPLIANCE_DELIVERY_FAILED`, `COMPLIANCE_BUNDLE_DOWNLOADED`, `COMPLIANCE_BUNDLE_DELETED`, `COMPLIANCE_BUNDLE_EXPIRED`, `COMPLIANCE_SCHEDULE_*`, `COMPLIANCE_CREDENTIAL_MINTED`, `COMPLIANCE_CREDENTIAL_REVOKED`, `COMPLIANCE_ROLE_GRANTED`, `COMPLIANCE_ROLE_REVOKED`, `COMPLIANCE_CREDENTIAL_USED`).

| `extra_data` key | Content |
|------------------|---------|
| `matter` | Matter identifier, when applicable. |
| `scope` | Custodians, date range, channel set. |
| `destination_id` | Never includes credentials (FR-038). |
| `outcome` | Success or failure reason. |
| `credential_id`, `minted_by_id` | Set for automation-credential actions (FR-041). |
| `job_id`, `hold_id`, `schedule_id` | Related objects. |

Records are append-only. No compliance endpoint edits or deletes them (FR-039). Realm audit logs are not hard-deleted by compliance actions.

**Index**: `(realm_id, event_type, event_time)` on `RealmAuditLog`. Matter filtering uses a JSON key lookup on `extra_data`. Measure it on a seeded fixture before deciding whether a dedicated index on `matter` is needed (research §8).

### Realm setting

| Field | Notes |
|-------|-------|
| `Realm.can_use_compliance_group` (group-valued setting) | Points at the compliance operator `NamedUserGroup`, created empty at realm creation (FR-001). `can_manage_group` is Owners (research §7). |

## Relationships

```text
Realm 1─* ComplianceHold 1─* ComplianceHoldCustodian *─1 UserProfile
ArchiveTransaction 1─* LegalHoldPreservation *─1 UserProfile
Realm 1─* ComplianceExportJob *─1 ComplianceExportSchedule (optional)
ComplianceExportJob 1─* ComplianceExportJobCustodian *─1 UserProfile
ComplianceExportJob *─1 ComplianceDeliveryDestination (optional)
ComplianceExportJob 1─* ComplianceDeliveryAttempt
ComplianceExportJob 1─* ComplianceDownloadLink
Realm 1─* ComplianceCredential *─1 UserProfile (minted_by)
Realm 1─* ComplianceExportSchedule *─1 ComplianceDeliveryDestination (optional)
```

## Validation rules from requirements

| Rule | Source |
|------|--------|
| Date boundaries are inclusive and stored in UTC. | FR-016 |
| `channel_ids` must be channels in the same realm. | FR-006, FR-018 |
| Custodians must be members of the same realm. | FR-006 |
| Job with `state = failed` requires `failure_reason`. | FR-022 |
| No `completed` job without every in-scope item captured. | FR-022 |
| Webhook destination must be HTTPS. | FR-027 |
| Destination credentials are never returned. | FR-028 |
| Download link lifetime is 15 minutes for operators. | FR-024 |
| Released hold cannot be reactivated. | FR-007, FR-014 |
| Revoked credential is refused on next use. | FR-043 |

## State transitions summary

- **Hold**: `active` → `released` (one-way).
- **Export job**: see state machine above.
- **Delivery**: `not_requested` → `pending` → `delivered` | `delivery_failed`.
- **Schedule**: `active` ↔ `paused`; `active` or `paused` → `stopped` (no active hold) → `deleted`.
- **Credential**: `active` → `revoked` (one-way).
