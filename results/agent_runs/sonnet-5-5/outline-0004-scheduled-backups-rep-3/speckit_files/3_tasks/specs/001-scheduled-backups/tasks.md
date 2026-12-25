---

description: "Task list for Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: Included. plan.md plans permission, tamper, SSRF and idempotency suites, and AGENTS.md requires tests for critical paths. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`. S3 is mocked at the `S3Client` boundary. Run a single file with `yarn test <path>`.

**Organization**: Tasks are grouped by user story. Field constraints are defined only in `data-model.md`. Tasks cite them as `data-model.md` `Entity.field`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: User story label (US1 to US7), used only in user story phases
- All new exported members need JSDoc, named exports and strict types (AGENTS.md)

## Path Conventions

Web application monorepo: `server/`, `app/`, `shared/` at the repository root.

---

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 [P] Create shared enums `BackupProvider`, `BackupFrequency`, `BackupRunType`, `BackupRunTrigger`, `BackupRunState`, `BackupCheckStep` and the `BackupCheckResult` interface in `shared/types/backups.ts`. Enum values come from `data-model.md` `BackupDestination.provider`, `BackupSchedule.frequency`, `BackupRun.type`, `BackupRun.trigger`, `BackupRun.state`.
- [ ] T002 [P] Add `TeamPreference.BackupsEnabled` (default false) and `TeamPreference.CollectionManagersCanBackup` (default true) to `shared/types/team.ts` and register the defaults and types in the team preferences definitions where `TeamPreference` is mapped. No migration is needed (JSONB).
- [ ] T003 [P] Add `BACKUP_ENABLED` (boolean, default true) and `BACKUP_MAX_ARCHIVE_SIZE` (bytes, default 20 GB) with validation and documentation comments in `server/env.ts`.
- [ ] T004 [P] Add `PlanFeature.ScheduledBackups` (Business, Enterprise) and `PlanFeature.HourlyBackups` (Enterprise) to the plan feature definitions in `shared/types.ts` (or wherever `PlanFeature` is declared) per research.md R13.

---

## Phase 2: Foundational (Blocking Prerequisites)

**CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T005 Create migration for `backup_destinations` via `yarn sequelize migration:create --name=create-backup-destinations` in `server/migrations/`. Columns, types, nullability, uniqueness and the `teamId` index follow `data-model.md` (`BackupDestination.id`, `.teamId`, `.createdById`, `.name`, `.provider`, `.endpoint`, `.region`, `.bucket`, `.prefix`, `.forcePathStyle`, `.accessKeyId`, `.secretAccessKey`, `.useServerCredentials`, `.lastCheck`).
- [ ] T006 Create migration for `backup_schedules` in `server/migrations/` (after T005). Columns follow `data-model.md` (`BackupSchedule.teamId`, `.createdById`, `.destinationId`, `.name`, `.collectionIds`, `.wholeWorkspace`, `.prefix`, `.folder`, `.frequency`, `.hour`, `.minute`, `.dayOfWeek`, `.timezone`, `.retention`, `.includeAttachments`, `.paused`, `.pausedReason`, `.nextRunAt`, `.lastRunAt`, `.lastSuccessAt`, `.consecutiveFailures`, `.failureNotifiedAt`). Add all indexes listed under BackupSchedule in data-model.md, including unique `(destinationId, folder)` and the partial `nextRunAt` index. FK to destinations is `RESTRICT`.
- [ ] T007 Create migration for `backup_runs` in `server/migrations/` (after T006). Columns follow `data-model.md` (`BackupRun.teamId`, `.scheduleId`, `.type`, `.trigger`, `.initiatedById`, `.state`, `.skipReason`, `.archivePath`, `.archiveSize`, `.collectionSnapshot`, `.restore`, `.error`, `.startedAt`, `.completedAt`). Add the indexes from data-model.md, including the unique partial index that enforces one active backup run per schedule.
- [ ] T008 [P] Implement `BackupDestination` model in `server/models/BackupDestination.ts` with `@Encrypted` on `secretAccessKey` and derived `accessKeyIdHint`, `secretHint`, `secretFingerprint` (research.md R8). Validations for `data-model.md` `BackupDestination.name`, `.endpoint`, `.bucket`, `.prefix`. Register in `server/models/index.ts`.
- [ ] T009 [P] Implement `BackupSchedule` model in `server/models/BackupSchedule.ts`. Validations for `data-model.md` `BackupSchedule.name`, `.frequency`, `.hour`, `.minute`, `.dayOfWeek`, `.timezone`, `.retention`. `collectionIds` is always replaced, never mutated (`BackupSchedule.collectionIds`). Register in `server/models/index.ts`.
- [ ] T010 [P] Implement `BackupRun` model in `server/models/BackupRun.ts` with state transition guard that reloads under a row lock and never overwrites a terminal state (`data-model.md` `BackupRun.state`). Register in `server/models/index.ts`.
- [ ] T011 [P] Implement prefix and folder validation and slug helpers in `server/utils/backups/BackupPaths.ts`: normalize `data-model.md` `BackupDestination.prefix` and `BackupSchedule.prefix`, compute `BackupSchedule.folder`, build archive keys `<folder>/<YYYYMMDDTHHmmssZ>.zip`, and detect folder prefix-overlap. Add `server/utils/backups/BackupPaths.test.ts`.
- [ ] T012 [P] Implement `BackupManifest.ts` in `server/utils/backups/` (build, canonicalize, sign with the per-workspace HKDF key, verify with `timingSafeEqual` from `server/utils/crypto.ts`, per research.md R5 and the manifest contract in contracts/api.md). Add `BackupManifest.test.ts` covering sign/verify round trip and each tamper case.
- [ ] T013 [P] Implement next-run calculation in `server/utils/backups/BackupSchedule.ts` (hourly, daily, weekly in an IANA `BackupSchedule.timezone`; skipped DST times roll forward; repeated times run once; catch-up computes from now, per research.md R3). Add `BackupSchedule.test.ts` covering DST edge cases.
- [ ] T014 Implement `BackupS3Client.ts` in `server/utils/backups/` (depends on T008): S3Client with `requestFilteringAgent`, cloud versus self-hosted rules, metadata deny list, 3xx treated as failure, endpoint validation, server-credentials guard (research.md R6, R7). Provide `put` (multipart via `@aws-sdk/lib-storage`), `list`, `get` (streaming), `delete`, and `runCheck` helpers. Add `BackupS3Client.test.ts` (starts with `// @vitest-isolate true`) with SSRF cases.
- [ ] T015 [P] Implement policies in `server/policies/backupDestination.ts`, `backupSchedule.ts`, `backupRun.ts` and add `manageBackups` ability to `server/policies/team.ts` per research.md R12 and the permission matrix in data-model.md. Register in `server/policies/index.ts`. Add `backupSchedule.test.ts` covering the full matrix.
- [ ] T016 [P] Implement presenters `server/presenters/backupDestination.ts` (never emits the secret, FR-008), `backupSchedule.ts`, `backupRun.ts` and register in `server/presenters/index.ts`.
- [ ] T017 [P] Add `Event` names for `backupDestinations.*`, `backupSchedules.*`, `backupRuns.*` with allowlisted `changes` excluding `secretAccessKey` in `server/types.ts` and the event-recording helper (contracts/api.md Audit events).
- [ ] T018 [P] Add Metrics helpers for `backup.run.outcome`, `backup.run.duration`, `backup.archive.size`, `backup.restore.duration`, `backup.check.failure{provider}` in `server/utils/backups/BackupMetrics.ts` (research.md R15).
- [ ] T019 Create the API router skeleton `server/routes/api/backups/index.ts` and `schema.ts` with feature gating middleware (404 when `env.BACKUP_ENABLED` is false or `TeamPreference.BackupsEnabled` is off) and register it in `server/routes/api/index.ts`.
- [ ] T020 [P] Create client models `app/models/BackupDestination.ts`, `BackupSchedule.ts`, `BackupRun.ts` and stores `app/stores/BackupDestinationsStore.ts`, `BackupSchedulesStore.ts`, `BackupRunsStore.ts`. Register in `app/stores/RootStore.ts` (use `CoalescedFetch` per AGENTS.md).
- [ ] T021 Add Backups settings route, icon and visibility (hidden from viewers and guests, FR-033) in `app/hooks/useSettingsConfig.ts` and a lazy `app/scenes/Settings/Backups.tsx` shell with Schedules, Destinations, History and Restore tabs.

**Checkpoint**: Foundation ready. User stories can begin.

---

## Phase 3: User Story 1 - Connect and verify a backup destination (Priority: P1) MVP

**Goal**: Create, check, edit and delete destinations. The secret is write-only.

**Independent Test**: Add a destination for a test S3 service, run Check connection and see four step results, save it, and confirm the secret is never returned.

### Tests for User Story 1

- [ ] T022 [P] [US1] API tests in `server/routes/api/backups/backupDestinations.test.ts`: four-step success, stop at first failing step with status and body, unsaved-settings check, empty secret keeps saved secret, delete refused naming schedules, secret never in response (FR-008), non-admin cannot edit another's destination.

### Implementation for User Story 1

- [ ] T023 [US1] Implement the connection check in `server/commands/backupDestinationChecker.ts` using `BackupS3Client`: ordered write, list, read, delete of `outline-check.txt`, 20 s per step, plain-text redacted bodies with configured secret values removed, updates `data-model.md` `BackupDestination.lastCheck`, emits `backup.check.failure` metric.
- [ ] T024 [US1] Implement `backupDestinations.list`, `.info`, `.create`, `.update`, `.delete`, `.check` in `server/routes/api/backups/backupDestinations.ts` with zod schemas in `schema.ts` per contracts/api.md. Re-run the check when endpoint, bucket or credentials change (`overrideCheck` admin only, FR-009), keep the saved `BackupDestination.secretAccessKey` when the field is empty, set `BackupDestination.useServerCredentials` only per T060, rate limit `.check`, record audit events.
- [ ] T025 [P] [US1] Destination form dialog with provider presets (pre-fill endpoint and `forcePathStyle` only, FR-002), Check connection result list and masked secret hint in `app/scenes/Settings/components/BackupDestinationDialog.tsx`.
- [ ] T026 [US1] Destinations tab in `app/scenes/Settings/Backups.tsx` listing destinations with edit and delete actions, delete error naming schedules.

**Checkpoint**: US1 is functional and independently testable.

---

## Phase 4: User Story 2 - Schedule recurring backups (Priority: P1)

**Goal**: Schedules run automatically or on demand, write signed archives, apply retention, and alert on repeated failure.

**Independent Test**: Create a daily schedule, press Run now, and see a zip with `manifest.json` at the expected path and a Complete run entry.

### Tests for User Story 2

- [ ] T027 [P] [US2] Task tests in `server/queues/tasks/BackupRunTask.test.ts`: archive path and manifest contents, includes pages added later, private collections included for whole-workspace and personal excluded, size cap fails before upload, failed run never deletes, retention deletes only this schedule's recorded archives, runs when creator suspended.
- [ ] T028 [P] [US2] Tests in `server/queues/tasks/BackupDispatchTask.test.ts`: due schedules dispatched once with `SKIP LOCKED`, paused creates Skipped entry, outage yields one catch-up run, second Run now is ignored.
- [ ] T029 [P] [US2] Tests in `server/routes/api/backups/backupSchedules.test.ts`: create validation, whole-workspace admin only, folder overlap refused, `alreadyRunning` response, collection deletion drops it and pauses an emptied schedule without becoming whole-workspace.

### Implementation for User Story 2

- [ ] T030 [US2] Refactor the archive building core of `server/queues/tasks/ExportJSONTask.ts` into a shared helper (for example `server/utils/backups/addCollectionToArchive.ts`) with a system-actor path that skips user policies and excludes emails (research.md R4). Existing `ExportJSONTask.test.ts` must still pass.
- [ ] T031 [US2] Implement `server/commands/backupScheduleCreator.ts` and `backupScheduleUpdater.ts`: compute `BackupSchedule.folder` and overlap check in a transaction with a row lock on the destination, default `BackupSchedule.timezone` from the creator (else UTC), compute `nextRunAt`, require the plan feature for hourly on cloud, replace `collectionIds` instead of mutating, set `wholeWorkspace` explicitly (`data-model.md` `BackupSchedule.wholeWorkspace`).
- [ ] T032 [US2] Implement `backupSchedules.list`, `.info`, `.create`, `.update`, `.pause`, `.resume`, `.delete` in `server/routes/api/backups/backupSchedules.ts` and `backupRuns.list`, `.info` in `backupRuns.ts` (schemas in `schema.ts`). Delete is blocked or allowed per T015 policies.
- [ ] T033 [US2] Implement `backupSchedules.run` in `server/routes/api/backups/backupSchedules.ts`: create a queued `BackupRun` relying on the unique active-run index, return `{ alreadyRunning: true }` on conflict, enqueue `BackupRunTask` in `afterCommit` non-fatally, rate limited.
- [ ] T034 [US2] Implement `server/queues/tasks/BackupRunTask.ts`: per-schedule lock via `Redis.ephemeralClient`, load collections as the system, build the zip with `ZipHelper.toTmpFile` and `AttachmentHelper.addToArchive` (abort signal, optional attachments), compute checksums while writing, write signed `manifest.json` last using T012, enforce `BACKUP_MAX_ARCHIVE_SIZE` while writing, stream upload via T014, record `data-model.md` `BackupRun.archivePath`, `.archiveSize`, `.collectionSnapshot`, `.error` (sanitized), update schedule `lastRunAt`, `lastSuccessAt`, `consecutiveFailures`, and emit metrics. Reload under a row lock before changing run state.
- [ ] T035 [US2] Implement inline retention at the end of a successful `BackupRunTask`: delete only keys present in this schedule's successful run history, plus folder, timestamp-pattern and manifest `scheduleId` confirmation for archives whose rows were purged (research.md R9). Never on failure.
- [ ] T036 [US2] Add `TaskInterval.FiveMinutes` to `server/services/cron.ts` and the `/api/cron.*` route, and implement `server/queues/tasks/BackupDispatchTask.ts` (research.md R2): select due schedules with `FOR UPDATE SKIP LOCKED`, create the run, advance `nextRunAt`, enqueue in `afterCommit`, record Skipped when paused, pause hourly schedules on missing plan feature with `pausedReason` (`BackupSchedule.pausedReason`).
- [ ] T037 [US2] Handle collection deletion: remove the id from `BackupSchedule.collectionIds`, record it in the run snapshot, and pause with `pausedReason = "no_collections"` when emptied. Implement in a `BackupEventsProcessor` handler in `server/queues/processors/BackupEventsProcessor.ts` for `collections.delete`.
- [ ] T038 [US2] Failure alerting: in `BackupEventsProcessor` count consecutive failures and schedule `server/queues/tasks/BackupFailureNotificationTask.ts` once per streak (`BackupSchedule.failureNotifiedAt`), add `NotificationEventType.BackupFailed`, template `server/emails/templates/BackupFailedEmail.tsx` with `beforeSend` honoring notification settings, and an in-app notification. Content carries no secrets.
- [ ] T039 [P] [US2] Implement `server/queues/tasks/CleanupOldBackupRunsTask.ts` (daily, `findAllInBatches`, 90 days) and register it in the daily cron.
- [ ] T040 [P] [US2] Schedule form dialog in `app/scenes/Settings/components/BackupScheduleDialog.tsx` (name, collection picker limited to manageable collections, destination, prefix, frequency, timezone, retention, include attachments) and Schedules tab with Run now toast, pause and resume in `app/scenes/Settings/Backups.tsx`.
- [ ] T041 [P] [US2] History tab in `app/scenes/Settings/Backups.tsx` showing run start, duration, path, size and outcome with provider errors rendered as plain text. Handle `backupRuns.update` websocket events in `server/queues/websockets/` and the client websocket handler.

**Checkpoint**: US1 and US2 work together. Backups are produced, retained and visible.

---

## Phase 5: User Story 3 - Restore in place without breaking links (Priority: P1)

**Goal**: Restore pages into an existing collection with original ids, urls and a new revision, safe to repeat.

**Independent Test**: Back up a collection, delete some pages and edit others, restore in place, and verify original URLs resolve and edited pages have a new revision.

### Tests for User Story 3

- [ ] T042 [P] [US3] Tests in `server/queues/tasks/BackupRestoreTask.test.ts`: deleted pages return with original id and url id, edited page gets a new revision, newer pages untouched, renamed or moved within the collection matched by id, page in another collection or workspace or not editable is skipped and listed, attachments reused only for the same team and scope, running twice creates no duplicates and the 300-page case reports progress.

### Implementation for User Story 3

- [ ] T043 [US3] Implement archive reading in `server/utils/backups/BackupArchiveReader.ts`: stream an archive from a destination or upload via `ZipHelper.walk` with entry-count and aggregate-byte limits and `BACKUP_MAX_ARCHIVE_SIZE`, run manifest verification (T012) before any write (FR-023, FR-031). Add tests.
- [ ] T044 [US3] Implement `server/commands/backupRestorer.ts` and `backups.restore` (in-place mode) in `server/routes/api/backups/backups.ts`: authorize target manager or admin, canonicalize `targetCollectionId` after load, create a `restore` `BackupRun` (`data-model.md` `BackupRun.restore`), enqueue `BackupRestoreTask` in `afterCommit`, rate limited, audit event `backupRuns.restore`.
- [ ] T045 [US3] Implement `server/queues/tasks/BackupRestoreTask.ts` per research.md R11: idempotent, per page in tree order load by `id` and `teamId` with `paranoid: false` under a row lock, skip and report outside-collection or non-editable pages, update through `documentUpdater` (restoring `deletedAt`, parent and index) or create through `documentCreator` with original `id` and `urlId`, reuse attachments per FR-028 and rewrite content references, store progress on the run and broadcast, drain parallel work with `Promise.allSettled` before rejecting, mark failed with a partial summary on interruption.
- [ ] T046 [P] [US3] Restore dialog (in-place mode) with target collection selector in `app/scenes/Settings/components/BackupRestoreDialog.tsx`, progress view, summary with skipped pages and link to the collection, Restore tab wiring in `app/scenes/Settings/Backups.tsx`.
- [ ] T047 [US3] Implement `backups.archives` in `server/routes/api/backups/backups.ts`: list archives of a destination newest first with `{ path, size, createdAt, scheduleName, signed }`, filtered per FR-024 (admins all, others only schedules whose collections they all manage), rate limited. Add tests in `backups.test.ts`.

**Checkpoint**: Back up and restore in place are both working.

---

## Phase 6: User Story 4 - Restore as a new collection or from an uploaded zip (Priority: P2)

**Goal**: New-collection restore through the existing JSON import, uploaded zips, and unsigned archive rules.

**Independent Test**: Upload a manual JSON export zip and restore it as a new collection.

### Tests for User Story 4

- [ ] T048 [P] [US4] Tests in `server/routes/api/backups/backups.test.ts`: signed archive restored as a new collection gets new ids, unsigned upload marked "Created outside Scheduled Backups", unsigned archive from a destination refused for non-admins and allowed for admins only with `confirmUnsigned`, unsigned in-place admin only, only collections the restorer can read are imported.

### Implementation for User Story 4

- [ ] T049 [US4] Extend `backupRestorer` for `newCollection` mode: after verification hand the archive to the JSON import path (`Import` with `IntegrationService.JSON`, `JSONImportsProcessor`, `JSONAPIImportTask`), filtered by collections the restorer can read (research.md R10), authorize admins and members who can create collections (FR-025).
- [ ] T050 [US4] Implement `backups.upload` in `server/routes/api/backups/backups.ts` (new attachment preset `backupUpload`, verify the archive, return `{ uploadId, signed, manifestSummary }`) and add the preset to the attachment code in `server/routes/api/attachments/` and `shared/types.ts`.
- [ ] T051 [US4] Enforce unsigned-archive rules in `backups.restore` (FR-029, matrix row "Unsigned in-destination archive"): require `confirmUnsigned`, admin only for destination sources, admin only for unsigned in-place.
- [ ] T052 [P] [US4] Extend `BackupRestoreDialog.tsx` with the mode choice, zip upload, the "Created outside Scheduled Backups" label and the admin confirmation step.

**Checkpoint**: All restore paths work.

---

## Phase 7: User Story 5 - Trust archives: tamper detection (Priority: P2)

**Goal**: Reject any modified archive before anything is written, with clear messages.

**Independent Test**: Modify one file in a signed archive and attempt a restore. Nothing is written.

- [ ] T053 [P] [US5] Tamper tests in `server/queues/tasks/BackupRestoreTask.test.ts` and `server/utils/backups/BackupArchiveReader.test.ts`: changed file, extra file, missing file, wrong workspace, bad signature. Each fails with "This archive was changed after it was created" and zero rows written (SC-004).
- [ ] T054 [US5] Distinguish a changed signing secret in `BackupArchiveReader.ts`: return the "archive can no longer be verified" error with a hint that admins may restore it as unsigned (US5 scenario 4, contracts/api.md Restore errors). Surface both messages in `BackupRestoreDialog.tsx`.

**Checkpoint**: Integrity guarantees are proven by tests.

---

## Phase 8: User Story 6 - Collection managers run their own backups (Priority: P2)

**Goal**: Co-managers maintain shared schedules without redirecting or deleting others' content.

**Independent Test**: As the manager of one of two collections in a schedule, change timing (allowed) and try to change destination (refused).

- [ ] T055 [P] [US6] Permission tests in `server/routes/api/backups/backupSchedules.test.ts`: manager picker limited to managed collections, partial manager allowed name, timing, pause, run, own-collection changes, refused destination, prefix, retention, delete and foreign collection changes (403), whole-workspace admin only, managers setting off blocks new destinations, schedules and destination restores while existing schedules still run, any permitted user can use another's destination.
- [ ] T056 [US6] Field-level authorization in `backupScheduleUpdater.ts` and `backupSchedules.update` using `update` and `updateSensitive` abilities (FR-013, `data-model.md` `BackupSchedule.destinationId`, `.prefix`, `.retention`). Refused fields return 403.
- [ ] T057 [US6] Respect `TeamPreference.CollectionManagersCanBackup` in `manageBackups` and all destination, schedule and restore routes. Dispatch and run tasks ignore the preference.
- [ ] T058 [P] [US6] Add the "Collection managers can set up backups" toggle to the Backups section of `app/scenes/Settings/Features.tsx` (or the existing preferences scene), and hide disabled actions in the dialogs using `canUpdate` and `canUpdateSensitive` from policies.

**Checkpoint**: Manager delegation works safely.

---

## Phase 9: User Story 7 - Operate backups on cloud and self-hosted (Priority: P3)

**Goal**: Feature switches, server credentials rules, private networks and "Last backed up".

**Independent Test**: Disable the feature and confirm no runs start and the UI is hidden.

- [ ] T059 [P] [US7] Tests in `server/routes/api/backups/backupDestinations.test.ts` and `BackupDispatchTask.test.ts`: instance flag off and team flag off disable routes and dispatch while data is kept, server credentials rejected on cloud, for non-admins and for Outline's own bucket and overlapping prefix, private and loopback endpoints refused on cloud, private allowed and metadata addresses refused on self-hosted, `lastBackedUpAt` on `collections.info`.
- [ ] T060 [US7] Implement the server credentials rule for `data-model.md` `BackupDestination.useServerCredentials` in the model validation and re-check at save, check and run time (research.md R7, FR-004b).
- [ ] T061 [US7] Dispatch and run tasks skip when `env.BACKUP_ENABLED` or `TeamPreference.BackupsEnabled` is off, leaving schedules and history intact.
- [ ] T062 [US7] Add `lastBackedUpAt` (computed from active schedules, readable by anyone who can read the collection) to the collection presenter in `server/presenters/collection.ts` and emit `collections.update` after a successful run in `BackupRunTask`.
- [ ] T063 [P] [US7] "Last backed up …" line on `app/scenes/Collection/` Overview that updates live, and the "Enable scheduled backups" admin toggle in the settings scene.

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T064 [P] Verify no secret appears in logs, events, audit `changes`, errors, run history or notifications. Add a regression test in `server/routes/api/backups/backupDestinations.test.ts` and extend log sanitization only if needed.
- [ ] T065 [P] Add i18n-extractable UI strings (do not edit locale files manually) and accessibility labels for all new dialogs and tabs in `app/scenes/Settings/`.
- [ ] T066 Run `yarn lint`, `yarn format`, `yarn tsc` and fix findings.
- [ ] T067 Run all new test files individually with `yarn test <path>` and fix failures.
- [ ] T068 Walk through `specs/001-scheduled-backups/quickstart.md` (optionally against MinIO) and verify SC-001 to SC-008.

---

## Dependencies & Execution Order

- **Phase 1** has no dependencies. **Phase 2** depends on Phase 1 and blocks all stories.
- Within Phase 2: T005 → T006 → T007 (migrations). Models T008 to T010 depend on them. T014 depends on T008. T019 precedes all route work.
- **US1** has no story dependencies. **US2** needs US1 destinations (T014, T024). **US3** needs US2 archives and the reader. **US4** builds on US3 `backupRestorer`. **US5** tests rely on T043 and T045. **US6** refines US2 and US1 routes. **US7** touches US1, US2 and collection presenters.
- **Polish** depends on all stories.

### Parallel Opportunities

- Setup: T001 to T004 together.
- Foundational: T008 to T013, T015 to T018, T020 together once migrations exist.
- US1: T022 and T025 together. US2: T027 to T029, T039 to T041. US3: T042 and T046. US4: T048 and T052.
- US4 UI work and US6 tests can proceed in parallel with US5 after US3.

### Implementation Strategy

- **MVP**: Phases 1 to 4 (US1 and US2) deliver goal G1, automatic off-site copies. Phase 5 (US3) completes the P1 set with in-place restore.
- **Incremental delivery**: add US4 and US5 (restore breadth and integrity), then US6 (delegation), then US7 (operations and rollout). Validate each checkpoint with its independent test before moving on.
