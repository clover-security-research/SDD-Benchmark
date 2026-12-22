# Data Model: Compliance Export & eDiscovery

**Feature**: `001-compliance-export-ediscovery` | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All new models live in `zerver/models/compliance.py` and are re-exported
from `zerver/models/__init__.py`. Every model has a `realm` foreign key.
Access always filters on `realm_id` (FR-039). All new tables are added to
`NON_EXPORTED_TABLES` in `zerver/lib/export.py`, so ordinary realm
exports never include compliance data.

Field types are Django field types. "FK" means `ForeignKey`.

---

## 1. `Realm.can_manage_compliance_group` (change to an existing model)

| Field | Type | Notes |
|---|---|---|
| `can_manage_compliance_group` | FK → `UserGroup`, `on_delete=RESTRICT` | Default `role:nobody`. Declared in `REALM_PERMISSION_GROUP_SETTINGS`. |

**Validation** (R3):
- The value must be `role:nobody` or an **anonymous** group with
  `direct_subgroups == []`.
- Each direct member must be active, not a bot, and have a role in
  {owner, administrator, moderator, member}. Guests are rejected
  (FR-004).
- Only owners can change it (`OrganizationOwnerRequiredError`) (FR-003).
- It cannot be changed when `settings.COMPLIANCE_EXPORTS_ENABLED` is
  False (FR-001).

**Derived access predicate** `is_compliance_operator(user)`:
```
settings.COMPLIANCE_EXPORTS_ENABLED
and user.is_active and not user.is_bot and not user.is_guest
and user_has_permission_for_group_setting(realm.can_manage_compliance_group, user, ...)
```
Owners have no shortcut (FR-006).

**Owner-only read access** (FR-044, FR-051): Owners who are *not*
operators may list and revoke compliance credentials and export the audit
log. Nothing else.

---

## 2. `LegalHold`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK → `Realm`, CASCADE | |
| `matter_id` | CharField(max_length=100) | Required. Non-empty after strip. Can be reused (Edge Cases). |
| `description` | TextField, default `""` | Max 10,000 characters. |
| `created_by` | FK → `UserProfile`, `SET_NULL`, null | |
| `date_created` | DateTimeField | |
| `released_by` | FK → `UserProfile`, `SET_NULL`, null | |
| `date_released` | DateTimeField, null | `NULL` means the hold is **active**. |

**Indexes**: `(realm_id, date_released)`, and `(realm_id, matter_id)`.

**State transitions**: `active → released`. This is terminal. A released
hold cannot be reactivated; you create a new one.

**Rules**:
- A hold must have at least one custodian when it is created (FR-010).
- Removing the last custodian from an active hold is refused. Release the
  hold instead.
- Releasing a hold, or removing a custodian, triggers the protected-archive
  split (research R5 step 2) in the same transaction.

---

## 3. `LegalHoldCustodian`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `hold` | FK → `LegalHold`, CASCADE | |
| `user_profile` | FK → `UserProfile`, CASCADE | Must have `realm_id == hold.realm_id`. Can be any role, including guests and bots (Edge Cases). Deactivated users are allowed. |
| `date_added` | DateTimeField | |
| `added_by` | FK → `UserProfile`, `SET_NULL`, null | |
| `date_removed` | DateTimeField, null | `NULL` means currently a custodian of this hold. |
| `removed_by` | FK → `UserProfile`, `SET_NULL`, null | |

**Constraints**: A partial unique index on `(hold_id, user_profile_id)`
where `date_removed IS NULL`. Rows are never deleted, so the history of
who was a custodian and when is kept (Key Entities).

**Derived**: The **held user set** for a realm is
`{c.user_profile_id | c.date_removed IS NULL and c.hold.date_released IS NULL}`.
The **held recipient set** is those users' personal `recipient_id`s, plus
every `DIRECT_MESSAGE_GROUP` recipient they are subscribed to (R4). Both
are computed by `zerver/lib/compliance/holds.py`.

---

## 4. `ArchiveTransaction` (existing; no schema change)

The behavior changes as follows (R5):
- Held `ArchivedMessage` rows in a transaction that is about to be
  vacuumed move to a new `ArchiveTransaction` with the **same**
  `timestamp`, `type`, and `realm`, and `protect_from_deletion=True`.
- When holds are released, held rows that are no longer covered move to a
  new transaction with the same `timestamp` and
  `protect_from_deletion=False`.
- The export reads `timestamp` as `deleted_at`, and `type` as the reason
  (`MANUAL` → `deleted`, `RETENTION_POLICY_BASED` → `expired`).

---

## 5. `ComplianceCredential`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK → `Realm`, CASCADE | |
| `name` | CharField(max_length=100) | Required. Unique among the creator's unrevoked credentials. |
| `created_by` | FK → `UserProfile`, CASCADE | Must be an operator when the credential is created. |
| `secret_hash` | CharField(max_length=64) | SHA-256 hex of the full secret. The plaintext is never stored. |
| `date_created` | DateTimeField | |
| `last_used` | DateTimeField, null | Updated at most once per minute. |
| `expires_at` | DateTimeField, null | Optional, and must be in the future (FR-052). |
| `date_revoked` | DateTimeField, null | |
| `revoked_by` | FK → `UserProfile`, `SET_NULL`, null | `NULL` with `date_revoked` set means the system revoked it. |
| `revocation_reason` | PositiveSmallIntegerField, null | `REVOKED_BY_USER=1`, `CREATOR_LOST_PERMISSION=2`, `CREATOR_DEACTIVATED=3`. |

**Secret format**: `zulipcompliance_<id>_<43 urlsafe chars>`. The id
prefix lets the server look the row up without a hash scan. The hash is
compared with `hmac.compare_digest`.

**Validity check on each request** (all must hold): not revoked,
`expires_at` is null or in the future, the realm matches the request's
subdomain, and `is_compliance_operator(created_by)`.

**State transitions**: `active → revoked`. An expired credential is
simply refused at use time. Revocation is terminal.

---

## 6. `ComplianceDestination`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK → `Realm`, CASCADE | |
| `name` | CharField(max_length=100) | |
| `destination_type` | PositiveSmallIntegerField | `S3=1`, `WEBHOOK=2`. |
| `config` | JSONField | **Non-secret fields only.** S3: `endpoint_url`, `bucket`, `path_prefix`, `region`. Webhook: `url`. |
| `encrypted_secrets` | BinaryField | S3: `{access_key_id, secret_access_key}`. Webhook: `{signing_secret}`. Encrypted with AES-GCM (R12). |
| `secrets_key_version` | PositiveSmallIntegerField | Supports key rotation. |
| `created_by` | FK → `UserProfile`, `SET_NULL`, null | |
| `date_created` / `date_updated` | DateTimeField | |
| `deactivated` | BooleanField, default False | Soft delete, so past jobs and audit entries still resolve. |

**Validation**:
- All URLs must be `https://`.
- `check_delivery_url()` must pass (R14) when the destination is saved
  (US5-AS4).
- `bucket` must follow S3 naming rules.
- `path_prefix` must not contain `..`, and is at most 512 characters.

**Derived** `destination_identity`: For S3, `f"s3:{endpoint_host}/{bucket}/{path_prefix}"`.
For webhooks, `f"webhook:{url_host}"`. This is the only representation
used in audit entries and in API responses that list identities
(FR-041).

**Secrets are write-only**: API responses include
`has_credentials: true`, never the values (FR-035, US5-AS5).

---

## 7. `ComplianceExport` (job)

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK → `Realm`, CASCADE | |
| `requested_by` | FK → `UserProfile`, `SET_NULL`, null | The responsible human operator. |
| `credential` | FK → `ComplianceCredential`, `SET_NULL`, null | Set if the job was created with a credential. |
| `credential_type` | PositiveSmallIntegerField | `SESSION=1`, `API_KEY=2`, `COMPLIANCE_CREDENTIAL=3`, `SCHEDULE=4`. |
| `schedule` | FK → `ComplianceExportSchedule`, `SET_NULL`, null | |
| `matter_id` | CharField(100) | Required. |
| `custodians` | ManyToMany → `UserProfile` | At least 1 and at most 100 (`COMPLIANCE_MAX_CUSTODIANS_PER_EXPORT`). All must be in the same realm. |
| `start_date` / `end_date` | DateTimeField, null | Inclusive. If both are set, `start ≤ end`. |
| `channels` | ManyToMany → `Stream` | Empty means the default scope (FR-021). Archived channels are allowed. |
| `include_direct_messages` | BooleanField, default True | |
| `incremental_since` | DateTimeField, null | Set for scheduled runs (R15). |
| `destination` | FK → `ComplianceDestination`, `SET_NULL`, null | |
| `status` | PositiveSmallIntegerField | See the state machine below. |
| `progress_percent` | PositiveSmallIntegerField, default 0 | |
| `date_requested` / `date_started` / `date_completed` / `date_cancelled` / `date_deleted` / `date_expired` | DateTimeField, null | |
| `last_heartbeat` | DateTimeField, null | Used to detect stuck jobs (R15). |
| `snapshot_time` | DateTimeField, null | The point in time that the data reflects. |
| `failure_reason` | CharField(100), null | A fixed reason code only. |
| `manifest_summary` | JSONField, null | Counts by type, number of exceptions, total size, and the bundle SHA-256. |
| `exception_count` | PositiveIntegerField, default 0 | |
| `storage_path` | TextField, null | A private storage key (R13). Never returned by the API. |
| `wrapped_data_key` | BinaryField, null | |
| `encryption_key_version` | PositiveSmallIntegerField, null | |
| `bundle_sha256` / `bundle_size_bytes` | CharField(64) / PositiveBigIntegerField, null | Checksum and size of the plaintext. |
| `expires_at` | DateTimeField, null | `date_completed + COMPLIANCE_EXPORT_RETENTION_DAYS`. |

**Indexes**: `(realm_id, status)`, `(realm_id, -date_requested)`,
`(status, last_heartbeat)`, and `(status, expires_at)`.

**State machine** (Key Entities, FR-027, Edge Cases):

```
QUEUED(1) ──▶ RUNNING(2) ──▶ COMPLETED(3)
   │             │       └──▶ COMPLETED_WITH_EXCEPTIONS(4)
   │             └──────────▶ FAILED(5)
   ├──(DELETE)──▶ CANCELLED(6) ◀──(DELETE while RUNNING)── RUNNING
COMPLETED / COMPLETED_WITH_EXCEPTIONS ──(expiry)──▶ EXPIRED(7)
any non-RUNNING state ──(DELETE)──▶ DELETED(8)
```

- `COMPLETED` is used only when `exception_count == 0` (FR-027).
- `EXPIRED`, `DELETED`, and `CANCELLED` mean the bundle has been deleted
  from storage. The row is kept for the audit trail.
- A bundle can be downloaded only in `COMPLETED` or
  `COMPLETED_WITH_EXCEPTIONS` with `storage_path` set. Otherwise the API
  returns an explicit `"expired"` or `"unavailable"` error (Edge Cases).

---

## 8. `ComplianceDelivery`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK → `Realm`, CASCADE | Denormalized, for access checks. |
| `export` | FK → `ComplianceExport`, CASCADE | |
| `destination` | FK → `ComplianceDestination`, PROTECT | |
| `destination_identity` | CharField(600) | A snapshot taken at creation. |
| `status` | PositiveSmallIntegerField | `PENDING=1`, `IN_PROGRESS=2`, `SUCCEEDED=3`, `FAILED=4`, `CANCELLED=5`. |
| `attempt_count` | PositiveIntegerField | |
| `first_attempt_at` / `last_attempt_at` / `next_attempt_at` / `date_succeeded` / `date_failed` | DateTimeField, null | |
| `last_error_code` | CharField(64), null | A fixed set of codes, for example `connection_refused`, `tls_error`, `http_4xx`, `http_5xx`, `checksum_mismatch`, `disallowed_address`, `proxy_required`. |
| `last_error_detail` | CharField(200), null | A sanitized message that never contains secrets (FR-035). |
| `verification` | JSONField, null | For example `{"method": "sha256_checksum" | "metadata_fallback"}`. |

**State machine**:
`PENDING → IN_PROGRESS → SUCCEEDED`.
On a retryable error, `IN_PROGRESS → PENDING`, with `next_attempt_at`
set by backoff.
Once 24 hours or more have passed since `first_attempt_at`,
`IN_PROGRESS → FAILED`.
If the export is deleted or cancelled, `PENDING → CANCELLED`.
Every transition into `SUCCEEDED` or `FAILED` is audited (FR-040).

---

## 9. `ComplianceExportSchedule`

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK → `Realm`, CASCADE | |
| `owner` | FK → `UserProfile`, CASCADE | The operator responsible for runs. |
| `matter_id` | CharField(100) | |
| `custodians` / `channels` / `include_direct_messages` | as in `ComplianceExport` | |
| `destination` | FK → `ComplianceDestination`, PROTECT, null | Optional. Without one, bundles are only downloadable. |
| `cadence` | PositiveSmallIntegerField | `DAILY=1`, `WEEKLY=2`. |
| `weekday` | PositiveSmallIntegerField, null | 0 to 6, and required when the cadence is weekly. |
| `hour_utc` | PositiveSmallIntegerField | 0 to 23. |
| `status` | PositiveSmallIntegerField | `ACTIVE=1`, `SUSPENDED=2`, `DELETED=3`. |
| `suspended_reason` | PositiveSmallIntegerField, null | `OWNER_LOST_PERMISSION=1`, `OWNER_DEACTIVATED=2`, `DESTINATION_DEACTIVATED=3`. |
| `start_date` | DateTimeField, null | The lower bound for the first run. If null, the first run is a full export. |
| `last_successful_snapshot_time` | DateTimeField, null | The incremental watermark (US6-AS4, AS5). |
| `next_run_at` | DateTimeField | |
| `date_created` / `date_updated` | DateTimeField | |

**Rules**:
- When a run is due and `owner` fails `is_compliance_operator`, the
  schedule becomes `SUSPENDED` (audited) and no job is created (US6-AS6).
- A failed run doesn't advance the watermark (US6-AS5).
- Resuming a schedule makes the acting operator its owner.

---

## 10. `ComplianceAuditLog`

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | |
| `realm` | FK → `Realm`, CASCADE | Deleting a realm is refused while it has holds (R5). |
| `event_time` | DateTimeField, db_index | |
| `event_type` | PositiveSmallIntegerField | See the list below. |
| `acting_user` | FK → `UserProfile`, `SET_NULL`, null | The responsible human. It is null for system actions (expiry, scheduled runs on behalf of `owner`, which also record the owner in `acting_user`). |
| `acting_user_snapshot` | JSONField | `{id, full_name, delivery_email, role}` at the time of the event. |
| `credential_type` | PositiveSmallIntegerField | `SESSION`, `API_KEY`, `COMPLIANCE_CREDENTIAL`, `SCHEDULE`, `SYSTEM`, `SERVER_ADMIN`. |
| `credential` | FK → `ComplianceCredential`, `SET_NULL`, null | Plus `credential_id_snapshot` (integer) so the ID survives if the credential is deleted. |
| `matter_id` | CharField(100), null | |
| `hold_id` / `export_id` / `schedule_id` / `destination_id` / `delivery_id` | IntegerField, null | Plain integers, not FKs, so the audit trail never cascades. |
| `scope` | JSONField, null | `{custodian_ids, start_date, end_date, channel_ids, include_direct_messages, incremental_since}`. |
| `destination_identity` | CharField(600), null | Never contains secrets. |
| `outcome` | PositiveSmallIntegerField | `SUCCESS=1`, `FAILURE=2`, `REFUSED=3`. |
| `extra_data` | JSONField, default `{}` | Type-specific details, such as the target user for a grant or revoke, `failure_reason`, and the old and new values for changes. |

**Immutability** (FR-043): `save()` raises an error if `self.pk` is
already set. A migration installs a `BEFORE UPDATE` trigger that raises
an exception. No code path deletes rows except the realm cascade.

**Index**: `(realm_id, event_time)`, and `(realm_id, event_type, event_time)`.

**Event types** (FR-040). Each maps to exactly one action:

| Value | Name | Emitted by |
|---|---|---|
| 1 | `COMPLIANCE_PERMISSION_GRANTED` | `do_change_realm_permission_group_setting` (per added user) |
| 2 | `COMPLIANCE_PERMISSION_REVOKED` | same (per removed user); also on role→guest / deactivation of an operator |
| 10 | `HOLD_CREATED` | `do_create_legal_hold` |
| 11 | `HOLD_MODIFIED` | `do_update_legal_hold` (description, custodians added or removed) |
| 12 | `HOLD_RELEASED` | `do_release_legal_hold` |
| 13 | `SCRUB_BLOCKED_BY_LEGAL_HOLD` | user, realm, and demo-org scrub/delete guards |
| 14 | `LEGAL_HOLD_OVERRIDDEN` | the server-admin `--override-legal-holds` flag |
| 20 | `EXPORT_CREATED` | `do_create_compliance_export` |
| 21 | `EXPORT_STARTED` | worker |
| 22 | `EXPORT_COMPLETED` | worker (`extra_data.status`: completed or completed_with_exceptions or failed) |
| 23 | `EXPORT_CANCELLED` | `do_delete_compliance_export` on a queued or running job |
| 24 | `EXPORT_DELETED` | `do_delete_compliance_export` |
| 25 | `EXPORT_EXPIRED` | maintenance command |
| 26 | `DOWNLOAD_LINK_ISSUED` | `do_issue_compliance_download_link` |
| 30 | `DELIVERY_SUCCEEDED` | worker |
| 31 | `DELIVERY_FAILED` | worker (final failure only) |
| 32 | `DESTINATION_CREATED` | |
| 33 | `DESTINATION_CHANGED` | including secret rotation and deactivation |
| 40 | `SCHEDULE_CREATED` | |
| 41 | `SCHEDULE_CHANGED` | including resume and owner change |
| 42 | `SCHEDULE_SUSPENDED` | |
| 43 | `SCHEDULE_DELETED` | |
| 50 | `CREDENTIAL_MINTED` | |
| 51 | `CREDENTIAL_REVOKED` | user or system |
| 60 | `AUDIT_LOG_EXPORTED` | `GET /compliance/audit_log` |

"Automation credential used for a state-changing or data-access action"
(FR-040) is not a separate event type. Every audited action records
`credential_type=COMPLIANCE_CREDENTIAL` and `credential_id`, so each such
use appears as exactly one entry (FR-042, SC-003).

---

## Relationships (overview)

```
Realm 1─* LegalHold 1─* LegalHoldCustodian *─1 UserProfile
Realm 1─* ComplianceCredential *─1 UserProfile(created_by)
Realm 1─* ComplianceDestination
Realm 1─* ComplianceExportSchedule ─? ComplianceDestination
Realm 1─* ComplianceExport ─? ComplianceExportSchedule, ─? ComplianceDestination, ─? ComplianceCredential
          ComplianceExport *─* UserProfile (custodians), *─* Stream (channels)
          ComplianceExport 1─* ComplianceDelivery *─1 ComplianceDestination
Realm 1─* ComplianceAuditLog (integer references only)
Realm ─1 UserGroup (can_manage_compliance_group)
```
