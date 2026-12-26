---

description: "Task list for Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. SC-005 and SC-006 require permission and tampering tests, and `AGENTS.md` and plan.md require collocated tests. When a task names a `.test.ts` file, writing it is part of that task. Behaviour that spans several files has its own test task.

**Organization**: One phase per user story, in delivery order (see [Decisions](#decisions-made-while-generating-tasks)).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story in spec.md that the task belongs to
- R*n* and F*n* refer to research.md, FR-*nnn* to spec.md. Field rules are not repeated here: `Entity.field` names point to data-model.md, which is authoritative
- Follow `AGENTS.md`: strict types, JSDoc on exports, no manual translation strings, no new Markdown files

## Decisions Made While Generating Tasks

No one was available to confirm these. Each one is also stated in the task it affects.

1. **Phase order differs from priority order.** The phases are US1, US2, US5, US7, US4, US3, US6, as in the plan's Delivery Order. US4 (P2) comes before US3 (P1) because FR-051 forbids writing anything from an unverified archive. US5 comes straight after US2 because delegation without holds could keep sending private content to someone who has left.
2. **The manager setting does not cause holds.** R10 holds a schedule when the responsible person "can no longer set up backups". Applied literally, turning off the manager setting would hold every non-admin's schedule, which contradicts FR-060. The hold check therefore ignores that setting and looks only at the person's status, role and collections (T053).
3. **Queued runs are not interrupted runs.** R2 fails a run with no heartbeat for 10 minutes. A run still in `created` is only waiting for a slot, so it is queued again under the same job id instead of being failed (T040).
4. **Short tasks stay off the `backups` queue.** `EnqueueDueBackupsTask` and `BackupCheckTask` use the shared task queue. Two long backups would otherwise block connection checks and the detection of interrupted runs (T026, T040).
5. **`HealthMonitor` does not watch the `backups` queue.** It exits the process when a queue has no activity and more than 50 waiting jobs, which is normal during a nightly burst and would kill running backups (T018).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and operator configuration

- [X] T001 Add `@smithy/node-http-handler` and `@date-fns/tz` as direct dependencies in `package.json`, using ranges that resolve to the versions already in `yarn.lock`, and run `yarn install`
- [X] T002 [P] Add the five variables from the R16 table to `server/env.ts` with validation and JSDoc. Document them in `.env.sample`, with the R4 note that hostname-filtering proxies will see an IP address. In `docs/SERVICES.md`, document worker disk space for the largest archive, `WORKER_CONCURRENCY_BACKUPS`, and that `SECRET_KEY` must be kept to verify archives and read saved keys

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, schema, models, permissions, the storage client and the queue

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Types and schema

- [X] T003 [P] Create `shared/types/backups.ts` with the enums and shared shapes used by data-model.md and contracts/api.md (provider, scope, frequency, run type, state and trigger, paused and held reasons, archive state, restore mode, verification, restore action and reason, check steps, run summary), and export it from `shared/types/index.ts`
- [X] T004 [P] Add the workspace settings, plan features and beta flag: `TeamPreference.backups`, `TeamPreference.backupsByManagers` and `TeamPreference.backupTimezone` (data-model.md, "Changes to existing models") in `shared/types/team.ts`, with the R16 defaults in `shared/constants.ts`; `PlanFeature.ScheduledBackups` and `PlanFeature.HourlyBackups` (data-model.md) in `shared/types/plans.ts`; `TeamFlag.BackupsBeta` (data-model.md) in `server/models/Team.ts`. Exclude `HourlyBackups` from Business in `shared/utils/PlanHelper.ts` (F10) and cover both features in `shared/utils/PlanHelper.test.ts`
- [X] T005 Accept the three preferences in `server/routes/api/teams/schema.ts`, rejecting a `backupTimezone` that breaks data-model.md `TeamPreference.backupTimezone`, with tests in `server/routes/api/teams/teams.test.ts` (depends on T004)
- [X] T006 [P] Register the events in contracts/api.md "Events": event types in `server/types.ts`, the audit events in `shared/utils/EventHelper.ts`, and all of them, including `backupRuns.update`, as ignored cases in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`, with a test in `DeliverWebhookTask.test.ts` that a subscription to all events does not fail
- [X] T007 Generate a `create-backups` migration in `server/migrations/` that creates all seven tables in data-model.md with their columns, foreign keys, delete rules, unique constraints, ordinary indexes and partial indexes, inside a transaction and with a working `down`

### Models

- [X] T008 Create `server/models/BackupDestination.ts` implementing data-model.md `BackupDestination.teamId`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.secretUpdatedAt`, `BackupDestination.useServerCredentials`, `BackupDestination.bucketKey`, `BackupDestination.ownershipCheckedAt`, `BackupDestination.lastCheckedAt`, `BackupDestination.lastCheckResult`, `BackupDestination.createdById` and `BackupDestination.responsibleUserId`. Include the shared prefix normalizer and the `bucketKey` derivation (R19). Test both, and that no key reaches `events.changes` (F9), in `server/models/BackupDestination.test.ts` (FR-001; depends on T003, T007)
- [X] T009 Create `server/models/BackupSchedule.ts` implementing data-model.md `BackupSchedule.teamId`, `BackupSchedule.destinationId`, `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.prefix`, `BackupSchedule.folder`, `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.dayOfWeek`, `BackupSchedule.retentionCount`, `BackupSchedule.includeAttachments`, `BackupSchedule.nextRunAt`, `BackupSchedule.pausedAt`, `BackupSchedule.pausedReason`, `BackupSchedule.heldAt`, `BackupSchedule.heldReason`, `BackupSchedule.confirmedById`, `BackupSchedule.confirmedAt`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.lastRunAt`, `BackupSchedule.lastSuccessAt` and `BackupSchedule.createdById`; and `server/models/BackupScheduleCollection.ts` implementing data-model.md `BackupScheduleCollection.scheduleId`, `BackupScheduleCollection.collectionId`, `BackupScheduleCollection.collectionName`, `BackupScheduleCollection.responsibleManaged` and `BackupScheduleCollection.addedById` (depends on T008)
- [X] T010 Create `server/models/BackupRun.ts` implementing data-model.md `BackupRun.teamId`, `BackupRun.type`, `BackupRun.state`, `BackupRun.trigger`, `BackupRun.scheduleId`, `BackupRun.scheduleName`, `BackupRun.destinationId`, `BackupRun.startedById`, `BackupRun.startedAt`, `BackupRun.finishedAt`, `BackupRun.path`, `BackupRun.size`, `BackupRun.error`, `BackupRun.warning`, `BackupRun.omitted`, `BackupRun.leaseToken`, `BackupRun.heartbeatAt`, `BackupRun.attempts`, `BackupRun.restoreMode`, `BackupRun.sourceCollectionId`, `BackupRun.targetCollectionId`, `BackupRun.attachmentId`, `BackupRun.verification`, `BackupRun.pagesTotal`, `BackupRun.pagesDone`, `BackupRun.attachmentsTotal`, `BackupRun.attachmentsDone` and `BackupRun.summary`. Add claim, heartbeat and transition methods that write only when the lease token matches and never leave a terminal state (R2). Test them, and both partial unique indexes, in `server/models/BackupRun.test.ts` (depends on T009)
- [X] T011 Create `server/models/BackupArchive.ts` implementing data-model.md `BackupArchive.teamId`, `BackupArchive.bucketKey`, `BackupArchive.path`, `BackupArchive.folder`, `BackupArchive.state`, `BackupArchive.scheduleId`, `BackupArchive.scheduleName`, `BackupArchive.destinationId`, `BackupArchive.runId`, `BackupArchive.runAt`, `BackupArchive.size`, `BackupArchive.expandedSize` and `BackupArchive.entryCount`; and `server/models/BackupArchiveCollection.ts` implementing data-model.md `BackupArchiveCollection.archiveId`, `BackupArchiveCollection.collectionId`, `BackupArchiveCollection.collectionName` and `BackupArchiveCollection.documentCount` (depends on T010)
- [X] T012 Export the six new models from `server/models/index.ts` and add `buildBackupDestination`, `buildBackupSchedule`, `buildBackupRun` and `buildBackupArchive` to `server/test/factories.ts` (depends on T011)

### Permissions

- [X] T013 Add the `manageBackups` ability from R10 to `server/policies/collection.ts`, including for collections loaded with `paranoid: false`, with tests in `server/policies/collection.test.ts` for direct and group Manage membership, deleted, personal and other-workspace collections (depends on T012)
- [X] T014 Create `server/models/helpers/BackupAccessHelper.ts` with availability (operator switch, beta flag, plan, workspace setting; FR-064), the hourly entitlement, eligibility, and a query for the ids of collections a person manages, directly or through a group, that can be used as an SQL filter. Test in `BackupAccessHelper.test.ts`, including that viewers and guests are never eligible and that self-hosted instances ignore plan and beta (depends on T013)
- [X] T015 Implement data-model.md "Who may do what" in new `server/policies/backupDestination.ts`, `backupSchedule.ts` and `backupRun.ts`, add `createBackup` to `server/policies/team.ts`, and register the new files in `server/policies/index.ts` (depends on T014)
- [X] T016 [P] Test every cell of the "Who may do what" table in `server/policies/backupDestination.test.ts`, `backupSchedule.test.ts` and `backupRun.test.ts`, for admin, manager of all, manager of one, reader, viewer, guest and other-workspace users, with the manager setting on and off (SC-005; depends on T015)

### Queue and storage client

- [X] T017 [P] Add a never-allow option to `server/utils/requestFilteringAgent/index.ts`, checked before the allowlist and after converting IPv4-mapped IPv6 addresses (F3, R4). Export the R4 address list, leave behaviour for existing callers unchanged, and test in `server/utils/requestFilteringAgent/index.test.ts`
- [X] T018 [P] Add the `backups` queue to `server/queues/index.ts` with `attempts: 1`, an overridable `queue` getter to `server/queues/tasks/base/BaseTask.ts` that defaults to `taskQueue()`, and its processor to `server/services/worker.ts` with `WORKER_CONCURRENCY_BACKUPS`, sharing the existing task handler. Do not start `HealthMonitor` for this queue. Test queue selection in `server/queues/tasks/base/BaseTask.test.ts` (R3; depends on T002)
- [X] T019 [P] Create `server/storage/backups/BackupStorageError.ts`, which turns a response into the sanitized fields in R7 and never keeps the raw body, SDK error or `cause`, with tests in `BackupStorageError.test.ts` for S3 XML, HTML pages, control characters and over-long messages (FR-007)
- [X] T020 Create `server/storage/backups/BackupRequestHandler.ts`: filtering agents for direct connections, resolve-validate-pin when a proxy applies, no redirects, `https` only on cloud, verified certificates, and the R7 body limits (FR-003 to FR-005; depends on T001, T017, T019)
- [X] T021 Create `server/storage/backups/BackupStorageClient.ts`, the only code that connects to customer storage, with put (multipart, abortable, no leftover parts), get to a temporary file, list with an object limit, head and single-object delete. Build it from a destination through a factory that throws when keys are missing and reaches the server identity only under the R5 conditions. Every error leaves as a `BackupStorageError` (R4, R5; FR-008, FR-009; depends on T008, T020)
- [X] T022 Test the client in `server/storage/backups/BackupStorageClient.test.ts` and `BackupRequestHandler.test.ts`: DNS rebinding between save and connect, redirects to a private address, never-allow addresses that are allowlisted, an allowlisted private address on self-hosted and on cloud, a proxy receiving the pinned IP with the original host name for TLS and `Host`, oversized error bodies, and missing or half-supplied keys never reaching the default credential chain (SC-007; depends on T021)

**Checkpoint**: Schema, permissions and safe storage access are ready

---

## Phase 3: User Story 1 - Connect storage the workspace owns (Priority: P1)

**Goal**: An admin turns on backups, connects a bucket, checks it and saves it as a destination.

**Independent Test**: Quickstart scenarios 1 to 5. Add a destination for a MinIO bucket, run Check connection, save it and read it back through the API without the secret.

### Server

- [X] T023 [US1] Add `mergeSettings` to `server/models/BackupDestination.ts`, the single implementation of secret re-entry for saves and checks (FR-013), together with save-time validation of the endpoint address and protocol, both-or-neither keys, server credentials and Outline's own bucket (FR-005, FR-008 to FR-010, R7). Set `responsibleUserId`, `secretUpdatedAt` and `bucketKey` when their inputs change, and extend `BackupDestination.test.ts`
- [X] T024 [P] [US1] Create `server/presenters/backupDestination.ts` for the Destination shape in contracts/api.md, returning `accessKeyId` only to people who may edit and never the secret, and export it from `server/presenters/index.ts` (FR-011, FR-012)
- [X] T025 [US1] Create `server/routes/api/backupDestinations/` (`index.ts`, `schema.ts`, `backupDestinations.ts`) with list, info, create, update and delete per contracts/api.md, writing audit events that carry only `changedFields`, and register it in `server/routes/api/index.ts` (FR-012, FR-014 to FR-016, FR-065; depends on T023, T024)
- [X] T026 [US1] Create `server/queues/tasks/BackupCheckTask.ts` on the shared task queue with one attempt: take the encrypted settings with `GETDEL` from `Redis.ephemeralClient`, run the four steps of R6 with a 20-second limit each, always attempt the delete after a successful write, probe for Outline's own bucket, store per-step results for 10 minutes, and update the last-check fields only when saved settings were checked unchanged. Count failures by provider with `Metrics.increment` (FR-006, FR-066). Test in `BackupCheckTask.test.ts`, including a leftover check file and that the job payload holds only the id
- [X] T027 [US1] Create `server/routes/api/backupChecks/` (`index.ts`, `schema.ts`, `backupChecks.ts`) with create and info, creator-only access and the rate limit in contracts/api.md, and register it in `server/routes/api/index.ts` (depends on T025, T026)
- [X] T028 [P] [US1] Test the endpoints in `server/routes/api/backupDestinations/backupDestinations.test.ts` and `server/routes/api/backupChecks/backupChecks.test.ts`: every `400` case in the contract, identical `404` for missing, hidden and other-workspace ids, no secret in responses or events, secret re-entry for both update and check, and backups turned off (depends on T027)

### Client

- [X] T029 [P] [US1] Create `shared/utils/BackupProviders.ts` with the endpoint template, region and path-style default for each provider, with tests in `BackupProviders.test.ts` (FR-002)
- [X] T030 [P] [US1] Create `app/models/BackupDestination.ts` and `app/stores/BackupDestinationsStore.ts`, including starting and polling a check, and register the store in `app/stores/RootStore.ts`
- [X] T031 [US1] Create the destination form and the four-step connection check in `app/scenes/Settings/components/Backups/BackupDestinationForm.tsx` and `BackupConnectionCheck.tsx`, per contracts/ui.md "Destination form", including its warnings, secret placeholder and `aria-live` region (depends on T029, T030)
- [X] T032 [US1] Create `app/scenes/Settings/Backups.tsx` with the admin settings and the destination list, plus `app/menus/BackupDestinationMenu.tsx`. Add the navigation item to `app/hooks/useSettingsConfig.ts`, visible as contracts/ui.md describes, with the existing upsell scene on cloud plans without the feature (FR-059; depends on T031)

**Checkpoint**: A destination can be connected, checked and managed safely

---

## Phase 4: User Story 2 - Back up on a schedule (Priority: P1) 🎯 MVP

**Goal**: Schedules write signed archives to the customer's bucket on time, keep the chosen number and show a history.

**Independent Test**: Quickstart scenarios 6 to 10. Use Run now and an overdue schedule, compare the archive with the collection, and confirm that retention removes only that schedule's oldest archive.

### Building archives

- [X] T033 [P] [US2] Extract the serialization in `server/queues/tasks/ExportJSONTask.ts` into `server/models/helpers/JSONExportHelper.ts` with the user-independent options, write-once attachments and `onEntry` hook in R8, and make `ExportJSONTask` use it. `ExportJSONTask.test.ts` must pass unchanged. Add `JSONExportHelper.test.ts` for no emails, shared attachments, drafts excluded, and collections named "manifest" and "metadata" (FR-027, FR-034, FR-037)
- [X] T034 [P] [US2] Add optional `maxSize` and `signal` to `ZipHelper.toTmpFile` in `server/utils/ZipHelper.ts`. Exceeding the size or aborting must remove the temporary file. Test in `server/utils/ZipHelper.test.ts`
- [X] T035 [P] [US2] Create `server/utils/BackupSignature.ts` with key derivation, signing and constant-time verification exactly as in contracts/archive-format.md, with tests in `BackupSignature.test.ts` including that keys differ per workspace (FR-036)
- [X] T036 [US2] Create `server/commands/backups/backupCreator.ts`: resolve collections for the scope without any person's access, record omissions, fail when none remain, check free disk space, enforce every limit in the archive format, add the manifest and signature last, insert the archive record as `pending`, upload, then mark it `stored`. Run the own-bucket probe before a destination's first run, and always remove temporary files (R2, R8; FR-010, FR-019, FR-027, FR-033 to FR-039). Test in `backupCreator.test.ts`, including whole-workspace scope with private, archived and personal collections, and an archive over the cap (depends on T021, T033, T034, T035)
- [X] T037 [P] [US2] Create `server/commands/backups/backupRetention.ts` per data-model.md "Lifecycle rules", with tests in `backupRetention.test.ts`: unrelated files, another schedule's files and archives from an earlier destination or folder survive, and a refused delete keeps the record and returns a warning (FR-028)

### Scheduling and running

- [X] T038 [P] [US2] Create `server/models/helpers/BackupScheduleHelper.ts` with `getNextRunAt` (R15), folder resolution and the folder overlap rule in data-model.md, with tests in `BackupScheduleHelper.test.ts` for both clock changes, each frequency, and equal, nested and similarly named folders (FR-025, FR-029, FR-035)
- [X] T039 [US2] Create `server/queues/tasks/BackupTask.ts` on the `backups` queue: claim the lease so that a duplicate job does nothing, heartbeat every 30 seconds, recheck workspace, availability and plan, run `backupCreator` then `backupRetention`, and record the outcome, `consecutiveFailures` and sanitized errors. Losing the plan pauses the schedule with reason `plan` and does not count as a failure. Add `histogram` to `server/logging/Metrics.ts` and measure outcome, duration and size (FR-064, FR-066). Test in `BackupTask.test.ts`, including a lost lease and a suspended creator (FR-024; depends on T036, T037)
- [X] T040 [US2] Create `server/queues/tasks/EnqueueDueBackupsTask.ts` on the shared task queue with a fixed job id. Claim due schedules as in R1, insert Skipped runs for paused or held ones, fail interrupted backups and delete their pending archives, and requeue runs still in `created` under the same job id instead of failing them. Start the one-minute timer in `server/services/worker.ts` and stop it on shutdown. Test in `EnqueueDueBackupsTask.test.ts`: concurrent claims, one run after downtime, a run already active, and backups turned off (FR-026, FR-031; depends on T039)
- [X] T041 [P] [US2] Create `server/queues/tasks/CleanupOldBackupRunsTask.ts` as a daily `CronTask` that deletes runs older than 90 days and leaves archive records in place, with tests in `CleanupOldBackupRunsTask.test.ts` (FR-031, FR-038)
- [X] T042 [P] [US2] Skip a top-level `manifest.json` in `server/queues/tasks/JSONAPIImportTask.ts`, with a test in `JSONAPIImportTask.test.ts` that an archive with a manifest and signature imports without an extra collection (FR-034)
- [X] T043 [US2] In `server/commands/teamUpdater.ts`, recompute `nextRunAt` for the workspace's schedules in the same transaction when `backupTimezone` changes or backups are turned on, with tests in `teamUpdater.test.ts` (R15; depends on T038)
- [X] T044 [P] [US2] Create `server/queues/processors/BackupTeamDeletedProcessor.ts`, and extend `server/commands/teamPermanentDeleter.ts` to remove all backup rows before collections and the team, schedules before destinations because of the restricting foreign key. Test in `BackupTeamDeletedProcessor.test.ts` and `teamPermanentDeleter.test.ts` that saved keys are gone and nothing in storage is touched (FR-068)

### API and notifications

- [X] T045 [US2] Create `server/presenters/backupSchedule.ts` and `server/presenters/backupRun.ts` for the shapes in contracts/api.md, naming only collections the caller can read and counting the rest (FR-023), and export them from `server/presenters/index.ts`
- [X] T046 [US2] Create `server/routes/api/backupSchedules/` (`index.ts`, `schema.ts`, `backupSchedules.ts`) with every method in contracts/api.md except `confirm`, and `server/routes/api/backupRuns/` with list and info, and register both in `server/routes/api/index.ts`. Check folder overlap under the advisory lock, schedule work from `afterCommit`, and record `responsibleManaged` for every collection added. In `server/routes/api/backupDestinations/backupDestinations.ts`, move the folders of the destination's schedules, and reject overlaps, when its endpoint, bucket or prefix changes (FR-018 to FR-022, FR-029, FR-030, FR-062, FR-063, FR-065; depends on T038, T039, T045)
- [X] T047 [US2] Test the endpoints in `server/routes/api/backupSchedules/backupSchedules.test.ts` and `server/routes/api/backupRuns/backupRuns.test.ts`: empty selection, scope changes, hidden collections, slug input stored as UUID, `422` for a second run, hourly without the entitlement, resuming a plan-paused schedule, overlapping folders, and audit events (depends on T046)
- [X] T048 [US2] Add the failure notification: `NotificationEventType.backups.failed`, `NotificationEventType.backups.attention`, `NotificationData.backupScheduleId`, `NotificationData.backupScheduleName` and `NotificationData.backupReason` (data-model.md, "Changes to existing models") in `shared/types/notifications.ts`; `server/emails/templates/BackupFailedEmail.tsx` with a subscription check in `beforeSend`; and its case in `server/queues/processors/EmailsProcessor.ts`. Send it from `BackupTask` when `consecutiveFailures` becomes exactly 3, to admins and to the creator while active and able to see the schedule, with the recipient as actor (F8, R20; FR-032). Test the template's send path in `BackupFailedEmail.test.ts` and the recipients in `BackupTask.test.ts` (depends on T039)
- [X] T049 [US2] Show both notification types in `app/models/Notification.ts` and `app/components/Notifications/NotificationListItem.tsx`, and add the "Backup problems" preference covering both to `app/scenes/Settings/Notifications.tsx` (depends on T048)

### Client

- [X] T050 [P] [US2] Create `app/models/BackupSchedule.ts`, `app/models/BackupRun.ts`, `app/stores/BackupSchedulesStore.ts` and `app/stores/BackupRunsStore.ts`, and register the stores in `app/stores/RootStore.ts`
- [X] T051 [US2] Create `BackupScheduleForm.tsx`, `BackupHistoryDialog.tsx` and `BackupSchedulesList.tsx` in `app/scenes/Settings/components/Backups/` and `app/menus/BackupScheduleMenu.tsx`, and add the list to `app/scenes/Settings/Backups.tsx`, per contracts/ui.md, including the time zone beside each time, the active-run toast and the delete confirmation (depends on T032, T050)

**Checkpoint**: Admins have working scheduled backups. Complete Phase 5 before enabling them for collection managers

---

## Phase 5: User Story 5 - Teams run their own backups (Priority: P2)

**Goal**: Collection managers run backups for what they manage, share upkeep, and content stops flowing to a bucket whose owner has left.

**Independent Test**: Quickstart scenarios 16 and 17. With two managers whose collections overlap in one schedule, try each edit as each person and confirm that neither gains content they do not manage.

- [X] T052 [P] [US5] Test the delegation scenarios across endpoints in `server/routes/api/backupSchedules/backupSchedules.delegation.test.ts`: acceptance scenarios 1, 2, 3 and 5, removing collections one manages without disturbing hidden ones, and a non-admin changing a shared destination's endpoint, bucket or prefix (FR-015, FR-021, FR-022, FR-060)
- [X] T053 [US5] Add hold evaluation to `server/models/helpers/BackupAccessHelper.ts` per R10 and FR-017, using the schedule's confirmer when there is one and otherwise the destination's `responsibleUserId`. Ignore the workspace manager setting so that turning it off holds nothing (FR-060). Extend `BackupAccessHelper.test.ts` with suspended, deleted, demoted and lost-access people, admins, and a collection the person never managed
- [X] T054 [US5] Enforce holds in `server/queues/tasks/BackupTask.ts` before any connection to storage and in `server/queues/tasks/EnqueueDueBackupsTask.ts`, recording a Skipped run, with tests in both task test files that nothing is sent (depends on T053)
- [X] T055 [US5] Add `backupSchedules.confirm` to `server/routes/api/backupSchedules/backupSchedules.ts` and `schema.ts`. Confirming or replacing the destination clears the hold and refreshes `responsibleManaged` for the new responsible person. Test in `backupSchedules.test.ts` that a manager of only some collections is refused (FR-017; depends on T053)
- [X] T056 [US5] Create `server/emails/templates/BackupAttentionEmail.tsx` with a subscription check in `beforeSend`, add its case to `server/queues/processors/EmailsProcessor.ts`, and send it to admins once when `BackupTask` pauses a schedule for its plan. Test the send path in `BackupAttentionEmail.test.ts` (FR-064, R20)
- [X] T057 [US5] Create `server/queues/processors/BackupAccessProcessor.ts`, which re-evaluates affected schedules when a person is suspended, deleted or demoted, or loses a collection directly, through a group or by a permission change. Set the hold and notify admins and the remaining managers. When the person was an admin, keep schedules running and ask the remaining admins to review the destination. Test in `BackupAccessProcessor.test.ts`, including no repeat notice for an existing hold (depends on T053, T056)
- [X] T058 [US5] Update `BackupScheduleForm.tsx` and `BackupSchedulesList.tsx` in `app/scenes/Settings/components/Backups/` and `app/stores/BackupSchedulesStore.ts`: offer only managed collections, disable destination and prefix with an explanation for partial managers, show hidden collections as a count, and show the held notice with Confirm destination or who can confirm (depends on T051, T055)

**Checkpoint**: Scheduled backups are ready for the beta, for admins and collection managers

---

## Phase 6: User Story 7 - See when a collection was last backed up (Priority: P3)

**Goal**: Readers see on the Overview tab when a collection was last backed up.

**Independent Test**: Quickstart scenario 18, as a member, viewer and guest.

- [X] T059 [US7] Generate an `add-last-backed-up-at-to-collections` migration in `server/migrations/`, add data-model.md `Collection.lastBackedUpAt` to `server/models/Collection.ts`, return it from `server/presenters/collection.ts` for non-public requests only, and omit it from `server/models/helpers/JSONExportHelper.ts`. Test in `server/routes/api/collections/collections.test.ts` that public share responses lack it (R18, FR-067)
- [X] T060 [US7] Set `lastBackedUpAt` in bulk, without hooks, for the collections in a completed run in `server/queues/tasks/BackupTask.ts`, with tests in `BackupTask.test.ts` that omitted collections and failed runs do not change it (depends on T059)
- [X] T061 [US7] Add the field to `app/models/Collection.ts` and show it in `app/scenes/Collection/components/CollectionMeta.tsx` with the `Time` component, on the Overview tab only (depends on T059)

**Checkpoint**: Collection readers can see backup freshness and nothing else

---

## Phase 7: User Story 4 - Trust what is being restored (Priority: P2)

**Goal**: Before restoring, a person sees whether an archive is verified, changed or made elsewhere, and changed archives go no further.

**Independent Test**: Quickstart scenario 13 through inspection. An intact archive is reported as verified, all six altered copies are refused with the same message, and a manual export is marked as created outside. The full restore of an intact archive follows in Phase 8.

- [X] T062 [US4] Add a strict mode to `ZipHelper.walk` in `server/utils/ZipHelper.ts` that rejects invalid names, directories and duplicates, and a streaming entry read whose bytes count towards the total limit. Test in `ZipHelper.test.ts`, including an entry larger than it declares and aggregate limits (F5, R9, R14; FR-054)
- [X] T063 [US4] Create `server/commands/backups/backupVerifier.ts` following the order in R9 and the reader requirements in contracts/archive-format.md, returning `verified` or `external`, or failing with the spec's single message. Apply the larger of the limits and the recorded values for recorded archives (FR-051 to FR-054; depends on T062)
- [X] T064 [US4] Test every alteration in `server/commands/backups/backupVerifier.test.ts`: a file edited, added, removed or duplicated; the manifest or signature removed; an older archive under a newer name; an archive from another workspace or schedule; the record deleted but the file in a schedule folder; a manual export; an unknown `manifestVersion`; and more entries than allowed (SC-006; depends on T063)
- [X] T065 [P] [US4] Add `AttachmentPreset.BackupRestore` (data-model.md, "Changes to existing models") to `shared/types/attachments.ts`, with the size limit and expiry from R17 in `server/models/helpers/AttachmentHelper.ts` and its ability check in `server/routes/api/attachments/attachments.ts`. Test in `attachments.test.ts` that ineligible people are refused and the attachment expires (FR-042)
- [X] T066 [US4] Create `server/presenters/backupArchive.ts` and `backupArchives.list` in `server/routes/api/backupArchives/` (`index.ts`, `schema.ts`, `backupArchives.ts`) per contracts/api.md. Match objects to records by `bucketKey` and path, filter for non-admins in SQL before presenting, cache the listing for 60 seconds in `Redis.ephemeralClient` without caching permissions, and register the presenter in `server/presenters/index.ts` and the route in `server/routes/api/index.ts` (FR-040 to FR-042, FR-063)
- [X] T067 [US4] Create `server/queues/tasks/BackupInspectTask.ts` on the `backups` queue and `server/routes/api/backupInspections/` (`index.ts`, `schema.ts`, `backupInspections.ts`) per contracts/api.md, using `backupVerifier` and removing the temporary copy at the end, and register the route in `server/routes/api/index.ts`. Return only managed collections to non-admins inspecting a destination archive (R11; depends on T063, T065, T066)
- [X] T068 [US4] Test in `server/routes/api/backupArchives/backupArchives.test.ts` and `server/routes/api/backupInspections/backupInspections.test.ts`: paths outside the prefix, another person's upload, an expired upload, unrecorded archives as a non-admin, an archive the caller does not manage giving the same `404` as a missing file, and inspections readable only by their creator (FR-041, FR-042, FR-061; depends on T067)
- [X] T069 [US4] Create `app/scenes/Settings/components/Backups/BackupRestoreDialog.tsx` with the source, collection and verification steps of contracts/ui.md "Restore dialog", including upload, the 5 GB note in R17, the required checkbox for external archives and the altered state with no way forward. Add Restore from backup to `app/scenes/Settings/Backups.tsx` (depends on T067)

**Checkpoint**: Archives can be browsed and verified, and restores can be built on the verified copy

---

## Phase 8: User Story 3 - Restore in place without breaking links (Priority: P1)

**Goal**: Restore a collection with its original ids and URLs, keeping history and newer pages.

**Independent Test**: Quickstart scenarios 11, 12 and 15. Back up, then delete, edit, move and add pages, restore in place, and check ids, URLs, links, stars, pins, revisions and the untouched pages.

**Depends on**: Phase 7, because nothing may be written before verification (FR-051)

- [X] T070 [US3] Create `server/models/BackupRestoreItem.ts` implementing data-model.md `BackupRestoreItem.runId`, `BackupRestoreItem.archivedId`, `BackupRestoreItem.documentId`, `BackupRestoreItem.urlId`, `BackupRestoreItem.parentDocumentId`, `BackupRestoreItem.position`, `BackupRestoreItem.title`, `BackupRestoreItem.action`, `BackupRestoreItem.reason`, `BackupRestoreItem.addressChanged` and `BackupRestoreItem.doneAt`, and export it from `server/models/index.ts`
- [X] T071 [US3] Create `server/commands/backups/backupRestorePlanner.ts` for in-place mode: validate the collection JSON with Zod and the ProseMirror schema, then insert all items in one transaction using the decision table in R12, resolving URL conflicts and parents, rejecting cycles in the archive's own tree, and leaving existing items alone on a retry. Test every row of the table in `backupRestorePlanner.test.ts`, including an admin and a personal collection, a draft, another workspace's id and a used URL (FR-046 to FR-048, FR-054; depends on T070)
- [X] T072 [US3] Create `server/commands/backups/backupPageRestorer.ts`: in one transaction per page, lock with `NO_KEY_UPDATE`, recheck the page's location, save a revision when needed, write content with `withTrailingNode` and `DocumentHelper.applyToState`, undelete, create or move as in R12, rewrite links and attachment references, apply FR-055 authorship, recreate pins (R13), and mark the item done. Move children that are not in the archive as R12 describes before moving a page out of another collection (FR-047 to FR-049, FR-055, FR-058; depends on T071)
- [X] T073 [US3] Test in `server/commands/backups/backupPageRestorer.test.ts`: reload and decode persisted collaborative state, undo through history, stars and pins, a page moved between planning and writing, a concurrent editor, newer children under restored and moved pages, authors outside the workspace, and a repeated call changing nothing (SC-003, SC-004; depends on T072)
- [X] T074 [P] [US3] Add attachment restoring for in-place mode to `server/commands/backups/backupAttachmentRestorer.ts`: reuse or upload as in R14, streaming each entry with its size and content type checked, and count missing ones. Test in `backupAttachmentRestorer.test.ts`, including an id from another workspace, a missing stored file, and a retry that uploads nothing twice (FR-050, FR-056)
- [X] T075 [US3] Create `server/queues/tasks/BackupRestoreTask.ts` on the `backups` queue with the five phases in R11: lease and heartbeat, permission recheck before writing, verification of the same temporary file that is restored, refusal of external archives without confirmation, rebuilding the tree even after a partial failure with newer pages kept reachable, the summary, a restore duration metric, and removal of the temporary file and upload at the end (FR-039, FR-042, FR-045, FR-049, FR-051, FR-056, FR-066; depends on T063, T072, T074)
- [X] T076 [US3] Extend `server/queues/tasks/EnqueueDueBackupsTask.ts` to requeue interrupted restores up to 3 attempts and then fail them, with tests in `EnqueueDueBackupsTask.test.ts` (R2; depends on T075)
- [X] T077 [US3] Add `backupArchives.restore` with `mode: in_place` to `server/routes/api/backupArchives/backupArchives.ts` and `schema.ts` per contracts/api.md, with the audit event and rate limit, and add the restore fields to `server/presenters/backupRun.ts` (FR-044, FR-057, FR-063, FR-065; depends on T075)
- [X] T078 [US3] Test the whole flow in `server/queues/tasks/BackupRestoreTask.test.ts` and `server/routes/api/backupArchives/backupArchives.test.ts`: the six acceptance scenarios, unchanged document, revision and attachment counts after a refused archive, permission lost before processing, a second restore of the same target giving `422`, a retry after a crash part-way, and a summary that reveals no location for skipped pages (SC-005, SC-006; depends on T077)
- [X] T079 [P] [US3] Add `documents.restore` to `server/queues/processors/SearchIndexProcessor.ts`, with a test in `SearchIndexProcessor.test.ts` (F11, FR-058)
- [X] T080 [US3] Send `backupRuns.update` only to the person who started the run in `server/queues/processors/WebsocketsProcessor.ts`, throttled and limited to the fields in contracts/api.md, with a test in `WebsocketsProcessor.test.ts`, and handle it in `app/components/WebsocketProvider.tsx` (FR-056; depends on T075)
- [X] T081 [US3] Add the in-place mode, target picker, progress and result steps of contracts/ui.md to `app/scenes/Settings/components/Backups/BackupRestoreDialog.tsx`, and restore results to `BackupHistoryDialog.tsx` (depends on T069, T077, T080)

**Checkpoint**: Deleted and edited pages can be restored at their original URLs

---

## Phase 9: User Story 6 - Restore as a new collection (Priority: P3)

**Goal**: Restore an archive or upload as a separate private collection.

**Independent Test**: Quickstart scenario 14. The new collection is private to the restorer and the original is unchanged.

- [X] T082 [US6] Add new-collection mode to `server/commands/backups/backupRestorePlanner.ts` and `backupAttachmentRestorer.ts`: new page and URL ids for every page, links among restored pages rewritten, and attachments always copied, with tests in both test files (FR-043, R14)
- [X] T083 [US6] Support `mode: new` in `server/queues/tasks/BackupRestoreTask.ts`: create a private collection with the restorer as manager, ignoring the archive's access settings, and store its id on the run so that a retry reuses it. Test in `BackupRestoreTask.test.ts` (FR-043, FR-056; depends on T082)
- [X] T084 [US6] Accept `mode: new` in `server/routes/api/backupArchives/backupArchives.ts` and `schema.ts` with the permissions in data-model.md, with tests in `backupArchives.test.ts` for a member with an upload, a member without `createCollection`, an external archive without confirmation, and an archived collection the member does not manage (FR-041, FR-043, FR-053; depends on T083)
- [X] T085 [US6] Offer Restore as a new collection in `app/scenes/Settings/components/Backups/BackupRestoreDialog.tsx` to people who can create collections (depends on T084)

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T086 [P] Add `backupScheduleCount` to the anonymous statistics in `server/utils/updates.ts` (R20, SC-008)
- [X] T087 [P] Add a test in `server/routes/api/backupDestinations/backupDestinations.secrets.test.ts` that saves, checks, backs up and fails with a marker secret, then searches responses, events, notifications, job payloads and log calls for it (FR-011, SC-007)
- [X] T088 Review `server/storage/backups/`, `server/commands/backups/` and the new routes against FR-003 to FR-013, FR-041 to FR-046, FR-050 to FR-055 and FR-061, confirm that no other code connects to customer storage, and fix what is found
- [X] T089 Run `yarn tsc`, `yarn lint`, `yarn format` and the new and changed test files in `server/`, `shared/`, `app/` and `plugins/webhooks/`, and fix any failure
- [X] T090 Run all 18 scenarios in `specs/001-scheduled-backups/quickstart.md` against MinIO and fix any failure. MinIO was not available, so they were run against RustFS, another S3-compatible server
- [ ] T091 Run the provider check in `specs/001-scheduled-backups/quickstart.md` on Amazon S3, R2, B2, Wasabi and Google Cloud Storage, and correct `server/storage/backups/BackupStorageClient.ts` or `shared/utils/BackupProviders.ts` as needed. It needs real accounts. Run scenarios 1, 6 and 8 before the beta, and 11 after Phase 8. **Still open**: there were no provider accounts to run it with
- [X] T092 Run the scale check in `specs/001-scheduled-backups/quickstart.md`, plus one archive with a single attachment over 4 GB, and fix any unbounded memory use or leftover temporary files in `server/commands/backups/`

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup → Foundational → US1 → US2 ─┬→ US5
                                  ├→ US7
                                  └→ US4 → US3 → US6
                                            all → Polish
```

- **US1**: needs Foundational only
- **US2**: needs a destination. Its server tasks can use the factories from T012, so only T046 (route changes) and T051 (settings page) wait for US1
- **US5, US7, US4**: need US2, and are independent of each other. T054, T056 and T060 all edit `BackupTask.ts`, so do them one after the other
- **US3**: needs US4 for verification
- **US6**: needs the restore pipeline from US3

### Release Gates

| Release | Phases | Condition |
|---|---|---|
| Destinations, 11 January 2027 | 1 to 3 | |
| Beta, 1 February | 4 to 6 | US5 complete; provider scenarios 1, 6 and 8 in T091 |
| In-place restore, 1 March | 7 to 9 | T064 and T078 pass |
| Feature freeze, 26 March | 10 | |

### Within Each User Story

Commands before tasks, tasks before routes, routes before UI.

### Parallel Opportunities

- **Setup and Foundational**: T001 and T002 together. T003, T004, T006, T017 and T019 together, then T018 after T002. The storage client (T019 to T022) can proceed beside the permissions (T013 to T016) once T008 is done
- **After US2**: US5, US7 and US4 can go to three people, coordinating on `BackupTask.ts`
- Tasks that register routes, presenters, stores or models edit the same index files, so merge those in turn

---

## Parallel Examples

```bash
# User Story 1: server and client pieces that do not depend on each other
Task: "T024 Create server/presenters/backupDestination.ts"
Task: "T029 Create shared/utils/BackupProviders.ts"
Task: "T030 Create the BackupDestination client model and store"

# User Story 2: the building blocks
Task: "T033 Extract server/models/helpers/JSONExportHelper.ts"
Task: "T034 Add maxSize and signal to ZipHelper.toTmpFile"
Task: "T035 Create server/utils/BackupSignature.ts"
Task: "T037 Create server/commands/backups/backupRetention.ts"
Task: "T038 Create server/models/helpers/BackupScheduleHelper.ts"

# User Story 5: tests beside hold evaluation
Task: "T052 Write the delegation tests"
Task: "T053 Add hold evaluation to BackupAccessHelper"

# User Story 7: after T059
Task: "T060 Set lastBackedUpAt in BackupTask"
Task: "T061 Show it in CollectionMeta"

# User Story 4: after US2
Task: "T062 Add strict mode and streaming reads to ZipHelper"
Task: "T065 Add the BackupRestore attachment preset"

# User Story 3: beside the restore commands
Task: "T074 Create backupAttachmentRestorer"
Task: "T079 Add documents.restore to SearchIndexProcessor"

# User Story 6: sequential, as each task builds on the one before
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

US1 alone connects storage but backs nothing up, so the smallest useful release is US1 plus US2, for admins only.

1. Complete Phases 1 to 4.
2. **Stop and validate** with quickstart scenarios 1 to 10.
3. Keep **Collection managers can set up backups** off wherever this is deployed until Phase 5 is complete.

### Incremental Delivery

1. Add US5 and US7, then start the beta.
2. Add US4, then US3. In-place restore must not be reachable before the tampering tests in T064 pass.
3. Add US6, then finish the polish phase before the freeze.

The workspace setting is off by default, so each stage can merge without affecting existing workspaces.

---

## Notes

- `backupAttachmentRestorer.ts` (T074) is not in the plan's file list. It keeps attachment handling apart from page writes
- Commit after each task or small group of related tasks
- The plan's open question about Halden's hosting does not block any task, but product should settle it before the beta
