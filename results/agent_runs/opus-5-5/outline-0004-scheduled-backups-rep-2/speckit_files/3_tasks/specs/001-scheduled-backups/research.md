# Research: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

This document resolves every open technical question raised while filling the plan's Technical Context. Each entry records the decision, why it was chosen and what else was considered. Findings are grounded in the current repository (file references are project-relative).

No question was escalated to a human: per the planning instructions, every choice below was made and recorded here.

---

## R1. Where the feature lives in the monorepo

- **Decision**: Follow the `plugins/webhooks` split.
  - Persistent models, migrations, policies and presenters go in core: `server/models/`, `server/migrations/`, `server/policies/`, `server/presenters/`.
  - The RPC routes, tasks, processors and settings UI go in a new plugin, `plugins/backups/` (`plugin.json`, `server/index.ts`, `server/api/*`, `server/tasks/*`, `server/processors/*`, `server/lib/*`, `client/*`).
  - The UI integrations that must sit in core screens stay in `app/`: the **Restore from backup** collection action, the **Last backed up** indicator on the collection Overview, the model/store and the websocket handlers.
- **Rationale**: Webhooks is the closest existing analogue (workspace-owned outbound integration with an encrypted secret, delivery tasks, settings page). `PluginManager` (`server/utils/PluginManager.ts`) already supports `Hook.API`, `Hook.Task` and `Hook.Processor`, and the client `Hook.Settings` adds the settings page. Models must stay in `server/models` so policies, factories and `sequelize` model registration work as they do for `WebhookSubscription`.
- **Alternatives considered**:
  - Everything in core `server/routes/api/backups*`: workable, but it spreads a large optional feature through core.
  - Everything in the plugin, including models: model registration and policies are core-only today.

## R2. Talking to customer S3-compatible buckets

- **Decision**: Add a new `BackupStorageClient` (`plugins/backups/server/lib/BackupStorageClient.ts`) that builds a **per-destination** `S3Client` from `@aws-sdk/client-s3`.
  - Client settings: `endpoint`, `region`, `forcePathStyle`, and `credentials` when keys are set. `followRegionRedirects` is not set (false).
  - `requestHandler`: a `NodeHttpHandler` (`@smithy/node-http-handler`, declared as a direct dependency) whose `httpAgent` and `httpsAgent` are `RequestFilteringHttpAgent` and `RequestFilteringHttpsAgent` from `server/utils/requestFilteringAgent`.
  - `connectionTimeout` and `requestTimeout` are 20 s for Check connection and 60 s for other requests.
  - `maxAttempts: 3`.
  - Uploads use `Upload` from `@aws-sdk/lib-storage` with a streamed body. Listing uses `ListObjectsV2` with `Delimiter: "/"`. Reads use `GetObject`, deletes `DeleteObject`, and aborts `AbortMultipartUpload` (via `upload.abort()`).
  - The client is never cached across destinations. It is created per operation and destroyed afterwards (`client.destroy()`).
- **Rationale**:
  - `S3Storage.getS3()` (`server/storage/files/S3Storage.ts`) is a singleton bound to Outline's own bucket and env credentials, so reusing it would break G4.
  - All four SDK packages are already dependencies. `@smithy/node-http-handler` is only present transitively, so it is added explicitly rather than imported as a transitive dependency.
  - The AWS SDK does not follow HTTP redirects. S3 `301 PermanentRedirect` surfaces as an error, which satisfies "after any redirect" in FR-006 trivially. The SDK's region-redirect middleware is left disabled so the endpoint cannot change after validation.
- **Alternatives considered**:
  - Hand-rolled SigV4 over `server/utils/fetch.ts`: reimplements multipart upload and pagination for no gain.
  - `minio` client package: a new dependency duplicating the AWS SDK already present.

## R3. Blocking internal and reserved addresses (FR-006, edge cases)

- **Decision**: Every request goes through the filtering agents, which validate each DNS answer when the connection is made (`makeLookup`), and literal IP hosts in `createConnection`.
  - Options per instance:
    - **Outline cloud** (`env.isCloudHosted`): `allowPrivateIPAddress: false`, `allowMetaIPAddress: false`, no allow-list.
    - **Self-hosted**: `allowPrivateIPAddress: env.BACKUP_ALLOW_PRIVATE_ENDPOINTS` (default `false`), `allowMetaIPAddress: false`, and `allowIPAddressList: env.ALLOWED_PRIVATE_IP_ADDRESSES`. That allow-list is the existing, explicit operator setting for loopback or link-local exceptions.
  - Endpoint URLs are validated on save: `http`/`https` only, no credentials in the URL, and no query or fragment.
  - The endpoint is also checked again when each request is made, because DNS can change after save.
  - If an `HTTPS_PROXY`/`HTTP_PROXY` environment proxy is configured, the client uses the filtering proxy agents that `server/utils/fetch.ts` already builds. Those are exported for reuse instead of being re-implemented. They validate the target before tunnelling.
- **Rationale**: This reuses the vendored, tested `request-filtering-agent`, which is the existing SSRF control and is resolve-time safe against DNS rebinding. `ALLOWED_PRIVATE_IP_ADDRESSES` is the established operator escape hatch.
- **Alternatives considered**: Resolving once at save time and pinning the IP. This is TOCTOU-prone and breaks providers with rotating IPs.

## R4. Refusing Outline's own storage bucket (FR-005)

- **Decision**: `assertNotOwnStorage(destination)` runs on create, update, Check connection and before every run.
  - When `env.FILE_STORAGE !== "local"`, it compares the normalized bucket name (case-insensitive) with `env.AWS_S3_UPLOAD_BUCKET_NAME`.
  - Endpoint hosts are compared after normalization. The function treats `s3.amazonaws.com`, `s3.<region>.amazonaws.com` and virtual-host forms `<bucket>.s3…` as the same service, and also compares against `AWS_S3_UPLOAD_BUCKET_URL` and `AWS_S3_ACCELERATE_URL`.
  - A match on bucket plus the same host family is refused.
- **Rationale**: This covers the realistic ways an admin could paste Outline's own bucket. The comparison is deliberately strict on bucket name and generous on host aliases.
- **Alternatives considered**: Comparing the bucket name only. That gives false positives on other providers that happen to use the same bucket name.

## R5. Server default credentials (FR-004)

- **Decision**:
  - When `accessKeyId` and the secret are both empty and `useServerCredentials = true`, the `S3Client` is created without `credentials`, so the SDK uses its default provider chain: environment, shared config, ECS/EC2 instance profile, web identity.
  - This is allowed only when `!env.isCloudHosted && env.BACKUP_ALLOW_SERVER_CREDENTIALS === true` and the actor is an admin, both at save time and at use time.
  - If the operator later turns the setting off, runs and checks against such destinations fail with "Server credentials are not allowed on this instance".
  - Because instance metadata is reached by the SDK's credential provider, not through the filtering agent, the setting does not need to open link-local addresses to user-supplied endpoints.
- **Rationale**: This matches the binding spec decision. No new dependency is needed, since the default chain ships with `@aws-sdk/client-s3`.
- **Alternatives considered**: A separate "server credentials" environment key pair just for backups. That is redundant with the standard AWS chain.

## R6. Encrypting the secret and never returning it (FR-008)

- **Decision**:
  - `secretAccessKey` is stored with the existing `@Encrypted` decorator on a `DataType.BLOB` column (AES-256-CBC with `SECRET_KEY`, `server/models/decorators/Encrypted.ts`), the same as `WebhookSubscription.secret`.
  - Plain-text metadata columns `secretLast4` and `secretChangedAt` are stored alongside it.
  - The presenter never reads `secretAccessKey`.
  - BLOB columns are already excluded from changesets (`server/models/base/Model.ts`), so audit events record that `secretAccessKey` changed without its value. The presenter-side changes list substitutes the field name only.
  - Error messages from the SDK are passed through `redactSecret(message, destination)`, which removes any occurrence of the access key secret before storage or response.
  - The `accessKeyId` is not a secret and is returned in full, as AWS consoles do.
- **Alternatives considered**: A separate secrets table. That adds complexity without benefit over the decorator already used for OAuth tokens.

## R7. Scheduler cadence: start within 5 minutes (FR-020)

- **Finding**: `CronTask` only supports `TaskInterval.Day` and `TaskInterval.Hour` (`server/queues/tasks/base/CronTask.ts`). The `cron` service is not in the default `SERVICES` list, and many installations call `/api/cron.daily` only.
- **Decision**:
  - Add a dispatcher task, `BackupSchedulerTask`. The worker service registers it at startup as a **Bull repeatable job** with `repeat: { every: Minute.ms }` and a fixed `jobId`, so Bull deduplicates the repeat across workers (`server/services/worker.ts`, guarded by the plugin being enabled).
  - The task is also a `CronTask` with `interval: TaskInterval.Hour`, as a safety net when Redis repeatable jobs were flushed.
  - Each pass selects due schedules with `SELECT … FROM backup_schedules WHERE "nextRunAt" <= now() AND "deletedAt" IS NULL ORDER BY "nextRunAt" LIMIT 100 FOR UPDATE SKIP LOCKED`.
  - For each due schedule, in the same short transaction, it:
    - inserts a `backup_runs` row in state `pending`, or in state `skipped` when the schedule is paused or the workspace has the feature disabled;
    - advances `nextRunAt` to the next slot **after now**, which collapses missed slots into one catch-up run;
    - commits, then enqueues `BackupRunTask` from `afterCommit` with `scheduleOptional`.
- **Rationale**:
  - The repeatable job meets the 5-minute bound without depending on external cron configuration.
  - `SKIP LOCKED` lets several workers run passes safely.
  - Advancing to "next after now" implements a single catch-up run.
- **Alternatives considered**:
  - Adding `TaskInterval.Minute`: requires every deployment to add a new external cron call, otherwise schedules would be up to 24 h late.
  - One delayed Bull job per schedule: fragile on Redis loss and edits.

## R8. Computing the next run time with time zones and DST (FR-011, edge cases)

- **Decision**: Add `BackupScheduleHelper.nextRunAt(schedule, after: Date)` in `shared/utils/BackupScheduleHelper.ts`. It is shared because the client shows "Next run".
  - It uses `Intl.DateTimeFormat` with `timeZone` to get wall-clock parts, and a small offset-search routine to convert wall time to UTC. No new dependency is added; `date-fns` is available but `@date-fns/tz` is not.
  - **Hourly**: the next `:00` UTC boundary after `after`, plus a stable per-schedule minute offset (`hash(id) % 10`) to spread load. It stays within FR-020's 5-minute start window, because "due" is defined as that offset minute.
  - **Daily/weekly**:
    - Compute the candidate wall time in the zone.
    - If that wall time does not exist (spring forward), use the first valid instant after it.
    - If it occurs twice (fall back), use the **first** occurrence.
    - Weekly adds a weekday match (0 = Sunday … 6 = Saturday).
  - The time zone is validated with the existing `zodTimezone()` (`server/utils/zod.ts`). It defaults to the creating user's `timezone`, then to `UTC`.
- **Alternatives considered**:
  - Adding `luxon` or `@date-fns/tz`: an acceptable fallback if the in-house routine proves error-prone, but a new dependency for about 40 lines.
  - Storing a cron string: overkill for three frequencies.

## R9. Preventing overlapping runs (FR-017) and concurrent restores (FR-039)

- **Decision**: Enforce both limits in the database with partial unique indexes on `backup_runs`:
  - `UNIQUE ("backupScheduleId") WHERE state IN ('pending','running') AND type = 'backup'`
  - `UNIQUE ("targetCollectionId") WHERE state IN ('pending','running') AND type = 'restore'`
  - Inserting a run that violates an index raises `UniqueConstraintError`. The scheduler records nothing (the due slot is simply advanced). `backupSchedules.run` returns HTTP 409 with "A backup is already running for this schedule"; restore returns "A restore into this collection is already in progress".
  - Stale `running` runs whose task died are failed by `ErrorTimedOutBackupRunsTask` (cron, hourly, 6 h timeout for backups and 24 h for restores), following the pattern of `ErrorTimedOutFileOperationsTask`.
- **Rationale**: These limits are correct across processes and survive Redis loss. Using `MutexLock` alone would not survive worker crashes cleanly.
- **Alternatives considered**: `MutexLock.tryUsing` only. It is kept as a secondary guard around the run body (`backup-run:<scheduleId>`) to stop duplicate execution of the same job on Bull retry.

## R10. Producing the archive (FR-024, FR-026, FR-027, FR-028)

- **Decision**:
  - Refactor `ExportJSONTask.exportCollections` so it **adds entries to a caller-supplied `ZipFile`** (yazl) and reports per-entry streams. The new building block is `JSONExportWriter` in `server/utils/JSONExportWriter.ts`, used by both `ExportJSONTask` and `BackupRunTask`.
  - Backup runs pipe the zip output through a `ByteLimitTransform` (fails at `env.BACKUP_MAX_ARCHIVE_SIZE`, default 20 GiB) **directly into** `Upload({ Body })` to the final key. No temp file and no Outline storage are used (G4).
  - On any error, `upload.abort()` aborts the multipart upload so no object appears.
  - Small archives (< 5 MiB) are a single `PutObject`, and the SDK only issues it after the body ends, so an error before then also leaves nothing.
  - The final key is `<destination.prefix>/<schedule.prefix || schedule.slug>/<YYYYMMDDTHHmmssZ>.zip`, with empty segments removed and no leading slash.
- **Content**:
  - The run uses a system context, not a user's permission view (FR-019). Its collection set is:
    - the schedule's `collectionIds` that still exist, are not deleted and are not personal (`ownerId IS NULL`); or
    - every non-personal, non-deleted collection, **including private ones** (`includePrivate: true`), when the list is empty.
  - The document structure comes from `collection.documentStructure`, not `structureFor(user)`, so pages hidden from any one user are included.
  - Archived collections are included when explicitly selected. Whole-workspace schedules include archived collections too; this is a decision, because backups should be complete.
  - `includeAttachments` maps to the existing option. `metadata.json` gets `exportVersion: 2`.
  - **Version 2** means: the version 1 layout, plus guaranteed `id`/`urlId` for every document and `id` for every attachment, plus the `outline-backup/` manifest directory. The JSON importer continues to accept 1 and 2. Settings → Export → JSON continues to write version 1 and no manifest, so manual exports are clearly "outside Scheduled Backups".
- **Alternatives considered**:
  - Writing to a temp file, then uploading: needs up to 20 GB of local disk.
  - Uploading to Outline storage and then copying: violates G4.

## R11. Manifest and signature (FR-028, FR-036, SC-006)

- **Decision**:
  - While each entry is streamed into yazl, it passes through a hashing `PassThrough` (SHA-256) that resolves a promise with `{ path, size, sha256 }`. JSON entries are hashed from their buffers.
  - After every data entry has been consumed, the writer adds `outline-backup/manifest.json` and then `outline-backup/manifest.sig` as the final entries, before `zip.end()`.
  - **Manifest JSON**, serialized canonically (sorted keys, no whitespace): `{ formatVersion: 1, workspaceId, scheduleId, runId, createdAt, exportVersion: 2, collectionIds: [...], files: [{ path, size, sha256 }...] }`.
  - **Signature**: `HMAC-SHA256(key, manifestBytes)` as lower-case hex.
  - **Key**: `hkdfSync("sha256", Buffer.from(env.SECRET_KEY, "hex"), salt = "outline-backup-signing-v1", info = workspaceId, 32)`.
  - New helpers `deriveBackupSigningKey(teamId)` and `hmacSha256(key, data)` go in `server/utils/crypto.ts`. Comparisons use the existing `safeEqual`.
- **Verification** (`ArchiveVerifier`) runs as a full pass with `ZipHelper.walk` and the limits from R13 **before any write**. Restore stops with "This archive was changed after it was created" if any of the following hold:
  - the signature does not match;
  - `workspaceId` differs from the restoring workspace;
  - a file is listed but missing;
  - a size or hash differs;
  - a file is present but not listed, other than the two manifest entries;
  - a path appears twice.
- **Outcome**: Archives without `outline-backup/manifest.json` are `unsigned` ("Created outside Scheduled Backups"). An archive that has a manifest without a signature, or a signature without a manifest, is treated as **changed**, not unsigned. This prevents a downgrade by deleting the signature.
- **Rationale**: HKDF gives a proper per-workspace key derived from the workspace id and server secret, as the spec requires. Hashing during the stream avoids a second read of attachments.
- **Alternatives considered**:
  - `HMAC(SECRET_KEY, teamId)` as the key: acceptable, but HKDF is the standard KDF.
  - Asymmetric signatures: no key-management story is needed for an archive that only the same instance restores.

## R12. Retention that never leaves the schedule folder (FR-016, FR-021, SC-008)

- **Decision**:
  - After a successful upload, list `<folder>/` with `Delimiter: "/"`, so only direct children are returned and sub-folders are never descended.
  - Keep keys whose basename matches `^\d{8}T\d{6}Z\.zip$`.
  - Sort by name descending; the format is lexicographically chronological.
  - Delete entries beyond `retention`, oldest first.
  - Failed runs skip retention.
  - Overlap is prevented at save time by `assertFolderIsolated`:
    - normalize each folder to segments;
    - refuse when, on the same destination, one schedule's folder equals another's or is a segment-prefix of it;
    - enforce under `LockHelper.tryAcquire(…, "backup-folders:<destinationId>")` inside the save transaction, so concurrent saves cannot race;
    - re-check when a destination's prefix changes.
  - The schedule slug is generated from the name (`slugify`) plus a 6-char suffix, and is stable after creation.

## R13. Reading archives safely (FR-038, edge cases)

- **Decision**:
  - Destination archives are downloaded with `GetObject` into a local temp file (`tmp` dir, same as imports). A byte-limit stream (`env.BACKUP_MAX_ARCHIVE_SIZE`) is applied while writing, because yauzl needs random access.
  - Uploaded archives use the existing attachment upload with `AttachmentPreset.WorkspaceImport` (same size limit as JSON import, FR-030) and `FileStorage.getFileHandle`.
  - Both are read with `ZipHelper.walk` / `toFileTree` with:
    - `maxEntries: ImportValidation.maxZipEntries`;
    - `maxTotalSize`: the archive limit;
    - a per-entry `readBuffer(maxSize)` for JSON entries;
    - attachment entries streamed rather than buffered.
  - Unsafe paths are **rejected** rather than skipped: absolute paths, `..` segments, backslashes, drive letters and NUL. `ZipHelper.walk` gets a `rejectUnsafePaths: true` option so the whole archive fails with "The archive contains unsafe file paths".
  - Temp files are removed in `finally`.

## R14. Restore as a new collection (FR-031, FR-032)

- **Decision**: Reuse the existing JSON import pipeline (`JSONImportsProcessor` → `JSONAPIImportTask` → `ImportsProcessor.createCollectionsAndDocuments`). It already generates new ids and preserves urlIds when free.
  - `BackupRestoreTask` verifies the archive and checks permissions against the manifest's `collectionIds` (FR-032).
  - It then creates an `Import` (service `json`) whose `input` carries `{ backupRunId }`.
  - Its `scratch` points at the archive source:
    - `{ storageKey }` for uploads, as today;
    - `{ backupDestinationId, archiveKey }` for destination archives.
  - `JSONAPIImportTask.processBootstrap` and `onAllTasksCompleted` resolve the file handle through a new `ImportArchiveSource.open(scratch)` that supports both sources. The destination variant downloads to a temp file as in R13.
  - Existing queued imports carrying only `storageKey` keep working, as AGENTS.md requires for persisted task input.
  - When the import reaches a terminal state, an `ImportsProcessor` hook updates the `BackupRun` (summary from `documentCount`).
- **Alternatives considered**: Re-implementing a new-ids restore inside `BackupRestoreTask`. That duplicates complex import code (structure building, mention rewriting).

## R15. Restore in place with original ids (FR-033 – FR-035, FR-040)

- **Decision**: A new command, `backupInPlaceRestorer` (`server/commands/backupInPlaceRestorer.ts`), runs from `BackupRestoreTask` after verification.
  1. Parse the chosen archived collection's JSON (one collection per restore). Order documents parent-first from `documentStructure`, then add any documents missing from the structure.
  2. Process the attachments (FR-035) **first**:
     - Look up `Attachment.findByPk(id)`. Reuse it only if `teamId` matches and `can(actor, "read", attachment)`.
     - Otherwise create a new attachment from the archive entry with `attachmentCreator({ id: randomUUID(), source: "import", preset: DocumentAttachment, … })`, streamed from the archive. If the archive lacks the file, skip it and count it as skipped.
     - Build an `attachmentIdMap`.
  3. For each archived page, in its **own transaction** so partial progress persists, as the spec requires:
     - Load the match with `Document.unscoped().findByPk(id, { paranoid: false, lock: NO_KEY_UPDATE, transaction })`.
     - **Classify**:
       - `update`: same team, not deleted, and the collection is the target or one the actor can `update`.
       - `undelete`: same team and `deletedAt` set.
       - `create`: no row.
       - `copy`: otherwise, meaning another team or a non-manageable collection. The existing row's fields are never read beyond `teamId`, `collectionId` and `deletedAt`.
     - **Content**: run `rewriteAttachmentReferences` (exported from `JSONAPIImportTask.ts`) with the map, then `withTrailingNode(DocumentHelper.toProsemirror(data))`.
     - **update** and **undelete**:
       - For `undelete`, first call `document.restoreTo(ctx, { collectionId: target })`.
       - Then set `title`, `icon`, `color`, `content` and `text`, and call `DocumentHelper.applyToState(document, doc)` under the row lock. This is the `Document.restoreFromRevision` pattern.
       - Save with `document.saveWithCtx(ctx, …, { name: "update" })`, which yields the normal revision through `RevisionsProcessor`, plus websocket and search events (FR-040).
       - Set the position with `documentMover` (parent and index inside the target).
     - **create**: `Document.createWithCtx(ctx, { id, urlId, … publishedAt: now, collectionId: target, parentDocumentId })`, then `collection.addDocumentToStructure`.
       - If the `urlId` is already used, a new urlId is generated and reported.
       - A parent that is neither restored nor existing in the target falls back to the top level.
     - **copy**: same as create, with `id = randomUUID()` and a new `urlId`. Mentions and links pointing at the old id are not rewritten (those keep pointing at the existing page). The page counts as "restored as a copy".
  4. Progress counters are written to `backup_runs.progress` every 25 pages and broadcast (R17). On a thrown error, the run becomes `failed` with counts so far.
- **Rationale**:
  - This reuses existing commands, so every change emits the same events as an editor save or a trash restore (FR-040).
  - Locks follow AGENTS.md guidance (`LOCK.NO_KEY_UPDATE`, `applyToState` under the lock).
  - Permanently deleted documents leave no row (`documentPermanentDeleter` hard-deletes), so they fall into `create` with the original id. This satisfies acceptance 3.3 and the "permanently deleted while the record still exists" case in 3.1.

## R16. Permissions model (FR-007, FR-010, FR-013 – FR-015, FR-029, FR-032, FR-033, FR-042, FR-043)

- **Decision**: Add a policy file `server/policies/backups.ts` built on the existing `allow`/`and`/`or` helpers.
  - A **manager of collection C** is `can(user, "update", C)`, i.e. a team admin or `CollectionPermission.Admin` membership on an active, non-personal collection.
  - `canSetUpBackups(user, team)` holds when all of these are true:
    - the feature is enabled for the workspace (R18);
    - `!user.isSuspended`, `!user.isViewer`, `!user.isGuest`;
    - `isTeamMutable`;
    - either `isTeamAdmin`, or the `BackupsManagersCanSetUp` preference is on and the user manages ≥ 1 collection.
  - Abilities:
    - `Team`: `createBackupDestination`, `listBackupDestination`, `createBackupSchedule`, `listBackupSchedule`.
    - `BackupDestination`: `read` (anyone who can set up backups), `update`/`delete` (admin or `createdById` and still able to set up backups), `check`.
    - `BackupSchedule`:
      - `read`/`maintain`: admin or manages ≥ 1 collection in `collectionIds`; whole-workspace schedules are admin only.
      - `manageAll`: admin or manages every collection.
      - `delete` is `manageAll`.
    - `Collection`: `restoreInPlace` (admin or manager), and `readBackupStatus` (`read`).
  - Field-level rules from FR-013 and FR-015 are enforced in the update command (`backupScheduleUpdater`), not the route, because they depend on the diff: added ids must be managed; removed unmanaged ids, destination change, prefix change and emptying the list need `manageAll` or admin.
  - API key authentication is allowed for destinations and schedules reads and writes (external configuration tools, drift detection). Secret writes require an admin or the creator, as for any update.
- **Rationale**: This follows the "verify on server, picker filtered on client" approach, and maps directly onto the spec's permission decisions.

## R17. Real-time updates

- **Decision**: Add named websocket events instead of the generic `entities` event, which only supports documents, collections, groups and teams.
  - `backupRuns.update` goes to `user-<actorId>` for restores and to the admins plus maintainers for schedule runs.
  - `backups.collectionBackedUp { collectionId, lastBackedUpAt }` goes to `collection-<id>`, so every reader receives it (FR-041).
  - `backupSchedules.update` and `backupDestinations.update` go to the same audience as `read`.
  - These are emitted from a `BackupsWebsocketProcessor` plugin processor that handles the model events created by `*WithCtx`. Run progress updates use `Event.schedule` to avoid persisting noisy rows.
  - The client registers the handlers in `app/components/WebsocketProvider.tsx` (a new `useBackupHandlers`).

## R18. Feature gating, plans and settings (FR-025, FR-043, FR-044)

- **Decision**:
  - **Environment** (`server/env.ts`):
    - `SCHEDULED_BACKUPS_ENABLED` (boolean, default `true`)
    - `BACKUP_ALLOW_SERVER_CREDENTIALS` (default `false`, ignored on cloud)
    - `BACKUP_ALLOW_PRIVATE_ENDPOINTS` (default `false`, ignored on cloud)
    - `BACKUP_MAX_ARCHIVE_SIZE` (bytes, default `21474836480`)
  - **Plans**: add `PlanFeature.ScheduledBackups` (Business, Enterprise) and `PlanFeature.HourlyBackups` (Enterprise only) to `shared/types/plans.ts` and `PlanHelper.features`. Today every `Team.plan` returns the default plan, so plan gating is effectively a hook for the hosted build.
  - **Cloud beta**: add `TeamFlag.ScheduledBackupsBeta`.
  - `BackupFeatureHelper.isAvailable(team)` is `env.SCHEDULED_BACKUPS_ENABLED && (!env.isCloudHosted || team.getFlag(TeamFlag.ScheduledBackupsBeta) > 0 || teamHasEntitlement(team, PlanFeature.ScheduledBackups))`.
  - `BackupFeatureHelper.hourlyAllowed(team)` is `!env.isCloudHosted || teamHasEntitlement(team, PlanFeature.HourlyBackups)`.
  - **Workspace preferences**: add `TeamPreference.ScheduledBackups` (default `true`, "Enable scheduled backups") and `TeamPreference.BackupsManagersCanSetUp` (default `true`). Both go through the existing five touch points: enum, type, `TeamPreferenceDefaults`, the zod schema in `server/routes/api/teams/schema.ts`, and the client UI.
  - **When disabled**: the scheduler writes no runs (it skips without recording) and the settings become read-only for non-admins. The current run finishes.
- **Alternatives considered**: Only an env flag. That would not satisfy the per-workspace admin toggles.

## R19. Failure notifications (FR-018, FR-023)

- **Decision**:
  - Add `NotificationEventType.BackupFailed = "emails.backup_failed"` and `NotificationEventType.BackupNeedsReview = "emails.backup_needs_review"`, both default `true` in `NotificationEventDefaults`.
  - The schedule id goes in `Notification.data` (JSONB), so no new FK column is needed.
  - `consecutiveFailures` is incremented on failure and reset on success. When it reaches 3 and `failureNotifiedAt` is null, `BackupFailureNotificationsTask` notifies all active admins plus the creator (if active and still allowed to `maintain`), then sets `failureNotifiedAt`. A success clears it.
  - Emails are new `BackupFailedEmail` and `BackupNeedsReviewEmail` templates (pattern: `WebhookDisabledEmail`, `ExportFailureEmail`). They check the subscription in `beforeSend`, per AGENTS.md.
  - **Creator review flag**: `UserSuspendedProcessor`, `UserDeletedProcessor` and `UserDemotedProcessor` (existing) gain a call to `BackupScheduleHelper.flagForReview(userId)`, which sets `reviewRequiredAt` and `reviewReason` on schedules they created and notifies admins. Access loss is also detected at run time, when the creator can no longer `maintain`.
  - **Destinations** whose creator is deleted become admin-managed. This is implicit, because `update` for non-admins requires `createdById === user.id` and an active user.

## R20. Audit events and rate limiting (FR-045, FR-046)

- **Decision**:
  - **Model events**: `backupDestinations.*` and `backupSchedules.*` through `eventNamespace` and `*WithCtx`. `changes` hold field names and values except BLOB (secret) columns; `secretAccessKey` appears as `{ secretChanged: true }` in `data`.
  - **Explicit events** through `Event.createFromContext`: `backupSchedules.run`, `backupSchedules.pause`, `backupSchedules.resume`, `backupDestinations.check`, `backupRestores.create`.
  - Add all of them to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts` and to the `Event` union in `server/types.ts`.
  - **Rate limits**:
    - `backupDestinations.check`: `RateLimiterStrategy.TenPerMinute`.
    - `backupSchedules.run`: `FivePerMinute`.
    - `backupArchives.list`: `TwentyFivePerMinute`.
    - `backupRestores.create`: `FivePerMinute`.
    - `rateLimiter` keys per user by default. A per-workspace bucket is added with `RateLimiterStrategy.OneHundredPerHour` keyed on `teamId` for check and restore.

## R21. Run history retention (FR-022)

- **Decision**: `CleanupOldBackupRunsTask` (`CronTask`, daily, partitioned) deletes `backup_runs` older than 90 days that are not `pending` or `running`.

## R22. "Last backed up" indicator (FR-041)

- **Decision**: Compute on read; do not denormalize onto `collections`.
  - Each completed run stores `includedCollectionIds UUID[]`, with a GIN index.
  - The endpoint `backups.collectionStatus({ collectionId })` checks whether the collection is in an active, non-paused schedule. That means `collectionIds @> {id}`, or a whole-workspace schedule with the collection non-personal.
  - If so, it returns `max(finishedAt)` of complete runs whose `includedCollectionIds @> {id}`. Otherwise it returns `null`.
  - Readers get live updates through `backups.collectionBackedUp`.
- **Rationale**: This avoids touching the hot `collections` table and presenter, and avoids stale indicators after a collection is removed from a schedule.

---

## Technology summary

| Concern | Choice | Existing / new |
|---|---|---|
| S3 protocol | `@aws-sdk/client-s3`, `@aws-sdk/lib-storage` | existing |
| HTTP handler with SSRF filter | `@smithy/node-http-handler` + vendored `requestFilteringAgent` | new direct dependency (already transitive) + existing |
| Zip write / read | `yazl` / `yauzl` through `ZipHelper` | existing |
| Hash / HMAC / KDF | Node `crypto` (`createHash`, `createHmac`, `hkdfSync`) | built-in |
| Encryption at rest | `@Encrypted` decorator | existing |
| Scheduling | Bull repeatable job + `CronTask` safety net | existing infrastructure |
| Time zones | `Intl.DateTimeFormat` helper | built-in |
| Validation | zod schemas + `validate()` middleware | existing |
