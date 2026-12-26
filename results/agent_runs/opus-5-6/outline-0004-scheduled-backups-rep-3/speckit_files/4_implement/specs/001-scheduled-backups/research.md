# Research: Scheduled Backups

Phase 0 output for [plan.md](./plan.md). Every open point in the Technical Context is resolved here. File references are to code that exists today unless marked **new**.

## Findings that constrain the design

These come from reading the repository and are easy to miss.

| # | Finding | Consequence |
|---|---|---|
| F1 | The default `SERVICES` is `collaboration,websockets,worker,web`. The `cron` service is **not** on by default, and `TaskInterval` only has daily and hourly. | The existing cron cannot meet FR-026 (R1). |
| F2 | `REQUEST_TIMEOUT` defaults to 10 s, but Check connection allows 20 s for each of 4 steps. | The check must be a background job with polling (R6). |
| F3 | `validateIPAddress` applies the allowlist **before** every other rule, so an operator entry such as `169.254.0.0/16` permits link-local addresses. | A never-allow list must run first (R4). |
| F4 | `ExportJSONTask` adds an attachment once per page that references it, so shared attachments become duplicate zip entries. | Our own archives would fail the FR-051 duplicate check. Backups must write each attachment once (R8). |
| F5 | `ZipHelper.walk` skips entries with invalid names, and `toFileTree` drops dotfiles. | Verification needs a strict mode, or an added file could go unnoticed (R9). |
| F6 | Soft-deleting a page destroys its pins (`Document.deletePins`, `Collection.deleteDocuments`) but not its stars. | User Story 3 needs pins to come back, so they are rebuilt from audit events (R13). |
| F7 | The import pipeline is admin-only, allows one import per workspace, copies the zip through `FileStorage`, applies import size limits and resolves authors by email. | It conflicts with FR-039, FR-043, FR-054 and FR-055, so restore gets its own pipeline (R11). |
| F8 | `Notification`'s `withActor` scope is an inner join, so `EmailsProcessor` silently sends nothing when `actorId` is null. | Backup notifications set the recipient as actor, as `ExportTask` does. |
| F9 | Model changesets are written to `events.changes`. | Key columns need `@SkipChangeset` (R5). |
| F10 | `PlanHelper.features` gives Business `Object.values(PlanFeature)`. | A new Enterprise-only feature must be excluded from Business explicitly. |
| F11 | `documents.restore` is not in `SearchIndexProcessor.applicableEvents`. | Undeleted pages would be missing from external search providers. The event is added (R12). |
| F12 | `.specify/memory/constitution.md` is the unfilled template. | `AGENTS.md` is used for the plan's gates. |

## R1. Triggering schedules

**Decision**: Each `worker` process starts a one-minute timer that enqueues `EnqueueDueBackupsTask` with a fixed job id. The task claims rows from `backup_schedules` where `nextRunAt <= now()` using `FOR UPDATE SKIP LOCKED`, inserts a `backup_runs` row and advances `nextRunAt` in the same transaction, then schedules `BackupTask` with `afterCommit`.

**Rationale**: At least one worker is always required (`docs/SERVICES.md`), so this works on every install (F1). Postgres is the source of truth, so a flushed Redis loses nothing and duplicate ticks are harmless. Computing `nextRunAt` from *now* means an overdue schedule runs once.

**Alternatives considered**: A new `TaskInterval.Minute` (needs `cron` or an external caller, which many self-hosted installs lack). Bull repeatable jobs (state lives only in Redis, and edits need delete-and-recreate).

## R2. One run at a time, and interrupted runs

**Decision**: Two partial unique indexes: one active backup per `scheduleId`, one active in-place restore per `targetCollectionId`. An active run holds a `leaseToken` and updates `heartbeatAt` every 30 s. Every state write is conditional on the token. The minute task treats a run with no heartbeat for 10 minutes as interrupted: backups become Failed ("interrupted"), restores are re-queued up to 3 attempts and then failed.

A `backup_archives` row is inserted as `pending` before upload and becomes `stored` after it. Multipart uploads are atomic and `leavePartsOnError` is false. A pending archive of an interrupted run is deleted best-effort and is never listed or restorable.

**Rationale**: A database constraint cannot expire part-way through a 20 GB upload, unlike a Redis lock. The token stops a stalled worker from writing after its run was taken over.

**Alternatives considered**: `MutexLock` alone (leaves no state to show or recover).

## R3. Queue

**Decision**: A dedicated Bull queue, `backups`, created in `server/queues/index.ts` and processed by the worker service with `WORKER_CONCURRENCY_BACKUPS` (default 2). `BaseTask` gets an overridable `queue` getter that defaults to `taskQueue()`.

**Rationale**: `taskQueue` has 10 slots shared by email and notifications. A burst of nightly backups would block them, and they would delay backups past 10 minutes. Backup jobs use `attempts: 1` because R2 owns recovery.

**Alternatives considered**: The shared queue with low priority (priority does not free occupied slots).

## R4. Connecting to customer storage safely (FR-003 to FR-005)

**Decision**: Use the installed `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` in a **new** `server/storage/backups/BackupStorageClient.ts`, always with a custom request handler from `@smithy/node-http-handler`.

- **Direct connections** use the vendored filtering agents, whose lookup hook validates the resolved address used by that socket. This covers DNS rebinding.
- **Through a proxy**, Outline resolves the host, validates every address, then asks the proxy to connect to that **IP**, with the original host as TLS server name and `Host` header. The existing `fetch.ts` agents pass the hostname, so the proxy resolves it again, which FR-004 does not permit.
- **Never-allow list**, checked before the allowlist: `169.254.0.0/16`, `fe80::/10`, `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`. IPv4-mapped IPv6 addresses are converted to IPv4 first. This is a new option on `validateIPAddress`, so other callers do not change.
- **Allowlist**: `ALLOWED_PRIVATE_IP_ADDRESSES` when self-hosted, always empty on cloud.
- **Redirects** are not followed. A 3xx is reported as a storage error that names the region when the service supplies one.
- **Protocol**: cloud accepts only `https`. Certificates are always verified. Private CAs use `NODE_EXTRA_CA_CERTS`.
- **SDK defaults**: `requestChecksumCalculation` and `responseChecksumValidation` are `WHEN_REQUIRED`, because newer default checksums are rejected by some compatible services. Region is always passed explicitly. Objects are deleted one at a time, as Google Cloud Storage does not support S3 bulk delete.

**Limit**: a proxy that filters by hostname will see an IP address. Operators must allow the storage address there. This is noted in `.env.sample`.

**Alternatives considered**: Validating the endpoint only on save (fails on rebinding). Hand-written SigV4 over `fetch.ts` (reimplements multipart upload and signing).

## R5. Credentials (FR-008, FR-009, FR-011 to FR-013)

**Decision**:

- `secretAccessKey` is a `BLOB` with the existing `@Encrypted` decorator and `@SkipChangeset`. `accessKeyId` also has `@SkipChangeset`. Audit events carry `data.changedFields` (names only).
- The SDK client always receives explicit credentials. When keys are missing the factory **throws** before a client is built, so the SDK's default credential chain is unreachable. The one exception calls the default provider explicitly, and only if `BACKUP_ALLOW_SERVER_CREDENTIALS` is true, the instance is self-hosted, the destination is flagged `useServerCredentials`, and the endpoint host is an Amazon S3 host.
- Setting that flag, or editing a destination that has it, requires an admin.
- One function, `BackupDestination.mergeSettings`, applies the re-entry rule for both saves and checks, so they cannot diverge.

**Alternatives considered**: An empty key column implying server identity (one bug away from the fallback FR-009 forbids).

## R6. Check connection

**Decision**: `backupChecks.create` returns an id, and `backupChecks.info` returns the result per step. The settings, encrypted with the existing `encrypt` helper, and the results live in Redis for 10 minutes. The task takes the settings with `GETDEL`; its queue payload has only the id. Steps are write, list, read, delete, each with a 20 s abort signal. If write fails the rest are skipped. If write succeeds, delete is always attempted. When the file cannot be deleted, the result says that `outline-check.txt` remains.

**Rationale**: F2. Redis keeps unsaved secrets out of Postgres, and they expire.

**Alternatives considered**: A synchronous call (exceeds the request timeout and common load balancer limits). A database table (persists unsaved secrets).

## R7. Storage errors (FR-007) and Outline's own bucket (FR-010)

**Decision**: The request handler buffers at most 64 KB of a non-2xx body. If it parses as an S3 `<Error>` with a `Code`, a `BackupStorageError` carries the status, code and message, with control characters removed and a 500-character limit. Otherwise it carries only the status and content type. Raw SDK errors are never logged, stored or attached as `cause`. Successful non-object responses are capped at 10 MB.

Outline's own bucket is refused in two ways: comparing the normalized endpoint and bucket with `AWS_S3_UPLOAD_BUCKET_URL`, `AWS_S3_ACCELERATE_URL` and `AWS_S3_UPLOAD_BUCKET_NAME` on save; and, since a host can have aliases, asking `FileStorage` during the check and before a destination's first run whether it can see the file just written.

## R8. Producing the archive (FR-027, FR-033 to FR-039)

**Decision**: Extract the serialization in `ExportJSONTask` into a **new** `server/models/helpers/JSONExportHelper.ts`, used by both the manual export and `BackupTask`. Backup options: no user, no emails, each attachment written once per archive (F4), and an `onEntry` hook for hashing. `metadata.json` keeps `exportVersion: 1`; `createdByEmail` is null, and `createdById` is the schedule's creator id, or a nil UUID when there is none.

- Collections are loaded by ids and `teamId`, with `ownerId: null`, and `archivedAt: null` for whole-workspace scope. A selected collection that is archived is still backed up, since it still exists.
- Entry streams pass through SHA-256. `manifest.json` and `manifest.sig` are added last with lazy streams, which yazl opens only after earlier entries finish.
- `ZipHelper.toTmpFile` gets optional `maxSize` and `signal`. Exceeding the cap aborts before anything is uploaded. Limits on entry count and expanded size are enforced here too, so that restore limits accept everything a backup can create (FR-054).
- Free disk space is checked first, and temporary files are removed in `finally`.

**Rationale**: The output stays the format Outline ships, and is not tied to a user. Changing duplicate handling in the shared helper also makes manual exports smaller without affecting import.

**Alternatives considered**: Running the export as a synthetic admin (borrows a person's access, and creates `FileOperation` rows and files in Outline's storage).

## R9. Signature and verification (FR-036, FR-051 to FR-053)

**Decision**: The signing key is HKDF-SHA256 of `SECRET_KEY`, with the workspace id as salt and `outline:backup-signing:v1` as info. The HMAC covers the exact bytes of `manifest.json`. Format: [contracts/archive-format.md](./contracts/archive-format.md).

Verification runs on the downloaded temporary file, and the restore reads that same file. It is done in this order, before parsing page content: strict walk (invalid names, directories, duplicates and unlisted entries are fatal); signature; workspace; then the database record (path, archive id, schedule, run time), or, with no record, the schedule folder and the filename timestamp; then every hash. Any failure returns the single message from the spec.

An archive is treated as Outline's own when a record matches its bucket and path, or it is inside any current or recorded schedule folder. Then a missing manifest or signature is a mismatch. An uploaded file with a manifest is verified; without one it is "Created outside Scheduled Backups".

**Alternatives considered**: Signing with `SECRET_KEY` directly (key reuse with encryption). Verifying in the bucket and downloading again (the file could change in between).

## R10. Authorization

**Decision**: Rules live in **new** policies `backupDestination.ts`, `backupSchedule.ts`, `backupRun.ts` and additions to `team.ts`. "Manages a collection" is one new ability, `manageBackups` on `Collection`: same workspace, not personal, and admin or Manage membership. It also works for deleted collections loaded with `paranoid: false`, which FR-046 needs. List queries filter by managed ids in SQL. Lookups always include `teamId`, and a failed `read` returns the same 404 as a missing row.

Non-admins see schedules that contain at least one collection they manage. Whole-workspace schedules are visible to admins only.

**Holding after departure (FR-017)**: Each destination has a `responsibleUserId`: who added it, or who last changed its endpoint, bucket or keys. Each schedule-collection row stores `responsibleManaged`: whether that person managed the collection when it was added or last confirmed. A schedule is held if the responsible person is not an admin and is deleted, suspended or can no longer set up backups, or no longer manages a collection where `responsibleManaged` is true. Confirming records `confirmedById` on the schedule, who becomes the responsible person for it.

This is evaluated twice: immediately by `BackupAccessProcessor`, for notifications, and again by every run, which is authoritative.

**Alternatives considered**: Only reacting to events (a lost event would leak private content). Holding whenever the adder does not manage all collections (would block admins using a colleague's destination, which FR-014 allows).

## R11. Restore pipeline

**Decision**: One `BackupRestoreTask`, separate from `imports` (F7), reusing `rewriteAttachmentReferences`, `ZipHelper` and `attachmentCreator`-style writes. Phases:

1. **Acquire and verify**: re-check permissions; download or fetch the upload to a temporary file; verify; validate the collection JSON with Zod and the ProseMirror schema.
2. **Plan**: in one transaction insert a `backup_restore_items` row per page with its decided action, target id and URL id. All ids are then known, so links can be rewritten before pages exist.
3. **Attachments**: reuse or upload (R14).
4. **Pages**: parents first, one transaction per page, which also marks the item done. A retry skips done items, so nothing is duplicated.
5. **Structure**: rebuild the document tree once (R12), then finish. This also runs if the restore fails part-way, so written pages are never unreachable.

**Rationale**: Thousands of pages in one transaction would hold the collection lock for minutes. FR-051 requires that nothing is written on a *verification* failure, which phase 1 guarantees.

Uploads and archives without a record need their contents listed before the user chooses. `backupInspections.create` does this as a job with polling, as in R6. Recorded archives use the database record instead.

## R12. In-place page rules (FR-046 to FR-049, FR-058)

**Decision**: For each archived page, look up the id with `Document.unscoped()` and `paranoid: false`, then decide:

| Current state of the id | Action |
|---|---|
| Not found | Create with original id |
| Belongs to another workspace | Create with a new id |
| In a personal collection, a draft, or in no collection | Skip |
| In a collection the restorer does not manage | Skip |
| In the target or another managed collection, deleted | Bring back, then update |
| In the target or another managed collection, active or archived | Update (archived becomes active) |

- The current location is checked again inside the page's transaction, under a row lock.
- **Update**: save a revision of the current version if the latest revision differs, then set content using `withTrailingNode` and `DocumentHelper.applyToState` with state read under the lock, as `AGENTS.md` requires. The existing hooks update revisions, collaborators and search. Characters typed at the same moment merge as later edits.
- **URL**: a page that still exists keeps its URL. A created page gets the archived one unless in use, else a new one.
- **Other managed collection**: the page is moved with `documentMover`. Its children that are not in the archive first move to its nearest remaining ancestor in *that* collection, so newer content is not exposed to a different audience.
- **Position**: parents come before children, so no temporary cycle trips `checkParentDocument`. If a parent was skipped, the nearest restored ancestor is used. The tree is built from `parentDocumentId`, with archived siblings in archive order and newer pages after them in their current order.
- `documents.restore` is added to `SearchIndexProcessor` (F11).

**Alternatives considered**: `Document.restoreTo` for each page (rewrites the whole structure per page, and falls back to the collection root).

## R13. Pins

**Decision**: When a deleted page is brought back, recreate the pins removed with it, using `pins.delete` audit events for that page at or after its `deletedAt` (with a few seconds of tolerance), limited to the home screen or the target collection. A pin that would exceed the limit is left out and noted in the summary. Events are kept for 365 days.

**Rationale**: F6. User Story 3 and SC-003 require pins to work. Changing deletion to keep pins would affect unrelated features.

## R14. Attachments (FR-050)

**Decision**: In place: reuse an attachment when a row with that id exists in the workspace and `FileStorage.getFileExists` confirms the file. Its row is not changed. Otherwise stream the entry from the zip to storage under a new id and rewrite references. As a new collection: always upload copies, so that deleting one collection cannot break the other. The entry's existence, size against its declared size, and content type are checked. `ZipEntryHandle` gets a streaming read so that large files are not held in memory. An attachment absent from the archive, or empty where the original was not, is counted in the summary and does not fail the restore.

## R15. Time zones

**Decision**: Add `@date-fns/tz` (already in `yarn.lock` transitively; companion to the installed `date-fns` v4). `BackupScheduleHelper.getNextRunAt` is a pure function. Hourly runs are on the UTC hour. For a skipped local time, use the first valid time after it. For a repeated time, use the first occurrence, and always advance by calendar day, so there is one run per day. Changing the workspace time zone recomputes `nextRunAt` in the same transaction.

**Alternatives considered**: Manual `Intl` offset arithmetic (error-prone at transitions). A cron library (more general than three frequencies need).

## R16. Settings, plans and operator controls

**Decision**: Three `TeamPreference` values: `backups` (default false), `backupsByManagers` (default true), `backupTimezone` (default `UTC`). They use the existing `teams.update` permissions and audit trail.

Plans: `PlanFeature.ScheduledBackups` (Business, Enterprise) and `PlanFeature.HourlyBackups` (Enterprise only, F10). On cloud before general availability, `TeamFlag.BackupsBeta` is required instead; the `BACKUPS_BETA` variable (default true on cloud) switches between them. Self-hosted ignores both. Each run checks access again; loss of the plan pauses the schedule with reason `plan` and notifies admins once.

New environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `BACKUPS_ENABLED` | `true` | Operator switch |
| `BACKUPS_BETA` | `true` on cloud, else ignored | Beta gate |
| `BACKUP_MAX_ARCHIVE_SIZE` | 20 GB | FR-033 |
| `BACKUP_ALLOW_SERVER_CREDENTIALS` | `false` | FR-008 |
| `WORKER_CONCURRENCY_BACKUPS` | `2` | R3 |

Operator documentation goes in `.env.sample` and the existing `docs/SERVICES.md`, as `AGENTS.md` forbids new Markdown files.

## R17. Uploaded archives

**Decision**: A new `AttachmentPreset.BackupRestore` with a limit of `BACKUP_MAX_ARCHIVE_SIZE`, a 24-hour expiry (the hourly cleanup exists) and its own ability check in `attachments.create`. Attachments do not store their preset, so a restore accepts one that the same person uploaded, that has an unexpired `expiresAt` and no `documentId`. It is deleted at the end.

**Limit**: a single S3 upload request is limited to 5 GB by S3. Larger archives should be placed in the destination bucket and restored from there. The dialog says so.

## R18. Last backed up (FR-067)

**Decision**: A nullable `collections.lastBackedUpAt`, set in bulk without hooks when a run completes, returned by `presentCollection` for non-public requests only, and omitted from exports.

**Alternatives considered**: Deriving it from archive records (adds a query to every collection load, and is lost when retention removes the record).

## R19. Destination identity

**Decision**: Store `bucketKey`, a hash of the normalized endpoint host, port, path and bucket (for Amazon S3 only the partition and bucket, as every endpoint and port leads to the same one), on destinations and archive records. Archives are matched by workspace, `bucketKey` and path, not by destination id.

**Rationale**: Records then survive deleting and re-adding a destination (FR-038). After a destination is repointed, retention finds no matching records and deletes nothing in the new bucket (FR-028). Folder overlap (FR-029) uses the same key, checked under an advisory lock. The schedule's folder is fixed when created, so renaming does not move it.

## R20. Notifications and telemetry

**Decision**: Two new `NotificationEventType` values, `backups.failed` and `backups.attention` (held, plan lost, admin departure), on by default. Each has an email template that rechecks the subscription in `beforeSend`, as `AGENTS.md` requires. Failure notices go out when `consecutiveFailures` becomes exactly 3.

`Metrics` gets a `histogram` method for durations and sizes. `checkUpdates` adds `backupScheduleCount` to the anonymous statistics for SC-008; it already runs only when `TELEMETRY` is on.
