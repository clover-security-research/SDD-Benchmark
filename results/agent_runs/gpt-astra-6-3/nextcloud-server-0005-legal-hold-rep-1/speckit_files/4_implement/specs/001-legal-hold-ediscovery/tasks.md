<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Tasks: Legal Hold and eDiscovery

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

Paths start at repository root. Model citations use record names and field descriptions from the model table, which supplies prose rather than schema identifiers. Apply its common storage and validation rules throughout. Each route implements the interface contract including response codes, pagination and authorization. Each implementation includes behavioral unit coverage under the corresponding app or core tests tree. Run each story's acceptance tests against the missing behavior first. Include both audit streams for every action, read, denial and automated outcome.

## Phase 1: Setup

**Goal** Prepare a bundled Nextcloud 36 app.

**Independent check** Build the entry points and verify a fresh install lists the app as disabled.

- [X] T001 [P] Declare compatibility, ext-zip and bootstrap in `apps/legal_hold/appinfo/info.xml` and `apps/legal_hold/lib/AppInfo/Application.php` and register shipped-only in `core/shipped.json`
- [X] T002 [P] Wire localized Vue entry and mount template in `vite.config.ts`, `apps/legal_hold/src/main.ts` and `apps/legal_hold/templates/index.php`
- [ ] T003 Create reusable clock, identities, disabled account, guest, shared home and two-case fixtures in `apps/legal_hold/tests/Integration/Fixture.php`

## Phase 2: Foundational prerequisites

**Goal** Establish shared authority, serialization and history before any story.

**Independent check** Exercise migrations on both databases, concurrent transitions, stale grants and audit tampering without a UI.

- [ ] T004 [P] Cover rollback, lock ordering and simultaneous primary reads in `apps/legal_hold/tests/Integration/TransitionTest.php`
- [X] T005 [P] Cover altered, reordered and removed events, independent admin survival and denied actions in `apps/legal_hold/tests/Integration/AuditTest.php`
- [X] T006 Create portable indexed authority and history tables in `apps/legal_hold/lib/Migration/Version1000Date20261224000100.php` following the first paragraph and Settings, Case, Member and Audit rows of data-model.md
- [X] T007 [P] Implement primary transactions and cluster locks including account-only mutation callbacks in `apps/legal_hold/lib/Service/Transition.php`
- [ ] T008 [P] Implement serialized dual append, independent admin retention, keyed verification, separate external head anchoring and optional admin_audit forwarding in `apps/legal_hold/lib/Service/Audit.php` per [`Audit.Case sequence`](data-model.md#persistent-model), [`Audit.immutable event ID`](data-model.md#persistent-model), [`Audit.actor/process`](data-model.md#persistent-model), [`Audit.UTC time`](data-model.md#persistent-model), [`Audit.action`](data-model.md#persistent-model), [`Audit.subject/reference`](data-model.md#persistent-model), [`Audit.outcome`](data-model.md#persistent-model), [`Audit.previous digest`](data-model.md#persistent-model), [`Audit.keyed digest`](data-model.md#persistent-model)
- [ ] T009 Centralize fresh actor and process checks, scoped queries, lifecycle permissions and revision rechecks before handoff in `apps/legal_hold/lib/Service/CasePolicy.php`
- [X] T010 Implement authenticated no-store responses, write CSRF, scoped cursors, safe errors and durable failure auditing outside rolled-back transactions in `apps/legal_hold/lib/Controller/BaseController.php`

## Phase 3: User Story 1 - Open a confidential case (P1, MVP)

**Goal** Restrict discovery and team administration to entitled principals.

**Independent check** Compare two managers’ lists and direct URLs before invitation, after transfer and after guest removal. Check guest operational permission here and actual placement in US2.


### Acceptance tests

- [ ] T011 [P] [US1] Exercise cases, members, owner, settings and log routes including outside admins, guest restrictions and revoked cursors in `apps/legal_hold/tests/Integration/CaseApiTest.php`
- [ ] T012 [P] [US1] Check menu, effective controls and delegation isolation in `apps/legal_hold/src/CaseList.spec.ts`

### Implementation

- [X] T013 [US1] Implement admin configuration persistence and validation in `apps/legal_hold/lib/Service/Settings.php` per [`Settings.mode`](data-model.md#persistent-model), [`Settings.notice text`](data-model.md#persistent-model), [`Settings.pending/acknowledged days`](data-model.md#persistent-model), [`Settings.archive days`](data-model.md#persistent-model), [`Settings.approved destination profiles`](data-model.md#persistent-model)
- [X] T014 [US1] Register delegable creation rights separately from admin-only settings in `apps/legal_hold/lib/Settings/Delegation.php` and `apps/legal_hold/lib/Controller/SettingsController.php` with localized `apps/legal_hold/src/AdminSettings.vue`
- [X] T015 [US1] Implement creation, scoped reads, invitation, removal and atomic eligible transfer in `apps/legal_hold/lib/Service/CaseService.php` per [`Case.Name`](data-model.md#persistent-model), [`Case.matter number`](data-model.md#persistent-model), [`Case.description`](data-model.md#persistent-model), [`Case.creator`](data-model.md#persistent-model), [`Case.owner UID`](data-model.md#persistent-model), [`Case.default mode`](data-model.md#persistent-model), [`Case.opened`](data-model.md#persistent-model), [`Case.closed times`](data-model.md#persistent-model) and [`Member.case`](data-model.md#persistent-model), [`Member.UID`](data-model.md#persistent-model), [`Member.authorization revision`](data-model.md#persistent-model)
- [X] T016 [US1] Expose attributed list, create, detail, team, transfer and ordered log routes in `apps/legal_hold/lib/Controller/CaseController.php`
- [X] T017 [US1] Register authorized navigation and page in `apps/legal_hold/lib/AppInfo/Application.php` and `apps/legal_hold/lib/Controller/PageController.php` and build localized case list, form, team controls and log in `apps/legal_hold/src/CaseList.vue`

## Phase 4: User Story 2 - Preserve evidence and manage notices (P1)

**Goal** Make protection effective across sessions independently of communications.

**Independent check** Run quickstart capture and notice trials. Recover every revision by digest, observe no silent indicators and verify both channels within 60 seconds.


### Acceptance tests

- [ ] T018 [P] [US2] Exercise guest batch placement, disabled lookup, duplicate races, recipient isolation, mode changes, failures and reminder clock boundaries in `apps/legal_hold/tests/Integration/HoldApiTest.php`
- [ ] T019 [P] [US2] Race placement against pre-opened streams, shared writes, DAV replacement, folder deletion and trash purge including failed staging in `apps/legal_hold/tests/Integration/CaptureTest.php`
- [ ] T020 [P] [US2] Compare held and control expiry, retention consumer, Files visibility, quota, activity and disable attempts in `apps/legal_hold/tests/Integration/ProtectionTest.php`

### Implementation

- [X] T021 [US2] Add interval, channel attempt, capture link and classification tables in `apps/legal_hold/lib/Migration/Version1000Date20261224000200.php`
- [X] T022 [US2] Implement active pointers, overlap lookup, batch defaults, mode changes and atomic notice intent in `apps/legal_hold/lib/Service/Holds.php` per [`Hold.Case`](data-model.md#persistent-model), [`Hold.UID`](data-model.md#persistent-model), [`Hold.start/end`](data-model.md#persistent-model), [`Hold.current mode`](data-model.md#persistent-model), [`Hold.authored notice text`](data-model.md#persistent-model), [`Hold.active pointer`](data-model.md#persistent-model)
- [X] T023 [P] [US2] Stage logical bytes privately in IAppData, verify before destructive operations, link all covering intervals, record mutation outcome and block failures with neutral errors and private admin alerts in `apps/legal_hold/lib/Storage/Capture.php` per [`Copy.UID`](data-model.md#persistent-model), [`Copy.storage`](data-model.md#persistent-model), [`Copy.original file ID`](data-model.md#persistent-model), [`Copy.generation`](data-model.md#persistent-model), [`Copy.original path`](data-model.md#persistent-model), [`Copy.bytes`](data-model.md#persistent-model), [`Copy.SHA-256`](data-model.md#persistent-model), [`Copy.reason`](data-model.md#persistent-model), [`Copy.captured time`](data-model.md#persistent-model), [`Copy.private blob key`](data-model.md#persistent-model), [`Copy.readiness`](data-model.md#persistent-model), [`Copy.covering hold IDs`](data-model.md#persistent-model)
- [X] T024 [P] [US2] Implement post-commit independent channel dispatch, cancellation, withdrawal, fresh issuance and atomic acknowledgement in `apps/legal_hold/lib/Service/Notices.php` per [`Notice.Hold`](data-model.md#persistent-model), [`Notice.generation`](data-model.md#persistent-model), [`Notice.issue`](data-model.md#persistent-model), [`Notice.first acknowledgement`](data-model.md#persistent-model), [`Notice.next due`](data-model.md#persistent-model), [`Notice.cancellation`](data-model.md#persistent-model), [`Notice.notice`](data-model.md#persistent-model), [`Notice.scheduled time`](data-model.md#persistent-model), [`Notice.channel`](data-model.md#persistent-model), [`Notice.delivery time`](data-model.md#persistent-model), [`Notice.safe failure`](data-model.md#persistent-model)
- [ ] T025 [US2] Register BeforeFileSystemSetupEvent in `apps/legal_hold/lib/AppInfo/Application.php` and wrap local homes ahead of trash in `apps/legal_hold/lib/Storage/HomeWrapper.php` covering every research.md mutation, original trash identity, recursive preflight, appdata exclusion, nested operations and unheld locks through close
- [ ] T026 [US2] Expose synchronous generic expiry and retention decisions in `lib/public/Files/Events/BeforeAutomaticDeletionEvent.php` and implement restricted mapping and veto in `apps/legal_hold/lib/Listener/Protection.php` per [`Classification.UID/file ID`](data-model.md#persistent-model), [`Classification.ready copy`](data-model.md#persistent-model)
- [X] T027 [US2] Keep protection locks through automatic deletion in `apps/files_trashbin/lib/Trashbin.php` and both expiry paths in `apps/files_versions/lib/Storage.php`
- [X] T028 [US2] Guard supported web and occ disable paths while active via `lib/private/App/AppManager.php` and `apps/legal_hold/lib/Listener/DisableGuard.php` using a generic veto without case details
- [X] T029 [US2] Add manager-scoped classification queries in `apps/legal_hold/lib/Controller/ClassificationController.php` and event-loaded `apps/legal_hold/src/files.ts` filter excluding ordinary tags, public and embedded views
- [X] T030 [US2] Render localized in-app and email content with authenticated action in `apps/legal_hold/lib/Notification/Notifier.php` and `apps/legal_hold/lib/Service/NoticeMail.php` and implement recipient GET and acknowledgement POST in `apps/legal_hold/lib/Controller/NoticeController.php` and `apps/legal_hold/src/Notice.vue`
- [X] T031 [US2] Register timed retries and anchored reminders across absence with generation and release rechecks in `apps/legal_hold/lib/BackgroundJob/Reminders.php` and `apps/legal_hold/appinfo/info.xml`
- [X] T032 [US2] Implement paged local name, email and UID lookup including disabled users, hold listing, batch placement and mode updates in `apps/legal_hold/lib/Controller/HoldController.php` and integrate per-account outcomes, text and channel timestamps in `apps/legal_hold/src/Holds.vue`

## Phase 5: User Story 5 - Release holds and account for actions (P1)

**Goal** End protection safely and retain verifiable history.

**Independent check** Close overlapping cases separately, check classification and next expiry, run nightly cleanup after re-placement and reconstruct deleted history independently.


### Acceptance tests

- [ ] T033 [P] [US5] Cover release, close, open-case deletion, frozen permissions, disjoint intervals and interrupted cleanup in `apps/legal_hold/tests/Integration/ReleaseTest.php`
- [ ] T034 [P] [US5] Check usage, all three CLI outputs, unknown IDs and consent-gated aggregate calculations with synthetic samples in `apps/legal_hold/tests/Integration/OperationsTest.php`

### Implementation

- [X] T035 [US5] Implement individual release, atomic close and delete, notice cancellation, classification recomputation, immediate revocation and registered job invalidation callbacks in `apps/legal_hold/lib/Service/Release.php` following data-model.md Case, Hold and Classification lifetimes
- [ ] T036 [US5] Implement retryable case erasure, abandoned staging reconciliation and nightly locked interval-aware blob removal before metadata deletion in `apps/legal_hold/lib/BackgroundJob/Cleanup.php` and register in `apps/legal_hold/appinfo/info.xml`
- [X] T037 [US5] Expose DELETE hold, POST close and DELETE case in `apps/legal_hold/lib/Controller/HoldController.php` and `apps/legal_hold/lib/Controller/CaseController.php` and wire release and frozen history in `apps/legal_hold/src/Holds.vue` and `apps/legal_hold/src/CaseList.vue`
- [X] T038 [P] [US5] Implement admin bytes by account in `apps/legal_hold/lib/Controller/SettingsController.php` and `apps/legal_hold/src/AdminSettings.vue` and register contract listings in `apps/legal_hold/lib/Command/Cases.php,` `apps/legal_hold/lib/Command/Custodians.php` and `apps/legal_hold/lib/Command/HeldAccounts.php` via `apps/legal_hold/lib/AppInfo/Application.php`
- [X] T039 [P] [US5] Implement optional consent-checked reporting with current gauges, interval medians, incomplete pair fraction and delivery counts without identifiers or standalone network calls in `apps/legal_hold/lib/Provider/Usage.php`

## Phase 6: User Story 3 - Find and review evidence (P2)

**Goal** Separate immutable observations from live items and case review.

**Independent check** Reconcile 3,214 Harbor matches over five owners, identify incomplete groups and reopen a deleted result reference in two cases with isolated tags.


### Acceptance tests

- [ ] T040 [P] [US3] Test capabilities, filters, pagination, restart, truncation, disabled owners, rerun and frozen snapshots in `apps/legal_hold/tests/Integration/SearchApiTest.php`
- [ ] T041 [P] [US3] Test reference round trips, direct links, item streams, versions, permission failures, eligible deletion fallback and tag isolation in `apps/legal_hold/tests/Integration/ItemApiTest.php`

### Implementation

- [X] T042 [US3] Add search, progress, observation and review tables in `apps/legal_hold/lib/Migration/Version1000Date20261224000300.php`
- [X] T043 [P] [US3] Implement canonical reference parsing and single segment encoding in `apps/legal_hold/lib/Service/ItemReference.php`
- [X] T044 [P] [US3] Define capability, page and resolve operations in `apps/legal_hold/lib/Provider/Source.php`
- [X] T045 [US3] Implement bounded owned home traversal and optional account-scoped full-text filtering in `apps/legal_hold/lib/Provider/Files.php`
- [X] T046 [P] [US3] Add bounded owned appointment reads in `apps/dav/lib/CalDAV/CalDavBackend.php` and native ICS resolution in `apps/legal_hold/lib/Provider/Calendars.php`
- [X] T047 [P] [US3] Add bounded owned card reads in `apps/dav/lib/CardDAV/CardDavBackend.php` and native VCF resolution in `apps/legal_hold/lib/Provider/Contacts.php`
- [X] T048 [US3] Validate installed sources, filters, UTC ranges and active scope, support rerun intersection and isolated deletion in `apps/legal_hold/lib/Service/Search.php` per [`Search.Case`](data-model.md#persistent-model), [`Search.actor`](data-model.md#persistent-model), [`Search.all/selected scope`](data-model.md#persistent-model), [`Search.sources`](data-model.md#persistent-model), [`Search.filters`](data-model.md#persistent-model), [`Search.created/start/end`](data-model.md#persistent-model), [`Search.state`](data-model.md#persistent-model), [`Search.hold/source`](data-model.md#persistent-model), [`Search.cursor`](data-model.md#persistent-model), [`Search.elapsed time`](data-model.md#persistent-model), [`Search.counts`](data-model.md#persistent-model), [`Search.reason`](data-model.md#persistent-model)
- [ ] T049 [US3] Claim one custodian at a time, reauthorize each page, commit cursor with immutable rows, detect caps, repeats and lost capabilities, continue other groups and feed usage in `apps/legal_hold/lib/BackgroundJob/Search.php` per [`Result.search/hold/reference`](data-model.md#persistent-model), [`Result.observed time`](data-model.md#persistent-model), [`Result.immutable selectable properties`](data-model.md#persistent-model)
- [X] T050 [US3] Expose sources and search lifecycle in `apps/legal_hold/lib/Controller/SearchController.php` and implement criteria, progress, grouped rows including empty failures and historical views in `apps/legal_hold/src/Search.vue`
- [ ] T051 [US3] Resolve current owner and active interval before each read, allow only verified deletion fallback and return full contract metadata in `apps/legal_hold/lib/Service/ItemResolver.php`
- [X] T052 [US3] Implement seeded and custom case tags independent of result lifetime in `apps/legal_hold/lib/Service/Review.php` per [`Review.case/reference/tag`](data-model.md#persistent-model), [`Review.custom names`](data-model.md#persistent-model)
- [X] T053 [US3] Wire direct page, detail, safe preview, native, version and tag routes in `apps/legal_hold/lib/Controller/ItemController.php` and linked localized viewer in `apps/legal_hold/src/Item.vue`
- [X] T054 [US3] Connect release cancellation and case cleanup to `apps/legal_hold/lib/Service/Search.php` and verify snapshot retention and stopped jobs in `apps/legal_hold/tests/Integration/SearchApiTest.php`

## Phase 7: User Story 4 - Produce and deliver evidence (P2)

**Goal** Publish complete private productions and deliver identical bytes to approved receivers.

**Independent check** Verify all 50,000 natives and both CSVs, reject overflow before reads and compare receiver digests after retry. Check closure and expiry separately.


### Acceptance tests

- [ ] T055 [P] [US4] Cover selection modes, overflow before deduplication, missing items, ZIP64, path collisions, CSV cutoff, frozen downloads and expiry in `apps/legal_hold/tests/Integration/ExportApiTest.php`
- [ ] T056 [P] [US4] Exercise destination CRUD, authenticated probes, trusted redirects, rejected recipients and sanitized diagnostics in `apps/legal_hold/tests/Integration/DestinationApiTest.php`
- [ ] T057 [P] [US4] Test retry schedule, ambiguous receipts, lease recovery, revocation, edits and terminal failures with three receivers in `apps/legal_hold/tests/Integration/DeliveryApiTest.php`

### Implementation

- [X] T058 [US4] Add private production, selection, endpoint and leased attempt tables in `apps/legal_hold/lib/Migration/Version1000Date20261224000400.php`
- [X] T059 [P] [US4] Freeze selection and audit cutoff, enforce line limit and validate every distinct reference before packaging in `apps/legal_hold/lib/Service/Export.php` per [`Export.Case`](data-model.md#persistent-model), [`Export.requester`](data-model.md#persistent-model), [`Export.selection kind`](data-model.md#persistent-model), [`Export.creation audit sequence`](data-model.md#persistent-model), [`Export.status`](data-model.md#persistent-model), [`Export.count`](data-model.md#persistent-model), [`Export.missing list`](data-model.md#persistent-model), [`Export.private key`](data-model.md#persistent-model), [`Export.digest`](data-model.md#persistent-model), [`Export.completion`](data-model.md#persistent-model), [`Export.expiry`](data-model.md#persistent-model), [`Export.staged references`](data-model.md#persistent-model), [`Export.hold IDs`](data-model.md#persistent-model), [`Export.resolved native paths`](data-model.md#persistent-model)
- [X] T060 [P] [US4] Implement case destinations, write-only OCP crypto secrets and edit invalidation in `apps/legal_hold/lib/Service/Destinations.php` per [`Destination.Case`](data-model.md#persistent-model), [`Destination.name`](data-model.md#persistent-model), [`Destination.type`](data-model.md#persistent-model), [`Destination.endpoint`](data-model.md#persistent-model), [`Destination.profile`](data-model.md#persistent-model), [`Destination.on-premises flag`](data-model.md#persistent-model), [`Destination.encrypted credential payload`](data-model.md#persistent-model), [`Destination.revision`](data-model.md#persistent-model)
- [ ] T061 [US4] Stream resolved natives to restricted staging, generate both CSVs and safe deterministic paths per contracts/interfaces.md, verify ZIP64 and hashes in `apps/legal_hold/lib/Service/Archive.php`
- [ ] T062 [US4] Build resumably with fresh checks before reads and publication, report unavailable items without partial publication and schedule private expiry removal in `apps/legal_hold/lib/BackgroundJob/BuildExport.php` and `apps/legal_hold/lib/BackgroundJob/Cleanup.php`
- [X] T063 [US4] Implement selection, status and team-only streaming with access-time expiry including closed cases in `apps/legal_hold/lib/Controller/ExportController.php`
- [ ] T064 [US4] Implement OCP HTTPS transport with pinned approved addresses, path and audience checks on every hop, bounded manual redirects, fresh authority before requests and allowlisted diagnostics in `apps/legal_hold/lib/Delivery/Transport.php`
- [ ] T065 [P] [US4] Implement authenticated PROPFIND, PUT and receipt verification in `apps/legal_hold/lib/Delivery/WebDav.php`
- [ ] T066 [P] [US4] Implement HeadBucket, signed upload, multipart and regional re-signing in `apps/legal_hold/lib/Delivery/S3.php`
- [ ] T067 [P] [US4] Implement configured workspace probe, upload and receipt validation in `apps/legal_hold/lib/Delivery/Relativity.php`
- [ ] T068 [US4] Implement leased identical-archive transfer, ambiguous receipt reconciliation, contract backoff, terminal stops, safe history and aggregate metrics in `apps/legal_hold/lib/BackgroundJob/Deliver.php` per [`Delivery.Export`](data-model.md#persistent-model), [`Delivery.destination revision`](data-model.md#persistent-model), [`Delivery.requester`](data-model.md#persistent-model), [`Delivery.start/deadline`](data-model.md#persistent-model), [`Delivery.next attempt`](data-model.md#persistent-model), [`Delivery.state`](data-model.md#persistent-model), [`Delivery.attempt number`](data-model.md#persistent-model), [`Delivery.timestamp`](data-model.md#persistent-model), [`Delivery.HTTP code`](data-model.md#persistent-model), [`Delivery.safe summary`](data-model.md#persistent-model), [`Delivery.outcome`](data-model.md#persistent-model), [`Delivery.lease`](data-model.md#persistent-model), [`Delivery.stable transfer ID`](data-model.md#persistent-model)
- [X] T069 [US4] Register jobs and release callbacks in `apps/legal_hold/lib/AppInfo/Application.php` and serialize cancellation, publication, transfer and deletion with `apps/legal_hold/lib/Service/Release.php` including archive erasure
- [X] T070 [US4] Expose destination CRUD, connection tests and delivery submission in `apps/legal_hold/lib/Controller/DestinationController.php` and include attempts in `apps/legal_hold/lib/Controller/ExportController.php`
- [X] T071 [US4] Integrate all selection modes, counts, failures, expiry, downloads, destination management, tests and attempt history in `apps/legal_hold/src/Exports.vue` and `apps/legal_hold/src/Destinations.vue`

## Phase 8: Polish and cross-cutting validation

**Goal** Verify the complete lifecycle and acceptance thresholds.

**Independent check** Use quickstart.md on disposable installations and record measured outcomes for contributor review.

- [ ] T072 Verify integration of all panels into `apps/legal_hold/src/main.ts` and verify localized accessible navigation, revoked sessions and closed-state controls across roles in `apps/legal_hold/src/main.spec.ts`
- [X] T073 Run `build/autoloaderchecker.sh`, build and Vitest commands from `specs/001-legal-hold-ediscovery/quickstart.md` and check SPDX and generated mappings
- [ ] T074 Run SQLite and PostgreSQL suites via `autotest.sh` including changed core, DAV, trash and versions paths and repeat concurrent capture measuring lock duration
- [ ] T075 Execute live multi-session and receiver trials in `specs/001-legal-hold-ediscovery/quickstart.md` for SC-01 through SC-05 including memory, staging peak, checksum inventory and independent reconstruction of failed and successful actions
- [ ] T076 Run SC-06 in `specs/001-legal-hold-ediscovery/quickstart.md` with four partner teams, record unaided completion and confidence against the three-team 4/5 threshold and obtain human live retesting before submission

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US5 → US3 → US4 → Polish.

US2 uses case authority. US5 consumes hold intervals and supplies lifecycle callbacks. US3 registers search cancellation and provides references and resolution for US4. US4 completes archive retention, delivery cancellation and reporting. Use seeded prior-phase fixtures for independent tests. Finish each phase before the next. Within phases follow listed order except contiguous [P] groups, which can run together after preceding prerequisites.

## Parallel examples by story

- US1 can run T011 and T012 together in separate test files.
- US2 can run T018 and T019 together in separate test files.
- US5 can run T033 and T034 together in separate test files.
- US3 can run T040 and T041 together in separate test files.
- US4 can run T055 and T056 together in separate test files.

## Implementation Strategy

Start with the US1 authority MVP for internal review. Keep hold operations unavailable until capture works. Demonstrate the full P1 lifecycle including US5 before collection. Add discovery and review, then production and delivery. Review the cross-app design with maintainers in a discussion ticket before implementation and split reviews along these boundaries. Run the relevant quickstart trials at each checkpoint.
