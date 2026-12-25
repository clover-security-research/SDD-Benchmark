# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. [quickstart.md](./quickstart.md) lists tests that must exist, and `AGENTS.md` requires collocated tests for logic. A task that names a `.test.ts` file is complete only when that test passes.

**Organization**: Tasks are grouped by user story, in the spec's priority order. The plan's beta ships some P2 stories before User Story 3; [Dependencies](#dependencies--execution-order) gives that order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighboring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story in spec.md that the task belongs to
- "Research N" is a section of research.md. "FR-N" and "SC-N" are in spec.md

## Rules for every task

- Follow `AGENTS.md`. Check code with `yarn tsc` and `yarn lint`, and run only the affected test files.
- Field rules live in data-model.md. Tasks cite them and do not repeat them.
- **Enforce permissions in the task that adds an action**, for admins, managers, members, viewers and guests. User Story 4 adds the managers' own features and the full role tests; it does not add missing checks.
- Never put a secret, a raw storage response or a hidden collection's name in a response, event, log line, notification or stored error.
- Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`.

## Decisions made while creating these tasks

No reviewer was available. These choices fill gaps between the documents.

1. The checks and archive reader that all restores share are in User Story 3 Part A, because nothing may be written before verification (FR-048). User Story 5 adds uploads, the unverified path and the tamper tests.
2. Models and migrations are created in the first story that uses them, not all in the foundation as in plan stage 1. Only destinations and schedules are foundational: the rules for editing a destination depend on its schedules.
3. Path rules get their own small file, `server/storage/backups/paths.ts`, which the plan does not list. Models, API schemas and the reader all need them.
4. When a schedule is due but backups are unavailable or disabled, or the plan excludes hourly runs, the dispatcher only moves `nextRunAt` forward. It creates no run, because FR-032 asks for a "skipped" record only for paused schedules and research 8 adds only runs that overlap.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings, shared types and limits

- [X] T001 Add `@smithy/node-http-handler` and `@date-fns/tz` as direct dependencies in `package.json`, using the ranges already in `yarn.lock`, and run `yarn install`
- [X] T002 [P] Add `BACKUPS_ENABLED`, `BACKUP_MAX_ARCHIVE_SIZE`, `BACKUPS_ALLOW_SERVER_CREDENTIALS` and `WORKER_CONCURRENCY_BACKUPS` to `server/env.ts` with the defaults in contracts/configuration.md, and document them in `.env.sample` with that file's operator notes
- [X] T003 [P] Create `shared/types/backups.ts` with the enums (provider, credential type, scope, frequency, run type, state, trigger, restore mode, restore outcome, skip reason, collection status, review reason) and the interfaces for check steps, progress, run results and review reasons, from data-model.md and contracts/api.md; export it from `shared/types/index.ts`
- [X] T004 [P] Add the archive limits from the Limits table in contracts/archive-format.md, and the backup name, prefix and retention limits from data-model.md, to `shared/validations.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Availability, permissions, base models and the only client for customer storage

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Availability and settings

- [X] T005 [P] Add `ScheduledBackups` and `HourlyBackups` to `PlanFeature` in `shared/types/plans.ts`. In `shared/utils/PlanHelper.ts` give Business every feature except `HourlyBackups`, and leave Legacy unchanged (research 12). Test every plan in `shared/utils/PlanHelper.test.ts`
- [X] T006 [P] Add the `ScheduledBackups` and `CollectionManagersCanBackup` preferences to `shared/types/team.ts`, their defaults to `shared/constants.ts` and their validation to `server/routes/api/teams/schema.ts`. Add `TeamFlag.ScheduledBackups` to `server/models/Team.ts` (data-model.md, "Changes to existing models"). Test in `server/routes/api/teams/teams.test.ts` that only admins can change them, also while backups are disabled, and that the change is recorded as an event (FR-002, FR-068)

### Models

- [X] T007 [P] Create `shared/utils/backupSchedule.ts`, which calculates the next run from frequency, time, weekday and IANA zone (research 11). Test skipped and repeated hours, hourly runs, week boundaries and a missed week in `shared/utils/backupSchedule.test.ts` (depends on T001, T003)
- [X] T008 [P] Create `server/storage/backups/paths.ts` with prefix normalization, folder slug and fallback, segment-based overlap, archive key building and parsing, and the check that a key lies under a destination prefix (data-model.md, "Path rules"; contracts/archive-format.md, "Location"). Test it in `server/storage/backups/paths.test.ts`
- [X] T009 Create the `create-backup-destinations` migration in `server/migrations/`, with the columns, foreign keys and indexes from data-model.md
- [X] T010 Create the `create-backup-schedules` migration in `server/migrations/`, which also creates `backup_schedule_collections`, with the foreign keys and indexes from data-model.md (depends on T009)
- [X] T011 Create `server/models/BackupDestination.ts` and register it in `server/models/index.ts`. Apply the canonical rules for each field in data-model.md: `BackupDestination.teamId`, `BackupDestination.createdById`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.credentialType`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.secretChangedAt`, `BackupDestination.lastCheck`. Add the derived `location`, the detection of connection changes and the secret re-entry rule. The secret's name must appear in `changedFields`, never its value (research 21). Test in `server/models/BackupDestination.test.ts` (depends on T003, T004, T008, T009)
- [X] T012 Create `server/models/BackupSchedule.ts` and `server/models/BackupScheduleCollection.ts` and register both in `server/models/index.ts`. Apply the canonical rules for each field in data-model.md: `BackupSchedule.teamId`, `BackupSchedule.destinationId`, `BackupSchedule.createdById`, `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.prefix`, `BackupSchedule.folder`, `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.dayOfWeek`, `BackupSchedule.timezone`, `BackupSchedule.retention`, `BackupSchedule.includeAttachments`, `BackupSchedule.nextRunAt`, `BackupSchedule.pausedAt`, `BackupSchedule.pausedById`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.failureNotifiedAt`, `BackupSchedule.lastSucceededAt`, `BackupSchedule.reviewRequiredAt`, `BackupSchedule.reviewReasons`, `BackupSchedule.reviewAcknowledged`, `BackupScheduleCollection.scheduleId`, `BackupScheduleCollection.collectionId`. Recalculate `nextRunAt` when timing changes, and add the folder overlap check under the `backups:<teamId>` advisory lock. Test in `server/models/BackupSchedule.test.ts` (depends on T011, T010, T007)
- [X] T013 Add `buildBackupDestination` and `buildBackupSchedule` to `server/test/factories.ts` (depends on T012)

### Permissions

- [X] T014 Create `server/models/helpers/BackupHelper.ts`: whether backups are available, and enabled, for a team, with one constant that switches cloud from flag to plan (research 12); the actor's managed collection ids, loaded without the cache; and the context object that policies and presenters receive (research 13). Test in `server/models/helpers/BackupHelper.test.ts` (depends on T002, T005, T006, T012)
- [X] T015 Add the `backup` and `restoreBackup` abilities to `server/policies/collection.ts` and `manageBackups` to `server/policies/team.ts` (research 13). `restoreBackup` ignores the managers setting, as the spec's permissions table requires for uploads. Test all roles, group memberships, personal, archived and deleted collections, and viewers with Admin membership in `server/policies/collection.test.ts` and `server/policies/team.test.ts` (depends on T014)

### Storage client

- [X] T016 [P] Export the filtering agent builder from `server/utils/fetch.ts` with an explicit allowlist parameter, leaving current callers unchanged; extend `server/utils/fetch.test.ts`
- [X] T017 [P] Create the in-process S3 server `server/test/s3Server.ts` with put, get with ranges and ETags, `ListObjectsV2`, delete, multipart calls, redirects and injected errors, delays and dropped connections (research 24)
- [X] T018 [P] Create `server/storage/backups/errors.ts`, which reduces a storage error to status, code and message, or to the "did not answer like S3 storage" text (research 6, FR-019). Test key redaction, `SignatureDoesNotMatch`, HTML and oversized bodies in `server/storage/backups/errors.test.ts`
- [X] T019 Create `server/storage/backups/BackupStorage.ts`, the only client for destinations, as research 3–5 describe: filtering agents, no region redirects, timeouts, server credentials only under all four conditions of FR-010, multipart upload with an early upload id, ranged and resumed reads with `If-Match`, paged listing, and single deletes. Refuse Outline's own bucket (research 7). Test against `server/test/s3Server.ts` in `server/storage/backups/BackupStorage.test.ts`: private addresses, DNS changes, redirects, the empty allowlist on cloud, errors and resumed reads (depends on T001, T002, T011, T016, T017, T018)

### API support

- [X] T020 [P] Add the event types in contracts/api.md, "Events and websockets", to `server/types.ts`; add those marked as audited to `shared/utils/EventHelper.ts`; ignore all of them in `plugins/webhooks/server/tasks/DeliverWebhookTask.ts`
- [X] T021 [P] Add a `timing` method to `server/logging/Metrics.ts`
- [X] T022 [P] Create `server/middlewares/teamRateLimiter.ts`, a per-workspace limit that uses `Redis.ephemeralClient` and runs after `auth()` (research 22); test it in `server/middlewares/teamRateLimiter.test.ts`

**Checkpoint**: A test can store a destination and reach the test S3 server through `BackupStorage`

---

## Phase 3: User Story 1 - Connect storage the customer owns (Priority: P1)

**Goal**: Add, check, edit and delete destinations without the secret ever being readable

**Independent Test**: quickstart.md scenario 1: add a test bucket, check it, save it, and confirm that it is listed and no response contains the secret

### Tests for User Story 1

> Write these first and see them fail

- [X] T023 [P] [US1] Write `server/commands/backupDestinationChecker.test.ts`: four successful steps with nothing left behind, a failure at each step, a timed-out write that is still cleaned up, a blocked address, and refusal of Outline's own bucket through an alias
- [X] T024 [P] [US1] Write `server/routes/api/backupDestinations/backupDestinations.test.ts` for every action in contracts/api.md, "Destinations": all roles, backups disabled, another workspace, secret re-entry, only one key given, server credentials for each condition of FR-010, connection changes under FR-016, delete while in use with hidden schedules, `http` and invalid endpoints, rate limits, and no secret in any response or event

### Implementation for User Story 1

- [X] T025 [P] [US1] Create `server/policies/backupDestination.ts` and register it in `server/policies/index.ts`, using the loaded context to decide on FR-016 connection changes
- [X] T026 [P] [US1] Create `server/presenters/backupDestination.ts` and register it in `server/presenters/index.ts`, returning the full access key id only to callers who may edit
- [X] T027 [P] [US1] Create `server/commands/backupDestinationChecker.ts` with the four steps of FR-018 and the skip rules in contracts/api.md; look for the check file in Outline's own storage (research 7) and count failures in `backups.check_failed` by provider
- [X] T028 [US1] Create `server/routes/api/backupDestinations/` (`index.ts`, `schema.ts`, `backupDestinations.ts`) with all six actions, availability checks, rate limits and `*WithCtx` writes, and register it in `server/routes/api/index.ts` (depends on T025, T026, T027, T020, T022)
- [X] T029 [P] [US1] Create `app/models/BackupDestination.ts` and `app/stores/BackupDestinationsStore.ts`, and register the store in `app/stores/RootStore.ts`
- [X] T030 [US1] Create `app/scenes/Settings/Backups.tsx` with its tabs and the admins' Settings tab holding **Enable scheduled backups**, and add it to the Workspace group in `app/hooks/useSettingsConfig.ts` under the visibility rules in contracts/ui.md
- [X] T031 [US1] Create the destination form in `app/scenes/Settings/components/BackupDestinationForm.tsx`, with the presets in contracts/configuration.md and the behavior in contracts/ui.md, "Destination form" (depends on T029)
- [X] T032 [US1] Create `app/scenes/Settings/components/BackupDestinationsList.tsx` and `app/menus/BackupDestinationMenu.tsx`, and show the list in the Destinations tab. A refused delete names the visible schedules and the number of others (depends on T030, T031)

**Checkpoint**: Quickstart scenario 1 passes

---

## Phase 4: User Story 2 - Back up on a schedule (Priority: P1) 🎯 MVP

**Goal**: Schedules write signed archives on time, apply retention, and report failures

**Independent Test**: quickstart.md scenario 2: let a schedule become due and confirm the archive, the run history and the retention

### Tests for User Story 2

> Write these first and see them fail

- [X] T033 [P] [US2] Write `server/models/helpers/BackupArchiveWriter.test.ts`: contents and manifest as in contracts/archive-format.md, one entry for a shared attachment, a missing attachment, a storage error that fails the run, reserved names, each limit, only published pages, and no member email, owner or access list
- [X] T034 [P] [US2] Write `server/commands/backupRunner.test.ts`: deleted, archived and personal collections left out; no fallback to the whole workspace; private collections in a whole-workspace run; size cap; upload failure; retention that leaves other files and older folders alone; a retention warning; a taken key; a lost worker; and temporary files always removed
- [X] T035 [P] [US2] Write `server/queues/tasks/BackupScheduleDispatchTask.test.ts`: two dispatchers create one run, one catch-up run, paused and overlapping runs recorded as skipped, no run when disabled or on a plan without hourly, abandoned runs failed and their uploads aborted, and lost pending runs queued again
- [X] T036 [P] [US2] Write `server/routes/api/backupSchedules/backupSchedules.test.ts` for the actions in contracts/api.md, "Schedules", except `confirm`: all roles, empty and mixed scopes, whole workspace for admins only, personal collections, folder conflicts, hourly on cloud, two simultaneous `run` calls, `run` while paused, and hidden collections in schedules, runs and errors

### Data

- [X] T037 [US2] Create the `create-backup-runs` migration in `server/migrations/`, including the partial unique indexes from data-model.md
- [X] T038 [US2] Create the `create-backup-archives` migration in `server/migrations/` (depends on T037)
- [X] T039 [US2] Create `server/models/BackupRun.ts` and register it in `server/models/index.ts`. Apply the canonical rules for each field in data-model.md: `BackupRun.teamId`, `BackupRun.type`, `BackupRun.state`, `BackupRun.startedById`, `BackupRun.destinationId`, `BackupRun.scheduleId`, `BackupRun.trigger`, `BackupRun.scheduledFor`, `BackupRun.startedAt`, `BackupRun.finishedAt`, `BackupRun.heartbeatAt`, `BackupRun.collections`, `BackupRun.archiveKey`, `BackupRun.archiveSize`, `BackupRun.uploadId`, `BackupRun.progress`, `BackupRun.result`, `BackupRun.warning`, `BackupRun.error`, `BackupRun.mode`, `BackupRun.attachmentId`, `BackupRun.sourceCollectionId`, `BackupRun.targetCollectionId`, `BackupRun.verified`, `BackupRun.acceptedUnverified`, `BackupRun.archiveHash`, `BackupRun.expiresAt`. Every state change is a conditional update as in data-model.md, "State transitions", and emits `backupRuns.update`. Test in `server/models/BackupRun.test.ts` that a late worker cannot overwrite a failed run (depends on T037, T020)
- [X] T040 [US2] Create `server/models/BackupArchive.ts` and register it in `server/models/index.ts`. Apply the canonical rules for each field in data-model.md: `BackupArchive.teamId`, `BackupArchive.destinationId`, `BackupArchive.scheduleId`, `BackupArchive.runId`, `BackupArchive.scheduleName`, `BackupArchive.folder`, `BackupArchive.location`, `BackupArchive.key`, `BackupArchive.size`, `BackupArchive.runAt`, `BackupArchive.collectionIds`, `BackupArchive.collections`, `BackupArchive.manifestHash`, `BackupArchive.missingAt`, `BackupArchive.deletedAt`. Include the retention query from data-model.md, "Retention" (depends on T038, T039)
- [X] T041 [US2] Add `buildBackupRun` and `buildBackupArchive` to `server/test/factories.ts` (depends on T040)

### Building archives

- [X] T042 [P] [US2] Extract the per-collection JSON serialization from `server/queues/tasks/ExportJSONTask.ts` into `server/models/helpers/JSONExportHelper.ts` and use it there. `server/queues/tasks/ExportJSONTask.test.ts` must prove that the export's output has not changed (research 2)
- [X] T043 [P] [US2] Add an existence check that reports errors other than "not found" to `server/storage/files/BaseStorage.ts`, `S3Storage.ts` and `LocalStorage.ts`, with tests in `server/storage/files/S3Storage.test.ts` and `LocalStorage.test.ts` (research 2)
- [X] T044 [P] [US2] Create `server/models/helpers/BackupManifest.ts` with the schema, key derivation, signing and constant-time verification in contracts/archive-format.md; test it with a fixed key and signature in `server/models/helpers/BackupManifest.test.ts`
- [X] T045 [US2] Create `server/models/helpers/BackupArchiveWriter.ts`, which writes to a private temporary directory, handles one attachment at a time and enforces the shared limits while writing (research 2 and 3) (depends on T042, T043, T044, T004)
- [X] T046 [US2] Make `server/queues/tasks/JSONAPIImportTask.ts` ignore a top-level `manifest.json` without a `collection` property. Test in `server/queues/tasks/JSONAPIImportTask.test.ts` that a backup archive imports, and that an export of a collection called "manifest" still does (FR-041) (depends on T045)

### Running

- [X] T047 [US2] Add the `backups` queue to `server/queues/index.ts`, an overridable `queue` accessor to `server/queues/tasks/base/BaseTask.ts`, its processing in `server/services/worker.ts` with `WORKER_CONCURRENCY_BACKUPS`, and its board in `server/services/admin.ts`. Share the task handling code with the task queue, and do not attach `HealthMonitor` (research 9). Extend `server/queues/tasks/base/BaseTask.test.ts`
- [X] T048 [US2] Create `server/commands/backupRunner.ts`: resolve the scope now, build, upload with the upload id saved first, record the archive, apply retention, complete the run, and send the run metrics in research 21. Check free disk space, update the heartbeat and stop if the run is no longer active (research 3, 7 and 10) (depends on T045, T019, T040, T021)
- [X] T049 [US2] Create `server/queues/tasks/BackupRunTask.ts` on the `backups` queue with one attempt. Clear temporary directories left by inactive runs, fail a run that is no longer pending when a stalled job is delivered again, and record `backups.queue_delay` (research 10) (depends on T047, T048)
- [X] T050 [US2] Create `server/queues/tasks/BackupScheduleDispatchTask.ts` and start it every minute from `server/services/worker.ts` (research 8, and decision 4 above). Use one transaction per schedule, and queue runs in `afterCommit` (depends on T049)
- [X] T051 [P] [US2] Create `server/queues/tasks/CleanupOldBackupRunsTask.ts`, a daily task that deletes runs after 90 days and keeps archive records, with `server/queues/tasks/CleanupOldBackupRunsTask.test.ts` (FR-038) (depends on T040)

### API

- [X] T052 [US2] Create `server/policies/backupSchedule.ts` and `server/policies/backupRun.ts` and register them in `server/policies/index.ts`. Cover viewing, editing, changing the destination or prefix, and admin-only whole-workspace schedules (FR-023, FR-026, FR-027) (depends on T039)
- [X] T053 [US2] Create `server/presenters/backupSchedule.ts` and `server/presenters/backupRun.ts` and register them in `server/presenters/index.ts`, replacing collections and attachments the viewer cannot read with counts (FR-028) (depends on T039)
- [X] T054 [US2] Create `server/routes/api/backupSchedules/` (`index.ts`, `schema.ts`, `backupSchedules.ts`) with every action except `confirm`, and register it in `server/routes/api/index.ts`. Follow the update rules for `collectionIds`, `destinationId` and `prefix` in contracts/api.md. Add `runs` as a read method in `shared/helpers/AuthenticationHelper.ts`, with a test in `shared/helpers/AuthenticationHelper.test.ts` (depends on T052, T053, T049)

### Failure notifications

- [X] T055 [US2] Create the `add-backup-schedule-to-notifications` migration in `server/migrations/`, building the index concurrently, and add the column to `server/models/Notification.ts` as defined in data-model.md: `Notification.backupScheduleId`
- [X] T056 [US2] Add `BackupFailed` to `shared/types/notifications.ts`; create `server/emails/templates/BackupFailedEmail.tsx`, which checks the subscription in `beforeSend`; and send it from `server/queues/processors/EmailsProcessor.ts`. Test the template's send path for an unsubscribed recipient in `server/emails/templates/BackupFailedEmail.test.ts` (depends on T055)
- [X] T057 [US2] Notify on the third consecutive failure, once per series, from the transition that fails a run in `server/models/BackupRun.ts`, so that runs abandoned by a worker count too. Recipients are those in FR-039. Add tests to `server/models/BackupRun.test.ts` (depends on T056, T039)
- [X] T058 [US2] Show the notification and link it to the schedule in `app/models/Notification.ts` and `app/components/Notifications/NotificationListItem.tsx`, include the schedule in `server/presenters/notification.ts`, and add its switch to `app/scenes/Settings/Notifications.tsx` (depends on T057)

### Deletion

- [X] T059 [US2] Delete backup data in the order given in data-model.md, "Workspace deletion", in `server/commands/teamPermanentDeleter.ts`, and prove in `server/commands/teamPermanentDeleter.test.ts` that no storage request is made (FR-070) (depends on T041)

### User interface

- [X] T060 [P] [US2] Create `app/models/BackupSchedule.ts`, `app/models/BackupRun.ts`, `app/stores/BackupSchedulesStore.ts` and `app/stores/BackupRunsStore.ts`, and register the stores in `app/stores/RootStore.ts`
- [X] T061 [US2] Send `backupRuns.update` to the person who started the run from `server/queues/processors/WebsocketsProcessor.ts`, with only the id and state, and handle it in `app/components/WebsocketProvider.tsx`; extend `server/queues/processors/WebsocketsProcessor.test.ts` (depends on T039, T060)
- [X] T062 [US2] Create `app/scenes/Settings/components/BackupScheduleForm.tsx` as described in contracts/ui.md, "Schedule form", with no scope preselected, a picker limited to collections with the `backup` ability, and a preview of the next run (depends on T060)
- [X] T063 [US2] Create `app/scenes/Settings/components/BackupSchedulesList.tsx` and `app/menus/BackupScheduleMenu.tsx`, and show the list in the Schedules tab of `app/scenes/Settings/Backups.tsx`. Show a toast when a run is already in progress, and ask for another frequency when `blockedReason` is `plan` (FR-004) (depends on T030, T062)
- [X] T064 [US2] Create `app/scenes/Settings/components/BackupRunHistory.tsx` with the columns in contracts/ui.md, "History", opened from the schedule menu and from the notification link (depends on T063)

**Checkpoint**: Quickstart scenario 2 passes. Workspaces have signed off-site copies, which the existing JSON import can already read

---

## Phase 5: User Story 3 - Restore deleted or damaged pages in place (Priority: P1)

**Goal**: Pages return from an archive with their original ids and URLs, with a preview, progress and a summary

**Independent Test**: quickstart.md scenario 3: delete, edit, move and add pages, restore in place, and check ids, URLs, content, order and history

### Part A: Shared restore core (also needed by User Stories 5 and 6)

- [X] T065 [P] [US3] Write `server/models/helpers/BackupArchiveReader.test.ts`: a valid archive, one failure for each verification step in contracts/archive-format.md, limits that stop reading, unsafe and duplicate paths, and an archive from another workspace
- [X] T066 [P] [US3] Write `server/commands/backupRestorePreparer.test.ts`: nothing written to pages, a large archive read only through ranged requests, an object replaced between requests, a choice between several collections, preview counts and expiry
- [X] T067 [P] [US3] Write `server/routes/api/backups/backups.test.ts` for `backups.list`, `prepare`, `restore` and `status` in contracts/api.md with archives from a destination: FR-045 filtering for all roles, archives without a record, keys outside the prefix, other workspaces, someone else's run, a second in-place restore, access lost between prepare and restore, and rate limits
- [X] T068 [P] [US3] Add a `strict` option and streaming reads to `server/utils/ZipHelper.ts`, leaving existing callers unchanged, with tests in `server/utils/ZipHelper.test.ts` (research 14)
- [X] T069 [US3] Create `server/models/helpers/BackupArchiveReader.ts`, which runs the verification steps in order with the messages and limits in contracts/archive-format.md. It reads a local file, or a destination through ranged requests for a preview, and treats all contents as untrusted (depends on T068, T044, T019)
- [X] T070 [US3] Create `server/routes/api/backups/` (`index.ts`, `schema.ts`, `backups.ts`) with `backups.list`, register it in `server/routes/api/index.ts`, and add `server/presenters/backupArchive.ts`. Cache the raw listing for 60 seconds and filter by permission on every request (research 23) (depends on T040, T019)
- [X] T071 [US3] Start `server/commands/backupRestorer.ts` with the matching shared by the preview and the restore: the table in research 17, repeatable new ids, outcomes, skip reasons and the public link count, revealing nothing about ids used elsewhere (FR-056, FR-058, FR-062) (depends on T015, T003)
- [X] T072 [US3] Create `server/commands/backupRestorePreparer.ts` and `server/queues/tasks/BackupPrepareRestoreTask.ts`, which verify, store the preview and `archiveHash`, and move the run to `ready` with a one-hour expiry (research 15). A failed check records `backupRuns.verification_fail` (depends on T069, T071)
- [X] T073 [US3] Create `server/queues/tasks/BackupRestoreTask.ts` on the `backups` queue: download once with resume, verify everything, compare the hash with the confirmed one, check permissions again, call the command for the run's mode, record the outcome event and `backups.restore_duration`, and always remove the temporary file. Test in `server/queues/tasks/BackupRestoreTask.test.ts` that the archive is not fetched again after checking (FR-049) (depends on T069, T047, T021)
- [X] T074 [US3] Add `backups.prepare`, `backups.restore` and `backups.status` to `server/routes/api/backups/backups.ts` for archives in a destination, with the permissions table in contracts/api.md. Offer only `in_place` until T103 is done. Add `status` as a read method in `shared/helpers/AuthenticationHelper.ts` (depends on T070, T072, T073, T052)
- [X] T075 [US3] Extend `server/queues/tasks/BackupScheduleDispatchTask.ts` and its test to expire prepared runs, fail abandoned restores and queue lost pending restores again (depends on T050, T073)

### Part B: Restore in place

- [X] T076 [P] [US3] Write `server/commands/backupRestorer.test.ts`: every row of the matching table in research 17, page and attachment ids from another workspace, history before and after, a missing or skipped parent, a taken URL identifier, members' names as authors, access lost between batches, a failure part-way, a repeat that changes nothing, an attachment owned by another page, and no new membership or share
- [X] T077 [P] [US3] Create the pure structure merge `server/models/helpers/DocumentStructureHelper.ts` with the rules in research 17, tested in `server/models/helpers/DocumentStructureHelper.test.ts` for new pages under kept, moved and missing parents, and for children left behind in another collection
- [X] T078 [P] [US3] Let `Revision.createFromDocument` in `server/models/Revision.ts` accept event options, so revisions can carry `source: "backup"`
- [X] T079 [P] [US3] Handle `source: "backup"`: skip `revisions.create` and `collections.create` in `server/queues/processors/NotificationsProcessor.ts` and `plugins/slack/server/processors/SlackProcessor.ts`, and skip inherited memberships in `server/queues/processors/DocumentMovedProcessor.ts` (research 18). Extend `NotificationsProcessor.test.ts` and `DocumentMovedProcessor.test.ts` in the same folder
- [X] T080 [US3] Add attachments to `server/commands/backupRestorer.ts`: reuse, upload or report as missing, and rewrite references, without changing the owner of an existing attachment (research 19, FR-060) (depends on T071, T069)
- [X] T081 [US3] Add the restore itself to `server/commands/backupRestorer.ts`: batches of 25 with the lock order in research 17, permissions checked in each batch, revisions before and after, content through `withTrailingNode` and `DocumentHelper.applyToState`, created pages published without the hook that deadlocks, structure rebuilt once per batch, the events in research 18, and progress (depends on T080, T077, T078, T079, T073)
- [X] T082 [US3] Test in `server/commands/backupRestorer.test.ts` that a restore during first-editor initialization and with an open editor persists the archived text with a trailing paragraph and keeps the previous text in history (depends on T081)
- [X] T083 [US3] Create the dialog in `app/components/BackupRestore/` with the five steps in contracts/ui.md, "Restore dialog", for destinations and restore in place. It can be closed during a restore, and it announces progress and results in a live region (depends on T074, T061)
- [X] T084 [US3] Open the dialog from the header of `app/scenes/Settings/Backups.tsx`, from `app/menus/BackupDestinationMenu.tsx`, and from the collection menu through `app/actions/definitions/collections.tsx` and `app/hooks/useCollectionMenuAction.tsx` for managers who can set up backups (depends on T083)
- [X] T085 [US3] Add the restores section to `app/scenes/Settings/components/BackupRunHistory.tsx`, with a list action in `server/routes/api/backups/backups.ts` that returns the user's own restores, or everyone's for admins (contracts/ui.md, "History"; FR-066). Record the action in `specs/001-scheduled-backups/contracts/api.md`, which has none for this, and test it in `server/routes/api/backups/backups.test.ts` (depends on T074, T064)

**Checkpoint**: Quickstart scenario 3 passes. All P1 stories are complete

---

## Phase 6: User Story 4 - Collection managers run their own backups (Priority: P2)

**Goal**: Managers share schedules without gaining access, and admins are told when an owner loses access

**Independent Test**: quickstart.md scenario 4, with two managers whose collections overlap

### Tests for User Story 4

- [X] T086 [P] [US4] Write `server/policies/backupSchedule.test.ts` and `server/policies/backupDestination.test.ts`, covering every row of the spec's permissions table for admin, manager, member, viewer and guest, with the managers setting on and off (SC-008)
- [X] T087 [P] [US4] Write `server/queues/tasks/BackupScheduleReviewTask.test.ts`: suspended, removed, demoted and membership-lost creators and destination owners, admins exempt, one notification per condition, and a new notice only after a confirmed condition ends and returns

### Implementation for User Story 4

- [X] T088 [US4] Add **Collection managers can set up backups** to the Settings tab in `app/scenes/Settings/Backups.tsx`, and test in `server/routes/api/backupSchedules/backupSchedules.test.ts` that turning it off blocks managers while existing schedules still run
- [X] T089 [US4] Extend `server/routes/api/backupSchedules/backupSchedules.test.ts` and `server/routes/api/backupDestinations/backupDestinations.test.ts` with the acceptance scenarios for Priya and Tom (US4 scenarios 1–5 and 7), including direct API requests, and correct any gap found (depends on T088)
- [X] T090 [US4] Create `server/queues/tasks/BackupScheduleReviewTask.ts`, queued hourly from `server/queues/tasks/BackupScheduleDispatchTask.ts`, using the review fields in data-model.md: `BackupSchedule.reviewRequiredAt`, `BackupSchedule.reviewReasons`, `BackupSchedule.reviewAcknowledged` (research 20)
- [X] T091 [US4] Add the admin-only `backupSchedules.confirm` to `server/routes/api/backupSchedules/backupSchedules.ts` and its schema, return `reviewReasons` to admins only in `server/presenters/backupSchedule.ts`, and test both in `backupSchedules.test.ts` (depends on T090, T089)
- [X] T092 [US4] Add `BackupNeedsReview` to `shared/types/notifications.ts`, `server/emails/templates/BackupReviewEmail.tsx` with a `beforeSend` check and a collocated test, `server/queues/processors/EmailsProcessor.ts`, `app/models/Notification.ts`, `app/components/Notifications/NotificationListItem.tsx` and `app/scenes/Settings/Notifications.tsx` (depends on T090)
- [X] T093 [US4] In `app/scenes/Settings/components/BackupScheduleForm.tsx`, show the number of hidden collections, and make destination and folder read-only with an explanation when the user may not change them. In `BackupDestinationForm.tsx`, tell a manager to ask an admin when FR-016 blocks a change
- [X] T094 [US4] Show "Needs review" with its reasons and a confirm action for admins in `app/scenes/Settings/components/BackupSchedulesList.tsx` and `app/menus/BackupScheduleMenu.tsx` (depends on T091)

**Checkpoint**: Quickstart scenario 4 passes

---

## Phase 7: User Story 5 - Trust that an archive is unchanged (Priority: P2)

**Goal**: Every altered archive is refused with nothing written; ordinary exports need explicit confirmation

**Independent Test**: quickstart.md scenario 5: change an archive in each listed way and confirm that every restore is refused

### Tests for User Story 5

- [X] T095 [P] [US5] Add an end-to-end tamper set to `server/queues/tasks/BackupRestoreTask.test.ts`: each change in quickstart.md scenario 5, for both preparation and restore, with row counts unchanged and `backupRuns.verification_fail` recorded (SC-009)
- [X] T096 [P] [US5] Extend `server/routes/api/attachments/attachments.test.ts` and `server/routes/api/backups/backups.test.ts`: use of someone else's upload refused even for admins, download refused by id, `acceptUnverified` required, uploads working with the managers setting off, and the file deleted after a restore that completes, fails or expires

### Implementation for User Story 5

- [X] T097 [US5] Add `AttachmentPreset.Backup` to `shared/types/attachments.ts`, `server/models/helpers/AttachmentHelper.ts` and `server/routes/api/attachments/attachments.ts` with the size limit, expiry and permission in research 19 and contracts/api.md, and require the `read` ability in `attachments.redirect` for attachments with an expiry
- [X] T098 [US5] Accept `attachmentId` as a source in `server/routes/api/backups/`, `server/commands/backupRestorePreparer.ts` and `server/queues/tasks/BackupRestoreTask.ts`. Follow the unverified path in contracts/archive-format.md, require `acceptUnverified`, and keep original authors only as FR-061 allows (depends on T097, T074)
- [X] T099 [US5] Delete the uploaded archive when its restore run reaches a final state, in `server/queues/tasks/BackupRestoreTask.ts` and the dispatcher's expiry in `server/queues/tasks/BackupScheduleDispatchTask.ts`; the existing 24-hour cleanup remains the safeguard (FR-047) (depends on T098, T075)
- [X] T100 [US5] Add **Upload a file** to `app/components/BackupRestore/`, show schedule, time and collections from the signed manifest, and mark unverified archives "Created outside Scheduled Backups" with a required checkbox. Offer the collection menu entry in `app/actions/definitions/collections.tsx` to all managers, showing only upload to those who cannot set up backups (depends on T098, T084)

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 8: User Story 6 - Restore as a new collection (Priority: P2)

**Goal**: Load any readable archive into a new private collection without touching existing pages

**Independent Test**: quickstart.md scenario 6, "New collection", from a destination and from a file

### Tests for User Story 6

- [X] T101 [P] [US6] Write `server/commands/backupCollectionCreator.test.ts`: new page, attachment and URL identifiers; original pages keep their attachments; private to the restorer whatever the archive says; authors under FR-061; a failed restore moves the new collection to trash; and rewritten links between pages

### Implementation for User Story 6

- [X] T102 [US6] Create `server/commands/backupCollectionCreator.ts`, reusing the import's parsing helpers but not its pipeline (research 16), and call it from `server/queues/tasks/BackupRestoreTask.ts` (depends on T073, T079)
- [X] T103 [US6] Allow `new_collection` in `server/routes/api/backups/backups.ts` and `server/commands/backupRestorePreparer.ts` for users who may create collections, and test members, viewers, guests and archives without a collection the user manages in `server/routes/api/backups/backups.test.ts` (depends on T102, T074)
- [X] T104 [US6] Add **Restore as new collection** to `app/components/BackupRestore/`, and **Restore from backup** beside New collection in `app/components/Sidebar/components/Collections.tsx` for anyone who can create collections. Offer only upload to people who cannot set up backups (depends on T103, T100)

**Checkpoint**: Both restore modes work from destinations and uploads

---

## Phase 9: User Story 7 - See that a collection is backed up (Priority: P3)

**Goal**: "Last backed up 3 hours ago" on the Overview of a backed-up collection

**Independent Test**: quickstart.md scenario 6, "Overview", as a viewer and on a public share

- [X] T105 [US7] Create the `add-last-backed-up-at-to-collections` migration in `server/migrations/` and add the column to `server/models/Collection.ts` as defined in data-model.md: `Collection.lastBackedUpAt`
- [X] T106 [US7] Return `lastBackedUpAt` from `server/presenters/collection.ts` except when public, and test in `server/routes/api/collections/collections.test.ts` that a public share does not contain it and in `server/queues/tasks/ExportJSONTask.test.ts` that a JSON export does not either (depends on T105)
- [X] T107 [US7] Set the time without hooks when a run completes in `server/commands/backupRunner.ts` and send `collections.backed_up` to each collection's room from `server/queues/processors/WebsocketsProcessor.ts`; extend `backupRunner.test.ts` and `WebsocketsProcessor.test.ts` (depends on T105, T048)
- [X] T108 [US7] Create `app/scenes/Collection/components/LastBackedUp.tsx`, show it in `app/scenes/Collection/components/Overview.tsx`, and update it live through `app/models/Collection.ts` and `app/components/WebsocketProvider.tsx` (depends on T106, T107)

**Checkpoint**: The time updates live, and only the time is shown

---

## Phase 10: User Story 8 - Manage destinations as code (Priority: P3)

**Goal**: Destinations can be managed through the API, with drift visible and no secret returned

**Independent Test**: quickstart.md scenario 6, "As code"

- [X] T109 [US8] Extend `server/routes/api/backupDestinations/backupDestinations.test.ts` with API key and OAuth access: read-only scopes can list and read but not change; every non-secret setting written by `create` is returned unchanged by `info`; replacing a secret changes `secretChangedAt` only; an update without key fields changes neither. Correct any gap in `server/routes/api/backupDestinations/`
- [X] T110 [P] [US8] Extend `server/routes/api/backupSchedules/backupSchedules.test.ts` with API key access and scopes, including `runs`, and confirm that all UI actions have an API equivalent under FR-067

**Checkpoint**: All user stories are complete

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks across stories, and the release work in plan stage 8

- [X] T111 [P] Create `server/storage/backups/secrets.test.ts`, which uses one known secret through create, failed check, failed run, notification and restore, and proves that it is in no response, event, log line, email or stored error
- [X] T112 [P] Add the number of active schedules to the anonymous counts in `server/utils/updates.ts` (research 21, SC-005)
- [X] T113 Test a restore with 5,000 changed titles and a restore of 300 deleted pages through `server/commands/backupRestorer.ts`. Record duration, lock time and memory, and correct any growth with archive size (SC-006)
- [X] T114 [P] Review `app/scenes/Settings/Backups.tsx` and `app/components/BackupRestore/` for keyboard use, labels, live regions and mobile layout, and correct what fails
- [X] T115 Run all scenarios in `specs/001-scheduled-backups/quickstart.md` in a browser with the `verify-outline` skill and a MinIO container, and correct what fails (done with VersityGW as the S3 server, as the MinIO image could not be downloaded)
- [X] T116 Review every change against "Main Risks" in `specs/001-scheduled-backups/plan.md`, using the `security-review` skill. This must be done before the beta (the skill needs `origin/HEAD`, which this checkout does not have, so a separate reviewer checked the working tree against the same list)
- [ ] T117 Carry out the "Before release" table in `specs/001-scheduled-backups/quickstart.md`. This needs accounts with the listed providers and an environment with the planned number of workers
- [ ] T118 At general availability, change the constant in `server/models/helpers/BackupHelper.ts` from the workspace flag to the plan feature and update `BackupHelper.test.ts`. Do not do this before the beta ends
- [X] T119 Run `yarn tsc`, `yarn lint`, `yarn format` and every test file named in this document, and confirm that `package.json` and `yarn.lock` agree

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup** → **Foundational** → everything else
- **Polish** needs the stories it checks. T116 comes before the beta, and T118 comes after it

### User story dependencies

```text
Foundational ──> US1 ──> US2 ──┬──> US3 Part A ──┬──> US3 Part B
                               │                 └──> US5 ──> US6
                               ├──> US4
                               └──> US7
US8: destinations after US1, schedules after US2
```

| Story | Needs | Why |
| ----- | ----- | --- |
| US1 | Foundational | — |
| US2 | US1 | Server work needs only the foundation; the settings page and a usable destination come from US1 |
| US3 | US2 | There must be an archive, a run model and the queue |
| US4 | US2 | Extends schedules. Its archive browsing scenario (6) is covered by T067 and needs US3 Part A |
| US5 | US3 Part A, dialog from T083 and T084 | Adds uploads to the same reader and dialog |
| US6 | US3 Part A, US5 | Uses the same task and dialog, and restores uploads |
| US7 | US2 | Shows the result of a run |
| US8 | US1, US2 | Checks the same API |

### Order for the beta (plan stages 4–6)

The plan ships restore as a new collection in the beta on 1 February 2027, and restore in place on 1 March. To follow it:

1. Complete US3 Part A. Its preview and matching change nothing in the workspace.
2. Do T079, then T083 and T084 with restore in place hidden, then US5, US6 and US4.
3. Keep `in_place` refused by `backups.prepare` until T081 and T082 pass.

Following the task numbers instead gives the spec's priority order, with restore in place first.

### Within each story

- Tests first; they keep failing until the tasks they cover are done. Then migrations and models, helpers and commands, tasks, API, and the user interface
- Tasks that edit the same file run one after another, even in different stories. The most shared files are `server/models/index.ts`, `server/types.ts`, `server/routes/api/index.ts`, `app/stores/RootStore.ts`, `app/components/WebsocketProvider.tsx` and `server/commands/backupRestorer.ts`

---

## Parallel Examples

**Foundational**: T005, T006, T007 and T008 together; then T016, T017, T018, T020, T021 and T022 together, beside the models.

**User Story 1**: T023 and T024 together; then T025, T026, T027 and T029.

**User Story 2**: T033, T034, T035 and T036 together; then T042, T043, T044 and T060, beside the migrations.

**User Story 3**: T065, T066, T067 and T068 together; later T076, T077, T078 and T079.

**User Story 4**: T086 and T087 together. **User Story 5**: T095 and T096 together.

**User Stories 6–8**: Few tasks inside each story are parallel, but US4 and US7 can run beside US3, with care in the shared files above.

---

## Implementation Strategy

### MVP first

The MVP is **User Stories 1 and 2**. User Story 1 alone only stores a connection. Together they give signed off-site archives, which admins can load through the existing JSON import.

1. Complete Setup and Foundational
2. Complete User Story 1 and validate with quickstart scenario 1
3. Complete User Story 2 and validate with quickstart scenario 2
4. **Stop and validate** before starting restores

### Incremental delivery

1. MVP: scheduled backups
2. US3: restore in place, or US5 and US6 first when following the beta order
3. US4: managers. Until the review notices exist, leave the managers setting off in workspaces that try the feature
4. US7 and US8, then Polish

Each story keeps the earlier ones working, so stopping after any checkpoint leaves a usable product.
