---

description: "Task list for implementing Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/api.md, contracts/archive-format.md, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but plan.md lists collocated `(+test)` files, quickstart.md lists the automated test files that must pass, and the repository's `AGENTS.md` requires collocated unit tests for business logic. Test tasks are therefore generated for those files. Write them first in each story and make sure they fail before you implement. Server tests that use `vi.mock` must start with `// @vitest-isolate true`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment.

**Field constraints**: `data-model.md` is the canonical source for field types, nullability, defaults, enum values and validation rules. Tasks cite fields as `data-model.md` `Entity.field` and do not restate those rules. A rule is only written out when a task adds to or narrows it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Every task names exact file paths

## Path Conventions

Web application monorepo (plan.md "Project Structure"): `server/` (Koa API, Sequelize, Bull tasks), `shared/` (types, utils), `app/` (React + MobX). Tests sit beside their sources as `*.test.ts`. There are no separate test directories.

## Decisions made during task generation

No one was available to answer questions, so these choices were made here. `/speckit-analyze` can review them.

- **D1 – Recording "Skipped because paused/disabled" (US2 #4, US6 #3)**: `data-model.md` `BackupSchedule.nextRunAt` is null while a schedule is paused or unavailable. So the scheduler can't find those schedules through `nextRunAt`. Instead, each `BackupSchedulerTask` tick also looks at paused schedules (and, if the workspace is unavailable, at every schedule of that workspace). For each one it computes the first slot after `max(lastRunAt, pausedAt, createdAt)` with `BackupScheduleHelper`. When that slot is due, it records one `skipped` run and sets `lastRunAt` to the slot. This needs no change to the canonical field definitions.
- **D2 – Shared JSON export writer location**: research R8 offers two locations. We use `server/models/helpers/JSONExportWriter.ts`, so `ExportJSONTask` doesn't import from the backups folder.
- **D3 – Restore verifier/authorizer files**: plan.md names `BackupArchiveReader.ts` and research R11 names `BackupArchiveVerifier`/`BackupRestoreAuthorizer`. Both concepts get their own file: `server/utils/backups/BackupArchiveReader.ts` (open, verify, list headers) and `server/utils/backups/BackupRestoreAuthorizer.ts` (authorization).
- **D4 – Placement of US1 #8 (delete refused while used)**: this check needs the `backup_schedules` table, so it is implemented in the US2 phase.
- **D5 – Hidden collection count (FR-015)**: the schedule presenter hides unreadable collections from the start in US2, because that is the safe default. US5 adds the tests for the partial-manager scenarios.
- **D6 – Restore-as-new state mirroring**: the `BackupRun` linked through `importId` is updated where `ImportsProcessor` marks an import completed or errored. The run is not polled.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, shared enums, presets and operator configuration used by every story

- [X] T001 Add `@smithy/node-http-handler` and `@date-fns/tz` as direct dependencies in `package.json`. Use the versions already resolved in `yarn.lock`, then run `yarn install` (research R3, R4)
- [X] T002 [P] Create `shared/types/backups.ts` with the enums `BackupProvider`, `BackupFrequency`, `BackupRunType`, `BackupRunState`, `BackupCheckStep`, `BackupRunTrigger`, `BackupSkipReason`, `BackupVerification` and the interfaces `BackupCheckStepResult`, `BackupCheckResult`, `BackupRestoreOptions`, `BackupRunProgress`, `BackupRunSummary`, `BackupRestoreSummary`, all with JSDoc. Enum values and shapes come from data-model.md §7 and from data-model.md `BackupRun.trigger`, `BackupRun.skipReason`, `BackupRun.verified`, `BackupRun.options`, `BackupRun.progress`, `BackupRun.summary`. Re-export the file from `shared/types/index.ts`
- [X] T003 [P] Create `shared/utils/BackupProviders.ts` with a preset per data-model.md `BackupDestination.provider` (endpoint template, default `forcePathStyle`, default region `auto` where the provider ignores it, per data-model.md `BackupDestination.region`). Presets only pre-fill values (FR-002). Add JSDoc
- [X] T004 [P] Add a `BackupValidation` block to `shared/validations.ts` with min/max limits for data-model.md `BackupDestination.name`, `BackupDestination.prefix`, `BackupDestination.bucket`, `BackupSchedule.name`, `BackupSchedule.folder`, `BackupSchedule.retention`, `BackupSchedule.hour`, `BackupSchedule.weekday`, plus the 2,000-character message cap from data-model.md `BackupCheckStepResult.message` / `BackupRun.error`
- [X] T005 [P] Add `SCHEDULED_BACKUPS_ENABLED`, `SCHEDULED_BACKUPS_BETA`, `BACKUP_SERVER_CREDENTIALS_ENABLED`, `BACKUP_MAX_ARCHIVE_SIZE` and `BACKUP_RUN_TIMEOUT` to `server/env.ts`, with the validators and defaults from contracts/api.md "Operator configuration", and document them as comments in `.env.sample`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Gating, team-level policies and the storage/path/error/SSRF helpers that every story's server code relies on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 [P] Add `TeamPreference.ScheduledBackups` and `TeamPreference.ManagersCanSetUpBackups` with their defaults to `shared/types/team.ts` (`TeamPreferences` type and defaults map) (data-model.md §5 `TeamPreference.ScheduledBackups`, `TeamPreference.ManagersCanSetUpBackups`)
- [X] T007 [P] Add `PlanFeature.ScheduledBackups` and `PlanFeature.HourlyBackups` to `shared/types/plans.ts`, and exclude `HourlyBackups` from `Plan.Business` in `shared/utils/PlanHelper.ts` (data-model.md §5 `PlanFeature.ScheduledBackups`, `PlanFeature.HourlyBackups`; research R13)
- [X] T008 [P] Add the hidden `TeamFlag.ScheduledBackups` to `server/models/Team.ts` (data-model.md §5 `TeamFlag.ScheduledBackups`)
- [X] T009 Create `server/utils/backups/BackupHelper.ts` with these functions: `isAvailable(team)`, which combines `env.SCHEDULED_BACKUPS_ENABLED`, the beta flag when `env.isCloudHosted && env.SCHEDULED_BACKUPS_BETA`, `PlanFeature.ScheduledBackups` (enforced on cloud only) and `TeamPreference.ScheduledBackups`; `managersAllowed(team)`; `canSetUpBackups(user)`, which allows admins and, while the toggle is on, users who manage at least one collection; `isHourlyAllowed(team)`; `serverCredentialsAllowed()`, which is `!env.isCloudHosted && env.BACKUP_SERVER_CREDENTIALS_ENABLED`. Add JSDoc (research R13, FR-037, FR-038) (depends on T005–T008)
- [X] T010 [P] Write `server/utils/backups/BackupHelper.test.ts`. Cover the env off, cloud beta with and without the flag, plan gating on cloud vs self-hosted, the preference off, the manager toggle, and viewer/guest/admin/manager combinations
- [X] T011 Create `server/policies/backup.ts` with the team abilities `listBackupDestinations`, `createBackupDestination`, `createBackupSchedule`, `listBackupSchedules`, `listBackupRuns`, `restoreBackup` and `createHourlyBackupSchedule`, built on `BackupHelper`. Viewers and guests are always denied (FR-037). Register it in `server/policies/index.ts` so `presentPolicies` for the team returns the abilities (contracts/api.md "teams (modified)") (depends on T009)
- [X] T012 [P] Write `server/policies/backup.test.ts`. Cover each ability for admin, manager (toggle on/off), member who manages nothing, viewer and guest, and the feature unavailable
- [X] T013 Accept `preferences.scheduledBackups` and `preferences.managersCanSetUpBackups` as booleans in `server/routes/api/teams/schema.ts` (admin-only through the existing team `update` policy), and confirm `server/presenters/team.ts` returns them (FR-036)
- [X] T014 [P] Add `BackupDestinationEvent`, `BackupScheduleEvent` and `BackupRunEvent` with the names listed in data-model.md §6 to the event union in `server/types.ts`. `data` holds names and changed field names only, never `secretAccessKey`
- [X] T015 [P] Create `server/utils/backups/BackupErrorHelper.ts` with `describe(error)`, which returns `{ status, code, message }` from AWS SDK errors (parsed `Code`/`Message`, or the raw `$response` body for non-XML responses) and maps aborts to `"Timed out"`. It strips control characters, truncates per data-model.md `BackupCheckStepResult.message` and `BackupRun.error`, and never includes request headers, credentials or signed URLs (research R5). Write `server/utils/backups/BackupErrorHelper.test.ts` covering HTML bodies, 2,000+ character bodies and secret-bearing request metadata
- [X] T016 [P] Create `server/utils/backups/BackupPathHelper.ts` with `normalizePrefix`, `normalizeFolder`, `folderKey(prefix, folder)`, `archiveKey(prefix, folder, date)`, `isArchiveName(name)` (`^\d{4}-\d{2}-\d{2}T\d{6}Z\.zip$`), `isNestedOrEqual(a, b)` and `checkKey(prefix)`, implementing the rules for data-model.md `BackupDestination.prefix`, `BackupSchedule.folder` and `BackupSchedule.folderKey` (research R9; contracts/archive-format.md "Location and naming")
- [X] T017 [P] Write `server/utils/backups/BackupPathHelper.test.ts`. Cover `..`, `.`, empty segments, a leading `/`, backslashes, control characters, case-insensitive folder keys, prefix-of detection, the archive name format and rejection of non-archive names
- [X] T018 [P] Create `server/utils/backups/BackupEndpointValidator.ts` with `validate(url)`. It enforces data-model.md `BackupDestination.endpoint` (http/https, no userinfo, query or fragment), resolves every A/AAAA record and calls `validateIPAddress` with `env.ALLOWED_PRIVATE_IP_ADDRESSES`. It throws `ValidationError` with the messages from contracts/api.md "backupDestinations" validation errors (FR-003)
- [X] T019 [P] Write `server/utils/backups/BackupEndpointValidator.test.ts`. Cover loopback, link-local, `169.254.169.254`, RFC1918 and IPv6 private addresses being refused, an allow-listed private address being accepted over plain http, and malformed URLs
- [X] T020 Create `server/utils/backups/BackupStorageClient.ts`. Its factory takes a `BackupStorageConfig` interface (endpoint, region, bucket, forcePathStyle, credentials or server-credentials flag) and builds an `S3Client` whose `NodeHttpHandler` uses new `RequestFilteringHttpAgent`/`RequestFilteringHttpsAgent` instances from `server/utils/requestFilteringAgent`, with `allowIPAddressList: env.ALLOWED_PRIVATE_IP_ADDRESSES`. It exposes `putObject`, `listObjects` (prefix, delimiter, continuation token), `getObject`, `deleteObject`, `deleteObjects`, `upload` (`@aws-sdk/lib-storage` multipart, `leavePartsOnError: false`, abort on failure) and `downloadToTmpFile(key, maxBytes)`, which enforces the limit while streaming. Each call accepts an `AbortSignal`. Credentials are omitted only when the config requests server credentials and `BackupHelper.serverCredentialsAllowed()` is true (research R4; implements data-model.md `BackupDestination.useServerCredentials`, `BackupDestination.forcePathStyle`, `BackupDestination.region`) (depends on T009)

**Checkpoint**: Gating, team policies and storage helpers are ready. User story work can begin.

---

## Phase 3: User Story 1 - Connect a backup destination (Priority: P1) 🎯 MVP

**Goal**: Admins (and managers while allowed) can add, edit, check and delete S3-compatible destinations. Secrets are write-only and private-network endpoints are refused.

**Independent Test**: Add a MinIO destination, run Check connection and see four passes. Break the secret and see the failing write step with the HTTP status and provider message, with the later steps marked as not run. Edit only the prefix with the secret left empty and see the check still pass. `backupDestinations.info` shows `hasSecret`/`secretLastFour` and no secret (quickstart.md §1).

### Tests for User Story 1 ⚠️

- [X] T021 [P] [US1] Write `server/models/BackupDestination.test.ts`. Cover that `secretAccessKey` is stored encrypted and decrypted on read, `secretLastFour`/`secretUpdatedAt` are derived when a new secret is written, changing `endpoint` or `bucket` resets `lastCheckedAt`/`lastCheckResult`, and the secret is excluded from changesets
- [X] T022 [P] [US1] Write `server/utils/backups/BackupConnectionChecker.test.ts` (`// @vitest-isolate true`, mock `BackupStorageClient`). Cover four passes with the test file deleted, failure at each step with later steps `not_run`, a 20 s per-step timeout reported as `"Timed out"`, the body read back not matching, and message truncation
- [X] T023 [P] [US1] Write `server/commands/backupDestinationCreator.test.ts` and `server/commands/backupDestinationUpdater.test.ts`. Cover a missing key pair without server credentials, server credentials as non-admin, on cloud and with the env off, an empty secret keeping the stored value, switching off server credentials without a key pair, and audit events without the secret
- [X] T024 [P] [US1] Write `server/routes/api/backupDestinations/backupDestinations.test.ts` for `list`, `info`, `create`, `update`, `delete` and `check` (saved, unsaved, and `id` with an inline override). Cover 403 for viewers, guests and the manager with the toggle off; 403 when unavailable; that edit and delete are limited to admin and creator; the private-address refusal with no connection attempted; that no response, event or log line contains `secretAccessKey` (spy on the Logger); and the `lastCheckedAt`/`lastCheckResult` persistence rules from contracts/api.md

### Implementation for User Story 1

- [X] T025 [US1] Create the migration `server/migrations/<timestamp>-create-backup-destinations.js` with `yarn sequelize migration:create --name=create-backup-destinations`, defining every column of data-model.md §1 (`BackupDestination.id`, `BackupDestination.teamId`, `BackupDestination.createdById`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.useServerCredentials`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.secretLastFour`, `BackupDestination.secretUpdatedAt`, `BackupDestination.lastCheckedAt`, `BackupDestination.lastCheckResult`) and the `(teamId)` index
- [X] T026 [US1] Create `server/models/BackupDestination.ts` (sequelize-typescript, `@Encrypted` + `@SkipChangeset` on `secretAccessKey`, hooks that derive `secretLastFour`/`secretUpdatedAt` and reset the check fields), with column validation for data-model.md `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.secretLastFour`, `BackupDestination.lastCheckResult`, and a `toStorageConfig()` method returning `BackupStorageConfig`. Export it from `server/models/index.ts` (depends on T025)
- [X] T027 [P] [US1] Add `buildBackupDestination(overrides)` to `server/test/factories.ts` (depends on T026)
- [X] T028 [P] [US1] Create `server/policies/backupDestination.ts`: `read` for anyone allowed by `createBackupDestination`/`listBackupDestinations` in the same team (FR-006), and `update`/`delete` for admins or `createdById` (FR-009). Register it in `server/policies/index.ts` (depends on T026)
- [X] T029 [P] [US1] Create `server/presenters/backupDestination.ts`, which returns the shape in contracts/api.md "BackupDestination (response)" with `hasSecret` and never `secretAccessKey` (data-model.md `BackupDestination.secretAccessKey`, `BackupDestination.secretLastFour`, `BackupDestination.secretUpdatedAt`). Export it from `server/presenters/index.ts` (depends on T026)
- [X] T030 [US1] Create `server/utils/backups/BackupConnectionChecker.ts`. `check(config)` runs write → list (MaxKeys 10) → read (compare the body) → delete on `<prefix>/outline-check.txt`, with a 20 s `AbortController` per step, stops at the first failure and returns a `BackupCheckResult` with fields from data-model.md `BackupCheckStepResult.status` and `BackupCheckStepResult.message`. It calls `BackupEndpointValidator.validate` first and increments the metric `backups.check.failed` tagged with `provider` on failure (FR-004, FR-040) (depends on T015, T018, T020)
- [X] T031 [US1] Create `server/commands/backupDestinationCreator.ts`. It validates the endpoint, normalizes the prefix with `BackupPathHelper`, applies the credential rules from data-model.md `BackupDestination.useServerCredentials` and `BackupDestination.accessKeyId`, and saves with `saveWithCtx` so a `backupDestinations.create` event with secret-free data is recorded (FR-001, FR-005, FR-039) (depends on T026, T016, T018)
- [X] T032 [US1] Create `server/commands/backupDestinationUpdater.ts`. An empty or omitted secret keeps the stored value (data-model.md `BackupDestination.secretAccessKey`, FR-007); the command revalidates the endpoint when it changes, applies the credential-switch rules and records a `backupDestinations.update` event that lists `secretAccessKey` by name only (depends on T031)
- [X] T033 [US1] Create `server/routes/api/backupDestinations/schema.ts` (zod schemas for list/info/create/update/delete/check from contracts/api.md, using `BackupValidation` limits) and `server/routes/api/backupDestinations/backupDestinations.ts`, which implements `list`, `info`, `create`, `update`, `delete` and `check`. Routes are thin and use `authorize`, `transaction()` on mutations and `rateLimiter(RateLimiterStrategy.TenPerMinute)` on mutations and `check`. `check` with `id` and no differing inline settings persists `BackupDestination.lastCheckedAt` and `BackupDestination.lastCheckResult` (data-model.md). Add `server/routes/api/backupDestinations/index.ts` and mount the router in `server/routes/api/index.ts` (depends on T028–T032)
- [X] T034 [P] [US1] Create `app/models/BackupDestination.ts` (MobX model mirroring the presenter, with `hasSecret`, `secretLastFour`, `lastCheckResult`) (depends on T002)
- [X] T035 [US1] Create `app/stores/BackupDestinationsStore.ts` with a `check(params)` action that calls `backupDestinations.check`, and register it in `app/stores/RootStore.ts` (depends on T034)
- [X] T036 [US1] Create `app/scenes/Settings/Backups.tsx` (an observer page with General, Destinations and Schedules sections; this task only fills in Destinations: list, add, edit and delete, with the server error shown when delete is refused) and register a lazy-loaded "Backups" entry in `app/hooks/useSettingsConfig.ts`, visible only when the team policy `listBackupDestinations` is true (depends on T035)
- [X] T037 [P] [US1] Create `app/scenes/Settings/components/BackupCheckResults.tsx`. It renders four steps with pass, fail or not-run status, HTTP status, code and message as plain text only (never `dangerouslySetInnerHTML`), with accessible labels (depends on T002)
- [X] T038 [US1] Create `app/scenes/Settings/components/BackupDestinationDialog.tsx` (add/edit form). Choosing a provider pre-fills the endpoint and path style from `shared/utils/BackupProviders.ts`. The secret field is empty on edit and shows "ends in ••••{secretLastFour}". The keys are optional only when the team policy and instance allow server credentials. A Check connection button works on unsaved values and on a saved `id`, using `BackupCheckResults`. After the endpoint or bucket changes, the dialog prompts to check again (depends on T036, T037)

**Checkpoint**: US1 is fully functional. Destinations can be added, checked, edited and deleted through the API and the UI.

---

## Phase 4: User Story 2 - Schedule automatic backups of collections (Priority: P1)

**Goal**: Schedules write signed JSON export v2 archives to `<prefix>/<folder>/<UTC>.zip` on time, apply retention, record run history, notify after three failures and show "Last backed up" on collections.

**Independent Test**: Create a daily schedule for two collections and use Run now. The archive at `outline/<folder>/<UTC>.zip` contains `metadata.json` (`exportVersion: 2`), one JSON file per collection, attachments and `outline-backup/manifest.json` + `.sig`. A second Run now during the run is refused. After more runs than the retention count only the newest N top-level archives remain, and unrelated files and sub-folders are untouched (quickstart.md §2).

### Tests for User Story 2 ⚠️

- [X] T039 [P] [US2] Write `server/utils/backups/BackupScheduleHelper.test.ts`. Cover hourly/daily/weekly next slots in several time zones, a DST spring-forward gap rolling forward, a fall-back repeat running once, a single catch-up after downtime and a time zone change
- [X] T040 [P] [US2] Write `server/utils/backups/BackupManifest.test.ts`. Cover deterministic serialization (key order, sorted `files`), HKDF key derivation per workspace, sign/verify round trip, a different workspace failing, one changed byte or a missing file failing, and unlisted entries being ignored
- [X] T041 [P] [US2] Write `server/models/BackupSchedule.test.ts`. Cover that `collectionIds` is replaced rather than mutated and reloads correctly, that `nextRunAt` is null while paused, and the `folderKey` unique index
- [X] T042 [P] [US2] Write `server/commands/backupScheduleCreator.test.ts` and `server/commands/backupScheduleUpdater.test.ts`. Cover the default folder `slugify(name)` with a `-2` suffix, folder conflict and prefix-of conflict, personal, unknown and other-team collection ids, non-managers refused, pause/resume recomputing `nextRunAt`, and `lastBackedUpAt` being cleared when a collection is no longer covered
- [X] T043 [P] [US2] Write `server/queues/tasks/BackupSchedulerTask.test.ts`. Cover that due schedules are enqueued once across duplicate ticks, that the 5-minute chain reschedules with a slot-based `jobId`, and that paused schedules record a single skipped run per slot (decision D1)
- [X] T044 [P] [US2] Write `server/queues/tasks/BackupScheduleRunTask.test.ts` (`// @vitest-isolate true`, mock `BackupStorageClient`). Cover the archive layout and manifest; that a creator who has been suspended still gets a full backup of current content; that retention deletes only the oldest matching top-level keys and only after success; that exceeding the size limit fails with the limit named and nothing uploaded; that deleted collections are skipped and recorded; "No collections to back up"; the consecutive-failure counter and notification scheduling on the third failure only; the reset on success; and `lastBackedUpAt` with the `backups.complete` event
- [X] T045 [P] [US2] Write `server/queues/tasks/BackupFailedNotificationsTask.test.ts` and extend `server/emails/templates/NotificationEmails.test.ts`. Cover recipients (active admins plus the creator only if active and able to `update`), one in-app notification and email per recipient, no error body or secret in the content, and `beforeSend` returning false for a removed or unsubscribed recipient
- [X] T046 [P] [US2] Write `server/routes/api/backupSchedules/backupSchedules.test.ts` and `server/routes/api/backupRuns/backupRuns.test.ts` (list and info for this story). Cover `run` during an in-progress run returning "A backup is already running for this schedule.", the validation errors from contracts/api.md "backupSchedules", 403 for viewers and guests, and runs listed newest first
- [X] T047 [P] [US2] Extend `server/queues/tasks/ExportJSONTask.test.ts` to assert that the manual JSON export output is unchanged (version 1) after the writer extraction

### Implementation for User Story 2

- [X] T048 [P] [US2] Add `TeamPreference.Timezone` to `shared/types/team.ts`, validate `preferences.timezone` against `Intl.supportedValuesOf("timeZone")` in `server/routes/api/teams/schema.ts`, and add an admin-editable workspace time zone field to `app/scenes/Settings/Details.tsx` (data-model.md §5 `TeamPreference.Timezone`; research R3)
- [X] T049 [US2] Create the migration `server/migrations/<timestamp>-create-backup-schedules.js` with every column of data-model.md §2 (`BackupSchedule.id`, `BackupSchedule.teamId`, `BackupSchedule.createdById`, `BackupSchedule.destinationId` with `ON DELETE RESTRICT`, `BackupSchedule.name`, `BackupSchedule.collectionIds`, `BackupSchedule.folder`, `BackupSchedule.folderKey`, `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.weekday`, `BackupSchedule.minute`, `BackupSchedule.retention`, `BackupSchedule.includeAttachments`, `BackupSchedule.pausedAt`, `BackupSchedule.nextRunAt`, `BackupSchedule.lastRunAt`, `BackupSchedule.lastSuccessAt`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.failureNotifiedAt`) and all four indexes listed there
- [X] T050 [US2] Create the migration `server/migrations/<timestamp>-create-backup-runs.js` with every column of data-model.md §3 (`BackupRun.id`, `BackupRun.teamId`, `BackupRun.type`, `BackupRun.trigger`, `BackupRun.scheduleId`, `BackupRun.scheduleName`, `BackupRun.destinationId`, `BackupRun.createdById`, `BackupRun.importId`, `BackupRun.state`, `BackupRun.skipReason`, `BackupRun.error`, `BackupRun.archiveKey`, `BackupRun.archiveSize`, `BackupRun.verified`, `BackupRun.options`, `BackupRun.progress`, `BackupRun.summary`, `BackupRun.startedAt`, `BackupRun.completedAt`) and all four indexes, including the partial unique index on in-progress runs (depends on T049)
- [X] T051 [P] [US2] Create the migration `server/migrations/<timestamp>-add-last-backed-up-at-to-collections.js` adding data-model.md `Collection.lastBackedUpAt`
- [X] T052 [US2] Create `server/utils/backups/BackupScheduleHelper.ts` with `nextRunAt(schedule, timezone, after)`, which uses `TZDate` from `@date-fns/tz` and follows the DST rules in research R3 for data-model.md `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.weekday`, `BackupSchedule.minute`, and `teamTimezone(team)` (default `UTC`)
- [X] T053 [US2] Create `server/models/BackupSchedule.ts` with associations to Team, User (createdBy), BackupDestination and BackupRun, validation for data-model.md `BackupSchedule.name`, `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.weekday`, `BackupSchedule.retention`, `BackupSchedule.collectionIds`, a `paused` getter from `BackupSchedule.pausedAt`, and a `recomputeNextRunAt(team)` method that sets `BackupSchedule.nextRunAt` with `BackupScheduleHelper`. Add `hasMany BackupSchedule` to `server/models/BackupDestination.ts` and export the model from `server/models/index.ts` (depends on T049, T052)
- [X] T054 [US2] Create `server/models/BackupRun.ts` with validation for data-model.md `BackupRun.type`, `BackupRun.trigger`, `BackupRun.state`, `BackupRun.skipReason`, `BackupRun.verified`, `BackupRun.error`, and helpers `markRunning()`, `markComplete(attrs)`, `markFailed(error)` and `markSkipped(reason)`. These enforce the state transitions in data-model.md §3 and the `BackupSchedule.consecutiveFailures` and `BackupSchedule.failureNotifiedAt` side effects. Export it from `server/models/index.ts` (depends on T050, T053)
- [X] T055 [P] [US2] Add `lastBackedUpAt` (data-model.md `Collection.lastBackedUpAt`) to `server/models/Collection.ts` and `server/presenters/collection.ts` (contracts/api.md "collections (modified)") (depends on T051)
- [X] T056 [P] [US2] Add `buildBackupSchedule(overrides)` and `buildBackupRun(overrides)` to `server/test/factories.ts` (depends on T053, T054)
- [X] T057 [P] [US2] Add `deriveSigningKey(teamId)` (HKDF-SHA256 per contracts/archive-format.md "manifest.sig") to `server/utils/backups/BackupHelper.ts`
- [X] T058 [US2] Create `server/utils/backups/BackupManifest.ts` with `BackupManifestBuilder` (`addEntry(path, size, sha256)`, `serialize()`, `sign(teamId)`), `hashingStream()` (a SHA-256 + size counting `PassThrough`) and `verify({ manifestBytes, signature, teamId })` using `timingSafeEqual` (FR-026; contracts/archive-format.md) (depends on T057)
- [X] T059 [P] [US2] Add a `maxSize` option to `ZipHelper.toTmpFile` in `server/utils/ZipHelper.ts`. It aborts and removes the temp file once the output exceeds the limit, throwing an error that names the limit in human units. Extend `server/utils/ZipHelper.test.ts` (FR-022)
- [X] T060 [US2] Extract per-collection JSON serialization from `server/queues/tasks/ExportJSONTask.ts` into `server/models/helpers/JSONExportWriter.ts` (decision D2), taking `{ collection, structure, includeAttachments, includeEmails, exportVersion, onEntry }`. Version 2 adds `documents[id].collectionId` and `documents[id].index` (contracts/archive-format.md "`<Collection>.json`"). Make `createdById` nullable on `JSONExportMetadata` in `server/types.ts`. Keep `ExportJSONTask` producing version 1 unchanged (depends on T047)
- [X] T061 [US2] Create `server/utils/backups/BackupArchiveWriter.ts` with `write({ team, collections, includeAttachments, scheduleId, runId, actorId })`. It writes `metadata.json` (`exportVersion: 2`), the per-collection JSON from the full `collection.documentStructure` via `JSONExportWriter` (with `includeEmails: false`) and attachments via `AttachmentHelper.addToArchive`, all wrapped in hashing streams. It then adds `outline-backup/manifest.json` and `.sig` and writes to a temp file with `maxSize: env.BACKUP_MAX_ARCHIVE_SIZE`, reading through `sequelizeReadOnly`. It returns `{ path, size, collectionIds, skippedCollectionIds }` (FR-024–FR-026; research R7, R8) (depends on T058–T060)
- [X] T062 [P] [US2] Create `server/policies/backupSchedule.ts` with the US2 baseline: `read` for admins and users who manage at least one listed collection; `update` and `run` for the same set; `updateDestination`, `addCollections`, `removeCollections` and `delete` for admins and users who manage every listed collection. Create `server/policies/backupRun.ts` with `read` for admins, the run's actor and those who can `read` the run's schedule. Register both in `server/policies/index.ts`. Every ability also requires `BackupHelper.canSetUpBackups` (depends on T053, T054)
- [X] T063 [P] [US2] Create `server/presenters/backupSchedule.ts`, which returns the shape in contracts/api.md "BackupSchedule (response)". It names only readable collections and counts the rest in `hiddenCollectionCount` (decision D5), and sets `path`, `timezone` and `wholeWorkspace` from data-model.md `BackupSchedule.collectionIds`. Create `server/presenters/backupRun.ts`, which returns the shape in contracts/api.md "BackupRun (response)". Export both from `server/presenters/index.ts` (depends on T053, T054)
- [X] T064 [US2] Create `server/commands/backupScheduleCreator.ts`. It validates that each id in data-model.md `BackupSchedule.collectionIds` is an active, non-personal collection in the team that the actor can `update` (FR-012). It sets the default `BackupSchedule.folder` (unique slug), computes `BackupSchedule.folderKey`, rejects equal and prefix-of folder keys on the destination (FR-018), sets `BackupSchedule.nextRunAt` and records a `backupSchedules.create` event with request context. Empty `collectionIds` is rejected here with "Only admins can back up the whole workspace." until US6 (depends on T053, T016)
- [X] T065 [US2] Create `server/commands/backupScheduleUpdater.ts`. It covers name, timing, retention, `includeAttachments`, destination, folder and collection changes as allowed by the `backupSchedule` policy; pause and resume (sets data-model.md `BackupSchedule.pausedAt` and recomputes `BackupSchedule.nextRunAt`); and replacing `collectionIds` (never mutating it). It records `backupSchedules.update|pause|resume` events with changed field names, and after commit clears `Collection.lastBackedUpAt` for collections no longer covered by any schedule (research R12) (depends on T064)
- [X] T066 [US2] Create `server/routes/api/backupSchedules/schema.ts`, `server/routes/api/backupSchedules/backupSchedules.ts` and `server/routes/api/backupSchedules/index.ts` for `list` (with optional `collectionId`, combined with `Op.and`), `info`, `create`, `update`, `pause`, `resume`, `run` and `delete` per contracts/api.md. `run` inserts a `pending` `BackupRun` (`trigger: manual`), maps the partial-unique violation to `ValidationError("A backup is already running for this schedule.")`, records `backupSchedules.run` and schedules `BackupScheduleRunTask` from `afterCommit` with non-fatal scheduling (FR-017). Mount the router in `server/routes/api/index.ts` (depends on T062–T065)
- [X] T067 [US2] Create `server/routes/api/backupRuns/schema.ts`, `server/routes/api/backupRuns/backupRuns.ts` and `server/routes/api/backupRuns/index.ts` with `list` (by `scheduleId` or team, filtered to viewable runs, newest first, paginated) and `info`. Mount the router in `server/routes/api/index.ts` (depends on T062, T063)
- [X] T068 [US2] Refuse `backupDestinations.delete` in `server/routes/api/backupDestinations/backupDestinations.ts` while any schedule uses the destination, with the message "This destination is used by {names} and {n} other schedules" naming only schedules the actor can `read` (US1 #8, FR-009, decision D4). Add the case to `server/routes/api/backupDestinations/backupDestinations.test.ts` (depends on T053, T062)
- [X] T069 [US2] Create `server/queues/tasks/BackupScheduleRunTask.ts` (input `{ scheduleId, runId?, trigger }`). In a transaction it locks the schedule row (`FOR UPDATE SKIP LOCKED`), rechecks that it is due (scheduled/catch-up), advances data-model.md `BackupSchedule.nextRunAt` to the first slot after now, creates or claims the run and sets `BackupSchedule.lastRunAt`. It then resolves collections, skipping deleted ones and failing with "No collections to back up" if none remain. It builds the archive with `BackupArchiveWriter`, uploads it to `BackupPathHelper.archiveKey` via `BackupStorageClient.upload` (with an SSRF-filtered client), and marks the run complete with data-model.md `BackupRun.archiveKey`, `BackupRun.archiveSize`, `BackupRun.summary`. Only after that it applies retention (delimiter listing, `isArchiveName`, keep the newest `BackupSchedule.retention`), sets `BackupSchedule.lastSuccessAt` and `Collection.lastBackedUpAt`, and emits `backups.complete`. On failure it records the normalized `BackupRun.error`, increments `BackupSchedule.consecutiveFailures` and, at 3 with `failureNotifiedAt` null, schedules `BackupFailedNotificationsTask` from `afterCommit`. Temp files are removed in `finally`, and the task records the metrics `backups.run{outcome}`, `backups.run.duration` and `backups.archive.size` (FR-013, FR-016, FR-019–FR-022, FR-040) (depends on T061, T054, T020)
- [X] T070 [US2] Create `server/queues/tasks/BackupSchedulerTask.ts`, a `CronTask` with `TaskInterval.Hour` that also reschedules itself every 5 minutes with `jobId` `backup-scheduler:<epoch-minute rounded to 5>`. Each tick enqueues `BackupScheduleRunTask` for schedules with `nextRunAt <= now` and `pausedAt IS NULL` in workspaces where `BackupHelper.isAvailable`, and records paused-slot skips (`BackupRun.skipReason` `paused`) as described in decision D1 (research R2; FR-016; US2 #4) (depends on T069)
- [X] T071 [P] [US2] Create `server/queues/tasks/ErrorTimedOutBackupRunsTask.ts` (hourly `CronTask`), which fails runs in `running` for longer than `env.BACKUP_RUN_TIMEOUT` (data-model.md §3), and `server/queues/tasks/CleanupOldBackupRunsTask.ts` (daily, partitioned like `CleanupOldEventsTask`), which deletes terminal runs older than 90 days (FR-020) (depends on T054)
- [X] T072 [P] [US2] Recompute `BackupSchedule.nextRunAt` for all of a team's schedules when `preferences.timezone` changes, in `server/queues/processors/TeamUpdatedProcessor.ts`, and extend `server/queues/processors/TeamUpdatedProcessor.test.ts` (depends on T053)
- [X] T073 [P] [US2] Add `NotificationEventType.BackupFailed = "backups.failed"` and the optional `NotificationData.backupScheduleId` to `shared/types/notifications.ts` (data-model.md §6). Render the notification text and a link to Settings → Backups in `app/models/Notification.ts`
- [X] T074 [US2] Create `server/emails/templates/BackupFailedEmail.tsx` (schedule name, failure count, link to run history, no error body). Its `beforeSend` reloads the recipient and returns false when they are missing, suspended or no longer eligible. Export it from `server/emails/templates/index.ts` and map `BackupFailed` notifications to it in `server/queues/processors/EmailsProcessor.ts` (depends on T073)
- [X] T075 [US2] Create `server/queues/tasks/BackupFailedNotificationsTask.ts`. It loads the schedule, picks recipients (active admins, plus the creator if active and `can(creator, "update", schedule)`), creates one `Notification` per recipient with secret-free `data`, and sets `BackupSchedule.failureNotifiedAt` (data-model.md) so it doesn't notify again before a success (FR-021) (depends on T074, T069)
- [X] T076 [US2] Handle `backups.complete` in `server/queues/processors/WebsocketsProcessor.ts`, emitting `collections.backed_up` `{ collectionIds, lastBackedUpAt }` to each `collection-<id>` room, and emit `backupRuns.update` (presented run) to the actor's user room and to admins on run state and progress changes (contracts/api.md "WebSocket messages"). Extend `server/queues/processors/WebsocketsProcessor.test.ts` (depends on T069)
- [X] T077 [P] [US2] Create `app/models/BackupSchedule.ts` and `app/models/BackupRun.ts`, add `lastBackedUpAt` to `app/models/Collection.ts`, and create `app/stores/BackupSchedulesStore.ts` (with `pause`, `resume` and `run` actions) and `app/stores/BackupRunsStore.ts` (with `fetchForSchedule`). Register the stores in `app/stores/RootStore.ts` (depends on T002)
- [X] T078 [US2] Handle `collections.backed_up` (patching `lastBackedUpAt` on loaded collections) and `backupRuns.update` (upserting into `BackupRunsStore`) in `app/components/WebsocketProvider.tsx` (depends on T077)
- [X] T079 [P] [US2] Create `app/actions/definitions/backups.tsx` with a `runBackupScheduleNow` action. It is policy-gated on `run` and shows the server's "already running" message as an informational toast (depends on T077)
- [X] T080 [US2] Create `app/scenes/Settings/components/BackupScheduleDialog.tsx`: name, destination picker (all workspace destinations), optional folder, collection picker listing only collections the user manages, frequency (hourly, daily at an hour, weekly on a weekday at an hour) with the read-only workspace time zone and a link to Details, retention (1–365) and an Include attachments switch defaulting to on (depends on T077)
- [X] T081 [US2] Create `app/scenes/Settings/components/BackupRunHistory.tsx`, which lists runs with start time, duration, archive path, size and outcome (Complete, Failed with error text, or "Skipped because paused/disabled") and updates live. Add the Schedules section (list, create/edit dialog, pause/resume, Run now, history) to `app/scenes/Settings/Backups.tsx` (depends on T078–T080)
- [X] T082 [P] [US2] Show "Last backed up {relative time}" in `app/scenes/Collection/components/Overview.tsx` when `collection.lastBackedUpAt` is set, visible to anyone who can read the collection (FR-023) (depends on T077)

**Checkpoint**: US1 and US2 work. Archives are produced on schedule with retention, history and notifications.

---

## Phase 5: User Story 3 - Restore in place after accidental deletion (Priority: P1)

**Goal**: A manager restores one archived collection from a destination into a target collection. Pages come back with their original ids and URL ids, changed pages get a new revision, newer pages are left alone, and verification and authorization happen before any write.

**Independent Test**: Back up collection A. Trash some pages, permanently delete others, edit one and create a new one. Then restore in place: deleted pages are back at their original URLs, the edited page has a new revision, the new page is untouched, and stars, pins, mentions and links work. A tampered archive fails with "This archive was changed after it was created" and nothing is written (quickstart.md §3).

### Tests for User Story 3 ⚠️

- [X] T083 [P] [US3] Write `server/utils/backups/BackupArchiveReader.test.ts`. Cover a valid signed archive; a changed byte, missing listed file, different workspace or rotated key failing; `allowUnverified` overriding only a signature failure, never a hash failure; unlisted entries ignored; `ZipHelper` entry-count and aggregate-size limits stopping the read
- [X] T084 [P] [US3] Write `server/utils/backups/BackupRestoreAuthorizer.test.ts`. Cover a non-admin with an unreadable or nonexistent archived collection being refused, admin overrides, `update` on the target being required for in place, and archive keys outside the actor's manageable schedule folders being refused
- [X] T085 [P] [US3] Write `server/commands/backupInPlaceRestorer.test.ts`. Cover existing pages updated as a new revision (with the previous version kept and the collaborative state replaced with a trailing node); trashed and permanently deleted pages restored with their original `id`/`urlId`; absent pages created with their original ids; a taken `urlId` reallocated and reported; pages not in the archive untouched; an id in another workspace or an unmanaged collection skipped with a reason; a missing parent placed at the top level; attachments reused only when the id exists in the same team, otherwise uploaded with a new id and references rewritten; and per-page events emitted
- [X] T086 [P] [US3] Write `server/queues/tasks/BackupRestoreTask.test.ts` (`// @vitest-isolate true`, mock `BackupStorageClient`). Cover verification and authorization failures writing nothing (assert document count and `updatedAt` are unchanged), progress updates, the summary shape, a mutex conflict for a concurrent restore into the same collection, and the `backups.restore.duration` metric
- [X] T087 [P] [US3] Extend `server/routes/api/backupRuns/backupRuns.test.ts` for `archives` (newest first, only names matching the archive pattern, non-admins limited to manageable folders), `inspect` and `restore` with `mode: "in_place"` (authorization before any write, `allowUnverified` admin-only, and a `backupRuns.restore` audit event)

### Implementation for User Story 3

- [X] T088 [P] [US3] Add a `listArchives` ability to `server/policies/backupDestination.ts` (anyone who can read the destination; key filtering happens in the route) and a `restore` ability to `server/policies/backupRun.ts`/`server/policies/backup.ts` matching contracts/api.md "restore authorization" steps 1 and 5
- [X] T089 [US3] Create `server/utils/backups/BackupArchiveReader.ts`. `open(path)` walks the archive with `ZipHelper.walk` using `maxEntries` and `maxTotalSize`. `verify(teamId, { allowUnverified })` implements contracts/archive-format.md "Verification algorithm" steps 1–6 and returns data-model.md `BackupRun.verified` plus the allow-list of paths. `readCollectionHeaders()` returns `{ archivedId, name, documentCount }` per collection JSON. Invalid input produces "This file is not a valid Outline export" (decision D3) (depends on T058)
- [X] T090 [US3] Create `server/utils/backups/BackupRestoreAuthorizer.ts` with `authorize({ actor, team, headers, mode, targetCollection, source })`, which implements contracts/api.md "restore authorization" steps 1–6 and throws `AuthorizationError("You don't have access to all collections in this archive.")` (FR-031, FR-037) (depends on T088)
- [X] T091 [US3] Create `server/commands/backupInPlaceRestorer.ts`. It processes one archived collection into one target collection, parents first. Each page gets its own transaction with the restorer's request context. The command looks up `Document.unscoped().findByPk(id, { paranoid: false })` across teams and skips other-team ids and unmanaged current collections (moving between collections requires managing both). It restores soft-deleted or archived pages using `documentRestorer` logic. Existing pages with different content are updated through `documentUpdater` with `withTrailingNode` and `DocumentHelper.applyToState` under a row lock. Missing pages are created through `documentCreator` with their original `id`/`urlId`. After all pages, the command reapplies positions with `documentMover` from the archived `index`, putting pages with a missing parent at the top level. For attachments it reuses same-team ids and otherwise uploads through `attachmentCreator` and rewrites URLs with the importer's existing helpers. It updates data-model.md `BackupRun.progress` and returns the `BackupRun.summary` (restore shape, with the skipped list capped as specified there) (FR-032–FR-035; research R11)
- [X] T092 [US3] Create `server/queues/tasks/BackupRestoreTask.ts` (input `{ runId }`). It marks the run running and downloads the destination archive with `BackupStorageClient.downloadToTmpFile` (limit `env.FILE_STORAGE_IMPORT_MAX_SIZE`). It verifies with `BackupArchiveReader`, re-runs `BackupRestoreAuthorizer` and only then writes anything. For `in_place` it takes a `MutexLock` keyed by the target collection and runs `backupInPlaceRestorer`, then completes the run with the summary and `collectionId`, or fails it with the normalized error. It emits `backupRuns.update` events, records the `backups.restore.duration` metric and removes temp files in `finally` (depends on T089–T091)
- [X] T093 [US3] Add `archives` (paginated delimiter listing under schedule folders, newest first, `isArchiveName` only, schedule name attached; non-admins see only folders of schedules they can `update`), `inspect` (destination source) and `restore` (destination source, `mode: "in_place"`, `archivedCollectionId` required, default target, `allowUnverified` admin-only) to `server/routes/api/backupRuns/schema.ts` and `server/routes/api/backupRuns/backupRuns.ts`. `restore` authorizes in the handler, creates a `pending` restore run with data-model.md `BackupRun.options`, records `backupRuns.restore` with request context and schedules `BackupRestoreTask` from `afterCommit` (FR-027–FR-029) (depends on T092)
- [X] T094 [P] [US3] Add `fetchArchives(destinationId)`, `inspect(params)` and `restore(params)` actions to `app/stores/BackupRunsStore.ts` (depends on T077)
- [X] T095 [US3] Create `app/components/RestoreFromBackupDialog.tsx`. It has a destination picker, an archive list (newest first, schedule name, size, time), an archived collection picker from `inspect`, a Restore in place option with a target collection (defaulting to the archived collection when it exists, limited to collections the user manages), an admin-only "restore anyway as unverified" confirmation after a signature failure, live progress (pages and attachments restored) and a summary with created, restored, updated and skipped-with-reason counts and a link to the collection (FR-035) (depends on T094)
- [X] T096 [US3] Add a policy-gated `restoreFromBackup` action to `app/actions/definitions/backups.tsx` that opens `RestoreFromBackupDialog`. Add it to `app/menus/CollectionMenu.tsx` (preselecting the collection as the target) and to `app/scenes/Settings/Backups.tsx` (depends on T095)

**Checkpoint**: All P1 stories work. Back up and restore in place from start to finish.

---

## Phase 6: User Story 4 - Restore as a new collection or from an uploaded archive (Priority: P2)

**Goal**: Restore any archive (from a destination or an uploaded zip, including Settings → Export → JSON) as a new collection through the existing JSON import. Archives without a manifest are labelled "Created outside Scheduled Backups".

**Independent Test**: Upload a Settings → Export → JSON zip and see the "Created outside Scheduled Backups" label. Restore it as a new collection and confirm the content arrives with new page ids. A non-zip or oversized upload fails cleanly and nothing is written (quickstart.md §4).

### Tests for User Story 4 ⚠️

- [X] T097 [P] [US4] Extend `server/queues/tasks/JSONAPIImportTask.test.ts` so `exportVersion` 2 archives import with new ids, ignoring `outline-backup/` and the extra document fields
- [X] T098 [P] [US4] Extend `server/routes/api/backupRuns/backupRuns.test.ts` and `server/queues/tasks/BackupRestoreTask.test.ts`. Cover `mode: "new"` requiring `createCollection`; an uploaded `attachmentId` that must belong to the actor's team and use the `WorkspaceImport` preset; `verified: "none"` and the label for archives without a manifest; a non-admin refused for an unreadable or deleted archived collection in both modes; invalid zips and over-limit archives failing with nothing written; and the linked `Import` state being mirrored onto the run

### Implementation for User Story 4

- [X] T099 [US4] Accept `exportVersion` 1 and 2 in `server/queues/tasks/JSONAPIImportTask.ts`, skipping entries under `outline-backup/` and ignoring the extra document fields (contracts/archive-format.md "Compatibility")
- [X] T100 [US4] Add `mode: "new"` to `server/queues/tasks/BackupRestoreTask.ts`. After verification and authorization it copies the archive into Outline storage as an `AttachmentPreset.WorkspaceImport` attachment, creates an `Import` with `IntegrationService.JSON`, and sets data-model.md `BackupRun.importId` (depends on T099)
- [X] T101 [US4] Mirror the linked import's completion or error onto the `BackupRun` (state, `completedAt`, error, `summary.collectionId`) where the import's terminal state is set in `server/queues/processors/ImportsProcessor.ts`. Lock the run row first and leave terminal run states alone (decision D6) (depends on T100)
- [X] T102 [US4] Support the upload source `{ attachmentId }` in `inspect` and `restore` in `server/routes/api/backupRuns/schema.ts`, `server/routes/api/backupRuns/backupRuns.ts` and `server/queues/tasks/BackupRestoreTask.ts`. The attachment must be in the team, created by the actor (or the actor is an admin) and use the `WorkspaceImport` preset. Read it with the `ZipHelper` limits, accept `mode: "new"` (requiring `createCollection`) and set data-model.md `BackupRun.options` `source: "upload"` and `BackupRun.archiveKey` to the attachment key (FR-027, FR-030)
- [X] T103 [US4] Extend `app/components/RestoreFromBackupDialog.tsx` with an Upload source (using `attachments.create` with the `WorkspaceImport` preset), the "Created outside Scheduled Backups" label when `inspect` returns `hasManifest: false`, and a Restore as new collection option shown only when the team policy `createCollection` is true (depends on T095)

**Checkpoint**: US1–US4 work. Both restore modes and the uploaded archive source work.

---

## Phase 7: User Story 5 - Teams maintain shared schedules together (Priority: P2)

**Goal**: Any manager of one collection in a schedule can change its timing, name and retention, pause or resume it, run it, and add or remove collections they manage. Changing the destination or folder, removing others' collections, deleting the schedule and emptying the collection list are reserved for people who manage every collection in it, or admins.

**Independent Test**: Priya creates "Litigation weekly" (A, B). Tom manages B and C. He changes the weekday and adds C, and both are saved with Tom as the actor. His attempts to change the destination and remove A are refused. The schedule shows A as "and 1 other collection" if Tom can't read A (quickstart.md §5).

### Tests for User Story 5 ⚠️

- [X] T104 [P] [US5] Extend `server/policies/backupSchedule.test.ts` with the full FR-014 matrix for admins, a manager of all collections, a manager of some, a reader-only member, and a creator who later lost management
- [X] T105 [P] [US5] Extend `server/routes/api/backupSchedules/backupSchedules.test.ts` with partial-manager updates: allowed fields saved with the actor recorded on the event; `addCollectionIds` with unmanaged or read-only ids refused with "You can only add collections you manage."; unmanaged removals refused; destination and folder changes refused with an explanation; a non-admin leaving the schedule empty refused; `list` returning schedules containing at least one managed collection; and `hiddenCollectionCount` for unreadable collections

### Implementation for User Story 5

- [X] T106 [US5] Extend `server/commands/backupScheduleUpdater.ts` with `addCollectionIds`/`removeCollectionIds`. Every added and removed id must be managed by a non-admin actor, the resulting data-model.md `BackupSchedule.collectionIds` must not be empty for non-admins (US5 #4), `destinationId` and `folder` changes require `updateDestination` and recompute `BackupSchedule.folderKey` with conflict checks, and refusal messages name the missing permission (FR-014) (depends on T065)
- [X] T107 [US5] Accept `addCollectionIds`/`removeCollectionIds` (and `collectionIds` for admins only) in `server/routes/api/backupSchedules/schema.ts`, and in `server/routes/api/backupSchedules/backupSchedules.ts` authorize each part of the update against the matching `backupSchedule` ability. Make `list` return schedules containing at least one collection the actor manages, using the GIN index and `Op.and` with the optional `collectionId` filter (depends on T106)
- [X] T108 [US5] Update `app/scenes/Settings/components/BackupScheduleDialog.tsx` to use the per-schedule policies (`update`, `updateDestination`, `addCollections`, `removeCollections`, `delete`). Destination and folder are disabled with an explanation when the user lacks `updateDestination`, only managed collections can be added or removed, and unreadable collections show as "and {count} other collections". Update the schedule list in `app/scenes/Settings/Backups.tsx` to match (depends on T081)

**Checkpoint**: Shared schedules work under the FR-014 permission split.

---

## Phase 8: User Story 6 - Admin controls and whole-workspace backups (Priority: P3)

**Goal**: Admins can turn the feature on or off, restrict it to IT, and create whole-workspace schedules. Plan and flag gating hide the feature where it isn't available, and due schedules are skipped while it is unavailable.

**Independent Test**: Turn off "Collection managers can set up backups". A manager loses Backups settings and the menu entry, while their schedules keep running. An admin's schedule with no collections shows "Whole workspace" and backs up every non-personal collection, including private ones. Turning the feature off records skipped runs (quickstart.md §6).

### Tests for User Story 6 ⚠️

- [X] T109 [P] [US6] Extend `server/routes/api/backupSchedules/backupSchedules.test.ts` and `server/queues/tasks/BackupScheduleRunTask.test.ts`. Cover admin-only empty `collectionIds`, a whole-workspace run including private and excluding personal collections, `frequency: "hourly"` refused on a cloud Business plan and allowed on Enterprise and self-hosted, and that the manager toggle being off keeps existing schedules running
- [X] T110 [P] [US6] Extend `server/queues/tasks/BackupSchedulerTask.test.ts`. Cover a disabled preference, operator env or missing beta flag recording one `skipped` run with `skipReason` `disabled`/`unavailable` per slot (decision D1) and no archive written

### Implementation for User Story 6

- [X] T111 [US6] Allow empty data-model.md `BackupSchedule.collectionIds` for admins only in `server/commands/backupScheduleCreator.ts` and `server/commands/backupScheduleUpdater.ts` (FR-011). Resolve "whole workspace" to every non-personal collection in the team, including private ones, in `server/queues/tasks/BackupScheduleRunTask.ts`. Treat whole-workspace schedules as covering every non-personal collection when clearing `Collection.lastBackedUpAt` (research R12)
- [X] T112 [US6] Enforce `BackupHelper.isHourlyAllowed(team)` for data-model.md `BackupSchedule.frequency` `hourly` on create and update in `server/commands/backupScheduleCreator.ts` and `server/commands/backupScheduleUpdater.ts` (cloud: `PlanFeature.HourlyBackups` only; edge case "Hourly frequency")
- [X] T113 [US6] Extend `server/queues/tasks/BackupSchedulerTask.ts` and `server/queues/tasks/BackupScheduleRunTask.ts` so that, when `BackupHelper.isAvailable(team)` is false, a due slot records one skipped run with data-model.md `BackupRun.skipReason` `disabled` (workspace preference) or `unavailable` (env, flag or plan) and writes no archive (decision D1, US6 #3)
- [X] T114 [US6] Fill in the General section of `app/scenes/Settings/Backups.tsx`: admin-only toggles for "Scheduled backups" and "Collection managers can set up backups" (saved through `teams.update` preferences), the workspace time zone with a link to Details, and a "feature is off" state when unavailable. Keep the page and menu entries hidden for users without `listBackupDestinations` in `app/hooks/useSettingsConfig.ts` and `app/menus/CollectionMenu.tsx` (FR-036, FR-037; US6 #1, #4)
- [X] T115 [US6] Add an admin-only "Whole workspace" choice to `app/scenes/Settings/components/BackupScheduleDialog.tsx`. Show "Whole workspace" in the schedule list in `app/scenes/Settings/Backups.tsx`, and disable the Hourly option unless the team policy `createHourlyBackupSchedule` is true

**Checkpoint**: All six user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Security, audit, observability and validation across all stories

- [X] T116 [P] Add a cross-cutting secrets test to `server/routes/api/backupDestinations/backupDestinations.test.ts`. Create, update and check with a known secret, then assert it appears in no API response, `events.data`/`changes`, notification `data`, email body or Logger call (with a spy on `Logger`) (FR-008, FR-039, SC-007)
- [X] T117 [P] Check that every audit event in contracts/api.md "Audit events" (`backupDestinations.*`, `backupSchedules.create|update|delete|run|pause|resume`, `backupRuns.restore`) is emitted with `actorId` and `ip` through request context, adding missing assertions to the route tests in `server/routes/api/backupSchedules/backupSchedules.test.ts` and `server/routes/api/backupRuns/backupRuns.test.ts`
- [X] T118 [P] Check that the metrics in research R14 (`backups.run`, `backups.run.duration`, `backups.archive.size`, `backups.restore.duration`, `backups.check.failed`) are recorded in `server/queues/tasks/BackupScheduleRunTask.ts`, `server/queues/tasks/BackupRestoreTask.ts` and `server/utils/backups/BackupConnectionChecker.ts` (FR-040)
- [X] T119 Check that every new exported function, class and component under `server/utils/backups/`, `server/commands/backup*.ts`, `server/queues/tasks/Backup*.ts`, `shared/types/backups.ts`, `shared/utils/BackupProviders.ts` and `app/` has JSDoc per `AGENTS.md`. Then run `yarn format`, `yarn lint` and `yarn tsc` and fix any issues
- [X] T120 Run each automated test listed in `specs/001-scheduled-backups/quickstart.md` "Automated checks" individually with `yarn test <file>` and fix any failures
- [X] T121 Walk through the manual scenarios in `specs/001-scheduled-backups/quickstart.md` §1–§6 and the database spot checks against MinIO (use the `verify-outline` skill for a production-like instance), recording any deviations
  - Deviation (recorded during /speckit-implement): the MinIO image could not be pulled in this environment, so the scenarios were run against a local S3-compatible server (moto) instead. A temporary end-to-end test drove the real API routes and tasks with real S3 requests: destination check (all four steps pass), schedule creation (path `outline/nightly/`), Run now, `lastBackedUpAt` set, archive listing, inspect (signature valid), in-place restore (content restored, verified), a tampered archive refused with "This archive was changed after it was created", and retention keeping one archive. The browser walkthrough of the Settings UI was not performed.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational and US1 (schedules reference `BackupDestination`).
- **US3 (Phase 5)**: Depends on US2 (archives, manifest, `BackupRun`, `backupRuns` router).
- **US4 (Phase 6)**: Depends on US3 (restore task, reader, authorizer, dialog).
- **US5 (Phase 7)**: Depends on US2 only. It can run in parallel with US3/US4.
- **US6 (Phase 8)**: Depends on US2 only (T114 also touches the US1/US3 UI files, so finish T036/T096 first). It can run in parallel with US3–US5.
- **Polish (Phase 9)**: Depends on all desired stories being complete.

### User Story Dependency Graph

```text
Setup → Foundational → US1 → US2 ─┬─→ US3 → US4
                                  ├─→ US5
                                  └─→ US6
```

### Within Each User Story

- Write the tests first and confirm they fail
- Migrations → models → factories/policies/presenters → helpers → commands → routes/tasks → frontend models/stores → UI
- A story is complete before you move to the next priority, unless you are deliberately running stories in parallel

### Parallel Opportunities

- Setup: T002–T005 in parallel after T001
- Foundational: T006–T008, T014–T019 in parallel; T010 and T012 alongside their implementations
- US1: tests T021–T024 in parallel; after T026, T027–T029 in parallel; T034 and T037 in parallel with server work
- US2: tests T039–T047 in parallel; T048 and T051 in parallel with T049/T050; T055–T057, T059, T062, T063, T071–T073, T077, T079 and T082 are [P] once their dependencies are done
- US3: tests T083–T087 in parallel; T088 and T094 in parallel with server work
- US5 and US6 can be developed by different people in parallel with US3/US4 once US2 is done

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T021 Write server/models/BackupDestination.test.ts"
Task: "T022 Write server/utils/backups/BackupConnectionChecker.test.ts"
Task: "T023 Write server/commands/backupDestinationCreator.test.ts and backupDestinationUpdater.test.ts"
Task: "T024 Write server/routes/api/backupDestinations/backupDestinations.test.ts"

# After the model (T026) exists:
Task: "T027 Add buildBackupDestination to server/test/factories.ts"
Task: "T028 Create server/policies/backupDestination.ts"
Task: "T029 Create server/presenters/backupDestination.ts"

# Frontend alongside server work:
Task: "T034 Create app/models/BackupDestination.ts"
Task: "T037 Create app/scenes/Settings/components/BackupCheckResults.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "T039 BackupScheduleHelper.test.ts"
Task: "T040 BackupManifest.test.ts"
Task: "T043 BackupSchedulerTask.test.ts"
Task: "T044 BackupScheduleRunTask.test.ts"
Task: "T045 BackupFailedNotificationsTask.test.ts"

Task: "T048 TeamPreference.Timezone + Details time zone field"
Task: "T051 add-last-backed-up-at-to-collections migration"
Task: "T059 ZipHelper.toTmpFile maxSize"
Task: "T073 NotificationEventType.BackupFailed"
```

## Parallel Example: User Story 3

```bash
Task: "T083 BackupArchiveReader.test.ts"
Task: "T084 BackupRestoreAuthorizer.test.ts"
Task: "T085 backupInPlaceRestorer.test.ts"
Task: "T086 BackupRestoreTask.test.ts"
Task: "T088 listArchives/restore policies"
Task: "T094 BackupRunsStore restore actions"
```

## Parallel Example: User Stories 5 and 6 (after US2)

```bash
Task: "T104 [US5] backupSchedule policy matrix tests"
Task: "T109 [US6] whole-workspace and hourly gating tests"
Task: "T110 [US6] scheduler skip-when-unavailable tests"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1: destinations with Check connection)
3. **Stop and validate**: run quickstart.md §1 and the US1 tests
4. Demo the verified connection to the workspace bucket (plan milestone M1)

### Incremental Delivery

1. Setup + Foundational → the foundation is ready
2. US1 → destinations (M1, MVP)
3. US2 → automatic backups with retention and history (M2); this is where off-site copies start to deliver value
4. US3 → restore in place with original ids (M3); this completes the core value of all three P1 stories
5. US4 → restore as new collection and uploads (M4)
6. US5 → shared schedules (M5)
7. US6 → admin controls, whole workspace and plan gating (M6)

Each increment is tested on its own and doesn't break earlier stories.

### Parallel Team Strategy

1. The team completes Setup + Foundational + US1 together
2. One developer takes US2, since it blocks the rest
3. After US2: Developer A takes US3 → US4, Developer B takes US5, Developer C takes US6

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- The [Story] label maps each task to its user story for traceability
- Follow `AGENTS.md`: no `any`, JSDoc on exports, `afterCommit` + non-fatal scheduling for background work, replace JSON/array attributes rather than mutating them, `Op.and` for combined filters, `t()` strings only (no manual translation entries), and no new Markdown files outside `specs/`
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own
