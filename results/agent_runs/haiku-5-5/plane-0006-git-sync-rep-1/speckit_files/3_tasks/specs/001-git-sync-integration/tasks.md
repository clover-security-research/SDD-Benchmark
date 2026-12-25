# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync-integration/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for every feature, and plan.md names the test suites to build. Tests sit in each story phase and should be written before the implementation tasks that they cover. See Decision D-T1 at the end of this file.

**Organization**: Tasks are grouped by user story. Priorities come from spec.md: P1 = US1–US4, P2 = US5–US9, P3 = US10.

**Path notes**: Paths follow plan.md. Items marked *(addition)* are new files that plan.md does not list but that the design needs. Where a web file location is uncertain, the task says to verify it against the repository layout before creating the file.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US10). Only user story phases carry a story label.
- Every task names the exact file path(s) it touches.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Environment checks, package skeletons, and shared scaffolding

- [ ] T001 Verify the backend toolchain: run `cd apps/api && uv sync` and confirm the local uv version equals the `required-version` in `apps/api/pyproject.toml`
- [ ] T002 [P] Create package skeletons with COPYRIGHT headers: `apps/api/plane/git_sync/__init__.py`, `apps/api/plane/git_sync/providers/__init__.py`, `apps/api/plane/app/views/git_sync/__init__.py`, `apps/api/plane/tests/unit/git_sync/__init__.py`, `apps/api/plane/tests/contract/app/` and `apps/api/plane/tests/contract/api/` (add `__init__.py` only where the existing test tree uses them)
- [ ] T003 [P] Add Vitest to `apps/web`: add `vitest` to the catalog in `pnpm-workspace.yaml` at the version used by `packages/services`, reference it with `catalog:` in `apps/web/package.json`, add a `test` script, create `apps/web/vitest.config.ts` mirroring the config in `packages/services`, and add a smoke test at `apps/web/tests/git-sync/smoke.test.ts`. Verify with `pnpm turbo run test --filter=web`
- [ ] T004 [P] Create the shared DTO module `packages/types/src/git-sync.ts` (strict TypeScript, COPYRIGHT header) and export it from `packages/types/src/index.ts`
- [ ] T005 [P] Create the English source file `packages/i18n/src/locales/en/git-sync.json` with the page-title keys, mirror the same keys into every locale directory under `packages/i18n/src/locales/` using the translate skill, and verify with `pnpm --filter=@plane/i18n sync:check`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, feature gate, credential handling, provider-neutral utilities, inbound webhook ingestion, and the processing skeleton. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model (sequential: all models share one file)

- [ ] T006 Implement `GitSyncWorkspaceSettings` and `GitConnection` in `apps/api/plane/db/models/git_sync.py` (BaseModel; `db_table` = `git_sync_<snake_name>`). Fields, each per data-model.md: `GitSyncWorkspaceSettings.workspace`, `GitSyncWorkspaceSettings.enabled`, `GitSyncWorkspaceSettings.summary_comment_enabled`, `GitSyncWorkspaceSettings.bot_user`, `GitSyncWorkspaceSettings.legacy_migration_completed_at`; `GitConnection.workspace`, `GitConnection.scope`, `GitConnection.owner`, `GitConnection.provider`, `GitConnection.base_url`, `GitConnection.host_key`, `GitConnection.account_login`, `GitConnection.account_id`, `GitConnection.account_email`, `GitConnection.auth_kind`, `GitConnection.credentials`, `GitConnection.webhook_secret_hash`, `GitConnection.ca_bundle`, `GitConnection.webhook_address`, `GitConnection.status`, `GitConnection.last_synced_at`, `GitConnection.connected_by`, `GitConnection.deleted_at`. Include the partial unique constraints and the index listed under `GitConnection` in data-model.md (data-model.md)
- [ ] T007 Implement `GitRepository`, `GitRepositoryLink`, `GitBranch`, `GitPullRequest`, and `GitCommit` in `apps/api/plane/db/models/git_sync.py`. Fields, each per data-model.md: `GitRepository.host_key`, `GitRepository.provider`, `GitRepository.provider_repo_id`, `GitRepository.full_path`, `GitRepository.default_branch`, `GitRepository.web_url`, `GitRepository.visibility`, `GitRepository.last_synced_at`; `GitRepositoryLink.workspace`, `GitRepositoryLink.project`, `GitRepositoryLink.repository`, `GitRepositoryLink.connection`, `GitRepositoryLink.created_by`, `GitRepositoryLink.removed_at`, `GitRepositoryLink.deleted_at`; `GitBranch.repository`, `GitBranch.name`, `GitBranch.head_sha`, `GitBranch.web_url`, `GitBranch.ci_status`, `GitBranch.last_seen_at`; `GitPullRequest.repository`, `GitPullRequest.provider_number`, `GitPullRequest.title`, `GitPullRequest.description`, `GitPullRequest.author_login`, `GitPullRequest.author_email`, `GitPullRequest.state`, `GitPullRequest.is_draft`, `GitPullRequest.head_branch`, `GitPullRequest.base_branch`, `GitPullRequest.ci_status`, `GitPullRequest.web_url`, `GitPullRequest.merged_by_login`, `GitPullRequest.updated_at_provider`; `GitCommit.repository`, `GitCommit.sha`, `GitCommit.message`, `GitCommit.author_name`, `GitCommit.author_email`, `GitCommit.author_login`, `GitCommit.committed_at`, `GitCommit.web_url`, `GitCommit.on_default_branch`, `GitCommit.retained_until` (all data-model.md). Include the unique and partial unique constraints listed for these entities (data-model.md)
- [ ] T008 Implement `WorkItemReference`, `GitSyncProjectSettings`, `AutomationApplication`, and `SummaryCommentRecord` in `apps/api/plane/db/models/git_sync.py`. Fields, each per data-model.md: `WorkItemReference.workspace`, `WorkItemReference.issue`, `WorkItemReference.pull_request`, `WorkItemReference.branch`, `WorkItemReference.commit`, `WorkItemReference.source`, `WorkItemReference.is_closing`, `WorkItemReference.removed_at`, `WorkItemReference.created_at`; `GitSyncProjectSettings.project`, `GitSyncProjectSettings.map_branch_created`, `GitSyncProjectSettings.map_pr_opened`, `GitSyncProjectSettings.map_pr_ready_for_review`, `GitSyncProjectSettings.map_pr_merged`, `GitSyncProjectSettings.map_pr_closed_without_merge`, `GitSyncProjectSettings.hide_draft_prs`; `AutomationApplication.workspace`, `AutomationApplication.issue`, `AutomationApplication.source_key`, `AutomationApplication.event`, `AutomationApplication.from_state`, `AutomationApplication.to_state`, `AutomationApplication.actor`, `AutomationApplication.applied_at`; `SummaryCommentRecord.pull_request`, `SummaryCommentRecord.connection`, `SummaryCommentRecord.provider_comment_id`, `SummaryCommentRecord.fingerprint`, `SummaryCommentRecord.last_edited_at` (all data-model.md). Add the model-level validation that every mapped state in `GitSyncProjectSettings` belongs to the same project (`GitSyncProjectSettings.map_branch_created` through `GitSyncProjectSettings.map_pr_closed_without_merge`, data-model.md) and the partial unique indexes for `WorkItemReference` (data-model.md) and the unique constraint on `AutomationApplication` (data-model.md)
- [ ] T009 Implement `GitSyncDelivery`, `GitSyncLogEntry`, and `GitSyncLegacyMapping` in `apps/api/plane/db/models/git_sync.py`. Fields, each per data-model.md: `GitSyncDelivery.host_key`, `GitSyncDelivery.connection`, `GitSyncDelivery.provider`, `GitSyncDelivery.delivery_id`, `GitSyncDelivery.event_type`, `GitSyncDelivery.payload`, `GitSyncDelivery.status`, `GitSyncDelivery.error`, `GitSyncDelivery.received_at`, `GitSyncDelivery.processed_at`, `GitSyncDelivery.replay_of`; `GitSyncLogEntry.workspace`, `GitSyncLogEntry.project`, `GitSyncLogEntry.repository`, `GitSyncLogEntry.direction`, `GitSyncLogEntry.event_type`, `GitSyncLogEntry.delivery`, `GitSyncLogEntry.method`, `GitSyncLogEntry.url`, `GitSyncLogEntry.request_headers`, `GitSyncLogEntry.response_status`, `GitSyncLogEntry.response_headers`, `GitSyncLogEntry.response_body_excerpt`, `GitSyncLogEntry.duration_ms`, `GitSyncLogEntry.result`, `GitSyncLogEntry.error`, `GitSyncLogEntry.created_at`; `GitSyncLegacyMapping.legacy_model`, `GitSyncLegacyMapping.legacy_id`, `GitSyncLegacyMapping.new_model`, `GitSyncLegacyMapping.new_id`, `GitSyncLegacyMapping.migrated_at` (all data-model.md). Include the unique constraint on `GitSyncDelivery` (data-model.md), the status and received-at index (data-model.md), the log indexes (data-model.md), and the unique constraint on `GitSyncLegacyMapping` (data-model.md)
- [ ] T010 Export the new models from `apps/api/plane/db/models/__init__.py`
- [ ] T011 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n git_sync_models` (confirm the app label first; plan.md predicts a `0126_git_sync_*` file, so use the next free number). Commit the migration and the updated `apps/api/migrations_lockfile.txt`. Do not hand-edit the lockfile. Verify with `uv run python manage.py makemigrations --check --dry-run`

### Settings, gate, and shared utilities

- [ ] T012 [P] Add Git Sync settings in `apps/api/plane/settings/common.py` and the instance configuration variable `GIT_SYNC_ENABLED_BY_DEFAULT` in `apps/api/plane/utils/instance_config_variables/core.py`. The default is true for self-managed and false for Cloud beta, read with `get_configuration_value` (research R11, FR-046)
- [ ] T013 [P] Create `apps/api/plane/git_sync/credentials.py` (*addition*): wrap `encrypt_data` and `decrypt_data` from `apps/api/plane/license/utils/encryption.py`, provide a `credential_set` helper, and provide no function that returns secret values to a serializer or view. Test in `apps/api/plane/tests/unit/git_sync/test_credentials.py`
- [ ] T014 [P] Create `apps/api/plane/git_sync/exceptions.py` and `apps/api/plane/git_sync/providers/base.py`: the `GitProvider` protocol, normalized DTOs for repository, branch, pull request, commit, and check result, and the error categories `auth`, `sso_interstitial`, `proxy_error`, `wrong_path`, `tls`, `timeout`, and `unexpected`
- [ ] T015 [P] Create `apps/api/plane/git_sync/http.py`: a `requests.Session` factory with a per-connection CA bundle, explicit connect and read timeouts, redirects followed (FR-041), pagination capped at 5,000 items (FR-040), and retries for 5xx and network errors with exponential backoff. On 429 it honors `Retry-After` and `RateLimit-Reset` (FR-039). Test in `apps/api/plane/tests/unit/git_sync/test_http.py`
- [ ] T016 [P] Create `apps/api/plane/git_sync/ratelimit.py`: a Redis token bucket keyed by connection id, limited to 50 calls per second (FR-039, research D7). Test in `apps/api/plane/tests/unit/git_sync/test_ratelimit.py`
- [ ] T017 [P] Create `apps/api/plane/git_sync/redaction.py`: mask credential-bearing headers (Authorization, PRIVATE-TOKEN, X-GitLab-Token, Cookie, Set-Cookie), remove secret values from text, and truncate bodies to 2 KB (FR-043). Test in `apps/api/plane/tests/unit/git_sync/test_redaction.py`
- [ ] T018 [P] Create `apps/api/plane/git_sync/verification.py`: verify GitHub `X-Hub-Signature-256` as HMAC-SHA256 over the raw body, and GitLab `X-Gitlab-Token` with `hmac.compare_digest` (FR-006, research R3). Test in `apps/api/plane/tests/unit/git_sync/test_verification.py`
- [ ] T019 [P] Create `apps/api/plane/app/permissions/git_sync.py`: the feature-enabled check (`GitSyncWorkspaceSettings.enabled`), workspace admin, project admin, the rule that a workspace admin who is a project member may manage links (FR-015), owner-only access for personal connections, and a `get_or_create_workspace_settings` helper

### Inbound ingestion and processing skeleton

- [ ] T020 Create the inbound webhook views in `apps/api/plane/app/views/git_sync/webhook.py` per `contracts/inbound-provider-webhooks.md`: the shared GitHub App endpoint and the per-connection endpoint. Read the raw body and reject over 5 MB with 413. Return 404 for an unknown connection and 401 for a failed verification, with no storage in either case. Store a `GitSyncDelivery` (fields per data-model.md: `GitSyncDelivery.host_key`, `GitSyncDelivery.connection`, `GitSyncDelivery.provider`, `GitSyncDelivery.delivery_id`, `GitSyncDelivery.event_type`, `GitSyncDelivery.payload`, `GitSyncDelivery.status`, `GitSyncDelivery.received_at`). On a duplicate, return 200 with `duplicate`. Enqueue via `transaction.on_commit` and return 202. Use `csrf_exempt` and `AllowAny`, and never log headers
- [ ] T021 Create `apps/api/plane/app/urls/git_sync.py` with the webhook routes and the settings route, and include it from the app URL configuration in `apps/api/plane/app/urls/__init__.py`
- [ ] T022 Create the settings endpoint in `apps/api/plane/app/views/git_sync/settings.py`: GET and PATCH `git-sync/settings/`. `summary_comment_enabled` is writable by a workspace admin (FR-032). `enabled` is read-only to clients (contract `internal-app-api.md`). The settings row is created lazily
- [ ] T023 Create the processing skeleton in `apps/api/plane/bgtasks/git_sync_process_delivery.py`: load the delivery, move it through `pending` → `processing` → `processed` / `failed` / `skipped` (data-model.md state transitions), take a Redis lock keyed by repository and provider number, and add the retry sweep for stale `pending` deliveries (research R4)
- [ ] T024 Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_webhooks.py`: a bad signature returns 401 with nothing stored, an unknown connection returns 404, an oversize body returns 413, a valid delivery returns 202, and a repeat delivery returns 200 `duplicate`

### Frontend foundation

- [ ] T025 Create the typed service base `apps/web/services/git-sync/git-sync.service.ts` extending `APIService`, and the MobX root store `apps/web/store/git-sync/git-sync-root.store.ts`. Register the root store in `apps/web/store/root.store.ts`. Load the workspace settings from `git-sync/settings/`, typed with DTOs from `@plane/types`

**Checkpoint**: The foundation is ready. Models, migration, gate, utilities, ingestion, and the processing skeleton exist. User story work can begin.

---

## Phase 3: User Story 1 - Workspace admin connects a Git host, including a self-managed one on a private network (Priority: P1) 🎯 MVP

**Goal**: A workspace admin adds a GitHub or GitLab connection (hosted or self-managed), tests it with per-check diagnostics, saves it, and sees the webhook address and secret once. Credentials are never shown again (FR-001 to FR-010).

**Independent Test**: As a workspace admin, add a self-managed GitLab connection to an internal address reachable only from the company network. Run the test, save, and confirm the connection is active and the webhook address and secret are displayed once.

### Tests for User Story 1

> Write these before the implementation tasks below and confirm they fail first.

- [ ] T026 [P] [US1] Unit tests in `apps/api/plane/tests/unit/git_sync/test_providers_github.py`: each test check and its error classification (401/403 → `auth`, sign-in HTML → `sso_interstitial`, 502/503/504 or proxy-branded HTML → `proxy_error`, 404 on the API base → `wrong_path`), using recorded fixtures
- [ ] T027 [P] [US1] Unit tests in `apps/api/plane/tests/unit/git_sync/test_providers_gitlab.py`: the same classification cases for GitLab
- [ ] T028 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_connections.py`: create, test (each check returns HTTP status, elapsed ms, and a body excerpt ≤ 2 KB), no credential in any response (`credential_set` only), the webhook secret returned once and then gone, regeneration, and a non-admin refused

### Implementation for User Story 1

- [ ] T029 [P] [US1] Create the GitHub adapter `apps/api/plane/git_sync/providers/github.py`: identity or app info check, repository first-page check, webhook capability check, and webhook registration. Support both github.com and GHES through `base_url` (`GitConnection.base_url`, data-model.md). Route all calls through `http.py` and `redaction.py`
- [ ] T030 [P] [US1] Create the GitLab adapter `apps/api/plane/git_sync/providers/gitlab.py`: current-user check, projects first-page check, hook capability check, and webhook registration with the `X-Gitlab-Token` secret. Support gitlab.com and self-managed through `base_url` (`GitConnection.base_url`, data-model.md)
- [ ] T031 [US1] Create the connection service `apps/api/plane/git_sync/connection_service.py` (*addition*). It runs the test checks and classifies results. It creates a connection with encrypted credentials and CA bundle (`GitConnection.credentials`, `GitConnection.ca_bundle`, data-model.md), normalizes `GitConnection.host_key` from `GitConnection.base_url`, and sets `GitConnection.scope` to workspace. It ensures the Git Sync bot user exists per workspace and stores it on `GitSyncWorkspaceSettings.bot_user` (FR-024, research D12). It generates the webhook secret, shown once, and handles regeneration (`GitConnection.webhook_secret_hash`, data-model.md). Depends on T029 and T030
- [ ] T032 [US1] Create the connection serializers in `apps/api/plane/app/serializers/git_sync.py` (*addition*). Expose provider, base URL, account login, status, connected-by, and `credential_set`. Mark credentials and CA bundle as write-only. Never output a secret
- [ ] T033 [US1] Create `apps/api/plane/app/views/git_sync/connection.py` and register the routes in `apps/api/plane/app/urls/git_sync.py`. Endpoints: GET `connections/`; POST `connections/test/` (runs checks, saves nothing); POST `connections/`; PATCH `connections/<id>/` (non-secret fields, plus credentials as a write-only replacement); POST `connections/<id>/regenerate-webhook-secret/`; POST `connections/<id>/test/`; DELETE `connections/<id>/` (soft delete; the link refusal is added in T050). Workspace admin only for now (contract `internal-app-api.md`)
- [ ] T034 [US1] Create `apps/api/plane/bgtasks/git_sync_webhook_registration.py`: after a save, register the webhook on the provider when the token permits (FR-007). Otherwise the connection response carries the address and secret for manual setup, and `auto_registered` is set accordingly. Depends on T031
- [ ] T035 [US1] Extend `apps/web/services/git-sync/connection.service.ts` with list, test, create, update, regenerate, re-test, and delete calls, typed with `packages/types/src/git-sync.ts`
- [ ] T036 [P] [US1] Create the MobX store `apps/web/store/git-sync/connections.store.ts` and register it in `apps/web/store/git-sync/git-sync-root.store.ts`
- [ ] T037 [P] [US1] Create `apps/web/components/git-sync/connection-form.tsx`: provider choice, base address exactly as entered (no normalization in the UI, FR-002), token or app credentials, and an optional CA bundle upload. Use `@makeplane/propel` primitives
- [ ] T038 [P] [US1] Create `apps/web/components/git-sync/test-connection-panel.tsx` and the pure helper `apps/web/components/git-sync/test-connection-format.ts`. The panel shows one row per check with HTTP status, elapsed time, the body excerpt (≤ 2 KB), and the category label
- [ ] T039 [P] [US1] Create `apps/web/components/git-sync/connection-card.tsx` and `apps/web/components/git-sync/webhook-secret-dialog.tsx`. The card shows provider, account login, base address, connected-by, status, and the "credential set" state with a replace action. The dialog shows the secret once, with a warning that it cannot be viewed again
- [ ] T040 [US1] Create the workspace settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx`, composing the components above. Add a Git Sync entry to the workspace settings navigation (locate the existing navigation config first)
- [ ] T041 [P] [US1] Add the US1 strings to `packages/i18n/src/locales/en/git-sync.json` and mirror them to every locale (translate skill)
- [ ] T042 [P] [US1] Vitest tests in `apps/web/tests/git-sync/test-connection-format.test.ts` for the category labels and the per-check row formatting from `apps/web/components/git-sync/test-connection-format.ts`

**Checkpoint**: User Story 1 works on its own. An admin can add, test, save, and replace a connection with no credential ever displayed.

---

## Phase 4: User Story 2 - Project admin links repositories to a project (Priority: P1)

**Goal**: A project admin picks a connection (workspace or personal), searches its repositories, and links one or more of them to the project. One repository can serve several projects. Removing a link stops new activity but keeps history (FR-011 to FR-015).

**Independent Test**: Link one repository to two projects through one connection. Confirm both list it. Unlink it from one and confirm that project stops receiving new activity while existing history stays.

### Tests for User Story 2

- [ ] T043 [P] [US2] Unit tests in `apps/api/plane/tests/unit/git_sync/test_links.py`: a repository is stored once per host (`GitRepository.host_key`, `GitRepository.provider_repo_id`, data-model.md; FR-012), a link is reactivated after removal, and removal keeps the history rows
- [ ] T044 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_links.py`: search repositories through a connection, link one repository to two projects, refuse a non-admin member with 403 (FR-015), DELETE sets `removed_at` (`GitRepositoryLink.removed_at`, data-model.md), `include_removed` works, and deleting a connection with active links is refused unless `force=true`

### Implementation for User Story 2

- [ ] T045 [P] [US2] Add `list_repositories(search, page)` to `apps/api/plane/git_sync/providers/github.py` (installation or user repositories, paginated up to 5,000 items, FR-040) and to `apps/api/plane/git_sync/providers/gitlab.py` (projects with search and membership)
- [ ] T046 [US2] Create the link service `apps/api/plane/git_sync/links.py` (*addition*). It upserts `GitRepository` by host and provider repository id, creates or reactivates `GitRepositoryLink` (recording `GitRepositoryLink.connection` and `GitRepositoryLink.created_by`, data-model.md), and soft-removes a link by setting `GitRepositoryLink.removed_at`. On a project's first link it creates `GitSyncProjectSettings`, and it adds the Git Sync bot as a project admin (FR-024, research D12)
- [ ] T047 [US2] Add the repository and link serializers to `apps/api/plane/app/serializers/git_sync.py`. A link shows the connection owner (US7 AS2). Include `GitRepositoryLink.removed_at` (data-model.md)
- [ ] T048 [US2] Create `apps/api/plane/app/views/git_sync/repository.py`: GET `projects/<project_id>/git-sync/connections/<connection_id>/repositories/?search=`. The response includes the connection owner
- [ ] T049 [US2] Create `apps/api/plane/app/views/git_sync/link.py`: GET `projects/<project_id>/git-sync/links/` (with `include_removed`), POST `projects/<project_id>/git-sync/links/` (body `{connection_id, repository_ref}`; creates or reactivates), and DELETE `projects/<project_id>/git-sync/links/<link_id>/`. Use the project-admin permission from T019 and register the routes in `apps/api/plane/app/urls/git_sync.py`
- [ ] T050 [US2] Update `apps/api/plane/app/views/git_sync/connection.py`: refuse a connection delete while active links exist unless `force=true`. With `force`, soft-delete the connection, keep its links, and flag them so they stop producing activity (decision D-T5)
- [ ] T051 [P] [US2] Create `apps/web/components/git-sync/repo-picker.tsx` (connection select showing the owner, debounced search, link action) and the pure helper `apps/web/components/git-sync/repo-picker-utils.ts`
- [ ] T052 [P] [US2] Create `apps/web/components/git-sync/link-table.tsx`: active links, the connection used, and a remove action. Read-only for non-admins
- [ ] T053 [US2] Create the project settings page `apps/web/app/(all)/[workspaceSlug]/(projects)/[projectId]/settings/git-sync/page.tsx` with a project settings navigation entry. Gate editing to project admins
- [ ] T054 [US2] Create `apps/web/services/git-sync/link.service.ts` and `apps/web/store/git-sync/links.store.ts`, and register the store in `apps/web/store/git-sync/git-sync-root.store.ts`
- [ ] T055 [P] [US2] Vitest tests in `apps/web/tests/git-sync/repo-picker.test.ts` for the helpers in `apps/web/components/git-sync/repo-picker-utils.ts` (search query normalization and owner label)
- [ ] T056 [P] [US2] Add the US2 strings to `packages/i18n/src/locales/en/git-sync.json` and mirror them to every locale

**Checkpoint**: User Stories 1 and 2 work on their own. Repositories can be linked and unlinked per project with history kept.

---

## Phase 5: User Story 3 - Work items show their branches, pull requests and commits (Priority: P1)

**Goal**: Identifiers in branch names, PR/MR titles and descriptions, and commit messages create references to work items across the whole workspace. Each item's Development panel lists its branches, PRs/MRs, and last 20 commits within 30 seconds (FR-016 to FR-020).

**Independent Test**: Push branch `web-123-something` in a linked repository. Open a PR whose description mentions `API-45`. Confirm both work items list the activity with correct details and links within 30 seconds.

### Tests for User Story 3

- [ ] T057 [P] [US3] Unit tests in `apps/api/plane/tests/unit/git_sync/test_references.py`: identifiers in branch names (hyphen form such as `web-123-fix-login`), titles, descriptions, and commit messages, matched case-insensitively. Identifiers inside fenced or inline code and inside URLs are ignored. Longer tokens do not match. Each reference carries its source
- [ ] T058 [P] [US3] Unit tests in `apps/api/plane/tests/unit/git_sync/test_resolution.py`: resolution spans the whole workspace (a PR in a WEB-linked repo resolves to API-45), archived and soft-deleted items are excluded, and an unmatched identifier creates nothing (US3 AS6)
- [ ] T059 [P] [US3] Add payload normalization tests to `apps/api/plane/tests/unit/git_sync/test_providers_github.py` and `apps/api/plane/tests/unit/git_sync/test_providers_gitlab.py` for pull_request and Merge Request Hook, push, create (branch), check_suite and check_run, and Pipeline Hook payloads
- [ ] T060 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_development.py`: the panel returns branches, PRs with their sources, and at most 20 commits. A user who cannot see the work item gets 404 (restricted-guest rule, FR-019)

### Implementation for User Story 3

- [ ] T061 [P] [US3] Create `apps/api/plane/git_sync/references.py`: identifier extraction (`(?<![A-Za-z0-9_/#.-])([A-Za-z][A-Za-z0-9]{0,11})-(\d+)(?![A-Za-z0-9_-])`, case-insensitive), stripping of fenced code, inline code, and URLs, and the source enum (branch_name, title, description, commit_message). Closing keywords are added in T076
- [ ] T062 [P] [US3] Create `apps/api/plane/git_sync/resolution.py`: resolve identifiers in batches. Match `Project.identifier` case-insensitively and `Issue.sequence_id`, within the workspace, excluding archived and soft-deleted items
- [ ] T063 [P] [US3] Add normalization of pull_request, push, and create events, plus check_suite and check_run, to `apps/api/plane/git_sync/providers/github.py` as base DTOs from `providers/base.py`
- [ ] T064 [P] [US3] Add normalization of Merge Request Hook, Push Hook, and Pipeline Hook payloads to `apps/api/plane/git_sync/providers/gitlab.py` as base DTOs from `providers/base.py`
- [ ] T065 [US3] Implement the event handlers in `apps/api/plane/bgtasks/git_sync_process_delivery.py`. Upsert `GitBranch`, `GitPullRequest` (ignore events older than `GitPullRequest.updated_at_provider`), and `GitCommit` on push (`GitCommit.retained_until` null while referenced). Write `WorkItemReference` rows per source, and set `WorkItemReference.removed_at` when a PR edit removes a reference (history kept). Events for a repository with no active link are skipped (decision D-T2). Depends on T061, T062, T063, T064
- [ ] T066 [US3] Create `apps/api/plane/git_sync/development.py` (*addition*): build the panel for a work item. It returns branches, pull requests with aggregated sources, and up to 20 commits. Sources whose `WorkItemReference.removed_at` is set are left out of the panel but kept as history
- [ ] T067 [US3] Create `apps/api/plane/app/views/git_sync/development.py`: GET `workspaces/<slug>/projects/<project_id>/work-items/<issue_id>/development/`, using the same `issue_hidden_from_guest` permission as the work-item endpoint (FR-019). Register the route in `apps/api/plane/app/urls/git_sync.py`
- [ ] T068 [P] [US3] Create `apps/web/services/git-sync/development.service.ts` and `apps/web/store/git-sync/development.store.ts`, and register the store in `apps/web/store/git-sync/git-sync-root.store.ts`
- [ ] T069 [US3] Create `apps/web/components/git-sync/development-panel.tsx` and the pure helper `apps/web/components/git-sync/development-format.ts`. The panel lists branches, PRs (title, author, state, draft marker, CI status, sources), and the last 20 commits, each linking out. Mount it in the work item detail sidebar (locate the existing sidebar first)
- [ ] T070 [P] [US3] Add the development panel strings to `packages/i18n/src/locales/en/git-sync.json` and mirror them to every locale
- [ ] T071 [P] [US3] Vitest tests in `apps/web/tests/git-sync/development-panel.test.ts` for `apps/web/components/git-sync/development-format.ts` (source label formatting and the 20-commit cap)

**Checkpoint**: User Stories 1–3 work on their own. Work items show linked activity across the workspace.

---

## Phase 6: User Story 4 - Work items move through states automatically, credited to the right person (Priority: P1)

**Goal**: A project admin maps PR events to states. Closing keywords move items to the project's merged state. Each change is attributed to the right person (FR-021 to FR-027). Automation never moves an item out of a completed-group state, and redelivery causes no duplicate change.

**Independent Test**: Map "pull request opened" to In Review and "pull request merged" to Done. Open a PR with `Closes WEB-123`, then merge it. Confirm WEB-123 moves to In Review on open and to Done on merge, and the activity names the right actor.

### Tests for User Story 4

- [ ] T072 [P] [US4] Unit tests in `apps/api/plane/tests/unit/git_sync/test_attribution.py`: the FR-023 order (personal connection account match, then a single email match on the commit email or the public email, then the bot). An ambiguous email match falls through to the bot (decision: spec Assumptions "Identity matching by email")
- [ ] T073 [P] [US4] Unit tests in `apps/api/plane/tests/unit/git_sync/test_automation.py`: each mapped event applies its state; an unmapped event creates references only; a completed-group item never moves (FR-025); a target equal to the current state is a no-op; redelivery makes no second change (FR-026); a closed-without-merge event applies only when mapped (Q1); a closing-keyword merge targets the merged state
- [ ] T074 [P] [US4] Add closing-keyword cases to `apps/api/plane/tests/unit/git_sync/test_references.py`: the close, fix, and resolve variants followed by an identifier set `WorkItemReference.is_closing` (FR-022). A keyword in a code block does not count
- [ ] T075 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_automation_settings.py`: GET and PATCH settings, a state from another project is rejected with 400, a non-admin gets 403, and `hide_draft_prs` persists

### Implementation for User Story 4

- [ ] T076 [US4] Add closing-keyword parsing to `apps/api/plane/git_sync/references.py` and set `WorkItemReference.is_closing` (FR-022, data-model.md)
- [ ] T077 [P] [US4] Create `apps/api/plane/git_sync/attribution.py`: the FR-023 resolution order. It considers only `GitConnection` rows with scope personal and status connected for step 1, matches a single `WorkspaceMember` for step 2, and otherwise returns the Git Sync bot (`GitSyncWorkspaceSettings.bot_user`, data-model.md)
- [ ] T078 [US4] Create `apps/api/plane/git_sync/automation.py`: select the target state per the data-model.md state transitions. Apply the completed-group guard, the same-state guard, and the `AutomationApplication` idempotency check on `AutomationApplication.issue`, `AutomationApplication.source_key`, and `AutomationApplication.event`. Set `AutomationApplication.actor` from attribution, record `AutomationApplication.from_state` and `AutomationApplication.to_state`, and write the activity with the Git Sync origin marker (FR-027). Depends on T077
- [ ] T079 [US4] Add the Git Sync origin marker to the issue activity record. First check whether `IssueActivity` already has an origin or source field (see `apps/api/plane/db/models/issue.py` and `apps/api/plane/bgtasks/issue_activities_task.py`). If it does not, add the field and generate a new migration with `makemigrations`, updating the lockfile (never by hand)
- [ ] T080 [US4] Wire automation into `apps/api/plane/bgtasks/git_sync_process_delivery.py`: PR opened, ready for review, merged, closed without merge, branch created, and push on the default branch for closing keywords. The merged target is `GitSyncProjectSettings.map_pr_merged` when set, otherwise the project's first completed-group state (data-model.md, assumption "Trigger for state automation"). Depends on T078
- [ ] T081 [US4] Create `apps/api/plane/app/views/git_sync/automation.py`: GET and PATCH `projects/<project_id>/git-sync/settings/`. Each mapping is optional, every state must belong to the project, and `hide_draft_prs` is supported (Q2). Project admins only. Register the route in `apps/api/plane/app/urls/git_sync.py`
- [ ] T082 [P] [US4] Create `apps/web/components/git-sync/mapping-form.tsx`: the five PR event mappings, each optional, with state pickers limited to the project's states, plus a hide-drafts switch. Embed it in the project Git Sync page (T053)
- [ ] T083 [P] [US4] Create `apps/web/services/git-sync/automation.service.ts` and `apps/web/store/git-sync/automation.store.ts`, and register the store in `apps/web/store/git-sync/git-sync-root.store.ts`
- [ ] T084 [P] [US4] Create the pure validation helper `apps/web/components/git-sync/mapping-validation.ts` and its Vitest tests in `apps/web/tests/git-sync/mapping-form.test.ts`
- [ ] T085 [P] [US4] Add the automation strings to `packages/i18n/src/locales/en/git-sync.json` and mirror them to every locale

**Checkpoint**: User Stories 1–4 work on their own. Core P1 scope is complete: connections, links, the panel, and attributed state automation.

---

## Phase 7: User Story 5 - Reviewers see the referenced work items on the pull request (Priority: P2)

**Goal**: Each PR/MR that references items gets exactly one summary comment, edited in place and batched to at most one edit per 5 seconds. The comment can be turned off per workspace (FR-028 to FR-033).

**Independent Test**: Open a PR referencing two items. Confirm one summary comment lists both. Change one item's state in Plane and confirm the comment updates in place with no second comment.

### Tests for User Story 5

- [ ] T086 [P] [US5] Unit tests in `apps/api/plane/tests/unit/git_sync/test_summary.py`: each item renders identifier, title, state, priority, assignees, and link. The list collapses above 10 items. The fingerprint is stable and changes when the content changes
- [ ] T087 [P] [US5] Unit tests in `apps/api/plane/tests/unit/git_sync/test_summary_comment_task.py`: one comment is created and then edited in place; an unchanged fingerprint makes no call (`SummaryCommentRecord.fingerprint`, data-model.md); edits inside the 5-second window coalesce; a disabled workspace makes no call; removed references update the note and do not duplicate the comment

### Implementation for User Story 5

- [ ] T088 [P] [US5] Create `apps/api/plane/git_sync/summary.py`: render the summary body (collapsed `<details>` above 10 items) and compute its SHA-256 fingerprint
- [ ] T089 [P] [US5] Add create and edit PR comment methods to `apps/api/plane/git_sync/providers/github.py` (issue comments POST and PATCH) and to `apps/api/plane/git_sync/providers/gitlab.py` (merge request notes POST and PUT)
- [ ] T090 [US5] Create `apps/api/plane/bgtasks/git_sync_summary_comment.py`: a Redis debounce key per PR with a 5-second countdown (FR-030, research D8). Load `SummaryCommentRecord` by `SummaryCommentRecord.pull_request`, then create or edit through the link's connection (`SummaryCommentRecord.connection`, FR-031). Respect `GitSyncWorkspaceSettings.summary_comment_enabled` (FR-032). Update `SummaryCommentRecord.fingerprint` and `SummaryCommentRecord.last_edited_at`. Depends on T088 and T089
- [ ] T091 [US5] Enqueue summary refreshes from `apps/api/plane/bgtasks/git_sync_process_delivery.py` on a PR title or description change, and from the issue state-change path (locate it first, for example `apps/api/plane/bgtasks/issue_activities_task.py`), for every PR that references the changed item (FR-030). Depends on T090
- [ ] T092 [P] [US5] Create `apps/web/components/git-sync/summary-comment-setting.tsx`, a toggle on the workspace Git Sync page that calls PATCH `git-sync/settings/`. Add its strings to `packages/i18n/src/locales/en/git-sync.json` and mirror them to every locale

**Checkpoint**: User Story 5 works on its own. Reviewers see one live, in-place summary per PR.

---

## Phase 8: User Story 6 - Create a branch or a draft pull request from a work item (Priority: P2)

**Goal**: A member who can edit a work item creates `<identifier>-<slug>` from a linked repository's default branch, then opens a draft PR from it. Both use the linking connection. Provider failures are reported and never recorded as success (FR-034 to FR-036).

**Independent Test**: On WEB-123 titled "Fix login redirect", click "Create branch", then "Open draft PR". Confirm the branch name, the draft PR with the identifier in its title, and both appear in the Development panel.

### Tests for User Story 6

- [ ] T093 [P] [US6] Unit tests in `apps/api/plane/tests/unit/git_sync/test_branch_naming.py`: `<identifier>-<slug>` is lowercase and hyphen-joined, with punctuation removed. "Fix login redirect" on WEB-123 gives `web-123-fix-login-redirect`
- [ ] T094 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_actions.py`: a view-only user gets 403 (US6 AS3), an existing branch gives 409 with `reason=branch_exists` and no duplicate, and a provider rejection gives 502 with a reason and no success record (FR-036)

### Implementation for User Story 6

- [ ] T095 [P] [US6] Create `apps/api/plane/git_sync/branch_naming.py` (*addition*) with the slug function and the branch-name builder
- [ ] T096 [P] [US6] Add branch and draft-PR actions to `apps/api/plane/git_sync/providers/github.py`: read the default branch head SHA, create the ref, check whether the branch exists, and open a draft PR
- [ ] T097 [P] [US6] Add branch and draft-MR actions to `apps/api/plane/git_sync/providers/gitlab.py`: create the branch and open a draft MR (draft flag, with a `Draft:` title prefix as fallback)
- [ ] T098 [US6] Create `apps/api/plane/bgtasks/git_sync_actions.py`: create the branch and draft PR through the link's connection (FR-036). Record `GitBranch`, `GitPullRequest`, and `WorkItemReference` (source `branch_name` or `title`) only after the provider confirms success. Depends on T095, T096, T097
- [ ] T099 [US6] Create `apps/api/plane/app/views/git_sync/actions.py`: POST `.../work-items/<issue_id>/git-sync/branches/` and POST `.../work-items/<issue_id>/git-sync/draft-pull-requests/`. Require edit permission on the work item, return 409 with `reason=branch_exists`, and return 502 with `reason` on provider failure. Register the routes in `apps/api/plane/app/urls/git_sync.py`. Depends on T098
- [ ] T100 [P] [US6] Create `apps/web/components/git-sync/development-actions.tsx` with the "Create branch" and "Open draft PR" buttons and their error reasons. Hide them for view-only users. Add the service methods to `apps/web/services/git-sync/development.service.ts`
- [ ] T101 [P] [US6] Create the pure helper `apps/web/components/git-sync/branch-name.ts` (mirrors the server rule) and its Vitest tests in `apps/web/tests/git-sync/branch-name-preview.test.ts`, using the same examples as T093

**Checkpoint**: User Story 6 works on its own. Branches and draft PRs start from the work item.

---

## Phase 9: User Story 7 - Members connect their own accounts (personal connections) (Priority: P2)

**Goal**: Any member connects their own GitHub or GitLab account from their profile. Personal connections appear in the link picker and attribute activity to the member. Only the owner can edit or remove one (FR-008).

**Independent Test**: As a member, connect a personal GitHub account. Confirm it is listed, a project admin can link a repository through it, and a PR from that account is attributed to the member.

### Tests for User Story 7

- [ ] T102 [P] [US7] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_personal_connections.py`: the OAuth start returns a URL with `state`. A callback with `access_denied` creates nothing (US7 AS3). PATCH and DELETE by a non-owner return 403, and by the owner succeed
- [ ] T103 [P] [US7] Unit tests in `apps/api/plane/tests/unit/git_sync/test_oauth_state.py`: state is single-use, expires, and is bound to the user and workspace

### Implementation for User Story 7

- [ ] T104 [P] [US7] Add OAuth helpers to `apps/api/plane/git_sync/providers/github.py`: the authorize URL, the code exchange, the encrypted refresh token (`GitConnection.credentials`, data-model.md), and the account identity lookup (`GitConnection.account_id`, `GitConnection.account_login`)
- [ ] T105 [P] [US7] Add OAuth helpers to `apps/api/plane/git_sync/providers/gitlab.py` with the same behavior
- [ ] T106 [US7] Create `apps/api/plane/git_sync/oauth_state.py` (*addition*): a signed, single-use `state` stored in Redis with a TTL, bound to the user and workspace
- [ ] T107 [US7] Create `apps/api/plane/app/views/git_sync/personal_connection.py`: POST `users/me/git-sync/connections/oauth/start/`, GET the callback (which creates `GitConnection` with `scope=personal` and `GitConnection.owner` set), GET `users/me/git-sync/connections/`, and PATCH and DELETE `users/me/git-sync/connections/<id>/` (owner only). Register the routes in `apps/api/plane/app/urls/git_sync.py`. Depends on T106, T104, T105
- [ ] T108 [US7] Disable personal connections when the owner leaves the workspace: hook into the existing workspace member removal path (locate it first). Set `GitConnection.status` to `disabled` and flag the links made through it, without deleting anything (spec assumption "Personal connection on departure")
- [ ] T109 [P] [US7] Create the profile Connections page at `apps/web/app/(all)/settings/profile/connections/page.tsx` (research R12; verify the location against the repository layout) and `apps/web/components/git-sync/personal-connection-card.tsx`. The Connect button starts the OAuth flow, and a cancelled sign-in shows a clear message
- [ ] T110 [US7] Extend `apps/web/services/git-sync/connection.service.ts` and `apps/web/store/git-sync/connections.store.ts` with personal-connection calls, shown as owned by the current user
- [ ] T111 [P] [US7] Add the personal connection strings to `packages/i18n/src/locales/en/git-sync.json` and mirror them to every locale

**Checkpoint**: User Story 7 works on its own. Members connect their own accounts and attribution follows them.

---

## Phase 10: User Story 8 - Admins see a sync log and can replay deliveries (Priority: P2)

**Goal**: Admins see every inbound delivery and outbound provider call, with redacted headers and excerpts. Project admins see their own project's entries only. Stored deliveries can be replayed, and the replay is logged (FR-042 to FR-045).

**Independent Test**: Trigger a push event and a failing outbound call. Confirm both appear in the log with the required fields, that no token value appears anywhere, and that replaying the push re-runs its processing.

### Tests for User Story 8

- [ ] T112 [P] [US8] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_log.py`: a workspace admin sees all entries, a project admin sees only entries for their project (US8 AS3), no credential appears in an entry, replay creates a `replayed` log entry and reprocesses the delivery, and the 30-day window applies (FR-045)
- [ ] T113 [P] [US8] Unit tests in `apps/api/plane/tests/unit/git_sync/test_outbound_logging.py`: the outbound logger records method, URL, redacted request headers, status, response headers, duration, and the body excerpt, and it records failed calls too

### Implementation for User Story 8

- [ ] T114 [US8] Add an outbound logging hook to `apps/api/plane/git_sync/http.py` that writes `GitSyncLogEntry` rows (direction outbound), with headers and body redacted through `apps/api/plane/git_sync/redaction.py` (FR-043)
- [ ] T115 [US8] Write inbound `GitSyncLogEntry` rows (direction inbound) in `apps/api/plane/bgtasks/git_sync_process_delivery.py`. Set `GitSyncLogEntry.project` from the matched links, and redact `GitSyncLogEntry.error`. Depends on T114
- [ ] T116 [US8] Create `apps/api/plane/app/views/git_sync/log.py`: GET `git-sync/log/` (filters `direction`, `result`, `project_id`, and cursor), GET `git-sync/log/<entry_id>/`, and POST `git-sync/deliveries/<delivery_id>/replay/`. A replay creates a new `GitSyncDelivery` with `GitSyncDelivery.replay_of` set and a derived `delivery_id` (decision D-T3), and records a `replayed` entry (FR-044). Register the routes in `apps/api/plane/app/urls/git_sync.py`
- [ ] T117 [P] [US8] Create `apps/web/components/git-sync/sync-log-table.tsx` with a detail view (redacted headers, excerpt ≤ 2 KB) and a Replay action for admins
- [ ] T118 [P] [US8] Create `apps/web/services/git-sync/log.service.ts` and `apps/web/store/git-sync/log.store.ts`, and register the store in `apps/web/store/git-sync/git-sync-root.store.ts`
- [ ] T119 [US8] Mount the log in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx` (T040) as a workspace-admin tab, and in `apps/web/app/(all)/[workspaceSlug]/(projects)/[projectId]/settings/git-sync/page.tsx` (T053) as a project-scoped tab
- [ ] T120 [P] [US8] Add the sync log strings to `packages/i18n/src/locales/en/git-sync.json` and mirror them to every locale

**Checkpoint**: User Story 8 works on its own. Admins can diagnose and replay integration traffic.

---

## Phase 11: User Story 9 - Existing GitHub integration users move over without losing data (Priority: P2)

**Goal**: Legacy GitHub mappings become Git Sync links the first time an admin opens Git Sync settings. The migration is resumable, creates no duplicates, and deletes no legacy rows. The legacy page turns read-only with a banner (FR-047, FR-048, SC-008).

**Independent Test**: In a workspace with legacy mappings, open Git Sync settings. Confirm the mappings appear as links, the connection is listed, and the legacy page shows the read-only banner.

### Tests for User Story 9

- [ ] T121 [P] [US9] Unit tests in `apps/api/plane/tests/unit/git_sync/test_legacy_migration.py`: each legacy mapping becomes one link; a rerun is idempotent; a run that fails partway resumes with no duplicates (`GitSyncLegacyMapping`, unique per legacy row, data-model.md); legacy rows are never deleted; `GitSyncWorkspaceSettings.legacy_migration_completed_at` is set
- [ ] T122 [P] [US9] Contract tests in `apps/api/plane/tests/contract/app/test_git_sync_migration.py`: POST `git-sync/migration/` returns `{status, migrated, skipped}` and is idempotent. The legacy GitHub integration endpoint returns `migrated_to_git_sync` and `git_sync_url`

### Implementation for User Story 9

- [ ] T123 [US9] Create `apps/api/plane/git_sync/legacy_migration.py`: copy `GithubRepository` and `GithubRepositorySync` rows into `GitRepository` and `GitRepositoryLink`, with a workspace connection built from the legacy `WorkspaceIntegration` token (`GitConnection.credentials`, data-model.md). Record `GitSyncLegacyMapping` for each row. Never delete a legacy row
- [ ] T124 [US9] Create the Celery task wrapper `apps/api/plane/bgtasks/git_sync_legacy_migration.py`. Trigger it from the first GET of the settings endpoint in `apps/api/plane/app/views/git_sync/settings.py` while `legacy_migration_completed_at` is null, and from POST `git-sync/migration/` (added to that view). Depends on T123
- [ ] T125 [US9] Add `migrated_to_git_sync` and `git_sync_url` to the existing GitHub integration view (locate it under `apps/api/plane/app/views/integration/`)
- [ ] T126 [US9] Make the legacy integrations page read-only with a banner linking to Git Sync: edit `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx` and the GitHub integration components under `apps/web/components/integration/github/`
- [ ] T127 [P] [US9] Add the migration banner strings to `packages/i18n/src/locales/en/git-sync.json` and mirror them to every locale

**Checkpoint**: User Story 9 works on its own. Legacy workspaces move over without data loss.

---

## Phase 12: User Story 10 - Read-only API access and infrastructure-as-code links (Priority: P3)

**Goal**: Integrators using an API key read a work item's development information and list or create repository links for a project. No credential is ever returned (FR-049, FR-050).

**Independent Test**: With an API key that has project access, read a work item's development information and create a link. Confirm the link appears in the UI and no credential is returned.

### Tests for User Story 10

- [ ] T128 [P] [US10] Contract tests in `apps/api/plane/tests/contract/api/test_git_sync_public_api.py`: the development read returns no credential field, a member can list links, creating a link without edit access returns 403 (US10 AS3), a missing API key returns 401, and an invisible item returns 404

### Implementation for User Story 10

- [ ] T129 [P] [US10] Create `apps/api/plane/api/serializers/git_sync.py` (*addition*): public shapes of the development panel and links, with internal-only fields and all credential fields excluded
- [ ] T130 [US10] Create `apps/api/plane/api/views/git_sync.py` (development read, links list and create, using `APIToken` auth and the existing project permissions) and `apps/api/plane/api/urls/git_sync.py`. Include the routes from the API URL configuration. Depends on T129
- [ ] T131 [US10] Record an API-created link in the sync log (US10 AS2) as a `GitSyncLogEntry` with `event_type` `api:link_created` and `result` `ok` (decision D-T4), written from `apps/api/plane/api/views/git_sync.py` through the log helper in `apps/api/plane/git_sync/http.py`. Depends on T130

**Checkpoint**: User Story 10 works on its own. Links and development info are available as code.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Retention, credential audits, error reporting, gates, and full validation

- [ ] T132 Create `apps/api/plane/bgtasks/git_sync_retention.py`: delete `GitSyncLogEntry` and `GitSyncDelivery` rows older than 30 days (FR-045). Delete unreferenced `GitCommit` rows whose `GitCommit.retained_until` has passed (90 days, Q4). Keep referenced commits. Register a daily entry in `CELERY_BEAT_SCHEDULE` in `apps/api/plane/settings/common.py`
- [ ] T133 [P] Unit tests in `apps/api/plane/tests/unit/git_sync/test_retention.py` for the 30-day, 90-day, and referenced-commit cases
- [ ] T134 [P] Credential audit in `apps/api/plane/tests/unit/git_sync/test_credential_audit.py` (SC-007): scan serializer output, log entries, and error strings for stored token, private key, and webhook secret values
- [ ] T135 Keep payloads out of external error reports (FR-043): configure the error-reporting path in `apps/api/plane/settings/common.py` (or its Sentry hook, located first) to drop Git Sync payloads, and make the Git Sync task error handlers log without payloads. Add a test in `apps/api/plane/tests/unit/git_sync/test_error_scrubbing.py`
- [ ] T136 Feature-gate audit (FR-046): every Git Sync endpoint and task checks `GitSyncWorkspaceSettings.enabled`. Add `apps/api/plane/tests/contract/app/test_git_sync_feature_gate.py`
- [ ] T137 [P] Verify COPYRIGHT headers on every new `.py`, `.ts`, and `.tsx` file (see `COPYRIGHT_CHECK.md`), then run `cd apps/api && uv run ruff check .`
- [ ] T138 [P] Run the web checks: `pnpm fix:format`, `pnpm check:lint`, `pnpm check:types`, `pnpm turbo run test --filter=web`, and `pnpm --filter=@plane/i18n sync:check --ci`
- [ ] T139 Run the backend suite in Docker: `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, and confirm `makemigrations --check --dry-run` is clean
- [ ] T140 Walk the automated and runnable manual checks in `quickstart.md` (S1–S10) against a local stack, and report which passed and which were not run
- [ ] T141 Run the performance checks in `quickstart.md`: a 50-branch burst against the 30-second p95 target (SC-002), and the 50-calls-per-second throttle on one connection (FR-039)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. Models (T006–T009) are sequential because they share one file. Migration (T011) follows them.
- **User Stories (Phase 3+)**: All depend on Foundational.
- **Polish (Final Phase)**: Depends on the user stories you intend to ship.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Needs US1 (a connection to link through).
- **US3 (P1)**: Needs US2 (linked repositories produce activity).
- **US4 (P1)**: Needs US3 (references must exist before they can drive state changes).
- **US5 (P2)**: Needs US3 and US4 (summary reads references and state changes).
- **US6 (P2)**: Needs US2 and US3 (branch and PR actions use a link and feed the panel).
- **US7 (P2)**: Needs US1 (personal connections are connections) and feeds US4 attribution.
- **US8 (P2)**: Needs US3 (logs inbound processing) and US1 (outbound calls).
- **US9 (P2)**: Needs US1 and US2 (migrated mappings become connections and links).
- **US10 (P3)**: Needs US2 and US3 (links and development info).

### Within Each User Story

- Tests come first and should fail before the implementation they cover.
- Models before services; services before views; views before web wiring.
- Web tasks depend on the backend endpoints they call.

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel.
- Foundational utilities T012–T019 touch different files and can run in parallel.
- Within a story, tests and files marked [P] can run in parallel.
- Once Foundational is done, user stories can run in parallel by different developers, subject to the dependencies above.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 (different files):
Task: "T026 Unit tests in apps/api/plane/tests/unit/git_sync/test_providers_github.py"
Task: "T027 Unit tests in apps/api/plane/tests/unit/git_sync/test_providers_gitlab.py"
Task: "T028 Contract tests in apps/api/plane/tests/contract/app/test_git_sync_connections.py"

# Adapters (different files):
Task: "T029 GitHub adapter in apps/api/plane/git_sync/providers/github.py"
Task: "T030 GitLab adapter in apps/api/plane/git_sync/providers/gitlab.py"

# Web components (different files):
Task: "T037 apps/web/components/git-sync/connection-form.tsx"
Task: "T038 apps/web/components/git-sync/test-connection-panel.tsx"
Task: "T039 apps/web/components/git-sync/connection-card.tsx"
```

---

## Implementation Strategy

### MVP First

The spec ranks US1 through US4 as P1, and they depend on each other in sequence. US1 on its own is not a useful increment. The smallest slice that shows value end to end is **US1 + US2 + US3**: connect a host, link a repository, and see branches and PRs in the Development panel. US4 follows immediately, since it is also P1.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks everything)
3. Complete Phase 3: US1 and validate its independent test
4. Complete Phases 4–5: US2 and US3, then validate the panel
5. Complete Phase 6: US4 (state automation and attribution)
6. Demo the P1 scope

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → connections (test and save, self-managed)
3. US2 + US3 → links and the Development panel (first visible value)
4. US4 → state automation
5. US5–US9 (P2), then US10 (P3)
6. Polish before release

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Each user story is independently completable and testable at its checkpoint
- Commit after each task or logical group. Commit migrations with `migrations_lockfile.txt`
- Stop at any checkpoint to validate that story on its own
- Avoid vague tasks and same-file conflicts within a parallel group

### Additions to plan.md layout

These new files are not in plan.md. They are needed by the design and are marked *(addition)* above:

- `apps/api/plane/git_sync/credentials.py` (T013)
- `apps/api/plane/git_sync/connection_service.py` (T031)
- `apps/api/plane/git_sync/links.py` (T046)
- `apps/api/plane/git_sync/development.py` (T066)
- `apps/api/plane/git_sync/oauth_state.py` (T106)
- `apps/api/plane/git_sync/branch_naming.py` (T095)
- `apps/api/plane/app/serializers/git_sync.py` (T032)
- `apps/api/plane/app/permissions/git_sync.py` (T019)
- `apps/api/plane/api/serializers/git_sync.py` (T129)

### Decisions Made Without a Human Reviewer

Nobody was available to answer questions while this task list was generated, so these choices were made and are recorded here for review:

- **D-T1 — Tests included.** AGENTS.md requires unit tests for every feature, and plan.md enumerates the suites. Tests are therefore included in each story phase. The spec does not request strict TDD ordering, so the write-first note is guidance, not a gate.
- **D-T2 — Events for unlinked repositories are skipped.** A provider event is processed only when its repository has at least one active link. Identifier resolution is still workspace-wide (FR-017), so an event in a WEB-linked repository can still reference API-45.
- **D-T3 — Replays get a derived delivery id.** `GitSyncDelivery` is unique on `(host_key, delivery_id)`, so a replay stores a new row with `replay_of` set and a `delivery_id` of `<original>:replay:<uuid>`. The original row is not modified.
- **D-T4 — API-created links are logged as entries.** The sync log schema has no API direction. An API-created link is recorded as an entry with `event_type` `api:link_created` and direction `inbound`. Revisit if the log gets an explicit `api` direction.
- **D-T5 — Forced connection deletion keeps links flagged.** With `force=true`, the connection is soft-deleted and its links are kept and flagged, not removed, so history is preserved (FR-014).
- **D-T6 — Development panel hides removed sources.** Sources whose `WorkItemReference.removed_at` is set are left out of the panel and kept as history, matching quickstart S3.4.
- **D-T7 — Paths verified at execution time.** Where plan.md's web paths may differ from the repository layout (the settings navigation, the work item sidebar, and the profile Connections page), the task says to locate the existing file first rather than guess.
