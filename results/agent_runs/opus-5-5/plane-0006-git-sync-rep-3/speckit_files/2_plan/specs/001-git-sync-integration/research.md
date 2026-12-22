# Research: Git Sync — GitHub & GitLab Development Integration

**Feature**: `001-git-sync-integration` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so each decision below was made from the spec, the existing code and the providers' documented behaviour. Each entry gives the decision, the rationale and the alternatives considered.

---

## R1. Effective constitution

- **Decision**: `.specify/memory/constitution.md` is an unfilled template, so the binding rules in `AGENTS.md` are used as the gates (see plan.md, Constitution Check).
- **Rationale**: `AGENTS.md` is the only ratified, enforced rule set in the repository (CI checks copyright headers, migrations lockfile and i18n sync).
- **Alternatives considered**:
  - Writing a constitution: out of scope for this step; `/speckit-constitution` exists for that.
  - Skipping the gate: rejected because the skill requires one.

## R2. Where the code lives

- **Decision**:
  - Models go in `plane/db/models/git_sync.py`.
  - The instance-level allowance goes in `plane/license/models/instance.py`.
  - A new `plane.git_sync` Django app holds the providers, services, ingress and tasks.
  - Session-authenticated views go in `plane/app/views/git_sync/`, public API views in `plane/api/views/git_sync.py`, and instance-admin views in `plane/license/api/views/git_sync.py`.
- **Rationale**:
  - All models are in `plane.db` today, so migrations and the lockfile stay simple.
  - Instance configuration models are in `plane.license`.
  - Webhook ingress has no user session and needs its own namespace, mounted at `api/git-sync/` in `plane/urls.py`.
- **Alternatives considered**:
  - Everything inside `plane/app`: rejected because it mixes signature-authenticated and session-authenticated endpoints.
  - A separate microservice like the enterprise "silo": rejected because it needs new deployment units for self-managed users, which goes against SC-001.

## R3. Outbound-request safety policy (FR-003, FR-005, SC-008)

- **Decision**: Add `plane/git_sync/http/outbound_policy.py` and `client.py` on top of `plane.utils.ip_address.resolve_and_validate` and `plane.utils.url_security`.
  1. **Hard-deny, never overridable.** Every resolved IP is refused if it is loopback, link-local (169.254/16, fe80::/10, which includes metadata), unspecified, multicast, the limited broadcast address, or an embedded IPv4 in any of these (reusing `_embedded_ipv4`). Also refused are the IPs that Plane's own service hosts resolve to at check time: hosts parsed from `DATABASE_URL`/`POSTGRES_HOST`, `REDIS_URL`, `AMQP_URL`/RabbitMQ, `AWS_S3_ENDPOINT_URL`, `WEB_URL`/`APP_BASE_URL`/`ADMIN_BASE_URL`/`SPACE_BASE_URL`/`LIVE_BASE_URL`, the request host, plus `GIT_SYNC_INTERNAL_HOSTS` (default `api,web,admin,space,live,proxy,plane-db,plane-redis,plane-mq,plane-minio`).
  2. **Plane Cloud** (`IS_SELF_MANAGED=False`): anything `is_blocked_ip` blocks is refused (private, reserved, CGNAT, …). No allowance applies.
  3. **Self-managed**: private and reserved ranges are refused unless covered by an `InstanceOutboundAllowance` row (host or CIDR) or by the existing `WEBHOOK_ALLOWED_IPS`/`WEBHOOK_ALLOWED_HOSTS`. The hard-deny always wins, even over an allowance; for example, an allowance of `127.0.0.0/8` is ignored for Git Sync.
  4. Resolution and the check run on **every connection attempt and every redirect hop**, and the socket is pinned to the validated IP (reusing `PinnedIPAdapter`). This defeats DNS rebinding.
- **Rationale**:
  - The pinned client already closes the TOCTOU window.
  - The existing allowlist semantics ("allowed IPs bypass all blocks") are too broad for FR-003, so a layer with precedence is added.
  - Allowances are kept in the database so that they take effect without a restart.
- **Alternatives considered**:
  - Env-var-only allowances: rejected because the spec requires an in-app setting.
  - An egress proxy (e.g. smokescreen): rejected because it is a new deployment dependency for self-managed users.
  - Validating only at save time: rejected because of the DNS-rebinding edge case.

## R4. Same-origin redirects and CA bundles

- **Decision**:
  - Add `fetch_same_origin(method, url, *, policy, verify, headers, …)` in `git_sync/http/client.py`. It follows up to 5 redirects only when `(scheme, host, port)` equals the original's. Otherwise it stops and returns a `RedirectRefused(target)` result whose redacted target is shown in Test connection and the sync log. Credentials are never sent to the new location, because no request is made.
  - `url_security._request_to_ip` gains an optional `verify` argument that defaults to `True`, so existing callers are unchanged.
  - The CA bundle is stored as PEM text on the connection, validated at upload with `cryptography.x509.load_pem_x509_certificates`, and written to a per-process temp file keyed by its SHA-256. It is used **only** for that connection's requests, in addition to the system trust store. Concatenating it with `certifi` makes requests trust both.
- **Rationale**:
  - The existing `pinned_fetch_following_redirects` follows cross-origin redirects, which FR-005 forbids.
  - `requests` accepts a bundle path via `verify`.
- **Alternatives considered**:
  - `verify=False` for internal hosts: insecure, rejected.
  - A global CA bundle: rejected because it would leak trust across connections (FR-002 says "only for that connection").

## R5. Credential encryption and write-only exposure (FR-006, SC-006)

- **Decision**:
  - Add `plane/git_sync/crypto.py` with `encrypt_secret`/`decrypt_secret`. They use the same Fernet key derivation as `plane.license.utils.encryption.derive_key(SECRET_KEY)`, but **raise** `CredentialError` instead of returning `""`.
  - Columns are `TextField`s named `*_encrypted`. Serializers expose only `has_<name>: bool` and accept write-only input fields.
  - A Django `__repr__`/`__str__` override and the redaction filter keep ciphertext out of logs.
  - If decryption fails (for example, after `SECRET_KEY` rotation), the connection status becomes `needs_reauth`.
  - The generated webhook secret is returned once, in the create and regenerate responses, through a `show_secret` serializer context flag. This is the same pattern as `WebhookSerializer.to_representation`.
- **Rationale**: The spec names the existing license-data encryption as a dependency. The strict wrapper avoids silently storing empty credentials.
- **Alternatives considered**:
  - A new KMS or envelope encryption: rejected because self-managed deployments have no KMS.
  - Hashing webhook secrets: not possible, because HMAC verification needs the plaintext.

## R6. Webhook addressing and verification (FR-007, FR-041, FR-042)

- **Decision**:
  - github.com: a single endpoint `POST /api/git-sync/webhooks/github/`. It verifies `X-Hub-Signature-256` with the GitHub App webhook secret configured by the instance admin.
  - GHES and GitLab: `POST /api/git-sync/webhooks/{provider}/{webhook_token}/`. `webhook_token` is a random, URL-safe, 32-byte, non-secret identifier stored on the connection, and the secret is separate.
    - GHES: `X-Hub-Signature-256` with the connection secret.
    - GitLab: `X-Gitlab-Token` compared with `hmac.compare_digest`.
  - An unknown token or a failed verification gets an identical `401 {"error":"unauthorized"}`. A dummy compare runs for unknown tokens to equalize timing.
  - Body cap: `GIT_SYNC_MAX_PAYLOAD_BYTES` = 10 MiB. The body is read in a stream; an oversized body gets 413.
    - A truncated body cannot be verified. The edge case still requires the rejection to be logged, so a header-only row (event type and delivery id, marked unverified, no payload) is written only for a known per-connection `webhook_token`. These rows are throttled to 1 per connection per minute.
    - This is the single documented exception to "nothing stored before verification". Nothing from the body is kept.
  - Malformed JSON after successful verification is stored as `rejected` with no processing.
  - Delivery id: GitHub `X-GitHub-Delivery`. For GitLab, `Idempotency-Key`, then `X-Gitlab-Event-UUID`, then `sha256(body)`.
  - The row is inserted with `ON CONFLICT DO NOTHING` on `(source_key, delivery_id)`, the response is 202, and `process_delivery.delay(id)` is queued with `transaction.on_commit`.
- **Rationale**: This meets the 1-second acknowledgement. Constant-time comparison and a uniform 401 avoid revealing which connections exist.
- **Alternatives considered**:
  - The connection UUID in the URL: rejected because it leaks primary keys.
  - Synchronous processing: rejected because of provider timeouts (10 s on GitHub) and FR-042.

## R7. github.com routing and workspace isolation (FR-016..018, SC-007)

- **Decision**:
  - A github.com delivery is stored once with `source_key = "github.com"`. Processing then fans out only to `GitConnection` rows with `provider=github`, `host=github.com` and `installation_id = payload.installation.id`. Each of those runs in its own workspace.
  - For GHES and GitLab, the delivery is tied to its one connection. Its repository URL host (`repository.html_url` / `project.web_url`) must equal the connection's base-URL host, or the delivery is `rejected`.
  - `GitRepository` is unique per `(workspace, provider_host, provider_repo_id)`. Every query in views and tasks filters by `workspace_id`.
- **Rationale**: This follows the spec's departure from the PRD's instance-wide repository table.
- **Alternatives considered**: A shared repository with per-workspace overlays: more complex, and the isolation is harder to prove in tests.

## R8. GitHub authentication

- **Decision**:
  - github.com workspace connections use Plane's GitHub App. The instance admin configures the App ID, slug, private key, webhook secret and client id/secret. The admin of a Plane workspace installs the App with `https://github.com/apps/{slug}/installations/new?state=…`. The `setup_url` callback carries `installation_id`, and Plane verifies it with `GET /app/installations/{id}` using the App JWT before saving it.
  - GHES connections use the customer's App ID and private key plus the base URL; the API root is `{base}/api/v3`. The installation is chosen from `GET /app/installations`.
  - Plane **generates** the webhook secret and registers the URL and secret with `PATCH /app/hook/config` using the App JWT (FR-008). If that fails, the UI shows the URL and secret once for manual entry. An optional customer-supplied secret is accepted (FR-001 lists it) and then overrides the generated one.
  - Installation tokens come from `POST /app/installations/{id}/access_tokens`. They are cached in Redis, encrypted, until 5 minutes before expiry.
  - The JWT is RS256 via PyJWT with `iat = now-60` and `exp = now+540`.
- **Rationale**: This is the standard GitHub App flow, and it needs no new dependencies.
- **Alternatives considered**: OAuth-App-only workspace connections: they lack per-repository installation scoping and fine-grained webhooks.

## R9. GitLab authentication and webhooks

- **Decision**:
  - Workspace connections take a group access token or a PAT (`PRIVATE-TOKEN` header); the API root is `{base}/api/v4`. Test connection calls `GET /version` and `GET /groups/{group}` (or `GET /user` for a PAT without a group).
  - Webhook auto-registration first tries `POST /groups/{id}/hooks`. Group hooks are a Premium feature and return 403/404 on Free. Plane then falls back to `POST /projects/{id}/hooks` at **link time**, for each linked project. The result is reported either way.
  - Events: `push`, `merge_requests`, `pipeline`, `note` (ignored) and `job` (ignored).
- **Rationale**: Group hooks are not available on every tier, so the per-project fallback keeps auto-registration working.
- **Alternatives considered**: Requiring manual hook setup: rejected because it goes against FR-008 and SC-001.

## R10. Personal connections and OAuth (FR-011..014)

- **Decision**:
  - github.com uses the Plane GitHub App's user-to-server OAuth (client id/secret from the instance admin). gitlab.com uses an instance-admin-configured GitLab OAuth application with PKCE.
  - For GHES or self-managed GitLab hosts, a personal connection is available when that workspace's connection for the host has optional OAuth client credentials. Otherwise the member can paste a personal access token, which is stored write-only and owned by them.
  - The `state` is 32 random bytes and is stored in Redis under `git_sync:oauth:{state}`. The stored value is `{user_id, session_key hash, workspace_id, provider, host, pkce_verifier}`, with a 10-minute TTL. It is deleted on first read with `GETDEL`, so it is single-use. A callback whose session user or session hash does not match is rejected (FR-011). This follows the existing pattern covered by `test_oauth_callback_state_app.py`.
  - Personal connections are visible to everyone (FR-009 fields only), but only the owner can use them. This is enforced in `GitConnection.objects.usable_by(user, workspace)`.
  - A `post_save`/`post_delete` signal on `WorkspaceMember.is_active=False` and on user deactivation sets `status=needs_reauth` and `revoked_at`, and erases the credentials (FR-013).
- **Rationale**: The PKCE plus state-binding pattern is already used elsewhere. The owner-only rule follows the spec's departure from the PRD.

## R11. Identifier parsing (FR-021, edge cases)

- **Decision**:
  - The regex is `(?<![A-Za-z0-9_\-/.])([A-Za-z][A-Za-z0-9]{0,11})-([0-9]{1,9})(?![0-9A-Za-z_])`. It is applied case-insensitively and the result is upper-cased. Project identifiers are at most 12 characters (`Project.identifier max_length=12`).
  - Before matching, URLs (`\b[a-z][a-z0-9+.-]*://\S+`) and fenced/inline code spans are masked. This drops mentions in URL fragments and links.
  - Branch names are split on `/` so that `feature/web-123-x` matches.
  - Closing keywords: `\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\b[:\s]+` followed by the identifier pattern. A comma or "and" list (`Fixes WEB-1, WEB-2`) applies the keyword to each identifier.
- **Rationale**: This matches `WEB-123` and `web-123-fix-login`. It rejects `NOT-A-WEB-123` (preceded by `-`), hashes like `a1WEB-123` (preceded by an alphanumeric) and `WEB-123abc`.
- **Alternatives considered**: Matching inside URLs: rejected because it causes false positives from links to other tools.

## R12. Resolving identifiers to work items

- **Decision**:
  - Candidates are restricted to projects that are (a) in the receiving workspace and (b) have an active (`deleted_at IS NULL`) `GitRepositoryLink` to the repository. Resolution uses `Project.identifier` plus `Issue.sequence_id` within that set.
  - Issues that are deleted, archived (`archived_at` set) or drafts are skipped.
  - For moved items, Plane's existing lookup is reused: if no issue with that sequence exists in the project, `IssueSequence` (project, sequence) → `issue_id` is used, and the issue is followed to its current project, as long as that project also links the repository.
- **Rationale**: FR-022 and the "Item moved" edge case.

## R13. State automation, idempotency and activity (FR-026..029, SC-004)

- **Decision**:
  - `automation.apply(event, link, issue)` runs inside `transaction.atomic()` with `select_for_update()` on the issue.
  - Guard order:
    1. The item is deleted or archived, so nothing changes.
    2. The current state's group is `completed`, so nothing changes.
    3. The event is unmapped, or the mapped state was deleted or belongs to another project. Nothing changes, and a sync-log note records the reason.
    4. The item is already in the target state, so nothing changes.
  - Idempotency: insert a `GitAutomationRun(workspace, delivery_key, issue, event_key)` with a unique constraint first. On `IntegrityError` the change is skipped. Replays use the original delivery's `delivery_key`, so they also no-op. A new delivery for the same PR action (e.g. a second merge event with a different id) is caught by guard 4.
  - The state is changed and `issue_activity.delay(type="issue.activity.updated", requested_data={"state_id": …}, current_instance=…, actor_id=actor.id, origin="git_sync", notification=True, epoch=run.epoch)` is queued, so notifications are the same as for a manual change (FR-029).
  - The activity row is tied to its Git context through `GitAutomationRun(issue_id, epoch)`. The activity serializer annotates `git_sync` (origin, source URL, label `#482` / short SHA, provider actor login) when a run matches.
- **Rationale**: This reuses the exact activity and notification pipeline without changing the hot `issue_activities` table.
- **Alternatives considered**: Adding nullable `origin`/`metadata` columns to `IssueActivity`: possible, but rejected because it touches a very large table and every activity serializer.

## R14. Identity mapping and the bot (FR-030..032, SC-003)

- **Decision**:
  - The acting account is: PR author for *opened*/*ready*; merger (`merged_by` / `merge_user`) for *merged*; closer (`sender` / `user`) for *closed*; pusher (`pusher` / `user_username`) for push and branch creation.
  - Order of evidence:
    1. A personal connection in the workspace whose `(host, provider_user_id)` equals the acting account's.
    2. The provider's verified public email for that account (GitHub `GET /users/{login}` `email`, which GitHub only allows to be a verified address; GitLab `GET /users/{id}` `public_email`, which must be confirmed), matched case-insensitively to an active `WorkspaceMember`'s `User.email`. Results are cached for 1 hour per `(connection, provider_user_id)`.
  - Commit `author.email` and `committer.email` are never used to pick an actor. They are stored only as text.
  - The candidate must be an active project member with a role of Member or higher (or a workspace admin who is a project member, matching `allow_permission`). Otherwise the bot is the actor.
  - Bot: `User(is_bot=True, bot_type="GIT_SYNC", is_password_autoset=True, unusable password)`. It is created on the first connection in a workspace, with `WorkspaceMember(role=15)`. `ProjectMember(role=15)` is added when a project gets its first link. Login is already refused for bots (`authentication/adapter/base.py`, `BOT_USER_LOGIN_FORBIDDEN`), and seat counts already exclude `member__is_bot`. The bot never receives an `APIToken`.
- **Rationale**: This is the spec's verified-only departure from the PRD.

## R15. PR summary comment (FR-033..037)

- **Decision**:
  - The renderer is pure, in Markdown, works for both providers and has no HTML except `<details>`/`<summary>` for more than 10 items. Both providers support those tags.
  - A hidden marker `<!-- plane-git-sync:{comment_uuid} -->` is used for recovery. The fingerprint is `sha256(rendered)`.
  - Debounce: `write_back_summary.apply_async(countdown=5)` is enqueued only if `SET git_sync:wb:{pr_id} NX EX 5` succeeds. The task re-renders from the current state, skips the call when the fingerprint is unchanged, `PATCH`es the stored comment id, and `POST`s a new one on 404 (FR-036).
  - Public repositories show only the identifier, state and link unless `link.public_full_details`.
  - Triggers: PR edited/opened/synchronized/references changed, and a `post_save` signal on `Issue` for changes to state, name, priority or assignees, for issues that have PR references.
  - The workspace toggle is `GitSyncWorkspaceSetting.summary_comment_enabled`.
  - When one PR has references from several links (multi-project), the comment goes through the earliest-created link's connection that is `connected`.
- **Rationale**: It meets the ≤5-second batching and "edited at most once" (FR-036) and survives deletion.

## R16. Development panel data and visibility (FR-023, FR-024)

- **Decision**:
  - `GET …/issues/{issue_id}/development/` returns branches, PRs and the 20 most recent commits (by `committed_at`), filtered by `workspace_id`.
  - Access requires project membership plus `issue_hidden_from_guest(...) is False`. A failure returns 403 (the same as other issue sub-resources); a nonexistent issue returns 404.
  - Public API: the same service function with API-key user permissions.
  - The panel is not exposed in `plane.space` (published boards), because published views do not show sub-resources such as links today.
- **Rationale**: This reuses the existing restricted-guest helper (FR-024).

## R17. Rate limiting and retries (FR-052)

- **Decision**:
  - A Redis token bucket of 50 tokens per second per connection (`git_sync:rl:{connection_id}`), implemented with a Lua script through `redis_instance()`. A call that cannot get a token waits up to 2 s and then defers through a Celery retry.
  - Retries happen on 429, 5xx, or a 403 with `X-RateLimit-Remaining: 0`. Back-off is exponential with jitter (2, 4, 8, 16, 32 s, at most 5 tries), honouring `Retry-After`, `X-RateLimit-Reset` or GitLab `RateLimit-Reset`.
  - When retries are exhausted, `GitEventDelivery.status=failed`, and the delivery can be replayed.
- **Rationale**: Redis is already a dependency and is shared by workers.

## R18. Sync log and redaction (FR-044..046)

- **Decision**:
  - The `GitSyncLog` model mirrors the `WebhookLog` columns, plus `direction`, `connection`, `repository_link` (nullable), `project` (nullable), `delivery` (nullable) and `duration_ms`.
  - `redaction.redact_headers` replaces these with `"[REDACTED]"`, case-insensitively: `Authorization`, `Proxy-Authorization`, `PRIVATE-TOKEN`, `Job-Token`, `X-Gitlab-Token`, `X-Hub-Signature`, `X-Hub-Signature-256`, `Cookie`, `Set-Cookie`, and any header matching `(?i)(token|secret|signature|api[-_]?key|session)`.
  - `redact_url` masks query parameters named `access_token`, `token`, `private_token`, `client_secret`, `code`, `state`, `refresh_token`, and userinfo.
  - `redact_body` walks JSON keys with the same pattern and any known secret values (the exact plaintext credentials of that connection, a final pass). Non-JSON bodies get a regex pass for `ghp_…`, `gho_…`, `ghs_…`, `ghu_…`, `github_pat_…`, `glpat-…`, `-----BEGIN … PRIVATE KEY-----` and `Bearer …`.
  - Redaction is applied **before** the model save. Bodies are truncated to 2 KB after redaction.
  - Project admins see only rows whose `project_id` is in the projects they administer. Inbound deliveries fan out one log row per affected link. Rows without a project are workspace-admin only.
  - Retention: daily beat task `git_sync.tasks.delete_old_sync_logs` at 03:50 UTC deletes `GitSyncLog` and `GitEventDelivery` rows older than 30 days.
  - The view reuses the existing webhook-log table presentation (`components/web-hooks`).

## R19. Feature flag (FR-049, edge case)

- **Decision**: The repository has no workspace feature-flag service, so a minimal one is added:
  - `GitSyncWorkspaceSetting.is_enabled` (nullable). Null means "use the instance default".
  - Instance configuration `GIT_SYNC_ENABLED_BY_DEFAULT` defaults to `"1"` when `IS_SELF_MANAGED` and `"0"` otherwise. It is editable on the admin Git Sync page.
  - On Cloud, the beta cohort is enabled per workspace by the instance admin endpoint `PATCH /api/instances/git-sync/workspaces/{slug}/`.
  - When disabled:
    - Ingress still verifies the signature (an unknown or invalid request gets the usual 401). A valid delivery gets 202, but nothing is stored or processed: the delivery is "acknowledged but not processed".
    - App endpoints return 404.
    - The UI hides its entry points; `workspace.git_sync_enabled` is exposed in the workspace detail payload.
- **Alternatives considered**: An external flag service (e.g. a hosted one): not present in this open-source codebase.

## R20. Repository browser (FR-015)

- **Decision**:
  - GitHub: `GET /installation/repositories` (per_page 100) for App connections, or `GET /user/repos?affiliation=owner,collaborator,organization_member` for personal connections. Search filters by name server-side when supported (GitLab `search=`), otherwise client-side on the fetched set.
  - GitLab: `GET /groups/{id}/projects?include_subgroups=true&search=` or `GET /projects?membership=true&search=`.
  - The `Link` header is followed through the safe client. It stops at 5,000 and returns `{truncated: true}` so that the UI asks the user to narrow the search.
  - Results are cached for 2 minutes per `(connection, user, query)`.

## R21. Create branch / draft PR (FR-038..040)

- **Decision**:
  - Slug: `f"{identifier.lower()}-{slugify(title)}"[:100].rstrip("-")`, using Django `slugify`.
  - GitHub: get the default-branch SHA with `GET /repos/{o}/{r}/git/ref/heads/{default}`, then `POST /git/refs`. A 422 "Reference already exists" links the existing branch.
  - GitLab: `POST /projects/{id}/repository/branches`. A 400 "already exists" links the existing branch.
  - Draft PR: GitHub `POST /pulls {draft:true}`; GitLab `POST /merge_requests` with the title prefixed `Draft: `.
  - Permission: the same as editing the issue (project Member+ or creator rules, guests refused), plus the link's connection must be `connected`.
  - The created branch or PR is upserted immediately, so it appears without waiting for the webhook.

## R22. Legacy migration (FR-051, SC-009)

- **Decision**:
  - `legacy_migration.migrate_workspace(workspace)` runs when a workspace admin first `GET`s the Git Sync settings. It runs inside an advisory lock (`pg_advisory_xact_lock(hash(workspace_id))`) and is guarded by `GitSyncWorkspaceSetting.legacy_migrated_at`.
  - For each `WorkspaceIntegration` with `integration.provider="github"`, it creates one github.com `GitConnection(kind=workspace, migrated=True)` with `installation_id` from `WorkspaceIntegration.metadata["installation_id"]` (or the sync credentials). For each `GithubRepositorySync`, it creates a `GitRepository` (by `repository_id`) and a `GitRepositoryLink` to the sync's project.
  - The installation is checked with the App JWT. If it is not valid, the status is `needs_reauth`.
  - Legacy rows are untouched. The legacy integration page shows a read-only banner linking to Git Sync.
  - A management command `git_sync_migrate_legacy [--workspace slug] [--dry-run]` exists for ops to pre-migrate all 214 workspaces and report counts for SC-009.

## R23. Frontend architecture

- **Decision**:
  - Routes are registered in `apps/web/app/routes/core.ts` under the existing settings layouts.
  - The MobX stores `GitConnectionStore`, `GitLinkStore`, `GitDevelopmentStore` and `GitSyncLogStore` are registered on `RootStore`. Services in `apps/web/services/git-sync/` extend `APIService`.
  - The Development section is a collapsible sidebar group in `components/issues/issue-detail/sidebar.tsx`, shown when `workspace.git_sync_enabled` is set.
  - The profile tab `connections` is added to `PROFILE_SETTINGS_TABS` in `packages/constants/src/settings/profile.ts`.
  - The admin page is `apps/admin/app/(all)/(dashboard)/git-sync/`.
  - Strings go in the new `git-sync` namespace, which needs all locales and the `translate` skill.
- **Rationale**: These are the existing patterns (e.g. webhooks settings, profile tabs and the admin `authentication` pages).

## R24. Testing strategy

- **Decision**:
  - Unit tests (`plane/tests/unit/git_sync/`): parser, closing keywords, slug, outbound policy (hard-deny over allowance, rebinding via a patched `getaddrinfo` sequence, same-origin redirects), redaction, signature verification (constant-time path), renderer and fingerprint, identity order, automation guards, idempotency, crypto strictness.
  - Contract tests (`plane/tests/contract/app/test_git_sync_*_app.py`, `contract/api/`): the permission matrix in FR-047, credential absence in every response (SC-006), cross-workspace isolation (SC-007), guest visibility (FR-024), OAuth state binding, the sync log scope and replay.
  - Provider HTTP is mocked with `responses`-style patching of `plane.git_sync.http.client` (no new dependency is required; `unittest.mock`).

## Additional decisions

- **Retention of orphan repository data**: a daily task deletes a `GitRepository` (and its branches, PRs and commits) that has had no active link for 90 days and has no references (spec Open question 4).
- **Repository renamed or transferred**: links key on `provider_repo_id`. `repository` and `project` rename/transfer events update the path. A 404 on a repository call sets `link.status=repo_not_found`.
- **Connection health**: an hourly beat task re-runs a lightweight auth check on each `connected` connection. A 401 sets `needs_reauth` and notifies project admins of the affected links through the existing in-app notification task (FR-010/013 "project admins are told").
