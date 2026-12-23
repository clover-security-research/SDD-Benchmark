---

description: "Task list for scheduled backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/backup-api.md

**Tests**: The feature specification does not explicitly request test-first work, so this task list uses the story acceptance criteria as independent validation criteria without adding separate test tasks.

**Organization**: Tasks are grouped by user story to support incremental implementation and independent validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it touches separate files and has no incomplete-task dependency.
- **[Story]**: User story this task serves. Setup and foundational tasks have no story label.
- Every task names the implementation file path.

## Path Conventions

Paths are relative to the repository root and follow the existing `app/`, `server/`, and `shared/` monorepo structure.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish shared scheduling and storage primitives used by the feature.

- [X] T001 Add minute-interval cron registration for scheduled backup scanning in `server/services/cron.ts` and `server/queues/tasks/base/CronTask.ts`
- [X] T002 [P] Add a destination-scoped S3 client factory that supports endpoint, region, bucket, path style, explicit credentials, and SDK default credentials in `server/storage/backups/BackupStorage.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create shared types, persistence, and authorization foundations required by all user stories.

- [X] T003 Add backup request, response, run-state, schedule-frequency, scope, and verification types in `shared/types/backups.ts` and export them from `shared/types/index.ts`
- [X] T004 Create the backup schema, indexes, uniqueness constraints, encrypted credential/key columns, workspace preferences, and run-retention support in `server/migrations/20261222120000-create-scheduled-backup-schema.js`
- [X] T005 [P] Implement `BackupDestination` validation, encryption, and associations in `server/models/BackupDestination.ts`; follow `data-model.md` definitions for `BackupDestination.id`, `BackupDestination.teamId`, `BackupDestination.createdById`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.accessKeyId`, and `BackupDestination.secretAccessKey`, `BackupDestination.createdAt`, and `BackupDestination.updatedAt`
- [X] T006 [P] Implement `BackupSchedule` validation, timezone/frequency fields, and associations in `server/models/BackupSchedule.ts`; follow `data-model.md` definitions for `BackupSchedule.id`, `BackupSchedule.teamId`, `BackupSchedule.createdById`, `BackupSchedule.destinationId`, `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.frequency`, `BackupSchedule.timeZone`, `BackupSchedule.localTime`, `BackupSchedule.dayOfWeek`, `BackupSchedule.retentionCount`, `BackupSchedule.includeAttachments`, `BackupSchedule.prefix`, `BackupSchedule.pausedAt`, `BackupSchedule.nextRunAt`, `BackupSchedule.lastRunAt`, and `BackupSchedule.consecutiveFailures`, `BackupSchedule.createdAt`, and `BackupSchedule.updatedAt`
- [X] T007 [P] Implement the selected-collection join model in `server/models/BackupScheduleCollection.ts`; follow `data-model.md` definitions for `BackupScheduleCollection.scheduleId` and `BackupScheduleCollection.collectionId`
- [X] T008 [P] Implement `BackupSigningKey` key versioning and encrypted private-key storage in `server/models/BackupSigningKey.ts`; follow `data-model.md` definitions for `BackupSigningKey.id`, `BackupSigningKey.teamId`, `BackupSigningKey.version`, `BackupSigningKey.publicKey`, `BackupSigningKey.privateKey`, and `BackupSigningKey.createdAt` and `BackupSigningKey.retiredAt`
- [X] T009 [P] Implement `BackupRun` lifecycle, progress, and terminal-state handling in `server/models/BackupRun.ts`; follow `data-model.md` definitions for `BackupRun.teamId`, `BackupRun.scheduleId`, `BackupRun.actorId`, `BackupRun.targetCollectionId`, `BackupRun.resultCollectionId`, `BackupRun.kind`, `BackupRun.state`, `BackupRun.occurrenceKey`, `BackupRun.startedAt`, `BackupRun.finishedAt`, `BackupRun.archivePath`, `BackupRun.sizeBytes`, `BackupRun.progress`, `BackupRun.summary`, `BackupRun.error`, and `BackupRun.verificationStatus`, `BackupRun.createdAt`, and `BackupRun.updatedAt`
- [X] T010 Export backup models and associations from `server/models/index.ts`
- [X] T011 Add the backup entitlement and typed workspace enablement, manager permission, and timezone preferences in `shared/types/plans.ts`, `shared/types/team.ts`, `shared/constants.ts`, and `server/models/Team.ts`
- [X] T012 Add backup-specific authorization abilities for setup, destination management, schedule scope, restore, credential readback, and collection status in `server/policies/BackupPolicy.ts`

**Checkpoint**: Shared database models, types, configuration, and policy primitives are ready for story work.

---

## Phase 3: User Story 1 - Schedule a backup to customer storage (Priority: P1) 🎯 MVP

**Goal**: Let an authorized user configure and validate customer storage, create a scoped recurring schedule, and produce a complete archive in that storage.

**Independent Test**: Connect a destination, create a schedule for permitted collections, trigger or advance to a due run, and confirm a readable JSON ZIP and signed manifest are stored at the destination with a successful run record and archive size/path.

### Implementation for User Story 1

- [X] T013 [P] [US1] Implement destination create, update, delete, credential-safe presenter, and full-configuration readback commands in `server/commands/backupDestinations.ts`
- [X] T014 [P] [US1] Implement temporary-object write, list, read, and delete checks with per-step sanitized results in `server/commands/testBackupDestination.ts`
- [X] T015 [US1] Add destination request schemas and RPC handlers for list, create, update, delete, test, and configuration operations in `server/routes/api/backups/schema.ts`, `server/routes/api/backups/backups.ts`, and `server/routes/api/backups/index.ts`
- [X] T016 [US1] Implement collection-scope and admin-only workspace-scope schedule creation/listing, validating workspace membership, active non-personal collections, feature entitlement, and manager access in `server/commands/backupSchedules.ts`
- [X] T017 [US1] Add schedule create/list schemas and RPC handlers in `server/routes/api/backups/schema.ts` and `server/routes/api/backups/backups.ts`
- [X] T018 [P] [US1] Implement canonical manifest serialization, per-file SHA-256 hashing, Ed25519 signing, and workspace signing-key initialization in `server/commands/backupManifest.ts` and `server/commands/backupSigningKeys.ts`
- [X] T019 [P] [US1] Refactor JSON export data building for service-owned collection/workspace scopes while preserving the existing export format in `server/queues/tasks/ExportJSONTask.ts`
- [X] T020 [US1] Implement full ZIP streaming with optional attachments, signed manifest, UTC schedule path, and configurable byte-limit enforcement in `server/commands/backupArchive.ts`
- [X] T021 [US1] Implement due-schedule claiming, occurrence deduplication, paused-occurrence skipped runs, and next-run calculation with IANA timezone/DST behavior in `server/queues/tasks/ScanBackupSchedulesTask.ts`
- [X] T022 [US1] Implement durable run execution by run ID, one-active-run enforcement, S3 upload, run progress/state updates, and sanitized failure records in `server/queues/tasks/BackupTask.ts`
- [X] T023 [P] [US1] Register backup scanner and archive tasks with the queue worker in `server/queues/tasks/index.ts`
- [X] T024 [US1] Add client models and store actions for destinations, schedules, and backup runs in `app/models/BackupDestination.ts`, `app/models/BackupSchedule.ts`, `app/models/BackupRun.ts`, and `app/stores/BackupStore.ts`
- [X] T025 [US1] Build destination setup, credential masking, per-step connection results, and schedule creation UI in `app/scenes/Settings/Backups.tsx` and `app/scenes/Settings/components/BackupDestinationForm.tsx`
- [X] T026 [US1] Add schedule overview and basic run history with outcome, timing, archive path, and size in `app/scenes/Settings/components/BackupScheduleList.tsx` and `app/scenes/Settings/components/BackupRunHistory.tsx`

**Checkpoint**: Destination setup and a collection or workspace schedule can independently produce and display a successful archive run.

---

## Phase 4: User Story 2 - Restore content without breaking references (Priority: P1)

**Goal**: Browse or upload supported archives and restore them as a new collection or in place while preserving page and attachment identity and validating signed archive integrity before mutation.

**Independent Test**: Restore a signed archive after changing and deleting archived pages. Confirm existing pages keep IDs and URLs with recoverable prior revisions, missing pages return with archived identity, post-archive pages remain unchanged, attachments are reused or restored, and tampered archives fail before workspace changes.

### Implementation for User Story 2

- [X] T027 [P] [US2] Add destination archive listing by configured prefix, newest-first metadata, and supported archive upload handling in `server/commands/backupArchives.ts`
- [X] T028 [P] [US2] Implement archive preflight, trusted workspace key lookup, Ed25519 signature verification, file hash verification, and unsigned legacy classification in `server/commands/verifyBackupArchive.ts`
- [X] T029 [US2] Implement restore-as-new by routing verified or unsigned supported JSON archives through the existing import experience and correlating progress to `BackupRun` in `server/commands/restoreBackupAsNew.ts`
- [X] T030 [US2] Implement identity-aware in-place restore: resolve target, lock affected records, create recoverable revisions, restore archived page IDs and URL IDs, and leave pages absent from the archive untouched in `server/commands/restoreBackupInPlace.ts`
- [X] T031 [US2] Restore missing attachment bytes and reuse matching attachment identities before restored page content references them in `server/commands/restoreBackupAttachments.ts`
- [X] T032 [US2] Add archive listing and restore create schemas/RPC handlers with restore authorization and run polling support in `server/routes/api/backups/schema.ts` and `server/routes/api/backups/backups.ts`
- [X] T033 [US2] Add restore task registration, durable progress updates, terminal summary, and resulting collection reference in `server/queues/tasks/RestoreBackupTask.ts` and `server/queues/tasks/index.ts`
- [X] T034 [P] [US2] Build archive browse/upload and signed or legacy archive status UI in `app/scenes/Settings/components/BackupArchiveBrowser.tsx`
- [X] T035 [US2] Build restore mode/target selection, progress display, completion summary, and resulting collection link in `app/scenes/Settings/components/BackupRestoreDialog.tsx` and `app/stores/BackupStore.ts`

**Checkpoint**: A user can validate an archive before restore and complete either restore mode with visible progress and an independently verifiable result.

---

## Phase 5: User Story 3 - Maintain shared schedules and recoveries (Priority: P2)

**Goal**: Let eligible shared schedule managers maintain schedules and recoveries, while collection readers see only the latest backup time and failure notifications reach responsible users.

**Independent Test**: Create a schedule, change the creator's membership, and verify another included-collection manager can edit, pause/resume, start a run, and review history; verify other members/viewers/guests can see collection backup time only and cannot access controls or credentials.

### Implementation for User Story 3

- [X] T036 [US3] Implement shared-schedule update, pause, resume, manual run, deletion, history access, and conflict response when a run is active in `server/commands/backupSchedules.ts`
- [X] T037 [US3] Add schedule update/pause/resume/run/delete/history RPC schemas and handlers with shared manager and workspace-admin policy enforcement in `server/routes/api/backups/schema.ts` and `server/routes/api/backups/backups.ts`
- [X] T038 [US3] Add destination-archive listing RPC presentation with schedule labels, timestamps, and sizes while constraining keys to configured destination paths in `server/routes/api/backups/backups.ts`
- [X] T039 [US3] Implement collection backup status as latest successful backup time only, using collection-read authorization in `server/commands/backupCollectionStatus.ts` and `server/routes/api/backups/backups.ts`
- [X] T040 [US3] Add latest-backup status to the collection overview for members, viewers, and guests without exposing controls or run/destination data in `app/scenes/Collection/components/Overview.tsx` and `app/stores/BackupStore.ts`
- [X] T041 [US3] Add schedule editing, shared manager actions, pause/resume/run/delete controls, conflict notice, and paginated 90-day history UI in `app/scenes/Settings/components/BackupScheduleForm.tsx`, `app/scenes/Settings/components/BackupScheduleList.tsx`, and `app/scenes/Settings/components/BackupRunHistory.tsx`
- [X] T042 [US3] Notify the creator and workspace admins by email and in-app notification after three consecutive failures, keeping secrets out of payloads, in `server/commands/notifyBackupFailures.ts` and `server/emails/templates/BackupFailureEmail.ts`
- [X] T043 [US3] Add failure notification triggering after terminal run failure and reset the consecutive-failure count after success in `server/queues/tasks/BackupTask.ts`
- [X] T044 [US3] Prune successful archive objects oldest-first within only the schedule folder after successful upload, applying the configured retention count in `server/commands/cleanupBackupArchives.ts`
- [X] T045 [US3] Add a scheduled cleanup task that removes backup run history older than 90 days, including failures and skipped runs, in `server/queues/tasks/CleanupBackupRunsTask.ts` and `server/queues/tasks/index.ts`
- [X] T046 [US3] Add workspace backup enablement, manager setup permission, and backup timezone controls to admin settings in `server/routes/api/teams/schema.ts`, `server/routes/api/teams/teams.ts`, and `app/scenes/Settings/Backups.tsx`

**Checkpoint**: Shared schedule maintenance survives creator access changes, restricted readers receive only collection status, and cleanup/notification behavior is operational.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Close cross-cutting security, operational, and interface consistency work across all stories.

- [X] T047 [P] Add sanitized audit/activity handling for destination and schedule changes, excluding all credential and private signing-key values, in `server/commands/backupDestinations.ts` and `server/commands/backupSchedules.ts`
- [X] T048 [P] Add backup API client error and conflict handling using the standard Outline RPC response envelope in `app/stores/BackupStore.ts`
- [X] T049 Confirm operator configuration exposes the 20 GB default archive maximum and document the environment variable description in `server/env.ts`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Starts immediately; the customer storage helper and minute scheduling support are independent.
- **Foundational (Phase 2)**: Depends on setup and blocks all user stories. Models depend on the schema migration; model exports depend on model definitions.
- **User Stories (Phases 3–5)**: Depend on shared types, schema, models, feature entitlement, and policies. The stories can proceed independently after Phase 2, subject to shared-file coordination noted below.
- **Polish (Phase 6)**: Depends on the stories whose code it touches.

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Phase 2. It delivers configured destinations, schedule creation, and successful scheduled archives independently.
- **User Story 2 (P1)**: Can start after Phase 2. It uses the shared run, destination, attachment, and signing-key models but does not depend on the schedule-management UI from US3.
- **User Story 3 (P2)**: Can start after Phase 2. Its maintenance and status paths use the schedule/run primitives from US1 and restore/run polling types from US2; integration should occur after the shared APIs exist.

### Within Each User Story

- Complete server commands and their validation boundaries before wiring their RPC handlers.
- Complete archive verification before any restore command can mutate workspace content.
- Complete run persistence before exposing progress/history UI.
- In-place restore must create a recoverable revision before replacing an existing page and must not enumerate absent archive pages as deletion candidates.

### Parallel Opportunities

- Phase 2 model implementations T005–T009 can proceed in parallel after T004; T010 follows them.
- In US1, destination commands/probes (T013–T014), manifest signing (T018), and export refactoring (T019) touch separate files and can proceed in parallel; archive execution depends on signing and export work.
- In US2, archive browsing (T027), verification (T028), and the archive browser UI (T034) can begin in parallel; restore modes depend on verification and run persistence.
- US1, US2, and US3 can be assigned independently after Phase 2, with coordination required for shared route/schema, store, and UI files.
- Polish tasks T047–T049 touch separate implementation concerns and can proceed in parallel after their underlying story work.

---

## Parallel Example: User Story 1

```text
Task T013: Implement destination commands in server/commands/backupDestinations.ts
Task T014: Implement destination connection checks in server/commands/testBackupDestination.ts
Task T018: Implement signed manifest and key initialization in server/commands/backupManifest.ts and server/commands/backupSigningKeys.ts
Task T019: Refactor export data building in server/commands/exporter.ts
```

## Parallel Example: User Story 2

```text
Task T027: Implement archive listing and upload in server/commands/backupArchives.ts
Task T028: Implement signature and file-hash preflight in server/commands/verifyBackupArchive.ts
Task T034: Build archive browsing UI in app/scenes/Settings/components/BackupArchiveBrowser.tsx
```

## Parallel Example: User Story 3

```text
Task T039: Implement read-only collection backup status in server/commands/backupCollectionStatus.ts and server/routes/api/backups/backups.ts
Task T042: Implement repeated-failure email and in-app notification in server/commands/notifyBackupFailures.ts and server/emails/templates/BackupFailureEmail.ts
Task T044: Implement schedule-folder archive retention in server/commands/cleanupBackupArchives.ts
Task T045: Implement 90-day run-history cleanup in server/queues/tasks/CleanupBackupRunsTask.ts
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational phases.
2. Complete User Story 1 to configure a customer destination, schedule a backup, and create a signed archive.
3. Validate the independent User Story 1 criterion before expanding the implementation.

### Incremental Delivery

1. Deliver the complete scheduled archive flow in US1.
2. Add verified restore-as-new and identity-preserving in-place recovery in US2.
3. Add shared schedule operations, read-only collection status, failure notifications, and cleanup in US3.
4. Complete cross-cutting security and operational work in the final phase.

### Independent Story Criteria

- **US1**: A permitted schedule produces a readable archive at the configured destination with a successful run row, size, path, and signed manifest.
- **US2**: A valid archive restores with its selected mode and identity rules; altered signed archives fail before workspace changes.
- **US3**: An eligible manager can maintain a shared schedule, while other collection readers see only latest backup time and cannot invoke privileged operations.

## Notes

- Every implementation task has a checkbox, sequential ID, applicable parallel marker and story label, and an explicit file path.
- Constrained persisted fields are cited against their canonical `data-model.md` entity and field definitions in the implementing model tasks.
- Standalone test tasks are omitted because the feature spec does not explicitly request test-first work.
