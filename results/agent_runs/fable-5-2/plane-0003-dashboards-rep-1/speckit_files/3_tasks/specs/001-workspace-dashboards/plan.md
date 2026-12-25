# Implementation Plan: Workspace Dashboards — Custom Dashboards, Scheduled Digests & Sharing

**Branch**: `001-workspace-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspace admins and members build dashboards from work-data widgets (number, bar, line, pie, table) and external-metric widgets, share them inside the workspace with per-viewer visibility, present, export and duplicate them, schedule email digests, and publish them on a public page or as an embed.

Technical approach, in one paragraph: new Django models, views and Celery tasks in `apps/api`; in-app UI in `apps/web`; public page and embed in `apps/space`; instance switches in `apps/admin`; shared read-only widget renderers in `packages/blocks`. Five mechanisms carry the feature's guarantees, each implemented once and used by every route:

1. **Access resolver**: capabilities (`view`, `edit`, `manage`, `meta`) recomputed from current rows on every request ([research R2](./research.md)).
2. **Visibility scope**: for a person and a widget, which projects they can open in full and which only for their own items; the single queryset builder behind numbers, tables, CSV and drill-in (R3). Computed results are cached per *scope*, never per widget alone (R4).
3. **Role-specific payloads**: separate allow-list serializers for editors, viewers and the public; secrets are write-only (R6, R11).
4. **Guarded fetch**: one function for save, test and refresh of external metrics, built on the repository's pinned, re-validated fetch helper, with per-hop checks and the secret header withheld from other hosts (R7, R8).
5. **Public gate**: one check for every public and embed request, tied to a generation counter so off/rotate/delete/switches revoke within a minute (R10, R12).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript 5.8 with React 19 (`apps/web`, `apps/space`, `apps/admin`, `packages/*`); Node ≥ 22.22

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 + `django_celery_beat`, `django-redis`, `requests` 2.33 (through `plane/utils/url_security.py`), `cryptography` (Fernet), OpenTelemetry API; React Router, MobX, `@makeplane/propel`, `@plane/blocks` (recharts), `@plane/i18n`. **New**: `pillow` (digest images), `react-grid-layout` (editing grid), `html-to-image` (*Download PNG*), the latter two added to the pnpm catalog

**Storage**: PostgreSQL (10 new tables, one new `DeployBoard` entity type, 5 new `InstanceConfiguration` keys; no data conversion); Redis for computed results, gate cache, throttles and recently-used scopes

**Testing**: pytest (contract tests in `apps/api/plane/tests/contract/`, unit tests in `apps/api/plane/tests/unit/`) run through `docker-compose-test.yml`; vitest in `packages/blocks` and `packages/services`; `pnpm check` (oxfmt, OxLint, `tsc`)

**Target Platform**: Linux containers (API, Celery worker, Celery beat) behind the existing proxy; modern browsers; Plane Cloud and self-managed 1.13

**Project Type**: Web application in a pnpm/turbo monorepo: Django API plus three React apps and shared packages

**Performance Goals**: 12-widget dashboard opens in < 800 ms p95 with 300 people opening it in the same minute (SC-002); ≥ 90% of widget loads from prepared results at peak (SC-003); background preparation of 20,000 recently opened dashboards within 5 minutes (SC-004); embed displays in < 300 ms p95 (SC-005); 99% of digests queued within 2 minutes of schedule (SC-006)

**Constraints**: permissions evaluated per request, removal effective on next request (FR-010); cached results never cross differing visibility (FR-016); public revocation within 1 minute (FR-047); outbound fetches ≤ 10 s, ≤ 1 MB, ≤ 3 redirects, destination checked at connection time on every hop (FR-025 to FR-027); secrets never returned, logged or recorded (FR-023, FR-055); public surface ignores sessions (FR-050)

**Scale/Scope**: up to 24 widgets per dashboard, 5 digests per dashboard, 20 external addresses per digest, 20,000 active dashboards; 57 functional requirements across 7 user stories; roughly 35 app endpoints, 3 public endpoints, 2 instance endpoints; 4 web routes, 3 space routes, 1 admin page, 1 workspace settings page

No item is left as NEEDS CLARIFICATION; the choices made in place of answers are recorded in [research.md](./research.md), with the ones worth a second look marked **Review**.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principle names only), so it defines no gates. Decision recorded here, since nobody was available to ratify one: the repository's own rules in `AGENTS.md` are used as the gates for this plan.

| Gate (source: `AGENTS.md`) | Before research | After design |
|---|---|---|
| Use existing languages, frameworks and structure; MobX stores in each app's `store/`; primitives from `@makeplane/propel`, composites in `@plane/blocks` | PASS | PASS: no new app or package; see Project Structure |
| Dependencies: `catalog:` for external JS deps, `workspace:*` internal; backend deps via uv in `pyproject.toml` + `uv.lock` | PASS | PASS: `react-grid-layout`, `html-to-image` added to catalog; `pillow` added with `uv add`. Three new dependencies, justified in research R9 and R16 |
| Migrations generated with `makemigrations`, lockfile committed, never hand-edited | PASS | PASS: one `db` migration |
| All features require unit tests, using each package's framework | PASS | PASS: pytest contract + unit; vitest in packages. `apps/web`/`apps/space`/`apps/admin` have no runner, so testable logic is placed in `packages/blocks` and `packages/services` (research R18) |
| Strict TypeScript; oxfmt; OxLint | PASS | PASS: `pnpm check` in quickstart |
| Every locale has the same keys; `translate` skill and `sync:check` | PASS | PASS: new `dashboards` namespace in all locales |
| New `.py`/`.ts`/`.tsx` files carry the `COPYRIGHT.txt` header; PRs target `preview` | PASS | PASS |
| Error handling with proper types; errors logged appropriately | PASS | PASS, with the added rule that external responses, secrets, embed codes and unsubscribe links are never logged |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       # Signed-in API under /api/workspaces/{slug}/
│   ├── public-api.md    # Public page, embed and unsubscribe under /api/public/
│   └── instance-api.md  # Instance switches under /api/instances/
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml, uv.lock                      # + pillow
├── migrations_lockfile.txt                      # rewritten by makemigrations
├── templates/emails/dashboards/
│   ├── digest.html
│   └── ownership_transferred.html
└── plane/
    ├── celery.py                                # + beat entries: digests (1 min), external refresh (1 min), prepare (5 min)
    ├── db/
    │   ├── models/dashboard.py                  # new models (data-model.md)
    │   ├── models/deploy_board.py               # + "dashboard" entity type
    │   ├── models/__init__.py
    │   └── migrations/0126_dashboards.py        # generated
    ├── utils/dashboards/
    │   ├── access.py                            # capability resolver
    │   ├── scope.py                             # visibility scope + scope hash
    │   ├── query.py                             # measures, groupings, filters, table, drill-in
    │   ├── results.py                           # scope-keyed result cache
    │   ├── external.py                          # guarded fetch, value path, internal sources
    │   ├── secrets.py                           # strict encrypt/decrypt wrapper
    │   ├── public.py                            # public gate, embed code sign/verify, public payload builder
    │   ├── schedule.py                          # next-run calculation
    │   ├── digest.py                            # snapshot scope, unsubscribe tokens
    │   ├── render.py                            # widget PNG rendering
    │   ├── activity.py                          # activity recording
    │   ├── settings.py                          # instance + workspace switches
    │   └── telemetry.py                         # counters and histograms
    ├── utils/instance_config_variables/core.py  # + DASHBOARDS keys
    ├── throttles/dashboard.py                   # test/refresh, send-now, public, unsubscribe
    ├── app/
    │   ├── serializers/dashboard.py             # editor, viewer, meta, digest, settings serializers
    │   ├── views/dashboard/
    │   │   ├── base.py                          # feature-switch + access mixin; dashboard CRUD, duplicate
    │   │   ├── sharing.py                       # sharing, members, ownership
    │   │   ├── widget.py                        # widget CRUD, data, work-items, CSV, project options
    │   │   ├── external.py                      # test connection, manual refresh
    │   │   ├── digest.py                        # digest CRUD, resume, send-now, runs
    │   │   ├── public.py                        # enable/disable/rotate, embed code
    │   │   ├── activity.py
    │   │   └── settings.py                      # workspace dashboard settings
    │   ├── views/__init__.py
    │   └── urls/dashboard.py  (+ urls/__init__.py)
    ├── space/
    │   ├── views/dashboard.py                   # anchor, embed, unsubscribe
    │   ├── views/*.py                           # existing anchor lookups restricted to project boards
    │   └── urls/dashboard.py  (+ urls/__init__.py)
    ├── license/api/views/
    │   ├── workspace.py                         # + per-workspace feature switch
    │   └── instance.py                          # + three booleans in config
    ├── bgtasks/
    │   ├── dashboard_prepare_task.py            # dispatcher + per-dashboard preparation
    │   ├── dashboard_external_task.py           # dispatcher + per-source refresh
    │   └── dashboard_digest_task.py             # dispatcher + send
    └── tests/
        ├── factories.py                         # + dashboard factories
        ├── contract/app/test_dashboard_*_app.py # access, sharing, visibility matrix, widgets, csv, duplicate,
        │                                        #   external, digests, public management, settings, activity
        ├── contract/space/test_dashboard_public_*.py   # payload scan, revocation, embed, unsubscribe, anchor isolation
        └── unit/
            ├── utils/test_dashboard_{scope,query,external_fetch,value_path,internal_sources,schedule,embed_code,render}.py
            ├── bg_tasks/test_dashboard_{prepare,external,digest}_task.py
            └── serializers/test_dashboard_payloads.py

apps/web/
├── package.json                                 # + react-grid-layout
├── app/routes/core.ts                           # + dashboards routes
├── app/(all)/[workspaceSlug]/(projects)/dashboards/
│   ├── page.tsx, header.tsx                     # list (replaces the dead sidebar link / empty state)
│   └── [dashboardId]/
│       ├── page.tsx, header.tsx                 # dashboard view and edit
│       └── widgets/[widgetId]/work-items/page.tsx   # drill-in list
├── app/(all)/[workspaceSlug]/dashboards/[dashboardId]/present/page.tsx   # presentation mode, outside sidebar layout
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx
├── components/dashboards/                       # list, grid, widget editor, filters, share modal, digest modal,
│                                                #   public-access modal, external-metric form, activity, settings
├── components/workspace/sidebar/user-menu.tsx   # entry shown only when the feature is on
├── store/dashboards/                            # dashboard, widget, digest, settings stores (+ root.store.ts)
└── hooks/store/use-workspace-dashboards.ts

apps/space/
├── app/routes.ts                                # + dashboards/:anchor, dashboards/embed, dashboards/unsubscribe
├── app/dashboards/[anchor]/page.tsx
├── app/dashboards/embed/page.tsx                # frame-ancestors header on this route only
├── app/dashboards/unsubscribe/page.tsx
├── components/dashboards/
└── store/public-dashboard.store.ts

apps/admin/
├── app/routes.ts                                # + dashboards
├── app/(all)/(dashboard)/dashboards/page.tsx    # instance switches and permitted ranges
└── app/(all)/(dashboard)/workspace/             # + per-workspace feature switch

packages/
├── types/src/dashboards/                        # editor, viewer and public payload types
├── constants/src/dashboards.ts                  # enumerations, limits, grid constants
├── services/src/dashboards/                     # app, public and instance clients (+ tests)
├── blocks/src/dashboards/                       # read-only widget renderers, static grid, view-as-table,
│                                                #   PNG download (+ tests); package.json + html-to-image
└── i18n/src/locales/*/dashboards.json           # new namespace in every locale

pnpm-workspace.yaml                              # catalog: + react-grid-layout, html-to-image
```

**Structure Decision**: The feature is added to the existing monorepo layout with no new app or package. Backend code follows the split already used by analytics, webhooks and published projects (`plane/db/models`, `plane/app/views/<feature>/`, `plane/space/views`, `plane/license/api/views`, `plane/bgtasks`), with the cross-cutting rules gathered in a new `plane/utils/dashboards/` package so that app views, public views and Celery tasks share one implementation of access, scope, fetching and the public gate. The existing home-page files named "dashboard" (`apps/web/store/dashboard.store.ts`, `packages/services/src/dashboard/`, `packages/types/src/dashboard.ts`) are unrelated and are not modified; new code uses the plural `dashboards` to keep the two apart.

## Design notes for task generation

**Suggested build order** (each step is independently testable and follows the spec's priorities):

1. Foundation: models and migration, settings/feature switch, access resolver, activity recording, factories.
2. US1: dashboard CRUD, work-data widgets, scope + query engine, result cache, grid UI, drill-in.
3. US2: sharing, members, ownership transfer, role-specific payloads, per-viewer filters, visibility-matrix tests.
4. US3: presentation mode, CSV, PNG, duplicate.
5. US4: external metrics (guarded fetch, secrets, test connection, refresh task, internal sources).
6. US5: digests (schedule, snapshot, rendering, email, unsubscribe, pause/resume).
7. US6: public gate, anchor page, embed code and page, existing-anchor audit, payload-scan and revocation tests.
8. US7: admin page, workspace settings page, measurements, background preparation tuning against SC-002 to SC-005.

**Invariants every task must preserve** (each has a dedicated test set):

| Invariant | Where enforced | Evidence |
|---|---|---|
| Results shown to a person come only from work they can currently open | `scope.py` + `query.py`; cache key includes scope hash | visibility matrix across owner/editor/viewer/guest × app/CSV/drill-in/cache-warm order (SC-007) |
| Editors cannot change sharing, members, ownership, public access or delete, by any route | `access.py`; dashboard `PATCH` allow-list | per-endpoint and mass-assignment tests |
| A saved secret never leaves the server and never follows a redirect to another host | `secrets.py`, editor serializer, `external.py` | serializer, activity, log and redirect tests (SC-010) |
| No fetch reaches a local, private, link-local or metadata address unless inside a permitted internal source | `external.py` on every hop, at connection time | destination matrix incl. DNS change and redirects (SC-010) |
| Public responses contain only aggregated values | from-scratch public builder; two GET endpoints only | payload scan for seeded titles, emails, project names, addresses, header names (SC-008) |
| Public link and embeds stop within 1 minute of off/rotate/delete/switch/owner change | `public.py` gate + `public_generation` | revocation tests for each trigger (SC-009) |
| Ids from another workspace or dashboard are "not found" | workspace- and dashboard-scoped lookups in every view | cross-workspace/cross-dashboard tests per resource |
| A digest never contains work its responsible person cannot open, and is not sent when its gate fails | `digest.py` | snapshot-scope and pause tests |

**Risks**

- *Performance vs. per-viewer correctness*: the hit rate in SC-003 depends on audiences sharing scopes. If measurements show too many distinct scopes, the remedy is to compute per project and combine (count and sum measures are additive), not to relax the cache key.
- *Shared anchor table*: dashboard anchors live beside project anchors; the audit of existing `plane/space` lookups is part of US6 and must land with it.
- *Image rendering fidelity*: Pillow charts are simpler than the in-app charts; accepted for v1 (research R9).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
