# Tasks: Scheduled Backups

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [RPC](contracts/backups.md), [archive](contracts/archive.md) and [quickstart](quickstart.md).

Paths start at the repository root. [P] marks independent work within the indicated batch. Use strict TypeScript, documented named exports, localized accessible controls and collocated Vitest suites. Write the acceptance tests first and confirm they fail for the intended reason. Use isolated files for module mocks.

## Phase 1: Setup

- [X] T001 Prepare disposable services, mail sink, customer bucket and staging space per specs/001-scheduled-backups/quickstart.md and verify package.json engines with yarn install --immutable.
- [X] T002 [P] Define typed RPC inputs, safe responses, capabilities, run states and discriminated archive formats from both contracts in shared/types/backups.ts.
- [X] T003 [P] Add validated operator switches, enrollment, storage and identity bindings, archive limits and disk budgets to server/env.ts and .env.sample following research.md and contracts/archive.md.

## Phase 2: Foundational prerequisites

- [X] T004 Generate the backup schema via Yarn Sequelize CLI in server/migrations/ (name create-backups). Implement all eight data-model.md records, UUIDs, timestamps, tenant-qualified references, historical deletion rules, indexes and partial uniqueness including live folders and outstanding runs. Apply with yarn db:migrate and verify rollback on disposable data.
- [X] T005 [P] Implement encrypted key provisioning and preservation in server/models/BackupSettings.ts per data-model.md (BackupSettings.teamId, BackupSettings.enabled, BackupSettings.managersEnabled, BackupSettings.timeZone, BackupSettings.signingKey).
- [X] T006 [P] Build role, plan, deployment, UTC rollout, hourly and delegation checks in server/policies/backup.ts using authoritative Team.plan and collection update policy. Distinguish reenable, automatic work, coverage reads and manual import.
- [X] T007 Register settings in server/models/index.ts and mount server/routes/api/backups/index.ts in server/routes/api/index.ts with authentication, rate limits, strict validation, tenant checks, policy enforcement, safe errors and paginated envelopes. Apply these guards to every subsequent method.
- [X] T008 Add mutation event and metrics helpers in server/utils/BackupEvents.ts with actor, available IP, allowlisted changed fields and provider-only dimensions. Exclude credentials, raw provider bodies and identifiers from telemetry.

**Gate** Verify migrated tenant isolation and effective capabilities before exposing any controls.

## Phase 3: User Story 1 — Connect customer storage (P1, MVP)

**Goal** Configure customer storage independently of schedules.
**Independent test** Check an approved bucket, save and rename with blank secret, inspect masked readback as another manager and verify no test object remains.

### Tests

- [X] T009 [P] [US1] Cover settings and all destination RPCs in server/routes/api/backups/backups.test.ts including rollout boundaries, disable switches, roles, stale edits, secret drift, endpoint renewal and audit redaction.
- [X] T010 [P] [US1] Exercise explicit and bound identities, platform exclusion, DNS changes, virtual hosts, redirects and private HTTP policy in server/utils/BackupStorage.test.ts.
- [X] T011 [P] [US1] Exercise four ordered results, denied listing, preexisting key, uncertain write, timeout, bounded diagnostics and conditional cleanup against isolated S3 in server/commands/backupCheck.test.ts.

### Implementation

- [X] T012 [US1] Register server/models/BackupDestination.ts in server/models/index.ts and implement encrypted replacement and blank-edit semantics per data-model.md (BackupDestination.teamId, BackupDestination.creatorId, BackupDestination.name, BackupDestination.provider, BackupDestination.endpoint, BackupDestination.region, BackupDestination.bucket, BackupDestination.prefix, BackupDestination.pathStyle, BackupDestination.identityMode, BackupDestination.keyPair, BackupDestination.identityReference, BackupDestination.credentialVersion, BackupDestination.revision, BackupDestination.lastCheckAt, BackupDestination.stepResults).
- [X] T013 [P] [US1] Implement dedicated AWS SDK v3 clients in server/utils/BackupStorage.ts with canonical endpoint and bucket approval, scoped customer credentials, pinned socket addresses, TLS hostname checks and redirect denial per contracts/backups.md. Reauthorize every operation.
- [X] T014 [P] [US1] Define strict settings, proposed check and destination patch schemas in server/routes/api/backups/schema.ts and safe suffix-only credential and drift presentation in server/presenters/backupDestination.ts.
- [X] T015 [US1] Implement nonce-based conditional write, exact list, read comparison and guarded deletion in server/commands/backupCheck.ts with contract deadlines, skipped steps, bounded redaction, matching-revision persistence and failure metrics.
- [X] T016 [US1] Implement backups.settings/update and backupDestinations.list/info/create/update/delete/check in server/routes/api/backups/destinations.ts and register in server/routes/api/backups/index.ts. Enforce creator rights, renewed bindings, reference checks, revision conflicts and audit events.
- [X] T017 [US1] Register app/stores/BackupsStore.ts in app/stores/RootStore.ts with keyed observable capabilities, destination models in app/models/BackupDestination.ts, coalesced reads and mutation actions.
- [X] T018 [US1] Wire lazy Settings navigation in app/routes/settings.tsx and app/scenes/Settings/Backups/index.tsx. Add admin switches, zone and destination CRUD in app/scenes/Settings/Backups/Destinations.tsx with all provider presets, editable overrides, safe key replacement and announced check results.

## Phase 4: User Story 2 — Keep a current off-site copy (P1)

**Goal** Deliver unattended signed copies and evidence of each attempt.
**Independent test** Seed 30 owned copies, remove the creator and advance four selected collections to 02:00. Verify new pages, exact inventory, one eviction and history. Race Run now and trigger a third failure.

### Tests

- [X] T019 [P] [US2] Test schedule CRUD, run and history contracts, invalid scope, folder collisions, paused references, plan downgrade and concurrent routing edits in server/routes/api/backups/schedules.test.ts.
- [X] T020 [P] [US2] Freeze DST gaps, folds, missed ticks and pauses in server/queues/tasks/BackupSweepTask.test.ts. Race separate PostgreSQL transactions, simulate lost dispatch and stale leases and reload persisted outcomes.
- [X] T021 [P] [US2] Test dynamic private versus personal scope, stale selections, creator departure, attachment cancellation, v2 signing, compressed overflow, conditional upload and crash reconciliation in server/queues/tasks/BackupTask.test.ts.
- [X] T022 [P] [US2] Test oldest-owned retention, identity mismatch, cleanup retries, 91-day pruning, dual alerts, recipient changes and streak reset in server/commands/backupFinalize.test.ts.

### Implementation

- [X] T023 [P] [US2] Implement server/models/BackupSchedule.ts and server/models/BackupSelection.ts per data-model.md (BackupSchedule.teamId, BackupSchedule.creatorId, BackupSchedule.destinationId, BackupSchedule.name, BackupSchedule.slug, BackupSchedule.prefix, BackupSchedule.folder, BackupSchedule.scope, BackupSchedule.frequency, BackupSchedule.time, BackupSchedule.weekday, BackupSchedule.includeAttachments, BackupSchedule.retention, BackupSchedule.paused, BackupSchedule.revision, BackupSchedule.nextRunAt, BackupSchedule.failureCount, BackupSelection.teamId, BackupSelection.scheduleId, BackupSelection.collectionId).
- [X] T024 [P] [US2] Implement attempt transitions and durable ownership in server/models/BackupRun.ts and server/models/BackupArchive.ts per data-model.md (BackupRun.teamId, BackupRun.kind, BackupRun.scheduleId, BackupRun.occurrenceAt, BackupRun.origin, BackupRun.actorId, BackupRun.configRevisions, BackupRun.status, BackupRun.leaseToken, BackupRun.leaseExpiresAt, BackupRun.startedAt, BackupRun.finishedAt, BackupRun.archiveId, BackupRun.path, BackupRun.bytes, BackupRun.reason, BackupRun.cleanupResult, BackupRun.intendedKey, BackupRun.digest, BackupArchive.teamId, BackupArchive.scheduleId, BackupArchive.scheduleName, BackupArchive.destinationNamespace, BackupArchive.bucket, BackupArchive.folder, BackupArchive.key, BackupArchive.version, BackupArchive.ETag, BackupArchive.size, BackupArchive.signedTime, BackupArchive.collectionIds, BackupArchive.ownershipState, BackupArchive.cleanupStatus).
- [X] T025 [P] [US2] Implement monotonic included-collection evidence in server/models/BackupCoverage.ts per data-model.md (BackupCoverage.teamId, BackupCoverage.collectionId, BackupCoverage.lastSuccessAt).
- [X] T026 [P] [US2] Implement Intl local recurrence and missed-slot rules from research.md in server/utils/BackupTime.ts and safe canonical folder and UTC key generation in server/utils/BackupPath.ts.
- [X] T027 [US2] Register models in server/models/index.ts and implement transactional admin schedule changes in server/commands/backupSchedule.ts. Validate explicit all confirmation and selected IDs, lock destination before schedules, reject active rerouting, recompute folders and zone cursors, protect paused references and preserve archives on deletion. Integrate destination and settings edits in server/routes/api/backups/destinations.ts.
- [X] T028 [US2] Implement manual and automatic admission in server/commands/backupAdmit.ts and bounded due scans in server/queues/tasks/BackupSweepTask.ts. Recheck eligibility under lock, advance automatic cursors, record skips, coalesce duplicates, dispatch nonfatally after commit and reconcile stranded runs.
- [X] T029 [US2] Extract reusable serialization from server/queues/tasks/ExportJSONTask.ts into server/utils/BackupExport.ts preserving manual v1. Spool a consistent creator-independent snapshot, constrain trees and attachments to resolved scope, warn admins on stale IDs and fail empty scope.
- [X] T030 [US2] Build bounded yazl output in server/utils/BackupZip.ts and extend server/models/helpers/AttachmentHelper.ts for streamed digest accounting, cancellation and error forwarding. Apply contracts/archive.md inventory, exact signing, producer limits, disk reservations and cleanup.
- [X] T031 [US2] Implement server/queues/tasks/BackupTask.ts with atomic claim, lease renewal and fencing, eligibility and revision rechecks, persistent key and digest, create-only multipart completion, abort and exact signed-object reconciliation before retry.
- [X] T032 [US2] Commit guarded outcomes, ownership, coverage and streaks atomically in server/commands/backupFinalize.ts. Serialize conditional retention with folder edits in server/queues/tasks/BackupRetentionTask.ts and retry warnings separately from successful uploads.
- [X] T033 [P] [US2] Dispatch deduplicated in-app and email alerts after commit in server/queues/processors/BackupProcessor.ts and server/emails/templates/BackupFailedEmail.tsx. Recheck current admins and active creator at delivery.
- [X] T034 [P] [US2] Add terminal history pruning in server/queues/tasks/BackupPruneTask.ts and register tasks in server/queues/tasks/index.ts and stable five-minute repeat work in server/services/worker.ts without requiring cron.
- [X] T035 [US2] Mount validated backupSchedules CRUD/run and backupRuns.list/info in server/routes/api/backups/schedules.ts and server/routes/api/backups/index.ts. Present authorized newest-first history, safe failures, cleanup warnings and duplicate notices in server/presenters/backupRun.ts. Audit mutations and measure outcomes, duration and bytes.
- [X] T036 [US2] Add schedule and run actions in app/stores/BackupsStore.ts and integrate app/scenes/Settings/Backups/Schedules.tsx into app/scenes/Settings/Backups/index.tsx with scope confirmation, local cadence, attachments, retention, pause/resume, Run now, deletion and history.

## Phase 5: User Story 3 — Recover pages without breaking links (P1)

**Goal** Recover one trusted tree in place with reversible edits.
**Independent test** Recover 300 saved URLs across changed, trashed and missing pages. Undo an edit, inspect Y.js state and newer children, then repeat with altered bytes and confirm zero writes.

### Tests

- [X] T037 [P] [US3] Test archive list/upload/inspect, restore creation and requester/admin progress contracts in server/routes/api/backups/recovery.test.ts including shared prefixes, opaque handle expiry, deleted sources and revoked permissions.
- [X] T038 [P] [US3] Test exact inventory, incomplete signing, foreign keys, malformed trees, duplicate or unsafe entries and aggregate overflow in server/utils/BackupVerifier.test.ts.
- [X] T039 [P] [US3] Test SC-05 and SC-06 in server/queues/tasks/RestoreBackupTask.test.ts including moved pages, URL conflicts, concurrent editor initialization, decoded state, attachment authorization, rollback, partial results and retry after commit.

### Implementation

- [X] T040 [US3] Register server/models/RecoveryStage.ts in server/models/index.ts and extend server/models/BackupRun.ts per data-model.md (RecoveryStage.handle, RecoveryStage.teamId, RecoveryStage.actorId, RecoveryStage.locator, RecoveryStage.bytes, RecoveryStage.digest, RecoveryStage.expiresAt, RecoveryStage.consumingRunId, BackupRun.stageHandle, BackupRun.objectVersion, BackupRun.sourceId, BackupRun.targetId, BackupRun.mode, BackupRun.verification, BackupRun.totals, BackupRun.processedCounts, BackupRun.omissions, BackupRun.resultId).
- [X] T041 [P] [US3] Implement authorized newest-first ledger discovery and immutable private staging in server/commands/backupStage.ts. Match current prefix and exact version, stream within reserved capacity, bind handles to actor and bytes and expire abandoned stages via server/queues/tasks/BackupPruneTask.ts.
- [X] T042 [P] [US3] Implement full preflight in server/utils/BackupVerifier.ts using ZipHelper read limits on every entry, schema and boundary checks, constant-time signature validation and complete digest comparison per contracts/archive.md. Reject altered archives with contract wording before content writes.
- [X] T043 [US3] Implement source filtering and execution authorization in server/policies/backupRestore.ts. Enforce delegation, deleted-source admin access, original target default, current target and moved-source management and generic conflict errors.
- [X] T044 [US3] Prepare authorized selected-page attachment reuse, staged missing files, reference remapping, optional omissions and rollback cleanup in server/commands/backupRestoreFiles.ts.
- [X] T045 [US3] Implement server/commands/backupRestoreInPlace.ts with ordered collection and document locks including trash, permission and identifier rechecks, pre-change revisions, revival and UUID recreation, withTrailingNode and DocumentHelper.applyToState. Repair affected trees preserving unrelated order, references and pins.
- [X] T046 [US3] Register inspection and restore workers in server/queues/tasks/index.ts and implement server/queues/tasks/RestoreBackupTask.ts. Reverify identical bytes, fence retries, report selected progress, commit content and outcome together, publish contextual search and collaboration events after commit, measure duration and release stages on terminal outcomes.
- [X] T047 [US3] Mount backupArchives.list/upload/inspect and backupRestores.create in server/routes/api/backups/recovery.ts and server/routes/api/backups/index.ts. Stream authenticated ZIP bodies outside JSON parsing, audit requests, return pending handles and restrict progress and results in server/presenters/backupRun.ts.
- [X] T048 [US3] Connect app/hooks/useCollectionMenuAction.tsx to app/scenes/Settings/Backups/Restore.tsx and app/stores/BackupsStore.ts for browse/upload, verification polling, authorized source and target, in-place confirmation, counts, announced failures or omissions and linked summary.

## Phase 6: User Story 4 — Share schedule maintenance (P2)

**Goal** Delegate maintenance without revealing hidden selections or allowing redirection.
**Independent test** Have an overlapping manager add Precedents and change cadence. Verify Litigation remains protected, disable delegation and observe a guest’s live Overview during automatic success.

### Tests

- [X] T049 [P] [US4] Test overlapping roles, stale deltas, hidden counts, history, underlying destination edits and checks, attachment changes and delegation revocation in server/routes/api/backups/delegation.test.ts.
- [X] T050 [P] [US4] Test backups.coverage authorization, unscheduled state, first success, monotonic updates and guest-only read access in server/routes/api/backups/coverage.test.ts.

### Implementation

- [X] T051 [US4] Extend server/policies/backup.ts and server/commands/backupSchedule.ts for manager creation, shared controls, locked managed deltas and full old/new union checks. Protect routing through every affected destination including proposed checks in server/routes/api/backups/destinations.ts.
- [X] T052 [US4] Filter schedule selections, counts, history and allowed actions in server/routes/api/backups/schedules.ts and enforce field-level controls and delta submission in app/scenes/Settings/Backups/Schedules.tsx.
- [X] T053 [US4] Serve minimal coverage intersected with current scope in server/routes/api/backups/schedules.ts and publish collection-scoped invalidations after success or membership changes in server/queues/processors/BackupProcessor.ts.
- [X] T054 [US4] Handle live invalidation in app/stores/BackupsStore.ts and render relative age or “Never backed up” in app/scenes/Collection/components/Overview.tsx. Hide controls from guests and viewers.

## Phase 7: User Story 5 — Recover a separate copy (P2)

**Goal** Import one selected tree with fresh identities.
**Independent test** Upload manual v1 as a create-capable member without a destination or delegation. Verify new-only access, then import one signed source and compare IDs, counts and links.

### Tests

- [X] T055 [P] [US5] Test manual upload, legacy inspection label, new-only mode, revoked creation rights and stripped v2 rejection in server/routes/api/backups/recovery.test.ts.
- [X] T056 [P] [US5] Test selected-only signed import, fresh identifiers, remapped references, inaccessible files, partial counts and unchanged originals in server/queues/tasks/RestoreBackupTask.test.ts.

### Implementation

- [X] T057 [US5] Extend server/utils/BackupVerifier.ts and server/policies/backupRestore.ts for schema-valid unsigned legacy exports with both signing entries absent. Preserve signed-source checks and enforce creation permission at admission and execution in server/routes/api/backups/recovery.ts.
- [X] T058 [US5] Extract a selected-tree adapter from server/queues/tasks/JSONAPIImportTask.ts into server/commands/backupRestoreNew.ts. Allocate fresh collection, page and file identities, remap internal references and prevent inherited access. Integrate transactional results and omissions in server/queues/tasks/RestoreBackupTask.ts.
- [X] T059 [US5] Expose destination-free upload to eligible members in app/hooks/useCollectionMenuAction.tsx and add legacy origin, new-copy mode, selected counts and fresh result navigation in app/scenes/Settings/Backups/Restore.tsx.

## Phase 8: Polish and cross-cutting validation

- [X] T060 [P] Run focused Vitest suites and manual export, import and ZIP regressions from specs/001-scheduled-backups/quickstart.md, yarn tsc and scoped Oxlint and oxfmt checks. Resolve regressions.
- [X] T061 [P] Exercise keyboard, mobile, live collaboration, redaction and role scenarios 1–7 in specs/001-scheduled-backups/quickstart.md on isolated services. Record SC-05 and SC-06 evidence.
- [X] T062 Benchmark sub-5 GB and raised-cap 40 GB fixtures per specs/001-scheduled-backups/quickstart.md. Record success excluding pauses, median latency, memory, disk reclamation and SC-02 comparison.
- [X] T063 Document rollout and rollback in specs/001-scheduled-backups/quickstart.md covering authoritative billing, schema and readers before producers and UI, admission shutdown, worker drain, signing key recovery and preserved objects. Specify aggregate SC-01, SC-03 and SC-04 follow-up windows from plan.md.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US5. US4 branches from US2 and can proceed alongside US3 with coordinated edits to shared routes, stores and processors. Finish both branches before polish. Keep incomplete modes unavailable. Within each story run failing contract cases first, complete persistence and services before exposing handlers, then verify the independent scenario through the client.

## Parallel examples by story

| Story | Independent batches |
|---|---|
| US1 | T009–T011 together, then T013 and T014 after T012 |
| US2 | T019–T022 together, then T023–T026 together. Split T033 and T034 after T032. |
| US3 | T037–T039 together, then T041 and T042 after T040 |
| US4 | T049 and T050 together |
| US5 | T055 and T056 together |

## Implementation strategy

Stop after T018 for a storage-only MVP demonstration. Add US2 for unattended delivery and US3 for the complete P1 recovery exercise. Deliver delegation and fresh-copy recovery independently after their prerequisites. Run each checkpoint against disposable data and keep production enablement separate from implementation.
