---
description: "Implementation tasks for Time tracking"
---

# Tasks: Time tracking

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and file contracts](contracts/time-tracking.md) and [validation guide](quickstart.md).

Paths are repository-relative. New module names below are proposed implementation locations. Field citations use dotted names for the records and prose field descriptions in the data-model table. Apply its workspace consistency, active uniqueness, date, currency and transaction conventions throughout. For each new model module, export models through the existing model registry. Generate every migration with the repository's uv management command and include its generated lockfile. Apply copyright headers to new source files. Localize UI text as each screen lands. Write the planned tests before the corresponding behavior.

## Phase 1 — Setup

Prepare the existing application and test environments.

- [X] T001 Configure the local API, PostgreSQL, Redis, private storage, mail capture, worker and Beat using `docker-compose-local.yml` and the identities in `specs/001-time-tracking/quickstart.md`; verify the test stack boots with `docker-compose-test.yml`.
- [X] T002 Build reusable tenant, role, restricted guest, closed-item and local-week fixtures in `apps/api/plane/tests/conftest.py` for both DRF adapters and separate-connection tests.
## Phase 2 — Foundational prerequisites

Establish the ledger and policy used by every writer and reader.

- [X] T003 [P] Extend settings and membership in `apps/api/plane/db/models/project.py` and `apps/api/plane/db/models/workspace.py`; preserve existing project settings on upgrade and reuse the person timezone and time estimate. Implement the fields defined in [data-model.md](data-model.md): `Project.is_time_tracking_enabled`, `Project.project_lead`, `Project.client_name`, `Project.default_billable`, `Workspace.default_approver`, `Workspace.rounding_increment`, `Workspace.calendar_enabled`, `Workspace.calendar_restrictions`, `WorkspaceMember.billing_manager`, `WorkspaceMember.hourly_contractor`, `User.user_timezone`, `EstimatePoint.value`.
- [X] T004 [P] Define weekly ledger, audit and indexes in `apps/api/plane/db/models/time_tracking.py`, including partial unique keys and a last-open record separate from ledger revision. Implement the fields defined in [data-model.md](data-model.md): `Timesheet.workspace`, `Timesheet.person`, `Timesheet.monday`, `Timesheet.status`, `Timesheet.revision`, `Timesheet.submitted_at`, `Timesheet.approved_at`, `Timesheet.reviewer_route`, `Timesheet.decision_actor`, `Timesheet.approval_generation`, `Timesheet.last_open`, `TimesheetRow.sheet`, `TimesheetRow.item`, `TimesheetRow.sort_position`, `TimeEntry.sheet`, `TimeEntry.project`, `TimeEntry.item`, `TimeEntry.person`, `TimeEntry.work_date`, `TimeEntry.minutes`, `TimeEntry.description`, `TimeEntry.billable`, `TimeEntry.source`, `TimeEntry.recording_actor`, `TimeEntry.created_at`, `TimeEntry.updated_at`, `TimesheetActivity.actor`, `TimesheetActivity.timestamp`, `TimesheetActivity.event`, `TimesheetActivity.affected_entry`, `TimesheetActivity.before`, `TimesheetActivity.after`, `TimesheetActivity.route`, `TimesheetActivity.decision`, `TimesheetActivity.revision`.
- [X] T005 Register foundation models in `apps/api/plane/db/models/__init__.py`, generate the additive db migration and verify `apps/api/migrations_lockfile.txt` against fresh and upgraded databases.
- [X] T006 Centralize instance entitlement (Cloud plan and self-managed 1.14 default), project gate, ordinary item visibility, scoped reference lookup, on-behalf and finance policy in `apps/api/plane/utils/time_tracking/policy.py`; return contract errors, including 400 time_tracking_disabled.
- [X] T007 Implement local-week creation, globally ordered item/person/sheet locks, revalidation, both-side transfer checks, versioning, row creation and atomic item/week audit in `apps/api/plane/utils/time_tracking/ledger.py`. Use this boundary for every entry mutation; preserve revisions on no-op writes.
- [X] T008 Expose admin-scoped project, workspace and member settings via existing settings endpoints wired in `apps/api/plane/app/urls/project.py` and `apps/api/plane/app/urls/workspace.py`; integrate authorized controls in `apps/web/components/time/settings.tsx` for FR-016/021.
## Phase 3 — US1 · Record work where it happens (P1, MVP)

Let participants record and inspect time on an accessible item across devices.

**Independent test** — As a guest, log 90 minutes on a closed item estimated at 120 and verify 30 remaining. Switch items across browsers and replay stop; exactly one interval is saved.

- [X] T009 [P] [US1] Cover session/v1 CRUD, token identity, guest and admin scope, valid duration forms, estimate visibility and disabled projects in `apps/api/plane/tests/contract/test_time_entries.py`.
- [X] T010 [P] [US1] Cover rounding, editable stops, simultaneous starts, stale commands, replay and rollback on failed switch using independent connections in `apps/api/plane/tests/unit/test_running_timer.py`.
- [X] T011 [US1] Persist active intervals and idempotency receipts in `apps/api/plane/db/models/running_timer.py` and generate its migration. Implement the fields defined in [data-model.md](data-model.md): `RunningTimer.person`, `RunningTimer.interval_uuid`, `RunningTimer.item`, `RunningTimer.utc_start`, `RunningTimer.local_start_date`, `RunningTimer.initial_billable`, `TimerOperationReceipt.actor`, `TimerOperationReceipt.operation_id`, `TimerOperationReceipt.request_fingerprint`, `TimerOperationReceipt.interval_id`, `TimerOperationReceipt.entry_id`.
- [X] T012 [US1] Implement manual parsing, rounding, range checks, CRUD, descending pagination, time-based estimate and floored remaining in `apps/api/plane/utils/time_tracking/entries.py`. Set source server-side and use project default billability.
- [X] T013 [US1] Implement expected-interval start/switch/stop and receipt replay under person and ledger locks in `apps/api/plane/utils/time_tracking/timers.py`; retain interval on excessive duration or failed save.
- [X] T014 [US1] Wire entry and timer session resources in `apps/api/plane/app/urls/issue.py` and `apps/api/plane/app/urls/workspace.py`; expose token-scoped CRUD and resolver in `apps/api/plane/api/urls/work_item.py` with OpenAPI schemas, pagination and contract errors.
- [X] T015 [US1] Define typed payloads in `packages/types/src/time-tracking.ts`, requests in `apps/web/services/time-tracking.service.ts` and scoped MobX timer state in `apps/web/store/time-tracking.store.ts`; refresh on focus, transition and polling, clear on identity or permission changes.
- [X] T016 [US1] Replace Worklog placeholder with Time history, totals, edit/delete and manual entry in `apps/web/components/time/item-time.tsx`; integrate at `apps/web/components/issues/issue-detail/root.tsx`, place timer beside assignee and mount active-item timer and editable stop dialog in the workspace header using `apps/web/components/time/header-timer.tsx`.
## Phase 4 — US2 · Complete my week across projects (P1)

Provide the personal weekly grid and atomic weekly CSV import.

**Independent test** — Paste three forms of the same item into a two-project week. Reopen to verify one persistent row. Set a cell with 30 timer minutes to 90 twice and verify one 60-minute adjustment. Hidden references reveal no details.

- [X] T017 [P] [US2] Test grid/recent/resolve/import contracts, invisible items and atomic duplicate-cell errors in `apps/api/plane/tests/contract/test_time_weeks.py`.
- [X] T018 [P] [US2] Test ISO-year/DST boundaries, exact residuals, underflow, row ordering and repeat edits in `apps/api/plane/tests/unit/test_time_grid.py`.
- [X] T019 [US2] Implement recent eligible items across all four activity sources, persisted rows, live metadata, daily totals, guarded empty-row removal and idempotent cell reconciliation in `apps/api/plane/utils/time_tracking/weeks.py`; retain source entries and explain underflow.
- [X] T020 [US2] Wire own-week GET, row/day mutations, recent items, shared resolver and UTF-8 CSV import in `apps/api/plane/app/urls/workspace.py` and `apps/api/plane/app/views/time_weeks.py`. Validate all rows within the selected week before atomic application.
- [X] T021 [US2] Register workspace Time and default My timesheet in `apps/web/app/routes/core.ts` and workspace sidebar; implement week navigation, picker/paste, row removal, CSV and editable seven-day grid in `apps/web/components/time/my-timesheet.tsx` using typed services and scoped store.
## Phase 5 — US3 · Review and lock a week (P1)

Route a week to independent reviewers and lock the exact revision approved.

**Independent test** — Submit an 8 h / 2 h split, inspect both notifications, correct Tuesday, reject stale approval, then approve the refreshed week. Verify per-sheet outcomes in a mixed batch of 15.

- [X] T022 [P] [US3] Test preview, zero-hour fallback, ties, self-review exclusion, comments, required rejection reason, resubmission and per-sheet bulk outcomes in `apps/api/plane/tests/contract/test_time_reviews.py`.
- [X] T023 [P] [US3] Race approvals with edits, imports, admin transfers, timer writes and item deletions using separate PostgreSQL connections in `apps/api/plane/tests/unit/test_time_review_races.py`.
- [X] T024 [US3] Add durable reviewer delivery records in `apps/api/plane/db/models/time_tracking.py` and generate migration. Implement the fields defined in [data-model.md](data-model.md): `ReviewerDelivery.event`, `ReviewerDelivery.recipient`, `ReviewerDelivery.channel`.
- [X] T025 [US3] Implement preview, submit, pending rerouting when an admin becomes eligible, corrections preserving route, comments, reject, revision-checked approval, generation and admin reopen in `apps/api/plane/utils/time_tracking/review.py`; apply project-minute, recency and UUID tie-breaks and append decisions atomically.
- [X] T026 [US3] Deliver deduplicated in-app and email review notices after commit with retries in `apps/api/plane/bgtasks/time_review_notifications.py`.
- [X] T027 [US3] Guard single, bulk, cascade and soft work-item deletion under the same item lock as approval in `apps/api/plane/db/models/issue.py` and both item adapters; return authorized locked-week detail and roll back conflicting batches.
- [X] T028 [US3] Expose sheet actions, grouped scoped detail, queue and isolated bulk outcomes via `apps/api/plane/app/views/time_reviews.py` and `apps/api/plane/app/urls/workspace.py`; enforce independent reviewer/admin access without expanding ordinary project visibility.
- [X] T029 [US3] Add preview, submission and correction activity to `apps/web/components/time/my-timesheet.tsx`; register review queue, grouped detail, comments, stale refresh and bulk results in `apps/web/components/time/review-queue.tsx` and `apps/web/app/routes/core.ts`.
## Phase 6 — US4 · Turn meetings into entries (P2)

Convert a private calendar occurrence into one ledger entry.

**Independent test** — Sync recurring, changed, free and all-day meetings twice. Convert one busy occurrence twice, disconnect and confirm only the logged time survives in the week.

- [X] T030 [P] [US4] Test owner-only connect, sync cooldown, status, conversion replay, disconnect and locked-week races in `apps/api/plane/tests/contract/test_time_calendar.py`.
- [X] T031 [P] [US4] Test bounded reads, deployment/workspace policy intersection, safe diagnostics, recurrence exceptions and DST using controlled feed fixtures in `apps/api/plane/tests/unit/test_time_feed.py`.
- [X] T032 [US4] Pin ICS and recurrence libraries with uv in `apps/api/pyproject.toml` and `apps/api/uv.lock`; persist feed/occurrence models and reconnect-safe conversion keys in `apps/api/plane/db/models/time_calendar.py`, then generate migration. Implement the fields defined in [data-model.md](data-model.md): `CalendarFeed.workspace`, `CalendarFeed.owner`, `CalendarFeed.encrypted_url`, `CalendarFeed.display_host`, `CalendarFeed.generation`, `CalendarFeed.sync_timestamps`, `CalendarFeed.cooldown`, `CalendarFeed.failure_count`, `CalendarFeed.safe_diagnostic`, `CalendarFeed.pause_state`, `CalendarOccurrence.feed_identity`, `CalendarOccurrence.uid`, `CalendarOccurrence.original_recurrence_start`, `CalendarOccurrence.start`, `CalendarOccurrence.end`, `CalendarOccurrence.local_day`, `CalendarOccurrence.title`, `CalendarOccurrence.visible_item`, `CalendarOccurrence.conversion_receipt`.
- [X] T033 [US4] Implement calendar-only pinned HTTP(S) fetch in `apps/api/plane/utils/time_tracking/calendar_fetch.py` using the existing URL policy, deployment-approved routes narrowed by workspace rules at each hop, shared deadline and worker timeout, redirect and decoded byte limits per FR-011.
- [X] T034 [US4] Implement encrypted subscription changes, bounded two-week busy occurrence expansion, matching, atomic successful replacement and ledger conversion in `apps/api/plane/utils/time_tracking/calendar.py`; recheck generation, ownership, visibility and enablement. Preserve conversion identity after entry deletion or reconnect.
- [X] T035 [US4] Schedule active-owner polling via `apps/api/plane/celery.py` and `apps/api/plane/bgtasks/time_calendar_sync.py`; serialize per feed, enforce manual cooldown, expose sanitized diagnostics, pause/notify once at ten failures and resume on corrected URL and sync.
- [X] T036 [US4] Wire calendar CRUD/sync/suggestions/convert in `apps/api/plane/app/urls/workspace.py`; add host-only status, inert errors, controls and local-day suggestions with matched or selected item to `apps/web/components/time/calendar-suggestions.tsx` and the weekly grid.
## Phase 7 — US5 · Review hours and profitability together (P2)

Share a report definition while recomputing each viewer’s access.

**Independent test** — Open a shared two-project report as finance and a one-project member in both orders. Revoke access and reopen warm; verify hours, groups and monetary fields in the response.

- [X] T037 [P] [US5] Test saved definition permissions, presets, filters, warm cache reuse/revocation and restricted guest isolation in `apps/api/plane/tests/contract/test_time_reports.py`.
- [X] T038 [P] [US5] Test dated rate selection, decimals, incomplete rates, currency grouping, multi-label distinct totals and zero denominators in `apps/api/plane/tests/unit/test_time_aggregates.py`.
- [X] T039 [US5] Add dated rates, overrides and saved definitions to `apps/api/plane/db/models/time_reports.py`, register and generate migration. Implement the fields defined in [data-model.md](data-model.md): `RateCard.effective_date`, `RateCard.workspace_member`, `RateCard.currency`, `RateCard.default_bill`, `RateCard.default_cost`, `ProjectBillOverride.person`, `ProjectBillOverride.project`, `ProjectBillOverride.effective_date`, `ProjectBillOverride.currency`, `ProjectBillOverride.bill_rate`, `SavedReport.workspace`, `SavedReport.creator`, `SavedReport.name`, `SavedReport.definition_version`, `SavedReport.preset`, `SavedReport.grouping`, `SavedReport.filters`, `SavedReport.date_range`.
- [X] T040 [US5] Implement effective-date lookup, compatible currencies, bill override and finance-only rate CRUD in `apps/api/plane/utils/time_tracking/rates.py` and `apps/api/plane/app/urls/workspace.py`; integrate authorized item billable value in `apps/api/plane/utils/time_tracking/entries.py` and `apps/web/components/time/item-time.tsx`.
- [X] T041 [US5] Implement validated preset/custom definitions, all FR-017 groupings and filters, distinct totals, utilization and authorized per-currency value/cost/margin via indexed grouped SQL in `apps/api/plane/utils/time_tracking/reports.py`. Cache by resolved dates, definition, current effective visibility, finance role and policy version; coalesce fills and expire within ten minutes.
- [X] T042 [US5] Expose scoped report CRUD and inline/saved run in `apps/api/plane/app/views/time_reports.py` and `apps/api/plane/app/urls/workspace.py`; implement preset/custom builder, shared sidebar, copy link and result views in `apps/web/components/time/reports.tsx` and `apps/web/app/routes/core.ts`.
## Phase 8 — US6 · Close monthly billing and contractor payouts (P2)

Produce reproducible financial files and coordinate sending with reopening.

**Independent test** — Prepare approved and submitted time across a rate change. Reconcile billing and contractor payout including non-billable hours; exclude the client guest. Verify invalidation before send and blocked reopen after send.

- [X] T043 [P] [US6] Test request/ready/email/download/send, expiry, revoked access and missing rates/mappings in `apps/api/plane/tests/contract/test_time_exports.py`.
- [X] T044 [P] [US6] Test decimal line rounding, month and currency boundaries, billing/payout/Xero columns and concurrent send/reopen with separate connections in `apps/api/plane/tests/unit/test_time_exports.py`.
- [X] T045 [US6] Persist private manifests and immutable line lineage in `apps/api/plane/db/models/time_exports.py`, index sheet/status and generate migration. Implement the fields defined in [data-model.md](data-model.md): `FinancialExport.workspace`, `FinancialExport.requester`, `FinancialExport.type`, `FinancialExport.format`, `FinancialExport.scope`, `FinancialExport.month`, `FinancialExport.currency`, `FinancialExport.status`, `FinancialExport.object_key`, `FinancialExport.created_at`, `FinancialExport.ready_at`, `FinancialExport.sent_at`, `FinancialExport.sender`, `FinancialExportLine.entry_id`, `FinancialExportLine.sheet_id`, `FinancialExportLine.approval_generation`, `FinancialExportLine.entry_version`, `FinancialExportLine.work_date`, `FinancialExportLine.descriptive_fields`, `FinancialExportLine.minutes`, `FinancialExportLine.applied_rate`, `FinancialExportLine.rate_version`, `FinancialExportLine.currency`, `FinancialExportLine.amount`.
- [X] T046 [US6] Implement consistent approved snapshots and financial file layouts per `specs/001-time-tracking/contracts/time-tracking.md` in `apps/api/plane/utils/time_tracking/exports.py`; scope monthly billing by client/project and payout by contractor, preserve aggregate lineage, sanitize text, validate Xero mappings and fail closed on incompatible or missing rates.
- [X] T047 [US6] Generate private files and email expiring authenticated download links from `apps/api/plane/bgtasks/time_export.py`; implement finance-checked create/list/detail/download/send via `apps/api/plane/app/views/time_exports.py` and `apps/api/plane/app/urls/workspace.py`. Lock sheets then manifest, recheck line inputs/generations on send; integrate unsent invalidation and sent-export conflict ID on reopen in `apps/api/plane/utils/time_tracking/review.py`.
- [X] T048 [US6] Add finance rate/override editor, contractor and Xero configuration, month/scope/format selection, file status, regenerate/download/send controls in `apps/web/components/time/finance.tsx` and register via `apps/web/app/routes/core.ts`.
## Phase 9 — Polish and cross-cutting validation

Validate the complete workflow and its rollout targets.

- [X] T049 [P] Instrument FR-022 ledger adoption/source, review latency/rejection/reopen, feed impressions/conversions/failures and report timing/cache metrics in `apps/api/plane/utils/time_tracking/metrics.py` and `apps/web/services/time-metrics.ts`; exclude private text, addresses and amounts.
- [X] T050 [P] Exercise timer refresh, cell reconciliation feedback, stale review, calendar conversion, report role changes and export status with feature unit tests in `apps/web/components/time/time-tracking.test.tsx`. Verify locale parity starting at `packages/i18n/src/locales/en/work-item.json` using the repository translation workflow.
- [ ] T051 Run backend unit/contract and client checks from `specs/001-time-tracking/quickstart.md`; reconcile minutes and trial-import the Xero CSV. Run its two-million-entry/60-lead cold/warm benchmark, examine SQL plans and validate p95 and reuse thresholds. Record results against SC-001–006, including per-path beta timings, approval latency and Cloud/self-managed Exchange acceptance.
  Local measurements and reconciliation are recorded in [quickstart.md](quickstart.md). Acceptance still requires design-partner timings, a live Xero trial import and real Exchange validation on Cloud and the self-managed release candidate.

## Dependencies and execution order

Setup → foundation → US1 (item entry MVP) → US2 → US3 delivers the P1 weekly workflow. US4 integrates with US2 and the shared approval lock. US5 uses the ledger and approval state independently of calendar. US6 consumes US3 approval generations and US5 rates. Complete both calendar and finance branches before final acceptance. Serialize migration generation and edits to common URL registries, routes, stores and locales. The finance-only item value becomes available with US5; the sent-export reopen guard lands with US6 before exports can be enabled.

## Parallel execution examples

Once a story’s prerequisites are ready, the following test tasks can proceed in separate files.

| Story | Parallel tasks |
|---|---|

| US1 | T009 and T010 |
| US2 | T017 and T018 |
| US3 | T022 and T023 |
| US4 | T030 and T031 |
| US5 | T037 and T038 |
| US6 | T043 and T044 |

## Implementation strategy

Deliver the additive schema and gated backend first. Demonstrate US1 with the guest and two browsers, then validate the full P1 correction-to-approval loop before enabling calendar or finance. Validate each P2 increment against its independent test and the linked file and API contracts. Use the staged dogfood, partner beta and Cloud/self-managed release targets in the plan.

