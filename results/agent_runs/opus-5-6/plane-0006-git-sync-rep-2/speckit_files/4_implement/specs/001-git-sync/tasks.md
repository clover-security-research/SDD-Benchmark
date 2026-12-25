# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and SC-003, SC-005, SC-006 and SC-007 are defined as test outcomes. `apps/web` and `apps/admin` have no test runner, so frontend logic that needs tests lives in `packages/services` (research R23).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as an increment.

## Format: `- [ ] ID [P?] [Story?] Description`

- **[P]**: Can run in parallel: it touches different files and depends on no unfinished task in the same group
- **[Story]**: The user story the task belongs to (US1–US9)

## Conventions for every task

- **Paths** are relative to the repository root. `R4` means section R4 of [research.md](./research.md). `FR-` and `SC-` numbers are in [spec.md](./spec.md).
- **Field constraints** are defined only in [data-model.md](./data-model.md). A reference such as "data-model.md `GitConnection.status`" means: implement that field exactly as defined there.
- **New `.py`, `.ts` and `.tsx` files** start with the `COPYRIGHT.txt` header.
- **Backend tests** are named `test_git_sync_*.py`, so `pytest -k git_sync` selects them. Provider HTTP is mocked at the `GitSyncHttpClient` boundary.
- **Server-side lookups** always go through the workspace and project in the path. A miss is `404` (FR-062).
- **User-facing text** goes in `packages/i18n/src/locales/en/git-sync.json`. Each story ends with a task that translates its new keys, using the `translate` skill.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Empty packages, settings and test data that later tasks fill in

- [X] T001 Create the backend packages with `__init__.py` files: `apps/api/plane/git_sync/`, `apps/api/plane/git_sync/providers/`, `apps/api/plane/db/models/git_sync/`, `apps/api/plane/app/views/git/`, `apps/api/plane/tests/unit/git_sync/`
- [X] T002 [P] Register the `git-sync` namespace in `packages/i18n/src/constants/namespaces.ts` and create `git-sync.json` with the same initial keys in every folder of `packages/i18n/src/locales/`; `pnpm --filter=@plane/i18n sync:check` passes
- [X] T003 [P] Read the optional, comma-separated `GIT_SYNC_BLOCKED_HOSTS` in `apps/api/plane/settings/common.py`. Add it, commented out, to `apps/api/.env.example`, with a note that it covers Plane addresses a container cannot discover, such as the host's LAN address (R3)
- [X] T004 [P] Add recorded webhook payloads and API responses, with invented names and no real tokens, in `apps/api/plane/tests/unit/git_sync/fixtures/github/` and `apps/api/plane/tests/unit/git_sync/fixtures/gitlab/`, covering every event listed in [contracts/webhooks.md](./contracts/webhooks.md), a fork PR, and a GitLab push with more than 20 commits

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, secret storage, the outbound client, the workspace switch and the shared API and frontend scaffolding

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model

- [X] T005 [P] Create `GitWorkspaceSettings`, `GitProjectSettings` and `GitAuditLog` in `apps/api/plane/db/models/git_sync/config.py`. Constrained fields, each per its definition in data-model.md: `GitWorkspaceSettings.workspace`, `GitWorkspaceSettings.is_enabled`, `GitWorkspaceSettings.is_comment_enabled`, `GitWorkspaceSettings.default_state_mappings`, `GitWorkspaceSettings.bot_user`, `GitWorkspaceSettings.legacy_migrated_at`, `GitProjectSettings.project`, `GitProjectSettings.show_unlinked_references`, `GitAuditLog.actor`, `GitAuditLog.action`, `GitAuditLog.object_type`, `GitAuditLog.object_id`, `GitAuditLog.before`, `GitAuditLog.after`
- [X] T006 [P] Create `GitConnection`, `GitConnectionSecret` and `GitConnectionAllowedRepository`, with the three partial unique constraints on `GitConnection`, in `apps/api/plane/db/models/git_sync/connection.py`. Constrained fields, each per its definition in data-model.md: `GitConnection.provider`, `GitConnection.kind`, `GitConnection.owner`, `GitConnection.name`, `GitConnection.base_url`, `GitConnection.server_key`, `GitConnection.auth_type`, `GitConnection.account_external_id`, `GitConnection.account_name`, `GitConnection.account_type`, `GitConnection.app_id`, `GitConnection.installation_external_id`, `GitConnection.ca_bundle`, `GitConnection.allows_insecure_http`, `GitConnection.repository_access`, `GitConnection.status`, `GitConnection.status_reason`, `GitConnection.webhook_mode`, `GitConnection.webhook_external_id`, `GitConnection.token_expires_at`, `GitConnection.last_checked_at`, `GitConnection.last_delivery_at`, `GitConnectionSecret.connection`, `GitConnectionSecret.kind`, `GitConnectionSecret.encrypted_value`, `GitConnectionAllowedRepository.connection`, `GitConnectionAllowedRepository.external_id`, `GitConnectionAllowedRepository.full_name`, `GitConnectionAllowedRepository.shared_by`, `GitConnectionAllowedRepository.installation_external_id`
- [X] T007 [P] Create `GitProviderAccount` in `apps/api/plane/db/models/git_sync/account.py`. Constrained fields, each per its definition in data-model.md: `GitProviderAccount.server_key`, `GitProviderAccount.external_id`, `GitProviderAccount.username`, `GitProviderAccount.display_name`, `GitProviderAccount.avatar_url`, `GitProviderAccount.is_bot`, `GitProviderAccount.suggested_member`, `GitProviderAccount.suggestion_reason`, `GitProviderAccount.mapped_member`, `GitProviderAccount.mapped_by`, `GitProviderAccount.mapped_at`
- [X] T008 [P] Create `GitRepository` and `GitRepositoryLink` in `apps/api/plane/db/models/git_sync/repository.py`. Constrained fields, each per its definition in data-model.md: `GitRepository.connection`, `GitRepository.external_id`, `GitRepository.server_key`, `GitRepository.full_name`, `GitRepository.name`, `GitRepository.web_url`, `GitRepository.default_branch`, `GitRepository.visibility`, `GitRepository.access_status`, `GitRepository.installation_external_id`, `GitRepository.webhook_external_id`, `GitRepository.last_checked_at`, `GitRepositoryLink.repository`, `GitRepositoryLink.state_branch_created`, `GitRepositoryLink.state_pr_opened`, `GitRepositoryLink.state_pr_ready`, `GitRepositoryLink.state_pr_merged`, `GitRepositoryLink.state_pr_closed`, `GitRepositoryLink.needs_attention`, `GitRepositoryLink.allow_outside_contributor_events`, `GitRepositoryLink.allow_public_details`, `GitRepositoryLink.public_details_confirmed_by`, `GitRepositoryLink.public_details_confirmed_at`, `GitRepositoryLink.show_drafts`, `GitRepositoryLink.confirmed_at`
- [X] T009 [P] Create `GitBranch`, `GitPullRequest`, `GitCommit` and `GitWorkItemReference`, with the "exactly one source" check constraint, in `apps/api/plane/db/models/git_sync/activity.py`. Constrained fields, each per its definition in data-model.md: `GitBranch.repository`, `GitBranch.name`, `GitBranch.web_url`, `GitBranch.head_sha`, `GitBranch.is_deleted`, `GitBranch.incarnation`, `GitBranch.created_by_account`, `GitPullRequest.repository`, `GitPullRequest.number`, `GitPullRequest.external_id`, `GitPullRequest.title`, `GitPullRequest.web_url`, `GitPullRequest.head_branch`, `GitPullRequest.base_branch`, `GitPullRequest.head_sha`, `GitPullRequest.state`, `GitPullRequest.is_draft`, `GitPullRequest.ci_status`, `GitPullRequest.author`, `GitPullRequest.merged_by`, `GitPullRequest.is_outside_contributor`, `GitPullRequest.provider_created_at`, `GitPullRequest.provider_updated_at`, `GitPullRequest.merged_at`, `GitPullRequest.closed_at`, `GitPullRequest.skipped_reference_count`, `GitCommit.repository`, `GitCommit.sha`, `GitCommit.message_headline`, `GitCommit.web_url`, `GitCommit.author_name`, `GitCommit.author_email`, `GitCommit.pushed_by`, `GitCommit.committed_at`, `GitWorkItemReference.issue`, `GitWorkItemReference.branch`, `GitWorkItemReference.pull_request`, `GitWorkItemReference.commit`, `GitWorkItemReference.locations`, `GitWorkItemReference.is_closing`, `GitWorkItemReference.is_linked_project`
- [X] T010 [P] Create `GitAutomationRun` (not soft-deletable) and `GitActionRequest` in `apps/api/plane/db/models/git_sync/automation.py`. Constrained fields, each per its definition in data-model.md: `GitAutomationRun.issue`, `GitAutomationRun.source_type`, `GitAutomationRun.source_key`, `GitAutomationRun.event`, `GitAutomationRun.occurrence_key`, `GitAutomationRun.event_received_at`, `GitAutomationRun.result`, `GitAutomationRun.skip_reason`, `GitAutomationRun.from_state`, `GitAutomationRun.to_state`, `GitAutomationRun.activity`, `GitActionRequest.link`, `GitActionRequest.issue`, `GitActionRequest.requested_by`, `GitActionRequest.action`, `GitActionRequest.branch_name`, `GitActionRequest.status`, `GitActionRequest.error_code`
- [X] T011 [P] Create `GitPullRequestComment` in `apps/api/plane/db/models/git_sync/comment.py`. Constrained fields, each per its definition in data-model.md: `GitPullRequestComment.server_key`, `GitPullRequestComment.repository_external_id`, `GitPullRequestComment.number`, `GitPullRequestComment.link`, `GitPullRequestComment.external_id`, `GitPullRequestComment.body_hash`, `GitPullRequestComment.audience`, `GitPullRequestComment.dirty_at`, `GitPullRequestComment.posted_at`, `GitPullRequestComment.edit_count`, `GitPullRequestComment.last_error`
- [X] T012 [P] Create `GitEventDelivery` and `GitProviderCall`, with the listed indexes including the partial one, in `apps/api/plane/db/models/git_sync/log.py`. Constrained fields, each per its definition in data-model.md: `GitEventDelivery.connection`, `GitEventDelivery.repository`, `GitEventDelivery.delivery_key`, `GitEventDelivery.event_type`, `GitEventDelivery.headers`, `GitEventDelivery.payload`, `GitEventDelivery.status`, `GitEventDelivery.error`, `GitEventDelivery.attempts`, `GitEventDelivery.received_at`, `GitEventDelivery.processed_at`, `GitEventDelivery.replayed_by`, `GitEventDelivery.replayed_at`, `GitProviderCall.connection`, `GitProviderCall.repository`, `GitProviderCall.delivery`, `GitProviderCall.actor`, `GitProviderCall.method`, `GitProviderCall.url`, `GitProviderCall.request_headers`, `GitProviderCall.response_headers`, `GitProviderCall.status_code`, `GitProviderCall.duration_ms`, `GitProviderCall.response_excerpt`, `GitProviderCall.error_code`, `GitProviderCall.is_body_withheld`, `GitProviderCall.has_item_details`
- [X] T013 [P] Add data-model.md `IssueActivity.origin` and data-model.md `IssueActivity.origin_data` in `apps/api/plane/db/models/issue.py`, and data-model.md `BotTypeEnum.GIT_SYNC` in `apps/api/plane/db/models/user.py`
- [X] T014 Export all 18 models from `apps/api/plane/db/models/git_sync/__init__.py` and `apps/api/plane/db/models/__init__.py`, then run `uv run python manage.py makemigrations db -n git_sync` in `apps/api` to create `apps/api/plane/db/migrations/0126_git_sync.py` and rewrite `apps/api/migrations_lockfile.txt`. Confirm the `issue_activities` columns are nullable with no database default (depends on T005–T013)
- [X] T015 Add factories for the Git Sync models to `apps/api/plane/tests/factories.py`, and test every unique, partial-unique and check constraint, and that `workspace` is present on every table, in `apps/api/plane/tests/unit/git_sync/test_git_sync_models.py` (depends on T014)

### Tests for the trust boundaries ⚠️

> Write these first and confirm they fail before implementing the modules below

- [X] T016 [P] Test strict encryption in `apps/api/plane/tests/unit/git_sync/test_git_sync_secrets.py`: round trip; `SecretUnavailable` for empty input, a wrong key and corrupt data; the existing `encrypt_data`/`decrypt_data` are unchanged; cached tokens are encrypted in Redis and expire 5 minutes early
- [X] T017 [P] Test the address and origin rules in `apps/api/plane/tests/unit/git_sync/test_git_sync_policy.py` with a patched `getaddrinfo`: every row of the address table in [contracts/outbound-http.md](./contracts/outbound-http.md) on self-managed and Cloud, IPv6-embedded addresses, a mix of allowed and refused addresses, Plane's own services, last-known addresses kept when resolution fails, permitted-host list, and base URLs with user info, query or fragment
- [X] T018 [P] Test the client in `apps/api/plane/tests/unit/git_sync/test_git_sync_http.py`: address re-checked on each redirect, page and retry (DNS rebinding); cross-origin redirect and next link refused, naming the target and without sending credentials; 3-redirect, 10 MB and timeout limits; CA bundle applied to that request only; no ambient proxy; one recorded call per attempt. Include the import guard: no module in `plane/git_sync/`, `plane/bgtasks/git_sync_task.py`, `plane/app/views/git/` or `plane/api/views/git.py` other than `http.py` imports `requests`, `httpx` or `urllib` request functions
- [X] T019 [P] Test redaction in `apps/api/plane/tests/unit/git_sync/test_git_sync_redaction.py`: header allow-list, masked URL parameters and user info, known token formats and the connection's own secrets, a secret straddling the 2 KB cut, and no bodies for `CallPurpose.CREDENTIALS` or response body for `CallPurpose.OWNER_BROWSE`
- [X] T020 [P] Test the token bucket, two-task semaphore and expiring locks in `apps/api/plane/tests/unit/git_sync/test_git_sync_ratelimit.py`, including that one connection's limit does not affect another
- [X] T021 [P] Test the instance API in `apps/api/plane/tests/contract/app/test_git_sync_instance_app.py`: write-only keys return `value: ""` with `is_set` in `GET`, `PATCH` and the cached response; an empty `PATCH` leaves them unchanged; an encryption failure is a visible error; the workspace switch accepts `true`, `false` and `null` and is limited to instance admins

### Shared backend

- [X] T022 [P] Add `encrypt_secret`, `decrypt_secret` and `SecretUnavailable` to `apps/api/plane/license/utils/encryption.py`, leaving the existing helpers unchanged (R4)
- [X] T023 [P] Add an optional address validator and optional CA data to `apps/api/plane/utils/ip_address.py` and `apps/api/plane/utils/url_security.py`. Existing callers behave as before: `apps/api/plane/tests/unit/bg_tasks/test_url_security.py` and `apps/api/plane/tests/unit/bg_tasks/test_ssrf_advisories.py` pass unmodified
- [X] T024 [P] Implement header, URL and body redaction in `apps/api/plane/git_sync/redaction.py` per "What is recorded" in [contracts/outbound-http.md](./contracts/outbound-http.md)
- [X] T025 [P] Implement the atomic Redis token bucket (50/s per connection), the two-task semaphore and named locks in `apps/api/plane/git_sync/ratelimit.py` (R7)
- [X] T026 Add the `GIT_SYNC_*` keys from [contracts/app-api.md](./contracts/app-api.md) to `apps/api/plane/utils/instance_config_variables/extended.py`. Make the marked ones write-only in `apps/api/plane/license/api/serializers/configuration.py` and `apps/api/plane/license/api/views/configuration.py`, seed them with `encrypt_secret` in `apps/api/plane/license/management/commands/configure_instance.py`, and add a strict reader to `apps/api/plane/license/utils/instance_value.py` that works for both values of `SKIP_ENV_VAR` (depends on T022)
- [X] T027 Implement `OutboundPolicy`, base URL normalization, `server_key` and Plane's own address list (60-second refresh) in `apps/api/plane/git_sync/policy.py` (R3; depends on T003, T023, T026)
- [X] T028 Implement storing, reading and hard-deleting `GitConnectionSecret` rows and the encrypted Redis token cache in `apps/api/plane/git_sync/secrets.py` (depends on T022, T014)
- [X] T029 Implement `GitSyncHttpClient`, `CallPurpose` and `ProviderResponse` in `apps/api/plane/git_sync/http.py`, following the eight steps and the limits in [contracts/outbound-http.md](./contracts/outbound-http.md) in order. Write a redacted `GitProviderCall` row whatever the outcome, even if the surrounding transaction rolls back (depends on T027, T024, T025, T028)
- [X] T030 [P] Define the `GitProvider` interface, frozen dataclasses, exceptions and a provider registry in `apps/api/plane/git_sync/providers/base.py` per [contracts/provider-interface.md](./contracts/provider-interface.md)
- [X] T031 Implement `is_enabled(workspace)`, `is_usable(connection)` and `record_audit(...)` in `apps/api/plane/git_sync/connections.py`, and `is_operational(link)` in `apps/api/plane/git_sync/links.py`, evaluated from the database on every call. They apply data-model.md `GitWorkspaceSettings.is_enabled`, data-model.md `GitConnection.status`, data-model.md `GitRepository.access_status` and data-model.md `GitConnection.repository_access`. Cover each reason for refusal in `apps/api/plane/tests/unit/git_sync/test_git_sync_usability.py` (depends on T014, T028)
- [X] T032 Add `GET`/`PATCH /api/instances/workspaces/<workspace_id>/git-sync/` in `apps/api/plane/license/api/views/workspace.py` and `apps/api/plane/license/urls.py`, and the command `apps/api/plane/db/management/commands/set_git_sync.py` (R17; depends on T031)
- [X] T033 Expose booleans for "github.com App configured" and "GitLab OAuth configured", never the values, in the instance response in `apps/api/plane/license/api/views/instance.py` and in `packages/types/src/instance/base.ts`, so the UI can show unconfigured providers as unavailable (FR-064; depends on T026)
- [X] T034 Create the shared view base in `apps/api/plane/app/views/git/base.py` (feature-off `403 GIT_SYNC_DISABLED`, `{error, error_code}` format, workspace- and project-scoped lookups), an empty `apps/api/plane/app/serializers/git.py`, and `apps/api/plane/app/urls/git.py` included from `apps/api/plane/app/urls/__init__.py` (depends on T031)
- [X] T035 Create `apps/api/plane/bgtasks/git_sync_task.py` with a shared wrapper (switch check, semaphore, retries that reschedule and honour `Retry-After`, `401` → `needs_reauth`), and add it to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` (R7; depends on T025, T031)
- [X] T036 [P] Keep the OAuth callback's query string out of logs: in `RequestLoggerMiddleware` in `apps/api/plane/middleware/logger.py`, and in the server access log enabled by `apps/api/bin/docker-entrypoint-api.sh`, through a logging filter configured in `apps/api/plane/settings/`. Test both in `apps/api/plane/tests/unit/middleware/test_git_sync_callback_logging.py`

### Shared frontend

- [X] T037 [P] Add TypeScript types for every request, response, status and error code in [contracts/app-api.md](./contracts/app-api.md) in `packages/types/src/git-sync/`, exported from `packages/types/src/index.ts`
- [X] T038 Create the `GitSyncService` base and barrel in `packages/services/src/git-sync/`, exported from `packages/services/src/index.ts` (depends on T037)
- [X] T039 Create the root Git Sync store in `apps/web/store/git-sync/`, register it in `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-git-sync.ts` (depends on T038)

**Checkpoint**: Foundation ready. Migration applies, existing webhook SSRF tests pass, and nothing can reach a provider except through `http.py`

---

## Phase 3: User Story 1 - See development work on the work item (Priority: P1) 🎯 MVP

**Goal**: A workspace admin connects gitlab.com or github.com, a project admin links a repository, and branches, PRs and commits appear on the items they mention

**Independent Test**: Connect a gitlab.com group, link one repository, open a merge request titled "Fix login redirect (WEB-123)", and see it on `WEB-123` within 30 seconds (quickstart scenario 1)

### Tests for User Story 1 ⚠️

- [X] T040 [P] [US1] Test identifier and closing-keyword parsing in `apps/api/plane/tests/unit/git_sync/test_git_sync_references.py`: case, token boundaries, `web-123-fix`, `UTF-8`, numbers over 9 digits, the cap of 50, the 256 KB scan limit, and `Fixes WEB-1, WEB-2` closing only `WEB-1` (R10)
- [X] T041 [P] [US1] Test both providers against the fixtures in `apps/api/plane/tests/unit/git_sync/test_git_sync_providers.py`: `verify_delivery`, `delivery_key` (including two GitLab hooks sharing an Event-UUID), `parse_event`, pagination, the 5,000 limit, write-access rules and error mapping
- [X] T042 [P] [US1] Test inbound webhooks in `apps/api/plane/tests/contract/app/test_git_sync_webhooks_app.py`: identical `401` for unknown, removed, missing-secret and wrong-secret cases with nothing stored; `202`, `400`, `413` and `429`; duplicates; redelivery of a failed row; no anonymous throttle; one row per bound github.com connection; with the feature off, a delivery is acknowledged but not processed
- [X] T043 [P] [US1] Test the installation flow in `apps/api/plane/tests/contract/app/test_git_sync_oauth_app.py`: state is single-use, expires, and is bound to session, user, workspace, provider and purpose; the current role is re-checked; an installation the user can access but not administer is refused with `403 INSTALLATION_NOT_ADMINISTERED`; the redirect target is fixed
- [X] T044 [P] [US1] Test connections in `apps/api/plane/tests/contract/app/test_git_sync_connections_app.py`: every role, cross-workspace IDs, explicit `repository_access`, no secret in any response, generated webhook secret returned once, failed encryption fails the save, and removal erasing secrets, rejecting deliveries and stopping links
- [X] T045 [P] [US1] Test links in `apps/api/plane/tests/contract/app/test_git_sync_links_app.py`: roles, a connection from another workspace, a repository outside the selected list, narrowing the list stops links, request-supplied repository details ignored, `ALREADY_LINKED`, and history kept after unlinking
- [X] T046 [P] [US1] Test ingestion in `apps/api/plane/tests/unit/git_sync/test_git_sync_ingest.py`: duplicate and out-of-order events, removed references, renamed project identifier, unlinked-project references only with write access, `show_unlinked_references`, stale CI status, branch re-creation, commits kept only if they reference an item, and isolation between two workspaces and between two connections to one repository
- [X] T047 [P] [US1] Test the panel in `apps/api/plane/tests/contract/app/test_git_sync_panel_app.py` and `apps/api/plane/tests/contract/api/test_git_sync_public_api.py`: restricted guest refused as for the item, 20-commit limit, merged duplicates, hidden drafts, matching bodies in both APIs, and link creation through v1 with the same checks and errors

### Backend for User Story 1

- [X] T048 [P] [US1] Implement `GitLabProvider` in `apps/api/plane/git_sync/providers/gitlab.py`: checks and identity, repositories, webhook registration with the group → project → manual fallback, verification by token or signing token, event parsing, CI status, write access, and commits through the compare API (up to 250) when a push lists fewer than its total (R6, R10, R11)
- [X] T049 [P] [US1] Implement `GitHubProvider` for github.com in `apps/api/plane/git_sync/providers/github.py`: App JWT, cached installation tokens, the origins listed in [contracts/provider-interface.md](./contracts/provider-interface.md), HMAC-SHA256 verification only, event parsing, CI status, write access and commit listing
- [X] T050 [P] [US1] Implement identifier and closing-keyword parsing and single-query resolution in `apps/api/plane/git_sync/references.py` (R10)
- [X] T051 [US1] Implement the authorization state, PKCE, code exchange and server-side installation list for `purpose=workspace_install` in `apps/api/plane/git_sync/oauth.py`. Keep only installations the user administers and discard the user token (R8; depends on T049)
- [X] T052 [US1] Implement create, test, credential replacement, webhook secret rotation, repository access and removal in `apps/api/plane/git_sync/connections.py`, each with an audit entry. Validate data-model.md `GitConnection.base_url` and require an explicit data-model.md `GitConnection.repository_access`. Task-specific narrowing: accept only `https` here, and refuse any change of `base_url`, until T075 and T074 add the safe paths (depends on T048, T051)
- [X] T053 [US1] Implement available repositories, link creation, update and removal in `apps/api/plane/git_sync/links.py`. Fetch the repository from the provider at creation, register the project webhook when `webhook_mode` is `project`, and set data-model.md `GitRepositoryLink.confirmed_at` for links created by a project admin (FR-022 to FR-025; depends on T052)
- [X] T054 [US1] Implement `apps/api/plane/git_sync/ingest.py`: update snapshots under a row lock and reject older data using data-model.md `GitPullRequest.provider_updated_at`; upsert `GitProviderAccount` rows; rebuild references; return the events that occurred. Set data-model.md `GitPullRequest.is_outside_contributor` from the provider's answer, cached for 10 minutes. Handle repository renames, default branch, visibility and loss of access (R5, R11, R12; depends on T050, T053)
- [X] T055 [US1] Implement the two webhook views in `apps/api/plane/app/views/git/webhook.py` with routes in `apps/api/plane/app/urls/git.py`, following the order of work in [contracts/webhooks.md](./contracts/webhooks.md), with a dummy verification for unknown connections and headers redacted before insert (depends on T048, T049)
- [X] T056 [US1] Add `process_git_delivery` to `apps/api/plane/bgtasks/git_sync_task.py`, queued on commit and always using the original receipt time; a sweep that re-queues deliveries pending for more than 60 seconds; and a 15-minute check of linked repositories. Schedule both in `apps/api/plane/celery.py` (depends on T054, T055)
- [X] T057 [P] [US1] Delete `GitEventDelivery` and `GitProviderCall` rows older than 30 days, daily, in `apps/api/plane/bgtasks/cleanup_task.py` and `apps/api/plane/celery.py`, with a test in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_cleanup.py` (FR-056)
- [X] T058 [US1] Implement the shared panel query, with duplicates merged across connections and links, in `apps/api/plane/git_sync/panel.py` (depends on T054)
- [X] T059 [US1] Implement the connection, test, rotation, browse, repository-access and authorization endpoints and the OAuth callback in `apps/api/plane/app/views/git/connection.py` and `apps/api/plane/app/views/git/authorization.py`, with explicit serializer fields in `apps/api/plane/app/serializers/git.py` and routes in `apps/api/plane/app/urls/git.py`. Limit tests to 10 per minute per user. The test reports `success`, `wrong_token`, `unreachable`, `destination_not_permitted` and `unexpected_response`; T076 adds the rest (depends on T052)
- [X] T060 [US1] Implement available repositories, links, project settings and `development/` in `apps/api/plane/app/views/git/link.py` and `apps/api/plane/app/views/git/work_item.py`, using `issue_hidden_from_guest`, with serializers in `apps/api/plane/app/serializers/git.py` and routes in `apps/api/plane/app/urls/git.py` (depends on T058, T059)
- [X] T061 [US1] Implement the v1 endpoints in `apps/api/plane/api/views/git.py`, `apps/api/plane/api/serializers/git.py` and `apps/api/plane/api/urls/git.py`, exported from each package's `__init__.py` and documented with `drf-spectacular`, calling the same `links.py` and `panel.py` functions (depends on T060)

### Frontend for User Story 1

- [X] T062 [P] [US1] Add connection, link and panel calls to `packages/services/src/git-sync/`, with URL-safety, panel-merging and poll-interval helpers tested in `packages/services/src/git-sync/helpers.test.ts`
- [X] T063 [US1] Add the connection, link and development stores in `apps/web/store/git-sync/` (depends on T062)
- [X] T064 [P] [US1] Create the god-mode page in `apps/admin/app/(all)/(dashboard)/git-sync/` with the github.com App settings (secret fields show "Saved" and "Replace") and the per-workspace switch. Add its route to `apps/admin/app/routes.ts` and its menu item to `apps/admin/hooks/use-sidebar-menu/core.ts`
- [X] T065 [P] [US1] Add the Git Sync tabs to `packages/types/src/settings.ts`, `packages/constants/src/settings/workspace.ts`, `packages/constants/src/settings/project.ts` and the sidebar icons in `apps/web/components/settings/workspace/sidebar/item-icon.tsx` and `apps/web/components/settings/project/sidebar/item-icon.tsx`, and both routes to `apps/web/app/routes/core.ts`
- [X] T066 [US1] Build the workspace page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/` and `apps/web/components/git-sync/connections/`: list (read-only for members), add, test, replace credentials, remove, one-time webhook secret or manual instructions, repository access with the FR-014 explanation, and unconfigured providers shown as unavailable (depends on T063, T065)
- [X] T067 [US1] Build the project page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/` and `apps/web/components/git-sync/links/`: repository search, multi-link with the FR-024 notice, unlink, show drafts, show unlinked references, and link status with who can fix it (depends on T063, T065)
- [X] T068 [US1] Build the Development section in `apps/web/components/issues/issue-detail-widgets/development/`. Add `development` to `TWorkItemWidgets` in `packages/types/src/issues/issue.ts` and mount it in `apps/web/components/issues/issue-detail-widgets/issue-detail-widget-collapsibles.tsx`. Provider text is plain text; poll every 5 s while visible and focused, otherwise every 60 s (depends on T063)
- [X] T069 [US1] Translate this story's keys into every `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill (depends on T064, T066, T067, T068)

**Checkpoint**: User Story 1 works on its own and can be demonstrated as the MVP

---

## Phase 4: User Story 2 - Connect a Git server on a private network (Priority: P1)

**Goal**: A self-managed admin connects an internal GitLab or GitHub Enterprise Server with no host change, and the test says what is wrong when it fails

**Independent Test**: On default self-managed Plane, connect a GitLab server on a private address with an internal certificate authority, and link a repository (quickstart scenario 2)

### Tests for User Story 2 ⚠️

- [X] T070 [P] [US2] Test private servers in `apps/api/plane/tests/contract/app/test_git_sync_private_server_app.py`: private address accepted on self-managed and refused on Cloud; metadata, Plane and backing-service addresses refused with nothing sent; changed `base_url` without credentials → `400 CREDENTIALS_REQUIRED` with nothing sent; HTTP only with `accept_insecure_http` on self-managed; invalid CA bundle refused; permitted-host list enforced
- [X] T071 [P] [US2] Test that each `diagnosis` value in [contracts/app-api.md](./contracts/app-api.md) is produced by its own cause, with a masked excerpt of at most 2 KB, in `apps/api/plane/tests/unit/git_sync/test_git_sync_diagnosis.py`
- [X] T072 [P] [US2] Test GHES in `apps/api/plane/tests/unit/git_sync/test_git_sync_ghes.py`: API root `<base_url>/api/v3`, App JWT from the connection's key, installation listing, and deliveries with a different `installation.id` ignored

### Implementation for User Story 2

- [X] T073 [US2] Support GitHub Enterprise Server in `apps/api/plane/git_sync/providers/github.py`, taking the App ID, private key and webhook secret from the connection (R8)
- [X] T074 [US2] Accept GHES App credentials, a CA bundle and confirmed unencrypted HTTP in `apps/api/plane/git_sync/connections.py` and `apps/api/plane/app/serializers/git.py`. Validate data-model.md `GitConnection.app_id`, data-model.md `GitConnection.ca_bundle` and data-model.md `GitConnection.allows_insecure_http`. A GHES rotation takes the new secret and returns nothing (depends on T073)
- [X] T075 [US2] Allow `base_url` changes in `apps/api/plane/git_sync/connections.py` only when new credentials are in the same request. Check this before any request is sent, and delete the old secrets and cached tokens (FR-008; depends on T074)
- [X] T076 [US2] Complete the diagnosis for wrong path, sign-in redirect, proxy error page and certificate error in `apps/api/plane/git_sync/connections.py`, returning one result each for the version and account checks (FR-010; depends on T075)
- [X] T077 [US2] Extend the form in `apps/web/components/git-sync/connections/` with base URL, GHES fields, CA upload, the unencrypted-HTTP warning, credential re-entry when the URL changes, and a test-result panel. Its help text names the refused destinations: a server sharing Plane's address, `100.64.0.0/10`, and networks that require an outbound proxy (depends on T076)
- [X] T078 [P] [US2] Add the permitted-host list to `apps/admin/app/(all)/(dashboard)/git-sync/`
- [X] T079 [US2] Translate this story's keys into every `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill (depends on T077, T078)

**Checkpoint**: Private GitLab and GHES servers work with default configuration

---

## Phase 5: User Story 3 - Work items move by themselves, credited to the right person (Priority: P1)

**Goal**: PR events and closing commits move items to mapped states, once, credited to the account that acted

**Independent Test**: Map *PR opened → In Review* and *PR merged → Done*, open and merge a PR naming an item, and check state and activity after each step (quickstart scenario 3)

### Tests for User Story 3 ⚠️

- [X] T080 [P] [US3] Test automation in `apps/api/plane/tests/unit/git_sync/test_git_sync_automation.py`: every occurrence key in R12; duplicate, concurrent, replayed and out-of-order events; two connections to one repository; a later manual change wins; quick successive events both apply; a failed transaction can be retried; mentions in a description do not move items; unlinked projects, archived, draft, triage, *Completed* and *Cancelled* items; deleted or missing mapped state; closing commits only on the default branch
- [X] T081 [P] [US3] Test attribution in `apps/api/plane/tests/unit/git_sync/test_git_sync_attribution.py`: the order in FR-043; forged commit author name and email never used; email matching only for github.com and gitlab.com; inactive people, guests and non-members fall back to the bot; the bot cannot sign in, has no memberships and is absent from member lists and counts
- [X] T082 [P] [US3] Test in `apps/api/plane/tests/unit/git_sync/test_git_sync_outside_contributors.py` that for outside contributors, and when write access cannot be determined, only *PR merged* moves items
- [X] T083 [P] [US3] Test mappings, workspace defaults and account mapping in `apps/api/plane/tests/contract/app/test_git_sync_automation_app.py`: a state from another project gives `INVALID_STATE`, a member from another workspace is refused, roles are enforced, and changes are audited

### Backend for User Story 3

- [X] T084 [P] [US3] Implement actor resolution, member suggestions and lazy creation of the bot in `apps/api/plane/git_sync/attribution.py`. The bot fills data-model.md `GitWorkspaceSettings.bot_user` and has a synthetic email, an unusable password and no memberships (R13)
- [X] T085 [US3] Resolve and validate workspace defaults and link mappings in `apps/api/plane/git_sync/links.py`. Defaults use data-model.md `GitWorkspaceSettings.default_state_mappings`; soft-deleted states count as cleared and set data-model.md `GitRepositoryLink.needs_attention` (R18)
- [X] T086 [US3] Implement `apps/api/plane/git_sync/automation.py`: in one transaction, lock the item, check the R12 conditions, save through `Issue.save()`, and write the run row and the `IssueActivity` with `origin="git_sync"`. Fill data-model.md `IssueActivity.origin_data` with only the listed keys. For outside contributors act only on *PR merged*, unless data-model.md `GitRepositoryLink.allow_outside_contributor_events` is set (depends on T084, T085)
- [X] T087 [US3] Run automation from `process_git_delivery` in `apps/api/plane/bgtasks/git_sync_task.py`. After commit, queue `notifications` with `subscriber=False` for the bot, and `model_activity`, as a manual edit does (FR-042; depends on T086)
- [X] T088 [US3] Implement `git/settings/`, `git/accounts/` and `git/accounts/bulk-map/` in `apps/api/plane/app/views/git/settings.py`, and accept `state_mappings` in the link endpoints in `apps/api/plane/app/views/git/link.py` and `apps/api/plane/api/views/git.py`, with serializers and routes (depends on T085)

### Frontend for User Story 3

- [X] T089 [US3] Add state mappings to `apps/web/components/git-sync/links/` and workspace defaults to `apps/web/components/git-sync/settings/` (depends on T088)
- [X] T090 [US3] Build the accounts page, with suggestions and bulk confirm, in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/accounts/` and `apps/web/components/git-sync/accounts/`, with its route in `apps/web/app/routes/core.ts` (depends on T088)
- [X] T091 [P] [US3] Add `origin` and `origin_data` to `packages/types/src/issues/activity/issue_activity.ts` and show "moved WEB-123 to Done via !482", plus the provider account when the bot acted, in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/state.tsx`
- [X] T092 [US3] Translate this story's keys into every `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill (depends on T089, T090, T091)

**Checkpoint**: Items move once per event, and no commit author field can influence who is credited

---

## Phase 6: User Story 4 - Ticket context on the PR (Priority: P2)

**Goal**: One comment per workspace on each PR lists its items, stays current, and shows only what its audience may see

**Independent Test**: In a private linked repository open a PR referencing two items, edit it and change an item's state, and confirm one comment is edited in place; in a public repository confirm details are absent (quickstart scenario 4)

### Tests for User Story 4 ⚠️

- [X] T093 [P] [US4] Test every cell of the FR-047 table in `apps/api/plane/tests/unit/git_sync/test_git_sync_comments.py`, plus: unknown visibility treated as public; visibility re-read before each post; wider audience deletes before re-posting; nothing posted if deletion fails; one comment under concurrency and after a crash between posting and saving; comment deleted at the provider; two linking connections; more than 10 items collapsed; no references left; comment switch off; unconfirmed links
- [X] T094 [P] [US4] Test `neutralize_markdown` in `apps/api/plane/tests/unit/git_sync/test_git_sync_text.py` with mentions, `#1`, `!1`, quick actions, HTML, images, links, `GH-1`, line breaks and Markdown tables
- [X] T095 [P] [US4] Test in `apps/api/plane/tests/unit/git_sync/test_git_sync_comment_triggers.py` that title, state, priority, assignee, deletion, state rename, project identifier, link setting and visibility changes each mark the right comments dirty, that changes are batched for 5 seconds, and that Plane's own comment events cause no loop

### Implementation for User Story 4

- [X] T096 [P] [US4] Implement `neutralize_markdown` and the title variant in `apps/api/plane/git_sync/text.py` (R15)
- [X] T097 [P] [US4] Implement `find_own_comment`, `create_comment`, `update_comment` and `delete_comment` in `apps/api/plane/git_sync/providers/github.py` and `apps/api/plane/git_sync/providers/gitlab.py`
- [X] T098 [US4] Implement audience rules, consistent link selection, rendering and posting in `apps/api/plane/git_sync/comments.py`. Record data-model.md `GitPullRequestComment.audience` as posted, and flag the recorded calls with data-model.md `GitProviderCall.has_item_details` when they carry item details (R14; depends on T096, T097)
- [X] T099 [US4] Add the 5-second batched comment task to `apps/api/plane/bgtasks/git_sync_task.py`, and mark comments dirty after ingestion and when the 15-minute check finds a visibility change (depends on T098)
- [X] T100 [US4] Mark comments dirty from `apps/api/plane/bgtasks/issue_activities_task.py`, and on state renames and project identifier changes in `apps/api/plane/app/views/state/base.py`, `apps/api/plane/app/views/project/base.py`, `apps/api/plane/api/views/state.py` and `apps/api/plane/api/views/project.py`. A failure here must not affect the original edit (depends on T099)
- [X] T101 [US4] Handle data-model.md `GitRepositoryLink.allow_public_details` with `confirm_audience` in `apps/api/plane/git_sync/links.py` and `apps/api/plane/app/views/git/link.py`, returning `409 CONFIRMATION_REQUIRED` on a mismatch with current visibility. Handle data-model.md `GitWorkspaceSettings.is_comment_enabled` in `apps/api/plane/app/views/git/settings.py`. Add contract tests in `apps/api/plane/tests/contract/app/test_git_sync_public_details_app.py` (FR-048, FR-051; depends on T098)
- [X] T102 [US4] Add the public-details confirmation to `apps/web/components/git-sync/links/` and the comment switch to `apps/web/components/git-sync/settings/` (depends on T101)
- [X] T103 [US4] Translate this story's keys into every `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill (depends on T102)

**Checkpoint**: One current comment per workspace and PR; no item details in a non-private repository without consent

---

## Phase 7: User Story 5 - Outside contributors' PRs count (Priority: P2)

**Goal**: Contributors' PRs show on the right item and close it on merge, without letting strangers move the plan

**Independent Test**: From a fork, by an account without write access, open a PR with `Closes SDK-88` in a public linked repository, then merge it as a maintainer (quickstart scenario 5)

### Tests for User Story 5 ⚠️

- [X] T104 [P] [US5] Test the whole flow with fork fixtures in `apps/api/plane/tests/contract/app/test_git_sync_outside_contributor_app.py`: listed and marked without a state change; merge moves the item, credited to the maintainer; an unlinked-project item and a non-existent one give identical results in the panel, comment and API; the per-link option enables the other events; only project admins can change it

### Implementation for User Story 5

- [X] T105 [US5] Accept data-model.md `GitRepositoryLink.allow_outside_contributor_events` in the link endpoints, with an audit entry, in `apps/api/plane/app/views/git/link.py` and `apps/api/plane/app/serializers/git.py`, and close any gap T104 finds in `apps/api/plane/git_sync/ingest.py`
- [X] T106 [US5] Show the outside-contributor marker in `apps/web/components/issues/issue-detail-widgets/development/`, and the per-link option with a warning that anyone can open a PR in `apps/web/components/git-sync/links/` (depends on T105)
- [X] T107 [US5] Translate this story's keys into every `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill (depends on T106)

**Checkpoint**: Stories 1–5 are complete, which is the minimum for the Cloud beta

---

## Phase 8: User Story 6 - Start work from the item (Priority: P2)

**Goal**: Members create a correctly named branch and a draft PR from the work item

**Independent Test**: On an item in a linked project use *Create branch*, push a commit, use *Open draft PR*, and confirm both at the provider and in the panel (quickstart scenario 6)

### Tests for User Story 6 ⚠️

- [X] T108 [P] [US6] Test both actions in `apps/api/plane/tests/contract/app/test_git_sync_actions_app.py`: roles, including a guest who created the item; a link of another project; `409` without `confirmed` in non-private repositories, using visibility read at that moment; invalid or unprefixed names; title without the identifier; `BRANCH_EXISTS`, `NO_COMMITS`, `DRAFTS_NOT_SUPPORTED`, `PROVIDER_REJECTED` and `PROVIDER_UNREACHABLE`; a timed-out creation is not repeated blindly; the echoed event is credited to the requesting member without duplicates

### Implementation for User Story 6

- [X] T109 [P] [US6] Implement `create_branch` and `create_draft_pull_request` in `apps/api/plane/git_sync/providers/github.py` and `apps/api/plane/git_sync/providers/gitlab.py`
- [X] T110 [US6] Implement `apps/api/plane/git_sync/actions.py`: suggested name and text, the publication check, a `GitActionRequest` committed before the provider call and moved through data-model.md `GitActionRequest.status`, and the branch or PR stored from the response. Neutralize Plane text with `plane/git_sync/text.py` and name the member in the PR description and Plane activity (R19; depends on T109)
- [X] T111 [US6] Match events caused by Plane's own App or token to their `GitActionRequest` and credit the member in `apps/api/plane/git_sync/attribution.py` (R13; depends on T110)
- [X] T112 [US6] Implement `git/branch/`, `git/draft-pr/` and `can_create` in `apps/api/plane/app/views/git/work_item.py`, with serializers in `apps/api/plane/app/serializers/git.py` and routes in `apps/api/plane/app/urls/git.py` (depends on T110)
- [X] T113 [US6] Add *Create branch* and *Open draft PR*, with repository choice and an editable preview marked as public, to `apps/web/components/issues/issue-detail-widgets/development/`. One click suffices for a private repository when the project has one link (depends on T112)
- [X] T114 [US6] Translate this story's keys into every `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill (depends on T113)

**Checkpoint**: Both actions work and cannot publish item text without confirmation

---

## Phase 9: User Story 7 - Connect a personal account (Priority: P3)

**Goal**: Members connect their own account for attribution, and can share single repositories with the workspace

**Independent Test**: Connect a personal account; attribution works while no one else can browse it. Share one repository; a project admin can link only that one (quickstart scenario 7)

### Tests for User Story 7 ⚠️

- [X] T115 [P] [US7] Test personal connections in `apps/api/plane/tests/contract/app/test_git_sync_personal_app.py`: guests refused; identity from the provider only; no token kept after `personal_connect`; one owner per provider account and workspace; nothing offered before sharing; `CONSENT_REQUIRED`; workspace admins can remove but not browse, test, share or edit; use stops at once on withdrawal, removal, deactivation (including by `.update()`) and demotion to guest; deliveries reach only shared repositories
- [X] T116 [P] [US7] Test in `apps/api/plane/tests/unit/git_sync/test_git_sync_token_refresh.py` that concurrent refreshes use one rotated token and that the hourly task erases tokens of owners who no longer qualify

### Implementation for User Story 7

- [X] T117 [US7] Add `personal_connect` and `personal_share`, with the scopes in R9 and token revocation after identification, to `apps/api/plane/git_sync/oauth.py`, for github.com and the configured GitLab host
- [X] T118 [US7] Implement personal connections, sharing and withdrawal in `apps/api/plane/git_sync/connections.py`. Enforce data-model.md `GitConnection.owner` and data-model.md `GitConnectionAllowedRepository.shared_by`, record audit entries, and offer shared repositories with their owner in `apps/api/plane/git_sync/links.py` (depends on T117)
- [X] T119 [US7] Support user tokens, with refresh under a Redis lock, in `apps/api/plane/git_sync/secrets.py`, `apps/api/plane/git_sync/providers/github.py` and `apps/api/plane/git_sync/providers/gitlab.py` (depends on T118)
- [X] T120 [US7] Route github.com events to personal connections only for shared repositories in `apps/api/plane/app/views/git/webhook.py`, use the personal match first in `apps/api/plane/git_sync/attribution.py`, and add the hourly token-expiry task to `apps/api/plane/bgtasks/git_sync_task.py` and `apps/api/plane/celery.py` (depends on T119)
- [X] T121 [US7] Implement the shared-repository endpoints and personal rules for listing, browsing, testing and removal in `apps/api/plane/app/views/git/connection.py` and `apps/api/plane/app/views/git/authorization.py`, with routes in `apps/api/plane/app/urls/git.py` (depends on T118)
- [X] T122 [US7] Build the *Git accounts* page in `apps/web/components/settings/profile/content/pages/git-accounts/` with a workspace selector, connect, share with the consent text in [contracts/ui.md](./contracts/ui.md), and remove. Register the tab in `packages/types/src/settings.ts`, `packages/constants/src/settings/profile.ts`, `apps/web/components/settings/profile/content/pages/index.ts` and `apps/web/components/settings/profile/sidebar/item-categories.tsx` (depends on T121)
- [X] T123 [US7] Show the owner of shared repositories in the picker and "needs attention" reasons in `apps/web/components/git-sync/links/` (depends on T121)
- [X] T124 [P] [US7] Add the GitLab host and OAuth application settings to `apps/admin/app/(all)/(dashboard)/git-sync/`
- [X] T125 [US7] Translate this story's keys into every `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill (depends on T122, T123, T124)

**Checkpoint**: Personal accounts help attribution and expose nothing their owner did not share

---

## Phase 10: User Story 8 - Find out why something did not sync (Priority: P3)

**Goal**: Admins see deliveries and provider calls, diagnose failures and replay a delivery

**Independent Test**: Cause one failed delivery and one failed provider call, diagnose both from the log, and replay the delivery (quickstart scenario 8)

### Tests for User Story 8 ⚠️

- [X] T126 [P] [US8] Test the log in `apps/api/plane/tests/contract/app/test_git_sync_log_app.py`: filters; payloads only in detail; project admins limited to their links' repositories since linking, with bodies containing item details withheld; owner-browse calls without content; replay limited to workspace admins, using current links and settings, and producing no duplicate state change, activity, notification or comment

### Implementation for User Story 8

- [X] T127 [US8] Implement the workspace and project log endpoints in `apps/api/plane/app/views/git/sync_log.py`, with serializers in `apps/api/plane/app/serializers/git.py` and routes in `apps/api/plane/app/urls/git.py`. Apply data-model.md `GitProviderCall.is_body_withheld` and data-model.md `GitProviderCall.has_item_details`
- [X] T128 [US8] Implement replay through `process_git_delivery` with the original receipt time in `apps/api/plane/app/views/git/sync_log.py`, filling data-model.md `GitEventDelivery.replayed_by` and data-model.md `GitEventDelivery.replayed_at` (FR-059; depends on T127)
- [X] T129 [US8] Build the log page, filters, detail drawer and replay in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/log/` and `apps/web/components/git-sync/sync-log/`, with its route in `apps/web/app/routes/core.ts`, and reuse it on the project page. Excerpts are inert text (depends on T128)
- [X] T130 [US8] Translate this story's keys into every `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill (depends on T129)

**Checkpoint**: Failures can be diagnosed from the log, and replays are safe

---

## Phase 11: User Story 9 - Move off the legacy integration (Priority: P3)

**Goal**: Legacy workspaces keep their repositories and issue links, with no surprise activity

**Independent Test**: Migrate a workspace holding legacy repositories, issue syncs and comments, and compare before and after (quickstart scenario 9)

### Tests for User Story 9 ⚠️

- [X] T131 [P] [US9] Test migration in `apps/api/plane/tests/unit/git_sync/test_git_sync_legacy.py`: repeated and concurrent runs; Slack rows untouched; `needs_reauth` and unconfirmed results; no automation, comment or activity; issue links without duplicates; comments left in place; plaintext credentials gone; everything rolled back if encryption fails; `--dry-run` changes nothing

### Implementation for User Story 9

- [X] T132 [US9] Implement the idempotent per-workspace migration in `apps/api/plane/git_sync/legacy.py`, guarded by a row lock and data-model.md `GitWorkspaceSettings.legacy_migrated_at` (R20)
- [X] T133 [US9] Run it from `GET git/settings/` in `apps/api/plane/app/views/git/settings.py`, a daily task in batches of 20 in `apps/api/plane/bgtasks/git_sync_task.py` and `apps/api/plane/celery.py`, and `apps/api/plane/db/management/commands/migrate_legacy_git_sync.py` with `--dry-run` and a count of unmigrated workspaces (depends on T132)
- [X] T134 [US9] Implement `links/<link_id>/confirm/`, which sets data-model.md `GitRepositoryLink.confirmed_at`, in `apps/api/plane/app/views/git/link.py`. Re-activate a migrated connection in place when the same installation is authorized again in `apps/api/plane/git_sync/connections.py`. Add tests in `apps/api/plane/tests/contract/app/test_git_sync_confirm_app.py` (depends on T132)
- [X] T135 [US9] Replace `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx` with the read-only banner, stop its call to the missing `/api/integrations/`, add its route to `apps/web/app/routes/core.ts`, and add the confirm step for migrated links to `apps/web/components/git-sync/links/` (depends on T134)
- [X] T136 [US9] Translate this story's keys into every `packages/i18n/src/locales/<lang>/git-sync.json` with the `translate` skill (depends on T135)

**Checkpoint**: Every legacy workspace is migrated, whether or not its admin opens the page

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks and reporting that span all stories

- [X] T137 [P] Add the FR-067 metrics, as counts and durations only, to `apps/api/plane/license/bgtasks/telemetry_metrics.py`, tested in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_metrics.py` (R22)
- [X] T138 [P] Add a secret sweep in `apps/api/plane/tests/contract/app/test_git_sync_secret_sweep_app.py`: marker values in every secret field, then no marker in any Git Sync endpoint response, database column, log record or recorded call (SC-006)
- [X] T139 [P] Add a parametrized test over every Git Sync route in `apps/api/plane/tests/contract/app/test_git_sync_permissions_app.py`: wrong role, other workspace, other project, and feature off (FR-062, FR-063)
- [X] T140 [P] Check query counts for the panel, webhook views and log lists in `apps/api/plane/tests/contract/app/test_git_sync_query_counts_app.py`, and measure acknowledgement under 1 second with a 5 MB delivery (FR-029)
- [ ] T141 Settle the four items in R24 against live servers, and correct `apps/api/plane/git_sync/providers/`, `apps/api/plane/git_sync/oauth.py` and the minimum-version message in `apps/api/plane/git_sync/connections.py` where an assumption was wrong. **Partly done**: see the results in R24. No GitHub App or GHES server was available, so items 1–3 rest on GitHub's documentation and the GHES minimum version is unconfirmed
- [X] T142 Run the "Automated checks" in `specs/001-git-sync/quickstart.md` and fix every failure, including `makemigrations --check`, `pnpm check` and the i18n sync check
- [X] T143 Run scenarios 1–10 in `specs/001-git-sync/quickstart.md` on a local stack and fix what fails, including the event-to-panel times in SC-002 (depends on T141, T142)

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: needs Setup; blocks every story
- **User stories (Phases 3–11)**: need Foundational, plus the stories below
- **Polish (Phase 12)**: needs every story that will ship

### User story dependencies

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | — |
| US2 (P1) | US1 | Extends connections and the GitHub provider |
| US3 (P1) | US1 | Acts on ingested events and links |
| US4 (P2) | US1; T088 from US3 for T101 | Needs references and links; the comment switch uses the settings endpoint |
| US5 (P2) | US1, US3, US4 | Covers panel, automation and comment together |
| US6 (P2) | US1; US3 for T111; T096 from US4 | Needs links and the panel; text safety is shared |
| US7 (P3) | US1; US3 for T120 | Extends the authorization flow and attribution |
| US8 (P3) | US1 | Reads the log rows; its replay test covers US3 and US4 when present |
| US9 (P3) | US1; T088 from US3 | Creates connections and links; triggered by the settings endpoint |

```text
Setup → Foundational → US1 ─┬─ US2
                            ├─ US3 ─┬─ US5 (also US4)
                            │       ├─ US6 (also T096 from US4)
                            │       ├─ US7
                            │       └─ US9
                            ├─ US4 (also T088 from US3)
                            └─ US8
```

The safety rule for outside contributors (FR-040) is in T086, not US5, so automation never ships without it.

### Within each story

Write the tests and see them fail, then providers and services, then endpoints, then the UI, then translations.

### Files shared between stories

Teams working on different stories in parallel will meet in `apps/api/plane/app/urls/git.py`, `apps/api/plane/app/serializers/git.py`, `apps/api/plane/git_sync/connections.py`, `apps/api/plane/git_sync/links.py`, `apps/api/plane/git_sync/providers/`, `apps/api/plane/bgtasks/git_sync_task.py`, `apps/api/plane/celery.py`, `apps/web/app/routes/core.ts` and the `git-sync.json` files. Merge these often.

---

## Parallel Examples

| Phase | Tasks that can run together |
|---|---|
| Setup | T002, T003, T004 |
| Foundational: models | T005–T013 |
| Foundational: tests | T016–T021 |
| Foundational: modules | T022, T023, T024, T025, T030, T036, T037 |
| US1 | Tests T040–T047; then T048, T049, T050, T057, T062, T064, T065 |
| US2 | Tests T070–T072; T078 beside the backend tasks |
| US3 | Tests T080–T083; T084 and T091 |
| US4 | Tests T093–T095; T096 and T097 |
| US5 | T104 beside US2 or US8 work |
| US6 | T108 and T109 |
| US7 | Tests T115 and T116; T124 |
| US8 | T126 beside T131 |
| US9 | T131 beside T126 |
| Polish | T137, T138, T139, T140 |

After US1, a team of three can take US2 + US8, US3 + US7, and US4 + US6, then meet at US5 and US9.

---

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational.
2. Complete US1 and validate it with quickstart scenario 1.
3. Stop and demonstrate. The feature is off by default on Cloud, so an incomplete version stays hidden behind the workspace switch.

### Incremental delivery

1. **US2 and US3** complete the P1 scope.
2. **US4 and US5** reach the Cloud beta minimum in the plan (2027-03-15).
3. **US6 to US9 and Polish** complete general availability and self-managed 1.16.

---

## Decisions Made While Generating Tasks

No one was available to answer questions. These points were missing from the design documents or adjusted from them:

1. **Provider availability flags (T033)**: FR-064 needs the UI to show unconfigured providers, but no contract returns this to ordinary members. The existing instance response gains two booleans, like `is_github_enabled`.
2. **Server access log (T036)**: the plan covers only `RequestLoggerMiddleware`, but the API entrypoint also enables an access log that can contain the OAuth `code`.
3. **Public API edits (T100)**: the plan marks comments dirty in the app's state and project views. The v1 views can make the same edits, so they are included.
4. **30-day deletion (T057)** moves from the plan's phase 7 to US1, because payloads are stored from US1 on.
5. **Base URL changes** are refused in US1 and enabled in US2 together with the credential rule, so there is no version in which stored credentials could be sent to a new server.
6. **Metrics (T137)** move from the plan's phase 7 to Polish, because they need data from several stories.
7. **Limits users need to know** go in the UI help text and `.env.example`; no new documentation file is planned in this repository.

**Still open for people**: the spec asks product and engineering to review its departures from the PRD, above all 1–5, before building. Departure 5 shapes the tables in T014 and is the most expensive to reverse, so review it before that task.

**Out of scope**: dropping the legacy tables, which is a separate 1.17 change (plan, "Delivery Order").
