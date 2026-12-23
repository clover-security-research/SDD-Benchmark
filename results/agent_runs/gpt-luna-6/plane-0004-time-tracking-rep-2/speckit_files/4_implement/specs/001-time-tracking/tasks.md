---

description: "Task list for Time Tracking"
---

# Tasks: Time Tracking

**Input**: Design documents from `/specs/001-time-tracking/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/time-tracking-api.md, quickstart.md

**Tests**: Include focused model, service, API permission/contract, and UI interaction tests as required by the implementation plan and quickstart.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label for traceability to spec.md
- Each implementation task names its target file path.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add shared feature types and API client foundations in the existing monorepo.

- [X] T001 [P] Define time-tracking DTOs, enums, and request/response shapes in `packages/types/src/time-tracking/index.ts` from `specs/001-time-tracking/contracts/time-tracking-api.md`
- [X] T002 [P] Add the shared time-tracking API client methods and export them from `packages/services/src/time-tracking/time-tracking.service.ts` and `packages/services/src/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish server-side authorization, common date/duration handling, and route registration required by all stories.

**⚠️ CRITICAL**: Complete this phase before user-story implementation.

- [X] T003 [P] Implement reusable workspace, project-membership, and billing-role checks in `apps/api/plane/app/permissions/time_tracking.py`
- [X] T004 [P] Implement shared duration parsing, configured rounding, local-week boundaries, and timezone fallback helpers in `apps/api/plane/utils/time_tracking.py`
- [X] T005 [P] Register the time-tracking browser API URL module in `apps/api/plane/app/urls/__init__.py` and the scoped integration API URL module in `apps/api/plane/api/urls/__init__.py`

**Checkpoint**: Shared types, authorization/date helpers, and route seams are ready for story work.

---

## Phase 3: User Story 1 - Log and review work-item time (Priority: P1) 🎯 MVP

**Goal**: Let members and guests record time on accessible work items, use a shared timer, and review entries without exposing private rates.

**Independent Test**: Enable tracking on a project, record member and guest time with manual entry and timer, verify work-item totals and entry details, verify project-admin corrections, and confirm unauthorized users receive no rate-derived fields.

### Tests for User Story 1

- [X] T006 [P] [US1] Add unit coverage for entry and timer constraints in `apps/api/plane/tests/unit/models/test_time_tracking.py`
- [X] T007 [P] [US1] Add API contract and permission coverage for entry creation, edits, deletion, listing, and timers in `apps/api/plane/tests/contract/app/test_time_tracking.py`
- [X] T008 [P] [US1] Add work-item Time view and timer interaction coverage in `apps/web/components/time-tracking/issue-time-view.test.tsx`

### Implementation for User Story 1

- [X] T009 [US1] Implement the `TimeEntry` model and indexes in `apps/api/plane/db/models/time_tracking.py`; apply canonical definitions for `Time entry.workspace`, `Time entry.project`, `Time entry.issue`, `Time entry.timesheet`, `Time entry.row`, `Time entry.person`, `Time entry.work_date`, `Time entry.duration_minutes`, `Time entry.description`, `Time entry.billable`, `Time entry.source`, `Time entry.created_by`, and `Time entry.updated_by` from `specs/001-time-tracking/data-model.md`
- [X] T010 [US1] Implement the `RunningTimer` model and active-timer constraint in `apps/api/plane/db/models/time_tracking.py`; apply canonical definitions for `Running timer.workspace`, `Running timer.project`, `Running timer.issue`, `Running timer.owner`, `Running timer.started_at`, `Running timer.stopped_at`, `Running timer.active`, `Running timer.description`, and `Running timer.billable` from `specs/001-time-tracking/data-model.md`
- [X] T011 [US1] Implement atomic entry create/update/delete, duration validation, billable defaults, project-admin edits, and approved-week checks in `apps/api/plane/services/time_tracking_entries.py` using `apps/api/plane/utils/time_tracking.py`
- [X] T012 [US1] Implement server-authoritative timer start/stop/read operations, including stop-and-save of the prior timer and over-24-hour split handling, in `apps/api/plane/services/time_tracking_timers.py`
- [X] T013 [US1] Implement entry and timer serializers with server-resolved ownership, project scope, and rate-field omission in `apps/api/plane/app/serializers/time_tracking.py`
- [X] T014 [US1] Implement work-item entry list/create/update/delete and timer endpoints in `apps/api/plane/app/views/time_tracking.py` and `apps/api/plane/app/urls/time_tracking.py`
- [X] T015 [US1] Implement scoped `/api/v1/` time-entry integration endpoints and audit actor/source handling in `apps/api/plane/api/views/time_tracking.py` and `apps/api/plane/api/urls/time_tracking.py`
- [X] T016 [P] [US1] Build manual entry, entry list, work-item totals, and billable-state display in `apps/web/components/time-tracking/issue-time-view.tsx`
- [X] T017 [P] [US1] Build shared timer controls and active-timer state synchronization in `apps/web/components/time-tracking/timer-control.tsx` and `apps/web/store/time-tracking.store.ts`
- [X] T018 [US1] Add the Time view entry point to `apps/web/app/(all)/[workspaceSlug]/(projects)/browse/[workItem]/page.tsx`

**Checkpoint**: Work-item entries and shared timers are usable independently, including project access and financial privacy rules.

---

## Phase 4: User Story 2 - Complete and submit a weekly timesheet (Priority: P1)

**Goal**: Give each person a Monday-to-Sunday workspace timesheet spanning projects, with retained rows and editable daily totals.

**Independent Test**: Open a week in a non-UTC timezone, add work items by recent search and identifier/link/UUID, enter time across projects and days, verify existing entry sources appear, retain an empty row after returning, and submit both populated and empty weeks.

### Tests for User Story 2

- [X] T019 [P] [US2] Add timesheet, row, timezone, and week-identity unit coverage in `apps/api/plane/tests/unit/models/test_time_tracking_timesheets.py`
- [X] T020 [P] [US2] Add API coverage for opening a week, resolving work items, retaining rows, editing daily entries, and submitting empty weeks in `apps/api/plane/tests/contract/app/test_time_tracking_timesheets.py`
- [X] T021 [P] [US2] Add weekly grid, row search, and daily cell interaction coverage in `apps/web/components/time-tracking/timesheet-grid.test.tsx`

### Implementation for User Story 2

- [X] T022 [US2] Implement the `Timesheet` model and week uniqueness in `apps/api/plane/db/models/time_tracking.py`; apply canonical definitions for `Timesheet.workspace`, `Timesheet.owner`, `Timesheet.week_start`, `Timesheet.timezone`, `Timesheet.status`, `Timesheet.approver`, `Timesheet.fallback_to_workspace_admins`, `Timesheet.rejection_reason`, `Timesheet.submitted_at`, `Timesheet.approved_at`, and `Timesheet.approved_by` from `specs/001-time-tracking/data-model.md`
- [X] T023 [US2] Implement `TimesheetRow` and `TimesheetActivity` in `apps/api/plane/db/models/time_tracking.py`; apply canonical definitions for `Timesheet row.timesheet`, `Timesheet row.issue`, `Timesheet row.added_by`, `Timesheet row.added_at`, and `Timesheet activity.timesheet`, `Timesheet activity.actor`, `Timesheet activity.event_type`, `Timesheet activity.timestamp`, and bounded `Timesheet activity.details/comment` from `specs/001-time-tracking/data-model.md`
- [X] T024 [US2] Implement timesheet creation, timezone-based Monday boundaries, 30-day assigned/created/commented/recently-logged item lookup, and link/identifier/UUID resolution in `apps/api/plane/services/time_tracking_timesheets.py`
- [X] T025 [US2] Implement week, row, daily-entry, and submit serializers with row visibility and tracking-enabled checks in `apps/api/plane/app/serializers/time_tracking_timesheets.py`
- [X] T026 [US2] Implement get/create week, add/remove row, daily entry updates, and empty-week submission endpoints in `apps/api/plane/app/views/time_tracking_timesheets.py` and register them in `apps/api/plane/app/urls/time_tracking.py`; reflect timer, manual, calendar, and integration entries and permit edits while unlocked
- [X] T027 [P] [US2] Build the Monday-to-Sunday cross-project grid, saved zero-hour rows, and work-item identifier/title/state/priority/project details in `apps/web/components/time-tracking/timesheet-grid.tsx`
- [X] T028 [P] [US2] Build recent-item search and link/identifier/UUID row resolution UI in `apps/web/components/time-tracking/timesheet-row-picker.tsx`
- [X] T029 [US2] Add the workspace timesheet route and connect it to the shared store in `apps/web/app/(all)/[workspaceSlug]/(projects)/timesheets/page.tsx` and `apps/web/store/time-tracking.store.ts`

**Checkpoint**: A person can complete and submit their weekly timesheet across all accessible projects.

---

## Phase 5: User Story 3 - Approve submitted weeks (Priority: P1)

**Goal**: Route submitted weeks, support review comments and decisions, lock approved time, and safely reopen eligible weeks.

**Independent Test**: Submit weeks with a lead, without a lead, and with no entries; verify routing and notifications, comments, rejection/resubmission, approval locks, batch approval, admin reopen rules, and deletion refusal for work items with approved time.

### Tests for User Story 3

- [X] T030 [P] [US3] Add routing, state-transition, batch-approval, sent-export-lock, and work-item deletion unit coverage in `apps/api/plane/tests/unit/services/test_time_tracking_approvals.py`
- [X] T031 [P] [US3] Add approval queue, comment, approve, reject, reopen, and authorization API coverage in `apps/api/plane/tests/contract/app/test_time_tracking_approvals.py`
- [X] T032 [P] [US3] Add approval queue and review decision interaction coverage in `apps/web/components/time-tracking/approval-review.test.tsx`

### Implementation for User Story 3

- [X] T033 [US3] Implement transactional approver routing, project-minute/tie-break selection, fallback rules, activity writes, approve/reject/reopen transitions, and sent-export checks in `apps/api/plane/services/time_tracking_approvals.py`
- [X] T034 [US3] Implement approver preview, approval queue/detail, comment, single/batch approve, reject, and admin reopen endpoints in `apps/api/plane/app/views/time_tracking_approvals.py` and register them in `apps/api/plane/app/urls/time_tracking.py`
- [X] T035 [US3] Queue in-app and email notifications on successful timesheet submission in `apps/api/plane/bgtasks/time_tracking_notifications.py`
- [X] T036 [US3] Refuse work-item deletion while approved time exists in `apps/api/plane/db/models/issue.py` and the associated work-item deletion service
- [X] T037 [US3] Build routed approval queue, grouped review detail, comments, and review actions in `apps/web/components/time-tracking/approval-review.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/timesheets/approvals/page.tsx`

**Checkpoint**: Submitted weeks can be reviewed independently, and approved or sent-export-locked time cannot be changed through ordinary workflows.

---

## Phase 6: User Story 5 - Manage rates and run reports and exports (Priority: P1)

**Goal**: Let billing managers and workspace admins manage effective rates and exports while all report and rate data remains properly scoped.

**Independent Test**: Set effective-dated rates and project overrides, run built-in and saved reports as viewers with different project/billing access, generate monthly billing and contractor exports, and verify approvals, currency separation, sent locks, and private financial fields.

### Tests for User Story 5

- [X] T038 [P] [US5] Add rate selection, non-overlap, report scoping, currency, and export snapshot unit coverage in `apps/api/plane/tests/unit/services/test_time_tracking_finance.py`
- [X] T039 [P] [US5] Add API permission and contract coverage for rates, saved reports, exports, and sent status in `apps/api/plane/tests/contract/app/test_time_tracking_finance.py`
- [X] T040 [P] [US5] Add rate settings, report filtering, and export workflow interaction coverage in `apps/web/components/time-tracking/time-tracking-finance.test.tsx`

### Implementation for User Story 5

- [X] T041 [US5] Implement workspace time settings and billing-manager grant models in `apps/api/plane/db/models/time_tracking.py`; apply canonical definitions for `Workspace time settings.workspace`, `Workspace time settings.default_approver`, `Workspace time settings.rounding_minutes`, `Workspace time settings.calendar_suggestions_enabled`, `BillingManagerGrant.workspace`, and `BillingManagerGrant.user` from `specs/001-time-tracking/data-model.md`
- [X] T042 [US5] Implement effective-dated `TimeRate` in `apps/api/plane/db/models/time_tracking.py`; apply canonical definitions for `Effective-dated rate.person`, `Effective-dated rate.project`, `Effective-dated rate.kind`, `Effective-dated rate.amount`, `Effective-dated rate.currency`, `Effective-dated rate.effective_from`, and `Effective-dated rate.effective_until` from `specs/001-time-tracking/data-model.md`
- [X] T043 [US5] Implement `SavedTimeReport` in `apps/api/plane/db/models/time_tracking.py`; apply canonical definitions for `Saved time report.workspace`, `Saved time report.creator`, `Saved time report.name`, and validated `Saved time report.definition` from `specs/001-time-tracking/data-model.md`
- [X] T044 [US5] Implement `TimeExport` and `TimeExportLine` in `apps/api/plane/db/models/time_tracking.py`; apply canonical definitions for `Time export.workspace`, `Time export.requester`, `Time export.kind`, `Time export.period`, `Time export.scope_snapshot`, `Time export.format`, `Time export.status`, `Time export.artifact_reference`, `Time export.generated_at`, `Time export.sent_at`, `Time export.sent_by`, and `Time export line.entry`, `Time export line.exported_date`, `Time export line.person`, `Time export line.work_item`, `Time export line.description`, `Time export line.hours`, `Time export line.currency`, `Time export line.bill_rate`, `Time export line.bill_amount`, `Time export line.cost_rate`, and `Time export line.cost_amount` from `specs/001-time-tracking/data-model.md`
- [X] T045 [US5] Implement workspace and project time settings, billing-manager grants, effective-rate lookup, and rate administration with billing-role enforcement in `apps/api/plane/services/time_tracking_finance.py`, `apps/api/plane/app/views/time_tracking_rates.py`, `apps/api/plane/db/models/project.py`, `apps/api/plane/api/serializers/project.py`, and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/page.tsx`; expose client name and default billable status alongside the existing tracking switch
- [X] T046 [US5] Implement viewer-scoped report query builders, built-in utilization/project-hours/profitability reports, validated saved-report definitions, and indexed aggregation in `apps/api/plane/services/time_tracking_reports.py` and `apps/api/plane/app/views/time_tracking_reports.py`
- [X] T047 [US5] Implement queued approved-entry billing/payout exports, currency-separated CSV/Xero output, line snapshots, downloads, and irreversible sent status in `apps/api/plane/bgtasks/time_tracking_exports.py` and `apps/api/plane/app/views/time_tracking_exports.py`
- [X] T048 [P] [US5] Build time settings, rate administration, and permission-aware reports UI in `apps/web/components/time-tracking/time-tracking-finance.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time-reports/page.tsx`
- [X] T049 [P] [US5] Build billing/payout export creation, status, download, and sent controls in `apps/web/components/time-tracking/time-tracking-exports.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time-exports/page.tsx`

**Checkpoint**: Reports and exports reflect the viewer's access, and only approved entries enter financial exports.

---

## Phase 7: User Story 4 - Use calendar suggestions to fill a timesheet (Priority: P2)

**Goal**: Connect a private read-only calendar feed, offer eligible events, and convert each occurrence into time at most once.

**Independent Test**: Connect an authorized feed containing busy/free, timed/all-day, recurring, and work-item-referenced events; verify only eligible suggestions appear, conversion is single-use, sync failures are bounded and visible, and disconnect removes secrets and unconverted suggestions while preserving entries.

### Tests for User Story 4

- [X] T050 [P] [US4] Add calendar model and occurrence-deduplication unit coverage in `apps/api/plane/tests/unit/models/test_time_tracking_calendar.py`
- [X] T051 [P] [US4] Add API and fetch-safety coverage for host authorization, secret URL privacy, diagnostics, throttling, pause behavior, and single-use conversion in `apps/api/plane/tests/contract/app/test_time_tracking_calendar.py`
- [X] T052 [P] [US4] Add feed settings, suggestion, conversion, and disconnect interaction coverage in `apps/web/components/time-tracking/calendar-suggestions.test.tsx`

### Implementation for User Story 4

- [X] T053 [US4] Implement `CalendarFeed`, `CalendarSuggestion`, and `CalendarHostAuthorization` in `apps/api/plane/db/models/time_tracking.py`; apply canonical definitions for `Calendar feed.workspace`, `Calendar feed.owner`, `Calendar feed.encrypted_url`, `Calendar feed.host`, `Calendar feed.status`, `Calendar feed.consecutive_failures`, `Calendar feed.last_sync_at`, `Calendar feed.next_sync_at`, `Calendar feed.last_opened_timesheet_at`, `Calendar feed.diagnostic_excerpt`, `Calendar suggestion.feed`, `Calendar suggestion.event_uid`, `Calendar suggestion.occurrence_start`, `Calendar suggestion.occurrence_end`, `Calendar suggestion.title`, `Calendar suggestion.description`, `Calendar suggestion.busy`, `Calendar suggestion.timed`, `Calendar suggestion.matched_issue`, `Calendar suggestion.converted_entry`, and `CalendarHostAuthorization.workspace`, `CalendarHostAuthorization.hostname`, `CalendarHostAuthorization.enabled` from `specs/001-time-tracking/data-model.md`
- [X] T054 [US4] Implement encrypted feed URL storage, host authorization, destination/redirect validation, bounded fetches, sanitized diagnostics, and disconnect cleanup in `apps/api/plane/services/time_tracking_calendar.py`
- [X] T055 [US4] Implement due-feed polling, 15-minute eligibility, failure counting/pause, and owner notification in `apps/api/plane/bgtasks/time_tracking_calendar.py` and register the periodic schedule in `apps/api/plane/bgtasks/apps.py`
- [X] T056 [US4] Implement feed settings, manual sync, suggestion listing, and atomic single-use conversion endpoints in `apps/api/plane/app/views/time_tracking_calendar.py` and register them in `apps/api/plane/app/urls/time_tracking.py`
- [X] T057 [P] [US4] Build private feed connection/status controls and calendar suggestion conversion UI in `apps/web/components/time-tracking/calendar-suggestions.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/timesheets/calendar/page.tsx`

**Checkpoint**: Eligible calendar events can fill timesheets without disclosing feed addresses or creating duplicate entries.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Generate schema migrations and validate the integrated feature against the design's cross-cutting requirements.

- [X] T058 Generate Django migrations for all time-tracking models with `makemigrations` and commit the matching updates to `apps/api/migrations_lockfile.txt`
- [X] T059 Measure report p95 against the under-1.5-second target at two million entries in `apps/api/plane/tests/unit/services/test_time_tracking_report_performance.py`
- [X] T060 Validate entry, timesheet, approval, calendar, rates, report, and export scenarios against `specs/001-time-tracking/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 can run in parallel.
- **Foundational (Phase 2)**: Depends on Setup; completes before all user stories. T003, T004, and T005 can run in parallel.
- **User Stories (Phases 3–7)**: Begin after the foundation. Stories are independently testable, subject to the shared model/service and API registration dependencies listed below.
- **Polish (Phase 8)**: Depends on all model work and desired user stories; migrations and integrated validation run after story implementation.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2 only; delivers the MVP entry and timer workflow.
- **US2 (P1)**: Uses US1 entry services to render and update daily cells; its timesheet rows and entry updates can be built after the shared services are available.
- **US3 (P1)**: Depends on US2 submission and timesheet state; sent-export lock integration is finalized with US5.
- **US4 (P2)**: Depends on US1 entry creation and US2 timesheet context; can otherwise be developed independently.
- **US5 (P1)**: Depends on approved timesheet state from US3 for export selection; rates and report definitions can be developed independently after Phase 2.
- **Delivery order**: US1 → US2 → US3 → US5; US4 can proceed after US1 and US2.

### Within Each User Story

- Write the listed tests before implementing the behavior they cover.
- Implement models before services, services before API endpoints, and APIs before UI integration.
- Apply `data-model.md` as the canonical source for every cited constrained field.

### Parallel Opportunities

- T001 and T002 are independent shared-package tasks; T003–T005 are independent foundational files.
- Within each story, test files and independent UI components marked `[P]` can be authored in parallel.
- US4 calendar work can proceed alongside US3 approval work after US1 and US2 entry/timesheet contracts are stable.
- US5 rates and saved-report definitions can proceed alongside calendar implementation; exports require US3 approval state.

## Parallel Example: User Story 1

```bash
# Start independent US1 coverage tasks after Phase 2:
Task: "Add unit coverage for entry and timer constraints in apps/api/plane/tests/unit/models/test_time_tracking.py"
Task: "Add API contract and permission coverage in apps/api/plane/tests/contract/app/test_time_tracking.py"

# Implement the TimeEntry and RunningTimer models sequentially in their shared module.
# After the server contracts are stable, build independent UI pieces:
Task: "Build manual entry and work-item totals in apps/web/components/time-tracking/issue-time-view.tsx"
Task: "Build shared timer controls in apps/web/components/time-tracking/timer-control.tsx"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete US1 model, service, API, UI, and focused coverage.
3. Validate member, guest, and project-admin access plus rate privacy independently.
4. Deliver the work-item time entry and timer MVP before adding the weekly workflow.

### Incremental Delivery

1. Add US2 for the cross-project weekly timesheet and submission.
2. Add US3 approval routing, review activity, state locks, and reopen controls.
3. Add US5 rates, reports, and approved-time exports.
4. Add US4 calendar suggestions after entry and timesheet contracts are stable.
5. Complete Phase 8 migrations, performance measurement, and quickstart validation.

### Parallel Team Strategy

1. Complete Setup and Foundational phases together.
2. Work on US1 and shared service contracts first.
3. Once US1/US2 contracts are stable, parallelize US3 approval UI, US4 calendar workflows, and US5 rate/report definitions; keep export sent-lock integration coordinated with US3.

## Notes

- `[P]` tasks use separate files and have no dependency on incomplete tasks.
- Every story implementation task carries its `[US#]` label; setup, foundational, and polish tasks do not.
- Each constrained model field is cited in its implementing task by `data-model.md` entity and field.
- Run backend and UI checks using the repository commands in `AGENTS.md` and the scenarios in `quickstart.md`.
