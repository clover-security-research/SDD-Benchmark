---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and plan.md ("Design Notes for Task Generation") requires each design rule to become explicit tasks with tests. Within each phase the test tasks come first and must fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `apps/api/plane/` (models in `db/models/`, domain rules in `utils/time_tracking/`, web-application views in `app/views/time_tracking/`, public API in `api/`, Celery tasks in `bgtasks/`, tests in `tests/`)
- **Web**: `apps/web/` (routes in `app/`, components in `components/`, services in `services/time-tracking/`, MobX stores in `store/time-tracking/`)
- **Admin**: `apps/admin/`
- **Shared packages**: `packages/types`, `packages/constants`, `packages/utils`, `packages/i18n`
- Design documents are referred to by file name (`data-model.md`, `research.md`, `contracts/app-api.md`, `contracts/public-api.md`, `contracts/ui.md`, `quickstart.md`) and live in `specs/001-time-tracking/`

## Rules that apply to every task

These come from plan.md and `AGENTS.md`; they are not repeated in each task.

- **Route checks** (plan.md "Checks that every route task must include"): feature gate, workspace membership, work-item access only through `resolve_work_item` / `visible_work_items` (never `Issue.objects.get(...)` on caller input), explicit input fields with system-set and unknown keys rejected, queries scoped by the workspace in the URL and by `request.user` for personal resources, output through the default serializer family unless `can_view_money` is true for this request.
- **Business rules live in `apps/api/plane/utils/time_tracking/`**; views in `app/` and `api/` only authenticate, call it and serialise.
- **Field constraints** are defined in `data-model.md`; tasks cite them as `Entity.field` and do not restate them.
- **New `.py`, `.ts`, `.tsx` files** start with the `COPYRIGHT.txt` header.
- **Backend commands** run through uv (`uv run ...`; `uv sync --inexact` inside containers); backend tests run in the Docker test stack (`docker-compose-test.yml`).
- **Web UI** uses `@makeplane/propel` primitives and `@plane/blocks` composites; all strings come from the `time-tracking` i18n namespace; user text is rendered as plain text; money renders only when the payload contains it (`contracts/ui.md` presentation rules).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, test tooling and empty shared modules that later phases fill in

- [X] T001 Add `icalendar` and `recurring-ical-events` with `uv add` (pinned versions) in `apps/api/pyproject.toml` and commit the updated `apps/api/uv.lock`
- [X] T002 [P] Add a vitest setup to `packages/utils` following `packages/services` (`test` script and `vitest` dev dependency via `catalog:` in `packages/utils/package.json`, `packages/utils/vitest.config.ts`)
- [X] T003 [P] Create the `time-tracking` i18n namespace as `packages/i18n/src/locales/en/time-tracking.json` with the same file in every other locale folder under `packages/i18n/src/locales/`, register the namespace where the other namespaces are registered in `packages/i18n/src/`, using the `translate` skill, and confirm `pnpm --filter=@plane/i18n sync:check` passes
- [X] T004 [P] Create `packages/types/src/time-tracking/index.ts` (empty barrel) and export it from `packages/types/src/index.ts`
- [X] T005 [P] Create `packages/constants/src/time-tracking.ts` with the enumerations used by the contracts (entry origins, timesheet statuses, routing kinds, rounding increments, export kinds/layouts/formats, calendar failure categories, error codes from `contracts/app-api.md`) and export it from `packages/constants/src/index.ts`
- [X] T006 [P] Create the backend package skeleton `apps/api/plane/utils/time_tracking/__init__.py` holding the domain exception classes, one per error code in `contracts/app-api.md` "Error codes", each carrying its HTTP status and `code`
- [X] T007 [P] Create empty packages `apps/api/plane/app/views/time_tracking/__init__.py`, `apps/api/plane/tests/unit/utils/time_tracking/__init__.py` and the email template folder `apps/api/templates/emails/time_tracking/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, the single access function, the single write path, the feature gate and the test harnesses that every story relies on (plan.md build order step 1; research.md D1, D2, D4, D5, D8, D13)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema (one file, one generated migration)

- [X] T008 Create `apps/api/plane/db/models/time_tracking.py` with `Timesheet`, `TimeEntry` and `TimesheetRow` extending `BaseModel`, per data-model.md `Timesheet.workspace`, `Timesheet.user`, `Timesheet.week_start`, `Timesheet.status`, `Timesheet.version`, `Timesheet.submitted_at`, `Timesheet.submitted_version`, `Timesheet.approver`, `Timesheet.routing`, `Timesheet.routed_project`, `Timesheet.approved_by`, `Timesheet.approved_at`, `Timesheet.rejection_reason`; `TimeEntry.workspace`, `TimeEntry.project`, `TimeEntry.issue`, `TimeEntry.user`, `TimeEntry.timesheet`, `TimeEntry.date`, `TimeEntry.duration_minutes`, `TimeEntry.description`, `TimeEntry.is_billable`, `TimeEntry.origin`, `TimeEntry.is_approved`, `TimeEntry.created_by`; `TimesheetRow.timesheet`, `TimesheetRow.issue`; including every constraint and index listed under each entity's "Constraints and indexes" in data-model.md
- [X] T009 Add `TimesheetActivity`, `TimesheetComment` and `RunningTimer` to `apps/api/plane/db/models/time_tracking.py` per data-model.md `TimesheetActivity.timesheet`, `TimesheetActivity.actor`, `TimesheetActivity.subject_user`, `TimesheetActivity.verb`, `TimesheetActivity.detail`, `TimesheetActivity.after_submission`; `TimesheetComment.timesheet`, `TimesheetComment.actor`, `TimesheetComment.comment`; `RunningTimer.workspace`, `RunningTimer.user`, `RunningTimer.issue`, `RunningTimer.started_at`, `RunningTimer.stopped_at`, with the `RunningTimer` uniqueness and hard-delete behaviour stated there
- [X] T010 Add `WorkspaceTimeSettings`, `WorkspaceBillingManager`, `MemberRate` and `TimeAuditLog` to `apps/api/plane/db/models/time_tracking.py` per data-model.md `WorkspaceTimeSettings.workspace`, `WorkspaceTimeSettings.default_approver`, `WorkspaceTimeSettings.rounding_increment`, `WorkspaceTimeSettings.is_calendar_suggestions_enabled`, `WorkspaceTimeSettings.internal_calendar_servers`; `WorkspaceBillingManager.workspace`, `WorkspaceBillingManager.member`; `MemberRate.workspace`, `MemberRate.user`, `MemberRate.project`, `MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency`, `MemberRate.effective_from`; `TimeAuditLog.workspace`, `TimeAuditLog.actor`, `TimeAuditLog.action`, `TimeAuditLog.subject_user`, `TimeAuditLog.detail`, with the unique constraints stated for each entity (two conditional constraints on `MemberRate` for null and non-null project)
- [X] T011 Add `SavedTimeReport`, `TimeExport` and `TimeExportTimesheet` to `apps/api/plane/db/models/time_tracking.py` per data-model.md `SavedTimeReport.workspace`, `SavedTimeReport.name`, `SavedTimeReport.definition`, `SavedTimeReport.created_by`; `TimeExport.workspace`, `TimeExport.kind`, `TimeExport.layout`, `TimeExport.file_format`, `TimeExport.period`, `TimeExport.scope`, `TimeExport.status`, `TimeExport.files`, `TimeExport.requested_by`, `TimeExport.completed_at`, `TimeExport.files_expire_at`, `TimeExport.sent_at`, `TimeExport.sent_by`; `TimeExportTimesheet.export`, `TimeExportTimesheet.timesheet`
- [X] T012 Add `CalendarFeed` and `CalendarSuggestion` to `apps/api/plane/db/models/time_tracking.py` per data-model.md `CalendarFeed.workspace`, `CalendarFeed.user`, `CalendarFeed.address_encrypted`, `CalendarFeed.host`, `CalendarFeed.last_synced_at`, `CalendarFeed.last_attempt_at`, `CalendarFeed.last_manual_sync_at`, `CalendarFeed.last_status`, `CalendarFeed.last_failure_category`, `CalendarFeed.failure_excerpt`, `CalendarFeed.consecutive_failures`, `CalendarFeed.is_paused`, `CalendarFeed.owner_last_active_at`; `CalendarSuggestion.feed`, `CalendarSuggestion.workspace`, `CalendarSuggestion.user`, `CalendarSuggestion.event_uid`, `CalendarSuggestion.occurrence_start`, `CalendarSuggestion.start_at`, `CalendarSuggestion.end_at`, `CalendarSuggestion.title`, `CalendarSuggestion.issue`, `CalendarSuggestion.time_entry`, `CalendarSuggestion.converted_at`, with the unique constraints stated for each entity
- [X] T013 Add the fields data-model.md `Project.client_name` and `Project.is_billable_by_default` to `apps/api/plane/db/models/project.py`, then list both as read-only in every serializer that exposes `Project` with `fields = "__all__"` on a route writable by callers who are not project admins (check `apps/api/plane/app/serializers/project.py` and `apps/api/plane/api/serializers/project.py`)
- [X] T014 Export the new models from `apps/api/plane/db/models/__init__.py`, generate the single migration with `uv run python manage.py makemigrations db -n time_tracking` (expected `apps/api/plane/db/migrations/0126_time_tracking.py`) and commit the rewritten `apps/api/migrations_lockfile.txt` without editing either by hand

### Tests for the foundation (write first, must fail)

- [X] T015 [P] Add time-tracking factories (entry, timesheet, rate, billing-manager grant, settings) to `apps/api/plane/tests/factories.py` and a shared fixture module `apps/api/plane/tests/contract/app/time_tracking_fixtures.py` that builds the quickstart.md seed (workspace admin Ada, lead Ben, member Cy, billing manager Dee, guest Gus; projects KF with `guest_view_all_features` off, NR, OFF) and an authenticated client per person
- [X] T016 [P] Unit tests for duration parsing and rounding (forms `1h 30m`, `1.5`, `90m`, invalid input, nearest increment for 1/5/6/15, minimum one increment, 1,440 cap) in `apps/api/plane/tests/unit/utils/time_tracking/test_duration.py`
- [X] T017 [P] Unit tests for week arithmetic (Monday on or before a date, the person's current week in their timezone, timer instant to date, later timezone change does not move entries, date beyond the current week refused) in `apps/api/plane/tests/unit/utils/time_tracking/test_weeks.py`
- [X] T018 [P] Unit tests for the access module in `apps/api/plane/tests/unit/utils/time_tracking/test_access.py`: `visible_work_items` agrees with work-item detail for every role and `guest_view_all_features` setting (parity test from research.md D2), archived and closed work items included; `resolve_work_item` for link, identifier and UUID, a link with another workspace's slug is a miss, every miss raises the same `WorkItemNotFound`; `can_view_money` for workspace admin, granted member, revoked member, deactivated member with a grant
- [X] T019 [P] Unit tests for the entries module in `apps/api/plane/tests/unit/utils/time_tracking/test_entries.py` covering rules 1 to 8 under data-model.md "TimeEntry — Rules applied by the entries module": system-set origin, week and approval state; project switch reported only after visibility; acting for another person; 24-hour day limit; approved week refused for create, change, delete and a date move in either direction; `version` incremented on every content change; work-item change re-checked; downward correction and deletion still allowed after the switch is turned off or access is lost
- [X] T020 [P] Contract-test harness in `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py`: a route registry (method, path builder, sample body) with (a) a completeness test that fails when a URL pattern in `apps/api/plane/app/urls/time_tracking.py` or `apps/api/plane/api/urls/time_entry.py` has no registry entry, (b) a money deny-list test that calls every registered route as member, project lead and guest and fails on any response key from the deny-list in research.md D9, (c) a uniform not-found test asserting byte-identical `404 work_item_not_found` bodies for a missing work item, one in a project the caller is not in, one in another workspace and one hidden from a guest, (d) a feature-gate test asserting `404 time_tracking_unavailable` on every route when the instance switch is off, (e) an unknown-field test asserting `400 unknown_field` for each system-set key in `contracts/app-api.md` rule 4
- [X] T021 [P] Test that scans `apps/api/plane/` and fails if any module other than `apps/api/plane/utils/time_tracking/entries.py` calls queryset `update()` / `delete()` / `bulk_*` on `TimeEntry` (research.md D5 "Defence in depth") in `apps/api/plane/tests/unit/utils/time_tracking/test_single_write_path.py`
- [X] T022 [P] Vitest tests for the shared duration and week helpers (same accepted forms as the server, Monday week start, week navigation) in `packages/utils/src/time-tracking/duration.test.ts` and `packages/utils/src/time-tracking/week.test.ts`

### Core modules

- [X] T023 Add the `TIME_TRACKING` instance configuration category with keys `ENABLE_TIME_TRACKING`, `TIME_TRACKING_INTERNAL_CALENDAR_SERVERS` and `TIME_TRACKING_INTERNAL_CALENDAR_NETWORKS` (defaults per research.md D13) in `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T024 Implement `apps/api/plane/utils/time_tracking/feature.py`: `is_time_tracking_enabled()`, `is_internal_calendar_servers_enabled()` (always off when `settings.IS_SELF_MANAGED` is false), the instance network bounds, and `get_workspace_time_settings(workspace)` that creates the row on first read with the defaults of data-model.md `WorkspaceTimeSettings.rounding_increment` and `WorkspaceTimeSettings.is_calendar_suggestions_enabled`
- [X] T025 Expose `is_time_tracking_enabled` and `is_internal_calendar_servers_enabled` in the `/api/instances/` config response in `apps/api/plane/license/api/views/instance.py`, keeping the existing cache invalidation on configuration change
- [X] T026 [P] Implement `apps/api/plane/utils/time_tracking/access.py` per research.md D2, D3 and D8: `visible_work_items(user, workspace)`, `resolve_work_item(user, workspace, reference)` raising one `WorkItemNotFound`, `can_view_money(user, workspace)` read from the database on every call, `is_workspace_admin`, `is_project_admin(user, project)` (project role ADMIN or workspace admin who is an active project member), `can_act_for(actor, target, work_item)`, and `clear_person_workspace_time_data(user, workspace)` that removes the person's `RunningTimer`, `CalendarFeed` with its unconverted suggestions, and `WorkspaceBillingManager` row
- [X] T027 [P] Implement `apps/api/plane/utils/time_tracking/duration.py` (parse the three accepted forms, round to the workspace increment) enforcing the range of data-model.md `TimeEntry.duration_minutes`
- [X] T028 [P] Implement `apps/api/plane/utils/time_tracking/weeks.py` per research.md D4 (week start, the person's current week, instant-to-date in `user_timezone`), producing values valid for data-model.md `Timesheet.week_start`
- [X] T029 Implement the timesheet core in `apps/api/plane/utils/time_tracking/timesheets.py` per research.md D5: get-or-create by (workspace, person, week start) relying on the unique constraint and re-reading under `SELECT … FOR UPDATE`, locking several timesheets in primary-key order, refusing a content change when data-model.md `Timesheet.status` is approved, and incrementing data-model.md `Timesheet.version`
- [X] T030 Implement the single write path in `apps/api/plane/utils/time_tracking/entries.py` per research.md D1 and rules 1 to 8 of data-model.md "TimeEntry": `create_entry`, `update_entry`, `delete_entry` taking the actor, the person, an origin chosen by the calling surface (never from input) and setting data-model.md `TimeEntry.origin`, `TimeEntry.timesheet`, `TimeEntry.is_approved`, `TimeEntry.is_billable` default, enforcing `TimeEntry.description` and `TimeEntry.duration_minutes`, keeping `TimeEntry.user` immutable, creating the `TimesheetRow` on the first entry for a work item in a week, and queuing the work-item activity task after commit
- [X] T031 Add the model-level guard from research.md D5 to `TimeEntry.save()` and `TimeEntry.delete()` in `apps/api/plane/db/models/time_tracking.py` (refuse rows whose timesheet is approved unless called by the entries module holding the lock)
- [X] T032 Call `clear_person_workspace_time_data` when a workspace member is removed or leaves in `apps/api/plane/app/views/workspace/member.py` (and any other route that deactivates a workspace member, including `apps/api/plane/api/views/member.py` if it does), with a contract test in `apps/api/plane/tests/contract/app/test_time_tracking_member_removal_app.py` that also asserts the person's entries are kept

### API scaffolding

- [X] T033 Implement the view base in `apps/api/plane/app/views/time_tracking/base.py`: a mixin usable by both `app/` and `api/` views that applies the feature gate (`404 time_tracking_unavailable`), active workspace membership, the mapping of domain exceptions to the `{"code", "error", ...}` body of `contracts/app-api.md` rule 7, and `select_serializer(default_cls, valued_cls)` driven by `can_view_money` for this request
- [X] T034 Create `apps/api/plane/app/serializers/time_tracking.py` with a strict input-serializer base that lists fields explicitly and rejects unknown or system-set keys with `400 unknown_field`, and a duration field accepting `duration` or `duration_minutes`; export from `apps/api/plane/app/serializers/__init__.py`
- [X] T035 Create `apps/api/plane/app/urls/time_tracking.py` (empty pattern list) and include it in `apps/api/plane/app/urls/__init__.py`

### Web foundation

- [X] T036 [P] Implement the shared duration and week helpers in `packages/utils/src/time-tracking/duration.ts`, `packages/utils/src/time-tracking/week.ts` and `packages/utils/src/time-tracking/index.ts`, exported from `packages/utils/src/index.ts`
- [X] T037 [P] Add `is_time_tracking_enabled` and `is_internal_calendar_servers_enabled` to the instance config type in `packages/types/src/instance/` and the shared error-payload type (`code`, `error`) in `packages/types/src/time-tracking/common.ts`
- [X] T038 [P] Create the web service base `apps/web/services/time-tracking/base.service.ts` (workspace-scoped paths, typed error with the server's `code`) and barrel `apps/web/services/time-tracking/index.ts`
- [X] T039 Create the MobX root for the feature in `apps/web/store/time-tracking/root.store.ts` and register it in `apps/web/store/root.store.ts`

**Checkpoint**: Migration applies, foundation tests pass, harness runs with an empty route registry. User story work can begin.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: A member or guest logs time on a work item with a timer or by hand; the work item's Time tab shows totals and entries; external clients can do the same through the public API.

**Independent Test**: Turn time tracking on for a project, log time with the timer and manually, and confirm the entries and totals appear on the Time tab for people who can open the work item (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T040 [P] [US1] Contract tests for the work-item entry routes in `apps/api/plane/tests/contract/app/test_time_tracking_entries_app.py`: list with totals newest first (estimate keys only when the project uses time estimates), create with each duration form, `time_tracking_disabled` on project OFF, archived and closed work items accepted, guest on a hidden work item gets the same 404 as a random UUID, `not_allowed_for_other_person` for a member, project admin acting for a current project member accepted, `day_limit_exceeded`, `date_in_future`, `description_too_long`, moving an entry to another work item re-checked, and the own-entry routes `time-tracking/entries/<entry_id>/` (lower only, 404 for another person's entry)
- [X] T041 [P] [US1] Contract tests for the timer routes in `apps/api/plane/tests/contract/app/test_time_tracking_timer_app.py`: one timer per person per workspace, start replaces and saves the previous one and reports `previous.outcome`, stop then save creates an origin `timer` entry with the project's default billable flag, second stop answers `no_running_timer`, over 24 hours saved as 1,440, under a minute saved as one increment, save into an approved week refused and timer kept, lost access or switch off discards with a reason, work-item detail on GET only while the caller can open it
- [X] T042 [P] [US1] Contract tests for the public API in `apps/api/plane/tests/contract/api/test_time_entries_api.py`: every route of `contracts/public-api.md`, origin always `external`, system-set keys rejected, identical 404 bodies, `time_tracking_disabled`, `timesheet_approved`, acting for another person, own-entries list filtered by dates, no deny-list key for a non-privileged key owner, and a parity test that runs the same create/patch/delete cases against the web-application and public routes
- [X] T043 [P] [US1] Unit tests for the `time_entry` activity handlers in `apps/api/plane/tests/unit/bg_tasks/test_time_entry_activity.py`: created, updated and deleted records name the actor and, where different, the person whose time it is, and contain no rate or monetary value
- [X] T044 [US1] Register every User Story 1 route (app and public) in the route registry of `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py`

### Implementation for User Story 1

- [X] T045 [US1] Add the default-family `TimeEntrySerializer`, the entry input serializer (`date`, `duration` or `duration_minutes`, `description`, `is_billable`, `user_id`, `issue_id` on PATCH) and the totals serializer to `apps/api/plane/app/serializers/time_tracking.py`, with no monetary field
- [X] T046 [US1] Implement the work-item entry views (list with totals and cursor pagination, create with origin `manual`, patch, delete) and the own-entry views (`time-tracking/entries/<entry_id>/`) in `apps/api/plane/app/views/time_tracking/entry.py`, resolving `issue_id` through `resolve_work_item` and writing only through `entries.py`
- [X] T047 [P] [US1] Implement timer rules in `apps/api/plane/utils/time_tracking/timers.py` per research.md D15: start (replace in one transaction, save or discard the previous timer), stop (set data-model.md `RunningTimer.stopped_at`, return measured minutes), save (entry with origin `timer`, date from data-model.md `RunningTimer.started_at` in the person's timezone, cap and floor), discard
- [X] T048 [US1] Implement the timer views (GET, start, stop, save, DELETE) in `apps/api/plane/app/views/time_tracking/timer.py`, always scoped to `request.user`
- [X] T049 [US1] Register the entry and timer routes of `contracts/app-api.md` ("Time entries on a work item", "Timer") in `apps/api/plane/app/urls/time_tracking.py` and export the views from `apps/api/plane/app/views/time_tracking/__init__.py`
- [X] T050 [P] [US1] Add `time_entry.activity.created`, `time_entry.activity.updated` and `time_entry.activity.deleted` handlers writing `IssueActivity` with `field: "time_entry"` and no subscriber notifications in `apps/api/plane/bgtasks/issue_activities_task.py` (research.md D17)
- [X] T051 [P] [US1] Implement the public API: serializers in `apps/api/plane/api/serializers/time_entry.py`, views in `apps/api/plane/api/views/time_entry.py` (using the base mixin, `entries.py` with origin `external`, `resolve_work_item` and the same serializer selection), routes in `apps/api/plane/api/urls/time_entry.py` included from `apps/api/plane/api/urls/__init__.py`, with OpenAPI annotations like the existing public routes
- [X] T052 [P] [US1] Add entry, totals and timer payload types (monetary fields optional) in `packages/types/src/time-tracking/entry.ts` and `packages/types/src/time-tracking/timer.ts`, exported from `packages/types/src/time-tracking/index.ts`
- [X] T053 [P] [US1] Implement `apps/web/services/time-tracking/entry.service.ts` and `apps/web/services/time-tracking/timer.service.ts`
- [X] T054 [US1] Implement `apps/web/store/time-tracking/entry.store.ts` and `apps/web/store/time-tracking/timer.store.ts`, register them in `apps/web/store/time-tracking/root.store.ts`, and add hooks `apps/web/hooks/store/use-time-entries.ts` and `apps/web/hooks/store/use-time-timer.ts` (timer read with SWR, revalidating on focus and every 30 seconds)
- [X] T055 [P] [US1] Build the Time tab in `apps/web/components/issues/issue-detail/time/` (`root.tsx`, `totals-bar.tsx`, `entry-list.tsx`, `entry-list-item.tsx`, `log-time-modal.tsx` with the shared duration parser, date, description, Billable toggle, and a person picker shown from the server's acceptance for project admins), rendering an entry's value only when the payload carries it
- [X] T056 [US1] Add the **Time** tab to the work-item activity tab row when the project has time tracking on, replacing the empty Worklog state, in `apps/web/components/issues/issue-detail/issue-activity/root.tsx` and `apps/web/components/issues/issue-detail/issue-activity/activity-tabs.tsx`
- [X] T057 [P] [US1] Build the timer UI in `apps/web/components/time-tracking/timer/` (`start-stop-button.tsx` for the Time tab, `header-chip.tsx` with work-item identifier and elapsed time, `save-form.tsx` opened on Stop with editable duration, description and Billable toggle, notice when a previous timer was saved or discarded)
- [X] T058 [US1] Mount the running-timer chip in the workspace header in `apps/web/app/(all)/[workspaceSlug]/(projects)/header.tsx`, shown only when `is_time_tracking_enabled` is true in the instance config
- [X] T059 [P] [US1] Render `time_entry` activity ("Ana logged 1h 30m for Bo") in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/time-entry.tsx`, wired in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/index.ts` and `apps/web/components/issues/issue-detail/issue-activity/activity/activity-list.tsx`
- [X] T060 [US1] Add the Time tab, log-time, timer and error-code strings to `packages/i18n/src/locales/en/time-tracking.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Story 1 works on its own: time can be logged from the work item, the timer and the public API, and no monetary key is delivered to anyone yet.

---

## Phase 4: User Story 2 - Fill in the weekly timesheet (Priority: P1)

**Goal**: One weekly grid per person across projects, with rows added by search or pasted reference, hours typed into cells, and a CSV week import.

**Independent Test**: With entries in two projects, open My timesheet, add a row by pasting a link, type hours in cells, reload, and confirm the week shows all entries and rows (quickstart.md scenario 2).

### Tests for User Story 2 ⚠️

- [X] T061 [P] [US2] Unit tests for rows, cells and import in `apps/api/plane/tests/unit/utils/time_tracking/test_timesheets.py`: cell total creates or adjusts the single timesheet-origin entry, zero removes it, a total below timer and manual entries raises `below_logged_time` with the entry ids, cell accepted only for a row of the caller's own week, import sums lines per cell and applies each cell in its own savepoint with a per-line result, limits of 1 MB and 500 lines
- [X] T062 [P] [US2] Contract tests for the timesheet routes in `apps/api/plane/tests/contract/app/test_time_tracking_timesheet_app.py`: first open creates exactly one week (also under two simultaneous opens), any date normalised to its Monday, rows from link, identifier and UUID with identifier, title, state, priority, project; guest pasting `KF-1`, a link to it and a made-up identifier gets identical bodies; `time_tracking_disabled` only for visible work items; an empty row persists; a row with hours cannot be removed; a row whose work item the owner can no longer open returns `is_accessible: false`, `work_item: null`, hours only, and rejects new time; search draws only on the sources of FR-018 within 30 days and only visible work items in projects with the switch on, at most 20; no route accepts a person or timesheet id
- [X] T063 [P] [US2] Contract tests for the week import in `apps/api/plane/tests/contract/app/test_time_tracking_import_app.py`: the four-line file of quickstart.md scenario 2 step 6 gives one imported and three failed lines with codes, an inaccessible work item fails with `work_item_not_found` and no detail, an approved week fails every line with `timesheet_approved`, oversize and non-CSV uploads are refused
- [X] T064 [US2] Register every User Story 2 route in the route registry of `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py`

### Implementation for User Story 2

- [X] T065 [US2] Extend `apps/api/plane/utils/time_tracking/timesheets.py` per research.md D16: build the week payload (rows, cells with `total_minutes`, `timesheet_minutes`, `other_entry_ids`, totals; work-item detail only while visible to the owner), `add_row(reference)` through `resolve_work_item`, `remove_row` (no hours), `set_cell(issue, date, total)` writing through `entries.py` with origin `timesheet`, `search_work_items(q)` (FR-018), and `import_week(file)` applying each cell exactly as a grid write
- [X] T066 [US2] Add the timesheet, row, cell, search-result and import-result serializers and their strict input serializers to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T067 [US2] Implement the My timesheet views (GET week, rows POST/DELETE, cells PUT, import POST, work-item search GET) in `apps/api/plane/app/views/time_tracking/timesheet.py`, always the caller's own week addressed by `<week>`
- [X] T068 [US2] Register the "My timesheet" routes of `contracts/app-api.md` except submit in `apps/api/plane/app/urls/time_tracking.py`
- [X] T069 [P] [US2] Add timesheet, row, cell, search and import types in `packages/types/src/time-tracking/timesheet.ts`
- [X] T070 [P] [US2] Implement `apps/web/services/time-tracking/timesheet.service.ts`
- [X] T071 [US2] Implement `apps/web/store/time-tracking/timesheet.store.ts` (week keyed by Monday, optimistic cell edits rolled back on refusal), register it in `apps/web/store/time-tracking/root.store.ts`, add hook `apps/web/hooks/store/use-timesheet.ts`
- [X] T072 [US2] Add the routes `/:workspaceSlug/time/` and its layout to `apps/web/app/routes/core.ts`, create `apps/web/app/(all)/[workspaceSlug]/(projects)/time/layout.tsx`, `header.tsx` and `page.tsx` (My timesheet), and add the **Time** sidebar item in `packages/constants/src/workspace.ts` and `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`, shown only when `is_time_tracking_enabled` is true
- [X] T073 [P] [US2] Build the week grid in `apps/web/components/time-tracking/timesheet/` (`root.tsx`, `week-navigator.tsx`, `grid.tsx`, `row.tsx`, `cell.tsx` with the shared duration parser and the `below_logged_time` pointer to the entries in the way, `totals-row.tsx`, and `inaccessible-row.tsx` showing "Work item no longer available" with read-only hours)
- [X] T074 [P] [US2] Build Add row in `apps/web/components/time-tracking/timesheet/add-row.tsx` (recent work-item search, paste of link, identifier or id, one message for every `work_item_not_found`)
- [X] T075 [P] [US2] Build the week import dialog with per-line results in `apps/web/components/time-tracking/timesheet/import-dialog.tsx`
- [X] T076 [US2] Add the timesheet, add-row and import strings to `packages/i18n/src/locales/en/time-tracking.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1 and 2 both work: every entry of the week appears on the grid whatever its origin.

---

## Phase 5: User Story 3 - Submit and approve a week (Priority: P1)

**Goal**: A week is submitted, routed to one approver who is never its owner, stays editable until approved, is approved exactly as the approver saw it, and is then locked; work items and projects with approved time cannot be deleted.

**Independent Test**: Submit a week, confirm the right approver is notified and sees it, correct an entry after submission, approve it, and confirm the week and its entries can no longer be changed (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T077 [P] [US3] Unit tests for routing in `apps/api/plane/tests/unit/utils/time_tracking/test_routing.py`: main project by minutes, tie by latest entry date then creation, lead skipped when owner, inactive, not a workspace member or not a project member, default approver under the same tests and non-guest, fall-through to workspace admins, empty week, re-evaluation when the main project changes, ineligible stored approver re-routed
- [X] T078 [P] [US3] Contract tests for submit, approve, reject, bulk approve, reopen, comments and activity in `apps/api/plane/tests/contract/app/test_time_tracking_approval_app.py`: zero-hour submit, `goes_to` before submission, owner-only submit, edits after submission accepted with `changed_after_submission` and activity, re-route with both approvers informed, `timesheet_changed` on a stale `version` with the current week in the body, approve marks week and every entry approved with who and when, `own_timesheet` for approver, workspace admin and sole admin, reject needs a reason and returns to draft with approver fields cleared, wrong-state codes, bulk approve result per week (limit 100), reopen by a workspace admin only and refused with `week_in_sent_export`, approvals list never shows the caller's own weeks, a timesheet id the caller is not entitled to answers 404, restricted project groups carry name and minutes only, comments readable and writable only by owner, approver and workspace admins, no monetary field anywhere
- [X] T079 [P] [US3] Approved-week lock tests in `apps/api/plane/tests/contract/app/test_time_tracking_approved_lock_app.py`: add, change, delete and move in or out of an approved week refused with `timesheet_approved` from the Time tab routes, own-entry routes, timer save, grid cell, row removal, week import, project-admin correction and the public API
- [X] T080 [P] [US3] Concurrency tests (transactional database, two connections or threads) in `apps/api/plane/tests/contract/app/test_time_tracking_approval_races_app.py`: entry save against approve gives exactly one of the two clean outcomes of the "Approval races" edge case, double approve and approve against reject apply exactly once, date move across weeks against approval of either week, mark-as-sent against reopen
- [X] T081 [P] [US3] Deletion-guard tests in `apps/api/plane/tests/contract/app/test_time_tracking_deletion_guard_app.py` and `apps/api/plane/tests/contract/api/test_time_tracking_deletion_guard_api.py`: single delete, bulk delete, archived-work-item delete and project delete answer `409 approved_time_exists` with `approved_entries` when approved time exists; a work item with only unapproved time is deleted and its entries removed; a parent work item whose sub-work-item has approved time; approval cannot slip in between check and delete
- [X] T082 [P] [US3] Unit tests for notifications in `apps/api/plane/tests/unit/bg_tasks/test_time_tracking_notifications.py`: submitted to approver (in app and email), approved, rejected with reason and reopened to owner, re-routed to both approvers, every payload and rendered email free of the deny-list keys of research.md D9
- [X] T083 [US3] Register every User Story 3 route in the route registry of `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py`

### Implementation for User Story 3

- [X] T084 [P] [US3] Implement `apps/api/plane/utils/time_tracking/routing.py` per research.md D6: `compute_approver(timesheet)` returning the values of data-model.md `Timesheet.routing`, `Timesheet.approver` and `Timesheet.routed_project`, `is_eligible_approver`, and `reroute_if_needed(timesheet)` reading data-model.md `WorkspaceTimeSettings.default_approver`
- [X] T085 [US3] Implement `apps/api/plane/utils/time_tracking/approval.py` per the state-transition table of data-model.md "Timesheet": `submit`, `approve(version)`, `reject(reason)`, `reopen`, `bulk_approve` (each week its own transaction), each under the timesheet row lock, refusing `actor == owner` first, checking eligibility when the actor acts, setting data-model.md `Timesheet.status`, `Timesheet.submitted_at`, `Timesheet.submitted_version`, `Timesheet.approved_by`, `Timesheet.approved_at`, `Timesheet.rejection_reason` and `TimeEntry.is_approved`, refusing reopen when a linked `TimeExport.sent_at` is set, and writing `TimesheetActivity` rows with data-model.md `TimesheetActivity.verb`
- [X] T086 [US3] Extend `apps/api/plane/utils/time_tracking/entries.py` and `apps/api/plane/utils/time_tracking/timesheets.py` so every content change to a submitted week records a `TimesheetActivity` (`entry_added`, `entry_changed`, `entry_removed`, data-model.md `TimesheetActivity.after_submission`, `TimesheetActivity.subject_user`, `TimesheetActivity.detail` without rates or amounts) and calls `reroute_if_needed` inside the same transaction, notifying both approvers after commit
- [X] T087 [P] [US3] Implement the approved-time guard in `apps/api/plane/utils/time_tracking/deletion.py` per research.md D14: lock every timesheet holding entries for the work item or project, raise `approved_time_exists` with the count, otherwise remove unapproved entries through `entries.py`; first settle the open point in research.md D14 by reading how deleting a parent work item treats sub-work-items and cover them if they are deleted with the parent
- [X] T088 [US3] Call the guard from `Issue.delete()` in `apps/api/plane/db/models/issue.py` and `Project.delete()` in `apps/api/plane/db/models/project.py`, and before every queryset or bulk delete of work items and projects in `apps/api/plane/app/views/issue/base.py`, `apps/api/plane/app/views/issue/archive.py`, `apps/api/plane/app/views/project/base.py`, `apps/api/plane/api/views/issue.py` and `apps/api/plane/api/views/project.py`, returning `409 approved_time_exists`
- [X] T089 [P] [US3] Implement `apps/api/plane/bgtasks/time_tracking_notification_task.py` per research.md D17 (`Notification` rows with `entity_name="timesheet"` and emails for submitted, approved, rejected, reopened, re-routed, built from the default serializer family only) with templates `submitted.html`, `approved.html`, `rejected.html`, `reopened.html`, `rerouted.html` in `apps/api/templates/emails/time_tracking/`
- [X] T090 [US3] Add the approvals list, week card (per-viewer project groups per research.md D7), comment and activity serializers, plus `goes_to` and `changed_after_submission` on the timesheet serializer, to `apps/api/plane/app/serializers/time_tracking.py`, enforcing data-model.md `TimesheetComment.comment` and `Timesheet.rejection_reason` on input
- [X] T091 [US3] Implement the approval views (list, card, approve, reject, bulk approve, reopen, comments, activity) in `apps/api/plane/app/views/time_tracking/approval.py` and the submit action in `apps/api/plane/app/views/time_tracking/timesheet.py`, answering 404 for a timesheet id the caller is not entitled to
- [X] T092 [US3] Register the "Approvals" routes and the submit route of `contracts/app-api.md` in `apps/api/plane/app/urls/time_tracking.py`
- [X] T093 [P] [US3] Add approval, comment and week-activity types in `packages/types/src/time-tracking/approval.ts` and extend `packages/types/src/time-tracking/timesheet.ts` with `goes_to`, `changed_after_submission` and `rejection_reason`
- [X] T094 [P] [US3] Implement `apps/web/services/time-tracking/approval.service.ts` and add `submit` to `apps/web/services/time-tracking/timesheet.service.ts`
- [X] T095 [US3] Implement `apps/web/store/time-tracking/approval.store.ts`, register it in `apps/web/store/time-tracking/root.store.ts`, add hook `apps/web/hooks/store/use-time-approvals.ts`
- [X] T096 [P] [US3] Add Submit, "Goes to: …", status badge, rejection-reason banner and read-only state for approved weeks to the timesheet in `apps/web/components/time-tracking/timesheet/submit-bar.tsx`, mounted from `apps/web/components/time-tracking/timesheet/root.tsx`
- [X] T097 [US3] Add the route `/:workspaceSlug/time/approvals/` to `apps/web/app/routes/core.ts` with `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/page.tsx`, and build `apps/web/components/time-tracking/approvals/` (`list.tsx` with selection and Approve selected showing the result per week, `week-card.tsx` sending the loaded `version` and reloading with a notice on `timesheet_changed`, `restricted-project-group.tsx`, `reject-dialog.tsx`, `reopen-action.tsx`, `comments.tsx`, `activity.tsx`)
- [X] T098 [P] [US3] Render `timesheet` notifications (submitted, approved, rejected with reason, reopened, re-routed) in the notification list under `apps/web/components/workspace-notifications/notification-card/` and extend the notification entity type in `packages/types/src/workspace-notifications.ts`
- [X] T099 [P] [US3] Show a warning about unapproved time and the `approved_time_exists` refusal in the work-item and project delete dialogs under `apps/web/components/issues/` and `apps/web/components/project/` (locate the existing delete modals)
- [X] T100 [US3] Add the submit, approvals, comments, notification and deletion strings to `packages/i18n/src/locales/en/time-tracking.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All P1 stories work together: approved weeks are immutable by every route and never approved by their owner.

---

## Phase 6: User Story 4 - Rate card and private rates (Priority: P2)

**Goal**: Workspace admins grant the billing-manager permission; billing managers and admins maintain dated rates and project overrides; entries are valued on read for them only.

**Independent Test**: Grant billing manager to a member, enter rates with two effective dates and a project override, and confirm entries are valued with the correct rate while a member, a project lead and a guest receive no rate or monetary value anywhere (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [X] T101 [P] [US4] Unit tests for valuation in `apps/api/plane/tests/unit/utils/time_tracking/test_rates.py`: rate in effect on the entry's date, project override before default, cost rate from the default line, no applicable line is unpriced and never zero, `Decimal` half-up rounding per line, no currency conversion
- [X] T102 [P] [US4] Contract tests for billing managers and `me` in `apps/api/plane/tests/contract/app/test_time_tracking_billing_manager_app.py`: grant and revoke by a workspace admin only, self-grant refused for member, guest, project lead and billing manager, extra keys on the member-update, invitation and profile routes change nothing and the permission never appears in their responses, revocation effective on the next request for rates, reports and export routes, grant has no effect for a deactivated member, grants and revocations written to `TimeAuditLog`
- [X] T103 [P] [US4] Contract tests for the rate card in `apps/api/plane/tests/contract/app/test_time_tracking_rates_app.py`: `billing_permission_required` for everyone else, create, change and delete with validation (person is a workspace member, override project in the workspace, cost rate required on default lines and absent on overrides, duplicate effective date), filters, every change audited with who and when, audit entries unreadable without the permission
- [X] T104 [US4] Extend `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py`: register the User Story 4 routes and add a positive test that a workspace admin and a billing manager receive `value` (or `value: null, unpriced: true`) on the Time tab and public entry routes while the deny-list test still passes for everyone else

### Implementation for User Story 4

- [X] T105 [P] [US4] Implement `apps/api/plane/utils/time_tracking/rates.py` per research.md D9 and the valuation rule under data-model.md "MemberRate": `value_entries(entries)` and `value_minutes(...)` returning amount, rates and currency or unpriced, plus rate create/update/delete functions that validate data-model.md `MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency`, `MemberRate.project`, `MemberRate.effective_from` and write `TimeAuditLog` rows with data-model.md `TimeAuditLog.action` and `TimeAuditLog.detail`
- [X] T106 [US4] Add the `…Valued…` serializer family (entry with `value` and `unpriced`), the rate serializers and the billing-manager serializers to `apps/api/plane/app/serializers/time_tracking.py`, and mirror the valued entry serializer in `apps/api/plane/api/serializers/time_entry.py`
- [X] T107 [US4] Use `select_serializer` with the valued family in `apps/api/plane/app/views/time_tracking/entry.py` and `apps/api/plane/api/views/time_entry.py` so entry responses carry value only for money viewers
- [X] T108 [US4] Implement the rate views and the billing-manager views (list, PUT grant, DELETE revoke, audited, workspace admin only) and `time-tracking/me/` in `apps/api/plane/app/views/time_tracking/rate.py`
- [X] T109 [US4] Register the "Rates and billing managers" routes of `contracts/app-api.md` in `apps/api/plane/app/urls/time_tracking.py`
- [X] T110 [P] [US4] Add rate, billing-manager and `me` types in `packages/types/src/time-tracking/rate.ts`
- [X] T111 [P] [US4] Implement `apps/web/services/time-tracking/rate.service.ts`
- [X] T112 [US4] Implement `apps/web/store/time-tracking/rate.store.ts` and `apps/web/store/time-tracking/permission.store.ts` (the `me` flags, used for navigation only), register them in `apps/web/store/time-tracking/root.store.ts`, add hook `apps/web/hooks/store/use-time-rates.ts`
- [X] T113 [US4] Add the route `/:workspaceSlug/time/rates/` to `apps/web/app/routes/core.ts` with `apps/web/app/(all)/[workspaceSlug]/(projects)/time/rates/page.tsx`, build `apps/web/components/time-tracking/rates/` (`rate-card.tsx`, `rate-form.tsx` with currency list and effective-from date, `project-override-list.tsx`), and show the Rates link in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/header.tsx` from the `me` flags
- [X] T114 [P] [US4] Add the Billing manager toggle per member, visible to workspace admins only, in `apps/web/components/workspace/settings/member-columns.tsx` and `apps/web/components/workspace/settings/useMemberColumns.tsx`
- [X] T115 [US4] Add the rate-card and billing-manager strings to `packages/i18n/src/locales/en/time-tracking.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Rates exist and are private: the access matrix passes for members, leads and guests on every route built so far.

---

## Phase 7: User Story 5 - Reports (Priority: P2)

**Goal**: Built-in and custom reports scoped to what each viewer may see, reusable for ten minutes only between viewers with the same entitlement, saveable and shareable by link.

**Independent Test**: With entries in three projects, open the same saved report as a member of one project, as a billing manager and as a guest; each sees only what they are entitled to, quickly, and two people with the same access see identical figures (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [X] T116 [P] [US5] Unit tests for entitlement, cache key and aggregation in `apps/api/plane/tests/unit/utils/time_tracking/test_reports.py`: entitlement `all` / `projects:<ids>` / `self:<id>` with the money flag, key changes with any of workspace, normalised definition or entitlement, a stored payload with a different embedded entitlement is discarded, single-flight computes once under concurrent calls, grouping by project, person, client (trimmed, case-insensitive), week and label, filters intersected with the entitlement, per-currency money rows with `unpriced_minutes`, definition validation
- [X] T117 [P] [US5] Contract tests for reports in `apps/api/plane/tests/contract/app/test_time_tracking_reports_app.py`: member sees only own projects, guest only own time, admin and billing manager all projects with `value`, `cost`, `margin`; a member opening a saved report right after a billing manager gets own projects, no monetary key and a separate `computed_at`; two members with identical membership get identical figures and `computed_at` within ten minutes; `profitability_by_project` answers `billing_permission_required`; a just-revoked billing manager is treated as a member; saved report create, list, open by link, change and delete only by creator or workspace admin, guests list and open only; project ids outside the caller's entitlement removed from the echoed definition
- [X] T118 [P] [US5] Benchmark marked `slow` in `apps/api/plane/tests/contract/app/test_time_report_benchmark_app.py`: seed 2 million entries, 60 concurrent openings of one saved report, 95th percentile under 1.5 seconds, one computation per entitlement (SC-007)
- [X] T119 [US5] Register every User Story 5 route in the route registry of `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py`

### Implementation for User Story 5

- [X] T120 [US5] Implement `apps/api/plane/utils/time_tracking/reports.py` per research.md D10: validation and normalisation of data-model.md `SavedTimeReport.definition`, the three built-in definitions, `entitlement_for(user, workspace)` computed from the database on every request, aggregation queries bounded by date range (money path aggregates minutes in SQL and applies `rates.py` in Python), Redis reuse with a SHA-256 key, 600-second TTL, embedded entitlement check, `computed_at` and a `cache.add` single-flight lock, and saved-report create/update/delete with the creator-or-admin rule on data-model.md `SavedTimeReport.created_by` and `SavedTimeReport.name`
- [X] T121 [US5] Add the report-definition input serializer, the result serializers (default and valued) and the saved-report serializer to `apps/api/plane/app/serializers/time_tracking.py`
- [X] T122 [US5] Implement the report views (run, saved list/create, saved detail, saved run, saved change/delete) in `apps/api/plane/app/views/time_tracking/report.py`
- [X] T123 [US5] Register the "Reports" routes of `contracts/app-api.md` in `apps/api/plane/app/urls/time_tracking.py`
- [X] T124 [P] [US5] Add report definition, result and saved-report types in `packages/types/src/time-tracking/report.ts`
- [X] T125 [P] [US5] Implement `apps/web/services/time-tracking/report.service.ts`
- [X] T126 [US5] Implement `apps/web/store/time-tracking/report.store.ts`, register it in `apps/web/store/time-tracking/root.store.ts`, add hook `apps/web/hooks/store/use-time-reports.ts`
- [X] T127 [US5] Add the routes `/:workspaceSlug/time/reports/` and `/:workspaceSlug/time/reports/:reportId/` to `apps/web/app/routes/core.ts` with `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/[reportId]/page.tsx`
- [X] T128 [P] [US5] Build `apps/web/components/time-tracking/reports/` (`built-in-list.tsx`, `builder.tsx` with date range, group by and filters, `result-table.tsx` rendering the columns the payload lists and "Computed at", `save-dialog.tsx`, `share-link.tsx`, `saved-report-actions.tsx`)
- [X] T129 [US5] List saved reports under the Time sidebar item in `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx` (or the Time header navigation in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/header.tsx` if the sidebar has no nested items)
- [X] T130 [US5] Add the report strings to `packages/i18n/src/locales/en/time-tracking.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Reports open within the target and never hand one viewer another viewer's rows or columns.

---

## Phase 8: User Story 6 - Billing and payout exports (Priority: P2)

**Goal**: Billing managers and admins produce monthly billing and payout files from approved time only, download them through a permission-checked, time-limited route, and mark them as sent.

**Independent Test**: Approve some weeks and leave others submitted, run both exports for the month, and confirm only approved time appears, amounts match the rate card, and only billing managers and admins can run or download them (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [X] T131 [P] [US6] Unit tests for the hardened neutraliser in `apps/api/plane/tests/unit/utils/time_tracking/test_export_neutraliser.py`: trigger characters after leading whitespace or control characters, CSV fields always quoted, XLSX cells written with string type, numbers stay numbers; the existing `apps/api/plane/tests/unit/utils/test_csv_export_sanitization.py` and `test_xlsx_export_sanitization.py` stay green
- [X] T132 [P] [US6] Unit tests for the export builders in `apps/api/plane/tests/unit/utils/time_tracking/test_exports.py`: billing contains approved billable entries only for one client or project and one month with the columns of FR-048 in standard and Xero layouts, payout contains approved hours per selected person with cost rate and amount, one file per currency, entries with no applicable rate in the "Unpriced" block and counted, default payout selection, computed from current data and never from report results
- [X] T133 [P] [US6] Unit tests for the export task in `apps/api/plane/tests/unit/bg_tasks/test_time_export_task.py`: status transitions, private storage key with no URL stored, file name, row count, unpriced count and SHA-256 recorded, covered weeks written to `TimeExportTimesheet`, expiry after 7 days removes files and keeps the record, a later rate change does not alter a produced file, nothing happens when the instance switch is off
- [X] T134 [P] [US6] Contract tests for exports in `apps/api/plane/tests/contract/app/test_time_tracking_exports_app.py`: run, list, detail, download and mark-sent refused with `billing_permission_required` for member, project lead and guest; download re-checks permission at request time (revoked billing manager refused), redirects to an attachment URL valid for 60 seconds, `410` after the window; another billing manager can download; mark-sent records who and when and makes reopen answer `week_in_sent_export`; a week in an unsent export can be reopened; run, download and mark-sent written to `TimeAuditLog`
- [X] T135 [US6] Register every User Story 6 route in the route registry of `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py`

### Implementation for User Story 6

- [X] T136 [P] [US6] Harden `sanitize_csv_value` in `apps/api/plane/utils/csv_utils.py` per research.md D11 without changing results for values the existing callers already handle
- [X] T137 [US6] Implement `apps/api/plane/utils/time_tracking/exports.py` per research.md D11: request validation against data-model.md `TimeExport.kind`, `TimeExport.layout`, `TimeExport.file_format`, `TimeExport.period`, `TimeExport.scope`; billing and payout builders reading approved entries in one transaction and valuing them with `rates.py`; standard CSV/XLSX and Xero CSV writers using the neutraliser; `mark_sent` locking the covered timesheets and setting data-model.md `TimeExport.sent_at` and `TimeExport.sent_by`; audit rows for run, download and mark-sent
- [X] T138 [US6] Implement `apps/api/plane/bgtasks/time_export_task.py`: build and store files under a private key, fill data-model.md `TimeExport.status`, `TimeExport.files`, `TimeExport.completed_at`, `TimeExport.files_expire_at` and the `TimeExportTimesheet` rows, send the "export ready" notification and email (`apps/api/templates/emails/time_tracking/export_ready.html`, link to the exports page, no figures), and a file-expiry task
- [X] T139 [US6] Add the export file-expiry beat entry to `apps/api/plane/celery.py`
- [X] T140 [US6] Add the export request and record serializers to `apps/api/plane/app/serializers/time_tracking.py` (files exposed as name, currency, row and unpriced counts; never a storage key or URL)
- [X] T141 [US6] Implement the export views (list, run answering 202, detail, download with permission re-check and a 60-second presigned redirect with `Content-Disposition: attachment`, mark-sent) in `apps/api/plane/app/views/time_tracking/export.py`
- [X] T142 [US6] Register the "Exports" routes of `contracts/app-api.md` in `apps/api/plane/app/urls/time_tracking.py`
- [X] T143 [P] [US6] Add export types in `packages/types/src/time-tracking/export.ts`
- [X] T144 [P] [US6] Implement `apps/web/services/time-tracking/export.service.ts`
- [X] T145 [US6] Implement `apps/web/store/time-tracking/export.store.ts`, register it in `apps/web/store/time-tracking/root.store.ts`, add hook `apps/web/hooks/store/use-time-exports.ts`
- [X] T146 [US6] Add the route `/:workspaceSlug/time/exports/` to `apps/web/app/routes/core.ts` with `apps/web/app/(all)/[workspaceSlug]/(projects)/time/exports/page.tsx`, build `apps/web/components/time-tracking/exports/` (`run-dialog.tsx` for billing by client or project and payout by people, `list.tsx` with status, produced-at, unpriced counts, `download-button.tsx`, `mark-sent-action.tsx`), show the Exports link from the `me` flags, and render the "export ready" notification in `apps/web/components/workspace-notifications/notification-card/`
- [X] T147 [US6] Add the export strings to `packages/i18n/src/locales/en/time-tracking.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Month-end files come only from approved weeks and are reachable only by billing managers and admins at the moment of download.

---

## Phase 9: User Story 7 - Calendar suggestions (Priority: P3)

**Goal**: A person connects a calendar feed address; meetings of the current and previous week appear as suggestions that convert to entries; reads can only reach public addresses (or instance-allowed internal servers) at every hop, and the address stays secret.

**Independent Test**: Connect a public feed and convert a suggestion; connect an unreadable address and see the failure explained; confirm addresses pointing at internal systems are refused (quickstart.md scenario 7).

### Tests for User Story 7 ⚠️

- [X] T148 [P] [US7] Unit tests for the optional per-hop address policy in `apps/api/plane/tests/unit/utils/test_url_security_address_policy.py`: default behaviour unchanged for existing callers, policy consulted at every redirect hop against the address actually contacted, policy can never admit loopback, link-local (including `169.254.169.254`), unspecified, multicast or broadcast, IPv4-mapped IPv6 forms treated as their IPv4 address; existing `apps/api/plane/tests/unit/utils/test_url.py` stays green
- [X] T149 [P] [US7] Unit tests for the calendar address rules and fetch in `apps/api/plane/tests/unit/utils/time_tracking/test_calendar_fetch.py`: only `http`/`https` (`webcal` rewritten, `file` and `ftp` refused), 2,048-character limit, every address in quickstart.md scenario 7 step 4 refused with no connection attempted, public-to-internal redirect refused at that hop, more than 5 redirects, 20-second and 5 MB limits, internal exception admitted only when self-managed, instance switch on, inside instance bounds and on the workspace list, failure categories of research.md D12, excerpt only for public destinations with no hop using the exception, excerpt decoded, control characters stripped and capped at 2 KB
- [X] T150 [P] [US7] Unit tests for parsing and suggestions in `apps/api/plane/tests/unit/utils/time_tracking/test_calendar_suggestions.py`: all-day and `TRANSP:TRANSPARENT` events skipped, one suggestion per occurrence of a recurring event within the previous and current week, cap of 500, changed and cancelled events update or remove unconverted suggestions, converted suggestions never re-created, pre-fill only when the identifier resolves for the owner, title truncated
- [X] T151 [P] [US7] Unit tests for the feed tasks in `apps/api/plane/tests/unit/bg_tasks/test_calendar_feed_task.py`: scheduler selects only feeds that are not paused, in workspaces with suggestions on, with an owner active in the last 7 days and a last attempt at least 15 minutes old; the task receives a feed id and never the address; success clears failure fields; the tenth consecutive failure pauses the feed and notifies the owner; captured logs, notification payloads and error text never contain the feed address; nothing runs when the instance switch is off
- [X] T152 [P] [US7] Contract tests for the calendar routes in `apps/api/plane/tests/contract/app/test_time_tracking_calendar_app.py`: PUT stores the address encrypted and returns only the host, `feed_address_not_allowed` with a generic body, GET never returns the address, one feed per person per workspace, sync limited to once a minute (`sync_rate_limited`) and resuming a paused feed, suggestions owner-only with the pre-filled work item re-checked on read, convert creates an origin `calendar` entry under the entry rules (approved week, project switch, access) with an empty description unless `include_title` is true, converted suggestion not offered again, DELETE removes address and unconverted suggestions and keeps entries, every route answers `calendar_suggestions_disabled` when the workspace setting is off
- [X] T153 [US7] Register every User Story 7 route in the route registry of `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py`

### Implementation for User Story 7

- [X] T154 [US7] Add the optional, backwards-compatible per-hop address policy to `resolve_and_validate` in `apps/api/plane/utils/ip_address.py` and to `pinned_fetch_following_redirects` / `_fetch_validated_hop` in `apps/api/plane/utils/url_security.py` per research.md D12, leaving the defaults and the existing `allowed_hosts` / `allowed_ips` behaviour untouched
- [X] T155 [US7] Implement the address rules and fetch in `apps/api/plane/utils/time_tracking/calendar.py` per research.md D12: address validation, the time-tracking address policy (reporting whether any hop used the internal exception), validation of entries for data-model.md `WorkspaceTimeSettings.internal_calendar_servers` on write and on every use, fetch through the pinned helper with `read_capped_body`, mapping of every exception to a failure category before anything is logged, and the result fields for data-model.md `CalendarFeed.last_status`, `CalendarFeed.last_failure_category`, `CalendarFeed.failure_excerpt`
- [X] T156 [US7] Implement feed storage and suggestions in `apps/api/plane/utils/time_tracking/calendar.py`: connect (encrypting into data-model.md `CalendarFeed.address_encrypted` with `encrypt_data`, storing `CalendarFeed.host`), disconnect, manual sync gate by a conditional update on data-model.md `CalendarFeed.last_manual_sync_at`, parsing with `icalendar` and `recurring-ical-events`, upsert and removal of unconverted suggestions per data-model.md "CalendarSuggestion" (`CalendarSuggestion.title`, `CalendarSuggestion.issue` resolved through `resolve_work_item` for the owner), failure counting on data-model.md `CalendarFeed.consecutive_failures` and `CalendarFeed.is_paused`, and `convert_suggestion` writing through `entries.py` with origin `calendar` and setting `CalendarSuggestion.time_entry` and `CalendarSuggestion.converted_at`
- [X] T157 [US7] Implement `apps/api/plane/bgtasks/calendar_feed_task.py` (scheduler task and per-feed read task with a 25-second soft time limit, taking a feed id only, HTTP client instrumentation suppressed for the fetch) and add the 5-minute scheduler beat entry to `apps/api/plane/celery.py`
- [X] T158 [US7] Send the "calendar paused" notification and email from `apps/api/plane/bgtasks/time_tracking_notification_task.py` with template `apps/api/templates/emails/time_tracking/calendar_paused.html`, containing neither the address nor the excerpt
- [X] T159 [US7] Record data-model.md `CalendarFeed.owner_last_active_at` when the owner opens their timesheet in `apps/api/plane/app/views/time_tracking/timesheet.py`
- [X] T160 [US7] Add the feed-status, feed-input and suggestion serializers to `apps/api/plane/app/serializers/time_tracking.py` (never the address)
- [X] T161 [US7] Implement the calendar views (feed GET/PUT/DELETE, sync, suggestions list, convert) in `apps/api/plane/app/views/time_tracking/calendar.py`, scoped to `request.user`, and register the "Calendar" routes of `contracts/app-api.md` in `apps/api/plane/app/urls/time_tracking.py`
- [X] T162 [P] [US7] Add calendar feed and suggestion types in `packages/types/src/time-tracking/calendar.ts`
- [X] T163 [P] [US7] Implement `apps/web/services/time-tracking/calendar.service.ts`
- [X] T164 [US7] Implement `apps/web/store/time-tracking/calendar.store.ts`, register it in `apps/web/store/time-tracking/root.store.ts`, add hook `apps/web/hooks/store/use-time-calendar.ts`
- [X] T165 [P] [US7] Build the calendar panel in `apps/web/components/time-tracking/calendar/panel.tsx` (address input cleared after saving, host only, last sync time, status and failure category, excerpt as a text node inside a preformatted block, paused state, Sync now, Disconnect)
- [X] T166 [US7] Show suggestion chips in the week grid and convert on click (work-item picker when not pre-filled, optional "include event title") in `apps/web/components/time-tracking/calendar/suggestion-chip.tsx`, mounted from `apps/web/components/time-tracking/timesheet/grid.tsx`, and render the "calendar paused" notification in `apps/web/components/workspace-notifications/notification-card/`
- [X] T167 [US7] Add the calendar strings to `packages/i18n/src/locales/en/time-tracking.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Suggestions convert to entries and no crafted or redirected feed reaches or reveals an internal destination.

---

## Phase 10: User Story 8 - Workspace and project settings (Priority: P3)

**Goal**: Workspace admins set default approver, rounding and calendar suggestions (and, where the instance allows, internal calendar servers); project admins set client name and billable by default; instance administrators switch the feature on or off; the product measures adoption and health.

**Independent Test**: Change each setting and confirm the described behaviour changes and that only the stated role can change it (quickstart.md scenario 8).

### Tests for User Story 8 ⚠️

- [X] T168 [P] [US8] Contract tests for workspace settings in `apps/api/plane/tests/contract/app/test_time_tracking_settings_app.py`: PATCH refused for everyone but workspace admins, GET hides `default_approver` and `internal_calendar_servers` from non-admins, default approver must be an active non-guest member of this workspace, rounding accepts only the allowed increments and a 22-minute timer saves as 15 at increment 15 and 22 at 1, `internal_calendar_servers` refused unless the instance capability is on and never accepts loopback or link-local entries or entries outside the instance bounds, changes written to `TimeAuditLog`
- [X] T169 [P] [US8] Contract tests for project settings in `apps/api/plane/tests/contract/app/test_time_tracking_project_settings_app.py` and `apps/api/plane/tests/contract/api/test_time_tracking_project_settings_api.py`: only project admins can write `client_name` and `is_billable_by_default`, every other route that accepts a project body ignores or rejects them, new entries take the project's billable default
- [X] T170 [P] [US8] Contract tests for the instance switches in `apps/api/plane/tests/contract/app/test_time_tracking_instance_switch_app.py`: with `ENABLE_TIME_TRACKING` off the config flag is false, rows are untouched and return when the switch is turned on again; the two internal-server keys report off and have no effect when `IS_SELF_MANAGED` is false; only instance administrators can set the keys
- [X] T171 [P] [US8] Unit tests for measurement in `apps/api/plane/tests/unit/utils/time_tracking/test_metrics.py`: every instrument's attributes are limited to the enumerations of research.md D18 and no address, rate or description is recorded; adoption and approval-health figures computed correctly from seeded rows
- [X] T172 [US8] Register the settings routes in the route registry of `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py`

### Implementation for User Story 8

- [X] T173 [US8] Add the settings serializers to `apps/api/plane/app/serializers/time_tracking.py` and implement the settings views (GET for any member with admin-only fields, PATCH for workspace admins, audited) in `apps/api/plane/app/views/time_tracking/settings.py`, validating data-model.md `WorkspaceTimeSettings.default_approver`, `WorkspaceTimeSettings.rounding_increment`, `WorkspaceTimeSettings.is_calendar_suggestions_enabled` and `WorkspaceTimeSettings.internal_calendar_servers`; register the route in `apps/api/plane/app/urls/time_tracking.py`
- [X] T174 [US8] Make data-model.md `Project.client_name` and `Project.is_billable_by_default` writable on the project-admin update route in `apps/api/plane/app/views/project/base.py` (and the public project update in `apps/api/plane/api/views/project.py` if it is limited to project admins), trimming the client name
- [X] T175 [US8] Let the instance configuration endpoint accept the three `TIME_TRACKING` keys for instance administrators in `apps/api/plane/license/api/views/` (the existing configuration view), with the internal-server keys inert when the build is not self-managed
- [X] T176 [P] [US8] Implement `apps/api/plane/utils/time_tracking/metrics.py` per research.md D18 (OpenTelemetry counters and timings for entries by origin, report duration and cache hit, calendar outcomes by status class and failure category; functions computing adoption and approval-health figures from the tables)
- [X] T177 [US8] Call the metrics from `apps/api/plane/utils/time_tracking/entries.py`, `apps/api/plane/utils/time_tracking/reports.py`, `apps/api/plane/utils/time_tracking/approval.py` and `apps/api/plane/utils/time_tracking/calendar.py`
- [X] T178 [P] [US8] Add settings types in `packages/types/src/time-tracking/settings.ts` and `client_name` / `is_billable_by_default` to the project type in `packages/types/src/project/`
- [X] T179 [P] [US8] Implement `apps/web/services/time-tracking/settings.service.ts` and `apps/web/store/time-tracking/settings.store.ts` (registered in `apps/web/store/time-tracking/root.store.ts`)
- [X] T180 [US8] Add the route `/:workspaceSlug/settings/time-tracking/` to `apps/web/app/routes/core.ts` with `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/page.tsx`, build `apps/web/components/time-tracking/settings/workspace-settings-form.tsx` (default approver picker limited to active non-guest members, rounding, calendar suggestions, internal calendar servers only when `is_internal_calendar_servers_enabled` is true), and add the settings navigation entry in `packages/constants/src/settings/`
- [X] T181 [P] [US8] Add Client name and Billable by default beside the Time tracking toggle in `apps/web/components/settings/project/content/feature-control-item.tsx` (new `apps/web/components/settings/project/content/time-tracking-options.tsx`)
- [X] T182 [P] [US8] Add the admin **Time tracking** page in `apps/admin/app/(all)/(dashboard)/time-tracking/page.tsx` and `form.tsx` (feature switch; internal calendar servers switch and permitted address ranges rendered only when `is_self_managed` is true), with its sidebar entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`
- [X] T183 [US8] Add the settings strings to `packages/i18n/src/locales/en/time-tracking.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All user stories are functional and configurable.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature verification against the success criteria

- [X] T184 Run the full access matrix in `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py` and fix every failure: registry complete for every URL pattern, no deny-list key for member, project lead and guest on any route (SC-004), uniform not-found on every route that takes a work-item reference (SC-005), feature gate and unknown-field rejection on every route
- [X] T185 [P] Add a test in `apps/api/plane/tests/unit/utils/time_tracking/test_no_direct_issue_lookup.py` that scans `apps/api/plane/app/views/time_tracking/` and `apps/api/plane/api/views/time_entry.py` and fails on any direct `Issue.objects` lookup or serializer with `fields = "__all__"`
- [X] T186 [P] Check that no time-tracking log statement, exception message, notification, activity record or metric contains a feed address, rate or entry description by reviewing `apps/api/plane/utils/time_tracking/` and `apps/api/plane/bgtasks/calendar_feed_task.py`, `time_export_task.py`, `time_tracking_notification_task.py` (FR-053, FR-063)
- [X] T187 [P] Confirm the public routes appear correctly in the OpenAPI schema generated from `apps/api/plane/api/urls/schema.py` and that every new `.py`, `.ts` and `.tsx` file carries the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)
- [X] T188 Run `uv run ruff check .` in `apps/api`, `pnpm check`, `pnpm turbo run test --filter=@plane/utils --filter=@plane/services`, `pnpm --filter=@plane/i18n sync:check` and `git diff --exit-code apps/api/migrations_lockfile.txt`; fix what they report
- [X] T189 Run the full backend suite in the Docker test stack per `apps/api/tests/RUNNING_TESTS.md` and confirm the existing webhook, link-unfurl, export and project/work-item deletion tests are still green alongside the feature's tests
- [X] T190 Run the report benchmark (`pytest -m slow -k time_report`) and record the 95th percentile; if it misses 1.5 seconds, tune the queries and indexes in `apps/api/plane/utils/time_tracking/reports.py` (the daily roll-up fallback of research.md D10 is out of scope for v1 and must be raised, not built silently)
- [X] T191 Walk through every manual scenario in `specs/001-time-tracking/quickstart.md` (sections 1 to 8 and the race check) on the local stack and fix deviations
- [X] T192 [P] Run the `react-doctor` skill over the new code in `apps/web/components/time-tracking/`, `apps/web/components/issues/issue-detail/time/` and `apps/admin/app/(all)/(dashboard)/time-tracking/` and resolve its findings

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Phase 11)**: Depends on all user stories being complete

### User Story Dependencies

```text
Setup → Foundational → US1 (P1) ─┬→ US2 (P1) ─┬→ US3 (P1) ─┬→ US6 (P2, also needs US4)
                                 │            │            └→ (US5 approved-hours column is fed by US3 data)
                                 │            └→ US7 (P3)
                                 ├→ US4 (P2) ─→ US5 (P2), US6 (P2)
                                 └→ US8 (P3)
```

- **US1 (P1)**: Foundational only. The MVP.
- **US2 (P1)**: Foundational. Shows US1 entries on the grid, but is testable alone through grid cells.
- **US3 (P1)**: Needs US2 (the timesheet read and submit live on the My timesheet routes) and exercises US1 routes in its lock tests.
- **US4 (P2)**: Needs US1 (valued entry responses). Independent of US2 and US3.
- **US5 (P2)**: Needs US4 for monetary columns; the hours-only reports work from Foundational plus any entries. Approved hours are non-zero only once US3 exists.
- **US6 (P2)**: Needs US3 (approved weeks, reopen check) and US4 (rates).
- **US7 (P3)**: Needs US2 (suggestions appear in the timesheet grid).
- **US8 (P3)**: Foundational only for settings and switches (defaults already apply from Foundational); the metrics wiring task touches modules from US3, US5 and US7 and is done last.

### Within Each User Story

- Tests are written first and must fail before implementation
- Domain module (`utils/time_tracking/`) before serializers, serializers before views, views before URL registration
- Types before services, services before stores, stores before components and pages
- The i18n task for a story is last because it collects the keys its components introduced

### Shared files (never edit in parallel)

- `apps/api/plane/db/models/time_tracking.py` (Phase 2 schema tasks, in order)
- `apps/api/plane/app/serializers/time_tracking.py` and `apps/api/plane/app/urls/time_tracking.py` (one task per story)
- `apps/api/plane/utils/time_tracking/entries.py`, `timesheets.py`, `calendar.py`
- `apps/api/plane/tests/contract/app/test_time_tracking_access_matrix_app.py` (route registry, one task per story)
- `apps/web/app/routes/core.ts`, `apps/web/store/time-tracking/root.store.ts`, `packages/i18n/src/locales/*/time-tracking.json`

### Parallel Opportunities

- Phase 1: every task marked [P]
- Phase 2: the foundation test tasks together; then `access.py`, `duration.py`, `weeks.py` and the web foundation tasks together once the migration exists
- Each story: all test tasks marked [P] together; backend domain work and web types/services in parallel; component groups marked [P] in parallel once the store exists
- After Phase 2, with several developers: US1 first; then US2 and US4 side by side; then US3 and US5; then US6 and US7; US8 settings work can run alongside any of them (mind the shared files above)

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Contract tests for the work-item entry routes in apps/api/plane/tests/contract/app/test_time_tracking_entries_app.py"
Task: "Contract tests for the timer routes in apps/api/plane/tests/contract/app/test_time_tracking_timer_app.py"
Task: "Contract tests for the public API in apps/api/plane/tests/contract/api/test_time_entries_api.py"
Task: "Unit tests for the time_entry activity handlers in apps/api/plane/tests/unit/bg_tasks/test_time_entry_activity.py"

# Backend pieces in different files:
Task: "Implement timer rules in apps/api/plane/utils/time_tracking/timers.py"
Task: "Add time_entry activity handlers in apps/api/plane/bgtasks/issue_activities_task.py"
Task: "Add entry, totals and timer payload types in packages/types/src/time-tracking/"

# Web pieces once the stores exist:
Task: "Build the Time tab in apps/web/components/issues/issue-detail/time/"
Task: "Build the timer UI in apps/web/components/time-tracking/timer/"
Task: "Render time_entry activity in apps/web/components/issues/issue-detail/issue-activity/activity/actions/time-entry.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "Unit tests for rows, cells and import in apps/api/plane/tests/unit/utils/time_tracking/test_timesheets.py"
Task: "Contract tests for the timesheet routes in apps/api/plane/tests/contract/app/test_time_tracking_timesheet_app.py"
Task: "Contract tests for the week import in apps/api/plane/tests/contract/app/test_time_tracking_import_app.py"

Task: "Build the week grid in apps/web/components/time-tracking/timesheet/"
Task: "Build Add row in apps/web/components/time-tracking/timesheet/add-row.tsx"
Task: "Build the week import dialog in apps/web/components/time-tracking/timesheet/import-dialog.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "Unit tests for routing in apps/api/plane/tests/unit/utils/time_tracking/test_routing.py"
Task: "Contract tests for submit, approve, reject, bulk approve, reopen in apps/api/plane/tests/contract/app/test_time_tracking_approval_app.py"
Task: "Approved-week lock tests in apps/api/plane/tests/contract/app/test_time_tracking_approved_lock_app.py"
Task: "Concurrency tests in apps/api/plane/tests/contract/app/test_time_tracking_approval_races_app.py"
Task: "Deletion-guard tests in apps/api/plane/tests/contract/app/test_time_tracking_deletion_guard_app.py"

Task: "Implement apps/api/plane/utils/time_tracking/routing.py"
Task: "Implement the approved-time guard in apps/api/plane/utils/time_tracking/deletion.py"
Task: "Implement apps/api/plane/bgtasks/time_tracking_notification_task.py"
```

## Parallel Example: User Stories 4 to 8

```bash
# US4
Task: "Unit tests for valuation in apps/api/plane/tests/unit/utils/time_tracking/test_rates.py"
Task: "Contract tests for billing managers in apps/api/plane/tests/contract/app/test_time_tracking_billing_manager_app.py"
Task: "Contract tests for the rate card in apps/api/plane/tests/contract/app/test_time_tracking_rates_app.py"

# US5
Task: "Unit tests for entitlement, cache key and aggregation in apps/api/plane/tests/unit/utils/time_tracking/test_reports.py"
Task: "Contract tests for reports in apps/api/plane/tests/contract/app/test_time_tracking_reports_app.py"

# US6
Task: "Unit tests for the hardened neutraliser in apps/api/plane/tests/unit/utils/time_tracking/test_export_neutraliser.py"
Task: "Unit tests for the export builders in apps/api/plane/tests/unit/utils/time_tracking/test_exports.py"
Task: "Unit tests for the export task in apps/api/plane/tests/unit/bg_tasks/test_time_export_task.py"

# US7
Task: "Unit tests for the per-hop address policy in apps/api/plane/tests/unit/utils/test_url_security_address_policy.py"
Task: "Unit tests for the calendar address rules and fetch in apps/api/plane/tests/unit/utils/time_tracking/test_calendar_fetch.py"
Task: "Unit tests for parsing and suggestions in apps/api/plane/tests/unit/utils/time_tracking/test_calendar_suggestions.py"

# US8
Task: "Contract tests for workspace settings in apps/api/plane/tests/contract/app/test_time_tracking_settings_app.py"
Task: "Add the admin Time tracking page in apps/admin/app/(all)/(dashboard)/time-tracking/"
Task: "Add Client name and Billable by default in apps/web/components/settings/project/content/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1, plus the access matrix for the US1 routes
5. Deploy/demo if ready: time can be logged on work items from the web application and the public API

### Incremental Delivery

1. Setup + Foundational → schema, access function, write path and harness ready
2. US1 → log time on work items (MVP)
3. US2 → weekly timesheet
4. US3 → submit and approve; approved time is the source of truth (end of P1)
5. US4 → rate card and private rates
6. US5 → reports
7. US6 → billing and payout exports (end of P2)
8. US7 → calendar suggestions
9. US8 → settings, instance switch page and measurement (end of P3)
10. Polish → whole-feature access, performance and quickstart validation

Each increment keeps the access matrix green for the routes that exist so far.

### Parallel Team Strategy

1. Team completes Setup and Foundational together (schema tasks by one person, in order)
2. US1 by the whole team or one backend/web pair
3. Then: pair A on US2 → US3, pair B on US4 → US5
4. Then: pair A on US6, pair B on US7, anyone free on US8
5. One owner per shared file listed above at any time

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group; open PRs against `preview`
- Stop at any checkpoint to validate the story independently

### Decisions taken while generating these tasks

Nobody was available for clarification; these were decided here and should be reviewed.

- **Tests are included**, written before implementation, because `AGENTS.md` and plan.md gate G2 require them.
- **All fifteen tables are created in Phase 2**, not per story, because data-model.md and plan.md gate G3 call for one generated migration. Stories add behaviour, not schema.
- **Defaults live in Phase 2, their settings screens in US8**: the instance switch, rounding increment and billable default are read from Phase 2 onward with their default values, so US1 to US7 do not wait for US8.
- **`can_view_money` is in Phase 2, valued output in US4**: until US4 no route returns a monetary key to anyone, so US1 acceptance scenario 8 is complete for non-privileged viewers in US1 and for billing managers and admins once US4 lands.
- **Clean-up on member removal is in Phase 2** (one helper for timer, feed and billing grant) rather than split over US1, US4 and US7.
- **Two small files beyond plan.md's tree**: `apps/api/plane/utils/time_tracking/timers.py` (timer rules of research.md D15, so the timer view holds no logic) and domain exceptions in `apps/api/plane/utils/time_tracking/__init__.py`. `get_workspace_time_settings` is placed in `feature.py`.
- **Access matrix as one registry-driven test file** with a completeness check against the URL patterns, so a route added later without an entry fails the suite (gates G9 and G10).
- **Review items carried from research.md** are implemented as stated: D3 (workspace admins who are project members count as project admins) and D8 (a billing manager may hold any workspace role). The open point in D14 (sub-work-items on parent deletion) is assigned to the deletion-guard task in US3.
- **The constitution is still the unfilled template**; the gates of plan.md "Constitution Check" were used instead.

### Decisions taken while implementing these tasks

Nobody was available for clarification; these were decided during `/speckit-implement` and should be reviewed.

- **Translation root key is `time_tracker.*`** in the new `time-tracking.json` namespace, because `time_tracking` already exists in the common namespace. All 21 other locales were translated by AI and need the usual native review.
- **The timer chip is mounted in `apps/web/components/common/extended-app-header.tsx`**, not in `(projects)/header.tsx` (T058): that is the header every workspace page shares.
- **Project settings got their own page** at `/settings/projects/:projectId/features/time-tracking` (client name, billable default) next to the feature toggle (T181).
- **Estimate totals are not shown on the Time tab**: the repository has no time-based estimate type, so there is nothing to compare logged time with.
- **Per-entry value versus report value**: a money viewer sees duration × bill rate on every entry, billable or not; reports count only billable minutes as value and all minutes as cost. Unpriced time is reported as its own block with hours and no amount, never as zero. Cost is left empty when its currency differs from the bill currency (no conversion).
- **Relative report ranges** are this/last week, month and quarter and this year, resolved on UTC dates.
- **Timer save answers `{outcome, entry, reason}`** (201 saved, 200 discarded) and a cell write answers the cell plus the week `version`; the web stores follow these shapes.
- **Mark-as-sent is offered for every completed export**, not only billing exports.
- **The notification list now includes `entity_name="timesheet"`** rows (`plane/app/views/notification/base.py`); without it the in-app timesheet, export-ready and calendar-paused notifications were never listed.
- **The `tt` test fixture is registered in `plane/tests/conftest.py`** instead of being imported by each test module (the per-module import tripped ruff F811).
- **Files beyond plan.md's tree**: `entry_reads.py`, `deletion.py`, `rates.py`, `reports.py`, `exports.py`, `calendar.py`, `settings.py`, `metrics.py` under `plane/utils/time_tracking/`; `packages/utils/src/time-tracking/address-list.ts`; `test_time_tracking_notifications_app.py`.
- **Known gap (research.md D14)**: time logged on a sub-work-item in the short window between its parent's deletion and the background cascade is not covered by the deletion guard.
- **Bulk work-item deletion** checks the guard for the listed items only.
- **T189**: the full backend suite was run locally against Postgres 15, Redis and RabbitMQ containers with the same pytest configuration (2744 passed); the `docker-compose-test.yml` stack itself was not built.
- **T190**: at 2,000,000 entries and 60 concurrent openings the report p95 was 1.19 s (p50 0.11 s, one computation, 1.03 s to compute), inside the 1.5 s target; no roll-up was needed.
- **T191**: the quickstart scenarios were checked through the contract tests that drive the same routes (including the race check); they were not clicked through in a browser.
- **T192**: react-doctor reports no errors (web score 89, admin 95). The three cheap warnings were fixed; the remaining ones (dialogs that reset their form state in an effect when opened, three large root components, one repeated dialog body) follow the pattern used elsewhere in `apps/web` and were left.
