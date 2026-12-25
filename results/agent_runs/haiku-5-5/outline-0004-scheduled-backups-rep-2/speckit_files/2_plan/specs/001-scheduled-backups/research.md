# Phase 0 Research: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Each decision follows the format: **Decision**, **Rationale**, **Alternatives considered**. Sources are existing repository files, cited by path. No NEEDS CLARIFICATION items remain: where the spec and the repository disagreed, the decision below resolves it and the product owner can override it.

## R-000: Governing standard

**Decision**: Use `AGENTS.md` at the repository root as the governing standard, because `.specify/memory/constitution.md` is the unfilled template with no ratified principles or gates.

**Rationale**: `AGENTS.md` is the only checked-in set of enforceable rules. The plan's Constitution Check is written against it.

**Alternatives considered**: Running `/speckit-constitution` first would have produced principles that nobody ratified. That is outside this step's scope and would have required a decision that nobody was available to make.

## R-001: Archive format and what gets written

**Decision**: Build backup archives with the existing JSON export code path, extended by a backup mode in `server/queues/tasks/ExportJSONTask.ts`. Backup archives set `exportVersion: 2` in `metadata.json` and add `manifest.json` (see `contracts/archive-manifest.schema.json`). The manifest lists every other entry's path, size and SHA-256 digest. Digests are computed by a pass-through hash on each source stream as it is written, so no second read is needed. Settings → Export keeps writing version 1 with no manifest (unchanged). The archive is written to a temporary file via `ZipHelper.toTmpFile`, which is then streamed to storage.

**Rationale**: FR-021 requires the existing JSON export format at version 2. `ExportJSONTask` already implements per-collection structure, documents, attachments and `AttachmentHelper.addToArchive`, so the backup format stays identical to what a person can download (FR-039). Hashing on the stream avoids reading 20 GB of attachments twice. Writing to a temporary file keeps memory bounded and lets the run fail cleanly (partial archive discarded, edge case in spec).

**Alternatives considered**:
- *Compute digests in a second pass over the finished zip.* Rejected: it doubles read I/O for archives that can reach 20 GB.
- *Write a separate manifest object next to the archive.* Rejected: the spec requires the manifest inside the archive (FR-023), and a separate object would also break the "one file per run" retention rule.
- *A new archive format.* Rejected: it would duplicate the export code and break the "same content a person could export" guarantee (FR-039).

**Implementation note**: The size cap (FR-020) is checked while writing (a running byte counter against `BACKUP_ARCHIVE_MAX_SIZE`, default 20 GB) and again before upload. Both failures name the cap and the archive size.

## R-002: Credential storage and key derivation

**Decision**: Store the optional access key id and secret access key together as one ciphertext column, `credentialsEncrypted`, encrypted with AES-256-GCM. The data key is derived from the existing `SECRET_KEY` with HKDF-SHA256 using the info string `scheduled-backups:credentials`. Read responses return only `accessKeyIdSuffix` (last four characters) and `hasSecret`. Empty secret fields on update keep the stored value (FR-006). The manifest signing key is derived with HKDF from `SECRET_KEY`, salted with the workspace id, using the info string `scheduled-backups:manifest` (see R-008).

**Rationale**: AGENTS.md forbids storing sensitive data in plain text, and the spec requires that secrets never appear in reads, logs or events (FR-008, SC-008). Reusing `SECRET_KEY` avoids a new operator secret and matches the spec's signing-secret assumption. The random per-record IV and the GCM tag give authenticated encryption, so a tampered ciphertext fails to decrypt.

**Alternatives considered**:
- *Plain text in the database.* Rejected: violates AGENTS.md and FR-008.
- *A new `BACKUP_ENCRYPTION_KEY` environment variable.* Rejected: a second secret for operators to manage with no security gain over `SECRET_KEY`, which already protects the database's own sensitive material.
- *External secret manager.* Rejected: out of scope for the first release and adds a provider dependency.

**Caveat carried into the spec's assumptions**: Rotating `SECRET_KEY` makes stored credentials undecryptable and makes earlier archives fail verification. Both are documented behaviour, as the spec already states. The UI should show a "stored credential cannot be read" state rather than crashing.

## R-003: Scheduling engine

**Decision**: Add `TaskInterval.Minute` and a `ScheduledBackupsTask` `CronTask` that runs every minute from the existing cron scheduler in `server/services/cron.ts`. Each tick runs one indexed query for schedules with `paused = false AND nextRunAt <= now` and handles each in a transaction:
1. Lock the schedule row with `FOR UPDATE SKIP LOCKED`.
2. Compute every missed occurrence up to now (using R-004).
3. If the schedule is paused, record each occurrence as a `skipped` run with reason "Skipped because paused" (FR-016).
4. If active, insert one `queued` `BackupRun` per occurrence that is not yet recorded, and set `nextRunAt` to the next occurrence.
5. Commit, then enqueue `BackupRunTask` for each new run in `afterCommit`, with `jobId = backup-run:<runId>`. Enqueue failures are logged and do not fail the commit (AGENTS.md rule). The tick's run sweep will pick up any queued run that was never started.

"Run now" calls the same claim with a manual trigger, so the one-run-in-progress rule (FR-015) is enforced in one place.

**Rationale**: A per-minute tick gives the "daily at 02:30" timing the spec describes. An hourly tick would run a 02:30 schedule at 03:00. `SKIP LOCKED` lets several API or worker processes run the tick without double-claiming. The `jobId` makes enqueue idempotent. Recording missed occurrences is what the spec's "Skipped because paused" history requires.

**Alternatives considered**:
- *Hourly tick only.* Rejected: up to 59 minutes of lateness and an awkward "daily at 02:30" story.
- *Per-schedule Bull repeatable jobs.* Rejected: the repository already runs scheduled work through `CronTask` with a single tick. Repeatable jobs would be a second scheduling mechanism to operate and to keep in sync with paused state and time-zone changes.
- *External cron calling `/api/cron/:period`.* Rejected as the primary path: it depends on operators configuring an external caller. It remains available because the new period value is accepted by the existing endpoint.

**Concurrency guard**: A partial unique index on `backup_runs(schedule_id) WHERE type = 'backup' AND state IN ('queued', 'running')` enforces one active backup per schedule at the database level (FR-015). A duplicate "Run now" returns a 409 with the notice text.

**Stale runs**: A run in `running` for longer than the run lease (default 6 hours, refreshed by the run task every minute) is moved to `failed` with the error "The run stopped before it finished" by the tick. This stops a crashed worker from blocking a schedule forever.

## R-004: Time zones and DST

**Decision**: Add a `timezone` column to `teams` (IANA name, default `UTC`) and expose it on the Backups settings page. Next-occurrence math lives in `shared/utils/backupSchedule.ts` and uses `Intl.DateTimeFormat` (formatToParts) to convert between wall-clock time and UTC. A nonexistent local time in a DST gap resolves to the first instant after the gap (spec edge case). An ambiguous time in a DST overlap resolves to the earlier instant. Archive keys use UTC timestamps (FR-022).

**Rationale**: The spec says schedules run in the workspace's configured time zone, but the repository has no workspace time-zone field (checked: `server/models/Team.ts` and `shared/types/team.ts`). The spec's stated behaviour needs one, so the decision adds it. `Intl` is built into Node and the browser, so the pure function is shared between the server and the client's "next run" preview without a new dependency.

**Alternatives considered**:
- *Store every schedule in UTC.* Rejected: contradicts the spec's rule that schedules keep their local time when the zone changes.
- *Add `luxon` or `@date-fns/tz`.* Rejected for now: a new dependency for a bounded calculation. Revisit if more time-zone work appears.
- *Per-schedule time zone.* Rejected: the spec says "the workspace's time zone".

**Decision for the product owner**: The spec assumes a workspace time-zone setting exists. This plan adds one with default `UTC`. Confirm the default and whether the setting should be shared with other features.

## R-005: Permissions, workspace toggles and plan gating

**Decision**:
- Three cancan policies: `server/policies/backupDestination.ts`, `backupSchedule.ts`, `backupRun.ts`. A user can read or change backup objects only if they are an admin, or a collection manager (for schedules, per FR-013 and FR-014).
- Creating a schedule requires admin, or management of every included collection. A schedule with no collections is admin-only (FR-010).
- Schedule collections are limited to those the editor can see (FR-013). Personal collections (`Collection.ownerId` not null) are excluded from whole-workspace schedules and cannot be added to any schedule.
- Two team preferences in `shared/types/team.ts`: `ScheduledBackupsEnabled` (admin toggle, FR-038) and `CollectionManagersCanSetupBackups` (admin toggle, FR-038). When the second is off, only admins may add destinations, create schedules or restore.
- Plan gating through `PlanFeature` in `shared/types/plans.ts`: `ScheduledBackups` included in Business and Enterprise; `HourlyBackups` included in Enterprise only. The `HourlyBackups` check applies only when `env.isCloudHosted` is true (spec assumption). Self-hosted instances bypass plan checks.
- Operator switch: `SCHEDULED_BACKUPS_ENABLED` in `server/env.ts`, default `true` on self-hosted and false on cloud until GA. When false, routes return 404 and the scheduler tick is a no-op.
- Viewers and guests see nothing except `backupRuns.collectionStatus`, which returns only a "last backed up" timestamp for collections they can read (FR-042, SC-009).

**Rationale**: Cancan policies are the repository's authorization layer (AGENTS.md). Team preferences are the existing place for workspace toggles (`TeamPreference`). Putting plan gating on `PlanFeature` matches how other gated features work.

**Alternatives considered**: Permission flags on the user record. Rejected: the spec's toggles are workspace-wide.

## R-006: Storage client, network and endpoint safety

**Decision**: Build one S3 client per destination in `server/storage/backupS3Client.ts`:
- `endpoint`, `region`, `forcePathStyle` from the destination.
- Credentials: when a key is stored, use it (decrypted per R-002). When none is stored, pass no credentials so the SDK's default provider chain applies (FR-004).
- Per-step timeout of 20 seconds (FR-003), via the SDK request handler's timeout, with `maxAttempts: 1` for the connection check.
- Plain `http` is accepted. The API response includes a `warnings` array with a plain-text notice, and the form warns (FR-002).
- Endpoint guard: accept `http:` and `https:` only; refuse link-local addresses (`169.254.0.0/16`, `fe80::/10`) and the cloud metadata hostnames. Allow private network addresses and loopback, because the spec requires private-network MinIO (FR-002).
- Redirects are not followed by the SDK for these requests; any 3xx is reported as a failed step with its status.

**Rationale**: The spec explicitly allows private addresses, so the SSRF filter used for webhooks and unfurls cannot be reused unchanged. Refusing link-local and metadata addresses still blocks the highest-impact target (instance credentials) while meeting the requirement. Only admins and managers can set endpoints (R-005).

**Alternatives considered**:
- *Reuse `server/utils/fetch` or the `requestFilteringAgent` as-is.* Rejected: it blocks private ranges, which the spec needs.
- *Allow any endpoint.* Rejected: exposes the instance's metadata service to any admin-level user.

**Security note for review**: This is the one place the feature makes server-side requests to addresses an admin chooses. The review should confirm the link-local refusal and that the endpoint is never echoed back into error output beyond what the spec requires.

**Connection check error body**: FR-003 requires the storage service's response body without alteration. The check reads `$response.body` on SDK failures (bounded to 8 KB) and returns it verbatim with the HTTP status. The plan includes a test per provider scenario (SC-002). If the SDK does not expose the body for a case, the check reports the status and the SDK message, and the gap is noted in the response.

## R-007: Concurrency for restores and run ownership

**Decision**:
- Backup runs: enforced by the partial unique index (R-003). A run owns the schedule until it reaches `complete`, `failed` or `skipped`.
- Restores into a collection: a Redis lock keyed `backup-restore:collection:<collectionId>` from `Redis.ephemeralClient`, acquired with `MutexLock`-style semantics and extended by the restore task every 30 seconds while it runs. A second restore into the same collection is recorded as `waiting` and re-enqueued with a 60-second delay until the lock is free (spec edge case: "the second waits and shows that another restore is running").
- Restore run ownership is not limited to one per schedule (restores have no schedule).

**Rationale**: The database enforces the schedule invariant; a short-lived Redis lock suits per-collection restore, which spans many minutes and is extended, as AGENTS.md prescribes for locks.

**Alternatives considered**:
- *Advisory lock in Postgres.* Rejected: a long restore holds a transaction or session; AGENTS.md's migration guidance warns about this pattern.
- *Serialize all restores globally.* Rejected: the spec only asks for per-collection serialization.

## R-008: Verification before writes, and the two restore paths

**Decision**:
1. **Stage**: For a destination archive, stream the object to a temporary file. For an upload, the file is already staged in storage by the existing upload flow.
2. **Verify** (`server/commands/backupArchiveVerifier.ts`): read the zip with `ZipHelper.walk` using entry-count, per-entry and aggregate byte limits (AGENTS.md). Check the manifest's HMAC signature over canonical JSON (keys sorted, `signature` field removed) with the key from R-002. Check every listed file's SHA-256 and size, and that no unlisted file exists except `manifest.json`. Check that document ids are unique across all collection data files (FR-036). Any failure stops the restore with "This archive was changed after it was created" for digest or signature failures, or the specific message for limit and structure failures, and writes nothing.
3. **Non-export refusal**: A zip without `metadata.json` (or with an unknown `exportVersion`) is refused as "not a recognized export" before anything is written (FR-034).
4. **Archives without a manifest** (version 1 exports and pre-feature archives) skip step 2's signature checks, are labelled "Created outside Scheduled Backups" in the dialog (FR-025), and still pass the limit, structure and duplicate-id checks.
5. **As new collection**: after verification, stage the verified archive under a new `Import` storage key and create an `Import` of service `json`, reusing `JSONImportsProcessor` and `JSONAPIImportTask` unchanged except that they accept `exportVersion` 2 metadata. The existing import task then creates the collection with new ids (FR-027).
6. **In place**: run `BackupRestoreTask` (R-009).

**Rationale**: Verification-first is the spec's rule (FR-024). Reusing the JSON import keeps the as-new path identical to the existing feature (the spec says "equivalent to the existing JSON import"). Staging copies the archive once more into storage, which the plan accepts for simplicity.

**Alternatives considered**:
- *Import directly from the destination without staging.* Rejected: it needs `JSONAPIImportTask` to accept a local path or a foreign storage backend, a larger change to a shared pipeline.
- *Verify while importing, rolling back on failure.* Rejected: the spec requires nothing to be written when verification fails.

**Verification cost**: Verification reads the archive once more than the import. For a 20 GB archive this is an accepted cost; it is streamed, not buffered.

## R-009: In-place restore semantics

**Decision**: `BackupRestoreTask` (non-retryable: `attempts: 1`) processes archived documents one at a time (no parallel requests, so no overlapping retry hazards) in this order:
- Look up each document by its archived id across the instance, including trashed and soft-deleted rows (spec: matched across the whole instance).
- **Exists and the restorer can manage its current collection**: update title, content and position with `documentUpdater` (creates a revision, FR-028) and move it into the target collection with `documentMover` if needed. If it is in trash, restore it with `documentRestorer` first.
- **Exists in a collection the restorer cannot manage**: leave unchanged, add to `skipped` list (FR-029).
- **Permanently deleted, record gone**: create with `documentCreator` passing the archived `id` (the command already accepts an id), in the target collection, so the web address (`urlId`) matches the archive (FR-028).
- **Created after the archive**: not in the archive, so not touched (FR-028).

Attachments: for each archived attachment id, if the attachment row exists in the workspace, link it to the restored document (set `documentId`) and do not upload (FR-030, SC-007). If not, create it with `attachmentCreator` using the archived id and upload the file from the archive. Because the original ids are preserved, existing references in restored content already point to the restored attachments, so the FR-031 rewrite is a no-op in the normal path. The task counts references that still cannot be resolved (for example, when attachments were off in the archive) and reports them in the summary (spec edge case).

Progress (documents restored, attachments restored, skipped, unresolved counts) is written to `backup_runs.progress` every 25 documents and at the end. At completion, the run is marked `complete` and the collection link is in the summary.

**Rationale**: `documentCreator`, `documentUpdater`, `documentMover` and `documentRestorer` already produce revisions and the normal change events (FR-032). Preserving ids is what makes the restore fix broken links (SC-005).

**Alternatives considered**:
- *Parallel document writes for speed.* Rejected: AGENTS.md warns that parallel work inside a retried task can overlap its retry; the restore is also not retried.
- *Rewriting every attachment reference to new ids.* Rejected as the normal path: preserving ids makes it unnecessary; the counter covers the remaining case.

## R-010: Failure notifications and emails

**Decision**: Track `failureStreak` on `backup_schedules`, updated in the same transaction as the run's final state. When a run fails and the streak becomes exactly 3, enqueue `BackupFailureNotificationsTask`, which creates one in-app `Notification` per recipient and enqueues one email. The recipients are the schedule's creator (if the user still exists) and every active workspace admin. A success resets `failureStreak` to 0, which allows a later streak of three to notify again (FR-019). A `NotificationEventType` value, `backupsFailing`, is added to `shared/types/notifications.ts`. The email template `BackupFailureEmail.tsx` includes the provider's error. Its `beforeSend` reloads the recipient and checks notification settings, returning false when the recipient has opted out (AGENTS.md rule).

**Rationale**: Notifying at the exact transition keeps the spec's "one email and one in-app notification each" promise without spamming on runs 4, 5, 6.

**Alternatives considered**: Notify on every failed run after the third. Rejected: the spec says one notification each.

## R-011: Core feature, not a plugin

**Decision**: Implement the feature in core `server/`, `app/` and `shared/`, not as a `plugins/` package.

**Rationale**: The feature extends the export and import pipelines, team preferences, plan features, the collection Overview and the settings navigation. Plugins extend through hook points that do not cover these. The operator switch (R-005) provides the "turn it off entirely" requirement without a plugin.

**Alternatives considered**: A `plugins/backups/` package. Rejected: it would need several new hook points in core just to reach the settings page and the export code, so the plugin boundary would not reduce coupling.

## R-012: "Last backed up" on collection Overview

**Decision**: `backupRuns.collectionStatus` (`POST /api/backupRuns.collectionStatus`, body `{ collectionId }`) returns `{ lastBackedUpAt }` for a collection the caller can read. The value is the latest `finishedAt` among `complete` backup runs whose `collectionIds` snapshot contains the collection (JSONB containment, indexed with GIN). When a backup run completes, the run task emits a websocket event (`collections.backedUp`, with `collectionId`) for each covered collection. The Overview store refetches `collectionStatus` on that event, so the line updates without reloading (FR-042).

**Rationale**: Keeping the timestamp out of the collection presenter avoids an extra query on every collection read and keeps the value off payloads that many users receive. The websocket event reuses the repository's existing event-driven update path.

**Alternatives considered**:
- *Add `lastBackedUpAt` to the collection presenter.* Rejected: a per-collection subquery on every collection read.
- *Polling.* Rejected: the spec asks for updates without reloading.

## Other decisions

- **Collection deletion**: The `BackupsProcessor` removes deleted collections from schedule join rows when the collection-deleted event fires. The run task also filters to existing collections at run start and records the removed count in the run (spec edge case). If no collections remain, the run is `failed` with "No collections are left to back up", and the schedule never falls back to the whole workspace.
- **Destination prefix collisions**: A unique partial index on `backup_destinations`' prefix per schedule (`(destination_id, prefix) WHERE deleted_at IS NULL`) refuses colliding prefixes on save, as the spec requires. The folder name is the schedule's UUID, so renaming a schedule never changes its folder and never orphans archives from retention.
- **Retention**: After a successful upload, list objects under the schedule folder, sort by key (keys embed a UTC timestamp, so lexicographic order is chronological), and delete the oldest beyond `retention` with `DeleteObjects` restricted to that folder. A retention failure leaves the run `complete` and records `retentionError` on the run (spec edge case).
- **Run history**: `CleanupOldBackupRunsTask` (daily `CronTask`) deletes runs older than 90 days (FR-018).
- **Audit events**: New `Event` names (`backupDestinations.create|update|delete|test`, `backupSchedules.create|update|delete|pause|resume|run`, `backupRuns.restore`) are added to the `server/types.ts` event union. Event payloads include changed field names but never secret values (FR-041).

## Open items for the product owner (decisions taken, reversible)

1. Workspace time zone: added as a new column with default `UTC` (R-004).
2. Private-network endpoints are allowed, with link-local and metadata addresses refused (R-006).
3. Plain `http` endpoints are accepted with a warning (R-006, spec assumption).
4. `HourlyBackups` is Enterprise-only on the cloud service and open on self-hosted (R-005).
5. Restore as new collection stages the verified archive once more into storage before import (R-008).
