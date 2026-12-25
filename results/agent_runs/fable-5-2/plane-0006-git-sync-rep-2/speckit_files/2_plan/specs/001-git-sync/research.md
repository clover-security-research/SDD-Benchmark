# Phase 0 Research: Git Sync — GitHub & GitLab Development Integration

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every open point was decided here, with the reasoning and the alternatives. Entries marked **⚑ review** change something a reader of the spec might not expect and should be confirmed by the PM / eng lead before `/speckit-implement`.

No `NEEDS CLARIFICATION` items remain in the plan's Technical Context.

## What the repository already provides (verified by reading the code)

| Capability the spec assumes | What exists | Consequence for the plan |
|---|---|---|
| Outbound-request safety layer | `apps/api/plane/utils/ip_address.py` (`is_blocked_ip`, `resolve_and_validate`) and `apps/api/plane/utils/url_security.py` (`pinned_fetch`, `pinned_fetch_following_redirects`, `read_capped_body`). Pins the socket to the validated IP, disables ambient proxies, never auto-follows redirects. | Reused. Two gaps: a host in `allowed_hosts` skips **every** address check (loopback and metadata included), and `verify=True` is hard-coded so a per-connection CA bundle cannot be passed. See R1, R3. |
| Encrypted secret storage | `apps/api/plane/license/utils/encryption.py` (`encrypt_data` / `decrypt_data`, Fernet keyed from `SECRET_KEY`). Both swallow exceptions and return `""`. | Reused through a thin wrapper that fails closed. See R4. |
| Instance settings | `InstanceConfiguration` (key / value / category / `is_encrypted`), `plane/utils/instance_config_variables/core.py`, `get_configuration_value`, `InstanceConfigurationEndpoint` guarded by `InstanceAdminPermission`; admin app pages under `apps/admin/app/(all)/(dashboard)/`. | Reused for the github.com app, the OAuth apps and the trusted-host list. See R2, R9. |
| Background processing | Celery 5.5 with RabbitMQ, `shared_task` modules in `plane/bgtasks/`, beat schedule in `plane/celery.py`, `CELERY_IMPORTS` in `settings/common.py`, retention helpers in `bgtasks/cleanup_task.py`. | Reused. |
| Activity / notification pipeline | `plane/bgtasks/issue_activities_task.py::issue_activity` is the single entry point that writes `IssueActivity`, notifications and outbound webhooks. `IssueActivity` has no field for an external origin. | Reused and extended. See R12. |
| Bot users | `User.is_bot`, `User.bot_type`, `BotTypeEnum` (only `WORKSPACE_SEED`); interactive login is refused for bots in `authentication/adapter/base.py`; seat and member listings filter `member__is_bot=False`. | Reused. See R11. |
| Roles and work-item visibility | `allow_permission`, `ROLE`, `issue_hidden_from_guest` in `plane/app/permissions/base.py`; DRF permission classes for the public API in `plane/utils/permissions/`. | Reused unchanged. |
| **Feature flags** | **Nothing.** There is no flag model, helper or decorator in `apps/api`; the web app has no flag hook either. | The spec's assumption is wrong for this repository. A minimal per-workspace switch is part of this feature. See R8. |
| **"Plane Cloud" signal** | `settings.IS_SELF_MANAGED = True` is a constant in `settings/common.py`; it is exposed to clients as `is_self_managed`. | Used as the cloud/self-managed switch for the outbound policy. See R1. |
| Legacy GitHub integration | Models only: `Integration`, `WorkspaceIntegration`, `GithubRepository`, `GithubRepositorySync` (`credentials` is a plain `JSONField`), `GithubIssueSync`, `GithubCommentSync`. No API routes reference them any more; `apps/web` still has the page `settings/(workspace)/integrations/page.tsx` and `services/integrations/github.service.ts` calling routes that no longer exist. | Migration reads the models directly. See R15. |
| Frontend tests | `vitest` exists only in `packages/blocks`, `packages/editor`, `packages/codemods`, `packages/services`, `apps/live`. `apps/web` and `apps/admin` have no test runner. | Pure frontend logic that needs tests goes in `packages/utils` / `packages/services`; `apps/web` is covered by `pnpm check` and the API contract tests. See R17. |

---

## R1 — Outbound-destination policy (FR-004, D1)

**Decision**: One module, `plane/utils/git_sync/outbound.py`, is the only code allowed to open a socket for Git Sync. Every call — test, browse, write-back, webhook registration, OAuth token exchange, redirect hop, next-page link — goes through it. It classifies the **resolved address** into three tiers and pins the connection to that address with the existing `PinnedIPAdapter`:

1. **Never** — loopback, link-local (incl. `169.254.169.254`, `fe80::/10`), unspecified, multicast, broadcast, the IPv6 transition ranges that embed one of those, and the cloud-metadata names/addresses (`fd00:ec2::254`, `100.100.100.200`, `metadata.google.internal`). Refused even when the host is trusted.
2. **Private/internal** — everything else `is_blocked_ip` flags (RFC 1918, CGNAT, ULA, reserved). Allowed only if `settings.IS_SELF_MANAGED` is true **and** the host name or the resolved address matches the instance's trusted list (R2).
3. **Public** — allowed.

A refusal raises `OutboundDestinationRefused(reason_code, host)`; the API turns it into a 400 with a fixed message per reason code telling the workspace admin to ask an instance admin to trust the host (FR-004 last bullet). The message never contains response data.

**Rationale**: `pinned_fetch(allowed_hosts=…)` skips the block check completely for a trusted name, so a trusted host that resolves (or is later repointed) to `127.0.0.1` or the metadata service would be reachable. The spec requires those to be refused always. Building on `resolve_and_validate(require_safe=False)` + our own tier check + `_request_to_ip` keeps the DNS-rebinding protection and adds the missing tier.

**Alternatives considered**:
- *Call `pinned_fetch` with `WEBHOOK_ALLOWED_HOSTS` / `WEBHOOK_ALLOWED_IPS`*: rejected — needs environment variables and a restart (the friction D1 removes), and it inherits the skip-all-checks behaviour.
- *Change `pinned_fetch` itself*: rejected for this feature — it is shared with webhook delivery and link unfurling, whose behaviour is covered by existing tests (`test_url_security.py`, `test_ssrf_advisories.py`). The only change to the shared module is additive (R3).
- *Validate the base URL once when the connection is saved*: rejected — DNS can change afterwards; the check must happen at connect time on every call.

**Redirects and pagination**: redirects are followed manually, at most 3 hops, only when the target has the same scheme, host and port as the connection's base URL (for github.com: `api.github.com` / `github.com`; for gitlab.com: `gitlab.com`). A cross-origin `Location` or `Link: rel="next"` is not followed, no credential is sent, and the refusal is written to the sync log. `Authorization` is attached by the client only after the origin check (R5).

**Plain HTTP**: a `http://` base URL is refused unless the connection has `insecure_http_acknowledged=true`; `https → http` redirects are never followed.

## R2 — Trusted private hosts are instance settings, editable at run time (FR-004, FR-056, SC-001)

**Decision**: Two new `InstanceConfiguration` keys in category `GIT_SYNC`: `GIT_SYNC_TRUSTED_HOSTS` (comma-separated exact host names, lower-cased, no wildcards) and `GIT_SYNC_TRUSTED_NETWORKS` (comma-separated CIDRs). They are read from the database on every outbound call through a 30-second Redis-cached helper, and are edited on a new instance-admin page (`apps/admin/app/(all)/(dashboard)/git-sync/`) through the existing `InstanceConfigurationEndpoint`. Entries are validated when saved: a CIDR that overlaps a "never" range, a prefix shorter than `/8` (IPv4) or `/32` (IPv6), a wildcard, or a non-host string is rejected.

Unlike other configuration keys these two are **always** read from the database, not from the environment, regardless of `SKIP_ENV_VAR` — otherwise the "no host change, no restart" requirement would not hold. When `IS_SELF_MANAGED` is false the list is ignored entirely.

**Rationale**: satisfies D1 with the mechanism the instance admin already uses for every other integration setting.

**Alternatives considered**: a dedicated model with one row per host (nicer audit trail, but a new admin API and migration for a list that will hold a handful of entries); trusting per workspace (rejected — it would let a workspace admin decide what the instance can reach, which is exactly what D1 forbids).

## R3 — Per-connection CA bundle (FR-003)

**Decision**: The bundle is stored as PEM text on the connection (not a secret). On upload it must parse with `cryptography.x509.load_pem_x509_certificates`, be ≤ 64 KB, contain 1–20 certificates and nothing else (no private keys). At request time the client builds `ssl.create_default_context()` and adds the bundle with `load_verify_locations(cadata=…)`; `PinnedIPAdapter` gets an optional `ssl_context` argument passed to the pool manager. `check_hostname` and `CERT_REQUIRED` stay on; there is no code path that passes `verify=False`.

**Rationale**: the only change to the shared `url_security.py` is one optional keyword with the old behaviour as default.

**Alternatives considered**: writing the bundle to a temp file and passing `verify=<path>` (works, but leaves files on worker disks); a global `REQUESTS_CA_BUNDLE` (affects every tenant and needs a restart).

## R4 — Secret storage (FR-009)

**Decision**: Tokens, private keys, refresh tokens, OAuth client secrets and webhook secrets live in dedicated `TextField`s holding Fernet ciphertext produced by `plane.license.utils.encryption`. A wrapper, `plane/utils/git_sync/secrets.py`, raises `SecretStorageError` when encryption of a non-empty value returns `""` or decryption fails, so a bad key can never silently store or use an empty credential. The fields are absent from every serializer (`fields` is an explicit allow-list; serializers never use `"__all__"`), from model `__str__`/`__repr__`, and from the data passed to Celery tasks (tasks receive ids and load secrets themselves).

Webhook secrets must be recoverable (GitHub signs with HMAC-SHA256 over the body), so they are encrypted, not hashed. The plaintext appears exactly once, in the response to the request that generated it.

**Rationale**: reuses what instance secrets already use; avoids the existing pattern of the `Webhook.secret_key` plain `CharField`, which the regression test `test_webhook_secret_key_scope_app.py` shows has leaked through a serializer before.

**Alternatives considered**: a new KMS/envelope scheme (out of proportion for v1, and no KMS dependency exists in the repo); hashing the GitLab token only (two mechanisms for one concept).

## R5 — Credentials are bound to the origin they were saved for (FR-010)

**Decision**: When credentials are saved, the connection records `credential_origin` (`scheme://host:port`, normalised). The outbound client refuses to attach credentials to any request whose origin differs. `PATCH` of `base_url` without a complete new set of credentials in the same request is a 400, and on success the old ciphertext is overwritten. The serializer also treats `ca_bundle` and `insecure_http_acknowledged` changes the same way when they weaken transport (https → http).

**Rationale**: two independent checks (API validation and the client) so a future endpoint that forgets the first cannot exfiltrate a stored token to a new host.

## R6 — Provider authentication models (FR-001, FR-008, FR-011, FR-014)

**Decision**:

| Variant | Credential | How webhooks are registered |
|---|---|---|
| GitHub github.com (workspace) | Instance-level GitHub App (`GIT_SYNC_GITHUB_APP_ID`, `_APP_SLUG`, `_APP_PRIVATE_KEY`, `_APP_WEBHOOK_SECRET`, `_APP_CLIENT_ID`, `_APP_CLIENT_SECRET`). Connection stores only the installation id and account. Installation tokens are minted on demand from an app JWT (PyJWT is already a dependency) and cached in Redis for at most 50 minutes. | The app's single webhook → shared address. |
| GitHub Enterprise Server (workspace) | Customer-registered GitHub App: app id + private key, optional OAuth client id/secret (for personal connections on that host). | `PATCH /app/hook/config` with the app JWT sets the URL and the Plane-generated secret. If refused, the UI shows the URL and secret to paste. |
| GitLab gitlab.com / self-managed (workspace) | Group or personal access token; optional OAuth application id/secret on self-managed (for personal connections). | Group hook when the token allows it; otherwise a project hook is created when each repository is linked; otherwise manual instructions. |
| Personal (any host) | OAuth authorization-code flow with PKCE. See R7. | Repository hook created at link time, only for shared connections. |

FR-001 says the GHES admin "enters … webhook secret" while FR-007 says Plane generates the secret and shows it once. **Resolution**: Plane's generated secret is authoritative; it is pushed to the app automatically, and shown once for manual entry if that fails. The admin never types a secret into Plane.

**github.com installation proof (FR-011)**: the app is configured with "Request user authorization (OAuth) during installation". The *Add connection* button calls an endpoint that stores a single-use state (R7) and redirects to `https://github.com/apps/<slug>/installations/new?state=…`. The callback receives `code`, `installation_id`, `state`. Plane exchanges `code` for a user token, calls `GET /user/installations` with it, and attaches the installation only if `installation_id` is in that list. The `installation_id` query parameter by itself is never trusted; the user token is discarded after the check. The same installation may be attached to more than one workspace, each time with its own proof.

**Alternatives considered**: PATs for GitHub (no webhook-per-org, weaker scoping); trusting `setup_action=install&installation_id=…` (the classic installation-hijack bug FR-011 exists to prevent); a GitLab OAuth application for workspace connections (PRD and spec ask for access tokens).

## R7 — Personal connections: identity-only by default, token stored only when shared (FR-014 – FR-019, D3) ⚑ review

**Decision**:
- **Connect** requests the minimum scope (`read:user` on GitHub, `read_user` on GitLab), reads the account id / login, then **discards the token**. An unshared personal connection therefore holds no credential at all; it is a verified mapping *(code host, account id) → Plane user*.
- **Share** is a second authorization with the scopes sharing needs (GitHub: `repo`, `admin:repo_hook`; GitLab: `api`). The page that starts it lists what sharing permits (FR-016) and requires a checkbox. Only then are the access token (and GitLab refresh token) stored, encrypted. **Unshare** erases them and flags links made through the connection as needing a new connection.
- **OAuth application used**: github.com and gitlab.com use instance-level OAuth apps (`GIT_SYNC_GITHUB_OAUTH_CLIENT_ID/_SECRET`, `GIT_SYNC_GITLAB_OAUTH_CLIENT_ID/_SECRET`). For GHES / self-managed GitLab, personal connections are offered only for a host that already has a workspace connection in the same workspace carrying OAuth client credentials; the authorize/token URLs are derived from that connection's base URL and all calls go through R1.
- **Flow protection (FR-015)**: `state` is 32 random bytes; its SHA-256 is stored server-side in Redis for 10 minutes together with user id, workspace id, session key, purpose (`connect` / `share` / `install`), connection id and PKCE verifier. The callback requires a signed-in session whose key and user match, deletes the entry atomically before use (`GETDEL`), and redirects only to fixed paths built on the server (`/settings/profile/connections/`, `/<slug>/settings/integrations/git-sync/`). No `next`, `redirect` or `return_to` parameter is read.
- **Uniqueness (FR-018)**: partial unique index on `(workspace, host, external_account_id)` for active personal connections.
- **Revocation (FR-019)**: `revoke_personal_connections(workspace_id, user_id)` is called from every place that deactivates a `WorkspaceMember` (`app/views/workspace/member.py` remove and leave, `api/views/member.py`, user deactivation in `app/views/user/base.py`). In addition, every use of a personal connection re-checks that its owner is an active member of the workspace and treats the connection as deleted if not, so a missed call site fails closed.

**Rationale**: the least-privilege reading of D3 — most engineers only need attribution, and the safest stored token is none. It also means a database leak exposes no personal tokens for the default case.

**Alternatives considered**: one authorization with the full scope and a `shared` boolean (simpler UI, but stores a repo-wide token for every engineer who only wanted attribution); a GitHub App user-to-server token (can only reach repositories where the app is installed, which defeats the "repository only reachable through an individual's account" case).

**Why flagged**: sharing costs the owner a second redirect to the code host.

## R8 — Workspace feature flag (FR-055)

**Decision**: A new one-row-per-workspace model `GitSyncWorkspaceSetting` holds `is_enabled`, the summary-comment switch, default mappings and the legacy-migration marker. When no row exists the value of the instance key `GIT_SYNC_DEFAULT_ENABLED` applies (default `"1"`, so self-managed ships with it on). Instance admins toggle a workspace from the admin app; there is no workspace-level API to change `is_enabled`.

Enforcement is server-side in three places: a DRF permission class `GitSyncEnabledPermission` first in `permission_classes` of every Git Sync view (app and public API) returning 404 when off; the webhook view after authentication (the delivery is acknowledged and dropped without storing the payload); and the entry of every Celery task. The web app additionally hides the UI using a `git_sync_enabled` boolean on the workspace payload.

**Rationale**: the repo has no flag service; this is the smallest thing that meets "workspace-level flag enforced on the server for every screen, API and inbound event".

**Alternatives considered**: environment variable (not per workspace); a generic `FeatureFlag` table (speculative generality for one flag).

## R9 — Instance configuration keys (FR-056)

**Decision**: add to `plane/utils/instance_config_variables/core.py` under category `GIT_SYNC`: the six GitHub App keys and four OAuth keys from R6/R7, `GIT_SYNC_TRUSTED_HOSTS`, `GIT_SYNC_TRUSTED_NETWORKS`, `GIT_SYNC_DEFAULT_ENABLED`. Private key, client secrets and the app webhook secret are `is_encrypted=True`. The instance configuration GET endpoint today returns values to instance admins; for the encrypted `GIT_SYNC` keys it returns only whether a value is set (FR-009 has no instance-admin exception).

## R10 — Event intake, isolation and de-duplication (FR-023 – FR-027, D4)

**Decision**:
- **Addresses**: `POST /api/git-sync/webhooks/github/` (shared, github.com app) and `POST /api/git-sync/webhooks/<webhook_id>/` (per connection; `webhook_id` is a random UUID distinct from the primary key). Both are unauthenticated DRF views (`authentication_classes = []`, `permission_classes = [AllowAny]`), CSRF-exempt by construction, and accept only `POST`.
- **Order of work in the request**: (1) reject by `Content-Length` over `GIT_SYNC_MAX_WEBHOOK_BYTES` (default 5 MB, matching the proxy's `FILE_SIZE_LIMIT` default) and read the raw body with a hard cap; (2) per-source-IP throttle; (3) look up the connection and verify — GitHub: `X-Hub-Signature-256` HMAC over the raw bytes; GitLab: `X-Gitlab-Token` — with `hmac.compare_digest`. When the connection does not exist the same comparison runs against a fixed dummy secret and the response is the same `401 {"error": "invalid signature"}` as for a bad secret; (4) per-connection throttle (only authenticated traffic counts, so nobody can exhaust a victim's budget with unsigned requests); (5) flag check; (6) insert `GitEventDelivery` and enqueue `process_delivery(delivery_id)`; (7) return `202`. Nothing is parsed beyond the headers and, for the shared address, `installation.id`.
- **Scope of an event**: the processing task resolves the repository with `GitRepository.objects.filter(connection_id=delivery.connection_id, external_id=<id from payload>)`. Repositories belong to exactly one connection (see [data-model.md](./data-model.md)), so a payload naming another tenant's repository finds nothing. For the shared github.com address, the installation id from the (app-signed) body selects the connections holding that installation; one delivery row is created per connection. For per-connection addresses the payload's host/URL fields are ignored for routing.
- **De-duplication**: unique `(connection, delivery_id)`; an `IntegrityError` on insert is answered with `202` and no enqueue. Delivery id is `X-GitHub-Delivery`, or for GitLab `X-Gitlab-Event-UUID` / `Idempotency-Key`, falling back to the SHA-256 of the body.
- **Second line of defence for replays and logical duplicates**: upserts on natural keys (`(repository, number)` for PRs, `(repository, sha)` for commits, `(repository, name)` for branches) and the automation ledger (R13).

**Rationale**: D4 makes isolation a hard requirement; scoping repositories to the connection makes it structural rather than a filter someone can forget.

**Alternatives considered**: instance-wide `Repository` rows shared between workspaces (PRD wording; rejected by D4 — a tenant with a self-chosen secret could address another tenant's repository); verifying inside the Celery task (payload would be stored before authentication, violating FR-023).

## R11 — Git Sync bot (FR-041, D8)

**Decision**: add `BotTypeEnum.GIT_SYNC`. One `User(is_bot=True, bot_type="GIT_SYNC")` per workspace, created lazily under `select_for_update` on the workspace setting row, with an unusable password and a non-routable e-mail. Workspace membership role `MEMBER (15)`; a `ProjectMember` role `MEMBER (15)` is created with the first link of a project and deactivated with the last. No `APIToken` is ever created for it, and the token-creation serializers reject a bot owner. Existing `member__is_bot=False` filters keep it out of seat counts and member pickers; the existing login guard keeps it from signing in.

**Rationale**: `MEMBER` is the lowest project role that may change a work item's state; the PRD's project-admin role is unnecessary (D8).

## R12 — Activity entries that say "Git Sync" and link to the PR/commit (FR-042)

**Decision**: add two nullable columns to `IssueActivity`: `source` (`CharField(32)`, e.g. `"git_sync"`) and `source_data` (`JSONField`: `{kind, title, url, external_actor}`), and an optional `source` argument to `issue_activity()` that is copied onto the activities it creates. Automation updates `Issue.state`, then calls `issue_activity.delay(type="issue.activity.updated", requested_data={"state_id": …}, current_instance={"state_id": …}, actor_id=…, notification=True, source={…})`, so notifications, outbound webhooks and analytics see an ordinary state change. `source_data.url` is validated against the connection's web origin before it is stored (FR-033).

**Rationale**: the activity pipeline is the only path that feeds notifications and analytics; the columns are nullable so the migration is metadata-only on PostgreSQL.

**Alternatives considered**: a side table joined on `(issue, epoch)` (no change to a large table, but a fragile join and an extra query on every activity list); encoding the link in `IssueActivity.comment` (free text the clients would have to parse, and an injection surface).

## R13 — State automation: authorization, attribution, idempotency (FR-035 – FR-040, D6, D7)

**Decision**:
- **Write access for pre-merge triggers (FR-038)**: the acting account is the event's `sender` (GitHub) / `user` (GitLab). GitHub: `GET /repos/{owner}/{repo}/collaborators/{login}/permission` must report `admin`, `maintain` or `write` (`author_association` is not used — `MEMBER` does not imply write access). GitLab: `GET /projects/:id/members/all/:user_id` with `access_level ≥ 30`. The answer is cached in Redis for 5 minutes per `(repository, account)`. Any error or timeout counts as "no write access": the PR still appears in the panel, the automation is skipped and the skip is logged.
- **Actor (FR-039, FR-040)**: (1) an active personal connection in the same workspace with the same host and account id as the acting account; (2) an e-mail the code host attests for that account — GitHub `GET /user/{id}` `email`, GitLab `GET /users/:id` `public_email` (both can only be set to an address the host has verified) — equal, case-insensitively, to the e-mail of a workspace member whose `is_email_verified` is true; rule 2 applies only on github.com / gitlab.com or when the connection has `trust_host_emails=true`. The matched user becomes the actor only if they are an active `ProjectMember` with role ≥ `MEMBER` in the item's project and an active workspace member. Otherwise the bot acts and `source_data.external_actor` carries the code-host login as text. Commit `author`/`committer` name and e-mail are never read for attribution; for pushes the acting account is the pusher.
- **Rules**: an item in a `completed`-group state is never moved; a mapping whose state is missing, deleted or from another project is skipped and the link is flagged (`mapping_error`); the *merged* mapping is applied on merge to every referenced item with a closing keyword **and** to items referenced without one only if the project admin enabled "move on any reference" (default: closing keyword required for *merged*, any reference for the pre-merge triggers).
- **Idempotency (FR-037, SC-010)**: `GitAutomationEvent` with a unique key `(issue, trigger, source_type, source_key)` where `source_key` is the PR's provider id or the commit SHA or the branch name. The row is inserted in the same transaction as the state change; a conflict means the trigger already fired for that object and nothing happens — for redeliveries, replays, and reopen/re-merge sequences alike.

**Alternatives considered**: matching commit author e-mail (PRD; rejected by D7); trusting `author_association` (cheap, wrong for org members without write access); relying on delivery-id de-duplication alone (replays intentionally bypass it).

**Known limitation**: rule 2 needs the engineer to have a public e-mail on the code host. Coverage for people without a personal connection will be below the PRD's expectation; the UI nudges them to connect their account.

## R14 — PR summary comment (FR-043 – FR-047, D9)

**Decision**: one `GitSummaryComment` row per pull request (unique), holding the provider comment id and a hash of the last rendered body. `refresh_summary_comment(pull_request_id)` is scheduled with `countdown=5` behind a Redis `SET NX EX 5` key per PR (batching), takes a row lock, renders, and skips the provider call when the hash is unchanged. It is scheduled from delivery processing and from `issue_activity` when a state activity is written for an issue that has PR references (one indexed `EXISTS`). The row is created before the first POST and the provider id saved immediately after, so a crash between the two is repaired by looking for a comment carrying the hidden marker `<!-- plane-git-sync:<pull_request_uuid> -->` before posting again.

Detail level: full only when `repository.visibility ∈ {private, internal}` as last reported by the provider, or the link has `public_details_opt_in=true`; with several links to one repository each item follows its own project's link. Visibility is refreshed from every event payload and re-read from the provider before a comment is first posted. Rendering escapes every Markdown/HTML-significant character, wraps titles in an inert context, defuses `@` and `#` with a zero-width joiner, strips control characters, truncates titles to 200 characters, never emits e-mail addresses, and builds item URLs from `WEB_URL` only. Above 10 items the list is wrapped in `<details>`.

The comment is posted with the credential of the connection the repository is linked through; for a shared personal connection that is the owner's identity, which the sharing consent states.

**Alternatives considered**: Markdown allow-listing (harder to prove safe than escape-everything); a check run instead of a comment (GitHub only).

## R15 — Legacy migration (FR-058, US9) ⚑ review

**Decision**: `POST /api/workspaces/<slug>/git-sync/legacy-migration/` (workspace admin only) is called by the settings page on load; a `GET` never migrates. Inside one transaction it locks the workspace's `GitSyncWorkspaceSetting` row, returns immediately if `legacy_migrated_at` is set, otherwise creates one connection per `WorkspaceIntegration` (provider github), one repository per `GithubRepository` and one link per `GithubRepositorySync` (each link stores the legacy sync id under a unique constraint), then sets the marker. Legacy rows are not modified or deleted (removal is the 1.17 release). `GithubIssueSync` / `GithubCommentSync` are not carried over (two-way issue sync is out of scope).

**Every migrated connection is created in `needs_reauth`**, with no credential copied from the legacy `credentials` JSON. The admin, who is on the page at that moment, completes the installation-proof flow of R6 once and the links go live.

**Rationale**: FR-011 requires proof that the connecting user may manage the installation. The legacy rows carry an installation id whose provenance cannot be established from this codebase (the routes that wrote them are gone), and the legacy tokens are stored in plain JSON. Activating them as-is would grandfather exactly the unproven binding FR-011 forbids, and would let a hijacked legacy binding start receiving another organisation's PR titles and posting comments there. All repository/project associations are preserved (SC-008); only the credential must be re-established.

**Alternatives considered**: activate when an app JWT can read the installation and all legacy repository ids are visible in it (smoother, but proves the installation exists, not that this workspace is entitled to it); migrate in a data migration at deploy time (spec asks for first admin visit; also cannot run the proof flow).

**Why flagged**: the spec's acceptance scenario 3 implies working legacy credentials stay active. This plan asks all 214 workspaces for one click.

## R16 — Sync log, redaction and retention (FR-050 – FR-054, D10)

**Decision**: two tables, `GitEventDelivery` (inbound; includes the payload) and `GitOutboundCall`. Outbound entries are written by the outbound client itself, so no call can bypass logging or redaction.

Redaction happens before the row is built: header **values** are kept only for an allow-list of names (`content-type`, `content-length`, `date`, `server`, `via`, `retry-after`, `x-request-id`, `x-github-request-id`, `x-gitlab-*-id`, `x-ratelimit-*`, `ratelimit-*`, `www-authenticate`, `link`, `location` with user-info and query stripped); every other value is replaced by `[redacted]` with the name kept. URLs lose user-info and the values of query parameters. Response bodies are truncated to 2 KB, then scrubbed of the connection's own secrets (literal match) and of token-shaped strings (`gh[pousr]_…`, `github_pat_…`, `glpat-…`, `Bearer …`, PEM blocks). Calls to token endpoints (`/login/oauth/access_token`, `/oauth/token`, `/app/installations/*/access_tokens`) store no body at all. Request bodies are not stored. The same scrubber is applied to *Test connection* output.

Access: workspace admins read everything for their workspace; project admins get a reduced serializer (type, time, repository, result, error) filtered to repositories linked to projects they administer; nobody else. Replay re-enqueues the stored payload under `delivery.connection_id`; it is refused if that connection is no longer active.

Retention: `delete_git_sync_logs` in `bgtasks/cleanup_task.py` on the daily beat schedule hard-deletes both tables' rows older than 30 days, following the existing `process_cleanup_task` batching. A second task removes Git activity not referenced by any work item for repositories without links for 90 days.

Operational logs use the existing logger with `connection_id`, `delivery_id` and an error class only.

**Alternatives considered**: a deny-list of secret header names (misses the next custom token header a proxy adds); storing payloads in object storage (more moving parts than a 30-day JSON column justifies).

## R17 — Reference parsing, limits, branch names (FR-028 – FR-030, FR-048)

**Decision**: a pure module `plane/utils/git_sync/references.py`. Input text is truncated to 64 KB before matching. Pattern: `(?<![A-Za-z0-9])([A-Za-z][A-Za-z0-9]{0,11})-([1-9][0-9]{0,8})(?![A-Za-z0-9])`, linear-time, no nested quantifiers. Closing keywords are matched as `\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b[\s:]*` immediately before an identifier. Candidates are upper-cased, de-duplicated in order of appearance, cut at 50, and resolved with one query restricted to `project_id IN (projects with an active link to this repository)` and to non-deleted, non-archived work items. Unresolved candidates produce no output anywhere (FR-029); truncation is noted on the delivery row.

Branch names: `<identifier-lowercase>-<slug>`, slug from the title limited to `[a-z0-9-]`, collapsed dashes, no leading/trailing dash or dot, total ≤ 100 characters, falling back to the identifier alone when the slug is empty. The name is generated on the server; the client cannot supply one. The same logic is not duplicated in TypeScript — the UI shows the name returned by a preview field on the action response.

**Testing note**: this module, the redactor, the outbound policy and the comment renderer are pure functions and get exhaustive unit tests (`pytest -m unit`). `apps/web` has no test runner; any frontend helper that needs a test (e.g. a safe-external-link check) goes in `packages/services` or `packages/blocks`, where vitest is already configured. Adding a test runner to `apps/web` is out of scope.

## R18 — Rendering code-host content in Plane (FR-033)

**Decision**: the API stores a web URL for a branch/PR/commit only if it is `http(s)` and its origin equals the connection's web origin; otherwise it stores an empty string and the UI shows the entry without a link. The web app renders titles, branch names and author names as React text nodes (no `dangerouslySetInnerHTML`, no Markdown), and links with `rel="noopener noreferrer"` and `target="_blank"`. Author avatars from the code host are not loaded (no third-party image requests from the work-item page).

## R19 — Outbound rate limit and retries (FR-057)

**Decision**: a Redis fixed-window counter per connection per second (`INCR` + `EXPIRE 2`); above 50 the client raises `RateLimitedLocally` and the Celery task retries with jittered exponential back-off. `429`, `403` with `x-ratelimit-remaining: 0`, and `5xx` are retried honouring `Retry-After` / `x-ratelimit-reset` (capped at 15 minutes, 8 attempts); the connection is marked `degraded` meanwhile and returns to `active` on the next success. `401` marks it `needs_reauth` with no retry. Interactive requests (test, browse, create branch) do not retry; they return the provider's status as a clear error.

## R20 — Metrics (FR-059)

**Decision**: counts are derived from the tables (connections, links, PRs with references, `GitAutomationEvent` per week, comment edit counter on `GitSummaryComment`); event-to-panel latency is `processed_at − received_at` on `GitEventDelivery`. They are added to the existing instance telemetry task (`plane/license/bgtasks/telemetry_metrics.py`) as aggregate numbers only — no repository names, hosts or identifiers.

## R21 — Public surfaces that must not show Development data (FR-032)

**Decision**: nothing is added to `plane/space` (the published-view API) or to any issue serializer shared with it; Development data is served only by its own authenticated endpoints. A contract test asserts that published-view responses contain none of the new keys. Workspace export and outbound Plane webhooks are likewise untouched.
