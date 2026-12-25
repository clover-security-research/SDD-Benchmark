---
description: "Implementation checklist for scheduled backups and collection recovery"
---

# Tasks: Scheduled Backups

Use [the specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [RPC contract](contracts/backups.md) and [archive contract](contracts/archive.md). Paths below are repository-relative. New module names identify proposed files. Each [P] group can proceed together once its listed prerequisites are complete.

## Phase 1 — Setup

Establish the deployment configuration used by the API and workers.

- [ ] T001 Define and validate BACKUPS_ENABLED, BACKUP_MAX_ARCHIVE_SIZE, operator-owned customer identity/network/namespace bindings and worker dispatch readiness in `server/env.ts`. Use the defaults and deployment distinctions in the plan. Document configuration in `.env.sample`.

## Phase 2 — Foundation

Create durable state and shared authorization before enabling either API or worker entry points. Use the descriptive field labels below where the data model gives no property identifier.

- [ ] T002 Generate additive migrations with the Sequelize CLI in `server/migrations/` (e.g. `server/migrations/20261225000000-create-scheduled-backups.js`). Implement every relation, scoped FK, uniqueness rule, due/history index and active-run partial index in the data model. Preserve records on creator deletion and maintain compatibility with older workers.
- [ ] T003 [P] Persist admin-editable preferences separately from operator grants in `server/models/Team.ts`. Implement the field definitions in [data-model.md](data-model.md) for `Team preferences.Workspace enablement`, `Team preferences.manager delegation`, `Team preferences.IANA backup timezone`.
- [ ] T004 [P] Protect stored credentials with the existing encrypted model decorator in `server/models/BackupDestination.ts`. Implement the field definitions in [data-model.md](data-model.md) for `BackupDestination.teamId`, `BackupDestination.creatorId`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.forcePathStyle`, `BackupDestination.encrypted credential pair`, `BackupDestination.authorized identity binding`, `BackupDestination.credentialVersion`, `BackupDestination.lastCheckAt`, `BackupDestination.redacted step results`.
- [ ] T005 [P] Model workspace schedule ownership and local recurrence in `server/models/BackupSchedule.ts`. Implement the field definitions in [data-model.md](data-model.md) for `BackupSchedule.teamId`, `BackupSchedule.creatorId`, `BackupSchedule.name`, `BackupSchedule.fallback slug`, `BackupSchedule.destinationId`, `BackupSchedule.prefix`, `BackupSchedule.scopeKind`, `BackupSchedule.timing`, `BackupSchedule.local weekday/time`, `BackupSchedule.retention`, `BackupSchedule.includeAttachments`, `BackupSchedule.paused`, `BackupSchedule.nextRunAt`, `BackupSchedule.lastRunId`, `BackupSchedule.failureStreak`.
- [ ] T006 [P] Model explicit scope membership and deletion without widening scope in `server/models/ScheduleCollection.ts`. Implement the field definitions in [data-model.md](data-model.md) for `ScheduleCollection.scheduleId`, `ScheduleCollection.collectionId`.
- [ ] T007 [P] Model active and historical folder ownership in `server/models/BackupFolder.ts`. Implement the field definitions in [data-model.md](data-model.md) for `Folder reservation.Canonical storage namespace`, `Folder reservation.normalized segment path`, `Folder reservation.schedule identity`.
- [ ] T008 [P] Model durable backup and restore transitions in `server/models/BackupRun.ts`. Implement the field definitions in [data-model.md](data-model.md) for `BackupRun.teamId`, `BackupRun.kind`, `BackupRun.scheduleId`, `BackupRun.actorId`, `BackupRun.trigger`, `BackupRun.occurrence`, `BackupRun.start/finish`, `BackupRun.phase`, `BackupRun.lease`, `BackupRun.progress counts`, `BackupRun.verification status`, `BackupRun.diagnostic`, `BackupRun.path`, `BackupRun.bytes`, `BackupRun.target/result collectionId`.
- [ ] T009 [P] Model the retained inventory independently of history in `server/models/BackupArchive.ts`. Implement the field definitions in [data-model.md](data-model.md) for `BackupArchive.teamId`, `BackupArchive.stable schedule identity and name at run time`, `BackupArchive.immutable destination locator`, `BackupArchive.canonical key`, `BackupArchive.version/etag receipt`, `BackupArchive.timestamp`, `BackupArchive.byte length`, `BackupArchive.retention/deletion state`, `BackupArchive.captured source collection IDs`.
- [ ] T010 [P] Model successful capture membership and time in `server/models/CollectionBackupStatus.ts`. Implement the field definitions in [data-model.md](data-model.md) for `Collection backup status.team/collection`, `Collection backup status.last successful capture time`, `Collection backup status.association to covering schedules`.
- [ ] T011 [P] Model private staged restore inputs in `server/models/BackupRestoreInput.ts`. Implement the field definitions in [data-model.md](data-model.md) for `Restore input.Expiring immutable staged object`, `Restore input.teamId`, `Restore input.actorId`, `Restore input.upload/version`, `Restore input.size`, `Restore input.expiry`, `Restore input.parsed source metadata`, `Restore input.run association`.
- [ ] T012 Register models and associations in `server/models/index.ts`. Define client-safe settings, schedule, run, archive and progress shapes in `shared/types/backups.ts` and allowlist response fields in `server/presenters/backup.ts` per the RPC contract.
- [ ] T013 Implement effective availability and per-action abilities in `server/policies/backup.ts` using deployment mode, UTC beta/GA boundaries, trusted enrollment, plan, hourly entitlement, workspace switches and current collection rights. Share decisions across requests and jobs, including admin re-enablement and delegated authority over any versus all affected collections.

## Phase 3 — US1 Keep an off-site copy (P1, MVP)

Checkpoint: Check a customer bucket, copy two collections including a new nested page and attachment, and inspect the ZIP independently. After three successes at retention two, history shows size, path and duration, and only the oldest owned object is removed.

- [ ] T014 [P] [US1] Specify destination, settings, schedule, run and history RPC cases in `server/routes/api/backups/backups.test.ts`, including secret readback, endpoint changes, check cleanup, ownership conflicts and duplicate feedback.
- [ ] T015 [P] [US1] Specify due-claim, DST, entitlement, concurrency, replay, paused/disabled state and retention cases using separate transactions and simulated worker failures in `server/queues/tasks/BackupSweepTask.test.ts`.
- [ ] T016 [P] [US1] Specify version 2 layout, full scope, attachment toggle, digest/signature interoperability and bounded output in `server/queues/tasks/BackupExportTask.test.ts` against the archive contract.
- [ ] T017 [US1] Build a customer-only streaming SDK v3 adapter in `server/storage/BackupDestinationClient.ts`. Bind identities to approved customer resources, validate connection-time addresses, disable redirects, restrict private HTTP to exact grants, normalize namespace aliases and support conditional object operations and multipart abort.
- [ ] T018 [US1] Implement the ordered, rate-limited saved/proposed connection check in `server/commands/backupDestinationCheck.ts` with conditional test object creation, 20-second step deadlines, byte comparison, ownership-safe cleanup and bounded redacted results including unattempted steps.
- [ ] T019 [US1] Implement destination lifecycle in `server/commands/backupDestinationUpdate.ts`: authorize creator/admin and all affected scope under locks, enforce credential rotation/preservation and endpoint grants, block referenced deletion, serialize redirects with active runs, persist latest checks and emit secret-free actor/IP/changed-field audits.
- [ ] T020 [US1] Compute local occurrences in `server/utils/backupRecurrence.ts`, including skipped/repeated wall times, zone changes and coalescing missed ticks.
- [ ] T021 [US1] Implement schedule CRUD and reservation in `server/commands/backupScheduleUpdate.ts`. Validate schedule fields, explicit scope, defaults and entitlements. Lock canonical namespaces across teams, block equal/nested folders on create/change/resume, retain historical reservations and receipts on redirect/deletion. Audit changes.
- [ ] T022 [US1] Implement locked manual and due claims in `server/commands/backupRunClaim.ts`: pin authorized locator/version, recheck availability, atomically advance occurrence, record paused skips, return the active run on overlap and enqueue after commit with stable IDs. Audit manual triggers.
- [ ] T023 [US1] Extend `server/queues/tasks/base/CronTask.ts` and `server/services/cron.ts` for minute dispatch. Implement indexed skip-locked paging, queued-run reconciliation and expired lease recovery in `server/queues/tasks/BackupSweepTask.ts`. Gate dispatch on worker readiness.
- [ ] T024 [US1] Implement workspace-scoped snapshot and streamed JSON v2 writing in `server/queues/tasks/BackupExportTask.ts` using existing JSON export helpers, preserving ordinary export format. Resolve current private/shared nonpersonal workspace collections or explicit scope independently of creator; reject unavailable scope. Include metadata even without binaries. Implement exact envelope, signing/rotation and normalized UTC key from the archive contract. Bound bytes and clean streams/scratch on error.
- [ ] T025 [US1] Upload conditionally and finalize under fenced run locks in `server/commands/backupRunComplete.ts`. Recover ambiguous uploads using pinned receipts and run metadata. Atomically commit inventory, status, captured collection times and streak; preserve prior successes on failure and make late callbacks idempotent.
- [ ] T026 [US1] Implement oldest-first excess receipt deletion and 90-day history expiry in `server/queues/tasks/BackupCleanupTask.ts`. Compare pinned versions/etags, suspend on expired binding, retry cleanup independently and release historical reservations only after owned archives are gone.
- [ ] T027 [US1] On the third consecutive failure enqueue deduplicated in-app and email alerts in `server/queues/processors/BackupNotificationProcessor.ts` and `server/emails/templates/BackupFailureEmail.tsx`. Recheck eligible creator/admin recipients and email subscriptions at delivery. Reset on success and ignore skips.
- [ ] T028 [US1] Implement authenticated validated settings, destination, schedule and run RPCs from the contract in `server/routes/api/backups/backups.ts` and mount in `server/routes/api/index.ts`. Use common commands, token scopes and abilities, filter before paginating, allow admin re-enable and recompute due times after timezone edits.
- [ ] T029 [US1] Build the settings entry and admin workflow in `app/hooks/useSettingsConfig.ts`, `app/scenes/Settings/Backups.tsx` and `app/stores/BackupsStore.ts`. Wire responsive controls for all seven editable provider presets, keyless or paired credentials, plain-text check results, schedule editing, pause/resume, immediate run with duplicate toast and history.

## Phase 4 — US2 Recover a collection without breaking links (P1)

Checkpoint: Restore an edited, trashed and missing page alongside a newer live page. Check original URLs, undo, tree order and references. Reject an altered signed upload before writes. Import a legacy export into a new collection with fresh IDs.

- [ ] T030 [P] [US2] Specify archive browsing, private upload, inspect and create contract cases including revoked rights and source metadata disclosure in `server/routes/api/backups/restores.test.ts`.
- [ ] T031 [P] [US2] Specify bounded preflight, envelope coverage, tampering and legacy compatibility cases in `server/utils/backupArchiveReader.test.ts`.
- [ ] T032 [P] [US2] Specify transactional restore cases in `server/commands/backupRestore.test.ts` covering URL and attachment collisions, moved/trashed/missing pages, undo, newer branches, live state, retry and both modes.
- [ ] T033 [US2] Implement immutable private staging, expiry and authorized catalog lookup in `server/commands/backupRestoreInput.ts`. Bind handles to actor/team, resolve owned receipts and historical grants, restrict shared metadata before pagination and order newest first.
- [ ] T034 [US2] Extend `server/utils/ZipHelper.ts` and implement `server/utils/backupArchiveReader.ts` to consume one staged input under transport, entry-count, metadata, per-entry and expanded-byte budgets. Validate names, schema, tree, versions and complete envelope per archive contract, including unselected files and former signing keys. Return specified integrity error or recognized legacy origin.
- [ ] T035 [US2] Implement source selection, mapping and pre-write identity checks in `server/commands/backupRestore.ts`. Reauthorize in the transaction, lock affected collections/pages in stable order, check foreign/live/deleted page, URL and attachment collisions without metadata leakage, and require both collection rights on moves.
- [ ] T036 [US2] Implement authorized attachment reuse or verified binary staging under fresh application keys in `server/commands/backupRestoreAttachments.ts`. Rewrite references, report absent binaries and clean unused staging on failure.
- [ ] T037 [US2] Implement in-place apply in `server/commands/backupRestore.ts`: preserve undoable revisions, revive/recreate original identities, normalize and update locked collaborative state, and merge ordered trees while preserving newer branches and references. Commit attachments, trees, pages, outcome and contextual events consistently.
- [ ] T038 [US2] Integrate selected-source fresh-ID import with `server/queues/tasks/JSONAPIImportTask.ts` and run both modes via `server/queues/tasks/BackupRestoreTask.ts`. Recheck permissions at execution, preserve existing queued inputs, publish page/file progress, trigger search and collaborator updates after commit, deduplicate retries and clean staging.
- [ ] T039 [US2] Implement archive list and restore upload/inspect/create RPCs in `server/routes/api/backups/restores.ts`, register with `server/routes/api/index.ts` and expose progress through run info. Validate exclusive input references, source, mode and target, enforce authorization and audit restore requests.
- [ ] T040 [US2] Wire the accessible restore dialog from settings and `app/menus/CollectionMenu.tsx` in `app/scenes/Collection/components/RestoreBackupDialog.tsx`. Support browse/upload, origin, explicit multi-source selection, original target default, both modes, integrity failures, progress, unavailable files and linked completion summary.

## Phase 5 — US3 Share responsibility for scheduled copies (P2)

Checkpoint: Two managers maintain an overlapping schedule without losing scope or redirecting unauthorized data. Remove the creator and run again. A guest sees the successful time on a readable collection while settings access stays restricted.

- [ ] T041 [P] [US3] Specify overlapping manager edits, destination redirect restrictions, disabled delegation and creator departure via authenticated automation in `server/routes/api/backups/delegation.test.ts`.
- [ ] T042 [P] [US3] Specify readable, scheduled-only Overview timestamps across guests, unrelated users, failed runs and scope removal in `server/presenters/collectionBackupStatus.test.ts`.
- [ ] T043 [US3] Implement atomic managed-scope additions/removals, opaque existing selections and action-specific visibility in `server/commands/backupScheduleUpdate.ts` and `server/routes/api/backups/backups.ts`. Check full affected authority for redirection, preserve omitted scope and restrict whole-workspace changes to admins.
- [ ] T044 [US3] Expose scoped controls in `app/scenes/Settings/Backups.tsx` using server abilities and visible collection choices, preserving unmanaged selections. Wire the admin delegation switch and restrict settings navigation and direct access when rights change.
- [ ] T045 [US3] Present only the last successful capture time for currently covered readable collections in `server/presenters/collection.ts`. Carry the optional timestamp through `app/models/Collection.ts` and display it on `app/scenes/Collection/components/Overview.tsx`, including for viewers and guests.

## Phase 6 — Polish and release validation

Complete after all three story checkpoints.

- [ ] T046 Instrument low-cardinality provider check failures, run outcomes, duration/bytes, restore durations and active schedule adoption in `server/utils/backupMetrics.ts` and the backup command completion paths. Apply plan.md cohort denominators and measurement windows; verify telemetry and audits exclude credentials and identifying labels.
- [ ] T047 Run focused Vitest and existing JSON import/export and ZIP compatibility suites, typecheck and lint per `specs/001-scheduled-backups/quickstart.md`. Execute its disposable-bucket, crash/replay, browser, 300-page recovery, entitlement and scale scenarios. Record measured median for sub-5-GB fixtures, bounded 40-GB behavior with raised cap and five-minute dispatch.
- [ ] T048 Validate rollout and rollback from `specs/001-scheduled-backups/plan.md`: exercise mixed-version workers with dispatch off, enable after upgrade, disable and drain while preserving records and signing material. Check freeze readiness and assign post-GA adoption, reliability and link-breakage measurements to the specified windows.

## Dependencies and execution order

Setup → Foundation → US1 → {US2, US3} → Polish. Complete T002 before the model group, then register the models and abilities. Within each story, write the listed tests first and confirm they expose the missing behavior. US2 uses US1's storage adapter, receipts and run API. Its checkpoint can use a prepared archive. US3 uses US1's schedule commands and successful-run membership and can be verified without restoring anything.

## Parallel execution examples

| Ready after | Concurrent tasks | Independent outputs |
| --- | --- | --- |
| T002 | T003–T011 | Separate Sequelize models |
| Foundation, US1 | T014, T015, T016 | RPC, scheduling and archive writer tests |
| US1, US2 | T030, T031, T032 | Restore RPC, reader and transactional apply tests |
| US1, US3 | T041, T042 | Delegation and collection timestamp tests |

## Implementation strategy

Deliver phases 1–3 as the off-site-copy MVP and verify the object directly with customer credentials. Add recovery next using the US2 checkpoint, then validate delegated maintenance and reader visibility with the US3 checkpoint. US2 and US3 can progress concurrently once US1 is ready. Enable production dispatch only after the validation and rollout checks pass.
