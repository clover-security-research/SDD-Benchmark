---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and the plan's [Testing](./plan.md#testing) section names the areas to cover. In each phase, write the tests first and see them fail.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: different files from the other [P] tasks around it, and so they can run at the same time once the tasks named under "Needs" are done
- **[Story]**: the user story the task belongs to (US1–US8)
- "Needs T0nn" names a dependency that the order alone does not make obvious

## Conventions for every task

- Paths are relative to the repository root. `[workspaceSlug]`, `(all)` and similar are literal directory names.
- Contracts are cited by file name: `access-and-locking.md`, `app-api.md`, `calendar-fetch.md`, `export-files.md`, `public-api.md`, `ui.md`. "D1"–"D22" and "A1"–"A19" are entries in research.md.
- Field limits, allowed values, nullability and uniqueness are defined in data-model.md and are cited as `Entity.field`, not repeated. Follow that file if a task seems to differ.
- New `.py`, `.ts` and `.tsx` files need the `COPYRIGHT.txt` header.
- Views only parse input, call `apps/api/plane/utils/time_tracking/` and choose a serializer. No serializer in this feature uses `fields = "__all__"`. Time endpoints do not use `cache_response` or read replicas (A14).
- Every new route is added to the role matrix (T041) in the task that creates it.
- Backend tests run with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k time_tracking`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Empty packages, test runner and text namespace that later tasks fill in

- [X] T001 Create the empty packages, each with an `__init__.py`: `apps/api/plane/utils/time_tracking/`, `apps/api/plane/app/views/time_tracking/`, `apps/api/plane/app/serializers/time_tracking/`, `apps/api/plane/tests/unit/time_tracking/`, `apps/api/plane/tests/contract/time_tracking/`, `apps/api/plane/tests/performance/`
- [X] T002 [P] Add vitest to `packages/utils/package.json` (`"test": "vitest run"`, `vitest` as a `catalog:` dev dependency, as in `packages/services/package.json`) and update `pnpm-lock.yaml`
- [X] T003 [P] Create `packages/types/src/time-tracking.ts` with the error-code union from the table in `app-api.md`, `TTimeConfig`, `TWorklog` and a separate `TFinanceWorklog` for money fields, and export it from `packages/types/src/index.ts`
- [X] T004 [P] Create `packages/constants/src/time-tracking.ts` (rounding options, statuses, sources, polling interval) and export it from `packages/constants/src/index.ts`
- [X] T005 [P] Register the `time-tracking` namespace in `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/<lang>/time-tracking.json` for all 22 locales with the shared strings (feature name, error messages by code), following the `translate` skill; check with `pnpm --filter=@plane/i18n check:sync`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Step 0 of the plan: data, switch, access, write service, deletion guard, leave helper, project settings

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Delete cascade on commit (separate PR, full test suite)

- [X] T006 Write a test in `apps/api/plane/tests/unit/models/test_soft_delete_on_commit.py`: a rolled-back `delete()` queues no cascade, a committed one queues exactly one
- [X] T007 In `apps/api/plane/db/mixins.py`, queue `soft_delete_related_objects` through `transaction.on_commit` in `SoftDeleteModel.delete()` (D6). Fix existing tests that expect the cascade inside a transaction with `django_capture_on_commit_callbacks`, and run the full backend suite

### Data model (one file, so in sequence; one migration)

- [X] T008 Add columns to existing models: in `apps/api/plane/db/models/project.py` the fields `Project.client_name` (trimmed on save) and `Project.is_billable_by_default`; in `apps/api/plane/db/models/workspace.py` the field `WorkspaceMember.is_billing_manager`. Types and defaults per data-model.md `Project.client_name`, data-model.md `Project.is_billable_by_default`, data-model.md `WorkspaceMember.is_billing_manager`
- [X] T009 Create `apps/api/plane/db/models/time_tracking.py` with WorkspaceTimeSettings, Timesheet, IssueWorklog and TimesheetRow, including their constraints and indexes. Constrained fields, all defined in data-model.md: `WorkspaceTimeSettings.workspace`, `WorkspaceTimeSettings.default_approver`, `WorkspaceTimeSettings.rounding_minutes`, `WorkspaceTimeSettings.is_calendar_enabled`; `Timesheet.workspace`, `Timesheet.member`, `Timesheet.week_start`, `Timesheet.status`, `Timesheet.content_version`, `Timesheet.approval_count`, `Timesheet.approver`, `Timesheet.approver_basis`, `Timesheet.approver_project`, `Timesheet.submitted_at`, `Timesheet.submitted_version`, `Timesheet.approved_by`, `Timesheet.approved_at`, `Timesheet.approved_version`, `Timesheet.rejection_reason`; `IssueWorklog.issue`, `IssueWorklog.member`, `IssueWorklog.timesheet`, `IssueWorklog.spent_on`, `IssueWorklog.duration_minutes`, `IssueWorklog.description`, `IssueWorklog.is_billable`, `IssueWorklog.source`; `TimesheetRow.timesheet`, `TimesheetRow.issue`, `TimesheetRow.sort_order`
- [X] T010 Add TimesheetComment, TimesheetActivity and RunningTimer to `apps/api/plane/db/models/time_tracking.py`. Constrained fields, all defined in data-model.md: `TimesheetComment.body`; `TimesheetActivity.actor`, `TimesheetActivity.verb`, `TimesheetActivity.worklog_id`, `TimesheetActivity.issue_id`, `TimesheetActivity.project_id`, `TimesheetActivity.old_value`, `TimesheetActivity.new_value`; `RunningTimer.user`, `RunningTimer.workspace`, `RunningTimer.issue`, `RunningTimer.started_at`, `RunningTimer.start_date`, `RunningTimer.stopped_at`, `RunningTimer.blocked_reason`
- [X] T011 Add CalendarFeed and CalendarSuggestion to `apps/api/plane/db/models/time_tracking.py`. Constrained fields, all defined in data-model.md: `CalendarFeed.workspace`, `CalendarFeed.user`, `CalendarFeed.url_encrypted`, `CalendarFeed.url_revision`, `CalendarFeed.host`, `CalendarFeed.last_opened_at`, `CalendarFeed.sync_started_at`, `CalendarFeed.last_success_at`, `CalendarFeed.last_attempt_at`, `CalendarFeed.last_http_status`, `CalendarFeed.last_error_code`, `CalendarFeed.last_response_extract`, `CalendarFeed.consecutive_failures`, `CalendarFeed.paused_at`; `CalendarSuggestion.workspace`, `CalendarSuggestion.user`, `CalendarSuggestion.event_key`, `CalendarSuggestion.feed`, `CalendarSuggestion.starts_at`, `CalendarSuggestion.spent_on`, `CalendarSuggestion.duration_minutes`, `CalendarSuggestion.title`, `CalendarSuggestion.matched_issue`, `CalendarSuggestion.status`, `CalendarSuggestion.worklog`, `CalendarSuggestion.first_shown_at`
- [X] T012 Add MemberRateProfile, MemberRate, MemberRateChange and SavedTimeReport to `apps/api/plane/db/models/time_tracking.py`, with two unique constraints for MemberRate. Constrained fields, all defined in data-model.md: `MemberRateProfile.workspace`, `MemberRateProfile.member`, `MemberRateProfile.is_contractor`; `MemberRate.workspace`, `MemberRate.member`, `MemberRate.kind`, `MemberRate.project`, `MemberRate.amount`, `MemberRate.currency`, `MemberRate.effective_from`; `SavedTimeReport.name`, `SavedTimeReport.definition`
- [X] T013 Add TimeExport, TimeExportFile, TimeExportLine, TimeExportTimesheet and TimeTrackingDailyMetric to `apps/api/plane/db/models/time_tracking.py`. Constrained fields, all defined in data-model.md: `TimeExport.workspace`, `TimeExport.requested_by`, `TimeExport.kind`, `TimeExport.format`, `TimeExport.month`, `TimeExport.scope_client`, `TimeExport.project_ids`, `TimeExport.include_already_sent`, `TimeExport.xero_options`, `TimeExport.status`, `TimeExport.failure`, `TimeExport.unapproved_week_count`, `TimeExport.left_out_count`, `TimeExport.line_count`, `TimeExport.totals`, `TimeExport.sent_at`, `TimeExport.sent_by`; `TimeExportFile.content`, `TimeExportFile.sha256`; `TimeExportLine.worklog`; `TimeExportTimesheet.export`, `TimeExportTimesheet.timesheet`, `TimeExportTimesheet.approval_count`; `TimeTrackingDailyMetric.workspace`, `TimeTrackingDailyMetric.date`, `TimeTrackingDailyMetric.measure`, `TimeTrackingDailyMetric.label`
- [X] T014 Export all new models from `apps/api/plane/db/models/__init__.py`, then run `uv run python manage.py makemigrations db -n time_tracking` in `apps/api/`; commit the generated `apps/api/plane/db/migrations/0126_time_tracking.py` (number may differ) with `apps/api/migrations_lockfile.txt`
- [X] T015 Add factories for the new models to `apps/api/plane/tests/factories.py`, and create `apps/api/plane/tests/time_tracking_fixtures.py` with the people and projects of quickstart.md (Ada, Ben, Lea, Mia, Cleo, Gus, an outsider) plus a helper that runs two callables on separate database connections; import the fixtures in `apps/api/plane/tests/conftest.py`
- [X] T016 [P] Test the database constraints in `apps/api/plane/tests/unit/time_tracking/test_models.py`: Monday-only weeks, one timesheet entry per cell, one timer per person, both MemberRate unique constraints, no project on a cost rate; and that `hard_delete` completes for a deleted workspace holding time data

### Instance switch

- [X] T017 Add `IS_TIME_TRACKING_ENABLED` (default `0` for now, D18) to `apps/api/plane/utils/instance_config_variables/core.py`; return `is_time_tracking_enabled` from `apps/api/plane/license/api/views/instance.py`; add it to `packages/types/src/instance/base.ts`
- [X] T018 Create the admin page with the switch in `apps/admin/app/(all)/(dashboard)/time-tracking/page.tsx` and `form.tsx`; register it in `apps/admin/app/routes.ts` and `apps/admin/hooks/use-sidebar-menu/core.ts`

### Rules: tests first

- [X] T019 [P] Write `apps/api/plane/tests/unit/time_tracking/test_access.py`: every function of the access table in `access-and-locking.md` for each fixture person, including a workspace admin outside the project, a restricted guest, removed members, a deleted project, and archived and closed items (which stay openable, FR-011)
- [X] T020 [P] Write `apps/api/plane/tests/unit/time_tracking/test_references.py`: UUID, identifier and link forms, malformed input, links to another host or workspace; one identical `WorkItemNotFound` for every failure; no network request
- [X] T021 [P] Create the shared duration cases in `packages/utils/src/time-tracking.cases.json` (accepted forms, bare numbers as hours, refused `1,5`, limits; D8) and test them in `apps/api/plane/tests/unit/time_tracking/test_durations.py` and `packages/utils/src/time-tracking.test.ts`; in both also cover rounding halves up, minimum one increment, cap, and ISO weeks at year end. The backend test image contains only `apps/api`, so keep an identical copy at `apps/api/plane/tests/unit/time_tracking/duration_cases.json` and have the vitest test fail when the two differ
- [X] T022 [P] Write `apps/api/plane/tests/unit/time_tracking/test_entries.py`: the "who may write an entry" table, tracking off, ignored system fields, version and activity on each change, moves between weeks and projects, `week_locked` for every operation on an approved week, first use of a week from two connections giving one timesheet
- [X] T023 [P] Write `apps/api/plane/tests/contract/time_tracking/test_deletion_guard.py`: all seven routes, a sub-item, a sub-item in another project (counted, not named), bulk, rollback queues no cascade, unapproved time is removed, guard active with the switch off, and two-connection tests for delete against log and delete parent against log on child
- [X] T024 [P] Write `apps/api/plane/tests/contract/time_tracking/test_leaving.py`: admin removal, leaving and account deactivation each clear the billing-manager flag, calendar feed, pending suggestions and timer in that workspace and keep entries; a re-invited person has no flag (workspace and project invites)

### Rules: implementation

- [X] T025 Implement `is_time_tracking_available`, `require_time_tracking`, `active_member`, `openable_issues`, `is_effective_project_admin`, `is_finance_viewer` and `report_scope` in `apps/api/plane/utils/time_tracking/access.py`, all on the primary database (`access-and-locking.md`, D1, D4). Use a manager that includes archived items
- [X] T026 Implement reference parsing and `resolve_work_item` in `apps/api/plane/utils/time_tracking/references.py`, using `openable_issues` as its only query (D1). Needs T025
- [X] T027 [P] Implement parsing and rounding in `apps/api/plane/utils/time_tracking/durations.py` (D8); results respect data-model.md `IssueWorklog.duration_minutes` and data-model.md `WorkspaceTimeSettings.rounding_minutes`
- [X] T028 [P] Implement `apps/api/plane/utils/time_tracking/weeks.py`: Monday of a date, "today" and "this week" in a person's timezone, the allowed date range of D8
- [X] T029 [P] Implement duration, week and cell functions in `packages/utils/src/time-tracking.ts` and export them from `packages/utils/src/index.ts`
- [X] T030 [P] Create `apps/api/plane/utils/time_tracking/errors.py` (one exception per code) and `apps/api/plane/app/views/time_tracking/base.py`, a base view that checks switch and membership, turns exceptions into the `{error, code, …}` body with the status in `app-api.md`, and sets `Cache-Control: no-store`
- [X] T031 Implement the ordered lock helpers (timer, shared or exclusive project locks in the two-integer form, timesheets, export) in `apps/api/plane/utils/time_tracking/locks.py` per "Lock order" in `access-and-locking.md`
- [X] T032 Implement get-or-create of a week, version increment and `TimesheetActivity` writing in `apps/api/plane/utils/time_tracking/timesheets.py`. Activity uses the verbs and allowed contents of data-model.md `TimesheetActivity.verb`, data-model.md `TimesheetActivity.old_value` and data-model.md `TimesheetActivity.new_value`. Needs T031
- [X] T033 Implement create, edit, move and delete in `apps/api/plane/utils/time_tracking/entries.py`, following "Write an entry" in `access-and-locking.md` and leaving one named hook each for routing (T085) and work-item activity (T055). Enforce data-model.md `IssueWorklog.description`, data-model.md `IssueWorklog.spent_on` and data-model.md `IssueWorklog.source`; `is_billable` defaults from data-model.md `Project.is_billable_by_default`. Needs T026, T027, T032
- [X] T034 Implement `guard_time_for_deletion` and `guard_time_for_move` in `apps/api/plane/utils/time_tracking/deletion_guard.py` per "Deletion guard" in `access-and-locking.md`. Needs T007, T032
- [X] T035 Wrap the app routes with the guard, after existing permission checks and with a comment at each: `apps/api/plane/app/views/issue/base.py` (`IssueViewSet.destroy`, `BulkDeleteIssuesEndpoint`), `apps/api/plane/app/views/intake/base.py` (`IntakeIssueViewSet.destroy`), `apps/api/plane/app/views/project/base.py` (`ProjectViewSet.destroy`)
- [X] T036 [P] Wrap the public routes with the guard in the same way: `apps/api/plane/api/views/issue.py`, `apps/api/plane/api/views/intake.py`, `apps/api/plane/api/views/project.py`. Needs T034
- [X] T037 Implement `on_workspace_member_left()` in `apps/api/plane/utils/time_tracking/membership.py` (D4) and call it from `destroy` and `leave` in `apps/api/plane/app/views/workspace/member.py` and from account deactivation in `apps/api/plane/app/views/user/base.py`, which uses `bulk_update` and sends no signal (A7)

### Existing surfaces, configuration and shared web code

- [X] T038 Limit the output of data-model.md `Project.client_name` to active project members and finance viewers (D16) in `apps/api/plane/app/serializers/project.py` and `apps/api/plane/api/serializers/project.py`, and leave it out of public pages (`apps/api/plane/space/serializer/project.py`) and project webhooks, which use the public `ProjectSerializer` (`apps/api/plane/bgtasks/webhook_task.py`); accept it and `is_billable_by_default` in the project PATCH. Test in `apps/api/plane/tests/contract/time_tracking/test_project_fields.py`
- [X] T039 Make data-model.md `WorkspaceMember.is_billing_manager` read-only in every serializer in `apps/api/plane/app/serializers/workspace.py` and `apps/api/plane/api/serializers/member.py`, returned only to workspace admins; extend `apps/api/plane/tests/contract/app/test_workspace_member_mass_assignment_app.py` with attempts to set it
- [X] T040 Add `GET W/time-config/` in `apps/api/plane/app/views/time_tracking/settings.py`, and create `apps/api/plane/app/urls/time_tracking.py`, included from `apps/api/plane/app/urls/__init__.py`. Needs T030
- [X] T041 Create the role matrix in `apps/api/plane/tests/contract/time_tracking/test_role_matrix.py`: a table of route, role and expected status, plus a test that walks the feature's URL modules and fails for a route missing from the table (D19)
- [X] T042 [P] Create `apps/api/plane/tests/unit/time_tracking/test_static_rules.py`: worklogs and timesheets are written only from `plane/utils/time_tracking/`; every work-item or project deletion calls the guard; every deactivation of a workspace member calls the leave helper; no serializer of the feature uses `__all__`. Needs T035, T036, T037
- [X] T043 Create `apps/api/plane/bgtasks/timesheet_notification_task.py`: one task that writes a `Notification` with `entity_name` `timesheet` or `time_tracking` and sends email with the existing `get_email_configuration` pattern (D15), and the template `apps/api/templates/emails/notifications/timesheet-update.html`. No money in either. Include both entity names in the "all" list in `apps/api/plane/app/views/notification/base.py` (A12), with a test in `apps/api/plane/tests/contract/time_tracking/test_notifications.py`
- [X] T044 [P] Implement the daily counter in `apps/api/plane/utils/time_tracking/metrics.py`, using an atomic upsert on data-model.md `TimeTrackingDailyMetric.workspace`, data-model.md `TimeTrackingDailyMetric.date`, data-model.md `TimeTrackingDailyMetric.measure` and data-model.md `TimeTrackingDailyMetric.label`
- [X] T045 Create `apps/web/services/time-tracking/config.service.ts`, the root store `apps/web/store/time-tracking/index.ts` and the hook `apps/web/hooks/store/use-time-tracking.ts`; register the store in `apps/web/store/root.store.ts` and clear it on sign-out and on change of workspace. Needs T003
- [X] T046 Create the project settings page (tracking toggle, Client name, Billable by default) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/time-tracking/page.tsx` and `header.tsx`; register it in `apps/web/app/routes/core.ts`, `packages/constants/src/settings/project.ts` and `apps/web/components/settings/project/sidebar/item-icon.tsx`; add the fields to the project types in `packages/types/src/project/` and the strings to `packages/i18n/src/locales/<lang>/time-tracking.json`. Hidden when the instance switch is off

**Checkpoint**: Foundation ready. Existing deletion, member and project tests still pass; user stories can begin

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: People log time by timer or by hand, and the **Time** tab shows entries and totals.

**Independent Test**: Turn tracking on in one project, log time by timer and by hand as a member and as a guest, and check entries and totals on the Time tab (quickstart scenario 1).

### Tests for User Story 1

- [X] T047 [P] [US1] Write `apps/api/plane/tests/contract/time_tracking/test_worklogs.py`: list, create, edit, delete and time-impact per `app-api.md`; guest and project-admin rules (FR-012, FR-013) with the notification to the person concerned; newest-first order; no `value` or `currency` key for non-finance callers
- [X] T048 [P] [US1] Write `apps/api/plane/tests/contract/time_tracking/test_reference_refusals.py`: missing, other workspace, no project access and restricted guest give byte-identical bodies. Parametrise by route and reference form so later stories can add theirs
- [X] T049 [P] [US1] Write `apps/api/plane/tests/contract/time_tracking/test_timer.py`: start, stop, save, discard, repeated stop, under one minute, over 24 hours, past midnight, timezone change, each `blocked_reason`, `timer_needs_attention`, `timer_changed`, deleted work item, and starting on two devices from two connections
- [X] T050 [P] [US1] Write `apps/api/plane/tests/unit/time_tracking/test_worklog_activity.py`: created, updated and removed entries in work-item activity, a move not naming the other item, no subscriber notifications, no money

### Implementation for User Story 1

- [X] T051 [P] [US1] Create the worklog serializers without money fields in `apps/api/plane/app/serializers/time_tracking/worklog.py`
- [X] T052 [US1] Implement the worklog and time-impact endpoints in `apps/api/plane/app/views/time_tracking/worklog.py` and add the routes to `apps/api/plane/app/urls/time_tracking.py`. Show estimate and remaining only under the conditions of D17. Needs T051
- [X] T053 [US1] Implement start, stop, save and discard in `apps/api/plane/utils/time_tracking/timer.py` (D7), saving through `entries.py`. Set data-model.md `RunningTimer.start_date` at start and data-model.md `RunningTimer.blocked_reason` when a save fails; notify the person when an automatic stop is capped
- [X] T054 [US1] Implement the timer endpoints in `apps/api/plane/app/views/time_tracking/timer.py` with `apps/api/plane/app/serializers/time_tracking/timer.py`, and add the routes to `apps/api/plane/app/urls/time_tracking.py`. The `/api/users/me/timer/` routes must return only the caller's timer. Needs T053
- [X] T055 [US1] Add worklog activity functions to `apps/api/plane/bgtasks/issue_activities_task.py` with `field="worklog"` and no notifications (D15), and queue them on commit from the hook in `apps/api/plane/utils/time_tracking/entries.py`
- [X] T056 [P] [US1] Add the strings for the Time tab, timer, activity and delete warnings to `packages/i18n/src/locales/<lang>/time-tracking.json` in all 22 locales, following the `translate` skill
- [X] T057 [P] [US1] Create `apps/web/services/time-tracking/worklog.service.ts` and `apps/web/services/time-tracking/timer.service.ts`, with their types in `packages/types/src/time-tracking.ts`
- [X] T058 [US1] Create `apps/web/store/time-tracking/worklogs.store.ts` and `apps/web/store/time-tracking/timer.store.ts` and register them in `apps/web/store/time-tracking/index.ts`. The timer uses the server clock offset and refetches on focus, every 60 s and after `timer_changed` (`ui.md`, Behaviour)
- [X] T059 [P] [US1] Create the entry form (duration, date, description, billable, person for project admins) in `apps/web/components/time-tracking/worklog-form.tsx`
- [X] T060 [US1] Create the Time tab in `apps/web/components/time-tracking/work-item-time-tab/root.tsx`, `summary.tsx` and `entry-item.tsx`, and add it to `apps/web/components/issues/issue-detail/issue-activity/root.tsx`, `activity-tabs.tsx` and `helper.tsx` in that folder, for the full page and peek view. Reuse the existing worklog empty state from `packages/blocks`. Needs T059
- [X] T061 [US1] Create the header timer, stop form and `blocked_reason` dialog in `apps/web/components/time-tracking/timer/header-timer.tsx`, `stop-modal.tsx` and `blocked-modal.tsx`, and mount the timer in `apps/web/components/navigation/top-navigation-root.tsx`. Announce state changes politely, not the ticking time. Needs T059
- [X] T062 [P] [US1] Show `worklog` entries in the activity list: new `apps/web/components/issues/issue-detail/issue-activity/activity/actions/worklog.tsx`, wired into that folder's `index.ts` and into `../activity-list.tsx`. Needs T055
- [X] T063 [P] [US1] Show the time-impact warning and the `approved_time_exists` list in `apps/web/components/issues/delete-issue-modal.tsx`, `apps/web/components/inbox/modals/delete-issue-modal.tsx`, `apps/web/components/core/modals/bulk-delete-issues-modal.tsx` and `apps/web/components/project/delete-project-modal.tsx`. Needs T057
- [X] T064 [P] [US1] Render `timesheet` and `time_tracking` notifications with their links in `apps/web/components/workspace-notifications/sidebar/notification-card/item.tsx` and `content.tsx`, with the types in `packages/types/src/workspace-notifications.ts`

**Checkpoint**: Time can be logged and seen on work items. Finance viewers see values only after US4

---

## Phase 4: User Story 2 - Fill in a weekly timesheet (Priority: P1)

**Goal**: One weekly grid across all projects, with rows from recent items or pasted references.

**Independent Test**: As one person in two projects, build a week from recent items, a link, an identifier and a UUID, type hours, reload, and check that work-item entries and the grid agree (quickstart scenario 2).

### Tests for User Story 2

- [X] T065 [P] [US2] Write `apps/api/plane/tests/contract/time_tracking/test_timesheet.py`: untouched week as an unsaved draft, current week in the person's timezone, rows with and without time, row removal, recent items (30 days, still openable, at most 25), over-24 h days, restricted rows without work-item or project IDs, deletion of own entries on them
- [X] T066 [P] [US2] Write `apps/api/plane/tests/unit/time_tracking/test_cells.py`: total typed becomes the exact difference, rounding of the typed total, `below_other_entries`, clearing, total equal to the other entries, date outside the week, row not in the timesheet, correction with tracking off (D8)
- [X] T067 [P] [US2] Add the row route to `apps/api/plane/tests/contract/time_tracking/test_reference_refusals.py` and cell-total cases to `packages/utils/src/time-tracking.test.ts`

### Implementation for User Story 2

- [X] T068 [US2] Implement owner redaction in `apps/api/plane/utils/time_tracking/redaction.py` per "Redaction" in `access-and-locking.md`
- [X] T069 [P] [US2] Add the cell operation to `apps/api/plane/utils/time_tracking/entries.py` (D8), relying on the uniqueness rule of data-model.md `IssueWorklog.source`
- [X] T070 [US2] Add reading a week, adding and removing rows, and recent work items to `apps/api/plane/utils/time_tracking/timesheets.py`; row uniqueness per data-model.md `TimesheetRow.issue`. Needs T068
- [X] T071 [US2] Implement the week, cells, rows and recent-work-items endpoints in `apps/api/plane/app/views/time_tracking/timesheet.py` with `apps/api/plane/app/serializers/time_tracking/timesheet.py`, and add the routes to `apps/api/plane/app/urls/time_tracking.py`. Needs T069, T070
- [X] T072 [P] [US2] Add the strings for navigation and the grid to `packages/i18n/src/locales/<lang>/time-tracking.json` in all 22 locales, following the `translate` skill
- [X] T073 [P] [US2] Create `apps/web/services/time-tracking/timesheet.service.ts` and `apps/web/store/time-tracking/timesheet.store.ts` with their types in `packages/types/src/time-tracking.ts`, and register the store in `apps/web/store/time-tracking/index.ts`
- [X] T074 [US2] Add **Time** to `WORKSPACE_SIDEBAR_STATIC_NAVIGATION_ITEMS_LINKS` in `packages/constants/src/workspace.ts`, its icon in `apps/web/components/workspace/sidebar/helper.tsx`, and the condition on the instance switch in `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`
- [X] T075 [US2] Create the Time section in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/layout.tsx` and `header.tsx`, and My timesheet with `?week=` in `time/timesheet/page.tsx` of the same folder; register both in `apps/web/app/routes/core.ts`
- [X] T076 [US2] Create the grid in `apps/web/components/time-tracking/timesheet/root.tsx`, `grid.tsx`, `grid-row.tsx` and `grid-cell.tsx`, with the ARIA grid pattern, cell names, source marker and `below_other_entries` handling of `ui.md`. Needs T073, T075
- [X] T077 [US2] Create the add-row control (recent search and pasted reference, one message for every failure) in `apps/web/components/time-tracking/timesheet/add-row.tsx`

**Checkpoint**: US1 and US2 work together: entries appear in both places

---

## Phase 5: User Story 3 - Submit and approve a week (Priority: P1)

**Goal**: A week goes to one approver, who approves exactly what was shown; an approved week is locked.

**Independent Test**: Submit weeks for people with different leads; approve, reject, edit during review and reopen, checking who can act and what is locked at each step (quickstart scenarios 3 and 4).

### Tests for User Story 3

- [X] T078 [P] [US3] Write `apps/api/plane/tests/unit/time_tracking/test_routing.py`: the order of FR-026, ties, zero hours, a lead who left, an author who is project admin or a workspace admin in the project, a sole workspace admin without default approver
- [X] T079 [P] [US3] Write `apps/api/plane/tests/contract/time_tracking/test_approval.py`: every state change and refusal in data-model.md and in "Operations" of `access-and-locking.md`; self-approval refused for every role and route; approve selected with one changed week; stale approver refused before re-routing has run; 404 for uninvolved people; blank and overlong reasons
- [X] T080 [P] [US3] Write `apps/api/plane/tests/contract/time_tracking/test_approval_concurrency.py` with two connections: edit against approve, two approvers at once, delete against approve, delete parent against approve child
- [X] T081 [P] [US3] Write `apps/api/plane/tests/contract/time_tracking/test_locked_week.py`: every write route returns `week_locked` and nothing changes. Parametrise by route so US7 and US8 can add theirs
- [X] T082 [P] [US3] Write `apps/api/plane/tests/contract/time_tracking/test_approval_redaction.py`: a lead sees "Other projects" without IDs, titles or descriptions in detail, `changes`, activity and comments; admins and the default approver see all; no money for anyone
- [X] T083 [P] [US3] Write `apps/api/plane/tests/contract/time_tracking/test_time_settings.py`: only workspace admins read and change; the default approver must be an active member; a changed increment leaves existing entries as they are

### Implementation for User Story 3

- [X] T084 [US3] Implement `route_timesheet()` and "can this person act now" in `apps/api/plane/utils/time_tracking/routing.py` (D5), returning values allowed by data-model.md `Timesheet.approver_basis`, data-model.md `Timesheet.approver` and data-model.md `Timesheet.approver_project`
- [X] T085 [US3] Run routing for submitted weeks from the hook in `apps/api/plane/utils/time_tracking/entries.py` and from `apps/api/plane/utils/time_tracking/deletion_guard.py`; record `approver_changed` and notify the old and new approver. Needs T084
- [X] T086 [US3] Add submit, approve, approve selected, reject, reopen and comment to `apps/api/plane/utils/time_tracking/timesheets.py`, with checks in the order given in `access-and-locking.md`. Enforce data-model.md `Timesheet.rejection_reason` (narrowed here: not blank on reject) and data-model.md `TimesheetComment.body`; maintain data-model.md `Timesheet.approved_version` and data-model.md `Timesheet.approval_count`. Reopen calls a sent-export check that T133 fills in. Needs T084
- [X] T087 [US3] Add approver redaction for entries, activity and `changes` to `apps/api/plane/utils/time_tracking/redaction.py`
- [X] T088 [US3] Implement submit in `apps/api/plane/app/views/time_tracking/timesheet.py`, and approvals list, detail, approve, approve-selected, reject, reopen, activity and comments in `apps/api/plane/app/views/time_tracking/approval.py` with `apps/api/plane/app/serializers/time_tracking/approval.py`; add the routes to `apps/api/plane/app/urls/time_tracking.py`, `goes_to` to the week response and `can_approve` to time-config. Needs T086, T087
- [X] T089 [US3] Queue the notifications of FR-027 and FR-028 on commit through `apps/api/plane/bgtasks/timesheet_notification_task.py`. When nobody but the author can approve, prompt that admin to appoint a default approver
- [X] T090 [US3] Create `apps/api/plane/bgtasks/timesheet_reroute_task.py`; schedule its 15-minute sweep in `apps/api/plane/celery.py` and import it in `apps/api/plane/settings/common.py`. Queue it on commit from `apps/api/plane/utils/time_tracking/membership.py`, from role changes in `apps/api/plane/app/views/workspace/member.py`, from member changes in `apps/api/plane/app/views/project/member.py` and `apps/api/plane/api/views/member.py`, and from lead changes in `apps/api/plane/app/views/project/base.py` and `apps/api/plane/api/views/project.py`. Test in `apps/api/plane/tests/unit/time_tracking/test_reroute_task.py`
- [X] T091 [US3] Add `GET, PATCH W/time-settings/` to `apps/api/plane/app/views/time_tracking/settings.py` and `apps/api/plane/app/urls/time_tracking.py`, validating data-model.md `WorkspaceTimeSettings.default_approver` and data-model.md `WorkspaceTimeSettings.rounding_minutes`; default-approver changes queue re-routing
- [X] T092 [P] [US3] Add the strings for submission, approvals, week activity, notifications and workspace settings to `packages/i18n/src/locales/<lang>/time-tracking.json` in all 22 locales, following the `translate` skill
- [X] T093 [P] [US3] Create `apps/web/services/time-tracking/approval.service.ts` and `apps/web/store/time-tracking/approvals.store.ts` with their types in `packages/types/src/time-tracking.ts`, and register the store in `apps/web/store/time-tracking/index.ts`
- [X] T094 [US3] Add status, "Goes to", submit, rejection reason and the read-only state of a locked week to `apps/web/components/time-tracking/timesheet/root.tsx`, with a new `submit-bar.tsx` in that folder
- [X] T095 [US3] Create the approvals list with Approve selected and a result for each week in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/page.tsx` and `apps/web/components/time-tracking/approvals/list.tsx`; register the route in `apps/web/app/routes/core.ts`. Needs T093
- [X] T096 [US3] Create the week review in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/[timesheetId]/page.tsx` and `apps/web/components/time-tracking/approvals/detail.tsx`, `changes.tsx` and `reject-modal.tsx`; register the route in `apps/web/app/routes/core.ts`. Send the displayed `content_version`, show `changes` on `content_changed`, never retry automatically; flags use icon and text
- [X] T097 [P] [US3] Create the comments and activity of a week, in plain text, in `apps/web/components/time-tracking/timesheet/week-activity.tsx`, and use it in the timesheet and the review. Needs T093, T096
- [X] T098 [P] [US3] Create the workspace settings page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/page.tsx` and `header.tsx`; register it in `apps/web/app/routes/core.ts`, `packages/constants/src/settings/workspace.ts`, `packages/types/src/settings.ts` and `apps/web/components/settings/workspace/sidebar/item-icon.tsx`. Needs T091

**Checkpoint**: Beta scope (plan steps 0–3) is complete. The instance switch may now be turned on for design partners

---

## Phase 6: User Story 4 - Maintain rates (Priority: P2)

**Goal**: Billing managers keep bill and cost rates; finance viewers see values, and nobody else can.

**Independent Test**: Set rates with two effective dates and a project override, then confirm what a finance viewer sees and that nobody else can obtain it (quickstart scenario 5).

### Tests for User Story 4

- [X] T099 [P] [US4] Write `apps/api/plane/tests/unit/time_tracking/test_rates.py`: effective dates, override before default, missing against a real zero, half-up rounding to the minor unit of each currency, currencies kept apart
- [X] T100 [P] [US4] Write `apps/api/plane/tests/contract/time_tracking/test_rate_card.py`: finance viewers only on every route, change history, negative amounts, project on a cost rate, unknown currency, project of another workspace; only workspace admins grant the flag, and removal takes effect on the next request
- [X] T101 [P] [US4] Write `apps/api/plane/tests/contract/time_tracking/test_money_absent.py`: a recursive key search over every feature response, notification, email and activity for non-finance people finds no rate, value, cost, margin or currency. Parametrise by route so US5–US8 can add theirs

### Implementation for User Story 4

- [X] T102 [US4] Implement rate lookup, bulk valuation and rounding in `apps/api/plane/utils/time_tracking/rates.py` (D11), following the lookup rule at data-model.md `MemberRate.effective_from`
- [X] T103 [US4] Add create, change and delete of rates and the contractor mark to `apps/api/plane/utils/time_tracking/rates.py`, each writing a MemberRateChange; validate data-model.md `MemberRate.kind`, data-model.md `MemberRate.project`, data-model.md `MemberRate.amount` and data-model.md `MemberRate.currency`
- [X] T104 [US4] Implement the rate-card endpoints in `apps/api/plane/app/views/time_tracking/rate.py` with `apps/api/plane/app/serializers/time_tracking/rate.py`, and `PUT W/members/{pk}/billing-manager/` in `apps/api/plane/app/views/time_tracking/settings.py`; add the routes to `apps/api/plane/app/urls/time_tracking.py`. Needs T103
- [X] T105 [US4] Add the finance subclass with `value`, `currency` and `value_missing` to `apps/api/plane/app/serializers/time_tracking/worklog.py`, and choose it in `apps/api/plane/app/views/time_tracking/worklog.py` only for finance viewers. Needs T102
- [X] T106 [P] [US4] Add the strings for rates, billing manager and value to `packages/i18n/src/locales/<lang>/time-tracking.json` in all 22 locales, following the `translate` skill
- [X] T107 [P] [US4] Create `apps/web/services/time-tracking/finance.service.ts` and `apps/web/store/time-tracking/finance.store.ts` with their finance-only types in `packages/types/src/time-tracking.ts`, and register the store in `apps/web/store/time-tracking/index.ts`
- [X] T108 [US4] Create the rate card in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/billing-rates/page.tsx` and `header.tsx`, and `apps/web/components/time-tracking/rates/root.tsx`, `rate-form.tsx` and `change-history.tsx`; register the route in `apps/web/app/routes/core.ts`. Needs T107
- [X] T109 [US4] Add Billing rates to `packages/constants/src/settings/workspace.ts` with an extra `is_finance_viewer` condition in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/layout.tsx` and `apps/web/components/settings/workspace/sidebar/item-categories.tsx`, since access there is by role only
- [X] T110 [P] [US4] Add the billing-manager switch for admins to `apps/web/components/workspace/settings/useMemberColumns.tsx` and `member-columns.tsx`. Needs T107
- [X] T111 [P] [US4] Show value or "No rate" to finance viewers in `apps/web/components/time-tracking/work-item-time-tab/entry-item.tsx`. Needs T105

**Checkpoint**: Values appear on the Time tab for finance viewers only

---

## Phase 7: User Story 5 - See where time went (Priority: P2)

**Goal**: Built-in, custom and saved reports, each limited to what the viewer may see.

**Independent Test**: Save one report and open its link as people with different projects and roles, comparing it with direct totals of the entries each may see (quickstart scenario 6).

### Tests for User Story 5

- [X] T112 [P] [US5] Write `apps/api/plane/tests/unit/time_tracking/test_reports.py`: every grouping, column and filter against direct totals, utilization, date presets in the workspace timezone, the 366-day limit, several labels on an entry, two currencies, margin with mixed currencies, missing rates
- [X] T113 [P] [US5] Write `apps/api/plane/tests/contract/time_tracking/test_reports_access.py`: scope for admin, member and restricted guest; profitability, money columns and ordering refused in `run/` but left out of a saved report; hidden filters counted and never named; a filter on only inaccessible projects gives an empty report; only the creator and admins change a report
- [X] T114 [P] [US5] Write `apps/api/plane/tests/contract/time_tracking/test_reports_cache.py`: the same `as_of` for equal entitlement, no sharing between different scope or finance status or between restricted guests, removal from a project effective at once

### Implementation for User Story 5

- [X] T115 [US5] Implement validation and normalising of a definition in `apps/api/plane/utils/time_tracking/reports.py`, refusing unknown keys; it is the schema meant by data-model.md `SavedTimeReport.definition`
- [X] T116 [US5] Implement the aggregate query, intersection with `report_scope`, money columns and notes in `apps/api/plane/utils/time_tracking/reports.py` (D14), valuing each entry by the same rules and rounding as `rates.py`. Needs T115
- [X] T117 [US5] Add the entitlement cache key, 10-minute reuse, per-key lock, and the opening-time and reuse counters to `apps/api/plane/utils/time_tracking/reports.py`. Entitlement is read before every lookup. Needs T116
- [X] T118 [US5] Implement the report endpoints in `apps/api/plane/app/views/time_tracking/report.py` with `apps/api/plane/app/serializers/time_tracking/report.py` (name per data-model.md `SavedTimeReport.name`), and add the routes to `apps/api/plane/app/urls/time_tracking.py`; add them to `test_money_absent.py`. Needs T117
- [X] T119 [P] [US5] Add the strings for reports to `packages/i18n/src/locales/<lang>/time-tracking.json` in all 22 locales, following the `translate` skill
- [X] T120 [P] [US5] Create `apps/web/services/time-tracking/report.service.ts` and `apps/web/store/time-tracking/reports.store.ts` with their types in `packages/types/src/time-tracking.ts`, and register the store in `apps/web/store/time-tracking/index.ts`
- [X] T121 [US5] Create the reports list (built-in and saved, Profitability for finance viewers only) in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/page.tsx` and `apps/web/components/time-tracking/reports/list.tsx`; register the route in `apps/web/app/routes/core.ts`
- [X] T122 [US5] Create the report screen in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/[reportId]/page.tsx` and `apps/web/components/time-tracking/reports/root.tsx`, `builder.tsx`, `table.tsx` and `save-modal.tsx`, with "as of", the limited note, totals per currency and "Margin unavailable"; register the route in `apps/web/app/routes/core.ts`. Needs T120
- [X] T123 [US5] Create `apps/api/plane/tests/performance/seed_time_entries.py` (2 million entries, 200 projects, 60 people; development only) and run quickstart scenario 9. Record the result in the PR; if 95% are not under 1.5 s, open the rollup follow-up of D14 before release

**Checkpoint**: Reports work for every role

---

## Phase 8: User Story 6 - Export approved time for billing and payouts (Priority: P2)

**Goal**: Monthly billing and payout files that reconcile with approved entries, stay private and can be marked as sent.

**Independent Test**: With a month of approved and unapproved entries, create both exports, reconcile them, mark one as sent and try to reopen a covered week (quickstart scenario 7).

### Tests for User Story 6

- [X] T124 [P] [US6] Extend `apps/api/plane/tests/unit/utils/test_csv_export_sanitization.py` with leading spaces before each formula character, and line breaks
- [X] T125 [P] [US6] Write `apps/api/plane/tests/unit/time_tracking/test_export_files.py`: columns, order, totals, Xero numbering and dates, payout subtotals, file names, and lines reconciling with entries
- [X] T126 [P] [US6] Write `apps/api/plane/tests/contract/time_tracking/test_exports.py`: finance viewers only; preview; `missing_rates` in the request and in the task; changed project match; unapproved weeks and left-out entries counted; empty export; download refused when signed out or no longer a finance viewer; bytes unchanged after rate and name changes
- [X] T127 [P] [US6] Write `apps/api/plane/tests/contract/time_tracking/test_mark_sent.py`: `already_sent`, `week_changed`, `lines_already_sent`, `in_sent_export` with the export's name, and reopen against mark-sent from two connections

### Implementation for User Story 6

- [X] T128 [P] [US6] Extend `sanitize_csv_value` in `apps/api/plane/utils/csv_utils.py` per "Text safety" in `export-files.md`
- [X] T129 [US6] Implement preview and selection (client match, projects, month, already sent, gaps, counts) in `apps/api/plane/utils/time_tracking/exports.py`, validating data-model.md `TimeExport.kind`, data-model.md `TimeExport.format`, data-model.md `TimeExport.month` and data-model.md `TimeExport.project_ids`
- [X] T130 [US6] Implement generation in one `REPEATABLE READ` transaction, with line snapshots, covered weeks and the three file layouts, in `apps/api/plane/utils/time_tracking/exports.py` (D12, D13; `export-files.md`; at most 100,000 lines). Write data-model.md `TimeExportFile.content` and data-model.md `TimeExportFile.sha256` once; store data-model.md `TimeExportTimesheet.approval_count`. Needs T128, T129
- [X] T131 [US6] Create `apps/api/plane/bgtasks/time_export_task.py`, imported in `apps/api/plane/settings/common.py`, and the template `apps/api/templates/emails/notifications/time-export-ready.html`, which links to `/time/exports?download={id}` and never to a file. Status values per data-model.md `TimeExport.status`. Needs T130
- [X] T132 [US6] Implement mark-as-sent in `apps/api/plane/utils/time_tracking/exports.py` per `access-and-locking.md`, setting data-model.md `TimeExport.sent_at` and data-model.md `TimeExport.sent_by`
- [X] T133 [US6] Fill in the sent-export check of reopen in `apps/api/plane/utils/time_tracking/timesheets.py`. Must be merged in the same PR as T132
- [X] T134 [US6] Implement the export endpoints and the streamed download in `apps/api/plane/app/views/time_tracking/export.py` with `apps/api/plane/app/serializers/time_tracking/export.py`, and add the routes to `apps/api/plane/app/urls/time_tracking.py`. The download checks session and finance status each time; listings never load the content. Needs T131, T132
- [X] T135 [P] [US6] Add the strings for exports to `packages/i18n/src/locales/<lang>/time-tracking.json` in all 22 locales, following the `translate` skill
- [X] T136 [P] [US6] Add export calls and types to `apps/web/services/time-tracking/finance.service.ts`, `apps/web/store/time-tracking/finance.store.ts` and `packages/types/src/time-tracking.ts`
- [X] T137 [US6] Create the exports screen in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/exports/page.tsx` and `apps/web/components/time-tracking/exports/root.tsx`, `create-modal.tsx`, `preview.tsx` and `mark-sent-modal.tsx`; register the route in `apps/web/app/routes/core.ts`. Handle `?download=` after sign-in, confirmation of matched projects and the Xero difference note. Needs T136
- [ ] T138 [US6] Import a generated Xero file into a Xero demo company, and correct the columns in `apps/api/plane/utils/time_tracking/exports.py` and `specs/001-time-tracking/contracts/export-files.md` if needed. Needs a person with a Xero account; blocks release of the Xero format, not development

**Checkpoint**: Month-end billing and payouts work from approved time

---

## Phase 9: User Story 7 - Turn meetings into time (Priority: P3)

**Goal**: A connected calendar offers meetings as suggestions that become entries with one click.

**Independent Test**: Connect a sample calendar, check the suggestions, convert one, break the calendar and check the diagnosis, then disconnect (quickstart scenario 8).

### Tests for User Story 7

- [X] T139 [P] [US7] Write `apps/api/plane/tests/unit/time_tracking/test_calendar_addresses.py`: the destination table of `calendar-fetch.md` for IPv4, IPv6, embedded and metadata addresses, never-list before allow list, webhook lists not consulted, allow list empty on Cloud. Confirm that `apps/api/plane/tests/unit/bg_tasks/test_ssrf_advisories.py` still passes unchanged
- [X] T140 [P] [US7] Write `apps/api/plane/tests/unit/time_tracking/test_calendar_fetch.py` with a local test server: rebinding, refusal at each redirect, more than 5 redirects, credentials not sent to a redirect target, compressed and oversized bodies, slow server, extract only for public final addresses, address never in logs or exceptions
- [X] T141 [P] [US7] Write `apps/api/plane/tests/unit/time_tracking/test_calendar_events.py`: skipped event types, recurrence with exceptions, `SECONDLY` rules, 500-event limit, timezones, moved and cancelled events, no duplicates, matching only openable items with no trace of others
- [X] T142 [P] [US7] Write `apps/api/plane/tests/contract/time_tracking/test_calendar.py`: connect, status, sync limit, convert, `already_converted`, disconnect, no access for others including admins, workspace setting off, pause after 10 failures with one notification, extract deleted when required; add conversion to `test_reference_refusals.py` and `test_locked_week.py`

### Implementation for User Story 7

- [X] T143 [P] [US7] Add `icalendar` and `recurring-ical-events` with `uv add` in `apps/api/` (D9), updating `apps/api/pyproject.toml` and `apps/api/uv.lock`
- [X] T144 [P] [US7] Add `is_never_allowed_ip()` and an opt-in parameter to `apps/api/plane/utils/ip_address.py` and `apps/api/plane/utils/url_security.py`, leaving webhook behaviour unchanged (D9)
- [X] T145 [US7] Add `TIME_TRACKING_CALENDAR_ALLOWLIST` to `apps/api/plane/utils/instance_config_variables/core.py` and validate it in `apps/api/plane/license/api/views/configuration.py` per `calendar-fetch.md`; reject it when not self-managed. Test in `apps/api/plane/tests/contract/time_tracking/test_calendar_allowlist.py`. Needs T144
- [X] T146 [US7] Implement destination checks, limits, redirects, failure codes and extracts in `apps/api/plane/utils/calendar_fetch.py`. Extract per data-model.md `CalendarFeed.last_response_extract`. No fetch exception leaves the module (A16). Needs T144, T145
- [X] T147 [US7] Implement expansion and conversion to suggestions in `apps/api/plane/utils/time_tracking/calendar_events.py`: data-model.md `CalendarSuggestion.event_key`, data-model.md `CalendarSuggestion.duration_minutes` and data-model.md `CalendarSuggestion.title`. Needs T143
- [X] T148 [US7] Create `apps/api/plane/bgtasks/calendar_sync_task.py` with one task per feed, time limits, per-feed lock, revision check, pausing and failure counters, plus the 15-minute scheduler in `apps/api/plane/celery.py` and the import in `apps/api/plane/settings/common.py`. Follow data-model.md `CalendarFeed.url_revision` and data-model.md `CalendarFeed.consecutive_failures`; task arguments hold the feed ID only. Needs T146, T147
- [X] T149 [US7] Implement the calendar-feed and suggestion endpoints in `apps/api/plane/app/views/time_tracking/calendar.py` with `apps/api/plane/app/serializers/time_tracking/calendar.py`, and add the routes to `apps/api/plane/app/urls/time_tracking.py`. Refuse to save when data-model.md `CalendarFeed.url_encrypted` would be empty (A17); re-resolve matches on every read; count suggestions shown and converted; set `last_opened_at` when `apps/api/plane/app/views/time_tracking/timesheet.py` returns the own week. Needs T148
- [X] T150 [P] [US7] Add the strings for the calendar panel, failure causes and suggestions to `packages/i18n/src/locales/<lang>/time-tracking.json` in all 22 locales, following the `translate` skill
- [X] T151 [P] [US7] Add the allowed calendar servers, on self-managed only, to `apps/admin/app/(all)/(dashboard)/time-tracking/form.tsx`. Needs T145
- [X] T152 [P] [US7] Create `apps/web/services/time-tracking/calendar.service.ts` with its types in `packages/types/src/time-tracking.ts`, and add feed and suggestions to `apps/web/store/time-tracking/timesheet.store.ts`
- [X] T153 [US7] Create the calendar panel and suggestions in `apps/web/components/time-tracking/calendar/panel.tsx`, `failure.tsx` and `suggestion-item.tsx`, and mount them in `apps/web/components/time-tracking/timesheet/root.tsx`. Render the extract as a text node in `<pre>`; keep Disconnect available when suggestions are off. Needs T152
- [X] T154 [US7] Have `apps/api/plane/utils/calendar_fetch.py` and the changes to `apps/api/plane/utils/ip_address.py` and `apps/api/plane/utils/url_security.py` reviewed for security, and fix the findings. Blocks release of this story

**Checkpoint**: Meetings become entries; no request reaches a non-permitted address

---

## Phase 10: User Story 8 - Log time from other tools (Priority: P3)

**Goal**: Entries through the public API, and import of one's own week from CSV.

**Independent Test**: Create, list, change and delete entries with a personal API token, import a week, and repeat the refusals from Stories 1–3.

### Tests for User Story 8

- [X] T155 [P] [US8] Write `apps/api/plane/tests/contract/time_tracking/test_public_api.py`: every route in `public-api.md`, ignored system fields, both duration forms and both at once refused, `member` for project admins only, null work item when it can no longer be opened, no money for finance viewers either, switch off; add the routes to `test_reference_refusals.py`, `test_locked_week.py`, `test_money_absent.py` and `test_role_matrix.py`
- [X] T156 [US8] Write `apps/api/plane/tests/contract/time_tracking/test_csv_import.py`: each row and file error of `export-files.md`, nothing saved with one bad row, `week_has_time` and `confirm_existing`, optional columns, header case, a leading apostrophe; add the import to `test_reference_refusals.py` and `test_locked_week.py` (files T155 also changes)

### Implementation for User Story 8

- [X] T157 [P] [US8] Create `apps/api/plane/api/serializers/time_entry.py` without money fields and export it from `apps/api/plane/api/serializers/__init__.py`
- [X] T158 [US8] Implement the endpoints in `apps/api/plane/api/views/time_entry.py` with OpenAPI decorators, calling the same service functions as the app, and the routes in `apps/api/plane/api/urls/time_entry.py`, included from `apps/api/plane/api/urls/__init__.py`. Needs T157
- [X] T159 [P] [US8] Implement parsing, whole-file validation and the single-transaction write in `apps/api/plane/utils/time_tracking/csv_import.py` (D22), saving through `entries.py`; limits on text and duration per data-model.md `IssueWorklog.description` and data-model.md `IssueWorklog.duration_minutes`
- [X] T160 [US8] Add `POST W/timesheets/me/import/` to `apps/api/plane/app/views/time_tracking/timesheet.py` and `apps/api/plane/app/urls/time_tracking.py`. Needs T159
- [X] T161 [P] [US8] Add the strings for the import to `packages/i18n/src/locales/<lang>/time-tracking.json` in all 22 locales, following the `translate` skill
- [X] T162 [US8] Create the import dialog with the error for each row and the existing-time confirmation in `apps/web/components/time-tracking/timesheet/import-modal.tsx`, open it from `root.tsx` in that folder, and add the call to `apps/web/services/time-tracking/timesheet.service.ts`

**Checkpoint**: All user stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks and changes that span stories (plan step 9)

- [X] T163 [P] Derive the remaining measures of FR-075 in `apps/api/plane/utils/time_tracking/metrics.py` and add instance totals to `apps/api/plane/license/bgtasks/telemetry_metrics.py`, respecting the opt-out (D20). Test in `apps/api/plane/tests/unit/time_tracking/test_metrics.py` that no user ID, description, calendar content or rate is included
- [X] T164 [P] Write `apps/api/plane/tests/contract/time_tracking/test_switch_off.py`: `feature_disabled` on every app and public route, scheduled jobs do nothing, the deletion guard stays active, and data is intact when the switch is turned on again
- [X] T165 [P] Write `apps/api/plane/tests/contract/time_tracking/test_public_boards.py`: no time data or client name on published boards and work-item pages (FR-006)
- [X] T166 Complete `apps/api/plane/tests/contract/time_tracking/test_role_matrix.py` and `test_money_absent.py` for every route of all stories, including webhook payloads (SC-006)
- [ ] T167 Check the grid, timer and approvals by keyboard and with VoiceOver or NVDA (quickstart scenario 11), and fix the findings in `apps/web/components/time-tracking/`
- [X] T168 [P] Review `packages/i18n/src/locales/*/time-tracking.json` as the `translate` skill describes, and run `pnpm --filter=@plane/i18n check:sync`
- [X] T169 Run all automated checks in `specs/001-time-tracking/quickstart.md`: full backend suite, `pnpm --filter=@plane/utils test`, `pnpm check`, ruff, `makemigrations --check`
- [X] T170 Run scenarios 1–8 and 10 of `specs/001-time-tracking/quickstart.md` by hand and fix what fails
- [ ] T171 For the 1.14 release, change the default of `IS_TIME_TRACKING_ENABLED` to `1` in `apps/api/plane/utils/instance_config_variables/core.py` (FR-071). Instances that already stored `0` during development keep it; say so in the release notes. Needs T138, T154 and T170, or those formats and stories left out of the release

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─> Foundational ─┬─> US1 ─> US4 ─┐
                       │               ├─> US5
                       └─> US2 ─> US3 ─┤
                            │      │   └─> US6
                            │      └─> US8
                            └─> US7
All stories in the release ─> Polish
```

| Phase | Needs | Reason |
|---|---|---|
| US1 | Foundational | |
| US2 | Foundational | grid can be tested without US1; both use the same write service |
| US3 | US2 | reviews and submits the week that US2 reads |
| US4 | US1 | value is shown on the Time tab |
| US5 | US3, US4 | approval status and money columns |
| US6 | US3, US4 | approved weeks and rates |
| US7 | US2 | suggestions are shown in the timesheet. Its locked-week test needs US3 |
| US8 | US2, US3 | import into the grid; refusals of Stories 1–3 |

### Within Each User Story

- Tests are written first and must fail
- Rules in `apps/api/plane/utils/time_tracking/`, then endpoints, then services and stores, then screens
- Finish the story's checkpoint before the next priority

### Files that several stories change

Tasks in different stories that touch these files are not parallel with each other, even if marked [P] within their own story: `apps/api/plane/app/urls/time_tracking.py`, `apps/api/plane/utils/time_tracking/entries.py` and `timesheets.py`, `packages/types/src/time-tracking.ts`, `packages/i18n/src/locales/*/time-tracking.json`, `apps/web/app/routes/core.ts`, `apps/web/store/time-tracking/index.ts`, `packages/constants/src/settings/workspace.ts`. Add to them and merge often.

### Parallel Opportunities

- Setup: T002–T005
- Foundational: the tests T019–T024; then T027, T028, T029 and T030
- After Foundational: US1 and US2 at the same time. After US2: US3 and US7. After US3 and US4: US5, US6 and US8
- In every story: its tests with each other, and the i18n and web service tasks beside the backend tasks

---

## Parallel Examples

```bash
# Foundational: rules tests
Task: "T019 access tests in apps/api/plane/tests/unit/time_tracking/test_access.py"
Task: "T020 reference tests in apps/api/plane/tests/unit/time_tracking/test_references.py"
Task: "T023 deletion guard tests in apps/api/plane/tests/contract/time_tracking/test_deletion_guard.py"

# US1: after the endpoints and stores exist
Task: "T062 worklog entries in the activity list"
Task: "T063 warnings in the delete dialogs"
Task: "T064 time notifications in the notification card"

# US2: backend and web side by side
Task: "T069 cell operation in apps/api/plane/utils/time_tracking/entries.py"
Task: "T072 grid strings in 22 locales"
Task: "T073 timesheet service and store in apps/web"

# US3: independent screens
Task: "T097 week comments and activity"
Task: "T098 workspace settings page"

# US4: tests, then small web changes
Task: "T099 rate rules in test_rates.py"
Task: "T100 rate card access in test_rate_card.py"
Task: "T110 billing-manager switch in the member list"
Task: "T111 value on the Time tab"

# US5: tests
Task: "T112 totals in test_reports.py"
Task: "T113 access in test_reports_access.py"
Task: "T114 reuse in test_reports_cache.py"

# US6: independent start
Task: "T128 sanitize_csv_value in apps/api/plane/utils/csv_utils.py"
Task: "T135 export strings in 22 locales"

# US7: beside the fetching work
Task: "T151 allowed servers in apps/admin"
Task: "T152 calendar service and store in apps/web"

# US8: two independent halves
Task: "T157 public API serializer"
Task: "T159 CSV import in apps/api/plane/utils/time_tracking/csv_import.py"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational
2. Complete US1, then stop and check it with quickstart scenario 1
3. Demo it on an instance with the switch turned on

Keep the instance switch **off** on customer instances until US3 is complete: before that, nothing locks logged time (plan, Order of work).

### Incremental Delivery

| Increment | Phases | Target |
|---|---|---|
| Demo | Setup, Foundational, US1 | internal |
| Beta | + US2, US3 | 2027-02-22 |
| Finance | + US4, US5, US6 | |
| 1.14 | + US7, US8, Polish | 2027-04-12 |

US7 and US8 can be moved without affecting the rest. T007 goes in its own PR because it affects every model.

### Parallel Team Strategy

After Foundational, one developer can take US1 then US4, a second US2 then US3, and a third US7 once US2 is merged. US5, US6 and US8 can then be shared out.

---

## Decisions Taken While Generating Tasks

Nobody was available for questions, so these were decided here:

1. **Tests are included**, because `AGENTS.md` and the plan require them, although the skill treats them as optional.
2. **All models are in Foundational**, not in the first story that uses them, because the plan calls for one migration.
3. **The notification task and the daily counter are in Foundational**, since US1 already notifies people (FR-013) and US5 and US7 both count.
4. **The calendar libraries are added in US7**, not in Setup, so the dependency arrives with the story that can be postponed.
5. **`errors.py`, `locks.py` and `calendar_events.py`** are added to the modules listed in the plan, to keep error codes, lock order and event handling in one place each.
6. **Client name is also left out of project webhooks**: they reuse the public `ProjectSerializer`, which returns all fields, a route that D16 does not mention.

Still to be confirmed by the PM or engineering lead before the affected phase: D1, D6, D8, D13, D16 and D17 in research.md, and the "(changes PRD)" items in spec.md.

---

## Decisions Taken While Implementing

Nobody was available for questions, so these were decided here.

**Still open**

- **T138** needs a person with a Xero account. The Xero file follows `contracts/export-files.md` but has never been imported into Xero.
- **T167**: the keyboard part was checked in a browser. VoiceOver or NVDA could not be run, so a person has to check what is announced.
- **T171** waits for T138, so the default of `IS_TIME_TRACKING_ENABLED` stays `0`.

**Reviews and measurements**

- **T154**: reviewed by a second AI reviewer, not by a person. It found no way around the address rules. Four findings were fixed: the body of a redirect was read without a limit (for webhooks and links too), one person could fill the worker queue, recurrence rules could use much memory, and a sync could put a private title back on a converted suggestion. A dedicated Celery queue for calendars was suggested and is left as a deployment decision.
- **T168**: the translations are machine-made and pass the format and plural checks. Native readers should review them, above all "billable" and "contractor" in cs, sk, pl and ka-ge.
- **T123**: with 2 million entries, 95% of openings took at most 0.81 s for each report and grouping measured. Profitability of the whole workspace took 1.21 s, and 0.013 s when reused.

**Behaviour**

1. Extra error code `not_found`, for things of the feature that don't exist or belong to somebody else.
2. Entries that are not billable have value null with `value_missing: "not_billable"`. The value in reports counts billable time only. The margin is null with mixed currencies or missing rates.
3. Emptying a cell removes its timesheet entry; `0` is a typed total. A cell without a row answers `invalid_input`. A timesheet entry moved to a cell that already has one becomes `manual`.
4. Other people see a week only once it was submitted. The recorded approver stays after a rejection.
5. Starting a timer on the item it already runs on returns the running timer. `blocked_reason` is set when saving is refused because of the timer's own item or date, so the reason appears on saving, not on stopping. Another person's timer ID answers `409 timer_changed`.
6. If the projects of a client changed since the preview, the answer is `invalid_input` with `projects`.
7. Recent work items come only from projects with tracking on. Durations in JSON must be text. No rounding is stored as an increment of 1.
8. When calendars are off in a workspace, everything but reading the status and disconnecting answers `forbidden`. The sync limit and reads count per person, over all workspaces.
9. Outsiders get the existing 403 body of the workspace permission classes. Exports show full names.
10. `GET timesheets/approvals/?status=approved` lists approved weeks. The Time tab is shown when the person can log time or there are entries.

**Changes outside the feature**

1. A refused deletion used to be reported as a success and left the page, because the store did not wait for the answer. The delete dialogs now report it and stay.
2. Signing in returns to the full address including its query, which `?download=` and `?week=` need.
3. `?activity=time` opens the Time tab of a work item, for links in notifications.
4. The translation root key is `time`, because `time_tracking` is already a text in `common.json`. The formatter is called `formatMinutes`, because `formatDuration` exists.

---

## Notes

- Commit after each task or logical group; open PRs against `preview`
- Stop at any checkpoint to check the story by itself
