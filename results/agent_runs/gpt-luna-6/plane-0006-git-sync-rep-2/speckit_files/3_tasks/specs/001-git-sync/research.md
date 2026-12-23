# Research: Git Sync

## Repository Findings

- The backend is a Django/DRF application under `apps/api/plane`; domain models are in `db/models`, APIs in `app/views`, route registration in `app/urls`, and asynchronous jobs in `bgtasks`.
- Existing GitHub integration models in `apps/api/plane/db/models/integration/github.py` store repositories under project-scoped sync rows. They cannot represent a provider repository shared across multiple projects without a normalized repository entity and a separate project link.
- Existing provider OAuth implementations are in `apps/api/plane/authentication/provider/oauth/{github,gitlab}.py`. These are login flows and their scopes should not be widened or reused as the only Git Sync authorization. Git Sync needs separate grants and account/installation records.
- Work-item activity access is guarded in `apps/api/plane/app/views/issue/activity.py` by project scoping and restricted guest checks. Development reads must apply equivalent checks before returning provider data.
- Celery jobs already record automated issue activity and notifications. Git Sync state updates should use the established activity pipeline rather than writing an unaudited state field update.
- The repository has Fernet-based encryption helpers at `apps/api/plane/license/utils/encryption.py`, and webhook delivery logging/retention examples in `apps/api/plane/bgtasks/webhook_task.py` and `cleanup_task.py`.
- Existing frontend integration services and repository selection live in `apps/web/services/integrations/`, `apps/web/services/project/project.service.ts`, and `apps/web/components/integration/github/`. Work-item detail composition is under `apps/web/components/issues/issue-detail/`. Shared response types live in `packages/types`.
- Backend dependency management uses uv. Any schema migration must be generated and accompanied by `apps/api/migrations_lockfile.txt` updates.

## Decisions

### 1. Extend the existing application instead of adding a service

**Decision**: Keep Git Sync in the Django API and Celery workers. Put provider-specific calls behind a provider adapter layer under `plane/utils/integrations/git_sync/`, persist domain models in the existing integration model package, and expose DRF resources under the current API.

**Rationale**: Existing connections, workspace/project permission handling, issue activity attribution, background processing, and frontend API clients already live here. A separate service would add deployment and data consistency boundaries without a v1 requirement.

**Alternatives considered**: A dedicated Git Sync microservice was rejected because work-item state/activity writes and project permissions are owned by the existing API and database.

### 2. Use a normalized provider repository and many-to-many project link

**Decision**: Identify a repository by provider, normalized host, and provider repository ID. Store the Plane project and selected connection on a separate project-repository link. Allow multiple links to point at the same provider repository.

**Rationale**: The existing `GithubRepositorySync` is project-scoped and GitHub-only. Normalization supports GitLab, self-managed hosts, shared monorepos, separate connection authorization, and preserved project history after unlinking.

**Alternatives considered**: Extending the legacy per-project GitHub sync row was rejected because it cannot safely represent cross-project identity or a second provider.

### 3. Separate personal OAuth, workspace authorization, and GitHub App delivery

**Decision**: Keep Plane sign-in OAuth separate. Give personal GitHub/GitLab connections their own authorization state, minimum provider scopes, encrypted tokens and provider identity. Represent workspace connections and GitHub App installations independently. For GitHub.com inbound events, accept the shared GitHub App integration as required by the feature spec.

**Rationale**: Login tokens currently support sign-in and profile lookup; they are not a repository access contract. Explicit records make ownership, permissions, token expiry, secret redaction, and personal identity matching auditable.

**Alternatives considered**: Reusing the login token was rejected because it couples Git Sync access to authentication scopes and lifecycle. Persisting provider credentials as plaintext JSON was rejected because the feature requires secrets to remain undisclosed.

### 4. Use signed webhooks plus Celery and persistent deduplication

**Decision**: Verify provider signatures at the ingress endpoint, persist a delivery receipt keyed by provider/host/delivery ID, enqueue normalized processing, and return promptly. Make event effects idempotent using provider object IDs and delivery/event keys. Replay re-enqueues a stored receipt through the same processor.

**Rationale**: The spec requires at-least-once provider retry tolerance and a 30-second activity goal. A durable receipt separates safe ingress from provider API calls and provides the basis for diagnostics and replay.

**Alternatives considered**: Synchronous event processing was rejected because provider API latency and retries could delay or duplicate webhook responses. Polling was rejected because the requirements explicitly use provider events and need low-latency updates.

### 5. Treat custom provider hosts as configured integrations, not event-controlled URLs

**Decision**: Accept a normalized HTTPS base address from an authorized administrator for a self-managed provider. Validate host syntax, forbid embedded URL credentials, pin each outbound request to the validated destination, reject redirects to a different destination, and preserve TLS verification. Use the optional uploaded CA bundle only for that connection. Never derive API destinations from webhook payload URLs.

**Rationale**: Self-managed GitHub/GitLab may be deployed on private networks, so blanket rejection of private addresses would break an explicit requirement. Restricting requests to a saved, admin-controlled host avoids turning webhook payloads into arbitrary outbound requests. Response excerpts and logs must redact secrets.

**Alternatives considered**: Restricting connections to public DNS was rejected because self-managed instances can be internal. Disabling TLS checks for custom certificates was rejected because the feature supports CA bundles specifically to keep verification enabled.

### 6. Reuse existing issue visibility and activity attribution

**Decision**: Development activity reads require the same workspace/project membership and restricted guest item visibility as issue detail/activity. Automated state writes call the existing issue activity task with the matched member or workspace Git Sync bot as actor.

**Rationale**: This preserves current access policy and notification/audit behavior rather than introducing a second policy or activity stream.

**Alternatives considered**: Applying visibility only in the frontend was rejected because clients and authorized automation tools can call the API directly. Writing `Issue.state` directly was rejected because it skips the normal activity and notification behavior.

### 7. Keep event rules and summary-comment preferences on the project/workspace link

**Decision**: Store event-to-state mappings with the project-repository link. Store the summary-comment enablement setting at workspace scope, defaulting to enabled for new workspaces. Keep one provider comment identifier on each PR/MR activity record.

**Rationale**: One repository can have different state workflows in different Plane projects; a single repository-level mapping would not express that. Workspace-wide summary enablement matches the requirement, and a persisted remote comment ID makes in-place updates deterministic.

**Alternatives considered**: Global event mappings were rejected because state sets are project-specific. Creating a new comment for every update was rejected because the requirement promises one current summary comment.

### 8. Migrate legacy links lazily and idempotently

**Decision**: The first authorized visit to Git Sync settings invokes a transactional, idempotent migration service that converts legacy GitHub repository and project association rows into normalized repository/link rows. Keep legacy settings read-only during the transition and record migration completion per workspace. Preserve existing development/history rows and do not import or expand legacy issue synchronization into v1 behavior.

**Rationale**: The feature explicitly ties migration to first settings open and requires preserved associations. A guarded service can migrate older workspaces without blocking all deployments on one global backfill.

**Alternatives considered**: A one-time global migration was rejected because the requested migration trigger is first settings open and legacy installation data may need validation. Deleting legacy rows was rejected because existing history must remain available.

### 9. Retain redacted diagnostics for 30 days

**Decision**: Record inbound deliveries and outbound provider operations with status, timestamps, event/object references, error category, provider HTTP status, redacted response excerpt capped at 2 KB, attempt count and replay state. Delete records after 30 days through a scheduled cleanup task.

**Rationale**: This satisfies the diagnostics requirements and follows existing scheduled cleanup patterns. Raw authorization headers, tokens, webhook signatures and secret values are never persisted in diagnostic payloads.

**Alternatives considered**: Persisting complete provider requests/responses was rejected because payloads may contain personal or secret data and logs are exposed to administrators.

## Resolved Planning Choices

- v1 uses webhooks for inbound synchronization and stores provider object snapshots needed for the Development panel; it does not synchronize provider issues.
- Reference extraction is case-insensitive, recognizes project identifiers throughout the workspace, deduplicates matches, and stores whether a closing keyword caused the reference.
- Commit records are capped to the 20 most recent in the item response; unlinked repository history retention follows the 90-day spec assumption.
- Draft PRs/MRs are omitted from the default panel query; the UI can opt into them.
- Branch names use the item identifier plus a slug of the title. Branch and draft PR/MR actions use the connection selected by the project link.
- No unresolved technical-context clarifications remain for Phase 1 design.
