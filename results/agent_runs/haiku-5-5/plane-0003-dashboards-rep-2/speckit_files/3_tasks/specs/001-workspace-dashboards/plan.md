# Implementation Plan: Workspace Dashboards

**Branch**: `001-workspace-dashboards` (spec directory only; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add custom workspace dashboards to Plane: a 12-column grid of up to 24 widgets (Number, Bar, Line, Pie/Donut, Table, External metric), built from pickers over Plane work items. Plane-data widgets are computed per viewer over only the projects that viewer is an active member of, using the same rule as the existing workspace Analytics endpoint. Dashboards have owner, editor and viewer roles and three sharing levels (Private, Specific people, Workspace). Owners and editors can schedule up to 5 digests per dashboard, sent by email from the owner's view with a per-recipient unsubscribe link. Public access creates a read-only page and 365-day embed codes that are revocable within a minute.

Technical approach, from [research.md](./research.md):

- **Backend** in `apps/api` (Django 5.2 + DRF). Models in `plane/db/models/dashboard.py`; REST under `plane/app/` with a new `plane/app/views/dashboard/` package; the query engine in `plane/utils/dashboard/`; Celery tasks in `plane/bgtasks/`.
- **Caching** in Redis via the existing `django-redis` setup. Results are keyed by dashboard config version, owner or viewer scope, and the hash of the visible project set, so a narrower viewer never reads a broader result (FR-012, SC-005).
- **External metric fetches** reuse the SSRF-safe helpers in `plane/utils/url_security.py` and `plane/utils/ip_address.py`, with redirects re-checked and capped at 5 (FR-019 to FR-021).
- **Secrets**: the external-metric header value is encrypted at rest with the existing `plane/license/utils/encryption.py` helpers and is never serialized to non-editors (FR-018, FR-023, SC-008).
- **Schedules**: Celery beat runs a per-minute digest dispatcher and a 5-minute background refresh for dashboards opened in the last 7 days (FR-029, SC-011).
- **Frontend**: dashboard builder and viewer in `apps/web` (React Router, recharts already a dependency). Public page and embed render in `apps/space`, which already serves logged-out routes. Primitives from `@makeplane/propel`; Plane-specific composites in `packages/blocks`.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, Django 5.2.17, DRF 3.18.3); TypeScript (strict) on React Router in `apps/web` and `apps/space`

**Primary Dependencies**: Django, Django REST Framework, django-filter, Celery 5.5 with django_celery_beat, django-redis, recharts (already in `apps/web`), `@makeplane/propel`, `@plane/blocks`, MobX stores per app (`apps/web/store`, `apps/space/store`), `requests` with the `url_security` adapter

**Storage**: PostgreSQL via Django ORM (new tables for dashboards, widgets, members, public links, digests, recipients, send logs and external-metric samples). Redis for result cache, public-version cache and Celery broker.

**Testing**: pytest in `apps/api` with markers `unit` and `contract` (`apps/api/pytest.ini`), run in Docker via `docker-compose-test.yml`. Frontend: `pnpm check` (types, lint, format) for `apps/web` and `apps/space`; vitest is configured in `packages/blocks` (`pnpm --filter=@plane/blocks test`). Frontend unit tests for new logic go in the closest existing test setup per package.

**Target Platform**: Linux containers (Django under Gunicorn/Uvicorn, Celery worker and beat, static SPA builds for `apps/web` and `apps/space`) for self-hosted and cloud

**Project Type**: Web application (Django REST API + two React front ends + background workers)

**Performance Goals**: 12-widget dashboard p95 < 800 ms for a viewer under 300 concurrent openers in one minute (SC-001); embed p95 < 300 ms (SC-002); digests delivered within 2 minutes of schedule for 99% (SC-003); external metric refresh within one interval (SC-007); 20,000 active dashboards refreshed in < 5 minutes (SC-011)

**Constraints**: Widget counts 24 per dashboard, 5 digests, 20 external addresses (enforced on save, Assumption 24). External fetch: 10 s timeout, 1 MB body cap, 4 KB excerpt, 5 redirects, http/https only, loopback/link-local/metadata always refused (FR-019 to FR-021). Public and embed revocation takes effect within 1 minute (FR-035, SC-004). Embed codes valid 365 days (FR-036). Header values never returned to non-editors (SC-008). No custom query language (FR-010).

**Scale/Scope**: Up to 20,000 active dashboards (SC-011), 24 widgets and 5 digests each, one background refresh cycle every 10 minutes for dashboards opened in the last 7 days; 30-day external-metric history; 90-day digest send-log retention (Assumptions 16, 21)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders `[PRINCIPLE_1_NAME]` through `[PRINCIPLE_5_NAME]`, `[SECTION_2_NAME]`). It ratifies no principles, so no constitution gate can fail. The repository rules in `AGENTS.md` are applied as the operative gates instead:

| Rule (AGENTS.md) | Status | How the plan satisfies it |
|---|---|---|
| Internal packages via `workspace:*`, external via `catalog:` | PASS | New frontend code uses existing workspace packages only. |
| Primitives from `@makeplane/propel`; Plane composites in `@plane/blocks` | PASS | Widget chrome and pickers are composites placed in `packages/blocks`; primitives come from propel. |
| MobX stores in each app's `store/`; cross-app stores in `packages/shared-state` | PASS | Dashboard store in `apps/web/store`; public/embed store in `apps/space/store`. No shared store needed. |
| All features need unit tests | PASS | Planned per module in tasks: query engine, visibility, cache scoping, SSRF/fetch, digest scheduling, public versioning. |
| Backend deps via uv; pin in `pyproject.toml` and `uv.lock` | PASS | No new Python dependency is required; the plan reuses `requests`, `cryptography`, `PyJWT`, `django-redis`. If one is needed, it is added with `uv add` and committed with `uv.lock`. |
| Migrations via `makemigrations -n`; commit `migrations_lockfile.txt`; never hand-edit | PASS | One migration set for `db` app, generated with the command. |
| New `.py`, `.ts`, `.tsx` files need `COPYRIGHT.txt` header | PASS | Applied to every new source file. |
| i18n keys: `en` source, every locale same keys, `translate` skill | PASS WITH ACTION | New UI strings go to `packages/i18n/src/locales/en/dashboards.json`; other locales synced via the `translate` skill before merge. |
| Open PRs against `preview` | PASS | Noted for the PR step; not part of planning. |

**Result**: No violations. No Complexity Tracking entries are required.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-dashboards/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions and alternatives
├── data-model.md            # Phase 1 output: entities, fields, rules, transitions
├── quickstart.md            # Phase 1 output: runnable validation guide
├── contracts/               # Phase 1 output
│   ├── dashboards-api.md    # Authenticated REST API (builder, viewer, sharing, digests)
│   ├── public-embed.md      # Logged-out public page and embed endpoints
│   ├── digest-email.md      # Digest email content and unsubscribe contract
│   └── external-metric.md   # External metric source rules and fetch behavior
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/dashboard.py              # NEW: Dashboard, DashboardMember, DashboardWidget,
│   │   │                                    #      DashboardPublicLink, DashboardDigest,
│   │   │                                    #      DashboardDigestRecipient, DashboardDigestSend,
│   │   │                                    #      ExternalMetricSample, WorkspaceDashboardSettings
│   │   └── migrations/0126_dashboards.py    # NEW (generated by makemigrations) + migrations_lockfile.txt
│   ├── app/
│   │   ├── serializers/dashboard.py         # NEW
│   │   ├── urls/dashboard.py                # NEW: registered in plane/app/urls/__init__.py
│   │   └── views/dashboard/                 # NEW package
│   │       ├── __init__.py
│   │       ├── base.py                      # dashboard CRUD, duplicate, transfer ownership
│   │       ├── widget.py                    # widget CRUD, layout, 24-widget limit
│   │       ├── sharing.py                   # sharing level, members, workspace settings checks
│   │       ├── data.py                      # Plane-data widget results and table rows
│   │       ├── export.py                    # PNG/CSV of a widget (in-app)
│   │       ├── external.py                  # external metric test connection and saved values
│   │       ├── digest.py                    # digest CRUD, send now, unsubscribe
│   │       └── public.py                    # public link, rotate, embed code (AllowAny for public reads)
│   ├── utils/dashboard/                     # NEW
│   │   ├── visibility.py                    # visible project set for a viewer (Analytics rule)
│   │   ├── query.py                         # pickers -> ORM aggregation (measure, grouping, filters)
│   │   ├── cache.py                         # scoped result keys, version checks, invalidation
│   │   ├── snapshot.py                      # owner-view snapshot used by digests and public pages
│   │   └── external_fetch.py                # fetch via url_security, JSON path, size/time caps
│   ├── bgtasks/
│   │   ├── dashboard_digest_task.py         # NEW: dispatcher (per minute) and per-digest send
│   │   ├── dashboard_refresh_task.py        # NEW: background refresh for recently opened dashboards
│   │   └── dashboard_external_fetch_task.py # NEW: external metric fetch and history retention
│   ├── celery.py                            # MODIFIED: beat entries for the three tasks above
│   ├── settings/common.py                   # MODIFIED: feature flags defaults only if needed
│   └── tests/
│       ├── unit/dashboard/                  # NEW: query, visibility, cache scope, url rules, JSON path
│       ├── unit/bg_tasks/                   # NEW: digest timing, unsubscribe, fetch caps
│       └── contract/app/                    # NEW: API access rules per role and per sharing level
└── migrations_lockfile.txt                  # MODIFIED: rewritten by makemigrations

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/dashboards/   # NEW routes: list, new, [dashboardId], settings
├── app/(all)/[workspaceSlug]/(projects)/dashboards/_components/  # builder, grid, widget, pickers
├── core/services/dashboard.service.ts       # NEW: API client (follows existing services pattern)
└── store/dashboard/                         # NEW MobX stores

apps/space/
├── app/dashboards/[publicId]/               # NEW: public page, read-only
├── app/dashboards/embed/[embedId]/          # NEW: embed view, read-only, no sign-in
└── store/dashboard/                         # NEW: public view store

packages/blocks/src/dashboards/              # NEW composites: widget frame, number/bar/line/pie/table renderers, sparkline
packages/i18n/src/locales/en/dashboards.json # NEW strings; other locales via the translate skill
```

**Structure Decision**: Web application layout, following existing conventions. The authenticated builder and viewer live in `apps/web` under the workspace `(projects)` group, next to Analytics. Logged-out public pages and embeds live in `apps/space`, which already serves logged-out routes and is the boundary for unauthenticated traffic. The backend keeps all dashboard code in `plane/app` (authenticated) plus `plane/app/views/dashboard/public.py` for AllowAny public reads, so middleware and permission patterns stay as they are. Heavy work (digest send, external fetches, background refresh) runs in Celery tasks under `plane/bgtasks`, matching existing analytics export and webhook tasks.

## Complexity Tracking

No constitution violations to justify. Notable design choices that add moving parts, recorded for review rather than as violations:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate public-version cache check on embed loads (Assumption 7) | Revocation within 1 minute for 365-day embed codes without a DB query per load | Storing embed codes in a table and checking on every request would add a DB query to every embed load and miss SC-002 under load. |
| Result cache keyed by visible project set (Assumption 6) | Prevents a narrower viewer from reading a broader cached result (SC-005) | A single per-dashboard cache would leak work from projects a viewer cannot open. |
| Separate owner-view snapshot pipeline for digests and public pages | Same numbers for every reader (FR-022, FR-027) | Computing digests per recipient would break FR-026 and multiply query cost. |
