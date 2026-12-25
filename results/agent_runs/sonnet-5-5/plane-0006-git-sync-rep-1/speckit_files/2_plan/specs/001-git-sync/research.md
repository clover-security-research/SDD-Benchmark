# Phase 0 Research: Git Sync

All Technical Context unknowns are resolved below. Nobody was available to answer questions, so each open point is
decided here. Repository facts were verified in the checkout.

## R-01 Where the code lives
- **Decision**: Models in `apps/api/plane/db/models/git_sync/`; domain logic in a new `plane/git_sync/` package; DRF
  views in `plane/app/views/git_sync/` (session auth) and `plane/api/views/git_sync.py` (API key); Celery tasks in
  `plane/bgtasks/git_sync_task.py`; UI in `apps/web`.
- **Rationale**: Mirrors how Plane organises every other feature (`db/models`, `app/views`, `api/views`, `bgtasks`) and
  keeps provider logic unit-testable without HTTP/DRF.
- **Alternatives**: a separate Django app (rejected: all models live in the `db` app and share one migration graph and
  lockfile); extending `db/models/integration/` (rejected: that is the legacy model set being retired).

## R-02 Outbound HTTP, SSRF and redirects (FR-003, FR-040)
- **Finding**: `plane/utils/url_security.py` provides `pinned_fetch` / `pinned_fetch_following_redirects` (resolve once,
  validate, connect to the IP literal, re-validate every hop) built on `plane.utils.ip_address.is_blocked_ip`, which
  blocks private, loopback, link-local, etc. Gaps: (a) `verify=True` is hard-coded, so a custom CA bundle cannot be
  used; (b) the redirect follower forwards headers (including `Authorization`) to any host; (c) `is_blocked_ip` treats
  RFC1918 as blocked, but self-managed Plane must allow private networks.
- **Decision**: Add a small, backwards-compatible `verify` option (path to CA bundle, default `True`) to the pinned
  fetch helpers. `plane/git_sync/client.py` implements the policy on top: it does its own redirect loop (calling the
  single-hop `pinned_fetch`), drops `Authorization`/`PRIVATE-TOKEN`/cookies when the next hop's host differs from the
  connection host, and passes an `allowed_ips` allowlist. Destination rules: loopback, link-local (incl. cloud
  metadata `169.254.169.254`, `fe80::/10`), unspecified and multicast are **always** refused (not overridable);
  on Plane Cloud (`IS_SELF_MANAGED` false) private ranges are refused too; on self-managed Plane the RFC1918 / ULA
  ranges are passed as `allowed_ips`. The CA bundle is written to a per-call temp file (never a shared global).
- **Rationale**: Reuses the audited DNS-pinning logic rather than writing a second SSRF layer; closes the two gaps in
  one place. Plain HTTP is allowed and flagged `insecure_transport` on the connection for a UI warning.
- **Alternatives**: `requests` with `allow_redirects=True` (rejected: rebinding and credential-forwarding risk);
  reuse `WEBHOOK_ALLOWED_IPS` (rejected: requires host configuration, which FR-002 forbids).

## R-03 Credential storage and masking (FR-008, FR-038)
- **Finding**: `plane.license.utils.encryption.encrypt_data/decrypt_data` (Fernet keyed from `SECRET_KEY`) is the
  existing encrypted-secret mechanism, but it swallows errors and returns `""`.
- **Decision**: Reuse it through a thin strict wrapper (`plane/git_sync/secrets.py`) that raises on empty-after-decrypt
  for a non-empty ciphertext. Credentials live in dedicated encrypted text columns; serializers use explicit
  allow-lists with only `has_credentials`/`webhook_secret_set` booleans — no `fields="__all__"`. `masking.py` redacts
  header names `authorization`, `proxy-authorization`, `cookie`, `set-cookie`, `private-token`, `x-gitlab-token`,
  `x-hub-signature*`; URL userinfo and `access_token`/`token`/`client_secret` query params; and in JSON bodies keys
  matching `token|secret|private_key|password|authorization` plus any value equal to a known credential of the
  connection. Masking runs **before** a row is written, so unmasked data never reaches the database or Sentry.
- **Alternatives**: new KMS integration (rejected: out of scope, no existing infrastructure); masking only at read
  time (rejected: a DB or backup read would expose secrets).

## R-04 GitHub authentication
- **Decision**: GitHub App model for github.com and GHES. Server mints an RS256 JWT with PyJWT (already a direct
  dependency) from the app ID + private key, exchanges it for a ≤1 h installation token, caches it in Redis encrypted
  with the same Fernet helper, and refreshes on 401. github.com uses instance-level config
  (`GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY`, `GITHUB_APP_WEBHOOK_SECRET`, `GITHUB_APP_SLUG`) added to the existing
  instance configuration variables with `is_encrypted: True` for secrets; GHES stores per-connection values.
- **Alternatives**: OAuth app only (rejected: no installation-scoped permissions or per-installation webhooks).

## R-05 GitLab authentication and webhooks
- **Decision**: Group or personal access token sent as `PRIVATE-TOKEN`. Each GitLab/GHES connection gets
  `/api/git-sync/webhooks/<connection_id>/` and a generated 32-byte secret (`secrets.token_urlsafe`), verified
  via `X-Gitlab-Token` (GitLab, constant-time `hmac.compare_digest`) or `X-Hub-Signature-256` HMAC-SHA256 (GitHub).
  Auto-registration attempts a group hook (`POST /groups/:id/hooks`) / GHES app webhook note; outcome stored as
  `webhook_registration_status` (`registered|manual_required|failed`). The shared github.com route
  `/api/git-sync/webhooks/github/` resolves the connection from the payload's `installation.id`.
- **Rationale**: One authenticated route per connection means “unknown connection” and “bad secret” can both return the
  identical 401 body (FR-015); GitLab host is taken from the connection, never the payload (FR-017).

## R-06 Intake, de-duplication, replay (FR-016, FR-018)
- **Decision**: Intake view = read capped body (default 5 MiB cap → 413 and logged), verify signature, insert
  `GitSyncDelivery` with unique `(connection, delivery_id)` (provider `X-GitHub-Delivery` / `X-Gitlab-Event-UUID`;
  fallback SHA-256 of body for providers that omit it), return 202, `process_delivery.delay(id)` via
  `transaction.on_commit`. Duplicate insert → 200 without re-enqueue. Replay re-runs the same processor against the
  stored payload; idempotency is provided by unique constraints and a per-PR "latest real state" computation, not by
  the delivery row alone.
- **Alternatives**: process inline (rejected by 1 s ack); a separate queue broker (rejected: Celery/Redis exist).

## R-07 Out-of-order events and idempotent state moves (FR-028, SC-003)
- **Decision**: PR/branch/commit rows are upserted keyed on `(workspace, repository, provider_id)` and carry
  `provider_updated_at`; an event older than the stored value does not overwrite fields. Automation derives the
  desired transition from the PR's **current stored state** (opened / draft→ready / merged / closed) rather than from the
  event name, then records applied transitions in `GitSyncReference.last_applied_event` (unique per
  `(reference, event_kind)`), so re-delivery, replay and merged-before-opened all yield one transition. The move is
  skipped when the item is already in a *completed*-group state (backward guard) or already in the target state.
  Row-level `select_for_update` on the work item serialises concurrent events.
- **Alternatives**: event-sourcing log replay (rejected: heavier than needed).

## R-08 Reference matching (FR-019/020)
- **Decision**: Regex `(?<![A-Za-z0-9_])([A-Za-z][A-Za-z0-9]{0,9})-(\d{1,9})(?![A-Za-z0-9_])` run case-insensitively on branch names
  (also on `/`/`_` separators), PR titles/bodies, commit messages. Candidates are batch-resolved with one query
  against `Project(workspace=…, identifier__in=…)` + `Issue.issue_objects(sequence_id__in…)` so `UTF-8` or unknown prefixes
  produce nothing and no error. Closing keyword detection: `\b(close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b[:\s]+` followed by an
  identifier. Edited PRs recompute the reference set; removed ones are flagged `is_current=False` (kept for history).
  Commit lists are capped at 20 per item in the read query.
- **Verification note**: project identifier length limit is confirmed from `Project.identifier` during implementation;
  the regex bound is a ceiling, not the rule.

## R-09 Attribution (FR-027)
- **Decision**: Resolver order: (1) active personal `GitSyncConnection` whose provider account id equals the event
  actor; (2) a single active workspace member whose verified email equals commit author email / provider public email
  (zero or >1 matches → skip, per spec Assumption); (3) per-workspace Git Sync bot. Result is used only as `actor_id` for
  `issue_activity` and notifications. Permissions are never evaluated as that user; the project's mapping alone decides
  what is applied. Resolution happens once per event and is reused across projects in a monorepo.
- **Bot**: `User(is_bot=True, bot_type="GIT_SYNC_BOT", is_password_autoset=True, unusable password)` created lazily per
  workspace on first connection, added as a `ProjectMember` (role Member, enough to change state) for each linked
  project. Billable-seat counting is done on `WorkspaceMember`; the bot gets **no** `WorkspaceMember` row of
  role-counting type unless required by queries, and `is_bot` is excluded from seat counts (verify
  in implementation; this repository has no billing code — the exclusion is expressed as `is_bot=False` filters in
  member-count helpers if present). Sign-in is impossible: `set_unusable_password()`, `is_active` True only for FK use,
  and auth adapters already reject `is_bot` (verify during implementation).

## R-10 Activity and notifications
- **Decision**: Reuse `issue_activity.delay(type="issue.activity.updated", requested_data, current_instance, issue_id,
  actor_id, project_id, epoch, origin="git_sync")`. `origin` is extended to carry `git_sync` with a link payload (PR url/
  title) stored in the activity `comment`/`new_identifier` text so the feed renders “moved WEB-123 to Done via !482”.
  A small `IssueActivity.verb` of `updated` and `field="state"` is kept so cycle analytics and notifications continue to
  work unchanged.
- **Alternatives**: a new activity type (rejected: would bypass analytics/notification code).

## R-11 PR summary comment (FR-031–034)
- **Decision**: One `GitSyncSummaryComment` per `(workspace, pull_request)` with `provider_comment_id`, `connection`
  and `fingerprint` (SHA-256 of rendered body). Refresh is a Celery task `refresh_summary_comment(pr_id)` scheduled via
  `apply_async(countdown=5)` guarded by a Redis `SET NX EX 5` key so bursts collapse into one run. Create-vs-edit is
  decided by DB row under `select_for_update`; the body carries a hidden marker `<!-- plane-git-sync:<workspace>:<pr> -->`
  so a lost DB row can be re-adopted rather than duplicated. A 404 on edit clears the id and recreates once.
  Disclosure rule: `repository.visibility == public` or item's project not linked to this repo ⇒ identifier + link
  only. Items > 10 render inside `<details>`. Triggers: PR delivery processing and `post_save`/activity hooks on
  Issue state/priority/assignee changes (through a lightweight lookup of references for the issue).
- **Alternatives**: update on every item change synchronously (rejected: provider rate limits).

## R-12 Create branch / draft PR (FR-035/036)
- **Decision**: Synchronous request-time provider calls through the shared client. Branch: read default branch SHA →
  create ref `<identifier>-<slug>` (lower-case, `[a-z0-9-]`, ≤ 60 chars). Draft PR requires the branch to exist and
  differ from default; if the provider refuses because there are no commits, return the provider message. Failures
  return a 4xx/502 JSON with a human message; because each action is a single mutating provider call, there is nothing
  partial to clean up (the PR action never creates the branch implicitly).
- **Alternatives**: async + polling (rejected: spec says one click with clear message).

## R-13 Visibility, permissions and roles (FR-009, FR-041, story 2.5)
- **Decision**: New permission classes composed from existing ones: workspace-admin for connection writes
  (`WorkSpaceAdminPermission`), workspace member for list, `ProjectAdminPermission` for links/automation, member+ for
  actions. Development-panel reads reuse the issue visibility path (`issue_hidden_from_guest` / the work-item queryset
  used by the issue detail endpoint) so guest-restricted items return 404/empty. Personal connection use by others is
  gated by `shared_with_workspace` in a single `Connection.usable_by(user)` helper used by every browse/link/action
  code path.

## R-14 Feature flag (FR-043)
- **Finding**: The checkout contains no workspace feature-flag service (spec assumed one exists); `useFlag`-style
  helpers are not present.
- **Decision**: Add `GitSyncWorkspaceSettings` (one row per workspace) with `enabled` (default `True` — self-managed 1.16
  default-on), `summary_comment_enabled` (default `True`) and default automation mappings for new links. A central
  `git_sync_enabled(workspace_id)` helper is called by every view, webhook processor and task; when false: 404 from
  endpoints, intake still verifies and acks but marks the delivery `skipped_disabled` (no processing, no outbound calls).
  If an external flag service is later introduced it plugs in behind the same helper.
- **Alternatives**: an env var (rejected: spec says workspace-level).

## R-15 Sync log and retention (FR-037–039)
- **Decision**: Two tables: `GitSyncDelivery` (inbound, doubles as intake store) and `GitSyncOutboundLog`. Outbound rows
  are written by the client wrapper after masking; bodies truncated at 2048 bytes. A Celery beat task
  `git_sync_cleanup` (daily) deletes rows older than 30 days, and Commit rows unreferenced and unlinked for 90 days
  (spec Assumption Q4). Sentry/logging: `log_exception` only receives connection id and exception class; payloads are
  never attached. Workspace admins see all; project admins are filtered to rows whose `repository_link.project` they
  administer.

## R-16 Legacy migration (FR-044, Story 8)
- **Finding**: Legacy models: `GithubRepository`, `GithubRepositorySync`, `GithubIssueSync`, `GithubCommentSync`,
  `WorkspaceIntegration`, `Integration` (github). `GithubRepository.repository_id` is a GitHub numeric id, repositories
  are per-project rows today, and `credentials` JSON holds tokens.
- **Decision**: Runtime service `legacy_migration.migrate_workspace(workspace)` invoked on first admin visit of Git
  Sync settings (guarded by `GitSyncWorkspaceSettings.legacy_migrated_at` and an advisory lock) inside one
  `transaction.atomic()`: create one `github.com` workspace connection from `WorkspaceIntegration` (marked
  `needs_reauthorization` because legacy credentials are an OAuth token not a GitHub App installation — credentials are
  copied encrypted only if still valid, never displayed), de-duplicate repositories by `(host, provider_id)`, create
  `RepositoryLink` per `GithubRepositorySync`. Legacy rows are not modified or deleted. Idempotent through
  `get_or_create` on those unique keys. The legacy settings page becomes read-only with a banner; removal is the next
  release. Not a Django data migration: the spec requires per-workspace, lazy, retry-on-next-visit semantics.
- **Alternatives**: eager RunPython over all workspaces (rejected: long lock, no per-workspace retry).

## R-17 Public API (FR-042)
- **Decision**: Under `/api/v1/workspaces/<slug>/…` following `plane/api/urls/*.py` patterns with API-key auth:
  `GET work-items/<id>/development/` (read-only, uses public API issue queryset for visibility),
  `GET|POST projects/<id>/git-sync/links/`. Same permission classes as the UI; OpenAPI annotations via the existing
  `plane/utils/openapi` helpers.

## R-18 Frontend
- **Decision**: Workspace settings page `Git Sync` (connections, sync log, summary toggle), project settings page `Git
  Sync` (links, automation, hide drafts), profile `Connections`, and a `Development` section inside the work-item detail
  sidebar. Data fetched with SWR through `packages/services/src/git-sync` (extends `APIService`), state in a MobX
  `GitSyncStore` under `apps/web/store/git-sync`. Strings in a new i18n namespace `git-sync` for all 22 locales
  (translate skill). Existing `components/integration/github` stays untouched except the read-only banner.

## R-19 Metrics (FR-045)
- **Decision**: Emit structured log events (`git_sync.metric` with `name`, `workspace_id`, `value`) via the existing
  logging setup and expose counts derivable from tables (connections, links, references, deliveries, latency =
  `processed_at − received_at` stored on the delivery). No new analytics backend.

## R-20 Rate limiting (FR-040)
- **Decision**: Redis token bucket per connection (50 calls/s) in `client.py`; 429/403-secondary-limit and 5xx retried with
  exponential backoff honoring `Retry-After`/`X-RateLimit-Reset` up to 5 attempts; Celery task-level retry for the rest, so
  inbound events are never lost (they are already persisted). Pagination helper caps at 5,000 items and returns a
  `truncated` flag for the UI notice.
