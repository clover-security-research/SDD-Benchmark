# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync-integration/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and plan.md's test plan names the test files. Within each story, test tasks come before the implementation tasks they cover. Provider HTTP is faked with recorded fixtures; no test calls a real provider.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Every task names the exact file path(s) it creates or changes. Paths are relative to the repository root.

## Conventions used in this file

- Backend paths are under `apps/api/`. Web paths are under `apps/web/`.
- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`).
- Data-model citations use the form `data-model.md` `Entity.field`. Each constrained field in `data-model.md` is cited by at least one implementing task.
- Endpoint behaviour is defined in `contracts/app-api.md`, `contracts/inbound-webhooks.md` and `contracts/provider-calls.md`. Decisions R1 to R13 are in `research.md`.
- Every file in the source-code tree in plan.md is created by a task below. Where a task needs a module that plan.md does not list, the task says so (`plane/git_sync/connections.py`, `plane/git_sync/naming.py`, `plane/git_sync/redaction.py`, and the contract addition in US2).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency declaration and empty package skeletons

- [ ] T001 Declare the one new backend dependency by running `cd apps/api && uv add pyjwt==2.15.1` (GitHub App JWTs, plan.md Technical Context). Commit `apps/api/pyproject.toml` and `apps/api/uv.lock` together. Do not change the uv `required-version`.
- [ ] T002 [P] Create the service package skeleton `apps/api/plane/git_sync/__init__.py` and `apps/api/plane/git_sync/providers/__init__.py` with COPYRIGHT headers (plan.md Source code tree)
- [ ] T003 [P] Create the unit test package `apps/api/plane/tests/unit/git_sync/__init__.py` and the fixture directory `apps/api/plane/tests/unit/git_sync/fixtures/` (recorded GitHub and GitLab payloads with secrets scrubbed, plan.md Test plan)
- [ ] T004 [P] Create the shared types module `packages/types/src/git-sync.ts` with COPYRIGHT header and export it from the `@plane/types` package index (plan.md Shared types). Fill the types in the story tasks that need them.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, encryption, outbound HTTP client, provider interface, feature gate and task routing that every user story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models (one module per group, plan.md Design summary)

- [ ] T005 [P] Create `apps/api/plane/db/models/git_sync/settings.py` with `GitSyncWorkspaceSettings` (table `git_sync_workspace_settings`). Cite `data-model.md` `GitSyncWorkspaceSettings.workspace` (unique one-to-one FK), `GitSyncWorkspaceSettings.enabled` (default false, FR-049), `GitSyncWorkspaceSettings.summary_comment_enabled` (default true, FR-032), `GitSyncWorkspaceSettings.git_sync_bot` (nullable FK to the bot `User`), `GitSyncWorkspaceSettings.legacy_migrated_at` (nullable).
- [ ] T006 [P] Create `apps/api/plane/db/models/git_sync/connection.py` with `GitConnection` (table `git_sync_connections`). Cite `data-model.md` `GitConnection.id`, `GitConnection.workspace`, `GitConnection.kind` (workspace or personal), `GitConnection.owner` (required when personal, null for workspace), `GitConnection.provider` (github or gitlab), `GitConnection.base_url`, `GitConnection.auth_method` (token, github_app or oauth), `GitConnection.account_login` (string 255), `GitConnection.account_id` (string 64), `GitConnection.status` (connected, error or needs_reauthorization; default error), `GitConnection.status_reason`, `GitConnection.credentials` (encrypted, write-only), `GitConnection.webhook_secret` (encrypted, write-only), `GitConnection.webhook_path_token` (string 64, unique), `GitConnection.ca_bundle` (encrypted, nullable), `GitConnection.created_by`. Add the partial unique constraint `(workspace, provider, base_url, account_id)` for workspace connections (`data-model.md` `GitConnection`, Constraints).
- [ ] T007 [P] Create `apps/api/plane/db/models/git_sync/repository.py` with `Repository` (table `git_sync_repositories`) and `RepositoryLink` (table `git_sync_repository_links`). Cite `data-model.md` `Repository.provider`, `Repository.host` (string 255), `Repository.provider_repo_id` (string 64), `Repository.full_path` (string 500), `Repository.default_branch` (string 255), `Repository.visibility` (public, private or internal), `Repository.web_url`; and `RepositoryLink.workspace`, `RepositoryLink.project`, `RepositoryLink.repository`, `RepositoryLink.connection` (nullable), `RepositoryLink.created_by`, `RepositoryLink.status` (active, paused, needs_reauthorization or unlinked), `RepositoryLink.branch_created_state`, `RepositoryLink.pr_opened_state`, `RepositoryLink.pr_ready_state`, `RepositoryLink.pr_merged_state`, `RepositoryLink.pr_closed_state` (all nullable State FKs), `RepositoryLink.bot_actor`. Add the unique constraint on `Repository (provider, host, provider_repo_id)` and the partial unique constraint on `RepositoryLink (project, repository)` where status is not unlinked (`data-model.md` Constraints).
- [ ] T008 [P] Create `apps/api/plane/db/models/git_sync/development.py` with `DevelopmentItem` (table `git_sync_development_items`) and `WorkItemReference` (table `git_sync_work_item_references`). Cite `data-model.md` `DevelopmentItem.repository`, `DevelopmentItem.kind` (branch, pull_request or commit), `DevelopmentItem.external_id` (string 128), `DevelopmentItem.title`, `DevelopmentItem.author_login` (string 255), `DevelopmentItem.author_email` (string 255, nullable), `DevelopmentItem.state` (open, draft, merged, closed or pushed), `DevelopmentItem.ci_status` (pending, success, failure, unknown or null), `DevelopmentItem.web_url`, `DevelopmentItem.head_branch` (nullable string 255), `DevelopmentItem.last_event_at`, `DevelopmentItem.connection` (nullable); and `WorkItemReference.workspace`, `WorkItemReference.issue`, `WorkItemReference.development_item`, `WorkItemReference.source` (branch_name, title, description or commit_message), `WorkItemReference.is_closing`, `WorkItemReference.created_at`. Add unique constraints `(repository, kind, external_id)` on DevelopmentItem and `(issue, development_item, source)` on WorkItemReference.
- [ ] T009 [P] Create `apps/api/plane/db/models/git_sync/delivery.py` with `GitSyncDelivery` (table `git_sync_deliveries`). Cite `data-model.md` `GitSyncDelivery.connection`, `GitSyncDelivery.provider_delivery_id` (string 128), `GitSyncDelivery.event_type` (string 64), `GitSyncDelivery.payload` (JSON, redacted before write), `GitSyncDelivery.status` (received, processing, processed, stale, ignored or failed), `GitSyncDelivery.error`, `GitSyncDelivery.attempts` (default 0), `GitSyncDelivery.received_at`, `GitSyncDelivery.processed_at`. Add unique constraint `(connection, provider_delivery_id)`.
- [ ] T010 [P] Create `apps/api/plane/db/models/git_sync/summary.py` with `GitSummaryComment` (table `git_sync_summary_comments`). Cite `data-model.md` `GitSummaryComment.development_item` (unique), `GitSummaryComment.connection`, `GitSummaryComment.external_comment_id` (string 64, nullable), `GitSummaryComment.last_rendered_hash` (string 64), `GitSummaryComment.last_updated_at`, `GitSummaryComment.status` (active, skipped_no_permission or disabled).
- [ ] T011 [P] Create `apps/api/plane/db/models/git_sync/log.py` with `GitSyncLogEntry` (table `git_sync_log_entries`) and its indexes on `(workspace, created_at)`, `(project, created_at)` and `(connection, created_at)`. Cite `data-model.md` `GitSyncLogEntry.workspace`, `GitSyncLogEntry.project` (nullable), `GitSyncLogEntry.connection` (nullable), `GitSyncLogEntry.kind` (inbound or outbound), `GitSyncLogEntry.event_type` (nullable), `GitSyncLogEntry.delivery` (nullable FK), `GitSyncLogEntry.method`, `GitSyncLogEntry.url` (nullable, stored without query and userinfo), `GitSyncLogEntry.request_headers` and `GitSyncLogEntry.response_headers` (JSON, secrets as `[redacted]`), `GitSyncLogEntry.response_status` (nullable int), `GitSyncLogEntry.duration_ms` (nullable int), `GitSyncLogEntry.response_body_excerpt` (text, nullable, first 2 KB), `GitSyncLogEntry.result` (success, retry, failed or rejected), `GitSyncLogEntry.error` (nullable), `GitSyncLogEntry.created_at`.
- [ ] T012 [P] Create `apps/api/plane/db/models/git_sync/transition.py` with `AutomationTransition` (table `git_sync_transitions`). Cite `data-model.md` `AutomationTransition.issue`, `AutomationTransition.development_item` (nullable), `AutomationTransition.idempotency_key` (string 255), `AutomationTransition.from_state` (nullable), `AutomationTransition.to_state`, `AutomationTransition.actor`, `AutomationTransition.activity` (nullable), `AutomationTransition.delivery` (nullable). Add unique constraint `(issue, idempotency_key)`.
- [ ] T013 [P] Create `apps/api/plane/db/models/git_sync/migration.py` with `GitSyncMigration` (table `git_sync_migrations`). Cite `data-model.md` `GitSyncMigration.workspace` (unique), `GitSyncMigration.legacy_integration`, `GitSyncMigration.status` (completed or completed_with_errors), `GitSyncMigration.summary` (JSON), `GitSyncMigration.completed_at`.
- [ ] T014 Create `apps/api/plane/db/models/git_sync/__init__.py` that re-exports all models from T005 to T013, and export them from `apps/api/plane/db/models/__init__.py` like the existing integration models. Depends on T005 to T013. Models inherit `BaseModel` or `ProjectBaseModel` with UUID primary key, `created_at`, `updated_at` and soft `deleted_at` (`data-model.md` intro).
- [ ] T015 Generate the schema migration with `cd apps/api && uv run python manage.py makemigrations db -n git_sync_models`. This creates `apps/api/plane/db/migrations/0126_git_sync_models.py` and rewrites `apps/api/migrations_lockfile.txt`. Commit both with the migration. Never edit the lockfile by hand. Depends on T014.

### Encryption, HTTP client and provider interface

- [ ] T016 [P] Create `apps/api/plane/git_sync/crypto.py` with `encrypt_secret(plaintext) -> str` and `decrypt_secret(ciphertext) -> str`. Reuse the Fernet key derivation from `apps/api/plane/license/utils/encryption.py` but raise on any failure and never return `""` (R2). Used for `GitConnection.credentials`, `GitConnection.webhook_secret` and `GitConnection.ca_bundle`.
- [ ] T017 [P] Create the unit test `apps/api/plane/tests/unit/git_sync/test_crypto.py`: round trip, wrong key raises, empty and corrupt ciphertext raise, no `""` return (plan.md Test plan, R2).
- [ ] T018 [P] Create `apps/api/plane/git_sync/redaction.py` (new module, not listed in plan.md's tree, needed by R12). Provide header redaction for `Authorization`, `PRIVATE-TOKEN`, `Cookie`, `Set-Cookie`, `X-Gitlab-Token`, `X-Hub-Signature*`, and any header name containing `token`, `secret` or `key`; URL stripping of query string and userinfo; response body excerpt capped at 2,048 bytes decoded as UTF-8 with replacement; masking of known secret strings found in bodies (`contracts/provider-calls.md` Sync log record per call).
- [ ] T019 Create the unit test `apps/api/plane/tests/unit/git_sync/test_log_redaction.py` covering header redaction, URL query and userinfo removal, 2 KB excerpt cap, and known-secret masking (plan.md Test plan, R12). Depends on T018.
- [ ] T020 Create `apps/api/plane/git_sync/http.py` with `GitSyncHttpClient`. It resolves the host once with `plane.utils.url_security` and `plane.utils.ip_address.resolve_and_validate`, pins the validated IP, keeps the original `Host` and SNI, and uses `GitConnection.ca_bundle` when set. Allowed targets: private, loopback and reserved for `GitConnection.kind=workspace`; link-local, multicast and unspecified always blocked (R3). Manual redirects, max 5 hops, each hop re-validated, cross-host drops auth headers. Timeouts: connect 5 s, read 20 s, total 30 s. Retries on network error, 429, 500, 502, 503 and 504 with backoff 2, 4, 8, 16 s, max 5 attempts, honouring `Retry-After`, `X-RateLimit-Reset` and `RateLimit-Reset` (cap 15 min), and GitHub secondary rate limits (minimum 60 s). Per-connection Redis token bucket at 50 calls per second (FR-040, R5). Writes one `GitSyncLogEntry` (`kind=outbound`) per attempt through `apps/api/plane/git_sync/redaction.py`. Tokens are decrypted only inside the call (`contracts/provider-calls.md`). Depends on T016, T018, T014.
- [ ] T021 Create the unit test `apps/api/plane/tests/unit/git_sync/test_http.py`: pinned connect, redirect re-validation, link-local blocked, private allowed for workspace kind only, 429 and 5xx retry honouring `Retry-After`, 50 per second limiter (plan.md Test plan, R3, R5). Depends on T020.
- [ ] T022 [P] Create `apps/api/plane/git_sync/providers/base.py` with the `GitProvider` protocol: `verify_connection`, `list_repositories(search, cursor)`, `get_repository`, `list_pull_requests`, `get_pull_request`, `list_commits(limit=20)`, `create_branch`, `create_draft_pr`, `upsert_comment`, `get_comment`, `parse_webhook(headers, body)` (R1, `contracts/provider-calls.md` Provider adapter interface). Register providers by `GitConnection.provider` in `apps/api/plane/git_sync/providers/__init__.py`. Provider code must not import Django view code.
- [ ] T023 Add the Celery wiring in `apps/api/plane/settings/common.py`: add `plane.bgtasks.git_sync_task` to `CELERY_IMPORTS` and route the Git Sync tasks to queue `git_sync` (plan.md Background work, research R5). Do not change the `default` queue.
- [ ] T024 [P] Make the worker consume the `git_sync` queue in `docker-compose-local.yml` and `docker-compose.yml` (plan.md Background work). Add the queue to the worker service's Celery `-Q` list.

### Feature gate, permission helpers and enabling command

- [ ] T025 Create `apps/api/plane/app/permissions/git_sync.py` with the shared helpers: a feature gate that raises `NotFound` when `GitSyncWorkspaceSettings.enabled` is false for the workspace (FR-049, `contracts/app-api.md` conventions); a workspace-admin check; and a personal-owner check against `GitConnection.owner`. Project-admin and work-item-visibility checks are added by their stories. Reuse `ProjectAdminPermission` from `apps/api/plane/app/permissions/` for project checks. Depends on T005 and T006.
- [ ] T026 [P] Create the management command `apps/api/plane/db/management/commands/git_sync_enable.py` that sets `GitSyncWorkspaceSettings.enabled` per workspace slug for beta and GA rollout (R8, FR-049). It creates the settings row if it is missing. Depends on T005.
- [ ] T027 [P] Create `apps/api/plane/tests/unit/git_sync/test_git_sync_enable_command.py` covering the enable command and that a missing settings row is created disabled by default (`data-model.md` `GitSyncWorkspaceSettings.enabled`). Depends on T026.

**Checkpoint**: Foundation ready. Models migrated, encryption and the outbound client are tested, and the feature gate exists. User stories can start.

---

## Phase 3: User Story 1 - Admin connects a code host, including a self-managed one (Priority: P1) 🎯 MVP

**Goal**: A workspace admin creates, edits, tests and removes workspace connections to GitHub or GitLab, including self-managed hosts with a private-network base URL, a CA bundle, and a one-time webhook secret. Members cannot manage connections, and stored credentials are never shown again.

**Independent Test**: As a workspace admin on a Plane instance with no host configuration changes, connect a self-managed GitLab instance on a private hostname using a group token. Run the connection test and confirm the version and groups lookups both succeed and are displayed with status and elapsed time. Then confirm the saved connection never reveals the token (spec.md User Story 1).

### Tests for User Story 1 ⚠️

> **Write these tests first. They must fail before the implementation tasks below.**

- [ ] T028 [P] [US1] Unit test for provider connection checks with recorded fixtures in `apps/api/plane/tests/unit/git_sync/test_provider_verify.py`: GitLab `GET /api/v4/version` and `GET /api/v4/groups?min_access_level=10`; GitHub `GET /meta` (GHES `/api/v3/meta`) and `GET /user` or the installation check (`contracts/app-api.md` Connection test rules).
- [ ] T029 [P] [US1] Unit test for the connection test verdict in `apps/api/plane/tests/unit/git_sync/test_connection_test.py`: any failing check leaves status `error`, a login interstitial (HTML with 200) is not `connected`, and body excerpts are capped at 2,048 bytes (FR-005, spec.md User Story 1 scenario 2).
- [ ] T030 [P] [US1] Contract test `apps/api/plane/tests/contract/app/test_git_sync_connections_app.py` covering the permission matrix for workspace connections (admin yes, member and guest no), `base_url` scheme validation (400), `409` on duplicate `(provider, base_url, account_id)`, `enabled=false` returns 404, and that no GET or PATCH response contains `credentials`, `webhook_secret`, `ca_bundle` or a token (FR-002, FR-006, FR-007, SC-006).
- [ ] T031 [P] [US1] Contract test `apps/api/plane/tests/contract/app/test_git_sync_settings_app.py` covering `GET` and `PATCH` of `/api/workspaces/{slug}/git-sync/settings/`: `enabled` is read-only, `summary_comment_enabled` is admin only, and the response shape matches `contracts/app-api.md`.

### Implementation for User Story 1

- [ ] T032 [P] [US1] Implement the GitHub connection checks and auth in `apps/api/plane/git_sync/providers/github.py`: `verify_connection`, Bearer token auth, the GitHub App installation token minted from an app JWT with PyJWT (RS256 with the app private key), and the `X-GitHub-Api-Version: 2022-11-28` constant (`contracts/provider-calls.md` Authentication, Version pinning). Use `apps/api/plane/git_sync/http.py` for all calls.
- [ ] T033 [P] [US1] Implement the GitLab connection checks and auth in `apps/api/plane/git_sync/providers/gitlab.py`: `verify_connection`, `PRIVATE-TOKEN` auth, and API v4 (`contracts/provider-calls.md` Authentication). Use `apps/api/plane/git_sync/http.py`.
- [ ] T034 [US1] Create `apps/api/plane/git_sync/connections.py` (new module, needed to keep view code thin). It holds create, replace credentials, PATCH `base_url` or `auth_method` (resets status to `error`), set or clear `ca_bundle`, delete, and run test. It generates `GitConnection.webhook_path_token` and `GitConnection.webhook_secret` at creation (the secret is returned once only, FR-006), encrypts with `apps/api/plane/git_sync/crypto.py`, and writes status from the test verdict. Create fails with no partial row if encryption fails (`contracts/app-api.md`). Cite `data-model.md` `GitConnection.status`, `GitConnection.status_reason`, `GitConnection.base_url`, `GitConnection.auth_method`, `GitConnection.account_login`, `GitConnection.account_id`, `GitConnection.created_by`, `GitConnection.credentials`, `GitConnection.webhook_secret`, `GitConnection.ca_bundle`, `GitConnection.webhook_path_token`. The state transitions are in `data-model.md` `GitConnection` (State transitions). Depends on T032, T033.
- [ ] T035 [P] [US1] Create the connection serializers in `apps/api/plane/app/serializers/git_sync.py`: a read serializer returning `id`, `kind`, `provider`, `base_url`, `auth_method`, `account_login`, `status`, `status_reason`, `created_by` (`id`, `display_name`), `credentials_stored`, `has_ca_bundle`, `webhook_url` (built from `GitConnection.webhook_path_token`) and `created_at`; and write serializers for create and credentials replace with `credentials`, `webhook_secret` and `ca_bundle` write-only. Cite `data-model.md` `GitConnection.credentials`, `GitConnection.webhook_secret`, `GitConnection.ca_bundle`, `GitConnection.provider`, `GitConnection.webhook_path_token`. Also serialize `GitSyncWorkspaceSettings.enabled` (read-only) and `GitSyncWorkspaceSettings.summary_comment_enabled`.
- [ ] T036 [US1] Implement the settings and workspace connection views in `apps/api/plane/app/views/git_sync.py`: `GET` and `PATCH` `/api/workspaces/{slug}/git-sync/settings/`; `GET` and `POST` `/api/workspaces/{slug}/git-sync/connections/`; `PATCH` and `DELETE` `/api/workspaces/{slug}/git-sync/connections/{id}/`; `PUT` `/connections/{id}/credentials/`; `POST` `/connections/{id}/test/`. All are gated by T025. Admin only for workspace connections. The DELETE sets status `needs_reauthorization` on linked `RepositoryLink` rows and `connection` to null (`contracts/app-api.md`). Depends on T034, T035, T025.
- [ ] T037 [US1] Create `apps/api/plane/app/urls/git_sync.py` with the routes above, include it from `apps/api/plane/app/urls/__init__.py`, and export the views from `apps/api/plane/app/views/__init__.py`. Depends on T036.
- [ ] T038 [P] [US1] Add `GitSyncWorkspaceSettings` auto-creation (disabled by default) inside the settings GET in `apps/api/plane/app/views/git_sync.py` and make sure the row is created with `enabled=false` (`data-model.md` `GitSyncWorkspaceSettings.enabled`). Depends on T036.
- [ ] T039 [US1] Add a call site in `apps/api/plane/git_sync/connections.py` that runs after a workspace connection is first created and calls `ensure_git_sync_bot(workspace)`. In US1 this helper does not exist yet, so add a stub `ensure_git_sync_bot` in `apps/api/plane/git_sync/attribution.py` that returns `None`. T084 replaces the stub with the real bot creation. Cite `data-model.md` `GitSyncWorkspaceSettings.git_sync_bot`. Depends on T034.

### Web for User Story 1

- [ ] T040 [P] [US1] Create the web service `apps/web/services/git-sync/git-sync.service.ts` extending `APIService`, same pattern as `apps/web/services/integrations/github.service.ts`. Methods for settings, connections, credentials, and test. Depends on T004.
- [ ] T041 [P] [US1] Fill the connection and settings types in `packages/types/src/git-sync.ts` (no `credentials`, `webhook_secret` or `ca_bundle` fields in read types; `webhook_secret` only in the create response type). Depends on T004.
- [ ] T042 [P] [US1] Create the MobX stores `apps/web/store/git-sync/connections.store.ts` and `apps/web/store/git-sync/settings.store.ts` (plan.md Frontend stores). Depends on T040, T041.
- [ ] T043 [US1] Create the workspace settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx`. Add the nav entry to the workspace settings navigation config next to the existing integrations entry. Hide the page from non-admins and render the feature-disabled state. Depends on T042.
- [ ] T044 [P] [US1] Create `apps/web/components/git-sync/connection-form.tsx`: provider, base URL (HTTP or HTTPS, any host and port), token or GitHub App credentials, optional CA bundle upload, using `@makeplane/propel` primitives. Depends on T041.
- [ ] T045 [P] [US1] Create `apps/web/components/git-sync/connection-test-panel.tsx` showing each check with method, URL, response status, elapsed time and body excerpt, and the overall status (FR-005). Depends on T041.
- [ ] T046 [P] [US1] Create `apps/web/components/git-sync/webhook-secret-dialog.tsx` that shows the webhook secret once after creation and never again (FR-006). Depends on T041.
- [ ] T047 [US1] Create `apps/web/components/git-sync/connections-list.tsx` listing provider, account, base URL, "connected by", status and a "credentials stored" indicator. The list never displays a secret and offers only a replace action (FR-007, FR-009, spec.md User Story 1 scenario 3). Depends on T044, T045, T046.
- [ ] T048 [P] [US1] Create the i18n namespace `packages/i18n/src/locales/en/git-sync.json` with the User Story 1 strings. `en` is the source of truth. Other locales are synced in the Polish phase. Depends on T043.
- [ ] T049 [US1] Add the non-admin state to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx`: members see no connection controls (FR-002). Depends on T043, T047.

**Checkpoint**: User Story 1 is fully functional. An admin connects and tests a self-managed host, the secret is shown once, and members are refused.

---

## Phase 4: User Story 2 - Project lead links repositories and references appear on work items (Priority: P1)

**Goal**: A project admin links a repository from a connection's repository browser. Branches, pull/merge requests and commits that mention a work-item identifier appear in that item's Development panel. Identifiers resolve across the workspace. Unlinking stops new events and keeps history.

**Independent Test**: With a connected provider, link one repository to two projects. Push a branch named `web-123-fix-login` and open a pull request whose title references `API-7`. Confirm both work items show the relevant entries in their Development panels within 30 seconds (spec.md User Story 2).

### Tests for User Story 2 ⚠️

> **Write these tests first. They must fail before the implementation tasks below.**

- [ ] T050 [P] [US2] Unit test `apps/api/plane/tests/unit/git_sync/test_matching.py`: identifiers are case-insensitive and word-bounded (`WEB-1234` and `XWEB-123` do not match `WEB-123`), cross-project resolution within the workspace, and a non-existent identifier is ignored without error (FR-015, FR-016, R6, `data-model.md` Validation rules).
- [ ] T051 [P] [US2] Unit test `apps/api/plane/tests/unit/git_sync/test_webhooks.py` with recorded fixtures: GitHub HMAC `X-Hub-Signature-256` check in constant time, GitLab `X-Gitlab-Token` check, missing header rejected, body-hash delivery id fallback when `X-Gitlab-Event-UUID` is absent, and normalization of `ping`, `create`, `pull_request`, `push`, `merge_request`, `pipeline` and `tag_push` (R4, `contracts/inbound-webhooks.md`).
- [ ] T052 [P] [US2] Contract test `apps/api/plane/tests/contract/app/test_git_sync_links_app.py`: project admin only for link, unlink and mapping edits (FR-042), `409` for an active duplicate `(project, repository)`, `400` when a mapping state is not in the project (`contracts/app-api.md`), unlink keeps Development entries (FR-013), and the repository browser truncates at 5,000 with `truncated: true`.
- [ ] T053 [P] [US2] Contract test `apps/api/plane/tests/contract/app/test_git_sync_webhook_app.py`: `202` for a new and for a duplicate verified delivery (no second row), `401` with a `rejected` log entry and no stored delivery, `404` for an unknown path token or disabled workspace, `400` for invalid JSON, `ignored` stored for unsupported types, and `413` over the size cap (`contracts/inbound-webhooks.md` Responses).
- [ ] T054 [P] [US2] Contract test `apps/api/plane/tests/contract/app/test_git_sync_development_app.py`: `GET .../issues/{issue_id}/development/` returns branches, pull requests with Draft badge, and at most 20 commits with `commits_truncated`; guests see only items they are permitted to see; items of archived or deleted projects are hidden from users who cannot see them (FR-018, FR-044, R9).
- [ ] T055 [P] [US2] Contract test `apps/api/plane/tests/contract/app/test_git_sync_flow_app.py` (first part): a verified push creates a branch reference, and a PR referencing two projects appears in both work items within the same processing run (spec.md User Story 2 scenarios 1 and 2).

### Implementation for User Story 2

- [ ] T056 [P] [US2] Create `apps/api/plane/git_sync/matching.py` with the per-workspace identifier regex from R6 `(?<![A-Za-z0-9])(?P<ident>{IDENT})-(?P<seq>\d+)(?![A-Za-z0-9])` with IGNORECASE, built once per workspace per delivery, and resolution of `Project` by identifier then `Issue` by `(project, sequence_id)`. Cite `data-model.md` `WorkItemReference.issue` and `WorkItemReference.source`. Runs on branch name, title, description and commit message.
- [ ] T057 [P] [US2] Create `apps/api/plane/git_sync/webhooks.py`: GitHub HMAC-SHA256 verification of the raw body with the decrypted `GitConnection.webhook_secret`, GitLab token comparison, delivery id from `X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, or SHA-256 of the body plus event label, and normalization into a common `ProviderEvent` (R4). Every event type in `contracts/inbound-webhooks.md` maps to a `ProviderEvent` or is marked ignored. Depends on T022.
- [ ] T058 [P] [US2] Implement repository browsing in `apps/api/plane/git_sync/providers/github.py` (`list_repositories` with search and cursor, `get_repository`) and in `apps/api/plane/git_sync/providers/gitlab.py` (`GET /api/v4/projects?membership=true&search=...&simple=true&per_page=100`). Stop at 5,000 items with `truncated`. Depends on T032, T033.
- [ ] T059 [P] [US2] Create the repository and link serializers in `apps/api/plane/app/serializers/git_sync.py`: `RepositoryLink` with `connection`, `repository` (`provider_repo_id`, `full_path`, `default_branch`, `visibility`, `web_url`), mappings (`branch_created_state_id`, `pr_opened_state_id`, `pr_ready_state_id`, `pr_merged_state_id`, `pr_closed_state_id`) and `status`. Cite `data-model.md` `RepositoryLink.status`, `RepositoryLink.connection`, `RepositoryLink.created_by`, `Repository.visibility`, `Repository.full_path`, `Repository.web_url`. Validate that each mapping state belongs to the project (FR-020). Depends on T035.
- [ ] T060 [US2] Implement the repository browser and link views in `apps/api/plane/app/views/git_sync.py`: `GET` `/connections/{id}/repositories/?search=&cursor=` (project admin or connection owner, `contracts/app-api.md`), and `GET`, `POST`, `PATCH` mappings and `DELETE` (sets `status: unlinked`) on `/api/workspaces/{slug}/projects/{project_id}/git-sync/links/`. `POST` creates or reuses the `Repository` row (FR-014) and returns `409` for an active duplicate. Depends on T058, T059, T025.
- [ ] T061 [US2] Add a `ProjectGitSyncAdmin` permission to `apps/api/plane/app/permissions/git_sync.py` that is `ProjectAdminPermission` (plus the feature gate). It gates every link write (FR-042). Depends on T025, T060.
- [ ] T062 [P] [US2] Add the connection picker endpoint `GET /api/workspaces/{slug}/projects/{project_id}/git-sync/connections/` in `apps/api/plane/app/views/git_sync.py`. It returns workspace connections and personal connections with `created_by` shown as "connected by" (FR-009, spec.md User Story 2 and User Story 6 scenario 2). Note: this route is not in `contracts/app-api.md`. Add it to that contract when implemented. Depends on T036.
- [ ] T063 [US2] Create the inbound webhook view `POST /api/git-sync/webhooks/{webhook_path_token}/` in `apps/api/plane/app/views/git_sync.py`. Use `csrf_exempt`, `authentication_classes=[]` and `permission_classes=[AllowAny]`. Read the raw body first, cap at 25 MB (413), verify with `apps/api/plane/git_sync/webhooks.py`, store `GitSyncDelivery` with `status=received` (dedupe by `(connection, provider_delivery_id)`, `data-model.md` `GitSyncDelivery.provider_delivery_id`), redact the payload before write, write an inbound `GitSyncLogEntry`, enqueue `process_git_delivery`, and return `202` without provider I/O (`contracts/inbound-webhooks.md`). Cite `data-model.md` `GitSyncDelivery.connection`, `GitSyncDelivery.event_type`, `GitSyncDelivery.payload`, `GitSyncDelivery.status`, `GitSyncDelivery.received_at`. Depends on T057, T009, T011. Also register the route in `apps/api/plane/app/urls/git_sync.py`.
- [ ] T064 [US2] Create `apps/api/plane/bgtasks/git_sync_task.py` with the Celery task `process_git_delivery(delivery_id)` on queue `git_sync`, steps 1 to 4 from `contracts/inbound-webhooks.md` Processing contract: load the delivery and return if `processed`, `ignored` or `stale`; refresh `Repository` default branch and visibility; upsert `DevelopmentItem` keyed by `(repository, kind, external_id)` with `data-model.md` `DevelopmentItem.last_event_at`, `DevelopmentItem.state`, `DevelopmentItem.ci_status`, `DevelopmentItem.author_login`, `DevelopmentItem.author_email`, `DevelopmentItem.head_branch`, `DevelopmentItem.connection`, `DevelopmentItem.web_url`; match identifiers with `apps/api/plane/git_sync/matching.py` and upsert `WorkItemReference`. Mark the delivery `processed`, or `failed` with `error` and `attempts` incremented. Cite `data-model.md` `GitSyncDelivery.status`, `GitSyncDelivery.error`, `GitSyncDelivery.attempts`, `GitSyncDelivery.processed_at`. Depends on T056, T057, T008, T009. Automation (step 5) and the summary comment (step 6) are added in US3 and US4.
- [ ] T065 [US2] Add the Development panel endpoint `GET /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/development/` in `apps/api/plane/app/views/git_sync.py`. Visibility uses the existing `IssueViewSet` queryset and guest scoping, then returns only development items linked to that work item (R9, FR-018). It returns branches, pull requests with `state` (draft badge) and `ci_status`, and at most 20 commits with `commits_truncated` (FR-017). Cite `data-model.md` `WorkItemReference.source`, `WorkItemReference.is_closing`, `DevelopmentItem.kind`, `DevelopmentItem.state`. Depends on T064.
- [ ] T066 [P] [US2] Create the Development and link serializers for the panel response in `apps/api/plane/app/serializers/git_sync.py` (`branches`, `pull_requests` with `sources` and `is_closing`, `commits`). Depends on T059.
- [ ] T067 [P] [US2] Unlink behaviour: `DELETE` on a link sets status `unlinked` and the processing step skips links that are not `active` for the project, so new events stop while `WorkItemReference` and `DevelopmentItem` rows stay as history (FR-013, `data-model.md` `RepositoryLink.status`). Implement in `apps/api/plane/git_sync/connections.py` (link helpers) or the link view. Depends on T060, T064.
- [ ] T068 [US2] Create the unit test `apps/api/plane/tests/unit/git_sync/test_process_delivery.py` for steps 1 to 4: idempotent reprocessing creates no second `DevelopmentItem` or `WorkItemReference`, a `processed` delivery is skipped, and a failure sets `failed` with `attempts` incremented (`contracts/inbound-webhooks.md`). Depends on T064.

### Web for User Story 2

- [ ] T069 [P] [US2] Add the link and repository-browser types to `packages/types/src/git-sync.ts` and the service methods in `apps/web/services/git-sync/git-sync.service.ts` (repository browse, picker, link create, mappings update, unlink, development panel). Depends on T040, T041.
- [ ] T070 [P] [US2] Create `apps/web/components/git-sync/repository-browser.tsx` with search, paging and the 5,000-item truncation notice (FR-011, `contracts/app-api.md`). Depends on T069.
- [ ] T071 [P] [US2] Create `apps/web/components/git-sync/link-form.tsx` with the connection picker (workspace and personal, "connected by"), the repository browser, and mapping selectors that list project states only (FR-020, FR-042). Depends on T069, T070.
- [ ] T072 [P] [US2] Create `apps/web/components/git-sync/link-list.tsx` showing each link's repository, connection, mappings and status (`needs_reauthorization` shown when the connection was removed). Depends on T069.
- [ ] T073 [US2] Create the project settings Git Sync tab at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx` and add its nav entry in the project settings navigation. Show a read-only view to project members who are not admins. Depends on T071, T072.
- [ ] T074 [P] [US2] Create the MobX store `apps/web/store/git-sync/links.store.ts` and the Development store `apps/web/store/git-sync/development.store.ts`. Depends on T069.
- [ ] T075 [US2] Create the Development panel widget `apps/web/components/issues/issue-detail-widgets/git-sync-development-panel.tsx` showing branches, pull requests (Draft badge, title, author, state, CI status) and the last 20 commits, each linking out. Register it with the existing issue detail widgets. Depends on T074.
- [ ] T076 [P] [US2] Add the User Story 2 strings to `packages/i18n/src/locales/en/git-sync.json`. Depends on T048.

**Checkpoint**: User Stories 1 and 2 both work. Branches, pull requests and commits appear in Development panels, and linking and unlinking work.

---

## Phase 5: User Story 3 - Engineer's Git activity attributed to the right person (Priority: P2)

**Goal**: Opening, merging, or closing a pull request, or pushing a commit with a closing keyword to the default branch, moves the referenced items to the mapped state. The change is attributed to the matched Plane member, or to the *Git Sync* bot. Re-delivered events make no second change, and Completed-group items never move.

**Independent Test**: Map "PR opened → In Review" and "PR merged → Done" for a project. Open a pull request by a member whose Plane email matches the PR author's public email and reference an item, and confirm the item moves to In Review with that member as actor. Merge it and confirm it moves to Done. Redeliver the merge event and confirm no second transition (spec.md User Story 3).

### Tests for User Story 3 ⚠️

> **Write these tests first. They must fail before the implementation tasks below.**

- [ ] T077 [P] [US3] Unit test `apps/api/plane/tests/unit/git_sync/test_closing_keywords.py`: `close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved` followed by an identifier (optional `:`) in PR titles, PR descriptions and commit messages, and no match for keywords without an identifier (FR-021, FR-022, R7).
- [ ] T078 [P] [US3] Unit test `apps/api/plane/tests/unit/git_sync/test_attribution.py`: order is personal connection (provider account id or login), then workspace member whose Plane email equals the commit author email or the PR public email, then the *Git Sync* bot. Covers a member who never connected (FR-023, SC-004).
- [ ] T079 [P] [US3] Unit test `apps/api/plane/tests/unit/git_sync/test_automation.py`: a Completed-group item is not moved (FR-025), a stale event with a timestamp older than `DevelopmentItem.last_event_at` is not applied, the same idempotency key does not create a second transition (FR-026), a draft PR does not trigger "opened" or "ready" (Edge Cases), and PR closed without merge leaves the item unchanged unless `pr_closed_state` is set (Open question 1).
- [ ] T080 [US3] Extend `apps/api/plane/tests/contract/app/test_git_sync_flow_app.py` (second part): merged PR with "Closes WEB-123" moves the item to the merged state with activity naming the actor and linking the PR; a re-delivered merge creates no second `AutomationTransition` or `IssueActivity` and sets the delivery to `ignored` (SC-005, spec.md User Story 3 scenarios 1, 2, 6). Depends on T055.

### Implementation for User Story 3

- [ ] T081 [P] [US3] Extend `apps/api/plane/git_sync/matching.py` with closing-keyword parsing that sets `WorkItemReference.is_closing` for PR titles and descriptions and for commit messages (R7). Cite `data-model.md` `WorkItemReference.is_closing`. Depends on T056.
- [ ] T082 [P] [US3] Map the normalized events to state mappings in `apps/api/plane/git_sync/automation.py`: branch created, PR opened, PR ready for review, PR merged, PR closed without merge (FR-020). Cite `data-model.md` `RepositoryLink.branch_created_state`, `RepositoryLink.pr_opened_state`, `RepositoryLink.pr_ready_state`, `RepositoryLink.pr_merged_state`, `RepositoryLink.pr_closed_state`. Apply the completed-group guard (FR-025), the staleness check against `DevelopmentItem.last_event_at`, and the idempotency key `pr:{repository_id}:{number}:{action}` or `commit:{sha}:{issue_id}` (`data-model.md` `AutomationTransition.idempotency_key`). Write `AutomationTransition` with `issue`, `development_item`, `from_state`, `to_state`, `actor`, `delivery`, and a unique `(issue, idempotency_key)` (FR-026). Depends on T012, T081.
- [ ] T083 [P] [US3] Create `apps/api/plane/git_sync/attribution.py` with the actor order from FR-023 (personal connection, then email match on `DevelopmentItem.author_email`, then the bot). Add `ensure_git_sync_bot(workspace)` that creates the `is_bot` `User` on the first workspace connection and stores it on `GitSyncWorkspaceSettings.git_sync_bot` (FR-024). Cite `data-model.md` `GitSyncWorkspaceSettings.git_sync_bot`, `RepositoryLink.bot_actor`. Depends on T005.
- [ ] T084 [US3] Wire the bot into `apps/api/plane/git_sync/connections.py`: replace the stub from T039 so the first workspace connection calls `ensure_git_sync_bot`. Also add the bot as a project admin member of each project that gains a link, in the link service from T060. Cite `data-model.md` `RepositoryLink.bot_actor`. Depends on T039, T083, T060.
- [ ] T085 [US3] Write the automated state change as an `IssueActivity` row through the existing activity path in `apps/api/plane/bgtasks/issue_activities_task.py` (or its service helper), with the actor set to the matched member or the bot and the originating PR or commit link in the verb or field detail JSON (FR-027, `data-model.md` Changes to existing models). Cite `data-model.md` `AutomationTransition.activity`. Depends on T082, T083.
- [ ] T086 [US3] Add step 5 (automation) to `process_git_delivery` in `apps/api/plane/bgtasks/git_sync_task.py`: for each matched reference, call the automation service and write `AutomationTransition`. Mark the delivery `ignored` when the transition is a duplicate and `stale` when the event is out of order (SC-005, `data-model.md` Delivery state machine). Depends on T082, T085, T064.
- [ ] T087 [US3] Extend the closing-keyword path in `apps/api/plane/bgtasks/git_sync_task.py`: when a merge event or a default-branch push carries `WorkItemReference.is_closing=true`, the automation step targets `RepositoryLink.pr_merged_state` (FR-021, FR-022). Depends on T081, T086.

**Checkpoint**: User Stories 1 to 3 work. State changes are attributed, repeats are idempotent, and Completed items are protected.

---

## Phase 6: User Story 4 - Reviewers see the referenced work items on the pull request (Priority: P2)

**Goal**: Each pull or merge request that references work items gets one summary comment that is edited in place as the title, description or referenced item states change. The list is collapsed when it has more than 10 items. A workspace admin can turn it off.

**Independent Test**: Open a pull request referencing two work items. Confirm exactly one summary comment appears with both items' details. Change one item's state in Plane and confirm the same comment is edited, not duplicated (spec.md User Story 4).

### Tests for User Story 4 ⚠️

> **Write these tests first. They must fail before the implementation tasks below.**

- [ ] T088 [P] [US4] Unit test `apps/api/plane/tests/unit/git_sync/test_summary.py`: rendering with identifier, title, state, priority, assignees and link for each item; `<details>` collapse above 10 items; the hidden marker fallback is included; an unchanged render skips the update via `GitSummaryComment.last_rendered_hash`; the debounce allows at most one update per 5 seconds per PR (FR-028 to FR-031, FR-041, R11).
- [ ] T089 [P] [US4] Contract test `apps/api/plane/tests/contract/app/test_git_sync_summary_app.py`: the summary comment toggle is admin only (`PATCH` settings), and with the toggle off no comment is posted or edited (spec.md User Story 4 scenario 4, `contracts/app-api.md` permission matrix).
- [ ] T090 [P] [US4] Unit test for comment permission failure in `apps/api/plane/tests/unit/git_sync/test_summary_permission.py`: a 403 on comment write sets `GitSummaryComment.status` to `skipped_no_permission`, logs the failure, and references and automation still run (Edge Cases, `contracts/provider-calls.md` Write permissions).

### Implementation for User Story 4

- [ ] T091 [P] [US4] Create `apps/api/plane/git_sync/summary.py`: render the comment body from `WorkItemReference` and `Issue` (identifier, title, state, priority, assignees, Plane link) and collapse the list above 10 items; add a hidden marker; a Redis `SET NX` lock per pull request gives the 5-second debounce (R11, FR-041). Cite `data-model.md` `GitSummaryComment.last_rendered_hash`, `GitSummaryComment.last_updated_at`. Depends on T056.
- [ ] T092 [P] [US4] Implement `upsert_comment` and `get_comment` in `apps/api/plane/git_sync/providers/github.py` (`POST`/`PATCH` `/repos/{full}/issues/{n}/comments`) and `apps/api/plane/git_sync/providers/gitlab.py` (`POST`/`PUT` `.../merge_requests/{iid}/notes`) per `contracts/provider-calls.md`. Depends on T058.
- [ ] T093 [US4] Create `apps/api/plane/bgtasks/git_sync_task.py` task `update_summary_comment(development_item_id)` on queue `git_sync` with an `eta` 5 seconds after the first change. It creates or edits the single comment keyed by `GitSummaryComment.external_comment_id` and writes `GitSummaryComment.status` (`active`, `skipped_no_permission` or `disabled`). It respects `GitSyncWorkspaceSettings.summary_comment_enabled` (FR-032). Cite `data-model.md` `GitSummaryComment.development_item`, `GitSummaryComment.connection`, `GitSummaryComment.external_comment_id`. Depends on T091, T092, T010.
- [ ] T094 [US4] Add step 6 to `process_git_delivery` in `apps/api/plane/bgtasks/git_sync_task.py`: schedule `update_summary_comment` when the title or description changed, or a referenced item changed state (FR-030). Depends on T093, T086.
- [ ] T095 [P] [US4] Add the summary-comment toggle to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx` as an admin-only control (FR-032) that calls `PATCH` settings from `apps/web/services/git-sync/git-sync.service.ts`. Depends on T043.
- [ ] T096 [P] [US4] Add the summary-comment strings to `packages/i18n/src/locales/en/git-sync.json`. Depends on T076.

**Checkpoint**: One summary comment per pull request is created and edited in place. The toggle works.

---

## Phase 7: User Story 5 - Create a branch or draft pull request from a work item (Priority: P2)

**Goal**: A member who can edit a work item clicks Create branch (from the default branch) or Open draft PR, using the connection the repository was linked through. Provider errors are shown and nothing is recorded as success.

**Independent Test**: On a work item in a project with a linked repository, click Create branch, then Open draft PR. Confirm the branch exists on the repository with the expected name and that the draft pull request appears in the item's Development panel (spec.md User Story 5).

### Tests for User Story 5 ⚠️

> **Write these tests first. They must fail before the implementation tasks below.**

- [ ] T097 [P] [US5] Unit test `apps/api/plane/tests/unit/git_sync/test_naming.py`: the branch is `<identifier>-<slugified-title>` (for example `web-123-fix-login-redirect`), lowercased, with punctuation removed and length capped (FR-033, spec.md Assumptions open question 3).
- [ ] T098 [P] [US5] Contract test `apps/api/plane/tests/contract/app/test_git_sync_actions_app.py`: members who can only view the work item get `403` (FR-033, FR-034); a provider `422` returns `502` with `{error, provider_status}` and creates no `DevelopmentItem` (`contracts/app-api.md`); a successful branch and draft PR create `DevelopmentItem` rows visible in the Development panel (SC-008).

### Implementation for User Story 5

- [ ] T099 [P] [US5] Create `apps/api/plane/git_sync/naming.py` (new module) with `branch_name_for(identifier, title)` that produces `<identifier>-<slugified-title>` in lowercase. Used by the branch action and by the test in T097.
- [ ] T100 [P] [US5] Implement `create_branch` in `apps/api/plane/git_sync/providers/github.py` (`POST /repos/{full}/git/refs` from the default branch SHA) and `apps/api/plane/git_sync/providers/gitlab.py` (`POST /api/v4/projects/{id}/repository/branches?branch=...&ref=default`) per `contracts/provider-calls.md`. Depends on T058.
- [ ] T101 [P] [US5] Implement `create_draft_pr` in `apps/api/plane/git_sync/providers/github.py` (`POST /repos/{full}/pulls` with `draft: true`) and `apps/api/plane/git_sync/providers/gitlab.py` (`POST /api/v4/projects/{id}/merge_requests` with the `Draft:` title prefix). Depends on T100.
- [ ] T102 [US5] Add the action views in `apps/api/plane/app/views/git_sync.py`: `POST` `.../issues/{issue_id}/git-sync/branches/` and `POST` `.../issues/{issue_id}/git-sync/draft-pulls/`. Require edit permission on the work item (FR-033, FR-034). Use the connection of `RepositoryLink.connection` (FR-035). A personal connection is used only when the link was created through it (`contracts/provider-calls.md` Write permissions). On provider failure return `502` with the provider reason and create no entry. On success create a `DevelopmentItem` (`kind=branch` or `pull_request`, `connection` set). Depends on T099, T100, T101, T064.
- [ ] T103 [P] [US5] Add the action serializers in `apps/api/plane/app/serializers/git_sync.py` for `repository_link_id` and `branch`, validating that the link is active for the work item's project. Cite `data-model.md` `RepositoryLink.status`. Depends on T059.

### Web for User Story 5

- [ ] T104 [P] [US5] Add Create branch and Open draft PR buttons to `apps/web/components/issues/issue-detail-widgets/git-sync-development-panel.tsx`, shown only when the user can edit the work item (FR-033, FR-034, spec.md User Story 5 scenario 3). Show the provider error reason on failure and show no success state for a failed call. Depends on T075.
- [ ] T105 [P] [US5] Add the action methods to `apps/web/services/git-sync/git-sync.service.ts` and `apps/web/store/git-sync/development.store.ts`. Depends on T074.
- [ ] T106 [P] [US5] Add the action strings to `packages/i18n/src/locales/en/git-sync.json`. Depends on T096.

**Checkpoint**: Create branch and Open draft PR work from a work item, and failures show the provider reason.

---

## Phase 8: User Story 6 - Personal connections for individual accounts (Priority: P3)

**Goal**: Any member connects a personal GitHub or GitLab account from their profile. A project admin can link through it, and it feeds attribution ahead of email matching. Only the owner can edit, test or remove it.

**Independent Test**: As a member, connect a personal GitLab account. As a project admin, link a repository through that personal connection. Confirm the repository is listed and events are attributed to the member (spec.md User Story 6).

### Tests for User Story 6 ⚠️

> **Write these tests first. They must fail before the implementation tasks below.**

- [ ] T107 [P] [US6] Contract test `apps/api/plane/tests/contract/app/test_git_sync_personal_app.py`: any member can create a personal connection (FR-008); only the owner can `GET`-edit, test, replace credentials or delete it, and a non-owner workspace admin is refused (spec.md User Story 6 scenario 4); the response has no credentials; personal connections have no webhook fields (`contracts/app-api.md`).
- [ ] T108 [P] [US6] Unit test `apps/api/plane/tests/unit/git_sync/test_oauth_state.py`: the OAuth `state` is signed and checked on callback, and a tampered or replayed state is rejected (`contracts/app-api.md` OAuth flow).

### Implementation for User Story 6

- [ ] T109 [US6] Add the personal connection endpoints `GET` and `POST` `/api/workspaces/{slug}/git-sync/me/connections/` in `apps/api/plane/app/views/git_sync.py`. Owner-only checks come from `apps/api/plane/app/permissions/git_sync.py`. Personal `base_url` is limited to public hosts or an explicit self-managed URL, under the same R3 rule. Cite `data-model.md` `GitConnection.kind`, `GitConnection.owner`. Depends on T036, T025.
- [ ] T110 [US6] Add the OAuth flow in `apps/api/plane/app/views/git_sync.py`: `GET` `/api/workspaces/{slug}/git-sync/me/oauth/{provider}/authorize/` returns the provider URL with a signed `state`, and `GET` `/api/git-sync/oauth/callback/` validates `state`, exchanges the code through the provider adapter (`exchange_oauth_code` added to `apps/api/plane/git_sync/providers/github.py` and `apps/api/plane/git_sync/providers/gitlab.py`), stores the connection, and redirects to the profile Connections page. Use the signed-state pattern of `plane.authentication`. Depends on T109, T108.
- [ ] T111 [P] [US6] Add personal-owner update and delete to `apps/api/plane/app/views/git_sync.py` (`PATCH`, `PUT` credentials, `DELETE`, `POST` test) for `kind=personal` rows, refusing everyone except `GitConnection.owner`. Depends on T109.
- [ ] T112 [US6] Make attribution step 1 use personal connections in `apps/api/plane/git_sync/attribution.py`: match `GitConnection.account_id` or `GitConnection.account_login` to the event actor for `kind=personal` connections (FR-023, spec.md User Story 6 scenario 3). Depends on T083, T110.

### Web for User Story 6

- [ ] T113 [P] [US6] Add a Connections page to the profile settings at `apps/web/app/(all)/settings/profile/[profileTabId]/page.tsx`. Locate the profile tab configuration and register a `connections` tab there. Depends on T042.
- [ ] T114 [P] [US6] Create `apps/web/components/git-sync/personal-connections-list.tsx` showing the member's own connections with provider, account name and status, with edit and remove actions shown to the owner only (FR-008, FR-009). Depends on T041, T042.
- [ ] T115 [P] [US6] Add the personal connection strings to `packages/i18n/src/locales/en/git-sync.json`. Depends on T106.

**Checkpoint**: Personal connections work end to end and feed attribution.

---

## Phase 9: User Story 7 - Admins see and replay sync activity (Priority: P3)

**Goal**: Admins open a Git Sync log of inbound deliveries and outbound provider calls, with secrets never shown. Project admins see only their project's entries. Admins can replay an inbound delivery without duplicating state. Entries older than 30 days are not listed.

**Independent Test**: Trigger a pull request event and a failed provider call. Confirm both appear in the log with required fields, that the token is absent from every entry, and that replaying the inbound delivery reprocesses it without duplicating state changes (spec.md User Story 7).

### Tests for User Story 7 ⚠️

> **Write these tests first. They must fail before the implementation tasks below.**

- [ ] T116 [P] [US7] Contract test `apps/api/plane/tests/contract/app/test_git_sync_log_app.py`: workspace admin sees all entries; project admin sees only entries for their project (FR-043); members get `403`; entries older than 30 days are excluded (spec.md User Story 7 scenario 3); the payload appears only on the inbound detail view (`contracts/app-api.md` Entry shape); no entry contains a token (FR-046, SC-006).
- [ ] T117 [P] [US7] Contract test `apps/api/plane/tests/contract/app/test_git_sync_replay_app.py`: replay returns `202`, re-enqueues the stored delivery, and is idempotent (no duplicate references, transitions or summary edits, FR-038, SC-005); a project admin may replay only when every link for the repository in that project is theirs.
- [ ] T118 [P] [US7] Unit test `apps/api/plane/tests/unit/git_sync/test_sweep_failed_deliveries.py`: `sweep_failed_deliveries` retries `failed` deliveries with backoff and does not drop them (Edge Cases, R5).

### Implementation for User Story 7

- [ ] T119 [US7] Add the log endpoints in `apps/api/plane/app/views/git_sync.py`: `GET` `/api/workspaces/{slug}/git-sync/log/?kind=&result=&cursor=` (workspace admin) and `GET` `/api/workspaces/{slug}/projects/{project_id}/git-sync/log/?kind=&result=&cursor=` (project admin), 30-day window, and `GET` `.../log/{entry_id}/` returning the payload for inbound entries only. Cite `data-model.md` `GitSyncLogEntry.kind`, `GitSyncLogEntry.result`, `GitSyncLogEntry.created_at`. Depends on T011, T025.
- [ ] T120 [P] [US7] Create the log serializers in `apps/api/plane/app/serializers/git_sync.py` matching the entry shape in `contracts/app-api.md` (inbound `event_type`, `delivery_id`, `repository`; outbound `method`, `url`, `request_headers`, `response_status`, `response_headers`, `duration_ms`, `response_body_excerpt`, `result`, `error`). Depends on T035.
- [ ] T121 [US7] Add the replay endpoint `POST /api/workspaces/{slug}/git-sync/log/{delivery_id}/replay/` in `apps/api/plane/app/views/git_sync.py`. Allowed for workspace admins, or project admins when all the delivery's repository links in that project are theirs. It sets `GitSyncDelivery.status` back to `received` and enqueues `process_git_delivery` (FR-038, `contracts/inbound-webhooks.md` Replay). Cite `data-model.md` `GitSyncDelivery.status`, `GitSyncDelivery.attempts`. Depends on T119, T064.
- [ ] T122 [US7] Create the Celery task `sweep_failed_deliveries` in `apps/api/plane/bgtasks/git_sync_task.py` (queue `git_sync`). It picks up `failed` deliveries with `attempts` below the limit, uses backoff, and re-enqueues `process_git_delivery` (R5, `contracts/inbound-webhooks.md` step 7). Depends on T064.
- [ ] T123 [P] [US7] Make `apps/api/plane/app/views/git_sync.py` write an inbound `GitSyncLogEntry` with `result` `rejected` for failed signature checks and `result` `retry` or `failed` for processing failures, all with secrets redacted (FR-036, FR-045). Depends on T063, T064.

### Web for User Story 7

- [ ] T124 [P] [US7] Add the log types and service methods to `packages/types/src/git-sync.ts` and `apps/web/services/git-sync/git-sync.service.ts`. Depends on T069.
- [ ] T125 [P] [US7] Create `apps/web/components/git-sync/sync-log/sync-log-table.tsx` with the workspace log for admins and the project log for project admins, and filters for kind and result. Depends on T124.
- [ ] T126 [P] [US7] Create `apps/web/components/git-sync/sync-log/sync-log-entry-detail.tsx` showing method, URL, request and response headers, status, duration, the first 2 KB of the body and, for inbound entries, the redacted payload, plus a replay action for admins (FR-038). Depends on T124.
- [ ] T127 [US7] Add the workspace log page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/log/page.tsx` and a project log tab on `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx`. Depends on T125, T126, T073.
- [ ] T128 [P] [US7] Add the log strings to `packages/i18n/src/locales/en/git-sync.json`. Depends on T115.

**Checkpoint**: The sync log works for both scopes and replay is idempotent.

---

## Phase 10: User Story 8 - Existing GitHub integration users are migrated (Priority: P3)

**Goal**: A workspace with a legacy GitHub integration is migrated on the first visit to Git Sync settings. Each legacy repository mapping becomes a repository link on the same project, the credentials become a workspace connection, and the legacy page shows a read-only notice.

**Independent Test**: In a workspace with a legacy GitHub integration and linked repositories, open Git Sync settings. Confirm the repository is linked to the same project, the connection is listed, and the legacy page shows the read-only notice (spec.md User Story 8).

### Tests for User Story 8 ⚠️

> **Write these tests first. They must fail before the implementation tasks below.**

- [ ] T129 [P] [US8] Unit test `apps/api/plane/tests/unit/git_sync/test_legacy_migration.py`: row counts match for every `GithubRepository` and `GithubRepositorySync`; running it twice creates nothing new (idempotent); a credential that cannot be decrypted creates the connection as `needs_reauthorization` and drops no link (FR-047, SC-009, R10).

### Implementation for User Story 8

- [ ] T130 [US8] Create `apps/api/plane/git_sync/legacy.py` with `migrate_legacy_github(workspace)`, run in one transaction: create one workspace `GitConnection` from the legacy `WorkspaceIntegration` credentials re-encrypted with `apps/api/plane/git_sync/crypto.py`; create one `Repository` per `GithubRepository` keyed by host and repository id (FR-014); create one `RepositoryLink` per `GithubRepositorySync` on the same project; write `GitSyncMigration` with `status` and `summary`; set `GitSyncWorkspaceSettings.legacy_migrated_at`. Read the legacy tables from `apps/api/plane/db/models/integration/github.py` directly, not the dead legacy endpoints (research.md Findings). Cite `data-model.md` `GitSyncMigration.workspace`, `GitSyncMigration.legacy_integration`, `GitSyncMigration.status`, `GitSyncMigration.summary`, `GitSyncMigration.completed_at`, `GitSyncWorkspaceSettings.legacy_migrated_at`. Depends on T013, T016, T009.
- [ ] T131 [US8] Trigger the migration on the first `GET` of `/api/workspaces/{slug}/git-sync/settings/` in `apps/api/plane/app/views/git_sync.py` and return the `legacy` block (`present`, `migrated_at`, `status`, `read_only_notice`) from `contracts/app-api.md`. Depends on T130, T036.
- [ ] T132 [P] [US8] Add the read-only notice to the legacy integration page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx` pointing to Git Sync, with no legacy settings changeable (FR-048). Depends on T043.
- [ ] T133 [P] [US8] Add the legacy notice strings to `packages/i18n/src/locales/en/git-sync.json`. Depends on T128.

**Checkpoint**: All user stories are implemented. Legacy workspaces keep their repositories.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Retention, scheduling, locales, quality gates and validation across all stories

- [ ] T134 [P] Create `apps/api/plane/git_sync/retention.py` (plan.md Design summary): delete `GitSyncLogEntry` rows older than 30 days (FR-046) and `DevelopmentItem` commit records with no project link older than 90 days (Open question 4, R13). Cite `data-model.md` `GitSyncLogEntry.created_at`, `DevelopmentItem.last_event_at`.
- [ ] T135 [P] Create the unit test `apps/api/plane/tests/unit/git_sync/test_retention.py` for the 30-day log and 90-day unlinked commit cleanup (plan.md Test plan, R12, R13). Depends on T134.
- [ ] T136 Add the Celery task `cleanup_git_sync_retention` to `apps/api/plane/bgtasks/git_sync_task.py`, calling `retention.py`. Depends on T134.
- [ ] T137 [P] Create the management command `apps/api/plane/db/management/commands/git_sync_register_schedules.py` that registers `sweep_failed_deliveries` (every 5 minutes) and `cleanup_git_sync_retention` (daily) as `django_celery_beat` periodic tasks (plan.md Background work). Depends on T122, T136.
- [ ] T138 [P] Locale parity: translate `packages/i18n/src/locales/en/git-sync.json` into every other locale under `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check --ci`. Depends on T133.
- [ ] T139 [P] Copyright audit: confirm every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`). List any missing and add the header. Depends on T001 to T137.
- [ ] T140 Backend quality gates: run `cd apps/api && uv run ruff check .` and `uv run ruff format --check .` with `apps/api/ruff.toml`, and confirm `uv lock --check` passes after the PyJWT addition. Depends on T001 to T137.
- [ ] T141 Backend test run: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit` and then the full suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`. Record the output. Depends on T140.
- [ ] T142 Web quality gates: run `pnpm fix:format`, `pnpm check:lint`, `pnpm check:types` and `pnpm check` from the repository root. Confirm web tests run through the package's supported tooling (`apps/web/package.json` declares no test script, plan.md Testing). Depends on T075, T104, T113, T127, T132, T138.
- [ ] T143 [P] Secret leakage check (SC-006): scan every settings, connection, log and delivery response, and the database rows, for `credentials`, `webhook_secret` and token values after save. Add the check to `apps/api/plane/tests/contract/app/test_git_sync_connections_app.py` (from T030) and `apps/api/plane/tests/contract/app/test_git_sync_log_app.py` (from T116). Depends on T141.
- [ ] T144 [P] Performance check: confirm the Development panel responds under 500 ms for a work item with 50 references (plan.md Performance Goals, quickstart.md). Record the measurement in `apps/api/plane/tests/contract/app/test_git_sync_development_app.py` (from T054). Depends on T065.
- [ ] T145 Run the quickstart validation in `specs/001-git-sync-integration/quickstart.md` scenarios 1 to 9 on a staging instance with GitLab self-managed and GitHub, and record the outcome. Depends on T141.
- [ ] T146 Confirm the R3 SSRF relaxation with the security review before GA (plan.md Risks, research R3, status REVIEW). Record the decision in `specs/001-git-sync-integration/plan.md` Risks table. This is a human gate and is not a code change. Depends on T145.
- [ ] T147 Update `contracts/app-api.md` for the picker route added in T062 and any endpoint changed during implementation, so the contract matches the code. Depends on T062.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start now.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **User Stories (Phases 3 to 10)**: All depend on Foundational. Priority order is P1 (US1, US2), then P2 (US3, US4, US5), then P3 (US6, US7, US8). US2 needs US1's connections. US3 needs US2's linking and processing. US4 and US5 need US2's Development panel and processing. US6 needs US1's connections. US7 needs US2's deliveries. US8 needs US1's settings page.
- **Polish (Final Phase)**: Depends on all stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency.
- **US2 (P1)**: Needs US1 connections, because repository browsing and linking go through a connection.
- **US3 (P2)**: Needs US2 linking and processing.
- **US4 (P2)**: Needs US2 processing and US3 transitions (the comment reflects state).
- **US5 (P2)**: Needs US2 Development panel and link records.
- **US6 (P3)**: Needs US1 connection endpoints. Attribution (US3) uses personal connections.
- **US7 (P3)**: Needs US2 deliveries and processing.
- **US8 (P3)**: Needs US1 settings page.

### Within Each User Story

- Tests come before implementation, and must fail first.
- Models (Phase 2) before services. Services before endpoints. Endpoints before web.
- Web tasks come after their backend endpoints and the shared types and service.
- The story is complete before the next priority starts.

### Shared-file ordering

Several tasks change the same file and therefore run in sequence, not in parallel:
- `apps/api/plane/app/views/git_sync.py`: T036, T038, T060, T062, T063, T065, T102, T109, T110, T111, T119, T121, T123, T131
- `apps/api/plane/bgtasks/git_sync_task.py`: T064, T086, T087, T093, T094, T122, T136
- `apps/api/plane/git_sync/providers/github.py` and `gitlab.py`: T032, T033, T058, T092, T100, T101, T110
- `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx`: T043, T049, T095
- `packages/i18n/src/locales/en/git-sync.json`: T048, T076, T096, T106, T115, T128, T133

### Parallel Opportunities

- Setup: T002, T003, T004 run in parallel.
- Foundational models: T005 to T013 run in parallel (different files). T014 and T015 follow.
- Foundational encryption and HTTP: T016, T017, T018 in parallel; then T019, T020 and T021 as listed.
- Within each story, test tasks marked [P] run in parallel, and so do the provider and serializer tasks marked [P].

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together (different files):
Task: "T028 Unit test for provider connection checks in apps/api/plane/tests/unit/git_sync/test_provider_verify.py"
Task: "T029 Unit test for connection test verdict in apps/api/plane/tests/unit/git_sync/test_connection_test.py"
Task: "T030 Contract test in apps/api/plane/tests/contract/app/test_git_sync_connections_app.py"
Task: "T031 Contract test in apps/api/plane/tests/contract/app/test_git_sync_settings_app.py"

# Then the provider and serializer tasks in parallel:
Task: "T032 GitHub checks in apps/api/plane/git_sync/providers/github.py"
Task: "T033 GitLab checks in apps/api/plane/git_sync/providers/gitlab.py"
Task: "T035 Connection serializers in apps/api/plane/app/serializers/git_sync.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational). This is the blocking step.
2. Complete Phase 3 (US1): an admin can connect and test a self-managed host, with the secret shown once.
3. Stop and validate US1 with its independent test.

### Incremental Delivery

1. Foundation plus US1: connections (MVP).
2. Add US2: repository links and the Development panel. This is the first real user value.
3. Add US3 and US4: automation attribution and the summary comment.
4. Add US5: create branch and draft PR.
5. Add US6, US7 and US8: personal connections, sync log and replay, legacy migration.
6. Each story is deployable behind the per-workspace feature flag (FR-049, R8). Beta workspaces are enabled with `git_sync_enable`.

### Scope notes

- The feature flag stays off by default (T005, T026). Enable beta workspaces only after US2 and US3 pass the quickstart checks (T145).
- The legacy `github_*` tables are read-only (T130). Rollback disables the flag. Tables are not dropped.
- Open question 2 (draft PRs in the Development panel) and open question 3 (branch-name templates) are v1 gaps recorded in the spec. No task hides draft PRs or adds templates.
