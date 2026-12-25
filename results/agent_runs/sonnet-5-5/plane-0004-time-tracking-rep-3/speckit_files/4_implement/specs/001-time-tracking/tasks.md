---

description: "Task list for Time Tracking — Worklogs, Timesheets & Billable Reports"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/time-tracking-api.md, quickstart.md

**Tests**: INCLUDED. The repository's `AGENTS.md` requires unit tests for all features and plan.md's Constitution Check says tasks must include tests. Backend tests use pytest via `docker-compose-test.yml`; web tests use the existing per-package framework.

**Organization**: Tasks are grouped by user story. Story priorities: US1–US3 are P1, US4–US6 are P2, US7–US8 are P3.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1…US8)
- Field citations use the form `data-model.md` `Entity.field`; the canonical constraint is defined there and is not restated here.

## Path Conventions

Web-application monorepo (see plan.md → Project Structure): backend `apps/api/plane/`, frontend `apps/web/`, shared `packages/types`, `packages/i18n`. Every new `.py`, `.ts`, `.tsx` file MUST start with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, scaffolding and shared types.

- [X] T001 Add `icalendar` and `recurring-ical-events` via `cd apps/api && uv add icalendar recurring-ical-events` (updates `apps/api/pyproject.toml` and `apps/api/uv.lock`); confirm `cryptography` is available for Fernet
- [X] T002 [P] Create backend package skeletons with COPYRIGHT headers: `apps/api/plane/utils/time_tracking/__init__.py`, `apps/api/plane/app/views/time_tracking/__init__.py`, `apps/api/plane/tests/unit/time_tracking/__init__.py`, `apps/api/plane/tests/contract/time_tracking/__init__.py`
- [X] T003 [P] Create shared TypeScript types for entries, timer, timesheet, approvals, rates, reports, exports, calendar and settings in `packages/types/src/time-tracking.ts` and export them from `packages/types/src/index.ts`
- [X] T004 [P] Create the `time-tracking` i18n namespace with `en` as source in `packages/i18n/src/locales/en/time-tracking.json` and register it in the i18n namespace loader under `packages/i18n/src/`; add the same keys to every other locale directory (use the `translate` skill)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, scope/visibility layer, locking, feature flag, permissions and routing skeleton that every story depends on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Add `client_name` and `billable_by_default` to Project in `apps/api/plane/db/models/project.py` per `data-model.md` `Project.client_name` and `Project.billable_by_default`; add `is_billing_manager` to WorkspaceMember in `apps/api/plane/db/models/workspace.py` per `data-model.md` `WorkspaceMember.is_billing_manager`
- [X] T006 Add `WorkspaceTimeSettings` (1:1 workspace) in `apps/api/plane/db/models/workspace.py` per `data-model.md` `WorkspaceTimeSettings.default_approver`, `WorkspaceTimeSettings.rounding_minutes`, `WorkspaceTimeSettings.calendar_suggestions_enabled` and `WorkspaceTimeSettings.network_calendar_hosts`
- [X] T007 Create `apps/api/plane/db/models/time_tracking.py` with `TimeEntry` (per `data-model.md` `TimeEntry.duration_minutes`, `TimeEntry.description`, `TimeEntry.source`, `TimeEntry.approval_status`, `TimeEntry.project`, `TimeEntry.date`, and its indexes/CHECK), `Timesheet` (per `data-model.md` `Timesheet.week_start`, `Timesheet.status`, `Timesheet.reject_reason`, `Timesheet.submitted_snapshot_version`, UNIQUE constraint), `TimesheetRow` (UNIQUE `(timesheet, issue)`), and `RunningTimer` (per `data-model.md` `RunningTimer.started_local_date`, `RunningTimer.version`, UNIQUE constraint)
- [X] T008 Add to `apps/api/plane/db/models/time_tracking.py`: `CalendarFeed` (per `data-model.md` `CalendarFeed.url_encrypted`, `CalendarFeed.host`, `CalendarFeed.last_error_excerpt`, `CalendarFeed.failure_count`, `CalendarFeed.is_paused`, `CalendarFeed.last_opened_at`), `CalendarSuggestion` (per `data-model.md` `CalendarSuggestion.event_uid`, `CalendarSuggestion.recurrence_start`, UNIQUE constraint), `MemberRate` (per `data-model.md` `MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency`, `MemberRate.effective_from`, `MemberRate.project`, UNIQUE constraint), `TimesheetActivity` (per `data-model.md` `TimesheetActivity.verb`, `TimesheetActivity.payload`), `SavedTimeReport` (per `data-model.md` `SavedTimeReport.definition`), `TimeExport` + `TimeExportWeek` M2M (per `data-model.md` `TimeExport.kind`, `TimeExport.period`, `TimeExport.scope`, `TimeExport.currency`, `TimeExport.sent_at`); export all from `apps/api/plane/db/models/__init__.py`
- [X] T009 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n time_tracking` (expected `0126_*`); commit the rewritten `apps/api/migrations_lockfile.txt` without hand-editing it (depends on T005–T008)
- [X] T010 [P] Implement `ViewerScope` (member project ids + `privileged` = workspace admin or billing manager; scope hash helper) in `apps/api/plane/utils/time_tracking/scope.py`, with unit tests in `apps/api/plane/tests/unit/time_tracking/test_scope.py`
- [X] T011 [P] Implement duration parsing (`1h 30m`, `1.5`, `90m`) and rounding-up per workspace setting with clamp, in `apps/api/plane/utils/time_tracking/duration.py` (constraints from `data-model.md` `TimeEntry.duration_minutes` and `WorkspaceTimeSettings.rounding_minutes`), with unit tests in `apps/api/plane/tests/unit/time_tracking/test_duration.py`
- [X] T012 [P] Implement the work-item reference resolver (link / identifier / UUID; one uniform not-found outcome for inaccessible, foreign and nonexistent) in `apps/api/plane/utils/time_tracking/work_item_ref.py`, with unit tests in `apps/api/plane/tests/unit/time_tracking/test_work_item_ref.py`
- [X] T013 Implement the week-lock helper in `apps/api/plane/utils/time_tracking/approval.py`: `lock_weeks(...)` taking `select_for_update()` on `Timesheet` rows ordered by id and refusing with `week_locked` when approved; `compute_content_version(timesheet)` hash over entry ids, durations, dates, billable, updated_at and row ids; get-or-create timesheet for a user/week (ISO week in the user's timezone). Unit tests in `apps/api/plane/tests/unit/time_tracking/test_approval_lock.py`
- [X] T014 [P] Add `ENABLE_TIME_TRACKING` to the instance configuration variables under `apps/api/plane/license/` (default on), expose it in the instance config API response, and add a DRF permission/mixin returning 404 when off in `apps/api/plane/utils/permissions/time_tracking.py` (also define `IsBillingManagerOrAdmin` and `IsWeekApproverOrAdmin` there)
- [X] T015 [P] Implement privileged vs public serializer base classes (rate-derived fields `bill_rate`, `cost_rate`, `value`, `amount`, `cost`, `margin` omitted, not nulled) in `apps/api/plane/app/serializers/time_tracking.py`, with unit tests in `apps/api/plane/tests/unit/time_tracking/test_serializers_privacy.py`
- [X] T016 Create `apps/api/plane/app/urls/time_tracking.py` (empty router) and register it in `apps/api/plane/app/urls/__init__.py`; add shared test factories for entries/timesheets/rates in `apps/api/plane/tests/factories.py`
- [X] T017 [P] Add web route group `/:workspaceSlug/time/{timesheet,approvals,reports,exports}` in `apps/web/app/routes/core.ts` and create the **Time** workspace nav item (gated by the instance flag) in the workspace sidebar under `apps/web/components/`
- [X] T018 [P] Create the API service base and the MobX store scaffold in `apps/web/services/time-tracking/` and `apps/web/store/time-tracking/` (root registration in the app's root store)

**Checkpoint**: Foundation ready — user story work can begin.

---

## Phase 3: User Story 1 - Log time on a work item (Priority: P1) 🎯 MVP

**Goal**: Timer and manual entries on a work item, Time tab with totals, header timer.

**Independent Test**: In a time-tracking project, start/stop a timer, add a `1h 30m` entry, see both in the Time tab with correct totals; with the project switch off, logging fails with `time_tracking_disabled`.

### Tests for User Story 1

- [X] T019 [P] [US1] Contract tests for entry create/list/patch/delete covering `time_tracking_disabled`, `invalid_duration`, `description_too_long`, `date_in_future`, archived/closed items, member vs project-admin `user` override, in `apps/api/plane/tests/contract/time_tracking/test_time_entries.py`
- [X] T020 [P] [US1] Contract tests for timer start/stop/get (single timer per person, start-elsewhere stops previous, `timer_changed` 409, 24h cap with `needs_review`, local start date, stop on access loss) in `apps/api/plane/tests/contract/time_tracking/test_timer.py`
- [X] T021 [P] [US1] Contract test for the public API entries endpoint (same rules, `source=api`, no rate fields for unprivileged) in `apps/api/plane/tests/contract/time_tracking/test_public_time_entries.py`

### Implementation for User Story 1

- [X] T022 [P] [US1] Add the entry serializers (billable default from `data-model.md` `Project.billable_by_default`; validation per `data-model.md` `TimeEntry.duration_minutes` and `TimeEntry.description`; date limit up to end of current week) in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T023 [US1] Implement entry list/create/update/delete views with totals (logged, estimate, remaining), locking via T013 and rounding via T011, in `apps/api/plane/app/views/time_tracking/entries.py`
- [X] T024 [US1] Implement timer get/start/stop views (atomic stop-and-save of previous, `started_local_date`, `version` conflict, 1,440 cap) in `apps/api/plane/app/views/time_tracking/timer.py`
- [X] T025 [US1] Stop and save a running timer when the user loses access to the work item (hook into project/work-item membership removal) in `apps/api/plane/app/views/time_tracking/timer.py` and the relevant membership-removal code path
- [X] T026 [US1] Add entry create/update/delete events to work-item activity without rate data (FR-044) in `apps/api/plane/app/views/time_tracking/entries.py` and the issue activity task module under `apps/api/plane/bgtasks/`
- [X] T027 [US1] Register entry and timer URLs in `apps/api/plane/app/urls/time_tracking.py`
- [X] T028 [P] [US1] Implement the public API subset (serializer, view, URLs, `source=api`) in `apps/api/plane/api/serializers/time_entry.py`, `apps/api/plane/api/views/time_entry.py`, `apps/api/plane/api/urls/time_entry.py` and register in `apps/api/plane/api/urls/__init__.py`
- [X] T029 [P] [US1] TS duration parse helper with unit tests in `apps/web/components/time-tracking/duration.ts` and `apps/web/components/time-tracking/duration.test.ts` (server stays authoritative)
- [X] T030 [P] [US1] Timer and entries MobX stores with unit tests in `apps/web/store/time-tracking/timer.store.ts` and `apps/web/store/time-tracking/entries.store.ts`
- [X] T031 [US1] Replace the empty "Worklog" state in the work-item peek header with the **Time** tab (totals bar, entries list newest first, add-entry form, Billable toggle) in `apps/web/components/time-tracking/work-item-time-tab/` and wire into the work-item peek view
- [X] T032 [US1] Header timer widget (running timer, stop → save form with editable duration/description/billable, conflict notice) in `apps/web/components/time-tracking/timer/`
- [X] T033 [US1] Hide the Time tab and timer when the project switch or instance flag is off; show `time_tracking_disabled` message on API refusal
- [X] T034 [P] [US1] Fill the user-facing strings for these screens in `packages/i18n/src/locales/*/time-tracking.json` and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: US1 independently functional — MVP.

---

## Phase 4: User Story 2 - Weekly timesheet across projects (Priority: P1)

**Goal**: Personal weekly grid with row add by link/identifier/UUID, recent items, CSV import.

**Independent Test**: Open the current week, paste a work-item link, type hours on two days; entries also appear in the work item's Time tab.

### Tests for User Story 2

- [X] T035 [P] [US2] Contract tests for timesheet get/cells/rows/recent/import (one sheet per week, row persistence, ISO week in user timezone, uniform `not_found` for inaccessible/foreign/missing, own-sheet-only) in `apps/api/plane/tests/contract/time_tracking/test_timesheet.py`
- [X] T036 [P] [US2] Unit tests for CSV import parsing and resolver parity with the grid in `apps/api/plane/tests/unit/time_tracking/test_timesheet_import.py`

### Implementation for User Story 2

- [X] T037 [US2] Implement timesheet GET (rows, cells, status, `approver_preview` placeholder until US3) and PUT cells (edits only the `timesheet`-source entry; day total shown) in `apps/api/plane/app/views/time_tracking/timesheet.py`
- [X] T038 [US2] Implement POST rows using `work_item_ref.py` and persisting `TimesheetRow` in `apps/api/plane/app/views/time_tracking/timesheet.py`
- [X] T039 [US2] Implement GET `time/work-items/recent/` (assigned/created/commented/logged in the last 30 days, access-filtered) in `apps/api/plane/app/views/time_tracking/recent.py`
- [X] T040 [US2] Implement CSV import using the same resolver and lock rules in `apps/api/plane/app/views/time_tracking/timesheet_import.py`
- [X] T041 [US2] Register timesheet URLs in `apps/api/plane/app/urls/time_tracking.py`
- [X] T042 [P] [US2] Timesheet MobX store with unit tests in `apps/web/store/time-tracking/timesheet.store.ts`
- [X] T043 [US2] Timesheet grid page (week navigation, rows with identifier/title/state/priority/project, cell editing, add-row search and paste, handles hundreds of rows) in `apps/web/components/time-tracking/timesheet/` and `apps/web/app/routes/` page for `/:workspaceSlug/time/timesheet`
- [X] T044 [P] [US2] Add timesheet strings to `packages/i18n/src/locales/*/time-tracking.json` and run `sync:check`

**Checkpoint**: US1 and US2 work independently and share entries.

---

## Phase 5: User Story 3 - Submit and approve a week (Priority: P1)

**Goal**: Routing, submit, approve/reject/reopen with stale-content protection and locking, notifications.

**Independent Test**: Submit a two-project week, verify routing to the larger project's lead, approve, confirm entries are locked on every path.

### Tests for User Story 3

- [X] T045 [P] [US3] Unit tests for routing (largest project lead, tie → most recent, no self-approval, default approver, all-admins fallback, last-resort submitter, inactive approver re-route) in `apps/api/plane/tests/unit/time_tracking/test_routing.py`
- [X] T046 [P] [US3] Contract tests for submit/approve/reject/approve-selected/reopen/activity (`week_changed` 409, non-approver 403/404 nondisclosure, `other_projects_minutes`, `in_sent_export` 409, work-item delete refused) in `apps/api/plane/tests/contract/time_tracking/test_approvals.py`
- [X] T047 [P] [US3] Concurrency contract test: approve racing a cell save leaves a consistent end state (SC-007), and every write path (UI, timer stop, calendar convert, API, import) returns `week_locked` after approval, in `apps/api/plane/tests/contract/time_tracking/test_approval_concurrency.py`

### Implementation for User Story 3

- [X] T048 [P] [US3] Implement approver computation as a pure function in `apps/api/plane/utils/time_tracking/routing.py`
- [X] T049 [US3] Implement locked approve/reject/reopen transactions with `content_version` check, activity records (per `data-model.md` `TimesheetActivity.verb`) and sent-export reopen block in `apps/api/plane/utils/time_tracking/approval.py` (depends on T013, T048)
- [X] T050 [US3] Implement submit view (stores approver, snapshot version; recompute on resubmit), replace `approver_preview` placeholder, and record post-submission edits as `entry_edited` activity in `apps/api/plane/app/views/time_tracking/timesheet.py` and `apps/api/plane/app/views/time_tracking/entries.py`
- [X] T051 [US3] Implement approvals list (cards with total, billable, entries by project, hidden projects as aggregate minutes via `ViewerScope`), approve, reject, approve-selected and reopen, and timesheet activity views in `apps/api/plane/app/views/time_tracking/approvals.py`
- [X] T052 [US3] Refuse deletion of work items that have approved time, with a message pointing to the time, in the issue delete view under `apps/api/plane/app/views/issue/`
- [X] T053 [P] [US3] Notification task (in-app + email: submission to approver, approval/rejection to author) in `apps/api/plane/bgtasks/time_notification_task.py` and email templates under `apps/api/templates/emails/notifications/`
- [X] T054 [US3] Re-route submitted weeks when an approver or default approver is deactivated or removed in `apps/api/plane/utils/time_tracking/routing.py` and the member-removal code path
- [X] T055 [US3] Register approval URLs in `apps/api/plane/app/urls/time_tracking.py`
- [X] T056 [P] [US3] Approvals MobX store with unit tests in `apps/web/store/time-tracking/approvals.store.ts`
- [X] T057 [US3] "Submit week" button with "Goes to: …", status and reject reason in the timesheet UI in `apps/web/components/time-tracking/timesheet/`
- [X] T058 [US3] Approvals page (cards, comment, Reject with reason, Approve, Approve selected with per-week results, stale-card refresh on `week_changed`) in `apps/web/components/time-tracking/approvals/` and the `/:workspaceSlug/time/approvals` route page
- [X] T059 [P] [US3] Add approval strings to `packages/i18n/src/locales/*/time-tracking.json` and run `sync:check`

**Checkpoint**: P1 scope complete — approved time is available for billing.

---

## Phase 6: User Story 4 - Rate card and private rates (Priority: P2)

**Goal**: Rate card, effective-date resolution, billing-manager flag, rates private on every surface.

**Independent Test**: As billing manager set a rate; a plain member sees no rate/value/cost/margin anywhere; the billing manager does.

### Tests for User Story 4

- [X] T060 [P] [US4] Unit tests for rate resolution (effective date, project override for bill rate only, missing rate flagged) in `apps/api/plane/tests/unit/time_tracking/test_rates.py`
- [X] T061 [P] [US4] Contract privacy-matrix test sweeping Time tab, activity, notifications, API and error messages for rate-derived fields as unprivileged, billing manager and admin (SC-004), plus billing-manager grant restricted to workspace admins, in `apps/api/plane/tests/contract/time_tracking/test_rates_privacy.py`

### Implementation for User Story 4

- [X] T062 [P] [US4] Implement effective-rate resolution in `apps/api/plane/utils/time_tracking/rates.py` (fields per `data-model.md` `MemberRate.effective_from` and `MemberRate.project`)
- [X] T063 [US4] Rate card CRUD views (privileged only, otherwise 403) in `apps/api/plane/app/views/time_tracking/rates.py` and billing-manager toggle `PATCH members/<id>/billing-manager/` (workspace admin only, per `data-model.md` `WorkspaceMember.is_billing_manager`) in `apps/api/plane/app/views/time_tracking/members.py`
- [X] T064 [US4] Privileged entry serializer adding value/bill rate/cost fields with "no rate" flag (FR-042), used by the Time tab for privileged viewers, in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T065 [US4] Register rate and member-flag URLs in `apps/api/plane/app/urls/time_tracking.py`
- [X] T066 [P] [US4] Rates MobX store in `apps/web/store/time-tracking/rates.store.ts` and rate card UI (privileged only) in `apps/web/components/time-tracking/rates/`
- [X] T067 [US4] Billing-manager toggle per member in Settings → Members under `apps/web/components/` members settings (visible to workspace admins only)
- [X] T068 [P] [US4] Add rate strings to `packages/i18n/src/locales/*/time-tracking.json` and run `sync:check`

**Checkpoint**: Rates private and resolvable; ready for reports and exports.

---

## Phase 7: User Story 5 - Reports and saved/shared reports (Priority: P2)

**Goal**: Built-in and custom reports, scoped per viewer, cached by scope, saved and shared.

**Independent Test**: Run a report as a member of one project and as an admin; confirm scoping/column differences, then save and open via link.

### Tests for User Story 5

- [X] T069 [P] [US5] Unit tests for aggregation (group by project/person/client/week/label with label-overlap note, filters) and cache key scoping (same scope → identical `computed_at`, different scope never reused) in `apps/api/plane/tests/unit/time_tracking/test_reports.py`
- [X] T070 [P] [US5] Contract tests for run / saved CRUD / saved run (member scope, privileged columns, no rate inference, edit restricted to creator/admin) in `apps/api/plane/tests/contract/time_tracking/test_reports.py`

### Implementation for User Story 5

- [X] T071 [US5] Implement aggregation and scoped cache (`ttrep:{workspace}:{report_hash}:{scope_hash}`, 10 min, `computed_at`) in `apps/api/plane/utils/time_tracking/reports.py`; reject group/column combinations that would reveal rates to unprivileged viewers
- [X] T072 [US5] Report run and saved-report views (shape per `data-model.md` `SavedTimeReport.definition`) in `apps/api/plane/app/views/time_tracking/reports.py`; register URLs in `apps/api/plane/app/urls/time_tracking.py`
- [X] T073 [US5] Add composite indexes needed for p95 < 1.5 s (verify against `data-model.md` `TimeEntry` indexes) and a seed management command for 2 M entries in `apps/api/plane/db/management/commands/seed_time_entries.py`; record the measured p95 in the PR description
- [X] T074 [US5] Log report latency and cache reuse events (FR-045) in `apps/api/plane/utils/time_tracking/reports.py`
- [X] T075 [P] [US5] Reports MobX store in `apps/web/store/time-tracking/reports.store.ts`
- [X] T076 [US5] Reports page (three built-ins, custom builder, saved list, shareable link, "as of" time, label-overlap note, money columns only when privileged) in `apps/web/components/time-tracking/reports/` and the `/:workspaceSlug/time/reports` route page
- [X] T077 [P] [US5] Add report strings to `packages/i18n/src/locales/*/time-tracking.json` and run `sync:check`

---

## Phase 8: User Story 6 - Billing and payout exports (Priority: P2)

**Goal**: Approved-only billing and payout CSVs, recorded, sent marker, time-limited delivery.

**Independent Test**: Approve a week, run a billing export for its client/month; only approved billable entries appear.

### Tests for User Story 6

- [X] T078 [P] [US6] Unit tests for export generation (approved only, billable only for billing, per-currency payout files, "needs rate" rows, formula-injection neutralization for `=`, `+`, `-`, `@`, Xero column mapping) in `apps/api/plane/tests/unit/time_tracking/test_exports.py`
- [X] T079 [P] [US6] Contract tests for exports (privileged only, requester-only download, short-lived URL, mark-sent blocks reopen and freezes figures) in `apps/api/plane/tests/contract/time_tracking/test_exports.py`

### Implementation for User Story 6

- [X] T080 [US6] Implement export generation task (live data, rates as of generation, `sanitize_csv_value` from `apps/api/plane/utils/csv_utils.py`, upload to asset storage, record `TimeExport` per `data-model.md` `TimeExport.kind`, `TimeExport.period`, `TimeExport.scope`, `TimeExport.currency`, link covered weeks via `TimeExportWeek`) in `apps/api/plane/bgtasks/time_export_task.py`
- [X] T081 [US6] Export views: create (202), list, download (requester-only presigned URL), mark-sent (sets `data-model.md` `TimeExport.sent_at`) in `apps/api/plane/app/views/time_tracking/exports.py`; register URLs in `apps/api/plane/app/urls/time_tracking.py`
- [X] T082 [P] [US6] Exports MobX store in `apps/web/store/time-tracking/exports.store.ts`
- [X] T083 [US6] Exports page (billing/payout forms, history with who ran, download, mark as sent) in `apps/web/components/time-tracking/exports/` and the `/:workspaceSlug/time/exports` route page
- [X] T084 [P] [US6] Add export strings to `packages/i18n/src/locales/*/time-tracking.json` and run `sync:check`

---

## Phase 9: User Story 7 - Calendar suggestions (Priority: P3)

**Goal**: ICS feed connection with SSRF-safe fetching, suggestions, conversion to entries.

**Independent Test**: Connect a feed with two events (one with `KF-142`); one pre-filled suggestion; convert it; entry appears and suggestion is not re-offered.

### Tests for User Story 7

- [X] T085 [P] [US7] Unit tests for ICS parsing (recurrence expansion, all-day and free events skipped, current + previous week only, dedupe by `(feed, UID, recurrence start)`, identifier pre-fill honoring access) in `apps/api/plane/tests/unit/time_tracking/test_calendar_parse.py`
- [X] T086 [P] [US7] Unit/contract tests for fetch safety (private/loopback/link-local/metadata refused before request, allow-list hosts and CIDRs, redirect hops cannot escape, 20 s / 5 MB / 5 redirects, excerpt only when address was permitted, URL never echoed) in `apps/api/plane/tests/unit/time_tracking/test_calendar_fetch.py`
- [X] T087 [P] [US7] Contract tests for feed and suggestion endpoints (host-only response, sync throttle 429, `address_not_allowed`, `feed_unreachable`, owner-only suggestions, convert locked by approval, disabled workspace setting) in `apps/api/plane/tests/contract/time_tracking/test_calendar.py`

### Implementation for User Story 7

- [X] T088 [US7] Verify `pinned_fetch_following_redirects` semantics in `apps/api/plane/utils/url_security.py`; if the allow-list is applied to all hops, extend the helper so a hop leaving an allowed internal host must pass the public rule (FR-019)
- [X] T089 [P] [US7] Add Fernet encryption helper (key derived from `SECRET_KEY`; reuse the existing instance-config helper in `apps/api/plane/license/utils/` if present) in `apps/api/plane/utils/encryption.py` for `data-model.md` `CalendarFeed.url_encrypted`
- [X] T090 [US7] Implement fetch, parse and suggestion upsert in `apps/api/plane/utils/time_tracking/calendar.py` (stores `data-model.md` `CalendarFeed.last_error_excerpt` only for permitted addresses; generic reason otherwise)
- [X] T091 [US7] Calendar sync Celery task (per-feed, failure counter, pause at 10 failures with notification, skip feeds not opened for 7 days, skip when workspace setting off) in `apps/api/plane/bgtasks/calendar_sync_task.py` and add the `*/15` beat entry in `apps/api/plane/celery.py`
- [X] T092 [US7] Calendar views: feed GET/PUT/DELETE (host only), sync (1/min throttle via cache key), suggestions list, assign work item, convert (via lock helper) in `apps/api/plane/app/views/time_tracking/calendar.py`; register URLs in `apps/api/plane/app/urls/time_tracking.py`
- [X] T093 [US7] Delete feeds and suggestions when a member leaves or is deactivated in the workspace-member removal path under `apps/api/plane/app/views/workspace/`
- [X] T094 [US7] Record `last_opened_at` when the timesheet is opened in `apps/api/plane/app/views/time_tracking/timesheet.py`; log calendar sync-failure metric (FR-045)
- [X] T095 [P] [US7] Calendar MobX store in `apps/web/store/time-tracking/calendar.store.ts`
- [X] T096 [US7] Calendar panel (connect, host, last synced, Sync now, status + plain-text excerpt, disconnect) and grey suggestion chips with convert/assign in `apps/web/components/time-tracking/calendar/` and the timesheet grid
- [X] T097 [P] [US7] Add calendar strings to `packages/i18n/src/locales/*/time-tracking.json` and run `sync:check`

---

## Phase 10: User Story 8 - Workspace and project settings (Priority: P3)

**Goal**: Admin settings for approver, rounding, calendar controls; project client and billable default; instance flag.

**Independent Test**: Set rounding to 15 and log 7 minutes → 15; set a default approver and submit a week whose main project has no lead.

### Tests for User Story 8

- [X] T098 [P] [US8] Contract tests for time-settings (admin-only write, non-admin refusal, rounding applied on save, flag-off 404 everywhere, default approver removed falls back to admins, project switch off keeps data reportable) in `apps/api/plane/tests/contract/time_tracking/test_settings.py`

### Implementation for User Story 8

- [X] T099 [US8] Implement `GET/PATCH workspaces/<slug>/time-settings/` (validation per `data-model.md` `WorkspaceTimeSettings.rounding_minutes` and `WorkspaceTimeSettings.network_calendar_hosts`) in `apps/api/plane/app/views/time_tracking/settings.py`; register URL
- [X] T100 [US8] Expose `client_name` and `billable_by_default` on the existing project update endpoint/serializer in `apps/api/plane/app/serializers/project.py` (project admin only)
- [X] T101 [P] [US8] Settings → Time tracking page (default approver, rounding, calendar toggle, network servers list) in `apps/web/components/settings/time-tracking/` and the workspace settings route
- [X] T102 [P] [US8] Client name and "Billable by default" fields in Project settings → Features next to the Time tracking toggle in `apps/web/components/` project features
- [X] T103 [P] [US8] Add settings strings to `packages/i18n/src/locales/*/time-tracking.json` and run `sync:check`

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T104 [P] Add adoption and approval-latency metric events (FR-045) in `apps/api/plane/utils/time_tracking/approval.py` and entry creation views
- [X] T105 [P] Whole-surface privacy sweep contract test iterating every registered time-tracking URL as plain member / billing manager / admin (SC-004, SC-006) in `apps/api/plane/tests/contract/time_tracking/test_privacy_sweep.py`
- [X] T106 Run `cd apps/api && uv run python manage.py makemigrations --check` and `uv run ruff check .`; confirm `migrations_lockfile.txt` matches
- [X] T107 Run `pnpm check` and `pnpm --filter=@plane/i18n sync:check`; fix findings with `pnpm fix`
- [ ] T108 Run the backend suite `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k time_tracking`
- [ ] T109 Walk through every scenario in `specs/001-time-tracking/quickstart.md` including the 2 M-entry p95 measurement

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all user stories → **Polish (11)**.
- Within Phase 2: T005–T008 → T009; T010–T015, T017, T018 parallel after models; T013 needs T007.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. No story dependencies.
- **US2 (P1)**: after Phase 2; shares entry logic with US1 (T023) but is testable alone with entries created via the grid.
- **US3 (P1)**: after Phase 2; needs timesheets from US2 (T037) to submit, so run after US2.
- **US4 (P2)**: after Phase 2; independent. T064 extends US1 serializers.
- **US5 (P2)**: after Phase 2; needs rates (US4 T062) for money columns and approval status (US3) for the approved filter.
- **US6 (P2)**: needs US3 (approval) and US4 (rates).
- **US7 (P3)**: after Phase 2; conversion needs US1 entry creation and US2 grid.
- **US8 (P3)**: after Phase 2; T099 feeds rounding already used by T011 (defaults work without it).

### Within Each Story

Tests first (must fail) → models/serializers → services → views → URLs → web stores → UI → i18n.

### Parallel Opportunities

- Setup: T002–T004 in parallel.
- Foundational: T010, T011, T012, T014, T015, T017, T018 in parallel.
- After Phase 2, US1 and US4 can run in parallel; US2 follows US1 closely; US7 and US8 backend work can proceed alongside US5/US6.
- All test tasks within a story are [P]; stores/i18n tasks are [P] against backend work.

## Parallel Example: User Story 1

```text
Task: T019 Contract tests for entries in apps/api/plane/tests/contract/time_tracking/test_time_entries.py
Task: T020 Contract tests for timer in apps/api/plane/tests/contract/time_tracking/test_timer.py
Task: T021 Contract test for public API in apps/api/plane/tests/contract/time_tracking/test_public_time_entries.py
Task: T029 TS duration helper in apps/web/components/time-tracking/duration.ts
Task: T030 Timer/entries stores in apps/web/store/time-tracking/
```

## Implementation Strategy

### MVP First

1. Phase 1 + Phase 2.
2. Phase 3 (US1) → validate with quickstart scenario 1 → demo.
3. Add US2 → US3 to complete the P1 loop (log → submit → approve).

### Incremental Delivery

P1 (US1–US3) → P2 (US4 rates → US5 reports → US6 exports) → P3 (US7 calendar, US8 settings; defaults let earlier stories work without US8). Keep the instance flag `ENABLE_TIME_TRACKING` as the rollout switch.

## Notes

- Every write path to a week (entries, timer stop, calendar convert, API, import) MUST go through the lock helper from T013.
- Every read path MUST take `ViewerScope`; never add rate fields to unprivileged serializers.
- Never hand-edit `apps/api/migrations_lockfile.txt`.
- Commit after each task or logical group.
