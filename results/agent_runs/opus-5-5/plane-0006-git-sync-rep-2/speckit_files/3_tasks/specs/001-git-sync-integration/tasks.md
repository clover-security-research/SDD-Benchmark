---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync-integration/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (app-api.md, webhooks.md, public-api.md, outbound-provider-calls.md, ui.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but `AGENTS.md` ("All features require unit tests") is the gate used by plan.md's Constitution Check, and research.md R18 and quickstart.md §1/§4 define the required pytest/vitest suites and security cases. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US9)
- Include exact file paths in descriptions

## Path Conventions

Web-application monorepo (see plan.md "Project Structure"):

- Backend: `apps/api/plane/` (models in `db/models/git_sync.py`, domain logic in `git_sync/`, app API in `app/`, public API in `api/`, Celery tasks in `bgtasks/`, tests in `tests/`)
- Shared frontend packages: `packages/types/src/git-sync/`, `packages/constants/src/git-sync.ts`, `packages/services/src/git-sync/`, `packages/i18n/src/locales/<lang>/`
- Web app: `apps/web/` (routes under `app/(all)/…`, components, `store/git-sync/`)
- Instance admin: `apps/admin/`

Every new `.py`, `.ts` and `.tsx` file MUST start with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`). Backend tests run with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest <path>`.

**Decisions made while generating tasks** (no one was available to ask):

- Connection create/update/rotate/delete logic lives in a service module `apps/api/plane/git_sync/connections.py`, link logic in `apps/api/plane/git_sync/links.py`, and the shared Development-panel query in `apps/api/plane/git_sync/development.py`. plan.md does not list these modules, but they let the app API, the public API and Celery tasks share one implementation, as research R1 intends.
- The github.com App setup callback lives in `apps/api/plane/git_sync/github_setup.py` and the OAuth callback view in `apps/api/plane/git_sync/oauth.py`; both are mounted from `apps/api/plane/git_sync/urls.py` as plan.md describes.
- This checkout has no Sentry initialisation, so FR-044 is met by a Git Sync logging helper on top of `plane/utils/exception_logger.py::log_exception`. That helper passes only the connection id, the event type and the exception class, never payloads or credentials. A breadcrumb filter is added only where a Sentry SDK is configured.
- The public API repository-links endpoints (FR-045) belong to US2 and the public development view to US3, because each needs only that story's service code. The 90-day commit purge (FR-051) goes in the Polish phase.
- Every locale gets the same `git-sync` namespace skeleton up front. Each story adds its `en` keys, and the final translation into all locales happens in the Polish phase, using the `translate` skill.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeletons and shared type/constant/i18n scaffolding

- [ ] T001 Create the backend domain package skeleton (with COPYRIGHT headers) per plan.md: `apps/api/plane/git_sync/__init__.py`, `apps/api/plane/git_sync/providers/__init__.py`, `apps/api/plane/git_sync/events/__init__.py`, `apps/api/plane/git_sync/webhooks/__init__.py`, `apps/api/plane/app/views/git_sync/__init__.py`
- [ ] T002 [P] Create the test package `apps/api/plane/tests/unit/git_sync/__init__.py` and payload fixtures in `apps/api/plane/tests/unit/git_sync/fixtures/` (GitHub: `ping`, `installation`, `installation_repositories`, `create`, `delete`, `pull_request` opened/edited/ready_for_review/closed-merged/closed-unmerged, `push` to default and feature branch, `check_suite`, `status`, `repository` renamed/publicized; GitLab: `Merge Request Hook` open/update/merge/close/draft, `Push Hook` incl. branch create `before=000…`, `Pipeline Hook`) covering the events table in `contracts/webhooks.md`
- [ ] T003 [P] Add Git Sync TypeScript types in `packages/types/src/git-sync/index.ts` (+ export from `packages/types/src/index.ts`): enums mirroring the TextChoices of data-model.md `GitConnection.provider`, `GitConnection.kind`, `GitConnection.account_type`, `GitConnection.status`, `GitConnection.webhook_registration`, `GitConnection.repository_scope`, `GitRepository.visibility`, `RepositoryLink.status`, `GitPullRequest.state`, `GitPullRequest.ci_status`, `GitSyncLogEntry.direction`, `GitSyncLogEntry.result`; and the serialized shapes `TGitConnection`, `TRepositoryLink`, `TDevelopmentPanel`, `TTestConnectionCheck`, `TGitSyncLogEntry`, `TGitSyncSettings` from `contracts/app-api.md`
- [ ] T004 [P] Add Git Sync constants in `packages/constants/src/git-sync.ts` (+ export from `packages/constants/src/index.ts`): provider labels, status labels, the five automation event keys of data-model.md `RepositoryLink.automation`, `error_kind` values and `GIT_SYNC_*` error codes from `contracts/app-api.md`/`contracts/public-api.md`, the branch-name max length (100) and action rate limits
- [ ] T005 [P] Register a `git-sync` i18n namespace in `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/<lang>/git-sync.json` for every locale directory with the same empty top-level groups (`connections`, `links`, `development`, `activity`, `log`, `profile`, `legacy`, `errors`)
- [ ] T006 [P] Create the `GitSyncService` class skeleton (extends `APIService`) in `packages/services/src/git-sync/git-sync.service.ts` with `packages/services/src/git-sync/index.ts`, exported from `packages/services/src/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, egress safety, secrets, redaction/sync log, permissions, routing, feature flag and instance settings that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

> Write these first and make sure they fail before implementing T013–T037.

- [ ] T007 [P] Model constraint tests in `apps/api/plane/tests/unit/git_sync/test_models.py`: partial unique `(workspace, host, provider_account_id)` for personal connections, owner/kind check constraint, unique `(host, provider_repository_id)`, unique `(project, repository)` for links, `WorkItemGitReference` exactly-one-object check, unique `(receiver_key, provider_delivery_id)`, unique `(delivery, trigger, issue)`, unique `(pull_request, workspace)` (data-model.md §1–§13)
- [ ] T008 [P] Destination-policy and `url_security` extension tests in `apps/api/plane/tests/unit/git_sync/test_destination_policy.py` (patch `socket.getaddrinfo` like `tests/unit/bg_tasks/test_ssrf_advisories.py`): loopback, link-local/metadata, `0.0.0.0`, IPv4-mapped IPv6, NAT64, CGNAT refused; private CIDR refused unless allowed; Plane-internal hostnames/IPs refused even inside an allowed CIDR; Cloud (`IS_SELF_MANAGED=False`) ignores allow-lists; DNS change between check and connect cannot bypass (pinned IP); cross-host redirect stops with `redirect_blocked`; same-host redirect to a blocked IP refused (quickstart.md §4)
- [ ] T009 [P] Redaction tests in `apps/api/plane/tests/unit/git_sync/test_redaction.py`: header names (`Authorization`, `PRIVATE-TOKEN`, `X-Gitlab-Token`, `X-Hub-Signature-256`, `Cookie`, `Set-Cookie`, `*secret*`) → `[REDACTED]`, token-bearing query params, stored credential values and `ghs_`/`gho_`/`ghu_`/`ghp_`/`github_pat_`/`glpat-` patterns in bodies, 2,048-byte truncation after redaction (research.md R13)
- [ ] T010 [P] HTTP client tests in `apps/api/plane/tests/unit/git_sync/test_http_client.py`: refusal raises `DestinationNotAllowed` before any socket opens, max 5 same-host redirects, per-connection CA bundle passed as `verify` and temp file removed, 50 req/s token bucket, retry/back-off on 429/403 secondary rate limit/502/503/504 honoring `Retry-After`/`X-RateLimit-Reset`/`RateLimit-Reset` (max 5 attempts), GitHub `Link` and GitLab `X-Next-Page` pagination capped at 5,000 items, one redacted `GitSyncLogEntry` per attempt; plus an import scan asserting no module in `apps/api/plane/git_sync/` or `apps/api/plane/bgtasks/git_sync_*.py` imports `requests`/`httpx` except `http.py` (`contracts/outbound-provider-calls.md` §1)
- [ ] T011 [P] Secrets and flag tests in `apps/api/plane/tests/unit/git_sync/test_secrets_and_flags.py`: decrypt failure raises `CredentialError` (not `""`), webhook-secret generation length/entropy, `is_git_sync_enabled` truth table (instance `ENABLE_GIT_SYNC` × `WorkspaceGitSyncSettings.is_enabled`)
- [ ] T012 [P] Permission helper tests in `apps/api/plane/tests/unit/git_sync/test_permissions.py`: `can_view_work_item` restricted-guest rule (guest + `guest_view_all_features=False` → only own items), `can_edit_work_item` (role ≥ 15), `is_project_admin` (role 20 incl. workspace admins who are members), `can_use_connection` (workspace connection or own personal connection)

### Data model

- [ ] T013 Create `apps/api/plane/db/models/git_sync.py` with the TextChoices and the `GitConnection` model (`WorkspaceBaseModel`, table `git_connections`) per data-model.md §1: fields `GitConnection.provider`, `GitConnection.kind`, `GitConnection.owner`, `GitConnection.base_url`, `GitConnection.host`, `GitConnection.ca_bundle`, `GitConnection.account_login`, `GitConnection.account_type`, `GitConnection.provider_account_id`, `GitConnection.group_path`, `GitConnection.installation_id`, `GitConnection.app_id`, `GitConnection.app_private_key_encrypted`, `GitConnection.access_token_encrypted`, `GitConnection.refresh_token_encrypted`, `GitConnection.token_expires_at`, `GitConnection.webhook_secret_encrypted`, `GitConnection.webhook_secret_rotated_at`, `GitConnection.provider_webhook_id`, `GitConnection.webhook_registration`, `GitConnection.oauth_client_id`, `GitConnection.oauth_client_secret_encrypted`, `GitConnection.repository_scope`, `GitConnection.allowed_repository_ids`, `GitConnection.status`, `GitConnection.status_message`, `GitConnection.last_synced_at`, `GitConnection.connected_by`, `GitConnection.migrated_from_legacy`, `GitConnection.legacy_workspace_integration`, `GitConnection.legacy_credentials_encrypted`, plus the §1 partial unique constraints, check constraint and indexes
- [ ] T014 Add `GitInstallationRepository` (data-model.md §2: `GitInstallationRepository.connection`, `GitInstallationRepository.provider_repository_id`) and `GitRepository` (data-model.md §3: `GitRepository.provider`, `GitRepository.host`, `GitRepository.provider_repository_id`, `GitRepository.full_path`, `GitRepository.default_branch`, `GitRepository.visibility`, `GitRepository.web_url`, `GitRepository.last_event_at`) with their unique constraints in `apps/api/plane/db/models/git_sync.py`
- [ ] T015 Add `RepositoryLink` (`ProjectBaseModel`, table `git_repository_links`) in `apps/api/plane/db/models/git_sync.py` per data-model.md §4: `RepositoryLink.repository`, `RepositoryLink.connection`, `RepositoryLink.status`, `RepositoryLink.automation`, `RepositoryLink.show_details_publicly`, `RepositoryLink.public_details_acknowledged_by`, `RepositoryLink.hide_draft_prs`, `RepositoryLink.legacy_repository_sync`, with the §4 partial unique constraints and indexes
- [ ] T016 Add `GitBranch` (data-model.md §5: `GitBranch.repository`, `GitBranch.name`, `GitBranch.head_sha`, `GitBranch.creator_login`, `GitBranch.creator_provider_account_id`, `GitBranch.web_url`, `GitBranch.is_deleted_on_provider`), `GitPullRequest` (data-model.md §6: `GitPullRequest.repository`, `GitPullRequest.number`, `GitPullRequest.provider_pr_id`, `GitPullRequest.title`, `GitPullRequest.body_excerpt`, `GitPullRequest.source_branch`, `GitPullRequest.target_branch`, `GitPullRequest.state`, `GitPullRequest.is_draft`, `GitPullRequest.ci_status`, `GitPullRequest.author_login`, `GitPullRequest.author_provider_account_id`, `GitPullRequest.merged_by_login`, `GitPullRequest.merged_by_provider_account_id`, `GitPullRequest.web_url`, `GitPullRequest.opened_at`, `GitPullRequest.merged_at`, `GitPullRequest.closed_at`) and `GitCommit` (data-model.md §7: `GitCommit.repository`, `GitCommit.sha`, `GitCommit.message`, `GitCommit.git_author_name`, `GitCommit.git_author_email`, `GitCommit.pusher_login`, `GitCommit.pusher_provider_account_id`, `GitCommit.branch`, `GitCommit.on_default_branch`, `GitCommit.committed_at`, `GitCommit.web_url`) with natural-key unique constraints and the `(repository, committed_at)` index in `apps/api/plane/db/models/git_sync.py`
- [ ] T017 Add `WorkItemGitReference` (data-model.md §8: `WorkItemGitReference.issue`, `WorkItemGitReference.object_type`, `WorkItemGitReference.branch`, `WorkItemGitReference.pull_request`, `WorkItemGitReference.commit`, `WorkItemGitReference.sources`, `WorkItemGitReference.is_closing`, `WorkItemGitReference.resolved_via_link`, `WorkItemGitReference.is_removed`, with the exactly-one-object check constraint) and `PullRequestSummaryComment` (data-model.md §9: `PullRequestSummaryComment.pull_request`, `PullRequestSummaryComment.connection`, `PullRequestSummaryComment.provider_comment_id`, `PullRequestSummaryComment.content_hash`, `PullRequestSummaryComment.last_rendered_at`, `PullRequestSummaryComment.recreated_for_hash`) in `apps/api/plane/db/models/git_sync.py`
- [ ] T018 Add `GitEventDelivery` (data-model.md §10: `GitEventDelivery.connection`, `GitEventDelivery.receiver_key`, `GitEventDelivery.provider_delivery_id`, `GitEventDelivery.event_type`, `GitEventDelivery.action`, `GitEventDelivery.repository`, `GitEventDelivery.payload`, `GitEventDelivery.status`, `GitEventDelivery.error`, `GitEventDelivery.replay_count`, `GitEventDelivery.received_at`, `GitEventDelivery.processed_at`) and `GitAutomationRun` (data-model.md §11: `GitAutomationRun.delivery`, `GitAutomationRun.issue`, `GitAutomationRun.trigger`, `GitAutomationRun.link`, `GitAutomationRun.from_state`, `GitAutomationRun.to_state`, `GitAutomationRun.actor`, `GitAutomationRun.provider_login`, `GitAutomationRun.outcome`) in `apps/api/plane/db/models/git_sync.py`
- [ ] T019 Add `GitSyncLogEntry` (data-model.md §12: `GitSyncLogEntry.direction`, `GitSyncLogEntry.connection`, `GitSyncLogEntry.link`, `GitSyncLogEntry.project`, `GitSyncLogEntry.delivery`, `GitSyncLogEntry.event_type`, `GitSyncLogEntry.provider_delivery_id`, `GitSyncLogEntry.repository_full_path`, `GitSyncLogEntry.method`, `GitSyncLogEntry.url`, `GitSyncLogEntry.request_headers`, `GitSyncLogEntry.response_headers`, `GitSyncLogEntry.response_status`, `GitSyncLogEntry.duration_ms`, `GitSyncLogEntry.response_body_excerpt`, `GitSyncLogEntry.result`, `GitSyncLogEntry.error`, `GitSyncLogEntry.attempt`, `GitSyncLogEntry.note`), `WorkspaceGitSyncSettings` (data-model.md §13: `WorkspaceGitSyncSettings.workspace`, `WorkspaceGitSyncSettings.is_enabled`, `WorkspaceGitSyncSettings.summary_comment_enabled`, `WorkspaceGitSyncSettings.default_automation`, `WorkspaceGitSyncSettings.bot_user`, `WorkspaceGitSyncSettings.legacy_migrated_at`, `WorkspaceGitSyncSettings.legacy_migration_report`) and `GitProviderIdentity` (data-model.md §14: `GitProviderIdentity.host`, `GitProviderIdentity.provider_account_id`, `GitProviderIdentity.login`, `GitProviderIdentity.verified_public_emails`, `GitProviderIdentity.fetched_at`) in `apps/api/plane/db/models/git_sync.py`
- [ ] T020 Add the nullable columns data-model.md §15 `IssueActivity.origin` and `IssueActivity.origin_metadata` to `IssueActivity` in `apps/api/plane/db/models/issue.py`
- [ ] T021 Export all new models from `apps/api/plane/db/models/__init__.py`
- [ ] T022 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n git_sync_models`. This creates `apps/api/plane/db/migrations/0126_git_sync_models.py` and regenerates `apps/api/migrations_lockfile.txt`. Commit both, never edit the lockfile by hand, then check with `makemigrations --check --dry-run`

### Egress, secrets, logging

- [ ] T023 [P] Add the `GIT_SYNC` instance configuration keys listed in data-model.md §15 (`InstanceConfiguration` rows: `ENABLE_GIT_SYNC` default `"1"`, GitHub App id/slug/private key*/webhook secret*, GitHub and GitLab OAuth client id/secret*, `GIT_SYNC_ALLOWED_PRIVATE_NETWORKS`, `GIT_SYNC_ALLOWED_PRIVATE_HOSTS`; `*` = `is_encrypted=True`) in `apps/api/plane/utils/instance_config_variables/core.py`
- [ ] T024 [P] Validate `GIT_SYNC_ALLOWED_PRIVATE_NETWORKS` (comma-separated private/ULA CIDRs only; reject loopback, link-local, `0.0.0.0/0`, `::/0`) and `GIT_SYNC_ALLOWED_PRIVATE_HOSTS` (hostnames, at most one leading `*.`), and ignore/hide both when `IS_SELF_MANAGED=False`, in `apps/api/plane/license/api/views/configuration.py` (`contracts/app-api.md` §6)
- [ ] T025 [P] Implement `is_git_sync_enabled(workspace)` = instance `ENABLE_GIT_SYNC` AND data-model.md `WorkspaceGitSyncSettings.is_enabled` (research.md R15; single seam for the Cloud flag service) in `apps/api/plane/git_sync/flags.py`
- [ ] T026 [P] Implement `encrypt_secret`/`decrypt_secret` wrappers over `plane.license.utils.encryption` that raise `CredentialError` on failure, and `generate_webhook_secret()` (`secrets.token_urlsafe(32)`) in `apps/api/plane/git_sync/secrets.py` (research.md R4; applies to every data-model.md `*_encrypted` field, e.g. `GitConnection.access_token_encrypted`)
- [ ] T027 Extend `apps/api/plane/utils/url_security.py` in a backwards-compatible way (research.md R2): a `verify` parameter (default `True`) passed through `_request_to_ip`, a `same_host_only` option on `pinned_fetch_following_redirects` that returns the 3xx instead of following a different scheme/host/port, and a `blocked_ips` parameter that wins over `allowed_ips`; extend `apps/api/plane/tests/unit/utils/test_url.py` or the existing url-security tests to cover the defaults being unchanged
- [ ] T028 [P] Implement `destination_policy.resolve(connection_or_draft)` → `allowed_ips`, `blocked_ips`, allowed private host names and the `DestinationNotAllowed` exception (always blocked set; Plane-internal hosts from `DATABASE_URL`/`REDIS_URL`/AMQP/`AWS_S3_ENDPOINT_URL`/`LIVE_BASE_URL`/`API_BASE_URL` and the internal service names; private allow-lists from instance settings, ignored on Cloud) in `apps/api/plane/git_sync/destination_policy.py`
- [ ] T029 [P] Implement header/query/body redaction and 2,048-byte truncation (research.md R13) in `apps/api/plane/git_sync/redaction.py`
- [ ] T030 Implement `sync_log.record(...)`, the only writer of `GitSyncLogEntry`. It always runs the redactor and fills data-model.md `GitSyncLogEntry.response_body_excerpt` (≤ 2,048 bytes after redaction), `GitSyncLogEntry.url` (query redacted), `GitSyncLogEntry.request_headers`/`GitSyncLogEntry.response_headers` (redacted) and denormalises `GitSyncLogEntry.project` from `GitSyncLogEntry.link`. Put it in `apps/api/plane/git_sync/sync_log.py`
- [ ] T031 [P] Implement a Git Sync error logging helper `log_git_sync_error(exc, connection_id, event_type=None)` in `apps/api/plane/git_sync/logging.py`. It wraps `plane/utils/exception_logger.py::log_exception` and logs only the connection id, the event type and the exception class (FR-044)
- [ ] T032 Implement `GitProviderHttpClient` in `apps/api/plane/git_sync/http.py` (depends on T026–T031). It is the single egress path from `contracts/outbound-provider-calls.md` §1: policy check before connect, IP pinning, manual same-host redirects (max 5), CA bundle from data-model.md `GitConnection.ca_bundle` written to a per-call temp file concatenated with `certifi.where()`, no ambient proxy, timeouts (connect 5 s / read 15 s; 10 s per Test-connection check), a Redis token bucket `git_sync:rl:<connection_id>` (50/s), retry/back-off (max 5), pagination helper capped at 5,000, `read_capped_body` (2 MB), one `sync_log.record` per attempt, and typed `ProviderError` with `error_kind` classification (`dns`, `tls`, `timeout`, `connection_refused`, `destination_not_allowed`, `redirect_blocked`, `auth_failed`, `not_json`, `http_error`)
- [ ] T033 Define the provider adapter interface (`test_connection`, `get_account`, `list_repositories`, `get_repository`, webhook register/update/delete, identity lookup, comment create/update, branch/PR actions, OAuth exchange/refresh/revoke) and `get_adapter(connection)` in `apps/api/plane/git_sync/providers/base.py` and `apps/api/plane/git_sync/providers/__init__.py`; methods not yet implemented raise `NotImplementedError` and are filled in by each story

### Permissions, routing, flag exposure, frontend plumbing

- [ ] T034 [P] Implement `is_workspace_admin`, `is_project_admin`, `can_view_work_item` (research.md R9 restricted-guest rule, same predicate as `app/views/issue/base.py`), `can_edit_work_item`, `can_use_connection` (data-model.md `GitConnection.kind` and `GitConnection.owner`; FR-012) in `apps/api/plane/git_sync/permissions.py`
- [ ] T035 Create the app-API routing and base classes. `apps/api/plane/app/urls/git_sync.py` is registered in `apps/api/plane/app/urls/__init__.py`. A `GitSyncBaseEndpoint` in `apps/api/plane/app/views/git_sync/__init__.py` returns `404 {"error_code": "GIT_SYNC_DISABLED"}` when `is_git_sync_enabled` is false and maps `DestinationNotAllowed`, `ProviderError` and `CredentialError` to the error bodies in `contracts/app-api.md`. Also create the serializer module `apps/api/plane/app/serializers/git_sync.py`, exported from `apps/api/plane/app/serializers/__init__.py`
- [ ] T036 [P] Create `apps/api/plane/git_sync/urls.py` (webhook, OAuth callback and GitHub setup routes added by later stories) and mount it at `api/git-sync/` in `apps/api/plane/urls.py`; create `apps/api/plane/api/urls/git_sync.py` registered in `apps/api/plane/api/urls/__init__.py`
- [ ] T037 [P] Expose `git_sync_enabled: bool` on the workspace payload in `apps/api/plane/app/serializers/workspace.py` (`contracts/app-api.md` §7) and add it to the workspace type in `packages/types/src/workspace.ts`
- [ ] T038 [P] Create the root MobX store `apps/web/store/git-sync/git-sync.store.ts` (holds child stores, `isEnabled` from workspace payload), register it in `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-git-sync.ts`
- [ ] T039 [P] Build the god-mode Git Sync page `apps/admin/app/(all)/(dashboard)/git-sync/page.tsx` with form components in `apps/admin/components/git-sync/` (GitHub App id/slug/private key/webhook secret, GitHub OAuth client, GitLab OAuth app, allowed private networks/hosts shown only on self-managed, write-only masked secrets, server validation messages, read-only shared github.com webhook URL) and add the sidebar entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx` (`contracts/ui.md`, FR-047)

**Checkpoint**: Foundation ready. Migrations apply, the egress client is safe and tested, and user story work can start.

---

## Phase 3: User Story 1 - Workspace admin connects a Git provider (Priority: P1) 🎯 MVP

**Goal**: Workspace admins create, test, save, rotate, re-register and delete GitHub.com / GHES / GitLab connections; credentials are write-only; the webhook secret is shown once; the Git Sync bot is created on the first connection.

**Independent Test**: Create a connection of each provider type, run *Test connection* against a working and a misconfigured instance (wrong token, wrong URL, `http://127.0.0.1`, `http://169.254.169.254`), save, and confirm the connection is listed with its status, the secret was shown once, and no API response ever contains a credential (quickstart.md US1 rows).

### Tests for User Story 1 ⚠️

- [ ] T040 [P] [US1] Provider test-connection unit tests (mocked pinned client) in `apps/api/plane/tests/unit/git_sync/test_providers_connection.py`: GitHub `meta` + `app/installations/{id}` via App JWT, GHES `<base>/api/v3`, GitLab `version` + `groups/{path}` or `/user`; result shape `{name, method, url, status, elapsed_ms, body_excerpt, ok, error_kind}` with echoed credentials redacted; 401/403 → `auth_failed`, HTML → `not_json`; GitLab hook registration 403/404 → `manual`
- [ ] T041 [P] [US1] Connection contract tests in `apps/api/plane/tests/contract/app/test_git_sync_connections_app.py`: WA-only create/edit/test/rotate/delete (member → 403), WM can list/retrieve, the response never contains a token/private key/secret (only `has_*` flags), `webhook.secret` only in the create/rotate responses, `400 GIT_SYNC_DESTINATION_NOT_ALLOWED` with no outbound request, `base_url` validation (no userinfo/query/fragment), CA bundle validation and size limit, a credential PATCH re-runs the tests, delete wipes tokens and flags links `needs_connection`, `404 GIT_SYNC_DISABLED` when the flag is off
- [ ] T042 [P] [US1] GitHub App install flow contract tests in `apps/api/plane/tests/contract/app/test_git_sync_github_install_app.py`: install URL carries signed state; setup callback with foreign/expired/reused state or different user → redirect `?error=GIT_SYNC_STATE_INVALID`, nothing created; valid callback verifies installation and creates `GitConnection(provider=github)`
- [ ] T043 [P] [US1] Bot unit tests in `apps/api/plane/tests/unit/git_sync/test_bot.py`: one bot per workspace created on the first connection, `is_bot=True`, unusable password, login refused, API-token creation refused, excluded from member/assignee lists

### Implementation for User Story 1

- [ ] T044 [P] [US1] Implement the GitHub adapter in `apps/api/plane/git_sync/providers/github.py`. It mints App JWTs (RS256, `iat-60s`, `exp+9m`; instance key for github.com, data-model.md `GitConnection.app_id` + `GitConnection.app_private_key_encrypted` for GHES), caches installation tokens in Redis (encrypted until `expires_at-5m`), runs the `version`/`installation` checks, does the account lookup (fills `GitConnection.account_login`, `GitConnection.account_type`, `GitConnection.provider_account_id`), and resolves the API base for github.com vs `<base>/api/v3`
- [ ] T045 [P] [US1] Implement the GitLab adapter in `apps/api/plane/git_sync/providers/gitlab.py`: `PRIVATE-TOKEN` auth from data-model.md `GitConnection.access_token_encrypted`, `version` and group checks using `GitConnection.group_path` (or `/user` for personal tokens), account lookup, webhook registration `POST /groups/:id/hooks` (push, MR, pipeline events, SSL verification) storing `GitConnection.provider_webhook_id` and `GitConnection.webhook_registration`, rotate via `PUT …/hooks/:id`, delete hook
- [ ] T046 [US1] Implement the connection service in `apps/api/plane/git_sync/connections.py`:
  - Normalise and validate the base URL and derive the host. The rules are data-model.md §1 "Validation" for `GitConnection.base_url`, `GitConnection.host` and `GitConnection.ca_bundle`, with PEM parsed through `cryptography.x509.load_pem_x509_certificates`.
  - `run_test_connection(draft|connection)`.
  - `create_connection`: runs the tests server-side first, encrypts credentials, generates the webhook secret into `GitConnection.webhook_secret_encrypted`, and returns the plaintext secret only to the caller.
  - `update_connection`: credential fields are replace-only, and the tests re-run when the URL or a credential changes.
  - `rotate_webhook_secret`, which sets `GitConnection.webhook_secret_rotated_at`.
  - `delete_connection`: wipes the encrypted fields, removes an automatic hook, and moves dependent `RepositoryLink.status` values to `needs_connection`.
  - `mark_needs_reauthorization`: implements the data-model.md §1 status transitions for `GitConnection.status`, with a sanitised `GitConnection.status_message`.
- [ ] T047 [P] [US1] Implement `ensure_workspace_bot(workspace)` in `apps/api/plane/git_sync/bot.py`. It creates a `User(is_bot=True, bot_type="GIT_SYNC")` with an unusable password and the email `git-sync-bot+<workspace_id>@plane.internal`, then stores it in data-model.md `WorkspaceGitSyncSettings.bot_user` (FR-034, research.md R10). Also add an explicit `is_bot` refusal to API-token creation in `apps/api/plane/app/views/api.py`
- [ ] T048 [P] [US1] Implement the `register_provider_webhook` Celery task (automatic registration on save, retry endpoint; failure → `webhook_registration=failed` + sync-log entry) in `apps/api/plane/bgtasks/git_sync_connection_task.py`
- [ ] T049 [US1] Implement `GitConnectionSerializer` and `GitSyncSettingsSerializer` in `apps/api/plane/app/serializers/git_sync.py`. Credential inputs are write-only and expose `has_access_token`, `has_app_private_key`, `has_webhook_secret`, `has_ca_bundle` and `has_oauth_client_secret`. The serializer also returns `webhook_url`, `is_usable_by_me` and `connected_by`, and omits the WA-only fields `GitConnection.allowed_repository_ids`, `GitConnection.group_path` and `GitConnection.app_id` for non-admins (`contracts/app-api.md` "GitConnection")
- [ ] T050 [US1] Implement the connection endpoints in `apps/api/plane/app/views/git_sync/connection.py`. They are list/retrieve (WM), create/test/patch/rotate-webhook-secret/register-webhook/delete (WA for workspace connections, owner for personal ones), and the GitHub install-URL endpoint `POST …/git-sync/github/install/`, which issues a signed state bound to user, workspace and a session nonce (`contracts/app-api.md` §1)
- [ ] T051 [US1] Implement workspace settings GET (WM)/PATCH (WA) for data-model.md `WorkspaceGitSyncSettings.summary_comment_enabled` and `WorkspaceGitSyncSettings.default_automation` (create-on-read) in `apps/api/plane/app/views/git_sync/settings.py`
- [ ] T052 [US1] Implement the github.com App setup callback `GET /api/git-sync/github/setup/` in `apps/api/plane/git_sync/github_setup.py`. It validates the state (signed, ≤ 10 min, single use, same session user), verifies `GET /app/installations/{id}`, creates or updates the github.com `GitConnection` (data-model.md `GitConnection.installation_id` unique per host), calls `ensure_workspace_bot`, and redirects to the web settings page. Register the route in `apps/api/plane/git_sync/urls.py`
- [ ] T053 [US1] Register the US1 routes (settings, connections, test, rotate, register-webhook, github install) in `apps/api/plane/app/urls/git_sync.py`
- [ ] T054 [P] [US1] Add `getSettings`, `updateSettings`, `listConnections`, `getConnection`, `testConnection`, `createConnection`, `updateConnection`, `rotateWebhookSecret`, `registerWebhook`, `deleteConnection` and `getGithubInstallUrl` to `packages/services/src/git-sync/git-sync.service.ts`, with vitest specs in `packages/services/src/git-sync/git-sync.service.test.ts`
- [ ] T055 [US1] Implement `apps/web/store/git-sync/connection.store.ts` (connections map, settings, test results, actions calling the service; wired into `git-sync.store.ts`)
- [ ] T056 [P] [US1] Build connection UI components in `apps/web/components/git-sync/connections/`: `connection-list.tsx` (provider, account, base URL, connected by, status badge), `connection-form.tsx` (GHES / GitLab fields, CA bundle upload, write-only fields with "Set" indicator, repository scope), `github-install-button.tsx`, `test-results-table.tsx` (status, elapsed, excerpt, error kind + hint; destination-refused copy from `contracts/ui.md`), `webhook-secret-modal.tsx` (one-time secret, copy, "I've stored it" confirm). Use `@makeplane/propel` primitives and `@plane/blocks` composites
- [ ] T057 [US1] Add the workspace route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx` (WM read, WA edit, hidden when `git_sync_enabled` is false) and a Git Sync card linking to it from `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`
- [ ] T058 [P] [US1] Add the US1 `en` strings (connections, test results, error kinds, destination-refused help, secret modal) to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: Connections can be created, tested and saved for all four provider types. The MVP slice is complete.

---

## Phase 4: User Story 2 - Project lead links repositories and configures automation (Priority: P1)

**Goal**: Project admins browse the repositories of a usable connection, link them to the project (verified with the provider), configure per-link state mappings and opt-ins, and unlink. One repository can be linked to several projects.

**Independent Test**: Link one repository to two projects with different mappings. Check that each link records its connection, that a forged `provider_repository_id` gets `422`, that a non-owner cannot use someone else's personal connection, and that unlinking one project leaves the other working (quickstart.md US2 rows).

### Tests for User Story 2 ⚠️

- [ ] T059 [P] [US2] Repository-link contract tests in `apps/api/plane/tests/contract/app/test_git_sync_links_app.py`:
  - permissions matrix: PA can create/edit/remove; member, guest and admins of other projects get 403
  - two projects can link the same repository, and they share one `GitRepository` row
  - `422 GIT_SYNC_REPOSITORY_NOT_ACCESSIBLE` when the provider denies access
  - `409` on a duplicate link
  - `repository_scope=selected` is enforced
  - another member's personal connection gives 403
  - mappings to a deleted, another project's or a `triage` state are rejected
  - deleted-state mappings come back as `invalid: true`
  - `show_details_publicly` requires `acknowledge_public_details` on public/internal repositories
  - changing `connection_id` re-verifies access
  - DELETE marks the link `unlinked`, keeps the references and removes the bot when it was the last link
  - workspace default mappings are applied
- [ ] T060 [P] [US2] Repository browser contract tests in `apps/api/plane/tests/contract/app/test_git_sync_repositories_app.py`: PA of ≥1 project may browse workspace connections, only owner may browse a personal connection (403 otherwise), search, pagination capped at 5,000, `repository_scope` respected
- [ ] T061 [P] [US2] Public API repository-links tests in `apps/api/plane/tests/contract/api/test_git_sync_links_api.py`: list (project member ≥ 15, paginated), create (PA, same verification/errors as app API, personal connection owner-only), no credentials in responses, error codes from `contracts/public-api.md`

### Implementation for User Story 2

- [ ] T062 [P] [US2] Implement `list_repositories(search, page)` (following `Link`, capped at 5,000) and `get_repository(provider_repository_id)` in `apps/api/plane/git_sync/providers/github.py`, both returning data-model.md `GitRepository.full_path`, `GitRepository.default_branch`, `GitRepository.visibility` and `GitRepository.web_url`. github.com/GHES use the installation repositories
- [ ] T063 [P] [US2] Implement `list_repositories` (`X-Next-Page`, capped at 5,000, group- or user-scoped) and `get_repository` (`GET /projects/:id`, mapping GitLab `internal` to data-model.md `GitRepository.visibility`) in `apps/api/plane/git_sync/providers/gitlab.py`
- [ ] T064 [US2] Add `add_bot_to_project` (upserts `ProjectMember(member=bot, role=15, is_active=True)` on the first active link) and `remove_bot_from_project` (`is_active=False` when the last active link goes) to `apps/api/plane/git_sync/bot.py` (data-model.md §16)
- [ ] T065 [US2] Implement the link service in `apps/api/plane/git_sync/links.py`. Validation follows data-model.md §4.
  - `create_link(project, connection, provider_repository_id, user)`:
    - requires `can_use_connection`
    - checks the id against `GitConnection.allowed_repository_ids` when `GitConnection.repository_scope='selected'`
    - fetches the repository through the connection and never trusts the submitted id
    - upserts `GitRepository` by `(host, provider_repository_id)`
    - creates the link and maps `WorkspaceGitSyncSettings.default_automation` onto `RepositoryLink.automation` by state group and name
    - adds the bot to the project
  - `update_link` validates `RepositoryLink.automation` state ids: they must be in the project, not deleted and not `triage`. It also handles `RepositoryLink.show_details_publicly` with `RepositoryLink.public_details_acknowledged_by`, `RepositoryLink.hide_draft_prs`, and re-pointing `RepositoryLink.connection`, which re-verifies access and moves `RepositoryLink.status` from `needs_connection` to `active`.
  - `unlink`: sets `RepositoryLink.status='unlinked'`, soft-deletes the link and removes the bot when it was the last link.
- [ ] T066 [US2] Implement `RepositoryLinkSerializer` in `apps/api/plane/app/serializers/git_sync.py`. It nests the repository and connection summaries and renders `automation` entries as `{state_id, invalid}` (`contracts/app-api.md` "RepositoryLink")
- [ ] T067 [US2] Implement the link endpoints GET (member ≥ 15) and POST/PATCH/DELETE (PA) in `apps/api/plane/app/views/git_sync/link.py`, and the repository browser `GET …/connections/<id>/repositories/` in `apps/api/plane/app/views/git_sync/connection.py`. Register both in `apps/api/plane/app/urls/git_sync.py`
- [ ] T068 [P] [US2] Implement the public API `GET/POST /api/v1/workspaces/<slug>/projects/<project_id>/repository-links/` in `apps/api/plane/api/views/git_sync.py`, with serializers in `apps/api/plane/api/serializers/git_sync.py`, drf-spectacular docs (tag `Git Sync`) and the route in `apps/api/plane/api/urls/git_sync.py` (FR-045, `contracts/public-api.md`)
- [ ] T069 [P] [US2] Add `listRepositories`, `listLinks`, `createLink`, `updateLink` and `deleteLink` to `packages/services/src/git-sync/git-sync.service.ts`, extending `packages/services/src/git-sync/git-sync.service.test.ts`
- [ ] T070 [US2] Implement `apps/web/store/git-sync/repository-link.store.ts` (links per project, repository search results, CRUD actions; wired into `git-sync.store.ts`)
- [ ] T071 [P] [US2] Build link UI components in `apps/web/components/git-sync/links/`:
  - `link-list.tsx`: repository, via-connection and kind, status including "Needs a new connection"
  - `link-repository-modal.tsx`: connection picker in which other members' personal connections are disabled and show "connected by", plus a searchable repository browser
  - `automation-mapping-editor.tsx`: 5 event selects, with invalid or deleted states flagged
  - `public-details-toggle.tsx`: warning confirm
  - `hide-drafts-toggle.tsx`
- [ ] T072 [US2] Add the project route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx` (members read, PA edit) and its navigation entry in `packages/constants/src/settings/project.ts`
- [ ] T073 [P] [US2] Add the US2 `en` strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: Connections and links work. Events can now be routed to projects.

---

## Phase 5: User Story 3 - Development panel shows Git activity on a work item (Priority: P1)

**Goal**: Signed webhooks are accepted in under 1 s, de-duplicated per receiver and strictly scoped to the receiver's workspace and host. Identifiers in branches, PRs/MRs and commits are resolved workspace-wide, and each work item's Development panel (app API, public API and UI) lists them with the item's own visibility.

**Independent Test**: Send fixture deliveries for a linked repository that reference `web-123` and `API-45`. Check that entries appear on both items and on an unlinked-project item, that `XWEB-1` and `web-1abc` are not matched, that a duplicate delivery produces nothing new, and that a forged other-tenant payload and a bad signature change nothing. A restricted guest gets 404 for other people's items (quickstart.md US3 rows).

### Tests for User Story 3 ⚠️

- [ ] T074 [P] [US3] Reference parser tests in `apps/api/plane/tests/unit/git_sync/test_references.py`:
  - case-insensitive identifier matching
  - identifiers must be delimited (`XWEB-123`, `web-123abc` and URL path segments don't match)
  - branch names treat `/`, `_` and `.` as delimiters
  - the first 50 distinct identifiers are kept in order, and an overflow count is returned
  - closing keywords (all 9 forms, `:` separator, comma or "and" lists)
  - resolution excludes archived, deleted, draft, triage and intake-pending items and deleted projects
  - resolution never crosses workspaces
- [ ] T075 [P] [US3] Ingestion tests in `apps/api/plane/tests/unit/git_sync/test_ingestion.py`:
  - HMAC checks for github.com (instance secret) and GHES (connection secret), and the GitLab token check
  - unknown, disabled or missing-header receivers get the same `401 invalid_signature` response
  - over 5 MB → `413`, logged without the body
  - duplicates are handled per `(receiver_key, delivery_id)`: the same id on two connections is processed for both
  - when the flag is off, the delivery is stored as `skipped_flag_off` and returns 202
  - malformed JSON after auth → 400
  - a payload that names a repository linked only in another workspace changes nothing there
  - for github.com, repositories outside the installation are ignored
- [ ] T076 [P] [US3] Processing tests in `apps/api/plane/tests/unit/git_sync/test_processing.py`:
  - branch, PR and commit upserts are idempotent: re-processing creates no duplicate objects or references
  - a monorepo PR referencing WEB-123 and API-45 links both items
  - a reference to an OPS item in an unlinked project is created
  - removing an identifier from an open PR's text sets `is_removed`
  - a rename or transfer matched by the immutable id updates `full_path`
  - `check_suite`/`status`/`Pipeline Hook` events update `ci_status`
  - the same PR seen through two links is deduplicated
  - a GitHub push with more than 20 commits fetches the rest through the compare API (≤ 250)
- [ ] T077 [P] [US3] Development panel contract tests in `apps/api/plane/tests/contract/app/test_git_sync_development_app.py`: response shape, ≤20 newest commits with `git_author.label="reported_by_git"`, removed references excluded, drafts excluded when project hides drafts, restricted guest → 404 for others' items, non-member → 404
- [ ] T078 [P] [US3] Public API development view tests in `apps/api/plane/tests/contract/api/test_git_sync_development_api.py`: the three routes (by ids, by `<IDENT>-<seq>`, legacy `issues` alias) return the same body as the app API but without `actions`, and invisible items give 404

### Implementation for User Story 3

- [ ] T079 [P] [US3] Implement the identifier and closing-keyword parser and `resolve_identifiers(workspace_id, identifiers)` in `apps/api/plane/git_sync/references.py`. Follow research.md R8: regex, URL-span stripping, branch delimiters, cap 50 plus overflow, `Issue.issue_objects` excluding pending/snoozed/declined intake, exact `(identifier, sequence)` pair match
- [ ] T080 [P] [US3] Implement the GitHub payload normaliser in `apps/api/plane/git_sync/events/github.py`. It maps `installation`/`installation_repositories` (covered repository ids; `deleted`/`suspend` → needs re-auth), `create`/`delete` (branch), `pull_request` actions, `push`, `check_suite`/`status` and `repository` to normalised dataclasses (`BranchEvent`, `PullRequestEvent`, `PushEvent`, `CiEvent`, `RepositoryEvent`, `InstallationEvent`, `PingEvent`) carrying the provider's immutable repository id and authenticated actor ids
- [ ] T081 [P] [US3] Implement the GitLab payload normaliser in `apps/api/plane/git_sync/events/gitlab.py` (`Merge Request Hook` open/update/reopen/merge/close/draft changes, `Push Hook` incl. branch create/delete via zero SHAs, `Pipeline Hook`, project rename/visibility fields, test hooks) to the same dataclasses
- [ ] T082 [US3] Implement receiver resolution, signature/token verification, delivery-id extraction and eligible-link scoping in `apps/api/plane/git_sync/ingestion.py`:
  - receivers are a connection by id (must be `active` or `needs_reauthorization`) or a github.com installation
  - every comparison uses `hmac.compare_digest`, with a dummy comparison for unknown receivers
  - the delivery id comes from `X-GitHub-Delivery` or `X-Gitlab-Event-UUID`, falling back to SHA-256 of the body
  - eligible links follow data-model.md §16, combining the receiver's workspace, the connection host and the payload repository id, plus `GitInstallationRepository` coverage for github.com
  - data-model.md `GitEventDelivery.receiver_key` is formatted as `conn:<uuid>` or `gh_install:<id>`
- [ ] T083 [US3] Implement the three receivers in `apps/api/plane/git_sync/webhooks/views.py`: `POST /api/git-sync/webhooks/github/`, `github-enterprise/<connection_id>/` and `gitlab/<connection_id>/`. Each uses `AllowAny` with no auth and no CSRF, plus an anonymous throttle (about 600/min per IP and per connection). They follow the handling order in `contracts/webhooks.md`, whose 6 steps must be kept in that order: size cap, receiver, verify, dedupe, then store `GitEventDelivery` with the redacted `GitEventDelivery.payload` and an inbound `GitSyncLogEntry`, then enqueue. Response bodies are 202/200/401/413/400. Register the routes in `apps/api/plane/git_sync/urls.py`
- [ ] T084 [US3] Implement the object and reference upserts in `apps/api/plane/git_sync/processing.py`:
  - upsert `GitBranch`, `GitPullRequest` and `GitCommit` by their natural keys from data-model.md §5–§7, filling `GitPullRequest.body_excerpt` (64 KB), `GitCommit.message` (16 KB) and `GitCommit.on_default_branch`
  - update `GitRepository.full_path`, `GitRepository.visibility`, `GitRepository.default_branch` and `GitRepository.last_event_at` from repository events
  - refresh `GitInstallationRepository` rows
  - upsert `WorkItemGitReference` with `WorkItemGitReference.sources`, `WorkItemGitReference.is_closing` and `WorkItemGitReference.resolved_via_link`, always in the receiver's workspace
  - set `WorkItemGitReference.is_removed` for open PRs whose text no longer mentions the item
  - record parser overflow in the sync-log `note`
  - fetch missing push commits from the GitHub compare API through the adapter (up to 250)
- [ ] T085 [US3] Implement the `process_git_delivery` Celery task in `apps/api/plane/bgtasks/git_sync_delivery_task.py`:
  - drives data-model.md `GitEventDelivery.status` through `received` → `processing` → `processed`/`ignored`/`failed`, setting `GitEventDelivery.processed_at`
  - stores a sanitised `GitEventDelivery.error`
  - ping events update `GitConnection.last_synced_at`
  - retries provider failures with back-off
  - errors are logged through `log_git_sync_error`
  - leaves hook points for automation (US4) and summary comments (US5) that do nothing when those modules are absent
- [ ] T086 [US3] Implement `build_development_panel(issue, user, include_actions)` in `apps/api/plane/git_sync/development.py`. It returns branches, PRs with `is_closing`, and the 20 newest commits; it excludes removed references and hides drafts when any active link of the project has data-model.md `RepositoryLink.hide_draft_prs`; and it labels Git author data with `GitCommit.git_author_name`/`GitCommit.git_author_email` as `reported_by_git` (FR-026)
- [ ] T087 [US3] Implement `GET …/issues/<iid>/development/` in `apps/api/plane/app/views/git_sync/development.py`. It uses `can_view_work_item` and returns 404 when the item is invisible. In this story the `actions` block carries `can_create_branch=false`/`can_open_draft_pr=false` until US6. Register the route in `apps/api/plane/app/urls/git_sync.py`
- [ ] T088 [P] [US3] Implement the public API development views (3 routes, no `actions`) in `apps/api/plane/api/views/git_sync.py` with the serializer in `apps/api/plane/api/serializers/git_sync.py` and routes in `apps/api/plane/api/urls/git_sync.py` (`contracts/public-api.md`)
- [ ] T089 [P] [US3] Add `getDevelopment(workspaceSlug, projectId, issueId)` to `packages/services/src/git-sync/git-sync.service.ts`, extending `packages/services/src/git-sync/git-sync.service.test.ts`
- [ ] T090 [US3] Implement `apps/web/store/git-sync/development.store.ts` (panel per issue id, fetch/refresh; wired into `git-sync.store.ts`)
- [ ] T091 [P] [US3] Build the Development panel in `apps/web/components/issues/issue-detail/development/`: `root.tsx` and the sections `branches.tsx`, `pull-requests.tsx` (title, number, author, state, Draft badge, CI icon) and `commits.tsx` (latest 20, Git author labelled "reported by Git"), with external provider links
- [ ] T092 [US3] Mount the Development panel in `apps/web/components/issues/issue-detail/sidebar.tsx` and in the peek overview `apps/web/components/issues/peek-overview/view.tsx`, hidden when `git_sync_enabled` is false
- [ ] T093 [P] [US3] Add the US3 `en` strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: Stories 1–3, the P1 scope, are fully functional. Git activity shows up on work items.

---

## Phase 6: User Story 4 - Work items move through states automatically, credited to the right person (Priority: P2)

**Goal**: Per-link mappings and closing keywords move items, with a guard for the Completed group, idempotent runs and trustworthy actor attribution. The activity feed shows origin "Git Sync" and the PR or commit link.

**Independent Test**: Configure *PR opened → In Review* and *PR merged → Done*, then replay open/ready/merge/close/push fixtures. Check the transitions, the actor (mapped member vs bot), that the Completed guard holds, that outsider open events don't move items while their merge does, that commit-email spoofing does not attribute, and that replays produce no duplicates (quickstart.md US4 rows).

### Tests for User Story 4 ⚠️

- [ ] T094 [P] [US4] Attribution tests in `apps/api/plane/tests/unit/git_sync/test_attribution.py`:
  - personal-connection owner first, then a member with a verified public email (case-insensitive), then the bot
  - commit author/committer email equal to a member's email does not attribute
  - a mapped user who isn't a project member with role ≥ 15 falls back to the bot
  - the identity cache refreshes after 24 h
- [ ] T095 [P] [US4] Automation tests in `apps/api/plane/tests/unit/git_sync/test_automation.py`:
  - each of the 5 mapped events moves the item, and an unmapped event (e.g. `pr_closed_unmerged`) leaves it alone
  - open/ready/close events from an unmapped author → `skipped_unmapped_author`, while merge and default-branch push apply regardless of author
  - closing keywords apply on merge and on a default-branch push but not on a feature-branch push, and do nothing without a `pr_merged` mapping
  - the Completed-group guard holds
  - a mapping to a deleted state → `skipped_invalid_state`
  - items in a project with no active link to the repository are never moved
  - replaying the same delivery creates no new `GitAutomationRun` or activity
  - `IssueActivity` rows carry `origin="git_sync"` and `origin_metadata` (provider, object, url, ref, provider_login)

### Implementation for User Story 4

- [ ] T096 [P] [US4] Implement `get_user_identity(provider_account_id)` in both adapters, `apps/api/plane/git_sync/providers/github.py` (`GET /users/{login}` public verified email) and `apps/api/plane/git_sync/providers/gitlab.py` (`GET /users/:id` `public_email`)
- [ ] T097 [US4] Implement attribution in `apps/api/plane/git_sync/attribution.py`. Follow research.md R10 and FR-031/FR-032, caching identities in data-model.md `GitProviderIdentity.verified_public_emails` with a 24 h TTL keyed on `GitProviderIdentity.fetched_at`. The order is: the personal connection matching `GitConnection.provider_account_id` on the host, then an active workspace member's email, then the bot from `WorkspaceGitSyncSettings.bot_user`. The actor must be able to edit the item. Never read `GitCommit.git_author_email`
- [ ] T098 [US4] Implement automation rules in `apps/api/plane/git_sync/automation.py`:
  - triggers come from data-model.md `GitAutomationRun.trigger`, read from the item's own project link's `RepositoryLink.automation`
  - the author rule is FR-030
  - closing keywords apply on merge and on a default-branch push via `GitCommit.on_default_branch`
  - the Completed-group guard is FR-033
  - before changing state, call `get_or_create` on `GitAutomationRun` keyed by `(delivery, trigger, issue)` in the same transaction, recording `GitAutomationRun.outcome`, `GitAutomationRun.from_state`, `GitAutomationRun.to_state`, `GitAutomationRun.actor` and `GitAutomationRun.provider_login`
  - change state through the existing `issue_activity` Celery task with `origin="git_sync"` and `origin_metadata`
- [ ] T099 [US4] Pass `origin`/`origin_metadata` through the activity pipeline onto the created rows (data-model.md `IssueActivity.origin`, `IssueActivity.origin_metadata`) in `apps/api/plane/bgtasks/issue_activities_task.py`
- [ ] T100 [US4] Call `automation.apply_for_event(...)` from the processing hook in `apps/api/plane/bgtasks/git_sync_delivery_task.py` for branch-created, PR and push events
- [ ] T101 [P] [US4] Expose `origin` and `origin_metadata` in `IssueActivitySerializer` in `apps/api/plane/app/serializers/issue.py` and in the activity type in `packages/types/src/issues/activity/issue_activity.ts`
- [ ] T102 [P] [US4] Render Git Sync origin activity rows ("<actor> moved WEB-123 to Done via !482" with a link to the PR or commit; the bot shown as "Git Sync" with the provider login) in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/git-sync.tsx`, wired into `apps/web/components/issues/issue-detail/issue-activity/activity/actions/index.ts` and `state.tsx`
- [ ] T103 [P] [US4] Add the US4 `en` strings (activity copy) to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: State automation works on top of US1–US3, with correct attribution.

---

## Phase 7: User Story 5 - Reviewers see work-item context on the PR (Priority: P2)

**Goal**: Each workspace keeps exactly one summary comment per PR/MR. It is edited in place, batched within 5 s, limited to eligible items, and disclosure-limited on public repositories. Workspace admins can turn it off.

**Independent Test**: Open a PR that references two items and check that one comment is created. Edit the PR and the items and check that the same comment is edited, not duplicated. On a public repository without opt-in, check that only identifiers and links are shown. Turn the setting off and check that nothing is posted (quickstart.md US5 rows).

### Tests for User Story 5 ⚠️

- [ ] T104 [P] [US5] Summary-comment tests in `apps/api/plane/tests/unit/git_sync/test_summary_comment.py`:
  - a private repository renders the full table (identifier link, title, state, priority, assignees) with the hidden marker `<!-- plane-git-sync:<workspace_id> -->`
  - a public or internal repository without opt-in renders identifiers and links only, and with opt-in renders the full table
  - more than 10 items are wrapped in `<details>`
  - Markdown and `@` are escaped
  - only eligible items appear: never an unlinked project's items, never another workspace's
  - an unchanged hash → no API call
  - a 404 on edit recreates the comment once per hash and never loops
  - the setting turned off → no create or edit
  - two workspaces linking the same public repository get two separate comments, each posted through its own connection
  - debounce coalesces changes within 5 s

### Implementation for User Story 5

- [ ] T105 [P] [US5] Implement `create_pr_comment`/`update_pr_comment` (GitHub issues comments API; GitLab MR notes API) in `apps/api/plane/git_sync/providers/github.py` and `apps/api/plane/git_sync/providers/gitlab.py`
- [ ] T106 [US5] Implement rendering and upsert in `apps/api/plane/git_sync/summary_comment.py`:
  - eligible items follow data-model.md §16
  - disclosure depends on `GitRepository.visibility` and `RepositoryLink.show_details_publicly`
  - the connection is that of the oldest active link in the workspace for the repository
  - upsert by `(pull_request, workspace)`, maintaining `PullRequestSummaryComment.provider_comment_id`, `PullRequestSummaryComment.content_hash`, `PullRequestSummaryComment.last_rendered_at` and `PullRequestSummaryComment.recreated_for_hash`
  - skip when `WorkspaceGitSyncSettings.summary_comment_enabled` is false
- [ ] T107 [US5] Implement `render_pr_summary_comment` and its debounced scheduler `schedule_pr_summary(workspace_id, pull_request_id)` in `apps/api/plane/bgtasks/git_sync_comment_task.py`. The scheduler uses the Redis key `git_sync:pr_summary:<workspace>:<pr_id>` with a 5 s TTL and `countdown=5`
- [ ] T108 [US5] Trigger `schedule_pr_summary` from PR events in `apps/api/plane/bgtasks/git_sync_delivery_task.py`. Also trigger it from state, name, priority and assignee changes of items that have PR references, by adding a hook in `apps/api/plane/bgtasks/issue_activities_task.py`, so it covers both Git Sync and manual edits
- [ ] T109 [P] [US5] Add the summary-comment toggle (WA) to the workspace Git Sync settings page in `apps/web/components/git-sync/settings/summary-comment-toggle.tsx`, rendered from `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`
- [ ] T110 [P] [US5] Add the US5 `en` strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: Reviewers see work-item context on PRs.

---

## Phase 8: User Story 6 - Create a branch or open a draft PR from a work item (Priority: P2)

**Goal**: Members who can edit an item can create `<identifier>-<slug>` from the default branch of one of the project's active links, attach an existing branch, and open a draft PR. The actions are rate-limited, never overwrite, and surface clear errors.

**Independent Test**: On an item in a project with a linked repository, click *Create branch*. The branch should exist on the provider (mocked) and appear in the panel. A second click gets `409` with "use it?". *Open draft PR* creates a draft. A guest is refused. A provider rejection shows an error and is logged (quickstart.md US6 rows).

### Tests for User Story 6 ⚠️

- [ ] T111 [P] [US6] Branch-name slug tests in `apps/api/plane/tests/unit/git_sync/test_actions_slug.py` (NFKD + ASCII strip, `[a-z0-9-]`, collapsed dashes, no leading/trailing `-`, no `..`, not ending `.lock`, ≤ 100 chars, identifier lower-cased prefix)
- [ ] T112 [P] [US6] Action contract tests in `apps/api/plane/tests/contract/app/test_git_sync_actions_app.py`:
  - ED only: guest or viewer → 403
  - a `link_id` that is not an active link of the project → `400 GIT_SYNC_INVALID_LINK`
  - an existing branch → `409 GIT_SYNC_BRANCH_EXISTS` and nothing is overwritten
  - attach verifies the branch exists
  - a draft PR has the identifier in its title and `draft=true`
  - a provider rejection → `422 GIT_SYNC_PROVIDER_REJECTED` plus a sync-log entry
  - rate limits are 10/min per user and 60/min per connection → 429
  - a personal-connection link reports `acts_as_login`
  - `branch-name-preview` returns `{name, exists}`

### Implementation for User Story 6

- [ ] T113 [P] [US6] Implement `get_default_branch_head`, `branch_exists`, `create_branch` (422 "Reference already exists" → exists) and `create_draft_pr` (`draft: true`) in `apps/api/plane/git_sync/providers/github.py`
- [ ] T114 [P] [US6] Implement `get_default_branch_head`, `branch_exists`, `create_branch` (400 "already exists" → exists) and `create_draft_mr` (title prefixed `Draft: `) in `apps/api/plane/git_sync/providers/gitlab.py`
- [ ] T115 [US6] Implement `slugify_branch_name`, `create_branch_for_issue`, `attach_branch` and `open_draft_pr` in `apps/api/plane/git_sync/actions.py`. They act through the link's own `RepositoryLink.connection` (FR-039), require `RepositoryLink.status='active'` in the item's project, and upsert the resulting `GitBranch`/`GitPullRequest` plus a `WorkItemGitReference` so the panel updates immediately
- [ ] T116 [US6] Add per-user (10/min) and per-connection (60/min) throttles for actions in `apps/api/plane/git_sync/throttles.py`
- [ ] T117 [US6] Implement `POST …/development/branches/`, `…/branches/attach/`, `…/pull-requests/` and `GET …/development/branch-name-preview/` (ED), and fill the panel's `actions` block (`can_create_branch`, `can_open_draft_pr`, `repositories[{link_id, full_path, connection_kind, acts_as_login}]`), in `apps/api/plane/app/views/git_sync/development.py` and `apps/api/plane/git_sync/development.py`. Register the routes in `apps/api/plane/app/urls/git_sync.py`
- [ ] T118 [P] [US6] Add `createBranch`, `attachBranch`, `openDraftPullRequest` and `getBranchNamePreview` to `packages/services/src/git-sync/git-sync.service.ts`, plus a pure `slugifyBranchName` helper in `packages/services/src/git-sync/helpers.ts` that mirrors the backend rules. Add vitest specs in `packages/services/src/git-sync/helpers.test.ts`
- [ ] T119 [US6] Add the action methods to `apps/web/store/git-sync/development.store.ts`. Each successful action refreshes the panel
- [ ] T120 [P] [US6] Build `apps/web/components/issues/issue-detail/development/actions.tsx`: *Create branch* / *Open draft PR*, shown to ED only, with a repository chooser when there are several links, a "Performed as @login" note for personal links, a "Branch exists – use it?" dialog and an error toast. Render it from `apps/web/components/issues/issue-detail/development/root.tsx`
- [ ] T121 [P] [US6] Add the US6 `en` strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: All P1 and P2 stories work.

---

## Phase 9: User Story 7 - Personal connections (Priority: P3)

**Goal**: Members connect their own GitHub or GitLab account through an OAuth flow bound to their user and session. A provider account is unique per workspace. Disconnecting, leaving the workspace or being deactivated disables the connection, wipes and revokes its tokens, and flags dependent links.

**Independent Test**: Complete the OAuth flow (mocked provider) and check that the personal connection records the provider account with an encrypted token. A foreign, expired or reused state creates nothing. A second user connecting the same account gets 409. Disconnecting, or removing the owner from the workspace, disables the connection and moves its links to `needs_connection` (quickstart.md US7 row).

### Tests for User Story 7 ⚠️

- [ ] T122 [P] [US7] OAuth tests in `apps/api/plane/tests/unit/git_sync/test_oauth.py`: the state is signed with salt `git-sync-oauth` and has `max_age=600`; the nonce is single-use from the session; a different signed-in user, a missing nonce, an expired or tampered state each create nothing; the code exchange goes through the pinned client; a 401 triggers one refresh, and a failed refresh → `needs_reauthorization`
- [ ] T123 [P] [US7] Personal-connection contract tests in `apps/api/plane/tests/contract/app/test_git_sync_personal_connections_app.py`:
  - the list shows only your own connections plus `available_providers`
  - the start endpoint requires workspace membership
  - the callback creates `kind=personal` with the owner set
  - `409 GIT_SYNC_ACCOUNT_ALREADY_CONNECTED` for an account already connected in the workspace
  - only the owner can delete
  - delete disables the connection, wipes its tokens, enqueues revocation and moves links to `needs_connection`
  - removing the member, the member leaving, or deactivating the user has the same effect immediately
  - other users' personal connections appear in the workspace list with "connected by" and `is_usable_by_me=false`

### Implementation for User Story 7

- [ ] T124 [P] [US7] Implement the OAuth authorize URL, code exchange, refresh and revoke in the adapters: `apps/api/plane/git_sync/providers/github.py` (GitHub OAuth / GHES App user-to-server; revoke `DELETE /applications/{client_id}/grant`) and `apps/api/plane/git_sync/providers/gitlab.py` (GitLab OAuth; revoke `POST /oauth/revoke`). Client credentials come from instance settings, or per host from data-model.md `GitConnection.oauth_client_id`/`GitConnection.oauth_client_secret_encrypted`
- [ ] T125 [US7] Implement `start_oauth` and the callback view `GET /api/git-sync/oauth/callback/` in `apps/api/plane/git_sync/oauth.py` (research.md R14):
  - the state carries `{u, w, p, h, n}`, with the nonce kept in the session
  - the callback creates a personal connection, storing `GitConnection.access_token_encrypted`, `GitConnection.refresh_token_encrypted`, `GitConnection.token_expires_at`, `GitConnection.provider_account_id` and `GitConnection.owner`
  - the data-model.md §1 unique constraint (workspace, host, provider account) → 409 redirect
  - every binding failure → a redirect with the error, and nothing is stored
  - register the callback in `apps/api/plane/git_sync/urls.py`
- [ ] T126 [US7] Add OAuth token refresh-on-401 (once) to `apps/api/plane/git_sync/http.py`. If the refresh fails, call `connections.mark_needs_reauthorization`
- [ ] T127 [US7] Implement `disable_personal_connection(connection, reason)` in `apps/api/plane/git_sync/connections.py`. It sets `GitConnection.status='disabled'`, wipes all `*_encrypted` fields, moves dependent `RepositoryLink.status` values to `needs_connection` and enqueues the `revoke_oauth_token` task. Add that task to `apps/api/plane/bgtasks/git_sync_connection_task.py`
- [ ] T128 [US7] Implement signal receivers in `apps/api/plane/git_sync/signals.py`. A `WorkspaceMember` deactivated or deleted, or a `User` with `is_active=False`, triggers `disable_personal_connection` for that user's personal connections in the affected workspace(s). Connect the receivers in the `ready()` of `apps/api/plane/db/apps.py`
- [ ] T129 [US7] Implement `GET /api/users/me/git-connections/`, `POST …/oauth/start/` and `DELETE …/<id>/` in `apps/api/plane/app/views/git_sync/connection.py`. `available_providers` offers gitlab.com, github.com and the hosts whose workspace connection has OAuth client credentials. Register the routes in `apps/api/plane/app/urls/git_sync.py`
- [ ] T130 [P] [US7] Add `listMyConnections`, `startOAuth` and `deleteMyConnection` to `packages/services/src/git-sync/git-sync.service.ts`, extending `packages/services/src/git-sync/git-sync.service.test.ts`
- [ ] T131 [US7] Add personal-connection state and actions to `apps/web/store/git-sync/connection.store.ts`
- [ ] T132 [P] [US7] Add the Profile → Connections tab: add the `connections` tab to `packages/constants/src/settings/profile.ts`, render it from `apps/web/app/(all)/settings/profile/[profileTabId]/page.tsx`, and add the component `apps/web/components/git-sync/profile/personal-connections.tsx` (per workspace: connect GitHub/GitLab, list, disconnect, handle callback error query params)
- [ ] T133 [P] [US7] Add the US7 `en` strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: Personal connections work and are lifecycle-safe.

---

## Phase 10: User Story 8 - Admins troubleshoot with the sync log (Priority: P3)

**Goal**: Workspace admins see all redacted inbound and outbound log entries; project admins see only their projects' entries. Workspace admins can replay deliveries. Entries are purged after 30 days.

**Independent Test**: Generate successful and failing deliveries and provider calls. Check that `Authorization`/`PRIVATE-TOKEN` show as `[REDACTED]`, that a project admin sees only their own entries and others get 403, that replay is idempotent, and that 31-day-old entries are purged (quickstart.md US8 row).

### Tests for User Story 8 ⚠️

- [ ] T134 [P] [US8] Sync-log contract tests in `apps/api/plane/tests/contract/app/test_git_sync_logs_app.py`:
  - a WA sees all entries; a PA sees only entries whose `project` they administer; members and guests get 403
  - filters work and cursor pagination works
  - the detail view includes the redacted payload for inbound entries
  - no stored entry or response contains the test token values (search the DB rows)
  - replay is WA-only (PA → 403)
  - replay reuses the original `receiver_key`, bumps `replay_count`, and produces no duplicate transitions or activities
- [ ] T135 [P] [US8] Retention tests in `apps/api/plane/tests/unit/git_sync/test_cleanup.py`: log entries and deliveries older than 30 days are hard-deleted, and newer ones are kept

### Implementation for User Story 8

- [ ] T136 [US8] Implement `replay_git_delivery(delivery_id)` in `apps/api/plane/bgtasks/git_sync_delivery_task.py`. It re-processes with the original data-model.md `GitEventDelivery.receiver_key` (FR-017 scoping re-applied), increments `GitEventDelivery.replay_count`, moves the status to `processing` and relies on the `GitAutomationRun` uniqueness for FR-033
- [ ] T137 [US8] Implement `GitSyncLogEntrySerializer` (list and detail with the inbound payload) in `apps/api/plane/app/serializers/git_sync.py`, and the log list/detail and `POST …/deliveries/<id>/replay/` endpoints in `apps/api/plane/app/views/git_sync/log.py`, with role scoping per FR-043. Register the routes in `apps/api/plane/app/urls/git_sync.py`
- [ ] T138 [US8] Implement `purge_git_sync_logs`, which hard-deletes `GitSyncLogEntry` and `GitEventDelivery` rows older than 30 days, in `apps/api/plane/bgtasks/git_sync_cleanup_task.py`, and register a daily beat schedule in `apps/api/plane/celery.py`
- [ ] T139 [P] [US8] Add `listLogs`, `getLog` and `replayDelivery` to `packages/services/src/git-sync/git-sync.service.ts`, extending `packages/services/src/git-sync/git-sync.service.test.ts`
- [ ] T140 [US8] Implement `apps/web/store/git-sync/log.store.ts` (filters, cursor pagination, replay; wired into `git-sync.store.ts`)
- [ ] T141 [P] [US8] Build the log UI in `apps/web/components/git-sync/log/`: `log-table.tsx` with direction, result, connection and project filters; `log-detail-drawer.tsx` with redacted headers, body and payload; and a WA-only `replay-button.tsx`
- [ ] T142 [US8] Add the route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/log/page.tsx` (WA all, PA own projects) and link to it from the Git Sync settings page
- [ ] T143 [P] [US8] Add the US8 `en` strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: Admins can troubleshoot self-managed setups on their own.

---

## Phase 11: User Story 9 - Legacy GitHub integration is migrated (Priority: P3)

**Goal**: The first time a workspace admin opens the Git Sync settings, legacy GitHub integration data is migrated idempotently into connections and links. Unusable credentials are flagged, and the legacy page becomes read-only with a banner.

**Independent Test**: Seed `workspace_integrations` (provider github), `github_repositories` and `github_repository_syncs`, then open the Git Sync settings as a workspace admin twice. The result should be one equivalent connection and one link per sync, with no duplicates. An unusable credential → "Needs re-authorization" plus a report message. The legacy page should be read-only (quickstart.md US9 row).

### Tests for User Story 9 ⚠️

- [ ] T144 [P] [US9] Legacy migration tests in `apps/api/plane/tests/unit/git_sync/test_legacy_migration.py`:
  - each `WorkspaceIntegration` becomes one github.com connection, and each `GithubRepositorySync` becomes a link on the same project
  - a second run creates nothing new
  - the legacy credentials JSON is preserved encrypted
  - if the instance App isn't configured, or the installation lookup fails → `needs_reauthorization`, with a report entry
  - the legacy tables are left untouched
  - the trigger fires only for a WA GET, and the Redis lock prevents concurrent runs

### Implementation for User Story 9

- [ ] T145 [US9] Implement `migrate_workspace(workspace)` in `apps/api/plane/git_sync/legacy_migration.py` (research.md R16):
  - each `WorkspaceIntegration` becomes a github.com `GitConnection`, keyed idempotently by data-model.md `GitConnection.legacy_workspace_integration`, with `GitConnection.migrated_from_legacy=True` and the legacy credentials copied into `GitConnection.legacy_credentials_encrypted`
  - each `GithubRepositorySync` becomes a `GitRepository` plus a `RepositoryLink`, keyed idempotently by `RepositoryLink.legacy_repository_sync`
  - credentials are checked through `GET /app/installations/{id}`, setting `GitConnection.status` to `active` or `needs_reauthorization`
  - write `WorkspaceGitSyncSettings.legacy_migrated_at` and `WorkspaceGitSyncSettings.legacy_migration_report`
- [ ] T146 [US9] Add the `migrate_legacy_github` Celery task, guarded by a Redis lock, to `apps/api/plane/bgtasks/git_sync_connection_task.py`. Enqueue it from the WA `GET …/git-sync/settings/` in `apps/api/plane/app/views/git_sync/settings.py` when legacy data exists and `legacy_migrated_at` is null, and return `legacy: {status, report}`
- [ ] T147 [P] [US9] Show the legacy migration banner and report (pending/done, per-item outcomes, re-authorization instructions) in `apps/web/components/git-sync/settings/legacy-migration-banner.tsx`, rendered on the Git Sync settings page
- [ ] T148 [P] [US9] Make the legacy GitHub integration page read-only, with a banner linking to Git Sync, in `apps/web/components/integration/github/`
- [ ] T149 [P] [US9] Add the US9 `en` strings to `packages/i18n/src/locales/en/git-sync.json`

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Retention, translations, docs and security/performance validation across stories

- [ ] T150 Implement `purge_unlinked_git_commits` in `apps/api/plane/bgtasks/git_sync_cleanup_task.py` and register its daily beat in `apps/api/plane/celery.py`. It deletes a `GitCommit` when no `WorkItemGitReference` points at it, its repository has no `active`/`needs_connection` link, and `created_at` is more than 90 days ago (FR-051, data-model.md §7). Add tests to `apps/api/plane/tests/unit/git_sync/test_cleanup.py`
- [ ] T151 [P] Add workspace default-mapping editing for `WorkspaceGitSyncSettings.default_automation` (data-model.md) to the Git Sync settings page via `apps/web/components/git-sync/settings/default-mappings.tsx` (FR-027)
- [ ] T152 Translate every `git-sync` key into all locales in `packages/i18n/src/locales/<lang>/git-sync.json` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`
- [ ] T153 [P] Confirm that edge cases with no dedicated task are covered by tests in `apps/api/plane/tests/unit/git_sync/test_processing.py`, adding any that are missing:
  - mass references: 214 identifiers → 50 processed, with a log note
  - an oversized payload
  - a deleted summary comment is recreated once
  - a deleted mapped state is flagged
  - feature flag off
- [ ] T154 [P] Security pass against the quickstart.md §4 checklist. Add any missing cases to the existing Git Sync test modules, and grep the API responses and `git_sync_log_entries` rows from the full test run for the test credential values
- [ ] T155 [P] Make sure every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`). Run `cd apps/api && uv run ruff check .` and `pnpm check`, then fix any findings with `pnpm fix`
- [ ] T156 [P] Check the drf-spectacular schema for the public Git Sync endpoints (tag `Git Sync`): every endpoint is documented and no credential fields appear
- [ ] T157 Run the full quickstart.md validation: §1 automated suites, `makemigrations --check --dry-run`, the §3 walkthroughs and the §5 performance spot-check (p50 ≤ 5 s, p95 ≤ 30 s, ack < 1 s)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. It blocks all user stories. Models T013–T019 are written in order in one file, then T020–T022. The egress tasks T023–T033 depend on the models only where they read settings or write log entries (T030 and T032 need T019).
- **User Stories (Phases 3–11)**: All depend on Foundational.
- **Polish (Phase 12)**: Depends on every story you want to ship.

### User Story Dependencies

- **US1 (P1)**: Needs only Foundational. It is the MVP.
- **US2 (P1)**: Needs a connection to link through. It uses US1's `connections.py`/adapters in practice, but its tests create `GitConnection` rows directly with mocked providers, so it can be built in parallel with US1.
- **US3 (P1)**: Needs links (US2) to route events. Tests seed links directly, so US3 can be built in parallel once Foundational is done; to test it end to end it needs US1 and US2.
- **US4 (P2)**: Depends on US3 (processing hook, references) and on `RepositoryLink.automation` from US2.
- **US5 (P2)**: Depends on US3 (PR objects and references). It is independent of US4.
- **US6 (P2)**: Depends on US2 (links) and on the US3 panel endpoint and component for its UI.
- **US7 (P3)**: Depends on US1 (connections service and serializer). It improves US4 attribution but doesn't depend on it.
- **US8 (P3)**: Depends on the sync-log writer (Foundational) and on US3 for replay.
- **US9 (P3)**: Depends on US1 (connections) and US2 (links/repositories).

### Within Each User Story

- Write the tests first and confirm they fail
- Provider adapter methods, then the domain service, then serializers and views, then URLs
- Service package, then store, then components, then route
- Add each story's `en` strings with its UI and translate them in the Polish phase

### Parallel Opportunities

- Setup: T002–T006 in parallel.
- Foundational tests T007–T012 in parallel. Then T023–T026, T028, T029, T031, T034 and T036–T039 in parallel; the models T013–T022 are sequential.
- US1: T040–T043 in parallel; T044, T045, T047, T048 in parallel; T054, T056, T058 in parallel with the backend views.
- US2/US3: after Foundational, separate developers can build US1, US2 and US3 at the same time.
- US4, US5 and US6 can run in parallel once US3's processing module exists.
- US7, US8 and US9 can run in parallel.
- Several tasks in one story edit the same adapter file (`providers/github.py`, `providers/gitlab.py`). Those are [P] only across the GitHub/GitLab pair, not across stories touching the same file at the same time.

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Provider test-connection unit tests in apps/api/plane/tests/unit/git_sync/test_providers_connection.py"
Task: "Connection contract tests in apps/api/plane/tests/contract/app/test_git_sync_connections_app.py"
Task: "GitHub App install flow contract tests in apps/api/plane/tests/contract/app/test_git_sync_github_install_app.py"
Task: "Bot unit tests in apps/api/plane/tests/unit/git_sync/test_bot.py"

# Then adapters, bot and webhook task together:
Task: "GitHub adapter in apps/api/plane/git_sync/providers/github.py"
Task: "GitLab adapter in apps/api/plane/git_sync/providers/gitlab.py"
Task: "ensure_workspace_bot in apps/api/plane/git_sync/bot.py"
Task: "register_provider_webhook task in apps/api/plane/bgtasks/git_sync_connection_task.py"

# Frontend in parallel with backend views:
Task: "GitSyncService connection methods in packages/services/src/git-sync/git-sync.service.ts"
Task: "Connection UI components in apps/web/components/git-sync/connections/"
```

## Parallel Example: User Story 3

```bash
Task: "Reference parser tests in apps/api/plane/tests/unit/git_sync/test_references.py"
Task: "Ingestion tests in apps/api/plane/tests/unit/git_sync/test_ingestion.py"
Task: "Processing tests in apps/api/plane/tests/unit/git_sync/test_processing.py"

Task: "Parser in apps/api/plane/git_sync/references.py"
Task: "GitHub normaliser in apps/api/plane/git_sync/events/github.py"
Task: "GitLab normaliser in apps/api/plane/git_sync/events/gitlab.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (critical; it blocks every story)
3. Phase 3: US1 (connections)
4. **STOP and VALIDATE**: run the US1 tests and quickstart.md US1 rows, including the destination-policy security cases
5. Demo connecting to GitHub and GitLab

The smallest release that delivers user value is US1 + US2 + US3, all P1: connect, link, and see Git activity on work items.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1, then US2, then US3 → the P1 release (Development panel)
3. US4 (automation), US5 (summary comment), US6 (actions) → the P2 release
4. US7 (personal connections), US8 (log UI + replay), US9 (legacy migration), then Polish → the full 1.16 scope
5. Each story is validated on its own before the next starts

### Parallel Team Strategy

1. The team completes Setup + Foundational together
2. Then:
   - Developer A: US1, then US7
   - Developer B: US2, then US6, then US9
   - Developer C: US3, then US4, then US5
   - Developer D (frontend): the web UI for each story as its endpoints land, then US8

---

## Notes

- [P] tasks touch different files and don't depend on incomplete tasks
- The [Story] label maps each task to a spec.md user story for traceability
- Field constraints live in data-model.md. Tasks cite `Entity.field` rather than repeating the constraints
- Commit the migration together with `apps/api/migrations_lockfile.txt`, and open PRs against `preview`
- Commit after each task or logical group, and stop at any checkpoint to validate a story on its own
