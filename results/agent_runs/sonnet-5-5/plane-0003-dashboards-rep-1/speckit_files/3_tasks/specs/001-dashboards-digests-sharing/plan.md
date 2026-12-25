# Implementation Plan: Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing

**Branch**: `001-dashboards-digests-sharing` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-dashboards-digests-sharing/spec.md`

## Summary

Add workspace-level custom dashboards (12-column grid, ≤24 widgets) to Plane: Plane-data widgets (Number, Bar, Line, Pie/Donut, Table), an External-metric widget, per-viewer access narrowing, co-editing roles, scheduled email digests with per-audience content, and public page / embed sharing with fast revocation.

Technical approach (details in [research.md](./research.md)):

- **Backend** (`apps/api`, Django + DRF + Celery): new models in `plane/db/models/dashboard.py`, app endpoints under `plane/app/views/dashboard/` (authenticated), unauthenticated read-only endpoints under `plane/space/views/dashboard.py` (same pattern as published projects / `DeployBoard`). A single **audience-scoped widget query engine** (`plane/utils/dashboard/`) reuses the visibility rules of workspace Analytics and the `build_chart` helpers; every call takes an explicit *audience* (viewer access set, or owner-aggregate) that is also part of the cache key.
- **External metrics** reuse `plane.utils.url_security.pinned_fetch_following_redirects` (DNS-pinned, per-hop validation) with a strict header-stripping wrapper for cross-host redirects, 10 s / 1 MB caps, and Fernet-encrypted write-only header values.
- **Public/embed**: unguessable anchor on a dashboard-owned public link record plus a signed embed token; revocation is a Redis "epoch" check (no DB per load), ≤60 s.
- **Digests**: Celery beat tick every minute finds due digests (timezone-aware, idempotent per occurrence via a unique `(digest, occurrence_at)` run row), renders per-audience content as server-side images + HTML email via the existing email stack; recipient-specific signed unsubscribe tokens.
- **Frontend**: `apps/web` (React Router, MobX store, `@plane/propel` / `@plane/blocks` components, `@plane/services` API clients, `@plane/types`), a public/embed route in `apps/space`, i18n keys in `packages/i18n` (all locales), admin toggles in `apps/admin`.

## Technical Context

**Language/Version**: Python 3.12 (Django, DRF 3.18, Celery 5.5) for `apps/api`; TypeScript (strict) + React for `apps/web`, `apps/space`, `apps/admin`

**Primary Dependencies**: Django ORM, DRF, Celery + django_celery_beat, django-redis, `requests` (via `plane.utils.url_security`), `cryptography` Fernet (already used by `plane/license/utils/encryption.py`), MobX, `@plane/propel`, `@plane/blocks`, `@plane/services`, `@plane/types`, `@plane/i18n`. Chart images for email: server-side rendering with **Pillow** (new dependency, added with `uv add`; see research R6) — no headless browser. The repo has no existing server-side chart image renderer (`plane/utils/build_chart.py` only builds querysets).

**Storage**: PostgreSQL (new tables only; no change/backfill of existing data — FR-041); Redis (result cache, revocation epochs, rate-limit counters, run locks)

**Testing**: pytest + pytest-django (`apps/api/plane/tests/{unit,contract}`, run via `docker-compose-test.yml`); Vitest/existing frontend test setup per package for store/util logic; `pnpm check` (format, lint, types); i18n `sync:check`

**Target Platform**: Plane self-managed (Docker) and Plane Cloud; browsers for web/space; email clients for digests

**Project Type**: Web application (monorepo: Django API + React apps)

**Performance Goals**: dashboard load p95 < 800 ms with 300 concurrent viewers (12 widgets); embed load p95 < 300 ms with no per-load DB work; ≥90% of peak widget views served from cache; refresh cycle of 20,000 active dashboards ≤ 5 min; digests sent ≤ 2 min after schedule

**Constraints**: zero cross-project leakage (SC-004); credentials write-only (SC-006); SSRF refusal 100% (SC-007); public revocation ≤ 60 s; uniform responses for missing/disabled/expired public links; additive migrations only

**Scale/Scope**: ≤24 widgets/dashboard, ≤5 digests/dashboard, ≤20 external recipients/digest, 20,000 active dashboards, hundreds of concurrent viewers per dashboard

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only), so it defines no enforceable principles. In its absence the gate is the repository's own rules in `AGENTS.md`; each is checked below.

| Gate (source: AGENTS.md) | Status | How the plan satisfies it |
|---|---|---|
| Existing languages/frameworks/structure | PASS | Django app code in `apps/api/plane/*`, React in `apps/web`/`apps/space`/`apps/admin`, shared packages for types/services/i18n |
| TS strict, typed | PASS | Types in `@plane/types`, services in `@plane/services` |
| State management in `store/` (MobX) | PASS | `apps/web/store/dashboard/*` (existing `dashboard.store.ts` is the legacy home widgets store; new store is namespaced separately) |
| Components from propel / `@plane/blocks` | PASS | Charts/UI composed from propel; Plane-specific composites in `apps/web/components/dashboards` |
| All features require unit tests | PASS | Test plan in quickstart; contract tests for every permission-matrix cell |
| Migrations via `makemigrations`, lockfile committed | PASS | One additive migration per logical step, lockfile regenerated |
| Translations: `en` source, all locales same keys, `translate` skill, `sync:check` | PASS | New `dashboards.json` namespace in all 21 locales |
| New files carry `COPYRIGHT.txt` header | PASS | Applies to every new `.py/.ts/.tsx` |
| uv-managed deps | PASS | One new dependency (Pillow, R6) added via `uv add`, `pyproject.toml` + `uv.lock` committed |

No violations; Complexity Tracking is empty. **Post-design re-check (after Phase 1)**: still PASS — see bottom of research.md for the one open item that is a risk, not a violation.

## Project Structure

### Documentation (this feature)

```text
specs/001-dashboards-digests-sharing/
├── plan.md              # This file
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/
│   ├── app-api.md       # Authenticated endpoints
│   ├── public-api.md    # Unauthenticated public/embed/unsubscribe endpoints
│   └── events-and-jobs.md  # Celery tasks, cache keys, activity events
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/dashboard.py            # Dashboard, DashboardMember, DashboardWidget, DashboardDigest,
│                                     # DigestRecipient, DigestRun, DashboardPublicLink, WorkspaceDashboardSettings
├── db/migrations/0126_*.py           # additive; migrations_lockfile.txt regenerated
├── app/
│   ├── permissions/dashboard.py      # role resolution: owner / editor / viewer / ws-admin-manage-only
│   ├── serializers/dashboard.py      # secret-stripping serializers (write-only header value)
│   ├── urls/dashboard.py
│   └── views/dashboard/              # dashboards, members, widgets, data, digests, public-link, settings
├── space/
│   ├── urls/dashboard.py
│   └── views/dashboard.py            # public page data + embed + unsubscribe (unauthenticated)
├── utils/dashboard/
│   ├── audience.py                   # Audience value object + visible-project resolution (guest rules)
│   ├── query.py                      # widget -> queryset/series; wraps utils/build_chart
│   ├── cache.py                      # audience-keyed result cache, config-version invalidation
│   ├── external_metric.py            # fetch, JSON path, redirect/header policy, secret box
│   ├── public_tokens.py              # embed token signing + revocation epoch
│   ├── render.py                     # chart image + email HTML
│   └── schedule.py                   # next-occurrence / DST logic
├── bgtasks/
│   ├── dashboard_prewarm_task.py
│   ├── dashboard_external_refresh_task.py
│   └── dashboard_digest_task.py
├── throttles/dashboard.py            # public, send-now, test-connection throttles
├── license/utils/instance_config_variables/  # instance toggles (ENABLE_PUBLIC_DASHBOARDS, ENABLE_EXTERNAL_METRICS)
├── celery.py                         # beat entries
└── tests/{unit,contract}/…           # dashboard_* test modules

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/dashboards/…   # list, detail, presentation mode
├── app/(all)/[workspaceSlug]/(settings)/…/dashboards   # Internal sources, digest sender name, public switch
├── app/routes/core.ts                                   # route registration
├── components/dashboards/                               # grid, widget frame, widget editor, share, digest dialogs
├── services/dashboard/ (or @plane/services)             # API client
└── store/dashboards/                                    # MobX stores

apps/space/app/dashboards/[anchor]/…                     # public page + /embed variant
apps/admin/…                                             # instance toggles
packages/types/src/dashboards.ts
packages/services/src/dashboards/
packages/i18n/src/locales/*/dashboards.json
```

**Structure Decision**: Extend the existing monorepo in place — no new services. The authenticated surface lives in `plane/app`, the unauthenticated surface in `plane/space` (mirrors published projects), shared logic in `plane/utils/dashboard`, scheduling in Celery beat. Frontend splits authenticated UI (`apps/web`) from public/embed UI (`apps/space`) so the public bundle cannot import editing code.

## Complexity Tracking

None — no constitution violations to justify.
