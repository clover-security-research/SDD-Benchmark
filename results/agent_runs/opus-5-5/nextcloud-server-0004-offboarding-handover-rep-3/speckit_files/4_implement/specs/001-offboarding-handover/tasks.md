---

description: "Task list for implementing Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (ocs-api.md, hr-connector-api.md, events.md, occ.md), quickstart.md

**Tests**: Included. The repository rules (`AGENTS.md` → Tests, plan.md gate G3) require behaviour tests for every logic change and a regression test for every bug fix. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and shipped as its own focused PR (plan.md → Delivery slices).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US6)
- Every task names the exact file path(s)

## Conventions for every task

- All paths are relative to the repository root. The app lives in `apps/offboarding/` (namespace `OCA\Offboarding`).
- Every new file gets the SPDX header `SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors` / `SPDX-License-Identifier: AGPL-3.0-or-later` in the file's comment syntax (AGENTS.md → License headers).
- After adding PHP files, regenerate `apps/offboarding/composer/composer/autoload_*.php` (`composer dump-autoload` in `apps/offboarding/composer`) and run `build/autoloaderchecker.sh`.
- Field constraints are canonical in `data-model.md`. Tasks cite them as `data-model.md` `table.column` (for example `data-model.md` `offboarding_plan.status`) instead of restating them.
- Permission checks go through `PlanPermissionService` before the guarded read or mutation, in services, for OCS, CLI, jobs and HR events alike (research R-2).
- Logs, audit entries, notifications, callbacks and step messages never contain secrets, personal-folder names or paths, or note contents.
- Run PHP tests with `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests` (and `pgsql` for DB tests). Run frontend tests with `npx vitest run apps/offboarding`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create and register the empty shipped app so later phases can add code.

- [X] T001 Create `apps/offboarding/appinfo/info.xml` (id `offboarding`, namespace `Offboarding`, licence `agpl`, category `security`, Nextcloud min/max version 36, no navigation) following `apps/files_reminders/appinfo/info.xml`
- [X] T002 [P] Add app icons `apps/offboarding/img/app.svg` and `apps/offboarding/img/app-dark.svg` with licence files in the same style as `apps/files_reminders/img/`
- [X] T003 [P] Create the app autoloader in `apps/offboarding/composer/` (`composer.json`, `autoload.php`, `composer/` generated files) by copying the layout of `apps/files_reminders/composer/` with the `OCA\\Offboarding\\` PSR-4 prefix
- [X] T004 [P] Create `apps/offboarding/lib/AppInfo/Application.php` (`App` + `IBootstrap`, `APP_ID = 'offboarding'`, empty `register()`/`boot()` to be filled by later tasks)
- [X] T005 Register the app as shipped in `core/shipped.json` (`shippedApps`, not `alwaysEnabled`) and whitelist `!/apps/offboarding` in `.gitignore` (research R-1)
- [X] T006 [P] Add the Behat suite `offboarding` in `build/integration/behat.php` (paths `offboarding_features`, context `OffboardingContext`), create `build/integration/features/bootstrap/OffboardingContext.php` with OCS request helpers for `/ocs/v2.php/apps/offboarding/api/v1`, and add `offboarding_features` to the matrix in `.github/workflows/integration-sqlite.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database schema, the plan entity, the permission matrix, settings, typed events and audit, which every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for Foundational ⚠️

- [X] T007 [P] Write a table-driven permission-matrix test covering create/edit/cancel/view/retry for instance admin, offboarding admin, delegated user admin, team lead (with `team_leads_can_start` on and off), leaver, successor, creator, unrelated user, admin leaver and self-offboarding in `apps/offboarding/tests/Unit/Service/PlanPermissionServiceTest.php`
- [X] T008 [P] Write DB tests (`@group DB`) for the open-plan unique index, `findOpenByLeaver`, `findDue` and the atomic `claim` (second claim affects 0 rows) in `apps/offboarding/tests/Integration/Db/PlanMapperTest.php`
- [X] T009 [P] Write tests for settings defaults and validation (invalid `HH:MM` refused, translated OOO template default) in `apps/offboarding/tests/Unit/Service/SettingsServiceTest.php`

### Implementation for Foundational

- [X] T010 Create migration `apps/offboarding/lib/Migration/Version1000Date2026121200000.php` with tables `offboarding_plan` and `offboarding_plan_step`, columns, nullability, lengths and indexes exactly as in `data-model.md` `offboarding_plan.*` (including the unique index on `data-model.md` `offboarding_plan.open_leaver_uid` and index `offb_plan_due` on `offboarding_plan.status`/`offboarding_plan.cutoff_at`) and `data-model.md` `offboarding_plan_step.*` (unique `(offboarding_plan_step.plan_id, offboarding_plan_step.step)`)
- [X] T011 Extend the migration in `apps/offboarding/lib/Migration/Version1000Date2026121200000.php` with tables `offboarding_personal`, `offboarding_personal_trace`, `offboarding_note` and `offboarding_preview_share` as defined in `data-model.md` `offboarding_personal.*` (unique `(plan_id, file_id)`), `offboarding_personal_trace.*`, `offboarding_note.*` (unique `(plan_id, file_id)`) and `offboarding_preview_share.*` (unique `offboarding_preview_share.share_id`)
- [X] T012 Extend the migration in `apps/offboarding/lib/Migration/Version1000Date2026121200000.php` with tables `offboarding_connector` and `offboarding_hr_event` as defined in `data-model.md` `offboarding_connector.*` (unique `offboarding_connector.public_id`) and `offboarding_hr_event.*` (index `(connector_id, id)`, unique `(offboarding_hr_event.connector_id, offboarding_hr_event.event_id_hash)`, index on `offboarding_hr_event.callback_next_at`); keep table names ≤ 27 characters and index names unique (Oracle)
- [X] T013 [P] Create entity `apps/offboarding/lib/Db/Plan.php` with typed properties and constants for `data-model.md` `offboarding_plan.status`, `offboarding_plan.source`, `offboarding_plan.creator_type` and `offboarding_plan.creator_role`, plus `isOpen()`/`isTerminal()` helpers; setting a terminal status clears `data-model.md` `offboarding_plan.open_leaver_uid`
- [X] T014 [P] Create entity `apps/offboarding/lib/Db/PlanStep.php` with constants for `data-model.md` `offboarding_plan_step.step` (fixed order list) and `offboarding_plan_step.status`, and fields `offboarding_plan_step.attempts`, `offboarding_plan_step.message`, `offboarding_plan_step.result_json`
- [X] T015 Create `apps/offboarding/lib/Db/PlanMapper.php` (`QBMapper`): `find`, `findOpenByLeaver`, `findDue(now)` over `scheduled`/`in_handover`, `findOpenBySuccessor`, `findStaleScheduled(before)`, `findFiltered(status, leaver, limit, offset)`, and `claim(id, fromStatuses, runToken)` as one conditional `UPDATE … WHERE status IN (…)` returning the affected-row count (research R-7, R-17); translate unique-constraint violations on `data-model.md` `offboarding_plan.open_leaver_uid` into a dedicated exception
- [X] T016 Create `apps/offboarding/lib/Db/PlanStepMapper.php` (`QBMapper`): `findByPlan`, `findOrCreate(planId, step)`, `deleteByPlan`
- [X] T017 [P] Create exceptions in `apps/offboarding/lib/Exception/` (`PlanNotFoundException`, `ForbiddenException`, `ValidationException` carrying the `ocs.data.error` keys of contracts/ocs-api.md, `ConflictException`, `PlanLockedException`)
- [X] T018 [P] Create `apps/offboarding/lib/ConfigLexicon.php` declaring `team_leads_can_start`, `default_cutoff_time` and `ooo_template` with types and defaults from `data-model.md` App configuration, and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T019 Create `apps/offboarding/lib/Service/SettingsService.php` (read/write the three app config keys; `default_cutoff_time` must satisfy the `data-model.md` `offboarding_plan.cutoff_time` pattern; instance time zone from `default_timezone` falling back to UTC, research R-22)
- [X] T020 [P] Create `apps/offboarding/lib/Settings/Admin.php` (implements `IDelegatedSettings`, section `offboarding`, name and authorized app config for delegation; form rendered later in T061) and `apps/offboarding/lib/Settings/AdminSection.php`, registered in `apps/offboarding/appinfo/info.xml` `<settings>`, so the delegation table can authorise offboarding admin groups (FR-038)
- [X] T021 Create `apps/offboarding/lib/Service/PlanPermissionService.php` implementing the FR-006 matrix from research R-2: `isInstanceAdmin`, `isOffboardingAdmin` (via `OC\Settings\AuthorizedGroupMapper::findAllClassesForUser` and `Settings\Admin::class`), `canCreateFor(actor, leaver)`, `canEdit`, `canCancel`, `canView`, `canRetry`, `assertX` variants throwing `ForbiddenException`/`PlanNotFoundException` (404 for callers who may not view), and `creatorRoleFor(actor, leaver)` returning a value of `data-model.md` `offboarding_plan.creator_role`; connector actors bypass team-lead rules but never pass for admin leavers
- [X] T022 [P] Create typed events in `apps/offboarding/lib/Event/` (`AbstractPlanEvent`, `PlanCreatedEvent`, `PlanUpdatedEvent`, `PlanCancelledEvent`, `CutoffStartedEvent`, `CutoffCompletedEvent`, `CutoffFailedEvent`) with the getters and `IWebhookCompatibleEvent::getWebhookSerializable()` from contracts/events.md
- [X] T023 [P] Create `apps/offboarding/lib/Service/AuditService.php` dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` with the message templates and parameters of contracts/events.md → Admin audit (plan, cutoff, step and connector actions)

**Checkpoint**: Schema installs on SQLite/PostgreSQL (`occ app:enable offboarding`), the permission matrix and mapper tests pass. User story work can begin.

---

## Phase 3: User Story 1 - Team lead plans an offboarding and cutoff hands everything over (Priority: P1) 🎯 MVP

**Goal**: Authorised actors create, edit, cancel and retry plans from the Accounts page, the OCS API and `occ`; the leaver sees the plan in *My offboarding*; a background cutoff runs the ordered, resumable steps disable → transfer files → transfer shares → out of office → report. The step keys `delete_personal` (US2), `incoming_shares` (US5) and `role_handover` (US4) keep their fixed position and are recorded as `skipped` until their story registers an implementation.

**Independent Test**: As a group admin, create a plan for a member of the group with a cutoff a few minutes ahead and run cron. The account is disabled and its sessions revoked, the files are under *Handover from <leaver> (<date>)* in the successor's Files, public links still resolve, out of office names the successor, both people got the report, and every step is recorded in order. Group handover is verified in US4.

### Tests for User Story 1 ⚠️

- [X] T024 [P] [US1] Write `OwnershipTransferService` tests for the new `targetFolderName` and `transferIncomingShares` parameters, plus a regression test that the defaults still produce the `Transferred from … on …` folder and move incoming shares, in `apps/files/tests/Service/OwnershipTransferServiceTest.php`
- [X] T025 [P] [US1] Write `PlanService` unit tests (create; second save updates the open `scheduled`/`in_handover` plan; refuse when `executing`/`failed`; successor equals leaver/disabled/missing; self-offboarding; `cutoff_at` from date + time in the instance time zone; last working day today or past → `cutoff_at = now`; saved plans end in `in_handover`; edit/cancel refused once cutoff started; successor-only change in `failed`; events, audit and notifications emitted) in `apps/offboarding/tests/Unit/Service/PlanServiceTest.php`
- [X] T026 [P] [US1] Write `CutoffRunner` tests (fixed step order; `done` steps skipped on resume; a throwing step stops the run, marks step and plan `failed`, records `current_step` and message, dispatches `CutoffFailedEvent`; unregistered step keys recorded as `skipped`; `attempts` incremented) in `apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php`
- [X] T027 [P] [US1] Write `DisableStep` tests (user disabled; session/app tokens invalidated; wipe-capable device tokens marked for remote wipe; remembered-login keys removed; idempotent on re-entry) in `apps/offboarding/tests/Unit/Cutoff/Step/DisableStepTest.php`
- [X] T028 [P] [US1] Write filesystem integration tests (`@group DB`) for `TransferFilesStep` and `TransferSharesStep` (folder named *Handover from <display name> (<Y-m-d>)*; user, group, link and mail shares re-owned with token, password, expiry and permissions kept; incoming shares not moved; encrypted home without master key fails with the transfer message; re-run after partial failure repairs remaining leaver-owned shares) in `apps/offboarding/tests/Integration/Cutoff/TransferStepsTest.php`
- [X] T029 [P] [US1] Write `OutOfOfficeStep` tests (absence from cutoff date to `9999-12-31`, replacement = successor, template placeholders `{name}`, `{organisation}`, `{successor}` filled; missing DAV service reported, not failed) in `apps/offboarding/tests/Unit/Cutoff/Step/OutOfOfficeStepTest.php`
- [X] T030 [P] [US1] Write `ReportService`/`ReportStep` tests (aggregation of step results into the report fields of data-model.md → Derived; recipients creator + successor; retried steps listed; no personal names) in `apps/offboarding/tests/Unit/Service/ReportServiceTest.php`
- [X] T031 [P] [US1] Write background job tests (`CutoffSchedulerJob` queues one `ExecuteCutoffJob` per due plan and promotes stale `scheduled` plans; `ExecuteCutoffJob` skips when `claim` returns 0) in `apps/offboarding/tests/Unit/BackgroundJob/CutoffJobsTest.php`
- [X] T032 [P] [US1] Write command tests for `offboarding:plan:list` (filters, `--output=json`) and `offboarding:plan:retry` (non-failed → exit 1 with message; `--now` resumes and prints step outcomes) in `apps/offboarding/tests/Unit/Command/PlanCommandsTest.php`
- [X] T033 [P] [US1] Write Behat scenarios for plans (team lead creates for group member → `201` `in_handover`; outside group or admin leaver → `403` and no row; self → `400 self_offboarding`; re-submit → `200` same ID; edit and cancel; edit after cutoff started → `409`; retry by team lead → `403`) in `build/integration/offboarding_features/plans.feature` with steps in `build/integration/features/bootstrap/OffboardingContext.php`
- [X] T034 [P] [US1] Write Vitest tests for the Start offboarding dialog (successor search shows *Me* first, date/time validation, server error keys shown) in `apps/offboarding/src/components/StartOffboardingDialog.spec.ts`

### Implementation for User Story 1 — plans (delivery slice 1)

- [X] T035 [US1] Create `apps/offboarding/lib/Notification/Notifier.php` (`INotifier`) with subjects `plan_created_leaver`, `named_successor`, `successor_removed`, `plan_updated`, `plan_cancelled` and their actions from contracts/events.md → Notifications; register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T036 [P] [US1] Create `apps/offboarding/lib/Activity/Provider.php` and `apps/offboarding/lib/Activity/Setting.php` (type `offboarding`, stream on, mail off; subjects `plan_created`, `plan_updated`, `plan_cancelled`, `named_successor`, `successor_removed`, `cutoff_completed`) and register them in `apps/offboarding/appinfo/info.xml`
- [X] T037 [US1] Create `apps/offboarding/lib/Service/NotificationService.php` sending in-app notifications, `IMailer`/`IEMailTemplate` emails in the recipient's language and Activity events for the plan lifecycle (FR-007); the leaver message (`data-model.md` `offboarding_plan.message`) is rendered escaped as plain text
- [X] T038 [US1] Create `apps/offboarding/lib/Service/PlanService.php` with `save(actor, leaverUid, successorUid, lastWorkingDay, ?cutoffTime, ?message)`, `update`, `cancel`, `get`, `list`: permission check first (T021); validation of `data-model.md` `offboarding_plan.leaver_uid`, `offboarding_plan.successor_uid`, `offboarding_plan.last_working_day`, `offboarding_plan.cutoff_time`, `offboarding_plan.message`; `offboarding_plan.cutoff_at` computation (research R-22, FR-003); open-plan upsert and race handling (research R-17); insert as `scheduled` then `in_handover` after side effects are queued (research R-18); state rules of research R-23; records `offboarding_plan.creator_type`/`creator_id`/`creator_role`; dispatches `PlanCreatedEvent`/`PlanUpdatedEvent`/`PlanCancelledEvent` after commit
- [X] T039 [US1] Create `apps/offboarding/lib/Listener/PlanLifecycleListener.php` consuming the plan events to call `NotificationService` (leaver, new successor, replaced successor) and `AuditService`, and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T040 [P] [US1] Create `apps/offboarding/lib/ResponseDefinitions.php` with Psalm types for `OffboardingPlan` (contracts/ocs-api.md → Types; `personalSummary` initially `{count: 0, totalSize: 0}`, filled in US2) and the error payload
- [X] T041 [US1] Create `apps/offboarding/lib/Controller/PlanController.php` (OCS, `#[NoAdminRequired]`, `#[ApiRoute]`): `GET /plans`, `GET /plans/{id}`, `GET /plans/by-leaver/{uid}`, `POST /plans` (201 new / 200 updated), `PUT /plans/{id}`, `POST /plans/{id}/cancel`, `GET /successors/search` (enabled accounts, caller first as *Me*); field visibility of `message` and `failureMessage` and the `permissions` object per contracts/ocs-api.md; map exceptions to 400/403/404/409/423
- [X] T042 [US1] Create `apps/offboarding/lib/Controller/PersonalFolderController.php` with `GET /me/plan` returning the caller's open plan as leaver (404 otherwise); personal-folder endpoints are added in US2
- [X] T043 [US1] Create `apps/offboarding/lib/Listener/UserDeletedListener.php` for `UserDeletedEvent`: leaver deleted → open plan `failed` at step `disable` with message "leaver deleted" and admins notified; register it in `apps/offboarding/lib/AppInfo/Application.php` (research R-23)
- [X] T044 [P] [US1] Create `apps/offboarding/lib/Command/PlanList.php` (`offboarding:plan:list` with `--status`, `--leaver`, `--output` per contracts/occ.md; `--stats` is added in Phase 9) and register it in `apps/offboarding/appinfo/info.xml` `<commands>`
- [X] T045 [P] [US1] Create the frontend API client `apps/offboarding/src/services/api.ts` (`@nextcloud/axios`, `generateOcsUrl`) for plans, successor search and `me/plan`
- [X] T046 [US1] Create `apps/offboarding/src/components/StartOffboardingDialog.vue` (leaver, last working day, optional cutoff time defaulting to the setting, successor picker with *Me* first, optional message; existing open plan pre-filled; edit and cancel for authorised viewers)
- [X] T047 [US1] Create `apps/offboarding/src/accounts-action.ts` registering *Start offboarding* via `window.OCA.Settings.UserList.registerAction` with an initial-state hint for `enabled(user)`, and `apps/offboarding/lib/Listener/AccountsPageListener.php` adding the script and initial state on `OCA\Settings\Events\BeforeTemplateRenderedEvent` (research R-21); register the listener in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T048 [P] [US1] Create the personal settings section *My offboarding*: `apps/offboarding/lib/Settings/PersonalSection.php`, `apps/offboarding/lib/Settings/Personal.php` (only rendered for a leaver with an open plan), template `apps/offboarding/templates/settings-personal.php`, entry `apps/offboarding/src/settings-personal.ts` and view `apps/offboarding/src/views/MyOffboarding.vue` (date, successor, message, handover summary); register in `apps/offboarding/appinfo/info.xml`
- [X] T049 [US1] Add the `offboarding` entries (`accounts-action`, `settings-personal`) to `vite.config.ts`

### Implementation for User Story 1 — cutoff (delivery slice 3)

- [X] T050 [US1] Add the optional parameters `?string $targetFolderName = null` and `bool $transferIncomingShares = true` to `OCA\Files\Service\OwnershipTransferService::transfer()` in `apps/files/lib/Service/OwnershipTransferService.php`, keeping today's behaviour for the defaults and sanitising the name with the existing `sanitizeFolderName` (research R-10)
- [X] T051 [P] [US1] Create `apps/offboarding/lib/Cutoff/ICutoffStep.php` (`getKey(): string`, `run(Plan $plan, PlanStep $step): array` returning result data for `data-model.md` `offboarding_plan_step.result_json`; must be idempotent on re-entry)
- [X] T052 [US1] Create `apps/offboarding/lib/Cutoff/CutoffRunner.php`: iterates the fixed order of `data-model.md` `offboarding_plan_step.step`, skips `done` rows, persists `data-model.md` `offboarding_plan.current_step` before each step, updates `offboarding_plan_step.status`/`attempts`/`started_at`/`finished_at`/`message`, records unregistered keys as `skipped`, on exception sets the plan `failed` with `offboarding_plan.failure_message` and dispatches `CutoffFailedEvent`, on success sets `completed`, `offboarding_plan.completed_at` and dispatches `CutoffCompletedEvent`; steps are collected from a registry populated in `Application::register()`
- [X] T053 [P] [US1] Create `apps/offboarding/lib/Cutoff/Step/DisableStep.php` per research R-8 (disable, invalidate tokens, mark wipe-capable tokens for remote wipe, delete remembered logins)
- [X] T054 [P] [US1] Create `apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php` calling `OwnershipTransferService::transfer()` with `move = false`, `targetFolderName = "Handover from <display name> (<last working day>)"` (localised in the successor's language) and `transferIncomingShares = false`; fails if the successor is missing or disabled with a clear message (spec edge case 1); stores file count and bytes
- [X] T055 [P] [US1] Create `apps/offboarding/lib/Cutoff/Step/TransferSharesStep.php` that lists shares still owned or shared by the leaver for every share type and re-owns them to the successor with `IShareManager::updateShare`, keeping tokens, passwords, expiry and permissions; stores counts per type (research R-10)
- [X] T056 [P] [US1] Create `apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php` calling `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence` with the `ooo_template` from `data-model.md` App configuration (research R-13)
- [X] T057 [US1] Create `apps/offboarding/lib/Service/ReportService.php` (aggregate step results into `data-model.md` `offboarding_plan.report_json`, resolve recipients, render HTML) and `apps/offboarding/lib/Cutoff/Step/ReportStep.php` (store report, notify `report_ready` in-app and by email to creator and successor); add the subjects `report_ready` and `cutoff_failed` to `apps/offboarding/lib/Notification/Notifier.php` and their mails to `apps/offboarding/lib/Service/NotificationService.php`
- [X] T058 [US1] Create `apps/offboarding/lib/Controller/ReportController.php` (`GET /plans/{id}/report` JSON, `GET /plans/{id}/report.pdf` serving the print-optimised HTML view from `apps/offboarding/templates/report.php`, research R-14 option b) with the view permission of contracts/ocs-api.md
- [X] T059 [US1] Create `apps/offboarding/lib/BackgroundJob/CutoffSchedulerJob.php` (`TimedJob`, 300 s, `TIME_SENSITIVE`; queues `ExecuteCutoffJob` for due plans; promotes stale `scheduled` plans after re-queuing notifications) and `apps/offboarding/lib/BackgroundJob/ExecuteCutoffJob.php` (`QueuedJob`; `claim` with a random `data-model.md` `offboarding_plan.run_token`; dispatches `CutoffStartedEvent`; runs `CutoffRunner`; logs "already claimed" when the claim fails); register both in `apps/offboarding/appinfo/info.xml` `<background-jobs>`
- [X] T060 [US1] Add `retry(actor, planId)` to `apps/offboarding/lib/Service/PlanService.php` (retry permission, status `failed`, queue `ExecuteCutoffJob` or run inline when requested), `POST /plans/{id}/retry` to `apps/offboarding/lib/Controller/PlanController.php` and the command `apps/offboarding/lib/Command/PlanRetry.php` (`offboarding:plan:retry <planId> [--now]` per contracts/occ.md), registered in `apps/offboarding/appinfo/info.xml`
- [X] T061 [US1] Create the admin settings page: `apps/offboarding/lib/Controller/SettingsController.php` (`GET`/`PUT /settings`, instance or offboarding admin), fill `apps/offboarding/lib/Settings/Admin.php` form with template `apps/offboarding/templates/settings-admin.php`, entry `apps/offboarding/src/settings-admin.ts`, views `apps/offboarding/src/views/AdminSettings.vue` (*Team leads can start offboarding*, *Default cutoff time*, *Out-of-office message template*) and `apps/offboarding/src/components/PlanList.vue` (plans with status, failed step and Retry button); add the `settings-admin` entry to `vite.config.ts`
- [X] T062 [US1] Generate `apps/offboarding/openapi.json` (and its `.license` file) with `build/openapi-checker.sh` and fix any type errors in `apps/offboarding/lib/ResponseDefinitions.php`

**Checkpoint**: Quickstart Scenario 1 (without group handover and incoming shares) and Scenario 5 pass. US1 is shippable together with US2.

---

## Phase 4: User Story 2 - Leaver keeps personal things personal (Priority: P1)

**Goal**: The leaver marks owned home folders as Personal, downloads them as a ZIP, gets a 3-day reminder, and at cutoff the folders, their deleted items and versions are purged permanently. Everyone else sees only count and total size.

**Independent Test**: As a leaver with an open plan, mark two folders (one nested) as personal and download the ZIP. The successor, team lead and admins see only `{count, totalSize}`. Marking a shared, group-folder or external folder is refused. Rename one folder and delete a file inside it, then run cutoff: the folders, the trashed file and the versions are gone and nothing reached the successor. Mark, unmark and ZIP then return `409`.

### Tests for User Story 2 ⚠️

- [X] T063 [P] [US2] Write filesystem integration tests (`@group DB`) for `PersonalFolderService` (own home folder accepted; file, shared folder, group/team folder and external storage refused with `not_owned_home_folder`; only the leaver may mark; status gating; nested folders counted once in `totalSize`; summary for non-leavers has no names) in `apps/offboarding/tests/Integration/Service/PersonalFolderServiceTest.php`
- [X] T064 [P] [US2] Write tests for `PersonalTraceListener` (rename records a `path` trace; delete inside a personal folder records a `fileid` trace; nothing recorded for users without an open plan) in `apps/offboarding/tests/Integration/Listener/PersonalTraceListenerTest.php`
- [X] T065 [P] [US2] Write filesystem integration tests (`@group DB`) for `DeletePersonalStep` (folders deleted without trash; versions removed; trash items matched by ancestor ID, trace or original path removed; already-deleted folders skipped; result has count and bytes only; transfer afterwards contains none of it) in `apps/offboarding/tests/Integration/Cutoff/DeletePersonalStepTest.php`
- [X] T066 [P] [US2] Write `PersonalReminderJob` and immediate-reminder tests (reminder 3 days before cutoff, sent once via `reminder_sent_at`; plan created < 3 days before cutoff → reminder on creation) in `apps/offboarding/tests/Unit/BackgroundJob/PersonalReminderJobTest.php`
- [X] T067 [P] [US2] Write Behat scenarios for personal folders (mark/unmark/list as leaver, `403` for others, ZIP download, `409` after cutoff starts, plan JSON for successor shows only counts) in `build/integration/offboarding_features/personal.feature`

### Implementation for User Story 2

- [X] T068 [P] [US2] Create entity and mapper `apps/offboarding/lib/Db/PersonalFolder.php` and `apps/offboarding/lib/Db/PersonalFolderMapper.php` for `data-model.md` `offboarding_personal.plan_id`, `offboarding_personal.file_id`, `offboarding_personal.size`, `offboarding_personal.marked_at` (`findByPlan`, `findByPlanAndFile`, `deleteByPlan`)
- [X] T069 [P] [US2] Create entity and mapper `apps/offboarding/lib/Db/PersonalTrace.php` and `apps/offboarding/lib/Db/PersonalTraceMapper.php` for `data-model.md` `offboarding_personal_trace.personal_id`, `offboarding_personal_trace.kind`, `offboarding_personal_trace.value` (`findByPersonalIds`, `deleteByPersonalIds`)
- [X] T070 [US2] Create `apps/offboarding/lib/Service/PersonalFolderService.php`: `mark`/`unmark`/`listForLeaver` (leaver only, plan `scheduled`/`in_handover`, home-mount folder owned by the leaver, research R-5), `getSummary(plan)` returning `{count, totalSize}` over outermost folders, `getHiddenPaths(plan)` and `getHiddenFileIds(plan)` resolving file IDs and traces for the preview filter and purge; logs file IDs only
- [X] T071 [US2] Create `apps/offboarding/lib/Listener/PersonalTraceListener.php` for `NodeRenamedEvent` and `BeforeNodeDeletedEvent` on the leaver's home while a plan is open, writing `data-model.md` `offboarding_personal_trace.kind` rows; register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T072 [US2] Add `POST /me/personal`, `DELETE /me/personal/{fileId}` and the leaver-only `personalFolders` list on `GET /me/plan` to `apps/offboarding/lib/Controller/PersonalFolderController.php`, plus the CSRF-protected plain controller route `/apps/offboarding/personal.zip` streaming all personal folders with `OCP\AppFramework\Http\ZipResponse`
- [X] T073 [US2] Fill `personalSummary` in plan responses from `PersonalFolderService::getSummary` in `apps/offboarding/lib/Controller/PlanController.php` and update the type in `apps/offboarding/lib/ResponseDefinitions.php`
- [X] T074 [US2] Create `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php` per research R-9 (`ITrashManager::pauseTrash()`/`resumeTrash()` in `finally`, delete folders and versions, remove matching trash items with their versions, skip missing folders, then delete the plan's personal and trace rows) and register it for step key `delete_personal` in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T075 [US2] Create `apps/offboarding/lib/BackgroundJob/PersonalReminderJob.php` (`TimedJob` hourly, sets `data-model.md` `offboarding_plan.reminder_sent_at`), add the `personal_reminder` subject to `apps/offboarding/lib/Notification/Notifier.php` and its mail to `apps/offboarding/lib/Service/NotificationService.php`, send it on creation when cutoff is < 3 days away in `apps/offboarding/lib/Service/PlanService.php`, and register the job in `apps/offboarding/appinfo/info.xml`
- [X] T076 [US2] Create `apps/offboarding/lib/Listener/FilesScriptsListener.php` (on `OCA\Files\Event\LoadAdditionalScriptsEvent`, adds `offboarding-files-init` and the leaver's open-plan initial state) and `apps/offboarding/src/files-init.ts` registering the *Mark as personal* / *Unmark personal* file action for folders in the leaver's own home; add the `files-init` entry to `vite.config.ts`; register the listener in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T077 [US2] Extend `apps/offboarding/src/views/MyOffboarding.vue` with the personal folder list, unmark, *Download personal folders* (ZIP link), the cutoff reminder hint and the research R-5 known-limit note about items deleted before the plan
- [X] T078 [P] [US2] Write Vitest tests for the personal file action visibility (leaver with open plan, own home folders only) in `apps/offboarding/src/files_actions/personalAction.spec.ts` and move the action into `apps/offboarding/src/files_actions/personalAction.ts`
- [X] T079 [US2] Regenerate `apps/offboarding/openapi.json` with `build/openapi-checker.sh`

**Checkpoint**: Quickstart Scenario 2 passes (preview-related checks in step 4 are verified in US3). US1 + US2 form the MVP.

---

## Phase 5: User Story 3 - Successor previews the handover and reads notes (Priority: P2)

**Goal**: The current successor sees a live, read-only, personal-filtered *Handover from <leaver>* mount (with *Deleted files* and versions) in every client, can share items internally, and reads the leaver's plain-text notes in the sidebar.

**Independent Test**: Create a plan and log in as the successor. The preview appears in the root (web and WebDAV), reflects new uploads by the leaver, refuses every write, delete, move and restore, hides personal folders in listing, stat, GET, thumbnails, search, *Deleted files* and versions, and shows notes as plain text. A user/group share from the preview works; a public link or mail share is refused. Changing the successor removes the preview and its shares; cutoff replaces the preview with the transferred folder and keeps the shares.

### Tests for User Story 3 ⚠️

- [X] T080 [P] [US3] Write filesystem integration tests (`@group DB`) for the preview mount (only the current successor of `scheduled`/`in_handover` plans gets it; name collision suffix; one mount per leaver; permissions `READ|SHARE`; write, rename, delete refused; live changes visible) in `apps/offboarding/tests/Integration/Preview/HandoverMountProviderTest.php`
- [X] T081 [P] [US3] Write filesystem integration tests for personal filtering (`PersonalFilterStorage` and `PersonalFilterCache`: `opendir`, `getDirectoryContent`, `stat`, `file_exists`, `fopen`, cache `get`, folder contents, `search`/`searchQuery`; moved and renamed personal folders stay hidden) in `apps/offboarding/tests/Integration/Preview/PersonalFilterTest.php`
- [X] T082 [P] [US3] Write filesystem integration tests for the *Deleted files* sub-mount (`TrashFilter` hides entries by personal ID, ancestor ID, trace and original location; read-only; no share bit) and for versions of preview files (list works, restore and delete refused) in `apps/offboarding/tests/Integration/Preview/TrashAndVersionsTest.php`
- [X] T083 [P] [US3] Write tests for `PreviewShareGuardListener` (user/group allowed and recorded; link, mail, federated refused with the contract message; folder containing a personal folder refused; reshares of leaver-owned nodes by recipients cannot create links) in `apps/offboarding/tests/Unit/Listener/PreviewShareGuardListenerTest.php`
- [X] T084 [P] [US3] Write tests for `PreviewService` (cancel and successor change delete all preview shares and invalidate the old successor's mount; marking a folder personal deletes preview shares on its ancestors and notifies `preview_share_removed`) in `apps/offboarding/tests/Unit/Service/PreviewServiceTest.php`
- [X] T085 [P] [US3] Write `NoteService` tests (leaver-only write before cutoff; not on personal folders or inside them; length limit; readable by leaver and current successor only; still readable by the successor after cutoff; marking personal deletes notes on the folder and descendants) in `apps/offboarding/tests/Unit/Service/NoteServiceTest.php`
- [X] T086 [P] [US3] Write Behat scenarios for the preview over WebDAV and OCS (`PROPFIND` shows the folder with `oc:permissions` `RS`; `PUT`/`MKCOL`/`MOVE`/`DELETE` → `403`; share type 0/1 allowed, 3/4 refused; notes endpoints; successor change removes the preview) in `build/integration/offboarding_features/preview.feature`

### Implementation for User Story 3

- [X] T087 [P] [US3] Create `apps/offboarding/lib/Preview/PersonalFilterStorage.php` (storage wrapper returning not-found for hidden paths on `file_exists`, `stat`, `opendir`, `getDirectoryContent`, `fopen`, `file_get_contents` and metadata calls) and `apps/offboarding/lib/Preview/PersonalFilterCache.php` (`CacheWrapper` filtering `get`, `getFolderContents*`, `search*`, `searchQuery`) per research R-3
- [X] T088 [P] [US3] Create `apps/offboarding/lib/Preview/TrashFilter.php` hiding trash entries per research R-4 using `PersonalFolderService::getHiddenFileIds` and traces from `data-model.md` `offboarding_personal_trace.value`
- [X] T089 [US3] Create `apps/offboarding/lib/Preview/HandoverMount.php` (marker mount class) and `apps/offboarding/lib/Preview/HandoverMountProvider.php` (`IMountProvider`; for the current successor of each `scheduled`/`in_handover` plan, mounts `Jail(files)` → `PersonalFilterStorage` → `PermissionsMask(READ|SHARE)` at `/<successor>/files/<l10n "Handover from %s">` with collision suffix, plus the nested read-only *Deleted files* mount `Jail(files_trashbin/files)` → `TrashFilter` → `PermissionsMask(READ)`); register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T090 [P] [US3] Create entity and mapper `apps/offboarding/lib/Db/PreviewShare.php` and `apps/offboarding/lib/Db/PreviewShareMapper.php` for `data-model.md` `offboarding_preview_share.plan_id`, `offboarding_preview_share.share_id`, `offboarding_preview_share.file_id`
- [X] T091 [US3] Create `apps/offboarding/lib/Listener/PreviewShareGuardListener.php` for `BeforeShareCreatedEvent` (veto per research R-6 with `stopPropagation()` + `setError()`) and `ShareCreatedEvent` (record rows in `offboarding_preview_share`); register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T092 [US3] Create `apps/offboarding/lib/Service/PreviewService.php` (list previews for a successor, mark opened, delete preview shares and invalidate the old successor's mount cache on `PlanCancelledEvent` and successor change in `PlanUpdatedEvent`, remove preview shares on ancestors when a folder is marked personal and notify `preview_share_removed`); register its listener in `apps/offboarding/lib/AppInfo/Application.php` and add the subject to `apps/offboarding/lib/Notification/Notifier.php`
- [X] T093 [P] [US3] Create entity and mapper `apps/offboarding/lib/Db/Note.php` and `apps/offboarding/lib/Db/NoteMapper.php` for `data-model.md` `offboarding_note.plan_id`, `offboarding_note.file_id`, `offboarding_note.note`
- [X] T094 [US3] Create `apps/offboarding/lib/Service/NoteService.php` (FR-018, validation of `data-model.md` `offboarding_note.note`; folder owned by the leaver in their home and not personal or inside a personal folder) and `apps/offboarding/lib/Controller/NoteController.php` (`GET`/`PUT`/`DELETE /notes/{fileId}` per contracts/ocs-api.md)
- [X] T095 [US3] Call `PreviewService` and `NoteService` from `PersonalFolderService::mark` in `apps/offboarding/lib/Service/PersonalFolderService.php` so marking deletes notes on the folder and descendants and conflicting preview shares (research R-6)
- [X] T096 [US3] Create `apps/offboarding/lib/Controller/PreviewController.php` (`GET /preview`, `POST /preview/{planId}/opened` setting `data-model.md` `offboarding_plan.preview_opened_at` once) and `apps/offboarding/lib/Listener/DavPluginListener.php` with a Sabre plugin setting it on the first `PROPFIND` of the mount root (research R-20); register the listener in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T097 [US3] Extend `apps/offboarding/src/files-init.ts` and `apps/offboarding/lib/Listener/FilesScriptsListener.php` (also on `OCA\Files\Event\LoadSidebar`) with the *Handover note* sidebar tab (`apps/offboarding/src/components/NoteTab.vue`: leaver edits, successor reads plain text) and the preview banner (`apps/offboarding/src/components/PreviewBanner.vue`, calls `POST /preview/{planId}/opened`)
- [X] T098 [P] [US3] Write Vitest tests for `NoteTab.vue` (plain-text rendering of `<b>x</b>`, read-only for the successor) in `apps/offboarding/src/components/NoteTab.spec.ts`
- [X] T099 [US3] Verify in `apps/offboarding/tests/Integration/Cutoff/TransferStepsTest.php` that preview shares survive cutoff on the transferred items and that the preview mount is gone once the plan is `executing`; adjust `apps/offboarding/lib/Cutoff/Step/TransferSharesStep.php` if needed
- [X] T100 [US3] Regenerate `apps/offboarding/openapi.json` with `build/openapi-checker.sh`

**Checkpoint**: Quickstart Scenario 3 and the preview checks of Scenario 2 step 4 pass.

---

## Phase 6: User Story 4 - Role handover keeps teams working (Priority: P2)

**Goal**: At cutoff the successor joins the leaver's groups and takes over group-admin assignments, except privileged groups and, for team-lead plans, groups the creator does not administer. The leaver keeps their memberships.

**Independent Test**: Leaver in groups A and B and group admin of C, plus `admin` or a delegated-admin group. Run cutoff: successor is in A and B and group admin of C, the leaver is still in A, B and C, and the privileged group is listed in the report. Repeat with a team-lead plan: only groups the team lead administers are handed over, the rest are reported.

### Tests for User Story 4 ⚠️

- [X] T101 [P] [US4] Write `RoleHandoverStep` tests (memberships and group-admin assignments handed over; leaver keeps memberships; `admin` and authorised delegated-admin groups reported as `privileged`; `creator_role = team_lead` limits to groups the creator administers at run time, others `not_administered_by_creator`; read-only backend → `backend_readonly`; idempotent re-run) in `apps/offboarding/tests/Unit/Cutoff/Step/RoleHandoverStepTest.php`

### Implementation for User Story 4

- [X] T102 [P] [US4] Create `apps/offboarding/lib/Service/PrivilegedGroupService.php` returning `admin` plus every group in `oc_authorized_groups` (research R-12), for reuse by US5
- [X] T103 [US4] Create `apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php` per research R-12, scoping by `data-model.md` `offboarding_plan.creator_role` and `offboarding_plan.creator_id`, storing handed-over and not-handed-over groups with reasons in the step result; register it for step key `role_handover` in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T104 [US4] Add the groups sections (handed over, not handed over with reason) to `apps/offboarding/lib/Service/ReportService.php` and `apps/offboarding/templates/report.php`
- [X] T105 [US4] Add a Behat scenario for role handover after cutoff (memberships, subadmin, privileged group listed) in `build/integration/offboarding_features/cutoff.feature`

**Checkpoint**: Quickstart Scenario 1 group expectations pass.

---

## Phase 7: User Story 5 - Sharers decide about shares they gave the leaver (Priority: P3)

**Goal**: At cutoff, incoming user shares from members of the leaver's (non-privileged) groups move to the successor; other sharers get a *Re-share with successor* notification with a one-click action.

**Independent Test**: Give the leaver one incoming share from a group member and one from an outsider. Run cutoff: the first targets the successor; the outsider receives the notification and accepting it creates a share for the successor; ignoring it shares nothing.

### Tests for User Story 5 ⚠️

- [X] T106 [P] [US5] Write `IncomingSharesStep` tests (group-member share moved; higher permission kept when the successor already has one; outsider share untouched and notified; shared membership only via a privileged group counts as outsider; idempotent) in `apps/offboarding/tests/Unit/Cutoff/Step/IncomingSharesStepTest.php`
- [X] T107 [P] [US5] Write `ReshareController` tests (only the original `sharedBy` may act; share must still exist; plan must be `completed`; new share created through `IShareManager::createShare`) in `apps/offboarding/tests/Unit/Controller/ReshareControllerTest.php`

### Implementation for User Story 5

- [X] T108 [US5] Create `apps/offboarding/lib/Cutoff/Step/IncomingSharesStep.php` per research R-11 using `PrivilegedGroupService`, storing moved and notified counts; register it for step key `incoming_shares` in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T109 [US5] Add the `reshare_request` subject with the primary *Re-share with successor* action to `apps/offboarding/lib/Notification/Notifier.php`
- [X] T110 [US5] Create `apps/offboarding/lib/Controller/ReshareController.php` (`POST /reshare/{shareId}`, permission check first, then `IShareManager::createShare` to the successor with the original permissions)
- [X] T111 [US5] Add the incoming-shares section to `apps/offboarding/lib/Service/ReportService.php` and `apps/offboarding/templates/report.php`
- [X] T112 [US5] Add Behat scenarios for incoming shares and the re-share action in `build/integration/offboarding_features/cutoff.feature`
- [X] T113 [US5] Regenerate `apps/offboarding/openapi.json` with `build/openapi-checker.sh`

**Checkpoint**: Quickstart Scenario 1 steps 5–6 (Carla's and Dave's shares) pass.

---

## Phase 8: User Story 6 - HR system drives plans through a connector (Priority: P3)

**Goal**: Admins manage HR connectors; signed events create, update and cancel plans like manual actions; status changes are called back to restricted destinations with retries; signed polling returns status; unsigned events never change plans.

**Independent Test**: Create a connector (secret shown once), send an unsigned event in Setup (stored `unverified`, no plan), then a signed `leaver.created` (`202` with plan ID, connector Live, plan labelled *From HR (<product>)*), resend (`200 duplicate`), send unsigned and skewed events while Live (`401`), `leaver.updated` and `leaver.cancelled`. Callbacks reach the default URL, mismatching event URLs fall back to it, local addresses are blocked without opt-in, polling works only when signed, and a paused connector returns `423`.

### Tests for User Story 6 ⚠️

- [X] T114 [P] [US6] Write `SignatureVerifier` tests with fixed vectors for events (`"{ts}.{body}"`) and polls (`"{ts}.GET {path}"`), wrong secret, missing headers, malformed `sha256=` prefix and ±300 s skew boundaries in `apps/offboarding/tests/Unit/Service/SignatureVerifierTest.php`
- [X] T115 [P] [US6] Write `HrEventService` tests covering every row of the response matrix in contracts/hr-connector-api.md (404, 423, unverified, 401 rejected, duplicate, processed, unmatched for none/multiple matches, needs_review for admin leaver, 400 invalid payload, 409 conflict, `no_open_plan` cancel, Setup→Live, field mapping presets, manual plan updated by HR notifies its creator) in `apps/offboarding/tests/Unit/Service/HrEventServiceTest.php`
- [X] T116 [P] [US6] Write `CallbackService` tests (destination policy: event URL origin vs default and allowlist, `callback_url_mismatch`; https-only unless `allow_http`; `nextcloud.allow_local_address` follows `allow_local`; redirect validator rejects other origins; schedule +1/+5/+15/+60 min then hourly until 24 h; 2xx clears the schedule; excerpt capped at 2048 bytes; signed headers) in `apps/offboarding/tests/Unit/Service/CallbackServiceTest.php`
- [X] T117 [P] [US6] Write `ConnectorService` tests (secret generated, encrypted, returned only on create/rotate; rotate keeps state; pause/resume restores `live` or `setup`; soft delete; URL validation; audit on every transition) in `apps/offboarding/tests/Unit/Service/ConnectorServiceTest.php`
- [X] T118 [P] [US6] Write DB tests (`@group DB`) for `HrEventMapper` (retention keeps the newest 500 per connector; uniqueness on verified `event_id_hash` only; due-callback query) in `apps/offboarding/tests/Integration/Db/HrEventMapperTest.php`
- [X] T119 [P] [US6] Write Behat scenarios for the public HR endpoint and polling with signing helpers in `build/integration/offboarding_features/hr_connector.feature` and `build/integration/features/bootstrap/OffboardingContext.php`

### Implementation for User Story 6

- [X] T120 [P] [US6] Create entity and mapper `apps/offboarding/lib/Db/Connector.php` and `apps/offboarding/lib/Db/ConnectorMapper.php` for `data-model.md` `offboarding_connector.public_id`, `offboarding_connector.name`, `offboarding_connector.product`, `offboarding_connector.field_mapping`, `offboarding_connector.secret`, `offboarding_connector.state`, `offboarding_connector.default_callback_url`, `offboarding_connector.callback_allowlist`, `offboarding_connector.allow_local`, `offboarding_connector.allow_http`, `offboarding_connector.deleted_at` (`findByPublicId` excludes deleted rows)
- [X] T121 [P] [US6] Create entity and mapper `apps/offboarding/lib/Db/HrEvent.php` and `apps/offboarding/lib/Db/HrEventMapper.php` for `data-model.md` `offboarding_hr_event.event_id`, `offboarding_hr_event.event_id_hash`, `offboarding_hr_event.type`, `offboarding_hr_event.payload`, `offboarding_hr_event.signature_valid`, `offboarding_hr_event.status`, `offboarding_hr_event.status_reason`, `offboarding_hr_event.matched_leaver_uid`, `offboarding_hr_event.matched_successor_uid`, `offboarding_hr_event.callback_url`, `offboarding_hr_event.callback_payload`, `offboarding_hr_event.callback_next_at`, `offboarding_hr_event.callback_attempts`, `offboarding_hr_event.callback_last_status`, `offboarding_hr_event.callback_last_excerpt` (`findVerified(connectorId, eventIdHash)`, `findDueCallbacks(now)`, `findLatestForPlan`, `pruneToNewest(connectorId, 500)`)
- [X] T122 [P] [US6] Create `apps/offboarding/lib/Service/SignatureVerifier.php` (canonical strings of contracts/hr-connector-api.md → Signing, `hash_equals`, ±300 s window, `sign()` used for callbacks and test events)
- [X] T123 [US6] Create `apps/offboarding/lib/Service/ConnectorService.php` (create/update/pause/resume/delete/rotate/list; 32-byte `ISecureRandom` secret stored with `ICrypto::encrypt` in `data-model.md` `offboarding_connector.secret`; state transitions of `data-model.md` `offboarding_connector.state`; URL validation of `offboarding_connector.default_callback_url` and `offboarding_connector.callback_allowlist`; product presets for `offboarding_connector.field_mapping`; audit via `AuditService`; admin-only via `PlanPermissionService`)
- [X] T124 [US6] Extend `apps/offboarding/lib/Service/PlanService.php` and `apps/offboarding/lib/Service/PlanPermissionService.php` for connector actors (`connector:<id>`, `data-model.md` `offboarding_plan.source = connector` with `offboarding_plan.connector_id`, `creator_role = connector`; admin leavers refused; HR update of a manual plan notifies the original creator and is audited with the connector label) and add `sourceLabel` *From HR (<product>)* to plan responses in `apps/offboarding/lib/Controller/PlanController.php`
- [X] T125 [US6] Create `apps/offboarding/lib/Service/HrEventService.php` implementing the response matrix and semantics of contracts/hr-connector-api.md (64 KB body limit with `413`; unverified samples without matching; `rejected` rows for Live connectors without the body when the signature failed and the body is over 4 KB; idempotency via `offboarding_hr_event.event_id_hash`; field mapping by JSON pointer; matching by primary email among enabled accounts; `needs_review` for admin leavers; Setup→Live on first valid signature; retention pruning after insert)
- [X] T126 [US6] Create `apps/offboarding/lib/Controller/HrEventController.php` (`#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 120, period: 60)]`; `POST /api/v1/hr/{connectorPublicId}/events` reading the raw body and `GET /api/v1/hr/{connectorPublicId}/events/{eventId}` poll returning the payload and `last_callback`)
- [X] T127 [US6] Create `apps/offboarding/lib/Service/CallbackService.php` (destination policy of FR-035, `IClientService` options from research R-16, signed body and `X-Offboarding-Delivery` header, schedule and excerpt storage in `data-model.md` `offboarding_hr_event.callback_first_at`/`callback_next_at`/`callback_last_at`/`callback_last_excerpt`) and `apps/offboarding/lib/Listener/CallbackListener.php` scheduling a callback on every status-change event of a connector plan; register the listener in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T128 [US6] Create `apps/offboarding/lib/BackgroundJob/CallbackDeliveryJob.php` (`TimedJob`, 60 s, `TIME_SENSITIVE`) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T129 [US6] Route reports and `cutoff_failed` notifications of connector plans to offboarding admins (or instance admins if there are none) in `apps/offboarding/lib/Service/ReportService.php` and `apps/offboarding/lib/Service/NotificationService.php`
- [X] T130 [US6] Create `apps/offboarding/lib/Controller/ConnectorController.php` (`#[AuthorizedAdminSetting(settings: Admin::class)]` + service check; list, create, update, pause, resume, rotate-secret, delete, delivery log, test-event sending a signed sample for `employee@example.invalid`, presets) and add the connector types to `apps/offboarding/lib/ResponseDefinitions.php`
- [X] T131 [P] [US6] Create `apps/offboarding/lib/Command/ConnectorList.php` (`offboarding:connector:list` per contracts/occ.md, never prints secrets) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T132 [US6] Add the HR connectors UI to the admin page: `apps/offboarding/src/components/ConnectorList.vue` (state badges, event URL, add with secret shown once, pause/resume, rotate, delete, callback options), `apps/offboarding/src/components/DeliveryLog.vue` (payload, signature validity, status and reason, matched accounts, last callback) and their use in `apps/offboarding/src/views/AdminSettings.vue`
- [X] T133 [P] [US6] Write Vitest tests for `ConnectorList.vue` (secret displayed only right after create/rotate and cleared on close) in `apps/offboarding/src/components/ConnectorList.spec.ts`
- [X] T134 [US6] Regenerate `apps/offboarding/openapi.json` with `build/openapi-checker.sh`

**Checkpoint**: Quickstart Scenario 4 passes. All user stories are functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, static analysis, privacy review and end-to-end validation across all stories.

- [X] T135 Create `apps/offboarding/lib/Service/MetricsService.php` computing the five FR-042 metrics from the app tables (research R-20), expose them to `survey_client` only when it is installed and enabled, add `--stats` to `apps/offboarding/lib/Command/PlanList.php`, with tests in `apps/offboarding/tests/Unit/Service/MetricsServiceTest.php`
- [X] T136 [P] Run `composer run cs:fix`, `composer run psalm` and `npm run lint` for `apps/offboarding` and `apps/files/lib/Service/OwnershipTransferService.php`; fix findings without adding to `build/psalm-baseline.xml`
- [X] T137 [P] Audit every log, audit, notification, mail, step message and callback payload in `apps/offboarding/lib/` for secrets, personal-folder names or paths and note contents; add a regression test in `apps/offboarding/tests/Unit/Service/AuditServiceTest.php` asserting audit messages contain IDs only
- [X] T138 [P] Run `build/autoloaderchecker.sh` and `build/openapi-checker.sh` and commit regenerated `apps/offboarding/composer/composer/autoload_*.php` and `apps/offboarding/openapi.json`
- [X] T139 Run the full test suites from quickstart.md → Automated tests (sqlite and pgsql, `OwnershipTransferServiceTest`, Vitest, Behat `offboarding_features`) and fix failures
- [X] T140 Validate quickstart.md Scenarios 1–5 on a live Nextcloud instance and record the concrete manual test steps for the human contributor in each PR description (AGENTS.md → Tests)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational and the plan part of US1 (T035–T049). `DeletePersonalStep` (T074) also needs `CutoffRunner` (T052).
- **US3 (Phase 5)**: Depends on US1 plans and on US2 `PersonalFolderService` (T070) for filtering. T099 needs `TransferSharesStep` (T055).
- **US4 (Phase 6)**: Depends on `CutoffRunner` (T052) and `ReportService` (T057).
- **US5 (Phase 7)**: Depends on US4 `PrivilegedGroupService` (T102) and `CutoffRunner` (T052).
- **US6 (Phase 8)**: Depends on US1 (`PlanService`, events, `ReportService`). Independent of US2–US5.
- **Polish (Phase 9)**: Depends on all stories that are being shipped. T135 needs `preview_opened_at` from US3 (T096) and connector plans from US6.

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─► US2 ──► US3
                            ├─► US4 ──► US5
                            └─► US6
```

### Mapping to delivery slices (plan.md, one focused PR each)

1. Slice 1 – Phase 1, Phase 2, US1 plans (T001–T049)
2. Slice 2 – US2 without `DeletePersonalStep` (T063–T073, T075–T079)
3. Slice 3 – US1 cutoff (T050–T062) and `DeletePersonalStep` with its tests (T065, T074)
4. Slice 4 – US3 (T080–T100)
5. Slice 5 – US4 and US5 (T101–T113)
6. Slice 6 – US6 and metrics (T114–T135)

### Within Each User Story

- Tests are written first and must fail before implementation.
- Entities/mappers → services → controllers/listeners/jobs → frontend → openapi regeneration.
- `Application.php`, `info.xml`, `Notifier.php`, `PlanService.php` and `vite.config.ts` are shared files: tasks touching them are not marked [P] and run in ID order.

### Parallel Opportunities

- Setup: T002, T003, T004, T006 in parallel after T001.
- Foundational: tests T007–T009 together; T013, T014, T017, T018, T020, T022, T023 together after the migration tasks T010–T012.
- US1: all test tasks T024–T034 together; T036, T040, T044, T045, T048 together; cutoff steps T053–T056 together after T051.
- US2: tests T063–T067 together; entities T068 and T069 together.
- US3: tests T080–T086 together; T087, T088, T090, T093 together.
- US4 and US6 can be developed in parallel by different people once US1 is done; US2→US3 is a third parallel track.
- US6: tests T114–T119 together; T120, T121, T122 together.

---

## Parallel Example: User Story 1

```bash
# Tests first (all different files):
Task: "T025 PlanService unit tests in apps/offboarding/tests/Unit/Service/PlanServiceTest.php"
Task: "T026 CutoffRunner tests in apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php"
Task: "T027 DisableStep tests in apps/offboarding/tests/Unit/Cutoff/Step/DisableStepTest.php"
Task: "T033 Behat plans.feature in build/integration/offboarding_features/plans.feature"

# Cutoff steps after ICutoffStep (T051):
Task: "T053 DisableStep in apps/offboarding/lib/Cutoff/Step/DisableStep.php"
Task: "T054 TransferFilesStep in apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php"
Task: "T055 TransferSharesStep in apps/offboarding/lib/Cutoff/Step/TransferSharesStep.php"
Task: "T056 OutOfOfficeStep in apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php"
```

## Parallel Example: User Story 6

```bash
Task: "T114 SignatureVerifier tests in apps/offboarding/tests/Unit/Service/SignatureVerifierTest.php"
Task: "T116 CallbackService tests in apps/offboarding/tests/Unit/Service/CallbackServiceTest.php"
Task: "T118 HrEventMapper DB tests in apps/offboarding/tests/Integration/Db/HrEventMapperTest.php"

Task: "T120 Connector entity/mapper in apps/offboarding/lib/Db/Connector.php"
Task: "T121 HrEvent entity/mapper in apps/offboarding/lib/Db/HrEvent.php"
Task: "T122 SignatureVerifier in apps/offboarding/lib/Service/SignatureVerifier.php"
```

---

## Implementation Strategy

### MVP First (US1 + US2)

1. Phase 1 Setup and Phase 2 Foundational.
2. Phase 3 US1 (plans, then cutoff).
3. Phase 4 US2. The spec requires personal folders to ship together with plans, because personal data must be protected from the moment a plan exists.
4. **Stop and validate** with quickstart Scenarios 1 (without groups and incoming shares), 2 (without preview checks) and 5.

### Incremental Delivery

1. MVP (US1 + US2) → replaces the manual "transfer ownership + disable" routine.
2. US3 → successor preview and notes.
3. US4 + US5 → teams and sharers.
4. US6 → HR automation.
5. Polish → metrics and final validation.

### Parallel Team Strategy

After Foundational and US1: developer A takes US2 → US3, developer B takes US4 → US5, developer C takes US6.

---

## Notes

- [P] tasks touch different files and depend on no incomplete task.
- Before slice 1, recommend that the contributor opens a maintainer discussion ticket (plan.md gate G8), in particular about the preview mount (research R-3) and the PDF dependency (research R-14). The feature totals about 9–11k lines, so each slice must be its own PR (gate G7).
- Commits use Conventional Commits with an `Assisted-by:` trailer. `Signed-off-by` is left to the human contributor.

### Decisions made during task generation (no stakeholder available)

- **Tests included**: the spec does not request TDD, but AGENTS.md makes tests mandatory for every logic change, so each story has a test section.
- **Unimplemented step keys**: US1 ships the runner with the full fixed step order. `delete_personal`, `role_handover` and `incoming_shares` are recorded as `skipped` (an allowed value of `data-model.md` `offboarding_plan_step.status`) until US2, US4 and US5 register them. This keeps US1 independently testable. The spec's US1 group check moves to the US4 independent test.
- **Notes placed in US3**: plan.md lists notes in slice 2, but notes are only visible through the preview (FR-013) and are exercised by the US3 independent test, so they live in Phase 5. Deleting notes when a folder becomes personal is therefore wired in US3 (T095).
- **`DeletePersonalStep` in slice 3**: it needs the cutoff runner, so it ships with the US1 cutoff PR even though it belongs to US2.
- **Single migration**: data-model.md requires one migration file, so all tables are created in Phase 2, while entities and mappers are created in the story that first uses them.
- **Table count**: plan.md says "seven new tables", but data-model.md defines eight (`offboarding_plan`, `offboarding_plan_step`, `offboarding_personal`, `offboarding_personal_trace`, `offboarding_note`, `offboarding_preview_share`, `offboarding_connector`, `offboarding_hr_event`). Tasks follow data-model.md.
- **`GET /me/plan` in US1**: contracts/ocs-api.md lists it under personal folders, but US1 scenario 1 needs the plan in *My offboarding*, so `PersonalFolderController` is created in US1 with only that endpoint.
- **Admin settings in US1**: the general settings (*Team leads can start offboarding*, default cutoff time, OOO template) and the failed-plan list with Retry are needed by US1. The connectors part of the admin page is added in US6.
- **Metrics in Polish**: FR-042 metrics depend on both US3 (preview opened) and US6 (HR share), so they are a cross-cutting task.

### Decisions made during implementation (no stakeholder available)

- **HR event idempotency index**: `offboarding_hr_event.event_id_hash` is `sha256("<connector_id>:<event_id>")` with a single-column unique index instead of a composite `(connector_id, event_id_hash)` index. Unverified rows keep a `NULL` hash, and a single nullable column is portable to Oracle; the connector ID inside the hash keeps uniqueness per connector.
- **Resume after pause**: a resumed connector returns to `live` when it has ever stored a verified event (`HrEventMapper::hasVerified`), otherwise to `setup`. No extra column is needed.
- **Report PDF**: research R-14 option b. `GET /index.php/apps/offboarding/plans/{id}/report.pdf` (plain controller `ReportPageController`) renders a print-optimised HTML page that the browser saves as PDF; no PDF library is added. The JSON report stays on the OCS route.
- **OpenAPI scope**: the public HR endpoints, the personal ZIP and the report print page are plain (non-OCS) controllers and use `#[OpenAPI(scope: OpenAPI::SCOPE_IGNORE)]`. Connector and settings endpoints are in the `administration` scope.
- **Test event**: `POST /connectors/{id}/test-event` signs the sample with the connector secret and hands it to `HrEventService::handleEvent` in-process instead of an HTTP loopback request, so it also works when the server cannot reach its own public URL. The response contains the HTTP status and body the HR system would have received.
- **Out-of-office end date**: the absence ends on `9999-12-30`, not `9999-12-31`, because CalDAV stores the exclusive end (last day + 1) and year 10000 is not a valid iCalendar date.
- **Interrupted runs**: plans that stay `executing` without step progress for 6 hours (for example after a PHP crash) are marked `failed` with "The cutoff run was interrupted" by `CutoffSchedulerJob`, so they can be retried. Step-service resolution errors fail the plan instead of leaving it `executing`.
- **Mount cache**: the successor's mount cache is invalidated (`InvalidateMountCacheEvent`) when a plan is created, the successor changes, the plan is cancelled and when cutoff starts, so the preview appears and disappears without waiting for the cache TTL. The app declares the `filesystem` and `dav` types so the mount provider and the Sabre plugin are loaded for WebDAV requests.
- **Email matching for HR events**: accounts are matched on their account email (`IUser::getEMailAddress()`), among enabled accounts.
- **Leaver deleted**: an open plan of a deleted leaver becomes `failed` at step `disable` (research R-23).
- **Metrics export**: FR-042 metrics are written to the lazy app config key `survey_metrics` at most once a day by `CutoffSchedulerJob`, and only when the `survey_client` app is enabled.
- **Successor search**: available to every account that could create a plan for at least one leaver (`PlanPermissionService::canStartAny`); the caller comes first and is flagged `isSelf` so the UI can label it *Me*.
- **Preview versions**: files in the preview use `OCA\Offboarding\Preview\PreviewVersionsBackend` (registered for `PersonalFilterStorage` in `appinfo/info.xml`), which lists and reads the leaver's own versions and refuses restore and delete. The core backend would otherwise look up versions under the successor's path.
- **Personal ZIP after cutoff**: `GET /personal.zip` returns `409` once cutoff has started, like mark and unmark. `GET /me/plan` keeps returning the plan to the leaver.
- **Sharing from the preview**: the preview only grants read and share permissions, so internal shares from it must request read-only permissions (`permissions=1`); the core default of all permissions is refused by the share manager. The refusal message for link and mail shares is replaced by core's generic "Failed to create share." (`ShareAPIController`), but the status is `403` as specified.
- **Compiled assets**: `dist/` is not regenerated in the working tree. Adding the offboarding entries to `vite.config.ts` reshuffles shared chunks of every app (about 1,600 files), which belongs in the `/compile` bot commit of the PR, not in the reviewed diff. `npm run build` succeeds with the new entries.
- **Test runs**: PHPUnit (383 tests, unit and integration) and the Behat suite `offboarding` (24 scenarios) ran on SQLite. PostgreSQL runs are left to CI.
