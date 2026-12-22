---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync-integration/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. `AGENTS.md` requires unit tests for all features, and plan.md (gate G3, G8) and research.md R20 require pytest `unit`/`contract` tests for every security choke point and every endpoint in `contracts/`, plus vitest for `packages/services`. Within each story, write the tests first and make sure they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US9)
- Every task names exact file paths

## Path Conventions

- Backend: `apps/api/plane/...` (Django `db` models, `git_sync` domain package, `app` session API, `api` public API, `bgtasks` Celery)
- Backend tests: `apps/api/plane/tests/unit/git_sync/`, `apps/api/plane/tests/contract/app/git_sync/`, `apps/api/plane/tests/contract/api/test_git_sync.py`
- Frontend: `apps/web/...`, `apps/admin/...`, shared `packages/types`, `packages/services`, `packages/i18n`
- Every **new** `.py`, `.ts`, `.tsx` file starts with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)
- Every new user-facing string goes in the `git-sync` i18n namespace (`packages/i18n/src/locales/<lang>/git-sync.json`), `en` first, using the `translate` skill for the other locales

## Decisions recorded while generating tasks

Nobody was available to answer questions; these choices were made here and are open for review:

- **D1** Tests are generated (see **Tests** above).
- **D2** The workspace settings endpoint (`/git-sync/settings/`, feature flag `is_enabled`) is foundational, because every route must return `404` when Git Sync is disabled (contracts/app-api.md). The legacy-migration side effect of its `GET` is added in US9.
- **D3** The GitHub App install flow for github.com (research R6) is part of US1, because it is how a github.com workspace connection is created.
- **D4** *Create branch* / *Open draft PR* service functions go in `apps/api/plane/git_sync/development.py` (plan.md lists no separate actions module).
- **D5** Personal connections are deactivated when the owner leaves or is removed by calling a helper from the existing places that set `WorkspaceMember.is_active = False` in `apps/api/plane/app/views/workspace/member.py`; the repo has no `WorkspaceMember` signal to hook.
- **D6** US4 (automation) and US5 (summary comment) hook into the US3 processor through explicit calls in `processor.py`. These calls are added in their own phases, so US3 works on its own without them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeletons, settings, shared types and i18n namespace

- [X] T001 Create the domain package skeleton `apps/api/plane/git_sync/__init__.py` and `apps/api/plane/git_sync/providers/__init__.py` (COPYRIGHT header, no models) per plan.md "Source Code"
- [X] T002 [P] Add `GIT_SYNC_ENCRYPTION_KEYS`, `GIT_SYNC_ENABLED_BY_DEFAULT` (default on when `IS_SELF_MANAGED`), `GIT_SYNC_BLOCK_PRIVATE_NETWORKS`, `GIT_SYNC_INGRESS_MAX_BODY_BYTES` (10 MB) and `GIT_SYNC_RATE_LIMIT_PER_SECOND` (50) to `apps/api/plane/settings/common.py` (research R2, R3, R13, R15)
- [X] T003 [P] Add the `GIT_SYNC` instance configuration keys from research R15 (`GITHUB_APP_ID`, `GITHUB_APP_SLUG`, `GITHUB_APP_PRIVATE_KEY`, `GITHUB_APP_WEBHOOK_SECRET`, `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_CLIENT_SECRET`, `GITLAB_GIT_SYNC_CLIENT_ID`, `GITLAB_GIT_SYNC_CLIENT_SECRET`, `GIT_SYNC_ALLOWED_TARGETS`; secrets `is_encrypted=True`) to `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T004 [P] Create test packages `apps/api/plane/tests/unit/git_sync/__init__.py`, `apps/api/plane/tests/contract/app/git_sync/__init__.py` and a shared `apps/api/plane/tests/unit/git_sync/conftest.py` with a `mock_git_sync_request` fixture (patches `plane.git_sync.http.git_sync_request`, research R20)
- [X] T005 [P] Define the TypeScript types `TGitConnection`, `TGitConnectionCredentials`, `TGitConnectionTestResult`, `TGitRepository`, `TGitRepositoryLink`, `TGitDevelopment`, `TGitSyncLogEntry`, `TGitSyncSettings` in `packages/types/src/git-sync.ts` matching contracts/app-api.md and the `development` read model in data-model.md, and export them from `packages/types/src/index.ts`
- [X] T006 [P] Register the `git-sync` namespace in `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/en/git-sync.json` with the shared keys (provider names, connection statuses, common actions), then add the same keys to every other locale under `packages/i18n/src/locales/*/git-sync.json` using the `translate` skill

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models and migration, crypto, outbound HTTP choke point (address policy, origin-bound credentials, redaction, rate limit, logging), provider interface, bot, routing and feature flag

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models & migration

- [X] T007 Add `GIT_SYNC = "GIT_SYNC", "Git Sync"` to `BotTypeEnum` in `apps/api/plane/db/models/user.py` (data-model.md "Changes to existing models")
- [X] T008 Create `GitConnection` in `apps/api/plane/db/models/git_sync.py` with every field and constraint in data-model.md `GitConnection` — in particular `GitConnection.kind`, `GitConnection.owner` (CHECK with `kind`), `GitConnection.provider`, `GitConnection.base_url`, `GitConnection.credential_origin`, `GitConnection.webhook_token` (unique), `GitConnection.status`, `GitConnection.status_reason`, `GitConnection.ca_bundle_pem`, `GitConnection.migrated_from` (unique per workspace when set), the `*_encrypted` / `*_updated_at` credential pairs, and the soft-delete-aware unique key on `(workspace, provider, base_url, provider_account_id, kind, owner)`; add the `GitConnectionManager.usable_by(user, workspace)` manager from data-model.md `GitConnection` "Manager" (research R19)
- [X] T009 Add `GitSyncWorkspaceSettings` to `apps/api/plane/db/models/git_sync.py` per data-model.md (`GitSyncWorkspaceSettings.workspace` one-to-one, `GitSyncWorkspaceSettings.is_enabled` default from `settings.GIT_SYNC_ENABLED_BY_DEFAULT`, `GitSyncWorkspaceSettings.summary_comment_enabled` default `True`, `GitSyncWorkspaceSettings.default_state_mappings`, `GitSyncWorkspaceSettings.legacy_migrated_at`, `GitSyncWorkspaceSettings.bot_user`)
- [X] T010 Add `GitRepository` and `GitRepositoryLink` (`ProjectBaseModel`) to `apps/api/plane/db/models/git_sync.py` per data-model.md: `GitRepository.connection`, `GitRepository.provider_repository_id` (unique per connection where not deleted), `GitRepository.visibility`, `GitRepository.unlinked_at`; `GitRepositoryLink.repository`, `GitRepositoryLink.connection`, `GitRepositoryLink.status`, `GitRepositoryLink.state_on_branch_created`, `GitRepositoryLink.state_on_pr_opened`, `GitRepositoryLink.state_on_pr_ready`, `GitRepositoryLink.state_on_pr_merged`, `GitRepositoryLink.state_on_pr_closed` (all `SET_NULL`), `GitRepositoryLink.publish_details_on_public_repos` (default `False`), `GitRepositoryLink.provider_hook_id`, and the unique `(project, repository)` where not deleted
- [X] T011 Add `GitBranch`, `GitPullRequest` and `GitCommit` to `apps/api/plane/db/models/git_sync.py` per data-model.md: `GitBranch.name` (unique per repository where not deleted), `GitBranch.deleted_at_provider`; `GitPullRequest.number` (unique per repository), `GitPullRequest.body_excerpt`, `GitPullRequest.state`, `GitPullRequest.is_draft`, `GitPullRequest.ci_status`, `GitPullRequest.provider_updated_at`; `GitCommit.sha` (unique per repository), `GitCommit.message`, `GitCommit.author_email_display`, `GitCommit.author_login`, `GitCommit.is_verified`, `GitCommit.branch_names`
- [X] T012 Add `GitWorkItemReference` (`ProjectBaseModel`), `GitPullRequestComment` and `GitAutomationEvent` to `apps/api/plane/db/models/git_sync.py` per data-model.md: `GitWorkItemReference.object_type`, `GitWorkItemReference.branch` / `GitWorkItemReference.pull_request` / `GitWorkItemReference.commit` (CHECK: exactly one set, matching `object_type`), `GitWorkItemReference.found_in`, `GitWorkItemReference.is_closing`, `GitWorkItemReference.issue` (CASCADE) and its soft-delete-aware unique key; `GitPullRequestComment.pull_request` (one-to-one), `GitPullRequestComment.connection`, `GitPullRequestComment.content_hash`; `GitAutomationEvent.trigger`, `GitAutomationEvent.object_key`, `GitAutomationEvent.applied` and unique `(link, issue, trigger, object_key)`
- [X] T013 Add `GitSyncDelivery` and `GitSyncLogEntry` to `apps/api/plane/db/models/git_sync.py` per data-model.md: `GitSyncDelivery.scope_key`, `GitSyncDelivery.provider_delivery_id` (unique together with `scope_key`), `GitSyncDelivery.status`, `GitSyncDelivery.attempts`, `GitSyncDelivery.error`; `GitSyncLogEntry.direction`, `GitSyncLogEntry.url`, `GitSyncLogEntry.request_headers`, `GitSyncLogEntry.response_headers`, `GitSyncLogEntry.response_excerpt`, `GitSyncLogEntry.result`, `GitSyncLogEntry.link`, plus indexes `(workspace, created_at)` and `(link, created_at)`
- [X] T014 Export all new models from `apps/api/plane/db/models/__init__.py`
- [X] T015 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n git_sync` (expected `apps/api/plane/db/migrations/0126_git_sync.py`) and commit the regenerated `apps/api/migrations_lockfile.txt` unedited (AGENTS.md "Migrations")
- [X] T016 [P] Add factories `GitConnectionFactory` (workspace + personal variants), `GitRepositoryFactory`, `GitRepositoryLinkFactory`, `GitPullRequestFactory`, `GitCommitFactory`, `GitBranchFactory`, `GitSyncDeliveryFactory` to `apps/api/plane/tests/factories.py`
- [X] T017 [P] Model unit tests in `apps/api/plane/tests/unit/git_sync/test_models.py`: the CHECK on data-model.md `GitConnection.owner`/`GitConnection.kind`, the exactly-one CHECK on `GitWorkItemReference.branch`/`pull_request`/`commit`, the unique keys on `GitRepository.provider_repository_id`, `GitAutomationEvent` and `GitSyncDelivery.provider_delivery_id`, and `GitConnection.objects.usable_by` (personal connection visible only to its owner)

### Security choke points (tests first)

- [X] T018 [P] Unit tests for crypto in `apps/api/plane/tests/unit/git_sync/test_crypto.py`: round trip, key rotation via `GIT_SYNC_ENCRYPTION_KEYS`, raising on bad ciphertext, `SecretValue` `repr`/`str` print `****` (research R3)
- [X] T019 [P] Unit tests for the address policy in `apps/api/plane/tests/unit/git_sync/test_address_policy.py`: the always-blocked set (loopback, link-local incl. `169.254.169.254` / `fd00:ec2::254`, unspecified, multicast, IPv6 transition with an embedded blocked IPv4, Plane service hosts), private ranges blocked on Cloud and allowed on self-managed, and the `GIT_SYNC_ALLOWED_TARGETS` allow-list (research R2, FR-006)
- [X] T020 [P] Unit tests for the outbound client in `apps/api/plane/tests/unit/git_sync/test_http_policy.py`: every redirect hop re-checked (302 to metadata refused), DNS flips to `127.0.0.1` between calls (monkeypatched `socket.getaddrinfo`), credentials dropped and `RedirectToForeignOrigin` raised on a cross-origin redirect, 303→GET, max 5 hops, refused call returns no body, CA bundle `verify` path used, one `GitSyncLogEntry` per hop, 401 → `needs_reauthorization`, 5 failures → `degraded` (contracts/outbound-http.md "Guarantees", quickstart S3/S4)
- [X] T021 [P] Unit tests for redaction in `apps/api/plane/tests/unit/git_sync/test_redaction.py`: credential headers, header values equal to a stored credential, URL query credentials, JSON keys `token|secret|password|private_key|refresh`, 2 KB cap, no body when `issues_credentials=True` (FR-042, research R14)
- [X] T022 [P] Unit tests for the Redis token bucket in `apps/api/plane/tests/unit/git_sync/test_rate_limit.py` (50/s per connection, retryable error over budget, `Retry-After` honored; FR-048)
- [X] T023 [P] Lint-style unit test in `apps/api/plane/tests/unit/git_sync/test_no_direct_http.py` that fails if `apps/api/plane/git_sync/` or `apps/api/plane/bgtasks/git_sync_task.py` uses `requests.` or `httpx` outside `http.py` (contracts/outbound-http.md)

### Security choke points (implementation)

- [X] T024 [P] Implement `apps/api/plane/git_sync/crypto.py`: HKDF-derived `MultiFernet` from `GIT_SYNC_ENCRYPTION_KEYS` or `SECRET_KEY` with a Git-Sync salt, raising `encrypt`/`decrypt`, `SecretValue` wrapper with `.reveal()`, helpers that write a data-model.md `GitConnection.*_encrypted` field and stamp its paired `*_updated_at`, and a `wipe_credentials(connection)` helper (research R3)
- [X] T025 [P] Add an optional `is_blocked` predicate to `resolve_and_validate` in `apps/api/plane/utils/ip_address.py`, defaulting to today's `is_blocked_ip` so webhooks and link previews are unchanged (research R2 step 1)
- [X] T026 [P] Add an optional `verify` parameter (default `True`) to `_request_to_ip` in `apps/api/plane/utils/url_security.py` (research R2 step 5)
- [X] T027 Implement `GitSyncAddressPolicy` in `apps/api/plane/git_sync/address_policy.py`: always-blocked set, Plane service addresses resolved from settings/env and compose service names (refreshed every 5 min), Cloud vs self-managed private-range rule, `GIT_SYNC_ALLOWED_TARGETS` allow-list read from instance config (depends on T025; research R2 step 2)
- [X] T028 [P] Implement `apps/api/plane/git_sync/redaction.py` (headers, URLs, body excerpt ≤ 2 KB written to data-model.md `GitSyncLogEntry.response_excerpt`, `GitSyncLogEntry.url`, `GitSyncLogEntry.request_headers`, `GitSyncLogEntry.response_headers`; research R14)
- [X] T029 [P] Implement the Lua-backed token bucket in `apps/api/plane/git_sync/rate_limit.py` via `django_redis.get_redis_connection` (research R13)
- [X] T030 Implement `git_sync_request` and `GitSyncResponse`, `OutboundAddressRefused`, `RedirectToForeignOrigin`, `CredentialRef` in `apps/api/plane/git_sync/http.py` exactly as in contracts/outbound-http.md: pinned-IP transport, manual redirects re-validated per hop, credentials attached only when the hop origin equals data-model.md `GitConnection.credential_origin`, CA bundle temp file (0600, keyed by PEM SHA-256), rate limit, one redacted `GitSyncLogEntry` per hop, and status bookkeeping on `GitConnection.status` / `GitConnection.consecutive_failures` / `GitConnection.status_reason` following the data-model.md `GitConnection` state machine (depends on T024, T026–T029)
- [X] T031 Define the provider interface in `apps/api/plane/git_sync/providers/base.py` (`test`, `get_account`, `list_repos`, `get_repo`, `register_hook`, `create_branch`, `create_draft_pr`, `upsert_comment`, `verify_commit`, `get_user_public_email`) and typed provider errors (`ProviderUnauthorized`, `ProviderNotFound`, `ProviderConflict`, `ProviderRateLimited`) with plain-language messages, plus a `get_provider(connection)` factory keyed on data-model.md `GitConnection.provider` (research R18)
- [X] T032 [P] Implement `get_or_create_git_sync_bot(workspace)` in `apps/api/plane/git_sync/bot.py` (`is_bot=True`, `bot_type=GIT_SYNC`, unusable password, no `WorkspaceMember`/`ProjectMember` rows, stored in data-model.md `GitSyncWorkspaceSettings.bot_user`; research R10) with tests in `apps/api/plane/tests/unit/git_sync/test_bot.py` (single bot per workspace, login refused, no memberships; quickstart S20)

### API plumbing & feature flag

- [X] T033 Create `apps/api/plane/app/views/git_sync/__init__.py` with shared permission helpers (`is_workspace_admin`, `is_project_admin_or_member_wa` per FR-018, `can_edit_issue`, `can_view_issue` using `issue_hidden_from_guest` from `apps/api/plane/app/permissions/base.py`) and a `GitSyncEnabledMixin` that returns `404` when data-model.md `GitSyncWorkspaceSettings.is_enabled` is false (contracts/app-api.md preamble)
- [X] T034 Implement `GET`/`PATCH /api/workspaces/<slug>/git-sync/settings/` in `apps/api/plane/app/views/git_sync/settings.py` with `GitSyncWorkspaceSettingsSerializer` in `apps/api/plane/app/serializers/git_sync.py` (PATCH by WA only: data-model.md `GitSyncWorkspaceSettings.summary_comment_enabled`, `GitSyncWorkspaceSettings.default_state_mappings` — trigger names only, per data-model.md), returning `github_app: {configured, install_url}`
- [X] T035 Create `apps/api/plane/app/urls/git_sync.py` with the settings route and include it from `apps/api/plane/app/urls/__init__.py`; create `apps/api/plane/api/urls/git_sync.py` (empty pattern list) and include it from `apps/api/plane/api/urls/__init__.py`
- [X] T036 [P] Contract tests for the settings endpoint and feature flag in `apps/api/plane/tests/contract/app/git_sync/test_settings.py` (WM read, WA patch, member patch → 403, disabled → 404)
- [X] T037 [P] Create the services base `packages/services/src/git-sync/index.ts` with `GitSyncSettingsService` (extends the package's `APIService`) and export it from `packages/services/src/index.ts`
- [X] T038 [P] Create the MobX root `apps/web/store/git-sync/index.ts` (settings state + sub-store slots), register it in `apps/web/store/root.store.ts`, and add `useGitSync()` in `apps/web/hooks/store/use-git-sync.ts`

**Checkpoint**: Foundation ready — models migrated, outbound client and crypto tested, settings route live. User stories can now begin.

---

## Phase 3: User Story 1 - Workspace admin connects a code host (Priority: P1) 🎯 MVP

**Goal**: A workspace admin can test, create, edit, regenerate the secret of, reauthorize and remove GitLab (cloud/self-managed), GHES and github.com connections; credentials are write-only; outbound calls obey the address policy.

**Independent Test**: Connect a self-managed GitLab on a private network, run *Test connection* (per-check status, elapsed ms, ≤ 2 KB excerpt), save, see status `connected` and the webhook URL (secret shown once); no API response or log entry ever contains the token or secret; forbidden addresses are refused; non-admins get 403 (quickstart S1–S5).

### Tests for User Story 1 ⚠️

- [X] T039 [P] [US1] Unit tests for the GitLab provider (`test` version + group/user checks, `get_account`, group hook registration, `PRIVATE-TOKEN` vs Bearer) in `apps/api/plane/tests/unit/git_sync/test_provider_gitlab.py` with `git_sync_request` mocked
- [X] T040 [P] [US1] Unit tests for the GitHub provider (RS256 App JWT with 9-min expiry, installation token minted with `issues_credentials=True` and cached encrypted in Redis, `/api/v3` prefix for GHES, `GET /meta` + `GET /app/installations/{id}` checks) in `apps/api/plane/tests/unit/git_sync/test_provider_github.py`
- [X] T041 [P] [US1] Unit tests for `apps/api/plane/git_sync/connections.py` in `apps/api/plane/tests/unit/git_sync/test_connections.py`: base URL normalization and `credential_origin` derivation, CA bundle validation, webhook token/secret generation, test-result mapping to the `problem` codes in contracts/app-api.md
- [X] T042 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/git_sync/test_connections.py`: permission matrix for every connection route (WA vs WM vs guest; US1-5), `webhook_secret_once` present only in the create/regenerate responses, a walk of every JSON response (create, get, list, patch, test) asserting the raw token/private key/secret strings never appear (US1-2, SC-004), `address_not_allowed` with no excerpt for `169.254.169.254`, `127.0.0.1:8000`, `plane-db` (US1-3)
- [X] T043 [P] [US1] Contract tests for the GitHub App install flow in `apps/api/plane/tests/contract/app/git_sync/test_github_app_install.py`: missing/mismatched `state` or a different session user rejected; an `installation_id` not in `GET /user/installations` rejected (research R6)
- [X] T044 [P] [US1] Unit test in `apps/api/plane/tests/unit/git_sync/test_serializer_no_secrets.py` that walks every serializer in `apps/api/plane/app/serializers/git_sync.py` and fails if any field name ends in `_encrypted` or matches `token|secret|private_key` other than the `credentials` status block (research R3)

### Implementation for User Story 1

- [X] T045 [P] [US1] Implement `GitLabProvider` (`test`, `get_account`, `register_hook` via `POST /groups/:id/hooks` with fallback to manual setup) in `apps/api/plane/git_sync/providers/gitlab.py` for `gitlab_cloud` and `gitlab_self_managed` (research R18)
- [X] T046 [P] [US1] Implement `GitHubProvider` (App JWT, installation tokens, `test`, `get_account`, `list_installations` for GHES) in `apps/api/plane/git_sync/providers/github.py` for `github_cloud` and `github_enterprise` (research R18)
- [X] T047 [US1] Implement connection services in `apps/api/plane/git_sync/connections.py`: `normalize_base_url` enforcing data-model.md `GitConnection.base_url` validation and deriving `GitConnection.credential_origin`; `validate_ca_bundle` for `GitConnection.ca_bundle_pem`; `test_connection` (nothing stored); `create_connection` (address policy + provider checks, encrypted credentials, generate `GitConnection.webhook_token` and webhook secret, auto-register the hook, set `GitConnection.webhook_registered`, call `get_or_create_git_sync_bot`); `update_connection` (credential replacement, re-test on `base_url` change); `regenerate_webhook_secret`; `remove_connection` (soft delete, `wipe_credentials`, set `GitConnection.status` to `disconnected`, set links' `GitRepositoryLink.status` to `needs_connection`) (depends on T045, T046)
- [X] T048 [US1] Implement the allow-list serializers `GitConnectionSerializer` (fields from contracts/app-api.md "Connections", `credentials` status block, `webhook_url`, `is_owner`), `GitConnectionCreateSerializer`, `GitConnectionTestSerializer` in `apps/api/plane/app/serializers/git_sync.py`
- [X] T049 [US1] Implement the connection endpoints (`GET`/`POST /git-connections/`, `POST /git-connections/test/`, `GET`/`PATCH`/`DELETE /git-connections/<id>/`, `POST <id>/test/`, `POST <id>/regenerate-webhook-secret/`, `POST <id>/reauthorize/`) in `apps/api/plane/app/views/git_sync/connection.py` with the roles from contracts/app-api.md (personal connections: owner only except WA remove; FR-002)
- [X] T050 [US1] Implement the GitHub App install endpoints (`GET /git-connections/github-app/install/` storing single-use session `state`, `GET /api/git-sync/github-app/callback/` verifying state, user and `installation_id ∈ GET /user/installations`) in `apps/api/plane/app/views/git_sync/oauth.py` (research R6)
- [X] T051 [US1] Register the US1 routes in `apps/api/plane/app/urls/git_sync.py`
- [X] T052 [P] [US1] Implement `GitSyncConnectionService` (list, get, create, test, testStored, update, remove, regenerateSecret, reauthorize, githubAppInstall) in `packages/services/src/git-sync/connection.service.ts` with vitest tests in `packages/services/src/git-sync/connection.service.test.ts`
- [X] T053 [US1] Implement `GitSyncConnectionStore` in `apps/web/store/git-sync/connection.store.ts` and attach it to the git-sync root store
- [X] T054 [P] [US1] Build `apps/web/components/git-sync/connection-form.tsx` (provider picker; base URL, token, group id, App id, private key, OAuth client, CA bundle upload; write-only credential fields showing only "set / last changed"; FR-003, FR-004)
- [X] T055 [P] [US1] Build `apps/web/components/git-sync/test-results.tsx` (per-check status, HTTP status, elapsed ms, excerpt, problem text; FR-005)
- [X] T056 [P] [US1] Build `apps/web/components/git-sync/connection-list.tsx` (provider, login, base URL, connected by, status, last sync; FR-009, FR-010) and `apps/web/components/git-sync/webhook-secret-once.tsx` (shows URL + one-time secret with copy)
- [X] T057 [US1] Create the workspace settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`, register it in `apps/web/app/routes/core.ts`, and add a Git Sync card to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`
- [X] T058 [P] [US1] Create the instance admin page `apps/admin/app/(all)/(dashboard)/git-sync/page.tsx` (GitHub App fields, OAuth clients, outbound allow-list; secrets write-only), register it in `apps/admin/app/routes.ts` and add it to `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx` (research R15)
- [X] T059 [US1] Add the US1 strings to `packages/i18n/src/locales/en/git-sync.json` and every other locale (translate skill)

**Checkpoint**: Connections work end-to-end; quickstart S1–S5 pass.

---

## Phase 4: User Story 2 - Project lead links repositories and sets automation (Priority: P1)

**Goal**: Project admins browse a connection's repositories, link one or more repositories (one repository → many projects), configure state mappings, edit, re-point and unlink; links are verified with the provider. Public API lists and creates links.

**Independent Test**: Link one repository to two projects with different mappings; a guessed repository id is refused; a project member who is not admin gets 403; unlinking keeps history (quickstart S5–S7).

### Tests for User Story 2 ⚠️

- [X] T060 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/git_sync/test_links.py`: PA create/patch/delete vs project member/guest 403 (US2-5); repository not accessible → `400 repository_not_accessible` (US2-2); same repository linked to two projects; states from another project rejected; `publish_details_on_public_repos=true` only by WA; unlink soft-deletes and sets `unlinked_at` when it was the last link; re-pointing re-verifies access
- [X] T061 [P] [US2] Contract tests for the repository browser in `apps/api/plane/tests/contract/app/git_sync/test_repository_browser.py`: 25/page cursor, 5,000 cap, personal connection browsable by its owner only
- [X] T062 [P] [US2] Contract tests for public API links in `apps/api/plane/tests/contract/api/test_git_sync.py`: list for non-guest members, create for project admins, personal connection usable only by the key's owner, provider verification (contracts/public-api.md)

### Implementation for User Story 2

- [X] T063 [P] [US2] Add `list_repos` (search, pagination, cap 5,000) and `get_repo` to `apps/api/plane/git_sync/providers/gitlab.py` and per-project hook registration (`POST /projects/:id/hooks`) for links when group hooks are unavailable
- [X] T064 [P] [US2] Add `list_repos` (installation repositories / search) and `get_repo` to `apps/api/plane/git_sync/providers/github.py`, plus repository hook creation for personal GitHub connections whose token has `admin:repo_hook`
- [X] T065 [US2] Implement link services in `apps/api/plane/git_sync/links.py`: `create_link` (connection in `usable_by`, personal → owner only, provider access check, upsert `GitRepository` under the connection setting data-model.md `GitRepository.provider_repository_id`, `GitRepository.visibility`, and clearing `GitRepository.unlinked_at`; copy `GitSyncWorkspaceSettings.default_state_mappings` resolved per project by state group; register a per-repo hook into `GitRepositoryLink.provider_hook_id` when needed), `update_link` (each `GitRepositoryLink.state_on_*` must belong to the project; `GitRepositoryLink.publish_details_on_public_repos` set to true by WA only), `repoint_link` (re-verify, recreate the repository under the new connection, set `GitRepositoryLink.status` back to `active`), `unlink` (soft delete; set `GitRepository.unlinked_at` when no active links remain) per data-model.md `GitRepositoryLink` "Constraints / validation"
- [X] T066 [US2] Add `GitRepositoryLinkSerializer` and `GitRepositorySummarySerializer` (shape from contracts/app-api.md "Repository links") to `apps/api/plane/app/serializers/git_sync.py`
- [X] T067 [US2] Implement `GET /git-connections/<id>/repositories/` in `apps/api/plane/app/views/git_sync/connection.py` (WM for workspace connections, owner only for personal; FR-012, FR-014)
- [X] T068 [US2] Implement `GET`/`POST`/`PATCH`/`DELETE /projects/<project_id>/git-repository-links/` in `apps/api/plane/app/views/git_sync/link.py` and register the routes in `apps/api/plane/app/urls/git_sync.py`
- [X] T069 [US2] Implement the public API list/create links view in `apps/api/plane/api/views/git_sync.py` (drf-spectacular docs, no connection CRUD, no credential fields) and register it in `apps/api/plane/api/urls/git_sync.py`
- [X] T070 [P] [US2] Implement `GitSyncLinkService` (listRepositories, listLinks, createLink, updateLink, deleteLink) in `packages/services/src/git-sync/link.service.ts` with vitest tests in `packages/services/src/git-sync/link.service.test.ts`
- [X] T071 [US2] Implement `GitSyncLinkStore` in `apps/web/store/git-sync/link.store.ts`
- [X] T072 [P] [US2] Build `apps/web/components/git-sync/repository-browser.tsx` (connection picker limited to connections the user may use, search, infinite scroll)
- [X] T073 [P] [US2] Build `apps/web/components/git-sync/state-mapping.tsx` (five optional triggers mapped to project states, default none; FR-024) and `apps/web/components/git-sync/link-form.tsx` (repository + mappings + public-repo publication toggle with warning, WA only; FR-037)
- [X] T074 [US2] Create the project settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx` (link list with status incl. `needs_connection`, link/edit/unlink/re-point), register it in `apps/web/app/routes/core.ts` and add it to the project settings navigation
- [X] T075 [US2] Add the US2 strings to `packages/i18n/src/locales/en/git-sync.json` and every other locale (translate skill)

**Checkpoint**: Repositories can be linked to multiple projects with mappings; quickstart S6 (linking part) and S7 pass.

---

## Phase 5: User Story 3 - Work items show their branches, PRs and commits (Priority: P1)

**Goal**: Signed webhooks are verified, stored, de-duplicated and processed asynchronously; branches/PRs/commits mentioning identifiers of linked projects appear in the work item's Development panel (app and public API), respecting item visibility.

**Independent Test**: With a linked repository, send branch/PR/push deliveries mentioning `WEB-123` (any case, any location); the panel shows them once (even when re-delivered); `HR-5` and `UTF-8` are ignored; a forged delivery from another workspace's connection is ignored; restricted guests cannot see hidden items' panels (quickstart S8–S10, S15).

### Tests for User Story 3 ⚠️

- [X] T076 [P] [US3] Unit tests for ingress verification in `apps/api/plane/tests/unit/git_sync/test_ingress.py`: GitHub HMAC (instance secret and connection secret), GitLab token, constant-time compare (unknown token compared against a dummy), delivery id fallback chain, `scope_key` format (contracts/webhook-ingress.md)
- [X] T077 [P] [US3] Unit tests for reference parsing and resolution in `apps/api/plane/tests/unit/git_sync/test_references.py`: case-insensitive matches in branch/title/description/commit; code blocks and URLs stripped; `UTF-8`/`SHA-256` ignored unless such a project is linked; identifiers of non-linked projects (`HR-5`) dropped without querying; closing keywords incl. comma lists (research R7)
- [X] T078 [P] [US3] Unit tests for event normalization in `apps/api/plane/tests/unit/git_sync/test_events.py` using recorded GitHub and GitLab payload fixtures in `apps/api/plane/tests/unit/git_sync/fixtures/` (PR opened/edited/ready/closed/merged, push, create/delete, CI status, repository renamed/publicized)
- [X] T079 [P] [US3] Unit tests for the processor in `apps/api/plane/tests/unit/git_sync/test_processor.py`: routing only to links through the receiving connection/installation; self-managed host mismatch → `ignored`; repo linked to `WEB` and `API` resolves both; re-delivery and replay create no duplicate references; out-of-order PR delivery older than `provider_updated_at` ignored; deleted items dropped; rename keeps links (FR-016, FR-034, SC-003, SC-006)
- [X] T080 [P] [US3] Contract tests for the ingress endpoints in `apps/api/plane/tests/contract/app/git_sync/test_ingress.py`: identical `401` for unknown token, bad signature and disconnected connection; nothing stored before verification; `413` above 10 MB; `400` invalid JSON after verification; `202 accepted` / `202 duplicate`; forged cross-workspace delivery → stored `ignored` and no change in the other workspace (quickstart S15)
- [X] T081 [P] [US3] Contract tests for the Development panel in `apps/api/plane/tests/contract/app/git_sync/test_development.py` (PV can read; restricted guest cannot read hidden items; last 20 commits; draft badge field) and extend `apps/api/plane/tests/contract/api/test_git_sync.py` with the public `development` field (detail, `?expand=development` on lists, ignored on write, hidden items; FR-022, FR-045)

### Implementation for User Story 3

- [X] T082 [P] [US3] Implement `apps/api/plane/git_sync/ingress.py`: signature/token verification with `hmac.compare_digest`, dummy-secret path for unknown tokens, delivery id extraction, `scope_key` builder writing data-model.md `GitSyncDelivery.scope_key` and `GitSyncDelivery.provider_delivery_id` (research R5)
- [X] T083 [P] [US3] Implement `apps/api/plane/git_sync/events.py`: dataclasses (`BranchEvent`, `PullRequestEvent`, `PushEvent`, `CiStatusEvent`, `RepositoryEvent`, `InstallationEvent`) and GitHub/GitLab payload normalizers for the events listed in contracts/webhook-ingress.md "Events handled"; truncate to data-model.md `GitPullRequest.body_excerpt` (4 KB) and `GitCommit.message` (8 KB); map to `GitPullRequest.state` and `GitPullRequest.ci_status` values; keep the raw author email only for `GitCommit.author_email_display`
- [X] T084 [P] [US3] Implement `apps/api/plane/git_sync/references.py`: candidate and closing-keyword regexes, markdown code/URL stripping, link-scoped resolution against the identifiers of the active links' projects only, then `Issue.issue_objects` lookup; output values for data-model.md `GitWorkItemReference.found_in` and `GitWorkItemReference.is_closing` (research R7, FR-019, FR-020)
- [X] T085 [US3] Implement `apps/api/plane/git_sync/processor.py` `process_delivery(delivery)`: set data-model.md `GitSyncDelivery.status` through `received → processing → processed | ignored | failed`; route per contracts/webhook-ingress.md "Routing rules"; upsert `GitBranch`/`GitPullRequest`/`GitCommit` by their unique keys (skip PR updates older than `GitPullRequest.provider_updated_at`; set `GitBranch.deleted_at_provider` on delete); refresh `GitRepository.visibility`, `GitRepository.full_path`, `GitRepository.default_branch`; create `GitWorkItemReference` rows per active link (`GitWorkItemReference.object_type` + exactly one object FK); handle `installation` deleted/suspended → `GitConnection.status` `needs_reauthorization`; leave clearly named no-op extension points `after_references(...)` for automation (US4) and comment refresh (US5) (depends on T082–T084)
- [X] T086 [US3] Create `apps/api/plane/bgtasks/git_sync_task.py` with `git_sync_process_delivery` (Celery retry with exponential backoff, max 8, honoring `Retry-After`, incrementing `GitSyncDelivery.attempts` and writing credential-free `GitSyncDelivery.error`) and `git_sync_requeue_stuck_deliveries` (> 10 min in `received`); add the 5-minute beat entry to `apps/api/plane/celery.py`
- [X] T087 [P] [US3] Add a per-IP throttle class `GitSyncIngressThrottle` in `apps/api/plane/throttles/git_sync.py`
- [X] T088 [US3] Implement the CSRF-exempt, session-less ingress views (`POST /api/git-sync/hooks/github-app/`, `POST /api/git-sync/hooks/c/<webhook_token>/`) in `apps/api/plane/app/views/git_sync/ingress.py`: body cap before parsing, verify, insert `GitSyncDelivery` with `ON CONFLICT DO NOTHING`, enqueue with `transaction.on_commit`, write an inbound `GitSyncLogEntry`, return the bodies from contracts/webhook-ingress.md "Responses"; register the routes in `apps/api/plane/app/urls/git_sync.py` (depends on T082, T086, T087)
- [X] T089 [US3] Implement the `development` read model `build_development(issue, user)` in `apps/api/plane/git_sync/development.py` (shape from data-model.md "Derived read model", last 20 commits, references to deleted objects excluded, visibility checked by the caller)
- [X] T090 [US3] Implement `GET /projects/<project_id>/issues/<issue_id>/development/` in `apps/api/plane/app/views/git_sync/development.py` (PV using `issue_hidden_from_guest`) and register it in `apps/api/plane/app/urls/git_sync.py`
- [X] T091 [US3] Add the read-only `development` field to the work-item serializer in `apps/api/plane/api/serializers/issue.py` (detail always, lists only with `?expand=development`, ignored on write) and wire the expand in the work-item views under `apps/api/plane/api/views/` (contracts/public-api.md)
- [X] T092 [P] [US3] Implement `GitSyncDevelopmentService.getDevelopment` in `packages/services/src/git-sync/development.service.ts` with vitest tests in `packages/services/src/git-sync/development.service.test.ts`
- [X] T093 [US3] Implement `GitSyncDevelopmentStore` (per-issue cache, SWR-style revalidation) in `apps/web/store/git-sync/development.store.ts`
- [X] T094 [US3] Build `apps/web/components/git-sync/development-panel.tsx` (branches, PRs with title/author/state/draft badge/CI status, last 20 commits, links out; empty state) and add a *Development* section to `apps/web/components/issues/issue-detail/sidebar-sections.tsx`, shown only when Git Sync is enabled
- [X] T095 [US3] Add the US3 strings to `packages/i18n/src/locales/en/git-sync.json` and every other locale (translate skill)

**Checkpoint**: MVP complete (US1 + US2 + US3): connected, linked, and work items show Git activity; quickstart S8–S10 (panel part) and S15 pass.

---

## Phase 6: User Story 4 - States move automatically and credit the right person (Priority: P2)

**Goal**: Per-link state mappings and closing keywords move items idempotently, never out of Completed/Cancelled; actors are mapped only via personal connections or provider-verified emails and must be able to edit the item, otherwise the Git Sync bot acts.

**Independent Test**: Configure mappings; drive PR opened/ready/merged/closed and default-branch pushes with closing keywords; check states, actor, activity entries; re-deliver and check no duplicates; a spoofed commit email is attributed to the bot (quickstart S10–S13).

### Tests for User Story 4 ⚠️

- [X] T096 [P] [US4] Unit tests for identity mapping in `apps/api/plane/tests/unit/git_sync/test_identity.py`: personal connection match on same host first; provider public email match second; unverified commit email never used; push closing attributed to the pusher; acting permission requires active project role ≥ MEMBER and active workspace membership; Redis cache (FR-028–FR-030, research R9)
- [X] T097 [P] [US4] Unit tests for automation in `apps/api/plane/tests/unit/git_sync/test_automation.py`: each trigger maps through the link; Completed/Cancelled never moved; same state → no-op; draft rule (`pr_opened` suppressed for drafts when a ready mapping exists); closing keyword on merge → merged mapping or default completed state; `pr_closed` only when configured; ledger uniqueness on re-delivery; activity rows created (FR-024–FR-027, research R11)
- [X] T098 [P] [US4] Contract test for the end-to-end flow in `apps/api/plane/tests/contract/app/git_sync/test_automation_flow.py`: posting signed deliveries for PR opened → merged moves `WEB-123` to In Review then Done with one activity each; replayed merge produces nothing new; outside contributor `Closes SDK-88` moves the item on merge; spoofed commit email → bot actor (quickstart S11, S12)

### Implementation for User Story 4

- [X] T099 [P] [US4] Add `get_user_public_email` and `verify_commit` to `apps/api/plane/git_sync/providers/github.py` (`GET /users/{login}`, `commit.verification.verified` + `author.id`) and `apps/api/plane/git_sync/providers/gitlab.py` (`GET /users/:id` `public_email`, signature `verification_status == verified`)
- [X] T100 [US4] Implement `apps/api/plane/git_sync/identity.py` `resolve_actor(link, issue, git_identity)` returning a Plane user or the bot plus display text (`via !482 by @login`); set data-model.md `GitCommit.author_login` and `GitCommit.is_verified` only from provider verification (research R9)
- [X] T101 [US4] Implement `apps/api/plane/git_sync/automation.py` `apply_trigger(link, issue, trigger, source, actor)`: mapping lookup on data-model.md `GitRepositoryLink.state_on_branch_created` / `state_on_pr_opened` / `state_on_pr_ready` / `state_on_pr_merged` / `state_on_pr_closed`; guards; insert a `GitAutomationEvent` (data-model.md `GitAutomationEvent.trigger`, `GitAutomationEvent.object_key`, `GitAutomationEvent.applied`) inside a transaction with `select_for_update` on the issue; update `Issue.state`; call `issue_activity.delay(... origin="git_sync")` and add the extra `IssueActivity` row (`field="git_sync"`, `verb="updated"`, `comment`, `new_value`=URL) (research R11)
- [X] T102 [US4] Call automation from `apps/api/plane/git_sync/processor.py` through the extension point: branch created, PR opened/ready/merged/closed, and closing keywords on merge (PR references with `is_closing`) and on push to `GitRepository.default_branch` (commit references with `is_closing`, actor = pusher)
- [X] T103 [P] [US4] Render Git Sync activity rows ("<actor> moved WEB-123 to Done via !482", link to PR/commit) in a new `apps/web/components/issues/issue-detail/issue-activity/activity/actions/git-sync.tsx` and register it in that folder's activity switch
- [X] T104 [P] [US4] Add the workspace default state mappings editor (trigger → state group) to the workspace Git Sync page via `apps/web/components/git-sync/default-mappings.tsx` used by `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx` (FR-024)
- [X] T105 [US4] Add the US4 strings to `packages/i18n/src/locales/en/git-sync.json` and every other locale (translate skill)

**Checkpoint**: Automation works with correct attribution; US1–US3 still pass on their own.

---

## Phase 7: User Story 5 - Reviewers see work-item context on the PR (Priority: P2)

**Goal**: One Plane comment per referencing PR, edited in place (debounced 5 s) on PR edits and item changes; public repositories get identifiers + links only unless the link opts in; workspace switch to turn it off.

**Independent Test**: Open a PR referencing two items → one comment; edit the PR and change an item's state → same comment edited; on a public repository only identifiers + links; switch off → no provider calls (quickstart S16).

### Tests for User Story 5 ⚠️

- [X] T106 [P] [US5] Unit tests for rendering and debounce in `apps/api/plane/tests/unit/git_sync/test_comment.py`: private/internal full details; public → identifier + link unless `publish_details_on_public_repos`; > 10 items collapsed; zero items → neutral note; unchanged hash → no API call; 404 on edit → recreate once; disabled switch → no call; debounce key set NX with 5 s countdown (FR-035–FR-038, research R12)
- [X] T107 [P] [US5] Unit test in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_comment_refresh.py` that a state/title/priority/assignee change on an issue with PR references enqueues `git_sync_refresh_comments_for_issue`, and that other changes do not

### Implementation for User Story 5

- [X] T108 [P] [US5] Add `upsert_comment` to `apps/api/plane/git_sync/providers/github.py` (issue comments API) and `apps/api/plane/git_sync/providers/gitlab.py` (MR notes API)
- [X] T109 [P] [US5] Create the template `apps/api/plane/templates/git_sync/pr_comment.md` (identifier, title, state, priority, assignees, link; `<details>` after 10 items; neutral note)
- [X] T110 [US5] Implement `apps/api/plane/git_sync/comment.py`: `render_comment(pr)` choosing full vs minimal details from data-model.md `GitRepository.visibility` and `GitRepositoryLink.publish_details_on_public_repos`, checking `GitSyncWorkspaceSettings.summary_comment_enabled`; `sync_comment(pr)` writing through the link's connection and storing `GitPullRequestComment.provider_comment_id` / `GitPullRequestComment.content_hash`; `enqueue_comment_refresh(pr_id)` with the Redis debounce
- [X] T111 [US5] Add `git_sync_render_pr_comment` and `git_sync_refresh_comments_for_issue` tasks to `apps/api/plane/bgtasks/git_sync_task.py`, and enqueue comment refresh from the processor extension point in `apps/api/plane/git_sync/processor.py` (PR opened/edited/synchronized, references removed)
- [X] T112 [US5] Hook `apps/api/plane/bgtasks/issue_activities_task.py` to call `enqueue_comment_refresh_for_issue` on state/title/priority/assignee changes and on issue deletion for issues with PR references
- [X] T113 [P] [US5] Add the workspace *Summary comment* switch to `apps/web/components/git-sync/workspace-options.tsx` and use it on the workspace Git Sync page (WA only); make sure the public-repository publication toggle in `apps/web/components/git-sync/link-form.tsx` shows the publication warning (FR-037, FR-038)
- [X] T114 [US5] Add the US5 strings to `packages/i18n/src/locales/en/git-sync.json` and every other locale (translate skill)

**Checkpoint**: Summary comments work; earlier stories unaffected.

---

## Phase 8: User Story 6 - Create a branch or draft PR from a work item (Priority: P3)

**Goal**: Item editors create `<identifier>-<slug>` branches from the default branch and open draft PRs through the link's connection; links through someone else's personal connection are refused with an explanation.

**Independent Test**: Create a branch twice (second time reused) and a draft PR from an item; both appear in the panel; guests and non-editors are refused; other members' personal-connection links refused (quickstart S17).

### Tests for User Story 6 ⚠️

- [X] T115 [P] [US6] Unit tests for branch naming in `apps/api/plane/tests/unit/git_sync/test_branch_name.py` (lower-case ASCII, hyphens, ≤ 60 chars, non-ASCII titles, empty slug)
- [X] T116 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/git_sync/test_actions.py`: `development/actions/` `can_act`/`reason`; create branch `201` then `200 branch_exists`; draft PR `201`; guest / non-editor `403`; another member's personal connection `403` with `personal_connection_of_other_user`; provider errors returned as `{error, provider_message}` (FR-039–FR-041)

### Implementation for User Story 6

- [X] T117 [P] [US6] Add `create_branch` (GitHub `POST /git/refs` from default-branch head; GitLab `POST /repository/branches`; "already exists" → `ProviderConflict`) and `create_draft_pr` (GitHub `draft: true`; GitLab `Draft:` prefix) to `apps/api/plane/git_sync/providers/github.py` and `apps/api/plane/git_sync/providers/gitlab.py`
- [X] T118 [US6] Add `branch_name_for(issue)`, `list_actionable_links(issue, user)`, `create_branch_for_issue(...)` and `open_draft_pr_for_issue(...)` to `apps/api/plane/git_sync/development.py` (FR-012 owner check; upsert the `GitBranch`/`GitPullRequest` and its `GitWorkItemReference` immediately so the panel updates without waiting for the webhook)
- [X] T119 [US6] Implement `GET development/actions/`, `POST development/branch/`, `POST development/draft-pr/` in `apps/api/plane/app/views/git_sync/development.py` (PE only) and register them in `apps/api/plane/app/urls/git_sync.py`
- [X] T120 [P] [US6] Add `getActions`, `createBranch`, `openDraftPr` to `packages/services/src/git-sync/development.service.ts` and its vitest file
- [X] T121 [US6] Build `apps/web/components/git-sync/create-branch-modal.tsx` (repository choice when several links; "branch exists" notice) and `apps/web/components/git-sync/draft-pr-modal.tsx`, and add the action buttons (hidden for non-editors) to `apps/web/components/git-sync/development-panel.tsx`; add the actions to `apps/web/store/git-sync/development.store.ts`
- [X] T122 [US6] Add the US6 strings to `packages/i18n/src/locales/en/git-sync.json` and every other locale (translate skill)

**Checkpoint**: Actions available to editors only.

---

## Phase 9: User Story 7 - Members add a personal connection (Priority: P3)

**Goal**: Members connect their own GitHub/GitLab account via OAuth bound to their session; the connection is usable only by them; removal or leaving the workspace stops its use and marks links `needs_connection`.

**Independent Test**: A member connects their account, their PR's automation is credited to them, another member (even an admin) cannot browse/link/act through it, and a callback with a foreign state is rejected (quickstart S13, S14).

### Tests for User Story 7 ⚠️

- [X] T123 [P] [US7] Contract tests in `apps/api/plane/tests/contract/app/git_sync/test_personal_connections.py`: authorize returns URL; callback with missing/mismatched/expired/reused state or a different signed-in user rejected and nothing created; personal connection owned by the caller created with provider account id; other users (incl. WA/PA) refused for browse/link/act and cannot see it in the link picker; WA may remove; `GET /api/users/me/git-connections/` lists only own (FR-011–FR-013)
- [X] T124 [P] [US7] Unit tests in `apps/api/plane/tests/unit/git_sync/test_personal_lifecycle.py`: leaving or being removed from the workspace soft-deletes the owner's personal connections, wipes credentials and sets their links to `needs_connection`; token refresh under a Redis lock

### Implementation for User Story 7

- [X] T125 [P] [US7] Add user OAuth (authorize URL, code exchange with `issues_credentials=True`, refresh) to `apps/api/plane/git_sync/providers/github.py` (Plane GitHub App user OAuth; GHES via the workspace connection's OAuth client) and `apps/api/plane/git_sync/providers/gitlab.py` (PKCE; gitlab.com instance client or a self-managed workspace connection's OAuth client)
- [X] T126 [US7] Add personal-connection services to `apps/api/plane/git_sync/connections.py`: `start_personal_oauth` (single-use session state with user id + workspace id, 10-min expiry), `complete_personal_oauth` (creates `kind=personal`, `owner=request.user`, data-model.md `GitConnection.provider_account_id`, `GitConnection.scopes`, encrypted `GitConnection.token_encrypted` / `GitConnection.refresh_token_encrypted` / `GitConnection.token_expires_at`, webhook token and secret), `refresh_personal_token` (Redis lock), `deactivate_personal_connections(user, workspace)` (research R19)
- [X] T127 [US7] Implement `GET /git-connections/personal/authorize/`, `GET /api/git-sync/oauth/callback/` in `apps/api/plane/app/views/git_sync/oauth.py` and `GET /api/users/me/git-connections/` in `apps/api/plane/app/views/git_sync/connection.py`; register the routes in `apps/api/plane/app/urls/git_sync.py`
- [X] T128 [US7] Call `deactivate_personal_connections` from both places that set `WorkspaceMember.is_active = False` (member removal and `leave`) in `apps/api/plane/app/views/workspace/member.py` (decision D5)
- [X] T129 [P] [US7] Add `authorizePersonal` and `listMyConnections` to `packages/services/src/git-sync/connection.service.ts` and its vitest file
- [X] T130 [US7] Add a *Connections* tab under Profile settings: `apps/web/components/settings/profile/content/connections.tsx` (list own personal connections with code-host login, connect GitHub/GitLab, remove), registered in the profile tab list used by `apps/web/app/(all)/settings/profile/[profileTabId]/`
- [X] T131 [US7] Show `needs_connection` links with a *Re-point* action in the project Git Sync page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx` and mark personal connections ("yours") in `apps/web/components/git-sync/repository-browser.tsx`
- [X] T132 [US7] Add the US7 strings to `packages/i18n/src/locales/en/git-sync.json` and every other locale (translate skill)

**Checkpoint**: Personal connections usable only by their owner; attribution via personal connection works with US4.

---

## Phase 10: User Story 8 - Admins debug with the sync log (Priority: P3)

**Goal**: Workspace admins see all inbound deliveries and outbound calls (redacted), project admins only their links' entries; 30-day retention; replay of stored deliveries.

**Independent Test**: Make outbound calls (incl. installation-token minting) and deliveries incl. failures; the log shows them redacted; PA sees only own projects; replay re-processes idempotently (quickstart S18, S10 replay).

### Tests for User Story 8 ⚠️

- [X] T133 [P] [US8] Contract tests in `apps/api/plane/tests/contract/app/git_sync/test_sync_log.py`: WA sees all, PA only entries whose `link.project` they administer, members 403; inbound payload shown to PA only for their link; no raw credential in any entry (installation-token call has no body); replay `202` by WA only and produces no duplicate references/state changes (FR-042–FR-044)
- [X] T134 [P] [US8] Unit test for retention in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_cleanup.py` (log entries and deliveries older than 30 days deleted; repositories unlinked for more than 90 days purged)

### Implementation for User Story 8

- [X] T135 [US8] Add `GitSyncLogEntrySerializer` (fields per data-model.md `GitSyncLogEntry`, payload of the linked `GitSyncDelivery` included only per the contracts/app-api.md "Sync log" rule) to `apps/api/plane/app/serializers/git_sync.py`
- [X] T136 [US8] Implement `GET /git-sync/log/` (filters `direction`, `connection_id`, `link_id`, `result`, cursor pagination) and `POST /git-sync/deliveries/<delivery_id>/replay/` (reset data-model.md `GitSyncDelivery.status` to `received` and enqueue `git_sync_process_delivery`) in `apps/api/plane/app/views/git_sync/sync_log.py`; register the routes in `apps/api/plane/app/urls/git_sync.py`
- [X] T137 [US8] Add `git_sync_cleanup_sync_log` (30 days, entries + deliveries) and `git_sync_purge_unlinked_repositories` (data-model.md `GitRepository.unlinked_at` older than 90 days, spec OQ4) to `apps/api/plane/bgtasks/git_sync_task.py` and daily beat entries to `apps/api/plane/celery.py`
- [X] T138 [P] [US8] Implement `GitSyncLogService` (list, replay) in `packages/services/src/git-sync/sync-log.service.ts` with vitest tests in `packages/services/src/git-sync/sync-log.service.test.ts`
- [X] T139 [US8] Implement `GitSyncLogStore` in `apps/web/store/git-sync/sync-log.store.ts`
- [X] T140 [US8] Build `apps/web/components/git-sync/sync-log-table.tsx` (filters, expandable detail for headers/excerpt/payload, *Replay* for WA) and the page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/log/page.tsx`, registered in `apps/web/app/routes/core.ts`; add a project-scoped log view to the project Git Sync page for PAs
- [X] T141 [US8] Add the US8 strings to `packages/i18n/src/locales/en/git-sync.json` and every other locale (translate skill)

**Checkpoint**: Sync log visible, redacted, scoped; replay idempotent.

---

## Phase 11: User Story 9 - Legacy GitHub integration is migrated (Priority: P3)

**Goal**: Legacy GitHub repositories/project syncs become Git Sync connections and links on first load of the settings page (and via a management command), idempotently; the old page is read-only with a banner.

**Independent Test**: Seed legacy rows; open Git Sync settings twice and run the management command; one link per legacy pair, no duplicates, `needs_reauthorization` when credentials cannot be carried over (quickstart S19).

### Tests for User Story 9 ⚠️

- [X] T142 [P] [US9] Unit tests in `apps/api/plane/tests/unit/git_sync/test_legacy.py`: every `GithubRepositorySync` becomes a `GitRepositoryLink` for the same project; status `connected` only with `metadata.installation_id` and a configured instance App, else `needs_reauthorization`; second run creates nothing; legacy tables untouched (FR-047, SC-009)
- [X] T143 [P] [US9] Contract test in `apps/api/plane/tests/contract/app/git_sync/test_settings_legacy.py`: `GET /git-sync/settings/` by WA runs the migration once and sets `legacy_migrated_at`; by WM does not run it

### Implementation for User Story 9

- [X] T144 [US9] Implement `migrate_legacy_github(workspace)` in `apps/api/plane/git_sync/legacy.py` under a Postgres advisory lock per workspace: get-or-create a workspace `GitConnection` with data-model.md `GitConnection.migrated_from`, `GitConnection.provider` = `github_cloud` and `GitConnection.status` per research R16; `GitRepository` by legacy `repository_id`; `GitRepositoryLink` without mappings; bot via `get_or_create_git_sync_bot`; set `GitSyncWorkspaceSettings.legacy_migrated_at`
- [X] T145 [US9] Call the migration from the WA `GET` in `apps/api/plane/app/views/git_sync/settings.py` when `legacy_migrated_at` is null (decision D2)
- [X] T146 [P] [US9] Add the management command `apps/api/plane/db/management/commands/migrate_legacy_github_sync.py` (all workspaces or `--workspace <slug>`, prints counts) and an optional `git_sync_migrate_legacy` task in `apps/api/plane/bgtasks/git_sync_task.py`
- [X] T147 [P] [US9] Add the read-only legacy banner `apps/web/components/git-sync/legacy-banner.tsx`, show it in `apps/web/components/integration/github/` and disable the legacy page's edit controls there
- [X] T148 [US9] Add the US9 strings to `packages/i18n/src/locales/en/git-sync.json` and every other locale (translate skill)

**Checkpoint**: All user stories independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story hardening and validation

- [X] T149 [P] Cross-cutting secret-disclosure contract test in `apps/api/plane/tests/contract/app/git_sync/test_secret_non_disclosure.py` that creates connections with known secret values, exercises every app and public Git Sync endpoint, the sync log, activity rows and captured application logs, and asserts none of the values appear (SC-004)
- [X] T150 [P] Cross-tenant isolation contract test in `apps/api/plane/tests/contract/app/git_sync/test_cross_tenant.py`: the same repository linked in two workspaces and through two connections; deliveries on one connection never touch the other's rows, panel, automation, comment or log (SC-006)
- [X] T151 [P] Make sure Git Sync errors are logged via `plane.utils.exception_logger.log_exception` with `connection_id` only and a scrubber that removes payloads and credentials from error-reporting breadcrumbs, in `apps/api/plane/git_sync/http.py`, `apps/api/plane/git_sync/processor.py` and `apps/api/plane/bgtasks/git_sync_task.py` (FR-048)
- [X] T152 Re-run `apps/api/plane/tests/unit/git_sync/test_serializer_no_secrets.py` and `test_no_direct_http.py` against the final code and fix any finding
- [X] T153 [P] Confirm every new `.py`, `.ts`, `.tsx` file has the `COPYRIGHT.txt` header (per `COPYRIGHT_CHECK.md`)
- [X] T154 Run `cd apps/api && uv run ruff check .` and `uv run python manage.py makemigrations --check --dry-run`; fix issues
- [X] T155 Run `pnpm check`, `pnpm --filter=@plane/services test` and `pnpm --filter=@plane/i18n sync:check`; fix issues
- [X] T156 Run the full backend suite `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k git_sync`, then walk the quickstart.md scenario checklist S1–S20 and the performance smoke (SC-002)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational; needs at least one connection to exist, so in practice after US1 (tests can use `GitConnectionFactory` and a mocked provider, so it is testable without US1's UI)
- **US3 (Phase 5)**: depends on Foundational; needs links (US2) for routing — its tests create links with factories
- **US4 (Phase 6)**, **US5 (Phase 7)**: depend on US3's processor extension point (T085)
- **US6 (Phase 8)**: depends on US2 (links) and US3's Development panel (T089, T094)
- **US7 (Phase 9)**: depends on US1 (connection services) and US2 (linking through a connection); attribution in US4 uses it when present
- **US8 (Phase 10)**: depends on Foundational (log entries written by `git_sync_request`) and US3 (deliveries) for replay
- **US9 (Phase 11)**: depends on Foundational and the US2 link services (T065)
- **Polish (Phase 12)**: after all desired stories

### User Story Dependencies (completion order)

```text
Setup → Foundational → US1 → US2 → US3 ─┬→ US4 ─┐
                                         ├→ US5  ├→ Polish
                                         ├→ US6  │
                         US1+US2 ───────→ US7    │
                         US3 ──────────→ US8     │
                         US2 ──────────→ US9 ────┘
```

### Within Each User Story

- Tests first, and they must fail before implementation
- Providers → domain services → serializers → views/routes → services package → store → components → pages → i18n
- `apps/api/plane/db/models/git_sync.py` tasks T008–T013 are sequential (same file)
- `apps/api/plane/app/serializers/git_sync.py`, `apps/api/plane/app/urls/git_sync.py`, `apps/api/plane/git_sync/processor.py`, provider files and `git-sync.json` are touched by several stories — do not run those tasks in parallel with each other

### Parallel Opportunities

- Setup: T002–T006 in parallel
- Foundational: T016–T023 (tests and factories) in parallel; T024, T025, T026, T028, T029 in parallel; T032, T036, T037, T038 in parallel
- US1: T039–T044 in parallel; T045 ∥ T046; T052, T054, T055, T056, T058 in parallel once the API shape is fixed
- US2: T060–T062 in parallel; T063 ∥ T064; T070, T072, T073 in parallel
- US3: T076–T081 in parallel; T082, T083, T084, T087 in parallel; T092 in parallel with backend work
- After US3: US4, US5, US6, US8 can be worked on by different people (they touch `processor.py` / provider files at separate extension points — coordinate merges)

---

## Parallel Example: User Story 3

```bash
# Tests for US3 together:
Task: "Unit tests for ingress verification in apps/api/plane/tests/unit/git_sync/test_ingress.py"
Task: "Unit tests for reference parsing in apps/api/plane/tests/unit/git_sync/test_references.py"
Task: "Unit tests for event normalization in apps/api/plane/tests/unit/git_sync/test_events.py"
Task: "Unit tests for the processor in apps/api/plane/tests/unit/git_sync/test_processor.py"
Task: "Contract tests for ingress in apps/api/plane/tests/contract/app/git_sync/test_ingress.py"
Task: "Contract tests for the Development panel in apps/api/plane/tests/contract/app/git_sync/test_development.py"

# Independent modules for US3 together:
Task: "Implement apps/api/plane/git_sync/ingress.py"
Task: "Implement apps/api/plane/git_sync/events.py"
Task: "Implement apps/api/plane/git_sync/references.py"
Task: "Add GitSyncIngressThrottle in apps/api/plane/throttles/git_sync.py"
```

## Parallel Example: User Story 1

```bash
Task: "Unit tests for the GitLab provider in apps/api/plane/tests/unit/git_sync/test_provider_gitlab.py"
Task: "Unit tests for the GitHub provider in apps/api/plane/tests/unit/git_sync/test_provider_github.py"
Task: "Contract tests in apps/api/plane/tests/contract/app/git_sync/test_connections.py"
Task: "Implement GitLabProvider in apps/api/plane/git_sync/providers/gitlab.py"
Task: "Implement GitHubProvider in apps/api/plane/git_sync/providers/github.py"
Task: "Create the instance admin page apps/admin/app/(all)/(dashboard)/git-sync/page.tsx"
```

---

## Implementation Strategy

### MVP First (US1 + US2 + US3)

US1 alone delivers a tested connection but no visible value on work items. The smallest slice that users would notice is the three P1 stories:

1. Phase 1 Setup → Phase 2 Foundational (security choke points tested first)
2. Phase 3 US1 → validate quickstart S1–S5 (GitLab first, then GHES, then github.com App, as plan.md "Delivery order" says)
3. Phase 4 US2 → validate S6 (linking), S7
4. Phase 5 US3 → validate S8–S10, S15
5. **STOP and VALIDATE**, then ship behind `GitSyncWorkspaceSettings.is_enabled` (FR-046)

### Incremental Delivery

1. MVP (US1–US3)
2. US4 automation + identity → S11–S13
3. US5 summary comment → S16
4. US6 actions → S17; US7 personal connections → S13/S14; US8 sync log UI/replay → S18; US9 legacy migration → S19 (required before the legacy models are removed in 1.17)
5. Polish → full quickstart pass

### Parallel Team Strategy

1. Whole team: Setup + Foundational (one owner for `http.py`/address policy, one for models/migration, one for crypto/redaction)
2. Then: Dev A US1 → US7; Dev B US2 → US9; Dev C US3 → US4/US5; frontend dev follows each story's services/store/components
3. Merge `processor.py` changes in story order (US3 → US4 → US5)

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- data-model.md is the canonical source for field constraints; tasks cite `Entity.field` instead of repeating them
- Never hand-edit `apps/api/migrations_lockfile.txt`; if it conflicts, merge `preview`, delete the migration and run `makemigrations` again
- Commit after each task or logical group; open the PR against `preview`

## Implementation Notes

Decisions taken during `/speckit-implement` (no one was available for clarification):

- **Redis access**: rate limiting, debounce, identity and installation-token caches use `plane.settings.redis.redis_instance` (the client used elsewhere in the API) instead of `django_redis`, so they share the existing connection settings and are easy to mock in tests.
- **Comment template location**: `pr_comment.md` lives in `apps/api/templates/git_sync/pr_comment.md` because `TEMPLATES["DIRS"]` points at `apps/api/templates`; `apps/api/plane/templates/` is not a template directory.
- **Profile Connections tab**: implemented at `apps/web/components/settings/profile/content/pages/connections.tsx`, matching the existing layout of profile settings pages.
- **Legacy migration trigger (T144/D2)**: runs on the first `GET /git-sync/settings/` by a workspace admin (idempotent, advisory-locked). It may therefore also run when an admin opens a work item, because the sidebar reads the settings to decide whether to show Development.
- **Guests**: workspace guests may read `GET /git-sync/settings/` (needed for the work item sidebar) but are refused on connection listing, repository browsing and personal authorization (`WM` read as role ≥ MEMBER).
- **Restricted guest on `development/`**: returns `403` like other work item sub-resources.
- **Error codes**: action errors carry the human-readable `error` plus a machine `code` (for example `personal_connection_of_other_user`).
- **Error reporting (T151)**: `plane/git_sync/errors.py` provides `safe_error`/`log_git_sync_error` (type, problem code, HTTP status and ids only) and installs `GitSyncLogScrubber` on the `plane.git_sync` logger to drop exception details and non-id arguments.
- **Secret scrubbing in responses**: test-connection excerpts and provider error messages are scrubbed of the connection's stored credentials before they reach the client.
- **Local validation**: the backend suite was run with local Postgres/Valkey containers instead of `docker-compose-test.yml` (no Celery broker locally); failures that also occur at `HEAD` in that environment are pre-existing and unrelated.
- **T156 results**: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k git_sync` → 780 passed. A full local run (no broker) showed no failures beyond those already present at `HEAD` in the same environment. Quickstart S1–S20 are covered by the unit/contract tests listed per scenario; the SC-002 performance smoke is automated in `apps/api/plane/tests/contract/app/git_sync/test_performance_smoke.py` (200 signed deliveries, every ingress response < 1 s, in-process processing median ≪ 5 s).
