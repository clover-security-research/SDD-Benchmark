# Implementation Plan: Git Sync for GitHub and GitLab

**Feature** `001-git-sync` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Receive authenticated Git events into a durable PostgreSQL inbox, then use Plane’s Celery workers to associate development artifacts with work items, apply project-authorized transitions and maintain review comments. A repository has one provider identity across Plane. Its connections, processing authority and visible history have distinct workspace and project boundaries. Both the settings UI and API-key endpoints call the same application services.

## Technical Context

| Area | Design |
| --- | --- |
| Runtime | Repository-pinned Python 3.12, Django 5.2, DRF, Celery 5.5 and requests. Strict TypeScript, React Router, MobX and pnpm workspaces for web and instance administration. |
| Deployment | Existing Cloud and self-managed API, PostgreSQL, RabbitMQ, Valkey, worker and beat services. PostgreSQL owns durable state. Use Valkey for shared per-connection throttling. |
| Performance | Commit a verified delivery and acknowledge within one second. Keep provider calls off the ingress path. Measure event-to-visible-panel p50 under 5 s and p95 under 30 s. Bound listing at 5,000 repositories, commit display at 20 and log retention at 30 days. |
| Validation | Existing Django pytest unit, app and v1 contract suites, Compose integration runs with real worker/database, frontend package checks and settings-to-provider acceptance runs. Reconcile migration across 214 legacy workspaces before rollout. |

## Constitution Check

Before research, inspection of `.specify/memory/constitution.md` found an unratified template with no operative principles. The repository guide governs implementation. Post-design review passes the applicable checks: use existing app boundaries, typed clients, Propel primitives and Plane blocks, unit tests per feature, uv-generated migrations and lockfile, matching locale keys and copyright headers. No architectural exception is required.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `apps/api/plane/db/models/integration/`, `apps/api/plane/db/migrations/` | Git records, constraints, indexes and compatibility mappings. Generate schema migrations using manage.py and commit the generated migrations lockfile. |
| `apps/api/plane/app/`, `apps/api/plane/api/` | Session and API-key serializers, permission-scoped querysets, routes and schema. Factor shared Git Sync application logic into a proposed `apps/api/plane/git_sync/` package for use by views and workers. |
| `apps/api/plane/bgtasks/`, `apps/api/plane/celery.py` | Inbox draining, effects, comment coalescing, retry recovery and daily log expiry. |
| `apps/api/plane/license/`, `apps/admin/` | Instance-admin configuration for hosted GitHub App and personal authorization applications. |
| `apps/web/app/`, `apps/web/components/`, `apps/web/services/integrations/`, `apps/web/store/` | Profile and integration settings, repo picker, Development panel, branch/draft actions and log inspection. |
| `packages/types/`, `packages/i18n/` | Shared request/response types and translations. |
| `apps/api/plane/tests/{unit,contract}/` | Provider adapters, authorization, model invariants, event processing, migration and public API regression coverage. |

The design documents in this directory are [research](research.md), [data model](data-model.md), [interface contracts](contracts/git-sync.md) and [quickstart](quickstart.md).

## Delivery design

1. **Provision and delegate (FR-001–009, FR-025).** Build the connection and outbound transport layer before exposing settings. Separate the principal authorizing a link from its credential owner. Test both provider capabilities independently, paginate through the selected connection and register hooks when authorized. Use the authorized base repository for fork events and outbound writes. Revocation suspends writes and prompts the owner to reconnect.
2. **Ingest and display (FR-010–012, FR-023–024).** Authenticate raw requests, transactionally store the source, workspace, unique delivery and sanitized replay data, then wake the worker. A periodic scan recovers committed but undispatched rows. Normalize events, resolve exact identifiers within that workspace and publish a permission-filtered Development view. Subscribe the open panel to a refresh or poll within the latency budget. Snapshot link scope for diagnostics so project access cannot expand through replay.
3. **Automate and attribute (FR-013–016).** Copy workspace defaults into new project links, validating state ownership. Lock the item, evaluate current state and record a stable effect key with the transition and activity intent in one transaction. Carry the event actor, origin and source link through activity, notification and cycle-reporting paths. Recover pending side effects by durable ID. Cross-project visibility confers no authority to change state.
4. **Publish and initiate (FR-017–022).** Coalesce changes by workspace and PR for five seconds. Compute summaries from current references; serialize provider writes and reconcile uncertain creates before retry. Editor actions resolve a live selected project link, read the default branch, then create a branch or draft through its connection. Refresh the panel only after provider confirmation.
5. **Expose and migrate (FR-026–028).** Apply feature gating and identical permission checks on session and public v1 routes. First Git Sync settings open invokes the idempotent workspace migration before presenting migrated links. Preserve issue/comment associations, display the legacy read-only banner until 1.17, and reconcile counts and relationship identities before enabling writes. Gate Cloud beta by workspace starting March 15, 2027, target GA May 3, 2027 after acceptance review, and default self-managed 1.16 on. Disabling rollout stops new effects while preserving history for recovery.
6. **Measure (FR-029).** Count active connections by workspace and distinct linked repositories; divide distinct observed target PRs with resolved references by all observed target PRs in the same cohort. Count committed transition effects per week, histogram event-to-readable-panel delay and count successful comment edits per workspace/PR. Exclude replay duplicates. Record connection IDs and error codes in monitoring, keeping credentials and payloads out of breadcrumbs.

## Complexity Tracking

No constitution violations. The existing API and worker deployments own all new behavior.
