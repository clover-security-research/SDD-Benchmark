# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add first-class time tracking to Plane. It covers time entries on work items (server-side timer, manual log, a new **Time** tab), a weekly
workspace-level timesheet grid, submit → route → approve/reject with hard locking, a private rate card with billing managers, scoped and
cached reports, billing and payout exports from approved time, and calendar (ICS) suggestions fetched with SSRF protection.

Technical approach: new Django models in `apps/api/plane/db/models/time_tracking.py` and one service layer
(`apps/api/plane/utils/time_tracking/`) through which **every** entry write passes. That layer applies access, rounding, and an approved-week lock
taken with a `SELECT … FOR UPDATE` on the timesheet row, plus a version counter for "approve only what was seen". Session endpoints go under
`plane/app`, and entries are also exposed on the public API v1. Calendar reads reuse the existing pinned, per-hop-validated fetcher
(`plane/utils/url_security.py`). Reports are cached in Redis under a key that includes the viewer's scope fingerprint. The frontend adds
types, services, MobX stores, components and routes in the existing monorepo packages, plus a `time-tracking` i18n namespace. Everything sits
behind an instance flag. Details and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2, DRF 3.18) for `apps/api`; TypeScript (strict) + React 18 for `apps/web`, `apps/admin` and `packages/*`

**Primary Dependencies**: Django, DRF, Celery 5.5 + django_celery_beat, django-redis, boto3 (S3 exports), `cryptography` (Fernet via
`plane/license/utils/encryption.py`), the existing `plane/utils/url_security.py`. **New**: `icalendar`, `recurring-ical-events` (added with `uv add`).
Frontend: MobX, React Router, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`, `@plane/services`, `@plane/types`, `@plane/constants`, `@plane/utils`

**Storage**: PostgreSQL (new tables listed in [data-model.md](./data-model.md); one `db` migration + `migrations_lockfile.txt`), Redis (report result cache and
single-flight lock), S3-compatible object storage (export files)

**Testing**: pytest + pytest-django in Docker (`docker-compose-test.yml`; markers `unit`, `contract`, `slow`); vitest in `packages/services` and
(added) `packages/utils`; `pnpm check` (oxfmt, OxLint, tsc); `@plane/i18n sync:check`

**Target Platform**: Linux containers (Plane Cloud and self-managed, same code path); evergreen browsers

**Project Type**: Web application (Django REST API + Celery workers, React SPA monorepo)

**Performance Goals**: Built-in and saved reports < 1.5 s p95 at 2M entries per workspace, including 60 viewers within 5 min (SC-002); cache hit ratio > 80% on
Monday mornings (SC-010); entry logging < 10 s user time (SC-001), so cell writes should be < 300 ms p95 server time

**Constraints**: No rate or monetary value ever reaches non-billing roles (SC-004); no cross-scope cache reuse; no write ever lands in an approved
week; calendar fetch: public addresses only unless allow-listed, every redirect hop and the connected IP checked, 20 s and 5 MB caps; report figures ≤ 10 min old

**Scale/Scope**: Up to 2M time entries per workspace; feeds read every 15 min for users active in the last 7 days; 8 user stories, 55 FRs, about 14 new tables,
about 45 endpoints, 8 new web screens plus additions to the Time tab, header, members and project settings

No `NEEDS CLARIFICATION` items remain. All unknowns were resolved in [research.md](./research.md) (R-01 … R-19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and has no ratified principles. Since nobody was available to ratify one, the
binding project rules in `AGENTS.md` are used as the gates:

| # | Gate (source: AGENTS.md) | Pre-design | Post-design | How the design complies |
|---|---|---|---|---|
| G1 | Use existing languages, frameworks and structure; internal packages via `workspace:*`, external via `catalog:` | ✅ | ✅ | Django `db` app models, `plane/app` + `plane/api` views, MobX stores in `apps/web/store`, services/types/constants in existing packages (R-01, R-18) |
| G2 | TypeScript strict; all files typed | ✅ | ✅ | New types in `packages/types/src/time-tracking`; money fields typed optional |
| G3 | Formatting (oxfmt) and lint (OxLint) pass; Python lint via `apps/api/ruff.toml` | ✅ | ✅ | `pnpm check`, `uv run ruff check .` in quickstart |
| G4 | State in MobX stores under the app's `store/` | ✅ | ✅ | `apps/web/store/time-tracking/*` |
| G5 | Primitives from `@makeplane/propel`, composites from `@plane/blocks` (subpath imports) | ✅ | ✅ | [contracts/ui.md](./contracts/ui.md) |
| G6 | All features require unit tests with the package's existing framework | ✅ | ✅ | pytest unit + contract suites; vitest in services. `packages/utils` gains vitest from `catalog:` (it has no runner today), which is the only framework addition (R-19) |
| G7 | Error handling: try/except with proper error types, logged appropriately | ✅ | ✅ | `TimeTrackingError(code, status)` with mapped responses; Celery tasks log through `plane.utils.exception_logger` |
| G8 | Backend deps via uv; commit `pyproject.toml` + `uv.lock` | ✅ | ✅ | `uv add icalendar recurring-ical-events` (R-12) |
| G9 | Migrations generated with `makemigrations`, lockfile committed, never hand-edited | ✅ | ✅ | One `db` migration `…_time_tracking` (data-model.md) |
| G10 | Translations: `en` is the source; all locales same keys; `translate` skill; `sync:check` | ✅ | ✅ | New `time-tracking.json` namespace in every locale |
| G11 | New `.py/.ts/.tsx` files carry the COPYRIGHT.txt header | ✅ | ✅ | Required on every new file; checked in CI |
| G12 | PRs target `preview` | ✅ | ✅ | Recorded for the implementation phase |

Result: **PASS** before and after design. No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md
│   ├── public-api.md
│   ├── errors-and-permissions.md
│   └── ui.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml, uv.lock                      # + icalendar, recurring-ical-events
├── migrations_lockfile.txt                      # rewritten by makemigrations
├── templates/emails/time_tracking/              # submitted / approved / rejected / feed_paused / export_ready
└── plane/
    ├── celery.py                                # + beat: schedule_calendar_reads (15 min)
    ├── db/
    │   ├── models/time_tracking.py              # NEW: all entities in data-model.md
    │   ├── models/workspace.py                  # WorkspaceMember.is_billing_manager
    │   ├── models/__init__.py                   # exports
    │   └── migrations/0126_time_tracking.py     # generated
    ├── utils/
    │   ├── time_tracking/                       # NEW service layer
    │   │   ├── errors.py  access.py  entries.py  timer.py  timesheets.py
    │   │   ├── approval.py  rates.py  duration.py  reports.py  report_cache.py
    │   │   ├── exports.py  calendar.py  guards.py  flags.py
    │   └── instance_config_variables/core.py    # IS_TIME_TRACKING_ENABLED
    ├── app/
    │   ├── serializers/time_tracking.py         # NEW (money vs. no-money serializer classes)
    │   ├── views/time_tracking/                 # NEW: entry, timer, timesheet, approval, rate, report, export, calendar, settings, search
    │   ├── views/issue/base.py, views/project/base.py   # + approved-time deletion guard
    │   ├── views/workspace/member.py            # billing-manager toggle endpoint
    │   └── urls/time_tracking.py (+ urls/__init__.py)
    ├── api/
    │   ├── serializers/time_entry.py
    │   ├── views/time_entry.py                  # public API v1
    │   ├── views/issue.py, views/project.py     # + deletion guard
    │   └── urls/time_entry.py (+ urls/__init__.py)
    ├── bgtasks/
    │   ├── time_tracking_calendar_task.py       # schedule + read feed
    │   ├── time_tracking_export_task.py         # build CSV/zip, upload, notify
    │   ├── time_tracking_notification_task.py   # in-app + email
    │   ├── issue_activities_task.py             # + time_entry activity types
    │   └── deletion_task.py                     # remove non-approved entries before hard delete
    ├── db/management/commands/seed_time_entries.py   # perf seeding (dev only)
    └── tests/
        ├── unit/utils/time_tracking/            # parser, rounding, routing, rates, scope, ICS, references
        ├── unit/bg_tasks/test_time_tracking_calendar_fetch.py
        ├── contract/app/test_time_tracking_*_app.py   # per story + permission matrix + concurrency
        └── contract/api/test_time_entry_api.py

apps/web/
├── app/routes/core.ts                           # + time/* and settings routes
├── app/(all)/[workspaceSlug]/(projects)/time/{timesheet,approvals,reports,exports}/…
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/{time-tracking,billing-rates}/page.tsx
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/time-tracking/page.tsx
├── components/time-tracking/{time-tab,timer,timesheet,approvals,reports,exports,rate-card,calendar,settings}/
├── components/issues/issue-detail/issue-activity/root.tsx   # + "time" tab
├── components/workspace/settings/member-columns.tsx   # + billing manager toggle column
├── store/time-tracking/*.store.ts (+ store/root.store.ts)
└── hooks/store/time-tracking/

apps/admin/app/(all)/(dashboard)/general/       # God-mode toggle for IS_TIME_TRACKING_ENABLED

packages/
├── types/src/time-tracking/                     # + index.ts export
├── constants/src/time-tracking.ts
├── utils/src/time-tracking/{duration,week}.ts   # + vitest tests
├── services/src/time-tracking/*.service.ts      # + vitest tests
└── i18n/src/locales/<lang>/time-tracking.json
```

**Structure Decision**: Use the existing Plane monorepo layout. The backend stays in the single `db` Django app with a dedicated service package
`plane/utils/time_tracking/` as the only write path for entries. Session endpoints go in `plane/app`, public API entry endpoints in `plane/api`, and Celery
tasks in `plane/bgtasks`. The frontend follows the cycles/analytics pattern: types → constants/utils → services → MobX stores → components → routes.
The migration number `0126` is indicative; the real name comes from `makemigrations`.

## Phase 0: Research (complete)

See [research.md](./research.md). Key decisions:

- One service-layer write path with a timesheet row lock and a version counter (R-02, R-03), which meets FR-032/FR-036 atomically.
- Access-limited, indistinguishable work-item resolution (R-04).
- Approver routing that excludes the author at every step, with fallback re-evaluated at action time (R-05).
- Money is shown only through separate serializers gated on `can_view_money` (R-06), with a billing-manager boolean on `WorkspaceMember` (R-07).
- Reports are cached per (definition, viewer-scope fingerprint) with a 10-min TTL and single-flight (R-10).
- Calendar uses the existing pinned per-hop fetcher with a workspace allow-list, plus `icalendar` + `recurring-ical-events` (R-11, R-12).
- Exports use their own model, are downloaded through an authenticated redirect to a short-lived presigned URL, and carry a sent-lock (R-13).
- An instance flag `IS_TIME_TRACKING_ENABLED` defaults on (R-17).

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, constraints, indexes, timesheet state machine, FR traceability.
- [contracts/app-api.md](./contracts/app-api.md): session endpoints per user story.
- [contracts/public-api.md](./contracts/public-api.md): API v1 time entries.
- [contracts/errors-and-permissions.md](./contracts/errors-and-permissions.md): error codes and role matrix, used directly by contract tests.
- [contracts/ui.md](./contracts/ui.md): routes, screens, client module layout, UI invariants.
- [quickstart.md](./quickstart.md): migrations, test commands, 17 manual end-to-end scenarios, perf check.

Agent context: this Spec Kit installation has no agent-context update script (`.specify/scripts/bash/` contains only feature/plan/task setup and prerequisite scripts),
and `AGENTS.md` is a hand-maintained guide. No agent file was modified.

## Delivery order (input for /speckit-tasks)

1. Foundation: flag, models and migration, service layer (`access`, `entries`, `duration`, `errors`), and settings models. These block all stories.
2. US1 (Time tab, timer, public API) → US2 (timesheet grid, rows, CSV import) → US3 (submit, route, approve, lock, reopen, deletion guards). This P1 set is the MVP.
3. US4 (rates, billing manager) → US5 (reports + cache) → US6 (exports).
4. US7 (calendar) and US8 (settings UI). The settings backend already exists from the foundation step.
5. Cross-cutting: i18n for all locales, notifications/email templates, permission-matrix audit, perf seeding and benchmark.

## Risks

| Risk | Mitigation |
|---|---|
| Cold report queries at 2M rows exceed 1.5 s | Composite and partial indexes; single-flight cache; fallback design of a daily rollup table (R-10) behind the same `reports.py` interface |
| Lock contention on a busy timesheet row | Row lock scope is one person-week; transactions are short (no I/O inside, activity queued `on_commit`) |
| Money leaking through new code paths (activity, notifications, emails) | Money exists only in `rates.py` and the money serializers; contract test asserts absence of `value|amount|rate|cost|margin` keys for non-billing roles across all endpoints |
| ICS edge cases (timezones, RRULE/EXDATE) | Library-based expansion; fixtures from Google, Outlook, iCloud, Nextcloud and Exchange exports in unit tests |
| Deletion paths missed (bulk delete, API, hard-delete task) | Central `guards.py` plus `PROTECT` FKs as a backstop |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.
