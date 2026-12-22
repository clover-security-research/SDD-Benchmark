# Implementation Plan: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Branch**: `001-custom-workspace-dashboards` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-custom-workspace-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspace admins and members build dashboards from Plane-data widgets (Number, Bar, Line, Pie/Donut, Table) and External metric widgets. They lay them out on a 12-column grid, co-edit them with editors, share them with viewers, send them as scheduled email digests, and publish them as a read-only public page or embed.

The technical approach extends the existing Django/DRF API, React Router apps and shared packages. It adds no new services and no data warehouse.

- **Visibility first**: every Plane-data query goes through one `resolve_scope` helper. The helper narrows to active project memberships, applies guest `created_by` restrictions, and produces a scope fingerprint. Computed results sit in Redis, keyed by widget config version, filters, surface (`app`/`owner`) and scope fingerprint. They are reused only between identical scopes (research R-03, R-07).
- **Owner-rendered surfaces**: digests, public pages and embeds are computed with the owner's scope and pass through an allow-list *public projection*. That projection drops titles, rows, people, project IDs, filters, URLs, secrets and excerpts. It relabels assignees and reduces tables to a row count (R-09).
- **Publishing**: public links reuse `DeployBoard` with a new `dashboard` entity. Embed codes are 365-day `TimestampSigner` tokens tied to a per-dashboard `publication_generation`. A 60-second Redis public-status record makes revocation reach every link within 1 minute without per-load database work (R-08).
- **External metrics**: fetching reuses the repository's DNS-pinned SSRF client (`utils/url_security.py`) through a dashboards wrapper. The wrapper strips the header when a redirect crosses origin, caps the body at 1 MB and the fetch at 10 s, filters loopback and link-local out of any allow-list, and stores the header encrypted and write-only (R-10).
- **Digests**: a one-minute Celery beat tick dispatches due digests using `zoneinfo`-computed `next_run_at`. Charts are drawn server-side with matplotlib. Each recipient gets an individual email with an HMAC unsubscribe link. Table CSVs go only to fully entitled members (R-11).
- **Frontend**: a shared widget frame in `@plane/blocks/dashboards` is used by `apps/web` (editor on `react-grid-layout`) and `apps/space` (public page and embed). Instance toggles live in `apps/admin`. All strings are in a new `dashboards` i18n namespace (R-06, R-12, R-19).

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2, DRF 3.18) for `apps/api`. TypeScript (strict) with React 19 and React Router v8 for `apps/web`, `apps/space`, `apps/admin` and `packages/*`. Node ≥ 22.22, pnpm 11.

**Primary Dependencies**:
- Existing: Django, DRF, Celery 5.5 + django-celery-beat, django-redis/redis, `cryptography` (Fernet/HKDF), `requests` (through `plane.utils.url_security`), MobX, recharts (through `@plane/blocks/charts`), `@makeplane/propel`.
- **New**: `matplotlib` (server-side digest images, uv-managed), `react-grid-layout` and `html-to-image` (through `catalog:`). See research R-06, R-11 and R-12.

**Storage**:
- PostgreSQL: 10 new tables with the `workspace_dashboard_` prefix, plus one choice added to `DeployBoard`. Migrations are generated in the `db` app; no backfill.
- Redis: computed results (600 s), public status (60 s), single-flight locks, warm-up scope sets, send-now counters.
- Email goes through the existing instance SMTP configuration.

**Testing**:
- pytest + pytest-django (`-m unit`, `-m contract`) under `apps/api/plane/tests/`, run in `docker-compose-test.yml`.
- Vitest in `packages/blocks` (existing `unit`/`dom` projects) and `packages/utils` (new `unit` project).
- `pnpm check`, plus `@plane/i18n sync:check`.

**Target Platform**: Linux containers (Plane Cloud and self-managed Docker/Kubernetes). Modern evergreen browsers. Email clients for digests (light theme, PNG images inlined through CID).

**Project Type**: Web application. It is a monorepo with a Django API, three React Router frontends and shared TS packages.

**Performance Goals**:
- SC-002: p95 under 800 ms for a 12-widget dashboard at 300 openings per minute.
- SC-003: at least 90% cache hits at peak.
- SC-004: embed p95 under 300 ms.
- SC-005: 99% of digests at the mail provider within 2 minutes.
- SC-006: warm-up of 20,000 dashboards within 5 minutes.

**Constraints**:
- Zero visibility leaks (SC-007, SC-008).
- Zero SSRF to blocked destinations, including through redirects and DNS rebinding (SC-009).
- Revocation within 1 minute (SC-010).
- External fetch: GET only, 10 s, 1 MB, at most 5 redirects.
- Limits: 24 widgets, 5 digests, 20 external recipients, 200-character subjects.
- Every new string translated in all locales.
- `COPYRIGHT.txt` header on every new `.py`, `.ts` and `.tsx` file.

**Scale/Scope**:
- 7 user stories and 56 functional requirements.
- About 20,000 recently opened dashboards per cycle on Cloud.
- About 35 REST endpoints (app) and 4 public endpoints.
- 4 new web routes, 3 space routes and 1 admin route.
- No NEEDS CLARIFICATION remains; all are resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it has no ratified principles. As the spec also notes, the binding governance is the repository's `AGENTS.md` plus the spec's three product principles. Those are used as the gates below.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Use the existing languages, frameworks and structure; internal packages through `workspace:*`, external ones through `catalog:` (AGENTS.md, user input) | PASS | PASS | Django `db` models and migrations, `app`/`space` views, React Router route config, MobX stores in `apps/web/store`, shared UI in `packages/blocks` (R-01, R-12). The 2 new frontend dependencies go through `catalog:` |
| G2 | Unit tests are required for every feature, using each package's existing framework (AGENTS.md) | PASS | PASS | pytest unit and contract suites listed in [quickstart.md §3](./quickstart.md#3-automated-checks-must-pass). Frontend logic sits in packages that already run vitest (R-18) |
| G3 | TypeScript strict, oxfmt/OxLint, `pnpm check` passes (AGENTS.md) | PASS | PASS | No `any` in new types (`packages/types/src/workspace-dashboard/`) |
| G4 | Backend dependencies through uv, with `pyproject.toml` and `uv.lock` committed (AGENTS.md) | PASS | PASS | `uv add matplotlib==<pin>`. See Complexity Tracking |
| G5 | Migrations through `makemigrations`, lockfile committed and never hand-edited (AGENTS.md) | PASS | PASS | Single migration `db/…_workspace_dashboards` (data-model.md) |
| G6 | i18n: `en` is the source of truth with key parity in all locales, edited with the `translate` skill and checked by `sync:check` (AGENTS.md) | PASS | PASS | New `dashboards` namespace in every locale (R-19). Email strings included |
| G7 | `COPYRIGHT.txt` header on new files; PR against `preview` (AGENTS.md) | PASS | PASS | Carried into tasks |
| G8 | Primitives come from `@makeplane/propel`; composites from `@plane/blocks` subpath imports (AGENTS.md) | PASS | PASS | `@plane/blocks/dashboards` and `@plane/blocks/charts/*` |
| G9 | Principle 1 "Visibility is respected" (spec) | PASS | PASS | `resolve_scope` on every in-app query, scope-keyed cache, project picker intersection plus save check (R-03, R-05, R-07) |
| G10 | Principle 2 "Public surfaces share numbers, not work" (spec) | PASS | PASS | Allow-list projection, no public CSV or rows, assignee relabelling, negative contract tests (R-09, contracts/public-api.md) |
| G11 | Principle 3 "Sharing is reversible" (spec) | PASS | PASS | Generation counter plus a public-status TTL of at most 60 s, invalidated on commit (R-08, contracts/tokens.md) |

**Result**: all gates pass and there are no unjustified violations. The added dependencies are recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-custom-workspace-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md       #   in-app REST API
│   ├── public-api.md    #   anonymous public/embed/unsubscribe API + negative assertions
│   ├── tokens.md        #   public link, embed code, unsubscribe token, secret sealing
│   ├── settings.md      #   instance keys, workspace flag, beat jobs, email template
│   └── ui-routes.md     #   web/space/admin routes, nav, shared widget frame props
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── pyproject.toml / uv.lock                     # + matplotlib
├── migrations_lockfile.txt                      # rewritten by makemigrations
├── templates/emails/dashboards/digest.{html,txt}
└── plane/
    ├── db/
    │   ├── models/dashboard.py                  # WorkspaceDashboard, …Member, …Widget, …WidgetProject,
    │   │                                        # …ExternalState, …Digest, …DigestRecipient, …DigestSendLog,
    │   │                                        # …Setting, …Activity
    │   ├── models/deploy_board.py               # + ("dashboard", "Dashboard")
    │   ├── models/__init__.py                   # exports
    │   └── migrations/0126_workspace_dashboards.py
    ├── app/
    │   ├── urls/dashboard.py (+ urls/__init__.py)
    │   ├── serializers/dashboard.py
    │   └── views/dashboard/{base,widget,data,member,public,digest,settings}.py
    ├── space/
    │   ├── urls/dashboard.py (+ urls/__init__.py)
    │   └── views/dashboard.py
    ├── throttles/dashboard.py                   # public, test-connection user/workspace
    ├── bgtasks/
    │   ├── dashboard_digest_task.py             # dispatch_due_digests, send_digest
    │   ├── dashboard_external_task.py           # dispatch_due_external_metrics, fetch_external_metric
    │   └── dashboard_refresh_task.py            # warm_recent_dashboards
    ├── celery.py                                # + 3 beat entries
    ├── settings/common.py                       # + DASHBOARDS_* settings
    ├── utils/instance_config_variables/core.py  # + dashboards keys
    ├── utils/dashboards/
    │   ├── gate.py            permissions.py     visibility.py     query.py
    │   ├── cache.py           publication.py     public_projection.py
    │   ├── external_fetch.py  jsonpath.py        secret_box.py     schedule.py
    │   ├── tokens.py          activity.py        email_strings.py
    │   └── render/{palette.py, charts.py}       # matplotlib (Agg) digest images
    ├── db/management/commands/dashboards_feature.py
    └── tests/
        ├── unit/utils/dashboards/test_*.py
        └── contract/app/test_dashboard_*.py

apps/web/
├── app/routes/core.ts                           # + dashboards routes, settings route
├── app/(all)/[workspaceSlug]/(projects)/dashboards/{layout,page}.tsx
├── app/(all)/[workspaceSlug]/(projects)/dashboards/[dashboardId]/page.tsx
├── app/(all)/[workspaceSlug]/dashboards/[dashboardId]/present/page.tsx   # outside sidebar layout
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx
├── components/workspace-dashboards/{list,grid,widget-editor,filters,share-modal,digests,present,drill-in-modal}/
├── components/settings/workspace/sidebar/item-icon.tsx
├── store/workspace-dashboard/{workspace-dashboard,widget,digest}.store.ts  # + root.store.ts
└── hooks/store/use-workspace-dashboard.ts

apps/space/
├── app/routes.ts
├── app/dashboards/[anchor]/{layout,page}.tsx
├── app/dashboards/embed/[token]/page.tsx
├── app/dashboards/unsubscribe/[token]/page.tsx
├── store/public-dashboard.store.ts
└── services/public-dashboard.service.ts

apps/admin/
├── app/routes.ts
├── app/(all)/(dashboard)/dashboards/{page,form}.tsx
└── hooks/use-sidebar-menu/core.ts

packages/
├── blocks/src/dashboards/                       # WidgetFrame, widgets, ⋯ menu, useWidgetPng (+ *.test.tsx)
├── services/src/workspace-dashboard/            # WorkspaceDashboardService
├── types/src/workspace-dashboard/               # + instance/dashboards.ts, settings.ts tab
├── constants/src/workspace-dashboard.ts         # + workspace.ts sidebar item, settings/workspace.ts
├── utils/src/dashboards/                        # layout clamp, filter normalise, schedule text (+ vitest)
└── i18n/src/locales/<lang>/dashboards.json      # + constants/namespaces.ts
```

**Structure Decision**: this uses the repository's existing web-application monorepo layout. It adds no new app or service.
- Backend models live in the `db` app, which keeps one migration graph and lockfile line.
- Authenticated endpoints go in `plane/app`, anonymous ones in `plane/space`, and domain logic in `plane/utils/dashboards/` so it can be unit tested.
- Frontend features follow the existing route config, MobX store, `packages/services` and `packages/types` patterns.
- The widget frame shared by the web app and the public app goes in `packages/blocks`, because AGENTS.md assigns composite components there.

## Phase 0: Research (complete)

See [research.md](./research.md). It contains decisions R-01 to R-22, and all Technical Context unknowns are resolved. Key decisions:

- No workspace feature-flag system exists, so the flag goes on `WorkspaceDashboardSetting` with an instance default and an operator command (R-02).
- The existing analytics narrowing ignores guest restrictions, so a new `resolve_scope` provides it (R-03, confirming spec conflict #3).
- The shared `pinned_fetch_following_redirects` sends headers across origins, and `_is_allowed_ip` would accept an allow-listed loopback. A dashboards wrapper closes both gaps (R-10).
- The existing `license/utils/encryption.py` swallows errors, so a strict `secret_box` replaces it for this feature (R-10).
- No grid or PNG library exists, so `react-grid-layout` and `html-to-image` are added (R-06, R-12).
- The spec is internally inconsistent about guests and *Duplicate*. Guests are refused (R-21), pending PM confirmation.

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, fields, validation, state transitions and Redis keys.
- [contracts/app-api.md](./contracts/app-api.md): in-app endpoints, permissions per endpoint and response shapes.
- [contracts/public-api.md](./contracts/public-api.md): public, embed and unsubscribe endpoints, payload and negative assertions.
- [contracts/tokens.md](./contracts/tokens.md): link, embed and unsubscribe token formats, validity rules and revocation.
- [contracts/settings.md](./contracts/settings.md): instance keys, feature flag, server settings, beat schedule and email template context.
- [contracts/ui-routes.md](./contracts/ui-routes.md): routes, navigation, stores and shared widget-frame props.
- [quickstart.md](./quickstart.md): automated and manual validation scenarios S1–S7 and performance checks.

**Agent context**: this Spec Kit install provides no agent-context update script for this step (`.specify/scripts/bash/` contains none). The root `AGENTS.md` needs no change, because this feature adds no new commands or conventions.

**Post-design Constitution Check**: re-evaluated in the table above, and all gates still PASS.

## Delivery order (for /speckit-tasks)

1. **Foundation**: models, migration, gate and flag, permissions, `resolve_scope`, cache, types, constants, services, i18n namespace, sidebar.
2. **US1 (P1)**: dashboard CRUD, widgets, layout, data endpoint, filters, drill-in, web list and detail pages, grid, widget frame.
3. **US2 (P1)**: members, access levels, project-options, transfer, duplicate, activity, admin listing.
4. **US3 (P2)**: items, CSV and PNG, the ⋯ menu per surface.
5. **US4 (P2)**: external widgets, fetch wrapper, secret box, test-connection, scheduler, internal-sources settings, instance kill switch.
6. **US5 (P2)**: digests, schedule, rendering, send and unsubscribe, logs, pause.
7. **US6 (P3)**: DeployBoard entity, public status, projection, tokens, space routes and headers, instance and workspace switches.
8. **US7 (P3)**: presentation route.
9. **Warm-up and performance**: refresh task, k6 checks.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. These additions are recorded for reviewers:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `matplotlib` (backend dependency, about 30 MB with Pillow) | FR-036 needs an image of each widget in emails, rendered without a browser | Headless Chromium is far heavier for self-managed installs. SVG is not supported by major email clients. HTML/CSS bars are kept as the documented fallback (research open item) |
| `react-grid-layout` (frontend dependency) | FR-009 needs a 12-column grid with drag and resize | The only drag-and-drop dependency in the repository, pragmatic-dnd, has no 2-D layout or resize. Building one would be a large amount of custom code |
| `html-to-image` (frontend dependency) | FR-021/FR-047 *Download PNG* for both HTML (number, external) and SVG (chart) widgets | Serialising SVG to canvas does not cover HTML widgets |
| A dashboards-specific fetch wrapper next to `utils/url_security.py` | FR-028 (header must not be sent cross-origin) and FR-029 (loopback and link-local must never be allowed) | Changing the shared helper would change webhook and link-preview behaviour, which is out of scope |
| A new activity table instead of a shared workspace activity model | FR-054 needs a workspace-level feed, and none exists | A generic cross-feature activity system is larger than this feature needs |
