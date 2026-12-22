---

description: "Task list for Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD explicitly, but the repository rules (`AGENTS.md` → *Tests*) make tests mandatory for every logic change, and plan.md (Testing) and research.md (R19) name PHPUnit, DB tests, Behat and Vitest suites. Test tasks are therefore generated per story and written before the code they cover.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US5)
- Every task names the exact file path(s)

## Path Conventions

- App code: `apps/offboarding/lib/` (namespace `OCA\Offboarding`), frontend: `apps/offboarding/src/`, PHPUnit: `apps/offboarding/tests/` (namespace `OCA\Offboarding\Tests`)
- Core extension: `apps/files/lib/Service/OwnershipTransferService.php` and its test
- Behat: `build/integration/offboarding_features/` with context `build/integration/features/bootstrap/OffboardingContext.php`, suite registered in `build/integration/behat.php`
- Constraints of stored fields are cited as `data-model.md <Entity>.<field>` (for example `data-model.md Plan.cutoff_time`) and are not repeated here
- Every new file gets the SPDX header from `AGENTS.md`; every new PHP file needs `build/autoloaderchecker.sh` to pass

## Decisions recorded during task generation

Nobody was available for questions, so these choices were made here:

1. **Tests are generated** (see *Tests* above).
2. **Phase order follows spec priority**: US1 (P1) → US2 (P1) → US3 (P2) → US4 (P2) → US5 (P3). plan.md's PR slicing ships US3 before US2 and says US2 must not be *released* without US3. The tasks keep this safe by putting `PersonalMark`, `HiddenTrashItem` and the mark lookup in Foundational, so the US2 preview filter enforces marks from day one (tests insert marks directly). Only the leaver's marking UI/API waits for US3.
3. **Cutoff step 2 (purge personal folders) belongs to US3.** In US1 the runner runs the registered steps in `data-model.md PlanStep.step` order; US3 registers step 2. Until then plans run steps 1, 3–8. No placeholder step is written.
4. **Shared entities go to Foundational**: `Plan`, `PersonalMark`, `HiddenTrashItem`, `Note` (read by US2, written by US3). All other entities go to the first story that needs them. The single migration (data-model.md) is created in Foundational with all 11 tables, because data-model.md specifies one migration file.
5. **The Offboarding admin setting class and section are Foundational**: `PermissionService` identifies offboarding admins by delegation of `Settings\Admin` (R2), so the class must exist before any story. Its UI content (defaults, plans, connectors) is filled in by US4 and US5.
6. **`occ offboarding:list` is in US1** (quickstart scenario 1 uses it to verify plans); `offboarding:retry`, `offboarding:connectors:list` and `offboarding:stats` are in US5.
7. **Retry logic and its OCS route are in US1** (acceptance scenario 6); the admin UI and occ entry points for retry are in US5.

## Decisions recorded during implementation

Nobody was available for questions, so these choices were made during `/speckit-implement`:

1. **Self-offboarding is refused for every actor**, admins included (`PermissionService::canManageLeaver`).
2. **Plan lists carry no `summary`** (it is `null`); only single-plan responses compute it, to keep `GET /plans` cheap.
3. **One callback per plan change**: `CallbackEnqueueListener` only listens to `PlanStatusChangedEvent`, which every plan change dispatches.
4. **Column `successor_unavailable_notified_at` is named `successor_unavail_notified_at`** to stay within the 30-character identifier limit.
5. **`OwnershipTransferService::transferFilesToFolder()`** moves files only; shares are restored separately with `restoreSharesById()`. Disabled leavers' shares are loaded with `onlyValid: false`, because the share manager hides shares of disabled users.
6. **`preview_opened_at` is set by `GET /preview`** (the files sidebar and the preview mount listing use it), not inside the mount provider, which runs on every filesystem setup.
7. **`TransferFilesStep` fails with `step_failed` if personal marks remain**, so personal data is never transferred when step 2 did not run.
8. **Versions of purged folders are removed by the files_versions delete hooks**; only the hidden trash items are removed explicitly.
9. **The connector JSON includes `fieldMapping`**, so the editor can show and change it.
10. **Out-of-office "no end" is `9999-12-30`**: CalDAV adds one day to the last day, and `10000-01-01` is not a valid iCalendar date.
11. **The app declares the `filesystem` type** in `info.xml` so the preview mount provider is registered before any filesystem setup; it is registered in `boot()` through `IMountProviderCollection`.
12. **Every OCS error code of the shared error mapping is documented** on each endpoint, because the controllers share one `ErrorResponseTrait` return type.
13. **`dist/` is not rebuilt in this change**; compiled assets are produced by the usual `/compile` step before merge. The Vite build was verified into a temporary directory.
14. **Known limitation (Oracle)**: the unique index `offb_hrev_conn_event` treats repeated `(connector_id, NULL)` rows as duplicates on Oracle. sqlite, MySQL/MariaDB and PostgreSQL are not affected. A follow-up should move event-ID deduplication into its own table.
15. **The personal-folder reminder lives in `PersonalReminderService`**, used by the hourly job and by the first mark on a plan with less than 3 days left, so short plans are reminded at once (FR-023).
16. **T130 ran on SQLite only** (PHPUnit app suite, `OwnershipTransferServiceTest` and the `offboarding_features` Behat suite). The PostgreSQL run is left to CI.
17. **T131 was validated on a separate local instance** (quickstart Scenarios 1–5 by API, WebDAV and occ). The Vue UI was only checked for loading its entry points, not clicked through.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app and register it with the server build

- [X] T001 Create `apps/offboarding/appinfo/info.xml` (id `offboarding`, namespace `Offboarding`, version `1.0.0-dev.0`, `nextcloud min-version/max-version 36`, empty `<background-jobs>`, `<commands>` and `<settings>` sections to be filled by later tasks) modelled on `apps/files_reminders/appinfo/info.xml`
- [X] T002 [P] Create the composer autoloader in `apps/offboarding/composer/` (`composer.json`, `composer.lock`, `autoload.php`, `composer/` generated files) following `apps/files_reminders/composer/`, PSR-4 `OCA\\Offboarding\\` → `lib/`
- [X] T003 [P] Add `apps/offboarding/img/app.svg` and `apps/offboarding/img/app-dark.svg` and list both in the icon path list in `REUSE.toml`; add `apps/offboarding/l10n/**.js|json` to the l10n entries in `REUSE.toml` next to `files_reminders`
- [X] T004 [P] Register the app as shipped: add `offboarding` to `shippedApps` and `defaultEnabled` in `core/shipped.json` and allow-list `!/apps/offboarding` in `.gitignore`
- [X] T005 [P] Add the `offboarding` entry points (`settings-users`, `personal-settings`, `admin-settings`, `files-init`, each pointing at `apps/offboarding/src/<name>.ts`) to `vite.config.ts` and create empty entry files `apps/offboarding/src/settings-users.ts`, `apps/offboarding/src/personal-settings.ts`, `apps/offboarding/src/admin-settings.ts`, `apps/offboarding/src/files-init.ts`
- [X] T006 [P] Create the PHPUnit bootstrap `apps/offboarding/tests/bootstrap.php` (load server `tests/bootstrap.php`, enable `offboarding`) and add the app to the `apps/offboarding/openapi.json` generation via `composer run openapi` configuration (as for `files_reminders`)
- [X] T007 [P] Register an empty Behat suite `offboarding` in `build/integration/behat.php` with paths `offboarding_features/` and context `OffboardingContext`, create `build/integration/offboarding_features/` and a skeleton `build/integration/features/bootstrap/OffboardingContext.php` (uses `BasicStructure`, `Provisioning`, `WebDav`, `CommandLine` traits), and add `offboarding` to the suite matrix in `.github/workflows/integration-sqlite.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, shared entities, authorisation, config, audit and the app bootstrap that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T008 [P] DB test for `PlanMapper` in `apps/offboarding/tests/Db/PlanMapperTest.php` (`@group DB`): second open plan for the same leaver violates the unique index on `data-model.md Plan.open_leaver_uid`; a `completed`/`cancelled` plan (NULL `open_leaver_uid`) allows a new one; `findOpenByLeaver`, `findOpenBySuccessor`, `findDue` return the expected rows
- [X] T009 [P] Unit test the permission matrix in `apps/offboarding/tests/Service/PermissionServiceTest.php`: instance admin, offboarding admin (delegated `Settings\Admin`), delegated user admin (not for instance-admin leavers), team lead (only for accessible leavers, never self, never protected accounts, never when `team_leads_enabled` is off), protected-account detection via `admin` group and `authorized_groups`; `canView` true only for leaver, successor, creator, managing team lead, offboarding admin, instance admin (FR-008, FR-009, FR-011)
- [X] T010 [P] Unit test `apps/offboarding/tests/Service/CutoffTimeCalculatorTest.php`: `data-model.md Plan.cutoff_at` computed from `data-model.md Plan.last_working_day` + `data-model.md Plan.cutoff_time` in the instance time zone (`default_timezone`, UTC fallback), DST boundaries, rejection of malformed dates/times
- [X] T011 [P] Unit test `apps/offboarding/tests/Service/PersonalMarkResolverTest.php`: marks resolved by file ID to current paths, renamed/moved folders follow the mark, nested marks counted once, `isHidden(path)` true at or below any mark (Edge Cases "Personal folder moved or renamed")

### Implementation for Foundational

- [X] T012 Create the migration `apps/offboarding/lib/Migration/Version1000Date20261212000000.php` (`SimpleMigrationStep`) creating all 11 tables, columns, types, nullability, primary keys, unique and plain indexes exactly as defined for `Plan`, `PlanStep`, `PersonalMark`, `HiddenTrashItem`, `Note`, `PreviewShare`, `ReshareRequest`, `Report`, `Connector`, `HrEvent` and `Callback` in `data-model.md` (table names ≤ 27 chars with prefix)
- [X] T013 [P] Create `apps/offboarding/lib/Db/Plan.php` (Entity) with all columns of `data-model.md Plan.*` and typed getters/setters; add status/source/creator constants for the enums of `data-model.md Plan.status`, `data-model.md Plan.source_type`, `data-model.md Plan.creator_type`, and an `isOpen()` helper (FR-003 definition of open)
- [X] T014 [P] Create `apps/offboarding/lib/Db/PersonalMark.php`, `apps/offboarding/lib/Db/HiddenTrashItem.php` and `apps/offboarding/lib/Db/Note.php` (Entities) with the columns of `data-model.md PersonalMark.*`, `data-model.md HiddenTrashItem.*`, `data-model.md Note.*`
- [X] T015 Create `apps/offboarding/lib/Db/PlanMapper.php` (QBMapper): `find`, `findOpenByLeaver`, `findOpenBySuccessor` (statuses `in_handover`/`scheduled`), `findDue(now)`, `findStaleExecuting(threshold)`, `findVisibleTo(...)` filters, and `claim(id, fromStatus, runToken, now)` as the atomic conditional update of R4 setting `data-model.md Plan.run_token`, `data-model.md Plan.heartbeat_at`, `data-model.md Plan.cutoff_started_at` (depends on T013)
- [X] T016 [P] Create `apps/offboarding/lib/Db/PersonalMarkMapper.php`, `apps/offboarding/lib/Db/HiddenTrashItemMapper.php` and `apps/offboarding/lib/Db/NoteMapper.php` (QBMapper; lookups by plan and by `(plan_id, file_id)` per the unique keys of `data-model.md PersonalMark.file_id`, `data-model.md HiddenTrashItem.file_id`, `data-model.md Note.file_id`) (depends on T014)
- [X] T017 [P] Create `apps/offboarding/lib/ConfigLexicon.php` (`IConfigLexicon`) declaring `team_leads_enabled`, `default_cutoff_time`, `ooo_template` with the types and defaults in `data-model.md` (App config section), and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T018 [P] Create `apps/offboarding/lib/Settings/Admin.php` (implements `IDelegatedSettings`, renders `templates/admin.php`), `apps/offboarding/lib/Sections/AdminSection.php`, `apps/offboarding/templates/admin.php` (mount point + `admin-settings` script) and register them in `apps/offboarding/appinfo/info.xml` `<settings>` so the section is delegatable (FR-052, R2)
- [X] T019 Implement `apps/offboarding/lib/Service/PermissionService.php` (R2): `isInstanceAdmin`, `isOffboardingAdmin` (`AuthorizedGroupMapper::findAllClassesForUser` + `allowsAdminActions`), `isDelegatedUserAdmin`, `isTeamLeadFor`, `isProtectedAccount`, `canManageLeaver(actor, leaver)`, `canView(actor, plan)`, `canRetryOrManageConnectors(actor)`, `isTeamLeadOnly(actor, leaver)` (feeds `data-model.md Plan.scope_uid`) (depends on T017, T018; makes T009 pass)
- [X] T020 [P] Implement `apps/offboarding/lib/Service/CutoffTimeCalculator.php` (validates `data-model.md Plan.last_working_day` and `data-model.md Plan.cutoff_time`, computes `data-model.md Plan.cutoff_at`) (makes T010 pass)
- [X] T021 [P] Implement `apps/offboarding/lib/Service/AuditLogger.php` wrapping `OCP\Log\Audit\CriticalActionPerformedEvent`, with actor formatting (`uid`, `connector:<name>`, `occ`) and no parameter that can carry a secret (FR-055)
- [X] T022 Implement `apps/offboarding/lib/Service/PersonalMarkResolver.php`: loads marks for a plan, resolves file IDs to paths in the leaver's home via `ICache::getPathById`, per-request memoisation, `isHidden(path)`, `isHiddenFileId(id)`, `topLevelMarks()` (marks with no marked ancestor) (depends on T016; makes T011 pass)
- [X] T023 [P] Create `apps/offboarding/lib/Exception/` classes `PlanNotFoundException`, `NotAllowedException`, `CutoffStartedException`, `ValidationException` (machine code + translated message), `NotFailedException` used by controllers to map to `404`/`403`/`409`/`400` per contracts/ocs-api.md *Common errors*
- [X] T024 Create `apps/offboarding/lib/AppInfo/Application.php` (`IBootstrap`) with the config lexicon registration and empty registration blocks for listeners, mount provider, notifier and activity that later tasks extend; create `apps/offboarding/lib/ResponseDefinitions.php` with the `OffboardingPlan` Psalm types from contracts/ocs-api.md *Types* (depends on T017)
- [X] T025 [P] Create `apps/offboarding/lib/Notification/Notifier.php` (`INotifier`) skeleton with subject dispatch and l10n, and `apps/offboarding/lib/Service/MailService.php` skeleton (`IMailer` + `IEMailTemplate`, recipient language) that stories extend with their subjects (R12); register the notifier in `apps/offboarding/lib/AppInfo/Application.php`

**Checkpoint**: Foundation ready — schema exists, permissions and time computation are tested, user stories can begin

---

## Phase 3: User Story 1 - Team lead or admin plans an offboarding and cutoff happens automatically (Priority: P1) 🎯 MVP

**Goal**: An authorised person saves one plan per leaver; at cutoff a background job runs the resumable steps (disable, transfer files, outgoing shares, incoming shares, roles, out-of-office, report), records them and can be retried.

**Independent Test**: As a group admin, create a plan for a member of your group with a cutoff a few minutes ahead and another account as successor. After cutoff the leaver cannot log in, the files are in the successor's "Handover from <leaver> (<date>)", public links still open, the successor is in the leaver's groups, and creator and successor have the report (quickstart.md Scenario 1).

### Tests for User Story 1 ⚠️

> Write these first and make sure they fail before implementation

- [X] T026 [P] [US1] Extend `apps/files/tests/Service/OwnershipTransferServiceTest.php`: custom target folder name, resume into an existing target folder after a partial run, `collectOutgoingShares` + restore keeps link token/password/expiry/permissions, `transferIncomingShares` with an explicit share list; existing cases stay unchanged
- [X] T027 [P] [US1] Unit test `apps/offboarding/tests/Service/PlanServiceTest.php`: create → `in_handover` with source/creator; save for a leaver with an open plan updates it (FR-003); successor validation (missing, disabled, = leaver); team lead cannot plan self/admin/delegated admin; edit/cancel refused once `data-model.md Plan.cutoff_started_at` is set; FR-012 re-check on each change; message length per `data-model.md Plan.message`; `scope_uid` set/cleared per `data-model.md Plan.scope_uid`; successor unavailable → `scheduled`; notifications, audit entries and typed events emitted
- [X] T028 [P] [US1] Unit test `apps/offboarding/tests/Cutoff/CutoffRunnerTest.php`: steps run in `data-model.md PlanStep.step` order; done steps skipped on resume; failure stops the run, sets plan `failed` with `current_step`; `data-model.md PlanStep.attempts` incremented; stale `run_token` stops at the next boundary; `CutoffStartedEvent` only on first claim; `completed` + `CutoffCompletedEvent` after step 8
- [X] T029 [P] [US1] DB test `apps/offboarding/tests/BackgroundJob/CutoffSchedulerJobTest.php` (`@group DB`): due plans claimed once even with two concurrent scheduler runs (FR-028); stale `executing` plans (heartbeat > 30 min) re-claimed with new token; plans with past `cutoff_at` claimed on the next run (FR-004); disabled successor → plan `scheduled` and one notification (`successor_unavailable_notified_at`)
- [X] T030 [P] [US1] Unit tests for the steps in `apps/offboarding/tests/Cutoff/Step/`: `DisableAccountStepTest.php` (disable, wipe-marked tokens, other tokens and remember-me removed, already-disabled leaver), `TransferFilesStepTest.php` (folder name "Handover from <name> (<YYYY-MM-DD>)", collision suffix, share IDs saved to `data-model.md PlanStep.state` before moving, encryption-not-ready failure reason, not-owned mounts counted), `TransferOutgoingSharesStepTest.php` (all share types, idempotent rerun, preview shares to the leaver deleted), `HandleIncomingSharesStepTest.php` (common non-`admin` group → moved, otherwise `ReshareRequest` + notification), `HandOverRolesStepTest.php` (admin/delegated groups excluded, team-lead scope, `backend_readonly`, idempotent, leaver keeps memberships), `SetOutOfOfficeStepTest.php` (template placeholders, `9999-12-31` end, replacement user), `SendReportStepTest.php` (report JSON shape, recipients incl. HR plan fallback, retried steps listed)
- [X] T031 [P] [US1] Unit test `apps/offboarding/tests/Controller/PlanControllerTest.php`: `POST /plans` 201/200, `400 successor_invalid`/`date_invalid`, `403`, `409 cutoff_started`; `GET /plans/{id}` 404 for invisible plans (FR-009); `steps` and `message` only for allowed viewers; `POST /plans/{id}/retry` 409 `not_failed`; `GET /users/{uid}/offboardable`
- [X] T032 [P] [US1] Unit test `apps/offboarding/tests/Service/ReportPdfRendererTest.php` (valid PDF 1.4 header/xref, paging, WinAnsi transliteration) and `apps/offboarding/tests/Controller/ReshareControllerTest.php` (only `data-model.md ReshareRequest.sharer_uid` may act, `409` when done, dismiss)
- [X] T033 [P] [US1] Behat feature `build/integration/offboarding_features/cutoff.feature`: group admin creates a plan with a cutoff in the past, refusal for a non-member and for `admin`, run `occ background-job:execute` for the scheduler and run job, assert leaver disabled, handover folder listed via WebDAV for the successor, public link token still resolves, successor in the group, plan `completed`; plus step definitions in `build/integration/features/bootstrap/OffboardingContext.php`

### Implementation for User Story 1

- [X] T034 [US1] Extend `apps/files/lib/Service/OwnershipTransferService.php` backward-compatibly (R6): optional `?string $targetFolderName` on `transfer()`, public `collectOutgoingShares(IUser, string): array`, public resumable `transferFilesAndRestoreShares(...)` that reuses an existing target folder, public `restoreShares` entry for a saved share list, public `transferIncomingShares` taking an explicit share list; `transfer()` keeps calling them so `occ files:transfer-ownership` behaviour is unchanged (makes T026 pass)
- [X] T035 [P] [US1] Create `apps/offboarding/lib/Db/PlanStep.php` + `apps/offboarding/lib/Db/PlanStepMapper.php` with the columns and enums of `data-model.md PlanStep.step`, `data-model.md PlanStep.status`, `data-model.md PlanStep.attempts`, `data-model.md PlanStep.error`, `data-model.md PlanStep.state` (JSON helpers), `data-model.md PlanStep.id`, `data-model.md PlanStep.plan_id` (unique with step), `data-model.md PlanStep.started_at`, `data-model.md PlanStep.finished_at`
- [X] T036 [P] [US1] Create `apps/offboarding/lib/Db/Report.php` + `ReportMapper.php` (`data-model.md Report.id`, `data-model.md Report.plan_id`, `data-model.md Report.data`, `data-model.md Report.created_at`, `data-model.md Report.updated_at`) and `apps/offboarding/lib/Db/ReshareRequest.php` + `ReshareRequestMapper.php` (`data-model.md ReshareRequest.id`, `data-model.md ReshareRequest.plan_id`, `data-model.md ReshareRequest.sharer_uid`, `data-model.md ReshareRequest.successor_uid`, `data-model.md ReshareRequest.file_id`, `data-model.md ReshareRequest.permissions`, `data-model.md ReshareRequest.status`, `data-model.md ReshareRequest.created_at`, `data-model.md ReshareRequest.resolved_at`)
- [X] T037 [P] [US1] Create typed events in `apps/offboarding/lib/Event/`: `APlanEvent.php`, `PlanCreatedEvent.php`, `PlanUpdatedEvent.php`, `PlanCancelledEvent.php`, `CutoffStartedEvent.php`, `CutoffCompletedEvent.php`, `PlanStatusChangedEvent.php` with the getters in contracts/events.md
- [X] T038 [US1] Implement `apps/offboarding/lib/Service/PlanService.php`: `save` (create or update open plan, FR-003), `update`, `cancel`, transactional re-read and refusal per the state transitions in data-model.md, validation of `data-model.md Plan.successor_uid`, `data-model.md Plan.last_working_day`, `data-model.md Plan.cutoff_time` (default from `default_cutoff_time`), `data-model.md Plan.message`, `data-model.md Plan.status`, `data-model.md Plan.source_type`, `data-model.md Plan.creator_type`, `data-model.md Plan.scope_uid`, encryption warning (`successor_not_ready_encryption`); `PermissionService::canManageLeaver` checked before every write (FR-008, FR-012); notifications + emails to leaver and old/new successor (FR-006, FR-007); audit via `AuditLogger`; dispatch events after commit (depends on T019, T020, T037; makes T027 pass)
- [X] T039 [US1] Add US1 notification subjects (plan created/changed/cancelled, named/removed as successor, successor unavailable, report ready, re-share request with action) to `apps/offboarding/lib/Notification/Notifier.php` and matching email helpers to `apps/offboarding/lib/Service/MailService.php`
- [X] T040 [US1] Implement `apps/offboarding/lib/Service/PlanSummaryService.php` producing the `summary` of contracts/ocs-api.md (files count/size of owned home content, outgoing shares by type, groups, sub-admin groups; personal stays `{count: 0, size: 0}` until US3 adds it)
- [X] T041 [P] [US1] Create `apps/offboarding/lib/Cutoff/IStep.php` (number, name, `run(Plan, PlanStep): void` using `data-model.md PlanStep.state` for resume data) and `apps/offboarding/lib/Cutoff/StepFailedException.php` with a machine reason code (contracts/hr-connector-api.md message codes)
- [X] T042 [US1] Implement `apps/offboarding/lib/Cutoff/CutoffRunner.php` (R4): creates `PlanStep` rows when cutoff starts, runs injected ordered steps, skips `done`, records `running → done|failed`, refreshes `data-model.md Plan.heartbeat_at`, checks `data-model.md Plan.run_token` at each boundary, sets `data-model.md Plan.current_step`, `data-model.md Plan.completed_at`, `data-model.md Plan.open_leaver_uid` (NULL on `completed`), emits audit per step, `PlanStatusChangedEvent`, `CutoffStartedEvent`/`CutoffCompletedEvent`; `retry(planId)` performs `failed → executing` claim (depends on T015, T035, T041; makes T028 pass)
- [X] T043 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/DisableAccountStep.php` (R5: `setEnabled(false)`, `RemoteWipe::markAllTokensForWipe`, invalidate remaining tokens, remember-me tokens and legacy `login_token` keys)
- [X] T044 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php` (R6: collect outgoing share IDs into `data-model.md PlanStep.state` first, then `transferFilesAndRestoreShares` with "Handover from <display name> (<YYYY-MM-DD>)" via `sanitizeFolderName` + numeric suffix, skip personal marks via `PersonalMarkResolver`, count not-owned mounts, fail with `successor_not_ready` when encryption requires first login, fail with `successor_unavailable` if the successor is disabled) (depends on T034)
- [X] T045 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/TransferOutgoingSharesStep.php` (restore saved shares to the successor, skip shares already owned by the successor, delete shares whose recipient is the leaver, count re-created shares by type for the report) (depends on T034)
- [X] T046 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/HandleIncomingSharesStep.php` (R6 step 5: user shares to the leaver; common non-`admin` group → `transferIncomingShares`; otherwise create `ReshareRequest` with `data-model.md ReshareRequest.permissions` from the share and send the *Re-share with successor* notification) (depends on T034, T036)
- [X] T047 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php` (R10: memberships and sub-admin assignments; exclude `admin` and `authorized_groups` → `admin_rights`; team-lead scope from `data-model.md Plan.scope_uid` → `outside_scope`; `canAddUser() === false` → `backend_readonly`; record `leaver_was_admin`)
- [X] T048 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/SetOutOfOfficeStep.php` (R11: `AbsenceService::createOrUpdateAbsence` from cutoff date to `9999-12-31`, `ooo_template` with `{name}`, `{organisation}`, `{successor}` replaced as plain text, replacement user = successor)
- [X] T049 [US1] Implement `apps/offboarding/lib/Service/ReportService.php` (build and store `data-model.md Report.data` from step states, `retried_steps` from `data-model.md PlanStep.attempts` > 1, recipients per R12) and `apps/offboarding/lib/Service/ReportPdfRenderer.php` (minimal PDF 1.4 text writer, R12) (depends on T036; makes T032 renderer part pass)
- [X] T050 [US1] Implement `apps/offboarding/lib/Cutoff/Step/SendReportStep.php` (store report, in-app notification + email with PDF link to creator/offboarding admins and successor, activity `cutoff_completed`) (depends on T049)
- [X] T051 [US1] Implement `apps/offboarding/lib/BackgroundJob/CutoffSchedulerJob.php` (`TimedJob` 300 s, `TIME_SENSITIVE`: successor availability check + `scheduled` transition + one notification, claim due plans, re-claim stale executing plans, queue `CutoffRunJob`) and `apps/offboarding/lib/BackgroundJob/CutoffRunJob.php` (`QueuedJob(planId, runToken)` → `CutoffRunner::run`); register both in `apps/offboarding/appinfo/info.xml` (depends on T042; makes T029 pass)
- [X] T052 [US1] Register steps 1 and 3–8 in order for `CutoffRunner` in `apps/offboarding/lib/AppInfo/Application.php` (depends on T043–T048, T050)
- [X] T053 [US1] Implement `apps/offboarding/lib/Controller/PlanController.php` (OCS, `#[ApiRoute]`, `#[NoAdminRequired]`): `GET /plans`, `GET /plans/{id}`, `POST /plans`, `PUT /plans/{id}`, `DELETE /plans/{id}`, `POST /plans/{id}/retry` (`#[AuthorizedAdminSetting(settings: Admin::class)]` + service re-check, queues `CutoffRunJob`), `GET /plans/{id}/report`, `GET /users/{uid}/offboardable`; serialise `OffboardingPlan` per contracts/ocs-api.md with field visibility rules (depends on T038, T040, T042, T049; makes T031 pass)
- [X] T054 [P] [US1] Implement `apps/offboarding/lib/Controller/ReshareController.php` (`POST`/`DELETE /reshare-requests/{id}`, only for `data-model.md ReshareRequest.sharer_uid`, `IShareManager::createShare` with stored permissions, status per `data-model.md ReshareRequest.status`) (depends on T036)
- [X] T055 [US1] Implement the report PDF route in `apps/offboarding/lib/Controller/DownloadController.php` (`GET /index.php/apps/offboarding/plans/{id}/report.pdf`, same visibility as `/report`) (depends on T049)
- [X] T056 [P] [US1] Implement `apps/offboarding/lib/Listener/UserDeletedListener.php` (deleted leaver → cancel open plan and delete marks/notes/hidden-trash rows; deleted successor → `scheduled`) and `apps/offboarding/lib/Listener/SuccessorAvailabilityListener.php` (`UserChangedEvent` `enabled=false` for a successor → `scheduled`; re-enabled or new successor → `in_handover`); register both in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T057 [P] [US1] Implement `apps/offboarding/lib/Activity/Provider.php` and `apps/offboarding/lib/Activity/Setting.php` (subjects `plan_created`, `plan_changed`, `named_successor`, `cutoff_completed`, FR-056), register them in `apps/offboarding/appinfo/info.xml`, and publish the leaver/successor activities from `apps/offboarding/lib/Service/PlanService.php`
- [X] T058 [P] [US1] Implement `apps/offboarding/lib/Command/ListPlans.php` (`offboarding:list`, options per contracts/occ-commands.md, extends `OC\Core\Command\Base`) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T059 [US1] Frontend: `apps/offboarding/src/services/plans.ts` (OCS client for plans), `apps/offboarding/src/components/PlanDialog.vue` (leaver, last working day, cutoff time, successor picker, message, warnings, server errors shown verbatim), and `apps/offboarding/src/settings-users.ts` registering *Start offboarding* via `window.OCA.Settings.UserList.registerAction` (R13)
- [X] T060 [US1] Implement `apps/offboarding/lib/Listener/LoadUsersPageScriptsListener.php` (`OCA\Settings\Events\BeforeTemplateRenderedEvent` → load `offboarding-settings-users`) and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T061 [P] [US1] Vitest `apps/offboarding/src/components/PlanDialog.spec.ts`: payload shape, default cutoff time shown, server `403`/`409` errors displayed

**Checkpoint**: US1 works end to end (quickstart Scenario 1) and can be shipped as the MVP

---

## Phase 4: User Story 2 - Successor previews the handover before the leaver leaves (Priority: P1)

**Goal**: The successor sees a live, read-only "Handover from <leaver>" folder in every client, with the leaver's deleted files, versions and notes, personal folders hidden, and restricted onward sharing.

**Independent Test**: Create a plan, log in as the successor, check the preview folder in the web UI and over WebDAV; files open but cannot be changed, moved or deleted; folders marked personal (inserted directly for this test until US3) are absent; notes show in the sidebar; the folder disappears when the plan is cancelled (quickstart.md Scenario 2).

### Tests for User Story 2 ⚠️

- [X] T062 [P] [US2] Unit test `apps/offboarding/tests/Storage/PersonalFilterWrapperTest.php`: hidden paths return not-found for `file_exists`, `opendir`, `getMetaData`, `fopen`, `getDirectoryContent`; `PersonalFilterCache` filters `get`, `getFolderContents`, `getById`, `search*`, `getPathById` (FR-015)
- [X] T063 [P] [US2] Unit test `apps/offboarding/tests/Mount/PreviewMountProviderTest.php`: one mount per open plan (`in_handover`/`scheduled`) of the successor, name collision suffix stored in `data-model.md Plan.preview_mount_name`, no mount for other users or closed plans, permission mask READ|SHARE, mount not moveable, `data-model.md Plan.preview_opened_at` set once
- [X] T064 [P] [US2] Unit test `apps/offboarding/tests/Listener/PreviewShareGuardListenerTest.php`: user/group read-only shares allowed and recorded; link, mail, remote, federated, `UPDATE` or `SHARE` permission refused (FR-017)
- [X] T065 [P] [US2] Unit test `apps/offboarding/tests/Service/PreviewServiceTest.php`: trash filtered by `HiddenTrashItem` and current marks; versions only for visible nodes; notes only for visible folders, returned as plain strings; removal of preview shares on cancel or successor change (FR-018); `apps/offboarding/tests/Listener/PersonalTrashTrackerListenerTest.php`: deletions at or below a mark recorded, others not
- [X] T066 [P] [US2] Behat feature `build/integration/offboarding_features/preview.feature`: PROPFIND lists the preview for the successor; PUT/MOVE/DELETE in it return `403`; a marked folder is `404` by path and absent from listing and search; read-only share to another user succeeds, public link fails; cancel removes the folder and the preview share
- [X] T067 [P] [US2] Vitest `apps/offboarding/src/components/PreviewNotesTab.spec.ts`: note content `<b>hi</b>` is rendered as literal text (FR-019)

### Implementation for User Story 2

- [X] T068 [P] [US2] Implement `apps/offboarding/lib/Storage/PersonalFilterWrapper.php` (storage wrapper) and `apps/offboarding/lib/Storage/PersonalFilterCache.php` (`CacheWrapper`) using `PersonalMarkResolver` (R7) (makes T062 pass)
- [X] T069 [P] [US2] Create `apps/offboarding/lib/Db/PreviewShare.php` + `PreviewShareMapper.php` (`data-model.md PreviewShare.id`, `data-model.md PreviewShare.plan_id`, `data-model.md PreviewShare.successor_uid`, `data-model.md PreviewShare.share_id`, `data-model.md PreviewShare.created_at`)
- [X] T070 [US2] Implement `apps/offboarding/lib/Mount/PreviewMount.php` (non-moveable `MountPoint`) and `apps/offboarding/lib/Mount/PreviewMountProvider.php` (`IMountProvider`: `Jail(files)` → `PersonalFilterWrapper` → `PermissionsMask(READ|SHARE)`, name "Handover from <display name>" with ` (n)` suffix stored in `data-model.md Plan.preview_mount_name`, record `data-model.md Plan.preview_opened_at`); register in `apps/offboarding/lib/AppInfo/Application.php` (depends on T068; makes T063 pass)
- [X] T071 [US2] Implement `apps/offboarding/lib/Listener/PreviewShareGuardListener.php` (`BeforeShareCreatedEvent`, R7) and record accepted shares via `PreviewShareMapper`; register in `apps/offboarding/lib/AppInfo/Application.php` (depends on T069, T070; makes T064 pass)
- [X] T072 [P] [US2] Implement `apps/offboarding/lib/Listener/PersonalTrashTrackerListener.php` (`BeforeNodeDeletedEvent` while the leaver has an open plan and the node is at or below a mark → insert `HiddenTrashItem` keyed by `data-model.md HiddenTrashItem.file_id`); register in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T073 [US2] Implement `apps/offboarding/lib/Service/PreviewService.php` (R8): list filtered trash via `ITrashManager::listTrashRoot`, stream trash item, list/stream versions via `IVersionManager` for visible nodes only, notes for visible folders, `removePreviewShares(plan, successorUid)` (depends on T069, T072; makes T065 pass)
- [X] T074 [US2] Call `PreviewService::removePreviewShares` from `apps/offboarding/lib/Service/PlanService.php` on cancel and on successor change (FR-018) (depends on T073)
- [X] T075 [US2] Implement `apps/offboarding/lib/Listener/MountCacheListener.php` (refresh successor and previous successor mounts through `IUserMountCache` on `PlanCreated`/`PlanUpdated`/`PlanCancelled`/`CutoffStarted`, contracts/events.md) and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T076 [US2] Implement `apps/offboarding/lib/Controller/PreviewController.php` (OCS `GET /preview`, `/preview/{planId}/notes`, `/preview/{planId}/trash`, `/preview/{planId}/versions/{fileId}`; `404` unless the caller is the current successor of an open plan) and add the trash and version download routes to `apps/offboarding/lib/Controller/DownloadController.php` (depends on T073)
- [X] T077 [US2] Frontend in `apps/offboarding/src/files-init.ts` + `apps/offboarding/src/services/preview.ts` + `apps/offboarding/src/components/PreviewNotesTab.vue` (sidebar tab for notes and versions, text-only rendering) + `apps/offboarding/src/views/LeaverTrashView.vue` (*Deleted files of <leaver>* navigation view, open/download only) (R8, R13) (makes T067 pass)
- [X] T078 [US2] Implement `apps/offboarding/lib/Listener/LoadFilesScriptsListener.php` (`OCA\Files\Event\LoadAdditionalScriptsEvent` → load `offboarding-files-init`) and register it in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T079 [US2] Drop `PreviewShare` rows (keeping the shares) after step 4 in `apps/offboarding/lib/Cutoff/Step/TransferOutgoingSharesStep.php` and cover it in `apps/offboarding/tests/Cutoff/Step/TransferOutgoingSharesStepTest.php` (FR-018 at cutoff)

**Checkpoint**: US1 and US2 work; the preview honours marks inserted directly in the database

---

## Phase 5: User Story 3 - Leaver keeps personal data personal (Priority: P2)

**Goal**: The leaver sees *My offboarding*, marks personal folders, writes notes, downloads a personal ZIP and is reminded; personal folders are purged at cutoff (step 2) and others only see count and size.

**Independent Test**: As the leaver, mark a folder personal, add a note on another folder and download the ZIP. As successor and team lead only count and size are visible. After cutoff the folder is gone from the successor's files, the leaver's trash and versions (quickstart.md Scenario 3).

### Tests for User Story 3 ⚠️

- [X] T080 [P] [US3] Unit test `apps/offboarding/tests/Service/PersonalFolderServiceTest.php`: mark/unmark only by the leaver and only before cutoff (FR-010); refuse home root, files, shared-in, external and group-folder nodes (`not_a_folder`, `home_root`, `not_owned`); aggregates count nested marks once; reminder trigger for plans with < 3 days left
- [X] T081 [P] [US3] Unit test `apps/offboarding/tests/Service/NoteServiceTest.php`: leaver only, before cutoff, `personal_folder` refusal, length per `data-model.md Note.content`, create/replace/delete
- [X] T082 [P] [US3] Unit test `apps/offboarding/tests/Cutoff/Step/PurgePersonalStepTest.php`: shares inside marked folders (incl. links) deleted and counted; folders deleted without reaching trash; trash items from `HiddenTrashItem` and versions removed; already-gone folders count as done (idempotent)
- [X] T083 [P] [US3] Unit test `apps/offboarding/tests/Controller/MeControllerTest.php` and `apps/offboarding/tests/BackgroundJob/PersonalReminderJobTest.php`: `404` without open plan, `409 cutoff_started`, personal list only to the leaver; ZIP route `404` for others; reminder sent once (`data-model.md Plan.personal_reminder_sent_at`)
- [X] T084 [P] [US3] Behat feature `build/integration/offboarding_features/personal.feature`: leaver marks a folder via OCS, refusals for root/file/shared-in folder, successor gets `404` by path and only count/size in the plan, ZIP denied to the successor, after cutoff the folder is absent from successor files and leaver trash

### Implementation for User Story 3

- [X] T085 [US3] Implement `apps/offboarding/lib/Service/PersonalFolderService.php` (R9): `mark`/`unmark` with validation for `data-model.md PersonalMark.file_id` (owned folder in `IHomeStorage`, not root, not shared/external), `data-model.md PersonalMark.marked_at`, `aggregate(plan)` returning count/size over `PersonalMarkResolver::topLevelMarks()`, `streamZip(leaver)` with `OC\Streamer` (one top folder per mark, de-duplicated names); audit entries (makes T080 pass)
- [X] T086 [P] [US3] Implement `apps/offboarding/lib/Service/NoteService.php` (create/replace/delete, `data-model.md Note.content` plain text, `data-model.md Note.file_id` must not be personal; leaver only, before cutoff) (makes T081 pass)
- [X] T087 [US3] Add `personal` aggregates from `PersonalFolderService::aggregate` to `apps/offboarding/lib/Service/PlanSummaryService.php` (FR-022) (depends on T085)
- [X] T088 [US3] Implement `apps/offboarding/lib/Controller/MeController.php` (OCS `GET /me/plan` with privacy-notice flag, `GET/POST /me/personal`, `DELETE /me/personal/{fileId}`, `GET /me/notes`, `PUT/DELETE /me/notes/{fileId}`) and the ZIP route `GET /index.php/apps/offboarding/personal/download` in `apps/offboarding/lib/Controller/DownloadController.php` (depends on T085, T086; makes T083 controller part pass)
- [X] T089 [P] [US3] Implement `apps/offboarding/lib/BackgroundJob/PersonalReminderJob.php` (`TimedJob` 1 h, FR-023, sets `data-model.md Plan.personal_reminder_sent_at`), add the *personal reminder* subject to `apps/offboarding/lib/Notification/Notifier.php` and `apps/offboarding/lib/Service/MailService.php`, and register the job in `apps/offboarding/appinfo/info.xml`
- [X] T090 [US3] Implement `apps/offboarding/lib/Listener/PersonalPurgeListener.php` (`MoveToTrashEvent` → `disableTrashBin()` for nodes in folders being purged) and `apps/offboarding/lib/Cutoff/Step/PurgePersonalStep.php` (R6 step 2: delete shares in and on marked folders, delete folders bypassing trash, remove `HiddenTrashItem` trash entries via `ITrashManager::removeItem`, delete versions via `IVersionManager`, record `personal` counts/size/`shares_deleted` in `data-model.md PlanStep.state`); register the listener and step 2 in `apps/offboarding/lib/AppInfo/Application.php` (makes T082 pass)
- [X] T091 [US3] Add the `personal` block (count, size, shares_deleted) to `data-model.md Report.data` in `apps/offboarding/lib/Service/ReportService.php` and assert it in `apps/offboarding/tests/Cutoff/Step/SendReportStepTest.php` (depends on T090)
- [X] T092 [US3] Create `apps/offboarding/lib/Settings/Personal.php`, `apps/offboarding/lib/Sections/PersonalSection.php` (shown only for a leaver with an open plan), `apps/offboarding/templates/personal.php`, and register them in `apps/offboarding/appinfo/info.xml`
- [X] T093 [US3] Frontend *My offboarding* in `apps/offboarding/src/personal-settings.ts`, `apps/offboarding/src/views/MyOffboarding.vue` (summary, FR-020 privacy notice, personal list with unmark, notes editor, ZIP button, plans I'm involved in) and `apps/offboarding/src/services/me.ts`
- [X] T094 [US3] Add the *Mark as personal* / *Unmark personal* file action (owned home folders only, leaver with open plan only) to `apps/offboarding/src/files-init.ts` in `apps/offboarding/src/files_actions/markPersonalAction.ts`, with Vitest `apps/offboarding/src/files_actions/markPersonalAction.spec.ts` (enabled/disabled conditions)

**Checkpoint**: US1–US3 work; US2 can be released

---

## Phase 6: User Story 4 - HR system drives offboarding through a connector (Priority: P2)

**Goal**: Signed HR events create, update or cancel plans that behave like manual ones; status changes are reported back by SSRF-restricted callbacks and signed polling.

**Independent Test**: Create a connector, send a signed `leaver.created`, then `leaver.updated` and `leaver.cancelled`, check the plan each time, and verify one callback per change and the same status through polling (quickstart.md Scenario 4).

### Tests for User Story 4 ⚠️

- [X] T095 [P] [US4] Unit test `apps/offboarding/tests/Service/SignatureServiceTest.php`: valid event and poll signatures, wrong secret, missing header, body replayed with a new timestamp, `±301 s` rejected and `±300 s` accepted, `hash_equals` path, canonical poll path without web root/`index.php`/query
- [X] T096 [P] [US4] Unit test `apps/offboarding/tests/Service/AccountMatcherTest.php`: case-insensitive match; only verified or not-user-changeable emails count; `no_match`, `ambiguous`, `successor_disabled`, `protected_account` (FR-043, FR-044)
- [X] T097 [P] [US4] Unit test `apps/offboarding/tests/Service/HrEventProcessorTest.php`: field mapping via JSON pointers per `data-model.md Connector.field_mapping`; payload validation (`invalid_payload` + field); created/updated/cancelled delegate to `PlanService` with connector creator; `no_open_plan`; `cutoff_started` refusal queues a status callback; duplicate `event_id` returns the original plan; `hr_event_ids` maintained on the plan (`data-model.md Plan.hr_event_ids`)
- [X] T098 [P] [US4] Unit test `apps/offboarding/tests/Service/CallbackServiceTest.php`: target selection (event URL only if host allowed, else default, else none + `callback_host_not_allowed`); scheme rules with `data-model.md Connector.allow_local`; `allow_redirects` false and 3xx counted as failure; backoff +1/+5/+15/+60 min then hourly until 24 h, then `gave_up`; payload has only `{event_id, plan_id, status, step, message}` with fixed codes; excerpt truncated per `data-model.md HrEvent.last_cb_excerpt`
- [X] T099 [P] [US4] Unit test `apps/offboarding/tests/Service/ConnectorServiceTest.php`: create returns secret once and stores `ICrypto` ciphertext; rotate keeps state and invalidates old secret; validation of `data-model.md Connector.name`, `data-model.md Connector.allowed_hosts`, `data-model.md Connector.default_callback_url`, `data-model.md Connector.product`; delete removes events and callbacks, plans keep `source_label`; audit messages never contain the secret
- [X] T100 [P] [US4] Unit test `apps/offboarding/tests/Controller/HrEndpointControllerTest.php`: full state table of contracts/hr-connector-api.md (unknown 404, paused 423 nothing stored, setup unsigned → `sample` 202, setup signed → live, live invalid → 401 `rejected` without payload, duplicate 200, 64 KB limit 413); poll requires signature in every state and never returns the response excerpt; brute-force attempt registered on failures
- [X] T101 [P] [US4] Behat feature `build/integration/offboarding_features/hr_connector.feature`: create connector via OCS, unsigned sample, signed create → plan "From HR (generic)", duplicate, stale timestamp 401, update and cancel, protected account unmatched, signed and unsigned poll, rotate secret

### Implementation for User Story 4

- [X] T102 [P] [US4] Create `apps/offboarding/lib/Db/Connector.php` + `ConnectorMapper.php` (`findByPublicId`) with `data-model.md Connector.public_id`, `data-model.md Connector.name`, `data-model.md Connector.product`, `data-model.md Connector.field_mapping`, `data-model.md Connector.secret_enc`, `data-model.md Connector.state`, `data-model.md Connector.default_callback_url`, `data-model.md Connector.allowed_hosts`, `data-model.md Connector.allow_local`, `data-model.md Connector.id` (internal only, never exposed), `data-model.md Connector.created_by`, `data-model.md Connector.created_at`, `data-model.md Connector.updated_at`
- [X] T103 [P] [US4] Create `apps/offboarding/lib/Db/HrEvent.php` + `HrEventMapper.php` (`findByConnectorAndEventId`, `findLog(limit, offset)`, `prune(connectorId, 500)` per R17) with `data-model.md HrEvent.hr_event_id`, `data-model.md HrEvent.type`, `data-model.md HrEvent.payload`, `data-model.md HrEvent.signature_result`, `data-model.md HrEvent.status`, `data-model.md HrEvent.reason`, `data-model.md HrEvent.callback_url`, `data-model.md HrEvent.last_cb_status`, `data-model.md HrEvent.last_cb_excerpt`, `data-model.md HrEvent.id`, `data-model.md HrEvent.connector_id`, `data-model.md HrEvent.plan_id`, `data-model.md HrEvent.last_cb_at`, `data-model.md HrEvent.received_at`
- [X] T104 [P] [US4] Create `apps/offboarding/lib/Db/Callback.php` + `CallbackMapper.php` (`findDue(now)`) with `data-model.md Callback.url`, `data-model.md Callback.payload`, `data-model.md Callback.status`, `data-model.md Callback.attempts`, `data-model.md Callback.first_attempt_at`, `data-model.md Callback.next_attempt_at`, `data-model.md Callback.id`, `data-model.md Callback.connector_id`, `data-model.md Callback.hr_event_row_id`
- [X] T105 [P] [US4] Implement `apps/offboarding/lib/Service/SignatureService.php` (R14 event and poll schemes, 300 s window, `hash_equals`, `sign()` for outgoing callbacks) and `apps/offboarding/lib/Http/RawBodyReader.php` (single read of `php://input`, 64 KB cap) (makes T095 pass)
- [X] T106 [P] [US4] Implement `apps/offboarding/lib/Service/AccountMatcher.php` (R15) (makes T096 pass)
- [X] T107 [US4] Implement `apps/offboarding/lib/Service/ConnectorService.php` (create with `ISecureRandom` public ID and secret, `ICrypto` storage, presets `generic`/`personio`/`bamboohr`/`hibob` as constants, update, pause/resume, rotate, delete, `markLive`, audit for create/pause/delete/rotate/state change) (depends on T102, T103, T104; makes T099 pass)
- [X] T108 [US4] Extend `apps/offboarding/lib/Service/PlanService.php` with connector-sourced `save/update/cancel` (creator `connector`, `data-model.md Plan.source_type`, `data-model.md Plan.connector_id`, `data-model.md Plan.source_label`, `data-model.md Plan.hr_event_ids`; manual plan taken over by the connector is audit-logged) and update `apps/offboarding/tests/Service/PlanServiceTest.php` accordingly
- [X] T109 [US4] Implement `apps/offboarding/lib/Service/HrEventProcessor.php` (mapping, validation, idempotency, matching, plan operations, `HrEvent` status/reason, delivery-log pruning) (depends on T103, T106, T108; makes T097 pass)
- [X] T110 [US4] Implement `apps/offboarding/lib/Service/CallbackService.php` (enqueue with payload codes from contracts/hr-connector-api.md, host policy, send via `IClientService` with `allow_redirects` false and `nextcloud.allow_local_address`, signed headers, backoff, write last attempt to `HrEvent`) and `apps/offboarding/lib/BackgroundJob/CallbackDispatchJob.php` (`TimedJob` 60 s); register the job in `apps/offboarding/appinfo/info.xml` (depends on T104, T105; makes T098 pass)
- [X] T111 [US4] Implement `apps/offboarding/lib/Listener/CallbackEnqueueListener.php` (all plan events + `PlanStatusChangedEvent` for connector plans) and register it in `apps/offboarding/lib/AppInfo/Application.php` (depends on T110)
- [X] T112 [US4] Implement `apps/offboarding/lib/Controller/HrEndpointController.php` (`POST`/`GET /index.php/apps/offboarding/hr/v1/connectors/{connectorId}/events[/{eventId}]`, `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 60, period: 60)]`, `#[BruteForceProtection(action: 'offboarding_hr')]`, state table of contracts/hr-connector-api.md) (depends on T105, T107, T109; makes T100 pass)
- [X] T113 [US4] Implement connector routes in `apps/offboarding/lib/Controller/AdminController.php` (`GET/POST /admin/connectors`, `PUT /admin/connectors/{publicId}` with `#[PasswordConfirmationRequired]` when `allowLocal` changes, `pause`/`resume`, `rotate-secret`, `DELETE`, `test`, `events`, `GET /admin/presets`; all `#[AuthorizedAdminSetting(settings: Admin::class)]` + `PermissionService` re-check) with tests in `apps/offboarding/tests/Controller/AdminControllerTest.php` (depends on T107)
- [X] T114 [P] [US4] Implement `apps/offboarding/lib/BackgroundJob/EventLogCleanupJob.php` (daily, enforces 500 rows per connector, R17), register it in `apps/offboarding/appinfo/info.xml`, and test it in `apps/offboarding/tests/BackgroundJob/EventLogCleanupJobTest.php` (`@group DB`)
- [X] T115 [US4] Frontend connectors in `apps/offboarding/src/components/ConnectorList.vue`, `apps/offboarding/src/components/ConnectorEditor.vue` (secret shown once, rotate, pause, delete with password confirmation), `apps/offboarding/src/components/DeliveryLog.vue` (payload, signature result, status, reason, callback excerpt) and `apps/offboarding/src/services/connectors.ts`, mounted from `apps/offboarding/src/admin-settings.ts`
- [X] T116 [US4] Show "From HR (<product>)" source labels in `apps/offboarding/src/components/PlanDialog.vue` and the *My offboarding* view `apps/offboarding/src/views/MyOffboarding.vue`

**Checkpoint**: HR-driven plans work end to end alongside manual ones

---

## Phase 7: User Story 5 - Admins configure, monitor and recover offboarding (Priority: P3)

**Goal**: A delegatable *Offboarding* admin section with defaults, all plans, retry; occ commands for retry, connectors and stats; full audit trail.

**Independent Test**: Delegate the section to a group, change the default cutoff time and confirm new plans use it, turn off team leads and confirm a group admin is refused, force a step failure and retry from the UI and from occ (quickstart.md Scenario 5).

### Tests for User Story 5 ⚠️

- [X] T117 [P] [US5] Unit test settings routes in `apps/offboarding/tests/Controller/AdminControllerTest.php`: `GET/PUT /admin/settings` validates `HH:MM` and template length ≤ 1000; non-admin non-delegated users refused; delegated users cannot reach other admin sections through this app
- [X] T118 [P] [US5] Unit tests `apps/offboarding/tests/Command/RetryPlanTest.php` (exit codes 0/1/2/3, `--background` queues instead of running inline, audit actor `occ`), `apps/offboarding/tests/Command/ListConnectorsTest.php` (never prints the secret), `apps/offboarding/tests/Service/StatisticsServiceTest.php` (aggregates only, no identities, FR-057)
- [X] T119 [P] [US5] Behat feature `build/integration/offboarding_features/admin.feature`: delegated HR-IT member changes default cutoff time, team-lead switch off refuses a group admin, failed plan retried via `occ offboarding:retry` reaches `completed` and the report lists the retried step

### Implementation for User Story 5

- [X] T120 [US5] Implement settings routes `GET/PUT /admin/settings` in `apps/offboarding/lib/Controller/AdminController.php` (read/write `team_leads_enabled`, `default_cutoff_time`, `ooo_template` through `IAppConfig` with the lexicon types; audit the change)
- [X] T121 [P] [US5] Implement `apps/offboarding/lib/Command/RetryPlan.php` (`offboarding:retry <planId> [--background]`, inline progress per step via `CutoffRunner`) and `apps/offboarding/lib/Command/ListConnectors.php` (`offboarding:connectors:list`, contracts/occ-commands.md); register both in `apps/offboarding/appinfo/info.xml` (ListConnectors depends on US4 T102)
- [X] T122 [P] [US5] Implement `apps/offboarding/lib/Service/StatisticsService.php` and `apps/offboarding/lib/Command/Stats.php` (`offboarding:stats`, R18) and register the command in `apps/offboarding/appinfo/info.xml`
- [X] T123 [US5] Frontend admin section in `apps/offboarding/src/admin-settings.ts`, `apps/offboarding/src/views/AdminSettings.vue` (defaults form, plans table with status/current step/source and *Retry* for failed plans, connectors from US4) and `apps/offboarding/src/services/admin.ts`, with Vitest `apps/offboarding/src/views/AdminSettings.spec.ts` (retry only on `failed`, validation errors shown)
- [X] T124 [US5] Audit completeness check: add any missing `AuditLogger` calls so plan create/update/cancel, cutoff start, every step done/failed, retries, and connector create/pause/delete/rotate/state change are logged (FR-055) in `apps/offboarding/lib/Service/PlanService.php`, `apps/offboarding/lib/Cutoff/CutoffRunner.php` and `apps/offboarding/lib/Service/ConnectorService.php`, and assert them in `apps/offboarding/tests/Service/AuditLoggerTest.php`

**Checkpoint**: All user stories are independently functional

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Generated artefacts, static checks, and live validation

- [X] T125 Run `build/autoloaderchecker.sh` and regenerate `apps/offboarding/composer/composer/autoload_classmap.php` / `autoload_static.php` until it passes
- [X] T126 [P] Generate `apps/offboarding/openapi.json` (+ `openapi.json.license`) with `composer run openapi` and commit the result; verify `git diff --exit-code apps/offboarding/openapi.json` after a second run
- [X] T127 [P] Run `composer run psalm` and `composer run cs:check` and fix findings in `apps/offboarding/lib/` and `apps/files/lib/Service/OwnershipTransferService.php`
- [X] T128 [P] Run `npm run lint` and `npm run test -- apps/offboarding` and fix findings in `apps/offboarding/src/`
- [X] T129 Security review of `apps/offboarding/lib/Controller/HrEndpointController.php`, `apps/offboarding/lib/Service/CallbackService.php`, `apps/offboarding/lib/Service/PermissionService.php` and `apps/offboarding/lib/Storage/PersonalFilterWrapper.php` against FR-008–FR-012, FR-015, FR-039–FR-047 (permission checks before actions, no personal names in any non-leaver response, secret never logged); findings go to the contributor, not to public issues (AGENTS.md *Security*)
- [X] T130 Run the full suites: `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests`, `NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php`, and `cd build/integration && ./run.sh offboarding_features/`
- [X] T131 Validate quickstart.md Scenarios 1–5 on a live instance (`specs/001-offboarding-handover/quickstart.md`) and hand the contributor the same steps to repeat themselves (AGENTS.md *Tests*)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational and on US1's `PlanService` (T038) for plans to exist; T079 depends on US1 T045
- **US3 (Phase 5)**: depends on Foundational and US1 (plan, runner, report); T094 edits `files-init.ts`, so it runs after US2 T077
- **US4 (Phase 6)**: depends on Foundational and US1 `PlanService` (T038); independent of US2/US3
- **US5 (Phase 7)**: depends on US1 (runner, retry); T121 `ListConnectors` and the connectors part of T123 depend on US4
- **Polish (Phase 8)**: after all chosen stories

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─→ US2 ──→ US3 (files-init.ts, release gate for US2)
                            ├─→ US4 ──┐
                            └─────────┴─→ US5
```

- **Release gate**: US2 may be merged before US3 but must not be released without US3 (plan.md *Delivery slicing*).

### Within Each User Story

- Tests first, and they must fail before implementation
- Entities/mappers → services → steps/listeners → controllers → frontend
- `apps/offboarding/lib/AppInfo/Application.php` and `apps/offboarding/appinfo/info.xml` are shared files: registration tasks that edit them are not marked [P] against each other

### Parallel Opportunities

- Setup: T002–T007 in parallel after T001
- Foundational: tests T008–T011 together; T013, T014, T017, T018, T020, T021, T023, T025 together
- US1: tests T026–T033 together; entities T035–T037 together; steps T043–T048 together after T034/T041
- US2: tests T062–T067 together; T068, T069, T072 together
- US3: tests T080–T084 together; T086 and T089 alongside T085
- US4: tests T095–T101 together; entities T102–T104 and services T105–T106 together
- US5: tests T117–T119 together; T121, T122 together
- With several developers, US2 and US4 can proceed in parallel once US1 T038 is done

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Extend apps/files/tests/Service/OwnershipTransferServiceTest.php"
Task: "Unit test apps/offboarding/tests/Service/PlanServiceTest.php"
Task: "Unit test apps/offboarding/tests/Cutoff/CutoffRunnerTest.php"
Task: "DB test apps/offboarding/tests/BackgroundJob/CutoffSchedulerJobTest.php"
Task: "Unit tests in apps/offboarding/tests/Cutoff/Step/"

# Launch the independent cutoff steps together (after T034 and T041):
Task: "DisableAccountStep in apps/offboarding/lib/Cutoff/Step/DisableAccountStep.php"
Task: "TransferFilesStep in apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php"
Task: "HandOverRolesStep in apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php"
Task: "SetOutOfOfficeStep in apps/offboarding/lib/Cutoff/Step/SetOutOfOfficeStep.php"
```

## Parallel Example: User Story 2

```bash
Task: "PersonalFilterWrapper + PersonalFilterCache in apps/offboarding/lib/Storage/"
Task: "PreviewShare entity + mapper in apps/offboarding/lib/Db/"
Task: "PersonalTrashTrackerListener in apps/offboarding/lib/Listener/PersonalTrashTrackerListener.php"
```

## Parallel Example: User Story 4

```bash
Task: "Connector entity + mapper in apps/offboarding/lib/Db/Connector.php"
Task: "HrEvent entity + mapper in apps/offboarding/lib/Db/HrEvent.php"
Task: "Callback entity + mapper in apps/offboarding/lib/Db/Callback.php"
Task: "SignatureService in apps/offboarding/lib/Service/SignatureService.php"
Task: "AccountMatcher in apps/offboarding/lib/Service/AccountMatcher.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup and Phase 2 Foundational
2. Phase 3 US1 (preceded by the `OwnershipTransferService` extension T026/T034, which is its own `refactor(files)` PR per plan.md)
3. **STOP and VALIDATE** with quickstart.md Scenario 1
4. Demo to design partners

### Incremental Delivery (maps to plan.md *Delivery slicing*)

1. Design ticket (plan.md, before any code)
2. PR `refactor(files)`: T026, T034
3. PR `feat(offboarding)` skeleton + plans: Setup, Foundational, US1 T027, T031, T035–T040, T053–T058
4. PR `feat(offboarding)` cutoff engine: remaining US1 tasks
5. PR US2 preview (merge allowed, release gated on US3)
6. PR US3 personal folders
7. PR US4 HR connector
8. PR US5 admin + frontend surfaces (may be split per surface)

Warn the contributor before any PR grows toward several thousand changed lines (AGENTS.md).

### Parallel Team Strategy

1. Team completes Setup + Foundational + US1 core (`PlanService`)
2. Then: Developer A on US2 → US3, Developer B on US4, Developer C on US1 frontend and US5

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Commits follow Conventional Commits with the `Assisted-by` trailer; the contributor adds `Signed-off-by` (AGENTS.md)
- Code comments describe the code, never the process that produced it
- Stop at any checkpoint to validate the story on its own
