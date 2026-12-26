---

description: "Task list for Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (decisions R1 to R20), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for all changed logic and the plan names the risks they must cover. Write the tests of a story first and see them fail.

**Organization**: Tasks are grouped by user story, in the priority order of the spec. The order in which stories can be released is under [Dependencies](#dependencies--execution-order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task of the same phase
- **[Story]**: User story of the spec (US1 to US8)

## Rules for every task

- Paths are relative to the repository root. PHP namespace is `OCA\Offboarding`; `apps/offboarding/tests/` mirrors `apps/offboarding/lib/`.
- `data-model.md` is the only source of field rules. Fields are cited as `table.field`; the rules are not repeated here.
- New files carry an SPDX header (AGPL-3.0-or-later). After adding PHP files run `bash build/autoloaderchecker.sh` and commit the regenerated autoloader.
- Check authority through `PlanAccessService` before the operation. Missing account, missing plan and missing right give the same `404`.
- Never put names, paths or IDs of personal folders into logs, exceptions, notifications, audit entries or API errors.
- Person-facing text goes through `IL10N` or `@nextcloud/l10n`. Background code never relies on a user session.
- `Application.php`, `info.xml` and `routes.php` are edited only in the *Wire* task of each phase, so that [P] tasks do not conflict. Register a class only once it exists.
- Commits follow `AGENTS.md`: Conventional Commits and an `Assisted-by` trailer; the contributor adds the sign-off.

---

## Phase 1: Setup

**Purpose**: An empty app that installs, builds and is covered by the checks

- [ ] T001 Check with the contributor that a maintainer ticket exists and that the spec's departures from the PRD are confirmed (gates in `specs/001-offboarding-handover/plan.md`). Do not open a ticket yourself. If either is missing, list it as open in the hand-over; it blocks merging
- [X] T002 Create the app skeleton after the model of `apps/files_reminders`: `apps/offboarding/appinfo/info.xml` (id `offboarding`, namespace `Offboarding`, server version 36), `apps/offboarding/appinfo/routes.php`, `apps/offboarding/lib/AppInfo/Application.php`, `apps/offboarding/composer/` and `apps/offboarding/img/app.svg` with `app-dark.svg`. Un-ignore `/apps/offboarding` in `.gitignore`. Do not touch `core/shipped.json` yet
- [X] T003 [P] Register the app in `psalm.xml` (app and tests), `REUSE.toml` (translations, icons), `.tx/config` and `.github/CODEOWNERS` (owners named by the contributor)
- [X] T004 [P] Add the entries `accounts-init`, `files-init`, `main` and `settings-admin` to `vite.config.ts`, with minimal files in `apps/offboarding/src/` and shared `apps/offboarding/src/services/logger.ts` and `apps/offboarding/src/services/api.ts` (OCS client with password confirmation and error codes)
- [X] T005 [P] Add the suite `offboarding_features` to `build/integration/behat.php` and `.github/workflows/integration-sqlite.yml`, with `build/integration/features/bootstrap/OffboardingContext.php` providing steps to enable the app, create and change plans, set a plan's times into the past and run cron

**Checkpoint**: `occ app:enable offboarding` and `npm run build` succeed

---

## Phase 2: Foundational

**Purpose**: Plan storage, state machine and authority, which every story needs

**⚠️ CRITICAL**: No story can start before this phase is complete

### Tests

- [X] T006 [P] Table-driven tests for authority in `apps/offboarding/tests/Service/PlanAccessServiceTest.php`: each role of FR-001 and FR-004 against view, create, change, cancel, retry and replace successor; own plan refused also for admins (FR-003); leaver in `admin`; setting off (FR-005); creator who lost their rights keeps viewing only; replaced successor sees nothing
- [X] T007 [P] Database tests in `apps/offboarding/tests/Db/PlanMapperTest.php`: second open plan rejected by the unique key, several closed plans allowed, stale revision and wrong status change nothing, and only one of change, cancel and claim succeeds
- [X] T008 [P] Tests in `apps/offboarding/tests/Service/PlanServiceTest.php`: creation, every allowed and refused transition of `data-model.md`, cutoff time across a clock change, review window including its half-time limit, immediate cutoff, disabled leaver, last enabled admin, successor checks, distinct preview names

### Implementation

- [X] T009 Create the migration `apps/offboarding/lib/Migration/Version1000Date20261227000000.php` for plans, steps and items. Columns, keys and limits per `data-model.md`: `offboarding_plans.public_id`, `offboarding_plans.leaver_uid`, `offboarding_plans.open_key`, `offboarding_plans.successor_uid`, `offboarding_plans.successor_set_by_type`, `offboarding_plans.successor_set_by`, `offboarding_plans.last_working_day`, `offboarding_plans.cutoff_time`, `offboarding_plans.cutoff_at`, `offboarding_plans.status`, `offboarding_plans.revision`, `offboarding_plans.source`, `offboarding_plans.connector_id`, `offboarding_plans.created_by`, `offboarding_plans.message`, `offboarding_plans.created_at`, `offboarding_plans.review_ends_at`, `offboarding_plans.review_confirmed_at`, `offboarding_plans.preview_name`, `offboarding_plans.preview_opened_at`, `offboarding_plans.marks_revision`, `offboarding_plans.reminder_sent_at`, `offboarding_plans.target_folder`, `offboarding_plans.personal_count`, `offboarding_plans.personal_size`, `offboarding_plans.run_token`, `offboarding_plans.heartbeat_at`, `offboarding_plans.end_reason`, `offboarding_plans.finished_at`; `offboarding_steps.plan_id`, `offboarding_steps.step`, `offboarding_steps.status`, `offboarding_steps.attempts`, `offboarding_steps.error_code`, `offboarding_steps.started_at`, `offboarding_steps.finished_at`; `offboarding_items.plan_id`, `offboarding_items.kind`, `offboarding_items.reference`, `offboarding_items.outcome`, `offboarding_items.reason`, `offboarding_items.size`, `offboarding_items.decided_by`
- [X] T010 Create the entities and mappers `Plan`, `Step` and `Item` in `apps/offboarding/lib/Db/`. `PlanMapper` offers changes only as conditional updates on status and revision that report whether they won (R8). `Plan` and `Step` define the allowed values of `offboarding_plans.status`, `offboarding_plans.source`, `offboarding_plans.successor_set_by_type`, `offboarding_steps.step`, `offboarding_steps.status`, `Item` those of `offboarding_items.kind` and `offboarding_items.outcome`, all per `data-model.md` (depends on T009)
- [X] T011 [P] Define the four settings of `data-model.md` in `apps/offboarding/lib/ConfigLexicon.php`
- [X] T012 [P] Create the delegable section in `apps/offboarding/lib/Settings/AdminSection.php` and `apps/offboarding/lib/Settings/Admin.php` (`IDelegatedSettings`, FR-006). `getAuthorizedAppConfig()` returns an empty list, so that offboarding admins cannot change instance-admin settings through the generic app-config API
- [X] T013 Implement `apps/offboarding/lib/Service/PlanAccessService.php` with the rule order of R7, methods for each action, the viewer's roles, and the list of offboarding admins to notify. The IP restriction for admin actions applies to requests only; background jobs check the role alone (depends on T010, T011, T012)
- [X] T014 [P] Create the five events of `contracts/integration.md` in `apps/offboarding/lib/Event/`, all `IWebhookCompatibleEvent` (FR-072)
- [X] T015 [P] Create `apps/offboarding/lib/Service/AuditService.php` with one method per action name in `contracts/integration.md`, always taking an actor (account, connector or system), and tests in `apps/offboarding/tests/Service/AuditServiceTest.php` proving that mark entries carry no folder name or ID
- [X] T016 [P] Create `apps/offboarding/lib/Notification/Notifier.php` and `apps/offboarding/lib/Service/MailService.php` with the texts for plan created, changed and cancelled (leaver) and successor named, replaced and cancelled (FR-016), and tests in `apps/offboarding/tests/Notification/NotifierTest.php`. A mail failure is logged and never fails the caller
- [X] T017 Implement `apps/offboarding/lib/Service/PlanService.php`: create, change, cancel, confirm review, and one `transition()` method through which **every** status change goes. Validate and set per `data-model.md`: `offboarding_plans.leaver_uid`, `offboarding_plans.open_key`, `offboarding_plans.successor_uid`, `offboarding_plans.successor_set_by_type`, `offboarding_plans.successor_set_by`, `offboarding_plans.last_working_day`, `offboarding_plans.cutoff_time`, `offboarding_plans.cutoff_at`, `offboarding_plans.message`, `offboarding_plans.review_ends_at`, `offboarding_plans.review_confirmed_at`, `offboarding_plans.preview_name`, `offboarding_plans.end_reason`. Dispatch events, notifications and audit after the write (depends on T013, T014, T015, T016)
- [X] T018 Wire the admin section, lexicon and notifier in `apps/offboarding/lib/AppInfo/Application.php` and `apps/offboarding/appinfo/info.xml` (depends on T017)

**Checkpoint**: Plans can be created, changed and cancelled in tests with correct authority; user stories can start

---

## Phase 3: User Story 1 - Plan an offboarding and hand over at cutoff (Priority: P1) 🎯 MVP

**Goal**: An authorised person plans the offboarding in Accounts. At cutoff the account is secured, and files and shares continue under the successor.

**Independent Test**: Create a plan for an account with files, user shares and a public link, let the cutoff pass, and check that the account is disabled, the files are in the successor's dated folder and the original link still opens (quickstart scenario 1; retry follows with US8).

### Tests for User Story 1

- [X] T019 [P] [US1] Tests for all plan endpoints, status codes and the fields visible per role of `contracts/ocs-api.md` in `apps/offboarding/tests/Controller/PlanControllerTest.php`, including identical `404` answers
- [X] T020 [P] [US1] Tests for FR-015 in `apps/offboarding/tests/Service/SuccessorSearchTest.php`: *Me* first, enumeration restrictions, exact name and email, disabled accounts and the leaver left out, refused for people who may not start a plan
- [X] T021 [P] [US1] Tests in `apps/offboarding/tests/Cutoff/Step/SecureAccountStepTest.php`: disabled first, sessions and remembered logins gone, permanent tokens marked for wipe rather than deleted, repeatable
- [X] T022 [P] [US1] Tests for each blocking condition in `apps/offboarding/tests/Service/ReadinessServiceTest.php`: successor missing or disabled, not enough space, end-to-end encryption, unsuitable server-side encryption setup, target not writable
- [X] T023 [P] [US1] Database tests in `apps/offboarding/tests/Service/FileHandoverServiceTest.php`: existing successor content untouched, name taken, versions moved without a session user, sub-mounts skipped and reported, resume after interruption, file IDs kept
- [X] T024 [P] [US1] Tests for every row of the table in R3 in `apps/offboarding/tests/Service/ShareHandoverServiceTest.php`, for all share types: token, password hash, expiry and permissions unchanged, expired shares stay expired, one failure does not stop the rest, no duplicates on repetition
- [X] T025 [P] [US1] Tests in `apps/offboarding/tests/Cutoff/CutoffRunnerTest.php`: order, stop at the first failure, resume at the failed step, last-admin check before step 1, stale run token, listener errors ignored, account re-disabled on resume
- [X] T026 [P] [US1] Scenarios for US1 acceptance 1 to 7 in `build/integration/offboarding_features/plan.feature` and `build/integration/offboarding_features/cutoff.feature`

### Implementation for User Story 1: planning

- [X] T027 [P] [US1] Implement `apps/offboarding/lib/Service/SuccessorSearch.php` (FR-015, R7)
- [X] T028 [P] [US1] Implement `apps/offboarding/lib/Service/ReadinessService.php`, which returns blocking problems and warnings as codes (FR-035). It serves the planning dialog and cutoff step 2. Required space leaves out personal folders once US2 exists
- [X] T029 [P] [US1] Implement `apps/offboarding/lib/Service/PlanPresenter.php` and `apps/offboarding/lib/ResponseDefinitions.php`: the plan object of `contracts/ocs-api.md` reduced to the viewer's roles, with `can` calculated for them
- [X] T030 [US1] Implement `apps/offboarding/lib/Controller/PlanController.php`: list, read, create, change, cancel, open plan and checks per leaver, successor search. Password confirmation where marked **PC**; `409 open_plan_exists`, `412 immediate_unconfirmed` and `412 hr_controlled` as in the contract (depends on T027, T028, T029)
- [X] T031 [P] [US1] Implement `apps/offboarding/lib/Controller/SettingsController.php` for the settings of `data-model.md`, refusing `team_leads_enabled` and `review_window_hours` to anyone but instance admins, with tests in `apps/offboarding/tests/Controller/SettingsControllerTest.php` (FR-005, FR-011, FR-018)
- [X] T032 [P] [US1] Implement `apps/offboarding/lib/Controller/PageController.php` with the template `apps/offboarding/templates/main.php` and a navigation entry shown only to people with a plan
- [X] T033 [P] [US1] Handle account changes in `apps/offboarding/lib/Listener/AccountListener.php`: leaver deleted ends any open plan; successor disabled or deleted informs the creator. Tests in `apps/offboarding/tests/Listener/AccountListenerTest.php`

### Implementation for User Story 1: cutoff

- [X] T034 [US1] Create `apps/offboarding/lib/Cutoff/IStep.php`, `apps/offboarding/lib/Cutoff/StepResult.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php`. The runner claims the plan with `offboarding_plans.run_token` and `offboarding_plans.heartbeat_at`, runs the registered steps in the order of FR-033 and records `offboarding_steps.status`, `offboarding_steps.attempts`, `offboarding_steps.error_code`, `offboarding_steps.started_at` and `offboarding_steps.finished_at`, all per `data-model.md`. A failure sets the plan to `failed` and alerts creator and offboarding admins (FR-041). Later stories only add steps (R9)
- [X] T035 [US1] Implement `apps/offboarding/lib/Cutoff/Step/SecureAccountStep.php` (FR-034, R10; depends on T034)
- [X] T036 [P] [US1] Implement `apps/offboarding/lib/Service/FileHandoverService.php` (FR-037, R2). Fix `offboarding_plans.target_folder` before the first move and record moved files, versions and skipped mounts with `offboarding_items.reference`, `offboarding_items.reason` and `offboarding_items.size`, per `data-model.md`
- [X] T037 [P] [US1] Implement `apps/offboarding/lib/Service/ShareHandoverService.php` (FR-038, FR-039, R3): collect share IDs into the ledger before files move, then update each through its provider with its own `offboarding_items.outcome` per `data-model.md`. Never use `IShareManager::updateShare()`
- [X] T038 [US1] Implement `CheckReadinessStep.php`, `TransferFilesStep.php` and `TransferSharesStep.php` in `apps/offboarding/lib/Cutoff/Step/`. The share IDs are collected in the readiness step, after every check has passed (depends on T034, T035, T028, T036, T037)
- [X] T039 [US1] Implement `apps/offboarding/lib/BackgroundJob/DispatchCutoffsJob.php` and `apps/offboarding/lib/BackgroundJob/RunCutoffJob.php`, with tests in `apps/offboarding/tests/BackgroundJob/DispatchCutoffsJobTest.php`: move due plans to `in_handover`, queue one job per due plan, run overdue plans once, set runs without a heartbeat for an hour to `failed` (FR-032; depends on T034)
- [X] T040 [P] [US1] Add `apps/offboarding/lib/SetupChecks/CronMode.php`, warning when background jobs do not use system cron, with tests in `apps/offboarding/tests/SetupChecks/CronModeTest.php`
- [X] T041 [US1] Wire controllers, jobs, steps, listeners and setup check in `apps/offboarding/lib/AppInfo/Application.php`, `apps/offboarding/appinfo/info.xml` and `apps/offboarding/appinfo/routes.php`; load `accounts-init` through `apps/offboarding/lib/Listener/LoadAccountsScriptListener.php`; add the failure alert to `apps/offboarding/lib/Notification/Notifier.php`; generate `apps/offboarding/openapi.json` (with `.license` file) and `openapi.json` using `bash build/openapi-checker.sh` (depends on T030, T031, T032, T033, T038, T039, T040)

### Implementation for User Story 1: interface

- [X] T042 [P] [US1] Build the *Start offboarding* action and dialog in `apps/offboarding/src/accounts-init.ts` and `apps/offboarding/src/components/OffboardingDialog.vue`: successor search, date, time, message, warnings, existing plan shown before updating it, immediate cutoff confirmed with the text of FR-012 and US1 scenario 7. Vitest tests beside the component
- [X] T043 [P] [US1] Build the app page in `apps/offboarding/src/main.ts`, `apps/offboarding/src/views/PlanList.vue` and `apps/offboarding/src/views/PlanDetails.vue`: plans the person may see, change and cancel according to `can`, progress per step, failure reason
- [X] T044 [P] [US1] Build the plan settings in `apps/offboarding/src/settings-admin.ts` and `apps/offboarding/src/components/PlanSettings.vue`, with instance-admin settings hidden from offboarding admins and the trust notice of the spec's accepted limitations
- [X] T045 [US1] Add the browser test `tests/playwright/e2e/offboarding/plan.spec.ts` with page object `tests/playwright/support/sections/OffboardingPage.ts`: create, change, cancel, existing plan, immediate cutoff (depends on T041, T042, T043, T044)

**Checkpoint**: Plan and cutoff work end to end. Do not release without US2, because personal folders are not yet protected

---

## Phase 4: User Story 2 - Leaver keeps personal folders private (Priority: P1)

**Goal**: The leaver marks folders as personal, downloads them and confirms the review. At cutoff they are deleted before anything is transferred.

**Independent Test**: Mark a top-level and a nested folder, then check as successor, team lead and offboarding admin that only number and size are visible, and after cutoff that nothing remains (quickstart scenario 2). Routes through the preview are tested with US3, where the preview is created.

### Tests for User Story 2

- [X] T046 [P] [US2] Tests for every marking rule of R5 in `apps/offboarding/tests/Service/MarkServiceTest.php`: root, other storage, shared, inside shared, containing shares, nested marks counted once, refused after cutoff start and when marking races with it
- [X] T047 [P] [US2] Database tests in `apps/offboarding/tests/Preview/PersonalFilterTest.php`: path resolution after move and rename, trash entries, similar path prefixes and special characters not confused, error when marks cannot be loaded
- [X] T048 [P] [US2] Database tests in `apps/offboarding/tests/Service/PersonalDataEraserTest.php`: files, versions, trash entries, comments and thumbnails gone; incomplete deletion and unaccounted marks fail; mounts and received shares never entered; repeatable
- [X] T049 [P] [US2] Tests in `apps/offboarding/tests/Controller/LeaverControllerTest.php`: `404` for everyone except the leaver, including instance admins, `409 has_shares`, `409 cutoff_started`, deletion confirmation required
- [X] T050 [P] [US2] Scenarios for US2 acceptance 2, 4, 5 and 6 in `build/integration/offboarding_features/personal.feature`, checking API, notifications, audit log and command output for folder names

### Implementation for User Story 2

- [X] T051 [US2] Create the migration `apps/offboarding/lib/Migration/Version1000Date20261227000001.php` with `Mark` and `MarkMapper` in `apps/offboarding/lib/Db/`, per `data-model.md`: `offboarding_marks.plan_id`, `offboarding_marks.file_id`, `offboarding_marks.parent_mark_id`, `offboarding_marks.gone_at`
- [X] T052 [US2] Implement `apps/offboarding/lib/Preview/PersonalFilter.php`: resolve marks to current home and trash paths once per request, test a path, list outermost marks, and throw if marks cannot be loaded (R5; depends on T051)
- [X] T053 [US2] Implement `apps/offboarding/lib/Service/MarkService.php`: mark, unmark, list, and count, size and storage share (FR-027 to FR-030). Write marks in one transaction with a conditional update of `offboarding_plans.marks_revision` (`data-model.md`) that requires an open plan before cutoff, so that no mark lands after the claim. Record existing trash entries with `offboarding_marks.parent_mark_id` per `data-model.md`. Delete marks when the plan is cancelled (depends on T052)
- [X] T054 [US2] Implement `apps/offboarding/lib/Listener/MarkProtectionListener.php` (refuse shares of a marked folder, its contents and its parents, and moves into a shared folder) and `apps/offboarding/lib/Listener/MarkTrackingListener.php` (follow delete and restore, set `offboarding_marks.gone_at` per `data-model.md`), with tests in `apps/offboarding/tests/Listener/MarkProtectionListenerTest.php` and `apps/offboarding/tests/Listener/MarkTrackingListenerTest.php`. Both must work with the trash or versions app disabled (depends on T053)
- [X] T055 [US2] Implement `apps/offboarding/lib/Service/PersonalDataEraser.php` and `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php` (FR-036, R11). Write `offboarding_plans.personal_count` and `offboarding_plans.personal_size` (`data-model.md`) before deleting; remove marks only after the file cache was checked (depends on T053)
- [X] T056 [US2] Leave personal folders out of the required space in `apps/offboarding/lib/Service/ReadinessService.php`, and add the `personal` figures to `apps/offboarding/lib/Service/PlanPresenter.php` (depends on T053)
- [X] T057 [US2] Implement own plan, review and marks in `apps/offboarding/lib/Controller/LeaverController.php` (depends on T053)
- [X] T058 [US2] Add the route `personal.zip` to `apps/offboarding/lib/Controller/PageController.php`, using `OC\Streamer` with tar disabled, for the leaver only and until cutoff starts (FR-031), with tests in `apps/offboarding/tests/Controller/PageControllerTest.php` (depends on T053)
- [X] T059 [P] [US2] Implement `apps/offboarding/lib/BackgroundJob/RemindersJob.php` using `offboarding_plans.reminder_sent_at` (`data-model.md`), with tests in `apps/offboarding/tests/BackgroundJob/RemindersJobTest.php`: three days before cutoff, at creation if less time remains, once only (FR-031)
- [X] T060 [US2] Wire step, listeners, job and routes in `apps/offboarding/lib/AppInfo/Application.php`, `apps/offboarding/appinfo/info.xml` and `apps/offboarding/appinfo/routes.php`, load `files-init` through `apps/offboarding/lib/Listener/LoadFilesScriptListener.php` only for a leaver with an open plan and never on public pages, add the reminder to `apps/offboarding/lib/Notification/Notifier.php` and regenerate the OpenAPI files (depends on T054, T055, T056, T057, T058, T059)
- [X] T061 [P] [US2] Build *My offboarding* in `apps/offboarding/src/views/MyOffboarding.vue`: date, successor, what is handed over, marks, ZIP, review confirmation, message
- [X] T062 [P] [US2] Build the *Mark as personal* and *Remove personal mark* actions in `apps/offboarding/src/files-init.ts` and `apps/offboarding/src/components/MarkPersonalDialog.vue`: deletion warning (FR-029) and the shares to remove first
- [X] T063 [US2] Add the browser test `tests/playwright/e2e/offboarding/personal.spec.ts` (depends on T060, T061, T062)

**Checkpoint**: US1 and US2 together form a safe handover without preview

---

## Phase 5: User Story 3 - Successor previews the handover (Priority: P2)

**Goal**: A read-only *Handover from \<name\>* folder with live files, recent deletions, versions and notes, which the successor can share with colleagues until cutoff.

**Independent Test**: Create a plan, confirm the review as leaver, and check browsing, notes, sharing with a colleague and refusal of every change (quickstart scenario 3).

### Tests for User Story 3

- [X] T064 [P] [US3] Tests in `apps/offboarding/tests/Preview/PreviewCacheTest.php`: hidden entries missing by path, ID, listing and search; no short search pages; ancestor sizes reduced, unknown sizes stay unknown; ETag follows the marks revision
- [X] T065 [P] [US3] Tests in `apps/offboarding/tests/Preview/PreviewStorageTest.php`: every write method refused, permissions masked, hidden paths missing for every read method including direct downloads, closed when plan or filter cannot be loaded
- [X] T066 [P] [US3] Tests in `apps/offboarding/tests/Preview/PreviewMountProviderTest.php`: explanation before opening, content after review or window, access gone with a stale stored status and a stale mount list, distinct names, at most two indexed queries for accounts without plan or grant
- [X] T067 [P] [US3] Tests in `apps/offboarding/tests/Service/GrantServiceTest.php` and `apps/offboarding/tests/Service/NoteServiceTest.php`: recipients, hidden files, end on cancel, replacement, disabling and marking; who can read notes and when
- [X] T068 [P] [US3] Confidentiality matrix in `build/integration/offboarding_features/confidentiality.feature` (SC-005): each route of FR-021 for successor, colleague, team lead, offboarding admin and instance admin, before and after cutoff, compared with the answer for an unknown item
- [X] T069 [P] [US3] Scenarios for US3 acceptance 1 to 5 in `build/integration/offboarding_features/preview.feature`, using WebDAV for every write method

### Implementation for User Story 3

- [X] T070 [US3] Create the migration `apps/offboarding/lib/Migration/Version1000Date20261227000002.php` with `Note`, `NoteMapper`, `Grant` and `GrantMapper` in `apps/offboarding/lib/Db/`, per `data-model.md`: `offboarding_notes.plan_id`, `offboarding_notes.file_id`, `offboarding_notes.content`, `offboarding_notes.updated_at`; `offboarding_grants.plan_id`, `offboarding_grants.file_id`, `offboarding_grants.granted_by`, `offboarding_grants.recipient_uid`, `offboarding_grants.mount_name`, `offboarding_grants.created_at`
- [X] T071 [P] [US3] Implement `apps/offboarding/lib/Preview/PreviewCache.php` on `CacheJail` with `PersonalFilter`, including the negated condition in the search query (R5)
- [X] T072 [US3] Implement `apps/offboarding/lib/Preview/PreviewStorage.php`: jail, read only, not a home storage, no-op watcher, scanner, propagator and updater, and the first successor visit in `offboarding_plans.preview_opened_at` (`data-model.md`) (R4; depends on T071)
- [X] T073 [US3] Implement `apps/offboarding/lib/Preview/PreviewTrashStorage.php`: *Recently deleted* with entries since `offboarding_plans.created_at` (`data-model.md`) that are not personal, under readable names (FR-019; depends on T072)
- [X] T074 [US3] Implement `apps/offboarding/lib/Preview/PreviewVersionsBackend.php` with tests in `apps/offboarding/tests/Preview/PreviewVersionsBackendTest.php`: filtered reading through the leaver's node, rollback refused, not deletable (depends on T072)
- [X] T075 [US3] Implement `apps/offboarding/lib/Service/GrantService.php` (FR-023, FR-024, R6), enforcing per `data-model.md` `offboarding_grants.granted_by`, `offboarding_grants.recipient_uid` and `offboarding_grants.mount_name`. Every write requires an open preview in the same transaction (depends on T070)
- [X] T076 [US3] Implement `apps/offboarding/lib/Preview/PreviewMountProvider.php` for successor and grant recipients. Decide access from plan state and times on each build, provide the generated `README.md` before opening, and invalidate the mount cache of all affected accounts from `PlanService::transition()` and successor changes (FR-017, FR-018, FR-025; depends on T072, T073, T075)
- [X] T077 [US3] Implement `apps/offboarding/lib/Service/NoteService.php` and `apps/offboarding/lib/Dav/NotePropertyPlugin.php` (FR-026), enforcing `offboarding_notes.content` per `data-model.md`. Delete notes of personal folders in `apps/offboarding/lib/Service/PersonalDataEraser.php` and update a note if a move changes its file ID in `apps/offboarding/lib/Service/FileHandoverService.php` (depends on T070)
- [X] T078 [US3] Implement notes and grants for the successor in `apps/offboarding/lib/Controller/HandoverController.php` and notes for the leaver in `apps/offboarding/lib/Controller/LeaverController.php`, with tests in `apps/offboarding/tests/Controller/HandoverControllerTest.php`: same `404` for hidden, foreign and unknown files (depends on T075, T077)
- [X] T079 [US3] Turn grants into read-only shares created by the successor in `apps/offboarding/lib/Service/ShareHandoverService.php`, with ledger entries, no added permissions and no duplicates on retry; extend `apps/offboarding/tests/Service/ShareHandoverServiceTest.php` (FR-024; depends on T075)
- [X] T080 [US3] Wire mount provider, versions backend, DAV plugin and routes in `apps/offboarding/lib/AppInfo/Application.php`, `apps/offboarding/appinfo/info.xml` and `apps/offboarding/appinfo/routes.php`; remove grants of deleted recipients in `apps/offboarding/lib/Listener/AccountListener.php`; load `files-init` for successors too in `apps/offboarding/lib/Listener/LoadFilesScriptListener.php`; regenerate the OpenAPI files (depends on T076, T074, T078, T079)
- [X] T081 [P] [US3] Build the *Handover* sidebar tab in `apps/offboarding/src/components/HandoverTab.vue`, registered in `apps/offboarding/src/files-init.ts`: notes for leaver and successor, sharing with accounts for the successor.
- [X] T082 [US3] Add the browser test `tests/playwright/e2e/offboarding/preview.spec.ts` (depends on T080, T081)

**Checkpoint**: The confidentiality matrix passes completely. This is a condition for enabling the app

---

## Phase 6: User Story 4 - Team roles pass to the successor (Priority: P2)

**Goal**: The successor receives the leaver's groups and group-admin assignments within the authority of whoever named them.

**Independent Test**: Offboard a leaver with several memberships and assignments, once as team lead and once as offboarding admin, and compare the resulting roles (quickstart scenario 4).

### Tests for User Story 4

- [X] T083 [P] [US4] Table-driven tests in `apps/offboarding/tests/Service/RoleHandoverServiceTest.php` (SC-006) for membership and assignment each: every kind of initiator, lost or disabled rights, deleted and paused connector, `admin` and groups with delegated rights, read-only backends, leaver's roles kept, repetition
- [X] T084 [P] [US4] Tests for granting a withheld group in `apps/offboarding/tests/Controller/ReportControllerTest.php`: existing group rights required, offboarding admin alone refused, delegated-rights groups only by instance admins, `admin` never
- [X] T085 [P] [US4] Scenarios for US4 acceptance 1 to 4 in `build/integration/offboarding_features/roles.feature`

### Implementation for User Story 4

- [X] T086 [US4] Implement `apps/offboarding/lib/Service/RoleHandoverService.php` and `apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php` (FR-044, FR-045, R12). Decide by `offboarding_plans.successor_set_by_type` and `offboarding_plans.successor_set_by` as they stand at cutoff, and record `offboarding_items.outcome` and `offboarding_items.reason`, per `data-model.md`. Treat a connector as untrusted until US5 provides them
- [X] T087 [US4] After roles are handed over, try again the shares from mounts without an owner (R3) in `apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php` through `ShareHandoverService`, with a test in `apps/offboarding/tests/Cutoff/Step/HandOverRolesStepTest.php` (depends on T086)
- [X] T088 [US4] Implement granting a withheld group in `apps/offboarding/lib/Controller/ReportController.php`, storing `offboarding_items.decided_by` per `data-model.md` and an audit entry (depends on T086)
- [X] T089 [US4] Wire step and route in `apps/offboarding/lib/AppInfo/Application.php` and `apps/offboarding/appinfo/routes.php`, add the *groups withheld* notification for administrators to `apps/offboarding/lib/Notification/Notifier.php` and regenerate the OpenAPI files (depends on T087, T088)
- [X] T090 [US4] Show withheld groups with *Grant* in `apps/offboarding/src/components/WithheldGroups.vue`, used in `apps/offboarding/src/views/PlanDetails.vue`; names only for administrators, a count for others (depends on T089)

**Checkpoint**: Roles pass without excess privileges

---

## Phase 7: User Story 5 - HR system drives the plan (Priority: P2)

**Goal**: Signed HR events create, change and cancel plans, and HR receives each status change.

**Independent Test**: Use a simulated HR system to send signed create, update, cancel, duplicate, forged and stale events and inspect plans, log and callbacks (quickstart scenario 5). Connectors are created through the API; the screens follow with US6.

### Tests for User Story 5

- [X] T091 [P] [US5] Tests in `apps/offboarding/tests/Hr/RequestAuthenticatorTest.php` (SC-007): each signed part altered in turn, 301 seconds old and early, reuse for another connector, event and method, extra query parameters, unknown, paused and deleted connector with the same result
- [X] T092 [P] [US5] Tests for every response of `contracts/hr-connector-api.md` in `apps/offboarding/tests/Controller/HrEventControllerTest.php`: samples in Setup, wrong signature in Setup not stored, Live after the first valid signature, duplicate, simultaneous duplicate, invalid event does not use up its ID, limits
- [X] T093 [P] [US5] Tests for the processing table and all hold reasons in `apps/offboarding/tests/Hr/EventProcessorTest.php`, including several hold reasons on one event, superseded held events, order per leaver and takeover of a manual plan
- [X] T094 [P] [US5] Tests in `apps/offboarding/tests/Hr/AccountMatcherTest.php` and `apps/offboarding/tests/Hr/FieldMapperTest.php`: none, one and several matches, account name, trusted and self-set addresses, trust lost on change, nested fields
- [X] T095 [P] [US5] Tests in `apps/offboarding/tests/Hr/CallbackClientTest.php` and `apps/offboarding/tests/Hr/DestinationPolicyTest.php` (SC-008): unapproved destination, local, mixed and changing DNS answers, IPv6 and mapped addresses, redirects at each hop, `allow_local_remote_servers` enabled, response cut at 2 KB
- [X] T096 [P] [US5] Scenarios for US5 acceptance 1 to 7 in `build/integration/offboarding_features/hr.feature`, with signing steps and a local callback receiver in `build/integration/features/bootstrap/OffboardingContext.php`

### Implementation for User Story 5

- [X] T097 [US5] Create the migration `apps/offboarding/lib/Migration/Version1000Date20261227000003.php` for connectors, destinations, events, deliveries, callbacks and address trust. Columns, keys and limits per `data-model.md`: `offboarding_connectors.public_id`, `offboarding_connectors.name`, `offboarding_connectors.product`, `offboarding_connectors.secret`, `offboarding_connectors.state`, `offboarding_connectors.state_before_pause`, `offboarding_connectors.mapping`, `offboarding_connectors.default_callback_url`, `offboarding_connectors.created_by`, `offboarding_connectors.auth_failures`, `offboarding_connectors.last_auth_failure_at`; `offboarding_destinations.connector_id`, `offboarding_destinations.origin`, `offboarding_destinations.status`, `offboarding_destinations.internal_approved_by`; `offboarding_hr_events.connector_id`, `offboarding_hr_events.event_id`, `offboarding_hr_events.type`, `offboarding_hr_events.data`, `offboarding_hr_events.status`, `offboarding_hr_events.reason`, `offboarding_hr_events.leaver_uid`, `offboarding_hr_events.plan_id`, `offboarding_hr_events.decided_by`, `offboarding_hr_events.received_at`; `offboarding_hr_deliveries.connector_id`, `offboarding_hr_deliveries.event_id`, `offboarding_hr_deliveries.result`, `offboarding_hr_deliveries.is_sample`, `offboarding_hr_deliveries.payload`, `offboarding_hr_deliveries.note`, `offboarding_hr_deliveries.received_at`; `offboarding_hr_callbacks.connector_id`, `offboarding_hr_callbacks.hr_event_id`, `offboarding_hr_callbacks.plan_id`, `offboarding_hr_callbacks.url`, `offboarding_hr_callbacks.body`, `offboarding_hr_callbacks.state`, `offboarding_hr_callbacks.attempts`, `offboarding_hr_callbacks.first_attempt_at`, `offboarding_hr_callbacks.next_attempt_at`, `offboarding_hr_callbacks.last_status`, `offboarding_hr_callbacks.last_response`; `offboarding_addr_trust.uid`, `offboarding_addr_trust.email_hash`, `offboarding_addr_trust.source`, `offboarding_addr_trust.set_by`
- [X] T098 [US5] Create the entities and mappers `Connector`, `Destination`, `HrEvent`, `HrDelivery`, `HrCallback` and `AddressTrust` in `apps/offboarding/lib/Db/`, with the allowed values of `offboarding_connectors.state`, `offboarding_destinations.status`, `offboarding_hr_events.type`, `offboarding_hr_events.status`, `offboarding_hr_deliveries.result`, `offboarding_hr_callbacks.state` and `offboarding_addr_trust.source` per `data-model.md` (depends on T097)
- [X] T099 [P] [US5] Implement `apps/offboarding/lib/Hr/DestinationPolicy.php`: normalise and compare origins, resolve and classify addresses, decide whether instance-admin approval is needed (FR-062, FR-063, R18)
- [X] T100 [P] [US5] Implement `apps/offboarding/lib/Hr/FieldMapper.php`: map and validate the fields of `contracts/hr-connector-api.md`
- [X] T101 [US5] Implement creating, reading, going Live, and adding, approving and removing destinations in `apps/offboarding/lib/Service/ConnectorService.php`, and the matching endpoints in `apps/offboarding/lib/Controller/ConnectorController.php`. The secret is returned once (FR-049). Enforce per `data-model.md` `offboarding_connectors.secret`, `offboarding_connectors.default_callback_url`, `offboarding_destinations.origin` and `offboarding_destinations.internal_approved_by`. Tests in `apps/offboarding/tests/Service/ConnectorServiceTest.php` (depends on T098, T099)
- [X] T102 [US5] Implement `apps/offboarding/lib/Hr/RequestAuthenticator.php` (FR-052, R15), counting failures in `offboarding_connectors.auth_failures` and `offboarding_connectors.last_auth_failure_at` (`data-model.md`) (depends on T098)
- [X] T103 [US5] Implement receiving events and polling in `apps/offboarding/lib/Controller/HrEventController.php` in this order: size, rate, signature, validation, event ID, storage. Store the raw request in `offboarding_hr_deliveries.payload` and accepted fields in `offboarding_hr_events.data`, per `data-model.md`; keep at most 20 samples and delete them on going Live (FR-050, FR-051, FR-054, FR-055, FR-066; depends on T101, T102, T100)
- [X] T104 [US5] Implement `apps/offboarding/lib/Hr/AccountMatcher.php` and `apps/offboarding/lib/Listener/AddressTrustListener.php` (FR-056, FR-057, R17), with `offboarding_addr_trust.email_hash` per `data-model.md` and tests in `apps/offboarding/tests/Listener/AddressTrustListenerTest.php` (depends on T098)
- [X] T105 [US5] Implement `apps/offboarding/lib/Hr/EventProcessor.php` and `apps/offboarding/lib/BackgroundJob/ProcessHrEventsJob.php` (FR-055 to FR-060, R16), acting through `PlanService` with the connector as actor. Set `offboarding_hr_events.reason` per `data-model.md`. When an event is settled, clear its data except `callback_url`, which later callbacks need while the plan is open (depends on T104, T101)
- [X] T106 [US5] Implement listing, confirming and dismissing held events in `apps/offboarding/lib/Controller/AttentionController.php`, with tests in `apps/offboarding/tests/Controller/AttentionControllerTest.php`. A confirmation settles one reason, then all others are checked again, so an offboarding admin confirming an address cannot release an event for a member of `admin`. Unmatched events can only be dismissed. Store `offboarding_hr_events.decided_by` per `data-model.md` (depends on T105)
- [X] T107 [US5] Queue a callback for **every** status change of an HR plan from `PlanService::transition()` in `apps/offboarding/lib/Service/PlanService.php`, including `in_handover` and `failed`, which have no public event. Use the address of the latest applied event if approved, otherwise the default, and log a refusal in `offboarding_hr_deliveries.note` (`data-model.md`) (FR-061, FR-062; depends on T101, T105)
- [X] T108 [US5] Implement `apps/offboarding/lib/Hr/CallbackClient.php` and `apps/offboarding/lib/BackgroundJob/SendCallbacksJob.php` (FR-064, FR-065, R18): approval checked on every attempt, own redirect handling, order per plan. Times and results per `data-model.md`: `offboarding_hr_callbacks.first_attempt_at`, `offboarding_hr_callbacks.next_attempt_at`, `offboarding_hr_callbacks.last_status`, `offboarding_hr_callbacks.last_response` (depends on T107)
- [X] T109 [US5] Accept plans whose successor was set by a connector that exists and is not paused in `apps/offboarding/lib/Service/RoleHandoverService.php` and extend its test (FR-044; needs T086 from US4; depends on T101)
- [X] T110 [US5] Wire controllers, jobs and listener in `apps/offboarding/lib/AppInfo/Application.php`, `apps/offboarding/appinfo/info.xml` and `apps/offboarding/appinfo/routes.php`, add *event needs attention* to `apps/offboarding/lib/Notification/Notifier.php` and regenerate the OpenAPI files (depends on T103, T106, T108, T109)
- [X] T111 [US5] Show *From HR (product)* and the warning before changing an HR plan (`confirmHrOverwrite`) in `apps/offboarding/src/views/PlanDetails.vue` and `apps/offboarding/src/components/OffboardingDialog.vue` (FR-060; depends on T110)

**Checkpoint**: The HR scenarios of the quickstart pass through the API

---

## Phase 8: User Story 6 - Administrators configure and operate connectors (Priority: P2)

**Goal**: Offboarding admins run connectors without instance-admin help in daily work.

**Independent Test**: As an offboarding admin, take a connector from creation through mapping, first signed event, failed callback, rotation, pause and deletion.

### Tests for User Story 6

- [X] T112 [P] [US6] Tests in `apps/offboarding/tests/Controller/ConnectorControllerTest.php`: secret never returned after creation or rotation, former secret invalid at once, pause and resume from Setup and Live, internal destination pending until an instance admin approves, test event without effect on plans or state
- [X] T113 [P] [US6] Tests in `apps/offboarding/tests/BackgroundJob/CleanupJobTest.php`: newest 500 deliveries kept per connector; event IDs kept 90 days and while the plan is open
- [X] T114 [P] [US6] Scenarios for US6 acceptance 1 to 5 in `build/integration/offboarding_features/connectors.feature`

### Implementation for User Story 6

- [X] T115 [US6] Add change, rotate, pause, resume and delete to `apps/offboarding/lib/Service/ConnectorService.php` and `apps/offboarding/lib/Controller/ConnectorController.php`, with `offboarding_connectors.state_before_pause` and `offboarding_connectors.mapping` per `data-model.md`. Deletion erases what `data-model.md` lists and keeps open plans editable (FR-048, FR-049, FR-053)
- [X] T116 [US6] Add the delivery log and *Send test event* to `apps/offboarding/lib/Controller/ConnectorController.php`. A test event runs through mapping and validation, is logged as `test`, and never matches accounts, changes a plan or takes the connector Live (FR-067, FR-068; depends on T115)
- [X] T117 [P] [US6] Implement `apps/offboarding/lib/BackgroundJob/CleanupJob.php`
- [X] T118 [P] [US6] Implement `apps/offboarding/lib/Command/ListConnectors.php` with a test in `apps/offboarding/tests/Command/ListConnectorsTest.php` proving that no output format contains secrets (FR-069)
- [X] T119 [US6] Wire job, command and routes in `apps/offboarding/appinfo/info.xml` and `apps/offboarding/appinfo/routes.php` and regenerate the OpenAPI files (depends on T116, T117, T118)
- [X] T120 [P] [US6] Build connector list and editor in `apps/offboarding/src/components/ConnectorList.vue` and `apps/offboarding/src/components/ConnectorEditor.vue`: state, event address, secret shown once, mapping from a sample, destinations with approval, hints on account-name mapping and outgoing proxies
- [X] T121 [P] [US6] Build delivery log and *Needs attention* in `apps/offboarding/src/components/DeliveryLog.vue` and `apps/offboarding/src/components/AttentionList.vue`; payloads and responses only as plain text, with a Vitest test for markup in both
- [X] T122 [US6] Add both to `apps/offboarding/src/settings-admin.ts` and add the browser test `tests/playwright/e2e/offboarding/connectors.spec.ts` (depends on T119, T120, T121)

**Checkpoint**: The HR integration can be run by offboarding admins alone, except for internal destinations and leavers in `admin`

---

## Phase 9: User Story 7 - Sharers decide who gets their files next (Priority: P3)

**Goal**: People who shared with the leaver are told once and can re-share with the successor in one click.

**Independent Test**: Share files with the leaver from inside and outside their groups, complete the cutoff, and check that the successor gains access only after the sharer acts (quickstart scenario 6).

### Tests for User Story 7

- [X] T123 [P] [US7] Tests in `apps/offboarding/tests/Service/SharerItemServiceTest.php`: one combined notification per sharer, permissions limited to what the leaver had and the sharer may still give, sharer lost the file or the right to share, successor already has access, foreign items `404`, repetition
- [X] T124 [P] [US7] Scenarios for US7 acceptance 1 to 3 in `build/integration/offboarding_features/sharers.feature`

### Implementation for User Story 7

- [X] T125 [US7] Create the migration `apps/offboarding/lib/Migration/Version1000Date20261227000004.php` with `SharerItem` and `SharerItemMapper` in `apps/offboarding/lib/Db/`, per `data-model.md`: `offboarding_sharer_items.plan_id`, `offboarding_sharer_items.sharer_uid`, `offboarding_sharer_items.share_id`, `offboarding_sharer_items.file_id`, `offboarding_sharer_items.permissions`, `offboarding_sharer_items.status`
- [X] T126 [US7] Implement `apps/offboarding/lib/Service/SharerItemService.php` (FR-040): collect personal incoming shares, re-share, dismiss. `offboarding_sharer_items.permissions` (`data-model.md`) is the upper limit. Shares from other servers cannot be offered and are recorded for the report as not transferred (depends on T125)
- [X] T127 [US7] Implement `apps/offboarding/lib/Cutoff/Step/NotifySharersStep.php` and `apps/offboarding/lib/Controller/SharerItemController.php` (depends on T126)
- [X] T128 [US7] Wire step and routes in `apps/offboarding/lib/AppInfo/Application.php` and `apps/offboarding/appinfo/routes.php`, add the notification with *Re-share with successor* for a single item and a link to the page for several to `apps/offboarding/lib/Notification/Notifier.php`, and regenerate the OpenAPI files (depends on T127)
- [X] T129 [US7] Build `apps/offboarding/src/views/SharerItems.vue` in the app page, reachable without a plan of one's own, and test it in `tests/playwright/e2e/offboarding/sharers.spec.ts` (depends on T128)

**Checkpoint**: Incoming shares never pass on without the sharer

---

## Phase 10: User Story 8 - Report, trace and recover (Priority: P3)

**Goal**: Creator and successor receive a report, administrators can trace every action and retry a failed run. This phase also adds the remaining cutoff step, the out-of-office reply.

**Independent Test**: Force a failure at each cutoff step, retry, and compare final state, report and audit log (quickstart scenarios 6 and 7).

### Tests for User Story 8

- [X] T130 [P] [US8] Tests in `apps/offboarding/tests/Service/ReportServiceTest.php`: every figure of FR-046, access of FR-047, withheld group names only for administrators, HR plans go to the connector's creator, no personal names, sent once per recipient
- [X] T131 [P] [US8] Tests in `apps/offboarding/tests/Cutoff/Step/SetOutOfOfficeStepTest.php`: template placeholders, an existing absence replaced, end date of R13, works for a disabled account
- [X] T132 [P] [US8] Tests in `apps/offboarding/tests/Command/RetryPlanTest.php` and additions to `apps/offboarding/tests/Controller/PlanControllerTest.php`: who may retry, new successor only before a file moved, exit codes
- [X] T133 [P] [US8] Failure injection for each of the nine steps in `apps/offboarding/tests/Cutoff/CutoffFailureTest.php`: after retry the same final state as an undisturbed run, without duplicate shares, notifications or group changes
- [X] T134 [P] [US8] Scenarios in `build/integration/offboarding_features/audit.feature`: a full life cycle gives every audit action of `contracts/integration.md` with its actor (SC-012) and reaches the activities of FR-071

### Implementation for User Story 8

- [X] T135 [US8] Create the migration `apps/offboarding/lib/Migration/Version1000Date20261227000005.php` with `Report` and `ReportMapper` in `apps/offboarding/lib/Db/`, per `data-model.md`: `offboarding_reports.plan_id`, `offboarding_reports.summary`, `offboarding_reports.leaver_could_review`, `offboarding_reports.created_at`
- [X] T136 [P] [US8] Implement `apps/offboarding/lib/Cutoff/Step/SetOutOfOfficeStep.php` through `AbsenceService` (FR-043, R13)
- [X] T137 [US8] Implement `apps/offboarding/lib/Service/ReportService.php` and `apps/offboarding/lib/Cutoff/Step/DeliverReportStep.php`, building `offboarding_reports.summary` per `data-model.md` from steps and items and recording each recipient in the ledger (FR-046; depends on T135)
- [ ] T138 [P] [US8] Tell the contributor that `dompdf/dompdf` 3.1 needs a pull request in `nextcloud/3rdparty` (R14) and, once merged, update the `3rdparty` submodule reference in a commit of its own
- [X] T139 [US8] Implement `apps/offboarding/lib/Service/PdfRenderer.php` with the options of R14 and tests in `apps/offboarding/tests/Service/PdfRendererTest.php` (escaped names, no remote loading, Japanese text). Without the library, the PDF is not offered and everything else works (depends on T137, T138)
- [X] T140 [US8] Add report and PDF download to `apps/offboarding/lib/Controller/ReportController.php`, extending its test. Resolve file names only for permitted viewers (FR-047; depends on T137, T139)
- [X] T141 [US8] Add retry to `apps/offboarding/lib/Controller/PlanController.php` and the commands `apps/offboarding/lib/Command/RetryPlan.php` and `apps/offboarding/lib/Command/ListPlans.php`; allow a new successor in `failed` in `apps/offboarding/lib/Service/PlanService.php` until a file has moved, with the ledger as evidence (FR-013, FR-042, FR-069)
- [X] T142 [P] [US8] Implement `apps/offboarding/lib/Activity/Provider.php` and `apps/offboarding/lib/Activity/Setting.php` with tests in `apps/offboarding/tests/Activity/ProviderTest.php` (FR-071)
- [X] T143 [US8] Wire steps, commands, activity and routes in `apps/offboarding/lib/AppInfo/Application.php`, `apps/offboarding/appinfo/info.xml` and `apps/offboarding/appinfo/routes.php`, add *report ready* to `apps/offboarding/lib/Notification/Notifier.php` and `apps/offboarding/lib/Service/MailService.php`, and regenerate the OpenAPI files (depends on T136, T140, T141, T142)
- [X] T144 [US8] Build `apps/offboarding/src/views/ReportView.vue`, *Retry* and *Choose another successor* in `apps/offboarding/src/views/PlanDetails.vue`, and the out-of-office template in `apps/offboarding/src/components/PlanSettings.vue`; test in `tests/playwright/e2e/offboarding/report.spec.ts` (depends on T143)

**Checkpoint**: All nine cutoff steps exist, and a failure at any of them can be recovered

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T145 [P] Run parallel create, change, cancel, mark and cutoff start against SQLite and PostgreSQL in `apps/offboarding/tests/Service/PlanConcurrencyTest.php`
- [X] T146 [P] Implement `apps/offboarding/lib/Service/TelemetryService.php` with tests in `apps/offboarding/tests/Service/TelemetryServiceTest.php`: only the aggregates of FR-073. Name the follow-up in `survey_client` to the contributor
- [X] T147 [P] Check all screens in `apps/offboarding/src/` for keyboard use, focus, labels and screen reader output, and all text for translation (FR-075)
- [ ] T148 Go through *To verify during implementation* in `specs/001-offboarding-handover/research.md` on a live instance: clients, storage types, encryption, Talk, Teams and Deck shares, remote wipe, external apps using file IDs. Handle anything that fails in `apps/offboarding/lib/` before release
- [X] T149 Measure a cutoff and a preview listing with several hundred thousand files, and filesystem setup for accounts without a plan (at most two indexed queries); fix findings in `apps/offboarding/lib/Preview/` and `apps/offboarding/lib/Service/FileHandoverService.php`
- [X] T150 [P] Run `apps/files/tests/Service/OwnershipTransferServiceTest.php` and `tests/playwright/e2e/files/transfer-ownership.spec.ts` unchanged, and confirm that no file under `apps/files/` was modified (FR-074)
- [ ] T151 Ask the contributor for a security review of `apps/offboarding/lib/Preview/`, `apps/offboarding/lib/Cutoff/` and `apps/offboarding/lib/Hr/`; findings go to the contributor, never into public issues
- [ ] T152 Enable the app by default: add `offboarding` to `shippedApps` and `defaultEnabled` in `core/shipped.json` and to the expected list in `build/integration/features/provisioning-v1.feature`. Only after US1 to US4, US7 and US8 are complete, the confidentiality matrix passes, the PDF works, and T145 and T147 to T151 are done for them
- [X] T153 [P] Complete the description in `apps/offboarding/appinfo/info.xml` and give the contributor text for the admin, user and developer manuals (separate repository): system cron, paused links, backups, legal hold, trust in offboarding admins and connector secrets, proxies, HR signature
- [X] T154 Run all automated checks of `specs/001-offboarding-handover/quickstart.md` on SQLite and PostgreSQL, including autoloader, OpenAPI, Psalm, code style and lint, and fix what they report in `apps/offboarding/`
- [ ] T155 Go through scenarios 1 to 7 and the manual checks of `specs/001-offboarding-handover/quickstart.md` on a live instance, and give the contributor the steps to repeat them. Report which were run and which were not

---

## Dependencies & Execution Order

### Phases and stories

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ──▶ US3 ───────────────┐
                              ├─▶ US4 ─┐                     │
                              ├─▶ US7 ─┼─▶ US8 ──────────────┼─▶ enable by default (T152)
                              │        │                     │
                              └────────┴─▶ US5 ─▶ US6 ─▶ separate delivery
```

| Story | Needs | Why |
|-------|-------|-----|
| US1 | Foundational | |
| US2 | US1 | Deletion is a cutoff step |
| US3 | US1, US2 | The preview must not exist without the personal filter |
| US4 | US1 | Handover of roles is a cutoff step |
| US5 | US1; US4 only for T109 | HR events use the same plans |
| US6 | US5 | Operates what US5 creates |
| US7 | US1 | Notifying sharers is a cutoff step |
| US8 | US1; US2, US4 and US7 for the full report and for T133 | Reports the results of all steps |

Phases follow the priorities of the spec. The minimum release needs US7 and US8 but not US5 and US6, so a team aiming for it first works in the order US1, US2, US3, US4, US7, US8.

### Mapping to the delivery slices of the plan

| Slice | Tasks |
|-------|-------|
| 1 Skeleton, plans, dialog | Phases 1 and 2; US1 planning and interface |
| 2 Personal folders | US2 except T055 |
| 3 Cutoff, retry, commands | US1 cutoff; T055; T141 |
| 4 Roles, sharers, out of office, report | US4, US7, rest of US8 |
| 5 Preview, enabling | US3, T152 |
| 6 HR events, connectors | US5 except callbacks and polling; US6 except delivery log |
| 7 Callbacks, polling, log | T107, T108, polling part of T103, T116 |
| 8 Telemetry, documentation | T146, T153 |

Split a slice further when its pull request approaches several thousand lines. T041 is then divided along the same lines.

### Within a story

Tests, then migration and entities, services, controllers and steps, the *Wire* task, interface, browser test.

### Parallel opportunities

- Setup: T003, T004 and T005 after T002
- Foundational: tests T006 to T008; then T011, T012, T014, T015, T016
- All test tasks within a story, and interface tasks marked [P] against the documented API
- After US1: US2, US4 and US7 by different people. They meet only in the *Wire* tasks and `Notifier.php`

## Parallel Examples

| Story | Can run together |
|-------|------------------|
| US1 | T019 to T026; then T027, T028, T029, T031, T032, T033, T036, T037, T040; then T042, T043, T044 |
| US2 | T046 to T050; T059 beside the mark tasks; T061, T062 |
| US3 | T064 to T069; T071 beside T070; T081 |
| US4 | T083 to T085 |
| US5 | T091 to T096; T099, T100 beside T097 |
| US6 | T112 to T114; T117, T118, T120, T121 |
| US7 | T123, T124 |
| US8 | T130 to T134; T136, T138, T142 beside T135 |

---

## Implementation Strategy

1. **MVP**: Setup, Foundational, US1 **and US2**. US1 alone can be demonstrated but not released, because it would hand over private folders. Validate with quickstart scenarios 1 (without retry) and 2.
2. **Minimum release** (FR-001 to FR-047 and audit): add US3, US4, US7 and US8, then T152.
3. **HR integration**: add US5 and US6. They can ship later, since nothing in the minimum release depends on them.

Until T152 the app must be enabled by hand, so unfinished stories never reach users. Stop at each checkpoint and validate the story on its own.

---

## Requirement coverage

| Requirements | Tasks |
|--------------|-------|
| FR-001 to FR-007 Access | T006, T012, T013, T030, T031 |
| FR-008 to FR-016 Plans | T009 to T017, T027, T030, T141 |
| FR-017 to FR-026 Preview | T064 to T082 |
| FR-027 to FR-031 Personal folders | T046 to T063 |
| FR-032 to FR-043 Cutoff | T034 to T039, T055, T079, T126, T136, T141 |
| FR-044, FR-045 Roles | T086 to T090, T109 |
| FR-046, FR-047 Report | T137 to T140, T144 |
| FR-048 to FR-060, FR-076 Connectors and events | T101 to T106, T115, T111 |
| FR-061 to FR-066 Callbacks and polling | T099, T103, T107, T108 |
| FR-067 to FR-069 Administration | T031, T116, T118, T141, T120, T121 |
| FR-070 to FR-072 Audit, activity, events | T015, T014, T142, T134 |
| FR-073 to FR-075 Telemetry, regression, accessibility | T146, T150, T147 |

## Notes: decisions made while writing the tasks

Nobody was available to ask. These points were open or contradictory in the design documents; correct them there if a different answer is wanted.

1. **Already disabled leaver**: The spec says immediate cutoff applies after confirmation, while the API contract asks for confirmation only when the day is today or earlier. The tasks follow the spec: such a plan always goes to cutoff at once, and people must send `confirmImmediate` (T017, T030).
2. **Callback address**: `data-model.md` clears an event's data once settled, but later callbacks need its address (FR-061). The address alone is kept while the plan is open (T105).
3. **Status changes without a public event**: `in_handover` and `failed` must reach HR but have no event class. All changes therefore pass through `PlanService::transition()` (T017, T107).
4. **Several hold reasons**: Confirming a held event settles one reason and re-checks the rest. Confirming an event held for another connector's plan takes the plan over. Unmatched events can only be dismissed, because the contract has no way to choose an account (T106).
5. **Incoming shares from other servers**: Their sharers cannot be notified, so they appear in the report (T126).
6. **Files not listed in the plan**: `REUSE.toml`, `.tx/config` and `build/integration/features/provisioning-v1.feature` also list bundled apps (T003, T152). `PlanPresenter`, `ReadinessService` and `SharerItemService` are new classes beyond the plan's list.
7. **One migration per story** instead of one for all tables, so that each slice can be reviewed and merged alone.
8. **Out of office** belongs to no user story in the spec. It is placed in US8, which completes the cutoff steps.
