# Implementation Plan: Custom Dashboards

**Branch**: `001-custom-dashboards` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-custom-dashboards/spec.md`

## Summary

Add a workspace-scoped custom dashboard domain alongside Plane's existing fixed home dashboard. The Django API owns dashboard, widget, access, settings, digest, and share state; it computes Plane metrics only over projects visible to the requester's effective identity. The React web app provides dashboard management and the responsive 12-column authoring/viewing experience. Plane Space serves anonymous aggregate-only public and embed views. Celery handles external metric refreshes and idempotent digest delivery. Use Redis-backed aggregate caching and batched widget data queries to target the specified concurrency and load times.

## Technical Context

**Language/Version**: Python 3.12, TypeScript, React

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5, django-celery-beat 2.9; React Router, MobX, `@plane/types`, `@plane/blocks`, Recharts, and Atlaskit Pragmatic Drag and Drop already used in the monorepo

**Storage**: PostgreSQL for dashboard configuration and delivery history; Redis for short-lived dashboard aggregate cache and Celery broker/cache usage; encrypted-at-rest external authorization headers use Plane's existing encryption helper

**Testing**: Django pytest suites (`apps/api/plane/tests`); app TypeScript checks and lint (`pnpm --filter=web check:types`, `pnpm --filter=space check:types`, relevant package checks); feature validation scenarios are in [quickstart.md](quickstart.md)

**Target Platform**: Plane's hosted and self-managed web applications, API, Celery workers, and public Plane Space frontend

**Project Type**: Full-stack web monorepo with a Django REST API, React web app, public React app, and asynchronous workers

**Performance Goals**: Meet SC-001 (12-widget dashboard p95 <800 ms with 300 concurrent viewers), SC-002 (public embed p95 <300 ms), and SC-003 (scheduled digest sent within two minutes). Use a batched data endpoint, query aggregation, short-lived cache keyed by dashboard version and effective project scope, and transactional digest claiming. Measure authenticated and anonymous paths separately.

**Constraints**: 12-column grid; at most 24 widgets per dashboard; at most 50 rows per table; connection-test body excerpt at most 4 KB; only HTTP(S) external sources; SSRF checks and DNS-pinned fetching on every redirect; 5/15/60-minute metric refresh intervals; five active digests and 20 external email addresses per digest; public/embed access expires after 365 days and must be revocable immediately; no public work-item details or CSV; viewer and owner scopes must be re-evaluated against current project access.

**Scale/Scope**: Version 1 covers workspace dashboards, configured Plane-data and external metric widgets, member/guest access, duplication, public/embed sharing, scheduled email digests, settings, and activity records. The performance target assumes up to 12 widgets on the critical load path and 300 concurrent viewers. Cross-workspace dashboards, templates, alerts, and chat-platform delivery are out of scope.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified principles or enforceable project gates. No constitution violations can be evaluated from it. Planning proceeds against repository conventions and the feature requirements: reuse the established Django/React/Celery stack, add feature-scoped persistence and routes, preserve project visibility checks, and add no new service or dependency unless implementation evidence requires one.

**Gate before research**: PASS with the above limitation recorded; there is no actionable constitution text.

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
├── db/models/dashboard.py             # custom dashboard entities and activity
├── db/models/__init__.py              # model exports
├── api/serializers/dashboard.py       # validated request/response schemas
├── api/views/dashboard.py             # workspace CRUD, widget data, sharing, digests
├── api/urls/dashboard.py              # authenticated and anonymous routes
├── bgtasks/dashboard_task.py          # metric refresh and digest dispatch/render/send
└── utils/dashboard/                   # scoped query, rendering, cache and validation helpers

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/dashboards/  # authenticated routes
├── components/dashboard/              # editor, widget gallery, grid, renderers
├── services/dashboard.service.ts      # API wrapper
├── store/dashboard/                   # custom dashboard state, distinct from legacy store
└── types/dashboard.ts                 # web feature types where shared package types do not fit

apps/space/
├── app/dashboards/[shareToken]/        # anonymous public and embed shell
├── components/dashboards/              # allowlisted aggregate-only widget renderers
└── services/dashboard.service.ts       # public read-only API client

packages/types/src/dashboard/           # shared custom dashboard request/response types
apps/api/plane/db/migrations/           # generated migration; also update migrations_lockfile.txt
apps/api/plane/tests/{unit,contract}/   # model, access, API and background-task coverage
```

**Structure Decision**: Keep persistence, API, workers, and feature rules in the existing `apps/api/plane` Django application; use the workspace-scoped React app for authoring and authenticated viewing; use `apps/space` for anonymous rendering because it already serves Plane's published surfaces. Keep the new custom dashboard types and APIs separate from `apps/web/store/dashboard.store.ts` and `packages/types/src/dashboard.ts` legacy home-dashboard shapes. No new package or service is needed.

## Design Decisions

- Use normalized dashboard, widget, widget-project, access, viewer-preference, digest, digest-recipient, delivery, share, workspace-settings, metric-sample, and dashboard-activity records. Keep only validated widget-specific configuration and layout metadata in JSON fields.
- Enforce dashboard permission and active workspace membership in scoped API querysets. Resolve selected projects against the viewer's current project access on every authenticated data request. Build a separate owner-context evaluator for public pages and digests; do not impersonate by changing request user state.
- Return public payloads from a dedicated safe serializer with aggregate chart data and table row counts only. Public routes have no filter mutation, drill-in, issue CSV, comments, or contact details. Check current share state and instance/workspace gates before using a cached aggregate payload.
- Cache batch widget results briefly by dashboard revision and effective project IDs. Invalidate on dashboard/widget/filter/access changes. Dashboard presentation mode polls at five minutes; public view data cache expiry stays short enough for revocation and content updates while every request revalidates sharing status.
- Store external metric secrets encrypted using `plane.license.utils.encryption`; return configured header material only to authorized owner/editor requests. Test and refresh fetches use `pinned_fetch_following_redirects`, enforce timeout and response-size limits, and revalidate every redirect against current approved internal hosts/ranges.
- Store each digest's timezone-aware next due instant. A one-minute Celery beat dispatcher claims due deliveries transactionally and enqueues work; a delivery row is the idempotency key. Render one owner-scoped snapshot per send and reuse that snapshot for all recipients. Unsubscribe tokens are recipient-specific.
- Record dashboard creation, deletion, sharing changes, and public access changes in a dedicated dashboard activity log until an established general workspace audit-log abstraction is identified; digest delivery rows record scheduled/manual mode and recipient count.

## Constitution Re-check

The post-design gate has the same limitation: the constitution remains an unfilled template. The design follows existing repository boundaries and security patterns, and does not introduce an extra project, framework, or service. **Gate after design**: PASS with no actionable constitution requirements to re-evaluate.

## Complexity Tracking

No constitution gate violations are identified. The separate public serializer/evaluator, worker dispatch, and persisted records are required by the spec's isolation, revocation, external fetching, and delivery guarantees.
