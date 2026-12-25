---

description: "Task list for the Scheduled Backups feature"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/api.md, contracts/archive-format.md, quickstart.md

**Tests**: Included. plan.md has a section "Tests that must exist (critical paths)" and the repository instructions (`AGENTS.md`) require collocated unit tests for business logic. Test tasks are listed first in each story; write them before the implementation they cover and confirm they fail.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Web application monorepo, used as it is (plan.md, "Structure Decision"): `server/` (Koa API, models, policies, queue tasks, storage), `app/` (React client), `shared/` (types and helpers used by both).
- Tests are collocated as `*.test.ts` next to the file they cover. No new test directory is created. A server test that uses `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`.
- Migrations are generated with `yarn sequelize migration:create --name=<name>`; `<ts>` below stands for the generated timestamp.
- "D<n>" refers to a decision in research.md. "FR-xxx" refers to spec.md. Field constraints are defined once in data-model.md and are cited as `Entity.field`; they are not repeated here.
- Every exported function and class gets JSDoc, exports come first in the file, and no `any` is used (`AGENTS.md`).

## Decisions made while generating these tasks

Nobody was available to answer questions. These were decided here and should be confirmed with the others listed in research.md, "Decisions that need confirming".

1. **Test tasks are included** and placed before implementation in each story (see **Tests** above).
2. **All four new tables and models are created in Phase 2**, as in plan.md phase 0, because destinations, schedules and runs reference each other with foreign keys and are used by five of the six stories. The two columns added to existing tables are created in the story that needs them (`attachments.preset` in US5, `notifications.backupScheduleId` in US6).
3. **Who can open Settings → Backups before the feature is on.** research.md D26 shows the settings entry when `can.manageBackups`, and D10 makes `manageBackups` false while the workspace switch is off, so an admin could never reach the switch that quickstart.md tells them to press. T024 therefore shows the entry to a workspace admin whenever the instance switch `BACKUPS_ENABLED` is on (and, on cloud, the plan includes the feature), in addition to `can.manageBackups`. Abilities and API authorization are unchanged.
4. **The permission rules of User Story 4 are implemented where each policy, route and presenter is first written** (US1 – US3, as plan.md states), so that no intermediate increment is less strict than the final one. Phase 6 (US4) adds the complete non-admin test matrix, fixes whatever it finds, and adds the client states and the admin toggle.
5. **The 90-day history window and the failure counter are implemented in US2** (they are part of `backupRuns.list` and of the run's terminal transaction). US6 adds the notification that the counter triggers.
6. **`app/hooks/useCollectionMenuAction.tsx`** is the real path of the collection menu hook (plan.md lists it with a `.ts` extension).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, configuration and shared definitions that every later phase imports

- [X] T001 Promote `@smithy/node-http-handler` and `@date-fns/tz` from transitive to direct dependencies at the ranges already resolved in `yarn.lock`, using `yarn add`, updating `package.json` and `yarn.lock` (research D2, D12)
- [X] T002 [P] Add `BACKUPS_ENABLED`, `BACKUPS_MAX_ARCHIVE_SIZE`, `BACKUPS_ALLOW_SERVER_CREDENTIALS` and `BACKUPS_RUN_TIMEOUT` with their defaults and validation to `server/env.ts`, as defined in data-model.md "Environment variables"
- [X] T003 [P] Document the four `BACKUPS_*` variables in `.env.sample`, including the worker temp-disk requirement next to `BACKUPS_MAX_ARCHIVE_SIZE` and the note that changing `SECRET_KEY` invalidates stored destination secrets and archive signatures (plan.md "Risks and mitigations", research "Decisions that need confirming" item 11)
- [X] T004 [P] Create `shared/types/backups.ts` with the enums and interfaces listed in data-model.md "Shared types and constants" (`BackupProvider`, `BackupScope`, `BackupFrequency`, `BackupRunType`, `BackupRunState`, `BackupRunTrigger`, `BackupSkipReason`, `BackupRestoreMode`, `BackupRestoreSource`, `BackupVerification`, `BackupCheckStep`, `BackupCheckResult`) and re-export it from `shared/types/index.ts`
- [X] T005 [P] Add `BackupValidation` to `shared/validations.ts` with the values given in data-model.md "Shared types and constants", including `archiveNamePattern` from contracts/archive-format.md "Object key at the destination"
- [X] T006 [P] Write `shared/utils/backups.test.ts` for `isValidBackupKeyPrefix` (every rule in research D11: NFC, 512 bytes, empty segment, `.` and `..`, leading or trailing `/`, backslash, control characters), the provider presets, the archive file name builder and parser, and the segment-wise "equal or nested" folder comparison
- [X] T007 Create `shared/utils/backups.ts` with provider presets (endpoint template and default path style per `BackupProvider`), `isValidBackupKeyPrefix`, archive name build/parse helpers based on `BackupValidation.archiveNamePattern`, and a segment-wise folder nesting comparison (research D11, D26; depends on T004, T005)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, gating, tables, models, base abilities and the Settings → Backups shell that every user story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Workspace settings and gating

- [X] T008 [P] Add `TeamPreference.ScheduledBackups`, `TeamPreference.MembersCanManageBackups` and `TeamPreference.BackupTimezone` to `shared/types/team.ts` and their defaults to `TeamPreferenceDefaults` in `shared/constants.ts`, as defined in data-model.md "Shared types and constants" (research D8)
- [X] T009 [P] Add `PlanFeature.ScheduledBackups` and `PlanFeature.HourlyBackups` to `shared/types/plans.ts`, make Business exclude `HourlyBackups` in `shared/utils/PlanHelper.ts`, and cover both plans in `shared/utils/PlanHelper.test.ts` (research D9, FR-029)
- [X] T010 Accept `scheduledBackups`, `membersCanManageBackups` and `backupTimezone` (valid IANA zone) in the `preferences` schema of `server/routes/api/teams/schema.ts`, with tests in `server/routes/api/teams/teams.test.ts` for a valid zone, an invalid zone and a non-admin being refused (contracts/api.md "Changes to existing routes"; depends on T008)
- [X] T011 [P] Add the event names `backupDestinations.*`, `backupSchedules.*`, `backupRuns.*` and `collections.backed_up` to the event union, and add the manifest types and the version-2 `JSONExportMetadata` fields, in `server/types.ts` (research D25, contracts/archive-format.md)
- [X] T012 [P] Add a 409 error for "already in progress" to `server/errors.ts`, following the existing error factories (research D16)
- [X] T013 [P] Expose `BACKUPS_ENABLED` and `BACKUPS_ALLOW_SERVER_CREDENTIALS` to the client in `server/presenters/env.ts` and in the `PublicEnv` type in `shared/types/integrations.ts` (data-model.md "Environment variables"; depends on T002)

### Tables and models

- [X] T014 Create migration `server/migrations/<ts>-create-backup-destinations.js` for `backup_destinations` with the columns, foreign keys and index defined in data-model.md for `BackupDestination.id`, `BackupDestination.teamId`, `BackupDestination.createdById`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.secretUpdatedAt`, `BackupDestination.usesServerCredentials`, `BackupDestination.lastCheckedAt`, `BackupDestination.lastCheck` and `BackupDestination.deletedAt`
- [X] T015 Create migration `server/migrations/<ts>-create-backup-schedules.js` for `backup_schedules` and `backup_schedule_collections` with the columns, foreign keys, partial and unique indexes defined in data-model.md for `BackupSchedule.id`, `BackupSchedule.teamId`, `BackupSchedule.createdById`, `BackupSchedule.destinationId`, `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.prefix`, `BackupSchedule.folder`, `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.weekday`, `BackupSchedule.retentionCount`, `BackupSchedule.includeAttachments`, `BackupSchedule.pausedAt`, `BackupSchedule.nextRunAt`, `BackupSchedule.lastRunAt`, `BackupSchedule.lastSuccessAt`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.deletedAt`, and for `BackupScheduleCollection.id`, `BackupScheduleCollection.scheduleId`, `BackupScheduleCollection.collectionId` and `BackupScheduleCollection.createdAt` (after T014)
- [X] T016 Create migration `server/migrations/<ts>-create-backup-runs.js` for `backup_runs` with the columns, foreign keys, GIN index and the two partial unique indexes defined in data-model.md for `BackupRun.id`, `BackupRun.teamId`, `BackupRun.type`, `BackupRun.scheduleId`, `BackupRun.scheduleName`, `BackupRun.destinationId`, `BackupRun.startedById`, `BackupRun.trigger`, `BackupRun.state`, `BackupRun.error`, `BackupRun.skipReason`, `BackupRun.archiveKey`, `BackupRun.archiveSize`, `BackupRun.archiveDeletedAt`, `BackupRun.collectionIds`, `BackupRun.warnings`, `BackupRun.mode`, `BackupRun.source`, `BackupRun.attachmentId`, `BackupRun.targetCollectionId`, `BackupRun.sourceCollectionId`, `BackupRun.importId`, `BackupRun.verification`, `BackupRun.progress`, `BackupRun.summary`, `BackupRun.ip`, `BackupRun.startedAt` and `BackupRun.finishedAt` (after T015)
- [X] T017 [P] Create `server/models/BackupDestination.ts` (`ParanoidModel`, `eventNamespace = "backupDestinations"`) with the attributes, decorators and model-level validation defined in data-model.md for `BackupDestination.teamId`, `BackupDestination.createdById`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.secretUpdatedAt`, `BackupDestination.usesServerCredentials`, `BackupDestination.lastCheckedAt` and `BackupDestination.lastCheck`; the default scope excludes the secret and a `withSecret` scope loads it (research D5)
- [X] T018 [P] Create `server/models/BackupSchedule.ts` (`ParanoidModel`, `eventNamespace = "backupSchedules"`) and `server/models/BackupScheduleCollection.ts` with the attributes, associations and model-level validation defined in data-model.md for `BackupSchedule.teamId`, `BackupSchedule.createdById`, `BackupSchedule.destinationId`, `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.prefix`, `BackupSchedule.folder`, `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.weekday`, `BackupSchedule.retentionCount`, `BackupSchedule.includeAttachments`, `BackupSchedule.pausedAt`, `BackupSchedule.nextRunAt`, `BackupSchedule.lastRunAt`, `BackupSchedule.lastSuccessAt`, `BackupSchedule.consecutiveFailures`, `BackupScheduleCollection.scheduleId` and `BackupScheduleCollection.collectionId` (scheduling logic is added in T049)
- [X] T019 [P] Create `server/models/BackupRun.ts` (`IdModel`, `eventNamespace = "backupRuns"`) with the attributes and associations defined in data-model.md for `BackupRun.teamId`, `BackupRun.type`, `BackupRun.scheduleId`, `BackupRun.scheduleName`, `BackupRun.destinationId`, `BackupRun.startedById`, `BackupRun.trigger`, `BackupRun.state`, `BackupRun.error`, `BackupRun.skipReason`, `BackupRun.archiveKey`, `BackupRun.archiveSize`, `BackupRun.archiveDeletedAt`, `BackupRun.collectionIds`, `BackupRun.warnings`, `BackupRun.mode`, `BackupRun.source`, `BackupRun.attachmentId`, `BackupRun.targetCollectionId`, `BackupRun.sourceCollectionId`, `BackupRun.importId`, `BackupRun.verification`, `BackupRun.progress`, `BackupRun.summary`, `BackupRun.ip`, `BackupRun.startedAt` and `BackupRun.finishedAt`; add a static list of terminal states and a method that reloads the row under a `NO_KEY_UPDATE` lock and writes a terminal state only when the row is not already terminal (data-model.md "State transitions" of BackupRun)
- [X] T020 Export the four models from `server/models/index.ts` and add `buildBackupDestination`, `buildBackupSchedule` (with collection rows) and `buildBackupRun` to `server/test/factories.ts` (depends on T017 – T019)

### Base abilities

- [X] T021 [P] Extend `server/policies/team.test.ts` and `server/policies/collection.test.ts` for `manageBackups`, `restoreBackups`, `backup` and `restoreFromBackup` per the table in research D10: admin, member managing a collection, member managing none, viewer, guest, user of another team; manager toggle off; workspace switch off; `BACKUPS_ENABLED` off; cloud without the plan feature; personal collection for owner and for others
- [X] T022 Add `isBackupsAvailable(team)` and a shared helper that answers "does this user hold `backup` on every collection of this schedule" (deleted collections count as not manageable) to `server/policies/utils.ts`; add `manageBackups` and `restoreBackups` to `server/policies/team.ts`; add `backup` and `restoreFromBackup` to `server/policies/collection.ts` (research D9, D10; FR-048 – FR-050; depends on T008, T009, T020)

### Settings shell

- [X] T023 [P] Add preference getters needed by the client to `app/models/Team.ts` and a settings path helper for Backups to `app/utils/routeHelpers.ts`
- [X] T024 Create `app/scenes/Settings/Backups.tsx` with the tab frame (Schedules, Destinations; tab bodies are filled in by US1 and US2) and an admin-only settings panel with **Enable scheduled backups** and the workspace time zone (proposing the browser time zone when none was chosen), saved through `teams.update`; register it in `app/hooks/useSettingsConfig.ts` so that it is shown when `can.manageBackups`, or to a workspace admin while the instance switch is on (decision 3 above; research D8, D26; FR-047; depends on T013, T022, T023)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Connect a storage destination (Priority: P1) 🎯 MVP

**Goal**: An admin adds an S3-compatible destination, checks the connection in four steps and saves it; the secret is never shown again and unsafe endpoints are refused before any request is made.

**Independent Test**: quickstart.md Scenario 1 — add a destination against MinIO, run Check connection, save, see it in the list; a wrong key fails the write step with the service's reason; the API never returns `secretAccessKey`.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T025 [P] [US1] Write `server/storage/backups/BackupEndpointValidator.test.ts`: `http` and `https` accepted; credentials in the URL refused; private, loopback, link-local and unspecified addresses refused on cloud and refused on self-hosted unless in `ALLOWED_PRIVATE_IP_ADDRESSES`; a host name that resolves to such an address refused; cloud-metadata addresses (and IPv4-mapped forms) refused even when the allow-list covers them; Outline's own storage host and bucket refused, including virtual-host form and `AWS_S3_ACCELERATE_URL` (research D3, D4)
- [X] T026 [P] [US1] Write `server/storage/backups/BackupStorageClient.test.ts` with the SDK mocked: `check()` runs write → list → read → delete on a unique `.outline-check-<uuid>.txt` key under the prefix; each step has a 20 second limit reported as `Timeout`; the test object is deleted when a later step fails; steps after a failure are reported as skipped; the message is plain text cut at `BackupValidation.maxCheckMessageLength`; a keyless destination fails with "Server credentials are disabled on this instance" when the variable is off (research D4, D6)
- [X] T027 [P] [US1] Write `server/policies/backupDestination.test.ts` for `read`, `update` and `delete` per research D10: admin; creator with `manageBackups`; creator after losing `manageBackups`; creator when a schedule they cannot redirect uses the destination; server-credential destination for a non-admin; another member; user of another team
- [X] T028 [P] [US1] Write `server/routes/api/backupDestinations/backupDestinations.test.ts` for `list`, `info`, `create`, `update`, `delete` and `test`: secret absent from every response and from the events written; `accessKeyId` in full only with `update`, otherwise last four; empty secret on update keeps the stored one (reload and connect); key pair both-or-neither; `accessKeyId` without a secret when none is stored refused; server credentials refused on cloud, for non-admins and when the variable is off; unsafe endpoint refused before any request; unsafe prefix refused; delete refused while a schedule uses it; a destination of another team answers 404; unsaved `test` never uses a stored secret; `test` with `id` stores `lastCheck` without message text and writes no audit event; `test` is rate limited (contracts/api.md "backupDestinations")

### Implementation for User Story 1

- [X] T029 [P] [US1] Export the request-filtering agent factory from `server/utils/fetch.ts` without changing the behaviour of existing callers (research D2)
- [X] T030 [P] [US1] Implement `server/storage/backups/BackupEndpointValidator.ts`: URL rules for `BackupDestination.endpoint` (data-model.md), the unconditional cloud-metadata block evaluated before the allow-list, the existing `validateIPAddress` rules with an empty allow-list on cloud, DNS resolution for the early message, and the own-storage check (research D3, D4; FR-003, FR-008)
- [X] T031 [US1] Implement `server/storage/backups/BackupStorageClient.ts`: one lazily loaded `S3Client` per destination with endpoint, region, `forcePathStyle`, explicit credentials loaded through the `withSecret` scope (or the default chain for a permitted server-credential destination), `followRegionRedirects: false`, bounded retries and a `NodeHttpHandler` using the agents from T029 with the metadata block from T030 applied at connection time; small-object put, list, get and delete; `check()` as specified in research D6; classification of SDK errors into status, code and a short reason (research D18); add `server/storage/backups/__mocks__/BackupStorageClient.ts` (depends on T029, T030)
- [X] T032 [P] [US1] Implement `server/policies/backupDestination.ts` (`read`, `update`, `delete`) per research D10, using the helper from T022 for the creator rule, and import it in `server/policies/index.ts` (FR-012)
- [X] T033 [P] [US1] Implement `server/presenters/backupDestination.ts` producing the `BackupDestination` object of contracts/api.md (masked `accessKeyId`, `accessKeyIdLastFour`, `hasSecret`, `secretUpdatedAt`, `scheduleCount`, never the secret) and export it from `server/presenters/index.ts` (FR-010)
- [X] T034 [P] [US1] Create `server/routes/api/backupDestinations/schema.ts` with zod schemas for `list`, `info`, `create`, `update`, `delete` and `test` (either full unsaved settings or `id` plus overrides); field limits come from `BackupValidation` and data-model.md `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.accessKeyId` and `BackupDestination.secretAccessKey`; `prefix` uses `isValidBackupKeyPrefix`; keys are both present or both absent
- [X] T035 [US1] Implement `server/routes/api/backupDestinations/backupDestinations.ts` and `index.ts` with `list` (paginated), `info`, `create`, `update`, `delete` and `test` as specified in contracts/api.md: `manageBackups` first on every route, team-scoped loads, `transaction()` and `*WithCtx` writes, `secretUpdatedAt` set and `data.secretChanged` recorded when a secret is written, `usesServerCredentials` rules of data-model.md "Validation rules" of BackupDestination, delete refused under a `NO_KEY_UPDATE` lock while a schedule uses the destination, `rateLimiter` on `create` and `test` (`FivePerMinute`), and `lastCheckedAt`/`lastCheck` saved without an event; mount the router in `server/routes/api/index.ts` (depends on T031 – T034)
- [X] T036 [P] [US1] Create `app/models/BackupDestination.ts` and `app/stores/BackupDestinationsStore.ts` with a `test()` RPC action, and register the store in `app/stores/RootStore.ts`
- [X] T037 [US1] Create `app/scenes/Settings/components/BackupDestinationForm.tsx`: provider select that pre-fills endpoint and path-style from `shared/utils/backups.ts` while leaving both editable, write-only secret field (left empty on edit keeps the saved secret), keys optional only when the env flags and the admin role allow server credentials, **Check connection** with a four-step result list whose messages are rendered as plain text (FR-001, FR-002, FR-004 – FR-007, FR-011; depends on T036)
- [X] T038 [P] [US1] Create `app/menus/BackupDestinationMenu.tsx` with Edit, Check connection and Delete, enabled from the destination's policies; Delete shows the server's refusal message when schedules use it (FR-012, FR-013)
- [X] T039 [US1] Fill the Destinations tab of `app/scenes/Settings/Backups.tsx`: paginated list with name, provider, bucket, prefix, masked access key and last check outcome, **Add destination** dialog and edit dialog using T037 and T038 (FR-009, FR-014)

**Checkpoint**: User Story 1 is fully functional and testable independently

---

## Phase 4: User Story 2 - Schedule automatic backups (Priority: P1)

**Goal**: A schedule writes a full, signed JSON archive of its scope to its own folder at each due time, applies keep-last-N retention after success, supports Run now, pause and resume, and shows run history.

**Independent Test**: quickstart.md Scenario 2 — a daily schedule for two collections with retention 2, three runs via Run now: three runs recorded as Complete, only the two newest archives in the schedule's folder, a foreign file untouched, a fourth press during a run answers "A run is already in progress".

### Tests for User Story 2 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T040 [P] [US2] Write `server/models/BackupSchedule.test.ts`: `computeNextRunAt` for hourly, daily and weekly in a non-UTC zone, across the spring-forward and fall-back transitions, and for a missed slot (one catch-up, computed from now); folder derived from the prefix or from a slug of the name (research D11, D12)
- [X] T041 [P] [US2] Write `server/commands/backupScheduleSaver.test.ts`: empty or missing collection list with `scope: collections` refused and never stored as workspace scope; removing every collection refused; collection of another team, personal collection and deleted collection refused; `workspace` scope for a non-admin refused; clash on a name-derived folder gets a numeric suffix; clash or nesting on an explicit prefix refused, including two destinations pointing at one bucket; rename keeps `folder`; hourly refused on cloud without `HourlyBackups`; `daily` without `hour` and `weekly` without `weekday` refused; join rows reloaded from the database to verify persistence
- [X] T042 [P] [US2] Write `server/policies/backupSchedule.test.ts` and `server/policies/backupRun.test.ts` for `read`, `update`, `run`, `redirect`, `delete` and run `read` per research D10, for an admin and a manager of all collections (the complete matrix is T088)
- [X] T043 [P] [US2] Write `server/utils/BackupSigner.test.ts`: signatures differ between two teams for the same bytes; verification fails for a changed byte and for another team; comparison is constant-time safe for different lengths (research D19)
- [X] T044 [P] [US2] Write `server/utils/JSONArchiveWriter.test.ts`: version 1 output is identical to today's export for the same input; version 2 has `exportVersion: 2`, `createdById: null`, `createdByEmail: null`, the complete structure without a viewer, attachment files only when included, and a manifest listing every entry except the two `outline-backup/` files with correct size and SHA-256, sorted by path, with a signature that verifies (contracts/archive-format.md)
- [X] T045 [P] [US2] Write `server/queues/tasks/BackupRunTask.test.ts` with the storage client mocked: archive key `<destination prefix>/<folder>/<UTC time>.zip`; run with a suspended creator still completes; a page added after the schedule was created is included; workspace scope includes private and excludes personal collections; stale slot exits without effect; paused schedule records `skipped`/`paused` and advances `nextRunAt`; all collections deleted records `skipped`/`no_collections` and increments the failure counter; feature off records `skipped`/`disabled`; oversized archive uploads nothing and fails with a message naming the limit; failed upload does not run retention; retention deletes only recorded, pattern-matching keys directly in the schedule's own folder, oldest first, and sets `archiveDeletedAt`; a failed deletion is a warning; a late callback does not change a terminal state; `consecutiveFailures` resets on success (research D12 – D18)
- [X] T046 [P] [US2] Write `server/queues/tasks/DispatchBackupSchedulesTask.test.ts`, `server/queues/tasks/ErrorTimedOutBackupRunsTask.test.ts` and `server/queues/tasks/CleanupBackupRunsTask.test.ts`: overdue and next-25-hour schedules are enqueued with the deterministic job id and paused or deleted ones are not; runs active longer than `BACKUPS_RUN_TIMEOUT` are failed and terminal runs are left alone; rows older than 90 days are deleted except completed backup runs whose archive still exists (research D12, D15, D16)
- [X] T047 [P] [US2] Write `server/routes/api/backupSchedules/backupSchedules.test.ts` and `server/routes/api/backupRuns/backupRuns.test.ts` for every method in contracts/api.md "backupSchedules" and "backupRuns" as an admin: create returns `nextRunAt`; two concurrent `run` requests start one run and answer 409 for the other; pause and resume; delete leaves archives alone; rows of another team answer 404; `backupRuns.list` excludes runs started more than 90 days ago and is paginated; the audit events `create`, `update`, `delete`, `pause`, `resume` and `run` are written with actor and ip
- [X] T048 [P] [US2] Extend `server/routes/api/teams/teams.test.ts`: changing `backupTimezone` recomputes `nextRunAt` of active schedules in the same request and leaves paused ones without a due job

### Implementation for User Story 2

- [X] T049 [US2] Add to `server/models/BackupSchedule.ts`: `computeNextRunAt` with `date-fns` and `@date-fns/tz`, effective folder resolution, full archive key building, and a method that replaces the schedule's collection rows inside a transaction (research D11, D12; data-model.md `BackupSchedule.folder`, `BackupSchedule.nextRunAt`, `BackupSchedule.hour`, `BackupSchedule.weekday`)
- [X] T050 [P] [US2] Implement `server/utils/BackupSigner.ts`: HKDF key derivation per workspace, sign and verify as specified in research D19 and contracts/archive-format.md "`outline-backup/manifest.sig`" (FR-032)
- [X] T051 [P] [US2] Add an optional digest recorder (hashing transform reporting path, size and SHA-256) to `addToArchive` in `server/models/helpers/AttachmentHelper.ts`, keeping existing callers and the cancellation behaviour unchanged, with a case in `server/models/helpers/AttachmentHelper.test.ts` (research D13)
- [X] T052 [US2] Extract the collection-serialising code of `server/queues/tasks/ExportJSONTask.ts` into `server/utils/JSONArchiveWriter.ts` (no viewer required, optional manifest recorder, version 1 or 2 metadata, size limit that aborts the writer) and make `ExportJSONTask` delegate to it with unchanged output; `server/queues/tasks/ExportJSONTask.test.ts` must pass unmodified (research D13; depends on T050, T051)
- [X] T053 [US2] Add multipart `put` (aborted on failure), `head`, and paginated `list` with prefix and delimiter to `server/storage/backups/BackupStorageClient.ts` and its mock in `server/storage/backups/__mocks__/BackupStorageClient.ts` (research D13, D14)
- [X] T054 [US2] Implement `server/commands/backupScheduleSaver.ts`: create and update with the per-field authority table of contracts/api.md "Field rules for `backupSchedules.update`", collection checks (same team, not personal, not deleted, `backup` on each added or removed id), scope rules of data-model.md "Validation rules" of BackupSchedule, hourly entitlement, folder validation and clash check across the workspace under a `NO_KEY_UPDATE` lock on the destination row, and `nextRunAt` computation (research D10, D11; FR-015, FR-016, FR-019 – FR-022, FR-029; depends on T049)
- [X] T055 [US2] Implement `server/queues/tasks/BackupRunTask.ts` (`attempts: 1`, `TaskPriority.Background`): slot check, skip handling, collection loading without a user, archive writing to a temp file removed in `finally`, size pre-check and hard limit, multipart upload with `HeadObject` size comparison, terminal state through the locked reload of T019, `BackupRun.collectionIds` and `BackupRun.warnings` assigned whole (data-model.md), `consecutiveFailures`, `lastRunAt`, `lastSuccessAt` and `nextRunAt` updated in the same transaction, retention per research D14 after a completed run only, and the next delayed job scheduled from `afterCommit` with non-fatal scheduling (research D12 – D18; FR-018, FR-023 – FR-027; depends on T052, T053)
- [X] T056 [P] [US2] Implement `server/queues/tasks/DispatchBackupSchedulesTask.ts` as an hourly `CronTask` that enqueues `BackupRunTask` with job id `backup-run:<scheduleId>:<nextRunAt epoch>` for overdue schedules and those due within 25 hours (research D12)
- [X] T057 [P] [US2] Implement `server/queues/tasks/ErrorTimedOutBackupRunsTask.ts` (hourly) and `server/queues/tasks/CleanupBackupRunsTask.ts` (daily) per research D15 and D16
- [X] T058 [P] [US2] Implement `server/policies/backupSchedule.ts` (`read`, `update`, `run`, `redirect`, `delete`) and `server/policies/backupRun.ts` (`read`) per research D10 and import them in `server/policies/index.ts`
- [X] T059 [P] [US2] Implement `server/presenters/backupSchedule.ts` and `server/presenters/backupRun.ts` producing the objects of contracts/api.md, with `collectionIds` filtered to collections the viewer can read, `hiddenCollectionCount`, `timezone` and `durationMs`, and export them from `server/presenters/index.ts`
- [X] T060 [P] [US2] Create `server/routes/api/backupSchedules/schema.ts` and `server/routes/api/backupRuns/schema.ts` with zod schemas for every method; limits come from `BackupValidation` and data-model.md `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.prefix`, `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.weekday`, `BackupSchedule.retentionCount` and `BackupSchedule.includeAttachments`
- [X] T061 [US2] Implement `server/routes/api/backupSchedules/backupSchedules.ts` and `index.ts` (`list` restricted to schedules the actor can `read`, `info`, `create`, `update`, `pause`, `resume`, `run`, `delete`) as specified in contracts/api.md: `run` inserts the queued `BackupRun` first and turns a unique violation into the 409 of T012; create, update and resume enqueue the delayed job from `afterCommit` with non-fatal scheduling; `pause`, `resume` and `run` write their own audit events; `rateLimiter` on `create` and `run`; mount the router in `server/routes/api/index.ts` (depends on T054, T055, T058 – T060)
- [X] T062 [US2] Implement `server/routes/api/backupRuns/backupRuns.ts` and `index.ts` (`list` with the 90-day window and pagination, `info`) as specified in contracts/api.md "backupRuns" and mount the router in `server/routes/api/index.ts` (after T061)
- [X] T063 [US2] Recompute `nextRunAt` for every active schedule and re-enqueue its delayed job when `backupTimezone` changes in `server/routes/api/teams/teams.ts`, inside the request's transaction (research D8; depends on T049)
- [X] T064 [US2] Handle `backupRuns.create`/`backupRuns.update` for backup runs and `backupSchedules.update` in `server/queues/processors/WebsocketsProcessor.ts`, sending only the id payloads of contracts/api.md "Real-time events" to the team room, with cases in `server/queues/processors/WebsocketsProcessor.test.ts`
- [X] T065 [P] [US2] Create `app/models/BackupSchedule.ts`, `app/models/BackupRun.ts`, `app/stores/BackupSchedulesStore.ts` (`pause()`, `resume()`, `run()`) and `app/stores/BackupRunsStore.ts`, and register both stores in `app/stores/RootStore.ts`
- [X] T066 [US2] Create `app/scenes/Settings/components/BackupScheduleForm.tsx`: name, scope (collections picker or **Whole workspace**, the latter for admins only), destination picker, optional extra prefix, frequency with hour and weekday shown in the workspace time zone (hourly hidden when not entitled), retention 1 – 365 and **Include attachments** on by default (FR-015, FR-016, FR-029; depends on T065)
- [X] T067 [P] [US2] Create `app/scenes/Settings/components/BackupRunHistory.tsx` showing start, duration, archive path, size and outcome (Complete; Failed with the reason; Skipped with the reason), paginated (FR-027)
- [X] T068 [P] [US2] Create `app/menus/BackupScheduleMenu.tsx` (Edit, Run now, Pause/Resume, History, Delete) and the memoised row `app/scenes/Settings/components/BackupScheduleListItem.tsx` with stable props; Run now shows the server's "A run is already in progress" message (FR-023)
- [X] T069 [US2] Fill the Schedules tab of `app/scenes/Settings/Backups.tsx` with the list, **New schedule** dialog, edit dialog and history view using T066 – T068
- [X] T070 [US2] Add socket handlers for `backupRuns.create`, `backupRuns.update` and `backupSchedules.update` to `app/components/WebsocketProvider.tsx` that refetch only schedules and runs already loaded in the stores

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Restore a collection in place (Priority: P1)

**Goal**: The manager of a collection picks an archive from a destination and restores it in place: pages come back with their original ids and URLs, edited pages get one new revision, newer pages are untouched, and an altered archive is refused before anything is written.

**Independent Test**: quickstart.md Scenario 3 — back up, delete one page, edit another, add a third, restore in place: 1 brought back at its original URL, 1 restored with one new revision, the new page unchanged, an inbound link still resolves; a second run reports unchanged pages; a tampered archive answers "This archive was changed after it was created".

### Tests for User Story 3 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T071 [P] [US3] Extend `server/utils/ZipHelper.test.ts`: streaming `digest()` returns the SHA-256 and size of an entry without buffering it; skipped (unsafe) and duplicate entry names are reported to the caller; entry-count and aggregate limits still stop reading
- [X] T072 [P] [US3] Write `server/utils/BackupArchiveVerifier.test.ts` for every row of the table in contracts/archive-format.md "Verification on restore": changed file, added file, removed file, duplicate entry name, unsafe name, missing signature, manifest of another team, unknown `manifestVersion`, removed manifest on a recorded destination key (failure) and on an unrecorded key or upload (`unsigned`), limits enforced while reading, and the exact message "This archive was changed after it was created"
- [X] T073 [P] [US3] Write `server/commands/backupInPlaceRestorer.test.ts`: trashed page returns with the same `id` and `urlId` and its place in the structure; edited page gets exactly one new revision attributed to the actor and keeps earlier ones; unchanged page gets none; page created after the backup keeps its place; unknown id is created with the archived id; id owned by another collection, by no collection or by another team is not read or written and is counted as skipped; taken `urlId` gets a new one and is counted; archived page is updated and stays archived; parent outside the target puts the page at the root; attachment reused only when it already belongs to a page of the target collection, otherwise re-created from the archive copy with references rewritten, or counted as missing; persisted collaborative state decodes to the archived content with a trailing paragraph; permissions, sharing, memberships, name and description of the collection are unchanged (research D23; FR-042 – FR-046)
- [X] T074 [P] [US3] Write `server/queues/tasks/BackupRestoreTask.test.ts` for the in-place path with the storage client mocked: download stops at the import size limit; nothing is written when verification fails and the run ends `failed` with `verification: "failed"`; the actor losing `restoreFromBackup` or the feature being switched off stops the restore at the next page with `stoppedEarly`; a failure part-way leaves earlier pages restored and a repeat run creates no new revisions; a non-admin can restore only a source collection they manage and otherwise gets "Nothing to restore"; progress and summary are assigned whole and reloaded from the database
- [X] T075 [P] [US3] Write `server/routes/api/backupRestores/backupRestores.test.ts` (destination source, `in_place`) and extend `server/routes/api/backupDestinations/backupDestinations.test.ts` for `archives`: only keys under the prefix that match the archive pattern are listed, newest first, with cursor pagination; a key outside the prefix, with `..`, or not matching the pattern is refused; a destination or collection of another team answers 404; a member who does not manage the target is refused; personal collection only for its owner; two concurrent restores of one collection start one and answer 409 for the other; `backupRuns.restore` is written with actor, ip and `{ mode, source, targetCollectionId }`; the route is rate limited

### Implementation for User Story 3

- [X] T076 [US3] Add a streaming `digest()` to `ZipEntryHandle` and make `walk` report skipped and duplicate entry names in `server/utils/ZipHelper.ts`, keeping the existing limits and callers unchanged (research D20)
- [X] T077 [US3] Implement `server/utils/BackupArchiveVerifier.ts` with the steps of research D20 and the result type `verified` | `unsigned` | failure, working on a local temp file with the import limits (FR-033 – FR-035; depends on T076, T050)
- [X] T078 [US3] Add a download stream with a byte counter that aborts at a given limit to `server/storage/backups/BackupStorageClient.ts` and its mock in `server/storage/backups/__mocks__/BackupStorageClient.ts` (research D20 "Download")
- [X] T079 [US3] Add `backupDestinations.archives` to `server/routes/api/backupDestinations/backupDestinations.ts` and `schema.ts`: bounded `ListObjectsV2` scan, archive pattern filter, join to `backup_runs` on `(destinationId, archiveKey)`, admins receive every match with `recorded`, non-admins only matches whose recorded `BackupRun.collectionIds` (data-model.md) intersect the collections on which they hold `restoreFromBackup`, presented as the "Archive (list item)" of contracts/api.md (research D21; FR-036, FR-037)
- [X] T080 [US3] Implement `server/commands/backupInPlaceRestorer.ts`: the per-page logic of research D23 steps 2 – 6 (one transaction per page with request context, id lookup limited to the listed attributes, `Document.restoreTo`, `withTrailingNode` and `DocumentHelper.applyToState` under a `NO_KEY_UPDATE` lock with `lock.of` held through the save, `Revision.createFromDocument`, attachment reuse rule, `attachmentCreator` and reference rewriting) and the structure rebuild of step 7 under a lock on the collection row
- [X] T081 [US3] Implement `server/queues/tasks/BackupRestoreTask.ts` for a destination source and `in_place` mode: download to a temp file removed in `finally`, verify, check the record rule for the key and the non-admin collection filter (research D21), re-check the actor and target before each page (research D23 step 1), call T080, write `BackupRun.progress` and `BackupRun.summary` (data-model.md) at most once per second, and finish through the locked terminal write of T019 (FR-038, FR-045; depends on T077, T078, T080)
- [X] T082 [US3] Create `server/routes/api/backupRestores/schema.ts`, `backupRestores.ts` and `index.ts` with `backupRestores.create` for a destination source and `in_place` mode as specified in contracts/api.md "backupRestores" (`restoreBackups`, `restoreFromBackup` on the target, key validation, record check for non-admins, queued run inserted first with the unique violation turned into 409, task enqueued from `afterCommit`, `rateLimiter`), and mount the router in `server/routes/api/index.ts` (depends on T081)
- [X] T083 [US3] Send `backupRuns.create` and `backupRuns.update` of restore runs as the presented run to `user-<startedById>` in `server/queues/processors/WebsocketsProcessor.ts`, with a case in `server/queues/processors/WebsocketsProcessor.test.ts`
- [X] T084 [P] [US3] Add `archives()` (cursor paginated) to `app/stores/BackupDestinationsStore.ts` and a `restore()` action to `app/stores/BackupRunsStore.ts`
- [X] T085 [US3] Create `app/components/BackupRestoreDialog.tsx`: destination picker, archive list newest first with schedule name, size and time, **Restore in place** with the target defaulting to the archive's own collection, live progress (pages and attachments) from the socket with a polling fallback through `backupRuns.info`, and a summary with every count of `BackupRun.summary`, the verification status and a link to the collection (FR-036, FR-040, FR-045; depends on T084)
- [X] T086 [US3] Add a **Restore from backup** action to `app/actions/definitions/collections.tsx` and to `app/hooks/useCollectionMenuAction.tsx`, visible only when the collection's policies include `restoreFromBackup`, opening the dialog of T085 (FR-041)
- [X] T087 [US3] Update the restore run in `app/stores/BackupRunsStore.ts` from the presented payload of restore-run socket events in `app/components/WebsocketProvider.tsx`

**Checkpoint**: User Stories 1 – 3 work; the P1 scope is complete

---

## Phase 6: User Story 4 - Collection managers run their own backups (Priority: P2)

**Goal**: Non-admin collection managers add destinations and schedules for collections they manage and share the upkeep of a schedule, without being able to redirect, widen or see what they do not manage; admins can switch this off.

**Independent Test**: quickstart.md Scenario 4 — member A (manages X and Y) creates a destination and a schedule; member B (manages Y only) changes its day and pauses it but cannot change destination or prefix, delete it or add a collection they do not manage, sees X only as a count and only archives containing Y; with the toggle off both lose all access while the schedule keeps running.

### Tests for User Story 4 ⚠️

> **NOTE: Write these tests FIRST; they may already pass where US1 – US3 implemented the rule, and every failure is fixed in T092**

- [X] T088 [P] [US4] Complete `server/policies/backupSchedule.test.ts`, `server/policies/backupRun.test.ts` and `server/policies/backupDestination.test.ts` with the full matrix of research D10: manager of all, manager of some, member managing none, viewer, guest and user of another team; a deleted collection in the schedule blocks `redirect` and `delete`; workspace schedules invisible to non-admins; manager toggle off; workspace switch off; cloud without the plan feature
- [X] T089 [P] [US4] Extend `server/routes/api/backupSchedules/backupSchedules.test.ts` with non-admin cases for the acceptance scenarios of User Story 4: creating with a collection that is viewable but not managed refused; manager of some may change name, timing, retention, pause, resume and run; the same person changing `destinationId` or `prefix` or deleting is refused; adding a managed collection saved and adding or removing an unmanaged one refused; removing the last collection refused; `scope: workspace` refused; `list` omits workspace schedules and schedules in which the actor manages nothing; hidden collections appear only in `hiddenCollectionCount`; with the toggle off every route answers an authorization error for a non-admin while the schedule's due run still happens
- [X] T090 [P] [US4] Extend `server/routes/api/backupDestinations/backupDestinations.test.ts` and `server/routes/api/backupRuns/backupRuns.test.ts` with non-admin cases: every manager lists all destinations; a creator cannot update or delete once an admin's schedule uses the destination; a non-admin cannot create a server-credential destination; `archives` returns only recorded archives containing a collection the actor manages, with only those collection names; run history of a schedule is readable by a manager of one of its collections with other collections as a count; runs of a deleted schedule are admin only
- [X] T091 [P] [US4] Extend `server/routes/api/backupRestores/backupRestores.test.ts` with non-admin cases: a key without a run record refused; a key whose recorded collections the actor does not manage refused with the same answer as a missing key; with the toggle off the request is refused

### Implementation for User Story 4

- [X] T092 [US4] Fix every gap found by T088 – T091 in `server/policies/backupDestination.ts`, `server/policies/backupSchedule.ts`, `server/policies/backupRun.ts`, `server/commands/backupScheduleSaver.ts` and the route files under `server/routes/api/backupSchedules/`, `server/routes/api/backupDestinations/` and `server/routes/api/backupRuns/`, so that the matrix passes (FR-012, FR-016, FR-019 – FR-021, FR-037, FR-048 – FR-050)
- [X] T093 [US4] Add the **Collection managers can set up backups** toggle (on by default, admins only) to the settings panel in `app/scenes/Settings/Backups.tsx`, saved through `teams.update` (FR-047)
- [X] T094 [P] [US4] Limit the collection picker in `app/scenes/Settings/components/BackupScheduleForm.tsx` to collections whose policies include `backup`, hide **Whole workspace** for non-admins, and disable destination, prefix and removal of unmanaged collections when the schedule's policies lack `redirect`
- [X] T095 [P] [US4] Show hidden collections as a count (for example "1 other collection") in `app/scenes/Settings/components/BackupScheduleListItem.tsx` and `app/scenes/Settings/components/BackupRunHistory.tsx`, and enable the entries of `app/menus/BackupScheduleMenu.tsx` and `app/menus/BackupDestinationMenu.tsx` strictly from the object's policies (FR-020)

**Checkpoint**: User Stories 1 – 4 work independently

---

## Phase 7: User Story 5 - Restore as a new collection, or from an uploaded archive (Priority: P2)

**Goal**: Someone who can create collections restores an archive from a destination or an uploaded zip (including an older JSON export) as a new collection with new page ids; archives without a manifest are labelled "Created outside Scheduled Backups".

**Independent Test**: quickstart.md Scenario 5 — upload a JSON export made by Settings → Export and restore it as a new collection: a new collection with new page ids appears and the dialog and history show "Created outside Scheduled Backups"; a non-admin restoring an archive of X and Y gets only the collection they manage.

### Tests for User Story 5 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T096 [P] [US5] Extend `server/queues/tasks/JSONAPIImportTask.test.ts`: with `scratch.collectionIds` only the listed collections are imported; an import without the field (queued before the change) imports everything
- [X] T097 [P] [US5] Extend `server/routes/api/attachments/attachments.test.ts`: `preset: "backupRestore"` requires `restoreBackups`, stores the preset, is private, expires after 24 hours and uses the import size limit; guests and viewers are refused
- [X] T098 [P] [US5] Extend `server/queues/tasks/BackupRestoreTask.test.ts` and `server/routes/api/backupRestores/backupRestores.test.ts` for `new_collection` mode and the upload source: an attachment with another preset, of another user or of another team answers 404; `createCollection` is required; a verified archive creates an import whose `scratch.collectionIds` holds only the collections the actor may restore; an unsigned upload is accepted with `verification: "unsigned"`; a recorded destination key without a valid manifest fails as changed; a non-admin with no manageable collection in the archive gets "Nothing to restore"; collections that no longer exist are restorable by admins only; an attachment id of another team is never linked; the new collection is private unless a permission was chosen
- [X] T099 [P] [US5] Write `server/queues/processors/BackupRestoreImportProcessor.test.ts`: the import's terminal state, counts and created collection id are copied onto the run once; a late `imports.update` does not change a terminal run; a cancelled import ends the run as failed

### Implementation for User Story 5

- [X] T100 [US5] Create migration `server/migrations/<ts>-add-preset-to-attachments.js` and add the `preset` attribute to `server/models/Attachment.ts`, as defined in data-model.md "Changes to existing tables" (`attachments.preset`)
- [X] T101 [P] [US5] Add `AttachmentPreset.BackupRestore` to `shared/types/attachments.ts` and its acl, expiry and size limit to `server/models/helpers/AttachmentHelper.ts` (data-model.md "Shared types and constants", research D21)
- [X] T102 [US5] Accept `preset: "backupRestore"` in `server/routes/api/attachments/schema.ts` and `server/routes/api/attachments/attachments.ts`, authorised with `restoreBackups` on the team and stored in the new column (depends on T100, T101)
- [X] T103 [P] [US5] Add the optional `collectionIds` to the JSON import scratch type in `shared/schema.ts` (data-model.md "Changes to existing tables", `imports`) and make `processBootstrap` in `server/queues/tasks/JSONAPIImportTask.ts` skip collection files whose id is not listed when the list is present (research D22)
- [X] T104 [US5] Extend `server/queues/tasks/BackupRestoreTask.ts` with the upload source (read from Outline's storage with the same limits) and `new_collection` mode: verify, filter to the collections the actor may restore, stage the verified file as an expiring attachment owned by the actor, create the `Import` with `scratch.storageKey` and `scratch.collectionIds`, and store `BackupRun.importId` and `BackupRun.attachmentId` (data-model.md) on the run (research D21, D22; FR-038 – FR-040, FR-044; depends on T103)
- [X] T105 [US5] Extend `server/routes/api/backupRestores/schema.ts` and `backupRestores.ts` with the `{ attachmentId }` source, `new_collection` mode (additionally `createCollection`) and the optional `permission`, as specified in contracts/api.md "backupRestores" (FR-039, FR-041; depends on T102, T104)
- [X] T106 [US5] Implement `server/queues/processors/BackupRestoreImportProcessor.ts` listening to `imports.update`: reload the run under a row lock, copy the import's state and counts and `BackupRun.targetCollectionId` (data-model.md) onto it without overwriting a terminal state, and emit `backupRuns.update` (research D22)
- [X] T107 [US5] Extend `app/components/BackupRestoreDialog.tsx` with **Upload an archive** (through `attachments.create` with the new preset), the **Restore as new collection** mode with a default-permission choice, the "Created outside Scheduled Backups" label, and the source-collection choice when an archive has several collections; offer the dialog from `app/scenes/Settings/Backups.tsx` to people with `restoreBackups` and `createCollection`
- [X] T108 [P] [US5] Show the verification status, including "Created outside Scheduled Backups", for restore runs in `app/scenes/Settings/components/BackupRunHistory.tsx` (FR-034)

**Checkpoint**: User Stories 1 – 5 work independently

---

## Phase 8: User Story 6 - Know that backups are working (Priority: P3)

**Goal**: Viewers see "Last backed up …" on a collection's Overview, the people responsible are told once when a schedule fails three times in a row, changes appear in the audit trail, and runs are measured.

**Independent Test**: quickstart.md Scenario 6 — break a destination's secret, fail three runs and receive exactly one in-app notification and one email; fix it, run again and see the Overview indicator update without a reload; the audit log lists the changes without secret values.

### Tests for User Story 6 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T109 [P] [US6] Write `server/queues/tasks/BackupFailedNotificationsTask.test.ts` and extend `server/queues/tasks/BackupRunTask.test.ts`: the third consecutive failure (or skip for no collections) schedules the task once, a fourth does not, and a new streak after a success does again; recipients are active admins plus the creator only when active and able to `read` the schedule; suspended users and users with the event type switched off receive nothing; a queue failure does not fail the run's transaction
- [X] T110 [P] [US6] Extend `server/emails/templates/NotificationEmails.test.ts` for `BackupFailedEmail`: the send path returns false from `beforeSend` for an unsubscribed or missing recipient and the mailer is not called; the body names the schedule and the short reason and contains no secret or raw storage response
- [X] T111 [P] [US6] Extend `server/routes/api/collections/collections.test.ts` and `server/queues/processors/WebsocketsProcessor.test.ts`: `collections.info` returns `lastBackedUpAt` to a viewer with nothing about the schedule or destination and null when there is no completed run; `collections.list` runs no additional query per row; `collections.backed_up` goes to `collection-<id>` with `{ id, lastBackedUpAt }` only
- [X] T112 [P] [US6] Write `shared/utils/EventHelper.test.ts` asserting the ten event names of contracts/api.md "Audit events" are in `AUDIT_EVENTS`, and extend `server/routes/api/backupDestinations/backupDestinations.test.ts` to assert that the stored events carry actor, ip and changed field names and that neither `changes` nor `data` contains a secret value or Check connection text

### Implementation for User Story 6

- [X] T113 [US6] Create migration `server/migrations/<ts>-add-backup-schedule-id-to-notifications.js` (index created concurrently) and add `backupScheduleId` with its association to `server/models/Notification.ts`, as defined in data-model.md "Changes to existing tables" (`notifications.backupScheduleId`)
- [X] T114 [P] [US6] Add `NotificationEventType.BackupFailed` with its default to `shared/types/notifications.ts` (data-model.md "Shared types and constants") and render it in `app/models/Notification.ts` (subject and link to Settings → Backups) and in the event list of `app/scenes/Settings/Notifications.tsx`
- [X] T115 [P] [US6] Create `server/emails/templates/BackupFailedEmail.tsx` with the schedule name and the short reason, reloading the recipient and checking the subscription in `beforeSend` (research D17, D18; FR-028)
- [X] T116 [US6] Implement `server/queues/tasks/BackupFailedNotificationsTask.ts` creating `Notification` rows for the recipients of research D17, and wire `BackupFailed` through `server/queues/processors/NotificationsProcessor.ts` and `server/queues/processors/EmailsProcessor.ts` (depends on T113 – T115)
- [X] T117 [US6] In `server/queues/tasks/BackupRunTask.ts`, schedule `BackupFailedNotificationsTask` from `afterCommit` with non-fatal scheduling when `consecutiveFailures` becomes exactly 3, and emit one `collections.backed_up` event per collection after a completed run (research D17, D24; depends on T116)
- [X] T118 [US6] Add `lastBackedUpAt` to single-collection presentation in `server/presenters/collection.ts`, read from the newest completed backup run containing the collection, and pass it from `collections.info` in `server/routes/api/collections/collections.ts` only (research D24; FR-051)
- [X] T119 [US6] Handle `collections.backed_up` in `server/queues/processors/WebsocketsProcessor.ts`, sending `{ id, lastBackedUpAt }` to the collection room (contracts/api.md "Real-time events")
- [X] T120 [P] [US6] Add `lastBackedUpAt` to `app/models/Collection.ts`, show "Last backed up …" as a relative time in `app/scenes/Collection/components/Overview.tsx`, and update the model from `collections.backed_up` in `app/components/WebsocketProvider.tsx`
- [X] T121 [P] [US6] Add the ten backup event names to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts` and give them readable descriptions wherever the audit log renders event names in `app/` (research D25; FR-052)
- [X] T122 [P] [US6] Record the metrics `backups.run` (tag `outcome`), `backups.run.duration`, `backups.archive.size`, `backups.restore.duration` (tag `mode`) and `backups.check.failed` (tag `provider`) through `server/logging/Metrics.ts` in `server/queues/tasks/BackupRunTask.ts`, `server/queues/tasks/BackupRestoreTask.ts` and `server/storage/backups/BackupStorageClient.ts` (research D25; FR-054)

**Checkpoint**: All user stories are independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span several user stories

- [X] T123 [P] Add a cross-cutting secrecy test to `server/presenters/backupDestination.test.ts`: for every role, no presented destination, schedule or run and no socket payload contains `secretAccessKey`, and a failing run's stored `BackupRun.error` (data-model.md) contains no response body (SC-009, FR-052)
- [X] T124 [P] Add a "feature switched off" test to `server/queues/tasks/DispatchBackupSchedulesTask.test.ts` and `server/routes/api/backupRestores/backupRestores.test.ts`: with `BACKUPS_ENABLED` false or the workspace switch off no run or restore starts, rows are kept, and everything resumes when it is switched back on (FR-049, FR-053)
- [X] T125 Review every new and changed file for the `AGENTS.md` rules: JSDoc on exported members, exports at the top, class member order, early returns, curly braces, no `any`, no new `.md` file outside `specs/`, full-sentence UI strings through `t()` and no manually added translation strings
- [X] T126 [P] Check the Settings → Backups scene, its dialogs and `app/components/BackupRestoreDialog.tsx` at mobile widths and for keyboard and screen-reader use (labels, roles, focus order), and fix what is found in the files under `app/scenes/Settings/components/`
- [X] T127 Run `yarn tsc`, `yarn lint` and `yarn format`, then the test files listed in quickstart.md "Automated checks", and fix every failure
- [ ] T128 Run quickstart.md Scenarios 1 – 6 and the database spot checks against MinIO (the `verify-outline` skill can drive the app) and record any deviation from the expected results as a new task in `specs/001-scheduled-backups/tasks.md`
  - Not run (2026-12-25): the implementation environment has no S3-compatible store (the `minio/minio` image cannot be pulled and no MinIO binary is available), no browser for Playwright and no `rsync` for the `verify-outline` launcher, so Scenarios 1 – 6 were not exercised against a live instance. Done instead: `tsc`, `yarn lint`, `oxfmt` on every changed file, the production `vite build` and server build, the five new migrations applied, reverted and re-applied on an empty database, and the automated test files (storage client mocked). This task stays open until the scenarios are run by hand.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3 – 8)**: All depend on Foundational phase completion; dependencies between stories are listed below
- **Polish (Phase 9)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─▶ US3 ─▶ US5
                           │      │      │
                           │      │      └────▶ US4 (tests and UI states over US1 – US3)
                           │      └───────────▶ US6
                           └── MVP
```

- **User Story 1 (P1)**: Starts after Foundational. No dependency on other stories.
- **User Story 2 (P1)**: Needs a destination and the storage client from US1 (T031, T035).
- **User Story 3 (P1)**: Needs archives written by US2 (T050 signer, T055 run task) and the storage client. Its verifier and in-place restorer can be built and unit-tested in parallel with US2 once T050 exists.
- **User Story 4 (P2)**: Exercises the routes and policies of US1 – US3 as a non-admin; start after US3 (the destination and schedule parts can start after US2).
- **User Story 5 (P2)**: Extends `BackupRestoreTask`, `backupRestores.create` and the dialog from US3 (T081, T082, T085).
- **User Story 6 (P3)**: Extends `BackupRunTask` from US2 (T055); independent of US3 – US5.

### Within Each User Story

- Tests are written first and fail before the implementation they cover
- Models before commands and tasks, commands and tasks before routes, routes before client
- Tasks that change the same file run in the order of their ids (`server/routes/api/index.ts`, `server/storage/backups/BackupStorageClient.ts`, `server/queues/processors/WebsocketsProcessor.ts`, `server/queues/tasks/BackupRunTask.ts`, `server/queues/tasks/BackupRestoreTask.ts`, `app/scenes/Settings/Backups.tsx`, `app/components/WebsocketProvider.tsx`, `app/components/BackupRestoreDialog.tsx`)
- Migrations T014 → T015 → T016 run in order because of their foreign keys

### Parallel Opportunities

- Setup: T002 – T006 in parallel
- Foundational: T008, T009, T011, T012, T013 in parallel; T017 – T019 in parallel after the migrations; T021 and T023 alongside
- Every story: all of its test tasks in parallel
- US1: T029, T030 together; then T032 – T034 and T036 together; T038 alongside T037
- US2: T050, T051 together; T056 – T060 together after T055; T065 with the server work; T067, T068 together
- US3: T076 – T078 on the server while T084 starts on the client
- US4: T093 – T095 together after T092
- US5: T101, T103 together; T108 alongside T107
- US6: T114, T115, T120, T121, T122 together
- With several developers: after US2, one continues with US3 while another takes US6

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Write server/storage/backups/BackupEndpointValidator.test.ts"
Task: "Write server/storage/backups/BackupStorageClient.test.ts"
Task: "Write server/policies/backupDestination.test.ts"
Task: "Write server/routes/api/backupDestinations/backupDestinations.test.ts"

# Then the independent server pieces together:
Task: "Export the request-filtering agent factory from server/utils/fetch.ts"
Task: "Implement server/storage/backups/BackupEndpointValidator.ts"

# After the storage client (T031), these files in parallel:
Task: "Implement server/policies/backupDestination.ts"
Task: "Implement server/presenters/backupDestination.ts"
Task: "Create server/routes/api/backupDestinations/schema.ts"
Task: "Create app/models/BackupDestination.ts and app/stores/BackupDestinationsStore.ts"
```

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together (T040 – T048), then:
Task: "Implement server/utils/BackupSigner.ts"
Task: "Add an optional digest recorder to addToArchive in server/models/helpers/AttachmentHelper.ts"

# After BackupRunTask (T055):
Task: "Implement server/queues/tasks/DispatchBackupSchedulesTask.ts"
Task: "Implement ErrorTimedOutBackupRunsTask.ts and CleanupBackupRunsTask.ts"
Task: "Implement server/policies/backupSchedule.ts and server/policies/backupRun.ts"
Task: "Implement server/presenters/backupSchedule.ts and server/presenters/backupRun.ts"
Task: "Create the zod schemas for backupSchedules and backupRuns"
```

## Parallel Example: User Story 3

```bash
# Launch all tests for User Story 3 together (T071 – T075), then:
Task: "Add a streaming digest() to ZipEntryHandle in server/utils/ZipHelper.ts"
Task: "Add a download stream with a byte counter to server/storage/backups/BackupStorageClient.ts"
Task: "Add archives() to app/stores/BackupDestinationsStore.ts and restore() to app/stores/BackupRunsStore.ts"
```

## Parallel Example: User Stories 4 – 6

```bash
# US4, after the fixes of T092:
Task: "Limit the collection picker in BackupScheduleForm.tsx"
Task: "Show hidden collections as a count in BackupScheduleListItem.tsx and BackupRunHistory.tsx"

# US5:
Task: "Add AttachmentPreset.BackupRestore to shared/types/attachments.ts and AttachmentHelper.ts"
Task: "Add optional collectionIds to shared/schema.ts and JSONAPIImportTask.ts"

# US6:
Task: "Add NotificationEventType.BackupFailed and render it in the client"
Task: "Create server/emails/templates/BackupFailedEmail.tsx"
Task: "Add lastBackedUpAt to app/models/Collection.ts and Overview.tsx"
Task: "Add the backup event names to AUDIT_EVENTS in shared/utils/EventHelper.ts"
Task: "Record the backup metrics through server/logging/Metrics.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md Scenario 1
5. Demo if ready. User Story 1 is the first milestone of the spec and proves the security-sensitive part (secrets, outbound rule), but it writes no archive yet; the first increment with customer value is US1 + US2.

### Incremental Delivery

1. Setup + Foundational → Settings → Backups exists and can be switched on
2. US1 → destinations can be connected and checked (MVP)
3. US2 → archives are written on schedule with retention (goal G1)
4. US3 → restore in place (goal G2); the P1 scope is complete and is the candidate for the cloud beta
5. US4 → collection managers verified end to end (goal G3)
6. US5 → restore as new collection and uploads
7. US6 → indicator, failure notices, audit names and metrics
8. Polish → full validation with quickstart.md

### Parallel Team Strategy

1. The team completes Setup and Foundational together
2. Developer A takes US1 server, Developer B US1 client
3. After US1: A takes the archive writer and run task (US2), B the schedule routes and UI (US2), C starts the verifier and in-place restorer of US3 as soon as T050 exists
4. After US2: A takes US6, B and C finish US3, then US4 and US5

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Run single test files with `yarn test path/to/file.test.ts`; avoid the full suites
- Commit after each task or logical group
- Stop at any checkpoint to validate the story with the matching quickstart.md scenario
- JSON and array attributes (`collectionIds`, `progress`, `summary`, `lastCheck`, `warnings`) are replaced, never mutated in place, and tests reload the row to verify persistence
- Background work that depends on a transaction is scheduled from `afterCommit` with non-fatal scheduling
- `.specify/memory/constitution.md` is still the unfilled template, so it adds no gates; the gates of plan.md "Constitution Check" (taken from `AGENTS.md`) apply to every task
