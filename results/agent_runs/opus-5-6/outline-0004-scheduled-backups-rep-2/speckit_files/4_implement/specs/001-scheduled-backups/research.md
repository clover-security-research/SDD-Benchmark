# Research: Scheduled Backups

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Each entry resolves an unknown or records a design choice. Statements about the repository were checked against the source. Statements marked *(verify)* concern third-party behaviour that could not be exercised in the planning environment, because dependencies are not installed there; the implementation must cover them with a test.

## A. Structure

### R1. Core feature, not a plugin

- **Decision**: Build in `server/`, `app/` and `shared/`. Business logic goes in `server/commands/backups/` and `server/utils/backups/`.
- **Rationale**: The feature adds core models and touches the collection menu, Overview, team deletion, notifications, worker service and document restore. Plugins can register routes, tasks, processors and settings pages, but not models or those screens.
- **Alternatives considered**: `plugins/backups`, which would split one feature between a plugin and many core edits.

### R2. Separate tables for backup runs, restores and archives

- **Decision**: `backup_runs`, `backup_restores` and `backup_archives` are separate tables, although the spec describes a run as "one backup or restore".
- **Rationale**: Runs and restores have different states, columns and unique constraints. Archives need a ledger that outlives run history: history is kept 90 days, but 365 daily archives span a year. Without a ledger, retention would either forget archives it wrote or have to guess from bucket contents.
- **Alternatives considered**: Extending `FileOperation` (its 15-day expiry, single `collectionId`, deletion hook and per-user policy all conflict); a single run table with a type column.

### R3. Workspace settings in their own table

- **Decision**: `backup_settings`, one optional row per team, with defaults when absent. Not `TeamPreferences`.
- **Rationale**: `presentTeam` sends all recognised preferences to every user, including viewers and guests, which FR-059 forbids.
- **Alternatives considered**: `TeamPreference` with filtering in `presentTeam`, which has no viewer argument and is called in many places.

## B. Storage access

### R4. A dedicated destination client on the existing AWS SDK

- **Decision**: `server/utils/backups/BackupStorageClient.ts` wraps `S3Client` and `Upload`. It exposes only `put`, `head`, `get`, `list` and `delete`. It does not extend `S3Storage`.
- **Rationale**: `S3Storage` reads its bucket, region, ACL and credentials from `env`, and swallows errors (`getFileExists` returns false on any failure). Sharing it risks mixing instance and customer credentials. No new dependency is required.
- **Client settings**:
  - `endpoint`, `region` and `forcePathStyle` are always passed explicitly, so `AWS_ENDPOINT_URL` and similar variables have no effect.
  - `credentials` is always explicit unless the destination is approved for instance credentials (R6). Omitting it would silently activate the SDK's default chain, including the server's own keys and instance profile.
  - `requestChecksumCalculation` and `responseChecksumValidation` are `WHEN_REQUIRED`, because several S3-compatible services reject the newer default checksums *(verify against MinIO)*.
  - Single-object `DeleteObject` only; Google Cloud Storage does not support S3 bulk deletion.
  - `partSize = max(5 MiB, ceil(size / 9000))`. The default 5 MiB part and 10,000-part limit cap uploads near 50 GB, too low for operators who raise the archive limit.
- **Alternatives considered**: `minio` client (new dependency); parameterising `S3Storage`.

### R5. Address filtering on every connection

- **Decision**: Export the agent factory from `server/utils/fetch.ts` and pass its agents to the SDK's Node request handler. Wrap that handler in `SafeRequestHandler`, which:
  - never follows redirects, and reports any 3xx as a failed step;
  - caps response bodies at 1 MiB for everything except a successful `GetObject`, which callers cap themselves;
  - applies a 20 second step timeout to checks, and connection and inactivity timeouts, not a total timeout, to transfers.
- **Allow list**: `ALLOWED_PRIVATE_IP_ADDRESSES` on self-hosted; always the empty list on cloud. `168.63.129.16` (Azure's metadata service, a public address) is added to the deny list. The existing filter already refuses every non-unicast range, which covers private, loopback, link-local, carrier-grade NAT, unique-local and IPv4-mapped IPv6 addresses.
- **Rationale**: The existing agents validate the resolved address inside the connection's own DNS lookup, so rebinding and later DNS changes are covered. The proxy variants validate before connecting; as the source notes, a proxy resolves DNS again, so operators using a proxy also need egress rules.
- **Details**: The agents' default 1000 ms socket timeout is too short for storage calls and must be overridden. On save, the host is resolved and validated without sending a storage request, so a forbidden address is refused at once. The filter's own message contains the resolved address and is replaced by "This address is not permitted".
- **Alternatives considered**: Validating the URL only when saving, which rebinding defeats.

### R6. Keyless destinations

- **Decision**: New variable `BACKUP_INSTANCE_CREDENTIALS_BUCKETS`, a comma-separated list of bucket names, empty by default. Keyless use needs all of: self-hosted, admin actor, `https`, host matching Amazon S3's regional or global endpoints with no user-controlled suffix, and a listed bucket. The rule is checked on save, on check and again whenever a client is built.
- **Rationale**: FR-006. Re-checking on use means that removing a bucket from the list takes effect at once.

### R7. Refusing Outline's own storage

- **Decision**: Compare the normalised host and bucket with `AWS_S3_UPLOAD_BUCKET_URL`, `AWS_S3_ACCELERATE_URL` and `AWS_S3_UPLOAD_BUCKET_NAME`. For Amazon hosts, compare the bucket name alone, because names are global. In addition, Check connection and the first run after a location change write a random token and look for it through the instance's own storage client; finding it proves both point to the same bucket, whatever the host name.
- **Rationale**: Text comparison misses DNS aliases. The probe covers them without needing to know about them. It is skipped when `FILE_STORAGE=local`.

### R8. Connection check

- **Decision**: `backupDestinations.check` runs synchronously in the web process with the existing `timeout` middleware set to 90 seconds. It stops at the first failed step and returns all four step results. A `MutexLock` on the location serialises concurrent checks.
- **Probe file**: `outline-check.txt` holds a fixed first line and a random token. If the file exists, up to 1 KiB is read first; without the fixed line, the write step fails and the file is left alone.
- **Rationale**: Passing an unsaved secret to a worker would put it in Redis in plain text and in the worker's log line, which prints task props.
- **Alternatives considered**: A background task with polling, rejected for that reason.

### R9. Error text

- **Decision**: One function, `presentStorageError`, produces `{ status, code, message }`. The code and message are used only when the SDK parsed a storage error document (a `Code` matching `^[A-Za-z0-9.]{1,64}$`). The message is stripped of control characters and cut to 300 characters. Anything else gives the status and a general sentence. Raw errors, which can carry the response body or request headers, are never logged; a clean `Error` is thrown instead, without `cause`.
- **Rationale**: FR-005 and FR-008. All callers (API, history, notifications, logs) use this one path.

## C. Scheduling and runs

### R10. A one-minute tick in the worker service

- **Decision**: `server/services/worker.ts` starts an unref'd 60 second interval that queues `BackupTickTask` with job id `backup-tick:<minute>`.
- **Rationale**: SC-004 needs starts within 10 minutes. `CronTask` offers only hourly and daily intervals. The `cron` service is not in the default `SERVICES` list, and the HTTP alternative depends on how each operator configured it. Every installation runs a worker. Duplicate ticks are harmless because claims are made in the database (R11).
- **Alternatives considered**: `TaskInterval.Minute`, which requires every operator to change their configuration; Bull repeatable jobs, whose state in Redis can drift from the schedule in PostgreSQL.

### R11. Claiming due schedules

- **Decision**: The tick selects due schedules with `FOR UPDATE SKIP LOCKED`. In the same transaction it inserts a `queued` run and sets `nextRunAt` to the first slot after now. The job is queued from `afterCommit`.
- **Consequences**:
  - Downtime produces one run, not one per missed slot.
  - A partial unique index on `(scheduleId)` for active states guarantees one run at a time. If a run is active when the next slot arrives, that slot is dropped and counted in a metric.
  - If queueing fails, the tick re-queues `queued` runs older than two minutes with the same job id.
  - Paused schedules advance too, and record a `skipped` run.

### R12. Interrupted runs

- **Decision**: Workers update `heartbeatAt` every 30 seconds. The tick fails runs and restores whose heartbeat is older than 5 minutes. A job starts only if it changes the row from `queued` to `running`, and re-checks `state = 'running'` before uploading and when finishing.
- **Rationale**: Bull may re-deliver a stalled job, and a worker thought dead may still be running. The conditional updates stop either from completing a run already marked Failed. Jobs use `attempts: 1`.

### R13. Separate queue for backups and restores

- **Decision**: Add a `backups` queue with `WORKER_CONCURRENCY_BACKUPS`, default 2 per worker. `BaseTask` gains a protected queue accessor that defaults to `taskQueue()`, and the worker's task handler is shared by both queues.
- **Rationale**: Runs can last many minutes and each uses a temporary file up to the archive limit. On the shared queue, ten nightly backups would occupy every task slot, delaying email and notifications, and could need 200 GB of disk.

### R14. Time zones

- **Decision**: A pure helper, `shared/utils/backupSchedule.ts`, computes the next slot using `Intl.DateTimeFormat`. A local time that does not exist moves forward by the gap; a local time that occurs twice uses the first. Hourly schedules run at the start of each UTC hour. Changing the workspace time zone recomputes `nextRunAt` for daily and weekly schedules in the same transaction.
- **Rationale**: No time-zone library is installed and one function does not justify adding one.

### R15. Build locally, then upload

- **Decision**: Build with `ZipHelper.toTmpFile`, then re-check the run, then upload from the file.
- **Rationale**: It reuses tested code, gives the exact size before upload, and leaves a clear point to stop before any content leaves the server. The re-check covers: feature disabled, schedule deleted, plan, hold state and changed destination location. Multipart uploads become visible only on completion, so a partial file is never listed.
- **Cost**: Temporary disk space of up to the archive limit for each concurrent run. This is documented in [configuration.md](./contracts/configuration.md).
- **Alternatives considered**: Streaming directly to storage, which saves disk but sends content before the final checks.

### R16. Archive size

- **Decision**: `BACKUP_MAX_ARCHIVE_SIZE`, default 20 GiB, counts uncompressed bytes added to the archive. A quick check sums known attachment sizes first; a counter enforces the limit while writing. `MAXIMUM_EXPORT_SIZE` does not apply.
- **Restore**: The manifest records the total. For an archive with a valid signature, the restore limit is the greater of the setting and the signed total, so lowering the setting never makes old archives unusable.

### R17. Retention

- **Decision**: After success, select ledger rows for the same schedule, destination and current location, keep the newest N, and delete the rest one at a time. Before each deletion, `head` the object and compare ETag and size with the ledger; on a mismatch leave it and record a note. Bucket listings are never used to choose what to delete.
- **Rationale**: FR-026 and the shared-bucket edge case. A changed prefix or destination alters the location hash, which removes older archives from retention as the spec requires. A retention error does not fail the backup.

### R18. Object names

- **Decision**: `<prefix>/<folder>/2026-12-25T02-00-04Z.zip`, using the actual start time in UTC. If the key exists, the time moves forward one second at a time, up to 60 times, before the manifest is signed. An existing object is never overwritten.

## D. Folders and permissions

### R19. One path segment per schedule

- **Decision**: A folder is one segment matching `^[a-z0-9][a-z0-9._-]{0,99}$`, without `..`. It defaults to the slugified name; a default that is taken gets a numeric suffix, while an explicit one is refused. A unique index on `(destinationId, folder)` includes deleted schedules. A second check under a workspace advisory lock compares full normalised paths across the workspace's destinations that share an endpoint and bucket, refusing equal or nested paths.
- **Rationale**: Single segments cannot nest within a destination. Including deleted schedules keeps "former schedule" folders recognisable (FR-050). Overlap with another workspace is not reported, since that would disclose it; R17 keeps it harmless.

### R20. Access evaluation

- **Decision**: `BackupAccess.load(user)` loads the settings, availability (R23), role and managed collection ids once per request. It is attached to `BackupSettings`, and cancan policies in `server/policies/backup.ts` read it. A new Collection ability `backup` requires: not viewer or guest, active, not personal, and admin or Manage.
- **Rationale**: Policies are synchronous and already expect preloaded memberships. The existing `update` and `export` abilities cannot be reused because both can be true for a viewer who holds Manage.

### R21. Held destinations

- **Decision**: A destination stores who last set its location and whether an admin confirmed it. Each schedule stores `setterManagedCollectionIds`: the collections that person managed when the collections began to be sent there. It is recomputed when the location, destination or collection list changes. Location changes by an admin count as confirmation; those by a non-admin remove it.
- **Evaluation**: `isHeld` is true when the destination is unconfirmed and the setter is gone, suspended, or no longer manages any one of the stored collections still being sent. It is evaluated at the start of each run and again before upload. A processor also evaluates it on user suspension, deletion, demotion, and collection or group membership removal, so admins hear before the next run.
- **Not triggers**: Switching off Collection managers can set up backups, because the spec says schedules continue.
- **Location** means endpoint, region, bucket, prefix and path style. New keys at the same location do not remove confirmation.

### R22. Run history redaction

- **Decision**: Omitted or failed collections are stored in `notes` as codes and ids, never as names. The presenter adds names only for collections the viewer can read, and otherwise a count.
- **Rationale**: FR-022. A stored sentence such as "Skipped 'Layoffs 2027'" would leak through history.

### R23. Availability and plans

- **Decision**:
  - Self-hosted: available when `SCHEDULED_BACKUPS_ENABLED` is true (default), with every frequency.
  - Cloud: requires `TeamFlag.ScheduledBackups` during beta, or `PlanFeature.ScheduledBackups`. Hourly also requires `PlanFeature.HourlyBackups`.
- **Plan table**: `PlanHelper.features` gives Business and Enterprise every feature through `Object.values(PlanFeature)`. Business must therefore exclude `HourlyBackups` explicitly, and both plans exclude `ScheduledBackups` until general availability, when that exclusion is removed. No existing entitlement changes.
- **Self-hosted note**: `Team.plan` returns Community in this repository, so the entitlement check must be skipped on self-hosted for these two new features only.
- **Downgrade**: The tick pauses schedules the plan no longer covers with reason `plan`.

## E. Archive format

### R24. Share the JSON writer with export

- **Decision**: Extract the collection writer from `ExportJSONTask` into `server/utils/backups/JSONArchiveWriter.ts`, used by both. Options control emails, checksums and size limits. Backups use the collection's stored `documentStructure`, so content does not depend on a user.
- **Fixes needed for backups**: The current writer adds an attachment once per referencing page, producing duplicate zip entries; the shared writer adds each once. It also reserves the names `metadata` and `backup` for collection files.
- **Known limit**: One collection's JSON is still built in memory, as in today's export. Reads are capped at 512 MiB per JSON entry; the writer fails with a clear message above the same cap.

### R25. Manifest location, signature and checksums

- **Decision**: `backup/manifest.json` and `backup/manifest.sig`. The existing importer treats every top-level `.json` file except `metadata.json` as a collection, and ignores folders, so archives stay importable through Settings → Import.
- **Checksums**: A hash transform wraps each entry stream. The manifest and signature are added last as lazy entries, produced once earlier entries are written *(verify that yazl opens lazy entries strictly in order)*.
- **Key**: HMAC-SHA256 over the exact manifest bytes, with a key from HKDF-SHA256 of `SECRET_KEY`, salted with the team id and labelled `outline-backup-manifest-v1`. Compared with `crypto.timingSafeEqual`.
- **Alternatives considered**: Stored per-workspace keys (another secret that a database loss would destroy); asymmetric signatures (no third party verifies archives in this release).

## F. Restore

### R26. A dedicated restore engine

- **Decision**: One engine, `server/commands/backups/backupRestorer.ts`, for both modes. Reuse `rewriteAttachmentReferences` after moving it out of `JSONAPIImportTask`.
- **Rationale**: The import pipeline is admin-only, matches authors by email or id even for untrusted files, keeps page addresses when they are free, and buffers attachments. Keeping addresses would let an inspection copy take a deleted page's address and block a later in-place restore. A new collection therefore always gets new page ids and addresses.

### R27. Two steps: prepare, then start

- **Decision**: `backupRestores.create` accepts an archive or an upload. If the ledger already knows the archive's collections, the restore is `ready` at once; otherwise a task downloads the file and reads the origin, time and collections. `backupRestores.start` then takes the collection, mode, target and confirmations.
- **Verification**: The start task downloads one local copy, verifies that copy in full, and restores from the same file. Findings from the prepare step are for display only. If verification contradicts them, for example an archive shown as verified proves unverified, the restore stops.

### R28. Strict archive reading

- **Decision**: Extend `ZipHelper.walk` with `strict` (fail on invalid or duplicate names, rather than skipping them) and `readStream(maxSize)`. Limits on entry count, entry size and total apply to bytes actually read. Pass one hashes every entry and compares it with the manifest; pass two reads content.
- **Limits**: 200,000 entries; attachments up to the archive limit; JSON up to 512 MiB; for uploads, the workspace import size applies to the file itself.

### R29. In-place writes

- **Decision**: Process pages parents first in batches of 25, each in one transaction. A batch locks the target collection, then its pages in id order (`NO_KEY_UPDATE`), re-checks permission, writes pages and saves the merged structure. A last transaction applies final sibling order.
- **Rationale**: After any batch the tree is valid, so an interruption cannot leave a page outside it. One transaction for thousands of pages would hold the collection lock for minutes.
- **Repeatability**: A page whose content, title, icon, colour and position already match is counted as unchanged and not written, so repeating a restore adds no revisions.
- **New rows**: Create pages with `publishedAt: null`, then set it without hooks. `Document`'s after-create hook opens its own transaction and would deadlock on the locked collection; `ImportsProcessor` documents and uses the same approach.

### R30. Revisions and open editors

- **Decision**: Before overwriting, save a revision of the current page if it differs from the latest one, since edits may not have been captured yet. After writing, save a revision by the person restoring. Both happen in the batch transaction. Use `withTrailingNode` and `DocumentHelper.applyToState` with state read under the lock.
- **Open editors**: The existing update hook notifies the collaboration server when `state` changes.
- **Recreated pages**: Browsers may still hold editor state for a permanently deleted page in IndexedDB under the same document name; merging it would duplicate content. The archive records each page's `stateGeneration`, and recreated pages start at that value plus 10 so old state is not matched. The increment is small because the client loops over earlier generations to clear them.

### R31. Events from a restore

- **Decision**: Changed and brought-back pages emit `documents.restore`; new pages emit `documents.create`. Add both to `SearchIndexProcessor`, and add `documents.restore` handling wherever `documents.update` maintains derived data such as backlinks. A `backupRestoreId` in event data suppresses subscriber and mention notifications.
- **Rationale**: `documents.update` and `documents.publish` would email subscribers for every page. The search processor currently ignores both events, which matters only for external search providers, as PostgreSQL uses triggers.

### R32. Nothing becomes public

- **Decision**: For pages that were not public immediately before the restore:
  - A page brought back from the trash has its own published share links unpublished.
  - A page whose archived parent is covered by a share that includes sub-pages is placed under the closest ancestor that is not covered.
  - If the target collection itself has a published share, an in-place restore that would add any page is refused with an explanation; the person can stop sharing or restore as a new collection.
- **Rationale**: FR-054 says a restore must not publish anything that was not already public. The summary reports pages placed elsewhere and links unpublished.
- **Alternatives considered**: Warning only, which does not meet the requirement.

### R33. Id conflicts

- **Decision**: Look up ids across the instance but select only `id`, `teamId`, `collectionId` and state columns, and use other workspaces' rows only as "taken". Pages with a taken id or address get a new id and address, and links and mentions within the restored set are rewritten. Inserts use a savepoint, so a race is handled the same way. The same rule applies to attachments.
- **Same workspace, address held by a different page**: Keep the id if free and issue a new address.
- **Id held by a template**: Treated as taken.

### R34. Attachments

- **Decision**: Reuse when the row is in this workspace and its file exists in storage. Otherwise stream the entry from the zip into `FileStorage.store`, keeping the id if unused. Rows from the uploads area for restore files are never reused. An empty entry for an attachment with a recorded size above zero is counted as missing, because the exporter writes one when a file is absent.
- **Detail**: `FileStorage.getFileExists` returns false on any error; a false negative costs only a duplicate upload.

### R35. Uploaded restore files

- **Decision**: New `AttachmentPreset.BackupRestore`, stored under a new private `restores/` key prefix (a new `Buckets.restores` value, because `ValidateKey` accepts only listed buckets), with a 24 hour expiry and the workspace import size limit.
- **Rationale**: Any workspace member can open a private attachment through `attachments.redirect` if they know its id, which would break FR-041. For this prefix, `attachments.redirect` and `files.get` refuse everyone, and the attachment policy allows only the uploader, not admins.

### R36. Who can reach Restore from backup

- **Decision**: The collection menu item appears for non-viewers who manage the collection or can create collections. Someone who cannot set up backups sees only the upload option. Settings → Backups requires being able to set up backups.
- **Rationale**: This reconciles three statements: refusing Backups when delegation is off, the permission table allowing uploads to anyone who can create collections, and FR-038's two entry points.

### R37. Listing archives

- **Decision**: List each known schedule folder first and join it with the ledger, then list the rest of the prefix up to 10,000 objects for unattributed archives (admins and the eligible person who added the destination only). Sort newest first, cache for 60 seconds in `Redis.ephemeralClient` per destination, filter per viewer after reading the cache, then page. A `truncated` flag tells the UI when the cap was reached.
- **Rationale**: S3 lists by key, not by date. Known folders stay complete even in a bucket shared with millions of other files.

## G. Surfaces and operations

### R38. Last backed up

- **Decision**: A separate `collections.backup_status` endpoint, reading the latest ledger row containing the collection if a schedule covers it. A `collections.backup_status` websocket message goes to `collection-<id>` rooms after each success.
- **Rationale**: `presentCollection` is shared with public shares and exports; leaving it alone avoids disclosure there. Runs and restores are polled every 3 seconds while active, so their details need no websocket authorisation.

### R39. Notifications

- **Decision**: New event types `emails.backup_failed` and `emails.backup_held`, enabled by default and shown in notification settings. `Notification.data` stores the schedule or destination id. Email templates reload the recipient in `beforeSend` and re-check subscription, active status and access. Failure notices are sent when `consecutiveFailures` becomes exactly 3; hold notices when `heldAt` is first set.

### R40. Audit and webhooks

- **Decision**: Models use `...WithCtx` methods. Secret and access key columns carry `@SkipChangeset`; the event's `data` holds `secretChanged: true`. New names are added to `EventHelper.AUDIT_EVENTS`. `DeliverWebhookTask` ignores backup events, since webhooks were not requested and would widen disclosure.

### R41. Metrics and telemetry

- **Decision**: Add a `histogram` method to `Metrics`. Emit `backups.run.finished` (outcome), `backups.run.duration`, `backups.archive.size`, `backups.restore.duration`, `backups.schedule.delay` and `backups.check.failed` (provider, step). Add `backupScheduleCount` to the anonymous `checkUpdates` payload for SC-010.

## Decisions to confirm in review

These go beyond the letter of the spec or affect operators:

1. R32: in-place restores into a publicly shared collection are refused if they would add pages.
2. R13 and R15: each concurrent run needs temporary disk space up to the archive limit.
3. R30: recreated pages skip 10 editor generations. A page rewritten more often than that between backup and deletion could still match stale browser state.
4. R36: uploads remain available to people who can create collections even when delegation is off.
