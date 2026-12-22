---
description: "Implementation tasks for the time tracking feature"
---

# Tasks: Time Tracking, Timesheets and Billable Reports

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [web contract](contracts/web.md) and [validation guide](quickstart.md).

**Format** Sequential task IDs and story labels identify checklist work. `[P]` marks tasks that can run together once their listed prerequisites are ready. Add the repository copyright header to new Python and TypeScript files.

**Planning decision** Put the finance grant predicate and effective rate lookup in the foundation because US1 includes finance-only value. US1 can verify value with seeded rates and grants. US4 provides the management surfaces. Put export membership and invalidation primitives in the foundation so US3 can verify reopening with seeded exports.

## Phase 1 — Setup

**Purpose** Prepare the existing development and test environments.

- [ ] T001 Prepare the existing local and test stacks with `setup.sh`, `docker-compose-local.yml`, `docker-compose-test.yml` and the toolchain pinned in `apps/api/pyproject.toml` and `package.json`. Verify the unit runner per `apps/api/tests/RUNNING_TESTS.md`.

## Phase 2 — Foundation

**Goal** Establish ledger, settings, permissions and transaction primitives before story work.

- [ ] T002 Add unit coverage for canonical dates, rounding, schema uniqueness, rollout, finance membership and effective-rate precedence in `apps/api/plane/tests/unit/test_time_foundation.py`.
- [ ] T003 Define ledger, review and settings tables with database checks, partial uniqueness and query indexes in `apps/api/plane/db/models/time_tracking.py` using [data-model.md](data-model.md) definitions for `Time entry.UUID`, `Time entry.workspace`, `Time entry.issue`, `Time entry.person`, `Time entry.week`, `Time entry.local date`, `Time entry.minutes`, `Time entry.description`, `Time entry.billable`, `Time entry.source`, `Time entry.actor`, `Time entry.timestamps`, `Time entry.deletion marker`; `Timesheet.workspace`, `Timesheet.person`, `Timesheet.Monday date`, `Timesheet.state`, `Timesheet.content version`, `Timesheet.routing mode`, `Timesheet.assigned reviewer`, `Timesheet.dominant project`, `Timesheet.submission timestamp`, `Timesheet.approval timestamp`, `Timesheet.approved-by`; `Timesheet row.week`, `Timesheet row.issue`, `Timesheet row.added by`, `Timesheet row.created at`; `Timer.owner`, `Timer.UUID`, `Timer.workspace`, `Timer.issue`, `Timer.UTC start`, `Timer.captured local date`, `Timer.billable default`, `Timer.stop-request UTC instant`; `Mutation receipt.actor`, `Mutation receipt.operation`, `Mutation receipt.idempotency key`, `Mutation receipt.request fingerprint`, `Mutation receipt.result locator`; `Week activity.week`, `Week activity.actor`, `Week activity.event`, `Week activity.occurred-at`, `Week activity.content version`, `Week activity.reason`, `Week activity.comment`, `Week activity.scoped entry-change data`; `Workspace time settings.workspace`, `Workspace time settings.default approver`, `Workspace time settings.rounding increment`, `Workspace time settings.calendar enabled`, `Workspace time settings.permitted internal destinations`.
- [ ] T004 Extend `apps/api/plane/db/models/project.py` and `apps/api/plane/db/models/estimate.py` using [data-model.md](data-model.md) definitions for `Project.tracking switch`, `Project.client name`, `Project.default billable` and `EstimatePoint.estimate minutes`. Preserve existing switch and estimate behavior.
- [ ] T005 Define finance access, rates and export membership tables with lifecycle and lookup indexes in `apps/api/plane/db/models/time_finance.py` using [data-model.md](data-model.md) definitions for `Billing grant.workspace`, `Billing grant.person`, `Billing grant.active finance grant`, `Billing grant.actor`, `Billing grant.timestamps`; `Contractor profile.workspace`, `Contractor profile.person`, `Contractor profile.hourly-contractor classification`, `Contractor profile.actor`, `Contractor profile.timestamps`; `Rate.workspace`, `Rate.person`, `Rate.kind`, `Rate.project`, `Rate.effective date`, `Rate.decimal hourly amount`, `Rate.ISO currency`; `Export.workspace`, `Export.requester`, `Export.month`, `Export.kind`, `Export.format`, `Export.scope`, `Export.generation state`, `Export.private artifact references`, `Export.errors`, `Export.timestamps`, `Export.sent actor`; `Export entry.export`, `Export entry.entry`, `Export entry.week`, `Export entry.captured version`, `Export entry.frozen detail`, `Export entry.applicable rate`, `Export entry.minutes`, `Export entry.amount`, `Export entry.currency`.
- [ ] T006 Register the models in `apps/api/plane/db/models/__init__.py`. Generate the Django migration under `apps/api/plane/db/migrations/` and regenerate `apps/api/migrations_lockfile.txt` through makemigrations. Confirm migration preserves existing tracking settings.
- [ ] T007 Implement server-authoritative instance/Cloud, workspace and project gates in `apps/api/plane/utils/time_availability.py` and instance configuration in `apps/api/plane/license/api/views/instance.py`. Wire the matching admin control through `apps/admin/app/routes.ts` and `apps/admin/components/settings/time-availability.tsx` (FR-021).
- [ ] T008 Implement shared workspace item reference resolution, live work-item visibility and author/delegate eligibility in `apps/api/plane/utils/time_eligibility.py`. Reuse guest visibility in `apps/api/plane/app/permissions/base.py` and distinguish disabled tracking, inaccessible targets and malformed references.
- [ ] T009 Implement canonical timezone/week creation, exact cell versus configured entry rounding, ordered issue/week locking and version checks in `apps/api/plane/utils/time_weeks.py`. Implement the shared week-before-export lock, sent-block and unsent invalidation primitive in `apps/api/plane/utils/time_export_locks.py`.
- [ ] T010 Implement live finance access, dated rate precedence and decimal/currency arithmetic in `apps/api/plane/utils/time_pricing.py` for worklog, report and export consumers.

## Phase 3 — US1: Log time on a work item (P1, MVP)

**Goal** Deliver work-item worklogs, a person-wide timer and scoped entry values (FR-001–004, FR-013, FR-015, FR-021).

**Independent test** As a guest, log 90 minutes on a closed item. Replace a timer across two sessions and verify one prior save. Compare estimate and logged hours as an ordinary viewer and value as finance. Exercise API-key CRUD and a blocked stop.

### Tests

- [ ] T011 [P] [US1] Cover duration input, rate visibility, audit, deletion and date-move guards plus PostgreSQL timer replacement and retry in `apps/api/plane/tests/unit/test_time_worklogs.py`.
- [ ] T012 [P] [US1] Cover session worklogs, item resolver and timer contracts in `apps/api/plane/tests/contract/test_session_time_worklogs.py`.
- [ ] T013 [P] [US1] Cover API-key worklog CRUD and resolver parity, including throttling, project disablement and locked entries in `apps/api/plane/tests/contract/test_public_time_worklogs.py`.

### Implementation

- [ ] T014 [US1] Implement transactional create/update/delete, both-week checks, delegated entry rules, issue and submitted-week activity, and version updates in `apps/api/plane/utils/time_worklogs.py`. Implement the shared deletion guard with authorized conflict references and wire it through issue, intake, bulk and project-cascade deletion views under `apps/api/plane/app/views/` and `apps/api/plane/api/views/`.
- [ ] T015 [US1] Implement transactional timer start/replacement, prepare-stop freeze, editable confirmation and receipt replay in `apps/api/plane/utils/time_timer.py`. Save prior time once, preserve blocked timers, and recheck expected UUID and eligibility.
- [ ] T016 [US1] Expose session worklog list/write, canonical resolver and timer routes with DRF validation, authorized pricing projection and estimate mapping in `apps/api/plane/app/views/time_worklogs.py`, `apps/api/plane/app/serializers/time_worklogs.py` and `apps/api/plane/app/urls/time_worklogs.py`.
- [ ] T017 [US1] Expose schema-documented public integration CRUD and item resolution in `apps/api/plane/api/views/time_worklogs.py`, `apps/api/plane/api/serializers/time_worklogs.py` and `apps/api/plane/api/urls/time_worklogs.py`. Reuse the shared service with existing key identity and throttle.
- [ ] T018 [US1] Register both URL modules with the existing API roots in `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/api/urls/__init__.py`.
- [ ] T019 [US1] Expose project-admin client and billable defaults alongside the tracking switch and wire estimate-minute configuration through project/estimate settings in `apps/api/plane/app/views/project/base.py` and `apps/web/components/time/project-settings.tsx`.
- [ ] T020 [US1] Add strict worklog and timer types, clients and MobX reconciliation in `packages/types/src/time-worklogs.ts`, `packages/services/src/time-worklogs.service.ts` and `apps/web/store/time/timer.store.ts`.
- [ ] T021 [US1] Mount work-item header actions and the Time tab in the existing issue details surfaces via `apps/web/components/time/work-item-time.tsx`. Present native estimate, mapped remaining/overrun, newest-first details, and authorized value. Mount the active item clock and editable stop flow in `apps/web/components/time/active-timer.tsx` and the workspace header, with focus/poll refresh and cross-workspace navigation.

## Phase 4 — US2: Fill in a weekly timesheet (P1)

**Goal** Deliver cross-project weeks, retained rows, exact grid edits and CSV import (FR-005–007, FR-021).

**Independent test** Add two items via links, identifiers and UUIDs, reload to see zero-hour rows and edit a 45-minute cell to 60 while preserving its 30 manual minutes. Repeat the import with an invalid row and verify convergence and row errors.

### Tests

- [ ] T022 [P] [US2] Cover residual calculations, atomic week creation and concurrent cell writes in `apps/api/plane/tests/unit/test_timesheet_grid.py`.
- [ ] T023 [P] [US2] Cover mine, item search, rows, cells, CSV import and workspace settings contracts in `apps/api/plane/tests/contract/test_timesheet_grid.py`.

### Implementation

- [ ] T024 [US2] Implement cross-project item search from recent assignments, creation, comments and worklogs, explicit row retention/removal, week and cell read projections, and residual writes in `apps/api/plane/utils/timesheet_grid.py`. Use the shared write and audit rules.
- [ ] T025 [US2] Implement bounded UTF-8 CSV parsing with exact header/date/minute validation, duplicate-cell detection, row-level outcomes and independent cell commits in `apps/api/plane/utils/timesheet_import.py`.
- [ ] T026 [US2] Expose mine, search, rows, cells, import and workspace settings with canonical cards and admin settings validation in `apps/api/plane/app/views/timesheet_grid.py`, `apps/api/plane/app/serializers/timesheet_grid.py` and `apps/api/plane/app/urls/timesheet_grid.py`. Register under the session API root.
- [ ] T027 [US2] Add timesheet types, client and MobX state in `packages/types/src/timesheet-grid.ts`, `packages/services/src/timesheet-grid.service.ts` and `apps/web/store/time/timesheet.store.ts`.
- [ ] T028 [US2] Add Time navigation and My timesheet landing in `apps/web/app/routes.ts` and `apps/web/components/workspace/sidebar/time-navigation.tsx`. Render accessible week navigation, row search, keyboard editing, inline errors and import in `apps/web/components/time/timesheet-grid.tsx`, and admin workspace settings in `apps/web/components/time/workspace-settings.tsx`.

## Phase 5 — US3: Submit and approve a week (P1)

**Goal** Deliver routing, review, locking, reopen and audit (FR-011–015).

**Independent test** Seed a mixed-project week and a zero-hour week. Verify assignment and notifications, reject/resubmit, approve one valid bulk selection, flag one stale selection and block reopening on sent membership.

### Tests

- [ ] T029 [P] [US3] Cover routing ties and fallback, departed approvers, approval versus correction and reopen rules in `apps/api/plane/tests/unit/test_timesheet_review.py`.
- [ ] T030 [P] [US3] Cover preview, submission, queue/detail, comment, reject, approve, reopen, bulk results and activity contracts in `apps/api/plane/tests/contract/test_timesheet_review.py`.

### Implementation

- [ ] T031 [US3] Implement routing preview and stored assignment, current reviewer eligibility and scoped breakdowns, state/version transitions, comment/rejection validation, reopen and typed audit events in `apps/api/plane/utils/timesheet_review.py`. Use individual transactions for bulk actions and the shared export lock protocol for reopening.
- [ ] T032 [US3] Integrate durable timesheet inbox notifications and on-commit email dispatch, with review links, in `apps/api/plane/bgtasks/time_notifications.py`, `apps/api/plane/app/views/notification/base.py` and `apps/web/components/workspace-notifications/sidebar/notification-card/content.tsx`.
- [ ] T033 [US3] Expose review, activity and independent per-week bulk results in `apps/api/plane/app/views/timesheet_review.py`, `apps/api/plane/app/serializers/timesheet_review.py` and `apps/api/plane/app/urls/timesheet_review.py`. Register under the session API root.
- [ ] T034 [US3] Add review types, API client and state in `packages/types/src/timesheet-review.ts`, `packages/services/src/timesheet-review.service.ts` and `apps/web/store/time/review.store.ts`.
- [ ] T035 [US3] Integrate week submission preview, status and scoped history in `apps/web/components/time/timesheet-grid.tsx`. Add queue and detail with stale reload, individual bulk outcomes, refresh, comments, rejection and reopen in `apps/web/components/time/approvals.tsx` and register its route and Time navigation.

## Phase 6 — US4: Report hours and export approved time (P2)

**Goal** Deliver scoped reporting, finance administration and private export lifecycle (FR-016–020).

**Independent test** Seed open and approved time and dated rates. Open one shared report as two leads and finance, revoke access and reload, then reconcile billing and payout by date and currency and verify missing-rate and reopen/send outcomes.

### Tests

- [ ] T036 [P] [US4] Cover settings grants, rates and contractor, saved/query and export history, generation, download and mark-sent contracts in `apps/api/plane/tests/contract/test_time_finance.py`.
- [ ] T037 [P] [US4] Cover permission-scoped cache, missing rates, labels and currency totals in `apps/api/plane/tests/unit/test_time_reports.py`.
- [ ] T038 [P] [US4] Cover CSV/Xero fixtures, authorized artifact access and publish/send versus reopen using separate PostgreSQL connections in `apps/api/plane/tests/unit/test_time_exports.py`.

### Implementation

- [ ] T039 [US4] Define saved report storage, registered in `apps/api/plane/db/models/__init__.py`, and generate its Django migration in `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt` in `apps/api/plane/db/models/saved_time_report.py` using [data-model.md](data-model.md) definitions for `Saved report.workspace`, `Saved report.owner`, `Saved report.name`, `Saved report.validated definition`, `Saved report.timestamps`.
- [ ] T040 [US4] Implement scope resolution and saved definition CRUD plus indexed preset/custom aggregates and single-flight Valkey snapshots in `apps/api/plane/utils/time_reports.py`. Apply fresh project and finance scope to cache identity, return at most ten-minute snapshots, and preserve per-entry grand totals, utilization ratios and currency availability.
- [ ] T041 [US4] Implement live approved membership selection, frozen pricing and blockers in `apps/api/plane/utils/time_exports.py`. Make publish and mark-sent revalidate versions with week-before-export locking and retain history. Render standard billing, Xero template plus detail, and contractor payout CSVs with currency partitioning and formula neutralization in `apps/api/plane/utils/time_export_csv.py`.
- [ ] T042 [US4] Implement idempotent private file generation, cleanup and authenticated-link email in `apps/api/plane/bgtasks/time_exports.py`. Reuse existing private storage and on-commit dispatch.
- [ ] T043 [US4] Expose saved reports/query, finance grants and rates, contractor flags and lifecycle endpoints in `apps/api/plane/app/views/time_finance.py`, `apps/api/plane/app/serializers/time_finance.py` and `apps/api/plane/app/urls/time_finance.py`. Recheck finance capability for every status, file download and send. Register under the session API root.
- [ ] T044 [US4] Add report and finance types, clients and scoped state in `packages/types/src/time-finance.ts`, `packages/services/src/time-finance.service.ts` and `apps/web/store/time/finance.store.ts`.
- [ ] T045 [US4] Build presets, custom filters, saved links and scoped results in `apps/web/components/time/reports.tsx`. Build rate/grant controls and export history, status, blockers and authenticated downloads in `apps/web/components/time/finance.tsx`. Register routes and Time navigation.

## Phase 7 — US5: Convert calendar meetings into time (P3)

**Goal** Deliver owner-only read-only calendar feeds, safe sync and idempotent grid conversion (FR-008–010).

**Independent test** Sync authorized busy, free, all-day and recurring events through a DST change. Convert a match twice and verify one worklog. Exercise throttle, redacted failure and pause, then disconnect and confirm the worklog remains.

### Tests

- [ ] T046 [P] [US5] Cover feed, sync, suggestions and conversion contracts including owner-only responses in `apps/api/plane/tests/contract/test_time_calendar.py`.
- [ ] T047 [P] [US5] Cover mocked destination/redirect denial, recurrence and DST, throttling/pause and atomic conversion replay in `apps/api/plane/tests/unit/test_time_calendar.py`.

### Implementation

- [ ] T048 [US5] Pin a compatible ICS parser and recurrence dependency via uv in `apps/api/pyproject.toml` and `apps/api/uv.lock`.
- [ ] T049 [US5] Define feed, usage, suggestions and durable replay receipt storage in `apps/api/plane/db/models/time_calendar.py` using [data-model.md](data-model.md) definitions for `Calendar feed.workspace`, `Calendar feed.owner`, `Calendar feed.encrypted URL`, `Calendar feed.host`, `Calendar feed.generation`, `Calendar feed.stable source fingerprint`, `Calendar feed.refresh timestamps`, `Calendar feed.last status`, `Calendar feed.sanitized diagnostic`, `Calendar feed.failure count`, `Calendar feed.pause state`; `Timesheet usage.workspace`, `Timesheet usage.owner`, `Timesheet usage.last My timesheet open`; `Suggestion.feed`, `Suggestion.UID`, `Suggestion.original recurrence occurrence key`, `Suggestion.UTC interval`, `Suggestion.display title`, `Suggestion.matched issue`, `Suggestion.sync revision`; `Conversion receipt.workspace`, `Conversion receipt.owner`, `Conversion receipt.stable source fingerprint`, `Conversion receipt.UID`, `Conversion receipt.original occurrence key`, `Conversion receipt.resulting entry reference`.
- [ ] T050 [US5] Register models in `apps/api/plane/db/models/__init__.py`, generate the calendar migration and `apps/api/migrations_lockfile.txt`, and record recent owner usage from mine in `apps/api/plane/app/views/timesheet_grid.py`.
- [ ] T051 [US5] Implement calendar destination controls using the pinned transport in `apps/api/plane/utils/url_security.py`, authenticated encryption and per-hop policy in `apps/api/plane/utils/time_calendar_transport.py`. Support deployment-approved internal servers narrowed by workspace settings, and bound and sanitize diagnostics.
- [ ] T052 [US5] Implement bounded recurrence expansion, eligible reference matching, successful-refresh reconciliation, manual claims, disconnect and atomic receipt-backed conversion in `apps/api/plane/utils/time_calendar.py`. Recheck generation, gates and normal entry rules on writes.
- [ ] T053 [US5] Schedule the 15-minute recent-usage sweep in `apps/api/plane/celery.py` and implement idempotent sync, stale-job suppression and pause notification in `apps/api/plane/bgtasks/time_calendar.py`.
- [ ] T054 [US5] Expose feed status/setup/disconnect, manual sync and suggestion list/conversion in `apps/api/plane/app/views/time_calendar.py`, `apps/api/plane/app/serializers/time_calendar.py` and `apps/api/plane/app/urls/time_calendar.py`. Register under the session API root.
- [ ] T055 [US5] Add calendar types, client and state in `packages/types/src/time-calendar.ts`, `packages/services/src/time-calendar.service.ts` and `apps/web/store/time/calendar.store.ts`.
- [ ] T056 [US5] Mount the feed panel and suggestion/reassignment controls via `apps/web/components/time/calendar-panel.tsx` and `apps/web/components/time/timesheet-grid.tsx`. Render diagnostics as inert text and reconcile converted cells.

## Phase 8 — Polish and cross-cutting validation

**Goal** Complete observability, localization and release validation.

- [ ] T057 [P] Instrument enabled-project usage, entry source share, approval timing, rejections/reopens, feed adoption/conversion/failure statuses and report latency/reuse in `apps/api/plane/utils/time_metrics.py` and the corresponding time service and worker entry points (FR-022). Keep calendar secrets and private financial values out of telemetry.
- [ ] T058 [P] Apply the translate workflow to all new Time interfaces using `packages/i18n/src/locales/en/common.json` and corresponding locale files, then run `pnpm --filter=@plane/i18n sync:check`.
- [ ] T059 Run unit and contract suites via `docker-compose-test.yml`, verify migration graph consistency with `apps/api/migrations_lockfile.txt`, and run repository lint, format and types checks via `package.json`.
- [ ] T060 Execute browser/API reconciliation, Cloud and self-managed parity, privacy and a 2M-entry/60-viewer report benchmark using `specs/001-add-time-tracking/quickstart.md` (SC-002, SC-004–006). Record p95, reuse, query plans and fixture outcomes in that guide.
- [ ] T061 Record staged dogfood entry speed/first-attempt rates and beta submission-to-approval timing against SC-001 and SC-003 in `specs/001-add-time-tracking/quickstart.md` before GA.

## Dependencies and execution order

```mermaid
flowchart LR
  Setup --> Foundation
  Foundation --> US1
  US1 --> US2
  US2 --> US3
  US3 --> US4
  US2 --> US5
  US3 --> US5
  US4 --> Polish
  US5 --> Polish
```

- T001 precedes the foundation. T002 defines its tests before T003–T010 introduce the schema and shared rules.
- US2 uses US1's shared worklog service (T014). US3 uses that service and US2's timesheet surface (T026–T028). Its reopen fixture can use the foundation's export membership and lock protocol (T005, T009).
- US4 requires US3's approval and reopen behavior for end-to-end export validation. US5 needs the grid and shared writes. Its grid integration follows T035 to avoid editing the same component in parallel. US4 and US5 can build their domain modules concurrently after US3. Serialize changes to the shared model registry, migration graph, API roots and navigation.
- Within a story, write the listed tests before the implementation and check that they fail for the intended missing behavior. Wire routes and the UI after the domain contract is in place.
- Finish instrumentation and locale parity after the stories. Run the full checks and browser validation before release validation and staged measurement.

## Parallel examples

| Story | Tasks that can run together at the start of the phase |
| --- | --- |
| US1 | T011 domain and timer tests, T012 session contract tests, T013 API-key contract tests |
| US2 | T022 grid transaction tests and T023 grid/import contract tests |
| US3 | T029 review domain tests and T030 review contract tests |
| US4 | T036 finance contract tests, T037 report tests and T038 export tests |
| US5 | T046 calendar contract tests and T047 calendar domain tests |

## Implementation strategy

Complete setup and foundation, then deliver US1 as the MVP. Validate worklogs, timer recovery, the Time tab and API-key parity using seeded finance access. Add US2 and US3 next to deliver weekly entry and review, then layer US4 exports and reporting and US5 calendar conversion. Run each story's independent acceptance check before validating the full feature against the quickstart.
