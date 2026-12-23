---
description: "Task list for Legal Hold and eDiscovery"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/ocs-api.md](contracts/ocs-api.md), [quickstart.md](quickstart.md)

**Tests**: Include automated unit/integration and UI behavior tests because the specification and quickstart require coverage of access control, preservation, search, export, and delivery behavior. Validate runtime behavior on a live Nextcloud 36 instance as described in `quickstart.md`.

**Organization**: Tasks are grouped by user story to support incremental implementation and acceptance.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches a different file and has no incomplete-task dependency.
- **[Story]**: User story label for traceability to `spec.md`.
- Every task names its implementation or validation path.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the bundled app entry points and its client/test structure.

- [X] T001 Create the bundled app manifest, OCS route registration, and app bootstrap in `apps/ediscovery/appinfo/info.xml`, `apps/ediscovery/appinfo/routes.php`, and `apps/ediscovery/lib/AppInfo/Application.php`.
- [X] T002 [P] Create the app page shell and Vue entry point in `apps/ediscovery/templates/main.php` and `apps/ediscovery/src/main.js`.
- [X] T003 [P] Add PHPUnit bootstrap/configuration and Vue test configuration in `apps/ediscovery/tests/bootstrap.php`, `apps/ediscovery/tests/phpunit.xml`, and `apps/ediscovery/tests/js/vitest.config.js` using repository test conventions.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide the app-wide authorization, configuration, migrations, and durable logging used by every story.

- [X] T004 Create the app-owned migration registration and shared schema versioning in `apps/ediscovery/lib/Migration/Version000000Date.php`.
- [X] T005 Implement centralized manager, case-member, owner, and instance-admin authorization checks in `apps/ediscovery/lib/Service/AuthorizationService.php`; expose checks for controllers, services, downloads, and jobs.
- [X] T006 Implement feature enablement, manager-group configuration, defaults, and delegated admin settings in `apps/ediscovery/lib/Settings/Admin.php` and `apps/ediscovery/lib/Service/ConfigService.php`; default the feature to disabled and reject disabling while active holds exist.
- [X] T007 Implement append-only case-log persistence and the admin-audit adapter in `apps/ediscovery/lib/Db/CaseLogMapper.php`, `apps/ediscovery/lib/Service/CaseLogService.php`, and `apps/ediscovery/lib/Service/AdminAuditService.php`; enforce the constraints cited in `data-model.md` for CaseLog.actor_uid, CaseLog.action, CaseLog.subject_type, CaseLog.subject_reference, CaseLog.created_at, CaseLog.details_json, and CaseLog.schema_version.
- [X] T008 Implement shared idempotent queued-job status and registration helpers in `apps/ediscovery/lib/Service/JobService.php` and `apps/ediscovery/lib/AppInfo/Application.php`.

**Checkpoint**: Shared access checks, feature settings, migrations, and case logging are ready before story work.

---

## Phase 3: User Story 1 - Open a case and build its team (Priority: P1) 🎯 MVP

**Goal**: Create private cases with an owner and case team, and allow administrators to configure and inspect eDiscovery.

**Independent Test**: Create a case, add regular and guest accounts, verify owner/member visibility and unrelated-user denial, transfer ownership, and inspect admin configuration and case/storage summaries.

### Tests for User Story 1

- [X] T009 [US1] Add integration coverage for case creation, member add/remove, owner transfer, manager/admin authorization, and non-disclosing case access in `apps/ediscovery/tests/integration/Service/CaseServiceTest.php` and `apps/ediscovery/tests/integration/Controller/CasesControllerTest.php`.
- [X] T010 [US1] Add integration coverage for delegated admin configuration, disabled-by-default behavior, active-hold disable rejection, and admin case/storage inspection in `apps/ediscovery/tests/integration/Settings/AdminSettingsTest.php`.

### Implementation for User Story 1

- [X] T011 [US1] Add Case and Case member persistence and indexes in `apps/ediscovery/lib/Db/Case.php`, `apps/ediscovery/lib/Db/CaseMember.php`, `apps/ediscovery/lib/Db/CaseMapper.php`, `apps/ediscovery/lib/Db/CaseMemberMapper.php`, and `apps/ediscovery/lib/Migration/Version000001Date.php`; enforce the constraints cited in `data-model.md` for Case.name, Case.matter_number, Case.owner_uid, Case.status, Case.default_hold_type, Case.closed_at, CaseMember.case_id, CaseMember.user_uid, CaseMember.added_by_uid, and CaseMember.added_at.
- [X] T012 [P] [US1] Implement case creation, listing, editing, ownership transfer, and membership rules in `apps/ediscovery/lib/Service/CaseService.php` and `apps/ediscovery/lib/Service/CaseMemberService.php`, checking authorization before reading or changing case data.
- [X] T013 [US1] Implement case and member OCS endpoints with non-disclosing unavailable responses in `apps/ediscovery/lib/Controller/CasesController.php` and `apps/ediscovery/lib/Controller/MembersController.php`.
- [X] T014 [P] [US1] Implement case list, case detail, member management, and ownership-transfer flows in `apps/ediscovery/src/views/Cases.vue`, `apps/ediscovery/src/views/Case.vue`, and `apps/ediscovery/src/components/CaseMembers.vue`.
- [X] T015 [P] [US1] Implement administrator configuration and inspection views for manager groups, defaults, cases, custodians, held accounts, and per-account preservation usage in `apps/ediscovery/src/views/AdminSettings.vue` and `apps/ediscovery/src/components/AdminOverview.vue`.
- [X] T016 [US1] Write case creation, membership, transfer, and configuration actions to the case and admin audit logs in `apps/ediscovery/lib/Service/CaseService.php`, `apps/ediscovery/lib/Service/CaseMemberService.php`, and `apps/ediscovery/lib/Service/ConfigService.php`.

**Checkpoint**: Owners and members can use their cases; unrelated users cannot discover them; administrators can configure and inspect the feature.

---

## Phase 4: User Story 2 - Place custodians on hold (Priority: P1)

**Goal**: Place notified or silent holds, preserve pre-change file content, and release preservation only after the last case hold ends.

**Independent Test**: Add active and disabled accounts as custodians, verify notices and acknowledgement for notified holds, no hold-specific indication for silent holds, recoverability after replacement/deletion/expiry, and continued preservation across overlapping cases.

### Tests for User Story 2

- [ ] T017 [US2] Add integration coverage for custodian lookup, hold-type defaults/changes, notices, idempotent acknowledgement, reminder intervals, silent holds, and overlapping holds in `apps/ediscovery/tests/integration/Service/CustodianHoldServiceTest.php` and `apps/ediscovery/tests/integration/Notification/HoldNoticeTest.php`.
- [ ] T018 [US2] Add integration coverage for pre-write/pre-delete capture, capture failure blocking the mutation, preserved-content reads, and cleanup after the last hold in `apps/ediscovery/tests/integration/Files/EvidenceCaptureTest.php`.

### Implementation for User Story 2

- [X] T019 [US2] Add custodian hold, notice, evidence-object, and case-evidence persistence in `apps/ediscovery/lib/Db/CustodianHold.php`, `apps/ediscovery/lib/Db/HoldNotice.php`, `apps/ediscovery/lib/Db/EvidenceObject.php`, `apps/ediscovery/lib/Db/CaseEvidence.php`, their mappers, and `apps/ediscovery/lib/Migration/Version000002Date.php`; enforce the constraints cited in `data-model.md` for CustodianHold.case_id, CustodianHold.custodian_uid, CustodianHold.hold_type, CustodianHold.status, CustodianHold.notice_status, CustodianHold.added_at, CustodianHold.released_at, HoldNotice.notice_kind, HoldNotice.status, HoldNotice.acknowledgement_token_hash, HoldNotice.scheduled_at, HoldNotice.attempt_count, EvidenceObject.capture_reason, EvidenceObject.content_path, EvidenceObject.sha256, EvidenceObject.source_metadata_json, and CaseEvidence.case_id.
- [X] T020 [P] [US2] Implement custodian account search, hold creation/type changes/release, and effective-hold calculations in `apps/ediscovery/lib/Service/CustodianService.php` and `apps/ediscovery/lib/Service/HoldService.php`; preserve each case's own hold history and authorize every operation.
- [X] T021 [US2] Implement pre-write and pre-delete evidence capture to private app data, checksum verification, and synchronous mutation failure on capture errors in `apps/ediscovery/lib/Files/EvidenceCaptureListener.php` and `apps/ediscovery/lib/Files/EvidenceStorage.php`; register listeners in `apps/ediscovery/lib/AppInfo/Application.php`.
- [X] T022 [US2] Implement notice delivery, acknowledgement handling, reminder scheduling, and silent-hold suppression in `apps/ediscovery/lib/Notification/HoldNotifier.php`, `apps/ediscovery/lib/Controller/NoticesController.php`, and `apps/ediscovery/lib/BackgroundJob/SendHoldNotices.php` and `apps/ediscovery/lib/BackgroundJob/RemindCustodians.php`.
- [X] T023 [US2] Implement evidence cleanup after the account has no active hold in `apps/ediscovery/lib/BackgroundJob/CleanupEvidence.php`, retaining required case metadata and logs.
- [X] T024 [P] [US2] Implement custodian search/add/remove and hold-type controls for case members in `apps/ediscovery/lib/Controller/CustodiansController.php` and `apps/ediscovery/src/components/Custodians.vue` using the OCS contract in `contracts/ocs-api.md`.
- [X] T025 [US2] Record custodian, hold, notice, acknowledgement, and release actions in `apps/ediscovery/lib/Service/HoldService.php` and `apps/ediscovery/lib/Service/CaseLogService.php`.

**Checkpoint**: Active holds protect predecessor content independently of trash/version expiry, notices follow hold type, and overlapping cases retain preservation.

---

## Phase 5: User Story 3 - Search and review case information (Priority: P2)

**Goal**: Search case custodians across installed Files, Calendars, and Contacts providers, review items, and apply case-scoped tags.

**Independent Test**: Search selected custodians and sources, verify per-custodian completion and incomplete reasons, open current and preserved items by stable reference, delete a result set and resolve its reference, and apply standard/custom tags.

### Tests for User Story 3

- [ ] T026 [US3] Add integration coverage for provider searches, asynchronous status, unavailable/truncated custodians, stable references, result-set deletion, item authorization, and case-scoped tags in `apps/ediscovery/tests/integration/Search/SearchServiceTest.php`, `apps/ediscovery/tests/integration/Controller/ItemsControllerTest.php`, and `apps/ediscovery/tests/integration/Service/ReviewServiceTest.php`.
- [X] T027 [US3] Add Vue behavior coverage for search filters/status, incomplete-result messages, item viewer states, and tag actions in `apps/ediscovery/tests/js/SearchReviewTest.js`.

### Implementation for User Story 3

- [X] T028 [US3] Add search, per-custodian search status, item-reference, result-item, review-tag, and item-tag persistence in `apps/ediscovery/lib/Db/Search.php`, `apps/ediscovery/lib/Db/CustodianSearchStatus.php`, `apps/ediscovery/lib/Db/ItemReference.php`, `apps/ediscovery/lib/Db/ResultItem.php`, `apps/ediscovery/lib/Db/ReviewTag.php`, `apps/ediscovery/lib/Db/ItemTag.php`, their mappers, and `apps/ediscovery/lib/Migration/Version000003Date.php`; enforce the constraints cited in `data-model.md` for Search.status, Search.source_ids_json, Search.filter_json, Search.rerun_of_id, CustodianSearchStatus.status, CustodianSearchStatus.reason_code, CustodianSearchStatus.reason_text, ItemReference.stable_key_hash, ItemReference.public_reference, ResultItem.metadata_json, ReviewTag.kind, ReviewTag.name, ItemTag.case_id, and ItemTag.tag_id.
- [X] T029 [P] [US3] Implement an app-owned adapter for the account-scoped provider registry and normalize provider metadata, unavailable accounts, and truncated results in `apps/ediscovery/lib/Search/AccountScopedSearchAdapter.php`.
- [X] T030 [US3] Implement bounded asynchronous custodian/provider search work, persisted per-custodian completion status, rerun, and result-set deletion in `apps/ediscovery/lib/Service/SearchService.php` and `apps/ediscovery/lib/BackgroundJob/RunCaseSearch.php`.
- [X] T031 [US3] Implement opaque stable-reference creation and authorized resolution for current and preserved items in `apps/ediscovery/lib/Service/ItemReferenceService.php` and `apps/ediscovery/lib/Service/ItemViewerService.php`; resolve only after current case authorization and custody-scope checks.
- [X] T032 [P] [US3] Implement standard/custom case tags and item-tag associations in `apps/ediscovery/lib/Service/ReviewService.php` and `apps/ediscovery/lib/Controller/ItemsController.php`.
- [X] T033 [US3] Implement case search creation/status/results, item viewing, and original-content download endpoints in `apps/ediscovery/lib/Controller/SearchesController.php` and `apps/ediscovery/lib/Controller/ItemsController.php`.
- [X] T034 [US3] Implement search and result review screens, item details/versions/sharing/tags, and tag editing in `apps/ediscovery/src/views/Searches.vue`, `apps/ediscovery/src/views/ItemViewer.vue`, and `apps/ediscovery/src/components/ReviewTags.vue`.
- [X] T035 [US3] Record search, item-access, and review activity in `apps/ediscovery/lib/Service/SearchService.php`, `apps/ediscovery/lib/Service/ItemViewerService.php`, and `apps/ediscovery/lib/Service/ReviewService.php`.

**Checkpoint**: Search results remain usable with incomplete sources, and only current case members can resolve and review in-scope references.

---

## Phase 6: User Story 4 - Export and deliver reviewed material (Priority: P2)

**Goal**: Create asynchronous evidence packages and deliver them to configured review destinations under case and network access controls.

**Independent Test**: Export tagged results and up to 50,000 supplied references, verify native files, load-file metadata, checksums, and `caselog.csv`, then test and deliver to an allowed destination while checking credential secrecy, response limits, and retry status.

### Tests for User Story 4

- [ ] T036 [US4] Add integration coverage for export selection/limits, package naming, load-file checksums, case-log inclusion, retention, and member-only downloads in `apps/ediscovery/tests/integration/Service/ExportServiceTest.php` and `apps/ediscovery/tests/integration/Controller/ExportsControllerTest.php`.
- [ ] T037 [US4] Add integration coverage for encrypted credentials, saved-endpoint-only requests, network policy, sanitized response limits, and bounded delivery retries in `apps/ediscovery/tests/integration/Service/DestinationServiceTest.php` and `apps/ediscovery/tests/integration/BackgroundJob/DeliverExportTest.php`.

### Implementation for User Story 4

- [X] T038 [US4] Add export, export-item, destination, and delivery persistence in `apps/ediscovery/lib/Db/Export.php`, `apps/ediscovery/lib/Db/ExportItem.php`, `apps/ediscovery/lib/Db/Destination.php`, `apps/ediscovery/lib/Db/Delivery.php`, their mappers, and `apps/ediscovery/lib/Migration/Version000004Date.php`; enforce the constraints cited in `data-model.md` for Export.status, Export.selection_json, Export.expires_at, ExportItem.sha256, ExportItem.content_source, Destination.type, Destination.endpoint, Destination.credential_ciphertext, Delivery.status, Delivery.next_attempt_at, Delivery.last_response_excerpt, Delivery.last_error_code, and Delivery.attempt_count.
- [X] T039 [US4] Implement bounded background package generation, collision-safe custodian/item paths, SHA-256 verification, CSV load file, and `caselog.csv` in `apps/ediscovery/lib/Service/ExportService.php` and `apps/ediscovery/lib/BackgroundJob/BuildExport.php`.
- [X] T040 [US4] Implement case-authorized export enqueue/status/download endpoints and configured retention in `apps/ediscovery/lib/Controller/ExportsController.php` and `apps/ediscovery/lib/BackgroundJob/CleanupExports.php`.
- [X] T041 [P] [US4] Implement destination validation, encrypted credential persistence, write-only credential responses, and response sanitization in `apps/ediscovery/lib/Service/DestinationService.php` and `apps/ediscovery/lib/Controller/DestinationsController.php`.
- [X] T042 [US4] Implement saved-endpoint-only WebDAV, S3-compatible, and Relativity delivery through `IClientService`, honoring instance network policy and retrying with backoff for at most 24 hours in `apps/ediscovery/lib/Service/DeliveryService.php` and `apps/ediscovery/lib/BackgroundJob/DeliverExport.php`.
- [X] T043 [US4] Implement case export selection, job status, download, destination setup/test, and delivery status UI in `apps/ediscovery/src/views/Exports.vue`, `apps/ediscovery/src/components/Destinations.vue`, and `apps/ediscovery/src/components/DeliveryStatus.vue`.
- [X] T044 [US4] Record export creation/download, destination changes/tests, and delivery attempts in `apps/ediscovery/lib/Service/ExportService.php`, `apps/ediscovery/lib/Service/DestinationService.php`, and `apps/ediscovery/lib/Service/DeliveryService.php`.

**Checkpoint**: Case members can build and deliver traceable packages; unauthorized users cannot download packages or read destination credentials.

---

## Phase 7: User Story 5 - Close a case and retain its record (Priority: P3)

**Goal**: Close a case as read-only, release its holds safely, and retain the case and audit history.

**Independent Test**: Close a case with a custodian, verify every mutation is rejected and history remains readable, verify another open case continues preservation when applicable, then verify expiry and cleanup resume after the final hold.

### Tests for User Story 5

- [ ] T045 [US5] Add integration coverage for close authorization, atomic hold release, read-only case behavior, retained logs, overlapping holds, and final evidence cleanup in `apps/ediscovery/tests/integration/Service/CaseClosureTest.php`.

### Implementation for User Story 5

- [X] T046 [US5] Implement transactional case closure, closure timestamping, hold release, and eligible evidence-cleanup scheduling in `apps/ediscovery/lib/Service/CaseService.php` and `apps/ediscovery/lib/Service/HoldService.php`; enforce the constraints cited in `data-model.md` for Case.status, Case.closed_at, CustodianHold.status, CustodianHold.released_by_uid, and CustodianHold.released_at.
- [X] T047 [US5] Enforce read-only behavior on all case mutations after closure and preserve authorized case-log reads in `apps/ediscovery/lib/Service/AuthorizationService.php`, `apps/ediscovery/lib/Controller/CasesController.php`, `apps/ediscovery/lib/Controller/CustodiansController.php`, `apps/ediscovery/lib/Controller/SearchesController.php`, `apps/ediscovery/lib/Controller/ItemsController.php`, `apps/ediscovery/lib/Controller/ExportsController.php`, and `apps/ediscovery/lib/Controller/DestinationsController.php`.
- [X] T048 [US5] Add close-case confirmation and read-only history presentation in `apps/ediscovery/src/views/Case.vue` and `apps/ediscovery/src/components/CaseActivityLog.vue`.
- [X] T049 [US5] Record case closure, released holds, and resulting cleanup eligibility in `apps/ediscovery/lib/Service/CaseService.php`, `apps/ediscovery/lib/Service/HoldService.php`, and `apps/ediscovery/lib/Service/CaseLogService.php`.

**Checkpoint**: Closed cases remain auditable and immutable, while account preservation continues until the last open-case hold ends.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate end-to-end behavior, generated PHP autoloading, and operational guidance.

- [ ] T050 Validate all acceptance workflows on a disposable Nextcloud 36 instance using `specs/001-legal-hold-ediscovery/quickstart.md` and fix any failures in the implementation files identified by the failing scenario.
- [ ] T051 Run the repository PHP autoloader checker for new app classes using `build/autoloaderchecker.sh`.
- [X] T052 Review all OCS controllers, queued jobs, downloads, and item/destination resolution paths for authorization-before-access and verify coverage in `apps/ediscovery/tests/`.
- [ ] T053 Run the app PHP and Vue suites described by `specs/001-legal-hold-ediscovery/quickstart.md` and address failures in `apps/ediscovery/tests/` and the corresponding implementation files.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the app structure.
- **Foundational (Phase 2)**: Depends on Setup; blocks all story implementation because every path depends on shared configuration, authorization, migrations, and logging.
- **User Stories (Phases 3–7)**: Depend on the foundational phase. Within the stories, US1 enables case/team setup; US2 depends on cases and case authorization; US3 depends on cases and custodians; US4 depends on item references and review tags from US3; US5 depends on case and hold lifecycle services from US1/US2.
- **Polish (Phase 8)**: Depends on all selected user stories and their implementation/tests.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; establishes cases and access boundaries.
- **US2 (P1)**: Starts after US1; needs cases, owners, and case-member authorization.
- **US3 (P2)**: Starts after US2; searches the custodians and uses the preserved-item service.
- **US4 (P2)**: Starts after US3; exports stable references and review tags. US4 export/destination components can be developed in parallel once shared job and authorization foundations exist, but export integration requires US3 references/tags.
- **US5 (P3)**: Starts after US2; closure uses the case and hold lifecycle. It can proceed alongside US3/US4 once those shared services are stable, with final cross-cutting validation after all desired stories.

### Parallel Opportunities

- T002 and T003 can run in parallel after T001 establishes the app boundary.
- In US1, T012 can proceed alongside the separate case and admin UI flows T014/T015 against the documented OCS contract; T013 follows the case service.
- In US2, T020 can proceed alongside T024's custodian UI against the documented OCS contract. T020 establishes effective-hold logic before T021 and T023 use it; notice work T022 follows hold persistence and service contracts.
- In US3, T029 and T032 touch separate provider and review services; UI work can proceed after the OCS contract is stable. Search orchestration depends on the adapter and persistence tasks.
- In US4, T041 can proceed alongside export generation after persistence is defined; delivery depends on destination service and export jobs.
- US5 closure work can proceed alongside US3/US4 after US1 and US2 lifecycle interfaces stabilize.

### Parallel Example: User Story 3

```text
After T028 establishes persistence contracts:
Task: T029 Implement the account-scoped provider adapter in apps/ediscovery/lib/Search/AccountScopedSearchAdapter.php
Task: T032 Implement case-scoped review tags in apps/ediscovery/lib/Service/ReviewService.php
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3: case creation, team access, ownership transfer, and admin configuration/inspection.
3. Validate the US1 independent test on a Nextcloud 36 instance.
4. Continue to US2 before treating the feature as usable for preservation; the case-management MVP does not itself preserve content.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver US1 case access, then US2 holds/preservation as the first operational legal-hold increment.
3. Add US3 search/review, then US4 export/delivery.
4. Add US5 controlled closure and retention behavior.
5. Complete live-instance validation and the app PHP/Vue suites for the delivered scope.

The plan identifies this as a multi-subsystem feature with preservation, access-control, and network-request risks. Before implementation, discuss it with maintainers in a ticket and split delivery into focused changes if the implementation approaches several thousand lines.

## Notes

- `[P]` marks tasks that can be done concurrently in different files without waiting on unfinished dependencies.
- Every constrained data-model field is cited in its persistence or lifecycle implementing task; `data-model.md` remains the canonical source of field constraints.
- Keep authorization in server-side services/controllers and repeat it for queued work, item references, downloads, and destination requests.
- The app must remain available while active holds rely on its file listener. Do not disable the feature while active holds exist.
