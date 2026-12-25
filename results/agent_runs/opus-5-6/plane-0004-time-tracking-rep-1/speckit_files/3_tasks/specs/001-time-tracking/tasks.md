---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and quickstart.md lists proofs that must be automated. Within each phase, write the tests first and see them fail.

**Organization**: Tasks are grouped by user story, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US8)

## Path Conventions

- API code: `apps/api/plane/`; API tests: `apps/api/plane/tests/`; web app: `apps/web/`; instance admin app: `apps/admin/`; shared TypeScript: `packages/`.
- In `apps/web` paths, `<ws>` means `apps/web/app/(all)/[workspaceSlug]`.
- `W` in endpoint paths means `/api/workspaces/{slug}`, as in contracts/app-api.md.

## Rules for every task

- Follow the seven **Design Rules** in plan.md (access first, writes only through `entries.py`, lock order, side effects on commit, money only through finance serializers, no secrets in tasks or logs, no new columns on `Project` or `WorkspaceMember`).
- `data-model.md` is the only definition of field constraints. Tasks cite `Entity.field`; look the rule up there.
- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- API test files are named `test_time_tracking_*.py`, so that `pytest -k time_tracking` finds them, and use the `unit` or `contract` marker.
- UI text uses keys in the `time-tracking` namespace. While building a screen, add keys to `packages/i18n/src/locales/en/time-tracking.json`; the translation task that ends each story covers the other locales.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, test runner and translation namespace

- [ ] T001 Add `icalendar==7.3.3` and `recurring-ical-events==3.10.3` with `uv add` in `apps/api/pyproject.toml`, and commit the updated `apps/api/uv.lock`
- [ ] T002 [P] Add Vitest to `@plane/utils`: `test` script and `"vitest": "catalog:"` in `packages/utils/package.json`, a node-environment `packages/utils/vitest.config.ts` modelled on the `unit` project in `packages/blocks/vitest.config.ts`, and the updated `pnpm-lock.yaml`
- [ ] T003 [P] Register a `time-tracking` namespace in `packages/i18n/src/constants/namespaces.ts` and create `time-tracking.json` in every folder under `packages/i18n/src/locales/`, starting with shared keys (navigation labels, status names, one message per error code in contracts/app-api.md); use the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: All tables, the shared access rules, week locking, notifications plumbing, and the project switch

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models (one migration for the whole feature)

- [ ] T004 [P] Create `TimeEntry` and `RunningTimer` with their constraints and indexes in `apps/api/plane/db/models/time_tracking/entry.py`. Constraints defined in data-model.md: `TimeEntry.workspace`, `TimeEntry.project`, `TimeEntry.issue`, `TimeEntry.timesheet`, `TimeEntry.member`, `TimeEntry.date`, `TimeEntry.minutes`, `TimeEntry.description`, `TimeEntry.is_billable`, `TimeEntry.source`, `TimeEntry.timer_id`, `TimeEntry.import_key`, `TimeEntry.changed_after_submission`, `RunningTimer.user`, `RunningTimer.workspace`, `RunningTimer.issue`, `RunningTimer.started_at`, `RunningTimer.start_date`, `RunningTimer.stopped_at`, `RunningTimer.blocked_reason`
- [ ] T005 [P] Create `Timesheet`, `TimesheetRow`, `TimesheetActivity` and `TimesheetComment` in `apps/api/plane/db/models/time_tracking/timesheet.py`. `TimesheetActivity.save()` refuses updates of existing rows. Constraints defined in data-model.md: `Timesheet.workspace`, `Timesheet.member`, `Timesheet.week_start`, `Timesheet.status`, `Timesheet.version`, `Timesheet.main_project`, `Timesheet.approver`, `Timesheet.approver_basis`, `Timesheet.submitted_at`, `Timesheet.approved_at`, `Timesheet.approved_by`, `Timesheet.is_self_approved`, `Timesheet.rejection_reason`, `TimesheetRow.timesheet`, `TimesheetRow.issue`, `TimesheetActivity.verb`, `TimesheetActivity.entry_id`, `TimesheetActivity.issue`, `TimesheetActivity.project_id`, `TimesheetActivity.old_value`, `TimesheetActivity.new_value`, `TimesheetComment.comment`
- [ ] T006 [P] Create `WorkspaceTimeSetting` and `ProjectTimeSetting`, each with a helper that returns defaults when no row exists, in `apps/api/plane/db/models/time_tracking/settings.py`. Constraints defined in data-model.md: `WorkspaceTimeSetting.workspace`, `WorkspaceTimeSetting.default_approver`, `WorkspaceTimeSetting.rounding_minutes`, `WorkspaceTimeSetting.is_calendar_enabled`, `ProjectTimeSetting.project`, `ProjectTimeSetting.client_name`, `ProjectTimeSetting.is_billable_default`
- [ ] T007 [P] Create `MemberTimeProfile`, `MemberRate` and append-only `TimeAuditLog` in `apps/api/plane/db/models/time_tracking/rate.py`. Constraints defined in data-model.md: `MemberTimeProfile.workspace`, `MemberTimeProfile.member`, `MemberTimeProfile.is_billing_manager`, `MemberTimeProfile.is_paid_hourly`, `MemberRate.workspace`, `MemberRate.member`, `MemberRate.project`, `MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency`, `MemberRate.effective_date`, `TimeAuditLog.kind`, `TimeAuditLog.old_value`, `TimeAuditLog.new_value`
- [ ] T008 [P] Create `TimeReport` in `apps/api/plane/db/models/time_tracking/report.py`. Constraints defined in data-model.md: `TimeReport.name`, `TimeReport.definition`
- [ ] T009 [P] Create `TimeExport`, `TimeExportFile` and `TimeExportLine`, including the partial unique constraint for sent lines, in `apps/api/plane/db/models/time_tracking/export.py`. Constraints defined in data-model.md: `TimeExport.kind`, `TimeExport.month`, `TimeExport.client_name`, `TimeExport.project`, `TimeExport.format`, `TimeExport.status`, `TimeExportFile.export`, `TimeExportFile.currency`, `TimeExportFile.content`, `TimeExportLine.kind`, `TimeExportLine.entry`, `TimeExportLine.timesheet`, `TimeExportLine.is_missing_rate`, `TimeExportLine.is_sent`
- [ ] T010 [P] Create `CalendarFeed` and `CalendarSuggestion` in `apps/api/plane/db/models/time_tracking/calendar.py`. Constraints defined in data-model.md: `CalendarFeed.workspace`, `CalendarFeed.user`, `CalendarFeed.encrypted_url`, `CalendarFeed.host`, `CalendarFeed.generation`, `CalendarFeed.status`, `CalendarFeed.failure_count`, `CalendarFeed.response_excerpt`, `CalendarSuggestion.workspace`, `CalendarSuggestion.user`, `CalendarSuggestion.feed`, `CalendarSuggestion.occurrence_key`, `CalendarSuggestion.matched_issue`, `CalendarSuggestion.entry`
- [ ] T011 [P] Create `TimeTrackingMetric` in `apps/api/plane/db/models/time_tracking/metric.py`. Constraints defined in data-model.md: `TimeTrackingMetric.workspace`, `TimeTrackingMetric.day`, `TimeTrackingMetric.name`, `TimeTrackingMetric.bucket` (allowed values: Measures table in contracts/events.md)
- [ ] T012 Export the models from `apps/api/plane/db/models/time_tracking/__init__.py` and `apps/api/plane/db/models/__init__.py`, then generate `apps/api/plane/db/migrations/0126_time_tracking.py` with `uv run python manage.py makemigrations db -n time_tracking`; commit the rewritten `apps/api/migrations_lockfile.txt` (depends on T004–T011)
- [ ] T013 Test the database rules (Monday check, minutes check, all unique constraints including the conditional ones, append-only activity and audit log) in `apps/api/plane/tests/unit/models/test_time_tracking_models.py` (depends on T012)
- [ ] T014 Add test fixtures for the quickstart cast (Ada, Bill, Lea, Max, Gus, Pia; projects WEB and APP with tracking on), entry/rate factories with sentinel rate amounts, and `assert_no_money(payload)` that walks a body for the keys and sentinels in contracts/access-matrix.md, in `apps/api/plane/tests/time_tracking_fixtures.py`, loaded from `apps/api/plane/tests/conftest.py` (depends on T012)

### Shared rules

- [ ] T015 [P] Add instance keys `IS_TIME_TRACKING_ENABLED` (default `"1"`) and `CALENDAR_ALLOWED_INTERNAL_SERVERS` (default empty) to `apps/api/plane/utils/instance_config_variables/core.py`; expose only `is_time_tracking_enabled` in `apps/api/plane/license/api/views/instance.py` and in `IInstanceConfig` in `packages/types/src/instance/base.ts`
- [ ] T016 [P] Create `TimeTrackingError(code, status)` with every code and status in contracts/app-api.md and the single shared 404 body from contracts/access-matrix.md in `apps/api/plane/utils/time_tracking/errors.py` (and the package's `__init__.py`)
- [ ] T017 [P] Test the duration grammar (accepted and refused forms, decimal rounding), rounding for steps 1/5/6/15, and the person's day and week across timezones in `apps/api/plane/tests/unit/utils/test_time_tracking_duration.py`
- [ ] T018 Implement `parse_duration`, `round_minutes`, `today_for` and `week_start_for` in `apps/api/plane/utils/time_tracking/duration.py`, following "Duration grammar" in contracts/app-api.md and "Rounding" in data-model.md (depends on T016, T017)
- [ ] T019 [P] Test access rules in `apps/api/plane/tests/unit/utils/test_time_tracking_access.py`: guests with and without `guest_view_all_features`, archived and closed items included, inactive project or workspace members excluded, workspace admin not in the project, billing manager with inactive membership is not a finance viewer (depends on T014)
- [ ] T020 Implement `is_time_tracking_available(workspace)`, `get_active_member`, `openable_issues(user, workspace)`, `is_finance_viewer`, `is_workspace_admin`, `is_project_admin` and `visible_projects` in `apps/api/plane/utils/time_tracking/access.py` per research.md §3, always reading the primary database (depends on T016, T015, T019)
- [ ] T021 [P] Test link, identifier and ID resolution in `apps/api/plane/tests/unit/utils/test_time_tracking_references.py`: other site or workspace gives `foreign_link` without any lookup, unknown and non-openable references raise the identical 404, no network request is made (depends on T014)
- [ ] T022 [P] Implement `increment(workspace, name, bucket)` as an upsert that accepts only the names and buckets in contracts/events.md, in `apps/api/plane/utils/time_tracking/metrics.py` (depends on T012)
- [ ] T023 Implement `resolve_reference(user, workspace, text)` in `apps/api/plane/utils/time_tracking/references.py` and count `reference_resolved` (depends on T020, T021, T022)
- [ ] T024 [P] Test week creation, lock ordering by ID, refusal of approved weeks and version increments in `apps/api/plane/tests/unit/utils/test_time_tracking_timesheet_lock.py` (depends on T014)
- [ ] T025 Implement `get_or_create_timesheet`, `lock_timesheets` (`SELECT … FOR UPDATE` in ID order), `ensure_editable`, `bump_version` and `record_activity` in `apps/api/plane/utils/time_tracking/timesheets.py` per research.md §4 (depends on T018, T020, T024)

### Notifications, membership changes, log redaction

- [ ] T026 [P] Test in `apps/api/plane/tests/unit/bg_tasks/test_time_tracking_notifications.py` that every kind in contracts/events.md creates an in-app row and an email without money, descriptions or calendar addresses, and in `apps/api/plane/tests/contract/app/test_time_tracking_notification_list_app.py` that the list returns the new kinds and matches the unread count (depends on T014)
- [ ] T027 Implement `notify(...)` for all kinds in contracts/events.md in `apps/api/plane/utils/time_tracking/notify.py`, `send_time_tracking_email(notification_ids)` in `apps/api/plane/bgtasks/time_tracking_task.py`, the template `apps/api/templates/emails/notifications/time_tracking.html`, and register the task module in `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` (depends on T016, T012, T026)
- [ ] T028 Include the new entity kinds in the "all" view of `NotificationViewSet.list` in `apps/api/plane/app/views/notification/base.py` without changing the issue-only filters (depends on T026)
- [ ] T029 [P] Test in `apps/api/plane/tests/contract/app/test_time_tracking_member_departure_app.py` that leaving, removal and account deactivation, by every route in T031, end billing-manager status, delete the calendar feed and unconverted suggestions, keep paid-by-the-hour status, and that rejoining restores nothing (depends on T014)
- [ ] T030 Implement `handle_departed_members(workspace_id=None)` in `apps/api/plane/utils/time_tracking/members.py` and call it from a new Celery task `reroute_ineligible_timesheets(workspace_id=None)` in `apps/api/plane/bgtasks/time_tracking_task.py`, scheduled every 10 minutes in `apps/api/plane/celery.py`; T082 later adds re-routing to the same task (depends on T027)
- [ ] T031 Enqueue `reroute_ineligible_timesheets` on commit wherever a membership, role or project lead changes: `apps/api/plane/app/views/workspace/member.py`, `apps/api/plane/app/views/project/member.py`, `apps/api/plane/app/views/user/base.py`, `apps/api/plane/app/views/project/base.py`, `apps/api/plane/api/views/member.py`, `apps/api/plane/api/views/project.py` (depends on T030, T029)
- [ ] T032 [P] Make `APITokenLogMiddleware` in `apps/api/plane/middleware/logger.py` omit request and response bodies when a view sets a flag on the request, with a test in `apps/api/plane/tests/unit/middleware/test_time_tracking_logger.py`

### API and web skeleton

- [ ] T033 Create `TimeTrackingBaseView` in `apps/api/plane/app/views/time_tracking/base.py`: a `BaseAPIView` subclass that applies the check order in contracts/access-matrix.md, resolves workspace and caller through `access.py`, turns `TimeTrackingError` and missing objects into the contract's bodies, and keeps `use_read_replica` off (depends on T020)
- [ ] T034 Add `GET W/time-tracking/me/` in `apps/api/plane/app/views/time_tracking/setting.py` (`pending_approvals` is 0 until T083), create `apps/api/plane/app/urls/time_tracking.py`, register it in `apps/api/plane/app/urls/__init__.py`, and test roles, non-members and the instance flag in `apps/api/plane/tests/contract/app/test_time_tracking_me_app.py` (depends on T033, T014)
- [ ] T035 [P] Define the TypeScript types for every request and response in contracts/app-api.md, with money fields optional, in `packages/types/src/time-tracking/` and export them from `packages/types/src/index.ts`
- [ ] T036 [P] Add statuses, sources, error codes, report groupings and presets, and rounding steps in `packages/constants/src/time-tracking.ts`, exported from `packages/constants/src/index.ts`
- [ ] T037 [P] Write tests in `packages/utils/src/time-tracking.test.ts` and then implement duration parsing and formatting, week arithmetic and row/day totals in `packages/utils/src/time-tracking.ts`, exported from `packages/utils/src/index.ts` (depends on T002)
- [ ] T038 Create `apps/web/services/time-tracking/time-tracking.service.ts` (errors keep their `code`), `apps/web/store/time-tracking/index.ts` holding the `me` data, and `apps/web/hooks/store/use-time-tracking.ts`; register the store in `apps/web/store/root.store.ts` and reset it on sign-out (depends on T034, T035, T036)
- [ ] T039 Add the time tracking switch: an entry in `apps/web/components/project/settings/features-list.tsx`, page and header in `<ws>/(settings)/settings/projects/[projectId]/features/time-tracking/`, its settings navigation item in `packages/constants/src/settings/project.ts`, and the route in `apps/web/app/routes/core.ts`; hide all of it when `is_time_tracking_enabled` is false for the instance (depends on T015, T003)
- [ ] T040 Render the new notification kinds, with links built from IDs, in `apps/web/components/workspace-notifications/sidebar/notification-card/` and `apps/web/components/workspace-notifications/notification-card/`, extending `packages/types/src/workspace-notifications.ts` (depends on T028, T003)

**Checkpoint**: Foundation ready. User stories can begin.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: People log time by timer or by hand on a work item they can open, and see all its time in a Time tab. The public API follows the same rules, and logged time cannot disappear silently.

**Independent Test**: Turn time tracking on for one project, log time by timer and by hand as different roles, and check entries, totals and permissions in the Time tab (quickstart scenarios 1 and 2). Values for finance viewers (acceptance scenario 7) arrive with US4; until then no response contains money.

### Tests for User Story 1 ⚠️

- [ ] T041 [P] [US1] Unit tests for create, update, move and delete in `apps/api/plane/tests/unit/utils/test_time_tracking_entries.py`: rounding and project billable default, source set by the system, version increments, `changed_after_submission`, activity rows, approved source or target week refused, admin acting for another person who must also be able to open the item, owner without project access may only correct or delete
- [ ] T042 [P] [US1] Contract tests for the Entries section of contracts/app-api.md in `apps/api/plane/tests/contract/app/test_time_tracking_entries_app.py`: every role in the access matrix, identical 404 for hidden and missing items, `time_tracking_disabled` only after access passes, closed and archived items accepted, records of another workspace refused, `assert_no_money` for non-finance roles
- [ ] T043 [P] [US1] Contract tests for the Timer section in `apps/api/plane/tests/contract/app/test_time_tracking_timer_app.py`: one timer across workspaces, starting another saves the first, concurrent stop gives one entry, capping at both ends, start date kept over midnight and timezone change, blocked timer kept and resolved by saving elsewhere or discarding, details null after losing access
- [ ] T044 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_deletion_guard_app.py` for the seven delete routes in research.md §6, with approved time on the item and on a sub-work-item, in another project too; for unapproved time removed with its week updated; and for the two time-impact endpoints
- [ ] T045 [P] [US1] Contract tests for contracts/public-api.openapi.yaml in `apps/api/plane/tests/contract/api/test_time_tracking_entries_api.py`: same rules as the app, source `api`, creation by reference, paging, and no bodies stored in `api_activity_logs`

### Implementation for User Story 1

- [ ] T046 [US1] Implement `create_entry`, `update_entry` (including moves) and `delete_entry` in `apps/api/plane/utils/time_tracking/entries.py`: one transaction that locks the issue then the weeks, re-checks access and project switch, writes `TimesheetActivity`, and on commit sends work-item activity, owner notification and the `entry_created` count. Enforce `TimeEntry.issue`, `TimeEntry.minutes`, `TimeEntry.is_billable`, `TimeEntry.source` and `TimeEntry.changed_after_submission` as defined in data-model.md (depends on T025, T027, T022, T041)
- [ ] T047 [P] [US1] Handle `time_entry.activity.created|updated|deleted` as specified in contracts/events.md in `apps/api/plane/bgtasks/issue_activities_task.py`, with tests in `apps/api/plane/tests/unit/bg_tasks/test_time_tracking_issue_activity.py`, including that subscribers are not alerted
- [ ] T048 [US1] Implement start, stop, discard and blocked handling in `apps/api/plane/utils/time_tracking/timer.py` per research.md §7 and the timer state diagram in data-model.md (depends on T046, T043)
- [ ] T049 [US1] Create hours-only entry and timer serializers, which omit work-item details the caller may not see, in `apps/api/plane/app/serializers/time_tracking/entry.py` (depends on T004)
- [ ] T050 [US1] Implement the Entries endpoints, with estimate and remaining only when `project.estimate.type == "time"`, in `apps/api/plane/app/views/time_tracking/entry.py`, and add routes to `apps/api/plane/app/urls/time_tracking.py` (depends on T046, T049, T033, T042)
- [ ] T051 [US1] Implement the Timer endpoints in `apps/api/plane/app/views/time_tracking/timer.py` and add routes to `apps/api/plane/app/urls/time_tracking.py` (depends on T048, T050)
- [ ] T052 [US1] Implement `guard_time_before_delete` and `time_impact`, covering all descendants, in `apps/api/plane/utils/time_tracking/deletion.py` per research.md §6 (depends on T025)
- [ ] T053 [US1] Call the guard inside the same transaction, before the delete, in all seven routes: `apps/api/plane/app/views/issue/base.py` (single and bulk), `apps/api/plane/app/views/intake/base.py`, `apps/api/plane/app/views/project/base.py`, `apps/api/plane/api/views/issue.py`, `apps/api/plane/api/views/intake.py`, `apps/api/plane/api/views/project.py` (depends on T052, T044)
- [ ] T054 [US1] Implement both time-impact endpoints in `apps/api/plane/app/views/time_tracking/deletion.py` and add routes to `apps/api/plane/app/urls/time_tracking.py` (depends on T052, T051)
- [ ] T055 [US1] Implement the public API in `apps/api/plane/api/serializers/time_entry.py`, `apps/api/plane/api/views/time_entry.py` (sets the T032 flag, documented with drf-spectacular) and `apps/api/plane/api/urls/time_entry.py`, registered in each package's `__init__.py` (depends on T046, T023, T032, T045)
- [ ] T056 [US1] Add entry and timer calls and state (SWR focus revalidation plus 30-second refresh for the timer) in `apps/web/services/time-tracking/time-entry.service.ts` and `apps/web/store/time-tracking/entry.store.ts` and `timer.store.ts`, registered in `apps/web/store/time-tracking/index.ts` (depends on T038, T051)
- [ ] T057 [US1] Build the Time tab (summary, paginated list, log/edit form, delete, person picker for project admins, empty state using the `worklog` illustration) in `apps/web/components/time-tracking/time-tab/`, and add it to `apps/web/components/issues/issue-detail/issue-activity/root.tsx` for both full and peek views (depends on T056, T037)
- [ ] T058 [US1] Build the start button, header timer with identifier and elapsed time, stop form with editable duration, description and billable setting, and the blocked-timer dialog (save elsewhere or discard) in `apps/web/components/time-tracking/timer/`, and mount the timer in `apps/web/components/navigation/top-navigation-root.tsx` (depends on T056, T037)
- [ ] T059 [P] [US1] Show `time_entry` activity (who acted, old and new hours) with a new `apps/web/components/issues/issue-detail/issue-activity/activity/actions/time-entry.tsx`, wired in that folder's `index.ts` and `../activity-list.tsx` (depends on T047)
- [ ] T060 [US1] Show the impact warning before deletion and the `approved_time_exists` refusal with its link in `apps/web/components/issues/delete-issue-modal.tsx`, `apps/web/components/inbox/modals/delete-issue-modal.tsx`, `apps/web/components/core/modals/bulk-delete-issues-modal.tsx` and `apps/web/components/project/delete-project-modal.tsx` (depends on T054, T056)
- [ ] T061 [US1] Translate the keys added in this story into every `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill and pass `sync:check` (depends on T057, T058, T059, T060)

**Checkpoint**: Time can be logged, viewed and corrected on work items, in the app and through the public API.

---

## Phase 4: User Story 2 - Fill in a weekly timesheet (Priority: P1)

**Goal**: One weekly grid across all projects, with rows added by search or pasted reference, cell editing and CSV import.

**Independent Test**: Open the current week, add rows by link, identifier and ID, fill in cells across two projects, reload, and check rows and totals (quickstart scenarios 2 and 3).

### Tests for User Story 2 ⚠️

- [ ] T062 [P] [US2] Contract tests for the Timesheets section of contracts/app-api.md in `apps/api/plane/tests/contract/app/test_time_tracking_timesheets_app.py`: week created once under concurrent opening, Monday–Sunday in the person's timezone, only owner and workspace admins may view, empty rows persist, row with hours cannot be removed, identical 404 for hidden and missing references, null details after losing access, Add row suggestions limited to FR-020
- [ ] T063 [P] [US2] Unit tests for cells in `apps/api/plane/tests/unit/utils/test_time_tracking_cells.py`: difference stored as one timesheet entry, `below_other_entries`, clearing with `"0"`, rounding of the adjusting entry only, concurrent edits of one cell
- [ ] T064 [P] [US2] Unit and endpoint tests for the import format in contracts/files.md in `apps/api/plane/tests/contract/app/test_time_tracking_csv_import_app.py`: independent lines, size and line limits, date outside the week, repeated identical lines in one file kept, re-import creates nothing, approved week refuses the file, import for someone else refused

### Implementation for User Story 2

- [ ] T065 [US2] Implement `set_cell_total` in `apps/api/plane/utils/time_tracking/entries.py` (depends on T046, T063)
- [ ] T066 [US2] Implement week detail (timesheet row read before its entries, union of rows and entries, `other_minutes`, totals), add/remove row, and the FR-020 suggestions in `apps/api/plane/utils/time_tracking/timesheets.py`. Enforce `TimesheetRow.timesheet` and `TimesheetRow.issue` uniqueness as defined in data-model.md (depends on T025, T023)
- [ ] T067 [US2] Implement the import, one transaction per line, in `apps/api/plane/utils/time_tracking/csv_import.py`; build `TimeEntry.import_key` (constraint defined in data-model.md) as described in research.md §16 (depends on T046, T023, T064)
- [ ] T068 [US2] Create `apps/api/plane/app/serializers/time_tracking/timesheet.py` (no money, for any viewer) and all endpoints of the Timesheets section in `apps/api/plane/app/views/time_tracking/timesheet.py`, with routes in `apps/api/plane/app/urls/time_tracking.py`; `route` is null until T080 (depends on T065, T066, T067, T062)
- [ ] T069 [US2] Add timesheet calls and state, with rollback of refused cell edits, in `apps/web/services/time-tracking/timesheet.service.ts` and `apps/web/store/time-tracking/timesheet.store.ts` (depends on T038, T068)
- [ ] T070 [US2] Add a Time tracking navigation item, shown only when `me` loads, to `packages/constants/src/workspace.ts`, `apps/web/components/workspace/sidebar/helper.tsx` and `apps/web/components/navigation/use-navigation-items.ts` where needed, and create the section layout with sub-navigation in `<ws>/(projects)/time-tracking/layout.tsx` with routes in `apps/web/app/routes/core.ts` (depends on T038)
- [ ] T071 [US2] Build the grid (keyboard cell editing, day and week totals, week switcher, cell entries popover that links to the entry to edit) in `apps/web/components/time-tracking/timesheet/` and the page `<ws>/(projects)/time-tracking/timesheet/page.tsx` (depends on T069, T070, T037)
- [ ] T072 [US2] Build Add row with search suggestions and pasted link, identifier or ID in `apps/web/components/time-tracking/timesheet/add-row.tsx` (depends on T071)
- [ ] T073 [P] [US2] Build the CSV import dialog with a result per line in `apps/web/components/time-tracking/timesheet/import-modal.tsx` (depends on T071)
- [ ] T074 [US2] Translate this story's keys into every `packages/i18n/src/locales/*/time-tracking.json` and pass `sync:check` (depends on T072, T073)

**Checkpoint**: A full week can be filled in from one screen.

---

## Phase 5: User Story 3 - Submit and approve weeks (Priority: P1)

**Goal**: Weeks are submitted, routed to an eligible approver who is never the owner, approved exactly as displayed, and locked.

**Independent Test**: Submit weeks as several people, correct one after submission, approve and reject individually and in bulk, and verify locking, routing and notifications (quickstart scenarios 4 and 5).

### Tests for User Story 3 ⚠️

- [ ] T075 [P] [US3] Unit tests for main project (including the tie rule and zero-hour weeks) and routing in `apps/api/plane/tests/unit/utils/test_time_tracking_routing.py`: lead not in the project, lead is the owner, inactive default approver, only admin is the owner, single active member, bots not counted
- [ ] T076 [P] [US3] Contract tests for the Submission and approval section of contracts/app-api.md in `apps/api/plane/tests/contract/app/test_time_tracking_approvals_app.py`: transitions, stale version returns current detail, bulk result per week with a limit of 100, reason required, reopen by admins only and refused with a sent export line, previous approver refused at once, "Other projects" redaction including activity, comments, no money, notifications sent
- [ ] T077 [P] [US3] Race tests with real transactions and threads in `apps/api/plane/tests/contract/app/test_time_tracking_approval_race_app.py`: edit against approve, move between weeks against approve, delete of a work item against approve (SC-008)
- [ ] T078 [P] [US3] Tests for the sweep in `apps/api/plane/tests/unit/bg_tasks/test_time_tracking_reroute.py`: approver leaves, stops being lead, is demoted or replaced as default; previous and new approver notified once; approved and draft weeks untouched

### Implementation for User Story 3

- [ ] T079 [US3] Implement `main_project`, `is_eligible`, `resolve_route` and `can_act_on` (re-evaluated on every read and action) in `apps/api/plane/utils/time_tracking/routing.py` per research.md §5 and "Routing" in data-model.md (depends on T025, T075)
- [ ] T080 [US3] Implement submit, approve with version, bulk approve, reject, reopen, comment, activity reading with names resolved per viewer, and the expected `route` in week detail, in `apps/api/plane/utils/time_tracking/timesheets.py`; count `approval_hours`. Enforce `Timesheet.status`, `Timesheet.version`, `Timesheet.approver_basis`, `Timesheet.is_self_approved` and `TimesheetComment.comment` as defined in data-model.md (depends on T079, T066, T027)
- [ ] T081 [US3] Re-route submitted weeks when a write in `apps/api/plane/utils/time_tracking/entries.py` or the guard in `apps/api/plane/utils/time_tracking/deletion.py` changes the main project, recording `rerouted` and notifying both approvers (depends on T080, T052)
- [ ] T082 [US3] Add re-routing of submitted weeks with an ineligible approver to `reroute_ineligible_timesheets` in `apps/api/plane/bgtasks/time_tracking_task.py` (depends on T080, T031, T078)
- [ ] T083 [US3] Implement the endpoints in `apps/api/plane/app/views/time_tracking/approval.py` and serializers in `apps/api/plane/app/serializers/time_tracking/approval.py`, with routes in `apps/api/plane/app/urls/time_tracking.py`; allow the current approver in week detail and return the real `pending_approvals` from `apps/api/plane/app/views/time_tracking/setting.py` (depends on T081, T068, T076, T077)
- [ ] T084 [US3] Add approval calls and state, replacing the shown week on `timesheet_changed`, in `apps/web/services/time-tracking/approval.service.ts` and `apps/web/store/time-tracking/approval.store.ts` (depends on T069, T083)
- [ ] T085 [US3] Add the status bar ("Goes to: …", submit, rejection reason, locked state), the activity list and comments in `apps/web/components/time-tracking/timesheet/`, and the single-week page `<ws>/(projects)/time-tracking/timesheets/[id]/page.tsx` with its route in `apps/web/app/routes/core.ts` (depends on T084, T071)
- [ ] T086 [US3] Build Approvals (hours and billable totals, entries by project, "Other projects", changed-after-submission marks, approve, approve selected with a result per week, reject dialog, admin reopen) in `apps/web/components/time-tracking/approvals/` and `<ws>/(projects)/time-tracking/approvals/page.tsx`, with its route and a pending count in the sub-navigation (depends on T085)
- [ ] T087 [US3] Translate this story's keys into every `packages/i18n/src/locales/*/time-tracking.json` and pass `sync:check` (depends on T086)

**Checkpoint**: Approved weeks are locked and contain nothing the approver did not see.

---

## Phase 6: User Story 4 - Maintain the rate card in private (Priority: P2)

**Goal**: Finance viewers keep dated bill and cost rates. Nobody else can see or infer them.

**Independent Test**: Set rates, then check every time-tracking screen and interface as a member, guest, lead and project admin for any rate-derived figure (quickstart scenario 6).

### Tests for User Story 4 ⚠️

- [ ] T088 [P] [US4] Unit tests for rate lookup and amounts in `apps/api/plane/tests/unit/utils/test_time_tracking_rates.py`: effective dates, project precedence, null rate and no row both "missing", half-up rounding in `Decimal`, and agreement between the Python and SQL lookups
- [ ] T089 [P] [US4] Contract tests for the Rates section of contracts/app-api.md in `apps/api/plane/tests/contract/app/test_time_tracking_rates_app.py`: non-finance roles get 404, billing manager cannot change own rates or paid-by-the-hour, only admins grant billing manager, effect on the next request, every change audited
- [ ] T090 [P] [US4] Privacy tests in `apps/api/plane/tests/contract/app/test_time_tracking_rate_privacy_app.py`: entry, timer, timesheet, approval, notification and public API bodies carry money for finance viewers only where the contract says so, and pass `assert_no_money` for every other role

### Implementation for User Story 4

- [ ] T091 [US4] Implement `rate_for`, `amount_for`, the date-range SQL (CTE with `LEAD()`) shared by reports and exports, rate and profile changes, and audit writing in `apps/api/plane/utils/time_tracking/rates.py`. Enforce `MemberRate.project`, `MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency`, `MemberRate.effective_date`, `MemberTimeProfile.is_billing_manager` and `TimeAuditLog.kind` as defined in data-model.md (depends on T020, T088)
- [ ] T092 [US4] Implement people, rates and audit-log endpoints in `apps/api/plane/app/views/time_tracking/rate.py` and `apps/api/plane/app/serializers/time_tracking/rate.py`, with routes in `apps/api/plane/app/urls/time_tracking.py` (depends on T091, T033, T089)
- [ ] T093 [US4] Add separate finance entry serializers with `value`, `currency` and `has_missing_rate` in `apps/api/plane/app/serializers/time_tracking/entry.py` and `apps/api/plane/api/serializers/time_entry.py`, chosen from the caller's current status in `apps/api/plane/app/views/time_tracking/entry.py` and `apps/api/plane/api/views/time_entry.py` (depends on T091, T050, T055, T090)
- [ ] T094 [US4] Build the rate card (people table, dated rates with project overrides, paid by the hour, billing-manager grant for admins, audit log) in `apps/web/components/time-tracking/rates/`, `apps/web/services/time-tracking/rate.service.ts`, `apps/web/store/time-tracking/rate.store.ts` and `<ws>/(projects)/time-tracking/rates/page.tsx`, with its route and a sub-navigation item for finance viewers (depends on T092, T038)
- [ ] T095 [P] [US4] Show value and "missing rate" in `apps/web/components/time-tracking/time-tab/` when the response contains them (depends on T093, T057)
- [ ] T096 [US4] Translate this story's keys into every `packages/i18n/src/locales/*/time-tracking.json` and pass `sync:check` (depends on T094, T095)

**Checkpoint**: Rates apply by date, and privacy tests find no leak.

---

## Phase 7: User Story 5 - See where time went in reports (Priority: P2)

**Goal**: Built-in and saved reports that are fast, agree between viewers, and never cross access boundaries.

**Independent Test**: With a large data set, open the same saved report as people with different project memberships and finance access, and compare columns, rows, freshness and speed (quickstart scenario 7 and Performance).

### Tests for User Story 5 ⚠️

- [ ] T097 [P] [US5] Unit tests in `apps/api/plane/tests/unit/utils/test_time_tracking_reports.py`: definition validation and normalisation, presets in the workspace timezone, label groups counted once in the total, "No client", several currencies, incomplete margin, one computation under concurrent opens, guest shards, new period for a newly restricted guest
- [ ] T098 [P] [US5] Contract tests for the Reports section of contracts/app-api.md in `apps/api/plane/tests/contract/app/test_time_tracking_reports_app.py`: finance viewer opens first and lead second, same `as_of` for all, removed project absent at once, profitability 404 for others, money sort or filter answered like an unknown column, hidden names and `hidden_filter_count`, PATCH keeps hidden filters, only creator or admin changes, copy, `assert_no_money`

### Implementation for User Story 5

- [ ] T099 [US5] Implement definition validation, built-in reports, normalisation and hashing in `apps/api/plane/utils/time_tracking/reports.py`, following `TimeReport.definition` and `TimeReport.name` in data-model.md (depends on T018, T020)
- [ ] T100 [US5] Implement the single-statement snapshot, per-project hours and money shards, guest shards, cache lock and per-viewer assembly in `apps/api/plane/utils/time_tracking/reports.py` per research.md §10; never fetch money shards for non-finance viewers (depends on T099, T091, T097)
- [ ] T101 [P] [US5] Create the `DEBUG`-only command `apps/api/plane/db/management/commands/seed_time_entries.py` with the options and data shape in the Performance section of quickstart.md (depends on T012)
- [ ] T102 [US5] Implement the endpoints, counting `report_open_ms`, in `apps/api/plane/app/views/time_tracking/report.py` and `apps/api/plane/app/serializers/time_tracking/report.py`, with routes in `apps/api/plane/app/urls/time_tracking.py` (depends on T100, T033, T098)
- [ ] T103 [US5] Run the quickstart.md Performance scenario before building screens and record the figures in `specs/001-time-tracking/research.md` §10; if the target is missed, add a warming task for recently opened reports to `apps/api/plane/bgtasks/time_tracking_task.py` and `apps/api/plane/celery.py` (depends on T101, T102)
- [ ] T104 [US5] Add report calls and state in `apps/web/services/time-tracking/report.service.ts` and `apps/web/store/time-tracking/report.store.ts` (depends on T102, T038)
- [ ] T105 [US5] Build the report list and the report page (table and chart, "as of" time, notes for limited access, overlapping labels and incomplete money, builder with preview, save, save a copy, copy link) in `apps/web/components/time-tracking/reports/` and `<ws>/(projects)/time-tracking/reports/page.tsx` and `reports/[id]/page.tsx`, with routes and sub-navigation (depends on T104, T103)
- [ ] T106 [US5] Translate this story's keys into every `packages/i18n/src/locales/*/time-tracking.json` and pass `sync:check` (depends on T105)

**Checkpoint**: A shared report link is safe for anyone in the workspace and meets SC-005.

---

## Phase 8: User Story 6 - Export billing and contractor payouts (Priority: P2)

**Goal**: Finance viewers produce billing and payout files from approved time and mark them as sent, once.

**Independent Test**: Approve some weeks and leave others unapproved, run both exports for a month, and compare the files to the entries and rates (quickstart scenario 8).

### Tests for User Story 6 ⚠️

- [ ] T107 [P] [US6] Unit tests against contracts/files.md in `apps/api/plane/tests/unit/utils/test_time_tracking_exports.py`: selection for both kinds, one file per currency, missing-rate file, already-sent count, Xero columns, payout subtotals, line rounding, formula characters, self-approved label
- [ ] T108 [P] [US6] Contract tests for the Exports section of contracts/app-api.md in `apps/api/plane/tests/contract/app/test_time_tracking_exports_app.py`: 404 for non-finance viewers on every endpoint including downloads, download headers, `export_outdated` after an edit or reopening, `already_sent`, notification contains only the page link
- [ ] T109 [P] [US6] Race tests in `apps/api/plane/tests/contract/app/test_time_tracking_export_race_app.py`: two overlapping exports marked as sent, and reopen against mark as sent (SC-009)

### Implementation for User Story 6

- [ ] T110 [US6] Implement selection, line building, CSV, Xero and payout writers in `apps/api/plane/utils/time_tracking/exports.py`, reusing `apps/api/plane/utils/csv_utils.py`. Enforce `TimeExport.kind`, `TimeExport.client_name`, `TimeExport.project`, `TimeExport.format`, `TimeExportFile.currency` and `TimeExportLine.is_missing_rate` as defined in data-model.md (depends on T091, T107)
- [ ] T111 [US6] Implement `mark_sent` in `apps/api/plane/utils/time_tracking/exports.py`, locking the export and then its weeks and comparing versions per research.md §11. Enforce `TimeExport.status` and `TimeExportLine.is_sent` as defined in data-model.md (depends on T110, T109)
- [ ] T112 [US6] Add `run_time_export(export_id)`, with a failure code and ready/failed notifications, to `apps/api/plane/bgtasks/time_tracking_task.py` (depends on T110, T027)
- [ ] T113 [US6] Implement the endpoints, with file streaming, in `apps/api/plane/app/views/time_tracking/export.py` and `apps/api/plane/app/serializers/time_tracking/export.py`, with routes in `apps/api/plane/app/urls/time_tracking.py` (depends on T111, T112, T033, T108)
- [ ] T114 [US6] Build the export list, run form and export page (progress, counts, files, confirmation to mark as sent) in `apps/web/components/time-tracking/exports/`, `apps/web/services/time-tracking/export.service.ts`, `apps/web/store/time-tracking/export.store.ts`, `<ws>/(projects)/time-tracking/exports/page.tsx` and `exports/[id]/page.tsx`, with routes and a sub-navigation item for finance viewers (depends on T113, T038)
- [ ] T115 [US6] Translate this story's keys into every `packages/i18n/src/locales/*/time-tracking.json` and pass `sync:check` (depends on T114)

**Checkpoint**: Month-end billing and payout files can be produced and closed.

---

## Phase 9: User Story 7 - Turn meetings into time entries (Priority: P3)

**Goal**: A connected calendar offers meetings as suggestions, without exposing the address, the events or the internal network.

**Independent Test**: Connect a test calendar, check suggestions and conversion, then connect broken, redirecting and disallowed addresses and verify the message shown (quickstart scenario 9).

### Tests for User Story 7 ⚠️

- [ ] T116 [P] [US7] Unit tests in `apps/api/plane/tests/unit/utils/test_time_tracking_calendar_fetch.py`: direct, redirected, IPv6-embedded, metadata and DNS-changing addresses open no socket; operator list cannot permit never-allowed addresses; whole-chain redirect, time and size limits; excerpt scrubbed of the address and its encoded forms, and absent after any internal hop; no address in logs (SC-010)
- [ ] T117 [P] [US7] Unit tests in `apps/api/plane/tests/unit/utils/test_time_tracking_calendar_sync.py`: recurrence, overrides and timezones, all-day/free/zero-length events ignored, expansion limits, changed and removed events, converted ones untouched, stale `generation` discarded, pause and notification at the 10th failure
- [ ] T118 [P] [US7] Contract tests for the Calendar section of contracts/app-api.md in `apps/api/plane/tests/contract/app/test_time_tracking_calendar_app.py`: owner only (admins get 404), address never returned, nothing saved when encryption fails, `sync_too_soon`, no hint about non-openable matches, conversion repeatable and title excluded by default, disconnect removes what FR-073 lists
- [ ] T119 [P] [US7] Tests for the server-list validator, including rejection on Cloud, in `apps/api/plane/tests/unit/utils/test_time_tracking_calendar_servers.py`

### Implementation for User Story 7

- [ ] T120 [US7] Add the never-allow set from research.md §12 to `apps/api/plane/utils/ip_address.py`, and whole-chain deadline and byte budget plus per-hop information to `apps/api/plane/utils/url_security.py`, leaving existing callers unchanged (depends on T116)
- [ ] T121 [US7] Implement the calendar policy, limits, `webcal://` handling, cause codes and excerpt scrubbing in `apps/api/plane/utils/time_tracking/calendar_fetch.py`; ignore the operator list when `settings.IS_SELF_MANAGED` is false (depends on T120, T015)
- [ ] T122 [US7] Implement parsing, suggestion upsert and removal, work-item matching through `openable_issues`, and conversion through `create_entry` in `apps/api/plane/utils/time_tracking/calendar_sync.py`. Enforce `CalendarFeed.generation`, `CalendarFeed.status`, `CalendarFeed.failure_count`, `CalendarFeed.response_excerpt`, `CalendarSuggestion.occurrence_key` and `CalendarSuggestion.matched_issue` as defined in data-model.md (depends on T121, T046, T001, T117)
- [ ] T123 [US7] Create `schedule_calendar_syncs` and `sync_calendar_feed(feed_id)` with the time limits in research.md §12 and the `calendar_sync` and `calendar_recovered` counts in `apps/api/plane/bgtasks/calendar_sync_task.py`; register them in `apps/api/plane/settings/common.py` and `apps/api/plane/celery.py` (depends on T122)
- [ ] T124 [US7] Implement the endpoints in `apps/api/plane/app/views/time_tracking/calendar.py` and `apps/api/plane/app/serializers/time_tracking/calendar.py`, with routes in `apps/api/plane/app/urls/time_tracking.py`; encrypt before saving `CalendarFeed.encrypted_url` (defined in data-model.md) and treat an empty result as `encryption_unavailable`; update `last_opened_at` when the own week is opened in `apps/api/plane/app/views/time_tracking/timesheet.py` (depends on T123, T068, T118)
- [ ] T125 [US7] Validate `CALENDAR_ALLOWED_INTERNAL_SERVERS` in `apps/api/plane/license/api/views/configuration.py`, and hide and refuse it on Cloud (depends on T120, T119)
- [ ] T126 [US7] Create the admin page with the server list and a warning about wide ranges in `apps/admin/app/(all)/(dashboard)/time-tracking/page.tsx`, with its route in `apps/admin/app/routes.ts`, menu item in `apps/admin/hooks/use-sidebar-menu/core.ts` and configuration keys in `packages/types/src/instance/base.ts` (depends on T125)
- [ ] T127 [US7] Build the calendar panel (connect, replace, disconnect, sync now, resume, status, cause, response excerpt as plain text) and suggestions by day with conversion and opt-in title in `apps/web/components/time-tracking/calendar/`, `apps/web/services/time-tracking/calendar.service.ts` and `apps/web/store/time-tracking/calendar.store.ts`, shown on the timesheet page when `is_calendar_enabled` (depends on T124, T071)
- [ ] T128 [US7] Translate this story's keys into every `packages/i18n/src/locales/*/time-tracking.json` and pass `sync:check` (depends on T127)

**Checkpoint**: Meetings become entries in one click, and disallowed addresses are never contacted.

---

## Phase 10: User Story 8 - Set up time tracking (Priority: P3)

**Goal**: Operators, workspace admins and project admins control availability and defaults. Earlier stories used the defaults until now.

**Independent Test**: Change each setting as each role and observe its effect (quickstart scenario 10).

### Tests for User Story 8 ⚠️

- [ ] T129 [P] [US8] Contract tests for the Settings section of contracts/app-api.md in `apps/api/plane/tests/contract/app/test_time_tracking_settings_app.py`: roles, validation, effect on later entries and submissions only, internal servers read-only for workspace admins and absent on Cloud
- [ ] T130 [P] [US8] Test in `apps/api/plane/tests/contract/app/test_time_tracking_availability_app.py` that with the instance flag off every route in `apps/api/plane/app/urls/time_tracking.py` and `apps/api/plane/api/urls/time_entry.py` answers 404, every task does nothing, and data returns unchanged when it is on again

### Implementation for User Story 8

- [ ] T131 [US8] Implement workspace settings in `apps/api/plane/app/views/time_tracking/setting.py` and `apps/api/plane/app/serializers/time_tracking/setting.py` with routes in `apps/api/plane/app/urls/time_tracking.py`, and enqueue re-routing when the default approver changes. Enforce `WorkspaceTimeSetting.default_approver`, `WorkspaceTimeSetting.rounding_minutes` and `WorkspaceTimeSetting.is_calendar_enabled` as defined in data-model.md (depends on T034, T031, T129)
- [ ] T132 [US8] Implement project time settings in the same view, serializer and URL files. Enforce `ProjectTimeSetting.client_name` and `ProjectTimeSetting.is_billable_default` as defined in data-model.md (depends on T131)
- [ ] T133 [US8] Build the workspace settings page in `<ws>/(settings)/settings/(workspace)/time-tracking/`, with its navigation item in `packages/constants/src/settings/workspace.ts`, route in `apps/web/app/routes/core.ts` and calls in `apps/web/services/time-tracking/setting.service.ts` (depends on T131, T038)
- [ ] T134 [US8] Add client name and billable default to `<ws>/(settings)/settings/projects/[projectId]/features/time-tracking/page.tsx` (depends on T132, T133, T039)
- [ ] T135 [US8] Add the instance on/off switch, stating that data is kept, to `apps/admin/app/(all)/(dashboard)/time-tracking/page.tsx`; create the page as in T126 if US7 has not (depends on T015)
- [ ] T136 [US8] Add the metric totals to the opt-in push in `apps/api/plane/license/bgtasks/telemetry_metrics.py`, with a test in `apps/api/plane/tests/unit/bg_tasks/test_time_tracking_telemetry.py` that no user content is sent (depends on T022)
- [ ] T137 [US8] Translate this story's keys into every `packages/i18n/src/locales/*/time-tracking.json` and pass `sync:check` (depends on T134)

**Checkpoint**: All user stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Proofs and reviews that need all stories in place

- [ ] T138 [P] Test every cell of contracts/access-matrix.md through the app and public API, with `assert_no_money` on each non-finance response, in `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py` and `apps/api/plane/tests/contract/api/test_time_tracking_access_matrix_api.py`; fail when a time-tracking route is missing from the matrix (SC-006)
- [ ] T139 [P] Add a test listing the known delete and deactivation sites, failing when a new one lacks the guard or the hook, in `apps/api/plane/tests/unit/utils/test_time_tracking_route_inventory.py`
- [ ] T140 Review terminology and plural forms of every `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill
- [ ] T141 Check keyboard use, focus, screen-reader labels, dark theme and narrow screens in `apps/web/components/time-tracking/`, and run the `react-doctor` skill on the web changes
- [ ] T142 Review the full diff with the `security-review` skill, concentrating on `apps/api/plane/utils/time_tracking/` and `apps/api/plane/utils/url_security.py`, and fix what it finds
- [ ] T143 Run every command under "Automated checks" in `specs/001-time-tracking/quickstart.md` and fix failures (depends on T138, T139, T140, T141, T142)
- [ ] T144 Walk through scenarios 1–10 and the final Performance run in `specs/001-time-tracking/quickstart.md`, including the search of API and worker logs for calendar addresses (depends on T143)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: After Setup. Blocks all user stories.
- **User stories (Phases 3–10)**: After Foundational, in the order below.
- **Polish (Phase 11)**: After all stories intended for the release.

### User Story Dependencies

```text
Foundational ──▶ US1 ──┬──▶ US2 ──┬──▶ US3 ──────────┐
                       │          └──▶ US7           ├──▶ US6
                       └──▶ US4 ──┬──────────────────┘
                                  └──▶ US5
Foundational ──▶ US8
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | – |
| US2 | US1 | Cells and import write through `entries.py` (T046) |
| US3 | US2 | Works on the week detail and page (T066, T071) |
| US4 | US1 for entry value only | The rate card itself (T091, T092, T094) needs only Foundational |
| US5 | T091 from US4 | Money columns; approved hours stay zero until US3 is released |
| US6 | US3 and T091 | Approved weeks and rates. Tests can set both up with fixtures |
| US7 | US1 and US2 | Conversion creates entries; the panel sits on the timesheet page |
| US8 | Foundational | Its settings are read by earlier stories, which use defaults until then. Testing their effect on entries, submissions and syncs needs US1, US3 and US7 |

**Release note**: Client names can only be entered once T132 and T134 are done. US5 and US6 can be built and tested without them, but do T131, T132, T133 and T134 before releasing billing exports by client.

### Within Each User Story

- Tests first, then shared rules, endpoints, web services and stores, screens, translations.
- Tasks that edit the same file are sequential, even across stories. Expect this for `apps/api/plane/app/urls/time_tracking.py`, `apps/api/plane/bgtasks/time_tracking_task.py`, `apps/api/plane/celery.py`, `apps/web/store/time-tracking/index.ts`, `apps/web/app/routes/core.ts` and the `time-tracking.json` locale files.

### Parallel Opportunities

- Setup: T002 and T003 alongside T001.
- Foundational: all eight model tasks (T004–T011); then the test tasks and T032, T035, T036 and T037.
- The test tasks at the start of each story.
- Stories: once US1 is complete, US2 and US4 can proceed together; US3 and US5 after them; US7 beside US3. US8 can be built at any time after Foundational.

---

## Parallel Examples

```bash
# Foundational: models
T004 entry.py   T005 timesheet.py   T006 settings.py   T007 rate.py
T008 report.py   T009 export.py   T010 calendar.py   T011 metric.py

# US1: tests, then activity beside the entry service
T041  T042  T043  T044  T045
T046  T047

# US2: tests; later the import dialog beside Add row
T062  T063  T064
T072  T073

# US3: tests
T075  T076  T077  T078

# US4: tests; later the rate card beside the value column
T088  T089  T090
T094  T095

# US5: tests, with the seed command
T097  T098  T101

# US6: tests
T107  T108  T109

# US7: tests
T116  T117  T118  T119

# US8: tests
T129  T130
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational.
2. Complete US1.
3. **Stop and validate** with quickstart scenarios 1 and 2.
4. Turn the project switch on for an internal project.

US1 alone replaces logging time in a second tool. The three P1 stories together (US1–US3) are the smallest set that supports the weekly review.

### Incremental Delivery

1. US1 → log time
2. US2 → fill in weeks
3. US3 → approve and lock weeks
4. US4 → rates and values
5. US5 → reports
6. Project and workspace settings from US8, then US6 → billing and payout files
7. US7 → calendar suggestions
8. Rest of US8, then Polish

Each step can be released on its own; the project switch and the instance flag control who sees it.

---

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here:

- **Tests are included**, although the spec does not ask for them by name (see **Tests** above).
- **Translations have their own namespace**, `time-tracking`, to keep new keys out of existing files.
- **All notification kinds, and what happens when someone leaves, are Foundational**, because several stories rely on them.
- **Both instance keys are created in Foundational**. Their admin controls come in US7 (server list) and US8 (on/off).
- **Timesheets and approvals show no money to anyone**, finance viewers included, because contracts/app-api.md lists none there.

## Notes

- Commit after each task or logical group.
- Stop at any checkpoint to validate the story on its own.
