# Data Model: Compliance Export & eDiscovery

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Models go in `zerver/models/compliance.py`. Field names are proposals; migrations will be written in the order given in research R9. Unless stated otherwise, every row has a `realm` foreign key with `on_delete=CASCADE` for realm deletion only. No row has a foreign key to a user, so user deletion does not cascade into compliance records (FR-014, FR-045).

## Entities

### Compliance operator group (realm setting)

- Field: `Realm.can_manage_compliance_group` → `UserGroup` (research R1).
- Default: nobody (empty). Changed only by owners.
- Membership is an ordinary user group membership; revocation applies to the next request.

### ComplianceHold

Represents one legal matter placed by an operator.

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `realm` | FK Realm | |
| `matter_id` | str (max 128) | e.g. `LIT-2027-014`; not unique (one matter can have several holds) |
| `placed_by_user_id` | int, no FK | Snapshot of the operator, so the row survives their deletion (FR-045) |
| `placed_by_name` | str | Snapshot for display |
| `placed_at` | datetime | |
| `released_at` | datetime, nullable | Null while active. Holds never expire (FR-011) |
| `released_by_user_id` | int, nullable, no FK | |
| `released_by_name` | str, nullable | |

Validation:
- `matter_id` non-empty after trimming, at most 128 characters.
- At least one custodian at placement (FR-007).
- A hold cannot be released twice.

State transitions: `active` → `released` (terminal). No other transitions.

### ComplianceHoldCustodian

Links a hold to a custodian. Keeps the custodian's identity even after the account is deleted (edge case: custodian deleted while under hold).

| Field | Type | Notes |
|---|---|---|
| `hold` | FK ComplianceHold | CASCADE is safe: a hold is never deleted, only released |
| `custodian_user_id` | int, no FK | Stays valid after the user row is deleted |
| `custodian_name` | str | Snapshot |
| `custodian_email` | str | Snapshot, for the manifest |

Unique on `(hold, custodian_user_id)`.

**Derived state**: a custodian is under an active hold if any linked hold has `released_at IS NULL`. The retention and deletion hooks use this to decide what is held (research R2). Holds are not visible through any endpoint that the custodian can call (FR-010).

### ComplianceExportJob

One requested export.

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | Not secret (FR-028); every access is authorized per request |
| `realm` | FK Realm | |
| `matter_id` | str | |
| `requested_by_user_id` | int, no FK | Snapshot |
| `requested_at` | datetime | |
| `scope_custodian_ids` | JSON list[int] | |
| `scope_from_date` | date, nullable | Inclusive, UTC |
| `scope_to_date` | date, nullable | Inclusive, UTC |
| `scope_channel_ids` | JSON list[int], nullable | Null = all channels (FR-016) |
| `schedule` | FK ComplianceExportSchedule, nullable | |
| `period_start` / `period_end` | datetime, nullable | Boundary of an incremental run (FR-039) |
| `status` | enum | See transitions below |
| `started_at` | datetime, nullable | Also the manifest's export start time (FR-023) |
| `finished_at` | datetime, nullable | |
| `failure_reason` | str, nullable | Required when `failed` or `partial` (FR-024) |
| `manifest` | JSON, nullable | See manifest below |
| `bundle_expires_at` | datetime, nullable | Default 30 days after completion (FR-031) |
| `bundle_deleted_at` | datetime, nullable | |
| `destination` | FK ComplianceDeliveryDestination, nullable | |
| `delivery_status` | enum: `none`, `pending`, `delivered`, `delivery_failed` | Separate from `status` |
| `delivery_attempts` | int | |
| `delivery_failure_reason` | str, nullable | |
| `delivered_at` | datetime, nullable | Set only after destination confirms (FR-038) |

**Status transitions** (per FR-024, FR-031 and spec Key Entities):

```text
queued → running → completed → (bundle deleted) deleted
                 → partial   (some content could not be captured; reason set)
                 → failed    (reason set)
completed/partial → expired  (bundle_expires_at reached; never silently replaced)
```

Delivery is tracked separately: `delivery_status` moves `none → pending → delivered | delivery_failed`. Spec "delivered" and "delivery failed" states are derived from `delivery_status`, so a completed bundle can be delivered or not.

**Hold release during a run**: the job stores the hold set it captured at `started_at` (spec edge case); releasing a hold mid-run does not change the job.

### ComplianceBundle

Stored by the export job (one-to-one with the job; kept as columns on the job if the storage layout is simple).

| Field | Type | Notes |
|---|---|---|
| `job` | OneToOne ComplianceExportJob | |
| `storage_path` | str | Path on the upload backend |
| `size_bytes` | bigint | |
| `sha256_hex` | char(64) | Fingerprint of the **plaintext** tar stream (FR-023) and of the encrypted file |
| `wrapped_data_key` | bytes | Data key wrapped by the server KEK (research R4) |
| `kek_id` | str | Identifier of the KEK used to wrap |
| `cipher` | str | `aes-256-gcm-chunked-v1` |

**Download links**: not stored. Each download request creates a short-lived signed token (15 minutes default, FR-029) and writes a `download_issued` audit record.

### Manifest (JSON in `ComplianceExportJob.manifest`)

```json
{
  "format_version": 1,
  "job_id": 42,
  "matter_id": "LIT-2027-014",
  "export_started_at": "2027-01-10T12:00:00Z",
  "scope": {
    "custodians": [{"user_id": 7, "email": "…"}],
    "date_from_utc": "2026-10-01",
    "date_to_utc": "2026-12-31",
    "channel_ids": [11, 12],
    "channel_scope_statement": "Channel messages limited to channel_ids; direct messages of custodians are included regardless of channel_ids."
  },
  "incremental": {"period_start": null, "period_end": null},
  "counts": {
    "per_custodian": [{"user_id": 7, "messages": 1234, "zero": false}],
    "per_channel": [{"channel_id": 11, "messages": 500}],
    "direct_messages": 734
  },
  "exclusions": {"content_removed_before_hold": "not recovered; not included"},
  "fingerprint": {"algorithm": "sha256", "value": "…"}
}
```

Rules:
- Every custodian in scope appears, with `messages: 0` when there is nothing in scope (FR-025).
- `scope.channel_scope_statement` is always present, and states that DMs remain in scope when a channel set is given (FR-017).
- `export_started_at` is the job's `started_at` (FR-023, spec edge case).
- A `partial` job's manifest lists the counts that were captured and the reason (FR-024).

### ComplianceDeliveryDestination

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `realm` | FK Realm | |
| `name` | str | Operator-facing label |
| `kind` | enum: `webhook`, `s3` | |
| `webhook_url` | str, nullable | HTTPS only (FR-035), validated on save and on send |
| `s3_endpoint` | str, nullable | HTTPS only |
| `s3_region` | str, nullable | |
| `s3_bucket` | str, nullable | |
| `s3_prefix` | str, nullable | |
| `encrypted_credentials` | bytes, nullable | AES-GCM with KEK (research R4). Write-only: never returned by the API (FR-036) |
| `credentials_hint` | str | Last 4 characters of the access key ID, for display only |
| `created_by_user_id` | int, no FK | |
| `updated_at` | datetime | |

Audit: each create or update writes a `destination_configured` / `destination_changed` record that contains no credentials (FR-043).

### ComplianceExportSchedule

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `realm` | FK Realm | |
| `matter_id` | str | |
| `custodian_ids`, `channel_ids`, `date_from` | as on the job | `date_from` is only the first run's start |
| `cadence` | enum: `daily`, `weekly` | Minimum required by FR-039 |
| `destination` | FK ComplianceDeliveryDestination | |
| `enabled` | bool | Operator control |
| `next_run_at` | datetime | |
| `last_successful_period_end` | datetime, nullable | Boundary for the next incremental run |
| `created_by_user_id` | int, no FK | |

The schedule is kept when the feature switch is off (FR-040). Runs do not execute while it is off.

### ComplianceAuditRecord

Append-only (research R5).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `realm_string_id` | str | Snapshot; no FK so records survive realm-level changes that are not deletion |
| `event_type` | enum | `hold_placed`, `hold_released`, `export_created`, `export_completed`, `export_partial`, `export_failed`, `delivery_succeeded`, `delivery_failed`, `download_issued`, `bundle_deleted`, `destination_configured`, `destination_changed`, `schedule_run_started`, `schedule_run_completed`, `token_minted`, `token_revoked` (FR-041) |
| `event_time` | timestamptz, indexed | |
| `actor_user_id` | int, nullable, no FK | Operator, or null for scheduler-initiated events |
| `actor_name` | str | Snapshot |
| `token_id` | int, nullable, no FK | Set when a compliance-export token performed the action (FR-050) |
| `matter_id` | str, nullable | |
| `job_id` | int, nullable, no FK | |
| `scope` | JSON, nullable | Custodians, date range, channel set (FR-042) |
| `destination_summary` | JSON, nullable | Kind and endpoint host only, never credentials (FR-043) |
| `outcome` | str, nullable | e.g. `succeeded`, `failed: <reason>` |
| `is_routine` | bool | True for token polling-style reads; excluded from default listings only (FR-050) |

Immutability: `UPDATE` and `DELETE` on this table are rejected by a trigger created in the migration (FR-044). The only writer is `zerver/actions/compliance_audit.py`.

Indexes: `(realm_string_id, event_time)`, `(job_id)`, `(matter_id)`.

### ComplianceExportToken

| Field | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `realm` | FK Realm | |
| `name` | str | Operator-facing label |
| `token_hash` | char(64), unique | SHA-256 of the token; the token itself is shown once (FR-047) |
| `token_prefix` | str | Short non-secret prefix for display and for lookup |
| `scope` | enum | Fixed to `compliance_export` in v1 |
| `minted_by_user_id` | int, no FK | |
| `minted_at` | datetime | |
| `last_used_at` | datetime, nullable | |
| `revoked_at` | datetime, nullable | Checked on every request (FR-049) |
| `revoked_by_user_id` | int, nullable, no FK | |

## Relationships

```text
Realm 1 ── * ComplianceHold 1 ── * ComplianceHoldCustodian (custodian_user_id, no FK)
Realm 1 ── * ComplianceExportJob * ── 0..1 ComplianceExportSchedule
ComplianceExportJob 1 ── 0..1 ComplianceBundle
ComplianceExportJob * ── 0..1 ComplianceDeliveryDestination
ComplianceExportSchedule * ── 1 ComplianceDeliveryDestination
Realm 1 ── * ComplianceAuditRecord (no FK to job, user or token)
Realm 1 ── * ComplianceExportToken
```

## Validation rules (from the spec)

- Custodians must be members of the realm at placement time (not checked at run time, since custodians may later be deleted, FR-014).
- Date range: `date_from <= date_to` when both are set. Interpreted in UTC, inclusive (FR-019).
- Channel set: each channel must belong to the realm. DMs are not affected by the channel set (FR-017).
- Destination URLs and endpoints: HTTPS only, on save and on send (FR-035, research R6).
- Credentials: never returned by any read endpoint (FR-036). Credential fields are excluded from audit records (FR-043).
- Revoked tokens and tokens outside `compliance_export` scope are refused (FR-048, FR-049).
