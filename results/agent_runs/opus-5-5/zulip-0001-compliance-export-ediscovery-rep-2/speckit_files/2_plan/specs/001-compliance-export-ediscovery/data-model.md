# Phase 1 Data Model: Compliance Export & eDiscovery

**Feature**: `001-compliance-export-ediscovery` | **Date**: 2026-11-26

New models live in a new module, `zerver/models/compliance.py`, and are
re-exported from `zerver/models/__init__.py`, the same way the existing
per-domain model files are. Every new table is added to
`NON_EXPORTED_TABLES` in `zerver/lib/export.py` (R4), so it never
appears in ordinary realm or user exports, and is left out of
compliance bundles as well.

Schema changes ship as ordinary Django migrations
(`docs/subsystems/schema-migrations.md`). They only add tables and
nullable or defaulted columns, so they are safe to deploy online.
Because this feature needs migrations, AGENTS.md requires that it be
reviewed by maintainers before implementation.

---

## Changes to existing models

### `Realm` (`zerver/models/realms.py`)

| Field | Type | Notes |
|---|---|---|
| `can_access_compliance_features_group` | `ForeignKey(UserGroup, on_delete=RESTRICT, related_name="+")` | New realm group permission setting. The migration backfills it to the realm's `role:nobody` system group, and new realms get it from `REALM_PERMISSION_GROUP_SETTINGS`. Validation (R1): only owners can change it; the value must be `role:nobody` or an anonymous group whose `direct_subgroups` is empty. |

`REALM_PERMISSION_GROUP_SETTINGS["can_access_compliance_features_group"]
= GroupPermissionSetting(allow_nobody_group=True,
allow_everyone_group=False, default_group_name=SystemGroups.NOBODY,
require_direct_members_only=True)`.

### `GroupPermissionSetting` (`zerver/lib/types.py`)

| Field | Type | Notes |
|---|---|---|
| `require_direct_members_only` | `bool = False` | New flag. When set, the setting value must be `role:nobody` or an anonymous group with no subgroups. |

### `ArchiveTransaction` (`zerver/models/messages.py`)

| Field | Type | Notes |
|---|---|---|
| `protected_by_legal_hold` | `BooleanField(default=False, db_index=True)` | Set on transactions that contain only held messages (R2). `clean_archived_data` skips rows where `protect_from_deletion OR protected_by_legal_hold`. Only `zerver/lib/legal_hold.py` sets or clears this flag. |

### `AuditLogEventType` additions (`zerver/models/realm_audit_logs.py`)

All entries use `RealmAuditLog`. The conventions are in R10:
`modified_user` is never a custodian, credentials are never stored,
`extra_data` holds `matter`, `scope`, `destination_summary`,
`actor_token_id`, and `acting_user_email_snapshot`, and no client event
is sent.

| Name | Value | `extra_data` highlights |
|---|---|---|
| `COMPLIANCE_LEGAL_HOLD_CREATED` | 1101 | `legal_hold_id`, `matter`, `custodian_ids` |
| `COMPLIANCE_LEGAL_HOLD_CUSTODIANS_ADDED` | 1102 | `legal_hold_id`, `matter`, `custodian_ids` |
| `COMPLIANCE_LEGAL_HOLD_CUSTODIANS_REMOVED` | 1103 | `legal_hold_id`, `matter`, `custodian_ids` |
| `COMPLIANCE_LEGAL_HOLD_RELEASED` | 1104 | `legal_hold_id`, `matter`, `custodian_ids` |
| `COMPLIANCE_EXPORT_CREATED` | 1110 | `export_id`, `matter`, `scope`, `authority`, `destination_summary`, `schedule_id` |
| `COMPLIANCE_EXPORT_COMPLETED` | 1111 | `export_id`, `manifest_summary` |
| `COMPLIANCE_EXPORT_FAILED` | 1112 | `export_id`, `failure_reason` |
| `COMPLIANCE_EXPORT_DOWNLOAD_URL_ISSUED` | 1113 | `export_id`, `expires_at` |
| `COMPLIANCE_EXPORT_BUNDLE_FETCHED` | 1114 | `export_id`, `via` (`download_link`/`webhook_fetch`) |
| `COMPLIANCE_EXPORT_EXPIRED` | 1115 | `export_id` |
| `COMPLIANCE_EXPORT_DELETED` | 1116 | `export_id` |
| `COMPLIANCE_EXPORT_DELIVERED` | 1117 | `export_id`, `destination_summary`, `attempts` |
| `COMPLIANCE_EXPORT_DELIVERY_FAILED` | 1118 | `export_id`, `destination_summary`, `attempts`, `last_error` (sanitized, no credentials or URLs with secrets) |
| `COMPLIANCE_DESTINATION_CREATED` | 1120 | `destination_id`, `destination_summary` |
| `COMPLIANCE_DESTINATION_CHANGED` | 1121 | `destination_id`, `destination_summary`, `changed_fields` (credential changes are recorded as `"credentials": "replaced"`) |
| `COMPLIANCE_DESTINATION_DELETED` | 1122 | `destination_id`, `destination_summary` |
| `COMPLIANCE_SCHEDULE_CREATED` | 1125 | `schedule_id`, `matter`, `scope`, `frequency`, `destination_summary` |
| `COMPLIANCE_SCHEDULE_CHANGED` | 1126 | `schedule_id`, `old_value`, `new_value` (state, frequency, scope) |
| `COMPLIANCE_SCHEDULED_RUN_STARTED` | 1127 | `schedule_id`, `export_id`, `changed_since` |
| `COMPLIANCE_TOKEN_CREATED` | 1130 | `token_id`, `token_prefix`, `name` |
| `COMPLIANCE_TOKEN_REVOKED` | 1131 | `token_id`, `token_prefix`, `reason` (`user`/`owner`) |

Changes to the operator group are recorded by the existing
`REALM_PROPERTY_CHANGED` (`property:
"can_access_compliance_features_group"`). The audit trail endpoint
includes them.

`custom_fetch_realm_audit_logs_for_realm` and
`custom_fetch_realm_audit_logs_for_user` in `zerver/lib/export.py`
leave out event types 1100–1199. This is required by FR-008.

---

## New models (`zerver/models/compliance.py`)

### `LegalHold`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK `Realm`, CASCADE | Organization scope. Every query filters by it. |
| `matter` | `CharField(max_length=100)` | Free text, 1–100 characters after stripping (FR-005). It does not need to be unique, because a matter can have several holds. |
| `created_by` | FK `UserProfile`, `SET_NULL`, null | Operator. If created with a token, this is the token's owner, and `created_by_token` is set. |
| `created_by_token` | FK `ComplianceToken`, `SET_NULL`, null | |
| `date_created` | DateTimeField | |
| `released_by` | FK `UserProfile`, `SET_NULL`, null | |
| `released_by_token` | FK `ComplianceToken`, `SET_NULL`, null | |
| `date_released` | DateTimeField, null | `NULL` means active. |

Index: `(realm, date_released)` with condition `date_released IS NULL`,
for fast lookup of active holds.

State: `active` (`date_released IS NULL`) → `released`. A hold cannot be
reopened; to preserve again, create a new hold.

### `LegalHoldCustodian`

| Field | Type | Notes |
|---|---|---|
| `legal_hold` | FK `LegalHold`, CASCADE | |
| `user_profile` | FK `UserProfile`, **PROTECT** | `PROTECT` stops a hard delete at the database level as well (FR-010, defense in depth). |
| `date_added` | DateTimeField | |
| `date_removed` | DateTimeField, null | Soft removal keeps the hold's history intact. `NULL` means currently held under this hold. |
| `added_by` / `removed_by` | FK `UserProfile`, `SET_NULL`, null | |

Constraint: a unique `(legal_hold, user_profile)` where
`date_removed IS NULL`.

Validation:

- The custodian's `realm_id` must equal the hold's `realm_id`.
  Cross-realm IDs get the same "Invalid user ID" error as nonexistent
  IDs.
- Guests, bots, and deactivated users are allowed.
- There must be at least one custodian when the hold is created.

A user is **held** when some `LegalHoldCustodian` row has
`date_removed IS NULL` and its `legal_hold.date_released IS NULL`
(US2 scenario 5).

### `ComplianceDeliveryDestination`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK `Realm`, CASCADE | |
| `name` | `CharField(max_length=100)` | Label for the operator. |
| `type` | `PositiveSmallIntegerField` | `WEBHOOK = 1`, `S3 = 2` |
| `url` | `URLField(max_length=2048)` | Webhook: the callback URL. S3: the endpoint URL. HTTPS only (FR-023). |
| `s3_bucket` | `CharField(max_length=255)`, null | Required for S3. |
| `s3_region` | `CharField(max_length=64)`, null | Required for S3. |
| `s3_path_prefix` | `CharField(max_length=512, default="")` | Optional key prefix. |
| `encrypted_credentials` | `BinaryField`, null | AES-GCM envelope (R5) containing `{"access_key_id", "secret_access_key"}` for S3, or `{"signing_secret"}` for the webhook HMAC. Never serialized (FR-024). |
| `credentials_key_id` | `CharField(max_length=32)`, null | Which `compliance_encryption_keys` entry wrapped the data key. |
| `created_by` | FK `UserProfile`, `SET_NULL`, null | |
| `date_created` / `date_updated` | DateTimeField | |
| `deactivated` | BooleanField, default `False` | Soft delete, so historical jobs keep their `destination_summary`. |

Validation, run on save and before every delivery attempt (R6):

- The scheme is `https`.
- The host resolves only to public addresses, unless it is within
  `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES`.
- For S3, the bucket, region, and credentials are all present.

`destination_summary()` returns `{id, name, type, host, bucket?,
path_prefix?}` and is the only form used in API responses and audit
entries.

### `ComplianceExportSchedule`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK `Realm`, CASCADE | |
| `matter` | `CharField(max_length=100)` | |
| `scope` | `JSONField` | Same shape as `ComplianceExport.scope`, without `start`/`end`. |
| `frequency` | `PositiveSmallIntegerField` | `DAILY = 1`, `WEEKLY = 2` |
| `destination` | FK `ComplianceDeliveryDestination`, PROTECT | Required. Scheduled exports exist to be delivered (US4). |
| `state` | `PositiveSmallIntegerField` | `ACTIVE = 1`, `PAUSED = 2`, `CANCELLED = 3` |
| `next_run_time` | DateTimeField, db_index | |
| `last_successful_run_end` | DateTimeField, null | The incremental cursor (R8). On the first run, it is the schedule's creation time minus one period. |
| `created_by` / `created_by_token` | as on `LegalHold` | |
| `date_created` | DateTimeField | |

Transitions: `active ⇄ paused`; `active|paused → cancelled`, which is
terminal. Every change is audited with `COMPLIANCE_SCHEDULE_CHANGED`.

### `ComplianceExport`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | Sequential, safe because of R12. |
| `realm` | FK `Realm`, CASCADE | |
| `matter` | `CharField(max_length=100)`, blank allowed | Ties the job to a matter for audit reconstruction (SC-005). |
| `scope` | `JSONField` | `{"custodian_ids": [int], "start": iso8601|null, "end": iso8601|null, "channel_ids": [int]|null, "include_direct_messages": bool, "changed_since": iso8601|null}`. It is normalized and validated on create (see below), and is immutable afterwards. |
| `authority` | `PositiveSmallIntegerField` | Always `COMPLIANCE_AUTHORITY = 1` for now. It is stored and written into the manifest (FR-014). |
| `created_by` | FK `UserProfile`, `SET_NULL`, null | |
| `created_by_token` | FK `ComplianceToken`, `SET_NULL`, null | |
| `schedule` | FK `ComplianceExportSchedule`, `SET_NULL`, null | |
| `destination` | FK `ComplianceDeliveryDestination`, PROTECT, null | |
| `status` | `PositiveSmallIntegerField` | `QUEUED = 1`, `RUNNING = 2`, `COMPLETED = 3`, `FAILED = 4`, `DELETED = 5` (FR-020) |
| `failure_reason` | `TextField`, null | Readable by the operator and sanitized. Stack traces go only to the server log. |
| `progress_percent` | `PositiveSmallIntegerField(default=0)` | |
| `manifest` | `JSONField`, null | See [contracts/bundle-format.md](./contracts/bundle-format.md#compliance_manifestjson). |
| `bundle_path` | `TextField`, null | Storage key of the encrypted bundle. |
| `bundle_sha256` | `CharField(max_length=64)`, null | SHA-256 of the *plaintext* tarball. It is bound into download signatures. |
| `bundle_size_bytes` | `PositiveBigIntegerField`, null | |
| `bundle_key_id` / `bundle_wrapped_key` | `CharField` / `BinaryField`, null | Envelope key material (R5). |
| `bundle_state` | `PositiveSmallIntegerField` | `NONE = 0`, `AVAILABLE = 1`, `EXPIRED = 2`, `DELETED = 3` |
| `delivery_status` | `PositiveSmallIntegerField` | `NOT_REQUESTED = 0`, `PENDING = 1`, `DELIVERED = 2`, `DELIVERY_FAILED = 3`. Tracked separately from `status` (FR-020). |
| `date_created` / `date_started` / `date_completed` / `date_failed` / `date_deleted` | DateTimeField, null as appropriate | |
| `date_bundle_expires` | DateTimeField, null, db_index | `date_completed + COMPLIANCE_EXPORT_RETENTION_DAYS` (FR-030). |

Index: `(realm, -id)` for listing.

**Scope validation**, done before any row is created (spec edge cases):

- `custodian_ids` is non-empty, has no duplicates, and every ID is in
  the requester's realm.
- If both `start` and `end` are given, `start < end`. Both are UTC and
  timezone-aware.
- Each `channel_ids` entry exists in the realm. This includes archived
  channels; private channels are allowed whether or not the requester
  is subscribed.
- `include_direct_messages` defaults to `true` and is forced to `true`
  when `channel_ids` is null (FR-012).

**Status state machine**:

```text
queued ──► running ──► completed ──► deleted
   │           │
   │           └────► failed ──► deleted
   └──────────────────────────► deleted      (cancel before start)
```

- `completed` is set only after the manifest is written and
  `assert_bundle_has_no_secrets` passes. Any uncaught exception sets
  `failed` with a reason (US3 scenario 8).
- `deleted` removes the bundle from storage and sets
  `bundle_state=DELETED`. The row and its audit entries stay (US5
  scenario 5).

**Bundle state**: `NONE → AVAILABLE` when the job completes. It then
moves to `EXPIRED`, through the cron, or to `DELETED`, through the
API.

**Delivery state**: `NOT_REQUESTED`, or `PENDING → DELIVERED |
DELIVERY_FAILED` (after 24 hours of retries).

### `ComplianceDeliveryAttempt`

| Field | Type | Notes |
|---|---|---|
| `export` | FK `ComplianceExport`, CASCADE | |
| `attempt_number` | `PositiveSmallIntegerField` | |
| `scheduled_time` | DateTimeField, db_index | When this attempt becomes due. |
| `date_started` / `date_finished` | DateTimeField, null | |
| `outcome` | `PositiveSmallIntegerField`, null | `SUCCESS = 1`, `RETRYABLE_ERROR = 2`, `PERMANENT_ERROR = 3` |
| `error_summary` | `CharField(max_length=500)`, null | Sanitized: HTTP status or exception class plus host. Never includes credentials or signed URLs. |

Retry policy (R7): the next attempt is `scheduled_time + min(60s ×
2^(n-1), 1h) ± 10%`, while `now < first_attempt.scheduled_time +
COMPLIANCE_DELIVERY_RETRY_HOURS`. These errors are permanent and end the
retries immediately:

- HTTP 4xx other than 408 and 429
- a destination validation failure
- S3 `AccessDenied` or `NoSuchBucket`

### `ComplianceToken`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK `Realm`, CASCADE | |
| `user_profile` | FK `UserProfile`, CASCADE | The owner. |
| `name` | `CharField(max_length=100)` | |
| `token_prefix` | `CharField(max_length=13)` | `zcmp_` + the first 8 characters, used for display and audit. |
| `token_hash` | `CharField(max_length=64, unique=True)` | SHA-256 hex of the full secret. The secret itself is never stored. |
| `date_created` | DateTimeField | |
| `last_used` | DateTimeField, null | |
| `revoked_at` | DateTimeField, null | |
| `revoked_by` | FK `UserProfile`, `SET_NULL`, null | |

A token is **usable** only when all of these hold, and they are checked
on every request (FR-035):

- `revoked_at IS NULL`
- `user_profile.is_active`
- `not realm.deactivated`
- the owner is a member of `realm.can_access_compliance_features_group`
- `settings.COMPLIANCE_FEATURES_ENABLED`

When the owner leaves the operator group, nothing is revoked
automatically. The token is simply unusable while the owner is outside
the group, and listings show it as `inactive_owner_not_operator`.

### `ComplianceTokenDailyUsage`

| Field | Type | Notes |
|---|---|---|
| `token` | FK `ComplianceToken`, CASCADE | |
| `date` | DateField (UTC) | |
| `read_request_count` | PositiveIntegerField | Incremented with `F()`. |

Unique `(token, date)`. It appears in the audit trail as a
`compliance_token_polling_summary` entry (R9 and FR-033). Rows are never
deleted through any compliance surface.

---

## Relationships

```text
Realm 1─* LegalHold 1─* LegalHoldCustodian *─1 UserProfile
Realm 1─* ComplianceExport *─0..1 ComplianceDeliveryDestination
                         *─0..1 ComplianceExportSchedule *─1 ComplianceDeliveryDestination
ComplianceExport 1─* ComplianceDeliveryAttempt
Realm 1─* ComplianceToken *─1 UserProfile ; ComplianceToken 1─* ComplianceTokenDailyUsage
Realm.can_access_compliance_features_group ─► UserGroup (nobody | anonymous direct-members group)
ArchiveTransaction.protected_by_legal_hold ◄─ derived from active LegalHoldCustodian rows
```

## Derived, non-persisted structures

- `LegalHoldScope` (frozen dataclass in `zerver/lib/legal_hold.py`):
  `held_user_ids: frozenset[int]` and `held_dm_recipient_ids:
  frozenset[int]` (R3).
- `ComplianceExportScope` (frozen dataclass in
  `zerver/lib/compliance_export.py`): the typed form of
  `ComplianceExport.scope`.
