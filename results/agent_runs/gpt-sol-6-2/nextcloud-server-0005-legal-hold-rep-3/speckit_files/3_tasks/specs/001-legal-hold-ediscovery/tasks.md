<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

---
description: "Implementation tasks for Legal Hold and eDiscovery"
---

# Tasks — Legal Hold and eDiscovery

**Inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [quickstart](quickstart.md).

Paths are relative to the repository root. New filenames below are proposed implementation targets. [P] marks tasks that can run alongside the other marked tasks in the same group once their prerequisites are complete. Write behavior and contract tests before implementing the corresponding logic and verify that they fail against the current code.

## Phase 1 — Setup

- [ ] T001 Scaffold the disabled-by-default bundled app and register its namespace and Vue/TypeScript entry point in `apps/files_legalhold/appinfo/info.xml`, `apps/files_legalhold/lib/AppInfo/Application.php`, `apps/files_legalhold/src/main.ts`, `core/shipped.json` and `vite.config.ts`. Use the existing PHP 8.3 and Vue 3 toolchain and add SPDX headers to new files.

## Phase 2 — Foundation

- [ ] T002 [P] Test role delegation, case isolation, revision invalidation, stream revocation and lifecycle authorization in `apps/files_legalhold/tests/Unit/Service/CasePolicyTest.php`.
- [ ] T003 [P] Test concurrent job claims, stale claims, interrupted artifact staging and reconciliation in `apps/files_legalhold/tests/Integration/PersistenceTest.php`.
- [ ] T004 Implement portable DBAL migrations and mappers in `apps/files_legalhold/lib/Migration/Version010000Date20261209000000.php` and `apps/files_legalhold/lib/Db/CaseMapper.php` for [data-model.md](data-model.md) fields `Case.public ID`, `Case.name`, `Case.matter number`, `Case.description`, `Case.owner account key`, `Case.default hold type`, `Case.status`, `Case.created timestamp`, `Case.closed timestamp`, `Case.deleted timestamp`, `Case.authorization revision`, `Membership.case/account key`, `Membership.assigned-by` and `Membership.assigned-at`. Use indexed foreign keys, opaque public IDs and UTC timestamps.
- [ ] T005 Implement local account incarnation and tombstone handling, delegated group authorization, lifecycle rules and revocable operation leases in `apps/files_legalhold/lib/Service/AccountIdentity.php` and `apps/files_legalhold/lib/Service/CasePolicy.php`. Check scope and authority before reads, mutations, enqueues, worker execution and streams.
- [ ] T006 [P] Implement durable expiring job claims and resumable execution primitives in `apps/files_legalhold/lib/Db/JobClaimMapper.php` and `apps/files_legalhold/lib/Service/JobClaimService.php`. Index due-time/state and reject stale claims at commit.
- [ ] T007 [P] Implement private staged native and ZIP storage, validated publication and orphan reconciliation in `apps/files_legalhold/lib/Service/ArtifactStore.php`.
- [ ] T008 Implement append-only case events, the typed admin audit bridge and transactional export-watermark support in `apps/files_legalhold/lib/Service/CaseEventService.php`, `apps/files_legalhold/lib/Db/CaseEventMapper.php`, `apps/files_legalhold/lib/Migration/Version010000Date20261209000100.php` and `apps/admin_audit/lib/AppInfo/Application.php`. Apply [data-model.md](data-model.md) to `Case event.case public ID`, `Case event.actor snapshot`, `Case event.action`, `Case event.UTC time`, `Case event.opaque subject`, `Case event.outcome` and `Case event.ordered sequence`. Wire event producers as each story ships.

## Phase 3 — US1 Open a case and preserve evidence (P1)

**Goal** Deliver scoped cases, immediate preservation and optional notices (FR-001–009, FR-020–021).

**Independent test** Use two overlapping cases, a disabled custodian, a notified hold, a silent hold and an unheld control. Race activation with a write, then overwrite, delete and empty trash. Compare preserved hashes, verify notices and role boundaries, and release holds separately to verify expiry and nightly purge.

### Tests

- [ ] T009 [P] [US1] Test case creation, transfer, membership, account lookup, hold operations and recipient-only idempotent acknowledgement against the OCS contract in `apps/files_legalhold/tests/Integration/CaseHoldContractTest.php`.
- [ ] T010 [P] [US1] Test multi-worker activation, overlapping releases, repo-wide mutation entry points, failure before mutation, UID reuse, account deletion and re-placement before purge in `tests/integration/features/legal-hold.feature`. Include recursive folders, DAV chunked publish, public/shared writes, writable streams and automatic trash/version expiry.
- [ ] T011 [P] [US1] Test notice generation, delivery failures, reminder cadence and transitions to and from silent holds in `apps/files_legalhold/tests/Unit/Service/NoticeServiceTest.php`.

### Implementation

- [ ] T012 [US1] Add preservation schema and indexed mappers in `apps/files_legalhold/lib/Migration/Version010000Date20261209000200.php`, `apps/files_legalhold/lib/Db/HoldMapper.php`, `apps/files_legalhold/lib/Db/PreservationStateMapper.php` and `apps/files_legalhold/lib/Db/EvidenceMapper.php`. Implement [data-model.md](data-model.md) fields `Hold.case`, `Hold.account key`, `Hold.UID snapshot`, `Hold.placement generation`, `Hold.effective date`, `Hold.released date`, `Hold.type`, `Hold.current notice generation`, `Hold.active slot`, `Account preservation state.account key`, `Account preservation state.current hold count`, `Account preservation state.epoch`, `Account preservation state.release/cleanup eligibility`, `Account preservation state.usage`, `Preserved evidence.account key`, `Preserved evidence.provider item ID`, `Preserved evidence.original path`, `Preserved evidence.original name`, `Preserved evidence.captured UTC dates`, `Preserved evidence.MIME`, `Preserved evidence.size`, `Preserved evidence.SHA-256`, `Preserved evidence.reason`, `Preserved evidence.ordered capture time`, `Preserved evidence.blob key` and `Preserved evidence.capture state`.
- [ ] T013 [US1] Implement the authoritative cross-worker account barrier, hold placement/update/release, overlap handling and nightly evidence cleanup in `apps/files_legalhold/lib/Service/AccountBarrier.php`, `apps/files_legalhold/lib/Service/HoldService.php` and `apps/files_legalhold/lib/BackgroundJob/EvidenceCleanupJob.php`. Acquire multiple account locks in stable order and recheck eligibility under the barrier before purge.
- [ ] T014 [US1] Register native capture above encryption via `apps/files_legalhold/lib/Listener/HomeStorageListener.php` and `apps/files_legalhold/lib/Storage/HeldHomeStorage.php`. Resolve storage owner independently of actor, capture before recursive removal, overwrite and inline writes, keep the barrier through stream close or staged publish, and fail before mutation if capture or locking fails. Preserve original identity and deletion-time evidence across trash moves.
- [ ] T015 [US1] Integrate owner-aware protection before purge, version removal, expiry, quota cleanup and account storage removal in `apps/files_trashbin/lib/Trashbin.php`, `apps/files_versions/lib/Storage.php` and `lib/private/User/User.php`. Keep automatic removal paused while held and allow ordinary user-initiated actions after safe capture.
- [ ] T016 [US1] Guard core app disable and uninstall while holds remain active in `lib/private/App/AppManager.php` and `lib/private/Installer.php`, including OCC paths.
- [ ] T017 [US1] Implement the notice outbox and recipient acknowledgement in `apps/files_legalhold/lib/Migration/Version010000Date20261209000300.php`, `apps/files_legalhold/lib/Db/NoticeMapper.php`, `apps/files_legalhold/lib/Service/NoticeService.php`, `apps/files_legalhold/lib/BackgroundJob/NoticeJob.php`, `apps/files_legalhold/lib/Notification/Notifier.php` and `apps/files_legalhold/lib/Controller/NoticeController.php`. Apply [data-model.md](data-model.md) to `Notice.hold`, `Notice.notice generation`, `Notice.channel`, `Notice.kind`, `Notice.idempotency key`, `Notice.attempt state`, `Notice.timestamps`, `Notice.safe failure reason`, `Notice.acknowledgement actor`, `Notice.acknowledgement time` and `Notice.reminder schedule`. Commit outbox entries with placement, initiate in-app and email in the placing request, retry failures and cancel pending sends for silent or released holds.
- [ ] T018 [US1] Implement case creation, scoped edits, membership, ownership transfer and atomic close/release in `apps/files_legalhold/lib/Service/CaseService.php` and `apps/files_legalhold/lib/Controller/CaseController.php`. Serve scoped local lookup and custodian status through `apps/files_legalhold/lib/Controller/HoldController.php`. Add OCS routes with paginated lists and generic inaccessible responses in `apps/files_legalhold/appinfo/routes.php`. Record case events and the administrative subset.
- [ ] T019 [US1] Build case, membership, custodian, preservation, notice and acknowledgement views in `apps/files_legalhold/src/views/CaseView.vue` and `apps/files_legalhold/src/views/AcknowledgeNotice.vue`. Expose hold status and failures only to authorized case users. Keep silent placements absent from Files, sharing and activity surfaces.
- [ ] T020 [US1] Implement admin delegation and configurable defaults for hold type, notice text, reminders and export retention in `apps/files_legalhold/lib/Settings/Admin.php` and `apps/files_legalhold/src/views/AdminSettings.vue`, with settings permission and validation coverage in `apps/files_legalhold/tests/Unit/Settings/AdminTest.php`.

## Phase 4 — US2 Search and review in place (P2)

**Goal** Deliver case-scoped discovery, stable jump-back and review (FR-010–014).

**Independent test** Seed matches across Files, Calendar and Contacts with one unavailable source and one truncated source. Check grouping and coverage, review and tag an item, delete the search and reopen its reference. Check another case and an out-of-scope reference for isolation.

### Tests

- [ ] T021 [P] [US2] Test sources, filters, grouped results, coverage, rerun and search deletion in `apps/files_legalhold/tests/Integration/SearchContractTest.php`.
- [ ] T022 [P] [US2] Test jump-back, preview, version/original streams, UID reuse, deleted-held fallback, tag isolation and generic out-of-scope rejection in `apps/files_legalhold/tests/Integration/ReviewContractTest.php`.

### Implementation

- [ ] T023 [US2] Implement indexed search, coverage, result and tag storage in `apps/files_legalhold/lib/Migration/Version010000Date20261209000400.php`, `apps/files_legalhold/lib/Db/SearchMapper.php` and `apps/files_legalhold/lib/Db/TagMapper.php`. Apply [data-model.md](data-model.md) fields `Search and coverage.case`, `Search and coverage.requesting actor`, `Search and coverage.selected custodian keys`, `Search and coverage.provider filters`, `Search and coverage.state`, `Search and coverage.timing`, `Search and coverage.custodian/provider`, `Search and coverage.cursor`, `Search and coverage.counts`, `Search and coverage.outcome`, `Search and coverage.reason`, `Result.search/reference`, `Result.custodian key`, `Result.provider`, `Result.source identity`, `Result.displayable property snapshot`, `Tag and assignment.normalized label` and `Tag and assignment.case/reference/tag`.
- [ ] T024 [US2] Implement installed source capability discovery, bounded enumeration, supported filters and unavailable/truncated outcomes through the account-scoped registry in `apps/files_legalhold/lib/Service/SourceRegistry.php`.
- [ ] T025 [US2] Implement durable one-custodian search slices, source cursors, scope rechecks, search snapshots and cancellation in `apps/files_legalhold/lib/BackgroundJob/SearchJob.php` and `apps/files_legalhold/lib/Service/SearchService.php`. Serve source, search, coverage, grouped results, rerun and delete contracts in `apps/files_legalhold/lib/Controller/SearchController.php` and `apps/files_legalhold/appinfo/routes.php`. Log search actions and outcomes.
- [ ] T026 [US2] Resolve canonical references with bounded splitting and durable incarnation bindings in `apps/files_legalhold/lib/Service/ReferenceResolver.php` and `apps/files_legalhold/lib/Db/ReferenceBindingMapper.php`. Resolve current authorized details and natives or latest deletion-time evidence independently of search rows.
- [ ] T027 [US2] Implement open-case tags and authorized item detail, sharing, version, thumbnail, preview and original endpoints in `apps/files_legalhold/lib/Service/TagService.php`, `apps/files_legalhold/lib/Controller/ItemController.php` and `apps/files_legalhold/appinfo/routes.php`. Log item opens, downloads and tag changes.
- [ ] T028 [US2] Build search filters, progress, grouped results, coverage gaps and review views in `apps/files_legalhold/src/views/SearchView.vue` and `apps/files_legalhold/src/views/ItemView.vue`. Cover filtering, partial results and tagging with Vitest in `apps/files_legalhold/src/views/SearchView.spec.ts` and `apps/files_legalhold/src/views/ItemView.spec.ts`.

## Phase 5 — US3 Export and deliver a production set (P3)

**Goal** Produce verifiable native ZIPs and deliver them to approved destinations (FR-015–019).

**Independent test** Use a seeded case and controlled destinations to build, verify, deliver and expire an export. Verify per-item outcomes, matching checksums, old-reference resolution and transient retry recovery.

### Tests

- [ ] T029 [P] [US3] Test export selection modes, 50,000-line input, duplicate outcomes, safe path collisions, loadfile integrity, log watermark, expiry and unauthorized downloads in `apps/files_legalhold/tests/Integration/ExportContractTest.php`.
- [ ] T030 [P] [US3] Test destination CRUD, write-only credentials, revision approval, guarded redirects and connection diagnostics in `apps/files_legalhold/tests/Integration/DestinationContractTest.php`.
- [ ] T031 [P] [US3] Test delivery enqueue, retry/deadline behavior, stream revocation, remote reconciliation and redacted attempt history with controlled connector fixtures in `apps/files_legalhold/tests/Integration/DeliveryContractTest.php`.

### Implementation

- [ ] T032 [US3] Add production migrations and mappers in `apps/files_legalhold/lib/Migration/Version010000Date20261209000500.php`, `apps/files_legalhold/lib/Db/ExportMapper.php`, `apps/files_legalhold/lib/Db/DestinationMapper.php` and `apps/files_legalhold/lib/Db/DeliveryMapper.php`. Apply [data-model.md](data-model.md) fields `Export and item.case`, `Export and item.actor`, `Export and item.frozen selection`, `Export and item.per-reference context`, `Export and item.outcome`, `Export and item.requested time`, `Export and item.completion time`, `Export and item.expiry`, `Export and item.ZIP artifact key`, `Export and item.checksum`, `Export and item.audit watermark`, `Export and item.duplicate-input counts`, `Export and item.lifecycle`, `Export and item.entry path`, `Destination and approval.case`, `Destination and approval.name`, `Destination and approval.type`, `Destination and approval.endpoint`, `Destination and approval.credential vault key`, `Destination and approval.on-premises flag`, `Destination and approval.revision`, `Destination and approval.approval`, `Destination and approval.admin`, `Destination and approval.time`, `Destination and approval.approved endpoint bounds`, `Delivery and attempt.export`, `Delivery and attempt.destination revision`, `Delivery and attempt.actor`, `Delivery and attempt.remote object/import key`, `Delivery and attempt.first attempt`, `Delivery and attempt.deadline`, `Delivery and attempt.next attempt`, `Delivery and attempt.terminal outcome`, `Delivery and attempt.time`, `Delivery and attempt.classification`, `Delivery and attempt.redacted diagnostic` and `Delivery and attempt.state`.
- [ ] T033 [P] [US3] Implement frozen selection, per-reference authorization and outcomes, bounded native streaming, safe collision handling, CSV formula protection, exact native hashes and atomic ZIP publication in `apps/files_legalhold/lib/Service/ExportService.php`, `apps/files_legalhold/lib/Service/PackageBuilder.php` and `apps/files_legalhold/lib/BackgroundJob/ExportJob.php`. Write both manifest CSVs, use the event watermark and record partial or failed outcomes. Enforce expiry and purge in `apps/files_legalhold/lib/BackgroundJob/ExportCleanupJob.php`.
- [ ] T034 [P] [US3] Implement typed endpoint and credential validation, revision-bound admin approval and write-only vault storage in `apps/files_legalhold/lib/Service/DestinationService.php`. Enforce the shared authorized transport for tests and transfers in `apps/files_legalhold/lib/Service/DestinationTransport.php`, checking redirect origin/path, DNS/IP pinning, TLS and current approval before sending credentials or bytes. Return bounded sanitized diagnostics.
- [ ] T035 [US3] Implement scoped WebDAV PUT, S3 signing and Relativity authenticated import with remote completion confirmation in `apps/files_legalhold/lib/Service/WebDavConnector.php`, `apps/files_legalhold/lib/Service/S3Connector.php` and `apps/files_legalhold/lib/Service/RelativityConnector.php`. Keep all connector HTTP traffic on the guarded transport and reconcile ambiguous completion using stable remote keys.
- [ ] T036 [US3] Implement delivery claims, attempt history, bounded backoff, terminal outcomes and lease checks before transfers and redirects in `apps/files_legalhold/lib/BackgroundJob/DeliveryJob.php` and `apps/files_legalhold/lib/Service/DeliveryService.php`. Stop active sends at completed revocation and respect case, actor, export retention, revision and approval changes.
- [ ] T037 [US3] Expose export, download, destination, approval/test and delivery contracts in `apps/files_legalhold/lib/Controller/ExportController.php`, `apps/files_legalhold/lib/Controller/DestinationController.php`, `apps/files_legalhold/lib/Controller/DeliveryController.php` and `apps/files_legalhold/appinfo/routes.php`. Record creation, download, destination actions and transfer outcomes in the required logs.
- [ ] T038 [US3] Build export selection, progress, item outcomes, retained downloads, destination settings and delivery status in `apps/files_legalhold/src/views/ExportView.vue` and `apps/files_legalhold/src/views/DestinationView.vue`. Cover partial package and retry states in `apps/files_legalhold/src/views/ExportView.spec.ts`.

## Phase 6 — US4 Close and audit a case (P3)

**Goal** Finish case closure, authorized history and operational accountability (FR-004, FR-020–022).

**Independent test** Close a seeded case with history, queued work and a ready export. Verify hold release, stale-job cancellation, authorized history and retained download, then inspect admin audit, usage, OCC and opted-in telemetry.

### Tests

- [ ] T039 [P] [US4] Test closure, ownership recovery, revocation, retained downloads, deletion and paginated history in `apps/files_legalhold/tests/Integration/ClosureActivityContractTest.php`.
- [ ] T040 [P] [US4] Test FR-021 event coverage and redaction, OCC listings, admin usage and anonymous opt-in reporting in `apps/files_legalhold/tests/Integration/AdminAccountabilityTest.php`.

### Implementation

- [ ] T041 [US4] Complete atomic closure across search, export and delivery work, deny collection and review writes, preserve authorized historical access, and implement closed-only deletion with restricted audit retention in `apps/files_legalhold/lib/Service/CaseService.php` and `apps/files_legalhold/lib/Controller/CaseController.php`. Verify worker cancellation and access checks remain effective on retries.
- [ ] T042 [US4] Expose ordered activity pagination and read-only closed-case history through `apps/files_legalhold/lib/Controller/ActivityController.php`, `apps/files_legalhold/appinfo/routes.php` and `apps/files_legalhold/src/views/ActivityView.vue`. Verify all FR-021 case and admin events against `apps/files_legalhold/lib/Service/CaseEventService.php`.
- [ ] T043 [P] [US4] Add per-account usage and the three OCC listings with JSON and human-readable output in `apps/files_legalhold/lib/Settings/Admin.php`, `apps/files_legalhold/src/views/AdminSettings.vue`, `apps/files_legalhold/lib/Command/Cases.php`, `apps/files_legalhold/lib/Command/Custodians.php` and `apps/files_legalhold/lib/Command/HeldAccounts.php`.
- [ ] T044 [P] [US4] Register aggregate-only opt-in telemetry in `apps/files_legalhold/lib/Service/TelemetryProvider.php`. Include open cases, held accounts, preserved bytes, median search duration per source, incomplete custodian proportion and deliveries per destination type.

## Phase 7 — Polish and cross-cutting validation

- [ ] T045 Run the SQLite and PostgreSQL test suites via `autotest.sh`, app Vitest suites and `build/autoloaderchecker.sh`. Verify fresh install defaults and multi-worker behavior.
- [ ] T046 Execute all live-instance checks in `specs/001-legal-hold-ediscovery/quickstart.md`. Record evidence for SC-001–006 including cross-entry-point preservation, 3,214 search matches, 50,000 pasted references, controlled connector compatibility, transfer authorization and role-based beta completion.

## Dependencies and execution order

```text
Setup -> Foundation -> US1 -> US2 -> US3 -> US4 -> Final validation
```

US1 includes the atomic hold-release primitive so overlap is testable before production exists. US2 uses US1 cases and evidence, and US3 uses the US2 resolver and tag/result selection. US4 completes closure across all workers and verifies the full history. Each story can use fixtures for previously delivered capabilities. Within each phase, run the tests first, then follow the checklist order, with the parallel groups below.

| Story | Parallel execution example |
|---|---|
| US1 | Run T009, T010 and T011 after foundation. |
| US2 | Run T021 and T022 once US1 is available. |
| US3 | Run T029–T031 together. After T032, develop the package builder (T033) alongside destination policy (T034). T035 follows T034. |
| US4 | Run T039 and T040 together. After closure and history integration, implement operator reporting (T043) alongside telemetry (T044). |

## Implementation strategy

1. Start with setup, foundation and US1. Validate synchronous preservation, silence, notices and overlapping release before expanding scope.
2. Add US2 discovery and review, then US3 production and delivery. Validate each independently using the phase criteria.
3. Complete US4 accountability and run the full quickstart on a live instance before rollout.

The plan recommends an upstream design discussion before implementation. Preservation, discovery and production/delivery provide review boundaries for the subsequent changes.
