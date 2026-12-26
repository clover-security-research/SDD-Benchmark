# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contracts](contracts/time.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] marks independent work within the indicated wave. US numbers follow the specification. Model citations use snake_case for prose fields, split child records from parent rows and expand grouped timestamps and references. Apply the cited row and transaction rules together.

Include unit coverage with each implementation per AGENTS.md and plan, using pytest-django for commands and Vitest for clients and stores. Add COPYRIGHT.txt headers to new source files. For each schema increment register models in apps/api/plane/db/models/__init__.py and run `uv run python manage.py makemigrations db -n <increment>` from apps/api, committing generated files under apps/api/plane/db/migrations/ with apps/api/migrations_lockfile.txt. Serialize migration generation across branches. For each UI increment use Propel, Plane blocks, the translate skill and matching keys across packages/i18n/src/locales/ starting with en. For every endpoint follow contracts/time.md including error codes, visibility and response shapes.


## Phase 1: Setup (shared infrastructure)

- [X] T001 [P] Configure web Vitest scripts and catalog dependencies in apps/web/package.json and apps/web/vitest.config.ts, refreshing pnpm-lock.yaml with the planned toolchain
- [X] T002 [P] Create reusable two-workspace role, visibility, archived item and numeric TIME estimate fixtures in apps/api/plane/tests/conftest.py following specs/001-add-time-tracking/quickstart.md

## Phase 2: Foundational (blocking prerequisites)

- [X] T003 [P] Extend apps/api/plane/db/models/project.py and apps/api/plane/db/models/workspace.py using the existing project switch and lead, generating time_settings migration per data-model.md `Project.is_time_tracking_enabled`, `Project.project_lead`, `Project.client`, `Project.default_billable` per data-model.md `Workspace.rounding`, `Workspace.calendar_enabled`, `Workspace.default_reviewer` per data-model.md `WorkspaceMember.billing_manager`
- [X] T004 [P] Define common IDs, dates, version conflicts, duration and redacted response types in packages/types/src/time.ts and export from packages/types/src/index.ts
- [X] T005 Implement Cloud entitlement and self-managed 1.14 defaults in apps/api/plane/license/time.py and protect generic settings writes at each admin level in apps/api/plane/app/serializers/project.py and apps/api/plane/app/serializers/workspace.py including grant bypass prevention per data-model.md `Instance.availability`
- [X] T006 Implement tenant, live membership, guest authorship, archived and closed item visibility, intake gates, proxy rights and finance field omission in apps/api/plane/time_tracking/policy.py
- [X] T007 Register session and token route modules apps/api/plane/app/urls/time.py and apps/api/plane/api/urls/time.py in respective URL registries with shared error mapping in apps/api/plane/time_tracking/errors.py and existing authentication, scopes and throttles

## Phase 3: User Story 1 - Record work where it happens (Priority: P1)

**Goal** A project administrator enables tracking. A guest records a workshop and a member times follow-up work.

**Independent test** Use an enabled project with a two-hour estimate and a disabled project. Expect 90 logged and 30 remaining, disabled intake refused and a retried cross-device stop saved once.

### Implementation

- [X] T008 [P] [US1] Cover recording, resolver and timer contracts on both surfaces in apps/api/plane/tests/contract/test_time_recording.py including guest redaction, proxy limits, stale retries and disabled intake
- [X] T009 [P] [US1] Implement exact duration parsing, validation, local week calculation, DST splitting and rounding in apps/api/plane/time_tracking/durations.py with boundary cases in apps/api/plane/tests/unit/test_time_durations.py
- [X] T010 [US1] Create apps/api/plane/db/models/time.py with indexed live constraints, protected relations and inherited UUIapps/api/plane/db/models/audit fields per data-model.md `Sheet.id`, `Sheet.workspace`, `Sheet.user`, `Sheet.monday`, `Sheet.state`, `Sheet.version`, `Sheet.routing_mode`, `Sheet.assigned_member`, `Sheet.submitted_at`, `Sheet.approved_by`, `Sheet.approved_at`, `Sheet.last_opened_at` per data-model.md `Entry.id`, `Entry.workspace`, `Entry.project`, `Entry.issue`, `Entry.worker`, `Entry.sheet`, `Entry.date`, `Entry.minutes`, `Entry.description`, `Entry.billable`, `Entry.source`, `Entry.revision`, `Entry.interval_group`, `Entry.start`, `Entry.end`, `Entry.created_at`
- [X] T011 [US1] Add global timer and replay ledger in apps/api/plane/db/models/time.py per data-model.md `Timer.id`, `Timer.user`, `Timer.issue`, `Timer.workspace`, `Timer.start`, `Timer.owner_zone`, `Timer.revision` per data-model.md `TimerCommand.actor`, `TimerCommand.command_id`, `TimerCommand.entry_ids`
- [X] T012 [US1] Add append-only audit and delivery records in apps/api/plane/db/models/time.py and generate time_recording migration per data-model.md `History.id`, `History.actor`, `History.instant`, `History.operation`, `History.sheet`, `History.version`, `History.item_id`, `History.entry_id`, `History.before`, `History.after`, `History.reason`, `History.comment`, `History.routing`, `History.decision` per data-model.md `Delivery.event`, `Delivery.channel`, `Delivery.recipient`
- [X] T013 [US1] Implement sorted transaction locks, week upsert, revision and state checks, atomic moves, CRUD and source assignment in apps/api/plane/time_tracking/entries.py with dual-week audit and committed item activity in apps/api/plane/bgtasks/issue_activities_task.py
- [X] T014 [P] [US1] Guard bulk, soft and indirect deletion and moves of items, parents, projects and workspaces in apps/api/plane/time_tracking/lifecycle.py and affected apps/api/plane/db/models/issue.py, apps/api/plane/db/models/project.py and apps/api/plane/db/models/workspace.py with scoped protected references
- [X] T015 [P] [US1] Implement owner-serialized global resume, atomic switch, captured stop edits, replay and inaccessible target redaction in apps/api/plane/time_tracking/timers.py
- [X] T016 [P] [US1] Implement link, identifier and UUID lookup and newest-first paginated item summaries with numeric time estimates and floored remaining time in apps/api/plane/time_tracking/items.py
- [X] T017 [US1] Expose entries, resolve and timer routes through apps/api/plane/app/views/time.py and apps/api/plane/api/views/time.py with shared input validation in apps/api/plane/app/serializers/time.py and both time URL modules
- [X] T018 [P] [US1] Wire instance, workspace rounding and project controls in apps/admin/components/time-settings.tsx, apps/web/components/time/settings.tsx and apps/web/components/project/settings/features-list.tsx into existing settings pages
- [X] T019 [P] [US1] Build recording service in packages/services/src/time.service.ts and export via packages/services/src/index.ts, register global timer and scoped entries in apps/web/store/root.store.ts and apps/web/store/time.store.ts with focus and visible 15-second refresh, conflict recovery and account reset
- [X] T020 [US1] Replace Worklog in apps/web/components/issues/issue-detail/root.tsx with apps/web/components/time/item-tab.tsx showing summary, authorized entry details and manual/proxy CRUD, add assignee timer in apps/web/components/issues/issue-detail/sidebar.tsx and mount apps/web/components/time/timer.tsx in workspace header with elapsed item and editable stop preview

## Phase 4: User Story 2 - Complete one weekly timesheet (Priority: P1)

**Goal** A contributor assembles a week across projects and submits corrections without recall.

**Independent test** Open a fresh week with two accessible projects and a third restricted project. Verify hidden lookup parity, persistent pins, a 60-minute residual over 30 timed minutes and atomic invalid CSV refusal. Submit zero hours and verify the previewed fallback receives both notifications.

### Implementation

- [X] T021 [P] [US2] Cover week, pin, cell and import contracts in apps/api/plane/tests/contract/test_time_grid.py including empty submission, changed preview, retained routing on correction, normalized duplicates, replay after rounding changes and unauthorized edits
- [X] T022 [P] [US2] Add ordered pins in apps/api/plane/db/models/time.py and generate time_rows migration per data-model.md `SheetRow.id`, `SheetRow.sheet`, `SheetRow.issue`, `SheetRow.position`
- [X] T023 [US2] Implement recent search across four activity types in apps/api/plane/time_tracking/items.py and owner week open, history, pin replacement, logged union, source breakdown and residual updates in apps/api/plane/time_tracking/grid.py
- [X] T024 [US2] Implement line-numbered CSV preview and atomic versioned revalidation using shared resolver and grid commands in apps/api/plane/time_tracking/imports.py and expose recent and week routes in apps/api/plane/app/views/time.py and apps/api/plane/app/urls/time.py
- [X] T025 [P] [US2] Build typed week navigation, row, cell and import client and conflict reload in packages/services/src/time-grid.service.ts and apps/web/store/time-grid.store.ts
- [X] T026 [P] [US2] Register workspace Time sidebar link and current My timesheet index in apps/web/app/routes/core.ts and apps/web/components/time/navigation.tsx
- [X] T027 [US2] Render seven-day grid, totals, source details, state, history, week controls, recent search, paste, ordered removable pins and CSV preview/apply in apps/web/components/time/week.tsx
- [X] T028 [US2] Implement recipient preview, deterministic ranking, independent fallbacks, staffing alerts, expected-recipient check and frozen submission assignment in apps/api/plane/time_tracking/routing.py
- [X] T029 [US2] Expose versioned submit and preview in apps/api/plane/app/views/time.py and apps/api/plane/app/urls/time.py, notify recipients via retryable on-commit mail and in-app delivery in apps/api/plane/bgtasks/time_notifications.py and wire fallback settings, empty submission and submitted corrections in apps/web/components/time/settings.tsx, apps/web/components/time/week.tsx and packages/services/src/time-grid.service.ts

## Phase 5: User Story 3 - Review and lock a week (Priority: P1)

**Goal** A lead reviews project groups, requests changes and approves several corrected weeks together.

**Independent test** Prepare two submissions and edit one during review. Approve the unchanged week, refuse the stale version, reject with reason and verify rerouting on resubmission.

### Implementation

- [X] T030 [US3] Cover submission, detail, comments, decisions and mixed batch results in apps/api/plane/tests/contract/test_time_reviews.py and race approvals against every write and lifecycle path in apps/api/plane/tests/contract/test_time_locks.py using PostgreSQL transactions
- [X] T031 [US3] Implement scoped queues and grouped detail, comments, versioned transitions, independent batch commits, sent guard and finance-first locking in apps/api/plane/time_tracking/reviews.py with history for every transition
- [X] T032 [P] [US3] Withdraw lapsed assignments on membership changes and reads in apps/api/plane/time_tracking/routing.py and trigger retryable on-commit admin alerts and recipient mail and in-app delivery in apps/api/plane/bgtasks/time_notifications.py
- [X] T033 [P] [US3] Expose grouped sheet detail, comments, decisions and batch actions in apps/api/plane/app/views/time_reviews.py and apps/api/plane/app/urls/time.py
- [X] T034 [US3] Wire rejection history, grouped review queue, comments, individual actions and per-week batch outcomes with refresh in packages/services/src/time-review.service.ts, apps/web/components/time/settings.tsx, apps/web/components/time/week.tsx and apps/web/components/time/reviews.tsx via apps/web/app/routes/core.ts

## Phase 6: User Story 4 - Reconcile monthly bills and payouts (Priority: P1)

**Goal** Finance maintains rates and reconciles contractor and client files against approved work.

**Independent test** Use approved and submitted entries spanning a rate change, two currencies and a non-billable meeting. Reconcile 120 billed and 90 contractor cost in the guide fixture, then verify stale generation, sent locks and revoked downloads.

### Implementation

- [X] T035 [P] [US4] Cover grant, rates and export contracts, currency precision, missing mappings, send races and access revocation in apps/api/plane/tests/contract/test_time_finance.py
- [X] T036 [P] [US4] Implement dated indexed rate revisions in apps/api/plane/db/models/time_finance.py per data-model.md `Rate.workspace`, `Rate.person`, `Rate.effective_date`, `Rate.contractor`, `Rate.bill`, `Rate.cost`, `Rate.currency`, `Rate.revision` per data-model.md `ProjectRate.workspace`, `ProjectRate.person`, `ProjectRate.project`, `ProjectRate.effective_date`, `ProjectRate.bill`, `ProjectRate.currency`, `ProjectRate.revision`
- [X] T037 [US4] Add immutable batch children and reverse indexes in apps/api/plane/db/models/time_finance.py and generate time_finance migration per data-model.md `Export.id`, `Export.kind`, `Export.month`, `Export.scope`, `Export.initiator`, `Export.status`, `Export.generated_at`, `Export.sent_by`, `Export.sent_at` per data-model.md `ExportFile.batch`, `ExportFile.currency`, `ExportFile.object_key`, `ExportFile.checksum` per data-model.md `ExportLine.batch`, `ExportLine.entry`, `ExportLine.sheet`, `ExportLine.version`, `ExportLine.rate_revisions`, `ExportLine.inputs`, `ExportLine.outputs`
- [X] T038 [P] [US4] Implement admin-only grants, finance-only dated changes, override selection, missing inputs and exact per-line money in apps/api/plane/time_tracking/rates.py and integrate authorized values in apps/api/plane/time_tracking/items.py
- [X] T039 [P] [US4] Implement spreadsheet-safe per-currency billing, configured Xero draft and contractor payout writers with import precision checks in apps/api/plane/time_tracking/csv.py
- [X] T040 [US4] Build approved work-date selection, snapshots, full-set reconciliation including additions, invalidation and sent immutability in apps/api/plane/time_tracking/exports.py integrating finance locks with apps/api/plane/time_tracking/reviews.py, apps/api/plane/time_tracking/rates.py and apps/api/plane/db/models/project.py scope changes
- [X] T041 [US4] Generate private files asynchronously with failure handling and protected ready email in apps/api/plane/bgtasks/time_exports.py, rechecking rights and eligibility before publication and delivery
- [X] T042 [US4] Expose grants, rate management, batch creation/status, authenticated streaming and sent actions with fresh reconciliation in apps/api/plane/app/views/time_finance.py and apps/api/plane/app/urls/time.py
- [X] T043 [US4] Wire Members grant, restricted Billing rates, export selection, missing inputs, regeneration, download and send controls in apps/web/components/time/finance.tsx, packages/services/src/time-finance.service.ts and apps/web/app/routes/core.ts clearing revoked data

## Phase 7: User Story 5 - Review utilization and profitability (Priority: P2)

**Goal** Leads share a Monday report while finance reviews margin.

**Independent test** Open the same saved report as finance, a single-project lead and a guest. Compare scoped options, rows and totals after finance warming, definition changes and immediate membership loss.

### Implementation

- [X] T044 [P] [US5] Cover run, save, edit and share contracts across scopes, label fanout and cache boundaries in apps/api/plane/tests/contract/test_time_reports.py
- [X] T045 [P] [US5] Add normalized saved definitions in apps/api/plane/db/models/time_reports.py and generate time_reports migration per data-model.md `SavedReport.id`, `SavedReport.workspace`, `SavedReport.creator`, `SavedReport.name`, `SavedReport.definition`, `SavedReport.revision`
- [X] T046 [US5] Implement all presets, inclusive filters, grouping, unassigned buckets, distinct totals, utilization and dated currency metrics with incomplete and mixed margins in apps/api/plane/time_tracking/reports.py applying visibility before SQL joins and options
- [X] T047 [US5] Implement scoped Redis keys, miss coalescing, freshness and final access checks in apps/api/plane/time_tracking/report_cache.py plus Monday cohort warming in apps/api/plane/bgtasks/time_reports.py and apps/api/plane/celery.py
- [X] T048 [US5] Expose workspace names, creator edits, run and shared definition routes with hidden metadata filtering in apps/api/plane/app/views/time_reports.py and apps/api/plane/app/urls/time.py
- [X] T049 [US5] Wire presets, custom filters, groups, currency results, save and share links and access-change reset in apps/web/components/time/reports.tsx, apps/web/store/time-reports.store.ts, packages/services/src/time-reports.service.ts and apps/web/app/routes/core.ts

## Phase 8: User Story 6 - Turn meetings into entries (Priority: P2)

**Goal** A contributor connects a published calendar and converts meetings without retyping durations.

**Independent test** Connect a calendar with recurring busy meetings, free events and an all-day event. Convert once across retries, manually match another, verify pause and recovery, then disconnect without losing entries.

### Implementation

- [X] T050 [P] [US6] Cover calendar contracts and conversion versus approval in apps/api/plane/tests/contract/test_time_calendar.py with six provider fixtures, disabled jobs, bounded reads and safe failure cases
- [X] T051 [P] [US6] Pin icalendar and python-dateutil via planned uv version in apps/api/pyproject.toml and apps/api/uv.lock
- [X] T052 [P] [US6] Add private feed and recurrence records in apps/api/plane/db/models/time_calendar.py and generate time_calendar migration per data-model.md `Feed.id`, `Feed.owner`, `Feed.workspace`, `Feed.address`, `Feed.host`, `Feed.generation`, `Feed.last_attempt`, `Feed.last_success`, `Feed.last_manual`, `Feed.failure_count`, `Feed.paused`, `Feed.status`, `Feed.diagnostic` per data-model.md `Occurrence.feed`, `Occurrence.uid`, `Occurrence.original_recurrence_instant`, `Occurrence.start`, `Occurrence.end`, `Occurrence.title`, `Occurrence.candidate`, `Occurrence.converted_group_id`
- [X] T053 [P] [US6] Enforce operator-controlled customer exceptions, infrastructure exclusions, hop validation and pinning, redirect, deadline and decoded size limits in apps/api/plane/utils/url_security.py
- [X] T054 [US6] Implement bounded two-week recurrence expansion with exceptions, busy filtering and unique eligible title/body matching in apps/api/plane/time_tracking/ical.py
- [X] T055 [US6] Implement encrypted fail-closed connection, generation checks, manual cooldown, disconnect cleanup, stale retention, successful replacement and sanitized diagnostics in apps/api/plane/time_tracking/calendar.py
- [X] T056 [P] [US6] Schedule active-owner sync with ID-only jobs, prefetch and commit gates, pause notification and manual recovery in apps/api/plane/bgtasks/time_calendar.py and apps/api/plane/celery.py
- [X] T057 [P] [US6] Implement private once-only conversion through shared interval commands, preserving markers after deletion and excluding private text in apps/api/plane/time_tracking/conversion.py
- [X] T058 [US6] Expose owner feed, sync and conversion routes in apps/api/plane/app/views/time_calendar.py and apps/api/plane/app/urls/time.py and wire workspace disable in apps/web/components/time/settings.tsx
- [X] T059 [US6] Integrate host-only controls, stale and paused states, recovery, grey chips, item picker and post-conversion refresh in apps/web/components/time/calendar.tsx, apps/web/components/time/week.tsx and packages/services/src/time-calendar.service.ts

## Phase 9: Polish & cross-cutting concerns

- [X] T060 [P] Instrument all FR-024 weekly measures in apps/api/plane/time_tracking/metrics.py and apps/web/components/time/metrics.ts including chip impressions, report latency and Monday reuse excluding private data and rates
- [X] T061 [P] Build two-million-entry Monday workload in apps/api/plane/tests/load/time_reports.py and inspect SQL plans and equivalent-scope reuse against specs/001-add-time-tracking/quickstart.md scenario 5
- [X] T062 Run specs/001-add-time-tracking/quickstart.md on both deployments including Docker, Vitest, locale parity, pnpm checks, Xero tenant reconciliation, access changes and all SC-001–006 gates, recording measured outcomes and unavailable evidence there
- [X] T063 Document additive schema before workers and clients, staged dates and intake-only rollback retaining history in specs/001-add-time-tracking/quickstart.md per plan.md

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → US5. US6 branches after US2 and joins US5 before polish. Complete its approval race check after US3. US3 defines the sent check at the review boundary, with US4 connecting real export records and repeating the reopen checks. US4 adds priced values to US1. Use seeded rates and approved weeks for independent finance and reporting checks.

Within each phase write listed contract coverage first, then complete persistence, commands, adapters and UI in order. Parallel waves below can start after preceding prerequisites. Coordinate shared route registries, Celery schedules, locale files and week UI edits sequentially.

## Parallel examples by user story

| Story | Independent work |
|---|---|
| US1 | After T013 run T014 lifecycle, T015 timers and T016 item queries together. |
| US2 | Run T021 contract cases alongside T022 pins, then T025 alongside T026 after T024. |
| US3 | After T031 run T032 membership handling alongside T033 review endpoints. |
| US4 | After T037 run T038 valuation alongside T039 CSV formatting. |
| US5 | Run T044 viewer contracts alongside T045 saved definitions. |
| US6 | Run T050 provider cases, T051 dependencies, T052 persistence and T053 destination policy together. |

## Implementation Strategy

Deliver US1 through T020 as the recording MVP. Demonstrate quickstart scenario 1 before expanding to the weekly workflow. Validate each subsequent story with its numbered quickstart scenario and repeat earlier checks when integrations land. Complete all P1 stories for the finance workflow. A second team can build calendar support alongside reviews and finance. Finish with both deployment gates before rollout.
