# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but plan.md (Constitution Check, Testing) and AGENTS.md require unit tests for signing, retention, scheduling, policies and in-place matching, and quickstart.md lists focused Vitest runs. Each test task is written before the implementation it covers, and must fail first.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P1, P1, P2, P2, P3) so each story can be built, tested and shipped on its own.

**Citations**: Every field with a constraint in `data-model.md` is cited as `data-model.md` `Entity.field` in the task that implements it. Tasks do not repeat unchanged constraints.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US6)
- Include exact file paths in descriptions

## Path Conventions

Monorepo layout from plan.md: `server/` (Koa, Sequelize, queues), `shared/` (types and schemas), `app/` (React and MobX), `specs/001-scheduled-backups/` (design documents).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and shared types that every later phase imports

- [ ] T001 Add `SCHEDULED_BACKUPS_ENABLED` (default `true` when `env.isCloudHosted` is false, `false` when true) and `SCHEDULED_BACKUPS_MAX_ARCHIVE_SIZE` (default `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE`) to `server/env.ts` (research.md Decisions 8 and 10; quickstart.md environment table)
- [ ] T002 [P] Create shared enums in `shared/types/backups.ts`: destination provider (`aws`, `r2`, `b2`, `minio`, `other`), schedule frequency (`hourly`, `daily`, `weekly`), run kind (`backup`, `restore`), run state (`running`, `complete`, `failed`, `skipped`), run trigger (`schedule`, `manual`, `restore`), verification (`verified`, `unverified`, `failed`), restore mode (`new`, `inPlace`), and reason codes (`paused`, `provider_error`, `oversize`, `no_collections`, `stale`, `verification_failed`). Cite `data-model.md` `BackupDestination.provider`, `BackupSchedule.frequency`, `BackupRun.kind`, `BackupRun.state`, `BackupRun.reason`, `BackupRun.trigger`, `BackupRun.verification`
- [ ] T003 [P] Add `TeamPreference.CollectionManagersCanBackup` (default `true`) to `shared/types/team.ts`, and a server-side `scheduledBackupsEnabled` preference key that is excluded from the `teams.update` writable fields in `server/routes/api/teams/teams.ts`. Cite `data-model.md` Team preferences `collectionManagersCanBackup` (admin-writable) and `scheduledBackupsEnabled` (operator-only, not writable through the team update API)
- [ ] T004 [P] Create RPC validation schemas in `shared/schema/backups.ts` for destination create, update, check, checkDraft and delete; schedule create, update, pause, resume, run and delete; run list and info; archive listing; and restore (shape per `contracts/api.md`). Cite `data-model.md` `BackupDestination.name`, `BackupDestination.endpoint`, `BackupDestination.prefix`, `BackupSchedule.retention` (1 to 365), `BackupSchedule.timeOfDay` (`HH:mm`), `BackupSchedule.dayOfWeek` (0 to 6), `BackupSchedule.folder` (single path segment)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, feature gating, archive signing and the S3 client. These MUST be complete before any user story work begins.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Generate with `yarn sequelize migration:create --name=create-backup-destinations` and implement `server/migrations/<timestamp>-create-backup-destinations.ts`: table `backup_destinations` with every column in `data-model.md` `BackupDestination` (including `deletedAt` for soft delete and `createdById` set null on user delete), a unique `(teamId, name)` index where `deletedAt IS NULL`, and an index on `(teamId)`
- [ ] T006 Generate with `yarn sequelize migration:create --name=create-backup-schedules` and implement `server/migrations/<timestamp>-create-backup-schedules.ts`: table `backup_schedules` (depends on T005) with every column in `data-model.md` `BackupSchedule`, a restrict foreign key from `destinationId` to `backup_destinations`, a unique `(teamId, name)` index where `deletedAt IS NULL`, a partial index on `nextRunAt` where `deletedAt IS NULL AND paused = false`, and an index on `destinationId`; plus table `backup_schedule_collections` with primary key `(scheduleId, collectionId)` and cascade foreign keys (`data-model.md` join table)
- [ ] T007 Generate with `yarn sequelize migration:create --name=create-backup-runs` and implement `server/migrations/<timestamp>-create-backup-runs.ts` (depends on T006): table `backup_runs` with every column in `data-model.md` `BackupRun` (`archiveKey` length 2048, `archiveSize` bigint), a partial unique index on `(scheduleId) WHERE state = 'running'` (FR-014), an index on `(scheduleId, startedAt DESC)`, and an index on `(teamId, startedAt)`
- [ ] T008 [P] Create `server/models/BackupDestination.ts` as a ParanoidModel on `backup_destinations`. Use `Encrypted` from `server/models/decorators/Encrypted.ts` for `accessKeyId` and `secretAccessKey` (`data-model.md` `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`). Add validators for `name`, `region`, `bucket` required (`BackupDestination.name`, `BackupDestination.region`, `BackupDestination.bucket`), `endpoint` as an absolute `http` or `https` URL (`BackupDestination.endpoint`), `prefix` with no `..` segments and no leading or trailing slash after normalization (`BackupDestination.prefix`), and both-or-neither credentials (`BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`). `provider` is an enum (`BackupDestination.provider`). Follow the AGENTS.md class member order
- [ ] T009 [P] Create `server/models/BackupSchedule.ts` as a ParanoidModel on `backup_schedules`, with a `belongsToMany` to `Collection` through `backup_schedule_collections`. Validators and defaults: `name` (`BackupSchedule.name`), `folder` single path segment (`BackupSchedule.folder`), `frequency` enum (`BackupSchedule.frequency`), `timeOfDay` required for daily and weekly (`BackupSchedule.timeOfDay`), `dayOfWeek` 0 to 6 required for weekly (`BackupSchedule.dayOfWeek`), `retention` 1 to 365 (`BackupSchedule.retention`), `includeAttachments` default true (`BackupSchedule.includeAttachments`), `allCollections` (`BackupSchedule.allCollections`), `paused` default false (`BackupSchedule.paused`), `consecutiveFailures` default 0 (`BackupSchedule.consecutiveFailures`), `nextRunAt` (`BackupSchedule.nextRunAt`)
- [ ] T010 [P] Create `server/models/BackupRun.ts` on `backup_runs` with enum attributes for `kind`, `state`, `reason`, `trigger` and `verification` (`data-model.md` `BackupRun.kind`, `BackupRun.state`, `BackupRun.reason`, `BackupRun.trigger`, `BackupRun.verification`), `archiveKey` (`BackupRun.archiveKey`), `archiveSize` bigint (`BackupRun.archiveSize`), `error` bounded text (`BackupRun.error`), and JSONB `progress` and `summary` (`BackupRun.progress`, `BackupRun.summary`). `scheduleId` cascades from the schedule (`BackupRun.scheduleId`)
- [ ] T011 Register `BackupDestination`, `BackupSchedule` and `BackupRun` in the model registry used by the database setup (depends on T008, T009, T010; locate the existing registry in `server/storage/database.ts` or `server/models/index.ts`)
- [ ] T012 [P] Create `server/utils/backups/backupFeature.ts` with functions for the instance switch (`env.SCHEDULED_BACKUPS_ENABLED`), the per-workspace flag (team preference `scheduledBackupsEnabled`, unset means the instance default), and the hourly rule (allowed when `env.isCloudHosted` is false, or when the team plan is Enterprise through `shared/utils/PlanHelper.ts`). Cite `data-model.md` `BackupSchedule.frequency` and Team preferences `scheduledBackupsEnabled`. Depends on T001, T003
- [ ] T013 [P] Create `server/utils/backups/archiveManifest.ts` for the manifest in `contracts/archive-format.md`: derive the key with HKDF-SHA256 (empty salt, info `outline:scheduled-backups:manifest:v1`, 32 bytes) from `SECRET_KEY`; canonical JSON (recursively sorted keys); sign with HMAC-SHA256 and `keyId` `v1`; verify with `crypto.timingSafeEqual`; reject any `manifestVersion` other than 1 or any algorithm other than `HMAC-SHA256`. Depends on T001
- [ ] T014 [P] Create `server/utils/backups/backupStorageClient.ts`: a per-destination S3 client built with the existing `@aws-sdk/client-s3`. Use the stored credential pair when both are present (`BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`), otherwise the server's default credential chain (FR-004). Use `BackupDestination.endpoint`, `region`, `bucket` and `forcePathStyle`. Provide put, list (prefix with trailing slash and `/` delimiter), get to a temporary file, and delete. Map provider failures to a status and a body truncated to 2048 characters (`contracts/api.md`). Depends on T008
- [ ] T015 [P] Create the fake S3-compatible client in `server/test/mocks/backupS3.ts` (in-memory objects, put, list with prefix and delimiter, get, delete, and injectable failures for unreachable and rejected requests). It is used by the storage, check, runner and restore tests
- [ ] T016 [P] Create `server/utils/backups/archiveManifest.test.ts`: sign then verify round trip; one altered byte in a file checksum fails; rotating `SECRET_KEY` fails verification; unknown `manifestVersion` or algorithm fails. Depends on T013
- [ ] T017 [P] Create `server/utils/backups/backupFeature.test.ts`: instance switch on and off; self-hosted default on; cloud default off; per-workspace flag overrides; hourly allowed on self-hosted and refused on cloud for non-Enterprise plans. Depends on T012

**Checkpoint**: Foundation ready. Tables, models, signing, feature gating and the S3 client exist. User story work can begin.

---

## Phase 3: User Story 1 - Connect a storage destination and verify it (Priority: P1) 🎯 MVP

**Goal**: An admin (or a collection manager, when allowed) can add a destination, edit it safely, and run a four-step connection check that shows the provider's own error text.

**Independent Test**: Add a destination against a test bucket and confirm four passing check steps. Point it at a bucket with a wrong secret and confirm the failing step shows the provider's error text. Edit only the prefix with the secret empty and confirm the check still passes (quickstart.md scenarios 1 to 4).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T018 [P] [US1] Create `server/commands/backupDestinationChecker.test.ts`: steps run in order write, list, read, delete; a failing step stops the sequence and returns `status` and `body` truncated to 2048 characters; a draft with no access key uses the environment credentials and stores no key. Uses the fake client from T015
- [ ] T019 [P] [US1] Create `server/policies/backupDestination.test.ts`: admin allowed; collection manager allowed only when `collectionManagersCanBackup` is on; member, viewer and guest denied

### Implementation for User Story 1

- [ ] T020 [US1] Create `server/policies/backupDestination.ts` with cancan-style rules (admin; collection manager when the preference is on) and register it in `server/policies/index.ts`. Depends on T003, T019
- [ ] T021 [US1] Create `server/commands/backupDestinationChecker.ts`: write a small test object under the prefix, list the prefix, read it back and compare content, delete it. Return `{ ok, checkedAt, steps }` per `contracts/api.md`, and persist `lastCheckedAt` and `lastCheckResult` on saved destinations (`data-model.md` `BackupDestination.lastCheckResult`). Depends on T014, T018
- [ ] T022 [US1] Create `server/commands/backupDestinationSaver.ts` for create and update. An empty `secretAccessKey` keeps the saved value (FR-006, `data-model.md` `BackupDestination.secretAccessKey`); clearing needs an explicit `clearCredentials: true`; name unique per workspace (`BackupDestination.name`); endpoint validated (`BackupDestination.endpoint`). Record an audit event with changed field names and no secret values (FR-036). Depends on T008, T020
- [ ] T023 [US1] Create `server/commands/backupDestinationDeleter.ts`: soft delete, refused with a message naming the schedules that use the destination while any non-deleted schedule references it (FR-007; `data-model.md` `BackupSchedule.destinationId` restrict). Depends on T009, T020
- [ ] T024 [P] [US1] Create `server/presenters/backupDestination.ts` returning `id, name, provider, endpoint, region, bucket, prefix, forcePathStyle, hasCredentials, secretHint, lastCheckedAt, lastCheckResult, createdAt, updatedAt`. Never return `accessKeyId` or `secretAccessKey`; `secretHint` shows only the last four characters (FR-008)
- [ ] T025 [P] [US1] Extend the sanitizer in `server/logging/sanitize.ts` so secret-named keys (`secretAccessKey`, `accessKeyId`, and similar) are filtered case-insensitively, ignoring underscores and hyphens, and add cases to its test file (FR-008; AGENTS.md error-report rule)
- [ ] T026 [US1] Create `server/routes/api/backupDestinations/backupDestinations.ts` with `list`, `create`, `update`, `delete`, `check` and `checkDraft`. Use `auth()`, the schemas from T004, the presenter from T024, the feature gate from T012, and `rateLimiter` (10 per minute per user) on `check` and `checkDraft`. Register it in `server/routes/api/index.ts`. Depends on T020 to T024
- [ ] T027 [P] [US1] Create the MobX model `app/models/BackupDestination.ts`
- [ ] T028 [P] [US1] Create `app/stores/BackupDestinationsStore.ts` using `CoalescedFetch` for fetches (AGENTS.md)
- [ ] T029 [P] [US1] Create `app/scenes/Settings/components/backupProviderPresets.ts` mapping each provider to a default endpoint and `forcePathStyle` (FR-002)
- [ ] T030 [US1] Create `app/scenes/Settings/components/BackupDestinationForm.tsx`. Changing the provider fills in the endpoint and addressing style only; a user-edited endpoint is kept (FR-002). Leave the secret field empty to keep the saved secret. Depends on T027, T028, T029
- [ ] T031 [P] [US1] Create `app/scenes/Settings/components/BackupDestinationForm.test.tsx` covering a provider change that keeps a user-edited endpoint, and an empty secret field on save. Depends on T030
- [ ] T032 [P] [US1] Create `app/scenes/Settings/components/BackupCheckResult.tsx` showing the four steps with pass or fail and the provider's body on failure
- [ ] T033 [US1] Create `app/scenes/Settings/Backups.tsx` with a destinations section, add the `/settings/backups` route and the settings navigation entry next to Export and Import. Depends on T030, T032

**Checkpoint**: User Story 1 works on its own. Destinations can be created, edited and checked.

---

## Phase 4: User Story 2 - Run scheduled backups of collections automatically (Priority: P1)

**Goal**: A collection manager or admin creates a schedule. At each due time the system writes a signed zip archive to the destination, applies retention in the schedule's exact folder, and records each run.

**Independent Test**: Create a daily schedule for two collections with retention 2. Trigger three runs. Confirm three archives were written, only two remain in the folder, and each run is listed in history (quickstart.md scenarios 5 to 9).

### Tests for User Story 2 ⚠️

- [ ] T034 [P] [US2] Create `server/models/helpers/BackupScheduleHelper.test.ts`: next due time for hourly, daily and weekly frequencies in UTC and in a non-UTC workspace time zone; DST transitions; `nextRunAt` never lands in the past; missed due times do not produce a burst of runs
- [ ] T035 [P] [US2] Create `server/utils/backups/backupRetention.test.ts`: `nightly/` retention does not touch `nightly-departments/`; only `<UTC timestamp>.zip` names are candidates; the newest N are kept and the oldest are deleted first; nothing is deleted when a run failed
- [ ] T036 [P] [US2] Create `server/commands/backupRunner.test.ts`: a successful run is `complete` with size and `verification` set; an unreachable provider leaves no object at the final key, marks the run `failed` with `provider_error`, and skips retention; a run over `SCHEDULED_BACKUPS_MAX_ARCHIVE_SIZE` fails before upload with `oversize`; a paused schedule records `skipped` with `paused`; a second run while one is running gets a conflict; a collection deleted before the run is left out; zero remaining collections fail with `no_collections`; sub-pages added after creation are included (FR-012); a run still happens after the creator is removed
- [ ] T037 [P] [US2] Create `server/routes/api/backupSchedules/backupSchedules.test.ts`: `run` returns 409 with "A backup is already running for this schedule"; hourly refused on cloud for non-Enterprise (FR-037); a manager cannot add an unmanaged collection (FR-013); a non-admin cannot save an empty collection list (FR-010)

### Implementation for User Story 2

- [ ] T038 [US2] Create `server/policies/backupSchedule.ts` (admin full access; a manager can edit, run, pause and delete schedules that include a collection they manage; only admins can save `allCollections`; a manager can add only collections they manage) and register it in `server/policies/index.ts`. Depends on T019 pattern, T003
- [ ] T039 [P] [US2] Create `server/models/helpers/BackupScheduleHelper.ts` with next-due-time math in the workspace time zone from `frequency`, `timeOfDay` and `dayOfWeek` (`data-model.md` `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.dayOfWeek`), stored in UTC in `nextRunAt` (`BackupSchedule.nextRunAt`). Depends on T009, T034
- [ ] T040 [US2] Create `server/commands/backupScheduleSaver.ts` for create and update: `name` unique per workspace (`BackupSchedule.name`); `folder` single segment (`BackupSchedule.folder`); `retention` 1 to 365 (`BackupSchedule.retention`); `includeAttachments` default true (`BackupSchedule.includeAttachments`); an empty collection list is stored as `allCollections` (`BackupSchedule.allCollections`) and only admins may save it; hourly through `backupFeature` (T012); destination must belong to the workspace (`BackupSchedule.destinationId`). Recompute `nextRunAt` on frequency, time, day or pause changes. Record audit events with changed field names and no secrets. Depends on T009, T012, T038, T039
- [ ] T041 [US2] Create `server/commands/backupScheduleLifecycle.ts` for pause, resume and soft delete (`BackupSchedule.paused`). Pausing does not stop a run in progress. Delete does not remove archives from destinations. Depends on T040
- [ ] T042 [US2] Create `server/queues/processors/BackupScheduleProcessor.ts`, which replaces the schedule's Bull delayed job at `nextRunAt` on create, update, pause, resume and after each run. Schedule it from `afterCommit`, non-fatal, so a queue failure does not fail the committed change (AGENTS.md). Depends on T039
- [ ] T043 [US2] Refactor `server/queues/tasks/ExportJSONTask.ts` to expose a reusable archive writer that takes an explicit scope (team and collection ids), an `includeEmails` flag set to false for backups, and no user object. Write `exportVersion: 2` (research.md Decision 7; `contracts/archive-format.md` `metadata.json`). Stream attachments with `AttachmentHelper.addToArchive` and pass the client disconnect signal (AGENTS.md). Keep `ExportJSONTask.test.ts` passing
- [ ] T044 [P] [US2] Create `server/utils/backups/backupRetention.ts`: list with prefix `<prefix>/<folder>/` and delimiter `/`, keep only `<UTC timestamp>.zip` names, keep the newest `retention` (`BackupSchedule.retention`), delete the rest oldest first. Depends on T014, T035
- [ ] T045 [US2] Create `server/commands/backupRunner.ts`: insert a `running` `BackupRun` (a unique violation returns the conflict, FR-014; `data-model.md` `BackupRun.state`); build the zip in a temporary file with the T043 writer for the schedule's scope (all non-personal collections when `allCollections`, FR-010); check size against `SCHEDULED_BACKUPS_MAX_ARCHIVE_SIZE` before upload (`BackupRun.reason` `oversize`, FR-039); add `manifest.json` from T013 with `runId`, `scheduleId`, `runAt`, `files` and signature (`BackupRun.manifestSignature`); upload with one `PutObject` to `<prefix>/<folder>/<YYYY-MM-DDTHHmmssZ>.zip` (FR-019; `BackupRun.archiveKey`). On failure delete any object at that key and record a bounded `BackupRun.error`. On success set `complete`, `archiveSize` (`BackupRun.archiveSize`), `verification` `verified`, then run retention. A retention failure is logged and reported in `error` without changing the state. Use the system context for the schedule's workspace (research.md Decision 3). Update `consecutiveFailures` (`BackupSchedule.consecutiveFailures`). Record `backup.complete` and `backup.failed` audit events. Depends on T010, T013, T014, T039, T043, T044
- [ ] T046 [US2] Create `server/queues/tasks/RunBackupScheduleTask.ts`: when due and paused, write a `skipped` run with reason `paused` and advance `nextRunAt`; otherwise call the runner. Disable Bull retries for the upload step (research.md Decision 9). Depends on T042, T045
- [ ] T047 [US2] Create `server/queues/tasks/BackupSchedulesDueTask.ts` as an hourly `CronTask` backstop. It runs schedules with `nextRunAt <= now` that are not paused and have no run in progress, and marks `running` rows older than 2 hours as `failed` with reason `stale` (`BackupRun.reason`). Register it through the existing cron mechanism in `server/services/cron.ts`. Depends on T042, T046
- [ ] T048 [P] [US2] Create `server/presenters/backupSchedule.ts` returning `id, name, destinationId, folder, frequency, timeOfDay, dayOfWeek, retention, includeAttachments, allCollections, collectionIds` (empty when `allCollections`), `paused, nextRunAt, lastRunAt, consecutiveFailures, lastRun, createdAt, updatedAt`
- [ ] T049 [P] [US2] Create `server/presenters/backupRun.ts` returning the fields in `contracts/api.md` for runs
- [ ] T050 [US2] Create `server/routes/api/backupSchedules/backupSchedules.ts` with `list` (only manageable schedules), `info`, `create`, `update`, `pause`, `resume`, `run` (`rateLimiter`; 409 on conflict) and `delete`. Register it in `server/routes/api/index.ts`. Depends on T040, T041, T045, T048
- [ ] T051 [US2] Create `server/routes/api/backupRuns/backupRuns.ts` with `list` (last 90 days, optional `scheduleId` and `kind`) and `info`. Register it in `server/routes/api/index.ts`. Depends on T049
- [ ] T052 [P] [US2] Create the MobX models `app/models/BackupSchedule.ts` and `app/models/BackupRun.ts`
- [ ] T053 [P] [US2] Create `app/stores/BackupSchedulesStore.ts` and `app/stores/BackupRunsStore.ts` using `CoalescedFetch` or `KeyedCoalescedFetch`
- [ ] T054 [US2] Create `app/scenes/Settings/components/BackupScheduleForm.tsx`: name, destination, folder, frequency (hourly shown only when `backupFeature` allows it), `timeOfDay`, `dayOfWeek`, retention (1 to 365), "Include attachments" on by default, collections, and an admin-only "whole workspace" option. Depends on T052, T053
- [ ] T055 [US2] Create `app/scenes/Settings/components/BackupRunHistory.tsx` listing start time, duration, archive location, size and outcome, with a "Run now" control that shows "A backup is already running for this schedule" on 409. Depends on T053
- [ ] T056 [US2] Extend `app/scenes/Settings/Backups.tsx` with a schedules section that uses T054 and T055. Depends on T033, T054, T055
- [ ] T057 [P] [US2] Create `app/scenes/Settings/components/BackupScheduleForm.test.tsx` covering the whole-workspace option hidden for non-admins and the retention bounds. Depends on T054

**Checkpoint**: User Stories 1 and 2 work. Scheduled, signed archives are written, retained and recorded.

---

## Phase 5: User Story 3 - Restore an archive as a new collection (Priority: P1)

**Goal**: A user who can create collections lists archives in a destination (or uploads a zip), verifies them, and restores them as a new collection through the existing JSON import pipeline.

**Independent Test**: Back up a collection, restore it as a new collection, and confirm page count, titles and content match and the summary links to the new collection (quickstart.md scenarios 10 to 12).

### Tests for User Story 3 ⚠️

- [ ] T058 [P] [US3] Create `server/commands/backupRestorer.test.ts`: an archive with one altered page file stops with "This archive was changed after it was created", writes nothing and marks the run `failed` with `verification_failed`; a valid archive is `verified`; a zip without `manifest.json` is `unverified`; an archive over the limit is refused with a message naming it (FR-033); an archive that exceeds `ZipHelper` entry-count, aggregate or per-entry limits is rejected
- [ ] T059 [P] [US3] Create `server/routes/api/backups/backups.test.ts`: archive listing is newest first; `mode: "new"` requires permission to create collections; restore returns 202 with a `running` run

### Implementation for User Story 3

- [ ] T060 [US3] Create `server/commands/backupRestorer.ts`: read the object to a temporary file through T014; enforce `SCHEDULED_BACKUPS_MAX_ARCHIVE_SIZE` (FR-033); enforce `ZipHelper` entry-count, aggregate read-byte and per-entry limits (AGENTS.md); verify with T013 by streaming SHA-256 for every `files` entry and rejecting missing or extra entries (`contracts/archive-format.md` Verification). Set `BackupRun.verification` (`verified`, `unverified` or `failed`). Stop before any write on failure. Archives without a manifest are restorable and marked "Created outside Scheduled Backups" (FR-024). Depends on T013, T014, T015
- [ ] T061 [US3] Expose in `server/queues/tasks/JSONAPIImportTask.ts` a way to start the existing JSON import from a verified file produced by restore, so that "Restore as new collection" uses the same pipeline (FR-026; research.md Decision 13). If import state changes are touched, follow the AGENTS.md import rule: reload the import under a row lock in the transaction, preserve `Processed` and `Import.terminalStates`, never mark a completed task errored, and test cancellation and late failure callbacks. Depends on T060
- [ ] T062 [US3] Create `server/queues/tasks/RestoreBackupTask.ts`, a background restore that updates `BackupRun.progress` (`pagesRestored`, `pagesTotal`, `attachmentsRestored`, `attachmentsTotal`, FR-032) and writes `BackupRun.summary` with `collectionId` and `skipped`. If uploads are run in parallel inside this retryable task, await all with `Promise.allSettled` before rejecting (AGENTS.md). Depends on T060, T061
- [ ] T063 [US3] Create `server/routes/api/backups/backups.ts` with `archives` (reuses the listing in T044, newest first, FR-025) and `restore` (`source` `destination` or `upload`, with `mode: "new"` for now; returns 202). Use `rateLimiter` on restore, a `fileOperations` upload reference for `source.type = "upload"` (`contracts/api.md`), and the audit event `backup.restore`. Register it in `server/routes/api/index.ts`. Depends on T044, T060, T062
- [ ] T064 [P] [US3] Create `app/scenes/Settings/components/BackupRestoreDialog.tsx`: archives in a chosen destination, newest first, with schedule name, size and time; upload option; "Restore as new collection"; the "Created outside Scheduled Backups" label for unverified archives; progress; and a summary that links to the new collection
- [ ] T065 [US3] Add a "Restore from backup" entry point in `app/scenes/Settings/Backups.tsx` that opens T064. Depends on T056, T064

**Checkpoint**: Users can restore backups and uploaded exports as new collections. Tampered archives are refused before any write.

---

## Phase 6: User Story 4 - Restore in place without breaking links (Priority: P2)

**Goal**: A collection manager restores an archive into an existing collection. Existing pages return to their archived content as a revision, deleted pages return with their original web addresses, and pages outside the target are never touched.

**Independent Test**: Back up a collection, delete half its pages, edit some, restore in place. Confirm deleted pages return with their original `urlId`, edited pages have a new revision, newer pages are unchanged, and a link to a restored page still resolves (quickstart.md scenarios 13 and 14).

### Tests for User Story 4 ⚠️

- [ ] T066 [P] [US4] Create `server/commands/backupRestoreInPlace.test.ts` covering: an existing page in the target is updated as a new revision; a trashed page in the target returns with its original `id` and `urlId`; a permanently deleted page is recreated with its original `id` and `urlId`; a page created after the archive is unchanged; a page whose `id` is in another collection is not read beyond the existence check, not changed or moved, and is reported as skipped; a `urlId` collision is skipped and reported without failing the restore; attachments are reused only when they belong to the target collection or to this restore (FR-030); with several archived collections only the chosen one supplies pages (FR-029). Reload each row from the database to verify persistence (AGENTS.md)

### Implementation for User Story 4

- [ ] T067 [US4] Create `server/commands/backupRestoreInPlace.ts` implementing the matching rules in research.md Decision 11 and FR-027, FR-028: match by archived `id` (`data-model.md` `BackupRun.summary` for skipped entries). Update existing pages with `documentUpdater` (revision, FR-031). Restore trashed pages with `documentRestorer`, then apply archived fields. Recreate missing pages with a direct model create that keeps the original `id` and `urlId` (not `documentCreator`). Check `urlId` collisions and skip. Write content with `withTrailingNode` and `DocumentHelper.applyToState` under a row lock held through the save (AGENTS.md). Use transactions for multi-table writes. Reuse attachments under the FR-030 rule and upload the rest with `attachmentCreator`. Depends on T060, T066
- [ ] T068 [US4] Extend `server/queues/tasks/RestoreBackupTask.ts` with the in-place branch and progress counts. Depends on T062, T067
- [ ] T069 [US4] Extend `server/routes/api/backups/backups.ts` for `mode: "inPlace"`: `targetCollectionId` defaulting to the archive's collection when it still exists (FR-026), `archivedCollectionId` when the archive holds several collections (FR-029), and a manage check on the target collection in the policy (`contracts/api.md`). Depends on T063, T067
- [ ] T070 [US4] Extend `app/scenes/Settings/components/BackupRestoreDialog.tsx` with in-place mode, a target collection picker, an archived collection picker when needed, and a summary that lists skipped pages. Depends on T064, T069

**Checkpoint**: In-place restore keeps web addresses and never touches other collections.

---

## Phase 7: User Story 5 - Keep archives trustworthy and access-limited (Priority: P2)

**Goal**: Backup settings, runs and restores are visible only to people with the right access. Members, viewers and guests see only "Last backed up" on collections in a schedule. Secrets are never shown or audited in full.

**Independent Test**: Sign in as a viewer and confirm no backup settings are visible, while the collection overview shows "Last backed up" (quickstart.md scenario 15). Tampering is covered by User Story 3.

### Tests for User Story 5 ⚠️

- [ ] T071 [P] [US5] Create `server/policies/backupAccess.test.ts` (SC-006): a viewer, a guest and a manager of a different collection cannot read schedules, runs, restores, archives or destination settings they could not already read or manage
- [ ] T072 [P] [US5] Create `server/presenters/collection.test.ts` (or extend it if present): `lastBackedUpAt` is set only for a collection in a schedule with a successful run, and is returned to viewers and guests with no other backup field (FR-035)
- [ ] T073 [P] [US5] Create `server/presenters/backupDestination.test.ts`: `secretHint` shows only the last four characters; no response from create, update, list or check contains a full key (FR-008)
- [ ] T074 [P] [US5] Create `server/commands/backupAudit.test.ts`: audit event payloads for destination, schedule and restore actions include changed field names and IP, and never include `accessKeyId`, `secretAccessKey` or their values (FR-036)

### Implementation for User Story 5

- [ ] T075 [US5] Extend `server/presenters/collection.ts` with `lastBackedUpAt` (FR-035; `contracts/api.md` Collection presenter). Load it in `collections.info` and `collections.list` in `server/routes/api/collections/collections.ts` without per-collection queries. Depends on T045, T072
- [ ] T076 [US5] Restrict `server/routes/api/backupSchedules/backupSchedules.ts`, `server/routes/api/backupRuns/backupRuns.ts` and `server/routes/api/backups/backups.ts` list and archive endpoints so they return only items the actor can manage (`contracts/api.md` Authorization summary). Depends on T050, T051, T069, T071
- [ ] T077 [US5] Add the audit field filter for changed fields, excluding secret values, to `server/commands/backupDestinationSaver.ts`, `server/commands/backupScheduleSaver.ts`, `server/commands/backupScheduleLifecycle.ts`, `server/commands/backupRunner.ts` and `server/commands/backupRestorer.ts`. Depends on T022, T040, T041, T045, T060, T074
- [ ] T078 [US5] Create `app/scenes/Collection/components/CollectionLastBackedUp.tsx` showing "Last backed up" with a time, and render it on the collection overview under `app/scenes/Collection/` (research.md open item on the file location). Depends on T075
- [ ] T079 [US5] Hide the Backups settings entry and route for users without backup access, using the policy abilities in the settings navigation and `app/scenes/Settings/Backups.tsx`. Depends on T033, T076

**Checkpoint**: Access tests pass. Viewers and guests see only "Last backed up". Secrets never appear in responses or audit events.

---

## Phase 8: User Story 6 - Delegated management and failure alerts (Priority: P3)

**Goal**: Admins can allow or disallow collection managers to set up backups. When allowed, managers share schedules for collections they manage. After three consecutive failures the creator and every admin are notified.

**Independent Test**: As a collection manager with the setting on, create a schedule, then remove the creator's access and confirm it still runs. Force three consecutive failures and confirm one notification and one email to the creator and each admin (quickstart.md scenarios 15 and 16).

### Tests for User Story 6 ⚠️

- [ ] T080 [P] [US6] Create `server/commands/backupFailureNotifier.test.ts`: notification fires only on the third consecutive failure (`BackupSchedule.consecutiveFailures`), not on the first, second or fourth; it reaches the creator and all admins; success resets the counter; an unsubscribed or missing recipient gets no email, and the mailer is not called (AGENTS.md `beforeSend`)
- [ ] T081 [P] [US6] Extend `server/policies/backupSchedule.test.ts` with: with "Collection managers can set up backups" off, managers are denied; two managers of the same collection can both edit the name and retention

### Implementation for User Story 6

- [ ] T082 [US6] Add `BackupScheduleFailed` to `NotificationEventType` in `shared/types/notifications.ts` and to the notification settings list used by `server/models/helpers/NotificationSettingsHelper.ts`. Depends on T002
- [ ] T083 [US6] Create `server/emails/templates/BackupScheduleFailedEmail.tsx`. Its `beforeSend` reloads the recipient and checks notification settings, returning false when unsubscribed or missing (AGENTS.md). Depends on T082
- [ ] T084 [US6] Create `server/commands/backupFailureNotifier.ts`: when a failure makes `consecutiveFailures` exactly 3, create an in-app notification and send the email (via `EmailTask`) to the creator and every workspace admin (FR-017; `contracts/api.md` Events and notifications). Depends on T082, T083, T080
- [ ] T085 [US6] Call `backupFailureNotifier` from `server/commands/backupRunner.ts` after the failure counter changes, non-fatally. Depends on T045, T084
- [ ] T086 [US6] Add the admin-only "Collection managers can set up backups" toggle (default on) to `app/scenes/Settings/Backups.tsx`, writing `collectionManagersCanBackup` through `teams.update` (`data-model.md` Team preferences `collectionManagersCanBackup`, FR-034). Depends on T003, T033
- [ ] T087 [US6] Limit the collection picker in `app/scenes/Settings/components/BackupScheduleForm.tsx` for non-admin editors to collections they manage, and disable the whole-workspace option for them (FR-013, FR-010). Depends on T054

**Checkpoint**: All six user stories work independently. Delegation and failure alerts are in place.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Cleanup, operator tooling, enforcement of the feature switches, documentation and static checks

- [ ] T088 [P] Create `server/queues/tasks/CleanupOldBackupRunsTask.ts` to delete `backup_runs` older than 90 days (FR-016; uses the `(teamId, startedAt)` index from T007) and register it in the cron mechanism. Add `server/queues/tasks/CleanupOldBackupRunsTask.test.ts`
- [ ] T089 [P] Create the operator script `server/scripts/setBackupsEnabledForTeam.ts` that sets the server-only `scheduledBackupsEnabled` preference for a workspace (research.md Decision 8; FR-038). Document its usage in `specs/001-scheduled-backups/quickstart.md` only
- [ ] T090 Enforce the instance switch and the per-workspace flag across every backup route (403 with the message in `contracts/api.md`) and in `server/queues/tasks/BackupSchedulesDueTask.ts` (due runs stop; existing archives untouched, per spec Edge Cases). Depends on T012, T047, T026, T050, T051, T063
- [ ] T091 [P] Add JSDoc with a description, `@param` and `@return` (lowercase start, period end) and `@throws` where applicable to every exported function and class in the new files under `server/utils/backups/`, `server/commands/backup*.ts`, `server/models/Backup*.ts` and `shared/types/backups.ts`
- [ ] T092 Run `yarn db:migrate` (AGENTS.md), then confirm the partial unique index on `backup_runs` and the indexes in `data-model.md` exist, and that `server/scripts/checkMigrations.ts` passes
- [ ] T093 Run the focused tests listed in `quickstart.md` (`yarn test server/utils/backups`, `yarn test server/commands/backup`, `yarn test server/queues/tasks/RunBackupScheduleTask.test.ts`, `yarn test server/routes/api/backupSchedules`, `yarn test app/scenes/Settings/Backups`), and fix any failures
- [ ] T094 Run `yarn format`, `yarn lint` and `yarn tsc` and fix every reported issue
- [ ] T095 Run the quickstart.md validation scenarios 1 to 17 against a local stack and record the results in the feature's checklist or the final report
- [ ] T096 Confirm no new Markdown files were created outside `specs/001-scheduled-backups/`, and that the Constitution Check gates in plan.md still hold

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies, can start immediately
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3 to 8)**: All depend on Foundational. US1 and US2 are the core. US3 depends on the archive writer (US2, T043 and T045). US4 depends on US3 (T060 and T062). US5 and US6 extend earlier stories
- **Polish (Phase 9)**: Depends on the stories it touches

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. Independent of other stories
- **User Story 2 (P1)**: Starts after Foundational. Uses the S3 client and destinations from US1 at runtime, but can be tested with the fake client (T015)
- **User Story 3 (P1)**: Needs the archive writer and manifest from US2 (T043, T045) to restore archives the system produced. Uploaded-export restore can start once Foundational is done
- **User Story 4 (P2)**: Needs US3's restorer (T060) and task (T062)
- **User Story 5 (P2)**: Needs the runner (T045) for `lastBackedUpAt`, and the routes from US2 and US3
- **User Story 6 (P3)**: Needs the runner (T045) for the failure counter, and the settings page from US1 (T033)

### Within Each User Story

- Tests (if included) MUST be written and FAIL before implementation
- Policies and helpers before commands
- Commands before routes
- Backend before frontend stores and components
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002, T003 and T004 can run in parallel
- Foundational: T008, T009, T010, T012, T013, T014, T015 can run in parallel once their inputs exist. Migrations T005 to T007 run in order
- Per story: test tasks marked [P] run in parallel. Frontend models, stores and components marked [P] run in parallel with backend work on different files
- US2: T039, T044, T048 and T049 touch different files and can run in parallel

---

## Parallel Example: User Story 2

```bash
# Launch the tests for User Story 2 together:
Task: "Create server/models/helpers/BackupScheduleHelper.test.ts"
Task: "Create server/utils/backups/backupRetention.test.ts"
Task: "Create server/commands/backupRunner.test.ts"
Task: "Create server/routes/api/backupSchedules/backupSchedules.test.ts"

# Launch independent implementation files together:
Task: "Create server/models/helpers/BackupScheduleHelper.ts"
Task: "Create server/utils/backups/backupRetention.ts"
Task: "Create server/presenters/backupSchedule.ts"
Task: "Create server/presenters/backupRun.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run the connection check against a test bucket and confirm the four steps and failure text (quickstart.md scenarios 1 to 4)

The first increment that delivers an off-site copy is US1 plus US2 (Phases 1 to 4). It is the smallest set that writes archives. US3 is the first set that restores them.

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: destinations and connection check (MVP)
3. US2: scheduled, signed, retained archives
4. US3: restore as new collection and tamper refusal
5. US4: in-place restore
6. US5: access limits and "Last backed up"
7. US6: delegation and failure alerts
8. Polish: cleanup, operator tooling, switches, static checks

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Each user story is independently completable and testable at its checkpoint
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Avoid: vague tasks, same-file conflicts between parallel tasks, and cross-story dependencies that break independence
- Decisions taken without a human to answer, recorded here: (1) test tasks are included because plan.md and AGENTS.md require them, even though the spec does not ask for TDD; (2) destination and schedule create, update and delete logic lives in `server/commands/` (not in routes), following AGENTS.md; (3) US1 and US2 are both P1, and US1 alone is the MVP per the template, with US1 plus US2 as the first useful increment
