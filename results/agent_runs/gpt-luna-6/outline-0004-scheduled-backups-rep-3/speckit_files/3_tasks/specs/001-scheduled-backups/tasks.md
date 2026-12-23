---
description: "Task list for Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, and `contracts/api.md`

**Tests**: The plan and quickstart explicitly call for collocated model, command, policy, route, task, and UI tests. Test tasks are included with the stories they verify.

**Organization**: Tasks are grouped by user story for independent implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it changes a separate file and has no incomplete task dependency.
- **[Story]**: Maps work to the corresponding story in `spec.md`.
- Every implementation and test task names its target file path.

## Path Conventions

- Backend paths use the existing `server/` layout.
- Frontend paths use the existing `app/` layout.
- Shared types and schemas use the existing `shared/` layout.
- Tests are collocated with the implementation files.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the instance-level controls and shared type surface that the feature needs before its persistence and story work.

- [ ] T001 Add `ENABLE_SCHEDULED_BACKUPS` and `MAXIMUM_BACKUP_SIZE` configuration parsing and defaults in `server/env.ts` and `server/env.test.ts`.
- [ ] T002 [P] Add backup frequency, run state, manifest state, restore mode, and team preference types/defaults in `shared/types/team.ts`, `shared/types/scheduledBackups.ts`, `shared/types/index.ts`, and `shared/constants.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persistence, relationships, common authorization primitives, and task registration required by all stories.

- [ ] T003 Create `server/migrations/20261222120000-create-scheduled-backups.js` for destinations, schedules, schedule collection membership, and runs; implement the constrained fields canonically defined in `specs/001-scheduled-backups/data-model.md`: `BackupDestination.id`, `BackupDestination.teamId`, `BackupDestination.createdById`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.lastCheckAt`, `BackupDestination.lastCheckResult`; `BackupSchedule.id`, `BackupSchedule.teamId`, `BackupSchedule.destinationId`, `BackupSchedule.createdById`, `BackupSchedule.name`, `BackupSchedule.prefix`, `BackupSchedule.isWorkspaceWide`, `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.weekday`, `BackupSchedule.timeZone`, `BackupSchedule.nextRunAt`, `BackupSchedule.retentionCount`, `BackupSchedule.includeAttachments`, `BackupSchedule.pausedAt`, `BackupSchedule.consecutiveFailures`; `BackupScheduleCollection.scheduleId`, `BackupScheduleCollection.collectionId`, and `BackupScheduleCollection.timestamps`; and `BackupRun.id`, `BackupRun.teamId`, `BackupRun.scheduleId`, `BackupRun.destinationId`, `BackupRun.kind`, `BackupRun.state`, `BackupRun.requestedById`, `BackupRun.startedAt`, `BackupRun.completedAt`, `BackupRun.durationMs`, `BackupRun.archiveKey`, `BackupRun.archiveSize`, `BackupRun.manifestState`, `BackupRun.targetCollectionId`, `BackupRun.resultCollectionId`, `BackupRun.restoreMode`, `BackupRun.pagesCompleted`, `BackupRun.pagesTotal`, `BackupRun.attachmentsCompleted`, `BackupRun.attachmentsTotal`, `BackupRun.errorCode`, `BackupRun.errorMessage`, `BackupRun.providerStatus`, and `BackupRun.providerResponse`. Add foreign keys, useful query indexes, and the partial unique index for one active backup run per schedule.
- [ ] T004 Implement `BackupDestination`, `BackupSchedule`, `BackupScheduleCollection`, and `BackupRun` models, their associations, encrypted credential fields, safe changeset behavior, and model exports in `server/models/BackupDestination.ts`, `server/models/BackupSchedule.ts`, `server/models/BackupScheduleCollection.ts`, `server/models/BackupRun.ts`, and `server/models/index.ts`.
- [ ] T005 Implement shared schedule recurrence and UTC next-run calculation, including hourly, daily, weekly, timezone, and daylight-saving behavior, in `server/commands/scheduledBackups/scheduleRecurrence.ts`.
- [ ] T006 Implement reusable backup feature availability, workspace ownership, and schedule/run authorization checks in `server/policies/BackupPolicy.ts`.
- [ ] T007 Register backup task classes and queues using the existing task registry in `server/queues/tasks/index.ts` and `server/queues/processors/index.ts`.
- [ ] T008 Extend Team preference serialization and update validation for `TeamPreference.ScheduledBackupsEnabled`, `TeamPreference.BackupManagersCanConfigure`, and `TeamPreference.TimeZone` from `specs/001-scheduled-backups/data-model.md` in `server/models/Team.ts`, `server/routes/api/teams/schema.ts`, `server/routes/api/teams/teams.ts`, and `shared/types/team.ts`.

**Checkpoint**: Persistence and shared controls are ready; story implementation can proceed according to the dependencies below.

---

## Phase 3: User Story 1 - Connect storage and schedule backups (Priority: P1, MVP)

**Goal**: Let authorized users configure S3-compatible storage and create durable collection or workspace schedules whose archives are exported, signed, retained, and recorded.

**Independent Test**: Connect a test destination, create a schedule for a collection, run it, then verify a signed JSON ZIP with that collection and its requested attachments exists in the schedule folder; verify a later successful run applies only that schedule's retention policy.

### Tests for User Story 1

- [ ] T009 [P] [US1] Test per-destination S3 write/list/read/delete checks, HTTP endpoints, cleanup, and secret-safe provider failures in `server/storage/backups/BackupStorage.test.ts`.
- [ ] T010 [P] [US1] Test destination encryption, credential retention on blank edit, same-workspace uniqueness, and secret-safe changesets in `server/models/BackupDestination.test.ts`.
- [ ] T011 [P] [US1] Test schedule scope and recurrence validation, manager collection restrictions, and destination workspace matching in `server/commands/scheduledBackups/scheduleCreator.test.ts`.
- [ ] T012 [P] [US1] Test atomic due-schedule claims, duplicate-run suppression, Bull enqueue recovery, and schedule advancement in `server/queues/tasks/DispatchScheduledBackupsTask.test.ts`.
- [ ] T013 [P] [US1] Test export scope, attachment inclusion, maximum-size failure, manifest hashes/signature, and retention limited to the schedule folder in `server/queues/tasks/BackupArchiveTask.test.ts`.
- [ ] T014 [P] [US1] Test destination and schedule create/check routes, validation, authorization, and response masking in `server/routes/api/backupDestinations/backupDestinations.test.ts` and `server/routes/api/backupSchedules/backupSchedules.test.ts`.

### Implementation for User Story 1

- [ ] T015 [P] [US1] Implement destination-scoped AWS SDK S3 client operations, temporary connection-check object lifecycle, and sanitized provider errors in `server/storage/backups/BackupStorage.ts`.
- [ ] T016 [US1] Implement destination validation, credential encryption/reuse, authorized credential retrieval, secret masking, and safe audit field changes in `server/commands/scheduledBackups/destinationCommands.ts` and `server/presenters/backupDestination.ts`.
- [ ] T017 [US1] Implement destination list/info/check/create/update/delete RPC schemas and handlers with workspace and creator/admin policies in `server/routes/api/backupDestinations/schema.ts`, `server/routes/api/backupDestinations/backupDestinations.ts`, `server/routes/api/backupDestinations/index.ts`, and mount the route group in `server/routes/api/index.ts`.
- [ ] T018 [US1] Implement schedule create command with same-workspace destination checks, manager-managed non-personal collection checks, mutually exclusive explicit/workspace-wide scope, admin-only workspace-wide scope, and cloud hourly entitlement checks against `BackupSchedule.destinationId`, `BackupSchedule.isWorkspaceWide`, and `BackupScheduleCollection.scheduleId`/`BackupScheduleCollection.collectionId` in `specs/001-scheduled-backups/data-model.md` in `server/commands/scheduledBackups/scheduleCreator.ts`.
- [ ] T019 [US1] Implement durable run claiming, transactional `nextRunAt` advancement, run-now deduplication, and retryable queue dispatch in `server/queues/tasks/DispatchScheduledBackupsTask.ts` and `server/services/cron.ts`.
- [ ] T020 [US1] Extend the JSON exporter to take service-owned collection scope, include attachments by default when requested, and enforce the configured maximum size in `server/queues/tasks/ExportJSONTask.ts` and `server/commands/scheduledBackups/backupExporter.ts`.
- [ ] T021 [US1] Implement canonical `manifest.json` generation and verification using `Archive manifest.format`, `Archive manifest.teamId`, `Archive manifest.runId`, `Archive manifest.createdAt`, `Archive manifest.files` relative paths/byte lengths/SHA-256 hashes, and `Archive manifest.signature` HMAC algorithm/key version from `specs/001-scheduled-backups/data-model.md` in `server/storage/backups/BackupManifest.ts`.
- [ ] T022 [US1] Implement backup archive job lifecycle, schedule-specific object keys, upload, run outcome/size recording, and success-only retention cleanup in `server/queues/tasks/BackupArchiveTask.ts` and `server/storage/backups/BackupArchive.ts`.
- [ ] T023 [US1] Implement schedule create RPC validation, policy checks, safe presenters, and API index registration in `server/routes/api/backupSchedules/schema.ts`, `server/routes/api/backupSchedules/backupSchedules.ts`, `server/routes/api/backupSchedules/index.ts`, and mount the route group in `server/routes/api/index.ts`.
- [ ] T024 [P] [US1] Add scheduled backup API methods and observable destination/schedule stores in `app/stores/ScheduledBackupsStore.ts` and `app/stores/RootStore.ts`.
- [ ] T025 [US1] Build workspace settings screens for destination setup/connection checks and schedule creation with frequency, local time, scope, retention, and attachment controls in `app/scenes/Settings/ScheduledBackups.tsx` and `app/routes/settings.tsx`.

**Checkpoint**: A user can connect storage, create a schedule, and produce a retained signed archive independently of run history and restore flows.

---

## Phase 4: User Story 3 - Restore a collection without breaking references (Priority: P1)

**Goal**: Browse or upload archives, validate integrity before writes, restore as a new collection or reconcile pages and attachments in place while preserving identity and references.

**Independent Test**: Back up a collection, edit and delete archived pages, then restore in place; verify original page IDs and URLs return, edits have a recoverable revision, post-archive pages remain, and invalid signed archives cause no content changes.

### Tests for User Story 3

- [ ] T026 [P] [US3] Test valid, tampered, missing-manifest, oversized, and malformed archive validation with a zero-content-write guarantee on integrity failure in `server/storage/backups/BackupManifest.test.ts`.
- [ ] T027 [P] [US3] Test in-place page identity, revisions, deleted-page restoration, preserved post-archive pages/references, and attachment reuse/recreation in `server/commands/scheduledBackups/backupRestorer.test.ts`.
- [ ] T028 [P] [US3] Test restore-as-new delegation, uploaded legacy JSON archives, progress updates, failure summaries, and result collection links in `server/queues/tasks/BackupRestoreTask.test.ts`.
- [ ] T029 [P] [US3] Test archive browsing, upload/source validation, restore permissions, invalid integrity failure responses, and run status access in `server/routes/api/backupRuns/backupRuns.test.ts`.

### Implementation for User Story 3

- [ ] T030 [US3] Implement archive listing constrained to authorized destination and schedule prefixes, newest-first metadata, and signed/unsigned/invalid classification in `server/storage/backups/BackupArchive.ts` and `server/commands/scheduledBackups/archiveBrowser.ts`.
- [ ] T031 [US3] Implement complete archive extraction and manifest/hash/signature verification before any restored-content writes, including legacy unsigned archive handling in `server/commands/scheduledBackups/archiveValidator.ts`.
- [ ] T032 [US3] Implement restore-as-new through the existing JSON import task and persist the resulting collection and progress in `server/queues/tasks/BackupRestoreTask.ts`.
- [ ] T033 [US3] Implement transactional in-place reconciliation by original document identity, preserving references and post-archive documents while restoring tree position and matching or recreating attachments in `server/commands/scheduledBackups/backupRestorer.ts`.
- [ ] T034 [US3] Implement queued restore run creation, archive source validation, collection-create/target-manager policy checks, and run status/list/info/archives/restore RPCs in `server/routes/api/backupRuns/schema.ts`, `server/routes/api/backupRuns/backupRuns.ts`, `server/routes/api/backupRuns/index.ts`, and mount the route group in `server/routes/api/index.ts`.
- [ ] T035 [US3] Build archive browsing, JSON export upload, restore mode/target selection, progress, and completion summary UI in `app/scenes/Settings/ScheduledBackupRestore.tsx` and `app/stores/ScheduledBackupsStore.ts`.

**Checkpoint**: Both archive sources and restore modes work, and integrity failures do not mutate restored content.

---

## Phase 5: User Story 2 - Maintain shared schedules and monitor runs (Priority: P2)

**Goal**: Let admins and managers of any included collection maintain shared schedules, inspect run history/status, avoid overlaps, and notify the creator/admins after repeated failures.

**Independent Test**: With a schedule containing multiple collections, verify a second manager of one included collection can edit, pause, resume, run, delete, and inspect its history; verify a viewer sees only the last-successful time and a third consecutive failure notifies the creator and admins.

### Tests for User Story 2

- [ ] T036 [P] [US2] Test shared schedule update/pause/resume/delete permissions against existing and resulting scopes, active-run suppression, and run history access in `server/routes/api/backupSchedules/backupSchedules.test.ts`.
- [ ] T037 [P] [US2] Test last-successful-backup status is exposed to collection viewers without exposing schedule/archive access in `server/routes/api/collections/collections.test.ts` and `app/scenes/Collection/components/Overview.test.tsx`.
- [ ] T038 [P] [US2] Test three consecutive failures notify the schedule creator and team admins in-app and by email, with success resetting the counter in `server/queues/tasks/BackupFailureNotificationsTask.test.ts`.
- [ ] T039 [P] [US2] Test backup run history expiry removes database rows after 90 days without deleting archived objects in `server/queues/tasks/CleanupOldBackupRunsTask.test.ts`.

### Implementation for User Story 2

- [ ] T040 [US2] Implement schedule list/info/update/pause/resume/run/delete commands with validation of both current and resulting collection scopes in `server/commands/scheduledBackups/scheduleCommands.ts`.
- [ ] T041 [US2] Add schedule maintenance RPC handlers and run history list/info APIs with membership-based schedule access in `server/routes/api/backupSchedules/backupSchedules.ts` and `server/routes/api/backupRuns/backupRuns.ts`.
- [ ] T042 [US2] Add `lastSuccessfulBackupAt` to collection overview response data without granting backup policy access in `server/presenters/collection.ts` and `server/routes/api/collections/collections.ts`.
- [ ] T043 [US2] Implement three-consecutive-failure in-app and email notifications for schedule creators and workspace admins in `server/queues/tasks/BackupFailureNotificationsTask.ts` and `server/emails/templates/ScheduledBackupFailureEmail.tsx`.
- [ ] T044 [US2] Implement 90-day run-history cleanup without deleting destination objects in `server/queues/tasks/CleanupOldBackupRunsTask.ts` and register its schedule in `server/queues/tasks/index.ts`.
- [ ] T045 [US2] Build shared schedule edit/pause/resume/run controls and run history/status views in `app/scenes/Settings/ScheduledBackups.tsx` and `app/stores/ScheduledBackupsStore.ts`.
- [ ] T046 [P] [US2] Add last successful backup time to collection overview for members, viewers, and guests in `app/scenes/Collection/components/Overview.tsx`.

**Checkpoint**: Shared ownership, run monitoring, informational collection status, notifications, and history retention are complete.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Finish cross-story audit/rollout behavior and validate the end-to-end implementation.

- [ ] T047 [P] Add audit Events for destination, schedule, backup, and restore actions with actor, IP, authentication type, and changed field names while excluding credentials in `server/commands/scheduledBackups/audit.ts`.
- [ ] T048 [P] Apply workspace feature enablement, cloud rollout/plan availability, and self-hosted feature switch to all scheduled backup entry points in `server/policies/BackupPolicy.ts`.
- [ ] T049 Validate the end-to-end setup, schedule, retention, restore, integrity, status, permissions, and failure scenarios in `specs/001-scheduled-backups/quickstart.md`.
- [ ] T050 Run focused collocated model, command, policy, route, task, and UI Vitest tests plus `yarn tsc`; resolve failures in the affected implementation and test files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Starts immediately; T002 is independent of T001.
- **Foundational (Phase 2)**: Depends on Phase 1; T003–T008 block all story implementation. T005 can proceed in parallel with persistence work after shared types exist.
- **User Story 1 (Phase 3)**: Depends on the foundation; it establishes destination, schedule creation, dispatch, and archive output.
- **User Story 3 (Phase 4)**: Depends on the foundation and the archive format/manifest from US1 (T020–T022); restore can then be delivered independently of monitoring.
- **User Story 2 (Phase 5)**: Depends on schedule/run functionality from US1 and the shared history/run APIs; collection status and notifications build on persisted successful and failed runs.
- **Polish (Phase 6)**: Depends on all desired story work.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another user story.
- **US3 (P1)**: Starts after Phase 2 and requires US1's archive format and signed manifest implementation (T020–T022).
- **US2 (P2)**: Starts after Phase 2 and relies on US1's schedule/run records and APIs; it can be implemented after US1 without requiring US3.

### Parallel Opportunities

- T001 and T002 can run in parallel; within the foundation, T005 is independent of most model work after T002.
- US1 storage, model, scheduler, export, and route tests target separate files and can be authored in parallel; the feature UI follows the destination/schedule APIs.
- After US1's archive format is stable, US3's validator, reconciliation command, restore task, and route tests can be split by their listed files.
- In US2, notification and cleanup tasks can proceed in parallel with collection overview status and shared schedule UI.
- [P] labels identify tasks that have distinct files and no dependency on an unfinished task.

## Parallel Example: User Story 1

```text
Task T009: destination storage tests in server/storage/backups/BackupStorage.test.ts
Task T010: destination model tests in server/models/BackupDestination.test.ts
Task T012: dispatcher tests in server/queues/tasks/DispatchScheduledBackupsTask.test.ts
Task T014: route tests in server/routes/api/backupDestinations/backupDestinations.test.ts and server/routes/api/backupSchedules/backupSchedules.test.ts
```

## Parallel Example: User Story 3

```text
Task T026: archive integrity tests in server/storage/backups/BackupManifest.test.ts
Task T027: in-place reconciliation tests in server/commands/scheduledBackups/backupRestorer.test.ts
Task T029: restore route tests in server/routes/api/backupRuns/backupRuns.test.ts
```

## Parallel Example: User Story 2

```text
Task T037: collection status tests in server/routes/api/collections/collections.test.ts and app/scenes/Collection/components/Overview.test.tsx
Task T038: failure notification tests in server/queues/tasks/BackupFailureNotificationsTask.test.ts
Task T039: run history cleanup tests in server/queues/tasks/CleanupOldBackupRunsTask.test.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete User Story 1 to connect a destination, schedule a collection, and generate a signed, retained archive.
3. Validate the US1 independent test with a real S3-compatible test destination.
4. Deliver this core scheduled-backup increment before expanding restore and monitoring.

### Incremental Delivery

1. Setup + Foundation → persistence and feature availability controls.
2. US1 → destination setup, schedule creation, archive generation, and retention.
3. US3 → archive browsing, integrity validation, and both restore modes.
4. US2 → shared schedule maintenance, history/status, alerts, and 90-day cleanup.
5. Polish → audit, rollout verification, quickstart, focused tests, and type checking.

## Notes

- Every task uses the required checkbox, sequential ID, optional `[P]`, story label for story work, and a concrete repository path.
- Tests are collocated with their corresponding implementation modules; no separate test directory is introduced.
- Data model constraints are cited from `data-model.md` in the migration task so implementers can resolve canonical field rules without duplicating them here.
- A schedule's stored scope and its run's active state are durable PostgreSQL state; Redis/Bull is used for dispatch and processing, not as the source of truth.
