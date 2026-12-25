# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (app-api.md, public-api.md), quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and plan.md names the test files and contract tests to write. Each story's tests are written before its implementation tasks and must fail first.

**Organization**: Tasks are grouped by user story (P1 to P3 from spec.md) so each story can be implemented, tested, and delivered on its own.

**Decisions recorded while generating these tasks** (no reviewer was available):

- Modules the plan's layout did not list are added under `apps/api/plane/utils/time_tracking/`: `errors.py`, `entries.py`, `timers.py`, `timesheets.py`, `references.py`, `csv_import.py`, `workflow.py`, `calendar_feeds.py`, `calendar_fetch.py`, `export_writers.py`. They keep the "one service layer" rule from research.md R-02. Views call them, and the public API reuses them.
- Also added beyond plan.md: `apps/api/plane/app/views/time_tracking/timer.py`, `settings.py`, `approval.py`, `calendar.py`, `rate.py`, `report.py`, `export.py`, and the web route `apps/web/app/(all)/[workspaceSlug]/(projects)/time/exports/`. Each is needed by a contract in `contracts/app-api.md` or a spec scenario that plan.md did not map to a file.
- `data-model.md` `TimesheetActivity.verb` has no comment verb, but FR-034 requires approver comments. Task T011 adds `commented` to that table, and the model in T008 uses it.
- The workspace time-tracking settings endpoint (`GET`/`PATCH /settings/time-tracking/`) sits in Foundational because US3 (default approver) and US4 (calendar allowlist and toggle) read those settings. The admin settings page is in Polish.
- The `apps/web` unit test runner is not yet known (research.md, "Unresolved"). T005 determines it. Web test tasks use it.

**Format for new files**: every new `.py`, `.ts`, and `.tsx` file starts with the `COPYRIGHT.txt` header (AGENTS.md, `COPYRIGHT_CHECK.md`). Verified in T132.

**Citation rule**: where a task implements a field with a constraint in `data-model.md`, it cites `data-model.md` and the exact `Entity.field`. The task states only what it adds or narrows, and never contradicts the canonical definition.

## Format: `- [ ] [TaskID] [P?] [Story?] Description with file path`

- **[P]**: can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US7, for user-story phases only
- Paths are relative to the repository root unless shown otherwise

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, flag and settings scaffolding, module skeletons

- [X] T001 Add `icalendar` and `recurring-ical-events` to the API with `uv add <pkg>==<version>` in `apps/api` (pins chosen per research.md R-07). Commit `apps/api/pyproject.toml` and `apps/api/uv.lock` together. Verify `uv lock --check` passes under the repo's Python version.
- [X] T002 [P] Add to `apps/api/plane/settings/common.py`: `TIME_TRACKING_ENABLED` (read from environment, default `True`, research.md R-03) and calendar limit constants: body cap 5 MB, redirect cap 5, error excerpt 2 KB, sync interval 15 minutes, Sync-now cooldown 60 seconds, pause after 10 consecutive failures (spec.md FR-022, FR-026, FR-028; data-model.md `CalendarFeed.consecutive_failures`).
- [X] T003 [P] Create the package `apps/api/plane/utils/time_tracking/` with `__init__.py` and empty, COPYRIGHT-headed modules: `durations.py`, `weeks.py`, `approver.py`, `rates.py`, `permissions.py`, `locking.py`, `ics.py`, `reports.py`, `errors.py`, `entries.py`, `timers.py`, `timesheets.py`, `references.py`, `csv_import.py`, `workflow.py`, `calendar_feeds.py`, `calendar_fetch.py`, `exports.py`, `export_writers.py`.
- [X] T004 [P] Create `packages/i18n/src/locales/en/time-tracking.json` as the English source namespace, and register it the same way existing namespaces are registered in `packages/i18n`. Other locales are handled in T131.
- [X] T005 Read `apps/web/package.json` and the existing test setup to find the unit test runner for `apps/web`. Record the answer in `specs/001-time-tracking/research.md` under "Unresolved / not verified", replacing the "Frontend test framework" line.

**Checkpoint**: Setup complete. Dependencies are declared and locked, module skeletons exist, and the i18n namespace exists.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, migration, shared services, flag, URL registration, and shared types. Every user story depends on this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 Add `billable_by_default` (Boolean, default `False`) and `client_name` (CharField 255, null, blank) to `Project` in `apps/api/plane/db/models/project.py`. Citations: `data-model.md` `Project.billable_by_default`, `Project.client_name`.
- [X] T007 [P] Add `is_billing_manager` (Boolean, default `False`) to `WorkspaceMember` in `apps/api/plane/db/models/workspace.py`. Citation: `data-model.md` `WorkspaceMember.is_billing_manager`.
- [X] T008 Create `apps/api/plane/db/models/time_tracking.py` with `WorkspaceTimeTrackingSettings`, `TimeEntry`, `Timesheet`, `TimesheetRow`, `TimesheetActivity`, `RunningTimer`, `CalendarFeed`, `CalendarSuggestion`, `MemberRate`, `SavedReport`, `TimeExport`, `TimeExportWeek`, following `data-model.md` field for field. Base classes: `ProjectBaseModel` (`TimeEntry`, `RunningTimer`'s project), `WorkspaceBaseModel`, `BaseModel`, as the data model says. Constraints and choices to implement:
  - `TimeEntry.duration_minutes`: CheckConstraint `1 <= duration_minutes <= 1440`
  - `TimeEntry.work_item`: `on_delete=PROTECT`
  - `TimeEntry.source`: choices `timer`, `manual`, `timesheet`, `calendar`, `api`
  - `TimeEntry` indexes: `(workspace, entry_date, project)`, `(timesheet)`, `(work_item, entry_date)`, `(user, entry_date)`
  - `Timesheet` unique `(workspace, user, week_start)`; `Timesheet.status` choices `draft`, `submitted`, `approved`
  - `TimesheetRow` unique `(timesheet, work_item)`
  - `RunningTimer.user` OneToOne (one timer per person)
  - `CalendarFeed` unique `(workspace, user)`
  - `CalendarSuggestion` unique `(feed, external_uid, recurrence_id)`; `CalendarSuggestion.status` choices `open`, `converted`, `removed`
  - `MemberRate` partial unique index for rows where `project IS NULL` (data-model.md Migration plan step 2)
  - `TimeExportWeek` unique `(export, timesheet)`; `TimeExportWeek.timesheet` `PROTECT`
  - `TimeExport.kind` (`billing`, `payout`), `format` (`csv`, `xero_csv`), `status` (`queued`, `running`, `ready`, `failed`, `expired`)
  - `SavedReport.kind` (`custom`)
  - `WorkspaceTimeTrackingSettings.rounding_minutes` choices `1, 5, 6, 15`, default `1`; `WorkspaceTimeTrackingSettings.workspace` OneToOne
  - Money fields `Decimal(max_digits=14, decimal_places=4)`
  - `TimesheetActivity.verb` choices as listed in data-model.md, plus `commented` (see T011)
- [X] T009 Export all new models from `apps/api/plane/db/models/__init__.py`.
- [X] T010 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n time_tracking` (the models live in the `db` app). Commit the migration file and the rewritten `apps/api/migrations_lockfile.txt`, and never hand-edit the lockfile. Verify with `uv run python manage.py makemigrations --check --dry-run`. Depends on T006 to T009.
- [X] T011 [P] Update the `TimesheetActivity` table in `specs/001-time-tracking/data-model.md` to add `commented` to the `verb` list, with payload `{text}`. Reason: FR-034 requires approvers to comment on a week, and no verb covered it.
- [X] T012 Implement in `apps/api/plane/utils/time_tracking/permissions.py`: `is_time_tracking_enabled()` (reads `TIME_TRACKING_ENABLED`), `can_see_money(user, workspace)` (true for billing managers, `WorkspaceMember.is_billing_manager`, and workspace admins; research.md R-06), `is_project_admin` and `is_workspace_admin` helpers, and a DRF permission class `TimeTrackingEnabled` that returns 404 when the flag is off (FR-059).
- [X] T013 [P] Implement `apps/api/plane/utils/time_tracking/durations.py`:
  - Parse `1h 30m`, `1.5` (hours), `90m`, and integer minutes into whole minutes (FR-010)
  - Format minutes as `1h 30m` for `duration_display`
  - Round to `WorkspaceTimeTrackingSettings.rounding_minutes`, applied on save (spec.md Assumptions: rounding)
  - Validate `TimeEntry.duration_minutes` is 1 to 1,440 after rounding (data-model.md), raising `INVALID_DURATION`
  - Split a start and end datetime at local midnight into per-day minute counts (spec.md edge cases; research.md R-05)
- [X] T014 [P] Implement `apps/api/plane/utils/time_tracking/weeks.py`: ISO week start (Monday) in the user's `Profile.user_timezone`; `get_or_create_timesheet(workspace, user, entry_date)` that stores `Timesheet.week_start` (the Monday) and `timezone_at_open` (data-model.md `Timesheet`; research.md R-05).
- [X] T015 [P] Implement `apps/api/plane/utils/time_tracking/locking.py`: `lock_timesheet(timesheet_id)` (`select_for_update`) and `ensure_not_approved(timesheet)` raising `TIMESHEET_APPROVED_LOCKED` (FR-038; research.md R-11).
- [X] T016 [P] Implement `apps/api/plane/utils/time_tracking/rates.py`: `find_bill_rate(user, project, entry_date)` (latest project override with non-null `bill_rate` and `effective_from <= date`, else latest default with `effective_from <= date`), `find_cost_rate(user, entry_date)`, and `value_minutes(minutes, rate) -> Decimal`. A missing rate returns a "no rate" flag and value 0 (spec.md edge case; research.md R-14). Citations: `data-model.md` `MemberRate.effective_from`, `MemberRate.bill_rate`.
- [X] T017 [P] Implement `apps/api/plane/utils/time_tracking/errors.py`: `TimeTrackingError(code, message, status)` and constants for every code in `contracts/app-api.md` Conventions. Add a DRF exception handler that renders `{error_code, error_message}` with the HTTP status.
- [X] T018 Implement the workspace time-tracking settings service and endpoint `GET` and `PATCH /settings/time-tracking/` in `apps/api/plane/app/views/time_tracking/settings.py` (admin only, FR-057). Settings are get-or-create per workspace. Validate:
  - `WorkspaceTimeTrackingSettings.rounding_minutes` in `1, 5, 6, 15`
  - `WorkspaceTimeTrackingSettings.calendar_allowlist` entries are hosts or CIDR ranges
  - `default_approver` is a workspace member
  - `calendar_suggestions_enabled` defaults to true
  Depends on T008 and T017.
- [X] T019 Create scaffolding in `apps/api/plane/app/serializers/time_tracking.py` and `apps/api/plane/api/serializers/time_tracking.py`: base serializers for entries, timesheets, and rows, plus a money mixin. The mixin omits money keys entirely (not null) unless `can_see_money` is true (research.md R-06; SC-007). Entry serializers return `duration_minutes` and `duration_display`.
- [X] T020 Register the internal routes in `apps/api/plane/app/urls/time_tracking.py` under `/api/workspaces/{workspaceSlug}/time/` and include them from the app URL aggregator. Every route uses `TimeTrackingEnabled` and returns 404 when the flag is off (contracts/app-api.md).
- [X] T021 Register the public routes in `apps/api/plane/api/urls/time_tracking.py` under `/api/v1/workspaces/{workspaceSlug}/` and include them from the public URL aggregator, with the same flag gating (contracts/public-api.md).
- [X] T022 [P] Create shared types in `packages/types/src/time-tracking/` (`entry.ts`, `timesheet.ts`, `calendar.ts`, `report.ts`, `export.ts`, `index.ts`) and export them from the `@plane/types` entry point. Shapes follow contracts/app-api.md.
- [X] T023 [P] Create the web store skeleton in `apps/web/store/time-tracking/`: an `index.ts` root class that registers sub-stores, plus empty `timer.store.ts`, `timesheet.store.ts`, `approvals.store.ts`, `calendar.store.ts`, `reports.store.ts`, `rates.store.ts`, and `exports.store.ts`. Register the root in the app store.
- [X] T024 [P] Expose `TIME_TRACKING_ENABLED` to the web app through the existing instance configuration response, and hide the Time navigation and routes when it is off (FR-059) in `apps/web`.
- [X] T025 [P] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_durations.py` for every input form, rounding, bounds (0, 1, 1440, 1441), and the midnight split.
- [X] T026 [P] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_weeks.py` (Monday boundary, timezone at open, Sunday-to-Monday rollover) and `apps/api/plane/tests/unit/time_tracking/test_rates.py` (effective-date selection: entry on 15 February uses the 1 January rate; override beats default; no rate gives value 0 and the flag).
- [X] T027 [P] Unit test in `apps/api/plane/tests/unit/time_tracking/test_permissions.py` and contract test `apps/api/plane/tests/contract/app/test_time_tracking_flag_app.py`: flag off gives 404 on every internal and public route; `can_see_money` is true only for billing managers and workspace admins.

**Checkpoint**: Foundation ready. The models are migrated, the flag gates the routes, and the shared services exist. User stories can start.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: A member or guest logs time on a work item by timer or by typed duration. The work item's Time tab shows the entries and totals. The same rules apply in the public API.

**Independent Test**: Enable time tracking on a project and open one of its work items. Start a timer, stop it, and confirm an entry appears in the Time tab with the right duration. Log a second entry manually and confirm the totals bar updates. Confirm a project with time tracking disabled refuses the attempt.

### Tests for User Story 1 ⚠️ (write first; they must fail before implementation)

- [X] T028 [P] [US1] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_entries.py`: time-tracking-disabled refusal (`TIME_TRACKING_DISABLED`, nothing saved); duration bounds; members and guests log only for themselves; project admins log for others; only the owner, project admin, or workspace admin may edit or delete; `is_billable` defaults from `Project.billable_by_default`; rounding applied on save.
- [X] T029 [P] [US1] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_timers.py`: one timer per person; starting on work item B saves A and leaves only B running; a second stop returns `NO_TIMER_RUNNING` (first stop wins); a timer across midnight yields two entries dated by local day.
- [X] T030 [P] [US1] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_timer_app.py`: `GET /timer/`, `POST /timer/start/` (returns `stopped_entry` when one was saved), `POST /timer/stop/`, `POST /timer/discard/`, over HTTP.
- [X] T031 [P] [US1] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_entry_app.py`: list is newest first with `totals` (`logged_minutes`, `estimate_minutes` only when the project uses estimates, `remaining_minutes`); POST, PATCH, DELETE; `duration` string and `duration_minutes` both accepted; responses include `duration_minutes` and `duration_display`; no money keys for members.
- [X] T032 [P] [US1] Contract test `apps/api/plane/tests/contract/api/test_time_tracking_api.py`: `POST /projects/{projectId}/work-items/{workItemId}/time-entries/` returns 201 with `source: "api"`; returns 403 `TIME_TRACKING_DISABLED` on a disabled project with nothing saved; `INVALID_DURATION` for 0 and 1,441 minutes.

### Implementation for User Story 1

- [X] T033 [US1] Implement `apps/api/plane/utils/time_tracking/entries.py`: create, update, and delete with FR-001 fields and FR-003 project check, FR-005 to FR-007 ownership rules, `TimeEntry.duration_minutes` validation, `TimeEntry.description` max 2,000 characters (data-model.md `TimeEntry.description`), `TimeEntry.is_billable` default from the project, and locking via `locking.py` (T015). Creating an entry gets or creates its `Timesheet` through `weeks.py` (T014).
- [X] T034 [US1] Add to `entries.py`: write create, edit, and delete events to the work item's existing `IssueActivity` through the existing activity path (research.md R-13; FR-055). Depends on T033.
- [X] T035 [US1] Implement `apps/api/plane/utils/time_tracking/timers.py`: start (`select_for_update` on `RunningTimer`; starting on another item stops and saves the current one in the same transaction, FR-002), stop (compute minutes, round, split at local midnight, create `TimeEntry` rows with `source` `timer`, delete the `RunningTimer`; a missing timer raises `NO_TIMER_RUNNING`), discard, and get (with `elapsed_seconds`). Citations: `data-model.md` `RunningTimer.user`, `TimeEntry.source`.
- [X] T036 [P] [US1] Create `apps/api/plane/app/views/time_tracking/entry.py`: `GET` and `POST /work-items/{workItemId}/time-entries/`, `PATCH` and `DELETE /time-entries/{entryId}/` (contracts/app-api.md). Views call `entries.py` only. Visibility: anyone who can open the work item can list.
- [X] T037 [P] [US1] Create `apps/api/plane/app/views/time_tracking/timer.py`: `GET /timer/`, `POST /timer/start/`, `POST /timer/stop/`, `POST /timer/discard/`. Views call `timers.py` only.
- [X] T038 [US1] Extend `apps/api/plane/app/serializers/time_tracking.py` with the entry serializer. It accepts `duration` as a string or `duration_minutes` as an integer, and returns `duration_minutes`, `duration_display`, `source`, `is_billable`, and the person. Depends on T019.
- [X] T039 [P] [US1] Create the public views in `apps/api/plane/api/views/time_tracking.py`: entry create, list, update, and delete, and timer get, start, and stop (contracts/public-api.md). Source is `api`. Reuse `entries.py` and `timers.py`; add no rules.
- [X] T040 [P] [US1] Extend `apps/api/plane/api/serializers/time_tracking.py` with the entry and timer serializers used by T039.
- [X] T041 [P] [US1] Extend the project API serializer and project views in `apps/api/plane/app/serializers/project.py` and `apps/api/plane/app/views/project/` so project admins can read and write `billable_by_default` and `client_name` (FR-058). Citations: `data-model.md` `Project.client_name` (CharField 255, null, blank), `Project.billable_by_default`.
- [X] T042 [P] [US1] In the existing project settings form under `apps/web` (the section that holds the time-tracking toggle), add the "Billable by default" switch and the "Client name" input (FR-058). Strings go to `packages/i18n/src/locales/en/time-tracking.json`.
- [X] T043 [P] [US1] Implement `apps/web/store/time-tracking/timer.store.ts`: current timer, start, stop, discard. Elapsed time is computed from `started_at`. When start returns `stopped_entry`, the store surfaces it for the confirmation form.
- [X] T044 [P] [US1] Implement `apps/web/store/time-tracking/entries.store.ts`: entries per work item, totals, and create, update, and delete. Entries are kept newest first.
- [X] T045 [P] [US1] Create `apps/web/components/time-tracking/log-time-form.tsx`: duration input accepting `1h 30m`, `1.5`, and `90m`; date; description; billable switch with its default from the project. The same form is the confirmation after a timer stops (US1 scenario 1).
- [X] T046 [P] [US1] Create `apps/web/components/time-tracking/totals-bar.tsx`: logged, estimate (only when the project uses estimates), and remaining. Shows the value total only when the API returned `value_total`.
- [X] T047 [P] [US1] Create `apps/web/components/time-tracking/entry-list.tsx`: person, date, duration, description, and billable state. Shows value only when the API returned money keys.
- [X] T048 [P] [US1] Create `apps/web/components/time-tracking/timer-control.tsx` for the work-item header: start, stop, and switch. Starting on another item stops the first.
- [X] T049 [P] [US1] Create `apps/web/components/time-tracking/workspace-header-timer.tsx` and add it to the existing workspace header. It shows the identifier and elapsed time (for example `KF-142 · 00:14:32`) from `GET /timer/` (US1 scenario 4).
- [X] T050 [US1] Add the Time tab to the work-item detail and peek views under the existing work-item component folder in `apps/web/components/issues/` (the plan's `time-tab.tsx`). It shows the totals bar and entry list, and shows "time tracking is disabled for this project" when the project flag is off (FR-003). Depends on T043 to T047.
- [X] T051 [P] [US1] Add the US1 English strings to `packages/i18n/src/locales/en/time-tracking.json`.

**Checkpoint**: User Story 1 is complete. Logging by timer or by hand works in the UI and in the public API, with the Time tab and the disabled-project refusal.

---

## Phase 4: User Story 2 - Fill in a weekly timesheet across all projects (Priority: P1)

**Goal**: A person opens My timesheet, sees Monday to Sunday for the current ISO week, adds rows by pasting a link or identifier or by search, types hours into cells, and imports a CSV. Every cell change is saved as a timesheet entry on the correct work item and day.

**Independent Test**: Open the timesheet for the current week. Paste a work-item link from another project, type 2 hours on Tuesday, reload, and confirm the row and cell persist and the entry appears in that work item's Time tab.

### Tests for User Story 2 ⚠️ (write first)

- [X] T052 [P] [US2] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_references.py`: link, identifier, and ID all resolve the same way (FR-014); a link from another workspace is not found; a work item the person cannot see gives `WORK_ITEM_NOT_FOUND` with the text "Work item not found or not accessible"; search returns items assigned, created, commented on, or logged in the last 30 days (FR-020).
- [X] T053 [P] [US2] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_timesheet_cells.py`: a typed total creates a `timesheet` entry for the difference (`2` gives 120 minutes); a total below timer plus manual minutes gives `CELL_BELOW_RECORDED_TIME` and leaves the cell unchanged; rows persist with no hours (FR-015); rows include every work item logged in the week (FR-013).
- [X] T054 [P] [US2] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_csv_import.py`: columns `work_item_reference`, `date`, `hours`, `description`; good rows are created; bad rows are reported individually and do not stop the rest (FR-018).
- [X] T055 [P] [US2] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_timesheet_app.py`: `GET timesheets/current/` creates the week on first open; `POST` rows returns 201 or 404 `WORK_ITEM_NOT_FOUND`; `PUT` cells; `DELETE` row keeps entries; import returns per-row results; search endpoint.

### Implementation for User Story 2

- [X] T056 [US2] Implement `apps/api/plane/utils/time_tracking/references.py`: `resolve_work_item_reference(user, workspace, text)` for links, identifiers (`PROJ-123`), and IDs, scoped to the workspace and to what the person can see. Also `search_recent_work_items(user, query)` (FR-020).
- [X] T057 [US2] Implement `apps/api/plane/utils/time_tracking/timesheets.py`: current week (get or create, `week_start` in the person's timezone, FR-012); derived rows from entries plus added rows (FR-013); add row (`TimesheetRow.added_by_user`, FR-015); remove row without deleting entries and refused in approved weeks; set cell total (writes the difference as `timesheet` source, refuses `CELL_BELOW_RECORDED_TIME`); `TimesheetActivity` events `row_added`, `row_removed`, `entry_created`. When the person has a calendar feed, set `CalendarFeed.last_timesheet_opened_at` (data-model.md; FR-022). Depends on T056, T033.
- [X] T058 [US2] Implement `apps/api/plane/utils/time_tracking/csv_import.py`: parse the four columns, resolve each reference through `references.py`, create entries with source `timesheet` through `entries.py`, and return per-row `{row, status, error_message?}` (FR-018). Depends on T056, T033.
- [X] T059 [US2] Create `apps/api/plane/app/views/time_tracking/timesheet.py`: `GET timesheets/current/?week_start=`, `POST` and `DELETE timesheets/{id}/rows/`, `PUT timesheets/{id}/cells/`, `POST timesheets/{id}/import/` (multipart), `GET work-items/search/?q=`. Views call `timesheets.py`, `csv_import.py`, and `references.py` only.
- [X] T060 [US2] Extend `apps/api/plane/app/serializers/time_tracking.py` with timesheet and row serializers: identifier, title, state, priority, project, cell hours per day, and totals (FR-014). Depends on T038.
  - Note (gap 3): the week payload's `approver` is `{id, display_name}` or null (`TTimesheetApprover`), built by `approver.person_summary`, the same shape as the submit preview and approval queue.
- [X] T061 [P] [US2] Create `apps/web/app/(all)/[workspaceSlug]/(projects)/time/page.tsx` as My timesheet: current ISO week by default, with previous and next week navigation (FR-019).
- [X] T062 [P] [US2] Implement `apps/web/store/time-tracking/timesheet.store.ts`: load a week, rows, set cell, add and remove row, import.
- [X] T063 [P] [US2] Create `apps/web/components/time-tracking/timesheet-grid.tsx`: rows by Monday to Sunday; cells commit on leave and display `2:00`; a refused cell shows the explanation and keeps its prior value (US2 scenario 6).
- [X] T064 [P] [US2] Create `apps/web/components/time-tracking/add-row-search.tsx`: search recent items; paste a link, identifier, or ID; a new row shows identifier, title, state, priority, and project; "Work item not found or not accessible" on failure (US2 scenarios 2 to 4).
- [X] T065 [P] [US2] Create `apps/web/components/time-tracking/csv-import-dialog.tsx`: upload, then show per-row results.
- [X] T066 [P] [US2] Add the US2 strings to `packages/i18n/src/locales/en/time-tracking.json`, and add a "Time" entry to the existing workspace navigation, shown only when the flag is on (T024).

**Checkpoint**: User Story 2 is complete. The weekly grid works with links, search, typed cells, and CSV import, and entries appear in the work-item Time tab.

---

## Phase 5: User Story 3 - Submit a week, have the right lead approve it, and lock approved time (Priority: P1)

**Goal**: A person submits a week and sees who it goes to. The approver reviews, comments, rejects with a reason, or approves. Approved weeks are locked for everyone except that an admin can reopen one that is not in a sent export.

**Independent Test**: As a member, log time across two projects and submit. Confirm the displayed approver is the lead of the project with the most minutes. As that lead, approve. Confirm the member can no longer change entries, and that a workspace admin can reopen the week.

### Tests for User Story 3 ⚠️ (write first)

- [X] T067 [P] [US3] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_approver.py`: project with most minutes wins; ties go to the project of the most recent entry; no lead falls back to `WorkspaceTimeTrackingSettings.default_approver`; neither gives `approver_is_fallback` true (spec.md Assumptions; research.md R-11).
- [X] T068 [P] [US3] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_workflow.py`: transitions match the data-model.md state machine; zero-hour submit is accepted; reject without reason gives `REASON_REQUIRED` (`Timesheet.rejection_reason` required on reject); submit when already `submitted` or `approved` gives `NOT_ALLOWED`; `approve_selected` continues past a failed week.
- [X] T069 [P] [US3] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_lock_app.py`: an approved week refuses add, edit, and delete for author, approver, and admin with `TIMESHEET_APPROVED_LOCKED`; non-approver and non-admin approve gives refusal; reopen is admin-only; reopen gives `REOPEN_BLOCKED_BY_EXPORT` naming the export when a sent export contains the week.
- [X] T070 [P] [US3] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_delete_app.py`: deleting a work item with approved time gives `DELETE_BLOCKED_APPROVED_TIME` pointing to the approved time; with only unapproved time, the response gives the hours and deletion removes those entries after confirmation (FR-040).

### Implementation for User Story 3

- [X] T071 [US3] Implement `apps/api/plane/utils/time_tracking/approver.py`: resolve the approver at submission. Order: project with the most minutes that week (ties by most recent entry), then the project lead, then `default_approver`, then the fallback of all workspace admins (`Timesheet.approver_is_fallback`). Citation: `data-model.md` `Timesheet.approver`.
- [X] T072 [US3] Implement `apps/api/plane/utils/time_tracking/workflow.py`: submit (sets `approver`, `submitted_at`, `submitted_by`; records `submitted`); reject (requires `rejection_reason`, returns to `draft`, records `rejected_*`); approve (sets `approved_at` and `approved_by`, locks entries); `approve_selected` (each week separately, per-week results); reopen (admin only; refused with `REOPEN_BLOCKED_BY_EXPORT` naming the export when a `TimeExportWeek` belongs to an export with `marked_sent_at` set; `Timesheet.reopened_*`); comment (`TimesheetActivity` verb `commented`, citing `data-model.md` `TimesheetActivity.verb`). Every transition calls `lock_timesheet` (T015). Depends on T071.
- [X] T073 [US3] In `apps/api/plane/utils/time_tracking/entries.py`, record edits, additions, and moves in a submitted week as `TimesheetActivity` `entry_updated` and `entry_created` without changing status (FR-033). Depends on T033 and T072.
- [X] T074 [US3] Send in-app and email notifications for submit, approve, reject (with reason), and reopen through the existing `Notification` model and `email_notification_task` (FR-032, FR-035, FR-056). Edits after submission do not notify (spec.md Assumptions). Depends on T072.
- [X] T075 [US3] Extend `apps/api/plane/app/views/time_tracking/timesheet.py` with `GET timesheets/{id}/submit-preview/` (returns `approver`, `approver_is_fallback`, `minutes_by_project`), `POST submit/`, `POST approve/`, `POST reject/`, `POST reopen/`, `GET` and `POST` activity and comments. Views call `workflow.py` only. Depends on T059 and T072.
- [X] T076 [P] [US3] Create `apps/api/plane/app/views/time_tracking/approval.py`: `POST timesheets/approve-selected/` and `GET /approvals/?status=submitted` (queue grouped by person, totals, billable hours, entries grouped by project). The queue shows weeks to the approver and to admins, and includes the fallback weeks (spec.md edge cases). Money keys come only from the money mixin (T019).
- [X] T077 [US3] In `apps/api/plane/app/views/issue/base.py` work-item delete path, refuse when approved `TimeEntry` rows exist with `DELETE_BLOCKED_APPROVED_TIME`, and point to the approved time. Otherwise, return the unapproved hours so the confirmation can name them, and delete those entries with the work item (FR-040; research.md R-12; `TimeEntry.work_item` PROTECT in data-model.md). Depends on T008.
- [X] T078 [P] [US3] Implement `apps/web/store/time-tracking/approvals.store.ts`: queue, select, approve, approve selected with per-week results, reject, reopen, comment.
- [X] T079 [P] [US3] Create `apps/web/components/time-tracking/submit-week-dialog.tsx`: shows "Goes to: [name]" from submit-preview, or the fallback text when `approver_is_fallback` is true, and then submits.
- [X] T080 [P] [US3] Create the approvals page `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/page.tsx` with `approvals-queue.tsx` (multi-select, Approve selected, per-week failure messages), `approval-card.tsx` (person, total hours, billable hours, entries grouped by project, comment box), and `reject-dialog.tsx` (Reject is blocked until a reason is entered).
- [X] T081 [P] [US3] Create `apps/web/components/time-tracking/timesheet-status.tsx`: shows draft, submitted, or approved on the My timesheet page; shows the locked state; shows Reopen to workspace admins.
- [X] T082 [P] [US3] Update the existing work-item delete confirmation in `apps/web` to show the unapproved hours that will be removed, and to show the approved-time refusal (FR-040).
- [X] T083 [P] [US3] Add the US3 strings to `packages/i18n/src/locales/en/time-tracking.json`.

**Checkpoint**: User Story 3 is complete. The submit, approve, reject, reopen flow works, approved weeks are locked, and work-item deletion respects approved time.

---

## Phase 6: User Story 4 - Turn calendar meetings into timesheet suggestions (Priority: P2)

**Goal**: A person pastes a secret ICS address. Meetings for this week and last week appear as suggestions. Converting one creates a `calendar` entry. Read failures are shown with their status and excerpt. Reads follow the SSRF and size rules.

**Independent Test**: Paste a valid feed address and confirm a meeting in the current week appears as a suggestion. Click it and confirm an entry is created with the meeting's duration. Paste an invalid address and confirm the panel shows the HTTP status and the start of the response.

### Tests for User Story 4 ⚠️ (write first)

- [X] T084 [P] [US4] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_ics.py`: all-day and free events are skipped; each recurrence is a separate suggestion with its own `recurrence_id`; a cancelled event is removed unless converted; the work-item identifier in the title or description pre-fills `work_item`; only the current and previous week are produced (FR-023, FR-024).
- [X] T085 [P] [US4] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_calendar_fetch.py`: `validate_url` runs on every redirect hop; more than 5 redirects is a failed read; a body over 5 MB stops the read as a failed read; the failure keeps the status or error class name and the first 2 KB (FR-025, FR-028).
- [X] T086 [P] [US4] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_calendar_scope_app.py`: a private address gives `ADDRESS_NOT_PERMITTED` and succeeds once the host is on the allowlist; the stored URL is encrypted; `GET` returns only the host; `POST sync/` within 60 seconds gives `CALENDAR_SYNC_TOO_SOON` with `next_sync_allowed_at`; the tenth consecutive failure pauses the feed and Sync now resumes it; disconnect keeps converted entries (FR-021, FR-022, FR-026, FR-027).
- [X] T087 [P] [US4] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_calendar_sync_task.py`: the scheduled task reads only feeds whose owner opened the timesheet in the last 7 days; it skips every feed when the workspace toggle is off; a paused feed sends a notification (FR-056).

### Implementation for User Story 4

- [X] T088 [US4] Implement `apps/api/plane/utils/time_tracking/ics.py`: parse with `icalendar`, expand recurrences with `recurring-ical-events` for the current and previous ISO week, skip all-day and free events, create, update, or mark-removed `CalendarSuggestion` rows keyed by `(feed, external_uid, recurrence_id)`, and pre-fill `work_item` from an identifier (FR-024). Citations: `data-model.md` `CalendarSuggestion.duration_minutes` (1 to 1,440) and `CalendarSuggestion.status`.
- [X] T089 [US4] Implement `apps/api/plane/utils/time_tracking/calendar_fetch.py`: `requests` with `allow_redirects=False`; `validate_url` (existing `plane/utils/ip_address.py`) on every hop, with `WorkspaceTimeTrackingSettings.calendar_allowlist` passed as the allowlist; at most 5 redirects; a streamed read stopped at 5 MB; result includes status, error class name, and the 2 KB excerpt on failure. Citation: `data-model.md` `WorkspaceTimeTrackingSettings.calendar_allowlist`.
  - Note (gap 2): each hop now goes through `pinned_fetch_following_redirects` (`plane/utils/url_security.py`), which resolves once, validates, and connects to the validated IP literal. This closes the DNS-rebinding window that per-hop `validate_url` left open. The redirect cap, 5 MB cap and 2 KB excerpt are unchanged.
- [X] T090 [US4] Implement `apps/api/plane/utils/time_tracking/calendar_feeds.py`: connect (`encrypt_data` for `CalendarFeed.encrypted_url`, `host` only for `CalendarFeed.host`, first read); sync now (60-second cooldown, resumes and resets `consecutive_failures`); record failures; pause at 10 consecutive failures; disconnect (remove URL and `open` and `removed` suggestions, keep `converted`, FR-027). Citations: `data-model.md` `CalendarFeed.consecutive_failures`, `CalendarFeed.encrypted_url`, `CalendarFeed.host`. Depends on T088 and T089.
- [X] T091 [US4] Create `apps/api/plane/bgtasks/time_calendar_sync_task.py`: a scheduled task every 15 minutes for feeds whose owner's `last_timesheet_opened_at` is within 7 days (FR-022), and an on-demand task for Sync now. Skip when `calendar_suggestions_enabled` is false. Send the feed-paused notification (FR-056). In `apps/api/plane/settings/common.py`, add the module to `CELERY_IMPORTS` and add the beat schedule entry. Depends on T090.
  - Decision: Sync now is enqueued. `calendar_feeds.request_sync_now` checks and records the 60-second cooldown and the resume under a row lock, and `sync_calendar_feed_now` does the read on commit. The POST returns 202 with the state as recorded, because `contracts/app-api.md` documents only the 429 and no outcome body. The outcome is read from `GET /calendar/feed/`. The panel reloads it about 5 seconds after the press. The beat schedule stays in `apps/api/plane/celery.py`.
- [X] T092 [US4] Create `apps/api/plane/app/views/time_tracking/calendar.py`: `GET`, `PUT`, and `DELETE /calendar/feed/`; `POST /calendar/feed/sync/`; `GET /calendar/suggestions/?week=`; `POST /calendar/suggestions/{id}/convert/`. Convert uses `entries.py` with `source` `calendar`, the event's date and duration, and sets the suggestion to `converted` with `converted_entry`. Depends on T090.
- [X] T093 [P] [US4] Implement `apps/web/store/time-tracking/calendar.store.ts`: feed status, connect, sync now, disconnect, suggestions, convert.
- [X] T094 [P] [US4] Create `apps/web/components/time-tracking/calendar-panel.tsx`: connect form, stored host only, last successful sync, failure status and the 2 KB excerpt, paused state, Sync now with the "next sync allowed" message, and Disconnect (US4 scenarios 1, 5, 6, 7, 9, 11).
- [X] T095 [P] [US4] Create `apps/web/components/time-tracking/calendar-suggestion-chip.tsx`: grey chips in day columns; pre-filled work item, or a prompt to choose one before converting.
- [X] T096 [P] [US4] Add the US4 strings to `packages/i18n/src/locales/en/time-tracking.json`.

**Checkpoint**: User Story 4 is complete. Calendar suggestions convert to entries, and failures and SSRF refusals are shown to the person.

---

## Phase 7: User Story 5 - Maintain rates and keep them private (Priority: P2)

**Goal**: Billing managers and admins maintain the rate card. Value and cost appear only where a billing manager or admin is looking. The billing-manager flag takes effect immediately.

**Independent Test**: As a billing manager, set a bill rate and a cost rate for a member effective from a past date. Log time, then confirm the billing manager sees value on entries while a plain member sees hours only and cannot reach the rate card.

### Tests for User Story 5 ⚠️ (write first)

- [X] T097 [P] [US5] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_rate_valuation.py`: entries on 15 February use the 1 January rate when rates start on 1 January and 1 March; a project override takes precedence over the default; no covering rate gives value 0 with the "no rate" flag; `value_minutes` uses Decimal.
- [X] T098 [P] [US5] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_money_scope_app.py` (SC-007): compares the key sets for member, guest, billing manager, and admin on the entry list, totals, timesheet, reports, exports, and public API responses. Member and guest sets contain no `bill_rate`, `cost_rate`, `value`, `cost`, `margin`, `value_total`, `cost_total`, or `margin_total`. Rate card `GET` and `POST` give `NOT_ALLOWED` for members and guests.
- [X] T099 [P] [US5] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_billing_flag_app.py`: admin sets `is_billing_manager` and the same user gains money keys on the next request with no reload; clearing the flag removes them.

### Implementation for User Story 5

- [X] T100 [US5] Create `apps/api/plane/app/views/time_tracking/rate.py`: `GET` and `POST /settings/rates/`, `PATCH` and `DELETE /settings/rates/{rateId}/`. Only billing managers and admins may call them, and others get `NOT_ALLOWED`. Validate `MemberRate.currency` as ISO 4217 (3 letters), `MemberRate.bill_rate` required for project overrides, and `MemberRate.effective_from` required; return a validation error on a duplicate that hits the partial unique index (data-model.md `MemberRate`).
- [X] T101 [US5] Add the `is_billing_manager` update to the existing workspace member endpoints in `apps/api/plane/app/views/workspace/member.py` (admin only, FR-045). No cache is involved, so the change applies on the next request (US5 scenario 6).
- [X] T102 [US5] Add valuation to `apps/api/plane/utils/time_tracking/entries.py` queries and the entry serializers: `value`, `value_total`, and a "no rate" flag, only for money viewers (uses `rates.py`, T016; research.md R-14). Depends on T016, T019, T033.
- [X] T103 [P] [US5] Implement `apps/web/store/time-tracking/rates.store.ts`: rate card load, create, update, delete.
- [X] T104 [P] [US5] Create the rate card page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/time-tracking/rates/page.tsx` with `rate-card-table.tsx` and `rate-form-modal.tsx` (default and project override, effective-from date, currency). Hide the nav item for members and guests.
- [X] T105 [P] [US5] In the existing Settings → Members component under `apps/web`, add the billing-manager toggle, visible to admins only (FR-045).
- [X] T106 [P] [US5] Update `entry-list.tsx` and `totals-bar.tsx` (from T046 and T047) to render value and the "no rate" flag only when the API returned those keys.
- [X] T107 [P] [US5] Add the US5 strings to `packages/i18n/src/locales/en/time-tracking.json`.

**Checkpoint**: User Story 5 is complete. Rates are maintained, valuation is correct, and money appears only for billing managers and admins.

---

## Phase 8: User Story 6 - Reports that everyone looks at the same way (Priority: P2)

**Goal**: Built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports run for the workspace. Saved reports are shared and linkable. Figures are cached for 10 minutes and identical for everyone with the same scope.

**Independent Test**: Log time across two projects for three people, approve one week, open the Utilization report, save it, and open the link as a different member. Confirm both see the same hours and that Value and Cost are absent for the member.

### Tests for User Story 6 ⚠️ (write first)

- [X] T108 [P] [US6] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_reports.py`: built-in columns for a member (Hours, Billable hours, Approved hours) and for a billing manager (also Value, Cost, Margin); project scope limits members and guests to their projects; groupings (project, person, client, week, label) and filters (project, person, billable, approval status) match; `SavedReport.definition` validation rejects an unknown grouping.
- [X] T109 [P] [US6] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_report_app.py`: sixty concurrent opens of one saved report return identical figures; the cache key includes the viewer's scope; figures may be up to 10 minutes stale (FR-050); the saved link `/{workspace}/time/reports/{id}` returns the same report; a guest sees no workspace total.

### Implementation for User Story 6

- [X] T110 [US6] Implement `apps/api/plane/utils/time_tracking/reports.py` aggregates over `TimeEntry` joined to `Timesheet` status: `hours`, `billable_hours`, `approved_hours`; `value`, `cost`, and `margin` only for money viewers; project scope from membership, with admins and billing managers seeing all; groupings and filters; `SavedReport.definition` validation (`SavedReport.definition` and `SavedReport.kind`, `custom`). Built-in report keys: `utilization-by-person`, `hours-by-project`, `profitability-by-project`.
  - Decision (gap 4, currency): money is split per currency, not summed. `value`, `cost` and `margin` are maps of currency code to amount, for example `{"USD": "100.0000"}`, on every row and on the totals. Each amount takes the currency of the rate that prices it, and margin is computed per currency. A figure with no covering rate is `{}`. This follows spec.md Assumptions "Currency". Refusal was not chosen, because it would hide every money figure in a workspace with two currencies. The report cache prefix is bumped to v2.
- [X] T111 [US6] Add the Redis cache to `reports.py`: key from a hash of the normalised definition and the viewer's scope (project set and money flag), TTL 10 minutes through `django-redis` (research.md R-09; FR-050). Exports pass a bypass flag so they always read current data. Depends on T110.
- [X] T112 [US6] Create `apps/api/plane/app/views/time_tracking/report.py`: `GET reports/built-in/{reportKey}/`, `POST reports/custom/`, `GET` and `POST reports/saved/`, `GET reports/saved/{reportId}/` (contracts/app-api.md). Depends on T110.
- [X] T113 [P] [US6] Implement `apps/web/store/time-tracking/reports.store.ts`: built-in and custom run, saved list, save, open saved report.
- [X] T114 [P] [US6] Create the reports pages `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/page.tsx` (built-ins and saved list) and `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/[reportId]/page.tsx` (saved link).
- [X] T115 [P] [US6] Create `apps/web/components/time-tracking/reports-table.tsx`, `report-filters.tsx` (date range, grouping, filters), `save-report-dialog.tsx`, and `share-link-button.tsx`. Money columns are rendered only when the API returned them.
- [X] T116 [P] [US6] Add saved reports to the time section navigation, visible to every workspace member within their project scope (FR-049).
- [X] T117 [P] [US6] Add the US6 strings to `packages/i18n/src/locales/en/time-tracking.json`.

**Checkpoint**: User Story 6 is complete. Reports are shared, consistent across viewers, and cached for 10 minutes.

---

## Phase 9: User Story 7 - Billing and payout exports from approved time (Priority: P3)

**Goal**: Billing managers and admins export approved billable time for a client or project and month (CSV or Xero-ready CSV), and approved hours times cost rate for contractors per month (one file per currency). Exports run asynchronously and are sent by a link that expires. Marking an export as sent locks its weeks.

**Independent Test**: Approve two weeks with billable time for one client, plus one unapproved week. Run a billing export for that client and month. Confirm the file has only the approved billable entries with the right amounts. Mark it as sent and confirm one of its weeks cannot be reopened.

### Tests for User Story 7 ⚠️ (write first)

- [X] T118 [P] [US7] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_exports.py`: a billing export contains only approved billable entries; amount equals hours times bill rate; the Xero-ready CSV differs in format from CSV; a payout gives approved hours times cost rate per contractor; currencies split into separate files; the summary counts excluded submitted and draft weeks (SC-006).
- [X] T119 [P] [US7] Contract test `apps/api/plane/tests/contract/app/test_time_tracking_export_app.py`: `POST /exports/` returns 202 for billing managers and admins and `NOT_ALLOWED` for members and guests; `mark-sent` records `marked_sent_at` and `marked_sent_by` and locks the weeks.
- [X] T120 [P] [US7] Unit tests in `apps/api/plane/tests/unit/time_tracking/test_export_expiry.py`: the link expires 7 days after `ready`; the expiry task moves a ready export to `expired`.

### Implementation for User Story 7

- [X] T121 [US7] Implement `apps/api/plane/utils/time_tracking/exports.py`: build rows from approved weeks only (SC-006) for a client or project and month; billing rows include date, person, work item, description, hours, bill rate, and amount; payout rows give approved hours times cost rate per contractor, split by currency; record `TimeExportWeek` rows; build the summary with excluded submitted and draft weeks; compute amounts at run time (research.md R-10). Citations: `data-model.md` `TimeExport.kind`, `TimeExport.format`, `TimeExport.period_month` (first day of month), `TimeExport.currency`, and `TimeExportWeek`.
- [X] T122 [P] [US7] Implement `apps/api/plane/utils/time_tracking/export_writers.py`: the billing CSV writer, the Xero-ready CSV writer, and the payout CSV writer, all reading the same row query from `exports.py`.
- [X] T123 [US7] Create `apps/api/plane/bgtasks/time_export_task.py`: status `queued` to `running` to `ready` or `failed`; stores the file through the existing `FileAsset` storage; emails a time-limited link to `requested_by`; sets `link_expires_at` to 7 days after `ready`; an expiry task marks ready exports `expired`. Add the module to `CELERY_IMPORTS` and the beat schedule in `apps/api/plane/settings/common.py`. Depends on T121 and T122.
- [X] T124 [US7] Create `apps/api/plane/app/views/time_tracking/export.py`: `POST /exports/` (202, billing managers and admins only), `GET /exports/`, `GET /exports/{exportId}/`, `POST /exports/{exportId}/mark-sent/` (records `marked_sent_at` and `marked_sent_by`; the weeks in `TimeExportWeek` then cannot be reopened, FR-054). Depends on T121 and T123.
- [X] T125 [P] [US7] Implement `apps/web/store/time-tracking/exports.store.ts`.
- [X] T126 [P] [US7] Create the exports page `apps/web/app/(all)/[workspaceSlug]/(projects)/time/exports/page.tsx`, with a run dialog (kind, format, client or project, month, currency), the list with status and the excluded-weeks summary, and a Mark as sent action with confirmation. This route is not in plan.md, and is added here because export start and view need a screen.
- [X] T127 [P] [US7] Add the US7 strings to `packages/i18n/src/locales/en/time-tracking.json`.

**Checkpoint**: User Story 7 is complete. Exports are approved-only, asynchronous, emailed with expiring links, and mark-as-sent locks their weeks.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Admin UI, cross-cutting behaviour, translations, checks, and end-to-end validation

- [X] T128 [P] Create the workspace time-tracking settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/time-tracking/page.tsx` for default approver, calendar suggestions on or off, rounding (1, 5, 6, 15), and calendar allowlist (FR-057). Uses the endpoint from T018. Admin only.
  - Done: the page, its form (`workspace-time-tracking-settings-form.tsx`), a `workspaceSettings` store, and service methods. The route and nav item are in `apps/web/app/routes/core.ts` and `packages/constants`. The rate card route and the `time/exports` route were not registered before, and are registered now.
- [ ] T129 Update the existing work-item move path in `apps/api/plane/app/views/issue/base.py` so moving a work item sets `TimeEntry.project` on its entries and leaves approval state unchanged (research.md R-12; spec.md Assumptions). Citation: `data-model.md` `TimeEntry.project`.
  - Not done: no work-item move path exists in this codebase. `IssueCreateSerializer` makes `project` read-only (INFRA-1118), and no endpoint changes a work item's project. Built here: `entries.move_work_item_time` (sets `TimeEntry.project` and keeps each week's status and approver, with an `entry_updated` activity per week), called from `IssueViewSet.partial_update` only when the project changes. That call is inert until a move endpoint exists. Building one is outside this task.
- [X] T130 [P] Add web tests with the runner from T005 for the flag: Time navigation and routes are hidden when `TIME_TRACKING_ENABLED` is off, and the money keys are not rendered for members.
- [X] T131 Use the `translate` skill to add every key in `packages/i18n/src/locales/en/time-tracking.json` to each locale's `time-tracking.json`, then run `pnpm --filter=@plane/i18n sync:check --ci`.
  - Done: all 21 locales have `time-tracking.json` with the 315 English leaf keys. `sync:check --ci` exits 0 (every locale 100%, 4,254 keys). The English file used `{{name}}` placeholders, which the ICU runtime (`i18next-icu`) does not interpolate, so they are now `{name}`.
- [X] T132 [P] Verify every new `.py`, `.ts`, and `.tsx` file starts with the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`).
  - Re-checked after T133: 135 new or added files, all carry the header.
- [X] T133 Run `pnpm fix:format`, `pnpm check:lint`, `pnpm check:types`, and in `apps/api` `uv run ruff check .`. Fix all findings.
  - Done: `fix:format` changed no file outside the existing change set. `check:lint` exits 0. Its warnings are in other packages, and oxlint on this feature's JS/TS files reports 0 warnings and 0 errors after two fixes (a spread in `map` in `workspace-settings-menu.tsx`, and an empty anchor in `workspace-menu.test.tsx`). `check:types` exits 0 (26 tasks). `ruff check .` passes.
- [X] T134 Run the migration check (`uv run python manage.py makemigrations --check --dry-run`) and the full backend suite: `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`.
  - Done: `makemigrations --check --dry-run` prints "No changes detected" (exit 0; DB warnings because no host Postgres). Full Docker suite: 2089 passed, 2 failed, 785 warnings, 24m54s. The 380 time-tracking tests pass. The 2 failures are `test_api_permission_parity.py::TestCycleDeleteAndOwner::test_update_without_owner_keeps_owner` and `...test_update_with_null_owner_assigns_requester`. Both return 500 from `plane/api/views/cycle.py:595` (`model_activity.delay`) because the test container cannot reach the Celery broker (`Connection refused`). That path is outside this feature (`cycle.py` and the test file are unchanged). Not run on a clean checkout: reasoned from the traceback, and `git stash` was not used.
- [ ] T135 Walk through `specs/001-time-tracking/quickstart.md` sections 3 and 4 against a running stack. Record each result, and fix gaps in the implementation tasks above.
  - Not done (left open): no running web stack, seeded users or browser exist here, so the section 3 UI scenarios (A to H) were not walked through. Section 4 (public API) is covered by the Docker run: `test_time_tracking_api.py` passes, including 201 with `source: "api"`, `1h 30m` = 90 minutes, and `403` with the project disabled and nothing saved. The unit and contract tests for section 3 behaviour also pass in the same run. No implementation gap was found by these checks. Needs a manual pass on a running stack.

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. Blocks every user story.
- **User stories (Phases 3 to 9)**: depend on Foundational. Each story can start after Foundational. The stories are independent, with these exceptions:
  - US3 (approval) reads entries and their timesheets, so run it after US1 and US2 are merged. Its tests can be written in parallel.
  - US4 converts suggestions through the US1 `entries.py` service, so run it after US1.
  - US5 adds valuation to the US1 entry list and totals, so run it after US1.
  - US6 reports need approved state from US3 and value from US5 for the money columns. Its non-money figures work without them.
  - US7 exports need approved weeks (US3), rates (US5), and `TimeExportWeek` (Foundational). The reopen block in US3 uses `TimeExportWeek`.
- **Polish (Phase 10)**: after the stories it touches. T128 needs T018. T129 needs T008. T131 needs all i18n keys, so run it last.

### Within each story

- Tests are written first and must fail before implementation.
- Services (`utils/time_tracking/`) before views; views before web stores; stores before components; components before the page that uses them.
- Any task that edits the same file as another runs after it, even when it is in a different story.

### Parallel opportunities

- Setup: T002, T003, T004, and T005 run in parallel.
- Foundational: T007, T011, T013, T014, T015, T016, T017, T022, T023, T024, T025, T026, and T027 run in parallel once their dependencies are met. T008 through T010 are sequential.
- Within US1: the tests T028 to T032 run in parallel. The web components T045 to T049 run in parallel after their stores.
- Stories can run in parallel across developers once Foundational is done.

### Parallel example: User Story 1

```text
# Tests together (write first; expect failure):
T028 test_entries.py
T029 test_timers.py
T030 test_time_tracking_timer_app.py
T031 test_time_tracking_entry_app.py
T032 test_time_tracking_api.py

# Web components together after stores (T043, T044):
T045 log-time-form.tsx
T046 totals-bar.tsx
T047 entry-list.tsx
T048 timer-control.tsx
T049 workspace-header-timer.tsx
```

---

## Implementation Strategy

### MVP first (User Story 1 only)

1. Phase 1 (Setup), then Phase 2 (Foundational). This is the largest blocking step.
2. Phase 3 (US1): timer and manual logging, Time tab, public API.
3. Stop and validate with the US1 independent test and quickstart section 3A.
4. Demo: a person logs time on a work item and sees the total.

### Launch set (the three P1 stories)

US1, then US2 and US3. Spec.md treats all three P1 stories as necessary before the weekly approval has anything to approve. Build in priority order, validating each checkpoint.

### Incremental delivery

1. Foundation, then US1 (MVP).
2. Add US2 (timesheet grid, CSV import).
3. Add US3 (submit, approve, lock). With US1 and US2 this is the P1 launch set.
4. Add US4 and US5 (P2): calendar suggestions and rates. US5 unlocks value on the Time tab for billing managers.
5. Add US6 (P2): reports.
6. Add US7 (P3): exports.
7. Polish: settings page, move behaviour, translations, checks.

Each increment is independently testable, and each one leaves the app in a working state.

---

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task.
- Each user story phase has a checkpoint: stop there to validate that story on its own.
- Commit each task or logical group. Commit the migration with `migrations_lockfile.txt` (T010) and `pyproject.toml` with `uv.lock` (T001).
- Do not hand-edit `apps/api/migrations_lockfile.txt`.
- Keep spec documents (spec.md, plan.md, research.md, data-model.md, quickstart.md, contracts/, tasks.md) in their Spec Kit file names and format.
