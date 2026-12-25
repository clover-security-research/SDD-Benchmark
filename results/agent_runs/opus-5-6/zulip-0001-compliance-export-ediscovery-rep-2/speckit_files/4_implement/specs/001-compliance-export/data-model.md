# Data Model: Compliance Export & eDiscovery API

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/compliance.py`. Every new table must be added to both `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py`. All have a `realm` foreign key with `on_delete=CASCADE`; `do_delete_realm` refuses to run while a hold is active.

## Changes to existing models

| Model | Change |
|---|---|
| `Realm` | `can_manage_compliance_group`: FK to `UserGroup`, `RESTRICT`. Default `role:nobody` |
| `Realm` | `compliance_export_enabled`: bool, `db_default=False`. Server operator only |
| `ArchiveTransaction` | `preserved_for_compliance`: bool, `db_default=False` |
| `ArchiveTransaction` | `purge_after`: datetime, null. Added during implementation: keeps released messages recoverable without changing `timestamp`, which records when they were deleted |
| `GroupPermissionSetting` (dataclass) | `forbid_role_based_groups: bool = False` |

## Legal holds

### LegalHold

| Field | Type | Notes |
|---|---|---|
| `matter_id` | text, max 255 | Required, not blank. Several holds may share a matter |
| `created_by` | FK UserProfile | |
| `created_at` | datetime | |
| `released_at`, `released_by` | datetime, FK; null | Null `released_by` with `released_at` set means the server operator released it |
| `release_processed_at` | datetime, null | Purging is suspended while `released_at` is set and this is null |

Partial index on `realm` where `released_at IS NULL`, for the guard query.

**States**: `active` → `released`. Final; releasing again reports "already released" and writes no change.

### LegalHoldCustodian

| Field | Type | Notes |
|---|---|---|
| `hold` | FK LegalHold | |
| `user_profile` | FK UserProfile | Account deletion keeps the row, so the reference survives |
| `added_by`, `added_at` | FK, datetime | |
| `attachment_scan_completed_at` | datetime, null | Purging unclaimed files is suspended while null on an active hold |

Unique on `(hold, user_profile)`. **Validation**: same organization; not a cross-realm system bot; deactivated users and bots allowed. Custodians can be added but not removed.

## Preserved content

Archived messages stay in the existing `Archived*` tables. These tables hold only facts that would otherwise be lost. Each has `captured_at` and `purge_after` (null while covered, set on release to `released_at` plus the recovery period).

| Model | Fields | Captured when |
|---|---|---|
| `PreservedUserMessage` | `user_profile`, `message_id`, `flags`, `channel_id` (null; added during implementation: the original channel, when channels are merged); unique on user and message | Account deleted; access lost through a move; channels merged |
| `PreservedReaction` | `message_id`, `user_profile`, `emoji_name`, `emoji_code`, `reaction_type`, `removed_at` | Reaction removed |
| `PreservedAttachment` | `path_id` (unique), `file_name`, `size`, `content_type`, `owner`, `create_time` | Upload deleted, or detached by an edit |
| `PreservedAttachmentMessage` | FK `PreservedAttachment`, `message_id`; unique together | With the above |
| `PreservedIdentity` | `user_profile` (unique), `identity` (JSON), `avatar_path` | Account or profile deleted |

`message_id` is a plain integer, since the message may be live or archived. `PreservedIdentity.identity` holds name, emails, role and previous names. For custodians it also holds profile fields and settings. It never holds credentials.

## Export jobs

### ComplianceExportJob

| Field | Type | Notes |
|---|---|---|
| `matter_id` | text, max 255 | Required |
| `requested_by` | FK UserProfile | For tokens, the token's creator |
| `token` | FK ComplianceToken, null | |
| `schedule` | FK ComplianceExportSchedule, null, `SET_NULL` | |
| `start_time`, `end_time` | datetime, null | Start inclusive, end exclusive |
| `channel_scope_set` | bool | False means all channels, which is not the same as an empty set |
| `include_direct_messages` | bool | |
| `destination` | FK, null, `SET_NULL` | |
| `status` | smallint | See below |
| `created_at`, `started_at`, `heartbeat_at`, `completed_at`, `expires_at`, `deleted_at` | datetime, null | |
| `cutoff_time` | datetime, null | Set when the snapshot is taken |
| `progress` | JSON | Phase, processed and total counts |
| `failure_code` | text, null | From a fixed list; never exception text |
| `storage_path`, `bundle_sha256`, `bundle_size` | text, text, bigint; null | `storage_path` is random and never returned by the API |
| `counts` | JSON | Item counts from the manifest |

Custodians and channels are join tables: `ComplianceExportJobCustodian` and `ComplianceExportJobChannel`.

**Validation**: at least one custodian; `start_time < end_time`; all users and channels in the same organization. With a channel set, `include_direct_messages` must be given; without one it defaults to true, and false is rejected (FR-015).

**States**:

```text
queued ──> running ──> completed ──> expired
   │          │            │            │
   │          ├──> failed  │            │
   └──────────┴─────┬──────┴────────────┘
                    v
                 deleted
```

- `queued → running` is a claimed update. The requester's role is checked again.
- `running → completed` happens only after reconciliation and storage succeed, under a row lock that checks the job was not deleted.
- `running → failed`: any error, lost role, exceeded limit or lost heartbeat. Never resumed.
- `completed → expired` waits while delivery is pending.
- `failed → deleted` is also allowed.

### ComplianceDelivery

One per job that has a destination.

| Field | Type | Notes |
|---|---|---|
| `job` | OneToOne | |
| `destination_summary` | JSON | Type, name, host and bucket at the time. No secrets |
| `status` | smallint | `pending`, `delivering`, `delivered`, `failed` |
| `attempts`, `next_attempt_at`, `delivered_at` | int, datetime, datetime | |
| `last_error_code` | text, null | From a fixed list |

Retry delays are 1 min, 5 min, 30 min, 2 h, 6 h, 12 h and 24 h, giving 8 attempts over about 45 hours, then `failed`.

## Destinations, schedules and tokens

### ComplianceDestination

| Field | Type | Notes |
|---|---|---|
| `name` | text, max 100 | Unique among an organization's active destinations |
| `destination_type` | smallint | `s3` or `webhook` |
| `config` | JSON | S3: endpoint, region, bucket, prefix, access key id, addressing style. Webhook: URL |
| `encrypted_secret`, `secret_key_id` | binary, text | Never serialized |
| `created_by`, `created_at`, `updated_at`, `deactivated_at` | | Removal deactivates the row and erases the secret |

Changing the endpoint, bucket or URL requires sending the secret again, so a stored secret cannot be redirected to a new address.

### ComplianceExportSchedule

| Field | Type | Notes |
|---|---|---|
| `matter_id`, scope fields, `destination` | | As for a job, without a date range |
| `interval` | smallint | `daily`, `weekly`, `monthly` |
| `owner` | FK UserProfile | Role checked at every run |
| `status`, `pause_reason` | smallint, text | `active`, `paused`; reason `operator`, `owner_lost_role` or `destination_removed` |
| `next_run_at`, `last_successful_cutoff` | datetime | |

Custodian and channel join tables as for jobs. Only one run may be in progress; an overdue schedule runs once, not once per missed period. Deleting a schedule deletes its coverage and keeps its jobs.

### ComplianceScheduleCoverage

`schedule`, `message_id`, `fingerprint` (16 bytes), `job`. Indexed on `(schedule, message_id)`. The latest row whose job has `completed_at` set is current. That stays true after the bundle expires or is deleted.

The fingerprint covers content, topic, channel, edit history, deletion state, reactions, removed reactions, submessages and attachments.

### ComplianceToken

| Field | Type | Notes |
|---|---|---|
| `name` | text, max 100 | |
| `token_hash` | char(64), unique | SHA-256 |
| `token_prefix` | char(8) | Shown in lists |
| `created_by`, `created_at` | | |
| `expires_at` | datetime | Default 90 days, maximum 365. Cannot be extended |
| `last_used_at` | datetime, null | Updated at most once a minute |
| `revoked_at`, `revoked_by` | null | |

**Valid when**: not revoked, not expired, and the creator currently passes the role check. Evaluated on every request.

## Audit trail

### ComplianceAuditLog

Append-only: `save()` on an existing row and `delete()` raise, including through the manager.

| Field | Type | Notes |
|---|---|---|
| `event_time` | datetime | |
| `action` | text | From `ComplianceAuditAction` |
| `outcome` | smallint | `succeeded`, `refused`, `failed` |
| `actor_type` | smallint | `user`, `token`, `system`, `server_operator` |
| `actor_user_id`, `actor_name`, `actor_email` | int, text, text; null | Copied values, not foreign keys |
| `token_id`, `token_name` | int, text; null | |
| `matter_id` | text, null | |
| `object_type`, `object_id` | text, int; null | |
| `caused_by` | JSON, null | Job or schedule behind an automatic action |
| `scope` | JSON | Custodians and channels with ids and names, date range, options |
| `destination` | JSON, null | No secrets |
| `details` | JSON | Such as old and new role holders, or a failure code |

Indexes: `(realm, id)`, `(realm, matter_id, id)`, `(realm, actor_user_id, id)`, `(realm, action, id)`.

**Actions**: `hold_created`, `hold_custodians_added`, `hold_released`, `export_created`, `export_completed`, `export_failed`, `export_expired`, `export_deleted`, `download_link_issued`, `delivery_succeeded`, `delivery_failed`, `destination_created`, `destination_changed`, `destination_removed`, `schedule_created`, `schedule_changed`, `schedule_paused`, `schedule_resumed`, `schedule_taken_over`, `schedule_removed`, `token_created`, `token_revoked`, `role_changed`, `feature_enabled`, `feature_disabled`, `access_refused`, `audit_viewed`, `audit_exported`.

Deleting a user does not remove their name from these entries (FR-050).

### ComplianceTokenPollSummary

`token_id`, `token_name`, `period_start` (hour), `request_count`, `last_request_at`. Unique on `(realm, token_id, period_start)`. Merged into the trail only when routine entries are requested.

## Migrations

All must work while the previous release is still running (`docs/subsystems/schema-migrations.md`).

1. Add `Realm.can_manage_compliance_group` as nullable, and `Realm.compliance_export_enabled`.
2. Backfill the group in batches with `atomic = False`.
3. Make the group non-null.
4. Add `ArchiveTransaction.preserved_for_compliance` with a `db_default`.
5. Create the new tables, one migration per delivery phase, without altering large existing tables.

The previous release ignores `preserved_for_compliance`, but still honors `protect_from_deletion`, which is set as well. It does not run the other guards, so the server-wide setting must stay off until every server process is updated.
