# Implementation Plan for Custom Workspace Dashboards

**Feature identifier** `001-custom-workspace-dashboards` · **Date** 2026-12-08 · [Specification](spec.md)

The checkout is detached at `18bdefae3`. Spec Kit resolved the feature identifier from its configuration.

## Summary

Build workspace dashboard authoring and scoped reporting in Plane Web. Use Django for permissions, aggregation and durable configuration, Celery for refresh and delivery, and Redis for bounded result reuse and warmed anonymous responses. Share a safe chart representation across the app, digest renderer and public viewer, with distinct access checks and payloads for each surface.

## Technical Context

| Area | Choice |
|---|---|
| Languages | Python 3.12, strict TypeScript |
| Frameworks | Django 5.2, Django REST Framework, React Router, React, MobX, Recharts, Celery and Celery Beat |
| Storage | PostgreSQL for durable state, Redis for result reuse and anonymous read state |
| Validation | Django pytest via Docker, Vitest for reusable UI logic, browser and load scenarios in the quickstart |
| Target | Plane Cloud and self-managed instances, existing workspace and public web surfaces |
| Limits | 12 columns, 24 widgets, 50 displayed rows, five digests, 20 external addresses per digest |
| Performance | 12 widgets under 800 ms p95 at 300 concurrent opens and ≥90% peak reuse. 20,000 active dashboards refreshed within five minutes. Warm embeds under 300 ms p95 without primary-store reads. Scheduled sends within two minutes. |
| Runtime cadence | Five-minute presentation polling, ten-minute result lifetime and saved-view refresh for boards visited within seven days, independent 5/15/60-minute external metric cadence |

## Constitution Check

The constitution is an unratified template with no enforceable project gates. Before research, adopt the repository's Agent Development Guide as the practical baseline. The design uses existing apps, typed boundaries, repository dependency conventions, generated Django migrations with the migration lockfile and unit coverage. Post-design review found no conflicts. Implementation must also apply copyright headers, locale synchronization, lint and type checks.

## Project Structure

| Path | Responsibility |
|---|---|
| `apps/api/plane/db/` | Dashboard, policy and delivery models and generated migrations |
| `apps/api/plane/app/` | Workspace REST endpoints, settings, permission checks and query orchestration |
| `apps/api/plane/space/` | Anonymous page, embed and aggregate download API |
| `apps/api/plane/license/` | Instance-level capability controls |
| `apps/api/plane/bgtasks/`, `apps/api/templates/emails/` | Refresh and digest jobs, email template |
| `apps/api/plane/tests/` | Unit, API contract and integration coverage |
| `apps/web/app/`, `apps/web/components/`, `apps/web/store/` | Workspace routes, sidebar, dashboard editor, presentation and settings |
| `apps/space/`, `apps/admin/` | Anonymous UI and instance controls |
| `packages/{types,services,blocks,i18n}/` | Typed contracts, HTTP clients, reusable chart presentation and localized copy |

## Implementation Approach

1. Establish workspace capability gating, durable entities, authorization and a management list for admins. Cover role transitions, explicit grants, guest copying and owner departure.
2. Build dashboard editor, layout persistence, filters and batched results. Add authorized export and drill-in actions and presentation polling. Keep widget configuration typed and reject unsupported metric/grouping combinations.
3. Introduce saved-view refresh with bounded worker batches prioritized independently of digest delivery. Record qualified visits across surfaces. Reuse aggregated results for equivalent effective filters and authorized project scopes, keeping raw row actions independently authorized.
4. Add external source settings, configuration and connection testing. Run fetches in dedicated workers with centrally enforced destination policy, bounded I/O and sanitized outcomes. Render the stored value and status through each applicable surface.
5. Add digest scheduling, recipient validation, snapshot rendering and per-recipient delivery tracking. Use saved filters and the current eligible owner for both triggers. Recheck before dispatch and suppress canceled recipients.
6. Add aggregate-only publication with revocable page and embed grants and protected anonymous PNG delivery. Use the same live gate on all anonymous actions. Ship rollout switches, workspace activity, operational metrics and help-center guidance for building, digests and embedding. Treat launch dates in FR-015 as release milestones managed by workspace enablement.

## Design Artifacts

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/dashboard.md)
- [Validation quickstart](quickstart.md)
