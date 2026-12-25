# Data Model: Compliance Export & eDiscovery

All new models live in `zerver/models/compliance.py` unless noted. Every
table has a `realm` foreign key (CASCADE) and every query filters on it.
Externally visible identifiers are `public_id` UUIDs; integer pks never
appear in the API (FR-026).

## Changes to existing models

| Model | Change |
|---|---|
| `Realm` | `can_operate_compliance_group` (FK to `UserGroup`, default Nobody; only Nobody/user-defined or anonymous groups of direct users; no role-based system groups) |
| `ArchiveTransaction` | `legal_hold_protected` BooleanField(default=False, db_index=True); vacuuming skips rows where it or `protect_from_deletion` is true |
| `RealmAuditLog` | new event types (1101-1115, see below); no schema change |

## LegalHold
| Field | Notes |
|---|---|
| `public_id` | UUID, unique |
| `realm`, `matter_id` | `matter_id` text (<=100), unique together with realm among *active* holds (partial unique index); reuse after release allowed |
| `created_by` | FK UserProfile (SET_NULL), `created_at` |
| `released_at`, `released_by` | null while active |

**Rules**: custodians must all belong to `realm` (validated before any insert, in one transaction: FR-010); duplicate custodian entries are merged; same matter active twice is rejected with a clear error.
**State**: `active -> released` (terminal).

## LegalHoldCustodian
`hold` FK, `user` FK (UserProfile; bots and deactivated users allowed), unique (`hold`, `user`); index on `user`. A user is *held* iff a row exists whose hold has `released_at IS NULL`.

## HeldUserDeletionRequest
`user` FK (unique), `requested_at`, `acting_user`, `delete_messages` bool. Created when account deletion is requested for a held user; consumed (identity overwrite completed) when the last hold covering the user is released.

## ComplianceExportJob
| Field | Notes |
|---|---|
| `public_id`, `realm`, `created_by`, `via_token` (FK ComplianceToken, null) | |
| `matter_id` | optional text |
| `scope_custodian_ids` | JSON list of user ids |
| `scope_date_start`, `scope_date_end` | nullable, `[start, end)` on `date_sent`, start < end |
| `scope_channel_ids` | JSON list, null = all participated channels and DMs |
| `state` | `queued, running, succeeded, partially_failed, failed, deleted, expired, cancelled` |
| `delivery_state` | `none, pending, retrying, delivered, failed` |
| `progress` | JSON: `phase`, `messages_done`, `messages_total`, `files_done`, `files_total` |
| `point_in_time` | timestamp stated in the manifest |
| `omissions_count`, `manifest_sha256`, `bundle_sha256`, `bundle_size_bytes` | |
| `bundle_path` | storage path of encrypted bundle (internal, not serialized) |
| `wrapped_data_key` | binary, internal |
| `destination` | FK ComplianceDeliveryDestination (null) |
| `schedule` | FK ComplianceExportSchedule (null) |
| `attempt_count`, `next_attempt_at`, `last_delivery_error_category` | |
| `created_at`, `started_at`, `finished_at`, `expires_at`, `deleted_at` | `expires_at = finished_at + retention` |

**Transitions**: `queued -> running -> succeeded | partially_failed | failed`; `succeeded|partially_failed|failed -> deleted` (operator) or `expired` (scheduler); `queued|running -> cancelled` (feature disabled). Deleting a job removes the bundle object and nulls `bundle_path`; the row and its audit entries remain.
**Invariant**: `omissions_count > 0` implies `state = partially_failed`.

## ComplianceDeliveryDestination
| Field | Notes |
|---|---|
| `kind` | `webhook` or `s3` |
| `webhook_url` | https only |
| `s3_endpoint_url`, `s3_region`, `s3_bucket`, `s3_key_prefix` | endpoint optional (AWS default) |
| `encrypted_credentials` | binary AES-GCM blob (S3 access key id and secret, optional webhook bearer secret); never serialized or logged |
| `public_summary` | derived dict used for API/audit: kind, host, bucket, region, path without query |

## ComplianceExportSchedule
`public_id`, `realm`, `created_by`, `matter_id` (optional, links to hold lifecycle), scope fields as in the job (custodians, channels), `interval` (`daily|weekly`), `start_at`, `next_run_at`, `last_cutoff`, `destination` FK, `active`, `cancelled_at`, `cancel_reason` (`operator|hold_released|feature_disabled`).
**Rule**: each run creates a job with `scope_date_start = last_cutoff` and `scope_date_end = run cutoff`, then sets `last_cutoff` to that cutoff in the same locked transaction (R-13).

## ComplianceToken
`public_id`, `realm`, `owner` FK UserProfile, `name`, `token_hash` (sha256, unique), `created_at`, `last_used_at`, `revoked_at`, `revoked_by`. Valid iff not revoked, owner active, realm active, owner currently in compliance group.

## Audit event types (RealmAuditLog, `extra_data` shapes)
| Type | Event | `extra_data` keys |
|---|---|---|
| 1101 | COMPLIANCE_HOLD_PLACED | hold_id, matter_id, custodian_ids |
| 1102 | COMPLIANCE_HOLD_RELEASED | hold_id, matter_id, custodian_ids |
| 1103 | COMPLIANCE_EXPORT_CREATED | job_id, matter_id, scope, destination |
| 1104 | COMPLIANCE_EXPORT_FINISHED | job_id, state, omissions_count |
| 1105 | COMPLIANCE_EXPORT_DELIVERED | job_id, destination |
| 1106 | COMPLIANCE_EXPORT_DELIVERY_FAILED | job_id, destination, error_category |
| 1107 | COMPLIANCE_DOWNLOAD_LINK_ISSUED | job_id, expires_at |
| 1108 | COMPLIANCE_BUNDLE_DELETED | job_id, reason (`operator`) |
| 1109 | COMPLIANCE_BUNDLE_EXPIRED | job_id |
| 1110 | COMPLIANCE_GROUP_CHANGED | old_value, new_value |
| 1111 | COMPLIANCE_TOKEN_MINTED | token_id, name |
| 1112 | COMPLIANCE_TOKEN_REVOKED | token_id |
| 1113 | COMPLIANCE_ACCESS_DENIED | endpoint, reason |
| 1114 | COMPLIANCE_SCHEDULE_CREATED / CANCELLED | schedule_id, matter_id, reason |
| 1115 | COMPLIANCE_USER_DELETION_DEFERRED / COMPLETED | user_id |

Every entry sets `acting_user` to the operator and, for token requests, `token_id`. Destination data is only `public_summary`. The `COMPLIANCE_*` set is exposed as a constant list for filtering and for tests asserting no secrets.

## Bundle layout (not a table)
Standard realm-export layout (`realm.json`, `messages-NNNNNN.json`, `attachment.json`, `uploads/`, `avatars/`, `emoji/`) plus `manifest.json`: `{export_version, scope, point_in_time, counts{messages, reactions, edits, attachments, users, streams, ...}, omissions[{type, id, reason}], files{path: sha256}}`.
