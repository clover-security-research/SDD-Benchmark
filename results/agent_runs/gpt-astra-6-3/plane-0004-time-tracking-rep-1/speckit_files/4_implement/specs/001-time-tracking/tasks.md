# Tasks: Time tracking

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/time.md) and [validation](quickstart.md).

## Format and path conventions

Paths are repository-relative. [P] marks independent work within a ready group. Story numbers follow spec.md. Field references use the record names and descriptive fields in data-model.md normalized to singular PascalCase entities and snake_case fields. TimerState means Timer state, Rate means Rate rows and ExportLine means immutable lines. Apply the model's opening audit and relationship rules to every record.

For each schema task register models in apps/api/plane/db/models/__init__.py and generate migrations from apps/api with `uv run python manage.py makemigrations db -n time_tracking` (suffix later names by story). Include generated apps/api/plane/db/migrations/ files and apps/api/migrations_lockfile.txt together. Serialize migration generation. Include COPYRIGHT.txt headers and localize UI strings as each screen lands. For each API task wire URLs and serializers under its indicated mount, implement contracts/time.md status and error semantics and extend packages/types/src/time.ts and packages/services/src/time.service.ts in route order.


## Phase 1: Setup

- [X] T001 Initialize shared Django command package in apps/api/plane/time_tracking/__init__.py and session and token route modules in apps/api/plane/app/urls/time.py and apps/api/plane/api/urls/time.py under the workspace mounts in apps/api/plane/urls.py.
- [X] T002 [P] Establish UUID, local date, version, decimal and error DTOs in packages/types/src/time.ts and typed request handling in packages/services/src/time.service.ts with package exports.
- [X] T003 [P] Prepare two-workspace role, project, archived issue, controlled clock and independent transaction fixtures from quickstart.md in apps/api/plane/tests/time_tracking/conftest.py.


## Phase 2: Foundational prerequisites

- [X] T004 Implement availability in apps/api/plane/license/time.py and configuration in apps/api/plane/db/models/time.py, workspace.py and project.py per data-model.md InstanceEntitlement.cloud_plan_availability, InstanceEntitlement.instance_switch, WorkspaceTimeSettings.workspace, WorkspaceTimeSettings.default_approver, WorkspaceTimeSettings.monday, WorkspaceTimeSettings.increment, WorkspaceTimeSettings.calendar_enabled, WorkspaceTimeSettings.authorized_hosts, WorkspaceTimeSettings.authorized_cidrs, WorkspaceTimeSettings.policy_revision, WorkspaceMember.billing_manager, WorkspaceMember.hourly_contractor, Project.tracking, Project.client, Project.default_billable.
- [X] T005 Implement indexed weekly records, live uniqueness and audit storage in apps/api/plane/db/models/time.py per data-model.md Sheet.workspace, Sheet.user, Sheet.monday, Sheet.status, Sheet.content_revision, Sheet.assigned_reviewer, Sheet.admin_pool, Sheet.submitted_time, Sheet.approver, Sheet.approval_time, Sheet.last_opened_time, Entry.sheet, Entry.issue, Entry.local_date, Entry.minutes, Entry.billable, Entry.description, Entry.origin, Entry.interval_id, Entry.occurrence_id, Activity.sheet, Activity.entry_id, Activity.issue_id, Activity.event, Activity.actor, Activity.timestamp, Activity.before, Activity.after, Activity.decision, Activity.comment, Activity.reason, Activity.revision. Add entry version for contract concurrency.
- [X] T006 [P] Implement active membership, item visibility, delegated writes, reviewer and finance checks with monetary field omission and uniform unavailable errors in apps/api/plane/time_tracking/policy.py.
- [X] T007 [P] Implement exact duration parsing, pre-rounding validation and configured rounding in apps/api/plane/time_tracking/duration.py per data-model.md Entry.minutes and WorkspaceTimeSettings.increment.
- [X] T008 Implement ordered transaction locks, first-week conflict recovery and locked policy/version rechecks in apps/api/plane/time_tracking/locking.py. Coordinate membership and configuration changes through the workspace record and bump policy revisions in apps/api/plane/db/models/workspace.py and apps/api/plane/db/models/project.py.
- [X] T009 Implement shared create, edit, move and delete commands in apps/api/plane/time_tracking/entries.py with both-end authorization, approved guards, server origin, defaults, atomic revisions and both histories. Publish safe item activity through apps/api/plane/bgtasks/issue_activities_task.py.
- [X] T010 Register MobX time state in apps/web/store/root.store.ts and implement focus revalidation, conflict refresh and sensitive state clearing on workspace or authority changes in apps/web/store/time.store.ts.

**Checkpoint** All writers can use one scoped transaction boundary. Keep project switches off until their endpoints are ready.


## Phase 3: US1 — Record work where it happens (P1, MVP)

**Goal** Capture manual and timed work across devices. **Independent test** A guest logs 90 minutes on a closed two-hour item and sees 30 remaining without money. Switch devices and replay a stale stop. Verify one save and readable disabled history.


### Tests
- [X] T011 [P] [US1] Cover settings authority, session/v1 CRUD and resolver parity, duration units, estimates, archives, hidden references, moves and disabled writes in apps/api/plane/tests/time_tracking/test_worklogs.py.
- [X] T012 [P] [US1] Exercise simultaneous first starts, switches across workspaces, stale stops, edited DST splits and blocked retry in apps/api/plane/tests/time_tracking/test_timer.py.

### Implementation
- [X] T013 [US1] Persist global timer and unique segment keys in apps/api/plane/db/models/time.py per data-model.md TimerState.user, TimerState.version, TimerState.interval_uuid, TimerState.workspace, TimerState.issue, TimerState.utc_start, TimerState.timezone, TimerState.frozen_end, TimerState.pending_adjustments, Entry.interval_id, Entry.segment_key.
- [X] T014 [P] [US1] Implement local Plane link, project identifier and UUID resolution including project consistency and accessible archives in apps/api/plane/time_tracking/resolver.py.
- [X] T015 [P] [US1] Preserve explicit hour template identity in apps/api/plane/db/models/estimate.py and packages/constants/src/estimates.ts, handling ambiguous legacy scales as unavailable.
- [X] T016 [US1] Implement instance, project Features, workspace settings and Members controls with role checks and scoped defaults in apps/api/plane/app/views/time/settings.py and apps/api/plane/license/time.py. Wire instance settings through /api/instances/.
- [X] T017 [US1] Implement versioned start, atomic switch, stop and pending retry in apps/api/plane/time_tracking/timer.py with captured-zone midnight splitting, bounded DST segments, proportional edited allocation, split confirmation and masked inaccessible state.
- [X] T018 [US1] Expose resolve, paged history with complete estimate totals, versioned CRUD and timer actions in apps/api/plane/app/views/time/worklogs.py and apps/api/plane/api/views/time.py using shared commands and token-specific origin.
- [X] T019 [P] [US1] Wire availability in apps/admin/components/time/settings.tsx and mount project, workspace and Members controls in existing settings screens via apps/web/components/time/settings.tsx.
- [X] T020 [P] [US1] Replace placeholder in apps/web/components/issues/issue-detail-widgets/root.tsx with totals, paged history, delegated logging and edit/delete controls in apps/web/components/time/item.tsx. Refresh issue activity after changes.
- [X] T021 [P] [US1] Mount polling cross-device controls in apps/web/layouts/ via apps/web/components/time/header-timer.tsx with elapsed display, editable stop, split preview, pending correction and stale refresh.


## Phase 4: US2 — Complete a week across projects (P1)

**Goal** Prepare and submit a personal week. **Independent test** Pin a third project twice by different references and reload. Combine 30 timed minutes with 60 then 45 grid minutes, clear back to 30, reject a duplicate CSV atomically and submit an empty week to its previewed fallback.


### Tests
- [X] T022 [P] [US2] Cover week creation races, candidate access, row persistence, component edits and numbered import failures in apps/api/plane/tests/time_tracking/test_weeks.py.
- [X] T023 [P] [US2] Cover empty submission, ties, owner exclusion, pending fallback and both notification channels in apps/api/plane/tests/time_tracking/test_submission.py.

### Implementation
- [X] T024 [US2] Implement persistent pins in apps/api/plane/db/models/time.py per data-model.md Row.sheet, Row.issue, Row.pin.
- [X] T025 [P] [US2] Implement owner week open, last-open tracking, recent four-source candidates, pin union, metadata, daily components, totals and activity in apps/api/plane/time_tracking/weeks.py.
- [X] T026 [P] [US2] Implement reviewer preview and revision-checked submission in apps/api/plane/time_tracking/submission.py using data-model.md routing order and fallback eligibility. Dispatch idempotent email and in-app notifications after commit in apps/api/plane/bgtasks/time_notifications.py.
- [X] T027 [US2] Implement revision-checked pin/unpin, cell upsert/clear and atomic CSV replacement in apps/api/plane/time_tracking/grid.py with resolved duplicate detection, owner/week checks and numbered errors.
- [X] T028 [US2] Expose candidates, week, rows, cells, import and submit actions in apps/api/plane/app/views/time/weeks.py.
- [X] T029 [US2] Register Time in apps/web/app/routes.ts and apps/web/components/workspace/sidebar/sidebar-menu-items.tsx. Default to local Monday in apps/web/components/time/timesheet.tsx with week navigation, search/paste, persistent rows, editable hours, combined totals, import feedback, history, reviewer preview and submit.


## Phase 5: US3 — Review and lock a week (P1)

**Goal** Approve only reviewed contents and protect the whole week. **Independent test** Correct a tied submission, reject stale approval, comment, reject and resubmit. Batch with a rejected sheet, then verify deletion and reopen rules against seeded sent and unsent contributions.


### Tests
- [X] T030 [P] [US3] Exercise scoped cards, lost assignment, self exclusion, comments, reasons, resubmission and mixed outcomes in apps/api/plane/tests/time_tracking/test_review.py.
- [X] T031 [P] [US3] Race approval against moves, inserts, timer saves and indirect deletes and verify sent protection in apps/api/plane/tests/time_tracking/test_locks.py.

### Implementation
- [X] T032 [US3] Create export provenance early for transactional reopen checks in apps/api/plane/db/models/time_export.py per data-model.md Export.workspace, Export.kind, Export.month, Export.scope, Export.currency, Export.requester, Export.private_object_key, Export.checksum, Export.source_fingerprint, Export.state, Export.sent_timestamp, ExportLine.export, ExportLine.entry_id, ExportLine.sheet_id, ExportLine.source_fields, ExportLine.applied_rate_ids, ExportLine.amounts. Index contributions and enforce snapshot immutability.
- [X] T033 [US3] Implement approved-time guards for bulk, soft deletion, cascades, purge and issue transfers in apps/api/plane/time_tracking/protection.py and hook affected managers and jobs under apps/api/plane/db/models/ and apps/api/plane/bgtasks/. Add hard-delete database guards via generated migration in apps/api/plane/db/migrations/ and return authorized protected-time links.
- [X] T034 [US3] Implement assigned/admin queue, grouped cards, comments, reasoned rejection, approval and admin reopen in apps/api/plane/time_tracking/review.py. Preserve submitted routing through edits, history across cycles and eligible assignments on reopen. Invalidate unsent contributions atomically and refuse sent weeks.
- [X] T035 [US3] Expose approvals, sheet actions and independently committed revision pairs with per-sheet outcomes in apps/api/plane/app/views/time/review.py.
- [X] T036 [US3] Mount Approvals in apps/web/app/routes.ts and implement selection, card history, comments, decisions, batch refresh and mandatory fresh review in apps/web/components/time/approvals.tsx. Show owner feedback, lock state and reopen/protection links in apps/web/components/time/timesheet.tsx and apps/web/components/time/item.tsx.


## Phase 6: US4 — Reconcile rates and monthly exports (P1)

**Goal** Settle approved work with dated prices. **Independent test** Reconcile billing 120 and payout 80 across rate and month boundaries. Revoke a guest manager, invalidate an unsent file, then verify sent bytes survive rate changes.


### Tests
- [X] T037 [P] [US4] Cover rate authority, missing rates, overrides, minor units and currency separation in apps/api/plane/tests/time_tracking/test_rates.py.
- [X] T038 [P] [US4] Test all file schemas, month exclusions, protected links, revoked access, worker retries and send/reopen races in apps/api/plane/tests/time_tracking/test_exports.py.

### Implementation
- [X] T039 [US4] Implement indexed defaults and overrides in apps/api/plane/db/models/time_rate.py per data-model.md Rate.workspace, Rate.person, Rate.effective_date, Rate.currency, Rate.bill, Rate.cost, Rate.project.
- [X] T040 [US4] Implement finance-only contractor designation and dated rate writes under settlement lock plus as-of pricing, missing indicators, half-up line rounding and compatible margins in apps/api/plane/time_tracking/rates.py.
- [X] T041 [P] [US4] Render spreadsheet-safe UTF-8 billing, Xero and contractor payout CSVs per contract in apps/api/plane/time_tracking/files.py with validated operator mappings and exact minute calculations.
- [X] T042 [P] [US4] Expose finance-only rate CRUD in apps/api/plane/app/views/time/rates.py and add scoped item value to apps/api/plane/app/views/time/worklogs.py and apps/api/plane/api/views/time.py.
- [X] T043 [US4] Build live approved monthly snapshots per currency in apps/api/plane/time_tracking/exports.py. Validate client/project scope, billability, contractor flags and required rates. Recompute full fingerprint under settlement lock before publish, delivery and send, handling additions, mapping changes and stale jobs.
- [X] T044 [US4] Implement queued jobs, private checksummed storage, failures and protected readiness email in apps/api/plane/bgtasks/time_exports.py. Authorize create, status, download and send independently in apps/api/plane/app/views/time/exports.py with immutable sent downloads.
- [X] T045 [US4] Mount finance-only rate, contractor and export controls in apps/web/components/time/finance.tsx and apps/web/app/routes.ts with job status, missing data, stale recovery and send confirmation. Render authorized value in apps/web/components/time/item.tsx.


## Phase 7: US5 — Review shared reports (P2)

**Goal** Share definitions safely across scopes. **Independent test** Compare a multi-label link across equivalent leads, a restricted lead and finance. Change definition and revoke access with warm caches. Inspect filters, payloads and unique totals.


### Tests
- [X] T046 [P] [US5] Cover guest sharing, creator updates, empty intersections, label deduplication, revoked access and concurrent Redis fills in apps/api/plane/tests/time_tracking/test_reports.py.
- [X] T047 [P] [US5] Test typed report requests, null utilization and absent financial fields in packages/services/src/time.service.test.ts.

### Implementation
- [X] T048 [US5] Persist definitions in apps/api/plane/db/models/time_report.py per data-model.md SavedReport.workspace, SavedReport.creator, SavedReport.name, SavedReport.normalized_filter_group_definition, SavedReport.revision.
- [X] T049 [US5] Implement three presets, inclusive ranges, all contract groupings and filters, scoped options, distinct totals, utilization and currency breakdowns in apps/api/plane/time_tracking/reports.py.
- [X] T050 [US5] Implement authorization before lookup and before return in apps/api/plane/time_tracking/report_cache.py with plan.md scope and revision keys, coalesced fills, 600-second ceiling and uncached fallback.
- [X] T051 [US5] Expose workspace list, save, shared open, creator update and run in apps/api/plane/app/views/time/reports.py. Scope returned definitions and invalidate changed revisions immediately.
- [X] T052 [US5] Register report links in apps/web/app/routes.ts and build presets, custom controls, scoped tables, save/edit/list and link sharing in apps/web/components/time/reports.tsx.


## Phase 8: US6 — Convert meetings to time (P2)

**Goal** Turn private busy meetings into work once. **Independent test** Refresh recurring provider fixtures, double-click a match and manually resolve another. Confirm entries survive disconnect. Simulate ten failures and recover manually.


### Tests
- [X] T053 [P] [US6] Verify six provider fixtures, recurrence exceptions, cancellations, timezone windows and parser compatibility in apps/api/plane/tests/time_tracking/test_ics.py before dependency selection.
- [X] T054 [P] [US6] Cover owner isolation, switches, redirects, bounded reads, redaction, throttle, pause, generation races and conversion replay in apps/api/plane/tests/time_tracking/test_calendar.py.

### Implementation
- [X] T055 [US6] Pin compatible icalendar and recurring-ical-events using required uv in apps/api/pyproject.toml and apps/api/uv.lock. Configure deployment key and isolated worker routing in apps/api/.env.example and apps/api/plane/celery.py.
- [X] T056 [US6] Implement feed and occurrence storage in apps/api/plane/db/models/time_calendar.py per data-model.md Feed.workspace, Feed.owner, Feed.ciphertext, Feed.host, Feed.generation, Feed.enabled, Feed.paused, Feed.manual_attempt_time, Feed.last_success, Feed.failure_count, Feed.sanitized_diagnostic, Feed.last_scheduled_attempt, Occurrence.feed, Occurrence.uid, Occurrence.original_recurrence_id, Occurrence.utc_bounds, Occurrence.local_day, Occurrence.minimal_display_text, Occurrence.match, Occurrence.converted_timestamp, Occurrence.entry_reference.
- [X] T057 [P] [US6] Implement encrypted owner lifecycle, fail-closed key handling, switch checks, host-only output and disconnect cleanup in apps/api/plane/time_tracking/feeds.py.
- [X] T058 [P] [US6] Implement isolated verified TLS reads in apps/api/plane/time_tracking/transport.py with plan.md per-hop address validation, private route gating, platform and tenant exclusions, redirect/time/stream limits and no credential or body logging.
- [X] T059 [P] [US6] Expand bounded current/prior local weeks, filter busy timed events and resolve title/description matches in apps/api/plane/time_tracking/ics.py.
- [X] T060 [US6] Schedule active-owner refresh in apps/api/plane/celery.py and implement throttled manual sync, generation-safe reconciliation, safe diagnostics, single pause notice and recovery in apps/api/plane/bgtasks/time_calendar.py per contracts/time.md.
- [X] T061 [US6] Expose owner calendar CRUD, sync and locked idempotent conversion through shared entries in apps/api/plane/app/views/time/calendar.py. Recheck switches and item eligibility and retain conversion markers through deletion.
- [X] T062 [US6] Mount subscription, toggle, sync, diagnostics and disconnect controls in apps/web/components/time/calendar.tsx and grey chips with one-click conversion or item selection in apps/web/components/time/timesheet.tsx.


## Phase 9: Polish and cross-cutting concerns

- [X] T063 [P] Instrument content-free report renders and suggestion impressions in apps/web/store/time.store.ts and aggregate all FR-26 weekly measures and denominators from plan.md in apps/api/plane/bgtasks/time_metrics.py and apps/api/plane/celery.py.
- [X] T064 [P] Complete translation parity from packages/i18n/src/locales/en/time.json across packages/i18n/src/locales/ using the translate skill and run the i18n sync check.
- [X] T065 [P] Profile cold plans and Monday reuse with two million entries in apps/api/plane/tests/time_tracking/test_report_load.py and browser timings per specs/001-time-tracking/quickstart.md. Tune indexes and cache fills until SC-03 and reuse targets pass.
- [ ] T066 Run automated checks, both deployment acceptance suites, Xero sandbox reconciliation, privacy inspection and SC-01–06 pilot measurements in specs/001-time-tracking/quickstart.md. Record evidence and unresolved release gates there. Verify rollback stops writes and scheduled reads while retaining history, locks and sent bytes.

## Dependencies & execution order

Setup → Foundation → US1 → US2 → US3 → US4 → US5. US2 → US6 independently of review and finance. All six → Polish. Merge shared route, migration and client changes serially. US2 owns submission so empty weeks can reach reviewers before US3 adds decisions. US3 owns export linkage so seeded protections work before US4 generates files.

Within each story, establish failing contract and unit cases first, then persistence, commands, transport and UI. Run the independent test before advancing. Recheck the sent-week scenario with real files after US4.

## Parallel examples by story

| Story | Tasks ready together | Prerequisite |
|---|---|---|
| US1 | T019, T020, T021 settings, item and header | T018 |
| US2 | T025 week query and T026 submission | T024 |
| US3 | T030 review and T031 transaction tests | US2 |
| US4 | T041 CSV and T042 rate API | T040 |
| US5 | T046 backend and T047 client tests | US4 |
| US6 | T057 lifecycle, T058 transport and T059 parser | T056 |

## Implementation strategy

Deliver T001–T021 first as the item capture MVP. Validate the guest and two-device flows before expanding access. Add personal weeks, approval protection and settlement in sequence for the P1 release. Start calendar work after the grid stabilizes while finance proceeds. Add reporting after pricing, then gate rollout on T066.
