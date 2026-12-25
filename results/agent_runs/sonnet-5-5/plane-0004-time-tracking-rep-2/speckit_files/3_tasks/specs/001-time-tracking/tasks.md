---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/time-tracking-api.md, quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for all features, and plan.md/research.md (R14) commit to unit, contract, concurrency, privacy-sweep and SSRF tests. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently. Priority order: US1, US2, US3 (P1) → US4, US6 (P2) → US5 (P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US6, mapping to the user stories in spec.md
- All new `.py`, `.ts` and `.tsx` files need the `COPYRIGHT.txt` header (CI check)
- `data-model.md` is the canonical source for field constraints. Tasks cite `data-model.md` `Entity.field` instead of repeating the constraints.

## Path Conventions

Web application in the existing monorepo (paths per plan.md):

- Backend: `apps/api/plane/...`; tests in `apps/api/plane/tests/{unit,contract}/time_tracking/`
- Web: `apps/web/...`; shared types `packages/types/src/`; strings `packages/i18n/src/locales/<lang>/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and skeletons

- [ ] T001 Add `icalendar` and `recurring-ical-events` with `uv add` (pinned versions) in `apps/api/pyproject.toml` and commit `apps/api/uv.lock`
- [ ] T002 [P] Create the package `apps/api/plane/utils/time_tracking/__init__.py` and the test packages `apps/api/plane/tests/unit/time_tracking/__init__.py` and `apps/api/plane/tests/contract/time_tracking/__init__.py` (COPYRIGHT headers)
- [ ] T003 [P] Create `packages/types/src/time-tracking.ts` (entry, timer, timesheet, row, rate, settings, report, export, calendar types, error codes) and export it from `packages/types/src/index.ts`
- [ ] T004 [P] Create the `time-tracking` namespace `packages/i18n/src/locales/en/time-tracking.json` and register it in the i18n package; other locales are filled in T110 (use the `translate` skill)
- [ ] T005 [P] Create the web skeleton folders `apps/web/store/time-tracking/` and `apps/web/components/time-tracking/` with an `index.ts` barrel each

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, the single visibility resolver, write-lock helper and shared plumbing that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Add `Project.client_name` and `Project.is_billable_by_default` (per `data-model.md` `Project.client_name`, `Project.is_billable_by_default`) in `apps/api/plane/db/models/project.py`, and `WorkspaceMember.is_billing_manager` (per `data-model.md` `WorkspaceMember.is_billing_manager`) in `apps/api/plane/db/models/workspace.py`
- [ ] T007 Create `apps/api/plane/db/models/time_tracking.py` with `TimeEntry` and `RunningTimer`. Honour `data-model.md` `TimeEntry.minutes`, `TimeEntry.description`, `TimeEntry.source`, `TimeEntry.approval_status`, `TimeEntry.week_start`, `TimeEntry.bill_rate_snapshot`, `TimeEntry.cost_rate_snapshot`, `TimeEntry.currency_snapshot`, the partial unique constraint and the indexes there, and `RunningTimer` unique `(workspace, user)`. Add the manager guard that forbids queryset `update()`/`bulk_*` on `TimeEntry` (R3)
- [ ] T008 Add `Timesheet`, `TimesheetRow` and `TimesheetActivity` to `apps/api/plane/db/models/time_tracking.py`. Honour `data-model.md` `Timesheet.status`, `Timesheet.revision`, `Timesheet.approver`, `Timesheet.approver_is_self`, `TimesheetRow.timesheet`/`TimesheetRow.issue` uniqueness and `TimesheetActivity.verb`
- [ ] T009 Add `Rate` and `WorkspaceTimeSettings` to `apps/api/plane/db/models/time_tracking.py`. Honour `data-model.md` `Rate.bill_rate`, `Rate.cost_rate`, `Rate.currency`, `Rate.effective_from`, `WorkspaceTimeSettings.rounding_minutes`, `WorkspaceTimeSettings.network_calendar_hosts`
- [ ] T010 Add `CalendarFeed` and `CalendarSuggestion` to `apps/api/plane/db/models/time_tracking.py`. Honour `data-model.md` `CalendarFeed.url_encrypted`, `CalendarFeed.status`, `CalendarFeed.last_error_excerpt`, `CalendarFeed.consecutive_failures` and the `CalendarSuggestion` unique `(feed, event_uid, occurrence_start)`
- [ ] T011 Add `SavedReport`, `TimeExport` and `TimeExportTimesheet` to `apps/api/plane/db/models/time_tracking.py`. Honour `data-model.md` `TimeExport.kind`, `TimeExport.format`, `TimeExport.files`, `TimeExport.sent_at` and `SavedReport.definition`
- [ ] T012 Export the new models from `apps/api/plane/db/models/__init__.py`
- [ ] T013 Generate the migration with `uv run python manage.py makemigrations db -n time_tracking` in `apps/api/plane/db/migrations/` and commit the regenerated `apps/api/migrations_lockfile.txt` (never hand-edit it). Add the `TimeEntry`/`Timesheet` indexes listed in `data-model.md`
- [ ] T014 [P] Add instance config variable `IS_TIME_TRACKING_ENABLED` (default on) in `apps/api/plane/utils/instance_config_variables/` and expose it in the instance config response used by the web app (R2)
- [ ] T015 [P] Implement duration parsing (`1h 30m`, `1.5` hours, `90m`, `1:30`) and rounding (nearest increment, minimum one increment) in `apps/api/plane/utils/time_tracking/parsing.py`, enforcing `data-model.md` `TimeEntry.minutes` and `WorkspaceTimeSettings.rounding_minutes`
- [ ] T016 [P] Implement ISO-week math (Monday start, person's timezone, `week_start` for a date) in `apps/api/plane/utils/time_tracking/weeks.py`
- [ ] T017 [P] Implement the single `Viewer` resolver (`workspace_role`, `is_billing_manager`, project scope, `can_see_rates`, guest own-only scope, cache fingerprint) in `apps/api/plane/utils/time_tracking/visibility.py` (R7, R9). Project leads are not privileged
- [ ] T018 Implement `lock_week_for_write()` (row lock on the `Timesheet`, status check, revision bump, `week_locked` refusal) in `apps/api/plane/utils/time_tracking/locking.py` (R3); depends on T008
- [ ] T019 [P] Define the error codes (`time_tracking_disabled`, `week_locked`, `week_changed`, `not_found`, `rate_missing`, `validation_error`, `forbidden`), the `{"error", "code"}` response helper and the DRF permission/mixin that checks `IS_TIME_TRACKING_ENABLED` and the project's `is_time_tracking_enabled` in `apps/api/plane/app/views/time_tracking/base.py` (depends on T014)
- [ ] T020 [P] Create the base serializers, a hours-only class and a privileged class chosen by `viewer.can_see_rates`, in `apps/api/plane/app/serializers/time_tracking.py` (depends on T007–T011, T017)
- [ ] T021 Create `apps/api/plane/app/urls/time_tracking.py` (empty `urlpatterns`) and register it in `apps/api/plane/app/urls/__init__.py`, and create `apps/api/plane/app/views/time_tracking/__init__.py`
- [ ] T022 [P] Write shared fixtures in `apps/api/plane/tests/contract/time_tracking/conftest.py`: workspace with an admin, a billing manager, two members (projects A, B), a guest, a project lead, and project A with tracking on
- [ ] T023 [P] Unit tests for parsing/rounding in `apps/api/plane/tests/unit/time_tracking/test_parsing.py`, week math in `.../test_weeks.py`, and the visibility resolver in `.../test_visibility.py`
- [ ] T024 [P] Create the web service class `apps/web/services/time-tracking.service.ts` extending `APIService` with the method skeleton, and the root store registration in `apps/web/store/time-tracking/index.ts`

**Checkpoint**: Foundation ready, so user story work can begin

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: Timer (shared across devices) and manual entries on a work item, with the Time tab showing logged/estimate/remaining.

**Independent Test**: In a time-tracking project, start and stop a timer on one item and add a manual entry on another; both show in the Time tab with correct totals. A guest sees only their own entries and no rates.

### Tests for User Story 1 ⚠️ (write first, expect failures)

- [ ] T025 [P] [US1] Contract tests for entry CRUD, validation (`TimeEntry.minutes`, `TimeEntry.description`), `time_tracking_disabled`, closed/archived items, and author/project-admin rules in `apps/api/plane/tests/contract/time_tracking/test_time_entries.py`
- [ ] T026 [P] [US1] Contract tests for timer start/replace/stop/save and the 24h cap in `apps/api/plane/tests/contract/time_tracking/test_timer.py`
- [ ] T027 [P] [US1] Contract tests for the public API `time-entries` endpoints (same refusal codes, `source='api'`, hours-only) in `apps/api/plane/tests/contract/time_tracking/test_public_time_entries.py`
- [ ] T028 [P] [US1] Web unit tests for the timer store in `apps/web/store/time-tracking/timer.store.test.ts`

### Implementation for User Story 1

- [ ] T029 [P] [US1] Implement the entry service (create/update/delete; rounding; `week_start`; lock via `lock_week_for_write()`; billable default from `Project.is_billable_by_default`; activity record) in `apps/api/plane/utils/time_tracking/entries.py`
- [ ] T030 [US1] Implement the entry serializers for list/create/update (value only when privileged, per `data-model.md` `TimeEntry.bill_rate_snapshot`) in `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T031 [US1] Implement `GET/POST …/time-entries/` and `PATCH/DELETE …/time-entries/{id}/` with the `{logged, estimate, remaining}` summary and guest own-only filtering in `apps/api/plane/app/views/time_tracking/entries.py`
- [ ] T032 [US1] Implement the timer endpoints (`GET/POST/DELETE timer/`, `POST timer/save/`) with atomic replace of the previous timer in `apps/api/plane/app/views/time_tracking/timer.py` (R4)
- [ ] T033 [US1] Register the entry and timer routes in `apps/api/plane/app/urls/time_tracking.py`
- [ ] T034 [US1] Implement the public API serializers, view and urls in `apps/api/plane/api/serializers/time_entry.py`, `apps/api/plane/api/views/time_entry.py` and `apps/api/plane/api/urls/time_entry.py`, and register them in `apps/api/plane/api/urls/__init__.py` (R12)
- [ ] T035 [US1] Record entry create/update/delete in the work item's activity (no rates) from `apps/api/plane/utils/time_tracking/entries.py`
- [ ] T036 [P] [US1] Add entry/timer methods to `apps/web/services/time-tracking.service.ts`
- [ ] T037 [US1] Implement the timer store (focus + 60 s poll, start/stop/save) in `apps/web/store/time-tracking/timer.store.ts`
- [ ] T038 [P] [US1] Build the header timer widget in `apps/web/components/time-tracking/timer-widget.tsx` and mount it in the workspace header
- [ ] T039 [US1] Build the work item Time tab (summary, entries newest first, add-entry form with duration parsing hint, billable toggle, stop-timer form) in `apps/web/components/time-tracking/time-tab.tsx`, replacing the existing Worklog empty state in the work item detail
- [ ] T040 [US1] Add the English strings for US1 to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: US1 is functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Weekly timesheet (Priority: P1)

**Goal**: One timesheet per person per week, with rows resolved from search, link, identifier or UUID, and cell editing.

**Independent Test**: Open the current week, paste a link and an identifier, enter hours, reload; rows and hours persist, including a row with no hours.

### Tests for User Story 2 ⚠️

- [ ] T041 [P] [US2] Unit tests for the resolver (link, `KF-142`, UUID, other workspace, no access, missing → identical neutral result) in `apps/api/plane/tests/unit/time_tracking/test_resolver.py`
- [ ] T042 [P] [US2] Contract tests for get-or-create week, rows add/remove (`row_has_hours`), cell upsert/delete, zero-hour submit, search and CSV import in `apps/api/plane/tests/contract/time_tracking/test_timesheet.py`
- [ ] T043 [P] [US2] Web unit tests for the timesheet store (optimistic cell edit, debounce) in `apps/web/store/time-tracking/timesheet.store.test.ts`

### Implementation for User Story 2

- [ ] T044 [P] [US2] Implement the link/identifier/UUID → work item resolver with access checks and neutral errors in `apps/api/plane/utils/time_tracking/resolver.py`
- [ ] T045 [US2] Implement the timesheet service (get-or-create, rows, cell upsert into the single `source='timesheet'` entry honouring `data-model.md` `TimesheetRow.issue`, revision bump, `last_opened_at`, zero-hour submit) in `apps/api/plane/utils/time_tracking/timesheets.py` (depends on T018, T029, T044)
- [ ] T046 [US2] Implement the CSV import parser (rows resolved like pasted values, per-line errors) in `apps/api/plane/utils/time_tracking/csv_import.py`
- [ ] T047 [US2] Add the timesheet serializers (rows with identifier/title/state/priority/project, cells, status, revision) to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T048 [US2] Implement `GET timesheets/?week=`, `POST/DELETE …/rows/`, `PUT …/cells/`, `POST …/submit/` (status change only here; approver routing is wired in T058), `POST timesheets/import/` and `GET work-items/search/` in `apps/api/plane/app/views/time_tracking/timesheet.py`
- [ ] T049 [US2] Register the timesheet routes in `apps/api/plane/app/urls/time_tracking.py`
- [ ] T050 [P] [US2] Add timesheet methods to `apps/web/services/time-tracking.service.ts` and implement `apps/web/store/time-tracking/timesheet.store.ts`
- [ ] T051 [P] [US2] Build the timesheet grid, row picker (search/paste), week navigation and CSV import dialog in `apps/web/components/time-tracking/timesheet-grid.tsx`
- [ ] T052 [US2] Add the route `/:workspaceSlug/timesheet` and its page in `apps/web/app/routes/core.ts` and the route file, plus a sidebar entry
- [ ] T053 [US2] Add the English strings for US2 to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Submit and approve a week (Priority: P1)

**Goal**: Routed submission, approval queue, reject/approve/bulk-approve, lock on approval and admin reopen.

**Independent Test**: Submit a week with entries in two projects; the lead of the larger project approves it, and all entries become uneditable.

### Tests for User Story 3 ⚠️

- [ ] T054 [P] [US3] Unit tests for routing (largest project, tie, no lead, submitter is lead, default approver, admins fallback, sole-admin self-approval) in `apps/api/plane/tests/unit/time_tracking/test_routing.py`
- [ ] T055 [P] [US3] Concurrency test (approve racing an entry write, using `TransactionTestCase` with threads) in `apps/api/plane/tests/contract/time_tracking/test_approval_race.py`
- [ ] T056 [P] [US3] Contract tests for approve/reject/bulk-approve/reopen/`week_changed`/`week_locked`/activity/non-member project totals only in `apps/api/plane/tests/contract/time_tracking/test_approvals.py`
- [ ] T057 [P] [US3] Contract tests that notifications and activity contain no rate fields in `apps/api/plane/tests/contract/time_tracking/test_time_notifications.py`

### Implementation for User Story 3

- [ ] T058 [P] [US3] Implement the approver routing pure function in `apps/api/plane/utils/time_tracking/routing.py` and wire it into submit in `apps/api/plane/app/views/time_tracking/timesheet.py` (stores `data-model.md` `Timesheet.approver` and `Timesheet.approver_is_self`)
- [ ] T059 [US3] Implement the approval service (approve with revision check, reject with mandatory reason, bulk approve with per-item results, reopen blocked by sent export, mirror `data-model.md` `TimeEntry.approval_status`, record `self_approved`) in `apps/api/plane/utils/time_tracking/approvals.py` (depends on T018, T058)
- [ ] T060 [US3] Implement rate snapshot hook points in approval: call `snapshot_rates()` from `apps/api/plane/utils/time_tracking/rates.py` (implemented in T074; until then a stub returning no-ops) inside the locked approve transaction
- [ ] T061 [US3] Implement the approval serializers (cards: person, total/billable hours, entries grouped by project, non-member projects as totals only, `revision`) in `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T062 [US3] Implement the endpoints `GET approvals/`, `POST …/approve/`, `…/reject/`, `approvals/bulk-approve/`, `…/reopen/`, `GET …/routing/`, `GET …/activity/` in `apps/api/plane/app/views/time_tracking/approvals.py` and register them in `apps/api/plane/app/urls/time_tracking.py`
- [ ] T063 [P] [US3] Implement submit/reject notifications (in-app `Notification` and email templates without rates) in `apps/api/plane/bgtasks/time_notification_task.py`, and trigger them from the submit/reject services
- [ ] T064 [P] [US3] Add approval methods to `apps/web/services/time-tracking.service.ts` and implement `apps/web/store/time-tracking/approvals.store.ts` (queue refresh after each batch)
- [ ] T065 [P] [US3] Build the approvals queue UI (cards, comment, reject dialog, approve/bulk approve with failure list, `week_changed` notice) in `apps/web/components/time-tracking/approvals.tsx` and add the route `/:workspaceSlug/approvals` in `apps/web/app/routes/core.ts`
- [ ] T066 [US3] Add the "Goes to" preview, submit button, locked/status banner and week activity to `apps/web/components/time-tracking/timesheet-grid.tsx`
- [ ] T067 [US3] Block work item and project deletion when approved time exists (message pointing to the time) and cascade-delete unapproved entries, in the existing issue/project delete views under `apps/api/plane/app/views/`
- [ ] T068 [US3] Add the English strings for US3 to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: P1 stories complete; US1–US3 deliver logging, weekly timesheets and approval

---

## Phase 6: User Story 4 - Rates, reports and exports (Priority: P2)

**Goal**: Rate card, scoped reports with cache, billing and payout exports, with no rate leakage.

**Independent Test**: With approved entries and rates set, run a billing export for a month and verify every row and amount; confirm a regular member sees hours only.

### Tests for User Story 4 ⚠️

- [ ] T069 [P] [US4] Unit tests for rate resolution (effective date, project override, snapshot, missing rate) in `apps/api/plane/tests/unit/time_tracking/test_rates.py`
- [ ] T070 [P] [US4] Contract tests for rate card CRUD (privileged only) and for approval snapshot immutability after later rate edits in `apps/api/plane/tests/contract/time_tracking/test_rates.py`
- [ ] T071 [P] [US4] Contract tests for reports (scope for member/admin/guest, privileged columns, profitability 403, cache key separation, revoked-member cache, `generated_at`) in `apps/api/plane/tests/contract/time_tracking/test_reports.py`
- [ ] T072 [P] [US4] Contract tests for exports (approved only, `rate_missing` list, per-currency files, sent/reopen guard, restricted to privileged) in `apps/api/plane/tests/contract/time_tracking/test_exports.py`
- [ ] T073 [P] [US4] Privacy sweep test that walks every time-tracking endpoint as member, guest and project lead and fails on any rate, value, cost or margin key, in `apps/api/plane/tests/contract/time_tracking/test_rate_privacy_sweep.py`

### Implementation for User Story 4

- [ ] T074 [P] [US4] Implement rate lookup and `snapshot_rates()` (copies into `data-model.md` `TimeEntry.bill_rate_snapshot`, `TimeEntry.cost_rate_snapshot`, `TimeEntry.currency_snapshot`) in `apps/api/plane/utils/time_tracking/rates.py`, and replace the stub from T060
- [ ] T075 [US4] Implement the rate card serializers and endpoints `GET/POST/PATCH/DELETE time/rates/` (privileged only; validate `data-model.md` `Rate.currency`, `Rate.bill_rate`, `Rate.cost_rate`) in `apps/api/plane/app/views/time_tracking/rates.py`
- [ ] T076 [P] [US4] Implement report aggregates (3 built-ins, custom definitions, group by project/person/client/week/label, filters), viewer scoping, and cache keys with the visibility fingerprint and per-user scope version, in `apps/api/plane/utils/time_tracking/reports.py` (R9)
- [ ] T077 [US4] Bump the per-user scope version on project/workspace membership and role changes in the existing member views/signals under `apps/api/plane/app/views/` and `apps/api/plane/db/`
- [ ] T078 [US4] Implement the report endpoints `GET time/reports/{builtin}/`, `POST time/reports/run/`, and `GET/POST/DELETE time/reports/saved/` (privileged-only columns and derived reports return 403/absent keys) in `apps/api/plane/app/views/time_tracking/reports.py`
- [ ] T079 [US4] Add the report/saved-report/rate serializers to `apps/api/plane/app/serializers/time_tracking.py`
- [ ] T080 [US4] Implement `time_export_task` (billing and payout, CSV and Xero-ready mapping, pre-flight `rate_missing` list, one file per currency, upload via the exporter storage, link table rows per `data-model.md` `TimeExportTimesheet`) in `apps/api/plane/bgtasks/time_export_task.py` (R10)
- [ ] T081 [US4] Implement the export endpoints `POST time/exports/` (202 or 422 `rate_missing`), `GET time/exports/{id}/`, `POST …/sent/` (records `data-model.md` `TimeExport.sent_at`, `TimeExport.sent_by`) in `apps/api/plane/app/views/time_tracking/exports.py`
- [ ] T082 [US4] Register the rate, report and export routes in `apps/api/plane/app/urls/time_tracking.py`
- [ ] T083 [P] [US4] Add rate/report/export methods to `apps/web/services/time-tracking.service.ts` and implement `apps/web/store/time-tracking/reports.store.ts`
- [ ] T084 [P] [US4] Build the reports UI (built-ins, custom builder, filters, saved/shared link, hide privileged columns) in `apps/web/components/time-tracking/reports.tsx` and add the route `/:workspaceSlug/time-reports` in `apps/web/app/routes/core.ts`
- [ ] T085 [P] [US4] Build the rate card UI (privileged only) in `apps/web/components/time-tracking/rate-card.tsx` and the exports UI (run, status, per-currency links, mark as sent) in `apps/web/components/time-tracking/exports.tsx`
- [ ] T086 [US4] Show the privileged Value column in the Time tab only for privileged viewers in `apps/web/components/time-tracking/time-tab.tsx`
- [ ] T087 [US4] Add the English strings for US4 to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: US4 works; reports and exports honour rate privacy

---

## Phase 7: User Story 6 - Workspace and project configuration (Priority: P2)

**Goal**: Settings for rounding, default approver, calendar toggle, network hosts, billing-manager flag, project client/billable and the instance flag.

**Independent Test**: Change each setting as the proper role and observe the effect; confirm other roles are refused.

### Tests for User Story 6 ⚠️

- [ ] T088 [P] [US6] Contract tests for settings read/write by role, billing-manager grant (admin only), project settings, and the instance flag off → every time endpoint refuses, in `apps/api/plane/tests/contract/time_tracking/test_settings.py`

### Implementation for User Story 6

- [ ] T089 [US6] Implement `GET/PATCH time/settings/` (admin write; validate `data-model.md` `WorkspaceTimeSettings.rounding_minutes`, `WorkspaceTimeSettings.default_approver`, `WorkspaceTimeSettings.network_calendar_hosts` admin-only) in `apps/api/plane/app/views/time_tracking/settings.py`
- [ ] T090 [US6] Implement `PATCH members/{id}/` `{is_billing_manager}` (admin only) and accept `client_name`/`is_billable_by_default` in the project update serializer under `apps/api/plane/app/views/workspace/` and `apps/api/plane/app/serializers/project.py`
- [ ] T091 [US6] Register the settings and member routes in `apps/api/plane/app/urls/time_tracking.py`
- [ ] T092 [P] [US6] Build the workspace time settings page (rounding, default approver, calendar toggle, network hosts, billing-manager grant with a warning) in `apps/web/components/time-tracking/workspace-settings.tsx` and the settings route
- [ ] T093 [P] [US6] Add client name, billable-by-default and the tracking toggle to the project settings in `apps/web/components/time-tracking/project-settings.tsx`
- [ ] T094 [US6] Hide the time tracking navigation and UI when the instance flag is off in `apps/web/` (consume the instance config from T014)
- [ ] T095 [US6] Add the English strings for US6 to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: US6 works; settings take effect on the earlier stories

---

## Phase 8: User Story 5 - Calendar suggestions (Priority: P3)

**Goal**: A secure iCal feed that produces suggestions in the timesheet, convertible into entries.

**Independent Test**: Connect a feed with a meeting titled with an identifier; the suggestion appears pre-filled and converts into an entry.

### Tests for User Story 5 ⚠️

- [ ] T096 [P] [US5] Unit tests for feed parsing (all-day and TRANSPARENT dropped, RRULE occurrences, de-duplication, identifier pre-fill subject to access) in `apps/api/plane/tests/unit/time_tracking/test_calendar_parse.py`
- [ ] T097 [P] [US5] SSRF tests with mocked DNS (private IP refused, listed host allowed, redirect to an unlisted private host refused on each hop, 5-redirect/5 MB/20 s limits, generic reason for refused destinations, error excerpt ≤ 2 KB only for validated destinations) in `apps/api/plane/tests/unit/time_tracking/test_calendar_fetch.py`
- [ ] T098 [P] [US5] Contract tests for feed endpoints (URL never returned or logged, 429 on sync under 60 s, delete removes suggestions, suggestions owner-only, convert) in `apps/api/plane/tests/contract/time_tracking/test_calendar.py`

### Implementation for User Story 5

- [ ] T099 [US5] Verify that `_fetch_validated_hop` in `apps/api/plane/utils/url_security.py` applies `allowed_hosts` on every hop; if it does not, extend the helper and cover it in the existing url_security tests (R11)
- [ ] T100 [US5] Implement the feed fetch and parse service (encrypt with `plane.license.utils.encryption.encrypt_data`; `pinned_fetch_following_redirects` with `max_redirects=5, timeout=20`; `read_capped_body(5 MB)`; `icalendar` + `recurring-ical-events`; upsert by `(feed, event_uid, occurrence_start)` per `data-model.md` `CalendarSuggestion`; failure counting and pause per `data-model.md` `CalendarFeed.consecutive_failures`/`CalendarFeed.status`; store `CalendarFeed.last_error_excerpt` only for validated destinations) in `apps/api/plane/utils/time_tracking/calendar.py`
- [ ] T101 [US5] Implement `calendar_sync_task` (per-feed job, 30 s hard time limit) and the 15-minute fan-out beat task for owners whose last timesheet open was within 7 days, in `apps/api/plane/bgtasks/calendar_sync_task.py` and the beat entry in `apps/api/plane/celery.py`
- [ ] T102 [US5] Add the paused-feed notification (no rates, no URL) to `apps/api/plane/bgtasks/time_notification_task.py`
- [ ] T103 [US5] Implement the calendar endpoints (`GET/PUT/DELETE time/calendar/feed/`, `POST …/feed/sync/` with a Redis 60 s rate limit, `POST suggestions/{id}/convert/`) and include suggestions in the timesheet response, in `apps/api/plane/app/views/time_tracking/calendar.py` and `apps/api/plane/app/urls/time_tracking.py`
- [ ] T104 [P] [US5] Add calendar methods to `apps/web/services/time-tracking.service.ts` and build the calendar panel (host, last sync, Sync now, error status and excerpt) and the grey suggestions with one-click convert in `apps/web/components/time-tracking/calendar-panel.tsx`, then wire them into `timesheet-grid.tsx`
- [ ] T105 [US5] Add the English strings for US5 to `packages/i18n/src/locales/en/time-tracking.json`

**Checkpoint**: All user stories are independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T106 [P] Add the report load-test script and the 2M-entry seed under `apps/api/plane/tests/` (quickstart expected outcome p95 ≤ 1.5 s); if the target is missed, add the beat-refreshed rollup fallback from R9
- [ ] T107 [P] Add the composite-index and query-count assertions for reports and the timesheet grid in `apps/api/plane/tests/unit/time_tracking/test_query_counts.py`
- [ ] T108 [P] Add a test that fails if queryset `update()`/`bulk_*` is used on `TimeEntry` anywhere under `apps/api/plane/` in `apps/api/plane/tests/unit/time_tracking/test_write_guard.py`
- [ ] T109 [P] Add log-redaction checks (no feed URL, no rates) in `apps/api/plane/tests/unit/time_tracking/test_log_redaction.py`
- [ ] T110 Translate all `time-tracking` keys into every other locale in `packages/i18n/src/locales/*/time-tracking.json` using the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`
- [ ] T111 [P] Replace the "worklog" empty state references and confirm the existing `worklog` asset reuse in `packages/blocks` where relevant
- [ ] T112 Verify the COPYRIGHT headers on every new `.py`, `.ts`, `.tsx` file (per `COPYRIGHT_CHECK.md`)
- [ ] T113 Run `pnpm fix`, `pnpm check`, `uv run ruff check .` in `apps/api`, and the Docker API suite (`docker compose -f docker-compose-test.yml run --rm --build api-tests pytest`)
- [ ] T114 Run the manual scenarios in `specs/001-time-tracking/quickstart.md` end to end and fix any gaps

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup and BLOCKS all stories
- **US1 → US2 → US3**: P1 stories. US2 reuses the entry service from US1 (T029); US3 needs the timesheet service from US2 (T045)
- **US4 (Phase 6)**: needs approved weeks from US3 (T059) and replaces the T060 stub
- **US6 (Phase 7)**: depends on Foundational only (settings model); the rounding and approver effects are visible once US1/US3 exist
- **US5 (Phase 8)**: depends on US2 (the timesheet response/grid) and on the settings from US6 for the calendar toggle and the network host list
- **Polish (Phase 9)**: after the desired stories are complete

### Within Each Story

- Tests are written first and must fail
- Models (Phase 2) → services → serializers → views/URLs → web service/store → components → strings
- Edits to the same file (`urls/time_tracking.py`, `serializers/time_tracking.py`, `timesheet-grid.tsx`, `time-tracking.service.ts`, `en/time-tracking.json`) are sequential, so those tasks are not marked [P] against one another

### Parallel Opportunities

- Setup T002–T005; Foundational T014–T017, T019, T020, T022–T024
- All tests within a story (T025–T028, T041–T043, T054–T057, T069–T073, T096–T098)
- Backend and web work within a story once the contract is fixed
- After US3, US4 and US6 can run in parallel by different people

---

## Parallel Example: User Story 1

```text
# Tests together:
Task: "Contract tests for entry CRUD in apps/api/plane/tests/contract/time_tracking/test_time_entries.py"
Task: "Contract tests for timer in apps/api/plane/tests/contract/time_tracking/test_timer.py"
Task: "Contract tests for public API in apps/api/plane/tests/contract/time_tracking/test_public_time_entries.py"
Task: "Web unit tests for the timer store in apps/web/store/time-tracking/timer.store.test.ts"

# Then backend service and web pieces:
Task: "Entry service in apps/api/plane/utils/time_tracking/entries.py"
Task: "Timer widget in apps/web/components/time-tracking/timer-widget.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 (US1) → **stop and validate**: timer and manual entries in the Time tab, privacy for guests and members
3. Demo

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (timesheet) → US3 (approval, lock) — the P1 set that makes time trustworthy
2. US4 (rates, reports, exports) and US6 (settings) in parallel
3. US5 (calendar suggestions)
4. Polish: load test, i18n for all locales, full checks

### Parallel Team Strategy

After Foundational: A takes US1 then US2, B prepares the US3 routing/approval backend (T054–T062), C starts US6, then US4 once US3's approval service lands.

---

## Notes

- Rate privacy is verified by one resolver (T017) and the sweep test (T073); every new endpoint added later must be covered by the sweep
- Never hand-edit `apps/api/migrations_lockfile.txt`; regenerate it with `makemigrations`
- Commit after each task or logical group; stop at any checkpoint to validate a story
