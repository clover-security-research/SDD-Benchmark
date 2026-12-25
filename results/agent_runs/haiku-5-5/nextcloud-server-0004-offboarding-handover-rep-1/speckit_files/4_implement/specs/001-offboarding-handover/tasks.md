# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but AGENTS.md requires unit tests for every logic change and a regression test for every fix, so each story writes its tests before its implementation. Test tasks are marked `[P]` only when they touch different files.

**Organization**: Tasks are grouped by user story (spec priority order). Each story maps to a PR from the plan's delivery plan; the PR is named in each phase header.

**Constrained fields**: Each task that implements a constrained field cites it as `data-model.md`: `Entity.field`, where `Entity` is the entity heading in data-model.md (for example `Offboarding plan.status`).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US9, from spec.md
- Spike tasks (`Spike S-n`) verify an assumption on a running instance and record the result in `research.md`. A failed spike stops the PR it gates; it does not get silently worked around.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the app skeleton that every later phase builds in.

- [X] T001 Create app metadata `apps/offboarding/appinfo/info.xml` (app id `offboarding`, dependencies, no jobs or commands yet) and an empty route file `apps/offboarding/appinfo/routes.php`, with SPDX headers
- [X] T002 Create bootstrap class `apps/offboarding/lib/AppInfo/Application.php` (namespace `OCA\Offboarding\AppInfo`) with SPDX header
- [X] T003 [P] Create the frontend entry point `apps/offboarding/src/main.ts` and build configuration, following the build setup of `apps/files_reminders` (read its config first and reuse it)
- [X] T004 [P] Create test folders `apps/offboarding/tests/Unit` and `apps/offboarding/tests/Integration` with bootstrap files matching `apps/files_reminders/tests`
- [ ] T005 Run `build/autoloaderchecker.sh` after the PHP files above exist (AGENTS.md rule for new PHP files)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan storage, the state machine and the permission policy. Every user story reads or changes plans, so this phase must finish first.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create migration `apps/offboarding/lib/Migration/Version1000Date20261224000000.php` for table `oc_offboarding_plans` with the indexes in `data-model.md`: unique on `open_leaver_uid`, `(status, cutoff_at)`, and `successor_uid`. Cite `data-model.md`: `Offboarding plan.open_leaver_uid`, `Offboarding plan.status`, `Offboarding plan.source_type`, `Offboarding plan.message`
- [X] T007 [P] Create entity `apps/offboarding/lib/Db/Plan.php` and mapper `apps/offboarding/lib/Db/PlanMapper.php` with lookups for the open plan of a leaver, the plans visible to a user (leaver, successor, creator), and plans in `scheduled` or `in_handover`. Cite `data-model.md`: `Offboarding plan.leaver_uid`, `Offboarding plan.successor_uid`, `Offboarding plan.created_by`
- [X] T008 [P] Write unit test `apps/offboarding/tests/Unit/Service/PlanStateMachineTest.php` covering every allowed and every refused status transition in `data-model.md`: `Offboarding plan.status`
- [X] T009 Create `apps/offboarding/lib/Service/PlanStateMachine.php` that allows only the transitions listed in `data-model.md`: `Offboarding plan.status` and refuses all others
- [X] T010 [P] Write unit test `apps/offboarding/tests/Unit/Policy/PlanPolicyTest.php`: instance admin, offboarding admin, delegated user admin (non-admin leaver), team lead via `ISubAdmin::isUserAccessible`, the team-lead toggle off, the visibility rules of FR-009, and denial for everyone else. Each check must run before any mutation is possible
- [X] T011 Create `apps/offboarding/lib/Policy/PlanPolicy.php` with `canStart`, `canEdit`, `canCancel`, `canView` and `canRetry`, following research R-16 and FR-008, FR-009 and FR-014
- [X] T012 [P] Write unit test `apps/offboarding/tests/Unit/Service/SettingsServiceTest.php` for the defaults (`team_leads_can_start` true, `default_cutoff_time` 18:00, the out-of-office template placeholders) and for values read back from app config
- [X] T013 Create `apps/offboarding/lib/Service/SettingsService.php` reading the three settings from `IAppConfig`, with the defaults from `contracts/internal-api.md` (Settings section)
- [X] T014 Register the base OCS route prefix `apps/offboarding/api/v1` in `apps/offboarding/appinfo/routes.php` and the service bindings in `apps/offboarding/lib/AppInfo/Application.php`

**Checkpoint**: Plan storage, the state machine, the policy and the settings exist. User story work can start.

---

## Phase 3: User Story 1 - Team lead starts an offboarding plan (Priority: P1) 🎯 MVP

**PR**: PR1 (app skeleton, plan model, manual plans, notifications, successor picker)

**Goal**: A team lead (or admin) saves a plan with leaver, successor and last working day. The plan is `scheduled` (or marked for cutoff if the date is today or earlier). The leaver and successor are notified.

**Independent Test**: As a team lead of *Sales-North*, start a plan for an enabled member with a successor and a future last working day. The plan is saved, the leaver and successor are notified, and the plan shows the right status and dates. A second save for the same leaver updates the open plan.

### Gate

- [ ] T015 [US1] Spike S-9 (activity part): confirm the activity API is available to a bundled app on this checkout, and record the result under R-11 in `specs/001-offboarding-handover/research.md`. Stop PR1 if it is not available and record the fallback

### Tests for User Story 1 ⚠️ (write first, ensure they fail)

- [X] T016 [P] [US1] Write unit test `apps/offboarding/tests/Unit/Service/PlanServiceTest.php`: a new plan is `scheduled` with cutoff 18:00 instance time on the last working day; a second start for the same leaver updates the open plan (FR-004); a disabled or missing successor and a successor equal to the leaver are refused with `409` (FR-007); a last working day of today or earlier sets `cutoff_at` to now (FR-005)
- [X] T017 [P] [US1] Write unit test `apps/offboarding/tests/Unit/Service/CutoffCalculatorTest.php` for the default cutoff in the configured time zone, including a day around a DST change, and for the immediate cutoff rule
- [X] T018 [P] [US1] Write unit test `apps/offboarding/tests/Unit/Controller/PlansControllerTest.php`: `403` for a caller the policy refuses, with no plan written; `201` on create and `200` on update; `409` on PATCH when status is `executing`, `completed`, `cancelled` or `failed`; `409` on cancel after cutoff started; the policy check runs before the write
- [X] T019 [P] [US1] Write integration test `apps/offboarding/tests/Integration/Db/PlanMapperTest.php`: a second open plan for the same leaver is rejected by the unique index on `open_leaver_uid`, and a `completed` or `cancelled` plan releases it (`data-model.md`: `Offboarding plan.open_leaver_uid`)
- [X] T020 [P] [US1] Write unit test `apps/offboarding/tests/Unit/Notification/PlanNotifierTest.php`: the leaver gets the notification with the optional message (FR-066); the successor is notified when named; the previous successor and the new successor are notified when replaced (FR-067)
- [X] T021 [P] [US1] Write unit test `apps/offboarding/tests/Unit/Service/SuccessorCandidatesTest.php`: lists enabled accounts only, puts the caller first as "Me", and excludes the leaver (User Story 1, AS 4)
- [X] T022 [P] [US1] Write Vitest test `apps/offboarding/src/components/__tests__/SuccessorPicker.spec.ts` for the same picker behaviour (Me first, leaver excluded, disabled accounts not offered)

### Implementation for User Story 1

- [X] T023 [US1] Create `apps/offboarding/lib/Service/CutoffCalculator.php`: default cutoff at 18:00 on the last working day in the instance time zone; `cutoff_at` equal to the save time when the last working day is today or earlier. Cite `data-model.md`: `Offboarding plan.cutoff_at`, `Offboarding plan.cutoff_timezone`
- [X] T024 [US1] Create `apps/offboarding/lib/Service/PlanService.php` with start and update (upsert of the open plan), successor validation (`data-model.md`: `Offboarding plan.successor_uid`), status `scheduled` or immediate cutoff, and the message (`data-model.md`: `Offboarding plan.message`). Call `PlanPolicy` before any write
- [X] T025 [US1] Add cancel and update-after-save rules to `apps/offboarding/lib/Service/PlanService.php`: edits to `successor_uid`, `last_working_day` and `cutoff_at` only while status is `scheduled` or `in_handover`; cancel only in the same states; both go through `PlanStateMachine`
- [X] T026 [US1] Create `apps/offboarding/lib/Service/SuccessorCandidates.php` returning enabled accounts, the caller first, the leaver excluded
- [X] T027 [US1] Create `apps/offboarding/lib/Controller/PlansController.php` with `GET /plans` (visibility per FR-009; the `note` text and folder names never appear), `POST /plans` (`201`/`200`), `PATCH /plans/{id}`, `POST /plans/{id}/cancel`, and `GET /successor-candidates`. Map statuses as in `contracts/internal-api.md`
- [X] T028 [US1] Add `GET /successor-candidates` to `specs/001-offboarding-handover/contracts/internal-api.md`, because the successor picker needs it and the contract does not list it yet
- [X] T029 [US1] Create `apps/offboarding/lib/Notification/Notifier.php` implementing `OCP\Notification\INotifier` for plan saved (leaver), successor named, and successor replaced (previous and new successor). Register the notification types in `apps/offboarding/appinfo/info.xml` if required by the server
- [X] T030 [US1] Create `apps/offboarding/lib/Mail/PlanMailer.php` sending the leaver's email with the optional team-lead message through `OCP\Mail\IMailer` and `IEMailTemplate` (FR-066)
- [X] T031 [US1] Create the activity entries for the leaver (plan created or changed) and the successor (named) in `apps/offboarding/lib/Activity/` (FR-063), using the API confirmed by the S-9 gate
- [X] T032 [US1] Create `apps/offboarding/src/components/SuccessorPicker.vue` calling `GET /successor-candidates`, with the caller shown first as "Me"
- [X] T033 [US1] Create `apps/offboarding/src/components/PlanForm.vue` for the team lead: leaver, successor, last working day, optional message; saves with `POST /plans` or `PATCH /plans/{id}`
- [X] T034 [US1] Create `apps/offboarding/src/components/PlanList.vue` listing visible plans with status, dates, cutoff time zone and the personal-folder count placeholder field returned by `GET /plans` (`personal_folders`)
- [X] T035 [US1] Create `apps/offboarding/src/views/MyOffboarding.vue` and register the personal settings section in `apps/offboarding/lib/Settings/Personal.php` (leaver sees date, successor and status)
- [X] T036 [US1] Add a listener for each new frontend plan event in `PlanList.vue` and `MyOffboarding.vue`, so both components update when a plan is saved or cancelled (AGENTS.md event rule)

**Checkpoint**: A team lead can start, update and cancel a manual plan. Notifications and the successor picker work. This is the PR1 scope.

---

## Phase 4: User Story 2 - Successor previews the leaver's work before the last day (Priority: P1)

**PR**: PR2 (read-only handover preview mount)

**Goal**: From the moment a plan is saved, the successor sees a read-only *Handover from <leaver>* folder in the root of their Files, over web, desktop, mobile and WebDAV.

**Independent Test**: Save a plan naming a successor. Log in as the successor and open Files. The folder appears and shows the leaver's current files. Rename, move, edit and delete are refused. A change by the leaver shows in the preview without a sync step.

### Gate

- [ ] T037 [US2] Spike S-5: check whether a read-only mount can be shared from, and whether deleted files and versions are listed through a mount that is not the owner's own. Record the result under R-08 in `specs/001-offboarding-handover/research.md`. If deleted files or versions cannot be served, record the dedicated read path that is needed before PR2 opens

### Tests for User Story 2 ⚠️ (write first, ensure they fail)

- [ ] T038 [P] [US2] Write unit test `apps/offboarding/tests/Unit/Files/ReadOnlyStorageWrapperTest.php`: write, rename, move, delete and create-folder are refused; reads pass through; share permissions are capped at read (FR-017, FR-018)
- [ ] T039 [P] [US2] Write unit test `apps/offboarding/tests/Unit/Files/PreviewMountProviderTest.php`: the mount exists only for the successor of a plan in `scheduled` or `in_handover`; other users get no mount; the mount is gone once the plan is `executing` (FR-021); a second leaver with the same display name gets the account name in the folder title (Edge Cases)
- [ ] T040 [P] [US2] Write unit test `apps/offboarding/tests/Unit/Service/PreviewMountRefresherTest.php`: the mount cache is refreshed for the leaver and the successor on save, on cancel and on successor change; the previous successor loses the mount and the new one gains it (User Story 2, AS 6)
- [ ] T041 [P] [US2] Write integration test `apps/offboarding/tests/Integration/Files/PreviewIntegrationTest.php`: the folder appears in the successor's root listing (WebDAV included); a file the leaver changes after save shows its current version (FR-016, SC-002); rename and delete are refused for the successor; a share from the preview is read-only and visible to the recipient

### Implementation for User Story 2

- [ ] T042 [US2] Create `apps/offboarding/lib/Files/ReadOnlyStorageWrapper.php` as a permission mask over the leaver's home storage (R-08, FR-017), with reads unchanged and writes refused
- [ ] T043 [US2] Create `apps/offboarding/lib/Files/PreviewMountProvider.php` implementing `OCP\Files\Config\IMountProvider`: mounts the leaver's home storage at `Handover from <leaver name>` in the successor's root through `ReadOnlyStorageWrapper`, for plans where `Offboarding plan.successor_uid` is the user and status is `scheduled` or `in_handover`
- [ ] T044 [US2] Register `PreviewMountProvider` with `OCP\Files\Config\IMountProviderCollection` in `apps/offboarding/lib/AppInfo/Application.php`
- [ ] T045 [US2] Create `apps/offboarding/lib/Service/PreviewMountRefresher.php` clearing the mount cache for the leaver and successor, and call it from `PlanService` on save, cancel and successor change
- [ ] T046 [US2] Enforce that shares created from the preview are read-only (FR-018) in `apps/offboarding/lib/Files/ReadOnlyStorageWrapper.php`, and cover it with the test above
- [ ] T047 [US2] Verify in the Files UI that write actions are hidden or refused on the preview mount, and that the standard share dialog works there; record the result in `specs/001-offboarding-handover/quickstart.md`

**Checkpoint**: The successor sees the live preview and cannot change it. This is the PR2 scope.

---

## Phase 5: User Story 3 - Cutoff disables the leaver and hands over files and shares (Priority: P1)

**PR**: PR3 (cutoff job and runner, steps 1, 3 and 4 here; steps 5 to 8 in US5 and US6)

**Goal**: At cutoff the leaver's account is disabled and signed out, files move to the successor, and shares and public links keep working. Each step is recorded; a failed step stops the run, and retry resumes at that step.

**Independent Test**: Create a leaver with files, a public link and a user share, and a plan naming a successor with cutoff in the past. Run cutoff. The leaver cannot log in, the files appear under *Handover from Ben (<date>)* for the successor, and the public link and user share still resolve.

### Gate

- [ ] T048 [US3] Spike S-1: confirm `OwnershipTransferService::transfer()` with `move: true` keeps file IDs for moved items and record what happens to versions, under R-05 in `specs/001-offboarding-handover/research.md`
- [ ] T049 [US3] Spike S-2: confirm `IManager::updateShare()` changes the owner for user, group, email, federated and public-link shares, and record any provider that needs a separate path under R-06 in `specs/001-offboarding-handover/research.md`
- [ ] T050 [US3] Spike S-3: confirm the order of `IProvider::invalidateTokensOfUser()` and `RemoteWipe::markAllTokensForWipe()` so a wipe is not lost, and record the chosen order under R-04 in `specs/001-offboarding-handover/research.md`

### Tests for User Story 3 ⚠️ (write first, ensure they fail)

- [ ] T051 [P] [US3] Write integration test `apps/offboarding/tests/Integration/Cutoff/PlanClaimTest.php`: two claims on the same due plan, only one succeeds; a plan already in `executing` is not claimed (R-02, `data-model.md`: `Offboarding plan.status`)
- [ ] T052 [P] [US3] Write unit test `apps/offboarding/tests/Unit/BackgroundJob/CutoffJobTest.php`: only plans with `cutoff_at` in the past are run; the job interval is 300 seconds (FR-029); one failing plan does not stop the others
- [ ] T053 [P] [US3] Write unit test `apps/offboarding/tests/Unit/Cutoff/CutoffRunnerTest.php`: steps run in FR-026 order; each step writes a `Cutoff step run` row; a failure sets `failed_step` and `failed_reason` and stops the run; retry starts at the failed step; `done` and `skipped` steps are not run again (FR-027, FR-028)
- [ ] T054 [P] [US3] Write unit test `apps/offboarding/tests/Unit/Cutoff/DisableAccountStepTest.php`: the account is disabled, tokens are revoked, wipe requests are marked in the order chosen by S-3, and a leaver already disabled by an admin is not an error (Edge Cases)
- [ ] T055 [P] [US3] Write unit test `apps/offboarding/tests/Unit/Cutoff/TransferFilesStepTest.php`: the target folder is `Handover from <leaver> (<cutoff date>)`; a numeric suffix is added when the name exists; external storage is not moved; `transfer_target` is stored and reused on retry (FR-032)
- [ ] T056 [P] [US3] Write unit test `apps/offboarding/tests/Unit/Cutoff/RecreateSharesStepTest.php`: a public link keeps its token, permissions, password and expiry (FR-030, SC-005); a share from the leaver to the successor is not created and is listed as skipped (FR-031); a repeated run creates no duplicate (FR-028)
- [ ] T057 [P] [US3] Write unit test `apps/offboarding/tests/Unit/Service/CutoffRetryTest.php`: retry is refused for non-admins by the policy; `202` when the plan is `failed`; `409` when it is not; completed steps are not repeated
- [ ] T058 [P] [US3] Write unit test `apps/offboarding/tests/Unit/Cutoff/SuccessorUnavailableTest.php`: a disabled or missing successor blocks the start, the plan stays in its state, and the creator and instance admins are notified (Edge Cases, `Offboarding plan.successor_uid`)
- [ ] T059 [P] [US3] Write integration test `apps/offboarding/tests/Integration/Cutoff/CutoffIntegrationTest.php` for the US3 independent test: login refused for the leaver, files under the handover folder, public link and user share resolve, preview removed

### Implementation for User Story 3

- [ ] T060 [US3] Create migration `apps/offboarding/lib/Migration/Version1000Date20261224000001.php` for table `oc_offboarding_steps` with unique `(plan_id, step)`. Cite `data-model.md`: `Cutoff step run.step`, `Cutoff step run.status`, `Cutoff step run.result`, `Cutoff step run.error`
- [ ] T061 [P] [US3] Create entity `apps/offboarding/lib/Db/CutoffStep.php` and mapper `apps/offboarding/lib/Db/CutoffStepMapper.php`, with `attempts` incremented on each run (`data-model.md`: `Cutoff step run.attempts`)
- [ ] T062 [US3] Add the atomic claim to `apps/offboarding/lib/Db/PlanMapper.php`: `UPDATE ... SET status = 'executing' WHERE id = ? AND status IN ('scheduled', 'in_handover')`, returning whether the row changed (R-02). Cite `data-model.md`: `Offboarding plan.status`
- [ ] T063 [US3] Create `apps/offboarding/lib/BackgroundJob/CutoffJob.php` extending `OCP\BackgroundJob\TimedJob` with a 300-second interval, and register it in `apps/offboarding/appinfo/info.xml`
- [ ] T064 [US3] Create `apps/offboarding/lib/Cutoff/CutoffStep.php` (interface) and `apps/offboarding/lib/Cutoff/CutoffRunner.php` that runs the registered steps in FR-026 order, records each step, sets `failed_step` and `failed_reason` (`data-model.md`: `Offboarding plan.failed_step`, `Offboarding plan.failed_reason`), and resumes from the failed step on retry
- [ ] T065 [US3] Create `apps/offboarding/lib/Cutoff/DisableAccountStep.php` (step 1): `IUser::setEnabled(false)`, `IProvider::invalidateTokensOfUser`, and remote-wipe marking, in the order decided by S-3
- [ ] T066 [US3] Add an optional target folder name parameter to `apps/files/lib/Service/OwnershipTransferService.php`, with the default unchanged; extend `apps/files/tests/Service/OwnershipTransferServiceTest.php` with a regression test that the default name is still `Transferred from ...` (R-05)
- [ ] T067 [US3] Create `apps/offboarding/lib/Cutoff/TransferFilesStep.php` (step 3) calling `OwnershipTransferService` with `move: true`, `includeExternalStorage: false` and the handover folder name; store `transfer_target` on `Offboarding plan`
- [ ] T068 [US3] Create `apps/offboarding/lib/Cutoff/RecreateSharesStep.php` (step 4) using `IManager::updateShare()` to change the owner and keep ID, token and permissions; skip and list shares to the successor (FR-031). A provider that fails S-2 fails this step, not the link
- [ ] T069 [US3] Add the successor-unavailable guard to `apps/offboarding/lib/BackgroundJob/CutoffJob.php`: skip such plans, notify the creator and instance admins (`Offboarding plan.successor_uid`)
- [ ] T070 [US3] Make the cutoff start in `CutoffJob` set `executed_at`, move the plan to `executing` through `PlanStateMachine`, and refresh the mounts so the preview disappears (FR-021, via `PreviewMountRefresher`)
- [ ] T071 [US3] Add `POST /plans/{id}/retry` to `apps/offboarding/lib/Controller/PlansController.php` (`202`, `403`, `409`) and resume through `CutoffRunner`
- [ ] T072 [US3] Register steps 1, 3 and 4 in order in `apps/offboarding/lib/AppInfo/Application.php`
- [ ] T073 [US3] Store `failed_reason` for each failure, truncated to the `data-model.md` limit (`Offboarding plan.failed_reason`)
- [ ] T074 [US3] Create `apps/offboarding/src/components/PlanRetry.vue` showing the failed step and a retry button for instance and offboarding admins in `PlanList.vue`

**Checkpoint**: Cutoff disables the leaver, moves files and recreates shares, with per-step records and retry. This is the PR3 core scope.

---

## Phase 6: User Story 4 - Leaver marks personal folders and prepares notes (Priority: P2)

**PR**: PR4 (personal folders, notes, deletion step, preview filter, Files actions and sidebar)

**Goal**: The leaver marks private folders as Personal, writes notes on folders, and downloads them as one ZIP. Personal folders are deleted permanently at cutoff, without trash and without versions.

**Independent Test**: As the leaver, mark a folder and a nested folder as Personal, add a note to another folder, download the ZIP, and run cutoff. The personal folders are gone from the leaver's account and from the successor's files, trash and versions. The note appears in the successor's preview.

### Gate

- [ ] T075 [US4] Spike S-4: find a permanent-delete path that removes the trash entry and the versions and still fires file events; record the chosen option (a) or (b) under R-09 in `specs/001-offboarding-handover/research.md`. Option (b) needs a maintainer decision and is recorded as such
- [ ] T076 [US4] Spike S-8: confirm the Files sidebar tab registration API and the Files action API for a bundled app; record under R-17 in `specs/001-offboarding-handover/research.md`

### Tests for User Story 4 ⚠️ (write first, ensure they fail)

- [ ] T077 [P] [US4] Write unit test `apps/offboarding/tests/Unit/Service/PersonalFolderServiceTest.php`: only the leaver can mark or unmark (FR-011); marking is refused after cutoff started; a nested mark is allowed; marking a shared folder returns `shared: true` (Edge Cases)
- [ ] T078 [P] [US4] Write unit test `apps/offboarding/tests/Unit/Service/NoteServiceTest.php`: only the leaver writes notes; a note on a Personal folder is refused (FR-025); text over the `data-model.md` limit is refused; `409` after cutoff started; marks and notes are discarded on cancel
- [ ] T079 [P] [US4] Write unit test `apps/offboarding/tests/Unit/Service/PersonalSummaryTest.php`: other viewers (team lead, offboarding admin, successor) get only count and total size (FR-010); note text is returned only to the leaver and the successor (`Handover note` visibility, User Story 4, AS 8)
- [ ] T080 [P] [US4] Write unit test `apps/offboarding/tests/Unit/Service/PersonalArchiveBuilderTest.php`: one ZIP with all marked folders and their current content; only the leaver; refused after cutoff started (FR-024)
- [ ] T081 [P] [US4] Write unit test `apps/offboarding/tests/Unit/Cutoff/DeletePersonalFoldersStepTest.php`: no trash entry, no retained versions (FR-023); a nested folder goes with its marked parent; a folder inside an unmarked parent is handed over with that parent (User Story 4, AS 3)
- [ ] T082 [P] [US4] Write unit test `apps/offboarding/tests/Unit/Files/PersonalFilterStorageWrapperTest.php`: marked folders, their deleted files and their versions are hidden from the preview (FR-020)
- [ ] T083 [P] [US4] Write unit test `apps/offboarding/tests/Unit/BackgroundJob/ReminderJobTest.php`: the reminder is sent once, 3 days before cutoff, tracked by `reminder_sent_at` (FR-024, `data-model.md`: `Offboarding plan.reminder_sent_at`)
- [ ] T084 [P] [US4] Write integration test `apps/offboarding/tests/Integration/Personal/PersonalFoldersIntegrationTest.php` for the US4 independent test

### Implementation for User Story 4

- [ ] T085 [US4] Create migration `apps/offboarding/lib/Migration/Version1000Date20261224000002.php` for tables `oc_offboarding_personal_marks` (unique `(plan_id, file_id)`) and `oc_offboarding_notes` (unique `(plan_id, file_id)`). Cite `data-model.md`: `Personal folder mark.file_id`, `Personal folder mark.marked_at`, `Handover note.text`, `Handover note.file_id`
- [ ] T086 [P] [US4] Create entities and mappers `apps/offboarding/lib/Db/PersonalMark.php`, `apps/offboarding/lib/Db/PersonalMarkMapper.php`, `apps/offboarding/lib/Db/Note.php` and `apps/offboarding/lib/Db/NoteMapper.php`
- [ ] T087 [US4] Create `apps/offboarding/lib/Service/PersonalFolderService.php` for mark, unmark, list and the count and total-size summary, with the shared-folder warning
- [ ] T088 [US4] Create `apps/offboarding/lib/Service/NoteService.php` for note write, read and delete, enforcing the leaver-only and no-Personal-folder rules (`Handover note.text`, `Handover note.file_id`)
- [ ] T089 [US4] Create `apps/offboarding/lib/Service/PersonalArchiveBuilder.php` producing one ZIP of all marked folders with their current content; pick the ZIP writer after checking it is available in the server
- [ ] T090 [US4] Create `apps/offboarding/lib/Controller/PersonalController.php` with `GET /plans/{id}/personal`, `PUT` and `DELETE /plans/{id}/personal/{fileId}`, and `GET /plans/{id}/personal/archive` (contracts/internal-api.md)
- [ ] T091 [US4] Create `apps/offboarding/lib/Controller/NotesController.php` with `PUT`, `GET` and `DELETE /plans/{id}/notes/{fileId}` (contracts/internal-api.md)
- [ ] T092 [US4] Create `apps/offboarding/lib/Cutoff/DeletePersonalFoldersStep.php` (step 2) using the path chosen by S-4; register it before the transfer step in `apps/offboarding/lib/AppInfo/Application.php`
- [ ] T093 [US4] Create `apps/offboarding/lib/Files/PersonalFilterStorageWrapper.php` and add it to `PreviewMountProvider` so Personal items are hidden from the successor (FR-020)
- [ ] T094 [US4] Update `PlanService` cancel so it discards personal marks and notes (`Personal folder mark`, `Handover note`, Edge Cases)
- [ ] T095 [US4] Create `apps/offboarding/lib/BackgroundJob/ReminderJob.php` and register it in `apps/offboarding/appinfo/info.xml`; send the leaver the reminder with a notification and mail
- [ ] T096 [US4] Create `apps/offboarding/src/files/personalActions.ts` for Mark as Personal, unmark and Download personal folders, in the Files list, grid and mobile action menus, with the shared-folder warning
- [ ] T097 [US4] Create `apps/offboarding/src/files/NotesSidebarTab.vue` registered through the sidebar API confirmed by S-8, shown in the preview and in the leaver's own files
- [ ] T098 [US4] Extend `apps/offboarding/src/views/MyOffboarding.vue` with the leaver's personal folder list; other viewers see only count and total size

**Checkpoint**: Personal folders and notes work end to end and are excluded from the handover. This is the PR4 scope.

---

## Phase 7: User Story 5 - Sharers keep control of incoming shares (Priority: P2)

**PR**: PR3 (incoming shares, step 5)

**Goal**: Incoming shares from members of a shared group move to the successor. Shares from anyone else stay with the disabled account, and the sharer gets a *Re-share with successor* notification.

**Independent Test**: Give the leaver one file from a group member and one from an outside user. Run cutoff. The group member's share belongs to the successor. The outside sharer gets the notification, and clicking it creates a share to the successor.

### Tests for User Story 5 ⚠️ (write first, ensure they fail)

- [ ] T099 [P] [US5] Write unit test `apps/offboarding/tests/Unit/Cutoff/IncomingSharesStepTest.php`: a share from a sharer in one of the leaver's groups creates a share to the successor and removes the leaver's share (FR-033); a share from an outside sharer is kept and triggers the notification; a repeated run creates no duplicate
- [ ] T100 [P] [US5] Write unit test `apps/offboarding/tests/Unit/Notification/ReshareNotificationTest.php`: the notification stays until acted on or dismissed (User Story 5, AS 4); the action creates one share of the same item to the successor (AS 3)

### Implementation for User Story 5

- [ ] T101 [US5] Create `apps/offboarding/lib/Cutoff/IncomingSharesStep.php` (step 5) using `IManager::getSharedWith`, `IGroupManager::getUserGroupIds` and `IManager::deleteShare`, creating the successor's share before removing the leaver's
- [ ] T102 [US5] Add the *Re-share with successor* notification type and its action to `apps/offboarding/lib/Notification/Notifier.php`
- [ ] T103 [US5] Create `apps/offboarding/lib/Controller/ReshareController.php` with `POST /shares/{shareId}/reshare`, allowed only to the original sharer, and add the route to `specs/001-offboarding-handover/contracts/internal-api.md`
- [ ] T104 [US5] Register step 5 in `apps/offboarding/lib/AppInfo/Application.php` after step 4

---

## Phase 8: User Story 6 - Role handover, out-of-office reply and handover report (Priority: P2)

**PR**: PR3 (roles, out-of-office, report with PDF)

**Goal**: The successor joins the leaver's groups (not `admin`) and takes over group-admin roles. The leaver gets an out-of-office reply with no end date. The creator and successor receive the handover report, downloadable as PDF.

**Independent Test**: Give the leaver two groups, one administered. Run cutoff. The successor has both memberships and the admin role. The out-of-office reply names the successor. The creator and successor get the report with correct counts.

### Gate

- [ ] T105 [US6] Spike S-6: confirm `OCA\DAV\Service\AbsenceService` accepts an absence with no end date and fills the template placeholders; record under R-10 in `specs/001-offboarding-handover/research.md`
- [ ] T106 [US6] Spike S-7: confirm the chosen PDF library (`dompdf/dompdf` or `tecnickcom/tcpdf`) on Packagist, with its license and maintenance status; record under R-12 in `specs/001-offboarding-handover/research.md`

### Tests for User Story 6 ⚠️ (write first, ensure they fail)

- [ ] T107 [P] [US6] Write unit test `apps/offboarding/tests/Unit/Cutoff/HandoverRolesStepTest.php`: the successor joins every leaver group except `admin` (FR-034, FR-036); `admin` is recorded as not handed over; group-admin roles are created once (FR-035); the leaver keeps membership and roles (FR-037)
- [ ] T108 [P] [US6] Write unit test `apps/offboarding/tests/Unit/Cutoff/OutOfOfficeStepTest.php`: the absence has no end date and names the successor (FR-038); the organisation falls back to the instance name (Assumptions); the step is `skipped` with a reason, not `failed`, when `dav` or the capability is missing
- [ ] T109 [P] [US6] Write unit test `apps/offboarding/tests/Unit/Report/ReportBuilderTest.php`: the report states files moved (count and size), shares re-created, shares skipped, incoming shares handled, groups and roles handed over, personal folders deleted (count and size), and every retried step (FR-040)
- [ ] T110 [P] [US6] Write unit test `apps/offboarding/tests/Unit/Report/ReportRecipientsTest.php`: a user-created plan notifies the creator and the successor; a connector-created plan notifies the successor and all offboarding admins (FR-039)
- [ ] T111 [P] [US6] Write unit test `apps/offboarding/tests/Unit/Report/ReportPdfRendererTest.php` checking that the PDF is produced and contains the report counts

### Implementation for User Story 6

- [ ] T112 [US6] Create `apps/offboarding/lib/Cutoff/HandoverRolesStep.php` (step 6) using `IGroup::inGroup` and `IGroup::addUser`, and `ISubAdmin::getSubAdminsGroups` and `ISubAdmin::createSubAdmin` (R-10)
- [ ] T113 [US6] Create `apps/offboarding/lib/Cutoff/OutOfOfficeStep.php` (step 7) calling `OCA\DAV\Service\AbsenceService` through DI, guarded by `IAppManager::isEnabledForUser('dav')`, with `skipped` and a reason when unavailable (R-10)
- [ ] T114 [US6] Create `apps/offboarding/lib/Report/ReportBuilder.php` assembling the report from the `Cutoff step run.result` values (`data-model.md`: Derived views, Handover report)
- [ ] T115 [US6] Create `apps/offboarding/lib/Cutoff/ReportStep.php` (step 8) that sends the report by in-app notification and email, selects recipients per FR-039, and sets `report_sent_at` (`Offboarding plan.report_sent_at`)
- [ ] T116 [US6] Add the PDF library as a Composer dependency in `apps/offboarding/composer.json`, chosen by S-7, and create `apps/offboarding/lib/Report/ReportPdfRenderer.php` with a template in `apps/offboarding/templates/report.php`
- [ ] T117 [US6] Create `apps/offboarding/lib/Controller/ReportController.php` with `GET /plans/{id}/report.pdf` and add the route to `specs/001-offboarding-handover/contracts/internal-api.md`
- [ ] T118 [US6] Create the successor's activity entry when cutoff completes in `apps/offboarding/lib/Activity/` (FR-063)
- [ ] T119 [US6] Register steps 6, 7 and 8 in order in `apps/offboarding/lib/AppInfo/Application.php`
- [ ] T120 [US6] Create `apps/offboarding/src/components/ReportDownload.vue` and show it in `PlanList.vue` for completed plans

**Checkpoint**: The full P1 and P2 cutoff runs, including roles, out-of-office and the report. This completes the PR3 scope.

---

## Phase 9: User Story 7 - HR system creates, moves and cancels plans (Priority: P2)

**PR**: PR5a (connector and event storage, signed events, event processing)

**Goal**: A signed HR event creates, moves or cancels a plan with the same rules as a manual plan, labelled *From HR (<product>)*. Events are idempotent by event ID.

**Independent Test**: With a live connector, send a signed `leaver.created` event with a real leaver and successor. The plan appears with the HR label. The same event again is acknowledged with `200` and no second plan. A `leaver.updated` and a `leaver.cancelled` change the plan.

**Note**: The connector entity and the Setup/Live/Paused gate are needed for this story, so they are built here. The connector admin API, callbacks and polling follow in US8.

### Gate

- [ ] T121 [US7] Owner decision R-13 (timestamp in signed material): record in `specs/001-offboarding-handover/research.md` that the contract is implemented as written in `contracts/hr-connector-api.md` until the owners decide. This is a decision for the owners, not for the agent
- [ ] T122 [US7] Security review of the HR endpoint (HMAC handling, timestamp window, unsigned Setup events, callback targets R-13, R-14, R-15): record the findings in `specs/001-offboarding-handover/research.md`. Findings go to the contributor for HackerOne, not to a GitHub issue (AGENTS.md)

### Tests for User Story 7 ⚠️ (write first, ensure they fail)

- [ ] T123 [P] [US7] Write unit test `apps/offboarding/tests/Unit/HR/SignatureVerifierTest.php`: a valid HMAC over the raw body passes; a wrong, missing or malformed signature fails; a timestamp older than 5 minutes or too far in the future fails (FR-047); the comparison is constant-time (FR-048, checked through `hash_equals` behaviour only)
- [ ] T124 [P] [US7] Write unit test `apps/offboarding/tests/Unit/HR/ConnectorGateTest.php`: a Setup connector accepts unsigned events and marks them `signature_valid = false`, and the first valid signature makes it `live` (FR-050, FR-051); a Live connector refuses unsigned or invalid events with `401` (FR-051); a paused connector refuses with `503` and callbacks continue (FR-052)
- [ ] T125 [P] [US7] Write unit test `apps/offboarding/tests/Unit/HR/EventProcessorTest.php`: `leaver.created` creates a plan with source `hr` and the connector label; a duplicate `event_id` is acknowledged without a change and the first content wins (FR-042); email matching is case-insensitive and includes disabled accounts (FR-043); zero or several matches store the event as `unmatched`; `leaver.updated` with no open plan is `unmatched` (FR-044); `leaver.updated` and `leaver.cancelled` after cutoff started are `refused` with a reason (FR-045); a changed plan takes the connector as its source
- [ ] T126 [P] [US7] Write unit test `apps/offboarding/tests/Unit/Controller/HrEventsControllerTest.php`: `202` with `plan_id` for a matched event; `202` with `plan_id` null for an unmatched event; `200` for a duplicate; `400` for a missing required field; `401`, `409` with `reason` and `503` as in `contracts/hr-connector-api.md`
- [ ] T127 [P] [US7] Write integration test `apps/offboarding/tests/Integration/HR/HrEventIdempotencyTest.php`: the unique index on `(connector_id, event_id)` rejects a second stored event with the same ID (`data-model.md`: `HR event.event_id`)

### Implementation for User Story 7

- [ ] T128 [US7] Create migration `apps/offboarding/lib/Migration/Version1000Date20261224000003.php` for tables `oc_offboarding_connectors` and `oc_offboarding_hr_events`, with the unique key on `(connector_id, event_id)`. Cite `data-model.md`: `HR connector.name`, `HR connector.hr_product`, `HR connector.state`, `HR connector.field_mapping`, `HR connector.secret_encrypted`, `HR event.event_id`, `HR event.event_type`, `HR event.processing_status`, `HR event.reason`
- [ ] T129 [P] [US7] Create entities and mappers `apps/offboarding/lib/Db/HrConnector.php`, `apps/offboarding/lib/Db/HrConnectorMapper.php`, `apps/offboarding/lib/Db/HrEvent.php` and `apps/offboarding/lib/Db/HrEventMapper.php`
- [ ] T130 [US7] Create `apps/offboarding/lib/HR/SignatureVerifier.php`: HMAC-SHA256 over the raw body with the connector secret, decrypted with `OCP\Security\ICrypto` for each check; `hash_equals`; 300-second timestamp window (FR-047, FR-048, R-13)
- [ ] T131 [US7] Create `apps/offboarding/lib/HR/ConnectorLifecycle.php` holding the state transitions of `HR connector.state` (`setup` → `live` on the first valid signature; `paused` from either; `paused` → `live` on resume) and the single named Setup switch (R-14). Cite `data-model.md`: `HR connector.state`, `HR connector.live_since`
- [ ] T132 [US7] Create `apps/offboarding/lib/HR/EventProcessor.php`: maps `leaver.created`, `leaver.updated` and `leaver.cancelled` onto `PlanService` with the rules of FR-045; matches leaver and successor by email through `IUserManager` (case-insensitive, disabled included); records `processing_status`, `reason` and `plan_id` on the event (`data-model.md`: `HR event.processing_status`, `HR event.plan_id`)
- [ ] T133 [US7] Create `apps/offboarding/lib/Controller/HrEventsController.php` with `POST /hr/{connectorId}/events` marked `#[PublicPage]` and `#[AnonRateLimit]`, checking the connector state and signature before processing (`contracts/hr-connector-api.md`)
- [ ] T134 [US7] Add the public HR routes to `apps/offboarding/appinfo/routes.php`
- [ ] T135 [US7] Store the raw payload, `signature_valid` and `received_at` on each `HR event` (`data-model.md`: `HR event.payload`, `HR event.signature_valid`, `HR event.received_at`)
- [ ] T136 [US7] Show the *From HR (<product>)* label for HR-sourced plans in `apps/offboarding/src/components/PlanList.vue`

**Checkpoint**: Signed events create, update and cancel plans with the manual rules. This is the PR5a scope.

---

## Phase 10: User Story 8 - HR connector setup, signing and status callbacks (Priority: P3)

**PR**: PR5b (connector admin API, callbacks, polling, admin UI)

**Goal**: Admins create and manage connectors, see a delivery log, and receive the one-time secret. Status changes are posted to the HR system, with retries, and HR systems can poll the status of one event.

**Independent Test**: Create a connector and send an unsigned event (processed in Setup). Send a signed event (connector goes Live). Send an unsigned event (refused). Trigger a status change and see the callback at the event's address. Make the address fail, see the retries, then poll and see the last callback result.

### Tests for User Story 8 ⚠️ (write first, ensure they fail)

- [ ] T137 [P] [US8] Write unit test `apps/offboarding/tests/Unit/Controller/ConnectorsControllerTest.php`: a caller who is neither an instance admin nor an offboarding admin gets `403` before any change (FR-013); the secret is returned once on create and never again; rotate shows the new secret once, keeps the connector Live, and the old signature is refused (FR-053)
- [ ] T138 [P] [US8] Write unit test `apps/offboarding/tests/Unit/HR/ConnectorServiceTest.php`: pause keeps callbacks running (FR-052); delete keeps the plans and their source label (FR-054); the secret is stored encrypted (`HR connector.secret_encrypted`)
- [ ] T139 [P] [US8] Write unit test `apps/offboarding/tests/Unit/HR/CallbackServiceTest.php`: the body has exactly the five fields of FR-055; the event's callback address overrides the default; retries run at 1, 5, 15 and 60 minutes, then hourly; retries stop 24 hours after the first attempt and the event becomes `callback_state = failed` (FR-056); the stored body is capped (`HR event.last_callback_body`)
- [ ] T140 [P] [US8] Write unit test `apps/offboarding/tests/Unit/HR/CallbackClientTest.php`: the callback client is built with `allow_local_address` and follows redirects (FR-057, R-15)
- [ ] T141 [P] [US8] Write unit test `apps/offboarding/tests/Unit/Controller/HrPollControllerTest.php`: the poll signature is over an empty body with the timestamp rule; `404` for an unknown event; the response carries status, step and the last callback time, HTTP status and body (FR-058)

### Implementation for User Story 8

- [ ] T142 [US8] Create `apps/offboarding/lib/HR/ConnectorService.php` for create (secret generated, encrypted with `ICrypto`, returned once), pause, resume, delete, rotate-secret and test-event
- [ ] T143 [US8] Create `apps/offboarding/lib/Controller/ConnectorsController.php` with the endpoints in `contracts/internal-api.md` (Connectors section), each checking the policy first (FR-013)
- [ ] T144 [US8] Create `apps/offboarding/lib/HR/CallbackService.php` building the fixed payload from the plan and posting it with `OCP\Http\Client\IClientService` using `allow_local_address` (R-15)
- [ ] T145 [US8] Create `apps/offboarding/lib/Listener/PlanStatusListener.php` for the plan status-change event dispatched by `PlanService` and `CutoffRunner`, which queues callbacks for plans with a connector source; register it in `apps/offboarding/lib/AppInfo/Application.php`
- [ ] T146 [US8] Create `apps/offboarding/lib/BackgroundJob/ConnectorCallbackJob.php` (`TimedJob`) that picks rows with due `callback_next_attempt_at` and applies the retry schedule; register it in `apps/offboarding/appinfo/info.xml`
- [ ] T147 [US8] Add `GET /hr/{connectorId}/events/{eventId}` to the public HR controller, authenticated with the poll signature rule (FR-058); add `GET /connectors/{id}/events` and `POST /connectors/{id}/test-event` to `ConnectorsController`
- [ ] T148 [US8] Create `apps/offboarding/lib/Settings/Admin.php` for the Offboarding admin section with the connector list (FR-059), registered in `apps/offboarding/appinfo/info.xml`
- [ ] T149 [US8] Create `apps/offboarding/src/settings/AdminConnectors.vue` with state, event address, *Send test event*, the 500-event delivery log with the unverified marks, and the Setup warning
- [ ] T150 [US8] Write Vitest test `apps/offboarding/src/settings/__tests__/AdminConnectors.spec.ts` for the state display, the Setup warning and the delivery log rendering

**Checkpoint**: Connectors are managed and report back to HR systems, including polling. This completes the PR5 scope.

---

## Phase 11: User Story 9 - Administration, delegation, audit and command-line tools (Priority: P3)

**PR**: PR6 (delegated section, audit wiring, occ commands, telemetry)

**Goal**: Instance admins configure the feature, delegate its section to a group, and every change reaches the admin audit log. Admins can list plans and connectors and retry failed cutoffs from the command line.

**Independent Test**: Configure settings and delegate the section to *HR-IT*. A member of *HR-IT* can manage connectors. Run a plan through cutoff and see each change in the audit log. Run the list and retry commands.

### Gate

- [ ] T151 [US9] Spike S-9 (telemetry part): find the existing opt-in telemetry mechanism in this checkout and record it under R-18 in `specs/001-offboarding-handover/research.md`. If none exists, record the deferral of FR-065 there instead of dropping it

### Tests for User Story 9 ⚠️ (write first, ensure they fail)

- [ ] T152 [P] [US9] Write unit test `apps/offboarding/tests/Unit/Settings/AdminSettingsTest.php`: a member of the delegated group can manage connectors and change the settings; a non-member is refused (User Story 9, AS 1; FR-060)
- [ ] T153 [P] [US9] Write unit test `apps/offboarding/tests/Unit/Audit/AuditListenerTest.php`: plan created, updated and cancelled, cutoff started, each step completed or failed, and each connector change are recorded with the actor, the plan or connector, and the step (FR-062)
- [ ] T154 [P] [US9] Write integration test `apps/offboarding/tests/Integration/Settings/TeamLeadToggleTest.php`: with the toggle off, team leads cannot start or edit plans, but still see plans for their people (FR-009, User Story 9, AS 4)
- [ ] T155 [P] [US9] Write unit tests `apps/offboarding/tests/Unit/Command/PlanRetryCommandTest.php`, `PlanListCommandTest.php` and `ConnectorListCommandTest.php`: exit codes `0`, `1`, `2`, `3` as in `contracts/occ-commands.md`; the audit actor is `occ`; the connector list never prints the secret
- [ ] T156 [P] [US9] Write unit test `apps/offboarding/tests/Unit/Telemetry/OffboardingTelemetryTest.php`: nothing is reported without the instance's telemetry opt-in (FR-065)

### Implementation for User Story 9

- [ ] T157 [US9] Make the Offboarding admin section delegable: implement `OCP\Settings\IDelegatedSettings` in `apps/offboarding/lib/Settings/Admin.php` and register `AuthorizedAdminSetting` in `apps/offboarding/appinfo/info.xml` (FR-060)
- [ ] T158 [US9] Create `apps/offboarding/src/settings/AdminSettings.vue` for *Team leads can start offboarding*, *Default cutoff time* and *Out-of-office message template* (FR-059)
- [ ] T159 [US9] Create typed audit events in `apps/offboarding/lib/Event/` (plan created, updated, cancelled, cutoff started, step completed, step failed, connector changed) and dispatch them from `PlanService`, `CutoffRunner` and `ConnectorService`
- [ ] T160 [US9] Create `apps/offboarding/lib/Listener/AuditListener.php` that writes the typed events to the admin audit log (R-11; the listener stays in the offboarding app, which the plan's PR6 choice allows)
- [ ] T161 [US9] Create occ commands `apps/offboarding/lib/Command/PlanListCommand.php`, `apps/offboarding/lib/Command/ConnectorListCommand.php` and `apps/offboarding/lib/Command/PlanRetryCommand.php` with the options and exit codes in `contracts/occ-commands.md`; register them in `apps/offboarding/appinfo/info.xml`
- [ ] T162 [US9] Create `apps/offboarding/lib/Telemetry/OffboardingTelemetry.php` reporting the FR-065 measures behind the telemetry opt-in found by S-9; if no opt-in exists, skip this task and keep the deferral recorded in `research.md`

**Checkpoint**: Administration, delegation, audit and command-line tools are complete. This is the PR6 scope.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Checks that cover every PR, and the contributor's live validation

- [ ] T163 [P] Create the OCS description `apps/offboarding/openapi.json` for the internal API and the HR contract, following `apps/files_reminders/openapi.json`, and check it with `build/openapi-checker.sh`
- [ ] T164 [P] Run `build/psalm-checker.sh` and fix new findings in `apps/offboarding`
- [ ] T165 [P] Run `npm run lint` and `npm test` for the offboarding frontend in `apps/offboarding/src`
- [ ] T166 Run `build/autoloaderchecker.sh` again after all PHP files are added (AGENTS.md)
- [ ] T167 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding`, and record results
- [ ] T168 Check every new file in `apps/offboarding` for the AGPL-3.0-or-later SPDX header and remove dead code, narrating comments and garbled characters (AGENTS.md)
- [ ] T169 Check that `specs/001-offboarding-handover/contracts/internal-api.md` lists every route the code adds (successor candidates, reshare, report download)
- [ ] T170 Record the diff size of each PR in `specs/001-offboarding-handover/plan.md` and warn in the PR notes when one approaches several thousand lines (AGENTS.md)
- [ ] T171 Run the steps in `specs/001-offboarding-handover/quickstart.md` on a live Nextcloud instance and record the results; the contributor repeats them (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks every user story
- **User Stories (Phases 3 to 11)**: Depend on Foundational. Within the set, the order below is the delivery order
  - US1 (PR1) → US2 (PR2) → US3 (PR3 core) → US5 and US6 (PR3, after US3's runner) → US4 (PR4, needs US3's runner and US2's preview) → US7 (PR5a) → US8 (PR5b, needs US7's connector entity and gate) → US9 (PR6)
- **Polish (Final Phase)**: Depends on the PRs that it checks

### Story Dependencies

- **US1**: Foundational only
- **US2**: US1 (plans exist) and Foundational
- **US3**: US1 and US2 (preview removal on cutoff); also the runner used by US4, US5 and US6
- **US4**: US2 (preview filter) and US3 (step 2 runs before step 3)
- **US5**: US3 (runner, step 4 before step 5)
- **US6**: US3 (runner) and US5 (step 5 before step 6)
- **US7**: Foundational and US1 (plan service)
- **US8**: US7 (connector and event tables, gate)
- **US9**: US3 (retry and cutoff events), US8 (connector audit events)

### Within Each Story

- Gate spikes run first and are recorded in `research.md`
- Tests are written and fail before the implementation they cover
- Migrations and entities before services; services before controllers; backend before frontend
- Story complete before the next PR starts

### Parallel Opportunities

- Setup tasks marked `[P]` can run in parallel
- Within a story, `[P]` tests can be written in parallel
- Within a story, entity and mapper files marked `[P]` can be written in parallel
- Frontend tasks can run in parallel with backend tasks once the API shape in `contracts/internal-api.md` is fixed

---

## Implementation Strategy

### MVP First (User Story 1 only, PR1)

1. Phase 1 and Phase 2
2. Phase 3 (US1)
3. Stop and validate with the US1 independent test. PR1 can be opened.

### Incremental Delivery

1. PR1: US1 (manual plans)
2. PR2: US2 (read-only preview)
3. PR3: US3, US5, US6 (cutoff, incoming shares, roles, out-of-office, report)
4. PR4: US4 (personal folders and notes)
5. PR5a and PR5b: US7 and US8 (HR connector)
6. PR6: US9 (administration, audit, occ, telemetry)

Each PR must pass its gate spikes before it opens. Each PR must pass its own tests and a live check (quickstart).

---

## Decisions Made Without Reviewer Input

These were decided during task generation because no one was available to answer. Each one can be reversed.

1. **Tests included.** The spec does not ask for TDD, but AGENTS.md requires unit tests for all logic changes, so each story has test tasks ahead of the code they cover.
2. **Phase order follows spec priority**, and each story is mapped to a delivery PR from plan.md. US5 and US6 are P2 but ship in PR3 with US3; that is why they are listed after US4 in the phases while being delivered with US3.
3. **Table creation is split by story.** `oc_offboarding_plans` is in Foundational; the steps table is in US3; personal marks and notes in US4; connectors and events in US7. This keeps each PR independently reviewable.
4. **Three endpoints were added that the contract does not list**: `GET /successor-candidates` (US1), `POST /shares/{shareId}/reshare` (US5) and `GET /plans/{id}/report.pdf` (US6). Each is to be added to `contracts/internal-api.md` when implemented.
5. **Spikes are tasks** that write their results into `research.md`, and each one gates the PR named in the spike table.
6. **Open owner decisions are not decided by the agent**: R-13 (timestamp in signed material), R-14 (Setup switch) and R-15 (local callback addresses, security review). They are recorded as tasks, not resolved in code.
7. **Contributor actions are not tasks**: the discussion ticket before PR1, the AI disclosure, `Signed-off-by` with `git commit -s`, and HackerOne reports are for the contributor (AGENTS.md).
8. **The PDF library is not chosen here.** It is chosen by spike S-7 with a Packagist check.
9. **The out-of-office change is a cross-app call** into `apps/dav`, as plan.md's Complexity Tracking table records. No change is made to `apps/dav` in these tasks.
10. **Unit tests extend `PHPUnit\Framework\TestCase`.** `Test\TestCase` boots the full server kernel and needs vendored third-party packages that this checkout does not have, so the pure-logic unit tests extend the PHPUnit base class directly. The integration test T019 extends `Test\TestCase`; it was written but not run.
11. **An offboarding admin is a member of a group delegated the Offboarding admin section.** The check reads core's authorized-group mapping for the settings class `OCA\Offboarding\Settings\Admin` through `OffboardingAdminChecker`. The section itself is created in US8/US9.
12. **Successor candidates are capped at 50 matches and need a search term to reach other accounts.** Only plan managers (instance and offboarding admins, delegated user admins, team leads) may list them. Naming a leaver also requires the `canStart` check for that leaver.
13. **Team-lead visibility uses group membership.** A team lead sees plans for members of the groups they administer. This approximates `isUserAccessible` without a call per account.
14. **`.gitignore` allowlists `apps/offboarding`.** Without the `!/apps/offboarding` line git ignores the whole new app, so a bundled app needs it.
15. **A plan saved with a last working day of today or earlier is created as `in_handover`.** The move from `scheduled` to `in_handover` on the first day is not implemented yet. The cutoff job in US3 (T063, T070) has to do it.
16. **Activity entries are published from `PlanNotifier`.** The activity app that stores them is not bundled in this checkout (see R-11, spike S-9). PR1 registers no renderer.
17. **`personal_folders` is a placeholder `{count: 0, total_size: 0}` in PR1.** Personal folders arrive in PR4.
