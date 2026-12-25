# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (backups-api.md, archive-format.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `plan.md` (Testing) and `research.md` R17 require colocated Vitest unit tests for commands, tasks, utilities, policies and routes, and `AGENTS.md` requires tests for business logic. Test tasks follow the implementation they cover; they are not a red-first ordering.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Field citations**: A task that implements a constrained field cites it as `data-model.md` `Entity.field`. Constraints are not restated where the canonical definition already states them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: Which user story the task belongs to (US1 to US6). Setup, Foundational and Polish tasks have no story label
- Every description names the exact file path

## Path Conventions

- Server code: `server/` (models, commands, utils, queues, policies, presenters, routes, storage)
- Shared code: `shared/` (types, utils)
- Client code: `app/` (models, stores, scenes, components)
- Test files are colocated with the code they test. No new test directories are created (`AGENTS.md`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and file scaffolding that every later task uses

- [ ] T001 Add the backup settings to `server/env.ts`: `BACKUP_ENABLED` (default `true`, FR-039), `BACKUP_MAX_ARCHIVE_SIZE` (default `20GB`, FR-040), `BACKUP_RESTORE_MAX_ENTRIES` (default `100000`, research R16), `BACKUP_ALLOWED_ENDPOINT_HOSTS` (comma-separated, empty by default, research R13) and `BACKUP_BETA_TEAM_IDS` (comma-separated team UUIDs, empty by default, research R11). Use the existing env parsing helpers, and add the same keys to the environment sample file if one exists
- [ ] T002 Generate the migration file with `yarn sequelize migration:create --name=add-scheduled-backups` in `server/migrations/`. It is filled in by T005
- [ ] T003 [P] Confirm that `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` are already declared in `package.json` and that no new dependency or `resolutions` entry is needed (plan Constitution Check; research R2). Record the result in the T005 commit notes if anything is missing

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, shared types, pure helpers and policies that every user story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database schema

- [ ] T004 Write the migration in `server/migrations/<timestamp>-add-scheduled-backups.js`: create `backup_destinations`, `backup_schedules` and `backup_runs` exactly as in `data-model.md` (BackupDestination, BackupSchedule and BackupRun tables). Include the check constraint for retention 1 to 365, the unique partial index `(teamId, name) WHERE deletedAt IS NULL` on destinations, the unique non-partial index `(destinationId, folderPath)` on schedules, the partial unique indexes on runs for one running scheduled or manual run per schedule and one running restore per target collection, and the `(teamId, startedAt)`, `(scheduleId, startedAt)`, `(startedAt)` and `(paused, nextRunAt)` indexes. Add the nullable `collections.lastBackedUpAt` column with no default and no backfill (`data-model.md` Collection). Use a Sequelize CLI migration form and no `CREATE INDEX CONCURRENTLY` because all tables are new
- [ ] T005 Run `yarn db:migrate` against the local database and verify the three tables, the column and the indexes exist and that the migration rolls back cleanly (rollback drops the tables and the column)

### Models

- [ ] T006 [P] Create `server/models/BackupDestination.ts` as a paranoid model with the fields in `data-model.md` `BackupDestination`. Cite `data-model.md` `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.pathPrefix`, `BackupDestination.addressingStyle`, `BackupDestination.secretLast4`, `BackupDestination.lastCheckResult`. Enforce the model-level rules: `endpoint` is an absolute http or https URL with a hostname, `pathPrefix` has no `..` segment and no empty segment after normalization, and the three credential columns are all set or all null. Add the derived `hasCredentials` getter. Replace the JSON `lastCheckResult` value instead of mutating it
- [ ] T007 [P] Create `server/models/BackupSchedule.ts` as a paranoid model with the fields in `data-model.md` `BackupSchedule`. Cite `data-model.md` `BackupSchedule.name`, `BackupSchedule.folderPrefix`, `BackupSchedule.folderName`, `BackupSchedule.folderPath`, `BackupSchedule.collectionIds`, `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.dayOfWeek`, `BackupSchedule.retentionCount`, `BackupSchedule.includeAttachments`, `BackupSchedule.paused`, `BackupSchedule.nextRunAt`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.createdById`, `BackupSchedule.destinationId`. Enforce `timeOfDay` as `HH:mm` from 00:00 to 23:59, not allowed for hourly, required for daily and weekly. Enforce `dayOfWeek` only for weekly, from 0 to 6. Add the `BackupSchedule.collectionIds` existence check through the command layer, not the model
- [ ] T008 [P] Create `server/models/BackupRun.ts` with the fields in `data-model.md` `BackupRun`. Cite `data-model.md` `BackupRun.type`, `BackupRun.scheduleId`, `BackupRun.scheduleName`, `BackupRun.destinationId`, `BackupRun.startedById`, `BackupRun.startedAt`, `BackupRun.state`, `BackupRun.scheduledFor`, `BackupRun.archivePath`, `BackupRun.archiveSize`, `BackupRun.verified`, `BackupRun.sourceLabel`, `BackupRun.error`, `BackupRun.progress`, `BackupRun.targetCollectionId`. Make the model non-paranoid, with no soft delete
- [ ] T009 [P] Add the `lastBackedUpAt` attribute (nullable timestamp) to `server/models/Collection.ts`. Cite `data-model.md` `Collection.lastBackedUpAt`. Register the three new models wherever the repository lists its models, if it does not auto-load them

### Helpers and pure utilities

- [ ] T010 [P] Create `server/models/helpers/BackupCredentialsHelper.ts`: derive a 32-byte key from `SECRET_KEY` with HKDF-SHA256 and info `scheduled-backups:destination-credentials`, then encrypt and decrypt the JSON `{accessKeyId, secretAccessKey}` with AES-256-GCM. Store the IV, tag and ciphertext separately and set key version 1. Decryption failure throws a distinct error that says the stored credentials cannot be decrypted. Cite `data-model.md` `BackupDestination.credentialsCiphertext`, `BackupDestination.credentialsIv`, `BackupDestination.credentialsTag`, `BackupDestination.credentialsKeyVersion`. Never log the plaintext. Document exported functions with JSDoc
- [ ] T011 [P] Create `server/models/helpers/BackupCredentialsHelper.test.ts`: round trip, a tampered tag fails with the distinct error, and a changed `SECRET_KEY` fails. Add `// @vitest-isolate true` if the test changes the environment through `vi.mock` or `vi.resetModules`
- [ ] T012 [P] Create `shared/utils/backupFolder.ts`: slugify a schedule name to lowercase letters, digits and hyphens, normalize a folder prefix (no leading or trailing slash, no `..` and no empty segment), and build the `folderPath` as `folderPrefix/folderName`. Cite `data-model.md` `BackupSchedule.folderName`, `BackupSchedule.folderPrefix`, `BackupSchedule.folderPath` and `BackupDestination.pathPrefix`. Document exports with JSDoc
- [ ] T013 [P] Create `shared/utils/backupFolder.test.ts` covering slug rules, prefix normalization, rejected `..` segments and path building
- [ ] T014 [P] Create `server/utils/backupManifest.ts`: build the manifest (`manifestVersion` 1, `workspaceId`, `scheduleId`, `runId`, `createdAt`, and `files` with `path`, `size` and lowercase hex `sha256`), sign the exact bytes of `backup-manifest.json` with HMAC-SHA256 under a key from HKDF-SHA256 with info `scheduled-backups:manifest:<workspaceId>`, and verify a signature with a timing-safe comparison (reuse `safeEqual` from `server/utils/crypto.ts`). Follow `contracts/archive-format.md` exactly
- [ ] T015 [P] Create `server/utils/backupManifest.test.ts`: a signature round trip, a changed `workspaceId` fails, a changed byte fails, and verification uses the stored bytes rather than a re-serialized manifest. Use `// @vitest-isolate true` if the test mocks the secret
- [ ] T016 [P] Create `server/utils/backupTime.ts`: compute the next due instant for hourly, daily (`timeOfDay`) and weekly (`dayOfWeek`, `timeOfDay`) schedules in an IANA time zone, using `Intl.DateTimeFormat` and the `date-fns` helpers already in the repository. Return an instant strictly after the given one. Cite `data-model.md` `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.dayOfWeek`, `BackupSchedule.nextRunAt`. Document exports with JSDoc
- [ ] T017 [P] Create `server/utils/backupTime.test.ts`: daily and weekly computation, a daylight-saving transition, and a time-zone change that only affects the next computed run
- [ ] T018 [P] Create `server/utils/backupEndpoint.ts`: validate that an endpoint is an absolute http or https URL with a hostname (`data-model.md` `BackupDestination.endpoint`). On cloud (`env` cloud flag), refuse loopback, link-local (including `169.254.169.254`) and unspecified addresses unless the host is in `BACKUP_ALLOWED_ENDPOINT_HOSTS`. Resolve the hostname before the check. Plain http and private addresses stay allowed on self-hosted instances (FR-002, research R13)
- [ ] T019 [P] Create `server/utils/backupEndpoint.test.ts`: refused loopback, link-local and unspecified addresses on cloud, the allowlist exception, `http://minio.corp.internal:9000` allowed on self-hosted, and invalid URLs. Mock DNS with `// @vitest-isolate true` on the file

### Shared types and audit names

- [ ] T020 [P] Add to `shared/types/team.ts`: `TeamPreference.CollectionManagersCanManageBackups` (default `true`) and `TeamPreference.Timezone` (IANA name, default `"UTC"`). Document both defaults in code (FR-032, research R10 and R12)
- [ ] T021 [P] Add to `shared/types/plans.ts`: `PlanFeature.HourlyBackups` and `PlanFeature.ScheduledBackups` (FR-017, FR-039). Add to `shared/types/notifications.ts`: `NotificationEventType.BackupScheduleFailed` (FR-015)
- [ ] T022 [P] Add to `server/types.ts` the typed audit event names `backup_destinations.create|update|delete|check`, `backup_schedules.create|update|delete|pause|resume|run` and `backup_runs.restore` (research R15). Audit payloads carry changed field names only, never secret values (FR-042)

### Policies

- [ ] T023 Create `server/policies/backup.ts` with cancan rules (`allow(User, action, Model, fn)`) for: destinations (view and create for admins and, while `CollectionManagersCanManageBackups` is on, collection managers; update and delete for admins and the creator; use by anyone who can view), schedules (create for admins with any collections, and for managers only when every collection in the schedule is managed by them and the toggle is on; empty `collectionIds` is admin only; update, pause, resume, run and delete for admins and anyone who manages at least one collection in the schedule), runs and archives (read for admins and managers of a schedule's collection), and archive content (read for admins or managers of every collection in the archive, FR-036). In-place restore needs manage rights on the target collection (FR-037). Depends on T020
- [ ] T024 Register `server/policies/backup.ts` in `server/policies/index.ts`
- [ ] T025 [P] Create `server/policies/backup.test.ts` with a role matrix: admin, manager of collection A, manager of A and B, viewer, guest, the destination creator, and the toggle off case. Use `// @vitest-isolate true` only if `vi.mock` is used

**Checkpoint**: Foundation ready. Schema, models, pure helpers, shared types and policies exist and their unit tests pass. User story work can now begin

---

## Phase 3: User Story 1 - Connect off-site storage and verify it works (Priority: P1) 🎯 MVP

**Goal**: An admin (or a permitted collection manager) saves an S3-compatible destination, runs a four-step connection check, and sees provider errors verbatim. Secrets stay write-only. A destination in use cannot be deleted.

**Independent Test**: Add a destination with valid settings, run the connection check and confirm four passing steps. Then use a wrong secret and confirm the failing step shows the HTTP status and the provider text unchanged. Edit only the folder prefix with the secret empty and confirm the secret is kept. Add a schedule that uses the destination (in US2) and confirm deletion is refused, or confirm the 409 response once US2 is done.

### Storage client

- [ ] T026 [US1] Create `server/storage/backups/BackupStorageClient.ts`: build a per-destination S3 client from `@aws-sdk/client-s3`, load it lazily as `S3Storage` does, and set the endpoint, region, bucket and path-style addressing. Cite `data-model.md` `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.addressingStyle`. Pass explicit credentials when present; otherwise leave them to the AWS default provider chain (FR-004, research R2). Do not reuse `server/storage/files/S3Storage.ts`
- [ ] T027 [P] [US1] Create `server/storage/backups/BackupStorageClient.test.ts` using an in-memory S3 client placed in `server/__mocks__`. Cover explicit credentials, the default chain path, and path versus virtual addressing

### Connection check

- [ ] T028 [US1] Create `server/commands/backupConnectionChecker.ts`: run the steps write, list, read and delete in order under `pathPrefix` with a unique test key. The first failure marks the later steps `skipped`. Return `httpStatus` and the provider's `message` unchanged. Map a decryption failure to a `credentials` step with the message "Stored credentials cannot be decrypted. The server secret may have changed." Apply a 30-second timeout per step. For Cloudflare R2, Backblaze B2, Wasabi, GCS interop and MinIO without credentials, return a credentials-required hint (research R2). Increment the `backup_connection_check_failures` metric labelled by provider (FR-043). Never log secrets. Store the result on the destination when an id is given (`lastCheckedAt`, `lastCheckResult`)
- [ ] T029 [P] [US1] Create `server/commands/backupConnectionChecker.test.ts` with the in-memory storage client: a wrong secret shows the status and text unchanged, later steps are skipped, a decryption failure uses the `credentials` step, and a stored result is written only when an id is given

### Destination commands

- [ ] T030 [US1] Create `server/commands/backupDestinationCreator.ts`: validate the provider, endpoint (via `server/utils/backupEndpoint.ts`), normalized `pathPrefix` and the credential pair (both or neither, research R5). Reject a duplicate name in the team (`data-model.md` `BackupDestination.name`). Encrypt credentials, store `secretLast4`, record `createdById`, and emit the `backup_destinations.create` audit event inside a transaction. Refuse creation when the toggle forbids it for a collection manager (FR-033)
- [ ] T031 [P] [US1] Create `server/commands/backupDestinationCreator.test.ts` covering no-credential creation, a half-filled credential pair, a duplicate name, a cloud endpoint refusal and the audit event payload with no secret
- [ ] T032 [US1] Create `server/commands/backupDestinationUpdater.ts`: an omitted or empty `secretAccessKey` keeps the saved secret (FR-006), an empty `accessKeyId` with a secret is refused, and changing endpoint, bucket, region, provider or credentials clears `lastCheckResult`. Replace the encrypted credential columns as a whole value. Emit `backup_destinations.update` with changed field names only. Edit and delete are limited to admins and the creator (FR-034)
- [ ] T033 [P] [US1] Create `server/commands/backupDestinationUpdater.test.ts` that reloads the model from the database to confirm: the kept secret still decrypts after an edit of only the prefix, the cleared check result, and the refused empty key
- [ ] T034 [US1] Create `server/commands/backupDestinationDeleter.ts`: refuse with a conflict that names every non-deleted schedule using the destination ("This destination is used by N schedules.", FR-007). Otherwise soft-delete and emit `backup_destinations.delete`. Archives in the destination are not touched
- [ ] T035 [P] [US1] Create `server/commands/backupDestinationDeleter.test.ts` covering the refusal with the schedule list, a successful soft delete and the untouched archives

### API

- [ ] T036 [US1] Create `server/routes/api/backupDestinations/schema.ts` with Zod schemas for list, info, create, update, delete and check. Cite `data-model.md` `BackupDestination.name` (1 to 255 characters), `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.pathPrefix`, `BackupDestination.addressingStyle`. Credentials are optional and validated as a pair
- [ ] T037 [US1] Create `server/presenters/backupDestination.ts` returning `id`, `name`, `provider`, `endpoint`, `region`, `bucket`, `pathPrefix`, `addressingStyle`, `hasCredentials`, `secretLast4`, `createdBy`, `inUse`, `lastCheckedAt`, `lastCheckResult`, `createdAt` and `updatedAt`, and never ciphertext, IV, tag or key version. Register it in `server/presenters/index.ts`
- [ ] T038 [US1] Create `server/routes/api/backupDestinations/index.ts`: thin handlers for `backupDestinations.list`, `info`, `create`, `update`, `delete` and `check`, each checking the policy before work. Return 404 when `BACKUP_ENABLED` is off. Apply the rate limiter middleware to `check`
- [ ] T039 [US1] Mount the backup destinations router in `server/routes/api/index.ts`
- [ ] T040 [US1] Create `server/routes/api/backupDestinations/index.test.ts`: 403 for a viewer, 404 with the feature off, 201 with no secret in the body, a 409 delete response naming the schedules, and a check response with the four steps and the verbatim provider text

### Client

- [ ] T041 [P] [US1] Create `app/models/BackupDestination.ts` with the presenter fields and no secret values
- [ ] T042 [P] [US1] Create `app/stores/BackupDestinationsStore.ts` as a MobX store that loads through `CoalescedFetch` (not an `isFetching` early return) and holds destinations with `observable`, `action` and `computed`
- [ ] T043 [US1] Create `app/scenes/Settings/BackupDestinationDialog.tsx`: choosing a provider pre-fills endpoint and addressing style, but the endpoint stays editable (FR-002). Credentials are optional, and the secret field is empty on edit with a placeholder showing `secretLast4`. Show the four check steps with their status and the provider text unchanged. Use `handle`-prefixed handlers, styled-components, labelled fields and US English UI strings
- [ ] T044 [US1] Create `app/scenes/Settings/Backups.tsx` with the destinations section (list, add, edit, delete, delete refusal listing schedules). Add the Backups route in `app/routes` and the entry in the settings navigation

**Checkpoint**: User Story 1 works on its own. Destinations can be connected, checked and protected

---

## Phase 4: User Story 2 - Automatic scheduled backups of collections or the whole workspace (Priority: P1)

**Goal**: A named schedule writes one complete zip archive per run to its folder, applies retention only after a successful run, records run history, and is driven by a 5-minute dispatcher.

**Independent Test**: Create a daily schedule for one collection with retention 2. Run it three times with "Run now" or the timer. Confirm each run produces one complete archive in the schedule's folder and only the two newest remain. Confirm a paused due schedule records a Skipped run.

### Archive writer

- [ ] T045 [US2] Extract the serialization helpers used by `server/queues/tasks/ExportJSONTask.ts` into a shared helper, only if the writer needs them, without changing `ExportJSONTask` behaviour. Keep the existing tests green
- [ ] T046 [US2] Create `server/commands/backupArchiveWriter.ts`: read `collection.documentStructure` and load documents by collection (no user session, FR-041). Include personal collections only when explicitly selected, and never in a whole-workspace run (FR-009). Write `metadata.json` with `exportVersion` 2 and the `backup` object, one `<collection name>.json` per collection, and attachment files through `AttachmentHelper.addToArchive` only when `BackupSchedule.includeAttachments` is on. Write to a temporary file with `ZipHelper.toTmpFile`, count bytes as it goes and stop when `BACKUP_MAX_ARCHIVE_SIZE` is exceeded, with a message that states the limit and the size (FR-021). Then write `backup-manifest.json` and `backup-manifest.sig` as the last entries (`contracts/archive-format.md`). Honour the client-disconnect or cancellation signal where one is given
- [ ] T047 [P] [US2] Create `server/commands/backupArchiveWriter.test.ts`: a whole-workspace run excludes personal collections and includes private ones, a size-limit failure happens before any upload, the manifest checksums match the entries, `exportVersion` is 2, and cancellation stops the writer

### Schedule commands

- [ ] T048 [US2] Create `server/commands/backupScheduleCreator.ts`: check that the destination is visible to the caller, normalize the folder with `shared/utils/backupFolder.ts` (default folder name is the name's slug), and refuse a `folderPath` collision in the destination with a conflict (FR-016). Refuse hourly frequency without `PlanFeature.HourlyBackups` with a 403 that names the plan (FR-017). Compute `nextRunAt` with `server/utils/backupTime.ts` in the workspace time zone. Cite `data-model.md` `BackupSchedule.name`, `BackupSchedule.folderName`, `BackupSchedule.folderPath`, `BackupSchedule.retentionCount`, `BackupSchedule.timeOfDay`, `BackupSchedule.dayOfWeek`, `BackupSchedule.frequency`, `BackupSchedule.nextRunAt`. Verify every id in `collectionIds` exists in the team. Emit `backup_schedules.create`
- [ ] T049 [P] [US2] Create `server/commands/backupScheduleCreator.test.ts` covering a folder collision (second schedule refused), the hourly gate, a weekly schedule computed in the time zone, and a missing collection id
- [ ] T050 [US2] Create `server/commands/backupScheduleUpdater.ts`: recompute `nextRunAt` when timing changes, recheck folder uniqueness when the prefix or name changes, check that a new destination is visible to the caller, and re-check each collection id against the editor's rights (FR-011). Emit `backup_schedules.update` with changed field names only
- [ ] T051 [P] [US2] Create `server/commands/backupScheduleUpdater.test.ts` covering the recomputed `nextRunAt`, a new folder collision, and a manager editing a schedule that includes a collection they do not manage
- [ ] T052 [US2] Create `server/commands/backupRetentionApplier.ts`: after a run is `complete`, list objects only under `pathPrefix/folderPath/` of the destination, sort by the UTC timestamp in the name, and delete the oldest beyond `BackupSchedule.retentionCount`. Never touch an object outside that prefix. Cite `data-model.md` `BackupSchedule.retentionCount`, `BackupSchedule.folderPath`
- [ ] T053 [P] [US2] Create `server/commands/backupRetentionApplier.test.ts` covering the oldest-first deletion, nothing deleted when under the count, and a neighbouring folder with a shared prefix left untouched

### Runs

- [ ] T054 [US2] Create `server/commands/backupRunStarter.ts`: in one transaction create a `BackupRun` in state `running` (`type` scheduled or manual, `scheduleName` snapshot, `startedById` or null), and treat a unique-index violation as a conflict with the message "A backup for this schedule is already running." (FR-012). Enqueue the run task after commit with `scheduleOptional` because the run row is already committed. Allow Run now on a paused schedule (spec Assumptions)
- [ ] T055 [P] [US2] Create `server/commands/backupRunStarter.test.ts` covering a second concurrent start refused with the notice, a Run now on a paused schedule, and enqueue only after commit
- [ ] T056 [US2] Create `server/queues/tasks/BackupScheduleRunTask.ts` (a `BaseTask`): reload the run under a row lock, build the archive with `backupArchiveWriter`, upload it with `@aws-sdk/lib-storage` `Upload` from the temporary file to `pathPrefix/folderPath/<UTC timestamp>.zip`, record `progress` as `{collections, documents, attachments}`, and on success set state `complete`, `archivePath`, `archiveSize`, `finishedAt`, reset `consecutiveFailures`, set `lastSuccessAt` and set `Collection.lastBackedUpAt` for each archived collection, all in one transaction. Cite `data-model.md` `BackupRun.state`, `BackupRun.archivePath`, `BackupRun.archiveSize`, `BackupRun.progress`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.lastSuccessAt`, `Collection.lastBackedUpAt`. On failure set state `failed` with the provider error verbatim, increment `consecutiveFailures`, and skip retention. Run retention only after the complete state is committed. Never mark a completed task as errored (AGENTS). Delete the temporary file in all cases
- [ ] T057 [P] [US2] Create `server/queues/tasks/BackupScheduleRunTask.test.ts` with mocked storage and archive writer (`// @vitest-isolate true`): a successful run sets `complete`, `archiveSize` and `lastBackedUpAt`; an upload failure keeps existing archives, sets `failed` with the provider error and skips retention; a size-limit failure uploads nothing
- [ ] T058 [P] [US2] Create `server/queues/tasks/BackupScheduleDispatchTask.ts`: each 5-minute tick claims due schedules with `SELECT ... FOR UPDATE SKIP LOCKED` in a short transaction (`data-model.md` `BackupSchedule.nextRunAt`, `BackupSchedule.paused`), advances `nextRunAt`, and enqueues runs after commit. A paused due schedule gets a run row in state `skipped` and no archive (User Story 2 scenario 7). Finish in under one second when nothing is due (plan performance goal)
- [ ] T059 [P] [US2] Create `server/queues/tasks/BackupScheduleDispatchTask.test.ts` covering a due schedule claimed once, a paused schedule recorded as skipped, `nextRunAt` advanced in both cases, and no duplicate dispatch across two claimers
- [ ] T060 [US2] Create `server/queues/tasks/ErrorTimedOutBackupRunsTask.ts` modelled on `ErrorTimedOutImportsTask`: set `running` runs that have made no progress past the timeout to `failed` with an error, and increment the schedule's `consecutiveFailures`
- [ ] T061 [P] [US2] Create `server/queues/tasks/ErrorTimedOutBackupRunsTask.test.ts` covering a stale run moved to failed and a fresh run left running
- [ ] T062 [US2] Edit `server/services/cron.ts` to add the 5-minute in-process dispatcher tick that runs `BackupScheduleDispatchTask` (research R1). Do not change the existing hourly and daily timers
- [ ] T063 [US2] Register `BackupScheduleRunTask`, `BackupScheduleDispatchTask` and `ErrorTimedOutBackupRunsTask` in `server/queues/tasks/index.ts`

### Presenters and API

- [ ] T064 [US2] Create `server/presenters/backupSchedule.ts` (schedule fields, `destination: {id, name}`, `collectionIds`, `nextRunAt`, `consecutiveFailures`, `lastRunAt`, `lastSuccessAt`, `paused`) and `server/presenters/backupRun.ts` (run fields, with `archivePath` only for users who can see the schedule or restore target). Register both in `server/presenters/index.ts`
- [ ] T065 [US2] Create `server/routes/api/backupSchedules/schema.ts` with Zod schemas for list, info, create, update, delete, pause, resume and run. Cite `data-model.md` `BackupSchedule.name`, `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.dayOfWeek`, `BackupSchedule.retentionCount` (1 to 365), `BackupSchedule.includeAttachments`, `BackupSchedule.folderName`, `BackupSchedule.folderPrefix`, `BackupSchedule.collectionIds`
- [ ] T066 [US2] Create `server/routes/api/backupSchedules/index.ts`: thin handlers for list, info, create, update, delete, pause, resume and `run` (202 with the run, 409 when already running), each checked against the policy first. Use the presenter for output
- [ ] T067 [US2] Mount the backup schedules router in `server/routes/api/index.ts`
- [ ] T068 [US2] Create `server/routes/api/backupSchedules/index.test.ts`: a manager can create a schedule for a collection they manage, an empty `collectionIds` is 403 for a manager, a folder collision is 409, `run` returns 202 and then 409 for a second request, and a paused schedule still runs on Run now

### Client

- [ ] T069 [P] [US2] Create `app/models/BackupSchedule.ts` and `app/models/BackupRun.ts` for the presenter fields
- [ ] T070 [P] [US2] Create `app/stores/BackupSchedulesStore.ts` with `CoalescedFetch` and a `KeyedCoalescedFetch` per schedule where needed
- [ ] T071 [P] [US2] Create `app/stores/BackupSchedulesStore.test.ts` covering a deduplicated load and a forced reload that awaits a follow-up request after an in-flight one fails
- [ ] T072 [US2] Create `app/scenes/Settings/BackupScheduleDialog.tsx`: name, collection picker (only collections the editor can see, FR-011), destination select (visible destinations only), folder prefix, folder name defaulting to the slug, frequency (hourly only when the plan allows it), time in the workspace time zone, retention 1 to 365, and "Include attachments" on by default
- [ ] T073 [US2] Edit `app/scenes/Settings/Backups.tsx` to add the schedules section: list with next run, pause, resume, Run now (with the "already running" notice on 409) and delete
- [ ] T074 [US2] Add the timezone setting to the Backups settings page for admins only, writing `TeamPreference.Timezone`, and update `server/commands/teamUpdater.ts` to validate the IANA name. Cite no field; the rule is in `data-model.md` Team preferences

**Checkpoint**: User Story 2 works on its own. Scheduled archives exist, retention works and history is recorded. This is the MVP together with User Story 1

---

## Phase 5: User Story 3 - Restore pages in place without breaking links (Priority: P1)

**Goal**: An archive in a destination is verified and then restored into a collection in place. Pages keep their identifiers and addresses, edited pages get a revision holding the archived content, and pages created after the archive are left alone.

**Independent Test**: Create a collection with linked pages, back it up, permanently delete two pages, trash one, edit one, create one. Restore in place and confirm the original addresses resolve, the edited page has a new revision with the archived content, the deleted pages are back and the new page is unchanged.

### Verification

- [ ] T075 [US3] Create `server/commands/backupArchiveVerifier.ts` implementing the verification algorithm in `contracts/archive-format.md`: open with `ZipHelper.walk` with `maxEntries` and `maxTotalSize` (FR-031), read the manifest and signature, check the signature and every file's size and SHA-256 by streaming, refuse entries missing from the manifest or manifest entries missing from the zip, and refuse absolute, `..` and duplicate paths. Accept `exportVersion` 1 and 2 and refuse other versions by naming them. Return `verified`, `label` (`schedule` or `plain_export`), `workspaceId`, `scheduleName`, `createdAt`, `collections`, `pageCount` and `attachmentCount`. Refusals throw errors that map to `archive_changed` (422), `archive_limit` (413) and `archive_missing` (422). Write nothing to the database
- [ ] T076 [P] [US3] Create `server/commands/backupArchiveVerifier.test.ts` with generated fixture archives in memory: an altered page fails, a changed signature file fails, a file missing from the manifest fails, a manifest entry missing from the zip fails, an entry-count limit stops reading, an unknown `exportVersion` is refused, and a plain export passes with the `plain_export` label. Confirm nothing is written to the database
- [ ] T077 [US3] Create `server/commands/backupArchiveLister.ts`: list the archives under a destination's schedule folder newest first, read each archive's metadata to enforce FR-036, omit archives the caller cannot read and return the omitted count. Bound the number of archive reads for non-admin callers per request. Retention deletes are never listed (`contracts/backups-api.md` `backupArchives.list`)
- [ ] T078 [P] [US3] Create `server/commands/backupArchiveLister.test.ts` covering newest-first order, omitted archives with the count, and the bounded reads for a manager
- [ ] T079 [US3] Create `server/routes/api/backupArchives/schema.ts` and `server/routes/api/backupArchives/index.ts` with `backupArchives.list` and `backupArchives.verify` for destination paths (the upload source is added in US5). Map errors to the statuses in the contract

### In-place restore

- [ ] T080 [US3] Create `server/commands/backupRestorer.ts` for `mode: in_place`: check the policies in order (read every collection in the archive, then manage the target collection, FR-036 and FR-037), run verification first, and refuse with 422 `cross_workspace` when any archived page `id` already exists under another team, before any write (FR-025). Create the restore `BackupRun` (`type` restore, `targetCollectionId`, `verified`, `sourceLabel`) in a transaction and enqueue after commit. A second in-place restore for the same collection returns 409 through the partial unique index. Emit `backup_runs.restore` with the mode, source and target but no secret
- [ ] T081 [P] [US3] Create `server/commands/backupRestorer.test.ts` covering the policy order, cross-workspace refusal with no row changed, a failed verification that writes nothing and records a `failed` run with `verified = false`, and the 409 for a second concurrent restore
- [ ] T082 [US3] Create `server/commands/backupInPlacePageRestorer.ts`: match pages by archived `id`. A live page gets the archived title, content, icon and position as a new revision through `documentUpdater` and the document move command, so notifications, search and collaboration behave as for an ordinary edit (FR-030). Apply content by normalizing with `withTrailingNode`, applying it with `DocumentHelper.applyToState` and reading the existing state under a row lock held until save (AGENTS). A trashed page has `deletedAt` cleared. A permanently deleted page is recreated with its archived `id` and `urlId`, and a `urlId` that collides with a live page is refused. A page in another collection is moved back to the target at its archived position. Pages not in the archive are untouched (FR-024). Work in batches, one transaction per batch
- [ ] T083 [P] [US3] Create `server/commands/backupInPlacePageRestorer.test.ts` that reloads the documents from the database and decodes state: a live page update creates one revision holding the archived content, a trashed page is restored, a permanently deleted page keeps its id and `urlId`, a moved page returns to the target, a page created after the archive is unchanged, and the trailing paragraph is present after replacement
- [ ] T084 [US3] Create `server/commands/backupAttachmentRestorer.ts`: an archived attachment whose `id` exists in the same team is linked and not uploaded again (FR-026). A missing one is created from the archive file with `attachmentCreator` under a new id, and the references in the restored documents are rewritten using the approach in `JSONAPIImportTask` (research R8). With "Include attachments" off, existing attachments are left untouched
- [ ] T085 [P] [US3] Create `server/commands/backupAttachmentRestorer.test.ts` covering reuse of an existing attachment with no upload, an upload of a missing attachment with a rewritten reference, and untouched attachments when the archive has none
- [ ] T086 [US3] Create `server/queues/tasks/BackupRestoreTask.ts` (a `BaseTask`) for the in-place mode: reload the run under a row lock, run verification again before writing, call the page restorer and attachment restorer per batch, update `progress` (`pagesRestored`, `pagesTotal`, `attachmentsRestored`, `attachmentsTotal`) after each batch, and finish with state `complete` and a summary. On failure after writes started, set state `failed`, keep `progress` and set `error`. Never mark a completed task as errored. Cite `data-model.md` `BackupRun.progress`, `BackupRun.state`, `BackupRun.error`, `BackupRun.targetCollectionId`
- [ ] T087 [P] [US3] Create `server/queues/tasks/BackupRestoreTask.test.ts` with mocked storage: a tampered archive writes nothing (SC-006), a mid-restore failure keeps progress and state `failed`, and a completed restore keeps state `complete`
- [ ] T088 [US3] Register `BackupRestoreTask` in `server/queues/tasks/index.ts`
- [ ] T089 [US3] Create `server/routes/api/backupRestores/schema.ts` and `server/routes/api/backupRestores/index.ts` with `backupRestores.create` for `mode: in_place` and `source: {destinationId, path}`, returning 202 with the run. The new-collection mode is added in US5. Create `server/routes/api/backupRestores/index.test.ts` covering 403 for a non-manager of the target, 422 for a tampered archive and 409 for a second restore
- [ ] T090 [US3] Add the run presenter's restore fields (`progress`, `verified`, `sourceLabel`) to `server/presenters/backupRun.ts` and create `server/routes/api/backupRuns/index.ts` with `backupRuns.info` for restores (`contracts/backups-api.md` Runs)

### Client

- [ ] T091 [P] [US3] Create `app/stores/BackupRunsStore.ts` with `CoalescedFetch` for run info, polled while a restore is running
- [ ] T092 [US3] Create `app/components/BackupRestoreDialog.tsx` with the archive list from a destination (newest first), the in-place mode with a target collection that defaults to the archive's collection when it still exists, a progress view (pages and attachments restored) and a summary with a link to the collection (FR-029). Add an entry point from the Backups page in `app/scenes/Settings/Backups.tsx`

**Checkpoint**: User Story 3 works on its own. In-place restore keeps addresses and links and refuses tampered archives

---

## Phase 6: User Story 4 - Practice groups run their own backups (Priority: P2)

**Goal**: Collection managers can add destinations and create schedules for collections they manage when the workspace allows it. Any manager of a schedule's collections can run and edit it. Schedules survive their creator leaving.

**Independent Test**: A non-admin manager adds a destination and a schedule for their collection. A second manager of that collection edits and runs it. The creator leaves and the schedule still runs. Turning the toggle off stops the manager creating destinations and schedules.

- [ ] T093 [US4] Edit `server/commands/teamUpdater.ts` so that only admins can change `TeamPreference.CollectionManagersCanManageBackups` (FR-032, default on). Add the toggle to the Backups settings page for admins only in `app/scenes/Settings/Backups.tsx`
- [ ] T094 [P] [US4] Extend `server/commands/teamUpdater.test.ts` to cover a non-admin changing the toggle (refused) and an admin changing it
- [ ] T095 [US4] Enforce the toggle for collection managers in `server/commands/backupDestinationCreator.ts` and `server/commands/backupScheduleCreator.ts`, and in the policy from T023, so that both are refused when it is off (FR-033, FR-035)
- [ ] T096 [P] [US4] Extend `server/policies/backup.test.ts` with the toggle-off matrix and the rule that a manager of A and B can edit, pause, run and delete a schedule that has collections A and B (User Story 4 scenario 2)
- [ ] T097 [US4] Ensure a schedule keeps running after its creator leaves: `createdById` becomes null through `ON DELETE SET NULL`, and the dispatcher and run task never read the creator's session (FR-010, FR-041). Add a test in `server/queues/tasks/BackupScheduleDispatchTask.test.ts` that a schedule with a null creator still runs
- [ ] T098 [P] [US4] Add a test in `server/routes/api/backupSchedules/index.test.ts` that a manager removed from a collection loses edit and run rights, while the schedule continues to be dispatched (User Story 4 edge case)
- [ ] T099 [US4] Handle permanent deletion of a collection that a schedule lists. Remove the id from `collectionIds`, and if the schedule has no collections left, pause it and notify its creator and workspace admins. Locate the existing permanent-delete path for collections and hook here, not in a route. Record the choice in the spec's Assumptions note if it differs (data-model.md Relationships, to confirm in tasks)
- [ ] T100 [P] [US4] Add a test for T099 in `server/commands/collectionPermanentDeleter.test.ts` or the nearest existing collection-deletion test file, checking the id is removed and an emptied schedule is paused

**Checkpoint**: User Story 4 works on its own. Collection managers can run backups for their collections within the toggle

---

## Phase 7: User Story 5 - Restore as a new collection, upload an archive, and detect tampering (Priority: P2)

**Goal**: A member who can create collections restores an archive as a new collection, or uploads an archive (including a plain JSON export). Tampered archives are refused before any write, and plain exports are labelled.

**Independent Test**: Restore an untouched archive as a new collection (new identifiers). Restore an altered archive (refused, nothing changes). Restore a plain export zip (works, labelled "Created outside Scheduled Backups", not verified).

- [ ] T101 [US5] Create the upload path in `server/routes/api/backupArchives/index.ts` for `backupArchives.upload`: reuse the existing presigned file upload used by JSON import, return `uploadId`, `url`, `headers` and `expiresAt`, refuse a size above `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE` with 413, and permit members who can create collections. Delete the upload after use or on expiry. Add the upload schema to `server/routes/api/backupArchives/schema.ts`
- [ ] T102 [P] [US5] Create `server/routes/api/backupArchives/index.test.ts` covering the upload size refusal, a member without create rights refused, and `backupArchives.verify` accepting `{uploadId}` as a source
- [ ] T103 [US5] Extend `server/commands/backupRestorer.ts` for `mode: new_collection` and `source: {uploadId}`: require the create-collection policy plus read access to every collection in the archive (FR-036), run verification first, and record `sourceLabel` (`schedule`, `upload` or `plain_export`) and `verified` on the run. Refuse a signature mismatch before any write (User Story 5 scenario 4). Cross-workspace archives are allowed here because new identifiers are created (spec Assumptions)
- [ ] T104 [P] [US5] Extend `server/commands/backupRestorer.test.ts` for the new-collection path: refused policy, refused tampered upload with nothing created, and a plain export recorded with `verified = false` and `sourceLabel` `plain_export`
- [ ] T105 [US5] Extend `server/queues/tasks/BackupRestoreTask.ts` with the new-collection branch that delegates a verified archive to the existing `server/queues/tasks/JSONAPIImportTask.ts` pipeline, creating new identifiers as the JSON import does (research R7). Make the minimal input change needed so `JSONAPIImportTask` reads from the verified archive without changing its observable behaviour
- [ ] T106 [P] [US5] Extend `server/queues/tasks/BackupRestoreTask.test.ts` with an untouched archive restored as a new collection that has new page identifiers, and a plain export whose run is labelled "Created outside Scheduled Backups"
- [ ] T107 [US5] Add the new-collection mode and the upload source to `server/routes/api/backupRestores/schema.ts` and `server/routes/api/backupRestores/index.ts`, and extend `server/routes/api/backupRestores/index.test.ts` with a 422 for a signature mismatch and a 422 `archive_changed` message
- [ ] T108 [US5] Extend `app/components/BackupRestoreDialog.tsx` with "Upload archive", the "Restore as new collection" mode, the "Created outside Scheduled Backups" label for plain exports, and the refusal message "This archive was changed after it was created"

**Checkpoint**: User Story 5 works on its own. Upload and new-collection restore are verified before writing

---

## Phase 8: User Story 6 - See when a collection was last backed up and what happened to runs (Priority: P3)

**Goal**: Members see "Last backed up" on a collection's Overview. Admins and schedule managers see 90 days of run history. The creator and admins are notified after three consecutive failures.

**Independent Test**: Run a schedule successfully and confirm the timestamp appears on the collection Overview. Cause three consecutive failures and confirm the creator and admins are notified by email and in the app.

- [ ] T109 [US6] Add `lastBackedUpAt` to `server/presenters/collection.ts` (visible to anyone who can view the collection) and register nothing new in `server/presenters/index.ts`
- [ ] T110 [US6] Edit `app/scenes/Collection/components/Overview.tsx` to show "Last backed up" with a relative time when `lastBackedUpAt` is set, for every viewer of the collection (FR-038, User Story 6 scenario 1)
- [ ] T111 [US6] Extend `server/routes/api/backupRuns/index.ts` with `backupRuns.list` (optional `scheduleId`, `type`, `limit` and `offset`) that returns only runs started in the last 90 days (FR-014), and create `server/routes/api/backupRuns/schema.ts`. Visible to admins and to managers of a collection in the schedule
- [ ] T112 [P] [US6] Create `server/routes/api/backupRuns/index.test.ts` covering a run older than 90 days not returned, a viewer refused and a manager of a schedule collection allowed
- [ ] T113 [US6] Create `server/queues/tasks/CleanupOldBackupRunsTask.ts` as a daily `CronTask` modelled on `CleanupOldImportsTask`, deleting runs with `startedAt` older than 90 days. It never deletes archives in destinations (`data-model.md` Retention of run history). Register it in `server/queues/tasks/index.ts`
- [ ] T114 [P] [US6] Create `server/queues/tasks/CleanupOldBackupRunsTask.test.ts` covering deletion past 90 days, retention of recent runs, and no call to the storage client
- [ ] T115 [US6] Create `server/queues/processors/BackupNotificationsProcessor.ts` that sends the failure notice exactly once when `consecutiveFailures` reaches 3 (research R14), to the schedule's creator and all workspace admins, both by email and as an in-app `BackupScheduleFailed` notification. Invoke it from the failure path of `BackupScheduleRunTask` after commit
- [ ] T116 [US6] Create `server/emails/templates/BackupScheduleFailedEmail.tsx` following `ExportFailureEmail.tsx`. Its `beforeSend` reloads each recipient and returns false when the recipient is missing, has left the workspace or has unsubscribed, as `AGENTS.md` requires
- [ ] T117 [P] [US6] Create `server/queues/processors/BackupNotificationsProcessor.test.ts` and an email template test that calls the template send path directly and asserts the mailer is not called for an unsubscribed recipient
- [ ] T118 [US6] Create `app/scenes/Settings/BackupRunHistory.tsx` showing start time, duration, archive path, size, outcome and `verified`/`sourceLabel` for the last 90 days, for admins and schedule managers. Extend `app/stores/BackupRunsStore.ts` to load it with `CoalescedFetch`. Show it from each schedule row in `app/scenes/Settings/Backups.tsx`

**Checkpoint**: User Story 6 works on its own. Visibility and alerts are in place

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Rollout, observability, safety checks and end-to-end verification across stories

- [ ] T119 Wire the plan gate for `PlanFeature.HourlyBackups` and `PlanFeature.ScheduledBackups` in the cloud plan mapping. Confirm the data source first (research R11: `PlanHelper.defaultPlan` currently returns the default plan), then gate on `Team.entitlements`. Apply the `BACKUP_BETA_TEAM_IDS` allowlist on cloud and grant both features to all teams on self-hosted (FR-039)
- [ ] T120 [P] Record the metrics for run outcome, run duration, archive size and restore duration through `server/logging/Metrics.ts` in `BackupScheduleRunTask.ts` and `BackupRestoreTask.ts` (FR-043)
- [ ] T121 [P] Add a test that secrets never appear in audit events, error reports or logs: a credential value passes through the destination create, update and check paths, and the captured payloads contain none of it. Verify the sanitization of error-report extras covers the credential keys (`AGENTS.md` log sanitization)
- [ ] T122 [P] Record the operator guidance (the `SECRET_KEY` rotation caveat for credentials and signatures, the roughly 20 GB of free temporary disk the worker needs, the `BACKUP_MAX_ARCHIVE_SIZE` raise for large workspaces, and the `BACKUP_ENABLED` switch) in an existing documentation location. Do not create a new `.md` file (`AGENTS.md`)
- [ ] T123 Review the new routes and commands for the `AGENTS.md` rules: slug-to-id resolution (no slug is accepted, so confirm this), policy checks before data access, thin routes, and JSDoc on every exported function and class
- [ ] T124 Run `yarn lint`, `yarn format` and `yarn tsc`, and fix the findings in the files this feature touches
- [ ] T125 Run the feature's unit tests with `yarn test server/commands/backup`, `yarn test server/queues/tasks/Backup`, `yarn test server/utils/backup`, `yarn test server/routes/api/backup`, `yarn test server/policies/backup`, `yarn test shared/utils/backupFolder` and `yarn test app/stores/BackupSchedulesStore`, and fix any failures
- [ ] T126 Run the quickstart scenarios 1 to 7 in `specs/001-scheduled-backups/quickstart.md` end to end with the `verify-outline` workflow against MinIO, and attach the screenshots and traces for scenarios 1, 4 and 5

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 must run before T004. T003 can run at any time
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories. T004 and T005 come first, then the models, helpers and types can run in parallel. T023 depends on T020
- **User Stories (Phase 3+)**: All depend on Foundational
- **Polish (Phase 9)**: Depends on the stories it touches being complete

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent
- **US2 (P1)**: Starts after Foundational. Uses the destinations from US1 at runtime, and its tests use the in-memory storage client, so it does not wait for US1 to finish
- **US3 (P1)**: Starts after Foundational and needs the archive format written by US2 (T046) for end-to-end tests. Its verifier (T075) can be built from the contract alone
- **US4 (P2)**: Depends on US1 and US2 commands, because it changes their checks
- **US5 (P2)**: Depends on US3 (restorer, task and verifier)
- **US6 (P3)**: Depends on US2 runs and on the failure path of T056

### Within Each User Story

- Tests come after the code they cover in each story, and they must pass before the checkpoint
- Models before commands, commands before tasks, tasks before routes, routes before client
- A story is complete at its checkpoint before the next priority starts, unless the team runs stories in parallel

### Parallel Opportunities

- All Setup and Foundational tasks marked [P] can run in parallel once T004 and T005 are done
- Within each story, tasks marked [P] touch different files and can run in parallel
- Tasks that edit the same file are not marked [P] and run in order. Examples: `server/routes/api/index.ts` (T039, T067), `server/queues/tasks/index.ts` (T063, T088, T113), `server/commands/backupRestorer.ts` (T080, T103), `server/queues/tasks/BackupRestoreTask.ts` (T086, T105)

---

## Parallel Example: User Story 2

```bash
# Tests and independent commands that touch different files:
Task: "T047 Create server/commands/backupArchiveWriter.test.ts"
Task: "T049 Create server/commands/backupScheduleCreator.test.ts"
Task: "T053 Create server/commands/backupRetentionApplier.test.ts"
Task: "T058 Create server/queues/tasks/BackupScheduleDispatchTask.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 and User Story 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1 (destinations and the connection check)
4. Complete Phase 4: User Story 2 (scheduled archives and retention)
5. **STOP and VALIDATE** with quickstart scenarios 1 and 2
6. Deploy or demo the MVP. Restore (User Story 3) is also P1 and follows immediately

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. Add User Story 1: connect and check destinations
3. Add User Story 2: scheduled archives, retention and history
4. Add User Story 3: in-place restore, the main value for the "broken links" complaint
5. Add User Story 4: collection-manager ownership
6. Add User Story 5: new-collection restore, upload and plain exports
7. Add User Story 6: visibility, run history and alerts
8. Polish: rollout, metrics, operator guidance and verification

---

## Notes

- [P] tasks touch different files and have no dependency on unfinished tasks
- [Story] labels map each task to its user story for traceability
- Field citations use the form `data-model.md` `Entity.field`
- Decisions taken without a reviewer, recorded here:
  - Test tasks are included because the plan and `AGENTS.md` require them, even though the spec does not ask for TDD
  - `backupArchiveVerifier.ts`, `backupArchiveLister.ts`, `backupInPlacePageRestorer.ts` and `backupAttachmentRestorer.ts` are added beyond the plan's file list to keep each command focused. They follow the plan's rule that business logic lives in commands
  - `ErrorTimedOutBackupRunsTask` is placed in US2, because a stuck run blocks the one-run rule (FR-012)
  - `BACKUP_BETA_TEAM_IDS` is added as the beta allowlist (research R11) beside the four settings in the plan
  - Collection permanent deletion handling (T099) follows the data-model edge case and is marked "to confirm in tasks"; it is implemented as the default reading
  - No new Markdown file is created for the operator guidance (T122), because `AGENTS.md` forbids new `.md` files outside `specs/`
