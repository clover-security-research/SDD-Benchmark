# Data Model: Compliance Export & eDiscovery API

This model is realm-scoped. Every API query and worker lookup must constrain records by the authenticated realm, and no artifact, credential, hold, destination, or audit event may be resolved by an unscoped client-supplied ID.

## Entities

### Realm compliance setting

Add `compliance_exports_enabled: bool` to `Realm`, default `false`.

- Only realm owners may enable or disable the feature.
- All compliance reads, writes, workers, and token-authenticated requests recheck the setting.
- Disabling the setting blocks new actions and downloads. Accepted jobs retain their initiating actor and recorded outcome; workers stop before publishing or delivering a new artifact if the setting has been disabled.

### Compliance access grant

One realm member may have an active grant with capability `operator` or `auditor`.

- Fields: realm, member, capability, granted_by, granted_at, revoked_by, revoked_at, active.
- Unique active grant per `(realm, member, capability)`; grantor and subject must belong to the same realm.
- The default is no grant. Owners can grant/revoke either capability. An operator can manage holds, exports, schedules, destinations, and credentials; an auditor can read and export the compliance audit trail only.
- Access checks require an active member, active grant, enabled realm feature, and matching capability. Owner/admin status does not imply a grant.

### Legal hold

One matter-level hold that is confidential from custodians.

- Fields: realm, matter identifier, created_by, created_at, released_by, released_at, state (`active`/`released`), optional reason/description.
- Relationships: one-to-many `ComplianceHoldCustodian` records.
- Validation: matter identifier is non-empty; at least one same-realm active or deactivated member is selected; unknown/cross-realm IDs reject the whole transaction; a hold cannot be released twice.
- State transition: active → released only. Releasing is audited. Content is unprotected only after no other active hold covers that custodian.

### Compliance hold custodian

Join row between a hold and a custodian, with durable identity context.

- Fields: hold, custodian `UserProfile` reference when retained, stable source user ID, full-name/email identity snapshot, added_at.
- One row per `(hold, custodian)`. Store the identity snapshot when the hold is created and refresh/preserve it before user deletion or scrubbing.
- A custodian may be deactivated or deleted after the hold is created; their snapshot and held message content remain interpretable until all holds release.

### Compliance preservation archive

Join between a custodian and a custodian-isolated `ArchiveTransaction`.

- Fields: realm, custodian identity key/snapshot, `ArchiveTransaction`, created_at.
- Unique transaction reference. The transaction must have `protect_from_deletion=True` while the custodian has at least one active hold and may contain only that custodian's preserved messages.
- Hold creation migrates eligible archived messages into a dedicated transaction. Future live-message deletions/retention for the custodian use protected transactions recorded here. Release clears protection only after the final active hold, allowing normal archive cleanup later.
- This model is an internal lifecycle link; it is not visible to end users or included as a public API resource.

### Compliance export job

One requested, scheduled, or audit export execution.

- Fields: realm, matter identifier, initiating operator/credential snapshot, requested_at, started_at, completed_at, failed_at, state (`queued`, `in_progress`, `completed`, `failed`, `deleted`), requested scope, resolved scope summary, range start/end UTC, progress counters, completeness status, sanitized error/omission list, source version, manifest version.
- Relationships: zero or one destination, zero or one artifact, many delivery attempts, many audit events (non-cascading from the audit event side).
- Scope contains custodian IDs plus identity snapshots, requested channel IDs, resolved channels and DM conversation identifiers, and inclusive UTC time bounds. Invalid IDs/ranges reject before creating a job. Empty resolved scope is valid and can complete.
- State transitions: queued → in_progress → completed/failed; completed/failed → deleted when explicitly deleted. Terminal jobs cannot return to in_progress. Retries use persisted attempt state and remain idempotent by job ID.
- `completed` requires no required omissions and a passing bundle manifest/restore-format validation. Known incomplete data is listed and must leave the job `failed` or a distinct non-success state, never `completed`.

### Compliance export artifact

Encrypted bundle associated with a completed export job.

- Fields: job, private storage backend/key, encryption format/key version, plaintext and ciphertext checksums, byte size, created_at, expires_at, deleted_at, successful_delivery_at.
- Bundle contains a versioned manifest, included content/metadata/attachment files, checksums and source/scope metadata. It excludes delivery secrets and ordinary user API keys.
- Undelivered artifacts default to 30-day expiry. Delivered artifacts remain until explicit deletion or a configured realm expiry policy removes them. Artifact deletion removes object data but keeps job and audit history.

### Compliance delivery destination

Customer-configured HTTPS webhook or S3-compatible endpoint.

- Fields: realm, display name, type (`webhook`/`s3`), webhook URL or endpoint URL, S3 bucket and region, encrypted credentials, created_by, created_at, updated_at, disabled_at.
- Validation: HTTPS only; S3 endpoint supports a customer-provided host; reject URL user-info, link-local/cloud metadata targets, and unsafe redirects. Permit RFC1918 endpoints for customer-hosted services. Secret fields are write-only in API responses.
- Deleting/disabling a destination prevents future delivery but does not erase past sanitized audit snapshots.

### Compliance delivery attempt

One attempt to deliver an artifact.

- Fields: job, destination snapshot, attempt_number, queued_at, started_at, finished_at, state (`queued`, `in_progress`, `succeeded`, `failed`, `retry_wait`), next_attempt_at, HTTP/S3 outcome code, sanitized error category.
- Retry temporary failures with backoff. Permanent failures stop automatic retry but leave the bundle downloadable and eligible for explicit retry. Attempts never contain plaintext credentials or signed bundle URLs.
- A recurring schedule's successful-content boundary advances only when its export and configured delivery reach the required success condition.

### Compliance export schedule

Recurring export instruction for a matter and scope.

- Fields: realm, matter identifier, scope, cadence, timezone (UTC), next_run_at, last_successful_boundary, enabled, destination, created_by, created_at, updated_at.
- A run receives a persisted idempotency key. Failed export or delivery does not advance `last_successful_boundary`; the next successful incremental bundle starts from that last successful boundary.
- Deleting/pausing a schedule prevents future dispatch but keeps associated job and audit history.

### Compliance automation credential

Revocable API secret for an approved integration.

- Fields: realm, creator/operator, non-secret identifier/prefix, hashed verifier, capabilities, created_at, last_used_at, revoked_at.
- Secret is generated once and returned only at creation. At every request, validate verifier, realm feature flag, active operator grant, and requested compliance capability. Revocation and operator-grant revocation take effect immediately.
- Routine authentication/polling does not create session-list or ordinary audit-list noise. Material actions create `ComplianceAuditEvent` rows attributed to the associated operator and credential identifier.

### Compliance audit event

Durable snapshot of a material compliance action.

- Fields: realm, event type, actor user ID/identity snapshot, credential identifier when relevant, matter identifier, timestamp, scope snapshot, safe destination snapshot, outcome, optional job/hold/destination references with `SET_NULL` behavior.
- Event types include grant/revoke, hold create/release, export create/complete/fail/delete, delivery attempt/result, download URL issuance, schedule changes, credential create/revoke, and audit export.
- Application interfaces are append-only. Job, bundle, destination, and user deletion must not cascade-delete audit events. Retain under the realm audit retention policy.
- Never store access tokens, endpoint secrets, signed URLs, or message content in the event.

## Important invariants

1. Every non-audit data object belongs to one realm, and every referenced actor, custodian, channel, and destination is checked against that realm.
2. A protected archive transaction contains only one custodian's messages; mixed transactions are split before protection.
3. An archive transaction remains protected while at least one active hold covers its custodian. Release never directly deletes messages.
4. An export's declared resolved scope matches its included records; the manifest reports any omission and prevents false success.
5. A schedule's incremental boundary is monotonic and advances only after a successful run/delivery.
6. Audit records survive deletion of related job/artifact rows and never contain secret values.
