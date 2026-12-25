# Research: Scheduled Backups

**Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Every decision below was made without a reviewer available. Decisions marked **Review** change what a user or operator sees and should be confirmed by the feature's owners. File references are to the current checkout.

## 1. Core feature, not a plugin

- **Decision**: Build in `server/`, `app/` and `shared/`, next to the export and import code.
- **Rationale**: The feature needs database models, policies, websocket events, notifications, team preferences and changes to `Document` restore events. Plugins can register tasks, processors, API routes and settings pages, but not models or policies.
- **Alternatives considered**: `plugins/backups`. It would still need most of its code in core.

## 2. A separate archive writer, sharing the JSON serialization

- **Decision**: Extract the per-collection JSON serialization from `ExportJSONTask` into `server/models/helpers/JSONExportHelper.ts`, used by both `ExportJSONTask` and a new `BackupArchiveWriter`. Do not create `FileOperation` rows for backups.
- **Rationale**: `ExportTask` stores the archive in Outline's own file storage, which FR-035 forbids, and requires a user. `FileOperation` rows also expire after 15 days and time out after 12 hours. Four behaviors of the current export cannot be reused as they are:
  1. An attachment used on two pages is added to the zip twice. FR-048 treats a duplicate path as tampering, so the writer adds each path once.
  2. A missing attachment is written as an empty file, and a restore would bring back an empty file. The writer omits the entry and records it as missing.
  3. `FileStorage.getFileStream` returns `null` both for a missing file and for a storage error. On `null` the writer calls `getFileExists`. If the file exists, the run fails; otherwise it is recorded as missing. `S3Storage.getFileExists` itself returns `false` on any error, so it needs a variant that reports errors other than "not found".
  4. Collection file names are not checked against `metadata.json`. The writer reserves `metadata` and `manifest`.
- The writer opens one attachment at a time, passes it through a SHA-256 transform and waits for the entry to finish before the next. The hashes are then known when `manifest.json` is written, and memory stays bounded.
- The writer picks the fields of `CollectionJSONExport` explicitly instead of omitting some from `presentCollection`. Owners, permission, sharing and member emails therefore never enter an archive (FR-034, FR-041).
- **Alternatives considered**: Subclassing `ExportTask` and copying the result to the bucket. It breaks FR-035.

## 3. Build locally, then upload in parts

- **Decision**: Write the archive to a private temporary directory (`0700`), then upload it with explicit `CreateMultipartUpload`, `UploadPart` and `CompleteMultipartUpload` calls. Save the upload id on the run before sending the first part. Part size is `max(16 MB, ceil(size / 9000))`, the same for every part.
- **Rationale**: The size cap can be enforced while writing, so nothing reaches the destination when it is exceeded. A saved upload id lets another process abort the upload after a crash. `@aws-sdk/lib-storage` defaults to 5 MB parts, which with S3's limit of 10,000 parts stops near 50 GB, and it does not expose the id early enough. Cloudflare R2 needs equal part sizes.
- **Consequence**: The worker needs free temporary disk of at least the archive size. The run checks free space with `fs.statfs` where the size can be estimated, and reports a full disk clearly. Document this for operators.
- Before uploading, the key is looked up. If an object already exists, the run time moves forward by one second until the key is free, so a customer's file or another workspace's archive is never overwritten.
- **Alternatives considered**: Streaming directly to the bucket. It saves disk, but any retry must rebuild the archive.

## 4. Connecting to customer storage

- **Decision**: One class, `server/storage/backups/BackupStorage.ts`, is the only code that talks to a destination. It wraps `S3Client` with a `NodeHttpHandler` whose agents come from the filtering agents in `server/utils/fetch.ts` (export `buildAgent`).
- **Rationale**: The filtering agent checks the address at DNS lookup for each connection, which covers DNS changes and any followed redirect (FR-007). It also supports a configured outbound proxy; as `fetch.ts` already notes, a proxy resolves DNS again, so egress rules on the proxy remain the operator's responsibility.
- Settings that matter:
  - On cloud the allowlist passed is always `[]` (FR-008). Self-hosted uses `ALLOWED_PRIVATE_IP_ADDRESSES`.
  - `followRegionRedirects` stays off. A wrong region is reported to the user.
  - `requestChecksumCalculation` and `responseChecksumValidation` are `WHEN_REQUIRED`. The SDK's newer default checksums are rejected by several compatible services.
  - Use `ListObjectsV2` and single `DeleteObject` calls. Google Cloud Storage does not support S3 batch delete.
  - Credentials are always passed explicitly. The SDK's default provider chain is reachable only through the server-credentials branch in section 5.
  - Agents are created per `BackupStorage` instance and destroyed with it. The keep-alive options in `fetch.ts` suit short requests, so timeouts are set here: 20 seconds per step for checks, and an idle timeout for transfers.
- Direct dependency to add: `@smithy/node-http-handler`, already in `yarn.lock` through the AWS SDK.
- **Alternatives considered**: Extending `S3Storage`. It reads its settings from `env`, has upload ACL and CloudFront behavior, and hides errors by returning `null`.

## 5. Server credentials

- **Decision (Review)**: A new operator setting, `BACKUPS_ALLOW_SERVER_CREDENTIALS`, default `false`. The mode is stored on the destination as `credentialType: "server"`, and all four conditions of FR-010 are checked when saving, when checking and at each use.
- **Rationale**: The spec requires operator opt-in but names no setting. Checking at use means that turning the setting off takes effect immediately.
- "Amazon S3 endpoint" means `https` and a host matching `s3`, `s3.<region>` or `s3.dualstack.<region>` under `amazonaws.com` or `amazonaws.com.cn`.

## 6. Showing storage errors safely

- **Decision**: A wrapper around the request handler reads at most 64 KB of any response with status 300 or higher, and takes only `<Code>` and `<Message>` from an S3 `<Error>` document. Both are reduced to plain text of limited length, and any occurrence of the destination's keys is replaced. Any other response becomes "HTTP {status}. The endpoint did not answer like S3 storage."
- **Rationale**: FR-019 must hold for every caller, so extraction belongs in one place below the SDK, whose parse errors can include the raw body. A `SignatureDoesNotMatch` response also contains the string to sign, which must not be shown.
- Checks avoid `HEAD`, because its errors have no body.

## 7. Outline's own bucket (FR-011)

- **Decision**: When saving and at the start of a run, refuse a destination with the same bucket and endpoint as Outline's storage; for Amazon endpoints compare the bucket name alone. In addition, after Check connection writes its file, look for the same key in Outline's own storage and refuse if it is there.
- **Rationale**: A name comparison misses DNS aliases of a self-hosted MinIO. The check file detects them.

## 8. Starting due runs within 10 minutes

- **Decision**: The worker service starts a one-minute timer that queues `BackupScheduleDispatchTask`, with a job id based on the current minute so that several workers queue it once. It does not use `CronTask`.
- **Rationale**: Scheduled tasks today run hourly at most, and the `cron` service is not in the default `SERVICES` value (`collaboration,websockets,worker,web` in `server/env.ts`). Many self-hosted installations only call `/api/cron.daily` from outside. A `CronTask` would leave their backups running once a day or never. Every installation must already run a worker, so this needs no operator or cloud change.
- The dispatcher selects schedules with `nextRunAt <= now` using `FOR UPDATE SKIP LOCKED`, moves `nextRunAt` to the next future time, inserts the run in the same transaction and queues it with `afterCommit`. This gives one catch-up run however many were missed, and a duplicate dispatch does nothing.
- The dispatcher also re-queues runs that are pending but were never picked up, fails abandoned runs (section 10), expires prepared restores and, once an hour, queues the review check (section 20).
- **Alternatives considered**:
  - `TaskInterval.Minute`. Rejected for the reason above. Also, `/api/cron.minute` currently falls back to **daily** tasks, and `getStaggerDelay` divides by the stagger window.
  - Bull repeatable jobs. They work, but leave persistent state in Redis that must be migrated whenever the interval changes.

## 9. A separate queue

- **Decision**: Backup runs and restores use a new `backups` Bull queue with `WORKER_CONCURRENCY_BACKUPS` (default 2) jobs per worker. `BaseTask` gets an overridable `queue` accessor. Preparing a restore uses its own `backupPreviews` queue with the same concurrency: someone waits for it, and a slow destination must not take the place of other tasks. Checks and the dispatcher stay on the normal task queue.
- **Rationale**: These jobs can run for hours, and the task queue has 10 slots per worker for notifications, imports and everything else. A backlog there would also delay backups past 10 minutes.
- **Do not attach `HealthMonitor` to this queue.** It ends the process when more than 50 jobs wait and none starts or finishes for 30 seconds. That is normal here at 02:00.
- **Capacity**: Cloud needs enough workers for the busiest minute. Queue delay is measured (section 21) so this can be tuned during the beta.

## 10. Crashes

- **Decision**: A running job updates `heartbeatAt` every 30 seconds. The dispatcher fails runs with no heartbeat for 5 minutes and aborts their recorded multipart upload. Jobs have one attempt. If Bull hands a stalled job to another worker, the task sees the run is not pending, marks it failed and stops. Every update of a run's state is conditional on its current state, so a late worker cannot overwrite a failure.
- Each backup job first removes temporary directories left on its machine by runs that are no longer active.
- **Rationale**: The spec says a stopped worker makes the run Failed. Graceful shutdown allows at most 60 seconds, so long runs end with a deployment. **Review**: on cloud, frequent deployments could affect the 95% success target; measure this in the beta before considering an automatic retry.

## 11. Schedule times

- **Decision**: `shared/utils/backupSchedule.ts` calculates the next time with `@date-fns/tz` (already in `yarn.lock`; add as a direct dependency). It steps by local calendar date and then resolves the time.
- A time skipped by a clock change runs at the first valid moment after it. A repeated time uses the first occurrence. Hourly schedules run at minute 0.
- **Rationale**: Stepping by date is what makes "exactly once per local day" hold. Sharing the code lets the form show the next run.
- Resuming, or making backups available again, moves `nextRunAt` to the future without a catch-up run.

## 12. Availability and plans

- **Decision**: `server/models/helpers/BackupHelper.ts` answers "are backups available and enabled for this team":
  1. `BACKUPS_ENABLED=false`: no.
  2. Self-hosted: yes.
  3. Cloud, during the beta: `TeamFlag.ScheduledBackups` decides. After general availability: `PlanFeature.ScheduledBackups` decides. One constant switches between them.
  4. Then the workspace preference.
- `PlanFeature.HourlyBackups` is separate. `PlanHelper` gives Business `Object.values(PlanFeature)`, so Business must become an explicit exclusion of `HourlyBackups`. Neither feature is added to the Legacy plan.
- Team preferences `ScheduledBackups` and `CollectionManagersCanBackup`, both default `true`, go through the existing `teams.update`, which is admin-only and already audited.
- **Review**: The self-hosted answer does not use plan features, because the spec says self-hosted instances have backups by default. No existing license check is changed.

## 13. Permissions

- **Decision**: "Manages a collection" is a new cancan ability, `backup`, on `Collection`: active, not personal, actor not a viewer or guest, and either a workspace admin or holding a direct or group Admin membership.
- **Rationale**: The existing `update` and `export` abilities allow a viewer or guest who has Admin membership, and the owner of a personal collection. The spec excludes both.
- Schedule and destination abilities depend on several collections, so handlers load the actor's managed collection ids once, without the cache in `Collection.accessibleIds`, and pass a loaded context to the policy. Presenters take the same context and remove names and ids the viewer may not read.

## 14. Archive verification

- **Decision**: The key is `HKDF-SHA256(SECRET_KEY, info = "outline-backup-manifest:v1:" + teamId)`. `manifest.sig` holds the lowercase hex HMAC-SHA256 of the exact bytes of `manifest.json`, compared with `safeEqual`.
- `ZipHelper.walk` silently skips entries with unsafe names and only offers buffers. Add a `strict` option that rejects unsafe names, duplicates and directory entries, and a streaming read. Existing callers are unchanged.
- The set of entries must equal the manifest's files plus the manifest and signature.
- The writer and reader share the same limits (see [archive-format.md](./contracts/archive-format.md)), so the writer fails a run rather than produce an archive that cannot be restored (FR-052).
- `manifest.json` at the top level would break the existing JSON import: `JSONAPIImportTask` treats every top-level `.json` file as a collection and reads `parsed.collection.id`. It must skip a `manifest.json` that has no `collection` property. Checking the content, not only the name, keeps older exports of a collection called "manifest" importable.

## 15. Two steps: prepare, then restore

- **Decision**: `backups.prepare` creates a restore run, checks the archive and stores the counts. `backups.restore` confirms that run by id. A prepared run expires after one hour.
- **Rationale**: FR-055 needs counts before confirmation, and calculating them can take longer than a web request.
- For a destination, preparing reads only the zip directory, manifest, signature and the chosen collection's JSON with ranged requests pinned to the object's ETag. A 40 GB archive is not downloaded for a preview.
- The restore downloads once to a local file, checks everything, and restores from that same file (FR-049). The manifest's hash must equal the one confirmed. For an unverified upload, the hash of the whole file is used. The preview is informative; permissions and matches are evaluated again during the restore.
- An interrupted download resumes with a range request and `If-Match`, before checking starts.
- **Alternatives considered**: Keeping the temporary file between the steps. The two jobs may run on different workers.

## 16. A dedicated restore instead of the import pipeline

- **Decision**: Both restore modes run in a new `BackupRestoreTask`. "Restore as new collection" reuses the import's archive parsing helpers, not `Import`, `ImportTask` and `ImportsProcessor`.
- **Rationale**: The spec expected this mode to extend the import, but the pipeline conflicts with it:
  - `ImportsProcessor` runs `Attachment.update({ documentId: newId }, { where: { documentId: externalId, teamId } })`. When the original page still exists, this **takes its attachments away** and gives them to the copy. FR-053 requires existing content to be unchanged.
  - It keeps the archived URL identifier when it is free. A copy could then take the address that a later in-place restore needs. Restore as new always creates new identifiers.
  - It always maps original authors, against FR-061 for unverified archives from members.
  - It is admin-only, allows one import per workspace at a time, has lower size limits, and reads the archive again for attachments.
- A new collection is moved to trash if its restore fails, so repeating it does not leave a partial copy beside the new one.
- The attachment problem above affects existing JSON imports too. It is outside this feature and should be reported separately.

## 17. In-place restore

- **Decision**: Pages are processed parents first, in batches of 25, each in its own transaction with `NO_KEY_UPDATE` locks. Collections are locked first in id order, then documents, matching `documentMover`.
- For each batch: reload the user, the target and any source collections, repeat the permission checks, apply the pages, rebuild the affected structures and commit.
- **Matching** looks up the id without scopes, including deleted rows and templates, which share the `documents` table:

  | What has the archived id | Result |
  | ------------------------ | ------ |
  | Nothing | Create with the original id |
  | A page in the target collection | Update or bring back |
  | A page elsewhere in the workspace that the restorer may manage | Update and move |
  | A draft, template, or page in a personal or unmanaged collection | Skip |
  | Anything in another workspace | Create with a new id and address |

- **New ids are repeatable**: derived as an HMAC of the target collection and archived id, in UUID v4 form because models validate `IsUUID(4)`. Repeating a restore therefore finds the page it created before (FR-064). References between restored pages are rewritten to the new ids and addresses.
- **An existing page keeps its current URL identifier.** The archived one is used only for created pages. If it is taken, only a new identifier is assigned and the id is kept.
- **History**: Save the current content as a revision if the latest revision differs, apply the archive with `withTrailingNode` and `DocumentHelper.applyToState` under the row lock, then save a revision by the restorer. A page that already matches gets no revision and is counted as unchanged.
- **Comments**: Comment marks whose comment no longer exists on the page are removed.
- **Structure** is a pure, tested function: archived pages take their archived order; other pages keep their parent if it is still there and otherwise go to the root. When a page moves here from another collection, children that are not in the archive stay in their own collection and move up one level.
- **Creating pages**: `Document`'s create hook opens its own transaction and locks the collection, which deadlocks with the batch. Create pages unpublished and then set `publishedAt` without hooks, as `ImportsProcessor` does for an existing destination.
- **The collection's own name, icon and overview are not changed.** The spec describes only pages. **Review**.

## 18. Side effects of restored pages

- **Decision**: Add `source: "backup"` to the event data of restored documents, revisions, attachments and collections.
- `NotificationsProcessor` skips `revisions.create` and `collections.create` events with that source, and `SlackProcessor` skips them too (FR-065). Revision events carry no source today, so `Revision.createFromDocument` gains an event option.
- Each page also emits `documents.update`. That is the event that updates backlinks and, after its delay, external search indexes; `documents.restore` and `documents.create` do not. `documents.restore`, `documents.move` and `documents.create` are emitted as well where they apply, for connected clients.
- **Access (FR-062)**: `DocumentMovedProcessor` rebuilds inherited memberships from the new parent, which can grant access. For this source it is skipped, and the restore itself removes inherited memberships whose source is no longer a parent. It adds none. **Review**: a page restored under an individually shared parent is not shared automatically.
- The public link warning counts pages covered by their own active share, a parent's share that includes child pages, or a share of the target collection.

## 19. Attachments

- **Decision**: An attachment is reused when a row with that id exists in the workspace, whatever page owns it. Otherwise it is uploaded with its original id if that id is free, or a repeatable derived id if another workspace has it.
- **Rationale**: Any signed-in member of a workspace can already open any of its attachments by id; `attachments.redirect` documents this as intended. Reuse therefore gives no new access.
- For the same reason, someone else in the workspace who knows the id of an **uploaded archive** could download it. `attachments.redirect` will require the attachment's `read` ability when it has an expiry, which only temporary import uploads have.
- A new `AttachmentPreset.Backup` uses the workspace import size limit and 24-hour expiry. `WorkspaceImport` cannot be reused because it requires an admin. The existing `CleanupExpiredAttachmentsTask` deletes leftovers.

## 20. Notifications and review

- **Decision**: Two new notification types, `BackupFailed` and `BackupNeedsReview`, each with an email. The templates check the subscription in `beforeSend`. `notifications` gains `backupScheduleId`.
- Review conditions (FR-030) are evaluated by `BackupScheduleReviewTask`, queued hourly by the dispatcher, not by event handlers.
- **Rationale**: Access can be lost through suspension, deletion, demotion, or changes to collection members, groups and group members. A regular check covers all of them, including future ones. The delay is up to about an hour.
- Confirming a review remembers the person and reason, so the same condition does not raise it again. The memory is cleared when the condition ends.

## 21. Audit, metrics and telemetry

- **Decision**: Models use the `*WithCtx` methods so events are recorded. Events contain `changedFields`. The secret is a blob column, which the changeset already omits, so its name is added explicitly. The access key id is marked `@SkipChangeset`. New events are added to `EventHelper.AUDIT_EVENTS` and ignored by the webhook task, whose switch is exhaustive.
- Metrics use the existing StatsD client, with a new `timing` method: `backups.run`, `backups.run_duration`, `backups.archive_size`, `backups.queue_delay`, `backups.restore_duration`, `backups.check_failed`. Tags are limited to outcome, trigger and provider.
- SC-005 needs self-hosted usage. **Review**: `checkUpdates` would send the number of active schedules with its existing anonymous counts.

## 22. Rate limits

- **Decision**: The existing `rateLimiter` applies per user. A small `teamRateLimiter` placed after `auth()` adds the per-workspace limit, using `Redis.ephemeralClient`.
- Limits: check 10 per minute per user and 30 per workspace; run 10 and 30; list 25 and 100; prepare and restore 10 and 30.

## 23. Listing archives

- **Decision**: List objects under the destination prefix, keep keys that look like `<folder>/<timestamp>.zip`, and combine them with `backup_archives` records. The result is sorted newest first and cached in `Redis.ephemeralClient` for 60 seconds, or until a backup to the same folder or destination completes.
- **Rationale**: S3 lists in ascending key order only, so "newest first" needs the full listing. Records alone would show archives that the customer deleted. The scan stops at 100,000 objects and says that the list is incomplete; choosing a schedule scans only its folder.
- The cache holds the raw listing. Filtering by permission runs on every request.
- Records are matched by bucket location and key, not by destination, so they survive a destination being deleted and added again. Archives without a record, for example after Outline's database was restored from an older copy, are shown to admins only (FR-045).

## 24. Testing without a real bucket

- **Decision**: Unit and API tests run against a small in-process S3 server in `server/test/`, which supports the calls listed in section 4, ranges, multipart uploads and injected errors. Loopback is allowed in those tests through `ALLOWED_PRIVATE_IP_ADDRESSES`.
- **Rationale**: Address filtering, error extraction and resumed downloads happen below the SDK, so mocking the SDK would skip them. Real services are covered by the manual matrix in [quickstart.md](./quickstart.md).

## 25. Speed of a restore in place

Measured with `server/commands/backupRestorer.ts` against PostgreSQL 16 on a shared machine, one process, batches of 25 pages. A batch is one transaction, so its duration is also the longest time that its rows are locked.

| Restore | Duration | Per page | Batch, median | Batch, longest | Extra memory |
| ------- | -------- | -------- | ------------- | -------------- | ------------ |
| 1,000 changed titles | 24.5 s | 24.5 ms | 530 ms | 1,193 ms | 76 MB |
| 2,500 changed titles | 49.4 s | 19.7 ms | 467 ms | 832 ms | 263 MB |
| 5,000 changed titles | 149.3 s | 29.9 ms | 679 ms | 1,919 ms | 359 MB |
| 300 deleted pages | 8.1 s | 26.9 ms | 634 ms | 954 ms | 24 MB |

- **Finding**: Saving a title also rewrote the whole structure of the collection, once for each page, so the time per page grew with the collection. 1,000 titles took 36.4 s and 327 MB.
- **Decision**: `Document` accepts the save option `updateStructure: false`. The restorer uses it, and saves the structure once per batch.

## 26. Slow or hostile storage

People who set up backups choose the endpoint, so its answers can come from anyone.

- **Decision**: Answers other than an object are limited to 5 MB for a list and 64 KB for the rest, before the SDK parses them. They must be complete within 2 minutes.
- A part of an upload may take 5 minutes. A download may take 5 minutes plus the time at 128 KB per second, over all attempts. Reading an archive for a preview may take 30 minutes. Listing stops after 500 pages or 2 minutes, so empty pages with a token do not continue forever.
- Unsigned uploads have lower limits than signed archives, as a small zip file can unpack to a very large one.
