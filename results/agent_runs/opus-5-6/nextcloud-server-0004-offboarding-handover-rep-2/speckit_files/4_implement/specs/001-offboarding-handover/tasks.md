# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec does not ask for them, but `AGENTS.md` requires tests for every logic change, and the plan has a test strategy.

**Organization**: Tasks are grouped by user story. Stories build on each other here; see [Dependencies](#dependencies--execution-order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with other [P] tasks of the same block (different files, no dependency on an unfinished task)
- **[Story]**: the user story the task belongs to
- `R1` to `R21` are decisions in research.md; `FR-n` and `SC-n` are in spec.md
- Paths are relative to the repository root
- Fields are cited as `table.field`; their constraints are defined in data-model.md and not repeated here

## Rules for every task

- **Before T001**: the contributor opens a ticket and gets D1 to D14 (spec.md) confirmed. Agents do not open it themselves.
- New files get an SPDX header. After adding PHP files, run `bash build/autoloaderchecker.sh`.
- Check permissions through `PlanAccessService` before the operation, never only in the interface.
- Write the tests of a block first and see them fail.
- Commit with a Conventional Commits message and an `Assisted-by` trailer. Agents do not add `Signed-off-by`.
- The app stays out of `defaultEnabled` until T162.

---

## Phase 1: Setup

**Purpose**: An empty app that installs, builds and is picked up by the test tools

- [X] T001 Create the app skeleton following `apps/files_reminders`: `apps/offboarding/appinfo/info.xml` (id `offboarding`, namespace `Offboarding`, Nextcloud 36), `apps/offboarding/composer/composer.json` and `apps/offboarding/composer/autoload.php`, `apps/offboarding/img/app.svg` and `apps/offboarding/img/app-dark.svg`, `apps/offboarding/lib/AppInfo/Application.php`
- [X] T002 Register the app in `core/shipped.json` (`shippedApps` only), `.gitignore`, `psalm.xml`, `.tx/config`, `REUSE.toml`, and in `.github/CODEOWNERS` with owners named by the contributor
- [X] T003 [P] Create the shared front-end code: `apps/offboarding/src/services/logger.ts`, `apps/offboarding/src/services/api.ts` (OCS client that exposes `code` and `field` of errors), `apps/offboarding/src/types.ts` (plan object of contracts/ocs-api.md)
- [X] T004 [P] Create the Behat suite: `build/integration/features/bootstrap/OffboardingContext.php` (create plan, set cutoff to now, run cron, read plan), suite `offboarding_features` in `build/integration/behat.php`, and the matrix entry in `.github/workflows/integration-sqlite.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, permissions, audit and notices that every story uses

**⚠️ CRITICAL**: No user story can start before this phase is complete

### Tests

- [X] T005 [P] Database tests in `apps/offboarding/tests/Db/PlanMapperTest.php`: a second open plan for one leaver fails on the unique index, many closed plans are allowed, a conditional update with an old revision or wrong status changes nothing, and only one of two claims wins
- [X] T006 [P] Tests in `apps/offboarding/tests/Service/AccountPrivilegeServiceTest.php`: instance, delegated and offboarding admins and privileged groups are recognised, also when the request comes from outside `allowed_admin_ranges` (R2)
- [X] T007 [P] Permission matrix in `apps/offboarding/tests/Service/PlanAccessServiceTest.php`: every role of contracts/ocs-api.md × `canManage`, `canView`, `canRetry`, `canReadReport`, `canGrantRole`; including the leaver, a former successor, a creator without current authority, a leaver who is an instance admin, and `team_leads_enabled` off (FR-001 to FR-008)
- [X] T008 [P] Tests in `apps/offboarding/tests/Service/NoticeServiceTest.php`: a notice is sent once per recipient and occasion, a retry does not repeat it, and a second plan change notifies again

### Implementation

- [X] T009 Create all 13 tables with the types, defaults and unique indexes of data-model.md in one migration, `apps/offboarding/lib/Migration/Version1000Date20261225000000.php`; index and table names must fit Oracle's limits
- [X] T010 Create `apps/offboarding/lib/Db/Plan.php` and `apps/offboarding/lib/Db/PlanMapper.php` with conditional update, claim, heartbeat and due-plan queries (R3, R4). Constraints per data-model.md: `offboarding_plans.id`, `offboarding_plans.leaver`, `offboarding_plans.successor`, `offboarding_plans.open_leaver`, `offboarding_plans.last_day`, `offboarding_plans.cutoff_time`, `offboarding_plans.cutoff_at`, `offboarding_plans.status`, `offboarding_plans.current_step`, `offboarding_plans.revision`, `offboarding_plans.claim_token`, `offboarding_plans.heartbeat_at`, `offboarding_plans.source`, `offboarding_plans.connector_id`, `offboarding_plans.connector_label`, `offboarding_plans.created_by`, `offboarding_plans.chooser_type`, `offboarding_plans.chooser_id`, `offboarding_plans.admin_confirmed_by`, `offboarding_plans.message`, `offboarding_plans.review_ends_at`, `offboarding_plans.review_done_at`, `offboarding_plans.preview_opened_at`, `offboarding_plans.preview_first_visit_at`, `offboarding_plans.preview_name`, `offboarding_plans.marks_revision`, `offboarding_plans.target_folder_id`, `offboarding_plans.target_name`, `offboarding_plans.files_moved`, `offboarding_plans.cancel_reason`, `offboarding_plans.created_at`, `offboarding_plans.updated_at`, `offboarding_plans.completed_at`
- [X] T011 [P] Create `apps/offboarding/lib/Db/Step.php` and `apps/offboarding/lib/Db/StepMapper.php`. Constraints per data-model.md: `offboarding_steps.plan_id`, `offboarding_steps.step`, `offboarding_steps.state`, `offboarding_steps.attempts`, `offboarding_steps.started_at`, `offboarding_steps.finished_at`, `offboarding_steps.counts`, `offboarding_steps.error_code`
- [X] T012 [P] Create `apps/offboarding/lib/Db/Item.php` and `apps/offboarding/lib/Db/ItemMapper.php` with an idempotent "get or create" by plan, kind and ref. Constraints per data-model.md: `offboarding_items.plan_id`, `offboarding_items.kind`, `offboarding_items.ref`, `offboarding_items.state`, `offboarding_items.reason`, `offboarding_items.data`, `offboarding_items.resolved_by`, `offboarding_items.resolved_at`
- [X] T013 [P] Create `apps/offboarding/lib/Db/Mark.php` and `apps/offboarding/lib/Db/MarkMapper.php`. Constraints per data-model.md: `offboarding_marks.plan_id`, `offboarding_marks.file_id`, `offboarding_marks.created_at`
- [X] T014 [P] Declare the four settings of data-model.md "Settings" in `apps/offboarding/lib/ConfigLexicon.php`
- [X] T015 [P] Create the exceptions in `apps/offboarding/lib/Exception/`: `PlanNotFoundException` (missing and forbidden alike), `PlanConflictException` (with `code`), `InvalidPlanException` (with `code` and `field`), `StepFailedException` (with stable error code)
- [X] T016 [P] Create the delegated admin section `apps/offboarding/lib/Settings/Admin.php`, `apps/offboarding/lib/Settings/AdminSection.php` and `apps/offboarding/templates/settings-admin.php`; `getAuthorizedAppConfig()` returns nothing (data-model.md "Settings")
- [X] T017 Implement `apps/offboarding/lib/Service/AccountPrivilegeService.php` from group membership and `AuthorizedGroupMapper`, independent of the request address (R2)
- [X] T018 Implement `apps/offboarding/lib/Service/PlanAccessService.php`; every method first checks whether the caller is the leaver (R2)
- [X] T019 [P] Implement `apps/offboarding/lib/Service/AuditService.php`, which sends `CriticalActionPerformedEvent` with the operations, actors and exclusions of contracts/occ-events-audit.md (FR-059)
- [X] T020 [P] Create the five event classes of contracts/occ-events-audit.md in `apps/offboarding/lib/Events/`, exposing only the three IDs (FR-061)
- [X] T021 Implement `apps/offboarding/lib/Service/NoticeService.php`, `apps/offboarding/lib/Service/MailService.php` and the base of `apps/offboarding/lib/Notification/Notifier.php`. Sent notices are stored as items of kind `notice`. Addition to data-model.md `offboarding_items.ref`: for occasions that can recur, the `<type>` part includes the plan revision, for example `plan_updated.r4:ben`
- [X] T022 Register the lexicon and notifier in `apps/offboarding/lib/AppInfo/Application.php` and the settings classes in `apps/offboarding/appinfo/info.xml`

**Checkpoint**: The app installs on SQLite and PostgreSQL, the Offboarding section can be delegated, and the permission matrix passes

---

## Phase 3: User Story 1 - Team lead plans an offboarding and the handover happens on time (Priority: P1) 🎯 MVP, part 1

**Goal**: A manager creates, changes and cancels a plan. At cutoff the leaver is locked out, and files and outgoing shares continue under the successor.

**Independent Test**: quickstart.md scenarios 1 and 2, with an account that holds files and one share of each kind.

**Not for production before Phase 4**: without personal folders, everything would be handed over.

### Tests for User Story 1

- [X] T023 [P] [US1] Add tests for the new operations to `apps/files/tests/Service/OwnershipTransferServiceTest.php`: move into a new folder of a non-empty home, mounts neither followed nor moved, resume after an interrupted child, `(retry N)` when a child exists on both sides, versions and file IDs kept, and share reassignment including expired shares, policy refusal, successor as recipient and re-shares of foreign items (R6, R7). Existing tests stay unchanged
- [X] T024 [P] [US1] Add tests to `apps/dav/tests/unit/Service/AbsenceServiceTest.php`: no end job for `9999-12-31`, end job for normal dates, and the absence is returned for a disabled account (R13)
- [X] T025 [P] [US1] Tests in `apps/offboarding/tests/Service/PlanServiceTest.php`: validation, immediate confirmation, replacing an open plan, stale revision, edit against cutoff, confirmation by another instance admin, last enabled instance admin, daylight-saving changes, and recipients of each notice (FR-009 to FR-017)
- [X] T026 [P] [US1] Tests in `apps/offboarding/tests/Controller/PlanControllerTest.php`: status codes and bodies of contracts/ocs-api.md "Plans", identical `404` for missing and forbidden, and `message` hidden from people who may not see it
- [X] T027 [P] [US1] Tests in `apps/offboarding/tests/Cutoff/CutoffRunnerTest.php`: order, failure in every step, resume at the failed step, lost claim stops the runner, stale heartbeat, `done_with_exceptions` never shown as full success, and all due accounts locked before any files move (R4)
- [X] T028 [P] [US1] Tests in `apps/offboarding/tests/Cutoff/Step/` for `DisableStepTest.php`, `TransferFilesStepTest.php`, `OutgoingSharesStepTest.php` and `OutOfOfficeStepTest.php`: result, repeat without effect, and failure between items; wipe tokens survive step 1; no file moves if the successor is unusable or lacks space, or if personal marks remain
- [X] T029 [P] [US1] Behat scenarios in `build/integration/offboarding_features/plans.feature` and `build/integration/offboarding_features/cutoff.feature`: acceptance scenarios 1 to 7 of the story, and each share type before and after cutoff

### Implementation for User Story 1

**Changes to existing apps**

- [X] T030 [US1] Extract shared code in `apps/files/lib/Service/OwnershipTransferService.php` and add `analyseForHandover()` and `moveHomeContents()` with typed results, a progress callback per item and resumable per-child records; `transfer()` keeps its behaviour (R6, FR-088)
- [X] T031 [US1] Add `collectOutgoingShares()` and `reassignShare()` to `apps/files/lib/Service/OwnershipTransferService.php` for all share types with a provider, with the policy fallback and special cases of R7
- [X] T032 [P] [US1] Skip the end job in `apps/dav/lib/Service/AbsenceService.php` for dates outside the 32-bit range of `jobs.last_checked` (R13)

**Plans**

- [X] T033 [US1] Implement create, update, cancel and confirm in `apps/offboarding/lib/Service/PlanService.php` as the only writer of plans: conditional update first, then events, audit and notices. Apply data-model.md "Validation" and "Status". Step rows are created on save
- [X] T034 [P] [US1] Implement the successor search in `apps/offboarding/lib/Service/SuccessorSearchService.php`: *Me* first, and the instance's lookup and enumeration rules for people who are not admins (FR-016)
- [X] T035 [P] [US1] Implement `apps/offboarding/lib/Service/PlanWarningService.php` (warning codes of contracts/ocs-api.md) and `apps/offboarding/lib/BackgroundJob/CheckOpenPlans.php`, which refreshes warnings daily and alerts managers (FR-018)
- [X] T036 [US1] Implement `apps/offboarding/lib/Listener/UserDeletedListener.php` and `apps/offboarding/lib/Listener/UserChangedListener.php`: data-model.md "Retention" for leaver, successor and creator, and an alert when a successor is disabled
- [X] T037 [US1] Implement `apps/offboarding/lib/Controller/PlanController.php` (plans, confirm, successors, account plan) and `apps/offboarding/lib/ResponseDefinitions.php` per contracts/ocs-api.md "Plans", with password confirmation where marked PC

**Cutoff**

- [X] T038 [US1] Implement `apps/offboarding/lib/Cutoff/ICutoffStep.php`, `apps/offboarding/lib/Cutoff/StepResult.php`, `apps/offboarding/lib/Cutoff/StepRegistry.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php`. The registry holds the fixed order of FR-037; at claim, missing step rows are added. Before each step the runner re-reads the plan and checks its claim; a failed step stops the run and alerts people (FR-037 to FR-039, R4)
- [X] T039 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/DisableStep.php`: last-enabled-admin check under a lock, disable, then invalidate all tokens except wipe tokens, and delete remembered logins (FR-040, R5)
- [X] T040 [US1] Implement `apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php`: check successor, space, encryption and end-to-end encrypted content; fail if any row in `offboarding_marks` remains; store all outgoing shares as items; fix a safe, unused folder name; then move (FR-041 to FR-044, R6)
- [X] T041 [US1] Implement `apps/offboarding/lib/Cutoff/Step/OutgoingSharesStep.php`: reassign each stored share and record outcome, reason and the flags `during_handover`, `policy_exception` and `expired` (FR-045 to FR-047, R7)
- [X] T042 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php` with the template as plain-text replacement and the shortened fields of R13 (FR-054, FR-055)
- [X] T043 [US1] Implement `apps/offboarding/lib/BackgroundJob/DispatchDuePlans.php` (time-sensitive; step 1 inline for all due plans, then one job each; stale heartbeats become `failed`) and `apps/offboarding/lib/BackgroundJob/RunCutoff.php` (FR-036, R4). Plans waiting for admin confirmation are not started
- [X] T044 [US1] Implement retry in `apps/offboarding/lib/Service/PlanService.php` and `POST /plans/{id}/retry` in `apps/offboarding/lib/Controller/PlanController.php`: a new successor is allowed only until files have moved and becomes the choice of the person retrying (FR-008, FR-044)
- [X] T045 [P] [US1] Implement `apps/offboarding/lib/Command/ListPlans.php` and `apps/offboarding/lib/Command/RetryPlan.php` per contracts/occ-events-audit.md (FR-086), with tests in `apps/offboarding/tests/Command/`
- [X] T046 [P] [US1] Implement `apps/offboarding/lib/SetupChecks/BackgroundJobMode.php` and `apps/offboarding/lib/SetupChecks/NeedNotificationsApp.php`, with tests in `apps/offboarding/tests/SetupChecks/`
- [X] T047 [US1] Register jobs and commands in `apps/offboarding/appinfo/info.xml`, and steps, listeners and setup checks in `apps/offboarding/lib/AppInfo/Application.php`. Add plan and failure notices to `apps/offboarding/lib/Notification/Notifier.php`

**Interface**

- [X] T048 [US1] Add *Start offboarding* to Accounts: `apps/offboarding/src/accounts-action.ts`, `apps/offboarding/src/components/PlanDialog.vue` with `PlanDialog.spec.ts`, `apps/offboarding/lib/Listener/AccountsScriptListener.php`, and the entry in `vite.config.ts`. The dialog covers create, change, cancel, the immediate-closure warning and an existing plan (R20)
- [X] T049 [US1] Create the app page: `apps/offboarding/lib/Controller/PageController.php`, `apps/offboarding/templates/main.php`, `apps/offboarding/src/main.ts`, `apps/offboarding/src/store/plans.ts`, `apps/offboarding/src/views/PlansView.vue`, `apps/offboarding/src/views/PlanDetailView.vue` (steps, results, warnings, confirm, retry) with specs, and the entry in `vite.config.ts`. The navigation entry shows only for people with something there
- [X] T050 [US1] Playwright tests in `tests/playwright/e2e/offboarding/plan.spec.ts`: start, change and cancel a plan, immediate confirmation, and keyboard-only use of the dialog
- [X] T051 [US1] Generate `apps/offboarding/openapi.json` with `bash build/openapi-checker.sh`, then run quickstart.md scenarios 1 and 2 on a live instance

**Checkpoint**: Plans run from Accounts to a completed cutoff, and a failed run can be resumed

---

## Phase 4: User Story 2 - The leaver keeps personal things personal (Priority: P1) 🎯 MVP, part 2

**Goal**: The leaver marks personal folders, downloads them and finishes the review. The folders are never shown to others and are deleted at cutoff.

**Independent Test**: quickstart.md scenario 3 through the API, plan views, report data and storage. The parts that browse the preview are checked in Phase 5.

### Tests for User Story 2

- [X] T052 [P] [US2] Tests in `tests/lib/Log/Audit/PathRedactionTest.php` and `apps/admin_audit/tests/Actions/ActionTest.php`: paths become `[redacted]` only while active, IDs stay, and redaction ends after an exception (R10)
- [X] T053 [P] [US2] Tests in `apps/offboarding/tests/Preview/PersonalFilterTest.php`: nested, renamed, moved and deleted marks, items deleted before and after marking, unmarking, and "hidden" whenever the answer is unclear (R10)
- [X] T054 [P] [US2] Tests in `apps/offboarding/tests/Service/PersonalFolderServiceTest.php`: root, mounts and shared folders refused, nested marks counted once, number of affected recipients, and refusal once cutoff started
- [X] T055 [P] [US2] Database and storage tests in `apps/offboarding/tests/Cutoff/Step/DeletePersonalStepTest.php`: folder, versions and trash gone, foreign mounts untouched, resume after an interruption, unknown trash or version back end fails, and no path in any logged event
- [X] T056 [P] [US2] Tests in `apps/offboarding/tests/Controller/LeaverControllerTest.php`: only the caller's own plan is reachable, error codes of contracts/ocs-api.md "The leaver", and safe, unique ZIP entry names
- [X] T057 [P] [US2] Behat scenarios in `build/integration/offboarding_features/personal.feature` with the marker names of quickstart.md: acceptance scenarios 4 to 7, and review by confirmation and by elapsed window

### Implementation for User Story 2

- [X] T058 [US2] Create `lib/private/Log/Audit/PathRedaction.php` and use it in `apps/admin_audit/lib/Actions/Action.php` (R10)
- [X] T059 [P] [US2] Create `apps/offboarding/lib/Db/Deletion.php` and `apps/offboarding/lib/Db/DeletionMapper.php`. Constraints per data-model.md: `offboarding_deletions.plan_id`, `offboarding_deletions.file_id`, `offboarding_deletions.parent_file_id`, `offboarding_deletions.deleted_at`, `offboarding_deletions.personal`, `offboarding_deletions.mark_file_id`, `offboarding_deletions.before_plan`
- [X] T060 [US2] Implement `apps/offboarding/lib/Preview/PersonalFilter.php`, the only place that decides whether an item is personal (R8, R10)
- [X] T061 [US2] Implement `apps/offboarding/lib/Listener/DeletionListener.php`: record each deletion by a leaver with an open plan, including its parent and whether it was personal (R10)
- [X] T062 [US2] Implement `apps/offboarding/lib/Service/PersonalFolderService.php`: check, mark, unmark, list, count and size, tagging of recorded and older deletions, and the `marks_revision` increase (FR-019 to FR-022)
- [X] T063 [US2] Implement `apps/offboarding/lib/Service/PreviewStateService.php` (open state per request from plan and time) and `apps/offboarding/lib/BackgroundJob/OpenPreviews.php` (move to `in_handover`, audit the first opening), with tests in `apps/offboarding/tests/Service/PreviewStateServiceTest.php` (FR-023)
- [X] T064 [P] [US2] Implement `apps/offboarding/lib/BackgroundJob/SendReminders.php` with tests in `apps/offboarding/tests/BackgroundJob/SendRemindersTest.php`: once, 3 days before cutoff; if less time remains, `apps/offboarding/lib/Service/PlanService.php` includes the text in the plan notice (FR-026)
- [X] T065 [US2] Implement `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php` in the order of R10 with marks removed last; store only count and size (FR-027)
- [X] T066 [US2] Implement `apps/offboarding/lib/Controller/LeaverController.php`: `/me`, marks, review and `personal.zip` per contracts/ocs-api.md "The leaver", and extend `apps/offboarding/lib/ResponseDefinitions.php`
- [X] T067 [P] [US2] Implement `apps/offboarding/lib/Dav/PropFindPlugin.php` for `offboarding-personal` per contracts/files-preview.md, sent only to the leaver, with tests in `apps/offboarding/tests/Dav/PropFindPluginTest.php`
- [X] T068 [US2] Return `personal`, `preview` and the review state in the plan object in `apps/offboarding/lib/Controller/PlanController.php`, and ignore personal folders in the `encrypted_content` warning in `apps/offboarding/lib/Service/PlanWarningService.php`
- [X] T069 [US2] Register the step, listener, jobs and DAV plugin in `apps/offboarding/lib/AppInfo/Application.php` and `apps/offboarding/appinfo/info.xml`, and add the reminder to `apps/offboarding/lib/Notification/Notifier.php`
- [X] T070 [US2] Add the Files actions *Mark as personal* and *Remove personal mark* with the dialog text of FR-025: `apps/offboarding/src/files-init.ts`, `apps/offboarding/src/files_actions/markPersonalAction.ts`, `apps/offboarding/src/files_actions/unmarkPersonalAction.ts` with specs, `apps/offboarding/lib/Listener/FilesScriptListener.php`, and the entry in `vite.config.ts`. Not registered in the contexts excluded by R20
- [X] T071 [US2] Create `apps/offboarding/src/views/MyOffboardingView.vue` with a spec: date, successor, summary, personal folders, ZIP download, finish review, and the information of FR-024
- [X] T072 [US2] Playwright test in `tests/playwright/e2e/offboarding/personal.spec.ts`: mark, unmark, download and finish the review
- [X] T073 [US2] Regenerate `apps/offboarding/openapi.json` and run quickstart.md scenario 3 on a live instance, leaving out the preview parts

**Checkpoint**: MVP. Handover works and personal folders stay private

---

## Phase 5: User Story 3 - The successor previews what is coming (Priority: P2)

**Goal**: A live, read-only view of the leaver's non-personal files, with notes, deleted items, versions and helper access.

**Independent Test**: quickstart.md scenario 4 on the web and with a sync client, plus the preview parts of scenario 3.

### Tests for User Story 3

- [X] T074 [P] [US3] Tests in `apps/offboarding/tests/Preview/HandoverStorageTest.php`: every write refused, personal paths missing by path, the waiting state shows one file, and no quota used
- [X] T075 [P] [US3] Tests in `apps/offboarding/tests/Preview/HandoverCacheTest.php`: each method named in R8 filters personal items, folder sizes exclude them, and a new mark changes the ETag
- [X] T076 [P] [US3] Tests in `apps/offboarding/tests/Preview/MountProvidersTest.php`: presence per contracts/files-preview.md, name collisions and unsafe names, own root identity (`getMountsForFileId()` never returns the successor), and at most one indexed or cached lookup for people without a plan
- [X] T077 [P] [US3] Tests in `apps/offboarding/tests/Controller/PreviewControllerTest.php` and `apps/offboarding/tests/Controller/HelperControllerTest.php`: `404` for personal items, a closed preview and former successors; items deleted before the plan never listed; sharing restrictions; path traversal in `path` refused
- [X] T078 [P] [US3] Behat scenarios in `build/integration/offboarding_features/preview.feature`: acceptance scenarios 1 to 6, every request of contracts/files-preview.md "Behaviour", and scenarios 1 to 3 of User Story 2

### Implementation for User Story 3

- [X] T079 [P] [US3] Create `apps/offboarding/lib/Db/Note.php` and `apps/offboarding/lib/Db/NoteMapper.php`. Constraints per data-model.md: `offboarding_notes.plan_id`, `offboarding_notes.file_id`, `offboarding_notes.text`, `offboarding_notes.updated_at`
- [X] T080 [P] [US3] Create `apps/offboarding/lib/Db/Helper.php` and `apps/offboarding/lib/Db/HelperMapper.php`. Constraints per data-model.md: `offboarding_helpers.plan_id`, `offboarding_helpers.file_id`, `offboarding_helpers.recipient_type`, `offboarding_helpers.recipient`, `offboarding_helpers.created_by`, `offboarding_helpers.mount_name`, `offboarding_helpers.share_id`
- [X] T081 [US3] Implement `apps/offboarding/lib/Preview/HandoverStorage.php` and `apps/offboarding/lib/Preview/HandoverCache.php` with the read-only mask, the filter in both layers and the waiting file (FR-029 to FR-031, R8)
- [X] T082 [US3] Implement `apps/offboarding/lib/Preview/HandoverMount.php` and `apps/offboarding/lib/Preview/SuccessorMountProvider.php` with their own root identity, and set `preview_name` when the plan is saved in `apps/offboarding/lib/Service/PlanService.php` (FR-028, R8)
- [X] T083 [US3] Implement `apps/offboarding/lib/Service/HelperService.php` and `apps/offboarding/lib/Preview/HelperMountProvider.php`: sharing rules of R9, and removal when a plan is cancelled, the successor changes or an item becomes personal (FR-032 to FR-034)
- [X] T084 [US3] Implement `apps/offboarding/lib/Service/NoteService.php` with tests in `apps/offboarding/tests/Service/NoteServiceTest.php`, the note routes in `apps/offboarding/lib/Controller/LeaverController.php`, and the `offboarding-note` property in `apps/offboarding/lib/Dav/PropFindPlugin.php` (FR-035)
- [X] T085 [US3] Implement `apps/offboarding/lib/Service/PreviewContentService.php` and `apps/offboarding/lib/Controller/PreviewController.php`: notes, deleted items and versions, read-only and sent as attachments, per contracts/ocs-api.md "The successor" (R10)
- [X] T086 [P] [US3] Implement `apps/offboarding/lib/Controller/HelperController.php` per contracts/ocs-api.md, and list helpers for the leaver in `GET /me` in `apps/offboarding/lib/Controller/LeaverController.php`
- [X] T087 [US3] Extend cutoff: delete notes in personal folders in `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php`, update changed file IDs of notes in `apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php`, and turn helpers into read-only shares in `apps/offboarding/lib/Cutoff/Step/OutgoingSharesStep.php`; extend the step tests for repeat runs
- [X] T088 [P] [US3] Implement `apps/offboarding/lib/Listener/GroupDeletedListener.php`: remove helpers of the group (data-model.md "Retention"), with a test in `apps/offboarding/tests/Listener/GroupDeletedListenerTest.php`
- [X] T089 [US3] Register mount providers and the listener in `apps/offboarding/lib/AppInfo/Application.php`, notify the successor when the preview opens in `apps/offboarding/lib/BackgroundJob/OpenPreviews.php` and `apps/offboarding/lib/Notification/Notifier.php`, and record the first visit in `offboarding_plans.preview_first_visit_at`
- [X] T090 [US3] Create the Files sidebar tab `apps/offboarding/src/files-sidebar.ts` and `apps/offboarding/src/views/HandoverSidebarTab.vue` with a spec (notes for leaver and successor, versions, *Share with helpers*), and the entry in `vite.config.ts`
- [X] T091 [US3] Create `apps/offboarding/src/views/HandoversView.vue` with a spec: current handovers of the successor, preview state, deleted items and helpers
- [X] T092 [US3] Playwright test in `tests/playwright/e2e/offboarding/preview.spec.ts`: waiting state, open preview, note, helper, and access ending on cancel
- [X] T093 [US3] Regenerate `apps/offboarding/openapi.json`; run quickstart.md scenario 4 and the preview parts of scenario 3 on a live instance, including a desktop client

**Checkpoint**: The successor can prepare the handover, and nothing personal is visible

---

## Phase 6: User Story 4 - Team roles and incoming shares pass on without surprises (Priority: P2)

**Goal**: Permitted roles pass on. The rest, and items shared with the leaver, wait for the right person with one click.

**Independent Test**: quickstart.md scenario 5, once with a team lead's plan and once with an instance admin's.

### Tests for User Story 4

- [X] T094 [P] [US4] Tests in `apps/offboarding/tests/Service/RoleHandoverServiceTest.php`: the full table of R11 for every kind of chooser, privileged and external groups, chooser disabled or no longer entitled, roles already held, repeat run, and the leaver's memberships unchanged
- [X] T095 [P] [US4] Tests in `apps/offboarding/tests/Service/ReshareOfferServiceTest.php` and `apps/offboarding/tests/Controller/ReshareControllerTest.php`: permissions are the intersection of R12, refusal if the original is gone or sharing is no longer allowed, only the sharer may accept, and accepting twice creates one share
- [X] T096 [P] [US4] Behat scenarios in `build/integration/offboarding_features/roles.feature` and `build/integration/offboarding_features/incoming_shares.feature`: acceptance scenarios 1 to 5

### Implementation for User Story 4

- [X] T097 [US4] Implement `apps/offboarding/lib/Service/RoleHandoverService.php` and `apps/offboarding/lib/Cutoff/Step/RolesStep.php`; confirm each grant by re-reading membership and store the rest as `outstanding` with a reason (FR-049 to FR-053, R11)
- [X] T098 [US4] Add `POST /plans/{id}/roles/{itemId}/grant` to `apps/offboarding/lib/Controller/PlanController.php`, with password confirmation, entitlement checked at that moment, and `409 privileged_group` (FR-052)
- [X] T099 [P] [US4] Implement `apps/offboarding/lib/Service/ReshareOfferService.php` and `apps/offboarding/lib/Cutoff/Step/IncomingSharesStep.php`: one offer per direct share, sharers who are disabled or remote counted as `unavailable` (FR-048, R12)
- [X] T100 [US4] Implement `apps/offboarding/lib/Controller/ReshareController.php` per contracts/ocs-api.md "After cutoff"
- [X] T101 [US4] Register both steps in `apps/offboarding/lib/AppInfo/Application.php`, add the offer with its one-click action to `apps/offboarding/lib/Notification/Notifier.php`, and mark outstanding roles of deleted groups in `apps/offboarding/lib/Listener/GroupDeletedListener.php`
- [X] T102 [US4] Show outstanding roles with *Grant* in `apps/offboarding/src/views/PlanDetailView.vue` (component `apps/offboarding/src/components/OutstandingRoles.vue` with a spec), and create `apps/offboarding/src/views/ReshareOfferView.vue` as target of the notification
- [X] T103 [US4] Regenerate `apps/offboarding/openapi.json` and run quickstart.md scenario 5 on a live instance

**Checkpoint**: No successor gains a role or item that nobody entitled approved (SC-006)

---

## Phase 7: User Story 5 - The HR system drives plans (Priority: P2)

**Goal**: Signed HR events create, move and cancel plans; status goes back by callback or polling.

**Independent Test**: quickstart.md scenario 6 with a test sender and a test receiver.

### Tests for User Story 5

- [X] T104 [P] [US5] Tests in `apps/offboarding/tests/Hr/SignatureVerifierTest.php`: valid, missing, wrong and stale signatures, changed body or timestamp, a poll signature used for another event, and an unknown connector (R15)
- [X] T105 [P] [US5] Tests in `apps/offboarding/tests/Controller/HrEventControllerTest.php`: every status of contracts/hr-connector-api.md, identical `401` bodies, check order of R15, separate rate budgets, repeats after blanking, and unsigned samples without any effect
- [X] T106 [P] [US5] Tests in `apps/offboarding/tests/Hr/AccountMatcherTest.php`: none, one and several matches, system against primary email, letter case, changeable addresses, and confirmations that expire when an address changes (R14)
- [X] T107 [P] [US5] Tests in `apps/offboarding/tests/Hr/EventProcessorTest.php`: order of receipt, waiting behind a held event, manual plan taken over, another connector's plan, too late, no plan, unusable successor, instance admin as leaver, and resolve and dismiss (FR-066 to FR-070)
- [X] T108 [P] [US5] Tests in `apps/offboarding/tests/Hr/DestinationPolicyTest.php` and `apps/offboarding/tests/Hr/CallbackClientTest.php` with a fake resolver and a local server: every address class of R17, changing DNS answers, IPv6 and mapped addresses, redirects per hop, proxy, 2 KiB limit, and the retry times of FR-080
- [X] T109 [P] [US5] Tests in `apps/offboarding/tests/Controller/ConnectorControllerTest.php`: secret returned only on creation and rotation, internal destination refused for offboarding admins, state changes, and a test event without effects
- [X] T110 [P] [US5] Behat scenarios in `build/integration/offboarding_features/hr.feature`: acceptance scenarios 1 to 7

### Implementation for User Story 5

**Data**

- [X] T111 [P] [US5] Create `apps/offboarding/lib/Db/Connector.php` and `apps/offboarding/lib/Db/ConnectorMapper.php`. Constraints per data-model.md: `offboarding_connectors.public_id`, `offboarding_connectors.name`, `offboarding_connectors.product`, `offboarding_connectors.mapping`, `offboarding_connectors.secret`, `offboarding_connectors.state`, `offboarding_connectors.resume_state`, `offboarding_connectors.capture_until`, `offboarding_connectors.default_callback_url`, `offboarding_connectors.created_by`, `offboarding_connectors.created_at`
- [X] T112 [P] [US5] Create `apps/offboarding/lib/Db/Destination.php` and `apps/offboarding/lib/Db/DestinationMapper.php`. Constraints per data-model.md: `offboarding_destinations.connector_id`, `offboarding_destinations.scheme`, `offboarding_destinations.host`, `offboarding_destinations.port`, `offboarding_destinations.internal`, `offboarding_destinations.approved_by`, `offboarding_destinations.approved_at`
- [X] T113 [P] [US5] Create `apps/offboarding/lib/Db/HrEvent.php` and `apps/offboarding/lib/Db/HrEventMapper.php`. Constraints per data-model.md: `offboarding_hr_events.connector_id`, `offboarding_hr_events.event_id`, `offboarding_hr_events.type`, `offboarding_hr_events.employee_key`, `offboarding_hr_events.payload`, `offboarding_hr_events.status`, `offboarding_hr_events.reason`, `offboarding_hr_events.plan_id`, `offboarding_hr_events.callback_url`, `offboarding_hr_events.received_at`, `offboarding_hr_events.processed_at`
- [X] T114 [P] [US5] Create `apps/offboarding/lib/Db/Callback.php` and `apps/offboarding/lib/Db/CallbackMapper.php`. Constraints per data-model.md: `offboarding_callbacks.event_id`, `offboarding_callbacks.plan_id`, `offboarding_callbacks.body`, `offboarding_callbacks.state`, `offboarding_callbacks.attempts`, `offboarding_callbacks.next_attempt_at`, `offboarding_callbacks.first_attempt_at`, `offboarding_callbacks.last_attempt_at`, `offboarding_callbacks.last_http_status`, `offboarding_callbacks.last_response`
- [X] T115 [P] [US5] Create `apps/offboarding/lib/Db/Sample.php`, `apps/offboarding/lib/Db/SampleMapper.php`, `apps/offboarding/lib/Db/AccountMatch.php` and `apps/offboarding/lib/Db/AccountMatchMapper.php`. Constraints per data-model.md: `offboarding_samples.connector_id`, `offboarding_samples.body`, `offboarding_samples.received_at`, `offboarding_matches.connector_id`, `offboarding_matches.address`, `offboarding_matches.uid`, `offboarding_matches.system_email`, `offboarding_matches.primary_email`, `offboarding_matches.confirmed_by`, `offboarding_matches.confirmed_at`

**Receiving**

- [X] T116 [P] [US5] Implement `apps/offboarding/lib/Hr/SignatureVerifier.php` for events and polling, including the dummy key for unknown connectors (FR-062, FR-064, R15)
- [X] T117 [P] [US5] Implement `apps/offboarding/lib/Hr/PayloadMapper.php` with presets per product, with tests in `apps/offboarding/tests/Hr/PayloadMapperTest.php` (FR-063, FR-072)
- [X] T118 [P] [US5] Implement `apps/offboarding/lib/Hr/AccountMatcher.php` (FR-067, FR-068, R14)
- [X] T119 [US5] Implement `apps/offboarding/lib/Hr/EventIntake.php` and the event route in `apps/offboarding/lib/Controller/HrEventController.php`: raw body read once, check order of R15, samples, first signed event makes the connector Live, and hourly audit summary of rejected requests (FR-062 to FR-065, FR-071, FR-073, FR-074)
- [X] T120 [US5] Implement `apps/offboarding/lib/Hr/EventProcessor.php` and `apps/offboarding/lib/BackgroundJob/ProcessHrEvents.php`, changing plans only through `apps/offboarding/lib/Service/PlanService.php` with the connector as actor (FR-065 to FR-070, R16)

**Status back**

- [X] T121 [P] [US5] Implement `apps/offboarding/lib/Hr/DestinationPolicy.php` using `OC\Net\IpAddressClassifier` and the extra ranges of R17 (FR-078, FR-079)
- [X] T122 [US5] Implement `apps/offboarding/lib/Hr/CallbackClient.php` with pinned connections and redirects followed hop by hop. If pinning cannot be enforced behind a proxy, the callback fails (R17)
- [X] T123 [US5] Implement `apps/offboarding/lib/Service/CallbackQueueService.php` (queue on status change for the latest processed event of the plan, fixed message texts) and `apps/offboarding/lib/BackgroundJob/SendCallbacks.php` (order per plan, retry times, blocked and paused handling) (FR-077, FR-080)
- [X] T124 [US5] Add polling to `apps/offboarding/lib/Controller/HrEventController.php` per contracts/hr-connector-api.md "Poll" (FR-081, FR-082)

**Managing connectors**

- [X] T125 [US5] Implement `apps/offboarding/lib/Service/ConnectorService.php`: create, change, rotate, pause, resume, delete, capture, destinations, test event, resolve and dismiss, each audited without secrets (FR-069, FR-072 to FR-076)
- [X] T126 [US5] Implement `apps/offboarding/lib/Controller/ConnectorController.php` per the connector rows of contracts/ocs-api.md "Administration", and extend `apps/offboarding/lib/ResponseDefinitions.php`
- [X] T127 [P] [US5] Implement `apps/offboarding/lib/Command/ListConnectors.php` per contracts/occ-events-audit.md (FR-086), with a test that the secret is never printed in `apps/offboarding/tests/Command/ListConnectorsTest.php`
- [X] T128 [P] [US5] Implement `apps/offboarding/lib/BackgroundJob/Cleanup.php` with tests in `apps/offboarding/tests/BackgroundJob/CleanupTest.php`: blank payloads and responses beyond the last 500 events per connector but keep the rows, and end expired sample capture (FR-065, FR-073, FR-085)
- [X] T129 [US5] Register jobs and the command in `apps/offboarding/appinfo/info.xml` and the plan status listener in `apps/offboarding/lib/AppInfo/Application.php`; add held, unmatched and takeover notices to `apps/offboarding/lib/Notification/Notifier.php`
- [X] T130 [US5] Create the connector page: `apps/offboarding/src/settings-admin.ts`, `apps/offboarding/src/views/AdminSettings.vue`, `apps/offboarding/src/components/ConnectorList.vue`, `apps/offboarding/src/components/ConnectorDialog.vue` (mapping from samples shown as text, secret shown once, note about informing the leaver first), `apps/offboarding/src/components/DeliveryLog.vue` (last 500 events, resolve, dismiss; FR-085) with specs, and the entry in `vite.config.ts`
- [X] T131 [US5] Show *From HR (\<product\>)* and the hint that HR may change the plan again in `apps/offboarding/src/views/PlansView.vue` and `apps/offboarding/src/components/PlanDialog.vue` (FR-066, FR-070)
- [X] T132 [US5] Regenerate `apps/offboarding/openapi.json` and run quickstart.md scenario 6 on a live instance, also behind a proxy

**Checkpoint**: Only validly signed events have an effect, and callbacks reach only approved destinations (SC-007)

---

## Phase 8: User Story 6 - Everyone can see what happened (Priority: P3)

**Goal**: A report for successor and creator, activity entries, a complete audit trail and aggregate figures.

**Independent Test**: The report and audit parts of quickstart.md scenario 7, after one clean cutoff and one with failure and retry.

### Tests for User Story 6

- [X] T133 [P] [US6] Tests in `apps/offboarding/tests/Report/ReportBuilderTest.php`: every item of FR-058, failed shares with reasons, highlighted shares from the handover period, "no review took place", retried steps, and no names of incoming items or personal folders
- [X] T134 [P] [US6] Tests in `apps/offboarding/tests/Controller/ReportControllerTest.php` and `apps/offboarding/tests/Cutoff/Step/ReportStepTest.php`: access per FR-057 on each request, recipients of FR-056 including the replacement by offboarding admins, one message each after a retry, and mail with a link only
- [X] T135 [P] [US6] Tests in `apps/offboarding/tests/Report/PdfRendererTest.php`: names with markup are escaped, and no remote or local file is loaded (R18)
- [X] T136 [P] [US6] Behat scenarios in `build/integration/offboarding_features/report.feature` and `build/integration/offboarding_features/audit.feature`: acceptance scenarios 1 to 3, and every operation of contracts/occ-events-audit.md with its actor

### Implementation for User Story 6

- [X] T137 [US6] Implement `apps/offboarding/lib/Report/ReportBuilder.php` from stored steps and items (FR-046, FR-058)
- [X] T138 [US6] Implement `apps/offboarding/lib/Cutoff/Step/ReportStep.php` (FR-056) and assert in `apps/offboarding/tests/Cutoff/StepRegistryTest.php` that all eight steps of FR-037 are registered in order
- [X] T139 [US6] Implement `GET /plans/{id}/report` in `apps/offboarding/lib/Controller/ReportController.php` (FR-057)
- [ ] T140 [US6] Add `dompdf/dompdf` 3.1.6 through a separate pull request in `nextcloud/3rdparty`, opened by the contributor, then update the `3rdparty` submodule. Only T135 and T141 wait for this
- [X] T141 [US6] Implement `apps/offboarding/lib/Report/PdfRenderer.php` with `apps/offboarding/templates/report-pdf.php`, hardened per R18, and `GET /plans/{id}/report.pdf` in `apps/offboarding/lib/Controller/ReportController.php`
- [X] T142 [P] [US6] Implement `apps/offboarding/lib/Activity/Provider.php`, `apps/offboarding/lib/Activity/Filter.php`, `apps/offboarding/lib/Activity/Setting.php` and `apps/offboarding/lib/Listener/ActivityListener.php` with tests in `apps/offboarding/tests/Activity/` (FR-060)
- [X] T143 [P] [US6] Implement `apps/offboarding/lib/Service/TelemetryService.php` with tests in `apps/offboarding/tests/Service/TelemetryServiceTest.php`: only the aggregates of FR-087. Sending them needs a change in `survey_client`, outside this repository
- [X] T144 [US6] Register the report step in `apps/offboarding/lib/AppInfo/Application.php`, the activity classes in `apps/offboarding/appinfo/info.xml`, and the report notice in `apps/offboarding/lib/Notification/Notifier.php`
- [X] T145 [US6] Create `apps/offboarding/src/views/ReportView.vue` with a spec: all report sections, PDF download, and the note that links were briefly unavailable during cutoff
- [X] T146 [US6] Regenerate `apps/offboarding/openapi.json` and check the report and audit parts of quickstart.md scenario 7 on a live instance

**Checkpoint**: Report, PDF and audit log match what happened

---

## Phase 9: User Story 7 - Admins configure and operate the feature (Priority: P3)

**Goal**: Instance admins delegate the section and set defaults; offboarding admins operate it within limits.

**Independent Test**: The administration parts of quickstart.md scenario 7, as a member of the delegated group.

### Tests for User Story 7

- [X] T147 [P] [US7] Tests in `apps/offboarding/tests/Controller/SettingsControllerTest.php`: validation per data-model.md "Settings", `403 instance_admin_required` for the review window, and access only for instance and offboarding admins
- [X] T148 [P] [US7] Behat scenarios in `build/integration/offboarding_features/administration.feature`: acceptance scenarios 1 to 3, and a delegated member cannot write the app's settings through the general configuration API

### Implementation for User Story 7

- [X] T149 [US7] Implement `apps/offboarding/lib/Controller/SettingsController.php` per contracts/ocs-api.md "Administration", and extend `apps/offboarding/lib/ResponseDefinitions.php` (FR-083, FR-084)
- [X] T150 [US7] Create `apps/offboarding/src/components/GeneralSettings.vue` with a spec and add it to `apps/offboarding/src/views/AdminSettings.vue`: team leads, default cutoff time, out-of-office template, and the review window as read-only for offboarding admins
- [X] T151 [US7] Use the configured default cutoff time in `apps/offboarding/src/components/PlanDialog.vue` and in HR plans in `apps/offboarding/lib/Hr/EventProcessor.php`, with tests in `apps/offboarding/tests/Hr/EventProcessorTest.php`
- [X] T152 [US7] Playwright test in `tests/playwright/e2e/offboarding/administration.spec.ts`: change settings, create a connector, and retry a failed plan as an offboarding admin
- [X] T153 [US7] Regenerate `apps/offboarding/openapi.json` and check the administration parts of quickstart.md scenario 7 on a live instance

**Checkpoint**: All stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T154 [P] Complete the leak test in `build/integration/offboarding_features/leaks.feature`: search for the marker names across WebDAV, search, API, mail, notifications, activity, audit, report and callbacks, before, during and after cutoff (SC-005, R21)
- [X] T155 [P] Test federated shares before and after cutoff against a second server in `build/integration/federation_features/offboarding.feature` (R7)
- [X] T156 [P] Confirm that ownership transfer is unchanged: run `apps/files/tests` and `build/integration/files_features/transfer-ownership.feature` without edits to existing cases (FR-088)
- [ ] T157 Run `apps/offboarding/tests` on SQLite and PostgreSQL, and check the migration on MySQL and Oracle in CI
- [X] T158 Review every route, command, job and mount in `apps/offboarding/lib/` against contracts/ and FR-004: check before operation, identical refusals, no secrets or personal names in logs. Hand findings in existing code to the contributor, not to a public issue
- [X] T159 Run quickstart.md scenario 8 on local and object storage and correct batch sizes and heartbeats in `apps/offboarding/lib/Cutoff/` where needed (SC-012)
- [X] T160 [P] Check keyboard use, labels and contrast of all views in `apps/offboarding/src/`, and that all texts are translatable
- [X] T161 [P] Write the text for the administration manual in the description of the last pull request (the manual lives in `nextcloud/documentation`): brief link outage, no thumbnails in the preview, cron modes, backups, HR setup
- [X] T162 Add `offboarding` to `defaultEnabled` in `core/shipped.json`, add it to the expected list in `build/integration/features/provisioning-v1.feature`, and verify that the app is enabled on a new installation and after an upgrade (FR-083)
- [X] T163 Build `dist/` with `npm run build`, regenerate `openapi.json`, and run all automated checks and all scenarios of quickstart.md

---

## Dependencies & Execution Order

### Phases

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─▶ US3
                          ├──▶ US4
                          ├──▶ US5
                          └──▶ US6
         US1 + US5 ─▶ US7        all ─▶ Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | plans and the cutoff runner |
| US3 | US1, US2 | the preview must never exist without the personal filter |
| US4 | US1 | adds steps 5 and 6. T101 also needs T088 from US3; if US4 comes first, it creates that listener |
| US5 | US1 | uses `PlanService` |
| US6 | US1; US2 and US4 to finish | the report covers the steps that exist; T138 needs the steps of US2 and US4 |
| US7 | US1, US5 | extends the admin page of US5 |

### Within a story

- Tests first, then entities, services, steps and jobs, controllers, wiring, interface, live check.
- `Application.php`, `info.xml` and `Notifier.php` are changed mainly in the wiring tasks, so that other tasks can run in parallel.
- T030 → T031 → T040 → T041. T038 comes before all steps. T035 needs T030, so pull request 1 also comes before 4.
- T060 comes before T062, T065 and T081.
- T116, T117 and T118 → T119 → T120. T121 → T122 → T123.

### Pull requests

Follows "Delivery" in plan.md. Each includes the matching tests.

| Pull request | Tasks |
|---|---|
| 1 `files` | T023, T030, T031 |
| 2 `dav` | T024, T032 |
| 3 audit redaction | T052, T058 |
| 4 skeleton, plans, API | T001 to T022, T025, T026, T033 to T037 |
| 5 personal folders | US2 without T052, T058 and the interface |
| 6 cutoff | T027, T028, T029, T038 to T047 |
| 7 interface | T048 to T051, T070 to T073 |
| 8 preview | US3 |
| 9 roles and offers | US4 |
| 10 HR intake | US5 without callbacks and polling |
| 11 HR callbacks | T108, T121 to T124 |
| 12 report | US6 |
| 13 administration, enable | US7 and Polish |

Pull request 5 comes before 6, so T065 and its test wait for T038 and join pull request 6. The step registration in T069 moves with them.

---

## Parallel Examples

```text
Foundational  T005 T006 T007 T008; then T011 T012 T013 T014 T015 T016 after T009
US1           T023 to T029; T032 beside T030; T039 and T042 after T038
US2           T052 to T057; T059 beside T058
US3           T074 to T078; T079 and T080
US4           T094 T095 T096; T099 beside T097
US5           T104 to T110; T111 to T115; then T116 T117 T118 T121
US6           T133 to T136; T142 and T143 beside T137
US7           T147 T148
```

After US1, one person can take US2 then US3, a second US4 then US6, a third US5 then US7.

---

## Implementation Strategy

**MVP: US1 and US2 together** (Phases 1 to 4). US1 alone can be shown on a test instance but must not go to production: it would hand over private files.

1. Finish Phases 1 and 2, then US1. Stop and run quickstart.md scenarios 1 and 2.
2. Add US2. Stop and run scenario 3. This is the first version worth piloting, enabled by hand.
3. Add US3, US4 and US5 in any order that respects the table above.
4. Add US6 and US7, then Polish. The app is enabled by default only in T162.

---

## Decisions made while generating these tasks

Nobody was available to answer questions. These points were open or differ slightly between the documents:

| Point | Choice |
|---|---|
| MVP | US1 and US2, not US1 alone, as in plan.md "Delivery" |
| US2 scenarios 1 to 3 need the preview of US3 | US2 is tested through the API and storage; the preview parts are tested in T078 |
| Steps arrive with different stories | The runner runs the registered steps; T138 asserts that all eight are present |
| Protection if personal folders were not deleted | Step 3 refuses to move files while marks remain (T040) |
| R6 calls a finished child `moved`; data-model.md has no such state | `done`, as in data-model.md |
| `offboarding_items.ref` for notices would allow only one "plan changed" notice per person | The type part includes the plan revision (T021) |
| No controller is named for granting outstanding roles | `PlanController` (T098) |
| No field stores "the event that last affected the plan" | The latest processed event with that `plan_id` (T123) |
| `provisioning-v1.feature` lists the default apps but is missing from plan.md | Updated in T162 |

## Decisions made during implementation

| Point | Choice |
|---|---|
| T140 stays open | `dompdf/dompdf` has to be added by a contributor in `nextcloud/3rdparty`. Until then the PDF route answers `501` with `pdf_unavailable`; the report page works. The renderer was checked with dompdf 3.1.6 |
| T157 stays open | Tests and migration pass on SQLite, PostgreSQL 17, MariaDB 11.4 and with S3 as primary storage. Oracle and MySQL are left to CI |
| Last day of the out-of-office message | `9998-12-31` instead of `9999-12-31` (R13): the calendar adds one day and needs a year with four digits |
| Actor of `offboarding.preview.opened` | The leaver if they finish the review, `system` if the review window passes |
| Audit redaction | Also covers parameters ending in `target`, because deleting a share logs the name of the folder |
| Server stops between the rename on disk and the update of the file cache | The journal returns interrupted items, and the move is finished in the file cache before the home is scanned. Otherwise file IDs and shares would be lost |
| File in use during step 3 | Fails with `locked` instead of `internal_error`; a retry works once the lock has expired |
| Order of callbacks | Messages about one plan are sent in order: a failed one holds back later ones for the same plan until it is delivered, blocked or expired |
| Callbacks through a proxy | Verified: the proxy gets the checked address, not the host name. Internal destinations bypass the proxy |
| Plan saved by an instance admin | Counts as the confirmation needed for a leaver who is an instance admin |
| Field presets per HR product | Starting points that were not checked against the real products |
| `dist/` | Not part of the change, because CI rejects compiled files in pull requests |

## Text for the administration manual (T161)

**Offboarding.** Team leads, administrators or an HR system plan the last working day of an account and choose a successor. At that time the account is disabled, personal folders are deleted, and files, shares and roles go to the successor. Delegate *Administration settings > Offboarding* to a group to let it manage plans and HR connectors.

- **Background jobs**: Use system cron. With AJAX or webcron, a handover starts late and may be interrupted. A handover that shows no progress for an hour is marked as failed and can be resumed on the plan's page or with `occ offboarding:retry <id>`.
- **Link outage**: Shares do not work for the short time between moving the files and updating the shares. For 100,000 files and 1,000 shares this took less than 20 seconds in a test.
- **Preview**: The successor can read files before the last day but gets no thumbnails for them.
- **Backups**: Personal folders are deleted for good, including versions and deleted items. They remain in backups of the server until those are removed.
- **HR setup**: Create a connector, copy its address and secret to the HR system, check the field mapping with a captured sample, and approve the callback destinations. Only instance administrators can approve destinations on the internal network. Destinations need HTTPS with a valid certificate, and must not be the Nextcloud server itself.
