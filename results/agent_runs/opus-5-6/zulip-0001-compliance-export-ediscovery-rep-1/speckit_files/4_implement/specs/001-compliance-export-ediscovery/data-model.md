# Data Model: Compliance Export & eDiscovery API

**Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/compliance.py`. General rules:

- Every table has `realm` (`CASCADE`). Lookups always filter by `realm`, never by ID alone.
- Foreign keys to `UserProfile` use `RESTRICT`: user deletion in Zulip keeps the row, and organization deletion
  still cascades.
- All new tables are added to `ALL_ZULIP_TABLES` **and** `NON_EXPORTED_TABLES` in `zerver/lib/export.py`, so ordinary
  exports never contain them.

## Changes to existing models

| Model | Change |
|---|---|
| `Realm` | `can_manage_compliance_group`: FK to `UserGroup`, `RESTRICT`. Added nullable, backfilled to `role:nobody`, then made non-null (three migrations, as for `can_manage_billing_group`) |
| `ArchiveTransaction` | `legal_hold_evaluated_at`: nullable datetime. Set means "contains only held content; skip nightly cleanup" |
| `Message` | Partial index on `(realm_id, last_edit_time)` where `last_edit_time IS NOT NULL`, built concurrently |

## Holds

### LegalHold

| Field | Notes |
|---|---|
| `matter_id` | Text, 1-100 characters, trimmed, no control characters |
| `created_by`, `created_at` | |
| `released_by`, `released_at` | Null while active; set together (check constraint) |

- **Active**: `released_at` is null.
- **Effective**: active, or released within `ARCHIVED_DATA_VACUUMING_DELAY_DAYS`. Preservation uses *effective*.
- Transition: `active -> released`, once, never reversed. The matter and custodians cannot be edited.
- An operator named as a custodian cannot release the hold.
- Index: `(realm, released_at)`.

### LegalHoldCustodian

`hold` (`CASCADE`), `custodian` (`RESTRICT`), unique together. Index on `custodian`.
A hold needs 1-1,000 custodians, all from the same organization. Deactivated users, guests and bots are allowed;
cross-realm system bots are not. One invalid ID rejects the request.

## Preserved evidence

Written only while a hold is effective; removed by cleanup once no effective hold covers them.

| Model | Fields | Written when |
|---|---|---|
| `PreservedMessageAccess` | `custodian`, `message_id` (integer, no FK, because the message may be live or archived); unique together | Evidence of access is about to be removed ([R2](./research.md#r2-deciding-what-is-custodian-content)) |
| `PreservedReaction` | `message_id`, `user_profile`, emoji name, code and type, `removed_at`, `removed_by` | A reaction on held content is removed |
| `PreservedAttachment` | All `AbstractAttachment` fields, `message_ids`, `removed_at`, `reason` (`deleted_by_user`, `unclaimed`) | A held file would be destroyed |
| `PreservedUserIdentity` | `user_profile` (unique), full name, email, role, join date, profile fields and allowlisted settings (custodians only), `deleted_at` | A custodian, or the sender of held content, is deleted |

For non-custodians, `PreservedUserIdentity` holds only name and email.

## Exports

### ComplianceExportJob

| Field | Notes |
|---|---|
| `kind` | `content` or `audit_trail` |
| `matter_id` | Required for `content`; optional filter for `audit_trail` |
| `scope` | JSON, validated by a Pydantic model; see below |
| `requested_by`, `requested_by_token`, `schedule` | Token and schedule are nullable |
| `client_request_id`, `request_hash` | Optional idempotency key; unique per requester, using two partial constraints (with and without a token), because PostgreSQL 14 treats nulls as distinct |
| `state`, `failure_reason` | Reason is a fixed code, never raw exception text |
| `date_requested`, `date_started`, `date_completed`, `snapshot_time` | |
| `heartbeat_at`, `attempts` | For recovering stalled jobs |
| `exception_count`, `counts` | Mirror the manifest |
| `expires_at`, `date_bundle_removed` | Default expiry 30 days after completion |

**Scope**: `custodian_ids`, `start`, `end`, `channel_ids`, `include_direct_messages`, plus the change window for
scheduled runs. Validation:

- 1-1,000 custodians and any channels, all in this organization, whether active or not
- `start < end`; start inclusive, end exclusive, applied to `date_sent`
- `include_direct_messages` defaults to true without `channel_ids`, and false with them
- the resolved scope, including defaults, is stored and returned

**States**:

```text
queued -> running -> completed ----------------> expired
   |         |   \-> completed_with_exceptions -> deleted
   |         |-> failed ------------------------> deleted
   \---------+-> cancelled (deleting an unfinished job)
```

- `completed` requires zero exceptions.
- A running job fails with `requester_lost_access` if its requester loses the permission, or its token is *revoked*.
  A token expiring normally does not stop accepted jobs.
- `deleted` and `expired` rows are kept. Only the bundle is removed.
- Indexes: `(realm, -id)`; partial on `state` in (`queued`, `running`); partial on `expires_at` where the bundle exists.

### ComplianceBundlePart

`job`, `part_number`, `storage_path` (random), `size`, `sha256` (of the plaintext part). Unique `(job, part_number)`.
The encrypted key for local bundles is stored on the job as `encrypted_bundle_key`.

### ComplianceDownloadGrant

`job`, `part_number`, `token_hash` (unique), `issued_to`, `issued_to_token`, `expires_at` (at most 15 minutes).
A grant works only while the bundle exists and `issued_to` still has access. Expired grants are purged.

## Delivery

### ComplianceDestination

| Field | Notes |
|---|---|
| `name` | Unique per organization among active destinations |
| `type` | `webhook` or `s3` |
| `config` | Non-secret: URL; or endpoint, region, bucket, prefix and addressing style |
| `encrypted_credentials` | Webhook signing secret, or S3 access key and secret; never returned |
| `created_by`, `created_at`, `removed_at` | Removal clears credentials but keeps the row for history |

### ComplianceDelivery

`job`, `destination`, `state`, `attempts`, `next_attempt_at`, `retry_until`, `date_delivered`, `last_error_code`.
Unique `(job, destination)`; the destination's name and address are copied for history.

```text
pending -> in_progress -> delivered
              |-> pending (temporary failure; increasing delay)
              \-> failed | refused | cancelled
failed | refused -> pending (operator retries)
```

`refused` means the address is not permitted. Retry delays are 1, 5, 15 and 60 minutes, then every 3 hours, for at
least 24 hours or until the bundle expires. Removing a bundle cancels pending deliveries and waits for the current one
to stop before deleting files.

### ComplianceExportSchedule

| Field | Notes |
|---|---|
| `matter_id`, `scope` | As for jobs, without `end` |
| `interval` | `daily`, `weekly` or `monthly` |
| `destinations` | One or more |
| `owner` | Responsible operator |
| `state` | `active`, `paused`, `paused_owner_lost_access`, `cancelled` |
| `next_run_at`, `covered_through` | `covered_through` advances only after a successful run |
| `reaction_watermark`, `submessage_watermark` | Highest row IDs covered |
| `full_run_required` | Set by bulk changes that leave no timestamps |

`completed_with_exceptions` counts as a successful run, but messages with exceptions are listed in
`retry_message_ids` and included again next time. Only one run per schedule is unfinished at once. Taking over a
schedule changes `owner` and is audited.

## Automation

### ComplianceToken

`name`, `token_hash` (unique), `token_hint` (last 4 characters), `created_by`, `created_at`, `expires_at` (at most one
year), `revoked_at`, `revoked_by`, `last_used_at` (updated at most once a minute).

Valid only while unexpired, unrevoked, and `created_by` holds the permission and is active.

## Audit

### ComplianceAuditLog (append-only)

| Field | Notes |
|---|---|
| `event_time`, `action` | `action` is an enum covering FR-050 |
| `actor_type` | `user`, `token`, `schedule`, `system` |
| `acting_user`, `token`, `schedule` | Nullable |
| `actor_name`, `actor_email`, `token_name` | Copied at the time |
| `matter_id`, `scope`, `destination` | Destination excludes credentials |
| `hold_id`, `job_id` | Plain integers, so entries outlive the records |
| `outcome`, `source_address` | `succeeded`, `failed`, `refused`, `started` |

`save()` rejects changes to an existing row, and `delete()` always fails, including on querysets. Organization deletion
is the only way entries are removed. Indexes: `(realm, -id)`, `(realm, matter_id, -id)`, `(realm, action, -id)`.

### ComplianceAccessSummary

`actor_type`, `acting_user`, `token`, `kind` (`poll`, `refused`), `action`, `hour`, `count`, `first_seen`,
`last_seen`, `source_addresses` (at most 20). Unique per actor, kind, action and hour. Returned alongside audit
entries and labelled as a summary.
