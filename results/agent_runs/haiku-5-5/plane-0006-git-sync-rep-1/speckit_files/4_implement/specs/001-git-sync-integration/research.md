# Research: Git Sync — GitHub & GitLab Development Integration

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each entry follows Decision / Rationale / Alternatives considered. Findings come from reading the repository at the commit this plan was written against.

## R1 — Where the existing GitHub integration lives

**Finding**: Legacy GitHub support is modelled in `apps/api/plane/db/models/integration/github.py` (`GithubRepository`, `GithubRepositorySync`, `GithubIssueSync`, `GithubCommentSync`) and `apps/api/plane/db/models/integration/base.py` (`Integration`, `WorkspaceIntegration` with `actor` bot user and `api_token`). The web side is `apps/web/services/integrations/github.service.ts`, `apps/web/components/integration/github/select-repository.tsx`, and the settings route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`. GitLab exists only for OAuth sign-in (`plane/authentication/provider/oauth/gitlab.py`), not for repository integration.

**Decision**: Keep the legacy tables read-only and migrate their rows into the new Git Sync tables (D2). Reuse `WorkspaceIntegration`'s bot-user pattern for the Git Sync bot.

**Rationale**: The spec needs no data loss and a resumable migration (FR-047). Keeping legacy tables until 1.17 keeps the rollback path open.

**Alternatives considered**: (a) Alter the `GithubRepository*` tables in place. Rejected: they are GitHub-specific (`repository_id` BigInteger, `owner`) and cannot hold GitLab project IDs or host-scoped identity. (b) Drop them immediately. Rejected: violates SC-008 and the 1.17 retirement assumption.

## R2 — Credential storage

**Finding**: `apps/api/plane/license/utils/encryption.py` provides `encrypt_data` / `decrypt_data` using Fernet with a key derived via PBKDF2 from `settings.SECRET_KEY`. It is already used for instance configuration secrets (`plane/license/utils/instance_value.py`, `plane/license/models/instance.py`).

**Decision**: Reuse these helpers for all connection credentials (tokens, GitHub App private key, webhook secrets, OAuth client secret, refresh tokens) (D3). Store encrypted values in `JSONField`/`TextField` on `Connection` and never serialize them; serializers expose `credential_set: bool` only.

**Rationale**: One mechanism across the codebase, already reviewed, no new dependency.

**Alternatives considered**: A dedicated KMS or per-row data keys. Rejected for v1 as heavier than the spec needs; noted as a follow-up. Plain storage: rejected by FR-010.

**Risk**: Rotating `SECRET_KEY` breaks decryption. Mitigation: `decrypt_data` already returns `""` on failure, so connections surface as "credential missing, re-enter" rather than crashing; document in quickstart.

## R3 — Inbound webhook authentication

**Finding**: No provider webhook receiver exists in `apps/api`. The repo has outbound webhook signing in `plane/bgtasks/webhook_task.py` (HMAC with `hmac`/`hashlib`), which is a usable pattern but for outbound.

**Decision**: GitHub deliveries are verified with `X-Hub-Signature-256` (HMAC-SHA256 over the raw body with the App's webhook secret) and de-duplicated by `X-GitHub-Delivery`. GitLab deliveries are verified by comparing `X-Gitlab-Token` to the connection's stored secret with `hmac.compare_digest`, and de-duplicated by `X-Gitlab-Event-UUID` (falling back to a hash of body + event + timestamp when absent). Both endpoints read the raw body before DRF parsing (`request.body`) so signatures are computed over the exact bytes.

**Rationale**: These are the providers' documented mechanisms. Reading the raw body is required for HMAC verification.

**Alternatives considered**: Accept deliveries first and verify in a worker. Rejected by FR-006 ("rejected when authenticity cannot be verified") and to keep unauthenticated payloads out of storage.

## R4 — Asynchronous processing and the 30-second budget

**Finding**: Celery with RabbitMQ is configured in `apps/api/plane/celery.py` and `plane/settings/common.py`; tasks use `@shared_task` (`plane/bgtasks/webhook_task.py`). Issue activity is already written asynchronously via `plane/bgtasks/issue_activities_task.py`.

**Decision**: Verify → persist `GitSyncDelivery` → `transaction.on_commit(enqueue)` → respond 202. The worker processes deliveries in order per connection where ordering matters (PR events) by using a per-(repository, pull-request) lock in Redis; unordered events are handled by the completed-group guard (FR-025). Nightly retry sweep re-enqueues `pending` deliveries older than N minutes.

**Rationale**: Meets FR-037 (store before processing, quick ack) and SC-002 (30 s). The on_commit hook prevents enqueuing before the delivery row is visible to the worker.

**Alternatives considered**: Synchronous processing in the request. Rejected: provider timeouts and self-managed latency. A separate queue service. Rejected: unnecessary new infrastructure.

## R5 — Outbound HTTP client, CA bundles, retries, rate limits

**Finding**: `requests` is already used across the API (`plane/app/views/external/base.py`, `plane/bgtasks/webhook_task.py`). There is no shared rate limiter for provider calls. Redis is configured in `plane/settings/redis.py` (`get_redis_connection`).

**Decision**: One `requests.Session` factory in `plane/git_sync/http.py`: per-connection `verify=<CA bundle path>` written from the stored bundle to a temp file (or `certifi` + added bundle), explicit connect/read timeouts, `allow_redirects=True` (FR-041), and automatic pagination capped at 5,000 items (FR-040). Retries: exponential backoff on 5xx and connection errors; on 429 or secondary-rate-limit responses, sleep for `Retry-After` / `RateLimit-Reset` (FR-039). Per-connection token bucket in Redis, 50 calls/s (D7).

**Rationale**: `requests` already supports per-call CA bundles and redirects. Redis is shared across Celery workers, so the cap holds across the fleet.

**Alternatives considered**: `httpx` or PyGithub/python-gitlab. Rejected: new dependency for little gain; the provider surface needed is small (about 15 endpoints). Using the provider SDKs would also make timeouts, redirects and CA handling harder to control.

## R6 — Self-managed host connectivity and the "Test connection" panel

**Finding**: Nothing in the repo tests arbitrary host addresses today. The admin-facing error categories must distinguish wrong token, SSO interstitial, proxy error page, and wrong path (FR-004).

**Decision**: `Test connection` runs a fixed set of provider checks (authenticated user/app info, repository list first page, webhook capability where applicable). Each check records HTTP status, elapsed ms, first 2 KB of body, and a category from a classifier: `401/403 → auth`, `HTML with login/SSO markers or redirect to a sign-in path → sso_interstitial`, `502/503/504 or proxy-branded HTML → proxy_error`, `404 on API base path with JSON-missing → wrong_path`, otherwise `unexpected`. Response body is redacted before display (credentials masked).

**Rationale**: Gives admins actionable categories without retaining payloads.

**Alternatives considered**: Show raw status only. Rejected by FR-004 and Acceptance Scenario 2.

## R7 — Identifier resolution across the workspace

**Finding**: Work-item identifiers are `Project.identifier` (max 12 chars, uppercased on save; `plane/db/models/project.py:196`) plus `Issue.sequence_id` (`plane/db/models/issue.py:156`). The `Issue` model has `archived_at` and soft-deletion via `SoftDeletionManager`.

**Decision**: Parse with regex `(?<![A-Za-z0-9_/#.-])([A-Za-z][A-Za-z0-9]{0,11})-(\d+)(?![A-Za-z0-9_-])` on plain text, after removing fenced and inline code and URLs (D11). Resolve via `Issue.objects.filter(workspace=ws, project__identifier__iexact=X, sequence_id=N, archived_at__isnull=True)` (soft-deleted excluded by the default manager). One query per batch of distinct identifiers.

**Rationale**: Matches spec Reference rules (plain text only; code blocks and URLs ignored; unmatched ignored; workspace-wide, FR-017). Identifiers already uppercased and unique per workspace.

**Alternatives considered**: Resolve only within linked projects. Rejected: violates FR-017 and SC-003.

**Note**: Branch names use hyphens and lower case (`web-123-fix`); matching is case-insensitive, and the regex must be applied to branch names with the hyphen-number form. The identifier pattern is therefore applied with `re.IGNORECASE`.

## R8 — Attribution

**Finding**: `plane/db/models/user.py` has `is_bot` and `User.email`. Workspace membership is `WorkspaceMember`. Personal provider accounts are new (no existing link table; `SocialLoginConnection` in `plane/db/models/social_connection.py` is for sign-in and is not reused, to avoid coupling sign-in to Git attribution).

**Decision**: Attribution order exactly as FR-023: (1) `PersonalConnection` whose provider account id matches the event actor; (2) a single `WorkspaceMember` whose `User.email` equals the commit author email (commits/pushes) or the provider account's public email (PR events), with ambiguity (more than one match) falling through; (3) the workspace's Git Sync bot user.

**Rationale**: Deterministic, spec-aligned, and avoids guessing (Edge Case: multiple matches).

**Alternatives considered**: Reuse `SocialLoginConnection`. Rejected for the coupling reason above.

## R9 — Idempotency and no backwards moves

**Finding**: Issue state changes are written through the existing issue service/activity path (`plane/bgtasks/issue_activities_task.py`, `track_state`). `State.group` (`plane/db/models/state.py:14`) defines `StateGroup` values including completed-type groups.

**Decision**: Automation computes the target state; it is skipped when the current state's group is `completed` (FR-025), when the target equals the current state, or when the `(issue, source_key)` automation record already exists (unique constraint `AutomationApplication`). Activity is written with a `git_sync` origin marker (FR-027).

**Rationale**: Unique constraint gives idempotency under redelivery and concurrency; the group guard prevents out-of-order regressions.

**Alternatives considered**: Rely only on `Delivery` de-dup. Rejected: a re-delivery under a different delivery id (manual replay, GitLab re-sends) would still double-apply.

## R10 — Summary comment

**Finding**: No existing PR comment integration. Provider comment APIs: GitHub `POST/PATCH /repos/{o}/{r}/issues/{n}/comments`; GitLab `POST/PUT /projects/{id}/merge_requests/{iid}/notes/{note_id}`.

**Decision**: Store `SummaryCommentRecord` with provider comment id and a SHA-256 fingerprint of the last rendered body. Rendering in `plane/git_sync/summary.py`; a Redis debounce key per PR with a 5 s window coalesces edits (D8); unchanged fingerprint → no call. Written with the link's connection (FR-031). More than 10 items → `<details>` collapsed block (GitHub and GitLab both render it).

**Alternatives considered**: Post a new comment per change. Rejected by FR-028 and SC-006.

## R11 — Feature flag and self-managed default

**Finding**: No feature-flag system exists (grep for `feature_flag`, `FeatureFlag`, `posthog` in `apps/api` returned no matches). Instance configuration variables exist (`plane/utils/instance_config_variables/core.py`, `plane/license/utils/instance_value.py`).

**Decision**: `GitSyncWorkspaceSettings.enabled` per workspace (D4). Self-managed default comes from an instance configuration variable `GIT_SYNC_ENABLED_BY_DEFAULT` read with `get_configuration_value`, defaulting to true for self-managed and false for Cloud beta.

**Alternatives considered**: Introduce a general flag framework. Rejected: out of scope; one flag does not justify it.

## R12 — Frontend placement and conventions

**Finding**: Settings live under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/` and profile under `apps/web/app/(all)/settings/profile/`. Stores are in `apps/web/store/` and registered in `root.store.ts`. Services extend `APIService` (`apps/web/services/api.service.ts`). `apps/web` has no vitest script (checked `apps/web/package.json`); `packages/services`, `packages/editor`, `packages/blocks` each run `vitest run`.

**Decision**: New pages, components, services, and stores as listed in plan.md. Add `vitest` to `apps/web` with a config mirroring `packages/services` (D9). Use `@makeplane/propel` for tables, dialogs, buttons, and inputs; add Plane-specific composites to `@plane/blocks` only if reused across apps.

**Alternatives considered**: Put the whole feature in `packages/blocks`. Rejected: the feature is web-only and `@plane/blocks` is for reusable composites.

## R13 — Retention

**Finding**: Celery beat schedule is defined in `plane/settings/common.py` (`CELERY_BEAT_SCHEDULE`). The repo has cleanup tasks (`plane/bgtasks/cleanup_task.py`) using this scheduling pattern.

**Decision**: A daily `git_sync_retention` task removes `GitSyncLogEntry` and `GitSyncDelivery` rows older than 30 days (FR-045) and unreferenced `GitCommit` rows older than 90 days (Assumption Q4). Referenced commits are kept while the referencing item exists (`ON DELETE CASCADE` from the reference).

## Open items resolved

| Item | Resolution |
|---|---|
| Testing framework (backend) | pytest with markers `unit`/`contract` (`apps/api/pytest.ini`) |
| Testing framework (frontend) | Add vitest to `apps/web` (R12, D9) |
| Target platform | Linux containers, self-managed and Cloud |
| Credential encryption mechanism | Existing Fernet helper (R2) |
| Constitution | Unfilled template; AGENTS.md conventions used as gates (plan.md) |
