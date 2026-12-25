# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync/` (plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md)

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) requires `unit`, `contract` and `smoke` tests, and AGENTS.md requires unit tests for every feature. Tests for a story are written before that story's implementation and must fail first.

**Organization**: Tasks are grouped by user story (spec.md, priorities P1 then P2) so each story can be implemented, tested and delivered independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Paths are relative to the repository root. Backend work is in `apps/api/plane/`; frontend work is in `apps/web/`.
- Constrained fields cite `data-model.md` as `Entity.field`; the citing task is the one that implements the field.

## Path Conventions

- **Backend app package**: `apps/api/plane/git_sync/` (plan.md "Source Code")
- **Models**: `apps/api/plane/db/models/git_sync.py`, re-exported from `apps/api/plane/db/models/__init__.py`
- **Migrations**: `apps/api/plane/db/migrations/` (existing migration package for the models above)
- **Endpoints**: `apps/api/plane/app/views/git_sync/`, `apps/api/plane/api/views/git_sync.py`, URLs in `apps/api/plane/app/urls/git_sync.py` and `apps/api/plane/api/urls/git_sync.py`
- **Tests**: `apps/api/plane/tests/{unit,contract,smoke}/` and fixtures in `apps/api/plane/tests/fixtures/git_sync/`
- **Frontend**: `apps/web/services/git-sync/`, `apps/web/store/git-sync/`, `apps/web/components/git-sync/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and resolution of the open items that research.md left for this phase

- [X] T001 Resolve the open items in `specs/001-git-sync/research.md` ("Open items for the tasks phase"): record the exact work item Development panel mount component under `apps/web/components/issues/`, the profile Connections route, the work item detail component that will host the panel and activity, the legacy GitHub integration page path, and the existing work item view-permission helper in `apps/api/plane/app/permissions/`. Update research.md with the findings so later tasks cite real paths.
- [X] T002 Create the Django app package `apps/api/plane/git_sync/` with `__init__.py`, `apps.py` and `constants.py` (five PR event keys, closing keywords from FR-024, identifier regex from research R7); add the COPYRIGHT.txt header to each new `.py` file
- [X] T003 [P] Create the subpackages `apps/api/plane/git_sync/http/`, `apps/api/plane/git_sync/providers/` and `apps/api/plane/git_sync/services/` with `__init__.py` files
- [X] T004 [P] Confirm `requests`, `cryptography`, `redis`, `celery` and `django_celery_beat` are already declared in `apps/api/pyproject.toml`; add no dependency so `apps/api/uv.lock` does not change
- [X] T005 [P] Add instance configuration for the Plane GitHub App secret and the OAuth application credentials used for personal connections (FR-060) in `apps/api/plane/settings/common.py`; no setting may be required to add a self-managed connection
- [X] T006 [P] Create empty router modules `apps/api/plane/app/urls/git_sync.py` and `apps/api/plane/api/urls/git_sync.py` and register them in `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/api/urls/__init__.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, encryption, outbound client, sync log, verified webhook intake and shared permission and settings helpers that every user story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 [P] Create scrubbed recorded fixtures in `apps/api/plane/tests/fixtures/git_sync/`: GitHub `create`, `pull_request` (opened, ready_for_review, closed with merge), `push` on the default branch, `check_run`; GitLab `Push Hook`, `Merge Request Hook`, `Pipeline Hook`, `Project Hook`. No real tokens.
- [X] T008 Create `apps/api/plane/git_sync/crypto.py` with `GitSyncEncryptedField`, a wrapper over `encrypt_data` and `decrypt_data` in `apps/api/plane/license/utils/encryption.py`. Values are write-only and never serialized (data-model.md `GitSyncConnection.credential`, `GitSyncConnection.webhook_secret`, `GitSyncConnection.ca_bundle`; FR-007).
- [X] T009 [P] Create `apps/api/plane/tests/unit/git_sync/test_crypto.py`: round trip; stored value differs from plaintext; a null `ca_bundle` stays null
- [X] T010 Add the `GitSyncWorkspaceSettings` model to `apps/api/plane/db/models/git_sync.py` (data-model.md `GitSyncWorkspaceSettings.workspace` unique, `GitSyncWorkspaceSettings.is_enabled` default from instance configuration, `GitSyncWorkspaceSettings.summary_comment_enabled` default true, `GitSyncWorkspaceSettings.default_state_mappings` keyed by the five PR events)
- [X] T011 Add the `GitSyncConnection` model to `apps/api/plane/db/models/git_sync.py` with `provider`, `host_kind`, `base_url` (must parse as http or https with a host; blocked for 169.254.0.0/16; used exactly as entered), `owner` (set for personal connections, null for workspace connections), `provider_account_id`, `public_email` (nullable), `auth_type`, `status`, `created_by`, `account_login` and the encrypted `credential`, `webhook_secret` and `ca_bundle` fields from T008 (data-model.md `GitSyncConnection.provider`, `GitSyncConnection.host_kind`, `GitSyncConnection.base_url`, `GitSyncConnection.owner`, `GitSyncConnection.provider_account_id`, `GitSyncConnection.public_email`, `GitSyncConnection.auth_type`, `GitSyncConnection.status`, `GitSyncConnection.created_by`)
- [X] T012 Add the `GitSyncRepository` model to `apps/api/plane/db/models/git_sync.py` with `provider`, `host_key`, `provider_repo_id`, `visibility` and a unique constraint on `(provider, host_key, provider_repo_id)` (data-model.md `GitSyncRepository.provider`, `GitSyncRepository.host_key`, `GitSyncRepository.provider_repo_id`, `GitSyncRepository.visibility`)
- [X] T013 Add the `GitSyncRepositoryLink` model to `apps/api/plane/db/models/git_sync.py` with `project`, `repository`, `connection` (`PROTECT`), `status`, `state_mappings`, `hide_draft_pull_requests`, `created_by`, and a unique constraint on `(project, repository)` among non-deleted rows (data-model.md `GitSyncRepositoryLink.project`, `GitSyncRepositoryLink.repository`, `GitSyncRepositoryLink.connection`, `GitSyncRepositoryLink.status`, `GitSyncRepositoryLink.state_mappings`, `GitSyncRepositoryLink.hide_draft_pull_requests`, `GitSyncRepositoryLink.created_by`)
- [X] T014 Add the `GitSyncBranch`, `GitSyncPullRequest` and `GitSyncCommit` models to `apps/api/plane/db/models/git_sync.py`, each unique per `(repository, provider id)` (data-model.md `GitSyncPullRequest.state`, `GitSyncPullRequest.ci_status`, `GitSyncPullRequest.author`, `GitSyncCommit.author`, `GitSyncCommit.author_email`, `GitSyncBranch.actor`)
- [X] T015 Add the `GitSyncWorkItemReference` model to `apps/api/plane/db/models/git_sync.py` with a unique constraint on `(work_item, source_type, source_id, mentioned_in)` (data-model.md `GitSyncWorkItemReference.work_item`, `GitSyncWorkItemReference.source_type`, `GitSyncWorkItemReference.mentioned_in`, `GitSyncWorkItemReference.is_closing`)
- [X] T016 Add the `GitSyncPullRequestSummaryComment` model to `apps/api/plane/db/models/git_sync.py` (data-model.md `GitSyncPullRequestSummaryComment.pull_request` unique, `GitSyncPullRequestSummaryComment.connection`, `GitSyncPullRequestSummaryComment.body_hash`, `GitSyncPullRequestSummaryComment.last_edited_at`)
- [X] T017 Add the `GitSyncInboundDelivery` model to `apps/api/plane/db/models/git_sync.py` with a nullable `connection`, `provider_delivery_id`, `event_type`, `payload`, `result` enum and a unique constraint on `(connection, provider_delivery_id)` (data-model.md `GitSyncInboundDelivery.connection`, `GitSyncInboundDelivery.provider_delivery_id`, `GitSyncInboundDelivery.payload`, `GitSyncInboundDelivery.result`)
- [X] T018 Add the `GitSyncLogEntry` model to `apps/api/plane/db/models/git_sync.py` with `direction`, `created_at` as the retention key, and indexes on `(workspace, created_at)`, `(connection, created_at)` and `(project, created_at)` (data-model.md `GitSyncLogEntry.direction`, `GitSyncLogEntry.created_at`, `GitSyncLogEntry.request_headers`, `GitSyncLogEntry.response_headers`)
- [X] T019 Re-export all Git Sync models from `apps/api/plane/db/models/__init__.py` following the existing convention
- [X] T020 Generate the migration with `cd apps/api && uv run python manage.py makemigrations <db app label> -n git_sync_models`, then commit the new file in `apps/api/plane/db/migrations/` together with `apps/api/migrations_lockfile.txt`. Do not edit the lockfile by hand.
- [X] T021 [P] Create `apps/api/plane/tests/unit/git_sync/test_models.py`: `base_url` accepts http and https with IP, host name and port, and rejects 169.254.0.0/16 (`GitSyncConnection.base_url`); the personal and workspace `owner` rule (`GitSyncConnection.owner`); unique constraints; `PROTECT` on connection delete (`GitSyncRepositoryLink.connection`)
- [X] T022 [P] Create `apps/api/plane/git_sync/http/redaction.py`: remove Authorization, PRIVATE-TOKEN, X-Gitlab-Token, Cookie and Set-Cookie header values, and any occurrence of a stored credential or webhook secret in recorded URLs and bodies (FR-049; data-model.md `GitSyncLogEntry.request_headers`, `GitSyncLogEntry.response_headers`)
- [X] T023 [P] Create `apps/api/plane/tests/unit/git_sync/test_redaction.py` covering headers, URL query strings and bodies
- [X] T024 [P] Create `apps/api/plane/git_sync/http/ratelimit.py`: Redis token bucket keyed by connection id, 50 calls per second (FR-045; research R3)
- [X] T025 [P] Create `apps/api/plane/tests/unit/git_sync/test_ratelimit.py` with a fake Redis client: 50 calls allowed per second, the 51st waits, buckets are separate per connection
- [X] T026 Create the outbound client core in `apps/api/plane/git_sync/http/client.py`: use `base_url` exactly as entered (FR-002); optional per-connection CA bundle (FR-003); rate limiter from T024; retry on 429 and 5xx with `Retry-After` and exponential backoff (FR-045)
- [X] T027 Extend `apps/api/plane/git_sync/http/client.py` with redirect following (maximum 5, same-host rule from research R4) and pagination through `Link` or `X-Next-Page` until there is no next page or 5,000 items have been read (FR-046)
- [X] T028 Create `apps/api/plane/git_sync/services/sync_log.py` with `write_outbound` and `write_inbound` helpers, and wire `apps/api/plane/git_sync/http/client.py` to log every call: method, URL, redacted request headers, status, redacted response headers, duration and the first 2 KB of the body (FR-047; data-model.md `GitSyncLogEntry.response_excerpt`, `GitSyncLogEntry.duration_ms`)
- [X] T029 Define the provider protocol in `apps/api/plane/git_sync/providers/base.py`: verify webhook, parse event, test connection, list repositories, get default branch, create branch, create draft PR, create or edit comment
- [X] T030 [P] Create `apps/api/plane/git_sync/services/workspace_settings.py`: get or create the workspace row; `is_enabled` gate used by every Git Sync entry point; default from instance configuration, off on Cloud beta and on for self-managed (FR-059; data-model.md `GitSyncWorkspaceSettings.is_enabled`)
- [X] T031 [P] Create `apps/api/plane/git_sync/services/permissions.py`: workspace admin, project admin (role ADMIN in the project), connection owner, and a guest exclusion for every settings operation (FR-052, FR-053, FR-055)
- [X] T032 Create `get_or_create_bot_user(workspace)` in `apps/api/plane/git_sync/services/identity.py`, using the existing bot-user pattern of `WorkspaceIntegration.actor` with no `is_bot` flag (decision recorded in research R6; FR-032)
- [X] T033 Create `apps/api/plane/git_sync/webhooks.py` verification: GitHub HMAC-SHA256 over the raw body in constant time against `X-Hub-Signature-256`; GitLab `X-Gitlab-Token` compared in constant time to the connection secret; unknown or removed connection returns 404 or 401; a rejection writes only a `GitSyncLogEntry` with result `rejected`, and the body is generic (FR-041; contracts/inbound-webhooks.md "Verification")
- [X] T034 Extend `apps/api/plane/git_sync/webhooks.py`: store each verified event as `GitSyncInboundDelivery` keyed by `(connection, provider_delivery_id)`; a duplicate returns 200 `duplicate`; a body above 1 MB returns 413 and is logged as `rejected`; return 202 and enqueue `process_delivery`; CSRF and session auth exempt; rate limit per connection id (FR-042, FR-044; contracts/inbound-webhooks.md "Delivery identifiers", "Acknowledgment")
- [X] T035 Register the three inbound webhook routes in `apps/api/plane/app/urls/git_sync.py` without authentication: GitHub.com shared address, GitHub Enterprise Server per connection, GitLab per connection (FR-005; contracts/inbound-webhooks.md "Endpoints")
- [X] T036 Create `apps/api/plane/git_sync/tasks.py` with the `process_delivery(delivery_id)` Celery task: load the delivery, dispatch by event type, apply to every active link of the repository (FR-043), set `GitSyncInboundDelivery.result` to processed, ignored or failed, store the error without the payload (FR-049; data-model.md `GitSyncInboundDelivery.result`, `GitSyncInboundDelivery.error`, `GitSyncInboundDelivery.processed_at`). Events for a repository with no active link are `ignored` with reason `no_active_link`.
- [X] T037 Add `purge_git_sync_logs` to `apps/api/plane/git_sync/tasks.py`: delete `GitSyncLogEntry` and `GitSyncInboundDelivery` rows older than 30 days (FR-051; data-model.md `GitSyncLogEntry.created_at`) and commits older than 90 days for repositories with no remaining link (research R13); register the schedule in `apps/api/plane/settings/celery.py`
- [X] T038 [P] Create `apps/api/plane/tests/unit/git_sync/test_webhook_verification.py`: valid and invalid GitHub signatures, GitLab token match and mismatch, removed connection, duplicate delivery returns 200 with no second row, oversized body returns 413

**Checkpoint**: Foundation ready. Models, encryption, outbound client, sync log and verified intake exist. User story work can now begin.

---

## Phase 3: User Story 1 - Connect a code host and link repositories to a project (Priority: P1) 🎯 MVP

**Goal**: A workspace admin connects GitHub or GitLab, including private-network hosts, runs a connection test and saves it. A project admin links a repository and sets the PR state mappings.

**Independent Test**: Connect a self-managed GitLab instance reachable only on a private network, run the connection test, link one of its repositories to a project, and confirm the repository appears in that project's Git Sync settings with the chosen state mapping (spec.md US1).

### Tests for User Story 1

- [X] T039 [P] [US1] Contract test for `POST workspaces/{slug}/git-sync/connections/test/` in `apps/api/plane/tests/contract/app/test_git_sync_connection_test.py`: per-call status, elapsed time and 2 KB excerpt; classifications `ok`, `auth_failed`, `sign_in_page`, `proxy_error`, `unreachable`; nothing saved (contracts/app-api.md)
- [X] T040 [P] [US1] Unit test for response classification in `apps/api/plane/tests/unit/git_sync/test_connection_classification.py`: HTML sign-in page, proxy error page, 401 or 403, connection refused (User Story 1 scenario 2)
- [X] T041 [P] [US1] Contract test for connection create, patch and credential replacement in `apps/api/plane/tests/contract/app/test_git_sync_connections.py`: `webhook_secret` returned once; only `*_configured` booleans afterwards; `webhook_registration` reported (FR-005 to FR-007; data-model.md `GitSyncConnection.webhook_registration`)
- [X] T042 [P] [US1] Contract test for repository search and link endpoints in `apps/api/plane/tests/contract/app/test_git_sync_repository_links.py`: 5,000-item cap with `narrow_search`; non-admin gets 403; `state_not_in_project` returns 400; unlink keeps development entries; relink after `connection_removed` (FR-012 to FR-015; data-model.md `GitSyncRepositoryLink.state_mappings`)
- [X] T043 [P] [US1] Unit test for GitHub and GitLab repository listing in `apps/api/plane/tests/unit/git_sync/test_provider_repositories.py` using the fixtures from T007: the configured base URL is used unchanged (FR-002)
- [X] T044 [P] [US1] Unit test for connection lifecycle in `apps/api/plane/tests/unit/git_sync/test_connection_lifecycle.py`: 401 or 403 sets `GitSyncConnection.status` to `needs_reauthorization` (FR-011); removal sets dependent links to `connection_removed` and keeps the rows (FR-015)

### Implementation for User Story 1

- [X] T045 [US1] Implement the GitHub adapter in `apps/api/plane/git_sync/providers/github.py`: connection test calls, paginated repository listing, default branch lookup; supports github.com and GitHub Enterprise Server base URLs as entered (FR-001, FR-002)
- [X] T046 [P] [US1] Implement the GitLab adapter in `apps/api/plane/git_sync/providers/gitlab.py` with the same surface for gitlab.com and self-managed GitLab (FR-001, FR-002)
- [X] T047 [US1] Implement `create_connection` and `test_connection` in `apps/api/plane/git_sync/services/connections.py`: test without saving and classify (FR-004); save after confirmation; register the webhook on save when the credential allows it, otherwise return the address and secret for manual setup (FR-005, FR-006; data-model.md `GitSyncConnection.webhook_registration`, `GitSyncConnection.webhook_secret`)
- [X] T048 [US1] Extend `apps/api/plane/git_sync/services/connections.py`: update non-secret fields; replace credential and CA bundle separately; rotate webhook secret (returned once); set `needs_reauthorization` on 401 or 403; remove a connection and mark dependent links `connection_removed` (FR-007, FR-011, FR-015, FR-052; data-model.md `GitSyncConnection.status`)
- [X] T049 [US1] Implement `apps/api/plane/git_sync/services/repositories.py`: upsert the shared `GitSyncRepository` (FR-013); create a link through a connection for project admins only (FR-053); validate every `state_mappings` value belongs to the project; add the bot user as project admin of the project on first link (spec assumptions); unlink (FR-014); relink after `connection_removed` (FR-015); pause and resume (data-model.md `GitSyncRepositoryLink.status`)
- [X] T050 [US1] Implement `apps/api/plane/app/views/git_sync/connection.py`: workspace connection list (FR-010), test, create, patch, credential, rotate-webhook-secret and delete endpoints with the error codes in contracts/app-api.md (FR-052)
- [X] T051 [US1] Implement `apps/api/plane/app/views/git_sync/repository.py`: searchable repository list with the 5,000 cap and `narrow_search`; project link list, create, patch, delete and relink endpoints (FR-012, FR-053)
- [X] T052 [US1] Implement `apps/api/plane/app/views/git_sync/settings.py`: GET and PATCH workspace settings for `is_enabled`, `summary_comment_enabled` and `default_state_mappings` (FR-037, FR-059, FR-061; data-model.md `GitSyncWorkspaceSettings.default_state_mappings`); the legacy migration trigger is added in US8
- [X] T053 [US1] Register the connection, repository and settings routes in `apps/api/plane/app/urls/git_sync.py`
- [X] T054 [P] [US1] Create the API client `apps/web/services/git-sync/git-sync.service.ts` following `apps/web/services/integrations/*.service.ts` for settings, connections, connection test, repositories and links
- [X] T055 [US1] Create the MobX store `apps/web/store/git-sync/` for connections, links and settings, and register it in the app store root
- [X] T056 [US1] Create `apps/web/components/git-sync/connection-form.tsx`: host kind, base address, token, optional CA bundle upload, Test connection with the per-call results table and classification, confirm-then-save, one-time webhook secret display (FR-004, FR-005)
- [X] T057 [P] [US1] Create `apps/web/components/git-sync/connection-list.tsx`: provider, account, base address, connected by, status, and only configured or not-configured indicators for credentials (FR-010)
- [X] T058 [US1] Create `apps/web/components/git-sync/repository-picker.tsx`: choose a connection, search its repositories, show the narrow-search message, and a mapping form for the five PR events (FR-012, FR-023)
- [X] T059 [US1] Add the Git Sync tab to the workspace integrations route under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/`, using connection-form and connection-list
- [X] T060 [US1] Add the Git Sync section to the project settings route under `apps/web/app/(all)/[workspaceSlug]/(projects)/projects/(detail)/[projectId]/settings/`, using repository-picker (FR-053)
- [X] T061 [US1] Add the UI strings to `packages/i18n/src/locales/en/integration.json` and `packages/i18n/src/locales/en/project-settings.json`; sync the other locales with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`
- [X] T062 [P] [US1] Add web tests for `apps/web/components/git-sync/connection-form.tsx` and `repository-picker.tsx` following the apps/web test setup: saved credentials are never rendered

**Checkpoint**: User Story 1 works on its own: connect, test, save and link a repository.

---

## Phase 4: User Story 2 - See branches, pull requests and commits on the work item (Priority: P1)

**Goal**: Work item identifiers in branch names, PR/MR titles and descriptions, and commit messages link the branch, PR/MR or commit to the work item. The Development panel shows them.

**Independent Test**: Push a branch named after a work item, open a PR whose title references an item in a different project from the linked one, and check that item's Development panel (spec.md US2).

### Tests for User Story 2

- [X] T063 [P] [US2] Unit test for identifier extraction and resolution in `apps/api/plane/tests/unit/git_sync/test_references.py`: case-insensitive matches in branch name, title, description and commit message; workspace-wide resolution; unknown identifiers dropped silently (FR-016 to FR-018; research R7)
- [X] T064 [P] [US2] Unit test for development upserts in `apps/api/plane/tests/unit/git_sync/test_development.py`: one record per `(repository, provider id)`; reference rows unique on `(work_item, source_type, source_id, mentioned_in)` (data-model.md `GitSyncWorkItemReference.mentioned_in`)
- [X] T065 [P] [US2] Contract test for the app Development endpoint in `apps/api/plane/tests/contract/app/test_git_sync_development.py`: 404 for users who cannot view the item; drafts hidden when `hide_draft_pull_requests` is set (data-model.md `GitSyncRepositoryLink.hide_draft_pull_requests`); the latest 20 commits (FR-019 to FR-021)
- [X] T066 [P] [US2] Contract test for the public API read-only Development endpoint in `apps/api/plane/tests/contract/api/test_git_sync_development_api.py`: no write method; no credential or payload in the response (FR-056)
- [X] T067 [P] [US2] Smoke test in `apps/api/plane/tests/smoke/test_git_sync_flow.py`: a branch push and a PR title referencing another project appear in both items' panels after `process_delivery` (SC-002)
- [X] T068 [P] [US2] Unit test for event parsing in `apps/api/plane/tests/unit/git_sync/test_event_parsing.py` using the fixtures from T007: create, push, pull_request, Merge Request Hook, check_run and Pipeline Hook

### Implementation for User Story 2

- [X] T069 [US2] Implement identifier extraction and resolution in `apps/api/plane/git_sync/services/references.py`: regex from `constants.py`; resolve against `Project.identifier`, then `Issue.sequence_id`, across the whole workspace; set `mentioned_in` (data-model.md `GitSyncWorkItemReference.mentioned_in`, `GitSyncWorkItemReference.work_item`); set `is_closing` when a closing keyword is present (FR-024; data-model.md `GitSyncWorkItemReference.is_closing`)
- [X] T070 [US2] Implement `apps/api/plane/git_sync/services/development.py`: upsert `GitSyncBranch`, `GitSyncPullRequest` and `GitSyncCommit`; create `GitSyncWorkItemReference` rows with `source_type` (data-model.md `GitSyncWorkItemReference.source_type`); map draft PRs to state `draft` (data-model.md `GitSyncPullRequest.state`); map CI results to `ci_status`; the latest-20-commits query runs in one query (plan.md performance goals)
- [X] T071 [US2] Implement GitHub event parsing in `apps/api/plane/git_sync/providers/github.py` for `create`, `push`, `pull_request`, `check_suite` and `check_run`, and installation events (contracts/inbound-webhooks.md "Events processed")
- [X] T072 [P] [US2] Implement GitLab event parsing in `apps/api/plane/git_sync/providers/gitlab.py` for `Push Hook`, `Merge Request Hook`, `Pipeline Hook` and `Project Hook` (contracts/inbound-webhooks.md "Events processed")
- [X] T073 [US2] Extend `process_delivery` in `apps/api/plane/git_sync/tasks.py` for branch, PR/MR, commit and CI events, and for repository rename or archive updates (FR-043; contracts/inbound-webhooks.md)
- [X] T074 [US2] Implement the Development panel query endpoint in `apps/api/plane/app/views/git_sync/development.py`: branches, PRs (title, author, state, `ci_status`, `is_draft`, URL), latest 20 commits with URLs (FR-019); drafts filtered by `hide_draft_pull_requests` (FR-020); 404 when the caller cannot view the item, using the permission helper confirmed in T001 (FR-021; research R10)
- [X] T075 [US2] Implement the read-only public API endpoint in `apps/api/plane/api/views/git_sync.py` and register it in `apps/api/plane/api/urls/git_sync.py` (FR-056)
- [X] T076 [US2] Register the Development panel route in `apps/api/plane/app/urls/git_sync.py`
- [X] T077 [US2] Add the Development service method in `apps/web/services/git-sync/git-sync.service.ts` and the matching store state in `apps/web/store/git-sync/`
- [X] T078 [US2] Create `development-panel.tsx` under the work item component location confirmed in T001 (`apps/web/components/issues/.../development/`): branches, PRs with a draft label and CI status, and commits linking to the code host (FR-019, FR-020)
- [X] T079 [US2] Mount `development-panel.tsx` in the work item detail component confirmed in T001 (under `apps/web/components/issues/`); hide it when the endpoint returns 404 (FR-021)
- [X] T080 [US2] Add the panel strings to `packages/i18n/src/locales/en/work-item.json`; sync the other locales with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1 and 2 work. Mentions produce links in the Development panel.

---

## Phase 5: User Story 3 - Move work items through states as pull requests change (Priority: P1)

**Goal**: PR events move referenced work items through each project's mapped states. Closing keywords move items to the merged state. Changes are credited to the matched Plane user, or to the Git Sync bot. Duplicate events make no further change.

**Independent Test**: Open a PR with `Fixes WEB-123` from an engineer whose Plane email matches the PR author's public email, merge it, and confirm the item moves to Done with activity attributed to that engineer (spec.md US3).

### Tests for User Story 3

- [X] T081 [P] [US3] Unit test for identity resolution in `apps/api/plane/tests/unit/git_sync/test_identity.py`: personal connection first; unique email match on commit email or public email; ambiguous match gives no match; no public email gives the bot (FR-030 to FR-032; data-model.md `GitSyncConnection.provider_account_id`, `GitSyncConnection.public_email`)
- [X] T082 [P] [US3] Unit test for automation in `apps/api/plane/tests/unit/git_sync/test_automation.py`: the five PR event mappings; closing keywords on merge only; default-branch commit closing keyword on push; closed without merge leaves state unchanged; per-project mapping when a PR references items in two projects (FR-023 to FR-029; data-model.md `GitSyncRepositoryLink.state_mappings`)
- [X] T083 [P] [US3] Unit test for idempotency and draft handling in `apps/api/plane/tests/unit/git_sync/test_automation_idempotency.py`: the same delivery twice gives one change and one activity; a draft PR does not trigger `pr_opened`; reopening does not move an item out of the Completed group (FR-025, FR-026, SC-006)
- [X] T084 [P] [US3] Smoke test in `apps/api/plane/tests/smoke/test_git_sync_state_automation.py`: PR opened moves the item to In Review; merge with `Fixes` moves it to Done, credited to the matched engineer; an unmatched author credits the bot

### Implementation for User Story 3

- [X] T085 [US3] Implement actor resolution in `apps/api/plane/git_sync/services/identity.py`: personal connection (`owner` set) matched on `provider_account_id`; unique workspace member matched on email; otherwise the bot user (FR-030 to FR-032; data-model.md `GitSyncConnection.owner`)
- [X] T086 [US3] Implement `apps/api/plane/git_sync/services/automation.py`: apply each link's `state_mappings` for `branch_created`, `pr_opened`, `pr_ready_for_review`, `pr_merged` and `pr_closed_without_merge` (no move unless mapped); closing keywords on merge; closing keywords in default-branch commits on push (FR-023, FR-024, FR-028)
- [X] T087 [US3] In `apps/api/plane/git_sync/services/automation.py`, add the Completed-group guard (`State.group == "completed"`, checked on every change) and the idempotency key `(provider, event key, work item, target state)` recorded through `GitSyncWorkItemReference` or the activity log (FR-025, FR-026)
- [X] T088 [US3] Write each automated state change as an Issue update credited to the resolved actor, with an activity origin of `git_sync` and the PR or commit URL. If the activity model has no origin field, add it in `apps/api/plane/db/models/issue.py` with its own migration (FR-027, FR-062)
- [X] T089 [US3] Wire `automation.py` into `process_delivery` in `apps/api/plane/git_sync/tasks.py`; each linked project applies its own mapping (FR-029, FR-043)
- [X] T090 [US3] Set `GitSyncPullRequest.author`, `GitSyncCommit.author` and `GitSyncBranch.actor` through `identity.py` in `apps/api/plane/git_sync/services/development.py` (data-model.md `GitSyncPullRequest.author`, `GitSyncCommit.author`, `GitSyncBranch.actor`)
- [X] T091 [US3] Render Git Sync-origin activity with a link to the PR or commit in the activity component under `apps/web/components/issues/` (location confirmed in T001)
- [X] T092 [US3] Add the activity strings to `packages/i18n/src/locales/en/work-item.json`; sync the other locales with the `translate` skill

**Checkpoint**: P1 stories (US1 to US3) work: connect, link, see development links, and automatic state changes.

---

## Phase 6: User Story 4 - Reviewers see work item context on the pull request (Priority: P2)

**Goal**: Each PR that references work items has one summary comment, edited in place when the PR or the referenced items change.

**Independent Test**: Open a PR that references two work items, confirm one comment lists both, change one item's state in Plane, and confirm the same comment is edited (spec.md US4).

### Tests for User Story 4

- [X] T093 [P] [US4] Unit test for rendering in `apps/api/plane/tests/unit/git_sync/test_summary_comment_render.py`: identifier, title, state, priority, assignees and link per item; `<details>` collapse above 10 items with the count visible; hidden marker present (FR-033, FR-034)
- [X] T094 [P] [US4] Unit test for debounce and body hash in `apps/api/plane/tests/unit/git_sync/test_summary_comment_debounce.py`: at most one edit per PR every 5 seconds; no edit when the body hash is unchanged (data-model.md `GitSyncPullRequestSummaryComment.body_hash`, `GitSyncPullRequestSummaryComment.last_edited_at`)
- [X] T095 [P] [US4] Contract test for the summary comment switch in `apps/api/plane/tests/contract/app/test_git_sync_settings.py`: `summary_comment_enabled` defaults to true; PATCH by admin only; with the switch off, no comment is created (FR-037)
- [X] T096 [P] [US4] Smoke test in `apps/api/plane/tests/smoke/test_git_sync_summary_comment.py`: one comment for two items; a retitle that adds an item edits the same comment; a state change edits it in place (SC-005)

### Implementation for User Story 4

- [X] T097 [US4] Implement `apps/api/plane/git_sync/services/summary_comment.py`: render; find the comment by its hidden marker; create or edit through the repository link's connection (FR-036); maintain `GitSyncPullRequestSummaryComment` (data-model.md `GitSyncPullRequestSummaryComment.pull_request`, `GitSyncPullRequestSummaryComment.connection`)
- [X] T098 [US4] Add the `update_summary_comment` Celery task to `apps/api/plane/git_sync/tasks.py` with a Redis lock that coalesces edits to one per 5 seconds per PR (research R9; FR-045)
- [X] T099 [US4] Trigger the update after a PR title or description change in `process_delivery`, and after a referenced item's state change from the Issue update path (locate it in `apps/api/plane/app/views/issue/` or `apps/api/plane/bgtasks/`) (FR-035)
- [X] T100 [US4] Honour `GitSyncWorkspaceSettings.summary_comment_enabled` in `apps/api/plane/git_sync/services/summary_comment.py` (FR-037)
- [X] T101 [US4] Add the summary comment switch to the Git Sync settings form in `apps/web/components/git-sync/` and its strings in `packages/i18n/src/locales/en/integration.json`; sync locales

**Checkpoint**: PR summary comments update in place and can be turned off per workspace.

---

## Phase 7: User Story 5 - Create a branch or a draft pull request from a work item (Priority: P2)

**Goal**: Members who can edit a work item create a branch from its title on the linked repository's default branch, and open a draft PR from it.

**Independent Test**: Click "Create branch" on "Fix login redirect" in a linked repository, confirm `web-123-fix-login-redirect` exists on the host, then click "Open draft PR" and confirm a draft with `WEB-123` in the title appears in the Development panel (spec.md US5).

### Tests for User Story 5

- [X] T102 [P] [US5] Unit test for branch naming in `apps/api/plane/tests/unit/git_sync/test_branch_name.py`: `<identifier>-<slugified title>` in lowercase, for example `web-123-fix-login-redirect` (FR-038)
- [X] T103 [P] [US5] Contract test in `apps/api/plane/tests/contract/app/test_git_sync_actions.py`: branch created from the default branch; 409 `branch_exists` with no overwrite; draft PR with the identifier in the title; 403 for members who can only view the item (FR-038 to FR-040, FR-054)

### Implementation for User Story 5

- [X] T104 [US5] Implement `apps/api/plane/git_sync/services/actions.py`: `create_branch` and `open_draft_pull_request` through the repository link's connection (FR-040); record the result in the development records
- [X] T105 [P] [US5] Add `create_branch`, `get_ref` and `create_draft_pull_request` to `apps/api/plane/git_sync/providers/github.py`
- [X] T106 [P] [US5] Add the same methods to `apps/api/plane/git_sync/providers/gitlab.py`
- [X] T107 [US5] Add the POST branch and POST draft-pull-request endpoints to `apps/api/plane/app/views/git_sync/development.py`, with a check that the member can edit the item (FR-054)
- [X] T108 [US5] Add "Create branch" and "Open draft PR" to `apps/web/components/issues/.../development/development-panel.tsx`; hide both for view-only members; show the `branch_exists` message; add strings and sync locales

**Checkpoint**: Branch and draft PR creation work from the work item.

---

## Phase 8: User Story 6 - Connect a personal account (Priority: P2)

**Goal**: Any member connects a personal GitHub or GitLab account. Project admins can use it to link repositories. It identifies the member as the author of their Git activity.

**Independent Test**: A member connects a personal GitHub account, a project admin links a repository through it, and the member's PR merge moves a work item with the change credited to that member (spec.md US6).

### Tests for User Story 6

- [X] T109 [P] [US6] Contract test in `apps/api/plane/tests/contract/app/test_git_sync_personal_connections.py`: other members see provider, account, connected-by and status but no credential; only the owner can delete; the OAuth callback validates `state` (FR-008, FR-009, FR-052)
- [X] T110 [P] [US6] Unit test in `apps/api/plane/tests/unit/git_sync/test_personal_removal.py`: removing a personal connection marks its links `connection_removed`, stops their events, and the project admin can see which links need a new connection (FR-015)

### Implementation for User Story 6

- [X] T111 [US6] Implement `apps/api/plane/git_sync/services/oauth.py`: authorization URL from the instance OAuth application (T005), signed `state`, code exchange for GitHub and GitLab, and a personal connection owned by the member (FR-008, FR-060; data-model.md `GitSyncConnection.owner`)
- [X] T112 [US6] Add the personal endpoints to `apps/api/plane/app/views/git_sync/connection.py`: list for `users/me`, OAuth start and callback, and owner-only delete (FR-009, FR-052); register the routes in `apps/api/plane/app/urls/git_sync.py`
- [X] T113 [US6] Include links with `status` `connection_removed` in the link list in `apps/api/plane/app/views/git_sync/repository.py`, so project admins see which links need a new connection (FR-015). No new notification system is built; this is the decision for the requirement.
- [X] T114 [US6] Create the profile Connections page component `apps/web/components/git-sync/personal-connections.tsx` and mount it on the profile route confirmed in T001: connect button, account, status, remove; add strings and sync locales

**Checkpoint**: Personal connections work and are used by identity resolution.

---

## Phase 9: User Story 7 - Diagnose and replay integration activity (Priority: P2)

**Goal**: Admins see every inbound delivery and outbound provider call, can replay an inbound delivery, and see only 30 days of entries.

**Independent Test**: Trigger a provider event on a linked repository, find its delivery in the sync log, replay it, and confirm the replay creates no duplicate activity (spec.md US7).

### Tests for User Story 7

- [X] T115 [P] [US7] Contract test in `apps/api/plane/tests/contract/app/test_git_sync_sync_log.py`: workspace admin sees all entries newest first; project admin sees only their projects' links; credential values absent; entries older than 30 days not returned (FR-047, FR-048, FR-051)
- [X] T116 [P] [US7] Unit test for replay in `apps/api/plane/tests/unit/git_sync/test_replay.py`: a failed delivery is processed again; a new entry with result `replayed` is written; no duplicate state change or activity (FR-050, SC-006)
- [X] T117 [P] [US7] Unit test in `apps/api/plane/tests/unit/git_sync/test_error_logging.py`: error logs carry the connection id; error reports contain no payload (FR-063, FR-049)

### Implementation for User Story 7

- [X] T118 [US7] Implement list and detail queries in `apps/api/plane/git_sync/services/sync_log.py`: scoped by role; 30-day window (data-model.md `GitSyncLogEntry.created_at`); filters for direction, result, connection and project (FR-047, FR-048, FR-051)
- [X] T119 [US7] Implement replay in `apps/api/plane/git_sync/services/sync_log.py`: re-run `process_delivery` on the stored payload and write a new entry with result `replayed` (FR-050; data-model.md `GitSyncInboundDelivery.result`)
- [X] T120 [US7] Add the error logging adapter to `apps/api/plane/git_sync/services/sync_log.py`: add the connection id to every error log and strip payloads from error reports (FR-049, FR-063)
- [X] T121 [US7] Implement `apps/api/plane/app/views/git_sync/sync_log.py` with list, detail and replay endpoints; register the routes in `apps/api/plane/app/urls/git_sync.py`
- [X] T122 [US7] Create `apps/web/components/git-sync/sync-log-table.tsx` with filters, a detail view and a replay action for admins; show it on the workspace integrations page and the project settings page (project admins see their entries only); add strings and sync locales

**Checkpoint**: Admins can diagnose and replay integration activity.

---

## Phase 10: User Story 8 - Existing GitHub integration users move to Git Sync without losing data (Priority: P2)

**Goal**: Legacy GitHub integration workspaces are migrated on first open of Git Sync settings. No repository link is lost. The legacy page becomes read-only with a notice.

**Independent Test**: Take a workspace with a legacy GitHub integration and at least one linked repository, open Git Sync settings, and confirm the connection and link exist with the same repository and project and that the legacy page shows the notice (spec.md US8).

### Tests for User Story 8

- [X] T123 [P] [US8] Unit test in `apps/api/plane/tests/unit/git_sync/test_legacy_migration.py`: an equivalent connection and links are created; a failed repository is logged with its reason and the others still migrate; a rerun is idempotent; link count matches the legacy count (FR-057; SC-008)
- [X] T124 [P] [US8] Contract test in `apps/api/plane/tests/contract/app/test_git_sync_legacy_migration.py`: the migrate endpoint is idempotent for admins; legacy-status returns `read_only: true` and `redirect_to: git-sync` (FR-058)

### Implementation for User Story 8

- [X] T125 [US8] Implement `apps/api/plane/git_sync/services/migration.py`: read `GithubRepository` and `GithubRepositorySync` from `apps/api/plane/db/models/integration/github.py`; create the connection with credentials re-encrypted through `GitSyncEncryptedField` (data-model.md `GitSyncConnection.credential`); create the repository and one link per legacy link; each repository in its own transaction; failures written to the sync log; legacy tables are not dropped (research R11)
- [X] T126 [US8] Add the `migrate_legacy_github` Celery task to `apps/api/plane/git_sync/tasks.py` and call it from the settings GET in `apps/api/plane/app/views/git_sync/settings.py` on first open by an admin (FR-057)
- [X] T127 [US8] Add the migrate and legacy-status endpoints to `apps/api/plane/app/views/git_sync/settings.py`; register the routes in `apps/api/plane/app/urls/git_sync.py`
- [X] T128 [US8] Show the read-only notice pointing to Git Sync on the legacy GitHub integration page (path confirmed in T001) using `apps/web/services/git-sync/git-sync.service.ts`; add strings and sync locales (FR-058)

**Checkpoint**: All eight user stories are implemented.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks and documentation that cover several stories

- [X] T129 [P] Confirm every new `.py`, `.ts` and `.tsx` file carries the COPYRIGHT.txt header, following `COPYRIGHT_CHECK.md`
- [X] T130 [P] Add `apps/api/plane/tests/contract/app/test_git_sync_no_secrets.py`: scan responses, error bodies and sync log output of every Git Sync endpoint for credential, webhook secret and CA bundle values (SC-003)
- [X] T131 Run `cd apps/api && uv run python manage.py makemigrations --check --dry-run`; confirm `apps/api/migrations_lockfile.txt` is committed with the migrations
- [ ] T132 Run the `security-review` skill on the branch, focusing on the private base-address policy (research R4) and credential handling; record the result in `specs/001-git-sync/checklists/security-review.md`
- [X] T133 Document in `specs/001-git-sync/release-notes.md` that rotating `SECRET_KEY` makes stored credentials unreadable and connections must be re-authorized (research R5)
- [X] T134 [P] Record the public API contract versioning note in the public API changelog (contracts/public-api.md "Versioning")
- [ ] T135 Run the full backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, then `pnpm check`
- [ ] T136 Verify the feature flag defaults: off on Cloud beta, on for self-managed (FR-059); verify the rollback path in quickstart.md section 5
- [X] T137 Verify the 30-day log purge and 90-day commit purge run on the beat schedule registered in `apps/api/plane/settings/celery.py` (FR-051; research R13)
- [ ] T138 Run the manual scenarios in quickstart.md sections 3 and 4 on the local stack and record the outcome

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 10)**: Depend on Foundational. Priority order is US1, US2, US3 (P1), then US4 to US8 (P2)
- **Polish (Phase 11)**: Depends on the stories it checks

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency.
- **US2 (P1)**: Starts after Foundational. Its panel shows links that US1 creates, so end-to-end tests run after US1.
- **US3 (P1)**: Uses the references and development services of US2 (T069 to T073). Starts after US2.
- **US4 (P2)**: Uses the PR and reference data of US2 and the automation hooks of US3.
- **US5 (P2)**: Uses the link and connection code of US1 and the panel of US2.
- **US6 (P2)**: Extends the connection code of US1; identity resolution from US3 uses its records.
- **US7 (P2)**: Uses the delivery pipeline of Foundational and US2 and US3 for replay.
- **US8 (P2)**: Uses the connection and link services of US1.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Models before services, services before endpoints, endpoints before UI.
- Strings (T061, T080, T092, T101, T108, T114, T122, T128) are added with their UI task; the locale sync runs before the story is closed.

### Parallel Opportunities

- Setup: T003 to T006 in parallel.
- Foundational: T007, T009, T021 to T025, T030, T031 and T038 in parallel once their dependencies are met.
- Each story's test tasks marked [P] run in parallel.
- Adapter tasks T045 and T046 touch different files and can run in parallel.
- Polish tasks T129, T130 and T134 run in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T039 Contract test for connection test in apps/api/plane/tests/contract/app/test_git_sync_connection_test.py"
Task: "T040 Classification unit test in apps/api/plane/tests/unit/git_sync/test_connection_classification.py"
Task: "T041 Connection contract test in apps/api/plane/tests/contract/app/test_git_sync_connections.py"
Task: "T042 Repository link contract test in apps/api/plane/tests/contract/app/test_git_sync_repository_links.py"

# Adapters together:
Task: "T045 GitHub adapter in apps/api/plane/git_sync/providers/github.py"
Task: "T046 GitLab adapter in apps/api/plane/git_sync/providers/gitlab.py"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: test User Story 1 independently

### Recommended Delivery Scope

- The first independently testable increment is US1. The smallest set that delivers the feature's core value is **US1 + US2 + US3**, which are all P1 in spec.md. A release that connects and links repositories but does not show or move work items would not satisfy the spec's main goal.
- Then add P2 stories in priority order: US4, US5, US6, US7, US8. US8 must ship before the legacy GitHub integration is removed in release 1.17 (FR-058).

---

## Notes

- Decisions taken without a clarification (nobody was available to answer):
  1. Tests are included (plan.md Testing and AGENTS.md require them).
  2. Models are in `apps/api/plane/db/models/git_sync.py`, the existing models convention in plan.md. Migrations go in `apps/api/plane/db/migrations/`, the existing migration package. plan.md's `plane/git_sync/migrations/` path is not used.
  3. Helper modules beyond plan.md's list: `services/workspace_settings.py`, `services/permissions.py`, `services/repositories.py`, `services/oauth.py`, `http/redaction.py` (already listed) and `tests/fixtures/git_sync/`. They keep the plan's responsibilities separate.
  4. Bot user uses the existing bot-user pattern with no `is_bot` flag (research R6 open item).
  5. Personal-connection removal is surfaced in the link list and UI (T113), not through a new notification system.
  6. Feature flag is `GitSyncWorkspaceSettings.is_enabled` (research R12).
- Constitution: `.specify/memory/constitution.md` is an unfilled template, so there are no constitution gates. AGENTS.md rules apply.
- Commit after each task or logical group. Verify tests fail before implementing.
