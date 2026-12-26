# Data Model: Compliance Export & eDiscovery

New models live in `zerver/models/compliance.py`. All new tables go in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES`. Decisions (R#) refer to [research.md](./research.md).

"Plain ID" means an integer column without a foreign key, used where the record must outlive what it refers to.

## Changes to existing models

| Model | Change | Notes |
|---|---|---|
| `Realm` | `compliance_export_enabled` Boolean, `default=False, db_default=False` | Set only by management command (R18) |
| `Realm` | `can_manage_compliance_group` FK to `UserGroup`, `RESTRICT` | Default Nobody. Three migrations: add nullable, backfill, `NOT NULL` (R1) |
| `ArchiveTransaction` | `acting_user` FK to `UserProfile`, null, `SET_NULL` | Who deleted; null means automatic or unknown (R3) |
| `ArchiveTransaction` | `legal_hold_retained` Boolean, `default=False, db_default=False` | Excluded from all restores |
| `ArchiveTransaction` | `hold_evaluated_at` DateTime, null | Skips needless re-checks |
| `GroupPermissionSetting` (dataclass) | `require_direct_members: bool = False` | Sent in `server_supported_permission_settings`; needs an API changelog entry |

## Holds and preserved content

### LegalHold

| Field | Type | Rules |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `matter_id` | Text, max 100 | Required, trimmed, no control characters |
| `placed_by_user_id`, `placed_by_name` | plain ID, text | |
| `placed_at` | DateTime | |
| `released_by_user_id`, `released_by_name`, `released_at` | nullable | Set once, together |

Index: partial on `realm` where `released_at IS NULL`; `(realm, matter_id)`.

**States**: `active` → `released` (final). Nothing else can change (FR-015).

**Effective** = `released_at IS NULL OR released_at > now - ARCHIVED_DATA_VACUUMING_DELAY_DAYS`. Preservation uses *effective*. Organization erasure, schedules and listings use *active*.

**Rules**: at least one custodian. If a custodian can manage compliance, the request must acknowledge it. An operator cannot release a hold that names them.

### LegalHoldCustodian

`hold` FK CASCADE; `realm` FK (denormalized for the hook lookup); `user_profile` FK `UserProfile`, CASCADE. Unique `(hold, user_profile)`; index `(realm, user_profile)`.

Account deletion keeps the `UserProfile` row, so this FK survives. Custodians may be active, deactivated, already deleted, or bots. They must belong to the realm.

### CustodianSnapshot

`realm` FK; `user_profile` FK; `kind` (`custodian`, `participant`); `reason` (`hold_placed`, `profile_changed`, `account_deleted`); `created_at`; `data` JSON (allowlisted fields only); `avatar_key` nullable, in compliance storage. Index `(realm, user_profile, created_at)`.

`participant` snapshots hold only name and email.

### PreservedAttachment

`realm` FK; `path_id` Text unique; `original_attachment_id` plain ID; `file_name`, `size`, `content_type`, `create_time`; `owner` FK `UserProfile`; `preserved_at`; `reason` (`file_deleted`, `link_removed`, `hold_placed`); `pending_review` Boolean.

### PreservedAttachmentMessage

`attachment` FK CASCADE; `message_id` plain ID; `removed_at` nullable. Unique `(attachment, message_id)`.

### PreservedReaction

`realm` FK; `message_id` plain ID; `user_profile` FK; `emoji_name`, `emoji_code`, `reaction_type`; `removed_at`. Index on `message_id`. Not unique, since a reaction can be added and removed repeatedly.

### PreservedUserMessage

`realm` FK; `user_profile` FK; `message_id` plain ID; `flags` BigInteger; `reason` (`moved`, `channel_merged`, `account_deleted`). Unique `(user_profile, message_id)`.

**Lifecycle of all `Preserved*` and `CustodianSnapshot` rows**: created only while an effective hold covers the item. A daily task deletes those no longer covered by any effective hold, and deletes a stored file only when no `Attachment` or `ArchivedAttachment` row still uses the path.

## Exports

### ComplianceExport

| Field | Type | Rules |
|---|---|---|
| `realm` | FK CASCADE | |
| `matter_id` | Text, max 100 | Required |
| `requested_by_user_id`, `requested_by_name` | plain ID, text | Never changes |
| `responsible_operator` | FK `UserProfile`, SET_NULL | Changes on takeover |
| `token` | FK `ComplianceToken`, null, SET_NULL | |
| `schedule` | FK `ComplianceSchedule`, null, SET_NULL | |
| `idempotency_key` | Text, null | Unique `(realm, idempotency_key)` |
| `scope` | JSON | `custodian_ids`, `start`, `end`, `channel_ids` or null, `include_direct_messages`, `mode` |
| `status` | SmallInt | see below |
| `attempts`, `lease_expires_at`, `lease_owner` | | R11. `lease_owner` is random, and also the storage key of the file being written, so partial files can be found and removed |
| `cutoff_time`, `cutoff_message_id` | nullable | Fixed when first started; kept on retry of the same attempt series |
| `progress` | JSON | Phase, processed and total counts |
| `counts`, `exceptions_count`, `failure_code` | | Shown to operators |
| `exceptions_sample` | JSON | The first 100 exceptions, for the API. The manifest has all of them |
| `requested_at`, `started_at`, `completed_at`, `expires_at`, `deleted_at` | DateTime | |

**Scope rules**, all checked before a row is created (FR-019, FR-028): matter present; at least one custodian; all custodian and channel IDs exist in the realm, archived channels allowed, unknown IDs listed in the error; `start` and `end` have time zones and `start < end`; message time satisfies `start <= date_sent < end`. `channel_ids: []` with direct messages excluded is rejected because it could match nothing.

**States**:

```text
queued ──> running ──> complete ──────────────┐
  │          │  ├────> completed_with_exceptions ──> expired
  │          │  └────> failed ──(retry)──> queued
  │          └──(lease expired, attempts left)──> queued
  ├──> paused <── running        (operator lost the role, or compliance disabled)
  │       └──(resume by an operator)──> queued
  └──> deleted    (allowed from every state; stops running work)
```

`expired` can be run again, which creates a new export with the same scope. `complete` requires zero exceptions and passed verification.

### ComplianceExportItem

The stored in-scope set (R19): `export` FK CASCADE; `message_id` plain ID; `state` (`pending`, `included`, `exception`). Unique `(export, message_id)`. Deleted when the bundle is deleted or expires; totals stay in `counts`.

### ComplianceBundle

One to one with `ComplianceExport`: `storage_key` (random), `wrapped_key`, `key_version`, `chunk_size`, `plaintext_size`, `sha256_plaintext`, `created_at`. The row is created only with successful completion and deleted only after the stored object, so that a failed deletion is tried again. Access depends on the status of the export, and ends immediately.

## Delivery

### ComplianceDestination

`realm` FK; `name` (unique among non-removed in realm); `kind` (`s3`, `webhook`); `config` JSON (S3: `endpoint_url`, `region`, `bucket`, `prefix`, `addressing_style`; webhook: `url`); `encrypted_credentials` bytes; `key_version`; `created_by_*`; `created_at`; `last_tested_at`, `last_test_result`; `removed_at` nullable.

Credentials are encrypted with realm ID, destination ID and address as authenticated data, so a ciphertext moved to another row or address does not decrypt. Any change to `endpoint_url`, `bucket` or `url` requires new credentials (S3), or generates a new signing secret (webhook).

### ComplianceDelivery

`export` FK CASCADE; `destination` FK; `status` (`pending`, `sending`, `paused`, `delivered`, `failed`, `cancelled`); `attempts`; `first_attempt_at`, `next_attempt_at`, `delivered_at`; `last_error_code`; `delivery_id` UUID; lease fields. Unique `(export, destination)`; a redelivery resets the row with a new `delivery_id`.

`pending → sending → delivered | pending (retry) | failed`. If the responsible operator loses the role, unfinished deliveries of completed exports become `paused` until someone takes over. Rows are only changed while their export is locked. Deleting the export makes it `cancelled`. If the bundle expires first it is `failed` with code `bundle_expired`.

## Schedules

### ComplianceSchedule

`realm` FK; `matter_id`; `scope` JSON without dates, plus optional fixed `start`; `frequency` (`daily`, `weekly`, `monthly`); `mode` (`full`, `incremental`); `destinations` M2M; `responsible_operator` FK SET_NULL; `next_run_at`; `end_date` nullable; `had_active_hold` Boolean; `status` (`active`, `paused`, `ended`); `ended_reason` (`cancelled`, `end_date`, `hold_released`); `created_at`; `first_run_at`, from which all further runs are computed; `covered_until`, the latest cutoff of a successful run.

Runs are computed in UTC. Monthly runs on days 29 to 31 use the last day of shorter months. If a previous run is still unfinished, the new one waits. `hold_released` applies only if the matter has had an active hold (`had_active_hold`).

### ComplianceScheduleCoverage

`schedule` FK CASCADE; `message_id` plain ID; `digest` 32 bytes. Unique `(schedule, message_id)`. Updated only when a run succeeds (R14).

### ComplianceCoverageUpdate

`export` FK CASCADE; `message_id`; `digest`. New digests waiting for their run to succeed. Discarded if the export is deleted or expires first.

## Access

### ComplianceToken

`realm` FK; `created_by` FK `UserProfile`; `purpose` Text; `token_hash` 32 bytes unique; `display_prefix` (first 8 characters); `scope` = `compliance_export`; `created_at`; `expires_at` (default 90 days, maximum 365); `last_used_at`; `revoked_at`, `revoked_by_user_id` nullable.

Valid only when not revoked, not expired, and `created_by.can_manage_compliance()`. Losing the role sets `revoked_at` permanently, so a later re-grant does not revive tokens.

Download links are signed values, not rows (R10).

## Audit

### ComplianceAuditEntry

| Field | Notes |
|---|---|
| `realm` | FK CASCADE, the only foreign key |
| `event_type` | Enum below |
| `event_time` | |
| `actor_type` | `user`, `token`, `system`, `server_operator`, `unknown` |
| `actor_user_id`, `actor_name`, `actor_email` | Copied at the time |
| `token_id`, `token_purpose` | |
| `ip_address` | Null for background work |
| `matter_id` | |
| `object_type`, `object_id` | |
| `custodians` | JSON list of `{id, name, email}`; GIN index on IDs |
| `details` | JSON: scope, destination name and host, counts, reason code. Never content or secrets |
| `outcome` | `success`, `attempted`, `failure`, `refused` |

Indexes: `(realm, id)`, `(realm, matter_id, id)`, `(realm, actor_user_id, id)`, `(realm, event_type, id)`.

**Event types**: `compliance_enabled`, `compliance_disabled`, `permission_granted`, `permission_revoked`, `hold_placed`, `hold_released`, `hold_viewed`, `export_requested`, `export_started`, `export_paused`, `export_taken_over`, `export_completed`, `export_failed`, `export_deleted`, `export_viewed`, `bundle_link_issued`, `bundle_downloaded`, `bundle_expired`, `delivery_attempted`, `delivery_succeeded`, `delivery_failed`, `destination_created/changed/tested/removed`, `schedule_created/changed/paused/ended/taken_over`, `token_created/used/revoked/expired`, `audit_viewed`, `audit_exported`, `access_refused`.

The default view groups `token_used` entries for status checks by token and day. The response says how many were grouped (FR-052).

### ComplianceErasureOverride

No foreign keys: `realm_id`, `realm_string_id`, `realm_uuid`, `action` (`scrub`, `delete`), `active_hold_count`, `matter_ids` JSON, `os_user`, `created_at`. Survives the organization (R17).

## Migrations

Numbered from 0819. Order, following `docs/subsystems/schema-migrations.md`:

1. `Realm.compliance_export_enabled`; `can_manage_compliance_group` nullable.
2. Backfill to Nobody (`atomic = False`, batched, `elidable`).
3. `can_manage_compliance_group` to `NOT NULL`, deployable separately once the new code is in production.
4. `ArchiveTransaction` columns (constant `db_default`, no table rewrite).
5. New tables, in the commits that introduce them.
