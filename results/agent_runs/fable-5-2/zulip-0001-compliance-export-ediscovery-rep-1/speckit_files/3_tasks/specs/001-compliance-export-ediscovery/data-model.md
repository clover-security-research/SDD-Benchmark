# Phase 1 Data Model: Compliance Export & eDiscovery API

New models live in `zerver/models/compliance.py`. Field names follow existing
conventions (`realm` foreign key first, `date_*` or `*_at` timestamps,
integer status constants on the model as in `RealmExport`). Every new table
has a `realm` foreign key and every query filters on it (FR-007).

None of these tables is added to the organization export; they go in
`NON_EXPORTED_TABLES` in `zerver/lib/export.py`, since they hold another
system's credentials and legal-matter data.

## Changed models

### Realm (`zerver/models/realms.py`)

| Field | Type | Notes |
|---|---|---|
| `can_manage_compliance_group` | FK to `UserGroup`, `on_delete=RESTRICT` | Registered in `REALM_PERMISSION_GROUP_SETTINGS` with `allow_nobody_group=True`, `allow_everyone_group=False`, `allow_internet_group=False`, `default_group_name=SystemGroups.NOBODY`, `require_direct_user_members=True` |

Migration: add the nullable column, backfill every realm with its Nobody
system group, then make it non-null, as earlier group-setting migrations do.

Validation (new, in `zerver/lib/user_groups.py`, driven by the flag): the
value is the Nobody group, or an anonymous group with no direct subgroups
whose direct members are all active, non-guest, non-bot users of the realm.

### GroupPermissionSetting (`zerver/lib/types.py`)

| Field | Type | Notes |
|---|---|---|
| `require_direct_user_members` | `bool = False` | Also exposed in the `server_supported_permission_settings` data so clients can restrict the input |

### ArchiveTransaction (`zerver/models/messages.py`)

| Field | Type | Notes |
|---|---|---|
| `protected_for_legal_hold` | `BooleanField(default=False, db_index=True)` | True only on transactions created by the vacuum to keep held rows. Always set together with `protect_from_deletion=True`; cleared together on release. Such a transaction copies `timestamp`, `type`, and `realm` from the transaction its rows came from |

### AuditLogEventType (`zerver/models/realm_audit_logs.py`)

| Value | Name |
|---|---|
| 1101 | `COMPLIANCE_ROLE_MEMBERSHIP_CHANGED` |
| 1102 | `COMPLIANCE_HOLD_PLACED` |
| 1103 | `COMPLIANCE_HOLD_RELEASED` |
| 1104 | `COMPLIANCE_EXPORT_CREATED` |
| 1105 | `COMPLIANCE_EXPORT_COMPLETED` |
| 1106 | `COMPLIANCE_EXPORT_FAILED` |
| 1107 | `COMPLIANCE_EXPORT_DELIVERED` |
| 1108 | `COMPLIANCE_EXPORT_DELIVERY_FAILED` |
| 1109 | `COMPLIANCE_EXPORT_DOWNLOAD_LINK_ISSUED` |
| 1110 | `COMPLIANCE_EXPORT_DELETED` |
| 1111 | `COMPLIANCE_EXPORT_BUNDLE_EXPIRED` |
| 1112 | `COMPLIANCE_SCHEDULE_CREATED` |
| 1113 | `COMPLIANCE_SCHEDULE_SUSPENDED` |
| 1114 | `COMPLIANCE_SCHEDULE_TAKEN_OVER` |
| 1115 | `COMPLIANCE_SCHEDULE_DELETED` |
| 1116 | `COMPLIANCE_TOKEN_MINTED` |
| 1117 | `COMPLIANCE_TOKEN_REVOKED` |
| 1118 | `COMPLIANCE_TOKEN_EXPIRED` |
| 1119 | `COMPLIANCE_REQUEST_REFUSED` |

The 1100 block is unused today (highest realm value is
`INVITATION_REVOKED = 1001`). `extra_data` keys are fixed; see "Audit record"
below.

## New models

### ComplianceLegalHold

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `matter_reference` | `CharField(max_length=200)` | Required, non-blank, trimmed |
| `custodians` | M2M `UserProfile` through `ComplianceLegalHoldCustodian` | At least one |
| `placed_by` | FK `UserProfile`, null, SET_NULL | |
| `placed_at` | `DateTimeField` | |
| `released_by` | FK `UserProfile`, null, SET_NULL | |
| `released_at` | `DateTimeField(null=True)` | Null means active |

`ComplianceLegalHoldCustodian`: `hold` FK (CASCADE), `user_profile` FK
(CASCADE), `realm` FK; unique on (`hold`, `user_profile`); index on
(`user_profile`) for the "is this user held" lookup.

Rules:

- Custodians must be `UserProfile` rows with `realm_id` equal to the hold's
  realm. Deactivated users and organization bots are allowed; cross-realm
  system bots are rejected. Duplicates are collapsed; an empty list is
  rejected.
- Custodians and matter reference are immutable after placement.
- State: `active` → `released`. No other transition. Released holds are kept
  and listed (FR-014).
- A user is "under hold" iff some hold naming them has `released_at IS NULL`.

### ComplianceHeldAttachment

Records an uploaded file whose user-visible `Attachment` row was removed
while it belonged to held content.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `path_id` | `TextField(unique=True)` | Storage path of the kept file |
| `file_name` | `TextField` | |
| `content_type` | `TextField(null=True)` | |
| `size` | `IntegerField` | |
| `owner` | FK `UserProfile`, CASCADE | The uploader |
| `message_ids` | `JSONField` | Ids of the messages that referenced it |
| `create_time` | `DateTimeField` | Original upload time |
| `removed_at` | `DateTimeField` | |

Removed, with its file, by the hourly command once no hold applies to its
owner or to the conversations it was in. Excluded from upload quota
accounting so a hold cannot be inferred from storage totals.

### ComplianceExportDestination

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `type` | `PositiveSmallIntegerField` | `S3_BUCKET = 1`, `COMPLETION_NOTICE = 2` |
| `endpoint_url` | `URLField(max_length=2000)` | HTTPS. S3 endpoint, or notice address |
| `region` | `CharField(max_length=64, null=True)` | S3 only |
| `bucket` | `CharField(max_length=63, null=True)` | S3 only |
| `key_prefix` | `CharField(max_length=512, default="")` | S3 only |
| `encrypted_credentials` | `BinaryField(null=True)` | `SecretBox` ciphertext of a JSON object: S3 access key id and secret, or the notice signing secret. Never serialized; nulled on deletion and after a one-off job's final delivery state |
| `created_by` | FK `UserProfile`, null, SET_NULL | |
| `date_created` | `DateTimeField` | |

A destination belongs to exactly one job or one schedule; a schedule's runs
reference the schedule's destination. Serialized form (the only one):
`{type, endpoint_url, region, bucket, key_prefix}`.

### ComplianceExportSchedule

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `owner` | FK `UserProfile`, null, SET_NULL | Creator, or whoever took it over |
| `custodians` | M2M `UserProfile` | |
| `channels` | M2M `Stream` | Empty means no channel restriction |
| `include_direct_messages` | `BooleanField` | |
| `matter_reference` | `CharField(max_length=200, null=True)` | |
| `destination` | OneToOne `ComplianceExportDestination`, PROTECT | Required for schedules |
| `frequency_days` | `PositiveSmallIntegerField` | 1 to 365 |
| `status` | `PositiveSmallIntegerField` | `ACTIVE = 1`, `SUSPENDED = 2`, `DELETED = 3` |
| `suspended_reason` | `CharField(max_length=32, null=True)` | `owner_not_authorized` |
| `window_start` | `DateTimeField` | Start of the first run's window |
| `last_successful_run_end` | `DateTimeField(null=True)` | |
| `next_run_at` | `DateTimeField(db_index=True)` | |
| `date_created`, `date_deleted` | `DateTimeField` | |

State: `active` ⇄ `suspended` (suspend when the owner fails authorization at
a run; resume when a current operator takes it over, which sets `owner`);
`active` or `suspended` → `deleted` (terminal; destination credentials
removed, row kept so job rows and audit ids still resolve).

### ComplianceExportJob

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `requested_by` | FK `UserProfile`, null, SET_NULL | Operator (minter for token requests, schedule owner for scheduled runs) |
| `compliance_token` | FK `ComplianceToken`, null, SET_NULL | Set when created with a token |
| `schedule` | FK `ComplianceExportSchedule`, null, SET_NULL | Set for scheduled runs |
| `custodians` | M2M `UserProfile` | Non-empty |
| `channels` | M2M `Stream` | Empty means no channel restriction |
| `include_direct_messages` | `BooleanField` | |
| `date_range_start`, `date_range_end` | `DateTimeField(null=True)` | Start inclusive, end exclusive |
| `matter_reference` | `CharField(max_length=200, null=True)` | |
| `destination` | FK `ComplianceExportDestination`, null, SET_NULL | |
| `status` | `PositiveSmallIntegerField(db_index=True)` | See states |
| `failure_reason` | `CharField(max_length=32, null=True)` | Fixed codes: `internal_error`, `not_authorized`, `too_large`, `worker_interrupted`, `credential_check_failed` |
| `delivery_failure_category` | `CharField(max_length=32, null=True)` | Fixed categories, research R9 |
| `delivery_attempts` | `PositiveSmallIntegerField(default=0)` | |
| `next_delivery_attempt_at` | `DateTimeField(null=True)` | |
| `result` | `JSONField(null=True)` | Counts by conversation type, `empty` flag, `out_of_scope_channel_ids`, `not_included` list (kind, id, reason code) |
| `bundle_path` | `TextField(null=True)` | Private storage path of the ciphertext |
| `bundle_nonce` | `CharField(max_length=64, null=True)` | Random; part of every download token |
| `wrapped_bundle_key` | `BinaryField(null=True)` | Per-bundle key encrypted with the server key |
| `sha256sum_hex` | `CharField(max_length=64, null=True)` | Of the plaintext tarball |
| `tarball_size_bytes` | `PositiveBigIntegerField(null=True)` | |
| `bundle_expires_at` | `DateTimeField(null=True, db_index=True)` | Completion time plus retention window |
| `date_requested`, `date_started`, `date_completed`, `date_failed`, `date_delivered`, `date_deleted` | `DateTimeField` | All but the first nullable |

Indexes: (`realm`, `status`), (`realm`, `date_requested`).

States (API names in parentheses) and transitions:

```text
REQUESTED (waiting) ──► STARTED (running) ──► SUCCEEDED (completed) ──► DELIVERED (delivered)
      │                      │                      │        │
      │                      ▼                      │        └──► DELIVERY_FAILED (delivery_failed)
      │                 FAILED (failed)             │                     │
      │                                             ▼                     ▼
      └────────────────────────────────────────► DELETED (deleted) ◄── EXPIRED (expired)
```

- `waiting` → `running`: worker start, after re-checking authorization and
  the realm's concurrency limit. If authorization fails, → `failed` with
  `not_authorized`.
- `running` → `completed` only after the tarball is fully written, scanned,
  encrypted, and stored. Any error → `failed`; partial output is removed
  (FR-026).
- `completed` → `delivered` or `delivery_failed`, only when a destination is
  configured. With no destination, `completed` is final until expiry.
- `completed`, `delivered`, `delivery_failed` → `expired` when
  `bundle_expires_at` passes: ciphertext and wrapped key removed. A pending
  retry is abandoned and `delivery_failure_category` set to `expired`.
- Any state except `deleted` → `deleted` on request: ciphertext, wrapped key,
  nonce, and one-off destination credentials removed; the row is kept.
- A bundle is downloadable only in `completed`, `delivered`, and
  `delivery_failed`.

Validation at creation (whole request rejected on any failure, FR-023):
custodians and channels belong to the requester's realm; custodian list
non-empty after de-duplication; `date_range_start < date_range_end`;
`date_range_start` not in the future; destination passes
`validate_compliance_destination`; realm under its daily request cap.

### ComplianceToken

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `minted_by` | FK `UserProfile`, CASCADE | The token acts as this user |
| `description` | `CharField(max_length=100, default="")` | |
| `token_digest` | `CharField(max_length=64, unique=True)` | SHA-256 hex of the secret part |
| `date_created` | `DateTimeField` | |
| `expires_at` | `DateTimeField` | At most 365 days after creation; default 90 |
| `last_used` | `DateTimeField(null=True)` | Updated at most every 10 minutes |
| `revoked_at` | `DateTimeField(null=True)` | |
| `revoked_by` | FK `UserProfile`, null, SET_NULL | |
| `expiry_audited` | `BooleanField(default=False)` | So the expiry audit row is written once |

A token is valid iff it is not revoked, not past `expires_at`, the server
setting is on, the request's realm is the token's realm, and `minted_by` is
active and passes the role check. State: `active` → `revoked` or `expired`,
both terminal. Rows are never deleted by the API, so listings and audit ids
keep resolving.

## Audit record (`RealmAuditLog` row)

| Column | Content |
|---|---|
| `realm` | The organization |
| `acting_user` | The operator; the minter for token requests; the schedule owner for scheduled runs; the owner for role changes |
| `event_type` | One of the values above |
| `event_time` | When it happened |
| `extra_data` | Only these keys, as applicable: `hold_id`, `job_id`, `schedule_id`, `token_id` (the object acted on), `compliance_token_id` (the credential used), `matter_reference`, `custodian_ids`, `channel_ids`, `include_direct_messages`, `date_range_start`, `date_range_end`, `destination` (`type`, `endpoint_url`, `bucket`), `failure_reason`, `delivery_failure_category`, `added_user_ids`, `removed_user_ids`, `refused_action` |

Never present: credentials, signing secrets, token values, download URLs,
message content, destination response data. Object references are plain ids
in `extra_data`, not foreign keys, so deleting or expiring the object leaves
the record intact (FR-049).

## Requirement coverage

| Entity | Requirements |
|---|---|
| Realm setting, `GroupPermissionSetting` flag | FR-001 to FR-006 |
| `ComplianceLegalHold`, `ArchiveTransaction` flag, `ComplianceHeldAttachment` | FR-008 to FR-014 |
| `ComplianceExportJob` | FR-015 to FR-030 |
| `ComplianceExportDestination`, `ComplianceExportSchedule` | FR-031 to FR-039 |
| `ComplianceToken` | FR-040 to FR-044 |
| `AuditLogEventType` values | FR-045 to FR-049 |
