# Research: Scheduled Backups

All Technical Context unknowns are resolved below. Decisions were made autonomously (no one was available to answer questions) and follow existing patterns found in the repository.

## R1. Where the code lives

- **Decision**: Build as a first-party server plugin `plugins/backups/` (`plugin.json`, `server/index.ts`, `server/api`, `server/tasks`, `server/processors`, `server/presenters`, `server/policies`, `client/`), registered through `PluginManager` (`Hook.API`, `Hook.Task`, `Hook.Processor`, `Hook.Settings`). Models, migrations and shared enums stay in the core `server/models`, `server/migrations` and `shared/` because Sequelize models and policies are registered centrally.
- **Rationale**: `plugins/webhooks` is the closest analog (own models/tasks/processor/API, settings UI). Keeps the feature removable and the operator switch simple (plugin disabled → no API, no tasks).
- **Alternatives**: Put everything in core `server/routes/api` (rejected: much new surface in core, harder to gate). Policies/models in the plugin (rejected: `server/policies/index.ts` and `models/index.ts` are central registries).

## R2. Scheduling

- **Decision**: One `CronTask` (`ScheduleBackupsTask`, `TaskInterval.Hour`) enqueues a per-schedule `RunBackupTask` for each due, non-paused schedule. Due-ness is computed from `nextRunAt` (stored UTC, computed in the workspace time zone with `date-fns-tz`), not from wall-clock matching, so a missed slot yields exactly one catch-up run (set `nextRunAt` to the next future slot after enqueuing). DST: compute next slot via zoned time; a non-existent local time resolves forward, a repeated hour is not re-fired because `nextRunAt` already advanced.
- **Rationale**: Existing cron granularity is hourly/daily via `/api/cron.<period>`; schedules are whole-hour so hourly cron meets the "within 5 minutes" assumption only if the cron endpoint is hit on the hour — see R3 for the sweep. Row-level claim (`UPDATE … WHERE nextRunAt <= now RETURNING`, `FOR UPDATE SKIP LOCKED`) prevents double enqueue.
- **Alternatives**: Per-schedule repeatable BullMQ jobs (rejected: state lives in Redis, not recoverable, no pattern in repo). Minute cron (not supported by `TaskInterval`).

## R3. Five-minute firing accuracy

- **Decision**: Add the hourly sweep as the baseline, and make run start tolerant: the sweep picks up everything with `nextRunAt <= now`. Document in the quickstart that operators invoking `/api/cron.hourly` at the top of the hour achieve the ≤5 min target; stagger window for this task is set to `0` (no `partitionWindow`) so it is not delayed.
- **Rationale**: Matches current infrastructure; no new scheduler subsystem.
- **Alternatives**: New minute-level interval (rejected as a cross-cutting change to `CronTask`).

## R4. Run concurrency and "Run now"

- **Decision**: Single in-progress run per schedule enforced by a partial unique index on `backup_runs(scheduleId) WHERE type='backup' AND state IN ('queued','running')`. Run now inserts the row in a transaction; a unique violation returns a `{ alreadyRunning: true }` response and the client shows a toast. Task enqueued from `afterCommit` (non-fatal scheduling per repo rules).
- **Alternatives**: Redis lock (rejected: not durable, and AGENTS.md prefers DB-visible state for restores/imports).

## R5. Reusing JSON export for archive building

- **Decision**: Refactor `ExportJSONTask.addCollectionToArchive` into a reusable helper (`server/queues/tasks/ExportJSONTask.ts` keeps behavior; new shared `JSONExportHelper` under `server/models/helpers/`) that takes an explicit `teamId` scope and does **not** use `collection.structureFor(user)` (user-dependent) but the full `collection.documentStructure`, so runs are independent of any user (FR-014, FR-040). Backup runs then add `manifest.json` + `manifest.sig` and set `metadata.exportVersion = 2`; existing JSON import accepts versions 1 and 2.
- **Rationale**: Spec mandates the existing JSON format; user-independent content capture is required.
- **Alternatives**: New format (rejected by FR-021).

## R6. Streaming, size limit, manifest

- **Decision**: Build the zip to a temp file via `ZipHelper.toTmpFile` (existing), accumulating SHA-256 per entry in a passthrough while adding entries (`zip.addReadStream`/`addBuffer`), attachments streamed with `AttachmentHelper.addToArchive` and the abort signal. Track bytes written; abort and fail the run when `BACKUP_MAX_ARCHIVE_SIZE` (new env, default 20 GB) is exceeded. Upload the temp file to the customer bucket with `@aws-sdk/lib-storage` `Upload` (multipart, streaming), then delete the temp file. Manifest is written last as the final entries.
- **Alternatives**: Build in memory (rejected: 40 GB).

## R7. Signing

- **Decision**: HMAC-SHA256 over the canonical manifest JSON with a per-workspace key derived by HKDF from `env.SECRET_KEY` and the team id (`info = "backup-manifest-v1:" + teamId`). Manifest contains `teamId`, `scheduleId`, `runAt`, `files[{path, sha256, size}]`. Verification: signature (timing-safe compare), `teamId` equals actor's team, every listed checksum, and no unlisted files (except `manifest.json`/`manifest.sig`). Only-one-of-pair → tampered. Archives without either → "Created outside Scheduled Backups". Where signature fails but the manifest is intact and `SECRET_KEY` rotated cannot be proven; the message adds a hint when all checksums pass but only the signature fails ("key may have changed").
- **Alternatives**: Asymmetric keys per workspace (rejected: key storage complexity; spec says "bound to a server-side secret").

## R8. S3-compatible client and SSRF

- **Decision**: Use `@aws-sdk/client-s3` (already a dependency) with a custom `requestHandler` (`NodeHttpHandler`) whose http/https agents come from the existing filtering agent in `server/utils/fetch.ts` (`useAgent` from `request-filtering-agent`). On cloud (`env.isCloudHosted`), always block private/link-local; self-hosted honors `ALLOWED_PRIVATE_IP_ADDRESSES` (FR-005). Endpoint scheme `http` allowed (self-hosted/permitted addresses); validated at save and re-validated at use (DNS rebinding handled by the agent at connect time). Disable redirects following.
- **Rationale**: Reuses the instance's outbound protections as required.

## R9. Credentials and "own bucket" rule

- **Decision**: Credentials optional only when new env `BACKUP_ALLOW_DEFAULT_CREDENTIALS=true` and `!isCloudHosted`. Destination is refused if `bucket` and normalized endpoint equal the instance's file-storage (`AWS_S3_UPLOAD_BUCKET_NAME` + `AWS_S3_UPLOAD_BUCKET_URL`) regardless of credentials. Keys stored with the existing `@Encrypted` decorator. API returns `accessKeyIdHint` (last 4), `hasSecret`, and `secretFingerprint` = first 16 hex of HMAC-SHA256(secret, derived key) — non-reversible.

## R10. Check connection

- **Decision**: `backupDestinations.check` runs four sequential steps (PutObject of a small random file under `<prefix>/.outline-check/<uuid>`, ListObjectsV2 on the prefix, GetObject read-back compare, DeleteObject) each with a 20s `AbortSignal`. On error returns `{ step, ok:false, status, body }` with body truncated to 2 KB, control chars stripped, secrets redacted (replace occurrences of the access key id/secret). Accepts either `id` or unsaved settings (with optional `id` to reuse a saved secret when the secret is empty). Rate limited. Failures increment a metric labelled by provider.

## R11. Permissions

- **Decision**: New policies `backupDestination`, `backupSchedule`, `backupRun` in `server/policies/`. Team preference `TeamPreference.CollectionManagersCanBackup` (default true) and `TeamPreference.BackupsEnabled` (admin toggle; default true on self-hosted, per flag/plan on cloud). Schedule abilities computed from the user's `Collection` Manage ability per listed collection using existing `can(user,"update"/"manage", collection)` helpers (loaded with memberships in one query). Edit rules from FR-015/016 are implemented in a `BackupScheduleAccess` model helper and asserted at API level (field-level diffs: collections added/removed, destination/folder change) — policy answers "may edit at all", helper answers "may apply this change".
- **Cloud gating**: `PlanFeature.ScheduledBackups` (Business+Enterprise) plus a per-workspace beta flag; `PlanFeature.HourlyBackups` (Enterprise). Operator off-switch `BACKUPS_ENABLED` env (default true on self-hosted) checked in the plugin's `enabled` hook so API, tasks, UI are all absent.

## R12. Restore in place

- **Decision**: `RestoreBackupTask` (queued from `backups.restore`), running in a per-run context created with `createContext({user: starter, ip})` so each page write produces revisions and events like manual edits. Steps: (1) stream the zip from the destination to a temp file, (2) verify (R7), (3) per page: `Document.findByPk(id, {paranoid:false, rejectOnEmpty:false})` constrained by `teamId`; a row existing in another team is skipped and reported (never read beyond `teamId`/`id` existence check scoped by id only via an unscoped existence query that returns no data — implement as `where {id, teamId}` and on miss a separate `count` where `teamId != actor` for reporting, no field read). Update path uses `documentUpdater`-style command (new `documentRestoreFromBackup` command) with a new revision; deleted → `document.restore`-equivalent clearing `deletedAt` with original `id`/`urlId`; absent → create with explicit `id`/`urlId`. Parent resolved from archived `parentDocumentId`; missing parent → top level + reported. Cross-collection move only if actor can manage that collection. Document tree ordering restored by rebuilding `collection.documentStructure` positions for restored pages only (late-created pages untouched).
- **Idempotency/retry**: progress persisted in `backup_runs.progress` (counts) and per-page processing is naturally idempotent (match by id; second pass updates to identical content and skips creating a revision if content hash equals current content). Task is retryable (`attempts: 3`) with `Promise.allSettled` drain for any parallel work, per AGENTS.md.
- **Attachments**: `Attachment.findOne({where:{id, teamId}})`; reuse if found, else create via `attachmentCreator` with original id when free (otherwise new id and rewrite using existing `rewriteAttachmentReferences`), upload stream from the zip entry.

## R13. Restore as new collection / uploaded zip

- **Decision**: Reuse the existing JSON import pipeline (`Import` + `JSONAPIImportTask`) by passing the verified archive as an attachment. Uploaded zips go through the existing file-operation/attachment upload (preset `WorkspaceImport`) then `backups.restore` with `attachmentId`. Verification step runs before the import is created. The remote archive is copied into internal storage (as an `Attachment`) when restoring as new collection only after verification.
- **Rationale**: Honors FR-026/029 and existing entry-count/aggregate size limits in `ZipHelper`.

## R14. Archive browser

- **Decision**: `backups.archives` lists with `ListObjectsV2` under the destination prefix (paginated), filtering to `<folder>/<ISO>.zip` and mapping folder → schedule via `backup_schedules` (destinationId + folder). Non-admins see only schedules where they manage ≥1 collection; restorable collections intersect their managed collections. Requested `key` must start with `<destination prefix>/` after normalization (no `..`, no leading `/`); else 400.

## R15. Retention

- **Decision**: After a successful upload, list the schedule folder only (prefix `<folder>/` non-recursive via delimiter), keep keys matching `/^\d{8}T\d{6}Z\.zip$/` (UTC timestamp pattern `YYYYMMDDTHHmmssZ`), sort descending, delete those beyond `retention` with `DeleteObjects`. Never executed after a failed run.

## R16. Failure notifications

- **Decision**: `consecutiveFailures` on schedule; at exactly 3 emit event `backups.failed_streak` → processor sends `BackupFailedEmail` (new email template) and an in-app `Notification` (new `NotificationEventType.BackupFailed`) to the creator (if active) and admins. Reset on success. Email `beforeSend` re-checks recipient still active.

## R17. Events, audit, metrics

- **Decision**: New event names `backupDestinations.create|update|delete`, `backupSchedules.create|update|delete|run`, `backups.restore`, `backups.completed`, `backups.failed` (added to `server/types.ts` event unions and audit log labels). `changes` recorded via `Model.changeset` excluding `@Encrypted` fields. Metrics through the existing `Metrics` service (`server/logging/Metrics.ts`). 

## R18. Run history retention

- **Decision**: `CleanupOldBackupRunsTask` (daily CronTask) deletes `backup_runs` older than 90 days in batches; never touches the bucket.

## R19. "Last backed up" live updates

- **Decision**: Add `lastBackedUpAt` to collection presenter derived from latest successful run for schedules listing the collection (join table `backup_schedule_collections`, denormalized `collections.lastBackedUpAt` avoided; instead computed in presenter via one batched query). WebsocketsProcessor emits `collections.update`-like event `backups.completed` to collection channels so clients update the observable.

## R20. Client

- **Decision**: Settings → Backups (`plugins/backups/client`): tabs Schedules, Destinations, History; dialogs for destination, schedule, restore (`Collection → ⋯ → Restore from backup`). MobX stores `BackupDestinationsStore`, `BackupSchedulesStore`, `BackupRunsStore` with models under `app/models`, following webhooks. UI strings use `t()`; US English.

## R21. Testing

- **Decision**: Vitest server tests for policies, access helper (FR-015/016 matrix), schedule math (DST), signing/verification, prefix validation, retention, restore matching incl. cross-workspace ids, API routes. S3 interactions use a MinIO-less fake: an in-process `aws-sdk-client-mock` style stub if present, otherwise a local HTTP S3 stub in `plugins/backups/server/test/`. Tasks that mock modules start with `// @vitest-isolate true`.
