<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->
---
description: Implementation tasks for Legal Hold and eDiscovery
---

# Tasks for Legal Hold and eDiscovery

**Inputs** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interface contracts](contracts/interfaces.md), and [live validation guide](quickstart.md).

Paths are repository-relative. New filenames are proposed implementation targets. The [P] marker identifies work that can run concurrently once its prerequisites are complete.

## Phase 1 — Setup

- [ ] T001 Capture the proposed app and Files integration boundaries for maintainer discussion using `specs/001-legal-hold-ediscovery/plan.md`, including wrapper ordering and the durable fail-closed marker.
- [ ] T002 Scaffold the PHP 8.3 app and authenticated Vue 3 workspace entry in `apps/ediscovery/appinfo/info.xml`, `apps/ediscovery/lib/AppInfo/Application.php`, and `apps/ediscovery/src/main.ts`. Register the app in `core/shipped.json` as bundled and disabled by default.

## Phase 2 — Foundational

- [ ] T003 [P] Add behavioral coverage for OCS authorization and lifecycle error mapping, transactional intent replay and immutable audit records in `apps/ediscovery/tests/Integration/FoundationTest.php`.
- [ ] T004 [P] Add behavioral coverage for admin-only settings and safe defaults in `apps/ediscovery/tests/Unit/AdminSettingsTest.php`.
- [ ] T005 Implement portable app-prefixed persistence for audit and durable intents in `apps/ediscovery/lib/Migration/Version1000Date20261209000000.php` and `apps/ediscovery/lib/Db/CaseLogMapper.php`. Apply the canonical `Case log and admin audit.case log ID`, `Case log and admin audit.actor type and ID`, `Case log and admin audit.action`, `Case log and admin audit.timestamp`, `Case log and admin audit.subject`, `Case log and admin audit.outcome` and `Case log and admin audit.event identifiers` definitions in `specs/001-legal-hold-ediscovery/data-model.md`. Keep administrator events independent of case deletion.
- [ ] T006 Build transactional outbox and case log services in `apps/ediscovery/lib/Service/OutboxService.php` and `apps/ediscovery/lib/Service/CaseLogService.php`, including replay-safe system actor attribution and integration with `apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php`.
- [ ] T007 Add shared OCS request/error handling and root workspace routes in `apps/ediscovery/appinfo/routes.php`, `apps/ediscovery/lib/Controller/ApiController.php` and `apps/ediscovery/src/App.vue`, including authenticated navigation and private binary-response headers.
- [ ] T008 Add admin-only configuration service, settings endpoint and settings panel for delegation, notified default, notice text, reminder intervals and export retention in `apps/ediscovery/lib/Service/AdminConfig.php`, `apps/ediscovery/lib/Controller/AdminController.php`, `apps/ediscovery/lib/Settings/Admin.php` and `apps/ediscovery/src/views/AdminSettings.vue`.

## Phase 3 — US1 Open and staff a confidential case (P1)

**Goal** — Delegate case creation and control case access through membership and ownership.

**Independent test** — Create a case, add a guest, compare visibility and direct access as owner, guest, unrelated manager and admin, then transfer ownership and replay links after removing the guest.

- [ ] T009 [P] [US1] Cover case and membership OCS operations, role denials, safe 404 responses and ownership transfer in `apps/ediscovery/tests/Integration/CaseContractTest.php`.
- [ ] T010 [P] [US1] Cover case isolation, membership revocation and transactional transfer in `apps/ediscovery/tests/Unit/CasePolicyTest.php`.
- [ ] T011 [US1] Add portable case and membership tables and repositories in `apps/ediscovery/lib/Migration/Version1000Date20261209000100.php`, `apps/ediscovery/lib/Db/CaseMapper.php` and `apps/ediscovery/lib/Db/MembershipMapper.php`. Apply `Case.ID`, `Case.name`, `Case.matter number`, `Case.description`, `Case.owner UID`, `Case.default hold type`, `Case.created and closed timestamps`, `Case.state`, `Membership.case ID`, `Membership.local UID` and `Membership.added by and at` from `specs/001-legal-hold-ediscovery/data-model.md`.
- [ ] T012 [US1] Centralize visible-case queries, child scoping, role and open-state gates, local guest membership, transfer and creation audit in `apps/ediscovery/lib/Service/CasePolicy.php` and `apps/ediscovery/lib/Service/CaseService.php`.
- [ ] T013 [US1] Wire case list/create/details/edit, membership, transfer and paginated case log under the OCS contract in `apps/ediscovery/lib/Controller/CaseController.php`, `apps/ediscovery/lib/Controller/CaseLogController.php` and `apps/ediscovery/appinfo/routes.php`.
- [ ] T014 [US1] Build the case list, details, member management, ownership transfer and immutable log views in `apps/ediscovery/src/views/Cases.vue` and `apps/ediscovery/src/views/CaseWorkspace.vue`. Reserve evidence and export link replay checks for US3 and US4 when those routes exist.

## Phase 4 — US2 Preserve a custodian's files and manage notices (P1)

**Goal** — Protect home Files bytes immediately and manage independent notified or silent holds.

**Independent test** — Keep a Files session open across placement, compare pre-mutation hashes after overwrite, shared delete and trash clearing, then verify notice cycles, overlap, expiry and nightly cleanup. Use explicit release to exercise overlap before US5 adds closure.

- [ ] T015 [P] [US2] Cover the custodian picker, custody operations and recipient-only acknowledgement OCS contract in `apps/ediscovery/tests/Integration/CustodyContractTest.php`.
- [ ] T016 [P] [US2] Test mutation coverage, byte consistency, concurrency and capture-failure rollback across active sessions, DAV streams and chunks, shares, encrypted and object-backed storage in `tests/lib/Files/Storage/LegalHoldTest.php`. Cover expiry, explicit trash deletion and resizing in `apps/files_trashbin/tests/LegalHoldExpiryTest.php` and `apps/files_versions/tests/LegalHoldExpiryTest.php`.
- [ ] T017 [P] [US2] Test initial mail and notification intents, recipient acknowledgement, reminder clocks, mode changes, overlap, new hold before cleanup and silent confidentiality in `apps/ediscovery/tests/Integration/HoldLifecycleTest.php`.
- [ ] T018 [US2] Add custody, notice, held-account and copy persistence in `apps/ediscovery/lib/Migration/Version1000Date20261209000200.php` and `apps/ediscovery/lib/Db/HoldMapper.php`. Apply `Custody.case ID`, `Custody.UID`, `Custody.generation`, `Custody.hold type`, `Custody.notice text`, `Custody.placed/released timestamps`, `Notice cycle.custody generation`, `Notice cycle.cycle ID`, `Notice cycle.recipient UID`, `Notice cycle.notification/email outcomes`, `Notice cycle.acknowledgement time`, `Notice cycle.next reminder due`, `Held account.owner UID`, `Held account.coordination generation`, `Held account.cleanup eligibility`, `Preserved copy.owner UID`, `Preserved copy.storage and file identity`, `Preserved copy.original path`, `Preserved copy.capture time and reason`, `Preserved copy.checksum`, `Preserved copy.size`, `Preserved copy.blob key` and `Preserved copy.mutation state` from `specs/001-legal-hold-ediscovery/data-model.md`.
- [ ] T019 [US2] Implement the distributed owner-home barrier and durable hold marker in `lib/private/Files/Storage/LegalHoldCoordinator.php` and `apps/ediscovery/lib/Service/HoldService.php`. Serialize placement, release, mutation, expiry and cleanup, and prevent app disable with active holds in `lib/private/App/AppManager.php`.
- [ ] T020 [US2] Stream logical pre-images under file locks to private app data and reconcile staged, confirmed and failed mutations in `apps/ediscovery/lib/Service/PreservationService.php`. Resolve deleted evidence only from committed deletion captures. Keep preservation effective when the app service becomes unavailable.
- [ ] T021 [US2] Install an owner-home mutation wrapper for held and initially unheld mounts in `lib/private/Files/Storage/StorageFactory.php` and `lib/private/Files/Storage/Wrapper/LegalHold.php`. Cover streams through close, chunk finalization in `apps/dav/lib/Upload/ChunkingPlugin.php`, replacement moves and copies, subtree deletes and share-origin changes. Fail covered destructive commits when capture fails.
- [ ] T022 [P] [US2] Gate automatic trash expiry and resizing in `apps/files_trashbin/lib/Trashbin.php` and version expiry in `apps/files_versions/lib/Storage.php` under the owner barrier. Keep explicit trash actions usable and isolated from preserved bytes.
- [ ] T023 [P] [US2] Enforce the invisible restricted tag and internal retention guard in `apps/ediscovery/lib/Service/RetentionTagService.php` and `lib/private/SystemTag/SystemTagObjectMapper.php`. Recheck effective hold under the barrier in `apps/ediscovery/lib/BackgroundJob/PreservedCopyCleanupJob.php` and remove protection on final release and copies at nightly cleanup.
- [ ] T024 [P] [US2] Implement cycle-aware notice and reminder jobs with placement-triggered durable dispatch, separate channel outcomes, stale job invalidation and audit in `apps/ediscovery/lib/Notification/Notifier.php`, `apps/ediscovery/lib/Service/NoticeService.php` and `apps/ediscovery/lib/BackgroundJob/NoticeJob.php`.
- [ ] T025 [US2] Wire custodian selection by name, email or UID including disabled accounts, placement, type changes, release and acknowledgement in `apps/ediscovery/lib/Controller/CustodyController.php`, `apps/ediscovery/lib/Controller/NoticeController.php`, `apps/ediscovery/appinfo/routes.php` and `apps/ediscovery/src/views/Custodians.vue`. Surface status to case readers and record custody, hold and notice events.
- [ ] T026 [US2] Add per-account usage and read-only operator commands in `apps/ediscovery/lib/Controller/AdminController.php`, `apps/ediscovery/src/views/AdminSettings.vue`, `apps/ediscovery/lib/Command/Cases.php`, `apps/ediscovery/lib/Command/Custodians.php` and `apps/ediscovery/lib/Command/HeldAccounts.php`.

## Phase 5 — US3 Search and review evidence (P2)

**Goal** — Discover, search and inspect evidence by case and custodian using stable references.

**Independent test** — Seed Files, Calendars and Contacts plus a degraded source. Verify grouped coverage, reopen changed and deleted Files references after deleting results, and check review-tag isolation.

- [ ] T027 [P] [US3] Cover source discovery, searches and evidence OCS contract, including removed-member links, malformed and unrelated references, and safe unavailable results in `apps/ediscovery/tests/Integration/EvidenceContractTest.php`.
- [ ] T028 [P] [US3] Exercise provider capability discovery, 3,214 matches, partial coverage, page replay, current and preserved resolution and tag isolation in `apps/ediscovery/tests/Integration/SearchReviewTest.php`.
- [ ] T029 [US3] Persist search inputs, checkpoints, coverage, rows and review tags in `apps/ediscovery/lib/Migration/Version1000Date20261209000300.php`, `apps/ediscovery/lib/Db/SearchMapper.php` and `apps/ediscovery/lib/Db/ReviewTagMapper.php`. Apply `Search run, coverage and row.case`, `Search run, coverage and row.requester`, `Search run, coverage and row.selected custodians and filters`, `Search run, coverage and row.provider checkpoint`, `Search run, coverage and row.status`, `Search run, coverage and row.coverage`, `Search run, coverage and row.rows`, `Review tag and assignment.case tag ID and label`, `Review tag and assignment.case ID`, `Review tag and assignment.normalized reference` and `Review tag and assignment.actor and timestamp` from `specs/001-legal-hold-ediscovery/data-model.md`.
- [ ] T030 [P] [US3] Implement owner-scoped Files discovery, preserved-copy results and optional scoped full-text properties using the account-scoped Search registry in `apps/ediscovery/lib/Service/Source/FilesSource.php`.
- [ ] T031 [P] [US3] Adapt installed Calendar and Contacts account-scoped providers in `apps/ediscovery/lib/Service/Source/CalendarSource.php` and `apps/ediscovery/lib/Service/Source/ContactsSource.php`, including safe unavailable or truncated outcomes.
- [ ] T032 [US3] Process one active custodian at a time with resumable paging, fresh authorization, grouped results, deduplicated rows and auditable rerun/delete in `apps/ediscovery/lib/BackgroundJob/SearchJob.php` and `apps/ediscovery/lib/Service/SearchService.php`.
- [ ] T033 [US3] Implement canonical percent-encoded reference parsing and fresh case, custody and provider association checks in `apps/ediscovery/lib/Service/EvidenceResolver.php`. Resolve live properties, previews, originals and available versions or preserved deletion bytes without a result row. Implement case-local review tags and audit in `apps/ediscovery/lib/Service/ReviewTagService.php`.
- [ ] T034 [US3] Wire scoped source discovery, search progress, rows, review, preview and native download endpoints and UI in `apps/ediscovery/appinfo/routes.php`, `apps/ediscovery/lib/Controller/SearchController.php`, `apps/ediscovery/lib/Controller/EvidenceController.php`, `apps/ediscovery/src/views/Search.vue` and `apps/ediscovery/src/views/Evidence.vue`. Keep Legal hold tag filtering restricted to authorized evidence.

## Phase 6 — US4 Export and deliver a production set (P3)

**Goal** — Produce complete, verifiable ZIPs and deliver them to authorized destinations.

**Independent test** — Export tagged results, selected rows and a pasted reference list. Match every checksum against extracted bytes, then test delivery through each approved adapter with transient failure, redirect and revocation fixtures.

- [ ] T035 [P] [US4] Cover export selection, readiness, expiry, removed-member link replay, failures, 50,000 references, path collisions and archive integrity in `apps/ediscovery/tests/Integration/ExportContractTest.php`.
- [ ] T036 [P] [US4] Cover destination OCS contract, credential redaction, endpoint approval, refusal of redirects, revision and permission revocation, response bounds and retry deadlines in `apps/ediscovery/tests/Integration/DeliveryContractTest.php`.
- [ ] T037 [US4] Add export, destination and delivery persistence in `apps/ediscovery/lib/Migration/Version1000Date20261209000400.php`, `apps/ediscovery/lib/Db/ExportMapper.php` and `apps/ediscovery/lib/Db/DeliveryMapper.php`. Apply `Export.case and requester`, `Export.selection snapshot`, `Export.audit watermark`, `Export.status`, `Export.diagnostics`, `Export.blob key`, `Export.ready and expiry timestamps`, `Destination and approval.case`, `Destination and approval.name`, `Destination and approval.type`, `Destination and approval.normalized endpoint and service scopes`, `Destination and approval.on-premises flag`, `Destination and approval.encrypted credentials`, `Destination and approval.revision`, `Destination and approval.approval`, `Delivery and attempt.case`, `Delivery and attempt.export`, `Delivery and attempt.destination revision`, `Delivery and attempt.requester`, `Delivery and attempt.state`, `Delivery and attempt.first attempt`, `Delivery and attempt.next due`, `Delivery and attempt.attempt number` and `Delivery and attempt.safe status and response` from `specs/001-legal-hold-ediscovery/data-model.md`.
- [ ] T038 [P] [US4] Implement immutable selection, streaming collection via the evidence resolver, and atomic ZIP publication in `apps/ediscovery/lib/Service/ExportService.php` and `apps/ediscovery/lib/BackgroundJob/ExportJob.php`. Write collision-safe natives, spreadsheet-safe load-file CSV with exact-byte SHA-256, and case log through export creation. Report unavailable selections without publishing a partial ZIP.
- [ ] T039 [P] [US4] Implement destination revisions, write-only encrypted credentials and admin approval/revocation in `apps/ediscovery/lib/Service/DestinationService.php`. Use one endpoint policy for test, authentication and upload in `apps/ediscovery/lib/Service/DeliveryTransport.php`, checking exact HTTPS scope, resolved addresses and actual connections, refusing redirects, and returning sanitized plain text or safe diagnostics.
- [ ] T040 [US4] After T039, implement WebDAV, policy-controlled S3 and authenticated Relativity adapters in `apps/ediscovery/lib/Service/Delivery/WebDavAdapter.php`, `apps/ediscovery/lib/Service/Delivery/S3Adapter.php` and `apps/ediscovery/lib/Service/Delivery/RelativityAdapter.php`. Exercise authenticated test and upload for each adapter.
- [ ] T041 [US4] Implement delivery queue and attempt tracking in `apps/ediscovery/lib/BackgroundJob/DeliveryJob.php` and `apps/ediscovery/lib/Service/DeliveryService.php`. Recheck actor, case, revision, scope and lifetime before network actions. Bound transient backoff to 24 hours, reconcile interrupted attempts, and record safe outcomes and audit.
- [ ] T042 [US4] Wire export status, private unexpired downloads and expiry cleanup in `apps/ediscovery/lib/Controller/ExportController.php`, `apps/ediscovery/lib/BackgroundJob/ExportExpiryJob.php` and `apps/ediscovery/src/views/Exports.vue`. Log exports and downloads.
- [ ] T043 [US4] Wire destination, connection test, delivery and approval workflows in `apps/ediscovery/appinfo/routes.php`, `apps/ediscovery/lib/Controller/DeliveryController.php`, `apps/ediscovery/lib/Controller/AdminController.php`, `apps/ediscovery/src/views/Destinations.vue` and `apps/ediscovery/src/views/AdminSettings.vue`. Show attempts, status and latest safe response without credential readback.

## Phase 7 — US5 Close the case and retain its history (P3)

**Goal** — Release case holds, freeze records and preserve authorized reads, downloads and audit.

**Independent test** — Close a populated case with an overlapping hold and a ready export. Check that other holds survive, records remain readable, downloads are logged, queued writes stop and explicit deletion leaves the admin audit event.

- [ ] T044 [P] [US5] Cover close and delete route authorization, read-only history and independent admin audit in `apps/ediscovery/tests/Integration/ClosureContractTest.php`.
- [ ] T045 [P] [US5] Exercise closure against overlapping holds, reads through the custody snapshot, unexpired and expired downloads, and queued jobs in `apps/ediscovery/tests/Integration/ClosureLifecycleTest.php`.
- [ ] T046 [US5] Implement owner/admin closure and closed-only deletion in `apps/ediscovery/lib/Service/CaseLifecycleService.php` and `apps/ediscovery/lib/Migration/Version1000Date20261209000500.php`. Enforce closure transitions, custody snapshots and case-local deletion using `Case.state`, `Case.created and closed timestamps`, `Custody.UID` and `Case log and admin audit.event identifiers` from `specs/001-legal-hold-ediscovery/data-model.md`. Release only this case's holds, freeze writes, and schedule replay-safe package and record cleanup on deletion.
- [ ] T047 [US5] Integrate the closed-case snapshot, unexpired downloads and worker cancellation in `apps/ediscovery/lib/Service/EvidenceResolver.php`, `apps/ediscovery/lib/Controller/ExportController.php` and `apps/ediscovery/lib/Service/CasePolicy.php`. Preserve audit appends and scheduled expiry.
- [ ] T048 [US5] Expose close and delete, read-only history and permitted downloads in `apps/ediscovery/appinfo/routes.php`, `apps/ediscovery/lib/Controller/CaseController.php` and `apps/ediscovery/src/views/CaseWorkspace.vue`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T049 [P] Test and wire aggregate-only opt-in reporting for open cases, held accounts, preserved bytes, median search duration per source, incomplete custodian proportion and delivery counts by type in `apps/ediscovery/lib/Service/TelemetryCollector.php` and `apps/ediscovery/tests/Unit/TelemetryCollectorTest.php`, using the release survey integration identified in `core/shipped.json`.
- [ ] T050 [P] Verify required event coverage in `apps/ediscovery/tests/Integration/ChainOfCustodyTest.php` against FR-029 and FR-030, including failure outcomes, automated actors, deletion survival and sensitive data exclusion.
- [ ] T051 Run SQLite and PostgreSQL app tests and focused Files, DAV, trash and versions suites with `autotest.sh`. Run the frontend build, `build/autoloaderchecker.sh` and `build/openapi-checker.sh`.
- [ ] T052 Execute `specs/001-legal-hold-ediscovery/quickstart.md` on a disposable instance and record results against SC-001 through SC-007, including the one-minute notice target and representative guest and legal-team workflows.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → final validation.

US2 needs case access. US3 needs active custody and preserved-copy resolution. US4 needs the shared search and evidence services. US5 integrates the preceding features and can validate against seeded records where appropriate. Within each phase, write tests against the contracts first, then implement persistence, services, endpoints and UI in dependency order. The shared routes and case workspace are integrated serially.

### Parallel examples

| Story | Concurrent work |
|---|---|
| US1 | T009 OCS contract and T010 policy tests after foundation. |
| US2 | T015–T017 tests in separate suites. After T019–T021, T022–T024 address separate expiry, retention and notice components. |
| US3 | T027–T028 tests, then T030–T031 provider implementations after T029. |
| US4 | T035–T036 tests, then T038 ZIP collection and T039 destination policy after T037. After T039, split T040 by adapter file. |
| US5 | T044 closure contract and T045 lifecycle tests using separate suites. |

## Implementation strategy

Validate US1 first as the case-access MVP. Complete US2 before using the feature for preservation. Add discovery, production and closure in successive increments and run each story's independent test before expanding the scope. Use the full live guide for release validation.
