---
description: "Implementation tasks for workspace time tracking"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP contracts](contracts/interfaces.md), [CSV contracts](contracts/csv.md) and [acceptance guide](quickstart.md).

Paths start at the repository root. New implementation filenames are proposed. Field citations use the record and field wording from the data model, which describes several fields in prose. Write each story’s tests first and observe the missing behavior before implementing it. Register new models, routes, types and stores at their existing entry points. Include repository copyright headers and localized UI strings with each increment.

## Phase 1: Setup

Prepare the deterministic test environment and worker dependencies.

- [X] T001 [P] Pin icalendar and recurring-ical-events with the required uv version in `apps/api/pyproject.toml` and `apps/api/uv.lock`.
- [X] T002 [P] Build shared role, timezone, two-workspace and enabled/disabled project fixtures in `apps/api/plane/tests/time_tracking_fixtures.py` for the Docker pytest stack.

## Phase 2: Foundation

Establish shared storage, authorization and lock order. Generate additive migrations for the shared schema here so review can check export membership before export generation ships.

- [X] T003 [P] Extend `apps/api/plane/db/models/project.py` and `apps/api/plane/db/models/workspace.py` with the settings and role fields and preserve existing project opt-ins. Implement the field definitions in [data-model.md](data-model.md): `Project.is_time_tracking_enabled`, `Project.project_lead`, `Project.client name`, `Project.billable_default`, `Workspace time settings.workspace`, `Workspace time settings.default reviewer`, `Workspace time settings.rounding increment`, `Workspace time settings.calendar suggestions enabled`, `Workspace time settings.workspace-trusted hosts/ranges`, `WorkspaceMember.billing-manager`, `WorkspaceMember.hourly-contractor`.
- [X] T004 [P] Define live-row uniqueness, checks and lookup indexes in `apps/api/plane/db/models/time_tracking.py` for work, review, timer receipts and notification delivery per the aggregate rules. Implement the field definitions in [data-model.md](data-model.md): `Timesheet.workspace`, `Timesheet.owner`, `Timesheet.local Monday date`, `Timesheet.status`, `Timesheet.revision`, `Timesheet.submitted time`, `Timesheet.approved time`, `Timesheet.approver`, `TimesheetRow.sheet`, `TimesheetRow.Issue`, `Worklog.row`, `Worklog.local date`, `Worklog.whole minutes`, `Worklog.description`, `Worklog.billable flag`, `Worklog.origin`, `Worklog.creation time`, `RunningTimer.owner`, `RunningTimer.issue`, `RunningTimer.server UTC start`, `RunningTimer.immutable session UUID`, `RunningTimer.operation UUID`, `RunningTimer.result`, `RunningTimer.completed-session receipt`, `ReviewAssignment.sheet`, `ReviewAssignment.submission cycle`, `ReviewAssignment.assigned reviewer`, `WeeklyActivity.sheet`, `WeeklyActivity.revision`, `WeeklyActivity.actor`, `WeeklyActivity.UTC timestamp`, `WeeklyActivity.event kind`, `WeeklyActivity.entry reference`, `WeeklyActivity.review text`, `WeeklyActivity.changed fields`, `durable delivery record.event`, `durable delivery record.recipient`, `durable delivery record.channel`.
- [X] T005 [P] Define indexed rate history, manifest membership and draft/sent lifecycle in `apps/api/plane/db/models/time_finance.py`. Implement the field definitions in [data-model.md](data-model.md): `Rate history.workspace`, `Rate history.person`, `Rate history.effective local date`, `Rate history.ISO currency`, `Rate history.default bill rate`, `Rate history.default cost rate`, `Project bill overrides.workspace`, `Project bill overrides.person`, `Project bill overrides.project`, `Project bill overrides.effective date`, `Project bill overrides.currency`, `Project bill overrides.bill rate`, `FinanceExport.workspace`, `FinanceExport.requester`, `FinanceExport.kind`, `FinanceExport.project/client scope`, `FinanceExport.contractor payout scope`, `FinanceExport.calendar month`, `FinanceExport.currency`, `FinanceExport.private artifact key`, `FinanceExport.generation status`, `FinanceExport.sent actor`, `FinanceExport.sent time`, `ExportLine.export`, `ExportLine.entry`, `ExportLine.sheet/review revision`, `ExportLine.local date`, `ExportLine.person/item display identity`, `ExportLine.description`, `ExportLine.approved minutes`, `ExportLine.dated rate`, `ExportLine.currency`, `ExportLine.rounded line amount`, `ExportLine.grouping dimensions`.
- [X] T006 Register models in `apps/api/plane/db/models/__init__.py`. Generate migrations with `uv run python manage.py makemigrations db -n time_tracking_core` from apps/api and commit the generated migration and `apps/api/migrations_lockfile.txt` together. Verify upgrades preserve existing roles, settings and point estimates.
- [X] T007 Implement live item, membership, finance and deployment checks in `apps/api/plane/utils/time_tracking/access.py`, including guest scope, archived items, delegated actor/owner validation, self-managed default and Cloud entitlement. Reuse these checks across adapters and workers.
- [X] T008 Implement lazy ISO-week/row creation, sorted sheet locks, revision and approval guards in `apps/api/plane/utils/time_tracking/weeks.py`. Re-read moved entries under lock, retry changed scopes and serialize concurrent first writes.
- [X] T009 Implement entry-date Decimal rate resolution and finance-only projections in `apps/api/plane/utils/time_tracking/money.py` per research.md, including override precedence, currency minor units and missing versus zero rates. This supports item value before reports ship.

## Phase 3: User Story 1 — Record work where it happens (P1)

**Goal**: Record manual and timed work from an accessible item.

**Independent test**: Log 90 minutes on a closed item estimated at two hours as a guest. Check 30 minutes remaining, switch timers in another browser, retry the switch, and compare the lead and finance payloads using seeded rates.

- [X] T010 [P] [US1] Cover app/public CRUD, access/error parity, activity, project settings and value privacy in `apps/api/plane/tests/contract/api/test_time_entries.py`; exercise authenticated public tokens and app sessions.
- [X] T011 [P] [US1] Test duration normalization, cross-midnight splits, simultaneous starts, stop retries and rollback on a blocked save using PostgreSQL transactions in `apps/api/plane/tests/unit/test_time_capture.py`.
- [X] T012 [P] [US1] Cover equivalent duration inputs and timer focus/poll reconciliation in `apps/web/store/time/timer.test.ts` with a controlled clock and typed service stub.
- [X] T013 [US1] Expose project client, billable default and switch, workspace rounding, membership finance/contractor flags and instance availability through authorized settings APIs in `apps/api/plane/app/views/time_settings.py` and `apps/api/plane/license/urls.py`. Wire controls into project, workspace and Members settings using `apps/web/components/time/settings.tsx` and instance administration using `apps/admin/components/time-availability.tsx`.
- [X] T014 [US1] Implement validated, rounded create/edit/delete, cross-person/date moves, durable item activity and submitted-week corrections in `apps/api/plane/utils/time_tracking/entries.py`. Protect issue removal including bulk/background and soft deletion against concurrent approval. Return authorized blocking references.
- [X] T015 [US1] Implement transactional global timer start, stop-preview and stop in `apps/api/plane/utils/time_tracking/timers.py`; apply stable owner-first locking, midnight splits, bounds and session/operation receipts. Commit previous work and next timer together.
- [X] T016 [US1] Expose app entries, item totals and global timer commands in `apps/api/plane/app/views/time_entries.py` and public v1 entries in `apps/api/plane/api/views/time_entries.py`. Mount through the respective URL registries, document v1, and implement statuses, source assignment and finance projection per contracts/interfaces.md.
- [X] T017 [US1] Add typed capture services, parser and authoritative MobX timer state in `apps/web/services/time-tracking.service.ts` and `apps/web/store/time/timer.ts`, registered in `apps/web/store/root.store.ts`. Refresh on focus, changes and bounded polling across workspaces.
- [X] T018 [US1] Mount `apps/web/components/time/item-time.tsx` in detail and peek and `apps/web/components/time/running-timer.tsx` next to the assignee and in the workspace header. Render newest-first entries, TIME estimate balance, permitted value, manual/delegated editing and editable stop preview with cancellation.

## Phase 4: User Story 2 — Fill in one week across projects (P1)

**Goal**: Prepare persistent rows and reconcile daily totals across projects.

**Independent test**: Add one item by link, identifier and UUID, reopen the empty row, then set a 30-minute timed cell to 90 minutes twice. Confirm one 60-minute grid entry and atomic rejection of an import containing an inaccessible item.

- [X] T019 [P] [US2] Test both resolver mounts, recent search, row/cell operations and atomic CSV retry/error semantics in `apps/api/plane/tests/contract/app/test_time_grid.py` against both contracts.
- [X] T020 [P] [US2] Test local Monday boundaries, rounding residuals, duplicate aliases and concurrent absolute edits in `apps/api/plane/tests/unit/test_time_grid.py`.
- [X] T021 [US2] Implement local-origin reference parsing, workspace-scoped resolution and indexed 30-day recent search across all four activity sources in `apps/api/plane/utils/time_tracking/resolve.py`; expose identical peek fields and generic missing responses on app and public mounts.
- [X] T022 [US2] Implement owner-week projection, explicit rows, seven-day mixed-source totals and idempotent absolute edits in `apps/api/plane/utils/time_tracking/grid.py`; preserve other origins and empty rows. Implement whole-file validation and transactional import with row-level codes per contracts/csv.md.
- [X] T023 [US2] Expose week, recent search, row, cell and import commands in `apps/api/plane/app/views/time_grid.py`, including committed revision and representability conflicts. Add typed service/store bindings in `apps/web/store/time/week.ts`.
- [X] T024 [US2] Register current-local-week navigation in `apps/web/app/routes/core.ts` and workspace sidebar. Mount `apps/web/components/time/week-grid.tsx` with week navigation, peek-style picker, editable totals, protected minutes, import errors and empty-row removal.

## Phase 5: User Story 3 — Review and approve a week (P1)

**Goal**: Route, correct, approve and lock the reviewed version of a week.

**Independent test**: Submit a 3h/2h split, verify notifications, change a description and bulk-approve alongside an unchanged sheet. Confirm only the unchanged sheet locks. Seed a sent manifest and verify its reference blocks reopen.

- [X] T025 [P] [US3] Test preview, submission, all approval commands, queue scope, reason validation and ordered mixed bulk outcomes in `apps/api/plane/tests/contract/app/test_time_approvals.py`.
- [X] T026 [P] [US3] Race approval against entry moves, imports, timers, deletion and version changes in `apps/api/plane/tests/unit/test_time_review.py`; cover empty weeks, self-review fallback, retry delivery and draft/sent reopen races with seeded manifests.
- [X] T027 [US3] Implement routing, versioned transitions, independent per-sheet bulk transactions, audit and reopen/manifest lock order in `apps/api/plane/utils/time_tracking/review.py`. Preserve assignment on corrections, recompute on resubmission, flag pending weeks lacking a reviewer and invalidate unsent generations on reopen.
- [X] T028 [US3] Deliver committed reviewer assignments in-app and by email via an idempotent outbox consumer in `apps/api/plane/bgtasks/time_review.py`; retry per event/recipient/channel.
- [X] T029 [US3] Expose preview/assignment, owner submit, queue/detail and guarded actions per interfaces.md in `apps/api/plane/app/views/time_approvals.py`. Limit cross-project reviewer access to the review projection.
- [X] T030 [US3] Wire submission, approver preview, weekly activity and grouped review cards with comments, reject, approve, bulk feedback, refresh and admin reopen into `apps/web/components/time/approvals.tsx`, the weekly grid and `apps/web/app/routes/core.ts`.

## Phase 6: User Story 4 — Turn meetings into entries (P2)

**Goal**: Offer private calendar suggestions on the weekly grid.

**Independent test**: Sync a recurring busy workshop twice alongside all-day and free events. Convert once, retry and disconnect. Verify one surviving entry, no outstanding chips and owner-only diagnostics.

- [X] T031 [P] [US4] Test owner-only feed CRUD, sync throttle, chip visibility and conversion/retry/approval conflicts in `apps/api/plane/tests/contract/app/test_time_calendar.py`.
- [X] T032 [P] [US4] Test provider fixtures, timezone/recurrence exceptions, destination policy, deadline/size limits, pause notification and sync/disconnect races with controlled clock and transport in `apps/api/plane/tests/unit/test_time_calendar.py`.
- [X] T033 [US4] Create and register feed and occurrence models in `apps/api/plane/db/models/time_calendar.py`, generate the migration and companion lockfile. Keep converted worklogs independent of feed deletion. Implement the field definitions in [data-model.md](data-model.md): `CalendarFeed.workspace`, `CalendarFeed.owner`, `CalendarFeed.encrypted URL`, `CalendarFeed.display host`, `CalendarFeed.last timesheet open`, `CalendarFeed.last manual request`, `CalendarFeed.last attempt/success`, `CalendarFeed.HTTP status or error name`, `CalendarFeed.diagnostic text`, `CalendarFeed.consecutive failure count`, `CalendarFeed.pause state`, `CalendarOccurrence.feed`, `CalendarOccurrence.UID`, `CalendarOccurrence.normalized recurrence identity`, `CalendarOccurrence.start/end instants`, `CalendarOccurrence.display title`, `CalendarOccurrence.candidate issue`, `CalendarOccurrence.conversion receipt`.
- [X] T034 [US4] Implement encrypted subscription lifecycle and bounded pinned calendar fetching in `apps/api/plane/utils/time_tracking/calendar_feed.py` using plane/utils/url_security.py. Enforce workspace/operator destination policy on each hop, cap elapsed time/bytes/redirects, sanitize diagnostics and fail closed on encryption failure.
- [X] T035 [US4] Implement single-flight scheduled/manual sync in `apps/api/plane/bgtasks/time_calendar.py` and beat registration in `apps/api/plane/celery.py`. Track timesheet opens, enforce availability, timing and pause rules, bound recurrence expansion, reconcile authoritative busy instances and notify the owner once on pause.
- [X] T036 [US4] Expose settings toggle/trusted ranges, feed management, suggestions and idempotent conversion in `apps/api/plane/app/views/time_calendar.py`; recheck owner, item and sheet under lock and commit entry and consumed identity together.
- [X] T037 [US4] Integrate feed settings, manual sync, host-only status, inert diagnostics, matched/unmatched day chips and conversion picker into `apps/web/components/time/calendar.tsx`, workspace settings and the weekly grid.

## Phase 7: User Story 5 — Review hours and profitability (P2)

**Goal**: Run and share scoped reports using dated rates.

**Independent test**: For 2 billable and 3 total hours at bill 100 and cost 40 verify 200 value, 120 cost and 80 margin. Reopen a warm shared link as a lead and guest, then revoke access and check the next payload.

- [X] T038 [P] [US5] Test rate management, saved-definition CRUD, presets, grouping/filtering and warm shared-link role changes in `apps/api/plane/tests/contract/app/test_time_reports.py`.
- [X] T039 [P] [US5] Test entry-date rates, different currencies, missing rates, label grand totals, snapshot fallback and invalidation in `apps/api/plane/tests/unit/test_time_reports.py`.
- [X] T040 [US5] Create and register validated definitions, indexed entry facts, label bridges, daily aggregates and generation records in `apps/api/plane/db/models/time_reports.py`; generate migration and lockfile. Implement the field definitions in [data-model.md](data-model.md): `SavedReport.workspace`, `SavedReport.creator`, `SavedReport.name`, `SavedReport.definition`, `Report facts.entry`, `Report facts.workspace`, `Report facts.local date`, `Report facts.person`, `Report facts.project`, `Report facts.client`, `Report facts.approval`, `Report facts.billability`, `Report facts.minutes`, `Report facts.dated rate references`, `Report facts.currency-specific amounts`.
- [X] T041 [US5] Implement refresh/warm-up and atomic generation publication in `apps/api/plane/bgtasks/time_reports.py`; invalidate affected historical partitions on entry, review, rates, contractor, label and dimension changes.
- [X] T042 [US5] Implement filtered aggregation, utilization, distinct grand totals, per-currency margins and missing-rate hours in `apps/api/plane/utils/time_tracking/reports.py`. Use live scope and generation-aware Redis keys per research.md, with live fallback before freshness exceeds ten minutes.
- [X] T043 [US5] Expose finance-only rate CRUD and workspace report definition/run endpoints in `apps/api/plane/app/views/time_reports.py`; check definition ownership, current filter-label visibility and financial scope even on reuse.
- [X] T044 [US5] Mount rate-card editing, three presets, custom filters/groups, save/share and workspace sidebar links via `apps/web/components/time/reports.tsx` and `apps/web/app/routes/core.ts`. Render permitted currency buckets, missing-rate hours and snapshot time.

## Phase 8: User Story 6 — Close the month (P2)

**Goal**: Generate traceable monthly client and contractor files from live approved time.

**Independent test**: Mix approved/submitted entries, non-billable contractor time and two currencies. Reconcile billing, Xero and payout rows, reopen before send, regenerate after approval and confirm a sent export blocks reopen.

- [X] T045 [P] [US6] Test generate/detail/download/send, privilege revocation and stale generation conflicts in `apps/api/plane/tests/contract/app/test_time_exports.py`.
- [X] T046 [P] [US6] Test all CSV layouts, quoting, fractional-minute-value precision, zero/missing rates, currency partitions and live approval races in `apps/api/plane/tests/unit/test_time_exports.py` per contracts/csv.md.
- [X] T047 [US6] Implement live month/scope selection, immutable manifest capture, generation identity and sent/reopen coordination in `apps/api/plane/utils/time_tracking/exports.py`. Reconcile every contractor subtotal to its entries and block affected files with missing-rate hours.
- [X] T048 [US6] Render spreadsheet-safe billing, supported-region Xero template and contractor payout CSVs from manifest lines in `apps/api/plane/utils/time_tracking/export_csv.py`; preserve exact header order, stable invoice numbers, precision fallback and currency partitions per contracts/csv.md.
- [X] T049 [US6] Generate private artifacts and email authenticated links in `apps/api/plane/bgtasks/time_exports.py`. Reauthorize worker and revalidate captured revisions/generation before publishing, including retries and concurrent reopen.
- [X] T050 [US6] Expose finance-only request, status, authenticated byte download and mark-sent commands in `apps/api/plane/app/views/time_exports.py`; check live grants, stale files and approval eligibility at each applicable transition.
- [X] T051 [US6] Mount month/scope selection, export formats, currency downloads, status, missing-rate details, regeneration and send controls in `apps/web/components/time/exports.tsx` within workspace reporting.

## Phase 9: Polish and cross-cutting validation

Verify the integrated release against the role, performance and reconciliation criteria.

- [X] T052 [P] Instrument all FR-023 counts, durations, source/status breakdowns, report latency and reuse in `apps/api/plane/utils/time_tracking/metrics.py` and their service/UI call sites. Limit telemetry to the safe measurements in quickstart.md.
- [X] T053 [P] Build the slow Monday cold/warm report workload in `apps/api/plane/tests/unit/test_time_tracking_performance.py` using two million entries and 60 leads. Check p95 <1.5 seconds, hits/all requests >80%, scope revocations and ten-minute freshness.
- [ ] T054 Run the migrations/upgrade, Docker unit/contract/full suites, slow workload, client tests, pnpm checks and locale parity using `specs/001-time-tracking/quickstart.md`. Verify all six role-based flows on entitled Cloud and self-managed, disabled availability retains history, Xero demo preview reconciles, median save <10s per surface and submit-to-approve <24h using beta measurements.

## Dependencies and execution order

Setup → foundation → US1 (capture MVP) → US2 (weekly editor) → US3 (review). US4 joins after US2 and uses the shared approval guard. US5 can proceed after US1 with seeded approval states. US6 needs US3 and the foundation rate/manifest services. Integrate its UI with US5 before release. Run final validation after all six stories. Serialize migration generation and edits to shared route registries.

## Parallel execution examples

Within each story the contract suite and its unit fixtures exercise separate files. After prerequisites are complete, start T010–T012 together for US1, T019–T020 for US2, T025–T026 for US3, T031–T032 for US4, T038–T039 for US5 and T045–T046 for US6. Calendar ingestion and report projection work can overlap once their respective prerequisites are complete.

## Implementation strategy

Demo the item and timer MVP with seeded dated rates and the US1 independent test. Add weekly editing and approvals as the next P1 increments. Validate calendar conversion, reporting and month close against their own fixtures before running the integrated acceptance guide. Deploy additive migrations before enabling capture, warm projections before report traffic and stage Cloud access by plan.
