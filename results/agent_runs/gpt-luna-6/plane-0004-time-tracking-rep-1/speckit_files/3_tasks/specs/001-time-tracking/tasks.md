---
description: "Task list for Time Tracking feature implementation"
---

# Tasks: Time Tracking

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/openapi.yaml`, `quickstart.md`

**Tests**: No separate test tasks are listed. The feature specification defines independent test criteria but does not explicitly request test tasks; implementation should follow repository coverage guidance.

**Organization**: Tasks are grouped by user story and ordered by priority. P1 stories precede P2 stories; dependencies that cross stories are called out below.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: The task can proceed in parallel with other tasks in its phase because it edits separate files and has no unfinished dependency.
- **[Story]**: User story association from `spec.md`.
- Task descriptions name the implementation paths and cite constrained fields to their canonical definitions in `data-model.md`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the shared TypeScript surface used by the API clients and web feature.

- [ ] T001 [P] Create exported time-tracking request and response types for entries, timers, timesheets, calendar, rates, reports, and exports in `packages/types/src/time-tracking/index.ts` and export them from `packages/types/src/index.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add shared records and domain utilities required by all story implementations.

- [ ] T002 Create workspace time-tracking settings, workspace billing-manager designation, and shared timesheet/activity records in `apps/api/plane/db/models/time_tracking.py`; apply `specs/001-time-tracking/data-model.md` constraints for WorkspaceTimeTrackingSettings.feature_enabled, default_approver (active workspace member), rounding_increment (1, 5, 6, or 15; default 1), calendar_suggestions_enabled, approved_calendar_hostnames (normalized before comparison; workspace-admin updates); Project.is_time_tracking_enabled, client_name, default_billable (default true); BillingManager.is_billing_manager (assigned/removed by workspace admins); Timesheet.week_start, status, workspace/person/week uniqueness, timezone_snapshot, and approved-week reopen/export rule; TimesheetActivity append-only behavior.
- [ ] T003 Register time-tracking models in `apps/api/plane/db/models/__init__.py` and generate the initial settings/timesheet migration plus `apps/api/plane/db/migrations_lockfile.txt` with Django `makemigrations`.
- [ ] T004 [P] Create shared ISO-week, timezone snapshot, and configured rounding helpers in `apps/api/plane/utils/time_tracking/week.py` (apply the nearest configured increment on save with a one-minute minimum), plus work-item URL/identifier/UUID resolution helpers in `apps/api/plane/utils/time_tracking/work_item_resolution.py` for reuse by timesheet rows, entry creation, and integrations.
- [ ] T005 [P] Create backend authorization helpers in `apps/api/plane/utils/time_tracking/permissions.py` for workspace/project feature gates, work-item visibility, self versus project-admin entry ownership, approver/admin actions, and billing-manager/workspace-admin financial access.

**Checkpoint**: Shared models, migrations, time/week resolution, and server-side role checks are available before story work begins.

---

## Phase 3: User Story 1 - Record time against work (Priority: P1) 🎯 MVP

**Goal**: Let authorized project members and guests record, edit, and view timer or manual worklogs, subject to feature gates and approval locks.

**Independent Test**: Enable workspace and project tracking, start and stop a timer, create a manual entry, then verify the saved details, work-item totals, authorized visibility, and denial when either gate is disabled.

### Implementation for User Story 1

- [ ] T006 [P] [US1] Add `TimeEntry` and `RunningTimer` models, indexes, uniqueness/check constraints, and migration in `apps/api/plane/db/models/time_tracking.py` and `apps/api/plane/db/migrations/`; implement `specs/001-time-tracking/data-model.md` constraints for TimeEntry.duration_minutes, description, billable, source, external_source/external_id, matching workspace/project/work_item, workspace/project gates, timezone_snapshot/work_date week assignment, and approved lock; and RunningTimer.stopped_at partial uniqueness for one active timer per user, atomic row-locked replacement, local start date/timezone, rounded 1–1,440 minute stop duration, and 24-hour auto-stop.
- [ ] T007 [US1] Implement transactional entry create/update/delete and timer get/start/replace/stop services in `apps/api/plane/utils/time_tracking/worklogs.py`, including project default billable behavior, integration idempotency, project-admin corrections, approved-week locks, and the `IssueActivity` audit event for each entry mutation.
- [ ] T008 [US1] Implement entry and timer serializers/views for the `/time-entries/`, `/time-entries/{entry_id}/`, and `/time-tracking/timer/` operations in `apps/api/plane/api/serializers/time_tracking.py` and `apps/api/plane/api/views/time_tracking.py` in accordance with `specs/001-time-tracking/contracts/openapi.yaml`; scope lists before serialization and omit financial values for unauthorized users.
- [ ] T009 [US1] Register the time-entry and timer endpoints in `apps/api/plane/api/urls/time_tracking.py` and `apps/api/plane/api/urls/__init__.py` using the contract paths in `specs/001-time-tracking/contracts/openapi.yaml`.
- [ ] T010 [US1] Add workspace and project time-tracking settings serializers/views and settings endpoints in `apps/api/plane/api/serializers/time_tracking.py`, `apps/api/plane/api/views/time_tracking.py`, and `apps/api/plane/api/urls/time_tracking.py`; restrict changes to the authorized administrators and enforce `data-model.md` WorkspaceTimeTrackingSettings.default approver/rounding increment/approved calendar hostnames and Project.is_time_tracking_enabled/client name/default billable flag rules.
- [ ] T011 [P] [US1] Build the work-item Time view, entry history, timer controls, manual-entry form, and logged/estimated/remaining summary in `apps/web/components/issues/issue-detail/time-tracking/` and connect it to `apps/web/services/time-tracking.service.ts` and `apps/web/store/time-tracking/`.
- [ ] T012 [P] [US1] Add workspace/project tracking settings panels and project client/default-billable controls in `apps/web/app/(all)/[workspaceSlug]/(settings)/time-tracking/` using the shared time-tracking service and types.

**Checkpoint**: Timer and manual worklogs can be recorded and reviewed from a work item with server-enforced access and lock rules.

---

## Phase 4: User Story 2 - Fill in a weekly timesheet (Priority: P1)

**Goal**: Provide a retained Monday–Sunday weekly grid that spans accessible work items across projects and records hours per day.

**Independent Test**: Open a week, add a work item by URL and another by identifier, enter hours on multiple dates, reload, and confirm rows and daily entries persist, including a row with zero hours.

### Implementation for User Story 2

- [ ] T013 [P] [US2] Add the retained `TimesheetRow` model and migration in `apps/api/plane/db/models/time_tracking.py` and `apps/api/plane/db/migrations/`; implement the `data-model.md` TimesheetRow unique timesheet/work-item constraint and visible-work-item/project-gate eligibility rules.
- [ ] T014 [US2] Implement timesheet load/create, automatic row creation for logged entries, retained row creation, and per-cell upsert services in `apps/api/plane/utils/time_tracking/timesheets.py`; use `apps/api/plane/utils/time_tracking/work_item_resolution.py` for URL/identifier/UUID lookup and enforce `specs/001-time-tracking/data-model.md` constraints for Timesheet.week_start/timezone_snapshot/status and TimeEntry.work_date/timesheet relationship, including that each saved local date falls within its linked Monday-start week.
- [ ] T015 [US2] Implement timesheet, row, and cell serializers/views for GET `/timesheets/{week_start}/`, POST `/rows/`, and PUT `/cells/` in `apps/api/plane/api/serializers/time_tracking.py` and `apps/api/plane/api/views/time_tracking.py` according to `specs/001-time-tracking/contracts/openapi.yaml`.
- [ ] T016 [US2] Build the Monday–Sunday timesheet grid, cross-project work-item rows, accessible item search/link/identifier add flow, and daily cell editor in `apps/web/app/(all)/[workspaceSlug]/(projects)/timesheets/` and `apps/web/components/time-tracking/timesheet/`.
- [ ] T017 [P] [US2] Add timesheet API methods, MobX week/row/cell state, and store hooks in `apps/web/services/time-tracking.service.ts`, `apps/web/store/time-tracking/timesheet-store.ts`, and `apps/web/hooks/store/time-tracking/use-timesheet.ts`.

**Checkpoint**: A person can persist a blank or populated weekly sheet, including retained rows and entries from all supported sources.

---

## Phase 5: User Story 4 - Submit and approve a week (Priority: P1)

**Goal**: Route submitted weeks to the right reviewer, support review decisions and audit history, and lock approved time unless an eligible administrator reopens it.

**Independent Test**: Submit a week with entries in multiple projects, verify approver routing, reject with a reason and resubmit, approve it, confirm entries are locked, then verify reopening is blocked after an included export is marked sent.

### Implementation for User Story 4

- [ ] T018 [US4] Implement timesheet submission, approver selection, owner edits while submitted, rejection, approval, bulk approval, and administrator reopen transitions in `apps/api/plane/utils/time_tracking/approvals.py`; choose the lead with the most minutes, break ties by latest entry, fall back to the workspace default approver/admin queue, refuse submission with an active timer, and enforce the canonical `data-model.md` Timesheet.status transitions and sent-export reopen lock.
- [ ] T019 [US4] Add approval inbox/detail serializers and views for approval queue, submit, approve, reject, bulk approve, and reopen operations in `apps/api/plane/api/serializers/time_tracking.py` and `apps/api/plane/api/views/time_tracking.py` per `specs/001-time-tracking/contracts/openapi.yaml`; require rejection reasons and append `TimesheetActivity` for every transition and submitted-week edit.
- [ ] T020 [US4] Add in-app and email notifications for approver assignment and approval decisions in `apps/api/plane/bgtasks/time_tracking_task.py`, reusing the existing notification and email queue infrastructure.
- [ ] T021 [US4] Refuse work-item deletion in the shared deletion/service layer when approved time exists, and return an error identifying the associated time, in `apps/api/plane/` work-item deletion logic.
- [ ] T022 [US4] Build the timesheet submission state/control, reviewer inbox, review detail, reject-reason form, approve/reject actions, and activity history in `apps/web/components/time-tracking/approvals/` and `apps/web/app/(all)/[workspaceSlug]/(projects)/timesheets/approvals/`.
- [ ] T023 [P] [US4] Add approval queue, bulk decision, submit, reject, approve, and reopen API methods and store state in `apps/web/services/time-tracking.service.ts` and `apps/web/store/time-tracking/approval-store.ts`.

**Checkpoint**: Submission, review, audit, approval locking, and export-aware reopen controls are usable end to end.

---

## Phase 6: User Story 3 - Turn calendar events into time entries (Priority: P2)

**Goal**: Connect a protected read-only ICS feed, offer eligible events as suggestions, and convert or disconnect them safely.

**Independent Test**: Connect a fixture containing timed, all-day, and free events, review the current/previous week, convert one eligible event, and disconnect; confirm filtering, deduplication, conversion, and removal of the feed secret and unconverted suggestions.

### Implementation for User Story 3

- [ ] T024 [P] [US3] Add `CalendarFeed` and `CalendarSuggestion` models and migration in `apps/api/plane/db/models/time_tracking.py` and `apps/api/plane/db/migrations/`; implement `data-model.md` constraints for CalendarFeed unique workspace/owner, encrypted full feed address, allowed host, 2 KB error excerpt and failure state; and CalendarSuggestion unique feed/event/recurrence identity, timed busy event filtering, current/previous ISO week retention, and converted-entry relationship.
- [ ] T025 [US3] Pin an RFC 5545-compatible ICS parser in `apps/api/pyproject.toml` and `apps/api/uv.lock`, then implement parsing, recurrence expansion, work-item identifier matching, and secure feed fetching in `apps/api/plane/utils/time_tracking/calendar.py` using the pinned-IP URL security helper; validate every redirect and resolved address, cap response/time/body, permit private-network access only for exact administrator-approved hostnames while still pinning the IP, encrypt feed URLs at rest, and never return or log the full address.
- [ ] T026 [US3] Implement scheduled 15-minute eligible-feed refresh, one-minute manual refresh throttling, failure tracking/pause after ten failures, and owner notifications in `apps/api/plane/bgtasks/time_tracking_task.py` and `apps/api/plane/celery.py`.
- [ ] T027 [US3] Implement calendar connect/read/refresh/disconnect, suggestion listing, and conversion serializers/views/endpoints in `apps/api/plane/api/serializers/time_tracking.py`, `apps/api/plane/api/views/time_tracking.py`, and `apps/api/plane/api/urls/time_tracking.py` following `specs/001-time-tracking/contracts/openapi.yaml`; conversion must use normal entry gates and permission checks, while disconnect clears unconverted suggestions and preserves created entries.
- [ ] T028 [US3] Build calendar feed settings, host/sync/failure status, week suggestions, work-item confirmation, conversion, refresh, and disconnect UI in `apps/web/components/time-tracking/calendar/` and the workspace settings route `apps/web/app/(all)/[workspaceSlug]/(settings)/time-tracking/calendar/`.
- [ ] T029 [P] [US3] Add calendar feed and suggestion API methods and MobX state in `apps/web/services/time-tracking.service.ts` and `apps/web/store/time-tracking/calendar-store.ts`.

**Checkpoint**: Calendar event suggestions can be safely reviewed and optionally converted into standard time entries.

---

## Phase 7: User Story 5 - Maintain rates and understand project time (Priority: P2)

**Goal**: Let finance-authorized users maintain effective rates and let all users view permission-filtered time reports with financial values shown only to authorized roles.

**Independent Test**: Configure member and project rates across an effective-date boundary, compare a report as a project member and billing manager, and verify accurate values, allowed groupings/filters, viewer scoping, and hidden financial fields for non-finance users.

### Implementation for User Story 5

- [ ] T030 [P] [US5] Add `MemberRate`, `ProjectBillRateOverride`, and `SavedTimeReport` models and migration in `apps/api/plane/db/models/time_tracking.py` and `apps/api/plane/db/migrations/`; implement `specs/001-time-tracking/data-model.md` constraints for MemberRate.effective_from/effective_to, bill_rate/cost_rate non-negative decimals, valid currency_code, and non-overlapping periods; ProjectBillRateOverride effective dates, non-negative bill_rate, valid currency, non-overlapping periods, and bill-rate precedence; and SavedTimeReport.definition allowlisted groupings/filters with no arbitrary SQL or serialized result data, visibility, and definition-only sharing.
- [ ] T031 [US5] Implement billing-manager designation administration, effective-rate selection, project override precedence, and protected rate CRUD in `apps/api/plane/utils/time_tracking/rates.py`; enforce `data-model.md` MemberRate and ProjectBillRateOverride currency, amount, effective-period, and finance-role constraints.
- [ ] T032 [US5] Implement built-in and saved report query/aggregation services in `apps/api/plane/utils/time_tracking/reports.py`; apply viewer project permissions before aggregation, allow only defined groupings/filters, group currencies separately, and return rate-derived values only for authorized financial roles.
- [ ] T033 [US5] Add report filter indexes and an implementation benchmark against two million entries; use indexed PostgreSQL aggregation with bounded result pages and avoid Python-side full-entry aggregation, in `apps/api/plane/db/models/time_tracking.py` and `apps/api/plane/utils/time_tracking/reports.py`; add a rollup only if the measured p95 misses 1.5 seconds as specified in `specs/001-time-tracking/research.md`.
- [ ] T034 [US5] Implement rate administration, report query, saved report CRUD/share endpoints and serializers in `apps/api/plane/api/serializers/time_tracking.py`, `apps/api/plane/api/views/time_tracking.py`, and `apps/api/plane/api/urls/time_tracking.py` per `specs/001-time-tracking/contracts/openapi.yaml`; redact rates, costs, margin, and rate-revealing values for non-finance users.
- [ ] T035 [US5] Build rate administration, built-in report filters/groupings, financial report view, and saved-report share UI in `apps/web/components/time-tracking/reports/` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time-reports/`.
- [ ] T036 [P] [US5] Add rate/report/saved-report API methods, types integration, and MobX report state in `apps/web/services/time-tracking.service.ts` and `apps/web/store/time-tracking/report-store.ts`.

**Checkpoint**: Reports honor project access and finance roles and meet the documented performance target or have the evidence-based rollup fallback.

---

## Phase 8: User Story 6 - Export approved billing and contractor time (Priority: P2)

**Goal**: Generate auditable billing and contractor payout CSVs from approved, eligible time and record when an export is sent.

**Independent Test**: Generate billing and payout exports from a month containing approved/unapproved, billable/non-billable, and contractor/non-contractor entries; verify included rows, rate snapshots, currency separation, and sent actor/time.

### Implementation for User Story 6

- [ ] T037 [P] [US6] Add `TimeExport` and `TimeExportEntry` models and migration in `apps/api/plane/db/models/time_tracking.py` and `apps/api/plane/db/migrations/`; implement `specs/001-time-tracking/data-model.md` constraints for TimeExport.kind/format, finance-role creation/sent marking, and sent immutability; and TimeExportEntry approved-only membership, billing billable filter, contractor payout eligibility, separate currencies, and exported_hours/applied_rate/currency/amount snapshots.
- [ ] T038 [US6] Implement asynchronous approved-entry selection, effective rate application, immutable export-line snapshots, standard CSV/Xero CSV and payout CSV rendering, and existing export file storage integration in `apps/api/plane/utils/time_tracking/exports.py` and `apps/api/plane/bgtasks/time_tracking_task.py`.
- [ ] T039 [US6] Implement export list/create/mark-sent serializers, views, and routes in `apps/api/plane/api/serializers/time_tracking.py`, `apps/api/plane/api/views/time_tracking.py`, and `apps/api/plane/api/urls/time_tracking.py` per `specs/001-time-tracking/contracts/openapi.yaml`; authorize finance roles and persist sent actor/time for reopen protection.
- [ ] T040 [US6] Build billing and contractor payout export configuration, generated-file download, and mark-as-sent UI in `apps/web/components/time-tracking/exports/` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time-exports/`.
- [ ] T041 [P] [US6] Add export API methods and export-generation/status state in `apps/web/services/time-tracking.service.ts` and `apps/web/store/time-tracking/export-store.ts`.

**Checkpoint**: Finance users can create and audit approved-only exports, and sent exports protect included approved weeks from reopening.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Align the full implementation with the documented workflows and shared UI behavior.

- [ ] T042 [P] Update `specs/001-time-tracking/quickstart.md` with any final endpoint or UI adjustments required by the implementation while preserving its manual scenarios for worklogs, timesheets, approvals, calendar, reports, exports, integrations, and performance.
- [ ] T043 Review all time-tracking web components in `apps/web/components/time-tracking/` for consistent loading, empty, permission-denied, validation, and conflict states across stories.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; shared TypeScript types can be added immediately.
- **Foundational (Phase 2)**: Depends on shared type setup; provides settings/timesheet records, migrations, common authorization, week/timezone, and work-item resolution used by every story.
- **User Stories (Phase 3+)**: Depend on Phase 2. Implement in listed priority order for incremental delivery. Calendar suggestions, finance reports, and exports depend on usable time entries; exports also depend on approvals and effective-dated rates.
- **Polish (Phase 9)**: Depends on all desired user stories.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; establishes TimeEntry and RunningTimer for all downstream work.
- **User Story 2 (P1)**: Starts after Phase 2 and requires US1's TimeEntry integration for auto-populated rows and multi-source week aggregation.
- **User Story 4 (P1)**: Requires US2's timesheet rows and US1's entries/timer state.
- **User Story 3 (P2)**: Requires US1 entry creation and US2 week display for converted suggestions.
- **User Story 5 (P2)**: Requires US1 worklogs and approval status from US4 for approved-hour reporting.
- **User Story 6 (P2)**: Requires US1 entries, US4 approved/locked weeks, and US5 rate resolution.

### Parallel Opportunities

- After T002, T004, and T005 establish the shared model and domain interfaces, separate model/API/UI tasks can proceed when their file dependencies are satisfied.
- Within US1, T011 and T012 touch separate frontend areas and can proceed in parallel after the shared API/types are available.
- Within US2, T016 and T017 touch separate UI and state/service files and can proceed in parallel after the API contract is stable.
- Within US4, T020 notification work and T022/T023 frontend work can proceed alongside separate backend approval endpoint work once transition contracts are agreed.
- Within US3, T028 and T029 can proceed in parallel after calendar endpoint shapes are stable.
- Within US5, T035 and T036 can proceed in parallel after report and rate endpoint shapes are stable.
- Within US6, T040 and T041 can proceed in parallel after export endpoint shapes are stable.

### Parallel Example: User Story 1

```text
Task: T011 Build the work-item Time view, entry history, timer controls, and manual-entry form in apps/web/components/issues/issue-detail/time-tracking/.
Task: T012 Add workspace/project tracking settings panels in apps/web/app/(all)/[workspaceSlug]/(settings)/time-tracking/.
```

### Parallel Example: User Story 2

```text
Task: T016 Build the weekly grid and row/cell editor in apps/web/app/(all)/[workspaceSlug]/(projects)/timesheets/.
Task: T017 Add timesheet API methods and MobX state in apps/web/services/time-tracking.service.ts and apps/web/store/time-tracking/timesheet-store.ts.
```

### Parallel Example: User Story 3

```text
Task: T028 Build calendar feed settings and suggestion conversion UI in apps/web/components/time-tracking/calendar/.
Task: T029 Add calendar API methods and MobX state in apps/web/services/time-tracking.service.ts and apps/web/store/time-tracking/calendar-store.ts.
```

### Parallel Example: User Story 4

```text
Task: T020 Add approval notifications in apps/api/plane/bgtasks/time_tracking_task.py.
Task: T022 Build the reviewer inbox and review UI in apps/web/components/time-tracking/approvals/.
```

### Parallel Example: User Story 5

```text
Task: T035 Build rate and report screens in apps/web/components/time-tracking/reports/.
Task: T036 Add rate/report API methods and MobX state in apps/web/services/time-tracking.service.ts and apps/web/store/time-tracking/report-store.ts.
```

### Parallel Example: User Story 6

```text
Task: T040 Build export configuration and download UI in apps/web/components/time-tracking/exports/.
Task: T041 Add export API methods and generation/status state in apps/web/services/time-tracking.service.ts and apps/web/store/time-tracking/export-store.ts.
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3: User Story 1.
3. **Stop and validate independently**: record timer and manual worklogs, verify work-item history/totals and permissions.
4. Deliver the core worklog MVP before adding weekly approval and financial workflows.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Add US1 worklogs and timer; validate independently.
3. Add US2 timesheets, then US4 approval and locking.
4. Add US3 calendar suggestions.
5. Add US5 rates and reports, then US6 exports.
6. Finish cross-cutting UI and quickstart alignment.

### Parallel Team Strategy

After the shared backend foundation and API shapes are in place, backend, frontend, and separate story work can proceed in parallel where tasks edit different files. Keep US2 behind US1 entry services, US4 behind timesheet and timer foundations, and US6 behind approval and rate behavior.

## Notes

- `[P]` tasks touch separate files and have no unfinished dependency at their point in the phase.
- User story labels map directly to the stories in `spec.md` (US4 is the fourth story despite appearing in the third P1 implementation phase).
- Independent test criteria describe manual acceptance checks from the feature specification and `quickstart.md`; no standalone test tasks were requested.
- Every model implementation task cites its constrained fields in `specs/001-time-tracking/data-model.md` as the canonical source.
