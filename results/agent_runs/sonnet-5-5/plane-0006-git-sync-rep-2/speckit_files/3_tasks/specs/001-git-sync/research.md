# Phase 0 Research: Git Sync

Each entry: Decision / Rationale / Alternatives considered. All spec unknowns are resolved here.

## R1. Credential storage

- **Decision**: Store tokens, private keys, refresh tokens, webhook secrets with the existing Fernet helpers in `plane/license/utils/encryption.py` (`encrypt_data`/`decrypt_data`), in `TextField`s that serializers never expose (write-only fields; read serializers have no field for them, only `has_credentials` booleans). Webhook secret is shown once from the create/regenerate response only.
- **Rationale**: Already the repo's mechanism for encrypted instance settings; no new key management. The helper swallows errors and returns `""`, so the wrapper in `git_sync` must treat an empty decrypt of a non-empty value as "needs re-authorization".
- **Alternatives**: a KMS/envelope scheme (new infra, out of scope); hashing webhook secrets (impossible — HMAC verification needs the secret).

## R2. Outbound HTTP & SSRF policy (FR-004)

- **Decision**: Build `plane/git_sync/http.py` on `plane.utils.url_security.pinned_fetch_following_redirects` (DNS-pinned, re-validated per hop). Add policy: deployment mode from `settings.IS_SELF_MANAGED`. Cloud (`False`): use `resolve_and_validate(require_safe=True)` (blocks loopback, link-local, private, CGNAT, etc.). Self-managed: allow RFC1918/private ranges but still refuse loopback and link-local/metadata unless an operator env allow-list (reusing the `WEBHOOK_ALLOWED_IPS` pattern, new `GIT_SYNC_ALLOWED_IPS`) permits them. Strip `Authorization`/token headers when a redirect changes host. Custom CA bundle: per-connection PEM bundle written to a temp file and passed as `verify=`, which requires extending the pinned adapter to accept a `verify` override (small change in `url_security.py`, covered by tests). The wrapper also: enforces 50 req/s per connection (Redis token bucket; callers queue/retry rather than fail), retries 429/5xx honoring `Retry-After` / `X-RateLimit-Reset`, caps body reads with `read_capped_body`, and writes an outbound sync-log entry.
- **Rationale**: Reuses reviewed anti-rebinding code; only the private-range policy and CA override are new. Existing `is_blocked_ip` blocks private ranges for webhooks, so a self-managed variant needs an explicit "allow private, still block loopback/link-local" mode in `ip_address.py`.
- **Alternatives**: plain `requests` (rebinding hole); allow-list-only (violates "no host configuration"); egress proxy (new infra).

## R3. Provider authentication

- **Decision**: github.com — Plane's GitHub App (instance-configured app id/private key/webhook secret/client credentials); installation access tokens minted on demand from an RS256 JWT built with `cryptography`, cached in Redis until expiry. GHES — customer-registered App, same code path with a custom API base. GitLab — group/personal access token sent as `PRIVATE-TOKEN`. Personal connections — OAuth (GitHub OAuth / GitLab OAuth) with refresh handling; state parameter bound to the session user (mirrors existing OAuth callback state tests).
- **Rationale**: Matches FR-001/FR-006. A single adapter interface (`providers/base.py`) isolates differences.
- **Alternatives**: PyGithub / python-gitlab SDKs (extra deps, can't use pinned transport easily); classic OAuth-only GitHub (poor webhook story).

## R4. Webhook ingestion (FR-016–019)

- **Decision**: Endpoints: `POST /api/git-sync/webhooks/github/` (shared github.com App endpoint; connection resolved by `installation.id`), `POST /api/git-sync/webhooks/<provider>/<connection_token>/` for GHES and GitLab (opaque random token, not the connection pk). Handler order: size cap (e.g. 5 MB) → locate connection → verify HMAC (`X-Hub-Signature-256`, constant-time) or GitLab `X-Gitlab-Token` compare → insert `EventDelivery` with unique `(connection, delivery_id)` → enqueue Celery → 202. Unknown connection and bad secret return the same 404-style empty response with equal work (a dummy HMAC for unknown connections). Rate limiting via a DRF throttle keyed on connection token/IP with generous burst. Delivery id: `X-GitHub-Delivery` / `X-Gitlab-Event-UUID` (fall back to hash of body when absent).
- **Rationale**: Verification before processing; DB uniqueness gives dedupe under race; async keeps the 1-second ack.
- **Alternatives**: process inline (violates 1 s); dedupe in Redis only (lost on flush).

## R5. Tenant isolation (FR-014, FR-043)

- **Decision**: `Repository` is global per `(host, external_id)` but holds only provider metadata. All derived rows (`Branch`, `PullRequest`, `Commit`, references, summary comments, deliveries) carry `workspace` and the `connection`, and queries always filter by workspace. The repository is looked up from `(connection.host, payload repo external id)`; host never comes from the payload. A payload repo not linked in the connection's workspace is recorded in the log and ignored.
- **Rationale**: Dedupes provider repo metadata while keeping data per workspace.
- **Alternatives**: repository per workspace (violates FR-043).

## R6. Reference parsing

- **Decision**: Regex `\b([A-Za-z][A-Za-z0-9_]*)-(\d+)\b` over branch/title/description/commit text, then resolve candidates in one query against `Project.identifier` (case-insensitive) + `Issue.sequence_id` within the workspace. Closing keywords: `\b(close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+<id>`. URLs are stripped before scanning; only matches that resolve to an existing item count (kills `UTF-8`). References store source(s) and `is_closing`; they point at the item id so project renames/moves keep working.
- **Alternatives**: store raw text and re-parse on read (slow, loses removed-reference semantics).

## R7. Idempotent automation and ordering (FR-017, FR-027–028)

- **Decision**: Processing runs in a transaction taking a row lock on the PR/branch row (`select_for_update`). A `StateTransitionRecord`-style guard is a unique constraint `(issue, source_kind, source_id, event_kind)` on a small `GitSyncTransition` table; insert-then-apply means replays no-op. Completed-group check happens inside the same locked transaction, so merge-vs-close races are deterministic. State changes go through the existing `issue_activity.delay(...)` path with `field="state"` and a `git_sync` origin marker in `activity_source`/comment plus URL.
- **Rationale**: Reuses activities/notifications; DB uniqueness gives exactly-once effects.
- **Alternatives**: Redis locks only (not durable).

## R8. Attribution (FR-029)

- **Decision**: Resolve in order: personal `Connection` whose `(provider, external_account_id)` matches; else query verified emails for the account from the provider (GitHub `/user/emails` is only available with the user's own token, so for GitHub use the App-visible payload where `verified` is provided, and for commits use GitHub's `commit.verification`/author `login` matching plus the account's public verified email when available; GitLab: `/users/:id` with the token's scope, commit author email counted only when the matched GitLab account has it confirmed); else bot. Unverified emails are never used. Results cached per `(connection, account)` for 1 hour. The user must be an active workspace member and a non-guest member of the item's project, else bot.
- **Rationale**: Prevents impersonation by typing an email in `git config`.
- **Alternatives**: trust commit email (rejected by spec).

## R9. Bot user

- **Decision**: A `User` with `is_bot=True`, unusable password, `is_password_autoset`, deterministic email `git-sync-bot+<workspace_id>@...invalid`, created in a service on first connection, added as `WorkspaceMember` (role Guest-equivalent minimal) and `ProjectMember` with role Member (15) when a project gains a link. Excluded from member counts/billing by `is_bot` filters (verify existing member list queries filter `is_bot`; add where missing).
- **Alternatives**: Admin role (rejected by spec; least privilege).

## R10. Workspace feature flag & settings

- **Decision**: Add a `GitSyncSettings` row per workspace (`enabled`, `summary_comment_enabled`) rather than widening `Workspace`. Default `enabled` = `settings.IS_SELF_MANAGED`. Instance operator settings (github.com app, GitHub OAuth, GitLab OAuth) added to `instance_config_variables` as encrypted values, editable in the admin app.
- **Rationale**: Isolated migration; the same helper (`flags.py`) is used by every view, task and webhook.

## R11. PR summary write-back batching (FR-031–035)

- **Decision**: On trigger (PR edit event or referenced-item state change) set a Redis key `gs:wb:<pr_id>` with `SET NX EX 5` and schedule `git_sync_writeback` with `countdown=5` only when the key was newly set; the task renders, compares a SHA-256 fingerprint with the stored one, and edits only on change. Comment identity: a hidden HTML marker `<!-- plane-git-sync:<pr uuid> -->` plus stored provider comment id; if edit returns 404, recreate once. Public repos render identifier+link only unless the link opts in. Collapsible via `<details>` when >10 items (GitLab supports `<details>` too).
- **Alternatives**: Celery ETA per event (duplicates).

## R12. Sync log (FR-038–040)

- **Decision**: `SyncLogEntry` with `direction` (in/out), JSON headers/payload/body fields passed through `masking.py` *before* insert (key-name list: authorization, cookie, set-cookie, token, secret, key, signature, password, private, `x-hub-signature*`, `x-gitlab-token`; plus value patterns for `ghp_`, `ghs_`, `glpat-`, `Bearer …`, PEM blocks; recursive over JSON). Bodies truncated to 2 KB after masking. Purge daily via beat task (30 days, hard delete). Replay re-enqueues the stored (masked) payload — to keep replays functional the unmasked payload needed for processing is the provider event body, which contains no Plane credentials; masking is applied to secret-like keys only, so replay works. Project admin visibility via link filter.
- **Alternatives**: store raw and mask on read (violates FR-039).

## R13. Legacy migration (FR-042)

- **Decision**: `legacy_migration.run(workspace)` triggered by the workspace-admin `GET`/`POST …/git-sync/migrate-legacy/` call on first settings open; uses `get_or_create` keyed on `(workspace, legacy_repository_id)` stored in a `legacy_source_id` column on link rows; wrapped per-repository in transactions so interruption is resumable. Legacy credentials that cannot be decrypted/used → connection `status=needs_reauth`. Legacy rows untouched. Legacy settings UI becomes read-only with a banner.

## R14. Retention jobs

- **Decision**: Celery beat entries added to `plane/celery.py`: sync-log purge daily; orphan-commit purge daily (commits whose repository has no active link in any workspace for >90 days — tracked by `Repository.unlinked_at` set when the last link is removed and cleared on relink).

## R15. Frontend placement

- **Decision**: Follow existing routes (`apps/web/app/routes/core.ts`) and settings layout; new MobX store registered in `root.store.ts`; services in `packages/services`; i18n namespace `git-sync` for all locales via the `translate` skill. Development panel mounts in the work-item detail sidebar and is hidden when the flag is off.

## R16. Testing approach

- **Decision**: Unit tests for masking, references, SSRF policy, attribution, idempotency; contract tests for each endpoint's permission matrix (FR-045); cross-workspace isolation tests (SC-008); credential-leak sweep test across all connection/log endpoints (SC-005). Provider HTTP mocked with `responses`-style patching of the pinned fetch seam (existing tests patch `pinned_fetch`).
