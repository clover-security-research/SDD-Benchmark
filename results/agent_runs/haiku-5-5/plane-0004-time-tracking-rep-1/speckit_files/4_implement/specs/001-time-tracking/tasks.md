# Tasks: Time Tracking (Worklogs, Timesheets & Billable Reports)

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and `plan.md` (Testing, Constitution Check) and `quickstart.md` (section 4) scope unit, contract and Vitest tests, including the per-role rate privacy matrix (SC-004).

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be built, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Each task names exact file paths. Field citations use the form (`data-model.md` `Entity.field`).

## Conventions for every task

- Backend paths are under `apps/api/`, web paths under `apps/web/`, shared packages under `packages/`.
- Every new `.py`, `.ts` and `.tsx` file starts with the header in `COPYRIGHT.txt` (`COPYRIGHT_CHECK.md`).
- Every user-visible string goes into the `time-tracking` i18n namespace. `en` is the source; adding a key means adding it to all locales through the `translate` skill and passing `pnpm --filter=@plane/i18n sync:check` (`AGENTS.md`, Translations). This applies to each story's strings as well as Phase 2.
- Backend dependencies use `uv` (`apps/api/pyproject.toml` and `apps/api/uv.lock` are committed together).
- Migrations are generated with `makemigrations`; `apps/api/migrations_lockfile.txt` is never edited by hand.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, package skeletons and test tooling that every later phase uses

- [X] T001 Add `icalendar` at the newest exact version that supports Python 3.12 with `cd apps/api && uv add icalendar==<version>`; commit `apps/api/pyproject.toml` and `apps/api/uv.lock` together (research R11)
- [X] T002 Add `recurring-ical-events` at an exact version that supports Python 3.12 with `cd apps/api && uv add recurring-ical-events==<version>` in the same pyproject and lock change (research R11; depends on T001, same files)
- [X] T003 [P] Create the package `apps/api/plane/utils/time_tracking/__init__.py` and the test package `apps/api/plane/tests/unit/time_tracking/__init__.py` (add `__init__.py` only where sibling test packages use one)
- [X] T004 [P] Add Vitest to `packages/utils`: `vitest` as a devDependency from the pnpm catalog, a `test` script (`vitest run`) in `packages/utils/package.json`, and `packages/utils/vitest.config.ts` modelled on `packages/blocks` (quickstart section 4)
- [X] T005 [P] Create `packages/types/src/time-tracking/index.ts` and re-export it from the types package entry point (plan.md, Source Code)
- [X] T006 [P] Create `packages/blocks/src/time-tracking/index.ts` and add a `./time-tracking` subpath export to `packages/blocks/package.json` following the existing subpath exports (AGENTS.md, Components)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, pure rules, error vocabulary, privacy serializers, route modules and web wiring that every user story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Backend: switch, errors, rules

- [X] T007 Create `apps/api/plane/utils/time_tracking/feature_flag.py` with `is_time_tracking_enabled_for_instance()` reading `ENABLE_TIME_TRACKING` through `get_configuration_value`, default `"1"` (research R1; pattern in `apps/api/plane/authentication/views/app/check.py`)
- [X] T008 Create `apps/api/plane/app/permissions/time_tracking.py` with a `TimeTrackingFeatureEnabled` permission that returns 404 with `error_code` `FEATURE_DISABLED` when the switch is off (R1; app-api.md, Error codes); depends on T007
- [X] T009 [P] Create `apps/api/plane/utils/time_tracking/errors.py` with `TimeTrackingError(error_code, status, message)` for every code in app-api.md "Error codes", and a DRF exception handler that returns `{"error_code", "error"}`; messages for work items the caller cannot see must not reveal details (app-api.md, Conventions)
- [X] T010 [P] Expose the instance switch to the web app in the instance configuration response, next to existing flags such as `ENABLE_SIGNUP` (locate where those are returned under `apps/api/plane/license` or `apps/api/plane/authentication`); depends on T007
- [X] T011 [P] Create `apps/api/plane/utils/time_tracking/duration.py`: parse `1h 30m`, `1.5`, `90m` and `90` into whole minutes; refuse values below 1 or above 1440 with `ENTRY_LENGTH_INVALID` (`data-model.md` `TimeEntry.duration_minutes`); round up to the next multiple of the step, where step is one of 1, 5, 6 or 15 (`data-model.md` `TimeTrackingSettings.rounding_minutes`; R4). All steps divide 1440, so rounding cannot pass the upper bound. Also `format_minutes()` returning `1h 30m` (spec US1, acceptance 2)
- [X] T012 [P] Create `apps/api/plane/utils/time_tracking/weeks.py`: Monday week start and end for a local date in the person's `Profile.user_timezone` (default UTC), and validation that a `week` parameter is a Monday (R5, FR-008; canonical key `data-model.md` `Timesheet.week_start`)
- [X] T013 [P] Create `apps/api/plane/utils/time_tracking/visibility.py`: `can_see_rates(user, workspace)` true for workspace admins (role 20) and for `TimeBillingManager` rows (`data-model.md` `TimeBillingManager.workspace_member`, `TimeBillingManager.workspace`); `visible_project_ids(user, workspace)` returns the caller's project memberships, or all projects for admins and billing managers (R8, R9, FR-039)

### Backend: models and migration

- [X] T014 Create `apps/api/plane/db/models/time_tracking.py` with the work-log and week models `TimeEntry`, `RunningTimer`, `Timesheet`, `TimesheetRow` and `TimeActivity`, all extending `BaseModel` with the constraints and indexes in data-model.md (Models; "Indexes and constraints summary"). Cite each constrained field: `TimeEntry.issue`, `TimeEntry.user`, `TimeEntry.timesheet`, `TimeEntry.entry_date`, `TimeEntry.duration_minutes` (check constraint), `TimeEntry.description`, `TimeEntry.is_billable`, `TimeEntry.source`, `TimeEntry.calendar_suggestion`; `RunningTimer.user` (unique), `RunningTimer.issue`, `RunningTimer.started_at`, `RunningTimer.description`, `RunningTimer.is_billable`; `Timesheet.week_start` (unique with workspace and user), `Timesheet.status`, `Timesheet.approver`, `Timesheet.submitted_at`, `Timesheet.submitted_by`, `Timesheet.approved_at`, `Timesheet.approved_by`, `Timesheet.rejection_reason`, `Timesheet.locked_by_export`, `Timesheet.last_viewed_at`; `TimesheetRow.timesheet`, `TimesheetRow.issue` (unique together); `TimeActivity.verb`, `TimeActivity.field`, `TimeActivity.old_value`, `TimeActivity.new_value`, `TimeActivity.comment`. Use string references for models defined in T015 (`CalendarSuggestion`, `TimeExport`)
- [X] T015 Add the settings, rate, feed, report and export models to `apps/api/plane/db/models/time_tracking.py`: `TimeTrackingSettings`, `ProjectTimeSettings`, `TimeBillingManager`, `CalendarFeed`, `CalendarSuggestion`, `TimeRate`, `SavedTimeReport`, `TimeExport` (data-model.md Models; depends on T014, same file). Cite each constrained field: `TimeTrackingSettings.workspace`, `TimeTrackingSettings.default_approver`, `TimeTrackingSettings.rounding_minutes`, `TimeTrackingSettings.suggestions_enabled`, `TimeTrackingSettings.network_calendar_hosts`; `ProjectTimeSettings.project`, `ProjectTimeSettings.client_name`, `ProjectTimeSettings.billable_by_default`; `TimeBillingManager.workspace`, `TimeBillingManager.workspace_member`; `CalendarFeed.workspace`, `CalendarFeed.user`, `CalendarFeed.encrypted_url`, `CalendarFeed.host`, `CalendarFeed.last_success_at`, `CalendarFeed.last_attempt_at`, `CalendarFeed.last_error_status`, `CalendarFeed.last_error_excerpt`, `CalendarFeed.consecutive_failures`, `CalendarFeed.is_paused`, `CalendarFeed.next_sync_allowed_at`, `CalendarFeed.last_timesheet_view_at`; `CalendarSuggestion.feed`, `CalendarSuggestion.external_key`, `CalendarSuggestion.title`, `CalendarSuggestion.starts_at`, `CalendarSuggestion.ends_at`, `CalendarSuggestion.duration_minutes`, `CalendarSuggestion.suggested_issue`, `CalendarSuggestion.status`, `CalendarSuggestion.converted_entry`; `TimeRate.user`, `TimeRate.project`, `TimeRate.bill_rate`, `TimeRate.cost_rate`, `TimeRate.currency`, `TimeRate.effective_from`; `SavedTimeReport.name`, `SavedTimeReport.definition`, `SavedTimeReport.kind`; `TimeExport.kind`, `TimeExport.scope`, `TimeExport.run_by`, `TimeExport.run_at`, `TimeExport.exporter_history`, `TimeExport.timesheets`, `TimeExport.totals_snapshot`, `TimeExport.marked_sent_at`, `TimeExport.marked_sent_by`. Money columns use `DecimalField(max_digits=12, decimal_places=2)`
- [X] T016 Export all new models from `apps/api/plane/db/models/__init__.py` (depends on T014, T015)
- [X] T017 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n time_tracking`, which produces `apps/api/plane/db/migrations/0126_time_tracking.py` and rewrites `apps/api/migrations_lockfile.txt`; commit both (depends on T016; AGENTS.md, Migrations)

### Backend: activity, serializers, routes

- [X] T018 [P] Create `apps/api/plane/utils/time_tracking/activity.py` with `record_entry_activity()` and `record_week_activity()` writers for `TimeActivity` (FR-053). Changed-field values are JSON in `TimeActivity.field`, `TimeActivity.old_value` and `TimeActivity.new_value`, and they never contain rates or amounts. `TimeActivity.issue` is set for entry events, `TimeActivity.timesheet` for week events, and `TimeActivity.project` and `TimeActivity.actor` are optional (depends on T014)
- [X] T019 [P] Create `apps/api/plane/app/serializers/time_tracking.py` with two serializer families (R8): viewer serializers with no money keys, and privileged serializers that add `bill_rate`, `cost_rate`, `value`, `cost`, `margin` and `rate_status`. Privileged keys come from `TimeRate.bill_rate`, `TimeRate.cost_rate` and `TimeRate.currency`. A missing rate is `null`, never zero (FR-038). Views must never strip fields from a shared serializer
- [X] T020 [P] Create `apps/api/plane/api/serializers/time_entry.py` for the public API. It has no rate fields at all (public-api.md; FR-037). Accept `duration` text or `duration_minutes` integer, and reject both together with `ENTRY_LENGTH_INVALID`
- [X] T021 [P] Create `apps/api/plane/app/urls/time_tracking.py` and `apps/api/plane/api/urls/time_entry.py`, and register them in `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/api/urls/__init__.py` (empty route lists; routes are added per story)

### Backend: foundational unit tests

- [X] T022 [P] Create `apps/api/plane/tests/unit/time_tracking/test_duration.py`: grammar forms, bounds 1 and 1440, ceiling rounding (7 becomes 15 at step 15), and 1440 staying 1440 at every step (depends on T011)
- [X] T023 [P] Create `apps/api/plane/tests/unit/time_tracking/test_weeks.py` and `test_visibility.py`: Monday boundaries in several timezones, a non-Monday `week` is refused, and admins and billing managers see all projects (depends on T012, T013)
- [X] T024 [P] Create `apps/api/plane/tests/unit/time_tracking/test_feature_flag.py`: default on, `0` disables, and the 404 `FEATURE_DISABLED` response (depends on T007, T008)

### Frontend: i18n, types, services, store

- [X] T025 Create the `time-tracking` namespace source file `packages/i18n/src/locales/en/time-tracking.json` with the Phase 2 strings, and register the namespace wherever namespaces are listed in `packages/i18n/src`
- [X] T026 Add the same keys to the 19 other locale folders (bg, cs, de, es, fr, id, it, ja, ka-ge, ko, nl, pl, pt-BR, ro, ru, sk, tr-TR, ua, vi-VN, zh-CN, zh-TW) using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check` (depends on T025)
- [X] T027 [P] Write the shared payload types in `packages/types/src/time-tracking/`: entries, timer, timesheet, calendar, approvals, reports, exports and the error code union. Keep the privileged types (`value`, `cost`, `margin`, `bill_rate`, `cost_rate`, `rate_status`) in a separate `privileged.ts` (FR-037; depends on T005)
- [X] T028 [P] Create `apps/web/services/time-tracking/base.service.ts` extending the existing `APIService` used by other `apps/web/services/*.service.ts`, with a helper for `workspaces/<slug>/time-tracking/` URLs
- [X] T029 Create `apps/web/store/time-tracking/time-tracking.store.ts` (MobX, following `apps/web/store/` conventions) that holds the instance switch from T010, and wire it into `apps/web/store/root.store.ts` (depends on T010, T028). Time tab and timesheet route are hidden when the switch is off (quickstart section 2)

**Checkpoint**: Foundation ready. The models, migration, rules, error vocabulary, route modules and web wiring exist, and user story work can start.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: A member or guest with time tracking enabled can run a timer or enter time by hand on a work item. The Time tab shows totals and entries, with value hidden until the rate work in US5.

**Independent Test**: Turn on time tracking for a project, open a work item, start a timer, stop it, and log one manual entry. Confirm the Time tab shows both entries with correct totals, and that everyone who can open the work item sees them.

### Tests for User Story 1

- [X] T030 [P] [US1] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_entries.py`: a manual `1h 30m` entry is stored as 90 minutes; `TIME_TRACKING_DISABLED` when the project is off; archived and closed items accept entries; a member edits only their own entries; a project admin logs time for others; time-summary is visible to member and guest with no money keys
- [X] T031 [P] [US1] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_timer.py`: start and stop; a second start stops and saves the first and returns `stopped_entry`; `TIMER_STOP_FAILED` creates no new timer (mock the save failure); stop accepts a duration override; a timer over 1440 minutes is saved at 1440 and recorded as `timer_auto_stopped`
- [X] T032 [P] [US1] Unit test in `apps/api/plane/tests/unit/time_tracking/test_entry_rules.py`: self-only logging for members and guests, any user for project admins, refusal in an approved week, billable default taken from `ProjectTimeSettings.billable_by_default`, and rounding applied on save
- [X] T033 [P] [US1] Contract test in `apps/api/plane/tests/contract/api/test_time_entry_api.py`: the public API list, create, edit, delete and timer endpoints match the app rules and error codes, and no response includes a rate key (public-api.md)

### Implementation for User Story 1 (backend)

- [X] T034 [US1] Create `apps/api/plane/utils/time_tracking/entry_service.py` with create, update and soft-delete for entries. It enforces: time tracking on for the project (`Project.is_time_tracking_enabled`, `TIME_TRACKING_DISABLED`); the author only, or a project admin for anyone in the project (`TimeEntry.user`, `TimeEntry.issue`); no change in an approved week (`Timesheet.status`, `WEEK_APPROVED`); description length (`TimeEntry.description`); local date from the person's timezone (`TimeEntry.entry_date`); get-or-create of the week (`TimeEntry.timesheet`); caller-set `TimeEntry.source`; `TimeEntry.is_billable` defaulting from `ProjectTimeSettings.billable_by_default`; audit fields; activity through T018. Archived and closed items are accepted (FR-003). Depends on T011, T012, T014, T018
- [X] T035 [US1] Create `apps/api/plane/utils/time_tracking/timer_service.py` with start and stop. Start runs in one transaction: lock the caller's timer row with `select_for_update`, save the previous timer as a `TimeEntry` with source `timer`, then create the new one. If saving fails, raise `TIMER_STOP_FAILED` and create nothing. The entry date is the local start date (R5). Cite `RunningTimer.user`, `RunningTimer.issue`, `RunningTimer.started_at`, `RunningTimer.description` and `RunningTimer.is_billable`. Depends on T034
- [X] T036 [US1] Create `apps/api/plane/bgtasks/time_tracking_timer_task.py`: a Celery task that runs every 5 minutes, stops timers running longer than 1440 minutes, saves them at exactly 1440, records `timer_auto_stopped` and notifies the person. It checks the feature switch first (R13). Depends on T035
- [X] T037 [US1] Register the 5-minute schedule for T036 in `apps/api/plane/celery.py` (depends on T036)
- [X] T038 [US1] Implement the time-tab summary in `apps/api/plane/utils/time_tracking/summary.py`: totals (logged, `estimate_minutes` only when the project uses estimates, `remaining_minutes` may be negative) and entries newest first, serialized with the viewer serializer from T019 (FR-006). The `value` key is added in T093. Depends on T019
- [X] T039 [US1] Create `apps/api/plane/app/views/time_tracking/entry.py` (time-summary GET; time-entries POST, PATCH and DELETE returning 204) and `apps/api/plane/app/views/time_tracking/timer.py` (GET timer; POST start; POST stop). Use the feature-switch permission (T008) and the existing `allow_permission` conventions. Add the routes to `apps/api/plane/app/urls/time_tracking.py` (app-api.md sections 1 and 2). Depends on T034, T035, T038
- [X] T040 [US1] Create `apps/api/plane/api/views/time_entry.py` and add routes to `apps/api/plane/api/urls/time_entry.py` for the entry list, create, edit and delete, and for timer get, start and stop. Use the same services and the serializers from T020 with source `api` (FR-007; public-api.md). Depends on T034, T035, T020

### Implementation for User Story 1 (frontend and shared packages)

- [X] T041 [P] [US1] Create `packages/utils/src/time-tracking/duration.ts` with the same grammar as T011, and `packages/utils/src/time-tracking/duration.test.ts` with Vitest cases for each form and bound (depends on T004)
- [X] T042 [P] [US1] Create the composites `packages/blocks/src/time-tracking/totals-bar.tsx` (logged, estimate where used, remaining) and `packages/blocks/src/time-tracking/timer-control.tsx`, using `@makeplane/propel` primitives and the `time-tracking` keys (depends on T006, T025)
- [X] T043 [P] [US1] Create `apps/web/services/time-tracking/entry.service.ts` and `apps/web/services/time-tracking/timer.service.ts` extending `base.service.ts` for app-api.md sections 1 and 2 (depends on T028)
- [X] T044 [US1] Create `apps/web/store/time-tracking/timer.store.ts`: one running timer per person. Starting timer B stops A in the UI using the server's `stopped_entry`, and the state survives reload through `GET timer/` (Story 1.3; FR-002). Depends on T029, T043
- [X] T045 [P] [US1] Create `apps/web/components/time-tracking/timer-stop-form.tsx`: an editable duration preset from the elapsed time and rounding, a description field, and a billable toggle defaulting to the project setting (Story 1.1). Depends on T042, T044
- [X] T046 [P] [US1] Create `apps/web/components/time-tracking/manual-entry-form.tsx` that accepts `1h 30m`, `1.5`, `90m` and a date, with a live preview from `duration.ts` (Story 1.2). Depends on T041, T043
- [X] T047 [US1] Create `apps/web/components/time-tracking/work-item-time/entries-list.tsx`: entries newest first, each with avatar, date, duration, description and billable state. There is no value column (SC-004). Depends on T043
- [X] T048 [US1] Add the Time tab to `apps/web/components/issues/issue-detail/main-content.tsx` next to `IssueActivity`, with the totals bar, timer control, manual form and entries list. Hide it when the instance switch (T029) or the project toggle is off. The empty state reuses `packages/blocks/src/empty-state/assets/horizontal-stack/worklog.tsx`. Depends on T042, T045, T046, T047

**Checkpoint**: User Story 1 is fully functional and testable on its own. Time can be logged by timer, by hand and through the public API, and the Time tab shows it.

---

## Phase 4: User Story 2 - Fill in a weekly timesheet (Priority: P1)

**Goal**: A person sees Monday to Sunday for their current week across all projects, adds rows by search or pasted link, enters hours in cells, and imports a CSV.

**Independent Test**: Open the current week's timesheet, paste a work-item link for a visible item, enter hours on two days, reload, and confirm the row and hours remain and appear on the item's Time tab.

**Story dependency**: Uses the entries from US1.

### Tests for User Story 2

- [X] T049 [P] [US2] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_timesheet.py`: an empty current week; a row added by link, identifier or ID is the same row; an invisible item and a missing item return the same `WORK_ITEM_NOT_FOUND` message; rows persist with no hours; `ROW_HAS_ENTRIES` on removal; a cell PUT creates or updates the timesheet-sourced entry; `CELL_BELOW_OTHER_SOURCES`; the cell shows the sum of sources; last write wins
- [X] T050 [P] [US2] Unit test in `apps/api/plane/tests/unit/time_tracking/test_work_item_resolver.py`: link, identifier and ID inputs resolve, and invalid input does not resolve
- [X] T051 [P] [US2] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_csv_import.py`: valid rows are imported; an unknown identifier is listed in `unresolved` with status 207 and is not dropped
- [X] T052 [P] [US2] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_work_item_search.py`: items assigned, created, commented on or logged in the last 30 days are suggested; older items are not; results are visibility-checked

### Implementation for User Story 2

- [X] T053 [P] [US2] Create `apps/api/plane/utils/time_tracking/work_item_resolver.py`: resolve a work-item link (for example `/browse/KF-142/`), an identifier through `ProjectIdentifier` and `Issue.sequence_id`, or a work-item ID. Results are visibility-checked, and a missing and an invisible item return one message (FR-010). The same resolver serves the grid, API and CSV import
- [X] T054 [P] [US2] Create `apps/api/plane/utils/time_tracking/work_item_search.py`: recent items (assigned, created, commented on or logged on in 30 days) matched on identifier or title, visibility-checked (FR-015)
- [X] T055 [US2] Create `apps/api/plane/utils/time_tracking/timesheet_service.py`: get-or-create the week and update `Timesheet.last_viewed_at`; derive rows from the week's entries (FR-009); store `TimesheetRow` rows (`TimesheetRow.issue`, `TimesheetRow.timesheet`); add a row through T053; remove a stored row, refused with `ROW_HAS_ENTRIES` when the item has entries that week; set a cell (R18) under `select_for_update`, where the total is the sum over sources, the adjustment goes to the `timesheet`-source entry (`TimeEntry.source`, `TimeEntry.duration_minutes`, `TimeEntry.entry_date`), and a total below timer and manual minutes gives `CELL_BELOW_OTHER_SOURCES`; refuse in an approved week (`WEEK_APPROVED`). Depends on T053, T034
- [X] T056 [P] [US2] Create `apps/api/plane/utils/time_tracking/csv_import.py`: read `identifier`, `link` or `issue_id`, `entry_date`, `duration` and `description`; resolve through T053; create entries through T034; return `{imported, unresolved: [{line, reason}]}` (FR-014). Depends on T053, T034
- [X] T057 [US2] Create `apps/api/plane/app/views/time_tracking/timesheet.py` with GET timesheets, POST rows, DELETE rows (204), PUT cells, POST import-csv (multipart) and GET work-items/search (app-api.md section 3). Add the routes. The `suggestions` field stays empty until US4. Depends on T054, T055, T056
- [X] T058 [P] [US2] Create `apps/web/services/time-tracking/timesheet.service.ts` for timesheet, rows, cells, import and search (depends on T028)
- [X] T059 [US2] Create `apps/web/store/time-tracking/timesheet.store.ts` for the current week, rows and cell values, refreshing after each save (depends on T029, T058)
- [X] T060 [P] [US2] Create `apps/web/components/time-tracking/timesheet/add-row-control.tsx`: search on title or identifier (FR-015), and paste of a link, identifier or ID, resolved on the server (FR-010). Depends on T058
- [X] T061 [P] [US2] Create `apps/web/components/time-tracking/timesheet/timesheet-grid.tsx`: Monday to Sunday columns, rows showing identifier, title, state, priority and project, hour cells, day totals and week total. Depends on T059
- [X] T062 [P] [US2] Create `apps/web/components/time-tracking/timesheet/csv-import-dialog.tsx`, which shows the imported count and lists unresolved rows. Depends on T058
- [X] T063 [US2] Create the route `apps/web/app/(all)/[workspaceSlug]/time-tracking/timesheet/page.tsx`, following existing route file conventions, and wire the add-row control, grid and import dialog. It is hidden when the instance switch is off (T029). Depends on T060, T061, T062

**Checkpoint**: User Stories 1 and 2 both work independently. Rows and hours appear on the timesheet and on the item's Time tab.

---

## Phase 5: User Story 3 - Submit a week and approve it (Priority: P2)

**Goal**: A person submits a week and sees who approves it first. The approver approves, rejects with a reason, or approves several at once. Approved weeks are locked, and only a workspace admin can reopen one, and only if no sent export covers it.

**Independent Test**: Log time in one week, submit it, confirm the approver is shown and notified, approve it as that approver, and confirm the author can no longer edit the entries. Then reopen the week as a workspace admin and confirm the entries are editable again.

**Story dependency**: Uses US1 (entries) and US2 (timesheet).

### Tests for User Story 3

- [X] T064 [P] [US3] Unit test in `apps/api/plane/tests/unit/time_tracking/test_approval_routing.py`: the most-minutes project's lead wins; a tie goes to the project of the most recent entry; a lead who is the author falls back to the default approver; no lead falls back to the default; no default falls back to all admins (`approver_is_fallback_admins`); a default that is not an active member is skipped
- [X] T065 [P] [US3] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_approvals.py`: zero-hour submit is accepted; the approver is shown before submit; reject needs a reason; a rejected week returns to draft and its approver is recalculated on resubmit; the routed approver approves; the author gets `SELF_APPROVAL_NOT_ALLOWED`; others get `NOT_APPROVER`; edits in an approved week give `WEEK_APPROVED`; Approve selected reports partial failures; reopen is admin-only; reopen with a sent export gives `WEEK_LOCKED_BY_EXPORT`; comments and activity are recorded
- [X] T066 [P] [US3] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_issue_delete.py`: deleting a work item with approved time gives 409 with a message that points to the time, and the item is kept. Bulk delete is refused too (quickstart, open items)

### Implementation for User Story 3

- [X] T067 [P] [US3] Create `apps/api/plane/utils/time_tracking/approval.py` with `route_approver(timesheet)` (R6, FR-025). It counts minutes per project for the week, using the tie-break by most recent entry. It takes the project lead (`Project.project_lead`), or falls back to `TimeTrackingSettings.default_approver` when the lead is missing or is the author. If nothing applies, the route is all workspace admins. Cite `Timesheet.approver` (set on submit, FR-026) and `TimeTrackingSettings.default_approver`. Depends on T014, T015
- [X] T068 [US3] Create `apps/api/plane/utils/time_tracking/approval_service.py`: submit (from draft or rejected; zero hours allowed; sets `Timesheet.submitted_at` and `Timesheet.submitted_by`; routes the approver; clears `Timesheet.rejection_reason`); approve (sets `Timesheet.approved_at` and `Timesheet.approved_by`; the routed approver or an admin, never the author); reject (requires `Timesheet.rejection_reason` and returns `Timesheet.status` to draft); reopen (admin only; refused when `Timesheet.locked_by_export` is set; returns to submitted); approve-selected (each week in its own transaction, failures reported). Re-route a stored approver who has left (spec, Assumptions). Write activity through T018. The state machine is in data-model.md (Timesheet). Depends on T067, T018
- [X] T069 [P] [US3] Create `apps/api/plane/bgtasks/time_tracking_notification_task.py`: in-app notifications through the existing `Notification` model and emails through the existing email pipeline for submit, approve and reject (FR-027). The feed-paused notice is added in T085. Depends on T014
- [X] T070 [US3] Create `apps/api/plane/app/views/time_tracking/approval.py`: GET approvals queue (routed to the viewer, or all submitted weeks for admins; re-routed on read; grouped by project; no money keys; FR-034), approve, reject, approve-selected, reopen, comments and week activity. Add submit to `timesheet.py`. Add the routes. Depends on T068, T069, T019
- [X] T071 [US3] Modify `apps/api/plane/app/views/issue/base.py`: refuse work-item deletion when the item has entries in an approved week, with 409 and a message that points to the time. Otherwise deletion goes ahead and its entries are soft-deleted with it. The same check applies to bulk delete (FR-032; R16). Depends on T014

### Implementation for User Story 3 (frontend)

- [X] T072 [P] [US3] Create `apps/web/services/time-tracking/approval.service.ts` (depends on T028)
- [X] T073 [US3] Create `apps/web/components/time-tracking/approvals/submit-panel.tsx`: shows "Goes to: <name>" before submit, shows the fallback text when all admins receive it, and allows zero-hour submit (FR-026). Depends on T072, T059
- [X] T074 [US3] Create `apps/web/components/time-tracking/approvals/approvals-queue.tsx` with `apps/web/store/time-tracking/approval.store.ts`: person, total hours, billable hours and entries grouped by project; approve; reject with a required reason; Approve selected with a per-week failure list. Depends on T072
- [X] T075 [P] [US3] Create the route `apps/web/app/(all)/[workspaceSlug]/time-tracking/approvals/page.tsx`. Depends on T074
- [X] T076 [P] [US3] In the timesheet grid, show the rejection reason and status, and disable cell edits with a locked banner for approved weeks. Depends on T061

**Checkpoint**: User Stories 1 to 3 work independently. A week can be submitted, approved, rejected and reopened, and approved weeks are locked.

---

## Phase 6: User Story 4 - Calendar suggestions (Priority: P2)

**Goal**: A person connects an ICS feed. Timed events in the visible and previous week become suggestions in the timesheet, pre-filled from an identifier when one exists. Clicking converts a suggestion into an entry. Failures show their status and excerpt.

**Independent Test**: Connect a test feed with one event containing `KF-142` and one all-day event. Confirm only the first appears as a suggestion pre-filled with KF-142, that clicking it creates an entry, and that an invalid address shows the HTTP status and the start of the response.

**Story dependency**: Uses US1 (entries) and US2 (timesheet grid).

### Tests for User Story 4

- [X] T077 [P] [US4] Unit test in `apps/api/plane/tests/unit/time_tracking/test_calendar_ics.py` with fixture ICS files: timed events are kept; all-day events are dropped; `TRANSP:TRANSPARENT` events are dropped; a midnight-spanning event is split per day; `KF-142` is extracted from the title or description; a recurring event with an exception is read as the feed defines it
- [X] T078 [P] [US4] Unit test in `apps/api/plane/tests/unit/time_tracking/test_calendar_fetch.py` with the pinned fetch mocked: failures record status or error name and an excerpt of at most 2 KB; more than 5 redirects fails; the 20-second timeout and 5 MB cap are applied; a listed host skips the public-address check and an unlisted one does not; each redirect target is checked; the stored URL is encrypted and responses carry only the host (FR-016, FR-021, FR-022)
- [X] T079 [P] [US4] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_calendar.py`: an invalid scheme gives `CALENDAR_FEED_INVALID`; a private unlisted host gives `CALENDAR_FEED_BLOCKED`; suggestions off gives `CALENDAR_SUGGESTIONS_OFF`; a second sync within a minute gives 429 with `next_allowed_at`; convert creates an entry with source `calendar` and the event duration, and removes the suggestion; dismiss returns 204; disconnect removes the address and unconverted suggestions; 10 consecutive failures pause the feed and notify; the full address never appears in any response

### Implementation for User Story 4

- [X] T080 [P] [US4] Create `apps/api/plane/utils/time_tracking/calendar_ics.py` (R11): parse with `icalendar`, expand with `recurring-ical-events` over the previous and current visible week, keep timed events that are not free, split across days in the window, and extract an identifier from the title or description with the work-item identifier pattern (FR-019). Set `external_key` from UID, recurrence-id and start. Denormalised `CalendarSuggestion.workspace` and `CalendarSuggestion.user` are set from the feed. Cite `CalendarSuggestion.external_key`, `CalendarSuggestion.title`, `CalendarSuggestion.starts_at`, `CalendarSuggestion.ends_at`, `CalendarSuggestion.duration_minutes` and `CalendarSuggestion.suggested_issue`, with the unique (feed, external key) rule. Depends on T001, T002, T015
- [X] T081 [P] [US4] Create `apps/api/plane/utils/time_tracking/calendar_fetch.py` (R10): call `pinned_fetch_following_redirects` in `apps/api/plane/utils/url_security.py` with `allowed_hosts` from `TimeTrackingSettings.network_calendar_hosts`, a 20-second timeout and 5 redirects, then `read_capped_body` with a 5 MB cap. Return the HTTP status or error name, and the first 2 KB of the body. Logs must not include the query string (R12). Depends on T015
- [X] T082 [US4] Create `apps/api/plane/utils/time_tracking/calendar_feed_service.py`: connect (validate scheme and host; `encrypt_data` from `apps/api/plane/license/utils/encryption.py` into `CalendarFeed.encrypted_url`; store only the host in `CalendarFeed.host`). Sync now is limited to one per minute through `CalendarFeed.next_sync_allowed_at`. Record `CalendarFeed.last_success_at`, `CalendarFeed.last_attempt_at`, `CalendarFeed.last_error_status` and `CalendarFeed.last_error_excerpt`. Reset `CalendarFeed.consecutive_failures` on success, and set `CalendarFeed.is_paused` at 10. Disconnect deletes the feed and its unconverted suggestions. Convert creates a `TimeEntry` with `TimeEntry.source` calendar, sets `TimeEntry.calendar_suggestion`, and sets `CalendarSuggestion.status` and `CalendarSuggestion.converted_entry`. Require a work item when `CalendarSuggestion.suggested_issue` is null. Dismiss hides a suggestion. Refuse when `TimeTrackingSettings.suggestions_enabled` is off. Write activity through T018. Depends on T080, T081, T034, T018
- [X] T083 [US4] Create `apps/api/plane/bgtasks/time_tracking_calendar_sync_task.py`: runs every 15 minutes for unpaused feeds whose owner has `CalendarFeed.last_timesheet_view_at` within 7 days. It also handles on-demand reads and prunes suggestions outside the visible and previous week. It checks the feature switch (R13). Depends on T082
- [X] T084 [US4] Register the 15-minute schedule for T083 in `apps/api/plane/celery.py` (depends on T083, T037)
- [X] T085 [US4] Create `apps/api/plane/app/views/time_tracking/calendar.py`: feed GET, PUT and DELETE; sync POST (202, or 429 `CALENDAR_SYNC_TOO_SOON`); suggestions GET with `?week=`; convert POST; dismiss POST (app-api.md section 5). Add the routes. Include `suggestions` in the timesheet response in `timesheet.py`. Send a notification when a feed is paused (FR-023). Depends on T082, T069
- [X] T086 [P] [US4] Create `apps/web/services/time-tracking/calendar.service.ts` (depends on T028)
- [X] T087 [US4] Create `apps/web/components/time-tracking/calendar/calendar-panel.tsx`: paste an ICS address; show the host only, last successful sync, last attempt, HTTP status or error name, and the first 2 KB of the response; Sync now with its "next allowed" message; disconnect confirmation; and the message for suggestions turned off (Story 8.4). Depends on T086
- [X] T088 [P] [US4] Create `apps/web/components/time-tracking/timesheet/suggestion-chip.tsx`: a grey chip in the day column, pre-filled with the work item or prompting the person to pick one. Clicking converts it (Story 4.5). Depends on T086, T061
- [X] T089 [US4] Wire the calendar panel and suggestion chips into the timesheet route and grid (depends on T063, T087, T088)

**Checkpoint**: User Stories 1 to 4 work independently. Suggestions can be read, converted and dismissed, and failures are visible to the person.

---

## Phase 7: User Story 5 - Rate card and private rates (Priority: P2)

**Goal**: Billing managers and workspace admins maintain bill and cost rates with effective dates and project overrides. Entries are valued at the rate in effect on their date. Rates and anything derived from them stay hidden from everyone else.

**Independent Test**: As a billing manager, set a bill rate for one person with an effective date. Log time before and after that date and confirm each entry is valued correctly. As a member and as a guest, confirm no screen, column, response or export shows a rate or cost.

**Story dependency**: Uses US1 (entries) and US3 (approvals list, for `?include=value`).

### Tests for User Story 5

- [X] T090 [P] [US5] Unit test in `apps/api/plane/tests/unit/time_tracking/test_rates.py`: before the first effective date there is no rate (null, not zero); a project override beats the default; the latest effective date wins; the Python and SQL resolutions agree
- [X] T091 [P] [US5] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_rate_privacy.py`: a role matrix for member, guest, billing manager and admin across time-summary, timesheets, approvals, calendar and rates. Non-privileged responses have no `value`, `cost`, `margin`, `bill_rate`, `cost_rate` or `rate_status` key. Member and guest get `RATE_ACCESS_DENIED` on rate endpoints. T108 and T099 extend this matrix to reports and exports

### Implementation for User Story 5

- [X] T092 [P] [US5] Create `apps/api/plane/utils/time_tracking/rates.py` (R7): resolve the rate for an entry as the latest project override with `TimeRate.effective_from` on or before the entry date, otherwise the latest default, otherwise null. Scope by `TimeRate.workspace`, `TimeRate.user` and `TimeRate.project` (null means default). `TimeRate.bill_rate` is non-negative. `TimeRate.cost_rate` is used for defaults only. `TimeRate.currency` is never converted. Provide a SQL annotation with `Subquery` and `OuterRef` for lists and reports. Depends on T015
- [X] T093 [US5] Create `apps/api/plane/app/views/time_tracking/rate.py`: GET and POST rates; PATCH and DELETE by id. Every endpoint checks `can_see_rates` and returns `RATE_ACCESS_DENIED` otherwise. A duplicate with the same user, project and effective date is refused. Rate history is never deleted when a person leaves (data-model.md, Relationships). Add the routes. Depends on T092, T013
- [X] T094 [US5] Complete the privileged serializers in `apps/api/plane/app/serializers/time_tracking.py` (T019): `value`, `cost`, `margin` and `rate_status`, with null for "no rate". Add `value` to the time-summary response for privileged viewers (`apps/api/plane/utils/time_tracking/summary.py`), and support `?include=value` on the approvals queue for billing managers. Depends on T092, T038, T070
- [X] T095 [P] [US5] Create `apps/web/services/time-tracking/rate.service.ts` (depends on T028)
- [X] T096 [US5] Create `apps/web/components/time-tracking/rates/rate-card.tsx`: default bill and cost rate per person, project overrides, effective-from date and currency. Create the route `apps/web/app/(all)/[workspaceSlug]/settings/time-tracking/rates/page.tsx`. Hide both for members and guests. Depends on T095
- [X] T097 [P] [US5] In `apps/web/components/time-tracking/work-item-time/entries-list.tsx`, show value only for privileged viewers, and show "no rate" (not zero) when a rate is missing (FR-038). Depends on T047, T094

**Checkpoint**: User Stories 1 to 5 work independently. Values are correct for privileged viewers, and the privacy matrix passes for the roles covered so far.

---

## Phase 8: User Story 6 - Reports (Priority: P3)

**Goal**: Everyone sees reports for projects they belong to. Built-in reports (Utilization, Hours by project, Profitability) and custom reports are available. Saved reports are shared by link, and figures are cached per visibility group for 10 minutes.

**Independent Test**: Create a custom report grouped by person for one month, save it, and open it from a second account. Confirm the figures match. Open it from a guest account and confirm only their projects show, with no cost or margin.

**Story dependency**: Uses US1 entries and US5 valuation.

### Tests for User Story 6

- [X] T098 [P] [US6] Unit test in `apps/api/plane/tests/unit/time_tracking/test_reports.py`: definition validation (range, `group_by` among project, person, client, week and label, filters); the cache key covers the visible project ids and cost access, so a cost-bearing result is never reused by a viewer without cost access; the key is stable for the same definition
- [X] T099 [P] [US6] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_reports.py`: a member sees only projects A and B; admins and billing managers see all projects with Cost and Margin; Hours, Billable hours, Approved hours and Value are always present; a saved report is visible to every member; two accounts opening it get the same figures within 10 minutes; a guest sees only their projects with no cost or margin; only the creator or an admin can edit or delete a saved report. Extends the T091 matrix to reports
- [X] T100 [P] [US6] Create the seed helper `apps/api/plane/tests/time_tracking_seed.py` that generates up to 2,000,000 entries for the SC-005 benchmark. It is not committed data and does not run in CI (quickstart section 5, Story 6.6)

### Implementation for User Story 6

- [X] T101 [US6] Create `apps/api/plane/utils/time_tracking/reports.py` (R9): ORM aggregations (`Sum`, `Case`/`When`) for the built-in kinds (utilization by person, hours by project, profitability) and for custom reports grouped by project, person, client, week or label, with filters. Visibility from T013 applies before aggregation. Cost and margin columns appear only when `can_see_rates` is true. Cite `SavedTimeReport.definition`, `SavedTimeReport.kind`, `TimeEntry.entry_date`, `TimeEntry.duration_minutes`, `TimeEntry.is_billable` and approval status from `Timesheet.status`. Depends on T092
- [X] T102 [US6] Create `apps/api/plane/utils/time_tracking/report_cache.py`: a 10-minute Redis cache through `django-redis`, keyed by a hash of the definition, the sorted visible project ids and the cost-access flag (R9, FR-043). Depends on T101
- [X] T103 [US6] Create `apps/api/plane/app/views/time_tracking/report.py`: POST reports/run for an ad hoc run; saved report CRUD, where `SavedTimeReport.name` is the display name and `SavedTimeReport.kind` marks built-ins, which are seeded and not user-created; GET for a saved run; GET reports/builtin/{kind}. Add the routes. Depends on T101, T102
- [X] T104 [P] [US6] Create `apps/web/services/time-tracking/report.service.ts` (depends on T028)
- [X] T105 [US6] Create `apps/web/components/time-tracking/reports/report-builder.tsx` (date range, group by project, person, client, week or label, filters, columns), the built-in report views, and a copy-link action. Create the route `apps/web/app/(all)/[workspaceSlug]/time-tracking/reports/page.tsx`. Depends on T104
- [X] T106 [US6] Add the saved reports to the workspace sidebar navigation so they appear there (spec US6). Locate the sidebar component under `apps/web` (depends on T105)

**Checkpoint**: User Stories 1 to 6 work independently. Reports are scoped by visibility, and saved reports show the same figures to everyone with the same visibility.

---

## Phase 9: User Story 7 - Billing and payout exports (Priority: P3)

**Goal**: Billing managers and admins export approved time: a billing CSV, a Xero-ready CSV, and a payout CSV per currency. Exports can be marked as sent, which locks the covered weeks.

**Independent Test**: Approve a month for one client and include one unapproved week. Run the billing and payout exports, and confirm only approved entries appear and the totals match a report for the same entries.

**Story dependency**: Uses US3 (approval) and US5 (rates).

### Tests for User Story 7

- [X] T107 [P] [US7] Unit test in `apps/api/plane/tests/unit/time_tracking/test_exports.py`: the billing CSV has date, person, work item, description, hours, bill rate and amount; the Xero-ready file uses the `XERO_COLUMNS` layout; the payout CSV has one file per currency with no conversion
- [X] T108 [P] [US7] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_exports.py`: a member gets `PERMISSION_DENIED`; only approved entries are exported; mark-sent records the time and person; covered weeks cannot be reopened (`WEEK_LOCKED_BY_EXPORT`); an earlier export's snapshot does not change after a later rate change; `run_by`, `run_at` and scope are recorded. Also extends the T091 privacy matrix to exports

### Implementation for User Story 7

- [X] T109 [P] [US7] Create `apps/api/plane/utils/time_tracking/exports.py` (R14): an `XERO_COLUMNS` constant holding the layout from FR-045, pending confirmation with Kestrel & Finch (quickstart, open items); the billing CSV; the Xero-ready CSV; the payout CSV per currency, with approved hours times cost rate. Cite `TimeExport.kind`, `TimeExport.scope`, `TimeExport.totals_snapshot`, `TimeRate.currency` and `TimeRate.cost_rate`. Depends on T092
- [X] T110 [US7] Create `apps/api/plane/bgtasks/time_tracking_export_task.py`: builds files from approved entries that are read at run time (FR-044); stores them through `ExporterHistory` (R14); emails the link; sets `TimeExport.exporter_history`, the `TimeExport.timesheets` M2M and `TimeExport.totals_snapshot`; records `TimeExport.run_by` and `TimeExport.run_at` (FR-047). Checks the feature switch. Depends on T109
- [X] T111 [US7] Create `apps/api/plane/app/views/time_tracking/export.py`: POST exports (202 queued; `PERMISSION_DENIED` for others), GET list, POST mark-sent. Mark-sent sets `TimeExport.marked_sent_at` and `TimeExport.marked_sent_by`, and sets `Timesheet.locked_by_export` on every covered week. It is idempotent and returns the existing values if already sent. Add the routes. Depends on T110
- [X] T112 [P] [US7] Create `apps/web/services/time-tracking/export.service.ts` (depends on T028)
- [X] T113 [US7] Create `apps/web/components/time-tracking/exports/export-panel.tsx` (kind, client or project, month, currency; a list showing run by, run at, status and mark-sent) and the route `apps/web/app/(all)/[workspaceSlug]/time-tracking/exports/page.tsx`. Depends on T112

**Checkpoint**: User Stories 1 to 7 work independently. Exports contain only approved time, and a sent export locks its weeks.

---

## Phase 10: User Story 8 - Time-tracking settings (Priority: P3)

**Goal**: Workspace admins set the default approver, rounding, calendar suggestions, calendar servers on the network, and billing-manager grants. Project admins set the project time toggle, client name and billable default.

**Independent Test**: Set a default approver and 15-minute rounding, log 7 minutes on a project, and confirm it saves as 15. Remove the project lead and confirm the default approver receives the week.

**Story dependency**: Uses US3 (approver routing) and US4 (calendar hosts).

### Tests for User Story 8

- [X] T114 [P] [US8] Unit test in `apps/api/plane/tests/unit/time_tracking/test_settings_validation.py`: `network_calendar_hosts` accepts lowercase hostnames only, with no scheme or path; `rounding_minutes` accepts only 1, 5, 6 or 15; `default_approver` must be an active workspace member
- [X] T115 [P] [US8] Contract test in `apps/api/plane/tests/contract/app/test_time_tracking_settings.py`: non-admins get `PERMISSION_DENIED` on settings and billing-manager endpoints; rounding of 15 stores a 7-minute entry as 15 and leaves existing entries unchanged; the default approver is used when the project has no lead; all admins are used when there is no default; only project admins change the project toggle, client name and billable default

### Implementation for User Story 8

- [X] T116 [P] [US8] Create `apps/api/plane/utils/time_tracking/settings_service.py` for `TimeTrackingSettings`: validate `default_approver`, `rounding_minutes`, `suggestions_enabled` and `network_calendar_hosts`. Cite `TimeTrackingSettings.workspace` (one row per workspace). Depends on T015
- [X] T117 [US8] Create `apps/api/plane/app/views/time_tracking/settings.py`: GET and PATCH workspace settings (admin); GET and POST billing-managers, and DELETE billing-managers/{id}, for admins. Each grant is a `TimeBillingManager` row, unique per workspace member, and removal is a hard delete (FR-049, FR-050). Add the routes. Depends on T116
- [X] T118 [US8] Add the project time-settings endpoint to `apps/api/plane/app/views/time_tracking/settings.py`: GET and PATCH `workspaces/{slug}/projects/{project_id}/time-tracking/` for project admins. `is_time_tracking_enabled` writes `Project.is_time_tracking_enabled`. `client_name` writes `ProjectTimeSettings.client_name`. The request field `is_billable_by_default` writes `ProjectTimeSettings.billable_by_default`. Create the row through `ProjectTimeSettings.project` on demand. Project payloads are not changed (plan, Complexity Tracking). Depends on T117
- [X] T119 [P] [US8] Create `apps/web/services/time-tracking/settings.service.ts` (depends on T028)
- [X] T120 [US8] Create the workspace settings page `apps/web/app/(all)/[workspaceSlug]/settings/time-tracking/page.tsx` with a default approver picker, a rounding select (1, 5, 6 or 15), a suggestions toggle, the calendar servers list and admin-only billing-manager grants. Depends on T119
- [X] T121 [US8] Add the project time-tracking fields (toggle, client name, billable by default) to the existing project settings form under `apps/web`, admin only. Locate the general project settings form first (depends on T119)

**Checkpoint**: All eight user stories work independently. Settings take effect for routing, rounding and calendar behaviour.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, plus the spec's cross-cutting and performance criteria

- [X] T122 [P] Verify the COPYRIGHT header on every new `.py`, `.ts` and `.tsx` file in the feature (`COPYRIGHT_CHECK.md`)
- [X] T123 [P] Run `cd apps/api && uv run ruff check . && uv run ruff format --check .` and fix any findings
- [X] T124 Run `pnpm check` (format, lint, types) and `pnpm --filter=@plane/i18n sync:check`, and fix any findings
- [X] T125 Add a contract test that, with `ENABLE_TIME_TRACKING=0`, every app and public time-tracking endpoint returns 404 `FEATURE_DISABLED`, and every time-tracking Celery task does nothing (R1, R13; quickstart section 2)
- [X] T126 Run the full backend suite in `docker-compose-test.yml` (quickstart section 4) and `uv run python manage.py makemigrations --check`. Confirm `apps/api/migrations_lockfile.txt` matches the migration graph (`migration-check.yml`)
- [X] T127 Check calendar privacy: the `CalendarFeed.encrypted_url` column holds ciphertext, and no API response or log contains the full address (FR-016; R12)
- [X] T128 Run the SC-005 benchmark: seed up to 2,000,000 entries with T100, time the built-in and saved reports, and record the 95th percentile against 1.5 s. Record the result in the PR
- [ ] T129 Run the quickstart manual scenarios for Stories 1 to 8 and the cross-cutting checks (quickstart sections 5 and "Cross-cutting checks"). Record each outcome in the PR description, and mark the quickstart done checklist

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 are sequential because they share `pyproject.toml` and `uv.lock`.
- **Foundational (Phase 2)**: Depends on Setup. It blocks every user story.
- **User Stories (Phase 3 to 10)**: Each depends on Foundational. Priority order (P1, then P2, then P3) is the default route.
- **Polish (Final Phase)**: Depends on the stories it checks (T125 needs US1 to US8; T128 needs US6; T129 needs all stories).

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency. It is the MVP.
- **US2 (P1)**: Uses US1 entries. Independently testable through the grid and its own endpoints.
- **US3 (P2)**: Uses US1 and US2. Approval needs weeks that have entries.
- **US4 (P2)**: Uses US1 and US2. Suggestions appear in the timesheet, and conversion creates an entry.
- **US5 (P2)**: Uses US1. Valuation needs entries. It uses the approvals queue from US3 only for `?include=value` (T094).
- **US6 (P3)**: Uses US1 and US5. Cost and margin depend on rates.
- **US7 (P3)**: Uses US3 (approved weeks) and US5 (rates).
- **US8 (P3)**: Uses US3 (routing) and US4 (calendar hosts). Billing-manager grants are used by US5.

### Within Each User Story

- Tests are written first and fail before implementation.
- Models before services, services before views, views before the web client.
- Story complete before moving to the next priority.

### Parallel Opportunities

- Setup: T003 to T006 run in parallel.
- Foundational: T009, T010, T011, T012, T013, T018, T019, T020, T021, T022 to T024 and T027, T028 run in parallel after their prerequisites.
- Within each story, tests marked [P] run in parallel, and the [P] items in the implementation groups run in parallel once their dependencies exist.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T030 Contract test test_time_tracking_entries.py"
Task: "T031 Contract test test_time_tracking_timer.py"
Task: "T032 Unit test test_entry_rules.py"
Task: "T033 Contract test test_time_entry_api.py"

# Frontend building blocks together, after the services exist:
Task: "T041 duration.ts and Vitest tests"
Task: "T042 totals-bar.tsx and timer-control.tsx"
Task: "T043 entry.service.ts and timer.service.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: test US1 independently with the quickstart checks in section 5, Story 1
5. Demo or deploy if ready

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1, then US2: the logging and timesheet core, both P1
3. US3 and US4: approval and calendar, both P2
4. US5: rates, P2. Values and the privacy matrix go live together, since values must be private from the first release of values (spec US5)
5. US6, US7, US8: reports, exports and settings, all P3
6. Polish: cross-cutting checks, performance, and the PR evidence

### Notes

- [P] tasks touch different files and have no dependency on an incomplete task.
- Every story label maps the task to its spec user story for traceability.
- Each story is independently completable and testable.
- Verify tests fail before implementing.
- Commit after each task or logical group.
- Stop at any checkpoint to validate a story independently.
- Open PRs against `preview` (`AGENTS.md`).
- Known risks carried from the plan: the Xero-ready layout needs confirmation with Kestrel & Finch before GA (T109). Rotating `SECRET_KEY` makes stored feed addresses unreadable, and this needs a release note (research R12).
