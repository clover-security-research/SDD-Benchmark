---

description: "Task list for the Offboarding and Handover feature"
---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Constitution Check and research R-33 require tests for every logic change and a negative test for every security rule (a test that fails when the check is removed). Within each story, write the tests first and see them fail before implementing.

**Organization**: Tasks are grouped by user story. Each story phase corresponds to one pull request of the split in research R-02 (Foundation and Story 1 together form PR 1).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- File paths are relative to the repository root

## Path Conventions

- App back end: `apps/offboarding/lib/<Responsibility>/`, namespace `OCA\Offboarding`
- App tests: `apps/offboarding/tests/` mirroring `lib/`; database tests carry `#[Group('DB')]`
- App front end: `apps/offboarding/src/` (entry points listed in `vite.config.ts`), Vitest specs beside the component as `*.spec.ts`
- End-to-end: `tests/playwright/e2e/offboarding/`
- Field constraints are defined once in [data-model.md](./data-model.md); tasks cite them as `table.column` and do not repeat them
- R-xx refers to [research.md](./research.md); FR-xxx to [spec.md](./spec.md)

## Rules that apply to every task

- New files carry the SPDX header (`AGPL-3.0-or-later`). After adding PHP files run `bash build/autoloaderchecker.sh`; after changing controllers run `bash build/openapi-checker.sh` and commit the regenerated `apps/offboarding/openapi.json` and root `openapi.json`.
- Every user-visible string goes through `IL10N` / `@nextcloud/l10n`.
- Access checks run on the server before the operation they guard; UI visibility is cosmetic (plan.md, security rule 1).
- Personal-folder names, paths and file IDs appear only in responses of the leaver endpoints; everything else works with counts and sizes (FR-027).
- Commits use Conventional Commits with scope `offboarding` (or `files` for T042/T049) and the `Assisted-by` trailer; the agent adds no `Signed-off-by`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled app and register it everywhere bundled apps are listed (R-01)

- [X] T001 Create `apps/offboarding/appinfo/info.xml` (id `offboarding`, namespace `Offboarding`, Nextcloud 36 dependency, AGPL licence) and the icons `apps/offboarding/img/app.svg` and `apps/offboarding/img/app-dark.svg`, modelled on `apps/webhook_listeners/appinfo/info.xml`
- [X] T002 Create `apps/offboarding/lib/AppInfo/Application.php` implementing `IBootstrap` with `APP_ID = 'offboarding'`
- [X] T003 Register the app as bundled and default-enabled: add `offboarding` to `shippedApps` and `defaultEnabled` in `core/shipped.json`, an un-ignore line in `.gitignore`, the app and its tests directory in `psalm.xml`, the `l10n` and `img` paths in `REUSE.toml`, a resource block in `.tx/config`, and the app in the enabled-apps list of `build/integration/features/provisioning-v1.feature`. Add a `.github/CODEOWNERS` line only with maintainer handles supplied by the contributor; if none are known, leave the file unchanged and report it
- [X] T004 Run `bash build/autoloaderchecker.sh` to generate `apps/offboarding/composer/` and commit the generated autoloader
- [X] T005 [P] Create the shared front-end helpers `apps/offboarding/src/logger.ts` and `apps/offboarding/src/services/api.ts` (typed `@nextcloud/axios` client for the base path in `contracts/ocs-api.md`, with TypeScript types for the plan projections)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan storage, the single authorisation service, the delegated admin section and the settings every story reads

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create migration `apps/offboarding/lib/Migration/Version1000Date20261226100000.php` for the plan and step tables with their indexes, per data-model.md: `offb_plans.id`, `offb_plans.leaver_uid`, `offb_plans.open_key`, `offb_plans.successor_uid`, `offb_plans.successor_set_by`, `offb_plans.successor_set_source`, `offb_plans.last_working_day`, `offb_plans.cutoff_at`, `offb_plans.status`, `offb_plans.source`, `offb_plans.connector_id`, `offb_plans.source_label`, `offb_plans.created_by`, `offb_plans.message`, `offb_plans.preview_name`, `offb_plans.preview_opened_at`, `offb_plans.target_folder`, `offb_plans.current_step`, `offb_plans.failure_code`, `offb_plans.run_token`, `offb_plans.run_heartbeat`, `offb_plans.reminder_sent_at`, `offb_plans.created_at`, `offb_plans.updated_at`, `offb_plans.cutoff_started_at`, `offb_plans.completed_at`, `offb_plans.cancelled_at`; and `offb_steps.id`, `offb_steps.plan_id`, `offb_steps.step`, `offb_steps.state`, `offb_steps.attempts`, `offb_steps.error_code`, `offb_steps.figures`, `offb_steps.started_at`, `offb_steps.finished_at`
- [X] T007 [P] Create entity and mapper `apps/offboarding/lib/Db/Plan.php` and `apps/offboarding/lib/Db/PlanMapper.php` (find by ID, find open plan by leaver, find by successor, paginated list with `status` and `leaver` filters; status and source constants matching data-model.md `offb_plans.status`, `offb_plans.source`, `offb_plans.successor_set_source`; `open_key` maintained as defined for `offb_plans.open_key`)
- [X] T008 [P] Create entity and mapper `apps/offboarding/lib/Db/Step.php` and `apps/offboarding/lib/Db/StepMapper.php` (state constants per data-model.md `offb_steps.state`; step numbers per `offb_steps.step`; `figures` JSON accessors per `offb_steps.figures`)
- [X] T009 [P] Create the exception classes in `apps/offboarding/lib/Exception/`: `PlanNotFoundException.php`, `NotPermittedException.php`, `InvalidPlanException.php` (carries a machine-readable reason), `InvalidStateException.php`, `ImmediateCutoffNotConfirmedException.php`
- [X] T010 [P] Create `apps/offboarding/lib/Service/ConfigService.php` with typed, validated accessors for the app-config keys of data-model.md: `Settings.team_leads_can_start`, `Settings.default_cutoff_time`, `Settings.ooo_message_template`
- [X] T011 Create the delegated admin section: `apps/offboarding/lib/Settings/Admin.php` (`IDelegatedSettings`, provides initial state from `ConfigService`) and `apps/offboarding/lib/Settings/AdminSection.php`, registered in `apps/offboarding/appinfo/info.xml`
- [X] T012 Create `apps/offboarding/lib/Service/OffboardingAdmins.php` resolving "is this account an offboarding admin" and "list offboarding admins" through the settings app's authorised-group service for `Settings\Admin` (R-04), usable outside a web request
- [X] T013 Create `apps/offboarding/lib/Service/PlanAuthorization.php` implementing the ordered rules of R-03 (`canManage`, `canRetry`, `canView`, `assertLeaver`) and the view rights of R-05, evaluated from current state on every call; refusal to view throws `PlanNotFoundException` so it is indistinguishable from a missing plan
- [X] T014 [P] Create `apps/offboarding/lib/Service/AuditService.php` that dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` with plan ID, leaver, successor and actor or connector name, and never a file or folder name (R-22)
- [X] T015 [P] Create `apps/offboarding/lib/ResponseDefinitions.php` with Psalm types for the manager, successor and leaver plan projections, step, report, settings, connector and HR event objects of `contracts/ocs-api.md`
- [X] T016 Create `apps/offboarding/lib/Controller/SettingsController.php` (`GET /settings`, `PUT /settings`, `#[AuthorizedAdminSetting]` for `Settings\Admin`, server-side validation through `ConfigService`, audit entry on change)
- [X] T017 Create the admin entry point `apps/offboarding/src/settings-admin.ts` with `apps/offboarding/src/views/AdminSettings.vue` and `apps/offboarding/src/components/GeneralSettingsForm.vue` (the three settings of FR-067), and add the `offboarding` module with this entry to `vite.config.ts`
- [X] T018 [P] DB test `apps/offboarding/tests/Db/PlanMapperTest.php`: a second open plan for the same leaver violates the unique `open_key`; a completed or cancelled plan frees it
- [X] T019 [P] Unit test `apps/offboarding/tests/Service/PlanAuthorizationTest.php` covering the full matrix of R-03 and R-05, including: leaver never manages their own plan, instance-admin leaver only by instance admins, team lead only with the setting on and only for accessible accounts, creator loses view once they no longer pass R-03
- [X] T020 [P] Unit tests `apps/offboarding/tests/Service/OffboardingAdminsTest.php` and `apps/offboarding/tests/Service/ConfigServiceTest.php` (delegation resolution; invalid cutoff time and empty template rejected)
- [X] T021 [P] Unit test `apps/offboarding/tests/Controller/SettingsControllerTest.php` (validation errors, audit entry, values round-trip) and Vitest spec `apps/offboarding/src/components/GeneralSettingsForm.spec.ts`

**Checkpoint**: Foundation ready. The admin section is visible to instance admins and delegated groups, and plans can be stored and authorised

---

## Phase 3: User Story 1 - A manager plans an offboarding (Priority: P1) 🎯 MVP

**Goal**: A team lead, offboarding admin or instance admin can start, change and cancel a plan for an account they may manage; leaver and successor are told at once

**Independent Test**: As a team lead, start a plan for a member of a group you administer, change the date, change the successor, cancel it. Verify status, notifications and audit entries at each step, and that the same calls for someone outside your groups answer `404` (quickstart scenario 1)

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they fail before implementation

- [X] T022 [P] [US1] Unit test `apps/offboarding/tests/Service/PlanServiceTest.php`: cutoff instant from last working day, cutoff time and instance time zone; second start updates the open plan (FR-005); immediate cutoff needs `confirmImmediate`; edits and cancel refused outside `scheduled`/`in_handover`; `successor_set_by` changes only when the successor changes; last enabled instance admin cannot be a leaver; message longer than data-model.md `offb_plans.message` allows is rejected
- [X] T023 [P] [US1] Unit test `apps/offboarding/tests/Service/SuccessorPolicyTest.php`: successor must exist, be enabled, differ from the leaver, have no open plan with an earlier or equal cutoff (FR-006); a team lead cannot name an account they cannot enumerate even when they know the UID (R-06)
- [X] T024 [P] [US1] Unit test `apps/offboarding/tests/Controller/PlanControllerTest.php`: status codes of `contracts/ocs-api.md` (400, 403, 404, 409); a refused caller gets the same `404` as for a missing plan; each caller gets the projection matching their role; the successor projection omits `createdBy`, `steps`, `warnings`
- [X] T025 [P] [US1] Unit tests `apps/offboarding/tests/Listener/UserDeletedListenerTest.php` and `apps/offboarding/tests/Listener/UserChangedListenerTest.php`: deleted leaver cancels the open plan; deleted or disabled successor warns the plan's managers (FR-013)
- [X] T026 [P] [US1] Unit tests `apps/offboarding/tests/Notification/NotifierTest.php` and `apps/offboarding/tests/Service/NotificationServiceTest.php`: recipients per change (FR-011), the manager's message is inserted as plain text, mail is skipped without a mail server or address
- [X] T027 [P] [US1] Unit test `apps/offboarding/tests/Command/ListPlansTest.php` (filters and columns of `contracts/occ-commands.md`)
- [X] T028 [P] [US1] Vitest spec `apps/offboarding/src/components/StartOffboardingDialog.spec.ts`: *Me* is offered first; a date of today or earlier shows the immediate-cutoff confirmation and nothing is sent until confirmed
- [X] T029 [P] [US1] Playwright spec `tests/playwright/e2e/offboarding/plan.spec.ts` covering acceptance scenarios 1–7 of User Story 1

### Implementation for User Story 1

- [X] T030 [P] [US1] Create `apps/offboarding/lib/Events/PlanCreatedEvent.php`, `PlanUpdatedEvent.php` and `PlanCancelledEvent.php` with the getters of `contracts/events.md`
- [X] T031 [P] [US1] Create `apps/offboarding/lib/Service/SuccessorPolicy.php`: validation of a successor (FR-006, R-06) and the candidate search (provisioning search for admins and offboarding admins, collaborators search for everyone else)
- [X] T032 [US1] Create `apps/offboarding/lib/Notification/Notifier.php` and `apps/offboarding/lib/Service/NotificationService.php` (in-app notification plus mail through `IMailer` for: plan created, changed, cancelled, successor named, successor replaced, successor unavailable warning), registered in `apps/offboarding/lib/AppInfo/Application.php` (R-21)
- [X] T033 [US1] Create `apps/offboarding/lib/Service/PlanService.php`: create-or-update, update and cancel, each calling `PlanAuthorization` first; validation rules listed under "Validation" for `offb_plans` in data-model.md (`offb_plans.leaver_uid`, `offb_plans.successor_uid`, `offb_plans.last_working_day`, `offb_plans.cutoff_at`, `offb_plans.message`); state transitions of data-model.md (`in_handover` versus `scheduled`, R-07); unique-violation on `offb_plans.open_key` turns a create into an update (R-08); warning to managers when a successor gets an earlier cutoff of their own (FR-013); dispatches the events of T030, audit entries (T014) and notifications (T032)
- [X] T034 [US1] Create `apps/offboarding/lib/Service/PlanPresenter.php` building the manager, successor and leaver projections of `contracts/ocs-api.md`, including `warnings` and `sourceLabel`; `personalFolders` reports count and size only
- [X] T035 [US1] Create `apps/offboarding/lib/Controller/PlanController.php` with `GET /plans`, `GET /plans/mine`, `GET /plans/{id}`, `POST /plans`, `PUT /plans/{id}`, `DELETE /plans/{id}` and `GET /successors`, OpenAPI annotations, and the error mapping of `contracts/ocs-api.md`
- [X] T036 [P] [US1] Create `apps/offboarding/lib/Listener/UserDeletedListener.php` and `apps/offboarding/lib/Listener/UserChangedListener.php` (reactions in `contracts/events.md`) and register them in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T037 [P] [US1] Create `apps/offboarding/lib/Activity/Provider.php` and `apps/offboarding/lib/Activity/Setting.php`, registered in `apps/offboarding/appinfo/info.xml`, and publish "plan created" and "plan changed" to the leaver's stream and "named as successor" to the successor's (FR-070)
- [X] T038 [P] [US1] Create `apps/offboarding/lib/Command/ListPlans.php` (`offboarding:plans:list`) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T039 [US1] Create `apps/offboarding/lib/Settings/Personal.php` and `apps/offboarding/lib/Settings/PersonalSection.php` (registered in `apps/offboarding/appinfo/info.xml`), the entry `apps/offboarding/src/settings-personal.ts` and `apps/offboarding/src/views/MyOffboarding.vue` showing the caller's plan as leaver (date, successor, manager message as plain text, status) and plans where they are successor; add the entry to `vite.config.ts`
- [X] T040 [US1] Create `apps/offboarding/lib/Listener/LoadUserListScriptListener.php` on `OCA\Settings\Events\BeforeTemplateRenderedEvent`, the entry `apps/offboarding/src/settings-users.ts` registering *Start offboarding* through `OCA.Settings.UserList.registerAction`, and `apps/offboarding/src/components/StartOffboardingDialog.vue` with `apps/offboarding/src/components/SuccessorPicker.vue` (create, edit and cancel the account's plan; notice that the successor gets read access immediately; immediate-cutoff confirmation text of FR-008); add the entry to `vite.config.ts`
- [X] T041 [US1] Regenerate `apps/offboarding/openapi.json`, root `openapi.json` and `apps/offboarding/composer/`; run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding` and `npm run test -- apps/offboarding`

**Checkpoint**: Plans can be created, changed, cancelled and listed with correct authorisation, notifications, activity and audit entries. No cutoff runs yet

---

## Phase 4: User Story 2 - Cutoff hands the account over (Priority: P1)

**Goal**: At cutoff the leaver's account is disabled and revoked, files and outgoing shares move to the successor, an out-of-office reply is set and a report is sent; a failed run stops and can be retried from the failed step

**Independent Test**: Create a plan with an immediate cutoff for a leaver who owns files, a protected public link, a group share and a user share; run `php cron.php` twice; verify quickstart scenarios 4 (items 1–4, 7, 8) and 5

### Tests for User Story 2 ⚠️

- [X] T042 [P] [US2] Add regression tests to `apps/files/tests/Service/OwnershipTransferServiceTest.php` that pin the current behaviour of `transfer()` (target folder name, moved files, outgoing and incoming shares) before the refactor in T049
- [X] T043 [P] [US2] DB test `apps/offboarding/tests/Db/PlanMapperClaimTest.php`: of two concurrent claims exactly one wins; a stale heartbeat is taken over only by an explicit admin retry (R-08)
- [X] T044 [P] [US2] Unit test `apps/offboarding/tests/Cutoff/CutoffRunnerTest.php`: fixed step order; a failed step stops the run, sets `failed` and notifies; retry resumes at the failed step and does not re-run `done` steps; steps without an implementation are recorded `skipped` with `not_available`; an unavailable successor fails the run after step 1 with `successor_unavailable`; a throwing event listener does not fail the run
- [X] T045 [P] [US2] Unit test `apps/offboarding/tests/Cutoff/Step1DisableTest.php`: account disabled, wipe-capable tokens marked for wipe and kept, all other tokens and remember-me tokens removed, repeat run is a no-op (R-10)
- [X] T046 [P] [US2] DB tests `apps/offboarding/tests/Cutoff/Step3FilesTest.php` and `apps/offboarding/tests/Cutoff/Step4SharesTest.php`: unique, sanitised target folder; resume after an interruption moves only pending entries; successor over quota does not fail the step; link token, password hash, expiry, permissions, attributes and label are unchanged after step 4; a share that cannot be continued is recorded with a reason
- [X] T047 [P] [US2] Unit tests `apps/offboarding/tests/Cutoff/Step7OutOfOfficeTest.php` and `apps/offboarding/tests/Report/ReportBuilderTest.php`: placeholders are replaced as plain text; missing absence feature records `skipped`; report figures come from step and work-list rows and list every step with more than one attempt
- [X] T048 [P] [US2] Unit tests `apps/offboarding/tests/BackgroundJob/CutoffSchedulerJobTest.php`, `apps/offboarding/tests/Command/RetryPlanTest.php` and additions to `apps/offboarding/tests/Controller/PlanControllerTest.php`: due plans are claimed and step 1 runs inline; retry and replace-successor are refused for team leads (`403`) and for plans that are not `failed` (`409`); replace-successor is refused once step 3 is `done`

### Implementation for User Story 2

- [X] T049 [US2] Refactor `apps/files/lib/Service/OwnershipTransferService.php` without changing the behaviour of `transfer()`: expose moving a path into an explicit target folder and re-pointing a previously collected list of outgoing shares as separately callable methods (R-18); T042 must stay green
- [X] T050 [US2] Create migration `apps/offboarding/lib/Migration/Version1000Date20261226110000.php` for the work-list table, per data-model.md: `offb_transfer_items.id`, `offb_transfer_items.plan_id`, `offb_transfer_items.step`, `offb_transfer_items.kind`, `offb_transfer_items.ref`, `offb_transfer_items.detail`, `offb_transfer_items.state`, `offb_transfer_items.reason`, with the unique index stated there
- [X] T051 [P] [US2] Create `apps/offboarding/lib/Db/TransferItem.php` and `apps/offboarding/lib/Db/TransferItemMapper.php` (insert-if-absent, iterate pending rows one at a time, mark outcome; constants per data-model.md `offb_transfer_items.kind`, `offb_transfer_items.state`, `offb_transfer_items.reason`)
- [X] T052 [US2] Extend `apps/offboarding/lib/Db/PlanMapper.php` with `findDue()`, the compare-and-set run claim on `offb_plans.run_token`, heartbeat update on `offb_plans.run_heartbeat` and release (R-08)
- [X] T053 [P] [US2] Create `apps/offboarding/lib/Events/CutoffStartedEvent.php` and `apps/offboarding/lib/Events/CutoffCompletedEvent.php` (`contracts/events.md`)
- [X] T054 [US2] Create `apps/offboarding/lib/Cutoff/ICutoffStep.php` and `apps/offboarding/lib/Cutoff/CutoffRunner.php`: runs steps 1–8 in order under a held claim, writes `offb_steps` rows and `offb_plans.current_step`, checks the successor before steps 3–6 (R-11), records unimplemented steps as `skipped`/`not_available`, sets `offb_plans.failure_code` and notifies managers and offboarding admins on failure, writes an audit entry per step, dispatches the events of T053 with listener exceptions caught and logged
- [X] T055 [P] [US2] Create `apps/offboarding/lib/Cutoff/Step1Disable.php` (R-10, FR-033)
- [X] T056 [P] [US2] Create `apps/offboarding/lib/Cutoff/Step3Files.php`: writes the work list of top-level entries and outgoing shares, creates the folder stored in `offb_plans.target_folder`, moves entries one by one through the refactored ownership-transfer service, skips external storages and group folders, records an over-quota successor and the encryption precondition failure `encryption_not_transferable` (R-18)
- [X] T057 [P] [US2] Create `apps/offboarding/lib/Cutoff/Step4Shares.php`: re-points every recorded outgoing share to the successor without touching token, password, expiry, permissions, attributes or label; records `not_continued` with a reason (R-18, FR-036)
- [X] T058 [P] [US2] Create `apps/offboarding/lib/Cutoff/Step7OutOfOffice.php` writing the absence through `OCA\DAV\Service\AbsenceService` with the template from `Settings.ooo_message_template` (R-34)
- [X] T059 [US2] Create `apps/offboarding/lib/Report/ReportBuilder.php` (report content of FR-046 from `offb_steps` and `offb_transfer_items`, counts and sizes only for personal folders) and `apps/offboarding/lib/Cutoff/Step8Report.php` sending the in-app notification and mail to the recipients of FR-045 through `apps/offboarding/lib/Service/NotificationService.php`, plus the "cutoff completed" activity for the successor in `apps/offboarding/lib/Activity/Provider.php`
- [X] T060 [US2] Create `apps/offboarding/lib/BackgroundJob/CutoffSchedulerJob.php` (time-sensitive, 5 minutes, claims each due plan, runs step 1 inline, queues the rest) and `apps/offboarding/lib/BackgroundJob/RunCutoffJob.php`; register the timed job in `apps/offboarding/appinfo/info.xml` (R-09)
- [X] T061 [US2] Add `replaceSuccessor()` and `retry()` to `apps/offboarding/lib/Service/PlanService.php` and the endpoints `PUT /plans/{id}/successor`, `POST /plans/{id}/retry` and `GET /plans/{id}/report` to `apps/offboarding/lib/Controller/PlanController.php` (FR-009, FR-032, FR-045)
- [X] T062 [P] [US2] Create `apps/offboarding/lib/Command/RetryPlan.php` (`offboarding:plans:retry`, foreground run, exit codes of `contracts/occ-commands.md`) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T063 [P] [US2] Create `apps/offboarding/lib/SetupChecks/CronIntervalCheck.php` warning when background jobs are not run by cron or the last run is older than 10 minutes, registered in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T064 [US2] Add `apps/offboarding/src/views/AdminPlans.vue` (plan list with status, failed step, *Retry* and *Replace successor*) to `apps/offboarding/src/settings-admin.ts` and create `apps/offboarding/src/components/HandoverReport.vue`, shown from `AdminPlans.vue`, `apps/offboarding/src/views/MyOffboarding.vue` and `apps/offboarding/src/components/StartOffboardingDialog.vue` for completed plans
- [X] T065 [P] [US2] Playwright spec `tests/playwright/e2e/offboarding/cutoff.spec.ts` covering acceptance scenarios 1–6 of User Story 2
- [X] T066 [US2] Regenerate `apps/offboarding/openapi.json`, root `openapi.json` and `apps/offboarding/composer/`; run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding` and `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php`

**Checkpoint**: Stories 1 and 2 together are a usable offboarding: plan, timely disable, file and share transfer, out-of-office, report, retry

---

## Phase 5: User Story 3 - The successor previews what is coming (Priority: P2)

**Goal**: The successor of an `in_handover` plan sees a read-only, always-current folder with the leaver's files, deleted files, versions and notes, and can share from it internally and read-only

**Independent Test**: Create a plan, sign in as the successor: the preview folder exists on web and WebDAV, shows a change the leaver just made, rejects every write, and disappears on cancel or successor change (quickstart scenario 2)

### Tests for User Story 3 ⚠️

- [X] T067 [P] [US3] DB test `apps/offboarding/tests/Files/HandoverPreviewMountProviderTest.php`: mount only for the current successor of an `in_handover` plan; none for other users, for `scheduled`, `executing`, cancelled plans or a replaced successor; name is sanitised, unique and falls back to the UID; no mount when encryption prevents reading (R-13)
- [X] T068 [P] [US3] DB test `apps/offboarding/tests/Files/PersonalFolderFilterTest.php`: every write operation is refused; a marked folder and everything below it is absent from listing, `getById`, search and direct path access; incoming shares, group folders and external storages of the leaver are not reachable; preview storage does not count against the successor's quota
- [X] T069 [P] [US3] Unit tests `apps/offboarding/tests/Files/PreviewTrashBackendTest.php` and `apps/offboarding/tests/Files/PreviewVersionsBackendTest.php`: restore, remove, rollback and create-version are refused; a deleted item is listed only when its original folder exists outside personal folders and it is not in `offb_personal_trash`; unclassifiable items are hidden (R-14)
- [X] T070 [P] [US3] Unit tests `apps/offboarding/tests/Listener/PreviewShareListenerTest.php` and `apps/offboarding/tests/Service/PreviewShareServiceTest.php`: link, mail and federated shares from the preview are refused; permissions are reduced to read without share permission; a recipient cannot re-share; preview shares are deleted on cancel and on successor change (R-15)
- [X] T071 [P] [US3] Unit test `apps/offboarding/tests/Controller/NotesControllerTest.php`: the successor reads a note only while the folder is visible in the preview; after cutoff any user with read access to the transferred folder may; notes of personal folders give `404` to everyone but the leaver; unrelated users get `404`
- [X] T072 [P] [US3] Playwright spec `tests/playwright/e2e/offboarding/preview.spec.ts` covering acceptance scenarios 1, 2, 4 (cancel and successor change), 5 and 6 of User Story 3, including WebDAV `PUT`, `MOVE` and `DELETE`

### Implementation for User Story 3

- [X] T073 [US3] Create migration `apps/offboarding/lib/Migration/Version1000Date20261226120000.php` for the preview-related tables, per data-model.md: `offb_personal.id`, `offb_personal.plan_id`, `offb_personal.file_id`, `offb_personal.marked_at`; `offb_personal_trash.id`, `offb_personal_trash.plan_id`, `offb_personal_trash.trash_name`, `offb_personal_trash.trash_time`; `offb_notes.id`, `offb_notes.plan_id`, `offb_notes.file_id`, `offb_notes.text`, `offb_notes.updated_at`; `offb_preview_shares.id`, `offb_preview_shares.plan_id`, `offb_preview_shares.share_id`, `offb_preview_shares.file_id`
- [X] T074 [P] [US3] Create `apps/offboarding/lib/Db/PersonalFolder.php`, `PersonalFolderMapper.php`, `PersonalTrashItem.php` and `PersonalTrashItemMapper.php` (read methods the filter and trash backend need)
- [X] T075 [P] [US3] Create `apps/offboarding/lib/Db/Note.php`, `NoteMapper.php`, `PreviewShare.php` and `PreviewShareMapper.php`
- [X] T076 [US3] Set `offb_plans.preview_name` when a plan enters `in_handover` in `apps/offboarding/lib/Service/PlanService.php` (sanitised display name, unique in the successor's root, UID fallback, recomputed when the successor changes) and refresh the successor's mounts on create, cancel and successor change so the preview appears and disappears at once (FR-022, SC-005)
- [X] T077 [US3] Create `apps/offboarding/lib/Files/PersonalFolderFilter.php` (storage wrapper) and `apps/offboarding/lib/Files/PersonalFolderFilterCache.php` (cache wrapper) that make marked folders, everything below them and end-to-end encrypted folders non-existent (R-13)
- [X] T078 [US3] Create `apps/offboarding/lib/Files/HandoverPreviewMount.php` and `apps/offboarding/lib/Files/HandoverPreviewMountProvider.php` (leaver's home storage jailed to `files/`, wrapped by the filter and a read + share permissions mask; encryption precondition; first listing of the root by the successor sets `offb_plans.preview_opened_at`), registered in `apps/offboarding/lib/AppInfo/Application.php`; surface an unavailable preview as a plan warning in `apps/offboarding/lib/Service/PlanPresenter.php`
- [X] T079 [P] [US3] Create `apps/offboarding/lib/Files/PreviewTrashBackend.php` and `apps/offboarding/lib/Files/PreviewVersionsBackend.php` and register both for the preview storage class in `apps/offboarding/appinfo/info.xml` (R-14)
- [X] T080 [US3] Create `apps/offboarding/lib/Service/PreviewShareService.php` and the listeners `apps/offboarding/lib/Listener/BeforeShareCreatedListener.php`, `ShareCreatedListener.php` and `ShareDeletedListener.php` (rules of R-15 for the successor and for recipients; keep `offb_preview_shares` in sync), registered in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T081 [US3] Call `PreviewShareService` from cancel and successor change in `apps/offboarding/lib/Service/PlanService.php` so the former successor's preview shares end immediately (FR-010, FR-019), and add a case to `apps/offboarding/tests/Cutoff/Step4SharesTest.php` proving preview shares carry over to the transferred items at cutoff
- [X] T082 [US3] Create `apps/offboarding/lib/Service/NoteService.php` (read path with the visibility rules of R-17) and `apps/offboarding/lib/Controller/NotesController.php` (`GET /notes/{fileId}`)
- [X] T083 [US3] Create `apps/offboarding/lib/Listener/LoadFilesScriptsListener.php` (on `LoadAdditionalScriptsEvent` and `LoadSidebar`), the entry `apps/offboarding/src/files-init.ts` and `apps/offboarding/src/components/HandoverNotesTab.vue` registered as a Files sidebar tab that renders the note with text interpolation only; add the entry to `vite.config.ts`; Vitest spec `apps/offboarding/src/components/HandoverNotesTab.spec.ts` proving `<b>x</b>` is shown literally
- [X] T084 [US3] Regenerate `apps/offboarding/openapi.json`, root `openapi.json` and `apps/offboarding/composer/`; run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding`

**Checkpoint**: The successor has a read-only, filtered preview on every client; nobody else can reach it

---

## Phase 6: User Story 4 - The leaver keeps personal things personal (Priority: P2)

**Goal**: The leaver marks folders as Personal, downloads them as one ZIP and writes notes; others see only count and size; personal folders are permanently deleted at cutoff

**Independent Test**: As the leaver, mark a top-level and a nested folder, download the ZIP; managers and successor see only "2 personal folders, <size>"; the preview hides them; after cutoff they exist nowhere (quickstart scenario 3 and the privacy sweep)

### Tests for User Story 4 ⚠️

- [X] T085 [P] [US4] DB test `apps/offboarding/tests/Service/PersonalFolderServiceTest.php`: refusal reasons `shared`, `not_owned`, `root`, `not_a_folder` (a share on, above or below the folder, public links and mail shares included); marks follow rename and move; nested marks are counted once in the size; existing trash entries below the folder are recorded on marking; preview shares on or below the folder are deleted on marking
- [X] T086 [P] [US4] Unit test `apps/offboarding/tests/Controller/LeaverControllerTest.php`: every endpoint answers `404` for anyone but the plan's leaver (managers, successor and instance admins included) and `409` once the plan is no longer `in_handover`; the ZIP download cannot be triggered by anyone else; a note longer than data-model.md `offb_notes.text` allows is rejected
- [X] T087 [P] [US4] DB test `apps/offboarding/tests/Cutoff/Step2PersonalFoldersTest.php`: folders, their versions and recorded trash entries are gone and nothing lands in *Deleted files*; a received share moved into a personal folder is detached for the leaver and the owner's data is untouched; step figures hold count and bytes only; a repeat run is harmless
- [X] T088 [P] [US4] Unit tests `apps/offboarding/tests/BackgroundJob/ReminderJobTest.php` and additions to `apps/offboarding/tests/Service/PlanServiceTest.php`: reminder exactly once 3 days before cutoff; immediately when a plan is created or moved with less than 3 days left; never for an immediate cutoff; moving the date closer notifies the leaver and keeps marks; cancelling deletes marks
- [X] T089 [P] [US4] Privacy test `apps/offboarding/tests/Privacy/PersonalFolderLeakTest.php`: with marks present, the manager and successor projections, notifications, mails, audit messages, the report and step figures contain no personal-folder name, path or file ID (FR-027, SC-006)
- [X] T090 [P] [US4] Additions to `apps/offboarding/tests/Listener/PreviewShareListenerTest.php` and new `apps/offboarding/tests/Listener/NodeDeletedListenerTest.php`: the leaver cannot share an item inside a personal folder; a deletion inside a marked folder is recorded in `offb_personal_trash`
- [X] T091 [P] [US4] Playwright spec `tests/playwright/e2e/offboarding/personal-folders.spec.ts` covering acceptance scenarios 1–7 of User Story 4 and scenario 3 of User Story 3

### Implementation for User Story 4

- [X] T092 [US4] Create `apps/offboarding/lib/Service/PersonalFolderService.php`: mark, unmark, list (leaver only), count and total size, ZIP stream through `OCP\AppFramework\Http\ZipResponse`, following the rules stated for `offb_personal` in data-model.md and R-16; writes `offb_personal.file_id` and `offb_personal.marked_at`, records existing trash entries in `offb_personal_trash.trash_name` and `offb_personal_trash.trash_time`, deletes affected preview shares through `PreviewShareService`
- [X] T093 [US4] Add the write path to `apps/offboarding/lib/Service/NoteService.php` (leaver only, folder owned by the leaver, plan `in_handover`, plain text within data-model.md `offb_notes.text`)
- [X] T094 [US4] Create `apps/offboarding/lib/Controller/LeaverController.php` with the six *Leaver* endpoints of `contracts/ocs-api.md`, each asserting leaver identity and plan state before anything else
- [X] T095 [P] [US4] Create `apps/offboarding/lib/Listener/NodeDeletedListener.php` on `BeforeNodeDeletedEvent` recording deletions inside marked folders (R-14), registered in `apps/offboarding/lib/AppInfo/Application.php`
- [X] T096 [US4] Extend `apps/offboarding/lib/Listener/BeforeShareCreatedListener.php` to refuse shares by the leaver on items inside a personal folder (FR-025)
- [X] T097 [US4] Create `apps/offboarding/lib/Cutoff/Step2PersonalFolders.php` (detach foreign mounts for the leaver, delete with the trash paused, purge recorded trash entries, delete notes of personal folders and the mark rows; R-16) and register it in `apps/offboarding/lib/Cutoff/CutoffRunner.php` in place of the `not_available` skip
- [X] T098 [US4] Create `apps/offboarding/lib/BackgroundJob/ReminderJob.php` (registered in `apps/offboarding/appinfo/info.xml`) using `offb_plans.reminder_sent_at`, and in `apps/offboarding/lib/Service/PlanService.php` send the reminder at once when less than 3 days remain, notify the leaver when the date moves closer, and delete marks on cancel (FR-029)
- [X] T099 [US4] Supply the real personal-folder count and size to `apps/offboarding/lib/Service/PlanPresenter.php` and `apps/offboarding/lib/Report/ReportBuilder.php` from `PersonalFolderService` and the step 2 figures
- [X] T100 [US4] Extend `apps/offboarding/src/views/MyOffboarding.vue` with the handover summary, `apps/offboarding/src/components/PersonalFolderList.vue` (list, unmark, *Download personal folders*) and its Vitest spec `apps/offboarding/src/components/PersonalFolderList.spec.ts`
- [X] T101 [US4] Extend `apps/offboarding/src/files-init.ts` with the *Mark as personal* / *Unmark* file action and the personal marker (shown only to a leaver with an `in_handover` plan, with the refusal messages of the API), and make `apps/offboarding/src/components/HandoverNotesTab.vue` editable for the leaver
- [X] T102 [US4] Regenerate `apps/offboarding/openapi.json`, root `openapi.json` and `apps/offboarding/composer/`; run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding`

**Checkpoint**: Personal folders are invisible to everyone but the leaver and leave no trace after cutoff

---

## Phase 7: User Story 5 - Team roles and incoming shares follow the work (Priority: P2)

**Goal**: At cutoff the successor receives the leaver's group memberships and group-admin assignments within the rights of whoever named the successor; incoming shares from group colleagues move, all other sharers are asked

**Independent Test**: Offboard a leaver in three groups (one administered by the plan's team lead, one not, and `admin`) with one group-admin assignment, once authored by a team lead and once by an instance admin; compare what the successor gained and what the report lists as "needs an admin" (quickstart scenario 4, items 5–6)

### Tests for User Story 5 ⚠️

- [X] T103 [P] [US5] Unit test `apps/offboarding/tests/Service/RoleHandoverPolicyTest.php`: every row of the cap table in R-20, evaluated from the namer's rights at cutoff; `admin` is never granted; groups carrying delegated admin sections are withheld unless an instance admin named the successor; a namer who is deleted, disabled or has lost their rights grants nothing; an HR-set successor uses the connector cap
- [X] T104 [P] [US5] Unit test `apps/offboarding/tests/Cutoff/Step6RolesTest.php`: the leaver keeps all memberships and assignments; items the successor already has are skipped; read-only group backends are recorded `backend_read_only`; every withheld item has a reason and admins and offboarding admins are notified; a retry does not add twice
- [X] T105 [P] [US5] DB test `apps/offboarding/tests/Cutoff/Step5IncomingSharesTest.php`: the cases of R-19 (successor is the sharer or already has access; initiator and owner both group colleagues; only one of them; `admin` as the only common group; federated; sharing policy refuses the new share and falls back to a request); permissions are never widened; the new share is created through the share manager as the original sharer
- [X] T106 [P] [US5] Unit test `apps/offboarding/tests/Controller/ReshareControllerTest.php`: only the sharer named in the request can accept or dismiss; accept requires a pending request, a completed plan and an enabled successor; the created share has at most the stored permissions; a dismissed or ignored request gives the successor no access
- [X] T107 [P] [US5] Playwright spec `tests/playwright/e2e/offboarding/roles-and-shares.spec.ts` covering acceptance scenarios 1–5 of User Story 5

### Implementation for User Story 5

- [X] T108 [US5] Create migration `apps/offboarding/lib/Migration/Version1000Date20261226130000.php` for re-share requests, per data-model.md: `offb_reshare_req.id`, `offb_reshare_req.plan_id`, `offb_reshare_req.sharer_uid`, `offb_reshare_req.file_id`, `offb_reshare_req.permissions`, `offb_reshare_req.state`, `offb_reshare_req.created_at`, `offb_reshare_req.resolved_at`
- [X] T109 [P] [US5] Create `apps/offboarding/lib/Db/ReshareRequest.php` and `apps/offboarding/lib/Db/ReshareRequestMapper.php` (state constants per data-model.md `offb_reshare_req.state`)
- [X] T110 [P] [US5] Create `apps/offboarding/lib/Service/RoleHandoverPolicy.php` computing, from `offb_plans.successor_set_by` and `offb_plans.successor_set_source`, which memberships and group-admin assignments may be granted and the reason for each withheld one (R-20)
- [X] T111 [US5] Create `apps/offboarding/lib/Cutoff/Step6Roles.php` (work list of `group_member` and `group_admin` items, grants through `IGroup::addUser` and `ISubAdmin::createSubAdmin`, audit entry per granted and withheld item) and register it in `apps/offboarding/lib/Cutoff/CutoffRunner.php`
- [X] T112 [US5] Create `apps/offboarding/lib/Cutoff/Step5IncomingShares.php` implementing R-19 (work list of `share_in` items, share created as the original initiator through `IShareManager::createShare`, leaver's share removed, re-share request stored with `offb_reshare_req.permissions` taken from the leaver's share) and register it in `apps/offboarding/lib/Cutoff/CutoffRunner.php`
- [X] T113 [US5] Create `apps/offboarding/lib/Controller/ReshareController.php` (`POST /reshare/{id}/accept`, `DELETE /reshare/{id}`) with the checks of R-19 before the share is created
- [X] T114 [US5] Extend `apps/offboarding/lib/Notification/Notifier.php` and `apps/offboarding/lib/Service/NotificationService.php` with: *Re-share with successor* (one-click action calling the accept endpoint, dismiss action), "your share moved to the successor" with a *Withdraw* action, and "roles need an admin" for instance admins and offboarding admins (FR-037, FR-043)
- [X] T115 [US5] Extend `apps/offboarding/lib/Report/ReportBuilder.php` and `apps/offboarding/src/components/HandoverReport.vue` with incoming shares moved, re-share requests sent, roles handed over and roles left for an admin with their reasons (FR-046)
- [X] T116 [US5] Regenerate `apps/offboarding/openapi.json`, root `openapi.json` and `apps/offboarding/composer/`; run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding`

**Checkpoint**: All eight cutoff steps are implemented; no plan can grant more than its author could

---

## Phase 8: User Story 6 - The HR system drives the plan (Priority: P3)

**Goal**: An offboarding admin sets up a connector; signed events create, move and cancel plans; the HR system learns of status changes by callback and polling; unsigned requests never change anything

**Independent Test**: Run the table of quickstart scenario 6 from top to bottom

### Tests for User Story 6 ⚠️

- [X] T117 [P] [US6] Unit test `apps/offboarding/tests/Hr/SignatureVerifierTest.php`: valid signature accepted; changed body, method, target, query string or timestamp rejected; older than 300 s or more than 30 s ahead rejected; comparison is constant-time and an unknown token runs the same computation against the dummy secret (R-27)
- [X] T118 [P] [US6] Unit test `apps/offboarding/tests/Controller/HrControllerTest.php`: every row of the authentication table in `contracts/hr-connector-api.md`; `401` responses for unknown, deleted, paused, expired-setup and bad-signature requests are byte-identical; an unsigned Setup sample is stored as `sample`, gets the `202` shape and is never queued; first signed event moves the connector to Live; a Live connector never accepts unsigned requests; duplicate `event_id` returns `200` duplicate; `413`, `415` and `400` only after authentication would have passed; polling always needs a signature and another connector's reference gives `404`
- [X] T119 [P] [US6] Unit tests `apps/offboarding/tests/Hr/FieldMapperTest.php` and `apps/offboarding/tests/Hr/AccountMatcherTest.php`: dotted paths and date format; missing field and unknown type are `invalid`; zero or several accounts for an address are `unmatched`; the successor must be enabled; matching by UID when configured
- [X] T120 [P] [US6] Unit test `apps/offboarding/tests/Hr/EventProcessorTest.php`: outcomes `processed`, `unmatched`, `conflict` (manual plan or another connector's plan stays unchanged, offboarding admins notified), `rejected_admin_leaver` (instance admins notified), `invalid`; `leaver.created` for the connector's own open plan is an update; plans are created with source `hr`, the connector's label and no person as `successor_set_by`; test events never create or change a plan
- [X] T121 [P] [US6] Unit tests `apps/offboarding/tests/Hr/CallbackDestinationPolicyTest.php` and `apps/offboarding/tests/BackgroundJob/SendCallbackJobTest.php`: an event's callback address is used only when its origin is approved and it has no user-info, otherwise the default address with the substitution recorded; local addresses only for origins flagged internal; redirects are not followed and count as failure; stored response is cut to the length of data-model.md `offb_hr_callbacks.last_response`; retry schedule 1, 5, 15, 60 minutes then hourly up to 24 hours; payload has only the fields of the contract and a message from the fixed vocabulary; callback is signed
- [X] T122 [P] [US6] Unit tests `apps/offboarding/tests/Service/ConnectorServiceTest.php` and `apps/offboarding/tests/Controller/ConnectorControllerTest.php`: the secret is returned only by create and rotate, is stored encrypted and is absent from serialisation, lists and log context; rotation invalidates the old secret and keeps the state; pause, resume and delete; a deleted connector's plans remain; every endpoint is refused without the delegated setting; applying a Setup sample creates the plan under the caller's identity and rights (including the instance-admin-leaver rule) and marks the event `applied`
- [X] T123 [P] [US6] DB test `apps/offboarding/tests/BackgroundJob/CleanupJobTest.php`: only the newest 500 events per connector and their callbacks are kept, samples included; rejected-request counters become one aggregate audit entry per connector
- [X] T124 [P] [US6] Playwright spec `tests/playwright/e2e/offboarding/hr-connector.spec.ts`: create a connector, secret shown once, unsigned sample recorded with no plan, *Apply* creates the plan labelled *From HR (…)*, delivery log shows the entries

### Implementation for User Story 6

- [X] T125 [US6] Create migration `apps/offboarding/lib/Migration/Version1000Date20261226140000.php` for the HR tables, per data-model.md: `offb_hr_connectors.id`, `offb_hr_connectors.token`, `offb_hr_connectors.name`, `offb_hr_connectors.product`, `offb_hr_connectors.field_mapping`, `offb_hr_connectors.match_by`, `offb_hr_connectors.secret`, `offb_hr_connectors.state`, `offb_hr_connectors.paused_at`, `offb_hr_connectors.setup_until`, `offb_hr_connectors.default_callback_url`, `offb_hr_connectors.callback_destinations`, `offb_hr_connectors.rejected_count`, `offb_hr_connectors.created_by`, `offb_hr_connectors.created_at`, `offb_hr_connectors.updated_at`, `offb_hr_connectors.went_live_at`; `offb_hr_events.id`, `offb_hr_events.connector_id`, `offb_hr_events.reference`, `offb_hr_events.event_id`, `offb_hr_events.type`, `offb_hr_events.authenticated`, `offb_hr_events.payload`, `offb_hr_events.mapping_result`, `offb_hr_events.outcome`, `offb_hr_events.plan_id`, `offb_hr_events.callback_url`, `offb_hr_events.callback_substituted`, `offb_hr_events.applied_by`, `offb_hr_events.received_at`, `offb_hr_events.processed_at`; `offb_hr_callbacks.id`, `offb_hr_callbacks.event_ref_id`, `offb_hr_callbacks.status`, `offb_hr_callbacks.step`, `offb_hr_callbacks.message`, `offb_hr_callbacks.attempts`, `offb_hr_callbacks.first_attempt_at`, `offb_hr_callbacks.last_attempt_at`, `offb_hr_callbacks.next_attempt_at`, `offb_hr_callbacks.last_status_code`, `offb_hr_callbacks.last_response`, `offb_hr_callbacks.state`
- [X] T126 [P] [US6] Create `apps/offboarding/lib/Db/Connector.php` and `apps/offboarding/lib/Db/ConnectorMapper.php` (lookup by `offb_hr_connectors.token`; `offb_hr_connectors.secret` excluded from JSON serialisation; atomic increment of `offb_hr_connectors.rejected_count`)
- [X] T127 [P] [US6] Create `apps/offboarding/lib/Db/HrEvent.php`, `HrEventMapper.php`, `HrCallback.php` and `HrCallbackMapper.php` (outcome and state constants per data-model.md `offb_hr_events.outcome`, `offb_hr_events.type`, `offb_hr_callbacks.state`; idempotent insert on connector and `offb_hr_events.event_id`)
- [X] T128 [US6] Create `apps/offboarding/lib/Service/ConnectorService.php`: create (random `offb_hr_connectors.token`, secret per R-28, state `setup`, `offb_hr_connectors.setup_until` 7 days ahead and renewed on admin actions), update with validation of `offb_hr_connectors.field_mapping`, `offb_hr_connectors.match_by`, `offb_hr_connectors.callback_destinations` and `offb_hr_connectors.default_callback_url`, pause, resume, rotate, delete (events and callbacks removed, plans kept), each with an audit entry (FR-047, FR-048, FR-069)
- [X] T129 [US6] Create `apps/offboarding/lib/Controller/ConnectorController.php` with the *Administration* connector endpoints of `contracts/ocs-api.md` (`#[AuthorizedAdminSetting]`; `#[PasswordConfirmationRequired]` on create, delete and rotate), including the delivery log and the warning flag when users may change their own e-mail address (FR-056)
- [X] T130 [P] [US6] Create `apps/offboarding/lib/Hr/SignatureVerifier.php` (string-to-sign and window of `contracts/hr-connector-api.md`, `hash_equals`, dummy-secret path; also signs outgoing callbacks)
- [X] T131 [P] [US6] Create `apps/offboarding/lib/Hr/FieldMapper.php` with the preset `apps/offboarding/lib/Hr/presets/generic.json`, and `apps/offboarding/lib/Hr/AccountMatcher.php` (R-30)
- [X] T132 [P] [US6] Create `apps/offboarding/lib/Hr/CallbackDestinationPolicy.php` (origin comparison, no user-info, internal flag; R-31)
- [X] T133 [US6] Create `apps/offboarding/lib/Controller/HrController.php` and `apps/offboarding/appinfo/routes.php` with the two public routes of R-26 (`#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection]`, `#[AnonRateLimit]`): body limit before parsing per data-model.md `offb_hr_events.payload`, signature check, state rules of R-29, constant `401`, rejected-request counting without storing content, event stored as `received` or `sample`, queueing of `ProcessHrEventJob` for authenticated events only, and the polling response of the contract
- [X] T134 [US6] Add an HR actor to `apps/offboarding/lib/Service/PlanAuthorization.php` and `apps/offboarding/lib/Service/PlanService.php`: rights of an offboarding admin, source `hr` with `offb_plans.connector_id` and `offb_plans.source_label`, `offb_plans.successor_set_source` = `hr`, and the rule that a connector changes only plans it created (FR-057, FR-058); extend `apps/offboarding/tests/Service/PlanAuthorizationTest.php` accordingly
- [X] T135 [US6] Create `apps/offboarding/lib/Hr/EventProcessor.php` and `apps/offboarding/lib/BackgroundJob/ProcessHrEventJob.php` (mapping, matching, calls into `PlanService` as the HR actor, outcomes of R-30, notifications for `conflict` and `rejected_admin_leaver`), plus applying a Setup sample as the calling admin and the test-event path (FR-053, FR-065)
- [X] T136 [US6] Create `apps/offboarding/lib/Listener/PlanStatusCallbackListener.php` that, on every status or step change of a connector-created plan, stores a row in `offb_hr_callbacks` with a message from the fixed vocabulary and queues delivery, and `apps/offboarding/lib/BackgroundJob/SendCallbackJob.php` (destination from `CallbackDestinationPolicy`, redirects off, 10 s timeout, signed, response stored per `offb_hr_callbacks.last_status_code` and `offb_hr_callbacks.last_response`, retries per FR-062); have `apps/offboarding/lib/Cutoff/CutoffRunner.php` and `apps/offboarding/lib/Service/PlanService.php` report status changes to it; callbacks stop when the connector is deleted
- [X] T137 [US6] Create `apps/offboarding/lib/BackgroundJob/CleanupJob.php` (daily retention of the delivery log, hourly aggregate audit entry of rejected requests; R-22), registered in `apps/offboarding/appinfo/info.xml`
- [X] T138 [US6] Add to `apps/offboarding/src/settings-admin.ts` the views `apps/offboarding/src/views/AdminConnectors.vue` with `apps/offboarding/src/components/ConnectorForm.vue` (name, product, field mapping, match mode, default callback address, approved destinations with the internal flag, e-mail-change warning), `apps/offboarding/src/components/ConnectorSecretDialog.vue` (shown once), `apps/offboarding/src/components/DeliveryLog.vue` (content, outcome, last callback result, *Apply* for samples, *Send test event*), and the *From HR (…)* label in `apps/offboarding/src/views/AdminPlans.vue` and `apps/offboarding/src/views/MyOffboarding.vue`; Vitest spec `apps/offboarding/src/components/ConnectorSecretDialog.spec.ts`
- [X] T139 [US6] Regenerate `apps/offboarding/openapi.json`, root `openapi.json` and `apps/offboarding/composer/`; run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding`

**Checkpoint**: An HR system can drive plans end to end; no unsigned request changes state and no callback leaves the approved destinations

---

## Phase 9: User Story 7 - Admins configure, monitor and repair (Priority: P3)

**Goal**: The delegated *Offboarding* section covers settings, connectors, delivery log and retry; command-line tools and the audit log are complete

**Independent Test**: Delegate the section to a group, sign in as a member, change the default cutoff time, create, pause and delete a connector, rotate its secret, retry a failed plan; each action is in the audit log and a user without the delegation can do none of it (quickstart scenario 7)

### Tests for User Story 7 ⚠️

- [X] T140 [P] [US7] Access test `apps/offboarding/tests/Controller/AdminAccessTest.php`: every endpoint under *Administration* in `contracts/ocs-api.md`, plus retry and replace-successor, is refused for a user without the delegation and allowed for a member of a delegated group; an offboarding admin cannot see or manage a plan whose leaver is an instance admin
- [X] T141 [P] [US7] Audit test `apps/offboarding/tests/Service/AuditCoverageTest.php`: each item of FR-069 produces a `CriticalActionPerformedEvent` naming the actor (or connector, or `occ`) and the plan or connector
- [X] T142 [P] [US7] Unit tests `apps/offboarding/tests/Command/ListConnectorsTest.php`, `apps/offboarding/tests/Command/StatsTest.php` and `apps/offboarding/tests/Service/StatisticsServiceTest.php`: columns of `contracts/occ-commands.md`, never the secret; the five figures of FR-071 from plan and step rows with no identity in the output
- [X] T143 [P] [US7] Playwright spec `tests/playwright/e2e/offboarding/admin.spec.ts` covering acceptance scenarios 1–5 of User Story 7

### Implementation for User Story 7

- [X] T144 [P] [US7] Create `apps/offboarding/lib/Command/ListConnectors.php` (`offboarding:connectors:list`) and register it in `apps/offboarding/appinfo/info.xml`
- [X] T145 [P] [US7] Create `apps/offboarding/lib/Service/StatisticsService.php` (aggregates only; "opened the preview" from `offb_plans.preview_opened_at`) and `apps/offboarding/lib/Command/Stats.php` (`offboarding:stats`), registered in `apps/offboarding/appinfo/info.xml` (R-25)
- [X] T146 [US7] Close the gaps T141 finds: add missing audit entries in `apps/offboarding/lib/Service/PlanService.php`, `apps/offboarding/lib/Service/ConnectorService.php`, `apps/offboarding/lib/Cutoff/CutoffRunner.php` and the commands in `apps/offboarding/lib/Command/` (actor `occ`)
- [X] T147 [US7] PDF report (R-24): inspect the `3rdparty` submodule for a bundled PDF library. If one exists, create `apps/offboarding/lib/Report/PdfRenderer.php`, add `GET /plans/{id}/report/pdf` to `apps/offboarding/lib/Controller/PlanController.php` with the same view check as the JSON report, a download button in `apps/offboarding/src/components/HandoverReport.vue` and a test `apps/offboarding/tests/Report/PdfRendererTest.php`. If none exists, add no dependency and no endpoint, and report to the contributor that a library must first be verified and proposed in `nextcloud/3rdparty`
- [X] T148 [US7] Complete `apps/offboarding/src/views/AdminSettings.vue` as the single *Offboarding* section combining general settings, plans and connectors, with connector state (Setup / Live / Paused) and event address in `apps/offboarding/src/views/AdminConnectors.vue`
- [X] T149 [US7] Regenerate `apps/offboarding/openapi.json`, root `openapi.json` and `apps/offboarding/composer/`; run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding`

**Checkpoint**: All user stories are functional and can be operated and audited by delegated admins

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span several stories

- [X] T150 [P] Create `apps/offboarding/lib/Listener/CleanupListener.php` for `GroupDeletedEvent` and `UserDeletedEvent` removing rows that reference the deleted group or account (`contracts/events.md`), registered in `apps/offboarding/lib/AppInfo/Application.php`, with test `apps/offboarding/tests/Listener/CleanupListenerTest.php`
- [X] T151 [P] Extend `apps/offboarding/tests/Privacy/PersonalFolderLeakTest.php` to callback payloads, delivery-log entries, `occ` output and statistics (SC-006)
- [X] T152 [P] Add name-collision and unsafe-display-name cases (two leavers with the same display name, existing folder with the preview or transfer name, path separators and control characters in the name) to `apps/offboarding/tests/Files/HandoverPreviewMountProviderTest.php` and `apps/offboarding/tests/Cutoff/Step3FilesTest.php`
- [X] T153 Run `composer run cs:check`, `composer run psalm`, `npm run lint`, `npm run stylelint`, `bash build/openapi-checker.sh`, `bash build/autoloaderchecker.sh` and fix findings in `apps/offboarding/`
- [X] T154 Run `NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding`, `npm run test -- apps/offboarding` and `npm run playwright -- tests/playwright/e2e/offboarding`
- [X] T155 Remove dead code, unused strings and comments that describe the change history from `apps/offboarding/` and confirm every new file has its SPDX header
- [X] T156 Validate all seven manual scenarios and the privacy sweep of `specs/001-offboarding-handover/quickstart.md` on a live instance and hand the same steps to the contributor to repeat

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **User stories (Phases 3–9)**: see below; this feature's stories build on the plan and on the cutoff engine, so they are less independent than the template assumes
- **Polish (Phase 10)**: after all stories that are to be delivered

### User Story Dependencies

```text
Foundational ─► US1 (plans) ─┬─► US2 (cutoff) ─┬─► US5 (steps 5, 6)
                             │                 ├─► US4 step 2 (T097)
                             ├─► US3 (preview) ─► US4 (personal folders)
                             └─► US6 (HR connector; callbacks on cutoff status need US2)
US2 + US6 ─► US7 (admin completeness)
```

- **US1 (P1)**: needs only the foundation
- **US2 (P1)**: needs US1 (a plan to execute)
- **US3 (P2)**: needs US1; independent of US2 except T081's added test case, which needs T057
- **US4 (P2)**: needs US3 (filter, preview shares, tables from T073) and, for step 2, US2
- **US5 (P2)**: needs US2
- **US6 (P3)**: needs US1; status callbacks during cutoff need US2
- **US7 (P3)**: needs US2 and US6 for the screens and audit items it completes

### Within Each User Story

- Tests first; they must fail before implementation
- Migration → entities and mappers → services → controllers, jobs and commands → front end
- Regenerate OpenAPI and autoloader, then run the suite, as the last task of the story

### Parallel Opportunities

- Phase 2: T007–T010, T014, T015 after T006; T018–T021 together
- All test tasks of a story marked [P] can be written together
- US2: T055–T058 (one class per step) once T054 exists; T062, T063 beside them
- US3: T074, T075 after T073; T079 beside T077/T078
- US6: T126, T127 after T125; T130–T132 together
- After US2, the phases US3→US4, US5 and US6 can be worked on by different people; they meet only in `Application.php`, `info.xml`, `CutoffRunner.php`, `PlanService.php`, `Notifier.php` and `ReportBuilder.php`, where changes are additive

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 (all different files):
Task: "T022 PlanServiceTest in apps/offboarding/tests/Service/PlanServiceTest.php"
Task: "T023 SuccessorPolicyTest in apps/offboarding/tests/Service/SuccessorPolicyTest.php"
Task: "T024 PlanControllerTest in apps/offboarding/tests/Controller/PlanControllerTest.php"
Task: "T028 StartOffboardingDialog.spec.ts in apps/offboarding/src/components/"

# Independent building blocks:
Task: "T030 Plan events in apps/offboarding/lib/Events/"
Task: "T031 SuccessorPolicy in apps/offboarding/lib/Service/SuccessorPolicy.php"
```

## Parallel Example: User Story 2

```bash
# One class per cutoff step, after T054:
Task: "T055 Step1Disable in apps/offboarding/lib/Cutoff/Step1Disable.php"
Task: "T056 Step3Files in apps/offboarding/lib/Cutoff/Step3Files.php"
Task: "T057 Step4Shares in apps/offboarding/lib/Cutoff/Step4Shares.php"
Task: "T058 Step7OutOfOffice in apps/offboarding/lib/Cutoff/Step7OutOfOffice.php"
```

## Parallel Example: User Story 6

```bash
Task: "T130 SignatureVerifier in apps/offboarding/lib/Hr/SignatureVerifier.php"
Task: "T131 FieldMapper and AccountMatcher in apps/offboarding/lib/Hr/"
Task: "T132 CallbackDestinationPolicy in apps/offboarding/lib/Hr/CallbackDestinationPolicy.php"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1) → validate quickstart scenario 1 → this is PR 1
3. Phase 4 (US2) → validate quickstart scenarios 4 (items 1–4, 7, 8) and 5 → PR 2

US1 alone makes a departure visible, dated and owned, and is the smallest shippable increment. The feature delivers its main outcome (nothing lost, account disabled on time) once US2 is in, so US1 + US2 is the recommended first release scope.

### Incremental Delivery

Each later phase is one pull request, in this order: US3 → US4 → US5 → US6 → US7 → Polish. Steps not yet implemented are recorded as `skipped` / `not_available`, so the cutoff works from PR 2 on. US5 and US6 may be reordered or developed beside US3/US4.

### Pull request size

The whole feature is estimated at well over 10 000 changed lines (plan.md). Do not combine phases into one pull request; if a single phase approaches several thousand lines (US2 and US6 are the candidates), split it along its sub-headings (for US6: connector management, inbound events, callbacks) before opening it.

---

## Open items for the contributor

These are not agent tasks. The agent does not open tickets or pull requests on its own.

| Item | Needed before | Tasks affected |
|---|---|---|
| Discussion ticket in `nextcloud/server` for the feature and PR split; confirm the spec's "Decisions that tighten the PRD" (R-02) | submitting PR 1 | all |
| Agreement of the Files maintainers to the refactor (R-18) | PR 2 | T042, T049 |
| Far-future end date for the out-of-office record (R-34) | PR 2 | T058 |
| PDF library in `nextcloud/3rdparty` (R-24) | PR 7 | T147 |
| Vendor field-mapping presets from the PRD (R-30) | PR 6 | T131 |
| Telemetry category in the `survey_client` repository (R-25) | after PR 7 | T145 |
| Maintainer handles for `.github/CODEOWNERS` | PR 1 | T003 |

## Decisions made while generating these tasks

Nobody was available to answer questions; these choices were made from the design documents.

- **Tests are included**, because plan.md and research R-33 require them, although the task template treats them as optional.
- **The delegated admin section and the general settings form are foundational** (T011, T016, T017), not part of US7: offboarding-admin rights (R-04) depend on the settings class existing, and US1 scenario 7 needs the *Team leads can start offboarding* switch. US7 keeps the command-line tools, statistics, PDF, audit completeness and delegation tests.
- **Tables are created in the earliest story that reads them**: `offb_personal`, `offb_personal_trash`, `offb_notes` and `offb_preview_shares` in US3 (the preview filter and notes read path need them), although the leaver's write paths arrive in US4.
- **Connector and delivery-log screens are in US6**, since acceptance scenario 6.2 (*Apply* from the delivery log) cannot be tested without them.
- **Classes not named in plan.md** were added where the design needed one place for a rule: `ConfigService`, `AuditService`, `SuccessorPolicy`, `PlanPresenter`, `NotificationService`, `PersonalFolderFilterCache`, `PlanStatusCallbackListener`, `CleanupListener`. Migration file names use the date of these documents; the implementer may use the actual creation time.
- **Story independence is limited by design**: US2–US7 all need a plan (US1), and US4/US5 extend the cutoff engine of US2. The dependency graph above states this instead of claiming independence.

## Decisions made while implementing these tasks

Nobody was available to answer questions; these choices were made from the design documents and from what the code base allows.

- **Out-of-office end date (T058, R-34)**: `2037-12-31` instead of `9999-12-31`. The absence service schedules a job whose time column is 32-bit, so a later date fails on PostgreSQL and MySQL.
- **PDF report (T147, R-24)**: `3rdparty` contains no PDF library, so no dependency was added and no PDF endpoint or renderer exists. The report is available as JSON and in the UI.
- **`.github/CODEOWNERS` (T003)**: left unchanged, because no maintainer handles are known.
- **Admin section registration (T011)**: registered as `<admin>` / `<admin-section>` with a settings class implementing `IDelegatedSettings`. `<admin-delegation>` alone only lists the class for delegation and gives no reachable page (found on a live instance).
- **Autoloader and OpenAPI (T004, T041 and the per-story regeneration tasks)**: generated with `composer dump-autoload` and `generate-spec` / `merge-specs` directly, as `build/autoloaderchecker.sh` and `build/openapi-checker.sh` need PHP on the host. `composer/installed.php` and `composer.lock` follow the other bundled apps.
- **Compiled assets**: `dist/` was rebuilt with `npm run build`, as the repository tracks it; the new entry points change shared chunk names, so many files in `dist/` differ.
- **Psalm baseline**: entries added for the four `occ` commands (deprecated completion interface inherited from the base command) and for the additional `View` uses in `OwnershipTransferService`.
- **Files refactor (T049)**: `OwnershipTransferService` gained `transferPath()`, `transferShare()` (one share at a time, so each share has its own outcome) and `TRANSFERABLE_SHARE_TYPES`; `transfer()` is unchanged in behaviour and pinned by T042. `transferPath()` switches the destination quota off during the move, because the quota wrapper would otherwise refuse it (R-18: quota is not checked at transfer).
- **Encrypted content (T056)**: per-user keys fail step 3 before anything is moved; an entry reported as encrypted (for example end-to-end encrypted) stays pending and fails the step instead of being skipped silently.
- **Role cap (T110)**: a team-lead namer grants nothing once *Team leads can start offboarding* is off at cutoff; the `admin` group is withheld for membership and group-admin assignments alike.
- **Re-share rule (T080, R-15)**: re-sharing is refused only for nodes reached through a preview share, not for every item of a leaver with an open plan; recipients of the leaver's own shares keep their rights.
- **Preview shares at cutoff (T081, FR-019)**: they carry over to the transferred items; step 4 forgets their `offb_preview_shares` rows, and moving the date does not end them.
- **Preview storage (T077–T079)**: there is no separate preview storage class; trash and versions backends are registered for `PersonalFolderFilter`.
- **Personal folders (T092, T097)**: the share check pages through the leaver's shares (the recursive share lookup named in R-16 is no longer supported); step 2 deletes files one by one, then their versions tree, then the folder, and purges trash through the trash bin directly so no row with a name stays behind.
- **Reminder (T098)**: a plan moved out beyond three days after its reminder is reminded again when it comes near.
- **HR connector (T128–T137)**: unsigned samples are stored under a generated ID so they cannot block later signed events; plans created by applying a sample stay `source = manual` with the connector label (FR-053) and the UI shows the label whenever it is set; the retention trim runs in the hourly cleanup job; the *internal network allowed* flag can be set by anyone who may manage connectors (instance admins and offboarding admins).
- **Last-admin protection (T033)**: checked on create and on every change of a plan, not at cutoff.
- **Classes not named in the tasks**: `Model/Actor`, `Cutoff/StepRegistry`, `Cutoff/RunContext`, `Cutoff/StepResult`, `Cutoff/StepFailedException`, `Service/ReminderService`, `Service/PreviewService`, `Service/RoleHandoverPolicy`, `Files/FolderNames`, `Notification/Texts`, `Hr/AccountMatcher`, `BackgroundJob/RunCutoffJob`, `BackgroundJob/SendCallbackJob`, and the front-end helpers `services/labels.ts`, `services/instanceTime.ts`, `utils/leaverErrors.ts`, `files_actions/personalFolderActions.ts`.
- **Playwright (T154)**: the specs run in their own serial project `offboarding` in `playwright.config.ts`, because they change instance-wide settings and SQLite locks under parallel workers. Four checks that need the notifications app skip themselves when it is not installed.

## Verification record

- `php-cs-fixer` (repository configuration) and Psalm: no findings in `apps/offboarding` and `apps/files/lib/Service`.
- PHPUnit `apps/offboarding/tests`: 1336 tests on SQLite; 1335 on PostgreSQL 16 (run before the last regression test was added). `apps/files/tests/Service/OwnershipTransferServiceTest.php`: 11 tests.
- Vitest `apps/offboarding`: 58 tests. ESLint and Stylelint: clean. `npm run build`: succeeds.
- Playwright `--project offboarding`: 28 passed, 4 skipped (notifications app absent).
- T156: quickstart scenarios 1–5 and the admin pages were exercised on a live SQLite instance through the HTTP API and a headless browser (plan, 404 for strangers, personal folder hidden from the successor, read-only preview, notes, immediate-cutoff confirmation, cutoff by cron, report, delegated admin). Scenario 6 (HR connector) and 7 are covered by the Playwright specs only. Notifications and mail were not observed on a live instance. The contributor has to repeat all scenarios of quickstart.md.

## Notes

- [P] tasks touch different files and do not depend on unfinished tasks
- Each security rule in plan.md ("Security-relevant design rules" 1–13) has a negative test: T019, T024 (1–3), T103 (4), T067–T068 (5), T070 (6), T089, T151 (7), T117–T118 (8), T122 (9), T121 (10), T026, T083, T086 (11), T043–T044 (12), T105 (13)
- Commit after each task or logical group; stop at any checkpoint to validate the story on a live instance
