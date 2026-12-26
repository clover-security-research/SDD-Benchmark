# Implementation Plan: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Branch**: `001-custom-dashboards` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-custom-dashboards/spec.md`

## Summary

Workspace members build dashboards from number, chart, table and external-metric widgets, share them inside the workspace, email them on a schedule, and publish them as a public page or embed.

The approach adds new Django models and endpoints to `apps/api`, Celery tasks for refresh, fetching and digests, dashboard screens in `apps/web`, public pages in `apps/space`, instance settings in `apps/admin`, and an image endpoint in `apps/live`. Five choices shape the rest:

1. **Results are computed for a visibility scope, never for a user.** The scope is resolved on every request and is part of the cache key, so results are shared only between people who can see exactly the same work (R2, R4).
2. **Public links have their own table and endpoints.** Existing public endpoints accept links of any type, so reusing `DeployBoard` would expose workspace data (R7).
3. **Public access is rechecked every 10 seconds on the server and every 30 seconds in open pages.** This meets the 60-second limit without a database query per load (R7).
4. **External fetches run only in Celery,** through an extended version of the existing outbound safeguard, with the header value tied to its source (R9, R10).
5. **Digest delivery is claimed in the database before sending,** so an occurrence reaches a recipient at most once (R11).

## Technical Context

**Language/Version**: Python 3.12; TypeScript (strict); React 19.2

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with django-celery-beat, `requests`, `cryptography`; React Router 8, MobX, SWR, recharts 2.15, `@plane/blocks`, `@makeplane/propel`; Express and `sharp` in live. **New**: `react-grid-layout` 2.4.0 (web); `vitest` for `packages/utils` (already in the catalog). No new Python packages.

**Storage**: PostgreSQL 15 for all lasting data; Redis (Valkey) for rebuildable caches; RabbitMQ for tasks

**Testing**: pytest in Docker (`docker-compose-test.yml`); vitest in `packages/utils`, `packages/blocks` and `apps/live`

**Target Platform**: Linux containers, Cloud and self-managed; current desktop and mobile browsers

**Project Type**: Web application in a pnpm/Turborepo monorepo with a Django API

**Performance Goals**: 12-widget dashboard p95 < 800 ms with 300 viewers in a minute; embed p95 < 300 ms; at least 90% of peak views reused; 20,000 dashboards refreshed in 5 minutes; 99% of digests within 2 minutes

**Constraints**: Plane data at most 10 minutes old on screen; public access ends within 60 seconds; external fetch 10 s, 1 MB, 5 redirects; header values never returned or logged; access changes apply on the next request

**Scale/Scope**: 24 widgets and 5 digests per dashboard, 20 external recipients per digest, 20,000 active dashboards, 22 locales; 14 new tables, about 35 endpoints

No items remain marked NEEDS CLARIFICATION. The sizing for background refresh rests on estimated query times and must be confirmed by load test.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles, so it imposes no gates. The rules in `AGENTS.md` are used instead.

| Rule | Before research | After design |
|---|---|---|
| Unit tests for all features, with existing frameworks | Pass | Pass. pytest for the API; logic for untested apps goes in packages with vitest. |
| `workspace:*` and `catalog:` imports | Pass | Pass. `react-grid-layout` goes in the catalog. |
| MobX stores in each app's `store/` folder | Pass | Pass |
| Propel primitives; composites in `@plane/blocks` | Pass | Pass. Existing chart components are reused. |
| Migrations through `makemigrations`, lockfile committed | Pass | Pass |
| All locales have the same keys; use the `translate` skill | Pass | Pass. One new namespace. |
| Copyright header on new `.py`, `.ts`, `.tsx` files | Pass | Pass |
| PR against `preview` | Pass | Pass |

**Result**: no violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-custom-dashboards/
├── spec.md
├── plan.md              # this file
├── research.md          # decisions R1–R15 and items to review
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── app-api.md
│   ├── public-api.md
│   └── internal.md
├── checklists/requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/dashboard.py                    # new models; export in __init__.py
├── db/models/workspace.py                    # DASHBOARDS sidebar preference key
├── db/migrations/0126_*.py                   # generated, with migrations_lockfile.txt
├── db/management/commands/                   # set_dashboards_enabled.py, seed_dashboards.py
├── utils/url_security.py, ip_address.py      # address policy, per-hop headers
├── utils/dashboards/
│   ├── access.py                             # capabilities
│   ├── scope.py                              # VisibilityScope
│   ├── config.py                             # widget and filter validation
│   ├── compute.py, results.py                # queries; cache and single computation
│   ├── duplicate.py
│   ├── secrets.py, external_source.py        # header values; fetching, JSON path, scrubbing
│   ├── public_share.py, public_payload.py    # gate, embed codes; allow-listed payload
│   ├── digest_schedule.py, digest_email.py
│   └── activity.py, metrics.py, features.py
├── app/{serializers,urls}/dashboard.py
├── app/views/dashboard/                      # base, widget, result, share, digest, settings
├── space/{urls,views}/dashboard.py           # does not use the DeployBoard base views
├── throttles/dashboard.py
├── bgtasks/                                  # dashboard_refresh_task, dashboard_source_task,
│                                             # dashboard_digest_task, dashboard_maintenance_task
├── license/                                  # configuration validation, telemetry gauges
├── utils/instance_config_variables/core.py   # dashboard settings
├── settings/common.py, celery.py             # queues, schedule, headers, live secret
└── tests/{unit,contract}/                    # test_dashboard_*.py
apps/api/bin/docker-entrypoint-worker.sh      # queue list
apps/api/templates/emails/dashboards/digest.html

apps/web/
├── app/routes/core.ts                        # list, detail, drill-in, presentation, settings
├── app/(all)/[workspaceSlug]/(projects)/dashboards/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/
├── app/(all)/[workspaceSlug]/present/        # outside the navigation layout
├── components/dashboards/                    # grid, widgets, editor, filters, sharing, digests
├── components/workspace/sidebar/, components/power-k/   # "Dashboards" item
├── store/dashboards/                         # list store and per-dashboard store
└── services/dashboards.service.ts

apps/space/
├── app/routes.ts
├── app/dashboards/[linkKey]/, embed/[token]/, unsubscribe/[token]/
└── components/dashboards/

apps/admin/app/(all)/(dashboard)/dashboards/  # instance settings
apps/live/src/controllers/widget-render.controller.ts
apps/live/Dockerfile.live                     # fonts

packages/
├── types/src/dashboards.ts                   # TDashboard*, TPublicDashboard*
├── constants/src/dashboards.ts, workspace.ts # options, sidebar item
├── utils/src/dashboards/                     # widget-svg, filter merging, refresh timing
├── utils/vitest.config.ts
└── i18n/src/locales/*/dashboards.json, src/constants/namespaces.ts

deployments/, docker-compose*.yml             # LIVE_SERVER_SECRET_KEY and LIVE_BASE_URL for the worker
```

**Structure Decision**: The feature follows the existing split between API, web, space, admin and live. Security-sensitive logic is kept in `plane/utils/dashboards/` so that views, tasks and public endpoints share one implementation of access, scope and secrets. The unused `dashboard` store, services and types are left as they are; removing them is a separate cleanup.

## Delivery Order

| Phase | Content | Stories |
|---|---|---|
| 1. Foundation | Models, feature switch, access, scope, activity, queues, types, translations namespace | — |
| 2. Core | Dashboards, widgets, results, cache, filters, CSV, PNG, drill-in, sidebar | 1 (P1) |
| 3. Co-editing | Members, transfer, project picker limits, management list | 2 (P2) |
| 4. Public | Shares, gate, payload, space pages, embeds, workspace and instance settings | 3 (P2) |
| 5. Digests | Live rendering, schedule, delivery, unsubscribe | 4 (P2) |
| 6. External metrics | Address policy, secrets, fetching, internal sources | 5 (P3) |
| 7. Remaining | Duplicate, presentation mode | 6, 7 (P3) |
| 8. Hardening | Background refresh tuning, metrics, load tests, help articles | all |

Phases 4, 5 and 6 depend only on phases 1–3 and can proceed in parallel. External metrics must also be added to the public payload, digest and duplicate code when phase 6 lands. Each phase can be merged with the feature switched off.

## Test Focus

The highest risk is showing data to the wrong person. These tests are written before the code they cover:

- **Visibility matrix**: every role × widget type × output, with different people requesting in the same cache window (SC-004).
- **Permission matrix**: every row of FR-005 against every endpoint, including children of another dashboard and identical 404 bodies.
- **Public payload**: exact key set for every widget type; dashboard keys refused by every existing public endpoint.
- **Revocation**: every way access can end, including a rebuild racing with the turn-off and Redis or the database being down.
- **Outbound fetch**: redirects, changing DNS answers, IPv6 forms, metadata addresses, header scope and slow responses.
- **Secrets**: a marker value is searched for in all responses, logs, tasks, activity and emails.
- **Digests**: clock changes, month ends, two dispatchers at once, and a crash at each step.
- **Aggregation**: work items with several labels and assignees, removed labels, and estimate sums.

## Risks

| Risk | Response |
|---|---|
| Spec changes from the PRD have not been approved | Listed first in [Decisions to review](./research.md#decisions-to-review); get approval before phase 3 |
| Refresh needs more workers than estimated | Load test in phase 2; reduce the number of scopes kept warm before adding workers |
| Self-managed installs lack live server settings | Digests still go out with numbers and a note; the admin page shows a warning |
| `SECRET_KEY` missing or changed | Saved header values become unreadable; the widget asks for the value again |
| Beta date of 2027-02-15 | Phases 1–5 cover P1 and P2; phases 6 and 7 can follow by switch |

## Complexity Tracking

No violations to justify.
