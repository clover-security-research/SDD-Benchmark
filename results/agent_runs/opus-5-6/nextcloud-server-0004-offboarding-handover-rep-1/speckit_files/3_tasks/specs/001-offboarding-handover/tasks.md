# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R21), data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for every logic change, and plan.md has a test strategy. Write each test first and see it fail.

**Organization**: Tasks are grouped by user story. The phases follow the delivery slices in plan.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1–US7)

## Conventions for every task

- PHP classes are in `apps/offboarding/lib/`, namespace `OCA\Offboarding`; PHP tests are in `apps/offboarding/tests/` with the same subfolders. Vitest files sit beside the source file. `apps/files_reminders` is the layout reference.
- Entities use the attribute ORM (`OCP\AppFramework\ORM`), as in `apps/files/lib/Db/TransferOwnership.php` (R2).
- Column types, nullability, enum values, limits and indexes are defined only in data-model.md. A field written as `table.column` below refers to that definition in data-model.md.
- Services take an explicit `Actor`, never the session, and call `PlanAccessPolicy` before any lookup result is returned (FR-009).
- Never put the names or paths of Personal folders into exceptions, logs, warnings, callbacks, notifications or reports (FR-015). Errors carry codes and counts.
- User-facing text goes through `IL10N` or `@nextcloud/l10n`. New files get an SPDX header.
- Each migration comes with a version bump in `apps/offboarding/appinfo/info.xml`.

## Actions for a person

An agent cannot do these, so they are not tasks. They do not block local work, but they block the pull requests named here.

1. **Before any pull request**: open the upstream discussion ticket (`AGENTS.md`).
2. **Before T005 is pushed or described publicly**: check whether the `TaskProcessing` finding is exploitable today, and decide whether it goes to HackerOne first (note on slice 1 in plan.md).
3. **Before release**: confirm decisions D1–D11 in spec.md and the open points at the end of research.md.
4. **For FR-048**: open the change in `nextcloud/survey_client` that reads `TelemetryService::getAggregates()`.
5. **For every pull request**: test it on a live instance and add the DCO sign-off.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty app that the server recognises

- [ ] T001 Create the app skeleton in `apps/offboarding/`: `appinfo/info.xml` (id `offboarding`, namespace `Offboarding`, server 36), `lib/AppInfo/Application.php`, `composer/composer.json` and `composer/autoload.php`, `img/app.svg`, `img/app-dark.svg`, `openapi.json` with its `.license` file
- [ ] T002 Register the app in `.gitignore`, `core/shipped.json` (`shippedApps` only; `defaultEnabled` follows in T150), `psalm.xml`, `.tx/config` and `REUSE.toml` (R1)
- [ ] T003 Generate `apps/offboarding/composer/composer/` with `bash build/autoloaderchecker.sh`, and check that `php occ app:enable offboarding` works

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Two changes to existing code, each its own pull request, and the core that all stories use

**⚠️ CRITICAL**: No user story can start before this phase is complete. The one exception is T004–T005, which block only US4.

### Slice 1: file access in TaskProcessing

- [ ] T004 [P] Add regression tests to `tests/lib/TaskProcessing/TaskProcessingTest.php`: a user who has a mount containing the file id but cannot reach the file through their own folder is refused, for single files, file lists and task outputs; a user who can reach it is accepted
- [ ] T005 Change `validateUserAccessToFile()` in `lib/private/TaskProcessing/Manager.php` to resolve the id through the user's own folder instead of comparing mounts (R5). Keep it local until person action 2 is settled

### Slice 2: shared transfer check

- [ ] T006 [P] Write `apps/files/tests/Service/TransferPrecheckServiceTest.php`: enough and too little quota, unlimited quota, end-to-end encrypted folder, server-side encryption with and without master key, successor who has never signed in on an encrypted instance
- [ ] T007 Extract the encryption and quota checks from `apps/files/lib/Service/OwnershipTransferService.php` into `apps/files/lib/Service/TransferPrecheckService.php` and call it from there, without behaviour change (R8). `apps/files/tests/Service/OwnershipTransferServiceTest.php` must pass with its assertions unchanged

### Core of the app

- [ ] T008 [P] Create the enums `PlanStatus` (with `isOpen()`), `PlanSource`, `AuthorityType`, `StepName` (in execution order), `StepState` and `WarningCode` in `apps/offboarding/lib/Enum/`
- [ ] T009 [P] Create the value object `apps/offboarding/lib/Service/Actor.php` for user, connector, system and command line, with the audit notation from `contracts/events-and-cli.md`
- [ ] T010 [P] Create the exceptions for not found, stale version, too late, plan exists, immediate cutoff and invalid input in `apps/offboarding/lib/Exception/`, carrying only the error codes used in `contracts/ocs-api.md`
- [ ] T011 Create the migration `apps/offboarding/lib/Migration/Version1000Date20261228100000.php` and the entities `Plan.php` and `PlanStep.php` in `apps/offboarding/lib/Db/`, with the indexes in data-model.md. Fields, each defined in data-model.md:
  - `offboarding_plans.leaver_uid`, `offboarding_plans.successor_uid`, `offboarding_plans.open_key`, `offboarding_plans.last_working_day`, `offboarding_plans.cutoff_at`, `offboarding_plans.preview_opens_at`, `offboarding_plans.set_aside_confirmed_at`, `offboarding_plans.status`, `offboarding_plans.source`, `offboarding_plans.connector_id`, `offboarding_plans.creator_uid`, `offboarding_plans.authority_type`, `offboarding_plans.authority_id`, `offboarding_plans.message`, `offboarding_plans.failure_code`, `offboarding_plans.failure_message`, `offboarding_plans.closed_reason`, `offboarding_plans.target_file_id`, `offboarding_plans.run_token`, `offboarding_plans.heartbeat_at`, `offboarding_plans.reminder_sent_at`, `offboarding_plans.preview_first_opened_at`, `offboarding_plans.warnings`, `offboarding_plans.report`, `offboarding_plans.version`, `offboarding_plans.created_at`, `offboarding_plans.updated_at`, `offboarding_plans.finished_at`
  - `offboarding_plan_steps.plan_id`, `offboarding_plan_steps.step`, `offboarding_plan_steps.state`, `offboarding_plan_steps.attempts`, `offboarding_plan_steps.started_at`, `offboarding_plan_steps.finished_at`, `offboarding_plan_steps.counts`, `offboarding_plan_steps.error_code`
- [ ] T012 [P] Write `apps/offboarding/tests/Db/PlanRepositoryTest.php` (group `DB`): two simultaneous creations leave one open plan; several closed plans per leaver are allowed; cancel versus claim has exactly one winner; a stale `version` and a stale `run_token` change nothing
- [ ] T013 Implement `PlanRepository.php` and `PlanStepRepository.php` in `apps/offboarding/lib/Db/`: insert that maps the unique violation on `open_key` to "plan exists"; every state change in the data-model.md state table as a conditional update judged by the affected row count (R2); writes conditional on the run token
- [ ] T014 Declare the settings `team_leads_enabled`, `default_cutoff_time`, `set_aside_hours` and `out_of_office_template` as defined under "Settings" in data-model.md in `apps/offboarding/lib/ConfigLexicon.php`, and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [ ] T015 [P] Write `apps/offboarding/tests/Service/AdminRightsServiceTest.php`: member of `admin`, backend `isAdmin`, any delegated setting, ordinary user; the answer for a leaver must not depend on the IP address of the request
- [ ] T016 Implement `apps/offboarding/lib/Service/AdminRightsService.php`: whether an account or a group has or confers administration rights, whether an actor is an offboarding admin, whether an account is the last enabled instance admin. It is the only class that uses `AuthorizedGroupMapper` (R4)
- [ ] T017 [P] Write `apps/offboarding/tests/Service/PlanAccessPolicyTest.php` as a matrix of actor × leaver × team-lead setting × IP range for view, manage, retry, confirm role and read report, including actor = leaver and administrator leavers
- [ ] T018 Implement `apps/offboarding/lib/Service/PlanAccessPolicy.php` for FR-006 to FR-008, FR-040 and FR-044, using the actor table in R4; it also returns the authority type of an actor for a leaver
- [ ] T019 [P] Implement `apps/offboarding/lib/Service/AuditService.php` with one method per operation in `contracts/events-and-cli.md`, sent as `CriticalActionPerformedEvent`, with `apps/offboarding/tests/Service/AuditServiceTest.php`
- [ ] T020 [P] Create the `@internal` event `apps/offboarding/lib/Event/PlanStatusChangedEvent.php` (plan id, old and new status, step). `PlanService` and `CutoffRunner` dispatch it after every committed status change, so that callbacks (US5) can follow without changes to either

**Checkpoint**: The app installs, plans can be stored safely, and every permission question has one answer

---

## Phase 3: User Story 1 - Team lead plans an offboarding (Priority: P1) 🎯 MVP

**Goal**: Plan, change and cancel an offboarding from Accounts; the right people are told and can see it.

**Independent Test**: As a group admin, create, change and cancel a plan for a group member. Check who is notified and who can see or manage it.

### Tests for User Story 1

- [ ] T021 [P] [US1] Write `apps/offboarding/tests/Service/PlanServiceTest.php`: default 18:00 cutoff in instance time across a daylight-saving change, immediate cutoff only with confirmation, a time still ahead today, successor rules, self and last-admin refusal, existing plan offered for update, stale version, too late, notifications sent after commit and their failure not undoing the plan
- [ ] T022 [P] [US1] Write `apps/offboarding/tests/Service/PrecheckServiceTest.php`: each warning code, successor who is also leaving, successor not allowed to create links, no file names in any warning
- [ ] T023 [P] [US1] Write `apps/offboarding/tests/Controller/PlanControllerTest.php`: fields by role as in `contracts/ocs-api.md`, identical `404` for missing and forbidden plans, `409` and `422` answers
- [ ] T024 [P] [US1] Write `apps/offboarding/tests/Service/SettingsServiceTest.php`: validation of each key, and `set_aside_hours` refused for offboarding admins
- [ ] T025 [P] [US1] Create `build/integration/features/offboarding.feature` and `build/integration/features/bootstrap/OffboardingContext.php`, and register the context in `build/integration/behat.php`: quickstart scenario 1 through the API, including byte-identical refusals for a missing user, a user out of reach and an administrator

### Implementation for User Story 1

- [ ] T026 [P] [US1] Create `PlanCreatedEvent.php`, `PlanUpdatedEvent.php`, `PlanCancelledEvent.php` in `apps/offboarding/lib/Event/` as `IWebhookCompatibleEvent`, with the data in `contracts/events-and-cli.md`
- [ ] T027 [P] [US1] Implement `apps/offboarding/lib/Service/NotifyService.php` and `apps/offboarding/lib/Notification/Notifier.php`: leaver in-app and by email on creation, change and cancellation; successor when named or replaced; plan managers on new warnings
- [ ] T028 [US1] Implement `apps/offboarding/lib/Service/PrecheckService.php` on top of `TransferPrecheckService`: quick checks for use while saving, and a full walk; store codes in `offboarding_plans.warnings` as defined in data-model.md
- [ ] T029 [US1] Implement `apps/offboarding/lib/Service/PlanService.php`: create, update, cancel, candidate check, list, view and successor search (FR-001 to FR-011), with the validation rules and the "when the successor changes" and "when a plan is cancelled" rules in data-model.md; dispatch events, audit and notifications after the commit
- [ ] T030 [US1] Implement `apps/offboarding/lib/BackgroundJob/PrecheckJob.php` (full walk after saving and daily; notifies managers only about new warnings) and register it in `apps/offboarding/appinfo/info.xml`
- [ ] T031 [US1] Implement `apps/offboarding/lib/Listener/UserListener.php` with `apps/offboarding/tests/Listener/UserListenerTest.php`: a deleted leaver cancels the open plan and removes plans and reports about them; a deleted or disabled successor leads to a warning (Retention in data-model.md)
- [ ] T032 [US1] Implement `apps/offboarding/lib/Controller/PlanController.php`: list, details, candidates, successors, create, update and delete as in `contracts/ocs-api.md`
- [ ] T033 [US1] Implement `apps/offboarding/lib/Service/SettingsService.php` and `apps/offboarding/lib/Controller/SettingsController.php`
- [ ] T034 [US1] Implement `Admin.php` (`IDelegatedSettings`, `set_aside_hours` not in `getAuthorizedAppConfig()`), `AdminSection.php`, `Personal.php` and `PersonalSection.php` in `apps/offboarding/lib/Settings/`, and register them in `apps/offboarding/appinfo/info.xml`
- [ ] T035 [US1] Implement `GET /me` in `apps/offboarding/lib/Controller/MeController.php`: plan, date, successor and message for the caller's own open plan, `404` otherwise
- [ ] T036 [P] [US1] Create the typed client and shared types in `apps/offboarding/src/services/api.ts` and `apps/offboarding/src/types.ts`
- [ ] T037 [US1] Build `apps/offboarding/src/components/PlanDialog.vue` and `PlanDialog.spec.ts`: date, time, successor with *Me* first, message, warnings, existing-plan confirmation, immediate-cutoff confirmation, note that devices with an app password are wiped (R11); usable by keyboard
- [ ] T038 [US1] Register **Start offboarding** through `OCA.Settings.UserList.registerAction()` in `apps/offboarding/src/accounts-action.ts`, loaded by `apps/offboarding/lib/Listener/LoadAccountsScriptListener.php` on `BeforeTemplateRenderedEvent`; hidden when the caller may not plan (R21)
- [ ] T039 [P] [US1] Build `apps/offboarding/src/settings-admin.ts` and `apps/offboarding/src/views/AdminSettings.vue` with a spec: the four settings and the list of plans with status
- [ ] T040 [P] [US1] Build `apps/offboarding/src/settings-personal.ts` and `apps/offboarding/src/views/MyOffboarding.vue` with a spec: date, successor and message
- [ ] T041 [US1] Add the entries `accounts-action`, `settings-admin` and `settings-personal` to `vite.config.ts`
- [ ] T042 [US1] Write `tests/playwright/e2e/offboarding/plan.spec.ts`: quickstart scenario 1 in the browser, with the dialog operated by keyboard only once

**Checkpoint**: Plans can be made, changed, cancelled and seen by the right people. Nothing happens at cutoff yet, so the app stays disabled by default

---

## Phase 4: User Story 3 - Leaver keeps personal things personal (Priority: P1)

**Goal**: The leaver marks folders as Personal, downloads them, adds notes, and decides when the preview opens.

**Independent Test**: Mark top-level and nested folders Personal; check that the plan shows others only a count and size, and that only the leaver gets the ZIP. Hiding in the preview is tested in US4, deletion in US2.

This phase precedes US2 (also P1) because the cutoff deletes and skips what `PersonalScope` defines here.

### Tests for User Story 3

- [ ] T043 [P] [US3] Write `apps/offboarding/tests/Files/PersonalScopeTest.php` (group `DB`): nested marks counted once, renamed and moved folder, items moved in and out, marked folder in *Deleted files*, deleted item from a former path, deleted item with unknown origin withheld, copy of a file deleted from someone else's share withheld (R6)
- [ ] T044 [P] [US3] Write `apps/offboarding/tests/Service/PersonalServiceTest.php`: only the leaver, only before cutoff; Files root, files, received shares, team folders and external storage refused; `sharesEnding` correct
- [ ] T045 [P] [US3] Write `apps/offboarding/tests/Service/NoteServiceTest.php`: length limit, plain text, own folders only, hidden while inside a Personal folder
- [ ] T046 [P] [US3] Write `apps/offboarding/tests/Controller/MeControllerTest.php`: ZIP contains all outermost Personal folders and no mounted shares; refused for everyone else and after cutoff has started

### Implementation for User Story 3

- [ ] T047 [US3] Create the migration `apps/offboarding/lib/Migration/Version1000Date20261229100000.php` and the entities with repositories `PersonalMark.php`, `PersonalPath.php` and `Note.php` in `apps/offboarding/lib/Db/`. Fields, each defined in data-model.md:
  - `offboarding_personal.plan_id`, `offboarding_personal.file_id`, `offboarding_personal.created_at`
  - `offboarding_personal_paths.personal_id`, `offboarding_personal_paths.path`, `offboarding_personal_paths.valid_from`, `offboarding_personal_paths.valid_until`
  - `offboarding_notes.plan_id`, `offboarding_notes.file_id`, `offboarding_notes.text`, `offboarding_notes.updated_at`
- [ ] T048 [US3] Implement `apps/offboarding/lib/Files/PersonalScope.php`: resolves marks to paths from the database on every request, and answers for a path or file id in files, versions and deleted files whether it is work, personal or withheld (R6). It must work when `files_trashbin` or `files_versions` is disabled
- [ ] T049 [US3] Implement `apps/offboarding/lib/Listener/NodeListener.php` with `apps/offboarding/tests/Listener/NodeListenerTest.php`: record former paths when a marked folder or one of its parents is renamed or moved
- [ ] T050 [US3] Implement `apps/offboarding/lib/Service/PersonalService.php`: mark, unmark, list, count and size, shares that would end, withheld deleted items; writes are conditional on the plan status so that nothing is marked after the claim
- [ ] T051 [P] [US3] Implement `apps/offboarding/lib/Service/NoteService.php`: write as leaver, read as leaver or successor
- [ ] T052 [US3] Extend `apps/offboarding/lib/Service/PlanService.php`: confirm set-aside (opens the preview early), count and size in plan details by role, deletion of marks, paths and notes on cancellation; cover it in `apps/offboarding/tests/Service/PlanServiceTest.php`
- [ ] T053 [US3] Create `apps/offboarding/lib/BackgroundJob/DispatchJob.php` (R3) with `apps/offboarding/tests/BackgroundJob/DispatchJobTest.php`: move due plans to `in_handover`, and send the leaver one reminder 3 days before cutoff; if less time remains when the plan is saved, `PlanService` sends it at once. Register it in `apps/offboarding/appinfo/info.xml`
- [ ] T054 [US3] Complete `apps/offboarding/lib/Controller/MeController.php` with the summary, marks, confirmation and notes in `contracts/ocs-api.md`, and the ZIP streamed with `OC\Streamer` (R19)
- [ ] T055 [US3] Extend `apps/offboarding/src/views/MyOffboarding.vue` and its spec: summary, when the preview opens, what the successor will see, marks with size, ZIP download with the deletion warning, notes, withheld deleted items with a link to *Deleted files*, confirmation button (FR-018, FR-020)
- [ ] T056 [US3] Add the actions *Mark as Personal*, *Remove Personal mark* and *Handover note* in `apps/offboarding/src/files-init.ts` and `apps/offboarding/src/files_actions/` with specs, warning when shares will end; load them for a leaver with an open plan through `apps/offboarding/lib/Listener/LoadFilesScriptListener.php`, and add the entry to `vite.config.ts`
- [ ] T057 [US3] Write `tests/playwright/e2e/offboarding/personal.spec.ts`: quickstart scenario 2, steps 1–3

**Checkpoint**: Personal folders can be set aside, and `PersonalScope` is the single definition of what is personal

---

## Phase 5: User Story 2 - Cutoff hands everything over (Priority: P1)

**Goal**: At the cutoff time access ends, Personal folders are deleted, files and shares pass to the successor, the out-of-office reply is set and a report is sent.

**Independent Test**: Give an account files and every kind of share, let its plan reach cutoff; check access, files, links and report. Roles are added in US6; until then the runner records step `roles` as `skipped`.

### Tests for User Story 2

- [ ] T058 [P] [US2] Write `apps/offboarding/tests/Cutoff/CutoffRunnerTest.php`: order of steps, disabling of all due plans before any transfer, one claim per plan, superseded run token stops at the next write, heartbeat older than 2 hours becomes `failed` with `interrupted`, unregistered step recorded as `skipped`, partial failure never reported as success
- [ ] T059 [P] [US2] Write `apps/offboarding/tests/Cutoff/Step/DisableStepTest.php`: sessions and remembered sign-ins ended, app passwords marked for wipe and unusable, tokens already marked are kept, repeat is harmless (R11)
- [ ] T060 [P] [US2] Write `apps/offboarding/tests/Cutoff/Step/PrecheckStepTest.php`: disabled or deleted successor, too little space for the non-personal size, untransferable encryption; nothing deleted or moved in any of these cases
- [ ] T061 [P] [US2] Write `apps/offboarding/tests/Cutoff/Step/DeletePersonalStepTest.php` (group `DB`): folder, versions, deleted items, shares, notes and thumbnails gone and nothing in *Deleted files*; a received share mounted inside the folder survives; remaining cache entries fail the step; repeat is harmless
- [ ] T062 [P] [US2] Write `apps/offboarding/tests/Cutoff/Step/TransferFilesStepTest.php` (group `DB`): interruption before, during and after each item; every file present once; versions kept; existing folder name; two leavers with the same display name; successor's own files unchanged
- [ ] T063 [P] [US2] Write `apps/offboarding/tests/Cutoff/Step/OutgoingSharesStepTest.php` (group `DB`): every row of the table in R9, with stricter sharing policies set after the shares were created; token, password, expiry date and permissions unchanged
- [ ] T064 [P] [US2] Write `apps/offboarding/tests/Cutoff/Step/IncomingSharesStepTest.php` and `apps/offboarding/tests/Service/ReshareServiceTest.php`: one notification per sharer, group shares left alone, permissions reduced to what the sharer still holds, other callers refused, repeat is harmless
- [ ] T065 [P] [US2] Write `apps/offboarding/tests/Cutoff/RetryTest.php` (group `DB`): fail each of the nine steps once, retry, and compare the end state with a run that did not fail

### Implementation for User Story 2

- [ ] T066 [US2] Create the migration `apps/offboarding/lib/Migration/Version1000Date20261230100000.php` and `TransferItem.php` with its repository in `apps/offboarding/lib/Db/`. Fields, each defined in data-model.md: `offboarding_transfer_items.plan_id`, `offboarding_transfer_items.kind`, `offboarding_transfer_items.ref`, `offboarding_transfer_items.file_id`, `offboarding_transfer_items.relative_path`, `offboarding_transfer_items.other_uid`, `offboarding_transfer_items.permissions`, `offboarding_transfer_items.state`, `offboarding_transfer_items.error_code`
- [ ] T067 [P] [US2] Create `CutoffStartedEvent.php` and `CutoffCompletedEvent.php` in `apps/offboarding/lib/Event/` as in `contracts/events-and-cli.md`
- [ ] T068 [US2] Implement `apps/offboarding/lib/Cutoff/ICutoffStep.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php`: claim, run token, heartbeat, start at the first unfinished step, repeat of `precheck` until files are transferred, step results, audit, failure notices to instance and offboarding admins that say links do not work until a retry (R3, R9)
- [ ] T069 [US2] Extend `apps/offboarding/lib/BackgroundJob/DispatchJob.php` to claim all due plans, run `disable` for all of them, queue one `apps/offboarding/lib/BackgroundJob/RunCutoffJob.php` per plan and fail interrupted runs
- [ ] T070 [P] [US2] Implement `apps/offboarding/lib/Cutoff/Step/DisableStep.php` (R11)
- [ ] T071 [P] [US2] Implement `apps/offboarding/lib/Cutoff/Step/PrecheckStep.php` with `PrecheckService`
- [ ] T072 [P] [US2] Implement `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php` on the home storage with trash paused, confirming that nothing is left, and storing only count and size (R12)
- [ ] T073 [US2] Implement `apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php`: record all shares first, create the target folder and store its id, move item by item, update note file ids if they changed (R8)
- [ ] T074 [US2] Implement `apps/offboarding/lib/Cutoff/Step/OutgoingSharesStep.php`: read shares with `onlyValid: false`, update through the provider, dispatch `ShareTransferredEvent`, tell owners of re-shared items (R9)
- [ ] T075 [US2] Implement `apps/offboarding/lib/Cutoff/Step/IncomingSharesStep.php`, `apps/offboarding/lib/Service/ReshareService.php` and `apps/offboarding/lib/Controller/ReshareOfferController.php` with the one-click notification action (R10); the route takes `{planId}` as in `contracts/ocs-api.md`
- [ ] T076 [P] [US2] Implement `apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php` with `apps/offboarding/tests/Cutoff/Step/OutOfOfficeStepTest.php`: leaver's time zone, last day `2099-12-31`, 100-character status (R14)
- [ ] T077 [US2] Implement `apps/offboarding/lib/Service/ReportService.php` and `apps/offboarding/lib/Cutoff/Step/ReportStep.php` with `apps/offboarding/tests/Service/ReportServiceTest.php`: snapshot stored in `offboarding_plans.report` (data-model.md) before sending; content of FR-043; for HR plans the offboarding admins get the creator's copy; no Personal names
- [ ] T078 [US2] Extend `apps/offboarding/lib/Service/NotifyService.php` and `apps/offboarding/lib/Notification/Notifier.php`: failure, report, re-share offer, re-shared item now with its owner
- [ ] T079 [US2] Add retry (with optional new successor) and report to `apps/offboarding/lib/Service/PlanService.php` and `apps/offboarding/lib/Controller/PlanController.php`
- [ ] T080 [P] [US2] Implement `ListPlans.php` and `Retry.php` in `apps/offboarding/lib/Command/` with tests in `apps/offboarding/tests/Command/`, and register them in `apps/offboarding/appinfo/info.xml`; output and exit codes as in `contracts/events-and-cli.md`
- [ ] T081 [US2] Add `jspdf` to `package.json` and `package-lock.json` after checking version and licence on the npm registry
- [ ] T082 [US2] Build `apps/offboarding/src/report.ts`, `apps/offboarding/src/views/HandoverReport.vue` and `apps/offboarding/src/services/reportPdf.ts` with specs, served by `apps/offboarding/lib/Controller/ReportPageController.php`: accounts printed as "Name (user id)", `NotoSans-Regular.ttf` embedded (R18); add the entry to `vite.config.ts`
- [ ] T083 [US2] Add step progress, failure reason and *Retry* with optional successor to `apps/offboarding/src/views/AdminSettings.vue` and its spec
- [ ] T084 [US2] Extend `build/integration/features/offboarding.feature` and `OffboardingContext.php`: sign-in and app password refused after cutoff, wipe still delivered, links and passwords unchanged, retry after a quota failure
- [ ] T085 [US2] Write `tests/playwright/e2e/offboarding/cutoff.spec.ts`: quickstart scenario 3 without roles, and scenario 4 steps 1–2

**Checkpoint**: An offboarding runs from plan to report. With US1 and US3 this is the complete P1 scope

---

## Phase 6: User Story 6 - Team roles continue (Priority: P2)

**Goal**: The successor takes over the leaver's groups and group-admin assignments, limited to the planner's authority.

**Independent Test**: Run cutoffs planned by a team lead, an offboarding admin and an instance admin for the same mix of groups and compare the roles granted.

This phase follows slice 6 of plan.md, which completes the cutoff before the preview.

### Tests for User Story 6

- [ ] T086 [P] [US6] Write `apps/offboarding/tests/Service/RoleHandoverServiceTest.php`: matrix of authority type × kind of role; authority lost, disabled or widened later; connector not Live; admin and delegated groups excluded also after confirmation; unchangeable groups; existing roles skipped; confirmation before and after cutoff; confirmations void after a new successor
- [ ] T087 [P] [US6] Write `apps/offboarding/tests/Cutoff/Step/RolesStepTest.php`: memberships recomputed at cutoff with decisions kept, repeat grants nothing twice, leaver keeps their memberships

### Implementation for User Story 6

- [ ] T088 [US6] Create the migration `apps/offboarding/lib/Migration/Version1000Date20261231100000.php`, the enum `apps/offboarding/lib/Enum/RoleOutcome.php` and `RoleItem.php` with its repository in `apps/offboarding/lib/Db/`. Fields, each defined in data-model.md: `offboarding_roles.plan_id`, `offboarding_roles.kind`, `offboarding_roles.group_id`, `offboarding_roles.outcome`, `offboarding_roles.decided_by`, `offboarding_roles.decided_at`
- [ ] T089 [US6] Implement `apps/offboarding/lib/Service/RoleHandoverService.php`: compute, cap at the stored authority, confirm, decline, grant (R13)
- [ ] T090 [US6] Implement `apps/offboarding/lib/Cutoff/Step/RolesStep.php` and register it with the runner in `apps/offboarding/lib/AppInfo/Application.php`; extend `apps/offboarding/tests/Cutoff/RetryTest.php` to compare roles
- [ ] T091 [US6] Extend `apps/offboarding/lib/Service/PlanService.php`, `apps/offboarding/lib/Controller/PlanController.php` and `apps/offboarding/lib/Service/ReportService.php`: roles in plan details and report, `PUT /plans/{id}/roles/{roleId}`, recompute when the successor changes
- [ ] T092 [P] [US6] Implement `apps/offboarding/lib/Listener/GroupListener.php` with a test in `apps/offboarding/tests/Listener/GroupListenerTest.php`: a deleted group removes its rows from open plans
- [ ] T093 [US6] Show roles with *Confirm* and *Decline* in `apps/offboarding/src/components/RoleList.vue` with a spec, used in `AdminSettings.vue` and `HandoverReport.vue` in `apps/offboarding/src/views/`
- [ ] T094 [US6] Write `tests/playwright/e2e/offboarding/roles.spec.ts`: `ana` joins `sales-north`; `finance` and `bids` await confirmation and are granted when confirmed

**Checkpoint**: All nine cutoff steps are active

---

## Phase 7: User Story 4 - Successor previews the handover (Priority: P2)

**Goal**: A read-only **Handover from \<leaver\>** in the successor's Files, without anything personal, that can be shared with helpers.

**Independent Test**: Open the preview as successor, attempt every read and write operation, then change the successor and check access ends.

**⚠️ Release rule**: T005, T101, T102 and T103 must be in place before T104 is registered. They ship together.

### Tests for User Story 4

- [ ] T095 [P] [US4] Write `apps/offboarding/tests/Files/PreviewRoutesTest.php` (group `DB`), one parametrised test over every route in `contracts/files-preview.md`: path, file id, search, recent files, thumbnails, versions, ZIP, comments, tags, AI tasks, direct download. Personal, withheld and excluded items look like missing ones, for successor and helper
- [ ] T096 [P] [US4] Write `apps/offboarding/tests/Files/PersonalFilterCacheTest.php`: every method listed in R5, with renamed, nested and newly marked folders
- [ ] T097 [P] [US4] Write `apps/offboarding/tests/Files/PreviewVersionBackendTest.php`: opening versions in the preview leaves the leaver's version records and labels intact; rollback, delete and metadata changes refused
- [ ] T098 [P] [US4] Write `apps/offboarding/tests/Files/PreviewMountProviderTest.php`: mounts only while `in_handover` and for the current successor; name collisions; keys, uploads, received shares and external storage absent; one query per setup; successor's quota unaffected, also with `quota_include_external_storage`
- [ ] T099 [P] [US4] Write `apps/offboarding/tests/Service/GrantServiceTest.php`: helper rules, existing sharing restrictions, parent of a Personal folder, end on cancellation, new successor or new mark

### Implementation for User Story 4

- [ ] T100 [US4] Create the migration `apps/offboarding/lib/Migration/Version1000Date20270104100000.php` and `Grant.php` with its repository in `apps/offboarding/lib/Db/`. Fields, each defined in data-model.md: `offboarding_grants.plan_id`, `offboarding_grants.file_id`, `offboarding_grants.helper_uid`, `offboarding_grants.granted_by`, `offboarding_grants.share_id`, `offboarding_grants.created_at`
- [ ] T101 [P] [US4] Implement `PreviewStorage.php` and `PersonalFilterStorage.php` in `apps/offboarding/lib/Files/`: jail, filter by `PersonalScope`, permissions limited to read, no share permission (R5)
- [ ] T102 [P] [US4] Implement `apps/offboarding/lib/Files/PersonalFilterCache.php` with all overrides listed in R5
- [ ] T103 [US4] Implement `apps/offboarding/lib/Files/PreviewVersionBackend.php` and register it for `PreviewStorage` under `<versions>` in `apps/offboarding/appinfo/info.xml`
- [ ] T104 [US4] Implement `apps/offboarding/lib/Files/PreviewMountProvider.php` for the three successor mounts, and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [ ] T105 [US4] Implement `apps/offboarding/lib/Service/GrantService.php` and `apps/offboarding/lib/Controller/GrantController.php`, and add the helper mounts to `PreviewMountProvider.php` (R7)
- [ ] T106 [US4] Extend `PlanService.php` and `PersonalService.php` in `apps/offboarding/lib/Service/`, `apps/offboarding/lib/Cutoff/CutoffRunner.php` and `apps/offboarding/lib/Listener/UserListener.php`: remove grants when the plan is cancelled, the successor changes, the item becomes personal or the helper is deleted; send `InvalidateMountCacheEvent` to everyone affected, also when the preview opens and at the claim
- [ ] T107 [US4] Convert grants to read-only shares by the successor in `apps/offboarding/lib/Cutoff/Step/OutgoingSharesStep.php`, recorded in `offboarding_transfer_items` and `offboarding_grants.share_id` (data-model.md); cover it in `OutgoingSharesStepTest.php` and `RetryTest.php`
- [ ] T108 [US4] Notify the successor when the preview opens, in `apps/offboarding/lib/Service/NotifyService.php`, and set `offboarding_plans.preview_first_opened_at` (data-model.md) once when the successor first lists it, in `apps/offboarding/lib/Files/PreviewStorage.php`
- [ ] T109 [US4] Implement `apps/offboarding/lib/Controller/NoteController.php` (`GET /notes/{fileId}`) for preview and transferred folder, with a test in `apps/offboarding/tests/Controller/NoteControllerTest.php`
- [ ] T110 [US4] Build the sidebar tab with note and helpers in `apps/offboarding/src/files-sidebar.ts` and `apps/offboarding/src/components/HandoverTab.vue` with a spec; add the entry to `vite.config.ts` and load it in `apps/offboarding/lib/Listener/LoadFilesScriptListener.php`
- [ ] T111 [US4] Extend `build/integration/features/offboarding.feature` and `OffboardingContext.php`: every row of the request table in `contracts/files-preview.md` over WebDAV, `oc:permissions`, and shares refused through the sharing API
- [ ] T112 [US4] Write `tests/playwright/e2e/offboarding/preview.spec.ts`: quickstart scenario 2, steps 4–7, and the preview replaced by the transferred folder after cutoff

**Checkpoint**: The successor can look and ask while the leaver is still there

---

## Phase 8: User Story 5 - HR system drives plans (Priority: P2)

**Goal**: Signed HR events create, move and cancel plans, and the HR system receives status updates.

**Independent Test**: Use a scripted HR sender to go from sample payload through a signed pilot leaver to live operation, including forged, replayed and unmatched events.

### Tests for User Story 5

- [ ] T113 [P] [US5] Write `apps/offboarding/tests/Hr/SignatureVerifierTest.php`: test vector in `contracts/hr-api.md`, changed body, changed timestamp, 300 and 301 seconds in both directions, `GET` signing with encoded event ids and subfolder installations
- [ ] T114 [P] [US5] Write `apps/offboarding/tests/Hr/AccountMatcherTest.php`: address the holder can change, address managed by the organisation, verified and unverified additional address, two matches, disabled successor, upper and lower case (R16)
- [ ] T115 [P] [US5] Write `apps/offboarding/tests/Hr/EventProcessorTest.php` (group `DB`): the effect table and order of checks in `contracts/hr-api.md`, duplicate after log trimming, simultaneous duplicates, unmatched event redelivered, held event released, capture never touches plans or accounts
- [ ] T116 [P] [US5] Write `CallbackClientTest.php` and `DestinationPolicyTest.php` in `apps/offboarding/tests/Hr/`: redirects checked at each hop, at most 3; local address with and without flag, also when `allow_local_remote_servers` is on; `http` refused by default; unapproved event address falls back to the default and is logged; 2 KB limit; retry schedule of FR-059
- [ ] T117 [P] [US5] Create `build/integration/features/offboarding-hr.feature` with steps in `OffboardingContext.php`: quickstart scenario 5, with identical `401` answers for unknown, deleted, paused with a wrong signature, and badly signed

### Implementation for User Story 5, slice 8: connectors, events, polling

- [ ] T118 [US5] Create the migration `apps/offboarding/lib/Migration/Version1000Date20270105100000.php`, the enums `ConnectorState.php`, `EventType.php` and `EventResult.php` in `apps/offboarding/lib/Enum/`, and `Connector.php`, `HrEvent.php`, `HrEventId.php` and `Sample.php` with repositories in `apps/offboarding/lib/Db/`. Fields, each defined in data-model.md:
  - `offboarding_connectors.public_id`, `offboarding_connectors.name`, `offboarding_connectors.product`, `offboarding_connectors.state`, `offboarding_connectors.paused`, `offboarding_connectors.secret`, `offboarding_connectors.mapping`, `offboarding_connectors.default_callback_url`, `offboarding_connectors.capture_until`, `offboarding_connectors.created_by`, `offboarding_connectors.created_at`, `offboarding_connectors.updated_at`
  - `offboarding_events.connector_id`, `offboarding_events.event_id`, `offboarding_events.type`, `offboarding_events.payload`, `offboarding_events.signature_ok`, `offboarding_events.result`, `offboarding_events.reason`, `offboarding_events.plan_id`, `offboarding_events.callback_url`, `offboarding_events.is_test`, `offboarding_events.signed_at`, `offboarding_events.received_at`, `offboarding_events.released_by`
  - `offboarding_event_ids.connector_id`, `offboarding_event_ids.event_hash`, `offboarding_event_ids.created_at`
  - `offboarding_samples.connector_id`, `offboarding_samples.payload`, `offboarding_samples.received_at`
- [ ] T119 [P] [US5] Implement `apps/offboarding/lib/Hr/SignatureVerifier.php` with a dummy computation for unknown connectors (R15)
- [ ] T120 [P] [US5] Implement `apps/offboarding/lib/Hr/FieldMapper.php` with `apps/offboarding/tests/Hr/FieldMapperTest.php`: dotted paths, identity default, validation per event type as in `contracts/hr-api.md`
- [ ] T121 [P] [US5] Implement `apps/offboarding/lib/Hr/AccountMatcher.php`, including the number of accounts that can be matched (R16)
- [ ] T122 [US5] Implement `apps/offboarding/lib/Service/ConnectorService.php` with `apps/offboarding/tests/Service/ConnectorServiceTest.php`: create, edit, pause, resume, delete, rotate, capture, samples; secret returned only on creation and rotation; Live never returns to Setup; audit entries
- [ ] T123 [US5] Implement `apps/offboarding/lib/Hr/EventProcessor.php` in the order of checks in `contracts/hr-api.md`, applying events through `PlanService` with a connector actor; notify offboarding admins about unmatched events and instance admins about held ones; trim the log
- [ ] T124 [US5] Implement `apps/offboarding/lib/Controller/HrEventController.php`: submit and poll, raw body read before parsing, 64 KB limit, `#[AnonRateLimit]` and `ILimiter` per connector, uniform refusals
- [ ] T125 [US5] Implement `apps/offboarding/lib/Controller/ConnectorController.php`: connectors, capture, samples, delivery log and release as in the administration table of `contracts/ocs-api.md`
- [ ] T126 [US5] Extend `apps/offboarding/lib/BackgroundJob/DispatchJob.php` and its test: process events left as `received` after a crash, end captures and delete samples one day later
- [ ] T127 [P] [US5] Implement `apps/offboarding/lib/Command/ConnectorList.php` with a test in `apps/offboarding/tests/Command/`, and register it in `apps/offboarding/appinfo/info.xml`; the secret never appears
- [ ] T128 [US5] Build the connector list, setup, mapping from samples, one-time secret, matchable accounts and delivery log in `apps/offboarding/src/components/connectors/` with specs, shown in `apps/offboarding/src/views/AdminSettings.vue`; show *From HR (\<product\>)* on plans

### Implementation for User Story 5, slice 9: callbacks and destinations

- [ ] T129 [US5] Create the migration `apps/offboarding/lib/Migration/Version1000Date20270106100000.php` and `Destination.php` and `Callback.php` with repositories in `apps/offboarding/lib/Db/`. Fields, each defined in data-model.md:
  - `offboarding_destinations.connector_id`, `offboarding_destinations.origin`, `offboarding_destinations.path_prefix`, `offboarding_destinations.allow_local`, `offboarding_destinations.allow_http`, `offboarding_destinations.approved_by`, `offboarding_destinations.approved_at`
  - `offboarding_callbacks.event_row_id`, `offboarding_callbacks.plan_id`, `offboarding_callbacks.url`, `offboarding_callbacks.body`, `offboarding_callbacks.state`, `offboarding_callbacks.attempts`, `offboarding_callbacks.next_attempt_at`, `offboarding_callbacks.expires_at`, `offboarding_callbacks.last_attempt_at`, `offboarding_callbacks.response_status`, `offboarding_callbacks.response_excerpt`
- [ ] T130 [US5] Implement `apps/offboarding/lib/Hr/DestinationPolicy.php` and the destination methods of `ConnectorService.php` and `ConnectorController.php`; `allow_local` and `allow_http` only for instance admins, checked in the service
- [ ] T131 [US5] Implement `apps/offboarding/lib/Hr/CallbackClient.php`: signed `POST`, own redirect handling, address checks (R17)
- [ ] T132 [US5] Implement `apps/offboarding/lib/Listener/PlanStatusListener.php` with a test in `apps/offboarding/tests/Listener/PlanStatusListenerTest.php`: queue a callback on `PlanStatusChangedEvent`; queue one from `EventProcessor.php` for `unmatched` and `ignored`
- [ ] T133 [US5] Implement `apps/offboarding/lib/BackgroundJob/CallbackJob.php` with a test in `apps/offboarding/tests/BackgroundJob/CallbackJobTest.php`, and register it in `apps/offboarding/appinfo/info.xml`; add the last attempt to the poll answer and delivery log
- [ ] T134 [US5] Implement *Send test event* in `apps/offboarding/lib/Service/ConnectorService.php` and `apps/offboarding/lib/Controller/ConnectorController.php` with tests: no account, plan, event id or connector state is affected
- [ ] T135 [US5] Add destinations, default callback address, callback results and *Send test event* to `apps/offboarding/src/components/connectors/` with specs
- [ ] T136 [US5] Write `tests/playwright/e2e/offboarding/connector.spec.ts`: create a connector, map a captured sample, send a signed event, see the connector Live and the plan labelled

**Checkpoint**: HR events and manual plans follow the same rules

---

## Phase 9: User Story 7 - Administrators run and trace the feature (Priority: P3)

**Goal**: Delegated administration, a complete trace of every plan, and aggregate figures.

**Independent Test**: Delegate the section, run a plan that fails once, and reconstruct the full history from audit log and report.

Settings, plan list, retry, report and PDF, delivery log and commands were built in the stories that needed them first.

### Tests for User Story 7

- [ ] T137 [P] [US7] Write `apps/offboarding/tests/AuditTrailTest.php` (group `DB`): a plan that fails once and is retried yields every operation in `contracts/events-and-cli.md` with actor and outcome; no secret, payload or Personal name in audit log, server log, notifications, emails, activity or report
- [ ] T138 [P] [US7] Write `apps/offboarding/tests/Service/TelemetryServiceTest.php`: the five aggregates of FR-048, an instance without plans, no user ids in the result
- [ ] T139 [P] [US7] Create `build/integration/features/offboarding-admin.feature`: a delegated member manages plans and connectors, is refused for administrator leavers, the set-aside window, local destinations and held events, and has no other administration rights

### Implementation for User Story 7

- [ ] T140 [P] [US7] Implement the activity provider, setting and listener in `apps/offboarding/lib/Activity/` with tests in `apps/offboarding/tests/Activity/`, for the entries in `contracts/events-and-cli.md`, and register them in `apps/offboarding/appinfo/info.xml` and `apps/offboarding/lib/AppInfo/Application.php`
- [ ] T141 [P] [US7] Implement `apps/offboarding/lib/Service/TelemetryService.php` with `getAggregates()` (R20)
- [ ] T142 [US7] Complete the plan list in `apps/offboarding/src/views/AdminSettings.vue` with its spec: status filter, paging, failed plans first, links to report and roles
- [ ] T143 [US7] Close the gaps found by T137 and T139 in `apps/offboarding/lib/`
- [ ] T144 [US7] Write `tests/playwright/e2e/offboarding/administration.spec.ts`: quickstart scenario 6, step 1, and the PDF download of a report

**Checkpoint**: All stories work on their own and together

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks over the whole feature, then enabling it

- [ ] T145 [P] Write `apps/offboarding/tests/LargeHandoverTest.php` (group `SLOWDB`): many files, thousands of shares and several cutoffs at the same minute; access ends for all of them before the first transfer, and memory stays bounded
- [ ] T146 [P] Regenerate `apps/offboarding/openapi.json` and `openapi.json` with `composer run openapi`, and compare the result with `contracts/ocs-api.md` and `contracts/hr-api.md`
- [ ] T147 [P] Complete the description in `apps/offboarding/appinfo/info.xml`: remote wipe of devices with an app password, email matching and `allow_user_to_change_email`, cron, unmarked private files at immediate terminations
- [ ] T148 Review `apps/offboarding/lib/` against FR-009, FR-015, FR-053 and FR-058, and fix what is found. Report findings in existing server code to the contributor only, never publicly
- [ ] T149 Run `apps/offboarding/tests` on PostgreSQL, MariaDB and Oracle, on object storage as primary storage and with master-key encryption; fix differences and settle every point marked **verify** in `specs/001-offboarding-handover/research.md`
- [ ] T150 Add `offboarding` to `defaultEnabled` in `core/shipped.json`, and update the lists of enabled apps in `build/integration/features/provisioning-v1.feature`
- [ ] T151 Run all automated checks in `specs/001-offboarding-handover/quickstart.md`, and rebuild `dist/` with `npm run build`; `git status` shows no uncommitted generated files afterwards
- [ ] T152 Run scenarios 1–6 in `specs/001-offboarding-handover/quickstart.md` on a live instance and note deviations for the contributor

---

## Dependencies & Execution Order

### Phases

```text
Setup ─► Foundational ─► US1 ─┬─► US3 ─► US2 ─► US6 ─► US4 ─┐
                              └─► US5 ──────────────────────┴─► US7 ─► Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | – |
| US3 (P1) | US1 | marks belong to a plan |
| US2 (P1) | US1, US3 | the cutoff deletes and skips what `PersonalScope` defines |
| US6 (P2) | US2 | roles are step 7 of the run |
| US4 (P2) | T005, US3, US2, US6 | hides personal items; grants become shares at cutoff. US6 is needed only for the order of slices, not technically |
| US5 (P2) | US1 | uses `PlanService`; T126 also needs T053, and callbacks for cutoff results need US2 |
| US7 (P3) | all others | checks the complete trace |

The stories are independently testable, but not fully independent: they are stages in the life of one plan.

### Within each story

- Tests first, then migration and entities, services, controllers and jobs, interface, end-to-end tests.
- Tasks that extend the same file run in the order listed. This matters most for `PlanService.php`, `DispatchJob.php`, `NotifyService.php`, `info.xml`, `Application.php`, `vite.config.ts` and `AdminSettings.vue`.

### Before every pull request

Run `bash build/autoloaderchecker.sh`, `composer run cs:check`, `composer run psalm`, `composer run openapi`, `npm run lint`, `npm run build` and the tests of the changed part, and commit generated files.

### Pull requests

| Slice in plan.md | Tasks |
|---|---|
| 1 | T004–T005 |
| 2 | T006–T007 |
| 3 | T001–T003, T008–T042; split into core, API and interface |
| 4 | T043–T057 |
| 5 | T058–T062, T065, T066–T073, T079 (retry), T080, T083, with the failure notice from T078 |
| 6 | the remaining tasks of US2, and T086–T094; split into shares, report and roles |
| 7 | T095–T112 |
| 8 | T113–T115, T117, T118–T128 |
| 9 | T116, T129–T136 |
| 10 | T137–T152 |

### Requirements

| Requirements | Main tasks |
|---|---|
| FR-001 to FR-005 | T011, T013, T029 |
| FR-006 to FR-009 | T016, T018, T032, T025 |
| FR-010 to FR-012 | T029, T027, T035, T040 |
| FR-013 | T007, T028, T030 |
| FR-014 to FR-016 | T048, T049, T050, T106 |
| FR-017 | T072 |
| FR-018 to FR-020 | T051, T053, T054, T055, T109 |
| FR-021 | T052, T053, T108 |
| FR-022 to FR-024 | T101–T104 |
| FR-025 to FR-027 | T105, T106, T107 |
| FR-028 to FR-031 | T068, T069, T071, T065 |
| FR-032 | T070 |
| FR-033 to FR-036 | T073, T074, T075 |
| FR-037 | T076 |
| FR-038 to FR-042 | T089–T093 |
| FR-043, FR-044 | T077, T079, T082 |
| FR-045 | T019, T137 |
| FR-046, FR-048 | T140, T141, and person action 4 |
| FR-047 | T026, T067 |
| FR-049 to FR-056, FR-062 | T118–T124 |
| FR-057 to FR-059 | T129–T133 |
| FR-060, FR-061 | T124, T125, T128, T134 |
| FR-063 | T033, T034, T039, T150 |
| FR-064 | T080, T127 |

---

## Parallel Examples

```text
Foundational:  T004 | T006 | T008 | T009 | T010
US1:           T021–T025 together; then T026 | T027 | T036; later T039 | T040
US3:           T043–T046 together; T051 beside T050
US2:           T058–T065 together; after T068: T070 | T071 | T072 | T076
US6:           T086 | T087; T092 beside T089
US4:           T095–T099 together; T101 | T102
US5:           T113–T117 together; T119 | T120 | T121
US7:           T137 | T138 | T139; T140 | T141
Across:        US5 (slice 8) beside US3 and US2, by a second developer
```

---

## Implementation Strategy

### MVP

US1 is the smallest increment that can be demonstrated: plans can be made and seen. It must not be enabled for real use, because nothing happens at cutoff. The first **usable** increment is US1 + US3 + US2 (slices 1–6 without roles).

### Incremental delivery

1. Setup, Foundational, US1: planning can be demonstrated.
2. US3 and US2: complete manual offboarding. Stop and run quickstart scenarios 1, 3 and 4.
3. US6 and US4: roles and preview. Stop and run scenario 2.
4. US5: HR. Stop and run scenario 5.
5. US7 and Polish: run scenario 6, then enable by default.

plan.md aims to have slices 1–7 on master by 14 January 2027 and the rest before the freeze on 18 February.

---

## Notes

Decisions made while generating these tasks:

- **Order**: US3 comes before US2, and US6 before US4. Priorities are equal within each pair, and this is the slice order in plan.md.
- **Migrations**: one per slice, as plan.md says. R2 mentions a single migration; the later statement in plan.md is followed.
- **Re-share address**: `{planId}` as in `contracts/ocs-api.md`, not `{offerId}` as in R10.
- **Report and PDF** are in US2, because step 9 needs them; US7 verifies them.
- **`PlanStatusChangedEvent`** is an internal addition to the documents. The public events do not cover `failed` or `in_handover`, which callbacks must report.

Open point for `/speckit-analyze`: FR-056 lets a connector cancel a plan it "created or has updated", but `offboarding_plans.connector_id` keeps only the *last* connector. With two connectors on one plan, the first could no longer cancel it. The tasks follow data-model.md.
