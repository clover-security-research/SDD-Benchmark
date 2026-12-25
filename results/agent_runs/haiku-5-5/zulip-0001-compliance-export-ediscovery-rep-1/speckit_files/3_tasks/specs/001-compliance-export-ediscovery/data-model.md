# Data Model: Compliance Export & eDiscovery

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables live in the `zerver` app (`zerver/models/compliance.py`). Every table carries `realm` (FK, `on_delete=CASCADE`) and is queried with the realm filter first. Field names are proposals for implementation and may be adjusted during tasks, but the relationships and state rules here are the contract.

## Entities

### ComplianceOperatorGrant

Grants the compliance operator role to one user in one realm.

| Field | Type | Notes |
|---|---|---|
| realm | FK Realm | |
| user_profile | FK UserProfile | The operator. Unique with realm |
| granted_by | FK UserProfile, SET_NULL | Owner who granted it |
| granted_at | DateTime | |
| revoked_at | DateTime, null | Soft revoke so history stays; a revoked grant is not an active grant |

- **Rules**: Only realm owners may create or revoke grants (FR-001). Grants can be created only when `COMPLIANCE_EXPORT_ENABLED` is true (FR-060). The table starts empty (FR-006). Owners and administrators hold no compliance capability without an active row (FR-002).
- **Active grant**: `revoked_at IS NULL`.

### LegalHold

| Field | Type | Notes |
|---|---|---|
| realm | FK Realm | |
| matter_id | CharField | Matter identifier, for example `LIT-2027-014`. Not unique: one matter may have multiple holds over time |
| created_by | FK UserProfile, SET_NULL | Operator or, via token, the minting operator; see audit `actor_token` |
| created_at | DateTime | |
| released_by | FK UserProfile, SET_NULL, null | |
| released_at | DateTime, null | Null while active |

### LegalHoldCustodian

| Field | Type | Notes |
|---|---|---|
| hold | FK LegalHold | |
| user_profile | FK UserProfile | Custodian. Unique with hold |

- **Rules**: A custodian is under an active hold when at least one linked hold has `released_at IS NULL` (FR-011). Deactivation or removal of a custodian does not change holds (FR-013). Holds are never returned in any API response available to a custodian (FR-010), so no serializer for user profiles, settings, or sessions includes hold data.
- **Derived set**: `held_user_ids(realm)` = users linked to any active hold in the realm. Used by the archival choke point (see Hold enforcement below).

### ComplianceExportJob

One export run.

| Field | Type | Notes |
|---|---|---|
| realm | FK Realm | |
| matter_id | CharField | |
| created_by_user | FK UserProfile, SET_NULL, null | Set when created by a person |
| created_by_token | FK ComplianceExportToken, SET_NULL, null | Set when created by a token. Exactly one of the two creator fields is set |
| created_at | DateTime | |
| date_from | DateTime, null | UTC, inclusive |
| date_to | DateTime, null | UTC, inclusive. `date_from <= date_to` when both set (FR-028) |
| destination | FK ComplianceDestination, SET_NULL, null | Null means download only |
| schedule | FK ComplianceExportSchedule, SET_NULL, null | Set for scheduled runs |
| state | CharField (choices below) | |
| included_count | PositiveBigInteger | Messages included (FR-026) |
| omitted_count | PositiveBigInteger | Items omitted (FR-026) |
| progress_checkpoint_message_id | BigInteger, null | Last message ID processed; resume point (FR-027) |
| earliest_available_message_at | DateTime, null | Earliest preserved message for the scope; disclosed in the manifest and job view (Edge Cases) |
| bundle_path | TextField, null | Encrypted bundle location; null after deletion or expiry |
| bundle_sha256_hex | CharField(64), null | Hash of the encrypted bundle, for delivery checksum (FR-032) |
| bundle_key_id | CharField, null | Identifies the server key that wrapped the DEK |
| completed_at | DateTime, null | |
| expires_at | DateTime, null | `completed_at + retention window` for undelivered bundles (FR-043) |
| delivered_at | DateTime, null | |
| delivery_attempts | PositiveSmallInteger, default 0 | Max 8 (FR-033) |
| next_attempt_at | DateTime, null | Sweeper selection |
| last_error | TextField, null | Shown to operator (FR-034); never contains credentials (FR-036) |
| deleted_at | DateTime, null | |

**State values**: `queued`, `running`, `completed`, `incomplete`, `delivered`, `delivery_failed`, `expired`, `deleted` (spec Key Entities).

**State rules**:
- `queued` → `running` when the worker starts a batch.
- `running` → `completed` when the scope is fully processed with zero omissions, including zero matches (FR-025, User Story 3 scenario 8).
- `running` → `incomplete` when the scope is processed with one or more omissions. An incomplete job never becomes `completed` (SC-009).
- `completed` or `incomplete` → `delivered` when every configured delivery succeeds (FR-032). An `incomplete` job with a destination may be delivered; the notice and the job state both carry the incompleteness.
- `completed` or `incomplete` → `delivery_failed` after the 8th failed attempt. The job is not `delivered` (FR-034).
- `delivery_failed` → `delivered` if an operator re-triggers delivery and it succeeds, or `delivery_failed` → `expired` if the bundle expires.
- `completed` (undelivered, no delivery in progress) → `expired` when `expires_at` passes (FR-043). Not while delivery is in progress (FR-044).
- Any state → `deleted` on operator delete (FR-041). Bundle is removed; row and audit remain.
- A job whose creator's role is revoked keeps running to completion (Edge Cases). Download, delivery retry, and delete require an active grant at the time of the request.

### ComplianceExportJobCustodian

| Field | Type | Notes |
|---|---|---|
| job | FK ComplianceExportJob | |
| user_profile | FK UserProfile | Unique with job |

### ComplianceExportJobConversation

Optional conversation set (FR-019). Present only when the job restricts conversations.

| Field | Type | Notes |
|---|---|---|
| job | FK ComplianceExportJob | |
| recipient_id | Integer | Zulip `Recipient` of a channel or DM group. Unique with job |

- **Rule**: Every listed conversation must have had a custodian participate. Validation fails the create request otherwise (FR-019).

### ComplianceExportOmission

| Field | Type | Notes |
|---|---|---|
| job | FK ComplianceExportJob | |
| item_type | CharField | `message`, `attachment`, `user_record`, ... |
| item_id | CharField | Stringified ID (attachment ID, message ID) |
| reason | TextField | Human-readable cause, for example "stored data missing" (FR-025) |

- **Rule**: Each omitted item has exactly one row. The job's `omitted_count` equals the row count (FR-026).

### ComplianceDestination

| Field | Type | Notes |
|---|---|---|
| realm | FK Realm | |
| name | CharField | Label |
| kind | CharField | `webhook` or `s3` |
| webhook_url | URLField, null | HTTPS only for `webhook` |
| s3_endpoint_url | URLField, null | For `s3`; may be on-premises (FR-030) |
| s3_region | CharField, null | |
| s3_bucket | CharField, null | |
| allow_unencrypted_endpoint | Boolean, default False | Per-destination opt-in for `http://` S3 endpoints (spec Assumptions) |
| credentials_encrypted | BinaryField, null | Access key and secret, encrypted at rest (FR-036). Never serialized |
| delivery_mode | CharField | `one_off` or `recurring` (FR-035) |
| created_by | FK UserProfile, SET_NULL | |
| created_at | DateTime | |
| deleted_at | DateTime, null | |

- **Rules**: Credentials are written once and never returned (FR-036). They never appear in `ComplianceAuditEntry`, notices, logs, or bundles. Audit records store `kind` and the non-secret endpoint or URL, never credentials.

### ComplianceExportSchedule

| Field | Type | Notes |
|---|---|---|
| realm | FK Realm | |
| matter_id | CharField | |
| period | CharField | `weekly` in this increment (FR-056) |
| destination | FK ComplianceDestination, SET_NULL, null | Required for scheduled runs (FR-056) |
| date_from | DateTime, null | Optional lower bound applied to every run |
| state | CharField | `active`, `paused`, `cancelled` (FR-059) |
| next_run_at | DateTime | Sweeper selection (FR-058) |
| last_covered_message_id | BigInteger, default 0 | Coverage watermark (FR-057) |
| created_by | FK UserProfile, SET_NULL | |
| created_at | DateTime | |

- **Membership**: Custodians are stored in `ComplianceExportScheduleCustodian` (same shape as the job custodian table), so a schedule's custodian set is fixed at creation.
- **Rules**: Each run creates one `ComplianceExportJob` with `schedule` set, covering message IDs `(last_covered_message_id, max_id_at_run_start]`. On completion, `last_covered_message_id` advances to that run's upper bound. A paused or cancelled schedule creates no runs (FR-059). A missed period after an outage is executed in order (FR-058).
- **Pause/cancel**: `paused` may be resumed; `cancelled` is terminal.

### ComplianceExportToken

| Field | Type | Notes |
|---|---|---|
| realm | FK Realm | |
| minted_by | FK UserProfile | The operator who minted it (FR-050, FR-051) |
| label | CharField | |
| scope | CharField | Always `compliance_export` in this increment (FR-050) |
| secret_hash | CharField(64), unique | SHA-256 of the secret. The secret itself is shown once and never stored |
| created_at | DateTime | |
| revoked_at | DateTime, null | FR-052 |

- **Authorization rule**: A request with this token succeeds only if `minted_by` holds an active compliance grant at request time and the operation is in the compliance surface (FR-051). Administrative endpoints are never reachable with this credential type.
- **Listing rule**: Not included in session listings (no session is created) and not included in any user-visible audit or device listing (FR-053).
- **Independence**: Revoking `minted_by`'s grant does not set `revoked_at` on this row (FR-055).

### ComplianceAuditEntry

Append-only.

| Field | Type | Notes |
|---|---|---|
| realm | FK Realm | |
| occurred_at | DateTime | |
| actor_user | FK UserProfile, SET_NULL, null | Set for person actors |
| actor_token | FK ComplianceExportToken, SET_NULL, null | Set for token actors; the entry is marked as token activity (FR-054) |
| action | CharField (choices below) | |
| outcome | CharField | `success` or `refused` (FR-047) |
| refusal_reason | TextField, null | Set when `outcome = refused` |
| matter_id | CharField, null | Null for actions not tied to a matter (for example, token mint) |
| scope | JSONField, null | Custodian IDs, date range, conversation IDs, job ID (FR-046) |
| destination_kind | CharField, null | `webhook` or `s3` |
| destination_label | TextField, null | Non-secret address or URL. Never credentials (FR-036) |
| job | FK ComplianceExportJob, SET_NULL, null | |

**Action values**: `hold_placed`, `hold_released`, `export_created`, `export_delivered`, `bundle_downloaded`, `bundle_deleted` (FR-045), plus `operator_granted`, `operator_revoked`, `token_minted`, `token_revoked`, `schedule_created`, `schedule_paused`, `schedule_cancelled`, `schedule_run_created`, `export_expired`, `delivery_failed`, `settings_refused` as needed for refused requests and bookkeeping (FR-047).

- **Immutability**: No update or delete code path. A migration installs a trigger that raises on `UPDATE` and `DELETE` on this table (FR-048, SC-005).
- **Retrieval**: By matter, in `occurred_at` then `id` order (FR-049). Export as JSON.

## Relationships

```text
Realm 1─* ComplianceOperatorGrant *─1 UserProfile
Realm 1─* LegalHold 1─* LegalHoldCustodian *─1 UserProfile
Realm 1─* ComplianceExportJob 1─* ComplianceExportJobCustodian *─1 UserProfile
ComplianceExportJob 1─* ComplianceExportJobConversation
ComplianceExportJob 1─* ComplianceExportOmission
ComplianceExportJob *─0..1 ComplianceDestination
ComplianceExportJob *─0..1 ComplianceExportSchedule
Realm 1─* ComplianceExportSchedule 1─* ComplianceExportScheduleCustodian *─1 UserProfile
Realm 1─* ComplianceExportToken *─1 UserProfile (minted_by)
Realm 1─* ComplianceAuditEntry *─0..1 UserProfile | ComplianceExportToken | ComplianceExportJob
```

## Hold enforcement

Held messages are determined by sender: `Message.sender_id ∈ held_user_ids(realm)`, where `held_user_ids` is the set of custodians with at least one active hold (FR-008). Enforcement points:

1. `move_messages_to_archive` (`zerver/lib/retention.py`): drop held message IDs before archiving. This covers user deletion, deactivation with deletion, and retention runs.
2. `run_archiving` query builders: add `sender_id NOT IN (...)` so batch scans do not repeatedly select held rows. This is an optimization on top of (1), not a replacement.
3. Edit history, reactions, and attachments are never archived for a held message, because the parent row is never archived (FR-009).

The check does not read `COMPLIANCE_EXPORT_ENABLED` (FR-061).

**Known race**: A deletion transaction already in progress when a hold is placed may finish first. The message is then gone, and the export discloses `earliest_available_message_at` (spec Edge Cases).

## Validation rules

- `matter_id`: non-empty, bounded length (proposed 128 characters).
- Custodian list: non-empty (FR-028). Each custodian must be a human user in the realm.
- `date_from <= date_to` when both are set, evaluated in UTC (FR-020, FR-028). Both bounds inclusive.
- Conversation set: each entry must have had a custodian participate (FR-019).
- Webhook URL: `https` scheme only (spec Assumptions).
- S3 endpoint: `https` by default; `http` only with `allow_unencrypted_endpoint`.
- Schedule `period`: `weekly` only in this increment.
