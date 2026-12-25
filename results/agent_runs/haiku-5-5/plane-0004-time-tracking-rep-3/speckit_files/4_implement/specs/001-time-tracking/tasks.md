# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: `plan.md` (required), `spec.md` (required, user stories), `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: Included. The spec does not ask for them, but `AGENTS.md` requires unit tests for every feature and `plan.md` (Constitution Check table) makes unit and contract tests a gate. See "Decisions Recorded" at the end.

**Organization**: Tasks are grouped by user story (spec priority order) so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US9). Setup, Foundational and Polish tasks carry no story label
- Every description names the exact file path(s)
- Constrained fields carry a citation in the form `(data-model.md: Entity.field)`. Field constraints are not restated

## Path Conventions

- Backend: `apps/api/plane/...` (Django, DRF, Celery). Service layer: `apps/api/plane/utils/time_tracking/`
- Frontend: `apps/web/...` (React Router, MobX). Feature stores: `apps/web/store/time-tracking/`
- Shared packages: `packages/types`, `packages/constants`, `packages/i18n`
- Tests: `apps/api/plane/tests/unit/time_tracking/`, `apps/api/plane/tests/contract/app/`, `apps/api/plane/tests/contract/api/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, package skeletons and empty module shells so later phases have fixed locations

- [X] T001 Add the ICS parser dependency with `cd apps/api && uv add icalendar`; add `recurring-ical-events` only if `icalendar` cannot expand RRULE with EXDATE and RECURRENCE-ID (research R-4). Commit `apps/api/pyproject.toml` and `apps/api/uv.lock`. Do not change the uv `required-version` (plan D-10: acceptance pending review)
- [X] T002 [P] Create backend service package skeletons with COPYRIGHT headers in `apps/api/plane/utils/time_tracking/__init__.py` and `apps/api/plane/utils/time_tracking/calendar/__init__.py`
- [X] T003 [P] Create app-side skeletons in `apps/api/plane/app/views/time_tracking/__init__.py`, `apps/api/plane/app/serializers/time_tracking.py` and `apps/api/plane/app/urls/time_tracking.py` (empty `urlpatterns`)
- [X] T004 [P] Create public API skeletons in `apps/api/plane/api/views/time_tracking.py`, `apps/api/plane/api/serializers/time_tracking.py` and `apps/api/plane/api/urls/time_tracking.py` (empty `urlpatterns`)
- [X] T005 [P] Create frontend and shared skeletons: folders `apps/web/store/time-tracking/`, `apps/web/components/time-tracking/`, `apps/web/helpers/time-tracking/`; files `packages/types/src/time-tracking/index.ts` and `packages/constants/src/time-tracking.ts`
- [X] T006 [P] Create the English namespace file `packages/i18n/src/locales/en/time-tracking.json` with `{}` and register the namespace wherever the other namespaces are registered in `packages/i18n/src/`. Other locales are added in Phase 12 (T150)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, flag, error types, the shared service rules (lock gate, money visibility, permissions, durations, weeks) and the activity writer. No user story starts before this phase is complete

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model and migration

- [X] T007 Create worklog models in `apps/api/plane/db/models/time_tracking.py`: `TimeEntry` (base `ProjectBaseModel`; `timesheet` FK may be a string reference because `Timesheet` is defined in T008; indexes per data-model.md (workspace, entry_date, approval_status), (project, entry_date), (user, entry_date), (issue), (timesheet)) and `RunningTimer`. Constrained fields: (data-model.md: `TimeEntry.duration_minutes`, `TimeEntry.description`, `TimeEntry.source`, `TimeEntry.approval_status`, `RunningTimer.user`)
- [X] T008 Add `Timesheet`, `TimesheetRow` and `TimesheetActivity` to `apps/api/plane/db/models/time_tracking.py`. Constrained fields: (data-model.md: `Timesheet.week_start`, `Timesheet.status`, `Timesheet.rejection_reason`, `TimesheetRow.timesheet` + `TimesheetRow.issue` as a unique pair, `TimesheetActivity.verb`)
- [X] T009 Add `CalendarFeed` and `CalendarSuggestion` to `apps/api/plane/db/models/time_tracking.py`. Constrained fields: (data-model.md: `CalendarFeed.encrypted_address`, `CalendarFeed.host`, `CalendarFeed.last_error_excerpt`, `CalendarFeed.consecutive_failures`, `CalendarFeed.is_paused`, `CalendarSuggestion.event_uid`, `CalendarSuggestion.occurrence_key`, `CalendarSuggestion.title`, `CalendarSuggestion.converted_entry`)
- [X] T010 Add `RateCard` and `BillingManagerGrant` to `apps/api/plane/db/models/time_tracking.py`. Constrained fields: (data-model.md: `RateCard.amount`, `RateCard.currency`, `RateCard.kind`, `RateCard.effective_from`, `BillingManagerGrant.member`)
- [X] T011 Add `TimeReport`, `TimeExport`, `TimeExportWeek` and `WorkspaceTimeTrackingSettings` to `apps/api/plane/db/models/time_tracking.py`. Constrained fields: (data-model.md: `TimeReport.name`, `TimeReport.kind`, `TimeReport.share_token`, `TimeExport.kind`, `TimeExport.format`, `TimeExport.status`, `TimeExport.marked_sent_at`, `WorkspaceTimeTrackingSettings.rounding_minutes`, `WorkspaceTimeTrackingSettings.default_approver`, `WorkspaceTimeTrackingSettings.calendar_allowed_hosts`)
- [X] T012 Edit `apps/api/plane/db/models/project.py` to add `client_name` and `billable_by_default` to `Project`. Constrained fields: (data-model.md: `Project.client_name`, `Project.billable_by_default`)
- [X] T013 Export every new model from `apps/api/plane/db/models/__init__.py`
- [X] T014 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n time_tracking`. This writes `apps/api/plane/db/migrations/0126_time_tracking.py` and rewrites `apps/api/migrations_lockfile.txt`. Commit both. Do not hand-edit either file. Confirm `uv run python manage.py makemigrations --check --dry-run` is clean

### Flag, errors and shared rules

- [X] T015 Add the instance flag `TIME_TRACKING_ENABLED` in `apps/api/plane/utils/instance_config_variables/core.py`, env-driven, default `"0"` (plan D-16; flagged REVIEW)
- [X] T016 [P] Expose the flag to the web app through the existing instance configuration response read by `apps/web/store/instance.store.ts` (find the endpoint that serves instance config under `apps/api/plane/`); add one boolean `time_tracking_enabled`
- [X] T017 [P] Create `apps/api/plane/app/permissions/time_tracking.py` with a `TimeTrackingEnabled` permission that raises `Http404` (not 403) on every time-tracking route when the flag is off (spec US9 scenario 7)
- [X] T018 [P] Create `apps/api/plane/utils/time_tracking/errors.py` with one typed exception per code in `contracts/errors-and-visibility.md` (`WEEK_LOCKED`, `TIME_TRACKING_DISABLED`, `DURATION_INVALID`, `DURATION_TOO_LONG`, `NOTHING_RUNNING`, `NOT_A_WEEK_START`, `INVALID_STATE`, `REASON_REQUIRED`, `ROW_HAS_TIME`, `EXPORT_SENT`, `ALREADY_SENT`, `RATE_EXISTS`, `SUGGESTIONS_DISABLED`, `INVALID_ADDRESS`, `BLOCKED_HOST`, `SYNC_TOO_SOON`, `INVALID_HOST_ENTRY`, `ENCRYPTION_FAILED`, `PERMISSION_DENIED`, `NOT_FOUND`). Each carries its HTTP status and the message text from the contract. Also add `INVALID_EXPORT_FORMAT` (422) for an xero_csv request on a payout export, and add that row to the table in `specs/001-time-tracking/contracts/errors-and-visibility.md`
- [X] T019 [P] Create `apps/api/plane/app/views/time_tracking/base.py`: a base view mixin and helper that maps the typed errors to `{"error": {"code", "message", "details"}}`, and logs unexpected exceptions with `log_exception` returning a generic 500 (contracts/errors-and-visibility.md)
- [X] T020 [P] Create `apps/api/plane/utils/time_tracking/durations.py`: parse `1h 30m`, `1h`, `90m` and `1.5` (hours) into whole minutes; raise `DURATION_INVALID` for zero, negative or unreadable input and `DURATION_TOO_LONG` above 1440; apply the rounding step with round-up (1, 5, 6 or 15 minutes). Constrained fields: (data-model.md: `TimeEntry.duration_minutes`)
- [X] T021 [P] Create `apps/api/plane/utils/time_tracking/weeks.py`: `week_for(entry_date, user)` returns the ISO Monday in `User.user_timezone`; `get_or_create_timesheet(user, workspace, entry_date)` creates a draft week on demand; `get_or_create_current_open_week(user, workspace)` for timer stops. Constrained fields: (data-model.md: `Timesheet.week_start`)
- [X] T022 [P] Create `apps/api/plane/utils/time_tracking/visibility.py` with `MONEY_FIELDS` (`bill_rate`, `cost_rate`, `value`, `cost`, `margin`), `can_see_money(user, workspace)` (workspace admin, or active `BillingManagerGrant`) and `strip_money(payload)`
- [X] T023 [P] Create `apps/api/plane/utils/time_tracking/permissions.py` with `can_log_time(user, issue)` (project member or guest of the work item's project, for themselves; project admin for anyone in the project; project must have time tracking on), `can_edit_entry(user, entry)`, `is_workspace_admin`, `is_billing_manager` and `can_view_timesheet(user, owner, week)` (owner, workspace admin, billing manager, that week's approver)
- [X] T024 Create `apps/api/plane/utils/time_tracking/locking.py` with `assert_week_editable(entry_or_week)`. It raises `WeekLockedError` when the `Timesheet.status` is `approved`. This is the single lock gate for every write path (research R-3). Depends on T018 and T007–T008
- [X] T025 [P] Create `apps/api/plane/utils/time_tracking/activity.py`: money-free writers for `IssueActivity` rows (`field="time_entry"`, research R-13, plan D-18) and for `TimesheetActivity` rows. The payload is an allow-list with no money keys. Constrained fields: (data-model.md: `TimesheetActivity.verb`, `TimesheetActivity.payload`)
- [X] T026 [P] Add factories in `apps/api/plane/tests/factories.py` for `Timesheet`, `TimeEntry`, `RunningTimer`, `RateCard`, `BillingManagerGrant`, `CalendarFeed`, `CalendarSuggestion`, `TimeReport`, `TimeExport` and `WorkspaceTimeTrackingSettings`
- [X] T027 Register the time-tracking URL modules in `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/api/urls/__init__.py`, with the permission class from T017 applied

### Frontend and shared foundations

- [X] T028 Write the shared TypeScript types in `packages/types/src/time-tracking/index.ts` (entries, timesheets, rows, timer, calendar, rates, reports, exports). Member-facing types have no money fields. Money fields exist only in a separate `RateViewer*` type. Runs after T005
- [X] T029 [P] Write constants in `packages/constants/src/time-tracking.ts`: rounding options (1, 5, 6, 15), entry source enum, approval status enum, week status enum, and the error code list mirroring `errors-and-visibility.md`
- [X] T030 [P] Write `apps/web/helpers/time-tracking/feature.ts` (reads the flag from T016) and `apps/web/helpers/time-tracking/money-visibility.ts` (display gating only; the server stays authoritative)
- [X] T031 Create `apps/web/store/time-tracking/index.ts` as a barrel and register the time-tracking root store in `apps/web/store/root.store.ts`. Runs after T005

**Checkpoint**: Foundation ready. Migration applies, flag gates routes, lock gate and money rules exist. User stories can start.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: A member logs time on a work item by hand (duration text, date, description, billable flag). The Time tab lists entries and totals. Public API parity for external timers.

**Independent Test**: In a project with time tracking on, add a manual entry of "1h 30m" for a past date. Confirm it appears on the work item's Time tab and the totals update. Confirm the same entry is refused when the project has time tracking off. No timer, timesheet or approval is needed.

### Tests for User Story 1 ⚠️

> Write these first. They must fail before the implementation tasks below are done.

- [X] T032 [P] [US1] Unit tests for duration parsing in `apps/api/plane/tests/unit/time_tracking/test_durations.py`: `1h 30m`, `1.5`, `90m` accepted; `0`, `-5`, `soon` refused with `DURATION_INVALID`; 1440 accepted; 1441 refused with `DURATION_TOO_LONG`; rounding up to 5, 6 and 15 (data-model.md: `TimeEntry.duration_minutes`)
- [X] T033 [P] [US1] Unit tests for entries in `apps/api/plane/tests/unit/time_tracking/test_entries.py`: `is_billable` defaults from `Project.billable_by_default`; description longer than 2000 characters refused (data-model.md: `TimeEntry.description`); a member cannot log as someone else; a project admin can; an approved week refuses edit and delete with `WEEK_LOCKED`; an activity row is written with no money keys
- [X] T034 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_entries.py`: list, create, patch and delete; the member response has no money keys; `TIME_TRACKING_DISABLED` (409) and `WEEK_LOCKED` (409) shapes; 404 when the flag is off
- [X] T035 [P] [US1] Contract tests for public API parity in `apps/api/plane/tests/contract/api/test_time_tracking_entries.py`: same response as in-app except `source` is `api`; no money keys; same error shapes

### Implementation for User Story 1

- [X] T036 [US1] Implement `apps/api/plane/utils/time_tracking/entries.py`: create, update and delete via `durations.py`; rounding from `WorkspaceTimeTrackingSettings.rounding_minutes`; `TimeEntry.timesheet` via `weeks.get_or_create_timesheet`; `assert_week_editable` before every write; `TIME_TRACKING_DISABLED` when the project flag is off (archived and closed items still accept time, FR-003); `is_billable` default from `Project.billable_by_default`; `TimeEntry.approval_status` mirrors the week; activity via `activity.py`. Constrained fields: (data-model.md: `TimeEntry.description`, `TimeEntry.source`, `TimeEntry.approval_status`)
- [X] T037 [US1] Add `TimeEntrySerializer` to `apps/api/plane/app/serializers/time_tracking.py`: `id`, `user` (`id`, `display_name`, `avatar_url`), `entry_date`, `duration_minutes`, `description`, `is_billable`, `source`, `approval_status`. No money keys (the `value` key is added in T118)
- [X] T038 [US1] Implement `apps/api/plane/app/views/time_tracking/entry.py`: list (newest first, cursor pagination, `totals` with logged and billable minutes; `estimate_minutes` and `remaining_minutes` only where the project uses estimates), create (201), patch, delete (204) under `/api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/`. Read is allowed to anyone who can open the work item (FR-008)
- [X] T039 [US1] Register the entry routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T040 [US1] Implement public API entry endpoints in `apps/api/plane/api/views/time_tracking.py` and `apps/api/plane/api/serializers/time_tracking.py`, routed in `apps/api/plane/api/urls/time_tracking.py` under `/api/v1/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/`. POST forces `source=api`. Same service functions and API-token authentication (plan D-19)
- [X] T041 [US1] Create the entries store `apps/web/store/time-tracking/time-entry.store.ts`: fetch, create, edit, delete and totals for one work item
- [X] T042 [US1] Store test in `apps/web/store/time-tracking/time-entry.store.test.ts` (the package's Vitest runner)
- [X] T043 [US1] Build the Time tab components in `apps/web/components/time-tracking/work-item-time-tab/`: `index.tsx`, `log-time-form.tsx` (accepts `1h 30m`, `1.5`, `90m`; date; description; billable), `entries-list.tsx` (avatar, date, duration, description, billable flag, no value), `totals-bar.tsx` (estimate and remaining only where the project uses estimates)
- [X] T044 [US1] Register the Time tab in the work-item detail tabs (find the existing tab definitions under `apps/web/components/issues/` for both peek and full-page views). Show it when the instance flag is on. When the project has time tracking off, show entries read-only and hide the log form
- [X] T045 [US1] Add the `time_entry` activity label in `apps/web/components/common/activity/helper.tsx`
- [X] T046 [US1] Add English strings for the Time tab and log form to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: User Story 1 works on its own: manual entries, totals, visibility, public API parity.

---

## Phase 4: User Story 5 - Running timer across the workspace (Priority: P1 companion)

**Goal**: A server-held running timer, one per person, visible in the workspace header and browser tab, and stoppable from any device. First stop wins.

**Independent Test**: Start a timer in one browser, open the workspace in a second browser and confirm the header shows it. Stop it in the second browser and confirm one entry is saved. Stop it again in the first browser and confirm "nothing was running" with no second entry.

### Tests for User Story 5 ⚠️

- [X] T047 [P] [US5] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_timer.py`: starting on B stops and saves A in one transaction; one `RunningTimer` per user (data-model.md: `RunningTimer.user`); a second stop returns `NOTHING_RUNNING` with no entry; a stop into an approved week keeps the time as a draft in the current open week with `kept_as_draft: true` and removes the timer row; `billable_by_default` applied
- [X] T048 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_timer.py`: read own timer; start and stop; no `user_id` parameter; `TIME_TRACKING_DISABLED` on start; `PERMISSION_DENIED` when the person cannot log there
- [X] T049 [P] [US5] Public API timer parity test in `apps/api/plane/tests/contract/api/test_time_tracking_timer.py`

### Implementation for User Story 5

- [X] T050 [US5] Implement `apps/api/plane/utils/time_tracking/timer.py`: start and stop under `select_for_update` on the person's `RunningTimer` row; stop computes rounded minutes, saves a `TimeEntry` with `source=timer` and deletes the row. An approved target week becomes a draft in `get_or_create_current_open_week`. Constrained fields: (data-model.md: `RunningTimer.user`, `TimeEntry.source`)
- [X] T051 [US5] Implement `apps/api/plane/app/views/time_tracking/timer.py`: `GET /api/workspaces/{slug}/time-tracking/timer/`, `POST .../timer/start/`, `POST .../timer/stop/`; routed in `apps/api/plane/app/urls/time_tracking.py`
- [X] T052 [US5] Add public API `start` and `stop` in `apps/api/plane/api/views/time_tracking.py`, with routes in `apps/api/plane/api/urls/time_tracking.py`
- [X] T053 [US5] Create `apps/web/store/time-tracking/timer.store.ts`: running timer state, elapsed time from `started_at`, refresh on an interval and on window focus, start and stop actions, and the page `document.title` update while a timer runs
- [X] T054 [US5] Store test in `apps/web/store/time-tracking/timer.store.test.ts`
- [X] T055 [US5] Build the header chip in `apps/web/components/time-tracking/header-timer/` (work-item identifier and elapsed time) and mount it in the workspace header component (locate it under `apps/web/components/` or `apps/web/app/(all)/[workspaceSlug]/`)
- [X] T056 [US5] Add Start timer and a stop form (duration editable, saved with PATCH) to the Time tab in `apps/web/components/time-tracking/work-item-time-tab/`

**Checkpoint**: Timer works across devices. Stop into an approved week is refused and kept as a draft.

---

## Phase 5: User Story 2 - Weekly timesheet grid across projects (Priority: P2)

**Goal**: One weekly grid across all projects: rows are work items, columns Monday to Sunday, cells are minutes. Rows can be added by typing, a link, an identifier or an ID. Rows persist with zero hours. CSV import.

**Independent Test**: Open this week's timesheet. Add a row by pasting a work-item link. Type 2 hours into one cell, reload and confirm it persists. Log a timer entry on an item in another project and confirm it appears in the grid with no further action.

### Tests for User Story 2 ⚠️

- [X] T057 [P] [US2] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_timesheets.py`: a cell save creates, updates, or deletes at zero for the single (user, item, day) entry; two simultaneous saves produce one entry (last save wins); a row with zero hours persists; row add resolves link, `PROJ-123` and UUID; a refused reference returns `NOT_FOUND` with no details (FR-056); `NOT_A_WEEK_START` for a non-Monday; `WEEK_LOCKED` on an approved week (data-model.md: `TimesheetRow.timesheet`, `TimesheetRow.issue`)
- [X] T058 [P] [US2] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_work_item_suggestions.py`: items from the last 30 days where the person is assignee, creator, commenter or time logger (FR-015); items in projects the person cannot access are never returned
- [X] T059 [P] [US2] Unit tests for CSV import in `apps/api/plane/tests/unit/time_tracking/test_csv_import.py`: one bad line does not stop the others; each line uses the same resolver and lock rule
- [X] T060 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_timesheets.py`: GET week creates a draft and sets `last_opened_at`; response has no money keys; add row, remove row (`ROW_HAS_TIME`), save cell, import shape

### Implementation for User Story 2

- [X] T061 [US2] Implement `apps/api/plane/utils/time_tracking/timesheets.py`: `get_week` (creates a draft, sets `last_opened_at`); `resolve_work_item_reference` (the one resolver shared with the public API and CSV import); `add_row` (returns identifier, title, state, priority and project); `remove_row`; `save_cell` (`TimeEntry` with `source=timesheet`, locked with `select_for_update`); `work_item_suggestions`. Every write calls `assert_week_editable`. Constrained fields: (data-model.md: `TimesheetRow.timesheet`, `TimesheetRow.issue`, `TimeEntry.source`)
- [X] T062 [US2] Implement `import_csv(week, file)` in `apps/api/plane/utils/time_tracking/timesheets.py` with per-line results (columns `reference,date,minutes`, FR-017)
- [X] T063 [US2] Add `TimesheetSerializer` and `TimesheetRowSerializer` to `apps/api/plane/app/serializers/time_tracking.py` (no money keys; `days` in minutes)
- [X] T064 [US2] Implement `apps/api/plane/app/views/time_tracking/timesheet.py`: GET week, POST rows, DELETE rows, PUT cells, POST import, GET work-item-suggestions; routed in `apps/api/plane/app/urls/time_tracking.py`
- [X] T065 [US2] Create `apps/web/store/time-tracking/timesheet.store.ts`: week fetch, debounced cell saves, row add, row remove, CSV import
- [X] T066 [US2] Store test in `apps/web/store/time-tracking/timesheet.store.test.ts`
- [X] T067 [US2] Build the grid in `apps/web/components/time-tracking/timesheet-grid/`: `index.tsx`, `row-picker.tsx` (suggestions while typing; accepts link, identifier or ID), `cell.tsx`, `week-totals.tsx`
- [X] T068 [US2] Create the route `apps/web/app/(all)/[workspaceSlug]/time-tracking/timesheet/page.tsx` (reads `?week=` and defaults to the current week)
- [X] T069 [US2] Add English strings for the grid to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Timesheet grid works on its own. Timer and manual entries appear in the cells.

---

## Phase 6: User Story 3 - Submit and approve a week (Priority: P3)

**Goal**: Submit a week; it is routed to one approver. The approver approves, rejects with a reason, or approves several at once. Approved weeks are locked. Admins may reopen. Deleting a work item with approved time is refused.

**Independent Test**: Log time in two projects for one week and submit. Confirm "Goes to:" names the lead of the project with the most time. Approve as that approver and confirm entries can no longer be edited.

### Tests for User Story 3 ⚠️

- [X] T070 [P] [US3] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_approval_routing.py`: highest-minutes project's lead; tie goes to the project of the most recent entry; no lead goes to the default approver; no default goes to `routed_to_admins`; re-submission after rejection recomputes; zero-hour submit allowed
- [X] T071 [P] [US3] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_approval_state.py`: draft → submitted → approved; reject without a reason refused with `REASON_REQUIRED`; reject returns to draft and keeps the reason (data-model.md: `Timesheet.rejection_reason`, `Timesheet.status`); approve sets all entries approved (invariant 1); approve-selected reports each failure separately; reopen is admin-only; reopen refused with `EXPORT_SENT` when a `TimeExport` with `marked_sent_at` covers the week
- [X] T072 [P] [US3] Lock coverage in `apps/api/plane/tests/unit/time_tracking/test_locking_paths.py`: every write path (entry create, edit, delete; cell; row add and remove; CSV import; timer stop; calendar convert; public API writes) calls `assert_week_editable` (research R-3)
- [X] T073 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_approvals.py`: approvals list cards grouped by project; approve, reject, approve-selected and reopen permissions and shapes
- [X] T074 [P] [US3] Work-item delete guard test in `apps/api/plane/tests/unit/time_tracking/test_issue_delete_guard.py`: deleting an item with an approved `TimeEntry` is refused for members and admins alike, with a message pointing to logged time (FR-038)

### Implementation for User Story 3

- [X] T075 [US3] Implement `apps/api/plane/utils/time_tracking/approval.py`: `route_approver` (research R-9); `submit` (draft → submitted); `approve`; `reject` (reason required); `approve_selected` (each week processed on its own); `reopen` (admin only; `EXPORT_SENT` check). Set `TimeEntry.approval_status` with the week. Constrained fields: (data-model.md: `Timesheet.status`, `Timesheet.rejection_reason`, `TimeEntry.approval_status`)
- [X] T076 [US3] Send approver notices from `approval.py` through the existing `Notification` model and the existing email notification task (plan D-15, research R-12). Content has no money
- [X] T077 [US3] Edit `apps/api/plane/app/views/issue/base.py` to refuse work-item delete when an approved `TimeEntry` exists (FR-038). Constrained fields: (data-model.md: `TimeEntry.approval_status`)
- [X] T078 [US3] Implement `apps/api/plane/app/views/time_tracking/approval.py`: submit, approve, reject, reopen, approve-selected and the approvals list (one card per week: person, total, billable, entries grouped by project); routed in `apps/api/plane/app/urls/time_tracking.py`
- [X] T079 [US3] Add the approval card serializer to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T080 [US3] Create `apps/web/store/time-tracking/approval.store.ts`
- [X] T081 [US3] Store test in `apps/web/store/time-tracking/approval.store.test.ts`
- [X] T082 [US3] Add the "Goes to: [name]" line, Submit, submitted banner and rejection reason to `apps/web/components/time-tracking/timesheet-grid/` (new `submit-bar.tsx`)
- [X] T083 [US3] Build `apps/web/components/time-tracking/approvals/` (week card, Approve, Approve selected, and a Reject dialog that requires a reason)
- [X] T084 [US3] Create the route `apps/web/app/(all)/[workspaceSlug]/time-tracking/approvals/page.tsx`
- [X] T085 [US3] Add English strings for approvals to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Submit, approve, reject and reopen work. Approved weeks cannot change except by admin reopen.

---

## Phase 7: User Story 4 - Calendar suggestions (Priority: P4)

**Goal**: A person pastes a read-only ICS address. Meetings in the current and previous week become suggestions, pre-filled from identifiers, and convert into entries in one click. Feed reads are SSRF-safe and rate-limited. Failures are shown plainly. The feed pauses after 10 failures.

**Independent Test**: Paste a valid ICS address with a meeting titled "Sync KF-142" this week. Confirm a suggestion appears pre-filled with KF-142 and converts into an entry on that day. Paste an invalid address and confirm the panel shows the HTTP status and the start of the response.

### Tests for User Story 4 ⚠️

- [X] T086 [P] [US4] Unit tests for the parser in `apps/api/plane/tests/unit/time_tracking/calendar/test_ics.py`: all-day and `TRANSP:TRANSPARENT` dropped; each RECURRENCE-ID occurrence keyed separately (data-model.md: `CalendarSuggestion.occurrence_key`); cancelled occurrence sets `is_cancelled`; a midnight-spanning event placed on its start day with duration capped to the visible week; identifier pre-fill from title or description
- [X] T087 [P] [US4] Unit tests for fetch in `apps/api/plane/tests/unit/time_tracking/calendar/test_fetch.py`: private host refused with `BLOCKED_HOST` unless listed in `WorkspaceTimeTrackingSettings.calendar_allowed_hosts`; five-redirect cap; 20-second and 5 MB limits with `error_type="too_large"`; failure stores status or error type, time and at most 2 KB of excerpt (data-model.md: `CalendarFeed.last_error_excerpt`). Mock `pinned_fetch_following_redirects`
- [X] T088 [P] [US4] Unit tests for the feed in `apps/api/plane/tests/unit/time_tracking/calendar/test_feed.py`: address never returned in full; an encryption failure raises `ENCRYPTION_FAILED` and stores nothing (research R-6); `SYNC_TOO_SOON` inside 60 seconds (data-model.md: `CalendarFeed.last_attempt_at`); disconnect removes unconverted suggestions; replacing the address removes them too; `SUGGESTIONS_DISABLED`; `INVALID_ADDRESS` for non-https
- [X] T089 [P] [US4] Unit tests in `apps/api/plane/tests/unit/time_tracking/calendar/test_feed_failures.py`: tenth consecutive failure sets `is_paused` and notifies; success resets `consecutive_failures` (data-model.md: `CalendarFeed.consecutive_failures`, `CalendarFeed.is_paused`)
- [X] T090 [P] [US4] Unit tests for conversion in `apps/api/plane/tests/unit/time_tracking/calendar/test_convert.py`: creates `TimeEntry` with `source=calendar`; sets `converted_entry`; converted suggestions are no longer offered; `WEEK_LOCKED` on an approved week; a suggestion without an item needs `issue_id`
- [X] T091 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_calendar.py`: panel state shape (no full address); connect; sync; disconnect (204); suggestions list; convert (201); dismiss

### Implementation for User Story 4

- [X] T092 [US4] Implement `apps/api/plane/utils/time_tracking/calendar/feed.py`: connect and disconnect; https only (http only when the host is allow-listed); host extraction; a strict Fernet wrapper that raises on failure (research R-6, reusing the key derivation in `apps/api/plane/license/utils/encryption.py`). Constrained fields: (data-model.md: `CalendarFeed.encrypted_address`, `CalendarFeed.host`)
- [X] T093 [US4] Implement `apps/api/plane/utils/time_tracking/calendar/fetch.py`: `pinned_fetch_following_redirects` (`apps/api/plane/utils/url_security.py`) with `allowed_hosts` and `allowed_ips` split from `calendar_allowed_hosts`; `read_capped_body` with 5 MB and 20 s; stores failure fields and the first 2 KB of excerpt. Constrained fields: (data-model.md: `CalendarFeed.last_error_excerpt`, `WorkspaceTimeTrackingSettings.calendar_allowed_hosts`)
- [X] T094 [P] [US4] Implement `apps/api/plane/utils/time_tracking/calendar/ics.py`: parse VEVENT with `icalendar` (plus `recurring-ical-events` if T001 added it); drop all-day and transparent events; key occurrences by RECURRENCE-ID or start. Constrained fields: (data-model.md: `CalendarSuggestion.event_uid`, `CalendarSuggestion.occurrence_key`, `CalendarSuggestion.title`)
- [X] T095 [US4] Implement `apps/api/plane/utils/time_tracking/calendar/suggestions.py`: build for the current and previous week; upsert on (feed, event_uid, occurrence_key); `entry_date` is the start day in the person's timezone; identifier pre-fill only for items the person can see (FR-023); `convert` creates the entry; `dismiss`. Constrained fields: (data-model.md: `CalendarSuggestion.converted_entry`, `CalendarSuggestion.duration_minutes`)
- [X] T096 [US4] Create `apps/api/plane/bgtasks/time_tracking_calendar_task.py`: read feeds whose owner opened the timesheet in the last 7 days (`Timesheet.last_opened_at`); update `last_*` fields; count failures; pause at 10 and notify in app and by email (FR-025). Constrained fields: (data-model.md: `CalendarFeed.consecutive_failures`, `CalendarFeed.is_paused`, `Timesheet.last_opened_at`)
- [X] T097 [US4] Edit `apps/api/plane/celery.py` to add a 15-minute beat entry for the calendar task
- [X] T098 [US4] Implement `apps/api/plane/app/views/time_tracking/calendar.py`: panel state, PUT connect, POST sync (429 `SYNC_TOO_SOON`), DELETE disconnect (204), suggestions list (`week_start` query), convert (201), dismiss (204). Routed in `apps/api/plane/app/urls/time_tracking.py`. Dismiss is an addition beyond the contract, so list it in `contracts/calendar.md`
- [X] T099 [US4] Add the calendar panel and suggestion serializers to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T100 [US4] Create `apps/web/store/time-tracking/calendar.store.ts`
- [X] T101 [US4] Store test in `apps/web/store/time-tracking/calendar.store.test.ts`
- [X] T102 [US4] Build `apps/web/components/time-tracking/calendar-panel/` (connect form, Last synced, last error with status and excerpt, Sync now, Disconnect with confirm, suggestion list with convert; host only)
- [X] T103 [US4] Mount the calendar panel on `apps/web/app/(all)/[workspaceSlug]/time-tracking/timesheet/page.tsx`
- [X] T104 [US4] Add English strings for the calendar panel to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Calendar suggestions work. Private hosts are refused unless listed. Failures are visible.

---

## Phase 8: User Story 6 - Rate card and privacy of money (Priority: P5)

**Goal**: Billing managers and admins keep a rate card (default bill and cost per person, project bill overrides, effective-from dates). Entries are valued at the rate in effect on their date. Money is absent for everyone else.

**Independent Test**: Set a bill rate effective from the 1st of a month. Log billable time before and after a later rate change and confirm each entry uses the rate in effect on its date. Confirm a regular member sees hours but no value, cost or rate anywhere.

### Tests for User Story 6 ⚠️

- [X] T105 [P] [US6] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_rates.py`: the effective-date lookup; a project override beats the default; no applicable rate gives null; cost uses the default cost rate; currency carried through (data-model.md: `RateCard.effective_from`, `RateCard.currency`)
- [X] T106 [P] [US6] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_visibility.py`: `can_see_money` for admin, billing manager, member and guest; `strip_money` removes every `MONEY_FIELDS` key; activity payloads contain no money
- [X] T107 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_rates.py`: members get 403 with no figures on the rate card; grants are admin-only; `RATE_EXISTS` (409); the Time tab `value` key appears only for rate viewers
- [X] T108 [P] [US6] Helper test in `apps/web/helpers/time-tracking/money-visibility.test.ts`

### Implementation for User Story 6

- [X] T109 [US6] Implement `apps/api/plane/utils/time_tracking/rates.py`: lookup by the rules in `contracts/rates-reports-exports.md`; `value_entry` (billable only); `cost_entry`. Constrained fields: (data-model.md: `RateCard.amount`, `RateCard.kind`, `RateCard.effective_from`)
- [X] T110 [US6] Add `value` to entries in `apps/api/plane/utils/time_tracking/entries.py` and `apps/api/plane/app/serializers/time_tracking.py`, present only when `can_see_money` is true (absent key, not null, for others)
- [X] T111 [US6] Implement `apps/api/plane/app/views/time_tracking/rate.py`: rate card CRUD (rate viewers only; `RATE_EXISTS` on duplicate); billing-manager grant list, grant and revoke (admin only; revoke does not cancel a running export). Constrained fields: (data-model.md: `RateCard.user`, `RateCard.project`, `BillingManagerGrant.member`). Routed in `apps/api/plane/app/urls/time_tracking.py`
- [X] T112 [US6] Create `apps/web/store/time-tracking/rate-card.store.ts`, mounted only for rate viewers
- [X] T113 [US6] Build `apps/web/components/time-tracking/rate-card/` (rates per person, project overrides, grants for admins)
- [X] T114 [US6] Create the route `apps/web/app/(all)/[workspaceSlug]/time-tracking/rates/page.tsx` (non-viewers are redirected)
- [X] T115 [US6] Show the value column in `apps/web/components/time-tracking/work-item-time-tab/entries-list.tsx` only when the entry payload carries `value`
- [X] T116 [US6] Add English strings for the rate card to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Money is visible only to billing managers and admins across the Time tab and rate card.

---

## Phase 9: User Story 7 - Reports for leads and finance (Priority: P6)

**Goal**: Three built-in reports and custom reports (date range, grouping, filters). Saved reports are shared by link. Figures are reused for up to 10 minutes per viewer scope. Money appears only to rate viewers.

**Independent Test**: Log and approve time for three people across two projects. Open Utilization for the range and confirm hours match. Save it, open the link as another member and confirm identical figures, with no Cost or Margin shown.

### Tests for User Story 7 ⚠️

- [X] T117 [P] [US7] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_reports.py`: built-in aggregates; members see only their projects (FR-046); money keys absent for members; the cache key is the same for the same viewer scope and differs otherwise; reuse inside 10 minutes; `computed_at` returned
- [X] T118 [P] [US7] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_reports.py`: run; saved report CRUD; a share link opened by another member; key presence for money (absent for members)

### Implementation for User Story 7

- [X] T119 [US7] Implement `apps/api/plane/utils/time_tracking/reports.py`: aggregates grouped by project, person, client, week or label; built-in kinds with fixed grouping; project visibility applied before aggregation; cache in Redis under (definition hash, range, viewer scope = rate-viewer flag + sorted visible project ids) with 600 s TTL; `computed_at`. Constrained fields: (data-model.md: `TimeReport.kind`, `TimeReport.definition`)
- [X] T120 [US7] Add saved-report service functions to `apps/api/plane/utils/time_tracking/reports.py`: create, update, delete, and a `share_token` from `secrets.token_urlsafe`. Constrained fields: (data-model.md: `TimeReport.name`, `TimeReport.share_token`)
- [X] T121 [US7] Implement `apps/api/plane/app/views/time_tracking/report.py`: run; saved-report list (all members); create; get; patch and delete (creator or admin); share open by token. Routed in `apps/api/plane/app/urls/time_tracking.py`
- [X] T122 [US7] Add report serializers to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T123 [US7] Create `apps/web/store/time-tracking/report.store.ts`
- [X] T124 [US7] Store test in `apps/web/store/time-tracking/report.store.test.ts`
- [X] T125 [US7] Build `apps/web/components/time-tracking/reports/` (built-in tabs, custom builder with group-by and filters, figures with "computed at", saved list)
- [X] T126 [US7] Create routes `apps/web/app/(all)/[workspaceSlug]/time-tracking/reports/page.tsx`, `apps/web/app/(all)/[workspaceSlug]/time-tracking/reports/[reportId]/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/time-tracking/reports/share/[shareToken]/page.tsx`
- [X] T127 [US7] Add a Time section with saved reports to the workspace sidebar (locate the existing workspace navigation under `apps/web/components/`)
- [X] T128 [US7] Add English strings for reports to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Reports and shared links work. Members see no money.

---

## Phase 10: User Story 8 - Billing and payout exports (Priority: P7)

**Goal**: Rate viewers export approved billable time for a client or project and a month (CSV or Xero CSV), and approved hours per contractor by currency (payout). Exports run in the background and are emailed as a link. Marking as sent blocks reopening covered weeks.

**Independent Test**: With a month of approved billable time for one client, run a billing export. Confirm only approved billable entries appear with correct amounts. Run a payout export and confirm one file per currency. Mark the billing export as sent and confirm an admin cannot reopen one of its weeks.

### Tests for User Story 8 ⚠️

- [X] T129 [P] [US8] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_exports.py`: billing CSV holds only approved billable entries for the client and month, with exact columns; Xero layout; payout has one file per currency; submitted and draft time excluded (SC-006); the currency is stated
- [X] T130 [P] [US8] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_export_sent.py`: mark-as-sent once (`ALREADY_SENT`); covered weeks refuse reopen with `EXPORT_SENT` through `TimeExportWeek` (data-model.md: `TimeExport.marked_sent_at`)
- [X] T131 [P] [US8] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_exports.py`: members get 403; `xero_csv` only for billing (`INVALID_EXPORT_FORMAT`); request returns 202 with `status=queued`; list and detail; mark-sent shape

### Implementation for User Story 8

- [X] T132 [US8] Implement `apps/api/plane/utils/time_tracking/exports.py`: billing CSV, Xero CSV and payout CSV (one file per currency), with the exact columns in `contracts/rates-reports-exports.md`; amounts in the rate's currency; approved entries only, read live. Constrained fields: (data-model.md: `TimeExport.kind`, `TimeExport.format`, `TimeExport.period_month`, `Project.client_name`)
- [X] T133 [US8] Create `apps/api/plane/bgtasks/time_tracking_export_task.py`: status `queued` → `running` → `ready` or `failed`; build with `exports.py`; upload with the existing S3 helper used in `apps/api/plane/bgtasks/export_task.py`; write `TimeExportWeek` rows; email the requester a link with the existing email task; record `failure_reason` and `log_exception` on failure. Constrained fields: (data-model.md: `TimeExport.status`, `TimeExport.file_key`, `TimeExport.failure_reason`)
- [X] T134 [US8] Implement `apps/api/plane/app/views/time_tracking/export.py`: request (202, rate viewers only), list, detail with a short-lived download link when `ready`, mark-sent (once). Routed in `apps/api/plane/app/urls/time_tracking.py`. A revoked billing manager's running export still completes; new requests are refused
- [X] T135 [US8] Add export serializers to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T136 [US8] Create `apps/web/store/time-tracking/export.store.ts`
- [X] T137 [US8] Build `apps/web/components/time-tracking/exports/` (request form: kind, format, month, client or project; list with status; Mark as sent with confirm)
- [X] T138 [US8] Create the route `apps/web/app/(all)/[workspaceSlug]/time-tracking/exports/page.tsx`
- [X] T139 [US8] Add English strings for exports to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Exports produce correct files in the background. Sent exports protect their weeks.

---

## Phase 11: User Story 9 - Workspace and project settings (Priority: P8)

**Goal**: Workspace admins set the default approver, rounding, calendar suggestions, calendar servers and billing-manager grants. Project admins set time tracking on or off, client name and billable default. The instance flag hides everything.

**Independent Test**: As a workspace admin, set rounding to 15 minutes and log a 7-minute entry; confirm it is saved as 15. As a project admin, set "billable by default" off and start a timer; confirm the entry is non-billable.

### Tests for User Story 9 ⚠️

- [X] T140 [P] [US9] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_settings.py`: rounding values limited to 1, 5, 6, 15; calendar allow-list accepts hostnames and CIDR and refuses others with `INVALID_HOST_ENTRY`; `default_approver` must be a workspace member
- [X] T141 [P] [US9] Contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_settings.py`: settings GET and PATCH are admin-only; project fields returned with the project serializer; every time-tracking route returns 404 when the flag is off (parametrised)

### Implementation for User Story 9

- [X] T142 [US9] Implement `apps/api/plane/app/views/time_tracking/settings.py`: workspace settings GET and PATCH, admin only. Routed in `apps/api/plane/app/urls/time_tracking.py`. Constrained fields: (data-model.md: `WorkspaceTimeTrackingSettings.rounding_minutes`, `WorkspaceTimeTrackingSettings.calendar_suggestions_enabled`, `WorkspaceTimeTrackingSettings.default_approver`)
- [X] T143 [US9] Edit the project serializer (find `ProjectSerializer` under `apps/api/plane/app/serializers/`) to expose `client_name`, `billable_by_default` and `is_time_tracking_enabled`, writable by project admins. Constrained fields: (data-model.md: `Project.client_name`, `Project.billable_by_default`)
- [X] T144 [US9] Confirm the existing project update view under `apps/api/plane/app/views/project/` restricts these writes to project admins; add the check if missing
- [X] T145 [US9] Create `apps/web/store/time-tracking/settings.store.ts` and the page `apps/web/app/(all)/[workspaceSlug]/time-tracking/settings/page.tsx` with components in `apps/web/components/time-tracking/settings/`
- [X] T146 [US9] Add the client name and billable-by-default fields to the existing project settings form (find it under `apps/web/components/project/` or the project settings route)
- [X] T147 [US9] Hide all time-tracking navigation, header timer and Time tab when the instance flag is off, using `apps/web/helpers/time-tracking/feature.ts`
- [X] T148 [US9] Add English strings for settings to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Settings work and the instance flag hides the feature.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Translations, money-visibility sweep, performance, lint and type checks, end-to-end validation

- [X] T149 [P] Add the `time-tracking` namespace to every locale under `packages/i18n/src/locales/<lang>/time-tracking.json` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check --ci`
- [X] T150 [P] Add the money-visibility sweep in `apps/api/plane/tests/contract/app/test_time_tracking_money_visibility.py`: call every in-app endpoint in `contracts/` as a member and as a rate viewer, and assert key absence for members (SC-007)
- [X] T151 [P] Add the same sweep for public API endpoints in `apps/api/plane/tests/contract/api/test_time_tracking_money_visibility.py`
- [X] T152 [P] Add OpenAPI schema entries for the public time-tracking endpoints under `apps/api/plane/utils/openapi/`
- [X] T153 [P] Add a seed script for performance testing at `apps/api/plane/tests/perf/seed_time_tracking.py` (about 2 million `TimeEntry` rows; kept out of the production seed path). Measure the p95 of 40 report openings (quickstart §3, FR-049). If p95 exceeds 1.5 s, record the rollup option (plan D-13) as a follow-up in `plan.md` and do not implement a rollup here
- [X] T154 Verify every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`)
- [ ] T155 Run backend checks: `cd apps/api && uv run ruff check .`, `uv run python manage.py makemigrations --check --dry-run`, then the full suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`
- [X] T156 Run frontend checks: `pnpm check` (format, lint, types); fix with `pnpm fix`
- [ ] T157 Walk through `quickstart.md` §2 scenarios A to I in the running app, and §4 (manual key comparison). Record pass or fail per scenario, with output for any failure

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story. T014 (migration) must finish before any story test that touches the database
- **User Stories (Phases 3 to 11)**: All depend on Foundational. Recommended order is priority order: US1 → US5 → US2 → US3 → US4 → US6 → US7 → US8 → US9. US5 follows US1 because the timer writes entries, and both are P1
- **Polish (Final Phase)**: Depends on the stories it covers. T150 and T151 need every endpoint in place, so run them after Phase 11

### User Story Dependencies

- **US1 (P1)**: Foundational only. MVP
- **US5 (P1)**: Needs US1 entries (`entries.py`) for stop
- **US2 (P2)**: Needs US1 entries (cells write `TimeEntry`) and US5 timer entries (they appear in cells)
- **US3 (P3)**: Needs US2 weeks and rows. `approval.py` reads entries from US1 and US2
- **US4 (P4)**: Needs the US2 timesheet page (the panel mounts there) and US1 entries (the conversion target). Feed settings come from the `WorkspaceTimeTrackingSettings` model in Phase 2
- **US6 (P5)**: Needs US1 entries serializer (T110 extends it). Rate lookup is standalone
- **US7 (P6)**: Needs US6 `can_see_money` and approved data from US3
- **US8 (P7)**: Needs US6 rates and US3 approval status. Mark-as-sent blocks reopen through the `TimeExport` and `TimeExportWeek` models created in Phase 2 (T011)
- **US9 (P8)**: Needs Foundational flag and project fields

### Within Each User Story

- Tests are written first and must fail before implementation
- Services before views; views before routes; store before components; components before route pages
- Story is complete before the next priority begins

### Parallel Opportunities

- Phase 1: T002 to T006 in parallel
- Phase 2: T016 to T026 in parallel after T014; T029 and T030 in parallel with them
- Within each story: all test tasks marked [P] in parallel; then backend services in parallel where the file differs
- Across stories: once Foundational is complete, separate developers can take US1 and US6 (rates) and US9 (settings) in parallel

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit tests for duration parsing in apps/api/plane/tests/unit/time_tracking/test_durations.py"
Task: "Unit tests for entries in apps/api/plane/tests/unit/time_tracking/test_entries.py"
Task: "Contract tests in apps/api/plane/tests/contract/app/test_time_tracking_entries.py"
Task: "Contract tests for public API parity in apps/api/plane/tests/contract/api/test_time_tracking_entries.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently (quickstart §2 B)
5. Continue with US5 directly after, since timers are the main way people log time

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 (+ US5) → log time on work items (MVP)
3. US2 → timesheet grid
4. US3 → submit, approve, lock
5. US4 → calendar suggestions
6. US6 → rates and money privacy
7. US7 → reports
8. US8 → exports
9. US9 → settings and rollout
10. Polish → translations, sweeps, performance

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- The [Story] label maps each task to a user story for traceability
- `data-model.md` is the canonical source for field constraints. Tasks cite the field and do not copy the constraint
- Every write path must call `assert_week_editable` (T024). T072 enforces that
- Every money-bearing response must omit money keys for non-rate viewers (T150, T151 enforce that)
- Migration files and `apps/api/migrations_lockfile.txt` are generated, never hand-edited
- Commit after each task or logical group

## Decisions Recorded

Made without a human in the loop, following the skill's instruction to record choices here:

1. **Tests included.** The spec does not request tests, but `AGENTS.md` requires unit tests for all features and `plan.md` makes unit and contract tests a gate. Test tasks are placed before implementation in each story.
2. **Phase order.** Stories follow spec priority. US5 (P1 companion) sits right after US1 because the timer produces the same entries.
3. **Frontend routes.** Under `apps/web/app/(all)/[workspaceSlug]/time-tracking/` (timesheet, approvals, reports, rates, exports, settings). Stores under `apps/web/store/time-tracking/`, components under `apps/web/components/time-tracking/`.
4. **Time tab visibility.** Shown to everyone who can open a work item when the instance flag is on (FR-008). For projects with time tracking off, entries are read-only and the log form is hidden.
5. **New error code.** `INVALID_EXPORT_FORMAT` (422) for `xero_csv` on a payout export. It is not in the contract table, so T018 adds it to the contract.
6. **Dismiss suggestion endpoint.** Added beyond the contract (T098) so a non-work meeting can be cleared. Recorded in `contracts/calendar.md`.
7. **Open reviews kept open.** D-10 (ICS dependency), D-16 (instance flag default off in this 1.5.0 codebase) and D-17 (plan gating not added) remain flagged REVIEW in `plan.md`. Tasks T001 and T015 follow the stated default.
8. **Migration name.** `0126_time_tracking` in the `db` app, as in `plan.md`.
9. **MVP.** Phase 1, Phase 2 and User Story 1 (with US5 recommended in the same release).
10. **Stop into an approved week.** The entry cannot stay on its approved day (R-2). It moves to the first Monday, on or after the stop date, whose week is not approved, and is kept as `draft` (`weeks.first_open_day_for_kept_draft`).
11. **Bare numbers.** A whole number is minutes (`1440` accepted, `1441` refused). A decimal is hours (`1.5` = 90 minutes). `1h 30m`, `90m` and `1h` also work.
12. **ICS expansion.** `icalendar` 7.x parses but does not expand RRULE, EXDATE or RECURRENCE-ID. `recurring-ical-events` was added (research R-4).
13. **Money keys.** `value_currency` is in `MONEY_FIELDS` with `value`, so it is stripped for members. Rate viewers see both.
14. **Performance.** At 2,000,000 entries the report service call measured p95 3.58 s (target 1.5 s). The rollup option (D-13) is recorded as a follow-up in `plan.md`, not implemented.
15. **Notice emails.** Approver and paused-feed notices are sent by email through `bgtasks/time_tracking_email_task.py`, and a broker failure is logged without failing the action.
16. **Translations.** The 21 locale files are machine-drafted from English and need native review before release. Brand and acronym terms stay in Latin.
17. **Namespace key.** The i18n root key is `time_log`, because `common.json` already uses `time_tracking` as a leaf.
18. **Open items.** T155 was run as a local pytest run (2,009 passing after two fixes) against Postgres, Redis and RabbitMQ containers, not the Docker compose stack. T157 needs a running browser app, which was not available, so it stays open.
