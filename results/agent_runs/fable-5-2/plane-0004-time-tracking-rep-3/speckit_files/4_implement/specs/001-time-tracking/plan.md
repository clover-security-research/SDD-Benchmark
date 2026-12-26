# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Put real behaviour behind the existing per-project "Time tracking" switch: time entries on work items (timer, manual, grid, calendar, public API), one weekly timesheet per person, submit/approve with locked approved weeks, a private rate card, access-scoped reports, and billing/payout exports built from approved time only.

Technical approach, in the repository's existing stack (Django REST API + Celery + PostgreSQL + Redis; React web and admin apps with MobX):

- **One write path.** Every entry change goes through one service that locks the person's week row, so approval and entry changes exclude each other and nothing reaches an approved week unseen (research R-02, R-07).
- **One resolver** decides which work item a reference means and whether the person may log time on it; every failure is the same "not found" (R-03).
- **Money is opt-in on the server.** Rates and derived figures exist only in dedicated serializers built after a per-request entitlement check; the billing-manager flag is its own table (R-08).
- **Reports are cached per access, not per report or per user** (R-09). **Exports** have their own records, an authenticated download and a sent/reopen interlock (R-10).
- **Calendar reads reuse the repository's SSRF-safe client**, extended so loopback and link-local stay blocked even for listed servers; the list of on-network servers is instance configuration (R-11 to R-13).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript, strict mode (`apps/web`, `apps/admin`, `packages/*`)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with django-celery-beat, django-redis, `requests` through `plane/utils/url_security.py`, `cryptography` (Fernet, via `plane/license/utils/encryption.py`), boto3 (object storage), drf-spectacular (public API docs); React 19, react-router, MobX, SWR, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`. **New**: `icalendar` (ICS parsing; exact version pinned by `uv add`, both `pyproject.toml` and `uv.lock` committed)

**Storage**: PostgreSQL (new tables in the `db` app, one migration, lockfile regenerated); Redis (report cache, single-flight locks, one-per-minute sync limit); S3-compatible object storage (export files)

**Testing**: pytest in the Docker test stack (`docker-compose-test.yml`; markers `unit`, `contract`), factories in `apps/api/plane/tests/factories.py`; vitest for shared TypeScript helpers (added to `packages/utils` following `packages/services`); `pnpm check` (format, lint, types); `pnpm --filter=@plane/i18n sync:check`

**Target Platform**: Linux containers (API, worker, beat) for Cloud and self-managed; modern browsers

**Project Type**: Web application — monorepo with a Django API and React apps

**Performance Goals**: Built-in and saved reports open in under 1.5 s for 95% of openings at up to 2 million entries per workspace, including 60 simultaneous openings (FR-040, SC-007); logging time takes one request (SC-001)

**Constraints**: Approval and entry writes mutually exclusive (FR-026); rates and derived figures absent — not hidden — for non-entitled callers (FR-034); one indistinguishable "not found" for unresolvable work-item references (FR-014); calendar reads never reach a non-public address that the instance admin has not listed, and never loopback/link-local (FR-047); feed read limits 20 s / 5 MB / 2,000 events / 5 redirects; report results reused only between identical access, at most 10 minutes old (FR-038); identical behaviour on Cloud and self-managed (SC-014)

**Scale/Scope**: Up to 2 million entries per workspace; 8 user stories, 55 functional requirements; 15 new tables, 2 new columns on `Project`, 2 instance configuration keys; about 50 web-app routes and 7 public routes; 5 web screens (Time tab, timesheet, approvals, reports, exports), 3 settings pages, 1 admin page; a `time-tracking` string namespace in every locale

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. Nobody was available to ratify one, and writing a constitution is a separate Spec Kit step. The gates below are therefore taken from the repository's binding instructions in `AGENTS.md`. **Recorded decision**: run `/speckit-constitution` before or alongside implementation if the team wants principles beyond these.

| # | Gate (source: `AGENTS.md`) | Before research | After design |
|---|---|---|---|
| G1 | Use the existing languages, frameworks and layout; internal packages via `workspace:*`, external via `catalog:` | Pass | Pass — no new app, service or framework; see Project Structure |
| G2 | TypeScript strict, oxfmt, OxLint; camelCase / PascalCase | Pass | Pass — `pnpm check` is in the quickstart |
| G3 | MobX stores in each app's `store/`; primitives from `@makeplane/propel`, composites from `@plane/blocks` | Pass | Pass — R-19 |
| G4 | All features require unit tests, using the existing framework per package | Pass | Pass with one addition: vitest is added to `packages/utils` because `apps/web` has no unit-test runner (see Complexity Tracking) |
| G5 | Backend dependencies through uv, pinned, lock committed | Pass | Pass — one dependency (`icalendar`) |
| G6 | Migrations generated with `makemigrations`, lockfile committed, never hand-edited | Pass | Pass — one migration in `db` |
| G7 | Backend tests run in the Docker test stack and follow `TESTING_GUIDE.md` | Pass | Pass |
| G8 | `en` is the source of truth for strings; every locale has the same keys; `translate` skill; `sync:check` | Pass | Pass — new namespace added to all locales |
| G9 | PRs against `preview`; copyright header on new `.py`, `.ts`, `.tsx` | Pass | Pass — noted for tasks |
| G10 | try/except with proper error types; errors logged appropriately | Pass | Pass, with a feature rule on top: calendar code logs feed id and host only, never exception text containing the address (R-11) |

No violations requiring justification. Two additions beyond existing patterns are listed in Complexity Tracking for visibility.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # Web-app API (session)
│   ├── public-api.md    # Public API v1 (API key)
│   └── access-matrix.md # Who can do what; one test per cell
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml, uv.lock                  # + icalendar
├── migrations_lockfile.txt                  # rewritten by makemigrations
├── templates/emails/time_tracking/          # submitted, rejected, on-behalf change, feed paused, export ready
└── plane/
    ├── db/
    │   ├── models/time_tracking.py          # new models (data-model.md); exported from models/__init__.py
    │   ├── models/project.py                # + client_name, is_billable_by_default
    │   ├── migrations/0126_time_tracking.py # name assigned by makemigrations
    │   └── management/commands/seed_time_entries.py   # benchmark seeding
    ├── utils/
    │   ├── time_tracking/
    │   │   ├── access.py                    # work-item resolver, loggable queryset, can_view_money, report scope
    │   │   ├── entries.py                   # the single entry write path (week lock, limits, activity)
    │   │   ├── duration.py                  # parsing and rounding
    │   │   ├── weeks.py                     # Monday week arithmetic, "today" per timezone
    │   │   ├── timer.py
    │   │   ├── timesheets.py                # rows, cells, CSV import
    │   │   ├── approval.py                  # routing, eligibility, approve/reject/reopen, deletion guard
    │   │   ├── money.py                     # rate lookup, value/cost/margin
    │   │   ├── reports.py                   # definitions, queries, access-keyed cache
    │   │   ├── exports.py                   # billing, payout, Xero CSV
    │   │   ├── calendar.py                  # fetch policy, ICS parsing, suggestions
    │   │   └── events.py                    # measurement records (allow-listed fields)
    │   ├── url_security.py, ip_address.py   # + deny_networks, per-hop allow-list report (backward compatible)
    │   ├── error_codes.py                   # + time-tracking codes
    │   └── instance_config_variables/core.py # + IS_TIME_TRACKING_ENABLED, CALENDAR_INTERNAL_SERVERS
    ├── app/
    │   ├── permissions/time_tracking.py     # TimeTrackingEnabled, money / reports / approver checks
    │   ├── serializers/time_tracking.py     # hours-only serializers; separate *WithMoney serializers
    │   ├── views/time_tracking/             # entries, timer, timesheet, approval, rates, reports, exports, calendar, settings
    │   ├── urls/time_tracking.py
    │   ├── views/issue/base.py, views/intake/base.py, views/project/base.py   # call the deletion guard
    │   ├── views/workspace/member.py, views/project/member.py                 # cleanup on member removal
    │   └── serializers/project.py           # new project fields, admin-writable only
    ├── api/
    │   ├── views/time_entry.py, serializers/time_entry.py, urls/time_entry.py # public API
    │   └── views/issue.py, views/project.py # call the deletion guard
    ├── bgtasks/
    │   ├── time_calendar_task.py            # 15-minute dispatcher + per-feed read
    │   ├── time_export_task.py              # produce file; daily expiry of files
    │   └── time_notification_task.py        # in-app + email
    ├── celery.py                            # + beat entries
    ├── license/api/views/                   # configuration validation, instance payload flag
    └── tests/
        ├── factories.py                     # + time-tracking factories
        ├── unit/utils/test_time_*.py        # duration, weeks, routing, money, calendar parsing, CSV
        ├── unit/bg_tasks/test_time_*.py     # calendar fetch policy, export task
        ├── contract/app/test_time_*_app.py  # routes and access matrix, concurrency
        └── contract/api/test_time_entries*.py

apps/web/
├── app/routes/core.ts                                        # + time routes
├── app/(all)/[workspaceSlug]/(projects)/time/                # timesheet, approvals, reports, reports/[reportId], exports
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/, billing-rates/
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/   # client name, billable default
├── components/time-tracking/                                 # timer, time tab, grid, calendar panel, approvals, reports, exports, rate card
├── components/issues/issue-detail/                           # Time tab + header timer control
├── components/workspace/sidebar/, workspace-notifications/   # Time navigation, header timer, new notification kinds
├── store/time-tracking/                                      # MobX stores, registered in store/root.store.ts
└── services/time-tracking/

apps/admin/
└── app/(all)/(dashboard)/time-tracking/                      # feature switch, calendar servers on your network

packages/
├── types/src/time-tracking/                 # shared types (money types separate from hours types)
├── constants/src/time-tracking.ts           # sources, statuses, rounding options, error codes
├── utils/src/time-tracking/                 # duration + week helpers, with vitest tests
└── i18n/src/locales/*/time-tracking.json    # all locales
```

**Structure Decision**: The existing monorepo layout is used as is: backend in `apps/api/plane` (models in `db`, domain logic in `utils/time_tracking`, session API in `app`, public API in `api`, background work in `bgtasks`), web UI in `apps/web`, instance settings in `apps/admin`, shared code in `packages/*`. Domain rules sit in `utils/time_tracking` rather than in views so that the web-app API, the public API, Celery tasks and the deletion guard all run the same code.

## Design rules for implementation

These are the parts of the design that tasks and review must hold to. Each follows from a spec requirement; details are in research.md.

1. **Entries are written only by `utils/time_tracking/entries.py`.** No view, task or serializer calls `TimeEntry.objects.create/update/delete` directly. The service takes the week lock, then checks, then writes (R-02). Tests run approve and edit in two real transactions and assert one of them is refused.
2. **Work items are resolved only by `utils/time_tracking/access.py`.** Workspace comes from the URL; unresolvable is one value; no caller turns it into anything but the generic 404 (R-03). The existing issue-detail behaviour (403 for hidden, 404 for missing) is not copied.
3. **Every route checks workspace and ownership for every id it receives** (FR-018). List views start from a queryset already filtered by workspace and by caller entitlement; detail views use `get` on that queryset.
4. **System fields never come from input** (FR-001): rejected at the serializer, set by the service.
5. **Money needs an explicit server-side yes.** Default serializers have no money fields; `*WithMoney` serializers are constructed only behind `can_view_money`, which is evaluated per request (R-08). Notifications, activity, measurement events, webhooks and the public API use the default representation.
6. **Nobody acts on their own week.** The author check comes first in approve and reject, before any role check (FR-023).
7. **Approve carries the revision it was shown** (FR-024); bulk approve is per week (FR-029).
8. **Reports**: access descriptor first, cache key second; `cache_response` is not used (R-09).
9. **Exports**: computed in the task from approved entries and current rates; no stored URLs; download re-checks entitlement; text through `sanitize_csv_value` with all fields quoted (R-10).
10. **Calendar**: address encrypted, never serialized, never in logs or stored error text; reads only through the pinned client with `deny_networks`; allow-list only from instance configuration; no excerpt for on-network reads; titles and excerpts rendered as text (R-11, R-12).
11. **Feature switch** on every view and task via one permission class / one helper (R-13).
12. **Deleting work items or projects** calls the deletion guard in every existing delete route (R-07): web single and bulk delete, intake delete, public API delete, project delete in both APIs.

## Delivery order

Matches the priorities in the spec; each step is usable and testable on its own.

| Step | Contents | Stories |
|---|---|---|
| 1. Foundation | Models and migration; instance switch and permission class; resolver; duration and week helpers; entry service; workspace and project settings fields; error codes; factories | prerequisite for all |
| 2. Worklogs | Time tab routes, timer, public API, work-item activity, on-behalf rules; web Time tab and header timer | US1 |
| 3. Timesheet | Week view, rows, cells, search, CSV import; web grid | US2 |
| 4. Approval | Routing, submit/approve/reject/reopen, activity and comments, notifications, deletion guard; web Approvals | US3 |
| 5. Rates | Billing-manager table and endpoint, rate card and history, money serializers; settings pages | US4 |
| 6. Reports | Definitions, queries, access-keyed cache, saved reports, benchmark; web Reports | US5 |
| 7. Exports | Export records, task, download, mark as sent, reopen interlock; web Exports | US6 |
| 8. Calendar | Client extension, feed storage, read task and schedule, suggestions, conversion; calendar panel; admin page for the server list | US7 |
| 9. Rollout | Workspace settings page, admin switch page, measurement events, strings in all locales | US8 |

## Risks to watch

| Risk | Handling |
|---|---|
| A later endpoint queries entries or work items directly and skips the lock or the resolver | Design rules 1–2; contract tests per route from the access matrix; code review checklist item |
| Cold report queries at 2 million entries exceed 1.5 s | Benchmark in step 6 before the UI is built; rollup fallback defined in R-09 |
| The trusted-host path of the shared HTTP client skips address checks | `deny_networks` extension with tests for loopback and link-local on a listed host; existing webhook callers unchanged and covered by the existing SSRF tests |
| `encrypt_data` returns an empty string on failure | Feed save fails closed (R-11) |
| Existing member/project serializers with `__all__` expose or accept new fields | Flag kept in its own table; new `Project` fields checked against every project serializer in step 1 |
| Decisions taken without the PM or eng lead | Listed in research.md §3 for review |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two additions go beyond what the repository has today and are recorded for reviewers:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| vitest in `packages/utils` | Gate G4 asks for unit tests; `apps/web` has no unit-test runner, and duration/week helpers are pure functions | Leaving client helpers untested; or placing them in `packages/services`, which is for API clients |
| New arguments on `plane/utils/url_security.py` / `ip_address.py` | FR-047: loopback and link-local must stay unreachable even for listed servers; the current trusted-host path skips all address checks | A second HTTP client for calendar reads would duplicate the pinning logic and drift from the audited one |
