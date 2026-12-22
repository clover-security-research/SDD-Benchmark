# Research: Git Sync — GitHub & GitLab Development Integration

**Feature**: `001-git-sync-integration` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the plan's Technical Context. No one was available to answer questions, so each item records the decision taken, why, and what else was considered. Codebase facts cited here were checked in this checkout.

---

## R1. Where the backend code lives

- **Decision**: Models go in a new module `apps/api/plane/db/models/git_sync.py` (exported from `plane/db/models/__init__.py`, migrations in the `db` app). Domain logic goes in a new package `apps/api/plane/git_sync/` (provider clients, reference parser, ingestion, automation, summary comment, redaction, destination policy). App-API views go in `apps/api/plane/app/views/git_sync/`, URLs in `apps/api/plane/app/urls/git_sync.py`. Public API views in `apps/api/plane/api/views/git_sync.py` and `apps/api/plane/api/urls/git_sync.py`. Inbound webhook receivers in `apps/api/plane/git_sync/webhooks/` mounted under `/api/git-sync/webhooks/` from `plane/urls.py`. Celery tasks in `apps/api/plane/bgtasks/git_sync_*.py`.
- **Rationale**: Every model in the repo lives in `plane.db` and `migrations_lockfile.txt` tracks only `db` and `license`; adding a new Django app would add a new lockfile line and a new migration graph for no benefit. Keeping provider/business logic in its own package (rather than in `app/views`) lets the app API, public API, webhooks and Celery tasks share it and lets unit tests target it without HTTP.
- **Alternatives considered**: A new Django app `plane.git_sync` with its own models (rejected: departs from the single-`db`-app convention and complicates FKs to `db.Issue`/`db.Project`); putting logic directly in views (rejected: shared by four entry points).

## R2. Outbound request safety (FR-006, edge case "Destination safety")

- **Decision**: All provider HTTP goes through one `GitProviderHttpClient` in `plane/git_sync/http.py` built on the existing `plane.utils.url_security` primitives (`_fetch_validated_hop` / `pinned_fetch`), which already resolve once, validate, and pin the socket to the validated IP (DNS-rebinding safe), disable ambient proxies and never auto-follow redirects. Three small, backwards-compatible extensions to `url_security.py`:
  1. a `verify` parameter (default `True`) so a per-connection CA bundle can be passed (today `verify=True` is hard-coded in `_request_to_ip`);
  2. a `same_host_only=True` option on `pinned_fetch_following_redirects` that stops (returns the 3xx as-is, logged) when `Location` resolves to a different scheme+host+port;
  3. a `blocked_ips` parameter: a list of networks that are refused **even if** they fall inside `allowed_ips` (used for Plane-internal service addresses).
- **Policy inputs** (`plane/git_sync/destination_policy.py`):
  - Always blocked: everything `plane.utils.ip_address.is_blocked_ip` blocks that is loopback, link-local (incl. 169.254.169.254 / fd00:ec2::254), unspecified, multicast, reserved, CGNAT, transition prefixes.
  - Plane-internal addresses: resolved at call time from hosts in `DATABASE_URL`, `REDIS_URL`, `AMQP_URL`/RabbitMQ settings, `AWS_S3_ENDPOINT_URL`, `LIVE_BASE_URL`/`API_BASE_URL` (internal hostnames such as `plane-db`, `plane-redis`, `plane-mq`, `plane-minio`, `api`, `live`, `web`, `admin`, `space`, `proxy`) — passed as `blocked_ips` and the hostnames refused by name.
  - Private ranges (RFC 1918, ULA `fc00::/7`): allowed only when listed in the instance setting `GIT_SYNC_ALLOWED_PRIVATE_NETWORKS` (CIDRs) or `GIT_SYNC_ALLOWED_PRIVATE_HOSTS` (hostnames; still pinned). Passed as `allowed_ips` / host allowance.
  - Plane Cloud: when the existing `settings.IS_SELF_MANAGED` (`plane/settings/common.py`) is `False`, the private allow-lists are ignored and the god-mode fields are hidden.
- **Rationale**: Reuses the hardened, already-tested (see `tests/unit/bg_tasks/test_ssrf_advisories.py`, `test_url_security.py`) pinning client instead of a second implementation; the three extensions are the minimum the spec requires (CA bundle, same-host redirects, "internal always wins").
- **Alternatives considered**: Reusing `WEBHOOK_ALLOWED_IPS` env vars (rejected: the spec requires an in-product god-mode setting, not a host change — SC-001); validating with `validate_url` then calling `requests` (rejected: TOCTOU/DNS rebinding); an egress proxy (rejected: deployment change).

## R3. Per-connection CA bundle

- **Decision**: The CA bundle (PEM, ≤ 256 KB, parsed and validated with `cryptography.x509.load_pem_x509_certificates` on upload) is stored in the connection row (not a secret, not encrypted). At call time it is written to a `tempfile.NamedTemporaryFile` and passed as `verify=<path>` together with `certifi.where()` content concatenated, so public CAs still work. The file is deleted after the request. TLS verification is never disabled.
- **Rationale**: `requests` accepts a path for `verify`; building an `SSLContext` per call would need a custom adapter path that conflicts with `PinnedIPAdapter`'s pool keying. Temp files are per-call, so there is no global trust store change (FR-003 "trusted for that connection only").
- **Alternatives considered**: Global `REQUESTS_CA_BUNDLE` (rejected: affects every connection and is a host change); `verify=False` option (rejected: insecure).

## R4. Credential storage (FR-004, SC-005)

- **Decision**: Use the existing `plane.license.utils.encryption.encrypt_data`/`decrypt_data` (Fernet, key derived from `SECRET_KEY`) for: GitLab tokens, GHES app private keys, OAuth access/refresh tokens, webhook secrets, and instance secrets (`is_encrypted=True` in `InstanceConfiguration`). Encrypted values live in `TextField`s whose names end in `_encrypted`; serializers never include them and expose `has_<field>` booleans. A wrapper `plane/git_sync/secrets.py` raises (instead of returning `""` like `decrypt_data`) when decryption fails so a broken credential maps to status *Needs re-authorization* rather than a silent empty token. Webhook secrets are generated with `secrets.token_urlsafe(32)` and returned only in the create/rotate response body.
- **Rationale**: Spec dependency list explicitly says "existing encryption helper for secrets"; `InstanceConfiguration` already uses it.
- **Alternatives considered**: A new KMS/envelope scheme (out of scope; would need deployment changes); hashing webhook secrets (rejected: GitLab compares the secret token in plaintext and GHES HMAC needs the raw secret).

## R5. Provider authentication specifics

- **Decision**:
  - **github.com**: Plane GitHub App (instance settings `GIT_SYNC_GITHUB_APP_ID`, `GIT_SYNC_GITHUB_APP_SLUG`, `GIT_SYNC_GITHUB_APP_PRIVATE_KEY` [encrypted], `GIT_SYNC_GITHUB_APP_WEBHOOK_SECRET` [encrypted], `GIT_SYNC_GITHUB_OAUTH_CLIENT_ID/SECRET`). Connection created via the App installation redirect (`setup_url` with `installation_id` + signed `state`); installation access tokens minted on demand from an RS256 JWT (`PyJWT` + `cryptography`, both already dependencies) and cached in Redis until 5 min before expiry.
  - **GHES**: same flow but the App ID / private key / webhook secret are entered per connection; API base `<base>/api/v3`.
  - **GitLab**: group or personal access token in `PRIVATE-TOKEN` header; API base `<base>/api/v4`. Webhook registered via `POST /groups/:id/hooks` when the token has `api` scope and Owner/Maintainer; otherwise the UI shows the address + secret for manual setup.
  - **Personal OAuth**: GitHub OAuth app (github.com / GHES App user-to-server) and GitLab OAuth application (instance settings `GIT_SYNC_GITLAB_OAUTH_CLIENT_ID/SECRET`, plus per-connection for self-managed GitLab is out of scope for v1 → personal GitLab only for gitlab.com and for self-managed hosts that have a workspace connection with an admin-entered OAuth app — see R14).
- **Rationale**: Matches FR-001/FR-009; no new dependencies.
- **Alternatives considered**: `PyGithub`/`python-gitlab` SDKs (rejected: they use their own `requests` sessions and would bypass the pinned client; adds dependencies).

## R6. Webhook ingestion & authentication (FR-017–FR-019)

- **Decision**: Three DRF `APIView`s with `authentication_classes = []`, `permission_classes = [AllowAny]`, and a dedicated throttle:
  - `POST /api/git-sync/webhooks/github/` (github.com App, shared) — HMAC-SHA256 over raw body with the App webhook secret, `X-Hub-Signature-256`; installation resolved from `installation.id`.
  - `POST /api/git-sync/webhooks/github-enterprise/<connection_uuid>/` — HMAC-SHA256 with the connection's secret.
  - `POST /api/git-sync/webhooks/gitlab/<connection_uuid>/` — `X-Gitlab-Token` compared to the connection's secret.
  All comparisons use `hmac.compare_digest`. Unknown connection, disabled connection, bad signature → identical `401 {"error": "invalid_signature"}` with the same code path cost (a dummy HMAC is computed for unknown connections). Body size cap 5 MB enforced by reading `request.META["CONTENT_LENGTH"]` and a bounded `request.read()` → `413` (logged without body). Accepted deliveries are written as `GitEventDelivery` (unique on `(connection_or_installation, provider_delivery_id)`) and a Celery task `process_git_delivery` is enqueued; the view returns `202` in well under 1 s.
- **Scoping**: The processing task only loads `RepositoryLink`s where `link.workspace_id == delivery.workspace_id`, `link.repository.host == connection.host`, `link.repository.provider_repository_id == payload repository id`, and for github.com additionally `repository.provider_repository_id ∈ installation.repository_ids` (refreshed on `installation_repositories` events). Payload-claimed repository names/paths are never used for lookup.
- **Rationale**: Directly encodes FR-017 a/b and the "forged events for another tenant" edge case; per-connection dedup encodes "cross-connection delivery-id collisions".
- **Alternatives considered**: One URL for all providers with provider sniffing (rejected: needs to resolve connection before auth); processing synchronously (rejected: FR-018 1-second ack).

## R7. Asynchronous processing, ordering, rate limits (FR-018, FR-049, SC-002)

- **Decision**: Celery (existing broker) tasks: `process_git_delivery`, `apply_git_automation`, `render_pr_summary_comment` (debounced), `git_provider_action` (create branch / draft PR), `register_provider_webhook`, `migrate_legacy_github`, plus beat jobs `purge_git_sync_logs` (daily, 30 d), `purge_unlinked_git_commits` (daily, 90 d), `refresh_git_ci_status` (none — CI status comes from `check_suite`/`status`/`pipeline` events). Per-connection rate limit 50 req/s implemented with a Redis token bucket keyed `git_sync:rl:<connection_id>` in the HTTP client; `429`/`403 secondary rate limit`/`5xx` retried with exponential back-off honoring `Retry-After` / `X-RateLimit-Reset` / `RateLimit-Reset` (max 5 attempts) via Celery `self.retry(countdown=…)`. Every attempt writes a `GitSyncLogEntry`.
- **Summary comment debounce**: a Redis key `git_sync:pr_summary:<workspace>:<pr_id>` set with 5 s TTL; the first change schedules `render_pr_summary_comment` with `countdown=5`, later changes within the window are coalesced. Rendered body SHA-256 compared to `PullRequestSummaryComment.content_hash` → skip if equal.
- **Rationale**: Same stack as `webhook_task.py` and `issue_activities_task.py`; meets p50 5 s / p95 30 s.
- **Alternatives considered**: Django-Q/RQ (not in the stack); Postgres advisory locks for rate limiting (higher DB load).

## R8. Reference parsing (FR-021, FR-022, FR-028)

- **Decision**: Pure function module `plane/git_sync/references.py`:
  - Identifier regex: `(?<![A-Za-z0-9])([A-Za-z][A-Za-z0-9]{0,11})-([0-9]{1,9})(?![A-Za-z0-9])`, case-insensitive; project identifiers in Plane are upper-case alphanumerics up to 12 chars. Matches inside URLs are excluded by first removing URL spans (`https?://\S+`) from the text before scanning. Branch names are scanned with `/`, `_`, `.` treated as delimiters.
  - Closing keywords: `\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\b[:\s]+` followed by an identifier (also comma/“and”-separated lists after one keyword).
  - First 50 distinct identifiers kept (order of appearance); overflow count returned for logging.
  - Resolution: one query per object: `Issue.issue_objects` (the existing `IssueManager` already excludes soft-deleted, archived, archived-project, draft and triage-state items) additionally excluding items whose `IntakeIssue` is still pending/snoozed/declined (`issue_intake__status__in=[-2, -1, 0, 2]` → only accepted or non-intake items), filtered by `workspace_id=link.workspace_id`, `project__identifier__in`, `sequence_id__in`, then exact pair match in Python. Projects with `deleted_at` are excluded by the soft-delete manager.
- **Rationale**: Deterministic, unit-testable, and uses the existing `issue_objects` manager that already encodes archived/draft/intake exclusions.
- **Alternatives considered**: Postgres full-text search (overkill); resolving lazily in the UI (breaks automation).

## R9. Development panel visibility (FR-024)

- **Decision**: Panel endpoints are nested under the work item (`/workspaces/<slug>/projects/<pid>/work-items/<iid>/development/`) and reuse `allow_permission([ROLE.ADMIN, ROLE.MEMBER, ROLE.GUEST], level="PROJECT")` plus the same restricted-guest predicate used in `app/views/issue/base.py` (guest + `project.guest_view_all_features == False` → only items with `created_by == request.user`). The check is factored into `plane/git_sync/permissions.py::can_view_work_item(user, issue)` and also used by the public API view. Non-visible item → `404` (not `403`) to avoid confirming existence.
- **Rationale**: Exactly the existing rule; one helper used by both APIs.

## R10. Attribution & the Git Sync bot (FR-031, FR-032, FR-034)

- **Decision**:
  - `GitProviderIdentity` cache per `(host, provider_account_id)` storing login and the provider-reported **verified public** emails (GitHub: `GET /users/{login}` public `email` is only returned when the user marked it public and GitHub only shows verified emails there; GitLab: `GET /users/:id` `public_email`, which GitLab requires to be a verified address). TTL 24 h.
  - Resolution order: personal connection owner for `(host, provider_account_id)` in the workspace → active `WorkspaceMember` whose `user.email` (case-insensitive) equals a cached verified public email → bot. Commit `author.email`/`committer.email` are never consulted.
  - Actor must be an active `ProjectMember` with role ≥ MEMBER in the item's project (guests cannot edit); else the bot.
  - Bot: a `User` with `is_bot=True`, `bot_type="GIT_SYNC"`, unusable password, `is_active=True`, `email=git-sync-bot+<workspace_id>@plane.internal` (non-routable), created on first connection. Excluded from assignee/mention/member pickers and seat counts by the existing `is_bot` filters (verified: `User.is_bot` exists; the user post-save signal skips bots); login is already refused for `is_bot` users in `authentication/adapter/base.py` (BOT_USER_LOGIN_FORBIDDEN); API-token creation gets an explicit `is_bot` refusal if one is missing. Added as `ProjectMember(role=15)` when a project gets its first active link, removed when the last is removed.
- **Rationale**: SC-004 (≥85% named attribution without personal connections) relies on verified public emails; spec forbids commit-email attribution.
- **Alternatives considered**: Using commit emails (forbidden by FR-031); bot as Admin (spec decided Member).

## R11. Activity origin "Git Sync" (FR-032)

- **Decision**: `IssueActivity` has no origin field today (origin is only stashed in Redis for outgoing webhooks). Add two nullable columns to `IssueActivity`: `origin` (`CharField(max_length=32, null=True)`) and `origin_metadata` (`JSONField(null=True)`, e.g. `{"provider":"gitlab","object":"merge_request","url":"…","ref":"!482","provider_login":"ana.r"}`). State changes call the existing `issue_activity` Celery task with `origin="git_sync"`, and the activity writer copies `origin`/`origin_metadata` onto the created rows. The web activity renderer shows "via !482" with a link.
- **Rationale**: Nullable column additions are metadata-only in PostgreSQL (no table rewrite); keeps one activity pipeline.
- **Alternatives considered**: A side table keyed by activity id (rejected: extra join on every activity feed load).

## R12. Idempotency (FR-019, FR-033, SC-003)

- **Decision**: Three layers: (1) `GitEventDelivery` unique `(receiver_key, provider_delivery_id)`; replays create no new delivery row but a `replay_count` bump; (2) `GitAutomationRun` unique `(delivery_id, trigger, issue_id)` inserted with `get_or_create` before the state change in the same transaction; (3) Git objects upserted by natural keys (`(repository, name)` branches, `(repository, number)` PRs, `(repository, sha)` commits) and `WorkItemGitReference` unique per `(issue, object_type, object_id, link_workspace)`. Completed-group guard checks `issue.state.group == "completed"` and target `state.group != "completed"` → skip (also skip `cancelled`→other? spec only says Completed; cancelled is left movable).
- **Rationale**: Each spec idempotency statement maps to a DB constraint, testable directly.

## R13. Sync log redaction (FR-041–FR-044)

- **Decision**: `plane/git_sync/redaction.py` applied before any `GitSyncLogEntry` insert: header names matching `(?i)^(authorization|proxy-authorization|cookie|set-cookie|private-token|x-gitlab-token|x-hub-signature(-256)?|x-.*-token|.*secret.*)$` → `"[REDACTED]"`; URL query params matching `(?i)(token|access_token|private_token|client_secret|code|state|jwt|sig|signature)` → `[REDACTED]`; bodies: every currently stored credential value for the connection (decrypted in memory) and any `ghs_`/`gho_`/`ghu_`/`ghp_`/`github_pat_`/`glpat-` token pattern replaced. Response bodies truncated to 2,048 bytes after redaction. Inbound payload stored (≤ 5 MB) with the same body redaction. Sentry (`log_exception`) calls from Git Sync pass only `connection_id`, event type and exception class — a `before_breadcrumb` filter drops `http` breadcrumbs whose URL starts with a connection base URL.
- **Rationale**: Spec Assumption "sync log request headers" + FR-042/044.

## R14. Personal connections and OAuth binding (FR-009–FR-011)

- **Decision**: Start endpoint `POST /api/users/me/git-connections/oauth/start/` (session-authenticated) creates a signed state (`django.core.signing.dumps({"u": user_id, "w": workspace_id, "p": provider, "h": host, "n": nonce}, salt="git-sync-oauth")`), stores `nonce` in `request.session`, returns the provider authorize URL. Callback `GET /api/git-sync/oauth/callback/` requires the same signed-in user, the session nonce (single use), and `max_age=600`; otherwise rejects without creating anything. Mirrors the existing `plane.authentication.utils.oauth_state.validate_oauth_state` pattern. Provider account uniqueness: partial unique constraint `(workspace, host, provider_account_id)` where `kind='personal' AND deleted_at IS NULL` → 409 on conflict. Disconnect/leave/deactivate: signal handlers on `WorkspaceMember` (`is_active` false / delete) and `User.is_active` false → set connection `status=disabled`, wipe encrypted token fields, enqueue revoke (`DELETE /applications/{client_id}/grant` on GitHub, `POST /oauth/revoke` on GitLab), mark dependent links `status=needs_connection`. Personal OAuth for self-managed GitLab / GHES hosts uses the OAuth app credentials stored on the workspace connection for that host (optional fields `oauth_client_id`/`oauth_client_secret_encrypted`); if absent the host is not offered in Profile → Connections.
- **Rationale**: Bound to user+session+workspace (AS-2 in Story 7); reuses existing patterns.

## R15. Feature flag & rollout (FR-046)

- **Decision**: OSS has no workspace feature-flag service. Add helper `plane/git_sync/flags.py::is_git_sync_enabled(workspace)` = instance config `ENABLE_GIT_SYNC` (default `"1"` for self-managed 1.16) AND `WorkspaceGitSyncSettings.is_enabled` (default `True`). Plane Cloud sets `ENABLE_GIT_SYNC=0`-by-default semantics via its flag service by overriding the helper (single seam). The flag is exposed in the workspace payload (`git_sync_enabled`) for the web app to hide UI; ingestion for a disabled workspace stores + logs the delivery with `status="skipped_flag_off"` and does nothing else.
- **Alternatives considered**: Hard-coding to Cloud flag service (not in repo).

## R16. Legacy migration (FR-048, Story 9)

- **Decision**: The legacy backend views are already gone; only tables remain (`github_repositories`, `github_repository_syncs`, `workspace_integrations` with `integration.provider="github"`, `config.installation_id`). Migration service `plane/git_sync/legacy_migration.py`, triggered by the Git Sync settings `GET` for workspace admins (enqueued Celery task, guarded by `WorkspaceGitSyncSettings.legacy_migrated_at` + a Redis lock): per `WorkspaceIntegration` → one github.com `GitConnection` (`installation_id` from config, `migrated_from_legacy=True`); per `GithubRepositorySync` → `GitRepository` (host `github.com`, `provider_repository_id=repository_id`) + `RepositoryLink` on the same project (`legacy_sync_id` unique → idempotent). Credentials: if the instance GitHub App is configured and `GET /app/installations/{id}` succeeds → `active`; else `needs_reauthorization` with a message. Legacy `credentials` JSON copied encrypted into `legacy_credentials_encrypted` (no data loss), legacy tables untouched (removed in 1.17). Legacy settings page (`components/integration/github`) becomes read-only with a banner.
- **Rationale**: Idempotent via unique constraint; nothing is deleted.

## R17. Frontend structure

- **Decision**: Web app (React Router + MobX):
  - Workspace settings route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/` (connections list, connection form + Test connection, log) — linked from the existing integrations page.
  - Project settings route `.../settings/projects/[projectId]/git-sync/` (links, repository browser, state mappings, opt-ins).
  - Profile → Connections tab in `apps/web/app/(all)/settings/profile/[profileTabId]` (`connections` tab id).
  - Development panel component `apps/web/components/issues/issue-detail/development/` rendered from `sidebar.tsx`/`main-content.tsx` and the peek overview.
  - MobX store `apps/web/store/git-sync/` (`git-sync.store.ts`, `connection.store.ts`, `repository-link.store.ts`, `development.store.ts`) registered in `root.store.ts`.
  - Typed service classes in `packages/services/src/git-sync/` (has vitest) and types in `packages/types/src/git-sync/`; constants (event names, statuses) in `packages/constants`.
  - Admin (god-mode) page `apps/admin/app/(all)/(dashboard)/git-sync/` for FR-047 settings (GitHub App, OAuth apps, private hosts/networks).
  - UI primitives from `@makeplane/propel`, composites from `@plane/blocks`; strings in `packages/i18n/src/locales/*/` (new `git_sync` namespace keys in all locales via the `translate` skill).
- **Rationale**: Follows AGENTS.md conventions and existing route layout.

## R18. Testing approach

- **Decision**: Backend: pytest under `apps/api/plane/tests/` — `unit/git_sync/` (parser, redaction, destination policy, signature verification, attribution, automation rules, slugify, summary render), `contract/app/test_git_sync_*.py` (permissions matrix, write-only secrets, link verification, panel visibility, replay), `contract/api/test_git_sync_*.py` (public API). Provider HTTP mocked with `responses`-style monkeypatching of the pinned client (`unittest.mock`), DNS mocked by patching `socket.getaddrinfo` as the existing SSRF tests do. Frontend: vitest in `packages/services` for the git-sync service + pure helpers (branch-name slug preview). Run via `docker compose -f docker-compose-test.yml`.
- **Rationale**: AGENTS.md "All features require unit tests, use existing test framework per package".

## R19. Scale assumptions

- **Decision**: Plan for ≤ 5,000 repositories visible per connection (FR-050), ≤ 200 deliveries/s instance-wide burst, 20 commits shown per item (older kept in DB), log retention 30 d. Indexes listed in data-model.md.
