---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD by name, but `AGENTS.md` ("All features require unit tests"), the plan's Constitution Check gate and the test matrix in [quickstart.md](./quickstart.md) §1 require them. Within each phase the test tasks come first and must fail before the implementation tasks are started.

**Organization**: Tasks are grouped by user story (US1–US9 from [spec.md](./spec.md)) in the slicing order given in [plan.md](./plan.md) "Delivery notes".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US9)
- Exact file paths are given in every task; all paths are relative to the repository root

## Path Conventions

- **Backend**: `apps/api/plane/` — models in `db/models/`, domain rules in `utils/git_sync/`, session API in `app/`, public API in `api/`, Celery tasks in `bgtasks/`, instance settings in `license/`, tests in `tests/{unit,contract}/`
- **Frontend**: `apps/web/` (settings pages, profile tab, Development panel) and `apps/admin/` (instance page)
- **Shared**: `packages/types/`, `packages/constants/`, `packages/i18n/`
- **Design references**: `R<n>` = section of [research.md](./research.md); `FR-…`/`SC-…`/`D<n>` = [spec.md](./spec.md); contracts are in [contracts/](./contracts/)

## Rules that apply to every task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- No new third-party dependency (plan.md "Technical Context").
- Only `apps/api/plane/utils/git_sync/outbound.py` may open sockets; no other Git Sync module imports `requests`, `urllib3`, `httpx` or `plane.utils.url_security` (contracts/provider-outbound.md).
- Serializers use explicit `fields` allow-lists and never include a 🔒 field of data-model.md; Celery tasks receive ids only (R4).
- Views contain no rules of their own: permission, validation and effects live in `apps/api/plane/utils/git_sync/services/` (contracts/rest-api.md).
- Backend tests run in the Docker stack: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k git_sync`.
- Field types, lengths, nullability, enum values, defaults and uniqueness come from [data-model.md](./data-model.md); tasks cite the fields rather than repeat the rules.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Branch, package skeletons and settings every later task builds on

- [X] T001 Create the feature branch from the detached `HEAD` using the `branch-name` skill's format, confirm uv matches `required-version` in `apps/api/pyproject.toml`, and run `./setup.sh` if `apps/api/.env` is missing
- [X] T002 Create empty backend packages with copyright headers: `apps/api/plane/utils/git_sync/__init__.py`, `apps/api/plane/utils/git_sync/providers/__init__.py`, `apps/api/plane/utils/git_sync/services/__init__.py`, `apps/api/plane/app/views/git_sync/__init__.py`, `apps/api/plane/tests/unit/git_sync/__init__.py`
- [X] T003 [P] Create the empty task module `apps/api/plane/bgtasks/git_sync_task.py` and in `apps/api/plane/settings/common.py` add it to `CELERY_IMPORTS`, add `GIT_SYNC_MAX_WEBHOOK_BYTES` (default 5 MB, R10) and the throttle rates `git_sync_test`, `git_sync_browse`, `git_sync_action`, `git_sync_replay`, `git_sync_oauth` from contracts/rest-api.md rule 6
- [X] T004 [P] Create shared types in `packages/types/src/git-sync.ts` (Connection, RepositoryLink, Development, sync-log and settings shapes exactly as in contracts/rest-api.md "Objects") and export them from `packages/types/src/index.ts`
- [X] T005 [P] Create constants in `packages/constants/src/git-sync.ts` (providers, connection kinds and statuses, automation triggers, PR states, CI statuses, error codes of contracts/rest-api.md rule 5) and export them from `packages/constants/src/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models and migration, write-only secrets, the single outbound client, the per-workspace switch and instance settings

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

T006–T011 edit the same file and run in order.

- [X] T006 Create `GitSyncWorkspaceSetting` in `apps/api/plane/db/models/git_sync.py` with the fields defined in data-model.md: `GitSyncWorkspaceSetting.workspace`, `GitSyncWorkspaceSetting.is_enabled`, `GitSyncWorkspaceSetting.summary_comment_enabled`, `GitSyncWorkspaceSetting.default_mappings`, `GitSyncWorkspaceSetting.bot_user`, `GitSyncWorkspaceSetting.legacy_migrated_at`
- [X] T007 Create `GitConnection` in `apps/api/plane/db/models/git_sync.py` with the fields defined in data-model.md: `GitConnection.workspace`, `GitConnection.kind`, `GitConnection.provider`, `GitConnection.owner`, `GitConnection.connected_by`, `GitConnection.base_url`, `GitConnection.host`, `GitConnection.credential_origin`, `GitConnection.insecure_http_acknowledged`, `GitConnection.ca_bundle`, `GitConnection.external_account_id`, `GitConnection.external_account_login`, `GitConnection.installation_id`, `GitConnection.app_id`, `GitConnection.status`, `GitConnection.status_reason`, `GitConnection.is_shared`, `GitConnection.shared_at`, `GitConnection.trust_host_emails`, `GitConnection.webhook_id`, `GitConnection.webhook_registered`, `GitConnection.access_token_encrypted`, `GitConnection.refresh_token_encrypted`, `GitConnection.private_key_encrypted`, `GitConnection.oauth_client_id`, `GitConnection.oauth_client_secret_encrypted`, `GitConnection.webhook_secret_encrypted`, `GitConnection.token_expires_at`, `GitConnection.legacy_workspace_integration_id`; add the CHECK and the three partial unique constraints of data-model.md "GitConnection → Constraints"; keep 🔒 fields out of `__str__`/`__repr__`
- [X] T008 Create `GitRepository` and `GitRepositoryLink` (extends `ProjectBaseModel`) in `apps/api/plane/db/models/git_sync.py` with the fields and unique constraints defined in data-model.md: `GitRepository.workspace`, `GitRepository.connection`, `GitRepository.external_id`, `GitRepository.full_path`, `GitRepository.default_branch`, `GitRepository.visibility`, `GitRepository.visibility_checked_at`, `GitRepository.web_url`, `GitRepository.is_missing`, `GitRepository.repository_hook_id`; `GitRepositoryLink.project`, `GitRepositoryLink.workspace`, `GitRepositoryLink.repository`, `GitRepositoryLink.created_by`, `GitRepositoryLink.state_mappings`, `GitRepositoryLink.merged_requires_closing_keyword`, `GitRepositoryLink.public_details_opt_in`, `GitRepositoryLink.needs_connection`, `GitRepositoryLink.mapping_error`, `GitRepositoryLink.legacy_repository_sync_id`
- [X] T009 Create `GitBranch`, `GitPullRequest` and `GitCommit` in `apps/api/plane/db/models/git_sync.py` with the fields and unique keys defined in data-model.md "GitBranch / GitPullRequest / GitCommit" — the common fields on each model (`GitBranch.workspace`, `GitBranch.repository`, `GitBranch.web_url`, `GitBranch.author_login`, `GitBranch.author_external_id`, and the same five on `GitPullRequest` and `GitCommit`) plus: `GitBranch.name`, `GitBranch.head_sha`, `GitBranch.is_deleted`; `GitPullRequest.external_id`, `GitPullRequest.number`, `GitPullRequest.title`, `GitPullRequest.state`, `GitPullRequest.is_draft`, `GitPullRequest.ci_status`, `GitPullRequest.source_branch`, `GitPullRequest.target_branch`, `GitPullRequest.head_sha`, `GitPullRequest.merged_at`, `GitPullRequest.merged_by_login`, `GitPullRequest.provider_updated_at`; `GitCommit.sha`, `GitCommit.message_summary`, `GitCommit.committed_at`, `GitCommit.on_default_branch`
- [X] T010 Create `GitWorkItemReference`, `GitAutomationEvent` and `GitSummaryComment` in `apps/api/plane/db/models/git_sync.py` with the fields, CHECK, partial unique constraints and panel index defined in data-model.md: `GitWorkItemReference.workspace`, `GitWorkItemReference.project`, `GitWorkItemReference.issue`, `GitWorkItemReference.link`, `GitWorkItemReference.target_type`, `GitWorkItemReference.branch`, `GitWorkItemReference.pull_request`, `GitWorkItemReference.commit`, `GitWorkItemReference.sources`, `GitWorkItemReference.is_closing`; `GitAutomationEvent.workspace`, `GitAutomationEvent.project`, `GitAutomationEvent.issue`, `GitAutomationEvent.trigger`, `GitAutomationEvent.source_type`, `GitAutomationEvent.source_key`, `GitAutomationEvent.repository`, `GitAutomationEvent.from_state`, `GitAutomationEvent.to_state`, `GitAutomationEvent.actor`, `GitAutomationEvent.actor_resolution`, `GitAutomationEvent.external_actor_login`, `GitAutomationEvent.delivery`; `GitSummaryComment.pull_request`, `GitSummaryComment.connection`, `GitSummaryComment.external_comment_id`, `GitSummaryComment.rendered_hash`, `GitSummaryComment.edit_count`, `GitSummaryComment.last_error`
- [X] T011 Create `GitEventDelivery` and `GitOutboundCall` in `apps/api/plane/db/models/git_sync.py` with the fields, partial unique constraint and indexes defined in data-model.md, using hard deletes for retention: `GitEventDelivery.workspace`, `GitEventDelivery.connection`, `GitEventDelivery.delivery_id`, `GitEventDelivery.event_type`, `GitEventDelivery.repository`, `GitEventDelivery.repository_label`, `GitEventDelivery.payload`, `GitEventDelivery.status`, `GitEventDelivery.error`, `GitEventDelivery.notes`, `GitEventDelivery.received_at`, `GitEventDelivery.processed_at`, `GitEventDelivery.replay_of`, `GitEventDelivery.replayed_by`; `GitOutboundCall.workspace`, `GitOutboundCall.connection`, `GitOutboundCall.purpose`, `GitOutboundCall.requested_by`, `GitOutboundCall.method`, `GitOutboundCall.url`, `GitOutboundCall.request_headers`, `GitOutboundCall.response_status`, `GitOutboundCall.response_headers`, `GitOutboundCall.duration_ms`, `GitOutboundCall.response_excerpt`, `GitOutboundCall.error_code`
- [X] T012 [P] Add the two nullable columns defined in data-model.md "Changes to existing models" — `IssueActivity.source` and `IssueActivity.source_data` — to `apps/api/plane/db/models/issue.py`
- [X] T013 [P] Add `BotTypeEnum.GIT_SYNC` (data-model.md "Changes to existing models") in `apps/api/plane/db/models/user.py`
- [X] T014 Export the new models from `apps/api/plane/db/models/__init__.py`, then run `cd apps/api && uv run python manage.py makemigrations db -n git_sync` to generate `apps/api/plane/db/migrations/0126_git_sync.py` and the rewritten `apps/api/migrations_lockfile.txt` (never edited by hand); confirm `makemigrations --check --dry-run` is clean
- [X] T015 Add Git Sync factories (setting, connection of each provider/kind, repository, link, branch, PR, commit, reference, delivery) to `apps/api/plane/tests/factories.py` and signed GitHub / GitLab payload fixture helpers in `apps/api/plane/tests/unit/git_sync/fixtures.py`

### Tests for the foundation (write first, must fail)

- [X] T016 [P] Unit tests for the outbound policy and transport in `apps/api/plane/tests/unit/git_sync/test_outbound_policy.py`, covering every item of the "Outbound policy" row in quickstart.md §1 (FR-003/004/005/010), with DNS patched as `apps/api/plane/tests/unit/bg_tasks/test_url_security.py` does
- [X] T017 [P] Unit tests for redaction in `apps/api/plane/tests/unit/git_sync/test_redaction.py` (header allow-list, URL scrubbing, token-shaped strings, token-endpoint bodies never stored — R16, FR-051)
- [X] T018 [P] Unit tests in `apps/api/plane/tests/unit/git_sync/test_secrets.py` (fail-closed encrypt/decrypt, R4) and `apps/api/plane/tests/unit/git_sync/test_flags.py` (row value, `null` follows `GIT_SYNC_DEFAULT_ENABLED`, R8)
- [X] T019 [P] Unit test in `apps/api/plane/tests/unit/git_sync/test_single_outbound_door.py` that greps `apps/api/plane/utils/git_sync/`, `apps/api/plane/app/views/git_sync/` and `apps/api/plane/bgtasks/git_sync_task.py` for forbidden HTTP imports outside `outbound.py` (contracts/provider-outbound.md)
- [X] T020 [P] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_instance_app.py`: encrypted `GIT_SYNC` keys return only `is_set`; trusted hosts/networks validation (R2); `PATCH /api/instances/workspaces/<pk>/git-sync/` is instance-admin only; flag off → Git Sync routes answer `404` (contracts/rest-api.md "Instance admin API", rule 1)

### Implementation of the foundation

- [X] T021 [P] Implement the fail-closed secret wrapper (`encrypt_secret`, `decrypt_secret`, `SecretStorageError`) in `apps/api/plane/utils/git_sync/secrets.py` on top of `apps/api/plane/license/utils/encryption.py` (R4, FR-009)
- [X] T022 [P] Implement header allow-list, URL scrubbing, body scrubbing and token-endpoint detection in `apps/api/plane/utils/git_sync/redaction.py` (R16, FR-051)
- [X] T023 [P] Add the optional `ssl_context` keyword to `PinnedIPAdapter` in `apps/api/plane/utils/url_security.py`, keeping the current behaviour as the default (R3); existing `test_url_security.py` and `test_ssrf_advisories.py` must still pass
- [X] T024 [P] Add the `GIT_SYNC` category keys of R9 (six GitHub App keys, four OAuth keys, `GIT_SYNC_TRUSTED_HOSTS`, `GIT_SYNC_TRUSTED_NETWORKS`, `GIT_SYNC_DEFAULT_ENABLED`, with `is_encrypted` as stated there) to `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T025 Implement the destination policy in `apps/api/plane/utils/git_sync/outbound.py`: three-tier classification of the resolved address, `OutboundDestinationRefused(reason_code, host)`, trusted hosts/networks always read from the database through a 30 s Redis cache and ignored when `settings.IS_SELF_MANAGED` is false, plus the save-time validators for trusted host and CIDR entries (R1, R2, FR-004)
- [X] T026 Implement the transport in `apps/api/plane/utils/git_sync/outbound.py`: socket pinned to the validated address, TLS verification always on with the optional per-connection CA bundle validated per `GitConnection.ca_bundle` in data-model.md, plain HTTP only with `GitConnection.insecure_http_acknowledged`, credentials attached only when the request origin equals `GitConnection.credential_origin`, same-origin redirects (≤ 3) and `Link: rel="next"`, `trust_env=False`, timeouts and body cap of contracts/provider-outbound.md (R1, R3, R5)
- [X] T027 Implement the per-connection rate limit, retry/back-off classification, `GitConnection.status` transitions (`degraded`, `needs_reauth`, back to `active`) and one redacted `GitOutboundCall` row per attempt with `GitOutboundCall.purpose` and `GitOutboundCall.requested_by` as defined in data-model.md, in `apps/api/plane/utils/git_sync/outbound.py` (R19, R16, FR-050, FR-057)
- [X] T028 [P] Implement `is_git_sync_enabled(workspace)` and lazy creation of the `GitSyncWorkspaceSetting` row in `apps/api/plane/utils/git_sync/flags.py` (R8, FR-055)
- [X] T029 Implement `GitSyncEnabledPermission` (answers `404` when off) in `apps/api/plane/app/permissions/git_sync.py` and export it from `apps/api/plane/app/permissions/__init__.py`
- [X] T030 [P] Define the `Provider` protocol, result dataclasses (`CheckResult`, `Account`, `Repo`, `Page`, `HookRef`, `ManualSetup`) and normalised events in `apps/api/plane/utils/git_sync/providers/base.py` per contracts/provider-outbound.md "Provider adapter interface"
- [X] T031 In `apps/api/plane/license/api/views/configuration.py`, return encrypted `GIT_SYNC` keys with an empty value and `is_set` only, and validate `GIT_SYNC_TRUSTED_HOSTS` / `GIT_SYNC_TRUSTED_NETWORKS` on save with the validators from T025 (R2, R9)
- [X] T032 Add `PATCH /api/instances/workspaces/<uuid:pk>/git-sync/` and the read-only `git_sync_enabled` list field in `apps/api/plane/license/api/views/workspace.py`, route it in `apps/api/plane/license/urls.py` (contracts/rest-api.md "Instance admin API"), writing `GitSyncWorkspaceSetting.is_enabled` as defined in data-model.md
- [X] T033 [P] Add the read-only `git_sync_enabled` field to the workspace serializers in `apps/api/plane/app/serializers/workspace.py` (R8)
- [X] T034 Create empty URL modules `apps/api/plane/app/urls/git_sync.py` and `apps/api/plane/api/urls/git_sync.py`, include them from `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/api/urls/__init__.py`, and create `apps/api/plane/app/serializers/git_sync.py` and `apps/api/plane/api/serializers/git_sync.py` exported from their package `__init__.py` files
- [X] T035 [P] Add `git_sync_enabled` to the workspace types in `packages/types/src/workspace.ts` and `packages/types/src/instance/workspace.ts`
- [X] T036 Create the web scaffolding: `apps/web/services/git-sync.service.ts` (extends `APIService`), the root Git Sync store in `apps/web/store/git-sync/index.ts` registered in `apps/web/store/root.store.ts`, and the hook `apps/web/hooks/store/use-git-sync.ts` exposing a `isGitSyncEnabled` check from the workspace payload (contracts/ui.md "Frontend structure")
- [X] T037 Build the instance-admin page `apps/admin/app/(all)/(dashboard)/git-sync/page.tsx` with `apps/admin/app/(all)/(dashboard)/git-sync/form.tsx` (GitHub App and OAuth app fields showing "Configured" for secrets; trusted hosts / networks editors with inline validation; cloud notice), register the route in `apps/admin/app/routes.ts` and the entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx` (contracts/ui.md "Instance → Git Sync")
- [X] T038 Add the per-workspace Git Sync switch to the workspace list in `apps/admin/app/(all)/(dashboard)/workspace/page.tsx`, calling the route from T032
- [X] T039 Add the foundation's `git_sync` strings (admin page, shared status/error labels) to `packages/i18n/src/locales/en/integration.json` and, using the `translate` skill, to `integration.json` of every other locale directory under `packages/i18n/src/locales/`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Migration applies, T016–T020 pass, the instance admin can configure apps, trust a host and switch a workspace on or off — user story work can begin

---

## Phase 3: User Story 1 - Workspace admin connects a code host (Priority: P1) 🎯 MVP

**Goal**: A workspace admin adds, tests, saves, edits and deletes a connection for each of the four provider variants; secrets are never returned after saving

**Independent Test**: quickstart.md §3 scenarios 1, 1b, 1c, 1d — each provider variant ends as a healthy listed connection; a non-admin is refused; forbidden destinations are refused before any request

### Tests for User Story 1 ⚠️ write first, must fail

- [X] T040 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_connections_app.py`: role matrix, no secret in any response, webhook secret shown once, base-URL change needs credentials, cross-workspace ids → `404`, refused destinations, plain-HTTP acknowledgement, test-connection throttle and scrubbed excerpt (FR-002/005/006/009/010/012/013)
- [X] T041 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_github_install_app.py`: installation id without proof refused; state single-use, session-bound and expiring; redirect only to the fixed settings path (FR-011, FR-015)
- [X] T042 [P] [US1] Unit tests for the state store in `apps/api/plane/tests/unit/git_sync/test_oauth_state.py` (hash stored, `GETDEL` single use, 10-minute expiry, session and user binding, purposes `connect` / `share` / `install` — R7)

### Implementation for User Story 1

- [X] T043 [P] [US1] Implement session-bound single-use state with PKCE verifier storage in `apps/api/plane/utils/git_sync/oauth_state.py` (R7, FR-015)
- [X] T044 [P] [US1] Implement GitHub authentication and connection operations in `apps/api/plane/utils/git_sync/providers/github.py`: app JWT, installation tokens cached in Redis ≤ 50 min, `check`, `get_account`, `register_webhook` / `remove_webhook` for Enterprise Server via `PATCH /app/hook/config`, and installation proof via `GET /user/installations` with a discarded user token (R6, contracts/provider-outbound.md "Endpoints used")
- [X] T045 [P] [US1] Implement GitLab `check`, `get_account` and group-hook `register_webhook` / `remove_webhook` (returning `ManualSetup` when the token cannot) in `apps/api/plane/utils/git_sync/providers/gitlab.py` (R6)
- [X] T046 [US1] Implement `can_use(connection, user)` and listing rules in `apps/api/plane/utils/git_sync/services/connections.py` per data-model.md "Who may use a connection" (FR-012)
- [X] T047 [US1] Implement create, test, update, rotate-webhook-secret and disconnect in `apps/api/plane/utils/git_sync/services/connections.py`: validation of `GitConnection.base_url` and `GitConnection.ca_bundle` per data-model.md "GitConnection → Validation"; credentials stored through `secrets.py` with `GitConnection.credential_origin` recorded; generated `GitConnection.webhook_secret_encrypted` and `GitConnection.webhook_id`; base-URL or https→http change requires a full credential set (R5); disconnect follows the `disconnected` transition of data-model.md "State transitions" (FR-001/003/005/007/010/013)
- [X] T048 [US1] Implement Celery tasks `register_webhook(connection_id)` and `remove_webhook(connection_id)` with the flag check at entry in `apps/api/plane/bgtasks/git_sync_task.py` (FR-008, R8)
- [X] T049 [US1] Add `GitConnectionSerializer` (read shape of contracts/rest-api.md "Connection", no 🔒 field), the write serializer with write-only credential fields, and `GitSyncSettingsSerializer` in `apps/api/plane/app/serializers/git_sync.py`
- [X] T050 [US1] Implement the workspace connection views in `apps/api/plane/app/views/git_sync/connection.py` — list, `test/`, create, `github/install/`, retrieve, patch, `rotate-webhook-secret/`, delete — with roles, throttles and error codes of contracts/rest-api.md "Workspace connections"
- [X] T051 [US1] Implement the installation callback `GET /api/git-sync/github/setup/` in `apps/api/plane/app/views/git_sync/oauth.py` (state check, code exchange, installation proof, connection creation, fixed redirect — R6)
- [X] T052 [US1] Implement `GET` / `PATCH settings/` in `apps/api/plane/app/views/git_sync/settings.py`, reading and writing `GitSyncWorkspaceSetting.summary_comment_enabled` and `GitSyncWorkspaceSetting.default_mappings` as defined in data-model.md and never accepting `is_enabled` (contracts/rest-api.md "Workspace settings and migration")
- [X] T053 [US1] Route the views of T050–T052 in `apps/api/plane/app/urls/git_sync.py` and export them from `apps/api/plane/app/views/git_sync/__init__.py` and `apps/api/plane/app/views/__init__.py`
- [X] T054 [P] [US1] Add connection and settings methods to `apps/web/services/git-sync.service.ts` and implement `apps/web/store/git-sync/connection.store.ts` (the one-time webhook secret is never kept in the store)
- [X] T055 [US1] Build the connection components in `apps/web/components/git-sync/connections/`: list with status and "Unencrypted" badges and whom-to-ask for `needs_reauth`, provider picker, add/edit modal with password inputs cleared after submit, test-result view rendered as text, plain-HTTP warning checkbox, `destination_not_allowed` explanation, one-time webhook URL/secret reveal (contracts/ui.md "Add connection", "Connections list")
- [X] T056 [US1] Create the settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx` (admin edit, member read-only, hidden when `git_sync_enabled` is false), register it in `apps/web/app/routes/core.ts`, and add the entry to `WORKSPACE_SETTINGS` in `packages/constants/src/settings/workspace.ts`
- [X] T057 [US1] Add this story's `git_sync` strings to `packages/i18n/src/locales/en/integration.json` and, with the `translate` skill, to every other locale's `integration.json`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Connections can be created, tested, listed, edited and deleted for all four variants; T040–T042 pass

---

## Phase 4: User Story 2 - Project lead links repositories to a project (Priority: P1)

**Goal**: A project admin browses a usable connection's repositories, links and unlinks them; the same repository can be linked to several projects

**Independent Test**: quickstart.md §3 scenario 2 — two projects link the same repository; a project member is refused; an inaccessible repository or foreign connection is refused on every route

### Tests for User Story 2 ⚠️ write first, must fail

- [X] T058 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_links_app.py`: role matrix, repository browser limited to project admins with `can_use`, inaccessible repository → `400 repository_not_accessible`, foreign connection → `404`, `409 already_linked`, monorepo links, unlink keeps history, repository attributes taken from the provider not the request (FR-020, FR-021)
- [X] T059 [P] [US2] Contract tests for the public API links in `apps/api/plane/tests/contract/api/test_git_sync_api.py` and per-role parity cases added to `apps/api/plane/tests/contract/api/test_api_permission_parity.py` (FR-022)

### Implementation for User Story 2

- [X] T060 [P] [US2] Implement `list_repositories`, `get_repository` and repository-level hook registration for GitHub in `apps/api/plane/utils/git_sync/providers/github.py`
- [X] T061 [P] [US2] Implement `list_repositories`, `get_repository` and project-hook registration for GitLab in `apps/api/plane/utils/git_sync/providers/gitlab.py`
- [X] T062 [US2] Implement link create, re-point (`connection_id`), unlink and list in `apps/api/plane/utils/git_sync/services/links.py`: workspace match, `can_use`, live access proof through the connection, `GitRepository` upserted only from the provider's answer with `GitRepository.web_url` and `GitRepository.visibility` set as defined in data-model.md, `GitRepository.repository_hook_id` stored when a hook is created, soft-delete on unlink (plan.md constraint 3, FR-020/021)
- [X] T063 [US2] Add `GitRepositoryLinkSerializer` and the repository-browser serializer to `apps/api/plane/app/serializers/git_sync.py` (contracts/rest-api.md "RepositoryLink")
- [X] T064 [US2] Implement `GET connections/<id>/repositories/` in `apps/api/plane/app/views/git_sync/connection.py` with the `git_sync_browse` throttle
- [X] T065 [US2] Implement the project link views (list, create, patch `connection_id`, delete) in `apps/api/plane/app/views/git_sync/link.py` and route them in `apps/api/plane/app/urls/git_sync.py`
- [X] T066 [US2] Implement the public API repository-link list/create in `apps/api/plane/api/views/git_sync.py` with `apps/api/plane/api/serializers/git_sync.py`, routed in `apps/api/plane/api/urls/git_sync.py`, calling the same service functions as T065
- [X] T067 [P] [US2] Add link and repository-browser methods to `apps/web/services/git-sync.service.ts` and implement `apps/web/store/git-sync/link.store.ts`
- [X] T068 [US2] Build the link components in `apps/web/components/git-sync/links/`: connection picker (usable connections only, personal ones labelled with the owner), debounced repository search, link rows with `needs_connection` / public flags and unlink (contracts/ui.md "Link repository")
- [X] T069 [US2] Create the project page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx`, register it in `apps/web/app/routes/core.ts`, and add the entry in `packages/constants/src/settings/project.ts`
- [X] T070 [US2] Add this story's `git_sync` strings to `packages/i18n/src/locales/en/integration.json` and, with the `translate` skill, to every other locale's `integration.json`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Repositories can be linked and unlinked through the UI, app API and public API with identical rules; T058–T059 pass

---

## Phase 5: User Story 3 - Git activity shows up on the work item (Priority: P1)

**Goal**: Authenticated provider events create branch / PR / commit entries on the work items they mention, confined to the authenticating connection and to projects that linked the repository

**Independent Test**: quickstart.md §3 scenario 3 — a branch, a PR and a commit mentioning an identifier appear in the Development panel within 30 s; a mention of an unlinked project's item leaves no trace

### Tests for User Story 3 ⚠️ write first, must fail

- [X] T071 [P] [US3] Unit tests in `apps/api/plane/tests/unit/git_sync/test_references.py`: identifier grammar, word boundaries, case, closing keywords, 50-item cap, 64 KB input bound, pathological inputs in linear time (R17, FR-028/030/036)
- [X] T072 [P] [US3] Unit tests in `apps/api/plane/tests/unit/git_sync/test_github_events.py` and `apps/api/plane/tests/unit/git_sync/test_gitlab_events.py`: fixture payloads → normalised events for every event listed in contracts/webhook-intake.md "Events consumed"
- [X] T073 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_webhook_app.py`: identical `401` for unknown connection and bad secret, size limit `413`, throttles, duplicate delivery, same delivery id on two connections both accepted, event naming another connection's repository changes nothing, flag off → nothing stored (FR-023–027)
- [X] T074 [P] [US3] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_process_delivery.py`: repository resolved only by `(connection_id, external_id)`, natural-key upserts, out-of-order updates ignored, reference reconciliation on PR edit, redelivery yields one entry, truncation recorded, repository rename / visibility / deletion (SC-010)
- [X] T075 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_development_app.py`: restricted guest gets the same refusal as the work item, 20-commit cap with `commits_total`, unlinked-project identifier leaves no trace, URLs off the connection's host are blank, published-view API responses contain no Development keys (FR-031/032/033, R21); add the public-API development read to `apps/api/plane/tests/contract/api/test_git_sync_api.py`

### Implementation for User Story 3

- [X] T076 [P] [US3] Implement the identifier and closing-keyword parser and the link-scoped resolver in `apps/api/plane/utils/git_sync/references.py` (R17, FR-028/029/030)
- [X] T077 [P] [US3] Implement `parse_event` for GitHub (pure, no I/O) in `apps/api/plane/utils/git_sync/providers/github.py`
- [X] T078 [P] [US3] Implement `parse_event` for GitLab (pure, no I/O) in `apps/api/plane/utils/git_sync/providers/gitlab.py`
- [X] T079 [US3] Implement the two webhook views in `apps/api/plane/app/views/git_sync/webhook.py` following the eight ordered steps of contracts/webhook-intake.md "Request handling" (dummy-secret comparison, per-IP then per-connection throttles, flag check, `GitEventDelivery.delivery_id` derivation and duplicate handling per data-model.md, shared-address fan-out by installation), and route them in `apps/api/plane/app/urls/git_sync.py`
- [X] T080 [US3] Implement `process_delivery(delivery_id)` in `apps/api/plane/bgtasks/git_sync_task.py` per contracts/webhook-intake.md "Processing guarantees" steps 1–4 and 6: connection-scoped repository lookup, upserts honouring `GitPullRequest.provider_updated_at` and the `GitPullRequest.state` transitions of data-model.md, same-origin `web_url` (R18), reference reconciliation with `GitWorkItemReference.sources` and `GitWorkItemReference.is_closing`, `GitEventDelivery.status` / `GitEventDelivery.error` / `GitEventDelivery.notes` updates, `installation` events → connection status
- [X] T081 [US3] Implement `refresh_repository(repository_id)` in `apps/api/plane/bgtasks/git_sync_task.py` and call it for `RepositoryChanged` events (rename, transfer, visibility, deletion → `GitRepository.full_path`, `GitRepository.visibility`, `GitRepository.is_missing` as defined in data-model.md)
- [X] T082 [US3] Implement the panel query in `apps/api/plane/utils/git_sync/services/development.py` (branches, PRs, 20 most recent commits + total, using the panel index) and the Development serializer in `apps/api/plane/app/serializers/git_sync.py`
- [X] T083 [US3] Implement `GET development/` in `apps/api/plane/app/views/git_sync/development.py` with `allow_permission` and `issue_hidden_from_guest` exactly as other work-item sub-resources (plan.md constraint 8), routed in `apps/api/plane/app/urls/git_sync.py`
- [X] T084 [US3] Implement the public API `GET …/work-items/<id>/development/` (payload without `actions`) in `apps/api/plane/api/views/git_sync.py` and `apps/api/plane/api/urls/git_sync.py`
- [X] T085 [P] [US3] Add the development method to `apps/web/services/git-sync.service.ts` and implement `apps/web/store/git-sync/development.store.ts`
- [X] T086 [US3] Build the panel in `apps/web/components/git-sync/development/` (Branches / Pull requests / Commits sections, "Draft" label, CI icon, "20 of N", text nodes only, links only for non-empty `url` with `target="_blank" rel="noopener noreferrer"`, no provider images — contracts/ui.md "Development panel", R18)
- [X] T087 [US3] Mount the Development collapsible in `apps/web/components/issues/issue-detail-widgets/issue-detail-widget-collapsibles.tsx` and `apps/web/components/issues/issue-detail-widgets/root.tsx` so it appears in the detail page and the peek view, hidden when Git Sync is off; add nothing to `apps/space`
- [X] T088 [US3] Add this story's `git_sync` strings to `packages/i18n/src/locales/en/integration.json` and, with the `translate` skill, to every other locale's `integration.json`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Stories 1–3 together deliver the core value (verified connection → linked repository → activity on the work item); T071–T075 pass

---

## Phase 6: User Story 4 - Work items move through states automatically (Priority: P2)

**Goal**: Per-link state mappings move referenced items on code events, credited to an established person or to the workspace's Git Sync bot, exactly once

**Independent Test**: quickstart.md §3 scenario 4 — "PR opened → In Review" and "PR merged → Done" produce two state changes with "via Git Sync" activity; redelivery changes nothing

### Tests for User Story 4 ⚠️ write first, must fail

- [X] T089 [P] [US4] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_automation.py`: each trigger, completed items not moved, no write access → no pre-merge automation, merge-time automation for fork PRs, actor resolution order, typed commit e-mail never makes a user the actor, matched user without project rights → bot, deleted-state mapping skipped and flagged, replay produces no second change or activity (FR-035–040, SC-003, SC-010)
- [X] T090 [P] [US4] Unit tests in `apps/api/plane/tests/unit/git_sync/test_bot.py`: cannot sign in, has no API token and cannot be given one, not in seat counts, project membership follows links (FR-041)
- [X] T091 [P] [US4] Add mapping cases to `apps/api/plane/tests/contract/app/test_git_sync_links_app.py` (state of another project → `400 invalid_state`, unknown trigger key rejected, workspace default mappings applied on create) and create `apps/api/plane/tests/contract/app/test_git_sync_settings_app.py` for `GET`/`PATCH settings/` roles and `default_mappings` validation (FR-035)

### Implementation for User Story 4

- [X] T092 [P] [US4] Implement the per-workspace bot in `apps/api/plane/utils/git_sync/bot.py`: lazy creation under `select_for_update` on the setting row, stored in `GitSyncWorkspaceSetting.bot_user` (data-model.md), workspace and project membership at role `MEMBER`, activation with a project's first link and deactivation with its last (R11, D8)
- [X] T093 [P] [US4] Reject bot owners in the API-token creation serializers in `apps/api/plane/app/serializers/api.py` (R11, FR-041)
- [X] T094 [P] [US4] Implement `get_repo_permission` and `get_account_attested_email` for GitHub in `apps/api/plane/utils/git_sync/providers/github.py` (R13)
- [X] T095 [P] [US4] Implement `get_repo_permission` and `get_account_attested_email` for GitLab in `apps/api/plane/utils/git_sync/providers/gitlab.py` (R13)
- [X] T096 [P] [US4] Add the optional `source` argument to `issue_activity()` in `apps/api/plane/bgtasks/issue_activities_task.py`, copied onto the created activities as `IssueActivity.source` and `IssueActivity.source_data` (data-model.md "Changes to existing models"), with `source_data.url` validated against the connection's web origin (R12, FR-042)
- [X] T097 [US4] Implement automation in `apps/api/plane/utils/git_sync/automation.py`: trigger selection from normalised events, write-access gate cached 5 min and failing closed, actor resolution (personal connection → attested e-mail where `GitConnection.trust_host_emails` or a verifying host allows → bot), completed-group guard, `GitRepositoryLink.merged_requires_closing_keyword` rule, `GitRepositoryLink.mapping_error` flagging, and the `GitAutomationEvent` ledger row with `GitAutomationEvent.trigger`, `GitAutomationEvent.source_type`, `GitAutomationEvent.source_key` and `GitAutomationEvent.actor_resolution` as defined in data-model.md, inserted in the same transaction as the state change (R13, FR-036–040)
- [X] T098 [US4] Call automation from `process_delivery` in `apps/api/plane/bgtasks/git_sync_task.py` (step 5 of contracts/webhook-intake.md "Processing guarantees"), including closing-keyword commits reaching the default branch via `GitCommit.on_default_branch`, and retry on provider unavailability while keeping the same delivery row
- [X] T099 [US4] Extend `apps/api/plane/utils/git_sync/services/links.py`: validate `GitRepositoryLink.state_mappings` per data-model.md "GitRepositoryLink → Validation", resolve `GitSyncWorkspaceSetting.default_mappings` state groups to project states on create, and call `bot.py` on link create and unlink; accept `state_mappings` and `merged_requires_closing_keyword` in `PATCH links/<id>/` in `apps/api/plane/app/views/git_sync/link.py`
- [X] T100 [US4] Validate `default_mappings` (known triggers → state groups) in `PATCH settings/` in `apps/api/plane/app/views/git_sync/settings.py`
- [X] T101 [P] [US4] Add `source` and `source_data` to the work-item activity type in `packages/types/src/issues/activity/issue_activity.ts` and render "via Git Sync" with the PR/commit link and external actor text in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/state.tsx`
- [X] T102 [US4] Add the mappings editor (limited to this project's states, `mapping_error` flag, "move on any reference" switch) to `apps/web/components/git-sync/links/` and the workspace default-mappings editor to `apps/web/components/git-sync/connections/`, shown on the pages from T056 and T069
- [X] T103 [US4] Add this story's `git_sync` strings to `packages/i18n/src/locales/en/integration.json` and, with the `translate` skill, to every other locale's `integration.json`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Automation moves items once per trigger with correct attribution; T089–T091 pass

---

## Phase 7: User Story 5 - Reviewers see work-item context on the PR (Priority: P2)

**Goal**: Exactly one Plane summary comment per PR with resolvable references, edited in place, with detail level set by repository visibility

**Independent Test**: quickstart.md §3 scenario 5 — one comment for a PR mentioning two items, edited in place within ~5 s after a description edit or a state change; identifiers and links only on a public repository

### Tests for User Story 5 ⚠️ write first, must fail

- [X] T104 [P] [US5] Unit tests in `apps/api/plane/tests/unit/git_sync/test_summary_comment.py`: escaping, mention defusing, public vs private detail, per-project link opt-in, collapse above 10, no e-mails, only `WEB_URL` links, unlinked-project items absent (FR-044/045/047)
- [X] T105 [P] [US5] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_summary_comment.py`: single comment per PR, batching key, unchanged hash skips the provider call, marker-based repair after a crash, workspace switch off → no call, `public_details_opt_in` needs `acknowledge_public` (FR-043, FR-046)

### Implementation for User Story 5

- [X] T106 [P] [US5] Implement the renderer in `apps/api/plane/utils/git_sync/summary_comment.py` following contracts/provider-outbound.md "Summary comment body" and R14, treating `GitRepository.visibility` `unknown` as public as defined in data-model.md
- [X] T107 [P] [US5] Implement `upsert_comment` and lookup by hidden marker for GitHub in `apps/api/plane/utils/git_sync/providers/github.py`
- [X] T108 [P] [US5] Implement `upsert_comment` and lookup by hidden marker for GitLab in `apps/api/plane/utils/git_sync/providers/gitlab.py`
- [X] T109 [US5] Implement `refresh_summary_comment(pull_request_id)` in `apps/api/plane/bgtasks/git_sync_task.py`: 5 s countdown behind a Redis `SET NX EX` key, row lock, `GitSummaryComment.rendered_hash` comparison, `GitSummaryComment.external_comment_id` saved right after the first post, `GitSummaryComment.edit_count` and `GitSummaryComment.last_error` maintained as defined in data-model.md, honouring `GitSyncWorkspaceSetting.summary_comment_enabled` and the flag (R14)
- [X] T110 [US5] Schedule the refresh from `process_delivery` in `apps/api/plane/bgtasks/git_sync_task.py` and, when a state activity is written for an issue with PR references, from `apps/api/plane/bgtasks/issue_activities_task.py`
- [X] T111 [US5] Accept `public_details_opt_in` (true only with `acknowledge_public: true`) in `PATCH links/<id>/` via `apps/api/plane/utils/git_sync/services/links.py` and `apps/api/plane/app/views/git_sync/link.py`, per `GitRepositoryLink.public_details_opt_in` in data-model.md (FR-044)
- [X] T112 [US5] Add the summary-comment switch to `apps/web/components/git-sync/connections/` (workspace settings page) and the "show full details on public repository" switch with its confirmation to `apps/web/components/git-sync/links/`
- [X] T113 [US5] Add this story's `git_sync` strings to `packages/i18n/src/locales/en/integration.json` and, with the `translate` skill, to every other locale's `integration.json`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Summary comments are posted, updated in place and safe on public repositories; T104–T105 pass

---

## Phase 8: User Story 6 - Create a branch or draft PR from a work item (Priority: P3)

**Goal**: An editor creates `<identifier>-<slug>` from the default branch of a linked repository and opens a draft PR from it

**Independent Test**: quickstart.md §3 scenario 6 — the branch exists on the provider and in the panel, then the draft PR; a viewer is refused; an existing branch gives a clear message

### Tests for User Story 6 ⚠️ write first, must fail

- [X] T114 [P] [US6] Unit tests in `apps/api/plane/tests/unit/git_sync/test_branch_name.py`: valid, length-limited names for hostile, empty and very long titles (R17, FR-048)
- [X] T115 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_actions_app.py`: editor vs viewer, `link_id` optional only with one link, `409 branch_exists`, `400 connection_unavailable` for a flagged link or an unshared personal connection, branch must belong to the item and the link's repository, throttle, outbound call recorded with the requesting user (FR-048, FR-049)

### Implementation for User Story 6

- [X] T116 [P] [US6] Implement the name generator in `apps/api/plane/utils/git_sync/branch_name.py` (R17)
- [X] T117 [P] [US6] Implement `create_branch` and `create_draft_pull_request` for GitHub in `apps/api/plane/utils/git_sync/providers/github.py`
- [X] T118 [P] [US6] Implement `create_branch` and `create_draft_pull_request` for GitLab in `apps/api/plane/utils/git_sync/providers/gitlab.py`
- [X] T119 [US6] Implement the two actions and the `actions` block of the Development payload in `apps/api/plane/utils/git_sync/services/development.py` (server-generated name, link's own connection, branch and reference rows created on success, nothing on failure, `GitOutboundCall.requested_by` set as defined in data-model.md)
- [X] T120 [US6] Implement `POST development/branches/` and `POST development/pull-requests/` in `apps/api/plane/app/views/git_sync/development.py` with the `git_sync_action` throttle, routed in `apps/api/plane/app/urls/git_sync.py`
- [X] T121 [US6] Add the action methods to `apps/web/services/git-sync.service.ts` and `apps/web/store/git-sync/development.store.ts`, and the *Create branch* / *Open draft PR* buttons with the repository picker and error toasts (`@plane/blocks/toast`) in `apps/web/components/git-sync/development/` and `apps/web/components/issues/issue-detail-widgets/action-buttons.tsx`
- [X] T122 [US6] Add this story's `git_sync` strings to `packages/i18n/src/locales/en/integration.json` and, with the `translate` skill, to every other locale's `integration.json`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Both actions work end to end and appear in the panel; T114–T115 pass

---

## Phase 9: User Story 7 - Member adds a personal connection (Priority: P3)

**Goal**: A member proves which code-host account is theirs (no token stored), may share the connection with the workspace through a second authorization, and loses it on leaving

**Independent Test**: quickstart.md §3 scenario 7 — the member is credited for a merge; another project admin cannot browse the connection until it is shared

### Tests for User Story 7 ⚠️ write first, must fail

- [X] T123 [P] [US7] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_personal_connections_app.py`: unshared connection unusable by others including admins, no token stored until shared, share requires `acknowledged`, unshare erases tokens and flags links, duplicate account → `409 account_already_connected`, callback rejects foreign/replayed/expired state, admin may delete but not read/edit/test, revoked on member removal / leave / deactivation, owner no longer a member → treated as deleted (FR-014–019)

### Implementation for User Story 7

- [X] T124 [P] [US7] Implement the OAuth helpers (authorize URL with PKCE, token exchange, `GET /user`), personal repository listing and repository-hook creation for GitHub in `apps/api/plane/utils/git_sync/providers/github.py` (R7, contracts/provider-outbound.md "OAuth (personal)")
- [X] T125 [P] [US7] Implement the same OAuth helpers, personal project listing and token refresh for GitLab in `apps/api/plane/utils/git_sync/providers/gitlab.py`
- [X] T126 [US7] Implement personal connect, share, unshare, test and `revoke_personal_connections(workspace_id, user_id)` in `apps/api/plane/utils/git_sync/services/connections.py`: identity-only connect that discards the token, `GitConnection.is_shared` / `GitConnection.shared_at` set only when the sharing authorization stored a token (data-model.md "GitConnection → Validation"), the FR-018 unique constraint surfaced as `409`, and the owner-is-active-member re-check inside `can_use` (R7)
- [X] T127 [US7] Implement the personal-connection views (`/api/users/me/git-sync/connections/`, `authorize/`, `share/authorize/`, `unshare/`, `test/`, delete) in `apps/api/plane/app/views/git_sync/personal.py` and the `GET /api/git-sync/oauth/callback/` view in `apps/api/plane/app/views/git_sync/oauth.py`, routed in `apps/api/plane/app/urls/git_sync.py` (contracts/rest-api.md "Personal connections")
- [X] T128 [P] [US7] Call `revoke_personal_connections` from member removal and leave in `apps/api/plane/app/views/workspace/member.py`
- [X] T129 [P] [US7] Call `revoke_personal_connections` from `apps/api/plane/api/views/member.py`
- [X] T130 [P] [US7] Call `revoke_personal_connections` on user deactivation in `apps/api/plane/app/views/user/base.py`
- [X] T131 [US7] Add the personal-connection methods to `apps/web/services/git-sync.service.ts` and `apps/web/store/git-sync/connection.store.ts`, build `apps/web/components/git-sync/profile/` (connect per workspace and host, attribution-only notice, sharing dialog listing what sharing permits with a required checkbox, stop sharing), add the tab in `apps/web/components/settings/profile/content/pages/` and the entry in `packages/constants/src/settings/profile.ts` (contracts/ui.md "Profile → Connections")
- [X] T132 [US7] Add this story's `git_sync` strings to `packages/i18n/src/locales/en/integration.json` and, with the `translate` skill, to every other locale's `integration.json`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Personal connections attribute activity, stay private until shared and are revoked with membership; T123 passes

---

## Phase 10: User Story 8 - Admin diagnoses problems with the sync log (Priority: P3)

**Goal**: Workspace admins see every delivery and outbound call (already redacted) and can replay a delivery; project admins see delivery outcomes for their links; entries expire after 30 days

**Independent Test**: quickstart.md §3 scenario 8 — a failing delivery is found with its error, replayed after the fix and succeeds once; outbound entries show `[redacted]` for `Authorization`

### Tests for User Story 8 ⚠️ write first, must fail

- [X] T133 [P] [US8] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_log_app.py`: workspace-admin full view vs project-admin reduced view limited to their links, others refused, replay runs under the original connection against current links without duplicate state changes, `409 connection_inactive`, replay throttle (FR-050–053)
- [X] T134 [P] [US8] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_cleanup.py`: rows of both log tables older than 30 days are hard-deleted with their payloads, newer rows kept (FR-050)

### Implementation for User Story 8

- [X] T135 [US8] Implement role-based listing, detail and replay in `apps/api/plane/utils/git_sync/services/sync_log.py`; a replay creates a row with `GitEventDelivery.replay_of` and `GitEventDelivery.replayed_by` as defined in data-model.md and enqueues `process_delivery` (R16, FR-053)
- [X] T136 [US8] Add the full delivery, outbound-call and reduced project-admin serializers to `apps/api/plane/app/serializers/git_sync.py` (FR-052)
- [X] T137 [US8] Implement the log views (workspace list, delivery detail, outbound detail, replay, project list) in `apps/api/plane/app/views/git_sync/log.py`, routed in `apps/api/plane/app/urls/git_sync.py` (contracts/rest-api.md "Sync log")
- [X] T138 [P] [US8] Implement `delete_git_sync_logs` in `apps/api/plane/bgtasks/cleanup_task.py` following the existing batching, and add its daily beat entry in `apps/api/plane/celery.py`
- [X] T139 [P] [US8] Add the log methods to `apps/web/services/git-sync.service.ts` and implement `apps/web/store/git-sync/log.store.ts`
- [X] T140 [US8] Build `apps/web/components/git-sync/log/` (filters, table, detail drawer with text-only JSON viewer or outbound call, *Replay*, reduced project table), create `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/log/page.tsx` registered in `apps/web/app/routes/core.ts`, and mount the reduced table on the project page from T069
- [X] T141 [US8] Add this story's `git_sync` strings to `packages/i18n/src/locales/en/integration.json` and, with the `translate` skill, to every other locale's `integration.json`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: The log is browsable by role, replay is idempotent, retention runs; T133–T134 pass

---

## Phase 11: User Story 9 - Legacy GitHub integration is migrated (Priority: P3)

**Goal**: A workspace admin's first visit carries every legacy repository/project association over to connections (needing re-authorization) and links, exactly once

**Independent Test**: quickstart.md §3 scenario 9 — on seeded legacy data the admin finds equivalent links and a connection needing re-authorization; a second visit changes nothing; the legacy page shows the banner

### Tests for User Story 9 ⚠️ write first, must fail

- [X] T142 [P] [US9] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_legacy_migration_app.py`: all associations carried over, second and concurrent runs change nothing, non-admin → `403` and nothing happens, `GET settings/` never migrates, migrated connections are `needs_reauth` with no credential copied, legacy rows untouched (FR-058, SC-008, R15)

### Implementation for User Story 9

- [X] T143 [US9] Implement the one-time migration in `apps/api/plane/utils/git_sync/legacy.py`: lock the setting row, return early when `GitSyncWorkspaceSetting.legacy_migrated_at` is set, create connections keyed by `GitConnection.legacy_workspace_integration_id` and links keyed by `GitRepositoryLink.legacy_repository_sync_id` (both defined in data-model.md), ensure bot project membership, set the marker (R15)
- [X] T144 [US9] Implement `POST legacy-migration/` and the `legacy {has_legacy_data, migrated_at}` block of `GET settings/` in `apps/api/plane/app/views/git_sync/settings.py`, routed in `apps/api/plane/app/urls/git_sync.py`
- [X] T145 [US9] Call the migration on load for workspace admins from `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx` (via `apps/web/services/git-sync.service.ts` and `apps/web/store/git-sync/connection.store.ts`) and prompt re-authorization for migrated connections
- [X] T146 [US9] Replace the legacy page body with the read-only banner linking to Git Sync in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`
- [X] T147 [US9] Add this story's `git_sync` strings to `packages/i18n/src/locales/en/integration.json` and, with the `translate` skill, to every other locale's `integration.json`; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All nine stories are functional; T142 passes

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Requirements that span stories, and the final gates

- [X] T148 [P] Implement `delete_orphan_git_activity` (Git activity not referenced by any work item, for repositories without links for 90 days) in `apps/api/plane/bgtasks/cleanup_task.py` with a beat entry in `apps/api/plane/celery.py`, and a unit test in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_cleanup.py` (spec "Assumptions", R16)
- [X] T149 [P] Add the aggregate Git Sync metrics of R20 to `apps/api/plane/license/bgtasks/telemetry_metrics.py` (FR-059), with no repository names, hosts or identifiers
- [X] T150 [P] Add `apps/api/plane/tests/contract/app/test_git_sync_secret_leak_app.py`: create connections with known token / key / secret values, call every Git Sync read endpoint and the sync log, capture worker log output, and assert none of the values appears (SC-006, FR-054)
- [X] T151 [P] Add `apps/api/plane/tests/contract/app/test_git_sync_isolation_app.py`: two workspaces, signed event and link request from B naming A's repository, connection and work-item ids — A's tables are unchanged and every response is `404`/`401` (SC-007, FR-025)
- [X] T152 Review every logger call in `apps/api/plane/utils/git_sync/` and `apps/api/plane/bgtasks/git_sync_task.py` so operational logs carry `connection_id`, `delivery_id` and an error class only (FR-054)
- [X] T153 Run `cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run` and the full backend suite `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`; fix failures
- [X] T154 Run `pnpm check` and `pnpm --filter=@plane/i18n sync:check`; fix failures, and confirm every new `.py` / `.ts` / `.tsx` file has the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`)
- [X] T155 Run the manual scenarios and spot checks of `specs/001-git-sync/quickstart.md` §2–§4 against a local stack and record any deviation as a follow-up task in `specs/001-git-sync/tasks.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–11)**: all depend on Foundational; see the story graph below
- **Polish (Phase 12)**: depends on the stories being delivered (T150 and T151 need US1–US3 and US8; T148 needs US3)

### User Story Dependencies

Git Sync is a pipeline, so the stories are not fully independent; each one is still testable on its own once the stories it builds on are in place.

```text
Foundational ─► US1 (connections) ─► US2 (links) ─► US3 (intake, references, panel) ─┬─► US4 (automation, bot) ─► US5 (summary comment)*
                     │                    │                                           ├─► US6 (create branch / draft PR)
                     │                    │                                           └─► US8 (sync log UI, replay)
                     ├─► US7 (personal connections; sharing also needs US2)
                     └────────────────────┴─► US9 (legacy migration)
```

- **US1 (P1)**: Foundational only
- **US2 (P1)**: US1
- **US3 (P1)**: US2
- **US4 (P2)**: US3
- **US5 (P2)**: US3. *Updating the comment on a state change made by automation needs US4; the story is otherwise testable with manual state changes
- **US6 (P3)**: US3 (panel) and US2 (links)
- **US7 (P3)**: US1; the sharing scenarios need US2, the attribution scenario needs US4
- **US8 (P3)**: US3 for deliveries; replay idempotency is strongest with US4
- **US9 (P3)**: US1 and US2; bot membership for migrated links uses US4's `bot.py` when present

### Within Each User Story

- Tests are written first and must fail
- Provider adapter methods and pure modules → services → serializers → views and URLs → Celery wiring → web service/store → components → page/route → i18n
- Tasks that edit `providers/github.py`, `providers/gitlab.py`, `services/*.py`, `git_sync_task.py`, `app/serializers/git_sync.py`, `app/urls/git_sync.py` and `git-sync.service.ts` in different stories must not run at the same time as each other

### Parallel Opportunities

- Setup: T003, T004, T005
- Foundational: T012 and T013 alongside the model tasks; tests T016–T020 together; T021–T024, T028, T030, T033, T035 together; the outbound client (T025 → T026 → T027) is sequential
- In every story the test tasks run together, and the GitHub and GitLab adapter tasks run together
- After US3: US4, US6 and US8 can be staffed in parallel, with the shared-file caution above; US7 can start after US1

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Contract tests in apps/api/plane/tests/contract/app/test_git_sync_connections_app.py"
Task: "Contract tests in apps/api/plane/tests/contract/app/test_git_sync_github_install_app.py"
Task: "Unit tests in apps/api/plane/tests/unit/git_sync/test_oauth_state.py"

# Then the independent modules, together:
Task: "Implement oauth_state.py in apps/api/plane/utils/git_sync/oauth_state.py"
Task: "Implement GitHub authentication and connection operations in apps/api/plane/utils/git_sync/providers/github.py"
Task: "Implement GitLab check / account / group hook in apps/api/plane/utils/git_sync/providers/gitlab.py"
```

## Parallel Example: User Story 3

```bash
Task: "Unit tests in apps/api/plane/tests/unit/git_sync/test_references.py"
Task: "Unit tests in apps/api/plane/tests/unit/git_sync/test_github_events.py and test_gitlab_events.py"
Task: "Contract tests in apps/api/plane/tests/contract/app/test_git_sync_webhook_app.py"

Task: "Implement references.py in apps/api/plane/utils/git_sync/references.py"
Task: "Implement parse_event for GitHub in apps/api/plane/utils/git_sync/providers/github.py"
Task: "Implement parse_event for GitLab in apps/api/plane/utils/git_sync/providers/gitlab.py"
```

## Parallel Example: User Story 4

```bash
Task: "Implement the bot in apps/api/plane/utils/git_sync/bot.py"
Task: "Reject bot owners in apps/api/plane/app/serializers/api.py"
Task: "get_repo_permission / get_account_attested_email in providers/github.py"
Task: "get_repo_permission / get_account_attested_email in providers/gitlab.py"
Task: "Add source argument to issue_activity() in apps/api/plane/bgtasks/issue_activities_task.py"
```

---

## Implementation Strategy

### MVP First

US1 alone gives a verified, listed connection, which is the smallest independently demonstrable slice:

1. Phase 1: Setup
2. Phase 2: Foundational (CRITICAL — blocks all stories)
3. Phase 3: User Story 1
4. **STOP and VALIDATE** with quickstart.md §3 scenarios 1–1d

The first slice that delivers the feature's core value to end users is **US1 + US2 + US3** (all P1): stop and validate again after Phase 5 with scenarios 2 and 3 before starting the P2 stories.

### Incremental Delivery

1. Setup + Foundational → instance admin can configure and switch Git Sync
2. US1 → connections (MVP)
3. US2 → links
4. US3 → Development panel (core value; candidate for the Cloud beta behind the flag)
5. US4 → automation, US5 → summary comment
6. US6, US7, US8, US9 in any order that respects the dependency graph
7. Polish → final gates

### Parallel Team Strategy

1. Whole team: Setup + Foundational (models by one person; outbound client by one person; instance settings and admin UI by a third)
2. Backend and frontend of US1 → US2 → US3 proceed as a pipeline, frontend one story behind backend
3. After US3: one developer each on US4 (+US5), US6, US8; US7 and US9 can start as soon as US1/US2 are merged

---

## Decisions made without a reviewer

Nobody was available while these tasks were generated. The following were decided here; review them before `/speckit-implement`.

| # | Decision | Reason |
|---|---|---|
| 1 | Test tasks are included and ordered before implementation in every phase. | The spec does not request TDD, but `AGENTS.md`, the plan's gates and quickstart.md §1 require tests for every area. |
| 2 | All twelve tables are created in Phase 2 rather than in the story that first uses them. | The plan and data-model.md call for one generated `db` migration (`0126_git_sync.py`); splitting it per story would multiply migrations and lockfile conflicts. |
| 3 | Stories are ordered as the plan's delivery slicing (US1 → US9) and are not fully independent. | The feature is a pipeline: links need connections, events need links. The dependency graph above states exactly what each story needs. |
| 4 | i18n tasks say "every other locale directory" instead of a number. | The plan says 23 locales; `packages/i18n/src/locales/` currently holds 22 directories. `sync:check` is the authority. |
| 5 | The workspace settings endpoint (`GET`/`PATCH settings/`) is built in US1; US4 and US5 add the behaviour behind its two fields. | The settings page belongs to US1, and this keeps US4 and US5 from both creating the same view. |
| 6 | Tests not named in quickstart.md were added: `test_secrets.py`, `test_flags.py`, `test_single_outbound_door.py`, `test_oauth_state.py`, `test_git_sync_instance_app.py`, `test_git_sync_settings_app.py`, `test_git_sync_actions_app.py`, `test_git_sync_process_delivery.py`, `test_git_sync_summary_comment.py`, `test_git_sync_cleanup.py`, `test_git_sync_secret_leak_app.py`, `test_git_sync_isolation_app.py`. | Each covers a requirement (FR-009, FR-015, FR-043, FR-048/049, FR-050, FR-055, SC-006, SC-007) or a contract statement that had no test location assigned. |
| 7 | The instance-admin page and the per-workspace switch are Foundational, not part of US1. | github.com connections, private hosts (SC-001) and the flag (FR-055) cannot be exercised without them. |
| 8 | US9 follows research R15 (every migrated connection starts in `needs_reauth`, no legacy credential copied) where it differs from the spec's US9 acceptance scenario 3. | plan.md lists this as decision 1 ⚑, still awaiting confirmation; the tasks implement the plan as written. |
| 9 | T001 creates a feature branch; no task commits or opens a PR. | plan.md "Delivery notes" asks for the branch before the first commit; committing stays with whoever runs the implementation. |

The three ⚑ items in plan.md "Decisions made without a reviewer" (R7, R8, R15) are implemented as planned by T126, T028–T032 and T143 and are still unconfirmed.

## Implementation decisions made without a reviewer

Nobody was available during `/speckit-implement`. The following were decided while implementing; review them before merge.

| # | Task(s) | Decision | Reason |
|---|---|---|---|
| I1 | T001 | Branch is `feat/git-sync-github-gitlab-integration`, without a work-item id. | No Plane work item exists for this feature; the `branch-name` format's id segment had nothing to hold. Rename before opening the PR if an id is assigned. |
| I2 | US1, US2, US8 views | App lists of connections, links and personal connections are plain arrays; the sync log and the public-API link list use the cursor paginator envelope. | Settings lists are small and the web stores consume arrays; the log is unbounded and `/api/v1/` lists are paginated everywhere else. |
| I3 | Phase 2, US1 | Three modules not named in plan.md were added: `plane/utils/git_sync/config.py`, `plane/utils/git_sync/errors.py`, `plane/app/views/git_sync/base.py`. | Shared instance-config access, the `{error, code}` error type and the common view base (flag permission, per-method throttles) would otherwise be duplicated in every service and view. |
| I4 | US1 connection views | `GET connections/<id>/` by a workspace admin on someone else's personal connection answers `404`. | FR-017: admins may remove but not read a personal connection; `404` gives no signal that it exists. |
| I5 | US4 automation | When the code host is unavailable during the write-access check, the delivery is retried (same row) instead of treating the author as having no access. | Failing closed permanently would silently drop a legitimate automation; failing open would break FR-037. |
| I6 | T011 | `GitOutboundCall.connection` is nullable. | *Test connection* and OAuth exchanges run before a connection row exists and must still be logged. |
| I7 | T011 | The two log tables are not soft-deleted (`GitLogModel`, plain managers). | R16 requires a hard delete after 30 days, payload included. |
| I8 | US1 connection service | Changing only `ca_bundle` does not require re-entering credentials. | FR-010 names base URL and https→http; a CA change cannot redirect a credential to another origin. |
| I9 | T129 | No call was added to `apps/api/plane/api/views/member.py`. | The public API has no endpoint that ends a workspace membership; its only removal is of a *project* member, which must not revoke a workspace-wide personal connection. Removal, leave and deactivation are hooked in T128 and T130. |
| I10 | T135 | A replayed delivery is stored with `delivery_id` `<original>#replay-<hex>`; `replay_of` still points at the original. | Sharing the id made the 30-day cleanup of the original violate the `(connection, delivery_id)` uniqueness of non-replay rows. |
| I11 | T012 | `IssueActivitySerializer.source_data` returns the Git Sync details when `source == "git_sync"`. | The app serializer already had a computed `source_data` (intake) that shadowed the new column; found by the local run of quickstart scenario 4 and covered by `test_git_sync_activity_source_app.py`. |
| I12 | T138, T148 | Retention is fixed in code (30 and 90 days), with no environment variable. | The spec states the periods as requirements, not as settings. |
| I13 | T155 | Scenarios were run against a local stack (API server, worker, Postgres, Redis, MQ from `docker-compose-test.yml`) with a stand-in self-managed GitLab on the private Docker network, driven over HTTP; not against github.com / a real GitLab, and not through the browser. | No code-host account, credentials or browser were available. See "T155 results" below and follow-up tasks T156–T157. |

### T155 results

Run over HTTP against the local stack: 102 of 102 checks passed, covering the flag (`404` when off), scenarios 1, 1b, 1c, 2, 3, 4, 5, 6, 7, 8, 9 and spot checks SC-002 (longest `processed_at − received_at` 0.31 s over 14 deliveries), SC-006 (no token, webhook secret, OAuth secret, user token or legacy credential in 115 captured API responses or in the worker and server logs) and SC-007.

Deviations:

- Scenario 1d (github.com App installation) could not be run; it is covered only by `test_git_sync_github_install_app.py` and the mocked-HTTP adapter tests.
- Every scenario used the API directly; no page of the web or admin app was opened in a browser. `pnpm check` and the `web` / `admin` builds pass.
- The stand-in host answers only the GitLab endpoints the adapter calls, so behaviour specific to a real GitLab or GitHub (rate limits, pagination headers, real payload variety) was not observed.

### Follow-up tasks

- [ ] T156 Run quickstart.md §3 scenarios 1, 1d and 3–7 against github.com (instance GitHub App) and a real GitLab, with real pushes, pull requests and redeliveries from the host
- [ ] T157 Walk through quickstart.md §3 in the browser (admin Git Sync page, workspace and project settings, Development panel, profile connections, sync log, legacy banner) and have a native speaker review the machine-translated `git_sync` strings, `ka-ge` first

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Verify tests fail before implementing
- Stop at any checkpoint to validate the story with its quickstart.md scenario
- `.specify/memory/constitution.md` is still the unfilled template; `AGENTS.md` rules are the gates (plan.md "Constitution Check")
- `apps/space` and `apps/live` are deliberately untouched (FR-032)
