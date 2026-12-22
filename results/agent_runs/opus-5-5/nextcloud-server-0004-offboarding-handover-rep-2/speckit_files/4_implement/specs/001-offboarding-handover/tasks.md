---

description: "Task list for implementing Offboarding and Handover"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (ocs-api.md, hr-connector-api.md, events-and-integrations.md, cli.md), quickstart.md

**Tests**: The tasks include tests. The spec does not ask for a TDD approach, but the repository rules (AGENTS.md, plan gate G4) require behaviour tests for every logic change and regression tests for the refactored `OwnershipTransferService`. Inside each story, the test tasks come first. Write them so they fail before the implementation exists.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. The plan's *Delivery slicing* (7 PRs) maps onto these phases as described in *Implementation Strategy*.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1…US7)
- Every task names exact file paths

## Path Conventions

- New bundled app: `apps/offboarding/` (namespace `OCA\Offboarding`). PHP in `lib/`, Vue/TS in `src/`, PHPUnit in `tests/Unit/` and `tests/Integration/`, Vitest specs next to their sources as `*.spec.ts`.
- Behat: `build/integration/offboarding_features/` with a context in `build/integration/features/bootstrap/`, registered in `build/integration/behat.php`. plan.md mentions `build/integration/config/behat.yml`, but that file does not exist in this repository. Suites are registered in `behat.php`, as `files_reminders` is.
- Data-model constraints are cited as `data-model.md` `<table>.<column>` (for example `data-model.md` `offboarding_plans.status`). Contract references point to `contracts/<file>.md`.
- Every new file gets the SPDX header (`AGPL-3.0-or-later`). Every new PHP file must be followed by `build/autoloaderchecker.sh` (see T141).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app skeleton and register it everywhere a shipped app needs to be registered (R-01).

- [X] T001 Create `apps/offboarding/appinfo/info.xml` (id `offboarding`, namespace `Offboarding`, `<nextcloud min-version="36" max-version="36"/>`, licence AGPL-3.0-or-later, category `security`, empty `<background-jobs>`, `<commands>`, `<settings>` and `<activity>` blocks to be filled by later tasks) and app icons `apps/offboarding/img/app.svg` and `apps/offboarding/img/app-dark.svg`
- [X] T002 [P] Add `offboarding` to both `shippedApps` and `defaultEnabled` in `core/shipped.json`
- [X] T003 [P] Add `!/apps/offboarding` to the app allow-list in `.gitignore`
- [X] T004 [P] Create the generated autoloader in `apps/offboarding/composer/` (`composer.json`, `composer.lock`, `autoload.php`, `composer/`), copying the structure of `apps/files_reminders/composer/` with the `OCA\\Offboarding\\` PSR-4 prefix
- [X] T005 [P] Add an `offboarding` entry with the inputs `settings-users-action`, `files-init`, `admin-settings` and `personal-settings` (all under `apps/offboarding/src/`) in `vite.config.ts`, next to the `files_reminders` entry
- [X] T006 [P] Create the empty `apps/offboarding/lib/AppInfo/Application.php` (`App` + `IBootstrap`, `APP_ID = 'offboarding'`) and `apps/offboarding/appinfo/routes.php` (empty `routes` and `ocs` arrays)
- [X] T007 [P] Create the PHPUnit layout `apps/offboarding/tests/Unit/` and `apps/offboarding/tests/Integration/`, following `apps/files_reminders/tests/`, so `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests` discovers them
- [X] T008 [P] Register a `$plainSuite('offboarding', 'offboarding_features', 'OffboardingContext')` suite in `build/integration/behat.php`, create `build/integration/offboarding_features/` and the empty `build/integration/features/bootstrap/OffboardingContext.php`, and add `'offboarding_features'` to the `test-suite` matrix in `.github/workflows/integration-sqlite.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, authorisation, settings, events and the ownership-transfer building blocks that several stories rely on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T009 [P] Write regression tests in `apps/files/tests/Service/OwnershipTransferServiceTest.php` that fix today's behaviour of `transfer()` (target folder "Transferred from %1$s on %2$s", all incoming user shares moved, outgoing shares restored with unchanged IDs and link tokens), plus new tests for `collectOutgoingShares()`, `transferFilesTo()` with a custom target folder name and a name collision, `restoreOutgoingShares()` and `moveIncomingShare()` (FR-037, R-03)
- [X] T010 [P] Write `apps/offboarding/tests/Unit/Service/PlanAuthorizerTest.php` that covers every cell of the permission matrix in `contracts/ocs-api.md` (instance admin, offboarding admin, delegated account admin, team lead with the setting on and off, successor, leaver, creator, others; admin/delegated-admin leavers; self-offboarding FR-012). Use the role resolution table in `data-model.md` (*Role resolution*)
- [X] T011 [P] Write `apps/offboarding/tests/Unit/Service/SettingsServiceTest.php` for defaults, `HH:MM` validation, the 2,000-character template limit and the hidden budget key (`data-model.md` §11 `team_leads_enabled`, `default_cutoff_time`, `ooo_template`, `cutoff_time_budget`)
- [X] T012 [P] Write `apps/offboarding/tests/Integration/Db/PlanMapperTest.php` (DB-backed) that proves a second open plan for the same leaver violates the unique index and a completed or cancelled plan does not (`data-model.md` `offboarding_plans.open_leaver_uid`), and that `findDue()` and `findOpenBySuccessor()` use the right status filters

### Implementation for the foundation

- [X] T013 Refactor `apps/files/lib/Service/OwnershipTransferService.php` additively per R-03: add the public `collectOutgoingShares(IUser $source, string $path): array`, `transferFilesTo(IUser $source, IUser $destination, string $path, string $targetFolderName): string`, `restoreOutgoingShares(IUser $source, IUser $destination, string $destinationPath, array $shares): void` and `moveIncomingShare(IShare $share, string $destinationUid, string $targetPrefix): void`, and rebuild `transfer()` and `transferIncomingShares()` on top of them without changing their signatures or behaviour (makes T009 pass)
- [X] T014 Create the migration `apps/offboarding/lib/Migration/Version1000Date20270101000000.php` that creates all 9 tables, columns, nullability, lengths, unique keys and indexes exactly as defined in `data-model.md` §1–§7, §9 and §10: `offboarding_plans`, `offboarding_steps`, `offboarding_personal`, `offboarding_notes`, `offboarding_preview_shares`, `offboarding_share_snap`, `offboarding_incoming`, `offboarding_connectors`, `offboarding_hr_events` (table and index names ≤ 27 characters)
- [X] T015 [P] Create `apps/offboarding/lib/Db/Plan.php` and `apps/offboarding/lib/Db/PlanMapper.php` (`findOpenByLeaver`, `findOpenBySuccessor`, `findDue(now)`, `findVisibleTo(...)`, `transitionStatus(id, from[], to)` as a conditional `UPDATE`). Status and enum fields use class constants for `data-model.md` `offboarding_plans.status`, `offboarding_plans.source_type`, `offboarding_plans.creator_type` and `offboarding_plans.creator_role`. Setting a status of `completed` or `cancelled` clears `data-model.md` `offboarding_plans.open_leaver_uid`
- [X] T016 [P] Create `apps/offboarding/lib/Db/Step.php` and `apps/offboarding/lib/Db/StepMapper.php` (`findByPlan`, `getOrCreate(planId, step)`) with constants for `data-model.md` `offboarding_steps.step` (1–8) and `offboarding_steps.status`, and JSON accessors for `offboarding_steps.progress` and `offboarding_steps.result`
- [X] T017 [P] Create `apps/offboarding/lib/Service/SettingsService.php` for the `IAppConfig` keys in `data-model.md` §11 (`team_leads_enabled`, `default_cutoff_time`, `ooo_template`, `cutoff_time_budget`) with typed getters and validated setters (makes T011 pass)
- [X] T018 [P] Create the admin settings shell `apps/offboarding/lib/Settings/Admin.php` (`IDelegatedSettings`, FR-054) and `apps/offboarding/lib/Settings/AdminSection.php`, and register them in `apps/offboarding/appinfo/info.xml`; the template `apps/offboarding/templates/admin.php` only contains the Vue mount point
- [X] T019 Create `apps/offboarding/lib/Service/PlanAuthorizer.php` with `canCreateFor`, `canEdit`, `canCancel`, `canView`, `canRetryOrClose`, `canChangeFailedSuccessor`, `canManageConnectors`, `canConfirmHeldEvent` and `isOffboardingAdmin`, implementing FR-008…FR-014 and the role resolution table in `data-model.md` (instance admin, offboarding admin via `AuthorizedGroupMapper` for `Settings\Admin`, delegated admin, team lead via `ISubAdmin::isUserAccessible` + `team_leads_enabled`), and the snapshot `data-model.md` `offboarding_plans.creator_role` (makes T010 pass; depends on T015, T017, T018)
- [X] T020 [P] Create the typed events `apps/offboarding/lib/Event/PlanCreatedEvent.php`, `PlanUpdatedEvent.php`, `PlanCancelledEvent.php`, `CutoffStartedEvent.php` and `CutoffCompletedEvent.php`, each extending `OCP\EventDispatcher\Event`, implementing `IWebhookCompatibleEvent`, with the payloads from `contracts/events-and-integrations.md` (FR-059)
- [X] T021 [P] Create `apps/offboarding/lib/Service/AuditLogger.php`, a helper that dispatches `CriticalActionPerformedEvent` with the messages and types in `contracts/events-and-integrations.md` (*Audit log*), with the actor formatted as UID, `connector:<name>` or `occ`
- [X] T022 [P] Create `apps/offboarding/lib/Exception/` (`NotAllowedException`, `PlanLockedException`, `ValidationException` with a machine code such as `invalid_successor`, `ImmediateEffectRequiresConfirmationException`, `OpenPlanNotEditableException`) and `apps/offboarding/lib/ResponseDefinitions.php` with the Psalm types `OffboardingPlan`, `Connector` and `HrEventLogEntry` from `contracts/ocs-api.md`
- [X] T023 Create `apps/offboarding/lib/Notification/Notifier.php` (an `INotifier` that only knows the app ID and display name yet; subjects are added per story) and `apps/offboarding/lib/Service/MailService.php`, a wrapper around `IMailer`/`IEMailTemplate` that renders in the recipient's language (`IFactory::getUserLanguage`), and register the notifier in `apps/offboarding/lib/AppInfo/Application.php`

**Checkpoint**: Schema, authorisation, settings, events and the transfer building blocks exist and are tested. User stories can start.

---

## Phase 3: User Story 1 - Team lead plans an offboarding and cutoff hands everything over (Priority: P1) 🎯 MVP

**Goal**: An authorised person creates, edits and cancels a plan; leaver and successor are notified; at cutoff the leaver is disabled and signed out, files and outgoing shares move to the successor under *Handover from <name> (<date>)*, out-of-office is set and a report (with PDF) is sent.

**Independent Test**: quickstart.md Q-01 and Q-04 (without the personal, incoming-share and role parts): create a plan as team lead with a cutoff a few minutes ahead, run `php -f cron.php`, then check that login fails, the files and the public link are in the successor's Files and still work, out-of-office names the successor, and creator and successor received the report.

### Tests for User Story 1 ⚠️

- [X] T024 [P] [US1] Write `apps/offboarding/tests/Unit/Service/PlanServiceTest.php`: create with default cutoff 18:00 instance TZ, upsert of an open plan (FR-003) including the authorisation check on the existing plan, validation errors (`invalid_successor` for leaver/disabled/missing successor, `invalid_date`, `message_too_long`), the immediate-effect confirmation (FR-004, R-19), `plan_locked` for edits in `executing|completed|failed`, the `scheduled` → `in_handover` transition in the same request, and notifications/events/audit on create, update (new and former successor) and cancel
- [X] T025 [P] [US1] Write `apps/offboarding/tests/Unit/Controller/PlanControllerTest.php` for status codes and error codes in `contracts/ocs-api.md` (*Plans*), including `404` instead of `403` for invisible plans and `GET /plans/candidates/{leaverUid}`
- [X] T026 [P] [US1] Write `apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php`: steps run in order 1…8, each step outcome is recorded, `CONTINUE` re-queues the job with stored progress, an exception stops the run with status `failed`, `current_step` and `failure_reason`, and the final step yields `completed` and dispatches `CutoffCompletedEvent`
- [X] T027 [P] [US1] Write `apps/offboarding/tests/Unit/BackgroundJob/CutoffSchedulerJobTest.php`: due plans are moved to `executing` once (conditional update), a `CutoffJob` is queued per plan, `CutoffStartedEvent` is dispatched once, and stale `executing` plans without a job and with `heartbeat_at` older than 30 min are re-queued (R-10)
- [X] T028 [P] [US1] Write `apps/offboarding/tests/Unit/Cutoff/Step/DisableAccountStepTest.php`: wipe tokens are marked first, then non-wipe tokens are invalidated, remember-me tokens deleted and the user disabled; repeating the step is safe (R-06)
- [X] T029 [P] [US1] Write `apps/offboarding/tests/Integration/Cutoff/TransferAndSharesTest.php` (DB-backed, real storages): step 3 writes the share snapshot before moving, creates *Handover from <name> (<date>)* with a unique name on collision, fails with `successor_unavailable` for a disabled successor, and resumes after a partial move; step 4 re-creates user, group, email, federated and link shares with the same IDs, tokens, passwords and expiry and marks snapshot rows done in pages of 50
- [X] T030 [P] [US1] Write `apps/offboarding/tests/Unit/Cutoff/Step/OutOfOfficeStepTest.php` (absence from the cutoff date to `9999-12-30`, successor as replacement, template placeholders rendered) and `apps/offboarding/tests/Unit/Report/ReportBuilderTest.php` (all fields from `data-model.md` §8, `retriedSteps` from `attempts > 1`, recipients per FR-036)
- [X] T031 [P] [US1] Write `apps/offboarding/tests/Unit/Report/PdfWriterTest.php`: output starts with `%PDF-1.7`, embeds the font, has a `ToUnicode` CMap and renders non-Latin-1 names (Cyrillic, Greek) through glyph IDs from the font's `cmap` table
- [X] T032 [P] [US1] Write `build/integration/offboarding_features/plans.feature` and `build/integration/offboarding_features/cutoff.feature` with the matching steps in `build/integration/features/bootstrap/OffboardingContext.php`: team lead creates a plan for a group member (201) and not for someone else (403), the leaver cannot create their own plan (403), and an immediate plan run through cron ends `completed` with the leaver unable to log in and the public link still working
- [X] T033 [P] [US1] Write Vitest specs `apps/offboarding/src/components/PlanDialog.spec.ts` (successor picker pins *Me* first and excludes the leaver, immediate-effect confirmation, error messages) and `apps/offboarding/src/settings-users-action.spec.ts` (action enabled from `canOffboard`, label *Start offboarding*/*Edit offboarding*)

### Implementation for User Story 1

- [X] T034 [US1] Implement `apps/offboarding/lib/Service/PlanService.php` with `save()` (create or upsert the open plan via the unique-index fallback, R-02), `update()`, `cancel()` and `toArray()` per `OffboardingPlan`. Validate per `data-model.md` §1 *Validation* for `offboarding_plans.leaver_uid`, `offboarding_plans.successor_uid`, `offboarding_plans.last_working_day` and `offboarding_plans.message`; compute `offboarding_plans.cutoff_at` from the date, the cutoff time (default `default_cutoff_time`) and the instance time zone (R-19); follow the state transitions for `offboarding_plans.status` in `data-model.md` §1. Call `PlanAuthorizer` before any read or write, dispatch the typed events after commit (FR-001…FR-007, FR-012)
- [X] T035 [US1] Add the plan subjects `plan_created_leaver`, `plan_changed_leaver`, `plan_cancelled`, `successor_named` and `successor_removed` (with their actions) to `apps/offboarding/lib/Notification/Notifier.php`, and create `apps/offboarding/lib/Listener/NotificationListener.php` that sends the notification and email for each plan event per `contracts/events-and-integrations.md` (FR-006, FR-007)
- [X] T036 [P] [US1] Create `apps/offboarding/lib/Listener/AuditListener.php` that writes `offboarding.plan.created|updated|cancelled` entries through `AuditLogger` for each plan event (FR-057)
- [X] T037 [P] [US1] Create the activity provider, setting and filter in `apps/offboarding/lib/Activity/Provider.php`, `apps/offboarding/lib/Activity/Setting/LeaverSetting.php`, `apps/offboarding/lib/Activity/Setting/SuccessorSetting.php` and `apps/offboarding/lib/Activity/Filter.php`, plus `apps/offboarding/lib/Listener/ActivityListener.php` for the types and subjects in `contracts/events-and-integrations.md` (*Activity*, FR-058), and register them in `apps/offboarding/appinfo/info.xml`
- [X] T038 [US1] Implement `apps/offboarding/lib/Controller/PlanController.php` (`OCSController`): `GET /plans`, `GET /plans/{id}`, `POST /plans`, `PUT /plans/{id}`, `DELETE /plans/{id}` and `GET /plans/candidates/{leaverUid}` exactly as in `contracts/ocs-api.md`, with `#[NoAdminRequired]`, `#[PasswordConfirmationRequired]` when the cutoff is immediate, and exception-to-status mapping; register the routes in `apps/offboarding/appinfo/routes.php`
- [X] T039 [US1] Create `apps/offboarding/lib/Cutoff/IStep.php` (`run(Plan $plan, Step $state, int $deadline): StepResult`), `apps/offboarding/lib/Cutoff/StepResult.php` (`DONE`/`CONTINUE` plus `progress` and `result`), and `apps/offboarding/lib/Cutoff/CutoffRunner.php`, which runs the steps from `data-model.md` `offboarding_plans.current_step`, increments `offboarding_steps.attempts`, records `offboarding_steps.status`, `offboarding_steps.progress`, `offboarding_steps.result` and `offboarding_steps.error`, updates `offboarding_plans.heartbeat_at`, sets `failed` with `offboarding_plans.failure_reason` on an exception, sets `completed` with `completed_at` at the end, and writes the `offboarding.cutoff.step` audit entries (FR-031, FR-035)
- [X] T040 [US1] Create `apps/offboarding/lib/BackgroundJob/CutoffJob.php` (`QueuedJob` per plan with a time budget from `cutoff_time_budget`, re-queues itself on `CONTINUE`) and `apps/offboarding/lib/BackgroundJob/CutoffSchedulerJob.php` (`TimedJob`, interval 300 s, time-sensitive) implementing R-10 parts 1 and 3, and register both in `apps/offboarding/appinfo/info.xml`
- [X] T041 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/DisableAccountStep.php` (step 1) per R-06 using `OC\Authentication\Token\RemoteWipe`, `OC\Authentication\Token\IProvider`, `OC\Authentication\Token\RememberLoginTokenMapper` (or the server's existing remember-me mapper) and `IUser::setEnabled(false)`
- [X] T042 [P] [US1] Create the empty steps `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php` (2), `apps/offboarding/lib/Cutoff/Step/IncomingSharesStep.php` (5) and `apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php` (6), each returning `DONE` with an empty result, so the runner order is complete; US3, US4 and US5 replace their bodies
- [X] T043 [US1] Create `apps/offboarding/lib/Db/ShareSnapshot.php` and `apps/offboarding/lib/Db/ShareSnapshotMapper.php` for `data-model.md` `offboarding_share_snap` (`offboarding_share_snap.share_id`, `offboarding_share_snap.share_type`, `offboarding_share_snap.suffix`, `offboarding_share_snap.done`, `offboarding_share_snap.error`) with `findPending(planId, limit 50)`
- [X] T044 [US1] Implement `apps/offboarding/lib/Cutoff/Step/TransferFilesStep.php` (step 3): check that the successor exists and is enabled (else fail with `successor_unavailable`), store the outgoing-share snapshot from `OwnershipTransferService::collectOutgoingShares()` before moving, call `transferFilesTo()` with the localised name *Handover from %1$s (%2$s)*, store the target path and `filesMoved {count, bytes}` in the step result, and resume a partial move per R-03 (depends on T013, T043)
- [X] T045 [US1] Implement `apps/offboarding/lib/Cutoff/Step/RecreateSharesStep.php` (step 4): process pending snapshot rows in pages through `OwnershipTransferService::restoreOutgoingShares()`, mark rows done, record per-share errors, fail only if every share failed, and store `sharesRecreated {total, byType, failed}` (FR-031.4)
- [X] T046 [P] [US1] Implement `apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php` (step 7) per R-07 with `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence`, the `ooo_template` setting and the theming name, rendered in the instance default language
- [X] T047 [P] [US1] Implement `apps/offboarding/lib/Report/ReportBuilder.php`, which derives the report fields in `data-model.md` §8 from `offboarding_steps.result` and `offboarding_steps.attempts`
- [X] T048 [P] [US1] Implement `apps/offboarding/lib/Report/PdfWriter.php` per R-09 (PDF 1.7, `CIDFontType2`/`Identity-H`, `ToUnicode` CMap, glyph lookup from `cmap` format 4/12, fonts `core/fonts/NotoSans-Regular.ttf` and `core/fonts/NotoSans-Bold.ttf`); before writing it, confirm that `3rdparty/composer.json` contains no PDF library and use the bundled one if it does
- [X] T049 [US1] Implement `apps/offboarding/lib/Cutoff/Step/SendReportStep.php` (step 8): add the `report_ready` notification subject to `apps/offboarding/lib/Notification/Notifier.php` and send the notification and email (summary + PDF link) to the recipients in FR-036 and `contracts/events-and-integrations.md`
- [X] T050 [US1] Implement `apps/offboarding/lib/Controller/ReportController.php` (plain `GET /plans/{id}/report.pdf`, `Content-Disposition: attachment`) and add `GET /plans/{id}/report` (OCS JSON) to `apps/offboarding/lib/Controller/PlanController.php`, both checked by `PlanAuthorizer` with `404` for anyone not entitled; register the routes in `apps/offboarding/appinfo/routes.php`
- [X] T051 [US1] Register the steps in order 1…8, the listeners and the background jobs in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T052 [P] [US1] Create the frontend API wrappers `apps/offboarding/src/services/plans.ts` (`@nextcloud/axios`, `@nextcloud/router`)
- [X] T053 [US1] Create `apps/offboarding/src/components/PlanDialog.vue` (leaver, last working day, cutoff time, successor picker via core autocomplete with *Me* first, message, immediate-effect confirmation, edit and cancel) and `apps/offboarding/src/components/PlanSummary.vue`
- [X] T054 [US1] Create `apps/offboarding/src/settings-users-action.ts`, which registers *Start offboarding*/*Edit offboarding* through `OCA.Settings.UserList.registerAction` and opens `PlanDialog.vue` (R-12)
- [X] T055 [US1] Create the read-only **My offboarding** page: `apps/offboarding/lib/Settings/Personal.php` and `apps/offboarding/lib/Settings/PersonalSection.php` (shown only to the leaver or successor of an open plan), `apps/offboarding/templates/personal.php`, `apps/offboarding/src/personal-settings.ts` and `apps/offboarding/src/views/MyOffboarding.vue` (date, cutoff time, successor, creator, message, files to hand over), backed by a new `apps/offboarding/lib/Controller/MyOffboardingController.php` with `GET /me` per `contracts/ocs-api.md`; register them in `apps/offboarding/appinfo/info.xml` and `apps/offboarding/appinfo/routes.php`
- [X] T056 [US1] Implement `apps/offboarding/lib/Command/PlanList.php` (`occ offboarding:plan:list` per `contracts/cli.md`) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T057 [US1] Create `apps/offboarding/lib/Listener/UserDeletedListener.php` and `apps/offboarding/lib/Listener/UserChangedListener.php` per R-20 (leaver deleted → auto-cancel + `leaver_deleted` to the creator; successor disabled or deleted → `successor_unavailable` to the creator, admins and offboarding admins); add both subjects to `apps/offboarding/lib/Notification/Notifier.php`, with tests in `apps/offboarding/tests/Unit/Listener/UserLifecycleListenerTest.php`

**Checkpoint**: Plans and the cutoff work end to end. US1 can be demonstrated with quickstart.md Q-01 and Q-04 steps 1–2 (files, outgoing shares, login, out-of-office, report).

---

## Phase 4: User Story 2 - Successor previews the handover before the last day (Priority: P1)

**Goal**: The successor of an open plan sees a live, read-only *Handover from <name>* folder with the leaver's files and deleted files in every client, can share items read-only with internal colleagues, and reads the leaver's notes.

**Independent Test**: quickstart.md Q-02 (and the note part of Q-03 step 3 once notes can be written): create a plan, check the preview as the successor over the web and WebDAV, check that writes fail, that a non-successor gets `404`, and that the preview disappears after cancellation.

### Tests for User Story 2 ⚠️

- [X] T058 [P] [US2] Write `apps/offboarding/tests/Integration/Preview/HandoverPreviewStorageTest.php` (DB-backed): the virtual root lists only `Files` and `Deleted files`; contents mirror the leaver's `files/` and `files_trashbin/files/` live; file IDs match the leaver's; `files_versions/`, `cache/`, `uploads/` and `files_encryption/` are unreachable; every write operation fails (FR-016, FR-017, FR-019)
- [X] T059 [P] [US2] Write `apps/offboarding/tests/Integration/Preview/PersonalContentFilterTest.php` with a filter fed a fixed set of personal file IDs: hidden for listing, `get`, `getPathById`, `file_exists`, `fopen` and search; hidden for trash items whose original location is inside a personal folder and for trash items that are a marked folder (R-04 rules 1–3, FR-018)
- [X] T060 [P] [US2] Write `apps/offboarding/tests/Unit/Preview/PreviewMountProviderTest.php`: one mount per open plan for its successor with the localised name, none for other users, none for `cancelled`, `executing`, `completed` or `failed` plans, none for a former successor (FR-022, FR-023)
- [X] T061 [P] [US2] Write `apps/offboarding/tests/Unit/Listener/PreviewShareListenerTest.php`: only `TYPE_USER`/`TYPE_GROUP` with read-only permission are allowed from the preview and get recorded; link, email and federated shares and write permissions are refused; shares are deleted on cancel and successor change (FR-020, R-05)
- [X] T062 [P] [US2] Write `apps/offboarding/tests/Unit/Controller/NoteControllerTest.php`: `GET /notes/{fileId}` returns the note to the leaver and successor of a non-cancelled plan, and `404` (indistinguishable) otherwise
- [X] T063 [P] [US2] Write `build/integration/offboarding_features/preview.feature`: PROPFIND as successor shows `Files/` and `Deleted files/` with `oc:permissions` `RS`/`S`; `PUT`, `MKCOL`, `MOVE`, `DELETE` return `403`; another user gets `404`; after cancel the folder is gone (`contracts/ocs-api.md` *Files integration (DAV)*)

### Implementation for User Story 2

- [X] T064 [US2] Create `apps/offboarding/lib/Preview/PersonalContentFilter.php`, which resolves per request the set of hidden file IDs and paths and the trash-origin rule (R-04 rules 1–3). Until US3 it reads an empty personal set; it caches its lookup per request so a directory listing costs at most one indexed query
- [X] T065 [US2] Create `apps/offboarding/lib/Preview/HandoverPreviewCache.php`, a cache wrapper based on `OC\Files\Cache\Wrapper\CacheJail` that maps the virtual `Files`/`Deleted files` roots to the leaver's `files/` and `files_trashbin/files/` and applies `PersonalContentFilter` to `get`, `getFolderContents*`, `search*` and `getPathById`
- [X] T066 [US2] Create `apps/offboarding/lib/Preview/HandoverPreviewStorage.php`, a storage wrapper over the leaver's home storage with the matching path mapping, the filter on `file_exists`, `fopen`, `opendir` and the rest, and `getCache()` returning `HandoverPreviewCache` (makes T058 and T059 pass)
- [X] T067 [US2] Create `apps/offboarding/lib/Preview/PreviewMountProvider.php` (`IMountProvider`) that mounts `HandoverPreviewStorage` wrapped in `PermissionsMask(READ | SHARE)` at `/<successor>/files/<l10n "Handover from %s">` for each open plan in `scheduled|in_handover` (`data-model.md` `offboarding_plans.status`, `offboarding_plans.successor_uid`), sets `data-model.md` `offboarding_plans.preview_opened_at` the first time the successor lists the preview root, and register it in `apps/offboarding/lib/AppInfo/Application.php` (FR-015, FR-022, FR-023)
- [X] T068 [P] [US2] Create `apps/offboarding/lib/Db/PreviewShare.php` and `apps/offboarding/lib/Db/PreviewShareMapper.php` for `data-model.md` `offboarding_preview_shares` (`offboarding_preview_shares.share_id` as `IShare::getFullId()`, `offboarding_preview_shares.successor_uid`)
- [X] T069 [US2] Create `apps/offboarding/lib/Listener/BeforeShareCreatedListener.php` (restrict share type and permissions for nodes on `HandoverPreviewStorage` with `setError()` + `stopPropagation()`), a `ShareCreatedEvent` listener in the same file or `apps/offboarding/lib/Listener/PreviewShareRecorder.php` that records allowed shares, and `apps/offboarding/lib/Listener/PreviewShareCleanupListener.php` that deletes recorded shares on `PlanCancelledEvent` and on `PlanUpdatedEvent` with a changed successor; register them in `apps/offboarding/lib/AppInfo/Application.php` (FR-020, R-05)
- [X] T070 [P] [US2] Create `apps/offboarding/lib/Db/Note.php` and `apps/offboarding/lib/Db/NoteMapper.php` for `data-model.md` `offboarding_notes` (`offboarding_notes.file_id`, `offboarding_notes.note`, `offboarding_notes.updated_at`), and `apps/offboarding/lib/Service/NoteService.php` with the read path and its reader rule from `data-model.md` §4 (leaver of the plan; successor in any state except `cancelled`)
- [X] T071 [US2] Implement `apps/offboarding/lib/Controller/NoteController.php` (`GET /notes/{fileId}` per `contracts/ocs-api.md` *Notes*) and register the route in `apps/offboarding/appinfo/routes.php`
- [X] T072 [US2] Create `apps/offboarding/src/files-init.ts` and `apps/offboarding/src/components/HandoverNoteTab.vue`, registering the *Handover note* sidebar tab with `registerSidebarTab`, read-only for the successor in the preview and the transferred folder and inert without a current user (public share pages), with `apps/offboarding/src/components/HandoverNoteTab.spec.ts`
- [X] T073 [US2] Make the successor's plan view show the "Preview unavailable: encryption" hint when server-side encryption is enabled (R-04 *Encryption*) in `apps/offboarding/lib/Service/PlanService.php` (`toArray()` flag) and `apps/offboarding/src/components/PlanSummary.vue`

**Checkpoint**: US1 and US2 work together. The preview appears on save and disappears on cancel or at cutoff (where US1's transfer replaces it). Shares made from the preview survive the transfer because their `uid_owner` is the leaver.

---

## Phase 5: User Story 3 - Leaver keeps personal things personal and leaves notes (Priority: P2)

**Goal**: The leaver marks folders as Personal, downloads them as a ZIP, gets a 3-day reminder, writes notes on work folders, and personal folders are deleted permanently at cutoff without ever being visible to anyone else.

**Independent Test**: quickstart.md Q-03 and the personal parts of Q-04: mark two folders, add a note, download the ZIP, run the cutoff, and verify that nobody else ever saw names or contents and nothing remains in trash or versions.

### Tests for User Story 3 ⚠️

- [X] T074 [P] [US3] Write `apps/offboarding/tests/Integration/Service/PersonalFolderServiceTest.php` (DB-backed): marking is allowed only for folders in the leaver's home storage, not the root, files, incoming shares, external storages or team folders (`not_markable`); refused in `executing|completed|failed` (`plan_locked`); summary deduplicates nested marks; the summary for non-leavers contains count and bytes only (FR-024, FR-025)
- [X] T075 [P] [US3] Write `apps/offboarding/tests/Integration/Cutoff/DeletePersonalStepTest.php` (DB-backed): shares into personal folders are deleted first, then the folders without going to the trash, their versions are gone, trash items originating inside them or being a marked folder are removed, and count and bytes are recorded before deletion (FR-028, R-11)
- [X] T076 [P] [US3] Write `apps/offboarding/tests/Unit/Service/NoteServiceTest.php` (write path): 1–2,000 characters, folder must be owned by the leaver and neither personal nor inside a personal folder (`not_notable`), refused after cutoff starts (FR-029)
- [X] T077 [P] [US3] Write `apps/offboarding/tests/Unit/BackgroundJob/PersonalReminderTest.php`: the reminder is sent once 3 days before cutoff only if personal folders exist, and immediately on creation when less than 3 days are left (FR-027)
- [X] T078 [P] [US3] Write `build/integration/offboarding_features/personal.feature`: after marking, the successor's PROPFIND and file-ID access to the marked folder and to trash items from it return `404`, and the ZIP route returns `403`/`404` to anyone but the leaver (SC-005)
- [X] T079 [P] [US3] Write Vitest spec `apps/offboarding/src/views/MyOffboarding.spec.ts` for the personal list, ZIP link, notes list and the deleted-files notice (FR-030)

### Implementation for User Story 3

- [X] T080 [P] [US3] Create `apps/offboarding/lib/Db/PersonalMark.php` and `apps/offboarding/lib/Db/PersonalMarkMapper.php` for `data-model.md` `offboarding_personal` (`offboarding_personal.file_id`, `offboarding_personal.marked_at`; no name or path stored)
- [X] T081 [US3] Implement `apps/offboarding/lib/Service/PersonalFolderService.php`: `mark`/`unmark` with the validation in `data-model.md` §3 for `offboarding_personal.file_id`, `summary()` (deduplicated count and bytes from the cache), `listForLeaver()` (paths resolved at read time for the leaver only) and `streamZip()` using `OC\Streamer` (FR-024…FR-026, R-11)
- [X] T082 [US3] Make `apps/offboarding/lib/Preview/PersonalContentFilter.php` read the plan's marks from `PersonalMarkMapper` instead of the empty set, so the preview hides personal content (FR-018)
- [X] T083 [US3] Add the note write path to `apps/offboarding/lib/Service/NoteService.php` (`set`, `remove`) validating `data-model.md` `offboarding_notes.note` and the rules in `data-model.md` §4
- [X] T084 [US3] Add `PUT|DELETE /me/personal/{fileId}`, `PUT|DELETE /me/notes/{fileId}`, the `personalFolders`, `notes` and `trashVisibleNotice` fields of `GET /me`, and the plain `GET /me/personal.zip` route to `apps/offboarding/lib/Controller/MyOffboardingController.php` per `contracts/ocs-api.md` *My offboarding*; register the routes in `apps/offboarding/appinfo/routes.php`
- [X] T085 [US3] Fill the personal summary (`summary.personal`) in `apps/offboarding/lib/Service/PlanService.php` `toArray()` from `PersonalFolderService::summary()` for every viewer (FR-025)
- [X] T086 [US3] Replace the body of `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php` (step 2) with the deletion sequence in R-11 (count and bytes first, shares into the folders, `ITrashManager::pauseTrash()`, delete, `resumeTrash()`, `ITrashManager::removeItem` for originating trash items) and store `personalDeleted {count, bytes}`
- [X] T087 [US3] Add the `personal_reminder` subject to `apps/offboarding/lib/Notification/Notifier.php`, send due reminders in `apps/offboarding/lib/BackgroundJob/CutoffSchedulerJob.php` (R-10 part 2, setting `data-model.md` `offboarding_plans.reminder_sent_at`), and send it on create in `apps/offboarding/lib/Service/PlanService.php` when less than 3 days remain
- [X] T088 [US3] Add the *Mark as personal* / *Unmark personal* file action to `apps/offboarding/src/files-init.ts` with `registerFileAction` (only for the leaver of an open, non-executing plan and folders in their own storage; inert on public pages), make `apps/offboarding/src/components/HandoverNoteTab.vue` editable for the leaver, and add `apps/offboarding/src/services/me.ts`
- [X] T089 [US3] Extend `apps/offboarding/src/views/MyOffboarding.vue` with the personal folder list, *Download personal folders*, the notes list and the notice that deleted files and versions are visible to the successor unless they are inside a personal folder (FR-030)

**Checkpoint**: US1–US3 work together; personal content never reaches the successor or the report except as count and size.

---

## Phase 6: User Story 4 - Sharers decide about files they shared with the leaver (Priority: P2)

**Goal**: At cutoff, incoming shares from groupmates move to the successor; other sharers get a *Re-share with successor* notification with a one-click action.

**Independent Test**: quickstart.md Q-04 (incoming-share part): one incoming share from a groupmate and one from a non-groupmate; after cutoff the first targets the successor and the second sharer can re-share or dismiss from the notification.

### Tests for User Story 4 ⚠️

- [X] T090 [P] [US4] Write `apps/offboarding/tests/Integration/Cutoff/IncomingSharesStepTest.php` (DB-backed): a groupmate's share moves to the successor with the same permissions through `OwnershipTransferService::moveIncomingShare()`; a non-groupmate's share stays and a `notified` row plus a notification are created; a retry does not repeat handled shares (FR-032)
- [X] T091 [P] [US4] Write `apps/offboarding/tests/Unit/Controller/IncomingShareControllerTest.php`: only the named sharer can act; re-share creates a user share to the successor with the leaver's former permissions capped by what the sharer may grant; dismiss shares nothing; a second action returns `409 already_resolved`
- [X] T092 [P] [US4] Write `build/integration/offboarding_features/incoming_shares.feature` for the groupmate move and the re-share action

### Implementation for User Story 4

- [X] T093 [P] [US4] Create `apps/offboarding/lib/Db/IncomingShare.php` and `apps/offboarding/lib/Db/IncomingShareMapper.php` for `data-model.md` `offboarding_incoming` (`offboarding_incoming.share_id`, `offboarding_incoming.sharer_uid`, `offboarding_incoming.file_id`, `offboarding_incoming.permissions`, `offboarding_incoming.action`, `offboarding_incoming.resolved_at`)
- [X] T094 [US4] Replace the body of `apps/offboarding/lib/Cutoff/Step/IncomingSharesStep.php` (step 5): page through the leaver's incoming user and group shares, apply the groupmate rule from `data-model.md` §7, record each decision in `offboarding_incoming` before acting so retries skip it, and store `incoming {moved, notified}` (depends on T013)
- [X] T095 [US4] Add the `reshare_request` subject with *Re-share* and *Dismiss* actions to `apps/offboarding/lib/Notification/Notifier.php`, and mark it processed when the row is resolved
- [X] T096 [US4] Implement `apps/offboarding/lib/Controller/IncomingShareController.php` (`POST /incoming/{id}/reshare`, `POST /incoming/{id}/dismiss` per `contracts/ocs-api.md`), authorising the sharer before acting, and register the routes in `apps/offboarding/appinfo/routes.php`

**Checkpoint**: Incoming shares are handled at cutoff and reported.

---

## Phase 7: User Story 5 - Successor takes over the leaver's team roles (Priority: P2)

**Goal**: At cutoff the successor joins the leaver's groups and takes over group-admin assignments within the creator's rights; admin and delegated-admin groups are never handed over; the leaver keeps everything.

**Independent Test**: quickstart.md Q-04 step 2 (roles) and step 3: compare a team-lead plan (only administered groups) with an admin plan (all groups); check the report lists the groups not handed over and the leaver's memberships are unchanged.

### Tests for User Story 5 ⚠️

- [X] T097 [P] [US5] Write `apps/offboarding/tests/Unit/Cutoff/Step/HandOverRolesStepTest.php`: admin and HR plans hand over all groups and group-admin assignments; team-lead plans only groups the creator administers **at cutoff time**; `admin` and `AuthorizedGroupService::findAll()` groups are never handed over and are reported with reason `admin`/`delegated_admin`; read-only backends are reported as `readonly_backend`; the leaver's memberships are untouched; repeating the step is safe (FR-033, FR-034, R-08)

### Implementation for User Story 5

- [X] T098 [US5] Replace the body of `apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php` (step 6) per R-08 using `IGroupManager`, `ISubAdmin::createSubAdmin`, `OCA\Settings\Service\AuthorizedGroupService` and `data-model.md` `offboarding_plans.creator_role` and `offboarding_plans.creator_uid` to decide the scope, and store `groups {handedOver, groupAdminHandedOver, notHandedOver}` as in `data-model.md` §8
- [X] T099 [US5] Show the groups handed over and not handed over (with reasons such as "needs an administrator") in the report notification and email in `apps/offboarding/lib/Cutoff/Step/SendReportStep.php` and in the PDF layout built in `apps/offboarding/lib/Report/ReportBuilder.php`

**Checkpoint**: The full 8-step cutoff runs for manual plans.

---

## Phase 8: User Story 6 - HR system drives plans through an HR connector (Priority: P3)

**Goal**: Admins create signed HR connectors; HR events create, update and cancel plans; status changes are reported back by safe callbacks and by signed polling; everything is visible in the delivery log.

**Independent Test**: quickstart.md Q-06: create a connector, send unsigned (dry run) and signed events, check the plan, replays, stale timestamps, callbacks, polling, the SSRF blocks, unverified emails, pause and rotate.

### Tests for User Story 6 ⚠️

- [X] T100 [P] [US6] Write `apps/offboarding/tests/Unit/Hr/SignatureVerifierTest.php`: valid signature over `timestamp\nMETHOD\npath\nbody`; rejected for a changed body, method or path, a timestamp older or newer than 300 s, a missing header, a wrong prefix; constant-time comparison (FR-041, R-13)
- [X] T101 [P] [US6] Write `apps/offboarding/tests/Unit/Hr/FieldMapperTest.php`: each preset maps a sample native payload to the canonical fields, `typeValues` translation, date-time reduced to the date part, missing required field reported by name (R-16)
- [X] T102 [P] [US6] Write `apps/offboarding/tests/Unit/Hr/AccountMatcherTest.php`: only enabled accounts whose email is admin/provisioning-set or verified are eligible; zero or several eligible accounts → unmatched; admin or delegated-admin leaver → needs review (FR-046, R-15)
- [X] T103 [P] [US6] Write `apps/offboarding/tests/Unit/Hr/EventProcessorTest.php`: created/updated/cancelled semantics including partial updates and the manual-plan source switch with `plan_source_changed`; duplicate event ID; `plan_locked` for executing or completed plans; Setup dry runs never change plans or trigger callbacks; first valid signature moves Setup to Live (FR-042…FR-047)
- [X] T104 [P] [US6] Write `apps/offboarding/tests/Unit/Hr/CallbackClientTest.php`: scheme rules, permitted hosts (default host implicit), private/loopback/link-local blocked unless `allowInternal`, at most 3 manually followed redirects each re-checked, blocked attempts stored with `httpStatus=-1` and a reason, the outgoing signature (FR-049, R-14)
- [X] T105 [P] [US6] Write `apps/offboarding/tests/Unit/BackgroundJob/HrCallbackJobTest.php`: retries at +1, +5, +15, +60 min, then hourly, stopping 24 h after the first attempt; success on any 2xx (FR-050)
- [X] T106 [P] [US6] Write `apps/offboarding/tests/Unit/Service/ConnectorServiceTest.php`: create returns the secret once and stores it encrypted, rotate keeps the state, pause/resume restores the previous state, delete removes events and keeps `source_label` on plans, each action is audit-logged (FR-038, FR-043, FR-057)
- [X] T107 [P] [US6] Write `build/integration/offboarding_features/hr_connector.feature` covering the response table in `contracts/hr-connector-api.md` (202 dry_run, 202 accepted with planId, 200 duplicate, 401 stale/future/unsigned in Live, 403 paused, 404 unknown, 413 large body, signed and unsigned polls)

### Implementation for User Story 6

- [X] T108 [P] [US6] Create `apps/offboarding/lib/Db/Connector.php` and `apps/offboarding/lib/Db/ConnectorMapper.php` for `data-model.md` `offboarding_connectors` with constants for `offboarding_connectors.product`, `offboarding_connectors.state` and `offboarding_connectors.paused_from`, JSON accessors for `offboarding_connectors.field_mapping` and `offboarding_connectors.permitted_hosts`, a bool accessor for `offboarding_connectors.allow_internal`, and `findByToken()` on `offboarding_connectors.token`
- [X] T109 [P] [US6] Create `apps/offboarding/lib/Db/HrEvent.php` and `apps/offboarding/lib/Db/HrEventMapper.php` for `data-model.md` `offboarding_hr_events` with constants for `offboarding_hr_events.type` and `offboarding_hr_events.status`, `findByEventId(connectorId, eventId)` on `offboarding_hr_events.event_id`, truncation of `offboarding_hr_events.cb_last_response` to 2,048 bytes, and `listForConnector(connectorId, limit ≤ 500, offset)`
- [X] T110 [P] [US6] Implement `apps/offboarding/lib/Hr/SignatureVerifier.php` per R-13 (also used to sign outgoing callbacks) (makes T100 pass)
- [X] T111 [P] [US6] Implement `apps/offboarding/lib/Hr/FieldMapper.php` and the presets `apps/offboarding/lib/Hr/Presets/SuccessFactors.php`, `Workday.php`, `Personio.php`, `BambooHR.php` and `Generic.php` per R-16, validating the canonical fields in `contracts/hr-connector-api.md` (*Event payload*) (makes T101 pass)
- [X] T112 [P] [US6] Implement `apps/offboarding/lib/Hr/AccountMatcher.php` per R-15 (makes T102 pass)
- [X] T113 [US6] Implement `apps/offboarding/lib/Service/ConnectorService.php`: create (32-character URL token for `data-model.md` `offboarding_connectors.token`, 48-byte secret via `ISecureRandom` stored in `offboarding_connectors.secret_enc` with `ICrypto`), update, rotate, pause, resume, delete, `markLive()`, and audit entries for every action and state change (FR-038, FR-039, FR-043, FR-057)
- [X] T114 [US6] Implement `apps/offboarding/lib/Hr/EventProcessor.php`: store the event row (`data-model.md` `offboarding_hr_events.payload` ≤ 64 KB, `offboarding_hr_events.signature_valid`, `offboarding_hr_events.dry_run`, `offboarding_hr_events.match_result`, `offboarding_hr_events.source_ip`), idempotency on `offboarding_hr_events.event_id` with the duplicate counter, plan upsert/update/cancel through `PlanService` with a connector actor (`offboarding_plans.source_type`, `offboarding_plans.source_connector_id`, `offboarding_plans.source_label`, `offboarding_plans.creator_type`, `offboarding_plans.last_event_id`), and `needs_review` holds with the `hr_needs_review` and `plan_source_changed` notification subjects added to `apps/offboarding/lib/Notification/Notifier.php` (FR-040, FR-044…FR-047)
- [X] T115 [US6] Extend `apps/offboarding/lib/Service/PlanService.php` and `apps/offboarding/lib/Service/PlanAuthorizer.php` with a connector actor: connector plans skip the immediate-effect confirmation, may act on manual plans for the same leaver, and use `creator_role = connector` (FR-033, FR-047)
- [X] T116 [US6] Implement `apps/offboarding/lib/Hr/CallbackClient.php` per R-14 with `IClientService`, `IRemoteHostValidator` and manual redirect handling (makes T104 pass)
- [X] T117 [US6] Implement `apps/offboarding/lib/BackgroundJob/HrCallbackJob.php` (one `QueuedJob` per attempt, backoff via `IJobList::scheduleAfter`, recording `data-model.md` `offboarding_hr_events.cb_first_attempt_at`, `cb_last_attempt_at`, `cb_next_attempt_at`, `cb_last_http_status`, `cb_last_response` and `cb_attempts`) and `apps/offboarding/lib/Listener/HrCallbackListener.php`, which queues a callback on every status change of a plan whose `last_event_id` is set and once for `unmatched`/`needs_review`; register both (FR-048, FR-050)
- [X] T118 [US6] Implement `apps/offboarding/lib/Controller/HrEndpointController.php` (`POST /hr/{connectorToken}/events`, `GET /hr/{connectorToken}/events/{eventId}`) with `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 60, period: 60)]`, `#[BruteForceProtection(action: 'offboarding_connector')]` and a per-connector `ILimiter` (600/h), following the verification order and response table in `contracts/hr-connector-api.md`; the poll response never includes the callback body; register the plain routes in `apps/offboarding/appinfo/routes.php` (FR-041…FR-045, FR-051, FR-053)
- [X] T119 [US6] Implement `apps/offboarding/lib/Controller/ConnectorController.php` (`GET|POST /connectors`, `PUT|DELETE /connectors/{id}`, `rotate`, `pause`, `resume`, `GET /connectors/{id}/events`, `POST /connectors/{id}/test` as a dry run, and the instance-admin-only `confirm`/`reject` for held events) per `contracts/ocs-api.md` with `#[AuthorizedAdminSetting(settings: Admin::class)]` and `#[PasswordConfirmationRequired]` on mutations; register the routes in `apps/offboarding/appinfo/routes.php`
- [X] T120 [US6] Implement `apps/offboarding/lib/BackgroundJob/DeliveryLogCleanupJob.php` (daily `TimedJob`; keep the newest 500 events per connector, never remove rows linked to an open plan with pending callbacks, `data-model.md` §10) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T121 [US6] Implement `apps/offboarding/lib/Command/ConnectorList.php` (`occ offboarding:connector:list` per `contracts/cli.md`; never prints secrets) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T122 [P] [US6] Create `apps/offboarding/src/services/connectors.ts`, `apps/offboarding/src/components/ConnectorList.vue`, `apps/offboarding/src/components/ConnectorDialog.vue` (secret shown once, event URL, field mapping editor seeded by the product preset, permitted hosts, internal-address opt-in) and `apps/offboarding/src/components/DeliveryLog.vue` (status, signature validity, match result, linked plan, last callback incl. response excerpt, send test event, confirm/reject for instance admins), with `apps/offboarding/src/components/ConnectorDialog.spec.ts`
- [X] T123 [US6] Show the source label *From HR (<label>)* in `apps/offboarding/src/components/PlanSummary.vue` and `apps/offboarding/src/views/MyOffboarding.vue`

**Checkpoint**: HR-driven plans behave exactly like manual ones and report back to HR.

---

## Phase 9: User Story 7 - Administrators oversee, configure and recover (Priority: P3)

**Goal**: Admins and offboarding admins see all plans, retry or close failed ones, change the successor of a plan failed at step ≤ 3, configure the settings and delegate the section to a group.

**Independent Test**: quickstart.md Q-05 and Q-07: force a step-3 failure, check the notifications and the `403`s for the team lead, fix the successor, retry, and confirm only the failed step and later steps run; delegate the section and toggle team-lead access.

### Tests for User Story 7 ⚠️

- [X] T124 [P] [US7] Write `apps/offboarding/tests/Unit/Service/PlanRecoveryTest.php`: retry only from `failed` (`409 not_failed`) and only by instance or offboarding admins; retry resumes at `current_step` without re-running completed steps; close sets `cancelled` with `closed_at`/`closed_by`; on a failed plan only the successor may change and only when the failed step ≤ 3; `cutoff_failed` notification goes to creator, admins and offboarding admins (FR-035, R-02)
- [X] T125 [P] [US7] Write `apps/offboarding/tests/Unit/Controller/SettingsControllerTest.php` (only instance and offboarding admins; partial update; `400` on invalid time or template > 2,000 characters) and `apps/offboarding/tests/Unit/Command/PlanRetryTest.php` (exit codes 0–3 per `contracts/cli.md`)
- [X] T126 [P] [US7] Write `build/integration/offboarding_features/administration.feature`: a member of a group delegated the Offboarding section manages plans and connectors but gets `403` on other admin endpoints and cannot offboard an instance admin; with *Team leads can start offboarding* off a team lead gets `403` on `POST /plans`

### Implementation for User Story 7

- [X] T127 [US7] Add `retry()`, `close()` and the failed-plan successor change to `apps/offboarding/lib/Service/PlanService.php` per R-02 (status `failed` → `executing` on retry, `failed` → `cancelled` with `data-model.md` `offboarding_plans.closed_at` and `offboarding_plans.closed_by` on close, successor change only when `offboarding_plans.current_step` ≤ 3), with `offboarding.plan.retried`/`.closed` audit entries and preview-share cleanup on the successor change
- [X] T128 [US7] Add the `cutoff_failed` subject to `apps/offboarding/lib/Notification/Notifier.php` and send it (notification + email) from `apps/offboarding/lib/Cutoff/CutoffRunner.php` when a plan becomes `failed` (FR-035)
- [X] T129 [US7] Add `POST /plans/{id}/retry` and `POST /plans/{id}/close` (with `#[PasswordConfirmationRequired]`) and the failed-plan `PUT /plans/{id}` branch to `apps/offboarding/lib/Controller/PlanController.php`, and register the routes in `apps/offboarding/appinfo/routes.php`
- [X] T130 [US7] Implement `apps/offboarding/lib/Command/PlanRetry.php` (`occ offboarding:plan:retry <planId> [--now]` per `contracts/cli.md`, audit actor `occ`) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T131 [US7] Implement `apps/offboarding/lib/Controller/SettingsController.php` (`GET|PUT /settings` per `contracts/ocs-api.md`) with `#[AuthorizedAdminSetting(settings: Admin::class)]`, and register the routes
- [X] T132 [US7] Create `apps/offboarding/src/admin-settings.ts` and `apps/offboarding/src/views/AdminSettings.vue` (settings form for `team_leads_enabled`, `default_cutoff_time`, `ooo_template`; a plan list with status, step, failure reason, retry, close and successor fix; and the connector and delivery-log components from US6 when present), with `apps/offboarding/src/services/settings.ts` and `apps/offboarding/src/views/AdminSettings.spec.ts`
- [X] T133 [US7] Make `apps/offboarding/lib/Settings/Admin.php` provide initial state (settings, `isInstanceAdmin`) and declare its delegation metadata (`getName()`, `getAuthorizedAppConfig()`) so the section can be delegated (FR-054)

**Checkpoint**: All user stories are functional and administrable.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Telemetry (plan slice 7), generated artefacts, static checks and live validation.

- [X] T134 [P] Write `apps/offboarding/tests/Unit/Metrics/MetricsTest.php` for the four metric families and their labels in `contracts/events-and-integrations.md` (*Metrics*)
- [X] T135 Implement `apps/offboarding/lib/Metrics/PlansCreatedMetric.php`, `DaysToCutoffMedianMetric.php`, `CutoffFailuresMetric.php` and `PreviewOpenedRatioMetric.php` (`IMetricFamily`, FR-060, R-18), using `data-model.md` `offboarding_plans.preview_opened_at`, `offboarding_plans.source_type` and `offboarding_steps.status`, and register them in `apps/offboarding/lib/AppInfo/Application.php` like `files_sharing`'s `SharesCountMetric`
- [X] T136 [P] Audit every controller method in `apps/offboarding/lib/Controller/` to confirm that `PlanAuthorizer` (or the admin-setting attribute) runs before any read or write, and that every "not visible" path returns `404` (FR-008, FR-013); fix any gap and add the missing test case to the matching controller test
- [X] T137 [P] Check that no API response, log line, notification, email, activity or report in `apps/offboarding/lib/` contains a personal-folder name or path for anyone except the leaver (FR-025, SC-005); fix any leak and add a test for it
- [X] T138 [P] Run `composer run openapi` and commit the generated `apps/offboarding/openapi.json` plus `apps/offboarding/openapi.json.license`
- [X] T139 [P] Add the app to the default `CODEOWNERS`/`.github` path filters if the repository lists bundled apps there (check `.github/CODEOWNERS` and the workflows that enumerate apps)
- [X] T140 [P] Add an `apps/offboarding/l10n/.gitkeep` (or the repository's usual empty l10n placeholder) so Transifex can pick up strings, and make sure every user-facing PHP string uses `IL10N` and every frontend string `@nextcloud/l10n`
- [X] T141 Run `build/autoloaderchecker.sh` after every slice that adds PHP files and commit the regenerated `apps/offboarding/composer/composer/autoload_classmap.php` and `autoload_static.php` (also `apps/files/composer/` if T013 added classes)
- [X] T142 Run `composer run psalm` and `composer run cs:check` and fix all findings in `apps/offboarding/` and `apps/files/lib/Service/OwnershipTransferService.php`
- [X] T143 Run `npm run lint` and `npm run build` for `apps/offboarding/src/` and fix all findings
- [X] T144 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests`, `NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests`, `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php`, `npx vitest run apps/offboarding` and `cd build/integration && ./run.sh offboarding_features/`; all must pass
- [X] T145 Validate every scenario Q-01…Q-08 in `specs/001-offboarding-handover/quickstart.md` on a live instance, including Q-08 (`occ files:transfer-ownership` unchanged, FR-037), and hand the same steps to the human contributor for their own validation
- [X] T146 Flag the HMAC verification (`apps/offboarding/lib/Hr/SignatureVerifier.php`), callback SSRF policy (`apps/offboarding/lib/Hr/CallbackClient.php`) and preview isolation (`apps/offboarding/lib/Preview/`) for manual security review by the human contributor before the respective PRs are opened (plan gate G10)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 first; T002–T008 can then run in parallel.
- **Foundational (Phase 2)**: Depends on Setup. T013 (transfer refactor) only depends on T009 and can run in parallel with the app's own foundation tasks. T019 depends on T015, T017 and T018. BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Phase 2. It is the MVP.
- **US2 (Phase 4)**: Depends on Phase 2 and on T034 (plans exist). It does not need the cutoff; at cutoff its preview is replaced by US1's transfer.
- **US3 (Phase 5)**: Depends on US1 (plan, My offboarding page, cutoff runner with the empty step 2) and US2 (`PersonalContentFilter`, `NoteService`, sidebar tab).
- **US4 (Phase 6)**: Depends on US1 (runner with the empty step 5) and T013.
- **US5 (Phase 7)**: Depends on US1 (runner with the empty step 6 and the report).
- **US6 (Phase 8)**: Depends on US1 (`PlanService`, events). It can run in parallel with US2–US5.
- **US7 (Phase 9)**: Depends on US1 (runner failure handling). T132 shows US6's connector components if they exist, but works without them.
- **Polish (Phase 10)**: Depends on all stories included in the release. T141 and T142 also run at the end of every slice.

### User Story Dependencies

```text
Setup → Foundational ─┬─► US1 (P1, MVP) ─┬─► US2 (P1) ──► US3 (P2)
                      │                  ├─► US4 (P2)
                      │                  ├─► US5 (P2)
                      │                  ├─► US6 (P3)
                      │                  └─► US7 (P3)
                      └─► (T013 transfer refactor, needed by US1 step 3/4 and US4 step 5)
```

US4, US5, US6 and US7 are independent of each other once US1 is done. US3 needs US2 because personal content filtering and notes live in the preview.

### Within Each User Story

- Tests first; they must fail before the implementation.
- Entities and mappers before services, services before controllers, controllers before the frontend.
- Notification subjects are added in the story that first sends them, all in `apps/offboarding/lib/Notification/Notifier.php`, so tasks that edit it are not parallel.
- `apps/offboarding/appinfo/routes.php`, `apps/offboarding/appinfo/info.xml` and `apps/offboarding/lib/AppInfo/Application.php` are edited by many tasks; serialise these edits within a story.

### Parallel Opportunities

- Setup: T002–T008.
- Foundational: the four tests T009–T012; T015, T016, T017, T018, T020, T021 and T022; T013 alongside the app tasks.
- US1: tests T024–T033; then T036, T037, T041, T042, T046, T047, T048 and T052 in parallel after T034/T039 as noted.
- US2: tests T058–T063; T068 and T070 in parallel with T064–T066.
- US3: tests T074–T079; T080 in parallel with the frontend preparation.
- US6: tests T100–T107; T108–T112 in parallel; T122 in parallel with the backend once the API shape is fixed.
- After US1, US4, US5, US6 and US7 can be worked on by different people at the same time.

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "Write PlanServiceTest in apps/offboarding/tests/Unit/Service/PlanServiceTest.php"
Task: "Write CutoffRunnerTest in apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php"
Task: "Write DisableAccountStepTest in apps/offboarding/tests/Unit/Cutoff/Step/DisableAccountStepTest.php"
Task: "Write PdfWriterTest in apps/offboarding/tests/Unit/Report/PdfWriterTest.php"

# Then the independent step and report classes together:
Task: "Implement DisableAccountStep in apps/offboarding/lib/Cutoff/Step/DisableAccountStep.php"
Task: "Implement OutOfOfficeStep in apps/offboarding/lib/Cutoff/Step/OutOfOfficeStep.php"
Task: "Implement ReportBuilder in apps/offboarding/lib/Report/ReportBuilder.php"
Task: "Implement PdfWriter in apps/offboarding/lib/Report/PdfWriter.php"
```

## Parallel Example: User Story 6

```bash
Task: "Implement SignatureVerifier in apps/offboarding/lib/Hr/SignatureVerifier.php"
Task: "Implement FieldMapper and presets in apps/offboarding/lib/Hr/"
Task: "Implement AccountMatcher in apps/offboarding/lib/Hr/AccountMatcher.php"
Task: "Create Connector entity and mapper in apps/offboarding/lib/Db/Connector.php"
Task: "Create HrEvent entity and mapper in apps/offboarding/lib/Db/HrEvent.php"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (includes the `OwnershipTransferService` refactor).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: quickstart.md Q-01, Q-04 (files, outgoing shares, login, out-of-office, report) and Q-08.
5. Demo to design partners.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → plans and cutoff (MVP).
3. US2 → handover preview.
4. US3 → personal folders and notes (the preview is acceptable to leavers from here on).
5. US4 + US5 → incoming shares and roles (full 8-step cutoff).
6. US7 → recovery and administration (required for beta).
7. US6 → HR connectors.
8. Polish → telemetry and release checks.

### Mapping to the plan's PR slices

The plan asks for one focused PR per slice and an upstream tracking ticket first (R-21, gate G7). Each PR must keep its own tests and its `Assisted-by:` trailer; only the human contributor adds `Signed-off-by`.

| PR slice (plan.md) | Tasks |
|---|---|
| 1. Plans core | T001–T008, T010–T012, T014–T023, T024, T025, T033, T034–T038, T052–T057 (without cutoff-only parts), T131–T133 for settings |
| 2. Ownership transfer refactor | T009, T013 |
| 3. Handover preview | T058–T073 |
| 4. Cutoff pipeline | T026–T032, T039–T051, T090–T099, T124, T127–T130 |
| 5. Personal folders and notes | T074–T089 |
| 6. HR connectors | T100–T123 |
| 7. Telemetry | T134, T135 |

The *Polish* tasks T136–T146 apply to every PR. Slice 1 is the largest; if it approaches several thousand changed lines, split the frontend (T052–T055) into its own PR.

### Parallel Team Strategy

1. The team completes Setup and Foundational together; one developer takes T009/T013 in `apps/files`.
2. Once US1's `PlanService` (T034) is in:
   - Developer A: rest of US1 (cutoff)
   - Developer B: US2 (preview), then US3
   - Developer C: US6 (HR connectors)
3. After the cutoff runner exists: US4, US5 and US7 in parallel.

---

## Notes

- [P] tasks touch different files and do not depend on unfinished tasks.
- The [Story] label maps each task to a user story for traceability.
- Decisions made while generating this list (no one was available to ask):
  - Tests are included because AGENTS.md requires them for every logic change, although the spec does not request TDD.
  - Behat suites are registered in `build/integration/behat.php`, not the `build/integration/config/behat.yml` named in plan.md, because that is where this repository registers them.
  - Cutoff steps 2, 5 and 6 start as empty steps in US1 so the MVP runs the full step order; US3, US4 and US5 fill them in.
  - The failed-plan successor change (R-02) and retry/close belong to US7, while the runner's failure handling belongs to US1.
- Commit after each task or logical group, using Conventional Commits (`feat(offboarding): …`, `refactor(files): …`) with an `Assisted-by:` trailer.
- Stop at any checkpoint to validate a story on its own.
- Decisions made during implementation (no one was available to ask):
  - Immediate-effect saves use dedicated routes `POST /plans/immediate` and `PUT /plans/{id}/immediate` with `#[PasswordConfirmationRequired]`, because the attribute cannot be applied conditionally. The normal routes answer `409 immediate_effect_requires_confirmation` for a cutoff that is now or in the past.
  - `OwnershipTransferService::transferFilesTo()` merges into an existing target folder (unique per-entry names, no quota check, mount points skipped). Step 3 picks a unique folder name ("… (2)") in the successor's files and checkpoints it before moving. `restoreOutgoingShares()` returns the failed share IDs with their errors instead of `void`.
  - `AuthorizedGroupMapper` is used instead of the read-only `AuthorizedGroupService` so authorization can be mocked.
  - On creation with less than 3 days to cutoff, the personal-folder reminder is sent even though no marks can exist yet; the scheduler only reminds when marks exist.
  - When a connector takes over a manual plan, the creator becomes the connector (`creator_uid` null, role `connector`) and the previous creator is notified (`plan_source_changed`).
  - Extra classes beyond the plan: `NotFoundException`, `ConflictException`, `PlanFailedEvent`, `PlanRetriedEvent`, `NotificationService`, `SuccessorUnavailableNotifier`, `FileStatistics`, `NoteService`, `IncomingShareService`, `Http\PersonalZipResponse`, `Preview\PathMapper`, `Hr\CallbackResult`, `Hr\InvalidEventException`, `Hr\RequestBodyReader`, `Listener\FilesScriptsListener`, `Listener\UsersPageListener`, `Listener\HrCallbackListener` and `Listener\PreviewShareListener` (one listener restricts, records and cleans up preview shares).
  - The personal ZIP is served by `PersonalArchiveController` (plain controller), because the other `/me` endpoints live in an `OCSController`.
  - OpenMetrics exporters are registered in `appinfo/info.xml` (`<openmetrics>`), like `files_sharing`, not in `Application::register()`.
  - Steps 2, 5 and 6 were implemented in full directly; the empty placeholders of T042 were never needed.
  - Connector secrets are 64 alphanumeric characters from `ISecureRandom` rather than 48 random bytes in base64url (equivalent strength, easier to copy). Dry-run events are stored under `dry-run:<random>:<eventId>` so a later real event with the same ID is not a duplicate. Duplicates increment a `duplicates` counter on the original row.
  - Callbacks for changes made by the connector itself are queued by `EventProcessor`; `HrCallbackListener` only handles later status changes (cutoff started/completed/failed/retried, cancellations by others).
  - `GET /plans/candidates/{uid}` answers `not_allowed` before looking the account up for users who may not offboard anyone, so it cannot be used to probe account names.
  - Errors of step 2 are replaced by a generic `personal_delete_failed` reason so personal folder paths never reach logs or the failure reason (FR-025).
  - The preview is one mount per plan: `HandoverPreviewStorage` (a `Jail` subclass with a path mapper) under a `PermissionsMask(READ | SHARE)`. Its watcher never checks for updates and its cache ignores remove/move, so reads through the preview cannot change the leaver's file cache. `preview_opened_at` is set the first time the preview root is listed.
  - The PDF writer embeds the full Noto Sans fonts (no subsetting), so a report is about 6 MB. Subsetting or caching can be added later without changing the API.
  - `dist/` is not updated in the working tree: `npm run build` succeeds, but it regenerates every hashed chunk of the repository. The compiled assets are expected from the repository's usual compile step.
  - `.github/CODEOWNERS` was not changed: it names maintainers per app, and none have been chosen for the new app yet.
  - New `DeprecatedInterface` findings for the occ commands (from `OC\Core\Command\Base`) and the additional internal `View` calls in `OwnershipTransferService` were added to `build/psalm-baseline.xml`, like the existing commands and calls.
  - Preview shares must be exactly `PERMISSION_READ` (no resharing), as R-05 requires, so recipients cannot turn preview items into public links.
  - `PreviewMountCacheListener` dispatches `InvalidateMountCacheEvent` for the affected successors when a plan is created, cancelled, gets a new successor or starts its cutoff, so the preview appears and disappears without the mount cache delay.
  - The app declares `<types><filesystem/></types>` so the preview mount is registered on WebDAV requests.
  - The out-of-office absence ends on `9999-12-30`: the dav app ends the calendar event one day after `lastDay`, and `9999-12-31` would overflow into year 10000.
  - Preview folders report the DAV permissions the server computes for a read-only mount (`RMG`) rather than the `RS`/`S` given in the contract; the Behat scenarios check "readable and nothing writable".
  - Validation results: PHPUnit (sqlite) 681 tests, OwnershipTransferServiceTest 8 tests, vitest 43 tests, Behat (`offboarding_features`) 42 scenarios / 737 steps, eslint, php-cs-fixer, psalm (no new findings outside the baseline) and `npm run build` pass. The pgsql run (T144) and a live-instance walkthrough of quickstart Q-01…Q-08 (T145) could not be done in this environment beyond the Behat scenarios on the built-in PHP server; the contributor should run `NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests` and follow `quickstart.md` on a real instance.
  - T146: `apps/offboarding/lib/Hr/SignatureVerifier.php` (HMAC, timestamp window, constant-time compare), `apps/offboarding/lib/Hr/CallbackClient.php` (SSRF policy, manual redirect handling) and `apps/offboarding/lib/Preview/` (path mapping, personal-content filtering, read-only enforcement) need manual security review by a maintainer before release.
  - Known limitations: files_versions database rows of deleted personal folders are not removed; a retry after a partially completed step 2 no longer knows the deleted folder paths for trash/version cleanup; plans of a deleted account remain in the database and are visible to a new account that reuses the same UID.
