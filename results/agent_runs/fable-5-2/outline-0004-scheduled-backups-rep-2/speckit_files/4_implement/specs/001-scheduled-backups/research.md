# Phase 0 Research: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions while this plan was written. Every item below was decided from the specification and from reading the repository; items that change or add to what the specification says are collected under [Decisions that need confirming](#decisions-that-need-confirming).

All `NEEDS CLARIFICATION` items from the Technical Context are resolved here.

## Findings about the existing code that shape the design

| Area | What exists today | Consequence |
|------|-------------------|-------------|
| JSON export | `server/queues/tasks/ExportJSONTask.ts` builds the zip with `ZipHelper.toTmpFile` (yazl, streamed to a temp file). It is bound to a `FileOperation` and a `User`, and writes `exportVersion: 1`. | The archive-writing code is extracted into a helper that both the export task and the backup task call. The backup has no acting user. |
| JSON import | `Import` + `ImportTask` rows, `JSONImportsProcessor`, `JSONAPIImportTask`, `ImportsProcessor`. Admin only (`createImport`). Reads the zip from Outline's own storage through `Import.scratch.storageKey`. Treats **every top-level `.json` file except `metadata.json` as a collection**; directories are ignored. Always creates new ids for pages and attachments. | Restore as new collection reuses this pipeline. The manifest must live in a sub-directory or older importers would try to import it as a collection. |
| Zip reading | `server/utils/ZipHelper.ts` (`walk`, `toFileTree`) with entry-count and total-size limits enforced while reading. Entries with unsafe names are skipped with a warning. Only buffered reads are offered. | Verification needs a streaming digest per entry and must treat skipped or duplicate entries as a failure. |
| File storage | `server/storage/files/S3Storage.ts` holds one process-wide `S3Client` built from `AWS_*` variables with the SDK's default credential chain and no outbound filtering. | Destinations need their own client class. The existing storage singleton is not reused for customer buckets. |
| Outbound filtering | `server/utils/fetch.ts` builds agents from `server/utils/requestFilteringAgent` (connection-time DNS check, proxy pre-flight) and honours `ALLOWED_PRIVATE_IP_ADDRESSES`. In `validateIPAddress` the allow list is evaluated **before** every other rule. | The same agents are given to the S3 client. A separate, earlier check is required for cloud-metadata addresses because the allow list would otherwise let them through. |
| Secrets at rest | `server/models/decorators/Encrypted.ts` (AES-256-CBC with `SECRET_KEY`) on `BLOB` columns; `Model.changeset` skips `BLOB` columns. | The secret access key uses `@Encrypted` and never appears in audit `changes`. |
| Scheduling | `CronTask` supports `hourly` and `daily` only, started by `server/services/cron.ts` or by an external call to `/api/cron.:period`, with up to 10 minutes of stagger. Installations that only call `cron.daily` run hourly tasks once a day. | Cron alone cannot meet "start within 5 minutes". Delayed queue jobs are used for the exact time and cron is the safety net. |
| Time zones | `users.timezone` exists. **Teams have no time zone.** | A workspace time zone has to be introduced for "daily at 02:00 in the workspace's time zone". |
| Plans | `Team.plan` returns `PlanHelper.defaultPlan` (Community) in this repository; `PlanFeature` and `teamHasEntitlement` gate features; Business and Enterprise receive `Object.values(PlanFeature)`. | Plan gating is expressed with new `PlanFeature` values and applied only when `env.isCloudHosted`. |
| Audit trail | `Model.saveWithCtx`/`createWithCtx`/`destroyWithCtx` insert `events` rows with actor, ip and `changes`; `EventHelper.AUDIT_EVENTS` lists the names shown in the audit log. | New models use the `*WithCtx` methods and their event names are added to `AUDIT_EVENTS`. |
| Notifications | `Notification` rows fan out to in-app and email through `NotificationsProcessor`/`EmailsProcessor`; `WebhookDisabledEmail` is an existing "something you own stopped working" email. | The failure notice follows the same path with a new event type and template. |
| Documents | `documentRestorer` + `Document.restoreTo` bring a trashed page back and re-attach it to the structure; `Document.restoreFromRevision` shows the approved way to replace content (`withTrailingNode`, `DocumentHelper.applyToState`, state read under a `NO_KEY_UPDATE` row lock). `RevisionsProcessor` creates revisions from `documents.update` events. Permanent deletion removes the row. `urlId` is unique across the instance; `ImportsProcessor.preserveDocumentUrlId` keeps a `urlId` when it is free. | Restore in place is built from these pieces. "Permanently deleted while its record still exists" does not occur in this codebase: a permanently deleted page has no row, so it is handled by the "id does not exist anywhere" rule. |
| Collections | `export` ability = active + `download` + (admin or `CollectionPermission.Admin` membership, or owner of a personal collection). `update` = admin, `Admin` membership or personal owner. `structureFor` returns the complete structure regardless of the viewer. | "Manages a collection" maps to these abilities; the backup reads the complete structure without a user. |

## Decisions

### D1. Build in core, not as a plugin

- **Decision**: Models, policies, presenters, routes, tasks and UI go into `server/`, `shared/` and `app/` alongside exports and imports.
- **Rationale**: The feature adds collection abilities, a field on the collection presenter, team preferences, plan features, notification types and a collection menu entry. Plugins in this repository (`plugins/webhooks`, `plugins/storage`) do not own models or policies; `WebhookSubscription` itself lives in core.
- **Alternatives considered**: A `plugins/backups` package registering `Hook.API`, `Hook.Task` and `Hook.Processor`. Rejected because half of the change would still be in core and the split would add indirection without isolation.

### D2. Storage client for destinations

- **Decision**: A new `BackupStorageClient` (`server/storage/backups/`) builds one `S3Client` per destination from `@aws-sdk/client-s3` and `@aws-sdk/lib-storage`, both already dependencies, loaded lazily like `S3Storage` does. It is configured with the destination's endpoint, region, `forcePathStyle`, explicit credentials, `followRegionRedirects: false`, bounded retries, and a `NodeHttpHandler` whose `httpAgent` and `httpsAgent` come from the same agent factory as `server/utils/fetch.ts` (exported from that module). `@smithy/node-http-handler` is already in `yarn.lock` as a transitive dependency and is added to `package.json` as a direct one at the resolved range.
- **Rationale**: Any S3-compatible service works through one code path (FR-002), and every socket the client opens goes through the connection-time filter, including sockets opened later by a background run (FR-003). The SDK does not follow HTTP redirects, so a redirect to an internal address is surfaced as an error.
- **Alternatives considered**: Reusing `S3Storage` with per-call overrides (it is a process singleton tied to `env`); raw signed requests through `fetch` (re-implements multipart upload and listing).

### D3. Outbound network rule

- **Decision**: `BackupEndpointValidator` applies, in this order: (1) the URL must be `http:` or `https:` with a hostname and no credentials; (2) cloud-metadata addresses (`169.254.169.254`, `169.254.170.2`, `fd00:ec2::254`, `100.100.100.200`, and their IPv4-mapped IPv6 forms) are refused always, before the allow list; (3) the existing `validateIPAddress` rules with `allowIPAddressList = []` when `env.isCloudHosted`, otherwise `env.ALLOWED_PRIVATE_IP_ADDRESSES`. The validator runs on save and on Check connection (resolving DNS) for an early, clear message, and the same rules run inside the agents at connection time. When a proxy is configured the existing filtering proxy agents are used.
- **Rationale**: FR-003 and User Story 1 scenario 7. The form-time check is for the message only; the agent check is the control, because DNS can change between save and use.
- **Alternatives considered**: Validating only on save (DNS rebinding); a new environment variable for backup destinations (the spec asks for the instance's existing rule).

### D4. Server-credential destinations and "own storage" check

- **Decision**: New environment variable `BACKUPS_ALLOW_SERVER_CREDENTIALS` (default `false`). A destination without keys is accepted only when the variable is true, the instance is not cloud hosted and the actor is an admin; its client is built without explicit credentials so the SDK's default chain applies. If the variable is later turned off, runs fail with "Server credentials are disabled on this instance". A destination is refused when `FILE_STORAGE` is `s3` and its normalised endpoint host and bucket equal those of `AWS_S3_UPLOAD_BUCKET_URL`/`AWS_S3_UPLOAD_BUCKET_NAME` (including virtual-host form and `AWS_S3_ACCELERATE_URL`).
- **Rationale**: FR-007, FR-008, FR-053.
- **Limitation**: A bucket reached through an alias host name cannot be recognised as Outline's own bucket. With customer keys this is harmless (the keys are the customer's). With server credentials the admin-only rule and operator opt-in are the control.

### D5. Secrets

- **Decision**: `secretAccessKey` is an `@Encrypted` `BLOB` column, excluded from the default scope and loaded only by `BackupStorageClient` through a `withSecret` scope. `accessKeyId` is a plain column, presented in full only when the viewer can update the destination and otherwise as its last four characters. `secretUpdatedAt` is set whenever a non-empty secret is written. An update with an empty or absent secret keeps the stored one. The presenter exposes `hasSecret` and `secretUpdatedAt`. Error messages from the SDK are passed through `server/logging/sanitize.ts` conventions and never include request headers.
- **Rationale**: FR-010, FR-011, SC-009. `updatedAt`, `secretUpdatedAt` and the non-secret fields are sufficient for an external tool to detect drift.

### D6. Check connection

- **Decision**: `backupDestinations.test` accepts either a full set of settings (unsaved; all credentials must be in the body) or an `id` with optional overrides (requires `update` on the destination; the stored secret is used when none is supplied). It runs write → list → read → delete on `<prefix>/.outline-check-<uuid>.txt`, each step under a 20 second `AbortSignal`, and deletes the test object in a `finally` step whenever the write may have succeeded. The response contains, per step, `ok`, the HTTP status, the service's error code, and the service's message reduced to plain text and cut at 4,000 characters. Only `ok`, status and error code are stored in `lastCheck`; the message text is never stored, logged, audited or emailed. Rate limit: `RateLimiterStrategy.FivePerMinute`, which is keyed by user for authenticated requests. `backups.check.failed` is counted with a `provider` tag.
- **Rationale**: FR-004, FR-005, FR-006, FR-014, FR-054 and the edge case about an existing file with the test file's name.
- **Alternatives considered**: Storing the message in `lastCheck` for editors. Rejected: it would have to be kept out of `changes`, webhooks and logs forever for little benefit.

### D7. Data model

- **Decision**: Four new tables — `backup_destinations`, `backup_schedules`, `backup_schedule_collections`, `backup_runs` — plus `attachments.preset` and `notifications.backupScheduleId`. See [data-model.md](./data-model.md).
- **Rationale**: A join table (rather than a UUID array) gives foreign keys, an index for "which schedules contain this collection" (needed for the Overview indicator and for per-collection permission checks) and follows the AGENTS.md rule about not mutating array attributes in place. `scope` is an explicit enum, so an empty collection list can never mean "whole workspace" (FR-016).
- **Alternatives considered**: Reusing `file_operations` for runs (its policies, presenter and expiry are built around a downloadable file owned by one user); storing settings in `integrations` (no fit for secrets plus schedules).

### D8. Workspace backup settings and time zone

- **Decision**: Three team preferences: `TeamPreference.ScheduledBackups` (boolean, default `false`), `TeamPreference.MembersCanManageBackups` (boolean, default `true`) and `TeamPreference.BackupTimezone` (IANA name, default `"UTC"`). They are changed through the existing `teams.update`, which is already admin only. When an admin switches the feature on in the UI and no time zone has been chosen, the client proposes the admin's browser time zone. Changing the time zone recomputes `nextRunAt` for every active schedule in the same transaction. The instance switch is `BACKUPS_ENABLED` (default `true`).
- **Rationale**: FR-047, FR-049, FR-053 and the finding that teams have no time zone. Preferences reuse existing storage, validation, presenter and audit (`teams.update`).
- **Alternatives considered**: A `timezone` column on each schedule (the spec says the workspace's time zone, and a per-schedule value invites inconsistent schedules); a new `teams.timezone` column (wider blast radius than this feature needs).

### D9. Plan and instance gating

- **Decision**: Add `PlanFeature.ScheduledBackups` and `PlanFeature.HourlyBackups`. `PlanHelper.features` gives Business the full list except `HourlyBackups`; Enterprise keeps the full list. A single helper `isBackupsAvailable(team)` returns `env.BACKUPS_ENABLED && team.getPreference(ScheduledBackups) && (!env.isCloudHosted || teamHasEntitlement(team, ScheduledBackups))`. Hourly frequency is accepted when `!env.isCloudHosted || teamHasEntitlement(team, HourlyBackups)`. The per-workspace beta control on cloud is the `ScheduledBackups` preference itself, which cloud operations switch on for beta workspaces.
- **Rationale**: FR-029, FR-053. Self-hosted instances are not restricted by plan in the spec.

### D10. Authorization model

- **Decision**: New abilities, all evaluated on the server at the time of each action against freshly loaded memberships (FR-050):

  | Ability | Subject | Rule |
  |---------|---------|------|
  | `manageBackups` | Team | backups available for the team **and** (admin **or** (`MembersCanManageBackups` **and** member role, not guest, not viewer **and** holds `CollectionPermission.Admin` on at least one active non-personal collection)) |
  | `restoreBackups` | Team | backups available for the team **and** (admin **or** (`MembersCanManageBackups` **and** member role, not guest, not viewer)). Gate for every restore; the mode adds `createCollection` (new collection) or `restoreFromBackup` on the target (in place) |
  | `backup` | Collection | not personal, not deleted, same team, and (admin or `can(user, "export", collection)`) |
  | `restoreFromBackup` | Collection | active, same team, `can(user, "update", collection)`; a personal collection only for its owner |
  | `read`, `update` | BackupDestination | `read`: `manageBackups`. `update`/`delete`: admin; or creator who still has `manageBackups`, the destination does not use server credentials, and every schedule using it passes `redirect` for the actor |
  | `read`, `update`, `run` | BackupSchedule | admin; or `manageBackups` and scope is `collections` and the actor has `backup` on at least one of its collections |
  | `redirect`, `delete` | BackupSchedule | admin; or `manageBackups`, scope is `collections`, and the actor has `backup` on **every** collection in it (deleted collections count as not manageable) |
  | `read` | BackupRun | backup runs: `read` on the schedule (admin only when the schedule is gone). Restore runs: the person who started it, or an admin |

  Adding or removing a collection additionally requires `backup` on that collection; changing scope to `workspace` requires admin; a `collections` schedule must keep at least one collection. Whole-workspace schedules are invisible to non-admins. In the schedule presenter, collections the viewer cannot read are omitted and reported as `hiddenCollectionCount`.
- **Rationale**: FR-012, FR-016, FR-019 – FR-021, FR-041, FR-048, FR-049 and User Story 4.
- **Why `restoreBackups` is separate**: FR-041 lets a member who can create collections restore as a new collection even if they manage none, while FR-048 and User Story 4 scenario 6 refuse every backup request from non-admins when the toggle is off. Browsing a destination still needs `manageBackups`; such a member can restore from an upload.
- **Note**: When the feature or the manager toggle is off, `manageBackups` is false for non-admins, which makes every other ability false for them, while rows are kept and admin access continues.

### D11. Schedule folder and key safety

- **Decision**: `folder` is the validated extra prefix, or a slug of the name. Validation (shared by destination prefix, schedule prefix and restore keys): NFC-normalised, at most 512 bytes, segments separated by `/`, no empty segment, no `.` or `..` segment, no leading or trailing `/`, no backslash, no control characters. Two schedules clash when their full locations (normalised endpoint host + bucket + destination prefix + folder) are equal or one is a segment-wise prefix of the other; the comparison covers every schedule in the workspace, so two destinations that point at the same bucket are covered. A clash on a name-derived folder is resolved with a numeric suffix (`-2`, `-3`, …); a clash on an explicit prefix is refused. The check runs in the create/update transaction while holding a `NO_KEY_UPDATE` row lock on the destination, backed by a unique index on `(destinationId, folder)`. Changing a destination's endpoint, bucket or prefix re-runs the check for its schedules. Archive keys are `<destination prefix>/<folder>/<YYYY-MM-DDTHH-mm-ssZ>.zip`.
- **Rationale**: FR-022 and the first two edge cases.
- **Limitation**: Clashes between different workspaces writing to the same bucket cannot be detected without revealing one workspace's configuration to another. D14 makes this harmless for retention.

### D12. Starting runs on time

- **Decision**: Each schedule stores `nextRunAt`. `BackupSchedule.computeNextRunAt` uses `date-fns` with `@date-fns/tz` (already in `yarn.lock`; added as a direct dependency): hourly → next top of the hour; daily → next local `hour:00`; weekly → next local `weekday` at `hour:00`. A local time that does not exist on a spring-forward day resolves to the first valid instant after it; a local time that occurs twice resolves to the first occurrence. The next occurrence is always computed from "now", so downtime produces one catch-up run, not one per missed slot.
  - `BackupRunTask` is enqueued as a Bull **delayed job** with `delay = nextRunAt - now` and job id `backup-run:<scheduleId>:<nextRunAt epoch>` when a schedule is created, edited, resumed, or finishes a run.
  - `DispatchBackupSchedulesTask` (hourly `CronTask`) is the safety net: it enqueues the same job, with the same id, for every active schedule whose `nextRunAt` falls within the next 25 hours, and immediately for any that are overdue. Duplicate ids are ignored by the queue.
  - When the job fires it reloads the schedule and exits without effect unless `nextRunAt` still equals the slot in its props. A paused schedule records a `skipped` run with reason `paused` and advances `nextRunAt`.
- **Rationale**: FR-024 and SC-003 need minute-level accuracy; the cron intervals are hourly and daily with stagger, and some installations only trigger the daily period. Delayed jobs give second-level accuracy with no new service, and the 25 hour look-ahead keeps daily-only installations on time.
- **Alternatives considered**: A new per-minute `TaskInterval` (changes the cron contract for every self-hosted operator who calls `/api/cron.*` externally); polling inside the worker with `setInterval` (duplicates the cron service).

### D13. Writing the archive

- **Decision**: The collection-serialising code of `ExportJSONTask` moves into `JSONArchiveWriter` (`server/utils/`). `ExportJSONTask` keeps its behaviour by calling it. `BackupRunTask` calls it with: no viewer; the complete `documentStructure`; `includeAttachments` from the schedule; `createdByEmail: null`; and a digest recorder that receives the path, size and SHA-256 of every entry (JSON buffers are hashed directly; attachment streams pass through a hashing transform added to `AttachmentHelper.addToArchive` as an optional parameter). `metadata.json` carries `exportVersion: 2`, and `createdById: null`. The manifest and its signature are added last, at `outline-backup/manifest.json` and `outline-backup/manifest.sig`. See [contracts/archive-format.md](./contracts/archive-format.md).
  - Collections are loaded with `Collection.unsafeFindAll` filtered by the schedule's `teamId` and, for a `collections` scope, by the join table; `ownerId IS NULL` always (personal collections are never included); deleted collections are excluded; archived collections are included.
  - Size limit `BACKUPS_MAX_ARCHIVE_SIZE` (default 20 GB): a cheap pre-check on the sum of attachment sizes, then a hard check on bytes written to the temp file that aborts the writer. Nothing is uploaded when the limit is exceeded.
  - Upload uses `Upload` from `@aws-sdk/lib-storage` (multipart; aborted on failure, so no partial object becomes visible), followed by a `HeadObject` size comparison before the run is marked complete.
- **Rationale**: FR-018, FR-026, FR-030, FR-031. The manifest is placed in a directory because the existing importer imports every top-level `.json` file as a collection and ignores directories; the top-level layout therefore stays readable by older importers and by Settings → Import → JSON.
- **Export version**: The spec names "export version 2" while the code writes `1`. Version 2 is defined here as the version 1 layout plus the `outline-backup/` directory; readers accept 1 and 2. Manual JSON exports keep writing 1.
- **Emails**: Scheduled archives omit `createdByEmail`. A non-admin collection manager can create a schedule, and the workspace's `EmailDisplay` preference may hide addresses from members. The importer resolves authors by `createdById` first, which is sufficient inside the same workspace.
- **Drafts, archived and trashed pages** are not part of a collection's structure and are not in the archive, exactly as in the JSON export.

### D14. Retention

- **Decision**: After a run is marked complete, list the schedule's folder with `ListObjectsV2` (`Prefix = <full folder>/`, `Delimiter = "/"`, paginated). A key is a retention candidate only when it (a) is directly in the folder, (b) has a base name matching `^\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z\.zip$`, and (c) is recorded as the archive of a completed run of this same schedule and destination. Candidates are sorted newest first by name; those beyond `retentionCount` are deleted one `DeleteObject` at a time and their run rows get `archiveDeletedAt`. A deletion failure is recorded on the run as a warning and does not change its outcome. Retention never runs after a failed or skipped run.
- **Rationale**: FR-025, SC-010 and the edge cases on failed uploads and foreign files. Condition (c) means retention cannot delete another schedule's, another workspace's or the customer's own files even if a folder is shared by mistake.
- **Consequence**: Files in the folder that Outline has no record of are neither counted nor deleted.

### D15. Run records and history

- **Decision**: `backup_runs` rows hold both backups and restores. History endpoints return runs started within the last 90 days. `CleanupBackupRunsTask` (daily) deletes rows older than 90 days **except** completed backup runs whose archive has not been deleted by retention; those are kept (and stay hidden from history) until `archiveDeletedAt` is set or their schedule's destination is deleted.
- **Rationale**: FR-027 and User Story 6 scenario 3 govern what is *listed*. The spec's assumption leaves open whether to keep the record for as long as the archive exists; keeping it lets collection managers still see and restore their own archives after 90 days (FR-037) and keeps D14(c) and FR-034 working for old archives.

### D16. One run at a time, and stuck runs

- **Decision**: Two partial unique indexes on `backup_runs`: `(scheduleId) WHERE type = 'backup' AND state IN ('queued','running')` and `(targetCollectionId) WHERE type = 'restore' AND mode = 'in_place' AND state IN ('queued','running')`. The run row is inserted first; a unique violation becomes "A run is already in progress" (Run now) or "A restore of this collection is already in progress" (HTTP 409 through a new error in `server/errors.ts`). `ErrorTimedOutBackupRunsTask` (hourly) fails runs that have been active longer than `BACKUPS_RUN_TIMEOUT` (default 12 hours) so that a crashed worker cannot block a schedule forever. Tasks use `attempts: 1`, like `ExportTask`.
- **Rationale**: FR-023, FR-045. A database constraint holds across processes without a Redis lock that would need extending for hours.

### D17. Failure streaks and notifications

- **Decision**: `consecutiveFailures` on the schedule is incremented in the same transaction that marks a run failed, or skipped because no collection is left, and reset by a completed run. When it becomes exactly 3, `BackupFailedNotificationsTask` is scheduled from `afterCommit` with `scheduleOptional`. It creates `Notification` rows with the new `NotificationEventType.BackupFailed` (default on) and `backupScheduleId` for every active admin and for the creator when they are active and pass `read` on the schedule. The email template `BackupFailedEmail` contains the schedule name and the short reason from the run (D18) and re-checks the recipient in `beforeSend`.
- **Rationale**: FR-028, edge case "all collections gone", and the AGENTS.md rule on subscription-controlled emails.

### D18. Failure reasons

- **Decision**: A run stores `error` as a short classified reason built from the SDK error's `name`/code and HTTP status — for example `AccessDenied (HTTP 403)`, `NoSuchBucket (HTTP 404)`, `Could not connect to the destination`, `Archive is larger than the 20 GB limit` — truncated to 255 characters. Response bodies and free-text messages from the storage service are not stored. The full error goes to `Logger.error` after the existing log sanitisation.
- **Rationale**: FR-027 asks for the service's reason in history; FR-028 and FR-052 forbid raw responses and secrets in notifications, audit and logs. The error code plus status is the service's reason without the risk.

### D19. Signing key

- **Decision**: `BackupSigner` derives the key with `crypto.hkdfSync("sha256", Buffer.from(env.SECRET_KEY, "hex"), salt = "outline/backup-signing/v1", info = teamId, 32)`. The signature is `HMAC-SHA256(key, exact bytes of manifest.json)`, hex encoded, compared with `crypto.timingSafeEqual`. The key exists only in memory and no route returns it.
- **Rationale**: FR-032. HKDF with a fixed purpose salt separates this key from every other use of `SECRET_KEY`; the team id as `info` makes it workspace specific.

### D20. Verifying an archive

- **Decision**: `BackupArchiveVerifier` works on a local temp file and the same file is used for the restore that follows (no second download). Steps:
  1. Walk the zip once with the import limits (`ImportValidation.maxZipEntries`, total size ≤ `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE`), using a new streaming `digest()` on `ZipEntryHandle`.
  2. Fail on any entry name rejected by `validateFileName`, any duplicate entry name, and any entry not listed in the manifest (directory markers and the two `outline-backup/` files excepted).
  3. If `outline-backup/manifest.json` exists: require the signature file, verify the HMAC, require `teamId` to equal the restoring workspace, require every listed file to be present with the listed size and SHA-256.
  4. Result is `verified`, `unsigned` (no manifest) or failure. If the source is a destination key for which a `backup_runs` row exists, `unsigned` is a failure.
  5. Any failure raises one error with the message "This archive was changed after it was created". Nothing is written before verification has passed.
- **Rationale**: FR-033, FR-034, FR-035, SC-008 and the related edge cases. Duplicate names and skipped entries are checked because a reader that picks a different duplicate than the verifier would otherwise defeat the digest.
- **Download**: Objects from a destination are streamed to the temp file with a byte counter that aborts at the import size limit, before the zip is opened.

### D21. Choosing an archive to restore

- **Decision**:
  - `backupDestinations.archives` lists objects under the destination prefix with `ListObjectsV2` (paginated, at most 1,000 keys per request and 10,000 scanned per call), keeps keys whose base name matches the archive pattern, and joins them to `backup_runs` on `(destinationId, archiveKey)`. Admins receive every match (unrecorded ones labelled as such). Non-admins receive only matches with a completed run whose recorded `collectionIds` intersect the collections on which they currently hold `restoreFromBackup`; the schedule name and the collection names they manage are included, nothing else.
  - A key submitted for restore must belong to a destination of the actor's team, start with `<destination prefix>/`, pass the key validation in D11 and match the archive pattern. For a non-admin it must also pass the same record check as the list.
  - Uploads use a new `AttachmentPreset.BackupRestore` (private, 24 hour expiry, size limit `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE`) that `attachments.create` authorises with `restoreBackups` on the team. The preset is stored in the new `attachments.preset` column. `backupRestores.create` accepts an attachment only when `preset = 'backupRestore'`, `userId` is the actor and `teamId` is the actor's team.
  - After verification the restore task reads the collection files and, for a non-admin, keeps only collections whose id is one the actor currently manages (`restoreFromBackup`); if none remain the restore fails with a generic "Nothing to restore". Collections that no longer exist are restorable by admins only. The summary, progress and errors only ever mention the retained collections.
- **Rationale**: FR-036 – FR-039, User Story 5 scenario 4.

### D22. Restore as a new collection

- **Decision**: `BackupRestoreTask` verifies the archive, then stores the verified temp file in Outline's own storage as an expiring attachment owned by the actor, and creates an `Import` (service `JSON`) with `scratch.storageKey` and a new optional `scratch.collectionIds` allow-list. `JSONAPIImportTask.processBootstrap` skips collection files whose `collection.id` is not in the list when the list is present (absent list = current behaviour, so queued imports created before the change are unaffected). The restore run stores `importId`; a small `BackupRestoreImportProcessor` listening to `imports.update` copies the import's terminal state and counts onto the run and emits `backupRuns.update`. The new collection is created private (`permission: null`) unless the actor chose another default permission in the dialog, and the actor becomes its manager as with any import.
- **Rationale**: FR-040 "exactly like the existing JSON import", FR-041. Imports are admin-only objects today, so non-admins follow progress through the run, and the import pipeline's own validation and limits apply unchanged (FR-035).
- **Attachments**: The JSON importer always uploads the copy inside the archive under a new id, so an existing attachment is never linked (User Story 5 scenario 5).

### D23. Restore in place

- **Decision**: `BackupRestoreTask` in `in_place` mode, after verification and permission checks, processes the chosen collection file page by page in structure order (parents first). Each page runs in its own transaction with `createContext({ user, ip, transaction })`:
  1. Re-load the actor and the target collection with memberships; stop with a partial summary if `restoreFromBackup` no longer holds or the feature was switched off.
  2. Validate the page with the same schema checks the JSON importer applies (`Node.fromJSON(schema, …)`, title and size limits).
  3. Look the id up with `Document.unscoped().findOne({ where: { id }, paranoid: false, attributes: ["id","teamId","collectionId","deletedAt"] })`:
     - no row → create with the archived `id`; `urlId` kept when free (same rule as `preserveDocumentUrlId`), otherwise a new one and a note in the summary (**created**);
     - row with `teamId = team` and `collectionId = target`, trashed → `Document.restoreTo` then update content (**brought back**);
     - row with `teamId = team` and `collectionId = target`, active or archived → update title, icon, colour and content (**restored**); archived pages are updated but stay archived;
     - anything else (another collection, no collection, another team) → no further read, no write, counted as **skipped** with no detail.
  4. Content replacement follows `Document.restoreFromRevision`: `withTrailingNode`, `DocumentHelper.applyToState` on state read under a `NO_KEY_UPDATE` lock held through the save, `saveWithCtx(ctx, undefined, { name: "update", data: { done: true } })`, then `Revision.createFromDocument` attributed to the actor. Unchanged pages are left without a new revision.
  5. `parentDocumentId` is set to the archived parent only when that parent is (now) a page of the target collection; otherwise the page goes to the collection root.
  6. Attachment references: for each archived attachment id used by the page, reuse it only if an `Attachment` exists with that id, `teamId = team`, and `documentId` belonging to a page whose `collectionId = target` (or it is referenced by the target collection's own overview). Otherwise, when the file is in the archive, create a new attachment with `attachmentCreator` under a new id and rewrite references with the existing `rewriteAttachmentReferences`; when it is not in the archive, leave the reference and count it as missing.
  7. After all pages, under a `NO_KEY_UPDATE` lock on the collection row, rebuild `documentStructure`: archived structure order for pages that are in the archive, with pages that are not in the archive kept at their current position (root-level ones appended after the restored ones, children kept under their current parent), then `saveWithCtx` with `{ name: "update" }` so clients receive the new structure.
  Progress counts are written to the run and pushed with `backupRuns.update` at most once per second. The collection's permissions, sharing, memberships, name and description are never written.
- **Rationale**: FR-042 – FR-046 and User Story 3. Each page is its own transaction so a failure leaves earlier pages restored and the run can be repeated safely (edge case "restore fails part-way"); a repeated run finds content equal and produces no extra revisions.
- **Alternatives considered**: Feeding in-place restore through the import pipeline (it is built around new ids and new collections); one transaction for the whole collection (hours-long locks, all-or-nothing).

### D24. "Last backed up" indicator

- **Decision**: No column is added to `collections`. The collection presenter gains `lastBackedUpAt`, read from the newest completed backup run whose `collectionIds` JSONB array contains the collection (GIN index on `backup_runs.collectionIds`). After a successful run the task emits a `collections.backed_up` event per collection; `WebsocketsProcessor` sends `{ id, lastBackedUpAt }` to the `collection-<id>` room and the client updates the model. Nothing else about the schedule is included.
- **Rationale**: FR-051. Everyone who can view the collection is in that room; no destination, schedule or actor data is sent.
- **Performance note**: The lookup is only run for `collections.info` and single-collection presentation, not for `collections.list`, to keep list requests free of per-row queries.

### D25. Audit and metrics

- **Decision**: Events (all through `*WithCtx`, so actor, ip and changed field names are recorded): `backupDestinations.create|update|delete`, `backupSchedules.create|update|delete|pause|resume|run`, `backupRuns.restore`. They are added to `EventHelper.AUDIT_EVENTS` and to the event union in `server/types.ts`. A changed secret is recorded as `data: { secretChanged: true }`. Metrics through `server/logging/Metrics.ts`: `backups.run` (tag `outcome`), `backups.run.duration`, `backups.archive.size`, `backups.restore.duration` (tag `mode`), `backups.check.failed` (tag `provider`).
- **Rationale**: FR-052, FR-054.

### D26. Client

- **Decision**: Settings → Backups (`app/scenes/Settings/Backups.tsx`, tabs Schedules and Destinations, admin-only settings panel) registered in `useSettingsConfig` with `enabled: can.manageBackups`; MobX models and stores for destinations, schedules and runs; dialogs for destination, schedule and restore; a "Restore from backup" action in the collection menu shown when the collection policy has `restoreFromBackup`; `lastBackedUpAt` in `app/scenes/Collection/components/Overview.tsx`; socket handlers for `backupRuns.update`, `backupSchedules.update` and `collections.backed_up` in `WebsocketProvider`. Provider presets (endpoint template and path-style default) live in `shared/utils/backups.ts` so the server can validate the provider value against the same list.
- **Rationale**: Follows the structure of the existing Export, Import and Webhooks settings.

## Decisions that need confirming

These go beyond, or settle something left open by, the specification. None blocks task generation.

1. **Workspace time zone (D8)**: introduced as a workspace backup setting defaulting to UTC, because workspaces have no time zone today.
2. **Export version (D13)**: version 2 = version 1 + `outline-backup/` directory; manual exports keep writing version 1.
3. **Author emails are not written into scheduled archives (D13).**
4. **Archived collections are included in backups; drafts, archived pages and trashed pages are not (D13).**
5. **Retention only deletes archives Outline has on record for that schedule (D14)**, which is stricter than FR-025's "files in the folder that follow the naming pattern".
6. **Run records outlive 90 days while their archive exists, but are hidden from history (D15).**
7. **Run history shows the storage service's error code and status, not its free-text message (D18).** The free text is shown only live in Check connection.
8. **Check connection's free-text message is not stored (D6)**; people who can edit the destination see it by running the check themselves.
9. **Restored-as-new collections default to private (D22).**
10. **Archived pages in the target collection are updated by restore in place but stay archived (D23).**
11. **Disaster recovery onto a new instance** needs the same `SECRET_KEY` and the same workspace id for signed archives to verify (spec assumption); otherwise the manifest directory must be removed by hand, which turns the archive into an unsigned one that only an upload can restore. This needs a line in the operator documentation.

## Unresolved

None.
