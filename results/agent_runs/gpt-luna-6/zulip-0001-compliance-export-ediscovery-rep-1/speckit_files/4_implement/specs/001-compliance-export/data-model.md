# Data Model: Compliance Export & eDiscovery API

All records are scoped to one Zulip `Realm` unless noted. Identifiers below are conceptual; implementation should follow the repository's model, migration, and foreign-key naming conventions. Do not cascade-delete evidence or active holds as a side effect of deleting an operator or custodian.

## Entities

### Compliance operator

An active, realm-scoped grant associated with one `UserProfile`.

- `user_profile`: unique foreign key to the member receiving the grant.
- `granted_by`: owner who granted the role; nullable only if that owner is later deleted.
- `granted_at`: grant timestamp.
- Grant/revoke history is retained in the compliance audit trail; revocation removes or deactivates current authorization but does not rewrite past audit events.
- Validation: target must be an active non-bot member in the same realm; only an owner can grant or revoke; feature must be enabled to use the API.

### Compliance custodian

A stable identity for a person whose content can be preserved or exported. This protects audit and hold scope from profile deactivation/deletion.

- `realm`: owning organization.
- `user_profile`: nullable link to the current profile.
- `source_user_id`: immutable original Zulip user id used to match live and archived message authorship.
- `identity_snapshot`: minimum identifying fields needed for export attribution, captured at hold/scope creation and updated only through an auditable action if required.
- Validation: unique per `(realm, source_user_id)`; active holds prevent deletion of this stable identity. Account deactivation does not remove it.

### Legal hold and hold custodians

`ComplianceHold` records the matter-specific instruction; a join table associates one or more custodians.

- Hold fields: `realm`, `matter_name` (and optional customer matter reference), `created_by`, `created_at`, `released_by`, `released_at`, and optional release reason.
- Hold-custodian fields: `hold`, `custodian`, and creation timestamp.
- State: `ACTIVE` while `released_at` is null; `RELEASED` otherwise. Release is terminal for that hold. A new instruction creates a new hold.
- Validation: one or more unique custodians from the same realm; creator/releaser must be an authorized operator when the action occurs; a hold is confidential from affected custodians.
- Preservation invariant: a custodian's live or archived message content and related rows/attachments remain exportable while any active hold references that custodian. Releasing one hold leaves protection in place when another active hold still references the custodian.
- Archive cleanup must apply protection at message granularity, even if the surrounding Zulip `ArchiveTransaction` contains unrelated messages. Rows that were permanently vacuumed before the hold existed cannot be restored.

### Delivery destination

A reusable, realm-scoped target with secrets encrypted at rest and never returned by read APIs.

- Common fields: `realm`, `name`, `type` (`WEBHOOK` or `S3_COMPATIBLE`), `created_by`, `created_at`, `updated_at`, `disabled_at`, and non-secret connection metadata.
- Webhook fields: HTTPS endpoint and optional encrypted signing/authorization secret.
- S3-compatible fields: bucket, region, endpoint URL, object prefix, access key id, and encrypted secret access key (or equivalent provider credentials).
- Validation: HTTPS endpoint; no loopback, link-local, or cloud metadata target; private network targets require deployment allow-list configuration; no redirects during webhook fetch; destination must belong to the request realm.
- Responses expose a destination id, type, and safe metadata only. Updates and deletion are audited. A destination referenced by a schedule or pending delivery cannot be hard-deleted.

### Compliance export job

One immutable request or one distinct scheduled run.

- Core fields: `realm`, `matter_name`/reference, `created_by`, optional `credential`, optional `schedule`, `requested_at`, `started_at`, `finished_at`, `status`, `status_detail`, and `content_boundary_at`.
- Scope fields: immutable custodian snapshot and source IDs; optional selected channel ids and channel-name snapshots; inclusive local start/end dates; the organization's timezone at request time; normalized UTC start and exclusive end instants; source high-water marks.
- Destination: optional destination foreign key plus a safe destination snapshot so later edits do not change an accepted job's target.
- Status transitions: `REQUESTED` → `SNAPSHOTTING` → `PACKAGING` → `SUCCEEDED`, `INCOMPLETE`, or `FAILED`. Empty scope may finish `SUCCEEDED` with zero records. No partial or uncertain export may be represented as `SUCCEEDED`.
- Validation: at least one custodian; all custodians/channels belong to the realm and are active or represented by a retained custodian snapshot; `start_date <= end_date`; accepted channel filters do not exclude custodian direct messages; all bounds use the request-time org timezone.
- The job records source counts and omission/error details by data category so completeness can be reviewed and failures diagnosed.

### Export bundle and delivery attempts

`ComplianceExportBundle` stores artifact lifecycle separately from the export run. `ComplianceDeliveryAttempt` stores each outbound attempt.

- Bundle fields: `job`, encrypted-at-rest artifact storage key/path, archive format version, checksum, size, created timestamp, delivered timestamp, expiry timestamp, deleted timestamp, and wrapped per-bundle encryption key/key identifier.
- Bundle state: available until expired or deleted. Undelivered bundles default to a configurable 30-day expiry; delivered bundles follow the configured delivered-bundle retention policy in the spec. Expiry/deletion invalidates any download link.
- Delivery attempt fields: `job`, `destination`, attempt number, started/finished timestamps, state, transient/permanent classification, safe response summary, and retry-after timestamp.
- Delivery state transitions: `PENDING` → `IN_PROGRESS` → `DELIVERED` or `RETRYING` → `FAILED`; each attempt remains visible and linked to the parent job.
- An authorized download or webhook fetch decrypts the at-rest artifact while streaming the usable, versioned archive over HTTPS. S3-compatible delivery decrypts the at-rest copy and uploads the usable archive directly using the destination snapshot; destination-side encryption follows customer bucket policy.

### Scheduled export

A recurring weekly configuration; every occurrence creates a separate `ComplianceExportJob` linked back to it.

- Fields: `realm`, matter, creator, immutable custodian/channel/date scope template, destination, weekly cadence, weekday and local time, timezone, `next_run_at`, `last_successful_run`, state (`ACTIVE`, `PAUSED`, `DELETED`), and timestamps.
- Validation: initial release supports weekly recurrence; target timezone must be valid; scope and destination are revalidated at dispatch.
- Baseline invariant: only a successful complete run advances `last_successful_run`; failed/incomplete runs remain in history and do not become the source baseline for the next run.
- Run records identify the previous successful run and the interval they cover. The initial run is a complete export; later runs include new or changed responsive content since the previous successful run.

### Compliance automation credential

A revocable credential with fixed compliance-only authorization, independent of ordinary Zulip user API keys.

- Fields: `realm`, `issued_to` operator, credential identifier, secret hash, created timestamp, optional expiry, revoked timestamp, and last-used timestamp.
- The cleartext secret is returned only at mint time. Authentication resolves its issuer and realm, checks revocation/expiry and deployment feature state, and accepts the credential only on compliance routes.
- Routine use does not create a `UserSession` or appear in active-session lists. Each compliance action remains attributed to the issuer and credential.
- Credentials cannot grant/revoke operators or mint/revoke credentials.

### Compliance audit record

An append-only record for every role grant/revoke, hold create/release, export request/result, delivery outcome, bundle download/delete/expiry, schedule change/run, destination change, credential mint/revoke/use action, and audit export.

- Fields: `realm`, event timestamp, action, actor profile id when retained, actor identity snapshot, optional credential id, matter, hold/job/schedule/destination references, immutable scope snapshot, outcome, and safe detail JSON.
- Never store destination secrets, credential secrets, or signed download URLs. Retain records independently of profile deletion and artifact expiry.
- Audit export is a stable paginated JSON Lines representation of these records; pagination uses a stable timestamp/id cursor.

## Cross-entity invariants

- Every foreign-key relationship and serialized snapshot is realm-checked; authorization is not inferred from matching numeric IDs.
- The deployment feature setting gates operator grant/revoke, compliance reads/writes, token auth, download-link issuance, and worker delivery. Turning it off does not release holds or remove stored audit data.
- Audit events are written in the same transaction as state changes where possible; asynchronous outcomes append new events.
- A job's selected scope and destination snapshot cannot be modified after acceptance. Schedule edits affect only future runs.
- Removing a job invalidates its bundle and fetch capability and appends an audit event; it does not delete the audit history.
