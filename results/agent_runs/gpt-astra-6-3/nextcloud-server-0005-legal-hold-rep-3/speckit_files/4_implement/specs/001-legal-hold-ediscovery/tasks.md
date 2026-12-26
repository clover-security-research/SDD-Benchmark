<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Tasks: Legal Hold and eDiscovery

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

## Format and paths

Paths start at the repository root. [P] marks independent work within a ready group. Field citations use the model table’s record names and prose field names, including child rows under their parent record. Apply the table preamble and transition rules throughout.

Include SPDX headers, translated UI, unit coverage of each logic change and Vitest coverage beside each Vue view. Run build/autoloaderchecker.sh after adding PHP files. For every operation enforce the interface policy before access, scope nested IDs, recheck authority during asynchronous work and record success, failure and denial through the shared audit service. Use the contract’s routes and response codes throughout.


## Phase 1 — Setup

- [X] T001 [P] Register only in shippedApps in core/shipped.json and declare Nextcloud 36, PHP, zip and app metadata in apps/legal_hold/appinfo/info.xml.
- [X] T002 [P] Configure Vue and TypeScript entries in vite.config.ts and mount the app shell in apps/legal_hold/templates/main.php.
- [X] T003 Register AppFramework listeners, conditional navigation and dependency checks in apps/legal_hold/lib/AppInfo/Application.php following research.md.

## Phase 2 — Foundational prerequisites

- [X] T004 [P] Create portable indexed tables, uniqueness constraints and independent outbox in apps/legal_hold/lib/Migration/Version1000Date20261225000100.php following all rows of data-model.md. Verify fresh installs on both databases in apps/legal_hold/tests/Integration/MigrationTest.php.
- [X] T005 [P] Define session, mutation CSRF, private caching and status mapping in apps/legal_hold/lib/Controller/BaseController.php with hidden and missing resources indistinguishable.
- [X] T006 Implement transactional revision checks, expiring job leases, checkpoint recovery and cancellation in apps/legal_hold/lib/Db/WorkQueue.php. Exercise competing workers in apps/legal_hold/tests/Unit/WorkQueueTest.php.
- [X] T007 Implement sink readiness gate, immutable chronological append, transactional outbox, redacted denials and stream intent/completion/interruption in apps/legal_hold/lib/Service/Audit.php per [data-model.md](data-model.md) `Event.Immutable ID`, `Event.case sequence`, `Event.UTC time`, `Event.actor or service plus initiator`, `Event.subject`, `Event.action`, `Event.outcome`, `Event.redacted payload`, `Event.dispatch state`.
- [X] T008 Dispatch correlated CriticalActionPerformedEvent records with replay in apps/legal_hold/lib/BackgroundJob/AuditJob.php and verify sink failure, recovery and deletion survival in apps/legal_hold/tests/Integration/AuditTest.php.

**Checkpoint** Block stories until migrations, request guards, job recovery and audit delivery pass.


## Phase 3 — User Story 1 — Open a confidential case (P1, MVP)


**Goal** Delegate creation while isolating case teams and governance (FR-001–006, FR-026). **Independent test** Use quickstart.md step 1 with two owners. Verify guest access ends immediately on removal, transfer changes authority and both logs agree.


### Tests

- [X] T009 [P] [US1] Exercise settings, case, membership, transfer, log, close and delete contracts including stale writes and hidden IDs in apps/legal_hold/tests/Integration/CaseApiTest.php.
- [X] T010 [P] [US1] Cover role combinations, disabled actors, removed guests and former owners in apps/legal_hold/tests/Unit/CasePolicyTest.php.

### Implementation

- [X] T011 [P] [US1] Implement admin settings, delegated creation link and settings GET/PATCH in apps/legal_hold/lib/Settings/Admin.php and apps/legal_hold/lib/Controller/SettingsController.php per [data-model.md](data-model.md) `Settings.Delegated groups`, `Settings.default notified or silent`, `Settings.notice template`, `Settings.positive reminder days`, `Settings.lifetime days`, `Settings.Admin network approvals`.
- [X] T012 [P] [US1] Implement current governance, visibility, operational and closed-case checks for controllers and jobs in apps/legal_hold/lib/Service/CasePolicy.php.
- [X] T013 [US1] Implement scoped lists, creation, atomic membership and eligible transfers in apps/legal_hold/lib/Service/CaseService.php per [data-model.md](data-model.md) `Case.name`, `Case.matter number`, `Case.description`, `Case.creator`, `Case.owner`, `Case.default type`, `Case.notice text`, `Case.created`, `Case.closed`, `Case.revision` and per [data-model.md](data-model.md) `Member.case`, `Member.local UID`, `Member.added time`.
- [X] T014 [US1] Implement read-only closure, pending work cancellation and explicit closed deletion retaining audit in apps/legal_hold/lib/Service/CaseLifecycle.php.
- [X] T015 [US1] Expose governance, summaries, details and cursor log routes in apps/legal_hold/lib/Controller/CaseController.php and admin listing in apps/legal_hold/lib/Command/Cases.php.
- [X] T016 [US1] Build delegated settings and case creation, invited guest navigation, team controls, log and historical state in apps/legal_hold/src/views/Settings.vue and apps/legal_hold/src/views/Cases.vue.

## Phase 4 — User Story 2 — Preserve and release evidence (P1)


**Goal** Protect home files immediately and coordinate private notices (FR-007–013, remaining FR-002). **Independent test** Run quickstart.md steps 2–3 with two holds and a control. Recover every prior digest, observe no silent indicators and verify cleanup only after final release.


### Tests

- [X] T017 [P] [US2] Test disabled lookup, batch idempotence, mode switches, recipient-only POST, inert GET, channel failures and calendar reminders in apps/legal_hold/tests/Integration/PlacementApiTest.php.
- [ ] T018 [P] [US2] Test open handles across placement, shared and public DAV, embedded writes, recursive moves, excluded mounts, capture failure and silent visibility against controls in apps/legal_hold/tests/Integration/PreservationTest.php.
- [ ] T019 [P] [US2] Test concurrent closure, re-add, cleanup races and distinct byte totals in apps/legal_hold/tests/Unit/ProtectionTest.php.

### Implementation

- [X] T020 [US2] Implement ordered owner then case locks, roster retries, overlapping transitions and frozen closure roster in apps/legal_hold/lib/Service/Protection.php per [data-model.md](data-model.md) `Account.UID`, `Account.protection epoch`, `Account.cleanup due` and per [data-model.md](data-model.md) `Placement.Case`, `Placement.UID`, `Placement.generation`, `Placement.start`, `Placement.end`, `Placement.reason`, `Placement.mode`, `Placement.notice revision`, `Placement.current slot`.
- [X] T021 [P] [US2] Implement verified immutable IAppData streaming, operation deduplication, active placement links and confirmed mutation outcomes in apps/legal_hold/lib/Storage/CaptureStore.php per [data-model.md](data-model.md) `Capture.Owner`, `Capture.storage identity`, `Capture.file ID`, `Capture.operation ID`, `Capture.sequence`, `Capture.original path`, `Capture.reason`, `Capture.time`, `Capture.size`, `Capture.SHA-256`, `Capture.private blob key`, `Capture.metadata`, `Capture.mutation outcome`.
- [X] T022 [P] [US2] Expose optional physical home protection query in lib/unstable/Files/ProtectionEvent.php and restricted computed manager filter in apps/legal_hold/lib/Listener/ProtectionListener.php. Preserve normal behavior without listeners and block deletion on uncertainty.
- [X] T023 [US2] Install BeforeFileSystemSetupEvent wrapper outside trash interception in apps/legal_hold/lib/Listener/StorageListener.php and apps/legal_hold/lib/Storage/HomeWrapper.php. Resolve shared owners, stage writable handles, guard truncate/write, replacement copy/rename, cross-storage moves, trash and recursive unlink before mutation. Abort safely on any descendant failure.
- [X] T024 [P] [US2] Protect pre-hold single/bulk purge and both expiry paths under lock in apps/files_trashbin/lib/Trashbin.php and cover controls in apps/files_trashbin/tests/TrashbinTest.php.
- [X] T025 [P] [US2] Guard expire and expireOlderThanMaxForUser at removal in apps/files_versions/lib/Storage.php and test protected and ordinary expiry in apps/files_versions/tests/StorageTest.php.
- [X] T026 [P] [US2] Queue personal notification and mail on commit, authorize acknowledgement and invalidate obsolete revisions in apps/legal_hold/lib/Service/NoticeService.php and apps/legal_hold/lib/Notification/Notifier.php per [data-model.md](data-model.md) `Notice.Placement`, `Notice.revision`, `Notice.recipient`, `Notice.text snapshot`, `Notice.issued`, `Notice.acknowledged`, `Notice.next due`, `Notice.channel`, `Notice.sent time`, `Notice.error`.
- [X] T027 [US2] Schedule immediate dispatch and independent reminder clocks with duplicate suppression in apps/legal_hold/lib/BackgroundJob/NoticeJob.php. Recheck placement before each send.
- [X] T028 [US2] Wire release and reminder cancellation into apps/legal_hold/lib/Service/CaseLifecycle.php, guard disablement while held in apps/legal_hold/lib/AppInfo/Application.php and retry nightly bytes-first deletion after per-blob lock checks in apps/legal_hold/lib/BackgroundJob/CleanupJob.php.
- [X] T029 [US2] Expose disabled-inclusive UID/name/email lookup, batch placement, overrides, removal and notice confirmation in apps/legal_hold/lib/Controller/CustodianController.php. Enable placement only with protection installed.
- [X] T030 [P] [US2] Implement per-account usage in apps/legal_hold/lib/Controller/SettingsController.php and apps/legal_hold/src/views/Settings.vue plus contract outputs and unknown-case errors in apps/legal_hold/lib/Command/Custodians.php and apps/legal_hold/lib/Command/HeldAccounts.php.
- [X] T031 [P] [US2] Build roster, notice editor, mode controls, per-channel history and recipient confirmation in apps/legal_hold/src/views/Custodians.vue and apps/legal_hold/src/views/Acknowledge.vue.

## Phase 5 — User Story 3 — Find and review relevant items (P2)


**Goal** Distinguish saved matches, incomplete coverage and live evidence (FR-014–019). **Independent test** Run quickstart.md step 4. Match all 3,214 identities once, retain partial rows and verify scoped links and labels after set deletion.


### Tests

- [X] T032 [P] [US3] Exercise provider, set and rerun routes with missing sources, disabled accounts, interrupted pages and zero-hit gaps in apps/legal_hold/tests/Integration/SearchApiTest.php.
- [X] T033 [P] [US3] Test viewer, original and label contracts against revoked visibility, malformed references, path reuse, overlapping generations and deleted sets in apps/legal_hold/tests/Integration/ItemApiTest.php.

### Implementation

- [X] T034 [US3] Persist immutable inventories, coverage and checkpoint rows with rerun and independent deletion in apps/legal_hold/lib/Db/SetMapper.php per [data-model.md](data-model.md) `Set.Case`, `Set.requester`, `Set.selected placement IDs`, `Set.providers`, `Set.typed filters`, `Set.timestamps`, `Set.state`, `Set.placement`, `Set.provider`, `Set.offset`, `Set.count`, `Set.duration`, `Set.status`, `Set.reason`, `Set.reference`, `Set.selectable snapshot`, `Set.metadata errors`.
- [X] T035 [P] [US3] Adapt NCU Search registry flags for Files, Calendars and Contacts and compile supported typed comparisons, dates and indexed content to ISearchOperator in apps/legal_hold/lib/Service/ProviderAdapter.php.
- [X] T036 [P] [US3] Seed and maintain case-local custom and default assignments independent of sets in apps/legal_hold/lib/Service/Labels.php per [data-model.md](data-model.md) `Label.case`, `Label.name`, `Label.reference`, `Label.label`.
- [X] T037 [US3] Process one custodian across sources, exhaust 250-row pages until empty, commit offsets with rows and continue after truncation or account exceptions in apps/legal_hold/lib/BackgroundJob/SearchJob.php.
- [X] T038 [US3] Resolve canonical single-segment references by verified provider get/readContent, validating placement and association. Allow only matching confirmed latest home pre-delete fallback in apps/legal_hold/lib/Service/ItemResolver.php.
- [X] T039 [US3] Expose provider discovery, all/subset scope, grouped paging, coverage, rerun and deletion in apps/legal_hold/lib/Controller/SetController.php. Block live work after closure.
- [X] T040 [US3] Expose independent viewer route, detail properties, safe preview, revocation-aware attachment and scoped label edits in apps/legal_hold/lib/Controller/ItemController.php.
- [X] T041 [P] [US3] Build source-driven filters, saved inventories, coverage reasons and rerun/delete controls in apps/legal_hold/src/views/Search.vue.
- [X] T042 [P] [US3] Show stable links, current versus captured properties, versions, availability, download and review labels in apps/legal_hold/src/views/Item.vue.

## Phase 6 — User Story 4 — Produce and deliver evidence (P2)


**Goal** Produce verifiable private ZIPs and track authenticated transfers (FR-020–025). **Independent test** Run quickstart.md steps 5–6. Check 50,000 hashes, reject invalid selections before collection and verify recovery and terminal failure with controlled receivers.


### Tests

- [ ] T043 [P] [US4] Test all selection modes, line boundaries before deduplication, generic rejection, collision handling, missing originals, closure and expiry in apps/legal_hold/tests/Integration/ExportApiTest.php.
- [ ] T044 [P] [US4] Test destination CRUD, authenticated probes and delivery with three controlled receivers, approved redirects, denied routes and redaction in apps/legal_hold/tests/Integration/DestinationApiTest.php.
- [X] T045 [P] [US4] Exercise stale leases, midstream revocation, uncertain outcomes and retry deadlines with a controlled clock in apps/legal_hold/tests/Unit/DeliveryTest.php.

### Implementation

- [X] T046 [P] [US4] Batch validate exactly one tagged or whole set, checked list or pasted input per contracts/interfaces.md before production. Freeze ordered selections in apps/legal_hold/lib/Service/Selection.php per [data-model.md](data-model.md) `Export.Case`, `Export.requester`, `Export.status`, `Export.total`, `Export.processed`, `Export.log cutoff`, `Export.private key`, `Export.completion`, `Export.expiry`, `Export.placement`, `Export.reference`, `Export.native path`, `Export.metadata`, `Export.digest`, `Export.labels`, `Export.collection outcome`.
- [X] T047 [P] [US4] Implement scoped destination CRUD with ICrypto and write-only secrets in apps/legal_hold/lib/Service/Destinations.php per [data-model.md](data-model.md) `Destination.Case`, `Destination.name`, `Destination.type`, `Destination.URL`, `Destination.on-premises flag`, `Destination.encrypted credential bundle`, `Destination.revision`.
- [X] T048 [P] [US4] Enforce approved HTTPS scopes, connection-time address pinning, internal approvals, manual hop limits, credential boundaries and safe response excerpts in apps/legal_hold/lib/Service/DestinationClient.php following contracts/interfaces.md.
- [X] T049 [US4] Stream resolver bytes to capacity-checked private staging, compare source revisions, retry changed reads, checkpoint progress and audit each digest in apps/legal_hold/lib/BackgroundJob/ExportJob.php.
- [X] T050 [US4] Build traversal-safe collision-free natives, exact loadfile.csv and cutoff caselog.csv per contracts/interfaces.md in apps/legal_hold/lib/Service/Archive.php. Verify before private publication, block gaps and clean staging on every exit.
- [X] T051 [US4] Implement status and download routes with whole-selection revalidation, chunk cancellation and deadline checks in apps/legal_hold/lib/Controller/ExportController.php. Sweep abandoned runs and expired or deleted ZIPs in apps/legal_hold/lib/BackgroundJob/ArchiveCleanupJob.php.
- [X] T052 [US4] Implement authenticated WebDAV PROPFIND/PUT, regional signed S3 HEAD/PUT and workspace bearer GET/PUT in apps/legal_hold/lib/Service/Receivers.php using only DestinationClient.
- [X] T053 [US4] Implement same-case upload, attempt history, reconciliation by export ID, bounded exponential retries and cancellation on scope, destination or archive changes in apps/legal_hold/lib/BackgroundJob/DeliveryJob.php per [data-model.md](data-model.md) `Delivery.Export`, `Delivery.destination revision`, `Delivery.requester`, `Delivery.state`, `Delivery.first failure`, `Delivery.next due`, `Delivery.numbered attempts`, `Delivery.time`, `Delivery.HTTP status`, `Delivery.safe excerpt`, `Delivery.outcome`.
- [X] T054 [US4] Expose destination management, test and deliver routes in apps/legal_hold/lib/Controller/DestinationController.php and include sanitized history in apps/legal_hold/lib/Controller/ExportController.php.
- [X] T055 [P] [US4] Build selection, progress, gaps, expiry, download, delivery and attempt display in apps/legal_hold/src/views/Exports.vue.
- [X] T056 [P] [US4] Build destination forms and authenticated connection results without credential echo in apps/legal_hold/src/views/Destinations.vue.

## Phase 7 — Polish and cross-cutting concerns

- [X] T057 [P] Implement only FR-027 opted-in aggregates in apps/legal_hold/lib/Service/Survey.php and verify disabled collection and identifier exclusion in apps/legal_hold/tests/Unit/SurveyTest.php.
- [ ] T058 [P] Reconcile all FR-026 actions, automated actors, interruptions, exported cutoff and post-deletion audit by event ID in apps/legal_hold/tests/Integration/AuditTest.php.
- [X] T059 Run build, Vitest, SQLite and PostgreSQL suites from specs/001-legal-hold-ediscovery/quickstart.md on disposable checkouts plus trash and versions consumer tests. Verify autoload maps with build/autoloaderchecker.sh.
- [ ] T060 Require installed companion retention integration against lib/unstable/Files/ProtectionEvent.php before shipping. Verify pre-delete exclusion, immutable designation, ordinary controls and resumed expiry in apps/legal_hold/tests/Integration/RetentionTest.php.
- [ ] T061 Execute specs/001-legal-hold-ediscovery/quickstart.md end to end with independent human live validation, compatible receivers and bounded-memory measurements. Record SC-001–005 results and beta SC-006 completion and clarity scores against the stated thresholds.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish.

US2 uses US1 policy and lifecycle. US3 needs placement generations and verified captures. US4 reuses sets, labels and the item resolver. Use seeded prerequisites for each independent test. Within each story run contract tests first, confirm failure, implement in listed order and pass the independent test before advancing. Register routes, commands and jobs with their implementing tasks.

### Parallel examples

| Story | Concurrent work after prerequisites |
|---|---|
| US1 | T009 and T010 cover HTTP and policy separately. |
| US2 | After T023, run T024 and T025 on the two expiry consumers alongside T026 on notices. |
| US3 | After T034, run T035 and T036 on providers and labels. |
| US4 | After T043–T045, run T046–T048 on selection, credentials and transport. |

## Implementation Strategy

Review T001–T016 as the confidential-case MVP. Discuss the storage and retention design with maintainers before implementation. Deliver each subsequent story in focused reviews, separating storage consumers and receiver adapters where useful. Keep the app disabled by default and withhold release until preservation, confidentiality, audit and external integration checks pass together.

## Implementation and validation notes

The app uses shared indexed records and an independent event journal. One scheduled worker coordinates search, export, delivery, reminder and cleanup services. CaseService owns closure and deletion. Audit handles both append and replay. The companion expiry hook is optional for server installations without Legal Hold.

The live disposable instance retained the exact bytes before an authenticated WebDAV overwrite and delete. All four captures from WebDAV and direct filesystem operations matched their recorded SHA-256 values. A one-item ZIP passed integrity checks and contained the native file, loadfile.csv and caselog.csv. Enable admin_audit and allow INFO events for that app through log.condition.apps before exercising case operations.

Open test tasks have partial coverage. Remaining scenarios include shared and embedded writes, concurrent cleanup, archive expiry and closure paths, and full event-by-event audit reconciliation. The destination tests substitute the HTTP client. The retention test exercises the server hook without an installed companion. Neither test establishes external compatibility. Full-scale memory measurements, independent live review and beta scores remain release gates.

The production build, frontend lint, eight Vue tests, autoload check, trash and versions tests passed. The app suite passed 25 tests on both databases. SQLite ran 211 assertions. PostgreSQL ran 197 before the final selection and redirect assertions were added.
