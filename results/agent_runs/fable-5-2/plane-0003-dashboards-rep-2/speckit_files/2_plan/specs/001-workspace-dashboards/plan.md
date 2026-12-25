# Implementation Plan: Workspace Dashboards — Custom Dashboards, Scheduled Digests & Sharing

**Branch**: `001-workspace-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let workspace admins and members build dashboards from widgets (number, bar, line, pie, table, external metric), share and co-edit them, schedule email digests, and publish a read-only public page and embeds.

Technical approach, in the repository's existing stack:

- **Backend** (`apps/api`, Django/DRF/Celery): new models for dashboards, members, widgets, digests and settings; a single **access resolver** implementing the spec's permission table; a single **scope** function that narrows every widget query to what the requesting person (or, for public pages and digests, the owner) can open, with results cached in Redis under a key derived from that entitlement so a result can never be served across people with different access; external metrics fetched only through the existing address-pinning client with per-hop destination checks; digests dispatched by a per-minute Celery beat task; public pages built on the existing `DeployBoard` publishing record with a per-load revocation check.
- **Frontend**: dashboard pages and a MobX store in `apps/web`; shared widget renderers in `@plane/blocks`; public page, embed and unsubscribe routes in `apps/space`; instance switches in `apps/admin`; strings in `@plane/i18n` for every locale.

Details and alternatives: [research.md](./research.md). Entities: [data-model.md](./data-model.md). Interfaces: [contracts/](./contracts/). Validation: [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript in strict mode with React 19 (`apps/web`, `apps/space`, `apps/admin`, `packages/*`)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 + `django_celery_beat`, `requests` 2.33 (through `plane/utils/url_security.py`), `cryptography` (Fernet), React Router 7, MobX, SWR, recharts, `@makeplane/propel`, `@plane/blocks`. New: `matplotlib` (digest images, backend), `react-grid-layout` and `html-to-image` (pnpm catalog)

**Storage**: PostgreSQL (new tables in the `db` app, one generated migration + `migrations_lockfile.txt`); Redis via the Django cache for widget results, public state, counters and throttles; existing `deploy_boards` and `instance_configurations` tables reused

**Testing**: pytest (`apps/api/plane/tests/unit`, `…/contract`) run through `docker-compose-test.yml`; vitest in `packages/blocks` and `packages/services`; `pnpm check` (oxfmt, OxLint, tsc); `pnpm --filter=@plane/i18n sync:check`

**Target Platform**: Linux containers (API, worker, beat-worker, web, space, admin) behind the existing proxy; evergreen browsers; cloud and self-managed

**Project Type**: Web application in a pnpm/turbo monorepo — Django API plus React apps and shared packages

**Performance Goals**: 12-widget dashboard displayed < 800 ms p95 with 300 opens in a minute (SC-002); ≥ 90% of widget views from prepared results at peak (SC-003); preparation for 20,000 active dashboards within 5 minutes (SC-004); embed < 300 ms p95 (SC-005); 99% of digests within 2 minutes of schedule (SC-006)

**Constraints**: No result shown across people with different access (FR-015); role-limited payloads (FR-016, FR-042); public revocation effective within 1 minute (FR-046); header value never returned (FR-021); external fetch limited to 10 s, 1 MB, 5 redirects, no non-public destinations unless an approved internal source (FR-024–FR-027); results at most 10 minutes old (FR-061); access evaluated on every request (FR-050)

**Scale/Scope**: 24 widgets per dashboard, 5 digests per dashboard, 20 outside addresses per digest, table widgets 50 rows, 20,000 recently opened dashboards; about 10 new tables, about 35 API routes, 3 web routes + settings page, 3 space routes, 1 admin page, one new i18n namespace in 22 locales

No item remains marked NEEDS CLARIFICATION; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template and defines no principles. The gates below are taken from the repository's checked-in rules (`AGENTS.md`), which are the only ratified engineering rules available (research.md §2).

| # | Gate (source: AGENTS.md) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|---|
| G1 | Use the repository's languages, frameworks and structure | PASS | PASS | Code is added inside existing apps/packages; no new app or service |
| G2 | State in MobX stores per app; shared stores only in `packages/shared-state` | PASS | PASS | `apps/web/store/dashboards/`, `apps/space/store/` |
| G3 | Primitives from `@makeplane/propel`; composites in `@plane/blocks` with subpath imports | PASS | PASS | `@plane/blocks/dashboards` built on existing `@plane/blocks/charts/*` |
| G4 | Internal deps `workspace:*`, external deps `catalog:`; backend deps via `uv add` with `uv.lock` committed | PASS | PASS | Two catalog entries, one `uv add` (justified below) |
| G5 | Migrations generated with `makemigrations`, lockfile committed, never hand-edited | PASS | PASS | One generated migration for `db`; instance keys need no migration |
| G6 | All features require unit tests in the package's existing framework | PASS | PASS | pytest unit + contract; vitest in `packages/blocks`, `packages/services`; testable UI logic placed in packages because apps have no runner (research.md §16) |
| G7 | Strict TypeScript, oxfmt, OxLint; ruff for Python; try/except with proper error types and logging | PASS | PASS | `pnpm check`, `uv run ruff check .` in the validation steps |
| G8 | Every locale has the same keys; use the `translate` skill; `sync:check` passes | PASS | PASS | New `dashboards.json` namespace for all locales |
| G9 | New `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header | PASS | PASS | Applies to every new source file |
| G10 | PRs target `preview` | PASS | PASS | Process note for the implementation step |

**Result**: no violations. Three new third-party libraries are additions rather than rule violations, but are recorded under Complexity Tracking for visibility.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # In-app API, payload by role
│   ├── public-api.md    # Public page, embed, unsubscribe, digest email
│   └── instance-api.md  # Instance administration and background jobs
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml, uv.lock                      # + matplotlib
├── migrations_lockfile.txt                      # rewritten by makemigrations
├── templates/emails/dashboards/                 # digest.html, owner_inactive.html
└── plane/
    ├── celery.py                                # + beat entries (digests, external refresh, preparation, rollup)
    ├── settings/common.py                       # + throttle rates
    ├── db/
    │   ├── models/dashboard.py                  # Dashboard, DashboardMember, DashboardWidget, DashboardWidgetProject,
    │   │                                        # DashboardDigest, DashboardDigestRecipient, DashboardDigestSend,
    │   │                                        # WorkspaceDashboardSettings, WorkspaceActivity, DashboardDailyMetric
    │   ├── models/deploy_board.py               # + "dashboard" entity type
    │   └── migrations/0126_*.py                 # generated
    ├── utils/
    │   ├── dashboard/
    │   │   ├── access.py                        # role resolver + capability checks (permission table)
    │   │   ├── scope.py                         # per-principal scope and entitlement key
    │   │   ├── query.py                         # measures/groupings on top of utils/build_chart.py
    │   │   ├── results.py                       # result cache, batch compute, preparation helpers
    │   │   ├── external_source.py               # protected fetch, redirect/header rules, value path
    │   │   ├── internal_sources.py              # validation of workspace lists, never-allowed networks
    │   │   ├── schedule.py                      # next-run arithmetic (timezone, DST, month end)
    │   │   ├── digest.py                        # content build, attachments, size limit
    │   │   ├── render.py                        # widget images
    │   │   ├── public.py                        # public state check + cache, embed tokens, public payload
    │   │   ├── settings.py                      # instance/workspace switches
    │   │   ├── activity.py                      # record_workspace_activity
    │   │   └── metrics.py                       # counters
    │   ├── ip_address.py, url_security.py       # + optional always-denied networks parameter
    │   ├── build_chart.py                       # + estimate points, cycle progress measures
    │   └── instance_config_variables/core.py    # + DASHBOARDS keys
    ├── throttles/dashboard.py                   # scoped throttles
    ├── middleware/logger.py                     # header value redaction if bodies are logged
    ├── app/
    │   ├── serializers/dashboard.py             # editor / viewer serializers, widget config schemas
    │   ├── views/dashboard/                     # base, widget, data, digest, public_access, settings, activity
    │   └── urls/dashboard.py
    ├── space/
    │   ├── serializers/dashboard.py             # public allow-list serializer
    │   ├── views/dashboard.py                   # public page, embed, unsubscribe
    │   ├── views/{cycle,module,state,label,…}.py  # require entity_name="project" on anchor lookups
    │   └── urls/dashboard.py
    ├── license/api/views/dashboard.py           # per-workspace switch, metrics (+ urls)
    ├── bgtasks/
    │   ├── dashboard_digest_task.py
    │   ├── dashboard_external_task.py
    │   ├── dashboard_prepare_task.py
    │   └── dashboard_metrics_task.py
    └── tests/
        ├── unit/{utils,bg_tasks,serializers,models}/   # test_dashboard_*.py
        └── contract/{app,space}/                       # test_dashboard_*.py

apps/web/
├── app/routes/core.ts                           # + dashboards routes
├── app/(all)/[workspaceSlug]/(projects)/dashboards/            # list, [dashboardId] detail
├── app/(all)/[workspaceSlug]/dashboards/[dashboardId]/present/ # presentation mode, no sidebar layout
├── app/(all)/[workspaceSlug]/(settings)/…/dashboards/          # workspace dashboard settings, administration, activity
├── components/dashboards/                       # list, grid, widget editor, filters, sharing, digests, public access
├── components/workspace/sidebar/user-menu.tsx   # gate entry on feature; allow guests
├── store/dashboards/                            # workspace-dashboards store (+ root.store.ts registration)
└── hooks/store/use-workspace-dashboards.ts

apps/space/
├── app/routes.ts                                # + 3 routes
├── app/dashboards/[anchor]/                     # public page
├── app/dashboards/embed/[token]/                # embed (only frameable route)
├── app/dashboard-digests/unsubscribe/[token]/   # confirm page
└── store/publish/                               # public dashboard store

apps/admin/
└── app/(all)/(dashboard)/dashboards/            # instance switches, per-workspace toggle (+ routes.ts, sidebar)

packages/
├── blocks/src/dashboards/                       # widget frame, renderers, public menu, pure helpers (+ tests, package exports)
├── services/src/dashboards/                     # API clients for app, public and instance endpoints (+ tests)
├── types/src/dashboards/                        # payload types per role
├── constants/src/dashboards.ts                  # limits, measures, groupings, intervals
└── i18n/src/locales/<lang>/dashboards.json      # every locale

pnpm-workspace.yaml                              # catalog: react-grid-layout, html-to-image
```

**Structure Decision**: Web application inside the existing monorepo. Backend work goes into the existing Django apps of `apps/api/plane` (`db`, `app`, `space`, `license`, `bgtasks`, `utils`, `throttles`); no new Django app is introduced because migrations and the lockfile are tracked per existing app. Frontend work is split by audience as the repository already does: signed-in UI in `apps/web`, public surfaces in `apps/space`, instance settings in `apps/admin`, and anything shared (widget rendering, API clients, types, constants, strings) in `packages/*`. The exact settings route folder in `apps/web` follows the existing workspace-settings layout found at implementation time.

## Design notes that tasks must preserve

These are the points where a straightforward implementation would not satisfy the specification. Each is specified in research.md and the contracts; they are repeated here so task generation carries them through.

1. **One access resolver, one scope function.** Every view goes through `access.py`; every query for figures, rows and exports goes through `scope.py`. No view builds its own work-item queryset for a widget.
2. **Lookups are nested.** Dashboard by workspace; widget, digest, recipient by dashboard. Not-viewable and not-existing answer identically.
3. **Result cache keys include the entitlement key**; background preparation uses the same keys; public and digest outputs use the owner (and saver) scope, not a stored copy of someone's in-app result.
4. **Three serializers** (editor, viewer, public) with allow-listed fields; the public one lives in `plane/space` and is covered by a snapshot-style contract test that fails on any new field.
5. **Header value** has its own encrypted column, is write-only, is cleared on scheme/host/port change, is used by *Test connection* only for the stored origin, and is absent from duplication, activity, task arguments and logs.
6. **External fetch** is always the pinned, per-hop validated path with an always-denied set that internal-source lists cannot override; webhook allow-lists are not reused; refusals carry no content.
7. **Public state is checked on every public load** with a cache of at most 30 s; anchors are never reused; embed codes are bound to the anchor; existing project public endpoints stop accepting non-project anchors.
8. **Public endpoints ignore sessions and request parameters.**
9. **Only the embed route may be framed.**
10. **Digest sends re-check everything at send time** (workspace switch, owner active, recipient active, saver's projects) for both scheduled and manual sends, and build one content for all recipients.
11. **Unsubscribe** changes state only on `POST` with a per-recipient random token stored hashed.
12. **CSV output** always passes through `sanitize_csv_row`; email templates rely on auto-escaping; test-connection output and tooltips are rendered as text.
13. **Switches act on existing dashboards**, not only on new actions, and are read with a short cache.

## Delivery order

Follows the spec's priorities; each step is independently testable with the matching quickstart scenario.

| Step | Scope | Spec |
|---|---|---|
| 0 | Models and migration, settings helpers and per-workspace switch, access resolver, activity helper, config endpoint | FR-050–FR-053, FR-057 |
| 1 | Dashboards CRUD, Plane-data widgets, scope + result cache, batch data endpoint, web list/detail/grid/editor, sidebar and i18n | US1 |
| 2 | Sharing, people, transfer, duplicate, role payloads, picker rule, personal filters, administration list | US2 |
| 3 | External metric widget: fetch module, test connection, refresh task, internal sources, instance switches | US3, FR-054 (part) |
| 4 | Digests: schedule, send, rendering, unsubscribe, sender name | US4 |
| 5 | Public access, public page, embeds, revocation, framing | US5 |
| 6 | Presentation mode, PNG/CSV downloads, drill-in | US6 |
| 7 | Admin app page, workspace settings UI, activity view, preparation task, measures | US7, FR-059–FR-060 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The additions below are recorded because they enlarge the dependency and data surface.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `matplotlib` in `apps/api` | Digest emails must contain an image of each widget (FR-031) and nothing in the backend can render charts | A headless browser in the worker is heavier and would need an owner-level credential inside a browser; client-made images would be stale at send time |
| `react-grid-layout` | 12-column drag-and-resize grid (FR-005) | The catalog's `@atlaskit/pragmatic-drag-and-drop` has no resize or grid packing; writing one is a project of its own |
| `html-to-image` | *Download PNG* on app and public surfaces (FR-017, FR-043) | Server-side rendering per download adds a public endpoint and load for no benefit |
| New `WorkspaceActivity` table | FR-057 refers to a workspace activity feed that does not exist in this repository | Log lines are not reviewable by workspace admins; a dashboard-only table would be replaced later |
| Optional always-denied parameter in `plane/utils/ip_address.py` / `url_security.py` | Workspace-supplied internal ranges must never cover the machine itself, link-local or metadata addresses (FR-026) | Checking only when the list is saved misses host entries and names that later resolve elsewhere |
