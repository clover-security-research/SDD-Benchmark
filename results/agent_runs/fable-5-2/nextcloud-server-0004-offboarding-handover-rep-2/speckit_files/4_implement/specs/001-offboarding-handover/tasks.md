---

description: "Task list for Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's test decision ([research R22](./research.md)) and the repository rules in `AGENTS.md` require tests for every logic change and one negative test per refusal. Test tasks come first in each story and must fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Bundled app inside the server monorepo. All paths are relative to the repository root.
- PHP: `apps/offboarding/lib/`, tests mirror it under `apps/offboarding/tests/`.
- Front end: `apps/offboarding/src/` (Vue 3, TypeScript), component tests next to the component as `*.spec.ts`, built through the root `vite.config.ts`.
- End-to-end: `tests/playwright/e2e/offboarding/`.
- Field constraints are not repeated here. A task that implements a field cites it as `data-model.md` `table.field`; [data-model.md](./data-model.md) is the source for type, length, nullability and allowed values.

## Decisions made while generating these tasks

Nobody was available for questions. These choices were made here and apply to all tasks below.

1. **No ratified constitution.** `.specify/memory/constitution.md` is still the unfilled template. As in plan.md, the binding rules are those of `AGENTS.md`.
2. **Rules for every task** (from `AGENTS.md`, not repeated per task): every new file carries the SPDX header (`AGPL-3.0-or-later`); after adding PHP files run `build/autoloaderchecker.sh`; permission checks run before the operation they guard; no dead code, no process comments; commits use Conventional Commits with scope `offboarding` (or `files` for the transfer service) and the `Assisted-by` trailer; the contributor adds `Signed-off-by` themselves.
3. **Phases follow spec priorities; pull requests follow the plan's delivery slices.** The mapping is in [Delivery slices](#delivery-slices-and-pull-requests). The feature must not be opened as one pull request.
4. **Cutoff steps arrive with their stories.** The runner executes the registered steps in ascending step number. US2 registers steps 1, 3, 4, 7 and 8 (report data only), US3 adds step 2, US5 adds steps 5 and 6, US7 adds delivery of the report. Until US3 is merged the app stays out of `defaultEnabled` (plan, slice 4).
5. **Story 7 is split as in the plan.** Settings, delegation, audit entries, typed events and `occ offboarding:list` are needed by Story 1 and are built in Foundational and US1. US7 holds the report delivery, PDF, activity, statistics, the administrators' plan list and the end-to-end checks of audit and delegation.
6. **Handover notes belong to US4** (plan, slice 5), because they are only useful with the preview.
7. **One migration file** for all eight tables (data-model.md), written in three consecutive tasks.
8. **Work outside this repository is not done by tasks here**: the discussion ticket, the PDF library in `nextcloud/3rdparty` and the statistics category in `survey_client` are prepared for the contributor, who files them.

## Decisions and limits recorded during implementation

Nobody was available for questions. Details and live results are in [contributor-handoff.md](./contributor-handoff.md) and in the findings section of [research.md](./research.md).

1. **T015**: the administration section is registered as `<admin>`/`<admin-section>`; its settings class implements `IDelegatedSettings`, which makes it delegable. A separate `admin-delegation` entry would list it twice.
2. **Audit operation names** have three parts (`offboarding.cutoff.step_completed`), because `CriticalActionPerformedEvent` enforces `app.entity.action`.
3. **T149**: the PDF renderer is written and was tried against the library outside the repository, but the library is not in `3rdparty`. Until it is, the route answers `501` and the renderer test is skipped.
4. **T026, T049, T073, T101**: the Playwright journeys are written and parse; they were not run, because this environment has no browser set-up. The compiled front end (`dist/`) is not part of the working tree; `npm run build` succeeds.
5. **T151**: Psalm reports nothing in `apps/offboarding` and `OwnershipTransferService.php`, without baseline additions; the commands carry a class-level `DeprecatedInterface` suppression and `PdfRenderer::render()` an `UndefinedClass` one. The OpenAPI generator still warns about list endpoints without a limit, the optional nullable `message` and the report page and PDF routes sharing a controller with the OCS route.
6. **T156**: scenarios 1 to 8 were run through the HTTP API on a live instance, not in the browser. Two faults found there were fixed: the far-future out-of-office end date (step 7) and shares of the leaver with a disabled account (step 4).
7. **T001, T146, T148, T157**: texts are prepared in contributor-handoff.md; nothing was filed, posted or opened.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and registration in the monorepo

- [X] T001 Draft the text of the maintainer discussion ticket (scope, eight delivery slices, the twelve differences from the PRD listed in `specs/001-offboarding-handover/spec.md`, open points of `specs/001-offboarding-handover/research.md`) and hand it to the contributor to open; do not open it yourself
- [X] T002 Create `apps/offboarding/appinfo/info.xml` with id `offboarding`, namespace `Offboarding`, licence, category and Nextcloud 36 dependency, following `apps/files_reminders/appinfo/info.xml`
- [X] T003 Create `apps/offboarding/lib/AppInfo/Application.php` implementing `IBootstrap` with the `APP_ID` constant and empty `register()`/`boot()` bodies that later tasks fill
- [X] T004 [P] Add `apps/offboarding/img/app.svg` and `apps/offboarding/img/app-dark.svg` and cover them in `REUSE.toml`
- [X] T005 [P] Register the app in the monorepo: `!/apps/offboarding` in `.gitignore`, `<directory name="apps/offboarding"/>` in `psalm.xml`, `offboarding` under `shippedApps` (not yet `defaultEnabled`) in `core/shipped.json`
- [X] T006 Run `build/autoloaderchecker.sh` to generate `apps/offboarding/composer/` and commit the generated autoloader

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, the plan record, the single permission decision point, settings and delegation, audit helper

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Create the migration `apps/offboarding/lib/Migration/Version1000Date20261225000000.php` with the tables for plans, steps and ledger, including their indexes, per data-model.md `offboarding_plans.id`, `offboarding_plans.leaver_uid`, `offboarding_plans.open_leaver_uid`, `offboarding_plans.successor_uid`, `offboarding_plans.last_working_day`, `offboarding_plans.cutoff_at`, `offboarding_plans.status`, `offboarding_plans.source`, `offboarding_plans.connector_id`, `offboarding_plans.source_label`, `offboarding_plans.creator_uid`, `offboarding_plans.creator_role`, `offboarding_plans.confirmed_by`, `offboarding_plans.confirmed_at`, `offboarding_plans.message`, `offboarding_plans.personal_confirmed_at`, `offboarding_plans.preview_from`, `offboarding_plans.preview_opened_at`, `offboarding_plans.reminder_sent_at`, `offboarding_plans.hold_reason`, `offboarding_plans.current_step`, `offboarding_plans.handover_groups`, `offboarding_plans.target_folder`, `offboarding_plans.report`, `offboarding_plans.origin_event_id`, `offboarding_plans.created_at`, `offboarding_plans.updated_at`, `offboarding_plans.cutoff_started_at`, `offboarding_plans.completed_at`; `offboarding_steps.id`, `offboarding_steps.plan_id`, `offboarding_steps.step`, `offboarding_steps.status`, `offboarding_steps.attempts`, `offboarding_steps.started_at`, `offboarding_steps.finished_at`, `offboarding_steps.result`, `offboarding_steps.error`; `offboarding_items.id`, `offboarding_items.plan_id`, `offboarding_items.kind`, `offboarding_items.ref`, `offboarding_items.state`, `offboarding_items.data`
- [X] T008 Add the tables for personal markings and notes to `apps/offboarding/lib/Migration/Version1000Date20261225000000.php` per data-model.md `offboarding_personal.id`, `offboarding_personal.plan_id`, `offboarding_personal.file_id`, `offboarding_personal.path`, `offboarding_personal.former_paths`, `offboarding_personal.deleted`, `offboarding_personal.created_at`; `offboarding_notes.id`, `offboarding_notes.plan_id`, `offboarding_notes.file_id`, `offboarding_notes.note`, `offboarding_notes.updated_at`
- [X] T009 Add the tables for connectors, events and callbacks to `apps/offboarding/lib/Migration/Version1000Date20261225000000.php` per data-model.md `offboarding_connectors.id`, `offboarding_connectors.token`, `offboarding_connectors.name`, `offboarding_connectors.product`, `offboarding_connectors.field_mapping`, `offboarding_connectors.secret`, `offboarding_connectors.state`, `offboarding_connectors.resume_state`, `offboarding_connectors.default_callback`, `offboarding_connectors.approved_callbacks`, `offboarding_connectors.creator_uid`, `offboarding_connectors.created_at`, `offboarding_connectors.updated_at`; `offboarding_events.id`, `offboarding_events.connector_id`, `offboarding_events.event_id`, `offboarding_events.dedupe_key`, `offboarding_events.type`, `offboarding_events.payload`, `offboarding_events.signature_result`, `offboarding_events.status`, `offboarding_events.reason`, `offboarding_events.preview`, `offboarding_events.plan_id`, `offboarding_events.applied_by`, `offboarding_events.callback_url`, `offboarding_events.received_at`; `offboarding_callbacks.id`, `offboarding_callbacks.connector_id`, `offboarding_callbacks.event_row_id`, `offboarding_callbacks.plan_id`, `offboarding_callbacks.destination`, `offboarding_callbacks.fallback_used`, `offboarding_callbacks.payload`, `offboarding_callbacks.state`, `offboarding_callbacks.attempts`, `offboarding_callbacks.first_attempt_at`, `offboarding_callbacks.last_attempt_at`, `offboarding_callbacks.next_attempt_at`, `offboarding_callbacks.last_status`, `offboarding_callbacks.last_excerpt`
- [X] T010 [P] Create the exceptions `PlanNotFoundException` (also used for every refusal, FR-011), `PlanLockedException` (cutoff started) and `InvalidInputException` (carries a reason code from contracts/ocs-api.md) in `apps/offboarding/lib/Exception/`
- [X] T011 [P] Create `apps/offboarding/lib/Db/Plan.php` and `apps/offboarding/lib/Db/PlanMapper.php`: status, source and creator-role constants per data-model.md `offboarding_plans.status`, `offboarding_plans.source`, `offboarding_plans.creator_role`; open-plan lookup and upsert on data-model.md `offboarding_plans.open_leaver_uid`; compare-and-set status transition following the "State transitions" of data-model.md; finders for due plans (data-model.md `offboarding_plans.cutoff_at`), by successor and by leaver
- [X] T012 [P] Create `apps/offboarding/lib/Db/Step.php` and `apps/offboarding/lib/Db/StepMapper.php` with step-number and status constants per data-model.md `offboarding_steps.step` and `offboarding_steps.status`
- [X] T013 [P] Create `apps/offboarding/lib/Db/Item.php` and `apps/offboarding/lib/Db/ItemMapper.php` with kind and state constants per data-model.md `offboarding_items.kind` and `offboarding_items.state`, and insert-if-absent on the unique key of data-model.md `offboarding_items.plan_id` with `offboarding_items.kind` and `offboarding_items.ref` (research R6)
- [X] T014 [P] Create `apps/offboarding/lib/Service/SettingsService.php` reading and validating the four options through `IAppConfig` per data-model.md Settings `team_leads_can_start`, `default_cutoff_time`, `preview_head_start_hours`, `ooo_template`, with its test `apps/offboarding/tests/Service/SettingsServiceTest.php`
- [X] T015 Create `apps/offboarding/lib/Settings/Admin.php` (`IDelegatedSettings`) and `apps/offboarding/lib/Settings/AdminSection.php` and register them as `admin-delegation` and `admin-section` in `apps/offboarding/appinfo/info.xml` (research R21, pattern `apps/webhook_listeners`)
- [X] T016 [P] Write `apps/offboarding/tests/Service/PlanAccessServiceTest.php`: one case per role and per refusal of FR-009 to FR-013 (self-offboarding, team lead of another group, administrator-level leaver, setting off, delegated administrator, offboarding administrator, visibility list of FR-012, leaver-only, successor-only, administrator-only actions)
- [X] T017 Implement `apps/offboarding/lib/Service/PlanAccessService.php` as the only place that decides start, view, change, cancel, confirm, retry, role assignment, leaver-only and successor-only actions from the actor's rights at call time (research R2); it also returns the role the actor acts in for data-model.md `offboarding_plans.creator_role`
- [X] T018 [P] Create `apps/offboarding/lib/Service/AuditLogger.php` dispatching `CriticalActionPerformedEvent` with the operation names and parameters of contracts/commands-and-events.md, and its test `apps/offboarding/tests/Service/AuditLoggerTest.php` asserting that no entry can carry a secret, a signature, an event body or a personal folder's name, path or ID
- [X] T019 [P] Create `apps/offboarding/lib/ResponseDefinitions.php` with Psalm types for the plan object, the leaver's view, the connector object and the delivery-log entry of contracts/ocs-api.md
- [X] T020 [P] Write the database test `apps/offboarding/tests/Db/PlanMapperTest.php`: a second open plan for one leaver is impossible, a closed plan frees the leaver, and a compare-and-set transition succeeds for exactly one of two competing callers

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Start and manage an offboarding plan (Priority: P1) 🎯 MVP

**Goal**: An authorised person starts, changes and cancels a plan; leaver and successor are notified and see it; every refusal looks like "not found".

**Independent Test**: As a team lead, start a plan for a member of an administered group, check that leaver and successor are notified and can see it, change the date, then cancel it and confirm nothing happened to the leaver's account (quickstart scenario 1).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T021 [P] [US1] Write `apps/offboarding/tests/Service/PlanServiceTest.php`: default cutoff time in the instance time zone (FR-002), second create updates the open plan (FR-003), successor rules and reason codes (FR-006, scenario 7), successor with an earlier own cutoff refused, plans naming the leaver as successor flagged to their creators, change and cancel refused once the cutoff started (FR-005), `preview_from` computed with the head start (FR-016), a change by an administrator does not count as confirmation
- [X] T022 [P] [US1] Write `apps/offboarding/tests/Controller/PlanControllerTest.php`: identical `404` body for a refused actor, a non-existent account and a non-existent plan; `409` after cutoff start; `422` reason codes; `201` versus `200`; list filtered to visible plans; `message` only for leaver and creator; the access service is called before any plan or account is loaded
- [X] T023 [P] [US1] Write `apps/offboarding/tests/Service/PlanNotifierTest.php`: recipients for created, changed, cancelled, successor named and replaced (FR-007, FR-008, table in contracts/commands-and-events.md), in-app notification still sent when an account has no email address, no duplicate for one ledger key
- [X] T024 [P] [US1] Write `apps/offboarding/tests/Controller/SettingsControllerTest.php` and `apps/offboarding/tests/Command/ListPlansTest.php`: settings readable and writable only through the administrator gate, invalid values refused, list filters `--status` and `--leaver`, JSON output
- [X] T025 [P] [US1] Write the component test `apps/offboarding/src/components/StartOffboardingDialog.spec.ts`: *Me* offered first, date and successor required, server reason shown, optional message limited as in data-model.md `offboarding_plans.message`
- [X] T026 [P] [US1] Write the Playwright journey `tests/playwright/e2e/offboarding/start-plan.spec.ts` covering start, change of date and cancel as a team lead and the leaver's view under *My offboarding*

### Implementation for User Story 1

- [X] T027 [P] [US1] Create `PlanCreatedEvent`, `PlanUpdatedEvent` and `PlanCancelledEvent` in `apps/offboarding/lib/Event/` with the accessors of contracts/commands-and-events.md, implementing `IWebhookCompatibleEvent` (FR-065)
- [X] T028 [US1] Implement `apps/offboarding/lib/Service/PlanNotifier.php` (notification and email per recipient rule, each send recorded as a ledger item of kind `notification`) and `apps/offboarding/lib/Notification/Notifier.php`, and register the notifier in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T029 [US1] Implement `apps/offboarding/lib/Service/PlanService.php`: create-or-update, change, cancel and confirm; validation per the "Validation" rules of data-model.md for `offboarding_plans.leaver_uid`, `offboarding_plans.successor_uid`, `offboarding_plans.last_working_day`, `offboarding_plans.cutoff_at` and `offboarding_plans.message`; sets `offboarding_plans.preview_from`, `offboarding_plans.source`, `offboarding_plans.creator_uid`, `offboarding_plans.creator_role`, `offboarding_plans.confirmed_by` and `offboarding_plans.confirmed_at`; calls `PlanAccessService` first, then `AuditLogger`, `PlanNotifier` and the typed events
- [X] T030 [US1] Implement `apps/offboarding/lib/Controller/PlanController.php` with `GET /plans`, `POST /plans`, `GET /plans/{id}`, `PUT /plans/{id}`, `DELETE /plans/{id}` and `POST /plans/{id}/confirm` as OCS routes with password confirmation and the answers of contracts/ocs-api.md
- [X] T031 [US1] Add `GET /successors` to `apps/offboarding/lib/Controller/PlanController.php`: acting person first, enabled accounts only, limited by the actor's enumeration settings (FR-014, research R21)
- [X] T032 [P] [US1] Implement `apps/offboarding/lib/Controller/LeaverController.php` with `GET /me/plan` (own plan, creator's message, summary of files, shares made and groups); `404` for anyone without an open plan of their own
- [X] T033 [P] [US1] Implement `apps/offboarding/lib/Controller/SettingsController.php` with `GET /settings` and `PUT /settings` behind `#[AuthorizedAdminSetting(settings: Admin::class)]` and password confirmation
- [X] T034 [P] [US1] Implement `apps/offboarding/lib/Listener/UserDeletedListener.php` (deleted leaver cancels the open plan and tells the creator; plans keep the account ID as text) with `apps/offboarding/tests/Listener/UserDeletedListenerTest.php`, and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T035 [US1] Implement `apps/offboarding/lib/Command/ListPlans.php` (`occ offboarding:list`, contracts/commands-and-events.md) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T036 [US1] Create `apps/offboarding/lib/Settings/Personal.php` (*My offboarding*, shown only to an account with an open plan) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T037 [P] [US1] Create the typed API client `apps/offboarding/src/services/api.ts` and the Pinia store `apps/offboarding/src/store/plans.ts`
- [X] T038 [US1] Create `apps/offboarding/src/settings-users.ts` registering the *Start offboarding* account action (only when the server says the actor may start a plan) and `apps/offboarding/src/components/StartOffboardingDialog.vue`; add the entry point to `vite.config.ts`
- [X] T039 [US1] Create `apps/offboarding/src/settings-personal.ts` and `apps/offboarding/src/views/MyOffboarding.vue` (date, successor, message rendered as plain text, summary); add the entry point to `vite.config.ts`
- [X] T040 [US1] Create `apps/offboarding/src/settings-admin.ts` and `apps/offboarding/src/views/AdminSettings.vue` with the four options of FR-061; add the entry point to `vite.config.ts`
- [X] T041 [US1] Generate `apps/offboarding/openapi.json` (with `openapi.json.license`) from the controllers and update the root `openapi.json` with `composer run openapi`

**Checkpoint**: User Story 1 is functional and testable on its own (delivery slice 2)

---

## Phase 4: User Story 2 - Cutoff hands the account over (Priority: P1)

**Goal**: At cutoff time the account is disabled and signed out, files and outgoing shares pass to the successor, out of office is set, progress is recorded, a failed step can be retried without duplicates.

**Independent Test**: Create a plan with a cutoff a few minutes ahead for an account that owns files, a public link and a share with a colleague; after cutoff check the account is disabled, sessions are gone, files are with the successor, the link and the colleague's access still work, and the plan is "completed" (quickstart scenarios 4 and 5).

### Tests for User Story 2 ⚠️

- [X] T042 [P] [US2] Extend `apps/files/tests/Service/OwnershipTransferServiceTest.php`: `transfer()` gives the same result as before for its current callers (FR-067); the three phases can be called one by one; an explicit target name gets a numeric suffix when it exists and never merges into existing content; end-to-end encrypted folders are moved and reported; share failures are returned to the caller
- [X] T043 [P] [US2] Write `apps/offboarding/tests/Cutoff/CutoffPrecheckTest.php`: leaver missing cancels the plan; successor missing, disabled or leaving earlier holds; manual creator disabled or without rights holds unless confirmed; a disabled leaver still proceeds; one notification per hold reason; data-model.md `offboarding_plans.hold_reason` set and cleared
- [X] T044 [P] [US2] Write `apps/offboarding/tests/Cutoff/CutoffRunnerTest.php`: steps run in ascending order and are recorded; a failing step stops the run, sets `failed` and leaves later steps untouched; retry continues from the failed step and raises data-model.md `offboarding_steps.attempts`; completed steps never run again; a stale `running` step is resumed; the account stays disabled when a later step fails (FR-036)
- [X] T045 [P] [US2] Write `apps/offboarding/tests/Cutoff/Step/DisableAccountStepTest.php`: account disabled, wipe requested for registered devices, tokens not marked for wipe invalidated, remember-me tokens deleted, account and group memberships kept
- [X] T046 [P] [US2] Write the database test `apps/offboarding/tests/Cutoff/Step/TransferTest.php` for steps 3 and 4: files land under *Handover from <leaver> (<date>)*; user, group, link, email and federated shares keep token, permissions, password and expiry with the successor as sharer (FR-032); repeating either step after a partial run duplicates nothing (FR-035); a full successor quota fails step 3 visibly
- [X] T047 [P] [US2] Write `apps/offboarding/tests/BackgroundJob/CutoffDispatchJobTest.php` and `apps/offboarding/tests/Cutoff/Step/OutOfOfficeStepTest.php`: only due `in_handover` plans are claimed, each exactly once across overlapping runs; held plans are evaluated again; absence starts at cutoff, names the successor and uses the template
- [X] T048 [P] [US2] Write `apps/offboarding/tests/Command/RetryTest.php` and add retry cases to `apps/offboarding/tests/Controller/PlanControllerTest.php`: only instance and offboarding administrators, exit codes 0, 1 and 2 of contracts/commands-and-events.md, `404` for everyone else
- [X] T049 [P] [US2] Write the Playwright journey `tests/playwright/e2e/offboarding/cutoff.spec.ts`: immediate plan, leaver cannot sign in, successor sees the transferred folder, public link still opens

### Implementation for User Story 2

- [X] T050 [US2] Refactor `apps/files/lib/Service/OwnershipTransferService.php` so that collecting outgoing shares, moving files and restoring shares are public methods composed by `transfer()` exactly as today (research R9)
- [X] T051 [US2] Extend `apps/files/lib/Service/OwnershipTransferService.php` with an explicit target folder name with clash suffix, pass-through of end-to-end encrypted folders with a list returned to the caller, and per-share failures returned instead of only printed
- [X] T052 [P] [US2] Create `CutoffStartedEvent` and `CutoffCompletedEvent` in `apps/offboarding/lib/Event/` (contracts/commands-and-events.md)
- [X] T053 [P] [US2] Implement `apps/offboarding/lib/Cutoff/CutoffPrecheck.php` for the leaver, successor and manual-creator checks of research R5, writing data-model.md `offboarding_plans.hold_reason` and notifying creator and offboarding administrators through `PlanNotifier`
- [X] T054 [US2] Create `apps/offboarding/lib/Cutoff/Step/ICutoffStep.php` and implement `apps/offboarding/lib/Cutoff/CutoffRunner.php`: registered steps in ascending number, one row per step with data-model.md `offboarding_steps.status`, `offboarding_steps.attempts`, `offboarding_steps.started_at`, `offboarding_steps.finished_at`, `offboarding_steps.result` and `offboarding_steps.error`; maintains data-model.md `offboarding_plans.current_step`, `offboarding_plans.cutoff_started_at` and `offboarding_plans.completed_at`; audits each step result; dispatches the cutoff events; clears `offboarding_plans.open_leaver_uid` on completion
- [X] T055 [P] [US2] Implement step 1 in `apps/offboarding/lib/Cutoff/Step/DisableAccountStep.php` (research R7)
- [X] T056 [P] [US2] Implement step 3 in `apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php`: collect outgoing shares into the ledger as kind `out_share`, move the files, store data-model.md `offboarding_plans.target_folder`, record counts, size and end-to-end encrypted folders in the step result
- [X] T057 [P] [US2] Implement step 4 in `apps/offboarding/lib/Cutoff/Step/TransferSharesStep.php`: restore shares from the ledger, skip items already `done`, fail the step when a share could not be restored
- [X] T058 [P] [US2] Implement step 7 in `apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php` through `OCA\DAV\Service\AbsenceService` with the rendered data-model.md Settings `ooo_template` (research R13)
- [X] T059 [P] [US2] Implement the report data builder `apps/offboarding/lib/Report/ReportBuilder.php` and step 8 `apps/offboarding/lib/Cutoff/Step/ReportStep.php`, which stores the "Report" derived view of data-model.md in `offboarding_plans.report` from step results and ledger, with `apps/offboarding/tests/Report/ReportBuilderTest.php` (figures equal the ledger, each item counted once)
- [X] T060 [US2] Implement `apps/offboarding/lib/BackgroundJob/CutoffDispatchJob.php` (300 s, time-sensitive, pre-check, claim by compare-and-set, resume of stale runs) and `apps/offboarding/lib/BackgroundJob/CutoffJob.php` (queued, one per plan); register the dispatcher in `apps/offboarding/appinfo/info.xml` and the steps in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T061 [US2] Extend `apps/offboarding/lib/Service/PlanService.php`: a last working day of today or earlier runs the pre-check and step 1 inside the saving request and queues the rest (FR-004, research R4); add `retry()` that resets the failed step and queues `CutoffJob`
- [X] T062 [US2] Add `POST /plans/{id}/retry` and the `progress` and `holdReason` fields of the plan object to `apps/offboarding/lib/Controller/PlanController.php`
- [X] T063 [US2] Implement `apps/offboarding/lib/Command/Retry.php` (`occ offboarding:retry`) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T064 [US2] Extend `apps/offboarding/lib/Service/PlanNotifier.php` and `apps/offboarding/lib/Notification/Notifier.php` with: cutoff held (creator and administrators), cutoff failed (administrators), immediate cutoff has run (leaver, email only)
- [X] T065 [P] [US2] Add the setup check `apps/offboarding/lib/SetupChecks/PerUserKeyEncryption.php` warning that file transfer at cutoff is unsupported with per-user-key server-side encryption (research R9) and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T066 [US2] Show cutoff progress, hold reason and failure on the plan in `apps/offboarding/src/components/PlanProgress.vue` (with `PlanProgress.spec.ts`) and use it in `apps/offboarding/src/views/MyOffboarding.vue`
- [X] T067 [US2] Regenerate `apps/offboarding/openapi.json` and the root `openapi.json`

**Checkpoint**: User Stories 1 and 2 work together; T042, T050 and T051 form delivery slice 1 and can be merged before anything else

---

## Phase 5: User Story 3 - Leaver keeps personal things personal (Priority: P1)

**Goal**: The leaver marks folders personal, downloads them as one ZIP, is reminded, and at cutoff they are deleted for good; everyone else sees a count and a size only.

**Independent Test**: As a leaver, mark two folders personal, confirm the successor and team lead see only a count and a total size, download the ZIP, run the cutoff and confirm the folders are in neither the successor's files nor any trash or version history (quickstart scenario 2 and scenario 4 step 5).

### Tests for User Story 3 ⚠️

- [X] T068 [P] [US3] Write `apps/offboarding/tests/Service/PersonalFolderServiceTest.php`: only the leaver of an open plan before cutoff start; files, received shares, team folders and external storage refused with the reason codes of contracts/ocs-api.md; nested markings counted once in the size; shares that will end are listed (FR-026); summary exposes count and size only
- [X] T069 [P] [US3] Write `apps/offboarding/tests/Controller/LeaverControllerTest.php`: every `/me/personal` route and the ZIP answer `404` for the successor, the team lead and administrators; `409` once the cutoff started; confirm sets data-model.md `offboarding_plans.personal_confirmed_at` and moves `offboarding_plans.preview_from` forward, never back
- [X] T070 [P] [US3] Write the database test `apps/offboarding/tests/Cutoff/Step/DeletePersonalFoldersStepTest.php`: after the step nothing of a marked folder is left in file cache, storage, deleted files, versions or previews; a folder renamed, moved or deleted by the leaver before cutoff is still purged; shares on items inside end; unmarked data and other mounts are untouched; repeating the step is harmless
- [X] T071 [P] [US3] Write `apps/offboarding/tests/PersonalFolderLeakTest.php`: plan object, notifications, emails, audit entries, typed events, step results and step errors for a plan with markings contain no folder name, path or file ID (FR-027, SC-005)
- [X] T072 [P] [US3] Write `apps/offboarding/tests/Listener/MarkingPathListenerTest.php` and `apps/offboarding/tests/BackgroundJob/ReminderJobTest.php`: rename, move and delete keep data-model.md `offboarding_personal.path`, `offboarding_personal.former_paths` and `offboarding_personal.deleted` current; the reminder goes out once, 3 days before cutoff, to the leaver only
- [X] T073 [P] [US3] Write the Playwright journey `tests/playwright/e2e/offboarding/personal-folders.spec.ts`: mark two folders, the team lead sees "2 personal folders" and a size, ZIP download, folders absent after cutoff

### Implementation for User Story 3

- [X] T074 [P] [US3] Create `apps/offboarding/lib/Db/PersonalFolder.php` and `apps/offboarding/lib/Db/PersonalFolderMapper.php` (unique on data-model.md `offboarding_personal.plan_id` with `offboarding_personal.file_id`)
- [X] T075 [US3] Implement `apps/offboarding/lib/Service/PersonalFolderService.php`: mark, unmark, list for the leaver, confirm, the count-and-size summary used everywhere else, and the list of shares that end at cutoff (research R10)
- [X] T076 [US3] Add `GET /me/personal`, `PUT /me/personal/{fileId}`, `DELETE /me/personal/{fileId}` and `POST /me/personal/confirm` to `apps/offboarding/lib/Controller/LeaverController.php`
- [X] T077 [US3] Add the streamed archive route `GET /index.php/apps/offboarding/me/personal.zip` to `apps/offboarding/lib/Controller/LeaverController.php` using the server's existing streamer (FR-028)
- [X] T078 [P] [US3] Implement `apps/offboarding/lib/Listener/MarkingPathListener.php` for rename, move and delete of marked folders and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T079 [P] [US3] Implement step 2 in `apps/offboarding/lib/Cutoff/Step/DeletePersonalFoldersStep.php` in the order of research R8 (shares inside, folder with trash paused, deleted-files entries and their versions) and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T080 [P] [US3] Implement `apps/offboarding/lib/BackgroundJob/ReminderJob.php` (sets data-model.md `offboarding_plans.reminder_sent_at`) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T081 [US3] Wire the summary into the plan object (`personal.count`, `personal.size`) in `apps/offboarding/lib/Controller/PlanController.php` and into `apps/offboarding/lib/Report/ReportBuilder.php` ("personal folders deleted", "nothing was transferred" when everything was personal)
- [X] T082 [US3] Remove markings when a plan is cancelled in `apps/offboarding/lib/Service/PlanService.php` and when an account is deleted in `apps/offboarding/lib/Listener/UserDeletedListener.php` (data-model.md "Cleanup")
- [X] T083 [US3] Create `apps/offboarding/src/files-init.ts` with a *Mark as personal* / *Unmark* folder action for a leaver with an open plan, showing the warning about ending shares; add the entry point to `vite.config.ts`
- [X] T084 [US3] Add the personal folder list, ZIP download and *Confirm personal folders* to `apps/offboarding/src/views/MyOffboarding.vue` and show count and size in `apps/offboarding/src/components/PlanProgress.vue`
- [X] T085 [US3] Add `offboarding` to `defaultEnabled` in `core/shipped.json` (FR-060; only now, see plan slice 4) and regenerate `apps/offboarding/openapi.json` and the root `openapi.json`

**Checkpoint**: Stories 1 to 3 are the minimum viable feature (delivery slices 1 to 4)

---

## Phase 6: User Story 4 - Successor previews the handover (Priority: P2)

**Goal**: The current successor sees a live, read-only *Handover from <leaver>* folder in every client, without personal folders, can share from it internally and read-only, and reads the leaver's notes.

**Independent Test**: As a successor of an open plan, open the preview, confirm a file the leaver just edited or deleted is visible, confirm editing and deleting are refused, share a folder with a colleague, then confirm the preview disappears when the plan is cancelled (quickstart scenario 3).

### Tests for User Story 4 ⚠️

- [X] T086 [P] [US4] Write the database test `apps/offboarding/tests/Mount/HandoverPreviewMountProviderTest.php`: mount only for the current successor of an open plan whose data-model.md `offboarding_plans.preview_from` has passed; none for team lead, administrators or a former successor; none once the cutoff started or the plan was cancelled; two leavers give two folders; a name clash gets a suffix; no query for accounts that are no successor
- [X] T087 [P] [US4] Write the database test `apps/offboarding/tests/Mount/ExclusionWrapperTest.php`: marked folders are absent from listing, lookup by path and by file ID, search, recent files and preview-image requests; received shares, team folders and external storage are not in the mount; the *Deleted files* subfolder omits entries originating from marked folders
- [X] T088 [P] [US4] Write the database test `apps/offboarding/tests/Mount/PreviewReadOnlyTest.php`: write, rename, move, delete, upload, restore from *Deleted files* and version rollback are refused on the server (FR-019)
- [X] T089 [P] [US4] Write `apps/offboarding/tests/Listener/PreviewShareGuardTest.php`: only a user share with read permission and without re-share is accepted; link, email, federated, group and room shares, wider permissions on update and re-share by a recipient are refused; preview shares end in the same request as a cancellation or successor change; they continue on the transferred item after cutoff (FR-020, FR-021)
- [X] T090 [P] [US4] Write `apps/offboarding/tests/Service/NoteServiceTest.php` and `apps/offboarding/tests/Dav/NotePropFindPluginTest.php`: only the leaver writes, only on folders they own, length per data-model.md `offboarding_notes.note`; the property is served only to the current successor, only inside the preview, never for a hidden folder, and as plain text

### Implementation for User Story 4

- [X] T091 [P] [US4] Implement `apps/offboarding/lib/Mount/ExclusionStorageWrapper.php` hiding marked folders from the storage and its cache view (research R14)
- [X] T092 [P] [US4] Implement `apps/offboarding/lib/Mount/DeletedFilesStorage.php`, the read-only *Deleted files* subfolder backed by the leaver's trash with original names and personal entries filtered out
- [X] T093 [US4] Implement `apps/offboarding/lib/Mount/HandoverPreviewMountProvider.php` (leaver's home storage jailed to `files/`, read-and-share permission mask, the two wrappers, per-request cache) and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T094 [US4] Implement `apps/offboarding/lib/Listener/PreviewShareGuard.php` on `BeforeShareCreatedEvent` and on share updates, recording accepted shares in the ledger as kind `preview_share`, and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T095 [US4] End the preview in `apps/offboarding/lib/Service/PlanService.php`: on cancellation and on successor change delete the ledger's preview shares in the same request and tell the former successor; keep `offboarding_plans.preview_from` when the successor is replaced
- [X] T096 [P] [US4] Record the first opening of the preview in data-model.md `offboarding_plans.preview_opened_at` in `apps/offboarding/lib/Listener/PreviewOpenedListener.php` and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T097 [P] [US4] Create `apps/offboarding/lib/Db/Note.php`, `apps/offboarding/lib/Db/NoteMapper.php` and `apps/offboarding/lib/Service/NoteService.php` (unique on data-model.md `offboarding_notes.plan_id` with `offboarding_notes.file_id`; removed with the account)
- [X] T098 [US4] Add `PUT /me/notes/{fileId}` and `DELETE /me/notes/{fileId}` to `apps/offboarding/lib/Controller/LeaverController.php`
- [X] T099 [US4] Implement `apps/offboarding/lib/Dav/NotePropFindPlugin.php` for `{http://nextcloud.org/ns}offboarding-note` (pattern `apps/files_reminders/lib/Dav/PropFindPlugin.php`) and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T100 [US4] Extend `apps/offboarding/src/files-init.ts` with the note editor for the leaver and the note display in the folder details for the successor in `apps/offboarding/src/components/HandoverNote.vue` (text interpolation only, with `HandoverNote.spec.ts`)
- [X] T101 [US4] Write the Playwright journey `tests/playwright/e2e/offboarding/preview.spec.ts` (preview visible, upload refused, share with a colleague, preview gone after cancel) and regenerate `apps/offboarding/openapi.json` and the root `openapi.json`

**Checkpoint**: Preview works for the successor in every client and leaks nothing personal (delivery slice 5)

---

## Phase 7: User Story 5 - Team roles and incoming shares pass on (Priority: P2)

**Goal**: At cutoff the successor receives the leaver's memberships and group-admin assignments within the allowed bounds; shares the leaver had received pass on only from handed-over groups, otherwise the sharer is asked.

**Independent Test**: Offboard an account that is a member of two groups, administers one, and has received one share from a team-mate and one from an unrelated person; check memberships, the group-admin assignment, both incoming shares and the notifications afterwards (quickstart scenarios 4 and 6).

### Tests for User Story 5 ⚠️

- [X] T102 [P] [US5] Write `apps/offboarding/tests/Cutoff/RoleHandoverPolicyTest.php`: `admin` and groups with a delegated administration section are never handed over; an unconfirmed team-lead plan hands over only groups the creator administers at cutoff; confirmation lifts that limit; groups whose backend cannot add members are left; the snapshot matches data-model.md `offboarding_plans.handover_groups`
- [X] T103 [P] [US5] Write `apps/offboarding/tests/Cutoff/Step/RoleHandoverStepTest.php`: successor added as member and group administrator per snapshot; the leaver's memberships and assignments unchanged (FR-040); repetition adds nothing twice; left-over groups appear in the report
- [X] T104 [P] [US5] Write `apps/offboarding/tests/Cutoff/Step/IncomingShareStepTest.php`: a share passes on only when the sharer is in a handed-over group; permissions never exceed the leaver's nor what the sharer may grant now; skipped when the successor already has access; other shares are left to the sharer; the leaver's own share row is unchanged; one notification per share on repetition
- [X] T105 [P] [US5] Write `apps/offboarding/tests/Controller/IncomingShareControllerTest.php` and role cases in `apps/offboarding/tests/Controller/PlanControllerTest.php`: re-share and undo only by the original sharer, rights checked again at use, `404` for everyone else; `POST /plans/{id}/roles` only for administrators, only groups in `pendingRoles`, `422 group_not_assignable` for administrative groups

### Implementation for User Story 5

- [X] T106 [US5] Implement `apps/offboarding/lib/Cutoff/RoleHandoverPolicy.php` (research R12) and have `apps/offboarding/lib/Cutoff/CutoffRunner.php` store its result in data-model.md `offboarding_plans.handover_groups` once, when the cutoff starts
- [X] T107 [P] [US5] Implement step 5 in `apps/offboarding/lib/Cutoff/Step/IncomingShareStep.php` with the handler `apps/offboarding/lib/Cutoff/IncomingShareHandover.php` (research R11), ledger kind `in_share` with states `done`, `skipped` and `left_to_sharer`
- [X] T108 [P] [US5] Implement step 6 in `apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php`, ledger kinds `group` and `group_admin` with states `done` and `left_to_admin`
- [X] T109 [US5] Register steps 5 and 6 in `apps/offboarding/lib/AppInfo/Application.php` and add their figures (passed on, left to sharers, handed over, left for an administrator) to `apps/offboarding/lib/Report/ReportBuilder.php`
- [X] T110 [US5] Implement `apps/offboarding/lib/Controller/IncomingShareController.php` with `POST /incoming-shares/{itemId}/reshare` and `DELETE /incoming-shares/{itemId}` (ledger state `undone`)
- [X] T111 [US5] Add the *Undo* and *Re-share with successor* notifications with their actions to `apps/offboarding/lib/Service/PlanNotifier.php` and `apps/offboarding/lib/Notification/Notifier.php`
- [X] T112 [US5] Add `POST /plans/{id}/roles` and the `pendingRoles` field to `apps/offboarding/lib/Controller/PlanController.php`, with the hand-over in `apps/offboarding/lib/Service/PlanService.php` audited as `offboarding.roles.assigned`
- [X] T113 [US5] Show pending roles with a *Hand over* action for administrators in `apps/offboarding/src/components/PendingRoles.vue` (with `PendingRoles.spec.ts`) and regenerate `apps/offboarding/openapi.json` and the root `openapi.json`

**Checkpoint**: Nobody gains memberships, group-admin roles or shares beyond the bounds of FR-033 and FR-037 to FR-039 (delivery slice 6)

---

## Phase 8: User Story 6 - HR system drives the plan (Priority: P2)

**Goal**: An administrator creates a connector; signed events create, move and cancel plans; unsigned traffic changes nothing; status goes back to HR through approved callbacks or signed polling.

**Independent Test**: Create a connector, send signed created, updated and cancelled events for a test account and confirm the plan follows; send unsigned, wrongly signed, stale and duplicate events and confirm none of them changes anything (quickstart scenario 7).

### Tests for User Story 6 ⚠️

- [X] T114 [P] [US6] Write `apps/offboarding/tests/Hr/SignatureVerifierTest.php`: signed string of contracts/hr-connector.md; body, method, path or timestamp changed gives invalid; 300 s old and 60 s ahead limits; comparison through `hash_equals`; old secret invalid right after rotation
- [X] T115 [P] [US6] Write `apps/offboarding/tests/Controller/HrEventControllerTest.php`: every row of the answer table in contracts/hr-connector.md; unknown, paused and deleted connectors give one identical `404`; unsigned Setup events answer the same body for existing and non-existing addresses and cause no plan change, account change or outbound request (SC-006); Live rejects unsigned with `401`; first valid signature moves Setup to Live and never back; body above 64 KB gives `413`; rate limit gives `429`; poll always signed and `404` for another connector's event
- [X] T116 [P] [US6] Write `apps/offboarding/tests/Hr/EventProcessorTest.php`: created, updated and cancelled follow the plan rules; duplicate by data-model.md `offboarding_events.dedupe_key` only for authenticated or applied events; update or cancel without an open plan or after cutoff start gives `no_change`; existing manual plan is updated and its creator told; administrator-level leaver gives `awaiting_confirmation` and data-model.md `offboarding_plans.status` `scheduled`; immediate cutoff for a past last working day; an applied event runs under the applying administrator's permissions
- [X] T117 [P] [US6] Write `apps/offboarding/tests/Hr/AccountMatcherTest.php` and `apps/offboarding/tests/Hr/FieldMapperTest.php`: no match, several matches and an unverified self-set address give `unmatched`; an address set by an administrator, a directory or verified matches; missing or malformed field and unknown type give `invalid`
- [X] T118 [P] [US6] Write `apps/offboarding/tests/Hr/DestinationPolicyTest.php` and `apps/offboarding/tests/Hr/CallbackSenderTest.php`: event address used only within an approved destination (scheme, host, port, path prefix), otherwise the default with data-model.md `offboarding_callbacks.fallback_used`; no destination means no request; redirects not followed; internal address only with the internal flag; `https` required otherwise; body has exactly five fields; request is signed; excerpt cut as in data-model.md `offboarding_callbacks.last_excerpt`
- [X] T119 [P] [US6] Write `apps/offboarding/tests/BackgroundJob/CallbackDeliveryJobTest.php` and `apps/offboarding/tests/BackgroundJob/EventLogCleanupJobTest.php`: retries after 1, 5, 15 and 60 minutes, then hourly, `abandoned` 24 hours after the first attempt; newest 500 rows per connector kept and rows inside the freshness window never removed
- [X] T120 [P] [US6] Write `apps/offboarding/tests/Service/ConnectorServiceTest.php` and `apps/offboarding/tests/Controller/ConnectorControllerTest.php`: administrator gate on every route; secret returned once on creation and rotation and absent from every other answer, log and audit entry; token random and unrelated to the ID; pause and resume keep data-model.md `offboarding_connectors.resume_state`; delete removes events and callbacks and leaves plans held; test event changes no plan

### Implementation for User Story 6

- [X] T121 [P] [US6] Create `apps/offboarding/lib/Db/Connector.php` and `apps/offboarding/lib/Db/ConnectorMapper.php` with state constants per data-model.md `offboarding_connectors.state` and lookup by `offboarding_connectors.token`
- [X] T122 [P] [US6] Create `apps/offboarding/lib/Db/HrEvent.php` and `apps/offboarding/lib/Db/HrEventMapper.php` with constants per data-model.md `offboarding_events.type`, `offboarding_events.signature_result` and `offboarding_events.status`, insert guarded by the unique `offboarding_events.connector_id` with `offboarding_events.dedupe_key`, and pruning by the "Retention" rule of data-model.md
- [X] T123 [P] [US6] Create `apps/offboarding/lib/Db/Callback.php` and `apps/offboarding/lib/Db/CallbackMapper.php` with constants per data-model.md `offboarding_callbacks.state` and a finder for due rows on `offboarding_callbacks.next_attempt_at`
- [X] T124 [US6] Implement `apps/offboarding/lib/Service/ConnectorService.php`: create with random data-model.md `offboarding_connectors.token` and a secret stored per `offboarding_connectors.secret`, update of `offboarding_connectors.name`, `offboarding_connectors.product`, `offboarding_connectors.field_mapping`, `offboarding_connectors.default_callback` and `offboarding_connectors.approved_callbacks`, pause, resume, rotate, delete, test event; every change audited
- [X] T125 [US6] Implement `apps/offboarding/lib/Controller/ConnectorController.php` with the administration routes of contracts/ocs-api.md, including the delivery log and `POST /connectors/{id}/events/{eventRowId}/apply`
- [X] T126 [P] [US6] Implement `apps/offboarding/lib/Hr/SignatureVerifier.php` (research R16), also used to sign callbacks
- [X] T127 [P] [US6] Implement `apps/offboarding/lib/Hr/FieldMapper.php` with the generic preset and validation of the canonical fields of contracts/hr-connector.md
- [X] T128 [P] [US6] Implement `apps/offboarding/lib/Hr/AccountMatcher.php` and `apps/offboarding/lib/Listener/EmailOriginListener.php` (per-account flag "address last set by someone else", research R17), and register the listener in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T129 [US6] Implement `apps/offboarding/lib/Hr/EventProcessor.php`: dry-run preview into data-model.md `offboarding_events.preview`, processing through `PlanService` with the connector (or the applying administrator, `offboarding_events.applied_by`) as actor, results into `offboarding_events.status`, `offboarding_events.reason` and `offboarding_events.plan_id`, plan fields `offboarding_plans.connector_id`, `offboarding_plans.source_label` and `offboarding_plans.origin_event_id`
- [X] T130 [US6] Implement `apps/offboarding/lib/Controller/HrEventController.php` as public routes for events and polling in `apps/offboarding/appinfo/routes.php`, with the check order of research R16 (rate limit, size, connector, signature, mapping, idempotency, processing), `#[AnonRateLimit]`, a per-connector counter and brute-force protection on failed proofs
- [X] T131 [P] [US6] Implement `apps/offboarding/lib/Hr/DestinationPolicy.php` and `apps/offboarding/lib/Hr/CallbackSender.php` (research R18)
- [X] T132 [US6] Create a callback row on every status change of a connector plan in `apps/offboarding/lib/Service/PlanService.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php`, with the payload limited as in data-model.md `offboarding_callbacks.payload` and the destination chosen into `offboarding_callbacks.destination`
- [X] T133 [US6] Implement `apps/offboarding/lib/BackgroundJob/CallbackDeliveryJob.php` (maintains data-model.md `offboarding_callbacks.attempts`, `offboarding_callbacks.first_attempt_at`, `offboarding_callbacks.last_attempt_at`, `offboarding_callbacks.next_attempt_at` and `offboarding_callbacks.last_status`) and `apps/offboarding/lib/BackgroundJob/EventLogCleanupJob.php`, and register both in `apps/offboarding/appinfo/info.xml`
- [X] T134 [US6] Extend `apps/offboarding/lib/Cutoff/CutoffPrecheck.php` with the connector rules of research R5 (connector paused or deleted holds for confirmation; connector plan for an administrator-level leaver needs an instance administrator's confirmation) and add those cases to `apps/offboarding/tests/Cutoff/CutoffPrecheckTest.php`
- [X] T135 [US6] Implement `apps/offboarding/lib/Command/ListConnectors.php` (`occ offboarding:connectors`, never prints a secret) with `apps/offboarding/tests/Command/ListConnectorsTest.php` and register it in `apps/offboarding/appinfo/info.xml`
- [X] T136 [US6] Add connector management to the administration section: `apps/offboarding/src/views/Connectors.vue`, `apps/offboarding/src/components/ConnectorForm.vue` (secret shown once, approved destinations with internal flag), `apps/offboarding/src/components/DeliveryLog.vue` (payload rendered as text, *Apply*, *Send test event*), with `ConnectorForm.spec.ts`
- [X] T137 [US6] Show *From HR (<product>)* as the plan source in `apps/offboarding/src/components/PlanProgress.vue` and regenerate `apps/offboarding/openapi.json` and the root `openapi.json`

**Checkpoint**: HR events drive plans; no unauthenticated request has any effect (delivery slice 7)

---

## Phase 9: User Story 7 - Handover report and traceability (Priority: P3)

**Goal**: Creator and successor receive the report in the app and by email and can download it as PDF; administrators have a plan list, the activity stream, statistics and a complete audit trail, delegable to a group.

**Independent Test**: Complete a cutoff and compare the report with what actually moved; check the audit log for the plan's lifecycle; delegate the Offboarding section to a group and confirm its members can manage plans and connectors (quickstart scenarios 4 and 8).

### Tests for User Story 7 ⚠️

- [X] T138 [P] [US7] Write `apps/offboarding/tests/Controller/ReportControllerTest.php`: report and PDF only for those who may see the plan, `404` otherwise and before the report exists; offboarding administrators can open the report of a connector plan
- [X] T139 [P] [US7] Write the database test `apps/offboarding/tests/AuditTrailTest.php`: one entry per operation of contracts/commands-and-events.md across a full plan lifecycle with a retried step, naming actor or `connector:<id>`
- [X] T140 [P] [US7] Write `apps/offboarding/tests/DelegationTest.php`: a member of a group given the Offboarding section can list plans, start one for a non-administrator, manage connectors and read the delivery log; cannot act on an instance administrator; gains no other administration section
- [X] T141 [P] [US7] Write `apps/offboarding/tests/Activity/ProviderTest.php` and `apps/offboarding/tests/Service/StatisticsServiceTest.php`: activity only for the occasions of FR-064; the five aggregates of FR-066 contain no account ID

### Implementation for User Story 7

- [X] T142 [US7] Send the report to the creator (if a person) and the successor in the app and by email from `apps/offboarding/lib/Cutoff/Step/ReportStep.php` through `apps/offboarding/lib/Service/PlanNotifier.php`, once per recipient on repetition; include steps that needed a retry and end-to-end encrypted folders
- [X] T143 [US7] Implement `apps/offboarding/lib/Controller/ReportController.php` with `GET /plans/{id}/report`
- [X] T144 [P] [US7] Create `apps/offboarding/src/views/Report.vue` (with `Report.spec.ts`) linked from the notification and from the plan
- [X] T145 [P] [US7] Implement `apps/offboarding/lib/Activity/Provider.php` and `apps/offboarding/lib/Activity/Setting.php`, publish from `apps/offboarding/lib/Service/PlanNotifier.php`, and register both in `apps/offboarding/appinfo/info.xml`
- [X] T146 [P] [US7] Implement `apps/offboarding/lib/Service/StatisticsService.php` computing the five aggregates; note for the contributor that reporting them needs a category in `survey_client`, outside this repository
- [X] T147 [US7] Add the administrators' plan list with confirm, retry and cancel to `apps/offboarding/src/views/AdminPlans.vue` and mount it in `apps/offboarding/src/settings-admin.ts`
- [X] T148 [US7] Prepare for the contributor the request to add `tecnickcom/tc-lib-pdf` to `nextcloud/3rdparty` (licence, PHP requirement and transitive packages from research R20 in `specs/001-offboarding-handover/research.md`); do not file it yourself; T149 is blocked until the library is available
- [X] T149 [US7] Implement `apps/offboarding/lib/Report/PdfRenderer.php` and the route `GET /index.php/apps/offboarding/plans/{id}/report.pdf` in `apps/offboarding/lib/Controller/ReportController.php`, with `apps/offboarding/tests/Report/PdfRendererTest.php` (Unicode names render; names and notes are treated as text)
- [X] T150 [US7] Regenerate `apps/offboarding/openapi.json` and the root `openapi.json`

**Checkpoint**: All user stories are independently functional (delivery slice 8)

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and validation on a live instance

- [X] T151 [P] Run `composer run psalm`, `composer run cs:check` and `composer run openapi` and fix findings in `apps/offboarding/` and `apps/files/lib/Service/OwnershipTransferService.php` without adding entries to `build/psalm-baseline.xml`
- [X] T152 [P] Run `build/autoloaderchecker.sh` and confirm `apps/offboarding/composer/` and SPDX headers of all new files are complete (`reuse lint` against `REUSE.toml`)
- [X] T153 [P] Check every user-visible string in `apps/offboarding/lib/` and `apps/offboarding/src/` goes through the translation functions and uses the terms of the spec (Successor, Personal, Handover from)
- [X] T154 Review all controllers in `apps/offboarding/lib/Controller/` against FR-011: the access decision is the first call, refusals and unknown targets answer identically, and each refusal has a negative test
- [X] T155 Add the test `apps/offboarding/tests/Mount/MountProviderQueryCountTest.php` proving the preview adds one indexed query per file-system setup of a successor and none for other accounts (plan, Performance Goals)
- [X] T156 Run the automated checks and scenarios 1 to 8 of `specs/001-offboarding-handover/quickstart.md` on a live instance and give the contributor the steps and results so they can repeat them
- [X] T157 Confirm with the contributor that each delivery slice is its own pull request, that each stays well below several thousand changed lines, and that each description discloses AI assistance and fills the template in `.github/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 should be answered by maintainers before Phase 3 is opened as a pull request.
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on US1 (a plan must exist). T042, T050 and T051 (`apps/files`) depend on nothing and can be done first.
- **US3 (Phase 5)**: Depends on US1; its step 2 (T079) and report wiring (T081) depend on US2.
- **US4 (Phase 6)**: Depends on US1 and US3 (the exclusion of personal folders must exist before anyone gets a preview).
- **US5 (Phase 7)**: Depends on US2.
- **US6 (Phase 8)**: Depends on US1; T132 and T134 depend on US2.
- **US7 (Phase 9)**: Depends on US2; its report figures are complete once US3 and US5 are in; T140 needs US6 for the connector part; T149 is blocked by T148.
- **Polish (Phase 10)**: Depends on all stories that are to be delivered.

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─► US2 ─┬─► US3 ──► US4
                            │        ├─► US5
                            │        └─► US7
                            └─► US6 (callbacks and pre-check rules need US2)
```

### Delivery slices and pull requests

| Slice (plan.md) | Tasks |
|---|---|
| 1 Transfer service | T042, T050, T051 |
| 2 Plans | T002–T041 |
| 3 Cutoff core | T043–T049, T052–T067 |
| 4 Personal folders | T068–T085 |
| 5 Preview | T086–T101 |
| 6 Roles and incoming shares | T102–T113 |
| 7 HR connector | T114–T137 |
| 8 Report and traceability | T138–T150 |

### Within Each User Story

- Tests are written first and fail before implementation.
- Entities and mappers before services, services before controllers and jobs, server before interface.
- Tasks that touch `apps/offboarding/appinfo/info.xml`, `apps/offboarding/lib/AppInfo/Application.php`, `vite.config.ts` or the same controller are done one after another, also when their main file differs.
- `openapi.json` is regenerated as the last server task of each story.

### Parallel Opportunities

- Phase 1: T004 and T005.
- Phase 2: T010–T014, T016 and T018–T020 after the migration tasks T007–T009.
- All test tasks of a story marked [P] can be written together.
- US2: the step classes T055–T059 once T054 exists; T050–T051 by another person at any time.
- US4, US5 and US6 can be worked on by different people once US3 (for US4) and US2 (for US5, parts of US6) are merged.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Write apps/offboarding/tests/Service/PlanServiceTest.php"
Task: "Write apps/offboarding/tests/Controller/PlanControllerTest.php"
Task: "Write apps/offboarding/tests/Service/PlanNotifierTest.php"
Task: "Write apps/offboarding/src/components/StartOffboardingDialog.spec.ts"
Task: "Write tests/playwright/e2e/offboarding/start-plan.spec.ts"

# Independent implementation files together, after T029 and T030:
Task: "Implement apps/offboarding/lib/Controller/LeaverController.php (GET /me/plan)"
Task: "Implement apps/offboarding/lib/Controller/SettingsController.php"
Task: "Implement apps/offboarding/lib/Listener/UserDeletedListener.php"
Task: "Create apps/offboarding/src/services/api.ts and apps/offboarding/src/store/plans.ts"
```

## Parallel Example: User Story 2

```bash
# Step classes together, once CutoffRunner and ICutoffStep exist (T054):
Task: "Implement apps/offboarding/lib/Cutoff/Step/DisableAccountStep.php"
Task: "Implement apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php"
Task: "Implement apps/offboarding/lib/Cutoff/Step/TransferSharesStep.php"
Task: "Implement apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php"
Task: "Implement apps/offboarding/lib/Report/ReportBuilder.php and apps/offboarding/lib/Cutoff/Step/ReportStep.php"
```

## Parallel Example: User Story 6

```bash
# Building blocks without dependencies on each other:
Task: "Implement apps/offboarding/lib/Hr/SignatureVerifier.php"
Task: "Implement apps/offboarding/lib/Hr/FieldMapper.php"
Task: "Implement apps/offboarding/lib/Hr/AccountMatcher.php and apps/offboarding/lib/Listener/EmailOriginListener.php"
Task: "Implement apps/offboarding/lib/Hr/DestinationPolicy.php and apps/offboarding/lib/Hr/CallbackSender.php"
```

---

## Implementation Strategy

### MVP First

The spec names Stories 1 and 2 as the minimum viable feature and Story 3 as the precondition for switching it on. The plan therefore treats slices 1 to 4 as the MVP.

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1). **STOP and VALIDATE** with quickstart scenario 1. This is the first increment that can be shown.
3. Complete Phase 4 (US2) and validate with scenarios 4 and 5 for an account without personal folders.
4. Complete Phase 5 (US3) and validate with scenario 2. Only now is the app enabled by default (T085).

### Incremental Delivery

1. Slice 1 (`apps/files`) → merged on its own, no behaviour change.
2. Slice 2 (US1) → plans exist, nothing happens to accounts.
3. Slice 3 (US2) → cutoff works; app not yet enabled by default.
4. Slice 4 (US3) → MVP, enabled by default.
5. Slices 5 to 8 (US4, US5, US6, US7) → each adds value without changing earlier stories.

### Parallel Team Strategy

1. One person takes slice 1 while the team builds Setup and Foundational.
2. After US1: one person on US2, one on the server part of US6 (T114–T131).
3. After US2 and US3: US4, US5 and US7 in parallel.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group, with the `Assisted-by` trailer and without `Signed-off-by`
- Stop at any checkpoint to validate the story on a live instance; the contributor repeats that validation themselves
- External blockers: T001 (discussion ticket), T148/T149 (PDF library in `nextcloud/3rdparty`), T146 (statistics category in `survey_client`)
- Behaviour marked "to verify" in research.md (R8, R13, R14) is covered by T070, T047 and T087–T089; if a test disproves an assumption, stop and record the finding in research.md before continuing
