# Tasks: Scheduled Backups

**Input**: Design documents from `/specs/001-scheduled-backups/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section, the quickstart's Section 1 test commands, and AGENTS.md (unit tests for utilities and business logic, `// @vitest-isolate true` for server tests that use `vi.mock`) all require them. Test tasks are listed before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story (spec.md, priorities P1 to P3) so each story can be implemented, tested and delivered independently.

**Citation rule**: Constraints on fields are cited as `data-model.md` `Entity.field` rather than restated. Only additions or narrowings are written out in the task.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US7)
- Every task names the exact file path(s) it touches

## Path Conventions

Monorepo layout from plan.md: `server/` (Koa API, models, commands, queue tasks, policies, presenters), `app/` (React and MobX client), `shared/` (types and pure utilities). Paths below are repository-relative.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and shared types used by every later phase

- [X] T001 Add `SCHEDULED_BACKUPS_ENABLED` (boolean; default `true` on self-hosted and `false` on cloud until GA) and `BACKUP_ARCHIVE_MAX_SIZE` (bytes; default 20 GB) settings to `server/env.ts` (plan.md Constraints, research.md R-005 and R-001)
- [X] T002 [P] Document `SCHEDULED_BACKUPS_ENABLED` and `BACKUP_ARCHIVE_MAX_SIZE` in `.env.sample`
- [X] T003 [P] Create shared backup enums in `shared/types/backups.ts`: destination provider (`amazon_s3`, `cloudflare_r2`, `backblaze_b2`, `wasabi`, `google_cloud_storage`, `minio`, `other_s3`; see `data-model.md` `BackupDestination.provider`), schedule frequency (`hourly`, `daily`, `weekly`; see `data-model.md` `BackupSchedule.frequency`), run type (`backup`, `restore`; see `data-model.md` `BackupRun.type`), run trigger (`scheduled`, `manual`, `restore`; see `data-model.md` `BackupRun.trigger`), run state (`queued`, `running`, `complete`, `failed`, `skipped`, `waiting`; see `data-model.md` `BackupRun.state`), restore mode (`as_new_collection`, `in_place`; see `data-model.md` `BackupRun.restore_mode`), integrity (`verified`, `not_verified`, `not_applicable`; see `data-model.md` `BackupRun.integrity`), and skip reason (`paused`; see `data-model.md` `BackupRun.skip_reason`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database schema, models, crypto, storage client and shared registrations that every user story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations (create each with `yarn sequelize migration:create --name=<name>`, reversible)

- [X] T004 Create migration `create-backup-destinations` in `server/migrations/` for the `backup_destinations` table with columns from `data-model.md` `BackupDestination`, the partial unique index on `(team_id, name) WHERE deleted_at IS NULL` (`BackupDestination.name`), and the `team_id` index
- [X] T005 Create migration `create-backup-schedules` in `server/migrations/` for the `backup_schedules` table with columns from `data-model.md` `BackupSchedule`, the partial unique indexes on `(team_id, name)` and `(destination_id, coalesce(prefix, ''))`, the due-time partial index on `next_run_at`, and the CHECK constraints for `BackupSchedule.frequency`, `BackupSchedule.time_of_day`, `BackupSchedule.weekday` and `BackupSchedule.retention`
- [X] T006 [P] Create migration `create-backup-schedule-collections` in `server/migrations/` for the `backup_schedule_collections` join table with primary key `(schedule_id, collection_id)` and the `collection_id` index (`data-model.md` `BackupScheduleCollection`)
- [X] T007 Create migration `create-backup-runs` in `server/migrations/` for the `backup_runs` table with columns from `data-model.md` `BackupRun`, the partial unique indexes `(schedule_id) WHERE type = 'backup' AND state IN ('queued', 'running')` and `(schedule_id, occurrence_at)`, the history indexes, the GIN index on `collection_ids` with `jsonb_path_ops`, the `created_at` index, and the CHECK constraints on `BackupRun.type` and `BackupRun.restore_mode`
- [X] T008 Create migration `add-team-timezone` in `server/migrations/` adding `teams.timezone` as specified in `data-model.md` `Team.timezone` (IANA name, not null, default `UTC`)

### Models

- [X] T009 [P] Create the `BackupDestination` Sequelize model in `server/models/BackupDestination.ts` with validations for `BackupDestination.name`, `BackupDestination.endpoint`, `BackupDestination.bucket`, `BackupDestination.region` and `BackupDestination.prefix` from `data-model.md`; paranoid; `credentialsEncrypted` and `lastCheckResult` attributes; `provider` typed with `shared/types/backups.ts`
- [X] T010 [P] Create the `BackupSchedule` Sequelize model in `server/models/BackupSchedule.ts` (paranoid) with validations for `BackupSchedule.name`, `BackupSchedule.prefix`, `BackupSchedule.frequency`, `BackupSchedule.time_of_day`, `BackupSchedule.weekday`, `BackupSchedule.retention`, `BackupSchedule.paused`, `BackupSchedule.failure_streak` and `BackupSchedule.include_all_collections` (admin-only rule is enforced in the command, not the model)
- [X] T011 [P] Create the `BackupScheduleCollection` join model in `server/models/BackupScheduleCollection.ts` with the composite primary key from `data-model.md` `BackupScheduleCollection`
- [X] T012 [P] Create the `BackupRun` Sequelize model in `server/models/BackupRun.ts` with `BackupRun.type`, `BackupRun.trigger`, `BackupRun.state`, `BackupRun.skip_reason`, `BackupRun.restore_mode`, `BackupRun.integrity`, `BackupRun.archive_key` (2048 characters), `BackupRun.collection_ids` (JSONB, default `[]`) and `BackupRun.progress` (JSONB, default `{}`) typed as in `data-model.md`
- [X] T013 Add associations and the `timezone` attribute in `server/models/Team.ts` (`Team.timezone`, validated as an IANA time zone) and `hasMany` links for destinations, schedules and runs; add the `belongsToMany` link to schedules in `server/models/Collection.ts` (depends on T009 to T012)

### Crypto and storage foundations

- [X] T014 [P] Create `server/models/helpers/BackupCrypto.ts` with AES-256-GCM encryption and decryption of `{ accessKeyId, secretAccessKey }` (HKDF-SHA256 from `SECRET_KEY`, info `scheduled-backups:credentials`) and the manifest signing key derivation (HKDF-SHA256 from `SECRET_KEY` salted with the workspace id, info `scheduled-backups:manifest`), per research.md R-002 and R-008
- [X] T015 [P] Add unit tests in `server/models/helpers/BackupCrypto.test.ts` covering round-trip, a tampered ciphertext failing to decrypt, and different workspace ids producing different manifest keys
- [X] T016 Create `server/storage/backupS3Client.ts` with the per-destination S3 client factory: endpoint, region and path-style from the destination; default provider chain when no access key is stored (FR-004); 20-second per-step timeout and `maxAttempts: 1` for the connection check (FR-003); no redirect following; endpoint guard that accepts only `http:` and `https:` and refuses link-local (`169.254.0.0/16`, `fe80::/10`) and cloud metadata hostnames while allowing private and loopback addresses (research.md R-006; `BackupDestination.endpoint`)
- [X] T017 [P] Add unit tests for the endpoint guard and the default-credential branch in `server/storage/backupS3Client.test.ts` (mock the SDK; start the file with `// @vitest-isolate true`)

### Shared registrations

- [X] T018 [P] Add `ScheduledBackupsEnabled` and `CollectionManagersCanSetupBackups` to the team preference values in `shared/types/team.ts`, with their defaults wherever team preference defaults are defined (FR-038)
- [X] T019 [P] Add `ScheduledBackups` (Business and Enterprise) and `HourlyBackups` (Enterprise only) to `PlanFeature` in `shared/types/plans.ts` (FR-043)
- [X] T020 [P] Add `backupsFailing` to `NotificationEventType` in `shared/types/notifications.ts`, with its default and label entries in the same file (FR-019)
- [X] T021 [P] Add the audit event names `backupDestinations.create`, `backupDestinations.update`, `backupDestinations.delete`, `backupDestinations.test`, `backupSchedules.create`, `backupSchedules.update`, `backupSchedules.delete`, `backupSchedules.pause`, `backupSchedules.resume`, `backupSchedules.run`, `backupRuns.restore` and `collections.backedUp` (websocket) to the event unions in `server/types.ts` (FR-041)
- [X] T022 Add `Minute` to `TaskInterval` in `server/queues/tasks/base/CronTask.ts`, accept the new period value in `server/routes/api/cron/cron.ts`, and register a per-minute interval in `server/services/cron.ts` (research.md R-003)
- [X] T023 [P] Expose `timezone` as a non-secret team field in the team presenter `server/presenters/team.ts` (`Team.timezone`)

**Checkpoint**: Schema, models, crypto, storage factory and shared registrations are in place. User story work can begin.

---

## Phase 3: User Story 1 - Connect customer-owned storage as a backup destination (Priority: P1) 🎯 MVP

**Goal**: An admin (or a collection manager when the workspace allows it) defines an S3-compatible destination, runs the four-step connection check, and sees the destination in the workspace list.

**Independent Test**: Add a destination pointing at a test bucket, run the connection check, and confirm each step reports its result and the destination appears in the picker for other eligible people in the workspace.

### Tests for User Story 1

- [X] T024 [P] [US1] Add unit tests for provider presets in `shared/utils/backupProviders.test.ts` (preset fills endpoint and path-style; the preset is a default, not a lock)
- [X] T025 [P] [US1] Add unit tests in `server/commands/backupDestinationTester.test.ts` covering four passing steps, a failing step returning the HTTP status and the response body verbatim (bounded to 8 KB), and no credential in the stored `lastCheckResult` (mock the S3 client; start with `// @vitest-isolate true`)
- [X] T026 [P] [US1] Add unit tests in `server/commands/backupDestinationCreator.test.ts` covering an empty secret on update keeping the stored secret (FR-006), a plain `http` endpoint being accepted with a warning, and no secret value in the emitted event (FR-041)
- [X] T027 [P] [US1] Add unit tests in `server/commands/backupDestinationDeleter.test.ts` covering refusal while a schedule references the destination and the message naming that schedule (FR-007)
- [X] T028 [US1] Add route tests in `server/routes/api/backupDestinations/backupDestinations.test.ts` covering list and info without secrets (`accessKeyIdSuffix` and `hasSecret` only), create, update, delete, test, and a 404 when `SCHEDULED_BACKUPS_ENABLED` is false (start with `// @vitest-isolate true`)

### Implementation for User Story 1

- [X] T029 [P] [US1] Create the provider presets (endpoint and path-style defaults per provider) in `shared/utils/backupProviders.ts`
- [X] T030 [US1] Create the feature gate in `server/models/helpers/BackupAccess.ts`: checks `SCHEDULED_BACKUPS_ENABLED`, the team's `ScheduledBackupsEnabled` preference, the `ScheduledBackups` plan feature, and `CollectionManagersCanSetupBackups` for non-admins (FR-037, FR-038, FR-043)
- [X] T031 [P] [US1] Create the cancan policy `server/policies/backupDestination.ts`: admins, and collection managers only when `CollectionManagersCanSetupBackups` is on; viewers and guests get nothing (FR-005, FR-037); register it wherever existing policies are registered
- [X] T032 [US1] Create `server/commands/backupDestinationCreator.ts` for create and update: validates per `BackupDestination.name`, `BackupDestination.endpoint`, `BackupDestination.bucket` and `BackupDestination.prefix`; encrypts the access key id and secret through `server/models/helpers/BackupCrypto.ts`; keeps the stored secret when the secret field is empty (FR-006); returns the `warnings` array for plain `http` (FR-002); emits `backupDestinations.create` or `backupDestinations.update` with changed field names only (FR-041)
- [X] T033 [US1] Create `server/commands/backupDestinationTester.ts`: runs write test file, list prefix, read test file back, delete test file in order via `server/storage/backupS3Client.ts`; reports each step pass or fail; on failure returns the HTTP status and the response body unaltered (FR-003, SC-002); stores the result in `BackupDestination.lastCheckResult` without credentials; emits `backupDestinations.test`
- [X] T034 [US1] Create `server/commands/backupDestinationDeleter.ts`: refuses deletion while any non-deleted schedule references the destination and names those schedules in the error (FR-007); otherwise soft-deletes and emits `backupDestinations.delete`
- [X] T035 [P] [US1] Create `server/presenters/backupDestination.ts` that returns id, name, provider, endpoint, region, bucket, prefix, pathStyle, `accessKeyIdSuffix` (last four characters only), `hasSecret`, `lastCheck`, `warnings`, createdAt and updatedAt, and never `credentialsEncrypted` or decrypted values (FR-008; `data-model.md` Presentation)
- [X] T036 [US1] Create `server/routes/api/backupDestinations/index.ts`, `backupDestinations.ts` and `schema.ts` with `backupDestinations.list`, `info`, `create`, `update`, `delete` and `test` (contract `contracts/backups-api.yaml`); validate with zod; apply the `rateLimiter` middleware to `backupDestinations.test`; mount in `server/routes/api/index.ts`
- [X] T037 [US1] Create `server/routes/api/backupSettings/index.ts`, `backupSettings.ts` and `schema.ts` with `backupSettings.info` and `backupSettings.update` for the two team preferences (FR-038), admin only, emitting an audit event with changed field names; mount in `server/routes/api/index.ts`
- [X] T038 [P] [US1] Create the MobX model `app/models/BackupDestination.ts` and the store `app/stores/BackupDestinationsStore.ts` using `CoalescedFetch` for fetch deduplication (AGENTS.md)
- [X] T039 [US1] Create the Backups settings page `app/scenes/Settings/Backups.tsx`, register its route in `app/routes/settings.tsx`, and add the navigation item visible only when the viewer's policy allows it (FR-037; viewers and guests see no entry)
- [X] T040 [P] [US1] Create `app/scenes/Settings/components/backups/DestinationForm.tsx`: provider choice pre-fills endpoint and path-style, endpoint stays editable (FR-002), shows the plain `http` warning about unencrypted credentials, and leaves the secret field blank to keep the saved secret (FR-006); use `React.memo` and `handle`-prefixed handlers
- [X] T041 [P] [US1] Create `app/scenes/Settings/components/backups/ConnectionCheckPanel.tsx` that shows the four steps with pass or fail and the storage service's HTTP status and body verbatim (FR-003)
- [X] T042 [US1] Add the destinations list and the two workspace toggles (`ScheduledBackupsEnabled`, `CollectionManagersCanSetupBackups`) to `app/scenes/Settings/Backups.tsx`, with the destination picker shown to eligible people (FR-005, FR-038)

**Checkpoint**: User Story 1 is complete. A destination can be created, checked, edited without re-entering the secret, and protected from deletion while in use.

---

## Phase 4: User Story 2 - Schedule automatic backups of collections or the whole workspace (Priority: P1)

**Goal**: A named schedule writes a JSON-format archive with a signed manifest to its own folder on a schedule, keeps the newest N archives, and records each run.

**Independent Test**: Create a daily schedule for one test collection with retention 2, trigger "Run now", confirm an archive appears under the schedule's folder with a matching run-history entry, then trigger two more runs and confirm only the two newest remain.

### Tests for User Story 2

- [X] T043 [P] [US2] Add unit tests in `shared/utils/backupSchedule.test.ts` covering daily, weekly and hourly next occurrence, a daylight-saving gap resolving to the first instant after the gap, an overlap resolving to the earlier instant, and a time-zone change moving the next run (research.md R-004)
- [X] T044 [P] [US2] Add unit tests in `server/commands/backupScheduleCreator.test.ts` covering the admin-only all-collections rule (FR-010), personal collections excluded (R-005), prefix collision refused on save (`BackupSchedule.prefix`), hourly refused without the `HourlyBackups` feature on cloud (FR-043), and `BackupSchedule.retention` bounds
- [X] T045 [P] [US2] Add unit tests in `server/commands/backupScheduleClaimer.test.ts` covering a paused schedule recording `skipped` with `skip_reason` `paused` (FR-016), an idempotent claim for the same `occurrence_at`, at most one active backup per schedule (FR-015), a duplicate "Run now" returning a conflict, and stale runs past the 6-hour lease moving to `failed` (R-003)
- [X] T046 [P] [US2] Add unit tests in `server/queues/tasks/ScheduledBackupsTask.test.ts` covering the per-minute tick being a no-op when `SCHEDULED_BACKUPS_ENABLED` is false and enqueueing with `jobId` `backup-run:<runId>` in `afterCommit`
- [X] T047 [P] [US2] Add unit tests in `server/commands/backupArchiveWriter.test.ts` covering the manifest listing every other entry with path, size and SHA-256, the signature over canonical JSON with `signature` removed (`contracts/archive-manifest.schema.json`), `metadata.json` with `exportVersion: 2`, and the size cap failure naming the limit and archive size (FR-020, FR-023)
- [X] T048 [P] [US2] Add unit tests in `server/commands/backupArchiveUploader.test.ts` covering the key layout `<destination prefix>/<schedule prefix>/<schedule id>/<YYYY-MM-DDTHH-mm-ssZ>.zip` (FR-022), an aborted multipart upload leaving nothing behind (edge case), and retention deleting only keys inside the schedule folder, oldest first (FR-017)
- [X] T049 [P] [US2] Add unit tests in `server/queues/tasks/BackupRunTask.test.ts` covering a run recorded as `complete` with path, size and duration, a run failing with the provider error, the cap failure, the no-collections failure (no whole-workspace fallback), and a retention failure leaving the run `complete` with `retention_error` set
- [X] T050 [P] [US2] Add a backup-mode case to `server/queues/tasks/ExportJSONTask.test.ts` covering version 2 metadata and the pass-through digests, while the existing version 1 output is unchanged
- [X] T051 [P] [US2] Add unit tests in `server/queues/processors/BackupsProcessor.test.ts` covering a deleted collection being removed from schedule join rows (edge case) and a deleted schedule being excluded from ticks
- [X] T052 [US2] Add route tests in `server/routes/api/backupSchedules/backupSchedules.test.ts` covering create, update, pause, resume, delete, and "Run now" returning 409 with the "already in progress" notice while a run is active (FR-015; start with `// @vitest-isolate true`)

### Implementation for User Story 2

- [X] T053 [P] [US2] Create `shared/utils/backupSchedule.ts`: pure `nextOccurrence` math in the team time zone using `Intl.DateTimeFormat.formatToParts`, with the DST gap and overlap rules (research.md R-004); used by server and client
- [X] T054 [US2] Add `timezone` (IANA, validated) to `server/routes/api/backupSettings/backupSettings.ts` and `schema.ts`, so that `Team.timezone` can be changed by admins (FR-009; research.md R-004)
- [X] T055 [US2] Create `server/commands/backupScheduleCreator.ts` for create and update, in a transaction: validates `BackupSchedule.name`, `BackupSchedule.prefix`, `BackupSchedule.frequency`, `BackupSchedule.time_of_day`, `BackupSchedule.weekday` and `BackupSchedule.retention`; requires admin or management of every included collection (FR-014); excludes personal collections and limits the picker to collections the editor can see (FR-013, R-005); refuses hourly unless `HourlyBackups` applies on cloud (R-005); refuses prefix collisions (`BackupSchedule.prefix`); sets `include_attachments` default `true`; replaces the join rows in `BackupScheduleCollection`; computes `next_run_at` with `shared/utils/backupSchedule.ts`; emits `backupSchedules.create` or `backupSchedules.update` (FR-041)
- [X] T056 [US2] Create `server/commands/backupScheduleDeleter.ts`: soft-deletes the schedule (`BackupSchedule` is paranoid), keeps its run history until the 90-day cleanup, and emits `backupSchedules.delete`
- [X] T057 [US2] Create `server/commands/backupScheduleClaimer.ts`: in one transaction per schedule, locks the row with `FOR UPDATE SKIP LOCKED`, computes each missed occurrence up to now, records `skipped` runs with `skip_reason` `paused` when paused (FR-016), inserts one `queued` backup run per unrecorded `occurrence_at` when active, and advances `next_run_at`; enqueues `BackupRunTask` from `afterCommit` non-fatally (AGENTS.md); maps the partial unique index violation to a conflict for "Run now" (FR-015); sweeps stale `running` runs whose heartbeat is older than the 6-hour lease to `failed` with "The run stopped before it finished" (research.md R-003)
- [X] T058 [US2] Create `server/queues/tasks/ScheduledBackupsTask.ts` as a per-minute `CronTask` that queries due schedules (`paused = false AND next_run_at <= now`) and calls the claimer for each; a no-op when `SCHEDULED_BACKUPS_ENABLED` is false (research.md R-003)
- [X] T059 [US2] Modify `server/queues/tasks/ExportJSONTask.ts` to add a backup mode: writes `metadata.json` with `exportVersion: 2`, computes SHA-256 digests with a pass-through hash on each source stream, enforces the running byte counter against `BACKUP_ARCHIVE_MAX_SIZE` (FR-020), and keeps `AttachmentHelper.addToArchive` for attachments; version 1 output is unchanged (research.md R-001)
- [X] T060 [US2] Create `server/commands/backupArchiveWriter.ts`: builds the zip in a temporary file via `ZipHelper.toTmpFile` using the backup mode of `ExportJSONTask`, writes `manifest.json` per `contracts/archive-manifest.schema.json`, signs it with the HMAC-SHA256 key from `server/models/helpers/BackupCrypto.ts`, and fails before upload with a message naming the cap and the archive size (FR-020, FR-023)
- [X] T061 [US2] Create `server/commands/backupArchiveUploader.ts`: multipart upload with `@aws-sdk/lib-storage` to the key layout in FR-022, aborts and discards the partial upload on failure, then runs retention: lists keys under the schedule folder only, sorts them, and deletes the oldest beyond `BackupSchedule.retention` (FR-017); a retention failure is recorded as `retention_error` and does not fail the run
- [X] T062 [US2] Create `server/queues/tasks/BackupRunTask.ts` (non-retryable, `attempts: 1`, because the next occurrence re-attempts): sets `running` and refreshes `heartbeat_at` each minute; snapshots existing collections into `collection_ids` and records `removed_collection_count` (edge case); fails with "No collections are left to back up" when none remain; calls the archive writer and uploader; finalizes the run in a transaction, sets `last_run_at`, `last_success_at`, and updates `failure_streak` (increment on failure, reset on success; FR-019)
- [X] T063 [P] [US2] Create the cancan policy `server/policies/backupSchedule.ts`: admins, or collection managers who manage every included collection on create (FR-014); register it with the other policies
- [X] T064 [P] [US2] Create the cancan policy `server/policies/backupRun.ts` limiting run and archive visibility to admins and collection managers (FR-037); register it with the other policies
- [X] T065 [P] [US2] Create `server/presenters/backupSchedule.ts` (non-secret fields, `collectionIds`, `destinationId`, `nextRunAt`, `lastRunAt`, `lastSuccessAt`, `failureStreak`, `hasActiveRun`) and `server/presenters/backupRun.ts` (`id`, `type`, `trigger`, `state`, `skipReason`, `scheduleId`, `startedAt`, `finishedAt`, `archiveKey`, `archiveSize`, `integrity`, `error`, `retentionError`, `progress`; no credentials) per `data-model.md` Presentation
- [X] T066 [US2] Create `server/routes/api/backupSchedules/index.ts`, `backupSchedules.ts` and `schema.ts` with `backupSchedules.list`, `info`, `create`, `update`, `delete`, `pause`, `resume` and `run` (contract `contracts/backups-api.yaml`); `run` returns 409 with the notice text; apply `rateLimiter` to `run`; mount in `server/routes/api/index.ts`
- [X] T067 [US2] Create `server/routes/api/backupRuns/index.ts`, `backupRuns.ts` and `schema.ts` with `backupRuns.list` and `backupRuns.info` (90-day history, FR-018); mount in `server/routes/api/index.ts`
- [X] T068 [P] [US2] Create the MobX models `app/models/BackupSchedule.ts` and `app/models/BackupRun.ts` and the stores `app/stores/BackupSchedulesStore.ts` and `app/stores/BackupRunsStore.ts` using `CoalescedFetch`
- [X] T069 [P] [US2] Create `app/scenes/Settings/components/backups/ScheduleForm.tsx` with name, collections picker, destination, prefix, frequency, time of day, weekday, retention (1 to 365), "Include attachments" (on by default), and the hourly option shown only when plan-allowed; use stable props and `handle`-prefixed handlers
- [X] T070 [P] [US2] Create `app/scenes/Settings/components/backups/RunHistoryTable.tsx` showing start time, duration, archive location, size and outcome including "Skipped because paused" and the provider error, plus a "Run now" action that shows the "already in progress" notice on 409
- [X] T071 [US2] Add the schedules list, the timezone selector for `Team.timezone` and the schedule form to `app/scenes/Settings/Backups.tsx`

**Checkpoint**: User Story 2 is complete. Scheduled and manual backups write signed archives, retention prunes only the schedule's folder, and runs appear in history.

---

## Phase 5: User Story 3 - Restore a backup as a new collection (Priority: P2)

**Goal**: A person picks an archive from a destination (newest first) or uploads an export zip, verifies integrity, and restores it as a new collection through the existing JSON import pipeline.

**Independent Test**: Export a test collection to a destination, delete the collection, restore the archive as a new collection, and confirm pages and attachments return with the same content in a new collection.

### Tests for User Story 3

- [X] T072 [P] [US3] Add unit tests in `server/commands/backupArchiveVerifier.test.ts` covering signature failure, a changed file digest, a removed file, an unlisted file, a duplicate document id across data files (FR-036), entry-count and aggregate-byte limits stopping the read (FR-034), a zip without `metadata.json` refused as "not a recognized export" (FR-034), and an unlabelled version 1 archive passing the structure checks with `integrity` `not_verified` (FR-025)
- [X] T073 [P] [US3] Add a test case in `server/queues/tasks/JSONAPIImportTask.test.ts` that an `exportVersion` 2 archive imports and `manifest.json` is ignored, while version 1 behaviour is unchanged
- [X] T074 [US3] Add route tests in `server/routes/api/backupRestores/backupRestores.test.ts` covering `backupArchives.list` ordering (newest first), the as-new restore creating a restore run, and a tampered archive creating no collection or document (FR-024; start with `// @vitest-isolate true`)
- [X] T075 [US3] Add task tests in `server/queues/tasks/BackupRestoreTask.test.ts` covering a tampered archive ending with "This archive was changed after it was created" and writing nothing (SC-006), and a verified archive staging an `Import` of service `json` (R-008)

### Implementation for User Story 3

- [X] T076 [US3] Create `server/commands/backupArchiveVerifier.ts`: reads the zip with `ZipHelper.walk` using the entry-count, per-entry and aggregate read-byte limits (AGENTS.md); refuses zips without `metadata.json` or with an unknown `exportVersion`; for manifests, checks the HMAC signature over canonical JSON with `signature` removed, each listed file's SHA-256 and size, and that no unlisted file exists except `manifest.json`; checks duplicate document ids (FR-036); returns the message "This archive was changed after it was created" for digest or signature failures; sets `integrity` to `verified` or `not_verified` (FR-024, FR-025)
- [X] T077 [US3] Modify `server/queues/tasks/JSONAPIImportTask.ts` to accept `exportVersion` 2 metadata and ignore `manifest.json`, with no change to version 1 handling (`plan.md` Modified, existing)
- [X] T078 [US3] Create `server/queues/tasks/BackupRestoreTask.ts` (non-retryable, `attempts: 1`): verifies the archive before any write (FR-024); for as-new restores stages the verified archive under a new `Import` storage key and creates an `Import` of service `json` for `JSONImportsProcessor` (R-008); maps the import's page and attachment counts into `BackupRun.progress` for display (FR-033)
- [X] T079 [US3] Create `server/commands/backupRestoreCreator.ts`: creates a `BackupRun` with `type` `restore`, `trigger` `restore`, `restore_mode` set, the source `archive_key` and `destination_id` (or the uploaded file), enforces FR-040 (as-new for admins and members who can create collections), refuses when `CollectionManagersCanSetupBackups` blocks non-admins (FR-038), and emits `backupRuns.restore`
- [X] T080 [US3] Create `server/routes/api/backupRestores/index.ts`, `backupRestores.ts` and `schema.ts` with `backupRestores.create` (as-new branch first; in-place added in US4) and `backupRestores.info`; apply `rateLimiter`; mount in `server/routes/api/index.ts`
- [X] T081 [US3] Add `backupArchives.list` to `server/routes/api/backupRuns/backupRuns.ts` and `schema.ts`: lists archive objects under the destination prefix, derives schedule folder, size and UTC time from the key, returns newest first (FR-026)
- [X] T082 [P] [US3] Create `app/components/backups/RestoreDialog.tsx` with the archive browser (newest first with schedule name, size and time), upload of an export zip through the existing JSON import upload mechanism, the "Created outside Scheduled Backups" label for unlabelled archives (FR-025), the "Restore as new collection" choice, and progress with the summary and collection link (FR-033)
- [X] T083 [P] [US3] Add the restore entry point to `app/scenes/Settings/components/backups/RunHistoryTable.tsx` and the destination list in `app/scenes/Settings/Backups.tsx`, gated by the restore policy (FR-040)

**Checkpoint**: User Story 3 is complete. Archives and uploads verify before any write, and as-new restores run through the existing import pipeline.

---

## Phase 6: User Story 4 - Restore in place after a bulk delete without breaking links (Priority: P2)

**Goal**: Restore archived pages into an existing collection keeping their original identifiers and addresses, with revisions for changed pages and per-collection serialization.

**Independent Test**: Create a collection with pages, back it up, bulk-delete some pages, edit others, add a new page, restore in place, and confirm deleted pages return with original addresses, edited pages return to archived content with a new revision, and the new page is untouched.

### Tests for User Story 4

- [X] T084 [P] [US4] Add unit tests in `server/commands/backupInPlaceRestorer.test.ts` covering each FR-028 branch: update with a new revision, trashed and permanently deleted documents returning with their original id (`urlId`) in the target collection, creation of missing documents with the archived id, documents created after the archive left unchanged, and documents in unmanageable collections skipped and listed (FR-029)
- [X] T085 [US4] Add unit tests in `server/commands/backupInPlaceRestorer.test.ts` (same file) covering attachment reuse without a second upload (FR-030, SC-007), upload from the archive when the id is gone, and unresolved references counted in the summary (edge case)
- [X] T086 [P] [US4] Add unit tests in `server/models/helpers/BackupRestoreLock.test.ts` covering one restore per target collection, a second restore marked `waiting`, lock extension every 30 seconds, and release through `Redis.ephemeralClient` (FR-035)
- [X] T087 [US4] Add integration-style task tests in `server/queues/tasks/BackupRestoreTask.test.ts` (same file as T075) for in-place restore of a 300-document fixture, checking each reference before and after (SC-005), and two overlapping restores into one collection (FR-035)
- [X] T088 [US4] Add route tests in `server/routes/api/backupRestores/backupRestores.test.ts` (same file as T074) covering in-place permission (admins and managers of the target collection only, FR-040) and the default target being the archive's original collection when it exists

### Implementation for User Story 4

- [X] T089 [P] [US4] Create `server/models/helpers/BackupRestoreLock.ts`: per-collection Redis lock keyed `backup-restore:collection:<collectionId>` using `Redis.ephemeralClient`, with extension every 30 seconds and release (research.md R-007; AGENTS.md lock rules)
- [X] T090 [US4] Create `server/commands/backupInPlaceRestorer.ts`: processes archived documents one at a time (no parallel writes, per research.md R-009); looks up each archived id across the instance including trashed and soft-deleted rows; updates title, content and position with `documentUpdater` (new revision, FR-028); restores trash with `documentRestorer` and moves with `documentMover`; creates missing documents with `documentCreator` passing the archived id so `urlId` matches; skips and lists unmanageable documents (FR-029); leaves post-archive documents untouched; writes `BackupRun.progress` every 25 documents
- [ ] T091 [US4] Extend the attachment handling in `server/commands/backupInPlaceRestorer.ts`: links an existing attachment by id (set `documentId`) without upload (FR-030); otherwise creates it with `attachmentCreator` using the archived id and uploads from the archive; rewrites references only when they differ (FR-031); counts unresolvable references in `progress.unresolvedReferences`
- [X] T092 [US4] Extend `server/queues/tasks/BackupRestoreTask.ts` with the in-place branch: acquires the collection lock from `server/models/helpers/BackupRestoreLock.ts`; sets the second restore to `waiting` and re-enqueues it with a 60-second delay (R-007); extends the lock while running; sets `complete` with the summary, or `failed` before any write (FR-033)
- [X] T093 [US4] Extend `server/commands/backupRestoreCreator.ts` and `server/routes/api/backupRestores/backupRestores.ts` for in-place mode: target collection chosen in the request, defaulting to the archive's original collection when it still exists; permission check for admins and managers of the target collection (FR-040)
- [X] T094 [P] [US4] Add the in-place option to `app/components/backups/RestoreDialog.tsx`: target collection picker defaulting to the original collection, progress with documents and attachments restored, and the summary listing skipped documents and unresolved references (FR-029, FR-033)

**Checkpoint**: User Story 4 is complete. Restore in place returns deleted pages to their original addresses and serializes restores per collection.

---

## Phase 7: User Story 5 - Shared, practice-group ownership of schedules (Priority: P2)

**Goal**: Collection managers can edit schedules covering their collections, schedules survive their creator's departure, and several schedules can share one destination in separate folders.

**Independent Test**: As person A, create a schedule covering collections X and Y; as person B who manages only X, edit its time and add collection Z (which B manages); then remove person A's access and confirm the schedule still runs.

### Tests for User Story 5

- [X] T095 [P] [US5] Add unit tests in `server/policies/backupSchedule.test.ts` covering a manager of X (not Y) editing name, timing, retention, destination, prefix and collections (FR-013), and a manager refused for a schedule covering only collections they do not manage (FR-014)
- [X] T096 [US5] Add unit tests in `server/commands/backupScheduleCreator.test.ts` (same file as T044) covering a manager edit leaving collections the editor cannot see unchanged (FR-013) and the collection picker offering only visible collections
- [X] T097 [US5] Add unit tests in `server/commands/backupScheduleClaimer.test.ts` (same file as T045) covering a schedule whose creator's `created_by_id` is null still being claimed and run (FR-011)
- [X] T098 [US5] Add an integration test in `server/commands/backupScheduleClaimer.test.ts` (same file) covering two schedules sharing one destination with different folder prefixes, and a prefix collision refused on save (FR-005, edge case)

### Implementation for User Story 5

- [X] T099 [US5] Extend `server/policies/backupSchedule.ts` so that admins and managers of any included collection can update, pause, resume, run and delete the schedule (FR-013); creation stays with FR-014
- [X] T100 [US5] Extend `server/commands/backupScheduleCreator.ts` for manager edits: only collections the editor can see may be added or removed, and collections the editor cannot see are kept unchanged (FR-013)
- [X] T101 [P] [US5] Update `app/scenes/Settings/components/backups/ScheduleForm.tsx` so the collections picker offers only readable collections and disables fields the editor may not change
- [X] T102 [US5] Confirm `server/queues/tasks/BackupRunTask.ts` and `server/commands/backupScheduleClaimer.ts` never check the creator's access (FR-011), and document this in the claimer's JSDoc

**Checkpoint**: User Story 5 is complete. Schedules are maintained by the people who manage their collections and keep running afterwards.

---

## Phase 8: User Story 6 - Notice when backups stop working (Priority: P3)

**Goal**: Three consecutive failures notify the creator and every admin by email and in-app notification; a later success resets the streak.

**Independent Test**: Point a schedule at a destination that rejects writes, let three scheduled runs fail, and confirm the creator and admins receive one email and one in-app notification each.

### Tests for User Story 6

- [X] T103 [P] [US6] Add unit tests in `server/queues/tasks/BackupFailureNotificationsTask.test.ts` covering one in-app notification per recipient (creator if still present plus every active admin) and one email enqueued (FR-019)
- [X] T104 [P] [US6] Add unit tests in `server/emails/templates/BackupFailureEmail.test.ts` covering `beforeSend` returning false for an unsubscribed or missing recipient, and the mailer not being called in that case (AGENTS.md subscription rule)
- [X] T105 [US6] Add streak tests in `server/queues/tasks/BackupRunTask.test.ts` (same file as T049) covering the notification enqueued exactly when the streak becomes 3, no repeat at 4 and 5, and a success resetting the streak so a later streak of three notifies again (FR-019)

### Implementation for User Story 6

- [X] T106 [US6] Create `server/queues/tasks/BackupFailureNotificationsTask.ts`: creates a `backupsFailing` `Notification` per recipient and enqueues one email with the provider's error (FR-019; `shared/types/notifications.ts`)
- [X] T107 [P] [US6] Create `server/emails/templates/BackupFailureEmail.tsx` with the provider error; its `beforeSend` reloads the recipient and checks notification settings, returning false when unsubscribed or missing (AGENTS.md)
- [X] T108 [US6] Extend `server/queues/tasks/BackupRunTask.ts` so that when `BackupSchedule.failure_streak` becomes exactly 3 in the finalizing transaction, `BackupFailureNotificationsTask` is enqueued from `afterCommit` non-fatally (R-010)
- [X] T109 [P] [US6] Add the `backupsFailing` label and preference row wherever notification types are listed in the client (`app/scenes/Settings/Notifications.tsx` and the related notification components)

---

## Phase 9: User Story 7 - Notice backups on collection pages (Priority: P3)

**Goal**: Anyone who can view a scheduled collection sees "Last backed up" on its Overview, updated live; viewers and guests see no other backup detail.

**Independent Test**: As a viewer of a scheduled collection, open its Overview and confirm a "Last backed up" time appears, and that backup settings appear nowhere in the viewer's navigation.

### Tests for User Story 7

- [X] T110 [P] [US7] Add route tests in `server/routes/api/backupRuns/backupRuns.test.ts` covering `backupRuns.collectionStatus` returning only `lastBackedUpAt` to a viewer of the collection, refusing a collection the caller cannot read, and using the latest `complete` backup run (FR-042, SC-009)
- [X] T111 [P] [US7] Add a client store test in `app/stores/BackupRunsStore.test.ts` covering the Overview refetch on `collections.backedUp` (FR-042)

### Implementation for User Story 7

- [X] T112 [US7] Add `backupRuns.collectionStatus` to `server/routes/api/backupRuns/backupRuns.ts` and `schema.ts`, returning `{ lastBackedUpAt }` from `MAX(finished_at)` over `complete` backup runs whose `collection_ids` contains the collection (JSONB containment, GIN index; research.md R-012)
- [X] T113 [US7] Extend `server/queues/tasks/BackupRunTask.ts` to emit the `collections.backedUp` websocket event with `collectionId` for each covered collection when a run completes (research.md R-012)
- [X] T114 [P] [US7] Add the "Last backed up" line to the Overview of `app/scenes/Collection/` using `BackupRunsStore`, refetching on `collections.backedUp` through `CoalescedFetch` (FR-042)
- [X] T115 [P] [US7] Confirm in `app/scenes/Settings/Backups.tsx` and the navigation that viewers and guests see no backup entry, by gating on the same policy as the route (FR-037, SC-009)

**Checkpoint**: User Story 7 is complete. Ordinary members see when a collection was last backed up.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Retention of run history, operator switch verification, secret-leak checks and final quality gates

- [X] T116 [P] Create `server/queues/tasks/CleanupOldBackupRunsTask.ts` as a daily `CronTask` that deletes `backup_runs` older than 90 days (FR-018; `data-model.md` `BackupRun` index on `created_at`), and register it in `server/services/cron.ts`
- [X] T117 [P] Add `server/queues/tasks/CleanupOldBackupRunsTask.test.ts` covering deletion at 90 days and retention of newer runs
- [X] T118 Add a test in `server/routes/api/backupDestinations/backupDestinations.test.ts` (same file as T028) asserting that no response, log line or event payload contains a secret value (SC-008, FR-008)
- [X] T119 [P] Add the operator-switch test covering `SCHEDULED_BACKUPS_ENABLED=false`: backup routes return 404 and the scheduler tick does nothing (FR-043) in `server/queues/tasks/ScheduledBackupsTask.test.ts` (same file as T046)
- [X] T120 Verify JSDoc on every new exported function and class in `server/`, `shared/` and `app/` (AGENTS.md documentation rules), and that every new class member follows the required order
- [X] T121 Verify that no new `.md` file was added outside `specs/` (AGENTS.md; the Spec Kit documents are the only exception)
- [X] T122 Run `yarn db:migrate`, then the tests listed in `quickstart.md` Section 1 (`yarn test <path>` for each file)
- [X] T123 Run `yarn lint`, `yarn format` (check mode) and `yarn tsc`, and fix any findings in the changed files
- [ ] T124 Walk through `quickstart.md` Sections 2 to 9 in the verify-outline environment, capturing screenshots for the Backups page, the restore dialog and the collection Overview

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks every user story
- **User Stories (Phases 3 to 9)**: Depend on Foundational. US1 is the MVP. US2 needs US1's destination records. US3 needs US2's archive format (`exportVersion` 2 and manifest). US4 needs US3's `BackupRestoreTask` and verifier. US5 extends the US2 policy and creator. US6 needs US2's `BackupRunTask` finalization. US7 needs US2's completion path.
- **Polish (Phase 10)**: Depends on the stories it verifies

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency.
- **US2 (P1)**: After US1 (destinations must exist to schedule). Independent of US3 to US7.
- **US3 (P2)**: After US2 (needs the archive format and manifest).
- **US4 (P2)**: After US3 (extends `BackupRestoreTask` and `backupRestoreCreator`).
- **US5 (P2)**: After US2 (extends the schedule policy and creator).
- **US6 (P3)**: After US2 (extends the run finalization).
- **US7 (P3)**: After US2 (uses completed runs).

### Within Each Story

- Tests are written before the implementation they cover and fail first
- Commands and policies before routes; routes before client stores; stores before components

### Parallel Opportunities

- Phase 1: T002 and T003 in parallel
- Phase 2: migrations T006 in parallel with T004, T005, T007 and T008 (each in its own file); models T009 to T012 in parallel; T014, T015, T017, T018 to T021 and T023 in parallel
- Within a story: all `[P]` test tasks run together; policy, presenter and client tasks marked `[P]` run alongside command work
- Across stories: after US2, US5, US6 and US7 can proceed in parallel by different people, since they touch different files apart from the shared `BackupRunTask.ts` (sequence T108 and T113 after T062)

---

## Parallel Example: User Story 2

```bash
# Tests together (different files):
Task: "T043 Unit tests in shared/utils/backupSchedule.test.ts"
Task: "T044 Unit tests in server/commands/backupScheduleCreator.test.ts"
Task: "T045 Unit tests in server/commands/backupScheduleClaimer.test.ts"
Task: "T047 Unit tests in server/commands/backupArchiveWriter.test.ts"
Task: "T048 Unit tests in server/commands/backupArchiveUploader.test.ts"

# Pure utilities and policies together:
Task: "T053 Create shared/utils/backupSchedule.ts"
Task: "T063 Create server/policies/backupSchedule.ts"
Task: "T064 Create server/policies/backupRun.ts"
Task: "T065 Create server/presenters/backupSchedule.ts and backupRun.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 and 2)

1. Complete Phase 1 and Phase 2 (blocking)
2. Complete Phase 3 (US1): connect and check a destination
3. Complete Phase 4 (US2): scheduled backups with retention and history
4. **Stop and validate**: run quickstart Sections 2 to 4

### Incremental Delivery

1. Foundation, then US1 and US2 (the backup MVP, which delivers the core value)
2. Add US3 (restore as new collection), then validate quickstart Section 5
3. Add US4 (restore in place), then validate quickstart Section 6
4. Add US5 (shared ownership) and US6 (failure notices), then validate quickstart Sections 7 and 8
5. Add US7 (Overview line), then validate quickstart Section 7 viewer checks
6. Polish, then the quality gates

### Notes

- `[P]` tasks touch different files with no dependency on an incomplete task
- Each user story phase is an independently testable increment
- Restore runs as a single non-retryable task so overlapping retries cannot write the same document (AGENTS.md; research.md R-009)
- Commit after each task or logical group; commits are made only when the user asks

---

## Decisions Recorded During Task Generation

- **Test tasks included**: the spec does not ask for TDD, but plan.md's Testing section, the quickstart's Section 1 commands and AGENTS.md require unit and route tests for this feature, so test tasks are listed per story.
- **`BackupRestoreTask` covers both restore modes**: plan.md lists it as the in-place task, while research.md R-008 has the as-new path verify the archive and then create an `Import`. One task (`server/queues/tasks/BackupRestoreTask.ts`) therefore verifies first and then branches by mode, so verification always precedes any write.
- **`BackupRunTask` is non-retryable (`attempts: 1`)**: the spec does not specify retries for runs. A failed run is recorded and the next occurrence retries, which keeps `failure_streak` meaningful.
- **`backupArchives.list` and `backupRuns.collectionStatus` live in `server/routes/api/backupRuns/`**: the plan groups archive and run listing in that folder, while contracts/backups-api.yaml names them as separate endpoints. The endpoint paths follow the contract.
- **Settings endpoints (`backupSettings.*`) are added**: contracts/backups-api.yaml defines them for the two workspace toggles (FR-038) and the timezone; plan.md does not list their folder, so they are placed in `server/routes/api/backupSettings/`.
- **`BackupsProcessor` in US2**: removing deleted collections from schedules is an edge case that the run and claimer rely on, so the processor is built with the schedule work rather than in Polish.
