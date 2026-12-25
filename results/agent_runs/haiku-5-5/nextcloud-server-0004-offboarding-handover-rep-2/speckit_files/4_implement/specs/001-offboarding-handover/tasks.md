---

description: "Task list for Offboarding and Handover"

---

# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The repository's AGENTS.md requires unit tests for every logic change and an integration test per cutoff step, and plan.md gate G-5 repeats this. The template makes tests optional, but the repository rule overrides that default here.

**Organization**: Tasks are grouped by user story. Phases 3 to 11 follow the delivery slices in plan.md; the cutoff (US3) is split into two phases (3a and 3b) because plan.md splits it into slices 3a and 3b.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story the task serves (US1 to US8). Setup, Foundational and Polish tasks carry no story label
- Field citations use the form `data-model.md` → `Entity.field`, where `Entity` is the heading in data-model.md

## Decisions taken without a reviewer

These were decided so the list can run unattended. Change them in this file if a maintainer disagrees.

1. **Tests are included** (AGENTS.md and plan gate G-5), although the template treats them as optional.
2. **Phases follow the plan's delivery slices.** Phase 5 is slice 3a and Phase 6 is slice 3b. Story order is P1 (US1, US2, US3), then P2 (US4, US5, US6, US7), then P3 (US8). Each cutoff step class lives in the phase of the story it serves. `StepRunner` runs whatever step classes are registered, in `CutoffStep` order.
3. **Open research items are spikes.** R2, R3, R4, R5, R7, R12, R13, R14, R15 and R16 are settled by a spike task at the start of the phase they block. The spike writes its decision into `research.md`; the task does not pre-decide it.
4. **Preview visibility** follows the plan's open statuses (`scheduled`, `in_handover`, `executing`, `failed`). The preview is removed when the plan is cancelled or completed (FR-015). It is still visible while `executing` and is removed only at completion.
5. **Retry** sets a failed plan to `executing`. `CutoffRunner` therefore also picks up `executing` plans that have no queued run, which is what makes a retry resume.
6. **The re-share action endpoint is missing from the contract.** `contracts/web-api.md` does not list it, so Phase 6 adds it there.
7. **FR-047 lists four settings.** Three are app-config keys. The fourth, the connector list, is the `oc_offboarding_connectors` table.
8. **PDF export is deferred** (research R10). It is marked `[Deferred]` and is not part of the default run.
9. **Human-only gates** (G-2, G-3, G-12, G-13) are listed as tasks marked `[Gate]`. The agent must not open tickets, issues or security reports (AGENTS.md).

## Path Conventions

- App root: `apps/offboarding/` (app id `offboarding`)
- Server code: `apps/offboarding/lib/`, tests in `apps/offboarding/tests/unit/` and `apps/offboarding/tests/integration/`
- Frontend: `apps/offboarding/src/`
- Feature docs: `specs/001-offboarding-handover/`

## Cross-cutting rules (apply to every task that creates a file or commit)

- Every new file carries an AGPL-3.0-or-later SPDX header (AGENTS.md "License headers").
- After adding any PHP file, run `build/autoloaderchecker.sh`.
- Each commit ends with an `Assisted-by: AGENT_NAME:MODEL_VERSION` trailer. The agent never adds `Signed-off-by` (the contributor signs with `git commit -s`).
- Permission checks run first, before any read of protected data or any write (FR-008, AGENTS.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton and local environment

- [X] T001 Create `apps/offboarding/appinfo/info.xml` with id `offboarding`, AGPL-3.0-or-later license, and dependencies on `files` and `dav` (plan.md, Structure Decision) _Decision: `app-info.xsd` has no app-to-app dependency element, so `files` and `dav` are used in code only and not declared. `.gitignore` needed `!/apps/offboarding`, which is added._
- [X] T002 [P] Create `apps/offboarding/appinfo/routes.php` with empty OCS and public route groups that later phases fill in (contracts/web-api.md, contracts/hr-connector.md) _Decision: empty `ocs` and `routes` groups, filled in by later phases._
- [X] T003 [P] Create `apps/offboarding/lib/AppInfo/Application.php` implementing `OCP\AppFramework\Bootstrap\IBootstrap` with empty `register()` and `boot()`
- [X] T004 [P] Create the PHPUnit setup for the app (`apps/offboarding/tests/bootstrap.php` and `apps/offboarding/phpunit.xml`), following the layout of an existing bundled app that has unit and integration suites (check `apps/user_status/tests`)
- [X] T005 [P] Add the app icon `apps/offboarding/img/app.svg`
- [X] T006 [P] Create the frontend entry points `apps/offboarding/src/personal.ts` and `apps/offboarding/src/admin.ts`, and register them in the repository's build configuration the same way other bundled apps are listed
- [ ] T007 Install dependencies (`composer install`, `npm ci`) and enable the app with `./occ app:enable offboarding`, then confirm `./occ offboarding:list` exits 0 (quickstart.md sections 2 and 4) _Not done: `app:enable` succeeds and the SQLite install creates the Phase 2 tables. `offboarding:list` is registered by T033, so its exit check is pending. The `3rdparty` submodule was initialised for `occ`._
- [ ] T008 [Gate] Maintainers confirm that the `offboarding` app belongs in this repository (plan.md gate G-2). The contributor opens the discussion ticket (gate G-3) before code is opened for review. The agent does not open it. _Not done: human gate (G-2 and G-3), not agent work._

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, entities, shared constants, events and settings that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T009 Create migration `apps/offboarding/lib/Migration/Version1000Date20261224000000.php` that creates `oc_offboarding_plans`, `oc_offboarding_steps` and `oc_offboarding_step_items`. Cite `data-model.md` → `Offboarding plan.leaver_uid`, `Offboarding plan.successor_uid`, `Offboarding plan.last_working_day`, `Offboarding plan.cutoff_at`, `Offboarding plan.status`, `Offboarding plan.source`, `Offboarding plan.message_to_leaver`, `Offboarding plan.failure_message`, `Offboarding plan.current_step`, `Offboarding plan.cancelled_at`, `Offboarding plan.completed_at`, `Cutoff step.name`, `Cutoff step.position`, `Cutoff step.status`, `Cutoff step.attempts`, `Cutoff step.error_message`, `Step checkpoint item.item_key`, `Step checkpoint item.result_key`. Add the unique keys and the `(leaver_uid, status)` index from `Offboarding plan` and `Cutoff step`, `Step checkpoint item`, and a cascade foreign key from steps and items to plans
- [X] T010 [P] Create `apps/offboarding/lib/Db/Plan.php` and `apps/offboarding/lib/Db/PlanMapper.php` for `Offboarding plan` (`data-model.md` → `Offboarding plan.*`), with `cutoff_at` stored and read as UTC
- [X] T011 [P] Create `apps/offboarding/lib/Db/Step.php` and `apps/offboarding/lib/Db/StepMapper.php` for `Cutoff step` (`data-model.md` → `Cutoff step.*`, including `Cutoff step.result` as JSON text)
- [X] T012 [P] Create `apps/offboarding/lib/Db/StepItem.php` and `apps/offboarding/lib/Db/StepItemMapper.php` for `Step checkpoint item` (`data-model.md` → `Step checkpoint item.*`)
- [X] T013 [P] Create constant classes `apps/offboarding/lib/Db/PlanStatus.php` (values of `Offboarding plan.status`, plus `OPEN` = `scheduled`, `in_handover`, `executing`, `failed`), `apps/offboarding/lib/Db/PlanSource.php` (values of `Offboarding plan.source`) and `apps/offboarding/lib/Db/StepStatus.php` (values of `Cutoff step.status`: `pending`, `running`, `done`, `failed`)
- [X] T014 [P] Create exceptions in `apps/offboarding/lib/Exception/`: `PlanForbiddenException` (403), `PlanNotFoundException` (404), `PlanConflictException` (409), `PlanValidationException` (422), following the status mapping in contracts/web-api.md
- [X] T015 [P] Create `apps/offboarding/lib/Cutoff/CutoffStep.php` with the nine step keys in FR-022 order (`data-model.md` → `Cutoff step.name` and `Cutoff step.position`) and `apps/offboarding/lib/Cutoff/StepInterface.php` (`name()` and `run()` returning a result array)
- [X] T016 [P] Create typed events in `apps/offboarding/lib/Events/`: `PlanCreated`, `PlanUpdated`, `PlanCancelled`, `CutoffStarted`, `CutoffCompleted`, `CutoffStepFinished`. Each carries plan ID, leaver and successor (FR-053)
- [X] T017 [P] Create `apps/offboarding/lib/Service/SettingsService.php` for "Team leads can start offboarding" (default on), default cutoff time (default `18:00`, FR-004) and the out-of-office template (default `<name> has left <organisation>. Please contact <successor>.`, FR-047)
- [X] T018 [P] Write `apps/offboarding/tests/unit/Service/SettingsServiceTest.php` (defaults) and `apps/offboarding/tests/unit/Cutoff/CutoffStepTest.php` (order equals the FR-022 list)
- [X] T019 Run `build/autoloaderchecker.sh` and fix any reported mismatch in the new PHP files
- [ ] T020 Checkpoint: `./occ app:enable offboarding` runs the migration on SQLite, and the tests from T018 pass with `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding` _Not done: `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding` cannot finish here. Its `enable_all.php` step stops at `user_ldap`, which needs the missing `ldap` extension, so `offboarding` is never enabled in the test instance. The three Phase 2 tests pass when run with `lib/composer/bin/phpunit` against the installed SQLite instance._

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Start a planned offboarding for a leaver (Priority: P1) 🎯 MVP

**Goal**: A team lead, offboarding admin or instance admin can start, edit and cancel a plan with a leaver, a successor and a last working day. The leaver and successor are notified, and the plan is visible to the leaver.

**Independent Test**: As a team lead of a group containing a test user, start a plan with a future last working day and an enabled successor. The plan is listed with status `scheduled`, the leaver gets a notification and an email, and the leaver's "My offboarding" page shows the date and the successor.

### Tests for User Story 1

> **NOTE: Write these tests first and confirm they fail before implementing**

- [X] T021 [P] [US1] Write `apps/offboarding/tests/unit/Service/PermissionServiceTest.php`: role matrix for instance admin, offboarding admin, delegated user admin (non-admin leaver), team lead of a group containing the leaver (setting on and off) and an outsider, for start and edit. Assert that no mapper write happens on refusal
- [X] T022 [P] [US1] Write `apps/offboarding/tests/unit/Service/PlanServiceStartTest.php`: a start creates a `scheduled` plan with source `manual` and cutoff 18:00 on the last working day in the instance time zone (FR-004); a second start for the same leaver updates the open plan (FR-003); a successor equal to the leaver or a disabled successor is refused with no notification (FR-007); a last working day today or earlier sets `cutoff_at` to now (FR-005)
- [X] T023 [P] [US1] Write `apps/offboarding/tests/unit/Service/PlanServiceEditTest.php`: edit and cancel are refused once status is `executing`, `completed` or `cancelled` (FR-006), and the successor is re-validated on every save
- [X] T024 [P] [US1] Write `apps/offboarding/tests/integration/Controller/PlanControllerTest.php`: `POST /plans` for a leaver as an outsider returns 403 and sends no notification; as an instance admin it succeeds
- [X] T025 [P] [US1] Write `apps/offboarding/src/components/PlanForm.spec.ts` covering successor required, last working day required and message length up to 2000 characters, using the repository's existing JS test setup (confirm the setup first) _Ran with vitest (`npx vitest run apps/offboarding/src`): 4 tests pass._

### Implementation for User Story 1

- [X] T026 [US1] Create `apps/offboarding/lib/Service/PermissionService.php` with `canStart()` and `canEdit()` implementing FR-008 (instance admin, offboarding admin, delegated user admin for non-admin leavers, team lead who is group admin of a group containing the leaver when the setting is on). Use `IGroupManager` and `ISubAdmin` _Decision: offboarding admins are members of the groups in app config `offboarding_admin_groups` (read by `SettingsService::getOffboardingAdminGroups()`). The spec does not define the role. Phase 11 should expose this key in the delegated admin section. Delegated user admins use `IGroupManager::isDelegatedAdmin()`. Team leads use `ISubAdmin` and are gated by the setting. Viewing (`canView`) does not depend on the setting._
- [X] T027 [US1] Create `apps/offboarding/lib/Service/PlanService.php` `start()`: call `PermissionService` first; inside a transaction lock the leaver's rows; find the open plan; validate the successor (enabled, not the leaver); create or update the plan. Cite `data-model.md` → `Offboarding plan.leaver_uid`, `Offboarding plan.successor_uid`, `Offboarding plan.last_working_day`, `Offboarding plan.cutoff_at`, `Offboarding plan.source`, `Offboarding plan.message_to_leaver`, `Offboarding plan.created_by`, `Offboarding plan.created_by_connector`, `Offboarding plan.connector_id`. Set `cutoff_at` from `last_working_day` plus the configured time, or to now when the day is today or earlier _Decision: the open-plan lock uses `SELECT ... FOR UPDATE` on non-SQLite databases (`PlanMapper::findOpenForLeaverForUpdate`), following `Propagator`. On SQLite it takes no lock. A leaver without an open plan has no row to lock, so two first starts can race. Risk for maintainers._
- [X] T028 [US1] Add `edit()` and `cancel()` to `apps/offboarding/lib/Service/PlanService.php`: refuse statuses `executing`, `completed`, `cancelled` (`data-model.md` → `Offboarding plan.status`); re-validate `Offboarding plan.successor_uid`; set `Offboarding plan.cancelled_at` on cancel _Decision: edit and cancel refuse `executing`, `completed` and `cancelled`, as the task lists. `failed` is not refused, although FR-006 suggests failed plans are past cutoff. Maintainers to confirm._
- [X] T029 [P] [US1] Create `apps/offboarding/lib/Notification/PlanNotifier.php` (in-app, `OCP\Notification\IManager`) and `apps/offboarding/lib/Service/PlanMailer.php` (`OCP\Mail\IMailer`). The leaver is notified of a started or changed plan, the successor is named. Send only after permission and validation pass (FR-009, US1 scenario 5). Register them in `Application::boot()` _Decision: `PlanNotifier` (in-app for leaver and successor) calls `PlanMailer` (email to leaver). Both run after the save. Only the `Notifier` (INotifier, renders the subjects) is registered in `Application::register()`, not in `boot()`._
- [X] T030 [P] [US1] Create `apps/offboarding/lib/Service/AuditService.php` that writes plan created, updated and cancelled entries through `OCP\Log\Audit\CriticalActionPerformedEvent` (check the constructor in `lib/public/Log/Audit/`), recording the actor or the connector (FR-051) _Decision: `AuditService` dispatches `CriticalActionPerformedEvent` with operation `offboarding.plan.{created,updated,cancelled}`. It takes the actor user ID. Connector actors come with Phase 10._
- [X] T031 [US1] Dispatch `PlanCreated`, `PlanUpdated` and `PlanCancelled` from `PlanService` after save, and call `AuditService` from the same place (FR-053, FR-051)
- [X] T032 [US1] Create `apps/offboarding/lib/Controller/PlanController.php` (OCS, `#[ApiRoute]`) with `POST /plans`, `PUT /plans/{id}`, `DELETE /plans/{id}`, `GET /plans`, `GET /plans/{id}` per contracts/web-api.md. Permission check first; hidden users return 404; map exceptions to 403, 404, 409 and 422. Add the routes to `appinfo/routes.php` _Decision: routes use the `#[ApiRoute]` attributes (as `apps/dashboard` does), so `appinfo/routes.php` stays empty. `GET /plans` returns only plans the caller may view. Hidden users (404) are not implemented: this app has no hidden-user concept yet._
- [X] T033 [P] [US1] Create `apps/offboarding/lib/Command/ListPlans.php` for `offboarding:list` with `--status` and `--output=table|json` (contracts/cli.md) and register it in `Application` _Decision: `ListPlans` is registered in `info.xml` `<commands>`, not in `Application`. `occ offboarding:list` runs on the installed SQLite instance (empty table, exit 0)._
- [X] T034 [P] [US1] Create `apps/offboarding/lib/Settings/Personal.php` and `apps/offboarding/lib/Settings/PersonalSection.php` (`IIconSection`) for the "My offboarding" personal settings section (FR-009), and register them _Decision: the "My offboarding" section (ID `offboarding`) is always shown. Limiting it to leavers is left for later._
- [X] T035 [US1] Create `apps/offboarding/src/views/MyOffboarding.vue` and `apps/offboarding/src/components/PlanStatus.vue` showing last working day, successor and status from `GET /plans/{id}`, and wire them in `src/personal.ts` _Decision: `MyOffboarding.vue` reads `GET /plans` and keeps the rows where the leaver is the current user, instead of `GET /plans/{id}`._
- [X] T036 [US1] Create `apps/offboarding/src/components/PlanForm.vue` (leaver, successor picker, last working day, cutoff time defaulting to 18:00, optional message up to 2000 characters, `Offboarding plan.message_to_leaver`). Add a "Start offboarding" action to the user row in the Users settings. Check `apps/settings/src/` for an existing extension point for user row actions. If there is none, stop this sub-task and record the gap in `research.md` _Extension point exists, so no gap goes into research.md: `OCA.Settings.UserList.registerAction` (apps/settings/src/sections/account-management/views/UserManagement.vue, lines 43 to 59; type `UserAction` in apps/settings/src/views/user-types.d.ts). `UsersPageListener` loads `users.js` on the settings page that uses the `settings/empty` template, which is wider than the users page._
- [ ] T037 [US1] Live validation: run quickstart.md section 4 (Scenario A) on SQLite and record the results for the PR description _Not done: needs a browser and a live instance with users, mail and notifications. Partly covered below the UI: step 6 (403) and step 3 (start) by the controller integration test, step 8 (422) by unit tests, and `./occ offboarding:list` ran here. Steps 1, 2, 4, 5, 7, 9 and 10 are untested._

**Checkpoint**: US1 works on its own. A plan can be started, edited and cancelled by an authorised user, and the leaver sees it.

---

## Phase 4: User Story 2 - Successor previews the leaver's files before the last day (Priority: P1)

**Goal**: From the moment a plan is saved, the successor sees a read-only "Handover from <leaver name>" folder in the root of their Files. It shows the leaver's current files, deleted files and versions, and the leaver's notes.

**Independent Test**: With an open plan where the successor is S and the leaver L has files, log in as S in the web interface and in a WebDAV client. The preview lists L's files and refuses edit and delete operations inside it.

### Spike for User Story 2

- [X] T038 [US2] Spike (no code): read `apps/files_trashbin` and `apps/files_versions` to decide whether the successor's mount can reach the leaver's deleted files and versions (research R2). Record the decision in `research.md`. If it cannot, record a read-only listing endpoint as the design for T049 before continuing

### Tests for User Story 2

- [X] T039 [P] [US2] Write `apps/offboarding/tests/unit/Mount/ReadOnlyStorageFactoryTest.php`: the masked storage refuses create, update, delete, rename, move and restore, and allows read and share (FR-012)
- [X] T040 [P] [US2] Write `apps/offboarding/tests/unit/Service/PreviewServiceTest.php`: the mount is visible only to the successor of an open plan (statuses `scheduled`, `in_handover`, `executing`, `failed`); not after cancel or completion; never to another user (US2 scenario 7)
- [ ] T041 [P] [US2] Write `apps/offboarding/tests/integration/Mount/HandoverMountTest.php`: the successor's WebDAV PROPFIND lists "Handover from <leaver>" at the root; MOVE, DELETE and PUT inside it return 403; a share created from the preview succeeds; the folder disappears after cancel (FR-015) _Not done: the WebDAV PROPFIND, MOVE, DELETE and PUT checks need an HTTP server, which this environment does not have. The Files API checks in `HandoverMountTest` pass (6 tests). Share creation is checked only with `isShareable()`._
- [X] T042 [P] [US2] Write `apps/offboarding/tests/integration/Controller/HandoverControllerTest.php`: `GET /handover` and `GET /handover/{planId}/notes` are allowed only to the successor

### Implementation for User Story 2

- [X] T043 [US2] Create migration `apps/offboarding/lib/Migration/Version1000Date20261224000001.php` for `oc_offboarding_notes`. Cite `data-model.md` → `Handover note.plan_id`, `Handover note.file_id`, `Handover note.note`, `Handover note.updated_at`, with the unique key `(plan_id, file_id)`
- [X] T044 [P] [US2] Create `apps/offboarding/lib/Db/Note.php` and `apps/offboarding/lib/Db/NoteMapper.php` for `Handover note` (`data-model.md` → `Handover note.*`)
- [X] T045 [US2] Create `apps/offboarding/lib/Mount/ReadOnlyStorageFactory.php`, which wraps the leaver's home storage in `OC\Files\Storage\Wrapper\PermissionsMask` keeping only the read and share bits (research R2). Reference the private class in this one file only _Decision: the wrapper is `OC\Files\Storage\Wrapper\Jail` (root `files`) around `PermissionsMask` (mask read and share). Both private classes are referenced only in `ReadOnlyStorageFactory.php`._
- [X] T046 [US2] Create `apps/offboarding/lib/Service/PreviewService.php`: which handovers a user sees (successor of an open plan), and the mount name "Handover from <leaver display name>"
- [X] T047 [US2] Create `apps/offboarding/lib/Mount/HandoverMountProvider.php` implementing `OCP\Files\Config\IMountProvider`. It returns one mount per visible handover at the root of the successor's Files, pointing at the leaver's home through `ReadOnlyStorageFactory`. Register it in `Application::boot()` the way `apps/files_sharing/lib/AppInfo/Application.php` registers its mount provider _Decision: the mount storage is the leaver's home storage from `IMountProviderCollection::getHomeMountForUser()`, wrapped by `ReadOnlyStorageFactory`. `HandoverMountPoint` reports mount type `offboarding-handover`. The provider is also `IAuthoritativeMountProvider`, so each setup recomputes it._
- [X] T048 [US2] Invalidate the affected users' mount cache (`OCP\Files\Config\IUserMountCache` or `ISetupManager`) when a plan is saved, cancelled, has its date or successor changed, or completes, so the preview appears, moves or disappears (FR-010, FR-015, edge case "successor changed"). Hook this from `PlanService` through a listener on the plan events _Decision: `PlanMountCacheListener` drops the cached mounts of the successor and, when the successor changed, of the previous successor (`PlanUpdated::$previousSuccessorUid`)._
- [X] T049 [US2] Create `apps/offboarding/lib/Controller/HandoverController.php` with `GET /handover` and `GET /handover/{planId}/notes` (contracts/web-api.md). Check the caller is the successor before reading anything. If T038 chose a listing endpoint for trash and versions, add it here _Decision: `GET /handover` and `GET /handover/{planId}/notes` are built. The trash and versions listing endpoints from research R2 are not built in this phase, because no UI consumes them yet and they would depend on the app-private `files_trashbin` and `files_versions` classes._
- [X] T050 [US2] Create `apps/offboarding/lib/Listener/LoadSidebarListener.php` and `apps/offboarding/src/files/NotesTab.vue`: the Files sidebar tab shows a folder's note only inside the handover mount (FR-014). Settle the sidebar API first (research R12) and record it _Decision: the tab is enabled only for nodes whose `mount-type` is `offboarding-handover`. `NotesTab.vue` finds the plan by `node.owner` (leaver UID) and the note by file ID. The `files-sidebar` build entry is added to `vite.config.ts`. The bundle is not built here._
- [ ] T051 [US2] Manually confirm the preview appears in the desktop and mobile clients with no client-specific code (AGENTS.md wire-up rule). Record the result for the PR _Not done: needs the desktop and mobile clients against a live instance. This environment has neither._
- [ ] T052 [US2] Live validation: run quickstart.md section 5 (Scenario B) on SQLite, including the WebDAV MOVE and DELETE refusals _Not done: quickstart Scenario B needs a live instance with a browser and a WebDAV client. The Files API side is covered by `HandoverMountTest`._

**Checkpoint**: US1 and US2 both work. The successor sees a read-only preview.

---

## Phase 5: User Story 3a - Cutoff disables the leaver and moves the files (Priority: P1)

**Goal**: At the cutoff time the background run disables the leaver, signs them out, wipes registered devices, moves the files to the successor, sets the out-of-office reply, and records progress per step. A failed step stops the run and can be retried from that step.

**Independent Test**: Create a leaver with files, then advance the clock past the cutoff time. The leaver can no longer log in, the files are under the successor's "Handover from <leaver> (<date>)" folder, and the out-of-office reply is set. A forced failure leaves the plan `failed`, and retry resumes from the failed step.

### Spike for User Story 3a

- [X] T053 [US3] Spike (no code): settle research R4 (the per-child transfer into a named folder through `OwnershipTransferService::transfer()`, and its `$path` semantics) and R7 (wipe-then-revoke order and the wipe flag). Record both decisions in `research.md` before T065 and T066 _Decision: R4 moves each child into the root and then into the named folder; R7 revokes sessions before the wipe marks app passwords, because revoking first deletes the wipe rows._

### Tests for User Story 3a

- [X] T054 [P] [US3] Write `apps/offboarding/tests/unit/Cutoff/StepRunnerTest.php`: steps run in order; a failing step sets the plan to `failed` with `current_step` and `failure_message` and stops later steps (US3 scenario 8); a retry resumes from the failed step and does not re-run completed steps (US3 scenario 9, SC-006)
- [X] T055 [P] [US3] Write `apps/offboarding/tests/unit/BackgroundJob/CutoffRunnerTest.php`: selects plans with `cutoff_at` passed and status `scheduled`, `in_handover` or `executing` with no queued run; enqueues one `CutoffPlan` per plan; sets `in_handover` once the last working day is reached (data-model state transitions)
- [X] T056 [P] [US3] Write `apps/offboarding/tests/unit/Cutoff/Steps/TransferFilesTest.php`: creates "Handover from <leaver> (<YYYY-MM-DD>)" in the successor's root; moves each top-level child once; a retry skips item keys already in the checkpoint (edge case "does not move the same files twice")
- [X] T057 [P] [US3] Write `apps/offboarding/tests/unit/Cutoff/Steps/DisableLeaverTest.php`: disables the account and invalidates all tokens of the leaver (US3 scenario 1)
- [X] T058 [P] [US3] Write `apps/offboarding/tests/unit/Cutoff/Steps/SetOutOfOfficeTest.php`: calls `AbsenceService` with no end date, the successor as replacement and the configured template (FR-027)
- [X] T059 [P] [US3] Write `apps/offboarding/tests/integration/Cutoff/CutoffRunTest.php`: an end-to-end run for disable, wipe, transfer and out-of-office, with counts stored in each step's `result`
- [X] T060 [P] [US3] Write `apps/offboarding/tests/integration/Command/RetryPlanTest.php`: `offboarding:retry` exits 0 on a failed plan, and 1 for a missing plan, a plan that is not `failed`, and an invalid successor (contracts/cli.md)

### Implementation for User Story 3a

- [X] T061 [US3] Create `apps/offboarding/lib/Cutoff/StepRunner.php`: runs the steps in `CutoffStep` order; writes `Cutoff step.status`, `Cutoff step.attempts`, `Cutoff step.started_at`, `Cutoff step.finished_at`, `Cutoff step.result` and `Cutoff step.error_message` for each step; sets `Offboarding plan.current_step`; stops on the first failure; skips `done` steps; retry resets the failed step to `pending` (FR-023)
- [X] T062 [US3] Create `apps/offboarding/lib/BackgroundJob/CutoffRunner.php` (`TimedJob`, every 5 minutes): selects due plans per T055, sets `in_handover`, and enqueues one `CutoffPlan` per plan that has no queued run _Decision: plans are filtered by status in PHP after `findBy()`, not by a SQL range on `cutoff_at`._
- [X] T063 [US3] Create `apps/offboarding/lib/BackgroundJob/CutoffPlan.php` (`QueuedJob`): validates the successor is enabled (edge case); sets `executing`, dispatches `CutoffStarted`; runs `StepRunner`; sets `completed` and `Offboarding plan.completed_at` with `CutoffCompleted`, or `failed` with `Offboarding plan.failure_message`. Cite `data-model.md` → `Offboarding plan.status`, `Offboarding plan.failure_message`, `Offboarding plan.completed_at` _Decision: the successor is checked before the plan moves to `executing`, so an invalid successor fails the plan without running a step._
- [X] T064 [US3] Create `apps/offboarding/lib/Cutoff/Steps/DisableLeaver.php`: `IUser::setEnabled(false)`, then `IProvider::invalidateTokensOfUser()` for sessions, app passwords and remembered logins (FR-022 step 1, R7) _Decision: revokes `TEMPORARY` tokens (sessions and remembered logins) with `invalidateTokenById()` and leaves `PERMANENT` tokens to T065. `invalidateTokensOfUser()` would delete the wipe markers (R7)._
- [X] T065 [US3] Create `apps/offboarding/lib/Cutoff/Steps/RemoteWipe.php`: marks registered devices for wipe in the order decided in T053 (FR-022 step 2) _Decision: marks `PERMANENT` tokens (app passwords and devices) with `RemoteWipe::markTokenForWipe()` and reports `devices_marked`._
- [X] T066 [US3] Create `apps/offboarding/lib/Cutoff/Steps/TransferFiles.php`: creates the destination folder, moves each top-level child with `OCA\Files\Service\OwnershipTransferService` (R4), and records each moved file ID as `Step checkpoint item.item_key`. Cite `data-model.md` → `Step checkpoint item.item_key`. Store `files_moved` and `bytes` in the step result _Decision: each child is transferred into the successor's root and then moved into "Handover from <leaver> (<cutoff date>)" (R4). A name clash in the successor's root fails the step. `files_moved` and `bytes` count this run only._
- [X] T067 [US3] Create `apps/offboarding/lib/Cutoff/Steps/SetOutOfOffice.php` using `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence()` with no end date (FR-027) _Decision: "no end date" is stored as `9999-12-31`, because `AbsenceService` requires a last day. The organisation name comes from `ThemingDefaults`._
- [X] T068 [US3] Add `retry()` to `apps/offboarding/lib/Service/PlanService.php`: check instance admin or offboarding admin first (FR-029); allowed only for `failed` plans; reset the failed step to `pending`; set status to `executing` _Decision: the actor check (instance or offboarding admin) runs before the plan is read. The occ command passes a null actor, which skips that check. `retry()` resets state only, and the timed job runs the cutoff._
- [X] T069 [P] [US3] Create `apps/offboarding/lib/Command/RetryPlan.php` for `offboarding:retry <planId>` (contracts/cli.md) and register it
- [X] T070 [US3] Add `POST /plans/{id}/retry` to `apps/offboarding/lib/Controller/PlanController.php`, with the permission check first
- [X] T071 [US3] Send `CutoffStarted` and `CutoffStepFinished` results to `AuditService` for each step completed or failed (FR-051)
- [ ] T072 [US3] Live validation: run quickstart.md section 7 steps 1 to 3 and 7, and section 8 (Scenario E), on SQLite _Not done: the UI, desktop and mobile steps of quickstart section 7 and Scenario E need a browser and a live instance, which this environment lacks. CLI checks passed on SQLite: `occ offboarding:retry` exits 1 for a missing plan, and the cutoff timed job runs with exit 0._

**Checkpoint**: The core cutoff works. Disable, wipe, transfer and out-of-office run in order, and a retry resumes from the failed step.

---

## Phase 6: User Story 3b - Cutoff re-creates shares and handles incoming shares (Priority: P1)

**Goal**: Outgoing shares keep working through the successor, and incoming shares from group members move to the successor. Other incoming shares are left in place and the sharer is asked to re-share.

**Independent Test**: The leaver has a public link, a user share, a group share, a mail share and an incoming share from a group member. After cutoff each recipient still reaches the content, the public link URL is unchanged, and the incoming share from the group member belongs to the successor.

### Spike for User Story 3b

- [X] T073 [US3] Spike (no code): settle research R5 (whether `IManager::createShare` accepts a preset token for public links and how the old link row is removed) and R6 (the notification action mechanism and who may trigger it). Record both decisions in `research.md` before T078 and T079

### Tests for User Story 3b

- [X] T074 [P] [US3] Write `apps/offboarding/tests/unit/Cutoff/Steps/RecreateSharesTest.php`: each share type (user, group, mail, federated, public link) is re-created with the successor as owner and the same target, permissions, expiry and password; the public link token is preserved (FR-025, SC-003); the old-to-new mapping is stored; a retry creates no second share
- [X] T075 [P] [US3] Write `apps/offboarding/tests/unit/Cutoff/Steps/HandleIncomingTest.php`: a share from a member of one of the leaver's groups moves to the successor; any other share is not moved and the original sharer gets a "Re-share with successor" notification (FR-026, US3 scenarios 4 and 5)
- [X] T076 [P] [US3] Write `apps/offboarding/tests/integration/Cutoff/SharesTest.php`: the public link URL resolves unchanged after cutoff, and the recipient's access continues
- [X] T077 [P] [US3] Write `apps/offboarding/tests/integration/Controller/ReshareActionTest.php`: only the original sharer can trigger the re-share action; any other caller is refused before any change is made

### Implementation for User Story 3b

- [X] T078 [US3] Create `apps/offboarding/lib/Cutoff/Steps/RecreateShares.php` for user, group, mail, federated and public link shares, following the decision from T073. Record `Step checkpoint item.item_key` (old share ID) and `Step checkpoint item.result_key` (new share ID) _Decision: fallback only. `OwnershipTransferService::restoreShares()` already re-owns the outgoing shares of moved files and keeps their tokens, so this step re-creates what the leaver still owns (federated group shares, shares whose transfer restore failed). Create before delete; mapping in `Step checkpoint item` (research R5)._
- [X] T079 [US3] Create `apps/offboarding/lib/Cutoff/Steps/HandleIncoming.php` using `IManager::getSharedWith()`. Move shares whose sharer is in one of the leaver's groups; for all others, notify the sharer (step items keyed by incoming share ID) _Decision: moves a user share by `IManager::updateShare()` with the new recipient (research R6). Group shares are not moved. A sharer who is the successor is skipped. Items keyed by incoming share ID, so a retry does not notify twice._
- [X] T080 [US3] Create `apps/offboarding/lib/Notification/ReshareNotifier.php` with the "Re-share with successor" action (`OCP\Notification\IAction`), pointing at the endpoint in T081, and register it _Decision: `ReshareNotifier` sends the notification with a stored POST action. `Notifier` renders the subject and the parsed label. `Notifier` is already registered in `Application::register()`, so `ReshareNotifier` needs no separate registration._
- [X] T081 [US3] Add the re-share endpoint to `specs/001-offboarding-handover/contracts/web-api.md` (it is not listed yet), and implement `POST /incoming-shares/{shareId}/reshare` in `apps/offboarding/lib/Controller/HandoverController.php`. Only the original sharer may call it, and that check runs first _Decision: the endpoint takes the numeric share ID and looks up `ocinternal:<id>`. It checks the sharer before it reads the plan. The contract row is added to `contracts/web-api.md`._
- [ ] T082 [US3] Live validation: run quickstart.md section 7 steps 4 and 5 (Scenario D) on SQLite _Not done: needs a live instance with a browser and a notification bell. Quickstart Scenario D steps 4 and 5 are not run here. `ReshareActionTest`, `SharesTest` and `HandleIncomingTest` cover the same behaviour in the test suite._

**Checkpoint**: The full cutoff except personal folders, roles and report works. Shares resolve through the successor.

---

## Phase 7: User Story 4 - Leaver keeps personal folders out of the handover (Priority: P2)

**Goal**: The leaver marks folders as personal. Personal folders are deleted permanently at cutoff, the leaver can download them as one ZIP and gets a reminder three days before cutoff, and the leaver can add notes that the successor sees.

**Independent Test**: As a leaver, mark a nested folder as personal and download the ZIP. Run the cutoff and check that the folder is gone and not in trash or versions, and that the successor sees only a count and a size.

### Spike for User Story 4

- [X] T083 [US4] Spike (no code): settle research R3 (an existing API that deletes without trash or versions) and R13 (the streaming ZIP helper and its limits). Record both decisions in `research.md` before T094 and T096

### Tests for User Story 4

- [X] T084 [P] [US4] Write `apps/offboarding/tests/unit/Service/PersonalFolderServiceTest.php`: marking a folder makes everything under it personal through the ancestor walk; unmarking is allowed only before cutoff starts; a non-leaver cannot mark (FR-016)
- [X] T085 [P] [US4] Write `apps/offboarding/tests/unit/Controller/PersonalShapingTest.php`: the successor, team lead and offboarding admin receive only the count and total size; the leaver receives names (FR-018)
- [X] T086 [P] [US4] Write `apps/offboarding/tests/unit/Service/PersonalZipServiceTest.php`: the ZIP contains all personal folders and nothing else; it is refused after cutoff starts (FR-019)
- [X] T087 [P] [US4] Write `apps/offboarding/tests/unit/BackgroundJob/ReminderJobTest.php`: the reminder is sent exactly three days before cutoff and only when personal folders exist (FR-020)
- [X] T088 [P] [US4] Write `apps/offboarding/tests/unit/Cutoff/Steps/DeletePersonalTest.php`: removes only file IDs still under a marked folder; leaves no trash entry and no version (FR-017, SC-004); records the removed IDs
- [X] T089 [P] [US4] Write `apps/offboarding/tests/unit/Service/NoteServiceTest.php`: the leaver can add or update a note of up to 500 characters before cutoff; anyone else is refused (FR-021)

### Implementation for User Story 4

- [X] T090 [US4] Create migration `apps/offboarding/lib/Migration/Version1000Date20261224000002.php` for `oc_offboarding_personal`. Cite `data-model.md` → `Personal folder mark.plan_id`, `Personal folder mark.file_id`, `Personal folder mark.marked_at`, `Personal folder mark.size`, with the unique key `(plan_id, file_id)` _Decision: `Version1000Date20261224000002` is already taken by the CutoffRunner job migration from Phase 5, so it is not overwritten. The personal table uses `Version1000Date20261224000005`, the next free name after the existing ones. `000003` (reports) and `000004` (connectors) stay free for their own tasks. The migration also adds the `ReminderJob` to the job list (T097)._
- [X] T091 [P] [US4] Create `apps/offboarding/lib/Db/PersonalFolder.php` and `apps/offboarding/lib/Db/PersonalFolderMapper.php` for `Personal folder mark` (`data-model.md` → `Personal folder mark.*`)
- [X] T092 [US4] Create `apps/offboarding/lib/Service/PersonalFolderService.php`: mark and unmark, membership by walking the ancestors in the file cache (no stored child list), and refresh `Personal folder mark.size` when shown
- [X] T093 [US4] Create `apps/offboarding/lib/Service/NoteService.php` for writing notes (leaver only, before cutoff, `Handover note.note` up to 500 characters). Check permission first. The read side is used by `PreviewService`
- [X] T094 [US4] Create `apps/offboarding/lib/Service/PersonalZipService.php` on the helper decided in T083, limited to personal folders and refused after cutoff starts
- [X] T095 [US4] Create `apps/offboarding/lib/Controller/PersonalController.php` with the routes in contracts/web-api.md (personal list, mark, unmark, ZIP, notes). Shape the response per FR-018 and check permission first
- [X] T096 [US4] Create `apps/offboarding/lib/Cutoff/Steps/DeletePersonal.php` per the decision from T083. It is step 3 of the cutoff. It deletes only IDs still under a marked folder, records them as `Step checkpoint item`, and leaves no trash entry and no version
- [X] T097 [US4] Create `apps/offboarding/lib/BackgroundJob/ReminderJob.php` (`TimedJob`) that sends the three-day reminder to the leaver (in-app and email) when personal folders exist (FR-020)
- [X] T098 [US4] Create `apps/offboarding/src/files/personalAction.ts` with a "Mark as personal" action in the Files context menu, using `@nextcloud/files`
- [X] T099 [US4] Create `apps/offboarding/src/components/PersonalFolders.vue` for the leaver's list, ZIP download and the count and size shown to others, and wire it into `MyOffboarding.vue`
- [ ] T100 [US4] Live validation: run quickstart.md section 6 (Scenario C), then check after cutoff that the personal folder is absent from trash and versions (SC-004) _Not done: no browser or live Nextcloud UI session is available here. The CLI install on SQLite applied the personal table migration and the cutoff integration test passes with the new step, but Scenario C (mark, ZIP, cutoff, trash and versions check) needs a live browser run._

**Checkpoint**: Personal folders are removed permanently and never appear to others.

---

## Phase 8: User Story 5 - Successor takes over the leaver's team roles (Priority: P2)

**Goal**: At cutoff the successor joins every group the leaver belonged to (except `admin`), and takes over the group-admin roles. The leaver keeps their memberships.

**Independent Test**: The leaver is a member of two groups and administers one of them. After cutoff the successor is in both groups and administers the one the leaver administered; the leaver is still in both.

### Tests for User Story 5

- [X] T101 [P] [US5] Write `apps/offboarding/tests/unit/Cutoff/Steps/HandOverRolesTest.php`: the successor is added to each leaver group except `admin`; no duplicate is created when already a member (US5 scenario 4); group-admin assignments move through `ISubAdmin`; the leaver's memberships are unchanged (FR-031); an instance-admin leaver sets the `admin_group_not_handed_over` flag (FR-032)
- [X] T102 [P] [US5] Write `apps/offboarding/tests/integration/Cutoff/RolesTest.php` with real groups and sub-admin assignments

### Implementation for User Story 5

- [X] T103 [US5] Create `apps/offboarding/lib/Cutoff/Steps/HandOverRoles.php` with `IGroupManager` and `ISubAdmin`. Use the group ID `admin` for the exclusion (research R8). Record each group in `Step checkpoint item.item_key` and the counts in `Cutoff step.result` _Decision: group memberships are checkpointed by group ID, group-admin roles by `subadmin:<gid>`. The step only adds to the successor. The leaver keeps memberships and group-admin roles (FR-031). `admin` is skipped for both. The result also carries `admin_group_not_handed_over` (FR-032)._
- [ ] T104 [US5] Live validation: run quickstart.md section 7 step 6 on SQLite _Not done: needs a live Nextcloud instance with a browser session. The integration test `RolesTest` covers the same role hand-over on SQLite._

**Checkpoint**: Team roles are handed over and the `admin` group is never handed over.

---

## Phase 9: User Story 6 - Handover report for the creator and the successor (Priority: P2)

**Goal**: At cutoff the creator and the successor receive the handover report in the app and by email, and can view it.

**Independent Test**: Complete a cutoff with known files, shares, groups and personal folders. Open the report in the app and in the email, and compare the counts.

### Tests for User Story 6

- [X] T105 [P] [US6] Write `apps/offboarding/tests/unit/Report/ReportBuilderTest.php`: counts equal the step results for files moved, shares re-created, incoming handled, groups and admin roles, and personal folders deleted; retried steps are listed with their attempt count (FR-034, SC-009)
- [X] T106 [P] [US6] Write `apps/offboarding/tests/unit/Cutoff/Steps/SendReportTest.php`: the creator and the successor each get the report in the app and by email; the creator who is not the successor gets the same report; the leaver gets none (spec assumption)
- [X] T107 [P] [US6] Write `apps/offboarding/tests/integration/Controller/ReportControllerTest.php`: `GET /plans/{id}/report` returns 200 to the creator and successor and 403 to everyone else _Decision: the route is on `PlanController` (T113), so the test drives `PlanController::report()`. The file name is kept from this task._

### Implementation for User Story 6

- [X] T108 [US6] Create migration `apps/offboarding/lib/Migration/Version1000Date20261224000003.php` for `oc_offboarding_reports`. Cite `data-model.md` → `Handover report.plan_id`, `Handover report.body`, `Handover report.created_at`, with a unique key on `plan_id` _Decision: `Version1000Date20261224000003` (`000003` was free, and `000004` stays for the connectors). The table has a foreign key on `offboarding_plans` with cascade delete._
- [X] T109 [P] [US6] Create `apps/offboarding/lib/Db/Report.php` and `apps/offboarding/lib/Db/ReportMapper.php` for `Handover report`
- [X] T110 [US6] Create `apps/offboarding/lib/Report/ReportBuilder.php` that builds the counts from step results (SC-009) _Decision: `build()` reads counts only from stored step results and the retry list only from `Cutoff step.attempts`. `DeletePersonal` now also returns `bytes` (files under the marked folders), so the report can state the size of deleted personal folders._
- [X] T111 [US6] Create `apps/offboarding/lib/Report/ReportMailer.php` (`IMailer`) and `apps/offboarding/lib/Notification/ReportNotifier.php` (in-app) for the creator and the successor _Decision: `ReportNotifier` uses the subject `report_ready` on the `plan` object type. `ReportMailer` sends the counts as plain text to users with an email address. The notification link is the default personal settings link._
- [X] T112 [US6] Create `apps/offboarding/lib/Cutoff/Steps/SendReport.php` as step 9. It generates the report once from `ReportBuilder`, then sends it. It reads `Cutoff step.attempts` and `Cutoff step.result` for the retry list _Decision: the step runs last (step 9) and generates the report only when no stored row exists, so a retry resends the stored body. Each recipient is a checkpoint item, so a retry does not send twice. The creator and the successor get the report once each, or once when they are the same user._
- [X] T113 [US6] Add `GET /plans/{id}/report` to `apps/offboarding/lib/Controller/PlanController.php`, creator and successor only, with the check first _Decision: `ReportService::get()` checks `PermissionService::canViewReport()` (creator or successor only) before it reads the report. A report that has not been sent yet returns 404._
- [X] T114 [US6] Create `apps/offboarding/src/views/HandoverReport.vue` for the creator and the successor _Decision: `HandoverReport.vue` is shown on the personal page (`MyOffboarding.vue`) for completed plans where the user is the creator or the successor. No separate page or route was added._
- [ ] T115 [Deferred] PDF export at `GET /plans/{id}/report.pdf`. Start only after maintainers approve a PDF library and it is verified in a package registry (research R10, gate G-14). Otherwise the report can be printed from the browser. Not part of this change _Not done: deferred by the spec. A PDF library needs maintainer approval and registry verification first (research R10, gate G-14)._
- [ ] T116 [US6] Live validation: run quickstart.md section 7 step 8 on SQLite _Not done: needs a live Nextcloud instance and a browser session. Report counts are covered by `ReportBuilderTest` and `CutoffRunTest` on SQLite._

**Checkpoint**: The report shows counts that match the transfer.

---

## Phase 10: User Story 7 - HR system drives plans through a signed connector (Priority: P2)

**Goal**: An HR system sends signed events to a per-connector endpoint, and the plan follows. Callbacks report each status change, with retries.

**Independent Test**: Create a connector and send `leaver.created` with a valid signature. A plan with source `connector` is created with status `scheduled`. Sending the same event again is acknowledged without a second plan. Sending `leaver.cancelled` cancels the plan.

### Spike for User Story 7

- [X] T117 [US7] Spike (no code): settle research R14 (reading the raw request body without re-encoding, with a test that uses unusual whitespace) and R15 (the local-address client option through `IClientService`). Record both decisions in `research.md` before T127 and T132 _Decision: R14 and R15 are settled in research.md. The raw body is read from php://input before parsing, and local-address callbacks are allowed only for Live connectors._

### Tests for User Story 7

- [X] T118 [P] [US7] Write `apps/offboarding/tests/unit/HrConnector/SignatureVerifierTest.php`: HMAC-SHA256 over `<timestamp>.<raw body>`; a mismatch is rejected; the comparison uses `hash_equals`; a body with unusual whitespace verifies only against its raw bytes; timestamps more than 5 minutes old or ahead are rejected (FR-039)
- [X] T119 [P] [US7] Write `apps/offboarding/tests/unit/HrConnector/EmailMatcherTest.php`: one exact primary-email match resolves; zero or several matches give `unmatched` (FR-037)
- [X] T120 [P] [US7] Write `apps/offboarding/tests/unit/HrConnector/EventServiceTest.php`: a duplicate `event_id` returns 200 with no change (FR-036); a Setup connector accepts an unsigned event and the first valid signature moves it to Live (FR-040, FR-041); a Live connector rejects an unsigned or bad signature with 401 and stores nothing as processed; a paused connector refuses with 403 (FR-042); `leaver.created` creates a connector plan (FR-038); `leaver.updated` changes date and successor; `leaver.cancelled` cancels; test events are marked `is_test` (US8 scenario 3)
- [X] T121 [P] [US7] Write `apps/offboarding/tests/unit/HrConnector/CallbackServiceTest.php`: retries at 1, 5, 15 and 60 minutes, then hourly, for 24 hours in total, then `given_up` (FR-045); `last_callback_body` is cut to 2048 bytes (FR-046); the event's callback URL is used only for a Live connector (research R15); redirects are followed _Decision: redirects follow the client default (`Client.php`, `addRedirectHostCheck`). No test asserts that._
- [X] T122 [P] [US7] Write `apps/offboarding/tests/unit/Service/ConnectorServiceTest.php`: a secret rotation keeps the connector Live and the old secret is rejected afterwards (FR-042); the secret is shown once and stored encrypted (FR-043)
- [X] T123 [P] [US7] Write `apps/offboarding/tests/integration/HrConnector/HrConnectorControllerTest.php`: 202 for a new event, 200 for a duplicate, 401 for a bad signature on a Live connector, 403 for a paused connector, 422 for an unmatched email, 404 for an unknown connector, and the status poll returns the `last_callback` fields (contracts/hr-connector.md) _Decision: the integration tests run on SQLite and cover the 202, 200, 401, 403, 422 and 404 codes and the poll with no callback. A populated `last_callback` is covered in `EventServiceTest::testDescribeShowsTheLastCallbackAttempt`._

### Implementation for User Story 7

- [X] T124 [US7] Create migration `apps/offboarding/lib/Migration/Version1000Date20261224000004.php` for `oc_offboarding_connectors` (cite `data-model.md` → `HR connector.name`, `HR connector.product`, `HR connector.state`, `HR connector.secret_encrypted`, `HR connector.field_mapping`, `HR connector.default_callback_url`) and `oc_offboarding_events` (cite `data-model.md` → `HR event.event_id`, `HR event.type`, `HR event.raw_payload`, `HR event.signature_valid`, `HR event.status`, `HR event.plan_id`, `HR event.is_test`, `HR event.received_at`, `HR event.callback_url`, `HR event.callback_status`, `HR event.callback_attempts`, `HR event.callback_next_at`, `HR event.last_callback_at`, `HR event.last_callback_http_status`, `HR event.last_callback_body`), with the unique key `(connector_id, event_id)` _Decision: migration `Version1000Date20261224000004` also adds `offboarding_plans.cutoff_confirmed_by` (T136) and adds `CallbackRetryJob` to the job list._
- [X] T125 [P] [US7] Create `apps/offboarding/lib/Db/Connector.php` and `ConnectorMapper.php` for `HR connector`
- [X] T126 [P] [US7] Create `apps/offboarding/lib/Db/HrEvent.php` and `HrEventMapper.php` for `HR event`
- [X] T127 [US7] Create `apps/offboarding/lib/HrConnector/SignatureVerifier.php` (HMAC-SHA256 over the raw body, `hash_equals`, 5-minute window) using the raw-body approach decided in T117
- [X] T128 [P] [US7] Create `apps/offboarding/lib/HrConnector/EmailMatcher.php` (exact primary email across all accounts)
- [X] T129 [US7] Create `apps/offboarding/lib/Service/ConnectorService.php`: create (secret generated, returned once, stored encrypted with `ICrypto` in `HR connector.secret_encrypted`), move between Setup, Live and Paused, rotate secret (keeps Live), delete; audit each change (FR-051). Check the admin permission first _Decision: every method checks instance admin first (`canManageConnectors`). `setState` refuses Setup, so a connector cannot return to unsigned mode. Rotation keeps the state. Delete also clears the delivery log. The web and CLI front ends come in Phase 11._
- [X] T130 [US7] Create `apps/offboarding/lib/HrConnector/EventService.php`: the seven processing rules in contracts/hr-connector.md. Dedupe through the unique key on `HR event`; apply changes through `PlanService` with the same rules as manual plans (FR-038); store `HR event.callback_url` per research R15. Plans created here carry `Offboarding plan.created_by_connector` and `Offboarding plan.connector_id` _Decision: order is connector lookup, paused check, signature, parse and field checks (nothing stored), duplicate check, then store and apply in one transaction. A valid signature in Setup moves the connector to Live. A `leaver.updated` or `leaver.cancelled` with no open plan is refused (422, status `refused`). The event row is read again before its outcome is written, because a listener may have written callback fields. Plan events carry the HR event ID, so listeners can post for the right event._
- [X] T131 [US7] Make `EventService` store an `unmatched` event with no plan change when an email matches zero or several accounts (FR-037) _Decision: an unmatched event is stored with no plan ID and returns 422. A successor on `leaver.cancelled` is ignored._
- [X] T132 [US7] Create `apps/offboarding/lib/HrConnector/CallbackService.php`: POST to the callback URL with the signature headers; set `HR event.last_callback_at`, `HR event.last_callback_http_status`, `HR event.last_callback_body`, `HR event.callback_attempts`, `HR event.callback_next_at` and `HR event.callback_status`; follow redirects; give up after 24 hours (FR-044 to FR-046) _Decision: 24 hours is a fixed budget of 27 attempts (first attempt, retries at 1, 5, 15 and 60 minutes, then hourly), counted with `callback_attempts`, because no first-attempt time is stored. A new status change restarts the count and replaces an earlier pending retry. `last_callback_body` is cut on a character boundary._
- [X] T133 [US7] Create `apps/offboarding/lib/BackgroundJob/CallbackRetryJob.php` (`TimedJob`) for due callback retries and for pruning the delivery log to the newest 500 events per connector, ordered by `HR event.received_at` (FR-049) _Decision: the job runs every minute, so a retry is at most a minute late. Pruning keeps the newest 500 events per connector._
- [X] T134 [US7] Create `apps/offboarding/lib/Listener/PlanCallbackListener.php` subscribed to `PlanCreated`, `PlanUpdated`, `PlanCancelled`, `CutoffStarted`, `CutoffStepFinished` and `CutoffCompleted`. It posts a status callback for plans created by a connector (FR-044). Check that every event has a subscriber (AGENTS.md event rule) _Decision: the listener covers PlanCreated, PlanUpdated, PlanCancelled, CutoffStarted, CutoffStepFinished, CutoffCompleted and a new CutoffFailed. CutoffFailed is dispatched by `CutoffPlan::fail()`, because a failed plan is a status change (FR-044). The mount cache listener does not need CutoffStarted, CutoffStepFinished or CutoffFailed, because a failed or executing plan keeps its preview. Retry posts when the cutoff starts again (CutoffStarted)._
- [X] T135 [US7] Create `apps/offboarding/lib/Controller/HrConnectorController.php` with `POST /hr/{connectorId}/events` and `GET /hr/{connectorId}/events/{eventId}`. Mark both `#[PublicPage]` and `#[NoCSRFRequired]`, with no session. Read the raw body before any JSON parsing. Return the codes in contracts/hr-connector.md. Add the routes to `appinfo/routes.php` _Decision: the routes are in `appinfo/routes.php` as the task says, not as `#[ApiRoute]`, because these endpoints are not OCS. Both take no session. The controller reads the body first. Tests use a `RequestBody` double, because the CLI has no request body._
- [X] T136 [US7] In `apps/offboarding/lib/BackgroundJob/CutoffPlan.php`, refuse to run a plan whose connector is still in Setup unless an instance admin has confirmed the cutoff (spec assumption "Unsigned events in Setup") _Decision: a plan from a connector in Setup fails with a message until an instance admin confirms the cutoff with `POST /plans/{id}/confirm-cutoff` (web-api.md). Changing the plan clears the confirmation. After a refusal, the admin confirms and then retries the plan._
- [ ] T137 [US7] Live validation: run quickstart.md section 9 (Scenario F) with a local callback receiver _Not done: needs a live instance and a local callback receiver. Here, the controller and callback paths are covered by HrConnectorControllerTest (7 tests) and CallbackServiceTest (15 tests). The `php://input` read in the live controller is not exercised (research R14)._

**Checkpoint**: The HR connector drives plans with verified signatures, deduplication and callbacks.

---

## Phase 11: User Story 8 - Administrators configure and monitor offboarding (Priority: P3)

**Goal**: Instance admins and the Offboarding delegated section manage settings and connectors, send test events, view the delivery log, and use the command-line tools.

**Independent Test**: As a member of the Offboarding delegated section who is not an instance admin, create a connector, send a test event, view the delivery log, and retry a failed plan. Then run the same on the command line.

### Tests for User Story 8

- [X] T138 [P] [US8] Write `apps/offboarding/tests/unit/Controller/AdminControllerTest.php`: members of the Offboarding delegated section can read and change the three settings and the connectors; other users are refused; unrelated admin settings are unchanged (US8 scenario 1) _Decision: members of the Offboarding delegated section manage the settings and connectors (US8 scenario 1, FR-047, FR-048). This overrides the Phase 10 instance-admin-only rule (T129) and is recorded in research.md R16. Refusal is tested for every route, and a reflection check confirms each route carries the delegated-section gate._
- [X] T139 [P] [US8] Write `apps/offboarding/tests/integration/Controller/TestEventTest.php`: `POST /admin/connectors/{id}/test-event` goes through the same path as a real event and is marked `is_test`; the delivery log returns at most the 500 newest events (FR-049, US8 scenario 4) _Decision: the test event goes through `EventService::sendTestEvent`, the same `receive()` path, and is stored with `is_test`. The delivery log returns the 500 newest events (`ConnectorService::DELIVERY_LOG_SIZE`, the same limit the pruning job keeps)._
- [X] T140 [P] [US8] Write `apps/offboarding/tests/unit/Command/ListConnectorsTest.php`: `offboarding:connector:list` never prints the secret; `offboarding:list --output=json` prints valid JSON _Decision: the CLI calls `ConnectorService::list()` and `ConnectorFormatter`, which never include the secret. The JSON test of `offboarding:list` is in the same file, as the task asks._
- [X] T141 [P] [US8] Write `apps/offboarding/tests/unit/Service/SettingsValidationTest.php`: the default cutoff time must be `HH:MM`; the out-of-office template keeps the `<name>` and `<successor>` placeholders _Decision: validation lives in `SettingsService::update()`, which throws `SettingsValidationException` before any write._

### Implementation for User Story 8

- [X] T142 [US8] Create `apps/offboarding/lib/Settings/Admin.php` (`ISettings`, also `IDelegatedSettings` returning the three authorised config keys, following `apps/files_external/lib/Settings/Admin.php`, research R16) and `apps/offboarding/lib/Settings/AdminSection.php` (`IIconSection`). Register both, and add the `<admin>` and `<admin-section>` entries to `appinfo/info.xml` _Decision: the authorised keys are the three FR-047 keys. `offboarding_admin_groups` is not delegated (research.md R16). Registered in `info.xml` as `<admin>` and `<admin-section>`._
- [X] T143 [US8] Create `apps/offboarding/lib/Controller/AdminController.php` with the `/admin/...` routes in contracts/web-api.md. Check the permission first, and show the secret only in the create and rotate responses _Decision: nine routes as in web-api.md. Each carries `AuthorizedAdminSetting` and no `NoAdminRequired`, so the framework admits instance admins and delegated members only. Each action calls `canAdministerOffboarding()` before it reads or writes. The secret is returned by create and rotate only. A test event on a paused connector returns 403._
- [X] T144 [P] [US8] Create `apps/offboarding/lib/Command/ListConnectors.php` for `offboarding:connector:list` (contracts/cli.md), without the secret _Decision: `ListConnectors` calls `ConnectorService::list()`, which has no permission check because the CLI has no user. Table and JSON output exclude the secret. Run locally: `occ offboarding:connector:list` exits 0 on the SQLite instance with an empty list._
- [X] T145 [US8] Create `apps/offboarding/src/views/AdminSection.vue` (the three settings) and `apps/offboarding/src/components/ConnectorList.vue` (state, event URL, "Send test event", delivery log, and the warning for a connector in Setup) _Decision: `AdminSection.vue` shows the three settings and mounts `ConnectorList.vue`. The secret appears in a warning note after create or rotate, is held in component state only, and is cleared by Done. Setup connectors show a warning. Vitest covers `targetStates` (`connectors.spec.ts`). The components have no unit tests; the UI check is part of T147._
- [X] T146 [US8] Wire the admin section in `apps/offboarding/src/admin.ts`, then check that it appears in the delegated Administration settings for a non-admin group (AGENTS.md wire-up rule) _Decision: `src/admin.ts` mounts `AdminSection` into `#offboarding-admin`, the element in `templates/settings-admin.php`, which `Admin::getForm()` loads through `Util::addScript`. `vite.config.ts` already has the `offboarding.admin` entry. Verified by `tests/integration/Settings/AdminDelegationTest.php` (3 tests): the section is delegatable, a member of an authorised group sees it, and an outsider does not._
- [ ] T147 [US8] Live validation: run quickstart.md section 10 (Scenario G) on SQLite, then run the same steps through the command line _Not done: browser, desktop and mobile validation cannot be done in this environment, and the web steps of Scenario G need a live instance. Run locally on SQLite: `occ offboarding:connector:list` exits 0 with an empty list. The web steps (create, test event, delivery log, retry) were not run._

**Checkpoint**: All user stories work. Administration and the command-line tools are complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span several stories and the release gates

- [X] T148 [P] Confirm every emitted event has a subscriber that handles it: `admin_audit` accepts the offboarding audit entries; `PlanCallbackListener` covers the connector plans (AGENTS.md event rule). Document the event contract for the activity app (research R17) without implementing the provider _Decision: all seven typed events have subscribers in `Application::register()`. `PlanCallbackListener` covers every event, and `admin_audit` consumes the `CriticalActionPerformedEvent` audit entries. The event contract is in research.md R17. The activity provider is not implemented here._
- [X] T149 [P] Check that every user-facing string goes through `IL10N::t()` and that no file under `l10n/` is edited by hand _Decision: server exception messages that reach the UI now go through `IL10N::t()` (services, controllers, cutoff steps, `HandoverVersionBackend`, `ReportService`, `PersonalZipService`). Left in English: HR connector API messages (`EventService`, `HrConnectorController`, `CallbackService`), which are read by machines, and occ command help and output, which follow core occ convention. The frontend already uses `t()`. No file under `l10n/` was touched._
- [X] T150 Code sweep: remove dead code and duplicated logic, reuse existing helpers, and remove comments that narrate the process (AGENTS.md) _Decision: removed 23 unused imports in lib and tests. Replaced 11 copies of `now()` with `Util\UtcNowTrait`; `CutoffPlan` keeps its own because it reads the `QueuedJob` base property. Replaced 3 copies of the notification builder with `Notification\NewNotificationTrait`. `PlanForm.vue` reuses `requestErrorMessage()`. A scripted scan found no unused classes, methods, constants or config keys, and `canManageConnectors` is gone. Kept on purpose: the per-controller exception maps, the `last_callback` array in `EventService` and `ConnectorFormatter` (their time formats differ), and the `--output` check in two commands. The app classmap was regenerated._
- [ ] T151 [P] Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding`, then `build/autoloaderchecker.sh` _Not done: pgsql is not available here, so the pgsql run is not done. For sqlite, `autotest.sh` as shipped does not pass in this sandbox, for two environment reasons: `tests/enable_all.php` aborts at `user_ldap` (no PHP `ldap` extension), so `offboarding` is never enabled, and the data dir is a 64 MB `/dev/shm` tmpfs (two cutoff tests report no free space). With a temporary copy that uses an on-disk data dir, and an enable step that skips failing apps, `sqlite` runs 306 tests OK. `build/autoloaderchecker.sh` was not run, because it needs composer self-update or a download and there is no `composer.phar` at the root. Ran `composer dump-autoload` for `apps/offboarding/composer` instead._
- [X] T152 Audit every controller and service method: the permission check runs before any read of protected data or any write (plan gate G-7). Add a test for each gap found _Decision: every controller action enters through its guard. `AdminController` runs `canAdministerOffboarding()` first in `respond()`. Plan, personal, handover and report reads and writes come after the `PlanService`, `PreviewService`, `ReportService`, `NoteService` or `PersonalZipService` check. `reshare` checks the sharer before `updateShare()`. No gap writes or returns protected data without a check, so no code changed. Two items are for the T153 review: (a) `EventService::receive()` and `status()` check the paused state before the signature. This is deliberate and asserted by `EventServiceTest`. (b) `PersonalController::list()` reads the leaver's folder list before the leaver-only branch. Non-leavers get aggregates only, but the read also refreshes mark sizes. CLI paths (`retry` with a null actor, `offboarding:list`) skip checks because occ is a server-admin path._
- [ ] T153 [Gate] Security review of the connector and callback paths before release (spec assumptions "Unsigned events in Setup" and "Callback URLs from events"; plan gate G-13). Findings go to HackerOne, not GitHub (AGENTS.md) _Not done: human gate. Items for the review: the paused-state ordering in `EventService` and the aggregate read in `PersonalController::list` (see T152)._
- [ ] T154 [Gate] Before each slice PR is opened, check the diff size. If it nears several thousand lines, split it (gate G-4) _Not done: human gate, checked when the slice PR is opened._
- [ ] T155 [Gate] Every commit has an `Assisted-by` trailer, and the PR description discloses AI use. The contributor adds `Signed-off-by` with `git commit -s` (gate G-12) _Not done: human gate. The contributor adds `Signed-off-by` with `git commit -s`._
- [ ] T156 Record the quickstart.md section 11 checklist in each slice's PR description _Not done: the checklist is recorded in research.md (R19), and the contributor ticks it in the PR._

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T008 is a human gate and may run in parallel with everything else
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational. The MVP
- **US2 (Phase 4)**: Depends on US1 (it needs plans to exist)
- **US3a (Phase 5)**: Depends on US1 and US2 (the cutoff acts on plans and the preview)
- **US3b (Phase 6)**: Depends on US3a (it adds steps to the same runner)
- **US4 (Phase 7)**: Depends on US3a (adds the `delete_personal` step to the runner)
- **US5 (Phase 8)**: Depends on US3a (adds the `hand_over_roles` step)
- **US6 (Phase 9)**: Depends on US3a and US3b (the report counts all the steps)
- **US7 (Phase 10)**: Depends on US1 (uses the plan service); callbacks depend on the events in Phase 2
- **US8 (Phase 11)**: Depends on US7 (the admin views the connectors) and US3a (the retry command)
- **Polish (Phase 12)**: After all wanted stories

### Within Each Story

- Spike tasks come first and record a decision in `research.md`
- Tests come before the implementation they test
- Models and mappers come before services; services before controllers and commands
- The live validation task comes last in each phase

### Parallel Opportunities

- Setup: T002 to T006 in parallel
- Foundational: T010 to T018 in parallel, since they touch separate files
- Each story's test tasks in parallel. Implementation tasks marked `[P]` in parallel when they touch separate files
- US7's entities (T125, T126) and matchers (T128) run in parallel with the controllers that depend on them
- Stories US4, US5 and US7 can be built in parallel by different people once Phase 5 is merged, since they touch separate step classes and tables. Phase 9 (US6) waits for US4 and US5 only if the report must list their counts

### Implementation Strategy

**MVP first (User Story 1 only)**: Phases 1 to 3. This gives plans with notifications and the "My offboarding" page, and needs no cutoff.

**Incremental delivery**: Add US2 (preview), then US3a and US3b (cutoff). Stop there for the first release if the design partners only need files moved. Then US4, US5, US6 and US7, and US8 last. Each phase is its own PR, following the slices in plan.md.

---

## Completion report

- Task count: 156 (Setup 8, Foundational 12, US1 17, US2 15, US3a 20, US3b 10, US4 18, US5 4, US6 12, US7 21, US8 10, Polish 9). Counts are from the ID ranges above
- Story breakdown: US1 T021–T037, US2 T038–T052, US3a T053–T072, US3b T073–T082, US4 T083–T100, US5 T101–T104, US6 T105–T116, US7 T117–T137, US8 T138–T147
- Parallel opportunities: listed in Dependencies & Execution Order
- Independent test per story: listed at the top of each phase
- Suggested MVP scope: Phases 1 to 3 (US1)
- Format validation: all 156 task lines match the checklist format, IDs run T001 to T156 without gaps, and every constrained field in data-model.md has a `Entity.field` citation in at least one task (checked by script)
