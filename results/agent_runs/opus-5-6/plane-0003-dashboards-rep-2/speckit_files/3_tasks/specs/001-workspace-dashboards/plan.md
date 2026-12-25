# Implementation Plan: Workspace Dashboards, Scheduled Digests & Sharing

**Branch**: `001-workspace-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-dashboards/spec.md`

## Summary

Add custom dashboards to a workspace: a grid of widgets computed from work items or read from another system, shared inside the workspace, emailed on a schedule, or shown on a public page or embed.

The main design rule is that every number is computed for a *scope*, the exact set of work a person can open, and a result is reused only for an identical scope. Digests and public pages deliberately use the owner's scope.

- The API, access rules, queries, digests and fetches are in the Django app, with Celery for background work.
- The interface is in the web app. Public pages, embeds and unsubscribe are in the public site.
- Digest images come from the existing Node live server, using a renderer shared with Download PNG.

Reasons and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (API and workers); TypeScript in strict mode with React (web, space, admin); Node (live)

**Primary Dependencies**: Django 5.2, DRF 3.18, Celery 5.5, `requests`, `cryptography`; React Router, MobX, SWR, `@makeplane/propel`, `@plane/blocks` (Recharts), `@atlaskit/pragmatic-drag-and-drop`; Express and `sharp` in live. **No new Python or npm packages**. The live image gains system fonts.

**Storage**: PostgreSQL (15 new tables, one migration); Redis for results, locks and counters; RabbitMQ for tasks

**Testing**: pytest contract and unit tests in the Docker test stack; Vitest in `apps/live`, and newly in `packages/utils`

**Target Platform**: Plane Cloud and self-managed Docker (compose and all-in-one)

**Project Type**: Web application in a monorepo

**Performance Goals**: 12-widget dashboard p95 800 ms with 300 people in a minute; embed p95 300 ms at 10,000 loads/day; 20,000 dashboards refreshed in 5 minutes; 99% of digests within 2 minutes

**Constraints**: results at most 10 minutes old; links stop within 1 minute; external fetches at most 10 seconds and 1 MB; no work outside the reader's scope except the owner's view in digests and public pages

**Scale/Scope**: 24 widgets and 5 digests per dashboard; 20 external addresses per digest; 22 languages; 60 functional requirements

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Rule | Before research | After design |
|---|---|---|
| Unit tests for all features, using each package's framework | Pass | Pass. `packages/utils` has no tests today, so it gets the Vitest setup used by `packages/services` |
| Primitives from propel, composites from `@plane/blocks` | Pass | Pass |
| MobX stores in the app's `store/` folder | Pass | Pass |
| `catalog:` and `workspace:*` dependencies | Pass | Pass. No new external packages |
| Migrations through `makemigrations`, with the lockfile | Pass | Pass. One migration |
| Same keys in every locale, using the `translate` skill | Pass | Pass. New `dashboard.json` namespace |
| Copyright header on new files; PRs against `preview` | Pass | Pass |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-dashboards/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions, reasons and repository findings
├── data-model.md        # Tables, rules and states
├── quickstart.md        # How to validate the feature
├── contracts/
│   ├── app-api.md       # Signed-in and administration API
│   ├── public-api.md    # Public pages, embeds, unsubscribe
│   └── internal.md      # Renderer, tasks, email, settings
├── checklists/requirements.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

New files unless marked *(edit)*.

```text
apps/api/
├── bin/docker-entrypoint-worker.sh                (edit: queues)
├── templates/emails/dashboards/digest.html, digest.txt
└── plane/
    ├── db/models/dashboard.py, __init__.py        (edit), workspace.py (edit: preference key)
    ├── db/migrations/0126_workspace_dashboards.py (generated)
    ├── utils/dashboards/
    │   ├── access.py          # effective role, management rights
    │   ├── scope.py           # visible work, scope_covers, scope hash
    │   ├── config.py          # widget settings, hidden values
    │   ├── query.py           # aggregation, rows, drill-in
    │   ├── results.py         # cache, lock, batch results
    │   ├── external.py        # destination rules, fetch, JSON path, redaction
    │   ├── publication.py     # open, end, check, public response
    │   ├── schedule.py        # next run
    │   ├── digest.py          # snapshot, email
    │   ├── features.py        # workspace and instance switches
    │   ├── audit.py
    │   └── usage.py
    ├── utils/url_security.py, ip_address.py       (edit: origin-bound header, deadline, never-allowed)
    ├── utils/instance_config_variables/core.py    (edit)
    ├── app/{serializers/dashboard.py, urls/dashboard.py, views/dashboard/}
    ├── app/views/workspace/member.py              (edit: remove dashboard roles)
    ├── space/{urls/dashboard.py, views/dashboard.py}
    ├── throttles/dashboard.py
    ├── license/api/views/{configuration,workspace}.py (edit)
    ├── license/bgtasks/telemetry_metrics.py       (edit)
    ├── bgtasks/dashboard_{refresh,digest,external,maintenance}_task.py
    ├── celery.py, settings/common.py              (edit: schedule, routes, renderer URL)
    └── tests/{unit/dashboards/, contract/app/test_dashboard_*.py, contract/app/test_space_dashboard_*.py}

apps/live/
├── src/controllers/dashboard-widget.controller.ts, index.ts (edit)
├── tests/controllers/dashboard-widget.test.ts
└── Dockerfile.live                                (edit: fonts)

apps/web/
├── app/routes/core.ts                             (edit)
├── app/(all)/[workspaceSlug]/(projects)/dashboards/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/
├── components/dashboards/                         # list, grid, widgets, editor, sharing, digests, presentation
├── components/workspace/sidebar/helper.tsx        (edit: icon)
├── services/dashboard.service.ts                  (replace unused code)
├── store/dashboards/, store/root.store.ts         (edit; removes dashboard.store.ts)
└── hooks/store/use-dashboard.ts                   (replace)

apps/space/
├── app/routes.ts, app/root.tsx, lib/instance-provider.tsx (edit)
├── app/dashboards/{public/[anchor],embed/[token],unsubscribe/[token]}/page.tsx
├── components/dashboards/
└── helpers/security-headers.ts

apps/admin/
├── app/(all)/(dashboard)/dashboards/              # instance switches and ranges
└── components/workspace/list-item.tsx             (edit: feature switch)

apps/proxy/Caddyfile.aio.ce                        (edit: framing header)
docker-compose.yml, deployments/{cli,aio}/community/ (edit: DASHBOARD_RENDERER_URL)

packages/
├── types/src/dashboard.ts                         (replace unused types)
├── constants/src/dashboard.ts, workspace.ts, settings/workspace.ts (edit)
├── services/src/dashboard/                        (replace: public service for space)
├── utils/src/dashboard/widget-svg.ts, vitest.config.ts
├── blocks/src/dashboard-widget/                   # widget frame and body shared by web and space
└── i18n/src/locales/*/dashboard.json, constants/namespaces.ts (edit)
```

**Structure Decision**: Follow the existing split by application. Shared rules live in `plane/utils/dashboards/` because views, public views and Celery tasks all need the same access and scope checks. Before removing the unused home-dashboard code, confirm again that nothing imports it.

## Design Notes for Implementation

1. **Access and scope come first.** No endpoint or task reads a dashboard without `access.py`, or work items without `scope.py`. Tests should include one that goes through every dashboard route as a person without access and expects 404.
2. **Three separate response builders** for reader, editor and public. Each lists the fields it includes, so a new field is not exposed by accident.
3. **Changes with several effects run in one transaction**: transfer, delete, rotate and turning public access off, each with its audit record. Tasks are queued on commit.
4. **Webhook behaviour must not change.** New options in `url_security.py` and `ip_address.py` are off by default, and the existing SSRF tests must pass unmodified.
5. **Never log** external addresses, header values, embed tokens or recipient addresses from application code. The request logger records full paths, which include public anchors, embed tokens and unsubscribe tokens; mask those three route types in `middleware/logger.py`. Proxy and server access logs still contain them, as they do for published projects today.

## Delivery Order

| Step | Content | Stories |
|---|---|---|
| 1 | Models, switches, access, scope, audit | Base for all |
| 2 | Dashboards, Plane-data widgets, results, grid, sidebar, settings page | 1 |
| 3 | Sharing, roles, viewer filters, transfer, administration list | 2 |
| 4 | Shared SVG renderer and PNG downloads | 1, base for 5 |
| 5 | Digests, live renderer, unsubscribe page | 3 |
| 6 | Public pages and embeds | 4 |
| 7 | External metrics and internal sources | 5 |
| 8 | Duplicate, presentation mode | 6, 7 |
| 9 | Measurement, translations, load and security checks | All |

Steps 2 and 3 together are the first usable release. Do not enable step 2 for real workspaces before step 3's visibility tests pass. Steps 5, 6 and 7 are independent of each other after step 4.

## Risks

| Risk | Response |
|---|---|
| Someone sees numbers from work they cannot open | Scope in the cache key; tests across roles, guest restriction and viewing order (SC-004) |
| External fetch reaches an internal system | Never-allowed check first, pinned address on each hop, separate from the webhook allowlists; security review before release |
| Refresh capacity is based on an assumed cost per dashboard | Load test before general availability; dedicated workers per queue |
| Self-managed upgrade lacks the renderer address or fonts | Compose defaults updated; digest still sends numbers as text |
| An email's outcome is unknown | Marked `unknown` and not repeated; visible to editors |

## Items to Confirm with the Product Manager

Work can proceed on the choices below; reasons are in [research.md](./research.md).

1. A workspace admin who is not on a dashboard can publish it but does not receive the link. The spec contradicts itself here.
2. The feature is on by default for self-managed instances.
3. Switching the feature off for a workspace suspends public links, and switching it on again restores them.
4. The former owner becomes an editor after a transfer.
5. Digest CSV files contain the rows shown in the table (up to 50), not every match.

## Complexity Tracking

No violations to justify.
