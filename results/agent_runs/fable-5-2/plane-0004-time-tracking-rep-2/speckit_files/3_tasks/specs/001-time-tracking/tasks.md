---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (app-api.md, public-api.md, access-matrix.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` ("All features require unit tests"), plan.md (Constitution Check, Project Structure) and quickstart.md ("suites that must exist and pass") require them. Test tasks are listed first in each story; write them first and see them fail before implementing.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `apps/api/plane/` (Django/DRF). Domain rules live only in `apps/api/plane/utils/time_tracking/`; views are thin (research B1)
- **Backend tests**: `apps/api/plane/tests/unit/` and `apps/api/plane/tests/contract/`, run through `docker-compose-test.yml`
- **Web app**: `apps/web/` (routes under `apps/web/app/(all)/[workspaceSlug]/`, components in `apps/web/components/time-tracking/`, stores in `apps/web/store/time-tracking/`)
- **Admin app**: `apps/admin/`
- **Shared packages**: `packages/types`, `packages/services`, `packages/constants`, `packages/blocks`, `packages/i18n`
- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header
- "research X" refers to a section of [research.md](./research.md); "app-api", "public-api" and "access-matrix" refer to the files in [contracts/](./contracts/)
- Field constraints are not repeated here. A citation of the form data-model.md `Entity.field` means: implement that field exactly as defined in [data-model.md](./data-model.md)

## Decisions made while generating tasks

Nobody was available to answer questions; these were decided here.

- **Tests are included** (see above).
- **All 16 models and the single migration are in Phase 2**, not spread over stories. data-model.md and plan.md specify one model module and one generated migration, and `AGENTS.md` makes a second migration in the same app a lockfile conflict.
- **US8 (Configure) is split**: the instance switch, settings models and settings endpoints are in Phase 2 because US1 needs rounding, "billable by default" and the feature gate (plan.md, delivery increment 1). The settings screens and the acceptance tests stay in the US8 phase (increment 9).
- **Own-network calendar configuration** (instance ranges, workspace host list) is in US7, as in plan.md increment 8. Its workspace-settings form is built in US7 and mounted on the workspace settings page created in US8.
- **Translations**: each story adds its strings to `en` only; the other 21 locales are filled in the final phase with the `translate` skill, so `pnpm --filter=@plane/i18n sync:check` passes only after that task.
- **Unconfirmed product decisions** (research §I, seven items) are not tasks. They remain open for the product and engineering owners; the tasks implement the spec and research as written.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and empty module skeletons

- [ ] T001 Add `icalendar` and `recurring-ical-events` with `uv add <pkg>==<version>` in `apps/api/` so that `apps/api/pyproject.toml` and `apps/api/uv.lock` both change (research C5)
- [ ] T002 [P] Create the service package `apps/api/plane/utils/time_tracking/__init__.py` and the test packages `apps/api/plane/tests/unit/utils/__init__.py` and `apps/api/plane/tests/unit/models/__init__.py`
- [ ] T003 [P] Create the view package `apps/api/plane/app/views/time_tracking/__init__.py` and an empty URL module `apps/api/plane/app/urls/time_tracking.py` registered in `apps/api/plane/app/urls/__init__.py`
- [ ] T004 [P] Create `packages/types/src/time-tracking/index.ts` (exported from `packages/types/src/index.ts`), `packages/services/src/time-tracking/index.ts` (exported from `packages/services/src/index.ts`) and `packages/constants/src/time-tracking.ts` (exported from `packages/constants/src/index.ts`)
- [ ] T005 [P] Create the `time-tracking` i18n namespace: `packages/i18n/src/locales/en/time-tracking.json` and its registration in `packages/i18n/src/constants/namespaces.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, access model, error model, duration parsing, feature gate and settings endpoints that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [ ] T006 Create `Timesheet` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `Timesheet.workspace`, `Timesheet.user`, `Timesheet.week_start`, `Timesheet.status`, `Timesheet.revision`, `Timesheet.approver`, `Timesheet.routed_to_admins`, `Timesheet.submitted_at`, `Timesheet.approved_by`, `Timesheet.approved_at`, `Timesheet.rejection_reason`, with the unique constraint, check constraint and index listed under "Timesheet (week)" in data-model.md
- [ ] T007 Create `TimeEntry` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `TimeEntry.workspace`, `TimeEntry.project`, `TimeEntry.issue`, `TimeEntry.user`, `TimeEntry.timesheet`, `TimeEntry.date`, `TimeEntry.minutes`, `TimeEntry.description`, `TimeEntry.is_billable`, `TimeEntry.source`, `TimeEntry.logged_by`, with the partial unique constraint, check constraint and four indexes listed under "Time entry" in data-model.md; no approval column and no monetary column
- [ ] T008 Create `TimesheetRow`, `TimesheetComment`, `TimesheetActivity` and `TimeTimer` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `TimesheetRow.timesheet`, `TimesheetRow.issue`, `TimesheetRow.workspace`, `TimesheetRow.sort_order`; `TimesheetComment.timesheet`, `TimesheetComment.workspace`, `TimesheetComment.actor`, `TimesheetComment.comment`; `TimesheetActivity.timesheet`, `TimesheetActivity.workspace`, `TimesheetActivity.actor`, `TimesheetActivity.verb`, `TimesheetActivity.entry_id`, `TimesheetActivity.old_value`, `TimesheetActivity.new_value`; `TimeTimer.workspace`, `TimeTimer.user`, `TimeTimer.issue`, `TimeTimer.started_at`, `TimeTimer.stopped_at`, with the unique constraints stated for each entity
- [ ] T009 Create `CalendarFeed` and `CalendarSuggestion` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `CalendarFeed.workspace`, `CalendarFeed.user`, `CalendarFeed.url_encrypted`, `CalendarFeed.host`, `CalendarFeed.last_synced_at`, `CalendarFeed.last_status`, `CalendarFeed.last_http_status`, `CalendarFeed.last_excerpt`, `CalendarFeed.failure_count`, `CalendarFeed.paused_at`, `CalendarFeed.last_manual_sync_at`, `CalendarFeed.owner_last_seen_at`; `CalendarSuggestion.feed`, `CalendarSuggestion.workspace`, `CalendarSuggestion.user`, `CalendarSuggestion.event_uid`, `CalendarSuggestion.occurrence_start`, `CalendarSuggestion.starts_at`, `CalendarSuggestion.ends_at`, `CalendarSuggestion.title`, `CalendarSuggestion.is_private`, `CalendarSuggestion.matched_issue`, `CalendarSuggestion.converted_entry`, `CalendarSuggestion.converted_at`, with the unique constraints stated for each entity
- [ ] T010 Create `TimeRate` and `WorkspaceBillingManager` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `TimeRate.workspace`, `TimeRate.user`, `TimeRate.project`, `TimeRate.bill_rate`, `TimeRate.cost_rate`, `TimeRate.currency`, `TimeRate.effective_from`; `WorkspaceBillingManager.workspace`, `WorkspaceBillingManager.user`, `WorkspaceBillingManager.granted_by`, with the two `TimeRate` unique constraints, the default/override and non-negative rules as check constraints, and the `WorkspaceBillingManager` unique constraint
- [ ] T011 Create `WorkspaceTimeSetting` and `ProjectTimeSetting` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `WorkspaceTimeSetting.workspace`, `WorkspaceTimeSetting.default_approver`, `WorkspaceTimeSetting.rounding_minutes`, `WorkspaceTimeSetting.is_calendar_enabled`, `WorkspaceTimeSetting.calendar_own_network_hosts`; `ProjectTimeSetting.project`, `ProjectTimeSetting.workspace`, `ProjectTimeSetting.client_name`, `ProjectTimeSetting.is_billable_by_default`, each with a lazy get-or-create-with-defaults classmethod
- [ ] T012 Create `SavedTimeReport`, `TimeExport`, `TimeExportWeek` and `TimeTrackingAuditLog` in `apps/api/plane/db/models/time_tracking.py` per data-model.md `SavedTimeReport.workspace`, `SavedTimeReport.name`, `SavedTimeReport.kind`, `SavedTimeReport.definition`; `TimeExport.workspace`, `TimeExport.kind`, `TimeExport.format`, `TimeExport.period_start`, `TimeExport.project`, `TimeExport.client_name`, `TimeExport.user_ids`, `TimeExport.status`, `TimeExport.files`, `TimeExport.warnings_count`, `TimeExport.is_stale`, `TimeExport.sent_at`, `TimeExport.sent_by`; `TimeExportWeek.export`, `TimeExportWeek.timesheet`, `TimeExportWeek.workspace`; `TimeTrackingAuditLog.workspace`, `TimeTrackingAuditLog.actor`, `TimeTrackingAuditLog.action`, `TimeTrackingAuditLog.target_user`, `TimeTrackingAuditLog.data`
- [ ] T013 Export all new models from `apps/api/plane/db/models/__init__.py` and generate the migration with `uv run python manage.py makemigrations db -n time_tracking`, committing `apps/api/plane/db/migrations/0126_time_tracking.py` together with the rewritten `apps/api/migrations_lockfile.txt` (never hand-edited)
- [ ] T014 [P] Add factories for every new model to `apps/api/plane/tests/factories.py`
- [ ] T015 [P] Unit tests for every unique, check and partial constraint and for the lazy settings accessors in `apps/api/plane/tests/unit/models/test_time_tracking_models.py`

### Backend core

- [ ] T016 [P] Implement `TimeTrackingError(code, http_status, **details)` and every code in the "Error codes" table of app-api in `apps/api/plane/utils/time_tracking/errors.py`
- [ ] T017 [P] Implement the duration parser, rounding, the 1–1,440 range check, Monday week-start and timezone "current week" helpers in `apps/api/plane/utils/time_tracking/durations.py` (research D1, D8; result must satisfy data-model.md `TimeEntry.minutes`; increments are those of data-model.md `WorkspaceTimeSetting.rounding_minutes`)
- [ ] T018 [P] Unit tests for accepted formats, rounding (22 → 15, 23 → 30 at 15 minutes, minimum one increment), range refusal and week boundaries by timezone in `apps/api/plane/tests/unit/utils/test_time_durations.py`
- [ ] T019 Add the `TIME_TRACKING` category with the keys listed under "Instance configuration" in data-model.md (`ENABLE_TIME_TRACKING`, `CALENDAR_OWN_NETWORK_ENABLED`, `CALENDAR_OWN_NETWORK_CIDRS`, with their defaults) to `apps/api/plane/utils/instance_config_variables/core.py`, accept `ENABLE_TIME_TRACKING` in `apps/api/plane/license/api/views/configuration.py` and add `is_time_tracking_enabled` to the config block in `apps/api/plane/license/api/views/instance.py`
- [ ] T020 Implement `ViewerAccess` (built per request from current database state, research B3), the instance feature gate, and the single visible-work-item filter over `Issue.objects` (research B4) in `apps/api/plane/utils/time_tracking/access.py`, and make `apps/api/plane/api/views/issue.py` use the same helper instead of its own copy
- [ ] T021 [P] Unit tests for `ViewerAccess` and the visibility filter (member, guest with and without `guest_view_all_features`, non-member, other workspace, archived and closed work items, drafts and triage excluded, archived project visible but not loggable) in `apps/api/plane/tests/unit/utils/test_time_access.py`
- [ ] T022 Implement the feature-enabled permission, the active-workspace-member permission and role permissions (workspace admin, money viewer, non-guest) in `apps/api/plane/app/permissions/time_tracking.py`, exported from `apps/api/plane/app/permissions/__init__.py`
- [ ] T023 Create the base time-tracking view (session auth, permissions from T022, `TimeTrackingError` → `{"error", "code", …details}`, workspace-scoped lookups answering 404 for other workspaces) in `apps/api/plane/app/views/time_tracking/base.py`
- [ ] T024 Create capability and settings serializers (no monetary field) in `apps/api/plane/app/serializers/time_tracking.py`, exported from `apps/api/plane/app/serializers/__init__.py`; workspace settings writable fields validate per data-model.md `WorkspaceTimeSetting.default_approver`, `WorkspaceTimeSetting.rounding_minutes`, `WorkspaceTimeSetting.is_calendar_enabled`; project settings per data-model.md `ProjectTimeSetting.client_name`, `ProjectTimeSetting.is_billable_by_default`
- [ ] T025 Implement `GET time/me/`, `GET/PATCH time/settings/` and `GET/PATCH projects/{project_id}/time-settings/` as specified in app-api ("Capabilities", "Settings"; `client_name` returned only to project admins and money viewers; every workspace-settings change writes a `TimeTrackingAuditLog` row with action `workspace_settings_updated`) in `apps/api/plane/app/views/time_tracking/settings.py`, with routes in `apps/api/plane/app/urls/time_tracking.py` and exports in `apps/api/plane/app/views/__init__.py`
- [ ] T026 [P] Contract tests for the instance switch (`403 time_tracking_unavailable`), workspace isolation, non-member refusal, the capability response per role, and settings read/write per role in `apps/api/plane/tests/contract/app/test_time_settings_app.py`
- [ ] T027 [P] Unit test that scans `apps/api/plane/` and fails if `TimeEntry`, `Timesheet` or `TimesheetRow` rows are created, updated or deleted outside `plane/utils/time_tracking/` (research B1) in `apps/api/plane/tests/unit/utils/test_time_single_writer.py`

### Frontend core

- [ ] T028 [P] Add capability, settings and error-code types in `packages/types/src/time-tracking/core.ts` and `is_time_tracking_enabled` to the instance config type in `packages/types/src/instance/`
- [ ] T029 [P] Add statuses, sources, error codes and rounding options to `packages/constants/src/time-tracking.ts` and the **Time** sidebar entry to `packages/constants/src/workspace.ts`
- [ ] T030 Implement `TimeSettingsService` (capabilities, workspace settings, project settings) in `packages/services/src/time-tracking/settings.service.ts` with vitest tests in `packages/services/src/time-tracking/settings.service.test.ts`
- [ ] T031 Create the time-tracking root store with capability and settings stores in `apps/web/store/time-tracking/index.ts` and `apps/web/store/time-tracking/settings.store.ts`, registered in `apps/web/store/root.store.ts`
- [ ] T032 Register the `time` routes in `apps/web/app/routes/core.ts` and create `apps/web/app/(all)/[workspaceSlug]/(projects)/time/layout.tsx` with tab navigation driven by the capability flags; the sidebar entry and layout render nothing when `is_enabled` is false

**Checkpoint**: Foundation ready — migration applies, `time/me/` and the settings endpoints answer per role, and the feature gate refuses everything when the instance switch is off

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: Members and guests log time on work items with a server-held timer or a manual form; the work item's Time tab shows totals and entries; the public API offers the same under the same rules.

**Independent Test**: Turn time tracking on for a project (through `PATCH projects/{project_id}/time-settings/` until the US8 screen exists), log time on a work item with the timer and with the manual form, and confirm both entries and the totals appear in the Time tab for everyone who can open the work item. quickstart.md scenario 1.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T033 [P] [US1] Unit tests for entry create/update/move/delete: tracking off, not openable, archived project, closed/archived work item accepted, daily 24-hour cap, on-behalf rule (research B7), own edit after access loss (research B8), approved week refused, system-set fields ignored, in `apps/api/plane/tests/unit/utils/test_time_entries.py`
- [ ] T034 [P] [US1] Unit tests for the timer: single timer per workspace, start-saves-previous, stop caps at 24 hours and dates by start day in the person's timezone, discard-with-elapsed when eligibility is lost, in `apps/api/plane/tests/unit/utils/test_time_timer.py`
- [ ] T035 [P] [US1] Contract tests for the "Time entries" endpoints of app-api (Time tab totals and ordering, `1h 30m` / `1.5` / `90m` → 90, guest visibility, refusal codes, no money key for any non-money viewer) in `apps/api/plane/tests/contract/app/test_time_entries_app.py`
- [ ] T036 [P] [US1] Contract tests for the "Timer" endpoints of app-api, including the `previous` and `discarded` response shapes, in `apps/api/plane/tests/contract/app/test_time_timer_app.py`
- [ ] T037 [P] [US1] Contract tests for every endpoint of public-api (token acts as its user only, `source` always `api`, `minutes` and `duration`, `issues` alias, no monetary field, same error codes as the app) in `apps/api/plane/tests/contract/api/test_time_entries.py`
- [ ] T038 [P] [US1] Contract tests for the delete guard: `409 has_approved_time` on single delete, bulk delete, intake delete and project delete in the app API and on work-item and project delete in the public API; unapproved time deleted with the item, in `apps/api/plane/tests/contract/app/test_time_delete_guard_app.py`
- [ ] T039 [P] [US1] Contract test that no response under `/api/public/` for a published project contains time entries, totals or hours (FR-010) in `apps/api/plane/tests/contract/app/test_time_public_site_app.py`

### Implementation for User Story 1

- [ ] T040 [US1] Implement timesheet get-or-create with retry on the unique violation (research D1) and the lock protocol — `select_for_update` on the affected `Timesheet` row(s) in ascending id order, refuse when approved, increment data-model.md `Timesheet.revision` (research D2) — in `apps/api/plane/utils/time_tracking/timesheets.py`
- [ ] T041 [US1] Implement entry create, update, move and delete in `apps/api/plane/utils/time_tracking/entries.py` using the lock protocol, the visibility helper and the daily cap; values validated per data-model.md `TimeEntry.minutes`, `TimeEntry.description`, `TimeEntry.date`, `TimeEntry.user`, `TimeEntry.is_billable`; set by the service and never read from input per data-model.md `TimeEntry.workspace`, `TimeEntry.project`, `TimeEntry.timesheet`, `TimeEntry.source`, `TimeEntry.logged_by`; on-behalf and lost-access rules from research B7 and B8
- [ ] T042 [US1] Implement timer start, stop, save and discard in `apps/api/plane/utils/time_tracking/timer.py` (research D7) on data-model.md `TimeTimer.started_at` and `TimeTimer.stopped_at`, creating entries only through `entries.py` with source `timer`
- [ ] T043 [US1] Add worklog handlers (`field="worklog"`, created / updated / deleted, no monetary figure) to `apps/api/plane/bgtasks/issue_activities_task.py` and enqueue them from `apps/api/plane/utils/time_tracking/entries.py` (research G2)
- [ ] T044 [US1] Implement `assert_deletable(issues=… | project=…)` in `apps/api/plane/utils/time_tracking/guards.py` (research D6): lock the timesheets holding entries, refuse with `has_approved_time`, otherwise soft-delete unapproved entries and rows
- [ ] T045 [US1] Call the delete guard inside the deleting transaction in `apps/api/plane/app/views/issue/base.py` (single and bulk delete, bulk refuses the whole request and lists the blocking ids the caller can see), `apps/api/plane/app/views/intake/base.py` and `apps/api/plane/app/views/project/base.py`
- [ ] T046 [P] [US1] Call the delete guard in the public API delete endpoints in `apps/api/plane/api/views/issue.py` and `apps/api/plane/api/views/project.py`
- [ ] T047 [US1] Add `TimeEntrySerializer` (the "TimeEntry object (all viewers)" of app-api, `is_approved` derived from the timesheet status, no monetary field) and timer serializers to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T048 [US1] Implement the Time tab list/create, entry edit/move and entry delete endpoints in `apps/api/plane/app/views/time_tracking/entry.py` and add their routes to `apps/api/plane/app/urls/time_tracking.py`
- [ ] T049 [US1] Implement the five timer endpoints in `apps/api/plane/app/views/time_tracking/timer.py` and add their routes to `apps/api/plane/app/urls/time_tracking.py`
- [ ] T050 [P] [US1] Create the public-API serializer in `apps/api/plane/api/serializers/time_entry.py` (response shape of public-api "Create"; `source`, `logged_by`, `timesheet` and approval state read-only)
- [ ] T051 [US1] Implement the six public-API endpoints with drf-spectacular documentation in `apps/api/plane/api/views/time_entry.py`, calling the same service functions as the app views, with routes (including the `issues` alias) in `apps/api/plane/api/urls/time_entry.py` registered in `apps/api/plane/api/urls/__init__.py`
- [ ] T052 [P] [US1] Add entry and timer types (no monetary field) in `packages/types/src/time-tracking/entry.ts` and `packages/types/src/time-tracking/timer.ts`
- [ ] T053 [P] [US1] Implement `TimeEntryService` and `TimerService` in `packages/services/src/time-tracking/entry.service.ts` and `packages/services/src/time-tracking/timer.service.ts`, with vitest tests in `packages/services/src/time-tracking/entry.service.test.ts` (clients send the typed duration text; they do not convert it)
- [ ] T054 [P] [US1] Create the reusable duration input in `packages/blocks/src/duration-input/` with a vitest test and a subpath export in `packages/blocks/package.json`
- [ ] T055 [US1] Create the entry and timer stores in `apps/web/store/time-tracking/entry.store.ts` and `apps/web/store/time-tracking/timer.store.ts`, registered in `apps/web/store/time-tracking/index.ts`
- [ ] T056 [US1] Add the **Time** tab (totals, entries newest first, "logged by", edit/delete where allowed) and the **Log time** form in `apps/web/components/issues/issue-detail/time/`, registered in the existing activity tabs of `apps/web/components/issues/issue-detail/`; hidden when the feature is off or the project has tracking off
- [ ] T057 [US1] Add the timer start control, the stop-and-save form (measured duration, description, Billable defaulting to the project's setting) and the "elapsed time could not be saved" notice in `apps/web/components/time-tracking/timer/`, and the running-timer chip (identifier and clock) in `apps/web/app/(all)/[workspaceSlug]/(projects)/header.tsx`
- [ ] T058 [US1] Add the US1 strings (Time tab, form, timer, refusal messages per error code) to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: User Story 1 is fully functional and testable on its own through the UI and the public API

---

## Phase 4: User Story 2 - Fill in the weekly timesheet (Priority: P1)

**Goal**: One weekly grid per person across projects: rows from logged time plus pinned rows added by search or pasted reference, hours typed in cells, a CSV import, and a uniform "not found" answer for anything the person cannot open.

**Independent Test**: As one person with work in two projects, open the current week, add a row by search and one by pasted link, type hours in several cells, reload, and confirm rows and hours persist and match the entries on each work item's Time tab. quickstart.md scenario 2.

### Tests for User Story 2 ⚠️

- [ ] T059 [P] [US2] Unit tests for reference resolution (link, identifier, id; current workspace only; one indistinguishable failure for missing, other workspace, non-member project, guest-hidden) in `apps/api/plane/tests/unit/utils/test_time_resolver.py`
- [ ] T060 [P] [US2] Unit tests for the cell rule (research D5: set total, `cell_below_logged` with entry ids, zero and clear delete only the grid entry), pinned rows, and import row-by-row results in `apps/api/plane/tests/unit/utils/test_time_timesheets.py`
- [ ] T061 [P] [US2] Contract tests for the "Timesheets" endpoints of app-api except submit, approver preview, activity and comments (week normalised to Monday, created on first open, own week only, search scope, row details by current access, lost-access row shape, import limits) in `apps/api/plane/tests/contract/app/test_time_timesheet_app.py`
- [ ] T062 [P] [US2] Contract test that row add, cell set and import return byte-identical `work_item_not_found` responses for a missing reference, another workspace's work item, a project the caller is not in and a guest-hidden work item (FR-015) in `apps/api/plane/tests/contract/app/test_time_not_found_uniform_app.py`

### Implementation for User Story 2

- [ ] T063 [P] [US2] Implement work-item reference resolution (link, `KF-142`, UUID) through the visibility helper, with tracking-on check and the single `work_item_not_found` failure, in `apps/api/plane/utils/time_tracking/resolver.py`; `IssueDetailIdentifierEndpoint` is not reused (research A)
- [ ] T064 [US2] Add to `apps/api/plane/utils/time_tracking/timesheets.py`: the week read model (rows from entries plus pinned rows; row details joined through the viewer's current access; identifier and own hours only when access is lost; `can_log`), add/remove row per data-model.md `TimesheetRow.timesheet`, `TimesheetRow.issue`, `TimesheetRow.sort_order`, and the 30-day recent-work-item search (max 20)
- [ ] T065 [US2] Add the cell operation (research D5) to `apps/api/plane/utils/time_tracking/entries.py`: one source-`timesheet` entry per cell as constrained by data-model.md `TimeEntry.source` and the partial unique constraint of `TimeEntry`
- [ ] T066 [US2] Implement the week CSV import (≤ 1 MB, ≤ 500 rows, columns per app-api; each row through `resolver.py` and the cell operation; failures reported per row and not saved) in `apps/api/plane/utils/time_tracking/importer.py`
- [ ] T067 [US2] Add the `Timesheet` response serializers (shape in app-api "Timesheet response"; no monetary field) to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T068 [US2] Implement the week, rows, cells, work-item-search and import endpoints in `apps/api/plane/app/views/time_tracking/timesheet.py` and add their routes to `apps/api/plane/app/urls/time_tracking.py`
- [ ] T069 [P] [US2] Add timesheet, row, cell and import-result types in `packages/types/src/time-tracking/timesheet.ts`
- [ ] T070 [P] [US2] Implement `TimesheetService` in `packages/services/src/time-tracking/timesheet.service.ts` with vitest tests in `packages/services/src/time-tracking/timesheet.service.test.ts`
- [ ] T071 [P] [US2] Create the reusable week-grid cell in `packages/blocks/src/week-grid-cell/` with a vitest test and a subpath export in `packages/blocks/package.json`
- [ ] T072 [US2] Create the timesheet store (week cache, optimistic cell edits rolled back on refusal) in `apps/web/store/time-tracking/timesheet.store.ts`, registered in `apps/web/store/time-tracking/index.ts`
- [ ] T073 [US2] Build **My timesheet** — week navigation, Monday–Sunday grid, totals, lost-access rows — in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/page.tsx` and `apps/web/components/time-tracking/timesheet/`
- [ ] T074 [P] [US2] Build the Add row control (search and pasted reference, single "not found" message) in `apps/web/components/time-tracking/timesheet/add-row.tsx`
- [ ] T075 [P] [US2] Build the week import dialog with per-row failure list in `apps/web/components/time-tracking/timesheet/import-week.tsx`
- [ ] T076 [US2] Add the US2 strings to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: User Stories 1 and 2 both work; grid totals match each work item's Time tab

---

## Phase 5: User Story 3 - Submit a week and have it approved (Priority: P2)

**Goal**: Submit a week to a derived approver, review it in Approvals, approve / reject / reopen, with approved weeks locked against every route and nobody approving their own week.

**Independent Test**: Submit a week as one person, approve it as the routed approver, then confirm the entries can no longer be changed by anyone and that a workspace admin can reopen the week. quickstart.md scenario 3.

### Tests for User Story 3 ⚠️

- [ ] T077 [P] [US3] Unit tests for approver derivation (most minutes, tie by most recent entry, zero hours, skipped candidates, default approver, admins, re-derivation triggers) in `apps/api/plane/tests/unit/utils/test_time_routing.py`
- [ ] T078 [P] [US3] Unit tests for approve / reject / reopen / bulk approve, the approval card (`other_projects_minutes`, no money), comment and activity visibility, and post-submission edit activity in `apps/api/plane/tests/unit/utils/test_time_approvals.py`
- [ ] T079 [P] [US3] Contract tests for the "Approvals" endpoints and the submit, approver-preview, activity and comments endpoints of app-api, covering every Approvals row of access-matrix, in `apps/api/plane/tests/contract/app/test_time_approvals_app.py`
- [ ] T080 [P] [US3] Concurrency test with `@pytest.mark.django_db(transaction=True)` and two threads issuing approve and edit: the outcome is always "edit refused" or "approval refused as changed" (SC-004) in `apps/api/plane/tests/contract/app/test_time_approval_concurrency_app.py`
- [ ] T081 [P] [US3] Contract test that the author is refused with `self_approval` as project lead, as default approver and as workspace admin, singly and in bulk approve (FR-021) in `apps/api/plane/tests/contract/app/test_time_self_approval_app.py`
- [ ] T082 [P] [US3] Route-parity contract test: the same write into an approved week is refused with `week_approved` through the Time tab endpoint, grid cell, row add, import, timer start/save, on-behalf edit and the public API (FR-017, FR-025) in `apps/api/plane/tests/contract/app/test_time_route_parity_app.py`
- [ ] T083 [P] [US3] Unit tests for timesheet notifications (recipients per event, in-app row with `entity_name="timesheet"`, email sent, no rate or amount in any payload) in `apps/api/plane/tests/unit/bg_tasks/test_timesheet_notification_task.py`

### Implementation for User Story 3

- [ ] T084 [P] [US3] Implement `derive_approver` and re-routing of stored approvers in `apps/api/plane/utils/time_tracking/routing.py` (research D3), writing data-model.md `Timesheet.approver` and `Timesheet.routed_to_admins`
- [ ] T085 [US3] Add submit (zero hours allowed), approver preview with `has_eligible_approver`, own comments and author activity to `apps/api/plane/utils/time_tracking/timesheets.py`, following the "submit" row of the state-transition table in data-model.md and setting `Timesheet.status`, `Timesheet.submitted_at` and `Timesheet.rejection_reason` as defined there
- [ ] T086 [US3] Record a `TimesheetActivity` row inside the writing transaction for every entry change in a submitted week, using data-model.md `TimesheetActivity.verb`, `TimesheetActivity.entry_id`, `TimesheetActivity.old_value` and `TimesheetActivity.new_value`, in `apps/api/plane/utils/time_tracking/entries.py`
- [ ] T087 [US3] Implement approve (lock, status and revision match, eligibility at action time), reject (reason required), reopen (workspace admin; refused with `export_sent` when a sent `TimeExport` contains the week; unsent ones get data-model.md `TimeExport.is_stale`), bulk approve (one transaction per item), the queue and the approval card (research D4) in `apps/api/plane/utils/time_tracking/approvals.py`, following the state-transition table in data-model.md and setting `Timesheet.status`, `Timesheet.approved_by`, `Timesheet.approved_at` and `Timesheet.rejection_reason` as defined there
- [ ] T088 [US3] Implement approval comments and week activity with the visibility rule of data-model.md `TimesheetComment.comment` (author, stored approver, workspace admins) in `apps/api/plane/utils/time_tracking/approvals.py`
- [ ] T089 [P] [US3] Implement notification building for submit, approve, reject and reopen (person, week, hours, reason; never rates or amounts) in `apps/api/plane/utils/time_tracking/notifications.py` and the in-app plus email task in `apps/api/plane/bgtasks/timesheet_notification_task.py` (research G1)
- [ ] T090 [P] [US3] Create the email templates `timesheet-submitted.html`, `timesheet-approved.html`, `timesheet-rejected.html` and `timesheet-reopened.html` in `apps/api/templates/emails/notifications/`
- [ ] T091 [P] [US3] Include `entity_name` `timesheet` and `calendar_feed` in the inbox query in `apps/api/plane/app/views/notification/base.py`
- [ ] T092 [US3] Call re-routing when a workspace member is removed or leaves in `apps/api/plane/app/views/workspace/member.py`, when a project lead changes in `apps/api/plane/app/views/project/base.py`, and when the default approver changes in `apps/api/plane/app/views/time_tracking/settings.py`
- [ ] T093 [US3] Add approval-card, queue, comment and activity serializers (shape in app-api "Approval card"; no monetary field for any role) to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T094 [US3] Implement the approvals endpoints in `apps/api/plane/app/views/time_tracking/approval.py`, add submit, approver-preview, activity and comments to `apps/api/plane/app/views/time_tracking/timesheet.py`, and add all routes to `apps/api/plane/app/urls/time_tracking.py`; `timesheet_changed` returns the current approval card
- [ ] T095 [P] [US3] Add approval, comment and activity types in `packages/types/src/time-tracking/approval.ts`
- [ ] T096 [P] [US3] Implement `ApprovalService` in `packages/services/src/time-tracking/approval.service.ts` with vitest tests in `packages/services/src/time-tracking/approval.service.test.ts`, and add submit, preview, activity and comment calls to `packages/services/src/time-tracking/timesheet.service.ts`
- [ ] T097 [US3] Create the approval store (queue, cards with their `revision`, per-item bulk outcomes) in `apps/web/store/time-tracking/approval.store.ts`, registered in `apps/web/store/time-tracking/index.ts`
- [ ] T098 [US3] Add "Goes to: …", **Submit week**, status, rejection reason, activity and comments to the timesheet in `apps/web/components/time-tracking/timesheet/submit-bar.tsx` and `apps/web/components/time-tracking/timesheet/week-activity.tsx`, including the "no eligible approver" notice
- [ ] T099 [US3] Build **Approvals** — queue, cards grouped by project with the "other projects" total, approve, reject with reason, Approve selected with per-week outcome, refresh on `timesheet_changed`, reopen for workspace admins — in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/page.tsx` and `apps/web/components/time-tracking/approvals/`
- [ ] T100 [US3] Make approved weeks read-only in the grid (`apps/web/components/time-tracking/timesheet/`), the Time tab (`apps/web/components/issues/issue-detail/time/`) and the timer form (`apps/web/components/time-tracking/timer/`), showing the `week_approved` message on refusal
- [ ] T101 [P] [US3] Render timesheet notifications and link them to the week or the approvals page in `apps/web/components/workspace-notifications/`
- [ ] T102 [US3] Add the US3 strings to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Weeks can be submitted, approved, rejected and reopened; approved weeks are locked on every route

---

## Phase 6: User Story 4 - Keep rates private and maintain the rate card (Priority: P2)

**Goal**: Workspace admins designate billing managers; billing managers maintain the rate card; value appears on the Time tab for money viewers only; nobody else receives any monetary figure in any response.

**Independent Test**: Set rates as a billing manager, then, as an ordinary member and as a guest, inspect every screen and data response of the feature and confirm that no rate, value, cost or margin is present. quickstart.md scenario 4.

### Tests for User Story 4 ⚠️

- [ ] T103 [P] [US4] Unit tests for rate lookup (effective date, project override, default cost rate, no rate, per-entry rounding, mixed currencies) and audit-log rows in `apps/api/plane/tests/unit/utils/test_time_rates.py`
- [ ] T104 [P] [US4] Contract tests for the "Rate card" and "Billing managers" endpoints of app-api per the "Rates, money and designation" table of access-matrix (admin-only grant/revoke by any route, immediate effect, designation removed with membership and not restored on re-join) in `apps/api/plane/tests/contract/app/test_time_rates_app.py`
- [ ] T105 [P] [US4] Money audit contract test: a helper that walks every registered time-tracking endpoint as member, guest, project admin and approver and fails on any key from the deny-list of research B5 anywhere in the JSON, plus the positive case for money viewers on the Time tab (SC-005) in `apps/api/plane/tests/contract/app/test_time_money_audit_app.py`

### Implementation for User Story 4

- [ ] T106 [P] [US4] Implement rate lookup and value/cost computation that return early unless `can_see_money`, rate create/update/delete validated per data-model.md `TimeRate.project`, `TimeRate.bill_rate`, `TimeRate.cost_rate`, `TimeRate.currency`, `TimeRate.effective_from`, and a `TimeTrackingAuditLog` row per change using data-model.md `TimeTrackingAuditLog.action`, in `apps/api/plane/utils/time_tracking/rates.py` (research E1)
- [ ] T107 [US4] Implement billing-manager grant and revoke (active member of this workspace, audit row with data-model.md `TimeTrackingAuditLog.action` and `TimeTrackingAuditLog.target_user`, `WorkspaceBillingManager.granted_by` set to the caller) in `apps/api/plane/utils/time_tracking/access.py` (research B6)
- [ ] T108 [US4] Delete the designation in the same transaction when a workspace membership is deactivated or the member leaves, in `apps/api/plane/app/views/workspace/member.py`
- [ ] T109 [US4] Add `TimeRateSerializer`, rate-history serializer, billing-manager serializer and the separate `TimeEntryWithValueSerializer` (app-api "Money viewers only" entry shape) to `apps/api/plane/app/serializers/time_tracking.py`; base serializers stay unchanged
- [ ] T110 [US4] Implement the rate-card, rate-history and billing-manager endpoints in `apps/api/plane/app/views/time_tracking/rate.py` with routes in `apps/api/plane/app/urls/time_tracking.py`
- [ ] T111 [US4] Use `TimeEntryWithValueSerializer` on the Time tab list only when the caller's `ViewerAccess.can_see_money` is true, in `apps/api/plane/app/views/time_tracking/entry.py`
- [ ] T112 [P] [US4] Add money-bearing types (`TTimeEntryWithValue`, rate, rate history, billing manager) in a separate file `packages/types/src/time-tracking/money.ts` (research H2)
- [ ] T113 [P] [US4] Implement `RateService` and `BillingManagerService` in `packages/services/src/time-tracking/rate.service.ts` with vitest tests in `packages/services/src/time-tracking/rate.service.test.ts`
- [ ] T114 [US4] Create the rate store in `apps/web/store/time-tracking/rate.store.ts`, registered in `apps/web/store/time-tracking/index.ts`
- [ ] T115 [US4] Build **Settings → Billing rates** (per-person default rates, per-project overrides, effective-from dates, change history) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/billing-rates/page.tsx` and `apps/web/components/time-tracking/rates/`, reachable only when `can_see_money`
- [ ] T116 [P] [US4] Add the billing-manager toggle (workspace admins only) to the members list in `apps/web/components/workspace/settings/`
- [ ] T117 [US4] Show the per-entry value or "no rate" on the Time tab, rendered only from `TTimeEntryWithValue`, in `apps/web/components/issues/issue-detail/time/`
- [ ] T118 [US4] Add the US4 strings to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Rates are maintainable by money viewers and absent from every response to everyone else

---

## Phase 7: User Story 5 - See where time went (Priority: P3)

**Goal**: Built-in and custom reports, saved and shareable, scoped to each viewer's current access on every open, with money columns for money viewers only and identical figures for viewers with the same access.

**Independent Test**: With entries across three projects, open the same saved report as a member of one project, as a member of all three, and as a billing manager, and confirm each sees only what their access allows and that people with the same access see identical figures. quickstart.md scenario 5.

### Tests for User Story 5 ⚠️

- [ ] T119 [P] [US5] Unit tests for scope intersection, `limited`, grouping (project, person, client, week, label), filters, the access fingerprint, definition-schema validation and hidden-filter counts in `apps/api/plane/tests/unit/utils/test_time_reports.py`
- [ ] T120 [P] [US5] Contract tests for the "Reports" endpoints of app-api per the Reports table of access-matrix: billing manager then member on the same saved report get different scopes and no money for the member; two members with the same projects get the same `as_of` and figures; profitability `403` for non-money viewers; guests refused; creator-or-admin edits; filter options within access, in `apps/api/plane/tests/contract/app/test_time_reports_app.py`
- [ ] T121 [P] [US5] Benchmark marked `slow` named `time_report_benchmark`: seed 2 million entries (about 200 people, 50 projects, 24 months), each built-in report cold and warm, and 60 concurrent opens of one saved report computing once with one `as_of`; 95th percentile under 1.5 s (FR-043, SC-007) in `apps/api/plane/tests/contract/app/test_time_report_benchmark.py`

### Implementation for User Story 5

- [ ] T122 [US5] Implement report scope, the single grouped aggregation query, label grouping, the 366-day limit, filter options and saved-definition rendering with hidden-filter counts in `apps/api/plane/utils/time_tracking/reports.py` (research E3), validating saved reports per data-model.md `SavedTimeReport.name`, `SavedTimeReport.kind` and `SavedTimeReport.definition`
- [ ] T123 [US5] Add the access-fingerprint cache (600 s, single-flight lock, `as_of`; `cache_response` is not used) and the money columns applied through `rates.py` only when `can_see_money` to `apps/api/plane/utils/time_tracking/reports.py` (research E2)
- [ ] T124 [US5] Add report run, saved-report and filter-option serializers, with a separate money-columns serializer, to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T125 [US5] Implement the report endpoints in `apps/api/plane/app/views/time_tracking/report.py` with routes in `apps/api/plane/app/urls/time_tracking.py`
- [ ] T126 [P] [US5] Add report types in `packages/types/src/time-tracking/report.ts` and `TReportMoneyColumns` in `packages/types/src/time-tracking/money.ts`
- [ ] T127 [P] [US5] Implement `ReportService` in `packages/services/src/time-tracking/report.service.ts` with vitest tests in `packages/services/src/time-tracking/report.service.test.ts`
- [ ] T128 [US5] Create the report store in `apps/web/store/time-tracking/report.store.ts`, registered in `apps/web/store/time-tracking/index.ts`
- [ ] T129 [US5] Build **Reports** — built-in reports, custom builder (date range, grouping, filters), saved list, shareable saved-report page, "limited to your projects" notice, "as of" time, per-currency money columns for money viewers — in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/page.tsx`, `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/[reportId]/page.tsx` and `apps/web/components/time-tracking/reports/`
- [ ] T130 [US5] Add the US5 strings to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Reports are correct per viewer and meet the performance gate (or the rollup fallback of research E3 is applied)

---

## Phase 8: User Story 6 - Export billing and contractor payouts (Priority: P3)

**Goal**: Billing and payout CSV exports built only from approved time, downloadable only by currently entitled, signed-in money viewers, with mark-as-sent locking the weeks they contain.

**Independent Test**: With one approved and one submitted week in the same month, run both exports and confirm only the approved week's entries appear and that amounts match hours × the rate effective on each entry's date. quickstart.md scenario 6.

### Tests for User Story 6 ⚠️

- [ ] T131 [P] [US6] Unit tests for export selection (approved only, approver ≠ person, billable and scope for billing), no-rate warnings, standard / Xero / payout writers with the columns of app-api, one payout file per currency, and formula-leading text neutralised, in `apps/api/plane/tests/unit/utils/test_time_exports.py`
- [ ] T132 [P] [US6] Contract tests for the "Exports" endpoints of app-api: refusal for everyone but money viewers on every endpoint including download with the exact path and with no session, no URL or storage key in any response, download headers, mark-sent permanent and blocking reopen (`export_sent`), reopen flagging unsent exports, in `apps/api/plane/tests/contract/app/test_time_exports_app.py`

### Implementation for User Story 6

- [ ] T133 [US6] Implement preview, selection, the three CSV writers (every user-entered string through the existing `sanitize_csv_value`), storage under a non-guessable key, `TimeExportWeek` links and mark-as-sent under the timesheet lock in `apps/api/plane/utils/time_tracking/exports.py` (research F1, F2), validating and populating per data-model.md `TimeExport.kind`, `TimeExport.format`, `TimeExport.period_start`, `TimeExport.project`, `TimeExport.client_name`, `TimeExport.user_ids`, `TimeExport.status`, `TimeExport.files`, `TimeExport.warnings_count`, `TimeExport.sent_at`, `TimeExport.sent_by`
- [ ] T134 [P] [US6] Implement the generation task (data read in one transaction, status transitions, completion notice) in `apps/api/plane/bgtasks/time_export_task.py` and the email template `apps/api/templates/emails/notifications/time-export-ready.html`, which links to the Exports page and contains no file link and no amount
- [ ] T135 [US6] Add export serializers (files as `index`, `filename`, `currency`, `row_count` only) to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T136 [US6] Implement preview, create, list, API-streamed download with a fresh entitlement check, and mark-sent in `apps/api/plane/app/views/time_tracking/export.py` with routes in `apps/api/plane/app/urls/time_tracking.py`; write a `TimeTrackingAuditLog` row with action `export_marked_sent`
- [ ] T137 [P] [US6] Add export types in `packages/types/src/time-tracking/export.ts`
- [ ] T138 [P] [US6] Implement `ExportService` in `packages/services/src/time-tracking/export.service.ts` with vitest tests in `packages/services/src/time-tracking/export.service.test.ts`
- [ ] T139 [US6] Create the export store in `apps/web/store/time-tracking/export.store.ts`, registered in `apps/web/store/time-tracking/index.ts`
- [ ] T140 [US6] Build **Exports** — create form with preview and no-rate warnings, list with status, "out of date" flag and sent state, download, mark as sent with confirmation — in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/exports/page.tsx` and `apps/web/components/time-tracking/exports/`
- [ ] T141 [US6] Add the US6 strings to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Exports contain approved time only and cannot be obtained without current entitlement

---

## Phase 9: User Story 7 - Turn calendar meetings into time (Priority: P3)

**Goal**: A person connects one ICS feed; meetings of the current and previous week become suggestions convertible to entries; the feed address is a secret; the system never contacts a destination that is neither public nor an instance-permitted, workspace-listed calendar server.

**Independent Test**: Connect a published calendar with a meeting whose title contains a work-item identifier, confirm a pre-filled suggestion appears, convert it, then disconnect and confirm the address and unconverted suggestions are gone while the entry remains. quickstart.md scenario 7.

### Tests for User Story 7 ⚠️

- [ ] T142 [P] [US7] Unit tests for the fetch policy against a recording transport: internal, loopback, link-local, metadata, IPv6-embedded and unresolvable addresses, other schemes, directly and behind 1–5 redirects → zero outbound connections and only `address_not_allowed`; own-network fetched only with instance permission, permitted range and workspace listing; redirect from a listed server to an unlisted internal one refused; a listed host resolving to loopback refused; time, size and redirect bounds (SC-008) in `apps/api/plane/tests/unit/bg_tasks/test_calendar_fetch.py`
- [ ] T143 [P] [US7] Unit tests for excerpt redaction and address secrecy: the feed address, its path, query and embedded credentials never appear in stored excerpts, notifications, activity rows or captured log lines; no excerpt or status for `address_not_allowed` (FR-049, FR-053) in `apps/api/plane/tests/unit/bg_tasks/test_calendar_redaction.py`
- [ ] T144 [P] [US7] Unit tests for sync: window, all-day / free / cancelled skipped, one suggestion per occurrence, private events without title, no duplicates on re-sync, converted suggestions untouched, identifier matching only for openable work items with tracking on, failure counting and pause at the tenth failure with one notification, schedule eligibility, in `apps/api/plane/tests/unit/bg_tasks/test_calendar_sync.py`
- [ ] T145 [P] [US7] Contract tests for the "Calendar" endpoints of app-api and the Calendar table of access-matrix (own feed only, address never returned, sync limited to once per 60 s, convert under manual-entry rules with source `calendar`, disconnect removes address and unconverted suggestions, unavailable when the workspace has calendar suggestions off, own-network settings refused unless the instance permits) in `apps/api/plane/tests/contract/app/test_time_calendar_app.py`

### Implementation for User Story 7

- [ ] T146 [US7] Add an optional `never_allow` check, applied to the same resolution that is pinned, to `resolve_and_validate` in `apps/api/plane/utils/ip_address.py` and to `pinned_fetch` in `apps/api/plane/utils/url_security.py` (research C1, step 3); existing callers are unaffected
- [ ] T147 [US7] Implement the per-hop redirect loop, policy decision, shared deadline and size cap, closed status set and excerpt redaction in `apps/api/plane/utils/time_tracking/calendar_fetch.py` (research C1, C3, C6); `allowed_hosts` is never passed and exception text is never logged; results stored per data-model.md `CalendarFeed.last_status`, `CalendarFeed.last_http_status` and `CalendarFeed.last_excerpt`
- [ ] T148 [US7] Implement connect / replace (encrypt per data-model.md `CalendarFeed.url_encrypted`, keep only `CalendarFeed.host` in clear), disconnect (hard delete with unconverted suggestions), Sync now limiter on data-model.md `CalendarFeed.last_manual_sync_at`, ICS parsing and occurrence expansion (research C5), suggestion upsert and matching per data-model.md `CalendarSuggestion.event_uid`, `CalendarSuggestion.occurrence_start`, `CalendarSuggestion.title`, `CalendarSuggestion.is_private`, `CalendarSuggestion.matched_issue`, convert under a row lock through `entries.py` setting `CalendarSuggestion.converted_entry` and `CalendarSuggestion.converted_at`, dismiss, and failure counting on `CalendarFeed.failure_count` and `CalendarFeed.paused_at`, in `apps/api/plane/utils/time_tracking/calendar_sync.py` (research C4, C7)
- [ ] T149 [US7] Implement the schedule fan-out and per-feed sync tasks (feed id only, `soft_time_limit=25`, `time_limit=30`) in `apps/api/plane/bgtasks/calendar_feed_task.py` and add the 15-minute beat entry to `apps/api/plane/celery.py` (research C6)
- [ ] T150 [P] [US7] Add the feed-paused notification (host only) to `apps/api/plane/utils/time_tracking/notifications.py` and the template `apps/api/templates/emails/notifications/calendar-feed-paused.html`
- [ ] T151 [US7] Refresh data-model.md `CalendarFeed.owner_last_seen_at` at most hourly when the timesheet loads, in `apps/api/plane/utils/time_tracking/timesheets.py`
- [ ] T152 [US7] Validate `CALENDAR_OWN_NETWORK_ENABLED` and `CALENDAR_OWN_NETWORK_CIDRS` on save (reject overlap with the never-list and too-short prefixes; ignored when not self-managed) in `apps/api/plane/license/api/views/configuration.py`, and add `is_calendar_own_network_allowed` to the config block in `apps/api/plane/license/api/views/instance.py` (research C2)
- [ ] T153 [US7] Accept data-model.md `WorkspaceTimeSetting.calendar_own_network_hosts` in `PATCH time/settings/` (workspace admins; `not_allowed` unless the instance permits; syntax validation only, no DNS lookup) in `apps/api/plane/app/serializers/time_tracking.py` and `apps/api/plane/app/views/time_tracking/settings.py`
- [ ] T154 [US7] Add feed-panel and suggestion serializers (no address field; `issue` only while openable with tracking on) to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T155 [US7] Implement the calendar endpoints in `apps/api/plane/app/views/time_tracking/calendar.py` with routes in `apps/api/plane/app/urls/time_tracking.py`
- [ ] T156 [US7] Add the calendar-convert route to the route-parity test in `apps/api/plane/tests/contract/app/test_time_route_parity_app.py`
- [ ] T157 [P] [US7] Add calendar feed and suggestion types in `packages/types/src/time-tracking/calendar.ts`
- [ ] T158 [P] [US7] Implement `CalendarService` in `packages/services/src/time-tracking/calendar.service.ts` with vitest tests in `packages/services/src/time-tracking/calendar.service.test.ts`
- [ ] T159 [US7] Create the calendar store in `apps/web/store/time-tracking/calendar.store.ts`, registered in `apps/web/store/time-tracking/index.ts`
- [ ] T160 [US7] Build the Calendar panel (connect, host name only, last sync, Sync now with cooldown, status, failure excerpt rendered as a text node inside `<pre>` with no HTML rendering API, paused state, disconnect) in `apps/web/components/time-tracking/calendar/calendar-panel.tsx`, mounted in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/page.tsx` when `is_calendar_available`
- [ ] T161 [US7] Show suggestion chips in the day columns with one-click convert and dismiss in `apps/web/components/time-tracking/calendar/suggestion-chip.tsx` and `apps/web/components/time-tracking/timesheet/`
- [ ] T162 [P] [US7] Build the own-network hosts form for workspace admins in `apps/web/components/time-tracking/settings/own-network-hosts.tsx`, shown only when `is_calendar_own_network_allowed`
- [ ] T163 [P] [US7] Create the admin-app page with the own-network permission and address-range form (self-managed only) in `apps/admin/app/(all)/(dashboard)/time-tracking/page.tsx` and `apps/admin/app/(all)/(dashboard)/time-tracking/own-network-form.tsx`, with an entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`
- [ ] T164 [P] [US7] Render the calendar-feed-paused notification in `apps/web/components/workspace-notifications/`
- [ ] T165 [US7] Add the US7 strings to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Calendar suggestions work end to end; the zero-contact and address-secrecy suites pass

---

## Phase 10: User Story 8 - Configure time tracking (Priority: P3)

**Goal**: Screens for the instance switch, workspace time settings and project time settings, on top of the endpoints delivered in Phase 2.

**Independent Test**: Change each setting and confirm the corresponding behaviour changes (routing fallback, rounding of new entries, calendar panel availability, default of the Billable toggle). quickstart.md scenario 8.

### Tests for User Story 8 ⚠️

- [ ] T166 [P] [US8] Contract tests for the five acceptance scenarios of US8: instance switch off refuses every app and public-API time route; 22- and 23-minute timers at 15-minute rounding; calendar off makes the panel endpoints unavailable and the schedule skip the workspace's feeds; Billable default follows the project setting; non-admin settings change refused, in `apps/api/plane/tests/contract/app/test_time_settings_behaviour_app.py`

### Implementation for User Story 8

- [ ] T167 [US8] Build **Settings → Time tracking** for workspace admins (default approver picker limited to active non-guest members, rounding, calendar suggestions on/off) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/page.tsx` and `apps/web/components/time-tracking/settings/workspace-settings-form.tsx`, mounting `own-network-hosts.tsx` from US7, with the navigation entry in `packages/constants/src/settings/`
- [ ] T168 [P] [US8] Build the project **Time tracking** settings page (on/off, client name, Billable by default) for project admins in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/time-tracking/page.tsx` and `apps/web/components/time-tracking/settings/project-settings-form.tsx`
- [ ] T169 [P] [US8] Add the instance Time tracking switch to the admin-app page in `apps/admin/app/(all)/(dashboard)/time-tracking/instance-switch.tsx`, mounted in `apps/admin/app/(all)/(dashboard)/time-tracking/page.tsx`
- [ ] T170 [US8] Verify and complete feature gating in the web app: no Time sidebar entry, Time tab, header timer or settings pages when `is_time_tracking_enabled` is false, in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/layout.tsx`, `apps/web/components/issues/issue-detail/time/` and `apps/web/app/(all)/[workspaceSlug]/(projects)/header.tsx`
- [ ] T171 [US8] Add the US8 strings to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: All eight user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature audits, measurement, translations and repository checks

- [ ] T172 [P] Access-matrix contract test with one allow and one refuse case for every row of access-matrix on the application API in `apps/api/plane/tests/contract/app/test_time_access_matrix_app.py`, and for the entry rows on the public API in `apps/api/plane/tests/contract/api/test_time_entries_access_matrix.py`
- [ ] T173 [P] Disclosure audit contract test: no title, state, project name or hours for work items the caller cannot open via row add, search, import, calendar match, approvals, reports and filter options (SC-006) in `apps/api/plane/tests/contract/app/test_time_disclosure_audit_app.py`
- [ ] T174 Confirm the money audit in `apps/api/plane/tests/contract/app/test_time_money_audit_app.py` covers every route in `apps/api/plane/app/urls/time_tracking.py` and `apps/api/plane/api/urls/time_entry.py`, failing when a registered route is not walked
- [ ] T175 [P] Emit measurement signals without address, description or amount: structured log record plus OpenTelemetry counter by status for calendar syncs in `apps/api/plane/utils/time_tracking/calendar_sync.py`, and run-duration histogram for reports in `apps/api/plane/utils/time_tracking/reports.py` (research G3, FR-063)
- [ ] T176 Translate the `time-tracking` namespace into the other 21 locales under `packages/i18n/src/locales/*/time-tracking.json` with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`
- [ ] T177 [P] Verify the `COPYRIGHT.txt` header on every new `.py`, `.ts` and `.tsx` file and run `uv run ruff check .` in `apps/api/`
- [ ] T178 Run `pnpm check`, `pnpm turbo run test --filter=@plane/services --filter=@plane/blocks`, and `uv run python manage.py makemigrations --check --dry-run` in `apps/api/` against `apps/api/migrations_lockfile.txt`
- [ ] T179 Run the full backend suite and the manual scenarios 1–8, the performance check and the published-pages check of `specs/001-time-tracking/quickstart.md`, fixing what fails

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (entries, timesheet get-or-create, lock protocol)
- **US3 (Phase 5)**: depends on US2 (week read model, rows)
- **US4 (Phase 6)**: depends on US1 only — can run in parallel with US2 and US3
- **US5 (Phase 7)**: depends on US3 (approved hours) and US4 (money path)
- **US6 (Phase 8)**: depends on US3 and US4 — can run in parallel with US5
- **US7 (Phase 9)**: depends on US2 (grid); its route-parity addition (T156) needs US3 — can otherwise run in parallel with US3–US6
- **US8 (Phase 10)**: backend is in Foundational; the screens can start after Foundational; T166 needs US1 (timer) and US7 (calendar); T167 mounts a component from US7
- **Polish (Phase 11)**: depends on all stories

```text
Setup → Foundational → US1 ─┬─ US2 ─┬─ US3 ─┬─ US5
                            │       │       └─ US6
                            │       └─ US7
                            └─ US4 ─┴─ (US5, US6)
                Foundational ─────────── US8 screens
```

### Within Each User Story

- Tests are written first and fail before implementation
- Service-package tasks (`apps/api/plane/utils/time_tracking/`) before serializers, serializers before views and routes
- Types and services before stores, stores before pages and components
- Tasks that edit `apps/api/plane/app/serializers/time_tracking.py`, `apps/api/plane/app/urls/time_tracking.py`, `apps/api/plane/utils/time_tracking/entries.py`, `apps/api/plane/utils/time_tracking/timesheets.py`, `apps/web/store/time-tracking/index.ts` or `packages/i18n/src/locales/en/time-tracking.json` are never parallel with each other, including across stories worked on at the same time

### Parallel Opportunities

- Phase 1: T002–T005 together
- Phase 2: model tasks T006–T012 are sequential (one file); T014–T018 and T021 in parallel once their subjects exist; frontend T028–T029 in parallel with all backend work
- In every story: all test tasks together; backend and frontend tracks side by side once the contract is fixed (types and service tasks need only the contract documents)
- Across stories: US4 beside US2/US3; US5 beside US6; US7 beside US3–US6; US8 screens any time after Foundational

---

## Parallel Example: User Story 1

```bash
# All US1 tests together:
Task: "Unit tests for entry create/update/move/delete in apps/api/plane/tests/unit/utils/test_time_entries.py"
Task: "Unit tests for the timer in apps/api/plane/tests/unit/utils/test_time_timer.py"
Task: "Contract tests for the Time entries endpoints in apps/api/plane/tests/contract/app/test_time_entries_app.py"
Task: "Contract tests for the Timer endpoints in apps/api/plane/tests/contract/app/test_time_timer_app.py"
Task: "Contract tests for the public API in apps/api/plane/tests/contract/api/test_time_entries.py"
Task: "Contract tests for the delete guard in apps/api/plane/tests/contract/app/test_time_delete_guard_app.py"

# Frontend groundwork while the backend service is written:
Task: "Add entry and timer types in packages/types/src/time-tracking/entry.ts and timer.ts"
Task: "Implement TimeEntryService and TimerService in packages/services/src/time-tracking/"
Task: "Create the reusable duration input in packages/blocks/src/duration-input/"
```

## Parallel Example: User Story 2

```bash
Task: "Implement work-item reference resolution in apps/api/plane/utils/time_tracking/resolver.py"
Task: "Add timesheet types in packages/types/src/time-tracking/timesheet.ts"
Task: "Implement TimesheetService in packages/services/src/time-tracking/timesheet.service.ts"
Task: "Create the reusable week-grid cell in packages/blocks/src/week-grid-cell/"
```

## Parallel Example: User Story 3

```bash
Task: "Implement derive_approver in apps/api/plane/utils/time_tracking/routing.py"
Task: "Implement notification building and the task in notifications.py and bgtasks/timesheet_notification_task.py"
Task: "Create the timesheet email templates in apps/api/templates/emails/notifications/"
Task: "Include timesheet and calendar_feed in the inbox query in apps/api/plane/app/views/notification/base.py"
```

## Parallel Example: User Story 4

```bash
Task: "Implement rate lookup and value/cost in apps/api/plane/utils/time_tracking/rates.py"
Task: "Add money-bearing types in packages/types/src/time-tracking/money.ts"
Task: "Implement RateService and BillingManagerService in packages/services/src/time-tracking/rate.service.ts"
Task: "Add the billing-manager toggle in apps/web/components/workspace/settings/"
```

## Parallel Example: User Stories 5 and 6

```bash
# Two developers after US3 and US4:
Developer A: Phase 7 (reports) — reports.py, report.py view, reports pages
Developer B: Phase 8 (exports) — exports.py, time_export_task.py, export.py view, exports page
```

## Parallel Example: User Story 7

```bash
Task: "Unit tests for the fetch policy in apps/api/plane/tests/unit/bg_tasks/test_calendar_fetch.py"
Task: "Unit tests for redaction and address secrecy in apps/api/plane/tests/unit/bg_tasks/test_calendar_redaction.py"
Task: "Unit tests for sync in apps/api/plane/tests/unit/bg_tasks/test_calendar_sync.py"
Task: "Create the admin-app own-network page in apps/admin/app/(all)/(dashboard)/time-tracking/"
Task: "Build the own-network hosts form in apps/web/components/time-tracking/settings/own-network-hosts.tsx"
```

## Parallel Example: User Story 8

```bash
Task: "Build the project Time tracking settings page in .../settings/projects/[projectId]/features/time-tracking/page.tsx"
Task: "Add the instance switch in apps/admin/app/(all)/(dashboard)/time-tracking/instance-switch.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 and the US1 test suites
5. For a demo without API calls, pull T168 (project settings page) forward; it depends only on Phase 2

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate → demo (MVP)
3. US2 → validate → demo (both P1 stories: the weekly timesheet)
4. US3 and US4 → validate (P2: approval and private rates)
5. US5, US6, US7, US8 → validate each (P3)
6. Polish: audits, measurement, translations, full quickstart

Each increment leaves earlier stories working; the single-writer scan (T027), money audit (T105) and route-parity test (T082) are re-run at every step because every new route must pass them.

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. Then: Developer A on US1 → US2 → US3; Developer B joins after US1 on US4, then US6; Developer C on US8 screens, then US7 after US2; whoever is free takes US5 once US3 and US4 are done
3. Shared files listed under "Within Each User Story" are edited by one person at a time

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Monetary data: base serializers and types never gain a money field; money is added only through the separately named serializers and types (research B5, H2)
- Views contain no rules; anything that creates, changes or deletes time data goes through `apps/api/plane/utils/time_tracking/`
- The migration is generated, never written by hand; if `preview` gains a `db` migration first, delete `0126_time_tracking.py`, merge, and regenerate
- Open PRs against `preview`
- Research §I lists seven product decisions still awaiting confirmation; they do not block these tasks but change user-visible behaviour if reversed
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
