---

description: "Task list for implementing Scheduled Backups"
---

# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks are **included**. The spec does not ask for TDD, but it does ask for tests. SC-007 requires "permission tests for each role", and SC-006 and SC-008 have to be verified by tests. plan.md marks the test files it expects with `(+test)`, and quickstart.md lists the automated checks by file. AGENTS.md also requires colocated `.test.ts` files for business logic. *Decision (made without a human, per the run instructions)*: every story gets the colocated tests listed in quickstart.md. Write them before or alongside the implementation, and run each one with `yarn test <file>`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Citations**: `data-model.md` is the canonical source for field constraints (types, nullability, lengths, enums, defaults, indexes and validation rules). Tasks cite fields as `data-model.md` `Entity.field` and do not repeat the constraints. When a task narrows a rule, the task says so.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 – US8)
- Every task names the exact file path or paths

## Path Conventions

This is the Outline monorepo, using the layout in plan.md § Project Structure:

- Core: `server/`, `shared/` and `app/`.
- The feature plugin: `plugins/backups/` (`server/` and `client/`), modeled on `plugins/webhooks/`.
- Tests are colocated as `*.test.ts` next to the code they test. No new test directories are created. Mocks go in `__mocks__/`. Server tests that use `vi.mock` start with `// @vitest-isolate true`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, configuration and the plugin skeleton.

- [X] T001 Add `@smithy/node-http-handler` as a direct dependency in `package.json`, matching the version already resolved transitively through `@aws-sdk/client-s3` in `yarn.lock`, then run `yarn install` (research R2)
- [X] T002 [P] Add `SCHEDULED_BACKUPS_ENABLED` (boolean, default `true`), `BACKUP_ALLOW_SERVER_CREDENTIALS` (boolean, default `false`), `BACKUP_ALLOW_PRIVATE_ENDPOINTS` (boolean, default `false`) and `BACKUP_MAX_ARCHIVE_SIZE` (number, default `21474836480`) with validators and JSDoc in `server/env.ts`. Add commented entries, including the operator note that rotating `SECRET_KEY` invalidates archive signatures, in `.env.sample` (contracts/events-and-configuration.md § Environment configuration)
- [X] T003 [P] Create the plugin skeleton by copying the `plugins/webhooks` pattern. Create `plugins/backups/plugin.json` (id `backups`, name "Backups"), `plugins/backups/server/index.ts` (an empty `PluginManager.add([...])` that only registers when `env.SCHEDULED_BACKUPS_ENABLED`), and `plugins/backups/client/index.tsx` (a `Hook.Settings` entry "Backups" in the Workspace group, with a lazily loaded `Settings` component and an icon) (research R1)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared types, persistence, permissions, the storage client and the client stores that every story builds on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Shared types and flags

- [X] T004 [P] Create `shared/types/backups.ts` with the enums `BackupProvider`, `BackupFrequency`, `BackupRunType`, `BackupRunTrigger`, `BackupRunState`, `BackupVerification` and `BackupRestoreMode`, and the interfaces `BackupCheckStep` (contracts/backup-destinations.md) and `BackupManifest` (data-model.md: `BackupManifest.formatVersion`, `BackupManifest.exportVersion`, `BackupManifest.workspaceId`, `BackupManifest.scheduleId`, `BackupManifest.runId`, `BackupManifest.createdAt`, `BackupManifest.collectionIds`, `BackupManifest.files`). Each enum member's values must match the enum-typed fields in data-model.md (`BackupDestination.provider`, `BackupSchedule.frequency`, `BackupRun.type`, `BackupRun.trigger`, `BackupRun.state`, `BackupRun.verification`, `BackupRun.mode`). Add JSDoc to every export
- [X] T005 [P] Add `PlanFeature.ScheduledBackups` (Business, Enterprise) and `PlanFeature.HourlyBackups` (Enterprise) in `shared/types/plans.ts`, and map them in `shared/utils/PlanHelper.ts` (data-model.md § 6, research R18)
- [X] T006 [P] Add `TeamPreference.ScheduledBackups` and `TeamPreference.BackupsManagersCanSetUp` to `shared/types/team.ts` and their defaults to `TeamPreferenceDefaults` in `shared/constants.ts` (data-model.md § 5: `TeamPreference.ScheduledBackups`, `TeamPreference.BackupsManagersCanSetUp`)
- [X] T007 [P] Add `TeamFlag.ScheduledBackupsBeta` to `server/models/Team.ts` (data-model.md § 5, hidden flag)
- [X] T008 [P] Add `BackupDestinationEvent`, `BackupScheduleEvent`, `BackupRunEvent` and `BackupRestoreEvent` to the `Event` union, and widen `JSONExportMetadata.exportVersion` to `1 | 2`, in `server/types.ts` (data-model.md § 6, contracts/events-and-configuration.md § Audit events)
- [X] T009 [P] Add every audit event name from contracts/events-and-configuration.md § Audit events to `AUDIT_EVENTS` in `shared/utils/EventHelper.ts`

### Persistence

- [X] T010 [P] Create the migration `server/migrations/20261212000001-create-backup-destinations.js` in a transaction. Columns, nullability, defaults, the `teamId`/`createdById` foreign keys and the partial `(teamId)` index follow data-model.md (`BackupDestination.id`, `BackupDestination.teamId`, `BackupDestination.createdById`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.secretLast4`, `BackupDestination.secretChangedAt`, `BackupDestination.useServerCredentials`, `BackupDestination.lastCheckedAt`, `BackupDestination.lastCheckResult`, `BackupDestination.createdAt`, `BackupDestination.updatedAt`, `BackupDestination.deletedAt`). Generate it with `yarn sequelize migration:create --name=create-backup-destinations` and keep the generated timestamp
- [X] T011 Create the migration `server/migrations/20261212000002-create-backup-schedules.js` in a transaction, after the destinations migration. Columns, the `RESTRICT` foreign key to destinations, the `SET NULL` creator foreign key, the `(teamId)`, `(backupDestinationId)` and partial `(nextRunAt)` indexes, and the GIN `(collectionIds)` index follow data-model.md (`BackupSchedule.id`, `BackupSchedule.teamId`, `BackupSchedule.createdById`, `BackupSchedule.backupDestinationId`, `BackupSchedule.name`, `BackupSchedule.slug`, `BackupSchedule.prefix`, `BackupSchedule.collectionIds`, `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.weekday`, `BackupSchedule.timezone`, `BackupSchedule.retention`, `BackupSchedule.includeAttachments`, `BackupSchedule.pausedAt`, `BackupSchedule.nextRunAt`, `BackupSchedule.lastRunAt`, `BackupSchedule.lastSuccessAt`, `BackupSchedule.consecutiveFailures`, `BackupSchedule.failureNotifiedAt`, `BackupSchedule.reviewRequiredAt`, `BackupSchedule.reviewReason`, `BackupSchedule.createdAt`, `BackupSchedule.updatedAt`, `BackupSchedule.deletedAt`). Add a `CHECK` for `retention` between 1 and 365, and a `CHECK` for `weekday` between 0 and 6
- [X] T012 Create the migration `server/migrations/20261212000003-create-backup-runs.js` in a transaction, after the schedules migration. Columns and foreign keys follow data-model.md (`BackupRun.id`, `BackupRun.teamId`, `BackupRun.type`, `BackupRun.trigger`, `BackupRun.backupScheduleId`, `BackupRun.backupDestinationId`, `BackupRun.createdById`, `BackupRun.state`, `BackupRun.skipReason`, `BackupRun.archiveKey`, `BackupRun.sourceAttachmentId`, `BackupRun.size`, `BackupRun.error`, `BackupRun.verification`, `BackupRun.mode`, `BackupRun.sourceCollectionId`, `BackupRun.targetCollectionId`, `BackupRun.importId`, `BackupRun.includedCollectionIds`, `BackupRun.skippedCollectionIds`, `BackupRun.progress`, `BackupRun.summary`, `BackupRun.startedAt`, `BackupRun.finishedAt`, `BackupRun.createdAt`, `BackupRun.updatedAt`). Add every index listed under data-model.md § 3 Indexes, including both **partial unique** indexes (one run per schedule, one restore per target collection)
- [X] T013 [P] Create the `BackupDestination` model (`ParanoidModel`, `eventNamespace = "backupDestinations"`) in `server/models/BackupDestination.ts`. Declare the field types and validators for every column in data-model.md § 1 (`BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.accessKeyId`, `BackupDestination.secretLast4`). Use `@Encrypted` on the BLOB `BackupDestination.secretAccessKey`, the same as `WebhookSubscription.secret`. Add the relations `belongsTo Team`, `belongsTo User (createdBy)` and `hasMany BackupSchedule`. Add static `normalizeEndpoint` and `normalizePrefix` helpers that implement the `BackupDestination.endpoint` and `BackupDestination.prefix` normalization rules
- [X] T014 [P] Create the `BackupSchedule` model (`ParanoidModel`, `eventNamespace = "backupSchedules"`) in `server/models/BackupSchedule.ts`. Declare the field types and validators per data-model.md § 2 (`BackupSchedule.name`, `BackupSchedule.slug`, `BackupSchedule.prefix`, `BackupSchedule.collectionIds`, `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.weekday`, `BackupSchedule.timezone`, `BackupSchedule.retention`, `BackupSchedule.reviewReason`). Add the derived getters `folder` and `isWholeWorkspace` and the relations. In a `BeforeCreate` hook, generate `BackupSchedule.slug` once as `slugify(name)` plus a 6-character suffix
- [X] T015 [P] Create the `BackupRun` model (`IdModel`, `eventNamespace = "backupRuns"`) in `server/models/BackupRun.ts`. Declare field types per data-model.md § 3 (`BackupRun.type`, `BackupRun.trigger`, `BackupRun.state`, `BackupRun.skipReason`, `BackupRun.archiveKey`, `BackupRun.error`, `BackupRun.verification`, `BackupRun.mode`, `BackupRun.progress`, `BackupRun.summary`, `BackupRun.includedCollectionIds`, `BackupRun.skippedCollectionIds`). Add an `isTerminal` getter and a static `terminalStates` (`complete`, `failed`, `skipped`), and a `durationMs` getter. Add a `setError(message)` helper that stores plain text truncated to the `BackupRun.error` limit. Never mutate the array or JSON attributes in place
- [X] T016 Register `BackupDestination`, `BackupSchedule` and `BackupRun` in `server/models/index.ts`
- [X] T017 [P] Add `buildBackupDestination`, `buildBackupSchedule` and `buildBackupRun` to `server/test/factories.ts`, with sensible defaults (destination: provider `minio`, endpoint `https://s3.example.com`, keys set; schedule: daily `02:00` UTC, retention 30)
- [X] T018 [P] Write model tests in `server/models/BackupDestination.test.ts`. Cover endpoint normalization (rejects userinfo, query and fragment; strips the trailing `/`), prefix normalization, and that `secretAccessKey` round-trips encrypted. Reload the model to verify persistence
- [X] T019 [P] Write model tests in `server/models/BackupSchedule.test.ts`. Cover that the slug is generated once and is stable when the name changes, and the `folder` and `isWholeWorkspace` getters. Verify that replacing `collectionIds` persists after reload

### Shared helpers

- [X] T020 [P] Create `shared/utils/BackupScheduleHelper.ts` with `joinSegments(...parts)`, `foldersOverlap(a, b)` (equal, or one is a segment prefix of the other), `archiveKey(folder, date)` (format `YYYYMMDDTHHmmssZ.zip`), `ARCHIVE_NAME_PATTERN` (`^\d{8}T\d{6}Z\.zip$`) and `parseArchiveTimestamp(key)`. Add JSDoc (contracts/archive-format.md § Location, research R12)
- [X] T021 [P] Add `deriveBackupSigningKey(teamId)` (HKDF-SHA256, salt `outline-backup-signing-v1`, info `teamId`, 32 bytes) and `hmacSha256(key, data)` returning lower-case hex to `server/utils/crypto.ts`, with tests in `server/utils/crypto.test.ts`. Cover that keys are deterministic per team and differ between teams, and known HMAC vectors (research R11, contracts/archive-format.md § Signing key)
- [X] T022 [P] Add a `rejectUnsafePaths` option to `ZipHelper.walk`/`toFileTree` in `server/utils/ZipHelper.ts`. When it is set, any entry with an absolute path, a `..` segment, a backslash, a drive letter or a NUL byte fails the whole archive with "The archive contains unsafe file paths". Add tests in `server/utils/ZipHelper.test.ts`, including aggregate `maxTotalSize` and `maxEntries` stopping the read mid-stream (FR-038, research R13)
- [X] T023 [P] Create `plugins/backups/server/lib/BackupFeatureHelper.ts` with `isAvailable(team)` and `hourlyAllowed(team)`, exactly as research R18 defines them, and `isEnabledForTeam(team)` (`isAvailable` plus `TeamPreference.ScheduledBackups`, data-model.md § 5). Add JSDoc

### Permissions and presenters

- [X] T024 Create `server/policies/backups.ts` with `canSetUpBackups(user, team)` and the abilities from research R16, and import it in `server/policies/index.ts`:
  - `Team`: `createBackupDestination`, `listBackupDestination`, `createBackupSchedule`, `listBackupSchedule`.
  - `BackupDestination`: `read`, `update`, `delete`, `check`.
  - `BackupSchedule`: `read`, `maintain`, `manageAll`, `delete`.
  - `Collection`: `restoreInPlace`, `readBackupStatus`.

  A manager of C is `can(user, "update", C)` on an active, non-personal collection. Whole-workspace schedules are readable by admins only. `update`/`delete` on a destination need an admin, or `createdById === user.id` while the user can still set up backups (FR-010). This task depends on T023 (`BackupFeatureHelper`)
- [X] T025 Write the role × ability matrix test in `server/policies/backups.test.ts`. Cover admin, a manager of every collection, a manager of some collections, a member, a viewer, a guest and a suspended user, with `TeamPreference.BackupsManagersCanSetUp` on and off and the feature unavailable. No viewer or guest may hold any backup ability except `readBackupStatus` (SC-007, FR-042, FR-043)
- [X] T026 [P] Create `server/presenters/backupDestination.ts` as an explicit allow-list matching contracts/backup-destinations.md § Presented object. It must never read `BackupDestination.secretAccessKey`, and it derives `hasSecret` from `BackupDestination.secretLast4` and `BackupDestination.secretChangedAt` (data-model.md). Export it from `server/presenters/index.ts`
- [X] T027 [P] Create `server/presenters/backupSchedule.ts` matching contracts/backup-schedules.md § Presented object, including `folder` (this needs the destination, so include it in the query), and export it from `server/presenters/index.ts`
- [X] T028 [P] Create `server/presenters/backupRun.ts` with the presented fields in contracts/backup-schedules.md § `backupRuns.list`, including `durationMs`, and export it from `server/presenters/index.ts`

### Storage client (customer buckets)

- [X] T029 Create `plugins/backups/server/lib/BackupStorageClient.ts` (research R2 – R6). It must include:
  - a per-operation `S3Client` built from a destination or from unsaved settings, with `NodeHttpHandler` using `RequestFilteringHttpAgent`/`RequestFilteringHttpsAgent` from `server/utils/requestFilteringAgent`;
  - filter options per R3, so cloud never allows private or meta addresses, and self-hosted honors `BACKUP_ALLOW_PRIVATE_ENDPOINTS` and `ALLOWED_PRIVATE_IP_ADDRESSES`;
  - the proxy agents exported from `server/utils/fetch.ts` (export the filtering proxy agent builder there) when `HTTP(S)_PROXY` is set;
  - `followRegionRedirects: false`, `maxAttempts: 3`, and timeouts of 20 s for checks and 60 s otherwise;
  - credentials only when keys are set. Server credentials are used only when `BackupDestination.useServerCredentials` (data-model.md) is set and `!env.isCloudHosted && env.BACKUP_ALLOW_SERVER_CREDENTIALS`, otherwise it throws "Server credentials are not allowed on this instance";
  - `assertNotOwnStorage(settings)` (R4) and `assertEndpointAllowed(url)` for literal IP hosts at save time, throwing "This endpoint address is not allowed.";
  - `redactSecret(message, settings)` and `toPlainTextError(err)`, which take the HTTP status and code and truncate the text to 4096 characters;
  - the primitives `putObject`, `listObjects(prefix, { delimiter, cursor })`, `getObjectStream`, `deleteObject`, and `createUpload(key, body)`, which returns an `Upload` that can be aborted;
  - `client.destroy()` after every operation.
- [X] T030 Create the manual mock `plugins/backups/server/lib/__mocks__/BackupStorageClient.ts`, an in-memory bucket that supports put, list with delimiter, get, delete and upload abort, plus failure injection per operation
- [X] T031 Write `plugins/backups/server/lib/BackupStorageClient.test.ts` (`// @vitest-isolate true`). Cover:
  - refusal of loopback, link-local `169.254.169.254` and private addresses on cloud and by default on self-hosted;
  - private addresses allowed when `BACKUP_ALLOW_PRIVATE_ENDPOINTS` is set;
  - own-bucket refusal for the path-style, virtual-host and regional host aliases;
  - that the secret is redacted from error text and the text is truncated to 4096;
  - that server credentials are refused on cloud even when the env var is true.

  Tests that need a real S3 API are skipped unless `BACKUP_TEST_S3_ENDPOINT` is set

### Client foundation

- [X] T032 [P] Create the MobX models `app/models/BackupDestination.ts`, `app/models/BackupSchedule.ts` (computed `isPaused` and `isWholeWorkspace`, `@Relation(() => BackupDestination)`) and `app/models/BackupRun.ts`. They contain presented fields only, and no secret field (data-model.md § 7)
- [X] T033 Create `app/stores/BackupDestinationsStore.ts`, `app/stores/BackupSchedulesStore.ts` and `app/stores/BackupRunsStore.ts`, and register them in `app/stores/RootStore.ts`. `BackupRunsStore` declares `collectionStatus: ObservableMap<string, Date | null>`, but leaves the fetch for US7
- [X] T034 Create `plugins/backups/client/Settings.tsx` with tabs for Destinations, Schedules and Restores. Each tab renders a placeholder until its story fills it in. The page is hidden unless the team policy grants `listBackupDestination`, so viewers, guests and managers are excluded when the preference is off (FR-042, FR-043)

**Checkpoint**: Foundation ready. Migrations apply (`yarn db:migrate`), and the models, policies, presenters and storage client are tested.

---

## Phase 3: User Story 1 - Connect a backup destination (Priority: P1) 🎯 MVP

**Goal**: Admins (and, while allowed, collection managers) add, check, edit and delete S3-compatible destinations. The secret is never returned.

**Independent Test**: Add a destination pointing at a test bucket, run Check connection, save it, and confirm that another eligible user sees it in the picker without seeing its secret (spec US1, quickstart § 1).

### Tests for User Story 1

- [X] T035 [P] [US1] Write `server/commands/backupDestinationUpdater.test.ts`. Cover:
  - create with and without keys under each `env.isCloudHosted`/`BACKUP_ALLOW_SERVER_CREDENTIALS` combination, and a non-admin with empty keys being refused (US1.7, US1.8);
  - an edit of only the name or prefix with an empty secret keeps the secret, and `secretLast4`/`secretChangedAt` are unchanged (US1.3);
  - changing the endpoint host or bucket without a secret is refused with the re-enter message (US1.4);
  - own-bucket refusal.

  Reload after each save
- [X] T036 [P] [US1] Write `plugins/backups/server/api/backupDestinations.test.ts`. Cover:
  - list, info, create, update, delete and check for each role;
  - that no response body, from any endpoint or error, contains the secret string (FR-008, US1.6);
  - that `hasSecret`, `secretLast4` and `secretChangedAt` are present;
  - delete refused with the names of the schedules that use the destination (US1.5);
  - four check steps run in order, a failure shows the HTTP status and code as plain text, and later steps are `notRun` (US1.1, US1.2);
  - a check with an `id` and a changed host or bucket and no secret returns 400;
  - API-key auth is accepted;
  - the audit events `backupDestinations.update` with `data.secretChanged: true` and no secret value, and `backupDestinations.check` (US8.2).

### Implementation for User Story 1

- [X] T037 [US1] Implement `checkConnection(settings, { prefix })` in `plugins/backups/server/lib/BackupStorageClient.ts`. It runs write `<prefix>/outline-check.txt`, list `<prefix>/`, read back and delete in order. Each step has a 20 s timeout and reports `timedOut` when it expires, and the steps after a failure are `notRun`. It returns `{ ok, steps: BackupCheckStep[] }` with `durationMs`, `httpStatus`, `code` and a redacted plain-text `message` (FR-003, contracts/backup-destinations.md § `backupDestinations.check`)
- [X] T038 [US1] Create `server/commands/backupDestinationUpdater.ts` with `create` and `update` functions. They must:
  - normalize the endpoint and prefix;
  - apply the credential rules (data-model.md `BackupDestination.accessKeyId`, `BackupDestination.secretAccessKey`, `BackupDestination.useServerCredentials`, § 1 Validation rules), narrowed here so that the actor must be an admin for `useServerCredentials`;
  - apply the secret-on-update rule (FR-009);
  - recompute `BackupDestination.secretLast4` and `BackupDestination.secretChangedAt` only when the secret changes;
  - call `assertNotOwnStorage` and `assertEndpointAllowed`;
  - save with `saveWithCtx`/`createWithCtx`, putting `data.secretChanged` in the event.

  When the prefix changes, re-run the folder-isolation check for every schedule on the destination using `BackupScheduleHelper.foldersOverlap` under `LockHelper` (`server/storage/LockHelper.ts`, key `backup-folders:<destinationId>`). Add JSDoc
- [X] T039 [US1] Create the destination zod schemas (`BackupDestinationsListSchema`, `InfoSchema`, `CreateSchema`, `UpdateSchema`, `DeleteSchema`, `CheckSchema`) in `plugins/backups/server/api/schema.ts`. Field shapes follow contracts/backup-destinations.md, and lengths and enums cite data-model.md `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix` and `BackupDestination.accessKeyId`
- [X] T040 [US1] Create the routes `backupDestinations.list/info/create/update/delete/check` in `plugins/backups/server/api/backupDestinations.ts`. Use `auth({ type: [APP, API] })`, a `403` when `BackupFeatureHelper.isAvailable` is false, `transaction()` on writes, and `presentPolicies`. Rate limits are `TwentyFivePerMinute` on create, and `TenPerMinute` per user plus a per-team `OneHundredPerHour` bucket on check. Delete refuses when non-deleted schedules use the destination and names them. Check stores `BackupDestination.lastCheckedAt` and `BackupDestination.lastCheckResult` (data-model.md) only for a saved destination with no overriding fields, and records `backupDestinations.check` with `Event.createFromContext`. Register the router in `plugins/backups/server/index.ts`
- [X] T041 [US1] Create `plugins/backups/server/processors/BackupsWebsocketProcessor.ts`, handling `backupDestinations.create/update/delete`. It emits the presented destination, or `{ modelId }` for a delete, to `user-<actorId>` and every active admin, and never to the `team-` room (contracts/events-and-configuration.md § Websocket events). Register it in `plugins/backups/server/index.ts`
- [X] T042 [P] [US1] Add `create`, `update`, `delete` and `check` actions, including a `check` that accepts unsaved settings, to `app/stores/BackupDestinationsStore.ts`
- [X] T043 [P] [US1] Create `plugins/backups/client/components/DestinationCheckResult.tsx`. It renders the four steps with success, failure, timed-out and not-run states and an accessible status text. The error message is rendered as plain text only (never as HTML) in a `<pre>`-style block
- [X] T044 [US1] Create `plugins/backups/client/components/DestinationForm.tsx`. Choosing a provider pre-fills the endpoint and path style and leaves them editable (FR-002). The secret field shows "•••• last4", and leaving it empty keeps the secret. The form shows a re-enter hint when the host or bucket changes. Key fields may be left empty only when the server allows it for admins. A "Check connection" button runs against unsaved values. Use `handle*` handler names and `t()` strings
- [X] T045 [US1] Create `plugins/backups/client/components/DestinationsTable.tsx`, showing name, provider, bucket/prefix and last check, with edit and delete menu items gated by policies. Fill in the Destinations tab in `plugins/backups/client/Settings.tsx`
- [X] T046 [US1] Add `useBackupHandlers` to `app/components/WebsocketProvider.tsx`, handling `backupDestinations.create/update/delete` by updating or removing items in `BackupDestinationsStore`

**Checkpoint**: Destinations can be added, checked, edited and deleted, and the secret never leaves the server (beta milestone 1).

---

## Phase 4: User Story 2 - Schedule automatic backups (Priority: P1)

**Goal**: Schedules write signed archives to the destination on time, apply retention, record run history, support Run now, and notify after three failures.

**Independent Test**: Create an hourly or daily schedule against a test destination and advance to the due time. Confirm the archive appears at the expected path, the run history records it, and retention deletes the oldest archive once the count is exceeded (spec US2, quickstart § 2).

### Tests for User Story 2

- [X] T047 [P] [US2] Add `nextRunAt` tests to `shared/utils/BackupScheduleHelper.test.ts`. Cover the hourly per-schedule minute offset, daily and weekly runs in a non-UTC zone, the spring-forward gap (runs at the first valid instant), the fall-back overlap (runs once, on the first occurrence), and the collapse of missed slots into one (next slot after now). Also add tests for `foldersOverlap`, `archiveKey` and `ARCHIVE_NAME_PATTERN`
- [X] T048 [P] [US2] Add tests to `server/utils/JSONExportWriter.test.ts`. Cover that every document has `id`/`urlId` and every attachment has `id`; that the full `documentStructure` is used, not one user's view; that attachments are excluded when `includeAttachments` is false; and that per-entry hashes are reported. Update `server/queues/tasks/ExportJSONTask.test.ts` to assert that manual exports are unchanged (version 1, no `outline-backup/` entries)
- [X] T049 [P] [US2] Write `server/commands/backupScheduleUpdater.test.ts`. Cover:
  - the frequency field requirements, and hourly refused when it is not allowed (FR-025);
  - folder isolation (equal, parent and child folders refused; sibling folders allowed; a different destination allowed) (FR-016, SC-008);
  - a non-admin saving an empty `collectionIds` is refused (FR-012);
  - a non-admin adding a collection they do not manage is refused (FR-013);
  - the field-level table in contracts/backup-schedules.md § `backupSchedules.update`;
  - `nextRunAt` recomputed only on timing changes.
- [X] T050 [P] [US2] Write `plugins/backups/server/api/backupSchedules.test.ts`. Cover CRUD per role; `pause` and `resume`; `run` returning 409 "A backup is already running for this schedule." while a run is pending or running (US2.4); `backupRuns.list` newest first and scoped by `read`; and the audit events `backupSchedules.create/update/delete/run/pause/resume`
- [X] T051 [P] [US2] Write `plugins/backups/server/tasks/BackupSchedulerTask.test.ts`. Cover:
  - due selection with `SKIP LOCKED` and the limit of 100;
  - a paused schedule records a `skipped` run with `skipReason: paused` and writes nothing (US2.5);
  - several missed slots produce exactly one run;
  - a unique-index conflict advances `nextRunAt` without creating a run;
  - `BackupRunTask` is enqueued after commit.
- [X] T052 [P] [US2] Write `plugins/backups/server/tasks/BackupRunTask.test.ts` (`// @vitest-isolate true`, mocked `BackupStorageClient`). Cover:
  - the archive is at `<prefix>/<slug>/<UTC>.zip` and contains `metadata.json` with `exportVersion: 2`, the collection JSON, attachments and the manifest plus signature (US2.1, FR-026 – FR-028);
  - a page added after schedule creation is included (US2.7);
  - deleted or personal collections are skipped and recorded, and the run fails when none remain;
  - a whole-workspace schedule includes private collections and excludes personal ones;
  - with retention 2, the oldest matching archives are deleted and a `notes.txt` file and other folders are untouched (US2.2, SC-008);
  - a failed run triggers no retention (US2.3);
  - exceeding `BACKUP_MAX_ARCHIVE_SIZE` aborts the upload, leaves no object, and fails with the limit in the message (US2.8);
  - `includeAttachments: false` writes no attachment files (US2.9);
  - `consecutiveFailures` increments and resets, and failure notifications are sent once per streak (US2.6);
  - terminal runs are never moved to another state.
- [X] T053 [P] [US2] Write `server/emails/templates/BackupFailedEmail.test.ts`. The template's send path does not call the mailer for an unsubscribed or missing recipient (AGENTS.md subscription rule)

### Implementation for User Story 2

- [X] T054 [US2] Implement `BackupScheduleHelper.nextRunAt(schedule, after)` in `shared/utils/BackupScheduleHelper.ts`, using `Intl.DateTimeFormat` and an offset search with no new dependency. The hourly offset is `hash(id) % 10` minutes. DST gaps go to the next valid instant, and overlaps use the first occurrence (research R8). Inputs follow data-model.md `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.weekday` and `BackupSchedule.timezone`
- [X] T055 [US2] Extract `JSONExportWriter` into `server/utils/JSONExportWriter.ts` from `server/queues/tasks/ExportJSONTask.ts`. It adds entries to a caller-supplied yazl `ZipFile` and takes `{ collections, includeAttachments, exportVersion, useFullStructure, signal, onEntry(path, stream|buffer) }`. Attachments are streamed with `AttachmentHelper.addToArchive` and the abort signal is honored. Refactor `ExportJSONTask` to use it, with behavior unchanged (version 1) (research R10, plan gate G-11)
- [X] T056 [US2] Create `plugins/backups/server/lib/ArchiveWriter.ts`. It wraps `JSONExportWriter` with a SHA-256 hashing `PassThrough` per entry and buffer hashing for JSON. It writes `metadata.json` with `exportVersion: 2`, then the canonical `outline-backup/manifest.json` (sorted keys, files sorted by path; data-model.md `BackupManifest.files`, `BackupManifest.collectionIds`, `BackupManifest.workspaceId`, `BackupManifest.scheduleId`, `BackupManifest.runId`, `BackupManifest.createdAt`), then `outline-backup/manifest.sig` (`hmacSha256(deriveBackupSigningKey(teamId), manifestBytes)`). A `ByteLimitTransform` at `env.BACKUP_MAX_ARCHIVE_SIZE` pipes the output into `BackupStorageClient.createUpload`. On any error the upload is aborted, so no object remains (FR-024, research R10 – R11)
- [X] T057 [US2] Create `server/commands/backupScheduleUpdater.ts` with `create`, `update`, `pause` and `resume`. These must:
  - validate collections against data-model.md `BackupSchedule.collectionIds`, so ids must be active, non-personal collections in the team;
  - apply the field-level rules in contracts/backup-schedules.md § `backupSchedules.update`. Non-admins may only add collections they manage, may never empty the list, and need `manageAll` for `backupDestinationId`/`prefix` changes and for removing collections they do not manage. Failures are 403 naming the field (FR-012 – FR-015);
  - check frequency fields and the hourly entitlement via `BackupFeatureHelper.hourlyAllowed` (data-model.md `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.weekday`);
  - default `BackupSchedule.timezone` to the actor's timezone, then `UTC`;
  - check folder isolation under `LockHelper` (key `backup-folders:<destinationId>`) inside the transaction, with the error "This folder overlaps with the schedule “X” on the same destination." (FR-016);
  - recompute `BackupSchedule.nextRunAt` per data-model.md § 2 (on create and timing changes; on resume only if it is in the past);
  - save with `*WithCtx`, and record `pause`/`resume` audit events with `Event.createFromContext`.

  Add JSDoc
- [X] T058 [US2] Add the schedule and run zod schemas (`BackupSchedulesList/Info/Create/Update/Delete/Pause/Resume/Run`, `BackupRunsList`) to `plugins/backups/server/api/schema.ts`. Shapes follow contracts/backup-schedules.md, and the field constraints cite data-model.md `BackupSchedule.name`, `BackupSchedule.prefix`, `BackupSchedule.collectionIds`, `BackupSchedule.frequency`, `BackupSchedule.timeOfDay`, `BackupSchedule.weekday`, `BackupSchedule.timezone` (using `zodTimezone()`), `BackupSchedule.retention` and `BackupSchedule.includeAttachments`
- [X] T059 [US2] Create the routes `backupSchedules.list/info/create/update/delete/pause/resume/run` and `backupRuns.list` in `plugins/backups/server/api/backupSchedules.ts`, and register them in `plugins/backups/server/index.ts`:
  - `list` uses the visibility rules: admins see every schedule, and others see schedules containing a collection they manage. It uses the GIN-backed `collectionIds && :managedIds` filter.
  - `run` uses the `FivePerMinute` rate limit. It inserts a `BackupRun` (`trigger: manual`, `state: pending`, `createdById` set to the actor), and maps `UniqueConstraintError` to 409 `backup_in_progress`. It enqueues `BackupRunTask` from `afterCommit` with `scheduleOptional` and records `backupSchedules.run`.
  - `delete` is a soft delete gated by `manageAll`.
- [X] T060 [US2] Create `plugins/backups/server/tasks/BackupSchedulerTask.ts`, a `CronTask` (`TaskInterval.Hour`) that is also run every minute. Each pass selects up to 100 due schedules with `FOR UPDATE SKIP LOCKED` in a short transaction. For each one it inserts a `pending` run, or a `skipped` run with `skipReason: paused` (data-model.md `BackupRun.skipReason`). It advances `BackupSchedule.nextRunAt` to the next slot after now, and enqueues `BackupRunTask` after commit with `scheduleOptional`. It catches `UniqueConstraintError` per schedule (research R7, R9). Register it in `plugins/backups/server/index.ts`
- [X] T061 [US2] Register the `BackupSchedulerTask` Bull repeatable job (`repeat: { every: Minute.ms }`, fixed `jobId`) at worker startup in `server/services/worker.ts`, only when the backups plugin is enabled (research R7)
- [X] T062 [US2] Create `plugins/backups/server/tasks/BackupRunTask.ts`. It must:
  - reload the run under `LOCK.NO_KEY_UPDATE` and return early if it is terminal;
  - take a `MutexLock` for `backup-run:<scheduleId>`;
  - set `running` and `startedAt`;
  - resolve collections in a system context (explicit ids that still exist, or every non-personal collection including private and archived ones for a whole-workspace schedule) and record `BackupRun.includedCollectionIds` and `BackupRun.skippedCollectionIds` (data-model.md);
  - call `assertNotOwnStorage`;
  - write with `ArchiveWriter` to the key from `BackupScheduleHelper.archiveKey`;
  - on success, run retention: list `<folder>/` with `Delimiter: "/"`, keep names matching `ARCHIVE_NAME_PATTERN`, sort descending, and delete those beyond `BackupSchedule.retention`;
  - set `complete`, `size`, `archiveKey` and `finishedAt`, update `BackupSchedule.lastRunAt` and `BackupSchedule.lastSuccessAt`, and reset `BackupSchedule.consecutiveFailures` and `BackupSchedule.failureNotifiedAt`;
  - on failure, set `failed` with the redacted, truncated error, increment `consecutiveFailures`, and enqueue `BackupFailureNotificationsTask` when it reaches 3 and `failureNotifiedAt` is null.

  The task emits `backupRuns.update` events (research R10, R12, R19)
- [X] T063 [P] [US2] Add `NotificationEventType.BackupFailed` (`emails.backup_failed`) with its default in `NotificationEventDefaults`, and an optional `backupScheduleId` in `NotificationData`, in `shared/types/notifications.ts` (research R19)
- [X] T064 [P] [US2] Create `server/emails/templates/BackupFailedEmail.tsx`, using the `WebhookDisabledEmail` pattern. It names the schedule, shows the last error and links to Settings → Backups. In `beforeSend` it reloads the recipient and returns false when the recipient is unsubscribed from `BackupFailed` or missing
- [X] T065 [US2] Create `plugins/backups/server/tasks/BackupFailureNotificationsTask.ts`. It notifies every active admin, plus the creator if they are active and can still `maintain`, with an in-app `Notification` (`data.backupScheduleId`) and `BackupFailedEmail`. It then sets `BackupSchedule.failureNotifiedAt` under a row lock so notices go out once per streak (FR-023). Register it in `plugins/backups/server/index.ts`
- [X] T066 [P] [US2] Create `plugins/backups/server/tasks/ErrorTimedOutBackupRunsTask.ts`, an hourly `CronTask` that fails `pending`/`running` backups older than 6 h and restores older than 24 h with "Timed out". It locks each run and skips terminal runs (research R9). Register it in `plugins/backups/server/index.ts`
- [X] T067 [P] [US2] Create `plugins/backups/server/tasks/CleanupOldBackupRunsTask.ts`, a daily, partitioned `CronTask` that deletes terminal `backup_runs` older than 90 days (FR-022, research R21). Register it in `plugins/backups/server/index.ts`
- [X] T068 [US2] Extend `plugins/backups/server/processors/BackupsWebsocketProcessor.ts` with `backupSchedules.create/update/delete` and `backupRuns.update` for backups. The rooms are `user-<id>` for admins and each user who can `read` the schedule
- [X] T069 [P] [US2] Add `create`, `update`, `delete`, `pause`, `resume` and `run` actions to `app/stores/BackupSchedulesStore.ts`, and `fetchForSchedule` to `app/stores/BackupRunsStore.ts`. The `run` action surfaces the 409 message as a toast
- [X] T070 [US2] Create `plugins/backups/client/components/ScheduleForm.tsx`. It has name, a destination picker, prefix, a collection multi-select, frequency with time and weekday, a time zone (default the user's), retention (1–365), and an include-attachments switch (default on). Hourly is hidden when it is not allowed. The form shows the "Next run" preview from `BackupScheduleHelper.nextRunAt`
- [X] T071 [US2] Create `plugins/backups/client/components/SchedulesTable.tsx` (name, destination, frequency, next run, last run, status, and Run now / Pause / Resume / Edit / Delete gated by policies) and `plugins/backups/client/components/RunHistory.tsx` (start, duration, archive path, size, outcome including "Skipped because paused", the error as plain text, and skipped collections). Fill in the Schedules tab in `plugins/backups/client/Settings.tsx`
- [X] T072 [US2] Extend `useBackupHandlers` in `app/components/WebsocketProvider.tsx` to handle `backupSchedules.*` and `backupRuns.update`

**Checkpoint**: Automatic off-site archives with retention and run history work end to end against MinIO (beta milestone 2).

---

## Phase 5: User Story 3 - Restore in place after a bulk delete (Priority: P1)

**Goal**: A collection manager restores an archive into a collection. Pages come back with their original ids and URLs, edits become new revisions, and nothing outside the restorer's authority is touched.

**Independent Test**: Back up a collection, delete and edit some pages, restore in place, and confirm that:

- deleted pages return at their original URLs;
- edited pages have a new revision with the archived content;
- new pages are unchanged;
- links, stars and pins still work.

(spec US3, quickstart § 4)

**Dependency note**: Tests build archives with `ArchiveWriter` (US2). The archive verifier is implemented here, not in US4, because restore must never write anything before verification (FR-036).

### Tests for User Story 3

- [X] T073 [P] [US3] Write `plugins/backups/server/lib/ArchiveVerifier.test.ts`. Cover:
  - an untouched archive is `verified`;
  - no manifest is `unsigned`;
  - only the manifest or only the signature is `failed`;
  - a changed byte, a missing file, an added unlisted file, a renamed file, a duplicate path, an edited manifest, a wrong signature or a manifest for another workspace is `failed`;
  - unsafe paths are rejected.

  (contracts/archive-format.md § Verification algorithm, SC-006)
- [X] T074 [P] [US3] Write `server/commands/backupInPlaceRestorer.test.ts`. Cover the update, undelete, create and copy classification (US3.1 – US3.5):
  - the archived page from another team or an unmanaged collection becomes a copy, and the original row is unchanged after reload;
  - a page created after the archive is untouched;
  - an orphaned parent falls back to the top level;
  - a `urlId` collision increments `urlIdChanged`;
  - attachment reuse for the same team and readable attachments, a new upload otherwise, and skipped when missing from the archive (US3.6, US3.7);
  - revisions are created and the previous version stays in history;
  - content keeps a trailing node and the collaborative state decodes to the archived content after reload;
  - partial progress persists when a later page throws.
- [X] T075 [P] [US3] Write `plugins/backups/server/api/backupRestores.test.ts` (in-place part). Cover:
  - `backupArchives.list`: an admin sees all archives under the destination prefix newest first, and a non-admin sees only the folders of schedules they `maintain`;
  - `backupRestores.create`: in-place mode requires an admin or `update` on the target; a destination key outside the caller's visible folders is 404; a second concurrent restore into the same collection is 409 "A restore into this collection is already in progress."; rate limits; the `backupRestores.create` audit event.
- [X] T076 [P] [US3] Write `plugins/backups/server/tasks/BackupRestoreTask.test.ts` (`// @vitest-isolate true`). Cover:
  - verification runs before any write, and a tampered archive creates or changes no page, collection or attachment;
  - a non-admin restoring an unsigned archive in place fails with the admin-only message;
  - a `sourceCollectionId` that is not in the archive fails;
  - progress is persisted every 25 pages;
  - the run ends `complete` with a summary or `failed` with counts so far.

### Implementation for User Story 3

- [X] T077 [US3] Create `plugins/backups/server/lib/ImportArchiveSource.ts` with `open(source)`. It returns a local file handle and a `cleanup()` for `{ backupDestinationId, archiveKey }`: the archive is downloaded with `getObjectStream` into a temp file through a byte-limit stream at `env.BACKUP_MAX_ARCHIVE_SIZE`, and the file is removed in `finally`. It also supports `{ storageKey }` through `FileStorage.getFileHandle` (research R13, R14)
- [X] T078 [US3] Create `plugins/backups/server/lib/ArchiveVerifier.ts`. It does a single `ZipHelper.walk` pass with `rejectUnsafePaths`, `maxEntries: ImportValidation.maxZipEntries` and `maxTotalSize: env.BACKUP_MAX_ARCHIVE_SIZE`, hashing each entry while streaming. It classifies the archive as `verified`, `unsigned` or `failed` per contracts/archive-format.md § Verification algorithm, using `safeEqual` and `deriveBackupSigningKey`. It returns `{ verification, manifest?, collections: { id, name, documentCount }[] }`. Results map to data-model.md `BackupRun.verification`
- [X] T079 [US3] Create `server/commands/backupInPlaceRestorer.ts` (research R15). It must:
  - parse the chosen archived collection's JSON and order its pages parent-first;
  - process attachments first. Reuse one when `teamId` matches and `can(actor, "read", attachment)`; otherwise create it from the archive entry with `attachmentCreator` and a new id; skip it when it is missing. Build `attachmentIdMap`;
  - process each page in its own transaction. Load it with `Document.unscoped().findByPk(id, { paranoid: false, lock: { level: NO_KEY_UPDATE, of: Document } })`, and classify it reading only `teamId`, `collectionId` and `deletedAt`;
  - rewrite attachment references with `rewriteAttachmentReferences` (export it from `server/queues/tasks/JSONAPIImportTask.ts`) and apply `withTrailingNode(DocumentHelper.toProsemirror(...))`;
  - for **update** and **undelete**, call `restoreTo` first (undelete only), set the fields, call `DocumentHelper.applyToState` under the lock, `saveWithCtx`, then `documentMover` for the position;
  - for **create** and **copy**, use `Document.createWithCtx` with the original or a new id and urlId, then `addDocumentToStructure`.

  It reports progress through a callback every 25 pages. It writes `summary` to data-model.md `BackupRun.summary` and `progress` to `BackupRun.progress`, replacing the objects rather than mutating them. Add JSDoc
- [X] T080 [US3] Create `plugins/backups/server/tasks/BackupRestoreTask.ts`. It must:
  - reload the run under a lock and return early if it is terminal, then set `running`;
  - open the archive with `ImportArchiveSource`;
  - verify it with `ArchiveVerifier` and set `BackupRun.verification`. On `failed`, fail with "This archive was changed after it was created" and write nothing;
  - re-check permissions per contracts/backup-restore.md § `BackupRestoreTask` step 4. In this story that covers the in-place unsigned-archive admin-only rule and the `sourceCollectionId` membership check;
  - run `backupInPlaceRestorer`, persisting progress and emitting `backupRuns.update`;
  - finish `complete` with `summary` or `failed` with counts so far.

  Register the task in `plugins/backups/server/index.ts`
- [X] T081 [US3] Add the `BackupArchivesListSchema` and `BackupRestoresCreateSchema` zod schemas to `plugins/backups/server/api/schema.ts` (contracts/backup-restore.md). `mode` uses data-model.md `BackupRun.mode`. `sourceCollectionId` and `targetCollectionId` are required for `inPlace`, citing data-model.md `BackupRun.sourceCollectionId` and `BackupRun.targetCollectionId`
- [X] T082 [US3] Create `plugins/backups/server/api/backupRestores.ts` and register it in `plugins/backups/server/index.ts`. It provides:
  - `backupArchives.list` (`TwentyFivePerMinute`). Admins get a recursive listing under the destination prefix; non-admins get only the folders of schedules they `maintain`. Only names matching `ARCHIVE_NAME_PATTERN` are included, sorted newest first, with 100 per page and an opaque cursor. Each item is resolved to its schedule by folder. Storage errors are returned as plain-text 400s.
  - `backupRestores.create` (`FivePerMinute` plus a per-team bucket). It runs the synchronous checks in contracts/backup-restore.md for in-place restores from a destination, inserts the `BackupRun` (`type: restore`, `trigger: restore`, `pending`), maps `UniqueConstraintError` to 409, enqueues `BackupRestoreTask` after commit, and records `backupRestores.create`.
- [X] T083 [US3] Extend `plugins/backups/server/processors/BackupsWebsocketProcessor.ts` so that `backupRuns.update` for restores goes to `user-<createdById>` and to admins
- [X] T084 [P] [US3] Add `restoreFromBackup` (visible when the collection policy grants `restoreInPlace`, or the team policy grants `createCollection`) to `app/actions/definitions/collections.tsx`, and place it next to Export in `app/hooks/useCollectionMenuAction.tsx`
- [X] T085 [P] [US3] Add `listArchives(destinationId, cursor)` and `createRestore(params)` to `app/stores/BackupRunsStore.ts`
- [X] T086 [US3] Create `plugins/backups/client/components/ArchivePicker.tsx` (destination select, then the archive list newest first with schedule name, size and time, plus load more) and `plugins/backups/client/components/RestoreProgress.tsx` (live pages and attachments restored, the final summary of restored, updated, created, restored as copies and skipped, and a link to the collection)
- [X] T087 [US3] Create `plugins/backups/client/components/RestoreDialog.tsx`. Its steps are: pick an archive, choose the archived collection, choose the mode (in place), and choose the target collection (default: the archive's collection when it exists and the person can manage it, FR-031). It then confirms and shows `RestoreProgress`. Wire it to the `restoreFromBackup` action, and list past restores in the Restores tab of `plugins/backups/client/Settings.tsx`

**Checkpoint**: In-place restore works. The URLs, stars and pins of restored pages resolve (SC-003).

---

## Phase 6: User Story 4 - Archives you can trust (Priority: P2)

**Goal**: Tampered archives are refused before anything is written. Archives created outside Scheduled Backups are clearly labeled and restricted.

**Independent Test**: Change one byte of a page file in a scheduled archive, or add, remove or rename a file, or edit the manifest. Confirm that restore stops with "This archive was changed after it was created" and nothing is written (spec US4, quickstart § 3).

### Tests for User Story 4

- [X] T088 [P] [US4] Add a round-trip test in `plugins/backups/server/lib/ArchiveVerifier.test.ts`. An archive written by `ArchiveWriter` for team A verifies for team A and fails for team B (US4.1, US4.3). A zip produced by `ExportJSONTask` is `unsigned` (US4.4)
- [X] T089 [P] [US4] Add `backupArchives.inspect` cases to `plugins/backups/server/api/backupRestores.test.ts`. Cover the verified, failed and unsigned responses; `canRestoreInPlace`; a 404 for keys outside the visible folders; and that inspect writes nothing (no documents, collections or attachments created)

### Implementation for User Story 4

- [X] T090 [US4] Add the `BackupArchivesInspectSchema` to `plugins/backups/server/api/schema.ts`, and add the `backupArchives.inspect` route to `plugins/backups/server/api/backupRestores.ts`. It opens the archive through `ImportArchiveSource`, runs `ArchiveVerifier` without writing, and returns `{ verification, collections[{ id, name, documentCount, existsInWorkspace, canRestoreInPlace }], createdAt }`. `canRestoreInPlace` is false for non-admins when the archive is unsigned (contracts/backup-restore.md § `backupArchives.inspect`)
- [X] T091 [US4] Show the verification state in `plugins/backups/client/components/RestoreDialog.tsx`, using the inspect result. A `failed` archive shows the "This archive was changed after it was created" error and disables restore. An `unsigned` archive shows the "Created outside Scheduled Backups" badge and disables in-place restore for non-admins
- [X] T092 [P] [US4] Show the restore record's verification ("Verified", "Created outside Scheduled Backups", or "Changed after it was created") in `plugins/backups/client/components/RestoreProgress.tsx`, and in the Restores tab list in `plugins/backups/client/Settings.tsx` (FR-037, data-model.md `BackupRun.verification`)

**Checkpoint**: All tamper cases are refused before any write (SC-006).

---

## Phase 7: User Story 5 - Collection managers run backups for their own team (Priority: P2)

**Goal**: Non-admin managers set up and share maintenance of schedules for collections they manage, without ever being able to send other teams' collections elsewhere. Schedules whose creator leaves are flagged for review.

**Independent Test**: As a non-admin manager of two collections, create a schedule with both. As a second user who manages only one of them, change the schedule's day and add a third collection they manage. Confirm that the second user cannot change the destination or add a collection they do not manage (spec US5, quickstart § 5).

### Tests for User Story 5

- [X] T093 [P] [US5] Add the Mara/Tom scenario to `plugins/backups/server/api/backupSchedules.test.ts`:
  - Mara, who manages A and B, creates a schedule with A and B.
  - Tom, who manages B and C, changes the weekday and adds C. Both succeed.
  - Tom tries to remove A or change the destination or prefix, gets 403 naming the field, and the schedule is unchanged after reload.
  - Tom cannot delete the schedule. Mara cannot, either, once C has been added.
  - With `TeamPreference.BackupsManagersCanSetUp` off, managers get 403 on every backup route, and existing schedules still run.

  (US5.1 – US5.5)
- [X] T094 [P] [US5] Add review-flag tests to `plugins/backups/server/tasks/BackupRunTask.test.ts`, and add or extend `server/queues/processors/UserDeletedProcessor.test.ts`. Cover:
  - suspending, deleting or demoting the creator sets `reviewRequiredAt` and `reviewReason`;
  - the schedule still runs;
  - admins are notified once;
  - `backupSchedules.acknowledgeReview` clears the flag for an admin or a user with `manageAll`, and is 403 otherwise.

  (US5.6, FR-018)

### Implementation for User Story 5

- [X] T095 [US5] Add `flagForReview(userId, reason)` to the server-side helper `plugins/backups/server/lib/BackupReviewHelper.ts`. It sets data-model.md `BackupSchedule.reviewRequiredAt` and `BackupSchedule.reviewReason` on non-deleted schedules created by the user (only if they are not already flagged) and enqueues the admin notification. Add JSDoc
- [X] T096 [US5] Call `flagForReview` from `server/queues/processors/UserSuspendedProcessor.ts` (`creatorSuspended`), `server/queues/processors/UserDeletedProcessor.ts` (`creatorDeleted`) and `server/queues/processors/UserDemotedProcessor.ts` (`creatorLostAccess`), behind a check that the backups plugin is enabled. In `plugins/backups/server/tasks/BackupRunTask.ts`, also flag `creatorLostAccess` at run time when the creator can no longer `maintain`, without blocking the run (FR-018, research R19)
- [X] T097 [P] [US5] Add `NotificationEventType.BackupNeedsReview` (`emails.backup_needs_review`) with its default to `shared/types/notifications.ts`. Create `server/emails/templates/BackupNeedsReviewEmail.tsx`, which checks the subscription in `beforeSend`, and `server/emails/templates/BackupNeedsReviewEmail.test.ts`, which asserts the mailer is not called for an unsubscribed recipient
- [X] T098 [US5] Create `plugins/backups/server/tasks/BackupNeedsReviewNotificationsTask.ts`, which sends an in-app notification and `BackupNeedsReviewEmail` to active admins. Register it in `plugins/backups/server/index.ts`
- [X] T099 [US5] Add the `backupSchedules.acknowledgeReview` route, gated by `manageAll`, which clears both review fields, to `plugins/backups/server/api/backupSchedules.ts`, with its schema in `plugins/backups/server/api/schema.ts`
- [X] T100 [US5] Restrict the collection picker in `plugins/backups/client/components/ScheduleForm.tsx`:
  - Non-admins see only collections they manage (the collection policy grants `update`, using a `useComputed` filter).
  - Collections already in the schedule that the user does not manage are shown as locked chips that cannot be removed.
  - Saving an empty list is disabled for non-admins, with the text "Only admins can back up the whole workspace."
  - The destination and prefix fields are read-only unless the schedule policy grants `manageAll`.
- [X] T101 [US5] Show a "Needs review" badge and an "Acknowledge" action, gated by `manageAll`, in `plugins/backups/client/components/SchedulesTable.tsx`. Add `acknowledgeReview` to `app/stores/BackupSchedulesStore.ts`

**Checkpoint**: Shared maintenance cannot move content to buckets the editor controls (G3). Orphaned schedules are surfaced to admins.

---

## Phase 8: User Story 6 - Browse archives and restore as a new collection (Priority: P2)

**Goal**: People restore an archive from a destination or an upload into a brand-new collection, using the existing JSON import pipeline (new page ids).

**Independent Test**: List archives in a destination that holds archives from two schedules, and confirm that only archives from schedules the person maintains are listed (all of them for admins). Restore one as a new collection, and confirm that the new collection contains the archived pages with new ids (spec US6).

### Tests for User Story 6

- [X] T102 [P] [US6] Add new-collection cases to `plugins/backups/server/api/backupRestores.test.ts`. Cover:
  - `newCollection` requires an admin or the team's `createCollection` (FR-032);
  - the attachment source must belong to the user and use the `WorkspaceImport` preset;
  - archive listing with two schedules shows the admin everything and the non-admin only their own folders (US6.1, US6.2).
- [X] T103 [P] [US6] Add cases to `plugins/backups/server/tasks/BackupRestoreTask.test.ts`. Cover:
  - a non-admin restoring a verified archive that lists a collection they cannot read fails with "You do not have access to every collection in this archive." and creates nothing (US6.3);
  - an uploaded zip creates an `Import` and, when the import completes, a new collection with new page ids, and the run ends `complete` (US6.4).
- [X] T104 [P] [US6] Extend `server/queues/tasks/JSONAPIImportTask.test.ts`. Cover that `exportVersion` 2 archives import, with the `outline-backup/` entries ignored; that a legacy `scratch: { storageKey }` input still works; and that the new `scratch: { backupDestinationId, archiveKey }` input opens through `ImportArchiveSource`

### Implementation for User Story 6

- [X] T105 [US6] Widen the `scratch` type on `server/models/Import.ts` to accept `{ storageKey }` or `{ backupDestinationId, archiveKey }`, and add `{ backupRunId }` to the JSON import input type, keeping readers compatible with queued inputs (research R14, plan gate G-10)
- [X] T106 [US6] Update `server/queues/tasks/JSONAPIImportTask.ts` so that `processBootstrap` and `onAllTasksCompleted` open the archive with `ImportArchiveSource.open(scratch)` for both scratch shapes. Accept `exportVersion` 1 and 2, and skip `outline-backup/*` entries
- [X] T107 [US6] Extend `plugins/backups/server/tasks/BackupRestoreTask.ts` for `mode: newCollection`. After verification:
  - a non-admin restoring a verified archive must be able to `read` every id in `BackupManifest.collectionIds` (data-model.md);
  - the task creates an `Import` (service `json`, input `{ backupRunId }`, scratch for the source) and links data-model.md `BackupRun.importId`.

  The run stays `running` until the import is terminal
- [X] T108 [US6] Create `plugins/backups/server/processors/BackupImportsProcessor.ts`. On import completion or failure, it reloads the linked `BackupRun` under `LOCK.NO_KEY_UPDATE`, returns early when the run is terminal, and sets `complete`, `summary.created` (from `documentCount`) and `targetCollectionId`, or `failed` with the error. Register it in `plugins/backups/server/index.ts`
- [X] T109 [US6] Extend `backupRestores.create` in `plugins/backups/server/api/backupRestores.ts` for `mode: newCollection` and the `{ attachmentId }` source, with the synchronous checks from contracts/backup-restore.md (data-model.md `BackupRun.sourceAttachmentId`). Extend `backupArchives.inspect` to accept `{ attachmentId }`
- [X] T110 [US6] Add an "Upload an archive" option to `plugins/backups/client/components/ArchivePicker.tsx`. It uses the existing upload with `AttachmentPreset.WorkspaceImport` and the import size limit (FR-030). Add the "Restore as new collection" mode to `plugins/backups/client/components/RestoreDialog.tsx`, and make the dialog reachable from the Restores tab in `plugins/backups/client/Settings.tsx` for people who can create collections

**Checkpoint**: Archives can be browsed with the correct scoping and restored safely as new collections.

---

## Phase 9: User Story 7 - See when a collection was last backed up (Priority: P3)

**Goal**: Every reader of a collection in an active schedule sees "Last backed up <relative time>", updated live.

**Independent Test**: After a successful run, open the Overview of an included collection as a viewer and confirm that the indicator shows. Open a collection that is in no schedule and confirm that it does not (spec US7).

### Tests for User Story 7

- [X] T111 [P] [US7] Add `backups.collectionStatus` cases to `plugins/backups/server/api/backupSchedules.test.ts`. Cover:
  - a viewer or guest with `read` gets the `lastBackedUpAt` of the latest complete run that included the collection;
  - `null` when the collection is in no active schedule, or its only schedule is paused;
  - a whole-workspace schedule counts for non-personal collections;
  - 403 without `read`.

### Implementation for User Story 7

- [X] T112 [US7] Add the `backups.collectionStatus` route to `plugins/backups/server/api/backupSchedules.ts`, with its schema in `plugins/backups/server/api/schema.ts`. It is authorized by `read` on the collection, and is available whenever the feature is available, regardless of `BackupsManagersCanSetUp`. It computes the value per research R22, using the GIN indexes on `BackupSchedule.collectionIds` and `BackupRun.includedCollectionIds` (data-model.md)
- [X] T113 [US7] Emit `backups.collectionBackedUp { collectionId, lastBackedUpAt }` after each complete backup run in `plugins/backups/server/processors/BackupsWebsocketProcessor.ts`. Send it to the channels from `getCollectionEventChannels` for each id in `includedCollectionIds` (contracts/events-and-configuration.md)
- [X] T114 [US7] Implement `fetchCollectionStatus(collectionId)` in `app/stores/BackupRunsStore.ts`, using `KeyedCoalescedFetch` and writing into the keyed `collectionStatus` `ObservableMap`. Handle `backups.collectionBackedUp` in `useBackupHandlers` in `app/components/WebsocketProvider.tsx` by setting the map entry
- [X] T115 [US7] Create `app/scenes/Collection/components/LastBackedUp.tsx`, an `observer` that reads only `collectionStatus.get(id)` and renders "Last backed up" plus a relative `Time` component, or nothing when the value is null. Render it in `app/scenes/Collection/components/Overview.tsx`

**Checkpoint**: The indicator shows for readers only where it applies, and updates without a reload.

---

## Phase 10: User Story 8 - Admin controls and audit (Priority: P3)

**Goal**: Admins enable or disable the feature for the workspace and control manager access. Every change is audited without secrets.

**Independent Test**: Toggle each setting and confirm that access changes for a collection manager. Change a destination secret and confirm that the audit event records the secret change without containing the secret (spec US8).

### Tests for User Story 8

- [X] T116 [P] [US8] Add cases to `plugins/backups/server/tasks/BackupSchedulerTask.test.ts`. With `TeamPreference.ScheduledBackups` off, or the feature unavailable (`SCHEDULED_BACKUPS_ENABLED=false`, or cloud without the beta flag or entitlement), due schedules start no run and `nextRunAt` still advances. A run already in progress finishes (US8.1)
- [X] T117 [P] [US8] Add an audit test to `plugins/backups/server/api/backupDestinations.test.ts`. For each event in contracts/events-and-configuration.md § Audit events, an `events` row exists with `actorId`, `ip` and `authType`, and the serialized row never contains the secret value (FR-045, US8.2)
- [X] T118 [P] [US8] Add a `teams.update` test, in the existing `server/routes/api/teams/teams.test.ts`, that admins can set `scheduledBackups` and `backupsManagersCanSetUp` and non-admins cannot

### Implementation for User Story 8

- [X] T119 [US8] Accept `TeamPreference.ScheduledBackups` and `TeamPreference.BackupsManagersCanSetUp` as booleans in the preferences zod schema in `server/routes/api/teams/schema.ts` (data-model.md § 5)
- [X] T120 [US8] In `plugins/backups/server/tasks/BackupSchedulerTask.ts`, skip due schedules without recording a run when `BackupFeatureHelper.isEnabledForTeam(team)` is false, but still advance `nextRunAt` (research R18). Make write routes in `plugins/backups/server/api/*.ts` return 403 for non-admins while `TeamPreference.ScheduledBackups` is off, so settings stay read-only except for admins re-enabling it
- [X] T121 [US8] Add the workspace toggles "Enable scheduled backups" and "Collection managers can set up backups", shown to admins only and saved through `teams.update`, at the top of `plugins/backups/client/Settings.tsx`. When the feature is disabled, non-admins see a read-only notice
- [X] T122 [US8] Verify that every event name added in `shared/utils/EventHelper.ts` is emitted with the right `data` shape. Destinations include `data.secretChanged`, check includes `{ ok, failedStep }`, and restores include `{ runId, mode, targetCollectionId, source }`. Fix any route in `plugins/backups/server/api/*.ts` that still uses non-context saves

**Checkpoint**: Governance controls and the audit trail are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening and validation across all stories.

- [X] T123 [P] Security pass across `plugins/backups/server/**` and `server/commands/backup*.ts`. Grep for any logging of `secretAccessKey`, or of an SDK error object, before `redactSecret` runs. Confirm every storage call goes through `BackupStorageClient` with the filtering handler. Confirm every untrusted archive read uses `ZipHelper` limits with `rejectUnsafePaths`
- [X] T124 [P] Confirm `server/env.ts` JSDoc and `.env.sample` comments document `SCHEDULED_BACKUPS_ENABLED`, `BACKUP_ALLOW_SERVER_CREDENTIALS`, `BACKUP_ALLOW_PRIVATE_ENDPOINTS`, `BACKUP_MAX_ARCHIVE_SIZE`, and the `SECRET_KEY` rotation note. Do not add Markdown files (AGENTS.md)
- [X] T125 [P] Accessibility and UI review of `plugins/backups/client/components/*.tsx` and `app/scenes/Collection/components/LastBackedUp.tsx`. Check labels on form fields, ARIA roles on step results and progress, stable props for table rows, shared empty-array constants, and US-English full-sentence strings in `t()` with no manual translation entries
- [X] T126 Run `yarn lint`, `yarn tsc` and `yarn format` and fix any issues across the touched files
- [X] T127 Run every targeted test file listed in `specs/001-scheduled-backups/quickstart.md` § Automated checks, one by one with `yarn test <file>`, and fix any failures
- [X] T128 Run the manual scenarios in `specs/001-scheduled-backups/quickstart.md` §§ 1 – 6 against MinIO, using the `verify-outline` skill, and capture evidence for SC-003, SC-006, SC-007 and SC-008
  - Implementation note: MinIO images could not be pulled in the implementation environment (registry access denied), so the scenarios ran against a moto S3-compatible server on 127.0.0.1:9100. A temporary end-to-end Vitest run (deleted afterwards) used the real `BackupStorageClient`, with `BACKUP_ALLOW_PRIVATE_ENDPOINTS=true` and `ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1`, and covered these steps: connection check passed (§1); two schedules with retention 1 shared one destination prefix, and a third run left one archive in schedule A's folder while schedule B's archive and an unrelated `keep.txt` at the prefix root remained (SC-008); the archive downloaded from the bucket verified as `verified` (§4); an in-place restore after an edit brought back the original title while the document URL stayed the same (SC-003); an archive with one edited collection JSON, uploaded into the schedule folder, was refused with "This archive was changed after it was created" and the document kept its newer edit (SC-006); the failed run's serialized row did not contain the secret key (SC-007). The browser walk-through with `verify-outline` was not run.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. It can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. It **blocks all user stories**.
- **US1 (Phase 3, P1)**: Depends on Foundational only.
- **US2 (Phase 4, P1)**: Depends on Foundational. Its tests use factory destinations, and its UI picker lists destinations from US1, so end-to-end use needs US1.
- **US3 (Phase 5, P1)**: Depends on Foundational. Its test fixtures and real archives come from `ArchiveWriter` (US2), and its archive listing needs schedule folders (US2).
- **US4 (Phase 6, P2)**: Depends on US3, which owns `ArchiveVerifier`, `ImportArchiveSource` and `RestoreDialog`.
- **US5 (Phase 7, P2)**: Depends on US2, which owns `backupScheduleUpdater`, the schedule routes and `ScheduleForm`.
- **US6 (Phase 8, P2)**: Depends on US3 (`BackupRestoreTask`, the restore routes and `ArchivePicker`). It is independent of US4 and US5.
- **US7 (Phase 9, P3)**: Depends on US2, because complete runs populate `includedCollectionIds`.
- **US8 (Phase 10, P3)**: Depends on US1 and US2 (scheduler and routes). It can run in parallel with US5 – US7.
- **Polish (Phase 11)**: Depends on every story that is included in the delivery.

### User Story Dependency Graph

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─┬─▶ US3 ─┬─▶ US4
                                     │        └─▶ US6
                                     ├─▶ US5
                                     ├─▶ US7
                                     └─▶ US8 (also needs US1)
```

### Within Each User Story

- Write the tests first, or alongside the code, and run them with `yarn test <file>`.
- Order the work as: schemas, then commands and libs, then routes and tasks, then processors, then client stores, then components.
- Edits to the same file (`plugins/backups/server/api/schema.ts`, `plugins/backups/server/index.ts`, `BackupsWebsocketProcessor.ts`, `app/components/WebsocketProvider.tsx`, `plugins/backups/client/Settings.tsx`) are sequential and never `[P]`.

### Parallel Opportunities

- **Setup**: the env task and the plugin skeleton can run in parallel.
- **Foundational**:
  - All the shared type and flag tasks can run in parallel.
  - The destinations migration and the three model files can run in parallel. The schedules and runs migrations run in order after the destinations migration.
  - The factories, the model tests, `BackupScheduleHelper`, the crypto helpers, `ZipHelper` and `BackupFeatureHelper` can run in parallel.
  - The three presenters can run in parallel.
  - The client models can run in parallel with the server work.
- After Foundational, US1's tests and its client store and check-result component can run in parallel with its server command work.
- After US2, **US3, US5, US7 and US8** can be staffed in parallel. After US3, **US4 and US6** can run in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Write server/commands/backupDestinationUpdater.test.ts"
Task: "Write plugins/backups/server/api/backupDestinations.test.ts"

# Client pieces alongside the server command:
Task: "Add create/update/delete/check actions to app/stores/BackupDestinationsStore.ts"
Task: "Create plugins/backups/client/components/DestinationCheckResult.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "Add nextRunAt tests to shared/utils/BackupScheduleHelper.test.ts"
Task: "Add tests to server/utils/JSONExportWriter.test.ts and ExportJSONTask.test.ts"
Task: "Write server/commands/backupScheduleUpdater.test.ts"
Task: "Write plugins/backups/server/tasks/BackupSchedulerTask.test.ts"
Task: "Write plugins/backups/server/tasks/BackupRunTask.test.ts"
Task: "Write server/emails/templates/BackupFailedEmail.test.ts"
Task: "Create plugins/backups/server/tasks/ErrorTimedOutBackupRunsTask.ts"
Task: "Create plugins/backups/server/tasks/CleanupOldBackupRunsTask.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Write plugins/backups/server/lib/ArchiveVerifier.test.ts"
Task: "Write server/commands/backupInPlaceRestorer.test.ts"
Task: "Write plugins/backups/server/api/backupRestores.test.ts (in-place part)"
Task: "Write plugins/backups/server/tasks/BackupRestoreTask.test.ts"
Task: "Add restoreFromBackup action in app/actions/definitions/collections.tsx"
```

## Parallel Example: After US2 and US3

```bash
Developer A: Phase 6 (US4)  # verifier UX and inspect
Developer B: Phase 7 (US5)  # shared maintenance and review flag
Developer C: Phase 8 (US6)  # restore as new collection
Developer D: Phase 9 (US7) then Phase 10 (US8)
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1: destinations and Check connection), behind `TeamFlag.ScheduledBackupsBeta` on cloud.
3. **Stop and validate** with quickstart § 1 and the US1 tests. This is beta milestone 1 in the spec.

### Incremental Delivery (mirrors plan.md § Suggested delivery order)

1. Setup, Foundational and **US1**: destinations (MVP).
2. **US2**: schedules, archives, retention and notifications. These are automatic off-site copies (G1).
3. **US3**, then **US4**: verified in-place restore (G2, G6).
4. **US5** and **US6**: shared maintenance and restore as a new collection.
5. **US7** and **US8**: the indicator, admin toggles and audit completeness. This step is ready for GA.

Each increment leaves the earlier stories working and testable.

---

## Notes

- `[P]` tasks touch different files and do not depend on incomplete tasks.
- Story labels map tasks to spec.md user stories for traceability.
- Security invariants are never deferred to later stories:
  - The secret is never presented (US1).
  - SSRF filtering and the own-bucket refusal are in place (Foundational).
  - Field-level schedule rules apply from the first schedule route (US2).
  - Verification happens before any write from the first restore (US3).
- Commit after each task or logical group. Stop at any checkpoint to validate the story on its own.
