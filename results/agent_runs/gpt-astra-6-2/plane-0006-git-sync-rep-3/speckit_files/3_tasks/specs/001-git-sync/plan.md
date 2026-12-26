# Implementation Plan: Git Sync for GitHub and GitLab

**Feature** `001-git-sync` · **Checkout** detached HEAD · **Date** 2026-12-26 · [Feature specification](spec.md)

## Summary

Build a workspace-scoped integration in Plane's Django API and web client. A verified delivery becomes a durable database record before Celery resolves work-item references, applies configured state transitions and refreshes PR summaries. Separate repository identity from connection authority so two projects can share a monorepo and two workspaces can safely receive events from the same installation.

## Technical Context

| Area | Selection |
| --- | --- |
| Runtime and platform | Existing Linux API/worker deployment, Python 3.12, Django 5.2, DRF, Celery 5.5, PostgreSQL, existing broker and Redis-compatible cache. TypeScript, React Router, React, MobX and SWR in the web client. |
| Provider dependencies | Existing requests, PyJWT, cryptography and Plane encryption helper. Keep provider HTTP, token refresh, grant checks, redirects, TLS and log scrubbing inside the adapter layer. |
| Test tooling | Repository Docker pytest stack, API unit and contract suites, workspace Vitest pattern for client logic, pnpm checks and locale parity. |
| Performance | Verified receipt under one second. Event-to-visible-panel median under five seconds and p95 under 30. Cap provider traffic at 50 requests/second/connection across all workers and interactive calls. |
| Scale and retention | Browse up to 5,000 repositories, show 20 commits per item, retain diagnostics 30 days. Reconcile all 214 legacy customer workspaces before table retirement. |
| Product constraints | Cloud workspace beta from 2027-03-15, GA target 2027-05-03, self-managed default in release 1.16. Keep legacy read access through the 1.17 retirement gate. |

## Constitution Check

**Before research — pass.** The constitution in this checkout contains unratified template placeholders. Its examples establish no additional project gates. Apply the supplied repository guide to implementation, including feature unit tests, uv pinning, generated migrations and lockfile, TypeScript strictness, translations and copyright headers.

**After design — pass.** The design uses the existing db app, DRF APIs, Celery workers and workspace packages. Schema changes follow the existing migration generator. Role checks and replay invariants have explicit contract and validation coverage. No constitutional exception is required.

## Project Structure

| Repository location | Planned responsibility |
| --- | --- |
| specs/001-git-sync/ | This plan, [research](research.md), [model](data-model.md), [interface contracts](contracts/git-sync.md) and [validation guide](quickstart.md). |
| apps/api/plane/db/models/integration/ and db/migrations/ | Add Git Sync records and constraints alongside legacy GitHub models. Generate migrations with the repo command and commit migrations_lockfile.txt. |
| apps/api/plane/ (new git_sync/ service), bgtasks/ | Provider adapters, reference resolution, role checks, state effects, migration/reconciliation, Celery processing, reconciliation sweeps and retention jobs. |
| apps/api/plane/app/ and apps/api/plane/api/ | Session views and routes, signed webhook ingress and versioned key-authenticated API. Use plane/license/ for instance-admin configuration. |
| apps/web/app/routes/, apps/web/components/, apps/web/services/integrations/, apps/web/store/issue/issue-details/ | Register workspace, profile and project settings, item panel and actions. Reuse item-detail widgets and permission hooks. Cache panel data by workspace/project/item and invalidate on activity or refresh visible panels within the latency target. |
| apps/admin/, packages/types/, packages/i18n/ | Instance configuration, typed wire payloads and translated UI strings. Use Propel primitives and Plane composite components. |
| apps/api/plane/tests/ | Unit/domain, permission, worker, migration and API contract coverage. Add client tests for status, role visibility, drafts, pagination and write errors. |

## Implementation design

1. **Connect and authorize (FR-001–006, FR-017).** Build independent probes and credential lifecycles first. Preserve the configured private host, path, port and CA. Derive API roots under that base. Verify TLS on HTTPS, allow explicitly configured HTTP, and constrain all credential-bearing requests to their approved provider origin and base. Follow bounded redirects manually, refusing unauthorized destinations and stripping credentials before any approved origin change. Apply the same checks to pagination and provider-provided URLs. Use 15-second connect and 30-second read timeouts, shared connection rate limiting, provider retry/reset delays and bounded jittered retries on transient server errors. Reconcile uncertain writes before retrying. Distinguish expired grants from transient failures.
2. **Ingest and match (FR-007–010, FR-015).** Verify and retain, then index branch names, PR title/body and commit messages in the receiving workspace. Match complete case-insensitive project identifier and integer sequence pairs with token boundaries and deduplicate by item/object while retaining each source. Detect close/closes/closed, fix/fixes/fixed and resolve/resolves/resolved immediately followed by an identifier with whitespace. Base fork PRs on the linked target. A newly observed repo event needs an active eligible link. Fan out once per workspace, suppress explicitly unlinked target projects, and resolve ordinary lifecycle mappings and closing intent into at most one transition per item/event. Closing intent uses merge mapping on PR merge or default-branch commit push. Refresh PR source sets on edits.
3. **Attribute and publish (FR-011–014).** Match actor by personal grant for provider instance/account in this workspace, then by unique active member email (commit author for commits/pushes, public provider email for PR events). Use the relevant pusher, opener, reviewer-ready actor or merger and fall back to the workspace bot on ambiguity. Never impersonate the actor for authorization. Share committed state activity with notification and cycle paths. Batch updates to each PR within five seconds of the first dirty event. Editors use the selected link grant for provider actions. Viewer permissions are checked at read time, including restricted guest item visibility.
4. **Operate and release (FR-016, FR-018–021).** Sanitize known credential values and sensitive keys across URL, headers, nested payloads and bodies before persistence or truncation. Keep error breadcrumbs to IDs and error categories. Catalog inbound and outbound attempts and expose scoped log views. Track active connections per workspace, distinct linked repos, distinct referenced PRs / distinct observed PRs, weekly unique automated transitions, event-to-panel visibility distribution and confirmed summary edits per PR. Measure provider-to-visible time and receipt-to-visible lag separately. Avoid item content and credentials in metric labels.
5. **Migrate and roll out.** Add schema before enabling any tenant. Serialize first-visit migration per workspace, copy credentials into encrypted connections, map every old row and verify inventory before switching reads/writes. Resume safely after partial failure. Expose a read-only compatibility page with banner and reconciliation progress. Keep issue import independent. For the Cloud beta allowlisted workspaces only, observe latency, duplicate effects, permission isolation and migration coverage before GA. Pause new effects via the server gate on rollback, preserve data and pending work, then resume from durable checkpoints. Run a fleet reconciliation including unvisited workspaces before scheduling 1.17 removal. Require zero unexplained source rows and a verified restore/archive path before destructive migration.
