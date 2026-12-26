---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` ("All features require unit tests"), plan gate G2 and quickstart.md §3 ("Each is an automated contract or unit test") require them. Backend tests are pytest (`unit` / `contract` markers) run in the `docker-compose-test.yml` stack; `packages/services` uses vitest; `apps/web` and `apps/admin` have no test runner, so they are covered by `pnpm check` only.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Backend: `apps/api/plane/…` (Django API + Celery); tests in `apps/api/plane/tests/{unit,contract}/…`
- Web app: `apps/web/…`; instance admin app: `apps/admin/…`
- Shared TypeScript: `packages/{types,constants,services,i18n}/…`
- Design documents referenced below (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `quickstart.md`, `contracts/*.md`) are in `specs/001-git-sync/`
- Rules that apply to every task: new `.py` / `.ts` / `.tsx` files carry the `COPYRIGHT.txt` header; no new runtime dependency (research R-1); migrations are generated, never hand-written; locale files are changed with the `translate` skill and every locale keeps the same keys

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Empty packages, settings and shared-package entry points that later tasks fill in

- [X] T001 Add Git Sync settings to `apps/api/plane/settings/common.py`: `GIT_SYNC_WEBHOOK_MAX_BODY_BYTES` (5 MB, clamped to `DATA_UPLOAD_MAX_MEMORY_SIZE`), `GIT_SYNC_LOG_RETENTION_DAYS` (30, via the existing `_retention_days` helper), `GIT_SYNC_ORPHAN_ACTIVITY_RETENTION_DAYS` (90), `GIT_SYNC_MAX_REFERENCES_PER_OBJECT` (50), `GIT_SYNC_REPOSITORY_LIST_LIMIT` (5000), `GIT_SYNC_OUTBOUND_RATE_PER_SECOND` (50), outbound timeouts (5 s / 15 s / 30 s) and webhook rate limits (600/min per connection, 120 rejected/min per IP), per plan.md Constraints and research R-2, R-5, R-13
- [X] T002 Create empty backend packages with copyright headers: `apps/api/plane/utils/git_sync/__init__.py`, `apps/api/plane/utils/git_sync/providers/__init__.py`, `apps/api/plane/app/views/git_sync/__init__.py`
- [X] T003 [P] Create `packages/types/src/git-sync.ts` (empty module with header) and export it from `packages/types/src/index.ts`
- [X] T004 [P] Create `packages/constants/src/git-sync.ts` (provider list, status and error-code constants from contracts/app-api.md "Stable error codes") and export it from `packages/constants/src/index.ts`
- [X] T005 [P] Create `packages/services/src/git-sync/index.ts` and export it from `packages/services/src/index.ts`
- [X] T006 [P] Create the `git-sync` i18n namespace: `packages/i18n/src/locales/en/git-sync.json` (empty object), the same file in every other locale directory under `packages/i18n/src/locales/`, and register the namespace in `packages/i18n/src/constants/namespaces.ts`; verify with `pnpm --filter=@plane/i18n sync:check`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, secret handling, the single outbound client, destination policy, masking, the per-workspace switch and the instance-admin API — everything every story depends on (plan.md "Delivery order" step 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model (one generated migration per Django app — plan gate G3)

All models in T007–T012 go in `apps/api/plane/db/models/git_sync.py`, follow the conventions in the first paragraph of data-model.md, and take every type, enum value, nullability, uniqueness and check constraint from the cited data-model.md definition.

- [X] T007 Create `GitSyncWorkspaceSetting` and `GitLegacyMigration` in `apps/api/plane/db/models/git_sync.py` per data-model.md: `GitSyncWorkspaceSetting.workspace`, `GitSyncWorkspaceSetting.is_enabled`, `GitSyncWorkspaceSetting.summary_comment_enabled`, `GitSyncWorkspaceSetting.default_automation`, `GitSyncWorkspaceSetting.bot_user`; `GitLegacyMigration.workspace`, `GitLegacyMigration.status`, `GitLegacyMigration.migrated_connections`, `GitLegacyMigration.migrated_links`, `GitLegacyMigration.needs_reauth`, `GitLegacyMigration.run_by`, `GitLegacyMigration.run_at`
- [X] T008 Create `GitConnection` in `apps/api/plane/db/models/git_sync.py` per data-model.md, including its "Constraints" list (three partial unique constraints, two check constraints): `GitConnection.workspace`, `GitConnection.kind`, `GitConnection.provider`, `GitConnection.base_url`, `GitConnection.host`, `GitConnection.account_login`, `GitConnection.account_id`, `GitConnection.account_type`, `GitConnection.installation_id`, `GitConnection.owner`, `GitConnection.connected_by`, `GitConnection.status`, `GitConnection.status_reason`, `GitConnection.credentials_encrypted`, `GitConnection.webhook_key`, `GitConnection.webhook_secret_encrypted`, `GitConnection.provider_webhook_id`, `GitConnection.ca_bundle`, `GitConnection.allow_insecure_http`, `GitConnection.insecure_http_acknowledged_by`, `GitConnection.insecure_http_acknowledged_at`, `GitConnection.token_expires_at`, `GitConnection.last_synced_at`, `GitConnection.last_error_at`
- [X] T009 Create `GitRepository` and `GitRepositoryLink` in `apps/api/plane/db/models/git_sync.py` per data-model.md, including their unique constraints: `GitRepository.workspace`, `GitRepository.connection`, `GitRepository.provider_repository_id`, `GitRepository.full_path`, `GitRepository.default_branch`, `GitRepository.visibility`, `GitRepository.web_url`, `GitRepository.visibility_checked_at`; `GitRepositoryLink.workspace`, `GitRepositoryLink.project`, `GitRepositoryLink.repository`, `GitRepositoryLink.status`, `GitRepositoryLink.state_on_branch_created`, `GitRepositoryLink.state_on_pr_opened`, `GitRepositoryLink.state_on_pr_ready`, `GitRepositoryLink.state_on_pr_merged`, `GitRepositoryLink.state_on_pr_closed`, `GitRepositoryLink.summary_comment`, `GitRepositoryLink.public_disclosure_acknowledged_by`, `GitRepositoryLink.public_disclosure_acknowledged_at`, `GitRepositoryLink.delegated_use_acknowledged_at`, `GitRepositoryLink.provider_webhook_id`, `GitRepositoryLink.legacy_sync_id`
- [X] T010 Create `GitBranch`, `GitPullRequest`, `GitCommit` and `GitWorkItemReference` in `apps/api/plane/db/models/git_sync.py` per data-model.md ("GitBranch / GitPullRequest / GitCommit" key-fields table and "GitWorkItemReference"), including unique constraints and the exactly-one-target check: all key fields listed for `GitBranch` (incl. `GitBranch.name`, `GitBranch.is_deleted_on_provider`), `GitPullRequest` (incl. `GitPullRequest.provider_pr_id`, `GitPullRequest.number`, `GitPullRequest.description_excerpt`, `GitPullRequest.author_account_id`, `GitPullRequest.state`, `GitPullRequest.is_draft`, `GitPullRequest.ci_status`, `GitPullRequest.merged_by_account_id`, `GitPullRequest.provider_updated_at`) and `GitCommit` (incl. `GitCommit.sha`, `GitCommit.message_title`, `GitCommit.author_login`, `GitCommit.pusher_account_id`, `GitCommit.on_default_branch`); `GitWorkItemReference.workspace`, `GitWorkItemReference.project`, `GitWorkItemReference.issue`, `GitWorkItemReference.link`, `GitWorkItemReference.branch`, `GitWorkItemReference.pull_request`, `GitWorkItemReference.commit`, `GitWorkItemReference.found_in`, `GitWorkItemReference.is_closing`
- [X] T011 Create `GitPullRequestComment` and `GitAutomationRun` in `apps/api/plane/db/models/git_sync.py` per data-model.md, including their unique constraints: `GitPullRequestComment.workspace`, `GitPullRequestComment.provider`, `GitPullRequestComment.provider_host`, `GitPullRequestComment.provider_repository_id`, `GitPullRequestComment.pr_number`, `GitPullRequestComment.connection`, `GitPullRequestComment.provider_comment_id`, `GitPullRequestComment.body_fingerprint`, `GitPullRequestComment.edit_count`, `GitPullRequestComment.last_rendered_at`; `GitAutomationRun.workspace`, `GitAutomationRun.project`, `GitAutomationRun.issue`, `GitAutomationRun.trigger`, `GitAutomationRun.object_kind`, `GitAutomationRun.object_id`, `GitAutomationRun.occurrence_key`, `GitAutomationRun.from_state`, `GitAutomationRun.to_state`, `GitAutomationRun.actor`, `GitAutomationRun.attribution`, `GitAutomationRun.provider_login`, `GitAutomationRun.delivery`, `GitAutomationRun.outcome`
- [X] T012 Create `GitEventDelivery` and `GitSyncLog` in `apps/api/plane/db/models/git_sync.py` per data-model.md, including the per-connection unique constraint and the three `GitSyncLog` indexes: `GitEventDelivery.workspace`, `GitEventDelivery.connection`, `GitEventDelivery.delivery_id`, `GitEventDelivery.event_type`, `GitEventDelivery.action`, `GitEventDelivery.provider_repository_id`, `GitEventDelivery.repository`, `GitEventDelivery.payload`, `GitEventDelivery.status`, `GitEventDelivery.error_code`, `GitEventDelivery.attempts`, `GitEventDelivery.received_at`, `GitEventDelivery.processed_at`, `GitEventDelivery.replayed_by`, `GitEventDelivery.replayed_at`; `GitSyncLog.workspace`, `GitSyncLog.connection`, `GitSyncLog.repository`, `GitSyncLog.project`, `GitSyncLog.direction`, `GitSyncLog.delivery`, `GitSyncLog.event_type`, `GitSyncLog.delivery_id`, `GitSyncLog.result`, `GitSyncLog.error_code`, `GitSyncLog.method`, `GitSyncLog.url`, `GitSyncLog.request_headers`, `GitSyncLog.response_status`, `GitSyncLog.response_headers`, `GitSyncLog.duration_ms`, `GitSyncLog.response_excerpt`, `GitSyncLog.notes`
- [X] T013 [P] Create `InstanceAllowedDestination` in `apps/api/plane/license/models/instance.py` (and export it from `apps/api/plane/license/models/__init__.py`) per data-model.md: `InstanceAllowedDestination.kind`, `InstanceAllowedDestination.value`, `InstanceAllowedDestination.note`, `InstanceAllowedDestination.created_by`, with the unique constraint and the model-level validation described there
- [X] T014 [P] Add `GIT_SYNC` to `BotTypeEnum` in `apps/api/plane/db/models/user.py` per data-model.md "Changes to existing models" (`BotTypeEnum`)
- [X] T015 [P] Add `source` and `source_data` to `IssueActivity` in `apps/api/plane/db/models/issue.py` per data-model.md "Changes to existing models": `IssueActivity.source`, `IssueActivity.source_data`
- [X] T016 Export all new models from `apps/api/plane/db/models/__init__.py`, then generate migrations with `uv run python manage.py makemigrations db -n git_sync` and `uv run python manage.py makemigrations license -n instance_allowed_destination` (produces `apps/api/plane/db/migrations/0126_git_sync.py`, `apps/api/plane/license/migrations/0007_*.py` and the rewritten `apps/api/migrations_lockfile.txt`; commit all three, never hand-edit the lockfile) (depends on T007–T015)
- [X] T017 Add Git Sync factories (connection of each `GitConnection.kind` / `GitConnection.provider`, repository, link, branch, PR, commit, reference, delivery, log entry, workspace setting, allowed destination) to `apps/api/plane/tests/factories.py` and shared fixtures (encrypted credentials, fake provider transport that fails the test on any un-stubbed outbound call) to `apps/api/plane/tests/conftest.py`

### Tests for foundational services ⚠️

> Write these first and confirm they fail before implementing T026–T038

- [X] T018 [P] Unit tests for fail-closed encryption (round trip, raises on encrypt/decrypt failure, never returns `""`) in `apps/api/plane/tests/unit/utils/test_git_sync_crypto.py` (research R-3)
- [X] T019 [P] Unit tests for CA-bundle support in the pinned fetch (custom bundle trusted, hostname check stays on, no way to disable verification) in `apps/api/plane/tests/unit/utils/test_git_sync_url_security.py` (FR-002, research R-2)
- [X] T020 [P] Unit tests for the destination policy in `apps/api/plane/tests/unit/utils/test_git_sync_destinations.py`: quickstart.md §3 cases 1 and 4 (metadata, loopback, IPv6 loopback, IPv4-mapped, public name resolving to private, Plane's own host, host approval not covering loopback/link-local), network approvals, Cloud ignoring approvals, approvals taking effect without restart (FR-003)
- [X] T021 [P] Unit tests for masking in `apps/api/plane/tests/unit/utils/test_git_sync_redaction.py`: every header class, exact-value scrubbing, URL user-info and query credentials, token shapes, non-secret headers preserved (FR-047, research R-13)
- [X] T022 [P] Unit tests for the outbound client in `apps/api/plane/tests/unit/utils/test_git_sync_http.py`: quickstart.md §3 cases 2 and 3 (cross-host redirect and `Link: rel="next"` not followed, no credential sent), same-origin redirect re-checked and capped at 3 hops, timeouts, body cap, 50 calls/s bucket, back-off honouring provider hints, one masked `GitSyncLog` row per call, and an import guard asserting no module under `plane/utils/git_sync/` or `plane/bgtasks/git_sync_*` other than `http.py` imports `requests` (FR-004, FR-054, contracts/provider-calls.md rules 1–9)
- [X] T023 [P] Unit tests for the feature switch in `apps/api/plane/tests/unit/utils/test_git_sync_feature.py`: override on/off/null, instance default seeded by `IS_SELF_MANAGED` (FR-052, research R-15)
- [X] T024 [P] Unit tests for `can_use_connection` and the fail-closed client factory in `apps/api/plane/tests/unit/utils/test_git_sync_access.py`: workspace connection vs. other workspace, personal connection owner-only, non-`active` connection, inactive personal owner (FR-013, FR-017, research R-6)
- [X] T025 [P] Contract tests for the instance-admin API in `apps/api/plane/tests/contract/app/test_git_sync_instance_admin_app.py`: write-only keys return `value: ""` + `is_set` on GET and PATCH, non-secret keys unchanged, destination CRUD and validation (`0.0.0.0/0`, wildcards refused), `404` on Cloud, per-workspace switch list/patch, non-instance-admin refused (contracts/instance-admin-api.md §1–§3, FR-053)

### Implementation of foundational services

- [X] T026 [P] Implement `encrypt_secret` / `decrypt_secret` (same key derivation as `plane/license/utils/encryption.py`, raising on failure) and credential-blob helpers in `apps/api/plane/utils/git_sync/crypto.py` (research R-3)
- [X] T027 [P] Extend `PinnedIPAdapter` / `_request_to_ip` / `pinned_fetch` in `apps/api/plane/utils/url_security.py` with an optional `ca_bundle` PEM argument (default trust store plus `load_verify_locations(cadata=…)`, hostname checking on, no verify-off parameter) without changing behaviour for existing callers (research R-2 "TLS")
- [X] T028 [P] Implement the redactor (header-name masking, exact-value scrubbing of a connection's secrets, URL user-info/query scrubbing, token-shape scrubbing, 2 KB excerpt truncation for `GitSyncLog.response_excerpt` per data-model.md) in `apps/api/plane/utils/git_sync/redaction.py` (FR-047, research R-13)
- [X] T029 Implement the destination policy in `apps/api/plane/utils/git_sync/destinations.py`: evaluate resolved addresses with `plane/utils/ip_address.py::is_blocked_ip`, honour `InstanceAllowedDestination.kind` / `InstanceAllowedDestination.value` (data-model.md) only when `IS_SELF_MANAGED`, host entries covering private-use ranges only, refuse the deployment's own hostnames, return `destination_needs_approval` vs `destination_not_allowed` (research R-2, FR-003) (depends on T013, T016)
- [X] T030 Implement the single outbound client in `apps/api/plane/utils/git_sync/http.py` on top of `pinned_fetch`: per-request destination check and pinning, per-connection CA bundle, same-origin-only redirects (≤ 3 hops) and pagination, per-request credentials, timeouts, capped body reads, Redis token bucket keyed by connection id, retry/back-off classification, `User-Agent: Plane-Git-Sync`, and a masked `GitSyncLog` row for every call (research R-2, contracts/provider-calls.md "Rules for every call") (depends on T012, T027, T028, T029)
- [X] T031 [P] Add the `GIT_SYNC` category keys listed in data-model.md "Changes to existing models" (`InstanceConfiguration` rows) to `apps/api/plane/utils/instance_config_variables/core.py`, with `is_encrypted: True` for the secret keys and `GIT_SYNC_DEFAULT_ENABLED` seeded from `IS_SELF_MANAGED` (research R-3, R-15)
- [X] T032 Implement `is_enabled(workspace)` and a `GitSyncEnabledPermission` DRF permission (404 body from contracts/app-api.md "Feature switch") in `apps/api/plane/utils/git_sync/feature.py`, reading `GitSyncWorkspaceSetting.is_enabled` (data-model.md) with the instance default (research R-15) (depends on T031)
- [X] T033 Implement `can_use_connection(user, connection, purpose)`, workspace/project role helpers matching contracts/app-api.md "Roles", and `can_view_development(user, issue)` (project membership plus `issue_hidden_from_guest`) in `apps/api/plane/utils/git_sync/access.py` (research R-6, R-8)
- [X] T034 Define the provider interface, normalised event/repository/PR/account value types, stable provider-error mapping (codes in contracts/app-api.md) and the client factory that refuses non-`active` connections and personal connections whose owner is not an active user and workspace member, in `apps/api/plane/utils/git_sync/providers/base.py` (research R-5, R-6; `GitConnection.status` per data-model.md)
- [X] T035 Change `InstanceConfigurationSerializer` in `apps/api/plane/license/api/serializers/configuration.py` to return `value: ""` and `is_set` for a `WRITE_ONLY_KEYS` set containing the secret `GIT_SYNC_*` keys, never decrypting them for output and bypassing the cached GET for them; existing keys keep today's behaviour (research R-3, contracts/instance-admin-api.md §1)
- [X] T036 Implement the approved-destinations endpoints and the per-workspace switch endpoints (instance-admin only, `404` for destinations on Cloud) in `apps/api/plane/license/api/views/git_sync.py`, export them from `apps/api/plane/license/api/views/__init__.py` and route them in `apps/api/plane/license/urls.py` (contracts/instance-admin-api.md §2–§3)
- [X] T037 Create `apps/api/plane/app/serializers/git_sync.py` (exported from `apps/api/plane/app/serializers/__init__.py`), the bootstrap/settings view `GET`/`PATCH workspaces/<slug>/git-sync/` in `apps/api/plane/app/views/git_sync/settings.py` (response shape in contracts/app-api.md §1; `legacy.pending` false until US8), and `apps/api/plane/app/urls/git_sync.py` registered in `apps/api/plane/app/urls/__init__.py`; every Git Sync app view uses `GitSyncEnabledPermission`
- [X] T038 Add `git_sync_enabled` to the workspace object the web app loads in `apps/api/plane/app/serializers/workspace.py` (contracts/app-api.md §8) and to the workspace type in `packages/types/src/workspace.ts`
- [X] T039 [P] Add shared Git Sync types (bootstrap settings, error shape with `code`, provider and status unions matching data-model.md `GitConnection.provider`, `GitConnection.kind`, `GitConnection.status`) to `packages/types/src/git-sync.ts`
- [X] T040 Create the Git Sync root store `apps/web/store/git-sync/index.ts` with a settings store (`apps/web/store/git-sync/settings.store.ts`, bootstrap fetch via a `GitSyncSettingsService` in `packages/services/src/git-sync/settings.service.ts`), register it in `apps/web/store/root.store.ts`, and add a hook `apps/web/components/git-sync/use-git-sync-enabled.ts` that reads `git_sync_enabled` so every later surface can hide when the feature is off (FR-052)

**Checkpoint**: Foundation ready — migrations apply, T018–T025 pass, user story implementation can begin

---

## Phase 3: User Story 1 - Workspace admin connects a code host (Priority: P1) 🎯 MVP

**Goal**: A workspace admin can create, test, edit and remove workspace connections to github.com, GitHub Enterprise Server, gitlab.com and self-managed GitLab, with write-only secrets, a once-only webhook secret and instance-approved internal destinations

**Independent Test**: An admin connects a self-managed GitLab with a group token, sees a successful per-check test result, saves, and sees the connection listed as active with a webhook address — with no change to the Plane host's deployment configuration (quickstart.md §2 scenario A)

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementation

- [X] T041 [P] [US1] Unit tests for the GitLab and GitHub provider clients' connection probes and credential headers (stubbed transport: version + account checks, GitHub App JWT and installation-token caching, error mapping) in `apps/api/plane/tests/unit/utils/test_git_sync_providers_connect.py` (contracts/provider-calls.md "Credentials used", "Test")
- [X] T042 [P] [US1] Contract tests for workspace connections in `apps/api/plane/tests/contract/app/test_git_sync_connection_app.py`: spec US1 scenarios 1–7 — test result shape with masked excerpt, read shape never containing secrets or CA bundle, `webhook_secret` only in create/regenerate responses, non-admin create/edit/test/delete refused, guests refused the list, `destination_needs_approval` / `destination_not_allowed` with zero outbound calls, approved host works immediately, `credentials_required` on base-URL change with no call to the new address, plain-HTTP rules, `invalid_ca_bundle`, duplicate account `409`, delete wipes `credentials_encrypted` / `webhook_secret_encrypted` / `ca_bundle`, `404` when Git Sync is off, cross-workspace id `404`
- [X] T043 [P] [US1] Contract tests for the github.com installation flow in `apps/api/plane/tests/contract/app/test_git_sync_github_install_app.py`: start requires workspace admin; callback rejected without a matching state, in another user's session, on replay, and when the installation id is not in the signed-in user's `GET /user/installations` (quickstart.md §3 cases 12–13, research R-6)
- [X] T044 [P] [US1] Unit tests for the Git Sync bot account (created once per workspace on first connection, unusable password, no API token, `bot_type` `GIT_SYNC`, workspace role Member) in `apps/api/plane/tests/unit/utils/test_git_sync_bot.py` (FR-038)
- [X] T045 [P] [US1] Vitest tests for `GitSyncConnectionService` (paths, payloads, error-code passthrough) in `packages/services/src/git-sync/connection.service.test.ts`

### Implementation for User Story 1

- [X] T046 [P] [US1] Implement the GitLab client's authentication (`PRIVATE-TOKEN` / OAuth bearer), `test_connection` (version + group/user checks) and account discovery in `apps/api/plane/utils/git_sync/providers/gitlab.py`, confirming the items marked **[verify]** in research R-2 and R-6 against current GitLab documentation
- [X] T047 [P] [US1] Implement the GitHub client's authentication (RS256 app JWT ≤ 10 min, installation token minted and cached in Redis until shortly before expiry, never stored in the database), `test_connection` (`/meta` + installation/user check), `list_user_installations` and API base selection (`api.github.com` vs `<base>/api/v3`) in `apps/api/plane/utils/git_sync/providers/github.py`, confirming **[verify]** items in research R-2 against current GitHub documentation
- [X] T048 [P] [US1] Implement single-use authorization state (random 32-byte state, SHA-256 in Redis for 10 min with user, workspace, provider and PKCE verifier, session copy, atomic `GETDEL` on completion) in `apps/api/plane/utils/git_sync/oauth_state.py` (research R-6, FR-012)
- [X] T049 [P] [US1] Implement `ensure_workspace_bot(workspace)` storing the bot in `GitSyncWorkspaceSetting.bot_user` (data-model.md) in `apps/api/plane/utils/git_sync/bot.py` (research R-10 "bot")
- [X] T050 [US1] Add connection serializers to `apps/api/plane/app/serializers/git_sync.py`: explicit read allowlist matching contracts/app-api.md §1 "Connection object" (`webhook_url` only for admins/owner, `has_ca_bundle`, never a secret column), write serializer enforcing data-model.md `GitConnection` "Validation rules" for `GitConnection.provider`, `GitConnection.base_url`, `GitConnection.ca_bundle`, `GitConnection.allow_insecure_http`, `GitConnection.insecure_http_acknowledged_by`, `GitConnection.insecure_http_acknowledged_at`, plus CA-bundle parsing with `cryptography.x509` (certificates only, no private keys)
- [X] T051 [US1] Implement the connection service in `apps/api/plane/utils/git_sync/connections.py`: create (destination policy → probe → encrypt → save only if the test passes, generate `GitConnection.webhook_key` and secret, derive `GitConnection.host`, call `ensure_workspace_bot`), update (discard the old credential blob in the same transaction before any probe when base URL/provider/account/installation changes — FR-007), regenerate secret, disable/re-enable, and delete (enqueue provider-webhook removal before wiping `GitConnection.credentials_encrypted`, `GitConnection.webhook_secret_encrypted`, `GitConnection.ca_bundle`, clear the Redis token cache, set the connection's links to `needs_connection` per data-model.md `GitRepositoryLink.status`), following the `GitConnection` "State transitions" in data-model.md (depends on T046–T049)
- [X] T052 [US1] Implement connection list/create/retrieve/update/delete, both test endpoints (throttled 10/min per user, masked `checks`), and `regenerate-secret` in `apps/api/plane/app/views/git_sync/connection.py` and route them in `apps/api/plane/app/urls/git_sync.py` (contracts/app-api.md §1; workspace admin for writes, members for reads, guests refused, ids resolved inside the URL's workspace)
- [X] T053 [US1] Implement the github.com installation start (`…/connections/github/install/`) and callback (`git-sync/connections/github/callback/`) in `apps/api/plane/app/views/git_sync/connection.py`, binding the installation only after the state check and the `GET /user/installations` check, and route them in `apps/api/plane/app/urls/git_sync.py` (research R-6) (depends on T047, T048, T051)
- [X] T054 [US1] Implement `register_connection_webhook`, `remove_connection_webhook` and a periodic `check_connection_health` (marks `needs_reauth` / `needs_attention` with fixed `GitConnection.status_reason` codes per data-model.md) in `apps/api/plane/bgtasks/git_sync_connection_task.py`, add provider hook calls to `apps/api/plane/utils/git_sync/providers/gitlab.py` (group hook) per contracts/webhooks.md "Webhook registration by Plane", add the module to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` and a beat entry in `apps/api/plane/celery.py`
- [X] T055 [P] [US1] Add connection, test-result and create-payload types to `packages/types/src/git-sync.ts` (shapes from contracts/app-api.md §1)
- [X] T056 [P] [US1] Implement `GitSyncConnectionService` (list, create, retrieve, update, delete, test unsaved, test saved, regenerate secret, start GitHub install) in `packages/services/src/git-sync/connection.service.ts` and export it from `packages/services/src/git-sync/index.ts`
- [X] T057 [US1] Implement `apps/web/store/git-sync/connection.store.ts` (never stores the once-only `webhook_secret`; it is returned to the caller only) and attach it in `apps/web/store/git-sync/index.ts`
- [X] T058 [P] [US1] Build connection components in `apps/web/components/git-sync/connections/`: `connection-list.tsx`, `connection-form.tsx` (provider choice, base URL, credentials, CA bundle, plain-HTTP acknowledgement dialog), `test-result.tsx` (per-check status, elapsed time, excerpt rendered as text), `webhook-secret-once-dialog.tsx`, `delete-connection-modal.tsx`, using `@makeplane/propel` and `@plane/blocks` (research R-17 UI rules)
- [X] T059 [US1] Add the workspace Git Sync settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`, register its route in `apps/web/app/routes/core.ts`, and add the navigation entry in `packages/constants/src/settings/workspace.ts` (hidden when Git Sync is off; management controls only when `can_manage`)
- [X] T060 [P] [US1] Implement `GitSyncInstanceService` (destinations CRUD, workspace switch list/patch) in `packages/services/src/git-sync/instance.service.ts` with vitest tests in `packages/services/src/git-sync/instance.service.test.ts`
- [X] T061 [US1] Build the instance admin page `apps/admin/app/(all)/(dashboard)/git-sync/page.tsx`, `form.tsx` (GitHub App and GitLab OAuth settings; secret fields show "set / not set", submit only changed fields) and `destinations.tsx` (approved hosts/networks; hidden on Cloud), plus the per-workspace switch list; register the route in `apps/admin/app/routes.ts` and the menu entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`
- [X] T062 [US1] Add US1 strings (connection list/form, test result, secret-once dialog, destination-approval and insecure-HTTP messages keyed by error code) to `packages/i18n/src/locales/en/git-sync.json` and all other locales with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Story 1 works on its own — quickstart.md §2 scenario A passes

---

## Phase 4: User Story 2 - Project lead links repositories and sees development activity on work items (Priority: P1)

**Goal**: Project admins link provider-verified repositories; authenticated webhook deliveries are stored, processed asynchronously and scoped to the receiving connection; referenced branches, PRs and commits appear in a Development panel with the same visibility as the work item

**Independent Test**: Link a repository to a project, open a PR titled "Fix login redirect (WEB-123)", and see it on WEB-123's Development panel within 30 seconds (quickstart.md §2 scenario B)

### Tests for User Story 2 ⚠️

- [X] T063 [P] [US2] Unit tests for identifier and closing-keyword parsing in `apps/api/plane/tests/unit/utils/test_git_sync_references.py`: case-insensitivity, word boundaries, look-alikes (`UTF-8`, `SHA-256`), all closing-keyword variants, order of appearance, the 50-item cap (FR-026, FR-028, FR-032, research R-8)
- [X] T064 [P] [US2] Unit tests for webhook normalisation and repository/PR calls of both provider clients in `apps/api/plane/tests/unit/utils/test_git_sync_providers_events.py`: every row of contracts/webhooks.md "Events handled", repository rights mapping, 5,000-item listing stop
- [X] T065 [P] [US2] Contract tests for webhook intake in `apps/api/plane/tests/contract/app/test_git_sync_webhook_app.py`: quickstart.md §3 cases 5 and 7 (no signature, wrong signature, SHA-1 only, unknown key, oversized body, malformed JSON, inactive connection, Git Sync off → byte-identical `400`, nothing stored; same delivery id on two connections both accepted), duplicate on one connection → `202` without enqueue, `429` keyed on hashed key and IP, shared github.com endpoint fanning out by bound installation (contracts/webhooks.md)
- [X] T066 [P] [US2] Unit tests for delivery processing in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_event_task.py`: quickstart.md §3 cases 6, 10 and 16 (repository not served by the receiving connection → `rejected`; reference to a non-linked project → no row and no log disclosure; forged "merged" payload overridden by the provider re-read), monorepo PR on two items, reference removal on PR edit, out-of-order snapshot guarded by `GitPullRequest.provider_updated_at` (data-model.md), cap with `references_skipped` logged, unlinked project receives nothing, sweeper re-enqueues stale deliveries, access-loss events mark connection/link
- [X] T067 [P] [US2] Contract tests for the repository browser and links in `apps/api/plane/tests/contract/app/test_git_sync_link_app.py`: spec US2 scenarios 5–8 and quickstart.md §3 cases 8 and 15 (project-admin only for writes, browse limited to admins of ≥ 1 project, other workspace's connection `404`, unverifiable repository `repository_not_accessible`, `insufficient_repository_rights`, `already_linked`, descriptive fields taken from the provider not the caller, public repository created with summary comment off, unlink keeps references and removes the bot from the project on last link)
- [X] T068 [P] [US2] Contract tests for the Development endpoint in `apps/api/plane/tests/contract/app/test_git_sync_development_app.py`: response shape of contracts/app-api.md §4, 20 most recent commits, no e-mail addresses, `web_url` null when off the provider host, duplicate collapse across two connections, and quickstart.md §3 case 11 (restricted guest and non-member get the same answer as the issue-detail endpoint) (FR-029, FR-030)
- [X] T069 [P] [US2] Vitest tests for `GitSyncLinkService` and `GitSyncDevelopmentService` in `packages/services/src/git-sync/link.service.test.ts` and `packages/services/src/git-sync/development.service.test.ts`

### Implementation for User Story 2

- [X] T070 [P] [US2] Implement `parse_references(text, source)` and `resolve_references(repository, parsed)` (lookup only among projects with an active link to this `GitRepository`; first `GIT_SYNC_MAX_REFERENCES_PER_OBJECT` distinct items) in `apps/api/plane/utils/git_sync/references.py`, producing `GitWorkItemReference.found_in` and `GitWorkItemReference.is_closing` values per data-model.md (research R-8)
- [X] T071 [US2] Extend `apps/api/plane/utils/git_sync/providers/github.py` with repository browse/search, `get_repository` by id with rights check, webhook signature verification (`X-Hub-Signature-256`, constant time), event normalisation, PR re-read and CI status, and repository-hook register/remove for personal connections (contracts/provider-calls.md, contracts/webhooks.md; confirm **[verify]** items in research R-5 and R-7)
- [X] T072 [US2] Extend `apps/api/plane/utils/git_sync/providers/gitlab.py` with project browse/search, `get_repository` by id with access-level check, `X-Gitlab-Token` verification (constant time), delivery-id extraction, event normalisation, MR re-read with head pipeline status, and project-hook register/remove (contracts/provider-calls.md, contracts/webhooks.md; confirm **[verify]** items in research R-5, R-6 and R-7)
- [X] T073 [US2] Add `add_bot_to_project(project)` / `remove_bot_from_project(project)` (role Member, deactivated with the project's last link) to `apps/api/plane/utils/git_sync/bot.py` with tests added to `apps/api/plane/tests/unit/utils/test_git_sync_bot.py` (FR-038)
- [X] T074 [US2] Implement the link service in `apps/api/plane/utils/git_sync/links.py`: `create_link` (`can_use_connection`, connection in the URL's workspace, provider fetch by id through that connection, rights check, upsert `GitRepository` with `GitRepository.provider_repository_id`, `GitRepository.visibility`, `GitRepository.web_url` from the provider's answer per data-model.md, `GitRepositoryLink.summary_comment` created `off` for public repositories, hook registration where needed, bot added) and `unlink` (soft delete, keep references, remove bot/hook when last) (research R-7) (depends on T071–T073)
- [X] T075 [US2] Add repository-browser, link and Development serializers to `apps/api/plane/app/serializers/git_sync.py` (shapes in contracts/app-api.md §3–§4; plain strings only; `web_url` emitted only for `http(s)` URLs on the repository's provider web host)
- [X] T076 [US2] Implement the repository browser view in `apps/api/plane/app/views/git_sync/repository.py` (FR-016 gate for workspace connections, owner-only for personal, cursor pagination, 5,000 stop, `can_link`) and route it in `apps/api/plane/app/urls/git_sync.py`
- [X] T077 [US2] Implement link list/create/retrieve/delete in `apps/api/plane/app/views/git_sync/link.py` (project member read, project admin write, error codes of contracts/app-api.md §3) using the link service, and route it in `apps/api/plane/app/urls/git_sync.py`
- [X] T078 [US2] Implement the two webhook endpoints in `apps/api/plane/app/views/git_sync/webhook.py` (no session/CSRF; bounded raw-body read; dummy-secret comparison for unknown keys; one generic rejection; hashed-key and per-IP throttles; `GitEventDelivery` insert with `ignore_conflicts` on the per-connection unique key and masked `GitEventDelivery.payload` per data-model.md; enqueue and `202`) and route them under `/api/git-sync/webhooks/` in `apps/api/plane/app/urls/git_sync.py` (research R-5, contracts/webhooks.md)
- [X] T079 [US2] Implement `process_delivery` and `sweep_stale_deliveries` in `apps/api/plane/bgtasks/git_sync_event_task.py`: feature and connection-status checks, repository matched only within the receiving connection with an active link, PR/MR re-read from the provider, upsert of `GitBranch` / `GitPullRequest` / `GitCommit`, reference recompute and removal, `GitEventDelivery.status` transitions per data-model.md, inbound `GitSyncLog` row, retry with back-off, access-loss handling, repository path/visibility refresh; add to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` and a sweeper beat entry in `apps/api/plane/celery.py` (research R-4, R-5, R-8) (depends on T070–T072)
- [X] T080 [US2] Implement the Development endpoint in `apps/api/plane/app/views/git_sync/development.py` (issue sub-resource guarded by `can_view_development`; collapse duplicates by provider identity; empty `actions` block until US5) and route it in `apps/api/plane/app/urls/git_sync.py` (research R-8)
- [X] T081 [P] [US2] Add repository, link and Development types to `packages/types/src/git-sync.ts` (enum unions matching data-model.md `GitRepository.visibility`, `GitRepositoryLink.status`, `GitPullRequest.state`, `GitPullRequest.ci_status`)
- [X] T082 [P] [US2] Implement `GitSyncLinkService` (browse repositories, list/create/retrieve/delete links) in `packages/services/src/git-sync/link.service.ts` and `GitSyncDevelopmentService` in `packages/services/src/git-sync/development.service.ts`; export both from `packages/services/src/git-sync/index.ts`
- [X] T083 [US2] Implement `apps/web/store/git-sync/link.store.ts` and `apps/web/store/git-sync/development.store.ts` and attach them in `apps/web/store/git-sync/index.ts`
- [X] T084 [P] [US2] Build link components in `apps/web/components/git-sync/links/`: `link-list.tsx`, `link-repository-modal.tsx` (connection picker showing provider, account, base URL, connected-by and status; searchable repository browser), `unlink-modal.tsx`
- [X] T085 [US2] Add the project Git Sync settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx`, register its route in `apps/web/app/routes/core.ts`, and add the navigation entry in `packages/constants/src/settings/project.ts`
- [X] T086 [P] [US2] Build the Development panel components in `apps/web/components/git-sync/development/` (`development-root.tsx`, `branch-item.tsx`, `pull-request-item.tsx` with draft label and CI status, `commit-item.tsx`): provider text as React text nodes, external links only from server `web_url` with `rel="noopener noreferrer"`
- [X] T087 [US2] Mount the Development collapsible in `apps/web/components/issues/issue-detail-widgets/issue-detail-widget-collapsibles.tsx` and `apps/web/components/issues/issue-detail-widgets/root.tsx`, hidden when Git Sync is off for the workspace
- [X] T088 [US2] Add US2 strings (link list/modal, repository browser, Development panel, link error codes) to `packages/i18n/src/locales/en/git-sync.json` and all other locales with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1 and 2 work — quickstart.md §2 scenarios A and B pass

---

## Phase 5: User Story 3 - Work items move automatically, credited to the person who did the work (Priority: P2)

**Goal**: Per-link event → state mappings and closing keywords move referenced items idempotently, never out of a Completed state, credited to a provider-verified Plane user or the Git Sync bot, and marked "via Git Sync" in activity

**Independent Test**: Map *PR opened → In Review* and *PR merged → Done*; open and merge a PR mentioning an item; the item moves twice, and its activity shows who did it and the PR it came from (quickstart.md §2 scenario C)

### Tests for User Story 3 ⚠️

- [X] T089 [P] [US3] Unit tests for attribution in `apps/api/plane/tests/unit/utils/test_git_sync_attribution.py`: personal-connection match, verified-email match only when exactly one member matches, commit author name/e-mail never consulted (spec US3 scenario 4), matched user without edit permission → bot with provider login (scenario 6), bot fallback (FR-035, FR-036)
- [X] T090 [P] [US3] Unit tests for automation in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_automation.py`: each trigger, Completed-group guard, target state must be in the issue's project, same-state skip, idempotency across re-delivery/replay/retry through the `GitAutomationRun` unique key, oldest-link mapping precedence, closing keywords on PR merge and on default-branch commit, no mapping → nothing, quickstart.md §3 case 9 (public repository, actor without write access: no non-merge automation; maintainer merge applies), activity stamped with `source` / `source_data` and notifications sent once (FR-031–FR-034, FR-037)
- [X] T091 [P] [US3] Contract tests for automation mapping and the activity marker in `apps/api/plane/tests/contract/app/test_git_sync_automation_app.py`: `state_not_in_project`, non-admin PATCH refused, workspace default mapping materialised on new links, issue activity objects expose `source` and `source_data` with the host-restricted `web_url` (contracts/app-api.md §3, §8)

### Implementation for User Story 3

- [X] T092 [US3] Add optional `source` / `source_data` arguments to `issue_activity` in `apps/api/plane/bgtasks/issue_activities_task.py` that stamp `IssueActivity.source` and `IssueActivity.source_data` (data-model.md) on the rows it creates, leaving existing callers unchanged (research R-9)
- [X] T093 [P] [US3] Expose `source` and `source_data` on the issue-activity serializers in `apps/api/plane/app/serializers/issue.py` (web_url passed through the same host rule as the Development serializer) (contracts/app-api.md §8)
- [X] T094 [US3] Add acting-account lookups to `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py`: write-access check and provider-verified e-mail by account id (contracts/provider-calls.md "Acting account"), returning "unknown" where the provider gives no verified guarantee; confirm **[verify]** items in research R-9 and R-10
- [X] T095 [US3] Implement `resolve_actor(connection, acting_account, issue)` in `apps/api/plane/utils/git_sync/attribution.py`, returning the actor and a `GitAutomationRun.attribution` value per data-model.md (research R-10)
- [X] T096 [US3] Implement `apply_transition(issue, trigger, obj, occurrence_key, acting_account, delivery)` in `apps/api/plane/utils/git_sync/automation.py`: mapping from the oldest active link's `GitRepositoryLink.state_on_branch_created` / `state_on_pr_opened` / `state_on_pr_ready` / `state_on_pr_merged` / `state_on_pr_closed` (data-model.md), `select_for_update` on the issue, guards, `GitAutomationRun` insert in the same transaction with `GitAutomationRun.trigger`, `GitAutomationRun.occurrence_key` and `GitAutomationRun.outcome` per data-model.md, public-repository write-access rule, then `issue_activity` with `source="git_sync"` (research R-9) (depends on T092, T094, T095)
- [X] T097 [US3] Call automation from `process_delivery` in `apps/api/plane/bgtasks/git_sync_event_task.py` for branch created, PR opened, PR ready, PR merged (plus closing references), PR closed and default-branch commits with closing keywords, taking the acting account from the provider re-read or the event sender/pusher account id only (research R-5)
- [X] T098 [US3] Accept and validate `automation` on link create and `PATCH` in `apps/api/plane/app/serializers/git_sync.py` and `apps/api/plane/app/views/git_sync/link.py` (each state must belong to the project → `state_not_in_project`), materialise `GitSyncWorkspaceSetting.default_automation` (data-model.md) into concrete states in `apps/api/plane/utils/git_sync/links.py` when a link is created, and validate `default_automation` on the settings `PATCH` in `apps/api/plane/app/views/git_sync/settings.py`
- [X] T099 [P] [US3] Add automation mapping types and the activity `source` / `source_data` fields to `packages/types/src/git-sync.ts` and `packages/types/src/activity.ts`; add link update and settings update methods to `packages/services/src/git-sync/link.service.ts` and `packages/services/src/git-sync/settings.service.ts` (extend their vitest files)
- [X] T100 [P] [US3] Build `apps/web/components/git-sync/links/automation-mapping.tsx` (five optional event → state selects limited to the project's states) and add it to the link row/modal in `apps/web/components/git-sync/links/link-list.tsx`
- [X] T101 [P] [US3] Build `apps/web/components/git-sync/connections/default-automation.tsx` (event → state group defaults, workspace admins only) and mount it on `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`
- [X] T102 [US3] Show a "via Git Sync" marker with the PR/commit link and, when the bot acted, the provider login in the activity feed under `apps/web/components/issues/issue-detail/issue-activity/activity/` (rendered as text; link only from `source_data.web_url`)
- [X] T103 [US3] Add US3 strings (automation events, default mapping, "via Git Sync" marker) to `packages/i18n/src/locales/en/git-sync.json` and all other locales with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Stories 1–3 work — quickstart.md §2 scenario C passes

---

## Phase 6: User Story 4 - Reviewers see work-item context on the PR (Priority: P2)

**Goal**: Exactly one Plane comment per workspace and PR lists eligible referenced items as inert text, edited in place within about a minute, off by default on public repositories

**Independent Test**: Open a PR referencing two items in a private linked repository; one Plane comment appears listing both; edit the PR title to drop one reference; the same comment updates (quickstart.md §2 scenario D)

### Tests for User Story 4 ⚠️

- [X] T104 [P] [US4] Unit tests for comment rendering in `apps/api/plane/tests/unit/utils/test_git_sync_comment.py`: mention, autolink, HTML, image, issue-reference and table-breaking titles rendered inert; only Plane-built links; `<details>` above 10 items; items of non-linked projects absent; "no linked work items" body (FR-039, FR-040, FR-042, research R-11)
- [X] T105 [P] [US4] Unit tests for the comment task in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_comment_task.py`: one create then edits by stored id, fingerprint skip, 5-second debounce key, workspace switch off, link `off` / `paused_public`, unusable connection, written through the link's connection, refresh on work-item name/state/priority/assignee change, private → public pauses (FR-041, FR-054, SC-010)
- [X] T106 [P] [US4] Contract tests for the summary-comment settings in `apps/api/plane/tests/contract/app/test_git_sync_summary_comment_app.py`: `public_disclosure_not_acknowledged`, acknowledgement stored, non-admin refused, workspace toggle admin-only (contracts/app-api.md §1, §3)

### Implementation for User Story 4

- [X] T107 [P] [US4] Implement the escaping function and `render_summary(pull_request, workspace)` in `apps/api/plane/utils/git_sync/comment.py` (research R-11 "safe rendering"; eligibility restricted to references whose link is active and enabled)
- [X] T108 [US4] Add summary-comment create/edit calls to `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py` (contracts/provider-calls.md "Summary comment create / edit")
- [X] T109 [US4] Implement `schedule_comment_refresh(pr)` (Redis `NX, EX=5` then 5 s countdown) and `refresh_summary_comment` in `apps/api/plane/bgtasks/git_sync_comment_task.py`, maintaining `GitPullRequestComment.provider_comment_id`, `GitPullRequestComment.body_fingerprint`, `GitPullRequestComment.edit_count`, `GitPullRequestComment.last_rendered_at` and `GitPullRequestComment.connection` per data-model.md; add the module to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` (depends on T107, T108)
- [X] T110 [US4] Schedule comment refreshes from `apps/api/plane/bgtasks/git_sync_event_task.py` (PR processed, references changed) and set `GitRepositoryLink.summary_comment` to `paused_public` (data-model.md) when a re-read or visibility event shows a private repository became public
- [X] T111 [US4] Add a hook at the end of `issue_activity` in `apps/api/plane/bgtasks/issue_activities_task.py` that schedules a refresh when name, state, priority or assignees changed on an issue with PR references (research R-11 "triggers")
- [X] T112 [US4] Accept `summary_comment` and `acknowledge_public_disclosure` on link `PATCH` in `apps/api/plane/app/serializers/git_sync.py` and `apps/api/plane/app/views/git_sync/link.py`, recording `GitRepositoryLink.public_disclosure_acknowledged_by` / `GitRepositoryLink.public_disclosure_acknowledged_at` (data-model.md), and `summary_comment_enabled` on the settings `PATCH` in `apps/api/plane/app/views/git_sync/settings.py` writing `GitSyncWorkspaceSetting.summary_comment_enabled`
- [X] T113 [P] [US4] Build `apps/web/components/git-sync/links/summary-comment-setting.tsx` with `public-disclosure-dialog.tsx` (warning that titles, states, priorities and assignee names become publicly readable; sends the acknowledgement) and mount it in `apps/web/components/git-sync/links/link-list.tsx`
- [X] T114 [P] [US4] Build `apps/web/components/git-sync/connections/summary-comment-toggle.tsx` (workspace admins only) and mount it on `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`
- [X] T115 [US4] Add US4 strings (comment settings, disclosure warning, paused-public state) to `packages/i18n/src/locales/en/git-sync.json` and all other locales with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Stories 1–4 work — quickstart.md §2 scenario D passes

---

## Phase 7: User Story 5 - Engineer starts work from a work item (Priority: P3)

**Goal**: Members who can edit a work item create a correctly named branch or open a draft PR on a repository linked to the item's project, through the link's connection, with nothing half-created on failure

**Independent Test**: Click *Create branch* on WEB-123; branch `web-123-fix-login-redirect` exists on the linked repository and appears in the item's Development panel (quickstart.md §2 scenario E)

### Tests for User Story 5 ⚠️

- [X] T116 [P] [US5] Unit tests for branch naming in `apps/api/plane/tests/unit/utils/test_git_sync_branch_name.py`: slug rules, ≤ 100 characters, identifier-only fallback, Git ref-name validity for hostile titles (FR-043, research R-12)
- [X] T117 [P] [US5] Contract tests for the actions in `apps/api/plane/tests/contract/app/test_git_sync_action_app.py`: spec US5 scenarios 1–4 (success writes branch/PR, reference and activity for the triggering user; `link_id` optional with exactly one link; link of another project `404`; guest, viewer and non-member refused even for own items; `branch_exists`, `no_branch_for_item`, `connection_not_usable`, `provider_refused`, `rate_limited` leave nothing in Plane; raw provider body never in the response) and `actions` block contents of the Development endpoint

### Implementation for User Story 5

- [X] T118 [P] [US5] Implement `build_branch_name(issue)` in `apps/api/plane/utils/git_sync/branch_name.py` (research R-12)
- [X] T119 [US5] Add create-branch and open-draft-PR calls to `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py` (contracts/provider-calls.md "Create branch", "Open draft PR"; confirm the **[verify]** item in research R-12)
- [X] T120 [US5] Implement the two action endpoints in `apps/api/plane/app/views/git_sync/action.py` (provider call first; on success write `GitBranch` / `GitPullRequest`, the reference and an `IssueActivity` for the triggering user; fixed error mapping) and route them in `apps/api/plane/app/urls/git_sync.py` (contracts/app-api.md §5) (depends on T118, T119)
- [X] T121 [US5] Fill the `actions` block of the Development endpoint in `apps/api/plane/app/views/git_sync/development.py` and `apps/api/plane/app/serializers/git_sync.py` (active links of the item's own project; empty for users who cannot edit)
- [X] T122 [P] [US5] Add action types to `packages/types/src/git-sync.ts` and `createBranch` / `openDraftPullRequest` to `packages/services/src/git-sync/development.service.ts` (extend `development.service.test.ts`)
- [X] T123 [US5] Build `apps/web/components/git-sync/actions/create-branch-button.tsx`, `open-draft-pr-button.tsx` and `repository-picker.tsx` (shown when several links exist), wire them to `apps/web/store/git-sync/development.store.ts`, and add them to `apps/web/components/issues/issue-detail-widgets/action-buttons.tsx` (hidden when `can_create_branch` / `can_open_draft_pr` are false; errors via `@plane/blocks/toast` from the stable error code)
- [X] T124 [US5] Add US5 strings (action labels, repository picker, action error messages) to `packages/i18n/src/locales/en/git-sync.json` and all other locales with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Stories 1–5 work — quickstart.md §2 scenario E passes

---

## Phase 8: User Story 6 - Member adds a personal connection (Priority: P3)

**Goal**: A member connects their own github.com or gitlab.com account; only they can browse or link through it; it is used for attribution; it is destroyed when they disconnect, leave or are deactivated

**Independent Test**: A member connects their account, merges a PR, and is credited on the item; another project admin cannot browse or link repositories through that member's connection (quickstart.md §2 scenario F)

### Tests for User Story 6 ⚠️

- [X] T125 [P] [US6] Contract tests for personal connections in `apps/api/plane/tests/contract/app/test_git_sync_personal_connection_app.py`: spec US6 scenarios 1–5 and quickstart.md §3 case 12 (callback only for the initiating signed-in user, single use, 10-minute expiry, `account_already_connected`; another user's test/delete/browse/link → `404`; others see only `id, kind, provider, account_login, owner, status`; link through it requires `acknowledge_delegated_use` → `delegated_use_not_acknowledged`; self-managed providers refused for personal connections)
- [X] T126 [P] [US6] Unit tests for owner removal in `apps/api/plane/tests/unit/utils/test_git_sync_personal_connections.py`: owner disconnects, is removed from or leaves the workspace, or is deactivated → credentials wiped, status `disabled`, links `needs_connection`, client factory refuses; token refresh updates `GitConnection.token_expires_at` (FR-014)
- [X] T127 [P] [US6] Vitest tests for `GitSyncPersonalConnectionService` in `packages/services/src/git-sync/personal-connection.service.test.ts`

### Implementation for User Story 6

- [X] T128 [US6] Add OAuth authorize-URL building, code exchange (PKCE), token refresh and current-account lookup to `apps/api/plane/utils/git_sync/providers/github.py` (Plane GitHub App user-to-server tokens) and `apps/api/plane/utils/git_sync/providers/gitlab.py` (`api` scope), all through `http.py` (contracts/provider-calls.md "OAuth token exchange / refresh", research R-6)
- [X] T129 [US6] Add `create_personal_connection`, `disable_personal_connections(user, workspace)` and refresh-on-expiry (using `GitConnection.token_expires_at`) to `apps/api/plane/utils/git_sync/connections.py`, enforcing data-model.md `GitConnection.owner`, `GitConnection.kind` and the personal-connection rules in its "Constraints" and "Validation rules" (depends on T128)
- [X] T130 [US6] Implement personal-connection list, `authorize`, callback, test and delete in `apps/api/plane/app/views/git_sync/personal.py` using `oauth_state.py`, and route them in `apps/api/plane/app/urls/git_sync.py` (contracts/app-api.md §2 including the callback rules)
- [X] T131 [US6] Restrict other members' personal connections to the reduced field set in the connection list/retrieve serializers in `apps/api/plane/app/serializers/git_sync.py` and `apps/api/plane/app/views/git_sync/connection.py` (FR-009, FR-013)
- [X] T132 [US6] Require `acknowledge_delegated_use` for links through a personal connection in `apps/api/plane/utils/git_sync/links.py` and `apps/api/plane/app/serializers/git_sync.py`, storing `GitRepositoryLink.delegated_use_acknowledged_at` (data-model.md) and registering the repository/project hook at link time
- [X] T133 [US6] Call `disable_personal_connections` from workspace-member removal and leave in `apps/api/plane/app/views/workspace/member.py` and from user deactivation in `apps/api/plane/app/views/user/base.py` (research R-6)
- [X] T134 [P] [US6] Implement `GitSyncPersonalConnectionService` in `packages/services/src/git-sync/personal-connection.service.ts`, add its types to `packages/types/src/git-sync.ts`, and add `apps/web/store/git-sync/personal-connection.store.ts` attached in `apps/web/store/git-sync/index.ts`
- [X] T135 [US6] Add a "connections" tab to `apps/web/app/(all)/settings/profile/[profileTabId]/page.tsx` with `apps/web/components/git-sync/connections/personal-connection-list.tsx` (connect, test, disconnect, `?result=` handling) and its navigation entry in `packages/constants/src/settings/profile.ts`
- [X] T136 [US6] Show the caller's own personal connections in `apps/web/components/git-sync/links/link-repository-modal.tsx`, show others' as unavailable, add `delegated-use-dialog.tsx` in the same directory, and show links in `needs_connection` state in `apps/web/components/git-sync/links/link-list.tsx`
- [X] T137 [US6] Add US6 strings (profile connections tab, delegation notice, needs-connection state) to `packages/i18n/src/locales/en/git-sync.json` and all other locales with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Stories 1–6 work — quickstart.md §2 scenario F passes

---

## Phase 9: User Story 7 - Admin diagnoses problems in the sync log (Priority: P3)

**Goal**: Workspace admins browse 30 days of masked inbound deliveries and outbound calls and replay deliveries idempotently; project admins see only what relates to their own project's links

**Independent Test**: Trigger an event and a provider call; both appear in the log with secrets masked; replay the delivery and observe no duplicate state change (quickstart.md §2 scenario G)

### Tests for User Story 7 ⚠️

- [X] T138 [P] [US7] Contract tests for the sync log in `apps/api/plane/tests/contract/app/test_git_sync_log_app.py`: spec US7 scenarios 1–4 (masked values stored masked and not recoverable by any parameter; project admin sees only entries for repositories linked to projects they administer, with `content_withheld` when the repository is shared with a project they do not administer; plain members `403`; filters and newest-first pagination; replay workspace-admin only → `202`, reprocessed under current links with no duplicate automation run, activity or comment)
- [X] T139 [P] [US7] Vitest tests for `GitSyncLogService` in `packages/services/src/git-sync/log.service.test.ts`

### Implementation for User Story 7

- [X] T140 [US7] Add `log_scope(user, workspace)` and `can_see_log_content(user, entry)` to `apps/api/plane/utils/git_sync/access.py` (research R-13 "access"), with cases added to `apps/api/plane/tests/unit/utils/test_git_sync_access.py`
- [X] T141 [US7] Add sync-log serializers (entry shape of contracts/app-api.md §6, content omitted when withheld) to `apps/api/plane/app/serializers/git_sync.py`
- [X] T142 [US7] Implement log list/retrieve and delivery replay in `apps/api/plane/app/views/git_sync/log.py` and route them in `apps/api/plane/app/urls/git_sync.py`; add `replay_delivery` to `apps/api/plane/bgtasks/git_sync_event_task.py` setting `GitEventDelivery.replayed_by` / `GitEventDelivery.replayed_at` (data-model.md) and reusing the `process_delivery` code path (research R-5 "replay")
- [X] T143 [P] [US7] Implement `GitSyncLogService` in `packages/services/src/git-sync/log.service.ts`, add log types to `packages/types/src/git-sync.ts`, and add `apps/web/store/git-sync/log.store.ts` attached in `apps/web/store/git-sync/index.ts`
- [X] T144 [US7] Build `apps/web/components/git-sync/log/log-list.tsx`, `log-filters.tsx`, `log-entry-detail.tsx` (headers, payload and excerpt rendered as text; "content withheld" notice) and `replay-button.tsx`, and add the page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/log/page.tsx` registered in `apps/web/app/routes/core.ts`
- [X] T145 [US7] Add US7 strings (log columns, filters, replay, withheld notice) to `packages/i18n/src/locales/en/git-sync.json` and all other locales with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Stories 1–7 work — quickstart.md §2 scenario G passes

---

## Phase 10: User Story 8 - Workspaces on the legacy GitHub integration are migrated (Priority: P3)

**Goal**: When a workspace admin first opens Git Sync settings, legacy repositories and project links are carried over idempotently; unusable authorizations become "needs re-authorization"; the legacy page shows a read-only banner

**Independent Test**: In a workspace with legacy repository syncs, open Git Sync settings as an admin; the same repositories appear linked to the same projects; reopening does not duplicate them (quickstart.md §2 scenario H)

### Tests for User Story 8 ⚠️

- [X] T146 [P] [US8] Unit tests for the migration in `apps/api/plane/tests/unit/utils/test_git_sync_legacy.py`: one connection per `WorkspaceIntegration`, one repository + link per `GithubRepositorySync`, second run creates nothing, unreachable installation → `needs_reauth` with all links preserved, unverifiable repository → link `needs_attention`, legacy credential JSON never copied, legacy tables untouched (FR-055, research R-16)
- [X] T147 [P] [US8] Contract tests for the endpoint in `apps/api/plane/tests/contract/app/test_git_sync_legacy_app.py`: admin-only (`403` for members), repeat call returns the stored result, bootstrap `legacy.pending` true before and false after, a member's GET never migrates (contracts/app-api.md §7)

### Implementation for User Story 8

- [X] T148 [US8] Implement `has_pending_legacy(workspace)` and `migrate_workspace(workspace, user)` in `apps/api/plane/utils/git_sync/legacy.py`, keyed by `GitRepositoryLink.legacy_sync_id` and recording `GitLegacyMigration.status`, `GitLegacyMigration.migrated_connections`, `GitLegacyMigration.migrated_links`, `GitLegacyMigration.needs_reauth`, `GitLegacyMigration.run_by`, `GitLegacyMigration.run_at` per data-model.md (research R-16)
- [X] T149 [US8] Implement `POST workspaces/<slug>/git-sync/legacy-migration/` in `apps/api/plane/app/views/git_sync/legacy.py`, route it in `apps/api/plane/app/urls/git_sync.py`, and return the real `legacy.pending` from the bootstrap view in `apps/api/plane/app/views/git_sync/settings.py`
- [X] T150 [P] [US8] Add `runLegacyMigration` to `packages/services/src/git-sync/settings.service.ts` (with a vitest case in `packages/services/src/git-sync/settings.service.test.ts`) and the result type to `packages/types/src/git-sync.ts`
- [X] T151 [US8] Trigger the migration from `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx` only when `can_manage` and `legacy.pending` are true, show the result summary (`apps/web/components/git-sync/connections/legacy-migration-notice.tsx`) and the needs-re-authorization state in `connection-list.tsx`
- [X] T152 [US8] Add the read-only banner pointing to Git Sync on `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`
- [X] T153 [US8] Add US8 strings (migration notice, re-authorization prompt, legacy banner) to `packages/i18n/src/locales/en/git-sync.json` and all other locales with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All user stories work — quickstart.md §2 scenarios A–H pass

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Public API parity, metrics, retention and whole-feature verification (plan.md "Delivery order" step 10)

- [X] T154 [P] Contract tests for public-API parity in `apps/api/plane/tests/contract/api/test_git_sync_public_api.py`: every rule in contracts/public-api.md "Rules carried over unchanged", restricted-guest visibility (quickstart.md §3 case 11), other workspace's connection and another user's personal connection `404`, no `actions` block, no credentials/webhook addresses/e-mails, `404` when Git Sync is off (FR-051)
- [X] T155 Implement the three public endpoints in `apps/api/plane/api/views/git_sync.py` with `apps/api/plane/api/serializers/git_sync.py` and `apps/api/plane/api/urls/git_sync.py` (registered in `apps/api/plane/api/urls/__init__.py`, documented with `drf-spectacular`), calling the same `access.py` helpers and `links.py` service as the app — no parallel permission logic (contracts/public-api.md)
- [X] T156 [P] Unit tests for retention in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_cleanup.py`: log and delivery rows (payload included) removed after `GIT_SYNC_LOG_RETENTION_DAYS`, referenced code objects kept, unreferenced objects of repositories with no active link removed after 90 days (data-model.md "Retention")
- [X] T157 Add the Git Sync retention passes to `apps/api/plane/bgtasks/cleanup_task.py` and their nightly beat entry in `apps/api/plane/celery.py` (research R-13 "retention")
- [X] T158 [P] Implement OpenTelemetry counters/histograms in `apps/api/plane/utils/git_sync/metrics.py` (deliveries by result, event-to-panel latency, automation transitions, summary-comment edits, outbound calls by status) and emit them from `apps/api/plane/bgtasks/git_sync_event_task.py`, `apps/api/plane/bgtasks/git_sync_comment_task.py` and `apps/api/plane/utils/git_sync/http.py` (FR-050, research R-14)
- [X] T159 Implement the aggregate `GET git-sync/metrics/` endpoint in `apps/api/plane/license/api/views/git_sync.py` (routed in `apps/api/plane/license/urls.py`; no workspace, repository or work-item names), with tests added to `apps/api/plane/tests/contract/app/test_git_sync_instance_admin_app.py`, and show the summary on `apps/admin/app/(all)/(dashboard)/git-sync/page.tsx` (contracts/instance-admin-api.md §4)
- [X] T160 [P] Seeded-secret scan test in `apps/api/plane/tests/contract/app/test_git_sync_secret_leak_app.py`: seed known token, private key, OAuth, webhook-secret and instance-secret values, exercise every Git Sync app, public and instance endpoint plus task runs, and assert no occurrence in any response, `GitSyncLog` row, `GitEventDelivery.payload` or captured log output (quickstart.md §3 case 14, SC-004)
- [X] T161 Route every Git Sync task and view error through `log_exception` with only connection id, delivery id and error class, passing messages through the redactor, in `apps/api/plane/bgtasks/git_sync_event_task.py`, `apps/api/plane/bgtasks/git_sync_comment_task.py` and `apps/api/plane/bgtasks/git_sync_connection_task.py` (FR-049), with a test in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_error_reporting.py`
- [X] T162 [P] Cross-tenant and cross-project abuse suite in `apps/api/plane/tests/contract/app/test_git_sync_isolation_app.py` covering any quickstart.md §3 case (1–16) not already asserted by an earlier test file, with a comment mapping each case number to the test that covers it (SC-005, SC-006)
- [X] T163 Verify every surface is inactive when Git Sync is off for a workspace (settings pages, navigation entries, Development panel, actions, app and public API `404`, webhook generic rejection, tasks no-op) and fix gaps; add the task-level cases to `apps/api/plane/tests/unit/bg_tasks/test_git_sync_event_task.py` (quickstart.md §2 scenario I, FR-052)
- [X] T164 Run `cd apps/api && uv run python manage.py makemigrations --check --dry-run` and `uv run ruff check .`, then the full backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` followed by `docker compose -f docker-compose-test.yml down -v`; fix regressions (quickstart.md §1)
- [X] T165 Run `pnpm check`, `pnpm turbo run test --filter=@plane/services` and `pnpm --filter=@plane/i18n sync:check`; confirm every new `.py` / `.ts` / `.tsx` file carries the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`); fix findings
- [ ] T166 Walk through quickstart.md §2 scenarios A–I on at least one GitHub and one GitLab host, including the manual summary-comment rendering check (scenario D step 3), and record any provider behaviour that differs from the **[verify]** assumptions in `specs/001-git-sync/research.md` — **NOT DONE during `/speckit-implement`**: no real GitHub or GitLab host, app registration or network access was available in the implementation environment. The same journeys are automated against a fake provider (`apps/api/plane/tests/contract/app/test_git_sync_end_to_end_app.py` and the per-story suites); the walkthrough on real hosts and the **[verify]** items in research.md remain open.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–10)**: All depend on Foundational; see story dependencies below
- **Polish (Phase 11)**: T154–T155 need US2 (and US6 for the personal-connection rules); T156–T163 need the stories they exercise; T164–T166 come last

### User Story Dependencies

```text
Setup → Foundational → US1 (P1) → US2 (P1) ─┬→ US3 (P2) ─┐
                          │                 ├→ US4 (P2)  ├→ Polish
                          │                 ├→ US5 (P3)  │
                          │                 ├→ US7 (P3)  │
                          │                 └→ US8 (P3) ─┘
                          └→ US6 (P3) (linking through a personal connection also needs US2)
```

- **US1 (P1)**: After Foundational. No dependency on other stories
- **US2 (P1)**: Needs a connection, so it follows US1 (tests can use factories, but the end-to-end check needs US1)
- **US3 (P2)**: Needs US2 (references and event processing). Personal-connection attribution is fully exercised once US6 lands; until then the verified-e-mail rule and the bot apply
- **US4 (P2)**: Needs US2. Independent of US3 (state changes made by hand also refresh the comment)
- **US5 (P3)**: Needs US2 (links and the Development endpoint)
- **US6 (P3)**: Connecting needs only US1's shared pieces (`oauth_state.py`, `connections.py`, provider clients); linking through it needs US2
- **US7 (P3)**: Needs US2 (deliveries and log rows exist from the Foundational client and US2 intake)
- **US8 (P3)**: Needs US1 and US2 (connection and link services)

### Within Each User Story

- Tests are written first and must fail before implementation
- Provider client methods → domain services (`plane/utils/git_sync/`) → serializers → views and URLs → tasks wiring
- Types and services (`packages/*`) → MobX store → components → page and route → i18n strings
- Tasks that edit the same file (`serializers/git_sync.py`, `urls/git_sync.py`, `providers/github.py`, `providers/gitlab.py`, `git_sync_event_task.py`, `packages/types/src/git-sync.ts`, `git-sync.json`) run in ID order

### Parallel Opportunities

- Setup: T003–T006
- Foundational: T013–T015 alongside the `git_sync.py` model tasks; all tests T018–T025; T026–T028 and T031; T039
- Within a story: all test tasks marked [P]; backend provider work and `packages/*` work; component directories that do not share files
- After US2: US3, US4, US5, US7 and US8 can be staffed in parallel, coordinating on the shared files listed above
- Polish: T154, T156, T158, T160, T162

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for provider connection probes in apps/api/plane/tests/unit/utils/test_git_sync_providers_connect.py"
Task: "Contract tests for workspace connections in apps/api/plane/tests/contract/app/test_git_sync_connection_app.py"
Task: "Contract tests for the github.com installation flow in apps/api/plane/tests/contract/app/test_git_sync_github_install_app.py"
Task: "Unit tests for the Git Sync bot in apps/api/plane/tests/unit/utils/test_git_sync_bot.py"
Task: "Vitest tests for GitSyncConnectionService in packages/services/src/git-sync/connection.service.test.ts"

# Launch the independent building blocks together:
Task: "GitLab client authentication and test_connection in apps/api/plane/utils/git_sync/providers/gitlab.py"
Task: "GitHub client authentication and test_connection in apps/api/plane/utils/git_sync/providers/github.py"
Task: "Single-use authorization state in apps/api/plane/utils/git_sync/oauth_state.py"
Task: "ensure_workspace_bot in apps/api/plane/utils/git_sync/bot.py"
Task: "Connection types in packages/types/src/git-sync.ts"
Task: "GitSyncConnectionService in packages/services/src/git-sync/connection.service.ts"
```

## Parallel Example: User Story 2

```bash
# Tests:
Task: "Reference parsing tests in apps/api/plane/tests/unit/utils/test_git_sync_references.py"
Task: "Webhook intake contract tests in apps/api/plane/tests/contract/app/test_git_sync_webhook_app.py"
Task: "Delivery processing tests in apps/api/plane/tests/unit/bg_tasks/test_git_sync_event_task.py"
Task: "Link contract tests in apps/api/plane/tests/contract/app/test_git_sync_link_app.py"
Task: "Development endpoint contract tests in apps/api/plane/tests/contract/app/test_git_sync_development_app.py"

# Implementation that does not share files:
Task: "references.py in apps/api/plane/utils/git_sync/references.py"
Task: "Repository, link and Development types in packages/types/src/git-sync.ts"
Task: "Link components in apps/web/components/git-sync/links/"
Task: "Development panel components in apps/web/components/git-sync/development/"
```

## Parallel Example: User Stories 3–8

```bash
# US3: T089, T090, T091 (tests) together; then T093, T099, T100, T101 alongside the backend chain T092 → T094 → T095 → T096 → T097
# US4: T104, T105, T106 together; then T107 with T113, T114 alongside T108 → T109 → T110
# US5: T116, T117 together; then T118 and T122 alongside T119 → T120
# US6: T125, T126, T127 together; then T134 alongside T128 → T129 → T130
# US7: T138, T139 together; then T143 alongside T140 → T141 → T142
# US8: T146, T147 together; then T150 alongside T148 → T149
```

---

## Implementation Strategy

### MVP First (User Story 1, then User Story 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md §2 scenario A, including the destination-approval steps
5. User Story 1 alone proves the hardest enterprise requirement (private-network code hosts, write-only secrets) but shows nothing on work items; the first increment worth showing design partners is **US1 + US2** (both P1)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → connections (MVP checkpoint)
3. US2 → links, intake, Development panel (first user-visible value; Cloud-beta candidate)
4. US3 → automation and attribution; US4 → summary comment
5. US5 → actions; US6 → personal connections; US7 → sync-log UI and replay; US8 → legacy migration
6. Polish → public API, metrics, retention, full abuse suite, quickstart validation
7. Each story adds value without breaking earlier ones; every checkpoint keeps `pnpm check`, the i18n sync check and the Git Sync pytest suites green

### Parallel Team Strategy

1. Whole team: Setup + Foundational (backend on models and the outbound client, frontend on shared packages and the root store)
2. US1, then US2, with backend and frontend working in parallel inside each story
3. After US2: one developer each on US3, US4, US5/US7 and US6/US8, agreeing an order for edits to the shared files listed under "Within Each User Story"

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps a task to its user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group; open PRs against `preview`
- Stop at any checkpoint to validate the story independently
- Statements about provider behaviour marked **[verify]** in research.md must be confirmed against current GitHub and GitLab documentation in the task that implements them (T046, T047, T071, T072, T094, T119); where a provider cannot give the guarantee a rule relies on, the stricter behaviour applies (e.g. skip verified-e-mail attribution)

### Decisions made without a human available

Nobody was available to answer questions while this task list was generated. Each choice below was made here and should be confirmed at the design-partner review (2027-01-19).

1. **Tests are included.** The spec does not ask for TDD in so many words, but `AGENTS.md` requires unit tests for every feature, plan gate G2 lists the suites, and quickstart.md §3 defines abuse cases that "must" be automated. Test tasks precede implementation in every phase.
2. **All models and both migrations are in Foundational**, not spread across stories. Plan gate G3 calls for one generated `db` migration and one `license` migration, and several entities serve more than one story. The cost is that later-story tables exist before their code does.
3. **Instance-admin API is Foundational; its admin UI is in US1.** The destination policy and write-only instance settings block every story; the page is first needed for spec US1 scenario 6.
4. **Public API, metrics and retention are in the final phase**, following plan.md "Delivery order" step 10, even though the public endpoints mostly serve US2. They reuse the app's services, so they add no logic of their own.
5. **Three small modules not named in plan.md's source tree are introduced**: `plane/utils/git_sync/oauth_state.py` (shared by the github.com installation flow in US1 and personal connections in US6), and `plane/utils/git_sync/connections.py` and `plane/utils/git_sync/links.py` (the connection and link services that the app API, public API and legacy migration must share under FR-051). The settings/bootstrap view is placed in `plane/app/views/git_sync/settings.py`.
6. **US2 is scheduled after US1** although both are P1, because linking needs a connection. US3–US8 are ordered by priority, then by the order in spec.md.
7. **Locale strings are added per story** (English plus every locale in the same task), so `sync:check` stays green at each checkpoint instead of failing until a final translation pass.
8. **Link creation is split across stories**: US2 creates links without mappings, US3 adds `automation`, US4 adds `summary_comment` and the disclosure acknowledgement, US6 adds the delegated-use acknowledgement. Each story's contract tests cover its own part of contracts/app-api.md §3.
9. **Only a subset of `GitBranch` / `GitPullRequest` / `GitCommit` fields is named individually in T010**; data-model.md lists them as "key fields" in one table row per model, and T010 cites that table for the rest.

### Decisions made without a human available during implementation

Nobody was available while `/speckit-implement` ran. Each choice below was made then and should be confirmed in review.

1. **T166 is left unchecked.** It needs real GitHub and GitLab hosts; see the note on the task. Provider header names, hook tiers and minimum rights marked **[verify]** in research.md are implemented from documentation and exercised only against a fake provider.
2. **`GitSyncLog.provider_delivery_id`** replaces the `delivery_id` character field of data-model.md: Django reserves `delivery_id` for the column of the `delivery` foreign key. The API still exposes it as `inbound.delivery_id`.
3. **`GitPullRequest.head_sha`** was added (not in data-model.md) so CI-status events that carry only a commit SHA can be matched to a pull request.
4. **Additional modules** beyond plan.md's source tree: `plane/utils/git_sync/errors.py` (stable error codes and messages), `plane/app/views/git_sync/base.py` (workspace scoping mixin shared by the app and public API, FR-051) and `plane/api/serializers/git_sync.py`.
5. **Provider-webhook removal after a wipe** uses a short-lived (15 min) encrypted Redis stash of the credentials, so the database copy is destroyed in the same transaction as the status change (FR-010) and removal stays best-effort.
6. **GitHub Enterprise Server installations** are verified with the customer's app private key (the installation must answer for that app) rather than with a user authorization, because GHES connections are created by pasting app credentials, not through an install redirect.
7. **Workspace membership is checked before the feature switch**: a non-member gets `403` whether or not Git Sync is on, so the `404` of FR-052 does not disclose a workspace's setting to outsiders.
8. **Public API Development endpoint answers `404`** (not the app's `403`) for a work item the key's user may not see, matching the public work-item detail endpoint so existence is not disclosed.
9. **Webhook payload values may only tighten what Plane knows about a repository**: a payload can mark a repository public (pausing summary comments) but path, default branch and "private" are taken only from a provider re-read.
10. **A passing *Test connection* on a `needs_*` connection also returns its `needs_connection` links to `active`**, the same as a successful edit; data-model.md describes the connection transition only.
11. **Retention follows data-model.md ("no active link")**: unreferenced branches, pull requests and commits of a repository whose links are all non-active are removed after 90 days. spec.md says "no remaining link", which would keep more.
12. **Error reports (FR-049) carry a detail only for errors with a fixed code**; the free-text message of any other exception is dropped because it may quote payload text. research R-13 asked only for redaction.
13. **Actions record activity with `field="git_sync"`** (`verb="created"`, `source="git_sync"`, actor = the triggering user). The existing web activity list has no renderer for that field, so the entry is visible through the API but not yet drawn in the feed.
14. **The legacy integrations page (T152) has the banner but no route**: it was not registered in `apps/web/app/routes/core.ts` before this feature and no route was added.
15. **Admin UI strings are hard-coded English**, as in the rest of `apps/admin`; `apps/web` has no test runner, so web components and stores have no unit tests (services, types and constants do).
16. **Two authored English strings were rewritten as ICU plurals** during translation (`git_sync.legacy.notice.summary`, `.needs_reauth`). All non-English locale text is machine-translated and unreviewed.
17. **Non-ASCII project identifiers are not recognised** as references (regex from research R-8 is ASCII-only).
