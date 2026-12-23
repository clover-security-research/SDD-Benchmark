# Implementation Plan: Custom Workspace Dashboards

**Branch**: `001-custom-dashboards` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-custom-dashboards/spec.md`

## Summary

Add workspace-owned custom dashboards with configurable Plane-data and external-metric widgets, per-viewer access-scoped results, collaboration, digests, presentation mode, and revocable public/embed access. Implement the domain in the existing Django REST API and PostgreSQL models, use Celery and Redis for refresh and digest work, and build the editor and viewer in the existing React Router web app using MobX, Recharts, and the current drag-and-drop conventions. Preserve the existing home-dashboard behavior while adding a separate custom-dashboard resource and API.

## Technical Context

**Language/Version**: Python 3.12; TypeScript with Node.js >=22.22.0.

**Primary Dependencies**: Django 5.2.17, Django REST Framework 3.18.3, PostgreSQL, Celery 5.5.3, Redis 5.0.4, Pillow (new backend dependency for digest PNG rendering), React Router, MobX, Recharts, `@atlaskit/pragmatic-drag-and-drop`, and `@tanstack/react-table` (versions managed by the repository's pnpm catalog where applicable).

**Storage**: PostgreSQL for dashboards, access grants, widget configuration, digest schedules/recipients, refresh state, and workspace controls; Redis for short-lived widget result caches and task coordination. Generate digest PNGs in memory with Pillow and deliver them with the existing Django email infrastructure.

**Testing**: Django pytest unit and contract tests under `apps/api/plane/tests`; frontend checks through the web package's TypeScript and lint scripts, plus its existing component test conventions where available. Feature-specific frontend test runner is not declared in `apps/web/package.json`.

**Target Platform**: Plane web app and Django API in SaaS and self-managed deployments; public read-only views served by the web app/API without authentication.

**Project Type**: Full-stack web application in a TypeScript/React and Python/Django monorepo.

**Performance Goals**: Meet the spec's 12-widget dashboard p95 <800 ms at 300 concurrent viewers, warmed public embed p95 <300 ms, digest delivery within two minutes for at least 95% of sends, and refresh data for recently viewed dashboards at least every ten minutes. Avoid per-widget request fan-out and query-per-widget aggregation.

**Constraints**: Maximum 24 widgets per dashboard and 50 work items per table; project data must be scoped on every request to configured projects intersected with the current viewer's active project access. Digests and public aggregates use the current owner's project access. External fetches allow only HTTP(S), validate every redirect hop, reject localhost, time out at ten seconds, read at most 1 MB, and permit internal destinations only through admin allowlists; fetch intervals are 5, 15, or 60 minutes. Public responses must never contain work-item rows, titles, comments, contact details, credentials, or drill/filter controls. Existing route, serializer, permission, migration, background-task, frontend-store, translation, and component conventions apply.

**Scale/Scope**: Workspace-level dashboard collection; up to 24 widgets, five digests, and 20 external email recipients per digest; 12-widget performance target and 300 concurrent viewers. The feature spans `apps/api` and `apps/web`; no new service is planned.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders; it defines no ratified principles or project gates. There are therefore no constitution-specific gates to evaluate. Repository constraints used for this plan are the existing Python/Django and TypeScript/React architecture, migration and API conventions, project-scoped permissions, and the explicit feature limits and privacy requirements in [spec.md](spec.md).

**Gate result**: PASS — no ratified constitution requirements are present to violate. Feature-level security and performance constraints are carried into the design below.

## Project Structure

### Documentation (this feature)

```text
specs/001-custom-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── dashboard-api.md
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/dashboard.py             # dashboard, widget, collaborators, digest, share, preferences, audit events
├── db/migrations/                     # generated migrations and migration lockfile update
├── app/serializers/dashboard.py
├── app/permissions/dashboard.py
├── app/views/dashboard/               # CRUD, data, export, public/embed, digest, source-test endpoints
├── app/urls/dashboard.py              # mounted under existing app URL configuration
├── utils/dashboard/                   # authorization-aware query/aggregation, Pillow rendering, export, access helpers
└── bgtasks/dashboard_tasks.py         # external refresh, active-dashboard refresh, digest delivery

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/dashboards/  # collection, editor, and viewer routes
├── components/dashboard/                            # widget picker, grid, widgets, sharing, digest controls
├── services/dashboard.service.ts
├── store/dashboard.store.ts
└── types/dashboard.ts                               # or @plane/types if shared with other apps
```

**Structure Decision**: Implement in Plane's existing monorepo web app and Django API. Keep new dashboard persistence and server-side policy in `apps/api/plane`; put workspace views in `apps/web` and follow its app-route, MobX store, service, and shared `@plane` package patterns. The API already has a dashboard store/service and workspace home-dashboard endpoint, so reuse compatible fetching and widget-stat conventions where useful, but do not repurpose home preferences or change the existing home-dashboard resource semantics. Keep domain query, access, export, audit, and rendering helpers in the existing `plane.utils` area, with route handlers in the existing app-view structure. Reuse Recharts, the existing drag-and-drop package, `BaseAPIView`/DRF serializers and permissions, drf-spectacular endpoint documentation, Celery, Redis, and `plane.utils.url_security`'s pinned redirect-following fetch utilities. No additional deployed service is required.

## Complexity Tracking

No constitution violations or extra projects are proposed.

## Constitution Check (post-design)

The design remains within the repository's established application boundaries and uses its existing framework, data, task, cache, and UI conventions. Its extra domain tables and background tasks directly support requirements for collaboration, durable schedules, authorization, refresh guarantees, and external integrations. No constitution-specific violation is identified because the current constitution file is unratified template text.

**Post-design gate result**: PASS.
