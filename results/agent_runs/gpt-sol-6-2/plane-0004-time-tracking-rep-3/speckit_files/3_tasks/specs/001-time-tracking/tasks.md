---
description: "Implementation tasks for Time Tracking"
---

# Tasks for Time Tracking

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

**Paths** — All code paths are repository-relative. New files follow the repository copyright, dependency and test conventions. Tests lead each story phase. [P] marks work that can proceed alongside other identified work once the listed prerequisites are met.

## Phase 1 — Setup

Confirm the existing Plane toolchain and test conventions.

- [ ] T001 Verify the pinned pnpm and uv toolchains and local test prerequisites using `package.json`, `apps/api/pyproject.toml`, `docker-compose-test.yml` and `specs/001-time-tracking/quickstart.md`.

## Phase 2 — Foundational work

Share authorization, persistence and transaction rules across all time surfaces.

- [ ] T002 Add unit coverage for duration input and rounding, credited-user timezone and year boundaries, reference scoping, disabled project corrections and finance permissions in `apps/api/plane/tests/unit/test_time_tracking_policy.py`.
- [ ] T003 Add workspace time settings, billing profile and project fields in `apps/api/plane/db/models/time_settings.py`, `apps/api/plane/db/models/project.py` and `apps/api/plane/db/models/__init__.py`. Apply the definitions in `data-model.md` for `Workspace time settings.workspace`, `Workspace time settings.default approver`, `Workspace time settings.rounding increment`, `Workspace time settings.calendar enabled`, `Billing profile.workspace member`, `Billing profile.billing-manager flag`, `Billing profile.hourly-contractor flag`, `Project settings.existing tracking flag`, `Project settings.client name` and `Project settings.billable default`.
- [ ] T004 Create the week aggregate, rows, entries and activity with foreign keys, indexes and uniqueness in `apps/api/plane/db/models/time_tracking.py` and register them in `apps/api/plane/db/models/__init__.py`. Apply `data-model.md` definitions for `Timesheet.workspace`, `Timesheet.credited user`, `Timesheet.local Monday`, `Timesheet.timezone used at creation`, `Timesheet.status`, `Timesheet.approver or admin-queue route`, `Timesheet.submission and approval metadata`, `Timesheet.content revision`, `Timesheet.last owner open`, `Timesheet row.week`, `Timesheet row.issue`, `Timesheet row.explicitly added flag`, `Time entry.row`, `Time entry.work date`, `Time entry.minutes`, `Time entry.description`, `Time entry.billable`, `Time entry.source`, `Time entry.actor`, `Time entry.audit timestamps`, `Week activity.week`, `Week activity.actor`, `Week activity.event`, `Week activity.timestamp`, `Week activity.safe fields` and `Week activity.optional comment or rejection reason`.
- [ ] T005 Add export lineage and lifecycle storage in `apps/api/plane/db/models/time_export.py` and register it in `apps/api/plane/db/models/__init__.py`. Apply `data-model.md` definitions for `Export and export lines.workspace`, `Export and export lines.requester`, `Export and export lines.month`, `Export and export lines.client/project scope`, `Export and export lines.format`, `Export and export lines.lifecycle timestamps`, `Export and export lines.private asset references`, `Export and export lines.week and entry IDs`, `Export and export lines.reviewed revision`, `Export and export lines.hours`, `Export and export lines.rate`, `Export and export lines.currency` and `Export and export lines.amounts`. Index export membership by week.
- [ ] T006 Generate the foundation migration with makemigrations and verify the generated lockfile in `apps/api/plane/db/migrations` and `apps/api/migrations_lockfile.txt`. Use this workflow for each subsequent model change.
- [ ] T007 [P] Implement rollout and entitlement through existing instance configuration in `apps/api/plane/license/models/instance.py` and feature checks in `apps/api/plane/utils/time_tracking/rollout.py`.
- [ ] T008 [P] Implement role checks, archived-aware workspace/project reference resolution, date normalization and duration parsing in `apps/api/plane/utils/time_tracking/policy.py` and `apps/api/plane/utils/time_tracking/duration.py`.
- [ ] T009 Implement first-open and first-entry week creation, stable issue and week lock ordering, source-aware writes, historical corrections, submitted revision/activity and work-item activity in `apps/api/plane/utils/time_tracking/mutations.py` and `apps/api/plane/bgtasks/issue_activities_task.py`. Apply `data-model.md` rules for `Time entry.work date`, `Time entry.minutes`, `Time entry.description`, `Time entry.source`, `Timesheet.content revision` and `Week activity.event`.
- [ ] T010 Add the session route include and role-gated workspace and project settings APIs in `apps/api/plane/app/urls/time_tracking.py`, `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/app/views/time_settings.py`. Cover defaults, round-trip settings, rollout, role checks and permission revocation in `apps/api/plane/tests/unit/test_time_tracking_settings.py`.
- [ ] T011 Expose admin settings for default approver, rounding, calendar and billing flag, and expose project tracking, client and billable defaults in `apps/web/app/routes/core.ts`, `apps/web/components/time-tracking/settings.tsx` and `apps/web/services/time-tracking.service.ts`.

## Phase 3 — User Story 1 — Log time on a work item (P1)

**Goal** — Members and guests can record time and view work-item totals.

**Independent test** — Start, stop and save a timer and add a guest manual entry on an enabled closed item. Compare totals, switch across devices and verify denial on disabled projects.

- [ ] T012 [P] [US1] Cover the item entry and public token contracts, including archived items, project-admin attribution, disabled errors, finance projection and scoped reference failure in `apps/api/plane/tests/contract/test_time_entries.py`.
- [ ] T013 [P] [US1] Cover version conflicts, concurrent cross-workspace timer replacement, failed switch recovery, DST elapsed time and idempotent retry in `apps/api/plane/tests/integration/test_time_timer.py`.
- [ ] T014 [US1] Add persisted timer and transition receipts in `apps/api/plane/db/models/time_timer.py` and `apps/api/plane/db/models/__init__.py` and generate the migration and lockfile. Apply `data-model.md` definitions for `Timer.user`, `Timer.issue`, `Timer.UTC started and optionally stopped timestamps`, `Timer.local date` and `Timer.version`.
- [ ] T015 [US1] Implement timer state, version checks, atomic switch and idempotent save through the shared write service in `apps/api/plane/utils/time_tracking/timer.py`.
- [ ] T016 [US1] Implement entry CRUD and totals, timer resource and token POST with scoped serialization in `apps/api/plane/app/views/time_entries.py`, `apps/api/plane/app/serializers/time_entries.py`, `apps/api/plane/app/urls/time_tracking.py`, `apps/api/plane/api/views/time_entries.py` and `apps/api/plane/api/urls/work_item.py`. Add the finance-only entry value projection, with rate resolution supplied in US4.
- [ ] T017 [US1] Add shared entry/timer types, session clients and versioned timer state in `packages/types/src/time-tracking.ts`, `apps/web/services/time-tracking.service.ts` and `apps/web/store/time-tracking/timer.store.ts`. Refresh on focus, reconnect, mutation and periodic polling.
- [ ] T018 [P] [US1] Add header timer and correction dialog with elapsed display, default billability and recoverable errors in `apps/web/components/time-tracking/timer-control.tsx` and `apps/web/app/(all)/[workspaceSlug]/layout.tsx`.
- [ ] T019 [P] [US1] Add work-item Time tab, manual entry controls and timer beside assignee using `apps/web/components/time-tracking/work-item-time.tsx`, `apps/web/components/issues/issue-detail/root.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`. Show newest-first history and explicit time-unit estimates.

## Phase 4 — User Story 2 — Fill in a weekly timesheet (P1)

**Goal** — Authors can prepare persistent work-item rows and capture time across projects.

**Independent test** — Add a zero-hour row by link, identifier and UUID, reload, edit across two projects and import a corrected CSV. Verify manual time stays additive.

- [ ] T020 [P] [US2] Cover the owner week, rows, recents, cells and import contracts, including year boundaries, inaccessible rows and atomic apply in `apps/api/plane/tests/contract/test_timesheet_grid.py`.
- [ ] T021 [P] [US2] Cover grid duration input, source breakdown and preview row mapping in `packages/utils/src/time-tracking/grid.test.ts`.
- [ ] T022 [US2] Implement owner week opening, 30-day recents, persistent rows, cell replacement/clear and CSV preview/digest/atomic revalidation in `apps/api/plane/utils/time_tracking/grid.py` and `apps/api/plane/utils/time_tracking/import_csv.py`. Apply `data-model.md` rules for `Timesheet.last owner open`, `Timesheet row.explicitly added flag` and `Time entry.source`.
- [ ] T023 [US2] Expose weekly grid subresources in `apps/api/plane/app/views/time_grid.py` and `apps/api/plane/app/urls/time_tracking.py`.
- [ ] T024 [US2] Add the Time navigation and current-week default with week navigation in `apps/web/app/routes/core.ts`, `apps/web/app/(all)/[workspaceSlug]/time/page.tsx` and `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`.
- [ ] T025 [US2] Build the Monday–Sunday grid, row search and context, source totals and CSV preview/apply in `apps/web/components/time-tracking/week-grid.tsx`, `apps/web/components/time-tracking/import-dialog.tsx`, `apps/web/services/time-tracking.service.ts` and `packages/utils/src/time-tracking/grid.ts`.

## Phase 5 — User Story 3 — Submit, review and lock a week (P1)

**Goal** — Authors and reviewers can move a week through submission, correction, approval and reopening.

**Independent test** — Submit and edit a cross-project week, reject and resubmit, approve a fresh revision and exercise reopen with unsent and sent export fixtures.

- [ ] T026 [P] [US3] Cover routing, notifications, approval queue, comments, rejection and per-week batch outcomes in `apps/api/plane/tests/contract/test_time_approval.py`.
- [ ] T027 [P] [US3] Cover PostgreSQL races between approval and edits, moves, imports or issue deletion plus reopen with sent and unsent fixtures in `apps/api/plane/tests/integration/test_time_approval_transactions.py`.
- [ ] T028 [US3] Implement the proposed route, submit and resubmit, comments, reasoned rejection, revision-checked approval and admin reopen using shared export locks in `apps/api/plane/utils/time_tracking/approval.py` and `apps/api/plane/utils/time_tracking/export_locks.py`. Apply `data-model.md` rules for `Timesheet.status`, `Timesheet.approver or admin-queue route`, `Timesheet.submission and approval metadata`, `Timesheet.content revision`, `Week activity.optional comment or rejection reason` and `Export and export lines.reviewed revision`.
- [ ] T029 [P] [US3] Guard single, bulk, archived and background work-item deletion with the shared issue lock and an approved-time reference. Audit call sites starting from `apps/api/plane/app/views/issue/base.py`, `apps/api/plane/app/views/issue/archive.py`, `apps/api/plane/api/views/issue.py` and `apps/api/plane/bgtasks/`.
- [ ] T030 [US3] Expose approval actions, eligible queue totals, grouped entries, activity and bulk outcomes for up to 15 revisions in `apps/api/plane/app/views/time_approval.py` and `apps/api/plane/app/urls/time_tracking.py`. Send in-app and email notifications after commit from `apps/api/plane/bgtasks/time_approval_notifications.py`.
- [ ] T031 [US3] Add routing preview, submissions, week activity, reviewer comments, reject/approve, stale-review refresh, bulk outcomes and reopen feedback in `apps/web/components/time-tracking/week-review.tsx`, `apps/web/app/(all)/[workspaceSlug]/time/approvals/page.tsx`, `apps/web/app/routes/core.ts` and `apps/web/services/time-tracking.service.ts`.

## Phase 6 — User Story 4 — Report on time and export approved amounts (P2)

**Goal** — Authorized viewers can run reports and finance can maintain rates and export approved time.

**Independent test** — Compare a shared report across viewer scopes and after revocation. Reconcile approved billing and payout exports across dated rates and currencies.

- [ ] T032 [P] [US4] Cover settings/rate permissions, effective dates, saved definition sharing and warm-cache scope isolation in `apps/api/plane/tests/contract/test_time_reports.py`.
- [ ] T033 [P] [US4] Cover export formats including the Xero import fixture, missing rates, private download, snapshot reconciliation and generation/mark-sent races with reopen in `apps/api/plane/tests/integration/test_time_exports.py`.
- [ ] T034 [US4] Add rates and saved definitions in `apps/api/plane/db/models/time_reporting.py` and `apps/api/plane/db/models/__init__.py` and generate the migration and lockfile. Apply `data-model.md` definitions for `Rate card.workspace/person`, `Rate card.bill or cost kind`, `Rate card.optional project for bill overrides`, `Rate card.effective local date`, `Rate card.decimal amount`, `Rate card.currency`, `Saved report.workspace`, `Saved report.creator`, `Saved report.name`, `Saved report.normalized date range`, `Saved report.grouping`, `Saved report.filters` and `Saved report.preset`.
- [ ] T035 [US4] Implement finance-only rate CRUD and contractor classification, dated rate precedence and work-item value integration in `apps/api/plane/utils/time_tracking/rates.py`, `apps/api/plane/app/views/time_rates.py` and `apps/api/plane/app/serializers/time_entries.py`.
- [ ] T036 [P] [US4] Implement preset/custom SQL aggregates, label buckets and deduplicated totals, missing rates and a coalesced ten-minute Redis cache keyed by normalized definition and current viewer project/finance scope in `apps/api/plane/utils/time_tracking/reports.py`.
- [ ] T037 [P] [US4] Implement current approved export snapshots and sent/reopen coordination in `apps/api/plane/utils/time_tracking/exports.py` and asynchronous spreadsheet-safe CSV, Xero and currency-separated payout assets and ready notification in `apps/api/plane/bgtasks/time_exports.py`. Apply `data-model.md` rules for `Export and export lines.private asset references`, `Export and export lines.lifecycle timestamps`, `Export and export lines.reviewed revision`, `Export and export lines.currency` and `Export and export lines.amounts`.
- [ ] T038 [US4] Expose scoped saved definition management and report run, rates, and finance-only export request, list, download and mark-sent in `apps/api/plane/app/views/time_reports.py`, `apps/api/plane/app/views/time_exports.py` and `apps/api/plane/app/urls/time_tracking.py`.
- [ ] T039 [US4] Build presets, filters, grouping, shareable saved definitions and scope refresh in `apps/web/components/time-tracking/reports.tsx`, `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`, `apps/web/app/(all)/[workspaceSlug]/time/reports/page.tsx` and `apps/web/app/routes/core.ts`.
- [ ] T040 [US4] Add finance rate and contractor controls, export request and history, missing-rate rows and download/sent controls in `apps/web/components/time-tracking/finance.tsx` and `apps/web/services/time-tracking.service.ts`.

## Phase 7 — User Story 5 — Turn calendar events into logged time (P2)

**Goal** — Authors can convert eligible calendar occurrences into time entries.

**Independent test** — Sync a controlled feed with recurring, free and all-day events. Convert one eligible occurrence twice, exercise sync recovery and disconnect while retaining logged time.

- [ ] T041 [P] [US5] Cover the owner calendar contract, disabled configuration, throttling, safe diagnostics and disconnect in `apps/api/plane/tests/contract/test_time_calendar.py`.
- [ ] T042 [P] [US5] Cover controlled fetch limits, authorized destinations, recurrence/DST, pause/recovery, stale jobs and concurrent conversion in `apps/api/plane/tests/integration/test_time_calendar_sync.py`.
- [ ] T043 [US5] Select and pin a maintained RFC 5545 parser if needed in `apps/api/pyproject.toml` and `apps/api/uv.lock`. Document the selected parser alongside the worker implementation.
- [ ] T044 [US5] Add encrypted feed, occurrence and conversion receipt persistence in `apps/api/plane/db/models/time_calendar.py` and `apps/api/plane/db/models/__init__.py` and generate the migration and lockfile. Apply `data-model.md` definitions for `Calendar feed.workspace`, `Calendar feed.person`, `Calendar feed.encrypted URL`, `Calendar feed.hostname`, `Calendar feed.generation`, `Calendar feed.latest successful sync`, `Calendar feed.failure category/status`, `Calendar feed.consecutive failure count`, `Calendar feed.pause and manual throttling state`, `Calendar occurrence.feed generation`, `Calendar occurrence.stable UID/recurrence key`, `Calendar occurrence.interval`, `Calendar occurrence.display title`, `Calendar occurrence.candidate issue` and `Calendar occurrence.conversion reference`.
- [ ] T045 [US5] Implement the bounded fetch through `apps/api/plane/utils/url_security.py` in `apps/api/plane/utils/time_tracking/calendar_fetch.py`, enforcing 20 seconds, 5 MB and five redirects with operator-scoped public and private destination policy at each connection.
- [ ] T046 [US5] Implement expansion of timed non-free occurrences for the current and preceding local week, authorized item matching, generation checks and idempotent conversion through shared mutations in `apps/api/plane/utils/time_tracking/calendar.py`. Apply `data-model.md` rules for `Calendar occurrence.stable UID/recurrence key` and `Calendar occurrence.conversion reference`.
- [ ] T047 [US5] Add 15-minute dispatch for owners active within seven days, leased manual jobs, ten-failure pause, recovery and safe owner notification in `apps/api/plane/bgtasks/time_calendar.py` and `apps/api/plane/celery.py`.
- [ ] T048 [US5] Expose owner-only connect/disconnect, health, throttled Sync now and conversion in `apps/api/plane/app/views/time_calendar.py` and `apps/api/plane/app/urls/time_tracking.py`. Build the Calendar panel, chips and item picker in `apps/web/components/time-tracking/calendar.tsx`, `apps/web/components/time-tracking/week-grid.tsx` and `apps/web/services/time-tracking.service.ts`.

## Phase 8 — Polish and cross-cutting verification

Verify release criteria against the quickstart.

- [ ] T049 [P] Wire safe adoption, source, approval, calendar and report metrics at committed write and read boundaries through `apps/api/plane/utils/time_tracking/metrics.py` and the feature service call sites.
- [ ] T050 [P] Localize Time surfaces and synchronize all locale keys using `packages/i18n/src/locales/en/navigation.json`, `packages/i18n/src/locales/en/work-item.json`, `packages/i18n/src/locales/en/workspace-settings.json` and corresponding locale files. Run the i18n sync check.
- [ ] T051 [P] Profile cold and warm report p95 with two million entries and 60 authorized viewers, assess Monday cache reuse and verify zero scope leakage in `apps/api/plane/tests/integration/test_time_report_performance.py`.
- [ ] T052 Run Compose API tests, frontend checks and the Cloud/self-managed acceptance matrix in `specs/001-time-tracking/quickstart.md`. Record interaction, usability, approval turnaround, export reconciliation and rollout results against `specs/001-time-tracking/spec.md`.

## Dependencies and execution order

- Setup → foundation → US1 → US2 → US3 → US4 → US5 → final verification is the incremental delivery order.
- US1 and US2 share the foundation. US2 is independently testable using preseeded manual entries. Sequence edits to the shared URL registry and web service.
- US3 uses the shared write service and the US2 week UI. Its reopen tests seed the foundational export tables. US4 uses US3 approval and the shared reopen lock protocol.
- US5 uses the US2 grid and shared mutation service. Its backend can proceed alongside US3 and US4 after the foundation. Integrate shared routes and clients serially.
- Feature verification follows the relevant implementation. Author contract and integration cases against the design before wiring their endpoints. Run each story's independent test before its delivery checkpoint.

## Parallel execution examples

- US1 — Author the item entry contract tests and timer transaction tests together. After the browser client and store are ready, build the header and item controls together.
- US2 — Author the API grid contract tests and frontend grid unit tests together.
- US3 — Author approval contract and transaction tests together. Implement the deletion guards alongside workflow logic once the foundation lock order is available.
- US4 — Author report and export tests together. After dated rate resolution, implement scoped report aggregation alongside snapshot generation.
- US5 — Author calendar contract and worker integration tests together.

## Implementation strategy

Deliver the foundation and US1 first for an MVP that captures and displays work-item time. Add weekly capture, then approval and locking, followed by finance and calendar. Run the quickstart acceptance checks after each relevant increment and complete the cross-cutting verification before rollout.
