---
description: "Task list for Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: `plan.md`, `spec.md`, `data-model.md`, `contracts/backups-api.md`, `research.md`

**Tests**: No test implementation tasks are included. The feature specification does not explicitly request a TDD workflow or test-writing tasks; `quickstart.md` provides validation scenarios for implementation.

**Organization**: Tasks are grouped by user story so each story can be implemented and reviewed as a feature increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because files do not overlap and prerequisites are complete.
- **[Story]**: User story from `spec.md`.
- Each task names its implementation file path. Data-model field citations point to the canonical definitions in `data-model.md`.

## Phase 1: Setup

**Purpose**: Add shared backup types and validation constants used across server and client code.

- [ ] T001 Add shared backup state, frequency, scope, trigger, and origin types plus common limits in `shared/types/Backup.ts` and `shared/validations.ts`.

---

## Phase 2: Foundational

**Purpose**: Establish configuration, durable schema, shared archive validation, and authorization primitives required by the story implementations.

- [ ] T002 Add backup feature configuration, self-hosted enablement, maximum archive size, current signing key, and prior verification-key settings in `server/env.ts`.
- [ ] T003 Implement shared ZIP preflight, canonical manifest signing and verification, per-entry SHA-256 verification, and expanded-size limits in `server/models/helpers/BackupArchive.ts`; define manifest fields from `data-model.md` (Archive manifest: `formatVersion`, `keyId`, `workspaceId`, `scheduleId`, `runId`, `createdAt`, `entries`, `signature`).
- [ ] T004 Create the PostgreSQL migration for destination, schedule, selected-collection join, run, and restore-operation tables, foreign keys, indexes, and active-run uniqueness in `server/migrations/20261222160000-create-backup-tables.ts`; use `data-model.md` as canonical for `BackupDestination.id`, `teamId`, `createdById`, `name`, `provider`, `endpoint`, `region`, `bucket`, `prefix`, `forcePathStyle`, `accessKeyId`, `secretAccessKey`, `lastCheckAt`, `lastCheckOutcome`, `lastCheckSteps`, and timestamps; `BackupSchedule.id`, `teamId`, `destinationId`, `createdById`, `name`, `scope`, `pausedAt`, `frequency`, `timeZone`, `localTime`, `dayOfWeek`, `nextRunAt`, `retentionCount`, `includeAttachments`, `archivePrefix`, and timestamps; `BackupScheduleCollection.scheduleId` and `collectionId`; `BackupRun.id`, `teamId`, `scheduleId`, `actorId`, `trigger`, `status`, `startedAt`, `completedAt`, `durationMs`, `archiveKey`, `archiveSize`, `collectionIds`, `errorCode`, `providerStatus`, `providerDetails`, and timestamps; and `RestoreOperation.id`, `teamId`, `createdById`, `sourceType`, `destinationId`, `archiveKey`, `uploadAttachmentId`, `origin`, `mode`, `sourceCollectionIds`, `targetCollectionId`, `status`, `pagesTotal`, `pagesProcessed`, `attachmentsTotal`, `attachmentsProcessed`, `verification`, `summary`, `resultCollectionId`, `errorCode`, `errorMessage`, `startedAt`, and `completedAt`.
- [ ] T005 Add shared backup policy helpers for workspace feature/plan eligibility, admin-only workspace scope, collection-manager authorization, and scope filtering in `server/policies/backup.ts`.

**Checkpoint**: Shared types, schema, archive preflight, and policy primitives are ready for story work.

---

## Phase 3: User Story 1 - Connect storage and schedule backups (Priority: P1)

**Goal**: Let authorized workspace users configure S3-compatible destinations and durable schedules that create full archives independently of the schedule creator.

**Independent Test**: Connect a compatible bucket, create a schedule for managed collections, and confirm a scheduled archive is written with the correct local timing and retention scope. Verify workspace scope excludes personal collections and an active run cannot overlap a manual trigger.

### Implementation for User Story 1

- [ ] T006 [P] [US1] Implement the `BackupDestination` Sequelize model, credential encryption and empty-secret preservation in `server/models/BackupDestination.ts`; follow `data-model.md` for `BackupDestination.id`, `teamId`, `createdById`, `name`, `provider`, `endpoint`, `region`, `bucket`, `prefix`, `forcePathStyle`, `accessKeyId`, `secretAccessKey`, `lastCheckAt`, `lastCheckOutcome`, `lastCheckSteps`, and timestamps.
- [ ] T007 [P] [US1] Implement the `BackupSchedule` and `BackupScheduleCollection` Sequelize models and schedule-to-collection associations in `server/models/BackupSchedule.ts` and `server/models/BackupScheduleCollection.ts`; follow `data-model.md` for `BackupSchedule.id`, `teamId`, `destinationId`, `createdById`, `name`, `scope`, `pausedAt`, `frequency`, `timeZone`, `localTime`, `dayOfWeek`, `nextRunAt`, `retentionCount`, `includeAttachments`, `archivePrefix`, and timestamps, plus `BackupScheduleCollection.scheduleId` and `collectionId`.
- [ ] T008 [P] [US1] Implement the `BackupRun` Sequelize model and active-run query helpers in `server/models/BackupRun.ts`; follow `data-model.md` for `BackupRun.id`, `teamId`, `scheduleId`, `actorId`, `trigger`, `status`, `startedAt`, `completedAt`, `durationMs`, `archiveKey`, `archiveSize`, `collectionIds`, `errorCode`, `providerStatus`, `providerDetails`, and timestamps.
- [ ] T009 [P] [US1] Implement per-destination S3-compatible write, list, read, delete, and connection-check operations with a 20-second per-step timeout, endpoint validation, cloud private-address protections, DNS revalidation, redirect disabling, and self-hosted private endpoint support in `server/models/helpers/BackupStorage.ts`.
- [ ] T010 [US1] Implement destination create, update, delete, and connection-check commands with encrypted secrets, masked presenter data, safe persisted check summaries, provider error details returned only to the checker, and dependent-schedule deletion errors in `server/commands/backupDestination.ts` and `server/presenters/BackupDestination.ts`.
- [ ] T011 [US1] Implement schedule create, update, pause, resume, run-now, and delete commands with validated local recurrence, weekly weekday and hourly-minute semantics, transactional `nextRunAt` updates, collection authorization, workspace scope, creator-independent execution, and active-run conflict reporting in `server/commands/backupSchedule.ts`.
- [ ] T012 [US1] Implement full JSON archive export from the persisted schedule scope, stream attachments when enabled, write a signed manifest, store each archive beneath the destination prefix and schedule-specific prefix/name using a UTC timestamp, enforce the configurable 20 GB default compressed archive limit, and apply oldest-first retention only within the schedule prefix in `server/queues/tasks/ScheduledBackupTask.ts` and `server/commands/backupRetention.ts`.
- [ ] T013 [US1] Implement the database-backed due-schedule dispatcher, atomic run claiming, paused-schedule skipped records, UTC due-time advancement, and after-commit task enqueueing in `server/queues/tasks/BackupScheduleDispatcherTask.ts`.
- [ ] T014 [US1] Add validated RPC routes for workspace backup enablement and collection-manager setup preference, destination and schedule CRUD, connection checks, pause/resume, run-now, and run lookup in `server/routes/api/backups/backups.ts`, applying feature/plan gates and policies before loading destination or collection data.
- [ ] T015 [US1] Record destination, schedule, and run activity through `Event.createFromContext` with actor, IP, and non-secret fields only in `server/commands/backupDestination.ts`, `server/commands/backupSchedule.ts`, and `server/queues/tasks/ScheduledBackupTask.ts`.
- [ ] T016 [P] [US1] Add backup destination and schedule client models/stores plus responsive settings forms for workspace enablement and manager setup, connection checks, collection selection, recurrence, retention, pause/resume, and run-now in `app/models/BackupDestination.ts`, `app/models/BackupSchedule.ts`, `app/stores/BackupsStore.ts`, and `app/scenes/Settings/Backups.tsx`.

**Checkpoint**: An authorized user can configure a destination and durable schedule, and scheduled runs produce retained archives without requiring the creator to remain active.

---

## Phase 4: User Story 2 - Restore a collection without breaking references (Priority: P1)

**Goal**: Restore verified archives as new collections or in place, preserving archived identities and leaving post-archive pages untouched.

**Independent Test**: Restore a pre-deletion archive into an authorized collection; verify deleted pages return with their archived IDs and URLs, existing pages receive recoverable restored versions, attachments are reused or restored, later-created pages remain unchanged, and progress ends with a result summary.

### Implementation for User Story 2

- [ ] T017 [P] [US2] Implement the durable `RestoreOperation` Sequelize model and progress/result helpers in `server/models/RestoreOperation.ts`; follow `data-model.md` for `RestoreOperation.id`, `teamId`, `createdById`, `sourceType`, `destinationId`, `archiveKey`, `uploadAttachmentId`, `origin`, `mode`, `sourceCollectionIds`, `targetCollectionId`, `status`, `pagesTotal`, `pagesProcessed`, `attachmentsTotal`, `attachmentsProcessed`, `verification`, `summary`, `resultCollectionId`, `errorCode`, `errorMessage`, `startedAt`, and `completedAt`.
- [ ] T018 [US2] Implement restore source and target authorization, staged archive preflight through `BackupArchive`, selection of accessible source collections, and the rule that no collection or attachment mutation begins before complete validation in `server/commands/backupRestore.ts`.
- [ ] T019 [P] [US2] Implement identity-preserving in-place recovery that matches archived document IDs, creates recoverable revisions, recreates deleted documents with archived IDs and URL IDs, leaves post-archive documents untouched, resolves references, mentions, stars, and bookmarks, and reuses existing attachments in `server/commands/backupRestoreInPlace.ts`.
- [ ] T020 [P] [US2] Implement restore-as-new-collection by adapting the existing JSON import pipeline while assigning new collection/page identities and preserving supported archive compatibility in `server/commands/backupRestoreNewCollection.ts`.
- [ ] T021 [US2] Implement the durable restore worker with retry-safe page and attachment progress, per-collection reauthorization, completion summary, resulting collection ID, safe failure state, and secret-free restore activity with actor and IP in `server/queues/tasks/BackupRestoreTask.ts`.
- [ ] T022 [US2] Add validated restore create/get RPC actions for remote destination archives and uploaded archive references, including default in-place target selection for an authorized existing archived collection, in `server/routes/api/backups/backups.ts`.
- [ ] T023 [P] [US2] Add restore mode selection and accessible page/attachment progress, completion summary, and resulting collection link in `app/components/Backups/RestoreProgress.tsx`, `app/components/Backups/RestoreDialog.tsx`, and `app/models/RestoreOperation.ts`.

**Checkpoint**: Authorized users can restore verified archives in both supported modes with durable progress and identity-preserving in-place behavior.

---

## Phase 5: User Story 3 - Review backup health and history (Priority: P2)

**Goal**: Give backup managers a 90-day run history, safe failure information, repeated-failure notifications, and a last-backed-up indicator for collection viewers.

**Independent Test**: Review successful and failed run records, verify three consecutive failures notify the active creator and workspace admins by email and in-app notification, and confirm collection members/viewers/guests see only their collection’s last successful backup time.

### Implementation for User Story 3

- [ ] T024 [P] [US3] Implement authorized run-history queries with start time, duration, archive location, size, outcome, and safe provider details for 90 days; retain metadata still needed for archives within schedule retention in `server/commands/backupHistory.ts` and `server/routes/api/backups/backups.ts`.
- [ ] T025 [P] [US3] Track consecutive scheduled failures, reset the streak on success, ignore skipped runs, and send email plus in-app notifications on the third failure to the active creator and workspace admins in `server/queues/tasks/BackupFailureNotificationTask.ts`, `server/emails/templates/BackupFailureEmail.ts`, and `server/models/helpers/NotificationHelper.ts`.
- [ ] T026 [P] [US3] Add nullable per-collection `lastBackedUpAt` derived from successful runs to the authorized collection overview presenter without exposing schedule settings or archive data in `server/presenters/CollectionPresenter.ts`.
- [ ] T027 [US3] Add backup run history and status details to the settings experience and show the last successful backup time on the collection overview for members, viewers, and guests in `app/components/Backups/BackupHistory.tsx`, `app/scenes/Settings/Backups.tsx`, and `app/components/Collection/CollectionOverview.tsx`.

**Checkpoint**: Managers can review 90-day health and failure information, while overview viewers see only the last successful time for an already accessible collection.

---

## Phase 6: User Story 4 - Browse and trust archives (Priority: P2)

**Goal**: Let authorized users find archives, inspect integrity and origin, and upload standard JSON exports for supported restoration.

**Independent Test**: Browse archives newest first and upload both a signed backup and a standard JSON export; confirm schedule/time/size and origin labels, and confirm altered signed archives fail preflight before any content write.

### Implementation for User Story 4

- [ ] T028 [P] [US4] Implement newest-first destination archive listing with schedule, timestamp, size, and only accessible collection summaries; constrain object listing and deletion metadata to the selected schedule prefix in `server/commands/backupArchiveList.ts` and `server/routes/api/backups/backups.ts`.
- [ ] T029 [P] [US4] Implement archive upload intake and origin classification using `BackupArchive`, labeling valid JSON exports without a backup manifest as external while rejecting malformed or tampered signed archives before restore mutation in `server/commands/backupArchiveUpload.ts` and `server/routes/api/backups/backups.ts`.
- [ ] T030 [US4] Add an archive browser and upload flow with newest-first ordering, schedule/time/size details, signed versus external origin, and permitted restore actions in `app/components/Backups/ArchiveBrowser.tsx`, `app/components/Backups/ArchiveUpload.tsx`, and `app/scenes/Settings/Backups.tsx`.
- [ ] T031 [US4] Filter archive inspection and restore choices by the caller’s existing collection access, and prevent non-admins from downloading or inspecting a complete multi-collection archive containing inaccessible content in `server/policies/backup.ts` and `server/commands/backupArchiveList.ts`.

**Checkpoint**: Users can locate and assess authorized archives, identify external exports, and rely on preflight rejection of altered signed archives.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Finish lifecycle handling shared across backup and restore flows.

- [ ] T032 [P] Add cleanup for expired restore upload attachments and run metadata older than 90 days when no retained archive needs the metadata in `server/queues/tasks/BackupCleanupTask.ts`.
- [ ] T033 Reconcile the backups RPC router, queue registration, client navigation, and workspace feature/plan gates across `server/routes/api/backups/index.ts`, `server/queues/index.ts`, `app/scenes/Settings/index.tsx`, and `server/policies/backup.ts`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes shared types and validation constants.
- **Foundational (Phase 2)**: Depends on Setup. Archive validation, schema, and authorization primitives block story implementation.
- **User Stories (Phases 3–6)**: Depend on the foundational phase. Implement in priority order or in parallel where the listed files and prerequisites allow.
- **Polish (Phase 7)**: Depends on the desired user stories being implemented.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. It establishes destinations, schedules, runs, and the archive production format.
- **User Story 2 (P1)**: Starts after Phase 2; it can restore supported uploaded JSON exports independently, and uses the shared archive verification helper. Remote scheduled archive restores also require destination access from User Story 1.
- **User Story 3 (P2)**: Requires the `BackupRun` model and scheduled-run lifecycle from User Story 1.
- **User Story 4 (P2)**: Requires the destination model/storage adapter from User Story 1 and archive verification helper from Phase 2. It integrates with restore operation creation from User Story 2.

### Within Each User Story

- Complete models and policy prerequisites before dependent commands and routes.
- The destination adapter and independent model files can be implemented in parallel after Phase 2.
- In User Story 2, in-place and new-collection restore commands use separate files and can be developed in parallel after restore preflight is established.
- In User Story 3, history queries, failure notification handling, and collection presenter changes use separate files and can be developed in parallel after User Story 1 run lifecycle exists.
- In User Story 4, archive listing and upload classification use separate command files and can be developed in parallel once destination access and the shared verifier exist.

### Parallel Opportunities

- **US1**: T006, T007, T008, and T009 touch separate model/helper files after the schema migration; T016 client models and settings can proceed against the API contract while backend implementation continues.
- **US2**: T019 and T020 are independent restore implementations in separate command files after T017–T018.
- **US3**: T024, T025, and T026 can proceed in parallel after US1 run persistence is available.
- **US4**: T028 and T029 can proceed in parallel after US1 destination access and Phase 2 archive verification are available.

## Parallel Example: User Story 1

```text
After T004, implement these independent files in parallel:
Task: "Implement BackupDestination model in server/models/BackupDestination.ts"
Task: "Implement BackupSchedule and join model in server/models/BackupSchedule.ts and server/models/BackupScheduleCollection.ts"
Task: "Implement BackupRun model in server/models/BackupRun.ts"
Task: "Implement S3-compatible adapter in server/models/helpers/BackupStorage.ts"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete User Story 1 to connect storage, configure schedules, and create full retained archives.
3. Validate the User Story 1 independent test in `quickstart.md`.
4. Deliver the first increment with scheduled off-site backups.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver User Story 1 for scheduled backups.
3. Deliver User Story 2 for recovery from verified archives.
4. Deliver User Story 3 for run health, notifications, and overview status.
5. Deliver User Story 4 for archive browsing and external JSON export uploads.

### Suggested MVP Scope

User Story 1 is the suggested MVP scope. User Story 2 is the next critical increment because it makes the backups recoverable while preserving page references.

## Task Format Validation

Every implementation task uses a Markdown checkbox, sequential task ID, optional `[P]` marker only where parallel execution is available, a story label for story-phase tasks, and an explicit file path. Setup, foundational, and polish tasks have no story label.
