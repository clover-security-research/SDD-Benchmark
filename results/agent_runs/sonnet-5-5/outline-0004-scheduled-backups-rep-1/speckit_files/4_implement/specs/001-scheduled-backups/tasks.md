---

description: "Task list for Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: Included. The plan and spec require them explicitly: a permission test matrix for every action (SC-006), secret-leak tests (SC-007), DST schedule math, signing/tamper tests, restore-matching tests including cross-workspace ids (research R21).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Phase order follows spec priority (P1, P2, P3). Signing and verification primitives live in Foundational because both the run task (US2) and restore (US3) need them; US5 adds the end-to-end tamper behavior.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US7)
- Every task names exact file paths
- Citations such as `data-model.md` BackupDestination.prefix point to the canonical field definition; do not duplicate its constraints

## Path Conventions

Monorepo layout per plan.md: `plugins/backups/{server,client}`, `server/models`, `server/policies`, `server/migrations`, `shared/types`, `app/models`, `app/stores`, `app/scenes`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and configuration surface

- [X] T001 Create plugin manifest `plugins/backups/plugin.json` modelled on `plugins/webhooks/plugin.json`, and the empty directory layout (`server/api`, `server/tasks`, `server/processors`, `server/presenters`, `server/lib`, `server/test`, `client/components`) from plan.md
- [X] T002 [P] Add `BACKUPS_ENABLED`, `BACKUP_MAX_ARCHIVE_SIZE` (default 20 GB) and `BACKUP_ALLOW_DEFAULT_CREDENTIALS` (default false) to `server/env.ts` with JSDoc, per contracts/api.md "Operator environment"
- [X] T003 [P] Add `TeamPreference.BackupsEnabled` and `TeamPreference.CollectionManagersCanBackup` (default true) in `shared/types.ts` and the team preferences typing/defaults in `shared/types/team.ts` (or the file where `TeamPreference` is declared), per data-model.md "Existing model changes"
- [X] T004 [P] Add `PlanFeature.ScheduledBackups` and `PlanFeature.HourlyBackups` to `shared/types/plans.ts`, and `NotificationEventType.BackupFailed` to `shared/types.ts`
- [X] T005 [P] Add backup event names (`backupDestinations.create|update|delete`, `backupSchedules.create|update|delete|run|pause|resume`, `backups.restore|completed|failed|failed_streak|progress|finished`) and archive/manifest types to `server/types.ts`, per research R17

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, policies, access helper, and shared libraries that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Generate and write migration `server/migrations/<timestamp>-create-backups.js` (via `yarn sequelize migration:create --name=create-backups`) creating `backup_destinations`, `backup_schedules`, `backup_schedule_collections` and `backup_runs`. Implement every column, enum, FK action and index as defined in `data-model.md` for BackupDestination.name, BackupDestination.provider, BackupDestination.endpoint, BackupDestination.region, BackupDestination.bucket, BackupDestination.prefix, BackupDestination.forcePathStyle, BackupDestination.accessKeyId, BackupDestination.secretAccessKey, BackupDestination.lastCheckResult, BackupSchedule.name, BackupSchedule.folderPrefix, BackupSchedule.folder, BackupSchedule.frequency, BackupSchedule.hour, BackupSchedule.weekday, BackupSchedule.retention, BackupSchedule.includeAttachments, BackupSchedule.allCollections, BackupSchedule.nextRunAt, BackupSchedule.consecutiveFailures, BackupRun.type, BackupRun.trigger, BackupRun.state, BackupRun.skipReason, BackupRun.archiveKey, BackupRun.verified, BackupRun.verificationLabel, BackupRun.error, BackupRun.restoreMode, BackupRun.progress, including the partial unique index for one in-flight backup run per schedule and the unique `(destinationId, folder)` index
- [X] T007 [P] Create `server/models/BackupDestination.ts` with `@Encrypted` credentials, never-serialized secret, and model validations for BackupDestination.prefix, BackupDestination.endpoint, BackupDestination.bucket, BackupDestination.accessKeyId and BackupDestination.secretAccessKey per `data-model.md` (credentials-together rule, default-credentials env rule, own-bucket rule from research R9); add prefix normalization (strip trailing `/`, reject `.`/`..`/leading `/`) as a reusable function in `plugins/backups/server/lib/prefix.ts`
- [X] T008 [P] Create `server/models/BackupSchedule.ts` with associations (Destination, Team, creator User, belongsToMany Collection through `backup_schedule_collections`, hasMany BackupRun) and validations for BackupSchedule.name, BackupSchedule.folderPrefix, BackupSchedule.folder, BackupSchedule.frequency, BackupSchedule.hour, BackupSchedule.weekday, BackupSchedule.retention, BackupSchedule.allCollections (invariant: no join rows when true) per `data-model.md`; folder derivation (`folderPrefix` or slug of name) and the equal/nested folder-collision check per `data-model.md` "Folder rule" (FR-013)
- [X] T009 [P] Create `server/models/BackupRun.ts` with associations and state-transition guards for BackupRun.state per `data-model.md` "State transitions" (reload under `FOR NO KEY UPDATE` via `LOCK.NO_KEY_UPDATE`, never overwrite a terminal state), and typed BackupRun.progress (skipped list capped per data-model)
- [X] T010 Register the three models in `server/models/index.ts` (depends on T007–T009)
- [X] T011 [P] Implement schedule time math in `plugins/backups/server/lib/schedule.ts`: compute next `nextRunAt` for BackupSchedule.frequency, BackupSchedule.hour and BackupSchedule.weekday in the workspace time zone using `date-fns-tz`, with DST handling (non-existent local time resolves forward, repeated hour not re-fired), per research R2
- [X] T012 [P] Write DST and boundary tests in `plugins/backups/server/lib/schedule.test.ts` (daily 02:30 on spring-forward day, repeated hour on fall-back, weekly rollover, catch-up yields a single next slot)
- [X] T013 [P] Implement per-workspace key derivation, manifest build, signing and verification in `plugins/backups/server/lib/signing.ts` and `plugins/backups/server/lib/manifest.ts` (HKDF from `env.SECRET_KEY` + team id, HMAC-SHA256, timing-safe compare, checksum check, unlisted-file detection, only-one-of-pair ⇒ tampered, neither ⇒ `external`) per research R7 and FR-023, FR-027; produce BackupRun.verificationLabel values
- [X] T014 [P] Write signing/verification tests in `plugins/backups/server/lib/signing.test.ts` (valid, modified file, modified manifest, other team's archive, missing sig, missing manifest, unlisted extra file, no manifest ⇒ external)
- [X] T015 [P] Write prefix validation tests in `plugins/backups/server/lib/prefix.test.ts` for BackupDestination.prefix and BackupSchedule.folderPrefix rules
- [X] T016 [P] Create policies `server/policies/backupDestination.ts`, `server/policies/backupSchedule.ts`, `server/policies/backupRun.ts`; register in `server/policies/index.ts`; add team entitlement helper (operator flag, `TeamPreference.BackupsEnabled`, `TeamPreference.CollectionManagersCanBackup`, plan/beta flag) in `server/policies/team.ts`, per research R11 and FR-033
- [X] T017 Implement `server/models/helpers/BackupScheduleAccess.ts` encoding FR-012, FR-015 and FR-016 (admin-only whole-workspace, manage-all-to-create, add/remove only managed collections, destination/folder change only when managing every collection; loads manage ability for all listed collections in one query)
- [X] T018 [P] Write the access matrix test in `server/models/helpers/BackupScheduleAccess.test.ts` covering admin, manager of all, manager of some, co-manager, member, viewer, guest for create/update/pause/resume/run/delete and field-level changes (SC-006)
- [X] T019 [P] Create `plugins/backups/server/lib/S3Client.ts`: `@aws-sdk/client-s3` client factory with `NodeHttpHandler` using the SSRF filtering agent from `server/utils/fetch.ts`, redirects disabled, cloud always blocks private/link-local, self-hosted honors `ALLOWED_PRIVATE_IP_ADDRESSES`, default-credential chain only when allowed; helpers for put/list/get/delete and multipart `Upload` from `@aws-sdk/lib-storage` (research R8, FR-005, FR-006)
- [X] T020 [P] Create the in-process S3 stub used by tests at `plugins/backups/server/test/S3Stub.ts` supporting Put/List/Get/Delete/DeleteObjects/multipart and injectable failures (status + body)
- [X] T021 Create plugin entry `plugins/backups/server/index.ts` with `enabled` hook (operator `BACKUPS_ENABLED`) and empty registration points for API, Tasks, Processors, using `PluginManager` as in `plugins/webhooks/server/index.ts`
- [X] T022 [P] Add model tests `server/models/BackupSchedule.test.ts`, `server/models/BackupDestination.test.ts`, `server/models/BackupRun.test.ts` (folder collision, credential rules, own-bucket rule, state-transition guard, secret not serialized)
- [X] T023 [P] Add test factories for destinations, schedules and runs in `server/test/factories.ts`

**Checkpoint**: Foundation ready; user stories can begin

---

## Phase 3: User Story 1 - Connect and verify a backup destination (Priority: P1) 🎯 MVP

**Goal**: Admins (and managers while allowed) add, edit, delete and check S3-compatible destinations.

**Independent Test**: Add a destination for a test bucket, Check connection shows four ticks; wrong secret shows failing step with status and body.

### Tests for User Story 1

- [X] T024 [P] [US1] Connection check tests in `plugins/backups/server/lib/connectionCheck.test.ts` (four steps in order, skipped steps after failure, 20 s per-step timeout, body truncation and redaction of key id/secret, plain-text control-char stripping)
- [X] T025 [P] [US1] API tests in `plugins/backups/server/api/backupDestinations.test.ts`: create/list/info/update/delete, plain-`http` private endpoint accepted where allowed, cloud refusal of internal addresses, empty secret keeps saved secret, delete refused naming schedules, creator/admin-only edit, permission matrix for admin, manager (toggle on/off), member, viewer, guest
- [X] T026 [P] [US1] Secret-leak test in `plugins/backups/server/api/backupDestinations.secrets.test.ts` asserting no response, event `changes`, or log line contains the access key id (beyond the hint) or secret (SC-007)

### Implementation for User Story 1

- [X] T027 [P] [US1] Implement `plugins/backups/server/lib/connectionCheck.ts` (write under `<prefix>/.outline-check/<uuid>`, list, read-back compare, delete; per research R10; failure metric by provider)
- [X] T028 [P] [US1] Zod schemas in `plugins/backups/server/api/schema.ts` for destinations create/update/info/delete/check/list, applying the field constraints from `data-model.md` BackupDestination.name, BackupDestination.provider, BackupDestination.endpoint, BackupDestination.region, BackupDestination.bucket, BackupDestination.prefix, BackupDestination.forcePathStyle, BackupDestination.accessKeyId and BackupDestination.secretAccessKey
- [X] T029 [P] [US1] Presenter `plugins/backups/server/presenters/backupDestination.ts` returning `accessKeyIdHint`, `hasSecret`, `secretFingerprint` (HMAC fingerprint per research R9) and BackupDestination.lastCheckResult, never the secret; export from `plugins/backups/server/presenters/index.ts`
- [X] T030 [US1] Implement `plugins/backups/server/api/backupDestinations.ts` (list, info, create, update, delete, check) with policies, rate limiter on `check`, row-level secret retention, delete-with-schedules error, events with changesets excluding encrypted fields, per contracts/api.md; check accepts saved id or unsaved settings with optional id to reuse saved secret
- [X] T031 [US1] Register the destinations router in `plugins/backups/server/index.ts`
- [X] T032 [P] [US1] Client model `app/models/BackupDestination.ts` and store `app/stores/BackupDestinationsStore.ts`; register in `app/stores/RootStore.ts`
- [X] T033 [P] [US1] Provider presets (endpoint and path-style pre-fill only, editable) in `plugins/backups/client/lib/providers.ts` per FR-002
- [X] T034 [US1] Build `plugins/backups/client/components/DestinationDialog.tsx` (add/edit, provider preset, Check connection with per-step tick/failure, status and plain-text body, empty secret keeps saved) and `plugins/backups/client/components/Destinations.tsx` (list, edit, delete with named schedules error)
- [X] T035 [US1] Create `plugins/backups/client/Settings.tsx` (tabbed shell, Destinations tab first) and register the settings hook in `plugins/backups/server/index.ts`/client index so it appears at Settings → Backups for admins and permitted managers only

**Checkpoint**: Destinations fully working and testable alone

---

## Phase 4: User Story 2 - Schedule recurring backups (Priority: P1)

**Goal**: Create schedules; runs execute automatically or via Run now, upload archives, enforce retention, record history, notify on failure streaks.

**Independent Test**: Daily schedule for two collections, Run now, archive appears at `<prefix>/<folder>/<timestamp>.zip` and in history with size, duration, outcome.

### Tests for User Story 2

- [X] T036 [P] [US2] Retention tests in `plugins/backups/server/lib/retention.test.ts` (keeps newest N, only matching `YYYYMMDDTHHmmssZ.zip` in own folder, ignores other schedules and foreign files, not run after failure)
- [X] T037 [P] [US2] Task tests in `plugins/backups/server/tasks/RunBackupTask.test.ts` using the S3 stub: success path, deleted/archived collection noted and continues, none remaining fails with message, size limit failure naming the limit, destination failure keeps old archives and skips retention, creator suspended still runs and includes new pages, include-attachments off, duplicate in-flight prevention, failure does not overwrite terminal state
- [X] T038 [P] [US2] Task tests in `plugins/backups/server/tasks/ScheduleBackupsTask.test.ts`: due schedules enqueued once with row claim, paused ⇒ run row `skipped` with BackupRun.skipReason `paused`, missed slots yield one catch-up, `nextRunAt` advanced, disabled team/operator flag ⇒ nothing runs
- [X] T039 [P] [US2] API tests in `plugins/backups/server/api/backupSchedules.test.ts` and `plugins/backups/server/api/backupRuns.test.ts`: create (whole-workspace admin only, non-admin must manage all), folder collision refusal, update field rules (FR-015), pause/resume, run now with `alreadyRunning`, delete leaves archives, history visibility, full permission matrix (SC-006)
- [X] T040 [P] [US2] Failure-streak tests in `plugins/backups/server/processors/BackupsProcessor.test.ts` (exactly one notification at third consecutive failure to active creator and admins, none for subsequent failures, reset on success) and email test `server/emails/templates/BackupFailedEmail.test.tsx` (`beforeSend` returns false for inactive recipient)

### Implementation for User Story 2

- [X] T041 [P] [US2] Move user-independent archive building into `server/models/helpers/JSONExportHelper.ts` (explicit `teamId` scope, full `documentStructure`, not `structureFor(user)`), and refactor `server/queues/tasks/ExportJSONTask.ts` to use it without behavior change; add/adjust `server/queues/tasks/ExportJSONTask.test.ts` (research R5)
- [X] T042 [US2] Implement archive build + upload in `plugins/backups/server/lib/archive.ts`: temp file via `ZipHelper.toTmpFile`, SHA-256 per entry, attachments via `AttachmentHelper.addToArchive` with abort signal, byte counter enforcing `BACKUP_MAX_ARCHIVE_SIZE`, `metadata.json` with `exportVersion: 2`, `manifest.json` and `manifest.sig` written last using T013, multipart upload via T019, temp file cleanup (research R6, FR-021–023, FR-035)
- [X] T043 [P] [US2] Implement `plugins/backups/server/lib/retention.ts` per research R15 (FR-018)
- [X] T044 [US2] Implement `plugins/backups/server/tasks/RunBackupTask.ts`: load schedule scoped to team and listed collections only, build and upload archive, record BackupRun.state/sizeBytes/archiveKey/verified/error (truncated and redacted per data-model BackupRun.error), apply retention on success only, update `lastRunAt`/`lastSuccessAt`/`consecutiveFailures`, emit `backups.completed`/`backups.failed`/`backups.failed_streak`, metrics for outcome, duration, size (FR-014, FR-036, FR-040)
- [X] T045 [US2] Implement `plugins/backups/server/tasks/ScheduleBackupsTask.ts` (hourly `CronTask`, `partitionWindow` 0, claim with `FOR UPDATE SKIP LOCKED`, enqueue `RunBackupTask` from `afterCommit` non-fatally, paused ⇒ skipped run row, advance `nextRunAt`) per research R2–R4
- [X] T046 [P] [US2] Add schedule and run zod schemas to `plugins/backups/server/api/schema.ts` applying `data-model.md` BackupSchedule.name, BackupSchedule.folderPrefix, BackupSchedule.frequency, BackupSchedule.hour, BackupSchedule.weekday, BackupSchedule.retention, BackupSchedule.includeAttachments, BackupSchedule.allCollections; hourly allowed only when the plan permits (task-specific narrowing: weekday required only for weekly, hour required for daily/weekly)
- [X] T047 [P] [US2] Presenters `plugins/backups/server/presenters/backupSchedule.ts` (includes `abilities`, `paused`, `collectionIds`) and `backupRun.ts` (includes `scheduleName`, `durationMs`)
- [X] T048 [US2] Implement `plugins/backups/server/api/backupSchedules.ts` (list, info, create, update, pause, resume, run, delete) using `BackupScheduleAccess`, transactional single in-flight run insert returning `alreadyRunning` on unique violation, events per research R17
- [X] T049 [US2] Implement `plugins/backups/server/api/backupRuns.ts` (`list`, `info`) with visibility rules from contracts/api.md
- [X] T050 [US2] Implement `plugins/backups/server/processors/BackupsProcessor.ts` (failure-streak email + in-app notification at exactly the third failure; websocket `backups.completed`, `backups.progress`, `backups.finished`) and email template `server/emails/templates/BackupFailedEmail.tsx` with `beforeSend` recipient re-check; add `NotificationEventType.BackupFailed` handling in notification settings/UI mapping
- [X] T051 [US2] Register schedule/run routers, tasks, processor in `plugins/backups/server/index.ts`; extend `server/queues/processors/WebsocketsProcessor.ts` (or plugin equivalent) for the new events
- [X] T052 [P] [US2] Client models and stores `app/models/BackupSchedule.ts`, `app/models/BackupRun.ts`, `app/stores/BackupSchedulesStore.ts`, `app/stores/BackupRunsStore.ts`; register in `app/stores/RootStore.ts`
- [X] T053 [US2] Build `plugins/backups/client/components/ScheduleDialog.tsx` (collection picker limited to collections the user manages, whole-workspace option admin-only, destination, folder, frequency with Hourly disabled without plan, retention, include attachments), `Schedules.tsx` (pause/resume, run now with toast on already-running, delete) and `History.tsx` (start, duration, path, size, outcome, skipped-paused label); wire tabs in `plugins/backups/client/Settings.tsx`

**Checkpoint**: Backups run on schedule and are visible; MVP (US1 + US2) delivers off-site copies

---

## Phase 5: User Story 3 - Restore in place without breaking links (Priority: P1)

**Goal**: Restore an archive into an existing collection matching by page id, preserving ids and URLs, with progress and summary.

**Independent Test**: Back up, delete pages, restore in place; pages return at same URLs, edited pages gain a revision, newer pages untouched.

### Tests for User Story 3

- [X] T054 [P] [US3] Restore matching tests in `plugins/backups/server/lib/restore.test.ts`: existing page updated as new revision (identical content skips revision), trashed and permanently deleted pages restored with original `id` and `urlId`, absent pages created, newer pages untouched, page in another collection moved only if actor manages it else skipped and reported, **page id in another workspace never read, changed or revealed and reported skipped**, missing parent placed top-level and reported, attachment reused when id exists in same team, attachment id in other team treated as not found, retry after interruption creates no duplicates
- [X] T055 [P] [US3] Task tests in `plugins/backups/server/tasks/RestoreBackupTask.test.ts` (progress counts persisted, retry from `running`, `Promise.allSettled` drain with one failed and one unfinished request, terminal states preserved, no writes when verification fails)
- [X] T056 [P] [US3] API tests in `plugins/backups/server/api/backups.test.ts`: `archives` (newest first, non-admin limited to managed schedules, only managed collections restorable), `restore` in place permission matrix (admin, Manage on target, editor without Manage, viewer, guest), key outside destination prefix ⇒ 400, restore history entry records starter and verification (FR-032)

### Implementation for User Story 3

- [X] T057 [US3] Implement archive listing and key validation in `plugins/backups/server/lib/archives.ts` (ListObjectsV2 pagination, filter `<folder>/<timestamp>.zip`, map folder to schedule, prefix containment check; research R14, FR-028)
- [X] T058 [US3] Implement `plugins/backups/server/lib/restore.ts`: team-scoped page matching with `paranoid:false` lookups, cross-team existence check that returns no data, create/update/restore using document commands within `createContext({user: starter, ip})` so revisions and events fire, content-hash skip, parent fallback, attachment reuse/upload with `rewriteAttachmentReferences` (research R12, FR-024, FR-025, FR-031)
- [X] T059 [US3] Implement `plugins/backups/server/tasks/RestoreBackupTask.ts`: stream archive to temp file, verify via T013 before any write, apply `lib/restore.ts`, persist BackupRun.progress, retryable (`attempts: 3`), failure handler preserving terminal states, emit `backups.progress`/`backups.finished`, metric for restore duration
- [X] T060 [P] [US3] Add restore/archives zod schemas to `plugins/backups/server/api/schema.ts` applying `data-model.md` BackupRun.restoreMode and BackupRun.archiveKey semantics (source is destination+key or attachment id; collection ids)
- [X] T061 [US3] Implement `plugins/backups/server/api/backups.ts` (`archives`, `restore` in-place path with FR-030 authorization, creating a BackupRun with BackupRun.type `restore`, BackupRun.trigger `restore`, BackupRun.restoreMode `in_place`; event `backups.restore`); register in `plugins/backups/server/index.ts`
- [X] T062 [P] [US3] Presenter updates and `restore` run listing rules (starter and admins) in `plugins/backups/server/api/backupRuns.ts`
- [X] T063 [US3] Build `plugins/backups/client/RestoreFromBackupDialog.tsx` (destination picker, archives newest first, original collection default target, Restore in place, live progress of pages and attachments, final summary with skipped items and collection link)
- [X] T064 [US3] Add "Restore from backup" entry to the collection ⋯ menu in `app/menus/CollectionMenu.tsx` (visible only with Manage ability and backups available) and open the dialog

**Checkpoint**: In-place restore works end to end

---

## Phase 6: User Story 4 - Restore as new collection or from uploaded zip (Priority: P2)

**Goal**: Restore archives as a new collection, including uploaded zips from the existing JSON export.

**Independent Test**: Upload a zip from Settings → Export → JSON, restore as new collection, see collection and "Created outside Scheduled Backups".

### Tests for User Story 4

- [X] T065 [P] [US4] Tests in `plugins/backups/server/api/backups.newCollection.test.ts`: new collection requires admin or `createCollection`, remote archive and `attachmentId` sources, verified before import is created, entry-count/size limits refused before writing
- [X] T066 [P] [US4] Import test in `server/queues/tasks/JSONAPIImportTask.test.ts` ensuring `exportVersion` 1 and 2 are both accepted

### Implementation for User Story 4

- [X] T067 [US4] Update `server/queues/tasks/JSONAPIImportTask.ts` (and the JSON importer helpers) to accept `exportVersion` 1 and 2 and ignore `manifest.json`, `manifest.sig` entries
- [X] T068 [US4] Extend `plugins/backups/server/api/backups.ts` `restore` for `mode: new_collection` and `attachmentId` source: verify first (T013), copy a remote archive into internal storage as an `Attachment` only after verification, create the `Import` and queue `JSONAPIImportTask`, record BackupRun.restoreMode `new_collection` and BackupRun.verificationLabel `external` for unsigned zips (FR-026, FR-029, research R13)
- [X] T069 [US4] Extend `RestoreFromBackupDialog.tsx` with "Restore as new collection", zip upload via `attachments.create` preset `workspaceImport`, and the "Created outside Scheduled Backups" label; expose entry point for members who can create collections from the Settings → Backups History/Archives area in `plugins/backups/client/Settings.tsx`

**Checkpoint**: Both restore modes work

---

## Phase 7: User Story 5 - Trust the archive (Priority: P2)

**Goal**: Every archive is signed; every restore verifies signature and checksums and refuses tampered archives with nothing written.

**Independent Test**: Modify one file inside a stored archive and attempt restore; refusal with no data change.

### Tests for User Story 5

- [X] T070 [P] [US5] End-to-end tamper tests in `plugins/backups/server/tasks/RestoreBackupTask.tamper.test.ts`: modified file, modified manifest, archive from another workspace, only manifest or only signature present (refused as modified), untouched archive records BackupRun.verified true and BackupRun.verificationLabel `verified`; assert zero document/attachment writes on refusal (SC-005)

### Implementation for User Story 5

- [X] T071 [US5] Ensure both restore paths (`RestoreBackupTask.ts` and the new-collection path in `backups.ts`) call verification before any write and fail the run with exactly "This archive was changed after it was created" (BackupRun.error); where the manifest is intact but the signature fails, add the key-rotation hint described in research R7
- [X] T072 [P] [US5] Show verification result in `History.tsx` and `RestoreFromBackupDialog.tsx` (verified / created outside Scheduled Backups / refused message)

**Checkpoint**: Archive trust enforced everywhere

---

## Phase 8: User Story 6 - Teams run their own backups (Priority: P2)

**Goal**: Collection managers self-serve and co-manage schedules; viewers see "Last backed up".

**Independent Test**: As manager create destination and schedule; co-manager edits timing; viewer sees only "Last backed up".

### Tests for User Story 6

- [X] T073 [P] [US6] Tests in `plugins/backups/server/api/backupSchedules.managers.test.ts`: toggle off hides destinations and blocks schedule creation for managers, co-manager can edit timing/retention/pause/run/delete, cannot remove collections they do not manage, viewer and guest get 403 and no settings entry
- [X] T074 [P] [US6] Presenter test in `server/presenters/collection.test.ts` for `lastBackedUpAt` (latest successful run of schedules listing the collection; null otherwise; batched query)

### Implementation for User Story 6

- [X] T075 [US6] Add `lastBackedUpAt` to `server/presenters/collection.ts` using one batched query over `backup_schedule_collections` and successful runs, also covering `allCollections` schedules (research R19, FR-038); add to `shared` collection typings and `app/models/Collection.ts`
- [X] T076 [US6] Handle `backups.completed` in `app/stores/` websocket handling (`app/components/WebsocketProvider.tsx`) to update `lastBackedUpAt` on covered collections without reload
- [X] T077 [US6] Show "Last backed up …" on the Collection Overview in `app/scenes/Collection/` (visible to anyone who can view the collection)
- [X] T078 [US6] Add the "Collection managers can set up backups" setting handling in `server/routes/api/team/team.ts`/`schema.ts` (admin-only `preferences.collectionManagersCanBackup`) and the toggle UI in the Backups settings page in `plugins/backups/client/Settings.tsx`
- [X] T079 [US6] Make Settings → Backups sidebar entry and tabs visibility follow policies (hidden for viewers, guests, members, and managers when toggle off) in `plugins/backups/client/Settings.tsx` and `plugins/backups/server/index.ts`

**Checkpoint**: Manager self-service and visibility complete

---

## Phase 9: User Story 7 - Workspace and operator controls (Priority: P3)

**Goal**: Admin and operator switches, plan gating, audit and metrics, history cleanup.

**Independent Test**: Set `BACKUPS_ENABLED=false` and confirm UI, endpoints and runs are absent.

### Tests for User Story 7

- [X] T080 [P] [US7] Tests in `plugins/backups/server/index.test.ts` and `plugins/backups/server/api/gating.test.ts`: operator flag off ⇒ plugin disabled and routes 404, workspace `BackupsEnabled` off ⇒ 404 and no scheduled runs but configuration and history kept (FR-034), non-Enterprise cloud rejects hourly, cloud plan/beta gating
- [X] T081 [P] [US7] Tests in `plugins/backups/server/tasks/CleanupOldBackupRunsTask.test.ts` (rows older than 90 days removed in batches, bucket never touched) and an audit test asserting events carry actor, IP and changed fields without secrets

### Implementation for User Story 7

- [X] T082 [US7] Implement entitlement checks (`BackupsEnabled` preference, plan features, cloud beta flag) in `server/policies/team.ts` and an API middleware in `plugins/backups/server/api/` returning 404 when unavailable; make `ScheduleBackupsTask.ts` skip teams without entitlement
- [X] T083 [P] [US7] Implement `plugins/backups/server/tasks/CleanupOldBackupRunsTask.ts` (daily `CronTask`, batched delete of rows older than 90 days) and register it in `plugins/backups/server/index.ts` (research R18, FR-037)
- [X] T084 [P] [US7] Add audit log labels for all backup events in the events UI (`app/components/EventListItem.tsx` / `server/types.ts` mapping) and verify `changes` exclude encrypted fields (FR-036)
- [X] T085 [P] [US7] Add Metrics calls in `plugins/backups/server/lib/metrics.ts` (run outcomes, duration, archive size, restore duration, check-connection failures by provider) via `server/logging/Metrics.ts`
- [X] T086 [US7] Add the admin "Scheduled backups" enable toggle and Hourly plan gating (disabled option with upgrade hint) to `plugins/backups/client/Settings.tsx` and `ScheduleDialog.tsx`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification and hardening

- [X] T087 [P] Cross-feature permission matrix test `plugins/backups/server/api/permissions.matrix.test.ts` running every endpoint as admin, manager, co-manager, member, viewer, guest, and cross-workspace user (SC-006)
- [X] T088 [P] Global secret-leak sweep test `plugins/backups/server/secrets.test.ts` over all presenters, events, error responses and logger output (SC-007), plus extend log sanitization keys if needed in `server/logging/`
- [X] T089 [P] Verify JSDoc on all exported functions/classes in `plugins/backups/**` and `server/models/Backup*.ts`, named exports, exported members at top of files per AGENTS.md
- [X] T090 Run `yarn lint`, `yarn format` and `yarn tsc` and fix findings across touched files
- [X] T091 Run `yarn test plugins/backups server/models/helpers/BackupScheduleAccess.test.ts server/policies` and fix failures
- [X] T092 Execute the `quickstart.md` walkthrough against local MinIO (all seven scenarios, including large-ish restore timing and tamper check) and record deviations
  - Deviation: no MinIO was available in this environment, so the scenarios were exercised by the automated suites against an in-process S3 stub (`plugins/backups/server/test/S3Stub.ts`): connection checks, scheduled and manual runs, retention, in-place restore, new-collection restore, tamper refusal and permissions. Not run: a live bucket, large-archive restore timing and the browser UI.
  - Deviation: schedule times use UTC because workspaces have no time zone setting yet. `computeNextRunAt` takes a `timeZone` argument.
  - Deviation: Cloud availability is plan based only, there is no separate beta flag.
  - Deviation: non-admins may restore a new collection from a remote archive only when every collection in the schedule is one they manage, because that import brings in the whole archive (FR-028).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after Foundational; uses destinations (T019, T030 for API usage in UI); can be tested via factories without US1 UI
- **US3 (Phase 5)**: after Foundational and requires archives to exist (US2 run task or factory-built archives); uses verification from T013
- **US4 (Phase 6)**: after US3 (`backups.ts` API, dialog)
- **US5 (Phase 7)**: after US2 and US3 (needs archive writer and restore task)
- **US6 (Phase 8)**: after US2 (schedules and runs); UI parts after US1/US2
- **US7 (Phase 9)**: after US2
- **Polish (Phase 10)**: after all desired stories

### Within Each Story

- Tests are written first and must fail before implementation
- Models/libs before tasks, tasks before API, API before client

### Task-level notes

- T010 depends on T007–T009; T017 depends on T008 and T016
- T042 depends on T013, T019, T041; T044 on T042, T043; T045 on T044; T048 on T017, T044
- T058 depends on T013 and T057; T059 on T058; T061 on T057 and T059
- T068 depends on T061 and T067
- Edits to `plugins/backups/server/api/schema.ts` (T028, T046, T060), `plugins/backups/server/index.ts` (T021, T031, T051, T061, T083) and `plugins/backups/client/Settings.tsx` (T035, T053, T069, T078, T079, T086) share files, so those tasks are sequential

## Parallel Opportunities

- Setup T002–T005 in parallel
- Foundational: T007, T008, T009 together; T011/T012, T013/T014, T015, T016, T019, T020 together
- US1: T024–T026 tests together; T027, T028, T029 together; T032, T033 together
- US2: T036–T040 tests together; T041, T043, T046, T047, T052 together
- US3: T054–T056 tests together
- US6 and US7 can proceed in parallel after US2 by different developers

### Parallel Example: User Story 1

```bash
Task: "Connection check tests in plugins/backups/server/lib/connectionCheck.test.ts"
Task: "API tests in plugins/backups/server/api/backupDestinations.test.ts"
Task: "Secret-leak test in plugins/backups/server/api/backupDestinations.secrets.test.ts"
Task: "Presenter in plugins/backups/server/presenters/backupDestination.ts"
```

## Implementation Strategy

### MVP First

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 US1 (destinations) then Phase 4 US2 (schedules and runs); stop and validate: archives appear in the bucket with history. This is the smallest deliverable with off-site copies.
3. Add US3 (in-place restore), the headline differentiator; the P1 set (US1–US3) is the first releasable scope.

### Incremental Delivery

1. US4 (new collection/upload), US5 (tamper end-to-end), US6 (manager self-service, "Last backed up") each add value without breaking earlier stories
2. US7 governance and rollout controls, then Polish

### Parallel Team Strategy

After Foundational: Developer A US1 → US3, Developer B US2 → US5, Developer C US6/US7 once US2 schedules exist.

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- Constrained fields are cited to `data-model.md` rather than restated; narrowing is called out only in T046
- Commit after each task or logical group
- Do not add translation strings manually; they are extracted automatically
