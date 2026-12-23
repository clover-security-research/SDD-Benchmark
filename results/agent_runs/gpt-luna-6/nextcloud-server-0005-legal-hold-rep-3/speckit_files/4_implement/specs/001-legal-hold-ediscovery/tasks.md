---

description: "Task list for Legal Hold and eDiscovery"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ocs-api.md, quickstart.md

**Tests**: Behavior-focused PHP and UI tests are included because implementation logic requires test coverage in this repository and the plan identifies app tests. Live-instance checks are included in the final validation phase.

**Organization**: Tasks are grouped by user story. The foundational phase supplies the minimum case context needed by preservation; the remaining case-team and administration behavior is completed in User Story 2.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the app boundary and complete the required cross-subsystem design checkpoint before implementation.

- [X] T001 Create the bundled app directory structure described in `specs/001-legal-hold-ediscovery/plan.md` under `apps/legalhold/` (`appinfo/`, `lib/`, `src/`, `templates/`, and `tests/`).
- [X] T002 Before implementation, obtain the architecture discussion required by `specs/001-legal-hold-ediscovery/plan.md` and record agreed event ordering and coverage for normal, DAV, storage-wrapper, cleanup, encryption, and quota paths in that plan.
- [X] T003 Add app metadata, OCS route registration, and the app bootstrap in `apps/legalhold/appinfo/info.xml`, `apps/legalhold/appinfo/routes.php`, and `apps/legalhold/lib/AppInfo/Application.php`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide shared authorization, case identity, private storage, and job infrastructure required by all stories.

- [X] T004 [P] Add behavior tests for manager/admin case creation and owner case visibility in `apps/legalhold/tests/Integration/Controller/CaseControllerTest.php`, plus append-only case-log writes, structured actor/action/time/subject fields, and rejection of edits to existing entries in `apps/legalhold/tests/Unit/Service/CaseLogServiceTest.php`.
- [X] T005 Create the initial case and membership migration, entities, and mappers in `apps/legalhold/lib/Migration/VersionDate20261222120000.php` and `apps/legalhold/lib/Db/`; follow `data-model.md` for `Case.id`, `Case.name`, `Case.matter_number`, `Case.description`, `Case.owner_id`, `Case.status`, `Case.default_hold_type`, `Case.created_at`, `Case.updated_at`, `Case.closed_at`, `Case member.case_id`, `Case member.account_id`, `Case member.added_by`, and `Case member.added_at`, and add the minimal manager/admin case create/list/read path in `apps/legalhold/lib/Service/CaseContextService.php`, `apps/legalhold/lib/Controller/CaseController.php`, and `apps/legalhold/appinfo/routes.php` needed to exercise preservation independently.
- [X] T006 Implement the shared case authorization service in `apps/legalhold/lib/Service/AuthorizationService.php`; require owner, case-member, or administrator authorization before controllers or services resolve case data, preserved bytes, or export files, and return indistinguishable not-found behavior for absent and unauthorized cases.
- [X] T007 Implement an app-private storage service for preserved bytes, temporary packages, and completed packages in `apps/legalhold/lib/Service/PrivateStorageService.php`; require an authorized service caller for reads and keep opaque storage keys out of user-facing file APIs.
- [X] T008 Register queued and timed background-job infrastructure in `apps/legalhold/lib/AppInfo/Application.php` and add the shared job base/helpers under `apps/legalhold/lib/BackgroundJob/` for bounded, restartable work.
- [X] T009 Implement the shared case-log migration, entity, mapper, and append-only service in `apps/legalhold/lib/Migration/VersionDate20261222120500.php`, `apps/legalhold/lib/Db/CaseLogEntry.php`, and `apps/legalhold/lib/Service/CaseLogService.php`; follow `data-model.md` for `Case log entry.id`, `Case log entry.case_id`, `Case log entry.actor_id`, `Case log entry.action`, `Case log entry.occurred_at`, `Case log entry.affected_subject`, and `Case log entry.structured_details`, and make appended entries immutable.

**Checkpoint**: App routes and service boundaries are registered; feature work can begin after architecture alignment and the shared foundation.

---

## Phase 3: User Story 1 - Preserve custodian data (Priority: P1) 🎯 MVP

**Goal**: Start preservation immediately when a custodian is held, preserve prior file content across ordinary lifecycle and expiry paths, and compose holds across cases.

**Independent Test**: Add an enabled and a disabled account as custodians, overwrite and delete files, exercise expiry cleanup, and verify normal custodian operations still succeed while case members can recover matching prior content. Release one of two case holds and verify preservation continues until the final hold is released.

### Tests for User Story 1

- [X] T010 [P] [US1] Add behavior tests for immediate hold activation, disabled custodians, multi-case hold release, normal delete/overwrite success, preserved-byte retrieval, and expiry protection in `apps/legalhold/tests/Unit/Service/PreservationServiceTest.php` and `apps/legalhold/tests/Integration/Listener/FileLifecycleListenerTest.php`.

### Implementation for User Story 1

- [X] T011 [US1] Add custodian-hold and preserved-item migrations, entities, and mappers in `apps/legalhold/lib/Migration/VersionDate20261222121000.php` and `apps/legalhold/lib/Db/`; follow `data-model.md` for `Custodian hold.id`, `Custodian hold.case_id`, `Custodian hold.custodian_id`, `Custodian hold.hold_type`, `Custodian hold.state`, `Custodian hold.added_by`, `Custodian hold.added_at`, `Custodian hold.released_by`, `Custodian hold.released_at`, `Custodian hold.acknowledged_at`, `Custodian hold.last_notice_at`, `Custodian hold.next_notice_at`, `Preserved item.id`, `Preserved item.custodian_id`, `Preserved item.file_id`, `Preserved item.storage_key`, `Preserved item.original_path`, `Preserved item.original_name`, `Preserved item.mime_type`, `Preserved item.size`, `Preserved item.checksum_sha256`, `Preserved item.captured_at`, `Preserved item.released_at`, and `Preserved item.purge_after`.
- [X] T012 [US1] Implement hold activation, release, and preservation-eligibility services plus custodian add/release/hold-type OCS operations in `apps/legalhold/lib/Service/HoldService.php`, `apps/legalhold/lib/Service/PreservationService.php`, `apps/legalhold/lib/Controller/CustodianController.php`, and `apps/legalhold/appinfo/routes.php`; create the case-custodian hold synchronously before queuing notice work, include disabled accounts, preserve while any case has an active hold, and append case-log events for custodian and hold changes.
- [X] T013 [US1] Capture pre-overwrite and pre-delete content through app-owned listeners in `apps/legalhold/lib/Listener/FileLifecycleListener.php` and register them in `apps/legalhold/lib/AppInfo/Application.php`; cover the agreed lifecycle paths and add only the narrow integration changes needed in existing file lifecycle or cleanup code so ordinary file actions and cleanup continue normally.
- [X] T014 [US1] Implement authorized preserved-item lookup and streaming download through `apps/legalhold/lib/Service/PreservedItemService.php` and `apps/legalhold/lib/Controller/ItemController.php`; verify case authorization before resolving storage keys and calculate/store SHA-256 for each captured snapshot.
- [X] T015 [US1] Add a scheduled preservation cleanup job in `apps/legalhold/lib/BackgroundJob/PurgeReleasedPreservedItems.php` that purges only snapshots whose custodian has no active case holds and whose release cleanup is due.

**Checkpoint**: A custodian's home files remain recoverable through all validated lifecycle paths without blocking normal file operations.

---

## Phase 4: User Story 2 - Manage a case and its team (Priority: P1)

**Goal**: Let authorized managers create and administer cases, control team membership and owner-only actions, and let administrators inspect and configure Legal Hold.

**Independent Test**: From owner, member, unrelated-user, guest-member, and administrator accounts, create a case, inspect visibility and permissions, change membership, inspect settings and usage, and attempt allowed and refused deletion paths.

### Tests for User Story 2

- [X] T016 [P] [US2] Add behavior tests for case visibility, manager/admin creation, guest membership, owner-only actions, administrator oversight/settings, usage reporting, and deletion refusal in `apps/legalhold/tests/Integration/Controller/CaseControllerTest.php` and `apps/legalhold/tests/Unit/Service/CaseServiceTest.php`.

### Implementation for User Story 2

- [X] T017 [US2] Extend the foundational case context with case update, ownership transfer, full membership management, and deletion rules in `apps/legalhold/lib/Service/CaseService.php` and `apps/legalhold/lib/Controller/CaseController.php`; enforce the contract's owner/admin rules, append case-log events for opening and membership changes, and refuse deletion whenever custodians, searches, exports, or deliveries exist.
- [X] T018 [US2] Implement account lookup for enabled and disabled on-instance identities in `apps/legalhold/lib/Service/AccountSearchService.php` and `apps/legalhold/lib/Controller/AccountController.php`, returning only the identity fields needed for custodian/member selection.
- [X] T019 [US2] Add administrator settings migration, storage, defaults, services, and inspection controllers in `apps/legalhold/lib/Migration/VersionDate20261222121500.php`, `apps/legalhold/lib/Db/AdministratorSettings.php`, `apps/legalhold/lib/Service/AdministratorService.php`, and `apps/legalhold/lib/Controller/AdminController.php`; follow `data-model.md` for `Administrator settings.default_hold_type`, `Administrator settings.notice_template`, `Administrator settings.unacknowledged_reminder_interval`, `Administrator settings.acknowledged_reminder_interval`, `Administrator settings.export_retention_days`, `Administrator settings.destination_network_policy`, and the settings update actor and timestamp, with defaults matching the specification.
- [X] T020 [US2] Build the case list, case details/team management, and administrator settings/oversight views in `apps/legalhold/src/views/Cases.vue`, `apps/legalhold/src/views/CaseDetails.vue`, and `apps/legalhold/src/views/AdminSettings.vue`; expose owner-only controls only to owners/admins while relying on server authorization for every operation.
- [X] T021 [US2] Complete OCS case, membership, account-search, custodian, item, and administrator route registration and contract response/error handling in `apps/legalhold/appinfo/routes.php` and `apps/legalhold/lib/Controller/`; include administrator cases, holds, and usage inspection and match `specs/001-legal-hold-ediscovery/contracts/ocs-api.md`.

**Checkpoint**: Case visibility and permissions are enforced through OCS endpoints and the authenticated app UI; administrators can inspect all cases and configure defaults.

---

## Phase 5: User Story 3 - Notify custodians and track acknowledgement (Priority: P1)

**Goal**: Send notices and reminders for notified holds, record acknowledgements per case, and keep silent holds invisible to custodians.

**Independent Test**: Add notified and silent holds, verify notice content and acknowledgement state for the notified hold, verify reminder timing for both acknowledgement states, and confirm silent holds produce no custodian-facing indication.

### Tests for User Story 3

- [X] T022 [P] [US3] Add behavior tests for notice content, acknowledgement authorization/state, configured reminder intervals, hold-type changes, and zero notices or reminders for silent holds in `apps/legalhold/tests/Unit/Notification/HoldNoticeServiceTest.php` and `apps/legalhold/tests/Integration/BackgroundJob/HoldReminderJobTest.php`.

### Implementation for User Story 3

- [X] T023 [US3] Implement the notified-hold notice and acknowledgement services using Nextcloud notification and mail APIs in `apps/legalhold/lib/Notification/HoldNotifier.php` and `apps/legalhold/lib/Service/AcknowledgementService.php`; keep acknowledgement and delivery state scoped to the case-custodian hold and append notice/acknowledgement case-log events.
- [X] T024 [US3] Implement queued notices and timed reminders in `apps/legalhold/lib/BackgroundJob/SendHoldNoticeJob.php` and `apps/legalhold/lib/BackgroundJob/SendHoldReminderJob.php`; use administrator-configured intervals and skip silent or released holds.
- [X] T025 [US3] Add the custodian acknowledgement endpoint and case-team notice-state view in `apps/legalhold/lib/Controller/AcknowledgementController.php` and `apps/legalhold/src/components/CustodianHoldStatus.vue`; prevent acknowledgement access for silent holds and unauthorized accounts.

**Checkpoint**: Notified and silent holds have distinct, case-specific notice behavior without interrupting preservation.

---

## Phase 6: User Story 4 - Search and review case evidence (Priority: P1)

**Goal**: Search Files, Calendars, and Contacts asynchronously, report per-custodian incompleteness, resolve item state/history, and apply case-scoped review tags.

**Independent Test**: Search selected custodians and sources, inspect complete and incomplete results, resolve a live and a preserved deleted file, inspect available history/sharing, and apply a tag that does not appear in another case.

### Tests for User Story 4

- [X] T026 [P] [US4] Add behavior tests for source normalization, partial/truncated results, stable item references, deleted held-file resolution, case-scoped tags, and authorization in `apps/legalhold/tests/Unit/Search/SearchServiceTest.php` and `apps/legalhold/tests/Integration/Controller/ItemControllerTest.php`.

### Implementation for User Story 4

- [X] T027 [US4] Implement isolated Files, CalDAV, and CardDAV adapters for `NCU\Search\IAccountScopedSearchProvider` in `apps/legalhold/lib/Search/FilesSearchAdapter.php`, `apps/legalhold/lib/Search/CalendarSearchAdapter.php`, and `apps/legalhold/lib/Search/ContactsSearchAdapter.php`; normalize stable source-native IDs and convert provider failures, unavailable custodians, and truncation into bounded per-custodian statuses.
- [X] T028 [US4] Add search, result-set, custodian-status, result-item, item-reference, and review-tag migrations/entities/mappers in `apps/legalhold/lib/Migration/VersionDate20261222122000.php` and `apps/legalhold/lib/Db/`; follow `data-model.md` for `Search.id`, `Search.case_id`, `Search.created_by`, `Search.selected_custodian_ids`, `Search.source_set`, `Search.normalized_filter`, `Search.state`, `Search.failure_summary`, `Result set.id`, `Result set.search_id`, `Result set.completion_state`, `Search custodian status.completeness`, `Search custodian status.reason`, `Search result item.stable_item_reference`, `Search result item.custodian_id`, `Search result item.source`, `Search result item.source_native_id`, `Item reference.source`, `Item reference.custodian_account_id`, `Item reference.source_native_item_id`, `Review tag.case_id`, `Review tag.item_reference`, `Review tag.tag_name`, `Review tag.created_by`, and `Review tag.created_at`.
- [X] T029 [US4] Implement asynchronous search creation, bounded result persistence, completeness aggregation, rerun, and deletion in `apps/legalhold/lib/Service/SearchService.php`, `apps/legalhold/lib/BackgroundJob/RunSearchJob.php`, and `apps/legalhold/lib/Controller/SearchController.php`; append case-log events for search actions.
- [X] T030 [US4] Implement authorized item resolution, current details/history/sharing, preserved-file fallback, standard and case-defined tags, and idempotent case-scoped tag assignment/removal in `apps/legalhold/lib/Service/ItemReviewService.php` and `apps/legalhold/lib/Controller/ItemController.php`; append case-log events for item views, downloads, and review-tag changes.
- [X] T031 [US4] Build the search form, asynchronous status/results view, item viewer, and review-tag controls in `apps/legalhold/src/views/Search.vue`, `apps/legalhold/src/views/SearchResults.vue`, and `apps/legalhold/src/views/ItemReview.vue`; display completeness reasons and stable references without treating references as authorization.

**Checkpoint**: Search results and item review work per case with explicit partial-search state and preserved content resolution.

---

## Phase 7: User Story 5 - Export and deliver evidence (Priority: P2)

**Goal**: Build bounded asynchronous native-file exports with load-file and case-log CSVs, retain them for the configured period, and deliver them with visible retry status.

**Independent Test**: Export tagged search results and a separate list of valid, malformed, duplicate, and inaccessible references; inspect package files and checksums, then test successful and failing destination deliveries including a policy-approved private-network endpoint.

### Tests for User Story 5

- [X] T032 [P] [US5] Add behavior tests for 50,000-reference limits, inaccessible-reference reporting, package contents/checksums, retention, response-size bounds, retry deadlines, credential handling, and destination URL/address/redirect policy in `apps/legalhold/tests/Unit/Export/ExportServiceTest.php` and `apps/legalhold/tests/Integration/Delivery/DestinationPolicyTest.php`.

### Implementation for User Story 5

- [X] T033 [US5] Add export, export-item outcome, destination, and delivery migrations/entities/mappers in `apps/legalhold/lib/Migration/VersionDate20261222123000.php` and `apps/legalhold/lib/Db/`; follow `data-model.md` for `Export.state`, `Export.created_at`, `Export.completed_at`, `Export.expires_at`, `Export.package_storage_key`, `Export.failure_summary`, `Destination.protocol`, `Destination.credential_reference`, `Destination.enabled`, `Delivery.state`, `Delivery.attempt_count`, `Delivery.first_attempt_at`, `Delivery.last_attempt_at`, `Delivery.next_retry_at`, `Delivery.response_status`, and `Delivery.response_summary` including its 4 KB cap and the 24-hour retry limit.
- [X] T034 [US5] Implement bounded asynchronous export construction in `apps/legalhold/lib/Service/ExportService.php` and `apps/legalhold/lib/BackgroundJob/BuildExportJob.php`; process at most 50,000 submitted references in batches, omit inaccessible metadata, stream native items and SHA-256 values, write the required load-file fields, include a case-log CSV snapshot, and append export-creation case-log events.
- [X] T035 [US5] Implement WebDAV, S3-compatible, and Relativity destination adapters in `apps/legalhold/lib/Delivery/WebDavDestination.php`, `apps/legalhold/lib/Delivery/S3CompatibleDestination.php`, and `apps/legalhold/lib/Delivery/RelativityDestination.php`; store credentials through server secret facilities and validate endpoint URL, DNS/address, redirects, and policy-approved private-network access on each request.
- [X] T036 [US5] Implement destination tests, delivery queuing, bounded response capture, and backoff retry jobs in `apps/legalhold/lib/Service/DeliveryService.php`, `apps/legalhold/lib/BackgroundJob/DeliverExportJob.php`, and `apps/legalhold/lib/BackgroundJob/RetryDeliveryJob.php`; stop retries within 24 hours, append destination/delivery case-log events, and never log or return credentials.
- [X] T037 [US5] Implement export selection/status/download and destination/delivery OCS endpoints in `apps/legalhold/lib/Controller/ExportController.php`, `apps/legalhold/lib/Controller/DestinationController.php`, and `apps/legalhold/appinfo/routes.php`; enforce case authorization before resolving a package and hide inaccessible item details in outcomes.
- [X] T038 [US5] Build export selection, progress, package download, destination configuration/test, and delivery status views in `apps/legalhold/src/views/Exports.vue` and `apps/legalhold/src/components/DestinationForm.vue`.
- [X] T039 [US5] Add scheduled export-package expiration in `apps/legalhold/lib/BackgroundJob/ExpireExportsJob.php`; use configured retention and remove package bytes without deleting the case log.

**Checkpoint**: Case members can export up to the specified selection ceiling, inspect package and delivery state, and retrieve unexpired packages.

---

## Phase 8: User Story 6 - Close a case with an auditable record (Priority: P2)

**Goal**: Close a case as read-only, release only its own holds, preserve its case log, and emit required administrative audit records.

**Independent Test**: Close a case with active custodians, verify only that case's holds release, verify mutations are refused and the log remains readable/exportable, and confirm audit entries identify actor, action, time, and subject.

### Tests for User Story 6

- [X] T040 [P] [US6] Add behavior tests for closure/read-only enforcement, per-case hold release, delayed preservation cleanup, immutable case-log entries, log export, and administrative audit events in `apps/legalhold/tests/Unit/Service/CaseClosureServiceTest.php` and `apps/legalhold/tests/Integration/Service/CaseLogTest.php`.

### Implementation for User Story 6

- [X] T041 [US6] Implement case closure in `apps/legalhold/lib/Service/CaseClosureService.php` and `apps/legalhold/lib/Controller/CaseController.php`; atomically mark the case read-only, release only its active custodian holds, retain the case log, and allow scheduled preserved-item cleanup only after all cases release the custodian.
- [X] T042 [US6] Emit the FR-032 administrative audit events through the existing `admin_audit` integration from `apps/legalhold/lib/Service/AdministrativeAuditService.php` for case opening, closure, deletion, ownership transfer, custodian changes, hold placement/release, export creation, and delivery.
- [X] T043 [US6] Add paginated case-log access and closed-case read-only/log views in `apps/legalhold/lib/Controller/CaseLogController.php`, `apps/legalhold/appinfo/routes.php`, and `apps/legalhold/src/views/CaseLog.vue`; retain authorized access to closed-case history and completed unexpired exports.

**Checkpoint**: Closed cases reject changes, preserve an attributable history, and release only their own holds.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate integration, generated code, and end-to-end behavior across all stories.

- [X] T044 Run `build/autoloaderchecker.sh` from the repository root after adding PHP files and resolve any reported autoloading errors.
- [X] T045 Run the Legal Hold PHP suite with `NOCOVERAGE=0 ./autotest.sh sqlite apps/legalhold/tests` and the app's established Vue/TypeScript checks; resolve failures in the affected `apps/legalhold/` files.
- [X] T046 Execute the applicable scenarios in `specs/001-legal-hold-ediscovery/quickstart.md` on a disposable live Nextcloud 36 instance, including preservation lifecycle coverage, authorization, notice/silent behavior, partial searches, export/delivery controls, closure, and audit; record any unsupported lifecycle path and resolve it before submission.

**Validation note**: The disposable Nextcloud 36 run verified normal and DAV overwrite/delete preservation, trash expiry survival, authorized snapshot retrieval and SHA-256, multiple case holds, disabled custodians, notices/acknowledgements and silent holds, partial-source searches, export contents/expiry, bounded delivery retry behavior, private HTTPS delivery, closure, case-log retention, and administrator audit events. The instance did not have server-side encryption configured, so encrypted-storage behavior and encryption-specific event ordering were not live-tested; `BeforeNodeWrittenEvent`/`BeforeNodeDeletedEvent` handling is covered by the app lifecycle tests. Direct storage mutations that bypass Nextcloud node events remain outside the supported preservation path as recorded in `plan.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: App boundary is created first; the architecture discussion in T002 must be completed before implementation work.
- **Foundational (Phase 2)**: Depends on setup and blocks all user-story implementation.
- **User Stories (Phase 3+)**: Depend on the foundational phase and follow the specification priority order. The basic case identity/access and case-log foundations support the preservation MVP; User Story 2 completes team and administrator management.
- **Polish (Phase 9)**: Depends on all selected user stories.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. It needs the foundational case context and can then be validated independently for hold preservation.
- **User Story 2 (P1)**: Starts after Phase 2. Case creation/access foundations are already present; this story completes membership, owner operations, UI, and administrator capabilities.
- **User Story 3 (P1)**: Starts after US1 hold records and US2 administrator settings are available.
- **User Story 4 (P1)**: Starts after US1 preservation and Phase 2 authorization; it uses case/custodian APIs from US2.
- **User Story 5 (P2)**: Starts after US4 result items/tags and the foundational case-log service are available for complete package generation.
- **User Story 6 (P2)**: Starts after US1 hold lifecycle; it adds closure, read-only enforcement, and audit integration on top of the foundational case-log service.

### Within Each User Story

- Behavior tests precede implementation tasks.
- Migrations/entities precede services that persist their records.
- Services precede controllers and UI integration.
- Background jobs process long-running searches, exports, deliveries, reminders, and cleanup.
- Verify authorization in server services before resolving case-scoped content.

### Parallel Opportunities

- T001 can run independently; T002 is a gate before implementation.
- After the foundation, the separate US1 and US2 test files can be prepared in parallel; US1 lifecycle implementation can proceed alongside independent US2 UI and administration work once the shared case context exists.
- Within US4, the three source adapters in T025 are separate files; within US5, the three destination adapters in T033 are separate files once their interfaces are agreed.
- US3 notice work and US4 search work can proceed in parallel after their stated dependencies; US6 log work can proceed alongside US5 export construction, with final CSV wiring after both are available.

---

## Parallel Example: User Story 1

```bash
# Prepare the independent preservation behavior test modules in parallel:
Task: "Add PreservationService behavior tests in apps/legalhold/tests/Unit/Service/PreservationServiceTest.php"
Task: "Add file lifecycle integration tests in apps/legalhold/tests/Integration/Listener/FileLifecycleListenerTest.php"

# The preservation service and listener tests use separate files:
Task: "Test PreservationService behavior in apps/legalhold/tests/Unit/Service/PreservationServiceTest.php"
Task: "Test file lifecycle listeners in apps/legalhold/tests/Integration/Listener/FileLifecycleListenerTest.php"
```

## Implementation Strategy

### MVP First (Preservation)

1. Complete Phase 1 architecture alignment and Phase 2 shared foundation.
2. Complete User Story 1 to preserve and recover custodian home files.
3. Validate delete, overwrite, expiry, disabled-account, and multi-case hold scenarios from `quickstart.md`.
4. Add User Story 2's full case-team management if not already included in the minimum case setup needed for the MVP.

### Incremental Delivery

1. Complete Setup + Foundational, then implement US1 preservation.
2. Add US2 case-team and administrator controls, then US3 notices and US4 search/review.
3. Add US3 notices, US4 search/review, and US5 export/delivery on the shared case-log service.
4. Add US6 closure and administrative audit integration, then complete all live-instance validation.

### Parallel Team Strategy

1. Complete Phase 1 alignment and Phase 2 shared services together.
2. Split US1 lifecycle preservation and US2 case-team UI/admin work after the shared case context is stable.
3. Split US3 notifications and US4 search adapters after hold APIs are defined.
4. Develop US5 export/destination adapters alongside US6 closure and audit work; the shared case-log service is already available from Phase 2.

## Notes

- `[P]` marks tasks that can proceed in parallel without editing the same files or depending on unfinished work.
- Every task names its implementation or validation path; data-model citations identify the canonical constraints.
- This feature spans multiple server subsystems; keep implementation changes focused and split review work by subsystem if the resulting change approaches several thousand lines.
