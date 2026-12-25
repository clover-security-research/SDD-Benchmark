# Implementation Plan: Git Sync for GitHub and GitLab

**Feature** `001-git-sync` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add a workspace-scoped Git Sync integration to Plane. A verified delivery enters a PostgreSQL inbox, feeds development history for authorized items, and drives project-specific automation and a workspace-owned provider comment. Both the web app and public v1 API use the same permission-scoped services. Legacy issue associations remain traceable during rollout.

## Technical Context

| Area | Implementation baseline |
|---|---|
| Language and platform | Python 3.12, Django 5.2, DRF, psycopg 3; strict TypeScript, React Router, MobX, pnpm 11. Hosted and self-managed Linux deployments. |
| Dependencies | Existing requests transport, PyJWT, cryptography, Django ORM, Celery 5.5, Redis. PostgreSQL owns durable state; Redis enforces shared limits across workers. |
| Tests | Docker pytest unit and DRF contracts, Vitest service tests, browser and provider acceptance runs. |
| Service budgets | Durable ACK within 1 s, beta event-to-panel median <5 s and p95 <30 s; 50 calls/s/connection across all workers, 15 s connect and 30 s read, five-second comment coalescing. |
| Scale and retention | 5,000 repositories per search traversal, newest 20 commits per panel, 30-day logs and replay, 214 legacy workspaces to reconcile. |

## Constitution Check

Before research, the constitution contained only unratified template placeholders. No constitution-specific gates apply. The repository guide requires unit coverage, existing package conventions, generated migrations plus generated lockfile, translation parity and copyright headers. Post-design review passes these design gates: all surfaces use the existing stacks, validation covers each story, and the implementation workflow below includes the repository checks. No exception is required.

## Project Structure

| Path | Planned responsibility |
|---|---|
| specs/001-git-sync/ | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/git-sync.md), [validation guide](quickstart.md). |
| apps/api/plane/db/models/integration/, db/migrations/ under apps/api/plane/ | New entities alongside legacy github.py; register models and generate migrations with uv and the migrations lockfile. |
| apps/api/plane/app/, apps/api/plane/api/ | Browser routes/controllers and public v1 work-item/project routes. Share proposed plane Git Sync domain services and provider adapters. |
| apps/api/plane/bgtasks/, apps/api/plane/utils/ | Inbox processing, summary publisher, retention/recovery, existing activity pipeline and scoped HTTP transport. |
| apps/web/app/, apps/web/components/, apps/web/store/issue/issue-details/ | Route registration, integration/profile/project settings, full and peek issue Development views and scoped MobX state. |
| apps/admin/, packages/services/, packages/types/, packages/i18n/ | Provider registration forms, typed clients, shared response types and locale strings. Use Propel primitives and Plane blocks. |
| apps/api/plane/tests/ | Unit, API contract, permission parity and recovery coverage. |

## Processing design

1. **Connect and link (FR-001–007, 025).** Test independent provider operations even after one fails. Encrypt credentials with Plane's encryption utility and fail closed on empty encryption output. Retire or mark revoked grants for reauthorization. A connection-scoped client preserves CA verification, prefix and port; validate pagination and redirects on every hop. Apply a shared Redis limiter, bounded exponential backoff with jitter for 429/5xx, honoring Retry-After/reset times. Retry side effects only after reconciliation. Sanitize secrets in headers, URL, body and diagnostic previews before persistence/display; omit payloads from breadcrumbs.
2. **Ingest and project (FR-008–012, 023–024).** Persist accepted evidence plus eligible link generations together. Dispatch Celery after commit; sweep pending/expired leases. Resolve whole identifier/sequence tokens case-insensitively against the receiving workspace, deduplicate occurrences, and consult project unlink tombstones before projection. Ignore unknowns. Treat request edits as replacements of their reference set. Associate CI by target request/head SHA and reject stale head results. Index by workspace/item for reads. Freeze historical projections when a link ends.
3. **Apply project policy (FR-013–016).** Evaluate branch creation, open, ready, merge and unmerged close using each item's project mapping. Recognize closes/closed/fixes/fixed/resolves/resolved plus a whole identifier in merged request text or default-branch commit messages. Collapse merged-event and keyword effects for the same occurrence. Lock item and reject stale lifecycle revisions, missing targets, unauthorized moves or a move from Completed to another group. Attribute opening to author, merge to merger, push to pusher with the specified commit-email fallback. Record source URL and Git Sync origin through the existing activity, notification and analytics path.
4. **Publish and create (FR-017–022).** Dirty the workspace/request summary on text edits and item state changes from any Plane entry point. Within five seconds combine pending changes and publish current identifier, title, state, priority, assignees and Plane link once per distinct item. Escape user text in provider Markdown. Collapse lists above ten with visible count; edit to a neutral message at zero. Recheck summary toggle and writing authorization immediately before sending. Select the oldest eligible active link with ID tie-break, keep its binding while active, and reconcile by marker after failover. Branch action derives lowercase identifier plus slugified title and refuses collisions. Draft action uses the item branch and includes identifier in title.
5. **Migrate and release (FR-026–029).** On authorized first Git Sync settings entry schedule a workspace-locked import through WorkspaceIntegration → GithubRepositorySync → GithubRepository and GithubIssueSync. Preserve GithubCommentSync lineage, report unmappable rows and resume by legacy ID. Keep the legacy page read-only through 1.16; require reconciliation before retirement in 1.17. Introduce a shared server capability GIT_SYNC, expose it to UI and enforce it at ingress, processing and mutation. Cloud allow-listed beta starts 2027-03-15, GA target 2027-05-03 subject to acceptance, self-managed default on in 1.16. Disabling a workspace pauses effects and publication while retaining history.
6. **Measure.** Count active connections by workspace and distinct linked repositories. Divide distinct requests with a resolved item by distinct observed requests within the same workspace/window; count committed automation effects weekly and successful summary edits per workspace/request. Record provider event time to first panel-readable commit for median/p95, counting missing or invalid timestamps separately. Monitor ACK latency and queue lag separately. Use low-cardinality operational metrics and access-controlled workspace reporting.

## Complexity Tracking

No constitutional exceptions. The inbox, effect ledger and remote comment reconciliation cover separate crash boundaries described in the [data model](data-model.md).
