---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync-integration/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` (the effective constitution, plan.md gate G5) says "All features require unit tests", and quickstart.md §1 lists the required pytest suites. Within each story, write the tests first and make sure they fail before you implement.

**Organization**: Tasks are grouped by user story, so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Web-application monorepo (plan.md → Project Structure). Backend: `apps/api/plane/`. Web: `apps/web/`. Admin: `apps/admin/`. Shared: `packages/`.
- Backend paths below are relative to the repository root.
- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (plan.md gate G9).
- Run backend tests in the Docker test stack: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest <path>` (AGENTS.md).
- Notation: "data-model.md `Entity.field`" points to the field's canonical definition (type, nullability, enum, length, validation). A task restates a constraint only when it adds to or narrows that definition.

## Decisions made during task generation

Nobody was available to answer questions, so these choices were made here:

- All 12 `plane.db` models go in one Foundational phase and one generated migration (`makemigrations db -n git_sync`), as plan.md and quickstart.md direct. Splitting them per story would produce several migrations for one feature and more lockfile churn.
- Plan.md does not name a file for link create/update/unlink logic, the workspace feature flag, or signal handlers. These tasks add `plane/git_sync/services/links.py`, `plane/git_sync/services/feature.py` and `plane/git_sync/signals.py` inside the planned `plane.git_sync` app.
- The legacy-migration management command goes in `apps/api/plane/git_sync/management/commands/git_sync_migrate_legacy.py`, because `plane.git_sync` is a Django app.
- Webhook ingress (verify, store, acknowledge) is part of US1, since US1's independent test needs an accepted test delivery. Processing a delivery into references belongs to US3.
- The *Git Sync* bot user is created with the first connection (US1, per FR-032). Project membership for the bot is added when a project gets its first link (US2), and the bot is used as the automation actor in US4.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the new Django app, shared frontend packages and the i18n namespace

- [X] T001 Create the `plane.git_sync` Django app skeleton: `apps/api/plane/git_sync/__init__.py`, `apps.py` (`GitSyncConfig`, `ready()` imports `signals`), an empty `signals.py`, `urls.py`, `http/__init__.py`, `providers/__init__.py`, `services/__init__.py`, `management/__init__.py` and `management/commands/__init__.py`, each with the COPYRIGHT header
- [X] T002 Register the app in `apps/api/plane/settings/common.py`: add `plane.git_sync` to `INSTALLED_APPS` and `plane.git_sync.tasks` to `CELERY_IMPORTS`, and add the settings `GIT_SYNC_MAX_PAYLOAD_BYTES` (10 MiB), `GIT_SYNC_INTERNAL_HOSTS` (default `api,web,admin,space,live,proxy,plane-db,plane-redis,plane-mq,plane-minio`) and `GIT_SYNC_RATE_LIMIT_PER_SECOND` (50), as research.md R3/R6/R17 describe
- [X] T003 Mount `plane.git_sync.urls` at `api/git-sync/` in `apps/api/plane/urls.py`, CSRF-exempt, as contracts/webhook-ingress.md describes
- [X] T004 [P] Create the test packages `apps/api/plane/tests/unit/git_sync/__init__.py` and `apps/api/plane/tests/unit/git_sync/conftest.py`. The conftest holds fixtures for a mocked `plane.git_sync.http.client` boundary and a patched `socket.getaddrinfo` (research.md R24)
- [X] T005 [P] Create `packages/constants/src/git-sync.ts` with the enumerations from data-model.md § Enumerations (`GitProvider`, `GitHostKind`, `ConnectionKind`, `ConnectionAuthType`, `ConnectionStatus`, `LinkStatus`, `GitEventKey`, `PRState`, `CIStatus`, `ReferenceSource`, `DeliveryStatus`, `SyncLogDirection`, `Visibility`) and the limits (2,048-byte excerpt, 5,000 repositories, 20 commits, 10-item collapse). Export it from `packages/constants/src/index.ts`
- [X] T006 [P] Create `packages/types/src/git-sync/index.ts` with `TGitConnection` (full and reduced shapes), `TGitConnectionTestResult`, `TGitRepositoryLink`, `TGitRepositoryBrowserResult`, `TDevelopmentInfo`, `TGitSyncLogEntry`, `TGitSyncSettings` and `TGitSyncActivityContext`, following the JSON shapes in contracts/app-api.md. Export them from `packages/types/src/index.ts`
- [X] T007 [P] Create the `git-sync` i18n namespace: write `packages/i18n/src/locales/en/git-sync.json` with the base keys (page titles, statuses, providers), register `git-sync` in `packages/i18n/src/constants/namespaces.ts`, and add the same keys to every other locale in `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, credential crypto, safe outbound HTTP, redaction, the feature flag and the provider protocol. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migrations

- [X] T008 Create `GitConnection` and its manager (`usable_by(user, workspace)`, `visible_to(user, workspace)`) in `apps/api/plane/db/models/git_sync.py`. Implement data-model.md `GitConnection.provider`, `GitConnection.host_kind`, `GitConnection.kind`, `GitConnection.auth_type`, `GitConnection.owner`, `GitConnection.base_url`, `GitConnection.host`, `GitConnection.account_login`, `GitConnection.provider_account_id`, `GitConnection.provider_user_id`, `GitConnection.installation_id`, `GitConnection.app_id`, `GitConnection.private_key_encrypted`, `GitConnection.access_token_encrypted`, `GitConnection.refresh_token_encrypted`, `GitConnection.token_expires_at`, `GitConnection.oauth_client_id`, `GitConnection.oauth_client_secret_encrypted`, `GitConnection.webhook_token`, `GitConnection.webhook_secret_encrypted`, `GitConnection.webhook_registered`, `GitConnection.webhook_registration_detail`, `GitConnection.ca_bundle_pem`, `GitConnection.status`, `GitConnection.status_reason`, `GitConnection.last_synced_at`, `GitConnection.migrated_from_legacy` and `GitConnection.revoked_at`, plus the constraints and indexes in data-model.md § GitConnection. Add a `__repr__`/`__str__` that never includes ciphertext (research.md R5)
- [X] T009 Add `GitSyncWorkspaceSetting` to `apps/api/plane/db/models/git_sync.py`, implementing data-model.md `GitSyncWorkspaceSetting.workspace`, `GitSyncWorkspaceSetting.is_enabled`, `GitSyncWorkspaceSetting.summary_comment_enabled`, `GitSyncWorkspaceSetting.default_state_mapping`, `GitSyncWorkspaceSetting.bot_user` and `GitSyncWorkspaceSetting.legacy_migrated_at`
- [X] T010 Add `GitRepository` and `GitRepositoryLink` to `apps/api/plane/db/models/git_sync.py`. Implement data-model.md `GitRepository.provider`, `GitRepository.host`, `GitRepository.provider_repo_id`, `GitRepository.full_path`, `GitRepository.default_branch`, `GitRepository.visibility`, `GitRepository.web_url` and `GitRepository.last_seen_at`, with the unique `(workspace, host, provider_repo_id)` constraint. Implement data-model.md `GitRepositoryLink.repository`, `GitRepositoryLink.connection`, `GitRepositoryLink.access_owner`, `GitRepositoryLink.state_mapping`, `GitRepositoryLink.public_full_details`, `GitRepositoryLink.status` and `GitRepositoryLink.webhook_detail`, with the unique `(project, repository)` constraint for non-deleted rows
- [X] T011 Add `GitBranch`, `GitPullRequest`, `GitCommit` and `GitWorkItemReference` to `apps/api/plane/db/models/git_sync.py`.
  - Implement data-model.md `GitBranch.repository`, `GitBranch.name`, `GitBranch.head_sha`, `GitBranch.author_provider_login`, `GitBranch.web_url` and `GitBranch.deleted_on_provider_at`.
  - Implement data-model.md `GitPullRequest.repository`, `GitPullRequest.provider_pr_id`, `GitPullRequest.number`, `GitPullRequest.title`, `GitPullRequest.body`, `GitPullRequest.state`, `GitPullRequest.is_draft`, `GitPullRequest.source_branch`, `GitPullRequest.target_branch`, `GitPullRequest.head_sha`, `GitPullRequest.ci_status`, `GitPullRequest.author_provider_login`, `GitPullRequest.author_provider_id`, `GitPullRequest.merged_by_provider_login`, `GitPullRequest.merged_by_provider_id`, `GitPullRequest.merged_at`, `GitPullRequest.closed_at` and `GitPullRequest.web_url`.
  - Implement data-model.md `GitCommit.repository`, `GitCommit.sha`, `GitCommit.message`, `GitCommit.git_author_name`, `GitCommit.git_author_email`, `GitCommit.pusher_provider_login`, `GitCommit.pusher_provider_id`, `GitCommit.committed_at`, `GitCommit.on_default_branch` and `GitCommit.web_url`.
  - Implement data-model.md `GitWorkItemReference.issue`, `GitWorkItemReference.branch`, `GitWorkItemReference.pull_request`, `GitWorkItemReference.commit`, `GitWorkItemReference.source`, `GitWorkItemReference.closing_keyword` and `GitWorkItemReference.repository_link`, including the exactly-one-target `CheckConstraint`.
  - Add each model's unique constraints from data-model.md.
- [X] T012 Add `GitPRSummaryComment`, `GitEventDelivery`, `GitAutomationRun` and `GitSyncLog` to `apps/api/plane/db/models/git_sync.py`.
  - Implement data-model.md `GitPRSummaryComment.pull_request`, `GitPRSummaryComment.connection`, `GitPRSummaryComment.provider_comment_id`, `GitPRSummaryComment.fingerprint` and `GitPRSummaryComment.last_rendered_at`.
  - Implement data-model.md `GitEventDelivery.source_key`, `GitEventDelivery.connection`, `GitEventDelivery.installation_id`, `GitEventDelivery.delivery_id`, `GitEventDelivery.event_type`, `GitEventDelivery.repository_provider_id`, `GitEventDelivery.repository_host`, `GitEventDelivery.payload`, `GitEventDelivery.status`, `GitEventDelivery.error`, `GitEventDelivery.attempts`, `GitEventDelivery.received_at` and `GitEventDelivery.processed_at`, with the unique `(source_key, delivery_id)` constraint.
  - Implement data-model.md `GitAutomationRun.issue`, `GitAutomationRun.delivery_key`, `GitAutomationRun.event_key`, `GitAutomationRun.from_state`, `GitAutomationRun.to_state`, `GitAutomationRun.actor`, `GitAutomationRun.provider_actor_login`, `GitAutomationRun.source_label`, `GitAutomationRun.source_url`, `GitAutomationRun.epoch` and `GitAutomationRun.outcome`, with the unique `(workspace, delivery_key, issue, event_key)` constraint.
  - Implement data-model.md `GitSyncLog.direction`, `GitSyncLog.connection`, `GitSyncLog.repository_link`, `GitSyncLog.project`, `GitSyncLog.delivery`, `GitSyncLog.event_type`, `GitSyncLog.delivery_id`, `GitSyncLog.repository_path`, `GitSyncLog.request_method`, `GitSyncLog.request_url`, `GitSyncLog.request_headers`, `GitSyncLog.response_headers`, `GitSyncLog.response_status`, `GitSyncLog.response_body`, `GitSyncLog.duration_ms`, `GitSyncLog.result`, `GitSyncLog.error` and `GitSyncLog.unverified`, with both indexes.
- [X] T013 Export all 12 Git Sync models from `apps/api/plane/db/models/__init__.py`
- [X] T014 [P] Add `InstanceOutboundAllowance` to `apps/api/plane/license/models/instance.py` and export it from `apps/api/plane/license/models/__init__.py`. Implement data-model.md `InstanceOutboundAllowance.kind`, `InstanceOutboundAllowance.value` and `InstanceOutboundAllowance.note` (the validation itself is in T023)
- [X] T015 Generate the migrations with `cd apps/api && uv run python manage.py makemigrations db -n git_sync` and `uv run python manage.py makemigrations license -n outbound_allowance`. Commit the generated files under `apps/api/plane/db/migrations/` and `apps/api/plane/license/migrations/`, together with the rewritten `apps/api/migrations_lockfile.txt` (never edit it by hand)
- [X] T016 [P] Add the instance configuration keys `GIT_SYNC_ENABLED_BY_DEFAULT` (default `"1"` when `IS_SELF_MANAGED`, otherwise `"0"`), `GITHUB_APP_ID`, `GITHUB_APP_SLUG`, `GITHUB_APP_PRIVATE_KEY`, `GITHUB_APP_WEBHOOK_SECRET`, `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_CLIENT_SECRET`, `GITLAB_OAUTH_CLIENT_ID` and `GITLAB_OAUTH_CLIENT_SECRET` to `apps/api/plane/license/management/commands/configure_instance.py`. Set `is_encrypted=True` for the private key and secrets (data-model.md § Existing models touched)

### Credentials, outbound safety and redaction (test-first)

- [X] T017 [P] Write unit tests for strict encryption in `apps/api/plane/tests/unit/git_sync/test_crypto.py`. Cover: round-trip; `CredentialError` raised on a bad key or bad ciphertext, never `""`; and a model `repr` that contains no ciphertext
- [X] T018 [P] Write unit tests in `apps/api/plane/tests/unit/git_sync/test_outbound_policy.py`. Cover:
  - loopback, `169.254.169.254`, IPv4-mapped and NAT64 forms, unspecified, multicast, broadcast and internal service hosts are refused even when an allowance covers them
  - a private range is refused on Cloud
  - on self-managed, a private range is allowed only by an `InstanceOutboundAllowance` row or by `WEBHOOK_ALLOWED_IPS`/`WEBHOOK_ALLOWED_HOSTS`
  - a DNS answer that changes between calls (patched `getaddrinfo`) is refused at connect time (SC-008)
- [X] T019 [P] Write unit tests in `apps/api/plane/tests/unit/git_sync/test_redirects.py`. Cover: a same-origin redirect is followed, up to 5 hops; a cross-host, cross-scheme or cross-port redirect returns `RedirectRefused(target)` without making a request or sending credentials; and a per-connection CA bundle is passed as `verify` only for that connection (FR-005, research.md R4)
- [X] T020 [P] Write unit tests in `apps/api/plane/tests/unit/git_sync/test_redaction.py`. Cover: every header, URL query parameter, JSON key and token pattern listed in research.md R18 becomes `[REDACTED]`; known plaintext secret values are masked; other headers are unchanged; bodies are truncated to ≤ 2,048 bytes after redaction
- [X] T021 [P] Implement `encrypt_secret`/`decrypt_secret` and a `CredentialError` in `apps/api/plane/git_sync/crypto.py`. Reuse `plane.license.utils.encryption.derive_key(SECRET_KEY)` and raise on failure instead of returning `""` (research.md R5). These write and read data-model.md `GitConnection.private_key_encrypted`, `GitConnection.access_token_encrypted`, `GitConnection.refresh_token_encrypted`, `GitConnection.oauth_client_secret_encrypted` and `GitConnection.webhook_secret_encrypted`
- [X] T022 [P] Implement `redact_headers`, `redact_url`, `redact_body` (with known-secret values as a final pass) and `truncate_body(limit=2048)` in `apps/api/plane/git_sync/http/redaction.py`, following research.md R18 and FR-045
- [X] T023 Implement `check(url_or_host, *, is_cloud)` in `apps/api/plane/git_sync/http/outbound_policy.py`, following research.md R3. Build it on `plane.utils.ip_address` and `plane.utils.url_security`; the hard-deny set always wins over any allowance, and internal hosts come from env and `GIT_SYNC_INTERNAL_HOSTS`. Also implement `validate_allowance(kind, value)`, which enforces data-model.md `InstanceOutboundAllowance.value` validation (no overlap with the hard-deny set, no Plane internal host, refused on Cloud)
- [X] T024 Add an optional `verify` argument, defaulting to `True`, to `_request_to_ip` in `apps/api/plane/utils/url_security.py`, so that existing callers behave the same (research.md R4)
- [X] T025 Implement the safe HTTP client in `apps/api/plane/git_sync/http/client.py`:
  - `fetch_same_origin` checks the policy on every connection attempt and redirect hop, pins the socket to the validated IP, follows only same-origin redirects and uses a per-connection CA bundle (a temp file keyed by SHA-256 and concatenated with `certifi`).
  - A Redis token bucket allows `GIT_SYNC_RATE_LIMIT_PER_SECOND` per connection.
  - Retries with exponential back-off and jitter honour `Retry-After`, `X-RateLimit-Reset` and `RateLimit-Reset`.
  - Each call writes an outbound `GitSyncLog` row, redacted with `redaction.py` before the save, populating data-model.md `GitSyncLog.request_url`, `GitSyncLog.request_headers`, `GitSyncLog.response_headers`, `GitSyncLog.response_body`, `GitSyncLog.duration_ms` and `GitSyncLog.result`.
  - Behaviour follows FR-003, FR-005, FR-045, FR-052, research.md R3/R4/R17.

### Feature flag, permissions and provider protocol

- [X] T026 [P] Implement `is_git_sync_enabled(workspace)` and a `require_git_sync_enabled` view decorator/mixin that returns 404 when disabled, in `apps/api/plane/git_sync/services/feature.py`. It reads data-model.md `GitSyncWorkspaceSetting.is_enabled` and falls back to the instance key `GIT_SYNC_ENABLED_BY_DEFAULT` when that value is null (FR-049, research.md R19)
- [X] T027 [P] Expose `git_sync_enabled` in the workspace detail payload in `apps/api/plane/app/serializers/workspace.py`, add it to `packages/types/src/workspace.ts`, and hide Git Sync entry points when it is false (contracts/ui-surfaces.md)
- [X] T028 [P] Define the `ProviderClient` protocol and the normalized event dataclasses (`BranchCreated`, `Push`, `PROpened`, `PRReady`, `PREdited`, `PRMerged`, `PRClosed`, `CIStatusChanged`, `RepoChanged`, `InstallationChanged`, with acting-account fields) in `apps/api/plane/git_sync/providers/base.py`, matching the Normalized events table in contracts/webhook-ingress.md
- [X] T029 Create the app URL module `apps/api/plane/app/urls/git_sync.py` (empty `urlpatterns`, filled in by each story), include it from `apps/api/plane/app/urls/__init__.py`, and create `apps/api/plane/app/views/git_sync/__init__.py`
- [X] T030 [P] Create the base serializer module `apps/api/plane/app/serializers/git_sync.py` with a `CredentialStatusField` that renders `"set"`/`null` and never the value, plus write-only credential input fields, following contracts/app-api.md § Credential rule and the `WebhookSerializer` pattern

**Checkpoint**: Foundation ready. User story work can now begin in parallel.

---

## Phase 3: User Story 1 - Workspace admin connects a Git provider (Priority: P1) 🎯 MVP

**Goal**: A workspace admin can test and save github.com, GHES, gitlab.com and self-managed GitLab connections; see the webhook URL and secret once; have webhooks auto-registered; manage the instance-level network allowances; and have test deliveries accepted.

**Independent Test**: In a workspace with no connections, add a self-managed GitLab connection on an allowed private network. *Test connection* shows both checks with status, ms and excerpt. The saved connection is *Connected*. A test webhook delivery gets `202`. No later API response contains the token, the private key or the webhook secret (quickstart.md S1).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST and make sure they FAIL before implementation**

- [X] T031 [P] [US1] Write signature tests in `apps/api/plane/tests/unit/git_sync/test_signature.py`. Cover: valid GitHub HMAC and GitLab token are accepted; invalid and unknown-connection requests get byte-identical `401` responses; a body over `GIT_SYNC_MAX_PAYLOAD_BYTES` gets `413`; a duplicate delivery gets `202 {"status":"duplicate"}`; a host mismatch is `rejected` (FR-018, FR-041, FR-042)
- [X] T032 [P] [US1] Write unit tests in `apps/api/plane/tests/unit/git_sync/test_connections.py`. Cover: `base_url` normalization; `ca_bundle_pem` validation; Test-connection check results (status, elapsed, ≤ 2 KB redacted excerpt, `redirect_refused_to`, `blocked_address` with no request made); webhook auto-registration reporting for a GitLab group hook and a GHES `PATCH /app/hook/config`; and bot creation on the first connection
- [X] T033 [P] [US1] Write credential-absence contract tests in `apps/api/plane/tests/contract/app/test_git_sync_credentials_app.py`. No list, detail, update or test response contains any credential, and `webhook_secret` appears only in the create and regenerate responses (SC-006)
- [X] T034 [P] [US1] Write connection permission tests in `apps/api/plane/tests/contract/app/test_git_sync_permissions_app.py` for endpoints 1–11 in contracts/app-api.md. A WA can create, edit, test and delete. A member gets `403` on those actions and the reduced list shape. With the feature off, every endpoint returns `404` (US1-7)
- [X] T035 [P] [US1] Write instance-admin tests in `apps/api/plane/tests/contract/app/test_git_sync_instance_admin_app.py`:
  - configuration GET shows only `"set"`/`null` for secrets
  - a `127.0.0.0/8` allowance gets `400`, and any allowance gets `400` on Cloud
  - after `10.20.0.0/16` is allowed, a connection test against `https://10.20.4.7` passes the policy (US1-5)

### Implementation for User Story 1

- [X] T036 [P] [US1] Implement the GitHub provider auth and connection calls in `apps/api/plane/git_sync/providers/github.py`: an RS256 App JWT (`iat=now-60`, `exp=now+540`); installation tokens cached encrypted in Redis until 5 minutes before expiry; `GET /meta` or `/api/v3` version and `GET /app/installations/{id}` checks; `GET /app/installations` for GHES; and `PATCH /app/hook/config` registration. All calls go through `http/client.py` (research.md R8)
- [X] T037 [P] [US1] Implement the GitLab provider auth and connection calls in `apps/api/plane/git_sync/providers/gitlab.py`: the `PRIVATE-TOKEN` header, `GET /api/v4/version`, `GET /groups/{group}` (or `GET /user` when there is no group), and `POST /groups/{id}/hooks` registration. A 403/404 is reported as "will register per project" (research.md R9)
- [X] T038 [US1] Implement `apps/api/plane/git_sync/services/connections.py`. It must:
  - Normalize and validate `base_url` per data-model.md `GitConnection.base_url` and `GitConnection.host_kind`, and derive data-model.md `GitConnection.host`.
  - Run `outbound_policy.check()` and map refusals to `not_reachable_from_cloud`, `blocked_address` or `invalid_scheme`.
  - Validate data-model.md `GitConnection.ca_bundle_pem`.
  - Provide `test_connection(input)`, which returns the checks from contracts/app-api.md § Test response.
  - Provide `create_workspace_connection`, which generates data-model.md `GitConnection.webhook_token` and `GitConnection.webhook_secret_encrypted`, sets data-model.md `GitConnection.status` per its state transitions, and auto-registers the webhook, populating data-model.md `GitConnection.webhook_registered` and `GitConnection.webhook_registration_detail`.
  - Provide `update_connection`, which re-tests before saving, and `regenerate_webhook_secret`.
  - Provide `delete_connection`, which blanks credentials, sets data-model.md `GitConnection.revoked_at`, marks links `needs_reauth` and keeps references (FR-010).
  - Move the status to `needs_reauth` on 401 or on a `CredentialError` from decryption.
- [X] T039 [US1] Implement `ensure_workspace_bot(workspace)` in `apps/api/plane/git_sync/services/bot.py`. It creates the bot `User` (`is_bot=True`, `bot_type="GIT_SYNC"`, unusable password, no `APIToken`) and a `WorkspaceMember(role=15)`, and stores it in data-model.md `GitSyncWorkspaceSetting.bot_user`. `create_workspace_connection` calls it (FR-032, research.md R14)
- [X] T040 [US1] Implement the webhook ingress in `apps/api/plane/git_sync/ingress.py`, following the processing order in contracts/webhook-ingress.md steps 1–8:
  - Read the body as a stream, capped at `GIT_SYNC_MAX_PAYLOAD_BYTES`. For a known token, write a header-only `rejected` log row throttled to 1 per connection per minute, setting data-model.md `GitSyncLog.unverified`.
  - Look up the token, using a dummy compare for an unknown token, then verify in constant time and return a uniform 401.
  - Acknowledge with `202` and store nothing when the feature is off.
  - Store malformed JSON as `rejected`.
  - Run the host check and the github.com installation-match check.
  - Insert with `ON CONFLICT (source_key, delivery_id) DO NOTHING`, filling data-model.md `GitEventDelivery.source_key`, `GitEventDelivery.delivery_id` and `GitEventDelivery.status`.
  - Write one inbound `GitSyncLog` row.
  - Queue `process_delivery.delay` with `transaction.on_commit`, then return `202`.
  - Never log the body, secret headers or the path token.
- [X] T041 [US1] Add the ingress routes (`webhooks/github/`, `webhooks/github-enterprise/<webhook_token>/`, `webhooks/gitlab/<webhook_token>/`) and the github.com App install callback (`github/install/callback/`) to `apps/api/plane/git_sync/urls.py`. Add a per-IP 50 requests/s throttle. The install callback validates the state, which is bound to the WA, session and workspace, verifies the installation with the App JWT, and upserts the github.com connection (contracts/webhook-ingress.md)
- [X] T042 [US1] Mask the `webhook_token` path segment in the API access log by extending the request-logging middleware in `apps/api/plane/middleware/logger.py` (contracts/webhook-ingress.md, "Steps 1–3 must not log …")
- [X] T043 [US1] Add a `process_delivery(delivery_id)` stub task that marks the delivery `processing`, then `processed` (US3 replaces the body), and a `register_webhooks(connection_id)` task, in `apps/api/plane/git_sync/tasks.py`
- [X] T044 [US1] Add the connection serializers to `apps/api/plane/app/serializers/git_sync.py`:
  - `GitConnectionSerializer`: the full shape from contracts/app-api.md § Connection, with credentials only as `"set"`/`null` and a `show_secret` context flag for the create and regenerate responses.
  - `GitConnectionReducedSerializer`: `id, provider, host, account_login, kind, owner, status` only (FR-009).
  - A create/test input serializer with write-only `access_token`, `private_key` and `webhook_secret`.
- [X] T045 [US1] Implement the connection views in `apps/api/plane/app/views/git_sync/connection.py`: endpoints 1 and 2 (settings GET/PATCH, base fields only), 3–10 (list, unsaved test, create, detail, PATCH, saved test, regenerate secret, delete) and 11 (install URL with a bound state, kept in Redis). Use `allow_permission` for WA, owner checks for personal connections and `require_git_sync_enabled`, per the contracts/app-api.md roles column
- [X] T046 [US1] Register endpoints 1–11 in `apps/api/plane/app/urls/git_sync.py`
- [X] T047 [P] [US1] Implement the instance-admin views in `apps/api/plane/license/api/views/git_sync.py`: configuration GET/PATCH (secrets write-only, omitted means unchanged, `null` clears), network allowances GET (with `inherited` and `is_cloud`), POST (validated through `outbound_policy.validate_allowance`) and DELETE, and the per-workspace `PATCH git-sync/workspaces/{slug}/`, which writes data-model.md `GitSyncWorkspaceSetting.is_enabled`. Register the routes in `apps/api/plane/license/urls.py` (contracts/instance-admin-api.md)
- [X] T048 [P] [US1] Add a Git Sync admin service (configuration, allowances, workspace flag) in `packages/services/src/instance/git-sync.service.ts` and export it from `packages/services/src/instance/index.ts`
- [X] T049 [US1] Build the admin Git Sync page in `apps/admin/app/(all)/(dashboard)/git-sync/page.tsx`, with a GitHub App credentials form ("Set · Replace" fields), a GitLab OAuth app form, a default-enablement toggle, and a network allowances table with the inherited webhook allowances listed read-only. Add a sidebar entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`
- [X] T050 [P] [US1] Create the web connection service in `apps/web/services/git-sync/connection.service.ts`, extending `APIService`, for endpoints 1–11
- [X] T051 [US1] Create `GitConnectionStore` in `apps/web/store/git-sync/connection.store.ts` (list, create, test, update, delete, regenerate, settings) and register it on `RootStore` in `apps/web/store/root.store.ts`
- [X] T052 [P] [US1] Build the connection list in `apps/web/components/git-sync/connections/list.tsx` with the FR-009 columns and the reduced view for non-admins
- [X] T053 [P] [US1] Build the Test-connection results panel in `apps/web/components/git-sync/connections/test-results.tsx`, showing per check: ✓/✗, HTTP status, ms, excerpt and the refused redirect target
- [X] T054 [P] [US1] Build the secret-shown-once dialog in `apps/web/components/git-sync/connections/secret-once-dialog.tsx`, with copy buttons and a "registered automatically" or "add manually" message
- [X] T055 [P] [US1] Build the replace-credential control in `apps/web/components/git-sync/connections/replace-credential.tsx`, which shows "Set · Replace" and never prefills a value
- [X] T056 [US1] Build the add-connection modal in `apps/web/components/git-sync/connections/create-modal.tsx`. Steps: provider → host kind → credentials → CA bundle → *Test connection* → Save → secret dialog. github.com goes through the install URL instead
- [X] T057 [US1] Add the workspace Git Sync settings route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`, register it in `apps/web/app/routes/core.ts`, and add a Git Sync card on `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`. Both are hidden when `git_sync_enabled` is false
- [X] T058 [US1] Add the US1 strings (connection forms, test results, errors including the Cloud message from US1-4, admin page) to `packages/i18n/src/locales/en/git-sync.json` and every other locale, using the `translate` skill

**Checkpoint**: Connections work end to end. Tests T031–T035 pass, and quickstart.md S1 behaves as described.

---

## Phase 4: User Story 2 - Project lead links repositories and configures automation (Priority: P1)

**Goal**: A project admin can browse a usable connection's repositories (up to 5,000), link one or more of them to the project, map the five Git events to project states, and unlink. A repository can be linked to several projects. Workspace default mappings pre-fill new links.

**Independent Test**: With one workspace connection, link a repository to WEB and API and set *PR opened → In Review* on WEB. Both links are listed, and the mapping persists after a reload (quickstart.md S2).

### Tests for User Story 2 ⚠️

- [X] T059 [P] [US2] Write repository-browser unit tests in `apps/api/plane/tests/unit/git_sync/test_repositories.py`. Cover: pagination follows the `Link` header and stops at 5,000 with `truncated: true`; search filtering; and an upsert by `(workspace, host, provider_repo_id)` that updates `full_path` on rename
- [X] T060 [P] [US2] Write link contract tests in `apps/api/plane/tests/contract/app/test_git_sync_links_app.py`:
  - a PA can link, edit and unlink; a member gets `403` on those actions and on the browser (US2-5)
  - the same repository can be linked to two projects (US2-2)
  - a state from another project is rejected with `400`
  - defaults pre-fill only the states that exist (US2-6)
  - unlinking keeps the references (US2-4)
  - the bot becomes a `ProjectMember(role=15)` on the first link
- [X] T061 [P] [US2] Write public API link tests in `apps/api/plane/tests/contract/api/test_git_sync_public_api.py`, covering list and create with API-key auth under the same PA and usable-connection rules (FR-048)

### Implementation for User Story 2

- [X] T062 [P] [US2] Add repository listing to `apps/api/plane/git_sync/providers/github.py`: `GET /installation/repositories` (per_page 100) for App connections, `GET /user/repos?affiliation=…` for personal connections, and `GET /repos/{owner}/{repo}` by id to verify reachability (research.md R20)
- [X] T063 [P] [US2] Add repository listing to `apps/api/plane/git_sync/providers/gitlab.py` (`GET /groups/{id}/projects?include_subgroups=true&search=`, `GET /projects?membership=true&search=`, `GET /projects/{id}`) and a project-hook registration `POST /projects/{id}/hooks` for the link-time fallback (research.md R9/R20)
- [X] T064 [US2] Implement `apps/api/plane/git_sync/services/repositories.py`: `browse(connection, user, search, cursor)`, which stops at 5,000, sets `truncated` and caches results for 2 minutes per `(connection, user, query)`, and `upsert_repository(workspace, connection, provider_payload)`, which keys on data-model.md `GitRepository.provider_repo_id` and `GitRepository.host` and refreshes data-model.md `GitRepository.full_path`, `GitRepository.default_branch`, `GitRepository.visibility` and `GitRepository.last_seen_at`
- [X] T065 [US2] Implement `apps/api/plane/git_sync/services/links.py`:
  - `create_link(user, project, connection_id, provider_repo_id, state_mapping, public_full_details)` checks that the user is a PA and that `connection ∈ GitConnection.objects.usable_by(user, workspace)`, and verifies reachability with a provider call.
  - It validates data-model.md `GitRepositoryLink.state_mapping`, pre-fills it from data-model.md `GitSyncWorkspaceSetting.default_state_mapping` by state name, and sets data-model.md `GitRepositoryLink.access_owner` when the connection is personal.
  - It registers the GitLab project hook or the personal-link repository hook into data-model.md `GitRepositoryLink.webhook_detail` when no group or App hook covers the repository.
  - It calls `ensure_bot_project_member`.
  - Also implement `update_link` and `unlink` (a soft delete; FR-019).
- [X] T066 [US2] Add `ensure_bot_project_member(project)` to `apps/api/plane/git_sync/services/bot.py`, creating `ProjectMember(role=15)` (Member, never Admin) (FR-032)
- [X] T067 [US2] Add the link serializers (`GitRepositoryLinkSerializer` with repository, connection reduced shape, `access_owner`, `state_mapping`, `status` and `public_full_details`) and the browser result serializer to `apps/api/plane/app/serializers/git_sync.py`
- [X] T068 [US2] Implement endpoint 12 (repository browser, PA of at least one project plus a usable connection) in `apps/api/plane/app/views/git_sync/repository.py` and endpoints 13–16 (links list, create, PATCH, DELETE) in `apps/api/plane/app/views/git_sync/link.py`. Register them in `apps/api/plane/app/urls/git_sync.py`
- [X] T069 [US2] Extend the settings PATCH (endpoint 2) in `apps/api/plane/app/views/git_sync/connection.py` to accept data-model.md `GitSyncWorkspaceSetting.default_state_mapping`, with keys restricted to `GitEventKey` values (FR-020)
- [X] T070 [P] [US2] Implement the public API links list and create in `apps/api/plane/api/views/git_sync.py` with `@extend_schema`, add serializers in `apps/api/plane/api/serializers/git_sync.py`, and register the routes in `apps/api/plane/api/urls/git_sync.py`, included from `apps/api/plane/api/urls/__init__.py`. The views call `services/links.py` as the key's user (contracts/public-api.md)
- [X] T071 [P] [US2] Create the web link service in `apps/web/services/git-sync/link.service.ts` for endpoints 12–16
- [X] T072 [US2] Create `GitLinkStore` in `apps/web/store/git-sync/link.store.ts` and register it in `apps/web/store/root.store.ts`
- [X] T073 [P] [US2] Build the repository browser in `apps/web/components/git-sync/project/repository-browser.tsx`, with search and a "narrow your search" notice when `truncated`
- [X] T074 [P] [US2] Build the state-mapping form in `apps/web/components/git-sync/project/state-mapping-form.tsx`: 5 events × project states, each optional
- [X] T075 [US2] Build the link-repository modal in `apps/web/components/git-sync/project/link-repository-modal.tsx`, with a connection picker limited to usable connections, the browser and the mapping form
- [X] T076 [US2] Build the links list in `apps/web/components/git-sync/project/links-list.tsx`, showing connection, access owner, a status badge, edit and unlink
- [X] T077 [US2] Add the project Git Sync settings route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx` (members read, PA edits), register it in `apps/web/app/routes/core.ts`, and add a nav entry in `packages/constants/src/settings/project.ts`
- [X] T078 [US2] Add a default state mappings section (state names per event) to the workspace Git Sync settings page in `apps/web/components/git-sync/connections/default-mappings.tsx` and mount it in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`
- [X] T079 [US2] Add the US2 strings to `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

**Checkpoint**: US1 and US2 both work on their own. Tests T059–T061 pass.

---

## Phase 5: User Story 3 - Git activity appears on the work item (Priority: P1)

**Goal**: Branches, PRs/MRs and commits that mention an identifier in a linked repository appear in the work item's Development panel within seconds, with state, Draft label and CI status, under the same visibility as the item. Data stays isolated per workspace.

**Independent Test**: Push `web-123-fix-login` and open a PR "Fix login redirect (WEB-123)" in a repository linked to WEB. Both appear in WEB-123's panel within 30 s, with state and CI (quickstart.md S3 step 1).

### Tests for User Story 3 ⚠️

- [X] T080 [P] [US3] Write parser tests in `apps/api/plane/tests/unit/git_sync/test_references.py`:
  - `web-123-fix-login`, `(web-123)` and `feature/WEB-123` match
  - `NOT-A-WEB-123`, `a1WEB-123`, `WEB-123abc` and identifiers inside URLs or code spans do not
  - closing keywords with lists (`Fixes WEB-1, WEB-2`) set `closing_keyword`
  - resolution ignores unlinked projects (`FIN-9`), deleted, archived and draft items, and follows moved items
- [X] T081 [P] [US3] Write normalizer tests in `apps/api/plane/tests/unit/git_sync/test_normalize.py`. Each GitHub and GitLab sample payload maps to the normalized event and acting account given in the table in contracts/webhook-ingress.md
- [X] T082 [P] [US3] Write processing tests in `apps/api/plane/tests/unit/git_sync/test_process_delivery.py`. Cover: upserts of branch, PR and commit; CI status updates; PR reference reconciliation on edit (a dropped mention is soft-deleted); a redelivered event creates no duplicate references (US3-6); a renamed repository is matched by its provider id; and a repository 404 sets `repo_not_found`
- [X] T083 [P] [US3] Write isolation contract tests in `apps/api/plane/tests/contract/app/test_git_sync_isolation_app.py`. Two workspaces link the same repository; a delivery through workspace A's connection never creates, changes or shows data in B; a github.com delivery fans out only to connections holding that installation; and an unlinked project's `FIN-9` is never referenced (SC-007)
- [X] T084 [P] [US3] Write Development-panel contract tests in `apps/api/plane/tests/contract/app/test_git_sync_development_guest_app.py`. Cover: at most 20 commits, newest first, with `commits_total` (US3-4); the Draft label; `git_author_email` never returned; a restricted guest gets `403` on items they may not see and `200` on items they may; and the public API `development/` endpoint, including the deprecated `issues/` path, follows the same rule (FR-024)

### Implementation for User Story 3

- [X] T085 [P] [US3] Implement `normalize(event_type, payload)` for GitHub in `apps/api/plane/git_sync/providers/github.py`, covering `create`, `push`, `pull_request.*`, `check_suite`, `check_run`, `status`, `repository.*` and `installation*`. Map payload fields to data-model.md `GitPullRequest.state`, `GitPullRequest.is_draft` and `GitPullRequest.ci_status`
- [X] T086 [P] [US3] Implement `normalize(event_type, payload)` for GitLab in `apps/api/plane/git_sync/providers/gitlab.py`, covering `Push Hook` (including `before=000…0` as a branch creation), `Merge Request Hook` actions and `Pipeline Hook`. `System Hook` and `Note Hook` are ignored. Map fields to data-model.md `GitPullRequest.state`, `GitPullRequest.is_draft` and `GitPullRequest.ci_status`
- [X] T087 [US3] Implement `apps/api/plane/git_sync/services/references.py`:
  - `parse(text, source)` uses the research.md R11 regex, URL and code masking, branch splitting on `/`, and closing-keyword lists.
  - `resolve(workspace, repository, identifiers)` covers only projects with an active link to the repository; skips deleted, archived and draft items; and follows moved items through `IssueSequence`.
  - `reconcile_references(target, found)` creates or soft-deletes references, setting data-model.md `GitWorkItemReference.source`, `GitWorkItemReference.closing_keyword` and `GitWorkItemReference.repository_link`, and keeps the invariant in data-model.md § GitWorkItemReference.
- [X] T088 [US3] Replace the `process_delivery` stub in `apps/api/plane/git_sync/tasks.py`:
  - Resolve the receiving workspaces: github.com fans out by data-model.md `GitConnection.installation_id`; every other provider uses the delivery's connection.
  - Normalize the event.
  - Upsert `GitRepository`, `GitBranch`, `GitPullRequest` and `GitCommit`, setting data-model.md `GitCommit.on_default_branch`, and storing data-model.md `GitCommit.git_author_name` and `GitCommit.git_author_email` as text only.
  - Update the CI status.
  - Handle `repo_changed` (rename or transfer → `full_path`; deleted → link `repo_not_found`) and `installation_changed` (connection status).
  - Call `references.reconcile_references`.
  - Write one inbound `GitSyncLog` row per affected link, with `project` set.
  - Set data-model.md `GitEventDelivery.status`, `GitEventDelivery.attempts` and `GitEventDelivery.processed_at`; when retries run out, mark the delivery `failed`.
  - Leave hook points for automation (US4) and write-back (US5).
- [X] T089 [US3] Implement `can_view_development(user, issue)` in `apps/api/plane/git_sync/services/visibility.py`, reusing `issue_hidden_from_guest` from `apps/api/plane/app/permissions/base.py` and the project-membership rules (FR-024, research.md R16)
- [X] T090 [US3] Implement `get_development_info(issue, user)` in `apps/api/plane/git_sync/services/visibility.py`. It returns branches, PRs, the 20 most recent commits by `committed_at`, `commits_total`, and `can_create_branch`/`links` for EDIT only, all filtered by `workspace_id`
- [X] T091 [US3] Add the Development response serializers (contracts/app-api.md § Development response; no `git_author_email`) to `apps/api/plane/app/serializers/git_sync.py`, and implement endpoint 17 in `apps/api/plane/app/views/git_sync/development.py`. Register it in `apps/api/plane/app/urls/git_sync.py`
- [X] T092 [US3] Add the public API `GET …/work-items/{work_item_id}/development/` and the deprecated `…/issues/{issue_id}/development/` to `apps/api/plane/api/views/git_sync.py` and `apps/api/plane/api/urls/git_sync.py`, using the `old_url_patterns` convention and without `can_create_branch` (contracts/public-api.md)
- [X] T093 [P] [US3] Create the web development service in `apps/web/services/git-sync/development.service.ts`
- [X] T094 [US3] Create `GitDevelopmentStore` in `apps/web/store/git-sync/development.store.ts`, keyed by issue id, and register it in `apps/web/store/root.store.ts`
- [X] T095 [P] [US3] Build `apps/web/components/git-sync/development-panel/branches.tsx`, with external links opened with `target="_blank" rel="noopener noreferrer"`
- [X] T096 [P] [US3] Build `apps/web/components/git-sync/development-panel/pull-requests.tsx`, with a state badge, a **Draft** label and a CI icon
- [X] T097 [P] [US3] Build `apps/web/components/git-sync/development-panel/commits.tsx`, listing the 20 latest commits with "+N more" text
- [X] T098 [US3] Build `apps/web/components/git-sync/development-panel/root.tsx`, a collapsible sidebar group. Mount it in `apps/web/components/issues/issue-detail/sidebar.tsx` and in the peek view `apps/web/components/issues/peek-overview/properties.tsx`, shown only when `git_sync_enabled` is set
- [X] T099 [US3] Add the US3 strings to `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

**Checkpoint**: The P1 stories (US1–US3) are complete, and this is the MVP. References appear on items, isolation holds, and tests T080–T084 pass.

---

## Phase 6: User Story 4 - Work items move automatically, credited to the right person (Priority: P2)

**Goal**: Mapped events and closing keywords move items, exactly once per delivery, never out of the *Completed* group. Each change is credited to a verified Plane user or the *Git Sync* bot and recorded in activity with Git context.

**Independent Test**: With *PR opened → In Review* and *PR merged → Done* mapped, open and then merge a referencing PR as a member with a personal connection. WEB-123 moves twice, and the activity reads "<member> moved WEB-123 to Done via #482" (quickstart.md S3 steps 2 and 4).

### Tests for User Story 4 ⚠️

- [X] T100 [P] [US4] Write automation tests in `apps/api/plane/tests/unit/git_sync/test_automation.py`. Cover: the completed-group guard (US4-4); an unmapped event (US4-7); a deleted mapped state that is logged (US4-8); the same state; a duplicate delivery and a replay producing one change and one `GitAutomationRun` (US4-5, SC-004); closing keywords on merge and on a push to the default branch (US4-2, US4-3); and closing keywords having no effect when `pr_merged` is unmapped
- [X] T101 [P] [US4] Write identity tests in `apps/api/plane/tests/unit/git_sync/test_identity.py`. Cover: a personal connection wins over a verified email, which wins over the bot; a spoofed commit author email never selects a user (US4-6); pushes are credited to the pusher; a mapped user without edit permission falls back to the bot with the Git login shown; and verified-email lookups are cached for 1 hour
- [X] T102 [P] [US4] Write activity tests in `apps/api/plane/tests/contract/app/test_git_sync_activity_app.py`. An automated change produces an `IssueActivity` whose serialized form includes the `git_sync` block (origin, event, `source_label`, `source_url`, `provider_actor_login`), and notifications are queued as for a manual change (FR-029)

### Implementation for User Story 4

- [X] T103 [P] [US4] Add verified-email lookups: `get_user_verified_email(login)` (`GET /users/{login}` `email`) in `apps/api/plane/git_sync/providers/github.py` and `get_user_public_email(id)` (`GET /users/{id}` `public_email`) in `apps/api/plane/git_sync/providers/gitlab.py` (research.md R14)
- [X] T104 [US4] Implement `resolve_actor(workspace, project, connection, acting_account)` in `apps/api/plane/git_sync/services/identity.py`. It matches a personal connection by data-model.md `GitConnection.provider_user_id` and `GitConnection.host`, then a verified provider email against an active `WorkspaceMember`, then checks project edit permission, and falls back to data-model.md `GitSyncWorkspaceSetting.bot_user`. Commit emails are never used (FR-030/031)
- [X] T105 [US4] Implement `apply(event, link, issue, delivery_key)` in `apps/api/plane/git_sync/services/automation.py`, following research.md R13:
  - Run in `transaction.atomic()` with `select_for_update()`.
  - Apply the guard order: deleted/archived → completed group → unmapped or missing state (with a sync-log note) → same state.
  - Insert `GitAutomationRun` first and skip on `IntegrityError`, recording data-model.md `GitAutomationRun.delivery_key`, `GitAutomationRun.event_key`, `GitAutomationRun.outcome` and `GitAutomationRun.epoch`.
  - Change the state and queue `issue_activity.delay(..., origin="git_sync", notification=True, epoch=run.epoch)`.
  - Map closing keywords to the link's `pr_merged` state, using data-model.md `GitRepositoryLink.state_mapping`.
- [X] T106 [US4] Wire automation into `process_delivery` in `apps/api/plane/git_sync/tasks.py`. For each affected link and referenced issue, map the normalized event to its `GitEventKey` and call `automation.apply` with `delivery_key = "{source_key}:{delivery_id}"`. Apply closing keywords on `pr_merged`, and on a `push` where `on_default_branch` is true. Each project uses its own mapping
- [X] T107 [US4] Extend `IssueActivitySerializer` in `apps/api/plane/app/serializers/issue.py` to annotate a `git_sync` block when a `GitAutomationRun` matches `(issue_id, epoch)`, using data-model.md `GitAutomationRun.source_label`, `GitAutomationRun.source_url` and `GitAutomationRun.provider_actor_login` (contracts/app-api.md § Activity serializer extension)
- [X] T108 [P] [US4] Add `git_sync?: TGitSyncActivityContext` to the activity type in `packages/types/src/activity.ts`
- [X] T109 [US4] Render "{actor} moved {ID} to {State} via {source_label}" with a Git Sync origin icon and a link in the activity list under `apps/web/components/issues/issue-detail/issue-activity/activity/`, adding a `git-sync` activity component
- [X] T110 [US4] Add the US4 strings to `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

**Checkpoint**: Automation works, is idempotent, and credits only verified identities. Tests T100–T102 pass.

---

## Phase 7: User Story 5 - Reviewers see work-item context on the PR (Priority: P2)

**Goal**: Plane keeps exactly one summary comment per referencing PR, edited in place. Updates are debounced over 5 s and skipped when unchanged; the comment is recreated if it was deleted and is minimal on public repositories. Workspace admins can switch it off.

**Independent Test**: Open a private-repo PR mentioning WEB-123 and API-7. One comment lists both items. Moving API-7 to *Done* edits the same comment within about 5 s (quickstart.md S3 step 3).

### Tests for User Story 5 ⚠️

- [X] T111 [P] [US5] Write renderer tests in `apps/api/plane/tests/unit/git_sync/test_summary_render.py`. Cover: private and public variants, including public with `public_full_details`; the `<details>` collapse above 10 items with a counts summary; Markdown escaping and `@`-mention neutralization; omission of deleted and archived items; the "No Plane work items…" body when no references remain; and a stable fingerprint
- [X] T112 [P] [US5] Write write-back tests in `apps/api/plane/tests/unit/git_sync/test_summary_writeback.py`. Cover: debounce via `SET NX EX 5` producing one edit per burst (US5-6); an unchanged fingerprint making no call; a 404 on edit making a POST and storing the new id; the workspace toggle off or the connection not `connected` making no calls (US5-4); and the earliest-created connected link's connection being used
- [X] T113 [P] [US5] Write link-setting tests in `apps/api/plane/tests/contract/app/test_git_sync_public_details_app.py`. Turning on `public_full_details` for a public repository without `confirm_public_details: true` gets `400` (US5-3)

### Implementation for User Story 5

- [X] T114 [P] [US5] Add comment create and edit calls: GitHub `POST/PATCH /repos/{o}/{r}/issues/{number}/comments[/{id}]` in `apps/api/plane/git_sync/providers/github.py`, and GitLab `POST/PUT /projects/{id}/merge_requests/{iid}/notes[/{note_id}]` in `apps/api/plane/git_sync/providers/gitlab.py`
- [X] T115 [US5] Implement `render(pull_request, workspace)` and `upsert(pull_request)` in `apps/api/plane/git_sync/services/summary_comment.py`, following contracts/pr-summary-comment.md. Choose the variant from data-model.md `GitRepository.visibility` and `GitRepositoryLink.public_full_details`, store data-model.md `GitPRSummaryComment.provider_comment_id` and `GitPRSummaryComment.fingerprint`, and check data-model.md `GitSyncWorkspaceSetting.summary_comment_enabled` and `GitConnection.status`
- [X] T116 [US5] Add a `write_back_summary(pull_request_id)` task and an `enqueue_write_back(pr_id)` helper (Redis `SET git_sync:wb:{pr_id} NX EX 5`, then `apply_async(countdown=5)`) to `apps/api/plane/git_sync/tasks.py`. Call it from `process_delivery` on PR opened, edited, synchronized or reference changes
- [X] T117 [US5] Add an `Issue` `post_save` handler (and an assignee m2m handler) in `apps/api/plane/git_sync/signals.py`. When state, name, priority or assignees change on an issue with PR references, it enqueues write-back for each referencing PR (FR-033)
- [X] T118 [US5] Extend the link PATCH (endpoint 15) in `apps/api/plane/app/views/git_sync/link.py` to require `confirm_public_details: true` when it turns on data-model.md `GitRepositoryLink.public_full_details` for a public repository. Extend the settings PATCH (endpoint 2) in `apps/api/plane/app/views/git_sync/connection.py` to accept data-model.md `GitSyncWorkspaceSetting.summary_comment_enabled`
- [X] T119 [P] [US5] Add the "full details in public repositories" toggle with a warning dialog to `apps/web/components/git-sync/project/links-list.tsx`
- [X] T120 [P] [US5] Add the summary-comment on/off toggle to the workspace Git Sync settings in `apps/web/components/git-sync/connections/summary-comment-toggle.tsx` and mount it in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`
- [X] T121 [US5] Add the US5 strings to `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

**Checkpoint**: The single-comment invariant holds. Tests T111–T113 pass.

---

## Phase 8: User Story 6 - Create a branch or a draft PR from a work item (Priority: P3)

**Goal**: A user who can edit an item can create `<identifier>-<slugified-title>` from the default branch of a linked repository, and open a draft PR from it, with no overwrite of existing branches.

**Independent Test**: On WEB-123 "Fix login redirect", *Create branch*, then *Open draft PR*. `web-123-fix-login-redirect` and a draft PR whose title contains WEB-123 exist on the provider and in the panel. Repeating *Create branch* reports "branch exists" (quickstart.md S4).

### Tests for User Story 6 ⚠️

- [X] T122 [P] [US6] Write action tests in `apps/api/plane/tests/unit/git_sync/test_actions.py`. Cover: slug generation (lower case, ≤ 100 chars, no trailing `-`); a provider "already exists" response linking the existing branch (US6-3); the draft flag (GitHub) or `Draft: ` prefix (GitLab); a provider rejection recorded in the sync log with a redacted message (US6-5); and the immediate upsert into the panel
- [X] T123 [P] [US6] Write action permission tests in `apps/api/plane/tests/contract/app/test_git_sync_actions_app.py`. A guest or a user without edit permission gets `403` (US6-4); a `needs_reauth` connection is refused; `link_id` is required when there are several links (US6-2)

### Implementation for User Story 6

- [X] T124 [P] [US6] Add `create_branch` (`GET /git/ref/heads/{default}`, then `POST /git/refs`, mapping a 422 "Reference already exists") and `create_draft_pr` (`POST /pulls {draft:true}`) to `apps/api/plane/git_sync/providers/github.py`
- [X] T125 [P] [US6] Add `create_branch` (`POST /projects/{id}/repository/branches`, mapping a 400 "already exists") and `create_draft_mr` (`POST /merge_requests` with a `Draft: ` title) to `apps/api/plane/git_sync/providers/gitlab.py`
- [X] T126 [US6] Implement `create_branch(user, issue, link_id)` and `open_draft_pr(user, issue, link_id, branch_name)` in `apps/api/plane/git_sync/services/actions.py`, following research.md R21. Check edit permission and data-model.md `GitConnection.status` == `connected`; the branch comes from data-model.md `GitRepository.default_branch`. Upsert `GitBranch` or `GitPullRequest` plus a reference immediately
- [X] T127 [US6] Implement endpoints 18 and 19 in `apps/api/plane/app/views/git_sync/action.py` (`201` created, or `200 {created:false, message:"branch_exists"}`) and register them in `apps/api/plane/app/urls/git_sync.py`
- [X] T128 [P] [US6] Add `createBranch` and `openDraftPr` to `apps/web/services/git-sync/development.service.ts` and the matching actions to `apps/web/store/git-sync/development.store.ts`
- [X] T129 [P] [US6] Build `apps/web/components/git-sync/actions/repo-picker.tsx`, shown when the item has more than one active link
- [X] T130 [US6] Build `apps/web/components/git-sync/actions/create-branch-button.tsx` and `apps/web/components/git-sync/actions/open-draft-pr-button.tsx`, with toast errors from `@plane/blocks/toast` carrying the redacted provider message. Mount them in the header of `apps/web/components/git-sync/development-panel/root.tsx` for EDIT users with at least one active link
- [X] T131 [US6] Add the US6 strings to `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

**Checkpoint**: The actions work and respect permissions. Tests T122–T123 pass.

---

## Phase 9: User Story 7 - Personal connections (Priority: P3)

**Goal**: Members connect their own GitHub or GitLab account through OAuth, bound to their user and session, or with a personal token for self-managed hosts. Only the owner can use the connection. Removing a member revokes it.

**Independent Test**: A member connects GitHub through OAuth; a PR they merge moves the item with them as the actor; another project admin cannot browse or link through that connection (quickstart.md S5).

### Tests for User Story 7 ⚠️

- [X] T132 [P] [US7] Write OAuth state tests in `apps/api/plane/tests/contract/app/test_git_sync_oauth_state_app.py`. A missing, expired, reused or other-user/other-session state redirects with `error=invalid_state` and creates or changes nothing; a valid callback upserts one personal connection (US7-1, US7-2)
- [X] T133 [P] [US7] Write personal-connection tests in `apps/api/plane/tests/contract/app/test_git_sync_personal_connection_app.py`:
  - admin B gets `403` from the browser on A's connection and when linking with it, through both the app and the public API (US7-3)
  - A can link through their own connection, and `access_owner` is shown (US7-4)
  - members see only the reduced shape (US7-6)
  - a deactivated member's connection becomes `needs_reauth` with credentials erased, and its links become `needs_reauth` (US7-5, FR-013)

### Implementation for User Story 7

- [X] T134 [P] [US7] Add user-to-server OAuth to `apps/api/plane/git_sync/providers/github.py`: the authorize URL, the code exchange through the safe client, `GET /user`, and refresh-token handling that writes data-model.md `GitConnection.refresh_token_encrypted` and `GitConnection.token_expires_at`
- [X] T135 [P] [US7] Add OAuth with PKCE to `apps/api/plane/git_sync/providers/gitlab.py`: the authorize URL, the code exchange, `GET /user` and refresh. Use the instance GitLab OAuth app for gitlab.com, or data-model.md `GitConnection.oauth_client_id` and `GitConnection.oauth_client_secret_encrypted` of the workspace's connection for that host
- [X] T136 [US7] Implement `start_oauth` (32-byte state stored in Redis at `git_sync:oauth:{state}` with `{user_id, session hash, workspace_id, provider, host, pkce_verifier}` and a 10-minute TTL), `complete_oauth` (`GETDEL`, then match user and session) and `create_personal_token_connection` in `apps/api/plane/git_sync/services/connections.py`. Each sets data-model.md `GitConnection.kind`, `GitConnection.owner` and `GitConnection.provider_user_id` (research.md R10)
- [X] T137 [US7] Add the OAuth callback route `oauth/<provider>/callback/` to `apps/api/plane/git_sync/urls.py`. It redirects to `{WEB_URL}/settings/profile/connections?connected=1` or `?error=invalid_state` (contracts/webhook-ingress.md § OAuth callback)
- [X] T138 [US7] Implement endpoints 23–25 (`users/me/git-sync/connections/`, `oauth/start/`, `token/`) in `apps/api/plane/app/views/git_sync/connection.py` and register them in `apps/api/plane/app/urls/git_sync.py`
- [X] T139 [US7] Add `WorkspaceMember` `is_active=False`/delete and user-deactivation handlers to `apps/api/plane/git_sync/signals.py`. They revoke the member's personal connections in that workspace (erase credentials, set data-model.md `GitConnection.revoked_at` and `GitConnection.status`), set the links made through them to `needs_reauth`, and notify project admins through the existing in-app notification task (FR-013, US7-5)
- [X] T140 [P] [US7] Add a `connections` entry to `PROFILE_SETTINGS` in `packages/constants/src/settings/profile.ts`
- [X] T141 [P] [US7] Add the personal-connection methods (list, OAuth start, token, delete) to `apps/web/services/git-sync/connection.service.ts` and `apps/web/store/git-sync/connection.store.ts`
- [X] T142 [US7] Build `apps/web/components/git-sync/personal/profile-connections.tsx`: personal connections per workspace, *Connect GitHub/GitLab*, a personal token form for self-managed hosts, delete, status, and handling of `?connected=1` and `?error=invalid_state`. Render it for the `connections` tab under `apps/web/app/(all)/settings/profile/[profileTabId]/`
- [X] T143 [US7] Add the US7 strings to `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

**Checkpoint**: Personal connections are usable only by their owner. Tests T132–T133 pass.

---

## Phase 10: User Story 8 - Sync log and replay (Priority: P3)

**Goal**: Workspace admins see 30 days of redacted inbound and outbound log rows, project admins see only their projects' rows, admins can replay deliveries, and old rows are deleted.

**Independent Test**: A bad-token delivery gets `401` and no row. A valid delivery shows its event, delivery id, repository and result; outbound rows show `PRIVATE-TOKEN: [REDACTED]`; replay changes nothing (quickstart.md S6).

### Tests for User Story 8 ⚠️

- [X] T144 [P] [US8] Write sync-log contract tests in `apps/api/plane/tests/contract/app/test_git_sync_sync_log_app.py`:
  - a WA sees all rows of their workspace and none from other workspaces
  - a PA sees only rows for the projects they administer, and rows without a project are hidden from them (US8-3)
  - detail responses are redacted (US8-2)
  - replay is WA-only, returns `202`, and causes no second state change (US8-4)
- [X] T145 [P] [US8] Write retention tests in `apps/api/plane/tests/unit/git_sync/test_retention.py`. `GitSyncLog` and `GitEventDelivery` rows older than 30 days are deleted and newer rows are kept (US8-5)

### Implementation for User Story 8

- [X] T146 [US8] Add `replay_delivery(delivery_id)` to `apps/api/plane/git_sync/tasks.py`. It moves the same row through `processing` and reprocesses it against the current links and mappings, reusing the original `delivery_key` so `GitAutomationRun` still blocks repeats. Add `delete_old_sync_logs`, which deletes `GitSyncLog` and `GitEventDelivery` rows older than 30 days (research.md R18)
- [X] T147 [US8] Register `delete_old_sync_logs` in the Celery beat schedule in `apps/api/plane/celery.py`, daily at 03:50 UTC
- [X] T148 [US8] Add the sync-log list and detail serializers (detail includes the redacted `payload`) to `apps/api/plane/app/serializers/git_sync.py`. Implement endpoints 20–22 in `apps/api/plane/app/views/git_sync/sync_log.py`, with the WA/PA scoping filtered on data-model.md `GitSyncLog.project`, and register them in `apps/api/plane/app/urls/git_sync.py`
- [X] T149 [P] [US8] Create the web sync-log service in `apps/web/services/git-sync/sync-log.service.ts` and `GitSyncLogStore` in `apps/web/store/git-sync/sync-log.store.ts`, registered in `apps/web/store/root.store.ts`
- [X] T150 [P] [US8] Build `apps/web/components/git-sync/sync-log/table.tsx`, modelled on the presentation in `apps/web/components/web-hooks`, with columns time, direction, event/method, repository, result, status and duration, plus filters
- [X] T151 [P] [US8] Build `apps/web/components/git-sync/sync-log/detail.tsx` (a drawer with redacted headers and body) and `apps/web/components/git-sync/sync-log/replay-button.tsx` (WA only)
- [X] T152 [US8] Add the route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/logs/page.tsx` (WA, or PA filtered) and register it in `apps/web/app/routes/core.ts`
- [X] T153 [US8] Add the US8 strings to `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

**Checkpoint**: The sync log is scoped, redacted and replayable. Tests T144–T145 pass.

---

## Phase 11: User Story 9 - Legacy GitHub integration is migrated (Priority: P3)

**Goal**: Legacy GitHub integration data becomes one Git Sync connection plus repository links per workspace, idempotently and without touching legacy rows. The legacy page shows a read-only banner.

**Independent Test**: Seed one legacy integration with two repository syncs, then open Git Sync settings twice. There is one migrated connection and two links, nothing is duplicated, the legacy rows are unchanged and the banner is shown (quickstart.md S7).

### Tests for User Story 9 ⚠️

- [X] T154 [P] [US9] Write migration tests in `apps/api/plane/tests/contract/app/test_git_sync_legacy_migration_app.py`. Cover: first settings GET by a WA creates one connection and N links, all marked migrated (US9-1); a second GET creates nothing (US9-2); an invalid installation gives `needs_reauth` (US9-3); legacy rows are unchanged; a non-admin GET does not trigger migration; and the management command's `--dry-run` reports counts without writing

### Implementation for User Story 9

- [X] T155 [US9] Implement `migrate_workspace(workspace, dry_run=False)` in `apps/api/plane/git_sync/services/legacy_migration.py`, following research.md R22. Run it under `pg_advisory_xact_lock(hash(workspace_id))` and guard it with data-model.md `GitSyncWorkspaceSetting.legacy_migrated_at`. Read `WorkspaceIntegration`, `GithubRepository` and `GithubRepositorySync` only. Create the github.com `GitConnection` with data-model.md `GitConnection.migrated_from_legacy` and `GitConnection.installation_id`, verify the installation with the App JWT (setting `needs_reauth` on failure), then create `GitRepository` and `GitRepositoryLink` per sync and call `ensure_workspace_bot` and `ensure_bot_project_member`
- [X] T156 [US9] Call `migrate_workspace` from the settings GET (endpoint 1) for WAs in `apps/api/plane/app/views/git_sync/connection.py`, and return `legacy: {migrated_at, migrated_connections, migrated_links}`
- [X] T157 [P] [US9] Add the management command `git_sync_migrate_legacy [--workspace slug] [--dry-run]` in `apps/api/plane/git_sync/management/commands/git_sync_migrate_legacy.py`. It reports per-workspace counts for SC-009
- [X] T158 [P] [US9] Add a read-only banner ("This integration has moved to Git Sync" plus a link) and disable the inputs in the legacy GitHub components under `apps/web/components/integration/github/`
- [X] T159 [US9] Add the US9 strings to `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Background health jobs, end-to-end validation and the repository checks

- [X] T160 [P] Add a `revalidate_connections` hourly task to `apps/api/plane/git_sync/tasks.py`. It runs a lightweight auth check on each `connected` connection, sets `needs_reauth` on 401, and notifies project admins of the affected links. Register it in `apps/api/plane/celery.py`
- [X] T161 [P] Add a `cleanup_orphan_repositories` daily task to `apps/api/plane/git_sync/tasks.py`. It deletes a `GitRepository` and its branches, PRs and commits after 90 days with no active link and no references (research.md § Additional decisions). Register it in `apps/api/plane/celery.py`
- [X] T162 [P] Write tests for T160 and T161 in `apps/api/plane/tests/unit/git_sync/test_maintenance_tasks.py`
- [X] T163 [P] Add a cross-endpoint FR-047 matrix test that walks every route in `apps/api/plane/app/urls/git_sync.py` with the WA, PA, member, guest and owner roles, in `apps/api/plane/tests/contract/app/test_git_sync_permissions_app.py`
- [X] T164 Run `pnpm --filter=@plane/i18n sync:check` and fix any missing keys in `packages/i18n/src/locales/*/git-sync.json`
- [X] T165 Run `pnpm check` (format, lint, types) and fix the issues in `apps/web`, `apps/admin` and `packages/*`. Run `cd apps/api && uv run ruff check .` and fix the issues in `apps/api/plane/git_sync/`
- [X] T166 Check that every new `.py`, `.ts` and `.tsx` file carries the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`), including `apps/api/plane/git_sync/**` and `apps/web/components/git-sync/**`
- [X] T167 Run the full backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, then the Git Sync subset in quickstart.md §1, and fix any failures
- [X] T168 Walk through manual scenarios S1–S7 in `specs/001-git-sync-integration/quickstart.md` and grep the container logs for `glpat-`, expecting 0 hits (SC-006)
- [X] T169 Run the `security-review` skill over the branch, with the credential-leak (FR-006), SSRF (FR-003/005) and isolation (FR-017) paths in `apps/api/plane/git_sync/` in scope

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup and blocks every user story. T015 (migrations) depends on T008–T014.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on Foundational. It needs a connection to exist, so in practice it uses US1's `services/connections.py`; seed connections with test factories to test it on its own.
- **US3 (Phase 5)**: depends on Foundational, the US1 ingress (T040–T043) and US2 links (T064–T065).
- **US4 (Phase 6)**: depends on US3 (references and `process_delivery`).
- **US5 (Phase 7)**: depends on US3 (references). It is independent of US4.
- **US6 (Phase 8)**: depends on US2 (links) and US3 (Development panel UI to mount into).
- **US7 (Phase 9)**: depends on US1 (connection services). US4 identity mapping uses its output, but each can be tested without the other.
- **US8 (Phase 10)**: depends on Foundational (log writes in `client.py`) and US1 (inbound rows). Replay needs US3 and US4.
- **US9 (Phase 11)**: depends on US1 and US2 services.
- **Polish (Phase 12)**: depends on all the stories you choose to ship.

### User Story Dependencies (completion order)

```text
Setup → Foundational → US1 → US2 → US3 ─┬→ US4
                                         ├→ US5
                                         └→ US6
                       US1 ──────────────→ US7
                       US1 ──────────────→ US8 (replay after US3/US4)
                       US1 + US2 ────────→ US9
```

### Within Each User Story

- Write the tests first and make sure they fail.
- Provider calls → services → serializers → views → URLs → web service → store → components → route → strings.
- Tasks that touch the same file (`providers/github.py`, `tasks.py`, `serializers/git_sync.py`, `urls/git_sync.py`, `root.store.ts`, `git-sync.json`) are sequential across stories.

### Parallel Opportunities

- Setup: T004–T007 in parallel.
- Foundational: T014 and T016 alongside the model tasks; all test tasks T017–T020; T021 and T022; T026–T028 and T030.
- After Foundational, US1 and US2 backend work can proceed in parallel when US2 seeds connections through factories.
- After US3, US4, US5 and US6 can be built in parallel by different developers (in different files, except the shared provider modules and `tasks.py`).
- US7, US8 and US9 can start once US1 (and US2 for US9) is done.

---

## Parallel Example: User Story 1

```bash
# Tests first, in parallel:
Task: "T031 [US1] Signature tests in apps/api/plane/tests/unit/git_sync/test_signature.py"
Task: "T032 [US1] Connection service tests in apps/api/plane/tests/unit/git_sync/test_connections.py"
Task: "T033 [US1] Credential absence tests in apps/api/plane/tests/contract/app/test_git_sync_credentials_app.py"
Task: "T034 [US1] Permission tests in apps/api/plane/tests/contract/app/test_git_sync_permissions_app.py"
Task: "T035 [US1] Instance admin tests in apps/api/plane/tests/contract/app/test_git_sync_instance_admin_app.py"

# Providers in parallel:
Task: "T036 [US1] GitHub auth in apps/api/plane/git_sync/providers/github.py"
Task: "T037 [US1] GitLab auth in apps/api/plane/git_sync/providers/gitlab.py"

# UI pieces in parallel:
Task: "T052 list.tsx", "T053 test-results.tsx", "T054 secret-once-dialog.tsx", "T055 replace-credential.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "T059 [US2] test_repositories.py"; Task: "T060 [US2] test_git_sync_links_app.py"; Task: "T061 [US2] test_git_sync_public_api.py"
Task: "T062 [US2] GitHub repository listing"; Task: "T063 [US2] GitLab repository listing"
Task: "T073 [US2] repository-browser.tsx"; Task: "T074 [US2] state-mapping-form.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "T080 test_references.py"; Task: "T081 test_normalize.py"; Task: "T082 test_process_delivery.py"
Task: "T083 test_git_sync_isolation_app.py"; Task: "T084 test_git_sync_development_guest_app.py"
Task: "T085 GitHub normalize"; Task: "T086 GitLab normalize"
Task: "T095 branches.tsx"; Task: "T096 pull-requests.tsx"; Task: "T097 commits.tsx"
```

## Parallel Example: User Stories 4–9

```bash
# US4
Task: "T100 test_automation.py"; Task: "T101 test_identity.py"; Task: "T102 test_git_sync_activity_app.py"
# US5
Task: "T111 test_summary_render.py"; Task: "T112 test_summary_writeback.py"; Task: "T113 test_git_sync_public_details_app.py"
# US6
Task: "T124 GitHub branch/PR calls"; Task: "T125 GitLab branch/MR calls"; Task: "T129 repo-picker.tsx"
# US7
Task: "T134 GitHub OAuth"; Task: "T135 GitLab OAuth"; Task: "T140 profile tab constant"
# US8
Task: "T149 sync-log service/store"; Task: "T150 table.tsx"; Task: "T151 detail.tsx + replay-button.tsx"
# US9
Task: "T157 management command"; Task: "T158 legacy banner"
```

---

## Implementation Strategy

### MVP First (P1 stories: US1 + US2 + US3)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete US1. **Validate** quickstart.md S1: the connection is tested, saved and receives deliveries, and no credentials leak.
3. Complete US2. **Validate** S2: links and mappings persist.
4. Complete US3. **Validate** S3 step 1 and the isolation tests. This is the first increment that delivers user value: activity shows up on the work item.
5. Deploy or demo behind the workspace feature flag (Cloud beta cohort).

US1 alone is a technically complete increment, since connections are tested, saved and receive verified webhooks. Users see value from US3 onward.

### Incremental Delivery

1. MVP (US1–US3): the Development panel.
2. Add US4 (automation) and US5 (summary comment), which can ship together as the P2 release.
3. Add US6 (actions), US7 (personal connections) and US8 (sync log) in any order.
4. Add US9 (legacy migration) before the legacy integration is retired in 1.17. Pre-run `git_sync_migrate_legacy --dry-run` for the 214 workspaces.
5. Polish: health jobs, orphan cleanup, the full checks and the security review.

### Parallel Team Strategy

After Foundational:
- Developer A: US1, then US7.
- Developer B: US2, then US9.
- Developer C: US3 (once the US1 ingress and US2 links are in), then US4.
- Developer D: US5 and US6 after US3, then US8.

---

## Notes

- [P] tasks use different files and have no dependencies on incomplete tasks.
- A [Story] label maps a task to its user story for traceability.
- Each user story should be independently completable and testable.
- Make sure tests fail before you implement them.
- Commit after each task or logical group, including `migrations_lockfile.txt` with any migration.
- Never log, serialize or export a stored credential (FR-006). Pass every log or sync-log write through `plane/git_sync/http/redaction.py`.
- Stop at any checkpoint to validate a story on its own.
