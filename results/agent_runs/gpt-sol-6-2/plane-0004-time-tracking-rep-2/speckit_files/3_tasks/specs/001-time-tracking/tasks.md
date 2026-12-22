---
description: "Implementation tasks for Time Tracking"
---

# Tasks — Time Tracking

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [web contract](contracts/web.md) and [quickstart](quickstart.md).

**Format** — Checkbox, sequential task ID, optional `[P]` for independent work, story label in story phases, and repository-relative file paths. New paths name intended implementation files.

**Planning decisions** — Include unit and contract coverage from the plan, quickstart and repository guide. The data model defines fields in prose. Each implementing task cites the corresponding entity and field names below using normalized identifiers for those prose labels. Use the existing migration generator and commit its generated lockfile alongside the migrations for each schema increment.

## Phase 1 — Setup

- [ ] T001 Prepare the pinned local and PostgreSQL test stacks using `setup.sh`, `docker-compose-local.yml`, `docker-compose-test.yml` and `specs/001-time-tracking/quickstart.md`. Confirm the session app, API, Redis and worker are reachable and record the baseline checks before changes.

## Phase 2 — Foundational prerequisites

- [ ] T002 [P] Extend the existing instance, workspace, membership and project settings APIs and forms for FR-021 and FR-028 in `apps/api/plane/db/models/workspace.py`, `apps/api/plane/db/models/project.py`, `apps/api/plane/license/`, `apps/api/plane/app/views/time_tracking/settings.py`, `apps/admin/app/` and `apps/web/app/(all)/[workspaceSlug]/(settings)/`. Apply role gates, rollout eligibility and defaults. Implement the fields defined in [data-model.md](data-model.md) as Membership and settings.instance_feature_switch, Membership and settings.default_approver, Membership and settings.increment, Membership and settings.calendar_enabled, Membership and settings.destination_policy, Membership and settings.time_tracking_toggle, Membership and settings.client, Membership and settings.default_billable, Membership and settings.billing_manager and Membership and settings.hourly_contractor.
- [ ] T003 [P] Implement the workspace-scoped item resolver in `apps/api/plane/utils/time_tracking/item_resolution.py`. Resolve links, identifiers and UUIDs with equivalent access checks and generic unavailable outcomes. Include accessible closed and archived items and expose candidate filtering for grid and calendar callers.
- [ ] T004 [P] Implement local-date/week and duration normalization with unit coverage in `apps/api/plane/utils/time_tracking/normalization.py` and `apps/api/plane/tests/unit/test_time_normalization.py`. Cover timezone fallback, accepted manual formats, increment rounding, bounds and grid-zero semantics.
- [ ] T005 [P] Define shared API types and transport conventions for dates, decimal strings, minutes and domain errors in `packages/types/src/time-tracking.ts` and `packages/services/src/time-tracking/base.service.ts`.
- [ ] T006 Build the shared week, entry, row and activity persistence in `apps/api/plane/db/models/time_tracking.py` and export models from `apps/api/plane/db/models/__init__.py`. Implement [data-model.md](data-model.md) Timesheet.workspace, Timesheet.owner, Timesheet.monday_local_date, Timesheet.status, Timesheet.review_version, Timesheet.approver_or_admin_queue, Timesheet.submitted_timestamp, Timesheet.approver_actor, Timesheet.approval_time, Timesheet.approval_generation and Timesheet.last_opened_timestamp at owner/workspace scope. Implement Timesheet row.week, Timesheet row.work_item and Timesheet row.explicit_add; Time entry.week, Time entry.work_item, Time entry.person, Time entry.local_date, Time entry.minutes, Time entry.description, Time entry.billable, Time entry.source, Time entry.audit_actor, Time entry.audit_timestamps and Time entry.approval. Implement Activity and delivery.actor, Activity and delivery.timestamp, Activity and delivery.workspace, Activity and delivery.related_item_week_or_export, Activity and delivery.action, Activity and delivery.allowed_metadata and Activity and delivery.delivery_identity. Apply the canonical uniqueness, lineage and index rules.
- [ ] T007 Implement shared transactions and policy in `apps/api/plane/utils/time_tracking/locking.py`, `apps/api/plane/utils/time_tracking/entries.py` and `apps/api/plane/utils/time_tracking/activity.py`. Follow the lock order in `specs/001-time-tracking/data-model.md`, including all affected issues and weeks, review-version changes, access rules, historical edits, and finance-only projections. Cover the core policy with `apps/api/plane/tests/unit/test_time_entry_policy.py`.
- [ ] T008 Generate and verify shared/settings migrations with the repository workflow in `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt`. Verify existing projects retain their configured toggle and get the documented defaults.

## Phase 3 — US1 Log time on a work item (P1, MVP)

**Goal** — Record work-item time manually, by timer or via the public API.

**Independent test** — A guest logs 90 minutes on an archived item, two browsers hand off one global timer, a blocked save preserves elapsed time, and a disabled-project integration receives the documented 400.

- [ ] T009 [P] [US1] Add session entry and timer plus public API-key contract tests in `apps/api/plane/tests/contract/test_time_worklogs.py` covering list/create/edit/delete, delegated access, financial masking, disabled errors, stale timer IDs and blocked saves.
- [ ] T010 [P] [US1] Add timer transaction tests in `apps/api/plane/tests/unit/test_running_timer.py` for concurrent starts across workspaces, retry, freeze/save/discard and midnight anchoring.
- [ ] T011 [US1] Persist the global timer in `apps/api/plane/db/models/running_timer.py` and register it in `apps/api/plane/db/models/__init__.py`. Implement [data-model.md](data-model.md) Running timer.person, Running timer.workspace, Running timer.item, Running timer.utc_start_instant, Running timer.local_start_date and Running timer.frozen_stop_instant. Generate the migration in `apps/api/plane/db/migrations/` and the lockfile.
- [ ] T012 [P] [US1] Implement timer operations in `apps/api/plane/utils/time_tracking/timer.py`, serializing on the existing user row and preserving the prior timer when its default save conflicts.
- [ ] T013 [P] [US1] Wire work-item session and public routes, views and serializers through the shared entry policy in `apps/api/plane/app/urls/time_tracking.py`, `apps/api/plane/app/views/time_tracking/entries.py`, `apps/api/plane/app/serializers/time_tracking.py`, `apps/api/plane/api/urls/work_item.py` and `apps/api/plane/api/views/time_entries.py`. Include workspace-level public reference creation and item activity.
- [ ] T014 [US1] Expose the global timer endpoints from `apps/api/plane/app/views/time_tracking/timer.py` via `apps/api/plane/app/urls/time_tracking.py` with canonical stale-client and conflict responses.
- [ ] T015 [US1] Add shared web entry/timer clients and authoritative MobX state in `packages/services/src/time-tracking/worklogs.service.ts` and `apps/web/store/time-tracking/worklogs.store.ts`.
- [ ] T016 [P] [US1] Integrate the Time tab and item header controls through `apps/web/components/issues/issue-detail/` and `apps/web/components/time-tracking/work-item-time.tsx`. Show the permitted totals, history, editable entries and finance projection, including historical reads on disabled projects.
- [ ] T017 [P] [US1] Mount the global timer and stop form in `apps/web/components/time-tracking/global-timer.tsx` and `apps/web/app/(all)/[workspaceSlug]/layout.tsx`. Refresh on focus and workspace navigation and preserve pending duration through conflicts.

## Phase 4 — US2 Fill a weekly timesheet (P1)

**Goal** — Enter and import a week of hours across accessible projects.

**Independent test** — Reload an explicitly added empty row, see 90 minutes when a 60-minute grid entry overlaps 30 manual minutes, clear only the grid entry, and verify an invalid CSV leaves the week unchanged.

- [ ] T018 [P] [US2] Cover week, item options, row, cell and import contracts in `apps/api/plane/tests/contract/test_weekly_timesheet.py`.
- [ ] T019 [P] [US2] Cover grid isolation, concurrent first open, duplicate import keys, full rollback and lock rechecks in `apps/api/plane/tests/unit/test_timesheet_grid.py`.
- [ ] T020 [US2] Implement week opening, recent-activity item search, direct references, persistent empty rows and source-aware cell totals and edits in `apps/api/plane/utils/time_tracking/grid.py`. Version row and cell mutations and record last-opened state.
- [ ] T021 [US2] Implement owner-only two-stage weekly CSV validation and atomic grid upserts in `apps/api/plane/utils/time_tracking/weekly_import.py`, preserving other entry sources and reporting row-indexed errors.
- [ ] T022 [US2] Expose week, row, item-options, cell and multipart import routes in `apps/api/plane/app/views/time_tracking/timesheets.py` and `apps/api/plane/app/urls/time_tracking.py`.
- [ ] T023 [US2] Add weekly clients and server-backed state in `packages/services/src/time-tracking/timesheets.service.ts` and `apps/web/store/time-tracking/timesheets.store.ts`.
- [ ] T024 [P] [US2] Build the keyboard-accessible grid, item picker and week navigation in `apps/web/components/time-tracking/timesheet-grid.tsx` and route `apps/web/app/(all)/[workspaceSlug]/(projects)/timesheets/page.tsx`. Register the route in `apps/web/app/routes.ts`.
- [ ] T025 [P] [US2] Build the accessible CSV dialog with per-row results and completion state in `apps/web/components/time-tracking/timesheet-import.tsx`, then mount it on the T024 route after both pieces are ready.

## Phase 5 — US3 Submit and approve a week (P1)

**Goal** — Route review, allow submitted corrections and lock the reviewed version.

**Independent test** — Submit populated and empty weeks, observe lead/fallback notification, bulk approve with one stale version, verify approved mutation and deletion conflicts, then reopen an eligible week and verify sent-export protection with US6.

- [ ] T026 [P] [US3] Cover proposed approver, submission, queue/detail, comment, rejection, approval, bulk results and reopen contracts in `apps/api/plane/tests/contract/test_timesheet_approvals.py`.
- [ ] T027 [P] [US3] Test fallback and tie routing, date moves, concurrent edits/approval, deletion paths, and post-commit notification retry deduplication in `apps/api/plane/tests/unit/test_timesheet_workflow.py`.
- [ ] T028 [US3] Implement submission, routing and post-submit audit, review masking, comments, reasoned rejection, versioned approval, per-week bulk transactions and admin reopen in `apps/api/plane/utils/time_tracking/approvals.py`. Provide the sent-source check integration point for T054 and use the shared issue/week lock order.
- [ ] T029 [P] [US3] Deliver idempotent in-app and email submission notifications after commit in `apps/api/plane/bgtasks/time_tracking_notifications.py` using the shared activity/delivery identity.
- [ ] T030 [US3] Enforce the approved-time deletion guard before side effects in `apps/api/plane/utils/time_tracking/issue_deletion.py`, wiring session single/bulk, API-key and intake deletion handlers under `apps/api/plane/app/views/` and `apps/api/plane/api/views/`. Verify cascade behavior and permission-safe conflict references.
- [ ] T031 [US3] Expose workflow actions and week activity in `apps/api/plane/app/views/time_tracking/approvals.py`, `apps/api/plane/app/views/time_tracking/timesheets.py` and `apps/api/plane/app/urls/time_tracking.py`.
- [ ] T032 [US3] Implement workflow clients and store in `packages/services/src/time-tracking/approvals.service.ts` and `apps/web/store/time-tracking/approvals.store.ts`.
- [ ] T033 [P] [US3] Add proposed or assigned approver, submission state and week activity through `apps/web/components/time-tracking/timesheet-submission.tsx`, mounting it in the timesheet route.
- [ ] T034 [P] [US3] Build the approval queue and grouped review, comments, single and bulk actions, admin reopen and refreshed outcomes in `apps/web/components/time-tracking/approvals.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/timesheet-approvals/page.tsx`. Register it in `apps/web/app/routes.ts`.

## Phase 6 — US4 Turn calendar events into entries (P2)

**Goal** — Convert eligible read-only ICS occurrences to worklogs.

**Independent test** — Show timed busy occurrences only, convert twice to one entry, pause after repeated failures, recover manually and disconnect while retaining converted time.

- [ ] T035 [P] [US4] Cover calendar feed, status, throttle, suggestion and conversion contracts in `apps/api/plane/tests/contract/test_time_calendar.py`.
- [ ] T036 [P] [US4] Test transport limits and destination policy, redaction, recurrence, stale generations and conversion retry behavior with controlled feeds in `apps/api/plane/tests/unit/test_time_calendar.py`.
- [ ] T037 [US4] Persist connection and durable occurrence/conversion records in `apps/api/plane/db/models/time_calendar.py` and register the models. Implement [data-model.md](data-model.md) Calendar connection.workspace, Calendar connection.owner, Calendar connection.encrypted_url, Calendar connection.generation, Calendar connection.display_host, Calendar connection.last_attempt, Calendar connection.last_success, Calendar connection.failure_category, Calendar connection.failure_excerpt, Calendar connection.consecutive_failure_count, Calendar connection.pause_flag, Calendar connection.next_due_time and Calendar connection.manual_throttle_timestamp. Implement Suggestion and conversion.connection_generation, Suggestion and conversion.occurrence_identity, Suggestion and conversion.start, Suggestion and conversion.end, Suggestion and conversion.matched_work_item and Suggestion and conversion.converted_entry_or_tombstone. Generate the migration and lockfile.
- [ ] T038 [P] [US4] Implement bounded ICS reads, workspace destination enforcement, encrypted feed handling, safe diagnostics and bounded recurrence parsing in `apps/api/plane/utils/time_tracking/calendar_feed.py`, reusing `apps/api/plane/utils/url_security.py` and `apps/api/plane/utils/ip_address.py`. Evaluate the pinned parser dependencies and update `apps/api/pyproject.toml` and `apps/api/uv.lock` if a dependency is needed.
- [ ] T039 [US4] Implement due scheduling, manual throttle, generation checks, pause/recovery and owner notification in `apps/api/plane/bgtasks/time_calendar.py` and register the task with the existing Celery beat schedule.
- [ ] T040 [US4] Implement eligible suggestions, access-aware title/description matching, durable conversion and disconnect cleanup in `apps/api/plane/utils/time_tracking/calendar_suggestions.py`. Use the common entry path and retain idempotency after entry deletion.
- [ ] T041 [US4] Expose feed and suggestion contracts in `apps/api/plane/app/views/time_tracking/calendar.py` and `apps/api/plane/app/urls/time_tracking.py`. Add `packages/services/src/time-tracking/calendar.service.ts` and `apps/web/store/time-tracking/calendar.store.ts`.
- [ ] T042 [US4] Add the Calendar panel in `apps/web/components/time-tracking/calendar.tsx` and mount it on the timesheet route with host-only details, safe diagnostics, retry and item selection.

## Phase 7 — US5 Review hours and profitability (P2)

**Goal** — Share viewer-scoped reports and expose date-effective profitability to finance.

**Independent test** — Compare same-access, different-access and newly revoked viewers of a saved link, then verify effective-date overrides and missing or mixed-currency pricing.

- [ ] T043 [P] [US5] Cover rate-card and saved/built-in/ad hoc report contracts, scope revision, cache reuse and absent unauthorized fields in `apps/api/plane/tests/contract/test_time_reports.py`.
- [ ] T044 [P] [US5] Test effective-rate precedence, currency/incomplete totals, label grouping and cache scope isolation in `apps/api/plane/tests/unit/test_time_reporting.py`.
- [ ] T045 [US5] Add rate and saved-report models in `apps/api/plane/db/models/time_reporting.py`, register them, and generate the migration and lockfile. Implement [data-model.md](data-model.md) Member rate.workspace, Member rate.person, Member rate.rate_kind, Member rate.project, Member rate.amount, Member rate.currency_code and Member rate.effective_date. Implement Saved report.workspace, Saved report.creator, Saved report.name, Saved report.normalized_typed_definition, Saved report.revision and Saved report.audit_fields.
- [ ] T046 [P] [US5] Implement finance-only rate updates and reusable date-effective decimal pricing in `apps/api/plane/utils/time_tracking/pricing.py` and `apps/api/plane/app/views/time_tracking/rates.py`. Serialize pricing changes with the shared finance lock and apply finance-only pricing to work-item Time responses.
- [ ] T047 [US5] Implement typed definitions, project-scoped aggregation, distinct overall totals and permission-keyed Redis reuse with single-flight in `apps/api/plane/utils/time_tracking/reporting.py`. Recompute scope and definition revision for every read and gate finance projections. Wire rate/report routes through `apps/api/plane/app/views/time_tracking/reports.py` and `apps/api/plane/app/urls/time_tracking.py`.
- [ ] T048 [US5] Add rate/report clients and stores in `packages/services/src/time-tracking/reports.service.ts` and `apps/web/store/time-tracking/reports.store.ts`.
- [ ] T049 [P] [US5] Build the rate card in `apps/web/components/time-tracking/rate-card.tsx` and mount it in the workspace finance settings.
- [ ] T050 [P] [US5] Build report configuration and results, sidebar saved definitions and share links in `apps/web/components/time-tracking/reports.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time-reports/page.tsx`. Update `apps/web/app/routes.ts` and apply the finance projection returned by the server.

## Phase 8 — US6 Export monthly billing and payouts (P2)

**Goal** — Generate reproducible, currency-partitioned finance files from current approvals and mark valid snapshots sent.

**Independent test** — Reconcile billing, Xero and contractor payout files for approved and open entries in two currencies, then verify that a reopened source prevents stale dispatch and a sent file blocks reopening.

- [ ] T051 [P] [US6] Cover export generation, status, files, dispatch, unauthorized reads and stale outcomes in `apps/api/plane/tests/contract/test_time_exports.py`.
- [ ] T052 [P] [US6] Test export scope, currencies and line pricing, missing-rate failure and dispatch races against reopen, new approval, rate and eligibility changes in `apps/api/plane/tests/unit/test_time_exports.py`.
- [ ] T053 [US6] Add export and immutable snapshot models in `apps/api/plane/db/models/time_export.py`, register the models, and generate the migration and lockfile. Implement [data-model.md](data-model.md) Export and line.workspace, Export and line.creator, Export and line.type, Export and line.format, Export and line.month, Export and line.scope, Export and line.job_state, Export and line.file_references_per_currency, Export and line.sent_actor, Export and line.sent_time, Export and line.entry_identity, Export and line.approval_generation, Export and line.canonical_exported_fields, Export and line.rates, Export and line.currency and Export and line.rounded_amounts. Preserve historical source references and index source lookup by week and entry.
- [ ] T054 [US6] Build current approved selection and canonical snapshot valuation in `apps/api/plane/utils/time_tracking/exports.py`, reusing pricing, rejecting missing required rates and keeping contractor designation independent of role. Implement transactional mark-sent revalidation against current eligibility and values. Complete the sent-source guard in `apps/api/plane/utils/time_tracking/approvals.py` under the same lock protocol.
- [ ] T055 [US6] Implement idempotent Celery generation, sanitized standard/Xero/payout CSVs, per-currency private files and ready email with an authorized download link in `apps/api/plane/bgtasks/time_exports.py` and `apps/api/plane/utils/time_tracking/export_files.py`.
- [ ] T056 [US6] Expose finance-only create, status, history, download and mark-sent interfaces in `apps/api/plane/app/views/time_tracking/exports.py` and `apps/api/plane/app/urls/time_tracking.py`.
- [ ] T057 [US6] Add export clients and store in `packages/services/src/time-tracking/exports.service.ts` and `apps/web/store/time-tracking/exports.store.ts`.
- [ ] T058 [US6] Build export generation and history with error, download, sent and regeneration actions in `apps/web/components/time-tracking/exports.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/time-exports/page.tsx`. Register it in `apps/web/app/routes.ts`.

## Phase 9 — Polish and cross-cutting verification

- [ ] T059 Add aggregate FR-029 telemetry in `apps/api/plane/analytics/time_tracking.py` and instrument use, approval, calendar and report entry points. Cover adoption, source share, approval latency and transitions, feed and suggestion outcomes, report latency and reuse with closed-set fields.
- [ ] T060 [P] Complete locale keys and sync verification in `packages/i18n/src/locales/en/common.json` and the corresponding locale files. Verify accessible focus and status announcements in `apps/web/components/time-tracking/`.
- [ ] T061 Benchmark cold and warm reports at two million entries and 60 concurrent viewers against SC-002 using `specs/001-time-tracking/quickstart.md`. Inspect query plans and implement the research fallback in `apps/api/plane/utils/time_tracking/reporting.py` if needed, then rerun the benchmark.
- [ ] T062 Run repository checks, story suites, migration verification and reconciliation from `specs/001-time-tracking/quickstart.md`. Verify Xero draft import, all finance visibility scenarios and failure recovery before recording SC-004 results.
- [ ] T063 Execute the guided and pilot validation in `specs/001-time-tracking/quickstart.md` for SC-001, SC-003, SC-005 and SC-006. Record save-time and correction outcomes, pilot approval latency and Monday reuse, and complete Cloud and self-managed 1.14 journeys including the permitted private calendar case. Use the rollout eligibility and dates in `specs/001-time-tracking/spec.md`.

## Dependencies and execution order

- Setup → foundation → US1. Bring forward T045 and T046 for a finance-visible US1 demo that includes entry values. US2 follows the shared entry path from foundation and can be verified with seeded manual entries. Deliver it after US1 for the combined browser journey.
- US2 → US3 for the weekly UI and activity. Calendar uses US2 last-opened state and the shared entry write path. It can proceed alongside approval work.
- US5 uses shared entry/week data and can use seeded approval states. US6 depends on US3 approval/reopen and US5 pricing.
- Complete schema changes and migrations in order. Coordinate edits to the model registry, route registries and shared timesheet route before merging parallel work. Run final verification after story integration.

## Parallel examples

| Story | Independent work |
|---|---|
| US1 | T009 and T010 first. T012 and T013 after the timer schema. T016 and T017 after shared client/state. |
| US2 | T018 and T019 first. After T023, build T024 and the T025 dialog in parallel, then mount it. |
| US3 | T026 and T027 first. T033 and T034 after workflow clients/state. |
| US4 | T035 and T036 first. T038 can proceed alongside T037. |
| US5 | T043 and T044 first. T049 and T050 after clients/state. |
| US6 | T051 and T052 first. Save registry and migration edits for the ordered schema task. |

## Implementation strategy

Deliver setup, foundation and US1 as the first demoable increment. Bring forward the US5 rate schema and pricing tasks when validating the finance-only work-item value in FR-004. Validate it with the guest, two-browser and disabled-project scenarios. Follow with weekly entry and approval, then calendar and reports as their dependencies allow. Add finance export after approval and pricing are available, then verify dispatch/reopen races and the release acceptance criteria.
