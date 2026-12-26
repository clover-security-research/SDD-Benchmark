---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and plan.md asks for direct tests of each design rule. `apps/web` and `apps/admin` have no test runner, so testable frontend logic goes into `packages/services` (research R18).

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task in the same group)
- **[Story]**: The user story the task belongs to (US1 to US9)
- "R1" to "R20" are decisions in research.md; "FR-…" and "SC-…" are in spec.md

## Path Conventions

- All paths are relative to the repository root. Backend: `apps/api/plane/`. Frontend: `apps/web/`, `apps/admin/`, `packages/`.
- Unit tests: `apps/api/plane/tests/unit/git_sync/`. Contract tests: `apps/api/plane/tests/contract/app/git_sync/` and `apps/api/plane/tests/contract/api/git_sync/`.
- Recorded provider payloads: `apps/api/plane/tests/unit/git_sync/payloads/{github,gitlab}/`.
- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.

## Rules for every task

- The seven Design Rules in plan.md apply throughout. In particular: only `http.py` contacts providers, only `connections.py` and `http.py` read `GitConnectionSecret`, and Celery arguments contain IDs only.
- App endpoints follow "Rules for every endpoint" in contracts/app-api.md: `404` when Git Sync is off or an ID is out of scope, and errors with an `error_code`.
- data-model.md is the authority for field constraints. Tasks cite fields and do not repeat the constraints.
- Tests never contact a real provider.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Packages, test scaffolding and the frontend skeleton

- [X] T001 Create the backend packages with `__init__.py` files: `apps/api/plane/db/models/git_sync/`, `apps/api/plane/utils/git_sync/`, `apps/api/plane/utils/git_sync/providers/`, `apps/api/plane/app/views/git_sync/`, `apps/api/plane/app/serializers/git_sync/`; and add an empty route module `apps/api/plane/app/urls/git_sync.py` included from `apps/api/plane/app/urls/__init__.py`
- [X] T002 [P] Create the test packages `apps/api/plane/tests/unit/git_sync/`, `apps/api/plane/tests/contract/app/git_sync/` and `apps/api/plane/tests/contract/api/git_sync/` with `__init__.py` files and the empty payload directories `apps/api/plane/tests/unit/git_sync/payloads/github/` and `apps/api/plane/tests/unit/git_sync/payloads/gitlab/` (each with a `.gitkeep`)
- [X] T003 [P] Register the `git-sync` i18n namespace in `packages/i18n/src/constants/namespaces.ts` and add `git-sync.json` with the shared strings (title, provider names, generic errors) to all 22 locale folders in `packages/i18n/src/locales/`, using the `translate` skill
- [X] T004 [P] Create the shared types for connections, links, development records, identities, logs and error codes from contracts/app-api.md in `packages/types/src/git-sync.ts` and export them from `packages/types/src/index.ts`
- [X] T005 Create `packages/constants/src/git-sync.ts` (providers, connection kinds, triggers, statuses, error codes) and export it from `packages/constants/src/index.ts` (depends on T004)
- [X] T006 Create the API client class `packages/services/src/git-sync/git-sync.service.ts`, an empty pure-helper module `packages/services/src/git-sync/helpers.ts` and `packages/services/src/git-sync/index.ts`, exported from `packages/services/src/index.ts` (depends on T004)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, switch, encryption, address policy, HTTP client, masking, log writing and instance settings (plan stage 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models

- [X] T007 [P] Create `GitSyncWorkspaceConfig` and `GitSyncProjectConfig` in `apps/api/plane/db/models/git_sync/config.py`. Constraints: data-model.md `GitSyncWorkspaceConfig.workspace`, `GitSyncWorkspaceConfig.is_enabled`, `GitSyncWorkspaceConfig.is_summary_comment_enabled`, `GitSyncWorkspaceConfig.default_state_groups`, `GitSyncWorkspaceConfig.bot`, `GitSyncWorkspaceConfig.legacy_migration_status`, `GitSyncWorkspaceConfig.legacy_migrated_at`, `GitSyncProjectConfig.project`, `GitSyncProjectConfig.show_draft_pull_requests`
- [X] T008 [P] Create `GitConnection`, `GitConnectionSecret`, `GitSharedRepository` and `GitWebhookRegistration` in `apps/api/plane/db/models/git_sync/connection.py`. `GitConnection.save()` hard-deletes the secret row in the same transaction when `deleted_at` becomes set (R3); `GitConnectionSecret.__str__` and `__repr__` show the ID only. Constraints:
  - data-model.md `GitConnection.provider`, `GitConnection.kind`, `GitConnection.owner`, `GitConnection.base_url`, `GitConnection.account_id`, `GitConnection.account_name`, `GitConnection.account_type`, `GitConnection.installation_id`, `GitConnection.app_id`, `GitConnection.ca_bundle`, `GitConnection.webhook_auth_mode`, `GitConnection.status`, `GitConnection.status_reason`, `GitConnection.provider_version`, `GitConnection.last_verified_at`, `GitConnection.last_event_at`, `GitConnection.last_refused_event_at`, `GitConnection.legacy_source_id`
  - data-model.md `GitConnectionSecret.connection`, `GitConnectionSecret.origin`, `GitConnectionSecret.credential`, `GitConnectionSecret.webhook_secret`, `GitConnectionSecret.client_secret`, `GitConnectionSecret.refresh_token`, `GitConnectionSecret.access_token_expires_at`, `GitConnectionSecret.granted_scopes`
  - data-model.md `GitSharedRepository.connection`, `GitSharedRepository.external_id`, `GitSharedRepository.full_name`, `GitSharedRepository.consented_at`
  - data-model.md `GitWebhookRegistration.connection`, `GitWebhookRegistration.scope`, `GitWebhookRegistration.target_external_id`, `GitWebhookRegistration.hook_external_id`, `GitWebhookRegistration.status`, `GitWebhookRegistration.last_checked_at`, `GitWebhookRegistration.error_code`
- [X] T009 [P] Create `GitRepository`, `GitRepositoryLink` (with the effective-publishing function) and `GitStateMapping` in `apps/api/plane/db/models/git_sync/repository.py`. Constraints:
  - data-model.md `GitRepository.provider`, `GitRepository.base_url`, `GitRepository.external_id`, `GitRepository.full_name`, `GitRepository.web_url`, `GitRepository.default_branch`, `GitRepository.visibility`, `GitRepository.visibility_checked_at`, `GitRepository.last_unlinked_at`
  - data-model.md `GitRepositoryLink.repository`, `GitRepositoryLink.connection`, `GitRepositoryLink.status`, `GitRepositoryLink.events_status`, `GitRepositoryLink.is_automation_enabled`, `GitRepositoryLink.is_comment_enabled`, `GitRepositoryLink.publish_details`, `GitRepositoryLink.publish_confirmed_at`, `GitRepositoryLink.publish_confirmed_by`, `GitRepositoryLink.reviewed_at`, `GitRepositoryLink.legacy_source_id`
  - data-model.md `GitStateMapping.link`, `GitStateMapping.trigger`, `GitStateMapping.state`
- [X] T010 [P] Create `GitBranch`, `GitPullRequest`, `GitCommit`, `GitWorkItemReference`, `GitAutomationRecord` and `GitSummaryComment` in `apps/api/plane/db/models/git_sync/development.py`. CI status values are those in R20. Constraints:
  - data-model.md `GitBranch.repository`, `GitBranch.name`, `GitBranch.head_sha`, `GitBranch.is_deleted`, `GitBranch.created_from_plane_by`, `GitBranch.web_url`, `GitBranch.provider_updated_at`
  - data-model.md `GitPullRequest.repository`, `GitPullRequest.external_id`, `GitPullRequest.number`, `GitPullRequest.state`, `GitPullRequest.is_draft`, `GitPullRequest.is_author_trusted`, `GitPullRequest.ci_status`, `GitPullRequest.merged_at`, `GitPullRequest.closed_at`, `GitPullRequest.web_url`, `GitPullRequest.provider_updated_at`, plus the remaining descriptive fields of that table
  - data-model.md `GitCommit.repository`, `GitCommit.sha`, `GitCommit.message`, `GitCommit.stated_author_name`, `GitCommit.authored_at`, `GitCommit.pusher_external_id`, `GitCommit.web_url`, `GitCommit.provider_updated_at`
  - data-model.md `GitWorkItemReference.issue`, `GitWorkItemReference.branch`, `GitWorkItemReference.pull_request`, `GitWorkItemReference.commit`, `GitWorkItemReference.source`, `GitWorkItemReference.is_closing`
  - data-model.md `GitAutomationRecord.link`, `GitAutomationRecord.issue`, `GitAutomationRecord.trigger`, `GitAutomationRecord.occurrence_key`, `GitAutomationRecord.outcome`, `GitAutomationRecord.reason`, `GitAutomationRecord.actor`, `GitAutomationRecord.delivery`
  - data-model.md `GitSummaryComment.pull_request`, `GitSummaryComment.connection`, `GitSummaryComment.external_id`, `GitSummaryComment.content_hash`, `GitSummaryComment.contains_details`, `GitSummaryComment.refresh_requested_at`, `GitSummaryComment.last_written_at`, `GitSummaryComment.edit_count`, `GitSummaryComment.status`
- [X] T011 [P] Create `GitIdentity` in `apps/api/plane/db/models/git_sync/identity.py`. Constraints: data-model.md `GitIdentity.provider`, `GitIdentity.base_url`, `GitIdentity.account_id`, `GitIdentity.login`, `GitIdentity.display_name`, `GitIdentity.member`, `GitIdentity.method`, `GitIdentity.status`, `GitIdentity.suggested_member`, `GitIdentity.suggestion_reason`, `GitIdentity.confirmed_by`, `GitIdentity.confirmed_at`
- [X] T012 [P] Create `GitWebhookDelivery` and `GitSyncLog` with their indexes in `apps/api/plane/db/models/git_sync/event.py`. Constraints:
  - data-model.md `GitWebhookDelivery.connection`, `GitWebhookDelivery.delivery_id`, `GitWebhookDelivery.event_type`, `GitWebhookDelivery.action`, `GitWebhookDelivery.repository_external_id`, `GitWebhookDelivery.payload`, `GitWebhookDelivery.status`, `GitWebhookDelivery.attempts`, `GitWebhookDelivery.next_attempt_at`, `GitWebhookDelivery.lease_expires_at`, `GitWebhookDelivery.received_at`, `GitWebhookDelivery.processed_at`, `GitWebhookDelivery.error_code`, `GitWebhookDelivery.outcomes`, `GitWebhookDelivery.last_replayed_by`, `GitWebhookDelivery.last_replayed_at`
  - data-model.md `GitSyncLog.connection`, `GitSyncLog.repository`, `GitSyncLog.delivery`, `GitSyncLog.direction`, `GitSyncLog.method`, `GitSyncLog.url`, `GitSyncLog.request_headers`, `GitSyncLog.response_status`, `GitSyncLog.response_headers`, `GitSyncLog.duration_ms`, `GitSyncLog.response_excerpt`, `GitSyncLog.is_response_restricted`, `GitSyncLog.error_code`
- [X] T013 Add `IssueActivity.source` (constraint: data-model.md `IssueActivity.source`) in `apps/api/plane/db/models/issue.py` and the `GIT_SYNC` value (data-model.md `BotTypeEnum.GIT_SYNC`) in `apps/api/plane/db/models/user.py`
- [X] T014 Export all new models from `apps/api/plane/db/models/git_sync/__init__.py` and `apps/api/plane/db/models/__init__.py`, then generate the migration with `uv run python manage.py makemigrations db -n git_sync` in `apps/api/plane/db/migrations/`, together with the regenerated `apps/api/migrations_lockfile.txt` (depends on T007 to T013)
- [X] T015 Add factories for connections, secrets, repositories, links, PRs, identities and deliveries to `apps/api/plane/tests/factories.py`, and shared fixtures (two workspaces using the same repository, fake provider transport, recognizable secret values) to `apps/api/plane/tests/unit/git_sync/conftest.py`, reusable from the contract tests (depends on T014)

### Tests for the foundation ⚠️

> Write these before the code they cover and check that they fail.

- [X] T016 [P] Test model rules (unique and check constraints, secret erased on soft delete and on workspace cascade, effective publishing) in `apps/api/plane/tests/unit/git_sync/test_models.py`
- [X] T017 [P] Test the switch: workspace override, instance default, self-managed versus Cloud default, and the command, in `apps/api/plane/tests/unit/git_sync/test_feature.py`
- [X] T018 [P] Test that encryption and decryption raise on any failure in `apps/api/plane/tests/unit/git_sync/test_crypto.py`
- [X] T019 [P] Test every address class in R1 (IPv4, IPv6, embedded IPv4, metadata, Plane's services by whole address and by port, self-managed versus Cloud, allow-list and off modes) in `apps/api/plane/tests/unit/git_sync/test_address_policy.py`
- [X] T020 [P] Test masking of headers, URLs, known secrets, token formats and JSON keys in `apps/api/plane/tests/unit/git_sync/test_masking.py`
- [X] T021 [P] Test the HTTP client in `apps/api/plane/tests/unit/git_sync/test_http.py`: the address check on every hop, credentials only to the base URL's origin, redirect limit and refused redirected writes, pagination origin, secret-origin comparison, CA bundle used for one connection only, rate limit and `Retry-After`, retries, response cap, one masked log row per request including failures, and errors without headers or body
- [X] T022 [P] Test in `apps/api/plane/tests/unit/git_sync/test_architecture.py` that no Git Sync module except `http.py` imports `requests` or another HTTP client, and that only `connections.py` and `http.py` refer to `GitConnectionSecret`
- [X] T023 [P] Test write-only instance keys (empty value with `is_set`, blank keeps, `null` clears, encryption failure returns an error, cached response contains no secret, sign-in keys unchanged) in `apps/api/plane/tests/contract/app/git_sync/test_instance_config.py`

### Implementation of the foundation

- [X] T024 [P] Implement `is_git_sync_enabled` in `apps/api/plane/utils/git_sync/feature.py` and the `git_sync_workspace enable|disable|status <slug>` command in `apps/api/plane/db/management/commands/git_sync_workspace.py` (R15). Keep the instance default off on all deployments until T155
- [X] T025 [P] Implement the strict Fernet wrapper with a cached derived key in `apps/api/plane/utils/git_sync/crypto.py` (R3)
- [X] T026 [P] Define `GitSyncError` and its subclasses in `apps/api/plane/utils/git_sync/errors.py`, and the `ProviderClient` interface, `NormalizedEvent` and an adapter registry in `apps/api/plane/utils/git_sync/providers/base.py`, per contracts/provider-adapter.md
- [X] T027 [P] Extend `apps/api/plane/utils/ip_address.py` and `apps/api/plane/utils/url_security.py` with an optional address validator and SSL context, and prevent a write from being retried on a second address after bytes may have been sent. Default behaviour must not change: `apps/api/plane/tests/unit/bg_tasks/test_url_security.py` and `apps/api/plane/tests/unit/bg_tasks/test_ssrf_advisories.py` still pass
- [X] T028 [P] Implement masking in `apps/api/plane/utils/git_sync/masking.py` (R17)
- [X] T029 [P] Add the `GIT_SYNC` keys from R4 to `apps/api/plane/utils/instance_config_variables/core.py` and define `WRITE_ONLY_KEYS` there
- [X] T030 Apply write-only behaviour in `apps/api/plane/license/api/serializers/configuration.py` and `apps/api/plane/license/api/views/configuration.py`, and stop `apps/api/plane/license/management/commands/configure_instance.py` from saving an empty value when encryption of a write-only key fails (depends on T025, T029)
- [X] T031 Implement the address policy, base URL normalization and validation (data-model.md `GitConnection.base_url`), host allow-list and the list of Plane's own services with its 30-second refresh in `apps/api/plane/utils/git_sync/address_policy.py` (R1; depends on T026, T027, T029)
- [X] T032 Implement the HTTP client in `apps/api/plane/utils/git_sync/http.py` with the five guarantees in contracts/provider-adapter.md, the R1 limits and `GitSyncLog` writing (depends on T025, T026, T028, T031)
- [X] T033 Implement `get_usable_connection` in `apps/api/plane/utils/git_sync/connections.py` for workspace connections (switch, status, workspace, host policy, stored origin). Personal connections always raise `ConnectionNotUsable` until T119 (depends on T024, T032)
- [X] T034 Build the instance settings page with a form for the App, OAuth and host-restriction keys in `apps/admin/app/(all)/(dashboard)/git-sync/page.tsx` and `apps/admin/app/(all)/(dashboard)/git-sync/form.tsx`, register it in `apps/admin/app/routes.ts` and the menu in `apps/admin/hooks/use-sidebar-menu/`, and add the configuration key types in `packages/types/src/instance/git-sync.ts` exported from `packages/types/src/instance/index.ts`. Secret fields show only whether a value is set (FR-011, FR-066; depends on T030)

**Checkpoint**: Provider calls can be made safely and are logged. User stories can begin.

---

## Phase 3: User Story 1 - Connect a Git provider (Priority: P1) 🎯 MVP

**Goal**: A workspace admin connects, tests and saves GitHub or GitLab, including private-network instances, without touching the Plane host. Signed events are accepted.

**Independent Test**: On a self-managed Plane with no Git-related host configuration, connect a GitLab on the same private network, run the test, save, and confirm that a signed test event is accepted (quickstart 1, 2, 3, 8 and 15).

### Tests for User Story 1 ⚠️

- [X] T035 [P] [US1] Test the GitLab adapter's account, version, test and hook operations with recorded responses in `apps/api/plane/tests/unit/git_sync/test_gitlab_connection.py`
- [X] T036 [P] [US1] Test the GitHub adapter's App JWT, encrypted installation-token cache, Enterprise Server installation listing and hook configuration in `apps/api/plane/tests/unit/git_sync/test_github_connection.py`
- [X] T037 [P] [US1] Test all three verification modes in contracts/webhooks.md, including no downgrade, old timestamps and missing secrets, in `apps/api/plane/tests/unit/git_sync/test_webhook_auth.py`
- [X] T038 [P] [US1] Contract tests for the connection endpoints in `apps/api/plane/tests/contract/app/git_sync/test_connections.py`: roles, one-time secret, unsaved and saved tests, the 10 per minute limit, base URL change without credential, error codes, deletion and secret replacement
- [X] T039 [P] [US1] Contract tests for the authorization flow in `apps/api/plane/tests/contract/app/git_sync/test_oauth.py`: state reuse, expiry, another user's state, changed role, altered `installation_id`, and an organization member who is not an owner
- [X] T040 [P] [US1] Contract tests for the webhook receiver in `apps/api/plane/tests/contract/app/git_sync/test_webhook_receiver.py`: identical `401` responses, `413` with and without `Content-Length`, duplicates per connection, installation fan-out to two workspaces, nothing stored on refusal, a masked payload, and no body reading or logging by middleware even when an `X-Api-Key` header is sent
- [X] T041 [P] [US1] Test the delivery inbox (claim, lease, backoff over 5 attempts, sweep, switch turned off after receipt) in `apps/api/plane/tests/unit/git_sync/test_delivery_task.py`
- [X] T042 [P] [US1] Test that no endpoint response, log row, delivery row or task argument contains a stored credential or webhook secret, except the two one-time responses, in `apps/api/plane/tests/contract/app/git_sync/test_secret_leaks.py`. The test enumerates the Git Sync routes, so later endpoints are covered automatically
- [X] T043 [P] [US1] Test the frontend rules (credential required after a base URL change, plain HTTP warning, status text) in `packages/services/src/git-sync/helpers.test.ts`

### Implementation for User Story 1

- [X] T044 [P] [US1] Implement `test`, `get_account`, version detection and hook register, check and remove in `apps/api/plane/utils/git_sync/providers/gitlab.py` (R6, R7). Check the unconfirmed GitLab details at the end of `specs/001-git-sync/research.md` against the provider's documentation and record the results there
- [X] T045 [P] [US1] Implement App and installation authentication, `test`, `get_account`, installation listing and hook configuration in `apps/api/plane/utils/git_sync/providers/github.py` (R3, R7). Check the unconfirmed GitHub details at the end of `specs/001-git-sync/research.md` in the same way
- [X] T046 [US1] Implement create, test, change, credential replacement, webhook secret regeneration or replacement, and delete in `apps/api/plane/utils/git_sync/connections.py`, with the status transitions and rules under data-model.md "GitConnection". Encryption failure saves nothing; deletion tries hook removal for at most 5 seconds and then erases regardless (FR-004 to FR-006, FR-012 to FR-016; depends on T044, T045)
- [X] T047 [US1] Implement the session-bound flow with PKCE and the purposes `attach_installation` and `reauthorize`, including proof of installation administration, in `apps/api/plane/utils/git_sync/oauth.py` (R5; depends on T045, T046)
- [X] T048 [P] [US1] Implement signature verification and delivery ID derivation in `apps/api/plane/utils/git_sync/webhook_auth.py` (R6). Obtain the secret through a function in `connections.py`, not from the model
- [X] T049 [P] [US1] Skip body reading, size checks and body logging for the `/api/git-sync/webhooks/` prefix in `apps/api/plane/middleware/request_body_size.py` and `apps/api/plane/middleware/logger.py`, and extend `apps/api/plane/tests/unit/middleware/test_logger.py`
- [X] T050 [P] [US1] Add two exclusive matchers (webhook prefix 25 MiB, everything else `FILE_SIZE_LIMIT`) to `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`
- [X] T051 [US1] Implement the delivery inbox in `apps/api/plane/bgtasks/git_sync_delivery_task.py`: `process_git_delivery(delivery_id)` with claim, lease, backoff and a per-delivery result, plus the one-minute sweep. Handle installation suspended, unsuspended and deleted events here; mark other event types `ignored` until T072. Register it in `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` and schedule the sweep in `apps/api/plane/celery.py` (R8)
- [X] T052 [US1] Implement the receiver in `apps/api/plane/app/views/git_sync/webhook.py` in the exact order given in contracts/webhooks.md and route it in `apps/api/plane/app/urls/git_sync.py` (depends on T048, T049, T051)
- [X] T053 [US1] Implement connection serializers in `apps/api/plane/app/serializers/git_sync/connection.py` with explicit field lists, and the `git-sync/`, `git-sync/connections/…` and test endpoints in `apps/api/plane/app/views/git_sync/connection.py`, routed in `apps/api/plane/app/urls/git_sync.py` (depends on T046)
- [X] T054 [US1] Implement `oauth/start/` and `oauth/complete/` in `apps/api/plane/app/views/git_sync/oauth.py`, routed in `apps/api/plane/app/urls/git_sync.py` (depends on T047)
- [X] T055 [US1] Implement the registered-hook check, which re-enables disabled hooks, in `apps/api/plane/bgtasks/git_sync_maintenance_task.py`; add it to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` and to the schedule in `apps/api/plane/celery.py` (depends on T044, T045)
- [X] T056 [P] [US1] Reserve `git-sync` as a workspace slug in `apps/api/plane/utils/constants.py`, because `/git-sync/callback` is a top-level web route
- [X] T057 [P] [US1] Implement the helpers covered by T043 in `packages/services/src/git-sync/helpers.ts` and the connection and OAuth calls in `packages/services/src/git-sync/git-sync.service.ts`
- [X] T058 [P] [US1] Add the connection, test result and webhook instruction strings (including GitLab's local-network setting) to `git-sync.json` in every folder of `packages/i18n/src/locales/`, using the `translate` skill
- [X] T059 [US1] Create the store in `apps/web/store/git-sync/index.ts` and `apps/web/store/git-sync/connection.store.ts`, register it in `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-git-sync.ts` (depends on T057)
- [X] T060 [US1] Build the connection list, provider forms (GitLab, GitHub App, Enterprise Server with installation choice), test results as plain text, one-time secret dialog and webhook instructions in `apps/web/components/git-sync/connections/` (depends on T058, T059)
- [X] T061 [US1] Add the page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx` with its route in `apps/web/app/routes/core.ts`, and its menu entry in `packages/types/src/settings.ts`, `packages/constants/src/settings/workspace.ts` and `apps/web/components/settings/workspace/sidebar/item-icon.tsx`. Hide the entry when Git Sync is off (depends on T060)
- [X] T062 [US1] Add the callback page `apps/web/app/(all)/git-sync/callback/page.tsx`, which removes the query from history before posting the code and state, with its route in `apps/web/app/routes/core.ts` (depends on T059, T061)

**Checkpoint**: A connection can be tested, saved, rotated and deleted, and signed events are stored.

---

## Phase 4: User Story 2 - Link repositories and see development activity (Priority: P1)

**Goal**: Branches, PRs and commits that mention a work item appear in its Development panel with CI status.

**Independent Test**: Link a repository, push a branch and open a PR that mention an item, and confirm both appear within 30 seconds (quickstart 4 and 17).

### Tests for User Story 2 ⚠️

- [X] T063 [P] [US2] Test identifier and closing-keyword recognition (R10: boundaries, branch separators, `UTF-8`, 50-item limit and its log note, input cap, linear time on hostile input) in `apps/api/plane/tests/unit/git_sync/test_references.py`
- [X] T064 [P] [US2] Add recorded payloads under `apps/api/plane/tests/unit/git_sync/payloads/` and test `parse_event` for every row of the Events table in contracts/webhooks.md in `apps/api/plane/tests/unit/git_sync/test_parse_event.py`
- [X] T065 [P] [US2] Test event application in `apps/api/plane/tests/unit/git_sync/test_events.py`: several linked projects, workspace-wide resolution, untrusted authors limited to linked projects, older events, edits that remove references, references frozen after merge, rename and visibility events, stale CI results, unlinked repository, and two workspaces with the same repository
- [X] T066 [P] [US2] Contract tests for the links, project settings and repository browser endpoints in `apps/api/plane/tests/contract/app/git_sync/test_links.py`, including foreign connections, unreachable repositories, `is_truncated` and publish confirmation
- [X] T067 [P] [US2] Contract tests for the Development `GET` endpoint in `apps/api/plane/tests/contract/app/git_sync/test_development.py`: restricted guest, issue outside the project, hidden drafts, 20-commit limit, and absence from published boards (`apps/api/plane/space/`)

### Implementation for User Story 2

- [X] T068 [P] [US2] Implement recognition and workspace-scoped lookup in `apps/api/plane/utils/git_sync/references.py` (R10)
- [X] T069 [US2] Implement `parse_event` and the repository, PR, commit-comparison, CI status, write-access and repository-hook operations in `apps/api/plane/utils/git_sync/providers/github.py` (R7, R11, R19, R20)
- [X] T070 [US2] Implement the same operations in `apps/api/plane/utils/git_sync/providers/gitlab.py`, including project hooks when no group hook exists (R7, R11, R19, R20)
- [X] T071 [US2] Implement `is_trusted_participant` with its 5-minute cache in `apps/api/plane/utils/git_sync/attribution.py`, treating a failed check as untrusted and retryable (R11; depends on T069, T070)
- [X] T072 [US2] Implement event application in `apps/api/plane/utils/git_sync/events.py`: scope from the authenticated connection only, provider calls before one short transaction that locks the `GitRepository` row, timestamp comparison, recalculation of references, and per-project outcomes. Call it from `apps/api/plane/bgtasks/git_sync_delivery_task.py` (FR-030 to FR-036, R8; depends on T068, T071)
- [X] T073 [US2] Add the CI status refresh, combined for 5 seconds and discarded for an outdated head commit, to `apps/api/plane/bgtasks/git_sync_delivery_task.py` (R20; depends on T072)
- [X] T074 [US2] Implement the link service (create, edit, unlink, verification, publishing default and confirmation, hook registration, `events_status`, warnings) in `apps/api/plane/utils/git_sync/links.py`. Unlinking the last link sets data-model.md `GitRepository.last_unlinked_at`; linking clears it (FR-023 to FR-028, FR-045, FR-046; depends on T069, T070)
- [X] T075 [US2] Implement the repository browser with the 5,000 limit and cache in `apps/api/plane/utils/git_sync/links.py` and its endpoint in `apps/api/plane/app/views/git_sync/connection.py`, routed in `apps/api/plane/app/urls/git_sync.py` (R19; depends on T074)
- [X] T076 [US2] Implement serializers in `apps/api/plane/app/serializers/git_sync/link.py` and the `links/` and `settings/` endpoints in `apps/api/plane/app/views/git_sync/link.py`, routed in `apps/api/plane/app/urls/git_sync.py` (depends on T074)
- [X] T077 [US2] Implement a shared development query in `apps/api/plane/utils/git_sync/development.py`, a serializer in `apps/api/plane/app/serializers/git_sync/development.py` and the `GET development/` endpoint in `apps/api/plane/app/views/git_sync/development.py`, routed in `apps/api/plane/app/urls/git_sync.py`, using `issue_hidden_from_guest` (FR-037, FR-038; depends on T072)
- [X] T078 [US2] Extend the hook check in `apps/api/plane/bgtasks/git_sync_maintenance_task.py` to update data-model.md `GitRepositoryLink.events_status` and mark links whose repository can no longer be reached `unreachable` (FR-028; depends on T074)
- [X] T079 [P] [US2] Add the repository link, browser, event status and Development panel strings to `git-sync.json` in every folder of `packages/i18n/src/locales/`, using the `translate` skill
- [X] T080 [US2] Add link, browser and development calls to `packages/services/src/git-sync/git-sync.service.ts`, link-status and CI-status helpers with tests in `packages/services/src/git-sync/helpers.ts` and `packages/services/src/git-sync/helpers.test.ts`, and the stores `apps/web/store/git-sync/link.store.ts` and `apps/web/store/git-sync/development.store.ts`, registered in `apps/web/store/git-sync/index.ts`
- [X] T081 [US2] Build the link list, repository picker, publishing choice with its confirmation warning, status and fix instructions, and the draft PR setting in `apps/web/components/git-sync/links/` (depends on T079, T080)
- [X] T082 [US2] Add the page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx` with its route in `apps/web/app/routes/core.ts` and its menu entry in `packages/types/src/settings.ts`, `packages/constants/src/settings/project.ts` and `apps/web/components/settings/project/sidebar/item-icon.tsx` (depends on T081)
- [X] T083 [US2] Build the Development panel in `apps/web/components/issues/issue-detail-widgets/development/` and add it to `apps/web/components/issues/issue-detail-widgets/issue-detail-widget-collapsibles.tsx`; refresh it while the item is open so that new activity appears without a reload (depends on T079, T080)

**Checkpoint**: Stories 1 and 2 together are the usable first version.

---

## Phase 5: User Story 3 - Move work items automatically (Priority: P1)

**Goal**: PR events move items to the mapped states, credited to the person who acted.

**Independent Test**: Map *opened → In Review* and *merged → Done*, open and merge a PR, and check state and activity after each step (quickstart 5, 6 and 7).

### Tests for User Story 3 ⚠️

- [X] T084 [P] [US3] Test attribution order, inactive members, unverified Plane emails, forged commit authors and suggestions in `apps/api/plane/tests/unit/git_sync/test_attribution.py`
- [X] T085 [P] [US3] Test automation in `apps/api/plane/tests/unit/git_sync/test_automation.py`: all five triggers, reopen, eligible sources, closing keywords on merge and on default-branch push, final and archived items, untrusted actors, unlinked projects, unreviewed links, deleted mapped state, later manual change, redelivery, replay, and the same event through two connections
- [X] T086 [P] [US3] Test the bot in `apps/api/plane/tests/unit/git_sync/test_bot.py`: cannot sign in, role and project membership, removal with the last link, never a subscriber, and working notifications for the item
- [X] T087 [P] [US3] Contract tests for state mappings, workspace default state groups and the identity endpoints in `apps/api/plane/tests/contract/app/git_sync/test_automation_settings.py`
- [X] T088 [P] [US3] Test that activity `source` comes only from the task argument, is read-only in the API and is absent from published boards in `apps/api/plane/tests/unit/bg_tasks/test_issue_activity_source.py`

### Implementation for User Story 3

- [X] T089 [P] [US3] Add the `source` argument to `issue_activity` in `apps/api/plane/bgtasks/issue_activities_task.py` and expose the read-only field in `apps/api/plane/app/serializers/issue.py` (R13)
- [X] T090 [P] [US3] Implement the bot's creation, project membership and removal in `apps/api/plane/utils/git_sync/bot.py` (FR-056, R13)
- [X] T091 [US3] Implement actor matching, identity upsert, verified-email matching and commit-email suggestions in `apps/api/plane/utils/git_sync/attribution.py`, with `get_verified_email` in `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py` (FR-051 to FR-054, R12)
- [X] T092 [US3] Implement state changes in `apps/api/plane/utils/git_sync/automation.py`: lock and re-check, `GitAutomationRecord` inserted in the same transaction, save through `Issue.save()`, then `issue_activity` and `model_activity` on commit (FR-039 to FR-043, FR-055, R8, R13; depends on T089, T090, T091)
- [X] T093 [US3] Call automation from `apps/api/plane/utils/git_sync/events.py` with the trigger actors listed in contracts/webhooks.md (depends on T092)
- [X] T094 [US3] Add state mappings, workspace defaults, `MAPPED_STATE_DELETED` warnings and bot membership changes to `apps/api/plane/utils/git_sync/links.py` and `apps/api/plane/app/serializers/git_sync/link.py`, and accept `default_state_groups` in `PATCH git-sync/` in `apps/api/plane/app/views/git_sync/connection.py` (depends on T090)
- [X] T095 [US3] Implement the identity endpoints in `apps/api/plane/app/serializers/git_sync/identity.py` and `apps/api/plane/app/views/git_sync/identity.py`, routed in `apps/api/plane/app/urls/git_sync.py` (FR-053; depends on T091)
- [X] T096 [P] [US3] Add the mapping, people-matching and activity strings to `git-sync.json` in every folder of `packages/i18n/src/locales/`, using the `translate` skill
- [X] T097 [US3] Add mapping and identity calls to `packages/services/src/git-sync/git-sync.service.ts` and the store `apps/web/store/git-sync/identity.store.ts`, registered in `apps/web/store/git-sync/index.ts`
- [X] T098 [US3] Build the state mapping editor in `apps/web/components/git-sync/links/state-mapping.tsx` and the workspace defaults in `apps/web/components/git-sync/settings/default-states.tsx` (depends on T096, T097)
- [X] T099 [US3] Build the people matching screen with individual and bulk confirmation in `apps/web/components/git-sync/people/` and add it to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx` (depends on T096, T097)
- [X] T100 [US3] Show "via !482" with a link, and the provider account for bot changes, in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/state.tsx`, with the `source` type in `packages/types/src/issues/activity/` (depends on T089, T096)

**Checkpoint**: All P1 stories work.

---

## Phase 6: User Story 4 - Give reviewers work item context on the PR (Priority: P2)

**Goal**: One comment per PR describes the referenced items without exposing unshared information.

**Independent Test**: Open a PR in a private linked repository, confirm one comment, change the item's state, and confirm that the same comment is edited (quickstart 9, 10 and 11).

### Tests for User Story 4 ⚠️

- [X] T101 [P] [US4] Test rendering in `apps/api/plane/tests/unit/git_sync/test_comment.py`: every row of the "What appears" table in contracts/summary-comment.md, unknown visibility, hostile titles and names, email-like display names, deleted items, and more than 10 items
- [X] T102 [P] [US4] Test writing in `apps/api/plane/tests/unit/git_sync/test_comment_task.py`: concurrent workers, combined refreshes, unchanged content, create that timed out, a forged marker, comment deleted on the provider, choice of writer, withdrawal by deletion, withdrawal with comments off, failed deletion, and the switch or link turned off while a refresh is waiting

### Implementation for User Story 4

- [X] T103 [US4] Implement the comment operations (`create_comment`, `update_comment`, `delete_comment`, `find_own_comments`) in `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py`, marking their log entries `is_response_restricted` (data-model.md `GitSyncLog.is_response_restricted`, R17)
- [X] T104 [P] [US4] Implement the pure renderer in `apps/api/plane/utils/git_sync/comment.py` per contracts/summary-comment.md
- [X] T105 [US4] Implement refresh, withdrawal, the catch-up sweep and the hourly visibility check in `apps/api/plane/bgtasks/git_sync_comment_task.py`; add it to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` and to the schedule in `apps/api/plane/celery.py`. Request refreshes from `apps/api/plane/utils/git_sync/events.py`, from the end of `issue_activity` in `apps/api/plane/bgtasks/issue_activities_task.py` (title, state, priority, assignees, deletion), and request withdrawal from `apps/api/plane/utils/git_sync/links.py`. Accept `is_summary_comment_enabled` in `PATCH git-sync/` in `apps/api/plane/app/views/git_sync/connection.py` (FR-044 to FR-050, FR-070; depends on T103, T104)
- [X] T106 [P] [US4] Add the summary comment and publishing strings to `git-sync.json` in every folder of `packages/i18n/src/locales/`, using the `translate` skill
- [X] T107 [US4] Add the workspace comment switch in `apps/web/components/git-sync/settings/summary-comment.tsx`, shown on `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx`, and the per-link comment switch and withdrawal errors in `apps/web/components/git-sync/links/` (depends on T105, T106)

**Checkpoint**: Reviewers see item context, and nothing private is published by default.

---

## Phase 7: User Story 5 - Create a branch or draft PR from a work item (Priority: P2)

**Goal**: A member who can edit an item starts a branch or a draft PR from it in one click.

**Independent Test**: Choose *Create branch*, confirm it exists on the provider, push a commit, choose *Open draft PR*, and confirm it appears in the panel (quickstart 12).

### Tests for User Story 5 ⚠️

- [X] T108 [P] [US5] Test actions in `apps/api/plane/tests/unit/git_sync/test_actions.py`: naming and slug limits, identifier-only names when publishing is off, existing branch, repeated clicks, a write that timed out after succeeding, a branch without commits, and unsupported drafts
- [X] T109 [P] [US5] Contract tests for the three action endpoints in `apps/api/plane/tests/contract/app/git_sync/test_actions.py`: item editors only, a link from another project, and the error codes

### Implementation for User Story 5

- [X] T110 [US5] Implement `create_branch` and `create_draft_pull_request` in `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py`
- [X] T111 [US5] Implement both actions in `apps/api/plane/utils/git_sync/actions.py`, serialized per item and repository. Record the requester in the item's activity, store the new branch or PR and its reference at once, and use effective publishing for names (FR-057, FR-058; depends on T110)
- [X] T112 [US5] Add `development/repositories/`, `development/branches/` and `development/pull-requests/` to `apps/api/plane/app/views/git_sync/development.py`, routed in `apps/api/plane/app/urls/git_sync.py` (depends on T111)
- [X] T113 [P] [US5] Add the action and error strings to `git-sync.json` in every folder of `packages/i18n/src/locales/`, using the `translate` skill
- [X] T114 [US5] Add the action calls to `packages/services/src/git-sync/git-sync.service.ts` and `apps/web/store/git-sync/development.store.ts`
- [X] T115 [US5] Add *Create branch* and *Open draft PR*, with a repository choice only when several are linked, to `apps/web/components/issues/issue-detail-widgets/development/` and `apps/web/components/issues/issue-detail-widgets/action-buttons.tsx` (depends on T113, T114)

**Checkpoint**: Work can be started from an item.

---

## Phase 8: User Story 6 - Add a personal connection (Priority: P2)

**Goal**: Members connect their own account for attribution and may share single repositories.

**Independent Test**: Connect an account, confirm attribution, confirm that a project admin sees none of its repositories, share one, and confirm that only that one can be linked (quickstart 13 and 14).

### Tests for User Story 6 ⚠️

- [X] T116 [P] [US6] Test `get_usable_connection` for personal connections and erasure in `apps/api/plane/tests/unit/git_sync/test_personal_connections.py`: owner left, was demoted to guest or deactivated through each route in research section A, sharing stopped during a delayed task, and the five-minute sweep
- [X] T117 [P] [US6] Extend `apps/api/plane/tests/contract/app/git_sync/test_oauth.py` with `connect_personal` and `share_repositories`: scopes requested, account mismatch, an account already connected, and GitLab refresh-token rotation under concurrency
- [X] T118 [P] [US6] Contract tests for the personal connection endpoints in `apps/api/plane/tests/contract/app/git_sync/test_personal_connections.py`: owner only, `404` for a workspace admin, required acknowledgement, and an unshared repository indistinguishable from an unknown one

### Implementation for User Story 6

- [X] T119 [US6] Allow personal connections in `get_usable_connection` in `apps/api/plane/utils/git_sync/connections.py`, checking the owner and sharing on every call, and add token refresh under a row lock (R3, R9)
- [X] T120 [US6] Add the purposes `connect_personal` and `share_repositories` to `apps/api/plane/utils/git_sync/oauth.py`, and create the confirmed `GitIdentity` for the owner (constraints: data-model.md `GitIdentity.method`, data-model.md `GitIdentity.status`). Add the user account and repository operations in `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py` (R5, FR-017, FR-018, FR-022; depends on T119)
- [X] T121 [US6] Implement sharing and stopping in `apps/api/plane/utils/git_sync/connections.py`: hook registration without ever showing its secret, and affected links set to `owner_action_required` (data-model.md `GitRepositoryLink.status`); restrict the browser and link service in `apps/api/plane/utils/git_sync/links.py` to shared repositories (R7, FR-019, FR-020; depends on T119, T120)
- [X] T122 [US6] Add erasure of connections whose owner is no longer eligible, with best-effort token revocation, and its five-minute sweep to `apps/api/plane/bgtasks/git_sync_maintenance_task.py` and `apps/api/plane/celery.py`, and queue it from `apps/api/plane/app/views/workspace/member.py` and `apps/api/plane/app/views/user/base.py` (FR-021; depends on T119)
- [X] T123 [US6] Implement the personal connection and shared repository endpoints in `apps/api/plane/app/views/git_sync/personal.py` with serializers in `apps/api/plane/app/serializers/git_sync/personal.py`, routed in `apps/api/plane/app/urls/git_sync.py` (depends on T121)
- [X] T124 [P] [US6] Add the personal connection and sharing consent strings to `git-sync.json` in every folder of `packages/i18n/src/locales/`, using the `translate` skill
- [X] T125 [US6] Add personal connection calls to `packages/services/src/git-sync/git-sync.service.ts` and the store `apps/web/store/git-sync/personal.store.ts`, registered in `apps/web/store/git-sync/index.ts`
- [X] T126 [US6] Build the profile page, listing the user's workspaces, with the consent step, in `apps/web/components/git-sync/personal/` and `apps/web/components/settings/profile/content/pages/git-sync.tsx`; register the tab in `apps/web/components/settings/profile/content/pages/index.ts`, `apps/web/components/settings/profile/sidebar/item-categories.tsx`, `packages/types/src/settings.ts` and `packages/constants/src/settings/profile.ts` (depends on T124, T125)

**Checkpoint**: Personal accounts improve attribution without exposing private repositories.

---

## Phase 9: User Story 7 - Diagnose problems with the sync log (Priority: P2)

**Goal**: Workspace admins, and project admins for their own links, see what Plane received and sent, and admins can replay deliveries.

**Independent Test**: Cause one accepted event, one failed event and one provider call, then read the log as workspace admin, project admin and member (quickstart 16).

### Tests for User Story 7 ⚠️

- [X] T127 [P] [US7] Contract tests in `apps/api/plane/tests/contract/app/git_sync/test_logs.py`: access by role, project scoping, other projects' outcomes and restricted bodies removed, unshared personal repositories hidden from admins, filters, and replay including `409` and changed links or permissions
- [X] T128 [P] [US7] Test the 30-day hard deletion of deliveries and logs in `apps/api/plane/tests/unit/git_sync/test_retention.py`

### Implementation for User Story 7

- [X] T129 [US7] Implement role-filtered serializers in `apps/api/plane/app/serializers/git_sync/log.py` and the workspace and project log endpoints in `apps/api/plane/app/views/git_sync/log.py`, routed in `apps/api/plane/app/urls/git_sync.py` (FR-061)
- [X] T130 [US7] Implement replay in `apps/api/plane/bgtasks/git_sync_delivery_task.py` and its endpoint in `apps/api/plane/app/views/git_sync/log.py`, routed in `apps/api/plane/app/urls/git_sync.py`. Keep the original `received_at` for the comparison with later manual changes (FR-062, R8; depends on T129)
- [X] T131 [P] [US7] Add 30-day deletion of `GitWebhookDelivery` and `GitSyncLog` to `apps/api/plane/bgtasks/cleanup_task.py` and schedule it in `apps/api/plane/celery.py` (FR-063)
- [X] T132 [P] [US7] Add the log and replay strings to `git-sync.json` in every folder of `packages/i18n/src/locales/`, using the `translate` skill
- [X] T133 [US7] Add log and replay calls to `packages/services/src/git-sync/git-sync.service.ts` and the store `apps/web/store/git-sync/log.store.ts`, registered in `apps/web/store/git-sync/index.ts`
- [X] T134 [US7] Build the log list, filters, entry details as plain text and the replay action in `apps/web/components/git-sync/log/`, and show it on `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx` and, without replay, on `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx` (depends on T132, T133)

**Checkpoint**: Admins can diagnose failures without support.

---

## Phase 10: User Story 8 - Move off the legacy GitHub integration (Priority: P3)

**Goal**: Legacy workspaces move to Git Sync without lost data or surprising behaviour.

**Independent Test**: Migrate a workspace with legacy repositories, syncs, issue links and comments twice, and compare records before and after (quickstart 18).

### Tests for User Story 8 ⚠️

- [X] T135 [P] [US8] Test migration in `apps/api/plane/tests/unit/git_sync/test_legacy.py`: every row of the R16 table, two runs, interruption, concurrent starts, existing issue links, credentials erased only after read-back, links that neither automate nor comment before review, and a workspace where Git Sync is off
- [X] T136 [P] [US8] Contract tests for `git-sync/legacy/`, the first-open trigger and the link review in `apps/api/plane/tests/contract/app/git_sync/test_legacy.py`

### Implementation for User Story 8

- [X] T137 [US8] Implement the idempotent migration with a lock per workspace in `apps/api/plane/utils/git_sync/legacy.py` (R16, FR-067 to FR-069; constraints: data-model.md `GitConnection.legacy_source_id`, data-model.md `GitRepositoryLink.legacy_source_id`, data-model.md `GitRepositoryLink.reviewed_at`, data-model.md `GitSyncWorkspaceConfig.legacy_migration_status`)
- [X] T138 [US8] Add the daily migration task to `apps/api/plane/bgtasks/git_sync_maintenance_task.py` and `apps/api/plane/celery.py`, and the command `apps/api/plane/db/management/commands/migrate_legacy_github.py` with `--workspace <slug>` (depends on T137)
- [X] T139 [US8] Start migration from a workspace admin's first `GET git-sync/` in `apps/api/plane/app/views/git_sync/connection.py`, add the read-only `apps/api/plane/app/views/git_sync/legacy.py` routed in `apps/api/plane/app/urls/git_sync.py`, and accept `reviewed: true` in `apps/api/plane/utils/git_sync/links.py` (depends on T137)
- [X] T140 [P] [US8] Add the migration, banner and review strings to `git-sync.json` in every folder of `packages/i18n/src/locales/`, using the `translate` skill
- [X] T141 [US8] Make `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx` a read-only list with a banner that links to Git Sync, register its route in `apps/web/app/routes/core.ts`, and add the legacy call to `packages/services/src/git-sync/git-sync.service.ts` (depends on T139, T140)
- [X] T142 [US8] Show migration status and one-click re-authorization in `apps/web/components/git-sync/connections/`, and the review step for migrated links in `apps/web/components/git-sync/links/` (depends on T139, T140)

**Checkpoint**: Legacy workspaces can be moved safely.

---

## Phase 11: User Story 9 - Manage repository links as code (Priority: P3)

**Goal**: Platform teams create links and read development information through the public API.

**Independent Test**: With a project admin's API key, create a link and read an item's development information, then repeat with a member's key.

### Tests for User Story 9 ⚠️

- [X] T143 [P] [US9] Contract tests for the three public endpoints in `apps/api/plane/tests/contract/api/git_sync/test_git_sync.py`: same result as the app, roles, restricted guest `404`, identical `404` for foreign and unshared connections, `409` for an existing link, and Git Sync off

### Implementation for User Story 9

- [X] T144 [US9] Implement the endpoints in `apps/api/plane/api/views/git_sync.py` with `apps/api/plane/api/serializers/git_sync.py` and `apps/api/plane/api/urls/git_sync.py`, registered in each package's `__init__.py`, calling `apps/api/plane/utils/git_sync/links.py` and `apps/api/plane/utils/git_sync/development.py` and documented with `drf-spectacular` (contracts/public-api.md)
- [X] T145 [P] [US9] Expose the read-only `source` field in `IssueActivitySerializer` in `apps/api/plane/api/serializers/issue.py`

**Checkpoint**: All user stories are complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Retention, metrics, whole-feature checks and rollout

- [X] T146 [P] Add the 90-day deletion of unreferenced records of unlinked repositories to `apps/api/plane/bgtasks/cleanup_task.py` and `apps/api/plane/celery.py`, with tests in `apps/api/plane/tests/unit/git_sync/test_retention.py` (FR-071; constraint: data-model.md `GitRepository.last_unlinked_at`)
- [X] T147 [P] Add the FR-072 metrics, without repository or work item content, to `apps/api/plane/license/bgtasks/telemetry_metrics.py`, with tests in `apps/api/plane/tests/unit/git_sync/test_metrics.py`
- [X] T148 [P] Add an end-to-end isolation test (SC-007) for two workspaces with the same repository and provider address, covering panel, automation, comment, log and public API, in `apps/api/plane/tests/contract/app/git_sync/test_isolation.py`
- [X] T149 [P] Add a test that turning the switch off stops every endpoint, the receiver, waiting tasks and provider writes in `apps/api/plane/tests/contract/app/git_sync/test_switch_off.py` (FR-065)
- [X] T150 [P] Extend `apps/api/plane/tests/contract/app/git_sync/test_secret_leaks.py` to cover the public API, instance configuration and exceptions passed to `log_exception` (SC-006)
- [X] T151 [P] Document the 25 MB limit for custom proxies, the webhook address requirements and the effect of changing `SECRET_KEY` in `deployments/cli/community/README.md`, `deployments/aio/community/README.md` and `deployments/kubernetes/community/README.md`
- [X] T152 Run the load check and the 24 MB and 26 MB proxy checks from `specs/001-git-sync/quickstart.md` and fix what misses the targets (SC-002, FR-033)
- [X] T153 Run every automated check in `specs/001-git-sync/quickstart.md` ("Automated checks") and fix all failures
- [ ] T154 Run quickstart scenarios 1 to 19 and the secret search in `specs/001-git-sync/quickstart.md` against a real GitLab on a private network and a github.com App, and fix what differs
  - **Open.** No GitLab server and no registered GitHub App were available. Most scenarios were run in a browser against a stand-in GitLab instead; see "D. Results from implementation" in research.md for what that covers. The scenarios still have to be run against real providers before release.
- [X] T155 Turn Git Sync on by default for self-managed deployments, leaving Cloud off, in `apps/api/plane/utils/instance_config_variables/core.py` and `apps/api/plane/utils/git_sync/feature.py`, and update `apps/api/plane/tests/unit/git_sync/test_feature.py`. An instance that already stored the earlier default must also end up on, unless its admin changed it (FR-065, R15; depends on T146 to T154)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup and blocks all stories
- **User stories (Phases 3 to 11)**: see the graph
- **Polish (Phase 12)**: depends on all stories that will ship; T155 is always last

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─ US2 ─┬─ US3 ──┐
                            │       ├─ US4 ──┼─ US8
                            │       ├─ US5   │
                            │       ├─ US6   │
                            │       ├─ US7   │
                            │       └─ US9   │
                            └────────────────┘
```

- **US1**: needs only the foundation.
- **US2**: needs a connection and the delivery inbox from US1.
- **US3, US4, US5, US9**: need links and references from US2, and do not depend on each other. US3 only uses a personal connection as one more way to match an identity, so it works without US6.
- **US6**: connecting an account needs US1 only; sharing repositories needs the link service of US2. Its attribution check needs US3.
- **US7**: workspace entries need US1 only; project entries need US2.
- **US8**: needs US2. Its test that unreviewed links stay quiet needs US3 and US4.

### Within Each User Story

- Tests first, then provider operations, domain code, endpoints and UI.
- Locale strings come before the UI that uses them.
- These shared files are edited by several stories, so those edits must be merged one after another: `providers/github.py`, `providers/gitlab.py`, `connections.py`, `links.py`, `events.py`, `app/urls/git_sync.py`, `celery.py`, `settings/common.py`, `apps/web/app/routes/core.ts`, `git-sync.service.ts` and the `git-sync.json` files.

### Parallel Opportunities

- Setup: T002, T003 and T004
- Foundational: models T007 to T012; tests T016 to T023; then T024 to T029
- In every story, the test tasks, and the locale task beside the backend tasks
- After US2, up to five developers can take US3, US4, US5, US7 and US9, subject to the shared files above

---

## Parallel Examples

```text
Foundational   T007 config.py | T008 connection.py | T009 repository.py | T010 development.py | T011 identity.py | T012 event.py
US1            T044 gitlab.py | T045 github.py | T048 webhook_auth.py | T049 middleware | T050 Caddyfiles | T057 web helpers
US2            T068 references.py | T079 locales, while T069 and T070 extend the adapters
US3            T089 activity source | T090 bot.py | T096 locales
US4            T104 comment.py | T106 locales, beside T103
US5            T108 unit tests | T109 contract tests | T113 locales
US6            T116, T117 and T118 tests | T124 locales
US7            T131 retention | T132 locales, beside T129
US8            T135 and T136 tests | T140 locales
US9            T144 endpoints | T145 activity field
```

---

## Implementation Strategy

### MVP

1. Phases 1 and 2, then US1: connections can be created and verified. Stop and run quickstart 1, 2, 3, 8 and 15.
2. US2: development activity appears on items. US1 and US2 together are the first version worth showing to users, as the spec says.

### Incremental Delivery

1. US3 completes the P1 scope and addresses the PRD's central problem.
2. US4 to US7 follow in any order.
3. US8 and US9 complete the rollout scope.
4. Until T155, the switch is off by default. Enable single workspaces with `git_sync_workspace enable <slug>`.

---

## Notes

Decisions made while generating these tasks, because the design documents leave them open or order them differently:

1. **Trust check in US2.** plan.md lists trust under stage 4 (automation), but FR-035 needs it to resolve references, so T071 is in US2.
2. **Delivery inbox in US1.** plan.md puts event processing in stage 3. Accepting a test event safely needs the inbox, so T051 creates it and T072 adds the effects.
3. **All models in one migration.** This avoids a chain of migrations in one release. Fields used only by later stories stay unused until then.
4. **Legacy migration where Git Sync is off.** FR-067 requires all workspaces to be migrated before 1.17, while FR-065 stops Git Sync where it is off. T137 and T138 therefore copy records and encrypt credentials in every workspace, but skip provider calls where the switch is off; those connections stay *Needs re-authorization*.
5. **Reserved slug.** `/git-sync/callback` would collide with a workspace named `git-sync`, so T056 reserves the slug.

- Commit after each task or logical group, and only with passing checks.
- Dropping the legacy tables in 1.17 is not part of this feature (R16).
