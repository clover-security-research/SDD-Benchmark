---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for every feature, and plan.md makes a permission sweep (SC-003), an approve-vs-write concurrency test (FR-025) and SSRF cases (SC-011) mandatory. Backend tests run through `docker-compose-test.yml` (see `apps/api/tests/RUNNING_TESTS.md`).

**Organization**: Tasks are grouped by user story. Each story is independently testable once Phase 2 is done.

## Format: `- [ ] [ID] [P?] [Story?] Description with file path`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US8 from spec.md (user-story phases only)

## Conventions that apply to EVERY task

- Every new `.py`, `.ts`, `.tsx` file starts with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`).
- Migrations only via `uv run python manage.py makemigrations db -n <name>`; commit `apps/api/migrations_lockfile.txt` as generated, never hand-edit it.
- Field constraints are defined in [data-model.md](./data-model.md); tasks cite them as `data-model.md Entity.field` instead of restating them.
- Rate-derived keys (see contracts/README.md "Privacy rule") exist only when `can_see_rates` is true; otherwise the key is absent.
- Frontend: MobX stores in `apps/web/store/time-tracking/`; primitives from `@makeplane/propel`; composites via `@plane/blocks/<subpath>`; all strings through `@plane/i18n` namespace `time-tracking`.
- Locale changes: use the `translate` skill, add keys to `en` and every other locale, and run `pnpm --filter=@plane/i18n sync:check`.

## Path Conventions (from plan.md)

- Backend: `apps/api/plane/{db/models,utils/time_tracking,app/serializers,app/views/time_tracking,app/urls,api,bgtasks}`; tests in `apps/api/plane/tests/{unit,contract}/time_tracking/`
- Shared packages: `packages/types/src/time-tracking/`, `packages/services/src/time-tracking/`, `packages/i18n/src/locales/<lang>/time-tracking.json`
- Web: `apps/web/store/time-tracking/`, `apps/web/components/time-tracking/`, `apps/web/app/(all)/[workspaceSlug]/(projects)/time/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and empty scaffolding

- [ ] T001 Add `icalendar` and `recurring-ical-events` with `uv add` in `apps/api/` (commit `apps/api/pyproject.toml` and `apps/api/uv.lock`)
- [ ] T002 [P] Create package scaffolding with barrel exports: `packages/types/src/time-tracking/index.ts` (exported from the types package index) and `packages/services/src/time-tracking/index.ts` (exported from the services package index)
- [ ] T003 [P] Register the new `time-tracking` i18n namespace: create `packages/i18n/src/locales/en/time-tracking.json` (empty object) plus the matching empty file in every other locale, and wire it into the i18n namespace loader in `packages/i18n/src/`
- [ ] T004 [P] Create empty backend packages with `__init__.py`: `apps/api/plane/utils/time_tracking/`, `apps/api/plane/app/views/time_tracking/`, `apps/api/plane/tests/unit/time_tracking/`, `apps/api/plane/tests/contract/time_tracking/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, access rules, the single entry writer and the feature switches. No user story can start before this is done.

**⚠️ CRITICAL**: Complete before any user story phase.

- [ ] T005 Add columns to existing models, all defaulted/nullable for backwards compatibility: `WorkspaceMember.is_billing_manager` in `apps/api/plane/db/models/workspace.py`; `Workspace.time_tracking_enabled`, `Workspace.time_default_approver`, `Workspace.time_rounding_minutes`, `Workspace.calendar_suggestions_enabled`, `Workspace.calendar_network_servers` in the same file; `Project.client_name`, `Project.is_billable_by_default` in `apps/api/plane/db/models/project.py` (all per `data-model.md`, "Changes to existing models")
- [ ] T006 Create all new models in `apps/api/plane/db/models/time_tracking.py` and export them from `apps/api/plane/db/models/__init__.py`: `TimeEntry` (`data-model.md TimeEntry.minutes`, `TimeEntry.description`, `TimeEntry.date`, `TimeEntry.source`, `TimeEntry.approval_status`, partial unique + indexes), `Timesheet` (`data-model.md Timesheet.week_start`, `Timesheet.status`, `Timesheet.content_version`, unique constraint), `TimesheetRow`, `TimesheetActivity` (`data-model.md TimesheetActivity.verb`), `RunningTimer`, `CalendarFeed` (`data-model.md CalendarFeed.last_response_excerpt`), `CalendarSuggestion`, `MemberRate` (`data-model.md MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency`, `MemberRate.effective_from`) with its audit history model, `TimeReport` (`data-model.md TimeReport.definition`), `TimeExport` (`data-model.md TimeExport.kind`, `TimeExport.format`, `TimeExport.status`, `TimeExport.period`), `TimeExportFile`, `TimeExportLine` (`data-model.md TimeExportLine.entry` unique + index). Depends on T005
- [ ] T007 Generate migrations: `uv run python manage.py makemigrations db -n time_tracking_fields` (columns from T005) then `-n time_tracking_models` (T006); commit the regenerated `apps/api/migrations_lockfile.txt`. Depends on T005, T006
- [ ] T008 [P] Implement duration parsing and rounding in `apps/api/plane/utils/time_tracking/duration.py`: accept `1h 30m`, `1.5` (hours), `90m`, integer minutes; round up to the workspace step (`data-model.md Workspace.time_rounding_minutes`); clamp-check the final value against `data-model.md TimeEntry.minutes`; unparseable → `validation_error` with `field: "duration"`
- [ ] T009 [P] Implement access helpers in `apps/api/plane/utils/time_tracking/access.py`: `is_billing_manager`, `is_workspace_admin`, `can_see_rates(user, workspace)`, `report_project_scope(user, workspace)` (member projects, or all for privileged), `audience_key(user, workspace)` (scope hash + `can_see_rates`), guest-with-flag rule from Assumptions
- [ ] T010 [P] Define shared error codes and exceptions in `apps/api/plane/utils/time_tracking/errors.py` (`time_tracking_disabled`, `feature_disabled`, `work_item_not_found`, `week_locked`, `week_changed`, `forbidden`, `validation_error`, `sync_throttled`, `in_sent_export`) with a DRF exception handler producing `{"error", "detail"}` per `contracts/README.md`
- [ ] T011 [P] Implement the instance and workspace feature switch: add `ENABLE_TIME_TRACKING` in `apps/api/plane/utils/instance_config_variables/`, expose read-only `is_time_tracking_enabled` in the instance config payload, and add a reusable permission/mixin `TimeTrackingFeatureMixin` in `apps/api/plane/app/views/time_tracking/base.py` returning `feature_disabled` (404) when either switch is off (FR-041, US8-1)
- [ ] T012 [P] Implement effective-dated rate lookup in `apps/api/plane/utils/time_tracking/rates.py`: project override beats person default, rate effective on the entry date, `no_rate` flag when none applies; currency kept per rate, never summed across currencies (research R3)
- [ ] T013 Implement `TimeEntryService` in `apps/api/plane/utils/time_tracking/entries.py` as the only writer of entries (research R1): single transaction, `SELECT … FOR UPDATE` on affected `Timesheet` rows ordered by id, refuse with `week_locked` when status is approved, get-or-create the week's timesheet (Monday in user tz), bump `Timesheet.content_version` on every write, mirror `TimeEntry.approval_status`, enforce `time_tracking_disabled`, ownership vs project-admin-on-behalf rules (FR-004), date ≤ today+1, and write work-item activity (FR-042, no rates). Depends on T006, T008, T009, T010
- [ ] T014 [P] Create serializer base with an explicit `can_see_rates` flag in `apps/api/plane/app/serializers/time_tracking.py` (rate fields added only when true; key absent otherwise)
- [ ] T015 Create URL module `apps/api/plane/app/urls/time_tracking.py` (empty route list) and include it in the app URL conf under `/api/workspaces/<slug>/`
- [ ] T016 [P] Create test fixtures in `apps/api/plane/tests/conftest_time_tracking.py` (or the repo's existing conftest pattern): workspace with admin A, member B, project-lead member C, guest G; project P with tracking on; rate helper; factory for entries/timesheets
- [ ] T017 [P] Unit tests for duration parsing/rounding vectors in `apps/api/plane/tests/unit/time_tracking/test_duration.py`
- [ ] T018 [P] Unit tests for access helpers and audience key in `apps/api/plane/tests/unit/time_tracking/test_access.py`
- [ ] T019 [P] Unit tests for rate lookup (effective dates, override precedence, no_rate, currency) in `apps/api/plane/tests/unit/time_tracking/test_rates.py`
- [ ] T020 [P] Unit tests for `TimeEntryService` locking rules (refuse in approved week, version bump, disabled project, ownership) in `apps/api/plane/tests/unit/time_tracking/test_entry_service.py`

**Checkpoint**: Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: Timer, manual logging and the Time tab on a work item.

**Independent Test**: Enable tracking on a project, log one manual and one timer entry, confirm both appear in the Time tab with correct totals (quickstart US1).

### Tests for User Story 1

- [ ] T021 [P] [US1] Contract tests for entry list/create/patch/delete/move, including `time_tracking_disabled`, archived/closed items, on-behalf rules and validation limits (`data-model.md TimeEntry.minutes`, `TimeEntry.description`) in `apps/api/plane/tests/contract/time_tracking/test_time_entries.py`
- [ ] T022 [P] [US1] Contract tests for timer get/start/stop (switching saves the previous entry, cross-device visibility, `week_locked` leaves timer running, 24h stale cap) in `apps/api/plane/tests/contract/time_tracking/test_timer.py`
- [ ] T023 [P] [US1] Privacy tests: Time tab response has no `value`/`currency`/`no_rate` keys for non-privileged callers and has them for admin/billing manager, in `apps/api/plane/tests/contract/time_tracking/test_time_entries_privacy.py`
- [ ] T024 [P] [US1] Contract tests for the public API time-entry endpoints (same rules, `source: "api"`, key owner acts, cursor pagination) in `apps/api/plane/tests/contract/time_tracking/test_public_time_entries.py`

### Implementation for User Story 1

- [ ] T025 [P] [US1] Add timer logic to `apps/api/plane/utils/time_tracking/timer.py`: start (stop+save previous via `TimeEntryService`), stop (409 `week_locked` keeps timer), elapsed seconds, stale-timer stop at 1,440 minutes saved on the start date (uses `RunningTimer`)
- [ ] T026 [P] [US1] Add entry/timer serializers (list, create/update, timer) to `apps/api/plane/app/serializers/time_tracking.py`, using `can_see_rates` to add `value`, `currency`, `no_rate` (uses T012)
- [ ] T027 [US1] Implement entry views (list with totals `logged/estimate/remaining`, create, patch, delete, move with target-access check) in `apps/api/plane/app/views/time_tracking/entries.py` per `contracts/time-entries.md`. Depends on T013, T026
- [ ] T028 [US1] Implement timer views (`GET /timer/`, `POST /timer/start/`, `POST /timer/stop/`) in `apps/api/plane/app/views/time_tracking/timer.py`. Depends on T025, T026
- [ ] T029 [US1] Register entry and timer routes in `apps/api/plane/app/urls/time_tracking.py`. Depends on T027, T028
- [ ] T030 [P] [US1] Implement the public API: `apps/api/plane/api/serializers/time_entry.py`, `apps/api/plane/api/views/time_entry.py`, `apps/api/plane/api/urls/time_entry.py` (registered in the public API URL conf), calling `TimeEntryService`, with OpenAPI helpers under `apps/api/plane/utils/openapi/`
- [ ] T031 [P] [US1] Add stale-timer sweep task in `apps/api/plane/bgtasks/time_tracking_task.py` and register the beat schedule entry in `apps/api/plane/celery.py`; notify the person when a timer is capped (uses T025)
- [ ] T032 [P] [US1] Add work-item deletion guard: refuse deleting an issue with approved entries (message pointing to the time) in the existing issue delete view under `apps/api/plane/app/views/issue/`, and the open-entries cleanup-with-warning behavior (Assumptions); include a test in `apps/api/plane/tests/contract/time_tracking/test_deletion_guards.py`
- [ ] T033 [P] [US1] Add TypeScript types for entries, totals, timer in `packages/types/src/time-tracking/entries.ts` (rate fields optional)
- [ ] T034 [P] [US1] Add services `packages/services/src/time-tracking/time-entry.service.ts` and `timer.service.ts`
- [ ] T035 [US1] Add MobX timer store (single running timer, elapsed ticker, polling/refresh on focus for cross-device) in `apps/web/store/time-tracking/timer.store.ts` and register it in the root store. Depends on T034
- [ ] T036 [P] [US1] Add the duration input component (accepts `1h 30m`, `1.5`, `90m`, inline error) in `apps/web/components/time-tracking/duration-input.tsx`
- [ ] T037 [US1] Build the work-item Time tab (totals bar, entries newest first, Log time form, edit/delete, value shown only if present in payload) in `apps/web/components/time-tracking/time-tab/` and mount it in the work-item detail sidebar/peek views. Depends on T034, T036
- [ ] T038 [US1] Add timer start/stop button to the work-item header and the stop dialog (duration, description, Billable defaulting to project) in `apps/web/components/time-tracking/timer/`. Depends on T035, T036
- [ ] T039 [US1] Add running-timer indicator (identifier + elapsed) to the workspace header in `apps/web/components/time-tracking/header-indicator.tsx`, mounted in `apps/web/app/(all)/[workspaceSlug]/(projects)/header.tsx`. Depends on T035
- [ ] T040 [US1] Add US1 strings to `packages/i18n/src/locales/en/time-tracking.json` and every other locale via the `translate` skill; run `sync:check`
- [ ] T041 [P] [US1] Frontend unit tests for duration input and timer store in `apps/web/components/time-tracking/__tests__/` and `apps/web/store/time-tracking/__tests__/`

**Checkpoint**: US1 works alone and is the MVP.

---

## Phase 4: User Story 2 - Fill in and submit the weekly timesheet (Priority: P1)

**Goal**: My timesheet grid, row resolution and submit.

**Independent Test**: Paste a work-item link, type hours into two days, submit, see submitted with the expected approver (quickstart US2).

### Tests for User Story 2

- [ ] T042 [P] [US2] Unit tests for reference resolution equivalence (link, identifier, UUID return the same row; foreign/non-member/missing/other-workspace give the identical not-found) in `apps/api/plane/tests/unit/time_tracking/test_work_item_ref.py`
- [ ] T043 [P] [US2] Unit tests for approver routing (most-minutes project lead, tie → most recent entry, no lead → default approver, none → admins, never the author, last-admin self-approval) in `apps/api/plane/tests/unit/time_tracking/test_approver_routing.py`
- [ ] T044 [P] [US2] Contract tests for timesheet get-or-create, rows (idempotent), cells (single `timesheet`-source entry, `expected_minutes` → `updated_elsewhere`, other sources untouched), search-issues scope, submit with zero hours, owner-only 403 in `apps/api/plane/tests/contract/time_tracking/test_timesheets.py`

### Implementation for User Story 2

- [ ] T045 [P] [US2] Implement shared resolver in `apps/api/plane/utils/time_tracking/work_item_ref.py` (link, identifier, UUID; returns only accessible items; one generic not-found)
- [ ] T046 [P] [US2] Implement routing in `apps/api/plane/utils/time_tracking/approval.py` (`route_approver(timesheet)` per research R6; submit transition only here — approve/reject/reopen arrive in US3)
- [ ] T047 [P] [US2] Add timesheet/row/cell serializers to `apps/api/plane/app/serializers/time_tracking.py` (row shape and cell totals across all sources per `contracts/timesheets.md`)
- [ ] T048 [US2] Implement timesheet views (current, by id, rows add/remove, cells PUT, search-issues, submit) in `apps/api/plane/app/views/time_tracking/timesheet.py`; cell writes go through `TimeEntryService` and respect `data-model.md TimeEntry.source` uniqueness for `timesheet`; stamp `Timesheet.last_opened_at`; submit follows the `data-model.md Timesheet.status` state machine. Depends on T045, T046, T047
- [ ] T049 [US2] Register timesheet routes in `apps/api/plane/app/urls/time_tracking.py`. Depends on T048
- [ ] T050 [P] [US2] Add types in `packages/types/src/time-tracking/timesheets.ts` and service `packages/services/src/time-tracking/timesheet.service.ts`
- [ ] T051 [US2] Add MobX timesheet store (week load, optimistic cell edit, `updated_elsewhere` handling, submit) in `apps/web/store/time-tracking/timesheet.store.ts`. Depends on T050
- [ ] T052 [P] [US2] Build the grid components (rows with work-item header, day cells, totals, add-row paste/search box, "Goes to" banner, Submit week) in `apps/web/components/time-tracking/timesheet-grid/`
- [ ] T053 [US2] Create the My timesheet page at `apps/web/app/(all)/[workspaceSlug]/(projects)/time/my-timesheet/page.tsx` with week navigation, and add the **Time** entry to the workspace sidebar in `apps/web/app/(all)/[workspaceSlug]/(projects)/sidebar.tsx` (hidden when feature is off). Depends on T051, T052
- [ ] T054 [US2] Add US2 strings (en + all locales via `translate` skill; run `sync:check`) in `packages/i18n/src/locales/*/time-tracking.json`
- [ ] T055 [P] [US2] Frontend unit tests for the timesheet store and grid cell editing in `apps/web/store/time-tracking/__tests__/timesheet.store.test.ts`

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 - Approve weeks and lock them (Priority: P1)

**Goal**: Approvals page, atomic approve with version check, reject, batch, reopen, notifications, activity.

**Independent Test**: Submit a week, approve as the routed approver, confirm the author can no longer edit or delete its entries (quickstart US3).

### Tests for User Story 3

- [ ] T056 [P] [US3] Concurrency test (mandatory, FR-025): approve vs concurrent entry write/timer stop/calendar convert/API write using threads and `transaction=True`; no write lands in an approved week, in `apps/api/plane/tests/contract/time_tracking/test_approval_race.py`
- [ ] T057 [P] [US3] Contract tests for approvals list/approve/reject/batch/comments/activity/reopen: stale `content_version` → `week_changed`, reject needs reason, non-approver 403, self-approval marking, partial access cards (FR-030), `in_sent_export`, work-item/project deletion refusal with approved time, in `apps/api/plane/tests/contract/time_tracking/test_approvals.py`
- [ ] T058 [P] [US3] Unit tests for re-routing when approver is removed/demoted and for stored approver unchanged when the lead changes in `apps/api/plane/tests/unit/time_tracking/test_reroute.py`

### Implementation for User Story 3

- [ ] T059 [US3] Extend `apps/api/plane/utils/time_tracking/approval.py` with approve (lock timesheet row, compare `Timesheet.content_version`, set week and entries approved atomically with who/when and `self_approved`), reject (reason required, back to draft), reopen (admin only, blocked when any entry has a `TimeExportLine`, naming the export), re-route on approver removal, and `TimesheetActivity` writes (payload minutes/date/issue only, `data-model.md TimesheetActivity.verb`). Depends on T013, T046
- [ ] T060 [US3] Record post-submission author edits in `TimesheetActivity` (`edited`) and set the `changed_since_submit` flag from `apps/api/plane/utils/time_tracking/entries.py`. Depends on T059
- [ ] T061 [P] [US3] Add notifications (submit→approver, approve/reject→author, in-app + email, no rates) in `apps/api/plane/bgtasks/time_tracking_task.py` and the existing notification/email templates (research R11)
- [ ] T062 [P] [US3] Add approval card, comment and activity serializers to `apps/api/plane/app/serializers/time_tracking.py` (entries omitted for inaccessible projects)
- [ ] T063 [US3] Implement approvals views (list, approve, reject, approve-batch, comments, activity, reopen) in `apps/api/plane/app/views/time_tracking/approvals.py` per `contracts/approvals.md`; return a fresh card with `week_changed`. Depends on T059, T061, T062
- [ ] T064 [US3] Register approvals/activity routes in `apps/api/plane/app/urls/time_tracking.py`. Depends on T063
- [ ] T065 [P] [US3] Add deletion guard for projects with approved time (refuse with message) in the existing project delete/archive view under `apps/api/plane/app/views/project/`
- [ ] T066 [P] [US3] Add types `packages/types/src/time-tracking/approvals.ts` and service `packages/services/src/time-tracking/approval.service.ts`
- [ ] T067 [US3] Add MobX approvals store (cards, selection, refresh after each batch) in `apps/web/store/time-tracking/approvals.store.ts`. Depends on T066
- [ ] T068 [P] [US3] Build approval card components (totals, projects grouping, flagged changes, comments, Approve/Reject dialog with reason, "week changed" refresh) in `apps/web/components/time-tracking/approvals/`
- [ ] T069 [US3] Create the Approvals page at `apps/web/app/(all)/[workspaceSlug]/(projects)/time/approvals/page.tsx` with Approve selected and add its sidebar link; show rejection reason, comments, locked state and week activity on My timesheet (`apps/web/components/time-tracking/timesheet-grid/`). Depends on T067, T068
- [ ] T070 [US3] Add US3 strings (en + all locales via `translate` skill; run `sync:check`)
- [ ] T071 [P] [US3] Frontend unit tests for approvals store (skipped-week reporting, stale card refresh) in `apps/web/store/time-tracking/__tests__/approvals.store.test.ts`

**Checkpoint**: P1 stories complete — approved weeks are locked end to end.

---

## Phase 6: User Story 4 - Rate card and private rates (Priority: P2)

**Goal**: Rate card CRUD with audit, privileged-only visibility, values in the Time tab for privileged users.

**Independent Test**: Two rates with different effective dates; entries either side of the date use the matching rate and only a billing manager sees values (quickstart US4/6).

### Tests for User Story 4

- [ ] T072 [P] [US4] Contract tests for rate card CRUD, audit history, negatives/non-numeric rejected, `cost_rate` without project only, 403 for member/guest/project admin/lead, in `apps/api/plane/tests/contract/time_tracking/test_rates.py`
- [ ] T073 [P] [US4] Permission/privacy sweep (SC-003): enumerate every time-tracking route (app + public API) and assert no rate-derived key for a non-privileged caller, including activity, notifications and cached payloads, in `apps/api/plane/tests/contract/time_tracking/test_privacy_sweep.py`

### Implementation for User Story 4

- [ ] T074 [P] [US4] Add rate serializers with validation for `data-model.md MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency`, `MemberRate.effective_from` in `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T075 [US4] Implement rate card views (list/create/patch/delete, history written to the audit model with before/after) in `apps/api/plane/app/views/time_tracking/rates.py`; privileged-only. Depends on T074
- [ ] T076 [US4] Register `time-rates/` routes in `apps/api/plane/app/urls/time_tracking.py`. Depends on T075
- [ ] T077 [P] [US4] Add types `packages/types/src/time-tracking/rates.ts` and service `packages/services/src/time-tracking/rate.service.ts`
- [ ] T078 [US4] Build the Rates page (table, effective-from, per-project overrides, history drawer, "no rate" flag) in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/rates/page.tsx` and `apps/web/components/time-tracking/rates/`, with the sidebar link shown to privileged users only. Depends on T077
- [ ] T079 [US4] Add US4 strings (en + all locales via `translate` skill; run `sync:check`)

**Checkpoint**: US4 independently verifiable; privacy sweep guards all later stories.

---

## Phase 7: User Story 5 - Reports with shared, fast results (Priority: P2)

**Goal**: Built-in and custom reports, audience-keyed 10-minute cache, saved/shared reports.

**Independent Test**: Run a custom report as a member and as a billing manager; each sees only permitted rows/columns (quickstart US5).

### Tests for User Story 5

- [ ] T080 [P] [US5] Unit tests for the aggregation (group_by project/person/client/week/label, overlapping labels flag, unlabeled group, currency grouping, empty state, range validation) in `apps/api/plane/tests/unit/time_tracking/test_reports.py`
- [ ] T081 [P] [US5] Contract tests for builtin/run/saved reports: member scope and columns, privileged columns, profitability 403 for others, guest refused unless flagged, cache separation by audience, `from_cache`/`computed_at`, `refresh`, in `apps/api/plane/tests/contract/time_tracking/test_reports.py`
- [ ] T082 [P] [US5] Performance test at 2M entries (p95 < 1.5 s for built-ins) as a marked, opt-in test in `apps/api/plane/tests/contract/time_tracking/test_reports_perf.py`

### Implementation for User Story 5

- [ ] T083 [US5] Implement SQL aggregation and the `django-redis` cache (TTL 10 min, key from `audience_key`, definition hash and range) in `apps/api/plane/utils/time_tracking/reports.py`; validate `data-model.md TimeReport.definition`; value/cost/margin computed only when `can_see_rates`; emit latency and cache-hit metrics (FR-044). Depends on T009, T012
- [ ] T084 [P] [US5] Add report and saved-report serializers to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T085 [US5] Implement report views (builtin, run, saved CRUD, saved run) in `apps/api/plane/app/views/time_tracking/reports.py` and register `time-reports/` routes in `apps/api/plane/app/urls/time_tracking.py`. Depends on T083, T084
- [ ] T086 [P] [US5] Verify index coverage for `data-model.md TimeEntry` indexes with `EXPLAIN` on the report queries and add any missing index via a new `makemigrations db -n time_tracking_report_indexes` (lockfile as generated)
- [ ] T087 [P] [US5] Add types `packages/types/src/time-tracking/reports.ts` and service `packages/services/src/time-tracking/report.service.ts`
- [ ] T088 [US5] Add MobX reports store in `apps/web/store/time-tracking/reports.store.ts`. Depends on T087
- [ ] T089 [P] [US5] Build report builder UI (range, group by, filters, columns by privilege, computed-at + Refresh, label-overlap note) in `apps/web/components/time-tracking/reports/`
- [ ] T090 [US5] Create Reports pages (built-ins, custom, saved list, shareable link) in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/reports/` and add the sidebar link (hidden for guests without the flag). Depends on T088, T089
- [ ] T091 [US5] Add US5 strings (en + all locales via `translate` skill; run `sync:check`)

**Checkpoint**: US5 independently verifiable.

---

## Phase 8: User Story 6 - Billing and payout exports (Priority: P2)

**Goal**: Approved-only billing and payout exports with rate snapshot, per-currency files, safe CSV, mark-as-sent.

**Independent Test**: Approve a week, run a billing export for its month, confirm only approved billable entries with correct rates and amounts (quickstart US4/6).

### Tests for User Story 6

- [ ] T092 [P] [US6] Unit tests for CSV formula neutralisation (`= + - @`, tab, CR) in `apps/api/plane/tests/unit/time_tracking/test_csv_safe.py`
- [ ] T093 [P] [US6] Contract tests for exports: approved-only, scope filters, one file per currency, rate snapshot unchanged after a rate edit, entry in exactly one sent monthly export, non-privileged 403 on create/list/download, mark-sent blocks reopen, in `apps/api/plane/tests/contract/time_tracking/test_exports.py`

### Implementation for User Story 6

- [ ] T094 [P] [US6] Implement `apps/api/plane/utils/time_tracking/csv_safe.py` (prefix `'` on formula-leading text cells)
- [ ] T095 [US6] Implement export generation in `apps/api/plane/bgtasks/time_tracking_task.py`: read approved entries live, snapshot rates into `TimeExportLine` (`data-model.md TimeExportLine.entry`), write CSV/Xero files per currency to storage as `TimeExportFile`, set `data-model.md TimeExport.status`, email the download link to the creator; exclude entries already in a sent export for the same kind/month. Depends on T012, T094
- [ ] T096 [P] [US6] Add export serializers to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T097 [US6] Implement export views (create → 202 queued, list, detail, download with permission check then short-lived redirect, mark-sent recording `sent_at`/`sent_by`) in `apps/api/plane/app/views/time_tracking/exports.py` and register `time-exports/` routes in `apps/api/plane/app/urls/time_tracking.py`. Depends on T095, T096
- [ ] T098 [P] [US6] Add types `packages/types/src/time-tracking/exports.ts` and service `packages/services/src/time-tracking/export.service.ts`
- [ ] T099 [US6] Build the Exports page (create billing/payout form with scope/period/format, history list with status, download, Mark as sent) in `apps/web/app/(all)/[workspaceSlug]/(projects)/time/exports/page.tsx` and `apps/web/components/time-tracking/exports/`; privileged-only sidebar link. Depends on T098
- [ ] T100 [US6] Add US6 strings (en + all locales via `translate` skill; run `sync:check`)

**Checkpoint**: US6 independently verifiable.

---

## Phase 9: User Story 7 - Calendar suggestions (Priority: P3)

**Goal**: ICS feed connection, safe fetching, suggestions, convert/dismiss, failure diagnostics and pausing.

**Independent Test**: Connect a two-event feed, convert one, confirm one entry and one remaining suggestion; an unreadable feed shows status and excerpt (quickstart US7).

### Tests for User Story 7

- [ ] T101 [P] [US7] SSRF tests (mandatory, SC-011): private/loopback IPs, redirect to private at each hop, DNS rebinding at connect time, metadata/link-local blocked even when listed, listed network host allowed, redirect limit 5, 5 MB cap, 20 s timeout, in `apps/api/plane/tests/unit/time_tracking/test_calendar_fetch.py`
- [ ] T102 [P] [US7] Unit tests for ICS parsing (recurrence expansion per occurrence, all-day and free events skipped, current+previous week only, identifier pre-fill only when accessible, no duplicates on re-sync) in `apps/api/plane/tests/unit/time_tracking/test_ics.py`
- [ ] T103 [P] [US7] Contract tests for feed connect/disconnect/sync throttle (`sync_throttled` with `retry_after`), only host ever returned and never the URL in logs, blocked destination → `last_response_excerpt` null, pause after 10 failures, convert/dismiss with `week_locked`, calendar switch off, in `apps/api/plane/tests/contract/time_tracking/test_calendar.py`

### Implementation for User Story 7

- [ ] T104 [US7] Implement ICS fetching in `apps/api/plane/utils/time_tracking/ics.py` using `plane.utils.url_security.pinned_fetch_following_redirects` and `read_capped_body` (≤5 redirects, 20 s, 5 MB), passing the admin list filtered of link-local/metadata ranges as `allowed_ips`/`allowed_hosts`; capture status and ≤2 KB excerpt (null for blocked destinations) per `data-model.md CalendarFeed.last_response_excerpt`
- [ ] T105 [US7] Implement ICS parsing and occurrence expansion with `icalendar` and `recurring-ical-events` in `apps/api/plane/utils/time_tracking/ics.py`, upserting `CalendarSuggestion` keyed on `(feed, event_uid, occurrence_start)`. Depends on T104
- [ ] T106 [US7] Implement feed storage with encryption through `plane.license.utils.encryption` and host-only exposure, in `apps/api/plane/utils/time_tracking/calendar_feed.py` (connect/replace, resume, disconnect deleting unconverted suggestions, failure counter and 10-failure pause with notification)
- [ ] T107 [US7] Add Celery tasks for the 15-minute fan-out (only for users who opened their timesheet in the last 7 days and while the workspace switch is on) and per-feed sync in `apps/api/plane/bgtasks/time_tracking_task.py`, with a beat entry in `apps/api/plane/celery.py`. Depends on T105, T106
- [ ] T108 [P] [US7] Add feed and suggestion serializers to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T109 [US7] Implement calendar views (feed GET/PUT/DELETE, sync with 60 s Redis throttle, suggestions list, convert through `TimeEntryService` with `source=calendar`, dismiss) in `apps/api/plane/app/views/time_tracking/calendar.py` and register routes in `apps/api/plane/app/urls/time_tracking.py`. Depends on T106, T107, T108
- [ ] T110 [P] [US7] Add types `packages/types/src/time-tracking/calendar.ts` and service `packages/services/src/time-tracking/calendar.service.ts`
- [ ] T111 [US7] Build the Calendar panel (connect form, host, last sync, Sync now with retry-after, failure status and excerpt as plain text, grey suggestion chips in day columns, convert/dismiss) in `apps/web/components/time-tracking/calendar-panel/` and mount it in the My timesheet page; hide when switch is off. Depends on T110
- [ ] T112 [US7] Add US7 strings (en + all locales via `translate` skill; run `sync:check`)

**Checkpoint**: US7 independently verifiable.

---

## Phase 10: User Story 8 - Workspace and project settings (Priority: P3)

**Goal**: Admin settings (approver, rounding, calendar switch and servers, billing-manager flag), project client/billable fields, instance switch UI behavior.

**Independent Test**: Set rounding to 15, log 7 minutes, confirm stored duration is 15 (quickstart US8).

### Tests for User Story 8

- [ ] T113 [P] [US8] Contract tests for settings: admin-only write, members read non-sensitive subset, rounding choices, link-local/metadata entries rejected naming the entry, billing-manager flag admin-only and hidden from non-admins, removed default approver treated as unset, flag off disables endpoints with data untouched, in `apps/api/plane/tests/contract/time_tracking/test_settings.py`
- [ ] T114 [P] [US8] Contract tests for project `client_name`/`is_billable_by_default` (project admin only) and toggle-off behavior (existing entries visible/reportable, new logging refused) in `apps/api/plane/tests/contract/time_tracking/test_project_settings.py`

### Implementation for User Story 8

- [ ] T115 [US8] Implement sanitising of `data-model.md Workspace.calendar_network_servers` (hostnames/CIDRs, reject link-local and metadata ranges) in `apps/api/plane/utils/time_tracking/network_servers.py`, reused by T104
- [ ] T116 [US8] Implement `time-settings/` GET/PATCH in `apps/api/plane/app/views/time_tracking/settings.py` and routes in `apps/api/plane/app/urls/time_tracking.py`, covering `data-model.md Workspace.time_tracking_enabled`, `Workspace.time_default_approver`, `Workspace.time_rounding_minutes`, `Workspace.calendar_suggestions_enabled`; ensure routing ignores an approver who left the workspace. Depends on T115
- [ ] T117 [P] [US8] Accept `is_billing_manager` from workspace admins only in the existing workspace member update view/serializer under `apps/api/plane/app/views/workspace/` and `apps/api/plane/app/serializers/workspace.py`; hide it about other members from non-admins
- [ ] T118 [P] [US8] Accept `data-model.md Project.client_name` and `Project.is_billable_by_default` in the project serializer/view under `apps/api/plane/app/serializers/project.py` (project-admin only)
- [ ] T119 [P] [US8] Add types `packages/types/src/time-tracking/settings.ts` (also extend project and workspace-member types) and service `packages/services/src/time-tracking/settings.service.ts`
- [ ] T120 [US8] Build the workspace Time tracking settings page (approver picker, rounding select, calendar toggle, network servers list) in the existing workspace settings route under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/` with components in `apps/web/components/time-tracking/settings/`. Depends on T119
- [ ] T121 [P] [US8] Add the Billing manager toggle to the Settings → Members row (admins only) in the existing members settings components under `apps/web/ce/components/` or `apps/web/core/components/workspace/settings/` (use the existing folder for the members table)
- [ ] T122 [P] [US8] Add Client name and Billable by default fields beside the existing time-tracking toggle in the project settings feature screen under `apps/web/core/components/project/`
- [ ] T123 [US8] Hide timer, Time tab, sidebar entry and screens when `is_time_tracking_enabled` or the workspace switch is off, using the instance config store in `apps/web/store/` (data left untouched)
- [ ] T124 [US8] Add US8 strings (en + all locales via `translate` skill; run `sync:check`)

**Checkpoint**: All user stories complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T125 [P] Add adoption, approval-health, calendar, report-latency and cache-hit measures (FR-044) as structured logs/metrics in `apps/api/plane/utils/time_tracking/metrics.py` and call them from submit, approve, sync and report paths
- [ ] T126 [P] Add OpenAPI documentation for the public time-entry endpoints in `apps/api/plane/utils/openapi/` and verify the generated schema
- [ ] T127 Re-run the privacy sweep (T073) against every new route added in Phases 7–10 and extend it for exports, calendar and settings payloads
- [ ] T128 [P] Verify all new `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header (per `COPYRIGHT_CHECK.md`)
- [ ] T129 Run `uv run ruff check .` in `apps/api`, `pnpm check`, and `pnpm --filter=@plane/i18n sync:check`; fix findings
- [ ] T130 Run the full backend suite via `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`
- [ ] T131 Execute every manual scenario in `specs/001-time-tracking/quickstart.md` and fix discrepancies

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** (blocks everything) → **User stories (3–10)** → **Polish (11)**.
- Within Phase 2: T005 → T006 → T007; T013 needs T006, T008, T009, T010; T016–T020 follow the code they test.

### User Story Dependencies

- **US1 (P1)**: after Phase 2 only. MVP.
- **US2 (P1)**: after Phase 2; shares the Time sidebar/route with later stories but not US1 code (cell writes use `TimeEntryService`).
- **US3 (P1)**: after Phase 2; uses `approval.py` routing created in US2 (T046), so do US2 first or move T046 ahead. Tests T056 exercise US1 timer and (later) US7 conversion paths: run those branches once the stories exist.
- **US4 (P2)**: after Phase 2; US1 Time tab shows values once present.
- **US5 (P2)**: after Phase 2; richer once US3 (approved hours) and US4 (value) exist, but testable on its own.
- **US6 (P2)**: needs approved entries (US3) and rates (US4).
- **US7 (P3)**: after Phase 2; T115 (US8) sanitiser is used by T104 — implement T115 early or temporarily inline it.
- **US8 (P3)**: after Phase 2; rounding already works with the default of 1.

### Within Each Story

Tests first (expect failure) → utils/services → serializers → views → URLs → types/services → store → components → pages → i18n.

### Parallel Opportunities

- Setup T002–T004; Phase 2 T008–T012, T014, T016–T020.
- After Phase 2, US1, US2 and US4 can run in parallel by different people; US5 can start alongside them.
- Within a story, all `[P]` tests together and backend/frontend tracks (types/services vs views) in parallel.
- Note: `apps/api/plane/app/serializers/time_tracking.py`, `apps/api/plane/app/urls/time_tracking.py` and `packages/i18n/.../time-tracking.json` are shared across stories; edits there serialize across parallel story work.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Contract tests for entries in apps/api/plane/tests/contract/time_tracking/test_time_entries.py"
Task: "Contract tests for timer in apps/api/plane/tests/contract/time_tracking/test_timer.py"
Task: "Privacy tests in apps/api/plane/tests/contract/time_tracking/test_time_entries_privacy.py"

# Independent implementation tracks:
Task: "Timer logic in apps/api/plane/utils/time_tracking/timer.py"
Task: "Public API in apps/api/plane/api/views/time_entry.py"
Task: "Types in packages/types/src/time-tracking/entries.ts"
Task: "Duration input in apps/web/components/time-tracking/duration-input.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 → Phase 2 → Phase 3.
2. **STOP and VALIDATE** with quickstart scenario 1.

### Incremental Delivery

1. Foundation → US1 (log time, MVP) → US2 (timesheet) → US3 (approve and lock): the P1 promise.
2. US4 (rates) → US5 (reports) → US6 (exports): the finance outcome.
3. US7 (calendar) → US8 (settings).
4. Polish: privacy sweep, metrics, full test run and quickstart.

### Parallel Team Strategy

After Phase 2: Developer A on US1→US3, B on US4→US6, C on US7/US8, merging through the shared files noted above.

---

## Notes

- Tests are written first per story and must fail before implementation.
- Commit after each task or logical group; never hand-edit `migrations_lockfile.txt`.
- The constitution is an unfilled template (see plan.md), so AGENTS.md rules are the governing constraints.
