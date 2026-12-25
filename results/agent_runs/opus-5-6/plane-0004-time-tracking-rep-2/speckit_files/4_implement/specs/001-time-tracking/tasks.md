# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature and plan.md defines a test strategy. `apps/web` has no test runner, so its testable logic goes in `packages/utils`, `packages/services` and `packages/blocks`; web screens are checked with the quickstart scenarios.

**Organization**: One phase per user story, in spec priority order. Phases 2–10 match the plan's delivery phases 0–8, and Phase 11 matches delivery phase 9. Each phase is one pull request against `preview`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- `R1`–`R17` are sections of research.md; `FR-…` and `SC-…` are in spec.md
- `data-model.md: Entity.field` cites the canonical definition of a field. Implement its type, constraints and nullability from there; tasks do not repeat them

## Rules for every task

- Business rules go in `apps/api/plane/utils/time_tracking/`. Views and tasks parse input, call that package and serialize; they never write time-tracking models directly.
- Entry writes follow the lock order and re-checks in R3. Background tasks are queued in `transaction.on_commit`.
- Any new route is added to the permission matrix (T011) in the same change, otherwise that test fails.
- New `.py`, `.ts` and `.tsx` files carry the `COPYRIGHT.txt` header.
- No user-visible web string is hard-coded. English keys go in `packages/i18n/src/locales/en/time-tracking.json` with the screen that uses them; each phase ends with a translation task.
- Migrations are generated with `cd apps/api && uv run python manage.py makemigrations db -n <name>` and committed with `apps/api/migrations_lockfile.txt`.

---

## Phase 1: Setup

**Purpose**: Empty packages, test runner and namespace that later tasks fill

- [X] T001 [P] Create the package `apps/api/plane/utils/time_tracking/__init__.py`, the view package `apps/api/plane/app/views/time_tracking/__init__.py` and the test package `apps/api/plane/tests/unit/time_tracking/__init__.py`
- [X] T002 [P] Add vitest to `packages/utils`: `"test": "vitest run"` and `"vitest": "catalog:"` in `packages/utils/package.json`, following `packages/services/package.json`; update `pnpm-lock.yaml`
- [X] T003 [P] Register the `time-tracking` namespace in `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/*/time-tracking.json` in all 22 locale directories with identical keys (section title and the five navigation labels), using the `translate` skill
- [X] T004 [P] Add a `plane.time_tracking` logger to `LOGGING` in `apps/api/plane/settings/production.py` and `apps/api/plane/settings/local.py` (R17)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Access rules, errors, settings, audit, notification support, feature switch and an empty Time section (delivery phase 0)

**⚠️ CRITICAL**: No user story can start before this phase is complete

### Models

- [X] T005 Extend `Project` in `apps/api/plane/db/models/project.py` (data-model.md: `Project.is_time_tracking_enabled`, `Project.client_name`, `Project.client_key`, `Project.is_time_billable_by_default`). Compute the key in `save()` and include it in `update_fields` whenever the name is saved; keep the existing timezone handling in `save()` unchanged
- [X] T006 [P] Create `WorkspaceTimeSettings`, `BillingProfile` and `TimeTrackingAuditLog` in `apps/api/plane/db/models/time_rate.py` (data-model.md: `WorkspaceTimeSettings.default_approver`, `WorkspaceTimeSettings.rounding_increment`, `WorkspaceTimeSettings.is_calendar_enabled`, `WorkspaceTimeSettings.calendar_servers`, `BillingProfile.workspace`, `BillingProfile.user`, `BillingProfile.is_billing_manager`, `BillingProfile.is_hourly_contractor`, `TimeTrackingAuditLog.workspace`, `TimeTrackingAuditLog.project`, `TimeTrackingAuditLog.actor`, `TimeTrackingAuditLog.subject_user`, `TimeTrackingAuditLog.event`, `TimeTrackingAuditLog.old_value`, `TimeTrackingAuditLog.new_value`, `TimeTrackingAuditLog.is_financial`). Protect the subject user of a billing profile (FR-042)
- [X] T007 Export the new models in `apps/api/plane/db/models/__init__.py` and generate the migration `time_tracking_foundation` in `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt` (depends on T005, T006)
- [X] T008 Add factories for guests, project roles, projects with time tracking on, `WorkspaceTimeSettings` and `BillingProfile` to `apps/api/plane/tests/factories.py`

### Tests

> Write these first and see them fail

- [X] T009 [P] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_access.py`: openable items for each role, restricted guest, own item, archived and closed items, soft-deleted or inactive project membership, workspace admin outside the project; rate viewer for admin, flagged member, flagged guest and flagged but inactive member
- [X] T010 [P] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_durations.py`, reading shared vectors from the new file `packages/utils/src/time-tracking/duration-vectors.json`: every accepted format, invalid text, half-up rounding for each increment, minimum of one increment, 24-hour limit. Skip with a clear message if the vectors file is not mounted in the container, and mount it read-only in `docker-compose-test.yml` so it is
- [X] T011 Contract test `apps/api/plane/tests/contract/app/test_time_tracking_permissions.py`: a parametrized table of route × person (non-member, restricted guest, unrestricted guest, member, lead, project admin, billing manager, workspace admin) with expected status and code. Enumerate `/time/` and `worklogs` routes from Django's resolver, as `apps/api/plane/tests/unit/views/test_routed_action_authorization.py` does, and fail if one is missing from the table
- [X] T012 [P] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_settings.py`: settings read and update, refusal of a default approver who is not an active member, audit rows, financial audit rows hidden from callers who are not rate viewers, project fields through both the web and public project APIs, `client_key` not writable or returned, feature off gives 404 `time_tracking_unavailable` everywhere
- [X] T013 [P] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_notifications.py`: list, unread count and mark-all-read include time-tracking entities; existing work item notification results are unchanged

### Shared package

- [X] T014 [P] Implement `TimeTrackingError(code, http_status, **details)` and the codes of [contracts/web-api.md](./contracts/web-api.md#conventions) in `apps/api/plane/utils/time_tracking/errors.py`
- [X] T015 Implement `apps/api/plane/utils/time_tracking/access.py` (R2, R8): `visible_issues_q`, `get_openable_issue`, `is_project_admin` (never true for a workspace guest, FR-014), `is_workspace_admin`, `is_rate_viewer`. Move `_visible_issues_q` here from `apps/api/plane/app/views/workspace/user.py` and re-import it there under its old name without changing behaviour (depends on T014)
- [X] T016 [P] Implement parsing and rounding in `apps/api/plane/utils/time_tracking/durations.py` (R6)
- [X] T017 Implement the fixed lock order in `apps/api/plane/utils/time_tracking/locking.py` as helpers that take sorted IDs, with `select_for_update(no_key=True)` for projects and issues (R3)
- [X] T018 [P] Implement `is_time_tracking_available(workspace)` in `apps/api/plane/utils/time_tracking/availability.py`, reading `ENABLE_TIME_TRACKING`; register that variable with default `0` in `apps/api/plane/utils/instance_config_variables/core.py` (R15)
- [X] T019 Implement `write_audit(...)`, `notify(...)` and `log_event(...)` in `apps/api/plane/utils/time_tracking/activity.py`. `notify` creates `Notification` rows with IDs, dates and status only and queues the email task; `log_event` accepts only IDs, codes and durations (R14, R17)
- [X] T020 Create the email task `apps/api/plane/bgtasks/time_tracking_notification_task.py` and the template `apps/api/templates/emails/notifications/time-tracking.html`; add the task to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`. Links lead to a signed-in page; no money, title or entry description appears
- [X] T021 Extend the list, unread count and mark-all-read in `apps/api/plane/app/views/notification/base.py` to include the entity names `timesheet`, `worklog`, `time_export` and `calendar_feed` (R14)

### API

- [X] T022 Implement the base view in `apps/api/plane/app/views/time_tracking/base.py`: availability and active-membership checks first, primary database only, `TimeTrackingError` mapped to the contract's error body
- [X] T023 Implement `GET W/time/me/`, `GET`/`PATCH W/time/settings/` and `GET W/time/audit-log/` in `apps/api/plane/app/views/time_tracking/settings.py` with serializers in `apps/api/plane/app/serializers/time_tracking.py`; create `apps/api/plane/app/urls/time_tracking.py` and include it in `apps/api/plane/app/urls/__init__.py`. `pending_approvals` is 0 and `are_private_calendars_available` false until US3 and US7. Lock the settings row on update (depends on T022, T015, T019)
- [X] T024 Accept `client_name`, `is_time_billable_by_default` and `is_time_tracking_enabled` in `apps/api/plane/app/serializers/project.py` and `apps/api/plane/api/serializers/project.py`, with `client_key` excluded from both; write an audit row for each change in `apps/api/plane/app/views/project/base.py` and `apps/api/plane/api/views/project.py` (FR-079, FR-082)
- [X] T025 [P] Add `is_time_tracking_enabled` to the config returned by `apps/api/plane/license/api/views/instance.py` and to `packages/types/src/instance/base.ts`

### Web and admin

- [X] T026 [P] Create `packages/types/src/time-tracking.ts` with capabilities, settings and error-code types, and export it from `packages/types/src/index.ts`
- [X] T027 Add constants in `packages/constants/src/time-tracking.ts` (error codes, SWR keys, notification entity names), export them from `packages/constants/src/index.ts`, and add the Time sidebar item to `packages/constants/src/workspace.ts` for all roles including guests (depends on T026)
- [X] T028 [P] Implement duration parsing, formatting and Monday-week helpers in `packages/utils/src/time-tracking/` with tests beside them that use `duration-vectors.json`; export from `packages/utils/src/index.ts` (depends on T002, T010)
- [X] T029 Create the settings and capabilities client in `packages/services/src/time-tracking/settings.service.ts` with a test for URLs and error codes; export from `packages/services/src/index.ts` (depends on T026)
- [X] T030 Create the root time-tracking store in `apps/web/store/time-tracking/index.ts`, register it in `apps/web/store/root.store.ts`, and add `apps/web/hooks/store/use-time-tracking.ts` (depends on T029)
- [X] T031 Create the Time section: `apps/web/app/(all)/[workspaceSlug]/(projects)/time/{layout,header,page}.tsx`, its route in `apps/web/app/routes/core.ts`, and its icon in `apps/web/components/workspace/sidebar/helper.tsx`. Hide it when the instance switch is off (depends on T027, T030)
- [X] T032 Create the workspace settings page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/` with components in `apps/web/components/time-tracking/settings/` for default approver and rounding increment. Add its entry to `packages/constants/src/settings/workspace.ts`, `packages/types/src/settings.ts`, `apps/web/components/settings/workspace/sidebar/item-icon.tsx` and `apps/web/app/routes/core.ts` (depends on T030)
- [X] T033 Create the project settings page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/time-tracking/` for the switch, client name and default billable flag. Add its entry to `packages/constants/src/settings/project.ts`, `packages/types/src/settings.ts`, `apps/web/components/settings/project/sidebar/item-icon.tsx` and `apps/web/app/routes/core.ts` (depends on T032)
- [X] T034 [P] Add the feature switch to the general form in `apps/admin/app/(all)/(dashboard)/general/form.tsx`
- [X] T035 Render time-tracking notifications without a project or issue activity in `apps/web/components/workspace-notifications/sidebar/notification-card/{item,content}.tsx`, linking to the relevant Time page; extend `packages/types/src/workspace-notifications.ts` (depends on T027)
- [X] T036 Translate the new `packages/i18n/src/locales/*/time-tracking.json` keys, and any settings navigation keys, with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check --ci`

**Checkpoint**: With the switch on, settings can be edited and an empty Time section opens. With it off, nothing is reachable. The existing notification and visibility tests pass unchanged.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: People log time with a timer or by typing a duration, and the Time tab shows who logged what

**Independent Test**: Turn time tracking on for a project, log time with the timer and by hand as a member and as a guest, and check the entries and totals on the Time tab ([quickstart 1](./quickstart.md#1-log-time-us1); its step 4 `value` check belongs to US4)

### Models for User Story 1

- [X] T037 [P] [US1] Create `Worklog` and `WorklogTimer` with their constraints and indexes in `apps/api/plane/db/models/worklog.py` (data-model.md: `Worklog.workspace`, `Worklog.project`, `Worklog.issue`, `Worklog.user`, `Worklog.timesheet`, `Worklog.date`, `Worklog.duration_minutes`, `Worklog.description`, `Worklog.is_billable`, `Worklog.source`, `Worklog.needs_correction`, `WorklogTimer.user`, `WorklogTimer.workspace`, `WorklogTimer.project`, `WorklogTimer.issue`, `WorklogTimer.status`, `WorklogTimer.started_at`, `WorklogTimer.local_date`, `WorklogTimer.stopped_at`, `WorklogTimer.elapsed_minutes`, `WorklogTimer.held_reason`)
- [X] T038 [P] [US1] Create `Timesheet` and `TimesheetActivity` in `apps/api/plane/db/models/timesheet.py`, with all status and approver columns so that every entry respects the lock from the start (data-model.md: `Timesheet.workspace`, `Timesheet.user`, `Timesheet.week_start`, `Timesheet.status`, `Timesheet.content_version`, `Timesheet.submitted_at`, `Timesheet.submitted_by`, `Timesheet.submitted_version`, `Timesheet.approver`, `Timesheet.approver_kind`, `Timesheet.fallback_reason`, `Timesheet.approved_at`, `Timesheet.approved_by`, `Timesheet.approved_version`, `Timesheet.is_self_approved`, `Timesheet.rejected_at`, `Timesheet.rejected_by`, `Timesheet.rejection_reason`, `TimesheetActivity.timesheet`, `TimesheetActivity.actor`, `TimesheetActivity.verb`, `TimesheetActivity.version`, `TimesheetActivity.worklog_id`, `TimesheetActivity.issue`, `TimesheetActivity.old_value`, `TimesheetActivity.new_value`)
- [X] T039 [US1] Export the models in `apps/api/plane/db/models/__init__.py`, generate the migration `time_tracking_worklogs` in `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`, and add factories to `apps/api/plane/tests/factories.py` (depends on T037, T038)

### Tests for User Story 1

> Write these first and see them fail

- [X] T040 [P] [US1] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_worklogs.py`: week created once, version and activity on every write, daily limit, rounding, project switched off (delete allowed, add and change refused), lost access (delete allowed, change refused), approved week refused for add, edit, move out, move in and delete, moving between projects, on-behalf changes with activity and notification
- [X] T041 [P] [US1] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_timers.py`: every transition in data-model.md, replacement when the first timer cannot be saved, under one minute, over 24 hours, crossing midnight in the person's timezone, timer in another workspace
- [X] T042 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_worklogs.py` for the Worklogs and Timer sections of [contracts/web-api.md](./contracts/web-api.md#worklogs): response shapes, error codes, refusal of `user` and `source` on `PATCH`, item-nested refusals identical to `GET I/`, entries by ID always 404, `running_elsewhere` holding only `started_at`
- [X] T043 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_deletion.py`: every route in the R4 table on an item, a parent, a bulk selection and a project, each with approved time (409, nothing deleted) and with unapproved time only (deleted, week version raised); the guard with the feature switched off; `hard_delete` afterwards. Also assert that the known deletion call sites use `deletion.py`
- [X] T044 [P] [US1] Threaded tests in `apps/api/plane/tests/unit/time_tracking/test_concurrency_worklogs.py` with `django_db(transaction=True)`: two starts, two stops, two first entries in one week, daily limit, entry write against item deletion

### Implementation for User Story 1

- [X] T045 [US1] Implement `apps/api/plane/utils/time_tracking/worklogs.py` as the only writer of `Worklog`: get-or-create week, create, update, move and delete, with checks after locking (FR-007–FR-015, R3) (depends on T039)
- [X] T046 [US1] Extend `apps/api/plane/utils/time_tracking/activity.py` with week activity rows, and add the `worklog` field, duration only and `notification=False`, to `apps/api/plane/bgtasks/issue_activities_task.py` (R14)
- [X] T047 [US1] Implement `apps/api/plane/utils/time_tracking/timers.py`: start, stop, log and discard with the user row locked first (R5) (depends on T045)
- [X] T048 [US1] Implement `delete_issues` and `delete_project` in `apps/api/plane/utils/time_tracking/deletion.py` (R4). A running timer on a deleted item becomes `held`, so its elapsed time is not lost (depends on T045)
- [X] T049 [US1] Use `deletion.py` in `apps/api/plane/app/views/issue/base.py` (single and bulk), `apps/api/plane/app/views/intake/base.py` and `apps/api/plane/app/views/project/base.py`, keeping existing side effects (depends on T048)
- [X] T050 [US1] Use `deletion.py` in `apps/api/plane/api/views/issue.py`, `apps/api/plane/api/views/intake.py` and `apps/api/plane/api/views/project.py` (depends on T048)
- [X] T051 [US1] Make `soft_delete_related_objects` in `apps/api/plane/bgtasks/deletion_task.py` skip `Worklog`, `WorklogTimer`, `Timesheet` and `TimeExport*` rows unless the root is a workspace (depends on T039)
- [X] T052 [US1] Implement the worklog and summary endpoints in `apps/api/plane/app/views/time_tracking/worklog.py`, with money-free serializers in `apps/api/plane/app/serializers/time_tracking.py` and routes in `apps/api/plane/app/urls/time_tracking.py`; add them to T011 (depends on T045)
- [X] T053 [US1] Implement the timer endpoints in `apps/api/plane/app/views/time_tracking/timer.py` with routes in `apps/api/plane/app/urls/time_tracking.py`; add them to T011 (depends on T047, T052)
- [X] T054 [US1] Add worklog and timer types to `packages/types/src/time-tracking.ts` and clients in `packages/services/src/time-tracking/{worklog,timer}.service.ts` with tests
- [X] T055 [US1] Add `apps/web/store/time-tracking/{worklog,timer}.store.ts`; the timer refreshes on window focus and every 60 s (R5) (depends on T054)
- [X] T056 [US1] Build the start/stop control, the stop form with editable duration, description and billable toggle, and the held-timer list in `apps/web/components/time-tracking/timer/`; mount it in `apps/web/components/navigation/top-navigation-root.tsx` (depends on T055)
- [X] T057 [US1] Build the Time tab in `apps/web/components/time-tracking/worklogs/` with totals, estimate, entry list, add and edit forms, on-behalf person picker for project admins and a correction flag; mount it in `apps/web/components/issues/issue-detail/issue-activity/root.tsx` for the full page and peek view (depends on T055)
- [X] T058 [US1] Warn that unapproved time will be deleted, and show the `approved_time_exists` message with hours when present, in `apps/web/components/issues/delete-issue-modal.tsx`, `apps/web/components/inbox/modals/delete-issue-modal.tsx`, `apps/web/components/core/modals/bulk-delete-issues-modal.tsx` and `apps/web/components/project/delete-project-modal.tsx`
- [X] T059 [US1] Translate the new keys in `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill and run the sync check

**Checkpoint**: US1 works on its own: time can be logged, seen and corrected, and approved time cannot be deleted

---

## Phase 4: User Story 2 - Fill in a weekly timesheet (Priority: P1)

**Goal**: A person fills in their week across projects in one grid

**Independent Test**: Open the current week, add rows by search and by each pasted format, enter hours, reload and check the grid, including entries made from the Time tab ([quickstart 2](./quickstart.md#2-fill-in-the-week-us2))

### Tests for User Story 2

- [X] T060 [P] [US2] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_references.py`: each accepted path, wrong origin, wrong workspace, malformed text, and no network call for a pasted link
- [X] T061 [P] [US2] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_timesheets.py`: cell arithmetic including 37 timer minutes with a 15-minute increment, total below other entries, clearing a cell, row removal, import limits, import twice, combined import lines
- [X] T062 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_timesheets.py` for the Timesheets section of [contracts/web-api.md](./contracts/web-api.md#timesheets): visibility (FR-018), default week in the caller's timezone, byte-identical 404 bodies for missing, other-workspace and hidden references, inaccessible rows without details, and two threads opening the same week
- [X] T063 [P] [US2] Component tests in `packages/blocks/src/timesheet-grid/timesheet-grid.test.tsx`: arrow keys, Enter, Escape, Tab, focus retention after save, row and column headers announced, read-only mode

### Implementation for User Story 2

- [X] T064 [US2] Add `TimesheetRow` to `apps/api/plane/db/models/timesheet.py` (data-model.md: `TimesheetRow.timesheet`, `TimesheetRow.issue`, `TimesheetRow.sort_order`), export it, and generate the migration `time_tracking_timesheet_rows` in `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`
- [X] T065 [P] [US2] Implement `apps/api/plane/utils/time_tracking/references.py`: resolve a link, identifier or ID to an openable item, with one refusal for every failure (FR-020)
- [X] T066 [US2] Implement `apps/api/plane/utils/time_tracking/timesheets.py`: week detail reading `content_version` before the entries, rows, cells, recent-item search and CSV import, writing entries only through `worklogs.py` (R3, R6) (depends on T064, T065)
- [X] T067 [US2] Implement the timesheet endpoints in `apps/api/plane/app/views/time_tracking/timesheet.py`, with serializers in `apps/api/plane/app/serializers/time_tracking.py` and routes in `apps/api/plane/app/urls/time_tracking.py`; add them to T011. `expected_approver` is null until US3 (depends on T066)
- [X] T068 [P] [US2] Build the grid primitive in `packages/blocks/src/timesheet-grid/` with an `index.ts` (picked up by the existing build globs) and add the `./timesheet-grid` export to `packages/blocks/package.json`
- [X] T069 [US2] Add timesheet types to `packages/types/src/time-tracking.ts`, the client `packages/services/src/time-tracking/timesheet.service.ts` with tests, and `apps/web/store/time-tracking/timesheet.store.ts`
- [X] T070 [US2] Build the timesheet page in `apps/web/components/time-tracking/timesheet/` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time/page.tsx`: week navigation, grid, Add row by search or paste, cell errors that point to the entries to edit, held timers, rows the owner can no longer open (depends on T068, T069, T067)
- [X] T071 [US2] Build the CSV import dialog with per-line results in `apps/web/components/time-tracking/timesheet/import-dialog.tsx` (depends on T070)
- [X] T072 [US2] Translate the new keys in `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill and run the sync check

**Checkpoint**: US1 and US2 work together: entries from either screen appear in the same week

---

## Phase 5: User Story 3 - Submit and approve weeks (Priority: P1)

**Goal**: Weeks go to one eligible approver, and approval locks exactly what was reviewed

**Independent Test**: Submit weeks from several people, approve, reject and bulk-approve as a lead, and verify the lock, the reopening rule and the handling of changes made during review ([quickstart 3](./quickstart.md#3-approve-us3))

### Tests for User Story 3

- [X] T073 [P] [US3] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_approval_routing.py`: order and ties (FR-025), unconfirmed or changed lead, lead who owns the week, cannot open one item, or is inactive; default approver; all admins; zero hours; sole-admin exception; each `fallback_reason`
- [X] T074 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_approvals.py` for the Approval and lead-confirmation sections of [contracts/web-api.md](./contracts/web-api.md#approval): every transition and refusal, `week_changed` with the changes, `approver_changed` with re-routing, bulk approval with one changed week, comments, notifications for FR-043, lead confirmation refused if the lead changed
- [X] T075 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_lead_confirmation.py`: a lead set by a workspace admin is confirmed, one set by anyone else is not, any change of lead removes the confirmation, through the web and public project create and update routes
- [X] T076 [P] [US3] Threaded tests in `apps/api/plane/tests/unit/time_tracking/test_concurrency_approval.py`: approve against edit, move, delete and item deletion; no unreviewed change in an approved week

### Implementation for User Story 3

- [X] T077 [US3] Add `TimesheetComment` and `ProjectLeadConfirmation` to `apps/api/plane/db/models/timesheet.py` (data-model.md: `TimesheetComment.timesheet`, `TimesheetComment.author`, `TimesheetComment.comment`, `ProjectLeadConfirmation.project`, `ProjectLeadConfirmation.lead`, `ProjectLeadConfirmation.confirmed_by`, `ProjectLeadConfirmation.source`), export them, and generate the migration `time_tracking_approvals` in `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`
- [X] T078 [US3] Add `project_lead_id` to `TRACKED_FIELDS` and delete the confirmation on change in `apps/api/plane/db/models/project.py`, keeping the timezone handling and its early return correct; create the `assigned_by_admin` confirmation in `apps/api/plane/app/views/project/base.py` and `apps/api/plane/api/views/project.py` (create and update in each) (R7) (depends on T077)
- [X] T079 [US3] Implement `resolve_approver` and re-routing in `apps/api/plane/utils/time_tracking/approvals.py` (R7) (depends on T077)
- [X] T080 [US3] Implement submit, approve, reject, reopen, bulk approve, changes since a version, and comments in `apps/api/plane/utils/time_tracking/approvals.py`, with activity and notifications for each (FR-023–FR-040, FR-043) (depends on T079)
- [X] T081 [US3] Re-check the approver of a submitted week after every entry write in `apps/api/plane/utils/time_tracking/worklogs.py` and after deletions in `apps/api/plane/utils/time_tracking/deletion.py` (depends on T079)
- [X] T082 [US3] Add the 10-minute re-routing sweep over submitted weeks in `apps/api/plane/bgtasks/time_tracking_maintenance_task.py`, scheduled in `apps/api/plane/celery.py` and registered in `apps/api/plane/settings/common.py` (depends on T079)
- [X] T083 [US3] Implement the approval, activity, changes, comments and queue endpoints in `apps/api/plane/app/views/time_tracking/approval.py`, with serializers in `apps/api/plane/app/serializers/time_tracking.py` and routes in `apps/api/plane/app/urls/time_tracking.py`; resolve activity titles by the reader's access; fill `expected_approver`, `approver` and `pending_approvals`; add routes to T011 (depends on T080)
- [X] T084 [US3] Implement the lead-confirmation endpoints, with audit rows, in `apps/api/plane/app/views/time_tracking/settings.py` and `apps/api/plane/app/urls/time_tracking.py`; add them to T011 (depends on T078, T083)
- [X] T085 [US3] Add approval types to `packages/types/src/time-tracking.ts`, the client `packages/services/src/time-tracking/approval.service.ts` with tests, and `apps/web/store/time-tracking/approval.store.ts`
- [X] T086 [US3] Add status, expected or actual approver with the reason, submit, reopen, comments and activity to `apps/web/components/time-tracking/timesheet/`; make approved weeks read-only (depends on T085)
- [X] T087 [US3] Build the approvals page in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/page.tsx`, its route in `apps/web/app/routes/core.ts` and components in `apps/web/components/time-tracking/approvals/`: queue, selection by keyboard, bulk results per week, review by project, changes since submission, and re-review after `week_changed` (depends on T085, T083)
- [X] T088 [US3] Add individual and bulk lead confirmation to `apps/web/components/time-tracking/settings/`, and prompt workspace admins there and on the project time-tracking page while leads are unconfirmed (depends on T084, T085)
- [X] T089 [US3] Translate the new keys in `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill and run the sync check
- [X] T090 [US3] Change the default of `ENABLE_TIME_TRACKING` to `1` in `apps/api/plane/utils/instance_config_variables/core.py`, as the last change of this phase and only after quickstart scenarios 1–3 pass; confirm how `apps/api/plane/license/management/commands/configure_instance.py` treats an instance that already stored `0`, and record it in the pull request (R15) (depends on all tasks above in this phase)

**Checkpoint**: The core loop of logging, submitting and approving is complete and can be released

---

## Phase 6: User Story 4 - Keep a private rate card (Priority: P2)

**Goal**: Rate viewers maintain dated rates that nobody else can see or infer

**Independent Test**: Set dated rates and overrides, check the value of entries on either side of an effective date, then inspect every time-tracking surface as a member, guest, lead and project admin ([quickstart 4](./quickstart.md#4-rates-us4))

### Tests for User Story 4

- [X] T091 [P] [US4] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_rates.py`: effective dates, override and return to default, missing rate as `no_rate`, half-up rounding for currencies with 0, 2 and 3 decimals, totals of rounded lines
- [X] T092 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_rates.py` for the rates section of [contracts/web-api.md](./contracts/web-api.md#rates-and-billing-profiles): 404 for others, `own_rate`, who may change the flag, immediate effect on an open session, history
- [X] T093 [P] [US4] Money scan in `apps/api/plane/tests/contract/app/test_time_tracking_money.py`: seed distinctive amounts, repeat the T011 requests as each person who is not a rate viewer, and search responses, notifications, emails, activity and the member and project endpoints for money keys, those amounts and the billing-manager flag
- [X] T094 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_membership.py`: the billing-manager flag is cleared on removal, leaving and account deactivation, and again on rejoining; submitted and approved time and history remain (FR-042)

### Implementation for User Story 4

- [X] T095 [US4] Add `TimeRate` to `apps/api/plane/db/models/time_rate.py` (data-model.md: `TimeRate.workspace`, `TimeRate.user`, `TimeRate.project`, `TimeRate.rate_type`, `TimeRate.amount`, `TimeRate.currency`, `TimeRate.effective_from`), export it, and generate the migration `time_tracking_rates` in `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`
- [X] T096 [US4] Implement `apps/api/plane/utils/time_tracking/rates.py`: rate intervals and amounts once in SQL for entries, reports and exports, plus rate and billing-profile writes that lock the `WorkspaceTimeSettings` row and write financial audit rows (R9, R11) (depends on T095)
- [X] T097 [US4] Implement departure and rejoin clean-up in `apps/api/plane/utils/time_tracking/membership.py` and call it from `apps/api/plane/app/views/workspace/member.py`, `apps/api/plane/app/views/workspace/invite.py`, `apps/api/plane/app/views/project/invite.py`, `apps/api/plane/app/views/user/base.py` and `apps/api/plane/db/management/commands/reactivate_workspace_member.py` (R8)
- [X] T098 [US4] Implement the rate, history and billing-profile endpoints in `apps/api/plane/app/views/time_tracking/rate.py`, with separate `*WithMoney` serializers in `apps/api/plane/app/serializers/time_tracking.py` and routes in `apps/api/plane/app/urls/time_tracking.py`; add them to T011 (depends on T096)
- [X] T099 [US4] Return `value` on billable entries to rate viewers only, choosing the serializer in one place, in `apps/api/plane/app/views/time_tracking/worklog.py` (depends on T098)
- [X] T100 [US4] Add money types, kept separate from the money-free ones, to `packages/types/src/time-tracking.ts`, the client `packages/services/src/time-tracking/rate.service.ts` with tests, and `apps/web/store/time-tracking/rate.store.ts`
- [X] T101 [US4] Build the rate card in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/rates/page.tsx`, its route in `apps/web/app/routes/core.ts` and components in `apps/web/components/time-tracking/rates/`: dated rates, overrides, contractor marker, history, and the billing-manager grant for admins with the notice that it shows hours and names for all projects (depends on T100, T098)
- [X] T102 [US4] Show each entry's value or "no rate" on the Time tab in `apps/web/components/time-tracking/worklogs/` when the response contains it (depends on T099, T100)
- [X] T103 [US4] Translate the new keys in `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill and run the sync check

**Checkpoint**: Rates work and the money scan passes for everyone else

---

## Phase 7: User Story 5 - Answer questions with reports (Priority: P2)

**Goal**: Leads and finance get fast reports limited to what each viewer may see

**Independent Test**: Run and save reports, then open the same link as people with different project access and roles and compare the results ([quickstart 5](./quickstart.md#5-reports-us5))

### Tests for User Story 5

- [X] T104 [P] [US5] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_reports.py`: every definition key and limit, each grouping, labels counted once in totals, restricted-guest scope, several currencies, margin unavailable for mixed currencies, money sort falling back to hours, cache key equal only for equal entitlement and columns
- [X] T105 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_reports.py` for the reports section of [contracts/web-api.md](./contracts/web-api.md#reports): the same link for admin and member, removal from a project taking effect with a warm cache, edit taking effect at once, hidden filter names, 404 on Profitability for others, who may change a report
- [X] T106 [US5] Extend the money scan in `apps/api/plane/tests/contract/app/test_time_tracking_money.py` to report results, sorts, filters and errors, including a result cached first by a rate viewer

### Implementation for User Story 5

- [X] T107 [US5] Create `TimeReport` in `apps/api/plane/db/models/time_report.py` (data-model.md: `TimeReport.workspace`, `TimeReport.name`, `TimeReport.definition`, `TimeReport.created_by`), export it, and generate the migration `time_tracking_reports` in `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`
- [X] T108 [US5] Add the report scope to `apps/api/plane/utils/time_tracking/access.py`: all for rate viewers, otherwise accessible projects with the restricted-guest rule (R10)
- [X] T109 [US5] Implement `apps/api/plane/utils/time_tracking/reports.py`: definition validation (data-model.md: `TimeReport.definition` and its keys `date_range`, `group_by`, `filters` and `sort`), built-in reports, aggregate query using `rates.py`, Redis cache with the entitlement key and compute lock, and `log_event` with duration only (depends on T107, T108)
- [X] T110 [US5] Create `apps/api/plane/db/management/commands/seed_time_tracking.py` and `apps/api/plane/db/management/commands/benchmark_time_reports.py` with the options in [quickstart.md](./quickstart.md#performance) (depends on T109)
- [X] T111 [US5] Run the benchmark with 2 million entries and 60 viewers against `apps/api/plane/utils/time_tracking/reports.py` and record the figures in the pull request. If 95% of openings are not under 1.5 s, tune indexes, then add the rollup fallback of R10 before starting US6 (depends on T110)
- [X] T112 [US5] Implement the report endpoints in `apps/api/plane/app/views/time_tracking/report.py`, with separate money serializers in `apps/api/plane/app/serializers/time_tracking.py` and routes in `apps/api/plane/app/urls/time_tracking.py`; add them to T011 (depends on T109)
- [X] T113 [US5] Add report types to `packages/types/src/time-tracking.ts`, the client `packages/services/src/time-tracking/report.service.ts` with tests, and `apps/web/store/time-tracking/report.store.ts`
- [X] T114 [US5] Build the reports page in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/page.tsx`, its route in `apps/web/app/routes/core.ts` and components in `apps/web/components/time-tracking/reports/`: built-in and saved lists, editor, results per currency, "as of" time, limited-access notice, label-counting notice, and each report openable by link (depends on T113, T112)
- [X] T115 [US5] Translate the new keys in `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill and run the sync check

**Checkpoint**: Reports meet SC-002 and each viewer sees only their own scope

---

## Phase 8: User Story 6 - Export approved time for billing and payouts (Priority: P2)

**Goal**: Finance exports approved time once, with a fixed record of what was sent

**Independent Test**: Prepare a month with approved, submitted and draft weeks, run both exports, check the lines and amounts, mark one as sent and check what is then prevented ([quickstart 6](./quickstart.md#6-exports-us6))

### Tests for User Story 6

- [X] T116 [P] [US6] Extend `apps/api/plane/tests/unit/utils/test_csv_export_sanitization.py` with whitespace before a formula character; existing cases stay unchanged
- [X] T117 [P] [US6] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_exports.py`: each file format in [contracts/export-files.md](./contracts/export-files.md), month boundary inside a week, one file per currency, contractors only, rate change within a month, client names differing in case and spaces, summary figures, failure leaving no files
- [X] T118 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_exports.py` for the exports section of [contracts/web-api.md](./contracts/web-api.md#exports): 404 for others including after losing the flag, short-lived download, no object key or link in responses or email, excluding `no_rate` lines, `export_outdated`, `already_sent`, `unresolved_rates`, `week_in_sent_export`
- [X] T119 [P] [US6] Threaded tests in `apps/api/plane/tests/unit/time_tracking/test_concurrency_exports.py`: two overlapping exports marked as sent; rate change, reopening and generation against mark as sent
- [X] T120 [US6] Extend the money scan in `apps/api/plane/tests/contract/app/test_time_tracking_money.py` to exports, their notifications and the reopening refusal

### Implementation for User Story 6

- [X] T121 [US6] Create `TimeExport`, `TimeExportLine`, `TimeExportFile` and `TimeExportSentEntry` in `apps/api/plane/db/models/time_export.py` (data-model.md: `TimeExport.workspace`, `TimeExport.kind`, `TimeExport.month`, `TimeExport.client_key`, `TimeExport.client_name`, `TimeExport.project`, `TimeExport.format`, `TimeExport.status`, `TimeExport.requested_by`, `TimeExport.completed_at`, `TimeExport.error_code`, `TimeExport.unapproved_minutes`, `TimeExport.already_sent_minutes`, `TimeExport.no_rate_count`, `TimeExport.sent_at`, `TimeExport.sent_by`, `TimeExportLine.worklog_id`, `TimeExportLine.timesheet_id`, `TimeExportLine.date`, `TimeExportLine.user`, `TimeExportLine.description`, `TimeExportLine.minutes`, `TimeExportLine.is_billable`, `TimeExportLine.rate`, `TimeExportLine.currency`, `TimeExportLine.amount`, `TimeExportLine.is_self_approved`, `TimeExportLine.status`, `TimeExportLine.excluded_by`, and the name, identifier and title copies listed under TimeExportLine; `TimeExportFile.export`, `TimeExportFile.currency`, `TimeExportFile.object_key`, `TimeExportFile.file_name`, `TimeExportFile.line_count`, `TimeExportFile.total`, `TimeExportSentEntry.workspace`, `TimeExportSentEntry.export`, `TimeExportSentEntry.kind`, `TimeExportSentEntry.worklog_id`, `TimeExportSentEntry.timesheet_id`), export them, and generate the migration `time_tracking_exports` in `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`
- [X] T122 [P] [US6] Extend `sanitize_csv_value` in `apps/api/plane/utils/csv_utils.py` for leading whitespace before a formula character
- [X] T123 [US6] Implement generation in `apps/api/plane/utils/time_tracking/exports.py`: selection, already-sent and unapproved minutes, stored lines, files per currency (R11) (depends on T121, T122)
- [X] T124 [US6] Create `apps/api/plane/bgtasks/time_tracking_export_task.py`, running generation in one `REPEATABLE READ` transaction, uploading under random keys and notifying the requester; register it in `apps/api/plane/settings/common.py` (depends on T123)
- [X] T125 [US6] Implement line exclusion and mark as sent in `apps/api/plane/utils/time_tracking/exports.py`: lock, compare with stored lines, insert the ledger, write the audit row (FR-064) (depends on T123)
- [X] T126 [US6] Refuse reopening a week whose entries are in the sent ledger, naming the export, in `apps/api/plane/utils/time_tracking/approvals.py` (FR-040) (depends on T121)
- [X] T127 [US6] Implement the export endpoints in `apps/api/plane/app/views/time_tracking/export.py`, with serializers in `apps/api/plane/app/serializers/time_tracking.py` and routes in `apps/api/plane/app/urls/time_tracking.py`; add them to T011 (depends on T124, T125)
- [X] T128 [US6] Add export types to `packages/types/src/time-tracking.ts`, the client `packages/services/src/time-tracking/export.service.ts` with tests, and `apps/web/store/time-tracking/export.store.ts`
- [X] T129 [US6] Build the exports page in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/exports/page.tsx`, its route in `apps/web/app/routes/core.ts` and components in `apps/web/components/time-tracking/exports/`: create form, status, left-out time, missing rates with exclusion, download, irreversible mark-as-sent confirmation, and the export named when reopening is refused (depends on T128, T127)
- [X] T130 [US6] Translate the new keys in `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill and run the sync check

**Checkpoint**: A month can be billed and paid out with no time sent twice

---

## Phase 9: User Story 7 - Turn meetings into time (Priority: P3)

**Goal**: Calendar events appear as private suggestions that become entries with one click

**Independent Test**: Connect a feed with matched, unmatched, all-day and free events; check the suggestions, convert one, break the feed, then disconnect ([quickstart 7](./quickstart.md#7-calendar-us7))

### Tests for User Story 7

- [X] T131 [P] [US7] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_calendar_fetch.py` for every row of the tables in [contracts/calendar-fetch.md](./contracts/calendar-fetch.md): redirect at each hop, changing DNS answers, a name with several addresses, IPv6 forms that embed refused addresses, overall deadline, compressed bomb, excerpt redaction, no body kept after a private hop, and captured logs, exceptions and task arguments searched for the secret
- [X] T132 [P] [US7] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_calendar_parse.py`: timezones, recurrences with exceptions, all-day, free and cancelled events, events over 24 hours, endless rules, event limits
- [X] T133 [P] [US7] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_calendar.py` for the calendar section of [contracts/web-api.md](./contracts/web-api.md#calendar): owner only, address never returned, sync rate limit, hidden match identical to no match, pause after 10 failures and resume, no title in the description by default, calendars turned off, and database rows gone after disconnecting or leaving
- [X] T134 [P] [US7] Threaded tests in `apps/api/plane/tests/unit/time_tracking/test_concurrency_calendar.py`: double conversion; disconnect and address change during a sync

### Implementation for User Story 7

- [X] T135 [P] [US7] Add `icalendar==7.3.3` and `recurring-ical-events==3.10.3` with `uv add` in `apps/api/pyproject.toml` and `apps/api/uv.lock` (R13)
- [X] T136 [US7] Create `CalendarFeed` and `CalendarSuggestion` in `apps/api/plane/db/models/time_calendar.py` (data-model.md: `CalendarFeed.workspace`, `CalendarFeed.user`, `CalendarFeed.encrypted_url`, `CalendarFeed.host`, `CalendarFeed.generation`, `CalendarFeed.status`, `CalendarFeed.next_sync_at`, `CalendarFeed.last_attempt_at`, `CalendarFeed.last_success_at`, `CalendarFeed.last_manual_sync_at`, `CalendarFeed.last_timesheet_opened_at`, `CalendarFeed.consecutive_failures`, `CalendarFeed.last_http_status`, `CalendarFeed.last_error_code`, `CalendarFeed.response_kind`, `CalendarFeed.response_excerpt`, `CalendarSuggestion.feed`, `CalendarSuggestion.event_key`, `CalendarSuggestion.recurrence_key`, `CalendarSuggestion.title`, `CalendarSuggestion.starts_at`, `CalendarSuggestion.local_date`, `CalendarSuggestion.duration_minutes`, `CalendarSuggestion.matched_issue`, `CalendarSuggestion.worklog`, `CalendarSuggestion.converted_at`), export them, and generate the migration `time_tracking_calendar` in `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`
- [X] T137 [US7] Add the optional `address_policy` and `deadline` arguments to `apps/api/plane/utils/url_security.py`; `test_url_security.py` and `test_ssrf_advisories.py` must pass unchanged (R12)
- [X] T138 [US7] Read `CALENDAR_ALLOWED_PRIVATE_NETWORKS` and `CALENDAR_FEED_CA_BUNDLE` in `apps/api/plane/settings/common.py` and document them in `apps/api/.env.example`, `deployments/aio/community/{variables.env,README.md}` and `deployments/cli/community/{variables.env,docker-compose.yml,README.md}`
- [X] T139 [US7] Implement `apps/api/plane/utils/time_tracking/calendar_fetch.py` following [contracts/calendar-fetch.md](./contracts/calendar-fetch.md) (depends on T137, T138)
- [X] T140 [P] [US7] Implement `apps/api/plane/utils/time_tracking/calendar_parse.py` with the limits in R13 (depends on T135)
- [X] T141 [US7] Implement `apps/api/plane/utils/time_tracking/calendar_sync.py`: connect, disconnect with hard delete, generation check, upsert, matching, failure counting and pausing, conversion through `worklogs.py`, and outcome events without addresses or titles (R12, R13) (depends on T136, T139, T140)
- [X] T142 [US7] Create `apps/api/plane/bgtasks/time_tracking_calendar_task.py` with the one-minute claim task and the per-feed task that takes only the feed ID, scheduled in `apps/api/plane/celery.py` and registered in `apps/api/plane/settings/common.py` (depends on T141)
- [X] T143 [US7] Delete feeds and suggestions on departure in `apps/api/plane/utils/time_tracking/membership.py`, and add the daily sweep for inactive members to `apps/api/plane/bgtasks/time_tracking_maintenance_task.py`. If US4 has not been merged, create the hooks described in T097 here (depends on T141)
- [X] T144 [US7] Implement the calendar endpoints in `apps/api/plane/app/views/time_tracking/calendar.py` with routes in `apps/api/plane/app/urls/time_tracking.py`; validate `calendar_servers` and return `are_private_calendars_available` in `apps/api/plane/app/views/time_tracking/settings.py`; record the last opening in `apps/api/plane/app/views/time_tracking/timesheet.py`; add routes to T011 (depends on T141)
- [X] T145 [US7] Add calendar types to `packages/types/src/time-tracking.ts`, the client `packages/services/src/time-tracking/calendar.service.ts` with tests, and `apps/web/store/time-tracking/calendar.store.ts`
- [X] T146 [US7] Build the connection panel with status, plain-text excerpt and Sync now, and the suggestions with one-click conversion, item picker and optional title, in `apps/web/components/time-tracking/calendar/`; mount them in `apps/web/components/time-tracking/timesheet/` (depends on T145, T144)
- [X] T147 [US7] Add the calendar switch and, where available, the server list to `apps/web/components/time-tracking/settings/` (depends on T145, T144)
- [X] T148 [US7] Translate the new keys in `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill and run the sync check

**Checkpoint**: Meetings become entries, and no feed can reach a location that is not permitted

---

## Phase 10: User Story 8 - Log time from another tool (Priority: P3)

**Goal**: External tools read and record time under the same rules as the web app

**Independent Test**: Create, read, update and delete entries with an API credential and compare every rule with the web app ([quickstart 8](./quickstart.md#8-public-api-us8))

### Tests for User Story 8

- [X] T149 [P] [US8] Contract tests in `apps/api/plane/tests/contract/api/test_time_tracking_worklogs.py` for [contracts/public-api.md](./contracts/public-api.md): all methods, source always `api`, guest create, the same refusal codes as the web API case by case, and no money keys even for a workspace admin's key, including in stored `APIActivityLog` bodies

### Implementation for User Story 8

- [X] T150 [US8] Create the entry serializers in `apps/api/plane/api/serializers/worklog.py` and export them from `apps/api/plane/api/serializers/__init__.py`
- [X] T151 [US8] Implement the endpoints in `apps/api/plane/api/views/worklog.py` through `worklogs.py`, with their own permission checks so guests can create, and `drf-spectacular` annotations following `apps/api/plane/utils/openapi/`; export from `apps/api/plane/api/views/__init__.py` (depends on T150)
- [X] T152 [US8] Add routes in `apps/api/plane/api/urls/worklog.py`, include them in `apps/api/plane/api/urls/__init__.py`, and check that the generated OpenAPI schema contains them without warnings (depends on T151)
- [X] T153 [US8] Add the v1 routes to the permission matrix in `apps/api/plane/tests/contract/app/test_time_tracking_permissions.py` (depends on T152)

**Checkpoint**: All user stories work independently

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release checks across all stories (delivery phase 9)

- [X] T154 [P] Add instance-level adoption, approval time, rejection rate and calendar health to `apps/api/plane/license/bgtasks/telemetry_metrics.py`, with a unit test in `apps/api/plane/tests/unit/time_tracking/test_metrics.py` that no address, title, description or rate is sent (FR-083, R17)
- [X] T155 [P] Write operator notes in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`: turning the feature on or off, email and storage requirements, private calendar networks, worker capacity, and confirming leads before launch
- [X] T156 Review confidentiality on every surface as guest, member, lead and project admin (SC-003, SC-004), and add any missing route or surface to `apps/api/plane/tests/contract/app/test_time_tracking_money.py`
- [ ] T157 Use the timer, grid and approval queue by keyboard only and with a screen reader, and fix problems in `apps/web/components/time-tracking/` and `packages/blocks/src/timesheet-grid/` (FR-084)
  - Open: a check with a screen reader. The keyboard part is done in the browser: grid cells, timer and bulk approval.
- [X] T158 [P] Review the section in German and Japanese for raw keys, English text and overflow, and fix `packages/i18n/src/locales/*/time-tracking.json`
- [X] T159 Repeat the benchmark from T111 on the final code in `apps/api/plane/utils/time_tracking/reports.py` and record the figures
  - Result with 2,000,000 entries and 220 openings: all under 1.5 s; single viewer median 0.315 s, slowest 1.118 s; 60 viewers of hours per project median 0.667 s, slowest 1.351 s; profitability median 0.405 s, slowest 0.598 s.
- [ ] T160 Check a generated Xero file against Xero's current import template and correct `apps/api/plane/utils/time_tracking/exports.py` and `specs/001-time-tracking/contracts/export-files.md` if it differs
  - Open: a comparison with the template downloaded from a Xero organisation, which needs a Xero login. Two independent descriptions of the template list the same nine required headings in the same order, plus `Currency`. Dates are ISO, so they do not depend on the organisation's region. No change was needed.
- [X] T161 Run every automated check and scenario in `specs/001-time-tracking/quickstart.md`, including the full API suite, `pnpm check`, the i18n sync check and `makemigrations --check`, and fix what fails

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─→ Foundational ─→ US1 ─┬─→ US2 ─┬─→ US3 ─┬─→ US5 ─┐
                              │        │        │        │
                              │        └─→ US7  ├─→ US6 ─┼─→ Polish
                              ├─→ US4 ─────────→┘        │
                              └─→ US8 ───────────────────┘
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | – |
| US2 (P1) | US1 | Cells and import write entries through `worklogs.py` |
| US3 (P1) | US1; US2 for its screens | Approves the weeks US1 creates; submission is on the timesheet page |
| US4 (P2) | US1 | Values are shown on entries |
| US5 (P2) | US3; US4 for money | Approved hours need approval; money uses `rates.py` |
| US6 (P2) | US3, US4; T111 passed | Only approved time with rates can be exported |
| US7 (P3) | US2 | Suggestions appear in the timesheet |
| US8 (P3) | US1 | Same functions, different entry point |

These stories build on each other's data, so "independent" here means each can be tested and released on its own once the stories it needs are in place.

### Within a story

Tests → models and migration → shared package → endpoints → client and store → screens → translations. A test that imports a new model or factory can only run once the story's migration task is done.

### Parallel work

- US4 and US8 can run beside US2 and US3; US7 can run beside US3 once US2 is done.
- Parallel stories share some files: `apps/api/plane/db/models/__init__.py`, `apps/api/plane/app/urls/time_tracking.py`, `apps/api/plane/app/serializers/time_tracking.py`, the permission matrix, `packages/types/src/time-tracking.ts`, `apps/web/app/routes/core.ts` and the locale files. Tasks that edit them are therefore not marked [P].
- Two branches that both add a migration will conflict in `migrations_lockfile.txt`. The later one deletes its migration and generates it again.

---

## Parallel Examples

```text
Foundational  T009, T010, T012, T013       then  T014, T016, T018
US1           T037, T038                       then  T040, T041, T042, T043, T044
              after T048: T049 and T050 (different files)
US2           T060, T061, T062, T063       then  T065, T068
US3           T073, T074, T075, T076       after T085: T086 and T087
US4           T091, T092, T093, T094       after T095: T096 and T097
US5           T104, T105
US6           T116, T117, T118, T119       then  T122 beside T121
US7           T131, T132, T133, T134       then  T135 beside T137; T140 beside T139
US8           T149 beside T150
Polish        T154, T155, T158
```

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and US1.
2. Stop and run quickstart scenario 1.
3. Try it on an internal instance with the switch turned on. The default stays off.

US1 alone replaces a second tool for teams that only need hours per work item. The first general release is after US3, when approval exists and T090 turns the feature on by default.

### Incremental delivery

1. US1 → US2 → US3: log, submit, approve. **First general release.**
2. US4 → US5 → US6: rates, reports, exports. Month-end billing and payouts.
3. US7 and US8: calendar and public API, in either order.
4. Polish before the go/no-go review.

### Decisions to confirm on the way

No stakeholder was available. The tasks implement the documented defaults, and each should be confirmed before its phase starts:

| Before | Decision |
|---|---|
| US1 | Deleting a whole workspace with approved time stays possible (R4) |
| US2 | Import refuses a cell that already has a timesheet entry (R6) |
| US3 | Leads need confirmation (D3); a lead who cannot open all the work is skipped (D4) |
| US4 | Money is hidden from everyone but rate viewers (D1) |
| US5 | Utilization is billable ÷ logged hours (R10) |
| US6 | Xero account code and tax type stay blank (R11) |
| US7 | Private calendar servers need the operator's permission, never on Cloud (D9) |

Decisions made while writing these tasks:

- Tests are included, because `AGENTS.md` and plan.md require them.
- The deletion guard is in US1, as in the plan, although its acceptance scenario is in US3. Without it, the first release could lose time through Plane's deletion cascade.
- A running timer on a deleted work item is held instead of deleted (T048). The spec does not cover this case; this follows its rule that elapsed time is kept.
- The audit log has an endpoint but no screen, because the contract defines only the endpoint.

---

## Notes

- Commit after each task or logical group, and stop at each checkpoint to validate the story
- `apps/api/plane/tests/unit/bg_tasks/test_url_security.py`, `test_ssrf_advisories.py` and the existing notification and deletion tests must pass unchanged throughout
