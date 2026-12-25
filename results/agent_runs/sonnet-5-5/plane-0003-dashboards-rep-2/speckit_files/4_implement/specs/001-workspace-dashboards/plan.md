# Implementation Plan: Workspace Dashboards, Scheduled Digests & Sharing

**Branch**: `001-workspace-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-dashboards/spec.md`

## Summary

Add workspace dashboards to the existing Plane monorepo: a Django/DRF backend (new `dashboards` models and endpoints in `apps/api`), a MobX/React UI in `apps/web` (the sidebar "Dashboards" entry and empty state already exist; the route does not), an anonymous read-only renderer in `apps/space`, and Celery tasks for external-metric refresh and email digests.

The governing rule is "never show more than the viewer can see". The design makes this structural rather than per-endpoint:

1. **One visibility resolver** (`VisibilityScope`) turns *(viewer, widget projects)* into a concrete set of project IDs plus a restricted-guest flag. Every compute path (dashboard, presentation, CSV, drill-in, member digest, public/embed, duplicate) takes a scope, never a user or a project list. It reuses the `get_analytics_filters` membership filter and the `guest_view_all_features` rule behind `issue_hidden_from_guest`.
2. **Cache keys contain the scope hash** (`sha256` of the sorted project IDs and the guest flag), the widget version and the filter hash. Authorization is always evaluated before the cache is read.
3. **Secrets and SSRF** reuse existing primitives: `plane.license.utils.encryption` (Fernet) for header values, and `plane.utils.url_security.pinned_fetch_following_redirects` and `read_capped_body` for pinned, per-hop validated fetches.
4. **Public revocation within 1 minute without a per-load DB query**: signed tokens plus a Redis "share state" key with explicit invalidation and a 30 s TTL ceiling (see research.md R5).

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2, DRF 3.18, Celery 5.5); TypeScript (React Router apps, MobX) per the monorepo catalog

**Primary Dependencies**: existing: Django, DRF, Celery + django_celery_beat, django-redis, cryptography (Fernet), requests, `plane.utils.url_security`; web: `@makeplane/propel`, `@plane/blocks`, `@plane/services`, `@plane/i18n`. New: `matplotlib` (Agg backend, server-side PNG for digests), plus a grid-layout library for the web UI (decision in research.md R9)

**Storage**: PostgreSQL (new tables, soft-delete via `BaseModel`), Redis (widget result cache, share-state keys, throttles, digest dedupe locks)

**Testing**: pytest (`apps/api/plane/tests/{unit,contract}`, run via `docker-compose-test.yml`); web/space unit tests per package's existing runner (vitest where present). Authorization matrix and SSRF tests are contract tests

**Target Platform**: Plane self-hosted and Cloud; Linux containers

**Project Type**: web application (monorepo: `apps/api`, `apps/web`, `apps/space`, `packages/*`)

**Performance Goals**: 12-widget dashboard <800 ms p95 (SC-002); embed <300 ms p95 (SC-007); ≥90% cache hits at peak (SC-003); refresh of 20,000 recently opened dashboards in ≤5 min (SC-009); digests within 2 min (SC-008)

**Constraints**: revocation ≤1 min; external fetch 10 s / 1 MB; 24 widgets, 5 digests, 20 external recipients; all strings localized in all 22 locales

**Scale/Scope**: about 8 new models, about 35 endpoints, 3 Celery tasks, about 4 web route groups, 1 Space route, 22 locale files

No `NEEDS CLARIFICATION` items remain; unknowns were resolved in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no project-specific constitutional gates. The effective gates are the repository rules in `AGENTS.md`, plus the spec's governing principle:

| Gate | Status |
|------|--------|
| Use existing stack and structure (Django app views/serializers/urls, MobX stores in `apps/web/store`, services in `packages/services`) | Pass |
| Primitives from `@makeplane/propel`; composites from `@plane/blocks` | Pass |
| Tests required for all features; backend tests in Docker compose | Pass (planned in quickstart.md and tasks) |
| Migrations via `makemigrations`, lockfile committed, never hand-edited | Pass (called out in quickstart) |
| i18n: `en` source, all locales same keys, `sync:check` | Pass (FR-046) |
| COPYRIGHT header on new `.py/.ts/.tsx` | Pass |
| Spec principle: no data beyond viewer's access | Pass by design (VisibilityScope, scoped cache, aggregate-only public renderer) |

**Post-design re-check**: Pass. The one non-trivial addition, a new dependency (`matplotlib`) and a layout library, is recorded under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── dashboards-app-api.md
│   ├── public-api.md
│   └── internal-contracts.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/dashboard.py              # Dashboard, DashboardMember, DashboardWidget, DashboardDigest,
│                                       # DashboardDigestRecipient, DashboardPublicShare, DashboardEmbedToken,
│                                       # DashboardWorkspaceSettings
├── db/migrations/0126_*.py             # via makemigrations; migrations_lockfile.txt regenerated
├── app/
│   ├── views/dashboard/                # base.py, widget.py, data.py, member.py, digest.py, public_share.py, settings.py
│   ├── serializers/dashboard.py
│   ├── urls/dashboard.py               # registered in app/urls/__init__.py
│   └── permissions/dashboard.py        # DashboardRole resolution (owner/editor/viewer/admin)
├── space/views/dashboard.py            # anonymous public + embed endpoints
├── space/urls/dashboard.py
├── utils/dashboards/
│   ├── scope.py                        # VisibilityScope
│   ├── compute.py                      # widget query engine (measure x group-by x filters)
│   ├── cache.py                        # scoped result cache + share-state keys
│   ├── external.py                     # SSRF-safe external fetch + JSONPath extraction
│   ├── render.py                       # matplotlib PNG rendering (light mode)
│   ├── tokens.py                       # embed token sign/verify
│   └── feature.py                      # dashboards flag + instance toggles
├── bgtasks/dashboard_external_task.py  # refresh external metrics (beat, every minute fan-out)
├── bgtasks/dashboard_digest_task.py    # due-digest scanner + per-digest sender
├── bgtasks/dashboard_activity_task.py  # workspace activity entries
├── throttles/dashboard.py
├── utils/instance_config_variables/    # DASHBOARDS_ALLOW_PUBLIC, DASHBOARDS_ALLOW_EXTERNAL_METRICS
├── celery.py                           # beat entries
└── tests/{unit,contract}/dashboards/

apps/api/templates/emails/dashboards/digest.html
apps/web/
├── app/(all)/[workspaceSlug]/(projects)/dashboards/   # list, [dashboardId], presentation
├── components/dashboards/              # grid, widget cards, editor, share modal, digest modal, filters
├── store/dashboards/                   # dashboard.store.ts (+ widget store)
└── services/dashboards.service.ts      # or packages/services/src/dashboard (following existing layout)
apps/space/app/dashboards/[anchor]/     # public page; embed variant route; read-only chart renderer
packages/{i18n,types,constants}/        # strings (22 locales), DTO types, route/role constants
```

**Structure Decision**: Web application inside the existing monorepo. Backend logic lives in a new `plane/utils/dashboards` package so the app views, the Space views and the Celery tasks share the same scope/compute/cache code. The public renderer is a separate, minimal Space route and never imports the editing components.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|--------------------------------------|
| `matplotlib` dependency | Digest emails need a PNG per widget with no browser available in the worker | Headless browser or the Live service is a heavier operational dependency; there is no existing Python chart renderer |
| Layout library for the 12-col drag/resize grid | FR-007 | Hand-rolling drag/resize is more code and more bugs (R9) |
| Redis share-state keys alongside signed tokens | 1-minute revocation without per-load DB reads (FR-038, SC-007) | Pure stateless tokens cannot be revoked; per-load DB reads risk the 300 ms target |
