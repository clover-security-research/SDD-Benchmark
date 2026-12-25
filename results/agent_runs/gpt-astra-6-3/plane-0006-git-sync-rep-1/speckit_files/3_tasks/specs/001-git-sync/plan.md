# Implementation Plan: Git Sync for GitHub and GitLab

**Branch** `001-git-sync` (Spec Kit identifier, detached checkout) | **Date** 2026-12-24 | **Input** [Feature specification](spec.md)

## Summary

Add a workspace-scoped Git Sync service inside Plane's Django backend. Authenticated deliveries enter a durable inbox. Celery workers resolve references, apply project rules and publish summaries. The web app and public API share visibility checks and persisted development data.

## Technical Context

- **Language and dependencies** Python 3.12, Django 5.2.17, DRF, Celery 5.5.3, requests, PyJWT and cryptography. Strict TypeScript, React 19, React Router, MobX, Propel and Plane blocks.
- **Storage and platform** PostgreSQL for history and effects, Redis for shared throttling, existing Celery broker and beat. Cloud and self-managed Linux deployments with browser clients.
- **Testing** Docker pytest, TypeScript checks, repository Vitest patterns for new UI logic and provider sandbox trials.
- **Performance and scale** Durable acceptance within one second. Median panel latency under 5 seconds and p95 under 30 seconds. Cap listings at 5,000 and calls at 50 per rolling second per connection across workers. Reconcile 214 legacy workspaces.
- **Constraints** No new service or host-specific deployment configuration. Preserve private hosts, guest restrictions, retained history and credential boundaries. Exclude two-way issue sync, code browsing, review and deployments.

## Constitution Check

Before design, .specify/memory/constitution.md contains only unratified placeholders. No constitutional gate applies. Apply AGENTS.md conventions for tests, dependencies, migrations, copyright and translations.

After design, pass. Existing packages and processes cover the design. Generate Django migrations with the pinned uv toolchain and commit the generated migrations_lockfile.txt. Use catalog and workspace dependencies, copyright headers, translation workflow and locale parity checks. No exceptions required.

## Project Structure

### Documentation (this feature)

Within specs/001-git-sync/ see [research.md](research.md), [data-model.md](data-model.md), [contracts/git-sync.md](contracts/git-sync.md) and [quickstart.md](quickstart.md).

### Source Code (repository root)

| Area | Planned responsibility |
|---|---|
| apps/api/plane/db/models/integration/ and db/migrations/ | Add Git Sync records, indexes and constraints alongside legacy models. |
| apps/api/plane/app/ and api/ | Session and v1 URLs, serializers, views and schema. Share services in proposed plane/git_sync/ for authorization, providers, parsing, reconciliation and writes. |
| apps/api/plane/bgtasks/ and license/ | Dispatch, retries, cleanup, activity integration and instance configuration. |
| apps/web/app/, components/, services/, store/ | Workspace integrations, profile connections, project settings, item panel and typed MobX actions. |
| apps/admin/ and packages/{types,i18n}/ | Instance forms, shared DTOs and localized copy. |
| apps/api/plane/tests/ and adjacent UI tests | Parser, permissions, provider fixtures, concurrency, migration and rendering coverage. |

## Processing design

1. **Access and setup (FR-001–008, 019)** Implement [provider boundaries](research.md) and [settings contracts](contracts/git-sync.md). Redact before truncation including echoed secrets, query parameters and headers. Exclude bodies from tracing and breadcrumbs. Use 15-second connect and 30-second read timeouts. Reserve Redis slots for every page and retry. Defer 429 and transient 5xx using provider wait hints or bounded exponential backoff with jitter. Surface exhausted attempts and authorization owner.
2. **Discovery (FR-009–011, 017)** Dispatch on commit and sweep pending inbox rows after broker failure. Fan out once per active link, deduplicate workspace work and recheck generations before effects. Match complete case-insensitive project keys and numeric sequences with alphanumeric boundaries in branch, PR title/body and commit messages. Resolve known workspace pairs in bulk, union closing intent and refresh edited sources. Use shared item queryset from app/views/issue/base.py including guest_view_all_features with public ProjectEntityPermission. Refresh open panels via short conditional polling every two seconds while visible.
3. **Transitions (FR-012–014)** Apply branch create, open including drafts, ready, merge and unmerged close independently. Default unset. Match close/closes/closed, fix/fixes/fixed and resolve/resolves/resolved immediately before keys ignoring case. Merge ordinary and closing PR mentions once. Only default-branch commit pushes invoke keyword merge. Follow [locking and actor rules](data-model.md). Snapshot IssueDetailSerializer, use Issue.save() for completed_at and persist activity intent atomically. Extend issue_activity and model_activity with durable effect IDs, Git Sync origin and source URL while retaining Plane navigation. Deduplicate notifications per recipient and verify cycle reporting uses the same actor.
4. **Feedback (FR-015–016)** Mark summaries dirty on PR edits and all item state writes including manual and bulk changes. Serialize per PR, recheck policy, render latest data and skip unchanged digests. Reschedule if changed during write. Expose branch and draft actions only to editors and enforce again server-side.
5. **Operations (FR-018–022)** Replay through the same effect ledger with current permissions and original link scope. On first settings visit upsert WorkspaceIntegration and GithubRepositorySync mappings with recoverable per-source failures. Reconcile GithubIssueSync and GithubCommentSync IDs and counts before retirement. Keep old page read-only with banner until 1.17. On rollback disable dispatch and writes, retain inbox, mappings and originals. Gate Cloud opt-in from 2027-03-15 UTC and GA from 2027-05-03 UTC, self-managed on by default in 1.16.
6. **Measurement** Count active connections and distinct linked repositories per workspace, distinct referenced PRs over all observed linked PRs, weekly applied transitions and successful edits per PR. Measure provider event time to first visible panel response with client refresh probes, tracking receipt lag separately. Report median and p95 per provider without payloads or credentials.

## Complexity Tracking

No gate violations. The inbox and effect ledger address separate failure boundaries described in [research](research.md).
