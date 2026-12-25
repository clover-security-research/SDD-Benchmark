# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add time tracking behind Plane's existing per-project switch: time entries and a timer on work items, one weekly timesheet per person across projects, submit and approve, a private rate card, reports, billing and payout exports built from approved time, and calendar suggestions.

Technical approach: a new set of Django models in the existing `db` app, a domain package `plane/utils/time_tracking/` that owns every rule, thin DRF views for the web application and the public API that both call that package, Celery tasks for calendar reads, exports and notifications, and new screens in `apps/web` (plus one settings page in `apps/admin`). Five design rules carry the specification's hardest requirements and are fixed here so that tasks cannot diverge from them:

1. **One write path** for entries, used by every surface; origin, week and approval state are set there and never read from input ([research D1](./research.md)).
2. **One access function and one reference resolver**, with a single indistinguishable "not found" ([research D2](./research.md)).
3. **Row lock plus version on the timesheet** for every content change and every approval action, so an approved week contains exactly what its approver saw ([research D5](./research.md)).
4. **Money computed on read and serialised by a separate serializer family**, selected per request from a permission stored in its own table ([research D8, D9](./research.md)).
5. **Outbound calendar reads through the repository's pinned, per-hop validated HTTP helper**, with a narrow, instance-controlled exception for internal servers that can never admit loopback or link-local ([research D12](./research.md)).

## Technical Context

**Language/Version**: Python 3.12 (API, `apps/api`); TypeScript in strict mode with React (web and admin apps, shared packages)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with django-celery-beat, django-redis, `requests` 2.33 through `plane/utils/url_security.py`, `cryptography` (Fernet, via `plane/license/utils/encryption.py`), `openpyxl`, boto3/django-storages; React Router 7, MobX, SWR, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`. New backend dependencies: `icalendar` and `recurring-ical-events` (added with `uv add`, both lock files committed)

**Storage**: PostgreSQL (new tables in the `db` app, one migration plus `apps/api/migrations_lockfile.txt`); Redis for report results (10-minute TTL) and single-flight locks; S3-compatible object storage for export files (private keys, no stored URLs)

**Testing**: pytest with pytest-django in the Docker test stack (`docker-compose-test.yml`), `unit` and `contract` markers, `slow` for the report benchmark; vitest for shared TypeScript logic (`packages/services` existing, `packages/utils` to gain the same setup); `pnpm check` for format, lint and types

**Target Platform**: Linux containers (API, worker, beat); modern browsers for web and admin; self-managed and multi-tenant Cloud builds (`settings.IS_SELF_MANAGED`)

**Project Type**: Web application in a pnpm/turbo monorepo: Django API plus React Router apps and shared packages

**Performance Goals**: Built-in and saved reports open in under 1.5 s at the 95th percentile with up to 2 million entries, including 60 people opening one report within minutes (SC-007); at least 80% of Monday-peak openings served from a computed result (SC-010); logging time takes one request (SC-001)

**Constraints**: Rates and anything derived from them absent from payloads for non-privileged callers (FR-040); uniform not-found for inaccessible work items (FR-017); approval all-or-nothing and stale-safe under concurrency (FR-030, FR-031); calendar reads limited to public addresses at every hop, 5 redirects, 20 s, 5 MB (FR-052, FR-054); feed address never in logs, notifications, errors or metrics (FR-053); permission revocation effective on the next request (FR-039); export downloads re-check permission (FR-051)

**Scale/Scope**: Workspaces with up to 2 million entries; 15 new tables; about 45 web-application routes and 6 public routes; 7 new web routes, a work-item tab, a header timer, 3 settings surfaces, 1 admin page; 3 beat or background task groups; one new i18n namespace across all locales

No item is left as NEEDS CLARIFICATION; see [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's binding rules in `AGENTS.md` and from the security-bearing requirements of the specification. Nobody was available to ratify a constitution; this substitution is recorded here as the decision.

| # | Gate | Source | Before research | After design |
|---|------|--------|-----------------|--------------|
| G1 | Use the repository's languages, frameworks and layout; no new service or app | `AGENTS.md`, user input | Pass | Pass: models in `plane/db/models`, views in `plane/app` and `plane/api`, tasks in `plane/bgtasks`, stores and services in `apps/web` |
| G2 | Every feature has unit tests in the package's existing framework | `AGENTS.md` | Pass | Pass: pytest unit and contract suites; vitest for shared TS logic. `packages/utils` has no test runner today, so vitest is added there following `packages/services` (see Complexity Tracking) |
| G3 | Migrations generated with `makemigrations`, lockfile committed, never hand-edited | `AGENTS.md` | Pass | Pass: one generated migration in `db` |
| G4 | Backend dependencies through uv, pinned and locked | `AGENTS.md` | Pass | Pass: two pure-Python additions |
| G5 | Strings in `packages/i18n`, `en` as source, all locales in sync | `AGENTS.md` | Pass | Pass: new `time-tracking` namespace, `sync:check` in the validation steps |
| G6 | New `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header; PRs target `preview` | `AGENTS.md` | Pass | Pass (task-level) |
| G7 | Primitives from `@makeplane/propel`, composites from `@plane/blocks`; MobX stores in the app's `store/` | `AGENTS.md` | Pass | Pass |
| G8 | Authorisation decided on the server for every route, from current database state | Spec FR-004, FR-005, FR-014, FR-024, FR-039, FR-047 | Pass | Pass: research D2, D3, D6, D8; no client-supplied person, timesheet or role is trusted |
| G9 | No rate or derived figure reaches a non-privileged caller on any surface | Spec FR-040, SC-004 | Pass | Pass: research D9, D10; deny-list contract test over every route |
| G10 | No existence or attribute disclosure for work items the caller cannot open | Spec FR-017, SC-005 | Pass | Pass: research D2; the existing identifier endpoint is not reused |
| G11 | Approved time is immutable and matches what was approved | Spec FR-030, FR-031, FR-036, SC-006 | Pass | Pass: research D5, D14 |
| G12 | Server-side fetches cannot reach or reveal internal destinations | Spec FR-052, FR-057, FR-058, SC-008 | Pass | Pass: research D12; existing helper reused, its permissive allow-list parameters not used |
| G13 | Secrets are stored protected and kept out of logs | Spec FR-053 | Pass | Pass: research D12 |

No gate fails. One item is justified in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # Web application API
│   ├── public-api.md    # Public API for external clients
│   └── ui.md            # Screens and presentation rules
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml, uv.lock                      # + icalendar, recurring-ical-events
├── migrations_lockfile.txt                      # rewritten by makemigrations
├── templates/emails/time_tracking/              # submitted, approved, rejected, reopened, rerouted,
│                                                #   calendar paused, export ready
└── plane/
    ├── db/
    │   ├── models/time_tracking.py              # all new models (data-model.md)
    │   ├── models/project.py                    # + client_name, is_billable_by_default; delete guard
    │   ├── models/issue.py                      # delete guard
    │   ├── models/__init__.py                   # exports
    │   └── migrations/0126_time_tracking.py     # generated
    ├── utils/
    │   ├── time_tracking/
    │   │   ├── feature.py                       # instance switch, internal-servers capability
    │   │   ├── access.py                        # visible_work_items, resolve_work_item, can_view_money,
    │   │   │                                    #   project-admin and approver checks
    │   │   ├── duration.py                      # parse, round
    │   │   ├── weeks.py                         # week start, person's current week, timezone handling
    │   │   ├── entries.py                       # the single write path
    │   │   ├── timesheets.py                    # get-or-create under lock, rows, cells, import
    │   │   ├── routing.py                       # approver computation and re-routing
    │   │   ├── approval.py                      # submit, approve, reject, reopen
    │   │   ├── rates.py                         # valuation
    │   │   ├── reports.py                       # entitlement, definitions, aggregation, result reuse
    │   │   ├── exports.py                       # billing and payout builders, text neutralising
    │   │   ├── calendar.py                      # address policy, fetch, parse, suggestions
    │   │   ├── deletion.py                      # approved-time guard for work items and projects
    │   │   └── metrics.py                       # counters and timings (FR-063)
    │   ├── url_security.py, ip_address.py       # optional per-hop address policy (backwards compatible)
    │   ├── csv_utils.py                         # hardened neutraliser
    │   └── instance_config_variables/core.py    # TIME_TRACKING keys
    ├── app/
    │   ├── views/time_tracking/                 # entry, timer, timesheet, approval, rate, report,
    │   │                                        #   export, calendar, settings (+ base mixin)
    │   ├── serializers/time_tracking.py         # default and Valued families
    │   ├── urls/time_tracking.py
    │   ├── views/issue/base.py, views/project/base.py, views/workspace/member.py
    │   │                                        # delete guard on bulk routes; clean-up on member removal
    │   └── permissions/                         # unchanged; time tracking uses utils/time_tracking/access.py
    ├── api/
    │   ├── views/time_entry.py, serializers/time_entry.py, urls/time_entry.py
    │   └── views/issue.py, views/project.py     # delete guard
    ├── bgtasks/
    │   ├── time_tracking_notification_task.py
    │   ├── time_export_task.py                  # build, store, expire files
    │   ├── calendar_feed_task.py                # scheduler and per-feed read
    │   └── issue_activities_task.py             # time_entry activity handlers
    ├── celery.py                                # beat entries: feed scheduler, export file expiry
    ├── license/api/views/instance.py            # config flags in /api/instances/
    └── tests/
        ├── unit/utils/time_tracking/            # duration, weeks, routing, rates, neutraliser, address policy,
        │                                        #   feed parsing, report entitlement and cache key
        ├── unit/bg_tasks/                       # calendar task, export task, notifications
        ├── contract/app/test_time_tracking_*.py # per user story, access matrix, money deny-list,
        │                                        #   uniform not-found, approval races, deletion guard
        └── contract/api/test_time_entries_*.py  # public API parity with the web application

apps/web/
├── app/routes/core.ts                           # /:workspaceSlug/time/... and settings route
├── app/(all)/[workspaceSlug]/(projects)/time/   # timesheet, approvals, reports, exports, rates pages
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/time-tracking/
├── components/time-tracking/                    # timesheet grid, add-row, import, calendar panel, timer,
│                                                #   approvals, reports, exports, rate card, settings
├── components/issues/issue-detail/time/         # Time tab
├── components/issues/issue-detail/issue-activity/root.tsx   # Time tab entry
├── components/settings/project/content/         # client name, billable by default
├── services/time-tracking/                      # one service per area
├── store/time-tracking/                         # MobX stores, registered in store/root.store.ts
└── hooks/store/                                 # use-time-* hooks

apps/admin/app/(all)/(dashboard)/time-tracking/  # instance switch, internal calendar servers

packages/
├── types/src/time-tracking/                     # payload types (money fields optional)
├── constants/src/time-tracking.ts, workspace.ts # enums, sidebar item
├── utils/src/time-tracking/                     # duration and week helpers + vitest
└── i18n/src/locales/<lang>/time-tracking.json   # all locales
```

**Structure Decision**: The repository's existing web-application layout is kept. Backend code goes in `apps/api/plane` following its current split (models in `db/models`, web-application views in `app/`, public API in `api/`, tasks in `bgtasks/`, helpers in `utils/`). All business rules sit in the new package `plane/utils/time_tracking/`; views in both `app/` and `api/` only authenticate, call it and serialise. Frontend code goes in `apps/web` (routes, components, services, stores) with shared types, constants, helpers and strings in `packages/`, and one page in `apps/admin`. No new app, service or package is introduced.

## Design Notes for Task Generation

These points follow from the research decisions and must each become explicit tasks with tests.

**Build order (by user story priority)**

1. Foundation: models and migration, feature mixin, access module, duration and week helpers, entries module, deny-list and not-found test harness.
2. P1 User Story 1: entry routes, timer, Time tab, header timer, activity handlers, public API.
3. P1 User Story 2: timesheet read, rows, cells, search, import, My timesheet screen.
4. P1 User Story 3: routing, submit, approve, reject, bulk, reopen, comments, activity, notifications and emails, Approvals screen, deletion guard.
5. P2 User Story 4: billing-manager grants, rate card, valuation, Valued serializers, Rates screen, members toggle.
6. P2 User Story 5: report definitions, entitlement, aggregation, result reuse, saved reports, Reports screens, benchmark.
7. P2 User Story 6: export model and task, downloads, mark as sent, Exports screen.
8. P3 User Story 7: address policy in the HTTP helper, feed model and routes, read task and scheduler, parser, suggestions, calendar panel.
9. P3 User Story 8: workspace settings, project settings, instance switch and admin page, measurement.

**Checks that every route task must include**

- Feature gate, workspace membership, then work-item access through `resolve_work_item` / `visible_work_items`; never a direct `Issue.objects.get(...)` on caller input.
- Input serializers list accepted fields explicitly (no `fields = "__all__"`); system-set fields are rejected.
- Queries are scoped by the workspace from the URL and, for personal resources (timesheet, timer, feed, suggestions), by `request.user`; ids from the body are looked up inside that scope.
- Output goes through the default serializer family unless `can_view_money` is true for this request.

**Existing code to change with care**

- `plane/utils/url_security.py` and `ip_address.py` are used by webhooks and link unfurling. The address-policy hook is optional and defaults to today's behaviour; existing tests for those callers must stay green.
- `Issue.delete()` and `Project.delete()` are reached from many routes; the guard must be covered by tests for single delete, bulk delete, archived-work-item delete and both APIs.
- `Project` is serialised with `fields = "__all__"`; confirm who can write the two new fields on every route that accepts a project body.
- Workspace member removal and leave must clear the person's timer, feed and billing-manager grant.
- The web notification list and work-item activity feed assume work-item entities; they need renderers for the new kinds.

**Residual risks accepted from the specification** (recorded, not solved here)

- Two people who lead different projects can approve each other's weeks; mitigations are the audit trail, the changed-after-submission flag and workspace admins seeing all weeks.
- A workspace whose only eligible approver is the submitter cannot approve that week.
- A billing manager may hold the guest role and then sees all projects' time in reports ([research D8](./research.md), marked for review).
- The 2 KB failure excerpt shows the owner content fetched from a public address by Plane's servers; services that trust Plane's outbound address are outside what the address check can protect.
- A presigned download address is usable by its holder for up to 60 seconds after it is issued.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Adding a vitest setup to `packages/utils` (G2 asks for the package's existing framework; it has none) | Duration parsing and week arithmetic are shared pure logic that the rule "all features require unit tests" covers | Putting the helpers in `apps/web` leaves them untested (no runner there either); putting them in `packages/services` mixes pure helpers into the HTTP client package |
| Billing-manager permission and workspace time settings in their own tables rather than columns on `WorkspaceMember` and `Workspace` | Those models are serialised with `fields = "__all__"` on routes that members can write; a new column risks self-service escalation (FR-039, FR-059) | A column plus `read_only_fields` on every serializer depends on never missing one, now or in later changes |
| Small extension of the shared outbound HTTP helper | FR-058 needs an exception that the helper's existing `allowed_hosts` / `allowed_ips` cannot express safely (they admit loopback and link-local) | A second HTTP client for calendars would duplicate the pinning and per-hop validation logic |
