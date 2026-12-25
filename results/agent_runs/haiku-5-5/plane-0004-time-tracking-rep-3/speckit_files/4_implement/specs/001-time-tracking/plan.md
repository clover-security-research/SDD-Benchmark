# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` (intended name; no branch was created by this step, and the checkout is detached at `18bdefae3`) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

**Note**: This plan was produced by `/speckit-plan` without a human in the loop. Every choice that a reviewer would normally be asked about is listed in [Decisions Recorded](#decisions-recorded) with its reasoning. Items marked **REVIEW** need a product or security owner to confirm before tasks are cut.

## Summary

Build time tracking on top of the existing per-project switch (`Project.is_time_tracking_enabled`, already in the schema since migration 0070). The feature adds:

1. **Worklogs**: a `TimeEntry` on a work item, created by a server-held running timer (one per person, stoppable from any device) or by hand. Entries are valued and locked by their week.
2. **Timesheets**: one `Timesheet` per person per ISO week (Monday, in the person's `user_timezone`), a grid of `TimesheetRow`s (work items) by day, and a week state machine draft → submitted → approved (reject returns to draft).
3. **Calendar suggestions**: a read-only ICS feed per person and workspace, read by a Celery task through the existing SSRF-safe fetch helper, producing `CalendarSuggestion`s that convert into entries.
4. **Rates, reports and exports**: a rate card visible only to billing managers and workspace admins; built-in and saved reports over the same aggregates; billing and payout exports produced asynchronously and mailed as a link.

Everything is delivered in the existing Django/DRF backend (`apps/api`) and the existing React Router + MobX frontend (`apps/web`). The public API (`apps/api/plane/api`) exposes the same service layer so external timers work with the same rules (FR-006).

The design centres on one rule: **all money and lock decisions are made server-side in one service layer**. Views and serializers never compute or reveal a rate; every write path (in-app, public API, timer stop, calendar conversion, CSV import) calls the same `assert_week_editable` and `value_entry` functions.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript 5.x in strict mode (`apps/web`, `packages/*`)

**Primary Dependencies**:
- Backend: Django 5.2.17, Django REST Framework 3.18.3, Celery 5.5.3 with django_celery_beat, django-redis 7.0.0 (cache), channels 4.3.2 (existing real-time updates, not used by this feature in v1), cryptography 50.0.0 (Fernet via `plane/license/utils/encryption.py`), boto3 (storage), requests (via `plane/utils/url_security.py`)
- New backend dependency: an ICS parser (`icalendar`), plus `recurring-ical-events` if RRULE expansion is not covered by `icalendar`. Added with `uv add ...` and pinned in `uv.lock`; exact versions are chosen at implementation time (see R-4).
- Frontend: React Router (Vite), MobX stores, `@makeplane/propel` primitives, `@plane/blocks` for shared composites, `@plane/i18n`

**Storage**: PostgreSQL (primary, new tables in the `db` app), Redis (report figure reuse cache, 10-minute TTL; running-timer lock keys), S3-compatible storage for export files (existing `upload_to_s3` pattern)

**Testing**:
- Backend: pytest + pytest-django (`plane.settings.test`, `--nomigrations`), markers `unit`, `contract`, `smoke`; run via `docker-compose-test.yml` (`apps/api/tests/RUNNING_TESTS.md`)
- Frontend: the package's existing test runner (Vitest where present); lint/type checks via `pnpm check`

**Target Platform**: Linux containers (cloud and self-managed; FR-060). Browsers: the existing web app's support matrix.

**Project Type**: web application (Django API + React SPA) inside a pnpm/turborepo monorepo

**Performance Goals**:
- SC-001: timed or manual entry visible within 10 seconds of starting from the work item, timesheet or suggestion (UI flow budget, mostly client-side; the write endpoint itself targets p95 < 300 ms)
- FR-049/SC-008: built-in and saved reports render within 1.5 s for 95% of openings at up to 2 million entries; the figure cache (10-minute reuse) is the main lever
- Timer start/stop: p95 < 300 ms

**Constraints**:
- Approved weeks are immutable except through an admin reopen (FR-036, FR-037; SC-005)
- No rate, cost, value or margin may leave the server for viewers who are not billing managers or workspace admins (FR-043, SC-007); enforced in serializers and tested by response-shape contract tests
- Calendar fetching must refuse private hosts unless listed by the workspace (FR-026); redirects capped at 5 hops, 20 s, 5 MB
- The feed address is stored encrypted and never returned in full (FR-020)
- Behaviour identical on cloud and self-managed (FR-060): no cloud-only services

**Scale/Scope**: up to 2 million `TimeEntry` rows per workspace (SC-008 target); tens of thousands of weekly timesheets per large workspace; one calendar feed per person per workspace

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]` are present, no version, no ratification date). **No constitution principles are defined, so there are no constitutional gates to evaluate and nothing to violate.** This is recorded as a finding, not a pass.

In its place, the gates below come from `AGENTS.md`, which the repository treats as binding, and they are evaluated as the plan's gates:

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Every feature has unit tests (AGENTS.md, Testing) | PASS (planned) | Unit tests for service-layer modules; contract tests per endpoint group; frontend tests for stores and money-hiding helpers |
| Use existing test framework per package (AGENTS.md) | PASS | pytest in `apps/api`; the frontend package's own runner |
| Migrations generated with `makemigrations`; lockfile committed; never hand-edited (AGENTS.md, Migrations) | PASS (planned) | One migration `0126_*` for the `db` app; `migrations_lockfile.txt` regenerated by the command |
| Backend dependencies via uv; `uv.lock` committed; `uv` version unchanged (AGENTS.md, uv) | PASS (planned) | `uv add` for the ICS parser; no uv version bump |
| New `.py`, `.ts`, `.tsx` files carry `COPYRIGHT.txt` header (AGENTS.md, Pull requests; COPYRIGHT_CHECK.md) | PASS (planned) | Header added to every new source file |
| Locale strings in `packages/i18n` for every locale; `pnpm --filter=@plane/i18n sync:check` (AGENTS.md, Translations) | PASS (planned) | English keys first; other locales via the `translate` skill |
| Primitives from `@makeplane/propel`; composites in `@plane/blocks` (AGENTS.md, Components) | PASS (planned) | See Project Structure |
| MobX stores in `apps/web/store`; cross-app stores in `packages/shared-state` (AGENTS.md, State) | PASS (planned) | Feature stores under `apps/web/store/time-tracking/` |
| Strict TypeScript; typed Python (AGENTS.md, Code Style) | PASS (planned) | |
| Error handling with typed errors and logging (AGENTS.md, Code Style) | PASS (planned) | Service errors are typed exceptions; `log_exception` on fetch and export failures |
| Spec-level rule: no rate/value leakage (spec FR-043) | PASS (planned) | Serializer field gating + contract tests on every endpoint |

**Result**: no gate fails. Post-design re-check (below) is also a PASS.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output: decisions R-1..R-n
├── data-model.md                 # Phase 1 output: entities, fields, rules, state machines
├── quickstart.md                 # Phase 1 output: runnable validation guide
├── contracts/                    # Phase 1 output: interface contracts
│   ├── worklogs-and-timer.md     # Timer, time entries, Time tab, public API parity
│   ├── timesheets-and-approval.md# Weekly grid, rows, submit/approve/reject/reopen
│   ├── calendar.md               # Feed connect/sync/disconnect, suggestions
│   ├── rates-reports-exports.md  # Rate card, reports, exports, settings
│   └── errors-and-visibility.md  # Shared error shapes and the money-visibility rule
├── checklists/
│   └── requirements.md           # Spec quality checklist (from /speckit-specify)
└── tasks.md                      # Phase 2 output (/speckit-tasks) — NOT created here
```

### Source Code (repository root)

Backend (`apps/api`):

```text
apps/api/
├── plane/db/models/time_tracking.py          # NEW: TimeEntry, RunningTimer, Timesheet, TimesheetRow,
│                                             #      TimesheetActivity, CalendarFeed, CalendarSuggestion,
│                                             #      RateCard (default and per-project overrides),
│                                             #      BillingManagerGrant, TimeReport, TimeExport,
│                                             #      TimeExportWeek, WorkspaceTimeTrackingSettings
├── plane/db/models/__init__.py               # EDIT: export the new models
├── plane/db/models/project.py                # EDIT: add client_name, billable_by_default to Project
├── plane/db/migrations/0126_time_tracking.py # NEW (generated): tables, constraints, indexes
├── migrations_lockfile.txt                   # EDIT (generated by makemigrations; never by hand)
├── plane/utils/time_tracking/                # NEW service layer (no HTTP here)
│   ├── __init__.py
│   ├── durations.py        # parse "1h 30m" / "1.5" / "90m"; bounds 1..1440; rounding
│   ├── weeks.py            # ISO week (Monday) in user_timezone; week_for(entry_date, user)
│   ├── permissions.py      # can_log_time, can_edit_entry, is_billing_manager, is_rate_viewer
│   ├── locking.py          # assert_week_editable(entry|week) — single lock gate for all writes
│   ├── timer.py            # start/stop/atomic "first stop wins"
│   ├── entries.py          # create/update/delete entries; activity recording
│   ├── timesheets.py       # get_or_create week; cell save; row add (identifier/link/ID resolver)
│   ├── approval.py         # approver routing (FR-029), submit, approve, reject, reopen
│   ├── rates.py            # rate lookup by effective date; value_entry; cost_entry
│   ├── visibility.py       # strip money fields from any payload for non-rate viewers
│   ├── calendar/
│   │   ├── feed.py         # connect/disconnect; encrypt address; host extraction
│   │   ├── fetch.py        # read via url_security.pinned_fetch_following_redirects + read_capped_body
│   │   ├── ics.py          # parse VEVENT; drop all-day and TRANSP:TRANSPARENT; occurrence ids
│   │   └── suggestions.py  # build suggestions for current + previous week; work-item pre-fill
│   ├── reports.py          # aggregates; project scoping; figure cache (10 min)
│   └── exports.py          # billing CSV / Xero CSV / payout CSV per currency
├── plane/utils/url_security.py               # EXISTING (reused, not changed)
├── plane/license/utils/encryption.py         # EXISTING (reused via a strict wrapper, see R-6)
├── plane/app/views/time_tracking/            # NEW: timer.py, entry.py, timesheet.py, approval.py,
│                                             #      calendar.py, rate.py, report.py, export.py, settings.py
├── plane/app/serializers/time_tracking.py    # NEW: viewer-aware serializers (money fields gated)
├── plane/app/urls/time_tracking.py           # NEW: registered from plane/app/urls/__init__.py
├── plane/api/views/time_tracking.py          # NEW: public API parity (entries, timer, timesheet rows)
├── plane/api/serializers/time_tracking.py    # NEW
├── plane/api/urls/time_tracking.py           # NEW: registered from plane/api/urls
├── plane/app/views/issue/base.py             # EDIT: refuse delete when approved time exists (FR-038)
├── plane/bgtasks/time_tracking_calendar_task.py  # NEW: scheduled feed reads, failure counting, notices
├── plane/bgtasks/time_tracking_export_task.py    # NEW: background export, storage upload, email link
├── plane/celery.py                           # EDIT: beat entries (15-minute feed poll; expiry sweep)
├── plane/utils/openapi/                      # EDIT: schema entries for the public endpoints
├── plane/tests/unit/time_tracking/           # NEW: service-layer unit tests
└── plane/tests/contract/app/test_time_tracking_*.py   # NEW: app API contract + visibility tests
    plane/tests/contract/api/test_time_tracking_*.py   # NEW: public API parity tests
```

Frontend (`apps/web`, `packages/*`):

```text
apps/web/
├── app/(all)/[workspaceSlug]/...             # NEW routes: timesheet, approvals, reports, rate card,
│                                             #      time settings (follow existing route modules;
│                                             #      exact file names set in tasks)
├── store/time-tracking/                      # NEW MobX stores (AGENTS.md: feature stores live in apps/web/store)
│   ├── timer.store.ts                        #   running timer, polled + on-focus refresh
│   ├── timesheet.store.ts                    #   week grid, cell saves, row add
│   ├── approval.store.ts
│   ├── calendar.store.ts
│   ├── rate-card.store.ts                    #   only mounted for billing managers / admins
│   └── report.store.ts
├── components/time-tracking/                 # NEW feature components (Plane-specific)
│   ├── header-timer/                         #   workspace header timer chip
│   ├── work-item-time-tab/                   #   Time tab, log-time form, totals bar
│   ├── timesheet-grid/
│   ├── approvals/
│   ├── calendar-panel/
│   ├── rate-card/
│   └── reports/
└── helpers/time-tracking/                    # money-visibility gating helper for UI (display only)

packages/types/src/time-tracking/             # NEW shared TS types (entries, weeks, reports, exports)
packages/constants/src/time-tracking.ts       # NEW: rounding options, source enum, status enum
packages/i18n/src/locales/<lang>/time-tracking.json   # NEW namespace; en first, all locales in sync
packages/blocks/src/time-tracking/...         # ONLY composites reused across apps (subpath imports)
```

**Structure Decision**: Web application, same shape as the rest of the repo. Business rules live in `plane/utils/time_tracking` (a plain service layer) so the in-app views and the public API both call it and cannot drift. Views and serializers stay thin and are the only place that decides which fields a viewer may see. Frontend state lives in `apps/web/store/time-tracking`, not in components, following AGENTS.md. Nothing is added to `packages/shared-state` because only the web app consumes these stores in v1.

## Decisions Recorded

The skill asked for choices to be recorded where they are made. Each one below is also in `research.md` with alternatives considered.

| ID | Decision | Why (short) | Review |
|---|---|---|---|
| D-1 | Build on `Project.is_time_tracking_enabled`; no new project toggle | Already in schema and UI; spec says the switch exists | — |
| D-2 | Server-held running timer, one `RunningTimer` row per user (unique constraint) | FR-002 and US5 cross-device requirement; "first stop wins" via `select_for_update` | — |
| D-3 | Week = ISO week, Monday, in `user_timezone`; `Timesheet` row created on first open or first entry | Spec assumption; `user_timezone` already exists on `User` | — |
| D-4 | Single `assert_week_editable` gate used by every write path | FR-036 and SC-005 must hold for API, timer, calendar and CSV alike | — |
| D-5 | Money visibility enforced in serializers plus a central `visibility.py`; contract tests assert the absence of money keys for members | FR-043, SC-007 | — |
| D-6 | Billing-manager flag is its own table, `BillingManagerGrant`, not a column on `WorkspaceMember` | Keeps the core membership table untouched; grants are per person and removable (FR-054) | — |
| D-7 | Workspace settings in one `WorkspaceTimeTrackingSettings` row per workspace | Avoids widening `Workspace` JSON; typed rounding and approver FK | — |
| D-8 | Project client name and billable-by-default are columns on `Project` | Spec "Member Flags" section; 1:1 with project, read everywhere | — |
| D-9 | Calendar fetch reuses `pinned_fetch_following_redirects` + `read_capped_body`; workspace calendar servers become `allowed_hosts`/`allowed_ips` | Existing SSRF defence with DNS-rebinding protection, redirect re-validation and size cap | — |
| D-10 | ICS parsing adds an `icalendar`-based dependency (plus RRULE expansion if needed) via `uv add` | No ICS parser in `uv.lock` today; hand-parsing RRULE is error-prone | Confirm dependency acceptance |
| D-11 | Feed address encrypted with Fernet via a strict wrapper that raises on failure | Existing `encrypt_data` returns `""` on failure, which would silently drop the feed address | — |
| D-12 | Figures cache key includes the viewer's scope (rate-viewer flag and sorted project-id set), not the user id | Gives identical figures to all viewers with the same scope (SC-009) while keeping FR-046 project scoping | — |
| D-13 | Reports read `TimeEntry` aggregates with a composite index on (workspace, date, approval status); no materialised views in v1 | Keeps the write path simple; meets SC-008 only if measured (quickstart perf step) | Load test result may force a rollup |
| D-14 | Exports: background Celery task, CSV files, one file per currency for payouts, file delivered by emailed link using the existing `ExporterHistory`-style pattern | Spec FR-052/FR-053; reuses existing S3 upload and email tasks | — |
| D-15 | Approver notification and feed-paused notice use the existing `Notification` model plus email tasks | Reuses existing channels; no new notification system | — |
| D-16 | Instance flag: env-driven `TIME_TRACKING_ENABLED` in `plane/utils/instance_config_variables/core.py`, default **off** in this 1.5.0 codebase and on by default from 1.14 as spec FR-057 says | Spec ties the default to 1.14; this repo is 1.5.0, so the default is set so that behaviour is off now | **REVIEW**: confirm the default-off reading, or flip to on |
| D-17 | Plan gating (Pro/One plan) is **not** added | Spec does not mention plans; `packages/constants/src/subscription.ts` lists time tracking as a paid feature in marketing copy only | **REVIEW**: product to confirm whether enforcement is wanted |
| D-18 | The existing `WORKLOG` activity type in `packages/types` has no backend producer; the feature records its activity as `IssueActivity` rows with `field="time_entry"` and leaves `WORKLOG` alone | Avoids overloading an unused type; keeps work-item activity in one table | — |
| D-19 | Public API: the same service layer and serializers, exposed under `apps/api/plane/api`, with the existing API-token authentication | FR-006 and SC-012 | — |
| D-20 | Week and feed polling run under Celery beat; "recently opened" is tracked via `Timesheet.last_opened_at` | Reuses existing beat setup in `plane/celery.py`; avoids per-request writes beyond one timestamp | — |

## Follow-up: D-13 load test result (T153)

Measured with `apps/api/plane/tests/perf/seed_time_tracking.py` on a disposable database with 2,000,000 `TimeEntry` rows across 40 members, 5 projects and 104 weeks. The timed call is the report service (`run_report`) with the report cache cleared before each of 40 openings, so every figure is cold. HTTP overhead is not included.

| Entries | Openings | p50 | p95 | max |
|---|---|---|---|---|
| 50,000 | 40 | 0.282 s | 0.330 s | 0.389 s |
| 2,000,000 | 40 | 2.677 s | 3.581 s | 4.906 s |

The p95 at 2 million rows is above the 1.5 s target in FR-049 and SC-008. As D-13 allows, the rollup option is recorded here as a follow-up and was **not** implemented in this change. The follow-up is a daily per-(workspace, user, project, issue, billable, approval status) rollup table, refreshed on write, or a composite-index review of the report query. It should be decided and measured again before release.

## Phase 0 and Phase 1 Summary

- **Phase 0 (research.md)**: resolves every open technical choice above (R-1 to R-14). No `NEEDS CLARIFICATION` marker remains; the only unresolved items are the two **REVIEW** flags (D-16, D-17) and the load-test threshold in D-13, which are recorded as decisions with a stated default.
- **Phase 1 (data-model.md, contracts/, quickstart.md)**: entities, invariants and state machines; the HTTP contracts for the in-app and public surfaces; runnable validation steps.

## Post-Design Constitution Re-check

Still no constitution. The AGENTS.md gates were re-checked against the design:

- Migrations: one `0126` migration plus `migrations_lockfile.txt` regenerated by the command; PASS.
- Money visibility: every endpoint in `contracts/` declares its money fields and the viewers who receive them; PASS.
- Lock gate: every write path listed in `contracts/` calls `assert_week_editable`; PASS.
- Dependencies: one new backend dependency (D-10), flagged for acceptance; PASS with REVIEW.

## Complexity Tracking

> No constitution violations to justify. The table records the complexity that the spec itself requires and why a simpler option was rejected.

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate `RunningTimer` table | One running timer per person across browsers (FR-002, US5) | Storing a flag on `TimeEntry` makes "one per person" hard to enforce atomically and mixes draft and saved time |
| `TimesheetRow` separate from `TimeEntry` | Rows persist with zero hours (FR-014) and carry display order | Deriving rows from entries cannot keep an empty row |
| Viewer-scoped report cache key (D-12) | Identical figures for the same viewer scope within 10 minutes (SC-009) without leaking money to members | A per-user key would not share figures across the 60 viewers in SC-009; a global key would leak money |
| Calendar fetch through `pinned_fetch_following_redirects` (D-9) rather than plain `requests.get` | Spec demands redirect re-validation, DNS-rebinding protection, private-host rules and a size cap (FR-026) | A plain `requests.get` would fail FR-026 and would need the same guards rebuilt |
