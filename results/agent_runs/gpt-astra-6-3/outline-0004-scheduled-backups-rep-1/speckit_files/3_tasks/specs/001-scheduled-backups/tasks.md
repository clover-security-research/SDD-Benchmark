# Tasks: Scheduled Backups

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [RPC](contracts/backups.md), [ZIP](contracts/archive.md) and [quickstart.md](quickstart.md). Paths start at repository root. [P] marks independent work within the indicated wave. Field citations use the record and field wording in [data-model.md](data-model.md), including descriptive fields. Apply its common tenant, UUID, timestamp, foreign key and index rules to every model and migration.

## Phase 1 — Setup

- [ ] T001 Prepare isolated PostgreSQL, Redis, mail capture and disposable MinIO per specs/001-scheduled-backups/quickstart.md using .env.sample and yarn install. Verify Node engines and baseline JSON export tests.
- [ ] T002 [P] Define validated operator gates, beta IDs, endpoint and identity approvals, archive and staging budgets in server/env.ts and document safe defaults in .env.sample.
- [ ] T003 [P] Define discriminated RPC payloads, safe outcomes, capabilities and archive versions from both contracts in shared/types.ts.

## Phase 2 — Foundational prerequisites

- [ ] T004 Generate additive schema with yarn sequelize migration:create --name=scheduled-backups in server/migrations/ and register models in server/models/index.ts as implemented. Include all records below, composite references, partial uniqueness, query indexes and rollback ordering. Verify yarn db:migrate on populated data.
- [ ] T005 [P] Persist workspace preferences in server/models/Team.ts and shared/types.ts per data-model.md `Team preferences.enabled`, `Team preferences.delegation`, `Team preferences.backupTimeZone`.
- [ ] T006 [P] Implement encrypted destination persistence and version transitions in server/models/BackupDestination.ts per data-model.md `BackupDestination.creatorId`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.pathStyle`, `BackupDestination.credentialMode`, `BackupDestination.encrypted pair`, `BackupDestination.approved binding`, `BackupDestination.credentialVersion`, `BackupDestination.configVersion`, `BackupDestination.checkedAt`, `BackupDestination.checkedVersion`, `BackupDestination.safe step results`, `BackupDestination.id`, `BackupDestination.teamId`, `BackupDestination.createdAt`, `BackupDestination.updatedAt`.
- [ ] T007 [P] Implement schedule associations, soft deletion and selection tombstones in server/models/BackupSchedule.ts and server/models/BackupScheduleCollection.ts per data-model.md `BackupSchedule.creatorId`, `BackupSchedule.destinationId`, `BackupSchedule.name`, `BackupSchedule.scope`, `BackupSchedule.slug`, `BackupSchedule.folder`, `BackupSchedule.frequency`, `BackupSchedule.localTime`, `BackupSchedule.weekday`, `BackupSchedule.retention`, `BackupSchedule.includeAttachments`, `BackupSchedule.paused`, `BackupSchedule.nextRunAt`, `BackupSchedule.lastSlot`, `BackupSchedule.failureCount`, `BackupSchedule.configVersion`, `BackupSchedule.deletedAt`, `BackupSchedule.id`, `BackupSchedule.teamId`, `BackupSchedule.createdAt`, `BackupSchedule.updatedAt` and data-model.md `BackupScheduleCollection.scheduleId`, `BackupScheduleCollection.collectionId`, `BackupScheduleCollection.id`, `BackupScheduleCollection.teamId`, `BackupScheduleCollection.createdAt`, `BackupScheduleCollection.updatedAt`.
- [ ] T008 [P] Implement transactional namespace locking, alias resolution, overlap rejection and reservation lifetime in server/models/BackupFolder.ts per data-model.md `BackupFolder.canonical storage namespace`, `BackupFolder.bucket`, `BackupFolder.resolved folder`, `BackupFolder.scheduleId`, `BackupFolder.id`, `BackupFolder.teamId`, `BackupFolder.createdAt`, `BackupFolder.updatedAt`.
- [ ] T009 Implement effective availability and actor policies in server/policies/backup.ts and server/policies/index.ts per research.md and FR-001–003. Use deployed Team.plan, current collection rights and explicit re-enable access. Separate team execution from actor authorization.
- [ ] T010 Mount authenticated RPC in server/routes/api/index.ts and server/routes/api/backups/index.ts with context-derived tenancy, Zod validation, rate limits, safe errors and authorized pagination in server/routes/api/backups/schema.ts.

**Checkpoint** — Schema and policy boundaries support seeded cross-team and paused dependencies before enabling operations.

## Phase 3 — US1 Connect customer storage (P1, MVP)

**Goal and independent test** — Check and save an approved bucket, reopen as a manager and verify masked configuration, persisted results and no leftover probe.

### Tests

- [ ] T011 [P] [US1] Cover settings and destination RPC contracts in server/routes/api/backups/backups.test.ts including rollout boundaries, hourly tiers, vetoes, delegation, role changes, blank edits, proposal authorization, stale versions, redaction and paused references.
- [ ] T012 [P] [US1] Exercise approved identities, denied routing, collisions, step deadlines, read mismatch, list denial and guarded cleanup in server/storage/files/BackupStorage.test.ts.

### Implementation

- [ ] T013 [P] [US1] Implement all editable provider defaults and normalized relative paths in shared/utils/BackupDestinationHelper.ts per contracts/backups.md.
- [ ] T014 [P] [US1] Build isolated SDK client in server/storage/files/BackupStorage.ts per research.md. Enforce approved customer bindings, connection-time address checks including virtual hosts, separate HTTP/private approvals, no redirects, ambient fallback or deployment namespaces.
- [ ] T015 [US1] Implement ordered conditional probe and ownership-guarded cleanup in server/commands/backupDestinationCheck.ts with independent abort deadlines, skipped steps, safe diagnostics and version-bound results.
- [ ] T016 [US1] Implement credential retention, replacement, reauthorization, dependency and active-work guards, reservation updates and safe mutation events in server/commands/backupDestinationUpdate.ts. Apply edit policy to stored-secret proposals.
- [ ] T017 [US1] Expose backups.info/update and backupDestinations list/info/create/update/delete/check in server/routes/api/backups/backups.ts with masked drift indicators in server/presenters/backupDestination.ts. Preserve disabled configuration.
- [ ] T018 [US1] Register app/stores/BackupsStore.ts in app/stores/RootStore.ts for capabilities, destination CRUD and versioned checks. Keep secret inputs transient.
- [ ] T019 [US1] Wire lazy Settings navigation in app/routes/settings.tsx and app/routes/scenes.ts and build accessible switches, zone, provider forms, check details and dependency errors in app/scenes/Settings/Backups.tsx.

## Phase 4 — US2 Keep automatic off-site copies (P1)

**Goal and independent test** — With 30 owned successes and a departed creator, run four departments at 02:00. Confirm one timely start, new nested content and files, and replacement of only the oldest owned copy.

### Tests

- [ ] T020 [P] [US2] Cover schedule and run RPC validation, authority, workspace confirmation, hidden scope, overlap and deletion in server/routes/api/backups/schedules.test.ts.
- [ ] T021 [P] [US2] Cover both DST transitions, weekly boundaries, downtime, zone changes and reactivation in shared/utils/BackupScheduleHelper.test.ts.
- [ ] T022 [P] [US2] Verify ZIP contract, ordinary import, collisions, cancellation and size bounds in server/queues/tasks/ExportJSONTask.test.ts and server/queues/tasks/JSONAPIImportTask.test.ts.
- [ ] T023 [P] [US2] Race workers and manual starts, simulate pauses, creator loss, private/personal and deleted scopes, upload failure, restart and retention retry in server/queues/tasks/BackupTask.test.ts. Reload persisted outcomes.

### Implementation

- [ ] T024 [P] [US2] Implement key creation, retirement and team-scoped verification lookup in server/models/BackupSigningKey.ts per data-model.md `BackupSigningKey.keyId`, `BackupSigningKey.encrypted random key`, `BackupSigningKey.retiredAt`, `BackupSigningKey.id`, `BackupSigningKey.teamId`, `BackupSigningKey.createdAt`, `BackupSigningKey.updatedAt`.
- [ ] T025 [P] [US2] Implement durable claims, fenced leases, progress and terminal transitions in server/models/BackupRun.ts per data-model.md `BackupRun.kind`, `BackupRun.scheduleId`, `BackupRun.actorId`, `BackupRun.request IP`, `BackupRun.slot`, `BackupRun.configuration snapshot`, `BackupRun.status`, `BackupRun.startedAt`, `BackupRun.finishedAt`, `BackupRun.object path`, `BackupRun.bytes`, `BackupRun.verification`, `BackupRun.safe error`, `BackupRun.completed and total page/file counts`, `BackupRun.omissions`, `BackupRun.cleanup warnings`, `BackupRun.lease`, `BackupRun.attempt token`, `BackupRun.id`, `BackupRun.teamId`, `BackupRun.createdAt`, `BackupRun.updatedAt`.
- [ ] T026 [P] [US2] Implement independent inventory and monotonic coverage upserts in server/models/BackupArchive.ts and server/models/BackupCoverage.ts per data-model.md `BackupArchive.run UUID`, `BackupArchive.team`, `BackupArchive.schedule ID`, `BackupArchive.schedule name`, `BackupArchive.destination locator snapshot`, `BackupArchive.folder`, `BackupArchive.key`, `BackupArchive.version/ETag`, `BackupArchive.bytes`, `BackupArchive.createdAt`, `BackupArchive.manifest digest`, `BackupArchive.scope IDs`, `BackupArchive.deletion state`, `BackupArchive.id`, `BackupArchive.teamId`, `BackupArchive.createdAt`, `BackupArchive.updatedAt` and data-model.md `BackupCoverage.team`, `BackupCoverage.collection`, `BackupCoverage.lastSuccessAt`, `BackupCoverage.id`, `BackupCoverage.teamId`, `BackupCoverage.createdAt`, `BackupCoverage.updatedAt`.
- [ ] T027 [P] [US2] Calculate hourly, daily and weekly local slots with Intl in shared/utils/BackupScheduleHelper.ts per research.md. Coalesce downtime and handle gaps and repeats.
- [ ] T028 [US2] Implement validated creation, full-authority edits, folder reservations, pause, resume and deletion in server/commands/backupScheduleUpdate.ts. Recompute future slots on timing, zone and eligibility changes in server/routes/api/backups/backups.ts.
- [ ] T029 [US2] Lock and atomically claim due or manual work in server/commands/backupRunStart.ts. Record paused skips and overlap outcomes, preserve manual timing and enqueue by UUID non-fatally after commit.
- [ ] T030 [US2] Add unstaggered minute dispatch to server/queues/tasks/base/CronTask.ts, server/services/cron.ts and server/routes/api/cron/cron.ts plus server/routes/api/cron/schema.ts. Scan indexed batches with skip-locked claims and reconcile lost jobs and expired leases in server/queues/tasks/DispatchBackupsTask.ts.
- [ ] T031 [US2] Extract v1 serialization from server/queues/tasks/ExportJSONTask.ts into server/utils/BackupArchiveWriter.ts. Add bounded private ZIP64 v2 streaming, attachment deduplication via AttachmentHelper.addToArchive, cancellation, omissions, sorted hashes and exact-byte signing per contracts/archive.md. Accept v2 as ordinary untrusted import in server/queues/tasks/JSONAPIImportTask.ts.
- [ ] T032 [US2] Add bounded conditional multipart upload, abort, object confirmation, evidence-based restart reconciliation and guarded deletion in server/storage/files/BackupStorage.ts.
- [ ] T033 [US2] Execute as workspace in server/queues/tasks/BackupTask.ts. Recheck gates, snapshot the consistent live tree before network transfer, warn on missing IDs, fail empty selections, stream to stable UTC paths and fence retries. Register workers in server/queues/tasks/index.ts.
- [ ] T034 [US2] Finalize once in server/commands/backupRunFinish.ts with archive, coverage, streak, unique third-failure event and audit writes. Serialize oldest-first cleanup within owned folder after success, preserving uncertain objects and reporting excess paths for retry.
- [ ] T035 [US2] Implement backupSchedules list/info/create/update/delete/run and backupRuns list/info in server/routes/api/backups/schedules.ts and register in server/routes/api/backups/index.ts. Filter history and warnings in server/presenters/backupRun.ts.
- [ ] T036 [US2] Implement observable schedules and history in app/stores/BackupsStore.ts and integrate app/scenes/Settings/BackupSchedules.tsx into app/scenes/Settings/Backups.tsx with visible picker, workspace confirmation, recurrence preview, retention, attachment controls, run actions and overlap feedback.

## Phase 5 — US3 Recover pages without breaking links (P1)

**Goal and independent test** — Restore 300 deleted URLs, undo the restored survivor edit and retain a newer page. Invalid evidence or a restricted moved page must leave content and attachments unchanged.

### Tests

- [ ] T037 [P] [US3] Cover catalog, preview, confirmation and progress contracts including mixed permissions, opaque IDs, expired previews and replay in server/routes/api/backups/restores.test.ts.
- [ ] T038 [P] [US3] Reject altered, foreign, incomplete, duplicate, malformed and oversized archives including unselected payloads before writes in server/utils/BackupArchiveVerifier.test.ts and server/utils/ZipHelper.test.ts.
- [ ] T039 [P] [US3] Exercise the 300-page scenario, missing parents, conflicts, file reuse, revocation, retry and concurrent editor initialization in server/queues/tasks/BackupRestoreTask.test.ts. Reload trees, revisions and decoded collaborative state.

### Implementation

- [ ] T040 [US3] Implement immutable preview ownership, consumption and transactional retry mappings in server/models/BackupRecovery.ts per data-model.md `BackupRecovery.actor`, `BackupRecovery.private staged object handle`, `BackupRecovery.digest`, `BackupRecovery.source`, `BackupRecovery.expiry`, `BackupRecovery.selected collection and page IDs`, `BackupRecovery.mode`, `BackupRecovery.target`, `BackupRecovery.consumption run ID`, `BackupRecovery.source-to-result mappings`, `BackupRecovery.completed items`, `BackupRecovery.id`, `BackupRecovery.teamId`, `BackupRecovery.createdAt`, `BackupRecovery.updatedAt`.
- [ ] T041 [P] [US3] Implement authorized newest-first catalog, prefix filtering, locator checks and bounded private staging from owned uploads or catalog IDs in server/commands/backupRecoveryStage.ts.
- [ ] T042 [P] [US3] Implement complete signed ZIP verification per contracts/archive.md in server/utils/BackupArchiveVerifier.ts using server/utils/ZipHelper.ts with streaming limits, exact inventory, graph and identity validation.
- [ ] T043 [US3] Build asynchronous filtered preview and digest-bound confirmation in server/queues/tasks/BackupPreviewTask.ts and server/commands/backupRestoreStart.ts. Preflight all selected UUIDs and urlIds including deleted rows, source, current locations and target before writes. Reject conflicts generically.
- [ ] T044 [US3] Resolve authorized matching attachments, stage verified missing files under controlled keys, remap references and report omissions in server/commands/backupRestoreAttachments.ts.
- [ ] T045 [US3] Implement parent-first revival, recreation and undoable updates in server/commands/backupRestoreDocuments.ts per plan.md. Lock in order with scoped NO_KEY_UPDATE for non-key changes, merge trees preserving unselected descendants, normalize trailing nodes, apply locked Y.js state and publish generation, search and history updates after commit.
- [ ] T046 [US3] Run bounded fenced batches in server/queues/tasks/BackupRestoreTask.ts with renewed permission and conflict checks, atomic progress, retry deduplication, partial failure reporting, audit and staging cleanup. Register preview and restore in server/queues/tasks/index.ts.
- [ ] T047 [US3] Register backupArchives.list and backupRestores.preview/info/create in server/routes/api/backups/restores.ts and server/routes/api/backups/index.ts. Restrict backupRuns.info progress and final links to authorized initiators in server/routes/api/backups/schedules.ts.
- [ ] T048 [US3] Add collection menu entry in app/menus/CollectionMenu.tsx, polling in app/stores/BackupsStore.ts and catalog/upload, integrity warning, selection, original target default, progress, omissions and result link in app/scenes/Collection/RestoreBackup.tsx.

## Phase 6 — US4 Share maintenance and monitor coverage (P2)

**Goal and independent test** — Let a partial manager change Sunday timing and add a managed collection without revealing hidden scope. Revoke delegation and verify automatic runs continue. Three failures trigger one alert per channel and leave guest age unchanged.

### Tests

- [ ] T049 [P] [US4] Test shared RPC deltas, denied redirection, revocation, filtered history and reader-only age in server/routes/api/backups/sharing.test.ts.
- [ ] T050 [P] [US4] Test skips, fourth failure, reset, duplicate delivery, inactive recipients and direct unsubscribed sends in server/queues/processors/BackupProcessor.test.ts and server/emails/BackupFailedEmail.test.ts.

### Implementation

- [ ] T051 [P] [US4] Extend server/policies/backup.ts and server/commands/backupScheduleUpdate.ts with FR-010 shared actions, managed deltas preserving hidden IDs, nonempty scope and full old/new authority for sensitive edits. Filter server/routes/api/backups/schedules.ts before counts.
- [ ] T052 [P] [US4] Deliver unique in-app and email alerts to distinct active admins and creator in server/queues/processors/BackupProcessor.ts and server/emails/BackupFailedEmail.ts. Register processor and reload eligibility and subscriptions in beforeSend.
- [ ] T053 [US4] Expose covered reader age only in server/presenters/collection.ts, invalidate authorized collections on coverage or scope changes in server/commands/backupRunFinish.ts and server/commands/backupScheduleUpdate.ts after T051, and render relative age or never in app/models/Collection.ts and app/scenes/Collection/components/Overview.tsx.
- [ ] T054 [US4] Apply capabilities to shared controls and submit only visible managed changes in app/scenes/Settings/BackupSchedules.tsx and app/stores/BackupsStore.ts. Refresh on delegation changes.

## Phase 7 — US5 Recover a separate copy (P2)

**Goal and independent test** — Upload ordinary unsigned v1, confirm its origin label and verify fresh collection and page identities. Copy only one authorized collection from a mixed signed archive.

### Tests

- [ ] T055 [P] [US5] Cover new-mode RPC permissions, unsigned labeling, missing source, forbidden in-place and downgrade rejection in server/routes/api/backups/copies.test.ts.
- [ ] T056 [P] [US5] Verify fresh IDs, rewritten links, isolated files, selection filtering and retry stability in server/queues/tasks/JSONAPIImportTask.test.ts.

### Implementation

- [ ] T057 [P] [US5] Classify structurally valid ordinary uploads only as unverified in server/utils/BackupArchiveVerifier.ts and server/queues/tasks/BackupPreviewTask.ts. Require evidence for catalog, marked or v2 inputs.
- [ ] T058 [P] [US5] Extract selected-copy import from server/queues/tasks/JSONAPIImportTask.ts into server/commands/backupRestoreCopy.ts with fresh collection, page, urlId and file mappings, rewritten internal references and no live lookup by unsigned identity.
- [ ] T059 [US5] Authorize new mode for admins or members with creation rights in server/commands/backupRestoreStart.ts and server/routes/api/backups/restores.ts. Recheck signed source rights and creation access in server/queues/tasks/BackupRestoreTask.ts and integrate copy progress and retries.
- [ ] T060 [US5] Expose new mode and contract origin label before confirmation in app/scenes/Collection/RestoreBackup.tsx including member upload access through app/menus/CollectionMenu.tsx and separate collection link.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T061 [P] Implement daily terminal history and mapping expiry plus timed-out staging cleanup in server/queues/tasks/ExpireBackupsTask.ts and server/queues/tasks/index.ts. Verify retained inventory, keys and reservations survive in server/queues/tasks/ExpireBackupsTask.test.ts.
- [ ] T062 [P] Complete safe event coverage and provider-step failure, outcome, lag, size and duration metrics in server/utils/BackupTelemetry.ts, server/commands/backupDestinationCheck.ts, server/commands/backupScheduleUpdate.ts and server/commands/backupRunFinish.ts. Verify actor, IP and changed names without secrets or tenant metric labels.
- [ ] T063 Run focused suites, server build, yarn tsc, yarn lint and responsive keyboard/browser exercises in specs/001-scheduled-backups/quickstart.md. Check all six scenarios including restart, access isolation and attachment storage before and after rejection.
- [ ] T064 Benchmark sub-5 GB and raised-limit 40 GB fixtures per specs/001-scheduled-backups/quickstart.md. Tune server/env.ts concurrency for disk and memory, compare lag and success excluding skips against FR-011 and SC-002.
- [ ] T065 Record rollout and rollback checks in specs/001-scheduled-backups/quickstart.md covering schema and readers first, cloud plan resolution, key and SECRET_KEY recovery, conditional storage, minute delivery and operator veto. Document SC-001/003/004 measurement windows and opt-in reporting per plan.md.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US5. US2 → US4. Both P2 branches → Polish. US3 consumes US2 inventory and run fencing. US4 can use seeded successes without recovery. US5 shares US3 staging and progress without depending on delegation UI. Serialize changes to shared stores and worker registries.

Within each story, establish failing contract and scenario tests first, then implement persistence, commands, RPC and UI in listed order unless independent below. Run each story’s focused tests and independent exercise before moving on.

## Parallel examples

- Setup T002/T003 after T001. Foundation T005–T008 after T004.
- US1 T011/T012, then T013/T014.
- US2 T020–T023, then T024–T027.
- US3 T037–T039, then T041/T042 after T040.
- US4 T049/T050, then T051/T052. Start T053 once T051 lands.
- US5 T055/T056, then T057/T058.
- Polish T061/T062 before validation.

## Implementation strategy

Deliver US1 as the storage MVP with seeded dependency checks. Add US2 for automatic copies and US3 for the complete P1 recovery exercise. Split shared maintenance and copy recovery across independent teams after P1. Keep dispatch gated until expiry, telemetry and rollout checks pass.
