# Research: Scheduled Backups

All items were resolved by reading the existing code. No NEEDS CLARIFICATION remain.

## R1. Where the feature lives
- **Decision**: Core `server/` + `app/` + `shared/`, not a plugin.
- **Rationale**: New models, policies, migrations and team preferences. Plugins (`plugins/*`) only register routes, tasks and processors.
- **Alternatives**: Plugin under `plugins/backups` was rejected because policies and migrations are core concerns.

## R2. Scheduling cadence
- **Decision**: Add `TaskInterval.FiveMinutes` handled in `server/services/cron.ts` (and the `/api/cron.*` route) with `BackupDispatchTask`. The dispatcher selects schedules with `nextRunAt <= now()` using `FOR UPDATE SKIP LOCKED`, creates a run, advances `nextRunAt` in the same transaction, and enqueues `BackupRunTask` in `afterCommit` (non-fatal).
- **Rationale**: Existing cron only supports `Day` and `Hour`. Spec requires about 5-minute granularity. Persisting `nextRunAt` makes catch-up produce one run after an outage (compute the next slot from now, not from the missed slot) and prevents double dispatch across multiple cron workers.
- **Alternatives**: Hourly dispatch (up to 1 hour late, rejected); BullMQ repeatable jobs (new pattern, not used elsewhere).
- **Note**: Deployments using only the external hourly cron hit the endpoint hourly. The route falls back to dispatching on `Hour` when no 5-minute call was ever received, mirroring the existing backwards-compat rule.

## R3. Time zone
- **Decision**: Store an IANA `timezone` on each schedule (default: creator's `User.timezone`, else `UTC`). Compute `nextRunAt` with `Intl.DateTimeFormat` offset resolution. Non-existent local times roll forward to the next valid instant. Repeated local times run once because `nextRunAt` is always strictly greater than the last slot.
- **Rationale**: `Team` has no time zone field; only `User.timezone` exists. Adding a team field is out of scope. The spec's "workspace time zone" is satisfied by a per-schedule value shown in the form.
- **Alternatives**: New `Team.timezone` preference (extra settings UI, deferred).

## R4. Archive generation
- **Decision**: `BackupRunTask` extends the `ExportJSONTask` approach. It loads collections as the system (no acting user), including private collections, and excludes `Collection.isPersonal`. It builds the zip with `ZipHelper.toTmpFile`, streams attachments with `AttachmentHelper.addToArchive`, enforces `BACKUP_MAX_ARCHIVE_SIZE` while writing, and uploads with `@aws-sdk/lib-storage` `Upload` from a read stream.
- **Rationale**: Export format version 2 already carries page ids, url ids and attachment ids. `ExportJSONTask` takes a user for permissions and email redaction. A shared `addCollectionToArchive` core is refactored to accept a "system" actor path that skips user policies, with emails excluded.
- **Alternatives**: Calling `ExportJSONTask` with a synthetic user (rejected: would depend on an individual user, violating FR-019).

## R5. Signed manifest
- **Decision**: `manifest.json` (written last) holds `{ manifestVersion, workspaceId, scheduleId, runId, createdAt, files: [{path, sha256, size}] }` plus `signature`, HMAC-SHA256 over the canonical JSON using a per-workspace key `HKDF(SECRET_KEY, salt=workspaceId, info="outline-backup-v1")`. Checksums are computed while entries are written. Verification uses `timingSafeEqual` (`server/utils/crypto.ts`).
- **Rationale**: Derived from existing `SECRET_KEY`, so no new secret. Rotation makes archives unverifiable, which the spec accepts (US5.4).
- **Verification order**: signature, workspace id, then streamed per-entry SHA-256 against the listed set, rejecting extra and missing entries, all before any DB or storage write. Entry-count and aggregate-byte limits via `ZipHelper.walk`.

## R6. S3 client and SSRF
- **Decision**: `BackupS3Client` builds an `S3Client` with `requestHandler: new NodeHttpHandler({ httpAgent, httpsAgent })` using `useAgent`/`RequestFilteringHttp(s)Agent`. Cloud: defaults (private blocked). Self-hosted: `allowPrivateIPAddress: true` and `denyIPAddressList` containing `169.254.169.254/32`, `169.254.170.2/32`, `fd00:ec2::254/128`, plus the Azure and GCP metadata names. Redirects are not followed by the AWS SDK; any 3xx is treated as a step failure. Endpoint URL is validated on save as well as on connect.
- **Rationale**: Reuses the vendored agent that already encodes the product's SSRF rules. The agent validates at connect time, which covers DNS rebinding.
- **Provider error bodies**: captured as text, truncated (4 KB), stripped of control characters, secret and access key id substrings redacted, rendered as plain text in the UI.

## R7. Default (server) credentials
- **Decision**: Empty keys means the SDK default provider chain. Allowed only when `env.isCloudHosted` is false and the actor is an admin. Rejected if destination bucket (and overlapping prefix) equals `AWS_S3_UPLOAD_BUCKET_NAME`, compared on bucket name plus resolved endpoint host. The check runs on save, check-connection, and at run time.
- **Rationale**: FR-004b.

## R8. Secret storage and read-back
- **Decision**: `@Encrypted` column (existing AES decorator) for the secret. Presenters return `accessKeyIdHint` (last 4), `secretHint` (last 4), and `secretFingerprint` = first 16 hex of HMAC-SHA256(derived key, secret). The secret is never serialized in events, audit changes, logs, or errors. Audit event `changes` use an allowlist.
- **Alternatives**: Returning secrets to admins (rejected by FR-008).

## R9. Retention safety
- **Decision**: After a successful upload, list `<folder>/` (non-recursive, `.zip` names matching `^\d{8}T\d{6}Z\.zip$`), then for candidates beyond the retention count read each candidate's manifest entry via ranged reads only when needed to confirm `scheduleId` (cache from `BackupRun` rows first: only delete keys that appear in this schedule's successful `BackupRun.archivePath` history; keys not in history are never deleted).
- **Rationale**: Deleting only paths we recorded is the strongest guarantee that manually placed files are untouched, and is cheap. The manifest check is defense in depth for archives whose run rows were purged after 90 days (those are matched via folder + timestamp name + manifest `scheduleId`).

## R10. Restore as new collection
- **Decision**: After verification, hand the verified archive to the existing JSON import path (`Import` with `IntegrationService.JSON` → `JSONImportsProcessor` → `JSONAPIImportTask`). Only collections the restorer can already read are included. The signed manifest list is the filter.
- **Rationale**: FR-025 says "as the existing JSON import". Reuse avoids a second importer.

## R11. Restore in place
- **Decision**: New `BackupRestoreTask` (idempotent, `attempts` retried with `Promise.allSettled` drain for parallel requests per AGENTS.md). Algorithm per page in tree order: load by `id` and `teamId` with `paranoid: false` under a row lock. Skip and report if the page is in another collection, belongs to a different workspace, or the restorer lacks `update` on it. If it exists, update via `documentUpdater` (new revision, restores `deletedAt = null`, parent and index). If absent, create via `documentCreator` with the original `id` and `urlId`. Pages created after the archive are never visited. Attachment ids are reused only when `Attachment.teamId` matches and the attachment is within the target collection scope; others are uploaded and content links rewritten. Progress is stored on the `BackupRun` row and broadcast over websockets.
- **Rationale**: FR-027/028. Matching by id inside workspace and target collection is the Security decision 6.
- **Idempotency**: Update is a no-op when content hash already equals archived content, so re-runs add no revisions or duplicates.

## R12. Permissions
- **Decision**: New policies `BackupDestination`, `BackupSchedule`, `BackupRun`. `can(user, "manageBackups", team)` = admin, or manager of at least one collection while `CollectionManagersCanBackup` is on, and `BackupsEnabled` is on. Schedule update split into `update` (touch one managed collection), `updateSensitive` (destination, prefix, retention, delete) and whole-workspace admin-only. See data-model.md.
- **Collection-manager definition**: user has `update` and `share`-level management, determined by `can(user, "update", collection)` plus `collection.isManager` via existing membership helpers, not mere write access.

## R13. Feature gating
- **Decision**: `env.BACKUP_ENABLED` (default true on self-hosted, operator can set false). Team preferences `BackupsEnabled` (default false until enabled by an admin) and `CollectionManagersCanBackup` (default true). On cloud: new `PlanFeature.ScheduledBackups` (Business, Enterprise) and `PlanFeature.HourlyBackups` (Enterprise). Plan downgrade is handled lazily: the dispatcher pauses hourly schedules with a `pausedReason` when the feature is missing.

## R14. Notifications and email
- **Decision**: New `NotificationEventType.BackupFailed`, `BackupFailedEmail` template. A `BackupEventsProcessor` handles `backup_runs.failed`, counts consecutive failures from `BackupRun` rows, and on the third schedules `BackupFailureNotificationTask` once per streak (tracked by `BackupSchedule.failureNotifiedAt`, reset on success). `beforeSend` respects notification settings. The body carries only schedule name, destination name and sanitized error.

## R15. Observability
- **Decision**: `Metrics` counters/histograms (existing `server/logging/Metrics`) for `backup.run.outcome`, `backup.run.duration`, `backup.archive.size`, `backup.restore.duration`, `backup.check.failure{provider}`. Audit via `Event` records with allowlisted `changes`.

## R16. Retention of history
- **Decision**: `CleanupOldBackupRunsTask` (daily cron) deletes `backup_runs` older than 90 days in batches via `findAllInBatches`.
