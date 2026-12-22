# Implementation Plan: Git Sync

**Feature branch** — `001-add-git-sync` (Spec Kit feature name, checkout is detached)  
**Date** — 2026-12-08  
**Specification** — [Git Sync](spec.md)

## Summary

Add GitHub.com, GHES and GitLab Git Sync to Plane’s workspace and project settings and work-item detail. Verify and persist provider deliveries before acknowledgement, process them with Celery, and project development activity into workspace-scoped records. Reuse Plane’s issue permissions and mutation path for display and automation. Use the configured repository connection for authorized writes, and retain legacy links and history during rollout.

## Technical context

| Area | Design |
|---|---|
| Languages | Python 3.12 and strict TypeScript on Node 22+ and pnpm |
| Primary dependencies | Django, Django REST Framework, Celery, requests, cryptography, React, MobX and Propel |
| Storage and delivery | PostgreSQL for records, pending work and effect keys, Valkey/Redis for distributed provider rate admission, RabbitMQ as Celery broker |
| Testing | Existing pytest/Django Docker stack, TypeScript checks and package test conventions |
| Platform and scope | Plane Cloud and self-managed Plane, web workspace/project/profile and work-item UI, instance settings and public integration API |
| Performance | Valid acknowledgement within 1 second. Median event-to-panel under 5 seconds and p95 under 30 seconds in beta. Maximum 50 provider requests per second per connection, 5,000 browse results, five-second summary coalescing. |
| Constraints | Approved private origins and per-connection CA, write-only credentials, current workspace/project/issue authorization, 30-day replay, durable deduplication, legacy preservation |

## Constitution check

The checked-in constitution is an unfilled template. It defines no ratified gates. Before research, the plan adopted the checkout’s Agent Development Guide as the concrete engineering baseline. After design, the artifacts keep changes inside the existing stack, use backend and frontend checks and unit tests, and call for generated Django migrations with the migration lockfile. Localized UI strings follow the repository locale synchronization workflow. No complexity exception is required.

## Project structure

| Existing path | Planned responsibility |
|---|---|
| `apps/api/plane/db/models/integration/`, `apps/api/plane/db/migrations/` | Git Sync records and additive migrations, with legacy integration models preserved |
| `apps/api/plane/app/`, `apps/api/plane/api/` | Session-backed settings, logs and work-item endpoints, plus authenticated public API |
| `apps/api/plane/web/`, `apps/api/plane/authentication/` | Provider ingress and personal authorization callback wiring |
| `apps/api/plane/utils/`, `apps/api/plane/bgtasks/`, `apps/api/plane/celery.py` | Integration service and provider adapters, durable-work sweep, retry and retention jobs, with worker imports registered in `plane/settings/common.py` |
| `apps/web/app/`, `apps/web/components/`, `apps/web/services/`, `apps/web/store/` | Settings and Development UI with authenticated requests and scoped state |
| `apps/admin/`, `packages/types/`, `packages/i18n/` | Instance credential setup, shared UI contracts and translations |
| `apps/api/plane/tests/` | Existing unit and integration test suites |

## Implementation design

1. **Connections and links (FR-001–006).** Implement a common provider transport and capability model. Reuse Plane’s cryptography dependency and instance configuration conventions for a versioned key. Create admin workspace and instance settings, member profile flows, repository browsing and project link editing. Project-admin authorization explicitly checks project membership and role. Workspace admins need project membership to manage links. For each copied default, resolve a unique current state by group and normalized name in the target project.
2. **Intake and Development (FR-007–009).** Authenticate the exact delivery scope and store the replay envelope and pending work in one transaction. Dispatch after commit and recover missed dispatches through Celery beat. Resolve provider repository identity using the authorized connection or installation and fan out into eligible workspaces. Normalize events for branch, push, PR/MR and CI. Apply freshness per artifact facet and expose Development through issue view checks, including guest restrictions. Keep 20 newest commits with a stable tie-breaker.
3. **Automation (FR-010–012).** Evaluate each referenced item once per logical event. Draft opens use the opened mapping and readiness changes use the ready mapping. A merge or default-branch push uses the merged mapping for closing references. Resolve actor in provider-host order per spec. Extend the existing issue mutation and activity path with explicit Git Sync provenance and deduplicated notification handoff. Preserve issue completion timestamps and downstream analytics behavior.
4. **Provider writes (FR-013–014).** Queue managed summaries per provider PR/MR and reconcile comment identity before retrying. Item state changes and reference edits enqueue re-rendering. Render publishable references only, escape provider Markdown and replace an empty summary with neutral content. For user actions, check work-item edit access, select an active repository link and resolve branch/default refs. Verify selected connection grants and use a durable operation ID to reconcile ambiguous results. Surface pending, success and actionable errors.
5. **Operations and rollout (FR-015–019).** Derive log visibility from stored affected link scopes and redact fields using current permissions. Workspace admin replay uses the saved authenticated envelope. Schedule bounded retries with provider timing and shared connection rate admission. Track active connections and links, referenced PR/MR share, weekly transitions, intake-to-panel time and comment edits per PR/MR. Adopt legacy records during first settings load with resumable migration state, reconcile totals by workspace and preserve history through the 1.17 retirement.

## Design artifacts

- [Research and decisions](research.md)
- [Data model and state transitions](data-model.md)
- [Interfaces and authorization](contracts/git-sync.md)
- [Validation quickstart](quickstart.md)
