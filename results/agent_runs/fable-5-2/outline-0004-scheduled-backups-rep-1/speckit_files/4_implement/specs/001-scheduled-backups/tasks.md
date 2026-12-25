---

description: "Task list for the Scheduled Backups feature"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (api.md, permissions.md, archive-format.md), quickstart.md

**Tests**: Included. The plan requires a collocated `.test.ts` for every new server file, [contracts/permissions.md](./contracts/permissions.md) lists twelve "Required tests", and [quickstart.md](./quickstart.md) names the test files that must pass. Test-first ordering was not requested, so tests are written with the code they cover: a task that names a `.test.ts` file is not done until that file exists and passes with `yarn test <file>`. The twelve required permission cases have their own tasks.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 – US7, as numbered in spec.md)
- Exact file paths are included in every description

## Path Conventions

- Existing monorepo: `server/`, `app/`, `shared/` at the repository root (plan.md, Project Structure).
- Server tests are collocated (`Foo.ts` → `Foo.test.ts`). No new test directory is created. Fixtures go in the existing `server/test/fixtures/`.
- Route groups follow the `server/routes/api/fileOperations/` precedent: `<name>.ts`, `schema.ts`, `index.ts`, `<name>.test.ts`.
- Migrations are generated with `yarn sequelize migration:create --name=<name>`, which creates `server/migrations/<timestamp>-<name>.js`.

## Conventions for every task

- **Data model citations**: field constraints are defined once, in [data-model.md](./data-model.md). A citation written `data-model.md backup_destinations.name` means the row `name` of the table under the heading `backup_destinations` in that file, together with that section's Validation list. Sections used: `backup_destinations`, `backup_schedules`, `backup_schedule_collections`, `backup_runs`, `collections`, `teams.preferences`, `teams.flags`, `notifications.data`, `imports.scratch`. Tasks do not repeat the constraints; implement them as defined there.
- **Repository rules** (`AGENTS.md`) apply to all code: no `any`, no new markdown files outside `specs/`, JSDoc on every exported function and class, exported members at the top of the file, class member order, early returns, curly braces, an empty line above comments, UI strings through `t()` only in US English with full sentences, no manual translation entries, server tests that use `vi.mock` start with `// @vitest-isolate true`.
- **Secrets**: no task may log, present, emit or store in an event the value of `secretAccessKey` (FR-010, SC-011).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, constants and configuration that every later phase imports. No new dependencies are added (plan.md, Technical Context).

- [X] T001 Add `BACKUPS_ENABLED` (default true), `BACKUPS_ALLOW_SERVER_CREDENTIALS` (default false) and `BACKUPS_MAX_ARCHIVE_SIZE` (default 20 GB in bytes) to `server/env.ts` with validation decorators and JSDoc, and document them as comments in `.env.sample` (research R16; operator documentation lives here, not in a new markdown file)
- [X] T002 [P] Create `shared/types/backups.ts` with every enum in data-model.md "Enums" (`BackupProvider`, `BackupScope`, `BackupFrequency`, `BackupRunType`, `BackupRunTrigger`, `BackupRunState`, `BackupSkipReason`, `BackupRestoreMode`, `BackupVerification`, `BackupCheckStep`, `BackupCheckStatus`) and interfaces for `BackupCheckResult`, `StorageError`, `BackupRunProgress`, `RestoreSummary`, `BackupArchive` and the manifest shapes per contracts/api.md "Shapes" and contracts/archive-format.md, and re-export it from `shared/types/index.ts`
- [X] T003 [P] Add `BackupValidation` to `shared/validations.ts` holding the limits and patterns for the constrained fields, each taken from its canonical definition: data-model.md `backup_destinations.name`, `backup_destinations.endpoint`, `backup_destinations.region`, `backup_destinations.bucket`, `backup_destinations.prefix`, `backup_destinations.accessKeyId`, `backup_schedules.name`, `backup_schedules.folder`, `backup_schedules.timeOfDay`, `backup_schedules.dayOfWeek`, `backup_schedules.retentionCount`, `backup_runs.errorCode`, `backup_runs.error`, `backup_runs.archiveKey`, `backup_runs.summary` (skipped-entry cap), plus the archive name pattern and 5 MB manifest limit from contracts/archive-format.md and the 8 KB storage-error bound (FR-006)
- [X] T004 [P] Add `TeamPreference.BackupsEnabled`, `TeamPreference.CollectionManagersCanBackup` and `TeamPreference.Timezone` with their value types to `shared/types/team.ts`, and their defaults to `TeamPreferenceDefaults` in `shared/constants.ts`, per data-model.md `teams.preferences.backupsEnabled`, `teams.preferences.collectionManagersCanBackup` and `teams.preferences.timezone`
- [X] T005 [P] Add `PlanFeature.ScheduledBackups` and `PlanFeature.HourlyBackups` to `shared/types/plans.ts`, change the Business feature list in `shared/utils/PlanHelper.ts` to an explicit filter that excludes `HourlyBackups` (research R16), and extend `shared/utils/PlanHelper.test.ts` to assert Business has `ScheduledBackups` but not `HourlyBackups` and Enterprise has both
- [X] T006 [P] Add `NotificationEventType.BackupFailed` (`backups.failed`), `BackupScheduleEmpty` (`backups.schedule_empty`) and `BackupDestinationReview` (`backups.destination_review`) with default settings, and the optional `NotificationData` fields per data-model.md `notifications.data.backupScheduleId`, `notifications.data.backupDestinationId` and `notifications.data.backupRunId`, to `shared/types/notifications.ts`
- [X] T007 [P] Add the audit event names `backupDestinations.create|update|delete`, `backupSchedules.create|update|delete|run` and `backupRestores.create` to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts` (research R17, FR-054)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, availability rules and the complete permission matrix. Plan.md "Build order" requires the full matrix (including the split rights of Story 5 and the admin-only rules of Story 6) to exist here so that no intermediate stage ships weaker rules.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (generate in this order; each has a working `down`; indexes are created in the same migration)

- [X] T008 Generate and write the `create-backup-destinations` migration in `server/migrations/` with every column, foreign key and the index of data-model.md `backup_destinations` (`backup_destinations.id`, `.teamId`, `.createdById`, `.name`, `.provider`, `.endpoint`, `.region`, `.bucket`, `.prefix`, `.forcePathStyle`, `.accessKeyId`, `.secretAccessKey`, `.secretUpdatedAt`, `.useServerCredentials`, `.lastCheckedAt`, `.lastCheckResult`)
- [X] T009 Generate and write the `create-backup-schedules` migration in `server/migrations/` with every column, foreign key and the three indexes of data-model.md `backup_schedules` (`backup_schedules.id`, `.teamId`, `.createdById`, `.destinationId`, `.name`, `.scope`, `.folder`, `.frequency`, `.timeOfDay`, `.dayOfWeek`, `.retentionCount`, `.includeAttachments`, `.pausedAt`, `.nextRunAt`, `.lastRunAt`, `.lastSuccessAt`, `.consecutiveFailures`), including unique `("destinationId", "folder")` and `ON DELETE RESTRICT` on `destinationId`
- [X] T010 Generate and write the `create-backup-schedule-collections` migration in `server/migrations/` per data-model.md `backup_schedule_collections` (`backup_schedule_collections.id`, `.scheduleId`, `.collectionId`, `.createdById`) with both indexes
- [X] T011 Generate and write the `create-backup-runs` migration in `server/migrations/` with every column and foreign key of data-model.md `backup_runs` (`backup_runs.id`, `.teamId`, `.type`, `.trigger`, `.scheduleId`, `.destinationId`, `.userId`, `.state`, `.skipReason`, `.errorCode`, `.error`, `.archiveKey`, `.archiveSize`, `.archiveChecksum`, `.collectionIds`, `.scope`, `.mode`, `.collectionId`, `.attachmentId`, `.importId`, `.verification`, `.progress`, `.summary`, `.startedAt`, `.finishedAt`) and all five indexes, including the two partial unique indexes (FR-026, FR-049)
- [X] T012 Generate and write the `add-last-backed-up-at-to-collections` migration in `server/migrations/` per data-model.md `collections.lastBackedUpAt` (nullable, no default, no index), then run `yarn db:migrate` and confirm `down` works for T008 – T012

### Models

- [X] T013 [P] Create `server/models/BackupDestination.ts` (extends `IdModel`) with the columns and validation of data-model.md `backup_destinations.name`, `.provider`, `.endpoint`, `.region`, `.bucket`, `.prefix`, `.forcePathStyle`, `.accessKeyId`, `.secretAccessKey` (`@Encrypted`, `@SkipChangeset`), `.secretUpdatedAt`, `.useServerCredentials`, `.lastCheckedAt`, `.lastCheckResult`, `.teamId`, `.createdById`: prefix normalization, endpoint URL shape (research R6 item 6), the "exactly one credential source" rule, and a hook that sets `secretUpdatedAt` whenever the secret is written; with `server/models/BackupDestination.test.ts` that reloads the row to verify the secret is stored encrypted and the prefix rules reject `..`, `.`, empty segments, control characters and a leading `/`
- [X] T014 [P] Create `server/models/BackupSchedule.ts` (extends `IdModel`) with the columns, associations and validation of data-model.md `backup_schedules.name`, `.scope`, `.folder`, `.frequency`, `.timeOfDay`, `.dayOfWeek`, `.retentionCount`, `.includeAttachments`, `.pausedAt`, `.nextRunAt`, `.lastRunAt`, `.lastSuccessAt`, `.consecutiveFailures`, `.teamId`, `.createdById`, `.destinationId` (conditional requirement of `timeOfDay` and `dayOfWeek` by frequency included), with `server/models/BackupSchedule.test.ts`
- [X] T015 [P] Create `server/models/BackupScheduleCollection.ts` per data-model.md `backup_schedule_collections.scheduleId`, `.collectionId`, `.createdById`, with its associations to `BackupSchedule` and `Collection`
- [X] T016 [P] Create `server/models/BackupRun.ts` (extends `IdModel`) with the columns and associations of data-model.md `backup_runs.type`, `.trigger`, `.scheduleId`, `.destinationId`, `.userId`, `.state`, `.skipReason`, `.errorCode`, `.error`, `.archiveKey`, `.archiveSize`, `.archiveChecksum`, `.collectionIds`, `.scope`, `.mode`, `.collectionId`, `.attachmentId`, `.importId`, `.verification`, `.progress`, `.summary`, `.startedAt`, `.finishedAt`, `.teamId`; add state-transition methods that reload the row under a `LOCK.NO_KEY_UPDATE` row lock and never leave a terminal state (data-model.md `backup_runs` "State"), replace `progress` and `summary` instead of mutating them, and truncate `error` to the bound; with `server/models/BackupRun.test.ts` covering a late failure not overwriting `complete` and both partial unique indexes rejecting a second pending or running row
- [X] T017 Register the four new models in `server/models/index.ts`, add the `lastBackedUpAt` column to `server/models/Collection.ts` per data-model.md `collections.lastBackedUpAt`, and add `TeamFlag.ScheduledBackupsBeta` to `server/models/Team.ts` per data-model.md `teams.flags.scheduledBackupsBeta`
- [X] T018 Add `buildBackupDestination`, `buildBackupSchedule` (with collections) and `buildBackupRun` factories to `server/test/factories.ts`

### Availability and permissions

- [X] T019 [P] Create `server/models/helpers/BackupHelper.ts` with `isAvailable(team)`, `isEnabled(team)` and `isHourlyAvailable(team)` per research R16 (environment switch, cloud plan feature or beta flag, workspace preference; self-hosted gets hourly on every plan), with `server/models/helpers/BackupHelper.test.ts`
- [X] T020 [P] Add the `backup` and `restoreBackup` abilities on `Collection` to `server/policies/collection.ts` exactly as defined in research R15 and contracts/permissions.md "Terms" (never true for viewers, guests, personal or inactive collections), with cases added to `server/policies/collection.test.ts`
- [X] T021 Create `server/utils/BackupAccess.ts` that loads once per request the ids of collections the actor manages (direct and group `admin` memberships; all non-personal collections for admins) and answers `canSetUpBackups`, `managesAll(schedule)` and `managesSome(schedule)` per contracts/permissions.md "Terms" and FR-050, with `server/utils/BackupAccess.test.ts` (depends on T019, T020)
- [X] T022 [P] Create `server/policies/backupDestination.ts` implementing the "Destinations" table of contracts/permissions.md (`read`, `create`, `update`, `delete`, `check`, `checkWithOverrides`, `useServerCredentials`, `readAccessKeyId`; the Adder keeps rights only while they can set up backups, FR-012), register it in `server/policies/index.ts`, with `server/policies/backupDestination.test.ts` (depends on T021)
- [X] T023 [P] Create `server/policies/backupSchedule.ts` implementing both schedule tables of contracts/permissions.md in full: `read`, `update` (name and timing), `updateTarget` (destination, folder, retention count, Include attachments), `updateScope`, `pause`, `resume`, `run`, `addCollection`, `removeCollection`, `delete`; whole-workspace schedules admin-only for every ability; the zero-collection repair rule; register it in `server/policies/index.ts`, with `server/policies/backupSchedule.test.ts` covering every cell of both tables (depends on T021)
- [X] T024 [P] Create `server/policies/backupRun.ts` (`read`: schedule history needs `read` on the schedule; restore runs are visible to admins and the person who started them), register it in `server/policies/index.ts`, with `server/policies/backupRun.test.ts` (depends on T021)
- [X] T025 Add the backup settings abilities to `server/policies/team.ts` (`readBackups` for people who can set up backups, `updateBackupSettings` for admins) and accept `backupsEnabled`, `collectionManagersCanBackup` and `timezone` in the `preferences` object of `server/routes/api/teams/schema.ts`, validating `timezone` per data-model.md `teams.preferences.timezone`; add cases to `server/policies/team.test.ts` and `server/routes/api/teams/teams.test.ts` (non-admin refused, invalid time zone refused)
- [X] T026 Create the `backups.info` route in `server/routes/api/backups/backups.ts`, `schema.ts` and `index.ts` returning the response of contracts/api.md "backups.info" (available to any authenticated member; `serverCredentialsAllowed` true only for admins where the operator enabled it), mount it in `server/routes/api/index.ts`, with `server/routes/api/backups/backups.test.ts`
- [X] T027 Add a shared route guard in `server/routes/api/backups/middleware.ts` that applies the "Availability" and "Access" rules of contracts/api.md (403 when unavailable; 403 for viewers, guests and people who cannot set up backups; attaches the request's `BackupAccess`), for use by every backup route group, with `server/routes/api/backups/middleware.test.ts`

**Checkpoint**: Schema, models, availability and the whole permission matrix exist and are tested. User stories can begin.

---

## Phase 3: User Story 1 - Connect a storage destination (Priority: P1) 🎯 MVP

**Goal**: An admin, or a collection manager when allowed, connects an S3-compatible bucket, checks the connection in four steps and saves it, without the secret ever being readable again and without the server ever calling an address the operator has not allowed.

**Independent Test**: quickstart.md Scenario 1. Add a destination against a test bucket, run Check connection, see four passing steps, save, and confirm it appears for other people who can set up backups without its secret.

### Storage client

- [X] T028 [US1] Export `buildAgent` from `server/utils/fetch.ts` with JSDoc and no behavior change (research R6 item 3); `server/utils/fetch.test.ts` must pass unchanged
- [X] T029 [P] [US1] Create the in-process S3 stand-in used by storage tests in `server/test/BackupStorageServer.ts`: a local HTTP server implementing put, get (with `Range`), head, list, delete and multipart upload calls, with switches to answer a redirect, an oversized HTML error body and an access-denied error, and a request log (plan.md, Testing; no mocking library is added)
- [X] T030 [P] [US1] Create `shared/utils/BackupProviderHelper.ts` with the endpoint template and addressing style preset for each `BackupProvider` (FR-002), with `shared/utils/BackupProviderHelper.test.ts`
- [X] T031 [US1] Create `server/storage/backups/BackupStorageClient.ts`, the only code that builds an S3 client for a destination, implementing research R6 items 1 – 5 (dynamic SDK imports, explicit credentials, server credentials only under all three conditions of FR-008, filtering agents on every socket, no redirects, `http` only to allowlisted addresses with a pre-request check) and the bounded error-text middleware of R6 "Error text" (at most 8 KB read while consuming, control characters stripped, `StorageError` shape); expose `putObject`, `getObject`, `listObjects`, `deleteObject` (depends on T028)
- [X] T032 [US1] Write `server/storage/backups/BackupStorageClient.test.ts` against T029 covering: direct private IP refused with no request sent, a DNS name resolving to a private address refused, `169.254.169.254` refused, an allowlisted address accepted, `http` refused unless allowlisted, a redirect response not followed, proxy mode, an oversized HTML error body truncated to 8 KB without buffering the whole body, the secret absent from every thrown error and log line (plan.md "Risks" row 1; research "Open risks")
- [X] T033 [US1] Add `checkConnection()` to `server/storage/backups/BackupStorageClient.ts` per research R7: write, list, read, delete on `{prefix}/.outline-check-{uuid}`, 20 second limit per step, later steps `not_run` after a failure, delete always attempted, result shaped as `BackupCheckResult` per data-model.md `backup_destinations.lastCheckResult`; extend `BackupStorageClient.test.ts` (four passes, rejected credentials, timeout, no check object left behind)

### API

- [X] T034 [P] [US1] Create `server/presenters/backupDestination.ts` per data-model.md `backup_destinations` "Presented fields" and contracts/api.md `BackupDestination` (never `secretAccessKey`; `hasSecret`; `accessKeyId` in full only when the viewer has `readAccessKeyId`, otherwise the last four characters; `scheduleCount`), export it from `server/presenters/index.ts`, with `server/presenters/backupDestination.test.ts`
- [X] T035 [US1] Create `server/routes/api/backupDestinations/schema.ts` with zod schemas for `list`, `info`, `create`, `update`, `delete` and `check` (three request forms) per contracts/api.md "Destinations", using `BackupValidation` for data-model.md `backup_destinations.name`, `.endpoint`, `.region`, `.bucket`, `.prefix`, `.accessKeyId` and `BackupProvider` for `backup_destinations.provider`
- [X] T036 [US1] Implement `backupDestinations.list`, `.info`, `.create`, `.update` and `.delete` in `server/routes/api/backupDestinations/backupDestinations.ts` with `index.ts`, mounted in `server/routes/api/index.ts`: guard from T027, policies from T022, `createWithCtx` / `updateWithCtx` / `destroyWithCtx` for audit, endpoint address check on save (400 when not allowed, FR-003), the secret re-entry rule of FR-011 with the message in contracts/api.md, the server-credentials rule of FR-008, and delete refused while schedules use it with `{ scheduleCount, schedules }` limited to schedules the caller may read (Story 1, scenario 8)
- [X] T037 [US1] Implement `backupDestinations.check` in `server/routes/api/backupDestinations/backupDestinations.ts`: saved id, saved id with overrides (requires `checkWithOverrides`; overrides touching endpoint, bucket, addressing style or access key id require the secret, research R7), or unsaved settings; `rateLimiter(RateLimiterStrategy.TenPerMinute)` per person plus a 30 per minute limiter keyed on team id built on `Redis.ephemeralClient`; result saved on the destination only when an id is given without overrides; always 200 when the check ran
- [X] T038 [US1] Write `server/routes/api/backupDestinations/backupDestinations.test.ts` covering every acceptance scenario of Story 1 and required tests 10 and 11 of contracts/permissions.md: secret in no response or audit event, four-character key id for non-editors, empty secret kept on name or prefix change, refused on endpoint, bucket, addressing style or key id change through update and through check, private address refused with no request sent, delete refused with visible schedule names or a count, viewer, guest and non-manager refused, rate limits, another workspace's id answers 404; each refusal also asserts stored state is unchanged

### Client

- [X] T039 [P] [US1] Create `app/models/BackupDestination.ts` and `app/stores/BackupDestinationsStore.ts` (extends the base `Store`; `check` action; fetch de-duplication with `CoalescedFetch`), and register the store in `app/stores/RootStore.ts`
- [X] T040 [P] [US1] Create `app/scenes/Settings/components/BackupCheckResult.tsx` showing the four steps with pass, fail or not run, and the storage error status and reason rendered as plain text only (FR-006), with accessible status semantics
- [X] T041 [US1] Create `app/scenes/Settings/components/BackupDestinationForm.tsx`: provider select pre-filling endpoint and addressing style from `BackupProviderHelper` while leaving both editable, bucket, region, prefix, access key id, write-only secret field showing "secret is set" and when it last changed, unencrypted-endpoint warning (FR-004), server-credentials switch only when `backups.info` allows it, lifecycle-rule help text (research R10), Check connection using T040, and the re-enter-secret message from the API (depends on T039, T040)
- [X] T042 [P] [US1] Create `app/scenes/Settings/components/BackupDestinationListItem.tsx` (name, provider, bucket, prefix, last check result, edit and delete only when the policy allows; delete refusal lists the schedules returned by the API) as a memoized row with stable props
- [X] T043 [US1] Create `app/scenes/Settings/Backups.tsx` with a Destinations section (list, add, edit, delete) using T041 and T042, and add a Backups entry to `app/hooks/useSettingsConfig.ts` shown only when `backups.info` reports `available` and `canSetUp` (Story 1, scenario 9)

**Checkpoint**: quickstart.md Scenario 1 passes end to end. Destinations are usable and testable on their own behind `BACKUPS_ENABLED`.

---

## Phase 4: User Story 2 - Schedule automatic backups of collections (Priority: P1)

**Goal**: A schedule for selected collections writes one signed archive per run into its own folder in the destination, hourly, daily or weekly, with retention, run history, failure notifications and "Last backed up" on the collection.

**Independent Test**: quickstart.md Scenario 2. Create a daily schedule for two collections, use Run now, and confirm one archive with exactly those collections, a run history entry, and "Last backed up" on the Overview.

### Scheduling and archive building

- [X] T044 [P] [US2] Create `shared/utils/BackupScheduleHelper.ts` with next-run calculation for hourly (per-schedule minute derived from the schedule id), daily and weekly in an IANA time zone using `Intl.DateTimeFormat` only, the daylight-saving rules of research R9 (exactly one run per local day), first-slot-after-now for catch-up (research R8), the folder slug from a name per data-model.md `backup_schedules.folder`, and the archive object key and name per contracts/archive-format.md; with `shared/utils/BackupScheduleHelper.test.ts` covering spring-forward gaps, fall-back repeats, week boundaries, UTC, and catch-up after long downtime
- [X] T045 [P] [US2] Extract archive building from `server/queues/tasks/ExportJSONTask.ts` into `server/models/helpers/JSONExportHelper.ts` (collections and options in, entries added to a `yazl` `ZipFile`, no `FileOperation` or `User` required, attachments streamed with `AttachmentHelper.addToArchive` and an abort signal, option to write `exportVersion: 2` with null author emails per research R2, R3) and make `ExportJSONTask` delegate to it; `server/queues/tasks/ExportJSONTask.test.ts` must pass without edits to its assertions; add `server/models/helpers/JSONExportHelper.test.ts`
- [X] T046 [P] [US2] Create the write side of `server/utils/BackupArchiveHelper.ts`: per-workspace key and `keyId` derivation with HKDF from `SECRET_KEY` (research R4), `buildManifest` (fields and ordering per contracts/archive-format.md "manifest.json") and `signManifest` over the exact manifest bytes; with `server/utils/BackupArchiveHelper.test.ts` asserting a different team id yields a different key and that the key never appears in outputs
- [X] T047 [US2] Add `uploadArchive` (multipart `Upload` through a pass-through that counts bytes and computes the whole-archive SHA-256, part size per research R10, abort on any error or when the cap is passed, content type `application/zip`, never overwrite an existing key), `listArchives(folder)` and `deleteObjects` to `server/storage/backups/BackupStorageClient.ts`; extend `BackupStorageClient.test.ts` to assert no object exists at the key after an abort
- [X] T048 [US2] Add scheduling methods to `server/models/BackupSchedule.ts`: `computeNextRunAt(team)` using T044 and the workspace time zone, `arm()` that queues the delayed `BackupScheduleRunTask` with job id `backup-schedule:{id}:{nextRunAt}` from `afterCommit` with non-fatal scheduling, `claim()` as the single conditional `UPDATE` of research R8 item 3, folder defaulting, and the application check that no other schedule in the workspace resolves to the same endpoint host, bucket, prefix and folder (data-model.md `backup_schedules.folder`, `backup_schedules.nextRunAt`; FR-025); extend `server/models/BackupSchedule.test.ts` with two concurrent claims yielding one winner
- [X] T049 [US2] Create `server/queues/tasks/BackupScheduleRunTask.ts` following plan.md "Flows" and contracts/archive-format.md "Writer rules": claim; stop without writing when the feature is unavailable or disabled; record `skipped` with `paused` or `no_collections` per data-model.md `backup_runs.skipReason`; insert the run (a unique violation means a run is in progress); resolve the schedule's collections at run time with the default paranoid scope and `ownerId IS NULL`; build with T045, hash entries, add `manifest.json` then `manifest.sig` last with T046, upload with T047 under the `BACKUPS_MAX_ARCHIVE_SIZE` cap; on success record data-model.md `backup_runs.archiveKey`, `.archiveSize`, `.archiveChecksum`, `.collectionIds`, `.scope`, set `lastRunAt`, `lastSuccessAt`, reset `consecutiveFailures`, set `collections.lastBackedUpAt`, then apply retention; on failure abort, store the bounded error and `errorCode`, increment `consecutiveFailures`; always re-arm the next job
- [X] T050 [US2] Implement retention in `server/queues/tasks/BackupScheduleRunTask.ts` per research R11 and FR-028: only after a successful run, list `{prefix}/{folder}/`, keep only keys directly in the folder that match the archive name pattern, delete all but the newest `retentionCount` oldest first; a retention failure is logged and does not fail the run
- [X] T051 [US2] Write `server/queues/tasks/BackupScheduleRunTask.test.ts` against T029 covering Story 2 scenarios 2, 3, 5, 6 and 9 and the related edge cases: pages added after creation are included, creator suspended still runs, exactly one object per run, paused records skipped and writes nothing, size cap leaves no object, storage failure leaves earlier archives and skips retention, retention ignores stray files and other folders, deleted and personal collections dropped, no personal collection ever read, manifest lists every file
- [X] T052 [P] [US2] Create `server/queues/tasks/BackupSchedulesSweepTask.ts` as an hourly `CronTask` that re-arms every schedule from `nextRunAt` (research R8 item 4), and run it once at worker start from `server/services/worker.ts`; with `server/queues/tasks/BackupSchedulesSweepTask.test.ts` asserting one catch-up run, not one per missed slot
- [X] T053 [P] [US2] Create `server/queues/tasks/ErrorTimedOutBackupRunsTask.ts` (hourly `CronTask`, fails runs with no progress for 6 hours, mirrors `ErrorTimedOutFileOperationsTask`) and `server/queues/tasks/CleanupOldBackupRunsTask.ts` (daily `CronTask`, deletes run rows older than 90 days, FR-029), each with a collocated test

### Notifications

- [X] T054 [US2] Add `recordFailure(schedule)` and recipient resolution to `server/models/helpers/BackupHelper.ts` per research R17 and FR-030: notify when `consecutiveFailures` becomes exactly 3, once per streak, to workspace admins and to the creator only if active and still able to read the schedule; skipped runs neither increment nor reset; create `Notification` rows with data-model.md `notifications.data.backupScheduleId` and `notifications.data.backupRunId`; call it from `BackupScheduleRunTask`; extend `BackupHelper.test.ts`
- [X] T055 [P] [US2] Create `server/emails/templates/BackupFailedEmail.tsx` and `server/emails/templates/BackupNeedsReviewEmail.tsx` (variants `schedule_empty` and `destination_review`), each reloading the recipient and checking the subscription in `beforeSend`, including storage error text as plain text within the 8 KB bound and never a secret; add cases to `server/emails/templates/NotificationEmails.test.ts` asserting the mailer is not called for an unsubscribed recipient
- [X] T056 [US2] Route the three backup notification types to their templates in `server/queues/processors/EmailsProcessor.ts`, and render them in the app in `app/models/Notification.ts`, `app/components/Notifications/NotificationListItem.tsx` and the preference list in `app/scenes/Settings/Notifications.tsx`
- [X] T057 [US2] Create `server/queues/tasks/BackupDestinationReviewTask.ts` (FR-014: notify admins with `backups.destination_review` and data-model.md `notifications.data.backupDestinationId` when the given person added a destination that schedules still use and can no longer set up backups) and schedule it from `server/queues/processors/UserSuspendedProcessor.ts`, `server/queues/processors/UserDeletedProcessor.ts`, `server/queues/processors/UserDemotedProcessor.ts` and, for collection membership removal (research R17), from a new `server/queues/processors/BackupDestinationReviewProcessor.ts` listening to `collections.remove_user` and `collections.remove_group`; with `server/queues/tasks/BackupDestinationReviewTask.test.ts`

### API

- [X] T058 [P] [US2] Create `server/presenters/backupSchedule.ts` per contracts/api.md `BackupSchedule` (`collectionIds` limited to collections the viewer can read, `otherCollectionCount` for the rest per FR-023, `destination` as `{ id, name, bucket }`, `hourlyMinute`, `timezone`) and `server/presenters/backupRun.ts` per contracts/api.md `BackupRun` (never `archiveChecksum` or `collectionIds`), export both from `server/presenters/index.ts`, with collocated tests
- [X] T059 [US2] Create `server/routes/api/backupSchedules/schema.ts` with zod schemas for `list`, `info`, `create`, `update`, `pause`, `resume`, `run` and `delete` per contracts/api.md "Schedules", using `BackupValidation` for data-model.md `backup_schedules.name`, `.folder`, `.timeOfDay`, `.dayOfWeek`, `.retentionCount` and the enums for `backup_schedules.scope` and `backup_schedules.frequency`; task-specific narrowing: `scope` accepts only `collections` until T096 enables `workspace`
- [X] T060 [US2] Implement `backupSchedules.list`, `.info`, `.create`, `.update`, `.pause`, `.resume`, `.run` and `.delete` in `server/routes/api/backupSchedules/backupSchedules.ts` with `index.ts`, mounted in `server/routes/api/index.ts`: guard from T027; policies from T023 with `update` versus `updateTarget` chosen by the fields present and the whole request refused with "An admin or a manager of all its collections is needed." when a restricted field is touched without the right; create requires `backup` on every collection and enforces data-model.md `backup_schedule_collections.collectionId` validation (same workspace, active, not personal); hourly only when `BackupHelper.isHourlyAvailable`; 400 when the folder is taken; multi-table writes in one transaction; `*WithCtx` for audit; `run` inserts a manual run and returns `{ data, started }` with `started: false` and the existing run on a unique violation, refused when backups are disabled (FR-026); every write recomputes `nextRunAt` and re-arms
- [X] T061 [US2] Create `server/routes/api/backupRuns/backupRuns.ts`, `schema.ts` and `index.ts` implementing `backupRuns.list` and `backupRuns.info` per contracts/api.md "Runs" with the policy from T024, mounted in `server/routes/api/index.ts`, with `server/routes/api/backupRuns/backupRuns.test.ts`
- [X] T062 [US2] Write `server/routes/api/backupSchedules/backupSchedules.test.ts` covering Story 2 scenarios 1, 4 and 7: a manager can select only collections they manage, an admin any non-personal collection, personal collections refused, Run now twice starts one run, duplicate folder on a destination refused, unsafe folder values refused, hourly refused when unavailable, audit events recorded, another workspace's ids answer 404
- [X] T063 [US2] Recompute `nextRunAt` and re-arm every schedule of the workspace when `preferences.timezone` changes, from `server/routes/api/teams/teams.ts` after commit with non-fatal scheduling (research R9), with a case in `server/routes/api/teams/teams.test.ts`

### "Last backed up" and live updates

- [X] T064 [P] [US2] Return `lastBackedUpAt` from `server/presenters/collection.ts` and add `lastBackedUpAt` to `app/models/Collection.ts` (FR-032; time only), updating the snapshots in `server/routes/api/collections/__snapshots__/` if they change
- [X] T065 [US2] Emit from `server/queues/processors/WebsocketsProcessor.ts` the three events of contracts/api.md "Websocket events" to exactly the rooms listed there (`backupRuns.update`, `backupSchedules.update` with `{ id }` only, and the collection's `{ id, lastBackedUpAt }` update triggered by the non-persisted internal `collections.backup` event of research R18), and have `BackupScheduleRunTask` raise them; add cases to `server/queues/processors/WebsocketsProcessor.test.ts` asserting no payload reaches a room that may not read it
- [X] T066 [US2] Handle the three events in `app/components/WebsocketProvider.tsx` (update the run in its store, refetch the schedule by id so per-viewer redaction is applied by the API, set `lastBackedUpAt` on the collection) and show "Last backed up" with a relative time in `app/scenes/Collection/components/Overview.tsx` or `CollectionMeta.tsx`, whichever renders the collection's metadata line, with no schedule, destination or archive detail (Story 2, scenario 8)

### Client

- [X] T067 [P] [US2] Create `app/models/BackupSchedule.ts`, `app/models/BackupRun.ts`, `app/stores/BackupSchedulesStore.ts` (`pause`, `resume`, `run` actions) and `app/stores/BackupRunsStore.ts`, registered in `app/stores/RootStore.ts`, using `CoalescedFetch` or `KeyedCoalescedFetch` for fetch de-duplication
- [X] T068 [US2] Create `app/scenes/Settings/components/BackupScheduleForm.tsx`: name, collection picker limited to collections the person manages, destination picker, optional folder with the note that changing it leaves earlier archives outside retention (research R11), frequency with time and weekday in the workspace time zone and the fixed minute for hourly, retention count, Include attachments (on by default)
- [X] T069 [P] [US2] Create `app/scenes/Settings/components/BackupRunHistory.tsx` (start time, duration, archive path, size, outcome with the failure or skip reason as plain text; paginated; live through the store) and `app/scenes/Settings/components/BackupScheduleListItem.tsx` (name, next run, last result, paused state, Run now with the "already in progress" message, pause, resume, edit, delete, each shown only when the policy allows), as memoized rows with stable props
- [X] T070 [US2] Add the Schedules section to `app/scenes/Settings/Backups.tsx` using T068 and T069

**Checkpoint**: quickstart.md Scenario 2 passes. Stories 1 and 2 together deliver automatic off-site backups.

---

## Phase 5: User Story 3 - Restore in place after content is lost (Priority: P1)

**Goal**: A collection manager picks an archive from a destination and restores it in place: deleted pages return at their original URLs, edited pages get a new revision, new pages are untouched, a changed archive is refused, and nothing is done that the person could not do by hand.

**Independent Test**: quickstart.md Scenarios 5, 6 (destination rows) and 7. Back up a collection, delete, edit and create pages, restore in place, and verify the results listed in the story.

### Reading and verifying archives

- [X] T071 [P] [US3] Add a streaming SHA-256 digest for entries and duplicate-entry-name detection to `server/utils/ZipHelper.ts` without changing existing callers (research "Open risks"), keeping the entry-count and aggregate read-byte limits enforced while consuming; extend `server/utils/ZipHelper.test.ts`
- [X] T072 [P] [US3] Create `server/storage/backups/S3RandomAccessReader.ts` (a `yauzl` random access reader over HTTP range requests through `BackupStorageClient`, research R12) and add `downloadArchive` with a byte cap enforced while downloading and `headObject` to `server/storage/backups/BackupStorageClient.ts`; with `server/storage/backups/S3RandomAccessReader.test.ts` against T029
- [X] T073 [US3] Add the read side to `server/utils/BackupArchiveHelper.ts`: bounded manifest parsing with zod, `verify` and `classify` implementing contracts/archive-format.md "Reader rules" steps 1 – 4 and the table in research R5 (result per data-model.md `backup_runs.verification`; "known" archives without a valid manifest are `tampered`; whole-archive checksum and size compared with data-model.md `backup_runs.archiveChecksum` and `backup_runs.archiveSize` when a run record exists; constant-time comparison with `safeEqual`), and `entitledCollectionIds` from the verified manifest or the run record (depends on T071)
- [X] T074 [US3] Add the test vectors of contracts/archive-format.md "Test vectors" as `backup-*.zip` files in `server/test/fixtures/` (or build them in test setup where a signature for the test workspace is needed) and extend `server/utils/BackupArchiveHelper.test.ts` so each vector yields the classification the contract states, including removed manifest on a known archive, another workspace's signature, a duplicated entry name and an archive over the entry limit

### Restore in place

- [X] T075 [US3] Create `server/commands/backupDocumentRestorer.ts` implementing the per-page algorithm of research R14: minimal-column unscoped lookup with no content loaded, the decision table with its per-row authorization, one generic skip reason `id_unavailable`, original `urlId` when free and otherwise a new one noted in the summary, content replaced with `withTrailingNode` and `DocumentHelper.applyToState` under a `LOCK.NO_KEY_UPDATE` row lock with `lock.of` set to the document and held through the save, a revision attributed to the person restoring, normal document events with request context, one transaction per page
- [X] T076 [US3] Write `server/commands/backupDocumentRestorer.test.ts` covering Story 3 scenarios 1 – 5 and required test 6 of contracts/permissions.md: update in target, restore from trash, create with original id and URL, URL taken, archived page, page in another collection moved only with `move` and `createDocument`, page in another workspace not read, changed or moved and no revision added; reload and decode persisted collaborative state to verify the replacement and trailing paragraph, including concurrent first-editor initialization
- [X] T077 [US3] Create `server/queues/tasks/BackupRestoreInPlaceTask.ts`: apply one archived collection to the target, parents before children following the archived `documentStructure`, leaving pages not in the archive untouched; attachments per FR-045 and research R14 (reuse only with same team, attached to a page currently in the target, readable by the person; otherwise upload through `attachmentCreator` and rewrite references); author attribution per contracts/archive-format.md "Reader rules" step 5; progress and summary written per data-model.md `backup_runs.progress` and `backup_runs.summary`; partial failure ends `failed` with what was and was not done and is safe to run again; never applies permissions, memberships, sharing or ownership (FR-046)
- [X] T078 [US3] Write `server/queues/tasks/BackupRestoreInPlaceTask.test.ts` covering Story 3 scenarios 4, 6 and 9, required test 7 of contracts/permissions.md (an inaccessible attachment id grants no access), rerun after partial failure, and SC-007 (stars, pins and inbound links to restored pages still resolve)
- [X] T079 [US3] Create `server/queues/tasks/BackupRestoreTask.ts` per plan.md "Flows" for the destination source and `in_place` mode: download with the cap, walk with `ZipHelper` limits, classify with T073, then apply the background checks table of contracts/api.md "backupRestores.create" (`archive_changed`, `confirmation_required`, `not_permitted`, `archive_too_large`, `collection_required`, `storage_error`) with entitlement recomputed here, record data-model.md `backup_runs.verification`, and only then dispatch to T077; nothing in the workspace is written before verification completes; with `server/queues/tasks/BackupRestoreTask.test.ts` asserting each `errorCode` and that workspace state is unchanged

### API

- [X] T080 [US3] Create `server/routes/api/backupArchives/backupArchives.ts`, `schema.ts` and `index.ts` implementing `backupArchives.list` (keys under the normalized prefix matching the archive name pattern, joined to runs by destination and key, newest first, filtered per FR-039 and research R12, whole-workspace archives admin-only) and `backupArchives.inspect` for `{ destinationId, key }` (zip directory and manifest entries only through T072, same entitlement as restoring), mounted in `server/routes/api/index.ts`
- [X] T081 [US3] Create `server/routes/api/backupRestores/backupRestores.ts`, `schema.ts` and `index.ts` implementing `backupRestores.create` for `source: { destinationId, key }` and `mode: "in_place"` with the four synchronous checks of contracts/api.md (key inside the prefix and matching the pattern, `restoreBackup` on the target, run-record entitlement, one in-place restore per collection via data-model.md `backup_runs.collectionId` partial unique index answering 400), a rate limiter, refusal when backups are disabled, an audited `backupRestores.create` event, and scheduling of T079 from `afterCommit`; mounted in `server/routes/api/index.ts`
- [X] T082 [US3] Write `server/routes/api/backupArchives/backupArchives.test.ts` and `server/routes/api/backupRestores/backupRestores.test.ts` covering Story 3 scenarios 7, 8 and 10 and the edge cases "Archive named directly" and "Concurrent restores": key outside the prefix refused, non-archive key refused, non-manager of the target refused, second in-place restore refused, a manager sees no archive containing a collection they do not manage; each refusal asserts stored state is unchanged

### Client

- [X] T083 [US3] Create `app/components/BackupRestoreDialog.tsx` with the destination source and Restore in place: destination picker, archive browser newest first with schedule name, size and time, choice of archived collection when the archive has several (from `inspect`), target collection defaulting to the archive's own collection, live progress counts from `BackupRunsStore`, and a completion summary (updated, restored, created, moved, skipped with reasons, changed URLs) with a link to the collection; "This archive was changed after it was created" shown on `archive_changed`; with `listArchives`, `inspectArchive` and `restore` actions added to `app/stores/BackupDestinationsStore.ts` and `app/stores/BackupRunsStore.ts`
- [X] T084 [US3] Add a "Restore from backup" action to `app/actions/definitions/collections.tsx` (visible with the `restoreBackup` policy on the collection and when backups are available) and to `app/menus/CollectionMenu.tsx`, opening T083 with the collection as the target; expose `restoreBackup` and `backup` in the collection policies returned to the client

**Checkpoint**: quickstart.md Scenarios 5 and 7 pass, and Scenario 6 passes for archives in a destination. All P1 stories are complete.

---

## Phase 6: User Story 4 - Browse archives and restore as a new collection (Priority: P2)

**Goal**: A restore can create a new collection with new page ids, and an archive can be uploaded, including a plain JSON export, which is labelled "Created outside Scheduled Backups" and restored only after confirmation with everything attributed to the person restoring.

**Independent Test**: quickstart.md Scenario 8 and the upload part of Scenario 6. Restore an archive as a new collection and confirm new page ids, the original untouched, and the run recorded.

- [X] T085 [P] [US4] Add `AttachmentPreset.BackupRestore` to `shared/types/attachments.ts` with the size limit of `WorkspaceImport`, and accept it in `server/routes/api/attachments/attachments.ts` and its `schema.ts`, authorized for people who may start some restore (research R19); add cases to `server/routes/api/attachments/attachments.test.ts`
- [X] T086 [P] [US4] Add optional `trustAuthors` and `backupRunId` to the `ImportScratch` type and make `server/queues/tasks/JSONAPIImportTask.ts` omit author fields when `trustAuthors` is false, treating a missing value as true, per data-model.md `imports.scratch.trustAuthors` and `imports.scratch.backupRunId`; `server/queues/tasks/JSONAPIImportTask.test.ts` must pass without edits to existing assertions, plus new cases for false and for absent
- [X] T087 [US4] Change `server/queues/processors/ImportsProcessor.ts` so an import carrying `scratch.backupRunId` creates its collection private with the person restoring as the only admin regardless of the archive's permission, applies no membership or sharing data, and mirrors progress and completion onto the run per data-model.md `backup_runs.progress`, `backup_runs.collectionId` and `backup_runs.importId` (research R13); extend `server/queues/processors/JSONImportsProcessor.test.ts`; existing imports behave as before
- [X] T088 [US4] Extend `server/queues/tasks/BackupRestoreTask.ts` with the upload source (attachment read per data-model.md `backup_runs.attachmentId`; always `external` unless verified) and `new_collection` mode: after verification store the verified file as an expiring attachment and create the `Import` (`service = json`, `trustAuthors` false for `external`) through the JSON pipeline; extend `BackupRestoreTask.test.ts` (new page ids, no existing page, attachment or collection changed, all pages attributed to the person restoring for an unverified archive)
- [X] T089 [US4] Extend `server/routes/api/backupRestores/backupRestores.ts` and `schema.ts` with `source: { attachmentId }` (unexpired `BackupRestore` upload by the caller in this workspace, FR-040), `mode: "new_collection"` per data-model.md `backup_runs.mode` (admin or `createCollection` on the team, FR-042) and `confirmUnverified`; extend `backupArchives.inspect` in `server/routes/api/backupArchives/backupArchives.ts` to accept `{ attachmentId }` under the same rule
- [X] T090 [US4] Extend `server/routes/api/backupRestores/backupRestores.test.ts` and `server/routes/api/backupArchives/backupArchives.test.ts` with Story 4 scenarios 1 – 5 and required test 5 of contracts/permissions.md: another person's upload refused, an attachment with a different preset refused, a manager cannot restore another team's archive in either mode by naming its key, an `external` archive from a destination is admin-only, restore without `confirmUnverified` ends `confirmation_required`, a version 1 JSON export restores as `external`
- [X] T091 [US4] Extend `app/components/BackupRestoreDialog.tsx` with the upload source (uploading with the `backupRestore` preset), the mode choice between Restore as new collection and Restore in place, the "Created outside Scheduled Backups" label with the statement that its contents cannot be verified and an explicit confirmation step, and a link to the new collection on completion; open the dialog from `app/scenes/Settings/Backups.tsx` as well as from the collection menu

**Checkpoint**: quickstart.md Scenarios 6 and 8 pass in full.

---

## Phase 7: User Story 5 - Teams maintain shared schedules together (Priority: P2)

**Goal**: Several managers look after one schedule. Each can see it, run it, pause it, retime it, and add or remove collections they manage; changes that could redirect or destroy other people's backups need an admin or a manager of every collection. Managers can see and leave every schedule that includes their collection.

**Independent Test**: quickstart.md Scenario 3, with two managers who each manage a different collection in one schedule.

- [X] T092 [US5] Implement `backupSchedules.add_collection` and `backupSchedules.remove_collection` in `server/routes/api/backupSchedules/backupSchedules.ts` and `schema.ts` per contracts/api.md (policies `addCollection` and `removeCollection` from T023; validation of data-model.md `backup_schedule_collections.collectionId` and `backup_schedule_collections.createdById`; audited; a schedule may reach zero collections and never changes scope), and make `backupSchedules.list` with `collectionId` require `backup` on that collection, return every schedule that includes it, and show whole-workspace schedules to admins only (FR-024)
- [X] T093 [US5] Extend `server/routes/api/backupSchedules/backupSchedules.test.ts` with Story 5 scenarios 1 – 6 and required tests 1 and 2 of contracts/permissions.md: a manager of one collection can retime, pause, resume, run and add a collection they manage; cannot change destination, folder, retention count or Include attachments, remove another manager's collection, delete the schedule, or add a collection they can only view; can remove their own collection; does not receive the name or id of a collection they cannot read, only `otherCollectionCount`; each refusal asserts the explanation text and that the stored schedule is unchanged
- [X] T094 [P] [US5] Create `app/components/CollectionBackupsDialog.tsx` listing every schedule that includes the collection with the destination's name and bucket and a "Remove from schedule" control (FR-024), and add a "Backups" action to `app/actions/definitions/collections.tsx` and `app/menus/CollectionMenu.tsx` visible with the `backup` policy on the collection
- [X] T095 [US5] Update `app/scenes/Settings/components/BackupScheduleForm.tsx` and `BackupScheduleListItem.tsx` for shared schedules: restricted fields (destination, folder, retention count, Include attachments) and delete are disabled with the explanation when the schedule's policy lacks `updateTarget` or `delete`, collections the person does not manage cannot be removed, and collections they cannot read appear only as a count ("1 other collection")

**Checkpoint**: quickstart.md Scenario 3 passes.

---

## Phase 8: User Story 6 - Back up the whole workspace (Priority: P2)

**Goal**: An admin explicitly chooses "Whole workspace" and every non-personal collection that exists at run time is backed up. Nobody else can see or touch such a schedule or its archives, and an emptied collection schedule never turns into one.

**Independent Test**: quickstart.md Scenario 4.

- [X] T096 [US6] Enable `scope: "workspace"` in `server/routes/api/backupSchedules/schema.ts` and `backupSchedules.ts` per data-model.md `backup_schedules.scope` and contracts/api.md: on create it forbids `collectionIds` and requires admin; on update a scope change requires the `updateScope` policy; changing to `collections` requires at least one collection in the same request or already present
- [X] T097 [US6] Extend `server/queues/tasks/BackupScheduleRunTask.ts` to resolve a `workspace` schedule to every active collection with `ownerId IS NULL` at run time, including private collections (FR-017), record data-model.md `backup_runs.scope` from the schedule at run time, and for a `collections` schedule with none left send `backups.schedule_empty` to admins once until collections are added (contracts/api.md "Notifications"), using `BackupNeedsReviewEmail`
- [X] T098 [US6] Extend `server/queues/tasks/BackupScheduleRunTask.test.ts` and `server/routes/api/backupSchedules/backupSchedules.test.ts` with Story 6 scenarios 1 – 3 and required tests 3 and 4 of contracts/permissions.md: the archive contains every non-personal collection and no personal one; a non-admin cannot create, read, change, pause, run or delete a whole-workspace schedule, change a schedule's scope, list its runs, see its archives or restore one; removing or deleting the last collection writes nothing, records `skipped` with `no_collections`, notifies admins once and leaves the scope as `collections`
- [X] T099 [US6] Add the explicit scope choice ("Selected collections" or "Whole workspace") to `app/scenes/Settings/components/BackupScheduleForm.tsx`, offered only to admins, and show the scope in `BackupScheduleListItem.tsx`; an empty collection selection is a validation error, never whole workspace (FR-016)

**Checkpoint**: quickstart.md Scenario 4 passes.

---

## Phase 9: User Story 7 - Admins control the feature for the workspace (Priority: P3)

**Goal**: Admins switch scheduled backups on or off and decide whether collection managers can set up backups; operators can disable the feature for the instance; hourly schedules follow the plan on cloud.

**Independent Test**: quickstart.md Scenario 9. Toggle "Collection managers can set up backups" off and confirm managers lose access while schedules keep running and stay visible to admins.

- [X] T100 [P] [US7] Create `app/scenes/Settings/components/BackupSettings.tsx` with the "Enable scheduled backups" and "Collection managers can set up backups" switches and the workspace time zone select (pre-filled from the admin's browser when unset), saved through the existing `team.update` preferences, shown to admins only, and add it to `app/scenes/Settings/Backups.tsx`
- [X] T101 [US7] Make the client follow availability: hide the Backups settings entry in `app/hooks/useSettingsConfig.ts` and the collection menu actions in `app/actions/definitions/collections.tsx` when `backups.info` reports unavailable or `canSetUp` false, refetch `backups.info` when the team preferences change, and show the hourly frequency as unavailable with an explanation in `app/scenes/Settings/components/BackupScheduleForm.tsx` when `hourlyAvailable` is false (Story 7, scenario 5)
- [X] T102 [US7] When "Enable scheduled backups" is turned back on, trigger `BackupSchedulesSweepTask` for the workspace from `server/routes/api/teams/teams.ts` after commit with non-fatal scheduling so each overdue schedule runs once (research R16), and confirm in `server/queues/tasks/BackupScheduleRunTask.ts` that a due schedule while the feature is off writes no archive, deletes nothing and leaves destinations, schedules and run history intact (FR-051)
- [X] T103 [US7] Add governance tests to `server/routes/api/backups/backups.test.ts`, `server/routes/api/teams/teams.test.ts` and `server/queues/tasks/BackupScheduleRunTask.test.ts` for Story 7 scenarios 1 – 5 and required test 8 of contracts/permissions.md: with the manager setting off, managers are refused on every backup endpoint while their schedules keep running and stay visible to admins; with backups off no run starts, `run` and `backupRestores.create` are refused, admins can still read and edit, and re-enabling gives one catch-up run; with `BACKUPS_ENABLED=false` every endpoint except `backups.info` answers 403 and no run starts; hourly is refused on a cloud plan without `HourlyBackups` and allowed when self-hosted

**Checkpoint**: quickstart.md Scenario 9 passes. All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Requirements and checks that span several stories.

- [X] T104 [P] Add metrics per research R17 and FR-055 with `server/logging/Metrics.ts`: `backup.run` tagged by outcome, run duration and archive size in `server/queues/tasks/BackupScheduleRunTask.ts`, restore duration in `server/queues/tasks/BackupRestoreTask.ts`, and `backup.check_failed` tagged by provider in `server/routes/api/backupDestinations/backupDestinations.ts`
- [X] T105 [P] Add required test 9 of contracts/permissions.md to `server/routes/api/backups/middleware.test.ts`: a viewer and a guest who hold a collection `admin` membership are refused on every backup endpoint (iterate over all route names in the five route groups)
- [X] T106 [P] Add required test 12 of contracts/permissions.md: rerun a representative refusal and a representative success from each of cases 1 – 11 with an API key and with an OAuth token in `server/routes/api/backupDestinations/backupDestinations.test.ts`, `server/routes/api/backupSchedules/backupSchedules.test.ts` and `server/routes/api/backupRestores/backupRestores.test.ts`, asserting the same results as session callers (FR-053)
- [X] T107 Add a secret-leak sweep for SC-011 to `server/routes/api/backupDestinations/backupDestinations.test.ts` and `server/queues/tasks/BackupScheduleRunTask.test.ts`: with a recognisable secret value, assert it appears in no API response, `events` row, notification, email body, websocket payload or captured log line across create, update, check, a failed run and a restore
- [X] T108 Confirm the refactored pipelines are unchanged: `yarn test server/queues/tasks/ExportJSONTask.test.ts server/queues/tasks/JSONAPIImportTask.test.ts server/queues/processors/JSONImportsProcessor.test.ts server/utils/ZipHelper.test.ts server/utils/fetch.test.ts` pass with no edits to pre-existing assertions (plan.md "Risks" row 3)
- [X] T109 Review every new and changed file under `server/`, `app/` and `shared/` against the "Conventions for every task" section (JSDoc on all exports, exports at the top, class member order, no `any`, no assertions where a type definition works, stable props on memoized rows, no new markdown file), then run `yarn tsc`, `yarn lint` and `yarn format` and fix what they report
- [X] T110 Run the "Automated checks" block of `specs/001-scheduled-backups/quickstart.md`, then Scenarios 1 – 9 against a local MinIO (the repository's `verify-outline` skill can drive Scenarios 1, 2, 5 and 9 in a browser), and collect the items under "Evidence to collect" for SC-009 – SC-012
  - Implementation note: the "Automated checks" block was run and passes. Scenarios 1 – 9 against a local MinIO were not run because no MinIO image could be pulled in the implementation environment; the same flows are covered by the automated tests against the in-process storage stand-in (`server/test/BackupStorageServer.ts`). The browser scenarios remain to be done by hand.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T002 – T007 are parallel.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story. Migrations T008 – T012 are sequential (generated file order). Models T013 – T016 are parallel after their migration; T017 and T018 follow. T019 and T020 are parallel; T021 follows; T022 – T024 are parallel after T021; then T025 – T027.
- **User stories (Phases 3 – 9)**: All depend on Foundational. See the graph below for dependencies between stories.
- **Polish (Phase 10)**: Depends on the stories being delivered. T105 – T107 need every route group that is in scope.

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 (P1) ─▶ US2 (P1) ─┬─▶ US3 (P1) ─▶ US4 (P2)
                    │                          ├─▶ US5 (P2)
                    │                          └─▶ US6 (P2)
                    └─▶ US7 (P3)  (T100, T101 after US1's scene; T102, T103 after US2's run task)
```

- **US1**: Foundational only.
- **US2**: Needs US1 (the storage client and a saved destination).
- **US3**: Needs US2 (archives, run records, manifest writer).
- **US4**: Needs US3 (`BackupRestoreTask`, restore route and dialog, which it extends).
- **US5**: Needs US2 (schedule routes and form). Independent of US3, US4, US6.
- **US6**: Needs US2 (run task and schedule routes). Independent of US3 – US5. If US3 is present, T098 also covers archive listing and restore of whole-workspace archives.
- **US7**: The server rules are in Foundational. The UI needs US1's settings scene; T102 and T103 need US2.

### Within Each User Story

- Storage and helper code before tasks; tasks before routes that schedule them; routes before client code.
- A test task follows the code it covers and must pass before the story's checkpoint.
- Tasks naming the same file are sequential, in ID order (for example T031, T033, T047, T072 on `BackupStorageClient.ts`; T049, T050, T097 on `BackupScheduleRunTask.ts`; T060, T092, T096 on `backupSchedules.ts`; T083, T091 on `BackupRestoreDialog.tsx`).

### Parallel Opportunities

- Phase 1: T002 – T007.
- Phase 2: T013 – T016; T019 with T020; T022 – T024.
- US1: T029, T030 alongside T028; T034 alongside T031 – T033; client tasks T039, T040, T042 alongside the API tasks.
- US2: T044, T045, T046 together; T052, T053, T055, T058, T064, T067, T069 beside the run task chain.
- US3: T071 with T072; client T083 once T080 and T081 have their schemas.
- After US2: US3, US5 and US6 can be staffed in parallel, with care over the shared files listed above.

---

## Parallel Example: User Story 1

```bash
# After T028, start together:
Task: "T029 Create the in-process S3 stand-in in server/test/BackupStorageServer.ts"
Task: "T030 Create shared/utils/BackupProviderHelper.ts with provider presets"
Task: "T034 Create server/presenters/backupDestination.ts"

# Once the route schemas (T035) exist, start the client work together:
Task: "T039 Create app/models/BackupDestination.ts and app/stores/BackupDestinationsStore.ts"
Task: "T040 Create app/scenes/Settings/components/BackupCheckResult.tsx"
Task: "T042 Create app/scenes/Settings/components/BackupDestinationListItem.tsx"
```

## Parallel Example: User Story 2

```bash
# Independent building blocks, different files:
Task: "T044 Create shared/utils/BackupScheduleHelper.ts with next-run calculation"
Task: "T045 Extract server/models/helpers/JSONExportHelper.ts from ExportJSONTask"
Task: "T046 Create the write side of server/utils/BackupArchiveHelper.ts"

# Beside the run task chain (T047 – T051):
Task: "T055 Create BackupFailedEmail.tsx and BackupNeedsReviewEmail.tsx"
Task: "T058 Create server/presenters/backupSchedule.ts and backupRun.ts"
Task: "T067 Create app models and stores for schedules and runs"
```

## Parallel Example: User Story 3

```bash
Task: "T071 Add streaming digest and duplicate-name detection to server/utils/ZipHelper.ts"
Task: "T072 Create server/storage/backups/S3RandomAccessReader.ts and downloadArchive"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories; contains the whole permission matrix).
3. Complete Phase 3: User Story 1.
4. **Stop and validate**: quickstart.md Scenario 1, plus `yarn test` on the files named in T032 and T038.
5. Ship behind `BACKUPS_ENABLED` if wanted. This matches the PRD's first milestone. It connects and checks storage but writes no backups yet; the smallest increment that delivers the feature's value is US1 + US2.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → Scenario 1 → demo (MVP).
3. US2 → Scenario 2 → automatic backups (goal G1).
4. US3 → Scenarios 5, 6, 7 → in-place restore (goal G2). All P1 work done.
5. US4, US5, US6 in any order → Scenarios 8, 3, 4.
6. US7 → Scenario 9.
7. Polish → T104 – T110.

### Parallel Team Strategy

1. Everyone completes Setup and Foundational.
2. One developer takes US1 server work, another the US1 client work.
3. After US2: Developer A on US3 then US4; Developer B on US5 then US6; Developer C on US7 and Polish tests.

---

## Decisions made during task generation

Nobody was available to answer questions. These choices were made here and can be overturned in review.

1. **Tests are included but not test-first.** The design documents require them (plan.md Testing, contracts/permissions.md "Required tests", quickstart.md "Automated checks"); none asks for TDD.
2. **All three backup policies are in Foundational**, not in the stories that first use them, following plan.md "Build order": no intermediate stage may ship the PRD's weaker rules. As a result US5 and US6 are mostly endpoints, UI and tests.
3. **`backupArchives.list` and `inspect` (destination source) are in US3**, although plan.md stage 5 (US4) lists them. Story 3 has the person pick an archive from a destination, so US3 is not independently testable without them. US4 adds upload, restore as new and the unverified flow.
4. **`scope: "workspace"` is rejected by the schedule schema until US6 (T096)**, so that US2 never accepts a schedule the run task cannot yet resolve. The admin-only policy exists from Foundational.
5. **`ErrorTimedOutBackupRunsTask` and `CleanupOldBackupRunsTask` are in US2**, not stage 8, because FR-026 and FR-029 are schedule requirements and a stuck run would block a schedule. Metrics moved to Polish as cross-cutting.
6. **Websocket event for "Last backed up"**: research R18 and plan.md name a `collections.backup` event while contracts/api.md specifies a `collections.update`-shaped payload `{ id, lastBackedUpAt }` to the collection's room. T065 treats `collections.backup` as the internal, non-persisted queue event and the contract as what clients receive.
7. **Destination review on membership removal** (research R17) has no file in plan.md's structure. T057 adds `server/queues/processors/BackupDestinationReviewProcessor.ts` for `collections.remove_user` and `collections.remove_group`. Turning "Collection managers can set up backups" off does not trigger review notifications, since an admin made that change.
8. **Shared test helpers**: the in-process S3 stand-in is `server/test/BackupStorageServer.ts`, beside the existing `server/test/TestServer.ts`; factories go in the existing `server/test/factories.ts`. No test directory is created.
9. **The availability guard is a shared middleware** in `server/routes/api/backups/middleware.ts` (T027), so the rules of contracts/api.md apply identically to all five route groups.
10. **No constitution is ratified** (`.specify/memory/constitution.md` is the unfilled template). As in plan.md, the rules in `AGENTS.md` are used as the gates and are restated in "Conventions for every task".

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task.
- Every user story task carries its story label for traceability to spec.md.
- Constraints for model fields are defined in data-model.md and cited, not repeated.
- Prefer `yarn test <file>` on the specific file; do not run the whole suite.
- Commit after each task or logical group (pre-commit hooks run lint and format).
- Stop at any checkpoint to validate the story with its quickstart scenario.
