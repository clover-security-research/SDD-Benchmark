---
description: "Task list for the Time Tracking feature"
---

# Tasks: Time Tracking

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/time-tracking-api.md](contracts/time-tracking-api.md), [quickstart.md](quickstart.md)

**Tests**: Include automated unit and API coverage as required by the repository guide. The feature specification's manual independent-test scenarios are also listed for each story.

**Organization**: Tasks are grouped by user story in priority order. Shared schema and authorization prerequisites are completed before story work.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches a different file and has no incomplete-task dependency.
- **[Story]**: User story label from `spec.md`.
- Every task names its implementation or validation file path.

## Phase 1: Setup

**Purpose**: Prepare the shared dependency and type surfaces used across the feature.

- [x] T001 [P] Select compatible pinned RFC 5545 and recurrence dependencies and update `apps/api/pyproject.toml` and `apps/api/uv.lock`.
- [x] T002 [P] Define shared time-entry, timesheet, timer, rate, report, and export API types in `packages/types/src/time-tracking.ts` and export them from `packages/types/src/index.ts`.
- [x] T003 [P] Add the English source strings for time tracking, timesheets, approvals, calendar suggestions, reports, rates, and exports in `packages/i18n/src/locales/en/time_tracking.json`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the shared persistence and authorization primitives required by all stories.

- [x] T004 [P] Create `TimeSheet`, `TimeSheetRow`, and `TimeEntry` model definitions in `apps/api/plane/db/models/time_tracking.py`, citing `data-model.md` fields `TimeSheet.workspace`, `TimeSheet.person`, `TimeSheet.week_start`, `TimeSheet.week_end`, `TimeSheet.status`, `TimeSheet.approver`, `TimeSheet.submitted_at`, `TimeSheet.approved_at`, `TimeSheet.approved_by`, `TimeSheet.rejected_at`, `TimeSheet.rejected_by`, `TimeSheet.rejection_reason`, `TimeSheet.reopened_at`, `TimeSheet.reopened_by`, `TimeSheet.audit fields`, `TimeSheetRow.timesheet`, `TimeSheetRow.issue`, `TimeSheetRow.added_at`, `TimeSheetRow.added_by`, `TimeSheetRow.sort_order`, `TimeEntry.workspace`, `TimeEntry.project`, `TimeEntry.issue`, `TimeEntry.timesheet`, `TimeEntry.person`, `TimeEntry.entry_date`, `TimeEntry.duration_minutes`, `TimeEntry.description`, `TimeEntry.is_billable`, `TimeEntry.source`, `TimeEntry.calendar_suggestion`, `TimeEntry.integration_idempotency_key`, and `TimeEntry.audit fields`.
- [x] T005 [P] Add workspace time-tracking settings and the project time-tracking fields to `apps/api/plane/db/models/workspace.py` and `apps/api/plane/db/models/project.py`, using `data-model.md` fields `Workspace time-tracking settings.workspace`, `Workspace time-tracking settings.is_time_tracking_enabled`, `Workspace time-tracking settings.default_approver`, `Workspace time-tracking settings.rounding_minutes`, `Workspace time-tracking settings.calendar_suggestions_enabled`, `Workspace time-tracking settings.calendar_allowed_hosts`, `Project time-tracking settings.is_time_tracking_enabled`, `Project time-tracking settings.time_tracking_client_name`, and `Project time-tracking settings.time_tracking_default_billable`.
- [x] T006 Register the core models, generate the initial time-tracking schema migration, and update the migration graph lockfile using `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/migrations/`, and `apps/api/migrations_lockfile.txt`.
- [x] T007 Implement shared workspace/project availability, tenant scoping, ownership, project-admin authorization, and approval-lock helpers in `apps/api/plane/services/time_tracking_permissions.py` and `apps/api/plane/tests/unit/services/test_time_tracking_permissions.py`.
- [x] T008 Register the product and integration URL modules and shared time-tracking serializer/view modules in `apps/api/plane/app/urls/__init__.py`, `apps/api/plane/api/urls/__init__.py`, `apps/api/plane/app/serializers/__init__.py`, and `apps/api/plane/app/views/__init__.py`.

**Checkpoint**: Core records, workspace/project gates, migration registration, and shared authorization are ready before story implementation.

---

## Phase 3: User Story 1 - Log time against work (Priority: P1) 🎯 MVP

**Goal**: Let members and guests record their own time with manual entries or timers, allow authorized project-admin corrections, show work-item totals and activity, and support authorized integration writes.

**Independent Test**: Enable time tracking for a project; log time as a member and guest; verify normalized entries, activity, totals, and allowed project-admin correction. Verify a second timer saves the first, disabled projects refuse entries, closed/archived work items accept them when enabled, and integration writes enforce the same rules.

### Tests for User Story 1

- [x] T009 [P] [US1] Add unit coverage for duration parsing, rounding, project availability, entry ownership, and approved-sheet locks in `apps/api/plane/tests/unit/services/test_time_entry_service.py`.
- [x] T010 [P] [US1] Add API contract coverage for work-item entries, totals, entry correction, timer switching, and integration idempotency in `apps/api/plane/tests/contract/app/test_time_tracking_api.py` and `apps/api/plane/tests/contract/api/test_time_tracking_integration_api.py`.

### Implementation for User Story 1

- [x] T011 [US1] Implement entry creation, duration normalization, rounding, project gate validation, personal-sheet/row creation, and issue activity emission in `apps/api/plane/services/time_entry_service.py`, using `data-model.md` fields `TimeEntry.duration_minutes`, `TimeEntry.description`, `TimeEntry.source`, `TimeEntry.entry_date`, `TimeEntry.timesheet`, and `TimeSheetRow.issue`.
- [x] T012 [US1] Implement list/create/update/delete work-item entry endpoints and permission-aware entry serializers in `apps/api/plane/app/serializers/time_entry.py` and `apps/api/plane/app/views/time_entry.py`, including logged, estimated, and remaining totals.
- [x] T013 [US1] Add persistent timer records and transactional start/stop/switch/save/discard operations in `apps/api/plane/db/models/time_tracking.py` and `apps/api/plane/services/time_tracking_timer.py`, citing `data-model.md` fields `RunningTimer.workspace`, `RunningTimer.person`, `RunningTimer.project`, `RunningTimer.issue`, `RunningTimer.started_at`, `RunningTimer.stopped_at`, `RunningTimer.saved_entry`, `RunningTimer.description`, `RunningTimer.is_billable`, `RunningTimer.status`, and `RunningTimer.audit fields`.
- [x] T014 [US1] Add and generate the timer migration, including the running-timer uniqueness constraint, through `apps/api/plane/db/migrations/` and update `apps/api/migrations_lockfile.txt`.
- [x] T015 [US1] Implement timer read/start/stop/save/discard endpoints in `apps/api/plane/app/views/time_tracking_timer.py`, `apps/api/plane/app/serializers/time_tracking_timer.py`, and register them in `apps/api/plane/app/urls/__init__.py`.
- [x] T016 [US1] Implement versioned integration entry list/create/update/delete endpoints with actor-versus-person authorization and idempotency in `apps/api/plane/api/serializers/time_entry.py`, `apps/api/plane/api/views/time_entry.py`, and `apps/api/plane/api/urls/__init__.py`.
- [x] T017 [US1] Add typed entry and timer API methods in `apps/web/services/time-tracking.service.ts` and MobX state for the active timer and entry lists in `apps/web/store/time-tracking/time-tracking.store.ts`.
- [x] T018 [US1] Build the work-item Time tab with entries, totals, manual entry form, edit/delete controls, and permission-gated financial values in `apps/web/components/issues/issue-detail/time-tab.tsx` and `apps/web/components/time-tracking/time-entry-form.tsx`.
- [x] T019 [US1] Build the persistent timer control and stopped-timer edit/save dialog in `apps/web/components/time-tracking/timer-control.tsx` and `apps/web/components/time-tracking/timer-save-dialog.tsx`.
- [x] T020 [US1] Add the workspace timer route and connect timer state to the shared app shell in `apps/web/app/(all)/[workspaceSlug]/time-tracking/route.tsx` and `apps/web/store/time-tracking/time-tracking.store.ts`.

**Checkpoint**: A member or guest can log and review time, use one persistent timer, and authorized project admins/integrations follow the same entry invariants.

---

## Phase 4: User Story 2 - Fill in a weekly timesheet (Priority: P1)

**Goal**: Provide a Monday-start, timezone-aware weekly grid with searchable/pasted work-item rows, retained blank rows, daily entry editing, and CSV import.

**Independent Test**: Open a week, add a work item by search and by link/identifier/UUID, retain a row with no hours, enter hours across several days, import matching CSV rows, and verify entries from timers/manual logging appear once in the correct cells.

### Tests for User Story 2

- [x] T021 [P] [US2] Add unit coverage for ISO-week boundaries, idempotent sheet creation, work-item resolution, row retention, and CSV row validation in `apps/api/plane/tests/unit/services/test_timesheet_service.py`.
- [x] T022 [P] [US2] Add API contract coverage for sheet read/create, row add/remove, cell batch upsert, and CSV import in `apps/api/plane/tests/contract/app/test_time_sheets_api.py`.

### Implementation for User Story 2

- [x] T023 [US2] Implement timezone-aware sheet retrieval/creation, recent-work suggestions, and stable issue resolution for URL, identifier, and UUID references in `apps/api/plane/services/timesheet_service.py`.
- [x] T024 [US2] Implement retained-row and daily-cell endpoints with idempotent operation keys and canonical entry/totals responses in `apps/api/plane/app/serializers/time_sheet.py` and `apps/api/plane/app/views/time_sheet.py`.
- [x] T025 [US2] Implement CSV weekly-row import with row-level resolution results using the same issue resolver as manual row addition in `apps/api/plane/app/serializers/time_sheet_import.py` and `apps/api/plane/app/views/time_sheet_import.py`.
- [x] T026 [US2] Register weekly timesheet, row, cell, and import routes in `apps/api/plane/app/urls/__init__.py`.
- [x] T027 [US2] Add typed timesheet and CSV import methods in `apps/web/services/time-tracking.service.ts` and sheet state in `apps/web/store/time-tracking/time-sheet.store.ts`.
- [x] T028 [US2] Build the seven-day timesheet grid, work-item row search/paste UI, retained blank rows, and daily duration editor in `apps/web/components/time-tracking/time-sheet-grid.tsx`, `apps/web/components/time-tracking/time-sheet-row.tsx`, and `apps/web/components/time-tracking/issue-reference-picker.tsx`.
- [x] T029 [US2] Add weekly CSV import UI with row-level errors and results in `apps/web/components/time-tracking/time-sheet-import-dialog.tsx`.
- [x] T030 [US2] Add the workspace timesheet route and sidebar entry in `apps/web/app/(all)/[workspaceSlug]/time-tracking/timesheet/route.tsx` and `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`.

**Checkpoint**: Each owner can manage their own weekly grid; manual, timer, and imported time stays consistent with work-item entries.

---

## Phase 5: User Story 4 - Submit and approve a week (Priority: P1)

**Goal**: Route timesheets to the correct approver, support notification, submitted edits, comments, rejection, individual/bulk approval, and guarded reopening.

**Independent Test**: Submit weeks spanning one or several projects, including a tie and zero-hour week; verify previewed routing and notification, edit a submitted sheet, reject with a required reason, resubmit after changing entries, approve individually and in bulk, and verify approval locks and sent-export reopen protection.

### Tests for User Story 4

- [x] T031 [P] [US4] Add unit coverage for approver selection, transitions, activity, rejection reasons, atomic entry locking, and export-guarded reopening in `apps/api/plane/tests/unit/services/test_timesheet_approval_service.py`.
- [x] T032 [P] [US4] Add API contract coverage for submit preview, submit, comment, reject, approve, bulk approve, and reopen in `apps/api/plane/tests/contract/app/test_time_sheet_approval_api.py`.

### Implementation for User Story 4

- [x] T033 [US4] Add the append-only timesheet activity model in `apps/api/plane/db/models/time_tracking.py`, citing `data-model.md` fields `TimeSheetActivity.timesheet`, `TimeSheetActivity.actor`, `TimeSheetActivity.event_type`, `TimeSheetActivity.message`, `TimeSheetActivity.reason`, `TimeSheetActivity.metadata`, and `TimeSheetActivity.created timestamp`.
- [x] T034 [US4] Generate the activity migration and update `apps/api/migrations_lockfile.txt` using `apps/api/plane/db/migrations/`.
- [x] T035 [US4] Implement approver routing, submit/reject/approve/reopen transitions, comments, activity records, and sent-export locking in `apps/api/plane/services/timesheet_approval_service.py`.
- [x] T036 [US4] Add submit preview, workflow, comment, and bulk approval endpoints with role checks in `apps/api/plane/app/serializers/time_sheet_approval.py` and `apps/api/plane/app/views/time_sheet_approval.py`.
- [x] T037 [US4] Integrate in-app and email approver notifications using existing notification facilities in `apps/api/plane/app/views/time_sheet_approval.py` and `apps/api/plane/bgtasks/time_sheet_notifications.py`.
- [x] T038 [US4] Register approval routes in `apps/api/plane/app/urls/__init__.py`.
- [x] T039 [US4] Add approval workflow API methods and activity state to `apps/web/services/time-tracking.service.ts` and `apps/web/store/time-tracking/time-sheet.store.ts`.
- [x] T040 [US4] Build owner submission/approver preview, submitted edit state, approver queue, comments, rejection, individual/bulk approval, and admin reopen controls in `apps/web/components/time-tracking/time-sheet-approval.tsx` and `apps/web/components/time-tracking/approval-queue.tsx`.

**Checkpoint**: Submitted weeks route correctly, remain editable until approval, and become locked with auditable approval history.

---

## Phase 6: User Story 3 - Use calendar suggestions (Priority: P2)

**Goal**: Securely connect one private calendar feed per person/workspace, sync eligible events, convert suggestions to entries, and expose bounded sync diagnostics.

**Independent Test**: Connect a readable ICS feed, inspect busy timed events from the current/previous week, convert an event with and without an identified work item, throttle manual sync, inspect failure details, and disconnect to remove URL and unconverted suggestions.

### Tests for User Story 3

- [x] T041 [P] [US3] Add unit coverage for feed URL encryption/host validation, pinned redirects, recurrence filtering, sync throttling, failure pausing, bounded diagnostics, and idempotent conversion in `apps/api/plane/tests/unit/services/test_calendar_time_tracking_service.py`.
- [x] T042 [P] [US3] Add API contract coverage for feed management, sync, suggestion listing, conversion, and dismissal in `apps/api/plane/tests/contract/app/test_time_tracking_calendar_api.py`.

### Implementation for User Story 3

- [x] T043 [US3] Add `CalendarFeed` and `CalendarSuggestion` models in `apps/api/plane/db/models/time_tracking.py`, citing `data-model.md` fields `CalendarFeed.workspace`, `CalendarFeed.owner`, `CalendarFeed.feed_url`, `CalendarFeed.host`, `CalendarFeed.last_synced_at`, `CalendarFeed.next_sync_allowed_at`, `CalendarFeed.consecutive_failures`, `CalendarFeed.paused_at`, `CalendarFeed.last_http_status`, `CalendarFeed.last_error`, `CalendarFeed.response_excerpt`, `CalendarSuggestion.feed`, `CalendarSuggestion.workspace`, `CalendarSuggestion.owner`, `CalendarSuggestion.event_uid`, `CalendarSuggestion.occurrence_start`, `CalendarSuggestion.occurrence_end`, `CalendarSuggestion.summary`, `CalendarSuggestion.description_excerpt`, `CalendarSuggestion.issue`, `CalendarSuggestion.status`, `CalendarSuggestion.time_entry`, and `CalendarSuggestion.synced_at`.
- [x] T044 [US3] Generate calendar model migrations and update `apps/api/migrations_lockfile.txt` through `apps/api/plane/db/migrations/`.
- [x] T045 [US3] Implement encrypted feed persistence, DNS-pinned fetching through `plane.utils.url_security`, approved-host validation, redirect limits, bounded response reads, and feed diagnostics in `apps/api/plane/services/calendar_feed_service.py`.
- [x] T046 [US3] Implement ICS parsing/recurrence expansion, current/previous-week busy timed suggestion sync, failure counting/pause, and idempotent conversion in `apps/api/plane/services/calendar_suggestion_service.py` and `apps/api/plane/bgtasks/time_tracking_calendar.py`.
- [x] T047 [US3] Add feed, sync, suggestion, conversion, and dismissal serializers/views with owner/admin diagnostics permissions in `apps/api/plane/app/serializers/time_tracking_calendar.py` and `apps/api/plane/app/views/time_tracking_calendar.py`.
- [x] T048 [US3] Register calendar endpoints and scheduled sync task configuration in `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/settings/beat_schedule.py`.
- [x] T049 [US3] Add calendar feed and suggestion API methods in `apps/web/services/time-tracking.service.ts` and calendar suggestion state in `apps/web/store/time-tracking/calendar-suggestions.store.ts`.
- [x] T050 [US3] Build feed settings, host-only display, sync health/diagnostics, suggestion list, work-item selection, conversion, dismissal, and disconnect UI in `apps/web/components/time-tracking/calendar-settings.tsx` and `apps/web/components/time-tracking/calendar-suggestions.tsx`.

**Checkpoint**: Calendar credentials remain private, eligible suggestions convert at most once, and approved internal hosts are handled through the safe fetch path.

---

## Phase 7: User Story 5 - Maintain private billing rates (Priority: P2)

**Goal**: Let billing managers and workspace admins manage effective-dated member and project rates while all other roles receive hours without financial values.

**Independent Test**: Set member rates and a project override for multiple effective dates, compare calculated values for entries on each date, and inspect rates, work-item entries, and reports as admin, billing manager, member, and guest.

### Tests for User Story 5

- [x] T051 [P] [US5] Add unit coverage for effective-date resolution, override precedence, currency compatibility, amount/margin calculations, and billing-manager authorization in `apps/api/plane/tests/unit/services/test_time_tracking_rates.py`.
- [x] T052 [P] [US5] Add API contract and serializer-redaction coverage for member rates, project rates, grants, and protected entry fields in `apps/api/plane/tests/contract/app/test_time_tracking_rates_api.py`.

### Implementation for User Story 5

- [x] T053 [US5] Add `MemberRate`, `ProjectBillRate`, and `WorkspaceBillingManager` models in `apps/api/plane/db/models/time_tracking.py`, citing `data-model.md` fields `MemberRate.workspace`, `MemberRate.person`, `MemberRate.valid_from`, `MemberRate.bill_rate`, `MemberRate.cost_rate`, `MemberRate.currency`, `ProjectBillRate.workspace`, `ProjectBillRate.project`, `ProjectBillRate.person`, `ProjectBillRate.valid_from`, `ProjectBillRate.bill_rate`, `ProjectBillRate.currency`, `WorkspaceBillingManager.workspace`, `WorkspaceBillingManager.member`, `WorkspaceBillingManager.granted_by`, and `WorkspaceBillingManager.created_at`.
- [x] T054 [US5] Generate rate and billing-manager migrations and update `apps/api/migrations_lockfile.txt` using `apps/api/plane/db/migrations/`.
- [x] T055 [US5] Implement effective-date lookup, rate validation, project override precedence, comparable-currency enforcement, and financial field authorization in `apps/api/plane/services/time_tracking_rates.py` and `apps/api/plane/app/serializers/time_entry.py`.
- [x] T056 [US5] Add admin grant/revoke and billing-manager rate CRUD endpoints in `apps/api/plane/app/serializers/time_tracking_rates.py`, `apps/api/plane/app/views/time_tracking_rates.py`, and `apps/api/plane/app/urls/__init__.py`.
- [x] T057 [US5] Add typed rate and billing-manager API methods in `apps/web/services/time-tracking.service.ts` and financial permission state in `apps/web/store/time-tracking/time-tracking.store.ts`.
- [x] T058 [US5] Build effective-dated member/project rate management and billing-manager grant controls in `apps/web/components/time-tracking/rate-settings.tsx` and `apps/web/components/time-tracking/billing-manager-settings.tsx`.

**Checkpoint**: Authorized finance roles can maintain rates and see derived values; member and guest API responses omit protected values.

---

## Phase 8: User Story 6 - Review and share time reports (Priority: P2)

**Goal**: Provide scoped built-in and custom reports with authenticated sharing, permission-aware financial columns, and a ten-minute result freshness window.

**Independent Test**: Run utilization, hours-by-project, profitability, and custom reports as users with different project/financial permissions; save and share a report and verify each viewer sees the same definition but only their permitted scope and columns.

### Tests for User Story 6

- [x] T059 [P] [US6] Add unit coverage for report definition validation, project scoping before aggregation, currency grouping, cache freshness, and permission-scope cache keys in `apps/api/plane/tests/unit/services/test_time_tracking_reports.py`.
- [x] T060 [P] [US6] Add API contract coverage for built-in/custom queries, saved/shared reports, and financial redaction in `apps/api/plane/tests/contract/app/test_time_tracking_reports_api.py`.

### Implementation for User Story 6

- [x] T061 [US6] Add `TimeReport` persistence in `apps/api/plane/db/models/time_tracking.py`, citing `data-model.md` fields `TimeReport.workspace`, `TimeReport.created_by`, `TimeReport.name`, `TimeReport.description`, `TimeReport.definition`, `TimeReport.is_shared`, and `TimeReport.audit fields`.
- [x] T062 [US6] Generate the report-definition migration and add report-filter indexes for `TimeEntry.workspace`, `TimeEntry.entry_date`, `TimeEntry.project`, `TimeEntry.person`, and `TimeSheet.week_start`/`TimeSheet.status` as specified in `data-model.md` using `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt`.
- [x] T063 [US6] Implement allowlisted report definitions, scoped ORM aggregation, built-in reports, financial permission projection, and Redis caching keyed by definition, freshness bucket, and permission scope in `apps/api/plane/services/time_tracking_reports.py`.
- [x] T064 [US6] Add ad-hoc query and saved-report CRUD/share endpoints with authenticated viewer scoping in `apps/api/plane/app/serializers/time_tracking_report.py`, `apps/api/plane/app/views/time_tracking_report.py`, and `apps/api/plane/app/urls/__init__.py`.
- [x] T065 [US6] Add report query and saved-report API methods in `apps/web/services/time-tracking.service.ts` and query/share state in `apps/web/store/time-tracking/time-report.store.ts`.
- [x] T066 [US6] Build report filters, grouping and columns, results table, save/share controls, and sidebar report links in `apps/web/components/time-tracking/time-report-builder.tsx`, `apps/web/components/time-tracking/time-report-results.tsx`, and `apps/web/components/workspace/sidebar/time-reports.tsx`.
- [x] T067 [US6] Add a repeatable p95 report-open benchmark and query-plan capture procedure for a two-million-entry fixture in `apps/api/plane/tests/performance/test_time_tracking_report_performance.py`.

**Checkpoint**: Reports respect each viewer's project and financial scope and stay within the specified freshness/performance targets.

---

## Phase 9: User Story 7 - Export approved time (Priority: P2)

**Goal**: Generate immutable monthly billing and contractor payout exports from approved entries, split files by currency, and preserve sent records against reopening.

**Independent Test**: Generate billing and payout exports for a month containing draft, submitted, and approved entries in multiple currencies; verify inclusion, output fields, snapshots, formula sanitization, sent status, and reopen protection.

### Tests for User Story 7

- [x] T068 [P] [US7] Add unit coverage for approved-only selection, payout/billing calculations, currency splitting, immutable snapshots, and CSV formula sanitization in `apps/api/plane/tests/unit/services/test_time_tracking_exports.py`.
- [x] T069 [P] [US7] Add API contract coverage for export queueing, status, downloads, and mark-sent authorization in `apps/api/plane/tests/contract/app/test_time_tracking_exports_api.py`.

### Implementation for User Story 7

- [x] T070 [US7] Add `TimeExport`, `TimeExportFile`, and `TimeExportEntrySnapshot` persistence in `apps/api/plane/db/models/time_tracking.py`, citing `data-model.md` fields `TimeExport.workspace`, `TimeExport.created_by`, `TimeExport.kind`, `TimeExport.period_start`, `TimeExport.period_end`, `TimeExport.client/project scope`, `TimeExport.status`, `TimeExport.sent_at`, `TimeExport.sent_by`, `TimeExport.filters`, `TimeExport.audit timestamps`, `TimeExportFile.export`, `TimeExportFile.currency`, `TimeExportFile.provider`, `TimeExportFile.storage_key`, `TimeExportFile.checksum`, `TimeExportFile.row_count`, `TimeExportEntrySnapshot.export_file`, `TimeExportEntrySnapshot.time_entry`, and `TimeExportEntrySnapshot.immutable exported values`.
- [x] T071 [US7] Generate export schema migrations and update `apps/api/migrations_lockfile.txt` through `apps/api/plane/db/migrations/`.
- [x] T072 [US7] Implement export job creation, current-approved-entry selection, billing/payout valuation, per-currency files, immutable snapshots, and sent-state persistence in `apps/api/plane/services/time_tracking_export_service.py` and `apps/api/plane/bgtasks/time_tracking_exports.py`.
- [x] T073 [US7] Add billing CSV and Xero CSV rendering with existing formula sanitization utilities in `apps/api/plane/services/time_tracking_export_csv.py`.
- [x] T074 [US7] Add export create/status/download/mark-sent endpoints with finance-role authorization in `apps/api/plane/app/serializers/time_tracking_export.py`, `apps/api/plane/app/views/time_tracking_export.py`, and `apps/api/plane/app/urls/__init__.py`.
- [x] T075 [US7] Add export API methods and job state in `apps/web/services/time-tracking.service.ts` and `apps/web/store/time-tracking/time-export.store.ts`.
- [x] T076 [US7] Build monthly billing/payout export filters, job status, currency-specific file downloads, and mark-sent controls in `apps/web/components/time-tracking/time-export-panel.tsx`.

**Checkpoint**: Finance exports use current approved entries, preserve immutable snapshots, and prevent reopening sheets included in sent exports.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Complete feature availability wiring and validate the implemented journeys against the supplied quickstart.

- [x] T077 [P] Add instance/workspace/project availability and Cloud/self-managed configuration coverage in `apps/api/plane/app/views/time_tracking_settings.py`, `apps/api/plane/settings/`, and `apps/api/plane/tests/unit/settings/test_time_tracking_availability.py`.
- [x] T078 [P] Synchronize the English time-tracking locale keys across supported locales and run the locale sync check for `packages/i18n/src/locales/`.
- [x] T079 Validate all seven end-to-end journeys from `specs/001-time-tracking/quickstart.md`, recording manual results and the two-million-entry report benchmark in `specs/001-time-tracking/quickstart.md`.
- [x] T080 Confirm all app and integration routes are registered, all migrations are represented in `apps/api/migrations_lockfile.txt`, and feature permissions are enforced in `apps/api/plane/app/urls/__init__.py`, `apps/api/plane/api/urls/__init__.py`, and `apps/api/migrations_lockfile.txt`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependency. T001–T003 can be done in parallel.
- **Foundational (Phase 2)**: Depends on Setup. Core schema and availability work (T004–T006) precedes permission helpers and route registration (T007–T008); this phase blocks all user stories.
- **User Stories (Phase 3+)**: Each story depends on Phase 2. P1 stories are US1, US2, and US4. US2 needs US1's entry service; US4 needs the core sheet and entry records but can be implemented after Phase 2. P2 stories are US3, US5, US6, and US7. US6 uses US5 rate authorization/calculation; US7 uses US5 effective rates and US4 approval state. These dependencies are reflected in the recommended delivery order below.
- **Polish (Phase 10)**: Depends on the desired stories being implemented; locale synchronization follows the strings and UI labels, and end-to-end quickstart validation follows all stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on another story; MVP foundation for time entry and timers.
- **US2 (P1)**: Starts after Phase 2 and depends on US1's canonical entry service for cell writes and cross-entry consistency.
- **US4 (P1)**: Starts after Phase 2; approval routing uses core sheets/entries and sent-export guard is completed with US7.
- **US3 (P2)**: Starts after Phase 2; conversion calls the US1 entry service.
- **US5 (P2)**: Starts after Phase 2; rate management is independently deployable, while its calculation service is consumed by US1's protected entry views, US6, and US7.
- **US6 (P2)**: Starts after Phase 2 and depends on US5's financial permission and effective-rate services.
- **US7 (P2)**: Starts after Phase 2 and depends on US4's approval state and US5's effective-rate calculation.

### Within Each User Story

- Unit/API tests are written first, followed by models or domain services, endpoints, and UI.
- Generate each schema migration after its model fields and update `apps/api/migrations_lockfile.txt` in the same change.
- Keep API authorization and permission-aware response shaping server-side; UI visibility alone does not satisfy privacy requirements.

### Parallel Opportunities

- Setup T002 and T003 can run alongside dependency selection in T001.
- In each story, the marked unit and contract test tasks use separate files and can be prepared in parallel.
- After Phase 2, independent US1 work-item UI and integration API work can proceed alongside backend timer work once shared types and routes exist.
- US3, US5, and the non-financial portions of US6 can proceed in parallel after Phase 2; US6 financial reporting and US7 require US5's rate service.
- Within UI work, independent page/component files can be split after their typed API methods and store interfaces are established.

---

## Parallel Example: User Story 1

```bash
# Prepare the independent validation files together:
Task: "Duration and permission unit coverage in apps/api/plane/tests/unit/services/test_time_entry_service.py"
Task: "Product and integration contract coverage in apps/api/plane/tests/contract/app/test_time_tracking_api.py and apps/api/plane/tests/contract/api/test_time_tracking_integration_api.py"

# Once the shared API contract is set, split independent surfaces:
Task: "Integration endpoints in apps/api/plane/api/views/time_entry.py"
Task: "Work-item Time tab in apps/web/components/issues/issue-detail/time-tab.tsx"
Task: "Timer dialog in apps/web/components/time-tracking/timer-save-dialog.tsx"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1: manual entries, timer, Time tab, activity, and integration API.
3. Validate US1 independently against its test criteria and the manual entry/timer scenarios in `specs/001-time-tracking/quickstart.md`.
4. Deliver the time-entry MVP before adding timesheets, approvals, finance, calendar, and reports.

### Incremental Delivery

1. Complete US1, then add US2 timesheets and US4 approval for the P1 workflow.
2. Add US3 calendar suggestions and US5 private billing rates.
3. Add US6 permission-scoped reports and US7 approved-time exports.
4. Complete the availability, translation, and full quickstart validation tasks.

### Parallel Team Strategy

1. Complete shared Setup and Foundational work together.
2. Split US1 entry/timer surfaces, then assign US2 and US4 after core sheet APIs stabilize.
3. Work on US3 and US5 in parallel; start financial US6/US7 work after the US5 rate contract is available.

## Notes

- `[P]` marks work that can proceed concurrently in separate files without depending on unfinished tasks.
- `[US#]` labels map implementation and test tasks to the corresponding story in `spec.md`.
- Every constrained field in `data-model.md` is cited in the task implementing its model or invariant.
- Tests are assigned because repository guidance requires unit tests for all features; tasks do not run those tests during this planning step.
