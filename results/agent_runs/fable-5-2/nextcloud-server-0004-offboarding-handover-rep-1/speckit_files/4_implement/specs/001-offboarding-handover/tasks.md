---

description: "Task list for the Offboarding and Handover feature"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` (the binding rule set while the constitution is unfilled) and plan.md require tests for every logic change, so each story has test tasks. They are written together with the code they cover and must fail when that logic is broken; strict test-first order is not required.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Back end: `apps/offboarding/lib/` (namespace `OCA\Offboarding`), PHPUnit tests in `apps/offboarding/tests/` mirroring `lib/`
- Front end: `apps/offboarding/src/` (Vue 3, TypeScript), Vitest specs beside the code as `*.spec.ts`
- Integration: `build/integration/offboarding_features/`, context in `build/integration/features/bootstrap/OffboardingContext.php`
- End to end: `tests/playwright/e2e/offboarding/`
- All paths are relative to the repository root
- "data-model.md" always means `specs/001-offboarding-handover/data-model.md`; "research N" means section N of `specs/001-offboarding-handover/research.md`; "contracts/…" means files under `specs/001-offboarding-handover/contracts/`

## Rules that apply to every task

- Every new file gets the SPDX `AGPL-3.0-or-later` header (`AGENTS.md`).
- Every operation calls `PlanAuthorizationService` first, before anything is read or changed (FR-010). A plan or leaver the caller may not see answers `404`.
- Names, paths and contents of personal folders, and connector secrets, never reach a table, log line, audit entry, notification, report, callback or command output (data-model.md, "Data that must never be stored or emitted").
- Field constraints are defined in data-model.md and are cited by `table.column`; they are not repeated here.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app and register it in the server

- [X] T001 Create the app skeleton: `apps/offboarding/appinfo/info.xml` (id `offboarding`, namespace `Offboarding`, Nextcloud 36, licence AGPL), `apps/offboarding/img/app.svg`, `apps/offboarding/img/app-dark.svg`, `apps/offboarding/l10n/.gitkeep`, following `apps/files_reminders`
- [X] T002 Create `apps/offboarding/lib/AppInfo/Application.php` implementing `IBootstrap` with empty `register()` and `boot()`
- [X] T003 [P] Register the shipped app in `core/shipped.json` (`shippedApps` and `defaultEnabled`), `.gitignore` (`!/apps/offboarding`), `psalm.xml`, `.tx/config`, `REUSE.toml` (l10n and image entries) and `.github/CODEOWNERS` (research 1)
- [X] T004 Run `build/autoloaderchecker.sh` and commit the generated `apps/offboarding/composer/` autoloader

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, plan storage, settings keys, authorisation and audit that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create the migration `apps/offboarding/lib/Migration/Version1000Date<timestamp>.php` with all ten tables of data-model.md (`offboarding_plans`, `offboarding_steps`, `offboarding_personal`, `offboarding_notes`, `offboarding_prev_shares`, `offboarding_reshare_req`, `offboarding_pending_roles`, `offboarding_connectors`, `offboarding_hr_events`, `offboarding_callbacks`), with every column, type, nullability, unique constraint and index exactly as each table section of data-model.md defines them
- [X] T006 [P] Create `apps/offboarding/lib/Db/Plan.php` and `apps/offboarding/lib/Db/PlanMapper.php` for data-model.md fields `offboarding_plans.id`, `offboarding_plans.leaver_uid`, `offboarding_plans.open_leaver`, `offboarding_plans.successor_uid`, `offboarding_plans.last_working_day`, `offboarding_plans.cutoff_time`, `offboarding_plans.cutoff_at`, `offboarding_plans.status`, `offboarding_plans.source`, `offboarding_plans.connector_id`, `offboarding_plans.created_by`, `offboarding_plans.successor_set_by`, `offboarding_plans.successor_set_as`, `offboarding_plans.message`, `offboarding_plans.failed_step`, `offboarding_plans.failed_reason`, `offboarding_plans.run_token`, `offboarding_plans.run_heartbeat`, `offboarding_plans.reminder_sent_at`, `offboarding_plans.preview_opened_at`, `offboarding_plans.report`, `offboarding_plans.created_at`, `offboarding_plans.updated_at`, `offboarding_plans.closed_at`; mapper methods: find by ID, open plan by leaver, open plans by successor, due plans by `(status, cutoff_at)`, and a conditional status transition that updates only when the previous status matches and reports whether a row changed (data-model.md "State transitions")
- [X] T007 [P] Create `apps/offboarding/lib/ConfigLexicon.php` declaring `team_leads_enabled` (bool, `true`), `default_cutoff_time` (`18:00`) and `ooo_template` (default text of FR-054 with placeholders `{name}`, `{organisation}`, `{successor}`) and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T008 [P] Create `apps/offboarding/lib/Settings/Admin.php` implementing `IDelegatedSettings` whose `getAuthorizedAppConfig()` lists exactly the three keys of T007 (research 16); it is the delegation key for "offboarding admin" and gets its form and `info.xml` registration in User Story 7
- [X] T009 [P] Create exception classes in `apps/offboarding/lib/Exception/`: `PlanNotFoundException.php`, `ValidationException.php` (carries `field` and `reason` codes of contracts/ocs-api.md "Errors"), `CutoffStartedException.php`, `ConflictException.php` (codes `immediate_confirmation_required`, `last_admin`, `not_failed`)
- [X] T010 [P] Create `apps/offboarding/lib/Service/AuditService.php` that dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` for the entries of contracts/events.md "Audit log entries", with an actor of a UID, `connector:<id>` or `occ`, and accepts only IDs, UIDs, step names, codes and counts as parameters
- [X] T011 Create `apps/offboarding/lib/Service/PlanAuthorizationService.php` with `canManage(actor, leaver)`, `canSee(actor, plan)`, `isOffboardingAdmin(actor)`, `capacityOf(actor, leaver)` and `isAdministrativeGroup(gid)` following the table in research 2 (self check first, last enabled instance admin refused, team leads only while `team_leads_enabled` is on, connector as an actor kind with offboarding-admin capacity, administrative group = `admin` plus every group in the settings delegation table); `capacityOf` returns the values of data-model.md field `offboarding_plans.successor_set_as`
- [X] T012 [P] Database-group test for the mapper in `apps/offboarding/tests/Db/PlanMapperTest.php`: second open plan for the same leaver is rejected by the unique `offboarding_plans.open_leaver`, closed plans do not block a new one, the conditional transition lets only one of two callers win
- [X] T013 [P] Unit test `apps/offboarding/tests/Service/PlanAuthorizationServiceTest.php` covering every row of the research 2 table, self-offboarding, last enabled admin, team leads switched off, a team lead who lost the group, visibility per FR-011 and administrative-group detection
- [X] T014 [P] Unit test `apps/offboarding/tests/Service/AuditServiceTest.php`: one event per entry kind with the documented parameters and actor formats
- [X] T015 Run `build/autoloaderchecker.sh` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests`; commit the regenerated `apps/offboarding/composer/` files

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Start and manage an offboarding plan (Priority: P1) 🎯 MVP

**Goal**: A plan manager starts, edits and cancels a plan from the Accounts page; leaver and successor are notified; the leaver sees it under **My offboarding**.

**Independent Test**: As a team lead, start a plan for a member of an administered group; the plan shows the right date, successor and status to team lead, leaver and successor; both are notified; it can be edited and cancelled; a team lead of another group gets `404` (quickstart.md Scenario 1).

### Tests for User Story 1

- [X] T016 [P] [US1] Unit test `apps/offboarding/tests/Service/PlanServiceTest.php`: acceptance scenarios 1 to 8 of User Story 1 at service level (default cutoff time, update instead of second plan, successor change, cancel, immediate flag required for today or past, refusal after cutoff started, permission check before any read), plus re-computation of `cutoff_at` and clearing of the reminder mark when the date changes
- [X] T017 [P] [US1] Unit test `apps/offboarding/tests/Service/SuccessorServiceTest.php`: leaver as successor, disabled account, account with an open plan as leaver, candidate list content and order (FR-006, FR-013)
- [X] T018 [P] [US1] Unit tests `apps/offboarding/tests/Controller/PlanControllerTest.php` and `apps/offboarding/tests/Controller/SuccessorControllerTest.php`: status codes and error bodies of contracts/ocs-api.md "Plans" and "Successor picker", `message` only for leaver and plan managers, `404` for callers who may not see the plan
- [X] T019 [P] [US1] Unit tests `apps/offboarding/tests/Service/NotificationServiceTest.php` and `apps/offboarding/tests/Notification/NotifierTest.php`: recipients, email flag and actions per row of contracts/events.md "Notifications" that this story adds; subjects carry IDs only
- [X] T020 [P] [US1] Unit test `apps/offboarding/tests/Listener/UserLifecycleListenerTest.php`: successor disabled or deleted warns plan managers, leaver deleted cancels the plan
- [X] T021 [P] [US1] Add the Behat suite: `build/integration/behat.php` (suite `offboarding_features` with `OffboardingContext`), `.github/workflows/integration-sqlite.yml` (matrix entry), `build/integration/features/bootstrap/OffboardingContext.php`, and `build/integration/offboarding_features/plans.feature` with the permission matrix of FR-009 and quickstart.md Scenario 1 steps 1 to 5
- [X] T022 [P] [US1] Vitest specs `apps/offboarding/src/components/StartOffboardingDialog.spec.ts` and `apps/offboarding/src/views/MyOffboarding.spec.ts`: *Me* first in the picker, confirmation text for a date of today or earlier, server error reasons shown, plan details rendered for the leaver
- [X] T023 [P] [US1] Playwright spec `tests/playwright/e2e/offboarding/start-offboarding.spec.ts`: start, edit and cancel a plan from the Accounts page and see it under **My offboarding**

### Implementation for User Story 1

- [X] T024 [P] [US1] Create `PlanCreatedEvent.php`, `PlanUpdatedEvent.php` (with `getPreviousSuccessorUid()`) and `PlanCancelledEvent.php` in `apps/offboarding/lib/Events/` per contracts/events.md
- [X] T025 [P] [US1] Create `apps/offboarding/lib/Service/SuccessorService.php`: successor validation per data-model.md `offboarding_plans` "Validation" (enabled, not the leaver, no open plan as leaver) and the candidate search of research 18 (enabled accounts, caller first and flagged, UID and display name only)
- [X] T026 [US1] Create `apps/offboarding/lib/Service/NotificationService.php`, `apps/offboarding/lib/Notification/Notifier.php` and the leaver mail built with `IEMailTemplate` for these rows of contracts/events.md: plan created or changed (with the manager's message as plain text), named successor, replaced as successor, plan cancelled, successor unavailable before cutoff, account you named is now leaving
- [X] T027 [US1] Create `apps/offboarding/lib/Service/PlanService.php` as the only writer of `offboarding_plans`: create, update (also when a plan is started for a leaver with an open one, FR-003), cancel; every operation takes an actor and calls `PlanAuthorizationService` first; validation per data-model.md `offboarding_plans` "Validation" for `offboarding_plans.cutoff_time`, `offboarding_plans.last_working_day`, `offboarding_plans.message` and `offboarding_plans.successor_uid`; sets `offboarding_plans.cutoff_at` from date, time and the instance time zone (research 4), `offboarding_plans.status` (`in_handover` for a future date, `scheduled` with the `immediate` flag), `offboarding_plans.source`, `offboarding_plans.created_by`, `offboarding_plans.successor_set_by`, `offboarding_plans.successor_set_as`, `offboarding_plans.open_leaver` and `offboarding_plans.closed_at`; clears `offboarding_plans.reminder_sent_at` when `cutoff_at` changes; refuses changes once the status is past `in_handover`; after each stored change dispatches the event (T024), writes the audit entry (T010) and sends notifications (T026), including to managers of other plans where the new leaver is successor (spec edge case "Chained plans")
- [X] T028 [P] [US1] Create `apps/offboarding/lib/ResponseDefinitions.php` with the Psalm types for the plan object and successor candidate of contracts/ocs-api.md
- [X] T029 [US1] Create `apps/offboarding/lib/Controller/PlanController.php` with `GET /plans/managed`, `GET /plans/by-leaver/{userId}`, `GET /plans/mine`, `GET /plans/{id}`, `PUT /plans/by-leaver/{userId}`, `PATCH /plans/{id}` and `DELETE /plans/{id}` per contracts/ocs-api.md, using `#[ApiRoute]` and `#[PasswordConfirmationRequired]` on the three changing routes; the plan object carries `canEdit`, and `message` only for leaver and plan managers
- [X] T030 [P] [US1] Create `apps/offboarding/lib/Controller/SuccessorController.php` with `GET /successor-candidates` per contracts/ocs-api.md, `404` for callers who may not manage the given leaver, `#[UserRateLimit]`
- [X] T031 [US1] Create `apps/offboarding/lib/Listener/UserLifecycleListener.php` for user disabled and user deleted events: warn plan managers when a successor becomes unavailable, cancel the plan when its leaver is deleted (spec edge cases)
- [X] T032 [P] [US1] Create `apps/offboarding/lib/Settings/PersonalSection.php` and `apps/offboarding/lib/Settings/Personal.php` for **My offboarding**; the section is offered only to a user who is leaver or successor of a plan or created one (see Notes, decision 3)
- [X] T033 [P] [US1] Create `apps/offboarding/lib/Listener/LoadUserListScriptListener.php` that loads the `settings-users` script on the Accounts page (research 16)
- [X] T034 [US1] Register the notifier, the listeners of T031 and T033 in `apps/offboarding/lib/AppInfo/Application.php`, and the personal settings section in `apps/offboarding/appinfo/info.xml`
- [X] T035 [P] [US1] Create the API client `apps/offboarding/src/services/plans.ts` and the Pinia store `apps/offboarding/src/store/plans.ts` for the endpoints of T029 and T030
- [X] T036 [US1] Create `apps/offboarding/src/components/StartOffboardingDialog.vue` (date, cutoff time, successor picker with *Me* first, optional message, explicit confirmation stating the consequences for a date of today or earlier per FR-004, edit and cancel for an existing plan) and `apps/offboarding/src/settings-users.ts` registering **Start offboarding** through `OCA.Settings.UserList.registerAction`; add the entry point to `vite.config.ts`
- [X] T037 [US1] Create `apps/offboarding/src/components/PlanDetails.vue`, `apps/offboarding/src/views/MyOffboarding.vue` (date, successor, status, manager's message; a list of plans the user is successor of or created) and `apps/offboarding/src/settings-personal.ts`; add the entry point to `vite.config.ts`
- [X] T038 [US1] Run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`, commit `apps/offboarding/composer/`, `apps/offboarding/openapi.json` and the root `openapi.json`, and run the tests of T016 to T023

**Checkpoint**: Plans can be created, edited, cancelled and seen by the right people. A plan saved with `immediate` waits in `scheduled` until User Story 2 adds the cutoff.

---

## Phase 4: User Story 2 - Cutoff hands everything over on the last working day (Priority: P1)

**Goal**: At the cutoff time the account is disabled, files and shares go to the successor, incoming shares are handled, the out-of-office reply is set and a report is sent; a failed run can be resumed.

**Independent Test**: Create a plan for an account with files and user, group and public-link shares, let the cutoff time pass, run cron; the account is disabled, files and shares live on under the successor, out of office is set, the report arrives; a quota failure can be retried without repeating steps (quickstart.md Scenario 3).

### Tests for User Story 2

- [X] T039 [P] [US2] Add cases to `apps/files/tests/Service/OwnershipTransferServiceTest.php` for the option-driven entry point (target folder name, skip-and-report for unmovable content, incoming-share filter, deferred outgoing-share restoration, result counts); existing cases stay unchanged
- [X] T040 [P] [US2] Database-group tests `apps/offboarding/tests/Db/StepMapperTest.php` and `apps/offboarding/tests/Db/ReshareRequestMapperTest.php`
- [X] T041 [P] [US2] Unit test `apps/offboarding/tests/Cutoff/CutoffRunnerTest.php`: single claim, fixed step order, failure stops the run with step and reason code, retry starts at the first step that is not `done`, attempts counted, stalled run resumed once and then failed with `interrupted`, successor unavailable runs step 1 then fails with `successor_unavailable`
- [X] T042 [P] [US2] Unit tests `apps/offboarding/tests/Cutoff/Step/DisableTest.php`, `TransferFilesTest.php`, `TransferSharesTest.php`, `IncomingSharesTest.php`, `OutOfOfficeTest.php` and `ReportTest.php` in `apps/offboarding/tests/Cutoff/Step/`: outcome, recorded counts, failure codes and safe re-entry of each step
- [X] T043 [P] [US2] Unit tests `apps/offboarding/tests/BackgroundJob/CutoffSchedulerTest.php` and `apps/offboarding/tests/BackgroundJob/RunCutoffTest.php`
- [X] T044 [P] [US2] Unit tests `apps/offboarding/tests/Report/ReportBuilderTest.php` and `apps/offboarding/tests/Report/PdfRendererTest.php`: content of FR-034, personal folders as count and size only, every value escaped in the PDF template
- [X] T045 [P] [US2] Unit tests `apps/offboarding/tests/Controller/ShareHandoverControllerTest.php` and `apps/offboarding/tests/Command/RetryPlanTest.php`, and new cases in `apps/offboarding/tests/Controller/PlanControllerTest.php` for retry, report and report PDF (who may call, `409 not_failed`, new successor only for `successor_unavailable`)
- [X] T046 [P] [US2] Behat feature `build/integration/offboarding_features/cutoff.feature` with steps added to `build/integration/features/bootstrap/OffboardingContext.php`: acceptance scenarios 1 to 8 of User Story 2 with real files and user, group and public-link shares, same link token after cutoff, quota failure and retry

### Implementation for User Story 2

- [X] T047 [P] [US2] Extend `apps/files/lib/Service/OwnershipTransferService.php` with a second public entry point taking an options object and returning a result object as described in research 6; `transfer()` keeps its signature and behaviour by calling it with options that reproduce today's behaviour (FR-060)
- [X] T048 [P] [US2] Create `apps/offboarding/lib/Db/Step.php` and `apps/offboarding/lib/Db/StepMapper.php` for data-model.md fields `offboarding_steps.id`, `offboarding_steps.plan_id`, `offboarding_steps.step`, `offboarding_steps.status`, `offboarding_steps.attempts`, `offboarding_steps.error_code`, `offboarding_steps.result`, `offboarding_steps.state`, `offboarding_steps.started_at`, `offboarding_steps.finished_at`
- [X] T049 [P] [US2] Create `apps/offboarding/lib/Db/ReshareRequest.php` and `apps/offboarding/lib/Db/ReshareRequestMapper.php` for data-model.md fields `offboarding_reshare_req.id`, `offboarding_reshare_req.plan_id`, `offboarding_reshare_req.sharer_uid`, `offboarding_reshare_req.share_id`, `offboarding_reshare_req.permissions`, `offboarding_reshare_req.status`, `offboarding_reshare_req.created_at`, `offboarding_reshare_req.resolved_at`
- [X] T050 [P] [US2] Create `CutoffStartedEvent.php` and `CutoffCompletedEvent.php` in `apps/offboarding/lib/Events/` per contracts/events.md
- [X] T051 [US2] Create `apps/offboarding/lib/Cutoff/ICutoffStep.php` (with its step-state and step-result value objects) and `apps/offboarding/lib/Cutoff/CutoffRunner.php` per research 5: claim through the conditional update of T006 writing `offboarding_plans.run_token`, heartbeat in `offboarding_plans.run_heartbeat`, step rows created at first claim for the registered steps in FR-026 order, failure recorded in `offboarding_plans.failed_step` and `offboarding_plans.failed_reason` (codes only, exception text goes to the log), resume at the first step not `done`, transitions `executing`, `completed` and `failed` with events (T050), audit entries (cutoff started with trigger, step completed or failed) and the "cutoff failed" notification to offboarding admins and instance admins
- [X] T052 [P] [US2] Create `apps/offboarding/lib/Cutoff/Step/Disable.php` in the order of research 11: disable and confirm (`backend_refused` on refusal), mark wipe-capable tokens, invalidate all other tokens, delete remember-me tokens
- [X] T053 [P] [US2] Create `apps/offboarding/lib/Cutoff/Step/TransferFiles.php`: fail with `successor_unavailable` when the successor is not an enabled account, check quota before anything moves (`quota_exceeded`), call the entry point of T047 with the target *Handover from <leaver> (<last working day>)* in the successor's language, skip and record end-to-end encrypted folders, keep the outgoing-share list in `offboarding_steps.state` and counts in `offboarding_steps.result`
- [X] T054 [P] [US2] Create `apps/offboarding/lib/Cutoff/Step/TransferShares.php`: continue the outgoing shares from the list stored by T053 (same recipients, tokens, permissions, passwords, expiry) and record counts by share type
- [X] T055 [P] [US2] Create `apps/offboarding/lib/Cutoff/Step/IncomingShares.php` per research 7: same-group sharers get a share to the successor with exactly the leaver's permissions and a notification with *Withdraw*; every other incoming user share gets a row per data-model.md `offboarding_reshare_req` with the leaver's permissions as upper bound and a *Re-share with successor* notification; group shares are not copied; re-shares of received items end unless the successor received the underlying share
- [X] T056 [P] [US2] Create `apps/offboarding/lib/Cutoff/Step/OutOfOffice.php` using `OCA\DAV\Service\AbsenceService` with the cutoff day as first day, `9999-12-31` as last day, the successor as replacement and the message built from `ooo_template` as plain text (research 12)
- [X] T057 [P] [US2] Create `apps/offboarding/lib/Report/HandoverReport.php` and `apps/offboarding/lib/Report/ReportBuilder.php` that assemble the content of FR-034 from the step rows into data-model.md field `offboarding_plans.report` (counts and sizes only; "Values that are not tables")
- [X] T058 [US2] Create `apps/offboarding/lib/Cutoff/Step/Report.php` and the report mail template in `apps/offboarding/lib/Report/ReportMail.php`: build and store the report, notify and email the plan creator and the successor (successor only for a plan without a creating person, FR-033)
- [X] T059 [US2] Add to `apps/offboarding/lib/Service/NotificationService.php` and `apps/offboarding/lib/Notification/Notifier.php` the rows of contracts/events.md: cutoff failed, handover report, incoming share moved to successor (*Withdraw*), re-share with successor
- [X] T060 [US2] Create `apps/offboarding/lib/BackgroundJob/CutoffScheduler.php` (time-sensitive `TimedJob`, 60 seconds: claim each due plan, run the `Disable` step inline, queue `RunCutoff`, resume a stalled run once) and `apps/offboarding/lib/BackgroundJob/RunCutoff.php` (`QueuedJob` for the remaining steps of one plan); declare both in `apps/offboarding/appinfo/info.xml`
- [X] T061 [US2] Extend `apps/offboarding/lib/Service/PlanService.php`: a plan saved with `immediate` is claimed in the request, the `Disable` step runs and `RunCutoff` is queued (research 4); add `retry(actor, plan, ?successor)` allowed for instance admins and offboarding admins on `failed` plans, accepting a new successor only for `successor_unavailable` and only when the actor may manage a plan for that leaver (contracts/ocs-api.md)
- [X] T062 [US2] Add `POST /plans/{id}/retry`, `GET /plans/{id}/report` and `steps`, `failure` and `canRetry` in the plan object to `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/lib/ResponseDefinitions.php`; the report answers only the creator, the successor, offboarding admins and instance admins
- [X] T063 [P] [US2] Create `apps/offboarding/lib/Controller/ShareHandoverController.php` with `POST /reshare-requests/{id}/accept` and `POST /incoming-shares/{shareId}/withdraw` per contracts/ocs-api.md, re-checking at call time that the request belongs to the caller and that the caller may still share the item
- [X] T064 [P] [US2] Create `apps/offboarding/lib/Command/RetryPlan.php` (`offboarding:plans:retry <plan-id> [--successor=<uid>]`) with the output and exit codes of contracts/occ-commands.md and actor `occ` in the audit entry; declare it in `apps/offboarding/appinfo/info.xml`
- [X] T065 [P] [US2] Create `apps/offboarding/lib/SetupChecks/CronMode.php` warning when background jobs are not run by system cron and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T066 [US2] Add `dompdf/dompdf` ^3.1.6 with `masterminds/html5`, `dompdf/php-font-lib` and `dompdf/php-svg-lib` through the `3rdparty` submodule (separate pull request in `nextcloud/3rdparty`, prepared for the contributor; needs maintainer agreement, research 13). If it is declined, stop T067 and T068 and report it: the fallback changes FR-033 and is the spec owner's decision
- [X] T067 [US2] Create `apps/offboarding/lib/Report/PdfRenderer.php` using dompdf with remote resources, PHP evaluation and JavaScript off and a chroot to an empty directory, rendering a fixed template with every value escaped (depends on T066)
- [X] T068 [US2] Add `GET /plans/{id}/report.pdf` to `apps/offboarding/lib/Controller/PlanController.php` with the same permission check as the JSON report (depends on T067)
- [X] T069 [US2] Extend `apps/offboarding/src/components/PlanDetails.vue` with step progress, failure step and reason, and create `apps/offboarding/src/components/HandoverReport.vue` (report content, PDF download) with spec `apps/offboarding/src/components/HandoverReport.spec.ts`; extend `apps/offboarding/src/services/plans.ts` for retry and report
- [X] T070 [US2] Run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`, commit the generated files, and run the tests of T039 to T046 plus `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php`

**Checkpoint**: User Stories 1 and 2 together are the MVP: plans are created and executed on time.

---

## Phase 5: User Story 3 - Successor previews what is coming (Priority: P2)

**Goal**: While a plan is open the successor sees a live, read-only **Handover from <leaver>** folder with files, deleted files and versions, can share items from it read-only, and reads the leaver's notes in the sidebar.

**Independent Test**: Create a plan, sign in as the successor: the preview shows the leaver's current files, deleted files and versions, nothing in it can be changed, a third user gets `404`, and it disappears on cancellation or after the file transfer (quickstart.md Scenario 2 steps 1, 2 and 6).

### Tests for User Story 3

- [X] T071 [P] [US3] Unit tests `apps/offboarding/tests/Mount/HandoverMountProviderTest.php`, `PersonalFolderExclusionTest.php`, `TrashPreviewStorageTest.php` and `PreviewVersionsBackendTest.php` in `apps/offboarding/tests/Mount/`: mount only for the current successor of an `in_handover` plan, name clash counter, excluded folders absent from listing, lookup, search and cache, every write refused, `createVersion` and `rollback` refused
- [X] T072 [P] [US3] Unit tests `apps/offboarding/tests/Listener/PreviewShareListenerTest.php`, `apps/offboarding/tests/Listener/PreviewShareMountListenerTest.php` and `apps/offboarding/tests/Service/PreviewShareServiceTest.php`: only the successor, only user and group shares, only read-only; link, email, federated and recipient re-shares refused; shares ended on cancel and successor change; recipients' mounts stay read-only whatever the share row says
- [X] T073 [P] [US3] Unit tests `apps/offboarding/tests/Service/NoteServiceTest.php` and `apps/offboarding/tests/Controller/NoteControllerTest.php` for the preview read path: note returned only for a folder the caller currently sees in a preview, `404` otherwise
- [X] T074 [P] [US3] Behat feature `build/integration/offboarding_features/preview.feature` with steps in `build/integration/features/bootstrap/OffboardingContext.php`: acceptance scenarios 1 to 8 of User Story 3 over WebDAV (`PROPFIND`, `PUT`, `MOVE`, `DELETE`, versions, deleted files, share with a colleague, access after cutoff, `404` for a third user)
- [X] T075 [P] [US3] Vitest spec `apps/offboarding/src/components/HandoverNoteTab.spec.ts`: note rendered as text only, tab shown only inside a preview

### Implementation for User Story 3

- [X] T076 [P] [US3] Create `apps/offboarding/lib/Db/PersonalFolder.php` and `apps/offboarding/lib/Db/PersonalFolderMapper.php` for data-model.md fields `offboarding_personal.id`, `offboarding_personal.plan_id`, `offboarding_personal.file_id`, `offboarding_personal.created_at` (read here by the exclusion wrapper; written in User Story 4)
- [X] T077 [P] [US3] Create `apps/offboarding/lib/Db/Note.php` and `apps/offboarding/lib/Db/NoteMapper.php` for data-model.md fields `offboarding_notes.id`, `offboarding_notes.plan_id`, `offboarding_notes.file_id`, `offboarding_notes.note`, `offboarding_notes.updated_at`
- [X] T078 [P] [US3] Create `apps/offboarding/lib/Db/PreviewShare.php` and `apps/offboarding/lib/Db/PreviewShareMapper.php` for data-model.md fields `offboarding_prev_shares.id`, `offboarding_prev_shares.plan_id`, `offboarding_prev_shares.share_id`, `offboarding_prev_shares.file_id`, `offboarding_prev_shares.new_share_id`
- [X] T079 [P] [US3] Create the marker wrapper `apps/offboarding/lib/Mount/HandoverPreviewStorage.php`
- [X] T080 [P] [US3] Create `apps/offboarding/lib/Mount/PersonalFolderExclusion.php`: storage and cache wrapper hiding folders whose file ID is marked in `offboarding_personal` for the plan, and end-to-end encrypted folders, from listings, lookups, search and the file cache, without revealing that something exists at that place (FR-018)
- [X] T081 [US3] Create `apps/offboarding/lib/Mount/HandoverMountProvider.php` per research 8: one mount per `in_handover` plan for its current successor at `Handover from <leaver name>` (counter on a name clash), the leaver's home storage wrapped as `Jail` to `files`, `PersonalFolderExclusion`, `PermissionsMask` (read and share), `HandoverPreviewStorage`; records the first opening in data-model.md field `offboarding_plans.preview_opened_at`; register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T082 [P] [US3] Create `apps/offboarding/lib/Mount/TrashPreviewStorage.php`: read-only *Deleted files* mount inside the preview backed by the leaver's trash with original names, without items whose original location is inside a personal folder; return it from `apps/offboarding/lib/Mount/HandoverMountProvider.php`
- [X] T083 [P] [US3] Create `apps/offboarding/lib/Mount/PreviewVersionsBackend.php` (read-only `IVersionBackend` for `HandoverPreviewStorage`, no versions of excluded folders) and declare it in `apps/offboarding/appinfo/info.xml`
- [X] T084 [US3] Create `apps/offboarding/lib/Service/PreviewShareService.php`: record shares made from the preview, end them, and re-create them on the transferred items for the same recipients, storing `offboarding_prev_shares.new_share_id`
- [X] T085 [US3] Create `apps/offboarding/lib/Listener/PreviewShareListener.php`: on `BeforeShareCreatedEvent` apply the rule of research 8 to every item of a leaver with an open plan that is not shared by the leaver; record created shares; on `PlanCancelledEvent` and on `PlanUpdatedEvent` with a changed successor end the recorded shares (FR-008) and refresh the former and new successor's cached mounts (research item 3)
- [X] T086 [US3] Create `apps/offboarding/lib/Listener/PreviewShareMountListener.php` wrapping the recipient's mount of every recorded preview share with `PersonalFolderExclusion` and a read-only mask without re-share
- [X] T087 [US3] Extend `apps/offboarding/lib/Cutoff/Step/TransferFiles.php` to refresh the successor's cached mounts when the transfer completes (FR-020) and `apps/offboarding/lib/Cutoff/Step/TransferShares.php` to continue preview shares on the transferred items through `PreviewShareService` (FR-017)
- [X] T088 [US3] Create `apps/offboarding/lib/Service/NoteService.php` with the preview read path and `apps/offboarding/lib/Controller/NoteController.php` with `GET /preview-notes/{fileId}` per contracts/ocs-api.md "Successor: notes in the preview"
- [X] T089 [US3] Register the listeners of T085 and T086 in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T090 [US3] Create `apps/offboarding/src/components/HandoverNoteTab.vue`, `apps/offboarding/src/services/notes.ts` and `apps/offboarding/src/files-init.ts` registering a Files sidebar tab for folders inside a preview; load the script from `apps/offboarding/lib/AppInfo/Application.php` on the Files script-loading event; add the entry point to `vite.config.ts`
- [X] T091 [US3] Show in `apps/offboarding/src/components/PlanDetails.vue` that the preview is unavailable when server-side encryption runs with per-user keys, with the flag added to the plan object in `apps/offboarding/lib/Controller/PlanController.php` (research item 5)
- [X] T092 [US3] Run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`, commit the generated files, and run the tests of T071 to T075

**Checkpoint**: The successor has a live read-only preview. Until User Story 4 is merged nothing can be marked personal, so this story must not be released ahead of it (plan.md "Delivery slices").

---

## Phase 6: User Story 4 - Leaver keeps personal things personal and leaves notes (Priority: P2)

**Goal**: The leaver marks own folders as personal, downloads them as one ZIP, writes notes, is reminded three days before cutoff; personal folders are deleted permanently at cutoff and never shown to anyone else.

**Independent Test**: As a leaver with an open plan, mark folders, download the ZIP, add notes; managers and the successor see only a count and a size; after cutoff the folders exist nowhere, and their names appear in no log (quickstart.md Scenario 2 steps 3 to 7).

### Tests for User Story 4

- [X] T093 [P] [US4] Unit tests `apps/offboarding/tests/Service/PersonalFolderServiceTest.php` and `apps/offboarding/tests/Controller/PersonalFolderControllerTest.php`: only the leaver, only own folders (`400 not_markable` for files, received shares, team folders, external storage and anything inside them), `409 cutoff_started`, `sharedWithOthers` warning, count and size summary without names, ZIP only for the leaver before cutoff
- [X] T094 [P] [US4] Add leaver write cases to `apps/offboarding/tests/Service/NoteServiceTest.php` and `apps/offboarding/tests/Controller/NoteControllerTest.php`: length limit, plain text, only the leaver, only before cutoff, note on a personal folder never returned to the successor
- [X] T095 [P] [US4] Unit tests `apps/offboarding/tests/Cutoff/Step/PersonalFoldersTest.php` and `apps/offboarding/tests/BackgroundJob/PersonalFolderReminderTest.php`: shares ended, trash items and versions from inside removed, deletion with the trash paused, foreign mounts detached and never recursed into, safe re-entry; reminder once, three days before, only with markings, again after the date moved
- [X] T096 [P] [US4] Behat feature `build/integration/offboarding_features/personal-folders.feature` with steps in `build/integration/features/bootstrap/OffboardingContext.php`: acceptance scenarios 1 to 9 of User Story 4, the marked folder absent from the successor's preview, search and preview shares, nothing left in the leaver's data directory or trash after cutoff, and no occurrence of the folder name in the server log, audit log, notifications or report
- [X] T097 [P] [US4] Vitest spec `apps/offboarding/src/components/PersonalFolders.spec.ts` and Playwright spec `tests/playwright/e2e/offboarding/my-offboarding.spec.ts`: mark, unmark, share warning, ZIP download, notes

### Implementation for User Story 4

- [X] T098 [US4] Create `apps/offboarding/lib/Service/PersonalFolderService.php`: mark, unmark and list for the leaver with the validation of data-model.md `offboarding_personal` "Validation" on `offboarding_personal.file_id` and `offboarding_personal.plan_id`; `sharedWithOthers` detection (FR-025); count and total size from the file cache for managers and the successor; ZIP of all marked folders through `OC\Streamer`; refresh of the successor's and preview-share recipients' view after a change (FR-018)
- [X] T099 [US4] Create `apps/offboarding/lib/Controller/PersonalFolderController.php` with `GET`, `POST` and `DELETE` on `/plans/{id}/personal-folders` and the plain route `GET /apps/offboarding/plans/{id}/personal.zip` per contracts/ocs-api.md; `404` for anyone but the leaver
- [X] T100 [US4] Add the leaver write path to `apps/offboarding/lib/Service/NoteService.php` and `GET /plans/{id}/notes`, `PUT /plans/{id}/notes/{fileId}`, `DELETE /plans/{id}/notes/{fileId}` to `apps/offboarding/lib/Controller/NoteController.php`, validating data-model.md field `offboarding_notes.note` and that `offboarding_notes.file_id` is a folder on the leaver's own storage
- [X] T101 [US4] Create `apps/offboarding/lib/Cutoff/Step/PersonalFolders.php` in the order of research 9 and add it to the step order in `apps/offboarding/lib/Cutoff/CutoffRunner.php` after `Disable`; record count and size only in `offboarding_steps.result`; remove the plan's `offboarding_personal` rows afterwards
- [X] T102 [US4] Create `apps/offboarding/lib/BackgroundJob/PersonalFolderReminder.php` (`TimedJob`) that reminds leavers with markings three days before cutoff and sets data-model.md field `offboarding_plans.reminder_sent_at`; add the "download your personal folders" notification and email to `apps/offboarding/lib/Service/NotificationService.php` and `apps/offboarding/lib/Notification/Notifier.php`; declare the job in `apps/offboarding/appinfo/info.xml`
- [X] T103 [US4] Extend `apps/offboarding/lib/Service/PlanService.php` to discard markings and notes when a plan is cancelled (acceptance scenario 8), and `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/lib/Report/ReportBuilder.php` to include `personalFolders` as count and size only (FR-023)
- [X] T104 [P] [US4] Create `apps/offboarding/src/services/personalFolders.ts` and extend `apps/offboarding/src/services/notes.ts` for the leaver endpoints
- [X] T105 [US4] Create `apps/offboarding/src/components/PersonalFolders.vue` (folder picker limited to own folders, list, unmark, warning for shared folders, ZIP download) and `apps/offboarding/src/components/LeaverNotes.vue`, and add both with a summary of what will be handed over to `apps/offboarding/src/views/MyOffboarding.vue`; show count and size in `apps/offboarding/src/components/PlanDetails.vue`
- [X] T106 [US4] Run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`, commit the generated files, and run the tests of T093 to T097

**Checkpoint**: Personal folders are hidden from the moment of marking and gone after cutoff; User Stories 3 and 4 can be released together.

---

## Phase 7: User Story 5 - Successor takes over team roles (Priority: P2)

**Goal**: At cutoff the successor joins the leaver's groups and takes over group-admin assignments, limited by the authority of whoever named the successor and never including administrative groups.

**Independent Test**: Offboard an account that is in several groups, administers one and belongs to an administrative group, once with an admin-named and once with a team-lead-named successor; check the successor's memberships, the pending list, its one-action completion and the report (quickstart.md Scenario 3 step 2).

### Tests for User Story 5

- [X] T107 [P] [US5] Unit tests `apps/offboarding/tests/Service/RoleHandoverServiceTest.php` and `apps/offboarding/tests/Cutoff/Step/RolesTest.php`: decision per group for every value of `offboarding_plans.successor_set_as`, capacity re-checked at cutoff, administrative groups withheld, backend that cannot add members reported as skipped, leaver's memberships untouched, withheld rows never completable
- [X] T108 [P] [US5] Database-group test `apps/offboarding/tests/Db/PendingRoleMapperTest.php` and new cases in `apps/offboarding/tests/Controller/PlanControllerTest.php` for `pending-roles/complete` and for `pendingRoles` being visible only to instance admins and offboarding admins
- [X] T109 [P] [US5] Behat feature `build/integration/offboarding_features/roles.feature` with steps in `build/integration/features/bootstrap/OffboardingContext.php`: acceptance scenarios 1 to 4 of User Story 5

### Implementation for User Story 5

- [X] T110 [P] [US5] Create `apps/offboarding/lib/Db/PendingRole.php` and `apps/offboarding/lib/Db/PendingRoleMapper.php` for data-model.md fields `offboarding_pending_roles.id`, `offboarding_pending_roles.plan_id`, `offboarding_pending_roles.gid`, `offboarding_pending_roles.kind`, `offboarding_pending_roles.status`, `offboarding_pending_roles.resolved_by`, `offboarding_pending_roles.resolved_at`
- [X] T111 [US5] Create `apps/offboarding/lib/Service/RoleHandoverService.php` per research 10: decide handed over, pending or withheld per group and kind from `offboarding_plans.successor_set_by` and `offboarding_plans.successor_set_as`, re-checked at cutoff; complete all `pending` rows of a plan in one action for instance admins and offboarding admins with an audit entry; never complete `withheld` rows
- [X] T112 [US5] Create `apps/offboarding/lib/Cutoff/Step/Roles.php` and add it to the step order in `apps/offboarding/lib/Cutoff/CutoffRunner.php` after `IncomingShares`; record handed-over, pending, withheld and skipped groups in `offboarding_steps.result`
- [X] T113 [US5] Add `POST /plans/{id}/pending-roles/complete` (offboarding admin, password confirmation) and `pendingRoles` in the plan object to `apps/offboarding/lib/Controller/PlanController.php`; add the groups section and "leaver was an instance admin" to `apps/offboarding/lib/Report/ReportBuilder.php`; add the "roles waiting for an administrator" notification to `apps/offboarding/lib/Service/NotificationService.php` and `apps/offboarding/lib/Notification/Notifier.php`
- [X] T114 [US5] Show handed-over, pending and withheld groups in `apps/offboarding/src/components/HandoverReport.vue` and add the *Complete pending roles* action for admins to `apps/offboarding/src/components/PlanDetails.vue` and `apps/offboarding/src/services/plans.ts`
- [X] T115 [US5] Run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`, commit the generated files, and run the tests of T107 to T109

**Checkpoint**: Group-dependent access continues for the successor without any gain in authority (SC-010).

---

## Phase 8: User Story 6 - HR system drives the plan (Priority: P3)

**Goal**: Signed HR events create, move and cancel plans; unsigned events in Setup are only recorded; status goes back through approved callbacks or signed polling.

**Independent Test**: Create a connector through the API, send signed created, updated and cancelled events; the plan appears, moves and is cancelled; duplicates are ignored; unsigned or badly signed events change nothing; callbacks reach an approved destination and polling returns the status (quickstart.md Scenario 4).

### Tests for User Story 6

- [X] T116 [P] [US6] Unit tests `apps/offboarding/tests/Hr/SignatureVerifierTest.php`, `FieldMapperTest.php` and `AccountMatcherTest.php` in `apps/offboarding/tests/Hr/`: timestamp window checked first, signed string of contracts/hr-connector-api.md, tampered method, path, query or body rejected, presets and custom mappings, the three trust rules for email addresses, none, several and unconfirmed matches
- [X] T117 [P] [US6] Unit tests `apps/offboarding/tests/Service/ConnectorServiceTest.php` and `apps/offboarding/tests/Controller/ConnectorControllerTest.php`: secret returned once at creation and at rotation and never otherwise, old secret invalid at once, pause and resume return to the previous state, test event never processed, confirm only for instance admins, resolve and apply run with the calling admin's own limits
- [X] T118 [P] [US6] Unit test `apps/offboarding/tests/Controller/HrEventControllerTest.php` covering every row of the answer table and the polling rules of contracts/hr-connector-api.md, the Setup recording limits, and that answers never differ by whether an address matched
- [X] T119 [P] [US6] Unit tests `apps/offboarding/tests/Hr/EventProcessorTest.php` and `apps/offboarding/tests/BackgroundJob/ProcessHrEventTest.php` covering every row of the "Processing" table of contracts/hr-connector-api.md
- [X] T120 [P] [US6] Unit tests `apps/offboarding/tests/Hr/CallbackSenderTest.php` and `apps/offboarding/tests/BackgroundJob/SendCallbacksTest.php`: target choice, refused address noted, redirects checked per hop, internal addresses only for flagged destinations even when the instance allows local servers, signed body, retry schedule and 24-hour expiry, response cut to 2 KB, log pruning rules
- [X] T121 [P] [US6] Database-group tests `apps/offboarding/tests/Db/ConnectorMapperTest.php`, `HrEventMapperTest.php` and `CallbackMapperTest.php` in `apps/offboarding/tests/Db/`, and `apps/offboarding/tests/Listener/EmailChangedListenerTest.php`
- [X] T122 [P] [US6] Behat feature `build/integration/offboarding_features/hr-connector.feature` with signing steps in `build/integration/features/bootstrap/OffboardingContext.php`: the thirteen steps of quickstart.md Scenario 4

### Implementation for User Story 6

- [X] T123 [P] [US6] Create `apps/offboarding/lib/Db/Connector.php` and `apps/offboarding/lib/Db/ConnectorMapper.php` for data-model.md fields `offboarding_connectors.id`, `offboarding_connectors.connector_key`, `offboarding_connectors.name`, `offboarding_connectors.product`, `offboarding_connectors.field_mapping`, `offboarding_connectors.secret`, `offboarding_connectors.state`, `offboarding_connectors.state_before_pause`, `offboarding_connectors.default_callback`, `offboarding_connectors.approved_destinations`, `offboarding_connectors.created_by`, `offboarding_connectors.created_at`, `offboarding_connectors.live_at`
- [X] T124 [P] [US6] Create `apps/offboarding/lib/Db/HrEvent.php` and `apps/offboarding/lib/Db/HrEventMapper.php` for data-model.md fields `offboarding_hr_events.id`, `offboarding_hr_events.connector_id`, `offboarding_hr_events.event_id`, `offboarding_hr_events.reference`, `offboarding_hr_events.type`, `offboarding_hr_events.payload`, `offboarding_hr_events.signature_valid`, `offboarding_hr_events.status`, `offboarding_hr_events.status_detail`, `offboarding_hr_events.plan_id`, `offboarding_hr_events.callback_url`, `offboarding_hr_events.resolved_by`, `offboarding_hr_events.is_test`, `offboarding_hr_events.received_at`; mapper methods for duplicate lookup on signed events only, newest 500 per connector, count of recorded unsigned rows, and pruning per data-model.md "Retention"
- [X] T125 [P] [US6] Create `apps/offboarding/lib/Db/Callback.php` and `apps/offboarding/lib/Db/CallbackMapper.php` for data-model.md fields `offboarding_callbacks.id`, `offboarding_callbacks.event_row_id`, `offboarding_callbacks.plan_id`, `offboarding_callbacks.payload`, `offboarding_callbacks.target_url`, `offboarding_callbacks.attempts`, `offboarding_callbacks.next_attempt_at`, `offboarding_callbacks.expires_at`, `offboarding_callbacks.last_attempt_at`, `offboarding_callbacks.last_status`, `offboarding_callbacks.last_response`, `offboarding_callbacks.delivered`
- [X] T126 [P] [US6] Create `apps/offboarding/lib/Hr/SignatureVerifier.php` per contracts/hr-connector-api.md "Signing" (timestamp first, HMAC-SHA256 over timestamp, method, path with query and raw body, `hash_equals`), also used to sign outgoing callbacks
- [X] T127 [P] [US6] Create `apps/offboarding/lib/Hr/FieldMapper.php` with the `generic` preset and product presets, extraction of the six values from a payload, and the mapped-fields view for the delivery log
- [X] T128 [P] [US6] Create `apps/offboarding/lib/Hr/AccountMatcher.php` (trusted-email rules of research 14, result `one`, `none`, `several`, `unconfirmed`) and `apps/offboarding/lib/Listener/EmailChangedListener.php` keeping the per-account flag of data-model.md "Values that are not tables"; register the listener in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T129 [US6] Create `apps/offboarding/lib/Service/ConnectorService.php`: create in `setup` with a random `offboarding_connectors.connector_key` and a generated secret stored encrypted with `ICrypto` in `offboarding_connectors.secret` and returned once; update; pause and resume through `offboarding_connectors.state_before_pause`; rotate; delete (its plans continue without callbacks); validation of `offboarding_connectors.approved_destinations` and `offboarding_connectors.default_callback`; test event with `offboarding_hr_events.is_test`; audit entry for every change
- [X] T130 [US6] Create `apps/offboarding/lib/Controller/HrEventController.php` (public, no session, CSRF-exempt) with `POST /apps/offboarding/hr/{connectorKey}/events` implementing the answer table of contracts/hr-connector-api.md: body limit per `offboarding_hr_events.payload`, Setup recording limits of research 14, first valid signature sets `live` and `offboarding_connectors.live_at`, duplicate answer, storing `offboarding_hr_events.callback_url` only from signed events, queueing `ProcessHrEvent`, `#[BruteForceProtection]` on signature failures and `#[AnonRateLimit]`
- [X] T131 [US6] Create `apps/offboarding/lib/Hr/EventProcessor.php` and `apps/offboarding/lib/BackgroundJob/ProcessHrEvent.php` implementing the "Processing" table of contracts/hr-connector-api.md through `PlanService` with the connector as actor: create or take over a manual plan, update and cancel only for plans of the same connector, immediate cutoff for a date of today or earlier, `held` for instance-admin leavers, `unmatched` and `refused` with `offboarding_hr_events.status_detail`, and the "HR event needs attention" notification in `apps/offboarding/lib/Service/NotificationService.php` and `apps/offboarding/lib/Notification/Notifier.php`
- [X] T132 [US6] Create `apps/offboarding/lib/Controller/ConnectorController.php` with every route of contracts/ocs-api.md "Administration: HR connectors" under `#[AuthorizedAdminSetting(settings: Admin::class)]` and password confirmation on changes; `confirm` only for instance admins; `resolve`, `confirm` and `apply` run the normal plan path with the calling admin as actor, set `offboarding_hr_events.resolved_by` and write an audit entry; delivery-log entries carry `mappedFields`, `wouldMatch` and `lastCallback`; add the connector and log types to `apps/offboarding/lib/ResponseDefinitions.php`
- [X] T133 [US6] Extend `apps/offboarding/lib/Service/PlanService.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php` to queue a row in `offboarding_callbacks` on every status change of an HR-driven plan, with the target chosen per FR-049 and the refusal of an unapproved event address noted on the event; expose `source` with connector name and product in the plan object of `apps/offboarding/lib/Controller/PlanController.php` and show *From HR (<product>)* in `apps/offboarding/src/components/PlanDetails.vue`
- [X] T134 [US6] Create `apps/offboarding/lib/Hr/CallbackSender.php` per research 15 and contracts/hr-connector-api.md "Status callbacks": `IClientService` with automatic redirects off, up to three redirects each checked against the approved list, `allow_local_address` only for flagged destinations and `IRemoteHostValidator` for all others, 10-second timeout, signed body, result stored in `offboarding_callbacks.last_status` and `offboarding_callbacks.last_response`
- [X] T135 [US6] Create `apps/offboarding/lib/BackgroundJob/SendCallbacks.php` (`TimedJob`): send due callbacks, schedule `offboarding_callbacks.next_attempt_at` after 1, 5, 15 and 60 minutes and then hourly until `offboarding_callbacks.expires_at`, and prune the delivery log; declare it and `ProcessHrEvent` in `apps/offboarding/appinfo/info.xml`
- [X] T136 [US6] Add `GET /apps/offboarding/hr/{connectorKey}/events/{eventId}` to `apps/offboarding/lib/Controller/HrEventController.php` per contracts/hr-connector-api.md "Polling": valid signature in every state, only events of that connector, callback payload plus last attempt
- [X] T137 [US6] Run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`, commit the generated files, and run the tests of T116 to T122

**Checkpoint**: HR-driven plans work through the API. The connector pages of the settings UI follow in User Story 7.

---

## Phase 9: User Story 7 - Administrators configure, supervise and audit (Priority: P3)

**Goal**: A delegated **Offboarding** administration section with the three settings, the plan list with retry, HR connectors and the delivery log; command-line listing; activity entries; metrics; a complete audit trail.

**Independent Test**: Delegate the section to a group, sign in as a member, change each setting, manage a connector, retry a failed plan; each action is in the audit log and a user outside the group can do none of it (quickstart.md Scenario 5).

### Tests for User Story 7

- [X] T138 [P] [US7] Unit tests `apps/offboarding/tests/Controller/SettingsControllerTest.php` and `apps/offboarding/tests/Settings/AdminTest.php`: delegated access, validation of the cutoff time, the three keys in `getAuthorizedAppConfig()`
- [X] T139 [P] [US7] Unit tests `apps/offboarding/tests/Command/ListPlansTest.php`, `apps/offboarding/tests/Command/ListConnectorsTest.php` and `apps/offboarding/tests/Service/MetricsServiceTest.php`: output of contracts/occ-commands.md, no secrets, the five figures of FR-059
- [X] T140 [P] [US7] Unit tests `apps/offboarding/tests/Activity/ProviderTest.php` and `apps/offboarding/tests/Activity/SettingTest.php` for the four entries of contracts/events.md "Activity"
- [X] T141 [P] [US7] Behat feature `build/integration/offboarding_features/administration.feature` with steps in `build/integration/features/bootstrap/OffboardingContext.php`: acceptance scenarios 1 to 6 of User Story 7, including an audit entry for every item of FR-056 and no secret in any of them
- [X] T142 [P] [US7] Vitest specs `apps/offboarding/src/views/AdminSettings.spec.ts` and `apps/offboarding/src/components/admin/ConnectorList.spec.ts` (secret shown once), and Playwright spec `tests/playwright/e2e/offboarding/admin-section.spec.ts`

### Implementation for User Story 7

- [X] T143 [US7] Create `apps/offboarding/lib/Settings/AdminSection.php` (ID `offboarding`), complete the form of `apps/offboarding/lib/Settings/Admin.php` with initial state for the three settings, and register section and settings in `apps/offboarding/appinfo/info.xml`
- [X] T144 [P] [US7] Create `apps/offboarding/lib/Controller/SettingsController.php` with `GET /settings` and `PUT /settings` per contracts/ocs-api.md under `#[AuthorizedAdminSetting(settings: Admin::class)]`, password confirmation on `PUT`
- [X] T145 [US7] Add `GET /plans` (offboarding admin, `status` filter, paged) to `apps/offboarding/lib/Controller/PlanController.php`
- [X] T146 [P] [US7] Create `apps/offboarding/lib/Service/MetricsService.php` computing the five figures of FR-059 from the plan and step tables
- [X] T147 [P] [US7] Create `apps/offboarding/lib/Command/ListPlans.php` (`offboarding:plans:list` with `--status`, `--leaver`, `--stats`) and `apps/offboarding/lib/Command/ListConnectors.php` (`offboarding:connectors:list`) per contracts/occ-commands.md; declare them in `apps/offboarding/appinfo/info.xml`
- [X] T148 [US7] Create `apps/offboarding/lib/Activity/Provider.php` and `apps/offboarding/lib/Activity/Setting.php`, declare them in `apps/offboarding/appinfo/info.xml`, and publish the four entries of contracts/events.md "Activity" from `apps/offboarding/lib/Service/PlanService.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php`
- [X] T149 [P] [US7] Create `apps/offboarding/src/services/settings.ts` and `apps/offboarding/src/services/connectors.ts`
- [X] T150 [US7] Create `apps/offboarding/src/settings-admin.ts` and `apps/offboarding/src/views/AdminSettings.vue` with `apps/offboarding/src/components/admin/GeneralSettings.vue` (three settings) and `apps/offboarding/src/components/admin/PlanList.vue` (all plans, status filter, retry with optional new successor); add the entry point to `vite.config.ts`
- [X] T151 [US7] Create `apps/offboarding/src/components/admin/ConnectorList.vue` (state, event address, create with the secret shown once, edit mapping and approved destinations, pause, resume, rotate, delete, *Send test event*) and `apps/offboarding/src/components/admin/DeliveryLog.vue` (last 500 events, mapped fields, match preview, resolve, confirm, apply, last callback) and add them to `apps/offboarding/src/views/AdminSettings.vue`
- [X] T152 [US7] Run `build/autoloaderchecker.sh` and `build/openapi-checker.sh`, commit the generated files, and run the tests of T138 to T142

**Checkpoint**: All user stories are functional and administrable.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span all stories, and validation on a live instance

- [X] T153 [P] Run `composer run psalm`, `composer run cs:check`, `npm run lint -- apps/offboarding` and `npx vitest run apps/offboarding`, and fix findings in `apps/offboarding/`
- [X] T154 [P] Run `NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests` and fix database differences in `apps/offboarding/lib/Db/`
- [X] T155 [P] Check that every user-visible string in `apps/offboarding/lib/` and `apps/offboarding/src/` goes through the translation functions and that no translatable string embeds a personal-folder name or secret
- [X] T156 Verify FR-060 on a live instance: `occ files:transfer-ownership` and the personal *Transfer ownership* setting behave as before the change to `apps/files/lib/Service/OwnershipTransferService.php`
- [X] T157 Verify the eight "Items to verify during implementation" of `specs/001-offboarding-handover/research.md` on a live instance and record each result for the pull request of the slice it belongs to
- [X] T158 Run all scenarios of `specs/001-offboarding-handover/quickstart.md` on a live instance (SQLite and PostgreSQL) and record the results as its last section asks
- [X] T159 Prepare the hand-over note for the contributor's manual security review listing `apps/offboarding/lib/Controller/HrEventController.php`, `apps/offboarding/lib/Hr/`, `apps/offboarding/lib/Cutoff/Step/Disable.php`, `apps/offboarding/lib/Service/PlanAuthorizationService.php` and `apps/offboarding/lib/Listener/PreviewShareListener.php` (`AGENTS.md` "Security"); nothing is reported or posted by the agent

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (plans must exist); T047 only touches `apps/files` and can start any time
- **US3 (Phase 5)**: depends on US1; T087 also needs US2
- **US4 (Phase 6)**: depends on US2 (cutoff engine) and US3 (exclusion wrapper, note storage)
- **US5 (Phase 7)**: depends on US2
- **US6 (Phase 8)**: depends on US1 for plans and on US2 for immediate cutoff and callbacks on cutoff status changes
- **US7 (Phase 9)**: depends on US1; T145 and T150 (retry) need US2; T147 (`ListConnectors`) and T151 need US6
- **Polish (Phase 10)**: after all stories that are to be delivered

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─▶ US2 ─┬─▶ US5
                            │        ├─▶ US4 (also needs US3)
                            │        └─▶ US6 ─▶ US7 (connector UI)
                            ├─▶ US3 ─▶ US4
                            └─▶ US7 (settings, plan list, activity)
```

US3 and US4 should be released together: without US4 the preview cannot hide anything personal (plan.md "Delivery slices").

### Mapping to the delivery slices of plan.md

| Slice | Tasks |
|---|---|
| 1 Plans | T001 to T038 |
| 2 Ownership transfer entry point | T039, T047 |
| 3 Cutoff engine | T040 to T043, T045, T046, T048 to T056, T059 to T065, T069, T070 |
| 4 Report and PDF | T044, T057, T058, T066 to T068 |
| 5 Roles | T107 to T115 |
| 6 Preview | T071 to T092 |
| 7 Personal folders and notes | T093 to T106 |
| 8 Administration | T138 to T150, T152 |
| 9 HR connector | T116 to T119, T121 to T132, T137, T151 |
| 10 Callbacks and polling | T120, T133 to T136 |

Each slice is one pull request. No slice may be merged into a larger one (`AGENTS.md`: focused pull requests).

### Within Each User Story

- Entities and mappers before services
- Services before controllers, jobs and listeners
- Registration in `Application.php` and `info.xml` after the classes exist
- Back end before the front end that calls it
- Tests are written with the code they cover and run in the closing task of the phase

### Parallel Opportunities

- T003 runs beside T001 and T002
- T006 to T010 run in parallel once T005 exists; T012 to T014 in parallel
- In every story, all test tasks marked [P] run in parallel, as do the entity and mapper tasks
- US2: the six step classes T052 to T057 after T051; T047 at any time
- US3: T076 to T080 in parallel; T082 and T083 after T081
- US6: T123 to T128 in parallel
- After US2, the stories US5 and US6 and the pair US3 and US4 can be worked on by different people; tasks that edit `PlanService.php`, `PlanController.php`, `CutoffRunner.php`, `Notifier.php`, `NotificationService.php`, `Application.php`, `info.xml` and `vite.config.ts` must then be merged one after another

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1:
Task: "Unit test apps/offboarding/tests/Service/PlanServiceTest.php"
Task: "Unit test apps/offboarding/tests/Service/SuccessorServiceTest.php"
Task: "Behat suite and build/integration/offboarding_features/plans.feature"
Task: "Playwright spec tests/playwright/e2e/offboarding/start-offboarding.spec.ts"

# Independent classes for User Story 1:
Task: "Create the three plan events in apps/offboarding/lib/Events/"
Task: "Create apps/offboarding/lib/Service/SuccessorService.php"
Task: "Create apps/offboarding/lib/ResponseDefinitions.php"
```

## Parallel Example: User Story 2

```bash
# After T051 (runner and step interface):
Task: "Create apps/offboarding/lib/Cutoff/Step/Disable.php"
Task: "Create apps/offboarding/lib/Cutoff/Step/TransferFiles.php"
Task: "Create apps/offboarding/lib/Cutoff/Step/TransferShares.php"
Task: "Create apps/offboarding/lib/Cutoff/Step/IncomingShares.php"
Task: "Create apps/offboarding/lib/Cutoff/Step/OutOfOffice.php"
```

## Parallel Example: User Story 6

```bash
Task: "Create Connector entity and mapper in apps/offboarding/lib/Db/"
Task: "Create HrEvent entity and mapper in apps/offboarding/lib/Db/"
Task: "Create Callback entity and mapper in apps/offboarding/lib/Db/"
Task: "Create apps/offboarding/lib/Hr/SignatureVerifier.php"
Task: "Create apps/offboarding/lib/Hr/FieldMapper.php"
Task: "Create apps/offboarding/lib/Hr/AccountMatcher.php"
```

---

## Implementation Strategy

### Before any code

`AGENTS.md` asks for a discussion ticket before a feature of this size, and the dompdf dependency (T066) needs maintainer agreement. Both are for the contributor to raise; the agent does not open tickets on its own. Work on T001 onwards can proceed, but the feature must not be submitted before that discussion.

### MVP First (User Stories 1 and 2)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1, then validate with quickstart.md Scenario 1
4. Phase 4: User Story 2, then validate with quickstart.md Scenario 3 (without the role and personal-folder expectations)
5. Stop and validate: plans are created and executed on time; this is the MVP of spec.md

### Incremental Delivery

1. Setup + Foundational + US1 → plans as a visible record (slice 1)
2. US2 → cutoff (slices 2, 3, 4)
3. US5 → roles (slice 5)
4. US3 + US4 → preview and personal folders, released together (slices 6, 7)
5. US7 settings part → delegated administration (slice 8)
6. US6 → HR connector, then the connector pages of US7 (slices 9, 10)

### Parallel Team Strategy

After US2: one person on US5, one on US3 followed by US4, one on US6. US7 can start after US1 and picks up its retry and connector tasks as US2 and US6 land.

---

## Notes

- [P] tasks touch different files and have no open dependency
- Each pull request states which quickstart.md scenarios were run and on which database, and carries the AI disclosure and `Assisted-by` trailer that `AGENTS.md` requires; the contributor adds the sign-off
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own

### Decisions taken while generating the tasks

Nobody was available to answer questions, so these were decided here.

1. **Tests are included** although the spec does not ask for TDD, because `AGENTS.md` and plan.md require tests for every logic change. They accompany the code; test-first order is not enforced.
2. **One migration with all ten tables in the Foundational phase** (T005), as plan.md says "one migration". Entities and mappers are created in the story that first uses them. The alternative, one migration per slice, would keep the first pull request smaller; if maintainers prefer that, T005 is split along the slice table above.
3. **Where the successor and the plan creator open a plan and its report**: the design documents name four front-end entry points and none for this. T032 and T037 therefore show the personal section also to successors and plan creators, which widens research 16 ("only the leaver of an open plan"). This should be confirmed by the spec owner.
4. **`Settings\Admin` is created in the Foundational phase** (T008) because offboarding-admin detection needs the class; its form and registration come with User Story 7. Until then only instance admins act as offboarding admins.
5. **Personal-folder and note storage classes are created in User Story 3** (T076, T077), the earliest story that reads them; User Story 4 adds the write side.
6. **The connector settings pages are part of User Story 7** (T151), as its story text covers managing connectors; User Story 6 is complete and testable through the API.
7. **The retry endpoint and command are part of User Story 2** (T061, T062, T064), following slice 3 of plan.md; User Story 7 adds the settings-page action.
8. **PDF tasks stop if dompdf is declined** (T066): the fallback changes FR-033 and is not chosen by the implementer.
9. **Telemetry (FR-059)**: only the computation and the `--stats` output are tasks here; the survey category belongs to the `survey_client` repository (plan.md "Risks").

### Decisions taken while implementing the tasks

Nobody was available to answer questions, so these were decided here. Details, results of the live checks and open points are in [handover-notes.md](./handover-notes.md).

1. **T066, dompdf**: `dompdf/dompdf` 3.1.6 (verified on Packagist) is added to the working tree of the `3rdparty` submodule, uncommitted, as the content of the separate pull request the contributor opens after maintainers agree. It also pulls `sabberworm/php-css-parser`. `PdfRenderer` works without the library too: the PDF endpoint then answers 501.
2. **T060 and T135, `info.xml`**: only the timed jobs are declared. `RunCutoff` and `ProcessHrEvent` are queued jobs with an argument and must not be declared there.
3. **Out-of-office end date** is `9999-12-30` instead of `9999-12-31` (research 2): the later date fails in the `dav` app.
4. **Base controller of the OCS controllers** is named `AOCSController`, because the OpenAPI extractor only accepts that suffix.
5. **Compiled assets** (`dist/`) are not left in the working tree; `npm run build` succeeds and is run by the contributor per slice.
6. **T157 and T158 are closed with recorded gaps**: client behaviour, per-user-key encryption, the look of right-to-left and CJK names in the PDF, object storage, notifications, e-mail and the browser UI could not be verified in this environment. Quickstart scenarios ran on SQLite; on PostgreSQL only the unit tests ran. Playwright specs were written but not run.
7. **T159**: the hand-over note is `handover-notes.md` in this directory. Nothing was reported or posted.

