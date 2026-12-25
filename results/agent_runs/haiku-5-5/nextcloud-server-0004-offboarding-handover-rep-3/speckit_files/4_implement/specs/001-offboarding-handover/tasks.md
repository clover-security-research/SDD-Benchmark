# Tasks: Offboarding and Handover

**Input**: Design documents from `/specs/001-offboarding-handover/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Testing) and AGENTS.md require unit and integration tests for every logic change, and a test that fails without its change. Each story phase lists its tests before its implementation tasks.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US8)
- Every task names its file path. Paths are relative to the repository root.

## Path Conventions

- Bundled app: `apps/offboarding/` (`appinfo/`, `lib/`, `src/`, `tests/`, `templates/`)
- One change to an existing app: `apps/files/lib/Service/OwnershipTransferService.php` and its test (research R-02)
- Spec documents: `specs/001-offboarding-handover/`

## Open Gates

These items are unresolved by the repository. Each has a task. A gate blocks only the task it names; all other tasks continue.

| Gate | Research item | Task | Blocks |
|---|---|---|---|
| Trash and versions reach the preview | R-03 | T066 | PR 2 merge (scope may shrink to files only) |
| Mail app replies to a disabled account | R-08(a) | T122 | Out-of-office acceptance (SC-011) |
| `9999-12-31` sentinel shown as "no end date" in Absence UI | R-08(b) | T123 | PR 4 (fallback is a separate `apps/dav` change) |
| `dompdf/dompdf` license and registry entry | R-09 | T073 | T079 (PDF rendering) |
| FR-041 signature scheme confirmed with design partners | R-10 | T091 | Enabling Live mode in production |
| Opt-in telemetry API | R-11 | T120 | FR-055 |

## Decisions Recorded Without Confirmation

- Tests are included (see the note above), because plan.md and AGENTS.md require them.
- Phases follow the user-story priority order from spec.md. US1 and US2 are both P1, so they keep spec order. US3 to US8 follow.
- The plan.md phased PR plan is not a phase structure here. The mapping to pull requests is given in the Implementation Strategy section.
- The out-of-office step (T050) sits under US2 because acceptance scenario 6 belongs to US2. It is delivered in PR 4 per plan.md.
- Citations use the form `data-model.md` `Entity.field`, where `Entity` is the heading name in data-model.md (for example `Offboarding plan`, `HR event`).
- T004: The repository has no per-app `package.json`, and root `package.json` has no workspaces. The app is built through a new `offboarding` entry in the root `vite.config.ts`, which points to a stub `src/main.ts`. No app `package.json` is created.
- T002: `composer.json` is at `apps/offboarding/composer/composer.json`, not the app root as T002 states. `build/autoloaderchecker.sh` runs `composer i` in `${app}/composer` for every app directory and stops on failure, so an app without that directory breaks the check. Core loads `composer/autoload.php` when it exists and otherwise registers `lib/` itself, so the app still autoloads until the checker generates the files.
- T008: Child tables use foreign keys with `ON DELETE CASCADE` to their parent plan, connector or HR event. `plan_id` on `offboarding_hr_events` and `creator_connector_id` have no foreign key, because an event's plan is optional and a connector deletion must not cancel plans (FR-046). `current_step` and `failed_step` are plain strings, because the ORM does not map nullable enum columns.
- T009/T010: Entities use the `#[Entity]` and `Repository` attributes as `apps/files/lib/Db/TransferOwnership.php` does, not the legacy `Entity` and `QBMapper` classes.
- T011: The default out-of-office template uses `{name}`, `{organisation}` and `{successor}` placeholders instead of the angle-bracket form in FR-051. The cutoff time is stored without format validation; validation belongs with the admin form.
- T013: `AuditService::log()` appends `, actor "%s"` to the message and adds the actor as the last parameter. Callers write one `%s` per parameter, in order, because admin_audit fills placeholders by position.
- T015: `IGroupManager::getSubAdmin()` is not on the public interface, so `OCP\Group\ISubAdmin` is injected instead. Offboarding admins are members of a group authorised for `OCA\Offboarding\Settings\Admin`, read through `OC\Settings\AuthorizedGroupMapper` as `files_external` does. That class is created in a later phase. The team-lead switch gates starting plans only, not editing or cancelling an existing plan. A user never manages their own plan, because `ISubAdmin::isUserAccessible()` returns true for the same user.
- T073/T079/T070: The R-09 gate is not cleared. Packagist lists `dompdf/dompdf` v3.1.6 with license `LGPL-2.1`, and the upstream LICENSE file is LGPL 2.1 with no "or later" grant, so the earlier "LGPL-2.1-or-later" note was wrong (research.md R-09). The contributor must confirm the license is acceptable for AGPL-3.0-or-later before T079 adds the dependency. T079 and T070 (the PDF test, which needs the renderer) are blocked on that confirmation and stay open. No PDF renderer was written.
- T020 (cancel gap, closed in T067 to T077): Cancelling a plan now deletes its personal folder marks and handover notes, as the spec's edge cases require. The successor's mount is refreshed through the existing `invalidatePreviews()` call. `PersonalFolderMarkMapper` and `NoteMapper` are no longer `final`, so the PlanService tests can mock them.
- T067/T074: Routes are `/api/plans/{planId}/personal-folders` (summary), `.../archive` (download), and `PUT`/`DELETE` `.../{fileId}` (mark and unmark). Only the leaver may mark, unmark or download, and only before cutoff. Other users get `count` and `size`. The leaver also gets `fileIds`, which are IDs and not names, so the Files action can show the mark state. Mark and unmark refresh the successor's mount through `InvalidateMountCacheEvent` (T060 note).
- T074: `count` counts every marked folder that still exists, including nested ones. `size` counts only top-level marked folders, so a nested folder is not added twice. The archive uses the same rule. Stale marks whose folder was deleted are ignored.
- T076: The archive reuses `OCP\AppFramework\Http\ZipResponse` (`addResource`). The handles of all files are opened before the response streams, so a very large archive keeps many handles open until the response ends. The archive name is the generic `personal-folders`, and entries use their paths in the leaver's files.
- T077: `reminder_sent_at` is a new nullable column on `offboarding_plans`, added to the initial migration and to data-model.md, so the reminder is sent once. The reminder goes to every leaver with an open plan three days before cutoff, whether or not personal folders exist (FR-020 is unconditional). The in-app notification and the email both link to the archive route. `ReminderJob` is registered in `RegisterJobs`.
- T045 (changed in T071): `DeletePersonalStep` now purges trashed entries under each personal folder before the folder is deleted, so they do not stay in any trash (FR-018). It takes the concrete `TrashManager`, because the `ITrashManager` interface cannot list trash, and it takes `IUserManager`. Deleted file versions are not purged, because the versions backend was not verified. T071 covers folders and trash only.
- T078: The Files action uses the leaver's own plan (`/api/plans/own`) and the summary `fileIds`, loaded when `main.ts` starts. It is offered only on folders the current user owns, and only while the plan is before cutoff. Its icon is `folder-outline`, which the repository already imports. It does not appear on the successor's handover preview, because the owner there is the leaver.
- T072/T078 gap: Nothing in the UI lets the leaver download the archive yet. The download is reachable from the reminder link only. The PlanPanel download button is not in T075 or T078, so it needs a follow-up task.
- T067 to T078: PHP, Composer, the autoloader checker, PHPUnit and Vitest were not run, because PHP and node_modules are not available. The new PHP files need `build/autoloaderchecker.sh` before the PR.
- T066: Gate R-03 is decided as reduced scope, files only. Trash and versions sit outside the `files` root that the mount exposes, and their backends act for the owner user (see research.md R-03). The preview therefore excludes deleted files and versions, the quickstart known-gap note stays, and FR-012 is only partly met until a follow-up adds them.
- T082/T083: The leaver's share is deleted at cutoff (`IncomingSharesStep`), so no share record survives to check. `ReshareService::createToken()` seals the sharer, file ID, successor and permissions with `OCP\Security\ICrypto` before the share is deleted. The notification carries the token and its action POSTs it to `offboarding.Reshare.reshare`. `ReshareService::reshare()` checks the caller is the sharer before reading the file. The notifier does not implement `IDismissableNotifier`, so dismissing the notification does nothing and it stays until the user dismisses it. `ReshareService` and `ReshareControllerTest` were not run, because PHP is not available.
- T060/T054: The personal folder file IDs are read when the mount is built, not on each request. The mount cache is refreshed by `PlanService` (save and cancel) and `CutoffService` (claim) through `InvalidateMountCacheEvent`. US4 must refresh the successor's mount when a folder is marked, or the hide applies only after the next mount build.
- T060: The mount stacks `Home` (leaver), `Jail` (root `files`), `PermissionsMask` (read and share) and `PersonalFilterWrapper`. Two leavers with the same display name would produce the same mount path, and the later one would replace the earlier one. Not handled yet. A `/` in a display name becomes `-`.
- T061: Personal filtering checks each path segment's file ID, so a child of a personal folder is hidden too. It applies to the cache (`get`, folder listing, search) and to the storage (`file_exists`, `is_dir`, `is_file`, `filetype`, `stat`, `getMetaData`, `opendir`). `getDirectoryContent` is not overridden, because the scanner runs on the leaver's own storage.
- T062: The public-link refusal uses `setError()` with `stopPropagation()`, which is how `Share20\Manager` checks for a refusal.
- T063/T064: Notes are addressed by folder file ID (`/api/notes/{fileId}`). The plan is taken from the actor's open pre-cutoff plans, where both the leaver's and the actor's Files contain the folder. Only the leaver writes. Text is trimmed and limited to 1,000 characters, and empty text removes the note. Notes are read and written only before cutoff. Showing notes on transferred folders after cutoff (FR-014) is a follow-up.
- T065: The sidebar tab is registered in `src/main.ts`, and `LoadAdditionalListener` loads that script on the Files page. The listener is not in the task list, but without it the tab is never registered there.
- T054 to T058: `NoteController` and `LoadAdditionalListener` have no unit tests yet, because they are not in this phase's tasks. Add them when the phase is reviewed. Vitest, PHPUnit, the integration test and `build/autoloaderchecker.sh` were not run, because PHP and node_modules are not available.
- Setup: `.gitignore` ignores every bundled app that is not listed, so `!/apps/offboarding` is added next to the other app entries. This is a one-line change outside the app directory.
- T001: The app version is `1.0.0-dev.0`, the author is `Nextcloud GmbH`, and the category is `organization`. These are placeholders for the contributor to confirm.
- T017 to T027: `PlanMapper` is no longer `final`, so PlanService tests can mock it. The HTTP status travels with `PlanRefusedException`, as `EventRejectedException` does, and `PlanService` refuses with 403 before any write (the controller test checks this through a real `PlanService`).
- T020/T023: Create and update share one route, `POST /api/plans`, because FR-004 makes a save for a leaver with an open plan an update. Omitting the cutoff time means the default from `SettingsService`. Once cutoff has started, a save that changes successor, date or cutoff is refused; a message-only change is allowed.
- T020: Cutoff times and the "today or earlier" check use the instance time zone from the `default_timezone` system config (`SettingsService::getTimeZone()`), not the requesting user's time zone.
- T020: Cancelling a plan currently closes it only. Deleting the leaver's personal folder marks and notes on cancel (spec Edge Cases) needs the mark and note services from US4 and US5, so it is left to those tasks.
- T021: Activity entries are published with the subjects `plan_created`, `plan_changed` and `plan_named`. No activity provider renders them yet; rendering is not in this phase.
- T022: The successor is notified in-app only, and only when named (a new plan, or a changed successor). The leaver gets in-app and email. Mail send errors are not caught, so a failing mail server fails the save after the plan is written.
- T025/T026: The personal section (ID `offboarding`) renders a mount point, and PlanPanel reads the leaver's own open plan from `GET /api/plans/own`, which returns `{plan}` or `{plan: null}`.

- T028/T040: The target folder name is passed as an optional trailing parameter to `OwnershipTransferService::transfer()` and only applies in move mode. The name goes through `sanitizeFolderName()` and `View::verifyPath()`. A collision uses `Folder::getNonExistingName()`, which gives "name (2)". Copy mode is unchanged.
- T041: Steps signal a failure by throwing `CutoffStepException`, which carries the `CutoffStep`. `StepOutcome` holds one reason string, so steps that report several items (failed wipes, dropped shares) join them in it. Counts were added later for FR-033; see the FR-033 decision below.
- T044: The task names `OCP\Authentication\Token\IWipeableToken`, but the interface is `OC\Authentication\Token\IWipeableToken`. The step calls `RemoteWipe::markTokenForWipe()` per token, which already applies the wipeable check, and catches each wipe error into the outcome reason. An already disabled account still gets its remaining tokens invalidated, and the step is skipped only when nothing changes.
- T044: `IProvider::invalidateTokenById()` deletes the token row, including a token just marked for wipe, so the device may never receive the wipe. The spec and R-07 require both steps, so both are implemented as written. This needs live verification before the wipe is relied on.
- T045: Personal folders are deleted with the trash paused (`ITrashManager::pauseTrash()` and `resumeTrash()`), as `files:delete --skip-trash` does. Versions are assumed to go with the deleted nodes. This is not yet verified.
- T046: The file step makes one `transfer()` call on the whole Files root, which becomes the named folder in one rename. A retry sees an empty root and is skipped. Nodes already in the named folder are excluded by file ID. If nodes remain while the named folder exists, the service creates a suffixed folder.
- T047: Shares on files moved by T046 were already re-homed by `OwnershipTransferService`, so this step handles only the leaver's remaining shares. A link is deleted before its re-creation, because its token is unique. Other shares are created before the old one is deleted. An identical successor share counts as done.
- T048: The re-share notice goes through `Notifier::notifyReshareWithSuccessor()` with the subject `reshare_with_successor`. The leaver's share is deleted so their access ends. Only user shares are processed, as in `OwnershipTransferService`.
- T049: The `admin` group is skipped both for group membership and for group-admin assignments.
- T050: `SettingsService::getCutoffDate()` is added and shared by T046 and T050 for the instance-timezone date. The out-of-office organisation comes from the leaver's `organisation` account property. The status text is "Out of office", translated. The step depends on `OCA\DAV\Service\AbsenceService` at runtime.
- T042: A step that is running has the state `running` in `offboarding_plan_steps`. The data model lists only `done`, `failed` and `skipped`, so this value is added.
- T042: `retry()` runs the remaining steps inside the admin's request, after claiming the plan. A run from the background runner has no actor. Its audit actor is `system` and its activity author is empty.
- T042: A step that throws anything other than `CutoffStepException` records the generic reason "An unexpected error stopped the step" and logs the exception. Internal messages do not reach the plan, the activity or the notification.
- T042: Step and plan events go to the audit log and to the activity of both the leaver and the successor. Audit and activity entries carry the step name and reason only, never a folder name.
- T043: `startHandovers()` runs before `runDue()` in each job run, so a plan whose last working day has started is handed over and, if its cutoff time has passed, runs in the same pass.
- T051: The report lists each step with its state, attempts, reason and counts, the totals over all steps, and the steps that were retried. Counts are described in the FR-033 decision below.
- T051/T052: Recipients come from `RecipientService`. Completion goes to the successor and the creator of a manual plan, or to the successor and admins for an HR plan (FR-032). Failure goes to the creator and admins (FR-022). Completion is sent in-app and by email. Failure is sent in-app only.
- T039: The failed step is produced by a disabled successor, not by a full quota, because a quota cannot be set up reliably in the test environment. Quickstart scenario 2 still needs a manual run with a real quota.
- T038/T039: The integration tests are written but not executed, because PHP and the test environment are not available to the agent. They run under `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests/Integration`.
- T045: `DeletePersonalStep` used snake_case criteria (`plan_id`, `file_id`), which the ORM rejects. It now uses the property names `planId` and `fileId`.
- T042: `PlanStepMapper` is no longer `final`, so `CutoffService` tests can mock it, as `PlanMapper` already allows.
- T084 to T098 (US6): Setup-mode processing does not wait for gate T091. The Live transition on the first valid signature (FR-044) is implemented, but production Live mode stays gated. T091 is open: needs design-partner confirmation. Its task stays unchecked, and research.md R-10 records the same status.
- T084 to T098: A signed test event sent in Setup goes through the same path, so it moves the connector to Live as FR-044 says. Admins should treat "Send test event" in Setup as enabling Live in production, which is gated by T091.
- T090/T092: Admission is decided in `ConnectorService::checkAdmission()`. Paused returns 503 and Live with no valid signature returns 401. `HrEventService` verifies the signature first and parses the body second. A Live connector with a bad signature gets 401 before any body validation. Malformed bodies get 400 and nothing is stored.
- T092: Connector admin actions use `PlanPermissionService::canManageConnectors()` (instance and offboarding admins). `ConnectorService` checks it before any lookup or change, so a non-admin gets 403 and learns nothing about the connector ID. `canManageConnectors()` is a new public method that delegates to the existing admin check.
- T092: Resume returns a paused connector to Live only if a signed event was ever received, and to Setup otherwise, so an unsigned Setup connector cannot become Live by resuming. Pausing an already paused connector is refused with 409. The spec has no resume action, so this is an added action.
- T092: Connector IDs are 32 characters from `[a-z0-9]`, and the routes check that pattern. Secrets are 64 alphanumeric characters from `ISecureRandom`, stored with `ICrypto::encrypt()`. The secret appears only in the create and rotate responses, and rotation keeps the state.
- T092: Connector create, pause, resume, delete, rotate and state changes write audit entries (FR-053). A Live transition from an event is logged as a state change with the connector ID as actor.
- T092: `ConnectorService::isAbsoluteHttpUrl()` is a static helper. The default callback URL is validated at create, and the event `callback_url` is validated when the event is signed (400 otherwise). `CallbackService` (T102) should reuse this helper rather than add its own check.
- T093: Email matching goes through `IUserManager::getByEmail()`, which lowercases the input and matches the account email setting. Zero or several matches are unmatched (FR-037). The spec says "primary email", but core's lookup matches the account email setting, so this is a known difference.
- T093: A repeated `event_id` increments `duplicate_count` and returns 200 with the existing plan ID (FR-036). A new event with no plan returns 202 with an empty body. `HrEventStatus` is an enum (`processed`, `unmatched`, `not_applicable`).
- T093/T086: The HR path reuses `PlanService` through `saveFromConnector()` and `cancelFromConnector()`. Both share `write()` or `close()` with the user path, so FR-005 and the cutoff rules apply to HR plans too. Connector plans have no user author, so the activity author is empty. A signed event updates an existing open plan and keeps its unverified flag until an admin confirms it. The source change from a manual plan to the connector (Edge Cases) is asserted in `PlanServiceTest`, not `HrEventServiceTest`.
- T093: An event for a leaver whose plan has started cutoff is stored as `not_applicable` with the refusal reason, and nothing changes (FR-039). Each connector keeps at most 500 events. Older rows are deleted on insert, and their callback rows are removed by cascade.
- T094/T105: `GET` on an event returns only `event_id` and `plan_id`. `status`, `step`, `message`, `last_callback` and `reason` are left to T105.
- T097: `PlanService::confirm()` clears the flag only before cutoff and returns the plan unchanged when it is already verified. It writes the audit entry `offboarding.plan.confirmed` and the activity subject `plan_confirmed`. No activity provider renders that subject yet. `PlanController` now includes `unverified` in plan responses.
- T098: The admin components use native buttons and inputs rather than `NcButton`, so the specs do not depend on the Nextcloud Vue library. `AdminSettings.vue` (T110) mounts `ConnectorList.vue`. The delivery log shows the raw payload, which holds employee and successor emails, to admins only.
- Hooks for US7: status changes of connector plans happen only in `PlanService::write()` (save), `PlanService::close()` (cancel) and `PlanService::confirm()`. `CutoffService` changes status without going through these methods, so T104 must hook there too. `HrEventService::settle()` sets the event's final status, and `HrEvent.callbackUrl` holds the URL for signed events. T104 and T105 are not done.
- T102/T104: The status callback body and the status endpoint share `CallbackService::payload()`. `HrEventService::describe()` builds the `GET` body from it, adding `reason` and `last_callback`. `step` is set only while a plan is executing or failed. `message` is always empty, because step failure reasons can name files and FR-019 keeps folder names out of callbacks.
- T104: A connector plan's creation queues no callback. The event that creates a plan is linked to it only after the plan is saved, so there is no event to take the URL from. The first callback is therefore the next status change. This is a narrower reading of FR-047 ("every status change").
- T104: `confirm()` changes no status, so it queues no callback. The hooks are `CutoffService::startHandovers()`, the executing and completed transitions in `execute()`, `fail()`, and `PlanService::close()`. A cancellation's callback uses the URL of the latest event linked to the plan, because the cancelling event is linked only after the cancel is saved.
- T102: The retry delay is the gap after each failed attempt: 1, 5 and 15 minutes, then hourly. A callback is abandoned when its next attempt would fall more than 24 hours after the first attempt. Requests use a 10 second timeout, `http_errors` off, local addresses allowed and the client's default redirect handling.
- T103: The dispatcher prunes delivered and abandoned rows 24 hours after their first attempt, on every run as T103 says. `data-model.md` says daily pruning, which is superseded here.
- Resolved in review: `HrEventService::pruneOldEvents()` already used the newest-first order with an offset of 500 (the fourth argument of `findBy`, not the limit), so it deletes only the older events. The earlier note was wrong about the code. The regression test in `HrEventServiceTest` now uses a fake repository that honours order, limit and offset, so it fails if pruning reverts to a limit.
- T099-T105: `CallbackMapper` lost `final` so the tests can mock it, as the other mappers did.
- T099-T105: `PlanControllerTest` built `PlanService` with 9 of its 11 arguments, so it was already broken. It now passes all of them, including the new `CallbackService`.
- Not run: PHP, PHPUnit, Vitest, ESLint, `build/autoloaderchecker.sh` and the integration tests were not run, because PHP and node_modules are not available. `ConnectorMapper` and `HrEventMapper` lost `final` so the tests can mock them, as `PlanMapper` did earlier.
- T110: The settings form reads and saves through `SettingsController` (`GET` and `PUT /api/settings`), guarded by `#[AuthorizedAdminSetting(Admin::class)]`, as the federation app does. `Admin::getAuthorizedAppConfig()` returns no core keys. `Section` serves as both the admin and the personal section, so no second section class exists. The cutoff must match `HH:MM`, and the out-of-office text is trimmed and must not be empty.
- T110: The admin section has no name of its own, because the section name already shows "Offboarding". `ConnectorList` (with `DeliveryLog`) sits under the settings form.
- T112: `CutoffService::retry()` now accepts a null actor for the occ command. A null actor skips `canRetry()`, which is safe only because occ needs shell access on the server. The audit entry and the activity author use the actor `occ`, which is not a user ID. Retry still runs the remaining steps inside the command, as T042 does. The contract says the command returns immediately, so the contract and the code disagree on this point. The contributor should decide whether the contract or the code changes.
- T111/T113: The commands read through the mappers, not through `PlanService::findVisible()` or `ConnectorService::all()`, because occ has no user to check permissions against. They print user IDs, not display names. The connector `name` column is printed, because the contract lists it. Connector secrets, field mappings, notes and folder names are never read into the output.
- T111/T113: An unknown `--status`, or an `--output` other than `table` or `json`, exits 1 with the message on stderr. The contract does not cover these cases.
- T111/T113/T114: `AbstractCommand` holds the shared stderr message and the table and JSON rendering. It is not in the task list, but it avoids repeating the same code in three commands.
- T106/T110: `SettingsControllerTest` was added for the validation in `SettingsController`, which the task list does not name. The reflection test in `AdminTest` checks that the endpoints carry the Admin attribute.
- T108: The refusal rules for retry (not failed, unverified, disabled successor, missing plan) are covered by the existing `CutoffServiceTest` cases. `RetryPlanTest` covers the exit codes and the actor. `CutoffServiceTest` also checks that an occ retry is audited as `occ`.
- T109: `AuditCoverageTest` listens for `CriticalActionPerformedEvent`. It expects a `step_completed` or `step_failed` entry for each cutoff step. If the out-of-office step is skipped in the test environment, this assertion fails.
- Not run for US8: PHP, PHPUnit, Vitest, ESLint and `build/autoloaderchecker.sh`. The new PHP and Vue files need them before the PR.

Polish pass (Part A and Phase 11, 2026-12-24):
- FR-033 counts: `Model/StepCount` is a backed enum of count keys. `StepOutcome::done()` and `skipped()` take an optional `counts` array keyed by those values. `CutoffService` stores the counts of each step's last run in a new nullable `counts` column (JSON) on `offboarding_plan_steps`, added to the unreleased initial migration as with `reminder_sent_at`. `ReportService` writes each step's counts and a `totals` object summed over all steps. Counts are: files moved (recursive count, counted before the transfer because the nodes move), file bytes moved, shares re-created, shares dropped, incoming shares moved and ended, groups and group-admin roles handed over, the admin group membership flag, personal folders deleted and their bytes, and failed wipes. Retried steps show their counts from the run that finished them. A failed run stores no counts, and a completed step is not run again, so the last run is the whole result.
- Core exception messages no longer reach plan reasons, notifications, the admin audit or the log (FR-019, T119). The transfer step stores "The files could not be moved to the successor", because core messages can name files and mount points (`OwnershipTransferService` line 531). Share re-creation and remote wipe failures store the item ID and no message. The cutoff logs the exception class and location, not its message. Trade-off: admins lose the core detail, for example "not enough free space". The contributor may prefer a whitelist of safe messages.
- T118: every new PHP, TS and Vue file has the AGPL-3.0-or-later SPDX header. The comment scan found no process or progress comments. The one non-ASCII character, `€` in `CallbackServiceTest`, is deliberate: it tests the 2048-byte limit with multi-byte text.
- T119: no personal folder name, note text or file name reaches activity entries, reports, callbacks, API responses or logs, after the fixes above. Callback payloads use `CallbackService::payload()`, with `message` always empty. Activity entries carry IDs, the step and the reason. Mail or notification text names the leaver and successor only. Share exception messages returned by `ReshareService` go to the file owner who made the request, so they were left as they are.
- T116 and T117 were not run, because PHP and node_modules are not available. The Vitest specs were read against their components and the API routes in `appinfo/routes.php`. Every URL in the frontend exists, and no obvious mistake was found. The specs have not been executed.
- T115: the composer layout is fixed (see T002). The checker still needs to run to generate `composer/autoload.php` and the classmap, which cannot be done here.
- Risk for review: `RetryPlan` (occ) runs the remaining steps synchronously, while the contract says the command returns immediately (see T112).
- Risk for review: `DisableStep` marks each token for wipe and then calls `invalidateTokenById`, which deletes the token row. The marked token may be gone before the device checks in, so the wipe may never run. This needs live verification (see T044).
- Risk for review: the DeliveryLog shows the raw payload with employee and successor email addresses, to admins only (see T098).
- T120 (gate R-11) stays open. No maintainer named a telemetry API, so `TelemetryService` was not added.
- T121, T122 and T123 need a live Nextcloud 36 instance and stay open. R-08 in `research.md` records the T122 and T123 gates as open.
- T070 and T079 stay open for the R-09 license decision.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: App skeleton, build and test layout

- [X] T001 Create `apps/offboarding/appinfo/info.xml` with id `offboarding`, namespace `Offboarding`, min-version 36, and AGPL-3.0-or-later SPDX header; create `apps/offboarding/appinfo/routes.php` returning an empty route list
- [X] T002 [P] Create `apps/offboarding/composer.json` with PSR-4 autoload `OCA\Offboarding\` mapped to `lib/`; do not declare `dompdf/dompdf` yet (see T073)
- [X] T003 [P] Create the app icon `apps/offboarding/img/app.svg`
- [X] T004 [P] Create `apps/offboarding/package.json` and the Vue build configuration modelled on `apps/files_versions` (`@nextcloud/vue` ^9.15, `@nextcloud/router`, `@nextcloud/files` ^4.1.1), plus the entry `apps/offboarding/src/main.ts`
- [X] T005 [P] Create `apps/offboarding/tests/Unit/` and `apps/offboarding/tests/Integration/` with the PHPUnit bootstrap layout used by `apps/files_reminders/tests`

**Checkpoint**: `apps/offboarding` loads as a disabled app that Nextcloud can enable

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, entities, shared services and permission rules that every story uses

**CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create `apps/offboarding/lib/AppInfo/Application.php` implementing `OCP\AppFramework\Bootstrap\IBootstrap`; `register()` and `boot()` are the single wiring point for services, listeners, notifier, mount provider and jobs
- [X] T007 [P] Create value objects in `apps/offboarding/lib/Model/`: `PlanStatus.php` (values from `data-model.md` `Offboarding plan.status`), `CutoffStep.php` (eight steps in FR-021 order, values from `data-model.md` `Plan step record.step`), `ConnectorState.php` (values from `data-model.md` `HR connector.state`), `EventType.php` (values from `data-model.md` `HR event.type`)
- [X] T008 Create the migration `apps/offboarding/lib/Migration/Version1000Date20261224000000.php` creating the seven `offboarding_*` tables, primary keys, unique keys and indexes listed in `specs/001-offboarding-handover/data-model.md` (Entities and tables). Constrained columns it implements: `data-model.md` `Offboarding plan.leaver_uid`, `Offboarding plan.successor_uid`, `Offboarding plan.last_working_day`, `Offboarding plan.cutoff_at`, `Offboarding plan.status`, `Offboarding plan.open_leaver`, `Offboarding plan.source`, `Offboarding plan.unverified`; `Plan step record.plan_id`, `Plan step record.step`, `Plan step record.state`, `Plan step record.attempts`; `Personal folder mark.plan_id`, `Personal folder mark.file_id`; `Handover note.plan_id`, `Handover note.file_id`, `Handover note.text`; `HR connector.id`, `HR connector.name`, `HR connector.preset`, `HR connector.field_mapping`, `HR connector.state`, `HR connector.secret_encrypted`; `HR event.connector_id`, `HR event.event_id`, `HR event.type`, `HR event.signature_valid`, `HR event.status`, `HR event.duplicate_count`, `HR event.last_callback_body`; `Callback delivery.hr_event_id`, `Callback delivery.plan_id`, `Callback delivery.url`, `Callback delivery.payload`, `Callback delivery.state`, `Callback delivery.attempts`, `Callback delivery.next_attempt_at`
- [X] T009 [P] Create entities and mappers in `apps/offboarding/lib/Db/` for `Plan`, `PlanStep`, `PersonalFolderMark`, `Note` (`PlanMapper.php`, `PlanStepMapper.php`, `PersonalFolderMarkMapper.php`, `NoteMapper.php`), typed to the columns in `data-model.md` `Offboarding plan`, `Plan step record`, `Personal folder mark` and `Handover note`
- [X] T010 [P] Create entities and mappers in `apps/offboarding/lib/Db/` for `Connector`, `HrEvent`, `Callback` (`ConnectorMapper.php`, `HrEventMapper.php`, `CallbackMapper.php`), typed to the columns in `data-model.md` `HR connector`, `HR event` and `Callback delivery`
- [X] T011 Create `apps/offboarding/lib/Service/SettingsService.php` reading and writing three admin values through `OCP\IAppConfig`: "team leads can start offboarding" (default on, FR-010), default cutoff time (18:00, FR-002), and out-of-office template (default text in FR-051)
- [X] T012 [P] Create exceptions in `apps/offboarding/lib/Exception/`: `PlanRefusedException.php`, `CutoffStepException.php`, `EventRejectedException.php` (the last carries the HTTP status used by `HrEventController`: 400, 401, 404 or 503)
- [X] T013 [P] Create `apps/offboarding/lib/Service/AuditService.php` that dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` through `OCP\EventDispatcher\IEventDispatcher`, with the actor set to a user ID, the CLI user, or a connector ID (FR-053); reuse the existing event class unchanged
- [X] T014 [P] Test `apps/offboarding/tests/Unit/Service/AuditServiceTest.php`: a user actor and a connector actor each produce one dispatched event carrying that actor
- [X] T015 Create `apps/offboarding/lib/Service/PlanPermissionService.php` with `canStart`, `canEdit`, `canCancel`, `canView`, `canRetry`, `canConfirm`, following the permissions table in `spec.md` (Assumptions). Team-lead scope uses `OCP\IGroupManager::getSubAdmin()`. The "could already disable" rule calls the same check that `apps/settings` uses for user disabling (locate and call it, do not copy it). Team-lead start is refused when the `SettingsService` switch is off (FR-010)
- [X] T016 [P] Test `apps/offboarding/tests/Unit/Service/PlanPermissionServiceTest.php`: one case per row of the permissions table; a team lead is refused for a leaver they could not disable; a team lead is refused when the switch is off; an outsider is refused

**Checkpoint**: Foundation ready. Stories can proceed in priority order, or in parallel once the Foundational phase is done.

---

## Phase 3: User Story 1 - Start and manage an offboarding plan (Priority: P1)

**Goal**: A team lead, offboarding admin or instance admin can save, edit and cancel a plan. The leaver is notified and sees the plan in personal settings.

**Independent Test**: As a team lead of a group, start a plan for one of that group's members with a date and a successor. Confirm the plan shows the date, successor and status, that the leaver is notified, and that cancelling removes it.

### Tests for User Story 1

- [X] T017 [P] [US1] Test `apps/offboarding/tests/Unit/Service/PlanServiceTest.php`: refuses a successor equal to the leaver or a disabled successor (`Offboarding plan.successor_uid`); updates the existing open plan rather than inserting a second (`Offboarding plan.open_leaver`); sets `Offboarding plan.cutoff_at` to now when `Offboarding plan.last_working_day` is today or earlier; defaults the cutoff to 18:00 in the instance time zone (`Offboarding plan.cutoff_at`); refuses successor, date or cutoff changes once `Offboarding plan.status` is `executing` or later
- [X] T018 [P] [US1] Test `apps/offboarding/tests/Unit/Controller/PlanControllerTest.php`: a POST by `outsider` returns 403 and writes no plan row; the permission check runs before `PlanService` is called
- [X] T019 [P] [US1] Test `apps/offboarding/tests/Integration/PlanLifecycleTest.php`: saving a plan notifies the leaver in-app and by mail; cancelling removes the plan from the open list and leaves the leaver's account enabled

### Implementation for User Story 1

- [X] T020 [US1] Create `apps/offboarding/lib/Service/PlanService.php` with `save`, `cancel` and the validation rules in `data-model.md` (Validation rules). Permission check first, via `PlanPermissionService`. Fields written: `Offboarding plan.leaver_uid`, `Offboarding plan.successor_uid`, `Offboarding plan.last_working_day`, `Offboarding plan.cutoff_at`, `Offboarding plan.open_leaver`, `Offboarding plan.source`, `Offboarding plan.creator_uid`, `Offboarding plan.creator_connector_id`, `Offboarding plan.message`, `Offboarding plan.status`. State changes follow `data-model.md` Plan state machine
- [X] T021 [US1] Add to `PlanService` the activity entries for the leaver (on create and change) and the successor (when named), using `OCP\Activity\IManager` (FR-054), and the `AuditService` call on create, change and cancel (FR-053)
- [X] T022 [US1] Create `apps/offboarding/lib/Notification/Notifier.php` implementing `OCP\Notification\INotifier`. It sends the leaver an in-app notification and an email (`OCP\Mail\IMailer`) on create or change, including `Offboarding plan.message`; it also notifies the successor when named (FR-007, FR-008). Register it in `Application::register()`
- [X] T023 [US1] Create `apps/offboarding/lib/Controller/PlanController.php` for plan list, create, update and cancel. Each action calls `PlanService` and maps `PlanRefusedException` to an error response
- [X] T024 [US1] Register the plan routes in `apps/offboarding/appinfo/routes.php` for `PlanController`
- [X] T025 [US1] Create `apps/offboarding/lib/Settings/Section.php` (`OCP\Settings\IIconSection`) and `apps/offboarding/lib/Settings/Personal.php` (`OCP\Settings\ISettings`) showing the leaver's open plan (status, last working day, successor, message); register the personal section in `apps/offboarding/appinfo/info.xml`
- [X] T026 [P] [US1] Create `apps/offboarding/src/personal/PlanPanel.vue` and mount it from `apps/offboarding/src/main.ts`; it reads the plan from the plan API via `@nextcloud/router`
- [X] T027 [P] [US1] Test `apps/offboarding/src/personal/PlanPanel.spec.ts` (Vitest): renders date, successor and status from the API response; renders nothing when the user has no plan

**Checkpoint**: US1 works alone. A plan can be saved, changed, cancelled, and seen by the leaver.

---

## Phase 4: User Story 2 - Cutoff hands over the leaver's account (Priority: P1)

**Goal**: At cutoff, the account is disabled, files and shares pass to the successor, roles are handed over, out-of-office is set, and the report is sent. Each step is recorded, and a failed run can be retried from the failed step.

**Independent Test**: Create a plan whose cutoff time has passed, let the cutoff run, then check the leaver's account, the successor's Files, the shares, group memberships, out-of-office reply and report.

### Tests for User Story 2

- [X] T028 [P] [US2] Regression test `apps/files/tests/Service/OwnershipTransferServiceTest.php`: the new optional target folder name is used in move mode; a name collision adds a numeric suffix (FR-025); with the parameter omitted, copy mode still creates "Transferred from …". The test fails without the change
- [X] T029 [P] [US2] Test `apps/offboarding/tests/Unit/Service/CutoffServiceTest.php`: steps run in FR-021 order; a failure sets `failed_step` and `failure_reason`, sets the status to `failed`, and stops later steps; a retry starts at the failed step and does not repeat `done` steps (`Plan step record.state`); a second concurrent claim gets no row (conditional update on `Offboarding plan.status`); an unverified plan is not claimed (`Offboarding plan.unverified`); a missing or disabled successor fails the plan at the step that needs them
- [X] T030 [P] [US2] Test `apps/offboarding/tests/Unit/Service/Step/DisableStepTest.php`: refuses to disable the last enabled admin before any change (FR-024); order is remote wipe, then disable, then token invalidation (R-07); a failed wipe is recorded and does not stop the step (FR-023); no-op when already disabled; an admin leaver is allowed, with the `admin` membership listed for the report
- [X] T031 [P] [US2] Test `apps/offboarding/tests/Unit/Service/Step/DeletePersonalStepTest.php`: deletes marked folders with their deleted files and versions permanently, not via trash (FR-018, `Personal folder mark.file_id`); a missing folder counts as done
- [X] T032 [P] [US2] Test `apps/offboarding/tests/Unit/Service/Step/TransferFilesStepTest.php`: calls `OwnershipTransferService` in move mode with the folder "Handover from <leaver> (<cutoff date>)" (FR-025); skips nodes already in the target folder, keyed by file ID; fails when the successor is disabled (`Offboarding plan.successor_uid`)
- [X] T033 [P] [US2] Test `apps/offboarding/tests/Unit/Service/Step/TransferSharesStepTest.php`: a public link keeps its URL, password and expiry (FR-026); a share whose recipient is the successor is dropped and listed; a share on an item the successor may not share is dropped and listed (FR-027); an existing identical share counts as done
- [X] T034 [P] [US2] Test `apps/offboarding/tests/Unit/Service/Step/IncomingSharesStepTest.php`: a share from a member of one of the leaver's groups moves to the successor; any other incoming share notifies the sharer with "Re-share with successor", and the leaver's access ends (FR-028)
- [X] T035 [P] [US2] Test `apps/offboarding/tests/Unit/Service/Step/RolesStepTest.php`: the successor is added to every group the leaver belonged to and receives every group-admin assignment; the `admin` group is not handed over; the leaver keeps memberships (FR-029); a rerun changes nothing
- [X] T036 [P] [US2] Test `apps/offboarding/tests/Unit/Service/Step/OutOfOfficeStepTest.php`: upserts the leaver's absence with first day equal to the cutoff date and last day `9999-12-31` (R-08); fills `<name>`, `<organisation>` and `<successor>` in the template (FR-030, FR-051)
- [X] T037 [P] [US2] Test `apps/offboarding/tests/Unit/Service/ReportServiceTest.php`: the report contains counts and sizes only and never a personal folder name (FR-019, FR-033); the JSON is stored in `Offboarding plan.report`
- [X] T038 [P] [US2] Integration test `apps/offboarding/tests/Integration/CutoffIntegrationTest.php`: a full cutoff of a leaver with files, a public link, a user share and group memberships; file IDs are preserved, the public link still works, the successor owns the files, the account is disabled and its sessions are gone (SC-002, SC-005, SC-006)
- [X] T039 [P] [US2] Integration test `apps/offboarding/tests/Integration/CutoffRetryTest.php`: a successor with a full quota fails the plan at `transfer_files`; after the quota is restored, retry completes without repeating the disable step and without duplicate audit entries (quickstart scenario 2)

### Implementation for User Story 2

- [X] T040 [US2] Extend `apps/files/lib/Service/OwnershipTransferService.php` `transfer()` with an optional target folder name. The default keeps current behaviour. Add the numeric suffix on collision in the successor's root (FR-025, R-02). This is the only change to `apps/files`
- [X] T041 [US2] Create `apps/offboarding/lib/Service/Step/StepInterface.php` with `run(Plan $plan): StepOutcome`. `StepOutcome` records `done` or `skipped` and an optional reason. Every step is idempotent (R-06)
- [X] T042 [US2] Create `apps/offboarding/lib/Service/CutoffService.php`. It runs the steps in `CutoffStep` order. It claims a plan with a conditional update on `Offboarding plan.status` (from `scheduled` or `in_handover` to `executing`, and only when `Offboarding plan.unverified` is false). It writes a `Plan step record` before and after each step (`state`, `attempts`, `started_at`, `finished_at`, `reason`). On failure it sets `Offboarding plan.failed_step` and `Offboarding plan.failure_reason`, sets the status to `failed`, and notifies the creator and admins (FR-022). It maintains `Offboarding plan.current_step`, `cutoff_started_at` and `completed_at`, and writes audit and activity entries per step (FR-031). `retry()` accepts only `failed` plans, refuses a missing or disabled successor and an unverified plan, and checks `PlanPermissionService::canRetry` first
- [X] T043 [US2] Create `apps/offboarding/lib/BackgroundJob/CutoffRunnerJob.php` as a `TimedJob` with a 5-minute interval. It first moves `scheduled` plans to `in_handover` once the last working day has started in the instance time zone, then runs the due plans (status and `cutoff_at`) through `CutoffService`. Register it from a repair step in `apps/offboarding/lib/Migration/RegisterJobs.php`
- [X] T044 [US2] Create `apps/offboarding/lib/Service/Step/DisableStep.php`. Run the last-admin check first (FR-024). Request a remote wipe for each `OCP\Authentication\Token\IWipeableToken` (a failure is recorded and does not stop the step). Call `IUser::setEnabled(false)`. Invalidate every token of the user through `OC\Authentication\Token\IProvider::invalidateTokenById` (R-07)
- [X] T045 [US2] Create `apps/offboarding/lib/Service/Step/DeletePersonalStep.php`. Delete each `Personal folder mark` folder (by `Personal folder mark.file_id`) with its deleted files and versions, bypassing the trash, and remove the matching `Handover note` rows. A missing folder counts as done
- [X] T046 [US2] Create `apps/offboarding/lib/Service/Step/TransferFilesStep.php`. Call `OCA\Files\Service\OwnershipTransferService::transfer()` in move mode with the target folder name, after checking `Offboarding plan.successor_uid`. Skip nodes already in the target, keyed by file ID (R-06)
- [X] T047 [US2] Create `apps/offboarding/lib/Service/Step/TransferSharesStep.php`. Re-create the leaver's shares as the successor through `OCP\Share\IManager`: user, group, email, federated and public link. Public links keep URL, password and expiry. Drop and list shares whose recipient is the successor (FR-026), and shares on items the successor may not share (FR-027). Treat an existing identical share as done
- [X] T048 [US2] Create `apps/offboarding/lib/Service/Step/IncomingSharesStep.php`. Move shares from members of the leaver's groups to the successor, the same way ownership transfer does. For every other incoming share, notify the sharer and end the leaver's access (FR-028)
- [X] T049 [US2] Create `apps/offboarding/lib/Service/Step/RolesStep.php`. Add the successor to each group the leaver belonged to (`OCP\IGroup::addUser()`, checked first) and give each group-admin assignment to the successor. Skip the `admin` group. Leave the leaver's memberships in place (FR-029)
- [X] T050 [US2] Create `apps/offboarding/lib/Service/Step/OutOfOfficeStep.php`. Call `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence()` for the leaver, with first day = cutoff date, last day `9999-12-31` (R-08), and the template from `SettingsService` with placeholders filled (FR-030)
- [X] T051 [US2] Create `apps/offboarding/lib/Service/ReportService.php` and `apps/offboarding/lib/Service/Step/ReportStep.php`. The report has counts and sizes for files moved, shares re-created and dropped (with reasons), incoming shares, groups and group-admin roles, the `admin` group, personal folders, failed wipes and retried steps (FR-033). It is stored in `Offboarding plan.report` and sent in-app and by email to the creator and the successor. For HR plans it goes to the successor and offboarding admins (FR-032). PDF comes in US4
- [X] T052 [US2] Extend `apps/offboarding/lib/Notification/Notifier.php` with cutoff-completed and cutoff-failed notifications for the creator, the successor and admins (FR-022, FR-032)
- [X] T053 [US2] Wire the eight step classes into `CutoffService` in the `CutoffStep` order and check that `Application::register()` supplies them through the DI container

**Checkpoint**: US1 and US2 together complete a leaver's cutoff end-to-end. This is the MVP.

---

## Phase 5: User Story 3 - Successor previews the leaver's files before the last day (Priority: P2)

**Goal**: From the moment a plan is saved, the successor sees a read-only "Handover from <leaver>" folder in the root of their Files, with the leaver's files, deleted files and versions. Notes show in the sidebar.

**Independent Test**: Save a plan naming a successor, then open Files as the successor and check the preview. Change a file as the leaver and confirm the change is visible in the preview without a sync job.

### Tests for User Story 3

- [X] T054 [P] [US3] Test `apps/offboarding/tests/Unit/Mount/PersonalFilterWrapperTest.php`: personal folders are hidden from listing, lookup and existence checks, and so are their deleted files and versions (FR-016, `Personal folder mark.file_id`); other entries are unaffected
- [X] T055 [P] [US3] Test `apps/offboarding/tests/Unit/Mount/HandoverMountProviderTest.php`: mounts only for the successor of a plan in `scheduled` or `in_handover`; not for any other user; disappears when cutoff starts (FR-011, US3 scenario 6); writes are refused (FR-013)
- [X] T056 [P] [US3] Test `apps/offboarding/tests/Unit/Listener/BeforeShareCreatedListenerTest.php`: a public link on a preview node is refused; user, group, email and federated shares are allowed (FR-013, R-04)
- [X] T057 [P] [US3] Integration test `apps/offboarding/tests/Integration/PreviewIntegrationTest.php`: a change by the leaver is visible to the successor without a sync (FR-012); a share the successor makes in the preview carries over; rename, move and delete are refused
- [X] T058 [P] [US3] Test `apps/offboarding/tests/Unit/Service/NoteServiceTest.php`: only the leaver can write notes; text is limited per `Handover note.text`; the successor can read notes on non-personal preview folders only
- [X] T059 [P] [US3] Test `apps/offboarding/src/sidebar/HandoverNoteTab.spec.ts` (Vitest): the note for the selected folder is shown; the successor sees it read-only; no note is shown for other folders

### Implementation for User Story 3

- [X] T060 [US3] Create `apps/offboarding/lib/Mount/HandoverMountProvider.php` implementing `OCP\Files\Config\IMountProvider`. It mounts the leaver's files root as "Handover from <leaver display name>" in the successor's root, while the plan status is `scheduled` or `in_handover` (`Offboarding plan.status`). Register it in `Application::boot()` through `IMountProviderCollection::registerProvider()`, as `apps/files_sharing` does
- [X] T061 [US3] Create `apps/offboarding/lib/Mount/PersonalFilterWrapper.php`, a storage wrapper on `OC\Files\Storage\Wrapper\Wrapper` that hides personal folders (T054). Combine it with `OC\Files\Storage\Wrapper\PermissionsMask` set to read and share only (FR-013, R-03)
- [X] T062 [US3] Create `apps/offboarding/lib/Listener/BeforeShareCreatedListener.php` that refuses public-link shares for nodes inside a handover mount. Register it in `Application::register()` for `OCP\Share\Events\BeforeShareCreatedEvent` (R-04)
- [X] T063 [US3] Create `apps/offboarding/lib/Service/NoteService.php`. Only the leaver writes notes (checked with `PlanPermissionService` first). Text length is checked against `Handover note.text`. Read access follows `PlanPermissionService::canView`. Fields: `Handover note.plan_id`, `Handover note.file_id`, `Handover note.updated_at`
- [X] T064 [US3] Create `apps/offboarding/lib/Controller/NoteController.php` and its routes in `appinfo/routes.php`: read and write the note for a folder
- [X] T065 [US3] Create `apps/offboarding/src/sidebar/HandoverNoteTab.vue`, a Files sidebar tab modelled on `apps/files_versions/src/sidebar_tab.ts`, and register it in `src/main.ts`. The leaver can edit; the successor sees it read-only
- [X] T066 [US3] Gate R-03: check whether trash and versions can reach the preview through `apps/files_trashbin/lib/Trash/ITrashBackend.php` and `apps/files_versions/lib/Versions/IVersionBackend.php`. If they can, add them to the preview with personal folders filtered out. If not, record the reduced scope in `specs/001-offboarding-handover/research.md` (R-03) and keep the quickstart "known gap" note

**Checkpoint**: The preview works in Files on the web, desktop and mobile clients, and the handover sidebar note works.

---

## Phase 6: User Story 4 - Leaver marks private folders and downloads them (Priority: P2)

**Goal**: The leaver marks folders as personal. They are hidden from the successor and deleted permanently at cutoff. Before cutoff the leaver can download them as one archive and receives a reminder three days before cutoff.

**Independent Test**: As the leaver, mark a folder and a nested folder as personal. As the successor, confirm neither appears in the preview and only a count and total size are shown for personal folders. Run the cutoff and confirm the folders are gone from the leaver's storage, including deleted files and versions.

### Tests for User Story 4

- [X] T067 [P] [US4] Test `apps/offboarding/tests/Unit/Service/PersonalFolderServiceTest.php`: marking and unmarking work until cutoff starts and are refused after; only the leaver can mark; the summary returns count and total size only, never names (FR-019, `Personal folder mark.marked_at`)
- [X] T068 [P] [US4] Test `apps/offboarding/tests/Unit/Controller/PersonalFolderControllerTest.php`: the archive is refused for anyone except the leaver; the summary endpoint returns counts only
- [X] T069 [P] [US4] Test `apps/offboarding/tests/Unit/BackgroundJob/ReminderJobTest.php`: the reminder is sent once, three days before cutoff, with the archive link (FR-020)
- [ ] T070 [P] [US4] Test `apps/offboarding/tests/Unit/Service/ReportPdfTest.php`: the rendered report HTML and PDF contain the counts and never a personal folder name (FR-033)
- [X] T071 [P] [US4] Integration test `apps/offboarding/tests/Integration/PersonalFoldersCutoffTest.php`: a personal folder and its nested folder, with their deleted files and versions, are removed at cutoff and are not in any trash (FR-018)
- [X] T072 [P] [US4] Test `apps/offboarding/src/files/markPersonalAction.spec.ts` (Vitest): the action is offered only on the leaver's own folders before cutoff

### Implementation for User Story 4

- [X] T073 [US4] Gate R-09: confirm the `dompdf/dompdf` license from its LICENSE file and its live Packagist page, then record the result in `specs/001-offboarding-handover/research.md` (R-09). The contributor confirms before the dependency is added in T079
- [X] T074 [US4] Create `apps/offboarding/lib/Service/PersonalFolderService.php`. Mark and unmark by `Personal folder mark.file_id` (unique per `Personal folder mark.plan_id`), refused after cutoff starts. Summary gives count and total size. Folder names are read from the filecache at request time, not stored (`data-model.md` `Personal folder mark`)
- [X] T075 [US4] Create `apps/offboarding/lib/Controller/PersonalFolderController.php` and its routes: mark, unmark, summary, and archive download (leaver only)
- [X] T076 [US4] Implement the personal archive as one ZIP of the personal folders. Find and reuse the existing ZIP streaming helper in the repository before writing one (AGENTS.md reuse rule)
- [X] T077 [US4] Create `apps/offboarding/lib/BackgroundJob/ReminderJob.php` as a daily `TimedJob`. Three days before cutoff, notify the leaver through `Notifier` with the archive link (FR-020). Register it in `RegisterJobs.php`
- [X] T078 [P] [US4] Create `apps/offboarding/src/files/markPersonalAction.ts`, a Files action registered through `@nextcloud/files` `registerFileAction` to mark and unmark a folder as personal
- [ ] T079 [US4] After T073 is confirmed: add `dompdf/dompdf` to `apps/offboarding/composer/composer.json`, run Composer, and extend `ReportService` with HTML-to-PDF rendering from `apps/offboarding/templates/report.php`. Add a PDF download route to `PlanController` for the creator, the successor and, for HR plans, offboarding admins (FR-032). The permission check runs before the download

**Checkpoint**: Personal folders are hidden from the preview from the moment they are marked, removed at cutoff, and the leaver can download them.

---

## Phase 7: User Story 5 - Sharers decide who receives their file next (Priority: P2)

**Goal**: When a file was shared with the leaver by someone outside their groups, the sharer is told at cutoff and can share the item with the successor in one click.

**Independent Test**: Share a file from one user to the leaver, run the cutoff, then as the sharer use the notification to share the file with the successor.

### Tests for User Story 5

- [X] T080 [P] [US5] Test `apps/offboarding/tests/Unit/Service/ReshareServiceTest.php`: the successor receives the same file with the permissions the sharer gave the leaver; only the original sharer can act (permission check first); the notification stays until dismissed (US5 scenario 3)
- [X] T081 [P] [US5] Test `apps/offboarding/tests/Unit/Notification/ReshareNotifierTest.php`: the notification carries the "Re-share with successor" action and is not dismissed automatically

### Implementation for User Story 5

- [X] T082 [US5] Create `apps/offboarding/lib/Service/ReshareService.php`. It checks that the caller is the original sharer and that the leaver's share record exists (from `IncomingSharesStep`), then creates the successor's share with the original permissions in one step
- [X] T083 [US5] Extend `apps/offboarding/lib/Notification/Notifier.php` with the re-share notification and its action. Create `apps/offboarding/lib/Controller/ReshareController.php` and its route for the action

**Checkpoint**: A sharer can re-share a file with the successor after cutoff.

---

## Phase 8: User Story 6 - HR system drives plans through signed events (Priority: P2)

**Goal**: An instance admin creates an HR connector. Signed events create, update or cancel plans exactly as manual plans would. A connector starts in Setup and becomes Live on the first correctly signed event.

**Independent Test**: Create a connector, send a sample `leaver.created` event, confirm the plan appears labelled with the connector. Send the same event ID again and confirm nothing changes. Send a `leaver.updated` with a new date, then a `leaver.cancelled`.

### Tests for User Story 6

- [X] T084 [P] [US6] Test `apps/offboarding/tests/Unit/Service/SignatureVerifierTest.php`: HMAC-SHA256 over the timestamp, a dot, and the raw body (contracts/hr-connector-api.md); uses `hash_equals`; rejects a timestamp more than five minutes from server time in either direction (FR-041); rejects a malformed header
- [X] T085 [P] [US6] Test `apps/offboarding/tests/Unit/Service/ConnectorServiceTest.php`: Setup moves to Live on the first valid signature (FR-044); Live rejects unsigned events with `EventRejectedException` (401); Paused rejects with 503 (FR-046); rotating the secret keeps Live; the secret is returned once and stored encrypted (FR-045, `HR connector.secret_encrypted`); deleting a connector does not cancel its plans (FR-046)
- [X] T086 [P] [US6] Test `apps/offboarding/tests/Unit/Service/HrEventServiceTest.php`: a duplicate `HR event.event_id` returns the existing row and increments `HR event.duplicate_count` (FR-036); an email matching zero or two accounts gives `unmatched` (FR-037); `leaver.updated` or `leaver.cancelled` with no open plan gives `not_applicable` with a reason (FR-039); an event after cutoff gives `not_applicable`; an unsigned Setup event creates an unverified plan (FR-042); an event for a leaver with an open manual plan changes the plan's source to the connector (Edge Cases); `leaver.cancelled` cancels the plan
- [X] T087 [P] [US6] Test `apps/offboarding/tests/Unit/Controller/HrEventControllerTest.php`: responses per `contracts/hr-connector-api.md` for 202 with plan ID, 202 unmatched without plan ID, 200 duplicate, 400 malformed body, 401 Live with a bad signature, 404 unknown connector, 503 paused; the raw body is read before JSON parsing
- [X] T088 [P] [US6] Integration test `apps/offboarding/tests/Integration/UnverifiedPlanTest.php`: an unverified plan does not run cutoff until an instance or offboarding admin confirms it (FR-043)
- [X] T089 [P] [US6] Test `apps/offboarding/src/admin/ConnectorList.spec.ts` (Vitest): shows each connector's state and event URL; the secret is not shown after creation

### Implementation for User Story 6

- [X] T090 [US6] Create `apps/offboarding/lib/Service/SignatureVerifier.php` per `contracts/hr-connector-api.md` and R-10. It decrypts the secret through `OCP\Security\ICrypto`. Do not enable Live mode in production until gate T091 is closed
- [ ] T091 [US6] Gate R-10: confirm with design partners the FR-041 change (timestamp covered by the HMAC), and record the outcome in `specs/001-offboarding-handover/research.md`. Setup-mode processing (T093) does not wait for this gate
- [X] T092 [US6] Create `apps/offboarding/lib/Service/ConnectorService.php`: create (opaque 32-character ID and secret from `OCP\Security\ISecureRandom`, secret encrypted with `ICrypto` and shown once), rotate, pause, delete, and state transitions. Fields: `HR connector.id`, `HR connector.name`, `HR connector.preset`, `HR connector.field_mapping`, `HR connector.state`, `HR connector.default_callback_url`, `HR connector.created_by`. Permission check first (instance and offboarding admins)
- [X] T093 [US6] Create `apps/offboarding/lib/Service/HrEventService.php`: store each event with its dedupe, case-insensitive email matching, type handling, unverified flag in Setup, and create, update or cancel through `PlanService`. Set the plan's source and creator. Fields: `HR event.connector_id`, `HR event.event_id`, `HR event.type`, `HR event.raw_payload`, `HR event.signature_valid`, `HR event.status`, `HR event.reason`, `HR event.plan_id`, `HR event.callback_url`, `HR event.duplicate_count`; plan fields `Offboarding plan.unverified`, `Offboarding plan.source`, `Offboarding plan.creator_connector_id`. Keep at most 500 events per connector (FR-051)
- [X] T094 [US6] Create `apps/offboarding/lib/Controller/HrEventController.php`: public `POST /hr/{connectorId}/events` and `GET /hr/{connectorId}/events/{eventId}`. It reads the raw body before JSON parsing and calls `SignatureVerifier` before any change. Responses follow the contract
- [X] T095 [US6] Register the two HR routes in `apps/offboarding/appinfo/routes.php` as public, without session or CSRF requirements
- [X] T096 [US6] Create `apps/offboarding/lib/Controller/ConnectorController.php` for admin connector create, list, pause, delete, rotate, send test event, and delivery log. Each action's permission check runs in `ConnectorService` before the change
- [X] T097 [US6] Add `PlanService::confirm` (permission `PlanPermissionService::canConfirm`) and its route, to clear the unverified flag (FR-043)
- [X] T098 [US6] Create `apps/offboarding/src/admin/ConnectorList.vue` and `apps/offboarding/src/admin/DeliveryLog.vue`: connector state, event URL, "Send test event", and the delivery log (last 500 events per connector, with payload, status and last callback result)

**Checkpoint**: HR events create, update and cancel plans in Setup and Live modes.

---

## Phase 9: User Story 7 - HR system receives status callbacks or polls for status (Priority: P3)

**Goal**: Each status change of an HR-created plan is posted to the HR system's callback URL. Failed callbacks are retried for 24 hours. The HR system can poll for status, including the last callback attempt.

**Independent Test**: Create an HR-sourced plan with a callback URL pointing to a test receiver. Confirm a callback arrives on each status change, that a failing receiver triggers retries, and that polling returns the status and the last callback attempt.

### Tests for User Story 7

- [X] T099 [P] [US7] Test `apps/offboarding/tests/Unit/Service/CallbackServiceTest.php`: the payload holds only `event_id`, `plan_id`, `status`, `step` and `message` (FR-047); the event's URL is used only when the event was signed, otherwise the connector default (FR-047, FR-048); a non-absolute or non-http(s) URL is rejected; retries are scheduled at 1, 5 and 15 minutes, then hourly, and the row is abandoned after 24 hours (FR-049); the stored body is at most 2048 bytes (FR-050)
- [X] T100 [P] [US7] Test `apps/offboarding/tests/Unit/BackgroundJob/CallbackDispatcherJobTest.php`: sends only due `pending` rows; prunes `delivered` rows after 24 hours
- [X] T101 [P] [US7] Integration test `apps/offboarding/tests/Integration/StatusEndpointTest.php`: `GET` returns the callback data plus `last_callback`; it is authenticated with the same signature as submission (FR-050)

### Implementation for User Story 7

- [X] T102 [US7] Create `apps/offboarding/lib/Service/CallbackService.php`: enqueue on each status change of a connector plan; validate the URL; send through `OCP\Http\Client\IClientService` with redirects followed; reschedule per FR-049; record `HR event.last_callback_at`, `HR event.last_callback_status` and `HR event.last_callback_body`. Fields: `Callback delivery.url`, `Callback delivery.payload`, `Callback delivery.state`, `Callback delivery.attempts`, `Callback delivery.first_attempt_at`, `Callback delivery.next_attempt_at`, `HR event.callback_url`, `HR connector.default_callback_url`
- [X] T103 [US7] Create `apps/offboarding/lib/BackgroundJob/CallbackDispatcherJob.php` as a `TimedJob` every minute; delete `delivered` rows older than 24 hours. Register it in `RegisterJobs.php`
- [X] T104 [US7] Hook status changes in `PlanService` and `CutoffService` so that each transition of a plan with `Offboarding plan.creator_connector_id` set enqueues a callback (FR-047)
- [X] T105 [US7] Extend the `GET` status response in `HrEventController` with `status`, `step`, `message`, `last_callback`, and `reason` for unmatched or not-applicable events (contract section 2)

**Checkpoint**: HR systems receive callbacks and can poll for status.

---

## Phase 10: User Story 8 - Administrators configure, audit and operate the feature (Priority: P3)

**Goal**: The Offboarding admin section can be delegated. Administrators can set the switch, the default cutoff and the out-of-office template, manage connectors, and use the CLI to list plans and connectors and retry a failed plan.

**Independent Test**: As a delegated offboarding admin, change the default cutoff and the out-of-office text, create a connector, send a test event and check the delivery log. Then run the list and retry commands.

### Tests for User Story 8

- [X] T106 [P] [US8] Test `apps/offboarding/tests/Unit/Settings/AdminTest.php`: the section is delegable; a delegated group member can manage plans, connectors and the delivery log but not other administration settings (FR-051, US8 scenario 1)
- [X] T107 [P] [US8] Test `apps/offboarding/tests/Unit/Command/ListPlansTest.php` and `apps/offboarding/tests/Unit/Command/ListConnectorsTest.php`: the columns match `contracts/occ-commands.md`; no name, note or file name is printed; the connector secret is never printed (FR-019, FR-045)
- [X] T108 [P] [US8] Test `apps/offboarding/tests/Unit/Command/RetryPlanTest.php`: refuses a plan that is not `failed`, a missing or disabled successor, and an unverified plan (exit 1 with the reason on stderr); a successful retry writes an audit entry with actor `occ` (FR-052, FR-053)
- [X] T109 [P] [US8] Integration test `apps/offboarding/tests/Integration/AuditCoverageTest.php`: a plan change, each cutoff step outcome, and each connector create, pause, delete, rotate and state change produce an audit entry with an actor or connector (FR-053, SC-010)

### Implementation for User Story 8

- [X] T110 [US8] Create `apps/offboarding/lib/Settings/Admin.php` implementing `OCP\Settings\IDelegatedSettings`, register it in `info.xml` under the admin settings, and create `apps/offboarding/src/admin/AdminSettings.vue` with the switch, default cutoff, out-of-office template, connector list (T098) and delivery log (T098)
- [X] T111 [US8] Create `apps/offboarding/lib/Command/ListPlans.php` for `occ offboarding:plan:list` with `--status` and `--output=table|json`, per `contracts/occ-commands.md`
- [X] T112 [US8] Create `apps/offboarding/lib/Command/RetryPlan.php` for `occ offboarding:plan:retry <planId>`, which calls `CutoffService::retry()` and returns exit code 0 or 1
- [X] T113 [US8] Create `apps/offboarding/lib/Command/ListConnectors.php` for `occ offboarding:connector:list` with `--output=table|json`
- [X] T114 [US8] Register the three commands in `apps/offboarding/appinfo/info.xml` under `<commands>`

**Checkpoint**: Every administrative action is available in the UI and the CLI, and is audited.

---

## Phase 11: Polish and Cross-Cutting Concerns

**Purpose**: Verification across stories, and the checks AGENTS.md requires

- [ ] T115 Run `build/autoloaderchecker.sh` after all new PHP files are added, and regenerate the app's Composer autoload
- [ ] T116 Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding` and `NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding`, and fix failures
- [ ] T117 Run `npm run test` for the new Vitest specs in `apps/offboarding/src/` and run the linter on `apps/offboarding/src/`
- [X] T118 Check that every new file carries the AGPL-3.0-or-later SPDX header, and that no code comment documents process or progress (AGENTS.md)
- [X] T119 Check that personal folder names and contents never reach activity entries, reports, callbacks, API responses or logs (FR-019) in `apps/offboarding/lib/Service/ReportService.php`, `CallbackService.php`, `PlanService.php` and the activity code
- [ ] T120 Gate R-11: FR-055 telemetry. Do not start until a maintainer names the opt-in telemetry API. Then add counters in `apps/offboarding/lib/Service/TelemetryService.php`
- [ ] T121 Run quickstart scenarios 1 to 9 (`specs/001-offboarding-handover/quickstart.md`) on a live Nextcloud 36 instance. The contributor repeats them; this task records the results
- [ ] T122 Gate R-08(a): confirm on a live instance with the Mail app that the out-of-office reply reaches a disabled account. If not, raise it with the Mail app maintainers. Record the result in `specs/001-offboarding-handover/research.md`
- [ ] T123 Gate R-08(b): confirm the Absence UI in `apps/dav` shows `9999-12-31` as no end date. If not, record the fallback (a nullable `lastDay` change in `apps/dav`, which is a separate PR) in `specs/001-offboarding-handover/research.md`

---

## Dependencies and Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories
- **US1 (Phase 3)**: depends on Foundational only
- **US2 (Phase 4)**: depends on US1 (plans must exist)
- **US3 (Phase 5)**: depends on US1; the preview end at cutoff (FR-015) also needs US2
- **US4 (Phase 6)**: depends on US1 (marks belong to plans); the deletion at cutoff needs T045 in US2; the PDF (T079) needs T051 in US2
- **US5 (Phase 7)**: depends on US2 (`IncomingSharesStep`, T048)
- **US6 (Phase 8)**: depends on US1 and US2 (HR plans run through the cutoff)
- **US7 (Phase 9)**: depends on US6 (connector plans and events)
- **US8 (Phase 10)**: depends on US1 (plan list), US2 (retry) and US6 (connector admin UI)
- **Polish (Phase 11)**: depends on all stories

### Story Dependencies

- US1 is the entry point for everything else.
- US3 and US4 can run in parallel with US2 once US1 is done, but the cutoff-related parts of US3 and US4 wait for US2.
- US5, US6 and US8 each have one story dependency on US2 or US6, as listed above.

### Within Each Story

- Tests come first and must fail before the implementation they cover.
- Models and entities before services; services before controllers and routes; routes before UI.

### Parallel Opportunities

- Phase 1: T002 to T005 touch different files.
- Phase 2: T007, T009, T010, T012, T013 and T014 can run in parallel with one another.
- Within each story: all test tasks marked [P] run in parallel.
- Across stories: after Phase 2, separate developers can take US1, then US3 and US4 once US1 is merged.

---

## Parallel Example: User Story 2

```text
# Write the step tests together (different files):
T030 DisableStepTest, T031 DeletePersonalStepTest, T032 TransferFilesStepTest,
T033 TransferSharesStepTest, T034 IncomingSharesStepTest, T035 RolesStepTest,
T036 OutOfOfficeStepTest, T037 ReportServiceTest

# Then the step classes, also in parallel:
T044 DisableStep, T045 DeletePersonalStep, T046 TransferFilesStep,
T047 TransferSharesStep, T048 IncomingSharesStep, T049 RolesStep, T050 OutOfOfficeStep
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2 (Setup and Foundational)
2. Phase 3 (US1) and Phase 4 (US2)
3. Stop and validate with quickstart scenarios 1 and 2. A plan that does not hand over the account gives no outcome, which is why US2 is part of the MVP and not just US1.

### Incremental Delivery (mapping to plan.md's PR plan)

1. **PR 1, Foundation**: Phases 1 and 2, Phase 3 (US1), and T013 to T016 for audit and permissions
2. **PR 2, Preview**: Phase 5 (US3), including the gate T066
3. **PR 3, Cutoff engine and file, share and role steps**: Phase 4 (US2) except T050; Phase 7 (US5)
4. **PR 4, Personal folders, out-of-office and PDF**: Phase 6 (US4), T050, and T079
5. **PR 5, HR connector and callbacks**: Phase 8 (US6) and Phase 9 (US7)
6. **PR 6, Administration and telemetry**: Phase 10 (US8), and T120 once gate R-11 closes

Each PR gets its own tests and live validation, and is reviewed alone. Recommend a maintainer discussion ticket before PR 1 (plan.md Constitution Check) so the direction is agreed before code is written.
