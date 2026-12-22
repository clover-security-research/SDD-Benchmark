# Implementation Plan: Workspace Dashboards, Scheduled Digests & Sharing

**Branch**: `001-workspace-dashboards` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspace admins and members get custom dashboards: up to 24 widgets on a 12-column grid. The widget types are Number, Bar, Line, Pie/Donut, Table and External metric. Dashboards can be shared Private, with Specific people, or with the whole Workspace, and editors can co-edit them. Viewers get personal filters, presentation mode, CSV/PNG export and drill-in. Owners can also set up scheduled email digests, a revocable public page and wiki embeds.

The approach extends Plane's existing stack and does not add services:

- **Backend.** New Django models and DRF endpoints in `apps/api`, under `plane.app` for signed-in users and `plane.space` for public access.
  - Widget data comes from one visibility helper: Analytics' membership rule plus guest "own work items only" restrictions.
  - Aggregation reuses `utils/build_chart.py`.
  - Results are cached in Redis, keyed by widget, config version, filters and a *visibility fingerprint*, so owner-view results never leak to narrower viewers.
- **Background jobs.** Celery beat runs digests (DST-aware `next_run_at`), external-metric fetches and a cache warmer. Fetches use the existing SSRF-safe `url_security` client, extended to drop headers on cross-host redirects and to keep loopback and link-local blocked even when an address is on the allow-list.
- **Public sharing.** Public pages reuse the `DeployBoard` anchor. Embeds are 365-day signed tokens that are also checked against a ≤ 60 s cached share state, so revocation works.
- **Digest emails.** Images are rendered server-side with matplotlib.
- **Frontend.** New `workspace-dashboard` types, constants, services and utils packages, MobX stores and components in `apps/web` (`react-grid-layout` with the `@plane/blocks` charts), public and embed routes in `apps/space`, and instance settings in `apps/admin`.

Each decision, with its rationale, is in [research.md](./research.md).

## Technical Context

**Language/Version**:
- Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`), Django 5.2, DRF 3.18.
- TypeScript (strict) with React 18 and React Router 8 (`apps/web`, `apps/space`, `apps/admin`).

**Primary Dependencies**:
- Existing, backend: Django, DRF, Celery 5.5 + `django_celery_beat`, `django-redis`, `requests` through `plane.utils.url_security`, PyJWT, `cryptography` (Fernet through `plane.license.utils.encryption`), pytz/zoneinfo.
- Existing, frontend: MobX, recharts through `@plane/blocks` charts, `@makeplane/propel`, `@plane/i18n`.
- **New**: `matplotlib` (API, digest images; R-12) and `react-grid-layout` (pnpm catalog, `apps/web`; R-07).

**Storage**:
- PostgreSQL: new tables listed in [data-model.md](./data-model.md), plus a choices-only change to `deploy_boards`.
- Redis: result cache, share-state cache, warmer fingerprints and locks.
- No object storage is needed. Digest images are generated per send and attached inline.

**Testing**:
- Backend: pytest + pytest-django + factory-boy + freezegun, in the Docker test stack (`docker-compose-test.yml`), with `unit` and contract markers, in `plane/tests/unit/**` and `plane/tests/contract/{app,space}/**`.
- Frontend: vitest for pure helpers in `packages/utils`; this adds a `test` script like the one in `packages/services`.
- `pnpm check`, plus [quickstart.md](./quickstart.md) for UI flows. `apps/web` and `apps/space` have no unit runner.

**Target Platform**:
- Linux containers: the API, worker and beat-worker images, plus Cloud and self-managed deployments.
- Evergreen browsers for web and space.
- Embeds must render inside Confluence, Notion and Google Sites iframes.

**Project Type**: Web application. This is a monorepo with a Django API, React Router SPAs (web, space, admin) and shared TS packages.

**Performance Goals**:
- SC-002: p95 < 800 ms for 12-widget opens with 300 viewers per minute, and ≥ 90% cache hits at peak.
- SC-003: embed p95 < 300 ms.
- SC-004: 99% of digests arrive within 2 minutes.
- SC-005: one warm cycle over 20k active dashboards takes < 5 min.

**Constraints**:
- Zero visibility leaks (SC-006) and zero public payload leaks or disallowed fetches (SC-007).
- Revocation within ≤ 60 s (SC-008).
- External fetches: 10 s timeout, 1 MiB body, ≤ 5 redirects.
- Limits: 24 widgets per dashboard, 5 digests per dashboard, 20 external recipients per digest.
- Strict TS. Every string is translatable. COPYRIGHT header on new `.py/.ts/.tsx` files.

**Scale/Scope**:
- Around 20k active dashboards and Monday-09:00 peaks.
- 6 widget types, 4 instance keys, 1 workspace settings record.
- Roughly 9 new models, about 35 API endpoints, 3 space routes and 4 web routes.

All Technical Context items are resolved. No `NEEDS CLARIFICATION` remains (see [research.md](./research.md) R-01…R-23).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unratified template and has no principles. The gates below come from `AGENTS.md`, which binds this repository, and from the spec's non-negotiables (research R-01).

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Use existing languages/frameworks/structure (user input, AGENTS.md) | PASS | PASS | Django/DRF/Celery in `apps/api`; React Router + MobX in apps; shared code in `packages/*`; nothing new at service level |
| G2 | Deps via `catalog:` / `workspace:*`; Python via uv with `uv.lock` committed (AGENTS.md) | PASS | PASS | `react-grid-layout` added to the pnpm catalog; `uv add matplotlib==…` with the lock committed (R-07, R-12) |
| G3 | Migrations via `makemigrations`; lockfile committed, never hand-edited (AGENTS.md) | PASS | PASS | One `db` migration, `workspace_dashboards`; `migrations_lockfile.txt` regenerated (data-model.md header) |
| G4 | Every feature has unit tests in the package's existing framework (AGENTS.md) | PASS | PASS | pytest unit and contract suites; vitest in `packages/utils` using the monorepo's existing vitest catalog entry (R-23) |
| G5 | MobX stores in the app's `store/`; propel primitives; `@plane/blocks` composites via subpath imports (AGENTS.md) | PASS | PASS | `apps/web/store/workspace-dashboard/`, `apps/space/store/`; charts from `@plane/blocks/charts/*` (R-19) |
| G6 | All UI strings translatable; `en` is the source; all locales have the same keys; `sync:check` (AGENTS.md, FR-043) | PASS | PASS | New `dashboard` namespace registered in `packages/i18n/src/constants/namespaces.ts` (R-19) |
| G7 | COPYRIGHT header on new `.py/.ts/.tsx`; PR against `preview` (AGENTS.md) | PASS | PASS | Applies to every new source file listed below |
| G8 | Visibility parity with Plane: no person sees work they cannot open (spec FR-015/016, SC-006) | PASS | PASS | Single `visibility.py` path, fingerprinted cache, owner-view isolation (R-03, R-05) |
| G9 | Public and unauthenticated exposure limited to FR-037 (spec SC-007) | PASS | PASS | Allow-list serializers, no public row/CSV routes, neutral errors (contracts/public-api.md) |
| G10 | Outbound requests contained (spec FR-022/023, SC-007) | PASS | PASS | Reuses `url_security` pinned client; per-hop checks; `never_allow`; header drop on host change (R-09, R-10) |
| G11 | Error handling: try/except with proper types and logging (AGENTS.md) | PASS | PASS | Typed fetch error codes; per-recipient SMTP errors recorded; Celery tasks log with `log_exception` |

**Result: all gates pass. No violations, so Complexity Tracking is empty.**

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       #   authenticated REST API + permission-matrix map
│   ├── public-api.md    #   public page / embed / unsubscribe API + space routes
│   ├── settings-api.md  #   workspace settings, instance flag and config keys
│   └── digest-email.md  #   digest email envelope, body, attachments, prohibitions
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml / uv.lock                     # + matplotlib
├── migrations_lockfile.txt                      # regenerated by makemigrations
├── templates/emails/dashboards/
│   ├── digest.html                              # digest email (contracts/digest-email.md)
│   ├── digest.txt
│   └── owner_inactive.html                      # "transfer ownership" notice to admins
└── plane/
    ├── celery.py                                # + beat: digests (1 min), external fetch (1 min), warmer (5 min)
    ├── db/models/
    │   ├── dashboard.py                         # Dashboard, DashboardMember, DashboardWidget, DashboardExternalSource,
    │   │                                        # DashboardDigest(+Recipient, +Send), DashboardActivity, WorkspaceDashboardSetting
    │   ├── deploy_board.py                      # + "dashboard" entity choice
    │   └── __init__.py                          # exports
    ├── db/migrations/0126_workspace_dashboards.py   # number assigned by makemigrations
    ├── app/
    │   ├── serializers/dashboard.py             # role-shaped serializers, config validation
    │   ├── permissions/dashboard.py             # DRF permission classes mapped to FR-040
    │   ├── views/dashboard/
    │   │   ├── base.py                          # CRUD, transfer, duplicate, opened, activity
    │   │   ├── member.py
    │   │   ├── widget.py                        # widgets, layout, eligible-projects, preview, test-connection
    │   │   ├── data.py                          # batch/per-widget data, rows, export.csv
    │   │   ├── digest.py                        # digests, recipients, send-now, send-preview, sends
    │   │   ├── public.py                        # public toggle, rotate, embed-code
    │   │   └── settings.py                      # workspace dashboard-settings, dashboard-activity
    │   └── urls/dashboard.py                    # included from app/urls/__init__.py
    ├── space/
    │   ├── views/dashboard.py                   # anchor + embed + unsubscribe endpoints
    │   ├── serializer/dashboard.py              # PublicDashboard / PublicWidgetResult (allow-list)
    │   └── urls/dashboard.py
    ├── license/api/views/workspace.py           # + per-workspace dashboards flag
    ├── throttles/dashboard.py                   # test-connection, send-preview throttles
    ├── bgtasks/
    │   ├── dashboard_digest_task.py             # dispatch_due_digests, send_dashboard_digest
    │   ├── dashboard_external_metric_task.py    # dispatch_due_fetches, fetch_external_metric
    │   └── dashboard_cache_warm_task.py         # warm_active_dashboards (chunked fan-out)
    ├── utils/
    │   ├── url_security.py                      # + drop_headers_on_host_change, never_allow (backward compatible)
    │   ├── ip_address.py                        # + never_allow pass-through in resolve_and_validate
    │   ├── instance_config_variables/core.py    # + 4 dashboard keys
    │   └── dashboards/
    │       ├── access.py                        # resolve_dashboard_role, eligible_projects
    │       ├── visibility.py                    # resolve_visibility, visible_issues
    │       ├── aggregate.py                     # measures, group-by, table rows (reuses build_chart)
    │       ├── cache.py                         # keys, soft-expiry, locks, fingerprints, share-state cache
    │       ├── external_metric.py               # fetch_metric, HARD_BLOCKED, error mapping
    │       ├── json_path.py
    │       ├── schedule.py                      # next_run (zoneinfo, DST rules)
    │       ├── embed_token.py                   # issue/verify JWT
    │       ├── digest_render.py                 # matplotlib PNGs, CSVs, email assembly
    │       ├── duplicate.py
    │       └── activity.py
    └── tests/
        ├── unit/utils/dashboards/               # visibility, aggregate, cache keys, json_path, schedule, embed_token, HARD_BLOCKED
        ├── unit/bg_tasks/                       # test_dashboard_digest_task.py, test_dashboard_external_metric_task.py,
        │                                        # test_dashboard_cache_warm_task.py, test_url_security.py (extended)
        ├── contract/app/                        # test_dashboard_permissions_app.py, test_dashboard_visibility_app.py,
        │                                        # test_dashboard_widgets_app.py, test_dashboard_digests_app.py,
        │                                        # test_dashboard_duplicate_app.py, test_dashboard_settings_app.py
        └── contract/space/                      # test_dashboard_public_payload.py, test_dashboard_embed_revocation.py,
                                                 # test_dashboard_unsubscribe.py

packages/
├── types/src/workspace-dashboard/               # TWorkspaceDashboard, TDashboardWidget, TWidgetResult, TDashboardDigest, …
├── constants/src/workspace-dashboard.ts         # widget types, measures, group-bys, limits, refresh intervals
├── services/src/workspace-dashboard/
│   ├── workspace-dashboard.service.ts           # contracts/app-api.md
│   └── sites-workspace-dashboard.service.ts     # contracts/public-api.md
├── utils/src/workspace-dashboard/               # layout validation, filter merge, chart mapping (+ vitest tests)
├── i18n/src/locales/<lang>/dashboard.json       # new namespace in every locale
└── i18n/src/constants/namespaces.ts             # + "dashboard"

apps/web/
├── app/routes/core.ts                           # + dashboards list/detail/present routes, settings route
├── app/(all)/[workspaceSlug]/(projects)/dashboards/
│   ├── page.tsx                                 # list
│   └── [dashboardId]/page.tsx                   # view/edit
├── app/(all)/[workspaceSlug]/dashboards/[dashboardId]/present/page.tsx   # chrome-less presentation
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx
├── store/workspace-dashboard/                   # dashboard.store.ts, widget.store.ts, digest.store.ts (+ root.store.ts wiring)
├── hooks/store/use-workspace-dashboard.ts
└── components/workspace-dashboard/              # list, grid, widget frame/menu, widget editor, filters bar,
                                                 # share modal, digest editor, public/embed panel, presentation
                                                 # (+ sidebar user-menu.tsx: GUEST access, flag gating)

apps/space/
├── app/routes.ts                                # + dashboards/:anchor, embed/dashboards/:token, dashboards/unsubscribe/:token
├── app/dashboards/…, app/embed/dashboards/…     # route modules
├── store/workspace-dashboard.store.ts
└── components/workspace-dashboard/              # read-only grid, unavailable/expired views, unsubscribe page

apps/admin/
└── app/(all)/(dashboard)/dashboards/            # instance keys page (+ workspace list flag toggle)
```

**Structure Decision**: The existing monorepo layout is used as-is.

- The backend feature lives in `apps/api/plane` under the standard `db/models`, `app/{views,serializers,urls,permissions}`, `space/…`, `bgtasks` and `utils` folders. Feature logic is grouped in `utils/dashboards/` so that views, tasks and public endpoints share one implementation of visibility, caching and fetching.
- The frontend follows the established split: types, constants, services and utils in `packages/*`; stores and components per app.
- The `workspace-dashboard` prefix keeps the new code clear of the existing *home* `dashboard` store, service and types (R-02).

## Implementation Phasing (for `/speckit-tasks`)

Phases follow the spec priorities. Each one can be shipped and validated on its own with [quickstart.md](./quickstart.md).

1. **Foundation**:
   - Models, migration, instance keys, workspace settings and flag.
   - `access.py`, `visibility.py`, `cache.py`.
   - Types, constants and services; i18n namespace.
2. **US1 + US2 (P1)**:
   - CRUD, members/access, widgets/layout, eligible projects.
   - Data, rows and CSV endpoints; grid UI; filters; drill-in.
   - Presentation mode, activity, sidebar.
   - Permission-matrix and visibility contract tests.
3. **US3 (P2)**: digests, scheduling and DST, matplotlib rendering, email template, unsubscribe (API + space page), send-now/preview, owner-inactive handling.
4. **US4 (P2)**: public toggle/rotate on `DeployBoard`, embed JWT, share-state cache and revocation, space public and embed routes, containment tests.
5. **US5 (P3)**: `url_security` extensions, external source model and UI, test-connection, fetch scheduler, internal-sources settings (web + admin), SSRF tests.
6. **US6 (P3)**: duplicate service and UI.
7. **Polish**: cache warmer and peak-load checks (SC-002/003/005), translations for all locales, `pnpm check`, full backend suite.

## Post-Design Constitution Re-check

The gates were re-evaluated after Phase 1 (see the "Post-design" column above). The design adds two dependencies, both through the sanctioned managers (uv, pnpm catalog). It adds no new service or runtime. It changes shared code (`url_security`, `ip_address`) only through new parameters whose defaults are unchanged, so webhook and link-preview behaviour stays the same; existing tests in `test_url_security.py` and `test_ssrf_advisories.py` must keep passing. **All gates PASS.**

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Section intentionally empty.
