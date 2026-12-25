# Data Model: Compliance Export & eDiscovery

New models live in `zerver/models/compliance.py`; all carry `realm` FK
(`on_delete=CASCADE`, so realm deletion is the only cascade removal).

## Realm (modified)

- `can_perform_compliance_actions_group` → `UserGroup` (RESTRICT, related_name `+`), default Nobody. Owner-only to change.

## LegalHold

| Field | Notes |
|---|---|
| realm, created_by (FK UserProfile, SET_NULL) | |
| matter_id | CharField(100), indexed with realm |
| created_at, effective_at | `effective_at` = when protection began (FR-012) |
| released_at, released_by | null while active |
| state (derived) | active iff `released_at IS NULL` |

Never deleted by any API (FR-006, FR-036).

## LegalHoldCustodian

`hold` FK, `user` FK (UserProfile, **PROTECT-equivalent**: user rows are anonymised, not removed), `profile_snapshot` JSON (non-secret fields captured at deletion of a held user; null otherwise). Unique `(hold, user)`. Index on `(user_id)` filtered to active holds via join for the retention anti-join.

Rule: a user is **held** iff a `LegalHoldCustodian` exists whose hold has `released_at IS NULL`.

## ComplianceExportJob

| Field | Notes |
|---|---|
| realm, created_by, matter_id | |
| custodian_ids | stored via `ComplianceExportJobCustodian` rows (or int array) |
| date_from, date_to | nullable dates, inclusive; validated `from <= to` |
| channel_ids | nullable int array; null = all participated channels + DMs |
| status | `pending → running → completed \| failed`; terminal `expired`, `deleted` |
| snapshot_at, started_at, finished_at, expires_at, deleted_at | |
| bundle_path, bundle_size_bytes, sha256, wrapped_data_key | bundle metadata (key wrapped) |
| result | JSON: counts, `omissions: [{type, id, reason}]`, error summary |
| delivery_type | null / `webhook` / `s3` |
| delivery_config | JSON; non-secret parts (URL, endpoint, region, bucket) |
| delivery_credentials_encrypted | binary; write-only |
| delivery_status | `none/pending/delivered/failed` |
| schedule | null / `daily/weekly/monthly`; `next_run_at`, `schedule_paused`, `parent` FK (self) , `window_end` |

Validation: custodians ⊆ realm users; channels ⊆ realm channels; non-empty custodians; HTTPS webhook; destination passes outbound policy.

## ComplianceDeliveryAttempt

`job` FK, `attempt_no`, `attempted_at`, `outcome` (success / transient_failure / permanent_failure / blocked), `http_status`, `error` (sanitised, no credentials/URLs with secrets), `next_attempt_at`.

## ComplianceToken

`realm`, `user`, `name`, `secret_hash` (SHA-256, unique), `created_at`, `last_used_at`, `revoked_at`. Secret returned only at creation.

## ComplianceAuditRecord (append-only)

`realm`, `actor` (FK SET_NULL), `token` (FK SET_NULL), `action` (enum: hold_created, hold_released, export_created, export_delivered, export_delivery_failed, bundle_downloaded, job_deleted, bundle_expired, group_changed, token_minted, token_revoked, access_refused, token_use_refused, schedule_paused), `matter_id`, `scope` JSON, `destination` JSON (redacted), `object_type/object_id` (plain ints, no FK so records outlive objects), `created_at`. DB trigger rejects UPDATE/DELETE; ORM mutation methods raise.

## State transitions

- Job: `pending → running → completed` (with omissions listed) or `failed`; `completed → expired` (scheduler) ; any → `deleted` (bundle removed, row and audit kept).
- Delivery: `none → pending → delivered` or `→ failed` after 5 attempts.
- Hold: `active → released` (terminal).
