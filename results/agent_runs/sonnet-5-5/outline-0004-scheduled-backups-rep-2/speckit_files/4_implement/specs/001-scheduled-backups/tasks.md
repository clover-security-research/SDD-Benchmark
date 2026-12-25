---

description: "Task list for Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: Included. The plan ("Tests collocated, `// @vitest-isolate true` where mocking modules") and quickstart.md list the automated test files. Server tests are collocated `*.test.ts` files and use factories from `server/test/factories.ts`. Run one file at a time with `yarn test <path>`.

**Organization**: Tasks are grouped by user story. Stories US1 to US3 are P1, US4 to US6 are P2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1 to US6)
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them.

## Path Conventions

Monorepo. The feature is the plugin `plugins/backups/` (`shared/`, `server/`, `client/`), plus minimal core touch points: `server/migrations/`, `server/env.ts`, `server/models/Team.ts`, `shared/types.ts`, `app/scenes/Collection/`, `app/stores/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin scaffold and configuration

- [X] T001 Create the plugin scaffold `plugins/backups/plugin.json` and `plugins/backups/server/index.ts` modelled on `plugins/webhooks`, registering the (initially empty) router, tasks and processors with the plugin loader
- [X] T002 [P] Create shared enums and types in `plugins/backups/shared/types.ts` for providers, frequency, scope, run type, run state, restore mode and verification, with values exactly as in data-model.md `backup_destinations.provider`, `backup_schedules.frequency`, `backup_schedules.scope`, `backup_runs.type`, `backup_runs.state`, `backup_runs.mode` and `backup_runs.verification`
- [X] T003 [P] Add `BACKUPS_ENABLED`, `BACKUPS_MAX_ARCHIVE_SIZE` (default 20 GB), `BACKUPS_ALLOW_DEFAULT_CREDENTIALS`, and restore limits (max entries, max expanded size, max read bytes, defaults aligned with `FILE_STORAGE_IMPORT_MAX_SIZE`) to `server/env.ts` with validation decorators and documentation, per research.md R9 and R3
- [X] T004 [P] Add team preference keys `backupsEnabled` and `backupsManagersCanSetUp` (both default on) to the preference types in `shared/types.ts` and handle them in `server/models/Team.ts` and the `teams.update` schema in `server/routes/api/teams/schema.ts` (admin only), per data-model.md intro and contracts/api.md "Settings"
- [X] T005 [P] Add event names (`backupRuns.update`, `backupSchedules.*`, `backupDestinations.*`, restore events) to the event types in `server/types.ts` and a new `NotificationEventType` value for backup failure in `shared/types.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data layer, authorization, feature gating, storage client and manifest primitives needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create one migration with `yarn sequelize migration:create --name=create-backups` in `server/migrations/` creating tables `backup_destinations`, `backup_schedules`, `backup_schedule_collections` and `backup_runs` with all columns, types and enums per data-model.md, the unique key on (`destinationId`, `folderSlug`) from data-model.md `backup_schedules.folderSlug`, the index on `nextRunAt` with `paused` from data-model.md `backup_schedules.nextRunAt`, the composite unique key of `backup_schedule_collections`, and the partial unique index and `(teamId, createdAt)` index from data-model.md `backup_runs`; add `teamId` indexes
- [X] T007 [P] Create model `BackupDestination` in `plugins/backups/server/models/BackupDestination.ts`: encrypted column for data-model.md `backup_destinations.secretAccessKey` using the `vaults` pattern (never serialized), `secretLast4` set at write time per data-model.md `backup_destinations.secretLast4`, soft delete, and the delete-refused-while-referenced rule from data-model.md "Rules"
- [X] T008 [P] Create model `BackupSchedule` in `plugins/backups/server/models/BackupSchedule.ts` with associations to destination, collections (through join) and runs, and fields per data-model.md `backup_schedules.*`, including `retention`, `includeAttachments`, `nextRunAt`, `lastScheduledFor` and `consecutiveFailures`
- [X] T009 [P] Create models `BackupScheduleCollection` (`plugins/backups/server/models/BackupScheduleCollection.ts`, with `lastBackedUpAt`) and `BackupRun` (`plugins/backups/server/models/BackupRun.ts`, fields per data-model.md `backup_runs.*`, with `error` redaction per data-model.md `backup_runs.error`)
- [X] T010 Register the plugin models, add model tests for the secret never appearing in `toJSON` and the delete-while-referenced refusal in `plugins/backups/server/models/BackupDestination.test.ts`, and add backup factories (`buildBackupDestination`, `buildBackupSchedule`, `buildBackupRun`) to `server/test/factories.ts`
- [X] T011 [P] Implement `EndpointValidator` in `plugins/backups/server/helpers/EndpointValidator.ts`: scheme `http`/`https` only, `https` required when `env.isCloudHosted`, resolve host and refuse private, loopback, link-local and metadata addresses unless in `ALLOWED_PRIVATE_IP_ADDRESSES` (data-model.md `backup_destinations.endpoint`, FR-010), plus path validation helper for prefix, folder and name rejecting traversal, leading slash, control characters and over-length input (data-model.md `backup_destinations.prefix`, `backup_schedules.folder`; FR-041); test in `plugins/backups/server/helpers/EndpointValidator.test.ts`
- [X] T012 [P] Implement `BackupStorageClient` in `plugins/backups/server/storage/BackupStorageClient.ts`: lazy-loaded S3 client per destination with `put` (multipart via `@aws-sdk/lib-storage`, aborting on failure), `list`, `get` (stream), `delete`; uses a `NodeHttpHandler` with the request-filtering agent used by `server/utils/fetch.ts` (research.md R3); uses server default credentials only when `BACKUPS_ALLOW_DEFAULT_CREDENTIALS` is set and `data-model.md` `backup_destinations.accessKeyId` is null (FR-009); redacts key id and secret from provider errors
- [X] T013 [P] Implement `ArchiveManifest` in `plugins/backups/server/helpers/ArchiveManifest.ts`: build manifest and canonical JSON, per-workspace key via HKDF-SHA256 from `env.SECRET_KEY` with salt `teamId` and info `outline-backup-manifest-v1`, HMAC-SHA256 signature compared with `safeEqual`, `keyId` hash, streaming verification that hashes every entry and rejects unlisted entries and wrong workspace id, distinguishing "key changed" (research.md R7); test in `plugins/backups/server/helpers/ArchiveManifest.test.ts` covering changed file, changed manifest, bad signature, extra file, other workspace and changed key
- [X] T014 [P] Create policies in `plugins/backups/server/policies/` for `backupDestination` and `backupSchedule` (create, read, update, changeDestination, delete, run, restore) per research.md R10, FR-007, FR-012 and FR-015 to FR-017, and register them in the policy index; cover every role in `plugins/backups/server/policies/backups.test.ts`
- [X] T015 [P] Implement the feature gate middleware `BackupFeatureGate` in `plugins/backups/server/middleware/BackupFeatureGate.ts`: instance env, team `backupsEnabled`, manager toggle for non-admins, 403 when off, plan gating as a documented no-op seam (research.md R12, FR-022, FR-037, FR-039)
- [X] T016 [P] Create presenters in `plugins/backups/server/presenters/` (`presentBackupDestination` emitting only `accessKeyId`, `secretLast4`, `hasSecret`; `presentBackupSchedule`; `presentBackupRun`) and register them in the presenters index
- [X] T017 [P] Create client MobX stores (`BackupDestinationsStore`, `BackupSchedulesStore`, `BackupRunsStore`) and models in `plugins/backups/client/stores/` and register them in `app/stores/RootStore.ts`
- [X] T018 Create the plugin API router skeleton in `plugins/backups/server/api/` (`backupDestinations.ts`, `backupSchedules.ts`, `backupRuns.ts`, `schema.ts`) mounted with `AuthenticationType.APP`, `authenticated`, the feature gate and `validate`, and wire it in `plugins/backups/server/index.ts`

**Checkpoint**: Foundation ready, user stories can begin

---

## Phase 3: User Story 1 - Connect a backup destination (Priority: P1) 🎯 MVP

**Goal**: Create, edit, check and delete S3-compatible destinations without ever exposing secrets.

**Independent Test**: Add a destination for a test bucket, run Check connection and see four passes with the temporary file gone; use a bad key and see the failing step's HTTP status and body.

### Tests for User Story 1

- [X] T019 [P] [US1] API tests for create, update (empty secret keeps saved, FR-005), list, info, delete (refused naming dependent schedules, FR-006), edit/delete permission (FR-007), validation of `data-model.md` `backup_destinations.endpoint` and `backup_destinations.prefix`, and that no response contains the secret in `plugins/backups/server/api/backupDestinations.test.ts` (`// @vitest-isolate true` if modules are mocked)
- [X] T020 [P] [US1] Tests for the four-step check (success, per-step failure with status and truncated plain-text body, later steps not reported passed, 20 s timeout per step, unsaved settings) in `plugins/backups/server/helpers/ConnectionChecker.test.ts`

### Implementation for User Story 1

- [X] T021 [US1] Implement `ConnectionChecker` in `plugins/backups/server/helpers/ConnectionChecker.ts`: write, list, read, delete under the prefix with a 20 s per-step timeout, truncated plain-text error body, cleanup of the temporary file (FR-003); stores the result in `data-model.md` `backup_destinations.lastCheck`
- [X] T022 [US1] Implement `backupDestinations.list/info/create/update/delete/check` in `plugins/backups/server/api/backupDestinations.ts` and schemas in `plugins/backups/server/api/schema.ts`, per contracts/api.md: validate `data-model.md` `backup_destinations.name`, `backup_destinations.provider`, `backup_destinations.endpoint`, `backup_destinations.prefix` and `backup_destinations.forcePathStyle`; rate limit `check`; record audit events without secrets via `Event.createFromContext` (FR-040); count Check connection failures by provider with `Metrics`
- [X] T023 [P] [US1] Build `DestinationForm` in `plugins/backups/client/DestinationForm.tsx`: provider choice pre-fills endpoint and path style only, endpoint stays editable, secret field blank keeps saved value, shows "secret set" and last four, Check connection with four step results on unsaved settings (FR-002, FR-003, FR-008)
- [X] T024 [US1] Add the settings route and `Settings.tsx` destinations list (add, edit, delete with dependency message) in `plugins/backups/client/index.tsx` and `plugins/backups/client/Settings.tsx`, showing nothing to roles that cannot set up backups

**Checkpoint**: US1 independently functional (MVP)

---

## Phase 4: User Story 2 - Schedule recurring backups (Priority: P1)

**Goal**: Create schedules that run automatically, upload archives, apply retention, record history and notify on repeated failure.

**Independent Test**: Create a daily schedule for two collections, Run now, and see an archive at `<prefix>/<folder>/<UTC timestamp>.zip` and a history entry with start, duration, path, size and outcome.

### Tests for User Story 2

- [X] T025 [P] [US2] Tests for next-run calculation (hourly, daily, weekly, time zone, DST nonexistent and repeated hour via `lastScheduledFor`, one catch-up run after downtime), folder slug uniqueness and nested-folder rejection in `plugins/backups/server/helpers/ScheduleHelper.test.ts`
- [X] T026 [P] [US2] Tests for `RunBackupTask` in `plugins/backups/server/tasks/RunBackupTask.test.ts`: archive written with manifest, retention only in own folder and not after failure, size cap failure leaves no object, partial upload aborted, deleted collection recorded as gap and nothing remaining fails, run captures pages added later, attachments excluded, one run at a time
- [X] T027 [P] [US2] API tests for schedule create/update/pause/resume/run/delete in `plugins/backups/server/api/backupSchedules.test.ts`, including whole-workspace scope admin-only, manager-only-managed collections, `.run` returning a notice when already running, and permission tests across every role (SC-007)
- [X] T028 [P] [US2] Tests for `DispatchBackupsTask`, `CleanupBackupRunsTask` (90 days) and `BackupFailureNotifyTask` (once per streak at three failures, active creator and admins) in `plugins/backups/server/tasks/DispatchBackupsTask.test.ts`, `CleanupBackupRunsTask.test.ts`, `BackupFailureNotifyTask.test.ts`

### Implementation for User Story 2

- [X] T029 [US2] Implement `ScheduleHelper` in `plugins/backups/server/helpers/ScheduleHelper.ts`: next-run in the workspace time zone using `data-model.md` `backup_schedules.hour`, `backup_schedules.minute` and `backup_schedules.dayOfWeek`, DST handling, and folder slug resolution for `data-model.md` `backup_schedules.folderSlug`
- [X] T030 [US2] Extract the JSON archive builder from `ExportJSONTask` in `server/queues/tasks/ExportJSONTask.ts` into a shared helper taking a collection list and an `includeAttachments` flag and writing via `ZipHelper.toTmpFile`, keeping existing export behavior and tests unchanged (research.md R5, FR-023)
- [X] T031 [US2] Implement `RunBackupTask` in `plugins/backups/server/tasks/RunBackupTask.ts`: system context limited to the schedule's collection ids and team (FR-014), build archive and manifest, enforce `BACKUPS_MAX_ARCHIVE_SIZE` before upload, upload to `<prefix>/<folderSlug>/<UTC timestamp>.zip`, update `BackupScheduleCollection.lastBackedUpAt`, apply retention only on success within the schedule's own folder (FR-019), update `data-model.md` `backup_runs.state`, `backup_runs.sizeBytes`, `backup_runs.archivePath` and `backup_runs.error`, `consecutiveFailures`, record metrics, schedule follow-up work in `afterCommit` non-fatally
- [X] T032 [US2] Implement `DispatchBackupsTask` (hourly `CronTask`) in `plugins/backups/server/tasks/DispatchBackupsTask.ts`: select due schedules, short `Redis.ephemeralClient` lock, enqueue `RunBackupTask`, advance `nextRunAt` to the next future slot, create `skipped` runs for paused schedules, do nothing for disabled workspaces or instance (FR-022, research.md R2, R6)
- [X] T033 [P] [US2] Implement `CleanupBackupRunsTask` in `plugins/backups/server/tasks/CleanupBackupRunsTask.ts` deleting runs older than 90 days
- [X] T034 [P] [US2] Implement `BackupFailureNotifyTask` in `plugins/backups/server/tasks/BackupFailureNotifyTask.ts` and the `BackupFailedEmail` template in `plugins/backups/server/emails/BackupFailedEmail.tsx` (subscription check in `beforeSend` per AGENTS.md), plus in-app notification for the new event type (FR-021)
- [X] T035 [US2] Implement `backupSchedules.list/info/create/update/pause/resume/run/delete` in `plugins/backups/server/api/backupSchedules.ts` and `backupRuns.list/info` in `plugins/backups/server/api/backupRuns.ts`: validate `data-model.md` `backup_schedules.name`, `backup_schedules.folder`, `backup_schedules.scope`, `backup_schedules.frequency`, `backup_schedules.retention` and `backup_schedules.includeAttachments`; empty collection list is admin only; change of destination or folder and delete follow FR-017; visibility filtered per FR-016; rate limit `run`; audit events (FR-040)
- [X] T036 [P] [US2] Add websocket processor for `backupRuns.update` to `plugins/backups/server/processors/BackupsWebsocketsProcessor.ts` sending to the initiator and managers of the schedule's collections (contracts/api.md "Websocket events")
- [X] T037 [P] [US2] Build `ScheduleForm` (collection picker limited to managed collections, destination, folder, frequency and time, retention, include attachments) in `plugins/backups/client/ScheduleForm.tsx` and `RunHistory` in `plugins/backups/client/RunHistory.tsx`; wire pause, resume, run now and delete into `plugins/backups/client/Settings.tsx`

**Checkpoint**: US1 and US2 work independently; a full backup loop runs end to end

---

## Phase 5: User Story 3 - Restore a collection in place without breaking links (Priority: P1)

**Goal**: Restore pages with original ids and URLs, updating existing pages as new revisions, with live progress and a summary.

**Independent Test**: Back up a collection, delete and edit pages, restore in place, confirm deleted pages return at the same URLs, edited pages have a new revision, later pages are untouched.

### Tests for User Story 3

- [X] T038 [P] [US3] Tests for `RestoreInPlaceTask` in `plugins/backups/server/tasks/RestoreInPlaceTask.test.ts`: existing page updated with a new revision, trashed page restored, permanently deleted page recreated with original id and urlId, later page untouched, other-workspace and unmanaged-collection ids skipped and listed, existing attachment reused and other-workspace attachment not reused, collaborative state replaced and trailing paragraph present after reload, concurrent restore refused (409), failure midway keeps completed items
- [X] T039 [P] [US3] API tests for `backupRuns.restore` (in-place permissions: admins and target-collection managers) and `backupRuns.cancel`, `backupRuns.archives` newest-first and non-admin filtering in `plugins/backups/server/api/backupRuns.test.ts`

### Implementation for User Story 3

- [X] T040 [US3] Implement `RestoreInPlaceTask` in `plugins/backups/server/tasks/RestoreInPlaceTask.ts` following research.md R8: read-only pass for limits, then apply pages in tree order scoped to `teamId` using `Document.findByPk(id, {paranoid:false})`; update with revision, restore soft-deleted, create missing with original id and urlId; row lock plus `DocumentHelper.applyToState` and `withTrailingNode`; request-context saves so `Event`s fire; progress counters in `data-model.md` `backup_runs.progress` and skipped or failed items in `backup_runs.summary`; per-collection Redis lock returning a refusal when held; cooperative cancellation
- [X] T041 [US3] Implement attachment handling in `plugins/backups/server/tasks/RestoreInPlaceTask.ts` (or a helper in `plugins/backups/server/helpers/RestoreAttachments.ts`): reuse by id within the same team, upload missing ones from the archive, report unresolved ones (FR-031); depends on T040
- [X] T042 [US3] Implement `backupRuns.archives`, `backupRuns.restore` (mode in place, `data-model.md` `backup_runs.mode`) and `backupRuns.cancel` in `plugins/backups/server/api/backupRuns.ts`: list under the destination prefix newest first with schedule name, size and time; non-admins see only archives of schedules that include a collection they manage (FR-027); 409 when a restore is running for the collection; refuse archives of another workspace; unsigned archives in place for admins only (FR-033); rate limit `restore`; audit events
- [X] T043 [P] [US3] Build `RestoreDialog` (destination, archive list, mode choice, progress counts, final summary with collection link) in `plugins/backups/client/RestoreDialog.tsx` and add "Restore from backup" to the collection menu in `app/menus/CollectionMenu.tsx` and to backup settings, updating live from `backupRuns.update`

**Checkpoint**: US1 to US3 deliver backup and in-place restore

---

## Phase 6: User Story 4 - Archives are verified before restore (Priority: P2)

**Goal**: Verify signature and checksums before any write; label unsigned archives.

**Independent Test**: Alter one byte in a scheduled archive, restore, see "This archive was changed after it was created" and no writes.

### Tests for User Story 4

- [X] T044 [P] [US4] Tests in `plugins/backups/server/tasks/RestoreVerification.test.ts` that a modified file, modified manifest, bad signature, extra file, other workspace and changed server secret each stop the restore before any write with the right message, an untouched archive records `verified`, and a manifest-less zip records `unsigned` (SC-006)

### Implementation for User Story 4

- [X] T045 [US4] Add a verification pass to a shared restore preflight in `plugins/backups/server/helpers/RestorePreflight.ts` (verify with `ArchiveManifest`, enforce entry count, expanded size and total read limits through `ZipHelper` per research.md R9, FR-036) and call it first from `plugins/backups/server/tasks/RestoreInPlaceTask.ts`; set `data-model.md` `backup_runs.verification` and fail with the exact message in `backup_runs.error`; depends on T040
- [X] T046 [P] [US4] Show verification status and the "Created outside Scheduled Backups" label in `plugins/backups/client/RestoreDialog.tsx` and `plugins/backups/client/RunHistory.tsx`

**Checkpoint**: Restores are tamper-evident

---

## Phase 7: User Story 5 - Restore as a new collection or from an uploaded archive (Priority: P2)

**Goal**: Restore an archive as a new collection from a destination or an uploaded zip, with the same checks and progress.

**Independent Test**: Upload a Settings → Export → JSON zip, restore as new collection, see a new collection with the content, labeled "Created outside Scheduled Backups".

### Tests for User Story 5

- [X] T047 [P] [US5] Tests in `plugins/backups/server/tasks/RestoreNewCollectionTask.test.ts`: choose one collection of a multi-collection archive, non-admin refused for a collection they cannot read today or that no longer exists, uploaded zip uses the same preflight and progress, manifest-less archive restores as new

### Implementation for User Story 5

- [X] T048 [US5] Implement `RestoreNewCollectionTask` in `plugins/backups/server/tasks/RestoreNewCollectionTask.ts` reusing `RestorePreflight` and the JSON import pipeline (`JSONImportsProcessor` / `JSONAPIImportTask`) with new ids, restricted to the chosen `archiveCollectionId`, with progress and summary on the run
- [X] T049 [US5] Extend `backupRuns.restore` in `plugins/backups/server/api/backupRuns.ts` for mode new collection, `archiveCollectionId`, and uploads via `attachmentId` using the existing attachment upload path with the import preset (research.md R9); enforce FR-035 permissions (admins and members who can create collections; non-admins limited to collections they can read today)
- [X] T050 [P] [US5] Add the new-collection mode, archive collection picker and upload step to `plugins/backups/client/RestoreDialog.tsx`

**Checkpoint**: All restore paths available

---

## Phase 8: User Story 6 - Teams manage their own backups (Priority: P2)

**Goal**: Delegated management by collection managers with the workspace toggles, and a "Last backed up" line for everyone.

**Independent Test**: As manager of two collections create a schedule; as manager of only one change its timing and add a collection you manage; the second user cannot change its destination. Viewers see only "Last backed up".

### Tests for User Story 6

- [X] T051 [P] [US6] Tests in `plugins/backups/server/api/backupSchedules.test.ts` and `plugins/backups/server/middleware/BackupFeatureGate.test.ts` for the manager toggle off (403 for non-admin, existing schedules keep running), feature off (nothing runs, read-only), co-manager edit rights and limits (FR-016, FR-017), and viewers and guests seeing no settings; test that the collection presenter exposes `lastBackedUpAt` in `server/presenters/collection.test.ts`

### Implementation for User Story 6

- [X] T052 [US6] Add `lastBackedUpAt` to the collection presenter in `server/presenters/collection.ts` (computed from `BackupScheduleCollection`, last successful run), emit it in the `collections.update` websocket event after a successful run in `plugins/backups/server/processors/BackupsWebsocketsProcessor.ts`, and add the field to `app/models/Collection.ts`
- [X] T053 [P] [US6] Show "Last backed up <time>" on the Overview tab in `app/scenes/Collection/` (Overview component) for everyone who can view a collection that is in a schedule
- [X] T054 [P] [US6] Add admin settings toggles **Enable scheduled backups** and **Collection managers can set up backups** to `plugins/backups/client/Settings.tsx`, read-only state when disabled, and hide backup UI for viewers, guests and non-allowed managers
- [X] T055 [US6] Wire destination and folder lock for partial managers, removal limited to managed collections, and non-visible collection names/paths for collections a user cannot read into `plugins/backups/server/policies/` and `plugins/backups/server/presenters/presentBackupSchedule.ts`, and reflect them in `plugins/backups/client/ScheduleForm.tsx`

**Checkpoint**: All user stories independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T056 [P] Add JSDoc to every exported function and class in `plugins/backups/` and `server/` changes, and ensure exported members are at the top of files per AGENTS.md
- [X] T057 [P] Verify no secret appears in logs, events, run history or error output with a test in `plugins/backups/server/helpers/redaction.test.ts` (SC-008); confirm log sanitization covers the new fields
- [X] T058 [P] Add the retention, manifest and metrics review: confirm run outcome, duration, archive size, restore duration and check-failure metrics are emitted in `plugins/backups/server/` (FR-040)
- [X] T059 Run `yarn tsc`, `yarn lint` and `yarn format`, and fix findings across touched files
- [ ] T060 Run the automated checks and manual scenarios in `specs/001-scheduled-backups/quickstart.md` against a local MinIO bucket

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup, blocks all stories
- **US1 (P1)**: after Foundational
- **US2 (P1)**: after Foundational; needs a destination, so tests use factories, and manual flow uses US1
- **US3 (P1)**: after Foundational; needs archives from US2 (T031) for end-to-end, but can be tested with fixture archives
- **US4 (P2)**: depends on T013 and T040
- **US5 (P2)**: depends on T045 (preflight) and T042
- **US6 (P2)**: depends on US2 (schedules API and policies)
- **Polish**: after the desired stories

### Within Each Story

- Tests first and failing, then helpers and models, then tasks, then API, then client
- T006 before T007 to T009; T010 after T007 to T009; T018 after T014 to T016

### Parallel Opportunities

- Setup: T002 to T005 together
- Foundational: T007 to T009, T011 to T017 together after T006
- Per story, all `[P]` tests together, then `[P]` client tasks alongside server tasks once the API contract exists
- US1 and US2 can proceed in parallel by different developers after Phase 2

## Parallel Example: User Story 2

```text
Task: "Tests for next-run calculation in plugins/backups/server/helpers/ScheduleHelper.test.ts"
Task: "Tests for RunBackupTask in plugins/backups/server/tasks/RunBackupTask.test.ts"
Task: "API tests in plugins/backups/server/api/backupSchedules.test.ts"
Task: "Tests for dispatch, cleanup and notify tasks in plugins/backups/server/tasks/"
```

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1) and Phase 4 (US2): a working, off-site backup loop
3. Phase 5 (US3): in-place restore completes the core promise (all three P1 stories)
4. Validate with quickstart scenarios 1 to 4

### Incremental Delivery

1. Add US4 verification, then US5 new-collection and upload restore
2. Add US6 delegated management and "Last backed up"
3. Polish and full quickstart validation

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- Server tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true`
- Do not create markdown files outside `specs/`
- Commit after each task or logical group

## Implementation Notes

Decisions made during implementation, without a reviewer available:

- Models live in core `server/models` because Sequelize is initialized from `server/models/index.ts`; routes, tasks, policies, emails and the client live in `plugins/backups`.
- `backup_schedules.timeZone` was added (default: the creator's time zone, else UTC) because Outline has no workspace time zone. `collections.lastBackedUpAt` is denormalized so the collection presenter does not need a query per collection. `backup_runs.collectionId` records the target of a restore.
- Backups use `includeEmails: false`. Restore pages are re-created without their original `publishedAt`, because passing it triggers the core `addDocumentToCollectionStructure` hook, which locks the collection in a second transaction and deadlocks with the restore transaction.
- Restore is allowed for collection managers even when the managers-set-up toggle is off (`backupFeatureGate({ allowRestore: true })`).
- T060 (manual run against a local MinIO bucket) was not run in this environment. The signed-archive, retention, restore and failure paths are covered by automated tests with the storage client stubbed.
