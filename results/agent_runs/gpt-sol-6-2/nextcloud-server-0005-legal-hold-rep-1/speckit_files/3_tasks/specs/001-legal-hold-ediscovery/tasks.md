<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks for Legal Hold and eDiscovery

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [workspace contract](contracts/workspace.md) and [quickstart](quickstart.md).

Paths are repository-relative except design document citations, which are relative to this checklist. Planned new files use the Nextcloud app layout. [P] marks independent work within a phase after its prerequisites. Write story tests first and verify they fail against missing behavior.

## Phase 1 — Setup

- [ ] T001 Scaffold the PHP 8.3+ app metadata, bootstrap and Vue entry in `apps/legal_hold/appinfo/info.xml`, `apps/legal_hold/lib/AppInfo/Application.php` and `apps/legal_hold/src/main.ts`, using Files Reminders as the local reference.
- [ ] T002 Register the bundled app without default enablement in `core/shipped.json` and prepare the PHPUnit and Vue test entry points in `apps/legal_hold/tests/bootstrap.php` and `apps/legal_hold/vite.config.ts`.

## Phase 2 — Foundational prerequisites

- [ ] T003 [P] Implement portable migrations, UTC persistence and indexed case, membership and audit repositories in `apps/legal_hold/lib/Migration/Version010000Date20261209000000.php` and `apps/legal_hold/lib/Db/CaseRepository.php`. Apply these fields from `data-model.md`: `Case.ID`, `Case.name`, `Case.matter number`, `Case.description`, `Case.owner UID`, `Case.default hold mode`, `Case.team notice text`, `Case.created timestamp`, `Case.closed timestamp`, `Case.state`, `Membership.case`, `Membership.account`, `Membership.added by`, `Membership.added at`, `Case log.case`, `Case log.sequence`, `Case log.time`, `Case log.actor`, `Case log.action` and `Case log.subject`.
- [ ] T004 [P] Implement private streaming and staged-file publication primitives in `apps/legal_hold/lib/Service/PrivateStorage.php`, with isolation from sharing and user quotas and recovery of abandoned staging.
- [ ] T005 Implement case and evidence authorization, safe response mapping and resumable worker lease and reauthorization primitives in `apps/legal_hold/lib/Service/CasePolicy.php`, `apps/legal_hold/lib/Controller/WorkspaceResponse.php` and `apps/legal_hold/lib/BackgroundJob/CaseJob.php`. Check permission before access, at checkpoints and before external requests. Apply the workspace contract's uniform inaccessible response and lifecycle errors.
- [ ] T006 Implement transactional per-case log sequencing and the admin audit outbox in `apps/legal_hold/lib/Service/CaseLogger.php`, `apps/legal_hold/lib/BackgroundJob/AuditOutboxJob.php` and `apps/admin_audit/lib/AppInfo/Application.php`, reusing the existing critical action event and emitting only the FR-028 admin subset.
- [ ] T007 Cover policy roles, private storage failures, lease recovery and transactional audit ordering in `apps/legal_hold/tests/Integration/FoundationTest.php`.

## Phase 3 — US1 Staff a private case (P1)

**Goal** Provide a private workspace with delegated creation, local membership and atomic ownership transfer.

**Independent test** Create a case as a delegated owner, add guest counsel and transfer ownership. Compare case links, membership actions and log access as owner, guest, unrelated manager and nonmember instance admin.

- [ ] T008 [P] [US1] Test the case, lifecycle, membership, account picker and log routes against `contracts/workspace.md` in `apps/legal_hold/tests/Integration/CaseWorkspaceTest.php`, including direct URLs and admin evidence denial.
- [ ] T009 [P] [US1] Test case list, guest membership and transfer interactions in `apps/legal_hold/tests/frontend/CaseWorkspace.test.ts`.
- [ ] T010 [US1] Implement case creation, metadata edits, authorized membership, irreversible close and closed-case delete, and atomic owner transfer in `apps/legal_hold/lib/Service/CaseService.php`. Provide transactional lifecycle integration for subsequent hold release and job cancellation, and retain the deletion event in admin audit.
- [ ] T011 [US1] Implement role-scoped UID, display name and email lookup including disabled local accounts and guests in `apps/legal_hold/lib/Service/AccountLookup.php`. Expose case, close, transfer, membership, account picker and paginated log routes in `apps/legal_hold/lib/Controller/CaseController.php` and `apps/legal_hold/appinfo/routes.php`.
- [ ] T012 [US1] Build the authenticated case list, metadata, roster, transfer, lifecycle and log screens in `apps/legal_hold/src/views/CaseWorkspace.vue` and `apps/legal_hold/src/router.ts`, including read-only and admin metadata-only states.
- [ ] T013 [US1] Wire delegated creation and default mode, notice text, reminder intervals and export retention into admin settings and case creation in `apps/legal_hold/lib/Settings/Admin.php`, `apps/legal_hold/lib/Service/SettingsService.php` and `apps/legal_hold/src/views/AdminSettings.vue`.

## Phase 4 — US2 Preserve and release evidence (P1)

**Goal** Preserve held home evidence at mutation time and support independent notice, acknowledgement and release cycles.

**Independent test** Place overlapping notified and silent holds. Overwrite, delete, empty trash and run expiry, then acknowledge and release holds. Verify byte identity, silence, fail-closed behavior and cleanup after the last release.

- [ ] T014 [P] [US2] Test custodian and acknowledgement routes from `contracts/workspace.md`, overlap, disabled accounts, mode switches, independent channels, reminders and release in `apps/legal_hold/tests/Integration/HoldLifecycleTest.php`.
- [ ] T015 [P] [US2] Test activation races, stream commits, replacement and cross-storage moves, share-owner writes, folder descendants, account removal and preservation failure in `tests/lib/Files/LegalHoldTest.php`.
- [ ] T016 [P] [US2] Test manual trash purge and automatic trash and version expiry with known hashes and overlapping holds in `apps/files_trashbin/tests/LegalHoldTest.php` and `apps/files_versions/tests/LegalHoldTest.php`.
- [ ] T017 [US2] Implement the core-readable registry and database-backed per-account guard in `core/Migrations/Version36000Date20261209000000.php` and `lib/private/Files/LegalHold/AccountGuard.php`. Keep enforcement effective if the app fails to load, define stable account and Files lock ordering, and serialize release and cleanup. Apply `data-model.md` fields `Account preservation state.UID`, `Account preservation state.active-hold count`, `Account preservation state.release generation` and `Account preservation state.cleanup due state`.
- [ ] T018 [US2] Implement guarded placement, mode changes, removal and closure in `apps/legal_hold/lib/Service/HoldService.php` and `apps/legal_hold/lib/Migration/Version010000Date20261209000100.php`. Preserve the historical closure roster and invalidate removed custodian scope. Apply `data-model.md` fields `Custodian hold.case`, `Custodian hold.custodian UID`, `Custodian hold.mode`, `Custodian hold.placement actor`, `Custodian hold.placement time`, `Custodian hold.release actor`, `Custodian hold.release time` and `Custodian hold.current notice cycle`.
- [ ] T019 [US2] Implement immutable verified copies and deletion lineage with interrupted-stage recovery in `lib/private/Files/LegalHold/PreservationStore.php` and the core migration `core/Migrations/Version36000Date20261209000000.php`. Apply `data-model.md` fields `Preserved copy.owner UID`, `Preserved copy.storage identity`, `Preserved copy.file identity`, `Preserved copy.original path`, `Preserved copy.name`, `Preserved copy.dates`, `Preserved copy.byte size`, `Preserved copy.hash`, `Preserved copy.reason`, `Preserved copy.private locator` and `Preserved copy.preserved time`.
- [ ] T020 [US2] Wire the guard and verified preservation into `lib/private/Files/View.php`, `lib/private/Files/Storage/Wrapper/LegalHold.php`, `apps/dav/lib/Connector/Sabre/File.php` and `lib/private/User/User.php`. Cover the physical home owner across shares, destructive folder operations and stream or replacement commits. Block unsafe account removal before cleanup begins.
- [ ] T021 [P] [US2] Enforce manual preservation and automated expiry protection in `apps/files_trashbin/lib/Trashbin.php`, `apps/files_versions/lib/Storage.php` and `apps/files_versions/lib/Expiration.php` using the T017–T019 interfaces.
- [ ] T022 [P] [US2] Implement notice cycles, idempotent custodian acknowledgement, and per-channel dispatch and reminders in `apps/legal_hold/lib/Service/NoticeService.php`, `apps/legal_hold/lib/BackgroundJob/NoticeJob.php` and `apps/legal_hold/lib/Notification/Notifier.php`. Persist both scheduled channels before dispatch and recheck the active cycle immediately before sending. Apply `data-model.md` fields `Notice cycle and outbox.hold ID`, `Notice cycle and outbox.generation`, `Notice cycle and outbox.activation timestamp`, `Notice cycle and outbox.acknowledgement timestamp`, `Notice cycle and outbox.next reminder timestamp`, `Notice cycle and outbox.channel`, `Notice cycle and outbox.event type`, `Notice cycle and outbox.scheduled event`, `Notice cycle and outbox.attempt status` and `Notice cycle and outbox.due time`.
- [ ] T023 [US2] Add guarded nightly final-release cleanup, active-hold disable protection and the scoped retention predicate in `apps/legal_hold/lib/BackgroundJob/CleanupJob.php`, `lib/private/App/AppManager.php` and `lib/public/Files/ILegalHoldRetention.php`. Retain copies upon reactivation and expose markers only within authorized case scope.
- [ ] T024 [US2] Wire custodian and acknowledgement routes and screens in `apps/legal_hold/appinfo/routes.php`, `apps/legal_hold/lib/Controller/HoldController.php` and `apps/legal_hold/src/views/Custodians.vue`. Confirm acknowledgement on GET and mutate on POST. Show notice history to authorized staff, with zero silent-hold signals in ordinary Files, public shares, pickers, notifications or email.

## Phase 5 — US3 Search and review evidence (P2)

**Goal** Collect results with visible source gaps and resolve stable references to current or preserved evidence.

**Independent test** Search Files, Calendars and Contacts with an incomplete source, delete the result set and reopen a reference after overwrite and deletion. Verify native access and tags and reject out-of-scope references without disclosure.

- [ ] T025 [P] [US3] Test search acceptance, rerun, pagination, deletion, provider capabilities, incomplete sources, job cancellation and checkpoint recovery in `apps/legal_hold/tests/Integration/SearchTest.php` against `contracts/workspace.md`.
- [ ] T026 [P] [US3] Test direct detail, preview, native, versions and tag contracts, opaque IDs, cross-scope rejection and preserved deletion fallback in `apps/legal_hold/tests/Integration/ItemReviewTest.php`.
- [ ] T027 [P] [US3] Test grouped search rows, safe gap rendering and review tag actions in `apps/legal_hold/tests/frontend/SearchReview.test.ts`.
- [ ] T028 [P] [US3] Adapt Files, optional full-text search and DAV calendar/contact capabilities, filters, pages, errors and native readers in `apps/legal_hold/lib/Search/ProviderRegistry.php`, `apps/legal_hold/lib/Search/FilesProvider.php`, `apps/legal_hold/lib/Search/DavProvider.php` and `apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php` and `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php`. Use the existing account-scoped registry and surface provider failures and truncation.
- [ ] T029 [P] [US3] Persist search snapshots, per-source work, unique rows and case tags in `apps/legal_hold/lib/Migration/Version010000Date20261209000200.php` and `apps/legal_hold/lib/Db/SearchRepository.php`. Apply `data-model.md` fields `Search and source work.case`, `Search and source work.initiating UID`, `Search and source work.normalized scope`, `Search and source work.source filters`, `Search and source work.status`, `Search and source work.custodian checkpoint`, `Search and source work.provider checkpoint`, `Search and source work.safe incomplete reasons`, `Search and source work.timestamps`, `Search and source work.duration`, `Result row.search ID`, `Result row.exact reference`, `Result row.custodian`, `Result row.provider`, `Result row.selectable properties`, `Item tag.case`, `Item tag.reference`, `Item tag.label`, `Item tag.actor` and `Item tag.time`.
- [ ] T030 [US3] Implement checkpointed one-custodian-at-a-time collection, grouped cursor rows, rerun with fresh scope and saved-set deletion in `apps/legal_hold/lib/BackgroundJob/SearchJob.php` and `apps/legal_hold/lib/Service/SearchService.php`. Preserve partial rows with source reasons and stop upon closure or initiating access revocation.
- [ ] T031 [US3] Implement reusable authorized reference resolution and case tags in `apps/legal_hold/lib/Service/ItemResolver.php` and `apps/legal_hold/lib/Service/TagService.php`. Split at the first two separators, check provider and account ownership before disclosure, use current content before deletion fallback and log views, downloads and tag changes.
- [ ] T032 [US3] Expose search and item routes per contract, with private streaming, available metadata and versions, and closed-case review in `apps/legal_hold/appinfo/routes.php`, `apps/legal_hold/lib/Controller/SearchController.php` and `apps/legal_hold/lib/Controller/ItemController.php`.
- [ ] T033 [US3] Build provider filters, grouped results, saved searches and case-linked detail, preview, native download, version and tag views in `apps/legal_hold/src/views/Search.vue` and `apps/legal_hold/src/views/Item.vue`.

## Phase 6 — US4 Export and deliver evidence (P3)

**Goal** Build reproducible private ZIPs and deliver them through approved destinations with bounded diagnostics.

**Independent test** Build and verify a fixture ZIP and its CSVs, including a 50,000-reference selection. Deliver to an approved endpoint with a transient failure and verify expiry, closure and approval revocation prevent further requests.

- [ ] T034 [P] [US4] Test export contracts and scale, selection deduplication, path collisions, byte hashes, watermark, failure reports, expiry and closed-case downloads in `apps/legal_hold/tests/Integration/ExportTest.php`.
- [ ] T035 [P] [US4] Test destination and delivery contracts, authenticated adapters, bounded diagnostics, redirect approval, credential isolation, retries and cancellation in `apps/legal_hold/tests/Integration/DeliveryTest.php`.
- [ ] T036 [P] [US4] Test three selection forms, redacted destination editing and inert diagnostic rendering in `apps/legal_hold/tests/frontend/ExportDelivery.test.ts`.
- [ ] T037 [US4] Persist export, delivery and revision-scoped destination state in `apps/legal_hold/lib/Migration/Version010000Date20261209000300.php` and `apps/legal_hold/lib/Db/ExportRepository.php`. Apply `data-model.md` fields `Export.case`, `Export.initiating UID`, `Export.frozen unique references`, `Export.selection provenance`, `Export.case-log watermark`, `Export.status`, `Export.safe collection failures`, `Export.private ZIP locator`, `Export.completion`, `Export.expiration`, `Destination and approval.case`, `Destination and approval.name`, `Destination and approval.type`, `Destination and approval.HTTPS endpoint`, `Destination and approval.revision`, `Destination and approval.encrypted credentials`, `Destination and approval.approval`, `Destination and approval.permitted network scope`, `Delivery and attempt.export`, `Delivery and attempt.destination`, `Delivery and attempt.bound revision`, `Delivery and attempt.initiating UID`, `Delivery and attempt.status`, `Delivery and attempt.retry deadline`, `Delivery and attempt.attempt number`, `Delivery and attempt.progress`, `Delivery and attempt.next due time`, `Delivery and attempt.bounded diagnostic` and `Delivery and attempt.timestamps`.
- [ ] T038 [P] [US4] Freeze validated selections and capture the export creation audit watermark atomically in `apps/legal_hold/lib/Service/ExportService.php`. Support result sets with tag filtering, checked rows and up to 50,000 pasted references. Validate scope before metadata lookup for every selection method.
- [ ] T039 [P] [US4] Implement encrypted credentials, redacted destination revisions and admin approval and revocation in `apps/legal_hold/lib/Service/DestinationService.php` and `apps/legal_hold/lib/Service/DestinationTransport.php`. Use ICrypto and existing HTTP facilities. Enforce scope at connection and redirect boundaries, restrict credential forwarding and bound sanitized test response text to 4 KiB.
- [ ] T040 [US4] Stream ZIP64 assembly, exact streamed-byte hashes, sanitized collision-safe names, formula-safe CSV and atomic complete publication in `apps/legal_hold/lib/BackgroundJob/ExportJob.php` and `apps/legal_hold/lib/Service/ArchiveWriter.php`. Match both CSV schemas to `contracts/workspace.md`, report safe per-reference failures and expire archives from completion.
- [ ] T041 [US4] Implement WebDAV, S3 and Relativity uploads using the shared transport and existing clients in `apps/legal_hold/lib/Delivery/WebDavUploader.php`, `apps/legal_hold/lib/Delivery/S3Uploader.php` and `apps/legal_hold/lib/Delivery/RelativityUploader.php`. Verify Relativity auth and ingestion with the compatible fixture.
- [ ] T042 [US4] Implement delivery attempts, stable upload identity, ambiguous outcome reconciliation and transient backoff capped at 24 hours in `apps/legal_hold/lib/BackgroundJob/DeliveryJob.php`. Stop on closure, expiry, permission loss or destination revision or approval revocation, and log attempts and outcomes.
- [ ] T043 [US4] Wire export, authorized archive streaming, destination management, connection tests and delivery routes in `apps/legal_hold/appinfo/routes.php`, `apps/legal_hold/lib/Controller/ExportController.php` and `apps/legal_hold/lib/Controller/DeliveryController.php`. Remove expired or explicitly deleted case archives and cancel outstanding work.
- [ ] T044 [US4] Build selection, failure, download, redacted destination, admin approval and delivery progress flows in `apps/legal_hold/src/views/Exports.vue`, `apps/legal_hold/src/views/Destinations.vue` and `apps/legal_hold/src/views/AdminSettings.vue`.

## Phase 7 — Polish and cross-cutting validation

- [ ] T045 [P] Implement and test admin-only case, custodian and held-account inventory and preserved usage in `apps/legal_hold/lib/Command/Cases.php`, `apps/legal_hold/lib/Command/Custodians.php`, `apps/legal_hold/lib/Command/HeldAccounts.php`, `apps/legal_hold/src/views/AdminSettings.vue` and `apps/legal_hold/tests/Integration/InventoryTest.php`.
- [ ] T046 [P] Implement and test consent-gated aggregate telemetry against the compatible installed collector in `apps/legal_hold/lib/Service/TelemetryService.php` and `apps/legal_hold/tests/Integration/TelemetryTest.php`. Report open cases, held accounts, preserved bytes, median search duration per source, incomplete custodian share and deliveries by destination type.
- [ ] T047 Run SQLite, PostgreSQL and frontend suites, focused Files, trashbin and versions regressions and `build/autoloaderchecker.sh`. Execute the live role, lifecycle, concurrency, provider and delivery scenarios in `specs/001-legal-hold-ediscovery/quickstart.md` and record results against SC-001–005 there.
- [ ] T048 Run the beta walkthrough in `specs/001-legal-hold-ediscovery/quickstart.md` and record first-attempt search, review and export completion against SC-006.

## Dependencies and execution order

`Setup → Foundation → US1 → US2 → US3 → US4 → Polish`

US2 uses US1's case membership and closure. US3 uses that authorization and US2's deletion fallback and historical roster. US4 reuses US3's reference resolver and US1's audit sequencing. Test each increment with seeded prerequisite data and its independent test above. Within each story, complete tests and persistence before services, then attach routes and UI. US2 T021 and T022 can start after T017–T019. US4 T038 and T039 can start after T037. Run final validation after inventory and telemetry are complete.

| Story | Parallel example |
| --- | --- |
| US1 | T008 backend contract tests and T009 workspace component tests |
| US2 | T014 lifecycle, T015 core mutation and T016 expiry regressions |
| US3 | T025 search, T026 item and T027 frontend tests. T028 adapters and T029 persistence can then proceed together. |
| US4 | T034 archive, T035 delivery and T036 frontend tests. T038 selection and T039 destination policy can proceed together after persistence. |

## Implementation strategy

Deliver Setup, Foundation and US1 as the private case workspace MVP. Validate the role matrix and transfer before enabling evidence workflows. Add US2 for preservation, US3 for discovery and US4 for export and delivery, validating each increment before proceeding. Repository guidance recommends a maintainer discussion ticket before implementing this cross-subsystem change. Planned PHP class names and migration filenames in this checklist are implementation choices and should follow the repository's actual autoloading and migration conventions.
