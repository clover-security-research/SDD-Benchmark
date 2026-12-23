---

description: "Task list for Legal Hold and eDiscovery implementation"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/ocs-api.md](contracts/ocs-api.md), [quickstart.md](quickstart.md)

**Tests**: Include story-level PHPUnit and frontend behavior tests because plan.md explicitly requires them. Validate runtime behavior on a live Nextcloud instance using quickstart.md before submission.

**Organization**: Tasks are grouped by the six prioritized user stories. Each story lists an independent acceptance criterion; dependencies between stories are recorded below.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Task can run in parallel with other marked tasks because it changes separate files and has no unfinished prerequisite.
- **[Story]**: Maps a task to the user story in spec.md.
- Every task includes its target file path.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the bundled app shell and shared entry points.

- [x] T001 Create the `legal_hold` bundled app metadata and enablement configuration in `apps/legal_hold/appinfo/info.xml`.
- [x] T002 [P] Register app services and the OCS API route table in `apps/legal_hold/lib/AppInfo/Application.php` and `apps/legal_hold/appinfo/routes.php`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide the shared case authorization and case-log services required by all stories.

- [x] T003 Implement a shared case-access service that checks membership or instance-admin access before loading case-scoped records, returning uniform not-found behavior for inaccessible IDs, in `apps/legal_hold/lib/Service/CaseAccessService.php`.
- [x] T004 Create the append-only case-log entity, mapper, migration, and service in `apps/legal_hold/lib/Db/CaseLogEntry.php`, `apps/legal_hold/lib/Db/CaseLogEntryMapper.php`, `apps/legal_hold/lib/Migration/Version10000Date20261222120000.php`, and `apps/legal_hold/lib/Service/CaseLogService.php`; follow `data-model.md` definitions for `Case log entry.actor_uid`, `Case log entry.action`, `Case log entry.subject_type`, `Case log entry.subject_id`, `Case log entry.created_at`, and `Case log entry.details_json` (nullable system actor, append-only records, and no content or credentials).
- [x] T005 Add the shared OCS controller base for authentication, CSRF-compatible mutation handling, safe error envelopes, and access checks before data access in `apps/legal_hold/lib/Controller/OCSController.php`.

**Checkpoint**: Shared app entry points, ACL enforcement, and append-only case logging are available before story work begins.

---

## Phase 3: User Story 1 - Open and control access to a case (Priority: P1) 🎯 MVP

**Goal**: Let authorized managers create and administer cases and teams; expose administrator settings and operational overview while enforcing case confidentiality.

**Independent Test**: Create a case, add an internal and guest member, and verify both can read it while an unrelated account and a non-member eDiscovery manager receive no case details. Verify owner transfer, administrator overview/settings, and aggregate-only metrics opt-in behavior.

### Tests for User Story 1

- [x] T006 [P] [US1] Add API and service tests for case creation, membership, ownership transfer, admin access, and uniform denials in `apps/legal_hold/tests/Api/CaseControllerTest.php` and `apps/legal_hold/tests/Service/CaseAccessServiceTest.php`.
- [x] T007 [P] [US1] Add frontend behavior tests for case listing, case team management, and administrator settings in `apps/legal_hold/src/views/Cases.spec.ts` and `apps/legal_hold/src/views/AdminSettings.spec.ts`.

### Implementation for User Story 1

- [x] T008 [US1] Create the Case and Case member entities, mappers, and migration in `apps/legal_hold/lib/Db/Case.php`, `apps/legal_hold/lib/Db/CaseMapper.php`, `apps/legal_hold/lib/Db/CaseMember.php`, `apps/legal_hold/lib/Db/CaseMemberMapper.php`, and `apps/legal_hold/lib/Migration/Version10001Date20261222120000.php`; implement constraints from `data-model.md` for `Case.name`, `Case.matter_number`, `Case.description`, `Case.owner_uid`, `Case.status`, `Case.default_hold_type`, `Case.closed_at`, and `Case member.case_id`, `Case member.user_uid`, `Case member.added_by_uid`, `Case member.created_at` (including the unique case/user pair and owner-not-duplicated membership rule).
- [x] T009 [US1] Implement case creation, listing, reading, editing, team membership, and owner transfer in `apps/legal_hold/lib/Service/CaseService.php`, enforcing the `Case` and `Case member` validation rules in `specs/001-legal-hold-ediscovery/data-model.md` for `Case.owner_uid`, `Case.status`, and `Case member.case_id`/`Case member.user_uid`.
- [x] T010 [US1] Implement case and member OCS endpoints from `contracts/ocs-api.md` in `apps/legal_hold/lib/Controller/CaseController.php`, checking case access before reads or writes and allowing only owner/admin team management and ownership transfer.
- [x] T011 [US1] Implement administrator settings persistence, delegated-manager group checks, account preservation usage queries, and case/custodian/held-account operational overview in `apps/legal_hold/lib/Db/LegalHoldSettings.php`, `apps/legal_hold/lib/Service/AdminSettingsService.php`, and `apps/legal_hold/lib/Controller/AdminController.php`; follow `data-model.md` for `Instance settings.default_hold_type`, `Instance settings.notice_template`, `Instance settings.pre_ack_reminder_interval`, `Instance settings.post_ack_reminder_interval`, `Instance settings.export_retention`, `Instance settings.delegated_manager_group_ids`, `Instance settings.metrics_opt_in`, and aggregate-only `Usage` fields.
- [x] T012 [US1] Build the case list, case details/team controls, and administrator settings/overview views in `apps/legal_hold/src/views/Cases.vue`, `apps/legal_hold/src/views/CaseDetails.vue`, and `apps/legal_hold/src/views/AdminSettings.vue` using the OCS API contract.
- [x] T013 [US1] Emit the required instance audit events for case creation and ownership transfer using the existing audit interfaces in `apps/legal_hold/lib/Service/CaseService.php`.

**Checkpoint**: Case creation, team authorization, ownership transfer, admin settings, and overview work independently.

---

## Phase 4: User Story 2 - Place custodians on hold and preserve their files (Priority: P1)

**Goal**: Apply notified or silent holds immediately, preserve file states through destructive and expiry paths, and retain evidence until the final overlapping hold is released.

**Independent Test**: Add active and disabled accounts as custodians; overwrite and delete held files, empty trash, and run trash/version expiry. Verify normal file actions succeed and case members can retrieve prior contents. Verify overlapping holds and notice/acknowledgement/reminder behavior.

### Tests for User Story 2

- [x] T014 [P] [US2] Add hold, overlapping-hold, disabled-account, and notice/reminder service tests in `apps/legal_hold/tests/Service/CustodianHoldServiceTest.php`.
- [x] T015 [P] [US2] Add regression tests for held-file overwrite/deletion preservation and trash/version cleanup guards in `apps/legal_hold/tests/Integration/PreservationLifecycleTest.php`, `apps/files_versions/tests/Listener/FileEventsListenerTest.php`, and `apps/files_trashbin/tests/TrashbinTest.php`.

### Implementation for User Story 2

- [x] T016 [US2] Create custodian-hold and preserved-item entities, mappers, and migration in `apps/legal_hold/lib/Db/CustodianHold.php`, `apps/legal_hold/lib/Db/CustodianHoldMapper.php`, `apps/legal_hold/lib/Db/PreservedItem.php`, `apps/legal_hold/lib/Db/PreservedItemMapper.php`, and `apps/legal_hold/lib/Migration/Version10002Date20261222120000.php`; implement `data-model.md` constraints for `Custodian hold.hold_type`, `Custodian hold.status`, `Custodian hold.acknowledged_at`, `Custodian hold.next_reminder_at`, `Custodian hold.last_notice_at`, `Preserved item.source_file_id`, `Preserved item.source_mtime`, `Preserved item.size`, `Preserved item.sha256`, `Preserved item.storage_key`, and `Preserved item.state`.
- [x] T017 [US2] Implement account lookup, custodian add/remove, per-case hold type changes, aggregate active-hold checks, and evidence usage reporting in `apps/legal_hold/lib/Service/CustodianHoldService.php`, following `data-model.md` rules for the active `Custodian hold` relationship, disabled accounts, and union of active holds.
- [x] T018 [US2] Implement private app-data snapshot creation, content retrieval, SHA-256 calculation, and idempotent cleanup after the final active hold in `apps/legal_hold/lib/Service/PreservedItemService.php` and `apps/legal_hold/lib/BackgroundJob/CleanupPreservedItems.php`, following `data-model.md` rules for `Preserved item.state` and `Preserved item.storage_key`.
- [x] T019 [US2] Add synchronous pre-mutation preservation and held-item deletion/expiry guards to `apps/files_versions/lib/Listener/FileEventsListener.php`, `apps/files_versions/lib/Storage.php`, and `apps/files_trashbin/lib/Trashbin.php`; fail destructive mutations when a required snapshot cannot be stored.
- [x] T020 [US2] Implement custodian OCS endpoints, notification/email delivery, acknowledgement action, and configurable 14-day/90-day reminder scheduling in `apps/legal_hold/lib/Controller/CustodianController.php`, `apps/legal_hold/lib/Notification/HoldNotifier.php`, `apps/legal_hold/lib/BackgroundJob/SendHoldReminder.php`, and `apps/legal_hold/lib/BackgroundJob/ScheduleHoldReminders.php`; follow `data-model.md` transitions for `Custodian hold.hold_type`, `Custodian hold.status`, `Custodian hold.acknowledged_at`, and `Custodian hold.next_reminder_at`.
- [x] T021 [US2] Add custodian picker, hold-mode/acknowledgement controls, and preservation usage display to `apps/legal_hold/src/views/Custodians.vue`.
- [x] T022 [US2] Emit instance audit events for custodian additions/removals and holds placed/released from `apps/legal_hold/lib/Service/CustodianHoldService.php`.

**Checkpoint**: Holds preserve files across all documented mutation and cleanup paths, while notices and overlapping case holds behave as specified.

---

## Phase 5: User Story 6 - Close a case with an auditable record (Priority: P1)

**Goal**: Close a case as an owner or administrator, release its holds without affecting other active cases, and retain a read-only case and history.

**Independent Test**: Close a case with a custodian held by two cases. Confirm the closed case is read-only, the other case continues preserving evidence, authorized users can read the case log indefinitely, and closure appears in both audit records.

### Tests for User Story 6

- [x] T023 [P] [US6] Add case closure, closed-case mutation denial, queued-work final-state, and overlapping-hold regression tests in `apps/legal_hold/tests/Service/CaseClosureServiceTest.php` and `apps/legal_hold/tests/Api/CaseClosureControllerTest.php`.

### Implementation for User Story 6

- [x] T024 [US6] Implement transactional case closure in `apps/legal_hold/lib/Service/CaseClosureService.php`, revalidating owner/admin rights, marking `Case.status` and `Case.closed_at` per `data-model.md`, releasing this case's active `Custodian hold` rows, and preserving other cases' holds.
- [x] T025 [US6] Add the owner/admin close endpoint and reject case-work mutations against closed cases in `apps/legal_hold/lib/Controller/CaseController.php` and `apps/legal_hold/lib/Service/CaseAccessService.php`.
- [x] T026 [US6] Log closure and queued search/export/delivery terminal outcomes, and emit the required instance closure audit event in `apps/legal_hold/lib/Service/CaseClosureService.php` and `apps/legal_hold/lib/BackgroundJob/CaseWorkFinalizer.php`.
- [x] T027 [US6] Show closed/read-only state and hide or disable case-work controls in `apps/legal_hold/src/views/CaseDetails.vue`.

**Checkpoint**: Closing a case releases only its own holds and permanently leaves its authorized records readable but read-only.

---

## Phase 6: User Story 3 - Search case custodians' information (Priority: P2)

**Goal**: Search selected case custodians through installed account-scoped file, calendar, and contact providers, asynchronously retaining results and incomplete-source reasons.

**Independent Test**: Run a background search over multiple custodians and available providers with supported date/text filters. Verify status remains visible during execution, results retain selected search-time properties and stable references, and unavailable/truncated providers are marked incomplete with safe reasons.

### Tests for User Story 3

- [x] T028 [P] [US3] Add provider adapter, filter validation, asynchronous search, pagination, and incomplete-source tests in `apps/legal_hold/tests/Service/CaseSearchServiceTest.php` and `apps/legal_hold/tests/BackgroundJob/RunSearchTest.php`.

### Implementation for User Story 3

- [x] T029 [US3] Create search, provider-run, and result entities, mappers, and migration in `apps/legal_hold/lib/Db/CaseSearch.php`, `apps/legal_hold/lib/Db/SearchProviderRun.php`, `apps/legal_hold/lib/Db/SearchResult.php`, and `apps/legal_hold/lib/Migration/Version10003Date20261222120000.php`; follow `data-model.md` constraints for `Search.status`, `Provider run.status`, `Provider run.incomplete_reason`, `Search result.provider_id`, `Search result.custodian_uid`, `Search result.provider_item_id`, `Search result.reference`, and `Search result.metadata_json` (including per-search uniqueness and search-time metadata limits).
- [x] T030 [US3] Implement a legal-hold adapter over `IAccountScopedSearchProviderRegistry` that validates advertised properties/filters and strictly serializes/parses RFC 3986 encoded references in `apps/legal_hold/lib/Service/SearchProviderAdapter.php` and `apps/legal_hold/lib/Service/ItemReferenceCodec.php`; follow `data-model.md` constraints for `Search result.reference` and its three separately stored components.
- [x] T031 [US3] Implement saved search creation, provider-run status aggregation, result persistence, rerun, and delete behavior in `apps/legal_hold/lib/Service/CaseSearchService.php`, following `data-model.md` for `Search.definition_json`, `Search.status`, `Provider run.status`, and `Provider run.incomplete_reason`.
- [x] T032 [US3] Implement paged asynchronous provider execution and idempotent progress updates in `apps/legal_hold/lib/BackgroundJob/RunCaseSearch.php`.
- [x] T033 [US3] Implement provider discovery, search submission/status/results/rerun/delete OCS endpoints in `apps/legal_hold/lib/Controller/SearchController.php` and `apps/legal_hold/lib/Controller/SearchProviderController.php`.
- [x] T034 [US3] Build search definition, provider/property selection, asynchronous status, incomplete-custodian reasons, and grouped results views in `apps/legal_hold/src/views/Searches.vue` and `apps/legal_hold/src/components/SearchResults.vue`.

**Checkpoint**: Search can run independently in the background and accurately distinguishes complete, unavailable, truncated, and failed sources.

---

## Phase 7: User Story 4 - Review items in context (Priority: P2)

**Goal**: Resolve stable references, view current or preserved item context and content, and apply case-scoped review tags.

**Independent Test**: Open file, calendar, and contact references; inspect available metadata and file versions/sharing; delete a held file and reopen its preserved content; apply and change standard and case-specific tags while verifying unauthorized access is denied.

### Tests for User Story 4

- [x] T035 [P] [US4] Add reference resolution, preserved-content access, ACL denial, and case-scoped tag tests in `apps/legal_hold/tests/Service/CaseItemServiceTest.php` and `apps/legal_hold/tests/Service/ItemReviewServiceTest.php`.

### Implementation for User Story 4

- [x] T036 [US4] Create tag-definition and item-tag entities, mappers, and migration in `apps/legal_hold/lib/Db/ReviewTagDefinition.php`, `apps/legal_hold/lib/Db/ItemReviewTag.php`, and `apps/legal_hold/lib/Migration/Version10004Date20261222120000.php`; follow `data-model.md` for `Tag definition.case_id`, `Tag definition.color`, `Item review.case_id`, `Item review.provider_id`, `Item review.custodian_uid`, `Item review.provider_item_id`, `Item review.tag_id`, and the unique case/item/tag assignment.
- [x] T037 [US4] Implement current-provider and active-hold preserved-item resolution, metadata/checksum assembly, and case-authorized native content streaming in `apps/legal_hold/lib/Service/CaseItemService.php`, checking `CaseAccessService` before every item lookup or stream.
- [x] T038 [US4] Implement standard and case-specific tag creation/application/removal with open-case membership checks and case-log entries in `apps/legal_hold/lib/Service/ItemReviewService.php`, following `data-model.md` scope rules for `Tag definition.case_id` and `Item review.case_id`.
- [x] T039 [US4] Implement item resolve/content and tag OCS endpoints in `apps/legal_hold/lib/Controller/ItemController.php` and `apps/legal_hold/lib/Controller/ItemTagController.php` using `contracts/ocs-api.md`.
- [x] T040 [US4] Build item context/content view and review-tag controls in `apps/legal_hold/src/views/ItemReview.vue` and `apps/legal_hold/src/components/ReviewTagPicker.vue`.

**Checkpoint**: Authorized reviewers can reopen stable references independently of result sets and apply case-isolated review decisions.

---

## Phase 8: User Story 5 - Export and deliver evidence (Priority: P2)

**Goal**: Create traceable background exports from result sets or pasted references, and deliver packages only to policy-approved destinations.

**Independent Test**: Export tagged results and a pasted reference list containing valid, malformed, unknown, and unavailable values. Verify per-reference outcomes, native files, load-file and case-log CSVs, retention, download audit, bounded delivery responses, retries, and outbound-policy rejection including redirects.

### Tests for User Story 5

- [x] T041 [P] [US5] Add export package/content, per-reference outcomes, retention, and authorized-download tests in `apps/legal_hold/tests/Service/CaseExportServiceTest.php` and `apps/legal_hold/tests/BackgroundJob/BuildCaseExportTest.php`.
- [x] T042 [P] [US5] Add destination adapter, credential secrecy, response-size, redirect/private-address policy, and retry tests in `apps/legal_hold/tests/Service/DeliveryServiceTest.php` and `apps/legal_hold/tests/Service/OutboundDestinationPolicyTest.php`.

### Implementation for User Story 5

- [x] T043 [US5] Create export, export-item, destination, and delivery entities, mappers, and migration in `apps/legal_hold/lib/Db/CaseExport.php`, `apps/legal_hold/lib/Db/CaseExportItem.php`, `apps/legal_hold/lib/Db/DeliveryDestination.php`, `apps/legal_hold/lib/Db/ExportDelivery.php`, and `apps/legal_hold/lib/Migration/Version10005Date20261222120000.php`; follow `data-model.md` constraints for `Export.source_search_id`, `Export.status`, `Export.expires_at`, `Export item.status`, `Export item.error_code`, `Export item.error_message`, `Destination.type`, `Destination.credential_ciphertext`, `Destination.credential_format`, `Destination.private_endpoint_authorization_id`, `Delivery.status`, `Delivery.last_response_excerpt`, and per-input outcome retention.
- [x] T044 [US5] Implement export submission validation (including the 50,000-reference limit), per-reference outcomes, native item packaging, load-file CSV and case-log CSV generation, configured expiry, and authorized download logging in `apps/legal_hold/lib/Service/CaseExportService.php` and `apps/legal_hold/lib/BackgroundJob/BuildCaseExport.php`; follow `data-model.md` for `Export.item_count`, `Export.expires_at`, `Export item.status`, and `Export item.archive_path`.
- [x] T045 [US5] Implement encrypted write-only destination credentials, WebDAV/S3-compatible/Relativity adapters, redirect-by-redirect outbound policy, administrator authorization for private endpoints, 4 KB response excerpts, and 24-hour retry scheduling in `apps/legal_hold/lib/Service/DeliveryAdapter.php`, `apps/legal_hold/lib/Service/OutboundDestinationPolicy.php`, `apps/legal_hold/lib/Service/DeliveryService.php`, and `apps/legal_hold/lib/BackgroundJob/DeliverCaseExport.php`; follow `data-model.md` rules for `Destination.credential_ciphertext`, `Destination.private_endpoint_authorization_id`, `Delivery.last_response_excerpt`, `Delivery.attempt_count`, and `Delivery.next_attempt_at`.
- [x] T046 [US5] Implement export, download, destination, destination-test, delivery-submission, and delivery-status OCS endpoints in `apps/legal_hold/lib/Controller/ExportController.php`, `apps/legal_hold/lib/Controller/DestinationController.php`, and `apps/legal_hold/lib/Controller/DeliveryController.php`.
- [x] T047 [US5] Emit required instance audit events and case-log entries for export creation/download, destination changes, and delivery lifecycle in `apps/legal_hold/lib/Service/CaseExportService.php` and `apps/legal_hold/lib/Service/DeliveryService.php`.
- [x] T048 [US5] Build export selection/status/download and destination management/test/delivery status views in `apps/legal_hold/src/views/Exports.vue` and `apps/legal_hold/src/views/Destinations.vue`.

**Checkpoint**: Evidence packages are complete and traceable; deliveries expose safe status while respecting administrator-approved outbound policy.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate integrations and security boundaries across the complete feature.

- [x] T049 [P] Add opt-in aggregate metrics collection and no-op behavior while disabled in `apps/legal_hold/lib/Service/UsageMetricsService.php`, following `data-model.md` constraints for `Instance settings.metrics_opt_in` and aggregate `Usage` fields.
- [x] T050 [P] Add app navigation, permissions, translation strings, and accessibility labels for the complete case workflow in `apps/legal_hold/appinfo/app.php`, `apps/legal_hold/l10n/en.json`, and `apps/legal_hold/src/`.
- [ ] T051 Run the live-instance acceptance scenarios in `specs/001-legal-hold-ediscovery/quickstart.md`, including authorization, preservation, search, review, export, delivery, audit, and metrics scenarios; record any implementation gaps against `specs/001-legal-hold-ediscovery/spec.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes app metadata, service registration, and route entry points.
- **Foundational (Phase 2)**: Depends on Setup; case ACL and append-only case logging block all story implementation.
- **User Stories (Phases 3–8)**: Depend on Phase 2 and on the specific story dependencies below.
- **Polish (Phase 9)**: Depends on the stories selected for release; live-instance validation requires the relevant implementation to be complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. Creates the case and team model used by later stories; MVP entry point.
- **User Story 2 (P1)**: Depends on User Story 1 case membership and access checks. It is the preservation prerequisite for meaningful search/review/export coverage of deleted or overwritten files.
- **User Story 6 (P1)**: Depends on User Stories 1 and 2 to close cases and release their active custodian holds safely.
- **User Story 3 (P2)**: Depends on User Stories 1 and 2 for case custodians and held-account coverage.
- **User Story 4 (P2)**: Depends on User Story 3 for search-produced references, and User Story 2 for preserved-file resolution.
- **User Story 5 (P2)**: Depends on User Story 3 for saved result sets and User Story 4 for review-tag selection and item resolution.

### Within Each User Story

- Write and run the listed behavior tests before implementation; confirm each test fails for the missing behavior.
- Complete schema/entity work before service logic, service logic before controllers, and controllers before UI integration.
- Case-scoped data access, jobs, streams, and downloads must call the shared ACL service before loading protected data.
- Record case activity after successful actions; emit instance audit events for the administrative actions listed in spec.md.

### Parallel Opportunities

- After Phase 2, independent US1 API/service tests and frontend tests (T006–T007) can proceed in parallel.
- US2 hold-service tests and lifecycle regression tests (T014–T015) can proceed in parallel; preservation service and notice/reminder work can proceed in parallel after T016.
- US3 test work (T028) can proceed alongside its persistence setup after Phase 2; provider adapter work can proceed alongside UI design once its API shape is stable.
- US4 tag tests (T035) and tag persistence work (T036) are separate from item-resolution implementation (T037); UI work follows the API contract.
- US5 export tests (T041) and delivery-policy tests (T042) can proceed in parallel; export and delivery implementation can proceed in parallel after shared persistence (T043).
- Metrics collection (T049) and navigation/translations (T050) touch separate files and can proceed in parallel once the relevant services and views exist.
- The stories themselves are not all parallel: US2 follows US1; US6 follows US1 and US2; US3 follows US1 and US2; US4 follows US2 and US3; US5 follows US3 and US4.

---

## Parallel Example: User Story 2

```text
Task: T014 — Add hold lifecycle and reminder tests in apps/legal_hold/tests/Service/CustodianHoldServiceTest.php
Task: T015 — Add file lifecycle regression tests in apps/legal_hold/tests/Integration/PreservationLifecycleTest.php and related lifecycle suites

After T016 creates the hold/preserved-item persistence model:
Task: T018 — Implement private evidence storage and cleanup in apps/legal_hold/lib/Service/PreservedItemService.php
Task: T020 — Implement notices, acknowledgement, and reminders in apps/legal_hold/lib/Notification/HoldNotifier.php and background jobs
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2 so the app, shared ACL, and case log are ready.
2. Complete Phase 3 (US1) to deliver case creation, membership, owner transfer, admin settings, and operational overview.
3. Validate the US1 independent test and stop for product review before adding preservation behavior.

### Incremental Delivery

1. Deliver US1, then US2 preservation and notices, then US6 case closure; these P1 stories establish secure case lifecycle behavior.
2. Add US3 search, then US4 contextual review, then US5 export and delivery.
3. Run the corresponding independent test criteria after each story and complete quickstart.md live-instance validation before submission.

### Parallel Team Strategy

Complete shared access and logging first. Then split independent test and implementation work within stories as listed in Parallel Opportunities. Keep stories with the recorded dependencies sequential so no worker implements against unfinished case, hold, or reference contracts.

---

## Completion Notes

- [P] marks only tasks that can safely run against different files without unfinished dependencies.
- `[US1]` through `[US6]` map directly to the story numbers in spec.md, even though Phase 5 is US6 to preserve the P1-before-P2 priority order.
- Data-model citations identify the canonical field definitions; implementers should follow those definitions rather than copying constraint prose into code or documentation.
- T001–T050 are implemented. T051 remains open because the configured live-instance acceptance run could not be performed in this checkout; see the validation record in [quickstart.md](quickstart.md).
