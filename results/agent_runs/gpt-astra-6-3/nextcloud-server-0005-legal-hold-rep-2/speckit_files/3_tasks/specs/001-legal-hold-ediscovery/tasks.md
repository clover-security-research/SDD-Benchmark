---
description: "Implementation tasks for Legal Hold and eDiscovery"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Legal Hold and eDiscovery

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [live checks](quickstart.md).

## Format and path conventions

Paths starting with lib/, src/, tests/, templates/ or appinfo/ are relative to apps/legal_hold/ unless prefixed with ./ for repository root. [P] marks independent work within a batch. Model citations use the prose field names, with child records named Membership, ChannelAttempt, TrashIdentity, Coverage, Selection and Attempt under their parent. Pair each logic change with behavior tests in the corresponding tests/Unit or src/ suite and each integration with tests in the affected component. Start with the failing scenarios below. Apply SPDX headers and translate UI strings throughout.

## Phase 1: Setup

- [ ] T001 Register legal_hold only in shippedApps in ./core/shipped.json and declare Nextcloud 36, PHP and ZIP requirements in appinfo/info.xml. Bootstrap DI in lib/AppInfo/Application.php.
- [ ] T002 [P] Wire Vue workspace and settings entries in ./vite.config.ts, src/main.ts, src/settings.ts and templates/main.php.
- [ ] T003 [P] Prepare synthetic roles, two cases, disabled accounts, injected time and independent byte manifests in tests/Fixtures/Scenario.php following quickstart.md.

## Phase 2: Foundational prerequisites

- [ ] T004 Cover stale claims, simultaneous mutations, rollback, duplicate forwarding and denied nested reads in tests/Integration/FoundationTest.php.
- [ ] T005 Create portable indexed lh_ tables and transactional mappers in lib/Migration/Version1000Date20261225000100.php and lib/Db/FoundationMapper.php following data-model.md — Case.name, Case.matter number, Case.description, Case.creator UID, Case.owner UID, Case.default type, Case.created, Case.closed, Case.state, Case.membership (Membership.case, Membership.local UID), Settings.default notified type, Settings.reviewed notice template, Settings.reminder days, Settings.export days, Settings.closed-case deletion delay, Settings.approved target profiles, Settings.telemetry opt-in.
- [ ] T006 Add independent admin and case histories and durable work claims in lib/Migration/Version1000Date20261225000200.php and lib/Db/WorkMapper.php per data-model.md — Journal.event ID, Journal.time, Journal.case ID, Journal.actor, Journal.initiating UID, Journal.action, Journal.subject, Journal.outcome, Journal.correlation ID, Outbox.event/work key, Outbox.expected generation, Outbox.due time, Outbox.lease expiry, Outbox.status.
- [ ] T007 [P] Implement scoped SQL lists and current role, state and child ownership checks shared across controllers, commands and workers in lib/Service/CaseAccess.php. Serialize lifecycle changes against claims.
- [ ] T008 [P] Implement transactional dual logging, automated attribution, access before streaming and completion/interruption records in lib/Service/Journal.php. Forward CriticalActionPerformedEvent via lib/BackgroundJob/AuditForwarder.php with recoverable leases.
- [ ] T009 Centralize session, CSRF, UTC, cursor, sanitized private downloads and contract error mapping in lib/Controller/BaseController.php. Require access checks before effects and journal every action and outcome across subsequent phases.

**Checkpoint** — Verify isolation and durable work recovery before starting any story.

## Phase 3: US1 · Assemble a confidential case team (P1, MVP)

Enable delegated creation and confidential collaboration (FR-001–006, 026). Independently create two managers' cases, transfer one and remove a guest. Replay lists, direct links and logs across roles and verify audit survives deletion.

### Tests

- [ ] T010 [P] [US1] Exercise settings, cases, log, lifecycle and CLI contracts including guest escalation denial, outside admin inspection, transfer and deletion timing in tests/Integration/CaseContractTest.php.
- [ ] T011 [P] [US1] Check workspace visibility, guest controls and revoked sessions in src/Workspace.spec.ts.

### Implementation

- [ ] T012 [US1] Register delegated creation without writable instance keys in lib/Settings/Delegation.php and appinfo/info.xml. Implement admin-only settings validation and usage routes in lib/Controller/SettingsController.php and appinfo/routes.php.
- [ ] T013 [US1] Implement defaults, creator ownership, local guest membership, atomic manager transfer and owner/admin-only lifecycle in lib/Service/CaseService.php. Close into read-only history, invalidate work and support explicit delayed deletion with transactional cleanup hooks preserving admin history.
- [ ] T014 [US1] Expose case CRUD, membership, ownership, close and immutable log routes in appinfo/routes.php and lib/Controller/CaseController.php. Implement audited operator-only legal-hold:cases in lib/Command/Cases.php with contract columns and exit codes.
- [ ] T015 [US1] Build admin configuration and authenticated case list, creation, team, handover, closure, deletion and log views in src/Settings.vue and src/Workspace.vue, including member access without delegation.

## Phase 4: US2 · Preserve evidence and manage notices (P1)

Protect home files from placement onward (FR-001, 006–013). Test five placements from existing sessions, both channels within 60 seconds, two reminder cycles, silent overlap, immediate DAV changes and trash purge. Recover every prior revision, then verify rehold safety and zero residual copies after eligible cleanup.

### Tests

- [ ] T016 [P] [US2] Test accounts, guest placement, commands, duplicate epochs, disabled users, channel failures, acknowledgement isolation, absence and generation changes in tests/Integration/HoldContractTest.php.
- [ ] T017 [P] [US2] Exercise concurrent owner and collaborator mutations, unheld streams, capture failures, pre-existing trash, expiry vetoes, overlap and cleanup races in tests/Integration/PreservationTest.php.
- [ ] T018 [P] [US2] Check multi-selection, notice state and zero silent indicators across Files, public, embedded and picker contexts in src/Holds.spec.ts.

### Implementation

- [ ] T019 [US2] Implement epoch mapping and channel records in lib/Migration/Version1000Date20261225000300.php and lib/Db/HoldMapper.php per data-model.md — Hold.case, Hold.UID, Hold.epoch ID, Hold.type, Hold.start, Hold.end, Hold.generation, Hold.active mapping, Notice.epoch, Notice.generation, Notice.rendered text, Notice.acknowledgement time, Notice.next due, Notice.channel attempts (ChannelAttempt.notice, ChannelAttempt.cycle, ChannelAttempt.channel, ChannelAttempt.attempt, ChannelAttempt.time, ChannelAttempt.outcome, ChannelAttempt.safe error).
- [ ] T020 [US2] Add revision links and trash mapping in lib/Migration/Version1000Date20261225000400.php and lib/Db/RevisionMapper.php per data-model.md — Revision.owner, Revision.original file ID, Revision.original path, Revision.source timestamps, Revision.capture time, Revision.reason, Revision.operation ID, Revision.outcome, Revision.size, Revision.SHA-256, Revision.private object key, Revision.trash identity (TrashIdentity.owner, TrashIdentity.trash entry ID, TrashIdentity.original ID, TrashIdentity.path), Revision.active epochs.
- [ ] T021 [US2] Implement reentrant distributed locks ordered by exact owner UID and primary hold reads in lib/Storage/OwnerLock.php. Serialize even unheld writes through close with placement, release, folder changes and cleanup.
- [ ] T022 [US2] Implement idempotent bulk placement, overrides, type transitions, notice outbox, release and case closure under lock in lib/Service/HoldService.php and lib/Service/CaseService.php. Keep placement inaccessible until protection is installed.
- [ ] T023 [US2] Stage immutable logical bytes in private IAppData, reread and verify before committing eligibility for all active epochs in lib/Storage/RevisionStore.php. Separate failed mutations, block on errors, alert privately and aggregate unique bytes for lib/Controller/SettingsController.php.
- [ ] T024 [US2] Register BeforeFileSystemSetupEvent outside trash interception in lib/AppInfo/Application.php and wrap every home in lib/Storage/HomeWrapper.php. Resolve actual owner, capture before put, writable open, truncate, unlink, tree removal, copy/rename replacement, cross-storage moves and chunk completion across sessions. Return generic failures.
- [ ] T025 [US2] Preserve identity through trash moves and guard delete/deleteAll including old entries in ./apps/files_trashbin/lib/Trashbin.php and lib/Listener/TrashPreservation.php using optional synchronous hooks.
- [ ] T026 [US2] Define optional synchronous owner/file/purpose veto in ./lib/public/Files/Events/PreservationPolicyEvent.php and register lib/Listener/PreservationPolicy.php. Defer on lookup failure under owner lock and preserve normal behavior without listeners.
- [ ] T027 [P] [US2] Consult policy immediately before automatic removal in expire, resizeTrash and deleteExpiredFiles in ./apps/files_trashbin/lib/Trashbin.php including queued work.
- [ ] T028 [P] [US2] Guard expire and expireOlderThanMaxForUser in ./apps/files_versions/lib/Storage.php including pending jobs and verify unheld controls.
- [ ] T029 [P] [US2] Reconcile orphan staging and retry nightly purge batches after locked overlap and rehold checks in lib/BackgroundJob/RevisionCleanup.php. Keep shared evidence independent of case deletion.
- [ ] T030 [US2] Implement immediate post-commit mail and notification with contract fields and authenticated action in lib/Notification/HoldNotifier.php. Retry channels separately and schedule reminders from dispatch or acknowledgement with locked generation checks in lib/BackgroundJob/Reminders.php.
- [ ] T031 [US2] Wire local UID, email and display-name lookup including disabled accounts, custodian operations, channel outcomes and custodian-only current acknowledgement in appinfo/routes.php, lib/Controller/HoldController.php and lib/Controller/NoticeController.php.
- [ ] T032 [P] [US2] Implement audited operator-only legal-hold:custodians and legal-hold:held-accounts with contract output and errors in lib/Command/Custodians.php and lib/Command/HeldAccounts.php.
- [ ] T033 [P] [US2] Build multi-account hold editor, template review, delivery status, release, acknowledgement and admin usage views in src/Holds.vue, src/Notice.vue and src/Settings.vue.
- [ ] T034 [P] [US2] Derive read-only Files filtering from live holds for admins and case-authorized managers in lib/Controller/FilesFilterController.php and src/files.ts. Register route and authenticated Files entry in appinfo/routes.php and ./vite.config.ts. Exclude public, embedded and picker views and prevent tag, activity or quota leakage.

## Phase 5: US3 · Find and review evidence (P2)

Collect and review by stable identity (FR-014–019). Independently seed 3,214 matches, interrupt and truncate sources, reconcile coverage, then change and delete a file. Verify tags and reference resolution after run deletion, reject foreign epochs and ignore same-path replacements.

### Tests

- [ ] T035 [P] [US3] Test provider, search, item, original and tag contracts with disabled accounts, unsupported filters, paging failures, reruns, revoked access and case isolation in tests/Integration/ReviewContractTest.php.
- [ ] T036 [P] [US3] Test grouped partial coverage, capability controls and snapshot versus live display in src/Review.spec.ts.

### Implementation

- [ ] T037 [US3] Implement indexed collection and review storage in lib/Migration/Version1000Date20261225000500.php and lib/Db/SearchMapper.php per data-model.md — Run.case, Run.initiator, Run.selected epochs, Run.providers, Run.filters, Run.requested fields, Run.start, Run.end, Run.status, Run.coverage (Coverage.run, Coverage.epoch, Coverage.provider, Coverage.cursor, Coverage.bound, Coverage.duration, Coverage.completeness, Coverage.reason), Result.run, Result.canonical reference, Result.epoch, Result.provider, Result.item ID, Result.immutable property snapshot, Tag.case, Tag.label, Tag.links (Tag.case, Tag.reference). Seed defaults for existing and new cases.
- [ ] T038 [US3] Define capabilities, stable bounded pages and native reads in lib/Provider/Provider.php and implement contract first/last-colon parsing, encoding and source validation in lib/Service/ItemReference.php.
- [ ] T039 [P] [US3] Implement owner-verified home ID lookup, name, inclusive UTC range and optional scoped complete index matching in lib/Provider/Files.php.
- [ ] T040 [P] [US3] Add principal-scoped keyset reads and ICS resolution in ./apps/dav/lib/CalDAV/CalDavBackend.php and lib/Provider/Calendars.php.
- [ ] T041 [P] [US3] Add principal-scoped keyset reads and VCF resolution in ./apps/dav/lib/CardDAV/CardDavBackend.php and lib/Provider/Contacts.php.
- [ ] T042 [US3] Implement leased sequential custodian processing in lib/BackgroundJob/Search.php. Recheck actor and epoch per page and item, checkpoint snapshots with cursor, flag gaps, caps, repeated cursors and source failures, continue unaffected work and cancel on closure.
- [ ] T043 [US3] Expose installed capabilities, all/selected scope validation, enqueue, grouped pages, fresh rerun and run-only deletion in lib/Controller/SearchController.php and appinfo/routes.php. Clean case data on eligible deletion.
- [ ] T044 [US3] Resolve current ownership and epoch independently of results in lib/Service/ItemResolver.php. Return preview, selectable and detail properties, sharing, versions and native streams or latest eligible verified pre-deletion copy with time. Fail privately for unrelated items.
- [ ] T045 [US3] Wire item and original routes plus case-local custom and seeded tag assignment/removal in lib/Controller/ItemController.php and appinfo/routes.php. Enforce inspection versus team rights and log views and downloads.
- [ ] T046 [US3] Build source-aware filter and field selection, coverage explanations, grouped snapshots, rerun/delete, deep links, live details, tags and original download in src/Review.vue and src/Workspace.vue.

## Phase 6: US4 · Produce and deliver evidence (P2)

Produce verifiable archives and track delivery (FR-020–025). Independently use a tagged fixture, verify 50,000 natives against CSV digests and journal, reject 50,001 lines, recover from outage and verify cancellation, terminal failure and expiry.

### Tests

- [ ] T047 [P] [US4] Cover all export inputs, malformed and foreign references, collisions, missing sources, disk exhaustion, closed history and expiry in tests/Integration/ExportContractTest.php.
- [ ] T048 [P] [US4] Exercise destination CRUD, authenticated probes, pinned requests, redirect restrictions, redaction, receipts, retries and cancellation with controlled fixtures in tests/Integration/DeliveryContractTest.php.
- [ ] T049 [P] [US4] Verify selection errors, incomplete output, write-only credentials and attempt history in src/Production.spec.ts.

### Implementation

- [ ] T050 [US4] Persist production and transfer state in lib/Migration/Version1000Date20261225000600.php and lib/Db/ProductionMapper.php per data-model.md — Export.case, Export.actor, Export.selection mode, Export.job status, Export.requested count, Export.written count, Export.object key, Export.completion, Export.expiry, Export.selection rows (Selection.export, Selection.reference, Selection.epoch, Selection.tags, Selection.archive path, Selection.size, Selection.digest, Selection.availability), Destination.case, Destination.name, Destination.type, Destination.endpoint, Destination.on-premises flag, Destination.target profile, Destination.encrypted credential bundle, Destination.revision, Delivery.export, Delivery.initiating actor, Delivery.destination revision, Delivery.state, Delivery.first failure, Delivery.next due, Delivery.attempts (Attempt.number, Attempt.time, Attempt.status, Attempt.sanitized excerpt).
- [ ] T051 [US4] Validate exactly one run plus optional tag, checked rows from one run or 1–50,000 lines before deduplication in lib/Service/Selection.php. Check every association before queueing and freeze distinct references, epochs and tags.
- [ ] T052 [US4] Implement safe custodian paths, stable collision suffixes, formula-safe quoted UTF-8 loadfile.csv with exact contract columns and ordered caselog.csv through assembly cutoff in lib/Service/ArchiveWriter.php.
- [ ] T053 [US4] Assemble resumable ZipArchive jobs in lib/BackgroundJob/Export.php. Reauthorize and resolve each native, stream and hash to restricted disk through ZIP close, verify manifest and directory before atomic IAppData publication. Report unavailable items as incomplete and discard failed or cancelled output.
- [ ] T054 [US4] Expose enqueue, status, counts, attempts and private download in appinfo/routes.php and lib/Controller/ExportController.php. Enforce completion-based expiry before access, allow eligible closed downloads and purge expired, deleted and abandoned objects in lib/BackgroundJob/ExportCleanup.php.
- [ ] T055 [US4] Implement case-scoped destination CRUD, encrypted write-only secrets, revision invalidation and credential destruction on removal or case deletion in lib/Service/Destinations.php.
- [ ] T056 [US4] Enforce approved address pins in ./lib/private/Http/Client/DnsPinMiddleware.php and lib/Delivery/TargetPolicy.php. Validate HTTPS profile, path, port, host, resolved peers and TLS per request. Require explicit internal approval plus on-premises selection. Disable automatic redirects and cookies, validate up to five hops and rebuild credentials only for approved recipients.
- [ ] T057 [US4] Centralize authenticated probe and upload interfaces, verified acceptance, safe connection errors and redacted allowlisted 4096-byte diagnostics in lib/Delivery/Transport.php. Suppress unknown bodies and signed URLs throughout logging.
- [ ] T058 [P] [US4] Implement username/password PROPFIND and PUT with deterministic remote keys in lib/Delivery/WebDav.php.
- [ ] T059 [P] [US4] Implement signed HEAD and PUT or multipart with approved region redirects in lib/Delivery/S3.php.
- [ ] T060 [P] [US4] Implement bearer-authenticated workspace profile probe, upload and completion receipt in lib/Delivery/Relativity.php.
- [ ] T061 [US4] Lease and reconcile uncertain transfers by operation ID before resend in lib/BackgroundJob/Delivery.php. Append attempts and retry after 5, 10, 20, 40 minutes then hourly until failure at 24 hours from first failure. Recheck actor, closure, revision, expiry and policy before effects and at stream boundaries, cancelling stale work without resubmission.
- [ ] T062 [US4] Expose destination management, authenticated test and delivery submission in lib/Controller/DestinationController.php and appinfo/routes.php. Build selection, status, expiry, download, platform editors and attempt views in src/Production.vue and src/Workspace.vue.

## Phase 7: Polish and cross-cutting concerns

- [ ] T063 Test opt-out and aggregate accuracy in tests/Integration/MetricsTest.php and implement FR-027 in lib/Listener/Metrics.php. Publish open cases, distinct held accounts and unique bytes plus trailing 30-day completed flow metrics for source medians, incomplete custodian fraction and deliveries by type without identifiers.
- [ ] T064 Reconcile FR-026 events against every HTTP, CLI and worker action in tests/Integration/JournalTest.php. Verify initiators, failed and interrupted effects, immutable history, secret exclusion and independent admin retention.
- [ ] T065 Verify registration of routes, commands, jobs, listeners and UI entries in lib/AppInfo/Application.php and appinfo/info.xml. Run ./build/autoloaderchecker.sh after PHP additions, SQLite and PostgreSQL suites, affected core and bundled app tests, Vitest and production build per quickstart.md.
- [ ] T066 Document rollout gates in specs/001-legal-hold-ediscovery/quickstart.md covering worker drain before placement, app disable prevention, approved wording, tested external retention veto under lock, staging platform profiles and disk capacity. Require compatible retention integration before coexistence.
- [ ] T067 Execute SC-001–005 in specs/001-legal-hold-ediscovery/quickstart.md on disposable live instances. Record synthetic counts, latency, peak memory and disk, duration, cross-session results and human verification before submission.
- [ ] T068 Record SC-006 outcomes in specs/001-legal-hold-ediscovery/quickstart.md for four independent partner teams. Require at least three to complete collection through delivery and explain custody clearly.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → final validation. US2 needs case authority, US3 needs epochs and evidence eligibility, US4 needs reviewed references and native resolution. Use seeded prerequisites for independent story checks. Complete tests first, then persistence, services and entry points. Register each component as introduced. Run each checkpoint before advancing.

### Parallel examples

- US1 runs T010 and T011 together.
- US2 runs T016–T018 together, then T027–T029 after T026 and T032–T034 after T031.
- US3 runs T035 and T036 together and T039–T041 after T038.
- US4 runs T047–T049 together and T058–T060 after T057.

## Implementation Strategy

Demonstrate US1 as the case-management MVP with empty usage and no active placements. Complete both P1 stories and deployment gates before live holds. Add review and production incrementally in focused reviews. Recheck guest operations after US2 and saved item and export links after US3 and US4. Run the full live sequence before rollout.
