# Data Model: Compliance Export & eDiscovery

New models live in `zerver/models/compliance.py` and are re-exported from
`zerver/models/__init__.py`. Every new table is added to `NON_EXPORTED_TABLES` in
`zerver/lib/export.py` (see research R7). All foreign keys to `Realm` use
`on_delete=CASCADE`. Organization deletion is the only way compliance rows go away
in bulk.

## Changes to existing models

### `Realm` (`zerver/models/realms.py`)

| Field | Type | Notes |
|---|---|---|
| `can_manage_compliance_group` | `ForeignKey("UserGroup", on_delete=RESTRICT, related_name="+")` | Default `role:nobody`. Added in three migrations: add nullable, backfill, make non-null. |

`REALM_PERMISSION_GROUP_SETTINGS["can_manage_compliance_group"] = GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False, default_group_name=SystemGroups.NOBODY, allow_only_direct_user_members=True)`.

### `GroupPermissionSetting` (`zerver/lib/types.py`)

- New field `allow_only_direct_user_members: bool = False`.
- When set, the setting's value must be `role:nobody` or an anonymous group with
  `direct_subgroups == []`.
- Validated in `zerver/lib/user_groups.py` alongside `require_system_group`.

### `ArchiveTransaction` (`zerver/models/messages.py`)

| Change | Notes |
|---|---|
| `LEGAL_HOLD = 3` type constant | A transaction holding archived rows covered by an active hold. It is always created with `protect_from_deletion=True` and a non-null `realm`. |
| `preserved_from_type = PositiveSmallIntegerField(null=True)` | The original type (`MANUAL` = user or admin deletion; `RETENTION_POLICY_BASED`). Exported as the deletion reason. `timestamp` keeps the original archive time, which is the deletion time. |

**State transitions** for an `ArchivedMessage`'s transaction:

```
MANUAL/RETENTION (unprotected) --covered by active hold--> LEGAL_HOLD (protected, same timestamp)
LEGAL_HOLD --last covering hold released--> preserved_from_type (unprotected, same timestamp) --vacuum--> gone
```

### `RealmExport`

- Internal constant `EXPORT_COMPLIANCE = 4`. It is **not** added to `EXPORT_TYPES`,
  so it is never API-selectable.
- No `RealmExport` rows are created for compliance jobs, so jobs never appear in
  the admin export list.

## New models

### `LegalHold`

| Field | Type | Validation / notes |
|---|---|---|
| `realm` | FK Realm | |
| `matter_id` | `CharField(max_length=200)` | Required, stripped, non-empty. Not unique: several holds may share a matter. |
| `description` | `TextField(default="")` | Optional, max 10,000 chars. |
| `created_by` | FK UserProfile, `SET_NULL`, null | |
| `date_created` | DateTimeField | |
| `released_by` | FK UserProfile, `SET_NULL`, null | |
| `date_released` | DateTimeField, null | `NULL` ⇒ active. |

- Index: `(realm, date_released)`.
- **States**: `active` → `released` (terminal; released holds stay viewable per FR-007).

### `LegalHoldCustodian`

| Field | Type | Notes |
|---|---|---|
| `hold` | FK LegalHold, CASCADE | |
| `user_profile` | FK UserProfile, CASCADE | Must be in `hold.realm`. May be inactive, a bot, an owner, or an operator. |

- `unique_together (hold, user_profile)`. Index on `user_profile`.
- Derived: **active custodian ids for realm R** = `LegalHoldCustodian.objects.filter(hold__realm=R, hold__date_released__isnull=True).values("user_profile_id")`.
  This feeds the "covered" predicate in research R3.
- Custodians are fixed at creation. To change them, release the hold and create a
  new one, which keeps the audit history simple.

### `ComplianceExportSchedule`

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `hold` | FK LegalHold, SET_NULL, null | Optional link to a hold. |
| `matter_id` | CharField(200) | Required. |
| `scope` | JSONField | `{custodian_ids, channel_ids|null, include_direct_messages, start|null}`. Validated like a job scope. |
| `frequency` | SmallInt enum | `DAILY=1`, `WEEKLY=2`, `MONTHLY=3`. |
| `state` | SmallInt enum | `ACTIVE=1`, `PAUSED=2`, `SUSPENDED=3`. |
| `suspended_reason` | CharField, default "" | e.g. `creator_lost_permission`, `creator_deactivated`. |
| `created_by` | FK UserProfile, SET_NULL | The "owning operator" for FR-032. |
| `confirmed_by` | FK UserProfile, SET_NULL, null | Set on re-confirmation. It becomes the owning operator from then on. |
| `delivery_destination` | FK ComplianceDeliveryDestination, SET_NULL, null | |
| `last_successful_cutoff` | DateTimeField, null | The upper bound of the last succeeded run. The next run exports changes since this value. |
| `next_run_at` | DateTimeField | Indexed. |
| `date_created`, `date_updated` | DateTimeField | |

**State transitions**:

```
ACTIVE <-> PAUSED            (operator)
ACTIVE/PAUSED -> SUSPENDED   (owning operator removed from permission or deactivated; automatic)
SUSPENDED -> ACTIVE          (another current operator confirms; confirmed_by := them)
any -> deleted (row deleted; destination credentials deleted; audit retained)
```

### `ComplianceDeliveryDestination`

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `type` | SmallInt enum | `WEBHOOK=1`, `S3=2`. |
| `webhook_url` | URLField(2048), default "" | WEBHOOK only. Must be `https`. Passes outbound pre-checks (R12). |
| `s3_endpoint_url` | URLField(2048), default "" | S3 only. `https` required unless the host is in `COMPLIANCE_DELIVERY_ALLOWED_ADDRESSES`. |
| `s3_region` | CharField(64) | |
| `s3_bucket` | CharField(255) | Must satisfy S3 bucket-name rules. |
| `s3_path_prefix` | CharField(1024), default "" | No leading `/` and no `..`. |
| `encrypted_credentials` | BinaryField | AES-GCM blob (R13). S3: `{access_key_id, secret_access_key, session_token?}`. Webhook: `{signing_secret}`. **Never serialized.** |
| `date_created`, `date_credentials_updated` | DateTimeField | |

- Destinations are owned by one job or one schedule. They are deleted when their
  owner is deleted. Credentials are write-only and can be replaced through a PATCH
  on the owning schedule.
- Redacted representation: `{type, webhook_url | s3_endpoint_url, s3_region, s3_bucket, s3_path_prefix, credentials_set: true}`.

### `ComplianceExportJob`

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `created_by` | FK UserProfile, SET_NULL | |
| `created_by_token` | FK ComplianceAPIToken, SET_NULL, null | |
| `credential_type` | SmallInt enum | `SESSION=1`, `API_KEY=2`, `COMPLIANCE_TOKEN=3`, `SCHEDULE=4`. |
| `hold` | FK LegalHold, SET_NULL, null | |
| `schedule` | FK ComplianceExportSchedule, SET_NULL, null | |
| `matter_id` | CharField(200) | Required. Copied from the hold or schedule when one is given. |
| `custodians` | M2M UserProfile (through table) | At least one. All in `realm`. |
| `channels` | M2M Stream, blank | Empty means all channels. All in `realm`. |
| `include_direct_messages` | Bool, default True | When `channels` is set, DMs are included only if this is explicitly true (spec US3 scenario 3). The view requires it to be stated explicitly when `channel_ids` is given. |
| `start`, `end` | DateTimeField, null | Inclusive, UTC. Refuse if `end < start` or if `start` is in the future (FR-023). |
| `changed_since` | DateTimeField, null | Incremental runs only. |
| `state` | SmallInt enum | `QUEUED=1`, `RUNNING=2`, `SUCCEEDED=3`, `FAILED=4`, `CANCELLED=5`, `DELETED=6`, `EXPIRED=7`. |
| `cancel_requested` | Bool | |
| `progress` | JSONField | `{phase, done, total}`. |
| `failure_reason` | TextField, default "" | No message content. |
| `manifest` | JSONField, null | See contracts/bundle-format.md. |
| `bundle_path` | TextField, null | Backend-relative. Cleared on delete or expiry. |
| `bundle_sha256` | CharField(64), null | |
| `bundle_size_bytes` | PositiveBigInteger, null | |
| `download_nonce` | CharField(32) | Random. Rotated on delete or expiry so outstanding links die. |
| `delivery_destination` | FK ComplianceDeliveryDestination, SET_NULL, null | |
| `delivery_state` | SmallInt enum, null | `PENDING=1`, `DELIVERED=2`, `RETRYING=3`, `FAILED=4`. |
| `date_requested`, `date_started`, `date_finished`, `date_deleted`, `expires_at` | DateTimeField | `expires_at = date_finished + COMPLIANCE_BUNDLE_EXPIRY_DAYS`. |

- Indexes: `(realm, date_requested)`, `(state, expires_at)`.
- **State transitions**:

```
QUEUED -> RUNNING -> SUCCEEDED -> (DELETED | EXPIRED)
QUEUED/RUNNING -> FAILED
QUEUED/RUNNING -> CANCELLED   (feature switch off / operator delete while running)
FAILED/CANCELLED -> DELETED
```

- Delivery sub-state, only after `SUCCEEDED`:
  `PENDING -> DELIVERED`, or
  `PENDING -> RETRYING (≤5 attempts) -> DELIVERED | FAILED`.

### `ComplianceDeliveryAttempt`

| Field | Type | Notes |
|---|---|---|
| `job` | FK ComplianceExportJob, CASCADE | |
| `attempt_number` | SmallInt | 1–5. |
| `date_attempted` | DateTimeField | |
| `succeeded` | Bool | |
| `error` | CharField(1000) | Status code or exception class plus a short message. Never includes credentials or response bodies. |
| `next_attempt_at` | DateTimeField, null | Indexed. Set on the most recent failed attempt when more attempts remain. |

### `ComplianceAPIToken`

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `user_profile` | FK UserProfile, CASCADE | The owning operator. |
| `name` | CharField(100) | Required. Unique per `(user_profile, name)` among non-revoked tokens. |
| `token_hash` | CharField(64), unique | SHA-256 hex of the full token. |
| `token_prefix` | CharField(20) | e.g. `zcompliance_AbCd` for display. |
| `date_created` | DateTimeField | |
| `last_used_at` | DateTimeField, null | Updated at most once per minute. |
| `date_revoked` | DateTimeField, null | |
| `revoked_by` | FK UserProfile, SET_NULL, null | `NULL` with a revoke date means automatic revocation. |
| `revocation_reason` | SmallInt enum, null | `MANUAL=1`, `OWNER=2`, `LOST_PERMISSION=3`, `DEACTIVATED=4`. |

- **Validity** = `date_revoked IS NULL` ∧ `user_profile.is_active` ∧ the user is
  currently in `realm.can_manage_compliance_group` ∧
  `compliance_features_enabled(realm)`. This is checked on every request (FR-006,
  FR-045).

### `ComplianceAuditLog`

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `event_type` | PositiveSmallInt | `ComplianceAuditEventType` IntEnum (below). |
| `event_time` | DateTimeField, indexed | |
| `acting_user` | FK UserProfile, SET_NULL, null | `NULL` for system actions (expiry, scheduler, auto-revocation). |
| `credential_type` | SmallInt | Same enum as the job, plus `SYSTEM=5`. |
| `acting_token` | FK ComplianceAPIToken, SET_NULL, null | |
| `matter_id` | CharField(200), default "", indexed | |
| `hold` | FK LegalHold, SET_NULL, null | |
| `job` | FK ComplianceExportJob, SET_NULL, null | Jobs are soft-deleted, so this is normally retained. |
| `schedule_id_snapshot` | Integer, null | Schedules are hard-deleted. |
| `extra_data` | JSONField | Scope (`custodian_ids`, `channel_ids`, `start`, `end`, `include_direct_messages`), redacted destination, `outcome`, `reason`, actor snapshot (`acting_user_id`, `acting_user_email`, `token_name`), and for role changes `added_user_ids` / `removed_user_ids`. |

- Indexes: `(realm, event_time)`, `(realm, matter_id)`, `(realm, acting_user)`, `(realm, event_type)`.
- **Immutability**: `save()` raises if `self.pk` is set (update). `delete()` and
  queryset `delete()`/`update()` on a custom manager raise. Realm deletion cascades at
  the database level.

**`ComplianceAuditEventType`**:

| Value | Name |
|---|---|
| 100 | `COMPLIANCE_ROLE_GRANTED` |
| 101 | `COMPLIANCE_ROLE_REVOKED` |
| 200 | `HOLD_CREATED` |
| 201 | `HOLD_RELEASED` |
| 300 | `EXPORT_CREATED` |
| 301 | `EXPORT_SUCCEEDED` |
| 302 | `EXPORT_FAILED` |
| 303 | `EXPORT_CANCELLED` |
| 310 | `EXPORT_DELIVERED` |
| 311 | `EXPORT_DELIVERY_FAILED` |
| 320 | `BUNDLE_DOWNLOAD_LINK_ISSUED` |
| 321 | `BUNDLE_DELETED` |
| 322 | `BUNDLE_EXPIRED` |
| 400 | `SCHEDULE_CREATED` |
| 401 | `SCHEDULE_UPDATED` |
| 402 | `SCHEDULE_PAUSED` |
| 403 | `SCHEDULE_RESUMED` |
| 404 | `SCHEDULE_SUSPENDED` |
| 405 | `SCHEDULE_CONFIRMED` |
| 406 | `SCHEDULE_DELETED` |
| 500 | `TOKEN_CREATED` |
| 501 | `TOKEN_REVOKED` |
| 600 | `AUDIT_LOG_EXPORTED` |
| 700 | `HELD_USER_DELETION_REFUSED` |
| 701 | `REALM_DESTRUCTION_WITH_ACTIVE_HOLDS` |

Every row in spec US6 scenario 1 maps to exactly one event above (SC-005).

### `CompliancePreservedFile`

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `path_id` | TextField, unique | The storage key of the original upload. |
| `file_name`, `content_type`, `size` | | Copied from the `Attachment`. |
| `owner` | FK UserProfile, SET_NULL, null | |
| `create_time` | DateTimeField | The original upload time. |
| `date_removed_by_user` | DateTimeField | |
| `message_ids` | JSONField | The live or archived message ids that referenced it. |

- Created by `remove_attachment` when the file is covered by an active hold (R5).
- Deleted, together with its file, by `run_compliance_tasks` once no active hold
  covers it.

## Relationships (summary)

```
Realm 1─* LegalHold 1─* LegalHoldCustodian *─1 UserProfile
Realm 1─* ComplianceExportJob *─* UserProfile (custodians), *─* Stream (channels)
ComplianceExportJob *─0..1 LegalHold, *─0..1 ComplianceExportSchedule, *─0..1 ComplianceDeliveryDestination
ComplianceExportJob 1─* ComplianceDeliveryAttempt
ComplianceExportSchedule *─0..1 ComplianceDeliveryDestination
UserProfile 1─* ComplianceAPIToken
Realm 1─* ComplianceAuditLog ─0..1 {UserProfile, ComplianceAPIToken, LegalHold, ComplianceExportJob}
ArchiveTransaction(type=LEGAL_HOLD) 1─* ArchivedMessage (rehomed held rows)
```

## Validation rules traced to requirements

| Rule | Requirement |
|---|---|
| Custodian, channel, hold, and job ids resolve only within `user.realm`. Misses produce identical errors. | FR-021, FR-035 |
| `custodian_ids` must be non-empty. `end ≥ start`. `start ≤ now`. | FR-023 |
| `matter_id` is required for holds, jobs, and schedules. | FR-007, FR-038 |
| Webhook URLs must be https and pass the address pre-check. S3 endpoints pass the same pre-check. All traffic goes through the proxy. | FR-025, FR-028 |
| Credentials are never present in any `to_api_dict()`, log line, or `extra_data`. | FR-029, SC-003 |
| `do_delete_user*` raises when the user is an active custodian. | FR-011 |
| The permission value is nobody or an anonymous group with direct users only. Changes are owner-only. | FR-001, FR-002, FR-004 |
