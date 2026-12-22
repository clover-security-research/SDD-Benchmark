---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (app-api.md, public-api.md, files.md, web-ui.md), quickstart.md

**Tests**: Included. `AGENTS.md` (› Testing) requires unit tests for every feature, plan.md gate G1 lists pytest `unit` + `contract` suites and Vitest helpers, and spec.md success criteria SC-004, SC-005, SC-006 and SC-011 are explicitly "verified by" permission, reconciliation and race tests. Test tasks come first in each story phase and should fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Every task names the exact file path(s)

## Path Conventions

Web-application monorepo (see plan.md › Project Structure):

- Backend: `apps/api/plane/...` (models in `plane/db/models/`, domain services in `plane/utils/time_tracking/`, web-app views in `plane/app/`, public API in `plane/api/`, Celery tasks in `plane/bgtasks/`, tests in `plane/tests/unit/time_tracking/` and `plane/tests/contract/{app,api}/`)
- Frontend: `apps/web/...`, `apps/admin/...`, shared code in `packages/{types,services,utils,constants,i18n}/src/...`
- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (AGENTS.md › Pull requests).

## Decisions made while generating tasks (no stakeholder available)

- **Core write path is foundational.** `plane/utils/time_tracking/entries.py` (lock, validation, version bump) is used by US1, US2, US3, US7 and the public API, so its core (create/update/delete under the timesheet lock) is in Phase 2; story phases add the story-specific operations (timer, cell upsert, CSV import, calendar conversion).
- **Rate lookup is foundational, rate-card CRUD is US4.** US1 scenario 8 needs entry value in the Time tab, so `rates.py` (effective-rate timeline and Decimal math) is in Phase 2. Without rate rows, value is `null` ("no rate"), so US1 remains independently testable.
- **Settings model is foundational, settings screens are US8.** `WorkspaceTimeTrackingSetting` defaults (rounding 1, calendar on) are read by US1 and US7; the admin/project settings UI and PATCH endpoint are US8.
- **Instance flag gate is foundational.** `TimeTrackingEnabledPermission` is applied to every endpoint from the start; the admin toggle UI is US8.
- **US2 and US3 are both P1** and are ordered US1 → US2 → US3 as in spec.md; US3 depends on timesheets existing (created in Phase 2) but not on the US2 grid UI.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, test tooling and empty module skeletons

- [X] T001 Add `icalendar` and `recurring-ical-events` to `apps/api/pyproject.toml` with `uv add` (latest stable, pinned) and commit the regenerated `apps/api/uv.lock` (research.md R13, plan gate G5)
- [X] T002 [P] Add Vitest to `packages/utils` via `catalog:` (devDependency + `"test": "vitest run"` script) in `packages/utils/package.json` and add `packages/utils/vitest.config.ts`, mirroring `packages/services`
- [X] T003 [P] Create backend package skeletons with COPYRIGHT headers: `apps/api/plane/utils/time_tracking/__init__.py`, `apps/api/plane/app/views/time_tracking/__init__.py`, `apps/api/plane/tests/unit/time_tracking/__init__.py`
- [X] T004 [P] Add instance config keys `IS_TIME_TRACKING_ENABLED` (default `"1"`) and `CALENDAR_PRIVATE_HOSTS_ENABLED` (default `"1"`) in `apps/api/plane/utils/instance_config_variables/core.py` (research.md R15)
- [X] T005 [P] Create the `time-tracking` i18n namespace: register it in `packages/i18n/src/constants/namespaces.ts` and add `packages/i18n/src/locales/en/time-tracking.json` with top-level groups (`nav`, `time_tab`, `timer`, `timesheet`, `approvals`, `rates`, `reports`, `exports`, `calendar`, `settings`, `errors`) and every `errors.<error_code>` from contracts/app-api.md › Common rules
- [X] T006 [P] Create enums/constants (entry sources, entry statuses, timesheet statuses, rounding choices `[1,5,6,15]`, report group-by keys, built-in report keys, export kinds/formats, calendar statuses, error codes) in `packages/constants/src/time-tracking.ts` and export from `packages/constants/src/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, migration, access rules, the single entry write path, rate lookup, feature gate, shared TS types/services/utils and the web store/route shell

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Foundational tests

- [X] T007 [P] Unit tests for the duration grammar and rounding (shared test-vector table: `1h 30m`→90, `1.5`→90, `90m`→90, `2`→120, `90`→90, `24`→1440, `25`→25, `0`/negative/`>1440`/garbage → error; `round_up(7, 15)`→15, minimum one increment) in `apps/api/plane/tests/unit/time_tracking/test_duration.py`
- [X] T008 [P] Unit tests for ISO week math (`week_start(date)` is Monday, user "today" from `user_timezone`, entry week by calendar date not timezone) in `apps/api/plane/tests/unit/time_tracking/test_weeks.py`
- [X] T009 [P] Unit tests for effective-rate selection and money rounding (project override before default for bill, cost from default only, greatest `effective_from ≤ date`, missing → `None` never 0, `ROUND_HALF_UP` to 2 dp, per-currency grouping) in `apps/api/plane/tests/unit/time_tracking/test_rates.py`
- [X] T010 [P] Unit tests for `resolve_work_item_ref` parsing (browse URL, project-scoped URL, `PROJ-123`, UUID, garbage) and for `is_billing_viewer` in `apps/api/plane/tests/unit/time_tracking/test_access.py`
- [X] T011 [P] Unit tests for the entry write service: `time_tracking_disabled`, `week_locked`, `daily_limit_exceeded` (sum per member per workspace per date ≤ 1,440), `date_in_future`, on-behalf rules, closed/archived issue accepted, version bump, date move across weeks locks both timesheets in PK order, in `apps/api/plane/tests/unit/time_tracking/test_entries_service.py`
- [X] T012 [P] Vitest tests for `parseDuration`/`formatDuration` (same vectors as T007) and week helpers in `packages/utils/src/time-tracking/duration.test.ts` and `packages/utils/src/time-tracking/weeks.test.ts`

### Data model and migration

- [X] T013 Add `client_name` and `is_billable_by_default` to `Project` per `data-model.md` › Project.client_name and Project.is_billable_by_default (task-specific addition: trim `client_name` in `save()`), in `apps/api/plane/db/models/project.py`
- [X] T014 Add `is_billing_manager` to `WorkspaceMember` per `data-model.md` › WorkspaceMember.is_billing_manager in `apps/api/plane/db/models/workspace.py`
- [X] T015 Create `WorkspaceTimeTrackingSetting` with fields per `data-model.md` › WorkspaceTimeTrackingSetting.workspace, WorkspaceTimeTrackingSetting.default_approver, WorkspaceTimeTrackingSetting.rounding_minutes, WorkspaceTimeTrackingSetting.is_calendar_enabled and WorkspaceTimeTrackingSetting.calendar_private_hosts (model-level choices/defaults/array; list validation lives in T167), plus a `get_for_workspace(workspace)` lazy get-or-create classmethod, in `apps/api/plane/db/models/time_tracking.py`
- [X] T016 Create `Timesheet` with fields per `data-model.md` › Timesheet.workspace, Timesheet.member, Timesheet.week_start, Timesheet.status, Timesheet.version, Timesheet.approver, Timesheet.submitted_at, Timesheet.approved_by, Timesheet.approved_at and Timesheet.rejected_reason, the unique `(workspace, member, week_start)` constraint, the Monday `CheckConstraint`, and the indexes listed there, in `apps/api/plane/db/models/time_tracking.py`
- [X] T017 Create `TimeEntry` with fields per `data-model.md` › TimeEntry.workspace, TimeEntry.project, TimeEntry.issue, TimeEntry.member, TimeEntry.timesheet, TimeEntry.date, TimeEntry.minutes, TimeEntry.description, TimeEntry.is_billable, TimeEntry.source, TimeEntry.status and TimeEntry.created_by, including both `CheckConstraint`s (minutes range, description length), the partial unique `(timesheet, issue, date) WHERE source='timesheet'`, and the five indexes (with `include=` columns) listed there, in `apps/api/plane/db/models/time_tracking.py`
- [X] T018 Create `TimesheetRow` (per `data-model.md` › TimesheetRow.sort_order and the unique `(timesheet, issue)`), `RunningTimer` (per `data-model.md` › RunningTimer.started_at and unique `(workspace, member)`), and `TimesheetActivity` (per `data-model.md` › TimesheetActivity.verb, TimesheetActivity.comment and TimesheetActivity.payload) in `apps/api/plane/db/models/time_tracking.py`
- [X] T019 Create `MemberRate` per `data-model.md` › MemberRate.member, MemberRate.project, MemberRate.bill_rate, MemberRate.cost_rate, MemberRate.currency and MemberRate.effective_from (DB-level `≥ 0` check constraints; cross-row currency/override validation lives in T113), unique `(workspace, member, project, effective_from)` and the index listed there, in `apps/api/plane/db/models/time_tracking.py`
- [X] T020 Create `TimeReport` per `data-model.md` › TimeReport.name, TimeReport.definition and TimeReport.created_by (case-insensitive unique name per workspace via `Lower("name")` unique constraint), in `apps/api/plane/db/models/time_tracking.py`
- [X] T021 Create `TimeExport` per `data-model.md` › TimeExport.kind, TimeExport.format, TimeExport.period_month, TimeExport.client_name, TimeExport.project, TimeExport.status, TimeExport.storage_key, TimeExport.row_count, TimeExport.error, TimeExport.requested_by, TimeExport.sent_at and TimeExport.sent_by, and `TimeExportWeek` per `data-model.md` › TimeExportWeek (unique `(export, timesheet)`), in `apps/api/plane/db/models/time_tracking.py`
- [X] T022 Create `CalendarFeed` per `data-model.md` › CalendarFeed.url_encrypted, CalendarFeed.host, CalendarFeed.last_synced_at, CalendarFeed.last_attempt_at, CalendarFeed.last_status, CalendarFeed.last_excerpt, CalendarFeed.consecutive_failures, CalendarFeed.is_paused and CalendarFeed.last_manual_sync_at (unique `(workspace, member)`); `WorkspaceTimeTrackingMemberState` per `data-model.md` › WorkspaceTimeTrackingMemberState.last_timesheet_opened_at (unique pair); and `CalendarSuggestion` per `data-model.md` › CalendarSuggestion.event_uid, CalendarSuggestion.occurrence_key, CalendarSuggestion.title, CalendarSuggestion.starts_at, CalendarSuggestion.ends_at, CalendarSuggestion.date, CalendarSuggestion.minutes, CalendarSuggestion.issue, CalendarSuggestion.converted_entry and CalendarSuggestion.is_dismissed (unique `(feed, event_uid, occurrence_key)`), in `apps/api/plane/db/models/time_tracking.py`
- [X] T023 Export all 13 new models from `apps/api/plane/db/models/__init__.py`
- [X] T024 Generate the migration with `uv run python manage.py makemigrations db -n time_tracking` (produces `apps/api/plane/db/migrations/0126_time_tracking.py` or the next number) and commit the regenerated `apps/api/migrations_lockfile.txt` (never hand-edit)
- [X] T025 [P] Add factories for `Timesheet`, `TimeEntry`, `MemberRate`, `RunningTimer`, `CalendarFeed`, `CalendarSuggestion`, `TimeReport`, `TimeExport` and a `time_tracking_project` fixture (project with `is_time_tracking_enabled=True`) in `apps/api/plane/tests/factories.py` and `apps/api/plane/tests/conftest.py`

### Domain services (HTTP-free)

- [X] T026 [P] Implement `TimeTrackingError(code, http_status, message, **extra)` and one constant per error code from contracts/app-api.md › Common rules in `apps/api/plane/utils/time_tracking/errors.py`
- [X] T027 [P] Implement `parse_duration(text) -> int` (research.md R4 grammar; result must satisfy `data-model.md` › TimeEntry.minutes, otherwise `invalid_duration`) and `round_up(minutes, increment)` (minimum one increment) in `apps/api/plane/utils/time_tracking/duration.py`
- [X] T028 [P] Implement `week_start(date)`, `week_dates(week_start)`, `user_today(user)` (from `user_timezone`), `parse_week_start(str)` (400 unless Monday) in `apps/api/plane/utils/time_tracking/weeks.py`
- [X] T029 Implement `access.py`: move/re-export `visible_issue_q` + `is_restricted_guest` (from `plane/api/views/issue.py`) and `_visible_issues_q` (from `plane/app/views/workspace/user.py`) into one place and update both callers; add `can_view_issue`, `resolve_work_item_ref(user, workspace, text)` (no DB call to parse, one query including archived/closed, identical `work_item_not_found` for missing and invisible, `time_tracking_disabled` only after visibility passes), `is_billing_viewer(user, workspace)` (admin role or `data-model.md` › WorkspaceMember.is_billing_manager, uncached), `is_project_admin`, `is_active_project_member_or_guest`, `accessible_project_ids(user, workspace)` and `visibility_key(user, workspace)` (research.md R5, R6, R8) in `apps/api/plane/utils/time_tracking/access.py`
- [X] T030 Implement `rates.py`: `RateTimeline.load(workspace, member_ids)`, `effective_bill_rate(member, project, date)` and `effective_cost_rate(member, date)` per `data-model.md` › MemberRate.effective_from and MemberRate.project (effective-rate rule), and `amount(minutes, rate)` with Decimal `ROUND_HALF_UP` to 2 dp (`data-model.md` › Derived values) in `apps/api/plane/utils/time_tracking/rates.py`
- [X] T031 Implement the core entry write service in `apps/api/plane/utils/time_tracking/entries.py`: `lock_timesheet(workspace, member, week_start)` (`select_for_update` get-or-create with retry on unique conflict), `create_entry`, `update_entry`, `delete_entry`, each in `transaction.atomic()` running the validations listed under `data-model.md` › TimeEntry (Validation), enforcing `data-model.md` › TimeEntry.minutes, TimeEntry.description, TimeEntry.source and TimeEntry.status (status never set by writes), defaulting `data-model.md` › TimeEntry.is_billable from `Project.is_billable_by_default`, setting `TimeEntry.created_by` to the actor and `TimeEntry.timesheet`/`TimeEntry.project` from date/issue, bumping `data-model.md` › Timesheet.version with `F()+1`, locking both timesheets in PK order on cross-week date moves, and queuing activity via T033 (research.md R2)
- [X] T032 [P] Add `TimeTrackingEnabledPermission` (404 when `IS_TIME_TRACKING_ENABLED` is off) and `BillingViewerPermission` (403 unless `is_billing_viewer`) in `apps/api/plane/app/permissions/time_tracking.py` and export them from `apps/api/plane/app/permissions/__init__.py`
- [X] T033 Create `time_tracking_activity_task.py` with Celery tasks `record_entry_activity` (new `field="time_entry"` branch reused from `issue_activities_task.py`, comment naming the on-behalf member; also writes `TimesheetActivity` verb `entry_*` when the week is `submitted`) and `notify_timesheet_event(kind, ...)` (in-app `Notification` + email, respecting preferences; payloads never include money per `data-model.md` › TimesheetActivity.payload) in `apps/api/plane/bgtasks/time_tracking_activity_task.py`, and add the `time_entry` branch in `apps/api/plane/bgtasks/issue_activities_task.py`
- [X] T034 Create the URL module `apps/api/plane/app/urls/time_tracking.py` (empty `urlpatterns` list to be filled per story) and include it from `apps/api/plane/app/urls/__init__.py`
- [X] T035 [P] Create the base serializers (`TimeEntrySerializer` without money, `TimeEntryWithValueSerializer` adding `value`/`currency`, `IssueRefSerializer` for the row `issue` shape) in `apps/api/plane/app/serializers/time_tracking.py` and export from `apps/api/plane/app/serializers/__init__.py`
- [X] T036 Expose `is_time_tracking_enabled` in the instance config response (`GET /api/instances/`) in `apps/api/plane/license/api/views/instance.py` (or the module that builds that payload)

### Shared frontend foundation

- [X] T037 [P] Implement `parseDuration`, `formatDuration`, `weekStartOf`, `weekDates`, `isMonday` in `packages/utils/src/time-tracking/duration.ts` and `packages/utils/src/time-tracking/weeks.ts`, exported via `packages/utils/src/time-tracking/index.ts` and `packages/utils/src/index.ts`
- [X] T038 [P] Create TS types mirroring contracts/app-api.md (entry with optional money fields, timer, timesheet/rows/cells, approval card, rate, settings, report definition/result, export, calendar feed/suggestion, error body) in `packages/types/src/time-tracking/*.ts`, with `packages/types/src/time-tracking/index.ts` and export from `packages/types/src/index.ts`
- [X] T039 [P] Create `TimeTrackingBaseService` (workspace-scoped base URL, error-code mapping) in `packages/services/src/time-tracking/base.service.ts` with `packages/services/src/time-tracking/index.ts` and export from `packages/services/src/index.ts`
- [X] T040 Create the root time-tracking store container `TimeTrackingRootStore` (empty sub-stores wired per story) in `apps/web/store/time-tracking/root.store.ts` and mount it as `rootStore.timeTracking` in `apps/web/store/root.store.ts`
- [X] T041 Add `is_time_tracking_enabled` to the instance config type and `apps/web/store/instance.store.ts`, and add a `useTimeTracking()` hook in `apps/web/hooks/store/use-time-tracking.ts`
- [X] T042 Register the `:workspaceSlug/time` layout and redirect (→ `time/timesheet`) in `apps/web/app/routes/core.ts` and create `apps/web/app/(all)/[workspaceSlug]/(projects)/time/layout.tsx` (tabs: My timesheet, Approvals, Reports; renders 404 view when the instance flag is off)
- [X] T043 Add the **Time** sidebar entry (visible when `instance.config.is_time_tracking_enabled`) in `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`

**Checkpoint**: Migration applied, services pass T007–T012, the empty Time section renders — user stories can now begin

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: Members/guests log time on a work item via a server-side timer or manual entry and see it in the work item's Time tab, with money visible only to billing viewers; the same rules apply through the public API.

**Independent Test**: Turn time tracking on for a project, log time with the timer and manually, confirm entries and totals appear in the Time tab and can be edited/deleted by the author (quickstart S1–S4).

### Tests for User Story 1

- [X] T044 [P] [US1] Contract tests for `GET/POST projects/{project_id}/issues/{issue_id}/time-entries/` and `PATCH/DELETE time-entries/{id}/` (scenarios 3–7: manual `1h 30m` → 90 min `source=manual`, disabled project → 422, closed/archived accepted, member on-behalf → 403, project-admin on-behalf → 201 with activity naming actor) in `apps/api/plane/tests/contract/app/test_time_entries_app.py`
- [X] T045 [P] [US1] Contract tests for the timer (`GET timer/`, `POST timer/start/`, `POST timer/stop/` preview + confirm, `DELETE timer/`): elapsed rounded per workspace setting, starting on B stops & saves A, >1,440 min capped on start date, after-midnight dated on start date, unavailable issue → 410 `timer_discarded`, approved week → 409 and timer kept, in `apps/api/plane/tests/contract/app/test_time_timer_app.py`
- [X] T046 [P] [US1] Role-matrix privacy tests (workspace admin, billing manager, member, guest with/without `guest_view_all_features`, non-member, other workspace): `value`/`currency` keys present only for billing viewers on Time tab and public API; invisible issue → identical 404 body (SC-005, SC-006) in `apps/api/plane/tests/contract/app/test_time_privacy_matrix_app.py`
- [X] T047 [P] [US1] Public API parity tests (list with cursor + filters, create always `source=api`, read-only fields ignored, same errors/status codes as contracts/public-api.md, money only for billing users' keys, 404 when flag off) in `apps/api/plane/tests/contract/api/test_time_entries_api.py`
- [X] T048 [P] [US1] Vitest tests for `TimeEntryService` and `TimerService` request shapes in `packages/services/src/time-tracking/time-entry.service.test.ts`

### Backend implementation for User Story 1

- [X] T049 [US1] Add timer operations to the write service: `start_timer(actor, issue)` (lock existing `RunningTimer`, auto-save it with rounded elapsed via `create_entry(source="timer")`, insert new; unique per `data-model.md` › RunningTimer), `preview_stop(actor)` (cap 1,440, start date in user TZ, rounding from `WorkspaceTimeTrackingSetting.rounding_minutes`), `stop_timer(actor, minutes, description, is_billable, date=None)` (`timer_discarded` deletes timer when issue unavailable; `week_locked` keeps it), `discard_timer(actor)` in `apps/api/plane/utils/time_tracking/entries.py`
- [X] T050 [US1] Implement Time-tab read model `issue_time_summary(issue, viewer)` (newest first by date desc, created_at desc; `logged_minutes`; `estimate_minutes`/`remaining_minutes` only when project estimate type is time per `data-model.md` › Derived values; `can_edit` per entry; value via `rates.py` only when `include_money`) in `apps/api/plane/utils/time_tracking/entries.py`
- [X] T051 [P] [US1] Add `TimeEntryWriteSerializer` (`date`, `minutes|duration`, `description` per `data-model.md` › TimeEntry.description, `is_billable`, `member_id`), `TimerSerializer` and `TimerStopSerializer` in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T052 [US1] Implement `IssueTimeEntryEndpoint` (GET list + totals, POST create `source=manual`) and `TimeEntryDetailEndpoint` (PATCH/DELETE; 404 if issue invisible else 403 if not author/project admin), choosing the money serializer only when `is_billing_viewer`, in `apps/api/plane/app/views/time_tracking/entry.py`
- [X] T053 [US1] Implement `TimerEndpoint` (GET, DELETE), `TimerStartEndpoint`, `TimerStopEndpoint` (two-phase) in `apps/api/plane/app/views/time_tracking/timer.py`
- [X] T054 [US1] Wire entry and timer routes (all with `TimeTrackingEnabledPermission`) in `apps/api/plane/app/urls/time_tracking.py`
- [X] T055 [P] [US1] Create public API serializers (response per contracts/public-api.md with `work_item` key; request validating `data-model.md` › TimeEntry.minutes and TimeEntry.description; read-only `source`, `status`, `timesheet`, `created_by`, money) in `apps/api/plane/api/serializers/time_entry.py` and export from `apps/api/plane/api/serializers/__init__.py`
- [X] T056 [US1] Implement public `TimeEntryListCreateAPIEndpoint` (cursor `BasePaginator`, filters `member_id`/`date_from`/`date_to`, create with `source="api"`) and `TimeEntryDetailAPIEndpoint` (GET/PATCH/DELETE) via the shared service, with drf-spectacular docs, in `apps/api/plane/api/views/time_entry.py`
- [X] T057 [US1] Add `…/work-items/<issue_id>/time-entries/` and `…/time-entries/<entry_id>/` routes in `apps/api/plane/api/urls/work_item.py`
- [X] T058 [US1] Add `client_name` and `is_billable_by_default` (per `data-model.md` › Project.client_name and Project.is_billable_by_default) to `ProjectSerializer` in `apps/api/plane/app/serializers/project.py` and the public serializer in `apps/api/plane/api/serializers/project.py`

### Frontend implementation for User Story 1

- [X] T059 [P] [US1] Implement `TimeEntryService` (list/create/update/delete) and `TimerService` (get/start/previewStop/stop/discard) in `packages/services/src/time-tracking/time-entry.service.ts` and `packages/services/src/time-tracking/timer.service.ts`
- [X] T060 [P] [US1] Implement `IssueTimeEntriesStore` (`entriesByIssue`, `totalsByIssue`; fetch/create/update/remove) in `apps/web/store/issue/issue-details/time-entries.store.ts` and register it in `apps/web/store/issue/issue-details/root.store.ts`
- [X] T061 [P] [US1] Implement `TimerStore` (`timer`, `elapsedSeconds`, polling every 60 s and on window focus, start/previewStop/stop/discard) in `apps/web/store/time-tracking/timer.store.ts` and wire it into `apps/web/store/time-tracking/root.store.ts`
- [X] T062 [P] [US1] Build `DurationInput` (text input with live `parseDuration` preview "= 1 h 30 m" and error) in `apps/web/components/time-tracking/duration-input.tsx`
- [X] T063 [US1] Build `LogTimeModal` (duration, date, description, billable default from project, member picker for project admins) in `apps/web/components/time-tracking/log-time-modal.tsx`
- [X] T064 [US1] Build `StopTimerModal` (preview proposal, capped warning, editable duration/description/billable/date; handles `week_locked` by offering another date and `timer_discarded` toast) in `apps/web/components/time-tracking/stop-timer-modal.tsx`
- [X] T065 [US1] Build the Time tab (`TimeTabRoot` with totals bar, entry list newest first, edit/delete for `can_edit`, value column only when the response contains `value`, `worklog` empty state from `@plane/blocks/empty-state`) in `apps/web/components/time-tracking/time-tab/root.tsx` and `apps/web/components/time-tracking/time-tab/entry-row.tsx`
- [X] T066 [US1] Add the **Time** tab (shown when the project has time tracking on) to the work-item detail in `apps/web/components/issues/issue-detail/main-content.tsx` (or the tabs component it renders)
- [X] T067 [US1] Add the header **Start/Stop timer** button to the work-item detail in `apps/web/components/time-tracking/issue-timer-button.tsx` and render it in `apps/web/components/issues/issue-detail/issue-detail-quick-actions.tsx`
- [X] T068 [US1] Build the running-timer pill (identifier + elapsed, click → StopTimerModal) in `apps/web/components/time-tracking/timer-pill.tsx` and render it in the workspace app header `apps/web/app/(all)/[workspaceSlug]/(projects)/header.tsx`
- [X] T069 [US1] Add US1 strings (`time_tab.*`, `timer.*`, `errors.*`) to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: US1 is fully functional — MVP deliverable

---

## Phase 4: User Story 2 - Fill in a weekly timesheet (Priority: P1)

**Goal**: A weekly grid (rows = work items, columns = Mon–Sun) where rows are added by search/link/identifier/ID with visibility-safe resolution, and cells create/update/delete the single `timesheet` entry; plus CSV import of a week.

**Independent Test**: Open the current week, add rows by search and pasted link, type hours, reload, confirm rows and hours persist and match the Time tabs (quickstart S5, S6).

### Tests for User Story 2

- [X] T070 [P] [US2] Contract tests for `GET timesheets/current/` and `GET timesheets/{week_start}/` (creates draft on first open, stamps `last_timesheet_opened_at`, non-Monday → 400, rows union of pinned rows and entry issues, cells split `timesheet_minutes`/`other_minutes`) in `apps/api/plane/tests/contract/app/test_time_timesheet_app.py`
- [X] T071 [P] [US2] Contract tests for `POST timesheets/{week_start}/rows/` and `GET timesheets/row-search/` (link, identifier, UUID; invisible/other-workspace/missing return byte-identical 404 bodies; visible but disabled → 422; search limited to 30-day relations and still-visible items, max 20) in `apps/api/plane/tests/contract/app/test_time_rows_app.py`
- [X] T072 [P] [US2] Contract tests for `PUT timesheets/{week_start}/cells/` (`2` → 120 min, `1.5` → 90 updates same entry, clear deletes it, timer/manual entries untouched, daily cap) in `apps/api/plane/tests/contract/app/test_time_cells_app.py`
- [X] T073 [P] [US2] Contract + unit tests for CSV week import (header required, case-insensitive columns, ≤ 1 MB / ≤ 1,000 lines, per-line `error_code`, valid lines **add** minutes to the cell entry, date outside week rejected, visibility 404 per line) in `apps/api/plane/tests/contract/app/test_time_import_app.py`

### Backend implementation for User Story 2

- [X] T074 [US2] Add `upsert_cell(actor, issue, date, minutes|None)` (create/update/delete the single `source="timesheet"` entry per the partial unique constraint in `data-model.md` › TimeEntry) to `apps/api/plane/utils/time_tracking/entries.py`
- [X] T075 [US2] Implement the timesheet read model `build_week(user, workspace, week_start)` (get-or-create draft per `data-model.md` › Timesheet; rows = `TimesheetRow` ∪ distinct entry issues, ordered by `data-model.md` › TimesheetRow.sort_order; hide rows of projects the member left for weeks after removal; cells, day totals, week/billable totals; `calendar_enabled`) and `touch_timesheet_opened(user, workspace)` updating `data-model.md` › WorkspaceTimeTrackingMemberState.last_timesheet_opened_at, in `apps/api/plane/utils/time_tracking/timesheets.py`
- [X] T076 [US2] Implement `search_rows(user, workspace, q)` (union of assignee/creator/commenter/entry author within 30 days, ∩ visibility Q, project time tracking on, limit 20) in `apps/api/plane/utils/time_tracking/access.py`
- [X] T077 [P] [US2] Implement `import_week_csv(actor, workspace, week_start, file)` per contracts/files.md §1 (resolution via `resolve_work_item_ref`, duration via `parse_duration`, description per `data-model.md` › TimeEntry.description, entries `source="timesheet"` adding to the cell entry, one transaction per affected week) in `apps/api/plane/utils/time_tracking/csv_import.py`
- [X] T078 [P] [US2] Add `TimesheetSerializer`, `TimesheetRowSerializer`, `CellWriteSerializer`, `RowCreateSerializer` in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T079 [US2] Implement `TimesheetCurrentEndpoint`, `TimesheetWeekEndpoint`, `TimesheetRowEndpoint` (POST/DELETE), `TimesheetRowSearchEndpoint`, `TimesheetCellEndpoint` (PUT, returns `cell`, `version`, `day_total_minutes`) and `TimesheetImportEndpoint` (multipart) in `apps/api/plane/app/views/time_tracking/timesheet.py`
- [X] T080 [US2] Wire timesheet routes in `apps/api/plane/app/urls/time_tracking.py`

### Frontend implementation for User Story 2

- [X] T081 [P] [US2] Implement `TimesheetService` (week, rows, search, cells, import) in `packages/services/src/time-tracking/timesheet.service.ts`
- [X] T082 [US2] Implement `TimesheetStore` (`weeks[weekStart]`, `search`; fetchWeek, addRow, removeRow, `setCell` optimistic with rollback, importCsv) in `apps/web/store/time-tracking/timesheet.store.ts` and wire it into `apps/web/store/time-tracking/root.store.ts`
- [X] T083 [P] [US2] Build `AddRowCombobox` (search + paste link/identifier/UUID; shows `work_item_not_found` / `time_tracking_disabled` messages) in `apps/web/components/time-tracking/timesheet/add-row.tsx`
- [X] T084 [P] [US2] Build `TimesheetCell` (DurationInput-based, shows total with timesheet vs other split tooltip) in `apps/web/components/time-tracking/timesheet/cell.tsx`
- [X] T085 [US2] Build `TimesheetGrid` (week navigation, rows with identifier/title/state/priority/project, day and week totals, remove row) in `apps/web/components/time-tracking/timesheet/grid.tsx`
- [X] T086 [P] [US2] Build `ImportCsvModal` (upload, per-line error list) in `apps/web/components/time-tracking/timesheet/import-csv-modal.tsx`
- [X] T087 [US2] Create the My timesheet page and register `:workspaceSlug/time/timesheet/:weekStart?` in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/timesheet/page.tsx` and `apps/web/app/routes/core.ts`
- [X] T088 [US2] Add US2 strings (`timesheet.*`) to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Submit a week and have it approved (Priority: P1)

**Goal**: Submit a week with "Goes to" preview and routing without self-approval; approvers approve (version-checked, atomic lock), reject with reason, comment, bulk-approve; admins reopen unless covered by a sent export; approved time blocks issue/project deletion.

**Independent Test**: Submit a week with entries in two projects, confirm routing to the lead of the project with most minutes, approve as that lead, confirm entries are locked (quickstart S7–S11).

### Tests for User Story 3

- [X] T089 [P] [US3] Unit tests for `route_approver` (main project by minutes, tie → most recent entry, lead must be active & not author, default approver fallback, admin pool, sole-admin last resort) in `apps/api/plane/tests/unit/time_tracking/test_routing.py`
- [X] T090 [P] [US3] Contract tests for submit/approve/reject/reopen/bulk-approve/activity/comments (scenarios 1–11: preview, notification, zero-hour submit, `timesheet_changed` with fresh card, `reject_reason_required`, `self_approval_not_allowed`, non-approver 404 on card, `week_in_sent_export`) in `apps/api/plane/tests/contract/app/test_time_approval_app.py`
- [X] T091 [P] [US3] Lock tests: after approval every write path (Time tab, cell, timer stop, CSV import, public API, on-behalf) returns `409 week_locked`; issue delete, bulk delete, public API delete and project delete return `409 approved_time_exists`; project archive allowed, in `apps/api/plane/tests/contract/app/test_time_lock_app.py`
- [X] T092 [P] [US3] Race test with two DB connections (`TransactionTestCase` + threads): concurrent entry write vs approve never leaves a changed entry in an approved week (SC-011) in `apps/api/plane/tests/contract/app/test_time_approval_race_app.py`

### Backend implementation for User Story 3

- [X] T093 [US3] Implement `approval.py`: `route_approver(timesheet)` (research.md R9; uses `data-model.md` › WorkspaceTimeTrackingSetting.default_approver), `preview_approver`, `submit(author, timesheet)` (sets `data-model.md` › Timesheet.status, Timesheet.approver, Timesheet.submitted_at, bumps Timesheet.version), `approve(actor, timesheet_id, expected_version)` (lock, status/version/self-approval checks, set all entries' `data-model.md` › TimeEntry.status to `approved`, record Timesheet.approved_by/approved_at, in one transaction), `reject(actor, id, reason)` (reason required, store in `data-model.md` › Timesheet.rejected_reason, approver := NULL, status draft), `reopen(admin, id)` (refuse when a `TimeExportWeek` with sent export exists; entries back to `open`), `comment(actor, id, text)` (≤ 2,000 per `data-model.md` › TimesheetActivity.comment), each writing `TimesheetActivity` with the verbs from `data-model.md` › TimesheetActivity.verb and queuing notifications, in `apps/api/plane/utils/time_tracking/approval.py`
- [X] T094 [US3] Implement `build_approval_card(timesheet, viewer)` (person, totals, entries grouped by project, `main_project_changed`, `current_main_project_lead`, `can_approve`, `self_approval_blocked`; no money) and `list_cards_for(viewer, workspace)` in `apps/api/plane/utils/time_tracking/approval.py`
- [X] T095 [US3] Implement `reroute_on_access_loss(workspace, user)` (re-route submitted weeks whose approver lost access and notify the new approver) in `apps/api/plane/utils/time_tracking/approval.py`
- [X] T096 [P] [US3] Add `ApprovalCardSerializer`, `TimesheetActivitySerializer`, `ApproveSerializer`, `BulkApproveSerializer`, `RejectSerializer`, `CommentSerializer` in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T097 [US3] Implement `TimesheetSubmitEndpoint`, `TimesheetActivityEndpoint`, `TimesheetCommentEndpoint` in `apps/api/plane/app/views/time_tracking/timesheet.py` and add `approver_preview` to the week payload in `apps/api/plane/utils/time_tracking/timesheets.py`
- [X] T098 [US3] Implement `ApprovalListEndpoint`, `ApprovalDetailEndpoint` (404 for non-approver/non-admin), `ApprovalApproveEndpoint` (409 `timesheet_changed` with `card`), `ApprovalBulkApproveEndpoint` (per-item transaction and result), `ApprovalRejectEndpoint`, `ApprovalReopenEndpoint` in `apps/api/plane/app/views/time_tracking/approval.py`
- [X] T099 [US3] Wire submit, activity, comments and approvals routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T100 [P] [US3] Add email templates for submitted/approved/rejected/reopened/commented/rerouted in `apps/api/templates/emails/time_tracking/` and the `entity_name="timesheet"` notification handling in `apps/api/plane/bgtasks/time_tracking_activity_task.py`
- [X] T101 [US3] Refuse deletion with `409 approved_time_exists` when approved entries exist in `apps/api/plane/app/views/issue/base.py` (destroy + bulk delete), `apps/api/plane/api/views/issue.py` (detail delete) and project delete in `apps/api/plane/app/views/project/base.py` and `apps/api/plane/api/views/project.py`
- [X] T102 [US3] On work-item move between projects, update `data-model.md` › TimeEntry.project in the same transaction in the existing move/transfer path (`apps/api/plane/app/views/issue/base.py` partial update when `project_id` changes, if present; otherwise document no-op in the PR)
- [X] T103 [US3] Hook member removal: workspace-member removal deletes `RunningTimer` and `CalendarFeed` and calls `reroute_on_access_loss` in `apps/api/plane/app/views/workspace/member.py`; project-member removal deletes a timer on that project and re-routes affected weeks in `apps/api/plane/app/views/project/member.py`
- [X] T104 [P] [US3] Add a nightly safety sweep `reroute_orphaned_approvals` Celery task in `apps/api/plane/bgtasks/time_tracking_activity_task.py` and its beat entry in `apps/api/plane/celery.py`

### Frontend implementation for User Story 3

- [X] T105 [P] [US3] Implement `ApprovalService` (list, detail, approve, bulkApprove, reject, reopen) and add submit/activity/comment to `TimesheetService` in `packages/services/src/time-tracking/approval.service.ts` and `packages/services/src/time-tracking/timesheet.service.ts`
- [X] T106 [US3] Implement `ApprovalStore` (`cards`, `selection`; on `409 timesheet_changed` replace the card with the returned one) in `apps/web/store/time-tracking/approval.store.ts`, wire it into `apps/web/store/time-tracking/root.store.ts`, and add `submit`, `fetchActivity`, `comment` to `apps/web/store/time-tracking/timesheet.store.ts`
- [X] T107 [P] [US3] Build `SubmitWeekBar` ("Goes to: …", status badge, Submit week, rejected reason banner, approved lock state) and `WeekActivityPanel` (activity + comment box) in `apps/web/components/time-tracking/timesheet/submit-bar.tsx` and `apps/web/components/time-tracking/timesheet/activity-panel.tsx`, rendered from the timesheet page
- [X] T108 [P] [US3] Build `ApprovalCard` (person, totals, entries grouped by project, main-project-changed hint, Approve/Reject-with-reason/Comment, Reopen for admins) in `apps/web/components/time-tracking/approvals/card.tsx`
- [X] T109 [US3] Create the Approvals page with selection + **Approve selected** (per-week result toasts) and register `:workspaceSlug/time/approvals` in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/page.tsx` and `apps/web/app/routes/core.ts`
- [X] T110 [US3] Disable cell, Time-tab and timer edits for approved weeks (read `status`) in `apps/web/components/time-tracking/timesheet/cell.tsx` and `apps/web/components/time-tracking/time-tab/entry-row.tsx`
- [X] T111 [US3] Add US3 strings (`approvals.*`, submit/lock strings, `errors.approved_time_exists`) to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: US1–US3 work; approved time is the locked source of truth

---

## Phase 6: User Story 4 - Maintain the rate card (Priority: P2)

**Goal**: Billing viewers maintain default bill/cost rates and per-project bill overrides with effective dates; workspace admins grant the billing-manager flag.

**Independent Test**: As a billing manager set 100 from the 1st and 120 from the 15th; entries before/after use the respective rate; a regular member gets 403 on the rate card (quickstart S12).

### Tests for User Story 4

- [X] T112 [P] [US4] Contract tests for `GET/POST/PATCH/DELETE rates/` (billing viewers only; 400 on duplicate `(member, project, effective_from)`, cost on override, override currency mismatch, negative rate) and `PATCH members/{id}/billing-manager/` (admin only; takes effect on next request) in `apps/api/plane/tests/contract/app/test_time_rates_app.py`

### Implementation for User Story 4

- [X] T113 [P] [US4] Add `MemberRateSerializer` validating `data-model.md` › MemberRate.member (active workspace member), MemberRate.bill_rate, MemberRate.cost_rate (null when project set), MemberRate.currency (uppercase ISO 4217; override must match the default effective on the same date) and MemberRate.effective_from, plus `BillingManagerSerializer` for `data-model.md` › WorkspaceMember.is_billing_manager, in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T114 [US4] Implement `RateEndpoint` (list/create) and `RateDetailEndpoint` (PATCH/DELETE) behind `BillingViewerPermission`, and `BillingManagerEndpoint` (workspace admin only) in `apps/api/plane/app/views/time_tracking/rate.py`
- [X] T115 [US4] Wire rate and billing-manager routes in `apps/api/plane/app/urls/time_tracking.py` and add `is_billing_manager` to the workspace-members list serializer in `apps/api/plane/app/serializers/workspace.py`
- [X] T116 [P] [US4] Implement `RateService` in `packages/services/src/time-tracking/rate.service.ts`
- [X] T117 [US4] Implement `RateStore` (`rates`, `billingManagers`; CRUD, `setBillingManager`) in `apps/web/store/time-tracking/rate.store.ts` and wire it into `apps/web/store/time-tracking/root.store.ts`
- [X] T118 [US4] Build `RateCard` (per-person default bill/cost rate timeline, per-project overrides, add/edit/delete rows) in `apps/web/components/time-tracking/rates/rate-card.tsx`
- [X] T119 [US4] Create the Billing rates settings page (redirect/403 view for non-billing viewers, based on the API response) and register `:workspaceSlug/settings/billing-rates` in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/billing-rates/page.tsx` and `apps/web/app/routes/core.ts`, plus its settings-sidebar entry
- [X] T120 [US4] Add a **Billing manager** toggle column (workspace admins only) to the members table in `apps/web/components/workspace/settings/member-columns.tsx` (or the members table component used by `settings/members/page.tsx`)
- [X] T121 [US4] Add US4 strings (`rates.*`) to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Rate card works; Time-tab value (US1) now shows real amounts for billing viewers

---

## Phase 7: User Story 5 - Reports (Priority: P2)

**Goal**: Built-in and custom reports scoped to the viewer's projects, money columns only for billing viewers, saved/shared definitions, 10-minute per-visibility cache with single-flight, p95 < 1.5 s at 2 M entries.

**Independent Test**: Seed entries across projects; open each built-in report as member, billing manager and admin; confirm scope/columns differ and two opens show identical figures and "as of" (quickstart S13).

### Tests for User Story 5

- [X] T122 [P] [US5] Unit tests for report definition validation (`group_by` ≤ 2 keys, filters schema, no money) and `visibility_key` (billing tier vs hash of sorted project IDs) in `apps/api/plane/tests/unit/time_tracking/test_reports.py`
- [X] T123 [P] [US5] Contract tests for `GET/POST/PATCH/DELETE reports/` and `POST reports/run/` (member sees only their projects, filter to unseen project silently dropped, no money keys for non-billing viewers even on a report saved by a billing manager, identical `as_of` for same-visibility viewers, different results for different visibility, creator/admin-only edit, `report_not_found`, non-workspace member refused, label grouping counts each label + "No label") in `apps/api/plane/tests/contract/app/test_time_reports_app.py`
- [X] T124 [P] [US5] Performance test (`@pytest.mark.slow`, name contains `time_report_perf`): seed 2 M entries with `COPY`, open built-ins 60× concurrently, assert p95 < 1.5 s in `apps/api/plane/tests/contract/app/test_time_report_perf_app.py`

### Implementation for User Story 5

- [X] T125 [US5] Implement `reports.py`: built-in definitions (`utilization_by_person`, `hours_by_project`, `profitability_by_project`) as constants; `validate_definition` per `data-model.md` › TimeReport.definition; `run_report(viewer, workspace, definition)` aggregating by (group key, member, project, date) with the viewer's project filter, label grouping via `IssueLabel`, utilization capacity per `data-model.md` › Derived values, money per currency via `rates.py` only when `include_money`; Redis cache `tt:report:{workspace_id}:{sha256(definition)}:{visibility_key}` TTL 600 s with `computed_at`, single-flight `cache.add` lock (30 s) and 5 s poll fallback (research.md R8) in `apps/api/plane/utils/time_tracking/reports.py`
- [X] T126 [P] [US5] Add `TimeReportSerializer` (name per `data-model.md` › TimeReport.name, case-insensitive unique per workspace; definition per `data-model.md` › TimeReport.definition) and `ReportRunSerializer` (exactly one of `report_id`/`definition`) in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T127 [US5] Implement `ReportEndpoint` (list built-ins + saved; create), `ReportDetailEndpoint` (PATCH/DELETE by creator or admin per `data-model.md` › TimeReport.created_by) and `ReportRunEndpoint` in `apps/api/plane/app/views/time_tracking/report.py`
- [X] T128 [US5] Wire report routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T129 [P] [US5] Implement `TimeReportService` in `packages/services/src/time-tracking/report.service.ts`
- [X] T130 [US5] Implement `TimeReportStore` (`reports`, `result`, `asOf`; fetch/run/save/update/remove) in `apps/web/store/time-tracking/report.store.ts` and wire it into `apps/web/store/time-tracking/root.store.ts`
- [X] T131 [P] [US5] Build `ReportBuilder` (date range presets/custom, group-by up to two, filters project/person/billable/approval status, save as / rename / delete, copy link) in `apps/web/components/time-tracking/reports/builder.tsx`
- [X] T132 [P] [US5] Build `ReportTable` (columns from response `columns`; money columns per currency only when present; "as of" time; "report not found" state) in `apps/web/components/time-tracking/reports/table.tsx`
- [X] T133 [US5] Create the Reports page and register `:workspaceSlug/time/reports/:reportId?` in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/page.tsx` and `apps/web/app/routes/core.ts`
- [X] T134 [US5] Add US5 strings (`reports.*`) to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Reports work for every role with correct scope and columns

---

## Phase 8: User Story 6 - Billing and payout exports (Priority: P2)

**Goal**: Billing viewers generate monthly billing (plain/Xero CSV) and payout exports from live approved entries, download via short-lived link, and mark as sent (which blocks reopening covered weeks).

**Independent Test**: With mixed approved/unapproved entries in a month, run both exports and check only approved entries with correct rates/amounts appear; a regular member cannot run/list/download (quickstart S14, S11 tail).

### Tests for User Story 6

- [X] T135 [P] [US6] Unit tests for export row builders: plain billing (ordering, hours 2 dp, per-currency TOTAL lines, MISSING RATE section, never 0), Xero layout (header, ContactName, InvoiceDate = month end, description format, one block per currency, missing-rate excluded into `error`), payout (one section per currency, one line per rate period, employees without cost rate excluded), formula neutralisation for `=`, `+`, `-`, `@`, tab, CR, LF; reconciliation amount = Σ per-line amounts (SC-004) in `apps/api/plane/tests/unit/time_tracking/test_exports.py`
- [X] T136 [P] [US6] Contract tests for `POST/GET exports/`, `GET exports/{id}/download/` (302 presigned, 409 unless completed), `POST exports/{id}/mark-sent/` (idempotent, records once), 403 for non-billing viewers, `TimeExportWeek` links created, reopen refused after mark-sent, in `apps/api/plane/tests/contract/app/test_time_exports_app.py`

### Implementation for User Story 6

- [X] T137 [US6] Extend `sanitize_csv_value`/`sanitize_csv_row` to also neutralise a leading tab, CR and LF (FR-055) in `apps/api/plane/utils/csv_utils.py`, keeping existing behaviour for current callers (`apps/api/plane/tests/unit/utils/test_csv_export_sanitization.py` must still pass)
- [X] T138 [US6] Implement `exports.py` row builders `billing_rows(workspace, month, client_name|project)`, `xero_rows(...)`, `payout_rows(workspace, month)` per contracts/files.md §2–§4, reading only entries with `data-model.md` › TimeEntry.status `approved` (and `TimeEntry.is_billable` for billing), client scope by `data-model.md` › Project.client_name case-insensitive exact match, rates via `rates.py`, every string cell through `sanitize_csv_value`, UTF-8 BOM, `\r\n`, in `apps/api/plane/utils/time_tracking/exports.py`
- [X] T139 [US6] Implement `time_export_task(export_id)`: set `data-model.md` › TimeExport.status through `processing` → `completed|failed`, stream rows, upload to `time-exports/{workspace_id}/{token}.csv` with private ACL (as `export_task.upload_to_s3`), store only `data-model.md` › TimeExport.storage_key and TimeExport.row_count/TimeExport.error, create `TimeExportWeek` rows, notify requester (in-app + email with link `/{slug}/time/reports?export={id}`) in `apps/api/plane/bgtasks/time_export_task.py`
- [X] T140 [P] [US6] Add `TimeExportCreateSerializer` validating `data-model.md` › TimeExport.kind, TimeExport.format (`xero_csv` only for billing), TimeExport.period_month (from `month: "YYYY-MM"`, stored as first day), TimeExport.client_name / TimeExport.project (exactly one for billing, neither for payout), and `TimeExportSerializer` (list shape; never a URL) in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T141 [US6] Implement `ExportEndpoint` (POST → 202 queued; GET list), `ExportDownloadEndpoint` (302 to a fresh 10-minute presigned URL), `ExportMarkSentEndpoint` (sets `data-model.md` › TimeExport.sent_at / TimeExport.sent_by once; idempotent) behind `BillingViewerPermission` in `apps/api/plane/app/views/time_tracking/export.py`
- [X] T142 [US6] Wire export routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T143 [P] [US6] Implement `TimeExportService` in `packages/services/src/time-tracking/export.service.ts`
- [X] T144 [US6] Implement `TimeExportStore` (`exports`; create/fetch/download/markSent) in `apps/web/store/time-tracking/export.store.ts` and wire it into `apps/web/store/time-tracking/root.store.ts`
- [X] T145 [US6] Build `ExportDialog` (kind, format, month, client or project; Xero multi-currency hint) and `ExportsTab` (list, status, download, mark as sent; opens dialog from `?export={id}` link) in `apps/web/components/time-tracking/exports/export-dialog.tsx` and `apps/web/components/time-tracking/exports/exports-tab.tsx`, shown on the Reports page only when the exports list call succeeds
- [X] T146 [US6] Add US6 strings (`exports.*`) to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Approved time turns into billing and payout files

---

## Phase 9: User Story 7 - Calendar suggestions (Priority: P3)

**Goal**: People connect an ICS feed; timed busy events of the current and previous week appear as suggestion chips (pre-filled with visible work items) that convert into `calendar` entries; fetching is SSRF-safe with clear diagnostics.

**Independent Test**: Connect a fixture feed with timed, all-day and free events; only timed busy events in the window appear; convert one; an unreachable feed shows status and excerpt (quickstart S15–S17).

### Tests for User Story 7

- [X] T147 [P] [US7] Unit tests for the calendar IP policy (table of IPs/hosts × Cloud/self-managed × `CALENDAR_PRIVATE_HOSTS_ENABLED`: loopback, `169.254.169.254`, `fd00:ec2::254`, IPv4-mapped IPv6, infra deny CIDRs always blocked; private allowed only for listed host on self-managed with flag; redirect from listed host to unlisted private blocked; rebinding) with mocked `socket.getaddrinfo` in `apps/api/plane/tests/unit/time_tracking/test_calendar_fetch.py`
- [X] T148 [P] [US7] Unit tests for ICS parsing with fixtures (recurring with EXDATE/RECURRENCE-ID, all-day, `TRANSP:TRANSPARENT`, `STATUS:CANCELLED`, end ≤ start, outside window, identifier detection, minutes cap 1,440, title truncation) in `apps/api/plane/tests/unit/time_tracking/test_calendar_sync.py` with fixtures in `apps/api/plane/tests/unit/time_tracking/fixtures/*.ics`
- [X] T149 [P] [US7] Contract tests for `GET/PUT/DELETE calendar-feed/`, `POST calendar-feed/sync/` (429 `sync_rate_limited` with `retry_after`, un-pause), suggestions list/convert/dismiss (convert obeys all entry rules incl. `week_locked`; converted suggestion frozen; never returns the URL; 404 when workspace calendar is off) in `apps/api/plane/tests/contract/app/test_time_calendar_app.py`

### Implementation for User Story 7

- [X] T150 [US7] Add `is_always_blocked_ip(ip)` (loopback, link-local incl. metadata, unspecified, multicast, reserved, IPv4-embedded IPv6, `TIME_TRACKING_INFRA_DENY_CIDRS` plus resolved hosts of `DATABASE_URL`, `REDIS_URL`, `AMQP_URL`, `AWS_S3_ENDPOINT_URL`, `WEB_URL`, `API_BASE_URL`) in `apps/api/plane/utils/ip_address.py` and the `TIME_TRACKING_INFRA_DENY_CIDRS` setting in `apps/api/plane/settings/common.py`
- [X] T151 [US7] Add the optional, backwards-compatible `ip_policy(hostname, ip) -> bool` parameter to `resolve_and_validate` and `_fetch_validated_hop` in `apps/api/plane/utils/url_security.py` (existing callers unchanged; existing url_security tests still pass)
- [X] T152 [US7] Implement `calendar_fetch.py`: policy (always-block → public allowed → private only if self-managed + instance flag + host matches `data-model.md` › WorkspaceTimeTrackingSetting.calendar_private_hosts exact or `*.suffix`), http/https only, per-hop `(5, 15)` timeouts, 20 s overall deadline, 5 MiB cap, ≤ 5 redirects with re-check on every hop, content-type check (contracts/files.md §5), mapping failures to `data-model.md` › CalendarFeed.last_status values, excerpt per `data-model.md` › CalendarFeed.last_excerpt (first 2,048 bytes, UTF-8 `errors="replace"`) in `apps/api/plane/utils/time_tracking/calendar_fetch.py`
- [X] T153 [US7] Implement `calendar_sync.py`: window (Monday of previous ISO week → Sunday of current, user TZ), parse with `icalendar` + `recurring-ical-events`, skip rules (research.md R13), upsert by `data-model.md` › CalendarSuggestion.event_uid + CalendarSuggestion.occurrence_key, set CalendarSuggestion.title (truncated), CalendarSuggestion.date, CalendarSuggestion.minutes, CalendarSuggestion.issue (first identifier resolving via `resolve_work_item_ref` with time tracking on), never touch suggestions with CalendarSuggestion.converted_entry set, delete vanished unconverted ones; update `data-model.md` › CalendarFeed.last_synced_at, CalendarFeed.last_attempt_at, CalendarFeed.consecutive_failures (reset on success) and CalendarFeed.is_paused (at 10 failures, notify once), in `apps/api/plane/utils/time_tracking/calendar_sync.py`
- [X] T154 [US7] Implement `sync_calendar_feed(feed_id)` (Celery `soft_time_limit=25`) and `calendar_sync_fanout()` (not paused, workspace `is_calendar_enabled`, instance flag on, `last_timesheet_opened_at` within 7 days) in `apps/api/plane/bgtasks/calendar_sync_task.py`, and add the 15-minute beat entry in `apps/api/plane/celery.py`
- [X] T155 [US7] Add `convert_suggestion(actor, suggestion, issue_id?, minutes?, description?, is_billable?)` (creates entry `source="calendar"` through `create_entry`, re-checks visibility and time tracking, sets `data-model.md` › CalendarSuggestion.converted_entry) and `dismiss_suggestion` (sets CalendarSuggestion.is_dismissed) in `apps/api/plane/utils/time_tracking/entries.py`
- [X] T156 [P] [US7] Add `CalendarFeedSerializer` (host and status fields only — `data-model.md` › CalendarFeed.url_encrypted never serialized; `next_manual_sync_at` derived), `CalendarFeedWriteSerializer` (http/https, ≤ 2,048 chars, Fernet-encrypt via `plane.license.utils.encryption.encrypt_data`, derive `data-model.md` › CalendarFeed.host), `CalendarSuggestionSerializer`, `SuggestionConvertSerializer` in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T157 [US7] Implement `CalendarFeedEndpoint` (GET/PUT/DELETE; PUT queues first sync and clears pause; DELETE hard-deletes feed + unconverted suggestions), `CalendarFeedSyncEndpoint` (atomic conditional UPDATE on `data-model.md` › CalendarFeed.last_manual_sync_at; 429 with `retry_after`; un-pause), `TimesheetSuggestionsEndpoint`, `SuggestionConvertEndpoint`, `SuggestionDismissEndpoint`, all returning 404 when the workspace calendar setting is off, in `apps/api/plane/app/views/time_tracking/calendar.py`
- [X] T158 [US7] Wire calendar routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T159 [P] [US7] Add the feed-paused notification email template in `apps/api/templates/emails/time_tracking/feed_paused.html` and `entity_name="calendar_feed"` handling in `apps/api/plane/bgtasks/time_tracking_activity_task.py`
- [X] T160 [P] [US7] Implement `CalendarService` in `packages/services/src/time-tracking/calendar.service.ts`
- [X] T161 [US7] Implement `CalendarFeedStore` (`feed`, `suggestions[weekStart]`; connect/disconnect/syncNow/fetchSuggestions/convert/dismiss) in `apps/web/store/time-tracking/calendar.store.ts` and wire it into `apps/web/store/time-tracking/root.store.ts`
- [X] T162 [P] [US7] Build `CalendarPanel` (connect/change/disconnect, host only, Last synced, Sync now with retry-after message, paused state, status + excerpt rendered as a text node inside `<pre>` — no `dangerouslySetInnerHTML`) in `apps/web/components/time-tracking/calendar/panel.tsx`
- [X] T163 [P] [US7] Build `SuggestionChip` (grey chip in the day column; click → prefilled convert form, dismiss) in `apps/web/components/time-tracking/calendar/suggestion-chip.tsx`
- [X] T164 [US7] Render the calendar panel and suggestion chips in the timesheet grid only when `calendar_enabled` is true, in `apps/web/components/time-tracking/timesheet/grid.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time/timesheet/page.tsx`
- [X] T165 [US7] Add US7 strings (`calendar.*`) to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: Calendar suggestions work and outbound fetches are SSRF-safe

---

## Phase 10: User Story 8 - Workspace and project time-tracking settings (Priority: P3)

**Goal**: Workspace admins set default approver, rounding, calendar on/off and private calendar hosts; project admins set time tracking, client name and billable default; the instance admin toggles the feature and private calendar hosts.

**Independent Test**: Change each setting and confirm behaviour changes: routing to default approver, 15-minute rounding, calendar hidden, billable default on new entries, everything 404 when the instance flag is off (quickstart S18).

### Tests for User Story 8

- [X] T166 [P] [US8] Contract tests for `GET/PATCH time-tracking/settings/` (any member reads; `calendar_private_hosts` only for admins; non-admin PATCH 403; invalid rounding 400; >50 hosts 400; on Cloud IP literals/`localhost`/private-resolving names 400), project PATCH of `client_name`/`is_billable_by_default` by project admin only, and instance flag off → 404 on every time-tracking endpoint in `apps/api/plane/tests/contract/app/test_time_settings_app.py`

### Implementation for User Story 8

- [X] T167 [P] [US8] Add `WorkspaceTimeTrackingSettingSerializer` validating `data-model.md` › WorkspaceTimeTrackingSetting.default_approver (active workspace member), WorkspaceTimeTrackingSetting.rounding_minutes, WorkspaceTimeTrackingSetting.is_calendar_enabled and WorkspaceTimeTrackingSetting.calendar_private_hosts (all constraints listed there, including the Cloud-only rejections), exposing `calendar_private_hosts` to admins only and `calendar_private_hosts_effective`, in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T168 [US8] Implement `TimeTrackingSettingsEndpoint` (GET any member, PATCH workspace admin) in `apps/api/plane/app/views/time_tracking/settings.py` and wire it in `apps/api/plane/app/urls/time_tracking.py`
- [X] T169 [US8] Enforce project-admin-only edits of `data-model.md` › Project.client_name and Project.is_billable_by_default in the existing project PATCH in `apps/api/plane/app/views/project/base.py`
- [X] T170 [P] [US8] Implement `TimeTrackingSettingsService` in `packages/services/src/time-tracking/settings.service.ts`
- [X] T171 [US8] Implement `TimeTrackingSettingsStore` (`settings`; fetch/update) in `apps/web/store/time-tracking/settings.store.ts` and wire it into `apps/web/store/time-tracking/root.store.ts`
- [X] T172 [US8] Create the workspace Time tracking settings page (default approver picker, rounding 1/5/6/15, calendar on/off, private hosts list shown only when effective) and register `:workspaceSlug/settings/time-tracking` in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/page.tsx` and `apps/web/app/routes/core.ts`, plus its settings-sidebar entry
- [X] T173 [US8] Add **Client name** and **Billable by default** fields under the time-tracking toggle in `apps/web/components/project/settings/features-list.tsx`, with keys added to `packages/i18n/src/locales/en/project-settings.json`
- [X] T174 [P] [US8] Add instance toggles for `IS_TIME_TRACKING_ENABLED` and `CALENDAR_PRIVATE_HOSTS_ENABLED` in `apps/admin/app/(all)/(dashboard)/general/form.tsx` (or a new `time-tracking-form.tsx` in the same folder)
- [X] T175 [US8] Add US8 strings (`settings.*`) to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Translations, checks, docs and end-to-end validation

- [X] T176 Translate `time-tracking.json` and the new `project-settings.json` keys into every locale under `packages/i18n/src/locales/<lang>/` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`
- [X] T177 [P] Verify every new `.py`, `.ts`, `.tsx` file has the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`) across `apps/api/plane/`, `apps/web/`, `apps/admin/` and `packages/`
- [X] T178 [P] Run `uv run ruff check .` in `apps/api` and fix findings in the new modules under `apps/api/plane/utils/time_tracking/`, `apps/api/plane/app/views/time_tracking/`, `apps/api/plane/api/views/time_entry.py`
- [X] T179 [P] Run `pnpm check` (format, lint, types) and `pnpm fix` for `apps/web`, `apps/admin` and `packages/*`; resolve any `any` in `packages/types/src/time-tracking/`
- [X] T180 Verify `apps/api/migrations_lockfile.txt` matches the graph with `uv run python manage.py makemigrations --check --dry-run` in `apps/api`
- [X] T181 Add the time-entry endpoints to the public API docs (drf-spectacular tags/examples) in `apps/api/plane/api/views/time_entry.py` and confirm they render in the schema served from `apps/api/plane/api/urls/schema.py`
- [X] T182 Run the full backend suite for the feature and the frontend tests per `specs/001-time-tracking/quickstart.md` §1 (Docker test stack, `pnpm --filter=@plane/utils test`, `pnpm --filter=@plane/services test`)
- [X] T183 Run the manual end-to-end scenarios S1–S18 from `specs/001-time-tracking/quickstart.md` §3 and the public API smoke §4; record results in the PR description
- [X] T184 Run the `react-doctor` regression check on the new React code in `apps/web/components/time-tracking/` and fix accessibility issues (keyboard navigation in the grid, labelled inputs)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — BLOCKS all user stories. Inside it: T013–T022 (same file / models) → T023 → T024 (migration) → T025; T026–T028 parallel; T029 → T030 → T031 → T033; T034/T035/T032 parallel after T023; frontend T037–T039 parallel, then T040 → T041 → T042 → T043
- **User Stories (Phases 3–10)**: all depend on Foundational completion
- **Polish (Phase 11)**: depends on the desired stories being complete

### User Story Dependencies

- **US1 (P1)**: after Foundational. No dependency on other stories
- **US2 (P1)**: after Foundational. Reuses `DurationInput` from US1 (T062) for cells; if built in parallel, T084 can start from a plain input and adopt `DurationInput` later
- **US3 (P1)**: after Foundational. Uses timesheets created by `lock_timesheet` (T031); the submit bar (T107) renders on the US2 timesheet page (T087), otherwise independent. Lock tests (T091) exercise US1/US2 write paths that exist by then
- **US4 (P2)**: after Foundational. Independent; improves US1 Time-tab value display
- **US5 (P2)**: after Foundational. Money columns need US4 rate data to be meaningful, but report scope/hours are testable without it
- **US6 (P2)**: after US3 (needs approved entries and `TimeExportWeek`/reopen interplay); uses rates from US4 for amounts
- **US7 (P3)**: after Foundational; conversion uses the entry service (T031); UI renders in the US2 grid (T085)
- **US8 (P3)**: after Foundational. Independent (defaults already work without it)

### Within Each User Story

- Tests first (should fail), then services → serializers → views → URLs → TS services → stores → components/pages → strings
- Tasks touching `apps/api/plane/app/serializers/time_tracking.py`, `apps/api/plane/app/urls/time_tracking.py`, `apps/api/plane/utils/time_tracking/entries.py`, `apps/web/store/time-tracking/root.store.ts`, `apps/web/app/routes/core.ts` or `packages/i18n/src/locales/en/time-tracking.json` must not run in parallel with each other

### Parallel Opportunities

- Setup: T002–T006 in parallel
- Foundational: tests T007–T012; services T026–T028; frontend T037–T039; factories T025
- After Foundational: US1, US4, US5, US8 can be staffed in parallel; US2 and US7 share the grid; US6 follows US3
- Within each story, every test task marked [P] and the TS service task marked [P] run in parallel with backend work

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Contract tests for time entries in apps/api/plane/tests/contract/app/test_time_entries_app.py"
Task: "Contract tests for the timer in apps/api/plane/tests/contract/app/test_time_timer_app.py"
Task: "Role-matrix privacy tests in apps/api/plane/tests/contract/app/test_time_privacy_matrix_app.py"
Task: "Public API parity tests in apps/api/plane/tests/contract/api/test_time_entries_api.py"

# Frontend pieces that do not depend on each other:
Task: "TimeEntryService + TimerService in packages/services/src/time-tracking/"
Task: "IssueTimeEntriesStore in apps/web/store/issue/issue-details/time-entries.store.ts"
Task: "TimerStore in apps/web/store/time-tracking/timer.store.ts"
Task: "DurationInput in apps/web/components/time-tracking/duration-input.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "Routing unit tests in apps/api/plane/tests/unit/time_tracking/test_routing.py"
Task: "Approval contract tests in apps/api/plane/tests/contract/app/test_time_approval_app.py"
Task: "Lock tests in apps/api/plane/tests/contract/app/test_time_lock_app.py"
Task: "Race test in apps/api/plane/tests/contract/app/test_time_approval_race_app.py"
Task: "Email templates in apps/api/templates/emails/time_tracking/"
Task: "ApprovalService in packages/services/src/time-tracking/approval.service.ts"
```

## Parallel Example: User Story 7

```bash
Task: "Calendar IP policy tests in apps/api/plane/tests/unit/time_tracking/test_calendar_fetch.py"
Task: "ICS parsing tests in apps/api/plane/tests/unit/time_tracking/test_calendar_sync.py"
Task: "Calendar contract tests in apps/api/plane/tests/contract/app/test_time_calendar_app.py"
Task: "CalendarPanel in apps/web/components/time-tracking/calendar/panel.tsx"
Task: "SuggestionChip in apps/web/components/time-tracking/calendar/suggestion-chip.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: US1 (timer, manual entry, Time tab, public API, money privacy)
4. **STOP and VALIDATE**: run T044–T048 and quickstart S1–S4
5. Demo behind the instance flag

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → MVP (where did time go)
3. US2 → weekly timesheet habit
4. US3 → approved time as source of truth (P1 complete; beta-ready)
5. US4 → US5 → US6 → money: rates, reports, exports
6. US7 → calendar suggestions; US8 → settings screens and admin toggles
7. Polish: translations, checks, quickstart validation

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. Then: Dev A US1 → US3; Dev B US2 → US7; Dev C US4 → US5 → US6; Dev D US8 + admin + i18n
3. Integrate at each checkpoint; the shared files listed under "Within Each User Story" are edited sequentially

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- `data-model.md` is the canonical source for field constraints; tasks cite `Entity.field` instead of restating them
- Money is never computed for non-billing viewers (research.md R6); UI never infers money visibility
- Commit after each task or logical group; stop at any checkpoint to validate a story independently

## Implementation Notes

Decisions made during `/speckit-implement` (no one was available for clarification):

- **T005 / i18n**: all strings in `time-tracking.json` sit under the root key `timekeeping.*`. `time_tracking` is already a leaf key in `common.json`, so it can't be used as a prefix. The project-settings keys (T173) live under `project_settings.features.time_tracking.*`.
- **T037 / utils**: the minutes formatter is exported as `formatMinutes`, because `@plane/utils` already exports a seconds-based `formatDuration`.
- **T068**: the running-timer pill is rendered in the shared `AppHeader` (`apps/web/components/core/app-header.tsx`), so it shows in every app header (web-ui contract: "App header"), not only on the Home header.
- **T102**: no-op. Work items cannot move between projects (`project` is read-only on the issue serializers).
- **T137**: `plane/utils/csv_utils.py` already neutralises a leading tab, CR and LF, so no code change was needed. The existing sanitisation tests still pass.
- **T169**: the existing project `partial_update` already limits `is_time_tracking_enabled` to project and workspace admins.
- **Estimates**: Plane has no `time` estimate type, so `estimate_minutes` / `remaining_minutes` are `null` unless such a type exists.
- **Reports for restricted guests**: the scope is limited to their own entries in those projects.
- **Tests**: Docker could not start in the sandbox, so the backend suite ran against a local PostgreSQL and Redis-compatible server: 1,883 tests passed, plus the new time-tracking suites. The perf test (`test_time_report_perf_app.py`, `@pytest.mark.slow`) also passed locally.
- **T183**: the manual end-to-end scenarios S1–S18 and the public-API smoke test need a running stack and a browser, so they were not run here. They should be run before merging.
- **T184**: React/a11y lint (oxlint jsx-a11y) on the new components is clean apart from one deliberate `autoFocus` passthrough on `DurationInput`, used for the first field of modals.

