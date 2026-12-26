---

description: "Task list for implementing Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md), [contracts/archive-format.md](./contracts/archive-format.md), [contracts/configuration.md](./contracts/configuration.md), [quickstart.md](./quickstart.md)

**Tests**: Included. plan.md ("Security-critical tests to write alongside, not after") and quickstart.md ("Automated checks") name the test files, and `AGENTS.md` requires collocated tests for business logic. Within each story, write the listed tests first and see them fail.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Short references such as "R14" point to sections of research.md; "FR-0xx" to spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 … US8, as numbered in spec.md)
- Every task names the files it touches

## Path Conventions

Monorepo, paths relative to the repository root: `shared/`, `server/`, `app/`. Tests are collocated `*.test.ts` files; no new test directories. Server tests that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`. Run one file at a time with `yarn test <path>`. Migrations are generated with `yarn sequelize migration:create --name=<name>` (the `<timestamp>` in the paths below is whatever the CLI assigns). Follow `AGENTS.md` for code style (JSDoc on every export, no `any`, exports at the top of the file, no new Markdown files outside `specs/`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, shared types and configuration that every later task imports

- [X] T001 Add direct dependencies with `yarn add @date-fns/tz` and `yarn add @smithy/node-http-handler@^4.14.2` (the range already resolved in `yarn.lock`), then `yarn install`; changes land in `package.json` and `yarn.lock`
- [X] T002 [P] Create `shared/types/backups.ts` with the enums and interfaces listed under "Shared types" in data-model.md (`BackupProvider`, `BackupCredentialMode`, `BackupScope`, `BackupFrequency`, `BackupRunType`, `BackupRunState`, `BackupVerification`, `BackupRestoreMode`, `BackupStorageError`, `BackupCheckStep`, `BackupRestoreSummary`, plus the `BackupManifest` interface from contracts/archive-format.md and the four response interfaces from contracts/api.md), and re-export it from `shared/types/index.ts`
- [X] T003 [P] Add `BackupValidation` to `shared/validations.ts` holding the limits defined in data-model.md for `BackupDestination.name`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.accessKeyId`, `BackupSchedule.name`, `BackupSchedule.folder`, `BackupSchedule.retentionCount`, `BackupSchedule.hour`, `BackupSchedule.minute`, `BackupSchedule.weekday`, `BackupRun.warning` and `BackupArchive.key`
- [X] T004 [P] Add `BACKUPS_ENABLED`, `BACKUPS_MAX_ARCHIVE_SIZE`, `BACKUPS_ALLOW_SERVER_CREDENTIALS` and `BACKUPS_SERVER_CREDENTIALS_BUCKETS` to `server/env.ts` with the types, defaults and `@CannotUseWithout` rule in contracts/configuration.md; expose the two public flags through `server/presenters/env.ts` and the `PublicEnv` type in `shared/types/integrations.ts`; document the variables in `.env.sample`
- [X] T005 [P] Add `TeamPreference.BackupsEnabled`, `TeamPreference.CollectionManagersCanBackup` and `TeamPreference.BackupTimezone` to `shared/types/team.ts` with the defaults from the "teams" table in data-model.md in the team preference defaults in `shared/constants.ts`, and add the server-side `TeamFlag.ScheduledBackups` in `server/models/Team.ts`
- [X] T006 [P] Add `PlanFeature.ScheduledBackups` and `PlanFeature.HourlyBackups` to `shared/types/plans.ts` and change `shared/utils/PlanHelper.ts` so Business has every feature except `HourlyBackups` (R12)
- [X] T007 [P] Add the backup event names and payload types from contracts/configuration.md ("Audit events" and "Websocket events") to `server/types.ts`, and add the audit events to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, the access helper, the outbound-address rule and the storage client that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T008 Generate `server/migrations/<timestamp>-create-backup-destinations.js` creating `backup_destinations` with its index, exactly as defined in data-model.md for `BackupDestination.id`, `BackupDestination.teamId`, `BackupDestination.createdById`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.credentialMode`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.credentialsUpdatedAt`, `BackupDestination.lastCheckedAt`, `BackupDestination.lastCheckResult`, `BackupDestination.accessLostAt`, `BackupDestination.accessLostReason`
- [X] T009 Generate `server/migrations/<timestamp>-create-backup-schedules.js` creating `backup_schedules` and `backup_schedule_collections` with all indexes (including the partial `nextRunAt` index and the partial unique `(destinationId, lower(folder))` index), exactly as defined in data-model.md for `BackupSchedule.id`, `BackupSchedule.teamId`, `BackupSchedule.createdById`, `BackupSchedule.destinationId`, `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.folder`, `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.minute`, `BackupSchedule.weekday`, `BackupSchedule.retentionCount`, `BackupSchedule.includeAttachments`, `BackupSchedule.pausedAt`, `BackupSchedule.nextRunAt`, `BackupSchedule.lastRunAt`, `BackupSchedule.lastSuccessAt`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.accessLostAt`, `BackupSchedule.accessLostReason`, `BackupSchedule.deletedAt`, and for `BackupScheduleCollection.id`, `BackupScheduleCollection.backupScheduleId`, `BackupScheduleCollection.collectionId`
- [X] T010 Generate `server/migrations/<timestamp>-create-backup-archives.js` creating `backup_archives` with its unique, partial and GIN indexes, exactly as defined in data-model.md for `BackupArchive.id`, `BackupArchive.teamId`, `BackupArchive.backupDestinationId`, `BackupArchive.backupScheduleId`, `BackupArchive.key`, `BackupArchive.size`, `BackupArchive.scope`, `BackupArchive.collectionIds`, `BackupArchive.manifestDigest`, `BackupArchive.createdAt`, `BackupArchive.removedAt`
- [X] T011 Generate `server/migrations/<timestamp>-create-backup-runs.js` creating `backup_runs` with its two history indexes and three partial unique indexes, exactly as defined in data-model.md for `BackupRun.id`, `BackupRun.teamId`, `BackupRun.type`, `BackupRun.trigger`, `BackupRun.state`, `BackupRun.backupScheduleId`, `BackupRun.backupDestinationId`, `BackupRun.backupArchiveId`, `BackupRun.userId`, `BackupRun.scheduledFor`, `BackupRun.archiveKey`, `BackupRun.archiveSize`, `BackupRun.collectionIds`, `BackupRun.skippedCollectionIds`, `BackupRun.error`, `BackupRun.warning`, `BackupRun.skipReason`, `BackupRun.verification`, `BackupRun.restoreMode`, `BackupRun.targetCollectionId`, `BackupRun.sourceCollectionId`, `BackupRun.attachmentId`, `BackupRun.importId`, `BackupRun.progress`, `BackupRun.summary`, `BackupRun.startedAt`, `BackupRun.finishedAt`
- [X] T012 Generate `server/migrations/<timestamp>-add-last-backup-at-to-collections.js` adding the column defined in data-model.md as `Collection.lastBackupAt` (section "Changes to existing tables → collections"), and add the attribute to `server/models/Collection.ts`; run `yarn db:migrate`
- [X] T013 [P] Create `server/models/BackupDestination.ts` (`IdModel`, associations to `Team`, `User`) with the columns of T008; apply the data-model.md "Validation" rules for `BackupDestination.endpoint`, `BackupDestination.prefix`, `BackupDestination.bucket`, `BackupDestination.credentialMode` and `BackupDestination.accessKeyId` as model validators; mark `BackupDestination.secretAccessKey` `@Encrypted` and `@SkipChangeset` (R6); set `BackupDestination.credentialsUpdatedAt` in a hook whenever key id, secret or mode changes; add `server/models/BackupDestination.test.ts` covering the validators, encryption at rest and the hook, reloading the model to verify persistence
- [X] T014 [P] Create `server/models/BackupSchedule.ts` (`ParanoidModel`, associations to `Team`, `User`, `BackupDestination`, collections through the join) and `server/models/BackupScheduleCollection.ts` with the columns of T009 and the data-model.md "Validation" rules for `BackupSchedule.scope`, `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.minute`, `BackupSchedule.weekday` and `BackupSchedule.retentionCount` as model validators (folder and `nextRunAt` logic arrive in US2)
- [X] T015 [P] Create `server/models/BackupArchive.ts` and `server/models/BackupRun.ts` with the columns of T010 and T011, enum validation for `BackupRun.type`, `BackupRun.trigger`, `BackupRun.state`, `BackupRun.skipReason`, `BackupRun.verification`, `BackupRun.restoreMode` and `BackupArchive.scope` per data-model.md, and a `BackupRun` helper that reloads the row and refuses to overwrite a terminal state (data-model.md "State"), replacing array and JSON attributes instead of mutating them
- [X] T016 Export the five new models from `server/models/index.ts` and add `buildBackupDestination`, `buildBackupSchedule`, `buildBackupRun` and `buildBackupArchive` factories to `server/test/factories.ts`

### Access rules

- [X] T017 Create `server/models/helpers/BackupAccessHelper.ts` with `isEnabled(team)`, `isHourlyAllowed(team)`, `canUseServerCredentials(user, bucket)` and `managedCollectionIds(user)` exactly as decided in R5, R11 and R12 (plan checks only when `env.isCloudHosted`; guests and viewers get an empty set; admins get every active non-personal collection), with `server/models/helpers/BackupAccessHelper.test.ts` covering each gate, direct and group `Admin` memberships, and personal, archived and deleted collections being excluded
- [X] T018 Create `server/policies/backup.ts` with the team abilities `readBackups`, `createBackupDestination`, `createBackupSchedule` and `updateBackupSettings` (R11; `updateBackupSettings` is admin plus instance and plan gates, without the workspace switch, so an admin can turn the feature on), import it in `server/policies/index.ts`, and add `server/policies/backup.test.ts` covering admin, manager with the toggle on and off, member without a managed collection, viewer, guest and every "feature off" level
- [X] T019 Accept the three new preferences in `teams.update` in `server/routes/api/teams/schema.ts` and `server/routes/api/teams/teams.ts` (admin-only as today; `BackupTimezone` must be a valid IANA zone and defaults to the acting admin's `timezone`, else `UTC`, when `BackupsEnabled` is first turned on), with cases added to `server/routes/api/teams/teams.test.ts`

### Outbound rule and storage client

- [X] T020 Add `denyIPAddressList` to `RequestFilteringAgentOptions` in `server/utils/requestFilteringAgent/index.ts`, evaluated before the allowlist with IPv4-mapped IPv6 unwrapped, and export the agent builder from `server/utils/fetch.ts` as `buildFilteringAgent` (R3); add cases to `server/utils/fetch.test.ts` proving a denied address is refused even when its range is allowlisted and that existing callers are unchanged
- [X] T021 Create `server/storage/backups/BackupStorage.ts` with: the per-operation `S3Client` factory following the five client rules in R2 and the `NodeHttpHandler` agents and fixed metadata deny list in R3; `validateAddress(destination)` for the friendly save-time check; `isInstanceStorage(destination)` (R5, FR-013); and `toStorageError(err)` (R4) as the only place an SDK error becomes a `BackupStorageError`
- [X] T022 Create `server/storage/backups/BackupStorage.test.ts` (S3 mocked at the SDK client boundary) covering: explicit credentials always passed in access-key mode and an error, not the default chain, when a key or secret is missing; no `credentials` and the instance endpoint in server mode; metadata and non-allowlisted private addresses refused at connection time, including a hostname that resolves differently on the second lookup; `toStorageError` keeping recognised codes, bounding the message, replacing unrecognised bodies with the fixed text and never reading `$response`, headers or credentials; the instance-storage guard

**Checkpoint**: Schema, models, gates and a safe storage client exist. User stories can begin.

---

## Phase 3: User Story 1 - Connect a storage destination (Priority: P1) 🎯 MVP

**Goal**: A person who can set up backups adds a destination, checks the connection in four steps, saves it, and others see it without any secret (FR-005 to FR-017).

**Independent Test**: quickstart.md scenario 1: add a destination for a test bucket, run Check connection, see four passing steps, and confirm another person who can set up backups sees the destination with no credential visible.

### Tests for User Story 1

- [X] T023 [P] [US1] Add Check connection cases to `server/storage/backups/BackupStorage.test.ts`: four steps in order with a 20-second signal each; later steps `not_run` after a failure while delete is still attempted when write succeeded; only the random check key is ever written or deleted; a non-storage response yields status plus the fixed explanation
- [X] T024 [P] [US1] Create `server/routes/api/backupDestinations/backupDestinations.test.ts` covering every row of the `backupDestinations` table in contracts/api.md: list and info never return the secret and mask `accessKeyId` for non-creators; create refusals (address not allowed, instance bucket, missing key fields, `server` mode by a non-admin or with the gate off); update keeping an empty secret unless `endpoint` or `credentialMode` changes; delete refused while in use with readable schedules named and `otherCount`; saved check uses exactly saved settings and stores the result; unsaved check uses only request credentials except the editor's reuse rule; viewer, guest, feature-off and other-workspace ids (`404`); no event `data` or `changes` contains the secret
- [X] T025 [P] [US1] Add destination ability cases (`read`, `check`, `update`, `delete`, `server`-mode admin-only) to `server/policies/backup.test.ts`

### Implementation for User Story 1

- [X] T026 [US1] Add `checkConnection(destination, signal)` to `server/storage/backups/BackupStorage.ts` implementing the step sequence under "Check connection steps" in contracts/api.md and returning `BackupCheckStep[]`
- [X] T027 [US1] Add the destination abilities `read`, `check`, `update` and `delete` to `server/policies/backup.ts` (admin or creator edits; `server` mode admin-only, FR-012, FR-016)
- [X] T028 [P] [US1] Create `server/presenters/backupDestination.ts` producing `BackupDestinationResponse` from contracts/api.md (masked `accessKeyId`, `hasSecret`, never the secret) and export it from `server/presenters/index.ts`
- [X] T029 [P] [US1] Create `server/routes/api/backupDestinations/schema.ts` with zod schemas for list, info, create, update, delete, check and dismiss_notice, taking limits from `BackupValidation` for the data-model.md fields `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.credentialMode`, `BackupDestination.accessKeyId` and `BackupDestination.secretAccessKey`
- [X] T030 [US1] Create `server/routes/api/backupDestinations/backupDestinations.ts` and `index.ts` with `list`, `info`, `create`, `update`, `delete` and `check` per contracts/api.md: feature gate and `readBackups` first, team-scoped lookups, `createWithCtx`/`updateWithCtx`/`destroyWithCtx`, save-time `validateAddress` and `isInstanceStorage`, the secret-retention rule on update, the in-use refusal on delete, the `backupDestinations.check` audit event with per-step outcomes only, `Metrics.increment("backups.check_failed", { provider, step })`, the `rateLimiter` limits in the contract and a per-workspace limit for `check` using `RateLimiter` on `Redis.ephemeralClient`; mount the router in `server/routes/api/index.ts`
- [X] T031 [P] [US1] Create `shared/utils/BackupProviders.ts` with the endpoint template, region default and path-style preset for each provider listed in R2
- [X] T032 [P] [US1] Create `app/models/BackupDestination.ts` and `app/stores/BackupDestinationsStore.ts` (with a `check` action for saved and unsaved settings) and register the store in `app/stores/RootStore.ts`
- [X] T033 [P] [US1] Create `app/scenes/Settings/components/BackupCheckResult.tsx` showing the four steps with pass, fail (HTTP status, storage code and message as plain text) and not-run states
- [X] T034 [US1] Create `app/scenes/Settings/components/BackupDestinationForm.tsx`: provider picker that pre-fills endpoint and path style from `BackupProviders` while leaving every field editable, the unencrypted-traffic warning for `http` endpoints (FR-007), a write-only secret field that may stay empty when editing, Check connection using `BackupCheckResult`, and field limits from `BackupValidation`
- [X] T035 [P] [US1] Create `app/scenes/Settings/components/BackupDestinationsTable.tsx` listing name, provider, endpoint, region, bucket, prefix and last check, with edit, check and delete actions driven by policies, and the in-use refusal naming the schedules returned by the API
- [X] T036 [P] [US1] Create `app/scenes/Settings/components/BackupSettingsSection.tsx` with the admin-only "Enable scheduled backups" switch saved through `teams.update` (the remaining workspace controls are added in US8)
- [X] T037 [US1] Create the lazy-loaded scene `app/scenes/Settings/Backups.tsx` with the settings section and the Destinations section, and add the "Backups" entry to `app/hooks/useSettingsConfig.ts`, shown when the team policy allows `readBackups` or `updateBackupSettings` and hidden for viewers and guests (FR-003)

**Checkpoint**: Destinations can be connected, checked, listed, edited and deleted. This is the PRD's first milestone.

---

## Phase 4: User Story 2 - Schedule automatic backups (Priority: P1)

**Goal**: A schedule writes signed archives to its own folder at its times, applies keep-last-N retention, records run history and notifies on repeated failure (FR-018 to FR-036).

**Independent Test**: quickstart.md scenario 2: create a daily schedule for two collections, Run now, and confirm a signed archive with exactly those collections under the schedule's folder, a Complete run with size and duration, and that retention 1 removes the first archive on the second run.

### Tests for User Story 2

- [X] T038 [P] [US2] Create `shared/utils/BackupScheduleHelper.test.ts` covering next-occurrence math for hourly, daily and weekly in several zones, a local time that does not exist (next valid instant), a local time that occurs twice (first instant only), a time-zone change, the folder slug, and prefix rules (empty, `.`, `..`, leading slash, backslash, control characters, ancestor and descendant folders)
- [X] T039 [P] [US2] Create `server/utils/JSONArchiveWriter.test.ts` (same entries as the current JSON export for the same input; a SHA-256 and size per entry; emails and author omitted when asked) and `server/utils/BackupManifest.test.ts` (key differs per team and is stable; manifest lists every file sorted by path; signature is HMAC over the exact manifest bytes)
- [X] T040 [P] [US2] Create `server/queues/tasks/BackupRunTask.test.ts` covering: occurrence no longer equal to `nextRunAt` exits silently; paused → `skipped`; run in progress → `skipped` with `overlap`; `nextRunAt` advanced strictly past now (one catch-up); whole-workspace scope includes private and excludes personal collections; deleted or archived collections skipped and noted; all listed collections gone → failed, never whole-workspace; size cap → failed, multipart aborted, no object and no index row; upload failure stores only a sanitised error; retention deletes only this schedule's indexed keys, leaves foreign objects, and a failed delete yields Complete with a warning and a retry next run; `consecutiveFailures` counting; run proceeds when the creator is suspended; nothing starts when the feature is off
- [X] T041 [P] [US2] Create `server/queues/tasks/ScheduleBackupRunsTask.test.ts`, `server/queues/tasks/ErrorTimedOutBackupRunsTask.test.ts` and `server/queues/tasks/CleanupOldBackupRunsTask.test.ts` covering the 90-minute look-ahead, `jobId` de-duplication, past-due occurrences enqueued without delay, disabled teams ignored, runs stuck over 12 hours failed, and the 90-day rules under "Lifecycle and cleanup" in data-model.md
- [X] T042 [P] [US2] Create `server/routes/api/backupSchedules/backupSchedules.test.ts` and `server/routes/api/backupRuns/backupRuns.test.ts` covering the `backupSchedules` and `backupRuns` tables in contracts/api.md for admins and for a non-admin who manages every collection: create refusals (workspace scope by a non-admin, unmanaged, personal or foreign collections, folder clash, invalid prefix, hourly where unavailable); non-admin list never includes whole-workspace schedules; unreadable collections presented only as a count; Run now twice gives one run and "A run is already in progress."; pause, resume and delete; run history order and visibility; other-workspace ids answer `404`
- [X] T043 [P] [US2] Create `server/queues/processors/BackupNotificationsProcessor.test.ts` and `server/queues/processors/BackupAccessProcessor.test.ts` covering: notification on exactly the third consecutive failure and again only after a success plus three failures; recipients per contracts/configuration.md; the template's send path not calling the mailer for an unsubscribed or missing recipient; the access-lost mark set once per loss for each trigger in R17, admins notified once, and re-set only on a new loss after dismissal; no secret and only the sanitised error in any notification

### Implementation for User Story 2

- [X] T044 [P] [US2] Create `shared/utils/BackupScheduleHelper.ts` with `nextOccurrence(schedule, timezone, after)` using `@date-fns/tz`, `folderSlug(name)`, `validatePrefix(value)` and `foldersOverlap(a, b)` (R10, R15)
- [X] T045 [US2] Extend `server/models/BackupSchedule.ts`: resolve and validate `BackupSchedule.folder` per data-model.md (segment rules; no live schedule on the same destination may equal, contain or be contained by it), recompute `BackupSchedule.nextRunAt` whenever `frequency`, `hour`, `minute`, `weekday` or `pausedAt` changes, and add a static method that recomputes it for all of a team's schedules; add `server/models/BackupSchedule.test.ts`
- [X] T046 [US2] Add schedule abilities `read`, `operate` and `manage` and run ability `read` to `server/policies/backup.ts`, computed from the schedule's collection ids and the precomputed `managedCollectionIds` set on the loaded model (R11); whole-workspace schedules admin-only for everything; add cases to `server/policies/backup.test.ts`
- [X] T047 [P] [US2] Add an optional stream transform parameter to `AttachmentHelper.addToArchive` in `server/models/helpers/AttachmentHelper.ts` so callers can hash attachment bytes as they are archived, keeping the existing cancellation and error-forwarding behaviour
- [X] T048 [US2] Extract the archive-building logic of `server/queues/tasks/ExportJSONTask.ts` into `server/utils/JSONArchiveWriter.ts`, parameterised by collections, `includeAttachments`, `includeEmails` and metadata author, recording path, SHA-256 and size for every entry and counting bytes against an optional cap (R7, R9); make `ExportJSONTask` a thin caller and confirm `server/queues/tasks/ExportJSONTask.test.ts` passes unchanged
- [X] T049 [P] [US2] Create `server/utils/BackupManifest.ts` with `deriveKey(teamId)`, `build(...)` and `sign(manifestBytes, teamId)` exactly as specified in contracts/archive-format.md (HKDF-SHA256 with the fixed `info` label; the key is never stored or logged)
- [X] T050 [US2] Make `JSONAPIImportTask.processBootstrap` in `server/queues/tasks/JSONAPIImportTask.ts` skip `backup-manifest.json` and `backup-manifest.sig` the way it treats `metadata.json`, with a case in `server/queues/tasks/JSONAPIImportTask.test.ts`
- [X] T051 [US2] Add `upload(destination, key, filePath, signal)` (multipart `Upload`, aborted and cleaned up on any failure) and `deleteObject(destination, key, signal)` to `server/storage/backups/BackupStorage.ts`, with cases in `server/storage/backups/BackupStorage.test.ts`
- [X] T052 [US2] Create `server/queues/tasks/BackupRunTask.ts` (`attempts: 1`) implementing R10 step 4 and R7 to R9: re-read gates and the occurrence; under a row lock on the schedule insert the `skipped` or `running` `BackupRun` and advance `nextRunAt`; load collections as in R7.4; build the archive to a temp file with `JSONArchiveWriter` (`includeEmails: false`, null author) plus the signed manifest written last; enforce `BACKUPS_MAX_ARCHIVE_SIZE` while building and on the final size; upload to the object key in contracts/archive-format.md; write the `BackupArchive` row only after the upload completes; set `Collection.lastBackupAt`, `BackupSchedule.lastRunAt`, `lastSuccessAt` and `consecutiveFailures`; store errors only through `toStorageError`; emit `backupRuns.update` and the `backups.run`, `backups.run.duration` and `backups.archive.size` metrics; always remove the temp file
- [X] T053 [US2] Add retention to `server/queues/tasks/BackupRunTask.ts` after a successful upload (R15): delete this schedule's live `BackupArchive` objects beyond `BackupSchedule.retentionCount` by exact key, oldest first, set `BackupArchive.removedAt`, never list a prefix to decide deletions, and on a failed delete keep the row and set `BackupRun.warning`
- [X] T054 [P] [US2] Create `server/queues/tasks/ScheduleBackupRunsTask.ts` (hourly `CronTask`) per R10 steps 2 and 5, and a shared `enqueueOccurrence(schedule)` used by it and by the routes
- [X] T055 [P] [US2] Create `server/queues/tasks/ErrorTimedOutBackupRunsTask.ts` (hourly, modelled on `ErrorTimedOutFileOperationsTask`) and `server/queues/tasks/CleanupOldBackupRunsTask.ts` (daily) per "Lifecycle and cleanup" in data-model.md
- [X] T056 [P] [US2] Create `server/presenters/backupSchedule.ts` and `server/presenters/backupRun.ts` producing `BackupScheduleResponse` (only readable `collectionIds`, `hiddenCollectionCount`) and `BackupRunResponse` (`skippedCollectionCount`, never raw ids of unreadable collections) from contracts/api.md, exported from `server/presenters/index.ts`
- [X] T057 [P] [US2] Create `server/routes/api/backupSchedules/schema.ts` and `server/routes/api/backupRuns/schema.ts` with zod schemas taking limits from `BackupValidation` for the data-model.md fields `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.folder`, `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.minute`, `BackupSchedule.weekday`, `BackupSchedule.retentionCount` and `BackupSchedule.includeAttachments`
- [X] T058 [US2] Create `server/routes/api/backupSchedules/backupSchedules.ts` and `index.ts` with `list`, `info`, `create`, `update`, `delete`, `pause`, `resume` and `run` per contracts/api.md: recompute `managedCollectionIds` per request; transactional writes with `createWithCtx`/`updateWithCtx`/`destroyWithCtx`; collections must be in the team, active and not personal; hourly only when `isHourlyAllowed`; the unique-index folder clash reported as `400`; `update` requires `manage` for every change in this phase (US5 relaxes it to the field-level matrix); next occurrence enqueued from `afterCommit` with `scheduleOptional`; `run` inserts the `running` `BackupRun` guarded by the partial unique index and returns "A run is already in progress." on conflict, with per-person and per-workspace rate limits; mount in `server/routes/api/index.ts`
- [X] T059 [US2] Create `server/routes/api/backupRuns/backupRuns.ts` and `index.ts` with `list` and `info` per contracts/api.md (schedule `read` for a `scheduleId`; otherwise the actor's own restores, all restores for admins; newest first, paginated) and mount in `server/routes/api/index.ts`
- [X] T060 [US2] In `server/routes/api/teams/teams.ts`, recompute `nextRunAt` for the team's schedules when `BackupTimezone` or `BackupsEnabled` changes, with a case in `server/routes/api/teams/teams.test.ts`
- [X] T061 [P] [US2] Add `NotificationEventType.BackupFailed` and `NotificationEventType.BackupAccessLost`, their defaults, and the optional `backupScheduleId`, `backupDestinationId` and `backupName` fields of `NotificationData` to `shared/types/notifications.ts`; handle the two types in `server/models/Notification.ts` and `server/models/helpers/NotificationHelper.ts`
- [X] T062 [P] [US2] Create `server/emails/templates/BackupFailedEmail.tsx` and `server/emails/templates/BackupAccessLostEmail.tsx` (name, sanitised error where relevant, link to Settings → Backups), each reloading the recipient and checking the subscription in `beforeSend`
- [X] T063 [US2] Create `server/queues/processors/BackupNotificationsProcessor.ts` creating `backups.failed` notifications when `consecutiveFailures` reaches exactly 3 (FR-030) for the recipients in contracts/configuration.md
- [X] T064 [US2] Create `server/queues/processors/BackupAccessProcessor.ts` listening to the events in R17, setting `BackupSchedule.accessLostAt`, `BackupSchedule.accessLostReason`, `BackupDestination.accessLostAt` and `BackupDestination.accessLostReason` (values per data-model.md) on first detection and notifying admins once; add `dismiss_notice` to `server/routes/api/backupSchedules/backupSchedules.ts` and `server/routes/api/backupDestinations/backupDestinations.ts` (admin-only) with route test cases
- [X] T065 [P] [US2] Send `backupRuns.update` only to the person who started the run in `server/queues/processors/WebsocketsProcessor.ts`, and handle it in `app/components/WebsocketProvider.tsx` by updating the runs store
- [X] T066 [P] [US2] Add subject, text and link for the two new notification types in `app/models/Notification.ts` and `app/components/Notifications/NotificationListItem.tsx`, and list them in `app/scenes/Settings/Notifications.tsx`
- [X] T067 [P] [US2] Create `app/models/BackupSchedule.ts`, `app/models/BackupRun.ts`, `app/stores/BackupSchedulesStore.ts` (with `pause`, `resume`, `run`, `dismissNotice`) and `app/stores/BackupRunsStore.ts`, registered in `app/stores/RootStore.ts`
- [X] T068 [US2] Create `app/scenes/Settings/components/BackupScheduleForm.tsx`: name, collection picker with a "Whole workspace" choice for admins, destination picker, optional folder, frequency with time and weekday, a "Next run" preview from `BackupScheduleHelper`, retention count and the Include attachments switch, with limits from `BackupValidation`
- [X] T069 [P] [US2] Create `app/scenes/Settings/components/BackupRunHistory.tsx` showing start time, duration, archive path, size, outcome (Complete, Failed with the storage error, Skipped with its reason), warning and who started a manual run, paginated and refetching while any listed run is active
- [X] T070 [US2] Create `app/scenes/Settings/components/BackupSchedulesTable.tsx` (name, collections with an "N other collections" count, destination, frequency, next and last run, paused state, pause, resume, Run now, edit and delete by policy, and the "set up by someone who no longer has access" mark with an admin dismiss action, also shown in `app/scenes/Settings/components/BackupDestinationsTable.tsx`) and add the Schedules section to `app/scenes/Settings/Backups.tsx`

**Checkpoint**: Scheduled and manual backups write signed archives with retention, history and failure notifications.

---

## Phase 5: User Story 4 - Trust the archive before restoring (Priority: P1)

**Goal**: Every restore verifies the manifest signature and every file's checksum before anything is written; destination archives must verify; manifest-less archives are accepted only by upload, labelled and confirmed (FR-037 to FR-043).

**Independent Test**: quickstart.md scenario 3 step 4: alter one byte of a scheduled archive, remove its manifest files, or add a file, then request a restore from the destination and see "This archive was changed after it was created." with no page changes; an untouched archive is recorded as verified.

**Note**: Ordered before User Story 3 (same priority) because restore in place must never exist without verification (plan.md, Design Notes 2). This phase delivers the restore pipeline up to and including verification; the two restore modes are added in US3 and US6.

### Tests for User Story 4

- [X] T071 [P] [US4] Add verification cases to `server/utils/BackupManifest.test.ts` for every condition under "Verification" in contracts/archive-format.md: altered file, added file, removed file, duplicate entry name, missing manifest, missing signature, another workspace's signature, wrong `teamId`, unknown `manifestVersion`, `manifestDigest` or `collectionIds` differing from the index record, constant-time comparison on equal-length buffers, and entry-count and aggregate-byte limits stopping the read
- [X] T072 [P] [US4] Add streaming-read cases to `server/utils/ZipHelper.test.ts` (per-entry and aggregate limits enforced while consuming; the stream is destroyed when abandoned)
- [X] T073 [P] [US4] Create `server/routes/api/backupArchives/backupArchives.test.ts` covering the `backupArchives` table in contracts/api.md: a non-admin on a shared destination sees only indexed archives whose every collection they manage, never whole-workspace or unattributed objects; admins also get unattributed `.zip` objects labelled `attributed: false`; `inspect` by id, by key (admin, inside the prefix, no `.` or `..` segments) and by attachment; other-workspace ids answer `404`
- [X] T074 [P] [US4] Create `server/routes/api/backupRestores/backupRestores.test.ts` covering source authorisation in contracts/api.md: `archiveId` the actor may not restore, a guessed `{ destinationId, key }` by a non-admin, a key outside the prefix, an attachment uploaded by someone else, in another workspace or with another preset, a manifest-less upload without `confirmUnverified`, viewers, guests and feature-off; a valid request returns a `queued` run and records `backupRestores.create`
- [X] T075 [P] [US4] Create `server/queues/tasks/BackupRestoreTask.test.ts` covering the outcome table in contracts/archive-format.md for destination and upload sources, the run ending `failed` with `verification: "failed"` and the fixed message with nothing written, re-authorisation at execution (suspended user, lost permission, feature off, destination deleted while queued), download capped while streaming, and temp and staging files removed

### Implementation for User Story 4

- [X] T076 [P] [US4] Add a streaming read to the entry handle in `server/utils/ZipHelper.ts` alongside `readBuffer`, honouring the existing per-entry, entry-count and aggregate limits
- [X] T077 [US4] Add `verify(zipPath, teamId, expected?)` to `server/utils/BackupManifest.ts` implementing the six verification conditions and the outcome table in contracts/archive-format.md, hashing entries while streaming under `ImportValidation.maxZipEntries` and a total-bytes cap, and returning `verified`, `failed` or `unverified` together with the parsed manifest
- [X] T078 [US4] Add `list(destination, prefix, cursor, signal)` (`ListObjectsV2`, paginated, `.zip` only) and `download(destination, key, toPath, maxBytes, signal)` (size capped while streaming) to `server/storage/backups/BackupStorage.ts`, with cases in `server/storage/backups/BackupStorage.test.ts`
- [X] T079 [P] [US4] Add `AttachmentPreset.BackupRestore` to `shared/types/attachments.ts`, give it the workspace-import size limit and its own storage key namespace in `server/models/helpers/AttachmentHelper.ts`, and authorise it in `server/routes/api/attachments/attachments.ts` by `readBackups` or by managing at least one collection (R13.3), with cases in `server/routes/api/attachments/attachments.test.ts`
- [X] T080 [US4] Add `canAccessArchive(user, archive)`, `normalizeArchiveKey(destination, key)` and `isRestoreUpload(user, attachment)` to `server/models/helpers/BackupAccessHelper.ts` (FR-042, FR-043, R15), with cases in `server/models/helpers/BackupAccessHelper.test.ts`
- [X] T081 [P] [US4] Create `server/presenters/backupArchive.ts` producing `BackupArchiveResponse` from contracts/api.md and export it from `server/presenters/index.ts`
- [X] T082 [US4] Create `server/routes/api/backupArchives/` (`schema.ts`, `backupArchives.ts`, `index.ts`) with `list` and `inspect` per contracts/api.md, listing non-admins from `BackupArchive` rows only and adding the bucket listing for admins; mount in `server/routes/api/index.ts`
- [X] T083 [US4] Create `server/routes/api/backupRestores/` (`schema.ts`, `backupRestores.ts`, `index.ts`) with `create` per contracts/api.md: resolve and authorise the source, require `confirmUnverified` for manifest-less uploads, insert the `queued` `BackupRun` via `createWithCtx` (storing `BackupRun.restoreMode`, `BackupRun.attachmentId`, `BackupRun.backupArchiveId`, `BackupRun.archiveKey` and `BackupRun.sourceCollectionId` as defined in data-model.md), enqueue `BackupRestoreTask` from `afterCommit` with `scheduleOptional`, rate limit `TenPerHour`; mount in `server/routes/api/index.ts`. Mode-specific authorisation is added in US3 (`in_place`) and US6 (`new_collection`); until then both modes are refused with `400`
- [X] T084 [US4] Create `server/queues/tasks/BackupRestoreTask.ts` (`attempts: 1`): reload the user and re-authorise (FR-004); fetch the archive to a temp file (capped download from the destination, or the uploaded attachment); run `BackupManifest.verify` with the index record when there is one; re-confirm archive access against the verified manifest's `collectionIds`; set `BackupRun.verification`; on failure end the run `failed` with the fixed message before any write; on success hand over to a mode handler (added in US3 and US6); emit `backupRuns.update` and the `backups.restore` and `backups.restore.duration` metrics; always remove temp files
- [X] T085 [P] [US4] Create `app/models/BackupArchive.ts` and `app/stores/BackupArchivesStore.ts` (list by destination and optional collection, `inspect`) and register the store in `app/stores/RootStore.ts`; add a `restore` action to `app/stores/BackupRunsStore.ts`
- [X] T086 [US4] Create `app/scenes/Settings/components/BackupRestoreDialog.tsx` (destination picker, archives newest first with schedule name, size and time, inspection result) and `app/scenes/Settings/components/BackupRestoreProgress.tsx` (live run state from the runs store, showing "This archive was changed after it was created." on a verification failure), and add a Restores section listing restore runs to `app/scenes/Settings/Backups.tsx`

**Checkpoint**: Archives are listed only to people allowed to restore them, and nothing unverified can pass the restore pipeline.

---

## Phase 6: User Story 3 - Restore in place after content is lost (Priority: P1)

**Goal**: A collection's manager restores an archive into the collection; deleted pages return with their ids and URLs, edited pages gain a revision with the archived content, newer pages are untouched, and nothing outside the target collection is read or changed (FR-045 to FR-050).

**Independent Test**: quickstart.md scenario 3 steps 1 to 3: back up, delete two pages, edit one, create one, restore in place, and confirm URLs, positions, the new revision, the untouched new page, working links, stars and pins, and that a page moved elsewhere is reported as not restored without saying where it lives.

**Depends on**: US2 (archives), US4 (verified restore pipeline)

### Tests for User Story 3

- [X] T087 [P] [US3] Create `server/commands/backupInPlaceRestorer.test.ts` covering each classification outcome in R14.2 with separate teams and collections: live page updated with a new revision by the restorer and the prior version in history; trashed and archived pages brought back with id, `urlId` and archived position; unknown id created with its original id and `urlId`; `urlId` already in use skipped; ids living in another collection, another workspace, a draft or a template neither read beyond the six classification columns nor changed, and reported with a fixed reason only; `teamId` and `collectionId` never taken from the file; pages not in the archive keep their place; collection permissions, memberships and sharing unchanged; collaborative state replaced with a trailing paragraph (reload and decode persisted state), including concurrent first-editor initialisation; a failure part-way leaves earlier pages committed and listed in the summary
- [X] T088 [P] [US3] Add attachment and authorship cases to `server/commands/backupInPlaceRestorer.test.ts`: reuse only for an attachment of this team already on the same page or a page in the target collection; an id from another collection or workspace is not linked and the archive copy is uploaded as a new attachment owned by the restorer; missing copy reported; authorship rules of R14.6 for verified, admin-unverified and non-admin-unverified restores
- [X] T089 [P] [US3] Add `in_place` cases to `server/routes/api/backupRestores/backupRestores.test.ts` and `server/queues/tasks/BackupRestoreTask.test.ts`: non-manager refused; personal or inactive target refused; `sourceCollectionId` required for multi-collection archives and defaulting to the target; second restore into the same collection refused with the contract's message; permission lost between request and execution fails the run without writing

### Implementation for User Story 3

- [X] T090 [US3] Add the `restoreBackup` ability to `server/policies/collection.ts` (admin, or a non-guest, non-viewer member who manages the collection, with the feature enabled; never for personal collections), with a case in the existing collection policy test file
- [X] T091 [US3] Create `server/commands/backupInPlaceRestorer.ts` with re-authorisation and classification (R14 steps 1 and 2): one unscoped `paranoid: false` query selecting only `id, teamId, collectionId, deletedAt, archivedAt, template`, producing update, bring-back, create and skip lists without any further query on skipped rows
- [X] T092 [US3] Implement the apply step in `server/commands/backupInPlaceRestorer.ts` (R14 steps 3 to 6): parents before children, one transaction per page; updates through `withTrailingNode` and `DocumentHelper.applyToState` with `state` read under a `NO_KEY_UPDATE` lock (`lock.of` the document) held through the save, a revision of the pre-restore content ensured before and a revision by the restorer after; bring-back through `Document.restoreTo`; creation through `documentCreator` with the archived `id` and `urlId`; position and collection structure updated under a `NO_KEY_UPDATE` lock on the collection; all saves with the restorer's context so normal events fire (FR-049)
- [X] T093 [US3] Implement attachment handling in `server/commands/backupInPlaceRestorer.ts` (R14.7, FR-047): unscoped lookup selecting only `id, teamId, documentId`, reuse rule, new attachments via `attachmentCreator` with references rewritten, missing references reported
- [X] T094 [US3] Wire the `in_place` handler into `server/queues/tasks/BackupRestoreTask.ts`: call the command after verification, update `BackupRun.progress` as pages and attachments complete, write `BackupRun.summary` in the `BackupRestoreSummary` shape of data-model.md on completion and on partial failure (FR-050), and emit `backupRuns.update`
- [X] T095 [US3] Add `in_place` authorisation and validation to `server/routes/api/backupRestores/backupRestores.ts` per contracts/api.md (`BackupRun.targetCollectionId` required, `restoreBackup` on the target, `sourceCollectionId` rules, the pre-check and the partial unique index conflict both answering "A restore into this collection is already in progress.")
- [X] T096 [US3] Add the "Restore from backup" action to the collection menu, shown by the collection's `restoreBackup` policy, in `app/hooks/useCollectionMenuAction.tsx` (and `app/actions/definitions/collections.tsx` / `app/menus/CollectionMenu.tsx` if that is where the action is defined, R19), opening `BackupRestoreDialog` with the collection preselected
- [X] T097 [US3] Add the Restore in place mode to `app/scenes/Settings/components/BackupRestoreDialog.tsx` (target collection, choice of archived collection for multi-collection archives defaulting to the target) and the progress counts, final summary (updated, brought back, created, skipped with reasons, missing attachments) and collection link to `app/scenes/Settings/components/BackupRestoreProgress.tsx`

**Checkpoint**: All P1 stories work: connect, back up, verify, restore in place.

---

## Phase 7: User Story 8 - Workspace and instance controls (Priority: P2)

**Goal**: Admins and operators control the feature: workspace switch, manager toggle, time zone, instance switch, archive size cap, hourly gating, server-credentials mode, and a complete audit trail (FR-001, FR-002, FR-012, FR-033, FR-052, FR-053).

**Independent Test**: quickstart.md scenario 6 (controls): toggle each control and confirm entry points disappear, requests are refused and no run starts while the feature is off; confirm audit entries exist and none contains a secret.

**Note**: The gates themselves are built in Phase 2 and used by every route from the start; this phase adds the remaining controls, their UI and the cross-endpoint proof.

### Tests for User Story 8

- [X] T098 [P] [US8] Add gate cases to `server/routes/api/backupDestinations/backupDestinations.test.ts`, `server/routes/api/backupSchedules/backupSchedules.test.ts`, `server/routes/api/backupRuns/backupRuns.test.ts`, `server/routes/api/backupArchives/backupArchives.test.ts` and `server/routes/api/backupRestores/backupRestores.test.ts`: every endpoint answers `403` with `BACKUPS_ENABLED=false`, with the workspace switch off, and on cloud without the entitlement or rollout flag, while `teams.update` still lets an admin turn the switch on
- [X] T099 [P] [US8] Add cases for hourly gating (cloud Business refused, cloud Enterprise and self-hosted allowed) to `server/routes/api/backupSchedules/backupSchedules.test.ts` and for the server-credentials mode (off by default, never on cloud, admin-only, only named buckets, never the instance bucket, endpoint not taken from the request, empty key in `access_key` mode is a validation error) to `server/routes/api/backupDestinations/backupDestinations.test.ts`
- [X] T100 [P] [US8] Add audit cases to the five route test files of T098 and `server/routes/api/teams/teams.test.ts` asserting one event per action in the "Audit events" table of contracts/configuration.md, with actor, IP and changed field names, and that no event, notification or captured log line contains `secretAccessKey`

### Implementation for User Story 8

- [X] T101 [US8] Complete `app/scenes/Settings/components/BackupSettingsSection.tsx`: the "Collection managers can set up backups" switch and the backup time zone picker (admin-only, saved through `teams.update`), with the section hidden from non-admins
- [X] T102 [P] [US8] Use the public `BACKUPS_ENABLED` flag and team policies in `app/hooks/useSettingsConfig.ts`, `app/hooks/useCollectionMenuAction.tsx` and `app/scenes/Settings/Backups.tsx` so every backup entry point disappears when the feature is off for the instance or workspace
- [X] T103 [P] [US8] In `app/scenes/Settings/components/BackupScheduleForm.tsx`, make the hourly frequency unavailable with an explanation when the team lacks `PlanFeature.HourlyBackups` on cloud
- [X] T104 [P] [US8] In `app/scenes/Settings/components/BackupDestinationForm.tsx`, offer the explicit "Server credentials" mode only to admins when the public server-credentials flag is on, hiding the endpoint and key fields in that mode and explaining the refusal otherwise
- [X] T105 [US8] Close any gap found by T098 to T100 in `server/routes/api/backupDestinations/backupDestinations.ts`, `server/routes/api/backupSchedules/backupSchedules.ts`, `server/routes/api/backupRestores/backupRestores.ts` and `server/queues/tasks/BackupRunTask.ts` (missing audit event data, a gate checked after a lookup, a metric from contracts/configuration.md not yet emitted)

**Checkpoint**: The feature can be rolled out, restricted and audited.

---

## Phase 8: User Story 6 - Restore as a new collection or from an uploaded file (Priority: P2)

**Goal**: A person restores an archive, or an uploaded zip, as new collections with new page ids, without touching live content (FR-040, FR-043, FR-044, FR-046).

**Independent Test**: quickstart.md scenario 5: restore a scheduled archive as a new collection (new private collection managed by the restorer, new ids, original untouched); upload a Settings → Export zip and see the "Created outside Scheduled Backups" label, the required confirmation and an unverified run.

**Depends on**: US4 (restore pipeline and upload preset)

### Tests for User Story 6

- [X] T106 [P] [US6] Add `new_collection` cases to `server/queues/tasks/BackupRestoreTask.test.ts` and `server/routes/api/backupRestores/backupRestores.test.ts`: member who may not create collections refused; one new collection per archived collection with new page ids; the restorer is the only manager and no permission, membership or sharing value from the file is applied (R13.4); staging attachment private, expiring and removed when the run finishes; non-admin restoring an unverified upload gets authorship attributed to themselves
- [X] T107 [P] [US6] Create `server/queues/processors/BackupRunImportProcessor.test.ts` (import progress, completion and failure mirrored into the run; a terminal run state is never overwritten by a late callback) and add `attributeToCreator` cases to `server/queues/tasks/JSONAPIImportTask.test.ts` (flag set ignores `createdById`, `createdByName` and `createdByEmail` from the file; a queued import without the flag behaves as before)

### Implementation for User Story 6

- [X] T108 [US6] Add the optional `attributeToCreator` flag to the import scratch type and make `server/queues/tasks/JSONAPIImportTask.ts` honour it, treating a missing flag as false, as defined for `Import.scratch` in data-model.md ("imports")
- [X] T109 [US6] Add the `new_collection` handler to `server/queues/tasks/BackupRestoreTask.ts` (R13): stage a destination archive as a private, expiring `Attachment` owned by the restorer in the `BackupRestore` namespace; create the `Import` (JSON service, no `permission` input, `attributeToCreator` for unverified archives restored by non-admins); set `BackupRun.importId`; make the restorer an `Admin` member of the new collections if the import pipeline does not already do so
- [X] T110 [US6] Create `server/queues/processors/BackupRunImportProcessor.ts` mirroring `imports.update` and `imports.processed` into the linked run's state, `BackupRun.progress` and `BackupRun.summary`, reloading the run first and never overwriting a terminal state, and deleting the staging attachment when the run finishes
- [X] T111 [US6] Add `new_collection` authorisation (`createCollection` on the team) to `server/routes/api/backupRestores/backupRestores.ts`
- [X] T112 [US6] Add to `app/scenes/Settings/components/BackupRestoreDialog.tsx` the Restore as new collection mode and the upload path (upload with `AttachmentPreset.BackupRestore`, then `backupArchives.inspect`), with the "Created outside Scheduled Backups" label and a required confirmation for manifest-less files; add a "Restore from backup" button to the Restores section of `app/scenes/Settings/Backups.tsx`; show links to the new collections in `app/scenes/Settings/components/BackupRestoreProgress.tsx`

**Checkpoint**: Both restore modes and both archive sources work.

---

## Phase 9: User Story 5 - A team runs its own backups (Priority: P2)

**Goal**: Collection managers run backups for their own collections; a manager of only some of a schedule's collections can operate it but cannot change what is backed up or where it goes (FR-020 to FR-024).

**Independent Test**: quickstart.md scenario 4, with one non-admin managing collections A and B and another managing only A.

**Depends on**: US2 (schedules and their policies)

### Tests for User Story 5

- [X] T113 [P] [US5] Add the full field-level matrix of `backupSchedules.update` from contracts/api.md to `server/routes/api/backupSchedules/backupSchedules.test.ts`, one case per row for a partial manager, a full manager and an admin, including: the whole request refused with the contract's message when any field needs more; removing an own collection only while one remains; hidden collections preserved when omitted from `collectionIds`; adding a collection requires managing it and every existing one (Flow C succeeds)
- [X] T114 [P] [US5] Add cases to `server/policies/backup.test.ts` and `server/routes/api/backupDestinations/backupDestinations.test.ts` for the toggle and for losing management: a manager can add destinations and schedules while the toggle is on; switching it off, or ceasing to manage a collection, ends access on the next request while `server/queues/tasks/BackupRunTask.test.ts` shows the schedule still runs

### Implementation for User Story 5

- [X] T115 [US5] Replace the all-or-nothing `manage` requirement in `backupSchedules.update` in `server/routes/api/backupSchedules/backupSchedules.ts` with the field-level rules of contracts/api.md: compute the changed fields and the collection additions and removals against what the actor can read, require `operate`, `manage` or admin per row, refuse the whole request otherwise, and never drop hidden collections
- [X] T116 [US5] In `app/scenes/Settings/components/BackupScheduleForm.tsx`, offer non-admins only collections they manage, hide the "Whole workspace" choice from them, and disable destination, folder, retention, Include attachments and adding collections when the schedule's `manage` policy is false, with the explanation from the contract
- [X] T117 [P] [US5] In `app/scenes/Settings/components/BackupSchedulesTable.tsx`, drive each row action from the `operate` and `manage` policies and show hidden collections as "1 other collection" / "N other collections" without names

**Checkpoint**: Teams can run their own backups without widening anyone's access.

---

## Phase 10: User Story 7 - See when a collection was last backed up (Priority: P3)

**Goal**: Anyone who can read a collection in a schedule sees "Last backed up …" on its Overview, live, and nothing about destinations or schedules (FR-051).

**Independent Test**: quickstart.md scenario 6 (indicator): with Overview open as a viewer, complete a run and see the indicator appear or update without reloading.

**Depends on**: US2 (runs set `Collection.lastBackupAt`)

### Tests for User Story 7

- [X] T118 [P] [US7] Add cases to `server/queues/tasks/BackupRunTask.test.ts` (a non-persisted `collections.update` is published for each backed-up collection and its payload holds nothing about schedules or destinations) and to `server/routes/api/backupSchedules/backupSchedules.test.ts` (`lastBackupAt` cleared when a collection leaves its last covering schedule or that schedule is deleted, and kept while a whole-workspace schedule exists)

### Implementation for User Story 7

- [X] T119 [P] [US7] Return `lastBackupAt` from `server/presenters/collection.ts` and add the field to `app/models/Collection.ts`
- [X] T120 [US7] Publish a non-persisted `collections.update` for each affected collection after a successful run in `server/queues/tasks/BackupRunTask.ts`, and confirm in `server/queues/processors/WebsocketsProcessor.ts` that it reaches only people who can read the collection (R16; adjust the processor if it does not)
- [X] T121 [US7] Clear `Collection.lastBackupAt` (data-model.md "collections") when a collection is no longer covered by any live schedule, in the update and delete paths of `server/routes/api/backupSchedules/backupSchedules.ts`
- [X] T122 [US7] Show "Last backed up" with the existing relative-time component in `app/scenes/Collection/components/Overview.tsx` when `lastBackupAt` is set, and nothing otherwise

**Checkpoint**: All eight user stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature verification

- [X] T123 [P] Confirm the three "to verify during implementation" points in plan.md (Design Notes 5) hold in the finished code and are each covered by a test: import takes no permission data and makes the restorer manager (`server/queues/tasks/BackupRestoreTask.test.ts`), the non-persisted `collections.update` reaches readers (`server/queues/tasks/BackupRunTask.test.ts`), and the collection menu action is defined where collection actions live (`app/hooks/useCollectionMenuAction.tsx`)
- [X] T124 [P] Review every `Logger` call, error message, notification and event payload added under `server/storage/backups/`, `server/queues/tasks/Backup*.ts`, `server/queues/processors/Backup*.ts` and `server/routes/api/backup*/` for secrets and raw storage responses (FR-010, FR-015, SC-008), fixing any that bypass `BackupStorage.toStorageError`
- [X] T125 [P] Check that list endpoints in `server/routes/api/backupSchedules/backupSchedules.ts`, `server/routes/api/backupRuns/backupRuns.ts` and `server/routes/api/backupArchives/backupArchives.ts` are paginated and use the indexes in data-model.md, and that `app/scenes/Settings/Backups.tsx` stays lazy-loaded with stable props for its table rows
- [X] T126 Run the "Automated checks" list in `specs/001-scheduled-backups/quickstart.md` file by file, then `yarn tsc`, `yarn lint` and `yarn format`, and fix what they report
- [ ] T127 Walk through `specs/001-scheduled-backups/quickstart.md` scenarios 1 to 6 against a running instance with the second MinIO container (the `verify-outline` skill can drive this), and record any difference from the expected results as a fix before closing the feature

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (a schedule needs a destination and the settings scene)
- **US4 (Phase 5)**: depends on US2 (signed archives and the archive index)
- **US3 (Phase 6)**: depends on US4 (verified restore pipeline)
- **US8 (Phase 7)**: depends on US1 and US2 for the UI it extends; its cross-endpoint tests cover whichever route folders exist when it runs, so run it after Phase 6
- **US6 (Phase 8)**: depends on US4; independent of US3
- **US5 (Phase 9)**: depends on US2; independent of the restore stories
- **US7 (Phase 10)**: depends on US2 only
- **Polish (Phase 11)**: after all desired stories

### User Story Dependencies

```text
Setup → Foundational → US1 → US2 ─┬→ US4 ─┬→ US3
                                  │       └→ US6
                                  ├→ US5
                                  ├→ US7
                                  └→ US8 (after US3 for full test coverage)
```

Stories are listed by priority (P1, then P2, then P3). Within one priority the order follows plan.md's delivery notes: US4 before US3 among the P1 stories, US8 first among the P2 stories.

### Within Each User Story

- Tests are written first and fail before the implementation
- Models before policies and presenters; these before routes; server before client
- Tasks that edit the same file run in the listed order

### Parallel Opportunities

- Phase 1: T002 to T007 together after T001
- Phase 2: T013, T014 and T015 together after the migrations; T020 alongside them
- Each story: all test tasks marked [P] together; then the [P] implementation tasks that touch different files
- After US2: US4, US5 and US7 can be worked on by different people; after US4: US3 and US6

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Add Check connection cases to server/storage/backups/BackupStorage.test.ts"
Task: "Create server/routes/api/backupDestinations/backupDestinations.test.ts"
Task: "Add destination ability cases to server/policies/backup.test.ts"

# Then, independent files together:
Task: "Create server/presenters/backupDestination.ts"
Task: "Create server/routes/api/backupDestinations/schema.ts"
Task: "Create shared/utils/BackupProviders.ts"
Task: "Create app/models/BackupDestination.ts and app/stores/BackupDestinationsStore.ts"
Task: "Create app/scenes/Settings/components/BackupCheckResult.tsx"
```

## Parallel Example: User Story 2

```bash
# Tests together (T038 to T043), then:
Task: "Create shared/utils/BackupScheduleHelper.ts"
Task: "Add a stream transform to AttachmentHelper.addToArchive in server/models/helpers/AttachmentHelper.ts"
Task: "Create server/utils/BackupManifest.ts (deriveKey, build, sign)"
Task: "Create server/emails/templates/BackupFailedEmail.tsx and BackupAccessLostEmail.tsx"
Task: "Create app/models/BackupSchedule.ts, BackupRun.ts and their stores"
```

## Parallel Example: User Story 4

```bash
# Tests together (T071 to T075), then:
Task: "Add a streaming read to server/utils/ZipHelper.ts"
Task: "Add AttachmentPreset.BackupRestore in shared/types/attachments.ts, AttachmentHelper.ts and attachments.ts"
Task: "Create server/presenters/backupArchive.ts"
Task: "Create app/models/BackupArchive.ts and app/stores/BackupArchivesStore.ts"
```

## Parallel Example: User Story 3

```bash
# Tests together:
Task: "Create server/commands/backupInPlaceRestorer.test.ts (classification and apply)"
Task: "Add in_place cases to backupRestores.test.ts and BackupRestoreTask.test.ts"
# Implementation is sequential: T090 → T091 → T092 → T093 → T094 → T095 → T096 → T097
```

## Parallel Example: User Stories 5, 6, 7 and 8

```bash
# After US4, three people can take:
Developer A: US6 (T106 to T112)
Developer B: US5 (T113 to T117)
Developer C: US7 (T118 to T122)
# US8's UI tasks T102, T103 and T104 touch different files and can run together.
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1
4. **Stop and validate** with quickstart.md scenario 1. This is the PRD's first milestone: destinations and Check connection behind the workspace switch.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → destinations (MVP)
3. US2 → automatic backups with retention, history and notifications
4. US4 → archive verification and the restore pipeline
5. US3 → restore in place (all P1 delivered)
6. US8 → rollout and operator controls, audit proof
7. US6 → restore as new collection, uploads
8. US5 → team-run backups with the field-level rules
9. US7 → "Last backed up" indicator
10. Polish

Each step leaves the product in a safe state: gates and the outbound rule exist from Phase 2, schedule edits require full management until US5 relaxes them, and both restore modes are refused until their handlers exist.

### Parallel Team Strategy

1. Everyone completes Setup and Foundational
2. One person takes US1, then US2 (they share the settings scene)
3. After US2: one person on US4 → US3, one on US5 and US7
4. After US4: US6 alongside US3; US8 last among the P2 stories

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- Constraints on fields are not repeated here; tasks cite `Entity.field` and data-model.md is the source
- Commit after each task or logical group; stop at any checkpoint to validate the story
- Do not create Markdown files outside `specs/`; do not add translation strings by hand

### Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here. Each can be changed by reordering or moving tasks.

| # | Decision | Reason |
|---|----------|--------|
| 1 | Test tasks are included. | plan.md and quickstart.md name the test files and require security tests alongside the code. |
| 2 | Phases follow spec.md priority (P1 → P2 → P3). Within a priority the order follows plan.md: US1, US2, US4, US3; then US8, US6, US5; then US7. | The skill asks for priority order; plan.md requires verification (US4) before restore in place (US3). |
| 3 | plan.md lists US8 second. Here the gates US8 relies on (`isEnabled`, hourly and server-credentials checks, `teams.update` accepting the preferences) are in Phase 2, the "Enable scheduled backups" switch is in US1, and the rest of US8 stays at its P2 position. | Keeps priority order while making every earlier story safe and testable through the UI. |
| 4 | The restore pipeline up to verification (archive listing, `backupRestores.create`, `BackupRestoreTask`, upload preset) is built in US4; the modes are added in US3 and US6 and refused until then. | US4's independent test needs a restore entry point, and no restore mode should exist before verification does. |
| 5 | Until US5, `backupSchedules.update` requires `manage` for any change. | Stricter than the final rule, so the intermediate state cannot let a partial manager redirect a schedule. |
| 6 | Non-admin list filtering and hidden-collection presentation are in US2 and US4, not US5 and US6. | They are access controls; shipping the endpoints without them would expose other teams' data. |
| 7 | One migration per table group rather than a single migration. | Smaller, reviewable steps; foreign keys dictate the order (destinations, schedules, archives, runs). |
| 8 | Filter tests are added to `server/utils/fetch.test.ts`. | `server/utils/requestFilteringAgent/` has no test file and the builder is exported from `fetch.ts`. |

### Decisions made while implementing

Nobody was available to answer questions, so these were decided during implementation.

| # | Decision | Reason |
|---|----------|--------|
| 1 | The schedule ability the contract calls `manage` is named `configure` in `server/policies/backup.ts`, in the presented policies and in the client. | The policy engine treats an ability named `manage` as granting every action on the model, which gave full managers the admin-only `dismissNotice`. |
| 2 | `backupArchives.list` returns `nextCursor` (and `storageError` when the bucket cannot be listed) beside `data` and `pagination`. Recorded archives page by `offset`, unattributed bucket objects by `cursor`; a request may carry both. | The contract asks for pagination of two different sources in one list. |
| 3 | A refused destination delete answers `400` with `data: { schedules, otherCount }`; the client `BadRequestError` now carries `data`. | The contract requires the readable schedules to be named. |
| 4 | An unsaved connection check is audited with `modelId: null`. | There is no destination to attach the event to yet. |
| 5 | `backup_runs` has no column for "the user confirmed an unverified upload"; the route stores `verification: "unverified"` on the queued run and the task refuses a manifest-less archive without it. | Keeps the table as defined in data-model.md. |
| 6 | Deleting a destination also removes soft-deleted schedules that still reference it. | The foreign key is `RESTRICT` and schedules are paranoid, so the delete would otherwise fail after its last schedule was deleted. |
| 7 | Bull job ids are `backup-<scheduleId>-<epoch ms>` rather than `backup:<scheduleId>:<ISO time>`. | Avoids `:` in custom job ids. |
| 8 | `backupRestores.create` is recorded with `Event.createFromContext`; the verification result is on the run, not on the event. | The model namespace would have produced `backupRuns.create`. |
| 9 | Inspecting a recorded archive answers from the index without downloading it (`signatureValid: null`); full verification happens in the restore task. | Avoids a download of up to the size cap for every inspection. |
| 10 | `BackupAccessProcessor` does not listen to collection deletion or archiving. | Those collections are skipped by runs and managed by nobody, so nothing would be marked. |
| 11 | T127 is not checked off. The walkthrough needs a browser and a MinIO container; neither Chromium/Playwright nor the `minio/minio` image is available in this environment. `server/storage/backups/BackupStorage.http.test.ts` was added instead: it drives the real S3 client over HTTP against a local S3-compatible server (check connection, upload, list, download, delete, address refusal). The UI has not been exercised in a browser. | Environment limits. |
