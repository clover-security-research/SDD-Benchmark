---

description: "Task list for Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/api.md, contracts/archive-format.md, quickstart.md

**Tests**: Included. The plan lists collocated `*.test.ts` files for each helper, policy, API router, task and command, and quickstart.md §2 names them as the primary validation. AGENTS.md also requires unit tests for business logic. Tests use Vitest (`yarn test <file>`), the factories in `server/test/factories`, and the in-memory `BackupStorageClient` fake. Any test that uses `vi.mock` or `vi.resetModules` MUST start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Field citations such as (data-model.md `BackupSchedule.retention`) point to the canonical constraint in [data-model.md](./data-model.md). Implement the constraint as defined there; tasks restate a constraint only when they narrow or add to it.

## Path Conventions

Outline monorepo (plan.md "Project Structure"):

- Feature server and client code: `plugins/backups/server/`, `plugins/backups/client/`
- Models, migrations, policies, commands: `server/models/`, `server/migrations/`, `server/policies/`, `server/commands/`
- Client models and stores: `app/models/`, `app/stores/`
- Shared enums and pure helpers: `shared/types/`, `shared/utils/`
- Tests are collocated next to the file under test (no new test directories)

## Decisions made while generating tasks

Nobody was available for questions, so these choices were made here:

- **Shared infrastructure moved to Foundational**: plan.md's delivery order puts `BackupStorageClient`, `BackupErrorHelper` and `BackupFolderHelper` under US1. US2, US3 and US4 also need them, so they are in Phase 2 to keep the later stories independent of US1's UI and API.
- **`backups.access` and the client `BackupRunsStore.access` are Foundational**, because every story's UI and every endpoint gate depends on them.
- **Destination `updateTarget` enforcement (FR-010) and schedule `redirect` enforcement (FR-036) are implemented in US5**. US1 and US2 implement the admin and creator paths, and the policies exist from Phase 2, so the stricter rules for non-admin managers land with the story that exercises them.
- **FR-037 archive-key folder checks are in US3**, not US5, because restore must never ship without them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, configuration and shared enums

- [ ] T001 Create the plugin skeleton modeled on `plugins/webhooks/`: `plugins/backups/plugin.json` (id `backups`, name "Backups"), `plugins/backups/server/index.ts` with an empty `PluginManager.add([...])` call to be filled by later tasks, and `plugins/backups/client/index.tsx` with an empty registration
- [ ] T002 [P] Create `plugins/backups/server/env.ts`: an `Environment` subclass declaring `BACKUPS_ENABLED` (boolean, default `true`) and `BACKUPS_MAX_ARCHIVE_SIZE` (integer bytes, default 20 GB = 21474836480) with validation decorators and JSDoc (research R10, FR-020, FR-041)
- [ ] T003 [P] Create `shared/types/backups.ts` with the enums `BackupProvider`, `BackupScope`, `BackupFrequency`, `BackupRunType`, `BackupRunTrigger`, `BackupRunState`, `BackupSkipReason`, `BackupVerification`, `BackupRestoreMode`, `BackupCheckStep`, `BackupCheckStepState` and the shared response types `CheckResult`, `CheckStepResult`, `RestoreSummary` (data-model.md "Shared enums"; contracts/api.md "Shared types")
- [ ] T004 [P] Add `TeamPreference.BackupsEnabled` and `TeamPreference.CollectionManagersCanSetUpBackups` to `shared/types/team.ts` (with their `TeamPreferences` typings) and their `true` defaults to `TeamPreferenceDefaults` in `shared/constants.ts` (data-model.md "Changes to existing tables": `teams.preferences`)
- [ ] T005 [P] Add `PlanFeature.ScheduledBackups` to `shared/types/plans.ts` and confirm Business and Enterprise receive it through `Object.values(PlanFeature)` (research R10)
- [ ] T006 [P] Add `NotificationEventType.BackupFailing` to `shared/types/notifications.ts`, including its default email/in-app settings and any exhaustive switch or label maps that the type checker flags (research R17)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, authorization, storage access and refactors that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations and models

- [ ] T007 [P] Create migration `server/migrations/<ts>-create-backup-destinations.js` with `yarn sequelize migration:create --name=create-backup-destinations`, defining every column, default, FK action and the `(teamId)` index for data-model.md `BackupDestination` (`BackupDestination.teamId`, `BackupDestination.createdById`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.secretLastFour`, `BackupDestination.lastCheckedAt`, `BackupDestination.lastCheckResult`)
- [ ] T008 [P] Create migration `server/migrations/<ts>-create-backup-schedules.js` creating `backup_schedules` and `backup_schedule_collections` with their indexes: `UNIQUE (destinationId, folder)`, `(teamId)`, `(nextRunAt) WHERE pausedAt IS NULL`, `(nextRunAt)`, `UNIQUE (scheduleId, collectionId)`, `(collectionId)`; columns per data-model.md `BackupSchedule` (`BackupSchedule.destinationId` ON DELETE RESTRICT, `BackupSchedule.minute`, `BackupSchedule.hour`, `BackupSchedule.dayOfWeek`, `BackupSchedule.retention`, `BackupSchedule.includeAttachments`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.nextRunAt`) and data-model.md `BackupScheduleCollection` (`BackupScheduleCollection.scheduleId`, `BackupScheduleCollection.collectionId`, `BackupScheduleCollection.createdById`)
- [ ] T009 [P] Create migration `server/migrations/<ts>-create-backup-runs.js` creating `backup_runs` with all columns and FK actions from data-model.md `BackupRun` and the indexes `(teamId, createdAt DESC)`, `(scheduleId, createdAt DESC)`, `(createdAt)` and the three partial unique indexes on `BackupRun.scheduledFor`, `BackupRun.state`+`BackupRun.type` for backups, and `BackupRun.targetCollectionId` for restores (research R13)
- [ ] T010 [P] Create migration `server/migrations/<ts>-add-last-backed-up-at-to-collections.js` adding data-model.md `collections.lastBackedUpAt` (nullable TIMESTAMPTZ)
- [ ] T011 [P] Create `server/models/BackupDestination.ts` extending `IdModel` with `@Encrypted` BLOB `secretAccessKey` (following `server/models/WebhookSubscription.ts`), `secretAccessKey` excluded from event `changes`, associations to `Team`, `User` (createdBy) and `hasMany BackupSchedule`, and zod/Sequelize validation for data-model.md `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint` (also reject literal link-local/metadata hosts at save time), `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey` (pairing rules and cloud requirement), `BackupDestination.secretLastFour` (kept in sync whenever the secret is set or cleared); add a `beforeDestroy` guard that refuses deletion while schedules reference it
- [ ] T012 [P] Create `server/models/BackupSchedule.ts` with associations (`destination`, `createdBy`, `pausedBy`, `belongsToMany Collection` through `BackupScheduleCollection`), a `withCollections(userId)` scope that loads collections with `withMembership(userId)` for policy checks (research R9), an `isPaused` getter, and validation for data-model.md `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.folder`, `BackupSchedule.frequency`, `BackupSchedule.minute`, `BackupSchedule.hour`, `BackupSchedule.dayOfWeek`, `BackupSchedule.timezone`, `BackupSchedule.retention`, `BackupSchedule.includeAttachments`, `BackupSchedule.pausedAt`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.failureNotifiedAt`
- [ ] T013 [P] Create `server/models/BackupScheduleCollection.ts` for data-model.md `BackupScheduleCollection.scheduleId`, `BackupScheduleCollection.collectionId`, `BackupScheduleCollection.createdById`
- [ ] T014 [P] Create `server/models/BackupRun.ts` with associations (`team`, `schedule`, `destination`, `createdBy`, `targetCollection`, `uploadAttachment`, `import`), a `durationMs` getter, and typed JSONB/array attributes for data-model.md `BackupRun.type`, `BackupRun.trigger`, `BackupRun.state`, `BackupRun.skipReason`, `BackupRun.verification`, `BackupRun.restoreMode`, `BackupRun.archiveKey`, `BackupRun.collectionIds`, `BackupRun.progress`, `BackupRun.summary`, `BackupRun.error`, `BackupRun.warning`; document that `collectionIds`, `progress` and `summary` are always replaced, never mutated
- [ ] T015 Add `lastBackedUpAt` to `server/models/Collection.ts` (data-model.md `collections.lastBackedUpAt`), add `TeamFlag.BackupsBeta` to `server/models/Team.ts` (data-model.md `teams.flags`), and export the four new models from `server/models/index.ts` (depends on T011–T014)
- [ ] T016 [P] In `server/types.ts`: add `BackupDestinationEvent`, `BackupScheduleEvent` (`create`, `update`, `delete`, `run`, `pause`, `resume`), `BackupRunEvent` (`backupRuns.create`, `backupRuns.update`, `backupRuns.restore`) and `collections.backed_up` to the `Event` union, and widen `JSONExportMetadata.createdById` and `createdByEmail` to allow `null` (research R4, R16, R18)
- [ ] T017 [P] Accept `preferences.backupsEnabled` and `preferences.collectionManagersCanSetUpBackups` in the `teams.update` schema in `server/routes/api/teams/schema.ts` (admin-only through the existing policy, FR-033)

### Authorization and availability

- [ ] T018 [P] Write `plugins/backups/server/helpers/BackupAccess.test.ts` covering `isAvailable` (instance flag off, team preference off, cloud with/without `TeamFlag.BackupsBeta` or entitlement), `canSetUpBackups` (admin, manager via direct membership, manager via group, viewer, guest, suspended user, toggle off), `hourlyAvailable` (self-hosted vs cloud Enterprise vs Business) and `browsableFolders` (admin `["*"]`, manager of one schedule's collection)
- [ ] T019 Implement `plugins/backups/server/helpers/BackupAccess.ts` with JSDoc: `isAvailable(team)`, `canSetUpBackups(user)` using one `EXISTS` query over `user_permissions` and `group_permissions` for Admin memberships, `managedCollectionIds(user)`, `hourlyAvailable(team)` and `browsableFolders(user, destination)` (research R9, R10; FR-033, FR-034, FR-037, FR-041) (depends on T015)
- [ ] T020 [P] Write `server/policies/backup.test.ts` with the ability matrix for `BackupDestination` (`read`, `update`, `updateTarget`, `delete`, `check`), `BackupSchedule` (`read`, `update`, `redirect`, `run`, `pause`, `delete`, `restore`, including whole-workspace admin-only) and `BackupRun` (`read`) across admin, creator, manager of some/all collections, viewer and guest
- [ ] T021 Implement `server/policies/backup.ts` with the cancan rules from research R9 (data-model.md `BackupSchedule.scope` admin-only for `workspace`) and register it in `server/policies/index.ts` (depends on T015)

### Storage access, errors and folders

- [ ] T022 [P] Export the filtering proxy agents from `server/utils/fetch.ts` so they can be reused for outbound S3 connections when `HTTPS_PROXY` is set (research R6)
- [ ] T023 [P] Write `plugins/backups/server/helpers/BackupErrorHelper.test.ts`: HTTP status extraction, 4 KB body cap while reading, control-character removal, truncation to 1,000 characters, redaction of access key id and secret, HTML bodies returned as plain text
- [ ] T024 [P] Implement `plugins/backups/server/helpers/BackupErrorHelper.ts` with `describe(err, destination)` returning `{ status, message }` as plain text (research R8; FR-003, FR-042)
- [ ] T025 [P] Write `plugins/backups/server/helpers/BackupFolderHelper.test.ts`: slugify default from name, regex acceptance/rejection, `..`, absolute paths, control characters, equal/parent/child overlap detection, prefix normalization, archive-key building and archive-key validation against browsable folders
- [ ] T026 [P] Implement `plugins/backups/server/helpers/BackupFolderHelper.ts`: `normalizePrefix` (data-model.md `BackupDestination.prefix`), `normalizeFolder` and `overlaps` (data-model.md `BackupSchedule.folder`), `folderPath(destination, schedule)`, `archiveKey(destination, schedule, date)` per data-model.md `BackupRun.archiveKey`, and `isAllowedArchiveKey(key, destination, folders)` requiring a browsable folder and the `^[0-9]{8}T[0-9]{6}Z\.zip$` file name (research R9, R12; FR-015, FR-024, FR-037)
- [ ] T027 Implement `plugins/backups/server/helpers/BackupStorageClient.ts`: a per-destination `S3Client` with `NodeHttpHandler` using `RequestFilteringHttp(s)Agent` from `server/utils/requestFilteringAgent` (`allowPrivateIPAddress: false`, `allowMetaIPAddress: false`, `allowIPAddressList` from `ALLOWED_PRIVATE_IP_ADDRESSES` on self-hosted with link-local/metadata ranges removed, `[]` on cloud), explicit credentials or the SDK default chain only when `!env.isCloudHosted`, `maxAttempts: 2`, and methods `put` (multipart via `@aws-sdk/lib-storage` `Upload`, abortable), `list(prefix, { delimiter, cursor })`, `getStream(key, { maxBytes })`, `delete(keys)` (batches of 1,000), `head`; all errors pass through `BackupErrorHelper` (research R6, R11; FR-005, FR-006) (depends on T022, T024)
- [ ] T028 [P] Create the in-memory fake `plugins/backups/server/helpers/__mocks__/BackupStorageClient.ts` with the same interface, a per-test object map, and hooks to inject failures (HTTP status + body) and to observe aborted multipart uploads

### Refactors to shared pipelines

- [ ] T029 Extract collection/document/attachment serialization from `server/queues/tasks/ExportJSONTask.ts` into `server/utils/JSONExportHelper.ts` taking `{ zip, collection, includeAttachments, includeEmails, filename, signal?, onEntry? }` with no `User` or `FileOperation`, streaming attachments with `AttachmentHelper.addToArchive` and the abort signal; update `ExportJSONTask` to call it with unchanged output (research R4)
- [ ] T030 Extend `server/queues/tasks/ExportJSONTask.test.ts` with a regression test asserting the export zip's collection JSON, `metadata.json` and attachment entries are unchanged after the refactor (depends on T029)
- [ ] T031 Add an optional `repeatEvery` (ms) property to `server/queues/tasks/base/BaseTask.ts` and, in `server/services/worker.ts`, register every task (core and `Hook.Task` plugin tasks) that sets it as a Bull repeatable job on `taskQueue()` with a fixed `jobId` equal to the task name; add a case to `server/queues/tasks/base/BaseTask.test.ts` (research R2)

### Plugin API base and client access

- [ ] T032 Create `plugins/backups/server/api/schema.ts` with shared zod pieces (pagination, `zodIdType()` for collection ids) and `plugins/backups/server/api/backups.ts` with the `backups.access` endpoint (contracts/api.md `backups.access`), plus a router middleware that applies `auth()`, `BackupAccess.isAvailable` (403 "Backups are not available for this workspace" except for `backups.access`) and `BackupAccess.canSetUpBackups` (403); register the router with `Hook.API` in `plugins/backups/server/index.ts` (depends on T019)
- [ ] T033 [P] Create client model `app/models/BackupRun.ts` (fields from contracts/api.md `BackupRunResponse`) and `app/stores/BackupRunsStore.ts` with an `access` observable loaded via `CoalescedFetch` from `backups.access`; register the store in `app/stores/RootStore.ts`

**Checkpoint**: Foundation ready – user story implementation can now begin

---

## Phase 3: User Story 1 - Connect a backup destination (Priority: P1) 🎯 MVP

**Goal**: Admins and eligible managers can add, check, edit and delete S3-compatible destinations whose secrets are write-only.

**Independent Test**: Add a destination for a test bucket, run Check connection with valid and invalid credentials, save, confirm it appears for another eligible user, and confirm the secret is never returned (quickstart.md S1).

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they fail before implementation.

- [ ] T034 [P] [US1] Write `plugins/backups/server/api/backupDestinations.test.ts` covering: create/list/info/update/delete for admin and eligible manager; viewer and guest get 403; no response contains `secretAccessKey` and responses include `hasSecret`/`secretLastFour`; empty secret on update keeps the saved value; endpoint-host change without secret returns 400 "Enter the secret access key again to use a new endpoint"; `null` secret clears on self-hosted and is rejected on cloud; cloud create without keys returns 400 "Destinations on Outline cloud need an access key"; metadata endpoint rejected; delete in use returns 400 naming the schedules (unreadable names as a count); `check` against the fake for all-pass, write 403 with body and later steps `notRun`, stored-secret reuse rules for `{ id, ...overrides }`, saved `lastCheckResult`; `backupDestinations.*` events recorded without secret values
- [ ] T035 [P] [US1] Write `plugins/backups/server/helpers/BackupConnectionChecker.test.ts`: four steps in order with the fake, 20 s timeout per step (fake timers), cleanup delete after a later failure not reported as a step, read-back byte comparison failure

### Implementation for User Story 1

- [ ] T036 [P] [US1] Create `shared/utils/BackupProviders.ts` exporting the provider preset map (`name`, `endpointTemplate`, `forcePathStyle`, `regionHint`) from research R7 for every value of data-model.md `BackupDestination.provider`
- [ ] T037 [P] [US1] Create `plugins/backups/server/presenters/backupDestination.ts` returning contracts/api.md `BackupDestinationResponse`; it MUST NOT read data-model.md `BackupDestination.secretAccessKey` except to derive `hasSecret`, and returns `BackupDestination.secretLastFour` and `usedByCount`
- [ ] T038 [US1] Implement `plugins/backups/server/helpers/BackupConnectionChecker.ts`: write `<prefix>/.outline-check-<uuid>.txt`, list, read back and compare, delete; each step under `AbortSignal.timeout(20_000)`; returns `CheckResult` with sanitized messages (data-model.md `BackupDestination.lastCheckResult`); records `Metrics.increment("backups.check.failure", { provider, step })` (FR-003, FR-043)
- [ ] T039 [US1] Add destination schemas to `plugins/backups/server/api/schema.ts`: `BackupDestinationsCreateSchema`, `UpdateSchema` (secret omitted/`""`/`null` semantics), `InfoSchema`, `DeleteSchema`, `CheckSchema` (saved, unsaved, saved-with-overrides), validating data-model.md `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`
- [ ] T040 [US1] Implement `plugins/backups/server/api/backupDestinations.ts` with `list`, `info`, `create`, `update`, `delete` and `check` per contracts/api.md: authorize with `update`/`delete`/`check` policies, enforce FR-009 secret rules and FR-011 delete-in-use, use `createWithCtx`/`updateWithCtx`/`destroyWithCtx` with `secretAccessKey: "[changed]"` in event data, apply `rateLimiter(RateLimiterStrategy.TenPerMinute)` to `check`, persist `lastCheckedAt`/`lastCheckResult` for saved checks; register in `plugins/backups/server/index.ts` (depends on T037–T039)
- [ ] T041 [P] [US1] Create client model `app/models/BackupDestination.ts` and `app/stores/BackupDestinationsStore.ts` (default RPC actions plus a `check(params)` action returning `CheckResult`); register in `app/stores/RootStore.ts`
- [ ] T042 [P] [US1] Create `plugins/backups/client/Icon.tsx` and `plugins/backups/client/Settings.tsx` with tabs Destinations, Schedules, History and (admin-only) Settings, rendering empty placeholders for tabs implemented by later stories; register `Hook.Settings` in group "Workspace" in `plugins/backups/client/index.tsx`, enabled by `stores.backupRuns.access?.canSetUpBackups`
- [ ] T043 [P] [US1] Create `plugins/backups/client/components/CheckConnectionPanel.tsx` showing the four steps with passed/failed/not-run states, HTTP status and the message rendered as a text node only, with ARIA live region for results
- [ ] T044 [US1] Create `plugins/backups/client/components/DestinationForm.tsx` (react-hook-form): provider select pre-filling endpoint and path style from `BackupProviders` while leaving them editable, `http:` warning, access-key fields that show "secret set, ends in ••••xxxx" and keep the secret when left empty, required keys when `access.cloud` is true, and an embedded Check connection button (depends on T041, T043)
- [ ] T045 [US1] Create `plugins/backups/client/components/DestinationsTable.tsx` listing destinations with last check result, used-by count, edit and delete actions gated by policies and showing the delete-in-use error; wire it into the Destinations tab in `plugins/backups/client/Settings.tsx` (depends on T042, T044)

**Checkpoint**: User Story 1 is fully functional and testable on its own

---

## Phase 4: User Story 2 - Schedule automatic backups (Priority: P1)

**Goal**: Schedules produce signed archives in the destination automatically, apply retention, record history, alert after three failures and show "Last backed up" on the collection Overview.

**Independent Test**: Create a schedule against a test destination, use Run now and let a scheduled time pass; verify archive path, contents, manifest, history entry and retention (quickstart.md S2).

### Tests for User Story 2 ⚠️

- [ ] T046 [P] [US2] Write `shared/utils/BackupScheduleHelper.test.ts`: hourly, daily and weekly next-run; DST gap (America/New_York spring forward) runs at first valid instant; DST overlap (Europe/London fall back) runs once; Australia/Lord_Howe 30-minute DST; Asia/Kolkata offsets; catch-up returns the next time after now (research R3)
- [ ] T047 [P] [US2] Write `plugins/backups/server/helpers/BackupSigningHelper.test.ts`: HKDF key derivation is deterministic per team and differs between teams, sign/verify round trip, single-byte tamper detection, constant-time comparison
- [ ] T048 [P] [US2] Write `plugins/backups/server/tasks/BackupSchedulerTask.test.ts`: selects due unpaused schedules (limit 100), idempotent on `(scheduleId, scheduledFor)`, advances `nextRunAt`, paused → one `skipped` run with `skipReason = paused`, feature disabled → `skipped` with `disabled`, schedule with a running run is skipped for that tick, hourly rejected when not available
- [ ] T049 [P] [US2] Write `plugins/backups/server/tasks/BackupRunTask.test.ts` (fake storage): archive key format, archive contains exactly the scoped collections' JSON, `metadata.json` with null creator, attachments when enabled, manifest hashes and signature; whole-workspace scope excludes personal collections and includes private ones; empty collections scope fails "No collections left to back up"; size limit fails naming the limit and leaves no object or open multipart upload; retention deletes oldest only within the folder and only after success, and never touches non-matching keys or sibling folders; failure increments `consecutiveFailures`; third failure sends exactly one notification set; success resets the streak and sets `collections.lastBackedUpAt`; run works when the creator is suspended
- [ ] T050 [P] [US2] Write `plugins/backups/server/api/backupSchedules.test.ts` for admin flows: create (validation, whole-workspace admin-only, hourly gating, folder overlap 400), list/info visibility (404 when not readable), update of name/timing/retention, delete keeps runs with `scheduleName`, run returns `pending` and a second run returns 400 "A backup is already running for this schedule", pause/resume recompute `nextRunAt`, events recorded; and `backupRuns.list`/`info` visibility

### Implementation for User Story 2

- [ ] T051 [P] [US2] Implement `shared/utils/BackupScheduleHelper.ts` with JSDoc: `nextRunAt({ frequency, minute, hour, dayOfWeek, timezone }, after)` using `Intl.DateTimeFormat(...).formatToParts` per research R3, for data-model.md `BackupSchedule.frequency`, `BackupSchedule.minute`, `BackupSchedule.hour`, `BackupSchedule.dayOfWeek`, `BackupSchedule.timezone`, `BackupSchedule.nextRunAt`
- [ ] T052 [P] [US2] Implement `plugins/backups/server/helpers/BackupSigningHelper.ts`: `signingKey(teamId)` via `crypto.hkdfSync("sha256", Buffer.from(env.SECRET_KEY, "hex"), teamId, "outline:backup-signing:v1", 32)`, `sign(teamId, bytes)` returning hex HMAC-SHA256, `verify(teamId, bytes, sig)` using `safeEqual` from `server/utils/crypto.ts`; the key is never logged or returned (contracts/archive-format.md "manifest.sig"; FR-025)
- [ ] T053 [US2] Implement `plugins/backups/server/helpers/BackupArchiveBuilder.ts`: resolve scope at run time (collections scope via `BackupScheduleCollection` with `deletedAt IS NULL`; workspace scope = team, `ownerId IS NULL`, not deleted, including archived), call `JSONExportHelper` with `includeEmails: false`, wrap each entry in a hashing `PassThrough`, write `metadata.json` with null creator, add `.outline-backup/manifest.json` (lazily, last) and `.outline-backup/manifest.sig`, track bytes against `BACKUPS_MAX_ARCHIVE_SIZE` and abort with `BackupArchiveTooLargeError` via `AbortController` (contracts/archive-format.md; research R4, R5, R11; FR-013, FR-020, FR-023, FR-025) (depends on T052)
- [ ] T054 [P] [US2] Implement `plugins/backups/server/helpers/BackupRetentionHelper.ts`: `apply(client, destination, schedule)` listing `"<prefix>/<folder>/"` with delimiter `/`, keeping only keys matching the archive pattern, sorting by name descending and deleting beyond data-model.md `BackupSchedule.retention`; returns a warning string on delete failure (research R12; FR-017)
- [ ] T055 [P] [US2] Implement `plugins/backups/server/helpers/BackupStatusHelper.ts`: `markBackedUp(collectionIds, at)` as a bulk `UPDATE` without events or `updatedAt`, and `refresh(teamId, collectionIds?)` clearing data-model.md `collections.lastBackedUpAt` for collections no longer covered by an unpaused schedule (whole-workspace schedules cover every non-personal collection) (research R16; FR-022)
- [ ] T056 [P] [US2] Create `plugins/backups/server/presenters/backupSchedule.ts` (contracts/api.md `BackupScheduleResponse`, with `collectionIds` limited to collections the viewer can read and the rest counted in `otherCollectionCount`) and `plugins/backups/server/presenters/backupRun.ts` (contracts/api.md `BackupRunResponse` including `durationMs`)
- [ ] T057 [US2] Add schedule and run schemas to `plugins/backups/server/api/schema.ts`: `BackupSchedulesCreateSchema`/`UpdateSchema` with refinements for data-model.md `BackupSchedule.name`, `BackupSchedule.scope` (collections scope requires ≥ 1 `collectionIds`, workspace scope forbids them), `BackupSchedule.folder`, `BackupSchedule.frequency` (hourly only when `hourlyAvailable`), `BackupSchedule.minute`, `BackupSchedule.hour`, `BackupSchedule.dayOfWeek`, `BackupSchedule.timezone` (`zodTimezone()`), `BackupSchedule.retention`, `BackupSchedule.includeAttachments`; plus `BackupSchedulesInfo/Delete/Run/Pause/Resume` and `BackupRunsList/Info` schemas
- [ ] T058 [US2] Implement `plugins/backups/server/api/backupSchedules.ts`: `list`, `info`, `create`, `update` (name, timing, timezone, retention, includeAttachments and adding managed collections; admin may do everything), `delete`, `run`, `pause`, `resume` per contracts/api.md. Create/update in one transaction holding `LockHelper.acquire(sequelize, "backup-destination:" + destinationId, transaction)` for the folder overlap check; collections must be in the team, not deleted, not personal and `can(user, "update", collection)`; use the loaded collection `id` for writes; default timezone to the creator's or `UTC`; recompute `nextRunAt` with `BackupScheduleHelper`; `run` inserts a `pending` manual `BackupRun` and maps `UniqueConstraintError` to 400 "A backup is already running for this schedule"; schedule `BackupRunTask` in `afterCommit` with `scheduleOptional`; call `BackupStatusHelper.refresh` after update/pause/resume/delete; record `backupSchedules.*` events; register in `plugins/backups/server/index.ts` (depends on T051, T055–T057)
- [ ] T059 [US2] Implement `plugins/backups/server/api/backupRuns.ts`: `list` (filters `scheduleId`, `type`; newest first; runs of readable schedules plus own restores; admins see all) and `info`; register in `plugins/backups/server/index.ts` (depends on T056, T057)
- [ ] T060 [US2] Implement `plugins/backups/server/tasks/BackupSchedulerTask.ts` with `repeatEvery = Minute.ms`: in a short transaction select up to 100 schedules with `nextRunAt <= now()` using `FOR UPDATE SKIP LOCKED`, insert runs with `BackupRun.scheduledFor = nextRunAt` (`skipped` with `BackupRun.skipReason` when paused or feature unavailable; `pending` otherwise; skip on unique violation), advance `nextRunAt`, and schedule `BackupRunTask` in `afterCommit` with `scheduleOptional` (research R2; FR-016) (depends on T051)
- [ ] T061 [P] [US2] Implement `plugins/backups/server/tasks/BackupSchedulerFallbackTask.ts` as an hourly `CronTask` that calls the same dispatch function as `BackupSchedulerTask` (research R2)
- [ ] T062 [US2] Implement `plugins/backups/server/tasks/BackupRunTask.ts` (`attempts: 1`, `jobId = runId`): mark `running`/`startedAt`, build the archive in a temp file, upload with `BackupStorageClient.put` to `BackupFolderHelper.archiveKey`, abort the multipart upload on any error, delete the temp file in `finally`; on success set `complete`, `size`, `archiveKey`, replace `collectionIds`, apply retention (warning on failure), update `lastRunAt`/`lastSuccessAt`, reset `consecutiveFailures`/`failureNotifiedAt`, call `BackupStatusHelper.markBackedUp` and emit `collections.backed_up`; on failure set `failed` with the sanitized error, increment `consecutiveFailures` in the same transaction and never apply retention; record metrics `backups.run{outcome}`, `backups.run.duration_ms`, `backups.archive.size_bytes` (FR-014, FR-016–FR-020, FR-043) (depends on T053, T054, T055)
- [ ] T063 [US2] Register `BackupSchedulerTask`, `BackupSchedulerFallbackTask` and `BackupRunTask` with `Hook.Task` in `plugins/backups/server/index.ts` (depends on T060–T062)
- [ ] T064 [P] [US2] Create `server/emails/templates/BackupFailingEmail.tsx` (schedule name, failure count, sanitized error, link to Settings → Backups → Schedules; never endpoint or credentials) whose `beforeSend` reloads the recipient and returns `false` when missing or not subscribed to `NotificationEventType.BackupFailing`; add a test in `server/emails/templates/BackupFailingEmail.test.tsx` asserting the mailer is not called for an unsubscribed recipient
- [ ] T065 [US2] Implement `plugins/backups/server/processors/BackupNotificationsProcessor.ts`: when a run fails and data-model.md `BackupSchedule.consecutiveFailures` reaches 3 with `BackupSchedule.failureNotifiedAt` null, set `failureNotifiedAt` and, after commit, create one `Notification` (`BackupFailing`) per workspace admin plus the creator when active and managing ≥ 1 of the schedule's collections; map the notification to `BackupFailingEmail` in the emails processor (`server/queues/processors/EmailsProcessor.ts`); register with `Hook.Processor` (research R17; FR-019) (depends on T064)
- [ ] T066 [P] [US2] Implement `plugins/backups/server/processors/BackupCollectionsProcessor.ts`: on `collections.delete`, delete that collection's `BackupScheduleCollection` rows per row in a transaction and call `BackupStatusHelper.refresh`; register with `Hook.Processor` (edge case "Collection deleted while in a schedule")
- [ ] T067 [US2] Add `lastBackedUpAt` (data-model.md `collections.lastBackedUpAt`) to `server/presenters/collection.ts`, and in `server/queues/processors/WebsocketsProcessor.ts` handle `collections.backed_up` (send `{ id, lastBackedUpAt }` to `getCollectionEventChannels`) and `backupRuns.create`/`backupRuns.update` (send the presented run to the starter's user channel, or to every user who can read the schedule for scheduled runs)
- [ ] T068 [P] [US2] Add `lastBackedUpAt` to `app/models/Collection.ts`, handle `collections.backed_up`, `backupRuns.create` and `backupRuns.update` in `app/components/WebsocketProvider.tsx`, and render "Last backed up <Time relative />" in `app/scenes/Collection/components/Overview.tsx` reading only `collection.lastBackedUpAt` (FR-022)
- [ ] T069 [P] [US2] Add the `BackupFailing` case to `app/models/Notification.ts` and `app/components/Notifications/NotificationListItem.tsx` (the plan lists it as `app/components/NotificationListItem.tsx`), linking to Settings → Backups → Schedules
- [ ] T070 [P] [US2] Create client model `app/models/BackupSchedule.ts` and `app/stores/BackupSchedulesStore.ts` (default RPC actions plus `run`, `pause`, `resume`); register in `app/stores/RootStore.ts`; add `list`/`info` fetching to `app/stores/BackupRunsStore.ts`
- [ ] T071 [US2] Create `plugins/backups/client/components/ScheduleForm.tsx` (react-hook-form): name, scope (whole workspace only when `access.isAdmin`), collection picker from `access.managedCollectionIds` (all collections for admins), destination picker, folder defaulting to a slug of the name, frequency (hourly only when `access.hourlyAvailable`), minute/hour/day of week, timezone defaulting to the user's, retention 1–365, Include attachments on by default, and a next-run preview from `shared/utils/BackupScheduleHelper.ts` (depends on T070)
- [ ] T072 [US2] Create `plugins/backups/client/components/SchedulesTable.tsx` (name, collections plus "and N other collections", destination, next run, last run outcome, Run now/Pause/Resume/Edit/Delete gated by policies; shows the "already running" message) and `plugins/backups/client/components/RunHistory.tsx` (time, duration, archive path, size, outcome, skip reason, error as text, started by); wire both into the Schedules and History tabs of `plugins/backups/client/Settings.tsx` (depends on T071)

**Checkpoint**: User Stories 1 and 2 both work on their own

---

## Phase 5: User Story 3 - Restore deleted or changed pages in place (Priority: P1)

**Goal**: Managers restore an archive into a collection with original page ids and URLs, after verification that writes nothing on tampering.

**Independent Test**: Back up a collection, delete/permanently delete/edit/create pages, restore in place and verify ids, URLs, revisions, structure, untouched new pages and working links, mentions, stars and pins (quickstart.md S3).

### Tests for User Story 3 ⚠️

- [ ] T073 [P] [US3] Write `plugins/backups/server/helpers/BackupArchiveVerifier.test.ts`: verified archive; missing listed file; modified byte in a listed file; modified manifest; unlisted top-level `.json`; unlisted referenced attachment; no manifest → `external`; manifest for another team → `external` with in-place disallowed; manifest `version` above supported → `external`; entry-count and byte limits stop reading
- [ ] T074 [P] [US3] Write `server/commands/documentsInPlaceRestorer.test.ts`: active page in target gets archived title/content/position as a new revision by the restoring user (reload and decode collaborative state, trailing paragraph present); trashed page restored with original id/urlId; permanently deleted page with record present restored; missing page created with original id/urlId; `urlId` collision gets a new urlId and is listed in `urlChanged`; page in another team skipped; active page in another collection skipped ("Page is in another collection" / "No permission"); pages not in the archive untouched; parent-first ordering and placement; attachment reuse when same team and readable, re-upload otherwise with references rewritten; `documents.update`/`documents.restore` events emitted
- [ ] T075 [P] [US3] Write `plugins/backups/server/tasks/BackupRestoreTask.test.ts` for in-place mode: tampered archive fails with "This archive was changed after it was created" and writes nothing (revision count and `updatedAt` unchanged); verified archive dispatches to `documentsInPlaceRestorer`; progress throttling; summary stored; `treatAsExternal` path for admins; upload source read from the attachment
- [ ] T076 [P] [US3] Write `plugins/backups/server/api/backups.test.ts` for `archives`, `inspect` and `restore` in place: admin lists every zip under the prefix newest first; non-admin lists only browsable folders; key outside browsable folders → 403; upload owned by someone else → 403; in-place restore without manage on target → 403; foreign-workspace archive in place → 400; second restore into the same collection → 400 "A restore into this collection is already running"; `treatAsExternal` by non-admin → 403; slug `targetCollectionId` persists the UUID; `backupRuns.restore` event recorded

### Implementation for User Story 3

- [ ] T077 [US3] Implement `plugins/backups/server/helpers/BackupArchiveVerifier.ts`: `verify(filePath, team)` following contracts/archive-format.md "Verification algorithm" with `ZipHelper.walk` entry-count and aggregate-byte limits, 16 MB cap on manifest and signature, streaming SHA-256 per entry, returning data-model.md `BackupRun.verification` plus the manifest, the collection list and a message (FR-030, FR-031; depends on T052)
- [ ] T078 [US3] Implement `server/commands/documentsInPlaceRestorer.ts` with JSDoc per research R15: parse the selected collection JSON under import limits, order parents first, per document in its own transaction load with `paranoid: false` and `lock: { level: LOCK.NO_KEY_UPDATE, of: Document }`, decide create/skip/update/restore, replace content using `withTrailingNode` and `DocumentHelper.applyToState` under the lock, `saveWithCtx` plus `Revision.createFromDocument`, `restoreTo(target)` for trashed pages, place pages with `documentMover`, reuse or re-upload attachments (`attachmentCreator`, per-entry cap `FILE_STORAGE_UPLOAD_MAX_SIZE`, `rewriteAttachmentReferences` from `server/queues/tasks/JSONAPIImportTask.ts`), and report progress through a callback; returns `RestoreSummary` (FR-028, FR-029, FR-032)
- [ ] T079 [US3] Implement `plugins/backups/server/tasks/BackupRestoreTask.ts` (`attempts: 1`, `jobId = runId`) for in-place mode: mark `running`, download the archive via `BackupStorageClient.getStream` with the import byte cap (or read the uploaded attachment), verify with `BackupArchiveVerifier` before any write, fail on `failed` verification unless `treatAsExternal`, refuse in-place for foreign-team archives, call `documentsInPlaceRestorer`, replace `BackupRun.progress` at most every 2 s or 25 items and emit `backupRuns.update`, store `BackupRun.summary` and `BackupRun.collectionIds`, record `backups.restore.duration_ms{mode}`, delete temp files in `finally`; register with `Hook.Task` (data-model.md `BackupRun.progress`, `BackupRun.summary`, `BackupRun.verification`) (depends on T077, T078)
- [ ] T080 [US3] Add `BackupsArchivesSchema`, `BackupsInspectSchema` and `BackupsRestoreSchema` to `plugins/backups/server/api/schema.ts` (source union, `mode` from data-model.md `BackupRun.restoreMode`, `sourceCollectionId`, `targetCollectionId` via `zodIdType()`, `permission`, `treatAsExternal`)
- [ ] T081 [US3] Implement `archives`, `inspect` and `restore` (in-place path) in `plugins/backups/server/api/backups.ts` per contracts/api.md: `archives` lists via `BackupStorageClient.list` with cursor pagination, restricted by `BackupAccess.browsableFolders` and resolving `scheduleName` from the folder, rate-limited `TwentyFivePerMinute`; `inspect` downloads and verifies without writing; `restore` validates the key with `BackupFolderHelper.isAllowedArchiveKey` or attachment ownership (`userId === caller.id`, preset `WorkspaceImport`), requires admin or `update` on the target collection, rejects foreign-workspace in-place restores, inserts a `pending` restore run with `targetCollectionId = collection.id` (400 on the partial unique index), records `backupRuns.restore`, schedules `BackupRestoreTask` in `afterCommit` with `scheduleOptional`, rate-limited `FivePerMinute` (FR-026, FR-027, FR-031, FR-037, FR-039) (depends on T079, T080)
- [ ] T082 [US3] Add a "Restore from backup" action next to `exportCollection` in `app/actions/definitions/collections.tsx`, visible when `stores.backupRuns.access?.canSetUpBackups` or the user is an admin, and place it in `app/hooks/useCollectionMenuAction.tsx`; it lazily opens the plugin dialog
- [ ] T083 [US3] Create `plugins/backups/client/components/RestoreFromBackupDialog.tsx`: step 1 pick a destination or upload a zip (`uploadFile` with `AttachmentPreset.WorkspaceImport`); step 2 list archives newest first with schedule name, size and time, and show the "Created outside Scheduled Backups" badge from `backups.inspect`; step 3 choose Restore in place with a target collection (default to the archive's collection when it exists and is restorable) and confirm; step 4 show live pages/attachments counters from `backupRuns.update` (polling `backupRuns.info` as fallback) and the final summary (restored, updated, created, skipped with reasons, URL changes) with a link to the collection; error messages shown as text (depends on T082)

**Checkpoint**: User Stories 1–3 all work on their own

---

## Phase 6: User Story 4 - Restore an archive as a new collection (Priority: P2)

**Goal**: Users who can create collections restore an archive as a new collection through the existing JSON import.

**Independent Test**: Restore an archive as new and verify a new collection with new page ids and the archived content (quickstart.md S4).

### Tests for User Story 4 ⚠️

- [ ] T084 [P] [US4] Extend `plugins/backups/server/api/backups.test.ts` for `mode = new`: requires `createCollection`; non-admin restoring from a destination must read every archive collection that still exists (403 otherwise); own uploads exempt; foreign-workspace and external archives allowed
- [ ] T085 [P] [US4] Extend `plugins/backups/server/tasks/BackupRestoreTask.test.ts` for `mode = new`: verified bytes stored as a `WorkspaceImport` attachment owned by the restoring user, an `Import` created with `IntegrationService.JSON` and `BackupRun.importId` set; tampered archive creates no attachment or import; and add `plugins/backups/server/processors/BackupImportsProcessor.test.ts` asserting `imports.update` Completed/Errored mirrors into the run state and summary

### Implementation for User Story 4

- [ ] T086 [US4] Add the `mode = new` path to `plugins/backups/server/tasks/BackupRestoreTask.ts`: after verification, store the verified file via `attachmentCreator` with `preset: WorkspaceImport`, create the `Import` like `collections.import` in `server/routes/api/collections/collections.ts` with the requested `permission`, and set data-model.md `BackupRun.importId` (research R14)
- [ ] T087 [US4] Implement `plugins/backups/server/processors/BackupImportsProcessor.ts`: on `imports.update` with state Completed or Errored for an import linked to a restore run, set the run's state, error and a replaced `BackupRun.summary` (with the new collection id and URL); register with `Hook.Processor`
- [ ] T088 [US4] Add the `mode = new` authorization to `restore` in `plugins/backups/server/api/backups.ts`: `can(user, "createCollection", team)`, and for non-admins restoring from a destination `can(user, "read", c)` for every archive collection id still in the workspace, uploads exempt (FR-038)
- [ ] T089 [US4] Add the "Restore as new collection" option (with permission select) to `plugins/backups/client/components/RestoreFromBackupDialog.tsx`, shown only when the user can create collections, and link to the new collection in the summary

**Checkpoint**: User Stories 1–4 work on their own

---

## Phase 7: User Story 5 - Collection managers run their own backups (Priority: P2)

**Goal**: Non-admin managers create and co-maintain schedules over collections they manage, within limits that never redirect someone else's collection.

**Independent Test**: As a non-admin manager, create a destination and schedule over managed collections; as a second manager of one collection, change timing and add a managed collection; verify FR-033–FR-037 limits (quickstart.md S5).

### Tests for User Story 5 ⚠️

- [ ] T090 [P] [US5] Extend `plugins/backups/server/api/backupSchedules.test.ts` with the co-maintenance matrix: manager creates over managed collections only (unmanaged id → 403, workspace scope → 403); second manager changes day/retention, pauses, resumes, runs and adds a managed collection (events recorded); second manager changes destination/folder or removes/adds an unmanaged collection → 403; omitted unreadable collections are kept; `otherCollectionCount` hides unreadable names; toggle off → 403 on every endpoint while the schedule still runs
- [ ] T091 [P] [US5] Extend `plugins/backups/server/api/backupDestinations.test.ts`: a non-admin creator cannot change endpoint, bucket, prefix or credentials of a destination used by a schedule containing a collection they do not manage (403 "Only an admin can change where this destination stores backups of collections you do not manage"), but can rename it; non-creator manager cannot edit or delete

### Implementation for User Story 5

- [ ] T092 [US5] Enforce FR-036 in `update` in `plugins/backups/server/api/backupSchedules.ts`: diff `collectionIds` against current (keeping collections the caller cannot read), require `update` plus manage permission for additions, `redirect` for removals and for `destinationId`/data-model.md `BackupSchedule.folder` changes, admin for data-model.md `BackupSchedule.scope` changes and any edit of a whole-workspace schedule; write additions/removals per row in the same transaction with data-model.md `BackupScheduleCollection.createdById` set to the editor
- [ ] T093 [US5] Enforce `updateTarget` (FR-010) in `update` in `plugins/backups/server/api/backupDestinations.ts` when data-model.md `BackupDestination.endpoint`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.accessKeyId` or `BackupDestination.secretAccessKey` change, loading schedules with collections under `withMembership(user.id)`
- [ ] T094 [P] [US5] Create `plugins/backups/client/components/BackupSettingsToggles.tsx` (admin-only switches for `TeamPreference.BackupsEnabled` and `TeamPreference.CollectionManagersCanSetUpBackups` saved through `teams.update`) and wire it into the Settings tab of `plugins/backups/client/Settings.tsx`
- [ ] T095 [US5] Update `plugins/backups/client/components/ScheduleForm.tsx` and `SchedulesTable.tsx` to use policies: disable destination/folder fields and collection removal without `redirect`, limit additions to `access.managedCollectionIds`, hide whole-workspace for non-admins, and show "and N other collections"; ensure `plugins/backups/client/index.tsx` hides Settings → Backups when `canSetUpBackups` is false

**Checkpoint**: User Stories 1–5 work on their own

---

## Phase 8: User Story 6 - Manage backups programmatically (Priority: P3)

**Goal**: API clients manage destinations and schedules and read back every non-secret field for drift detection.

**Independent Test**: Create, read, update and delete a destination and a schedule via API key; every non-secret field round-trips and only secret presence/last four are reported (quickstart.md S6).

### Tests for User Story 6 ⚠️

- [ ] T096 [P] [US6] Add API-key round-trip tests to `plugins/backups/server/api/backupDestinations.test.ts`: every non-secret field from create matches `info` (data-model.md `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.accessKeyId`), `hasSecret` and `secretLastFour` correct, and the serialized JSON has no `secretAccessKey` key anywhere
- [ ] T097 [P] [US6] Add API-key round-trip tests to `plugins/backups/server/api/backupSchedules.test.ts` for create → info → update → delete with all fields of contracts/api.md `BackupScheduleResponse`

### Implementation for User Story 6

- [ ] T098 [US6] Add `.describe()` documentation to the zod schemas in `plugins/backups/server/api/schema.ts`, stating that `secretAccessKey` is write-only, that `""`/omitted keeps the stored value and `null` clears it on self-hosted, and that responses return `hasSecret`/`secretLastFour`; confirm every backup route accepts API-key authentication through `auth()`

**Checkpoint**: All user stories are independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Retention of history, audit/metrics completeness, cloud gating and final validation

- [ ] T099 [P] Implement `plugins/backups/server/tasks/CleanupBackupRunsTask.ts` as a daily `CronTask`: set data-model.md `BackupRun.state` to `failed` with error "Timed out" for runs `running` for more than 24 h, and delete runs older than 90 days (FR-018); register with `Hook.Task`; add `plugins/backups/server/tasks/CleanupBackupRunsTask.test.ts`
- [ ] T100 [P] Add cloud-mode gating tests (stubbing `env.isCloudHosted`) to `plugins/backups/server/helpers/BackupAccess.test.ts` and `plugins/backups/server/api/backupDestinations.test.ts`: keyless destination refused, `127.0.0.1` endpoint refused even with `ALLOWED_PRIVATE_IP_ADDRESSES` set, `169.254.169.254` always refused, hourly rejected below Enterprise, feature unavailable without `TeamFlag.BackupsBeta` or entitlement (quickstart.md S7)
- [ ] T101 [P] Add a secrets-leak test to `plugins/backups/server/api/backupDestinations.test.ts` asserting the test secret never appears in `events` rows, run `error`/`warning`, notification payloads or logger calls (FR-042, SC-007)
- [ ] T102 Review every mutation in `plugins/backups/server/api/*.ts` emits the audit event names listed in contracts/api.md with actor, IP and changed fields, and that metrics `backups.run`, `backups.run.duration_ms`, `backups.archive.size_bytes`, `backups.restore.duration_ms` and `backups.check.failure` are recorded (FR-042, FR-043)
- [ ] T103 Run `yarn lint`, `yarn tsc` and `yarn format` and fix issues across `plugins/backups/`, `server/`, `shared/` and `app/`; confirm JSDoc on every exported function and class
- [ ] T104 Run the automated tests listed in quickstart.md §2 one file at a time, then validate scenarios S1–S7 from `specs/001-scheduled-backups/quickstart.md` end to end with the `verify-outline` skill against MinIO

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; BLOCKS all user stories
- **User Stories (Phases 3–8)**: depend on Foundational
- **Polish (Phase 9)**: depends on the stories being delivered

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies
- **US2 (P1)**: after Foundational. Its API tests create destinations with factories, so it does not need US1's API or UI; end-to-end use needs a destination from US1
- **US3 (P1)**: after Foundational. Works with uploaded Settings → Export → JSON archives without US2; destination browsing end-to-end needs US1, and signed archives come from US2 (T052 `BackupSigningHelper` is required by T077 — implement T052 first if US3 starts before US2)
- **US4 (P2)**: builds on US3's `BackupRestoreTask`, `backups.restore` and dialog (T079, T081, T083)
- **US5 (P2)**: builds on US1's destination API (T040) and US2's schedule API and UI (T058, T071, T072)
- **US6 (P3)**: builds on US1 and US2 APIs

```text
Setup → Foundational ─┬─ US1 ─────────────┬─ US5 ─┐
                      ├─ US2 ─────────────┤       ├─ US6 ─ Polish
                      └─ US3 (needs T052) ─ US4 ──┘
```

### Within Each User Story

- Tests first; they must fail before implementation
- Helpers and presenters before API routers
- API routers before client UI
- Tasks/processors registered in `plugins/backups/server/index.ts` after they exist (same file: not parallel)
- Edits to `plugins/backups/server/api/schema.ts`, `app/stores/RootStore.ts` and `plugins/backups/client/Settings.tsx` are sequential across tasks

### Parallel Opportunities

- Setup: T002–T006
- Foundational: migrations T007–T010; models T011–T014; T016, T017, T018, T020, T022, T023–T026, T028, T033
- US1: tests T034, T035; T036, T037, T041, T042, T043
- US2: tests T046–T050; T051, T052, T054, T055, T056; T061, T064, T066, T068, T069, T070
- US3: tests T073–T076
- US4: tests T084, T085
- US5: tests T090, T091; T094
- US6: tests T096, T097
- Polish: T099, T100, T101
- After Foundational, US1, US2 and US3 can be staffed in parallel

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Write plugins/backups/server/api/backupDestinations.test.ts"
Task: "Write plugins/backups/server/helpers/BackupConnectionChecker.test.ts"

# Independent building blocks together:
Task: "Create shared/utils/BackupProviders.ts"
Task: "Create plugins/backups/server/presenters/backupDestination.ts"
Task: "Create app/models/BackupDestination.ts and app/stores/BackupDestinationsStore.ts"
Task: "Create plugins/backups/client/components/CheckConnectionPanel.tsx"
```

## Parallel Example: User Story 2

```bash
# Tests together:
Task: "Write shared/utils/BackupScheduleHelper.test.ts"
Task: "Write plugins/backups/server/helpers/BackupSigningHelper.test.ts"
Task: "Write plugins/backups/server/tasks/BackupSchedulerTask.test.ts"
Task: "Write plugins/backups/server/tasks/BackupRunTask.test.ts"
Task: "Write plugins/backups/server/api/backupSchedules.test.ts"

# Helpers together:
Task: "Implement shared/utils/BackupScheduleHelper.ts"
Task: "Implement plugins/backups/server/helpers/BackupSigningHelper.ts"
Task: "Implement plugins/backups/server/helpers/BackupRetentionHelper.ts"
Task: "Implement plugins/backups/server/helpers/BackupStatusHelper.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Write plugins/backups/server/helpers/BackupArchiveVerifier.test.ts"
Task: "Write server/commands/documentsInPlaceRestorer.test.ts"
Task: "Write plugins/backups/server/tasks/BackupRestoreTask.test.ts"
Task: "Write plugins/backups/server/api/backups.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1 (destinations and Check connection)
4. **STOP and VALIDATE**: run T034/T035 and quickstart.md S1
5. Demo if ready

US1 alone delivers the Check connection diagnostics. The first release that delivers the feature's core value (G1, G2) is US1 + US2 + US3, which are all P1.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate S1 (MVP)
3. US2 → validate S2 (automatic backups)
4. US3 → validate S3 (restore in place) → P1 release
5. US4 → validate S4
6. US5 → validate S5
7. US6 → validate S6
8. Polish → S7 and observability checks

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then: Developer A on US1, Developer B on US2, Developer C on US3 (starting with T052)
3. US4 follows US3; US5 and US6 follow US1 and US2

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- [Story] labels map tasks to user stories for traceability
- Never mutate `BackupRun.collectionIds`, `progress` or `summary` in place; reload models in tests to verify persistence
- Schedule background work from `afterCommit` with `scheduleOptional`
- Do not create new `.md` files in the codebase; UI strings use US English and are extracted automatically
- Commit after each task or logical group
