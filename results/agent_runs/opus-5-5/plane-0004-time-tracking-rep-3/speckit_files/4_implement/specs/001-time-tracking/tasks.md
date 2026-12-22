---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` ("All features require unit tests") and plan.md gate G6 / research.md R-19 require
pytest unit and contract tests for `apps/api` and vitest tests in `packages/utils` and `packages/services`. Test tasks come first in each story phase and
should fail before the story is implemented.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Plane monorepo (see plan.md "Project Structure"):

- Backend: `apps/api/plane/...` (Django `db` app models, `plane/utils/time_tracking/` service layer, `plane/app` session views, `plane/api` public API v1, `plane/bgtasks` Celery tasks, `plane/tests/{unit,contract}`)
- Frontend: `apps/web/...` (routes, components, MobX stores, hooks), `apps/admin/...`, `packages/{types,constants,utils,services,i18n}/src/...`
- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (plan.md gate G11)
- "The service layer" means `apps/api/plane/utils/time_tracking/`. Every `TimeEntry` write goes through `entries.py` (research.md R-02)
- Field constraints are canonical in `data-model.md`; tasks cite `Entity.field` instead of restating them
- Decisions taken without stakeholder input are marked **Decision:** in the task text

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, test runners and empty package scaffolding

- [X] T001 Add `icalendar` and `recurring-ical-events` to the backend with `cd apps/api && uv add icalendar recurring-ical-events` (pinned `==` versions), committing `apps/api/pyproject.toml` and `apps/api/uv.lock` (research.md R-12, plan gate G8)
- [X] T002 [P] Add vitest to `packages/utils/package.json` (`"vitest": "catalog:"` in devDependencies and `"test": "vitest run"` script), mirroring the setup in `packages/services/package.json` (research.md R-19)
- [X] T003 [P] Register the `time-tracking` i18n namespace in `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/en/time-tracking.json` with top-level groups `time_tab`, `timer`, `timesheet`, `approvals`, `rates`, `reports`, `exports`, `calendar`, `settings`, `errors`; create the same file with identical keys in every other locale directory under `packages/i18n/src/locales/` so `pnpm --filter=@plane/i18n sync:check` passes
- [X] T004 [P] Create the backend package scaffolds with COPYRIGHT headers: `apps/api/plane/utils/time_tracking/__init__.py`, `apps/api/plane/app/views/time_tracking/__init__.py`, `apps/api/plane/tests/unit/utils/time_tracking/__init__.py`, and the email template directory `apps/api/templates/emails/time_tracking/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Instance flag, all models and the single migration, the entry write path, shared access rules, base view, URL wiring, shared client types/utils and the web root store

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Feature flag & errors

- [X] T005 Add the instance flag `IS_TIME_TRACKING_ENABLED` (env default `"1"`) to `apps/api/plane/utils/instance_config_variables/core.py` and expose it as `is_time_tracking_enabled` in the instance config payload in `apps/api/plane/license/api/views/instance.py` (research.md R-17, FR-054)
- [X] T006 [P] Implement `TimeTrackingError(code, status, **extra)` and one constant per error code from `contracts/errors-and-permissions.md` in `apps/api/plane/utils/time_tracking/errors.py`, plus `to_response(error)` that returns `{"error", "error_code", **extra}`. Build the `work_item_not_found` body from one constant so it is byte-identical (FR-013)
- [X] T007 [P] Implement `is_instance_time_tracking_enabled()` (reads the instance config) and the `require_time_tracking_enabled` view decorator that returns `404 feature_disabled` in `apps/api/plane/utils/time_tracking/flags.py` (research.md R-17)

### Models & migration (single `db` migration, plan.md G9)

- [X] T008 Add `is_billing_manager` to `WorkspaceMember` in `apps/api/plane/db/models/workspace.py` per data-model.md `WorkspaceMember.is_billing_manager`
- [X] T009 Create `WorkspaceTimeSetting` and `ProjectTimeSetting` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `WorkspaceTimeSetting.workspace`, `WorkspaceTimeSetting.default_approver`, `WorkspaceTimeSetting.rounding_minutes`, `WorkspaceTimeSetting.is_calendar_suggestions_enabled`, `WorkspaceTimeSetting.allowed_calendar_hosts`, `WorkspaceTimeSetting.allowed_calendar_networks`, `ProjectTimeSetting.project`, `ProjectTimeSetting.workspace`, `ProjectTimeSetting.client_name`, `ProjectTimeSetting.is_billable_by_default`
- [X] T010 Create `Timesheet`, `TimesheetRow`, `TimesheetActivity` and `TimesheetComment` (with the unique constraints, the Monday `CHECK` on `week_start` and the `(workspace, status, approver)` index) in `apps/api/plane/db/models/time_tracking.py` per data-model.md `Timesheet.workspace`, `Timesheet.person`, `Timesheet.week_start`, `Timesheet.status`, `Timesheet.version`, `Timesheet.approver`, `Timesheet.approver_kind`, `Timesheet.routing_project`, `Timesheet.submitted_at`, `Timesheet.submitted_version`, `Timesheet.approved_at`, `Timesheet.approved_by`, `Timesheet.rejected_at`, `Timesheet.rejected_by`, `Timesheet.reject_reason`, `Timesheet.owner_last_opened_at`, `TimesheetRow.timesheet`, `TimesheetRow.issue`, `TimesheetRow.sort_order`, `TimesheetActivity.timesheet`, `TimesheetActivity.actor`, `TimesheetActivity.verb`, `TimesheetActivity.data`, `TimesheetComment.timesheet`, `TimesheetComment.actor`, `TimesheetComment.comment`
- [X] T011 Create `TimeEntry` (unique timesheet-source cell constraint, duration `CheckConstraint`, all listed indexes including the partial approved index) and `RunningTimer` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `TimeEntry.workspace`, `TimeEntry.project`, `TimeEntry.issue`, `TimeEntry.person`, `TimeEntry.timesheet`, `TimeEntry.date`, `TimeEntry.duration_minutes`, `TimeEntry.description`, `TimeEntry.is_billable`, `TimeEntry.source`, `TimeEntry.approval_status`, `TimeEntry.created_by`, `RunningTimer.workspace`, `RunningTimer.person`, `RunningTimer.issue`, `RunningTimer.started_at`
- [X] T012 Create `MemberRate` (unique constraint with `nulls_distinct=False`, `≥ 0` checks) and `RateCardAuditLog` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `MemberRate.workspace`, `MemberRate.person`, `MemberRate.project`, `MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency`, `MemberRate.effective_from`, `RateCardAuditLog.workspace`, `RateCardAuditLog.actor`, `RateCardAuditLog.target_person`, `RateCardAuditLog.action`, `RateCardAuditLog.old_value`, `RateCardAuditLog.new_value`
- [X] T013 Create `CalendarFeed` and `CalendarSuggestion` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `CalendarFeed.workspace`, `CalendarFeed.person`, `CalendarFeed.encrypted_url`, `CalendarFeed.host`, `CalendarFeed.last_synced_at`, `CalendarFeed.last_attempt_at`, `CalendarFeed.last_status`, `CalendarFeed.last_http_status`, `CalendarFeed.last_error_name`, `CalendarFeed.last_response_excerpt`, `CalendarFeed.consecutive_failures`, `CalendarFeed.is_paused`, `CalendarFeed.last_manual_sync_at`, `CalendarSuggestion.feed`, `CalendarSuggestion.workspace`, `CalendarSuggestion.person`, `CalendarSuggestion.event_uid`, `CalendarSuggestion.recurrence_id`, `CalendarSuggestion.starts_at`, `CalendarSuggestion.ends_at`, `CalendarSuggestion.date`, `CalendarSuggestion.title`, `CalendarSuggestion.prefill_issue`, `CalendarSuggestion.converted_entry`
- [X] T014 Create `SavedTimeReport`, `TimeExport` and `TimeExportTimesheet` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `SavedTimeReport.workspace`, `SavedTimeReport.name`, `SavedTimeReport.definition`, `SavedTimeReport.kind`, `TimeExport.workspace`, `TimeExport.kind`, `TimeExport.format`, `TimeExport.period_month`, `TimeExport.scope`, `TimeExport.status`, `TimeExport.file_key`, `TimeExport.expires_at`, `TimeExport.warnings_count`, `TimeExport.requested_by`, `TimeExport.sent_at`, `TimeExport.sent_by`, `TimeExportTimesheet.export`, `TimeExportTimesheet.timesheet`
- [X] T015 Export all new models from `apps/api/plane/db/models/__init__.py`
- [X] T016 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n time_tracking` (creates `apps/api/plane/db/migrations/0126_time_tracking.py` or the next number) and commit the rewritten `apps/api/migrations_lockfile.txt` without hand edits; verify with `makemigrations --check --dry-run`

### Service layer core

- [X] T017 [P] Implement `parse_duration(text) -> int` (formats from research.md R-08 / FR-007), `round_minutes(minutes, increment)` (nearest increment, minimum one increment) and `validate_minutes()` in `apps/api/plane/utils/time_tracking/duration.py`, raising `invalid_duration` with `min`/`max`; enforce data-model.md `TimeEntry.duration_minutes` after rounding with the increment from data-model.md `WorkspaceTimeSetting.rounding_minutes`
- [X] T018 [P] Implement lazy getters `get_workspace_time_settings(workspace)` and `get_project_time_settings(project)` (get-or-create with defaults) in `apps/api/plane/utils/time_tracking/time_settings.py`. **Decision:** this file is not in plan.md's file list; it keeps the settings lookup out of `flags.py` and avoids a module named `settings.py`
- [X] T019 Implement `apps/api/plane/utils/time_tracking/access.py` per research.md R-04 and R-06: `is_active_workspace_member`, `is_workspace_admin`, `can_view_money` (active admin or data-model.md `WorkspaceMember.is_billing_manager`), `accessible_issue_queryset(user, workspace)` (active project membership, archived/completed included, guest rule from `plane/app/permissions/base.py::issue_hidden_from_guest`), `resolve_accessible_issue`, `resolve_work_item_reference(user, workspace, text)` (browse URL, project-issue URL, `PROJ-123`, UUID; other-workspace slug → not found), `WorkItemNotFound`, and `can_act_for_person(actor, person, issue)` (self, or project admin of the issue's project acting for a current member of that project, FR-004)
- [X] T020 Implement week helpers `week_start_for(date)`, `current_week_start(user)` (uses `User.user_timezone`, research.md R-09) and `get_or_create_timesheet(workspace, person, date)` in `apps/api/plane/utils/time_tracking/timesheets.py`, per data-model.md `Timesheet.week_start`
- [X] T021 Implement `create_entry`, `update_entry` and `delete_entry` in `apps/api/plane/utils/time_tracking/entries.py` following research.md R-02 steps 1–6: access via T019, `time_tracking_disabled` from `Project.is_time_tracking_enabled`, `forbidden_for_person`, parse/round via T017, `transaction.atomic()` + `select_for_update()` on the timesheet, `timesheet_locked` when approved, write the entry, `version += 1`, `TimesheetActivity(edited_after_submit)` when submitted, and the issue activity queued with `transaction.on_commit`. Enforce data-model.md `TimeEntry.project` (copied from the issue at creation only), `TimeEntry.timesheet` (week of `date`, service-side range check), `TimeEntry.description`, `TimeEntry.is_billable` (default from `ProjectTimeSetting.is_billable_by_default`), `TimeEntry.source`, `TimeEntry.approval_status` (mirrors the timesheet status) and `Timesheet.version`
- [X] T022 Add `time_entry.activity.created|updated|deleted` handlers (field `"time_entry"`, values like "1h 30m on 2027-03-01", never money) to `apps/api/plane/bgtasks/issue_activities_task.py` (research.md R-15, FR-053)
- [X] T023 Create `apps/api/plane/app/views/time_tracking/base.py` with `TimeTrackingBaseAPIView` (extends `plane/app/views/base.py::BaseAPIView`): applies `require_time_tracking_enabled`, requires an active workspace member (403 otherwise, FR-055), resolves the workspace from `slug`, and converts `TimeTrackingError`/`WorkItemNotFound` to responses with `errors.to_response`
- [X] T024 [P] Create the shared serializers `IssueHeaderSerializer` (`contracts/app-api.md` §2 `IssueHeader`) and `TimeEntrySerializer` (no money fields at all) in `apps/api/plane/app/serializers/time_tracking.py` and export them from `apps/api/plane/app/serializers/__init__.py`
- [X] T025 Create `apps/api/plane/app/urls/time_tracking.py` (empty `urlpatterns` to be filled per story) and include it from `apps/api/plane/app/urls/__init__.py`

### Backend test infrastructure & foundational tests

- [X] T026 [P] Add factories for `TimeEntry`, `Timesheet`, `TimesheetRow`, `MemberRate`, `CalendarFeed`, `WorkspaceTimeSetting` and `ProjectTimeSetting` to `apps/api/plane/tests/factories.py`, and role fixtures (workspace admin, billing manager, project admin, member, guest, restricted guest with `guest_view_all_features=False`, guest project lead, non-member, removed member) plus a `time_tracking_project` fixture (tracking on) in `apps/api/plane/tests/contract/app/conftest.py` (create the file if it does not exist; follow `apps/api/plane/tests/TESTING_GUIDE.md`)
- [X] T027 [P] Unit tests for `parse_duration`, `round_minutes` and range checks (`1h 30m`, `1.5`, `90m`, `1:30` → 90; `abc`, `0`, `25h` rejected; 7 min @ 15 → 15) in `apps/api/plane/tests/unit/utils/time_tracking/test_duration.py`
- [X] T028 [P] Unit tests for `resolve_work_item_reference` and `accessible_issue_queryset` (URL/identifier/UUID parsing, other-workspace slug, restricted guest, archived and completed items) in `apps/api/plane/tests/unit/utils/time_tracking/test_access.py`
- [X] T029 [P] Unit tests for `entries.py` (version bump, `edited_after_submit` activity only when submitted, `timesheet_locked` when approved, project copied at creation, billable default, `forbidden_for_person`, project-admin path) in `apps/api/plane/tests/unit/utils/time_tracking/test_entries.py`

### Frontend shared foundation

- [X] T030 [P] Create client types per `contracts/app-api.md` in `packages/types/src/time-tracking/{entry,timesheet,approval,rate,report,export,calendar,settings}.ts` with `packages/types/src/time-tracking/index.ts`, export it from `packages/types/src/index.ts`, and add `is_time_tracking_enabled` to the instance config type in `packages/types/src/instance/base.ts`. Money fields are optional and live on separate `TTimeEntryWithValue`-style types (research.md R-18)
- [X] T031 [P] Create `packages/constants/src/time-tracking.ts` (entry sources, timesheet statuses, rounding options, report keys, `E_TIME_TRACKING_ERROR` mirroring `contracts/errors-and-permissions.md`) and export it from `packages/constants/src/index.ts`
- [X] T032 [P] Implement `parseDuration`, `formatMinutes` in `packages/utils/src/time-tracking/duration.ts` and `getWeekStart`, `getWeekDays`, `shiftWeek` in `packages/utils/src/time-tracking/week.ts`, with `packages/utils/src/time-tracking/index.ts` exported from `packages/utils/src/index.ts` (same rules as research.md R-08)
- [X] T033 [P] Vitest tests for duration and week helpers in `packages/utils/src/time-tracking/duration.test.ts` and `packages/utils/src/time-tracking/week.test.ts` (depends on T002, T032)
- [X] T034 Create `apps/web/store/time-tracking/root.store.ts` (`TimeTrackingRootStore` holding the per-feature stores added in later phases), register it as `timeTracking` in `apps/web/store/root.store.ts`, and add `apps/web/hooks/store/time-tracking/use-time-tracking-enabled.ts` that reads `is_time_tracking_enabled` from the instance store

**Checkpoint**: Foundation ready. Migration applies, entry service is tested, client types/utils exist. User story implementation can now begin.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: Server-side timer, manual "Log time", the work item **Time** tab with totals and entries, and public API v1 for entries, under the access, tracking-on and rate-privacy rules.

**Independent Test**: Turn time tracking on for a project, log time via timer and via manual form on one work item, and verify the entries, totals and permissions on the Time tab (quickstart.md Q1–Q5). No timesheet, approval or rate features are required.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T035 [P] [US1] Unit tests for timer start/stop (switching items saves the previous timer, 1,440-minute cap, date in the user's timezone, idempotent stop, discard when the item is inaccessible or tracking is off, `timesheet_locked` keeps the timer) in `apps/api/plane/tests/unit/utils/time_tracking/test_timer.py`
- [X] T036 [P] [US1] Contract tests for US1 scenarios 4–9 (Log time formats, `time_tracking_disabled`, archived/completed items, acting for others, no `value` key for non-money roles, identical `work_item_not_found` for a restricted guest) and the work-item activity rows in `apps/api/plane/tests/contract/app/test_time_tracking_entries_app.py`
- [X] T037 [P] [US1] Contract tests for US1 scenarios 1–3 and timer edge cases (`GET/POST time/timer/…`) in `apps/api/plane/tests/contract/app/test_time_tracking_timer_app.py`
- [X] T038 [P] [US1] Contract tests for the public API v1 entry endpoints (both `issues` and `work-items` prefixes, source `api`, `person_id` rules, error codes) in `apps/api/plane/tests/contract/api/test_time_entry_api.py`
- [X] T039 [P] [US1] Vitest tests for request URLs and payloads of the time-entry and timer services in `packages/services/src/time-tracking/time-entry.service.test.ts` and `packages/services/src/time-tracking/timer.service.test.ts`

### Implementation for User Story 1

- [X] T040 [US1] Implement `get_running_timer`, `start_timer` and `stop_timer` in `apps/api/plane/utils/time_tracking/timer.py` per data-model.md `RunningTimer.workspace`, `RunningTimer.person`, `RunningTimer.issue`, `RunningTimer.started_at` and research.md R-09; saving goes through `entries.create_entry(source="timer")`; a cap above 1,440 is reported back so the stop form can show it (spec edge case)
- [X] T041 [US1] Add `TimeEntryCreateSerializer`/`TimeEntryUpdateSerializer` (accept `duration_minutes` or `duration`, `date`, `description`, `is_billable`, optional `person_id`) and a totals builder (`logged_minutes`, plus `estimate_minutes`/`remaining_minutes` only when the project's active estimate type is `time`) in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T042 [US1] Implement the Time tab endpoints of `contracts/app-api.md` §1 (list newest first with totals, create with source `manual`, PATCH, DELETE) in `apps/api/plane/app/views/time_tracking/entry.py`, calling only `entries.py` for writes
- [X] T043 [US1] Implement the timer endpoints of `contracts/app-api.md` §2 (`GET time/timer/` with `server_now`, `POST time/timer/start/`, `POST time/timer/stop/`) in `apps/api/plane/app/views/time_tracking/timer.py`
- [X] T044 [US1] Register the §1 and §2 routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T045 [P] [US1] Create the public API serializers in `apps/api/plane/api/serializers/time_entry.py` (same shape as `TimeEntry`, no money key)
- [X] T046 [US1] Implement the public API views of `contracts/public-api.md` (cursor pagination, source forced to `api`, list filters `person_id`/`project_id`/`from`/`to` limited to project admins' projects and workspace admins, drf-spectacular decorators in the style of `plane/api/views/issue.py`, instance-flag check) in `apps/api/plane/api/views/time_entry.py`
- [X] T047 [US1] Register the public API routes under both `issues` and `work-items` prefixes in `apps/api/plane/api/urls/time_entry.py` and include it from `apps/api/plane/api/urls/__init__.py`
- [X] T048 [P] [US1] Implement `TimeEntryService` (list/create/update/delete) in `packages/services/src/time-tracking/time-entry.service.ts` and `TimerService` (get/start/stop) in `packages/services/src/time-tracking/timer.service.ts`, extending `APIService`, with `packages/services/src/time-tracking/index.ts` exported from `packages/services/src/index.ts`
- [X] T049 [P] [US1] Implement `TimeEntryStore` (entries and totals per issue, create/update/delete) in `apps/web/store/time-tracking/time-entry.store.ts` and register it on `TimeTrackingRootStore`
- [X] T050 [P] [US1] Implement `TimerStore` (running timer, server clock offset from `server_now`, refetch on app load and window focus, start/stop) in `apps/web/store/time-tracking/timer.store.ts` and register it on `TimeTrackingRootStore`
- [X] T051 [P] [US1] Add hooks `use-time-entries.ts` and `use-timer.ts` in `apps/web/hooks/store/time-tracking/`
- [X] T052 [US1] Build the Time tab components in `apps/web/components/time-tracking/time-tab/` (`root.tsx`, `totals-bar.tsx`, `entry-list.tsx` with avatar/date/duration/description/billable flag, `log-time-modal.tsx` with client-side `parseDuration` feedback, `entry-actions.tsx` for edit/delete, empty state using `packages/blocks/src/empty-state/assets/horizontal-stack/worklog.tsx`); render money only when the response contains it
- [X] T053 [US1] Add the `"time"` tab to the activity tabs in `apps/web/components/issues/issue-detail/issue-activity/root.tsx`, shown only when the instance flag and the project's `is_time_tracking_enabled` are on (also covers the peek overview)
- [X] T054 [P] [US1] Build the timer components in `apps/web/components/time-tracking/timer/` (`timer-button.tsx` for the work-item header, `timer-chip.tsx` showing `⏱ KF-142 · 00:14:32` ticked locally, `stop-timer-modal.tsx` pre-filled with elapsed time, billable default and the 1,440-minute cap notice; handles `timer_discarded` and `timesheet_locked` with a date picker)
- [X] T055 [US1] Mount `timer-button.tsx` in the work-item header (`apps/web/components/issues/issue-detail/issue-detail-quick-actions.tsx` and `apps/web/components/issues/peek-overview/header.tsx`) and `timer-chip.tsx` in the workspace header `apps/web/app/(all)/[workspaceSlug]/(projects)/header.tsx`
- [X] T056 [US1] Add the `time_tab`, `timer` and related `errors` strings to `packages/i18n/src/locales/en/time-tracking.json` and the same keys to every other locale (use the `translate` skill)

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart.md Q1–Q5)

---

## Phase 4: User Story 2 - Fill in the weekly timesheet (Priority: P1)

**Goal**: Weekly workspace-level grid (Mon–Sun × work-item rows) with persistent rows, add-row by search/link/identifier/UUID, per-cell timesheet entries, and CSV import.

**Independent Test**: With Story 1 in place, open the timesheet for a week, add rows by search, by pasted link, by identifier and by UUID, type hours, and verify that the grid and the work items' Time tabs agree (quickstart.md Q5, Q6).

### Tests for User Story 2 ⚠️

- [X] T057 [P] [US2] Unit tests for grid assembly (rows ∪ issues with entries, cell sums, day totals and over-24 h flag), `set_cell` create/update/delete of the single timesheet-source entry, duplicate rows, and CSV line validation in `apps/api/plane/tests/unit/utils/time_tracking/test_timesheets.py`
- [X] T058 [P] [US2] Contract tests for US2 scenarios 1–9 (`time/timesheets/me/`, rows, cells, cell detail, import, `time/work-item-search/`, identical `work_item_not_found`, `time_tracking_disabled` row, `timesheet_not_found` for someone else's timesheet) in `apps/api/plane/tests/contract/app/test_time_tracking_timesheet_app.py`
- [X] T059 [P] [US2] Vitest tests for `TimesheetService` in `packages/services/src/time-tracking/timesheet.service.test.ts`

### Implementation for User Story 2

- [X] T060 [US2] Extend `apps/api/plane/utils/time_tracking/timesheets.py` with `get_week(user, workspace, week_start)` (get-or-create, sets data-model.md `Timesheet.owner_last_opened_at`, builds rows/cells/day totals/total and billable minutes), `add_row(timesheet, reference)` (via `resolve_work_item_reference`, `time_tracking_disabled`, returns the existing row on duplicate, per data-model.md `TimesheetRow.issue` and `TimesheetRow.sort_order`), `delete_row` (only when the row has no entries), `set_cell(timesheet, issue, date, duration)` (create/update/delete through `entries.py` with source `timesheet`), and `get_cell_entries`
- [X] T061 [US2] Implement `import_week_csv(timesheet, file)` (Harvest-style `date, work item, hours, notes`; same resolution, validation and locking via `entries.py`; per-line `rejected` list) in `apps/api/plane/utils/time_tracking/timesheets.py` (FR-017)
- [X] T062 [US2] Implement `search_recent_work_items(user, workspace, q)` (assigned, created, commented or logged in the last 30 days, intersected with `accessible_issue_queryset`, max 20) in `apps/api/plane/utils/time_tracking/access.py`
- [X] T063 [US2] Add `TimesheetSerializer`, `TimesheetRowSerializer` and cell response serializers per `contracts/app-api.md` §3 to `apps/api/plane/app/serializers/time_tracking.py` (no `approver`/route fields yet; US3 adds them)
- [X] T064 [US2] Implement the US2 endpoints of `contracts/app-api.md` §3 (`time/timesheets/me/`, rows POST/DELETE, `cells/` PUT, cell detail GET, `import/`) with the ownership check `404 timesheet_not_found` (FR-015) in `apps/api/plane/app/views/time_tracking/timesheet.py`
- [X] T065 [US2] Implement `GET time/work-item-search/` (`contracts/app-api.md` §10) in `apps/api/plane/app/views/time_tracking/search.py`
- [X] T066 [US2] Register the US2 routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T067 [P] [US2] Implement `TimesheetService` (week, rows, cells, cell detail, import, search) in `packages/services/src/time-tracking/timesheet.service.ts` and export it from the services index
- [X] T068 [US2] Implement `TimesheetStore` (current week, rows, optimistic cell edits, add/remove row, import result) in `apps/web/store/time-tracking/timesheet.store.ts`, register it on `TimeTrackingRootStore`, and add `apps/web/hooks/store/time-tracking/use-timesheet.ts`
- [X] T069 [US2] Build the grid components in `apps/web/components/time-tracking/timesheet/` (`root.tsx`, `week-navigator.tsx`, `grid.tsx`, `grid-row.tsx` with the `IssueHeader` display, `grid-cell.tsx` with `parseDuration` and the over-24 h warning, `cell-detail-popover.tsx` listing other entries, `add-row-box.tsx` with search plus paste of link/identifier/UUID, `csv-import-modal.tsx` listing rejected lines)
- [X] T070 [US2] Add the routes `:workspaceSlug/time/timesheet` (`?week=YYYY-MM-DD`) in `apps/web/app/routes/core.ts` and create `apps/web/app/(all)/[workspaceSlug]/(projects)/time/layout.tsx` (hidden when the instance flag is off) and `apps/web/app/(all)/[workspaceSlug]/(projects)/time/timesheet/page.tsx`
- [X] T071 [US2] Add a "Time" entry to the workspace sidebar in `apps/web/app/(all)/[workspaceSlug]/(projects)/extended-sidebar.tsx` (and its navigation constant), hidden when the instance flag is off
- [X] T072 [US2] Add the `timesheet` strings to `packages/i18n/src/locales/en/time-tracking.json` and the same keys to every other locale (use the `translate` skill)

**Checkpoint**: User Stories 1 and 2 both work on their own

---

## Phase 5: User Story 3 - Submit a week and get it approved (Priority: P1)

**Goal**: Submit → route (no self-approval) → approve/reject with "approve only what was seen", hard locking of approved weeks, admin reopen, comments, notifications and deletion guards.

**Independent Test**: With Stories 1–2, submit a week, verify routing and notifications, approve/reject as the approver and as a workspace admin, and verify locking (quickstart.md Q7–Q10).

### Tests for User Story 3 ⚠️

- [X] T073 [P] [US3] Unit tests for `compute_route` and `effective_approvers` (most minutes, tie by latest entry, zero-hour week, lead is the author, default approver is the author, lead lost status or deactivated after submit, guest lead) in `apps/api/plane/tests/unit/utils/time_tracking/test_approval.py`
- [X] T074 [P] [US3] Contract tests for US3 scenarios 1–10 (route preview, submit with zero hours, notifications, edits after submit flagged, `timesheet_changed` with fresh card, `reason_required`, bulk approve outcomes, `timesheet_locked` on every write path, reopen and `export_sent`, `self_approval_forbidden`, `not_approver`, guest lead sees only routed cards) in `apps/api/plane/tests/contract/app/test_time_tracking_approval_app.py`
- [X] T075 [P] [US3] Concurrency test (two threads: entry edit vs. approve on the same week; assert either "changed since opened" or `timesheet_locked`, never a write inside an approved week) using a transactional test in `apps/api/plane/tests/contract/app/test_time_tracking_concurrency_app.py`
- [X] T076 [P] [US3] Contract tests for the deletion guards (`approved_time_exists` on issue delete, bulk delete and project delete in the app; issue and project delete in API v1; non-approved entries soft-deleted with the issue; hard-delete task succeeds) in `apps/api/plane/tests/contract/app/test_time_tracking_deletion_guard_app.py` and `apps/api/plane/tests/contract/api/test_time_tracking_deletion_guard_api.py`
- [X] T077 [P] [US3] Vitest tests for `ApprovalService` in `packages/services/src/time-tracking/approval.service.test.ts`

### Implementation for User Story 3

- [X] T078 [US3] Implement `compute_route(timesheet)` and `effective_approvers(timesheet)` per research.md R-05 in `apps/api/plane/utils/time_tracking/approval.py`, writing data-model.md `Timesheet.approver`, `Timesheet.approver_kind` and `Timesheet.routing_project`, using data-model.md `WorkspaceTimeSetting.default_approver` re-checked as an active member
- [X] T079 [US3] Implement `submit`, `approve(expected_version)`, `bulk_approve(items)` (one transaction per week), `reject(reason)`, `reopen` and `add_comment` in `apps/api/plane/utils/time_tracking/approval.py` following the state machine in data-model.md and research.md R-03: `select_for_update` on the timesheet, `self_approval_forbidden`, `not_approver`, `timesheet_not_pending`, `timesheet_changed`, `reason_required`, `export_sent` (via `TimeExportTimesheet` joined to a `TimeExport` with `sent_at` set); update data-model.md `TimeEntry.approval_status` in the same transaction; set data-model.md `Timesheet.submitted_at`, `Timesheet.submitted_version`, `Timesheet.approved_at`, `Timesheet.approved_by`, `Timesheet.rejected_at`, `Timesheet.rejected_by`, `Timesheet.reject_reason`; write `TimesheetActivity` rows per data-model.md `TimesheetActivity.verb`; enforce data-model.md `TimesheetComment.comment`
- [X] T080 [P] [US3] Implement `approved_time_exists(issue_ids=None, project_id=None)` returning the blocking timesheets, and `delete_unapproved_entries_for_issues(issue_ids)` in `apps/api/plane/utils/time_tracking/guards.py` (research.md R-16)
- [X] T081 [US3] Call the guard (409 `approved_time_exists`) before soft delete in `IssueViewSet.destroy` and `BulkDeleteIssuesEndpoint` in `apps/api/plane/app/views/issue/base.py` and in `ProjectViewSet.destroy` in `apps/api/plane/app/views/project/base.py`; soft-delete non-approved entries together with the issue
- [X] T082 [US3] Call the same guard in the public API issue delete in `apps/api/plane/api/views/issue.py` and project delete in `apps/api/plane/api/views/project.py`
- [X] T083 [US3] Delete non-approved `TimeEntry` rows before the issue in `plane/bgtasks/deletion_task.py::hard_delete` (`apps/api/plane/bgtasks/deletion_task.py`) so `PROTECT` on data-model.md `TimeEntry.issue` only fires for approved time
- [X] T084 [P] [US3] Implement `notify_timesheet(timesheet_id, action, actor_id, reason=None)` (in-app `Notification` with `entity_name="timesheet"`, `sender="in_app:timesheet"`, no money; email to every recipient; for `workspace_admins` routes, every eligible admin except the author) in `apps/api/plane/bgtasks/time_tracking_notification_task.py` (research.md R-14, FR-030)
- [X] T085 [P] [US3] Create the email templates `submitted.html`, `approved.html` and `rejected.html` in `apps/api/templates/emails/time_tracking/`
- [X] T086 [US3] Add `ApprovalCardSerializer` (no money even for billing managers), `TimesheetActivitySerializer`, `TimesheetCommentSerializer`, and the `approver`, `changed_since_submission` and `reject_reason` fields on `TimesheetSerializer` in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T087 [US3] Implement `route-preview/`, `submit/`, `reopen/`, `activity/` and `comments/` in `apps/api/plane/app/views/time_tracking/timesheet.py`, queuing notifications with `transaction.on_commit`
- [X] T088 [US3] Implement the approval endpoints of `contracts/app-api.md` §4 (list with admin/approver/guest-lead visibility per FR-038/FR-039, detail, approve with `version`, bulk-approve, reject) in `apps/api/plane/app/views/time_tracking/approval.py`
- [X] T089 [US3] Register the US3 routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T090 [P] [US3] Implement `ApprovalService` (list, detail, approve, bulk approve, reject) and add submit/reopen/route-preview/activity/comments to `packages/services/src/time-tracking/timesheet.service.ts`; new file `packages/services/src/time-tracking/approval.service.ts`
- [X] T091 [US3] Implement `ApprovalStore` (cards, selection, approve with card `version`, replace the card on `timesheet_changed`, bulk results) in `apps/web/store/time-tracking/approval.store.ts`, register it, add `apps/web/hooks/store/time-tracking/use-approvals.ts`, and add submit/route-preview/reopen actions to `apps/web/store/time-tracking/timesheet.store.ts`
- [X] T092 [US3] Add the timesheet approval UI in `apps/web/components/time-tracking/timesheet/` (`goes-to.tsx` "Goes to: …"/"Workspace admins", `submit-button.tsx`, `status-banner.tsx` for submitted/approved/rejected with the reason and locked state, `activity-and-comments.tsx`, Reopen for workspace admins)
- [X] T093 [US3] Build the approvals components in `apps/web/components/time-tracking/approvals/` (`root.tsx`, `approval-card.tsx` with person, total and billable hours, entries grouped by project and the changed-since-submission badge, `reject-modal.tsx` requiring a reason, `bulk-approve-bar.tsx`, `bulk-results.tsx` with per-week outcomes, `comments.tsx`)
- [X] T094 [US3] Add the route `:workspaceSlug/time/approvals` in `apps/web/app/routes/core.ts` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/page.tsx`
- [X] T095 [US3] Render `entity_name="timesheet"` notifications (submitted/approved/rejected; link to the approvals page or the timesheet) in the notification card under `apps/web/components/workspace-notifications/sidebar/notification-card/`
- [X] T096 [US3] Show the `approved_time_exists` error with links to the blocking weeks in the work-item and project delete confirmation flows (locate the delete modals via `deleteIssue`/`deleteProject` callers under `apps/web/components/issues/` and `apps/web/components/project/`)
- [X] T097 [US3] Add the `approvals` strings to `packages/i18n/src/locales/en/time-tracking.json` and the same keys to every other locale (use the `translate` skill)

**Checkpoint**: The P1 MVP (log → timesheet → approve → lock) is complete

---

## Phase 6: User Story 4 - Maintain the rate card and keep rates private (Priority: P2)

**Goal**: Rate card with effective dates and per-project overrides, the admin-only billing-manager flag with an audit log, and entry values visible only to billing managers and workspace admins.

**Independent Test**: As admin, grant billing manager to one member, enter rates with two effective dates, and verify which roles can see the rate card, entry values, report money columns and exports (quickstart.md Q4, Q11).

### Tests for User Story 4 ⚠️

- [X] T098 [P] [US4] Unit tests for rate resolution (effective-date boundaries 2027-02-28/2027-03-01, project override first, cost from the default row, missing rate → "no rate", override currency mismatch rejected) in `apps/api/plane/tests/unit/utils/time_tracking/test_rates.py`
- [X] T099 [P] [US4] Contract tests for US4 scenarios 1–4 (billing-manager toggle admin-only, rate CRUD and audit log, 403 for member/guest/project lead, `value` key present only for money roles on the Time tab and API v1) in `apps/api/plane/tests/contract/app/test_time_tracking_rates_app.py`
- [X] T100 [P] [US4] Vitest tests for `RateCardService` in `packages/services/src/time-tracking/rate-card.service.test.ts`

### Implementation for User Story 4

- [X] T101 [US4] Implement `apps/api/plane/utils/time_tracking/rates.py` per research.md R-06: `resolve_bill_rate`, `resolve_cost_rate`, `value_entry(entry)` (returns `no_rate` when nothing applies), a reusable `Subquery` annotation for querysets, and `create_rate`/`update_rate`/`delete_rate` that validate data-model.md `MemberRate.bill_rate`, `MemberRate.cost_rate` (must be null on override rows), `MemberRate.currency`, `MemberRate.effective_from`, `MemberRate.project` and write `RateCardAuditLog` rows per data-model.md `RateCardAuditLog.action`, `RateCardAuditLog.old_value`, `RateCardAuditLog.new_value`
- [X] T102 [US4] Implement `set_billing_manager(actor, member, value)` (admin only, ignored for inactive memberships, writes `billing_manager_granted|revoked` audit rows) in `apps/api/plane/utils/time_tracking/rates.py` for data-model.md `WorkspaceMember.is_billing_manager`
- [X] T103 [US4] Add `TimeEntryMoneySerializer` (adds `value`), the money totals builder, `MemberRateSerializer` and `RateCardAuditLogSerializer` to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T104 [US4] Choose `TimeEntryMoneySerializer` and money totals when `can_view_money` is true in `apps/api/plane/app/views/time_tracking/entry.py`, and add the same switch with a money variant serializer in `apps/api/plane/api/serializers/time_entry.py` and `apps/api/plane/api/views/time_entry.py`
- [X] T105 [US4] Implement the rate endpoints of `contracts/app-api.md` §5 (`time/rates/`, `time/rates/<id>/`, `time/rates/audit-log/`; 403 for everyone except admins and billing managers) in `apps/api/plane/app/views/time_tracking/rate.py`
- [X] T106 [US4] Implement `PATCH members/<member_id>/billing-manager/` (workspace admin only) in `apps/api/plane/app/views/workspace/member.py` and include `is_billing_manager` in the member list serializer response for admins
- [X] T107 [US4] Register the US4 routes in `apps/api/plane/app/urls/time_tracking.py` (and the billing-manager route next to the existing member routes in `apps/api/plane/app/urls/workspace.py`)
- [X] T108 [P] [US4] Implement `RateCardService` (rates CRUD, audit log, billing-manager toggle) in `packages/services/src/time-tracking/rate-card.service.ts`
- [X] T109 [US4] Implement `RateCardStore` in `apps/web/store/time-tracking/rate-card.store.ts`, register it, and add `apps/web/hooks/store/time-tracking/use-rate-card.ts`
- [X] T110 [US4] Build the rate card components in `apps/web/components/time-tracking/rate-card/` (`root.tsx`, `person-rates.tsx` with default and per-project override rows, `rate-form-modal.tsx`, `audit-log.tsx`)
- [X] T111 [US4] Add the `billing-rates` settings entry (admins and billing managers only) to `packages/constants/src/settings/workspace.ts`, the route `:workspaceSlug/settings/billing-rates` in `apps/web/app/routes/core.ts`, and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/billing-rates/page.tsx`
- [X] T112 [US4] Add the "Billing manager" toggle column (visible and editable by workspace admins only) in `apps/web/components/workspace/settings/member-columns.tsx`
- [X] T113 [US4] Show per-entry value and value total in `apps/web/components/time-tracking/time-tab/entry-list.tsx` and `apps/web/components/time-tracking/time-tab/totals-bar.tsx` only when the API returned `value` ("no rate" when flagged)
- [X] T114 [US4] Add the `rates` strings to `packages/i18n/src/locales/en/time-tracking.json` and the same keys to every other locale (use the `translate` skill)

**Checkpoint**: Rates work and money is visible only to billing managers and workspace admins

---

## Phase 7: User Story 5 - Reports for leads and finance (Priority: P2)

**Goal**: Built-in and custom reports, scoped per viewer, with money columns only for billing roles, saved/shared reports, and a per-scope Redis result cache with single-flight.

**Independent Test**: With seeded entries across projects, run each built-in report as a member, project lead, billing manager and admin; save and share a report; verify scoping, columns and response time (quickstart.md Q12 and §4).

### Tests for User Story 5 ⚠️

- [X] T115 [P] [US5] Unit tests for `ReportScope` and its fingerprint (admins and billing managers share `all_projects`; membership sets differ; restricted guests include the user id; money flag changes the fingerprint) and for the cache key in `apps/api/plane/tests/unit/utils/time_tracking/test_report_scope.py`
- [X] T116 [P] [US5] Unit tests for report computation (group by project/person/client/week/label, "No client", label double counting, filters, approved/billable hours, value/cost/margin and currency breakdown) in `apps/api/plane/tests/unit/utils/time_tracking/test_reports.py`
- [X] T117 [P] [US5] Contract tests for US5 scenarios 1–5 (scoped rows, no money columns or keys for non-money roles, shared saved report computed for the viewer, `computed_at`, separate cache keys per scope, saved report edit/delete rights) in `apps/api/plane/tests/contract/app/test_time_tracking_reports_app.py`
- [X] T118 [P] [US5] Vitest tests for `ReportService` in `packages/services/src/time-tracking/report.service.test.ts`

### Implementation for User Story 5

- [X] T119 [US5] Implement `ReportScope.for_user(user, workspace)` with the sha256 fingerprint, definition validation for data-model.md `SavedTimeReport.definition` (date range, `group_by` up to 2 keys, filters), the three built-in definitions, and `compute_report(workspace, definition, scope)` (one aggregated query over `TimeEntry` attributed by `TimeEntry.project`; money via the `rates.py` annotation only when `scope.money`) in `apps/api/plane/utils/time_tracking/reports.py` (research.md R-10)
- [X] T120 [US5] Implement `get_or_compute(workspace, definition, scope)` with key `tt:report:v1:{workspace_id}:{sha256(definition)}:{scope_fingerprint}`, TTL 600 s, single-flight lock (`cache.add`, 30 s) and a 2 s poll for losers, returning `computed_at`, in `apps/api/plane/utils/time_tracking/report_cache.py`
- [X] T121 [US5] Add `SavedTimeReportSerializer` (validates data-model.md `SavedTimeReport.name`, `SavedTimeReport.definition`, `SavedTimeReport.kind`) and a `ReportResult` builder that omits money columns and keys for non-money scopes in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T122 [US5] Implement the report endpoints of `contracts/app-api.md` §6 (built-in, run, saved list/create/detail/edit/delete with creator/billing manager/admin edit rights, saved result computed for the caller's scope) in `apps/api/plane/app/views/time_tracking/report.py` and register them in `apps/api/plane/app/urls/time_tracking.py`
- [X] T123 [P] [US5] Create the dev-only seeding command `seed_time_entries --workspace <slug> --count N` in `apps/api/plane/db/management/commands/seed_time_entries.py`
- [X] T124 [US5] Add the performance benchmark (cold and warm p95 < 1.5 s at 2M entries, 60 viewers per scope, one computation per definition and scope, hit ratio > 80%) marked with the existing `slow` marker in `apps/api/plane/tests/contract/app/test_time_tracking_report_perf.py`
- [X] T125 [P] [US5] Implement `ReportService` (built-in, run, saved CRUD, saved result) in `packages/services/src/time-tracking/report.service.ts`
- [X] T126 [US5] Implement `ReportStore` in `apps/web/store/time-tracking/report.store.ts`, register it, and add `apps/web/hooks/store/time-tracking/use-reports.ts`
- [X] T127 [US5] Build the report components in `apps/web/components/time-tracking/reports/` (`root.tsx` with built-in tabs, `report-builder.tsx` for date range/group by/filters, `report-table.tsx` rendering only the returned `columns`, `as-of-label.tsx`, `save-report-modal.tsx`, `share-link.tsx`)
- [X] T128 [US5] Add the routes `:workspaceSlug/time/reports` and `:workspaceSlug/time/reports/:reportId` in `apps/web/app/routes/core.ts` with `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/[reportId]/page.tsx`
- [X] T129 [US5] Add the `reports` strings to `packages/i18n/src/locales/en/time-tracking.json` and the same keys to every other locale (use the `translate` skill)

**Checkpoint**: Reports work per scope and open from cache

---

## Phase 8: User Story 6 - Billing and payout exports (Priority: P2)

**Goal**: Monthly billing exports (CSV / Xero-ready CSV, by client or project) and payout exports (per contractor, one file per currency) from live approved time, delivered by an authenticated redirect, with a "marked as sent" lock on reopen.

**Independent Test**: With approved and unapproved weeks and rates in place, run both exports for a month and verify contents, permissions, delivery and the "marked as sent" lock on reopening (quickstart.md Q13).

### Tests for User Story 6 ⚠️

- [X] T130 [P] [US6] Unit tests for the export builders (only approved billable entries of the client's or project's projects in the month, Xero columns, payout per contractor at the cost rate effective per entry date, one CSV per currency, `warnings.csv` for unvalued entries, `TimeExportTimesheet` rows) in `apps/api/plane/tests/unit/utils/time_tracking/test_exports.py`
- [X] T131 [P] [US6] Contract tests for US6 scenarios 1–5 (202 on create, list, download 302 for admins/billing managers only, `410 export_expired`, mark-sent then reopen → `409 export_sent`, 403 for members) in `apps/api/plane/tests/contract/app/test_time_tracking_exports_app.py`
- [X] T132 [P] [US6] Vitest tests for `TimeExportService` in `packages/services/src/time-tracking/export.service.test.ts`

### Implementation for User Story 6

- [X] T133 [US6] Implement `build_billing_rows`, `build_payout_files` and `write_export_zip` in `apps/api/plane/utils/time_tracking/exports.py` (research.md R-13; live data; client via data-model.md `ProjectTimeSetting.client_name`; validates data-model.md `TimeExport.kind`, `TimeExport.format` (`xero_csv` billing only), `TimeExport.period_month`, `TimeExport.scope`)
- [X] T134 [US6] Implement the Celery task `generate_time_export(export_id)` (status transitions per data-model.md `TimeExport.status`, upload with the S3 setup of `plane/bgtasks/export_task.py::upload_to_s3` under `{workspace_id}/time-exports/{uuid}.zip`, set data-model.md `TimeExport.file_key`, `TimeExport.expires_at`, `TimeExport.warnings_count`, record `TimeExportTimesheet`, notify `export_ready`) in `apps/api/plane/bgtasks/time_tracking_export_task.py`
- [X] T135 [P] [US6] Add the `export_ready` action to `apps/api/plane/bgtasks/time_tracking_notification_task.py` and the template `apps/api/templates/emails/time_tracking/export_ready.html` (link points at the app download endpoint, not at S3)
- [X] T136 [US6] Implement the export endpoints of `contracts/app-api.md` §7 (list, create → 202, download re-checks `can_view_money` and data-model.md `TimeExport.expires_at` then 302 to a 60 s presigned URL, mark-sent sets data-model.md `TimeExport.sent_at` and `TimeExport.sent_by`; records data-model.md `TimeExport.requested_by`) in `apps/api/plane/app/views/time_tracking/export.py` and register them in `apps/api/plane/app/urls/time_tracking.py`
- [X] T137 [P] [US6] Implement `TimeExportService` in `packages/services/src/time-tracking/export.service.ts`
- [X] T138 [US6] Implement `TimeExportStore` in `apps/web/store/time-tracking/time-export.store.ts`, register it, and add `apps/web/hooks/store/time-tracking/use-time-exports.ts`
- [X] T139 [US6] Build the export components in `apps/web/components/time-tracking/exports/` (`root.tsx`, `billing-export-form.tsx`, `payout-export-form.tsx`, `export-history.tsx` with Download and Mark as sent)
- [X] T140 [US6] Add the route `:workspaceSlug/time/exports` (guarded to admins and billing managers) in `apps/web/app/routes/core.ts` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time/exports/page.tsx`, and render `export_ready` notifications in the notification card under `apps/web/components/workspace-notifications/sidebar/notification-card/`
- [X] T141 [US6] Add the `exports` strings to `packages/i18n/src/locales/en/time-tracking.json` and the same keys to every other locale (use the `translate` skill)

**Checkpoint**: Finance can export approved time and lock exported weeks

---

## Phase 9: User Story 7 - Calendar suggestions (Priority: P3)

**Goal**: Connect one ICS feed per person and workspace, read it safely (public addresses only unless allow-listed, every hop checked), show meeting suggestions in the timesheet, and convert them to entries in one click.

**Independent Test**: Connect a test feed with timed, all-day, free and identifier-tagged events; verify suggestions, conversion, sync status, failure diagnostics and disconnect (quickstart.md Q14, Q15).

### Tests for User Story 7 ⚠️

- [X] T142 [P] [US7] Add ICS fixtures (Google, Outlook, iCloud, Nextcloud and Exchange exports with timed, all-day, `TRANSP:TRANSPARENT`, RRULE/EXDATE and identifier-tagged events) in `apps/api/plane/tests/unit/utils/time_tracking/fixtures/`
- [X] T143 [P] [US7] Unit tests for the fetcher (private IP blocked, redirect to private blocked, DNS rebinding via mocked `getaddrinfo`, allowlisted host and CIDR fetched, `webcal://` → https, other schemes refused, 5 MB cap, 20 s deadline, 2 KB excerpt, `blocked` stores no excerpt) in `apps/api/plane/tests/unit/bg_tasks/test_time_tracking_calendar_fetch.py`
- [X] T144 [P] [US7] Unit tests for parsing and suggestion upsert (current and previous week only, all-day and free skipped, `(event_uid, recurrence_id)` upsert without duplicates, removal of vanished unconverted suggestions, pre-fill only for accessible identifiers) in `apps/api/plane/tests/unit/utils/time_tracking/test_calendar.py`
- [X] T145 [P] [US7] Contract tests for US7 scenarios 1–9 (only host returned, first read queued, idempotent convert with source `calendar`, diagnostics, `sync_rate_limited` with `retry_after_seconds`, pause after 10 failures and resume, disconnect keeps converted entries, `feature_disabled` when calendar suggestions are off) in `apps/api/plane/tests/contract/app/test_time_tracking_calendar_app.py`
- [X] T146 [P] [US7] Vitest tests for `CalendarService` in `packages/services/src/time-tracking/calendar.service.test.ts`

### Implementation for User Story 7

- [X] T147 [US7] Implement feed management in `apps/api/plane/utils/time_tracking/calendar.py`: `save_feed(user, workspace, url)` (`webcal://` → `https://`, scheme check → `invalid_calendar_url`, encrypt with `plane/license/utils/encryption.py::encrypt_data`, reset failures and pause) per data-model.md `CalendarFeed.encrypted_url` and `CalendarFeed.host`; `disconnect_feed` (hard delete of the feed and unconverted suggestions); `request_sync_now` (conditional update on data-model.md `CalendarFeed.last_manual_sync_at`, else `sync_rate_limited`)
- [X] T148 [US7] Implement `fetch_feed(feed, workspace_settings)` in `apps/api/plane/utils/time_tracking/calendar.py` using `plane/utils/url_security.py::pinned_fetch_following_redirects` (max 5 redirects, allowed hosts/IPs from data-model.md `WorkspaceTimeSetting.allowed_calendar_hosts` and `WorkspaceTimeSetting.allowed_calendar_networks`) and `read_capped_body` (5 MB, 20 s overall deadline), recording data-model.md `CalendarFeed.last_status`, `CalendarFeed.last_http_status`, `CalendarFeed.last_error_name`, `CalendarFeed.last_response_excerpt`, `CalendarFeed.last_attempt_at`, `CalendarFeed.last_synced_at`, `CalendarFeed.consecutive_failures` and `CalendarFeed.is_paused` (research.md R-11)
- [X] T149 [US7] Implement `parse_and_upsert_suggestions(feed, body)` in `apps/api/plane/utils/time_tracking/calendar.py` with `icalendar` + `recurring-ical-events` over [Monday of previous week, Sunday of current week] in the user's timezone, per data-model.md `CalendarSuggestion.event_uid`, `CalendarSuggestion.recurrence_id`, `CalendarSuggestion.starts_at`, `CalendarSuggestion.ends_at`, `CalendarSuggestion.date`, `CalendarSuggestion.title` and `CalendarSuggestion.prefill_issue` (identifier regex from research.md R-12, resolved with `resolve_work_item_reference` for the owner)
- [X] T150 [US7] Implement `convert_suggestion(user, suggestion, issue_id, duration)` in `apps/api/plane/utils/time_tracking/calendar.py`: idempotent on data-model.md `CalendarSuggestion.converted_entry`, creating the entry through `entries.create_entry(source="calendar")` inside the same transaction
- [X] T151 [US7] Implement the Celery tasks `schedule_calendar_reads` (feeds not paused, workspace calendar suggestions on, instance flag on, `Timesheet.owner_last_opened_at` within 7 days) and `read_calendar_feed(feed_id)` (pause and notify on the 10th consecutive failure) in `apps/api/plane/bgtasks/time_tracking_calendar_task.py`
- [X] T152 [US7] Add the beat entry for `plane.bgtasks.time_tracking_calendar_task.schedule_calendar_reads` every 15 minutes in `apps/api/plane/celery.py`
- [X] T153 [P] [US7] Add the `feed_paused` action to `apps/api/plane/bgtasks/time_tracking_notification_task.py` and the template `apps/api/templates/emails/time_tracking/feed_paused.html`
- [X] T154 [US7] Add `CalendarFeedSerializer` (never includes the URL; adds `next_sync_allowed_at`) and `CalendarSuggestionSerializer` to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T155 [US7] Implement the calendar endpoints of `contracts/app-api.md` §8 (feed GET/PUT/DELETE, sync, suggestions by week, convert; `404 feature_disabled` when data-model.md `WorkspaceTimeSetting.is_calendar_suggestions_enabled` is off) in `apps/api/plane/app/views/time_tracking/calendar.py`, register them in `apps/api/plane/app/urls/time_tracking.py`, and add `calendar_suggestions` to the `time/timesheets/me/` response in `apps/api/plane/app/views/time_tracking/timesheet.py`
- [X] T156 [P] [US7] Implement `CalendarService` in `packages/services/src/time-tracking/calendar.service.ts`
- [X] T157 [US7] Implement `CalendarFeedStore` in `apps/web/store/time-tracking/calendar-feed.store.ts`, register it, and add `apps/web/hooks/store/time-tracking/use-calendar-feed.ts`
- [X] T158 [US7] Build the calendar components in `apps/web/components/time-tracking/calendar/` (`calendar-panel.tsx` with host only, last sync, status, HTTP status/error name and the excerpt as a text node in `<pre>`, Sync now with the retry countdown, Disconnect; `connect-feed-form.tsx` that clears the input after save; `suggestion-chip.tsx`; `convert-suggestion-modal.tsx` confirming the work item)
- [X] T159 [US7] Show suggestion chips in the day columns in `apps/web/components/time-tracking/timesheet/grid.tsx` and mount the calendar panel in `apps/web/components/time-tracking/timesheet/root.tsx`, both hidden when calendar suggestions are off
- [X] T160 [US7] Render `feed_paused` notifications in the notification card under `apps/web/components/workspace-notifications/sidebar/notification-card/`
- [X] T161 [US7] Add the `calendar` strings to `packages/i18n/src/locales/en/time-tracking.json` and the same keys to every other locale (use the `translate` skill)

**Checkpoint**: Calendar suggestions work and fetching is safe

---

## Phase 10: User Story 8 - Workspace and project time-tracking settings (Priority: P3)

**Goal**: Workspace admins configure default approver, rounding, calendar suggestions and the private calendar server allowlist; project admins configure client name and billable by default.

**Independent Test**: Change each setting and verify its effect on routing, rounding, calendar availability, private-network fetching and billable defaults (quickstart.md Q16, plus Q10 and Q14 with changed settings).

### Tests for User Story 8 ⚠️

- [X] T162 [P] [US8] Contract tests for US8 scenarios 1–4 (rounding 15 stores 7 min as 15, calendar off hides endpoints and stops scheduling, allowlisted host/CIDR fetched while other private addresses stay blocked, non-admin PATCH refused, reduced GET payload for non-admins, project settings PATCH project admin only, invalid hostname/CIDR/rounding/default approver rejected) in `apps/api/plane/tests/contract/app/test_time_tracking_settings_app.py`
- [X] T163 [P] [US8] Vitest tests for `TimeSettingsService` in `packages/services/src/time-tracking/settings.service.test.ts`

### Implementation for User Story 8

- [X] T164 [US8] Add `WorkspaceTimeSettingSerializer` and `ProjectTimeSettingSerializer` to `apps/api/plane/app/serializers/time_tracking.py`, validating data-model.md `WorkspaceTimeSetting.default_approver`, `WorkspaceTimeSetting.rounding_minutes`, `WorkspaceTimeSetting.is_calendar_suggestions_enabled`, `WorkspaceTimeSetting.allowed_calendar_hosts`, `WorkspaceTimeSetting.allowed_calendar_networks`, `ProjectTimeSetting.client_name` and `ProjectTimeSetting.is_billable_by_default`
- [X] T165 [US8] Implement the settings endpoints of `contracts/app-api.md` §9 (workspace GET for any member with the reduced payload for non-admins, PATCH for admins; project GET for project members, PATCH for project admins) in `apps/api/plane/app/views/time_tracking/settings.py` and register them in `apps/api/plane/app/urls/time_tracking.py`
- [X] T166 [P] [US8] Implement `TimeSettingsService` (workspace and project settings) in `packages/services/src/time-tracking/settings.service.ts`
- [X] T167 [US8] Implement `TimeSettingsStore` in `apps/web/store/time-tracking/time-settings.store.ts`, register it, and add `apps/web/hooks/store/time-tracking/use-time-settings.ts`
- [X] T168 [US8] Build the settings forms in `apps/web/components/time-tracking/settings/` (`workspace-time-settings-form.tsx` with default approver picker, rounding select, calendar toggle, hosts and CIDR lists with client-side validation; `project-time-settings-form.tsx` with client name and billable by default)
- [X] T169 [US8] Add the `time-tracking` workspace settings entry (admins) to `packages/constants/src/settings/workspace.ts`, the route `:workspaceSlug/settings/time-tracking` in `apps/web/app/routes/core.ts`, and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/page.tsx`
- [X] T170 [US8] Add the project settings entry to `packages/constants/src/settings/project.ts`, the route `:workspaceSlug/settings/projects/:projectId/time-tracking` in `apps/web/app/routes/core.ts`, and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/time-tracking/page.tsx` (shown only when the project has time tracking on)
- [X] T171 [US8] Add the `settings` strings to `packages/i18n/src/locales/en/time-tracking.json` and the same keys to every other locale (use the `translate` skill)

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Permission audit, rollout flag UI, translations, checks and end-to-end validation

- [X] T172 Write the permission-matrix contract test that iterates every row of `contracts/errors-and-permissions.md` for each role fixture and asserts that no response body of any time-tracking endpoint (app and API v1) contains the keys `value|amount|rate|cost|margin` for non-money roles and that every not-found body is identical, in `apps/api/plane/tests/contract/app/test_time_tracking_permissions_app.py` (SC-004)
- [X] T173 [P] Add a contract test that removed and deactivated members get 403 on all time-tracking endpoints while their entries remain in reports and exports (FR-055) in `apps/api/plane/tests/contract/app/test_time_tracking_membership_app.py`
- [X] T174 [P] Add a contract test that every endpoint returns `404 feature_disabled` and the beat task no-ops when `IS_TIME_TRACKING_ENABLED` is off in `apps/api/plane/tests/contract/app/test_time_tracking_flag_app.py`
- [X] T175 [P] Add the God-mode "Time tracking" toggle for `IS_TIME_TRACKING_ENABLED` in `apps/admin/app/(all)/(dashboard)/general/form.tsx` (research.md R-17, quickstart.md Q17)
- [X] T176 Hide every time-tracking surface (sidebar entry, `time/*` routes, Time tab, timer button and chip, settings entries) when the instance flag is off, using `use-time-tracking-enabled.ts`; verify in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/layout.tsx`, `apps/web/components/issues/issue-detail/issue-activity/root.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/header.tsx`
- [X] T177 Translate all keys of `packages/i18n/src/locales/en/time-tracking.json` into every locale under `packages/i18n/src/locales/` with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check --ci`
- [X] T178 [P] Verify that every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)
- [X] T179 Run `cd apps/api && uv run ruff check .` and `pnpm check` (oxfmt, OxLint, tsc) from the repository root and fix all findings
- [X] T180 Run the backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` (no regressions in issue/project delete, members and notifications), then `docker compose -f docker-compose-test.yml down -v`, plus `pnpm --filter=@plane/utils test` and `pnpm --filter=@plane/services test`
  - Ran 2026-12-12 against local PostgreSQL/Redis/RabbitMQ containers with the same settings as `docker-compose-test.yml` (`uv run pytest`, serial: `test_deploy_board_identity_readonly_app.py` uses random UUIDs in parametrize ids, which breaks `-n`): 2574 passed, 1 skipped (opt-in perf benchmark). `@plane/utils`: 118 passed; `@plane/services`: 90 passed.
- [X] T181 Run the quickstart.md manual scenarios Q1–Q17 and the §4 performance check; if cold report p95 exceeds 1.5 s, record it and evaluate the daily rollup fallback from research.md R-10 behind `apps/api/plane/utils/time_tracking/reports.py`
  - §4 at 2,000,000 entries (`TT_PERF=1 TT_PERF_COUNT=2000000`): first run **cold p95 7.67 s** (money scope; per-entry correlated rate subqueries, repeated in every `CASE`, and a second totals query). Rollup fallback evaluated and not needed: `rates.annotate_rates` now builds `CASE` expressions from the workspace rate card (same resolution, checked against the subquery version in `test_rates.py`) and `compute_report` sums totals from the grouped rows when there is no label join. Re-run: cold p95 0.633 s, warm p95 0.011 s, one computation per definition and scope, hit ratio 98.33%.
  - Q1–Q17 need a browser and were not clicked through in this environment; their server behaviour is covered by contract tests: Q1 `test_time_tracking_timer_app.py`; Q2/Q3/Q16 `test_time_tracking_entries_app.py`, `test_time_entry_api.py`, `test_time_tracking_settings_app.py`; Q4/Q5 `test_time_tracking_permissions_app.py`; Q6 `test_time_tracking_timesheet_app.py`; Q7–Q10 `test_time_tracking_approval_app.py`, `test_time_tracking_concurrency_app.py`, `test_time_tracking_deletion_guard_app.py`; Q11 `test_time_tracking_rates_app.py`; Q12 `test_time_tracking_reports_app.py`; Q13 `test_time_tracking_exports_app.py`; Q14/Q15 `test_time_tracking_calendar_app.py`; Q17 `test_time_tracking_flag_app.py`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories. T016 (migration) depends on T008–T015; T021 depends on T017–T020
- **User Stories (Phases 3–10)**: All depend on Foundational
- **Polish (Phase 11)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories
- **US2 (P1)**: After Foundational. Uses the entry service only; its Independent Test compares the grid with the US1 Time tab, so verify it after US1
- **US3 (P1)**: After Foundational. Needs entries in a week to route; its full test uses the US2 grid. Reopen's `export_sent` check uses only `TimeExportTimesheet` (foundational model), so it does not need US6
- **US4 (P2)**: After Foundational. T104 and T113 extend US1 files (entry views and Time tab), so do them after US1
- **US5 (P2)**: After Foundational. Money columns use `rates.py` from US4 (T101); without US4, reports run with hours columns only
- **US6 (P2)**: Needs US3 (approved weeks) and US4 (rates)
- **US7 (P3)**: After Foundational. T159 extends the US2 grid; conversion uses the foundational entry service
- **US8 (P3)**: After Foundational. Settings models and lazy getters already exist (T009, T018), so the other stories work with defaults until US8 ships

### Within Each User Story

- Tests are written first and must fail before implementation
- Service layer (`plane/utils/time_tracking/*`) before serializers, serializers before views, views before URL registration
- Client service before store, store before components, components before routes
- i18n keys for the story last

### Parallel Opportunities

- Setup: T002, T003, T004 together after T001 (or alongside it)
- Foundational: T006, T007 together; T017, T018 together; T026–T029 together after the migration; T030–T033 (frontend) in parallel with all backend foundational work
- Model tasks T009–T014 edit the same file and run in sequence
- In each story, all test tasks marked [P] run together, and the client service task ([P]) runs alongside backend work
- After Foundational, US1, US2, US7 (backend), and US8 can be worked on in parallel by different developers; US4 and US5 can start in parallel and meet at T119

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for timer start/stop in apps/api/plane/tests/unit/utils/time_tracking/test_timer.py"
Task: "Contract tests for US1 scenarios 4–9 in apps/api/plane/tests/contract/app/test_time_tracking_entries_app.py"
Task: "Contract tests for timer in apps/api/plane/tests/contract/app/test_time_tracking_timer_app.py"
Task: "Contract tests for API v1 in apps/api/plane/tests/contract/api/test_time_entry_api.py"
Task: "Vitest tests in packages/services/src/time-tracking/time-entry.service.test.ts"

# Backend and frontend in parallel once tests exist:
Task: "Public API serializers in apps/api/plane/api/serializers/time_entry.py"
Task: "TimeEntryService and TimerService in packages/services/src/time-tracking/"
Task: "TimeEntryStore in apps/web/store/time-tracking/time-entry.store.ts"
Task: "TimerStore in apps/web/store/time-tracking/timer.store.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Routing unit tests in apps/api/plane/tests/unit/utils/time_tracking/test_approval.py"
Task: "Approval contract tests in apps/api/plane/tests/contract/app/test_time_tracking_approval_app.py"
Task: "Concurrency test in apps/api/plane/tests/contract/app/test_time_tracking_concurrency_app.py"
Task: "Deletion guard tests in apps/api/plane/tests/contract/{app,api}/test_time_tracking_deletion_guard_*.py"

Task: "guards.py in apps/api/plane/utils/time_tracking/guards.py"
Task: "Notification task in apps/api/plane/bgtasks/time_tracking_notification_task.py"
Task: "Email templates in apps/api/templates/emails/time_tracking/"
```

## Parallel Example: User Story 7

```bash
Task: "ICS fixtures in apps/api/plane/tests/unit/utils/time_tracking/fixtures/"
Task: "Fetcher tests in apps/api/plane/tests/unit/bg_tasks/test_time_tracking_calendar_fetch.py"
Task: "Parser tests in apps/api/plane/tests/unit/utils/time_tracking/test_calendar.py"
Task: "Calendar contract tests in apps/api/plane/tests/contract/app/test_time_tracking_calendar_app.py"
```

---

## Implementation Strategy

### MVP First (P1 stories)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1 → **STOP and VALIDATE** with quickstart.md Q1–Q5. This is the smallest shippable increment (time logging on work items)
4. Complete Phase 4 (US2) and Phase 5 (US3) → validate Q6–Q10. Together US1–US3 are the plan's MVP (log → timesheet → approve → lock)
5. Deploy/demo behind `IS_TIME_TRACKING_ENABLED`

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → test on its own → demo (first increment)
3. US2 → US3 → test → demo (P1 MVP)
4. US4 → US5 → US6 → test → demo (finance: rates, reports, exports)
5. US7 and US8 → test → demo (calendar and settings UI)
6. Polish: permission audit, flag UI, translations, perf check

### Parallel Team Strategy

1. The team completes Setup + Foundational together (backend models/service layer and frontend types/utils in parallel)
2. Then:
   - Developer A: US1 → US4 (entry views, then money on the same views)
   - Developer B: US2 → US3 (grid, then approval on the same timesheet files)
   - Developer C: US8 → US7 (settings, then calendar)
   - Developer D: US5, then US6 once US3 and US4 land
3. Polish together

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a user story for traceability
- Each user story can be completed and tested on its own
- Verify tests fail before implementing
- Commit after each task or logical group; open PRs against `preview`
- Stop at any checkpoint to validate a story on its own
- Never write `TimeEntry` outside `apps/api/plane/utils/time_tracking/entries.py`; never put money in activity, notifications or non-money serializers
- **Decisions recorded while generating tasks** (no one was available to ask):
  - Tests are included because `AGENTS.md` and plan.md gate G6 require unit tests for all features, although the spec does not request TDD
  - All models and the single migration are in Foundational (plan.md asks for one `db` migration), not split per story
  - Lazy settings getters live in a new `apps/api/plane/utils/time_tracking/time_settings.py` (not in plan.md's file list)
  - Shared client types are created in Foundational; each story adds its own service, store and components
  - Entry values on the Time tab (US1 scenario 8, billing-manager half) are delivered in US4 (T104, T113), because valuation needs the rate card; US1 covers the "hours only" half
