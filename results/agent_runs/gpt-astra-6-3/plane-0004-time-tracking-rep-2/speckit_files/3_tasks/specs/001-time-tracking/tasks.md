# Tasks: Time Tracking — Worklogs, Timesheets & Billable Reports

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [schema](data-model.md), [interfaces](contracts/time.md) and [acceptance guide](quickstart.md).

Paths start at repository root. [P] marks independent files within a ready work group. Use the descriptive field names below for prose definitions in data-model.md. Apply its UUID, actor, timestamp, soft deletion, workspace consistency and historical protection conventions throughout. Include COPYRIGHT.txt headers. Each API task includes serializer, view, URL registration and contract errors. Each web task includes typed service calls and MobX integration.

## Phase 1: Setup

- [ ] T001 Verify toolchain and isolated stack against specs/001-time-tracking/quickstart.md and apps/api/pyproject.toml including uv 0.12.21, worker, Beat, email and private storage.
- [ ] T002 [P] Pin compatible icalendar and recurring-ical-events versions via uv in apps/api/pyproject.toml and apps/api/uv.lock.
- [ ] T003 [P] Define shared identities, capabilities, errors and transport primitives per contracts/time.md in packages/types/src/time.ts and export them from packages/types/src/index.ts.

## Phase 2: Foundational prerequisites

- [ ] T004 Implement instance switch, Cloud plan adapter with unknown-plan denial and self-managed 1.14 defaults in apps/api/plane/license/time_tracking.py per data-model.md Instance.policy.
- [ ] T005 Implement data-model.md Project.is_time_tracking_enabled (reuse), Project.client, Project.billable_default and WorkspaceMember.billing_management in apps/api/plane/db/models/project.py and apps/api/plane/db/models/workspace.py.
- [ ] T006 Implement data-model.md WorkspaceTimeSettings.workspace, WorkspaceTimeSettings.default_approver, WorkspaceTimeSettings.week_start, WorkspaceTimeSettings.increment, WorkspaceTimeSettings.calendar_enabled and WorkspaceTimeSettings.allowed_hosts in apps/api/plane/db/models/time_settings.py.
- [ ] T007 [P] Define indexed weekly parents, pins and settlement mutex in apps/api/plane/db/models/timesheet.py per data-model.md Timesheet.workspace, Timesheet.person, Timesheet.monday, Timesheet.status, Timesheet.revision, Timesheet.submission_time, Timesheet.routing_basis, Timesheet.reviewer_ids, Timesheet.decision_actor, Timesheet.decision_time, Timesheet.last_owner_open, PinnedRow.sheet, PinnedRow.issue and SettlementMutex.workspace.
- [ ] T008 Implement indexed ledger and source/segment uniqueness in apps/api/plane/db/models/time_entry.py per data-model.md TimeEntry.workspace, TimeEntry.sheet, TimeEntry.project, TimeEntry.issue, TimeEntry.credited_user, TimeEntry.actor, TimeEntry.local_date, TimeEntry.minutes, TimeEntry.description, TimeEntry.billable, TimeEntry.source, TimeEntry.interval_id, TimeEntry.segment, TimeEntry.original_start_utc and TimeEntry.original_end_utc.
- [ ] T009 [P] Define global timer in apps/api/plane/db/models/time_timer.py per data-model.md TimerState.user, TimerState.generation, TimerState.active_issue, TimerState.utc_start, TimerState.captured_zone and TimerState.frozen_stop.
- [ ] T010 [P] Define append-only history in apps/api/plane/db/models/time_activity.py per data-model.md TimeActivity.actor, TimeActivity.timestamp, TimeActivity.sheet, TimeActivity.issue_id, TimeActivity.entry_id, TimeActivity.event, TimeActivity.before, TimeActivity.after, TimeActivity.reason and TimeActivity.comment.
- [ ] T011 Register models in apps/api/plane/db/models/__init__.py and run uv run python manage.py makemigrations db -n time_tracking from apps/api. Check generated apps/api/plane/db/migrations/ and apps/api/migrations_lockfile.txt together. Repeat for each subsequent schema addition.
- [ ] T012 Centralize active role, item visibility, admin attribution, history, finance and capability checks in apps/api/plane/time_tracking/policy.py. Guard generic project and membership writes in both API namespaces and exclude private data from serializers, events and webhooks.
- [ ] T013 Implement first-use upserts, settlement → ordered issues → ordered sheets locking, post-lock rechecks, revision bumps and atomic history on both sides of moves in apps/api/plane/time_tracking/transactions.py.
- [ ] T014 [P] Implement scoped URL/code/UUID resolution without network reads and indistinguishable missing results in apps/api/plane/time_tracking/items.py. Distinguish disabled writes from readable history.
- [ ] T015 [P] Implement decimal parsing, exclusive minutes/duration inputs, increment rounding and zone-aware midnight splitting per data-model.md TimeEntry.minutes and TimeEntry.local_date in apps/api/plane/time_tracking/duration.py.
- [ ] T016 Build authenticated client base in packages/services/src/time.service.ts and account/workspace/capability reset handling in apps/web/store/time.store.ts including stale response suppression.

## Phase 3: User Story 1 - Record work as it happens (P1) 🎯 MVP

**Goal** Enable FR-001–007 on both deployments. **Independent test** A guest logs 90m on a closed two-hour item and sees 30m remaining without prices. Only the admin can correct another participant's work. Switching devices saves one interval.

- [ ] T017 [P] [US1] Cover settings, session and v1 CRUD, archived items, disabled history, attribution, rounding and hidden fields in apps/api/plane/tests/contract/test_time_tracking_entries.py.
- [ ] T018 [P] [US1] Exercise timer endpoints, concurrent switches, stale generations, DST, locked Sunday splits, retry and timezone changes with separate PostgreSQL connections in apps/api/plane/tests/contract/test_time_tracking_timer.py.
- [ ] T019 [US1] Expose instance, workspace, project and member settings with server-side role checks in apps/api/plane/app/views/time_settings.py and apps/api/plane/license/views/time_tracking.py.
- [ ] T020 [P] [US1] Wire plan and availability controls into admin settings via apps/admin/components/time-tracking.tsx and project controls into apps/web/components/project/settings/features-list.tsx.
- [ ] T021 [P] [US1] Mount workspace settings and Members billing controls via apps/web/components/time/settings.tsx with validated approver and network choices.
- [ ] T022 [US1] Implement authorized CRUD, source protection, defaults, locked moves, safe activity and newest-first summary using time estimates only in apps/api/plane/time_tracking/entries.py.
- [ ] T023 [US1] Expose item summary and entry CRUD in apps/api/plane/app/views/time_entries.py and apps/api/plane/api/views/time_entries.py including API key identity, pagination, integration origin, disabled detail and drf-spectacular schema.
- [ ] T024 [US1] Serialize start, preview, stop and switch under user lock in apps/api/plane/time_tracking/timer.py. Persist freeze separately, save edited segments atomically, handle oversized segments and redact lost access in apps/api/plane/app/views/time_timer.py.
- [ ] T025 [P] [US1] Mount Time once in apps/web/components/issues/issue-detail/main-content.tsx with summary, avatar history, manual entry, corrections, deletion and permission-aware value slot.
- [ ] T026 [P] [US1] Add assignee timer in apps/web/components/issues/issue-detail/detail-meta-row.tsx and mount apps/web/components/time/header-timer.tsx in workspace header with elapsed code, editable stop, retry, polling, focus refresh and conflict feedback.

## Phase 4: User Story 2 - Complete a week across projects (P1)

**Goal** Deliver FR-008–010. **Independent test** Reopen a row added three ways, import a private reference without disclosure, change 30 timed minutes to totals of 90 then 75 and verify 45 grid minutes. Reject 29 and retain work after unpin.

- [ ] T027 [P] [US2] Cover owner-only week, search, row, import and cell contracts including concurrent revisions and inaccessible rows in apps/api/plane/tests/contract/test_time_tracking_weeks.py.
- [ ] T028 [P] [US2] Implement all four 30-day search signals and reference metadata endpoints in apps/api/plane/app/views/time_items.py using the shared resolver.
- [ ] T029 [US2] Build local seven-day projection, last-open tracking, pin union, source totals, filtered history and locked grid delta commands in apps/api/plane/time_tracking/weeks.py.
- [ ] T030 [US2] Expose week PUT, row add/remove, cell PUT and multipart import with per-row validation, deduplication and generic failures in apps/api/plane/app/views/time_weeks.py.
- [ ] T031 [US2] Register Time sidebar and default My timesheet in apps/web/components/sidebar/sidebar-navigation.tsx and apps/web/app/routes/core.ts. Render local week navigation, totals, activity and revision-aware editing in apps/web/app/(all)/[workspaceSlug]/time/page.tsx.
- [ ] T032 [US2] Connect search, paste, persistent pins, unpin and CSV feedback to the grid in apps/web/components/time/week-rows.tsx.

## Phase 5: User Story 3 - Review and lock a week (P1)

**Goal** Deliver FR-011–015. **Independent test** Submit 6h/4h, move 3h, verify original routing and stale refusal, reject and resubmit to the second lead. In a mixed 15-week batch lock each eligible week once.

- [ ] T033 [P] [US3] Cover preview, empty/tied routing, notifications, comments, restricted queue, revocation, decisions and reopen in apps/api/plane/tests/contract/test_time_tracking_review.py.
- [ ] T034 [P] [US3] Race moves, deletions and corrections against single and bulk approvals on independent connections in apps/api/plane/tests/contract/test_time_tracking_locks.py.
- [ ] T035 [US3] Implement preview, owner submission, ranking and fallback snapshots in apps/api/plane/time_tracking/routing.py and post-commit email and in-app delivery in apps/api/plane/bgtasks/time_review.py.
- [ ] T036 [US3] Guard item, project, workspace, membership and user destruction including cascades, bulk operations and archive cleanup through apps/api/plane/time_tracking/deletion.py and apps/api/plane/db/models/__init__.py. Serialize with writes and link authorized users to protected history.
- [ ] T037 [US3] Implement limited queue projection, active reviewer checks, comments, reasoned rejection, locked revision plus digest approval and admin reopening retaining audit and assignment in apps/api/plane/time_tracking/review.py.
- [ ] T038 [US3] Wire week preview, submission, queue and decision routes with independent bulk transactions and per-selection explanations in apps/api/plane/app/views/time_review.py and apps/api/plane/app/views/time_weeks.py.
- [ ] T039 [P] [US3] Integrate routing explanation, submit, correction history, rejection reason, resubmission and lock state into apps/web/app/(all)/[workspaceSlug]/time/page.tsx.
- [ ] T040 [P] [US3] Register Approvals in apps/web/app/routes/core.ts and implement grouped cards, billable totals, comments, decisions, batch refresh, failures and admin reopen from approved history in apps/web/components/time/approvals.tsx.

## Phase 6: User Story 6 - Close the month (P1)

**Goal** Deliver FR-020–021 and FR-024–025, completing sent-file protection in FR-015. **Independent test** Two approved billable hours plus one approved nonbillable contractor hour yield two billing and three payout hours. Exclude four submitted hours. Race send and reopen, then verify immutable bytes and whole-week protection across months.

- [ ] T041 [P] [US6] Cover rate CRUD, job creation/status, email downloads, revocation, send conflicts and concurrent reopening in apps/api/plane/tests/contract/test_time_tracking_exports.py.
- [ ] T042 [P] [US6] Reconcile standard, Xero and payout fixtures across dates, currencies, missing rates and spreadsheet-sensitive text in apps/api/plane/tests/unit/test_time_tracking_finance.py.
- [ ] T043 [US6] Define indexed rate cards in apps/api/plane/db/models/time_rates.py per data-model.md PersonRate.workspace, PersonRate.person, PersonRate.effective_date, PersonRate.currency, PersonRate.bill, PersonRate.cost, PersonRate.contractor, BillOverride.workspace, BillOverride.project, BillOverride.person, BillOverride.effective_date, BillOverride.currency and BillOverride.bill.
- [ ] T044 [US6] Define indexed snapshots in apps/api/plane/db/models/time_export.py per data-model.md Export.workspace, Export.requester, Export.kind, Export.calendar_month, Export.scope, Export.currency, Export.generation_time, Export.state, Export.private_object_key, Export.checksum, Export.sent_actor, Export.sent_time, ExportLine.entry_id, ExportLine.sheet_id, ExportLine.approval_version, ExportLine.date, ExportLine.person, ExportLine.issue, ExportLine.description, ExportLine.minutes, ExportLine.eligibility, ExportLine.applied_rates and ExportLine.amounts. Generate both migrations per T011.
- [ ] T045 [US6] Implement mutex-protected finance CRUD and independent as-of lookups, contractor status, rounded amounts, missing flags and currency isolation in apps/api/plane/time_tracking/rates.py. Expose rates in apps/api/plane/app/views/time_rates.py and authorized item values in apps/api/plane/time_tracking/entries.py.
- [ ] T046 [US6] Capture live approved local-month lines by scope and currency under mutex in apps/api/plane/time_tracking/settlement.py. Compare complete ordered membership and inputs at publish and send, invalidate unsent files on reopen and permanently veto reopening sent sheets in apps/api/plane/time_tracking/review.py.
- [ ] T047 [US6] Render formula-safe UTF-8 standard billing, validated configurable Xero invoice and grouped contractor payout CSV per contracts/time.md in apps/api/plane/time_tracking/csv.py. Block missing prices and incompatible rounding.
- [ ] T048 [US6] Queue per-currency tasks, reauthorize workers, render outside locks, publish private checksummed bytes and email authenticated links in apps/api/plane/bgtasks/time_exports.py. Expose generation, status, protected streaming and sent actions in apps/api/plane/app/views/time_exports.py.
- [ ] T049 [US6] Mount Billing rates, contractor designation, overrides, Xero profile, month/scope selection, status, download and stale/sent controls in apps/web/components/time/finance.tsx and apps/web/app/routes/core.ts.

## Phase 7: User Story 4 - Turn meetings into entries (P2)

**Goal** Deliver FR-016–019. **Independent test** Sync a recurring workshop twice, convert twice and see one contribution with free and all-day events absent. Distinguish login and expired failures, recover manually and disconnect while retaining work.

- [ ] T050 [P] [US4] Cover owner CRUD, throttling, disabled policy, health, suggestion visibility, conversion retries and disconnect races in apps/api/plane/tests/contract/test_time_tracking_calendar.py.
- [ ] T051 [P] [US4] Exercise all six provider fixtures, recurrence exceptions, cancellations, network limits, secret redaction and pause recovery in apps/api/plane/tests/unit/test_time_tracking_calendar.py.
- [ ] T052 [US4] Define calendar models in apps/api/plane/db/models/time_calendar.py per data-model.md Feed.workspace, Feed.owner, Feed.ciphertext, Feed.display_host, Feed.generation, Feed.last_manual_attempt, Feed.last_success, Feed.consecutive_failures, Feed.paused, Feed.safe_diagnostic, Suggestion.feed, Suggestion.UID, Suggestion.original_recurrence_id, Suggestion.title, Suggestion.start, Suggestion.end, Suggestion.candidate_ids and Suggestion.conversion_marker. Repeat T011.
- [ ] T053 [US4] Implement fail-closed Fernet storage, host-only responses, generation invalidation and disconnect erasure retaining opaque deduplication keys in apps/api/plane/time_tracking/feeds.py.
- [ ] T054 [P] [US4] Build calendar-only HTTPS transport in apps/api/plane/time_tracking/calendar_fetch.py with every-hop DNS validation, connection pinning, TLS verification, deployment-bounded exceptions, provider exclusions, plan limits and allowlisted diagnostics.
- [ ] T055 [US4] Schedule coalesced 15-minute jobs for recent openers in apps/api/plane/celery.py and apps/api/plane/bgtasks/time_calendar.py. Enforce manual cooldown, enabled checks, bounded CPU/memory/occurrences, generation checks, ten-failure pause, owner alert and recovery.
- [ ] T056 [US4] Expand busy timed occurrences for both local weeks, match visible identifiers, upsert and prune only after complete sync in apps/api/plane/time_tracking/occurrences.py. Lock and revalidate conversions, atomically link segments and retain markers after deletion.
- [ ] T057 [US4] Expose owner calendar, manual sync, suggestions and conversion routes in apps/api/plane/app/views/time_calendar.py and integrate private health, retry, disconnect, grey chips, one-click and chooser flows in apps/web/components/time/calendar.tsx.

## Phase 8: User Story 5 - Review hours and profitability (P2)

**Goal** Deliver FR-022–023 with FR-020–021. **Independent test** Warm one saved link as finance, then open as two differently scoped leads and a guest. Check choices, totals and revocation. At 100 bill and 40 cost verify 200 value, 120 cost and 80 margin for two billable hours out of three.

- [ ] T058 [P] [US5] Cover run, save, list and shared definition contracts, label overlap, hidden filters, equivalent snapshots and permission changes in apps/api/plane/tests/contract/test_time_tracking_reports.py.
- [ ] T059 [P] [US5] Verify client serialization, optional money and scope changes in packages/services/src/time.service.test.ts.
- [ ] T060 [US5] Persist definitions in apps/api/plane/db/models/time_report.py per data-model.md SavedReport.workspace, SavedReport.owner, SavedReport.name, SavedReport.grouping, SavedReport.range and SavedReport.filters. Repeat T011.
- [ ] T061 [US5] Implement scoped PostgreSQL presets, inclusive ranges, all contract filters and groupings, unassigned buckets, distinct totals, utilization and currency breakdowns in apps/api/plane/time_tracking/reports.py. Keep inaccessible restrictions empty.
- [ ] T062 [US5] Reauthorize before Redis lookup in apps/api/plane/time_tracking/report_cache.py. Key by normalized definition, workspace, visible projects, item restrictions, finance and policy version. Add single-flight fills, snapshot-based expiry and Monday prewarming in apps/api/plane/bgtasks/time_reports.py registered with apps/api/plane/celery.py.
- [ ] T063 [US5] Expose run, save, list and shared read routes with scoped definitions, choices, as-of and totals in apps/api/plane/app/views/time_reports.py.
- [ ] T064 [US5] Register report routes in apps/web/app/routes/core.ts and integrate presets, custom controls, conditional columns, missing values, save and copy link in apps/web/components/time/reports.tsx with saved navigation in apps/web/components/sidebar/sidebar-navigation.tsx.

## Phase 9: Polish & cross-cutting concerns

- [ ] T065 [P] Implement FR-026 counters and submission-cycle metrics in apps/api/plane/time_tracking/metrics.py and chip impressions, route-to-render and authorized reuse measurements in apps/web/store/time-metrics.ts. Emit bounded categories only.
- [ ] T066 [P] Localize all web and admin strings from packages/i18n/src/locales/en/common.json across matching locale namespaces using the repository translation workflow and run pnpm --filter=@plane/i18n sync:check.
- [ ] T067 Run the two-million-entry, 60-lead cold and Monday workload from specs/001-time-tracking/quickstart.md using apps/api/plane/tests/time_tracking_load.py. Inspect indexed plans and verify SC-003, snapshot equality and maximum lag.
- [ ] T068 Run Docker pytest, service Vitest, formatting, pnpm check and both deployment walkthroughs in specs/001-time-tracking/quickstart.md. Record SC-001–006 evidence including pilot thresholds, receiving-team Xero reconciliation and rollback preserving history and sent locks before the applicable release gates.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US6 → US5. US4 branches from US2 and joins the other stories at polish. US6 supplies shared pricing before P2 reporting. US5 can start after T045 and US3 with seeded approvals. US3 can run against an empty export history until T046. Serialize migrations and shared route, Beat and barrel edits.

## Parallel examples by story

| Story | Independent work once prerequisites are ready |
|---|---|
| US1 | T017 and T018, then T020 and T021 after settings, T025 and T026 after endpoints |
| US2 | T027 and T028 against the shared resolver |
| US3 | T033 and T034, then T039 and T040 after T038 |
| US6 | T041 and T042 against contract fixtures |
| US4 | T050 and T051, then T054 alongside T053 |
| US5 | T058 and T059 against shared response examples |

## Implementation strategy

Deliver through T026 as the capture MVP behind instance and project gates. Run each story's checks against isolated fixtures before enabling its surfaces. Add weekly entry and review next, then reconcile approved work before enabling settlement. Deliver calendar and reporting independently after their prerequisites. Use the plan's Cloud beta and dual GA checkpoints for pilot evidence. On rollback disable new capture and jobs while retaining the additive schema.
