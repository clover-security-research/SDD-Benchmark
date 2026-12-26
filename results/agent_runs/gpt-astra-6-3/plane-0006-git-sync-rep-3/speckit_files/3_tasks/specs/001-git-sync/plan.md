# Implementation Plan: Git Sync for GitHub and GitLab

**Branch**: `001-git-sync` (Spec Kit identifier, checkout at detached HEAD) | **Date**: 2026-12-25 | **Spec**: [Git Sync](spec.md)

**Input**: specs/001-git-sync/spec.md

## Summary

Connect workspace and personal accounts, normalize authenticated GitHub and GitLab events once per affected workspace, and project references into Plane work items. Commit state changes with durable effect records. Publish comments and editor actions through the selected connection. Preserve historical associations during staged migration.

## Technical Context

- **Language/Version** — Python 3.12, strict TypeScript 5.8.3, Node ≥22.22.
- **Primary dependencies** — Django 5.2.17, DRF, Celery 5.5.3, requests, cryptography, React 19, React Router 8, MobX, SWR and Propel.
- **Storage** — PostgreSQL for durable state, Redis for coordination and RabbitMQ for Celery.
- **Testing** — Docker pytest unit and contract suites, Vitest in @plane/services, browser and provider acceptance runs.
- **Target platform and project type** — Plane Cloud and self-managed web, admin, API, worker and beat services.
- **Performance goals** — Durable receipt within one second, panel median below 5 s and p95 below 30 s, summary batching within 5 s.
- **Constraints** — 50 requests/s/connection, 30-day diagnostics, indefinite referenced commit history, secret-free projections and strict workspace boundaries.
- **Scale/scope** — Four host environments, 5,000 discovery results, 20 commits per panel and 214 legacy workspaces.

## Constitution Check

Pre-research pass. The constitution at .specify/memory/constitution.md contains placeholders only. Apply AGENTS.md and the feature acceptance criteria. Keep the existing stack and require unit coverage.

Post-design pass. The design uses existing packages and separates permissions, durable processing and provider calls. Generate db migrations with uv run python manage.py makemigrations db -n git_sync and include the generated migrations_lockfile.txt. Keep pinned dependencies, copyright headers, catalog and workspace references, and translated locale parity using the translate skill. Verification is specified in [quickstart](quickstart.md). No constitutional exceptions.

## Project Structure

### Documentation (this feature)

- specs/001-git-sync/plan.md
- [Phase 0 decisions](research.md)
- [Phase 1 data model](data-model.md)
- [HTTP and UI contracts](contracts/interfaces.md)
- [Validation guide](quickstart.md)

### Source code (repository root)

Planned locations within existing applications

```text
apps/api/plane/
  db/models/integration/     Git Sync models beside legacy github.py
  db/migrations/             additive schema and indexes
  app/                       session views, serializers, permissions and URLs
  api/                       v1 views, serializers and URLs
  authentication/            personal callbacks
  license/                   instance configuration
  git_sync/                  shared policies, providers, processing and import
  bgtasks/                   delivery, refresh, outbound and maintenance jobs
  celery.py                  recovery and retention schedules
  tests/{unit,contract}/     provider fixtures, permissions and concurrency
apps/web/
  app/                       routes and settings pages
  components/issues/         Development and activity
  store/                     MobX selection and pending operations
apps/admin/                  instance integration settings
packages/{types,services,i18n}/src/   DTOs, tested client and translations
```

**Structure decision** — Share authorization and domain operations across DRF surfaces. Keep provider-specific parsing and transport out of views and browser clients.

## Implementation sequence

1. **Access and upgrade (FR-001–008, 025–026)**. Add schema and instance settings first. Gate UI, endpoints and workers by workspace. Import under a workspace lock on first settings visit. Expose progress and resumable failures. Keep the old page read-only with a banner through 1.16. Disable competing legacy processing at cutover. Validate connection probes, consent and repository selection before enabling delivery effects.
2. **Read path (FR-009–013)**. Verify, commit and acknowledge before network reads. Dispatch on commit with beat recovery. Normalize push, branch, PR/MR and check events, hydrating incomplete payloads. Partition by workspace and evaluate current links before each effect. Index item projections and refresh mounted visible panels every two seconds with conditional reads, invalidating immediately after local actions.
3. **State and attribution (FR-014–018)**. Resolve mappings and credit under item locks as specified in the data model. Integrate with bgtasks/issue_activities_task.py and existing notification and cycle paths. Pass the same credited actor, origin, transition ID and source URL throughout. Deduplicate downstream consumers by transition ID.
4. **Review and editor actions (FR-019–021)**. Add summary refresh on reference reconciliation and all item state changes, including manual changes. Recheck policy at dispatch. Use durable action IDs and show pending, success and recoverable failure states in the panel.
5. **Operations (FR-022–026)**. Ship scoped diagnostics and replay before beta. Track connection counts per workspace, distinct active repositories, distinct PRs ever referencing items divided by distinct observed PRs, weekly transition receipts and successful edits per PR. Correlate provider occurrence with first visible panel render via opaque event ID, reporting median/p95 and missing timestamp or render coverage separately. Send only error category and opaque connection ID to monitoring.

Enable selected Cloud workspaces from 2027-03-15, target GA 2027-05-03 after acceptance checks, and default on in self-managed 1.16. Pause processing and writes with the workspace flag on rollback, retaining queued work and history. Before 1.17 retirement run the same importer for unvisited tenants and block deletion until all 214 reconcile by identity and count, including issue and comment relationships.

## Complexity Tracking

No gate violations.
