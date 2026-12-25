# Phase 0 Research: Git Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every item below is a decision taken from the specification and from what this repository already contains. Items marked **Confirm** change or narrow something a stakeholder might expect and should be reviewed before `/speckit-tasks`.

Each entry: **Decision** / **Rationale** / **Alternatives considered**.

## A. What the repository already provides (and where it falls short)

### R-01 Outbound-request protection

- **Decision**: All code-host traffic goes through one new client, `plane/utils/git_sync/http.py`, built on the existing `plane.utils.url_security` (`pinned_fetch`, `read_capped_body`) and `plane.utils.ip_address` (`resolve_and_validate`, `is_blocked_ip`). Two small extensions are made to those shared modules, both opt-in so webhook and link-unfurl callers behave exactly as today:
  1. `resolve_and_validate` gains a `policy` argument. The default policy is today's behaviour. A new `private_network_approved` policy allows RFC 1918 / IPv6 ULA addresses only, and still refuses loopback, link-local (including `169.254.169.254` and `fd00:ec2::254`), unspecified, multicast, CGNAT, and the IPv6 transition ranges already listed in `_BLOCKED_NETWORKS`.
  2. `_request_to_ip` / `pinned_fetch` gain a `verify` argument (default `True`) that accepts a CA bundle path, so a per-connection bundle can be used. `False` is rejected inside the Git Sync client; there is no code path that disables verification.
- **Rationale**: `pinned_fetch` already validates the address actually connected to (DNS pinning), disables ambient proxies and does not follow redirects, which is what FR-003 needs. But its existing `allowed_hosts` mechanism calls `resolve_and_validate(..., require_safe=False)`, which skips **every** check — an "approved" host name that resolves to `127.0.0.1` or the metadata address would be reached. FR-003 says those are always refused, so Git Sync must not reuse `allowed_hosts` as it stands.
- **Alternatives considered**: Passing `WEBHOOK_ALLOWED_HOSTS` / `WEBHOOK_ALLOWED_IPS` to Git Sync calls — rejected: those are operator allowlists for Plane's own internal services (the settings comment names Silo), and a workspace admin choosing a base URL would then be able to reach them. A separate HTTP stack (httpx) — rejected: duplicates the pinning logic that has already been hardened.

### R-02 Plane's own services as destinations

- **Decision**: The Git Sync client refuses a destination when (a) its host equals, or is a subdomain of, the request host, `WEB_URL`, `APP_BASE_URL`, `ADMIN_BASE_URL`, `SPACE_BASE_URL`, `LIVE_BASE_URL` or any `WEBHOOK_DISALLOWED_DOMAINS` entry (the same rule `WebhookSerializer` applies today), or (b) any resolved address equals an address that the configured database, Redis, RabbitMQ or object-storage host resolves to. Check (b) is evaluated at request time, per hop, and applies even to instance-approved private hosts.
- **Rationale**: On a self-managed install the API, Postgres, Redis, RabbitMQ and MinIO normally sit on the same private network as an internal GitLab. Approving a GitLab host must not make the neighbours reachable through a DNS change.
- **Alternatives considered**: Port allowlist — rejected, FR-002 requires any port. Blocking the whole subnet of Plane's services — rejected, it would block legitimately co-located code hosts.

### R-03 Plane Cloud versus self-managed

- **Decision**: `settings.IS_SELF_MANAGED` is the switch. When it is `False`: private-network destinations are refused regardless of the approved-host list, and non-TLS base URLs are refused. When `True`: approved private hosts are honoured and a non-TLS base URL needs `acknowledge_insecure_transport: true` on the request, recorded on the connection with who acknowledged it.
- **Rationale**: It is the only deployment-mode flag in the repository. It is hard-coded to `True` in `settings/common.py` in this (community) checkout, so the Cloud branches are exercised in tests with `override_settings`.
- **Alternatives considered**: A new `IS_CLOUD` setting — rejected as a second source of truth.

### R-04 Stored-secret encryption

- **Decision**: Reuse `plane.license.utils.encryption` (Fernet keyed from `SECRET_KEY`) through a thin Git Sync wrapper, `plane/utils/git_sync/secrets.py`, that **fails closed**: if encryption returns an empty string for a non-empty input the save is aborted; if decryption returns an empty string the connection is put in `needs_reauthorization` and the call fails with a clear message. Ciphertext columns are never included in any serializer; serializers are written with explicit field lists.
- **Rationale**: The spec assumes the existing facility is reused. `encrypt_data` / `decrypt_data` catch every exception and return `""`, which would silently store an empty credential or send an empty `Authorization` header. The wrapper removes that failure mode without changing the helper (changing its key derivation would invalidate every existing instance secret).
- **Alternatives considered**: New key and KDF for Git Sync — better cryptographic hygiene (the existing KDF uses a fixed salt), but it adds a second key to operate and back up; noted as a follow-up for the encryption helper as a whole, out of scope here.

### R-05 Instance settings and their secrets — **Confirm**

- **Decision**: New `git_sync_config_variables` in `plane/utils/instance_config_variables/core.py`, category `GIT_SYNC`, seeded by `configure_instance` like the others: `GIT_SYNC_GITHUB_APP_ID`, `GIT_SYNC_GITHUB_APP_SLUG`, `GIT_SYNC_GITHUB_APP_CLIENT_ID`, `GIT_SYNC_GITHUB_APP_CLIENT_SECRET`*, `GIT_SYNC_GITHUB_APP_PRIVATE_KEY`*, `GIT_SYNC_GITHUB_APP_WEBHOOK_SECRET`*, `GIT_SYNC_GITLAB_OAUTH_CLIENT_ID`, `GIT_SYNC_GITLAB_OAUTH_CLIENT_SECRET`*, `GIT_SYNC_APPROVED_PRIVATE_HOSTS`, `GIT_SYNC_DEFAULT_ENABLED` (* = `is_encrypted`). They are edited through the existing instance-admin configuration endpoint. `InstanceConfigurationSerializer` is changed so that encrypted keys in the `GIT_SYNC` category are returned as an empty value plus `is_set`, never decrypted.
- **Rationale**: FR-050 puts these in instance settings and says they follow FR-007 (never returned after saving). Today `InstanceConfigurationSerializer.to_representation` decrypts every encrypted value and returns it to the admin UI, and the GET response is cached for two hours. That existing behaviour for other categories is left alone (out of scope), but the Git Sync keys must not inherit it.
- Git Sync reads these values straight from `InstanceConfiguration` (not through `get_configuration_value`, which falls back to environment variables when `SKIP_ENV_VAR=0`), so that approving a host never needs an environment change or restart (SC-001).
- `GIT_SYNC_APPROVED_PRIVATE_HOSTS` is a comma-separated list of exact `host` or `host:port` entries. No wildcards, no CIDR ranges.
- **Alternatives considered**: Environment variables — rejected by SC-001. A dedicated model for approved hosts — unnecessary for a short list.

### R-06 Feature switch — **Confirm**

- **Decision**: There is no feature-flag mechanism in this repository (the spec assumed one). The switch is implemented as `GitSyncWorkspaceSettings.is_enabled` (nullable) falling back to the instance value `GIT_SYNC_DEFAULT_ENABLED` (seeded `"1"` when `IS_SELF_MANAGED`, `"0"` otherwise). Instance administrators set the per-workspace value from the admin app's workspace screen. One helper, `git_sync_enabled(workspace)`, is the only place the rule lives; a DRF permission class applies it to every Git Sync view, and the inbound endpoint and tasks call it directly.
- **Rationale**: Satisfies FR-049 and the rollout plan (Cloud beta per workspace, on by default in self-managed) with the smallest surface.
- **Alternatives considered**: Environment-only flag — not per workspace. A general feature-flag framework — out of scope.

### R-07 Roles and work-item visibility

- **Decision**: Reuse `allow_permission` / `ROLE` from `plane.app.permissions` for role gates, and `guest_cannot_view_issue` / `visible_issue_q` (currently in `plane/api/views/issue.py`) for work-item visibility; the two helpers move to `plane/utils/permissions/issue.py` and are re-exported so both the app and public API views import the same code. All Git Sync authorization decisions that are more specific than a role (who may use a connection, who may see a log entry) live in one module, `plane/utils/git_sync/access.py`, called by both `plane/app` and `plane/api` views.
- **Rationale**: FR-020 and FR-029 require the public API to follow exactly the app's rules. The repository carries comments about permission copies "that must not drift"; a single policy module avoids creating another pair.
- Note: `allow_permission` at project level also admits a workspace admin who is an active member of the project with any role. Git Sync keeps that existing meaning of "project admin".

### R-08 Bot user — **Confirm**

- **Decision**: One `User` per workspace with `is_bot=True`, `bot_type=BotTypeEnum.GIT_SYNC` (new enum value), unusable password, non-deliverable address. It gets **no** `WorkspaceMember`, `ProjectMember` or `APIToken` rows. Its authority exists only inside the automation service, which, before each write, re-checks that an active repository link exists for the item's project on the receiving connection and writes nothing but the item's state.
- **Rationale**: FR-036 asks for least access and for access to disappear with the last link. Plane's roles are coarse (5/15/20); giving the bot a `ProjectMember` row at role 15 would let anything that ever authenticates as it do far more than change state, and would add it to member lists, assignee pickers and seat counts. Deriving access from links makes revocation automatic. Sign-in is already refused for bot users in `authentication/adapter/base.py`; API-token creation for the bot is additionally refused and covered by a test.
- **Alternatives considered**: `ProjectMember` at Admin (PRD) or Member — rejected for the reasons above.

### R-09 Legacy integration data — **Confirm**

- **Decision**: The legacy models (`Integration`, `WorkspaceIntegration`, `GithubRepository`, `GithubRepositorySync`, …) still exist but the backend endpoints that the web page calls (`/api/integrations/`, `/api/workspaces/<slug>/workspace-integrations/`) are no longer routed. Conversion therefore reads the tables directly:
  - one `GitSyncConnection` (github.com, workspace kind) per `WorkspaceIntegration` whose integration provider is `github`, **always created in `needs_reauthorization`**;
  - one `GitSyncRepositoryLink` per `GithubRepositorySync`, created in `pending_verification`, carrying the legacy repository id/owner/name as *unverified hints*;
  - a `GitSyncLegacyConversion` row (unique per workspace) plus `legacy_source_id` unique columns make it idempotent and safe under concurrent first-opens;
  - legacy rows are not modified or deleted (removal is 1.17).
  When an admin completes the verified installation flow for that connection, each pending link is confirmed against the code host by provider repository id (FR-017) and becomes `active`, or is flagged `needs_attention` if the installation cannot reach it.
- **Rationale**: FR-052 requires no loss of associations and "needs re-authorization rather than guessing". Legacy installation identifiers were recorded without the proof of control FR-008 now requires, and the legacy GitHub App is not necessarily the App configured for Git Sync, so treating them as live would launder an unverified binding. Legacy `credentials` JSON and API tokens are not copied anywhere.
- **Alternatives considered**: Probe each legacy installation with the new App and activate on success — rejected: it proves the App is installed, not that this workspace's admin controls it.
- The web integrations page (`settings/(workspace)/integrations/page.tsx`) gets the read-only banner and stops offering legacy actions.

### R-10 Test frameworks

- **Decision**: Backend tests use pytest under `apps/api/plane/tests` (`unit/` and `contract/app`, `contract/api`), run through `docker-compose-test.yml`. Frontend unit tests use vitest where it already exists: the API service class goes in `packages/services` (vitest present) and reusable presentational pieces in `packages/blocks` (vitest present). `apps/web` and `apps/admin` have no unit-test runner; their pages, MobX stores and wiring are covered by `pnpm check` (types, lint, format) and by the quickstart scenarios.
- **Rationale**: AGENTS.md: "All features require unit tests, use existing test framework per package". Adding a runner to `apps/web` is a separate decision.

## B. Design decisions

### R-11 Module layout

- **Decision**: Models in `plane/db/models/git_sync.py` (one migration, `0126_git_sync`); domain logic in a package `plane/utils/git_sync/`; Celery tasks in `plane/bgtasks/git_sync_*.py`; session API in `plane/app/views/git_sync/` + `plane/app/urls/git_sync.py`; public API in `plane/api/views/git_sync.py` + `plane/api/urls/git_sync.py`; inbound endpoints in `plane/app/views/git_sync/inbound.py`.
- **Rationale**: Mirrors how webhooks, exporters and other features are laid out. No new Django app, no new service.

### R-12 Provider abstraction

- **Decision**: A small `Provider` interface with two implementations (`github.py`, `gitlab.py`) covering: diagnostics for *Test connection*; list/search repositories; fetch one repository by provider id; verify inbound delivery; normalise a delivery into provider-neutral events; create branch; create draft PR/MR; create/update/delete a comment; register/delete a repository hook (GitLab); look up an account's attested e-mail addresses. Everything above the interface is provider-neutral.
- **Rationale**: Four connection types reduce to two APIs with different base URLs and auth.
- **Alternatives considered**: PyGithub / python-gitlab — rejected: they bring their own HTTP stacks, which would bypass R-01.

### R-13 Authentication to the code host

| Connection type | Credential stored (encrypted) | How calls are authenticated |
|---|---|---|
| github.com, workspace | installation id (not secret) | App JWT (RS256, PyJWT + cryptography, both already dependencies) → installation token |
| GitHub Enterprise Server | App id, App private key, installation id | same, against `<base>/api/v3` |
| gitlab.com / self-managed, workspace | group or personal access token | `PRIVATE-TOKEN` header |
| github.com, personal | user access + refresh token from the Plane GitHub App's user authorization | `Authorization: Bearer`; the App must be installed on the account that owns the repository |
| gitlab.com, personal | OAuth access + refresh token (PKCE), scope `api` | `Authorization: Bearer` |

- Installation tokens are cached in Redis **encrypted**, with a TTL shorter than their lifetime.
- **Rationale for github.com personal connections using the GitHub App's user authorization rather than a classic OAuth app**: classic OAuth needs the `repo` scope (everything the user can reach) plus hook administration, and would need per-repository webhooks, contradicting FR-021's single shared github.com address. With App user tokens, access is bounded by the App's permissions *and* by where the App is installed, and events keep arriving at the shared address by installation. FR-050's "github.com authorization application" is therefore the App's own client id/secret. **Confirm.**
- gitlab.com has no scope narrower than `api` for notes, branches, merge requests and hooks; this is stated on the consent screen.
- Exact endpoint paths, required App permissions and header names are verified against the providers' current documentation during implementation (see R-27).

### R-14 Proving control of a github.com installation (FR-008)

- **Decision**: *Start* (workspace admin, session) creates a single-use state bound to user id, workspace id and purpose, valid 10 minutes, and redirects to the App's installation page. The App is configured to request user authorization during installation, so the callback carries `installation_id`, `code` and `state`. The callback requires: an authenticated session whose user is the state's user; that user is still a workspace admin; the state is consumed atomically; the `code` exchanges for a user token; the installation appears among that user's installations; and the user controls the account (the installation's account is the user, or the user is an owner/admin of the organization). Only then is the installation id written. A request carrying only `installation_id` (no valid state and code) is rejected and logged.
- **Rationale**: GitHub's setup URL can be opened by anyone with any `installation_id`; the state proves who started, the code proves who finished, and the provider lookup proves control.
- The same installation may be attached to several workspaces, each through its own verified flow.

### R-15 Authorization state (FR-008, FR-013)

- **Decision**: State is a 256-bit random token; only its SHA-256 is stored, in the Django cache (Redis), with `{user_id, workspace_id, purpose, pkce_verifier}` and a 10-minute TTL. Consumption uses an atomic delete so a state works once. The callback also requires the session user to equal `user_id`. Any mismatch produces one generic error and stores nothing.
- **Rationale**: The existing `validate_oauth_state` keeps state in the session, which binds it to the browser but has no expiry and no purpose/workspace binding.

### R-16 Inbound deliveries

- **Decision**:
  - Addresses: `POST /api/git-sync/inbound/github/` (github.com, shared) and `POST /api/git-sync/inbound/<inbound_key>/` (GHES, GitLab; `inbound_key` is a random 128-bit value distinct from the connection's primary key).
  - Order of work in the view: size check (`Content-Length`, then actual length, against `GIT_SYNC_MAX_DELIVERY_BYTES`, default 3 MB) → throttle (per source IP and per address) → authenticate → feature switch → store → enqueue → `202`.
  - Authentication: GitHub — HMAC-SHA256 of the raw body against `X-Hub-Signature-256`; GitLab — `X-Gitlab-Token` against the secret; both with `hmac.compare_digest`. For an unknown `inbound_key` the same comparison runs against a fixed dummy secret, and the response (status, body, headers) is identical to a bad-secret response.
  - github.com: the installation id is read from the authenticated body; one delivery row is created per connection holding that installation. Events for an installation no connection holds are acknowledged and dropped.
  - De-duplication: unique `(connection, provider_delivery_id)`; the id is `X-GitHub-Delivery` or GitLab's delivery UUID header, falling back to a SHA-256 of the body when the header is absent. A duplicate returns the same `202` and enqueues nothing.
  - The view does no provider calls and no reference parsing; SC-003 (1 s) is met by doing one indexed lookup, one HMAC and one insert.
- **Rationale**: FR-021–FR-024. Nothing is stored before authentication (FR-022).
- The repository an event concerns is resolved as `(connection.workspace, connection's host, provider repository id)`; URLs and host names inside the body are ignored (FR-023).

### R-17 Processing pipeline and workspace isolation

- **Decision**: `process_delivery(delivery_id)` (Celery): normalise → upsert `GitSyncRepository` (unique per `workspace, host, provider_repo_id`) and branch / PR / commit rows under it → load **active links of the receiving connection** for that repository → resolve references against those links' projects only → store references → run automation → schedule the summary comment. Repository rows and all activity under them are per workspace, so two workspaces linking the same repository share nothing (FR-025).
- Ordering: PR rows keep the provider's `updated_at`; an older event never overwrites a newer row, and `merged` is terminal. Per-PR processing takes a row lock.
- Bounds: at most 50 distinct references per text field set and 250 commits per push are examined (constants in `plane/utils/git_sync/limits.py`); the remainder is counted in the log entry. Tasks have Celery time limits; failures retry with backoff at most 5 times and then mark the delivery `failed`.
- **Alternatives considered**: One instance-wide repository row (PRD) — rejected, see spec assumptions.

### R-18 Reference parsing and resolution

- **Decision**: A single regular expression finds `<IDENT>-<number>` tokens (identifier length bounded to Plane's project identifier limit, word-boundary anchored, case-insensitive) and whether a closing keyword immediately precedes them. Candidate identifiers are intersected with the identifiers of the linked projects *before* any work-item query, so `UTF-8` or an identifier from an unlinked project never reaches the database as a lookup and produces no observable difference (FR-027). Archived and deleted items are excluded. Resolution is by `(project_id, sequence_id)`; if an item has moved projects, it resolves only through its current project, and only if that project is linked.
- **Rationale**: FR-026, FR-027, edge cases "identifier collisions" and "item moved".

### R-19 Attribution (FR-033, FR-034, FR-038)

- **Decision**: The acting account is the provider account id of the event's authenticated actor (GitHub `sender`, or `merged_by` for merges; GitLab event `user`). Commit author/committer fields are never read for attribution. Then, in order:
  1. a personal connection in this workspace, on the same host, whose `provider_account_id` equals that id;
  2. if the connection has e-mail matching enabled: the addresses the code host returns for that account id through its users API (never from the delivery body), compared case-insensitively to `User.email` where `is_email_verified` is true; exactly one match is required;
  3. otherwise the bot.
  A matched user is used only if they are an active, non-bot user, an active workspace member and an active member of the item's project with role ≥ Member; otherwise the bot acts and the provider login is recorded as text.
- "Identified as a member of the project" (FR-038) means steps 1–2 produced such a user.
- **Rationale**: SC-004. A host's users API only exposes addresses it has verified (public profile e-mail; primary e-mail to administrator tokens on self-managed GitLab), which is the "attested" property the spec asks for. **Confirm** that relying on the public profile e-mail is acceptable — engineers who hide their e-mail and have no personal connection will be attributed to the bot.
- Residual risk recorded: whoever holds a connection's webhook secret (its workspace admins, or the code host's administrators) can forge deliveries on that connection, including the acting account id. The effect is confined to that connection's links, and every such change is marked as Git Sync in the activity feed.

### R-20 Applying state changes

- **Decision**: `plane/utils/git_sync/automation.py` computes, per `(work item, source object, trigger)`, at most one transition. It inserts a `GitSyncTransition` row first, under a unique key `(issue, source_type, source_id, trigger, occurred_at)` where `occurred_at` is the provider's timestamp for that transition; a conflict means "already done" and nothing else happens. Then, inside the same transaction, it updates `Issue.state` and enqueues the existing `issue_activity` task (which also drives notifications), with `actor_id` set to the resolved actor and `origin` set so the activity is marked as Git Sync; `GitSyncTransition` stores the PR/commit link and provider login that the activity feed renders.
- Guards before writing: active link on the receiving connection for the item's project; mapped state is live and belongs to that project; current state group is not `completed` when the target is non-completed (FR-037); FR-038 rule for public repositories.
- Closing keywords use the link's *PR merged* mapping. If it is unmapped, nothing moves. **Confirm.**
- When a state is deleted (`StateViewSet.destroy`), mappings pointing at it are cleared and flagged `needs_attention`; automation also re-checks at run time.
- **Rationale**: SC-005 — idempotency is keyed on what happened, not on the delivery id, so re-delivery, replay and two connections reporting the same event converge.

### R-21 Summary comment

- **Decision**: One `GitSyncSummaryComment` row per pull request (pull requests are already per workspace), with a unique constraint. Updates are requested by setting a Redis marker and scheduling `sync_summary_comment(pr_id)` with a 5-second countdown; the task takes a row lock, recomputes the body from current data, and skips the call if the body hash is unchanged. A hidden marker line identifies the comment so that a create that succeeded remotely but failed locally is found and adopted instead of duplicated. Item changes in Plane (state, title, priority, assignees, archive, delete) schedule the same task for every open PR referencing the item.
- Which connection writes: the connection of the earliest-created active link, among the links whose projects have resolved references on the PR.
- Content per item is decided by the item's own link: full details only if the repository's last known visibility is `private`/`internal`, or the link has `public_details_opt_in`. `unknown` is treated as public. Visibility is refreshed from repository events and at each write.
- Neutralisation: every Plane-originated string is collapsed to one line, stripped of control and bidirectional characters, truncated, and then every character that is not a Unicode letter, digit or space is emitted as a numeric character reference. This prevents mentions, autolinks, images, formatting and — on GitLab — quick actions, which are executed with the comment author's rights when a line begins with `/`. Fixture tests cover both providers' markup.
- More than 10 items: the list is wrapped in a collapsed block. No references left: the comment is replaced with a one-line "no work items referenced" body.
- Workspace switch off (FR-042): the task exits before any call.
- **Rationale**: FR-039–FR-042, SC-008, SC-009. If two workspaces link the same repository, each maintains its own single comment; "exactly one" is per workspace.

### R-22 Branch and draft-PR actions

- **Decision**: Branch name = lower-cased identifier + `-` + slug of the title, restricted to `[a-z0-9-]`, runs collapsed, trimmed, at most 100 characters, never empty after the identifier, and checked against Git's ref rules; an existing name gets a numeric suffix. The base is always the repository's default branch as reported by the code host at call time. Draft PR: GitHub draft pull request; GitLab merge request with the `Draft:` prefix. If the host refuses (for example, no commits on the branch yet), its message is shown after redaction.
- Permission: the caller must be able to edit the work item (project role ≥ Member, and for guests-turned-members the usual visibility rule); the link must belong to the item's project and be active. Throttle: `UserRateThrottle` subclass, scope `git_sync_action`, 10/minute per user. Each call is logged with `requested_by`.
- **Rationale**: FR-043, FR-044, SC-010.

### R-23 Outbound-call discipline

- **Decision**: The client (R-01) additionally:
  - builds every URL from the connection's stored base origin; credentials are attached only when scheme, host and port equal that origin (FR-004);
  - follows at most 3 redirects, re-validating each hop, dropping credentials on any origin change;
  - follows pagination links only on the same origin, up to a page cap;
  - enforces 50 requests/second per connection with a Redis token bucket; connect timeout 5 s, read timeout 15 s; response bodies read through `read_capped_body`;
  - honours `Retry-After` and rate-limit reset headers by re-scheduling background work (bounded attempts) and by failing interactive calls with a retry hint;
  - on `401`/`403` indicating revoked or expired credentials, marks the connection `needs_reauthorization`;
  - writes a redacted log entry for every call.
- Changing `base_url` (any change to scheme, host or port) requires credentials in the same request; stored ciphertext is cleared first (FR-005).
- **Rationale**: FR-003, FR-004, FR-053.

### R-24 Sync log and redaction

- **Decision**: `GitSyncLogEntry` (inbound and outbound rows) written only through `plane/utils/git_sync/redaction.py`, which: drops a denylist of header names (authorization, proxy-authorization, cookie, set-cookie, private-token, job-token, x-gitlab-token, x-hub-signature, x-hub-signature-256, x-api-key and anything containing `token`, `secret` or `signature`); removes user-info and scrubs credential-like query parameters from URLs; replaces known token formats, PEM blocks and JWT-shaped strings in bodies; and replaces any literal occurrence of the connection's own current secrets. Response bodies are truncated to 2 KB after redaction and stored as text. The same function is applied to exception messages before they are logged or sent to error reporting.
- Inbound payloads are stored on the delivery row, redacted the same way, and returned only to workspace admins. Project admins get entries whose `project_ids` include a project they administer, without payload and without repository-wide data for other projects.
- Retention: a daily task in `cleanup_task.py` style deletes log entries and deliveries older than 30 days (hard delete); another deletes repositories (with branches, PRs, commits, references) that have had no link for 90 days.
- **Rationale**: FR-045–FR-048, FR-054, SC-006.

### R-25 Test connection

- **Decision**: Synchronous, admin-only (or owner-only for personal), at most 3 diagnostic calls with a short total timeout, each reported as `{name, status, elapsed_ms, body_excerpt}`; the excerpt is redacted, capped at 2 KB and returned as a JSON string that the UI renders in a text node. It can be run on unsaved values (create form) or on a saved connection; when the base URL of a saved connection differs, credentials must be supplied (R-23). Throttled per user.
- **Rationale**: FR-006. This endpoint is the one place a user can point Plane at an address and read part of the answer, so it gets the full destination policy, the per-hop checks, a throttle and an inert rendering path.

### R-26 Workspace default mappings (FR-051)

- **Decision**: Defaults are stored as *event → state group* (backlog, unstarted, started, completed, cancelled). When a link is created, each default resolves to the project's first state in that group by sequence; if none exists the event is left unmapped.
- **Rationale**: States belong to projects, so a workspace-level default cannot name a state.

### R-27 Things to verify against provider documentation during implementation

Planning was done without network access to provider documentation. Before coding each item, check the current docs for the supported versions (github.com, GHES 3.x in support, gitlab.com, self-managed GitLab in support):

- GitHub: the user-authorization-during-installation callback parameters; the endpoint and App permission used to confirm that a user is an owner of the installing organization; draft-PR availability on GHES plans.
- GitLab: name of the delivery-identifier header on the oldest supported version; which user e-mail fields non-administrator tokens can read; project-hook API fields; quick-action handling in notes created through the API.
- Both: rate-limit response headers; comment-markup behaviour for numeric character references.

### R-28 New dependencies

- **Decision**: None. `requests`, `PyJWT`, `cryptography`, `redis`, `celery` and DRF are already pinned in `apps/api/pyproject.toml`; frontend work uses packages already in the workspace catalog.

## C. Open items for stakeholders

Carried forward from the spec's "should be confirmed" list, plus those raised here:

1. R-05 — Git Sync instance secrets are write-only in the admin UI (other categories are still returned decrypted today).
2. R-06 — the feature switch is a new per-workspace setting; there was no existing mechanism.
3. R-08 — the bot has no membership rows at all.
4. R-09 — every converted legacy connection starts in "needs re-authorization"; links are preserved but do not sync until the verified install is completed.
5. R-13 — github.com personal connections use the GitHub App's user authorization and require the App on the repository owner's account.
6. R-19 — e-mail attribution depends on what the code host's users API exposes.
7. R-20 — closing keywords do nothing when *PR merged* is unmapped.
