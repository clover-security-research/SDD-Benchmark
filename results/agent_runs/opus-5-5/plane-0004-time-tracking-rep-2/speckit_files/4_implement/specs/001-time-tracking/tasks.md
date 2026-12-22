---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (app-api.md, public-api.md, export-formats.md, ui.md), quickstart.md

**Tests**: Included. AGENTS.md (the effective constitution, research §R24) requires unit tests for every feature, and plan.md / research §R23 name the test files. Backend tests are pytest (`unit`, `contract`, `slow` markers) run with `docker-compose-test.yml`; `packages/utils` gets Vitest; `apps/web` has no test runner, so UI is verified with quickstart.md scenarios plus `pnpm check`. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US8)
- Every task names exact file paths

## Path Conventions

Monorepo web application (plan.md "Project Structure"):

- Backend: `apps/api/plane/...` (Django/DRF, Celery), templates in `apps/api/templates/`
- Web: `apps/web/...` (React Router, MobX); instance admin: `apps/admin/...`
- Shared: `packages/types`, `packages/constants`, `packages/utils`, `packages/i18n`
- Shorthand: `TT/` = `/api/workspaces/{slug}/time-tracking/` (contracts/app-api.md)
- Every new `.py`, `.ts`, `.tsx` file MUST start with the `COPYRIGHT.txt` header (AGENTS.md, `COPYRIGHT_CHECK.md`)

## Decisions made while generating tasks (no stakeholder available)

- **All models in Foundational**: Every new model lives in one file (`plane/db/models/time_tracking.py`) and ships in one migration (`db/0126_time_tracking`, plan.md), so all models are created in Phase 2 even if only a later story uses them. Story phases add behaviour, not schema.
- **Rate resolution in Foundational**: Entry writes in US1 must set `bill_rate_ref`/`cost_rate_ref` (data-model.md §2.4 rule 6), so the read-only resolver in `rates.py` is foundational; rate CRUD and audit stay in US4.
- **Hours-only first**: US1–US3 ship hours-only serializers. US4 adds the separate `*Money` serializers and switches views to pick them via `can_view_money` (research §R8).
- **Work-item delete guard in US3**: Approved time only exists once approval exists, so the guard (FR-031) is in US3, not US1 as the plan's order suggests.
- **Email + in-app in one module**: plan.md lists `bgtasks/time_tracking_notification_task.py` for "in-app + email"; research §R17 names a separate email task. Tasks use the single plan.md module containing both `create_time_tracking_notification` and `send_time_tracking_email`.
- **Web settings store**: `GET TT/settings/` (rounding increment, `can_view_money`, `is_workspace_admin`) is needed by almost every surface, so a small `settings.store.ts` is added under `apps/web/store/time-tracking/` alongside the eight stores the plan lists. Its read endpoint is foundational; the admin PATCH is US8.
- **Known limitations accepted for v1** (plan.md "Known limitations"): project/workspace deletion is not blocked by approved time; public API v1 is hours-only for everyone; the timer converges by polling (60 s + focus), no realtime push. No tasks are generated to change these; T152 records them in the PR description.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, package skeletons and tooling

- [X] T001 Add backend dependencies with `cd apps/api && uv add icalendar==<latest> recurring-ical-events==<latest>` (research §R13) and commit `apps/api/pyproject.toml` and `apps/api/uv.lock`
- [X] T002 [P] Add Vitest to `packages/utils` following `packages/services`: `"test": "vitest run"` script and `vitest` devDependency as `catalog:` in `packages/utils/package.json`, plus `packages/utils/vitest.config.ts` (research §R22)
- [X] T003 [P] Create backend package skeletons with COPYRIGHT headers: `apps/api/plane/utils/time_tracking/__init__.py` and `apps/api/plane/app/views/time_tracking/__init__.py`
- [X] T004 [P] Create the `time-tracking` i18n namespace: `packages/i18n/src/locales/en/time-tracking.json` with base keys (nav labels "Time", "Timesheet", "Approvals", "Reports", "Exports", common error toasts from contracts/ui.md "Error and empty states"), register it in `packages/i18n/src/constants/namespaces.ts`, and add the same keys to the other 21 locale folders under `packages/i18n/src/locales/` using the `translate` skill so `pnpm --filter=@plane/i18n sync:check` passes
- [X] T005 [P] Create `packages/types/src/time-tracking/index.ts` and export it from `packages/types/src/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, feature flag, access/week/rounding/rate-resolution helpers, error mapping, shared frontend types and the Time section shell

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [X] T006 [P] Add `client_name` and `is_billable_by_default` to `Project` in `apps/api/plane/db/models/project.py` per data-model.md `Project.client_name` and `Project.is_billable_by_default` (§1.1)
- [X] T007 [P] Add `is_billing_manager` to `WorkspaceMember` in `apps/api/plane/db/models/workspace.py` per data-model.md `WorkspaceMember.is_billing_manager` (§1.2)
- [X] T008 Create the core time models in `apps/api/plane/db/models/time_tracking.py`, with all constraints and indexes listed in data-model.md §2.1–§2.6:
  - `WorkspaceTimeSetting` per data-model.md `WorkspaceTimeSetting.workspace`, `WorkspaceTimeSetting.default_approver`, `WorkspaceTimeSetting.rounding_increment`, `WorkspaceTimeSetting.calendar_suggestions_enabled`
  - `Timesheet` per data-model.md `Timesheet.owner`, `Timesheet.week_start` (Monday `CheckConstraint`), `Timesheet.status`, `Timesheet.version`, `Timesheet.submitted_at`, `Timesheet.submitted_by`, `Timesheet.routed_to`, `Timesheet.approver`, `Timesheet.allow_self_approval`, `Timesheet.approved_by`, `Timesheet.approved_at`, `Timesheet.is_self_approved`, `Timesheet.reject_reason` (unique `timesheet_unique_owner_week`, two indexes)
  - `TimesheetRow` per data-model.md `TimesheetRow.timesheet`, `TimesheetRow.issue`, `TimesheetRow.sort_order`
  - `TimeEntry` (PBM) per data-model.md `TimeEntry.project`, `TimeEntry.issue`, `TimeEntry.owner`, `TimeEntry.timesheet` (PROTECT), `TimeEntry.date`, `TimeEntry.duration_minutes` (`CheckConstraint` 1–1440), `TimeEntry.description` (`CheckConstraint` char_length ≤ 2000), `TimeEntry.is_billable`, `TimeEntry.source`, `TimeEntry.approval_status`, `TimeEntry.approved_at`, `TimeEntry.bill_rate_ref`, `TimeEntry.cost_rate_ref`, `TimeEntry.calendar_suggestion` (partial unique `time_entry_single_timesheet_cell`, five indexes)
  - `RunningTimer` per data-model.md `RunningTimer.workspace`, `RunningTimer.user`, `RunningTimer.issue`, `RunningTimer.started_at`
  - `TimesheetActivity` per data-model.md `TimesheetActivity.actor`, `TimesheetActivity.verb`, `TimesheetActivity.comment`, `TimesheetActivity.data`
- [X] T009 Add the rate, report, export and calendar models to `apps/api/plane/db/models/time_tracking.py` with the constraints and indexes in data-model.md §2.7–§2.13:
  - `MemberRate` per data-model.md `MemberRate.member`, `MemberRate.project`, `MemberRate.effective_from`, `MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency` (unique with `nulls_distinct=False`, `project IS NULL OR cost_rate IS NULL` check)
  - `RateAuditLog` per data-model.md `RateAuditLog.rate`, `RateAuditLog.member`, `RateAuditLog.project`, `RateAuditLog.action`, `RateAuditLog.before`, `RateAuditLog.after`, `RateAuditLog.actor`
  - `SavedTimeReport` per data-model.md `SavedTimeReport.name`, `SavedTimeReport.definition`
  - `TimeExport` per data-model.md `TimeExport.kind`, `TimeExport.format`, `TimeExport.period_start`, `TimeExport.period_end`, `TimeExport.scope`, `TimeExport.options`, `TimeExport.status`, `TimeExport.file_key`, `TimeExport.currencies`, `TimeExport.row_count`, `TimeExport.missing_rate_count`, `TimeExport.requested_by`, `TimeExport.completed_at`, `TimeExport.sent_at`, `TimeExport.sent_by`, `TimeExport.error`
  - `TimeExportEntry` per data-model.md `TimeExportEntry.export`, `TimeExportEntry.time_entry`
  - `CalendarFeed` per data-model.md `CalendarFeed.user`, `CalendarFeed.url_encrypted`, `CalendarFeed.host`, `CalendarFeed.last_synced_at`, `CalendarFeed.last_attempt_at`, `CalendarFeed.last_status`, `CalendarFeed.last_http_status`, `CalendarFeed.last_response_excerpt`, `CalendarFeed.consecutive_failures`, `CalendarFeed.is_paused`, `CalendarFeed.last_manual_sync_at`, `CalendarFeed.last_timesheet_opened_at`
  - `CalendarSuggestion` per data-model.md `CalendarSuggestion.feed`, `CalendarSuggestion.workspace`, `CalendarSuggestion.user`, `CalendarSuggestion.event_uid`, `CalendarSuggestion.recurrence_instance`, `CalendarSuggestion.starts_at`, `CalendarSuggestion.ends_at`, `CalendarSuggestion.date`, `CalendarSuggestion.duration_minutes`, `CalendarSuggestion.title`, `CalendarSuggestion.suggested_issue`, `CalendarSuggestion.converted_entry`, `CalendarSuggestion.converted_at`
- [X] T010 Export all 13 new models from `apps/api/plane/db/models/__init__.py`
- [X] T011 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n time_tracking` producing `apps/api/plane/db/migrations/0126_time_tracking.py` and the rewritten `apps/api/migrations_lockfile.txt` (never hand-edit the lockfile); verify `makemigrations --check --dry-run` is clean
- [X] T012 [P] Seed instance keys in `apps/api/plane/utils/instance_config_variables/core.py` (new `time_tracking_config_variables` list, included in the exported variables) per data-model.md `InstanceConfiguration.IS_TIME_TRACKING_ENABLED`, `InstanceConfiguration.TIME_TRACKING_CALENDAR_ALLOWED_HOSTS`, `InstanceConfiguration.TIME_TRACKING_CALENDAR_ALLOWED_IPS` (§1.5), and expose `config.is_time_tracking_enabled` in the public instance endpoint in `apps/api/plane/license/api/views/instance.py` (contracts/app-api.md §10)

### Domain helpers (`apps/api/plane/utils/time_tracking/`)

- [X] T013 [P] Implement typed domain exceptions (`TimeTrackingDisabled`, `TimeTrackingValidationError(fields)`, `Forbidden`, `WorkItemNotAccessible`, `TimesheetLocked`, `TimesheetChanged(card)`, `WorkItemHasApprovedTime(approved_minutes)`, `ReopenBlockedBySentExport`, `SyncRateLimited(next_allowed_at)`, `RowHasEntries`) and one `to_response(exc)` mapping to the codes/HTTP statuses in contracts/app-api.md "Common errors" in `apps/api/plane/utils/time_tracking/errors.py`; the `work_item_not_found` body must be byte-identical for every cause (FR-013)
- [X] T014 [P] Implement `is_time_tracking_enabled()` (reads `IS_TIME_TRACKING_ENABLED` via `get_configuration_value`, 30 s in-process cache), `get_calendar_allowed_hosts()` / `get_calendar_allowed_ip_ranges()` (always empty when `settings.IS_SELF_MANAGED` is false), and `get_workspace_time_setting(workspace)` (lazy get-or-create with defaults) in `apps/api/plane/utils/time_tracking/feature.py` (research §R16)
- [X] T015 [P] Implement `week_start_for(date)`, `user_today(user, workspace)` and `user_local_date(user, workspace, dt)` using `User.user_timezone`, falling back to the workspace timezone when it is the default `"UTC"` (research §R3), in `apps/api/plane/utils/time_tracking/weeks.py`
- [X] T016 [P] Implement `round_up_minutes(minutes, increment)` = `ceil(minutes/inc)*inc` for increments allowed by data-model.md `WorkspaceTimeSetting.rounding_increment` in `apps/api/plane/utils/time_tracking/rounding.py` (research §R4)
- [X] T017 [P] Implement `can_open_issue(user, issue)` (active `ProjectMember` + existing `issue_hidden_from_guest` rule from `apps/api/plane/app/permissions/base.py`), `is_project_admin(user, project)` (role 20 or workspace admin who is an active project member), `is_workspace_admin(user, workspace)` and `can_view_money(user, workspace)` (admin or data-model.md `WorkspaceMember.is_billing_manager`, read fresh each call) in `apps/api/plane/utils/time_tracking/access.py` (research §R5, §R8)
- [X] T018 [P] Implement read-only rate resolution in `apps/api/plane/utils/time_tracking/rates.py`: `resolve_rate_refs(member_id, project_id, date)` returning `(bill_rate_ref, cost_rate_ref)` per the "Resolution (FR-038)" rule using data-model.md `MemberRate.project`, `MemberRate.effective_from`, `MemberRate.cost_rate`, and `reresolve_member_entries(workspace, member)` as one set-based `UPDATE … FROM` with a `LATERAL` latest-rate lookup that sets data-model.md `TimeEntry.bill_rate_ref` and `TimeEntry.cost_rate_ref` (research §R7)
- [X] T019 Implement the timesheet lock primitive `lock_timesheets(workspace, owner, week_starts)` in `apps/api/plane/utils/time_tracking/entries.py`: get-or-create each `Timesheet` (data-model.md `Timesheet.week_start`, `Timesheet.status` default `draft`), then `select_for_update()` them ordered by `id` to avoid deadlocks, and `bump_version(timesheet)` with `F("version") + 1` per data-model.md `Timesheet.version` (research §R2)

### API plumbing

- [X] T020 Implement `TimeTrackingFeatureEnabled` (404 `{"error":"time_tracking_unavailable"}` when the flag is off), `IsActiveWorkspaceMember` and `IsBillingManagerOrAdmin` permission classes in `apps/api/plane/app/permissions/time_tracking.py` and export them from `apps/api/plane/app/permissions/__init__.py`
- [X] T021 Create a `TimeTrackingBaseAPIView` that puts `TimeTrackingFeatureEnabled` first in `permission_classes` and converts `plane.utils.time_tracking.errors` exceptions with `to_response` (logging unexpected errors with `log_exception`) in `apps/api/plane/app/views/time_tracking/base.py`
- [X] T022 Implement `GET TT/settings/` (`{rounding_increment, calendar_suggestions_enabled, default_approver_id, can_view_money, is_workspace_admin}`) in `apps/api/plane/app/views/time_tracking/settings.py`, create `apps/api/plane/app/urls/time_tracking.py` with this route, and register the module in `apps/api/plane/app/urls/__init__.py`
- [X] T023 [P] Add `client_name` and `is_billable_by_default` to the app `ProjectSerializer` in `apps/api/plane/app/serializers/project.py`, writable only on the project-admin path, with `client_name` length per data-model.md `Project.client_name` (contracts/app-api.md §1, §11)
- [X] T024 [P] Create `apps/api/plane/app/serializers/time_tracking.py` with the hours-only `TimeEntrySerializer` matching contracts/app-api.md §2 `TimeEntry` (no money keys) and a nested `TimeOwnerLiteSerializer`; export from `apps/api/plane/app/serializers/__init__.py`
- [X] T025 [P] Add test factories (`WorkspaceTimeSettingFactory`, `TimesheetFactory`, `TimeEntryFactory`, `MemberRateFactory`, `CalendarFeedFactory`) to `apps/api/plane/tests/factories.py` and fixtures in `apps/api/plane/tests/conftest.py`: `time_tracking_enabled` (sets `IS_TIME_TRACKING_ENABLED=1`), and a `tt_workspace` fixture with Admin A, Billing B, Lead L, Member M, Guest G (`guest_view_all_features` off), Outsider O, project KF (time tracking on) and project INT (off) as in quickstart.md §2

### Foundational tests

- [X] T026 [P] Unit tests for rounding (each increment, 7→15 at 15, 1440 boundary) in `apps/api/plane/tests/unit/utils/test_time_rounding.py`
- [X] T027 [P] Unit tests for week math and timezone fallback (Sunday/Monday edges, user TZ vs workspace TZ, default `"UTC"` treated as unset) in `apps/api/plane/tests/unit/utils/test_time_weeks.py`
- [X] T028 [P] Unit tests for rate resolution (latest `effective_from <= date`, override vs default, cost from default only, no rate → NULL) in `apps/api/plane/tests/unit/utils/test_time_rates.py`
- [X] T029 [P] Contract test that every `TT/` route returns `404 time_tracking_unavailable` when `IS_TIME_TRACKING_ENABLED` is off and `403` for non-members, iterating the URL patterns in `apps/api/plane/app/urls/time_tracking.py`, in `apps/api/plane/tests/contract/app/test_time_feature_flag_app.py` (extend it as later stories add routes)

### Shared frontend

- [X] T030 [P] Define TypeScript types from contracts/app-api.md in `packages/types/src/time-tracking/` (`entry.ts`, `timer.ts`, `timesheet.ts`, `approval.ts`, `rate.ts`, `report.ts`, `export.ts`, `calendar.ts`, `settings.ts`, re-exported from `index.ts`); money fields as optional keys on separate `*Money` types; add `client_name` and `is_billable_by_default` to `IProject` in `packages/types/src/project/` and `is_time_tracking_enabled` to `IInstanceConfig` in `packages/types/src/instance/`
- [X] T031 [P] Add `packages/constants/src/time-tracking.ts` (rounding options `[1,5,6,15]`, entry sources, timesheet statuses, error codes, `MAX_ENTRY_MINUTES = 1440`, `MAX_DESCRIPTION_LENGTH = 2000`, built-in report keys) and export it from `packages/constants/src/index.ts`
- [X] T032 [P] Implement `parseDurationInput(text): number | null` (`1h 30m`, `1h30m`, `90m`, `90`, `1.5`, `1,5`, `1:30` → 90), `roundUpMinutes(min, inc)` and week helpers (`getWeekStart`, `getWeekDays`, `shiftWeek`) in `packages/utils/src/time-tracking.ts`, exported from `packages/utils/src/index.ts` (research §R22)
- [X] T033 [P] Vitest tests for the parser, rounding and week helpers in `packages/utils/src/time-tracking.test.ts`
- [X] T034 Create `apps/web/services/time-tracking/settings.service.ts` (extends `APIService`, `getSettings`), `apps/web/store/time-tracking/settings.store.ts` (holds `roundingIncrement`, `canViewMoney`, `isWorkspaceAdmin`), register and reset it in `apps/web/store/root.store.ts`, and add `apps/web/hooks/store/use-time-tracking-settings.ts`
- [X] T035 Add the Time section shell: routes `:workspaceSlug/time/*` in `apps/web/app/routes/core.ts`, `apps/web/app/(all)/[workspaceSlug]/(projects)/time/layout.tsx` and `header.tsx` (sub-tabs Timesheet / Approvals / Reports / Exports, each tab added by its story), the "Time" item in `WORKSPACE_SIDEBAR_DYNAMIC_NAVIGATION_ITEMS` in `packages/constants/src/workspace.ts` and its icon case in `apps/web/components/workspace/sidebar/helper.tsx`, hidden unless `config.is_time_tracking_enabled` (contracts/ui.md "Sidebar")

**Checkpoint**: Migration applied, flag works, helpers tested, Time section renders empty — stories can begin.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: Timer and manual entries on work items, the Time tab with totals, and the same rules on the public API.

**Independent Test**: Turn on time tracking for KF, log time via timer and Log time, check entries and totals in the Time tab; logging on INT returns `time_tracking_disabled` (quickstart.md US1 1.1–1.7).

### Tests for User Story 1 ⚠️

- [X] T036 [P] [US1] Contract tests for entry CRUD in `apps/api/plane/tests/contract/app/test_time_entries_app.py`: create/edit/delete for self; `400 time_tracking_disabled` on INT; closed/archived items accepted; guest for self OK and `owner_id=M` → `403`; project admin for a member (owner = M, `created_by` = A, activity actor = A); `400 validation_error` naming `duration_minutes` (0, 1441) and `description` (2,001 chars); rounding applied; Time tab list newest first with totals; move to an inaccessible work item → `404 work_item_not_found`
- [X] T037 [P] [US1] Contract tests for the timer in `apps/api/plane/tests/contract/app/test_time_timer_app.py`: start/stop creates a `timer` entry; start on B stops A and returns `stopped_timer_result`; `GET TT/timer/` survives reload; elapsed > 1440 caps at 1440; entry dated on start day in user TZ; `discard`; lost access → `409 timer_discarded` and timer deleted; retried stop never creates a second entry
- [X] T038 [P] [US1] Contract tests for public API entries in `apps/api/plane/tests/contract/api/test_time_entries.py` (list paginated newest first, create with `source="api"`, get, patch, delete, workspace-level list filtering by `date_from/date_to/project_id/owner_id`, flag off → `404`) and parity of error codes/bodies with the app in `apps/api/plane/tests/contract/api/test_time_entries_parity.py`

### Implementation for User Story 1

- [X] T039 [US1] Implement `create_entry`, `update_entry` and `delete_entry` in `apps/api/plane/utils/time_tracking/entries.py` applying data-model.md §2.4 "Validation rules" 1–6 in order inside `transaction.atomic()` + `lock_timesheets`: project gate on data-model.md `Project.is_time_tracking_enabled`; actor checks (self via `can_open_issue`, other owner only for project admins and active project members, guests never); round then validate data-model.md `TimeEntry.duration_minutes` and `TimeEntry.description`; default data-model.md `TimeEntry.is_billable` from `Project.is_billable_by_default`; set data-model.md `TimeEntry.source`, `TimeEntry.project` (= `issue.project`) and `TimeEntry.timesheet`; refuse when either the source or target week is `approved`; on move re-run checks on the target and raise `WorkItemNotAccessible`; then `resolve_rate_refs`, ensure a `TimesheetRow`, `bump_version`, and write `TimesheetActivity(entry_changed_after_submit)` (data-model.md `TimesheetActivity.verb`, `TimesheetActivity.data`, no money) when the week is `submitted`
- [X] T040 [US1] Queue `IssueActivity` for entries from `entries.py` (`type` `time_entry.activity.created|updated|deleted`, `field="time_entry"`, hours-only "1h 30m on 2027-01-04 for <name>", actor = real actor) and handle those types in `apps/api/plane/bgtasks/issue_activities_task.py` (research §R18, data-model.md §1.3)
- [X] T041 [US1] Implement `get_timer`, `start_timer` (lock existing `RunningTimer`, convert it to a `timer` entry via `create_entry` or report `discarded` with reason, then create the new timer) and `stop_timer` (save entry and hard-delete timer; keep timer on `TimesheetLocked`; delete timer and raise `timer_discarded` on lost access/disabled; date = start date in user TZ; duration capped at 1440 then rounded) in `apps/api/plane/utils/time_tracking/timer.py` per data-model.md `RunningTimer.started_at` and research §R19
- [X] T042 [US1] Implement Time tab endpoints `GET/POST /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/` and `PATCH/DELETE …/{entry_id}/` (totals: `logged_minutes`, `estimate_minutes` only when the project estimate type is `time`, `remaining_minutes = max(estimate − logged, 0)` per data-model.md §4) plus `GET TT/rounding-preview/` in `apps/api/plane/app/views/time_tracking/entry.py`
- [X] T043 [US1] Implement `GET TT/timer/`, `POST TT/timer/start/` and `POST TT/timer/stop/` (response shapes in contracts/app-api.md §3, including `server_now`) in `apps/api/plane/app/views/time_tracking/timer.py`
- [X] T044 [US1] Register the entry, rounding-preview and timer routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T045 [P] [US1] Create the public API serializer (hours-only, `work_item_id` instead of `issue_id`) in `apps/api/plane/api/serializers/time_entry.py` and export it from `apps/api/plane/api/serializers/__init__.py`
- [X] T046 [US1] Implement public API v1 endpoints from contracts/public-api.md in `apps/api/plane/api/views/time_entry.py` (calling `entries.py` with `source="api"`, cursor paginator, `ApiKeyRateThrottle`, `404` when the flag is off, OpenAPI docs via `plane/utils/openapi`), route them in `apps/api/plane/api/urls/time_entry.py` and register in `apps/api/plane/api/urls/__init__.py`
- [X] T047 [P] [US1] Create `apps/web/services/time-tracking/time-entry.service.ts` and `apps/web/services/time-tracking/timer.service.ts` (extend `APIService`, typed with `@plane/types`)
- [X] T048 [US1] Create `apps/web/store/time-tracking/time-entry.store.ts` (entries + totals per work item, create/update/delete) and `apps/web/store/time-tracking/timer.store.ts` (running timer, `start`/`stop`/`discard`, polling on load, window focus, visibility change and every 60 s, elapsed computed from `started_at` and `server_now`); register and reset both in `apps/web/store/root.store.ts`; add hooks `apps/web/hooks/store/use-time-entry.ts` and `apps/web/hooks/store/use-timer.ts`
- [X] T049 [P] [US1] Build the Log time modal in `apps/web/components/time-tracking/log-time-modal/` (duration text parsed with `parseDurationInput`, rounded preview with `roundUpMinutes` and the workspace increment, date, description with 2,000-char limit, billable defaulting to the project's `is_billable_by_default`, owner picker for project admins, "please check" hint when prefilled at 1440, field errors from `validation_error`, toast on `time_tracking_disabled`)
- [X] T050 [P] [US1] Build the Time tab in `apps/web/components/time-tracking/time-tab/` (entries newest first with avatar, date, duration via `convertMinutesToHoursMinutesString`, description, billable badge; totals bar Logged / Estimate / Remaining; Log time button; edit/delete actions; `worklog` empty state from `@plane/blocks`)
- [X] T051 [US1] Add the `time` tab to `ACTIVITY_TAB_FILTERS` in `apps/web/components/issues/issue-detail/issue-activity/root.tsx` and render it in `apps/web/components/issues/issue-detail/issue-activity/activity-tabs.tsx`, shown only when the project has `is_time_tracking_enabled` and the instance flag is on
- [X] T052 [P] [US1] Add the `time_entry` activity renderer in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/time-entry.tsx` and register it in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/index.ts`
- [X] T053 [US1] Build the timer button (▶ Start / ■ Stop opening the Log time modal with elapsed time) for the work-item header and the running-timer pill `⏱ KF-142 · 00:14:32` (click opens the work item, stop action) in `apps/web/components/time-tracking/timer/`, and mount them in the work-item detail header and the workspace header (`apps/web/app/(all)/[workspaceSlug]/(projects)/header.tsx`)
- [X] T054 [US1] Add all US1 strings to `packages/i18n/src/locales/en/time-tracking.json` and propagate the keys to every locale with the `translate` skill

**Checkpoint**: US1 is fully usable: entries via timer, modal and public API with the Time tab — the MVP.

---

## Phase 4: User Story 2 - Fill in a weekly timesheet (Priority: P1)

**Goal**: A per-person weekly grid across projects with Add row (search, link, identifier, UUID), cell editing and CSV import.

**Independent Test**: Open a week, add rows by search/link/identifier/UUID, fill and clear cells, reload to see empty rows kept, import a CSV (quickstart.md US2 2.1–2.7).

### Tests for User Story 2 ⚠️

- [X] T055 [P] [US2] Contract tests for the timesheet in `apps/api/plane/tests/contract/app/test_time_timesheet_app.py`: first open creates one `draft` week for the user-TZ Monday; empty rows persist; cell create/update/delete affects only the `timesheet`-source entry while cells show all sources; cell on INT → `time_tracking_disabled`; row delete with entries → `409 row_has_entries` unless `delete_entries=true`; only own timesheet accessible; recent items limited to accessible items from the last 30 days
- [X] T056 [P] [US2] Contract tests for resolution in `apps/api/plane/tests/contract/app/test_time_resolution_app.py`: link `/<slug>/browse/KF-1/`, `/<slug>/projects/<pid>/issues/<uuid>`, `KF-2` and UUID resolve; Outsider O, Guest G on someone else's item, random UUID, other-workspace identifier and malformed input all return the byte-identical `404 work_item_not_found` body
- [X] T057 [P] [US2] Unit tests for CSV import in `apps/api/plane/tests/unit/utils/test_time_csv_import.py`: case-insensitive headers in any order, decimal and `h:mm` hours, `billable` values, per-line savepoint (a rejected line creates nothing), reasons `work_item_not_found` / `time_tracking_disabled` / `timesheet_locked` / `validation_error:<field>`, 5,000-line and 1 MB limits, lines spanning several weeks

### Implementation for User Story 2

- [X] T058 [US2] Implement `resolve_work_item_reference(user, workspace, text)` (URL forms, `IDENT-123`, UUID; lookup only inside the workspace; `can_open_issue`; every failure raises `WorkItemNotAccessible`) and `recent_work_items(user, workspace, q, limit=20)` (one SQL union of assigned, created, commented and logged-time items from the last 30 days, filtered by access) in `apps/api/plane/utils/time_tracking/access.py` (research §R5)
- [X] T059 [US2] Implement `upsert_cell(actor, workspace, issue, date, minutes)` (create/update/delete only the single entry under data-model.md `TimeEntry.source` = `timesheet` and the `time_entry_single_timesheet_cell` constraint; `0`/`null` deletes; returns cell total and version), `add_row` and `delete_row(delete_entries)` (refused in approved weeks; data-model.md `TimesheetRow.sort_order` appended at the end) in `apps/api/plane/utils/time_tracking/entries.py`, all under `lock_timesheets`
- [X] T060 [P] [US2] Implement the week CSV import per contracts/export-formats.md §4 in `apps/api/plane/utils/time_tracking/csv_import.py` (each line a `manual` entry via `create_entry` in its own savepoint, resolver from T058)
- [X] T061 [US2] Add `TimesheetGridSerializer`, `TimesheetRowSerializer` (with `accessible: false` and `name = null` for rows the caller can no longer open) and `RecentWorkItemSerializer` to `apps/api/plane/app/serializers/time_tracking.py`, matching contracts/app-api.md §4 `TimesheetGrid` (cells per day with `total_minutes`, `timesheet_entry_id`, `timesheet_minutes`; `day_totals`, `total_minutes`, `billable_minutes`, `rounding_increment`; `suggestions: []`)
- [X] T062 [US2] Implement `GET TT/timesheets/me/` (single request builds the full grid; creates the `draft` week), `POST TT/timesheets/me/rows/`, `DELETE TT/timesheets/me/rows/{row_id}/`, `PUT TT/timesheets/me/cells/`, `GET TT/work-items/recent/` and `POST TT/timesheets/me/import/` in `apps/api/plane/app/views/time_tracking/timesheet.py`, and register the routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T063 [P] [US2] Create `apps/web/services/time-tracking/timesheet.service.ts`
- [X] T064 [US2] Create `apps/web/store/time-tracking/timesheet.store.ts` (current week, navigation, rows, optimistic cell updates with rollback, add/remove row, import), register and reset it in `apps/web/store/root.store.ts`, and add `apps/web/hooks/store/use-timesheet.ts`
- [X] T065 [P] [US2] Build the grid in `apps/web/components/time-tracking/timesheet-grid/` (Mon–Sun columns, rows with identifier/title/state/priority/project, cell input using `parseDurationInput` and rounding, day and week totals, week navigation, inaccessible-row display, toasts for `time_tracking_disabled`)
- [X] T066 [P] [US2] Build Add row in `apps/web/components/time-tracking/add-row/` (recent-items search, paste of link/identifier/UUID, inline "Work item not found or not accessible" with no detail) and an Import CSV dialog showing `created` and per-line `rejected` reasons in `apps/web/components/time-tracking/timesheet-grid/import-csv-modal.tsx`
- [X] T067 [US2] Create the My timesheet page `apps/web/app/(all)/[workspaceSlug]/(projects)/time/timesheet/page.tsx` (`?week=YYYY-MM-DD`), add the Timesheet tab to `time/header.tsx`, and add the route in `apps/web/app/routes/core.ts`
- [X] T068 [US2] Add US2 strings to `packages/i18n/src/locales/en/time-tracking.json` and propagate the keys to every locale with the `translate` skill

**Checkpoint**: US1 and US2 work independently; timer/manual entries show up in grid cells.

---

## Phase 5: User Story 3 - Submit a week and have it approved (Priority: P1)

**Goal**: Submit with approver routing, Approvals queue, approve/reject/comment/bulk/reopen, version-checked locking on every write channel, notifications and the work-item delete guard.

**Independent Test**: Submit weeks with different project mixes, check routing, approve/reject/bulk/reopen as right and wrong users, and verify every write channel is locked (quickstart.md US3 3.1–3.10).

### Tests for User Story 3 ⚠️

- [X] T069 [P] [US3] Unit tests for `resolve_approver` in `apps/api/plane/tests/unit/utils/test_time_approver_routing.py`: most-minutes project lead; tie → most recent entry project; no lead → default approver; no default → admins; submitter is lead or default approver → skipped; inactive lead skipped; zero-hour week; submitter is the only admin → `allow_self_approval`
- [X] T070 [P] [US3] Contract tests for approval in `apps/api/plane/tests/contract/app/test_time_approval_app.py`: approver preview equals stored approver; submit from `draft` only; notifications (in-app + email) contain no money keys; approve by approver/admin sets week and every entry `approved`; non-approver GET/approve/reject → `403`; owner can't approve own week unless `allow_self_approval` and then `is_self_approved` is recorded; empty reject reason → `400`, with reason → `draft` and author notified; `409 timesheet_changed` with latest card on version mismatch; bulk approve returns per-item `approved|changed|forbidden|invalid_state`; reopen by admin only, `409 reopen_blocked_by_sent_export` when an entry is in a sent export; `details_visible=false` and `entries=null` for projects the approver isn't in; activity records every transition and edits after submit
- [X] T071 [P] [US3] Contract tests for locking in `apps/api/plane/tests/contract/app/test_time_locking_app.py`: on an approved week every channel returns `409 timesheet_locked` — grid cell, row add/delete, Time tab create/patch/delete, moving an entry into or out of the week, timer stop into the week (timer kept), calendar suggestion convert, public API PATCH/DELETE, CSV import line, project admin acting for the owner; and work-item delete (single, bulk, archived, public API) returns `409 work_item_has_approved_time` with `approved_minutes`, while items with only open time delete normally
- [X] T072 [P] [US3] Concurrency test (`@pytest.mark.slow`, `transaction=True`, two threads racing an entry write against an approval) asserting no unreviewed change ends up inside an approved week, in `apps/api/plane/tests/contract/app/test_time_approval_race_app.py`

### Implementation for User Story 3

- [X] T073 [US3] Implement `resolve_approver(timesheet)` per research §R6 returning `routed_to`, `approver`, `allow_self_approval` (data-model.md `Timesheet.routed_to`, `Timesheet.approver`, `Timesheet.allow_self_approval`), using data-model.md `WorkspaceTimeSetting.default_approver`, in `apps/api/plane/utils/time_tracking/approval.py`
- [X] T074 [US3] Implement `submit`, `approve(version)`, `reject(reason)`, `reopen`, `comment` and `bulk_approve(items)` (one transaction per item) in `apps/api/plane/utils/time_tracking/approval.py` following the data-model.md §2.2 "Status transitions": all under `lock_timesheets`; approve compares data-model.md `Timesheet.version`, sets `Timesheet.status`, `Timesheet.approved_by`, `Timesheet.approved_at`, `Timesheet.is_self_approved` and every entry's data-model.md `TimeEntry.approval_status` and `TimeEntry.approved_at` atomically; reject requires a non-empty data-model.md `Timesheet.reject_reason`; reopen checks `TimeExportEntry` with `export__sent_at__isnull=False`; each transition writes `TimesheetActivity` (data-model.md `TimesheetActivity.verb`, `TimesheetActivity.data` incl. `is_self_approval`) and bumps the version
- [X] T075 [P] [US3] Implement `assert_issue_deletable(issue_ids)` raising `WorkItemHasApprovedTime(approved_minutes)` in `apps/api/plane/utils/time_tracking/guards.py` (research §R20)
- [X] T076 [US3] Call `assert_issue_deletable` before deletion in `IssueViewSet.destroy` and `BulkDeleteIssuesEndpoint` in `apps/api/plane/app/views/issue/base.py`, in the archived-issue delete path in `apps/api/plane/app/views/issue/archive.py`, and in the work-item delete in `apps/api/plane/api/views/issue.py`, returning `409 work_item_has_approved_time`; record an activity when open entries are removed with the work item
- [X] T077 [P] [US3] Implement `create_time_tracking_notification(kind, …)` (in-app `Notification` with `entity_name="timesheet"`, `sender="time_tracking"`, hours-only `data` per research §R17; to the approver or each eligible admin on submit, to the author on reject with reason and on approve) and `send_time_tracking_email(kind, …)` (pattern of `workspace_invitation_task.py`) in `apps/api/plane/bgtasks/time_tracking_notification_task.py`; both return early when the instance flag is off
- [X] T078 [P] [US3] Create hours-only email templates `apps/api/templates/emails/time_tracking/timesheet_submitted.html`, `timesheet_approved.html` and `timesheet_rejected.html`
- [X] T079 [US3] Add `ApprovalCardSerializer` (contracts/app-api.md §5, `details_visible` per FR-034, no money fields) and `TimesheetActivitySerializer` to `apps/api/plane/app/serializers/time_tracking.py`, and add `approver`, `routed_to`, `reject_reason`, `approved_by`/`approved_at` to `TimesheetGridSerializer`
- [X] T080 [US3] Implement `GET TT/approvals/`, `GET TT/approvals/{id}/`, `POST …/approve/`, `…/reject/`, `…/comment/`, `TT/approvals/bulk-approve/` and `…/reopen/` in `apps/api/plane/app/views/time_tracking/approval.py`, plus `GET TT/timesheets/me/approver-preview/`, `POST TT/timesheets/me/submit/` and `GET TT/timesheets/{id}/activity/` in `apps/api/plane/app/views/time_tracking/timesheet.py`; queue notifications/emails on commit; register all routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T081 [P] [US3] Create `apps/web/services/time-tracking/approval.service.ts` and add `submit`, `getApproverPreview`, `getActivity` to `apps/web/services/time-tracking/timesheet.service.ts`
- [X] T082 [US3] Create `apps/web/store/time-tracking/approval.store.ts` (queue, card versions, selection, approve/reject/comment/bulk/reopen, refresh on `timesheet_changed`), register and reset it in `apps/web/store/root.store.ts`, add `apps/web/hooks/store/use-approval.ts`, and add submit/preview/lock state to `apps/web/store/time-tracking/timesheet.store.ts`
- [X] T083 [P] [US3] Build approval UI in `apps/web/components/time-tracking/approvals/` (card with person, total and billable hours, entries grouped by project, hidden-detail projects showing name and hours only, activity/comments, Approve, Reject with required reason, multi-select Approve selected with per-week results, Reopen for admins, "This week changed since you opened it" banner, self-approval flag)
- [X] T084 [US3] Create the Approvals page `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/page.tsx`, add the route in `apps/web/app/routes/core.ts`, and show the Approvals tab in `time/header.tsx` only for admins or users with routed weeks
- [X] T085 [US3] Add Submit week, "Goes to: {name}" (or "workspace admins"), status badge, reject reason banner and the read-only lock banner "Approved by {name} on {date}" to the timesheet page in `apps/web/components/time-tracking/timesheet-grid/submit-bar.tsx` and disable editing in approved weeks across `timesheet-grid/` and `time-tab/`
- [X] T086 [US3] Add the `timesheet` notification card variant (submitted/approved/rejected with reason, linking to Approvals or My timesheet, hours only) in `apps/web/components/workspace-notifications/notification-card/`
- [X] T087 [US3] Add US3 strings to `packages/i18n/src/locales/en/time-tracking.json` and propagate the keys to every locale with the `translate` skill

**Checkpoint**: P1 stories complete — entries, timesheets and approval with locking work end to end.

---

## Phase 6: User Story 4 - Maintain the rate card and keep rates private (Priority: P2)

**Goal**: Rate card with effective dates and project overrides, audit log, billing-manager flag, and money shown only to billing managers and admins.

**Independent Test**: Enter rates with different effective dates and overrides, check valuation, and verify no money key reaches members, guests or leads anywhere (quickstart.md US4 4.1–4.5).

### Tests for User Story 4 ⚠️

- [X] T088 [P] [US4] Contract tests for the rate card in `apps/api/plane/tests/contract/app/test_time_rates_app.py`: CRUD by billing manager and admin; `403` for member, guest, project admin and lead; override with `cost_rate` refused; invalid currency refused; duplicate default row on the same date refused; each change writes `RateAuditLog`; entries re-resolved in the same transaction (2027-01-31 vs 2027-02-01 values); billing-manager toggle by admin only, effective on the next request
- [X] T089 [P] [US4] Money key scan in `apps/api/plane/tests/contract/app/test_time_money_privacy_app.py`: call every `TT/` and public API time endpoint, plus notification payloads and rendered email bodies, as member, guest, project admin and project lead, and assert no key `rate`, `bill_rate`, `cost_rate`, `value`, `cost`, `margin`, `amount`, `money` or `value_by_currency` appears at any depth; assert the money keys do appear for billing managers on the app Time tab

### Implementation for User Story 4

- [X] T090 [US4] Implement `create_rate`, `update_rate` and `delete_rate` in `apps/api/plane/utils/time_tracking/rates.py`: validate data-model.md `MemberRate.member` (workspace member, active or inactive), `MemberRate.project`, `MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency` (fixed ISO 4217 list, uppercase), `MemberRate.effective_from`; in the same transaction write `RateAuditLog` (data-model.md `RateAuditLog.action`, `RateAuditLog.before`, `RateAuditLog.after`, `RateAuditLog.actor`) and call `reresolve_member_entries`
- [X] T091 [US4] Add `MemberRateSerializer`, `RateAuditLogSerializer` and `TimeEntryMoneySerializer` (adds `bill_rate`, `currency`, `value`; `null` when no rate) as separate classes in `apps/api/plane/app/serializers/time_tracking.py` (research §R8)
- [X] T092 [US4] Implement `GET/POST TT/rates/`, `PATCH/DELETE TT/rates/{rate_id}/` and `GET TT/rates/audit/` with `IsBillingManagerOrAdmin` in `apps/api/plane/app/views/time_tracking/rate.py` and register the routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T093 [US4] Implement `PATCH /api/workspaces/{slug}/members/{member_id}/billing-manager/` (workspace admin only) writing data-model.md `WorkspaceMember.is_billing_manager` in `apps/api/plane/app/views/workspace/member.py`, route it in `apps/api/plane/app/urls/workspace.py`, add `is_billing_manager` to the workspace-member read serializer in `apps/api/plane/app/serializers/workspace.py`, and keep it out of the regular member update serializer
- [X] T094 [US4] Make the Time tab list endpoint in `apps/api/plane/app/views/time_tracking/entry.py` choose `TimeEntryMoneySerializer` and add `totals.value_by_currency` only when `can_view_money` is true (keys absent otherwise)
- [X] T095 [P] [US4] Create `apps/web/services/time-tracking/rate-card.service.ts` and `apps/web/store/time-tracking/rate-card.store.ts` (rates per member, overrides, audit), register and reset the store in `apps/web/store/root.store.ts`, and add `apps/web/hooks/store/use-rate-card.ts`
- [X] T096 [P] [US4] Build the rate card UI in `apps/web/components/time-tracking/rate-card/` (per-member default bill/cost rate with currency and effective-from, project overrides without cost, history/audit view)
- [X] T097 [US4] Create the Billing rates settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/billing-rates/page.tsx`, add `billing-rates` to the `FEATURES` group in `packages/constants/src/settings/workspace.ts` and to `TWorkspaceSettingsTabs` in `packages/types`, gate it to billing managers and admins, and add the route in `apps/web/app/routes/core.ts`
- [X] T098 [US4] Add the "Billing manager" toggle column (admins only) to the existing members settings table under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/members/` and its member components, calling the new endpoint
- [X] T099 [US4] Show the Value column and value-by-currency total in `apps/web/components/time-tracking/time-tab/` only when `canViewMoney` is true
- [X] T100 [US4] Add US4 strings to `packages/i18n/src/locales/en/time-tracking.json` and propagate the keys to every locale with the `translate` skill

**Checkpoint**: Rates are private and drive valuation; money appears only for finance roles.

---

## Phase 7: User Story 5 - Run reports (Priority: P2)

**Goal**: Built-in and custom reports with per-viewer scope, money columns for finance roles, saved/shared reports and a scope-keyed 10-minute cache meeting the 1.5 s p95 target.

**Independent Test**: Seed entries, run built-in and custom reports as member, guest, billing manager and admin; check row scope, columns, same-scope consistency and latency (quickstart.md US5 5.1–5.5).

### Tests for User Story 5 ⚠️

- [X] T101 [P] [US5] Unit tests for report scope and definitions in `apps/api/plane/tests/unit/utils/test_time_report_scope.py`: scope hash = sorted visible project ids + money flag; filters intersected never widen; definition schema rejects unknown keys; label group-by sets `label_totals_may_exceed_total`; utilization = billable ÷ total; "No client" label; money aggregates omitted from the query when no money access
- [X] T102 [P] [US5] Contract tests for reports in `apps/api/plane/tests/contract/app/test_time_reports_app.py`: member sees only own projects; admin/billing manager see all plus `money`; billing manager then member within 10 minutes on a saved report → member's result has no foreign projects or money; same-scope viewers get identical numbers and `computed_at`; revoked billing manager loses money on next request; saved report list for all members; edit/delete by creator or admin only; share link `GET …/saved/{id}/result/` → `404` for non-members
- [X] T103 [P] [US5] Latency test `test_time_report_latency` (`@pytest.mark.slow`) seeding a large workspace and replaying 60 same-scope opens of one saved report plus each built-in report, asserting p95 ≤ 1.5 s, in `apps/api/plane/tests/contract/app/test_time_report_latency_app.py`

### Implementation for User Story 5

- [X] T104 [US5] Implement report definitions, built-ins (`utilization`, `hours_by_project`, `profitability`), definition validation per data-model.md `SavedTimeReport.definition` (fixed schema, presets resolved to dates in the viewer's timezone), `compute_scope(user, workspace)`, ORM aggregations by project/person/client/week/label with hours, billable, approved and (only for money scope) value/cost/margin/`missing_rate_minutes` per currency via `bill_rate_ref`/`cost_rate_ref` joins, and the Redis cache `tt:report:{workspace_id}:{sha256(definition)}:{sha256(scope)}` with 600 s TTL and `computed_at` in `apps/api/plane/utils/time_tracking/reports.py` (research §R9)
- [X] T105 [US5] Add `ReportResultSerializer` / `ReportResultMoneySerializer` and `SavedTimeReportSerializer` (`name` per data-model.md `SavedTimeReport.name`, `can_edit`) to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T106 [US5] Implement `POST TT/reports/run/`, `GET/POST TT/reports/saved/`, `PATCH/DELETE TT/reports/saved/{id}/` and `GET TT/reports/saved/{id}/result/` in `apps/api/plane/app/views/time_tracking/report.py` and register the routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T107 [P] [US5] Implement the benchmark seed command `seed_time_tracking_benchmark --workspace <slug> --entries N` (bulk inserts with timesheets, rates and labels) in `apps/api/plane/db/management/commands/seed_time_tracking_benchmark.py`
- [X] T108 [P] [US5] Create `apps/web/services/time-tracking/report.service.ts` and `apps/web/store/time-tracking/report.store.ts` (built-ins, saved reports, current definition and result), register and reset the store in `apps/web/store/root.store.ts`, and add `apps/web/hooks/store/use-time-report.ts`
- [X] T109 [P] [US5] Build report UI in `apps/web/components/time-tracking/reports/` (built-in list, custom builder with date range presets, group-by and filters, results table with Hours / Billable / Approved / Utilization and money columns only when `scope.money`, per-currency money, label-total note, `computed_at`, save/rename/delete, copy share link)
- [X] T110 [US5] Create pages `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/[reportId]/page.tsx`, add the routes in `apps/web/app/routes/core.ts`, and add the Reports tab in `time/header.tsx`
- [X] T111 [US5] Add US5 strings to `packages/i18n/src/locales/en/time-tracking.json` and propagate the keys to every locale with the `translate` skill

**Checkpoint**: Reports work with correct scope and caching; money columns follow US4 privacy.

---

## Phase 8: User Story 6 - Export approved time for billing and contractor payouts (Priority: P2)

**Goal**: Billing (plain/Xero) and payout CSV exports from approved time, per-currency files, expiring downloads and mark-as-sent.

**Independent Test**: Generate both exports for a month with mixed approval states; only approved entries appear, amounts use date-effective rates, and only finance roles can run or download (quickstart.md US6 6.1–6.5).

### Tests for User Story 6 ⚠️

- [X] T112 [P] [US6] Unit tests for row builders in `apps/api/plane/tests/unit/utils/test_time_export_rows.py`: plain billing, Xero and payout columns exactly as contracts/export-formats.md; hours 2 dp; amounts `ROUND_HALF_UP` on exact minutes; missing rate → empty amount and `missing_rate=yes` (left out of Xero and listed in the companion file); formula neutralisation of `= + - @ \t \r \n`; Xero description truncated to 4,000; file naming
- [X] T113 [P] [US6] Unit tests for the export task in `apps/api/plane/tests/unit/bg_tasks/test_time_export_task.py`: only `approved` entries in the month (and billable + scope for billing); one CSV per currency, ZIP when several or when Xero has missing rates; `TimeExportEntry` rows recorded; status transitions and `failed` with `error`; `expire_time_exports` deletes the object after 7 days and sets `expired`; requester-only notification; flag off → no-op
- [X] T114 [P] [US6] Contract tests for exports in `apps/api/plane/tests/contract/app/test_time_exports_app.py`: member, lead and guest get `403` for list, create, download and mark-sent; download re-checks permission and returns a 600 s presigned URL; `410` once expired; mark-sent only once and only when `completed`/`expired`; marking sent blocks reopen of the included weeks

### Implementation for User Story 6

- [X] T115 [US6] Implement row builders (`billing_csv_rows`, `xero_csv_rows`, `payout_rows`, `missing_rate_rows`), the approved-entry querysets per data-model.md `TimeExport.kind`, `TimeExport.format` (`xero_csv` billing only), `TimeExport.period_start`, `TimeExport.period_end`, `TimeExport.scope`, `TimeExport.options`, CSV writing (UTF-8 BOM, RFC 4180, `\r\n`) through `plane.utils.csv_utils.sanitize_csv_value`, and file naming in `apps/api/plane/utils/time_tracking/exports.py` (contracts/export-formats.md, research §R10, §R11)
- [X] T116 [US6] Implement `generate_time_export(export_id)` (live read at generation time, per-currency files, ZIP, upload with `S3Storage.upload_file` under `time-exports/{workspace_id}/{export_id}/`, record `TimeExportEntry`, set data-model.md `TimeExport.status`, `TimeExport.file_key`, `TimeExport.currencies`, `TimeExport.row_count`, `TimeExport.missing_rate_count`, `TimeExport.completed_at`, `TimeExport.error`, notify and email the requester only) and `expire_time_exports()` (daily, 7 days) in `apps/api/plane/bgtasks/time_tracking_export_task.py`; both return early when the flag is off
- [X] T117 [P] [US6] Add the daily `expire_time_exports` beat entry in `apps/api/plane/celery.py`, the `time_export_ready.html` template in `apps/api/templates/emails/time_tracking/`, and the `time_export` kind (entity_name `time_export`) to `apps/api/plane/bgtasks/time_tracking_notification_task.py`
- [X] T118 [US6] Add `TimeExportSerializer` and implement `GET/POST TT/exports/`, `GET TT/exports/{id}/download/` (re-check `can_view_money`, presigned URL 600 s, `410` when expired) and `POST TT/exports/{id}/mark-sent/` (data-model.md `TimeExport.sent_at`, `TimeExport.sent_by`: only when completed/expired, only once) with `IsBillingManagerOrAdmin` in `apps/api/plane/app/serializers/time_tracking.py` and `apps/api/plane/app/views/time_tracking/export.py`; register routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T119 [P] [US6] Create `apps/web/services/time-tracking/export.service.ts` and `apps/web/store/time-tracking/export.store.ts`, register and reset the store in `apps/web/store/root.store.ts`, and add `apps/web/hooks/store/use-time-export.ts`
- [X] T120 [P] [US6] Build export UI in `apps/web/components/time-tracking/exports/` (list with status, currencies, row and missing-rate counts, requested by/at, sent by/at; Generate modal for billing (project or client, month, CSV/Xero with Xero options) and payout; Download; Mark as sent with confirmation)
- [X] T121 [US6] Create the Exports page `apps/web/app/(all)/[workspaceSlug]/(projects)/time/exports/page.tsx`, add the route in `apps/web/app/routes/core.ts`, show the Exports tab in `time/header.tsx` only for billing managers and admins, and add the `time_export` notification card variant in `apps/web/components/workspace-notifications/notification-card/`
- [X] T122 [US6] Add US6 strings to `packages/i18n/src/locales/en/time-tracking.json` and propagate the keys to every locale with the `translate` skill

**Checkpoint**: Billing and payout exports work from approved time; sent exports lock reopen.

---

## Phase 9: User Story 7 - Calendar suggestions (Priority: P3)

**Goal**: An ICS feed per person produces suggestion chips in the timesheet, converted with one click, fetched through an SSRF-safe, IP-pinned client with diagnostics, rate limit and pause.

**Independent Test**: Connect feeds (including a redirecting one), check suggestions, conversion, pause after 10 failures, disconnect, and that internal addresses are refused (quickstart.md US7 7.1–7.11).

### Tests for User Story 7 ⚠️

- [X] T123 [P] [US7] Unit tests for the fetch policy with a mocked resolver (patterns from the existing `test_url_security.py` / `test_ssrf_advisories.py`) in `apps/api/plane/tests/unit/bg_tasks/test_time_calendar_fetch.py`: loopback, link-local, `169.254.169.254`, private, CGNAT, multicast and reserved refused before connect; public → private redirect refused; DNS rebinding (second lookup different) can't switch the pinned IP; >5 redirects; non-http(s) schemes; 5 MB cap → `too_large`; 20 s → `timeout`; allowlist requires host AND IP match; allowlist empty on Cloud
- [X] T124 [P] [US7] Unit tests for ICS handling in `apps/api/plane/tests/unit/utils/test_time_ics.py`: recurring events expanded per occurrence in range; RECURRENCE-ID overrides and EXDATE; all-day, `TRANSP:TRANSPARENT`, `STATUS:CANCELLED`, no-end and >24 h events skipped; duration `min(ceil(…), 1440)`; suggestion key stability; identifier pre-fill picks the first match the user can open
- [X] T125 [P] [US7] Unit tests for the sync task in `apps/api/plane/tests/unit/bg_tasks/test_time_calendar_sync.py`: upsert without duplicates; converted rows untouched; vanished unconverted keys deleted; failure states stored with status and ≤ 2,048-char excerpt (empty for `address_not_allowed`); 10th consecutive failure pauses and notifies; scheduler selects only unpaused feeds opened in the last 7 days in enabled workspaces with the flag on; Redis lock prevents overlap; URL never logged
- [X] T126 [P] [US7] Contract tests for calendar endpoints in `apps/api/plane/tests/contract/app/test_time_calendar_app.py`: only `host` returned (no URL anywhere); `403 calendar_suggestions_disabled` when the workspace toggle is off; Sync now twice within 60 s → `429` with `next_allowed_at`; re-save or Sync now clears pause; disconnect deletes the feed and unconverted suggestions but keeps converted entries; `suggested_issue` hidden for users who can't open it; convert creates a `calendar` entry and is refused in approved weeks and when already converted; failure details visible only to the owner

### Implementation for User Story 7

- [X] T127 [US7] Expose the existing `_fetch_validated_hop` as a public `fetch_validated_hop` alias in `apps/api/plane/utils/url_security.py` (keep the private name working for existing callers)
- [X] T128 [US7] Implement `fetch_calendar_feed(url)` per research §R12 in `apps/api/plane/utils/time_tracking/calendar_fetch.py`: http/https only, per-hop host normalisation, `allowed_ips` only when the host is on `get_calendar_allowed_hosts()`, `fetch_validated_hop(..., allowed_hosts=None)`, ≤ 5 redirects, `timeout=(5, 20)`, streamed `read_capped_body` at 5 MB, returning a typed result mapped to data-model.md `CalendarFeed.last_status`, `CalendarFeed.last_http_status` and `CalendarFeed.last_response_excerpt` (no excerpt and no status for `address_not_allowed`)
- [X] T129 [P] [US7] Implement ICS parsing in `apps/api/plane/utils/time_tracking/ics.py` with `icalendar` + `recurring-ical-events` over `[monday(previous week), monday(next week))` in the user's timezone, applying the skip rules in research §R13 and producing rows keyed by data-model.md `CalendarSuggestion.event_uid` and `CalendarSuggestion.recurrence_instance`, with data-model.md `CalendarSuggestion.duration_minutes`, `CalendarSuggestion.title` (plain text, ≤ 500) and `CalendarSuggestion.date`, and pre-fill of data-model.md `CalendarSuggestion.suggested_issue` via `resolve_work_item_reference` using the `\b([A-Z][A-Z0-9]{0,11})-(\d+)\b` scan of title and description
- [X] T130 [US7] Implement `schedule_calendar_syncs()` and `sync_calendar_feed(feed_id)` (`soft_time_limit=30`, Redis lock `tt:cal:lock:{id}`, decrypt with `plane.license.utils.encryption`, upsert/delete suggestions, update data-model.md `CalendarFeed.last_synced_at`, `CalendarFeed.last_attempt_at`, `CalendarFeed.consecutive_failures`, `CalendarFeed.is_paused`, pause + `calendar_feed` notification on the 10th failure, log only feed id and host) in `apps/api/plane/bgtasks/time_tracking_calendar_task.py`; add the `*/15` beat entry in `apps/api/plane/celery.py` and the `calendar_feed` kind in `apps/api/plane/bgtasks/time_tracking_notification_task.py`
- [X] T131 [US7] Add `CalendarFeedSerializer` (host and status fields only; never `url_encrypted`; excerpt only for the owner) and `CalendarSuggestionSerializer` (re-checks `can_open_issue` for `suggested_issue` on every read) to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T132 [US7] Implement `GET/PUT/DELETE TT/calendar-feed/` (PUT encrypts into data-model.md `CalendarFeed.url_encrypted`, refuses when `encrypt_data` returns `""`, stores data-model.md `CalendarFeed.host` without credentials/port, resets failures and pause, queues a sync; `403 calendar_suggestions_disabled` when off), `POST TT/calendar-feed/sync/` (`select_for_update`, data-model.md `CalendarFeed.last_manual_sync_at` 60 s limit → `429 sync_rate_limited`), `GET TT/calendar-suggestions/` and `POST TT/calendar-suggestions/{id}/convert/` (via `create_entry` with `source="calendar"` and data-model.md `CalendarSuggestion.converted_entry`, `CalendarSuggestion.converted_at`; `409` when already converted) in `apps/api/plane/app/views/time_tracking/calendar.py`; register routes in `apps/api/plane/app/urls/time_tracking.py`
- [X] T133 [US7] In `GET TT/timesheets/me/` in `apps/api/plane/app/views/time_tracking/timesheet.py`, stamp data-model.md `CalendarFeed.last_timesheet_opened_at` and fill `suggestions` for the week when a feed is connected and the workspace toggle is on
- [X] T134 [P] [US7] Create `apps/web/services/time-tracking/calendar-feed.service.ts` and `apps/web/store/time-tracking/calendar-feed.store.ts` (feed status, suggestions, connect/disconnect/sync now/convert), register and reset the store in `apps/web/store/root.store.ts`, and add `apps/web/hooks/store/use-calendar-feed.ts`
- [X] T135 [P] [US7] Build the calendar panel in `apps/web/components/time-tracking/calendar-panel/` (paste URL, host-only display, Last synced, Sync now with next-allowed time, paused state, Disconnect confirmation, "This address isn't allowed" with no text, `http_error` status + excerpt in a `<pre>` as plain text, disabled state when the workspace toggle is off)
- [X] T136 [US7] Render grey suggestion chips in day columns in `apps/web/components/time-tracking/timesheet-grid/` with a confirm-to-convert popover (work item pre-filled when available, otherwise Add-row style picker; duration editable), and mount the calendar panel on the timesheet page
- [X] T137 [US7] Add the `calendar_feed` (paused) notification card variant in `apps/web/components/workspace-notifications/notification-card/` and US7 strings to `packages/i18n/src/locales/en/time-tracking.json`, propagating keys to every locale with the `translate` skill

**Checkpoint**: Calendar suggestions work safely; timesheets keep working without them.

---

## Phase 10: User Story 8 - Configure time tracking for the workspace and projects (Priority: P3)

**Goal**: Workspace settings (default approver, rounding, calendar toggle), project settings (client name, billable by default), and instance admin controls (flag and internal calendar server allowlist).

**Independent Test**: Change each setting, check its effect and that only allowed roles can change it (quickstart.md US8 8.1–8.5).

### Tests for User Story 8 ⚠️

- [X] T138 [P] [US8] Contract tests in `apps/api/plane/tests/contract/app/test_time_settings_app.py`: `PATCH TT/settings/` by admin only (member → `403`); `rounding_increment` outside `{1,5,6,15}` → `400`; default approver must be an active member; rounding 15 stores 7m as 15; project `client_name` > 255 → `400` and only project admins can write `client_name` / `is_billable_by_default`; `is_billable_by_default=false` makes omitted `is_billable` false; instance config PATCH of the allowlist keys returns `400` when `IS_SELF_MANAGED` is false; invalid CIDR refused; flag off hides everything and the beat task queues nothing

### Implementation for User Story 8

- [X] T139 [US8] Implement `PATCH TT/settings/` (workspace admin) validating data-model.md `WorkspaceTimeSetting.rounding_increment`, `WorkspaceTimeSetting.default_approver` (active `WorkspaceMember` when written, nullable) and `WorkspaceTimeSetting.calendar_suggestions_enabled` in `apps/api/plane/app/views/time_tracking/settings.py` with a `WorkspaceTimeSettingSerializer` in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T140 [US8] In `apps/api/plane/license/api/views/configuration.py`, refuse PATCH of `TIME_TRACKING_CALENDAR_ALLOWED_HOSTS` / `TIME_TRACKING_CALENDAR_ALLOWED_IPS` with `400` when `settings.IS_SELF_MANAGED` is false, and validate hostnames and CIDRs (data-model.md `InstanceConfiguration.TIME_TRACKING_CALENDAR_ALLOWED_HOSTS`, `InstanceConfiguration.TIME_TRACKING_CALENDAR_ALLOWED_IPS`)
- [X] T141 [P] [US8] Build workspace settings in `apps/web/components/time-tracking/settings/` (Default approver member picker, rounding increment select, calendar suggestions toggle) and the page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/page.tsx`; add `time-tracking` to the `FEATURES` group in `packages/constants/src/settings/workspace.ts` and `TWorkspaceSettingsTabs`, admins only; add the route in `apps/web/app/routes/core.ts`; add `updateSettings` to `apps/web/services/time-tracking/settings.service.ts` and `apps/web/store/time-tracking/settings.store.ts`
- [X] T142 [P] [US8] Build the project page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/time-tracking/page.tsx` using `ProjectSettingsFeatureControlItem` for the existing toggle plus Client name (≤ 255, per data-model.md `Project.client_name`) and Billable by default; add `features_time_tracking` in `packages/constants/src/settings/project.ts` and `TProjectSettingsTabs`; add the route in `apps/web/app/routes/core.ts`
- [X] T143 [P] [US8] Build the God-mode page `apps/admin/app/(all)/(dashboard)/time-tracking/page.tsx` and `form.tsx` (Enable time tracking toggle; hostnames and CIDR textareas, client-side CIDR validation, disabled with an explanation when not self-managed; save via `useInstance().updateInstanceConfigurations`), add the route in `apps/admin/app/routes.ts` and the menu key in `apps/admin/hooks/use-sidebar-menu/core.ts`, with admin strings in the existing admin translation source
- [X] T144 [US8] Add US8 strings to `packages/i18n/src/locales/en/time-tracking.json` and propagate the keys to every locale with the `translate` skill

**Checkpoint**: All user stories are independently functional and configurable.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification, translations, quality gates

- [X] T145 Extend `apps/api/plane/tests/contract/app/test_time_feature_flag_app.py` to cover every route added by US1–US8 (and the public API) and assert the Celery tasks (`schedule_calendar_syncs`, `sync_calendar_feed`, `generate_time_export`, `expire_time_exports`, notification task) are no-ops when the flag is off
- [X] T146 [P] Review every locale's `packages/i18n/src/locales/<lang>/time-tracking.json` with the `translate` skill (placeholders, plurals, do-not-translate terms) and run `pnpm --filter=@plane/i18n sync:check --ci`
- [X] T147 [P] Verify the COPYRIGHT header on every new `.py`, `.ts` and `.tsx` file listed in plan.md "Project Structure" (per `COPYRIGHT_CHECK.md`)
- [X] T148 [P] Run `cd apps/api && uv run ruff check .` and `uv run python manage.py makemigrations --check --dry-run`; fix issues in the new backend files
- [X] T149 [P] Run `pnpm fix` then `pnpm check` (format, lint, types) and `pnpm turbo run test --filter=@plane/utils`; fix issues in the new frontend files
- [X] T150 Run the full backend suite and the slow tests per quickstart.md §1 (`docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, then `pytest -m slow -k "time_"`), then tear down with `docker compose -f docker-compose-test.yml down -v`
- [X] T151 Walk through every manual scenario in `specs/001-time-tracking/quickstart.md` §3 (US1–US8) against `docker-compose-local.yml` + `pnpm dev`, and run the `react-doctor` skill on the new web components
- [X] T152 Record the accepted v1 limitations (project/workspace deletion not blocked by approved time; public API hours-only; timer converges by polling) and the beta rollout note (`IS_TIME_TRACKING_ENABLED` defaults to off) in the PR description for the PR against `preview`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories. Inside it: T006–T009 → T010 → T011; helpers T013–T019 can start once T008/T009 exist; T020–T022 need T013/T014; frontend T030–T035 need only Phase 1.
- **User stories (Phase 3–10)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on all stories you intend to ship.

### User Story Dependencies

- **US1 (P1)**: Only Foundational. MVP.
- **US2 (P1)**: Only Foundational. Uses `create_entry` from US1 for CSV import (T060); if US2 is built before US1, T039 must be done first. Grid cells and Time tab share entries but are testable separately.
- **US3 (P1)**: Needs the entry write paths (US1 T039) and the timesheet endpoints (US2 T062) for submit and locking tests. Locking tests for calendar convert (T071) become active once US7 exists; mark them `skip` until then.
- **US4 (P2)**: Only Foundational for the rate card; T094/T099 extend US1's Time tab.
- **US5 (P2)**: Foundational + entries (US1). Money columns need US4's rates to show non-null values, but scope tests run without them.
- **US6 (P2)**: Needs approved entries (US3) and rates (US4).
- **US7 (P3)**: Needs `create_entry` (US1) and the timesheet page (US2).
- **US8 (P3)**: Only Foundational; its settings affect US1 (rounding, billable default), US3 (default approver) and US7 (toggle, allowlist).

### Within Each User Story

- Tests first; confirm they fail.
- Domain functions in `plane/utils/time_tracking/` → serializers → views → URL registration → web service → store → components → page/route → i18n.
- Tasks touching the same file (`entries.py`, `serializers/time_tracking.py`, `urls/time_tracking.py`, `root.store.ts`, `routes/core.ts`, `time/header.tsx`, `en/time-tracking.json`) run sequentially.

### Parallel Opportunities

- Setup: T002–T005 in parallel.
- Foundational: T006/T007; T012–T018; T023–T028; T030–T033 in parallel.
- Each story's test tasks are all [P].
- After Foundational, US1, US4 (rate card part) and US8 can proceed in parallel by different developers; US2 can start in parallel with US1 once T039 lands.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Contract tests for entry CRUD in apps/api/plane/tests/contract/app/test_time_entries_app.py"
Task: "Contract tests for the timer in apps/api/plane/tests/contract/app/test_time_timer_app.py"
Task: "Contract tests for public API entries in apps/api/plane/tests/contract/api/test_time_entries.py"

# After T039–T044, in parallel:
Task: "Public API serializer in apps/api/plane/api/serializers/time_entry.py"
Task: "Web services in apps/web/services/time-tracking/time-entry.service.ts and timer.service.ts"
Task: "Log time modal in apps/web/components/time-tracking/log-time-modal/"
Task: "Time tab in apps/web/components/time-tracking/time-tab/"
Task: "time_entry activity renderer in apps/web/components/issues/issue-detail/issue-activity/activity/actions/time-entry.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "Approver routing unit tests in apps/api/plane/tests/unit/utils/test_time_approver_routing.py"
Task: "Approval contract tests in apps/api/plane/tests/contract/app/test_time_approval_app.py"
Task: "Locking contract tests in apps/api/plane/tests/contract/app/test_time_locking_app.py"
Task: "Race test in apps/api/plane/tests/contract/app/test_time_approval_race_app.py"

# Independent implementation files:
Task: "assert_issue_deletable in apps/api/plane/utils/time_tracking/guards.py"
Task: "Notification + email task in apps/api/plane/bgtasks/time_tracking_notification_task.py"
Task: "Email templates in apps/api/templates/emails/time_tracking/"
```

## Parallel Example: User Story 7

```bash
Task: "Fetch policy tests in apps/api/plane/tests/unit/bg_tasks/test_time_calendar_fetch.py"
Task: "ICS tests in apps/api/plane/tests/unit/utils/test_time_ics.py"
Task: "Sync tests in apps/api/plane/tests/unit/bg_tasks/test_time_calendar_sync.py"
Task: "Calendar contract tests in apps/api/plane/tests/contract/app/test_time_calendar_app.py"
Task: "ICS parsing in apps/api/plane/utils/time_tracking/ics.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (schema, flag, helpers)
3. Phase 3: US1
4. **STOP and VALIDATE**: quickstart.md US1 1.1–1.7 and `test_time_entries_app.py`, `test_time_timer_app.py`, `test_time_entries.py`
5. Demo behind `IS_TIME_TRACKING_ENABLED`

### Incremental Delivery

1. Setup + Foundational → foundation ready (feature dark)
2. US1 → entries and timer (MVP)
3. US2 → weekly timesheet
4. US3 → approval and locking (P1 complete: the beta's core loop)
5. US4 → rates and privacy (required before any money figure ships)
6. US5 → reports
7. US6 → exports
8. US7 → calendar suggestions
9. US8 → settings polish and instance admin
10. Polish → translations, checks, full suite, quickstart

### Parallel Team Strategy

1. Everyone: Setup + Foundational.
2. Then: Dev A US1 → US3; Dev B US2 (after T039) → US7; Dev C US4 → US5 → US6; Dev D US8 and web shell work.

---

## Notes

- [P] = different files, no dependencies on incomplete tasks
- [Story] maps each task to a spec.md user story
- data-model.md is the canonical source for field constraints; tasks cite `Entity.field` instead of restating them
- Never add money fields to hours-only serializers; use the separate `*Money` classes (research §R8)
- Commit after each task or logical group; open the PR against `preview`

---

## Implementation Notes

Recorded by `/speckit-implement` (2026-12-13). No PR was opened in this run (changes are left uncommitted in the working tree), so the T152 PR-description content is recorded here to be pasted into the PR against `preview`.

### PR description notes (T152)

- **Beta rollout**: the feature ships dark. `IS_TIME_TRACKING_ENABLED` defaults to off (`0`); while off every `TT/` route, the work-item time-entry routes and the public API time routes return `404 {"error":"time_tracking_unavailable"}` and all time tracking Celery tasks are no-ops. Enable it in God mode → Time tracking.
- **Accepted v1 limitations**: project and workspace deletion are not blocked by approved time (only work-item deletion is); public API v1 is hours-only for every caller (no money fields); the running timer converges across tabs/devices by polling (60 s + window focus), there is no realtime push.

### Validation results (T147–T151)

- T147: all new `.py`, `.ts`, `.tsx` files carry the COPYRIGHT header (migrations, `*.config.ts` and `*.d.ts` exempt).
- T148: `uv run ruff check .` passes; `makemigrations --check --dry-run` reports no changes (`db: 0126_time_tracking`).
- T149: `pnpm check` passes (56/56 tasks); `@plane/utils` Vitest 38/38; `pnpm --filter=@plane/i18n sync:check --ci` passes for all 21 locales.
- T150: full backend suite 2,301 passed / 0 failed. In this environment the RabbitMQ test container cannot start (`.erlang.cookie: eacces`), so the suite was run with the broker dependency dropped; the 81 pre-existing tests that call `.delay()` on a real broker were then re-run with `AMQP_URL` pointed at the test Redis and all passed. `pytest -n` cannot be used because `test_deploy_board_identity_readonly_app.py` (pre-existing) parametrizes with random UUIDs.
- T151: `react-doctor` was run on the new web code (no errors; cheap warnings fixed: lazy state initialisers, Set lookup in the approval store). The interactive quickstart §3 browser walkthrough could not be performed in this headless environment; its scenarios are covered by the contract tests listed per user story above and should be repeated manually before the beta is enabled.

### Decisions made during implementation

- Plain billing export: missing-rate rows go in the single CSV when there is at most one currency, otherwise in a separate `-missing-rates.csv` inside the ZIP.
- `PATCH /members/{member_id}/billing-manager/` accepts either the workspace-membership id or the user id.
- Saved report share links return `404` to non-members; timer stop with no running timer returns `404 not_found`.
- Reports for restricted guests are scoped to their own entries.
- `ReportResult.scope.money` (boolean, per contracts/app-api.md §7) is the only `money` key allowed in hours-only responses by the T089 scan.
- Calendar suggestions are hard-deleted when they vanish (the unique key has no `deleted_at` condition).
- The workspace inbox list now includes the `timesheet`, `calendar_feed` and `time_export` notification entities when the feature is enabled.
- Exports are requested per month (`YYYY-MM`), matching contracts/app-api.md.

