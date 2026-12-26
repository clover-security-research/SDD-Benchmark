# Tasks: Scheduled Backups

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [RPC](contracts/api.md), [archive](contracts/archive.md) and [quickstart.md](quickstart.md). Paths start at repository root. [P] allows concurrent work in the indicated batches. For descriptive model rows, field citations retain the table’s wording.

## Phase 1 — Setup

- [X] T001 Check Node and Yarn against package.json and prepare disposable PostgreSQL, Redis and separate MinIO fixtures following specs/001-scheduled-backups/quickstart.md.
- [X] T002 Generate the additive migration with Yarn Sequelize CLI under server/migrations/TIMESTAMP-scheduled-backups.js and use its generated timestamp throughout.

## Phase 2 — Foundational prerequisites

- [X] T003 Define strict shared DTOs, states, action abilities and versioned archive types in shared/types/backups.ts against both contracts.
- [X] T004 [P] Implement the tables, team foreign keys, UUIDs, UTC dates, cursor and due indexes, partial active/slot uniqueness, delivery uniqueness and independent lifetimes in server/migrations/TIMESTAMP-scheduled-backups.js following specs/001-scheduled-backups/data-model.md.
- [X] T005 [P] Configure self-host switch, beta assignments, endpoint and identity grants, staging quotas and configurable 20 GB cap in server/env.ts.
- [X] T006 Implement server/models/BackupSettings.ts and server/models/BackupSigningKey.ts with encrypted rotation and historical verification per [data-model.md](data-model.md) `Team settings.enabled`, `Team settings.delegation`, `Team settings.IANA timezone`, `Team settings.encrypted signing key`, `Team settings.key ID`.
- [X] T007 Implement server/models/BackupRun.ts with attribution snapshots, indexed lifecycle and safe projections per [data-model.md](data-model.md) `BackupRun.teamId`, `BackupRun.scheduleId`, `BackupRun.kind`, `BackupRun.trigger`, `BackupRun.actor`, `BackupRun.request IP`, `BackupRun.occurrenceAt`, `BackupRun.requested/start/end times`, `BackupRun.state`, `BackupRun.lease generation`, `BackupRun.expiry`, `BackupRun.immutable config revision`, `BackupRun.scope snapshot`, `BackupRun.progress totals`, `BackupRun.verification`, `BackupRun.object key`, `BackupRun.bytes`, `BackupRun.cleanup status`, `BackupRun.safe error`, `BackupRun.authorized result IDs`.
- [X] T008 Centralize current membership, admin, delegation and independent restore abilities in server/policies/backup.ts with UTC beta and GA boundaries, plan/hourly checks, platform precedence and minimal disabled status plus eligible re-enable.
- [X] T009 Register authenticated RPC plumbing in server/routes/api/backups/index.ts and server/routes/api/backups/schema.ts with strict Zod bodies, UUIDs, pagination, CSRF, rate limits, team scoping and uniform hidden/conflict errors.
- [X] T010 Implement run-ID dispatch after commit via scheduleOptional, pending replay, fenced renewable leases and serialized terminal writes in server/commands/backupRun.ts. Register shared models in server/models/index.ts and validate migration with yarn db:migrate.

## Phase 3 — User Story 1 — Keep an off-site copy (P1, MVP)

Goal: Produce independent customer-owned full copies. Check four collections at 02:00 after creator departure, inspect nested content externally and verify copy 31 evicts only the oldest of 30.

### Tests first

- [X] T011 [P] [US1] Cover settings, destination CRUD/check, schedule CRUD/run and run list/info contracts, rollout boundaries, disabled calls, stale revisions and secret masking in server/routes/api/backups/backups.test.ts.
- [X] T012 [P] [US1] Exercise approved identities, endpoint restrictions, redirects, sentinel conflicts, timeouts and safe cleanup in server/storage/BackupStorage.test.ts.
- [X] T013 [P] [US1] Race separate transactions for sweeps and manual starts, paused slots, missed ticks, restart, invalid selections and both New York DST transitions in server/queues/tasks/BackupSweepTask.test.ts.
- [X] T014 [P] [US1] Verify ordinary v1 reads, ordinary v2 output and scheduled v2 import in server/queues/tasks/ExportJSONTask.test.ts and server/queues/tasks/JSONAPIImportTask.test.ts.
- [ ] T015 [P] [US1] Check archive contract inventory, scope isolation, attachment omission, cancellation, cap, collisions, uncertain completion, stale workers and retention retry in server/queues/tasks/BackupTask.test.ts.

### Implementation

- [X] T016 [P] [US1] Implement server/models/BackupDestination.ts with encrypted credentials, edit invalidation and snapshot attribution per [data-model.md](data-model.md) `BackupDestination.teamId`, `BackupDestination.creatorId`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.endpoint`, `BackupDestination.region`, `BackupDestination.bucket`, `BackupDestination.prefix`, `BackupDestination.pathStyle`, `BackupDestination.mode`, `BackupDestination.encrypted key pair`, `BackupDestination.approved identity binding`, `BackupDestination.credential revision`, `BackupDestination.config revision`, `BackupDestination.checkedAt`, `BackupDestination.checkedRevision`, `BackupDestination.sanitized step results`.
- [X] T017 [P] [US1] Implement server/models/BackupSchedule.ts and server/models/BackupScheduleCollection.ts with deletion handling and repair per [data-model.md](data-model.md) `BackupSchedule.teamId`, `BackupSchedule.creatorId`, `BackupSchedule.destinationId`, `BackupSchedule.name`, `BackupSchedule.immutable initial slug`, `BackupSchedule.optional prefix`, `BackupSchedule.scope kind`, `BackupSchedule.includeAttachments`, `BackupSchedule.cadence`, `BackupSchedule.local time`, `BackupSchedule.weekday`, `BackupSchedule.keep`, `BackupSchedule.paused`, `BackupSchedule.invalidReason`, `BackupSchedule.nextRunAt`, `BackupSchedule.failureCount`, `BackupSchedule.revision` and per [data-model.md](data-model.md) `BackupScheduleCollection.scheduleId`, `BackupScheduleCollection.collectionId`.
- [X] T018 [P] [US1] Implement durable ownership evidence in server/models/BackupArchive.ts per [data-model.md](data-model.md) `BackupArchive.runId`, `BackupArchive.teamId`, `BackupArchive.schedule ID/name snapshot`, `BackupArchive.canonical storage namespace`, `BackupArchive.folder`, `BackupArchive.key`, `BackupArchive.version/ETag`, `BackupArchive.manifest digest`, `BackupArchive.source collection IDs`, `BackupArchive.bytes`, `BackupArchive.createdAt`, `BackupArchive.publication/cleanup state`.
- [X] T019 [P] [US1] Resolve local calendar slots using cached Intl in server/utils/backupTime.ts with gap advance, first fold and equal-instant coalescing.
- [X] T020 [P] [US1] Build isolated AWS SDK v3 customer client in server/storage/BackupStorage.ts using research.md identity sources, endpoint-bound grants, pinned approved DNS including bucket hosts, TLS checks, private/HTTP controls and no redirects, metadata, app storage or ambient credentials.
- [X] T021 [P] [US1] Extract v2 serializer in server/utils/backupExport.ts from server/queues/tasks/ExportJSONTask.ts and support both versions in server/queues/tasks/JSONAPIImportTask.ts. Keep scheduled markers out of ordinary exports.
- [X] T022 [US1] Register feature models in server/models/index.ts and implement deterministic namespace locks, canonical alias/path validation, historical folder reservations and active-use guards in server/commands/backupRouting.ts.
- [X] T023 [US1] Implement revisioned destination CRUD and saved/draft checks in server/commands/backupDestination.ts with pair retention/rebinding, reference guards, conditional sentinel creation, exact paged listing, byte comparison, safe cleanup and four redacted 20-second step results.
- [X] T024 [US1] Implement settings and schedule writes in server/commands/backupSchedule.ts with revision checks, explicit workspace confirmation, scope validation, cadence rules, pause, soft deletion and cursor recomputation on timing, zone or eligibility changes.
- [X] T025 [US1] Claim due and manual runs in server/commands/backupClaim.ts under schedule NO_KEY_UPDATE with immutable inputs, duplicate result, paused skips, ordered catch-up, latest-only overdue start and manual overlap suppression without moving manual cursors.
- [X] T026 [US1] Implement repeatable-read team snapshots in server/commands/backupSnapshot.ts independent of creator, resolving current nonpersonal scope, validating document-owned files and spooling hierarchy and versions before network I/O.
- [X] T027 [US1] Stream ZIPs in server/utils/backupArchive.ts with AttachmentHelper.addToArchive, cancellation, input errors, deduplication, compressed cap, sorted payload hashes and exact signed manifest per specs/001-scheduled-backups/contracts/archive.md.
- [X] T028 [US1] Implement server/queues/tasks/BackupTask.ts with execution gate, reserved UTC path, conditional single/multipart publication, abort, identity and size confirmation, signed reconciliation on retry and atomic catalog/run completion.
- [X] T029 [US1] Prune only confirmed excess copies in the same physical folder oldest first with identity conditions in server/commands/backupRetention.ts. Preserve replacements and retry cleanup warnings on next success from server/queues/tasks/BackupTask.ts.
- [X] T030 [US1] Implement indexed paginated due and lease recovery in server/queues/tasks/BackupSweepTask.ts including downgrade suspension and reactivation. Wire unstaggered five-minute startup/recurrence in server/queues/tasks/base/CronTask.ts, server/services/cron.ts and protected server/routes/api/cron/cron.ts and server/routes/api/cron/schema.ts.
- [X] T031 [US1] Expose settings, destinations, schedules and run history/detail RPCs in server/routes/api/backups/backups.ts and server/routes/api/backups/schema.ts with server/presenters/backup.ts masking keys, exposing opaque revisions and filtering actions and results.
- [X] T032 [US1] Build observable configuration and paginated run access in app/models/BackupSchedule.ts and app/stores/BackupsStore.ts with coalesced requests and register in app/stores/RootStore.ts.
- [X] T033 [US1] Wire lazy Settings → Backups in app/routes/settings.tsx and app/scenes/Settings/Backups.tsx with ability gating, admin switches, timezone and re-enable.
- [X] T034 [P] [US1] Build accessible destination forms in app/scenes/Settings/BackupDestination.tsx with all provider presets and overrides, credential edits, draft and persisted check steps and inert errors.
- [X] T035 [P] [US1] Build schedule controls in app/scenes/Settings/BackupSchedule.tsx for scope, timing, retention, files, folder, validity, repair, pause/resume, deletion, Run now, duplicate toast and basic history.
- [X] T036 [US1] Integrate both forms in app/scenes/Settings/Backups.tsx and execute specs/001-scheduled-backups/quickstart.md exercises 1–4 for admin paths.

## Phase 4 — User Story 2 — Recover deleted pages without breaking links (P1)

Goal: Recover safely from a pinned ZIP. Check a signed 300-page fixture for working links, undo, file reuse and unaffected additions. Reject tampering without writes and import ordinary exports with new IDs.

### Tests first

- [X] T037 [P] [US2] Cover archive list, multipart upload, preview, create and restricted progress RPCs including revocation and delegation-off uploads in server/routes/api/backups/restores.test.ts.
- [X] T038 [P] [US2] Exercise malformed entries, normalized duplicates, cumulative streaming limits, signing removal, altered inventory and payloads in server/utils/ZipHelper.test.ts and server/utils/backupVerify.test.ts.
- [ ] T039 [P] [US2] Verify both modes, zero database/file changes on rejection, ownership collisions, queued revocation, replay, collaborative initialization races and persisted 300-page merge in server/queues/tasks/BackupRestoreTask.test.ts.

### Implementation

- [X] T040 [US2] Implement server/models/BackupRestoreSelection.ts and register in server/models/index.ts with actor/team binding and expiry per [data-model.md](data-model.md) `Restore selection.runId`, `Restore selection.immutable staged source ID`, `Restore selection.digest`, `Restore selection.pinned object version`, `Restore selection.verification status`, `Restore selection.mode`, `Restore selection.unique source IDs`, `Restore selection.distinct target IDs`.
- [X] T041 [P] [US2] Implement newest-first paged bucket/catalog intersection with trusted provenance and independent source rights in server/commands/backupBrowse.ts.
- [X] T042 [P] [US2] Bound streamed and buffered reads in server/utils/ZipHelper.ts and enforce archive contract path, entry, aggregate, JSON, schema, identity, reference and tree checks in server/utils/backupVerify.ts.
- [X] T043 [US2] Pin immutable bucket versions or bounded private uploads in server/storage/BackupStage.ts. Release terminal stages and sweep abandoned uploads in server/queues/tasks/BackupSweepTask.ts.
- [X] T044 [US2] Complete server/utils/backupVerify.ts with whole-source checks before preview and execution, known provenance detection, workspace constant-time signature comparison, exact inventory and digest verification, contract rejection and unsigned warning.
- [X] T045 [US2] Implement server/commands/backupRestoreAccess.ts for explicit selections, original defaults, deterministic locks including deleted rows, independent unsigned evidence, URL and ID conflicts, current/original/target rights and submission, execution and precommit rechecks.
- [X] T046 [US2] Reuse import mapping in server/commands/backupRestoreNew.ts and server/queues/tasks/JSONAPIImportTask.ts for fresh collection, page and file IDs, normal defaults and reference remapping.
- [X] T047 [US2] Implement server/commands/backupRestoreFiles.ts for authorized reuse, missing binary preparation, reference replacement, omitted-file reporting and rollback cleanup.
- [X] T048 [US2] Implement server/commands/backupRestoreInPlace.ts with locked revival, verified recreation, original URLs, undo revisions, stable unmatched siblings, preserved relationships, withTrailingNode and DocumentHelper.applyToState.
- [X] T049 [US2] Execute both modes in server/queues/tasks/BackupRestoreTask.ts with fenced replay protection, live counts, atomic content and completion, contextual events and postcommit search and collaborator refresh.
- [X] T050 [US2] Wire archive and restore RPCs in server/routes/api/backups/restores.ts, server/routes/api/backups/index.ts and server/presenters/backup.ts with filtered preview, expiring handles and initiator/admin progress and permitted result links.
- [X] T051 [US2] Add polling and restore actions in app/stores/BackupsStore.ts and accessible browse/upload, warnings, selection, mode, targets, progress and summary in app/scenes/Settings/BackupRestore.tsx. Link from app/scenes/Settings/Backups.tsx and independently from app/routes/authenticated.tsx for eligible members.
- [ ] T052 [US2] Run specs/001-scheduled-backups/quickstart.md exercises 6–7 including connected editor, undo, all URLs and sampled relationships.

## Phase 5 — User Story 3 — Share schedule maintenance (P2)

Goal: Let Tom retime Litigation/Templates and add Precedents while Litigation stays hidden. Verify redirection and recovery fail and disabling delegation leaves scheduled execution intact.

### Tests first

- [X] T053 [P] [US3] Test mixed scope CRUD, history, deltas, saved credential checks, routing and access revocation in server/routes/api/backups/delegation.test.ts.
- [X] T054 [P] [US3] Test hidden choice preservation, disabled readable items and action visibility in app/scenes/Settings/BackupSchedule.test.tsx.

### Implementation

- [X] T055 [US3] Extend server/policies/backup.ts with current collection update rights, eligible creator checks, any-selection maintenance, all-affected sensitive changes and admin-only workspace control.
- [X] T056 [US3] Apply locked addIds/removeIds deltas in server/commands/backupSchedule.ts and guard all affected routes including proposed checks using saved credentials in server/commands/backupDestination.ts.
- [X] T057 [US3] Apply action checks across server/routes/api/backups/backups.ts and redact hidden scope, counts, links and history in server/presenters/backup.ts. Keep restore authorization independent.
- [X] T058 [US3] Expose delegated navigation and per-action controls in app/scenes/Settings/Backups.tsx and app/scenes/Settings/BackupDestination.tsx. Submit only authorized selection deltas in app/scenes/Settings/BackupSchedule.tsx and run the mixed schedule exercise in specs/001-scheduled-backups/quickstart.md.

## Phase 6 — User Story 4 — Detect missing coverage (P2)

Goal: After success, three failures and a fourth, verify one alert per active recipient and channel, unchanged guest freshness and independent history expiry.

### Tests first

- [X] T059 [P] [US4] Test history projections, 90-day boundaries and guest freshness across schedules in server/routes/api/backups/history.test.ts.
- [X] T060 [P] [US4] Test streak reset, skips, concurrent completion, duplicate recipients, retries and subscription changes in server/queues/processors/BackupFailureProcessor.test.ts and server/emails/BackupFailureEmail.test.ts.

### Implementation

- [X] T061 [US4] Implement server/models/BackupFreshness.ts per [data-model.md](data-model.md) `Collection freshness.team`, `Collection freshness.collection ID`, `Collection freshness.last successful completion time` and server/models/BackupDelivery.ts with durable recipient/channel uniqueness. Register both in server/models/index.ts.
- [X] T062 [US4] Serialize counters with terminal transitions in server/commands/backupRun.ts, enqueue durable third-failure deliveries and upsert maximum freshness only on confirmed success with authorized after-commit invalidation.
- [X] T063 [P] [US4] Deliver deduplicated active creator/admin in-app and email alerts through server/queues/processors/BackupFailureProcessor.ts, server/models/Notification.ts and server/emails/BackupFailureEmail.tsx with activity and beforeSend subscription rechecks.
- [X] T064 [P] [US4] Expose only optional nullable lastSuccessfulBackupAt for readable scheduled collections in server/presenters/collection.ts and app/models/Collection.ts. Refresh app/scenes/Collection/components/Overview.tsx after success and distinguish absent from never.
- [X] T065 [P] [US4] Purge expired terminal history independently of cleanup, catalog and freshness and replay pending deliveries in server/queues/tasks/BackupSweepTask.ts.
- [X] T066 [US4] Complete filtered backup and restore history in server/presenters/backup.ts and app/scenes/Settings/BackupHistory.tsx with origin, timing, path, bytes, verification, skips, safe failures, cleanup and result links. Mount in app/scenes/Settings/Backups.tsx and verify exercise 5 in specs/001-scheduled-backups/quickstart.md.

## Phase 7 — Polish & cross-cutting concerns

- [X] T067 [P] Emit contextual CRUD, pause/resume, execution and recovery audit events with actor, IP and allowlisted changed fields in server/commands/backupAudit.ts wired through server/commands/backupDestination.ts, server/commands/backupSchedule.ts and server/commands/backupRun.ts.
- [X] T068 [P] Instrument provider checks, durations, bytes, outcomes and consent-aware adoption in server/utils/backupMetrics.ts and server/queues/tasks/BackupTask.ts and server/queues/tasks/BackupRestoreTask.ts. Apply plan.md denominators and review windows for SC-01–04.
- [ ] T069 Run focused Vitest suites, yarn tsc, Oxlint, scoped oxfmt and build per specs/001-scheduled-backups/quickstart.md. Verify keyboard and mobile flows, sanitized logs and events, and SC-05/06 before rollout.
- [ ] T070 Benchmark partition drain, peak memory, sub-5 GB median, cap abort and raised >40 GB limit per specs/001-scheduled-backups/quickstart.md. Rehearse compatible readers before writes and dispatch-first shutdown with job drain and preserved keys, catalog and objects.

## Dependencies & execution order

Setup → foundation → US1 → {US2, US3, US4} → polish. US2 uses the archive and run infrastructure. US3 can test denial with policy fixtures and repeat end-to-end after US2. US4 can use seeded restore rows. Finish in listed priority order and serialize edits to shared presenters, stores, sweep and settings files. Within each story run the test batch first, then implement in order and rerun through the independent checkpoint.

## Parallel examples

- US1 pairs storage and clock work with separate model and serializer files after the test batch.
- US2 pairs archive discovery with bounded ZIP parsing after selection persistence.
- US3 pairs the delegation RPC suite with the schedule component suite.
- US4 pairs delivery, collection display and expiry work after terminal transitions.

## Implementation strategy

Validate the admin copy path through US1 as the MVP in isolation. Add verified recovery, then delegated controls and coverage monitoring. Use seeded fixtures for independent checks and repeat the combined quickstart before rollout. Keep tests collocated and isolate server files using module mocks or resets.

## Implementation verification

The focused run passed 72 tests in 15 files with PostgreSQL, Redis and MinIO. The production build, TypeScript check, scoped formatting and whitespace checks passed. Oxlint reported warnings and no errors.

- T015 covers signed inventory, scope, key rotation, tampering, cancellation, a reduced byte cap and retention against MinIO. Uncertain provider completion and cleanup retry still need fault injection.
- T039 and T052 cover 300 persisted URLs, stars, pins, undo and decoded Yjs state. Live editor synchronization, concurrent first initialization, sampled relationship checks and the complete rejection matrix remain unverified.
- T069 still requires interactive mobile and keyboard checks and the remaining acceptance cases.
- T070 requires representative workload measurements, full-size cap tests and a deployment drain rehearsal. The reduced cap test does not establish production throughput or memory use.
