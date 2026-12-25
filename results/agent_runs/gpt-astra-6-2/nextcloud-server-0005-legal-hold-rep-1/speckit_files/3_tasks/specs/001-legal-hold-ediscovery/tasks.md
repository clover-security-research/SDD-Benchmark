---
description: "Implementation tasks for Legal Hold and eDiscovery"
---
<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Legal Hold and eDiscovery

Use [plan.md](plan.md) and [spec.md](spec.md) together with [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md). Paths in checkboxes are repository-relative. Proposed new filenames identify the implementation target. The field citations use the logical record and field names in the data-model table.

Within each story, write its behavior and contract tests first and verify they fail for the intended reason. Cover new runtime logic with unit tests alongside the integration cases below. Apply the route contract's authentication, request tokens, response codes, deterministic pagination and private binary response headers throughout. Record each operation specified by FR-030 through the shared audit service.

## Phase 1 — Setup

Provide the bundle and build entry points. Discuss the storage and retention interfaces with maintainers before implementing them, as recommended in the plan.

- [ ] T001 Register the Nextcloud 36 app with SPDX headers, bootstrap and disabled-by-default shipping in `apps/legal_hold/appinfo/info.xml`, `apps/legal_hold/lib/AppInfo/Application.php`, `core/shipped.json`.

- [ ] T002 Connect the authenticated Vue workspace entry to the repository build and mount it from the app template in `apps/legal_hold/src/main.ts`, `apps/legal_hold/templates/main.php`, `vite.config.ts`.

## Phase 2 — Foundation

Build the case boundary, transaction protocol and audit ledger before exposing case operations.

- [ ] T003 Exercise fresh installation and upgrade, cross-case lookup denial, conflicting role updates, expiring worker leases and mutation/event rollback on both supported test databases in `apps/legal_hold/tests/Integration/FoundationTest.php`.

- [ ] T004 Create portable case, membership, settings, lease and audit storage with compact identifiers and indexes. Implement `Case.ID`, `Case.required name`, `Case.matter number`, `Case.description`, `Case.owner UID`, `Case.default type`, `Case.notice text`, `Case.state`, `Case.created and closed times` as defined in [data-model.md](data-model.md). Implement `Team.case`, `Team.UID` as defined in [data-model.md](data-model.md). Implement `Case event and audit outbox.event ID`, `Case event and audit outbox.UTC instant`, `Case event and audit outbox.case ID`, `Case event and audit outbox.actor UID or job identity and initiator`, `Case event and audit outbox.action`, `Case event and audit outbox.subject`, `Case event and audit outbox.outcome` as defined in [data-model.md](data-model.md) in `apps/legal_hold/lib/Migration/Version1000Date20261224000100.php`.

- [ ] T005 Implement actor-derived role checks, scoped SQL lists and child lookups, separate creator delegation from case access, and serialize authority changes with work admission in `apps/legal_hold/lib/Service/CasePolicy.php`, `apps/legal_hold/lib/Db/CaseMapper.php`.

- [ ] T006 Append events transactionally, relay CriticalActionPerformedEvent with stable IDs and retain independent admin-only deletion history in `apps/legal_hold/lib/Service/CaseAudit.php`, `apps/legal_hold/lib/BackgroundJob/AuditRelay.php`.

- [ ] T007 Implement bounded work claims, lease renewal, fencing and atomic outcome/checkpoint commits for crash recovery in `apps/legal_hold/lib/Db/WorkLeaseMapper.php`.

## Phase 3 — Open a confidential case (P1, MVP)

**Independent test.** Create a case as a delegated manager, admit a paralegal and guest, then verify list, direct-link and team permissions in separate guest, unrelated manager and admin sessions.

- [ ] T008 [P] [US1] Test list/create/detail, membership edits and transfer including manager eligibility, guest access, admin visibility and indistinguishable missing/inaccessible IDs in `apps/legal_hold/tests/Integration/CaseRoutesTest.php`.

- [ ] T009 [P] [US1] Test defaults, invalid configuration, group delegation and admin-only updates in `apps/legal_hold/tests/unit/SettingsTest.php`.

- [ ] T010 [US1] Implement the Legal hold & eDiscovery delegated section and admin controls. Implement `Instance settings.Delegated groups`, `Instance settings.default type`, `Instance settings.notice template`, `Instance settings.14/90-day reminder defaults`, `Instance settings.30-day export lifetime`, `Instance settings.internal endpoint approvals` as defined in [data-model.md](data-model.md) in `apps/legal_hold/lib/Settings/Admin.php`, `apps/legal_hold/lib/Settings/Section.php`, `apps/legal_hold/src/AdminSettings.vue`.

- [ ] T011 [US1] Implement case creation from defaults, scoped listing/detail, local and guest team management and atomic owner transfer with history in `apps/legal_hold/lib/Service/CaseService.php`, `apps/legal_hold/lib/Controller/CaseController.php`, `apps/legal_hold/appinfo/routes.php`.

- [ ] T012 [US1] Expose role-aware navigation, list, create, team and transfer forms, including guest access. Verify role-specific actions and localization in apps/legal_hold/src/CaseWorkspace.spec.ts in `apps/legal_hold/src/CaseWorkspace.vue`, `apps/legal_hold/lib/AppInfo/Application.php`.

## Phase 4 — Preserve a custodian’s files (P1)

**Independent test.** Place overlapping notified and silent holds, overwrite and delete known bytes immediately from a second session, purge trash and expire versions. Compare generations after each release and verify notices, acknowledgements and final nightly cleanup.

- [ ] T013 [P] [US2] Cover writable shares, chunk completion, recursive capture failure, encrypted and object-backed homes, optional apps disabled, concurrent placement, purge, expiry and re-hold using separate workers in `apps/legal_hold/tests/Integration/PreservationTest.php`, `build/integration/features/legalHoldPreservation.feature`.

- [ ] T014 [P] [US2] Test accounts, hold and acknowledgement routes, two-channel dispatch, disabled accounts, reminders with a fake clock, retries, type changes and silent visibility across Files and embedded surfaces in `apps/legal_hold/tests/Integration/HoldNoticeTest.php`.

- [ ] T015 [US2] Create protection, placement, dispatch and generation storage. Implement `Account protection.UID`, `Account protection.protection epoch`, `Account protection.usage` as defined in [data-model.md](data-model.md). Implement `Hold.ID`, `Hold.case`, `Hold.UID`, `Hold.type`, `Hold.start`, `Hold.release`, `Hold.actor` as defined in [data-model.md](data-model.md). Implement `Notice and dispatch.Hold ID`, `Notice and dispatch.communication epoch`, `Notice and dispatch.addressed UID`, `Notice and dispatch.rendered text`, `Notice and dispatch.due time`, `Notice and dispatch.acknowledgement instant`, `Notice and dispatch.per-channel dispatch state`, `Notice and dispatch.attempt IDs and dates`, `Notice and dispatch.scheduled occurrence`, `Notice and dispatch.channel` as defined in [data-model.md](data-model.md). Implement `Generation.ID`, `Generation.custodian`, `Generation.storage and file identity`, `Generation.sequence`, `Generation.original relative path`, `Generation.dates`, `Generation.MIME`, `Generation.byte count`, `Generation.SHA-256`, `Generation.app-data object key`, `Generation.reason`, `Generation.capture state` as defined in [data-model.md](data-model.md) in `apps/legal_hold/lib/Migration/Version1000Date20261224000200.php`.

- [ ] T016 [US2] Serialize placement, type changes, release and reclamation across nodes with persistent account gates, stable owner lock order, independent current obligations and transactionally queued notices in `apps/legal_hold/lib/Service/AccountGate.php`, `apps/legal_hold/lib/Service/HoldService.php`.

- [ ] T017 [US2] Install a logical owned-home wrapper outside trash interception. Hold gates through writable-stream close even for initially unheld homes. Stage and verify prior bytes before append, truncate, writeStream, copy/move replacement, source loss or recursive deletion. Block the entire mutation on capture failure and journal confirmed deletion separately in `apps/legal_hold/lib/Storage/HomeGuard.php`, `apps/legal_hold/lib/Service/GenerationStore.php`, `apps/legal_hold/lib/AppInfo/Application.php`.

- [ ] T018 [US2] Apply the same capture and locking protocol across optimized chunk finalization with an inert default when disabled in `apps/dav/lib/Upload/ChunkingV2Plugin.php`, `lib/unstable/Files/IBeforeStorageMutation.php`.

- [ ] T019 [US2] Gate timed, quota and per-file expiry by owner and secure at-risk existing bytes before individual or bulk manual purge. Keep other users on normal retention in `apps/files_trashbin/lib/Trashbin.php`, `apps/files_versions/lib/Storage.php`, `lib/unstable/Files/IRetentionGuard.php`.

- [ ] T020 [US2] Recheck protection under the exclusive gate before idempotent nightly object reclamation and usage updates in `apps/legal_hold/lib/BackgroundJob/ReclaimGenerations.php`.

- [ ] T021 [US2] Dispatch in-app and email immediately after commit with matter, case, text and acknowledgement link. Retry independently, record unavailable channels and schedule recurring notices from dispatch or acknowledgement, fencing stale epochs in `apps/legal_hold/lib/BackgroundJob/NoticeDispatch.php`, `apps/legal_hold/lib/Notification/Notifier.php`.

- [ ] T022 [US2] Expose paged UID/name/email lookup including disabled users, placement, type/text edits, release, dispatch history and addressed-only idempotent acknowledgement in `apps/legal_hold/lib/Controller/CustodianController.php`, `apps/legal_hold/lib/Controller/NoticeController.php`, `apps/legal_hold/appinfo/routes.php`, `apps/legal_hold/src/Custodians.vue`, `apps/legal_hold/src/Notices.vue`.

- [ ] T023 [US2] Integrate case-authorized Files filtering and suppress custodian-facing hold indicators in activity, metadata, public shares, pickers and reference widgets in `apps/legal_hold/lib/Service/HoldFilter.php`, `apps/files/src/main.ts`.

## Phase 5 — Find and review evidence (P2)

**Independent test.** Search known files, calendar events and contacts across pages with one unavailable source. Compare captured fields to a changed live item, download its deletion generation, and verify tags stay within their case.

- [ ] T024 [P] [US3] Test provider discovery, typed filters, paging/truncation, mid-iteration failures, revocation, saved reruns and deletion with known owned and received-share fixtures in `apps/legal_hold/tests/Integration/SearchRoutesTest.php`.

- [ ] T025 [P] [US3] Exercise encoded references, ownership checks, live details, preview/version/native routes, deletion fallback and case-local tag contracts across two cases in `apps/legal_hold/tests/Integration/ItemRoutesTest.php`.

- [ ] T026 [US3] Create search and review tables and indexes. Implement `Search definition and run.Case`, `Search definition and run.requester`, `Search definition and run.selected custodians`, `Search definition and run.providers`, `Search definition and run.typed filter per provider`, `Search definition and run.scope snapshot`, `Search definition and run.start`, `Search definition and run.finish`, `Search definition and run.outcome` as defined in [data-model.md](data-model.md). Implement `Source progress and results.run`, `Source progress and results.custodian`, `Source progress and results.provider`, `Source progress and results.raw offset`, `Source progress and results.count`, `Source progress and results.state`, `Source progress and results.bounded reason`, `Source progress and results.elapsed time`, `Source progress and results.item ID`, `Source progress and results.display name`, `Source progress and results.JSON snapshot of selectable fields` as defined in [data-model.md](data-model.md). Implement `Review.case`, `Review.provider`, `Review.custodian`, `Review.item ID`, `Review.tag`, `Review.Case-local tag dictionary` as defined in [data-model.md](data-model.md) in `apps/legal_hold/lib/Migration/Version1000Date20261224000300.php`.

- [ ] T027 [US3] Implement canonical reference escaping and parsing per research, verify current case/placement and storage owner or DAV principal before every read, distinguish confirmed deletion from provider failure, and expose earlier authorized generations in `apps/legal_hold/lib/Service/ItemResolver.php`, `apps/legal_hold/lib/Service/ItemReference.php`.

- [ ] T028 [US3] Use the account-scoped provider registry and advertised capabilities at submission and execution. Process one custodian at a time through all raw pages, recheck authority per batch/read, persist immutable matches and incomplete reasons atomically and resume safely in `apps/legal_hold/lib/Service/SearchService.php`, `apps/legal_hold/lib/BackgroundJob/SearchRun.php`.

- [ ] T029 [US3] Expose provider, search/rerun, progress, paged result and delete-run routes, plus scoped item detail, preview, version/native downloads and case-local tag creation/replacement in `apps/legal_hold/lib/Controller/SearchController.php`, `apps/legal_hold/lib/Controller/ItemController.php`, `apps/legal_hold/lib/Controller/TagController.php`, `apps/legal_hold/appinfo/routes.php`.

- [ ] T030 [US3] Build scope/filter editor, grouped results with completeness and rerun/delete actions, live detail/sharing/version viewer and review tag controls. Exercise changed and unavailable items in apps/legal_hold/src/ItemViewer.spec.ts in `apps/legal_hold/src/Search.vue`, `apps/legal_hold/src/ItemViewer.vue`.

## Phase 6 — Produce and deliver a collection (P2)

**Independent test.** Produce a 50,000-reference ZIP, reconcile every native with its CSV row, delete the search and recollect changed originals by reference. Deliver the package to each platform and compare receipts, attempt history and retry limits.

- [ ] T031 [P] [US4] Test all three selection modes, limits before deduplication, path collisions, Unicode/CSV quoting, partial and failed exports, revocation, expiry and checksum reconciliation in `apps/legal_hold/tests/Integration/ProductionTest.php`.

- [ ] T032 [P] [US4] Test destination CRUD/probe and delivery routes for all protocols with controlled endpoints, including denial, redirect, credential rotation, ambiguous receipt, timeout, revocation and terminal retry deadline in `apps/legal_hold/tests/Integration/DeliveryTest.php`.

- [ ] T033 [US4] Persist production inputs, outcomes, destination revisions and attempts. Implement `Export.Case`, `Export.requester`, `Export.selection mode`, `Export.immutable input rows`, `Export.state`, `Export.counts`, `Export.errors`, `Export.object key`, `Export.created/completed/expires timestamps`, `Export.row outcomes`, `Export.chosen unique packaged paths` as defined in [data-model.md](data-model.md). Implement `Destination and delivery.Case-local destination ID`, `Destination and delivery.name`, `Destination and delivery.type`, `Destination and delivery.canonical endpoint`, `Destination and delivery.on-premises flag`, `Destination and delivery.versioned encrypted credentials`, `Destination and delivery.case`, `Destination and delivery.export`, `Destination and delivery.destination revision`, `Destination and delivery.requesting UID`, `Destination and delivery.state`, `Destination and delivery.attempt count`, `Destination and delivery.first attempt`, `Destination and delivery.next attempt`, `Destination and delivery.deadline`, `Destination and delivery.safe bounded responses and status per attempt` as defined in [data-model.md](data-model.md) in `apps/legal_hold/lib/Migration/Version1000Date20261224000400.php`.

- [ ] T034 [US4] Freeze a whole run optionally filtered by tag, checked rows from one run, or pasted refs at submission. Count nonblank lines before deduplication, reject excess input and retain generic errors by input position in `apps/legal_hold/lib/Service/ExportSelection.php`.

- [ ] T035 [US4] Stream live authorized natives via installed ZIP64 writer to private app data. Fence every read and publication, checkpoint item events, sanitize and disambiguate paths, generate both CSVs exactly per contract, reconcile hashes and counts, publish only finalized complete or explicitly partial packages in `apps/legal_hold/lib/BackgroundJob/BuildExport.php`, `apps/legal_hold/lib/Service/ArchiveWriter.php`.

- [ ] T036 [US4] Store versioned secrets via ICredentialsManager. Enforce canonical HTTPS, pinned addresses, exact approved internal origin/path/ranges, credential scope and disabled redirects for probes and uploads. Sanitize and bound response text in `apps/legal_hold/lib/Service/DestinationService.php`, `apps/legal_hold/lib/Service/DestinationTransport.php`.

- [ ] T037 [P] [US4] Implement authenticated depth-zero PROPFIND and PUT using shared transport, stable remote identity and receipt verification in `apps/legal_hold/lib/Destination/WebDav.php`.

- [ ] T038 [P] [US4] Implement signed HeadBucket and PutObject or multipart for a fixed endpoint, region and bucket using shared transport, stable remote identity and receipt verification in `apps/legal_hold/lib/Destination/S3.php`.

- [ ] T039 [P] [US4] Implement workspace access probe and File Field Manager v1 upload to a dedicated production object using shared transport, stable remote identity and receipt verification in `apps/legal_hold/lib/Destination/Relativity.php`.

- [ ] T040 [US4] Require explicit acceptance of partial packages, revalidate authority, revision, approval, lifetime and credentials each attempt, reconcile uncertain receipts before resend, audit each attempt and double delays from one minute up to one hour within 24 hours. Expire objects independently of case state in `apps/legal_hold/lib/BackgroundJob/DeliverExport.php`, `apps/legal_hold/lib/BackgroundJob/ExpireExports.php`.

- [ ] T041 [US4] Expose asynchronous submission/status, private downloads, destination configuration and probes, delivery actions and polling. Present per-item omissions, sanitized response/status and retry outcome while withholding secrets in `apps/legal_hold/lib/Controller/ExportController.php`, `apps/legal_hold/lib/Controller/DestinationController.php`, `apps/legal_hold/appinfo/routes.php`, `apps/legal_hold/src/Production.vue`.

## Phase 7 — Close and account for a matter (P2)

**Independent test.** Close a case with pending work and outstanding reminders. Confirm read-only history, closure time, unexpired downloads and no further reads or sends. Reconstruct a sampled delivery and compare administrative listings and aggregate metrics to fixture counts.

- [ ] T042 [P] [US5] Test close/delete/log routes during in-flight work, retained overlapping holds, read-only access, independent expiry and deletion history in `apps/legal_hold/tests/Integration/LifecycleTest.php`.

- [ ] T043 [P] [US5] Test all CLI columns and exit codes plus aggregate values, reporter absence and consent changes using a collecting reporter in `apps/legal_hold/tests/unit/ReportingTest.php`.

- [ ] T044 [US5] Atomically close under the lifecycle lock, release only this case’s holds, cancel notices and fence workers/readers at bounded boundaries. Allow explicit owner/admin deletion only after closure, retain independent deletion event, remove credentials and reclaim case objects idempotently in `apps/legal_hold/lib/Service/CaseLifecycle.php`, `apps/legal_hold/lib/Controller/CaseController.php`, `apps/legal_hold/appinfo/routes.php`.

- [ ] T045 [US5] Expose stable chronological case log and closure date, historical status and unexpired package access, with owner/admin close/delete actions and frozen-case UI in `apps/legal_hold/lib/Controller/LogController.php`, `apps/legal_hold/src/CaseWorkspace.vue`, `apps/legal_hold/appinfo/routes.php`.

- [ ] T046 [US5] Register the three legal-hold OCC listings with columns and exit codes from the contract, stream per-account usage and expose admin usage and export status in `apps/legal_hold/lib/Command/Cases.php`, `apps/legal_hold/lib/Command/Custodians.php`, `apps/legal_hold/lib/Command/HeldAccounts.php`, `apps/legal_hold/appinfo/info.xml`, `apps/legal_hold/src/AdminSettings.vue`.

- [ ] T047 [US5] Integrate with the installation survey reporter only when available and consented. Report open cases, distinct held accounts, preserved bytes, per-provider median duration, incomplete custodian-run fraction and deliveries by destination type in `apps/legal_hold/lib/Service/Telemetry.php`, `apps/legal_hold/lib/AppInfo/Application.php`.

## Phase 8 — Polish and cross-cutting validation

Validate the integrated feature and its contribution requirements.

- [ ] T048 Run the autoloader checker for new PHP files, SQLite and PostgreSQL app suites, affected core/DAV/trash/version tests and frontend build/component tests. Fix failures and verify SPDX and localization in `build/autoloaderchecker.sh`, `autotest.sh`.

- [ ] T049 Run the live multi-session exercises including protocol interoperability with a licensed Relativity workspace, storage variants, silent surfaces and independent custody reconstruction. Record observed SC-001–006 results for contributor review and repeat live validation before submission in `specs/001-legal-hold-ediscovery/quickstart.md`.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4. US5 closure uses the US2 release protocol and the worker fences from US3 and US4. Complete US5 before the final live exercise. US1 is the confidential case-management MVP. Preservation begins with US2.

## Parallel examples

Once the preceding phase is ready, the following pairs can be written against the design contracts in separate files.

| Story | Independent work |
| --- | --- |
| US1 | Case-route tests and settings tests |
| US2 | Storage concurrency tests and notice/visibility tests |
| US3 | Search contract tests and item review contract tests |
| US4 | Archive and delivery tests. After the shared transport is ready, implement the three protocol adapters concurrently. |
| US5 | Lifecycle integration tests and reporting tests |

## Implementation strategy

Demonstrate US1 with the role matrix before collecting evidence. Validate the two-hold recovery exercise before relying on preserved bytes in review. Then demonstrate search completeness, followed by verifiable production and delivery. Exercise closure with active jobs after those workflows are integrated. At each checkpoint rerun earlier story tests alongside the new ones.
