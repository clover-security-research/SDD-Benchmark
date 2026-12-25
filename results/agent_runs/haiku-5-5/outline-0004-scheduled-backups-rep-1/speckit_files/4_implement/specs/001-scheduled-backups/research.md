# Research: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question for the plan. No `NEEDS CLARIFICATION` marker remains in the Technical Context. Decisions were taken without a human to answer, as the task brief allows, and each one can be revisited.

## Codebase findings that drive the decisions

- **JSON export** (`server/queues/tasks/ExportJSONTask.ts`) writes a zip with one `<collection>.json` per collection, attachments under `attachments/`, and `metadata.json` with `exportVersion: 1`. Nothing in `server/` or `shared/` reads `exportVersion` apart from the writer.
- **JSON import** (`server/queues/tasks/JSONAPIImportTask.ts`, `JSONImportsProcessor.ts`) runs from an uploaded `FileOperation`/`Import`. It creates new page and attachment identifiers from the archive's external ids. This is the "new collection" restore path.
- **Zip helper** (`server/utils/ZipHelper.ts`) uses `yazl` for writing (`toTmpFile`) and `yauzl` for reading (`walk`, `toFileTree`), and already enforces per-entry and aggregate size limits and an error type for oversized archives.
- **Storage**: `server/storage/files/S3Storage.ts` is the app's own file storage (attachments). It is configured by `AWS_*` env vars. There is no per-destination S3 client today. `BaseStorage.store` accepts `Buffer | Uint8Array | Blob | string | Readable` plus `key`, which covers the upload path.
- **Secrets**: `server/models/decorators/Encrypted.ts` encrypts column values with AES-256-CBC keyed by `SECRET_KEY`. `IntegrationAuthentication` and `WebhookSubscription` already use it.
- **Scheduling**: `server/services/cron.ts` runs `CronTask` subclasses on a daily and hourly interval (`TaskInterval`), with optional stagger windows. There is no minute-level interval. Bull queues (`server/queues/queue.ts`) support delayed jobs.
- **Locks**: `server/storage/LockHelper.ts` (Redis `acquire`/`tryAcquire`) and `Redis.ephemeralClient` are the repo's lock and cache primitives.
- **Plans**: `shared/utils/PlanHelper.ts` maps `Plan` (Community, Standard, Business, Enterprise, Legacy) to `PlanFeature`s. `env.isCloudHosted` distinguishes the cloud service.
- **Team preferences**: `shared/types/team.ts` defines `TeamPreference`; `Team.getPreference` reads them.
- **Collection permissions**: `CollectionPermission` is `Read`, `ReadWrite` and `Admin`. `UserMembership` holds the per-collection permission.
- **Commands to reuse**: `server/commands/documentRestorer.ts`, `documentUpdater.ts`, `documentCreator.ts`, `documentPermanentDeleter.ts`, `attachmentCreator.ts`, plus `server/models/helpers/AttachmentHelper.ts`.
- **Tests**: Vitest with `TZ=UTC`, server tests colocated, `server/test/` holds the factories and mocks.

## Decision 1: Scheduling precision with an hourly cron

- **Decision**: Keep the existing `CronTask` mechanism for an hourly backstop sweep (`BackupSchedulesDueTask`), and in addition enqueue a Bull delayed job per schedule for its exact next due time. The job is created or replaced when a schedule is created, edited, paused or resumed, and after each run.
- **Rationale**: "Daily at 02:00" needs minute precision, and the cron supports only daily and hourly intervals. A delayed job fires at the due time. The hourly sweep recovers schedules whose delayed job was lost (Redis restart) by running any schedule with `nextRunAt <= now` and no run in progress.
- **Alternatives considered**:
  - Add a `Minute` interval to `TaskInterval` and sweep every minute. Rejected: it changes shared cron infrastructure that every task uses, and a per-minute sweep of every workspace is more database load than the feature needs.
  - Hourly cron only. Rejected: runs would start up to an hour late, which breaks the 02:00 promise.
  - A single long-running timer in the worker. Rejected: it does not survive restarts and is hard to test.

## Decision 2: One run in progress per schedule

- **Decision**: Enforce with a PostgreSQL partial unique index on `backup_runs (schedule_id) WHERE state = 'running'`. Starting a run inserts the row; a unique violation returns the "already in progress" notice (FR-014).
- **Rationale**: The constraint is atomic across all workers and survives crashes. A crashed worker leaves a `running` row, which a sweep marks `failed` after a timeout (see Decision 9).
- **Alternatives considered**: `LockHelper` with Redis. Rejected as the primary guard because a lock can expire during a long run and must be extended; it is kept as an optional cache-level hint only if needed.

## Decision 3: Who a run executes as

- **Decision**: Runs execute under a system context bound to the schedule's workspace. Policy checks happen when a schedule is created or edited (FR-013), not during the run. The run includes exactly the collections in scope, found by `teamId` and the schedule's collection list, excluding personal collections (FR-010).
- **Rationale**: FR-011 requires runs to continue after the creator leaves or loses access. The archive's content is determined by the schedule's scope, not by a person's permissions.
- **Alternatives considered**: Run as the creator. Rejected: breaks FR-011. Run as the first workspace admin. Rejected: an arbitrary person, and it still breaks when that admin leaves.
- **Implementation note**: `ExportJSONTask` currently calls `can(user, ...)` for email visibility and attachment access. The backup writer takes an explicit scope and a flag for including emails (set to false for backups, because archives are restored by admins and the spec does not require user emails), so it does not depend on a user object.

## Decision 4: Signing the manifest

- **Decision**: `manifest.json` lists the workspace id, schedule id, run id, run time (UTC ISO 8601) and every other file in the archive with its path, SHA-256 and size. It is signed with HMAC-SHA256. The signing key is derived from `SECRET_KEY` with HKDF-SHA256 (info label `outline:scheduled-backups:manifest:v1`). The signature is stored in a `signature` field inside the manifest (over the canonical JSON of all other manifest fields).
- **Rationale**: An HMAC with a server-only key meets "a key that only the server can produce" (FR-021). It needs no new key-management system, uses Node's built-in `crypto`, and matches the spec's assumption that the key derives from the server secret. Verification uses `crypto.timingSafeEqual`.
- **Alternatives considered**:
  - Asymmetric signing (Ed25519) with a separate key pair. Rejected for this release: it needs a new key to store, rotate and back up, and the spec explicitly accepts deriving from the server secret.
  - Checksums only. Rejected by FR-023 and the reasoning in plan.md's Complexity Tracking.
  - Signing with `SECRET_KEY` directly. Rejected: derived keys stop a manifest signature from being reused as an encryption key or in another context.
- **Risk**: Rotating `SECRET_KEY` breaks verification of old archives. The spec accepts this; operators must document it, and archives are never deleted automatically.

## Decision 5: Atomic upload and no partial archives

- **Decision**: Build the zip in a temporary file (`ZipHelper.toTmpFile`), check the size against the configured maximum before any upload (FR-039), then upload once with a single `PutObject` to the final key. On failure, delete any object at that key and record the run as `failed`.
- **Rationale**: S3 makes a single `PutObject` atomic: readers see either the old state or the full object, never a partial file. This satisfies "no partial archive left in the folder" without a staging prefix. Multipart uploads are aborted by the SDK on error.
- **Alternatives considered**: Upload to a `.partial` key, then `CopyObject` to the final key. Rejected: it doubles the transfer cost for large archives, and a copy can still fail halfway, leaving the staging key behind. Stage in a sibling folder instead. Rejected: it adds a second listing location that retention must ignore.
- **Note for S3-compatible providers**: Some providers that the spec allows (on-premise object stores) may not implement every S3 feature. The connection check (FR-003) runs the same `PutObject`, `ListObjectsV2`, `GetObject` and `DeleteObject` calls, so an unsupported call fails the check before the schedule is saved.

## Decision 6: Exact-folder retention

- **Decision**: List with `Prefix = "<destinationPrefix>/<folder>/"` and `Delimiter = "/"`, keep only keys directly under that prefix whose file name matches the archive pattern (`<UTC timestamp>.zip`). Sort by file name (the timestamp format sorts lexically), keep the newest `retention` items, and delete the rest oldest first.
- **Rationale**: The trailing slash and delimiter stop `nightly-departments/` from matching the schedule `nightly` (spec edge case). Filtering by pattern avoids deleting unrelated objects that a person put in the same folder.
- **Alternatives considered**: Prefix without a trailing slash. Rejected: it matches sibling folders, which is the edge case the spec forbids. Delete by database record instead of listing. Rejected: the bucket can change outside Outline, and the spec says the folder is authoritative.

## Decision 7: Archive format version

- **Decision**: Bump `exportVersion` from `1` to `2` for all JSON exports, including backups. Readers (the importer) accept both `1` and `2`. Manifest and signature live in `manifest.json`, which version 1 archives do not have.
- **Rationale**: The spec calls the format "version 2" (FR-020). No reader currently branches on `exportVersion`, so the bump is safe. Keeping `1` readable satisfies FR-024 (archives written before this feature must still restore).
- **Alternatives considered**: Keep `exportVersion: 1` and identify backups by the manifest. Rejected: it contradicts FR-020, and the spec tests against "version 2". Use a separate backup-only format. Rejected: duplicates the JSON pipeline and violates "reused as they are".
- **Discrepancy flagged**: The spec's "version 2" is not yet in the repo. This plan introduces it. The change alters the output of existing manual exports too, which the reviewer should accept or reject before merge.

## Decision 8: Feature gating

- **Decision**:
  - Instance-wide: new env `SCHEDULED_BACKUPS_ENABLED`, defaulting to `true` when `env.isCloudHosted` is false and `false` when it is true. Setting it to `false` turns the feature off for the whole instance (FR-038).
  - Per workspace (cloud): a server-managed boolean in team preferences under a key that is not writable through the team update API. Operators set it with a script, in the same way other server-only team flags are handled.
  - Hourly frequency: allowed only when `env.isCloudHosted` is false, or when the team plan is `Plan.Enterprise` (FR-037).
  - New workspace setting `TeamPreference.CollectionManagersCanBackup`, default `true` (FR-034), changed only by admins.
- **Rationale**: Matches FR-034, FR-037 and FR-038 without a new feature-flag service. The repo has no existing per-workspace flag mechanism, so a server-managed preference is the smallest addition that works.
- **Alternatives considered**: A new `PlanFeature` for backups. Rejected: plan features are tied to the commercial plan, while FR-038 requires a per-workspace switch independent of the plan. A third-party flag service. Rejected: a new external dependency is out of scope for this feature.
- **Gap to confirm**: The exact operator tool for setting the per-workspace flag is not specified in the spec. The plan creates a script in `server/scripts/` and documents it in quickstart.md.

## Decision 9: Failure handling and stale runs

- **Decision**:
  - A run that raises a non-retryable error (unreachable provider, rejected request, oversize archive) is recorded as `failed` with the provider's error text (bounded length).
  - Bull retries are not used for the upload step, to avoid duplicate archives in the same minute. A failed run is retried by the next due time.
  - A `running` row older than a fixed timeout (proposed: 2 hours, tied to the largest supported archive) is marked `failed` by the hourly sweep, so a crashed worker cannot block the schedule.
  - The counter `consecutiveFailures` on the schedule increments on each failed run and resets on success. The alert fires when it reaches exactly 3 (FR-017).
- **Rationale**: Avoids duplicate archives and keeps the one-run guarantee. Alert on exactly 3 prevents one email per run.
- **Alternatives considered**: Retry the run automatically a few times within the window. Rejected: spec says the failed run is recorded and retention does not run; retries add ambiguity without benefit for an hourly-or-daily job.

## Decision 10: Maximum archive size

- **Decision**: New env `SCHEDULED_BACKUPS_MAX_ARCHIVE_SIZE` (bytes). It defaults to `env.FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE`. It limits both backup writes (FR-039) and restores (FR-033).
- **Rationale**: Reuses an existing limit with a clear name in the error message ("exceeds the configured limit of N bytes"). A separate variable allows operators to raise it for backups only.
- **Alternatives considered**: Reuse `MAXIMUM_EXPORT_SIZE`. Rejected: it defaults to total memory and is for manual exports. Unbounded size. Rejected: archives are written to temporary disk, so an unbounded run can fill the server.

## Decision 11: Restore in place: matching rules

- **Decision**: For each archived page (archived `id` and `urlId`):
  - Look up a document with that `id` in the database regardless of collection.
  - If its `collectionId` is not the target collection, skip and report (FR-027). The row is not read beyond the existence check.
  - If it exists in the target collection and is not deleted: update title, text, and position through `documentUpdater`, creating a revision (FR-028, FR-031).
  - If it is in the target collection's trash (`deletedAt` set): restore with `documentRestorer` and apply the archived fields, keeping the original `urlId`.
  - If no row exists (permanently deleted): recreate with the original `id` and `urlId`, using a direct model create inside the restore command (not `documentCreator`, which generates ids).
  - Pages created after the archive are not in the archive, so they are never touched (FR-028).
- **Rationale**: Matches FR-027 and FR-028 and keeps web addresses (SC-003).
- **Risk**: Recreating a page with an existing `urlId` collides with the unique constraint if another document uses that `urlId`. The command must check for a `urlId` collision and report the page as skipped rather than failing the whole restore.

## Decision 12: Attachment reuse

- **Decision**: For each archived attachment id, reuse the existing attachment row only if it belongs to a document in the target collection or to a page created by this restore (FR-030). Otherwise upload the bytes from the archive through `attachmentCreator`.
- **Rationale**: Avoids re-uploading unchanged files (US4) without letting an archive link to another collection's attachments.

## Decision 13: Restore modes and verification

- **Decision**:
  - Restoring from a destination reads the object into a temporary file, verifies the manifest and each checksum with streaming, and only then starts the write phase. A verification failure stops with "This archive was changed after it was created" before any write (FR-023).
  - Uploaded zips (Settings → Export → JSON, or a backup downloaded by hand) go through the existing upload-to-storage flow of `FileOperation`/`Import`. If a manifest is present, it is verified the same way. If absent, the run is marked "Created outside Scheduled Backups" and verification is recorded as not verified (FR-024).
  - "Restore as new collection" hands the verified file to `JSONAPIImportTask`'s pipeline (same result as the existing JSON import, FR-026).
  - All restore reads enforce `ZipHelper` entry-count, aggregate read-byte and per-entry limits (AGENTS.md).
- **Rationale**: Verification before writes is required by SC-005, and reusing the existing import keeps behaviour consistent (FR-026).

## Decision 14: Connection check

- **Decision**: Four steps in order: put a small test object under the prefix, list the prefix, read it back and compare its content, delete it. Each step returns `ok` or the status code and the provider's response body truncated to a fixed length (proposed 2048 characters, FR-003). The check reads the saved secret only server-side and never returns it.
- **Rationale**: Gives support-free diagnosis (SC-004). Provider error text is returned to admins and collection managers only, as the spec's assumption states.

## Decision 15: Frontend placement

- **Decision**: New Settings page `app/scenes/Settings/Backups.tsx` with components under `app/scenes/Settings/components/`. Entry in the settings navigation next to Export and Import. The "Last backed up" line is a small component on the collection overview under `app/scenes/Collection/`, fed by a presenter field that is returned to every viewer (spec assumption). Restore dialog is a component in the same settings folder. MobX stores in `app/stores/`.
- **Rationale**: Follows the existing settings-scene pattern (`Export.tsx`, `Import.tsx`, `Notifications.tsx`).

## Decision 16: Audit events and notifications

- **Decision**: Create, update, delete, run and restore emit audit `Event`s with actor, IP and changed field names. Secret values are never included (FR-036). Failure alerts use a new `NotificationEventType` value and a `BackupScheduleFailedEmail` template. Its `beforeSend` reloads the recipient and checks notification settings, returning false for unsubscribed or missing recipients (AGENTS.md).
- **Rationale**: Matches existing event and notification patterns.

## Open items to confirm during implementation (not blockers)

- The exact collection overview component path under `app/scenes/Collection/` for "Last backed up". The plan names the folder; the file is chosen during tasks.
- The Node version in CI (the engines range in `package.json` is the source of truth).
- Whether `BaseStorage.store` accepts a Node `Readable` for the S3 upload at the size limits required. The type signature allows it; the implementation must verify it with a large fixture.
