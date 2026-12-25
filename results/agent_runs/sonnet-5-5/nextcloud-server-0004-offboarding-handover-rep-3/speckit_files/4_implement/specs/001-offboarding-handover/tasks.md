---

description: "Task list for Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ocs-api.md, contracts/hr-events.openapi.yaml, quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for every logic change (PHPUnit per service, Behat for OCS/WebDAV, Vitest for Vue). Test tasks come before the implementation they cover and must fail first.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root. `apps/offboarding/` is the new app (namespace `OCA\Offboarding`). Every new PHP/TS/Vue file needs the SPDX AGPL-3.0-or-later header from `AGENTS.md`. Constrained fields are cited as `data-model.md` `table.field`.

**Delivery note**: plan.md warns the feature will exceed several thousand lines and recommends a discussion ticket first. The suggested PR split maps to phases: (1) Phases 1-3 + 8 report parts; (2) Phases 4-5; (3) Phase 6; (4) Phase 7; (5) Phase 8.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story (US1 to US6)

---

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Create the app skeleton `apps/offboarding/` (modelled on `apps/files_reminders`) with `appinfo/info.xml` (nextcloud min/max 36, dependency on `dav`, background jobs, commands, settings, repair step, namespace `OCA\Offboarding`) and `lib/AppInfo/Application.php`
- [X] T002 [P] Create empty `apps/offboarding/appinfo/routes.php` and the test scaffolding `apps/offboarding/tests/bootstrap.php` and `apps/offboarding/phpunit.xml`
- [X] T003 [P] Add `"offboarding"` to the `defaultEnabled` and shipped lists in `core/shipped.json` (FR-047)
- [X] T004 [P] Create frontend scaffolding in `apps/offboarding/` (`package.json` entries or root build config, `src/main` entry points, `vitest` config, l10n directory) following `apps/files_reminders`
- [X] T005 Run `build/autoloaderchecker.sh` and commit the generated `apps/offboarding/composer/` autoloader

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, entities, permissions, audit and events used by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Write migration `apps/offboarding/lib/Migration/Version001000Date20261224000000.php` creating `offboarding_plans`, `offboarding_steps`, `offboarding_personal`, `offboarding_notes`, `offboarding_preview_shares`, `offboarding_connectors`, `offboarding_hr_events`, `offboarding_reports` per `data-model.md`; honour `offboarding_plans.leaver_uid`, `offboarding_plans.cutoff_time`, `offboarding_plans.last_working_day`, `offboarding_plans.status`, `offboarding_plans.source`, `offboarding_plans.current_step` and the unique `offboarding_plans.open_key` index (FR-003); unique indexes on `offboarding_steps` (plan_id, step_no), `offboarding_personal` (plan_id, file_id), `offboarding_notes` (plan_id, file_id), `offboarding_hr_events` (connector_id, event_id), `offboarding_reports.plan_id`; index `offboarding_plans.cutoff_at`
- [X] T007 [P] Create `Plan` entity and `PlanMapper` in `apps/offboarding/lib/Db/Plan.php`, `apps/offboarding/lib/Db/PlanMapper.php` including the atomic `scheduled|in_handover` to `executing` compare-and-set UPDATE (R5) and `open_key` handling for `offboarding_plans.open_key`
- [X] T008 [P] Create `Step` result entity and mapper in `apps/offboarding/lib/Db/StepResult.php`, `apps/offboarding/lib/Db/StepResultMapper.php` (`offboarding_steps.step_no`, `offboarding_steps.status`)
- [X] T009 [P] Create `PersonalFolder`, `Note` and `PreviewShare` entities and mappers in `apps/offboarding/lib/Db/` (`offboarding_personal.file_id`, `offboarding_notes.file_id`, `offboarding_preview_shares.relative_path`)
- [X] T010 [P] Create `Connector`, `HrEvent` and `Report` entities and mappers in `apps/offboarding/lib/Db/` (`offboarding_connectors.state`, `offboarding_hr_events.status`, `offboarding_hr_events.type`)
- [X] T011 [P] Unit tests for `PermissionService` in `apps/offboarding/tests/Unit/Service/PermissionServiceTest.php` covering FR-009 to FR-012: admin, offboarding admin group, delegated user admin (non-admin leavers only), team lead with setting on/off, `ISubAdmin::isUserAccessible`, admin leaver, view rights, leaver-only checks
- [X] T012 Implement `PermissionService` (`canManage`, `canView`, `isLeaver`, `canRetry`) in `apps/offboarding/lib/Service/PermissionService.php` (R10)
- [X] T013 [P] Create typed OCP events `PlanCreatedEvent`, `PlanUpdatedEvent`, `PlanCancelledEvent`, `CutoffStartedEvent`, `CutoffCompletedEvent` (plan id, leaver uid, successor uid) in `lib/public/` under the appropriate `OCP\Offboarding` namespace or `apps/offboarding/lib/Events/` (FR-045), and run `build/autoloaderchecker.sh` if `lib/public` is used
- [X] T014 [P] Unit tests for `SettingsService` in `apps/offboarding/tests/Unit/Service/SettingsServiceTest.php` (defaults: `team_leads_can_start` yes, `default_cutoff_time` 18:00, `ooo_template`, `offboarding_admin_group`, `callback_allowlist`)
- [X] T015 Implement `SettingsService` over `IAppConfig` in `apps/offboarding/lib/Service/SettingsService.php`
- [X] T016 [P] Unit tests for `AuditLogger` in `apps/offboarding/tests/Unit/Service/AuditLoggerTest.php` (actor or connector named in each entry)
- [X] T017 Implement `AuditLogger` dispatching the typed events in `apps/offboarding/lib/Service/AuditLogger.php` and add a listener class `apps/admin_audit/lib/Actions/Offboarding.php` registered in `apps/admin_audit/lib/AppInfo/Application.php` (FR-043, R15)
- [X] T018 Register services, listeners and the notifier skeleton in `apps/offboarding/lib/AppInfo/Application.php`

**Checkpoint**: Foundation ready

---

## Phase 3: User Story 1 - Team lead or admin plans a handover and cutoff completes it (Priority: P1) 🎯 MVP

**Goal**: Create/update/cancel a plan, notify parties, run the ordered resumable cutoff (steps 1, 3, 4, 7, 8 here; steps 2, 5, 6 are added by US3/US4 into the same runner), and produce a handover report.

**Independent Test**: Start a plan for a test user with a successor and last working day today; verify disabled account, files under the successor, shares and public links working, out-of-office active, report to creator and successor (quickstart Scenario 1 steps 1-4).

### Tests for User Story 1

- [X] T019 [P] [US1] Unit tests for `PlanService` in `apps/offboarding/tests/Unit/Service/PlanServiceTest.php`: successor validation (enabled, not leaver, no circular handover), deleted leaver refused, one open plan per leaver update (FR-003), immediate cutoff when date is today/past with confirmation requirement, edit/cancel refused once executing, `cutoff_at` resolved in instance time zone (R18)
- [X] T020 [P] [US1] Integration test for concurrent plan creation (unique `offboarding_plans.open_key` yields one open plan) in `apps/offboarding/tests/Integration/PlanConcurrencyTest.php`
- [X] T021 [P] [US1] Unit tests for `CutoffRunner` in `apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php`: order, per-step recording, failure halts and sets `failed`, resume skips done steps, atomic start, successor re-validated at cutoff, no signed-in actor needed
- [X] T022 [P] [US1] Unit tests for steps in `apps/offboarding/tests/Unit/Cutoff/DisableAccountStepTest.php`, `MoveFilesStepTest.php`, `RecreateSharesStepTest.php`, `OutOfOfficeStepTest.php` (already-disabled account counts as done; quota failure fails safely; email/federated/group/public-link shares survive with tokens kept; preview shares carried over by relative path)
- [X] T023 [P] [US1] Unit tests for `ReportBuilder` in `apps/offboarding/tests/Unit/Report/ReportBuilderTest.php` and notification-failure recording
- [X] T024 [P] [US1] Behat scenarios for plan create/update/cancel, permission refusals and immediate cutoff in `build/integration/features/offboarding.feature`
- [X] T025 [P] [US1] Vitest specs for the start dialog and "My offboarding" in `apps/offboarding/src/components/StartOffboardingDialog.spec.ts` and `MyOffboarding.spec.ts`

### Implementation for User Story 1

- [X] T026 [US1] Implement `PlanService` (create/update/cancel, validation, `open_key` management, `cutoff_at`, events and audit calls) in `apps/offboarding/lib/Service/PlanService.php`
- [X] T027 [US1] Implement `Step` interface and `CutoffRunner` (ordered registry, per-step persistence, atomic CAS start, halt on failure, resume) in `apps/offboarding/lib/Cutoff/Step.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php`
- [X] T028 [P] [US1] Implement step 1 `DisableAccountStep` (`IUser::setEnabled(false)`, `IProvider` token invalidation and remote wipe marking before invalidation, R14) in `apps/offboarding/lib/Cutoff/DisableAccountStep.php`
- [X] T029 [P] [US1] Implement step 3 `MoveFilesStep` calling `OCA\Files\Service\OwnershipTransferService::transfer()` with `move: true` and destination "Handover from <leaver> (<date>)" (R2) in `apps/offboarding/lib/Cutoff/MoveFilesStep.php`; surface the unready-successor/encryption error as a clear failed step
- [X] T030 [US1] Implement step 4 `RecreateSharesStep`: verify email, federated, group and public-link shares survive the transfer, fill gaps in the app only, and re-create preview shares from `offboarding_preview_shares` by relative path (FR-015, R3) in `apps/offboarding/lib/Cutoff/RecreateSharesStep.php`
- [X] T031 [P] [US1] Implement step 7 `OutOfOfficeStep` via `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence` with the `{name}`, `{organisation}`, `{successor}` template (R13) in `apps/offboarding/lib/Cutoff/OutOfOfficeStep.php`
- [X] T032 [US1] Implement `ReportBuilder` and step 8 `HandoverReportStep` (store `offboarding_reports.data`, in-app notification and email to creator and successor; for connector plans, successor and offboarding admins) in `apps/offboarding/lib/Report/ReportBuilder.php` and `apps/offboarding/lib/Cutoff/HandoverReportStep.php`
- [X] T033 [US1] Implement `PlanTickJob` (TimedJob, 1 minute, queues due plans) and `CutoffJob` (QueuedJob) in `apps/offboarding/lib/BackgroundJob/PlanTickJob.php` and `apps/offboarding/lib/BackgroundJob/CutoffJob.php`; queue immediately at save time for immediate cutoff
- [X] T034 [P] [US1] Implement `Notifier` for plan created/changed/successor named/report in `apps/offboarding/lib/Notification/Notifier.php` and email via `IMailer`; delivery failures are caught and recorded, never thrown (R15)
- [X] T035 [P] [US1] Implement activity `Provider`, `Setting` and `Filter` for leaver and successor entries (FR-044) in `apps/offboarding/lib/Activity/`
- [X] T036 [US1] Implement `PlanApiController` (`POST/GET/PUT/DELETE /plans`, `/plans/{id}`, `/plans/mine`, `GET /successors`, 400 `immediate_confirmation_required`, 409 after cutoff) in `apps/offboarding/lib/Controller/PlanApiController.php` and register routes in `apps/offboarding/appinfo/routes.php`; call `PermissionService` before acting (FR-010)
- [X] T037 [P] [US1] Implement personal settings "My offboarding" (`apps/offboarding/lib/Settings/Personal.php`, `apps/offboarding/src/MyOffboarding.vue`, entry in `src/`)
- [X] T038 [P] [US1] Implement the "Start offboarding" dialog and action in the user management list and Files in `apps/offboarding/src/components/StartOffboardingDialog.vue` and `apps/offboarding/src/actions/`, with "Me" first in the successor picker and immediate-cutoff confirmation
- [X] T039 [US1] Wire a user disabled/deleted listener in `apps/offboarding/lib/Listener/UserChangeListener.php` so a deleted or disabled successor flags the plan instead of running blindly

**Checkpoint**: User Story 1 is functional and testable independently (MVP)

---

## Phase 4: User Story 2 - Successor previews the handover (Priority: P2)

**Goal**: Read-only live "Handover from <leaver name>" mount for the successor, with notes, shareable items, personal folders hidden.

**Independent Test**: With an open plan, sign in as successor; folder visible, current, read-only, shows notes, hides personal folders (quickstart Scenario 2 step 1-2).

### Tests for User Story 2

- [X] T040 [P] [US2] Unit tests for `PreviewStorage` in `apps/offboarding/tests/Unit/Preview/PreviewStorageTest.php`: read and share only, edit/rename/move/delete refused, personal folder paths hidden in listing, trash and versions, fail-closed when marks cannot be read
- [X] T041 [P] [US2] Unit tests for `PreviewMountProvider` in `apps/offboarding/tests/Unit/Preview/PreviewMountProviderTest.php`: mount only for the successor of an open plan, absent after cancel/cutoff, not offered when marks unreadable
- [X] T042 [P] [US2] Behat scenarios for WebDAV preview (live new file, refused writes, share from preview) in `build/integration/features/offboarding.feature`

### Implementation for User Story 2

- [X] T043 [US2] Spike: prototype the storage wrapper with `PermissionsMask` over the leaver's home storage and confirm trash/versions exposure approach; record the outcome in `specs/001-offboarding-handover/research.md` R3 (risk noted in R3)
- [X] T044 [US2] Implement `PreviewStorage` wrapper (read+share only, personal-folder filter, fail-closed) in `apps/offboarding/lib/Preview/PreviewStorage.php`
- [X] T045 [US2] Implement `PreviewMountProvider` (`IMountProvider`) mounting "Handover from <leaver name>" at the successor's root in `apps/offboarding/lib/Preview/PreviewMountProvider.php`; register in `Application.php`
- [X] T046 [US2] Record shares the successor creates on preview items into `offboarding_preview_shares` via a share-created listener in `apps/offboarding/lib/Listener/PreviewShareListener.php`
- [X] T047 [P] [US2] Implement trash and versions view filtering for the preview (hide marked folders) in `apps/offboarding/lib/Preview/` plus hooks in `apps/offboarding/lib/Listener/`
- [X] T048 [US2] Implement the Sabre plugin exposing notes as a DAV property and enforcing read-only on the preview in `apps/offboarding/lib/Dav/PreviewPlugin.php`; register in `Application.php`
- [X] T049 [P] [US2] Implement the Files sidebar notes tab (read view for the successor) in `apps/offboarding/src/components/NotesTab.vue`
- [X] T050 [US2] Ensure the mount disappears on cancel and at cutoff (FR-017) by status check in `PreviewMountProvider` and a cache-invalidating call from `PlanService`/`CutoffRunner`

**Checkpoint**: Stories 1 and 2 work independently

---

## Phase 5: User Story 3 - Leaver prepares: personal folders and notes (Priority: P2)

**Goal**: Mark/unmark personal folders, ZIP download, notes, 3-day reminder, permanent deletion at cutoff step 2.

**Independent Test**: As leaver mark a folder, download ZIP, run cutoff; folder gone from storage, trash and versions; plan shows only count and size (quickstart Scenario 2 steps 2-4).

### Tests for User Story 3

- [X] T051 [P] [US3] Unit tests for `PersonalFolderService` in `apps/offboarding/tests/Unit/Service/PersonalFolderServiceTest.php`: only leaver, only owned folders, nested marks, refused after cutoff starts (409), count and size only for others (FR-020)
- [X] T052 [P] [US3] Unit tests for `NoteService` in `apps/offboarding/tests/Unit/Service/NoteServiceTest.php` (note deleted with its mark, unique `offboarding_notes.file_id` per plan, leaver write / successor read)
- [X] T053 [P] [US3] Unit tests for `DeletePersonalFoldersStep` in `apps/offboarding/tests/Unit/Cutoff/DeletePersonalFoldersStepTest.php`: no trash/version rows remain (step fails if any do), shared-in items untouched, only leaver-owned content deleted
- [X] T054 [P] [US3] Unit tests for the 3-day reminder in `apps/offboarding/tests/Unit/BackgroundJob/PlanTickJobReminderTest.php` (sent once via `reminder_sent`)
- [X] T055 [P] [US3] Behat scenarios for personal marks, notes, ZIP content and refusals after cutoff in `build/integration/features/offboarding.feature`
- [X] T056 [P] [US3] Vitest specs for the personal-folder file action and notes editor in `apps/offboarding/src/actions/PersonalFolderAction.spec.ts` and `apps/offboarding/src/components/NotesEditor.spec.ts`

### Implementation for User Story 3

- [X] T057 [US3] Implement `PersonalFolderService` in `apps/offboarding/lib/Service/PersonalFolderService.php` (mark/unmark, count and size from the file cache, never copying paths or names into other tables or logs)
- [X] T058 [P] [US3] Implement `NoteService` in `apps/offboarding/lib/Service/NoteService.php`
- [X] T059 [US3] Implement `PersonalFolderApiController` (`PUT/DELETE/GET /plans/{id}/personal...`, `personal.zip`) and `NoteApiController` in `apps/offboarding/lib/Controller/` and add routes; streaming ZIP of exactly the marked folders
- [X] T060 [US3] Investigate and implement the delete-without-trash mechanism (R4): look for an existing suppression flag in `apps/files_trashbin` and `apps/files_versions` wrappers; if none, add the minimal OCP-level event/setting as a separate reviewable change in those apps
- [X] T061 [US3] Implement step 2 `DeletePersonalFoldersStep` with the verification pass and register it in the runner between steps 1 and 3 in `apps/offboarding/lib/Cutoff/DeletePersonalFoldersStep.php`
- [X] T062 [US3] Add the 3-day reminder to `PlanTickJob` and the reminder notification in `Notifier` (`apps/offboarding/lib/BackgroundJob/PlanTickJob.php`, `apps/offboarding/lib/Notification/Notifier.php`)
- [X] T063 [US3] Add personal-folder summary (count and size only) to the plan responses and to `MyOffboarding.vue`; leaver sees names, others never (FR-020)
- [X] T064 [P] [US3] Implement the "Mark as personal" Files action and the notes editor in `apps/offboarding/src/actions/PersonalFolderAction.ts` and `apps/offboarding/src/components/NotesEditor.vue`
- [X] T065 [P] [US3] Remove marks and notes when the folder is deleted or the plan ends in `apps/offboarding/lib/Listener/FileDeletedListener.php`

**Checkpoint**: Stories 1-3 work independently

---

## Phase 6: User Story 4 - Team roles and incoming shares move on (Priority: P3)

**Goal**: Steps 5 and 6: incoming shares and role handover.

**Independent Test**: Run cutoff for a leaver in several groups with group-admin roles and incoming shares from group members and outsiders (quickstart Scenario 1 steps 4-5).

### Tests for User Story 4

- [X] T066 [P] [US4] Unit tests for `IncomingSharesStep` in `apps/offboarding/tests/Unit/Cutoff/IncomingSharesStepTest.php`: same-group sharer moves recipient, others get a notification, permissions capped by the sharer's own rights
- [X] T067 [P] [US4] Unit tests for `RoleHandoverStep` in `apps/offboarding/tests/Unit/Cutoff/RoleHandoverStepTest.php`: `admin` group never granted and reported, team-lead creator limited to `ISubAdmin::isSubAdminOfGroup`, remainder reported, leaver keeps memberships (FR-027 to FR-029)
- [X] T068 [P] [US4] Behat scenario for `POST /reshare/{shareId}` in `build/integration/features/offboarding.feature`

### Implementation for User Story 4

- [X] T069 [US4] Implement step 5 `IncomingSharesStep` (R12) in `apps/offboarding/lib/Cutoff/IncomingSharesStep.php`
- [X] T070 [US4] Implement `POST /reshare/{shareId}` in `apps/offboarding/lib/Controller/ReshareApiController.php` with the permission check before creating the share, and the "Re-share with successor" action in `Notifier`
- [X] T071 [US4] Implement step 6 `RoleHandoverStep` (R11) in `apps/offboarding/lib/Cutoff/RoleHandoverStep.php`
- [X] T072 [US4] Register steps 5 and 6 in the runner and include incoming shares, groups, group-admin assignments and skipped items in `ReportBuilder` output (`apps/offboarding/lib/Cutoff/CutoffRunner.php`, `apps/offboarding/lib/Report/ReportBuilder.php`)

**Checkpoint**: Stories 1-4 work independently

---

## Phase 7: User Story 5 - HR system drives plans through an HR connector (Priority: P3)

**Goal**: Connectors, signed public events, email matching, callbacks with SSRF guard, polling, delivery log.

**Independent Test**: Create a connector, send a correctly signed `created` event, verify plan, callback, duplicate handling, update and cancel (quickstart Scenario 4).

### Tests for User Story 5

- [X] T073 [P] [US5] Unit tests for `SignatureVerifier` in `apps/offboarding/tests/Unit/Hr/SignatureVerifierTest.php`: HMAC over `timestamp + "." + body`, `hash_equals`, window -300 s to +60 s, empty-body poll signature (R7)
- [X] T074 [P] [US5] Unit tests for `EmailMatcher` and `EventProcessor` in `apps/offboarding/tests/Unit/Hr/`: zero/multiple matches stored `unmatched`, duplicate by (connector, event_id) returns ok (FR-032), update/cancel with no open plan or after cutoff logged only, Setup connector never processes unsigned events, first signed event moves to Live, paused rejects, rotation keeps state
- [X] T075 [P] [US5] Unit tests for `CallbackUrlGuard` and `CallbackSender` in `apps/offboarding/tests/Unit/Hr/CallbackUrlGuardTest.php` and `CallbackSenderTest.php`: https only unless allowed, host allow-list, local addresses only for allowed hosts, redirects re-checked up to 3 hops, excerpt truncated to 2 KB
- [X] T076 [P] [US5] Unit tests for `ConnectorService` in `apps/offboarding/tests/Unit/Service/ConnectorServiceTest.php`: secret generated, shown once, stored encrypted via `ICrypto`, rotation audited
- [X] T077 [P] [US5] Unit tests for `CallbackDeliveryJob` and `EventLogCleanupJob` in `apps/offboarding/tests/Unit/BackgroundJob/` (retry schedule 1/5/15/60 min then hourly up to 24 h; newest 500 events per connector kept)
- [X] T078 [P] [US5] Behat scenarios for the public event endpoint (202, 200 duplicate, 400, 401, 403, 404) and polling in `build/integration/features/offboarding.feature`
- [X] T079 [P] [US5] Vitest specs for the connector admin UI in `apps/offboarding/src/components/ConnectorList.spec.ts`

### Implementation for User Story 5

- [X] T080 [P] [US5] Implement `SignatureVerifier` in `apps/offboarding/lib/Hr/SignatureVerifier.php`
- [X] T081 [P] [US5] Implement `EmailMatcher` in `apps/offboarding/lib/Hr/EmailMatcher.php` (primary email, all accounts)
- [X] T082 [P] [US5] Implement `CallbackUrlGuard` in `apps/offboarding/lib/Hr/CallbackUrlGuard.php` (R8)
- [X] T083 [US5] Implement `ConnectorService` (create with `ICrypto`-encrypted `offboarding_connectors.secret`, `offboarding_connectors.state` transitions, `offboarding_connectors.callback_hosts`, pause, delete, rotate, test event, audit) in `apps/offboarding/lib/Service/ConnectorService.php`
- [X] T084 [US5] Implement `EventProcessor` (creating/updating/cancelling plans through `PlanService`, `offboarding_hr_events.status` and `offboarding_hr_events.type` handling, rejecting unknown types and invalid dates when authenticated) in `apps/offboarding/lib/Hr/EventProcessor.php`
- [X] T085 [US5] Implement `CallbackSender` (via `IClientService`, manual redirects, records `offboarding_hr_events.last_callback_excerpt`) in `apps/offboarding/lib/Hr/CallbackSender.php`
- [X] T086 [US5] Implement `CallbackDeliveryJob` and `EventLogCleanupJob` in `apps/offboarding/lib/BackgroundJob/`; trigger callbacks on every status change of connector-created plans from `PlanService`/`CutoffRunner`
- [X] T087 [US5] Implement public `HrEventController` (`POST /hr/{connectorUuid}/events`, `GET /hr/{connectorUuid}/events/{eventId}`; `#[PublicPage]`, CSRF exempt, `#[AnonRateLimit]`/`#[BruteForceProtection]`; polling restricted to this connector) in `apps/offboarding/lib/Controller/HrEventController.php` and routes
- [X] T088 [US5] Implement `ConnectorApiController` (list, create, edit, delete, pause/resume, `secret` rotation, `test`, `events`) in `apps/offboarding/lib/Controller/ConnectorApiController.php` and routes
- [X] T089 [P] [US5] Implement the connector admin UI (state badge, event address, test event, delivery log, field mapping presets) in `apps/offboarding/src/components/ConnectorList.vue` and `ConnectorForm.vue`
- [X] T090 [P] [US5] Label plan source ("From HR (<product>)") in plan responses and UI (`PlanApiController`, `MyOffboarding.vue`)

**Checkpoint**: Stories 1-5 work independently

---

## Phase 8: User Story 6 - Administration, retry and traceability (Priority: P3)

**Goal**: Admin settings and delegation, retry, CLI, PDF report, full audit coverage.

**Independent Test**: Force a step failure, confirm `failed`, fix, retry, confirm resume at the failed step and a report noting the retry (quickstart Scenario 3).

### Tests for User Story 6

- [X] T091 [P] [US6] Unit tests for retry in `apps/offboarding/tests/Unit/Service/RetryTest.php`: only admins/offboarding admins, resumes at failed step, report notes retry, audit entries for step failures
- [X] T092 [P] [US6] Unit tests for `PdfRenderer` in `apps/offboarding/tests/Unit/Report/PdfRendererTest.php` (valid PDF header, all report sections present)
- [X] T093 [P] [US6] Unit tests for commands in `apps/offboarding/tests/Unit/Command/` (`offboarding:plans [--status=]`, `offboarding:retry <planId>`, `offboarding:connectors`)
- [X] T094 [P] [US6] Behat scenarios for `GET/PUT /settings`, team-leads-can-start off, retry endpoint and report access (creator, successor, offboarding admins, admins) in `build/integration/features/offboarding.feature`
- [X] T095 [P] [US6] Vitest specs for the admin settings UI in `apps/offboarding/src/components/AdminSettings.spec.ts`

### Implementation for User Story 6

- [X] T096 [US6] Implement `POST /plans/{id}/retry` in `PlanApiController` and `ReportController` (`/plans/{id}/report`, `report.pdf`) in `apps/offboarding/lib/Controller/ReportController.php`, with permission checks first
- [X] T097 [US6] Implement `PdfRenderer` (single-font text-only PDF, no new dependency, R9) in `apps/offboarding/lib/Report/PdfRenderer.php`
- [X] T098 [US6] Implement `AdminSettingsApiController` (`/settings`) in `apps/offboarding/lib/Controller/AdminSettingsApiController.php` and admin settings `Admin` (`IDelegatedSettings`, offboarding admin group) in `apps/offboarding/lib/Settings/Admin.php`
- [X] T099 [P] [US6] Implement commands `ListPlans`, `RetryPlan`, `ListConnectors` in `apps/offboarding/lib/Command/` and register in `info.xml`
- [X] T100 [P] [US6] Implement the admin settings Vue section and failed-plan retry UI in `apps/offboarding/src/components/AdminSettings.vue` and `PlanList.vue`
- [X] T101 [US6] Ensure audit coverage for cutoff start, every step result, and connector lifecycle in `apps/admin_audit/lib/Actions/Offboarding.php` and `AuditLogger`; add the retry note to `ReportBuilder`

**Checkpoint**: All user stories functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T102 [P] Add SPDX headers to all new files and run `build/autoloaderchecker.sh`
- [ ] T103 [P] Verify regression: existing `apps/files` ownership-transfer tests and `occ files:transfer-ownership` still pass (FR-026) via `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests`
- [ ] T104 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests` and the same with `pgsql`; fix failures
- [ ] T105 [P] Run `npm run test -- apps/offboarding` and `npm run lint`; fix findings
- [X] T106 [P] Add `offboarding` to the integration matrix in `.github/workflows/` if used
- [ ] T107 Performance check: cutoff for a 50 GB leaver within 30 minutes (SC-005) and preview within 1 minute (SC-003)
- [X] T108 Security review of access-control and signature paths (FR-010, FR-035, FR-038) and personal-folder name leakage in logs, responses and DAV
- [ ] T109 Run the quickstart.md scenarios 1 to 5 on a live instance and record results
- [X] T110 Remove dead code, check for malformed characters and review comment density against `AGENTS.md`

---

## Dependencies & Execution Order

- **Setup (Phase 1)** then **Foundational (Phase 2)**, which blocks all stories.
- **US1 (P1)**: after Phase 2. Defines `CutoffRunner`, `PlanService`, `ReportBuilder`.
- **US2 (P2)**: after Phase 2; needs `PlanService` status for mount (T050 touches US1 code). Preview-share carry-over (T030) consumes T046.
- **US3 (P2)**: after Phase 2; step 2 registers into the US1 runner. T044/T047 consume marks from `PersonalFolderService` (T057), so build T057 before T044's filter is finalised.
- **US4 (P3)**: after US1 (runner, report).
- **US5 (P3)**: after US1 (`PlanService`), uses audit and notifier.
- **US6 (P3)**: after US1; PDF and settings are independent of US2 to US5; retry needs the runner.
- **Polish**: after all desired stories.

Within a story: tests first (must fail), then entities/services, steps/controllers, UI.

## Parallel Opportunities

- Phase 2: T007 to T010, T011, T013, T014, T016 in parallel.
- US1: T019 to T025 together; T028, T029, T031, T034, T035, T037, T038 together once T027 exists.
- US2, US3 can be staffed in parallel after Phase 2; US4, US5, US6 in parallel after US1.
- US5: T080 to T082 together; T073 to T079 together.

### Parallel Example: User Story 1

```text
Task: "Unit tests for PlanService in apps/offboarding/tests/Unit/Service/PlanServiceTest.php"
Task: "Unit tests for CutoffRunner in apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php"
Task: "Implement step 1 DisableAccountStep in apps/offboarding/lib/Cutoff/DisableAccountStep.php"
Task: "Implement step 7 OutOfOfficeStep in apps/offboarding/lib/Cutoff/OutOfOfficeStep.php"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup, Phase 2 Foundational.
2. Phase 3 (US1). Stop and validate with quickstart Scenario 1.
3. Open the discussion ticket recommended by plan.md before the PR, and propose the split noted above.

### Incremental Delivery

US1 (MVP) → US2 + US3 (preview and personal folders) → US4 (roles, incoming shares) → US6 (admin, retry, PDF) → US5 (HR connector). Each increment keeps earlier stories working; every runtime change must also be validated on a live instance by the contributor.

## Notes

- Test-first: confirm new tests fail before implementing.
- Do not modify `OwnershipTransferService` or the existing transfer command/settings (FR-026).
- Never log or copy names/paths of personal folders.
- Commits: Conventional Commits with the `Assisted-by` trailer; no `Signed-off-by`.
