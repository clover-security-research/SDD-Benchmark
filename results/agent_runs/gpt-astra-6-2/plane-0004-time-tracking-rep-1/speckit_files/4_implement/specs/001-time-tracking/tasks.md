---
description: "Implementation tasks for WM-1820"
---

# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input** — [Specification](spec.md), [plan](plan.md), [research decisions](research.md), [data model](data-model.md), [HTTP contract](contracts/http-api.md), [calendar and finance contracts](contracts/calendar-reports-exports.md) and [acceptance exercises](quickstart.md).

Paths are repository-relative. New feature files below are implementation targets. Apply COPYRIGHT.txt to new Python and TypeScript files. Use typed DTOs, MobX, Propel controls and translated copy throughout. Include locale updates and key-parity checks with each UI increment. Write story tests before their implementation and run them against the Docker PostgreSQL stack. A [P] pair can run together once its phase and stated prerequisites are ready.

## Phase 1: Setup

Prepare the shared test environment.

- [X] T001 Initialize the API environment with setup.sh and the pinned uv version in `apps/api/pyproject.toml`. Verify existing pytest discovery with `docker-compose-test.yml` and establish reusable role, project, archived-item and timezone fixtures in `apps/api/plane/tests/conftest.py`.

## Phase 2: Foundation

Establish shared storage and authorization before enabling any adapter.

- [X] T002 [P] Add registered additive Django models, live uniqueness and planned indexes for the ledger and workflow in `apps/api/plane/db/models/time_tracking.py`. Preserve audit identities and soft-deletion semantics. Implement the field definitions in [data-model.md](data-model.md) for `Weekly timesheet.workspace`, `Weekly timesheet.person`, `Weekly timesheet.local week start`, `Weekly timesheet.status`, `Weekly timesheet.revision`, `Weekly timesheet.reviewer`, `Weekly timesheet.admin queue`, `Weekly timesheet.submitted at`, `Weekly timesheet.approved by`, `Weekly timesheet.approved at`, `Time entry.sheet`, `Time entry.workspace`, `Time entry.project`, `Time entry.issue`, `Time entry.person`, `Time entry.work date`, `Time entry.minutes`, `Time entry.description`, `Time entry.billable`, `Time entry.origin`, `Time entry.creator`, `Time entry.editor`, `Running timer.owner`, `Running timer.interval ID`, `Running timer.workspace`, `Running timer.project`, `Running timer.item`, `Running timer.start instant`, `Running timer.start timezone`, `Running timer.version`, `Prepared row.sheet`, `Prepared row.item`, `Mutation receipt.actor`, `Mutation receipt.operation`, `Mutation receipt.request key`, `Mutation receipt.request fingerprint`, `Mutation receipt.result IDs`, `Week activity.sheet`, `Week activity.actor`, `Week activity.instant`, `Week activity.type`, `Week activity.revision`, `Week activity.entry reference`, `Week activity.hours-only change summary`, `Week activity.comment`, `Week activity.rejection reason`, `Reviewer read.sheet`, `Reviewer read.reviewer`, `Reviewer read.latest detail revision served`.

- [X] T003 [P] Model scoped configuration and finance data in `apps/api/plane/db/models/project.py`, `apps/api/plane/db/models/workspace.py` and `apps/api/plane/db/models/time_finance.py`. Preserve existing toggles and keep privileged participant fields out of general serializers. Implement the field definitions in [data-model.md](data-model.md) for `Instance.deployment edition`, `Instance.release`, `Instance.Cloud entitlement`, `Instance.deployment-controlled calendar destinations`, `Workspace.default reviewer`, `Workspace.rounding minutes`, `Workspace.calendar suggestions`, `Workspace.authorized calendar servers`, `Project.is_time_tracking_enabled`, `Project.project_lead`, `Project.client name`, `Project.default billable`, `Workspace participant.billing-manager`, `Workspace participant.designated-hourly-contractor`, `Workspace participant.active membership`, `Workspace participant.last timesheet open`, `User.user_timezone`, `Default member rate.workspace`, `Default member rate.person`, `Default member rate.effective date`, `Default member rate.bill rate`, `Default member rate.cost rate`, `Default member rate.currency`, `Project bill override.workspace`, `Project bill override.person`, `Project bill override.project`, `Project bill override.effective date`, `Project bill override.bill rate`, `Project bill override.currency`, `Financial export.workspace`, `Financial export.runner`, `Financial export.kind`, `Financial export.month`, `Financial export.scope`, `Financial export.format`, `Financial export.currency`, `Financial export.job status`, `Financial export.artifact key`, `Financial export.expiry`, `Financial export.generation instant`, `Financial export.sent by`, `Financial export.sent at`, `Export line.export`, `Export line.source entry`, `Export line.sheet IDs`, `Export line.revision`, `Export line.work date`, `Export line.contractor/person`, `Export line.project/client/item descriptors`, `Export line.description`, `Export line.minutes`, `Export line.billable flag`, `Export line.applied rate identity/value`, `Export line.currency`, `Export line.amount`.

- [X] T004 Register new models in `apps/api/plane/db/models/__init__.py`, generate additive migrations via uv run python manage.py makemigrations db -n time_tracking and verify the generated `apps/api/migrations_lockfile.txt` on empty and populated databases. Repeat generation and lockfile verification for later schema tasks.

- [X] T005 Implement instance, workspace, project, delegated logging and finance checks plus the shared scoped reference resolver in `apps/api/plane/time_tracking/access.py`. Apply live membership and guest restrictions before revealing settings, include archived/closed items, exclude deleted/draft/triage, and use the same opaque miss for foreign, inaccessible or ambiguous references.

- [X] T006 Expose admin-authorized settings and grants via `apps/api/plane/app/views/time_settings.py` with existing instance and project settings adapters. Wire instance availability into `apps/admin/app/routes.ts` and workspace/project controls into `apps/web/components/time/settings.tsx`. Enforce Cloud entitlement, self-managed 1.14 defaults and deployment-bounded calendar exceptions on the server. Read history after capture is disabled.

- [X] T007 Implement effective-date decimal rate lookup and hours-only versus finance projections in `apps/api/plane/time_tracking/rates.py` for reuse by entries, reports and exports. Handle missing inputs, zero rates and separate currencies.

- [X] T008 Provide lazy local-Monday sheet creation, stable item/sheet locking, approved-state guards, revision increments, durable activity and permission-checked request receipts in `apps/api/plane/time_tracking/ledger.py`. Reuse these transaction primitives across every writer, locking both ends of moves.

## Phase 3: User Story 1 — Record work as it happens (P1)

**Goal** — Deliver work-item logging and cross-device timers.

**Independent test** — Have a guest log 1h 30m on a closed item, switch a timer across devices and compare the resulting hours and amount visibility as engineer and finance.

- [X] T009 [P] [US1] Cover browser CRUD, resolver, item summary, roles, disabled status and timer conflicts in `apps/api/plane/tests/contract/app/test_time_entries.py`.

- [X] T010 [P] [US1] Cover v1 API-key entry/timer/resolve parity, delegated logging, replay after revocation and finance omission in `apps/api/plane/tests/contract/api/test_time_entries.py`.

- [X] T011 [P] [US1] Cover rounding, DST, multi-day splits, simultaneous starts/stops and failed switch rollback using separate PostgreSQL connections for races in `apps/api/plane/tests/unit/test_time_ledger.py`.

- [X] T012 [US1] Implement duration parsing, single rounding and manual/API entry CRUD including moves in `apps/api/plane/time_tracking/entries.py`. Validate both scopes and participation, append IssueActivity for both affected items, and summarize newest-first entries against time-based estimates.

- [X] T013 [US1] Implement owner-serialized start, switch, fixed-end stop preview and editable confirmation in `apps/api/plane/time_tracking/timers.py`. Split elapsed intervals at local midnight and the entry cap. Commit all segments with the interval change and replay receipt.

- [X] T014 [US1] Mount the browser and v1 entry, resolve and timer endpoints from contracts/http-api.md via `apps/api/plane/app/views/time_entries.py` and `apps/api/plane/api/views/time_entries.py` and their respective URLconfs. Honor pagination, interface-specific origin, opaque cross-workspace timers and documented status codes.

- [X] T015 [US1] Add typed client and shared active timer state in `packages/types/src/time-tracking.ts`, `packages/services/src/time-tracking.service.ts` and `apps/web/store/time-tracking.store.ts`. Refresh on focus, command completion and bounded visible polling, including when idle. Extend these clients as each subsequent interface lands.

- [X] T016 [US1] Mount timer controls beside the assignee and in the workspace header, and replace the Worklog placeholder using `apps/web/components/time/item-time.tsx`. Include manual CRUD, editable stop form, project defaults, avatar/date/details, estimate/remaining and authorized amounts.

## Phase 4: User Story 2 — Fill in one week across projects (P1)

**Goal** — Prepare and reconcile the owner’s week, including empty weeks.

**Independent test** — Add a cross-project item by link, reopen the week, raise a 30-manual + 15-grid cell to 60, verify the manual 30 remains and submit an empty week.

- [X] T017 [P] [US2] Cover current/week reads, recent and direct lookup, rows, cells, CSV and empty submission including prospective reviewer and notifications in `apps/api/plane/tests/contract/app/test_timesheet.py`.

- [X] T018 [P] [US2] Cover concurrent saves, exact retries, stale imports, other-source floors and deterministic reviewer fallback in `apps/api/plane/tests/unit/test_timesheet.py`.

- [X] T019 [US2] Implement seven-day grid reads, recent lookup across four indexed activity sources, last-open recording, owner-only prepared rows and delta-based cell writes in `apps/api/plane/time_tracking/weeks.py`. Enforce exact representable totals, delete zero deltas and return normalized totals and revision.

- [X] T020 [US2] Implement atomic CSV import in `apps/api/plane/time_tracking/week_import.py` through the same resolver and cell writer, validating all lines, duplicate cells, dates, totals, observed revision and replay identity.

- [X] T021 [US2] Implement prospective/actual routing, owner submission including zero hours and durable deduplicated after-commit email/in-app notices in `apps/api/plane/time_tracking/submission.py` and `apps/api/plane/bgtasks/time_review.py`. Rank eligible leads by minutes and recency, skip self, then use default and eligible admin queue. Preserve routing on edits and recalculate on resubmission.

- [X] T022 [US2] Mount weeks, recent search, rows, cells, import and submit handlers in `apps/api/plane/app/views/weeks.py` per contracts/http-api.md, enforcing owner scope on all operations.

- [X] T023 [US2] Register workspace Time navigation and current-week route in `apps/web/app/routes.ts` and build the week picker, seven-day grid, paste/search metadata, retained rows, floor-aware edits, import errors, activity, prospective reviewer and submission state in `apps/web/components/time/my-timesheet.tsx`.

## Phase 5: User Story 3 — Review and lock a week (P1)

**Goal** — Review complete revisions and lock approved time.

**Independent test** — Submit a split week, comment, correct, reject and resubmit. Bulk approve two reviewed weeks alongside a stale third, then compare reopening with and without a seeded sent line.

- [X] T024 [P] [US3] Cover list/detail, narrow guest assignment, self-review denial, comments, rejection, partial bulk outcomes, notifications and admin reopening in `apps/api/plane/tests/contract/app/test_time_approvals.py`.

- [X] T025 [P] [US3] Cover edit/move/insert/delete versus approval, including empty weeks, item cascades and sent-line reopen checks with distinct database connections in `apps/api/plane/tests/unit/test_time_approval_races.py`.

- [X] T026 [US3] Implement scoped review list and grouped detail/read receipts, append-only comments, reasoned rejection, revision-checked approval, per-sheet bulk outcomes and admin reopen in `apps/api/plane/time_tracking/approvals.py`. Share ledger locks and reject reopen against any sent manifest line.

- [X] T027 [US3] Apply synchronized approved-time guards across single, bulk, app, v1 and cascading deletion paths through `apps/api/plane/time_tracking/deletion.py` and their existing callers. Return only scoped affected time on refusal.

- [X] T028 [US3] Register approvals endpoints from contracts/http-api.md in `apps/api/plane/app/views/approvals.py`. Surface stale revisions for refresh and scope assignment access strictly to that review.

- [X] T029 [US3] Build assigned/admin queues, grouped cards, activity, comments, correction refresh, reject/approve, selected bulk results and admin reopen in `apps/web/components/time/approvals.tsx` and mount in workspace Time.

## Phase 6: User Story 4 — Turn meetings into time (P2)

**Goal** — Convert eligible calendar occurrences once.

**Independent test** — Sync a feed with timed busy, free and all-day events. Convert the workshop twice, then fail sync and disconnect. Verify one saved interval, safe owner diagnostics and retained time.

- [X] T030 [P] [US4] Cover feed lifecycle, owner isolation, throttling, suggestions, conversion retry and calendar-off behavior in `apps/api/plane/tests/contract/app/test_time_calendar.py`.

- [X] T031 [P] [US4] Cover controlled feed fixtures for bounded destinations, redirects, recurrence edits/cancellation, active-window scheduling, stale workers, pause/resume and concurrent conversion in `apps/api/plane/tests/unit/test_calendar_sync.py`.

- [X] T032 [US4] Add pinned ICS/recurrence dependencies in `apps/api/pyproject.toml` via required uv and regenerate `apps/api/uv.lock`.

- [X] T033 [US4] Model connection, occurrence and durable conversion receipts in `apps/api/plane/db/models/time_calendar.py` and generate registered migrations as in T004. Implement the field definitions in [data-model.md](data-model.md) for `Calendar connection.workspace`, `Calendar connection.owner`, `Calendar connection.encrypted secret URL`, `Calendar connection.display host`, `Calendar connection.generation`, `Calendar connection.last manual request`, `Calendar connection.last attempt`, `Calendar connection.successful sync`, `Calendar connection.consecutive failures`, `Calendar connection.paused-at`, `Calendar connection.bounded error name/status`, `Calendar connection.sanitized plain-text diagnostic`, `Occurrence.connection`, `Occurrence.UID`, `Occurrence.recurrence identity`, `Occurrence.actual start`, `Occurrence.actual end`, `Occurrence.display title`, `Occurrence.suggested item`, `Occurrence.conversion status`, `Conversion.occurrence`, `Conversion.generated entry`, `Conversion.midnight-split entries`.

- [X] T034 [US4] Implement worker-only decryption and calendar fetch in `apps/api/plane/time_tracking/calendar_fetch.py` using the existing pinned URL transport. Enforce deployment policy at every hop, shared deadline, redirect and decoded-size limits, bounded redacted diagnostics and secret-free logging.

- [X] T035 [US4] Implement serialized generation-checked sync and Beat scheduling in `apps/api/plane/bgtasks/calendar_sync.py`. Bound recurrence expansion, filter the two local weeks, reconcile moved/cancelled events, preserve last good results on error, enforce manual cooldown and pause/notify once at threshold.

- [X] T036 [US4] Mount feed, sync, suggestions and convert handlers in `apps/api/plane/app/views/time_calendar.py`. Match scoped references, recheck at conversion, use occurrence and sheet locks for atomic splits, invalidate workers on replacement and retain receipts/time on deletion.

- [X] T037 [US4] Integrate owner feed settings, sync health, plain-text diagnostics and day chips with confirmation and item selection into the grid using `apps/web/components/time/calendar.tsx`.

## Phase 7: User Story 5 — Review hours and profitability (P2)

**Goal** — Share report definitions with viewer-scoped totals.

**Independent test** — Open one finance-saved report as two differently scoped leads, then as finance. Verify current membership, missing rates, a midmonth override and like-currency margins on cold and reused results.

- [X] T038 [P] [US5] Cover rate administration, saved definition CRUD, sharing, presets, filters, finance field omission and revoked membership on repeated opens in `apps/api/plane/tests/contract/app/test_time_reports.py`.

- [X] T039 [P] [US5] Cover effective rate selection, overlapping label groups, distinct totals, zero-hour utilization, separate currencies and scope-equivalent cache reuse in `apps/api/plane/tests/unit/test_time_reports.py`.

- [X] T040 [US5] Register and migrate saved definitions in `apps/api/plane/db/models/time_reports.py` using the T004 workflow. Implement the field definitions in [data-model.md](data-model.md) for `Saved report.workspace`, `Saved report.creator`, `Saved report.name`, `Saved report.report kind`, `Saved report.validated grouping`, `Saved report.date range`, `Saved report.filters`.

- [X] T041 [US5] Implement scoped PostgreSQL aggregation and coalesced Redis reuse in `apps/api/plane/time_tracking/reports.py`. Apply project/finance scope before all details and totals, support every contracted preset/filter/group, calculate distinct grand totals before label expansion and key freshness by normalized definition, effective scope and data generation.

- [X] T042 [US5] Expose finance-only dated rate CRUD, contractor designation, report run and saved-definition routes in `apps/api/plane/app/views/time_reports.py`. Reauthorize shared links and downloads on access and keep monetary fields out of ordinary payloads and errors.

- [X] T043 [US5] Mount report builder, filters, grouped results, rate/contractor administration, saved sidebar links and sharing in `apps/web/components/time/reports.tsx`. Render hours, approved/billable totals, utilization and authorized currency-specific measures and missing-rate indicators.

## Phase 8: User Story 6 — Close the billing month (P2)

**Goal** — Settle approved billing and contractor payouts with immutable provenance.

**Independent test** — Generate the EUR 100 billing and EUR 80 payout fixture. Exclude submitted hours and non-contractor guests, reject a stale send, then mark a regenerated file sent and verify the reopen guard.

- [X] T044 [P] [US6] Cover async create/status/download/sent, expiry, revoked finance access, CSV and Xero reconciliation, split payout currencies and idempotent sent acknowledgement in `apps/api/plane/tests/contract/app/test_time_exports.py`.

- [X] T045 [P] [US6] Cover manifest reconciliation against changed lines, new qualifying entries, initially empty selections, rate edits, approval and concurrent reopen/send on PostgreSQL in `apps/api/plane/tests/unit/test_time_export_races.py`.

- [X] T046 [US6] Implement approved month selection and line snapshots in `apps/api/plane/time_tracking/settlement.py`. Apply effective rates, finance scope, contractor designation, decimal line settlement and missing-rate failures. Retain entry provenance when grouping payouts.

- [X] T047 [US6] Implement CSV and Xero invoice-template writers in `apps/api/plane/time_tracking/export_formats.py`, handling formula text, escaping, per-currency payouts, stable invoice references, minor units and rejection of unrepresentable Xero lines.

- [X] T048 [US6] Implement worker reauthorization, consistent snapshot, private file publication after successful write, job status and email with expiring authenticated download in `apps/api/plane/bgtasks/time_exports.py`.

- [X] T049 [US6] Implement idempotent mark-sent and regeneration conflicts in `apps/api/plane/time_tracking/send_export.py`. Coordinate all finance-changing commands using bounded serializable retries, lock sheets/exports deterministically and compare the entire newly eligible set, content, currencies and amounts before freezing.

- [X] T050 [US6] Mount finance-only create/status/file/sent routes in `apps/api/plane/app/views/time_exports.py` and build month/scope/format, delivery, reconciliation errors and sent status controls in `apps/web/components/time/exports.tsx`.

## Phase 9: Polish and release validation

Use measured outcomes for the staged release gates in plan.md.

- [X] T051 Instrument FR-024 events and aggregates in `apps/api/plane/time_tracking/metrics.py` and browser interactions in `apps/web/components/time/metrics.ts`. Deduplicate by event ID, exclude private text, URLs and money, and reconcile all numerators and denominators against known fixture actions.

- [X] T052 Build the two-million-entry, 60-lead cold/warm report exercise in `apps/api/plane/tests/smoke/test_time_report_load.py`. Measure permission lookup through rendering, cross-check per-scope totals and tune indexes/cache fills until SC-003 passes.

- [ ] T053 Run the isolated API unit/contract/race suite via `docker-compose-test.yml`, frontend type/lint/format checks and locale parity. Exercise compatible readers before enabling writers and workers on Cloud and self-managed deployments.

- [ ] T054 Execute `specs/001-time-tracking/quickstart.md` at the plan’s dogfood, beta/RC and GA gates. Record per-path logging medians, beta approval time, report latency/reuse, partner reconciliation and self-managed Exchange outcomes against SC-001–005.

## Dependencies and execution order

Setup → Foundation → US1 → US2. US3 and US4 can proceed after US2. US5 can proceed after Foundation using seeded ledger entries. US6 integrates US3 approval and US5 rate administration. All six stories precede final release validation. Serialize shared client, route, model registry and migration-lockfile edits.

## Parallel execution examples

After the relevant prerequisites, pair the independent test files within each story: US1 T009/T010, US2 T017/T018, US3 T024/T025, US4 T030/T031, US5 T038/T039 and US6 T044/T045. T002 and T003 can also be modeled concurrently before registration.

## Implementation strategy

Deliver setup, foundation and US1 as the MVP. Seed dated rates to verify finance projections before the rate editor ships. Add the weekly grid and review for dogfood, then calendar, reports and settlement in independently verified increments. Use seeded approved sheets, rates or sent manifests where an independent story check needs downstream data.
