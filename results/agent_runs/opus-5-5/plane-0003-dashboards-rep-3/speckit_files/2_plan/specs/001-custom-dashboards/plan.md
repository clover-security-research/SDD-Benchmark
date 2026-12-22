# Implementation Plan: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Branch**: `001-custom-dashboards` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-custom-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspace dashboards are boards of widgets on a 12-column grid: Number, Bar, Line, Pie/Donut, Table
and External metric. They can be co-edited and shared (Private / Specific people / Workspace), and
viewers can apply personal filters, open presentation mode, export to PNG/CSV, drill in and duplicate.
Dashboards can also send scheduled email digests (to members and external addresses) and be shared
read-only as a public page or wiki embed. Workspace and instance admins control the feature.

**Technical approach**

- **Backend** (Django/DRF in `apps/api`):
  - New `WorkspaceDashboard*` models and a per-request permission policy that implements the FR-005
    matrix.
  - A widget compute service that reuses `build_analytics_chart` under an explicit `VisibilityScope`:
    project membership plus the guest own-items rule.
  - A Redis result cache keyed by widget config version, filters, scope fingerprint and audience.
  - Celery beat tasks for background refresh, external fetches and digest dispatch.
  - The existing SSRF-safe `pinned_fetch_following_redirects`, extended so headers are sent to the
    original origin only.
  - Public pages built on the existing `DeployBoard` anchor, plus generation-bound JWT embed tokens
    whose revocation is enforced through a 30-second share-state cache.
- **Frontend**:
  - Shared widget renderers in `@plane/blocks`, built on the existing recharts wrappers.
  - Editing and viewing in `apps/web` (React Router + MobX, with `react-grid-layout` for the grid).
  - Public and embed routes in `apps/space`.
  - Toggles in `apps/admin`.
  - Settings and sidebar entries through the existing constants registries.

Research ([research.md](./research.md)) found five gaps between the spec's assumptions and the
codebase. Each is resolved there:

- There is no workspace feature-flag mechanism (R-01).
- There is no workspace activity feed (R-02).
- `DeployBoard.is_disabled` is unenforced (R-13).
- The SSRF client forwards headers on redirects (R-08).
- There is no server-side imaging for digests (R-11).

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2.17, DRF 3.18.3) for `apps/api`; TypeScript (strict) /
React with React Router v8 framework mode for `apps/web`, `apps/space`, `apps/admin`; Node per repo
engines.

**Primary Dependencies**:
- Existing, reused: Celery 5.5 + django_celery_beat (DatabaseScheduler), django-redis, PyJWT 2.15,
  requests 2.33 with `plane.utils.url_security`, `cryptography` (Fernet via
  `plane.license.utils.encryption`), recharts (via `@plane/blocks/charts/*`), MobX, SWR, `@plane/i18n`.
- New:
  - `matplotlib` (Agg) for digest PNGs (R-11).
  - `react-grid-layout` for the grid editor (R-15).
  - `html-to-image` for client PNG export (R-15).

  All new JS dependencies are added through the pnpm `catalog:`.

**Storage**: PostgreSQL. Eight new tables and one generic `workspace_features` table; the
existing `deploy_boards` table gains a `dashboard` entity type (migration `0126_workspace_dashboards`).
Redis holds computed results, the scope registry, share state, feature-flag cache, send-now locks and
viewer HyperLogLogs. Email goes out through the instance SMTP configuration.

**Testing**: pytest (`unit`, `contract` markers) in the `docker-compose-test.yml` stack; Vitest in
`packages/blocks` (node + jsdom), `packages/services`, and a new Vitest config for `packages/utils`.
`apps/web` and `apps/space` have no test harness, so testable logic is placed in packages.

**Target Platform**: Linux containers. These are the API (gunicorn/uvicorn), the Celery worker and
beat, the web/space/admin static and SSR apps behind Caddy, Plane Cloud, and self-managed 1.13.

**Project Type**: Web application in a monorepo (Django API + React apps + shared TS packages).

**Performance Goals**:
- A 12-widget dashboard loads in under 800 ms p95 with 300 viewers per minute (SC-002).
- At least 90 % of widget loads at the Monday peak come from cache (SC-003).
- A background refresh cycle covers 20k dashboards in under 5 minutes (SC-004).
- Embeds load in under 300 ms p95 (SC-005).
- 99 % of digests are sent within 2 minutes of schedule (SC-006).

**Constraints**:
- Results never cross visibility scopes or audiences (FR-016).
- Public and embed responses contain only aggregates (FR-041).
- Embeds stop serving data within 60 s of revocation (FR-043).
- External fetches: 10 s timeout, 1 MB cap, at most 5 redirects, header sent only to the original
  origin, no private, loopback or link-local destinations unless operator-permitted (FR-024).
- Header secrets are write-only (FR-021).
- All UI text is translatable (FR-050).
- New source files need the `COPYRIGHT.txt` header.

**Scale/Scope**:
- Up to 24 widgets per dashboard, 5 digests per dashboard, 20 external recipients per digest.
- About 20k recently opened dashboards per refresh cycle.
- Seven user stories and 51 functional requirements.
- Roughly 9 backend modules, 4 frontend apps/packages touched, and about 25 new i18n keys per locale.

No `NEEDS CLARIFICATION` items remain. Every unknown was resolved in research.md (R-01 to R-19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and has no ratified
principles. The gates below come from the repository's binding guide `AGENTS.md` and the spec's
non-negotiable trust properties. Ratifying a real constitution is left to `/speckit-constitution`.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Use existing languages, frameworks and structure: Django app in `apps/api`, MobX stores in each app's `store/`, shared code in `packages/*` (AGENTS.md) | PASS | PASS | Project Structure below. There are no new apps or services. |
| G2 | Internal deps via `workspace:*`, external via `catalog:`; Python deps via `uv add` with `uv.lock` committed (AGENTS.md) | PASS | PASS | R-11 and R-15 list the 3 new deps and how they are added. |
| G3 | Primitives come from `@makeplane/propel`; composite components go in `@plane/blocks` with subpath imports (AGENTS.md) | PASS | PASS | Widget renderers are in `packages/blocks/src/workspace-dashboard/`, exported as `@plane/blocks/workspace-dashboard/*`. |
| G4 | All features need unit tests using each package's existing framework (AGENTS.md) | PASS | PASS | R-19 and quickstart §1. pytest for the API, Vitest for packages. |
| G5 | Migrations come from `makemigrations`, with the lockfile committed and never hand-edited (AGENTS.md) | PASS | PASS | data-model.md: a single `0126_workspace_dashboards` migration. |
| G6 | Translations: `en` is the source of truth, every locale has the same keys, use the `translate` skill and `sync:check` (AGENTS.md) | PASS | PASS | R-15 adds the `dashboards.*` keys, including palette keys that are already referenced but missing. |
| G7 | Strict TypeScript, oxfmt/OxLint clean, COPYRIGHT header on new `.py`/`.ts`/`.tsx` (AGENTS.md) | PASS | PASS | Enforced by `pnpm check` and the CI copyright check (quickstart §1). |
| G8 | Trust: no view of work the person cannot otherwise see; public views share numbers, not work (spec FR-015/016/041, SC-007) | PASS | PASS | R-04, R-05 and R-06, and the forbidden-key contract tests in contracts/public-api.md. |
| G9 | Security: SSRF protections are reused and not reinvented; secrets are write-only; sharing can be revoked (spec FR-021/024/043, SC-008/009) | PASS | PASS | R-08 reuses and extends `url_security`. R-09 uses Fernet. R-13 bounds revocation with generation and a 30 s cache. |
| G10 | Simplicity: reuse existing mechanisms (analytics chart builder, DeployBoard, instance config, email pattern, beat) before adding new ones | PASS (justified exceptions) | PASS (justified exceptions) | See Complexity Tracking. |

**Result**: All gates pass. The deviations from "reuse only" are justified under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-custom-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # Authenticated /api/workspaces/<slug>/… + instance admin endpoints
│   ├── public-api.md    # /api/public/… public page, embed, unsubscribe + space routes
│   ├── embed-token.md   # Embed JWT format, verification, revocation
│   └── digest-email.md  # Digest email envelope, body, attachments
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml / uv.lock                        # + matplotlib
├── templates/emails/dashboards/digest.html         # digest email template
└── plane/
    ├── db/
    │   ├── models/workspace_dashboard.py           # WorkspaceDashboard, …Member, …Widget, …ExternalSource,
    │   │                                           # …Digest, …DigestRecipient, …DigestSend, …Setting, …Activity
    │   ├── models/workspace.py                     # + WorkspaceFeature
    │   ├── models/deploy_board.py                  # + ("dashboard", "Dashboard") entity type
    │   └── migrations/0126_workspace_dashboards.py
    ├── app/
    │   ├── permissions/workspace_dashboard.py      # DashboardAccess policy (FR-005 matrix), WorkspaceFeatureEnabled
    │   ├── serializers/workspace_dashboard.py      # editor / viewer serializers, digest, settings
    │   ├── views/workspace_dashboard/              # dashboard, member, widget, digest, public, activity, settings
    │   └── urls/workspace_dashboard.py
    ├── space/
    │   ├── serializers/dashboard.py                # public-only serializers (aggregates)
    │   ├── views/dashboard.py                      # anchor, embed, unsubscribe
    │   └── urls/dashboard.py
    ├── license/
    │   ├── api/views/workspace_feature.py          # instance-admin per-workspace feature toggles
    │   └── urls.py                                 # + routes
    ├── utils/
    │   ├── url_security.py                         # + origin_only_headers on redirects
    │   ├── feature_flags.py                        # is_workspace_feature_enabled (cached)
    │   ├── instance_config_variables/core.py       # + DASHBOARDS category keys
    │   └── dashboards/
    │       ├── scope.py                            # VisibilityScope + fingerprint
    │       ├── compute.py                          # measures/axes/table on top of build_chart
    │       ├── cache.py                            # result cache, scope registry, share-state cache
    │       ├── external_fetch.py                   # SSRF-safe fetch, JSON path, allowlist math
    │       ├── json_path.py
    │       ├── schedule.py                         # next_run_at (zoneinfo, DST, month end)
    │       ├── embed_token.py
    │       ├── render_png.py                       # matplotlib light-theme renderers
    │       ├── mailer.py                           # shared SMTP connection/send helper
    │       └── metrics.py                          # OpenTelemetry instruments
    ├── throttles/dashboard.py                      # test-connection, public, unsubscribe throttles
    ├── bgtasks/
    │   ├── workspace_dashboard_refresh_task.py     # refresh tick + per-dashboard refresh
    │   ├── workspace_dashboard_external_task.py    # external fetch tick + fetch
    │   ├── workspace_dashboard_digest_task.py      # dispatch_due_digests + send_digest
    │   └── workspace_dashboard_activity_task.py
    ├── celery.py / settings/common.py              # beat entries, CELERY_IMPORTS, dashboards queue
    └── tests/
        ├── unit/utils/test_dashboard_*.py          # scope, compute, schedule, json_path, external_fetch, embed_token
        ├── unit/bg_tasks/test_workspace_dashboard_*.py
        ├── contract/app/test_workspace_dashboard_*.py
        └── contract/space/test_public_dashboard_*.py

packages/
├── types/src/workspace-dashboard/                  # TWorkspaceDashboard, TDashboardWidget, TWidgetData, digest, settings
├── constants/src/workspace-dashboard.ts            # widget types, measures, axes, limits (24/5/20/50), refresh intervals
├── constants/src/workspace.ts                      # + "dashboards" sidebar nav item (workspace_dashboards key)
├── constants/src/settings/workspace.ts             # + "dashboards" in FEATURES group
├── services/src/workspace-dashboard/               # WorkspaceDashboardService, SitesDashboardService (+ tests)
├── utils/src/workspace-dashboard/                  # filter merge, layout validation, drill-in params (+ Vitest)
├── blocks/src/workspace-dashboard/                 # WidgetFrame, Number/Bar/Line/Pie/Table/External renderers,
│                                                   # StaleBadge, export-png (html-to-image) (+ Vitest)
└── i18n/src/locales/*/                             # dashboards.* keys in all locales

apps/web/
├── app/routes/core.ts                              # + :workspaceSlug/dashboards, /:dashboardId, /:dashboardId/present,
│                                                   #   settings/dashboards
├── app/(all)/[workspaceSlug]/(projects)/dashboards/          # list, detail, header
├── app/(all)/[workspaceSlug]/(dashboards-present)/[dashboardId]/present/page.tsx   # chrome-less layout
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx
├── components/workspace-dashboards/                # grid editor, widget editor modal, pickers, share modal,
│                                                   # digest modal, public-access panel, filters bar, activity
├── store/workspace-dashboards/                     # WorkspaceDashboardsStore, WidgetStore, DigestStore (MobX)
│   └── (registered in store/root.store.ts)
└── hooks/store/use-workspace-dashboards.ts

apps/space/
├── app/routes.ts                                   # + dashboards/:anchor, embed/dashboards/:token,
│                                                   #   dashboards/unsubscribe/:token
├── app/dashboards/…, app/embed/dashboards/…        # SSR loaders + headers (frame-ancestors)
└── store/dashboard-public.store.ts

apps/admin/
├── app/routes.ts + app/(all)/(dashboard)/dashboards/page.tsx   # instance toggles, ranges, workspace features
└── hooks/use-sidebar-menu/core.ts                  # + Dashboards entry
```

**Structure Decision**: Use the existing monorepo layout. Backend code goes in the `apps/api/plane`
Django project, with app endpoints under `plane/app`, anonymous endpoints under `plane/space`, and
instance-admin endpoints under `plane/license`. Domain logic shared by views and Celery tasks lives in
`plane/utils/dashboards/`.

On the frontend, presentation that both web and space use goes in `@plane/blocks`, typed contracts in
`@plane/types`, API clients in `@plane/services`, and pure helpers in `@plane/utils`. App-specific
screens and MobX stores stay inside each app.

New names use the `workspace-dashboard` / `WorkspaceDashboard` prefix to avoid the legacy Home
"dashboard" code (research R-03).

## Phase 0: Research (complete)

See [research.md](./research.md). Key decisions:

| ID | Topic | Decision |
|---|---|---|
| R-01 | Feature flag | New generic `WorkspaceFeature` + backend permission; default from instance config |
| R-02 | Activity feed | `WorkspaceDashboardActivity` + Celery writer, shown in settings and dashboard panel |
| R-04 | Visibility | `VisibilityScope` = full projects ∪ guest own-only projects, per request |
| R-05 | Caching | Key = widget, config_version, filters_hash, scope_fingerprint, audience; refresher replays recent scopes |
| R-06 | Leak prevention | Separate editor/viewer/public serializers plus forbidden-key tests |
| R-07 | Background work | Beat ticks (5 min refresh, 1 min external, 1 min digests) on a `dashboards` queue |
| R-08 | SSRF | Reuse `pinned_fetch_following_redirects` + `origin_only_headers`; allowlist = workspace ∩ operator − never-permitted |
| R-09 | Secrets | Fernet-encrypted header value, write-only API, cleared on origin change and on duplicate |
| R-10/R-12 | Digests | `next_run_at` via zoneinfo, `SKIP LOCKED` dispatch, idempotent send records, hashed per-recipient unsubscribe tokens |
| R-11 | Digest images | matplotlib Agg PNG, inline CID |
| R-13 | Public/embed | DeployBoard anchor + `public_generation`; HS256 JWT with purpose-derived key; 30 s share-state cache |
| R-14 | Permissions | One policy module implementing the FR-005 matrix; 404 for no access |
| R-15 | Frontend | react-grid-layout, shared renderers in blocks, html-to-image, server CSV |
| R-16 | Admin settings | Instance config keys + admin page; `WorkspaceDashboardSetting` |
| R-17 | Concurrency | `config_version` optimistic lock → 409 "widget changed" |

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, fields, validation, state transitions, Redis keys.
- [contracts/app-api.md](./contracts/app-api.md): authenticated REST contract with a role column per
  endpoint.
- [contracts/public-api.md](./contracts/public-api.md): anonymous public, embed and unsubscribe
  contract, plus the space routes and their headers.
- [contracts/embed-token.md](./contracts/embed-token.md): embed credential format and revocation.
- [contracts/digest-email.md](./contracts/digest-email.md): email envelope, body and attachments.
- [quickstart.md](./quickstart.md): automated and manual validation, mapped to user stories and success
  criteria.

### Delivery order (input for `/speckit-tasks`)

1. **Foundation**: models + migration, `WorkspaceFeature`, permission policy, scope/compute/cache,
   types/constants/services.
2. **US1 + US2 + US3 (P1, MVP)**: CRUD, widgets, grid, viewer filters, CSV/drill-in, presentation
   mode, sharing/members/transfer/duplicate, sidebar + empty state, refresh task.
3. **US4 (P2)**: digests, scheduler, renderer, email, unsubscribe.
4. **US5 (P2)**: url_security extension, external fetch, widget, test connection, internal sources.
5. **US6 (P2)**: public share, embed tokens, space routes, share-state cache, throttles.
6. **US7 (P3)**: admin pages, workspace settings, activity feed views, metrics.

Each story is independently testable, following the spec's "Independent Test" sections.

### Post-design Constitution Check

The gate table was re-evaluated after Phase 1 and all gates still pass. The design adds no new
services or apps. Every requirement that touches trust has a named contract test in quickstart §1.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New generic `WorkspaceFeature` model (the spec assumed one existed) | FR-046 requires the backend to refuse every dashboard endpoint, task and public page when the flag is off, and the Cloud beta must be limited to design partners | A frontend-only flag cannot block the API. An instance-wide env var cannot target individual workspaces. |
| New `WorkspaceDashboardActivity` instead of the "existing workspace activity feed" | No workspace feed exists, and FR-049 needs one | A generic cross-entity workspace feed is out of scope. `IssueActivity` needs a project and issue. |
| New dependency `matplotlib` | Digest emails need raster chart images (FR-030) and no imaging library exists | A headless browser is heavier and adds sandbox risk. SVG does not render in Gmail or Outlook. Third-party chart services would leak data. |
| New dependencies `react-grid-layout`, `html-to-image` | 12-column drag/resize grid (FR-007) and PNG export (FR-017) | Building resize and collision on pragmatic-drag-and-drop means substantially more custom code. Hand-rolled SVG→canvas does not cover Number or Table widgets. |
| Dedicated Redis result cache instead of `cache_response` | Results must be keyed on effective visibility and audience (FR-016), and the existing decorator is per user and disabled under DEBUG | Caching per user defeats SC-003. A cache without the scope in its key violates FR-016. |
| `dashboards` Celery queue | Keeps refresh, fetch and digest load from delaying existing notification and webhook tasks | A single default queue risks starving the 2-minute digest SLA at the Monday peak. |
