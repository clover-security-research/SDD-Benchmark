# Research: Git Sync — GitHub & GitLab Development Integration

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No clarification questions were asked: nobody was available to answer them. Each decision below was taken in place of a clarification and is recorded here so it can be changed later. Repository facts were checked by reading the code in this checkout.

## Repository facts that constrain the design

- Backend: Django 5.2 + DRF in `apps/api/plane`, Celery 5.5 tasks (`@shared_task`, e.g. `plane/bgtasks/webhook_task.py`), Redis via django-redis, PostgreSQL. Models inherit `BaseModel` (UUID id, audit fields, soft delete) or `ProjectBaseModel` (adds `project` and `workspace`).
- Legacy GitHub integration exists: `plane/db/models/integration/github.py` defines `GithubRepository`, `GithubRepositorySync` (holds plaintext JSON `credentials`, a bot `actor`, and a `workspace_integration`), `GithubIssueSync` and `GithubCommentSync`. The legacy GitHub *sync* task code is not present in this checkout, so the migration reads these tables only.
- Encryption helper: `plane/license/utils/encryption.py` provides `encrypt_data` / `decrypt_data` with Fernet, keyed by a key derived from `settings.SECRET_KEY`. It is used for instance configuration values.
- Work item identifiers: `Project.identifier` (max 12 chars, uppercased on save, unique per workspace among non-deleted projects) and `Issue.sequence_id`. A `ProjectIdentifier` model exists too.
- Feature flags: no general workspace feature-flag system was found in the API (`grep` for feature flags, flagsmith and posthog returned nothing). Boolean `is_*_enabled` columns on models are the existing pattern.
- Roles: `ROLE` enum in `plane/db/models/project.py` (ADMIN=20, MEMBER, GUEST=5); workspace roles on `WorkspaceMember`.
- Public API: mounted at `api/v1/` (`plane/urls.py`), with modules under `plane/api/urls/` and `plane/api/views/`.
- Web: `apps/web` (React Router, MobX stores under `store/`, API clients under `services/`). Workspace integrations page exists at `app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`, with `services/integrations/github.service.ts` and `components/integration/github/select-repository.tsx`.
- Existing SSRF handling: `requests` is pinned to >= 2.32 for a TLS-context adapter used by outbound webhook delivery (`pyproject.toml`), which is relevant to the private-network requirement (see R4).
- Existing outbound webhook delivery and link unfurling use `requests` directly.

## R1. Where the feature lives in the backend

- **Decision**: One Django app package `plane.git_sync` with its own models (re-exported through `plane/db/models/__init__.py`), services, provider adapters, Celery tasks and webhook views; thin DRF endpoints under `plane/app/views/git_sync/` and `plane/api/views/git_sync.py`.
- **Rationale**: The feature needs a clean seam between provider adapters (faked in tests) and the domain services. An app package keeps those boundaries explicit and avoids spreading one feature across `db/models`, `app/views`, `bgtasks` and `api`.
- **Alternatives considered**: (a) Everything in `plane/db/models/integration` and `plane/app/views/integration` like the legacy code. Rejected: the adapters and the outbound client would have no natural home and tests would be harder. (b) A separate microservice. Rejected: it would add infrastructure, which FR-002 and the private-network goal argue against, and it would duplicate auth and permission code.

## R2. Inbound webhooks: verification, de-duplication, acknowledgment

- **Decision**: One endpoint for GitHub.com (single shared GitHub App address) and one per GitHub Enterprise Server or self-managed GitLab connection, each keyed by the connection id. The handler verifies the provider signature (GitHub `X-Hub-Signature-256` HMAC-SHA256 with the connection or App secret; GitLab `X-Gitlab-Token` compared in constant time) before any database write. A verified delivery is stored in `GitSyncInboundDelivery` with a unique `(connection, provider_delivery_id)` constraint and returns HTTP 202 immediately; processing runs in `process_delivery` Celery task. Unverifiable events are recorded as `rejected` in the sync log and change nothing else.
- **Rationale**: FR-041 requires verification before change; FR-042 requires storage and de-duplication by delivery id; FR-044 requires acknowledgment before processing so the provider does not time out. The unique constraint makes duplicate deliveries safe even under concurrency.
- **Alternatives considered**: Processing inline in the request. Rejected: violates FR-044 and risks timeouts on large PR bodies. Using Django signals only. Rejected: they run in the request path too.
- **Note**: GitLab does not sign payloads; it sends a shared token. Its verification is therefore weaker and is documented in the contract. The token is the per-connection webhook secret, never shown after creation.

## R3. Outbound provider client: rate limit, retry, pagination, redirects, log capture

- **Decision**: A single client wrapper around `requests` in `plane.git_sync.http.client`. It enforces a per-connection token bucket in Redis at 50 calls per second (FR-045), retries HTTP 429 and 5xx with exponential backoff, and honours `Retry-After` or the provider's reset header. It follows redirects (up to 5) and pagination (GitHub `Link` headers, GitLab `X-Next-Page` / `Link`) until no next page or 5,000 items have been read (FR-046). Every call writes a `GitSyncLogEntry` containing method, URL, redacted request headers, response status, redacted response headers, duration and the first 2 KB of the body (FR-047, FR-049).
- **Rationale**: Centralising these behaviours means adapters stay simple and every outbound call is logged and limited the same way.
- **Alternatives considered**: Celery `autoretry` per task. Rejected: retry rules differ per call type and must honour provider-supplied waits. A third-party client library. Rejected: it adds a dependency for a small amount of logic, and both providers are plain REST.

## R4. Private-network hosts without infrastructure change (FR-002) and SSRF

- **Decision**: The admin-entered base address is used exactly as entered, including `http`, IP addresses and ports (FR-002). Connections to private addresses are allowed only for workspace admins creating or editing a connection, only for the connection's own base address, and only while the connection is in use. The outbound client does not follow redirects to a different host than the base address unless the provider host is the same registered base. Requests are logged in the sync log. Calls to cloud metadata link-local addresses (169.254.0.0/16) are blocked for every connection.
- **Rationale**: The requirement explicitly allows private networks, so blanket SSRF blocking would defeat FR-002. The residual risk is limited by admin-only creation, the per-connection scope, and the metadata-address block. The existing `requests` TLS adapter is reused for the optional CA bundle (FR-003).
- **Alternatives considered**: Global allowlist configured by the instance admin. Rejected: FR-060 says no instance setting is required to add a self-managed connection. Full SSRF block. Rejected: contradicts FR-002.
- **Security review flag**: This is the most sensitive decision. It should be reviewed with `security-review` before release.

## R5. Credentials and secrets at rest (FR-007)

- **Decision**: A `GitSyncEncryptedField` (`plane/git_sync/crypto.py`) wraps the existing Fernet helper from `plane/license/utils/encryption.py`. Credentials (access token, refresh token, App private key), webhook secrets and the CA bundle are stored encrypted. Serializers expose only `*_configured` booleans. Replacement is a separate write (FR-007).
- **Rationale**: Reuses the instance's existing encryption convention and avoids a new key-management system.
- **Alternatives considered**: Plaintext JSON as in the legacy `GithubRepositorySync.credentials`. Rejected: fails FR-007 and SC-003. A dedicated `GIT_SYNC_ENCRYPTION_KEY` setting. Rejected for v1 to keep self-managed setup unchanged (FR-060); noted as a follow-up.
- **Risk**: The key is derived from `SECRET_KEY`. Rotating `SECRET_KEY` makes stored credentials unreadable, so the connection must be re-authorized. This is documented in quickstart and must be called out in release notes.

## R6. Identity mapping and actor credit (FR-030 to FR-032)

- **Decision**: For each Git activity, in order: (1) a member whose personal connection (`GitSyncConnection` with `owner` set) matches the provider account id; (2) the single workspace member whose Plane email equals the commit author email (commits and pushes) or the provider's public email (PR events); a provider account with no public email is never matched by email; (3) otherwise the workspace's Git Sync bot user. More than one email match yields no match.
- **Rationale**: Matches the spec order and avoids guessing on ambiguous matches.
- **Bot user**: Created on the first connection in a workspace and added as project admin to each project with a linked repository (spec assumption), so it can apply any state mapping. Reuses the bot-user pattern of `WorkspaceIntegration.actor`.

## R7. Identifier recognition and resolution (FR-016 to FR-018)

- **Decision**: Regex `(?i)\b([A-Z][A-Z0-9]{0,11})-(\d+)\b` over branch name (with `/`, `_` and `-` boundaries), PR/MR title and description, and commit message. Candidates are resolved against `Project.identifier` across the whole workspace (non-deleted projects), then `Issue.sequence_id`. Unmatched candidates are dropped silently (only recorded in the sync log at debug detail).
- **Rationale**: Matches the stated form and the Plane identifier format; the workspace-wide lookup satisfies FR-017.
- **Edge**: Branch names are lowercased by convention (`web-123-fix-login-redirect`), so matching is case-insensitive. Overlap with other hyphenated words (for example `utf-8`) is resolved by the existence check against real projects.

## R8. Closing keywords and state automation (FR-023 to FR-029)

- **Decision**: Closing keywords (`close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves`, `resolved`) followed by an identifier in a PR title or description apply on merge; the same keyword in a default-branch commit message applies on push. Each project's mappings (`GitSyncRepositoryLink.state_mappings`) apply to that project's items only. A state in the Completed group (`State.group == "completed"`) is never moved out. Each applied change is keyed by `(link, provider event key, work item, target state)` and skipped if already recorded in `GitSyncWorkItemReference` or the activity log (FR-026).
- **Rationale**: Idempotency is derived from the stored reference rather than from timing, so replays and retries are safe (SC-006).
- **Alternatives considered**: Applying a state change without recording it. Rejected: it cannot prove idempotency.
- **Default for closed-without-merge**: No change (spec open question 1 decision).

## R9. Summary comment (FR-033 to FR-037)

- **Decision**: One comment per PR, identified by a hidden HTML marker in the body and stored id in `GitSyncPullRequestSummaryComment`. Edits are debounced per PR: at most one edit every 5 seconds, coalesced by a Celery task with a Redis lock. Items over 10 are wrapped in `<details>`. The comment is created and edited through the repository link's connection (FR-036). The workspace switch `summary_comment_enabled` (default on) disables it (FR-037).
- **Rationale**: The marker lets the comment be found again after a restart, so duplicates are avoided even if the stored id is lost.
- **Alternatives considered**: Editing on every webhook without debounce. Rejected: rate limits and the 5-second rule.

## R10. Development panel visibility (FR-021, FR-055)

- **Decision**: Visibility is computed with the same permission check that gates viewing the work item, reusing the existing guest rule in the work item permission code. Guests never see Git Sync settings (FR-055). Draft PRs are shown labelled, and a per-project `hide_draft_pull_requests` flag hides them (FR-020).
- **Rationale**: Reusing the existing check keeps the rule in one place.

## R11. Legacy GitHub migration (FR-057, FR-058, SC-008)

- **Decision**: A migration service runs when an admin first opens Git Sync settings. It reads `GithubRepository` and `GithubRepositorySync` rows, creates a `GitSyncConnection` (provider github.com or GHES, from the legacy credentials, re-encrypted) and one `GitSyncRepositoryLink` per legacy link, keeping the same project and repository. Each repository is migrated in its own transaction; a failure is written to the sync log with the reason and does not stop the others (User Story 8, scenario 3). The legacy settings page shows a read-only notice until release 1.17.
- **Rationale**: Per-repository transactions give the "one failure does not block the rest" behaviour the spec requires.
- **Alternatives considered**: A data migration file. Rejected: it cannot read the credentials through the new encryption path and must run per workspace on first open, as the spec states.

## R12. Rollout flag (FR-059, FR-061)

- **Decision**: A `GitSyncWorkspaceSettings` row per workspace holds `is_enabled` (Cloud beta on by workspace; self-managed defaults to on through an instance configuration value), `summary_comment_enabled` (default on) and default state mappings for new links.
- **Rationale**: No general feature-flag system exists; a model column follows the repository's `is_*_enabled` convention.
- **Alternatives considered**: An external flag service. Rejected: none is in use in this codebase.

## R13. Retention (FR-051, open question 4)

- **Decision**: A Celery beat task deletes `GitSyncLogEntry` and `GitSyncInboundDelivery` rows older than 30 days, and commit records for repositories with no remaining project link older than 90 days. Commits referenced by a work item are kept.
- **Rationale**: Matches the spec's retention decisions; `django_celery_beat` is already installed.

## Decisions taken without clarification (summary)

| # | Question | Decision |
|---|----------|----------|
| 1 | Backend location | New app package `plane.git_sync` |
| 2 | Webhook processing | Verify, store, 202, Celery process |
| 3 | Rate limit | Redis token bucket, 50 calls/s per connection |
| 4 | Private network | Base address used as entered; admin-only; metadata addresses blocked; flagged for security review |
| 5 | Credential encryption | Existing Fernet helper via a field wrapper; SECRET_KEY rotation caveat |
| 6 | Actor matching | Personal connection → unique email → bot user |
| 7 | Identifiers | Workspace-wide, case-insensitive |
| 8 | Closed without merge | No change |
| 9 | Summary comment | One per PR, hidden marker, 5 s debounce, `<details>` above 10 items |
| 10 | Feature flag | `GitSyncWorkspaceSettings.is_enabled`, instance default for self-managed |
| 11 | Retention | 30 days (log, deliveries); 90 days (unlinked commits) |
| 12 | Legacy GitHub | Per-workspace migration on first settings open; per-repository transactions |
| 13 | Constitution | Unfilled template; repository `AGENTS.md` rules applied instead |

## Open items for the tasks phase

- Confirm the exact web route and component location for the work item Development panel and for the profile connections page.
- Confirm the permission helper used for work item visibility so that R10 reuses it rather than copying it.
- Decide during implementation whether the bot user needs a dedicated `User` flag (`is_bot`) or uses the existing bot pattern (research R6 assumes the latter).

## Resolved open items (T001)

Recorded during the tasks phase by checking the code in this checkout. Later tasks cite these paths.

- **Work item Development panel**: mount point is `apps/web/components/issues/issue-detail/main-content.tsx` (the work item detail main column). The panel component is created at `apps/web/components/issues/issue-detail/development/development-panel.tsx`.
- **Activity component (Git Sync origin rendering, T091)**: `apps/web/components/issues/issue-detail/issue-activity/` (`root.tsx`, `activity/actions/default.tsx`).
- **Profile Connections page**: the profile settings route is `apps/web/app/(all)/settings/profile/[profileTabId]`. The Connections tab is added there (`personal-connections.tsx`).
- **Legacy GitHub integration page**: there is no separate route. The GitHub card lives on the workspace integrations page (`apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`), with `apps/web/components/integration/github/select-repository.tsx` and `apps/web/services/integrations/github.service.ts`. The read-only notice (T128) goes in that GitHub integration UI.
- **Work item view permission helper**: the backend rule is `plane/app/views/issue/base.py` (the guest rule: a guest without `guest_view_all_features` on the project may see only items they created, lines ~597 to 615). Project membership is checked with `ProjectEntityPermission` in `plane/app/permissions/project.py`, and role gates use `allow_permission` in `plane/app/permissions/base.py`. The Development panel reuses this rule through `plane/git_sync/services/permissions.py`.
- **Workspace admin / project admin checks**: `ROLE` enum in `plane/app/permissions/base.py` (ADMIN=20, MEMBER=15, GUEST=5); `ProjectAdminPermission` in `plane/app/permissions/project.py`.
- **Bot user decision (T032)**: `User.is_bot` exists on the `User` model (`plane/db/models/user.py`). The bot is created with `is_bot=True` as in `plane/bgtasks/workspace_seed_task.py`.
