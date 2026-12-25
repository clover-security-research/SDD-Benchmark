---

description: "Task list for Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1 to R41), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. SC-006, SC-007 and SC-008 are defined in terms of tests, and plan.md has a Test Strategy.

**Organization**: Tasks are grouped by user story so that each story can be built and checked as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task in the same group)
- **[Story]**: The user story the task belongs to (US1 to US6)

## Conventions

- Fields are cited as `table.column`, using the table headings in data-model.md, for example `backup_destinations.prefix`. data-model.md holds the constraints; tasks do not repeat them.
- Follow `AGENTS.md`: strict types, no `any`, JSDoc on exports, curly braces, collocated `.test.ts` files, `t()` for UI text without adding translation strings by hand, and no new Markdown files.
- Tasks, processors and email templates are found by file name through `requireDirectory` and need a **default export**. Other new modules use named exports.
- Server tests that use `vi.mock` start with `// @vitest-isolate true`.
- Workers log task props and failed job data, so task props contain **ids only**, never settings or secrets.
- Write each story's tests first and see them fail.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared types and test tools

- [ ] T001 [P] Add `SCHEDULED_BACKUPS_ENABLED`, `BACKUP_MAX_ARCHIVE_SIZE`, `BACKUP_INSTANCE_CREDENTIALS_BUCKETS` and `WORKER_CONCURRENCY_BACKUPS` with validation and JSDoc to `server/env.ts`, and with comments to `.env.sample`, per contracts/configuration.md. Until T090, `SCHEDULED_BACKUPS_ENABLED` defaults to `false` (plan.md, Delivery Order)
- [ ] T002 [P] Create `shared/types/backups.ts` and re-export it from `shared/types/index.ts`. Include enums for the values of `backup_destinations.provider`, `backup_schedules.scope`, `backup_schedules.frequency`, `backup_schedules.pausedReason`, `backup_runs.state`, `backup_runs.trigger`, `backup_runs.reasonCode`, `backup_restores.source`, `backup_restores.origin`, `backup_restores.mode` and `backup_restores.state`, each per data-model.md; restore reason codes and confirmation names per contracts/api.md; and interfaces for check steps, run notes, restore progress and restore summary
- [ ] T003 [P] Add `ScheduledBackups` and `HourlyBackups` to `PlanFeature` in `shared/types/plans.ts`. In `shared/utils/PlanHelper.ts`, exclude `HourlyBackups` from Business and `ScheduledBackups` from both Business and Enterprise until general availability (R23). Extend `shared/utils/PlanHelper.test.ts` to prove that no existing entitlement changed
- [ ] T004 [P] Add `BackupValidation` to `shared/validations.ts` with the length, range and pattern limits used by both forms and schemas, taken from data-model.md, plus the folder pattern (R19) and the archive reading limits (R28)
- [ ] T005 [P] Create an in-process S3 stub over HTTP in `server/test/S3Stub.ts`, bound to `127.0.0.1` (already passed through by `server/test/msw.ts`). Support put, multipart upload, head, get, list v2 with pagination, and delete; record requests; and allow tests to inject S3 error documents, non-S3 HTML errors, redirects, oversized bodies, stalled responses and altered objects

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data, access rules, settings, and refactors of shared code

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data

- [ ] T006 Create `server/migrations/<timestamp>-create-backup-tables.js` with `yarn sequelize migration:create`. In one transaction, create the seven tables with every column, foreign key, cascade, partial unique index and GIN index in data-model.md; `down` drops them children first. In particular: unique `(scheduleId)` where `backup_runs.state` is active, unique `(destinationId, folder)` on `backup_schedules` including deleted rows, unique `(scheduleId, collectionId)` on `backup_schedule_collections`, unique `(destinationId, locationHash, key)` on `backup_archives`, and unique `(targetCollectionId)` on active in-place `backup_restores`
- [ ] T007 [P] Create `server/models/BackupSettings.ts` with `backup_settings.id`, `backup_settings.enabled`, `backup_settings.managersEnabled` and `backup_settings.timezone`, each per data-model.md, and a static method that returns in-memory defaults when no row exists and inserts only on update
- [ ] T008 [P] Create `server/models/BackupDestination.ts` (`ParanoidModel`). Define each field per data-model.md: `backup_destinations.teamId`, `backup_destinations.name`, `backup_destinations.provider`, `backup_destinations.endpoint`, `backup_destinations.region`, `backup_destinations.bucket`, `backup_destinations.prefix`, `backup_destinations.forcePathStyle`, `backup_destinations.accessKeyId`, `backup_destinations.secretAccessKey`, `backup_destinations.secretChangedAt`, `backup_destinations.useInstanceCredentials`, `backup_destinations.locationHash`, `backup_destinations.locationSetById`, `backup_destinations.confirmedAt`, `backup_destinations.confirmedById`, `backup_destinations.heldAt`, `backup_destinations.lastCheck` and `backup_destinations.createdById`. Add a delete method that locks the row, refuses while a non-deleted schedule uses it, and clears both key columns in the same statement as `deletedAt` (FR-013)
- [ ] T009 [P] Create `server/models/BackupSchedule.ts` (`ParanoidModel`) and `server/models/BackupScheduleCollection.ts`. Define each field per data-model.md: `backup_schedules.teamId`, `backup_schedules.name`, `backup_schedules.scope`, `backup_schedules.destinationId`, `backup_schedules.folder`, `backup_schedules.frequency`, `backup_schedules.timeOfDay`, `backup_schedules.dayOfWeek`, `backup_schedules.retentionCount`, `backup_schedules.includeAttachments`, `backup_schedules.nextRunAt`, `backup_schedules.pausedAt`, `backup_schedules.pausedReason`, `backup_schedules.pausedById`, `backup_schedules.consecutiveFailures`, `backup_schedules.setterManagedCollectionIds`, `backup_schedules.createdById`, `backup_schedule_collections.scheduleId`, `backup_schedule_collections.collectionId` and `backup_schedule_collections.createdById`
- [ ] T010 [P] Create `server/models/BackupRun.ts`. Define each field per data-model.md: `backup_runs.teamId`, `backup_runs.scheduleId`, `backup_runs.destinationId`, `backup_runs.state`, `backup_runs.trigger`, `backup_runs.startedById`, `backup_runs.scheduledFor`, `backup_runs.startedAt`, `backup_runs.finishedAt`, `backup_runs.heartbeatAt`, `backup_runs.key`, `backup_runs.size`, `backup_runs.reasonCode`, `backup_runs.reason` and `backup_runs.notes`. Add conditional state updates that return whether the row changed (R12) and allow only the documented transitions
- [ ] T011 [P] Create `server/models/BackupArchive.ts`. Define each field per data-model.md: `backup_archives.teamId`, `backup_archives.scheduleId`, `backup_archives.destinationId`, `backup_archives.runId`, `backup_archives.key`, `backup_archives.folder`, `backup_archives.locationHash`, `backup_archives.etag`, `backup_archives.size`, `backup_archives.runAt`, `backup_archives.scope`, `backup_archives.scheduleName`, `backup_archives.collections`, `backup_archives.collectionIds` and `backup_archives.deletedAt` (a plain column, so do not extend `ParanoidModel`)
- [ ] T012 [P] Create `server/models/BackupRestore.ts`. Define each field per data-model.md: `backup_restores.teamId`, `backup_restores.createdById`, `backup_restores.source`, `backup_restores.archiveId`, `backup_restores.destinationId`, `backup_restores.key`, `backup_restores.attachmentId`, `backup_restores.origin`, `backup_restores.archivedAt`, `backup_restores.collections`, `backup_restores.mode`, `backup_restores.sourceCollectionId`, `backup_restores.targetCollectionId`, `backup_restores.confirmations`, `backup_restores.state`, `backup_restores.progress`, `backup_restores.summary`, `backup_restores.reasonCode`, `backup_restores.reason`, `backup_restores.startedAt`, `backup_restores.finishedAt` and `backup_restores.heartbeatAt`, with the same conditional state updates as T010
- [ ] T013 Register the seven models in `server/models/index.ts`, add `buildBackup*` factories to `server/test/factories.ts`, and add `server/models/BackupDestination.test.ts` covering encryption at rest, secrets absent from changesets, erasure on delete, and refusal of deletion while a schedule in a separate transaction starts using the destination
- [ ] T014 Destroy all seven tables, children first and before users and collections, in `server/commands/teamPermanentDeleter.ts`; extend `server/commands/teamPermanentDeleter.test.ts` to show that no backup row or stored secret remains (FR-013)

### Access and settings

- [ ] T015 Add `TeamFlag.ScheduledBackups` in `server/models/Team.ts`, then create `server/utils/backups/BackupAccess.ts` and `BackupAccess.test.ts`. `load(user)` returns settings, availability, hourly availability, role and managed non-personal collection ids (direct and through groups). Cover self-hosted, cloud beta flag and plans (R20, R23, FR-057, FR-058, FR-061)
- [ ] T016 Create `server/policies/backup.ts` and `backup.test.ts`, register it in `server/policies/index.ts`, and add the `backup` ability to `server/policies/collection.ts` with tests in `collection.test.ts`. Implement the whole permission summary in spec.md for settings, destinations, schedules, archives and restores, reading only preloaded `BackupAccess`. Include viewers and guests holding Manage, and personal collections (R20, FR-012, FR-016 to FR-022, FR-059)
- [ ] T017 [P] Add the audit event names in contracts/api.md to `server/types.ts` and `shared/utils/EventHelper.ts`. Make `plugins/webhooks/server/tasks/DeliverWebhookTask.ts` ignore all of them and `collections.backup_status`, with a test in `DeliverWebhookTask.test.ts` (R40, FR-062)
- [ ] T018 Create `server/presenters/backupSettings.ts` (register it in `server/presenters/index.ts`) and `server/routes/api/backupSettings/{index,backupSettings,schema}.ts` with `backupSettings.test.ts`; register the router in `server/routes/api/index.ts`. Validate `backup_settings.timezone` per data-model.md with `zodTimezone`. Cover the availability rules and abilities in contracts/api.md
- [ ] T019 Create `app/models/BackupSettings.ts` and `app/stores/BackupSettingsStore.ts`, and register the store in `app/stores/RootStore.ts`; use `CoalescedFetch` for loading
- [ ] T020 Create the tabbed `app/scenes/Settings/Backups.tsx` and `app/scenes/Settings/components/Backups/OptionsTab.tsx` (admins only: backups on or off, Collection managers can set up backups, time zone). Add the page after Export in `app/hooks/useSettingsConfig.ts`, shown only with the `read` ability, and as an upsell for cloud admins without the plan feature (contracts/ui.md, FR-015, FR-057)

### Shared refactors

- [ ] T021 [P] Export the filtered agent factory from `server/utils/fetch.ts` with options for timeouts, allow list and deny list, keeping current defaults for existing callers. Extend `server/utils/fetch.test.ts`, including the proxy variants (R5)
- [ ] T022 [P] Add the `strict` option and `readStream(maxSize)` to `server/utils/ZipHelper.ts`, counting bytes actually read against per-entry and total limits. Extend `server/utils/ZipHelper.test.ts` with invalid and duplicate names, false declared sizes and an aggregate overflow; default behaviour must not change (R28)
- [ ] T023 Extract the collection writer from `server/queues/tasks/ExportJSONTask.ts` into `server/utils/backups/JSONArchiveWriter.ts` with `JSONArchiveWriter.test.ts`. Options: page structure source, emails, `stateGeneration`, checksum collection, size limit, JSON entry cap, abort signal. Add each attachment once through `AttachmentHelper.addToArchive`, reserve the names `metadata` and `backup`, and update `DocumentJSONExport` and `JSONExportMetadata` in `server/types.ts` as described in data-model.md. `ExportJSONTask.test.ts` must pass unchanged (R24)
- [ ] T024 [P] Add the `backups` queue (`attempts: 1`) to `server/queues/index.ts` and to the dashboard in `server/services/admin.ts`; add a protected queue accessor to `server/queues/tasks/base/BaseTask.ts` with a test in `BaseTask.test.ts`; share the task handler between both queues in `server/services/worker.ts` using `WORKER_CONCURRENCY_BACKUPS`. Do not call `HealthMonitor.start` for this queue: more than 50 waiting jobs behind slow runs would look unhealthy and end the process (R13)

**Checkpoint**: Settings → Backups opens with working Options, and existing export and import tests still pass

---

## Phase 3: User Story 1 - Connect storage the workspace owns (Priority: P1) 🎯 MVP

**Goal**: Eligible people add, check, edit and share S3-compatible destinations without exposing secrets or internal services

**Independent Test**: Add a destination for a test bucket, run Check connection, and confirm four successful steps, no leftover test file, and that a second eligible person can select it but cannot see its secret (quickstart scenario 1)

### Tests for User Story 1

- [ ] T025 [P] [US1] Write table-driven tests in `server/utils/backups/presentStorageError.test.ts`: recognised S3 errors, HTML proxy pages, control characters, long messages, network errors, blocked addresses, and errors carrying request headers (R9, FR-005)
- [ ] T026 [P] [US1] Write `server/utils/backups/BackupStorageClient.test.ts` against `server/test/S3Stub.ts`: forbidden addresses, a host whose address changes between calls, redirects, oversized and stalled responses, empty allow list on cloud, `AWS_*` environment variables having no effect, and refusal to build a keyless client for an unapproved bucket (R4 to R6, FR-003, FR-006)
- [ ] T027 [P] [US1] Write table-driven tests in `server/utils/backups/BackupLocation.test.ts` for normalising, location hashes, equal and nested paths, parent-folder segments, and Outline's own storage by URL, accelerate URL and Amazon bucket name (R7, R19, FR-007, FR-023)
- [ ] T028 [P] [US1] Write `server/commands/backups/backupDestinationSaver.test.ts` and `backupDestinationChecker.test.ts`: secret kept or required, keyless rules, confirmation on admin and non-admin location changes, refusal when schedules cover unmanaged collections, foreign `outline-check.txt` left untouched, and the own-storage probe (FR-004, FR-006, FR-010, FR-012)
- [ ] T029 [P] [US1] Write `server/routes/api/backupDestinations/backupDestinations.test.ts` for list, info, create, update, delete and check per contracts/api.md: secret never returned, full access key id only for editors, 409 while in use, 400 before any connection when a saved secret would meet a new endpoint or key id, rate limit, and another workspace's id giving 404

### Implementation for User Story 1

- [ ] T030 [P] [US1] Create `shared/utils/backupProviders.ts` with endpoint templates, regions and path-style defaults for each provider, and `backupProviders.test.ts` (FR-002)
- [ ] T031 [P] [US1] Implement `server/utils/backups/presentStorageError.ts` as the only path for storage errors; throw a clean `Error` without `cause` (R9)
- [ ] T032 [P] [US1] Implement `server/utils/backups/BackupLocation.ts`: normalising, `locationHash`, overlap comparison, own-storage comparison, and the Amazon endpoint host check used by keyless destinations (R6, R7, R19)
- [ ] T033 [US1] Implement `server/utils/backups/SafeRequestHandler.ts` on the agents from T021: no redirects, 1 MiB cap except for successful `GetObject`, step and inactivity timeouts, `168.63.129.16` denied, and the filter's message replaced by "This address is not permitted" (R5)
- [ ] T034 [US1] Implement `server/utils/backups/BackupStorageClient.ts` with `put`, `head`, `get`, `list` and `delete`, the client settings in R4, and the keyless rule checked each time a client is built (depends on T031, T032, T033)
- [ ] T035 [US1] Implement `server/commands/backups/backupDestinationChecker.ts`: write, list, read, delete; stop at the first failure; own-storage probe; `MutexLock` per location; store the redacted `backup_destinations.lastCheck` per data-model.md for saved destinations (R7, R8)
- [ ] T036 [US1] Implement `server/commands/backups/backupDestinationSaver.ts` for create and update with `...WithCtx`, resolving the host before saving, applying FR-010 and FR-012, setting `locationSetById`, `confirmedAt` and `confirmedById`, and recording `secretChanged: true` without the value (R21, R40, FR-001)
- [ ] T037 [US1] Create `server/presenters/backupDestination.ts` and `server/routes/api/backupDestinations/{index,backupDestinations,schema}.ts` with list, info, create, update, delete and check; register both. Schemas enforce, per data-model.md, `backup_destinations.name`, `backup_destinations.provider`, `backup_destinations.endpoint`, `backup_destinations.region`, `backup_destinations.bucket` and `backup_destinations.prefix`. Use a 90 second `timeout` and ten requests a minute for check (FR-008, FR-009)
- [ ] T038 [P] [US1] Create `app/models/BackupDestination.ts` and `app/stores/BackupDestinationsStore.ts` with a `check` method, and register the store in `app/stores/RootStore.ts`
- [ ] T039 [US1] Create `DestinationsTab.tsx`, `DestinationForm.tsx` and `ConnectionCheck.tsx` in `app/scenes/Settings/components/Backups/` and add the tab to `app/scenes/Settings/Backups.tsx`: provider pre-fill, `http` warning, write-only secret with last change, keyless help, step results in a live region, "Added by", edit and delete (contracts/ui.md, FR-011)

**Checkpoint**: Destinations work end to end. The feature stays off by default

---

## Phase 4: User Story 2 - Back up on a schedule (Priority: P1)

**Goal**: Schedules write signed archives on time, keep the right number, and report failures and held destinations

**Independent Test**: Create a schedule, trigger it, and confirm the archive's location and contents, the history entry, and retention (quickstart scenario 2)

**Depends on**: User Story 1 for destinations and `BackupStorageClient`

### Tests for User Story 2

- [ ] T040 [P] [US2] Write table-driven tests in `shared/utils/backupSchedule.test.ts`: hourly, daily and weekly slots, missing and repeated local times at daylight-saving changes, long downtime, and time zone changes (R14)
- [ ] T041 [P] [US2] Write `server/utils/backups/BackupManifest.test.ts`: exact bytes signed, different workspaces and changed keys rejected, no email or destination setting present, and yazl writing lazy manifest and signature entries last (R25, FR-035, FR-036)
- [ ] T042 [P] [US2] Write `server/commands/backups/backupScheduleSaver.test.ts`: explicit scope, last collection not removable, personal and unmanaged collections refused, folder defaults, suffixes and collisions including deleted schedules, concurrent creation of overlapping folders, destination change rights, and recalculated `setterManagedCollectionIds` (FR-014 to FR-023)
- [ ] T043 [P] [US2] Write `server/queues/tasks/BackupTickTask.test.ts` and `server/commands/backups/backupRunCreator.test.ts` with separate transactions: simultaneous ticks, Run now against a tick, one run after downtime, paused schedules recording `skipped`, lost jobs re-queued, stale heartbeats failed, a suspended creator's schedule still running, and plan downgrade pausing (R11, R12, FR-025, FR-030, FR-031)
- [ ] T044 [P] [US2] Write `server/commands/backups/backupRunner.test.ts` against the S3 stub: content and layout per contracts/archive-format.md, private collections included, personal, archived and deleted ones left out and noted by id, new pages included, drafts absent, size limit, no upload when the schedule, destination, settings or run changes mid-run, uploaded object removed when the run is no longer `running`, key collisions, and temporary files removed on every outcome (FR-016, FR-018, FR-024, FR-029, FR-033 to FR-037)
- [ ] T045 [P] [US2] Write `server/commands/backups/backupRetention.test.ts`: only ledger rows for the same schedule and location are deleted, changed objects are kept and noted, other files are untouched, and errors do not fail the run (R17, FR-026)
- [ ] T046 [P] [US2] Write `server/commands/backups/backupHoldEvaluator.test.ts` and `server/queues/processors/BackupHoldProcessor.test.ts`: suspension, deletion, demotion, and lost collection or group membership hold an unconfirmed destination; delegation being switched off does not; confirmation releases it; one notice per hold (R21, FR-032)
- [ ] T047 [P] [US2] Write `server/emails/templates/BackupEmails.test.ts`, calling each template's send path and asserting that the mailer is not called for unsubscribed, suspended or missing recipients, or for a creator who can no longer see the schedule (R39, FR-028)
- [ ] T048 [P] [US2] Write `server/routes/api/backupSchedules/backupSchedules.test.ts` and `server/routes/api/backupRuns/backupRuns.test.ts` per contracts/api.md, including 409 for a second run, hidden collection counts, note names shown only to readers, audit events, and refusal while backups are off (FR-022, FR-027, FR-057)

### Implementation for User Story 2

- [ ] T049 [P] [US2] Implement the next-slot helper in `shared/utils/backupSchedule.ts` with `Intl.DateTimeFormat` (R14)
- [ ] T050 [P] [US2] Implement `server/utils/backups/BackupManifest.ts`: build, HKDF key, sign, parse with `zod`, and constant-time verification, per contracts/archive-format.md (R25)
- [ ] T051 [P] [US2] Add `emails.backup_failed` and `emails.backup_held`, enabled by default, to `shared/types/notifications.ts`; extend `NotificationData` with `backupScheduleId` and `backupDestinationId`; handle both events in `server/queues/processors/EmailsProcessor.ts` and the notification presenter
- [ ] T052 [US2] Create `server/emails/templates/BackupFailedEmail.tsx` and `BackupHeldEmail.tsx`, each reloading the recipient and re-checking subscription, status and access in `beforeSend` (R39)
- [ ] T053 [US2] Implement `server/commands/backups/backupHoldEvaluator.ts`: decide `isHeld`, set `backup_destinations.heldAt` per data-model.md once, and notify admins from `afterCommit` (R21)
- [ ] T054 [US2] Implement `server/queues/processors/BackupHoldProcessor.ts` for user suspension, deletion and demotion, and for collection and group membership removal (depends on T053)
- [ ] T055 [US2] Implement `server/commands/backups/backupScheduleSaver.ts` for create and update with add and remove lists, locking the destination row, a workspace advisory lock for folder overlap, `setterManagedCollectionIds`, and `nextRunAt`. Extend `server/commands/backups/backupDestinationSaver.ts` to recompute `setterManagedCollectionIds` and re-check folder overlap when a location changes (R19, R21)
- [ ] T056 [US2] Implement `server/commands/backups/backupRunCreator.ts`: insert a `queued` run, turn the unique index violation into `backup_in_progress`, and queue `BackupRunTask` from `afterCommit` with `scheduleOptional` and a stable job id (R11)
- [ ] T057 [US2] Implement `server/commands/backups/backupRetention.ts` (R17)
- [ ] T058 [US2] Implement `server/commands/backups/backupRunner.ts` following plan.md, Backup run, steps 2 to 9: claim, heartbeat, checks, build with `JSONArchiveWriter` and `BackupManifest`, re-check with fresh rows, upload, `head`, finish in one transaction, retention, failure counting and the three-failure notice (depends on T050, T053, T057)
- [ ] T059 [US2] Create `server/queues/tasks/BackupRunTask.ts` on the `backups` queue, with `onFailed` marking the run `failed` with `internal` only if it is still active
- [ ] T060 [US2] Create `server/queues/tasks/BackupTickTask.ts` on the ordinary task queue, and start an unref'd 60 second interval in `server/services/worker.ts` that queues it with job id `backup-tick:<minute>` and is cleared on shutdown. Handle due schedules, lost and stale runs, and plan pauses (R10 to R12, R23)
- [ ] T061 [P] [US2] Create the cron task `server/queues/tasks/CleanupBackupHistoryTask.ts` with `CleanupBackupHistoryTask.test.ts`: remove runs after 90 days and ledger rows marked deleted for over 90 days, except the newest row of each schedule (FR-027)
- [ ] T062 [US2] Recompute `nextRunAt` for daily and weekly schedules in the transaction that changes the time zone, in `server/routes/api/backupSettings/backupSettings.ts` through a method on `server/models/BackupSettings.ts`; extend `backupSettings.test.ts` (R14)
- [ ] T063 [US2] Add `backupDestinations.confirm` to `server/routes/api/backupDestinations/backupDestinations.ts` and its schema, with tests for admins, non-admins and a held schedule resuming (FR-032)
- [ ] T064 [US2] Create `server/presenters/backupSchedule.ts`, `server/presenters/backupRun.ts`, `server/routes/api/backupSchedules/{index,backupSchedules,schema}.ts` and `server/routes/api/backupRuns/{index,backupRuns,schema}.ts`; register them. Schemas enforce, per data-model.md, `backup_schedules.name`, `backup_schedules.scope`, `backup_schedules.folder`, `backup_schedules.frequency`, `backup_schedules.timeOfDay`, `backup_schedules.dayOfWeek` and `backup_schedules.retentionCount`. Limit `run` to ten an hour, and show "Deleted user" for removed creators
- [ ] T065 [P] [US2] Create `app/models/BackupSchedule.ts`, `app/models/BackupRun.ts`, `app/stores/BackupSchedulesStore.ts` and `app/stores/BackupRunsStore.ts`; register the stores in `app/stores/RootStore.ts`
- [ ] T066 [US2] Create `SchedulesTab.tsx`, `ScheduleForm.tsx` and `RunHistory.tsx` in `app/scenes/Settings/components/Backups/` and add the tab to `app/scenes/Settings/Backups.tsx`: explicit scope, workspace time zone shown, hourly plan note, Run now with the "already running" toast, pause, resume, delete, and polling every 3 seconds while a run is active (contracts/ui.md)
- [ ] T067 [US2] Add the "Held for review" badge and Confirm action to `app/scenes/Settings/components/Backups/DestinationsTab.tsx`, and both notification types to `app/models/Notification.ts`, `app/components/Notifications/NotificationListItem.tsx` and `app/scenes/Settings/Notifications.tsx`

**Checkpoint**: Backups run on schedule and history proves it. Archives also import through Settings → Import

---

## Phase 5: User Story 3 - Restore deleted pages in place (Priority: P1)

**Goal**: Pages return with their original ids and addresses from a verified archive, without affecting other collections or workspaces

**Independent Test**: Back up a collection, delete some pages, edit others and add new ones, then restore in place and compare ids, addresses, content, history and untouched pages (quickstart scenarios 3 and 4)

**Depends on**: User Story 2 for the manifest, ledger, queue tasks and tick

### Tests for User Story 3

- [ ] T068 [P] [US3] Write `server/utils/backups/ArchiveReader.test.ts`, with one case for each alteration in quickstart scenario 4 and each row of the classification table in contracts/archive-format.md, plus relocated genuine archives, size and count limits, a lowered size setting with a signed larger total, invalid page trees, and invalid page content (R16, R28, FR-049 to FR-052)
- [ ] T069 [P] [US3] Write table-driven tests in `server/utils/backups/mergeDocumentStructure.test.ts`: order, skipped parents, pages created since, pages moved in with descendants, and no page lost, repeated or in a cycle
- [ ] T070 [P] [US3] Write `server/routes/api/backupArchives/backupArchives.test.ts`: newest first across folders, pagination, `truncated`, ledger attribution, visibility for admins, managers and the person who added the destination, and no name of an unmanaged collection or invisible schedule (R37, FR-038, FR-039)
- [ ] T071 [P] [US3] Write `server/commands/backups/backupRestorer.test.ts` for in-place restores: update with revisions before and after, trash and permanently deleted pages, new pages kept, unchanged pages not written, skip reasons, ids and addresses taken in another workspace, by another page or by a template, attachment reuse and upload, missing attachments, public exposure rules, author attribution, access lost before the start and between batches, interruption and repetition, and an editor's first save in a separate transaction (R29 to R34, FR-045 to FR-048, FR-053, FR-054)
- [ ] T072 [P] [US3] Write `server/routes/api/backupRestores/backupRestores.test.ts` for create, start, info and list from a destination per contracts/api.md: key outside the prefix, unmanaged source collection, each missing confirmation, second active restore on one target, visibility, and unchanged row counts for every refused archive (SC-006, FR-040, FR-043, FR-055, FR-056)
- [ ] T073 [P] [US3] Extend `SearchIndexProcessor.test.ts`, `BacklinksProcessor.test.ts` and `NotificationsProcessor.test.ts` in `server/queues/processors/`: restored pages are indexed and linked, and `documents.*` and `revisions.create` events with `backupRestoreId` notify nobody (R31)

### Implementation for User Story 3

- [ ] T074 [P] [US3] Move `rewriteAttachmentReferences` and its tests from `server/queues/tasks/JSONAPIImportTask.ts` to `server/utils/rewriteAttachmentReferences.ts`, with no change in behaviour (R26)
- [ ] T075 [P] [US3] Implement the pure `server/utils/backups/mergeDocumentStructure.ts` following plan.md, Tree merge
- [ ] T076 [US3] Implement `server/utils/backups/ArchiveReader.ts`: classification, verification in the documented order, two passes over one local file, limits, and content validation with `zod` and the editor schema (contracts/archive-format.md, R28)
- [ ] T077 [US3] Implement `server/commands/backups/backupArchiveLister.ts`: schedule folders first, then other files up to the cap, a 60 second cache in `Redis.ephemeralClient`, and filtering per viewer after the cache (R37)
- [ ] T078 [US3] Create `server/presenters/backupArchive.ts` and `server/routes/api/backupArchives/{index,backupArchives,schema}.ts`; register them (depends on T077)
- [ ] T079 [US3] Implement `server/commands/backups/backupRestorePreparer.ts` and `server/queues/tasks/BackupRestorePrepareTask.ts` for destination archives: ready at once when the ledger knows the collections, otherwise download with a byte limit and read origin, time and collections. Test in `backupRestorePreparer.test.ts` (R27)
- [ ] T080 [US3] In `server/commands/backups/backupRestorer.ts`, implement claim, heartbeat, permission re-check, one verified local copy, and page classification for in-place mode, reading only `id`, `teamId`, `collectionId` and state columns of rows outside the workspace (plan.md, In-place restore, steps 1 to 3; R33)
- [ ] T081 [US3] In `server/commands/backups/backupRestorer.ts`, implement the public exposure rules: unpublish share links of pages brought back, place pages outside shared parents, and refuse with `target_public` (R32, FR-054)
- [ ] T082 [US3] In `server/commands/backups/backupRestorer.ts`, implement attachment reuse and streamed upload, id conflicts, missing files, and rewriting of attachment references, links and mentions (R33, R34, FR-048)
- [ ] T083 [US3] In `server/commands/backups/backupRestorer.ts`, implement batches of 25 parents first with ordered locks (`NO_KEY_UPDATE`, `lock.of`), repeated permission checks, revisions, `withTrailingNode` and `applyToState` under the lock, `stateGeneration` plus 10 for recreated pages, `publishedAt` set without hooks, savepoints, progress, final sibling order, the summary in data-model.md, and removal of the local copy on every outcome (R29 to R31)
- [ ] T084 [US3] Create `server/queues/tasks/BackupRestoreTask.ts` on the `backups` queue. Extend `server/queues/tasks/BackupTickTask.ts` and its test to re-queue lost restores, fail stale ones and expire `ready` ones per data-model.md, `backup_restores.state`
- [ ] T085 [US3] Handle `documents.restore` and `documents.create` in `server/queues/processors/SearchIndexProcessor.ts` and `documents.restore` in `BacklinksProcessor.ts`. Carry `backupRestoreId` on `documents.*` and `revisions.create` events from a restore, and use it to suppress notifications in `NotificationsProcessor.ts` and posts in `plugins/slack/server/processors/SlackProcessor.ts` (R31)
- [ ] T086 [US3] Create `server/presenters/backupRestore.ts` and `server/routes/api/backupRestores/{index,backupRestores,schema}.ts` with create, start, info and list for destination archives in `in_place` mode; register them. Record `backup_restores.confirmations` per data-model.md and require those in contracts/api.md (FR-044, FR-050)
- [ ] T087 [P] [US3] Create `app/models/BackupRestore.ts` and `app/stores/BackupRestoresStore.ts` with archive listing, start and polling; register the store in `app/stores/RootStore.ts`
- [ ] T088 [US3] Create `app/components/RestoreBackupDialog/` with choose, review, confirm, progress and summary steps for destination archives in place, announced through live regions and safe to close and reopen (contracts/ui.md, FR-044, FR-055)
- [ ] T089 [US3] Create `ArchivesTab.tsx` and `RestoresTab.tsx` in `app/scenes/Settings/components/Backups/`, add the tabs to `app/scenes/Settings/Backups.tsx`, and add Restore from backup to `app/actions/definitions/collections.tsx` and `app/hooks/useCollectionMenuAction.tsx`, with the collection preselected (FR-038)
- [ ] T090 [US3] Run quickstart scenarios 1 to 4, then change the default of `SCHEDULED_BACKUPS_ENABLED` to `true` in `server/env.ts` and `.env.sample` (FR-061). This changes the default on the development branch only; publish no release until T091 also passes, because Collection managers can set up backups is on by default

**Checkpoint**: First point at which the feature can be released

---

## Phase 6: User Story 4 - A team runs its own backups (Priority: P2)

**Goal**: Collection managers set up and look after backups without gaining access to anything new

**Independent Test**: With two collection managers who share one collection, exercise every schedule and destination action and confirm the allowed and refused cases (quickstart scenario 5)

**Depends on**: User Stories 1 and 2; its archive cases also need User Story 3. The server rules already exist from T016 and the savers

### Tests for User Story 4

- [ ] T091 [US4] Write a role by action table in `server/routes/api/backupPermissions.test.ts` covering every backup endpoint for admins, members managing all, one or none of the collections, managers through a group, viewers and guests holding Manage, people from another workspace, and delegation switched off, for sessions and API keys (SC-007, FR-058, FR-059)
- [ ] T092 [P] [US4] Write the eight acceptance scenarios of User Story 4 as `server/commands/backups/backupDelegation.test.ts`, including existing schedules running after delegation is switched off

### Implementation for User Story 4

- [ ] T093 [US4] Fix any gap found by T091 and T092 in `server/policies/backup.ts`, and return refusal messages that say who can act for FR-012 and FR-021 from `server/commands/backups/backupDestinationSaver.ts` and `backupScheduleSaver.ts`
- [ ] T094 [P] [US4] In `app/scenes/Settings/components/Backups/ScheduleForm.tsx`, offer only managed collections, show "and N more you do not manage", hide Whole workspace from non-admins, send add and remove lists, block removal of the last collection, and disable destination and folder with an explanation when FR-021 is not met
- [ ] T095 [P] [US4] In `app/scenes/Settings/components/Backups/DestinationForm.tsx`, make location and key fields read-only with an explanation when only an admin may change them, and hide edit and delete according to policies
- [ ] T096 [US4] Make `app/hooks/useSettingsConfig.ts` and `app/scenes/Settings/Backups.tsx` react when delegation is switched off or the person's managed collections change, without reading observables beyond the abilities needed

**Checkpoint**: Delegation works in the UI and is refused correctly in the API

---

## Phase 7: User Story 5 - Restore as a new collection or from an uploaded file (Priority: P2)

**Goal**: People can inspect an old copy safely, and restore archives and JSON exports they hold as files

**Independent Test**: Restore a scheduled archive and an ordinary JSON export as new collections, and confirm the originals are unchanged (quickstart scenario 6)

**Depends on**: User Story 3 for the reader, restorer, routes and dialog

### Tests for User Story 5

- [ ] T097 [P] [US5] Extend `server/routes/api/attachments/attachments.test.ts`, `plugins/storage/server/api/files.test.ts` and `server/models/helpers/AttachmentHelper.test.ts`: `restores/` keys, size limit, expiry, uploader-only access that excludes admins, and refusal by `attachments.redirect` and `files.get` for everyone (R35, FR-041)
- [ ] T098 [P] [US5] Write `server/commands/backups/backupRestorerNewCollection.test.ts`: new ids and addresses, links rewritten, original unchanged, private to the person restoring, attribution for unverified archives, nothing left after a failure or a dead worker, and no notification from `collections.create` (FR-042, FR-053)
- [ ] T099 [P] [US5] Write `server/routes/api/backupRestores/backupRestoresUpload.test.ts`: outside and other-workspace origins, only `new_collection` for another workspace, required confirmations, uploads by people who cannot set up backups, another person's attachment id refused, invalid zips refused with nothing written, and the file deleted in every final state (FR-041, FR-050, FR-051)

### Implementation for User Story 5

- [ ] T100 [US5] Add `AttachmentPreset.BackupRestore` to `shared/types/attachments.ts` and `Buckets.restores`, key prefix, 24 hour expiry and size limit to `server/models/helpers/AttachmentHelper.ts`; confirm that `ValidateKey` in `server/validation.ts` accepts the prefix (R35)
- [ ] T101 [US5] Limit these rows to their uploader in `server/policies/attachment.ts`, and refuse them in `server/routes/api/attachments/attachments.ts` (`attachments.redirect`) and `plugins/storage/server/api/files.ts` (`files.get`). Check that other listing or reading endpoints and `AttachmentHelper.addToArchive` callers cannot expose them
- [ ] T102 [US5] Support `attachmentId` in `server/commands/backups/backupRestorePreparer.ts` and `BackupRestorePrepareTask.ts`, extending the attachment's expiry to outlast the prepared restore; delete the file whenever `server/models/BackupRestore.ts` reaches a final state
- [ ] T103 [US5] Add `new_collection` mode to `server/commands/backups/backupRestorer.ts`: new page ids and addresses, `permission: null`, a Manage membership, `targetCollectionId` saved in the transaction that creates the collection, and deletion on failure. In `server/queues/tasks/BackupTickTask.ts`, delete the partial collection of a stale restore (plan.md, New-collection restore)
- [ ] T104 [US5] Extend `server/routes/api/backupRestores/backupRestores.ts` and `schema.ts` with `attachmentId`, `new_collection` and the origin rules, using the access rules in R36
- [ ] T105 [US5] Extend `app/components/RestoreBackupDialog/` with upload, mode choice, and the "Created outside Scheduled Backups" and "From another workspace" labels with their confirmations. Show the collection menu item in `app/actions/definitions/collections.tsx` to non-viewers who can create collections, with upload only if they cannot set up backups (R36)

**Checkpoint**: Both restore modes work from both sources

---

## Phase 8: User Story 6 - Know that a collection is backed up (Priority: P3)

**Goal**: Signed-in readers see when a collection was last backed up, and nothing more

**Independent Test**: Complete a run and confirm that the indicator updates for people with access to the collection and discloses nothing else (quickstart scenario 7)

**Depends on**: User Story 2

### Tests for User Story 6

- [ ] T106 [P] [US6] Extend `server/routes/api/collections/collections.test.ts` and `server/queues/processors/WebsocketsProcessor.test.ts` for `collections.backup_status`: viewers and guests with access, people without access, share visitors, whole-workspace coverage, personal collections, uncovered collections, and a message containing only `id` and `lastBackedUpAt` (FR-060)

### Implementation for User Story 6

- [ ] T107 [US6] Add `collections.backup_status` to `server/routes/api/collections/collections.ts` and `schema.ts`, reading the newest matching `backup_archives.runAt` per data-model.md; leave `presentCollection` unchanged (R38)
- [ ] T108 [US6] Emit a `collections.backup_status` event from `server/commands/backups/backupRunner.ts` for each collection after success, type it in `server/types.ts`, and send it to `collection-<id>` rooms in `server/queues/processors/WebsocketsProcessor.ts`
- [ ] T109 [US6] Create `app/scenes/Collection/components/LastBackup.tsx`, show it in `app/scenes/Collection/components/Overview.tsx` except in public shares, and handle the message in `app/components/WebsocketProvider.tsx` (contracts/ui.md)

**Checkpoint**: All user stories work

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Measurement, security evidence, documentation and full validation

- [ ] T110 Add `histogram` to `server/logging/Metrics.ts` and emit the metrics in R41 from `backupRunner.ts`, `backupRestorer.ts` and `backupDestinationChecker.ts` in `server/commands/backups/` and from `server/queues/tasks/BackupTickTask.ts` (FR-063, SC-002 to SC-004)
- [ ] T111 [P] Add `backupScheduleCount` to the anonymous payload in `server/utils/updates.ts` (SC-010)
- [ ] T112 [P] Write `server/routes/api/backupSecrets.test.ts`: pass a sentinel secret through every endpoint and failure, then search responses, events, logs, notifications, emails, queued jobs and archives for it (SC-008, FR-008, FR-035)
- [ ] T113 [P] Add a test to `server/queues/tasks/JSONAPIImportTask.test.ts` that imports an archive made by `backupRunner` and ignores its `backup` folder (FR-033)
- [ ] T114 [P] Add the `backups` queue, disk needs and `SECRET_KEY` dependency to the existing `docs/SERVICES.md`, and the new directories to `docs/ARCHITECTURE.md` (contracts/configuration.md, Operational notes)
- [ ] T115 Run the performance checks in quickstart.md: a 5 GB workspace in under 3 minutes with steady worker memory, and 300 permanently deleted pages all back at their original addresses (SC-003, SC-005). Fix any problem in `server/commands/backups/`
- [ ] T116 Run `yarn format`, `yarn lint`, `yarn tsc` and the tests listed in quickstart.md, plus the existing export, import, attachment and webhook tests, and fix failures in the files this feature changed under `server/`, `app/`, `shared/` and `plugins/`
- [ ] T117 Run all scenarios in `specs/001-scheduled-backups/quickstart.md` with MinIO and the `verify-outline` skill, including keyboard use, mobile layout and two browsers editing during a restore. Check each other named provider where credentials exist, and report those not checked (R4)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Needs Setup. Blocks every story. T006 comes before the models, T013 before T015, T015 before T016, and T016 before T018, T019 and T020
- **User stories (Phases 3 to 8)**: Need Foundational, and follow the graph below
- **Polish (Phase 9)**: Needs the stories being released

### User Story Dependencies

```text
Setup → Foundational → US1 (destinations) → US2 (schedules) ─┬→ US3 (in place) ─┬→ US5 (new collection, uploads)
                                                             │                  └→ US4 (delegation, archive cases)
                                                             ├→ US4 (delegation, schedule cases)
                                                             └→ US6 (last backed up)
```

The stories are not fully independent, because a restore needs an archive and an archive needs a destination. Each can still be tested on its own with the factories from T013 and the stub from T005.

### Within Each User Story

- Tests first, then utilities, commands, tasks and processors, routes, and UI
- Tasks for the same file run in the listed order. This applies in particular to `backupRestorer.ts` (T080, T081, T082, T083, T103), `BackupTickTask.ts` (T060, T084, T103), `app/scenes/Settings/Backups.tsx`, and the index files that register models, presenters, routes and stores

### Parallel Opportunities

- **Setup**: all five tasks
- **Foundational**: the six model tasks after T006; T017, T021, T022 and T024 beside them; T023 after T017, as both edit `server/types.ts`
- **Each story**: all its [P] test tasks together, then its [P] implementation tasks
- **Across stories**: after US2, US3 and US6 can proceed together, apart from shared registration files; after US3, US4 and US5 can too

---

## Parallel Examples

### Foundational

```text
T007 BackupSettings model               T008 BackupDestination model
T009 BackupSchedule models              T010 BackupRun model
T011 BackupArchive model                T012 BackupRestore model
T021 Filtered agent factory             T022 Strict zip reading
```

### User Story 1

```text
Tests:          T025, T026, T027, T028, T029
Implementation: T030 providers, T031 error text, T032 locations, T038 client store
```

### User Story 2

```text
Tests:          T040, T041, T042, T043, T044, T045, T046, T047, T048
Implementation: T049 next slot, T050 manifest, T051 notification types, T061 clean-up, T065 client stores
```

### User Story 3

```text
Tests:          T068, T069, T070, T071, T072, T073
Implementation: T074 reference helper, T075 tree merge, T087 client store
```

### User Story 4

```text
Tests:          T092, beside T091
Implementation: T094 schedule form, T095 destination form
```

### User Story 5

```text
Tests:          T097, T098, T099
```

### User Story 6

```text
T106 can start while US3 is in progress; T107, T108 and T109 then run in order
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational.
2. Complete User Story 1. This is the smallest increment that can be demonstrated, but it has little value alone.
3. Complete User Stories 2 and 3. **The smallest release is US1 + US2 + US3**, all P1, because a backup without a faithful restore has limited value.
4. Stop and run quickstart scenarios 1 to 4, then do T090 and T091 before publishing.

### Incremental Delivery

Each phase can be merged separately, because the feature is off by default until T090. After that, add US4, US5 and US6 in any order. Server rules for delegation exist from Phase 2, so a release before the rest of US4 is safe once T091 passes.

### Parallel Team Strategy

After US2: one developer on US3, then US5; one on US6, then US4 and Polish.

---

## Notes

Decisions made while generating these tasks, as nobody was available to ask:

- **Refactors in Foundational**: Zip reading, the JSON writer and the queue are used by later stories only, but stay in Phase 2 as in plan.md, so that changes to existing behaviour are merged and tested first.
- **Holds in US2**: Holding and confirming destinations belongs to US2, not US4, because it protects content from the first scheduled run.
- **No health monitor on the backups queue** (T024): research.md does not mention it, but `server/queues/HealthMonitor.ts` ends the process when more than 50 jobs wait without activity, which a nightly peak would trigger. Stale runs are detected by heartbeat instead.
- **`revisions.create` and `collections.create` also suppressed** (T085, T103): R31 names document events, but these two also notify people or post to Slack.
- **Upload expiry extended** (T102): The 24 hours in R35 start at upload and those of a prepared restore start later, so the file could otherwise disappear first.
- **R32 confirmed as designed**: In-place restores that would add pages to a publicly shared collection are refused. research.md lists this for review.
