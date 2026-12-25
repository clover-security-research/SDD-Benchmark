---

description: "Task list for Git Sync — GitHub & GitLab Development Integration"
---

# Tasks: Git Sync — GitHub & GitLab Development Integration

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` ("All features require unit tests"), plan.md gate G3 and the quickstart table "What the automated suite must demonstrate" require them. Within each phase the test tasks come first and must fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story (spec.md US1–US8, in priority order) so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 … US8)
- Every description names the exact file(s) to create or change

## Path Conventions

Monorepo web application (plan.md "Project Structure"):

- Backend: `apps/api/plane/…` (Django); tests in `apps/api/plane/tests/{unit,contract}/…`
- Web app: `apps/web/…`; admin app: `apps/admin/…`
- Shared TypeScript: `packages/{services,blocks,types,constants,i18n}/…`

## Conventions that apply to every task

- References such as R-01, FR-003, SC-006 point at research.md, spec.md and quickstart.md in this directory; "contract" means the files in `contracts/`. Field types and constraints are defined in data-model.md and are cited as `Entity.field`, not repeated here.
- The ten "Design notes that tasks must preserve" in plan.md are binding on every task (one HTTP client, one access module, scope by path then object, receiving connection bounds every effect, write-only secrets, redact before persisting, code-host text is data, Plane text neutralised, idempotency by what happened, attribution never reads commit metadata).
- New `.py`, `.ts`, `.tsx` files start with the `COPYRIGHT.txt` header. No new dependency is added (R-28).
- Backend tests run in the Docker test stack (`docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k git_sync`); no test contacts a real code host. Frontend tasks are done only when `pnpm check` passes.
- Before coding a provider call, check the item against the provider's current documentation as listed in R-27.
- Locale tasks use the `translate` skill and must leave `pnpm --filter=@plane/i18n sync:check` passing.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeletons, shared constants and types that every later task builds on

- [X] T001 Create the backend package skeletons (empty modules with the copyright header): `apps/api/plane/utils/git_sync/__init__.py`, `apps/api/plane/utils/git_sync/providers/__init__.py`, `apps/api/plane/app/views/git_sync/__init__.py`, `apps/api/plane/tests/unit/utils/git_sync/__init__.py`
- [X] T002 [P] Define the caps and timeouts used across the feature in `apps/api/plane/utils/git_sync/limits.py`: 50 references per event, 250 commits per push, 20 panel commits, 2 KB excerpts, 64 KB CA bundle, 3 redirects, page cap, connect 5 s / read 15 s, 50 requests/s per connection, 5 processing attempts, 10-minute authorization state, 30-day and 90-day retention (R-17, R-21 – R-25)
- [X] T003 [P] Add `GIT_SYNC_MAX_DELIVERY_BYTES` (default 3 MB) and the DRF throttle rates for scopes `git_sync_inbound`, `git_sync_test` and `git_sync_action` (10/minute) to `apps/api/plane/settings/common.py`
- [X] T004 [P] Create the shared TypeScript types for every response and request shape in `contracts/app-api.md` and `contracts/public-api.md` in `packages/types/src/git-sync.ts` and export them from `packages/types/src/index.ts`
- [X] T005 [P] Create the shared constants (provider types, connection/link statuses, the five mapping events, state groups, error codes `DESTINATION_NOT_ALLOWED`, `PRIVATE_HOST_NOT_APPROVED`, `INSECURE_TRANSPORT`, `INVALID_CA_BUNDLE`, `CODE_HOST_ERROR`, `CONNECTION_NEEDS_REAUTHORIZATION`, `CODE_HOST_RATE_LIMITED`) in `packages/constants/src/git-sync.ts` and export them from `packages/constants/src/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan stage 0 — data model, migration, and the security-relevant modules (secrets, redaction, destinations, HTTP client, access, feature switch, instance settings) that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data model and migration

- [X] T006 Add `GIT_SYNC` to `BotTypeEnum` in `apps/api/plane/db/models/user.py` (data-model.md "Changes to existing models")
- [X] T007 Create `GitSyncWorkspaceSettings`, `GitSyncConnection` and `GitSyncConnectionProject` in `apps/api/plane/db/models/git_sync.py` exactly as defined in data-model.md: `GitSyncWorkspaceSettings.workspace`, `GitSyncWorkspaceSettings.is_enabled`, `GitSyncWorkspaceSettings.summary_comments_enabled`, `GitSyncWorkspaceSettings.default_state_groups`, `GitSyncWorkspaceSettings.bot_user`; `GitSyncConnection.workspace`, `GitSyncConnection.kind`, `GitSyncConnection.provider`, `GitSyncConnection.owner`, `GitSyncConnection.connected_by`, `GitSyncConnection.base_url`, `GitSyncConnection.insecure_transport_acknowledged_by`, `GitSyncConnection.insecure_transport_acknowledged_at`, `GitSyncConnection.account_login`, `GitSyncConnection.provider_account_id`, `GitSyncConnection.installation_id`, `GitSyncConnection.app_id`, `GitSyncConnection.status`, `GitSyncConnection.status_reason`, `GitSyncConnection.allow_all_projects`, `GitSyncConnection.email_matching_enabled`, `GitSyncConnection.inbound_key`, `GitSyncConnection.credentials`, `GitSyncConnection.webhook_secret`, `GitSyncConnection.ca_bundle`, `GitSyncConnection.legacy_source_id`; `GitSyncConnectionProject.connection`, `GitSyncConnectionProject.project`; including the unique constraints stated there (conditional on `deleted_at IS NULL`)
- [X] T008 Add `GitSyncRepository`, `GitSyncRepositoryLink` and `GitSyncStateMapping` to `apps/api/plane/db/models/git_sync.py` per data-model.md: `GitSyncRepository.workspace`, `GitSyncRepository.provider_family`, `GitSyncRepository.host`, `GitSyncRepository.provider_repo_id`, `GitSyncRepository.full_path`, `GitSyncRepository.default_branch`, `GitSyncRepository.visibility`, `GitSyncRepository.visibility_checked_at`, `GitSyncRepository.web_url`, `GitSyncRepository.last_unlinked_at`; `GitSyncRepositoryLink.connection`, `GitSyncRepositoryLink.repository`, `GitSyncRepositoryLink.status`, `GitSyncRepositoryLink.public_details_opt_in`, `GitSyncRepositoryLink.public_details_opt_in_by`, `GitSyncRepositoryLink.public_details_opt_in_at`, `GitSyncRepositoryLink.personal_disclosure_accepted_at`, `GitSyncRepositoryLink.provider_hook_id`, `GitSyncRepositoryLink.legacy_source_id`, `GitSyncRepositoryLink.legacy_hint` (extends `ProjectBaseModel`); `GitSyncStateMapping.link`, `GitSyncStateMapping.event`, `GitSyncStateMapping.state`, `GitSyncStateMapping.needs_attention`; with their unique constraints
- [X] T009 Add `GitSyncBranch`, `GitSyncPullRequest`, `GitSyncCommit`, `GitSyncWorkItemReference` and `GitSyncSummaryComment` to `apps/api/plane/db/models/git_sync.py` per data-model.md: `GitSyncBranch.repository`, `GitSyncBranch.name`, `GitSyncBranch.web_url`, `GitSyncBranch.created_by_login`, `GitSyncBranch.last_event_at`, `GitSyncBranch.deleted_on_host`, `GitSyncBranch.requested_by`; `GitSyncPullRequest.repository`, `GitSyncPullRequest.provider_pr_id`, `GitSyncPullRequest.number`, `GitSyncPullRequest.title`, `GitSyncPullRequest.description_excerpt`, `GitSyncPullRequest.author_login`, `GitSyncPullRequest.state`, `GitSyncPullRequest.is_draft`, `GitSyncPullRequest.ci_status`, `GitSyncPullRequest.source_branch`, `GitSyncPullRequest.target_branch`, `GitSyncPullRequest.web_url`, `GitSyncPullRequest.provider_updated_at`, `GitSyncPullRequest.merged_at`, `GitSyncPullRequest.closed_at`, `GitSyncPullRequest.merged_by_login`; `GitSyncCommit.repository`, `GitSyncCommit.sha`, `GitSyncCommit.message_excerpt`, `GitSyncCommit.author_login`, `GitSyncCommit.on_default_branch`, `GitSyncCommit.committed_at`, `GitSyncCommit.web_url`; `GitSyncWorkItemReference.issue`, `GitSyncWorkItemReference.link`, `GitSyncWorkItemReference.source_type`, `GitSyncWorkItemReference.branch`, `GitSyncWorkItemReference.pull_request`, `GitSyncWorkItemReference.commit` (exactly-one check constraint), `GitSyncWorkItemReference.found_in`, `GitSyncWorkItemReference.is_closing`, `GitSyncWorkItemReference.is_current`; `GitSyncSummaryComment.pull_request`, `GitSyncSummaryComment.connection`, `GitSyncSummaryComment.provider_comment_id`, `GitSyncSummaryComment.body_hash`, `GitSyncSummaryComment.last_synced_at`, `GitSyncSummaryComment.last_error`; with their unique constraints
- [X] T010 Add `GitSyncDelivery`, `GitSyncLogEntry`, `GitSyncTransition` and `GitSyncLegacyConversion` to `apps/api/plane/db/models/git_sync.py` per data-model.md: `GitSyncDelivery.connection`, `GitSyncDelivery.provider_delivery_id`, `GitSyncDelivery.event_type`, `GitSyncDelivery.repository`, `GitSyncDelivery.payload`, `GitSyncDelivery.status`, `GitSyncDelivery.error`, `GitSyncDelivery.attempts`, `GitSyncDelivery.received_at`, `GitSyncDelivery.processed_at`; `GitSyncLogEntry.workspace`, `GitSyncLogEntry.connection`, `GitSyncLogEntry.direction`, `GitSyncLogEntry.delivery`, `GitSyncLogEntry.project_ids`, `GitSyncLogEntry.repository_path`, `GitSyncLogEntry.actor`, `GitSyncLogEntry.method`, `GitSyncLogEntry.url`, `GitSyncLogEntry.request_headers`, `GitSyncLogEntry.response_headers`, `GitSyncLogEntry.response_status`, `GitSyncLogEntry.duration_ms`, `GitSyncLogEntry.response_excerpt`, `GitSyncLogEntry.event_type`, `GitSyncLogEntry.result`, `GitSyncLogEntry.error` (with the two indexes); `GitSyncTransition.issue`, `GitSyncTransition.link`, `GitSyncTransition.source_type`, `GitSyncTransition.source_id`, `GitSyncTransition.trigger`, `GitSyncTransition.occurred_at`, `GitSyncTransition.from_state`, `GitSyncTransition.to_state`, `GitSyncTransition.actor`, `GitSyncTransition.attribution`, `GitSyncTransition.provider_login`, `GitSyncTransition.source_url`; `GitSyncLegacyConversion.workspace`, `GitSyncLegacyConversion.converted_by`, `GitSyncLegacyConversion.converted_at`, `GitSyncLegacyConversion.summary`; with their unique constraints
- [X] T011 Export all Git Sync models from `apps/api/plane/db/models/__init__.py`, then generate the single migration with `uv run python manage.py makemigrations db -n git_sync` so that `apps/api/plane/db/migrations/0126_git_sync.py` is created and `apps/api/migrations_lockfile.txt` is rewritten (commit both; never hand-edit the lockfile)
- [X] T012 Add Git Sync factories (settings, workspace and personal connection, connection project, repository, link, mapping, branch, pull request, commit, reference, delivery, log entry) to `apps/api/plane/tests/factories.py`
- [X] T013 Add model tests in `apps/api/plane/tests/unit/models/test_git_sync_models.py` covering every unique and check constraint in data-model.md, the exactly-one-source rule of `GitSyncWorkItemReference`, and soft-delete behaviour of the conditional unique constraints

### Tests for the foundation (write first, must fail) ⚠️

- [X] T014 [P] Unit tests for fail-closed secret handling in `apps/api/plane/tests/unit/utils/git_sync/test_secrets.py`: round trip; empty ciphertext for non-empty input aborts the save; undecryptable value raises and marks the connection `needs_reauthorization`; generated webhook secrets and inbound keys are random and of the documented size (R-04)
- [X] T015 [P] Unit tests for redaction in `apps/api/plane/tests/unit/utils/git_sync/test_redaction.py`: the header denylist, URL user-info and credential-like query parameters, token formats, PEM blocks, JWT-shaped strings, literal occurrences of a connection's own secrets, 2 KB truncation after redaction, and exception messages (R-24, FR-046)
- [X] T016 [P] Unit tests for the shared-module extensions in `apps/api/plane/tests/unit/utils/test_ip_address_policy.py`: the default policy is unchanged; `private_network_approved` admits only RFC 1918 / IPv6 ULA and still refuses loopback, link-local, `169.254.169.254`, `fd00:ec2::254`, unspecified, multicast, CGNAT and the IPv6 transition ranges; `verify=` accepts a CA bundle path (R-01). The existing SSRF tests in `apps/api/plane/tests/unit/utils/test_url.py` must keep passing unmodified
- [X] T017 [P] Unit tests for the destination policy in `apps/api/plane/tests/unit/utils/git_sync/test_destinations.py` with name resolution stubbed: loopback, link-local, metadata, Plane's own hosts (request host, `WEB_URL`, `APP_BASE_URL`, `ADMIN_BASE_URL`, `SPACE_BASE_URL`, `LIVE_BASE_URL`, `WEBHOOK_DISALLOWED_DOMAINS`) and addresses of the configured database / Redis / RabbitMQ / object storage refused even when the host is approved; private host accepted only when approved and `IS_SELF_MANAGED`, refused under `override_settings(IS_SELF_MANAGED=False)`; `http` refused on Cloud and accepted on self-managed only with acknowledgement; base URLs with user-info, query or fragment refused; `WEBHOOK_ALLOWED_HOSTS` / `WEBHOOK_ALLOWED_IPS` have no effect (R-01 – R-03, FR-002, FR-003)
- [X] T018 [P] Unit tests for the HTTP client in `apps/api/plane/tests/unit/utils/git_sync/test_http.py`: every hop re-validated; at most 3 redirects; no credential header on a cross-origin redirect or "next page" link; paging stays on the origin and stops at the page cap; `verify=False` is impossible; per-connection CA bundle used; timeouts and capped body; 50 requests/s token bucket; `Retry-After` handling; `401`/`403` marks the connection `needs_reauthorization`; exactly one redacted `GitSyncLogEntry` per call; plus a test that fails if any module under `plane/utils/git_sync/` other than `http.py` imports `requests` (R-23, FR-004, FR-053, plan design note 1)
- [X] T019 [P] Unit tests for the feature switch in `apps/api/plane/tests/unit/utils/git_sync/test_feature.py`: workspace value wins, `null` falls back to `GIT_SYNC_DEFAULT_ENABLED`, instance values are read from `InstanceConfiguration` and not from environment variables (R-05, R-06)
- [X] T020 [P] Unit tests for the access module in `apps/api/plane/tests/unit/utils/git_sync/test_access.py`: the full matrix of who may manage, view, test and browse a workspace connection (workspace admin; project admin of an allowed project; never a guest), who may use a personal connection (owner only, including against workspace admins), link-creation rules 1–3 of data-model.md "GitSyncRepositoryLink → Validation (create)", work-item visibility including restricted guests, item-edit permission, and log-entry visibility by `project_ids` (R-07, FR-009, FR-014, FR-016, FR-029, FR-047)
- [X] T021 [P] Contract tests for instance administration in `apps/api/plane/tests/contract/app/test_git_sync_instance_app.py`: encrypted `GIT_SYNC_*` keys come back as `{"value": "", "is_set": …}` and never in clear (including from the cached GET); `GIT_SYNC_APPROVED_PRIVATE_HOSTS` accepts only `host` / `host:port` entries; `PATCH /api/instances/workspaces/{id}/git-sync/` sets `is_enabled` to true / false / null; all refused for non-instance-admins (contracts/app-api.md "Instance administration", FR-049, FR-050)

### Implementation of the foundation

- [X] T022 [P] Implement `apps/api/plane/utils/git_sync/secrets.py`: fail-closed `encrypt` / `decrypt` wrappers over `plane.license.utils.encryption`, generation of webhook secrets and of the inbound key (R-04); it is the only read path for `GitSyncConnection.credentials` and `GitSyncConnection.webhook_secret` (data-model.md, 🔒 fields)
- [X] T023 [P] Implement `apps/api/plane/utils/git_sync/redaction.py`: redaction of headers, URLs, bodies and exception messages, and the 2 KB excerpt helper (R-24)
- [X] T024 [P] Add the opt-in `policy` argument and the `private_network_approved` policy to `resolve_and_validate` in `apps/api/plane/utils/ip_address.py`, leaving the default behaviour unchanged (R-01 item 1)
- [X] T025 [P] Add the opt-in `verify` pass-through (CA bundle path, default `True`) to `_request_to_ip` / `pinned_fetch` in `apps/api/plane/utils/url_security.py`, leaving existing callers unchanged (R-01 item 2)
- [X] T026 [P] Add `git_sync_config_variables` (category `GIT_SYNC`, the ten keys and `is_encrypted` flags listed in R-05, `GIT_SYNC_DEFAULT_ENABLED` seeded from `IS_SELF_MANAGED`) to `apps/api/plane/utils/instance_config_variables/core.py` and seed them in `apps/api/plane/license/management/commands/configure_instance.py`
- [X] T027 Change `apps/api/plane/license/api/serializers/configuration.py` so encrypted keys in the `GIT_SYNC` category are returned as an empty value plus `is_set` and are never decrypted, and validate `GIT_SYNC_APPROVED_PRIVATE_HOSTS` as comma-separated `host` or `host:port` entries (no wildcards or CIDR); behaviour for other categories stays as it is (R-05)
- [X] T028 Implement `apps/api/plane/utils/git_sync/feature.py`: a reader that takes Git Sync instance values straight from `InstanceConfiguration`, `git_sync_enabled(workspace)` using `GitSyncWorkspaceSettings.is_enabled` (data-model.md) with the instance fallback, and a DRF permission class that answers `404 {"error": "Git Sync is not available"}` when it is off (R-06, contracts/app-api.md rule 1)
- [X] T029 Add `PATCH /api/instances/workspaces/{id}/git-sync/` (instance admins only; writes `GitSyncWorkspaceSettings.is_enabled`) in `apps/api/plane/license/api/views/workspace.py` and route it in `apps/api/plane/license/urls.py`
- [X] T030 Implement `apps/api/plane/utils/git_sync/destinations.py`: base-URL normalisation and validation for `GitSyncConnection.base_url` (data-model.md "GitSyncConnection → Validation"), the Plane-own-hosts and Plane-own-service-address refusals, approved-private-host lookup, the Cloud / self-managed rules, and a per-hop check callable used at request time; returns the contract's refusal codes (R-01 – R-03)
- [X] T031 Implement `apps/api/plane/utils/git_sync/http.py`, the only code-host HTTP client, on top of `pinned_fetch` / `read_capped_body`: URLs built from the connection's stored origin, credentials attached only on that origin, per-hop destination check, bounded redirects and paging, per-connection CA bundle from `GitSyncConnection.ca_bundle` (data-model.md), timeouts, Redis token bucket, back-off signalling, `needs_reauthorization` on revoked credentials, and one redacted `GitSyncLogEntry` per call with `actor` and `project_ids` passed by the caller (R-23, contracts/inbound-webhooks.md "Outbound calls")
- [X] T032 Add the fake code host used by all later tests (canned GitHub and GitLab responses served at the `http.py` seam, plus a name-resolution stub) in `apps/api/plane/tests/unit/utils/git_sync/fakes.py` and expose it as fixtures in `apps/api/plane/tests/conftest.py`
- [X] T033 Move `guest_cannot_view_issue` and `visible_issue_q` from `apps/api/plane/api/views/issue.py` to the new `apps/api/plane/utils/permissions/issue.py`, re-export them from `apps/api/plane/utils/permissions/__init__.py`, and update the importers (`apps/api/plane/api/views/issue.py`, `apps/api/plane/api/views/cycle.py`, `apps/api/plane/api/views/module.py`) without changing behaviour (R-07)
- [X] T034 Implement `apps/api/plane/utils/git_sync/access.py` with every authorization rule used by the session API and the public API: managing and viewing connections by kind and owner, which connections a project may link through (`GitSyncConnection.allow_all_projects` and `GitSyncConnectionProject` rows, or ownership for personal connections — data-model.md), link-creation rules 1–3, Development-panel visibility via the helpers from T033, item-edit permission for actions, and log-entry visibility (R-07, plan design notes 2 and 3)
- [X] T035 [P] Implement the throttles in `apps/api/plane/throttles/git_sync.py`: inbound (per source address and per inbound address), connection test (per user), action (`git_sync_action`, per user)
- [X] T036 Create the session-API scaffolding: a base view in `apps/api/plane/app/views/git_sync/__init__.py` that applies the feature permission from T028 and resolves the workspace (and project) from the path before any other lookup, an empty `apps/api/plane/app/urls/git_sync.py`, and its inclusion in `apps/api/plane/app/urls/__init__.py`

**Checkpoint**: Foundation ready — T014 – T021 pass; user story implementation can begin

---

## Phase 3: User Story 1 - Workspace admin connects a code host (Priority: P1) 🎯 MVP

**Goal**: A workspace admin can add, test, edit and remove connections to github.com, GitHub Enterprise Server, gitlab.com and self-managed GitLab, choose the projects allowed to use each, and see the webhook address and secret exactly once; instance admins can configure the GitHub App, the GitLab application, approved private hosts and the per-workspace switch

**Independent Test**: Create a connection of each provider type against the fake code host, run *Test connection*, and see it listed with provider, account, base URL, "connected by" and status — with no credential in any later response (quickstart §2)

### Tests for User Story 1 (write first, must fail) ⚠️

- [X] T037 [P] [US1] Unit tests for the GitHub adapter's authentication, diagnostics and repository lookup in `apps/api/plane/tests/unit/utils/git_sync/test_provider_github.py`: App JWT, installation token cached encrypted with a TTL shorter than its lifetime, GHES base path, at most 3 diagnostic calls, list / search / fetch-by-id (R-12, R-13, R-25)
- [X] T038 [P] [US1] Unit tests for the GitLab adapter's authentication, diagnostics and repository lookup in `apps/api/plane/tests/unit/utils/git_sync/test_provider_gitlab.py` (R-12, R-13, R-25)
- [X] T039 [P] [US1] Unit tests for authorization state in `apps/api/plane/tests/unit/utils/git_sync/test_auth_state.py`: only the hash is stored, 10-minute expiry, single use under concurrent consumption, bound to user, workspace and purpose (R-15)
- [X] T040 [P] [US1] Contract tests for workspace settings and connections in `apps/api/plane/tests/contract/app/test_git_sync_connection_app.py`: role matrix for every row of contracts/app-api.md "Workspace settings" (except legacy conversion) and "Connections" (except the repository browser and personal-connection rows); cross-workspace ids → 404; feature off → 404; `allow_all_projects` required on create; `project_ids` from another workspace refused; no secret field in any response; `webhook_secret` returned only by create and rotate; destination refusal codes with no request sent; base-URL change without credentials → 400 and stored credentials cleared; invalid, oversized or key-bearing CA bundle refused; test diagnostics shape, 2 KB redacted excerpt and throttle; delete wipes secrets and marks links `connection_removed` (FR-001 – FR-007, FR-009 – FR-011)
- [X] T041 [P] [US1] Contract tests for the github.com installation flow in `apps/api/plane/tests/contract/app/test_git_sync_github_install_app.py`: callback with only an installation id, with another user's session, with a reused or expired state, by a user who is no longer a workspace admin, or for an installation the user does not control → nothing stored and one generic error; the happy path attaches the installation to the starting workspace only; the same installation can be attached to a second workspace only through that workspace's own flow (R-14, FR-008)
- [X] T042 [P] [US1] Vitest tests for the connection and settings methods of the API client in `packages/services/src/git-sync/git-sync.service.test.ts` (paths, methods and payloads from contracts/app-api.md)
- [X] T043 [P] [US1] Vitest tests for the status badge and the inert-text block in `packages/blocks/src/git-sync/git-sync.test.tsx`: code-host text containing HTML, links and markup renders as a text node only

### Implementation for User Story 1

- [X] T044 [US1] Define the provider interface and the provider-neutral data classes (diagnostic result, repository, normalised event per contracts/inbound-webhooks.md) in `apps/api/plane/utils/git_sync/providers/base.py`, with a factory that selects the adapter from `GitSyncConnection.provider` (data-model.md) (R-12)
- [X] T045 [P] [US1] Implement authentication, diagnostics, repository list / search and fetch-by-provider-id for github.com and GitHub Enterprise Server in `apps/api/plane/utils/git_sync/providers/github.py`, through `http.py` only (R-13, R-25, R-27)
- [X] T046 [P] [US1] Implement authentication, diagnostics, repository list / search and fetch-by-provider-id for gitlab.com and self-managed GitLab in `apps/api/plane/utils/git_sync/providers/gitlab.py`, through `http.py` only (R-13, R-25, R-27)
- [X] T047 [P] [US1] Implement `apps/api/plane/utils/git_sync/auth_state.py`: create and atomically consume hashed, single-use state with `{user_id, workspace_id, purpose, pkce_verifier}` in the Django cache (R-15)
- [X] T048 [US1] Create the settings and connection serializers in `apps/api/plane/app/serializers/git_sync.py` with explicit field lists and no secret fields: read shape per contracts/app-api.md "Response shapes"; write validation for `GitSyncConnection.provider`, `GitSyncConnection.base_url`, `GitSyncConnection.allow_all_projects`, `GitSyncConnection.email_matching_enabled`, `GitSyncConnection.ca_bundle`, `GitSyncConnection.insecure_transport_acknowledged_by` / `GitSyncConnection.insecure_transport_acknowledged_at`, `GitSyncConnectionProject.project`, `GitSyncWorkspaceSettings.summary_comments_enabled` and `GitSyncWorkspaceSettings.default_state_groups` as defined in data-model.md; `account_login` and `provider_account_id` are never taken from the request
- [X] T049 [US1] Implement `GET` / `PATCH /workspaces/{slug}/git-sync/settings/` in `apps/api/plane/app/views/git_sync/settings.py` (`is_enabled` read-only here) and route it in `apps/api/plane/app/urls/git_sync.py`
- [X] T050 [US1] Implement connection list, create, detail, update and delete in `apps/api/plane/app/views/git_sync/connection.py`: workspace-kind rules from `access.py`; create runs the diagnostics, takes account details from the code host, stores encrypted credentials, generates the inbound key and webhook secret and returns `inbound_url` + `webhook_secret` once; a scheme / host / port change clears stored credentials and requires new ones in the same request; delete wipes credentials, webhook secret and CA bundle in place, soft-deletes the row and sets its links to `connection_removed` in one transaction (data-model.md "GitSyncConnection → State transitions"); route in `apps/api/plane/app/urls/git_sync.py`
- [X] T051 [US1] Add test-unsaved, test-saved, replace-credentials and rotate-webhook-secret actions to `apps/api/plane/app/views/git_sync/connection.py` with the test throttle from T035, the diagnostics response shape of contracts/app-api.md and redacted error messages; route them in `apps/api/plane/app/urls/git_sync.py`
- [X] T052 [US1] Implement the github.com installation start and callback in `apps/api/plane/app/views/git_sync/authorize.py` with every check of R-14 (state bound to the starting admin, session user equality, still a workspace admin, code exchange, installation listed for that user, user controls the account); `GitSyncConnection.installation_id` (data-model.md) is written only here; rejected attempts are logged and store nothing; route in `apps/api/plane/app/urls/git_sync.py`
- [X] T053 [P] [US1] Create the API client with settings and connection methods (list, create, test, detail, update, credentials, rotate, delete, GitHub install start) in `packages/services/src/git-sync/git-sync.service.ts`, exported from `packages/services/src/git-sync/index.ts` and `packages/services/src/index.ts`
- [X] T054 [P] [US1] Create the status badge and inert-text composites in `packages/blocks/src/git-sync/` (subpath export `@plane/blocks/git-sync` added to `packages/blocks/package.json`), built from `@makeplane/propel` primitives
- [X] T055 [US1] Create the connection and settings MobX stores in `apps/web/store/git-sync/connection.store.ts` and `apps/web/store/git-sync/index.ts`, registered in `apps/web/store/root.store.ts`; secrets returned by create / rotate are held in component state only and never stored
- [X] T056 [US1] Build the connection UI in `apps/web/components/git-sync/connections/` (list with provider, account, base URL, "connected by", status; add / edit form per provider type with project allow-list and no "all projects" default; insecure-transport acknowledgement; CA bundle upload; *Test connection* result rendered with the inert-text block; show-once webhook address and secret dialog; rotate, replace credentials and remove confirmations; *Install GitHub App* button)
- [X] T057 [US1] Add the workspace Git Sync settings page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx`, register it in `apps/web/app/routes.ts`, and add its navigation entry in `packages/constants/src/settings/workspace.ts` (hidden when the API answers that Git Sync is not available)
- [X] T058 [P] [US1] Build the instance Git Sync screen in `apps/admin/app/(all)/(dashboard)/git-sync/page.tsx` and `apps/admin/app/(all)/(dashboard)/git-sync/form.tsx` (GitHub App and GitLab application fields with secrets shown as "set", approved private hosts, default-enabled), register it in `apps/admin/app/routes.ts` and `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`
- [X] T059 [P] [US1] Add the per-workspace Git Sync switch (on / off / follow default) to the instance workspace screen in `apps/admin/app/(all)/(dashboard)/workspace/page.tsx`, with its service call in `packages/services/src/instance/` and state in `apps/admin/store/workspace.store.ts`
- [X] T060 [US1] Add the connection, settings and instance strings to `packages/i18n/src/locales/en/integration.json` and to the same namespace in every other locale

**Checkpoint**: US1 works on its own — connections can be created, tested, edited and removed; T037 – T043 pass

---

## Phase 4: User Story 2 - Project lead links repositories and the team sees development activity (Priority: P1)

**Goal**: Project admins link repositories through connections they may use; authenticated deliveries are stored, processed and scoped to the receiving connection; branches, pull requests and commits that mention a work item of a linked project appear on its Development panel, in the app and through the public API

**Independent Test**: Link a repository to a project, deliver a "PR opened" event titled `Fix login redirect (WEB-123)`, and see it on WEB-123's Development panel; a mention of an item in an unlinked project changes nothing (quickstart §3)

### Tests for User Story 2 (write first, must fail) ⚠️

- [X] T061 [P] [US2] Unit tests for inbound verification in `apps/api/plane/tests/unit/utils/git_sync/test_inbound.py`: GitHub HMAC and GitLab token with constant-time comparison; an unknown inbound key runs the same comparison against a dummy secret (R-16)
- [X] T062 [P] [US2] Unit tests for delivery normalisation in `apps/api/plane/tests/unit/utils/git_sync/test_provider_normalise.py`: every row of contracts/inbound-webhooks.md "Events consumed" for both providers; commit author / committer names and e-mails are absent from the normalised event; hosts and URLs in the body are not used; unknown events → `ignored`
- [X] T063 [P] [US2] Unit tests for reference parsing and resolution in `apps/api/plane/tests/unit/utils/git_sync/test_references.py`: case-insensitive identifiers, closing keywords and variants, `UTF-8` / `SHA-256` ignored, candidates intersected with linked-project identifiers before any work-item query (asserted by query capture), archived / deleted items excluded, moved items, the 50-reference cap (R-18, FR-026, FR-027)
- [X] T064 [P] [US2] Unit tests for the link service in `apps/api/plane/tests/unit/utils/git_sync/test_links.py`: repository fetched through the chosen connection and refused when unreachable; client-supplied repository fields ignored; `web_url` with a foreign origin rebuilt; GitLab hook registered once per repository and deleted with its last link; unlink keeps activity and sets `last_unlinked_at` on the last link (FR-017 – FR-019)
- [X] T065 [P] [US2] Unit tests for the processing pipeline in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_delivery_task.py`: a delivery on connection A naming a repository linked only through connection B (same or other workspace) changes nothing; two workspaces linking one repository see only their own activity; inactive links receive nothing; out-of-order events (older `provider_updated_at` never overwrites, `merged` terminal); 250-commit cap counted in the log; bounded retries then `failed`; installation removed / suspended → `needs_reauthorization`; repository rename / visibility / default-branch events update the repository; feature off → discarded (R-17, FR-023, FR-025, SC-007)
- [X] T066 [P] [US2] Contract tests for the inbound addresses in `apps/api/plane/tests/contract/app/test_git_sync_inbound_app.py`: unknown address, missing header and bad secret give byte-identical `401` responses; nothing stored before authentication; oversize → `413`; throttle → `429`; duplicate delivery id stored once and not enqueued; feature off → `202` with nothing stored; github.com fan-out only to connections holding the installation id; the response never reveals whether anything matched (contracts/inbound-webhooks.md "Processing order", FR-021, FR-022, FR-024)
- [X] T067 [P] [US2] Contract tests for repository links and the repository browser in `apps/api/plane/tests/contract/app/test_git_sync_link_app.py`: role matrix for every row of contracts/app-api.md "Repository links" and for the repository-browser row; linking through a connection of another workspace, a connection the project is not allowed to use, or someone else's personal connection → refused with no repository list; personal connection without `accept_personal_disclosure` → 400; unlink by project admin and workspace admin; cross-project link ids → 404 (FR-016, US2 scenarios 4 – 6, 8)
- [X] T068 [P] [US2] Contract tests for the Development panel in `apps/api/plane/tests/contract/app/test_git_sync_development_app.py`: response shape; at most 20 commits; draft label; restricted guest gets 404 for items they did not create; every `web_url` has the connection's origin; history remains after unlink (FR-028, FR-029)
- [X] T069 [P] [US2] Contract tests for the public API in `apps/api/plane/tests/contract/api/test_git_sync_links.py` and `apps/api/plane/tests/contract/api/test_git_sync_development.py`: the same matrices as T067 and T068 run with an API token and give identical results to the session API; refusal codes of contracts/public-api.md "Link creation rules"; no other Git Sync capability is routed under `/api/v1/` (FR-020)
- [X] T070 [P] [US2] Vitest tests for the link, repository-browser and development methods of the API client in `packages/services/src/git-sync/git-sync-link.service.test.ts`
- [X] T071 [P] [US2] Vitest tests for the Development row composite in `packages/blocks/src/git-sync/development-row.test.tsx`: title and login rendered as text; a link whose origin differs from the expected code-host origin is not rendered as a link

### Implementation for User Story 2

- [X] T072 [P] [US2] Add inbound verification, delivery-id extraction and normalisation of the consumed events to `apps/api/plane/utils/git_sync/providers/github.py` (drop commit author / committer fields; take the installation id from the authenticated body)
- [X] T073 [P] [US2] Add inbound verification, delivery-id extraction, normalisation of the consumed events and project-hook register / update / delete to `apps/api/plane/utils/git_sync/providers/gitlab.py`
- [X] T074 [US2] Implement `apps/api/plane/utils/git_sync/inbound.py`: resolve the receiving connection(s) from the inbound key (`GitSyncConnection.inbound_key`, data-model.md) or, for github.com, from the installation id; authenticate with a comparison that always runs; return the connection(s) or one uniform failure (R-16)
- [X] T075 [US2] Implement the two inbound endpoints in `apps/api/plane/app/views/git_sync/inbound.py` in the exact order of contracts/inbound-webhooks.md "Processing order" (size, throttle, authenticate, feature switch, de-duplicate and store a redacted `GitSyncDelivery.payload` under `GitSyncDelivery.provider_delivery_id` — data-model.md —, enqueue, `202 {}`), with no session, CSRF or API-key authentication and no provider call; route them in `apps/api/plane/app/urls/git_sync.py`
- [X] T076 [P] [US2] Implement `apps/api/plane/utils/git_sync/references.py`: the single identifier / closing-keyword expression, pre-filtering by linked-project identifiers, resolution by `(project_id, sequence_id)`, and upsert of `GitSyncWorkItemReference` rows maintaining `GitSyncWorkItemReference.found_in`, `GitSyncWorkItemReference.is_closing` and `GitSyncWorkItemReference.is_current` (data-model.md) (R-18)
- [X] T077 [US2] Implement `apps/api/plane/utils/git_sync/links.py`: create (rules 1–3 through `access.py`, rule 4 by fetching the repository through the connection; upsert `GitSyncRepository` from the code-host response with `GitSyncRepository.host`, `GitSyncRepository.visibility` and `GitSyncRepository.web_url` per data-model.md; set `GitSyncRepositoryLink.status`; register the GitLab hook into `GitSyncRepositoryLink.provider_hook_id`) and unlink (data-model.md "Unlink") — one implementation for the app and the public API
- [X] T078 [US2] Implement `process_delivery(delivery_id)` in `apps/api/plane/bgtasks/git_sync_delivery_task.py` and add the module to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`: normalise; upsert repository, branch, pull request and commit rows for the connection's workspace and host (honouring `GitSyncPullRequest.provider_updated_at` ordering and the bounded `GitSyncPullRequest.description_excerpt` / `GitSyncCommit.message_excerpt` of data-model.md); load only active links of the receiving connection; resolve and store references; handle repository and installation events; advance `GitSyncDelivery.status`, `GitSyncDelivery.attempts` and a redacted `GitSyncDelivery.error`; write an inbound `GitSyncLogEntry` with `project_ids`; per-PR row lock, time limit and at most 5 retries (R-17)
- [X] T079 [US2] Add the repository-browser action (`GET …/connections/{id}/repositories/`, live proxy, required `project_id`, nothing cached across users) to `apps/api/plane/app/views/git_sync/connection.py` and route it in `apps/api/plane/app/urls/git_sync.py`
- [X] T080 [US2] Add link and Development serializers (explicit fields, shapes of contracts/public-api.md "Shapes") to `apps/api/plane/app/serializers/git_sync.py`
- [X] T081 [US2] Implement link list, create and delete in `apps/api/plane/app/views/git_sync/link.py` through `links.py` (only `connection_id`, `provider_repo_id` and `accept_personal_disclosure` are read from the body) and route them in `apps/api/plane/app/urls/git_sync.py`
- [X] T082 [US2] Implement the Development panel endpoint in `apps/api/plane/app/views/git_sync/development.py` (current references joined to their sources, 20 most recent commits, origin-checked `web_url`, `can_create_branch` / `can_open_draft_pr` false until US5) and route it in `apps/api/plane/app/urls/git_sync.py`
- [X] T083 [US2] Implement the three public endpoints in `apps/api/plane/api/views/git_sync.py`, `apps/api/plane/api/serializers/git_sync.py` and `apps/api/plane/api/urls/git_sync.py` (included from `apps/api/plane/api/urls/__init__.py`), calling the same `access.py` and `links.py` functions as the session API and documented with drf-spectacular (contracts/public-api.md)
- [X] T084 [US2] Remove a project's links (as unlink) when the project is deleted or archived: a task in `apps/api/plane/bgtasks/git_sync_lifecycle_task.py` (added to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`) called from the delete and archive paths in `apps/api/plane/app/views/project/base.py` (data-model.md "Lifecycle hooks")
- [X] T085 [P] [US2] Add link, repository-browser and development methods to the API client in `packages/services/src/git-sync/git-sync-link.service.ts`, exported from `packages/services/src/git-sync/index.ts`
- [X] T086 [P] [US2] Add the Development row composite (branch / pull request / commit row with state, draft and CI badges and an origin-checked external link) to `packages/blocks/src/git-sync/development-row.tsx`
- [X] T087 [US2] Create the link and development MobX stores in `apps/web/store/git-sync/link.store.ts` and `apps/web/store/git-sync/development.store.ts`, exported through `apps/web/store/git-sync/index.ts`
- [X] T088 [US2] Build the project link UI in `apps/web/components/git-sync/links/` (link list with status and flags, *Link repository* dialog with connection picker limited to usable connections and a searchable repository browser, unlink confirmation)
- [X] T089 [US2] Add the project Git Sync settings page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx`, register it in `apps/web/app/routes.ts`, and add its navigation entry in `packages/constants/src/settings/project.ts`
- [X] T090 [US2] Build the read-only Development widget in `apps/web/components/issues/issue-detail-widgets/development/` and mount it from `apps/web/components/issues/issue-detail-widgets/root.tsx` and `apps/web/components/issues/issue-detail-widgets/issue-detail-widget-collapsibles.tsx`; hidden when the endpoint answers 404
- [X] T091 [US2] Add the link and Development-panel strings to `packages/i18n/src/locales/en/integration.json` and to the same namespace in every other locale

**Checkpoint**: US1 + US2 form the minimum releasable slice (plan stages 0–2); T061 – T071 pass

---

## Phase 5: User Story 3 - Work items move automatically and credit the right person (Priority: P2)

**Goal**: Project admins map the five events to states; events and closing keywords move referenced items idempotently; each change is credited to the reliably identified person or to the workspace's Git Sync bot and marked as Git Sync in the activity feed

**Independent Test**: With "PR opened → In Review" and "PR merged → Done" mapped, deliver opened and merged events for a PR mentioning an item and observe two transitions with correct attribution; re-delivering changes nothing (quickstart §4)

### Tests for User Story 3 (write first, must fail) ⚠️

- [X] T092 [P] [US3] Unit tests for attribution in `apps/api/plane/tests/unit/utils/git_sync/test_attribution.py`: order personal connection → attested e-mail → bot; forged commit author / committer never credited; e-mail step skipped when disabled on the connection, when the Plane e-mail is unverified or when more than one user matches; matched user who is inactive, a bot, not a workspace member, or not a project member with role ≥ Member → bot with the login as text (R-19, FR-033, FR-034, SC-004)
- [X] T093 [P] [US3] Unit tests for the bot in `apps/api/plane/tests/unit/utils/git_sync/test_bot.py`: one per workspace under concurrent creation; unusable password; no `WorkspaceMember`, `ProjectMember` or `APIToken` rows; API-token creation refused; cannot sign in (R-08, FR-036)
- [X] T094 [P] [US3] Unit tests for automation in `apps/api/plane/tests/unit/utils/git_sync/test_automation.py`: each of the five events; closing keywords on PR merge and on a commit reaching the default branch; unmapped event → no move; completed items never reopened; merged-before-opened ends correct; 10 re-deliveries give one transition, one activity and one notification; public repository with a non-member actor changes nothing before merge and applies on merge; no active link on the receiving connection for the item's project → nothing written, including after the last link is removed; deleted mapped state skipped (R-20, FR-030 – FR-032, FR-035, FR-037, FR-038, SC-005)
- [X] T095 [P] [US3] Contract tests for mappings and defaults in `apps/api/plane/tests/contract/app/test_git_sync_mapping_app.py`: `PATCH` link `mappings` by project admins only; state of another project, deleted state or triage state → 400; workspace `default_state_groups` validation; new links receive defaults resolved to the project's first state of the group; deleting a state through the app and through the public API clears the mapping and sets `needs_attention` (FR-030, FR-051, R-26)

### Implementation for User Story 3

- [X] T096 [P] [US3] Add "attested e-mail addresses of an account id" lookups to `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py` (from the host's users API, never from a delivery body) (R-19, R-27)
- [X] T097 [P] [US3] Implement `apps/api/plane/utils/git_sync/bot.py`: get-or-create the workspace bot referenced by `GitSyncWorkspaceSettings.bot_user` (data-model.md) with `bot_type=GIT_SYNC`, and refuse API-token creation for it in `apps/api/plane/app/views/api.py` (R-08)
- [X] T098 [US3] Implement `apps/api/plane/utils/git_sync/attribution.py`: resolve the actor from the normalised event's authenticated actor by `GitSyncConnection.provider_account_id`, then by attested e-mail when `GitSyncConnection.email_matching_enabled` (data-model.md), then the bot; apply the membership test of R-19; return actor, attribution kind and provider login
- [X] T099 [US3] Implement `apps/api/plane/utils/git_sync/automation.py`: compute at most one transition per (item, source, trigger); insert the `GitSyncTransition` row first under its unique key (`GitSyncTransition.issue`, `GitSyncTransition.source_type`, `GitSyncTransition.source_id`, `GitSyncTransition.trigger`, `GitSyncTransition.occurred_at` — data-model.md) and stop on conflict; apply the guards of R-20; update the item's state in the same transaction and enqueue `issue_activity` with the resolved actor and a Git Sync origin
- [X] T100 [US3] Call automation from `process_delivery` in `apps/api/plane/bgtasks/git_sync_delivery_task.py` after references are stored, for the link under which each reference resolved
- [X] T101 [US3] Mark Git Sync changes in the activity feed: carry the Git Sync origin, `GitSyncTransition.source_url` and `GitSyncTransition.provider_login` (data-model.md) through `apps/api/plane/bgtasks/issue_activities_task.py` and the activity response in `apps/api/plane/app/views/issue/activity.py`, and render the marker, the origin-checked PR / commit link and the login as plain text in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/state.tsx` (FR-035)
- [X] T102 [US3] Add the `PATCH` action for `mappings` to `apps/api/plane/app/views/git_sync/link.py` with `GitSyncStateMapping.event` and `GitSyncStateMapping.state` validated per data-model.md "GitSyncStateMapping → Validation" in `apps/api/plane/app/serializers/git_sync.py`
- [X] T103 [US3] Apply workspace default mappings when a link is created in `apps/api/plane/utils/git_sync/links.py` (R-26)
- [X] T104 [US3] Clear and flag mappings (`GitSyncStateMapping.needs_attention`, data-model.md) when a state is deleted, from `apps/api/plane/app/views/state/base.py` and `apps/api/plane/api/views/state.py`
- [X] T105 [US3] Build the mapping editor (five events, states of this project only, needs-attention flag) in `apps/web/components/git-sync/links/state-mappings.tsx` and the workspace default-mapping editor in `apps/web/components/git-sync/settings/default-mappings.tsx`, with client methods in `packages/services/src/git-sync/git-sync-link.service.ts` and store actions in `apps/web/store/git-sync/link.store.ts`
- [X] T106 [US3] Add the mapping, default and activity strings to `packages/i18n/src/locales/en/integration.json` and to the same namespace in every other locale

**Checkpoint**: Automation works end to end on top of US1 + US2; T092 – T095 pass

---

## Phase 6: User Story 4 - Reviewers see work-item context on the PR (Priority: P2)

**Goal**: Exactly one Plane comment per pull request, edited in place, showing only items of linked projects, with full details only on private / internal repositories or after an explicit per-link opt-in, and with all Plane text neutralised

**Independent Test**: Deliver a PR referencing two items on a private repository → one comment listing both; change one item's state and drop the other from the title → the same comment is edited (quickstart §5)

### Tests for User Story 4 (write first, must fail) ⚠️

- [X] T107 [P] [US4] Unit tests for rendering in `apps/api/plane/tests/unit/utils/git_sync/test_summary_comment.py`: body format and hidden marker of contracts/inbound-webhooks.md "Summary comment body"; hostile titles (mentions, links, images, HTML, GitLab quick actions, newlines, control and bidirectional characters) render inert for both providers; public or unknown visibility → identifier and link only unless the item's own link opted in; items of unlinked projects, archived and deleted items omitted; more than 10 rows collapsed; no references → one-line body (R-21, FR-040, FR-041, SC-008)
- [X] T108 [P] [US4] Unit tests for the comment task in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_comment_task.py`: one comment per PR under concurrent runs; unchanged body hash → no call; a comment created remotely but not recorded locally is found by its marker and adopted; the writing connection is that of the earliest active link with resolved references; workspace switch off → no call; visibility re-checked at write; item changes in Plane schedule a refresh for every open PR referencing the item (R-21, FR-039, FR-042, SC-009)
- [X] T109 [P] [US4] Contract tests for the opt-in in `apps/api/plane/tests/contract/app/test_git_sync_public_optin_app.py`: `public_details_opt_in: true` without `acknowledge_public_warning: true` → 400; project admins only; who and when recorded (FR-040)

### Implementation for User Story 4

- [X] T110 [P] [US4] Add comment create / update / delete / find-by-marker and repository-visibility fetch to `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py` (R-27)
- [X] T111 [P] [US4] Implement `apps/api/plane/utils/git_sync/summary_comment.py`: neutralisation of every Plane-originated string, per-item detail level decided by the item's own link (`GitSyncRepository.visibility` with `unknown` treated as public, and `GitSyncRepositoryLink.public_details_opt_in` — data-model.md), table / collapsed / empty bodies, marker line and body hash (R-21)
- [X] T112 [US4] Implement `sync_summary_comment(pr_id)` in `apps/api/plane/bgtasks/git_sync_comment_task.py` and add the module to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`: Redis marker with a 5-second countdown, row lock, connection selection, feature and `GitSyncWorkspaceSettings.summary_comments_enabled` checks, visibility refresh, create-or-adopt-or-edit, and maintenance of `GitSyncSummaryComment.provider_comment_id`, `GitSyncSummaryComment.body_hash`, `GitSyncSummaryComment.last_synced_at` and a redacted `GitSyncSummaryComment.last_error` (data-model.md)
- [X] T113 [US4] Schedule the comment task from `process_delivery` in `apps/api/plane/bgtasks/git_sync_delivery_task.py` when a pull request's references, title or description change, and refresh `GitSyncRepository.visibility` / `GitSyncRepository.visibility_checked_at` (data-model.md) from repository events
- [X] T114 [US4] Schedule a comment refresh for every open pull request referencing a work item when its state, title, priority or assignees change or it is archived or deleted, from `apps/api/plane/app/views/issue/base.py`, `apps/api/plane/app/views/issue/archive.py` and `apps/api/plane/api/views/issue.py`, and after a Git Sync transition in `apps/api/plane/utils/git_sync/automation.py` (data-model.md "Lifecycle hooks")
- [X] T115 [US4] Accept `public_details_opt_in` with `acknowledge_public_warning` on the link `PATCH` in `apps/api/plane/app/views/git_sync/link.py` and `apps/api/plane/app/serializers/git_sync.py`, recording `GitSyncRepositoryLink.public_details_opt_in_by` and `GitSyncRepositoryLink.public_details_opt_in_at` (data-model.md)
- [X] T116 [US4] Build the public-details opt-in control with its warning dialog in `apps/web/components/git-sync/links/public-details-opt-in.tsx` and the workspace summary-comment switch in `apps/web/components/git-sync/settings/summary-comment-toggle.tsx`
- [X] T117 [US4] Add the summary-comment and warning strings to `packages/i18n/src/locales/en/integration.json` and to the same namespace in every other locale

**Checkpoint**: Summary comments work on top of US1 + US2 (and reflect US3 transitions when present); T107 – T109 pass

---

## Phase 7: User Story 5 - Engineer creates a branch or draft PR from a work item (Priority: P3)

**Goal**: A member who can edit a work item creates a safely named branch from the default branch of a linked repository, or opens a draft PR from the item's branch, through the link's connection, with the request recorded against them

**Independent Test**: Call *Create branch* on an item; the fake code host receives the branch creation and the branch appears on the item's Development panel (quickstart §6)

### Tests for User Story 5 (write first, must fail) ⚠️

- [X] T118 [P] [US5] Unit tests for branch names in `apps/api/plane/tests/unit/utils/git_sync/test_branch_names.py`: `web-123-fix-login-redirect`; hostile titles (path separators, `..`, control characters, unicode, leading dashes, `.lock`, empty, extreme length) give a valid name of at most 100 characters that starts with the identifier; existing name gets a numeric suffix (R-22, FR-043)
- [X] T119 [P] [US5] Contract tests for the actions in `apps/api/plane/tests/contract/app/test_git_sync_action_app.py`: guest and non-editor refused; `link_id` of another project or an inactive link refused; `branch_id` not on this item's panel for that repository refused; base is the default branch reported at call time; throttle scope `git_sync_action`; code-host failure → `502` with a redacted message and the contract's codes; the log entry and the branch row record the requesting user (FR-043, FR-044)

### Implementation for User Story 5

- [X] T120 [P] [US5] Implement `apps/api/plane/utils/git_sync/branch_names.py` (R-22)
- [X] T121 [P] [US5] Add create-branch and create-draft-pull-request (GitHub draft PR; GitLab `Draft:` merge request) to `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py` (R-27)
- [X] T122 [US5] Add the branch and draft-pull-request endpoints to `apps/api/plane/app/views/git_sync/development.py` (item-edit and link checks through `access.py`, action throttle, name computed server-side, `GitSyncBranch.requested_by` — data-model.md — and the log entry's actor set to the caller, reference stored so the result shows on the panel), set `can_create_branch` / `can_open_draft_pr` in the panel response, and route them in `apps/api/plane/app/urls/git_sync.py`
- [X] T123 [US5] Add *Create branch* and *Open draft PR* (repository picker limited to the project's active links, confirmation, error display as text) to `apps/web/components/issues/issue-detail-widgets/development/actions.tsx`, with client methods in `packages/services/src/git-sync/git-sync-link.service.ts` and store actions in `apps/web/store/git-sync/development.store.ts`
- [X] T124 [US5] Add the action strings to `packages/i18n/src/locales/en/integration.json` and to the same namespace in every other locale

**Checkpoint**: Actions work on top of US1 + US2; T118 – T119 pass

---

## Phase 8: User Story 6 - Member adds a personal connection (Priority: P3)

**Goal**: A member connects their own github.com or gitlab.com account; only they can use it; linking through it requires an explicit disclosure; it is destroyed when they remove it, leave or are deactivated; workspace admins can see and remove its links but not use it

**Independent Test**: Complete the authorization round trip against the fake code host, deliver a merge by that account, and see the transition credited to the member with no e-mail match (quickstart §7)

### Tests for User Story 6 (write first, must fail) ⚠️

- [X] T125 [P] [US6] Contract tests for personal connections in `apps/api/plane/tests/contract/app/test_git_sync_personal_connection_app.py`: authorize start for members but not guests and only for the two cloud providers; callback succeeds only for the same signed-in user, once, within 10 minutes, for the same workspace, otherwise a generic error and nothing stored; non-owners including workspace admins get 404 on detail, test, credentials and the repository browser and cannot link through it; workspace admins see the reduced shape only for personal connections with links in the workspace and can delete those links; owner delete wipes credentials (FR-010, FR-012 – FR-015, US6 scenarios 1, 2, 5)
- [X] T126 [P] [US6] Unit tests for owner lifecycle in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_lifecycle_task.py`: owner removed from or leaving the workspace, or deactivated → credentials wiped, connection `needs_reauthorization`, links `connection_removed` and no longer receiving events or performing actions, only in the affected workspace(s) (FR-015)
- [X] T127 [P] [US6] Unit tests for user authorization in `apps/api/plane/tests/unit/utils/git_sync/test_provider_user_auth.py`: authorization URL with minimum access, GitLab PKCE, code exchange, token refresh, account identity taken from the code host (R-13)

### Implementation for User Story 6

- [X] T128 [P] [US6] Add user-authorization URL, code exchange, token refresh and "current account" lookups to `apps/api/plane/utils/git_sync/providers/github.py` (GitHub App user authorization) and `apps/api/plane/utils/git_sync/providers/gitlab.py` (OAuth with PKCE, scope `api`) (R-13, R-27)
- [X] T129 [US6] Add the personal authorize start and callback to `apps/api/plane/app/views/git_sync/authorize.py` using `auth_state.py`; the connection is created with `GitSyncConnection.kind` personal, `GitSyncConnection.owner` the session user and `GitSyncConnection.allow_all_projects` null (data-model.md "GitSyncConnection → Validation"); route in `apps/api/plane/app/urls/git_sync.py`
- [X] T130 [US6] Extend `apps/api/plane/app/views/git_sync/connection.py` and `apps/api/plane/app/serializers/git_sync.py` for personal connections: owner-only detail, test, re-authorize and delete; the reduced admin shape with `link_count`; and `DELETE …/connections/{id}/links/` for workspace admins; route in `apps/api/plane/app/urls/git_sync.py`
- [X] T131 [US6] Record `GitSyncRepositoryLink.personal_disclosure_accepted_at` (data-model.md) when an owner links through their personal connection, in `apps/api/plane/utils/git_sync/links.py`
- [X] T132 [US6] Add the owner-lifecycle task to `apps/api/plane/bgtasks/git_sync_lifecycle_task.py` and call it from member removal / leave in `apps/api/plane/app/views/workspace/member.py` and from deactivation in `apps/api/plane/app/views/user/base.py` (data-model.md "Lifecycle hooks")
- [X] T133 [US6] Build the profile Connections page in `apps/web/components/settings/profile/content/pages/connections/`, register it in `apps/web/components/settings/profile/content/pages/index.ts` and `packages/constants/src/settings/profile.ts`, with client methods in `packages/services/src/git-sync/git-sync.service.ts` and store actions in `apps/web/store/git-sync/connection.store.ts`
- [X] T134 [US6] Add the personal-connection disclosure step to the link dialog in `apps/web/components/git-sync/links/personal-disclosure.tsx`, the "needs a new connection" flag on affected links, and the admin view of other members' personal connections with *Remove links* in `apps/web/components/git-sync/connections/personal-connections-admin.tsx`
- [X] T135 [US6] Add the personal-connection and disclosure strings to `packages/i18n/src/locales/en/integration.json` and to the same namespace in every other locale

**Checkpoint**: Personal connections work on top of US1 + US2 (attribution step 1 is exercised when US3 is present); T125 – T127 pass

---

## Phase 9: User Story 7 - Admin diagnoses problems with the sync log (Priority: P3)

**Goal**: Workspace admins browse 30 days of inbound deliveries and outbound calls with credentials removed and replay a delivery; project admins see their own project's entries without payloads; old data is deleted on schedule

**Independent Test**: Trigger a delivery and an outbound call; both appear in the log with no secret values; replaying the delivery produces no duplicate effects (quickstart §8)

### Tests for User Story 7 (write first, must fail) ⚠️

- [X] T136 [P] [US7] Contract tests for the log in `apps/api/plane/tests/contract/app/test_git_sync_log_app.py`: role matrix for every row of contracts/app-api.md "Sync log"; filters and cursor; project admins see only entries whose `project_ids` contain their project, without payloads and with no detail endpoint; replay returns `202`, is recorded with the admin's identity, runs under current links and permissions, and 10 replays leave state, activity and notifications unchanged; delivery ids from another workspace → 404 (FR-047, FR-048, SC-005)
- [X] T137 [P] [US7] Unit tests for retention in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_cleanup_task.py`: log entries and deliveries (with payloads) older than 30 days hard-deleted; repositories with no link for 90 days deleted with their branches, pull requests, commits and references; repositories relinked in time are kept (FR-045, FR-054)

### Implementation for User Story 7

- [X] T138 [US7] Implement the workspace log list and detail and the project log list in `apps/api/plane/app/views/git_sync/log.py` with log serializers in `apps/api/plane/app/serializers/git_sync.py` (the project shape omits payloads), visibility through `access.py`, and routes in `apps/api/plane/app/urls/git_sync.py`
- [X] T139 [US7] Implement replay: the endpoint in `apps/api/plane/app/views/git_sync/log.py` and a `replay_delivery` entry point in `apps/api/plane/bgtasks/git_sync_delivery_task.py` that re-runs the same row through the pipeline (data-model.md "GitSyncDelivery" transitions) and writes a `GitSyncLogEntry` with `GitSyncLogEntry.direction` replay and `GitSyncLogEntry.actor` the admin (data-model.md)
- [X] T140 [US7] Implement the two retention tasks in `apps/api/plane/bgtasks/git_sync_cleanup_task.py`, add the module to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`, and add their two daily beat entries in `apps/api/plane/celery.py` (data-model.md "Retention")
- [X] T141 [US7] Build the workspace log page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/log/page.tsx` (registered in `apps/web/app/routes.ts`) and its components in `apps/web/components/git-sync/log/` (filters, entry detail with headers and excerpt rendered as inert text, replay confirmation), plus the project log section on the project Git Sync page, with client methods in `packages/services/src/git-sync/git-sync-log.service.ts` and a store in `apps/web/store/git-sync/log.store.ts`
- [X] T142 [US7] Add the log strings to `packages/i18n/src/locales/en/integration.json` and to the same namespace in every other locale

**Checkpoint**: The log is browsable and replayable; T136 – T137 pass

---

## Phase 10: User Story 8 - Workspaces on the legacy GitHub integration are carried over (Priority: P4)

**Goal**: The first time a workspace admin opens Git Sync settings, legacy GitHub associations become connections (needing re-authorization) and pending links, once, without touching legacy rows; the legacy page becomes read-only

**Independent Test**: In a workspace with legacy rows, call the conversion as an admin; every association appears as a link; a second call changes nothing (quickstart §9)

### Tests for User Story 8 (write first, must fail) ⚠️

- [X] T143 [P] [US8] Unit tests for conversion in `apps/api/plane/tests/unit/utils/git_sync/test_legacy.py`: one connection per GitHub `WorkspaceIntegration`, always `needs_reauthorization`; one `pending_verification` link per `GithubRepositorySync` with unverified hints; legacy credentials and tokens copied nowhere; legacy rows unchanged; second and concurrent runs create nothing; after a verified installation, pending links become `active` when the repository is reachable by provider id and `needs_attention` otherwise (R-09, FR-052, SC-011)
- [X] T144 [P] [US8] Contract tests for the conversion endpoint in `apps/api/plane/tests/contract/app/test_git_sync_legacy_app.py`: workspace admins only; a non-admin request converts nothing; response `{converted, connections, links}`; idempotent

### Implementation for User Story 8

- [X] T145 [US8] Implement `apps/api/plane/utils/git_sync/legacy.py`: read the legacy tables directly and create connections with `GitSyncConnection.legacy_source_id` and links with `GitSyncRepositoryLink.legacy_source_id` and `GitSyncRepositoryLink.legacy_hint` (data-model.md), guarded by a `GitSyncLegacyConversion` row, all in one transaction (R-09)
- [X] T146 [US8] Add `POST /workspaces/{slug}/git-sync/legacy-conversion/` to `apps/api/plane/app/views/git_sync/settings.py` and route it in `apps/api/plane/app/urls/git_sync.py`
- [X] T147 [US8] Verify pending links after a completed installation: a `verify_pending_links(connection)` function in `apps/api/plane/utils/git_sync/links.py`, called from the install callback in `apps/api/plane/app/views/git_sync/authorize.py` when `connection_id` names a converted connection
- [X] T148 [US8] Call the conversion from the workspace Git Sync page on load only when the viewer is a workspace admin in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx`, show the "needs re-authorization" prompt on converted connections in `apps/web/components/git-sync/connections/`, and add the read-only banner with legacy actions removed in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`
- [X] T149 [US8] Add the conversion and banner strings to `packages/i18n/src/locales/en/integration.json` and to the same namespace in every other locale

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature guarantees and the quickstart validation

- [X] T150 [P] Add the seeded-secret sweep in `apps/api/plane/tests/contract/app/test_git_sync_secret_leak_app.py`: seed known token, private-key, webhook-secret and instance-secret values, exercise every Git Sync endpoint, a delivery, an outbound call, a failed call and a raised error, then search every API response, `GitSyncLogEntry`, `GitSyncDelivery.payload`, captured application log and exception message for those values (SC-006, FR-007, FR-046)
- [X] T151 [P] Add the feature-switch sweep in `apps/api/plane/tests/contract/app/test_git_sync_feature_switch_app.py`: with Git Sync off, every route in `apps/api/plane/app/urls/git_sync.py` and `apps/api/plane/api/urls/git_sync.py` answers 404 (enumerated from the URL configuration so new routes are covered automatically) and inbound deliveries are acknowledged and discarded (FR-049)
- [X] T152 [P] Add the scoping sweep in `apps/api/plane/tests/contract/app/test_git_sync_scope_app.py`: every endpoint that takes a `connection_id`, `link_id`, `project_id`, `issue_id`, state id or `delivery_id` returns 404 for an id from another workspace or project (contracts/app-api.md rule 2, SC-007)
- [X] T153 Run the "Automated checks" block of `specs/001-git-sync/quickstart.md` (full backend suite in the Docker test stack, `makemigrations --check --dry-run`, `pnpm check`, the `@plane/services` and `@plane/blocks` vitest suites, `pnpm --filter=@plane/i18n sync:check`) and fix whatever fails
- [X] T154 Confirm every row of the table "What the automated suite must demonstrate" in `specs/001-git-sync/quickstart.md` is covered by a passing test and add any missing case to the matching test module under `apps/api/plane/tests/`
- [ ] T155 Walk through manual scenarios 1 – 9 and the two performance spot-checks (SC-002, SC-003) in `specs/001-git-sync/quickstart.md` against a local stack and record the results in the pull request description
  - Not done in this run: the walkthrough needs a real GitHub App / GitLab instance that can reach a running Plane, and nobody was available to provide one. The same scenarios are exercised by the automated suite against the fake code host; the manual pass and the SC-002 / SC-003 timings remain to be done before release.
- [X] T156 Check the generated OpenAPI schema lists the three public endpoints of `apps/api/plane/api/urls/git_sync.py` with the shapes of contracts/public-api.md, and that every new `.py`, `.ts` and `.tsx` file carries the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — blocks all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational and on US1's provider base, adapters and connection endpoints (T044 – T046, T048, T050); its tests can use factory-built connections
- **US3 (Phase 5)**, **US4 (Phase 6)**, **US5 (Phase 7)**: each depends on US2 (links, pipeline, panel) and is independent of the other two
- **US6 (Phase 8)**: depends on US1 (connections, authorization state) and US2 (links); its attribution benefit is observable once US3 is present
- **US7 (Phase 9)**: depends on US2 (deliveries and the pipeline); log *writing* already exists from T031 and T078
- **US8 (Phase 10)**: depends on US1 (verified install) and US2 (links)
- **Polish (Phase 11)**: depends on every story that is being released

### Story completion order

```text
Setup → Foundational → US1 → US2 ─┬─▶ US3
                                  ├─▶ US4
                                  ├─▶ US5
                                  ├─▶ US6
                                  ├─▶ US7
                                  └─▶ US8      → Polish
```

### Within the Foundational phase

- T006 → T007 → T008 → T009 → T010 → T011 → T012 → T013 (one models file, one migration)
- T014 – T021 (tests) after T012, before the modules they cover
- T022, T023, T024, T025, T026, T035 are independent of each other
- T027 after T026; T028 after T011 and T026; T029 after T028; T030 after T024 and T028; T031 after T022, T023, T025 and T030; T032 after T031; T034 after T033; T036 after T028

### Within each user story

- Test tasks first; they must fail before the implementation tasks start
- Provider-adapter additions before the services that call them; services before views; views before the web client, stores and screens; locale task last
- Tasks that touch the same file run in ID order: `providers/github.py` and `providers/gitlab.py` (T045 / T046, T072 / T073, T096, T110, T121, T128), `app/serializers/git_sync.py` (T048, T080, T102, T115, T130, T138), `app/urls/git_sync.py`, `bgtasks/git_sync_delivery_task.py` (T078, T100, T113, T139), `utils/git_sync/links.py` (T077, T103, T131, T147), `settings/common.py` and the `integration.json` locale files

### Parallel Opportunities

- Setup: T002 – T005 together
- Foundational: T014 – T021 together; then T022 – T026 and T035 together
- Each story: all of its test tasks together; the two provider adapters together; backend and frontend client / blocks tasks marked [P] together
- After US2: US3, US4, US5, US6, US7 and US8 can be staffed in parallel, coordinating on the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T037 Unit tests for the GitHub adapter in apps/api/plane/tests/unit/utils/git_sync/test_provider_github.py"
Task: "T038 Unit tests for the GitLab adapter in apps/api/plane/tests/unit/utils/git_sync/test_provider_gitlab.py"
Task: "T039 Unit tests for authorization state in apps/api/plane/tests/unit/utils/git_sync/test_auth_state.py"
Task: "T040 Contract tests for settings and connections in apps/api/plane/tests/contract/app/test_git_sync_connection_app.py"
Task: "T041 Contract tests for the GitHub install flow in apps/api/plane/tests/contract/app/test_git_sync_github_install_app.py"
Task: "T042 Vitest tests in packages/services/src/git-sync/git-sync.service.test.ts"
Task: "T043 Vitest tests in packages/blocks/src/git-sync/git-sync.test.tsx"

# After T044, adapters, state and frontend building blocks together:
Task: "T045 GitHub adapter in apps/api/plane/utils/git_sync/providers/github.py"
Task: "T046 GitLab adapter in apps/api/plane/utils/git_sync/providers/gitlab.py"
Task: "T047 Authorization state in apps/api/plane/utils/git_sync/auth_state.py"
Task: "T053 API client in packages/services/src/git-sync/git-sync.service.ts"
Task: "T054 Blocks composites in packages/blocks/src/git-sync/"
```

## Parallel Example: User Story 2

```bash
# Tests for US2 together: T061 – T071

# Implementation that can start together:
Task: "T072 GitHub inbound verification and normalisation in apps/api/plane/utils/git_sync/providers/github.py"
Task: "T073 GitLab inbound verification, normalisation and hooks in apps/api/plane/utils/git_sync/providers/gitlab.py"
Task: "T076 Reference parsing and resolution in apps/api/plane/utils/git_sync/references.py"
Task: "T085 Link client in packages/services/src/git-sync/git-sync-link.service.ts"
Task: "T086 Development row in packages/blocks/src/git-sync/development-row.tsx"
```

## Parallel Examples: User Stories 3 – 8

```bash
# US3: tests T092 – T095 together; then T096 and T097 together
# US4: tests T107 – T109 together; then T110 and T111 together
# US5: tests T118 – T119 together; then T120 and T121 together
# US6: tests T125 – T127 together; then T128 alone before T129 – T132
# US7: tests T136 – T137 together
# US8: tests T143 – T144 together
```

---

## Implementation Strategy

### MVP First

US1 alone delivers a tested, visible connection but no development activity. The smallest slice worth releasing is the one plan.md names: stages 0–2.

1. Phase 1: Setup
2. Phase 2: Foundational (blocks everything)
3. Phase 3: US1 → **validate** with quickstart §2
4. Phase 4: US2 → **validate** with quickstart §3
5. Run T150 – T153 for the released scope, then release behind the per-workspace switch

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → connections demo
3. US2 → Development panel (MVP release)
4. US3 → automation and attribution
5. US4 → summary comment
6. US5, US6, US7 → actions, personal connections, sync log (any order)
7. US8 → legacy conversion, before the legacy integration is retired
8. Polish

### Parallel Team Strategy

1. The whole team completes Setup and Foundational; the security modules (T017, T018, T020, T030, T031, T034) get a second reviewer
2. One backend and one frontend developer take US1, then US2
3. After US2: one developer each on US3, US4 and US5 – US8, agreeing the edit order on the shared files listed under "Within each user story"

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks
- A [Story] label maps the task to its user story for traceability
- Verify that tests fail before implementing; commit after each task or logical group
- Stop at any checkpoint to validate the story on its own

### Decisions taken while generating these tasks

Nobody was available to answer questions; these choices were made from the design documents and should be reviewed with the rest of the plan.

- **Tests are included** and written first, because `AGENTS.md`, plan gate G3 and the quickstart test table require them.
- **`access.py` is implemented in full in the Foundational phase**, including the personal-connection ownership rules, so that US2 already refuses linking through someone else's personal connection even though personal connections can only be created from US6.
- **Workspace settings `GET` / `PATCH` are delivered in US1** (plan stage 1, "workspace settings UI"); the defaults editor arrives with US3 and the summary-comment switch with US4.
- **The repository browser is delivered in US2**, where it is first used, although its route sits under connections.
- **Sync-log writing is part of the Foundational phase and US2**; US7 adds reading, replay and retention (plan "Delivery order", stage 7 note).
- **Whole-feature sweeps** (seeded secrets, feature switch, id scoping) are in the Polish phase because they must cover every story that ships; a release of the MVP slice should still run them for the routes that exist.
- **`CELERY_IMPORTS` is edited when each task module is created** rather than once in Setup, so the worker never imports a module that does not exist yet.
- **The seven items marked "Confirm" in research.md §C are implemented as decided there**; none blocks a task, but each changes something a stakeholder may expect.
- **Product metrics** listed in spec.md "Other assumptions" have no functional requirement and no design in plan.md, so no task was generated for them.
