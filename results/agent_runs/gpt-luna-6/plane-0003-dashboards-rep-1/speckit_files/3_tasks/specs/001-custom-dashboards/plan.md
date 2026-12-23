# Implementation Plan: Custom Workspace Dashboards

**Branch**: `001-custom-dashboards` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-custom-dashboards/spec.md`

## Summary

Add a separate custom-dashboard domain alongside Plane's existing home dashboard. Persist dashboards, sharing, widgets, external metric state, digests, public access, and audit events in PostgreSQL; expose authenticated workspace APIs through Django REST Framework; and build the workspace experience in the React web app using its MobX, charts, tables, and drag-and-drop patterns. Enforce project visibility in every authenticated aggregate query. Use Celery for metric refresh and timezone-aware digest delivery. Public views and email snapshots use an owner-scoped aggregate pipeline with a separate serializer that omits issue rows and personal details.

## Technical Context

**Language/Version**: Python 3.12; TypeScript 5.8; React 19

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5, Django Celery Beat, PostgreSQL, Redis; React Router 8, MobX 6, `@plane/blocks`, Recharts, TanStack Table, Atlaskit Pragmatic Drag and Drop; Pillow as a new API dependency for digest PNG rendering (add through uv and update `apps/api/uv.lock`)

**Storage**: PostgreSQL through Django models and migrations; Redis for existing Celery broker/cache roles; external metric credentials encrypted at rest using existing Plane encryption utilities

**Testing**: API pytest suite under `apps/api/plane/tests`; frontend Vitest suites in the owning app/package; repository checks via `pnpm check` and API Ruff/pytest commands

**Target Platform**: Plane self-managed and hosted web application; workspace-scoped authenticated API, anonymous public dashboard page/embed, and Celery workers

**Project Type**: Full-stack web application in the existing monorepo

**Performance Goals**: Meet spec goals: 12-widget dashboard p95 load under 800 ms with current results at 300 concurrent viewers; public embeds p95 under 300 ms; digest delivery within two minutes of scheduled time. Cache only aggregate results with viewer/scope-safe keys and revocation-aware expiry.

**Constraints**: Maximum 24 widgets per dashboard, 5 digests per dashboard, 20 external email recipients per digest, 50 work items per table widget, 5/15/60-minute external metric refresh intervals, 12-column layout; viewer queries must be intersected with current project access; public output contains aggregate charts/totals only; outbound HTTP must use SSRF-safe pinned fetches and revalidate each redirect; schedules use IANA timezones and must remain local-time correct across DST.

**Scale/Scope**: New workspace dashboard feature spanning `apps/api`, `apps/web`, and shared `packages/types`, `packages/constants`, and `packages/i18n`; custom dashboard data is isolated from legacy home-dashboard widgets. No cross-workspace dashboard support.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled placeholders, so no adopted principles, mandatory gates, or governance rules can be evaluated. No feature-level violation is identified. Use the repository's `AGENTS.md` conventions as the implementation baseline. Re-run this check if the constitution is populated before implementation.

**Gate before research**: PASS — no ratified gates are present to fail.

## Project Structure

### Documentation (this feature)

```text
specs/001-custom-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── dashboard-api.yaml
└── tasks.md                 # Phase 2, created separately by $speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/dashboard.py                 # dashboard, widget, membership, digest, access, audit models
├── db/models/__init__.py                  # export new models
├── app/serializers/dashboard.py
├── app/views/dashboard/                   # authenticated, configuration, data, and public endpoints
├── app/urls/dashboard.py                  # workspace and tokenized public routes
├── bgtasks/dashboard_task.py              # due digest/metric sweep and idempotent delivery/refresh
├── utils/dashboard_metrics.py             # validated aggregation and owner/viewer project scoping
└── migrations/                            # generated Django migration(s) and migrations_lockfile.txt

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/dashboards/  # list, detail, presentation, and public routes
├── components/dashboards/                            # builder, grid, widgets, sharing, digests
├── services/custom-dashboard.service.ts
├── store/custom-dashboard.store.ts
└── hooks/store/use-custom-dashboard.ts

packages/
├── types/src/custom-dashboard.ts          # API and widget configuration types
├── constants/src/custom-dashboard.ts      # widget, measure, grouping, layout limits
└── i18n/src/locales/*/custom-dashboard.json
```

**Structure Decision**: Follow the existing monorepo boundaries. Keep API models in the shared Django model package and workspace endpoints in `plane.app`, consistent with current workspace analytics and home-dashboard APIs. Register new URL patterns through `plane/app/urls/__init__.py`. Keep the legacy `/dashboard/` home-widget API and its `TWidget` types independent. Add the dashboard route to the existing workspace route groups and register its MobX store through the web app's root store. Reuse analytics aggregation, `@plane/blocks` chart primitives, current table primitives, and drag-and-drop dependencies where their contracts fit.

## Design Decisions

- Store widget configuration and grid placement separately; validate the 12-column bounds and 24-widget cap in the API transaction as well as the UI.
- Use a dashboard membership join for explicit viewers/editors, with workspace scope as a sharing mode. Resolve dashboard permission and workspace membership on each request; resolve accessible project IDs from the current viewer on every Plane-data query.
- Keep viewer-level date, priority, label, and assignee filters client-local. Persist only editor-configured widget filters and dashboard defaults.
- Store public dashboard token hashes and embed expiry in dedicated access records. Check token status, workspace/instance switches, and expiry on every public request. Use a public aggregate serializer/query path with no row data, work-item labels or titles, comments, or contact details.
- Reuse `plane.utils.url_security.pinned_fetch_following_redirects` and `read_capped_body` for metric tests and refreshes. Apply workspace allowlists in addition to instance policy, cap response bytes/time, and encrypt configured request headers.
- Use Celery's existing database-backed beat scheduler with a frequent due-work sweep. Advance digest occurrences using the stored IANA timezone, claim each send transactionally with an idempotency key, and persist recipient-level subscription and delivery outcomes.
- Render digest widget PNGs in the worker from the same validated aggregate DTOs using a small Pillow-based renderer. This avoids adding a browser runtime to workers and makes the owner-scoped report consistent across recipients; table widgets also produce CSV attachments.

## Complexity Tracking

The feature adds dedicated authorization, public access, and digest delivery records because those capabilities are absent from the legacy home dashboard and cannot safely share its fixed-widget contract. This is required by the feature's distinct viewer/editor permissions, revocable anonymous access, and recipient-level send state. No additional project or service is planned.

## Constitution Check (post-design)

No ratified constitution constraints are available to re-evaluate. The design follows the repository's Django/React package boundaries, typed shared contracts, existing Celery infrastructure, and migration workflow. **Gate: PASS pending a populated constitution.**
