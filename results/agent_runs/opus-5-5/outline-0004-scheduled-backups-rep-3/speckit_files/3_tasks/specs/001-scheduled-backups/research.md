# Research: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the plan's Technical Context. Nobody was available for clarification, so each item records an informed decision, why it was made, and what else was considered.

---

## R1. Project constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principles only). The plan treats the repository's `AGENTS.md` as the binding engineering constitution and derives its gates from it (type safety, JSDoc, early returns, policies before data access, transactions, `afterCommit` scheduling, secrets never in plain text, Vitest collocated tests, no new test directories, no hand-added translation strings, etc.).
- **Rationale**: `AGENTS.md` is checked in, explicitly says it overrides defaults, and already contains the project's principles. Inventing principles in the constitution is out of scope for this step (`/speckit-constitution` is a separate step).
- **Alternatives considered**: Skipping the gate (rejected: the skill requires a gate); writing a constitution now (rejected: not this step).

## R2. Where the scheduler gets its clock (FR-016: start within 10 minutes, one catch-up)

- **Decision**: Add a `BackupSchedulerTask` that is both a `CronTask` (interval `TaskInterval.Hour`) and **self-rescheduling every 5 minutes** using a slot-based Bull `jobId` (`backup-scheduler:<epoch-minute rounded to 5>`) so multiple workers and the hourly cron tick deduplicate. Each tick selects schedules with `nextRunAt <= now`, `pausedAt IS NULL`, and enqueues `BackupScheduleRunTask` per schedule. The run task re-locks the schedule row (`FOR UPDATE SKIP LOCKED`), re-checks that it is still due, advances `nextRunAt` to the next slot **after now** (so missed slots collapse to one catch-up run), and creates the run in the same transaction.
- **Rationale**: Existing cron only offers `daily` and `hourly`, the in-process `cron` service is not in the default `SERVICES` list, and many self-hosted installs only call `cron.daily`. A self-perpetuating 5-minute chain on the worker meets the 10-minute SLA without operators changing their cron setup; the hourly/daily cron call re-seeds the chain if Redis was flushed. Locking the row and advancing `nextRunAt` before work starts makes the dispatch idempotent.
- **Alternatives considered**: A new `TaskInterval.FiveMinutes` cron period (rejected: requires every operator and Outline cloud to add a new external cron call; old installs would silently run late). Per-schedule delayed Bull jobs (rejected: lost on Redis flush, hard to keep in sync with edits/pauses). Bull repeatable jobs (rejected: not used anywhere in the codebase and awkward to clean up across deploys).

## R3. Workspace time zone (FR-010, DST edge cases)

- **Decision**: The codebase has **no workspace time zone** today (only `User.timezone`). Add `TeamPreference.Timezone` (IANA name). When unset it defaults to the time zone of the admin who first enables backups or, failing that, `UTC`. It is editable by admins in Settings → Details and shown (read-only with a link) in the schedule form. Next-run computation uses `@date-fns/tz` (`TZDate`), already present in `yarn.lock` and promoted to a direct dependency. Gap (spring-forward) times roll forward to the next valid local time; repeated (fall-back) times use the first occurrence; because `nextRunAt` is always advanced past the instant just run, a repeated hour never runs twice. When the preference changes, `TeamUpdatedProcessor` recomputes `nextRunAt` for the team's schedules.
- **Rationale**: The spec assumes a workspace time zone exists; it does not, so the smallest consistent addition is a team preference (preferences already carry workspace-level settings and are exposed through `teams.update`). `@date-fns/tz` matches the existing `date-fns` v4 stack.
- **Alternatives considered**: Using the creator's `User.timezone` per schedule (rejected: shared schedules across teams would follow an arbitrary person, and the spec says "workspace's time zone"); storing UTC only (rejected: contradicts spec); Luxon (rejected: new library family).

## R4. Talking to customer storage (S3-compatible) safely (FR-003, FR-004, FR-005)

- **Decision**: A new `BackupStorageClient` wrapper (`server/utils/backups/BackupStorageClient.ts`) builds an `@aws-sdk/client-s3` `S3Client` per destination with:
  - `endpoint`, `region`, `forcePathStyle` from the destination;
  - `credentials` from the decrypted key pair, or **omitted** (SDK default provider chain) only when `useServerCredentials` is set **and** the instance allows it (`!env.isCloudHosted && env.BACKUP_SERVER_CREDENTIALS_ENABLED`);
  - `requestHandler: new NodeHttpHandler({ httpAgent, httpsAgent, connectionTimeout, requestTimeout })` where the agents are fresh `RequestFilteringHttpAgent` / `RequestFilteringHttpsAgent` instances from `server/utils/requestFilteringAgent` configured with `allowIPAddressList: env.ALLOWED_PRIVATE_IP_ADDRESSES`. These agents validate the **resolved address at connect time**, which covers DNS rebinding and applies to every run and restore, not only to save.
  - A pre-flight `BackupEndpointValidator.validate(url)` (DNS lookup of all A/AAAA records + `validateIPAddress`) at save and before Check connection to produce a friendly "This address is not allowed" error without opening a socket.
  - `@smithy/node-http-handler` (already in `yarn.lock` via the SDK) becomes a direct dependency.
- **Rationale**: Reuses the vendored SSRF filter and the existing operator allow-list (`ALLOWED_PRIVATE_IP_ADDRESSES`), exactly as the spec's assumption requires. The AWS SDK never follows redirects, so there is no redirect-based bypass. Server credentials never apply on cloud (G4).
- **Alternatives considered**: Reusing `S3Storage` (rejected: bound to env configuration and Outline's own bucket); `fetch` + manual SigV4 (rejected: reimplements multipart upload, listing, retries); a dedicated `BACKUP_ALLOWED_PRIVATE_IP_ADDRESSES` (rejected: spec says reuse the existing allow-list).

## R5. Check connection semantics (FR-004)

- **Decision**: `BackupConnectionChecker` runs `PutObject` → `ListObjectsV2` (prefix, `MaxKeys` 10) → `GetObject` (compare body) → `DeleteObject` on `<prefix>/outline-check.txt`, each wrapped in an `AbortController` with a 20 s timeout, stopping at the first failure; later steps are reported `not_run`. Errors are normalized by `BackupErrorHelper.describe(error)` into `{ status, code, message }`, with `message` built from the SDK's parsed `Code`/`Message` (or raw body for non-XML responses via `$response`), stripped of control characters and **truncated to 2,000 characters**. The UI renders it as text only (React escaping; never `dangerouslySetInnerHTML`). Saved destinations persist `lastCheckedAt` and `lastCheckResult`. Unsaved form settings can be checked through `backupDestinations.check` with inline settings; if an `id` is also passed, empty secret fields fall back to the saved secret (supports "edit endpoint then re-check").
- **Rationale**: Matches the four-step contract and timeout precisely; normalizing errors in one helper keeps secrets out of messages (the helper never includes request headers or the signed URL).
- **Alternatives considered**: `HeadBucket` only (rejected: does not prove write/delete permissions the runs need).

## R6. Secret handling (FR-007, FR-008, FR-039)

- **Decision**: `BackupDestination.secretAccessKey` is a `DataType.BLOB` column with the existing `@Encrypted` decorator (AES-256-CBC with `SECRET_KEY`, as used by `IntegrationAuthentication` and `WebhookSubscription`). Alongside it store `secretLastFour` and `secretUpdatedAt`. The presenter exposes `hasSecret`, `secretLastFour`, `secretUpdatedAt`, and `accessKeyId`, never the secret. Updates treat an empty or omitted `secretAccessKey` as "keep". Event `changes` use `Changeset` with the secret column marked `@SkipChangeset`, and audit `data` records only field **names** for secret fields. Logger sanitization already filters `secret`-like keys; tests assert the secret never appears in events, notifications, logs or responses.
- **Rationale**: Reuses the established encrypted-column pattern; write-only secret with last-four supports Terraform drift detection, per spec assumption.
- **Alternatives considered**: Storing secrets in a separate vault table (rejected: no precedent; `@Encrypted` is the house pattern).

## R7. Archive format and versioning (FR-024 – FR-026)

- **Decision**: The current JSON export writes `exportVersion: 1`. Backups write **`exportVersion: 2`**, a strict superset of v1:
  - same `metadata.json` (with `exportVersion: 2`, `createdById` nullable for scheduled runs) and one `<Collection>.json` per collection with `collection`, `documents`, `attachments` exactly as v1, plus `documents[id].collectionId` and `documents[id].index` so in-place restore can reproduce position;
  - attachment files at their `key` paths as today;
  - `outline-backup/manifest.json` and `outline-backup/manifest.sig` (see [contracts/archive-format.md](./contracts/archive-format.md)).
  The manual Settings → Export → JSON stays on v1 (unchanged). The JSON importer (`JSONAPIImportTask`) accepts versions 1 and 2 and ignores the `outline-backup/` folder.
- **Signing key**: `HKDF-SHA256(ikm = env.SECRET_KEY, salt = "outline-backup-manifest-v1", info = teamId, 32 bytes)`; signature = hex `HMAC-SHA256(key, manifestBytes)`. Verification uses `crypto.timingSafeEqual`. Rotating `SECRET_KEY` invalidates old signatures; admins may then restore with an explicit `allowUnverified` flag that is logged (signature failures only — a file hash mismatch is never overridable).
- **Hashing**: SHA-256 of each entry's uncompressed bytes, computed while streaming entries into `yazl` (a hashing `PassThrough` around `AttachmentHelper.addToArchive` streams and buffers).
- **Rationale**: Keeps manual exports and backups interchangeable for "restore as new collection", and gives in-place restore the ids and positions it needs.
- **Alternatives considered**: Signing with an asymmetric key (rejected: no key-management infrastructure; spec specifies a per-workspace key derived from the server secret); signing the whole zip (rejected: zip metadata is not deterministic and would block "ignore unlisted files").

## R8. Building the archive without a user (FR-013, FR-022)

- **Decision**: Extract the per-collection serialization from `ExportJSONTask` into a reusable `JSONExportWriter` (`server/utils/backups/JSONExportWriter.ts` or a helper under `server/models/helpers/`) that takes `{ collection, structure, includeAttachments, includeEmails, onEntry }`. `ExportJSONTask` keeps using it with `collection.structureFor(user)`; backups use the full `collection.documentStructure` (scheduled runs back up everything, FR-013) and `includeEmails: false`. The zip is written to a temp file via `ZipHelper.toTmpFile`, extended with a `maxSize` option that aborts once the output stream exceeds `env.BACKUP_MAX_ARCHIVE_SIZE` (default 20 GB) with an error naming the limit. Only a complete, size-checked file is uploaded with `@aws-sdk/lib-storage` `Upload` (multipart, `leavePartsOnError: false`), and an aborted upload issues `AbortMultipartUpload`, so nothing partial remains (FR-022). Reads use `sequelizeReadOnly` like the export.
- **Rationale**: Reuse instead of duplication; temp file + upload mirrors existing exports and makes the size check exact before any byte reaches the destination.
- **Alternatives considered**: Streaming the zip directly into a multipart upload (rejected: partial multiparts must be aborted reliably and the final size is only known at the end; acceptable as a later optimization).

## R9. Retention safety (FR-018, FR-019, edge cases)

- **Decision**: Archive names are `YYYY-MM-DDTHHmmssZ.zip` (UTC). Retention lists `<prefix>/<folder>/` with `Delimiter: "/"` (direct children only), keeps keys matching `^\d{4}-\d{2}-\d{2}T\d{6}Z\.zip$`, sorts descending, and deletes beyond `retention` — only after the run has succeeded. Folder and prefix are normalized by `BackupPathHelper` (trim slashes; reject empty segments, `.`/`..`, backslashes, control characters, leading `/`; allowed segment chars `[A-Za-z0-9._ -]`) and the effective folder key (`<prefix>/<folder>`) is stored lowercased in `folderKey` with a unique index per destination, so no two schedules share a folder and no schedule is a parent of another schedule's folder (the uniqueness check also rejects prefix-of relationships in the command).
- **Default folder**: if the user leaves the folder empty, it is set at creation to `slugify(name)`, suffixed with `-2`, `-3`… when taken, and then persisted so renaming a schedule never moves archives.
- **Rationale**: Delimited listing plus a strict name pattern guarantees retention cannot touch sub-folders, other schedules, or unrelated files.

## R10. One run at a time and Run now (FR-017)

- **Decision**: A partial unique index on `backup_runs ("scheduleId") WHERE state IN ('pending','running')` is the source of truth. `backupSchedules.run` attempts the insert; a unique-violation becomes a `ValidationError("A backup is already running for this schedule")` (the UI shows it as an informational toast). `ErrorTimedOutBackupRunsTask` (hourly) fails runs stuck in `running` beyond a timeout so a crashed worker cannot block a schedule forever.
- **Rationale**: Database-enforced, race-free across processes.
- **Alternatives considered**: Redis mutex (rejected: not durable across restarts and does not express history).

## R11. Restore pipelines (FR-027 – FR-035)

- **Decision**:
  - **Obtaining the archive**: destination archives are downloaded through `BackupStorageClient` into a temp file with a streaming byte limit (`env.FILE_STORAGE_IMPORT_MAX_SIZE`); uploaded archives use the existing attachment upload with the `AttachmentPreset.WorkspaceImport` preset. Both are then walked with `ZipHelper.walk` using `maxEntries` and `maxTotalSize` limits (AGENTS.md security rule).
  - **Verification first**: `BackupArchiveVerifier` reads the manifest, checks the signature, then re-hashes every listed entry; any mismatch fails the run with "This archive was changed after it was created" before any write. Unlisted entries are ignored by the readers that follow (the verifier returns the allow-list of paths).
  - **Authorization first**: `BackupRestoreAuthorizer` parses each `<Collection>.json` header and, for non-admins, requires every archived `collection.id` to exist in the current team and be readable by the actor today (FR-031); restore-as-new additionally requires `createCollection` on the team; in-place requires `update` on the target collection. This runs in the API handler (fast fail) and again inside the task (authoritative).
  - **Restore as new collection**: copy the archive into Outline storage as a `WorkspaceImport` attachment and create an `Import` with `IntegrationService.JSON`, i.e. **reuse the existing JSON import pipeline unchanged** (new ids, as today). The `BackupRun` links `importId` and mirrors its progress/state.
  - **Restore in place**: a new `backupInPlaceRestorer` command processes one archived collection into one target collection, page by page in structure order (parents first), each in its own transaction with a request context for the restorer (so `documents.update`/`documents.restore`/`documents.create` events drive notifications, search indexing and websockets as normal):
    - look up `Document.unscoped().findByPk(id, { paranoid: false })` across all teams; a different `teamId` → skip ("ID belongs to another workspace");
    - current collection not managed by the restorer (non-admin) → skip; moving between collections requires managing both;
    - soft-deleted/archived → restore with original id/urlId (logic of `documentRestorer`), then apply content;
    - existing and different → new revision via `documentUpdater`/`DocumentHelper.applyToState` with `withTrailingNode` under a row lock (AGENTS.md collaboration rule);
    - absent → `documentCreator` with original `id` and `urlId` (if the `urlId` is now taken, allocate a new one and report it);
    - after all pages, reapply archived positions with `documentMover` (missing parent → top level).
  - **Attachments**: reuse only when `Attachment` with that id exists **in the same team**; otherwise upload from the archive via `attachmentCreator` (new id) and rewrite references with the importer's existing attachment-URL rewriting helpers.
  - Concurrent in-place restores into the same collection are prevented with a `MutexLock` keyed by target collection.
- **Rationale**: Maximizes reuse (JSON import, document commands), keeps the security checks in front of any mutation, and limits id matching to the current workspace as the spec requires.
- **Alternatives considered**: One giant transaction for the whole in-place restore (rejected: long locks on large collections, blocks collaboration); extending `ImportsProcessor` with an "upsert by id" mode (rejected: its design assumes new ids throughout and would entangle two very different flows).

## R12. "Last backed up" indicator (FR-023)

- **Decision**: Add nullable `collections.lastBackedUpAt`. A successful run sets it for every collection it included. Schedule updates/deletes clear it for collections no longer covered by any schedule (whole-workspace schedules cover all non-personal collections). `presentCollection` includes it; the Overview renders "Last backed up {relative time}" when set. After a successful run the task emits a `backups.complete` event; `WebsocketsProcessor` sends a `collections.backed_up` message `{ collectionIds, lastBackedUpAt }` to each collection's room and the `CollectionsStore` patches the models.
- **Rationale**: Readable by anyone who can read the collection without exposing schedule details (Open question 4), cheap to present, live via existing websocket rooms.
- **Alternatives considered**: Computing from runs at read time (rejected: N+1 joins on every collection fetch).

## R13. Gating (FR-036 – FR-038)

- **Decision**:
  - Operator: `SCHEDULED_BACKUPS_ENABLED` env (default `true`).
  - Cloud beta: `TeamFlag.ScheduledBackups` (hidden team flag, existing mechanism) required when `env.isCloudHosted && env.SCHEDULED_BACKUPS_BETA`.
  - Cloud GA plan: new `PlanFeature.ScheduledBackups` (Business, Enterprise — automatically via `Object.values`) and `PlanFeature.HourlyBackups` (Enterprise only; `PlanHelper.features[Plan.Business]` excludes it). Plans are only enforced when cloud-hosted (self-hosted `Team.plan` is `Community`, and SC-001 expects self-hosted adoption).
  - Workspace: `TeamPreference.ScheduledBackups` (default `true`) and `TeamPreference.ManagersCanSetUpBackups` (default `true`), admin-only via `teams.update`.
  - A single `BackupHelper.isAvailable(team)` combines these; policies in `server/policies/backup.ts` use it. When unavailable, due schedules record a `skipped` run with the reason.
- **Rationale**: Uses every existing gating mechanism in its intended role; nothing new to operate.

## R14. Notifications, audit and metrics (FR-021, FR-039, FR-040)

- **Decision**: New `NotificationEventType.BackupFailed = "backups.failed"` with a `BackupFailedEmail` template and in-app notification created by `BackupFailedNotificationsTask` (scheduled `afterCommit`, non-fatal). Recipients: active admins + creator if active and `can(creator, "update", schedule)`. Sent when `consecutiveFailures` reaches 3 and `failureNotifiedAt` is null; reset on success. Content: schedule name, failure count, link to run history — never error bodies containing endpoint secrets (errors are already secret-free, but the email only links). Audit events: `backupDestinations.create|update|delete`, `backupSchedules.create|update|delete|run|pause|resume`, `backupRuns.restore`, via `saveWithCtx`/`Event.createFromContext` so actor and IP are recorded. Metrics via `Metrics.increment/gauge/timing`: `backups.run` (tag `outcome`), `backups.run.duration`, `backups.archive.size`, `backups.restore.duration`, `backups.check.failed` (tag `provider`).
- **Rationale**: Mirrors existing notification/email/task patterns (e.g. `WebhookDisabledEmail`, `ExportSuccessEmail`) and AGENTS.md rules on `afterCommit` scheduling.

## R15. Run history retention (FR-020)

- **Decision**: `CleanupOldBackupRunsTask` (daily `CronTask`, partitioned like other cleanup tasks) deletes `backup_runs` older than 90 days that are not in progress.

## R16. Frontend structure

- **Decision**: New Settings page `app/scenes/Settings/Backups.tsx` (registered in `useSettingsConfig.ts`, visible when the policy for the team allows `listBackupDestinations`) with tabs/sections: General (admin toggles, time zone link), Destinations (list + add/edit dialog with provider presets and Check connection results), Schedules (list + editor dialog + run history drawer). MobX stores `BackupDestinationsStore`, `BackupSchedulesStore`, `BackupRunsStore` and models in `app/models/`. "Restore from backup" added to `app/menus/CollectionMenu.tsx` and the Settings page, opening `RestoreFromBackupDialog` (destination picker, archive list newest first, upload, mode selection, progress/summary). Collection Overview shows `lastBackedUpAt`. Strings use `t()` and are extracted automatically.
- **Rationale**: Follows existing Settings/Import/Export structure and AGENTS.md React/MobX rules.
